import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fan import Bow, Crossbow, keys, stretch, turn, R0, L0

HEADER = """Volley v1a (animacje.volley): "the scythe". A broad straddle, the bow lying flat at the breastbone; the body mows from 30 degrees left
to 30 right in four hard beats (0.22, 0.34, 0.46, 0.58 = arrows 1, 3, 5, 7). At every beat the hips drop, the string hand
strikes the chest and bounces open to the right (+0.045), then lays the next arrow on while the body swings on. After the
last one the swing runs out and the hand stays open (0.70). Eight arrows (5A): the same beats on a clock that ends at 0.64.
Crossbow: held flat at the hip in both hands, a kick after every beat, the right hand hauls the lever out to the right, 36 left to 9 right.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms: ../doubleShot/serie.py, legs: ../frostTrap/noga.py, fan.py)."""
META = {"recover": 0.25, "release": 0.22, "hit": 0.22, "run": True}
MODE = "upright"
MAIN = "l"
OUT = (42, 42)
RF, LF = (0.98, -1.95, -0.12), (-0.98, -1.95, -0.36)
RU, LU = (0.7, -1.85, 0.0), (-0.75, -1.8, -0.25)
#        aim, hips yaw, chest yaw, chest lean right
BEATS = [(30, 10, 8, -12), (10, 0, -16, -4), (-10, -14, -40, 5), (-30, -28, -60, 14)]
T = [0.22, 0.34, 0.46, 0.58]


def mix(p, q, u):
    return tuple(x + (y - x) * u for x, y in zip(p, q))


def bow(t, name, ease, b, lift, lean, hand, elbow, pitch=0, hl=-3, fore=-18, rf=RF, lf=LF):
    a, h, c, r = b
    return (t, name, ease, (h, hl, lift, r * .4), (c, lean, r), ("arm", fore, a - 38, 14), (pitch, -88, a), turn(hand, a), turn(elbow, a), rf, lf)


FAR, OPEN, NOCK = ("draw", 1.0, 0.2), (1.5, 1.4, 0.35), ("draw", 0.22, 0.0)
rows = [
 (0.07, "drops into the straddle, the bow swings flat to the left", "out", (6, -2, -0.1, 0), (4, -8, -4), ("arm", -38, 0, 30), (4, -60, 25), (0.1, 0.7, -0.85), (1.05, 1.0, -0.3), RU, LU),
 bow(0.15, "the first arrow drawn at the left edge, the hips still high", "out", BEATS[0], -0.17, -8, ("draw", 0.6, 0.05), (0.95, 1.5, 0.1)),
 bow(0.22, "RELEASE 1", "inOut", BEATS[0], -0.52, -11, FAR, (1.2, 1.35, 0.45)),
]
for i in range(3):
    t, n = T[i], T[i + 1]
    rows += [
     bow(t + 0.045, "the string hand bounces off", "linear", BEATS[i], -0.57, -5, OPEN, (1.2, 1.55, 0.15), 5),
     bow(t + 0.085, "the next arrow on the string", "linear", mix(BEATS[i], BEATS[i + 1], .5), -0.42, -9, NOCK, (0.95, 1.15, -0.35)),
     bow(n, f"RELEASE {i + 2}", "linear", BEATS[i + 1], -0.52, -11, FAR, (1.2, 1.35, 0.45)),
    ]
E4 = BEATS[3]
rows += [
 bow(0.63, "the string hand flies out, the swing runs on", "linear", (-36, -31, -65, 14), -0.6, -7, (1.5, 1.4, 0.5), (1.25, 1.6, 0.3), 6),
 bow(0.7, "held", "inOut", (-34, -29, -60, 12), -0.54, -7, (1.5, 1.05, 0.45), (1.25, 1.4, 0.3), 8),
 (0.79, "up", "inOut", (-10, -1, -0.16, 0), (-20, -3, 3), ("arm", -55, -4, 20), (8, -20, -6), (1.25, 0.1, 0.1), (1.15, 0.75, 0.15), (0.6, -1.85, 0.15), (-0.55, -1.8, -0.12)),
 (0.87, "feet home", "inOut", (-2, 0, -0.04, 0), (-4, 0, 0), (-0.92, -0.06, -0.45), (6, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
KEYS = keys(Bow(), rows, 2, OUT, [(0, r[6][2] * .6) for r in rows])

XB = [(36, 12, 12, -12), (20, 4, -6, -5), (5, -5, -22, 2), (-9, -14, -36, 7)]
ST = ("stock", -0.42, -0.06)


def xb(t, name, ease, b, lift, lean, hand, elbow, pitch=0, rf=RF, lf=LF):
    a, h, c, r = b
    at = ("stock", 0.65 + a / 90, -0.38)
    free = hand is LEVER  # the lever's place is given in the world, not in the frame of the shot
    return (t, name, ease, (h, -3, lift, r * .4), (c, lean, r), at, (pitch, 6, a), hand if free else turn(hand, a), elbow if free else turn(elbow, a), rf, lf)


print("== crossbow")
LEVER, LELB = (1.5, 0.65, -0.05), (1.3, 1.0, 0.5)  # out to the right, in the player's sight
xrows = [
 (0.07, "drops into the straddle, the crossbow swings to the left", "out", (6, -2, -0.1, 0), (4, -8, -4), ("stock", 1.45), (10, 0, 20), (0.4, 0.5, -0.8), (1.15, 0.75, 0.0), RU, LU),
 xb(0.15, "levelled at the left edge, the hips still high", "out", XB[0], -0.17, -7, ST, (1.2, 0.9, 0.0), 3),
 xb(0.22, "RELEASE 1", "inOut", XB[0], -0.52, -11, ST, (1.2, 0.9, 0.05)),
]
for i in range(3):
    t, n = T[i], T[i + 1]
    xrows += [
     xb(t + 0.03, "the kick", "linear", XB[i], -0.58, -4, ST, (1.25, 1.0, 0.1), -12),
     xb(t + 0.075, "the lever hauled back", "linear", mix(XB[i], XB[i + 1], .5), -0.42, -7, LEVER, LELB, 4),
     xb(n, f"RELEASE {i + 2}", "linear", XB[i + 1], -0.52, -11, ST, (1.2, 0.9, 0.05)),
    ]
xrows += [
 xb(0.61, "the last kick, the swing runs on", "linear", (-11, -15, -38, 8), -0.6, -4, ST, (1.25, 1.0, 0.15), -15),
 xb(0.655, "the lever hauled once more", "out", (-12, -16, -39, 9), -0.55, -5, LEVER, LELB, 2),
 xb(0.72, "held", "inOut", (-10, -15, -37, 8), -0.54, -8, LEVER, LELB, 6),
 (0.79, "up", "inOut", (-10, -1, -0.16, 0), (-16, -3, 3), ("stock", 1.45), (12, 0, -6), (0.8, 0.2, -0.4), (1.15, 0.7, 0.05), (0.6, -1.85, 0.15), (-0.55, -1.8, -0.12), 0.2),
 (0.87, "feet home", "inOut", (-2, 0, -0.04, 0), (-3, 0, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.1), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
X = keys(Crossbow(), xrows, 2, OUT, [(0, r[6][2] * .6) for r in xrows], mode="forward")
VARIANTS = [
    {"weapon": "crossbow", "hits": 8, "mode": "forward", "keys": stretch(X)},
    {"weapon": "crossbow", "mode": "forward", "keys": X},
    {"hits": 8, "keys": stretch(KEYS)},
]
