import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fan import Bow, Crossbow, keys, stretch, turn, R0, L0

HEADER = """Volley v1b (animacje.volley): "three handfuls". The string hand goes over the shoulder to the quiver, tall on straight legs (0.08), and
brings a handful of arrows to the string; the body stabs down and forward and the handful leaves (0.22, arrows 1-3). Twice more:
tall at the quiver (0.30, 0.48), down with a stamp of the right foot (0.40, 0.58). The fan goes from 8 degrees right to 36 left
and every stamp is lower and wider; the last one stops dead (0.63), wide open, the string hand flung out. Eight arrows (5A):
the same on a clock that ends at 0.64. Crossbow: both hands on it at every shot, a kick, bolts from the quiver.
Generated: tools/anim/film/kin.py build v1b.spec.py (arms: ../doubleShot/serie.py, fan.py)."""
META = {"recover": 0.25, "release": 0.22, "hit": 0.22, "run": True}
MODE = "upright"
MAIN = "l"
LF = (-0.36, -1.95, -0.36)
#        aim, hips yaw, chest yaw, chest lean right, right foot
BEATS = [(-8, -24, -48, 8, (0.4, -1.95, 0.8)), (14, -10, -34, 0, (0.78, -1.95, 0.75)), (36, 8, -14, -10, (1.15, -1.95, 0.45))]
T = [0.22, 0.40, 0.58]


def bow(t, name, ease, b, lift, lean, hand, elbow, pitch=0, cant=8, up=0.0, bend=4, hl=-2, fore=-26):
    a, h, c, r, f = b
    return (t, name, ease, (h, hl, lift, 0), (c, lean, r), ("arm", fore, a - 14, bend), (pitch, cant, a), hand, elbow, (f[0], f[1] + up, f[2]), LF)


def mix(p, q, u):
    return tuple(mix(x, y, u) if isinstance(x, tuple) else x + (y - x) * u for x, y in zip(p, q))


def full(a):
    return turn((0.35, 1.2, 0.3), a), turn((1.15, 1.5, 0.75), a)


def nock(a):
    return turn((0.15, 1.1, -0.92), a), turn((1.05, 1.35, -0.35), a)


QUIVER, FQ = (1.05, 2.45, 0.5), (1.35, 2.0, 0.45)
rows = [
 (0.08, "up on the toes, the string hand over the shoulder at the quiver", "out", (-10, 2, 0.12, 0), (-16, 5, -6), ("arm", -50, 0, 20), (8, 6, 4), QUIVER, FQ, (0.36, -1.8, 0.35), (-0.36, -1.85, -0.2)),
 bow(0.15, "a handful of arrows on the string", "inOut", BEATS[0], -0.02, -6, *nock(-8), 2, up=0.12, bend=12),
 bow(0.22, "RELEASE 1", "out", BEATS[0], -0.34, -14, *full(-8), hl=-5),
]
for i in range(2):
    t, a = T[i], BEATS[i][0]
    n = BEATS[i + 1][0]
    rows += [
     bow(t + 0.04, "the string hand flies open", "linear", BEATS[i], -0.36, -8, (1.45, 1.75, 0.5), (1.3, 1.5, 0.45), 4, hl=-4),
     bow(t + 0.085, "tall again, the hand at the quiver", "inOut", mix(BEATS[i], BEATS[i + 1], .3), -0.08, 5, QUIVER, FQ, 8, up=0.2, bend=14, hl=1),
     bow(t + 0.14, "the next handful on the string", "linear", mix(BEATS[i], BEATS[i + 1], .75), -0.14, -6, *nock(a + (n - a) * .75), 3, up=0.25, bend=12),
     bow(T[i + 1], f"RELEASE {i + 2}: the right foot stamps", "linear", BEATS[i + 1], -0.38 - .1 * i, -14, *full(n), hl=-5),
    ]
rows += [
 bow(0.63, "stops dead, wide open, the string hand flung out", "linear", BEATS[2], -0.56, -12, (1.75, 1.55, 0.5), (1.4, 1.5, 0.35), 2, hl=-5),
 bow(0.72, "held", "inOut", BEATS[2], -0.5, -10, (1.75, 1.3, 0.45), (1.4, 1.35, 0.3), 5, hl=-4),
 (0.81, "the foot comes back", "inOut", (2, 0, -0.08, 0), (-6, -3, -2), ("arm", -55, 10, 20), (8, 6, 8), (1.35, 0.25, 0.2), (1.25, 0.8, 0.2), (0.6, -1.75, 0.2), (-0.36, -1.9, -0.2)),
 (0.89, "feet home", "inOut", (0, 0, -0.04, 0), (-2, 0, 0), (-0.92, -0.06, -0.45), (6, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
KEYS = keys(Bow(), rows, 2, None, [(0, r[6][2] * .6) for r in rows])

XB = [(-4, -14, -32, 4, BEATS[0][4]), (16, -4, -22, 0, BEATS[1][4]), (36, 8, -10, -10, BEATS[2][4])]
ST = ("stock", -0.42, -0.06)


QX = (1.28, 2.3, 0.45)


def xb(t, name, ease, b, lift, lean, hand, elbow, pitch=0, up=0.0, hl=-2):
    a, h, c, r, f = b
    return (t, name, ease, (h, hl, lift, 0), (c, lean, r), ("stock", 0.65 + a / 80, 0.0), (pitch, 4, a), hand, elbow, (f[0], f[1] + up, f[2]), LF)


def held(a):
    return ST, turn((1.25, 1.3, 0.1), a)


def laid(a):
    return ("stock", -0.2, 0.1), turn((1.1, 1.35, -0.3), a)


print("== crossbow")
xrows = [
 (0.08, "up on the toes, the right hand over the shoulder at the quiver", "out", (-10, 2, 0.12, 0), (-16, 5, -6), ("stock", 1.25), (10, 4, 4), QX, FQ, (0.36, -1.8, 0.35), (-0.36, -1.85, -0.2)),
 xb(0.15, "a bolt laid on the stock", "inOut", XB[0], -0.02, -6, *laid(-4), 3, 0.12),
 xb(0.22, "RELEASE 1", "out", XB[0], -0.34, -14, *held(-4), hl=-5),
]
for i in range(2):
    t, a = T[i], XB[i][0]
    n = XB[i + 1][0]
    xrows += [
     xb(t + 0.03, "the kick", "linear", XB[i], -0.38, -6, *held(a), -13, hl=-3),
     xb(t + 0.085, "tall again, the hand at the quiver", "linear", mix(XB[i], XB[i + 1], .3), -0.08, 5, QX, FQ, 4, 0.2, 1),
     xb(t + 0.14, "the next bolt laid on", "linear", mix(XB[i], XB[i + 1], .75), -0.14, -6, *laid(a + (n - a) * .75), 3, 0.25),
     xb(T[i + 1], f"RELEASE {i + 2}: the right foot stamps", "linear", XB[i + 1], -0.38 - .1 * i, -14, *held(n), hl=-5),
    ]
xrows += [
 xb(0.63, "stops dead, one hard kick", "out", XB[2], -0.58, -5, *held(36), -17, hl=-3),
 xb(0.72, "back on the line, held", "inOut", XB[2], -0.5, -12, *held(36), 5, hl=-4),
 (0.81, "the foot comes back", "inOut", (2, 0, -0.08, 0), (-6, -3, -2), ("stock", 1.45), (12, 4, 8), (0.8, 0.25, -0.4), (1.15, 0.75, 0.05), (0.6, -1.75, 0.2), (-0.36, -1.9, -0.2), 0.2),
 (0.89, "feet home", "inOut", (0, 0, -0.04, 0), (-2, 0, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.1), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
X = keys(Crossbow(), xrows, 2, None, [(0, r[6][2] * .6) for r in xrows], mode="forward")
VARIANTS = [
    {"weapon": "crossbow", "hits": 8, "mode": "forward", "keys": stretch(X)},
    {"weapon": "crossbow", "mode": "forward", "keys": X},
    {"hits": 8, "keys": stretch(KEYS)},
]
