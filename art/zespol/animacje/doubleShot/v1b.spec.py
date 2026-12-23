import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serie import Bow, Crossbow, keys

HEADER = """Double Shot v1b (animacje.doubleShot): two sides. The feet stand close and stay put, the body drops low and slips like a
boxer: ducked to the left with the bow lying flat (0.16), over the middle with the second arrow already in the fingers
(0.235, no reaching for the quiver), ducked to the right with the bow upright (0.31); the string hand opens low. Three
arrows (5A): back to the left, lower than before (0.46), and the hand flies up. Crossbow: the same slips with both
hands on it, on edge to the left and flat to the right, the right hand works the lever over the middle, the kick goes
into the leg that carries the weight.
Generated: tools/anim/film/kin.py build v1b.spec.py (arms: serie.py)."""
META = {"recover": 0.25, "release": 0.16, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RF, LF = (0.42, -1.95, -0.25), (-0.42, -1.95, -0.65)  # narrow, both feet stand from the first shot to the last
RU, LU = (0.4, -1.82, -0.15), (-0.4, -1.8, -0.4)

one = [
 (0.07, "drops, the bow swings flat out to the left", "out", (-10, -4, -0.18, -7), (-18, -10, -12), ("arm", -34, -2, 20), (4, -45, 0), (0.0, 0.8, -0.95), (1.0, 1.15, -0.2), RU, LU),
 (0.125, "drawn", "inOut", (-9, -7, -0.42, -14), (-33, -15, -26), ("arm", -20, -16, 8), (0, -78, 0), (0.12, 0.95, -0.5), (0.65, 1.75, 0.2), RF, LF),
 (0.16, "RELEASE 1: ducked to the left, the bow lying flat", "out", (-9, -7, -0.5, -17), (-36, -15, -32), ("arm", -16, -20, 4), (0, -86, 0), (0.15, 0.9, -0.3), (0.6, 1.85, 0.45), RF, LF),
]
over = (0.235, "over to the other side, the second arrow already in the fingers", "inOut", (-9, -8, -0.4, 0), (-26, -15, 0), ("arm", -26, -6, 12), (0, -15, 0), (0.05, 0.75, -1.0), (1.05, 0.9, -0.35), RF, LF)
two = (0.31, "RELEASE 2: ducked to the right, the bow upright", "out", (-10, -7, -0.5, 17), (-42, -13, 32), ("arm", -30, 0, 4), (0, 8, 0), (0.95, 0.75, -0.15), (1.5, 0.8, 0.7), RF, LF)
rows = one + [over, two,
 (0.37, "the string hand opens low", "out", (-10, -5, -0.56, 18), (-43, -10, 34), ("arm", -32, 0, 6), (4, 10, 0), (1.8, 0.2, 0.75), (1.55, 0.7, 0.6), RF, LF),
 (0.42, "held", "inOut", (-9, -5, -0.48, 15), (-38, -10, 27), ("arm", -35, 0, 8), (8, 10, 0), (1.7, 0.05, 0.55), (1.5, 0.65, 0.45), RF, LF),
 (0.515, "up", "inOut", (-6, -2, -0.12, 4), (-16, -4, 6), ("arm", -58, 0, 18), (8, 6, 0), (1.3, 0.0, 0.2), (1.2, 0.75, 0.3), (0.4, -1.8, -0.12), (-0.4, -1.95, -0.65)),
 (0.59, "feet home", "inOut", (-2, 0, -0.04, 0), (-5, 0, 0), (-0.92, -0.06, -0.45), (6, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
KEYS = keys(Bow(), rows, 2)
back = (0.385, "back again, the third arrow from the fingers", "inOut", (-9, -8, -0.42, 0), (-26, -15, 0), ("arm", -26, -6, 12), (0, -15, 0), (0.05, 0.75, -1.0), (1.05, 0.9, -0.35), RF, LF)
three = one + [over, two, back,
 (0.46, "RELEASE 3: left again, almost on the knee", "out", (-9, -9, -0.68, -21), (-36, -18, -39), ("arm", -14, -20, 4), (0, -88, 0), (0.05, 0.65, -0.3), (0.45, 1.7, 0.4), RF, LF),
 (0.52, "the string hand flies up", "out", (-10, -7, -0.72, -22), (-39, -14, -41), ("arm", -19, -18, 6), (4, -86, 0), (1.0, 2.0, 0.65), (0.55, 1.7, 0.5), RF, LF),
 (0.58, "held", "inOut", (-9, -7, -0.6, -17), (-34, -13, -32), ("arm", -26, -8, 8), (8, -66, 0), (1.15, 1.7, 0.6), (0.75, 1.6, 0.5), RF, LF),
 (0.665, "up", "inOut", (-6, -2, -0.14, -4), (-14, -4, -6), ("arm", -48, 22, 14), (8, -8, 0), (1.3, 0.3, 0.2), (1.15, 0.9, 0.3), (0.4, -1.8, -0.12), (-0.4, -1.95, -0.65)),
 (0.74, "feet home", "inOut", (-2, 0, -0.04, 0), (-4, 0, 0), (-0.92, -0.06, -0.45), (6, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
print("== three")
KEYS3 = keys(Bow(), three, 2)

ST = ("stock", -0.42, -0.06)
xone = [
 (0.07, "drops, the crossbow swings out to the left", "out", (-6, -4, -0.18, -7), (-10, -10, -12), ("stock", 1.15), (8, -20, 0), (0.1, 0.55, -0.95), (1.05, 0.9, -0.25), RU, LU),
 (0.125, "onto the line", "inOut", (-10, -7, -0.42, -14), (-16, -15, -26), ("stock", 1.15, None), (2, -45, 0), ST, (0.8, 1.3, -0.35), RF, LF),
 (0.16, "RELEASE 1: ducked to the left", "out", (-10, -7, -0.5, -17), (-16, -15, -32), ("stock", 1.45, None), (0, -58, 0), ST, (0.75, 1.4, -0.35), RF, LF),
]
xover = (0.235, "over to the other side, the hand works the lever", "inOut", (-12, -5, -0.4, 0), (-20, -10, 0), ("stock",), (-5, -5, 0), (0.45, 0.85, -0.6), (1.2, 1.0, 0.0), RF, LF)
xtwo = (0.31, "RELEASE 2: ducked to the right", "out", (-14, -7, -0.5, 17), (-28, -13, 32), ("stock",), (0, 8, 0), ST, (1.5, 0.75, -0.05), RF, LF)
xrows = xone + [xover, xtwo,
 (0.37, "the kick goes into the right leg", "out", (-16, -3, -0.57, 18), (-34, -7, 34), ("stock",), (-15, 10, 0), ST, (1.5, 0.75, 0.15), RF, LF),
 (0.42, "back on the line", "inOut", (-14, -5, -0.49, 15), (-26, -11, 27), ("stock",), (7, 8, 0), ST, (1.45, 0.65, 0.0), RF, LF),
 (0.515, "up", "inOut", (-5, -2, -0.12, 4), (-10, -4, 6), ("stock", 1.45), (12, 8, 0), (0.85, 0.15, -0.4), (1.15, 0.75, 0.05), (0.4, -1.8, -0.12), (-0.4, -1.95, -0.65), 0.2),
 (0.59, "feet home", "inOut", (-2, 0, -0.04, 0), (-4, 0, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.1), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
print("== crossbow")
X = keys(Crossbow(), xrows, 2, mode="forward")
xback = (0.385, "back again, the lever once more", "inOut", (-12, -5, -0.42, 0), (-20, -10, 0), ("stock",), (-5, -5, 0), (0.45, 0.85, -0.6), (1.2, 1.0, 0.0), RF, LF)
xthree = xone + [xover, xtwo, xback,
 (0.46, "RELEASE 3: left again, almost on the knee", "out", (-10, -9, -0.68, -21), (-16, -18, -39), ("stock", 1.45, None), (0, -64, 0), ST, (0.6, 1.2, -0.45), RF, LF),
 (0.52, "the kick", "out", (-12, -4, -0.73, -22), (-24, -10, -41), ("stock",), (-15, -60, 0), ST, (0.7, 1.3, -0.25), RF, LF),
 (0.58, "back on the line", "inOut", (-10, -7, -0.6, -17), (-15, -13, -32), ("stock",), (7, -46, 0), ST, (0.8, 1.15, -0.3), RF, LF),
 (0.665, "up", "inOut", (-4, -2, -0.14, -4), (-6, -4, -6), ("stock", 1.45), (12, -8, 0), (0.75, 0.25, -0.45), (1.1, 0.8, 0.0), (0.4, -1.8, -0.12), (-0.4, -1.95, -0.65), 0.2),
 (0.74, "feet home", "inOut", (-2, 0, -0.04, 0), (-3, 0, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.1), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
print("== crossbow three")
X3 = keys(Crossbow(), xthree, 2, mode="forward")
VARIANTS = [
    {"weapon": "crossbow", "hits": 3, "mode": "forward", "keys": X3},
    {"weapon": "crossbow", "mode": "forward", "keys": X},
    {"hits": 3, "keys": KEYS3},
]
