import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serie import Bow, Crossbow, keys

HEADER = """Double Shot v1a (animacje.doubleShot): shooting on the march. Every arrow has its own step and its own side. The left knee
drives up (0.07), the left foot stamps and the first arrow leaves (0.16) with the chest turned right, the bow leaning over
to the right. The feet change over in the air (0.25), the right foot stamps out wide and the second arrow leaves (0.31)
with the chest turned left, the bow upright and only a short draw to the breastbone; the hand flies open to the right.
Three arrows (5A): the feet change over once more, the third (0.46) is the first pose again, deeper and longer. Crossbow: the
same steps with both hands on it, a short kick after every shot, the right hand hauls the lever while the feet are up.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms: serie.py)."""
META = {"recover": 0.25, "release": 0.16, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RB, LF = (0.62, -1.85, 0.8), (-0.36, -1.95, -0.85)   # shots 1 and 3: the left foot leads
RF, LB = (0.88, -1.95, -0.55), (-0.72, -1.9, 0.4)     # shot 2: the right foot leads, wide (two legs from behind)
RA, LA = (0.55, -1.3, -0.4), (-0.42, -1.75, 0.0)      # changing over: the right knee drives up

one = [
 (0.07, "the left knee drives up, the bow swings onto the line", "out", (-14, 0, 0.05), (-24, -4, 0), ("arm", -36, -5, 20), (4, 15, 0), (0.0, 0.85, -1.05), (1.05, 1.0, -0.25), (0.4, -1.95, 0.05), (-0.36, -1.25, -0.75)),
 (0.125, "drawn while the foot falls", "inOut", (-17, -6, 0.0), (-44, -12, 4), ("arm", -24, -18, 6), (2, 36, 0), (0.45, 1.22, -0.45), (0.85, 1.6, 0.4), (0.52, -1.9, 0.5), (-0.36, -1.65, -0.9)),
 (0.16, "RELEASE 1: the left foot stamps, the chest right", "out", (-19, -9, -0.2), (-52, -15, 8), ("arm", -20, -20, 2), (0, 42, 0), (0.5, 1.2, -0.25), (0.75, 1.65, 0.7), RB, LF),
]
swap = [
 (0.195, "the string hand springs back", "out", (-18, -7, -0.12), (-51, -10, 7), ("arm", -25, -19, 5), (4, 40, 0), (1.05, 1.2, 0.5), (0.95, 1.6, 0.4), (0.6, -1.75, 0.6), (-0.36, -1.92, -0.7)),
 (0.25, "the feet change over in the air, the next arrow on the string", "inOut", (-2, -2, 0.12), (-12, -4, 0), ("arm", -30, 0, 14), (2, 6, 0), (0.05, 0.95, -0.95), (1.1, 1.05, -0.35), RA, LA),
]
two = (0.31, "RELEASE 2: the right foot stamps, the chest left", "out", (11, -7, -0.24), (17, -13, -9), ("arm", -30, 0, 8), (0, -10, 0), (0.1, 1.05, -0.75), (1.25, 1.3, -0.45), RF, LB)
rows = one + swap + [two,
 (0.37, "the string hand flies open to the right", "out", (11, -4, -0.3), (20, -8, -11), ("arm", -26, 0, 6), (4, -12, 0), (1.65, 1.35, -0.5), (1.35, 1.35, -0.3), RF, LB),
 (0.42, "held a beat", "inOut", (10, -3, -0.25), (15, -7, -8), ("arm", -32, 0, 10), (8, -10, 0), (1.65, 0.95, -0.4), (1.35, 1.15, -0.15), RF, LB),
 (0.515, "the feet come back under", "inOut", (6, 0, 0.0), (6, -2, 0), ("arm", -58, 4, 20), (8, -4, 0), (1.3, 0.25, -0.2), (1.2, 0.8, 0.05), (0.5, -1.95, -0.3), (-0.42, -1.72, 0.2)),
 (0.59, "feet home", "inOut", (2, 0, -0.04), (2, 0, 0), (-0.92, -0.06, -0.45), (6, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
KEYS = keys(Bow(), rows, 2)
RB3, LF3 = (0.7, -1.85, 0.95), (-0.4, -1.95, -1.1)
RE, LE = (0.55, -1.95, 0.35), (-0.36, -1.72, -0.4)
three = one + swap + [two,
 (0.345, "the string hand flies open", "out", (10, -5, -0.16), (17, -9, -9), ("arm", -26, 0, 6), (4, -10, 0), (1.45, 1.2, -0.55), (1.3, 1.25, -0.3), (0.82, -1.92, -0.45), (-0.65, -1.75, 0.25)),
 (0.4, "the feet change over again, the last arrow on the string", "inOut", (-8, -3, 0.12), (-18, -6, 0), ("arm", -30, -2, 14), (2, 12, 0), (0.05, 0.95, -0.95), (1.1, 1.05, -0.35), (0.5, -1.75, 0.1), (-0.4, -1.3, -0.5)),
 (0.46, "RELEASE 3: the left foot stamps deeper", "out", (-20, -11, -0.42), (-54, -19, 10), ("arm", -18, -20, 2), (0, 48, 0), (0.52, 1.0, -0.2), (0.75, 1.5, 0.75), RB3, LF3),
 (0.52, "the string hand springs back", "out", (-20, -8, -0.46), (-55, -13, 11), ("arm", -24, -19, 5), (5, 46, 0), (1.05, 1.15, 0.95), (0.85, 1.4, 0.75), RB3, LF3),
 (0.58, "held a beat", "inOut", (-18, -7, -0.4), (-48, -11, 8), ("arm", -30, -15, 8), (8, 38, 0), (1.2, 0.75, 0.75), (0.95, 1.2, 0.65), RB3, LF3),
 (0.665, "the feet come back under", "inOut", (-10, -1, -0.02), (-18, -3, 2), ("arm", -58, 0, 20), (8, 10, 0), (1.25, 0.15, 0.15), (1.15, 0.8, 0.25), RE, LE),
 (0.74, "feet home", "inOut", (-2, 0, -0.04), (-4, 0, 0), (-0.92, -0.06, -0.45), (6, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
print("== three")
KEYS3 = keys(Bow(), three, 2)

ST = ("stock", -0.42, -0.06)
xone = [
 (0.07, "the left knee drives up, the crossbow swings across", "out", (-8, 0, 0.05), (-14, -4, 0), ("stock", 1.45), (10, 10, 0), (0.4, 0.55, -0.85), (1.15, 0.75, 0.0), (0.4, -1.95, 0.05), (-0.36, -1.25, -0.75)),
 (0.125, "onto the line while the foot falls", "inOut", (-15, -6, 0.0), (-12, -12, 4), ("stock",), (3, 30, 0), ST, (1.2, 1.0, -0.1), (0.52, -1.9, 0.5), (-0.36, -1.65, -0.9)),
 (0.16, "RELEASE 1: the left foot stamps, the chest right", "out", (-17, -9, -0.2), (-14, -15, 8), ("stock",), (0, 38, 0), ST, (1.25, 1.1, -0.05), RB, LF),
]
xswap = [
 (0.195, "a short kick, the hand on the lever", "out", (-16, -5, -0.12), (-17, -8, 8), ("stock",), (-13, 34, 0), ("stock", -0.5, 0.05), (1.25, 1.2, 0.1), (0.6, -1.75, 0.6), (-0.36, -1.92, -0.7)),
 (0.25, "the feet change over in the air, the lever hauled back", "inOut", (0, -2, 0.12), (-10, -4, 0), ("stock",), (9, 5, 0), (0.6, 0.95, -0.55), (1.25, 1.05, 0.1), RA, LA),
]
xtwo = (0.31, "RELEASE 2: the right foot stamps, the chest left", "out", (11, -7, -0.24), (11, -13, -9), ("stock",), (0, -30, 0), ST, (1.15, 1.2, -0.55), RF, LB)
xrows = xone + xswap + [xtwo,
 (0.37, "the kick: the nose up, the shoulders back", "out", (11, -2, -0.3), (17, -5, -10), ("stock",), (-16, -28, 0), ST, (1.2, 1.2, -0.4), RF, LB),
 (0.42, "back on the line", "inOut", (10, -3, -0.25), (10, -8, -7), ("stock",), (6, -22, 0), ST, (1.2, 1.0, -0.3), RF, LB),
 (0.515, "the feet come back under", "inOut", (6, 0, 0.0), (4, -2, 0), ("stock", 1.45), (12, -5, 0), (0.75, 0.3, -0.5), (1.15, 0.75, 0.0), (0.5, -1.95, -0.3), (-0.42, -1.72, 0.2), 0.2),
 (0.59, "feet home", "inOut", (2, 0, -0.04), (2, 0, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.1), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
print("== crossbow")
X = keys(Crossbow(), xrows, 2, mode="forward")
xthree = xone + xswap + [xtwo,
 (0.345, "a short kick, the hand on the lever", "out", (10, -3, -0.16), (15, -6, -9), ("stock",), (-13, -26, 0), ("stock", -0.5, 0.05), (1.25, 1.2, -0.2), (0.82, -1.92, -0.45), (-0.65, -1.75, 0.25)),
 (0.4, "the feet change over again, the lever hauled back", "inOut", (-6, -3, 0.12), (-14, -6, 0), ("stock",), (9, 8, 0), (0.6, 0.95, -0.5), (1.25, 1.05, 0.15), (0.5, -1.75, 0.1), (-0.4, -1.3, -0.5)),
 (0.46, "RELEASE 3: the left foot stamps deeper", "out", (-18, -11, -0.42), (-14, -19, 11), ("stock",), (0, 44, 0), ST, (1.3, 0.95, 0.0), RB3, LF3),
 (0.52, "the kick", "out", (-19, -5, -0.46), (-19, -8, 12), ("stock",), (-17, 40, 0), ST, (1.3, 1.1, 0.15), RB3, LF3),
 (0.58, "back on the line", "inOut", (-17, -7, -0.4), (-12, -12, 9), ("stock",), (6, 34, 0), ST, (1.3, 0.85, 0.05), RB3, LF3),
 (0.665, "the feet come back under", "inOut", (-8, -1, -0.02), (-10, -3, 2), ("stock", 1.45), (12, 5, 0), (0.8, 0.25, -0.4), (1.15, 0.75, 0.05), RE, LE, 0.2),
 (0.74, "feet home", "inOut", (-2, 0, -0.04), (-3, 0, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.1), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
print("== crossbow three")
X3 = keys(Crossbow(), xthree, 2, mode="forward")
VARIANTS = [
    {"weapon": "crossbow", "hits": 3, "mode": "forward", "keys": X3},
    {"weapon": "crossbow", "mode": "forward", "keys": X},
    {"hits": 3, "keys": KEYS3},
]
