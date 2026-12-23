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
    """an arrow slit: a dark notch between two dressed stones"""
    plate('void', [(x - .5, z - h / 2), (x + .5, z - h / 2), (x + .5, z + h / 2), (x, z + h / 2 + .7), (x - .5, z + h / 2)], y - .12, y + .4, M)
    for k in (-1, 1): block('trim', (x + k * 1.15, y - .05, z), (1.2, .9, h + .8), 3 + k, M)
    block('trim', (x, y - .1, z - h / 2 - .75), (3.9, 1.2, .9), 7, M)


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


def truss():
    """a tie beam and king posts under the roof, 100 long (scale x), foot of the beam at 22, ends in the walls; hoar on top"""
    for k in (-1, 1):
        tube('timber', [(k * 50, 0, 20), (k * 34, 0, 26.4), (k * 14, 0, 30.6), (0, 0, 31.6)], [1.2, 1.15, 1.05, 1.05], 4, None, pi / 4); tube('timber', [(k * 49, 0, 12.5), (k * 38.5, 0, 22.2)], .95, 4, None, pi / 4)
        block('timber', (k * 20, 0, 25.8), (1.6, 1.5, 7.6), k + 4); tube('timber', [(k * 20, 0, 23.6), (k * 31, 0, 26.8)], .62, 4, None, pi / 4); block('dark', (k * 49, 0, 11.4), (5, 3.4, 3), 3)
        for x in (12, 37): box('iron', (k * x, 0, 22.3), (1.0, 2.2, 2.6))
    box('timber', (0, 0, 22.3), (100, 1.7, 2.1)); block('timber', (0, 0, 27), (1.8, 1.7, 9), 2); r = random.Random(3)
    for x in (-41, -27, -6, 9, 28, 42):
        w = r.uniform(3, 6); hull('snow', [(x + a * w, b, 23.3) for a in (-1, 1) for b in (-.95, .95)] + [(x + r.uniform(-1, 1), 0, 24.3), (x - w * .6, 0, 24)])


# --------------------------------------------------------------------------------------------- the frost flower
def flowerpetal(M, L, W, out, curl, tones, seed, th=.1, seg=6):
    """a broad crystal petal hanging down: out = how far its belly swings out, curl = how the tip turns up; a keel along it, no outline"""
    r = random.Random(seed); V = []
    for i in range(seg + 1):
        t = i / seg; w = W * (math.sin(pi * min(1, t * .86 + .1)) ** .8) * (1 if t < 1 else .02); a = t * t * curl; y = -out * (math.sin(t * 1.7) + .12 * a); z = -L * (t - .34 * a * t); k = 1 + .08 * r.uniform(-1, 1)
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
    """the Frost Flower: a giant bloom of ice hanging head down from the crack in the glacier; tips at 17, cup at 50, stem to 66"""
    hull('ICE', [(math.cos(a) * q, math.sin(a) * q, z) for i in range(9) for a, q, z in ((i * .7, 3.4, 50), (i * .7 + .2, 5.4, 53.5), (i * .7 + .4, 4.4, 57))]); BIAS[0] = -.1
    for i in range(5):  # the twisted stem: five strands
        a = i * 2 * pi / 5; tube('ICE', [(math.cos(a + z * .09) * q, math.sin(a + z * .09) * q, z) for z, q in ((54, 2.2), (60, 1.9), (65, 3.2), (71, 7))], [2.2, 1.7, 1.9, 2.6], 5)
    BIAS[0] = 0
    A, B, IN = ('deep', 'ice1', 'ice1', 'ice2', 'ice2', 'ice3', 'ice3'), ('deep', 'deep', 'ice1', 'ice1', 'ice2', 'ice2', 'ice3'), ('deep', 'glowd', 'glowd', 'glowd', 'ice2', 'ice3')  # every petal goes from navy to a light tip
    for i in range(8): flowerpetal(at(0, 0, 53, rz=45 * i + 8 + 4 * (i % 2)), 30 + 2.5 * (i % 3), 7.2, 25, 1.25, (A, B, ('deep', 'deep', 'ice1', 'ice2'), ('deep', 'ice1', 'ice1', 'ice2')), i, seg=7)
    for i in range(7): flowerpetal(at(0, 0, 51.5, rz=51.4 * i + 30), 31 + 2 * (i % 2), 5.4, 14, .62, (A, B, IN, IN), 20 + i, seg=7)
    for i in range(5): flowerpetal(at(0, 0, 50.5, rz=72 * i + 12), 30, 3.3, 7.2, .3, (A, B, IN, IN), 40 + i, seg=7)
    crystal((0, 0, 47), (0, 0, -1), 31.5, 3.4, 5, None, ('glow', 'glowd', 'ice3'))
    for i in range(6):  # stamens
        a = i * pi / 3 + .3; p = (math.cos(a) * 6.4, math.sin(a) * 6.4, 23 + 2.2 * (i % 3)); tube('ice3', [(math.cos(a) * 2.2, math.sin(a) * 2.2, 46), (math.cos(a) * 5.4, math.sin(a) * 5.4, 34), p], .16, 3); rock('core', p, (.62, .62, 1.0), i, 7)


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
    """the frozen wave of the glacier: it broke the corner of the Hold and stands over the hall mid-fall; 80 wide, 38 high"""
    P = [(13, -4), (12, 20), (10, 33), (5, 38), (-2, 39.5), (-10, 37.6), (-16.4, 33), (-20, 27.0), (-15, 28.6), (-8.4, 29), (-1.6, 26), (2.6, 19), (4.2, 12), (2.6, 6), (-3, 2.6), (-10, .8), (-16, -3)]; n = len(P) - 1
    def f(u, v):
        x = -40 + 80 * u; k = (.8 + .28 * min(1, u / .3) ** 1.5 if u < .3 else 1.08 - .66 * ((u - .3) / .7) ** 1.7) + .045 * math.sin(u * 19); i = min(n - 1, int(v * n)); t = v * n - i; y, z = (P[i][q] + (P[i + 1][q] - P[i][q]) * t for q in (0, 1))
        y = (y * (.62 + .4 * min(1, u * 2.4)) if y < 0 else y) + 1.3 * math.sin(u * 17 + z * .06); return (x + 2.2 * math.sin(z * .12 + u * 6) + max(0, z - 20) * .35, y, z * k if z > 0 else z)
    r = random.Random(9); cols = [r.random() for _ in range(27)]  # the ice falls in ribs: one shade from top to foot, not a mosaic
    rib = lambda c, w=.3: (1 - w) * cols[max(0, min(26, int((c.x + 40) / 80 * 26)))] + w * r.random()
    g = lambda u, v: tuple(q + .55 * math.sin(u * a + v * b) for q, a, b in zip(f(u, v), (97, 61, 83), (53, 71, 37)))
    part = lambda a, b, nv, tone: grid(lambda u, v: g(u, (a + (b - a) * v) / n), 26, nv, tone, 0, 7, None, 'uv')
    part(0, 5, 5, lambda nn, t, c: 'snow' if nn.z > .5 and rib(c) < .55 else 'ice2' if rib(c) < .75 else 'ice1')   # its back
    part(5, 7, 2, lambda nn, t, c: 'ice3' if rib(c, .5) < .5 else 'ice2')                                             # the face of the crest
    part(7, 9, 2, lambda nn, t, c: 'ice2' if rib(c) < .5 else 'ice1')                                              # light through the thin ice under it
    part(9, 13, 4, lambda nn, t, c: 'ice1' if rib(c, .15) > .74 else 'deep')                                       # the hollow
    part(13, 16, 3, lambda nn, t, c: 'ice2' if rib(c) < .3 else 'ice1' if rib(c) < .75 else 'snow')
    for u, d in ((0, -1), (1, 1)): e = [Vector(g(u, q / n)) for q in range(n + 1)]; m = sum(e, Vector()) / len(e); add('ice1', e + [m], [(q, q + 1, n + 1) for q in range(n)] + [(n, 0, n + 1)], open_=(d, 0, 0))  # its ends are closed
    s = random.Random(4)
    for u0, L0, n0 in ((.07, 8, 3), (.21, 14, 4), (.4, 5, 2), (.52, 11, 4), (.74, 5, 3)):  # the torn edge: a few heavy clusters of icicles, bare ice between them
        x, y, z = f(u0, 7.2 / n); hull('ICE', [(x + a, y + b, z + c) for a, b, c in ((-3, 3, 3), (3.4, 3, 2.4), (-2.4, -1.4, 2.2), (2.2, -1.6, 2.6), (-1.8, .2, -2.4), (1.6, .6, -1.8), (.2, -1.8, .2))]) if n0 > 2 else None
        for q in range(n0): L = L0 * (1, .45, .7, .25)[q]; icicle((x + (0, 1.9, -1.8, 3.2)[q], y + s.uniform(-.8, .8), z - .6), L, .8 + L * .1, q + n0, None, 5)
    for i, (x, y, z, w) in enumerate(((-30, -6, 5, 5), (-22, -11, 1.4, 4), (-9, -14, .8, 3.6), (7, -15.5, 1.2, 5), (19, -11, 1.6, 4), (30, -7, 4.4, 5.4), (26, -14, .6, 2.6), (-15, 4.2, 15, 4.2), (13, 4.6, 11, 4.8), (-2, -16.5, .5, 2.2))):  # stones of the wall carried by it
        block('slate' if i % 3 else 'trim', (x, y, z), (w * 1.4, w, w * .9), i, None, (17 * i, 23 * i, 41 * i), .09)
    for k in (-1, 1):  # the ends of the torn wall, a slab of its battlement caught in the ice
        plate('slate', [(k * 45, -3), (k * 37, -3), (k * 36, 6), (k * 38.6, 10), (k * 37, 15), (k * 41, 20), (k * 45, 20)], -1, 5); [block('trim', (k * (37.4 + (i % 2) * 1.4), 1, 2.5 + 4 * i), (4, 7, 2.4), i, None, (0, 8 * k * (i % 3 - 1), 0)) for i in range(5)]
    M = at(-12, -2, 33.5, rx=24, ry=-13); box('slate', (0, 0, 0), (15, 4, 4), M); merlons(-7.5, 7.5, 2, 0, 3, 5, M)


def seat():
    """the giants' seat: the commander's statue lies on its side, hides thrown over its waist, its shield is the back of the seat; 24 wide"""
    M = at(-14, 1.6, 3.2, ry=90, s=2.8); knight(M, {'legs': [((-.8, -.5, 2.6), (-.7, .3, 0)), ((.7, -.2, 2.6), (.9, -.3, 0))], 'arms': [((-2.0, -.5, 6.2), (-.9, -1.4, 6.0)), ((2.0, -.6, 6.0), (.7, -1.4, 5.2))], 'head': (6, -16)}, 'trim', 'trim', 'slate', cloak=False)
    hull('fur', [(x, y, z) for x, y, z in ((-2.6, -1.6, 6.6), (5.0, -1.8, 6.6), (-2.2, 4.6, 6.4), (4.6, 4.6, 6.4), (1, 1, 7.4), (-1.6, -2.6, 5.0), (3.6, -2.9, 5.2), (-.6, -3.0, 2.4), (2.6, -3.2, 1.6), (1.2, -3.0, .6))]); hull('hide', [(-4.6, 0, 6.2), (-1.6, -1.8, 6.9), (-4, 4, 6.2), (-1.4, 4, 7), (-3, 1, 7.6), (-4.4, -2.2, 4.0), (-2.6, -2.8, 3.4)])
    TT = at(.6, 6.6, 12.6, rx=-12, ry=9); heater(TT, 5.6); sign('silver', (0, .8), 3.4, -1.0, -.4, TT)
    for x, y, s, q in ((-14, -7, 1.7, 1), (15, -6, 2.2, 2), (11.5, -8, 1.2, 3)): rock('slate', (x, y, s * .4), (s * 1.3, s, s), q)
    tube('wood', [(14.6, 4, -2), (13.2, 2.4, 9), (12.4, 1.6, 15)], [.5, .75, 1.7], 6); [hull('iron', [(12.6 + math.cos(a) * 1.2, 1.8 + math.sin(a) * 1.2, z - .5), (12.6 + math.cos(a) * 1.2, 1.8 + math.sin(a) * 1.2, z + .5), (12.6 + math.cos(a + .6) * 1.3, 1.8 + math.sin(a + .6) * 1.3, z), (12.5 + math.cos(a + .3) * 2.7, 1.7 + math.sin(a + .3) * 2.7, z + .2)]) for a, z in ((0, 13), (2.1, 13.6), (4.2, 12.6), (1, 14.4))]
    mound(-9, 3, 8, 4, 2.2, 4, None, 9, .9)


def flame(m, c, h, w, seed, M=None):
    r = random.Random(seed); hull(m, [(c[0] + math.cos(a) * w * q, c[1] + math.sin(a) * w * q, c[2] + z * h) for i in range(6) for a, q, z in ((i * 1.05, .6, 0), (i * 1.05 + .4, 1.0, .24 + r.uniform(-.06, .06)))] + [(c[0] + r.uniform(-.3, .3) * w, c[1] + r.uniform(-.3, .3) * w, c[2] + h), (c[0] + .4 * w, c[1], c[2] + h * .62), (c[0] - .35 * w, c[1] + .3 * w, c[2] + h * .7)], M)


def bonfire():
    """the giants' fire: roof beams and doors of the Hold stacked in a cone, 15 high, in a ring of its stones"""
    r = random.Random(5)
    for i in range(9):
        a = i * 40 + r.uniform(-9, 9); q = math.radians(a); L = r.uniform(11, 16.5); tube('wood' if i % 3 else 'timber', [(math.cos(q) * 6.4, math.sin(q) * 6.4, -.8), (-math.cos(q) * r.uniform(.4, 1.6), -math.sin(q) * r.uniform(.4, 1.6), L)], [.95, .75], 4, None, .6)
    for i in range(11): a = i * 2 * pi / 11; block('slate' if i % 3 else 'trim', (math.cos(a) * 8.8, math.sin(a) * 8.8, .7), (3.4, 2.4, 2.6), i, None, (r.uniform(-8, 8), 6, math.degrees(a) + 90), .12)
    flame('fire', (0, 0, .4), 9.5, 4.6, 1); flame('fire2', (0, 0, .3), 5.6, 4.9, 2)
    for i, (x, y) in enumerate(((3.6, -2.8), (-3.4, -2.2), (0, -4.2), (2.6, 3.4))): flame('fire' if i % 2 else 'fire2', (x, y, .2), 3.6 + i * .4, 1.5, i + 4)
    hull('hide', [(-8.6, -3, .2), (-15, -5, .2), (-14, 4, .2), (-9, 3.4, .2), (-11, 0, .9), (-13, -2, .8)])


def lean():
    """the giants' shelter: a roof truss dragged from the barracks, hides sewn over it, a bed of furs; 26 wide, 17 high"""
    for x in (-11, 0, 11): tube('timber', [(x, 8, -2), (x * .96, 2, 9), (x * .9, -4.5, 17.2)], .8, 4, None, .7)
    tube('timber', [(-14, -4.2, 16.4), (13.5, -4.4, 17)], .9, 4, None, .7); [tube('wood', [(x, -7 + abs(x) * .1, -3), (x * .92, -4.4, 16.6)], .7, 5) for x in (-12, 12)]
    r = random.Random(3)
    for j in range(3):
        for i in range(4):  # the hides: patches of two colours, each sags
            u0, u1, v0, v1 = i / 4, (i + 1) / 4 + .03, j / 3 - .03, (j + 1) / 3; f = lambda u, v: (-13 + 26 * u, 8.2 - 13 * v + 1.2 * math.sin(u * pi * 4) ** 2 * .6, 1 + 15.6 * max(0, v) ** .85 - 1.1 * math.sin((u * 4 % 1) * pi) + (i + j) % 2 * .25)
            g = lambda a, b: f(u0 + (u1 - u0) * a, v0 + (v1 - v0) * b); m = ('hide', 'fur', 'hide', 'cloth')[(i * 2 + j * 3) % 4 if (i, j) != (2, 1) else 3]
            V = [g(a / 2, b / 2) for b in range(3) for a in range(3)]; F = [(b * 3 + a, b * 3 + a + 1, b * 3 + a + 4, b * 3 + a + 3) for b in range(2) for a in range(2)]; add(m, V, F, open_=(0, -1, -1)); add(m, [(x, y + .1, z + .15) for x, y, z in V], F, open_=(0, 1, 1))
    hull('fur', [(-9, -3, .1), (8, -4, .1), (-10, 4, .1), (9, 4, .1), (-6, -1, 2.2), (5, -2, 2.4), (6, 3, 2.6), (-7, 3, 2.3)]); hull('hide', [(-8.6, 1.4, 2), (-3.4, 1, 2), (-8, 4, 2.4), (-4, 4, 2.4), (-6, 2.4, 4)])
    for x, y, q in ((12.5, -8, 1), (14.5, -5.5, 2)): ringbody('wood', [(0, 0), (1.5, 0), (1.8, 1.7), (1.5, 3.4), (0, 3.4)], 8, at(x, y, 0)); ringbody('iron', [(1.5, .7), (1.75, .7), (1.8, 1.1), (1.5, 1.1)], 8, at(x, y, 0))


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
    for k, p in zip((-1, 1), poses): block('slate', (k * 10.4, -2.6, .6), (6.6, 6.4, 2.6), 4 + k); knight(at(k * 10.4, -2.4, 1.9, s=1.82), p, 'trim', 'trim', 'slate', cloak=p.get('cloak', True)); (p.get('extra') or (lambda M: 0))(at(k * 10.4, -2.4, 1.9, s=1.82))
    fringe(-9, 9, .6, 28.6, 5, seed, None, 2.4, 6)


KN = {  # the poses of the stone knights; left hand at -x
    'bear': {'legs': [((-.8, -.5, 2.6), (-.95, .1, 0)), ((.8, -.1, 2.6), (1.0, .4, 0))], 'arms': [((-2.1, -.2, 9.0), (-1.2, .3, 10.9)), ((2.1, -.3, 8.8), (1.2, .2, 10.8))], 'head': (14, 0), 'cloak': True},
    'kneel': {'hip': 3.3, 'legs': [((-.8, -1.7, 3.2), (-.9, -1.6, 0)), ((.8, -.5, .5), (.9, 1.7, .3))], 'arms': [((-2.0, -.9, 7.2), (-.9, .8, 9.6)), ((2.0, -.6, 4.4), (.9, -1.9, 3.9))], 'head': (18, 12), 'lean': (6, 0, 0), 'footrx': (0, 60), 'extra': lambda M: heater(M @ at(1.6, -2.3, 2.3, rx=-12, rz=10), 1.45, 'slate', 'trim')},
    'turn': {'legs': [((-.8, -.6, 2.6), (-1.0, -.5, 0)), ((.8, .1, 2.6), (1.1, .7, 0))], 'arms': [((-2.3, .2, 6.3), (-2.0, -1.3, 7.4)), ((1.9, .4, 9.1), (.6, .6, 10.9))], 'head': (4, -34), 'lean': (0, 0, -16), 'extra': lambda M: halberd((-2.0, -1.5, 0), (-2.0, -1.2, 10.2), M, 'trim', 'trim', 1.25)},
    'lean': {'legs': [((-.6, -.2, 2.6), (-.7, .1, 0)), ((.9, -.7, 2.6), (1.5, -.5, 0))], 'arms': [((-1.9, .5, 9.2), (-1.5, .9, 10.8)), ((2.1, -.7, 6.1), (1.0, -1.5, 5.5))], 'head': (24, 20), 'lean': (4, 4, 8), 'extra': lambda M: heater(M @ at(1.1, -1.9, 4.2, rx=-4), 1.6, 'slate', 'trim')},
}


def oathwin():
    window((KN['bear'], KN['turn']), 3, ((1.5, 17), ('core', 'lil', 'ice3', 'lil', 'vio', 'ice1', 'vio', 'deep')))


def oathwinb():
    window((KN['lean'], KN['kneel']), 8, ((-2, 12), ('glow', 'ice3', 'ice2', 'lil', 'ice2', 'ice1', 'vio', 'deep')))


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
def bunks(sd=1, out=()):
    """a row of three bunks of two floors, stone ends, blankets under hoar; 27 wide, 13 high"""
    r = random.Random(sd)
    for x in (-13, -4.4, 4.4, 13): box('timber', (x, -.4, 6.2), (.9, .9, 15.4)); box('timber', (x, 7.4, 6.2), (.9, .9, 15.4)); box('wood', (x, 3.5, 2.6), (.6, 7.4, .8)); box('wood', (x, 3.5, 8.6), (.6, 7.4, .8))
    for i, x in enumerate((-8.7, 0, 8.7)):
        for z in (2.4, 8.4):
            if (i, z > 5) in out: hull('wood', [(x + a, y, h) for a, y, h in ((-3.9, 0, z + .4), (3.7, 0, .4), (-3.9, 7, z + .4), (3.7, 7, .4), (-3.9, 0, z - .1), (3.7, 7, -.1))]); continue
            box('wood', (x, 3.5, z + .5), (7.8, 7.6, .5)); box('timber', (x, -.4, z + .9), (7.9, .5, 1.3)); c = r.choice(('cloth', 'fur', 'cloth2')); hull(c, [(x + a, y, h) for a, y, h in ((-3.7, 1, z + .7), (2, 0, z + .7), (-3.7, 6.8, z + .7), (2.4, 6.8, z + .7), (-3.3, 1.6, z + 1.8), (1.6, 1.2, z + 1.6), (-3.2, 6, z + 1.9), (1.6, 6, z + 2.1), (1, -.8, z + .4), (-2.4, -.8, z + r.uniform(-1.4, .6)))])
            hull('snow', [(x + 2.6 + a, 3.5 + b, z + .8 + h) for a in (-.7, 1.1) for b in (-2.2, 2.2) for h in (0, .9)])
    for z in (3, 5, 7): box('timber', (-4.4 + 1.1, -1.0, z), (2.2, .4, .4))
    fringe(-12.6, 12.6, .2, 13.6, 3.4, sd, None, 1.8, 7, 2); mound(-11, -1, 4, 2.4, 1.2, sd, None, 8, .9)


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
    """halberds and shields of the watch on a wall frame, 16 wide, 13 high"""
    for z in (3, 9.4): box('timber', (0, .6, z), (16, .9, .9))
    for k in (-1, 1): box('timber', (k * 7.6, .8, 5.4), (1, 1.2, 14))
    r = random.Random(4)
    for i, x in enumerate((-6, -3.6, -1.2, 5.8)): halberd((x + r.uniform(-.3, .3), -1.3, -.3), (x + r.uniform(-.7, .7), .1, 11.6 + r.uniform(-.6, .4)), None, 'wood', 'steel', 1.3)
    for x, z, s in ((2.6, 7.2, 2.3), (2.3, 2.5, 1.9)): heater(at(x, -.4, z, ry=r.uniform(-8, 8)), s); sign('silver', (x, z + .1), s * .62, -1.0, -.55)
    hull('snow', [(x, y, z) for x in (-8, 8) for y, z in ((.1, 9.8), (1.1, 9.8), (.6, 10.4))]); mound(5, -.5, 4.6, 2, 1.2, 4, None, 8, .9)


def breakout():
    """the north wall of the barracks, kicked in by giants: torn courses, a slope of rubble, the glacier's blue gut behind; 54 wide, 30 high"""
    for k in (-1, 1):
        P = [(27, -3), (13, -3), (11.6, 3), (14.4, 7), (12.4, 11), (15.8, 15), (14, 19.6), (18.6, 23), (17.4, 28), (27, 28)] if k < 0 else [(27, -3), (11, -3), (12.6, 4), (10.4, 8.4), (13.6, 12), (12, 17), (16.4, 20), (15.4, 25), (20, 28), (27, 28)]; plate('slate', [(k * x, z) for x, z in P], -1, 6)
        for i, (x, z) in enumerate(P[1:8]): block('trim' if i % 2 else 'slate', (k * (x + 1.2), -.4, z + 1), (4.4, 3.4, 2.6), i + 7 * k, None, (0, (i % 3 - 1) * 9, 0), .08)
        stones('slate', *((-26, -18) if k < 0 else (18, 26)), 1, 26, -1.1, 8, 3 + k, None, 'dark'); hull('dark', [(k * x, y, z) for x in (14, 27) for y, z in ((-3, -3), (6, -3), (-3, 1), (-1.2, 3), (6, 3))])
    SNOW[0] = .35; r = random.Random(2)
    def tone(n, t, c): q = math.hypot(c.x * .8, c.z - 11) / 17 + r.uniform(-.2, .2); return 'ice2' if q < .42 else 'ice1' if q < .8 else 'deep'
    grid(lambda u, v: (-19 + 38 * u, 13 - 3.5 * abs(2 * u - 1) ** 2 + 1.8 * math.sin(u * 13 + v * 5), -3 + 33 * v), 11, 9, tone, 1.0, 5); fringe(-13, 13, 6, 27, 11, 12, None, 5, 11, 4)
    hull('ICE', [(-13, 9, -3), (12, 9, -3), (-10, -6, -3), (10, -8, -3), (-8, 7, 7), (4, 8, 5), (9, 4, 3.6), (-3, -2, 3), (-11, 2, 4.6)]); SNOW[0] = 0
    for i in range(12): s = r.uniform(1.8, 4.4); block(('slate', 'trim', 'slate', 'dark')[i % 4], (r.uniform(-12, 12), -2.5 - r.uniform(0, 7), s * .3 + (1.6 if i % 3 == 0 else 0)), (s * 1.6, s * 1.1, s), i, None, (r.uniform(-30, 30), r.uniform(-30, 30), r.uniform(0, 180)), .1)
    tube('timber', [(-15, -8, -.6), (-5, 1, 9)], .8, 4); tube('wood', [(10, -11, .4), (17, -3, 6)], .7, 4)


def torch():
    """a giant's torch jammed between fallen stones: a young pine bound with pitch; 13 high, the one warm light of its hall"""
    tube('wood', [(0, 0, -2), (.6, -.3, 5), (1.8, -.6, 10.4)], [.62, .55, .8], 6); tube('iron', [(1.5, -.55, 9.2), (1.95, -.65, 11.2)], [1.05, 1.25], 7); flame('fire', (2.1, -.7, 10.8), 5.0, 1.7, 1); flame('fire2', (2.0, -.7, 10.7), 2.9, 1.8, 2)
    for x, y, s, q in ((-1.8, -.6, 1.9, 1), (1.5, 1.4, 2.1, 2), (.6, -2.0, 1.3, 3)): block('slate' if q % 2 else 'trim', (x, y, s * .35), (s * 1.4, s * 1.2, s), q, None, (10, 14, 40 * q), .1)


def mess():
    """the long table of the watch, one leg gone, the bowls frozen to it; a bench thrown over; 17 wide"""
    M = at(0, 0, 0, ry=6); box('timber', (0, 0, 3.9), (16, 5.2, .7), M); [box('wood', (x, y, 1.6), (.8, .8, 4.6)) for x in (-6.6, 0) for y in (-1.9, 1.9)]; box('wood', (-1, -5.2, 1.7), (13, 1.6, .5)); [box('wood', (x, -5.2, .7), (.6, 1.4, 1.9)) for x in (-6, 4)]; box('wood', (2, 5, .8), (12, .5, 1.7), None, (18, 0, 7))
    for x, y in ((-6, -1), (-3.4, 1.2), (-1, -1.2), (2.4, .8), (5, -1)): ringbody('silver', [(0, 0), (.45, 0), (.8, .55), (0, .5)], 7, M @ at(x, y, 4.25))
    hull('cloth', [(-7.4, -2.8, 4.4), (-3, -2.9, 4.4), (-7.6, 1, 4.4), (-4, .6, 4.4), (-6.6, -3.2, 2.0), (-4.4, -3.2, 2.6)], M); fringe(-7.4, 7.6, -2.3, 3.7, 2.6, 5, M, .9, 6, .6); mound(6, 3, 4, 3, 1.3, 2, None, 8, .9)


# ------------------------------------------------------------------------------------------- the commander's hall
def highchair():
    """the commander's high chair under his standard, which froze in the last gust; 20 wide, 32 high"""
    block('trim', (0, 1.5, -.9), (15, 10, 4.0), 1, None, j=.02); hull('slate', [(x, y, z) for x in (-3.8, 3.8) for y, z in ((-2.2, .9), (4.6, .9), (-2.2, 4.4), (4.6, 4.4))])
    plate('slate', [(-4.2, 1), (4.2, 1), (4.2, 14), (2.6, 17.4), (0, 19), (-2.6, 17.4), (-4.2, 14)], 2.6, 4.8); plate('cloth', [(-2.9, 4.6), (2.9, 4.6), (2.9, 12.8), (0, 15), (-2.9, 12.8)], 2.2, 2.7); sign('silver', (0, 10), 2.1, 1.9, 2.3)
    for k in (-1, 1): block('trim', (k * 4.0, .8, 4), (1.7, 7, 6.2), k + 2); hull('trim', [(k * 4 + a, y, z) for a in (-.8, .8) for y, z in ((-3, 6.4), (3.4, 6.4), (-3.4, 7.4), (3.4, 7.6))]); rock('silver', (k * 4, -3, 7.6), (.8, .9, .8), 2, 9)
    hull('fur', [(-2.9, -2.6, 4.5), (2.9, -2.6, 4.5), (-2.9, 2.2, 4.6), (2.9, 2.2, 4.6), (-2.6, -2, 5.1), (2.6, -2, 5.1), (0, 1, 5.3), (-2, -3.2, 2.6), (1.6, -3.2, 3.2)]); tube('steel', [(-8.4, .8, -3), (-8.4, .6, 31)], .42, 6); rock('silver', (-8.4, .6, 31.6), (.8, .8, 1.3), 3, 8)
    def f(u, v):  # the standard: it streams to the right from its pole, a great S of cloth
        x = -8.4 + 27 * u - 5 * u ** 7 * (1 - abs(2 * v - 1)); return (x, .6 - 2.3 * math.sin(u * 6.6 + v * .8) * u ** .6, 30.6 - 12.4 * v * (1 - .16 * u) + 1.9 * math.sin(u * 6.2 + .3) - 2.2 * u)
    V = [f(i / 12, j / 5) for j in range(6) for i in range(13)]; F = [(j * 13 + i, j * 13 + i + 1, j * 13 + i + 14, j * 13 + i + 13) for j in range(5) for i in range(12)]; B = [q for q in F if (q[0] // 13) in (0, 4)]
    N = [q for q in F if q not in B]; add('cloth', V, N, open_=(0, -1, 0)); add('cloth2', V, B, open_=(0, -1, 0)); add('cloth2', [Vector(v) + Vector((0, .15, 0)) for v in V], F, open_=(0, 1, 0))
    for (u, v), (u2, v2), w in (((.42, .86), (.42, .1), 1.7), ((.39, .84), (.2, .3), 1.4), ((.45, .84), (.65, .28), 1.4)):  # its sign, laid on the cloth
        A, Q = Vector(f(u, v)), Vector(f(u2, v2)); d = Q - A; s = Vector((d.z, 0, -d.x)).normalized() * w; o = Vector((0, -.45, 0)); mid = Vector(f(u + (u2 - u) * .55, v + (v2 - v) * .55)); add('silver', [A + o, mid + s + o, Q + o, mid - s + o, mid + o * 2.2], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], open_=(0, -1, 0))
    s = random.Random(3)
    for i in range(12): u = .08 + .9 * i / 12 + s.uniform(-.02, .02); x, y, z = f(u, .98); icicle((x, y, z + .3), s.uniform(1, 2.4) if i % 3 else s.uniform(3, 5.4), .36 + .1 * (i % 3), i)
    SNOW[0] = .7; hull('ICE', [(5, 6, -3), (12, 6, -3), (5.6, -2, -3), (11, -3, -3), (6, 5, 9), (9, 5, 11), (6.6, -.6, 5), (10, -.8, 4)]); SNOW[0] = 0


def fallen():
    """the Wall of the Fallen: the last fight of the Hold, a giant and five knights shut in the glacier; 68 wide, 33 high, 17 deep. The shapes are
    bodies in three navy tones behind crossing facets, the ice behind them glows only over the giant's shoulder"""
    r = random.Random(11)
    def back(n, t, c): q = math.hypot((c.x - 2) * .72, (c.z - 17)) / 15 + r.uniform(-.22, .22); return 'ice2' if q < .52 else 'ice1' if q < 1.15 else 'deep'
    grid(lambda u, v: (-33 + 66 * u, 11 + 1.6 * math.sin(u * 15 + v * 4) - 5 * abs(2 * u - 1) ** 3, -3 + 37 * v), 15, 9, back, 1.0, 3)
    TONE[0] = K.shade
    giant(at(5, 4, 0, s=2.05, rz=12), {'legs': [((-1.4, -1.5, 2.5), (-1.9, -1.4, 0)), ((1.4, .3, 2.3), (2.2, 1.0, 0))], 'arms': [((-3.6, -1.6, 7.0), (-4.0, -2.6, 4.7)), ((3.7, .3, 10.2), (2.6, .6, 13.2))], 'lean': (13, -5, 10), 'head': (16, 22)})
    tube('wood', [(5 + 6.6, 4.6, 24.2), (5 + 1.4, 5.2, 29.4), (5 - 4.6, 5.6, 31.6)], [.9, 1.3, 2.6], 7)  # the club behind his head
    knight(at(-7.4, .6, 0, s=1.5, rz=66), {'hip': 4.3, 'legs': [((-.8, -1.6, 2.7), (-.9, -1.7, 0)), ((.8, .7, 2.3), (.9, 2.4, .1))], 'arms': [((-1.6, -1.9, 6.6), (-.6, -2.9, 7.9)), ((1.8, -.6, 5.7), (.7, -1.3, 5.9))], 'lean': (12, 0, 0), 'head': (-14, 0), 'sweep': 1.6}); halberd((-14.6, .6, 5.4), (.6, 1.6, 18.6), None, 's', 's', 1.7)
    knight(at(-17.6, 5.4, 0, s=1.42, rz=56), {'hip': 4.6, 'legs': [((-.9, -1.1, 2.5), (-1.1, -.9, 0)), ((.8, .4, 2.4), (1.1, 1.4, 0))], 'arms': [((-1.9, -1.2, 6.2), (-.7, -2.1, 6.9)), ((2.1, .5, 8.9), (1.0, .6, 10.8))], 'lean': (4, 0, -14), 'head': (-10, -8), 'sweep': .8}); heater(at(-15.0, 2.4, 9.8, rz=48, rx=-6), 2.5, 's', 's'); halberd((-13.4, 6.2, 11), (-21.6, 4.4, 20.6), None, 's', 's', 1.3)
    knight(at(-26, 2.0, 0, s=1.45, rz=40), {'hip': 3.1, 'legs': [((-.8, -1.7, 3.0), (-.9, -1.7, 0)), ((.8, -.4, .5), (.9, 1.8, .3))], 'arms': [((-1.8, -1.3, 5.2), (-.7, -2.3, 5.7)), ((1.8, -.8, 4.0), (1.4, -2.0, 2.4))], 'lean': (20, 6, 0), 'head': (22, 0), 'footrx': (0, 55)}); heater(at(-23.8, -1.6, 6.6, rz=36, rx=-10), 2.4, 's', 's')
    knight(at(18.6, 1.4, 0, s=1.5, rz=-70), {'hip': 4.7, 'legs': [((-.9, -.9, 2.6), (-1.0, -1.4, 0)), ((.8, .5, 2.4), (.9, 1.7, 0))], 'arms': [((-1.8, .6, 9.0), (-.5, .9, 10.8)), ((1.9, .5, 9.1), (.5, .7, 10.4))], 'lean': (-10, 0, 0), 'head': (-6, 0), 'sweep': 1.2}); halberd((14.4, 1.6, 14.0), (25.6, 2.2, 21.0), None, 's', 's', 1.8)
    knight(at(27.4, 5.4, 0, s=1.35, rz=-46), {'hip': 4.8, 'legs': [((-.8, -.6, 2.6), (-.9, -.2, 0)), ((.8, -.2, 2.5), (1.0, .7, 0))], 'arms': [((-2.0, -.8, 6.3), (-1.0, -1.9, 7.2)), ((2.0, -.2, 6.0), (1.6, -1.6, 5.4))], 'lean': (8, 0, 10), 'head': (4, 6)}); heater(at(24.6, 3.0, 8.6, rz=-50, rx=-4), 2.3, 's', 's')
    TONE[0] = None
    # dark ice over the feet, facets that cross the shapes, a heavy ragged frame rooted in the rock
    def foot(u, v): x = -33 + 66 * u; h = 4.2 + 1.6 * math.sin(x * .33) + 1.1 * math.sin(x * .8 + 2) + 5 * abs(2 * u - 1) ** 4; return (x, -4 + 8.6 * v ** 1.6 + .8 * math.sin(x * .6), -3 + (h + 3) * v ** .8)
    grid(foot, 17, 3, lambda n, t, c: 'deep' if t > .5 or r.random() < .45 else 'ice1', .6, 5)
    for x, z, w, h, a, y in ((-21.6, 4.6, 4.4, 7, 24, -2.2), (-12.6, 3.6, 3.4, 6.4, -20, -2.6), (-1.6, 5.4, 3.4, 10, 12, -1.6), (11.6, 4.8, 4.2, 8, -26, -1.2), (23, 4.6, 3.8, 7, 18, -1.6)):
        M = at(x, y, z, ry=a); q = random.Random(int(x * 7)); O = [(-w * .5, -h * .4), (w * .2, -h * .55), (w * .55, -h * .1), (w * .3, h * .45), (-w * .15, h * .56), (-w * .55, h * .15)]; V = [(u, q.uniform(-.2, .2), v) for u, v in O] + [(q.uniform(-.4, .4), -1.2, q.uniform(-1, 1))] + [(u * .9, 1.4, v * .9) for u, v in O]
        add(lambda n, t, c: 'ice1' if n.x < -.05 else 'deep', V, [(i, (i + 1) % 6, 6) for i in range(6)] + [(i, (i + 1) % 6, 7 + (i + 1) % 6, 7 + i) for i in range(6)] + [tuple(range(7, 13))], M)
    SNOW[0] = .4; BIAS[0] = -.12
    for k in (-1, 1):
        q = random.Random(4 + k)  # the sides: ribs of ice of uneven height, one before another
        for x, y, w, h in ((34.5, 4, 5.2, 37), (29.6, 1.6, 4.0, 24 + 5 * k), (33.6, -3.4, 4.2, 17 - 4 * k), (27.6, -4.2, 3.0, 9 + 3 * k), (31, -7, 3.2, 5.4)):
            hull('ICE', [(k * x + math.cos(a) * w * g * q.uniform(.82, 1.14), y + math.sin(a) * w * g * q.uniform(.8, 1.1), z * q.uniform(.94, 1.04)) for a in [n * 1.05 + g_ for n in range(6) for g_ in (0,)] for g, z in ((1.05, -3), (.92, h * .45), (.5, h * .86))] + [(k * x + q.uniform(-1, 1), y + 1, h)])
    for x, w, h, s_ in ((-24, 6, 25, 1), (-13, 7, 28, 2), (-1, 7, 30.4, 3), (11, 7, 29, 4), (22, 7, 26, 5)): q = random.Random(s_); hull('ICE', [(x + a * w * q.uniform(.85, 1.15), y + q.uniform(-.6, .6), z + q.uniform(-1, 1)) for a in (-1, -.35, .4, 1) for y, z in ((10, 35), (-3 - s_ % 2 * 1.6, 34.6), (-4.6 - s_ % 2 * 1.4, 31.4), (-1.6, h + abs(a) * 2.2), (6, h + 2))])
    SNOW[0] = 0; fringe(-24, 24, .4, 28.6, 9, 21, None, 4, 15, 4); BIAS[0] = 0


def maptable():
    """the table of the campaign: the Peaks carved in stone and snow, little towers and pennons; 19 wide"""
    box('timber', (0, 0, 3.9), (18, 12, .8)); box('wood', (0, 0, 4.5), (19, 13, .7)); [box('wood', (x, y, 1.4), (1.5, 1.5, 5)) for x in (-7.6, 7.6) for y in (-4.6, 4.6)]; box('paper', (0, 0, 4.95), (17.6, 11.6, .3)); r = random.Random(6)
    for x, y, w, h in ((-5, 2.4, 3.6, 6), (-1.4, 3.2, 3, 7.6), (2.6, 2.6, 3.4, 5.4), (5.4, 3.8, 1.8, 3.4), (-7, -.8, 1.8, 2.6)):
        n = 7; O = [(x + math.cos(i * 2 * pi / n) * w * r.uniform(.75, 1.1), y + math.sin(i * 2 * pi / n) * w * .72 * r.uniform(.8, 1.1)) for i in range(n)]; top = (x + r.uniform(-.4, .4), y, 5 + h); mid = [(x + (a - x) * .42 * r.uniform(.8, 1.2), y + (b - y) * .42, 5 + h * r.uniform(.45, .62)) for a, b in O]
        add('slate', [(a, b, 4.9) for a, b in O] + mid, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], open_=None if False else (0, 0, 1)); add('snow', mid + [top], [(i, (i + 1) % n, n) for i in range(n)], open_=(0, 0, 1))
    tube('ice2', [(-8, -4, 5.0), (-3, -2.6, 5.0), (1, -3.6, 5.0), (8, -2.4, 5.0)], .5, 4)
    for x, y, m in ((-3.4, -1.2, 'cloth'), (1.6, -1.2, 'cloth'), (4.4, -4.2, 'fire'), (6.4, -3.6, 'fire'), (-6, -3.4, 'cloth')): tube('silver', [(x, y, 5), (x, y, 7.4)], .09, 3); add(m if m == 'cloth' else 'hide', [(x, y, 7.4), (x + 1.4, y - .2, 7.0), (x, y, 6.5), (x + .3, y + .12, 7)], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)])
    for x, y in ((0, -3), (-1.2, 0)): block('trim', (x, y, 5.6), (.9, .9, 1.4), 2); block('trim', (x, y, 6.5), (1.2, 1.2, .4), 3)
    box('lamp', (7.4, 1.2, 6.2), (1.1, 1.1, 1.7)); box('wood', (7.4, 1.2, 5.3), (1.6, 1.6, .3)); hull('wood', [(7.4 + a, 1.2 + b, z) for a, b, z in ((-.9, -.9, 7), (.9, -.9, 7), (.9, .9, 7), (-.9, .9, 7), (0, 0, 7.8))])
    ringbody('wood', [(0, 0), (1.5, 0), (1.5, .5), (0, .5)], 8, at(-11.4, -2, 2.4)); [tube('wood', [(-11.4 + math.cos(a) * 1.2, -2 + math.sin(a) * 1.2, -.4), (-11.4 + math.cos(a) * .6, -2 + math.sin(a) * .6, 2.5)], .2, 4) for a in (0, 2.1, 4.2)]


def archive():
    """the shelves of the Guard: rolled maps, helmets of old commanders, a chest; 22 wide, 17 high"""
    for x in (-10.6, -3.6, 3.6, 10.6): box('timber', (x, 2, 7.2), (.9, 4.4, 17.4))
    for z in (1, 5.4, 9.8, 14.2): box('wood', (0, 2, z), (22, 4.4, .6))
    box('dark', (0, 4.2, 7.6), (22, .5, 16)); r = random.Random(4)
    for x0, z in ((-10, 5.8), (-3, 1.4), (4.2, 9.9), (4.2, 1.4), (-10, 10.2)):
        for i in range(5): a = x0 + 1 + (i % 3) * 1.6 + (i > 2) * .8; tube('paper', [(a, .1 + r.uniform(-.5, .3), z + .8 + (i > 2) * 1.25), (a, 3.6, z + .8 + (i > 2) * 1.25)], .7, 6)
    for x, z in ((-1.6, 5.7), (1.6, 5.7), (0, 10.1), (7, 5.7)): H = at(x, 1.6, z, s=1.5); loft('steel', [(0, 0, .04, .55, .56), (.6, 0, 0, .68, .74), (1.3, 0, .02, .62, .7), (1.9, 0, .12, .2, .24)], 7, H); box('void', (0, -.6, 1.0), (.95, .3, .16), H)
    box('wood', (12, -2.4, 1.2), (5, 3.4, 3), None, (0, 0, -16)); hull('timber', [(12 + a, -2.4 + b, z) for a in (-2.4, 2.4) for b, z in ((-1.7, 2.7), (1.7, 2.7), (-1, 3.8), (1, 3.8))]); fringe(-10, 10, .6, 14, 4, 5, None, 1.6, 7, 1); mound(-9, -1.5, 5, 3, 1.6, 3, None, 8, .9)


def brazier():
    """a basket of the blue fire of the Guard, 9.6 high"""
    for i in range(3): a = i * 2.1 + .5; tube('iron', [(math.cos(a) * 2.4, math.sin(a) * 2.4, -.5), (math.cos(a) * .9, math.sin(a) * .9, 3.6), (math.cos(a) * 1.9, math.sin(a) * 1.9, 6.6)], .24, 4)
    ringbody('iron', [(0, 4.8), (1.3, 4.8), (2.2, 6.6), (1.7, 6.6), (0, 5.6)], 8); [box('iron', (math.cos(a) * 2, math.sin(a) * 2, 7.1), (.34, .34, 1.5)) for a in [i * pi / 4 for i in range(8)]]; flame('blue', (0, 0, 5.8), 4.4, 1.5, 3); flame('blue2', (0, 0, 5.8), 2.2, 1.6, 4)


# ---------------------------------------------------------------------------------------------- the gate, and small things
def portgate():
    """the inner face of the Hold's gate over the way out: two flanking towers, the portcullis drawn up and frozen there; 46 wide, 31 high, 24 clear"""
    for k in (-1, 1):
        M = at(k * 18, 1, 0); ringbody('dark', [(0, -3), (7.6, -3), (7.2, 1), (6, 3.6), (0, 3.6)], 8, M @ at(rz=22.5)); ringbody('slate', [(0, 3.6), (6, 3.6), (5.9, 22), (0, 22)], 8, M @ at(rz=22.5)); ringbody('trim', [(0, 21), (6, 21), (7.2, 23), (7.2, 24.2), (0, 24.2)], 8, M @ at(rz=22.5)); slit(0, 9, -5.6, M, 4.6); slit(0, 17, -5.55, M, 3.4)
        for a in (-45, 0, 45): merlons(-2.4, 2.4, 24.2, -5.6, 1, 6 + k, M @ at(rz=a), 3.4, 3.4, 2.2); stones('slate', -2, 2, 4, 21, -5.7, 3, 40 + a + k, M @ at(rz=a), 'dark')
    box('slate', (0, 4, 25), (25, 5, 6)); archstones('trim', 24.6, 15.4, -1.6, 6, 9, 2.8, None, .5); merlons(-10, 10, 28, 1, 4, 7, None, 3, 3, 2.4, (1,))
    for x in range(-10, 11, 4): box('iron', (x, .4, 22), (.95, .95, 11 - abs(x) * .16)); hull('iron', [(x + a, .4 + b, 16.6 + abs(x) * .08) for a in (-.4, .4) for b in (-.4, .4)] + [(x, .4, 15.0 + abs(x) * .08)])
    for z in (19.2, 22.6): box('iron', (0, .2, z), (22, .6, .8))
    SNOW[0] = .3; hull('ICE', [(x, y, z) for x, y, z in ((-11, -1.2, 24.4), (4, -1.6, 24.8), (-11.6, 2, 26), (6, 2, 26), (-9, -2.4, 21), (-3, -2.0, 22.4), (-11.4, 0, 19.4), (2, -1.0, 23))]); fringe(-11.4, 11.4, -.4, 20.6, 4.2, 14, None, 2.8, 9, 2); SNOW[0] = 0


def sentinel():
    """a knight of the watch who froze at his post: he stands in a split block of ice; 13 high"""
    TONE[0] = K.shade; knight(at(0, 1.2, .8, s=1.05), {'legs': [((-.8, -.2, 2.6), (-.9, .1, 0)), ((.8, -.4, 2.6), (1.0, -.2, 0))], 'arms': [((-2.0, -.3, 6.1), (-.9, -1.4, 5.6)), ((2.1, -.2, 6.2), (1.9, -1.3, 7.6))], 'head': (10, 14)}); heater(at(-1.0, -.7, 4.8), 1.8, 's', 's'); halberd((2, -.2, .6), (2.1, .2, 12.6), None, 's', 's', 1.2); TONE[0] = None
    r = random.Random(3); grid(lambda u, v: (-5 + 10 * u, 4.4 - 2.2 * abs(2 * u - 1) ** 2, -3 + (17 - 5 * abs(2 * u - 1.1)) * v), 5, 6, lambda n, t, c: 'ice2' if math.hypot(c.x, c.z - 8) < 4 + r.uniform(-1, 1) else 'ice1' if r.random() < .6 else 'deep', .5, 3); SNOW[0] = .4; BIAS[0] = -.05
    hull('ICE', [(-6.4, 5, -3), (-2.8, 5, -3), (-6.8, -3, -3), (-3.2, -4, -3), (-4.0, -2.6, 5), (-5.8, -1.6, 9), (-4.6, 3, 12), (-3.2, 1, 7)]); hull('ICE', [(6.4, 5, -3), (3.2, 5, -3), (7, -3, -3), (3, -4.4, -3), (3.8, -2.8, 3.4), (5.8, -1.4, 7), (5.2, 3, 13.4), (3.6, 2.4, 11)]); hull('ICE', [(-4, 5, 12), (4.8, 5, 13), (-3, 0, 13.4), (3.6, 0, 14), (0, 1, 17), (-1, 5, 17), (2, -.6, 12.8)]); hull('ICE', [(-4, 3, -3), (4, 3, -3), (-4, -4, -3), (4, -4.6, -3), (-2.6, -2.6, 1.7), (2, -3, 1.3), (0, 2, 2.2)]); SNOW[0] = 0; BIAS[0] = 0


def windlass():
    """the windlass of the portcullis with its chain, and a sled of the watch; 14 wide"""
    for x in (-3.6, 3.6): hull('timber', [(x + a, y, z) for a in (-.6, .6) for y, z in ((-2.6, -1), (3, -1), (-.8, 6), (1.2, 6))])
    ringbody('wood', [(0, -3.4), (1.5, -3.4), (1.5, 3.4), (0, 3.4)], 8, at(0, .2, 4.8, ry=90)); ringbody('iron', [(1.5, -1), (1.9, -1), (1.9, 1), (1.5, 1)], 8, at(0, .2, 4.8, ry=90))
    for a in (20, 110): box('timber', (5.2, .2, 4.8), (.6, .6, 9), None, (a, 0, 0))
    for i in range(6): box('iron', (0, .8 + .55 * i, 6.6 + 3 * i), (.4 if i % 2 else 1.1, .9 if i % 2 else .4, 2.4), None, (-10, 0, 0))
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


def floe():
    """a sheet of frozen melt on the floor, 24 across, with drifted snow at one edge (fine)"""
    r = random.Random(5); n = 13; O = [(math.cos(2 * pi * i / n) * 12 * r.uniform(.72, 1.12), math.sin(2 * pi * i / n) * 8.4 * r.uniform(.75, 1.1)) for i in range(n)]; I = [(x * .5 * r.uniform(.8, 1.2), y * .5 * r.uniform(.8, 1.2)) for x, y in O]
    V = [(x, y, -.4) for x, y in O] + [(x * .96, y * .96, .2) for x, y in O] + [(x, y, .3) for x, y in I] + [(0, 0, .3)]; F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
    add(lambda nn, t, c: ('deep', 'ice1', 'ice1', 'ice2')[r.randrange(4)], V, F, open_=(0, 0, 1)); add('snow', [(-12, -2, -.3), (-6, -8, -.3), (0, -7.6, -.3), (-3, -4, .42), (-8, 0, .42), (-11, 4, -.3)], [(0, 1, 3, 4), (1, 2, 3), (0, 4, 5)], open_=(0, 0, 1))


def snowfield():
    """blown snow on the floor, two long tongues, 46 x 22, 0.4 high in the middle (fine)"""
    r = random.Random(12)
    for cx, cy, a, b, n, rz in ((-3, 0, 20, 8.5, 19, 6), (13, 7, 11, 4, 13, -14)):
        M = at(cx, cy, 0, rz=rz); q = [r.uniform(.9, 1.06) * (1 + .13 * math.sin(4 * pi * i / n + a) + .08 * math.sin(6 * pi * i / n)) for i in range(n)]; O = [(math.cos(2 * pi * i / n) * a * q[i], math.sin(2 * pi * i / n) * b * q[i]) for i in range(n)]
        V = [(x, y, -.45) for x, y in O] + [(x * .93, y * .9, .1) for x, y in O] + [(x * .5, y * .45, r.uniform(.28, .42)) for x, y in O] + [(0, 0, .4)]; add('snow', V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)], M, open_=(0, 0, 1))


_ICE1 = {'deep': 'ice1', 'ice3': 'ice2'}; _HOAR = {'ice1': 'snow', 'ice2': 'snow', 'ice3': 'snow', 'deep': 'snow'}
MERGES = {  # close colours share one mesh: model -> {colour: the colour it is drawn with}
    'curtain': {'void': 'slate', 'dark': 'slate'}, 'curtainb': {'void': 'slate', 'dark': 'slate', 'silver': 'trim'}, 'curtainx': {'void': 'slate', 'dark': 'slate', **_ICE1}, 'tower': {'void': 'dark'}, 'towerx': {'void': 'slate', 'dark': 'slate', **_ICE1},
    'gate': {'void': 'slate', 'dark': 'slate'}, 'gatex': {'void': 'slate', 'dark': 'slate', **_ICE1}, 'portgate': {'void': 'void', 'dark': 'slate', **_ICE1}, 'arcade': {'dark': 'void', 'silver': 'trim'}, 'arcadex': {'dark': 'void', **_ICE1}, 'truss': {'dark': 'timber', 'iron': 'timber'},
    'roots': _ICE1, 'rosette': {'dark': 'slate', **_ICE1}, 'keep': {'void': 'dark', 'ice3': 'snow'}, 'well': {'slate': 'trim', 'snow': 'ice2', **_ICE1}, 'hang': _ICE1, 'floe': {'deep': 'ice1', 'ice2': 'ice1', 'ice3': 'ice1'}, 'rubble': {'dark': 'slate', **_HOAR},
    'wave': {}, 'seat': {'dark': 'slate', 'iron': 'silver', 'steel': 'silver', 'wood': 'hide', **_HOAR}, 'lean': {'iron': 'wood', 'cloth': 'fur'},
    'oathwin': {'silver': 'trim', 'dark': 'slate', 'steel': 'slate'}, 'oathwinb': {'silver': 'trim', 'dark': 'slate', 'steel': 'slate'}, 'bigshield': {'dark': 'slate', 'snow': 'ice2', **_ICE1}, 'oathsword': {'snow': 'ice3', 'cloth': 'steel'}, 'oathring': {'dark': 'slate'}, 'standards': {'iron': 'timber', **_HOAR},
    'bunks': {'timber': 'wood', 'cloth2': 'cloth', **_HOAR}, 'bunksx': {'timber': 'wood', 'cloth2': 'cloth', **_HOAR}, 'armourstand': {'void': 'wood', 'timber': 'wood', 'silver': 'steel', **_HOAR}, 'rack': {'timber': 'wood', 'silver': 'steel', **_HOAR}, 'mess': {'timber': 'wood', **_HOAR},
    'breakout': {'dark': 'slate', 'wood': 'timber', 'ice3': 'snow'}, 'torch': {'trim': 'slate', 'iron': 'wood'},
    'highchair': {'steel': 'silver', 'snow': 'ice2', **_ICE1}, 'fallen': {'snow': 'ice3'}, 'maptable': {'trim': 'slate', 'ice1': 'ice2', 'deep': 'ice2', 'ice3': 'snow', 'timber': 'wood', 'hide': 'paper'}, 'archive': {'void': 'wood', 'dark': 'wood', 'timber': 'wood', **_HOAR},
    'windlass': {'timber': 'wood', **_HOAR}, 'lantern': {'iron': 'wood', 'hide': 'wood', **_HOAR}, 'sentinel': {'snow': 'ice2', **_ICE1},
}
MODELS = {f.__name__: f for f in (curtain, curtainb, curtainx, tower, towerx, gate, gatex, arcade, arcadex, truss, flower, roots, rosette, keep, well, wave, seat, bonfire, lean, rubble, steps, oathwin, oathwinb, bigshield, oathsword, oathring, standards,
                                  bunks, bunksx, armourstand, rack, breakout, torch, mess, highchair, fallen, maptable, archive, brazier, portgate, sentinel, windlass, lantern, hang, floe, snowfield, pennant, crest)}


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
