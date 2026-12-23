import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jad import Bow, Crossbow, bridge, keys

HEADER = """Venom Arrow v1a (animacje.venomArrow, R06): from the pouch, round the corner. The left foot slides out wide and the
whole body coils to the right, over the bent right leg: the bolt head goes down into the pouch held out at the right hip
(0.13) and is pressed in and held, the eyes on it (0.175). Then the body uncoils, the wet nose sweeps low past the knee
(0.25) onto the line (0.33). At the release (0.36) the crossbow is level at the target from the low side lunge, the chest
leaning to the right as if round a corner. A short dry kick straight back (0.41), the body sinks back (0.51), feet home.
Main keys: the same with a bow, the right hand dips the arrow itself, held at the hip with the elbow out (0.12-0.18), and draws low.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms: jad.py)."""
META = {"recover": 0.3, "release": 0.36, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RF, LF = (0.62, -1.95, -0.22), (-1.25, -1.95, -0.3)
LU = (-0.75, -1.76, -0.15)

rows = [
 (0.07, "the left foot slides out, the arrow goes to the hip", "out", (-8, -3, -0.16), (-22, -8, 6), (-0.85, 0.2, -0.95), (10, 10, 0), (1.25, 0.2, 0.0), (1.35, 0.85, 0.35), RF, LU, 0.2),
 (0.12, "DIP: the arrowhead in the pouch at the right hip", "out", (-30, -5, -0.4), (-62, -13, 20), (-0.45, 0.05, -1.3), (14, 30, 0), (1.2, -0.05, 0.15), (1.95, 0.6, 0.9), RF, LF),
 (0.18, "pressed in and held", "linear", (-32, -6, -0.47), (-64, -15, 24), (-0.45, 0.0, -1.3), (14, 30, 0), (1.2, -0.2, 0.15), (1.95, 0.5, 0.9), RF, LF),
 (0.26, "the wet arrow on the string", "inOut", (-20, -5, -0.46), (-44, -12, 20), (0.0, 0.3, -1.65), (4, 30, 0), (0.5, 0.4, -0.95), (1.3, 0.5, 0.1), RF, LF),
 (0.32, "drawn low", "inOut", (-20, -4, -0.5), (-52, -8, 24), (0.15, 0.35, -1.85), (0, 32, 0), (0.92, 0.8, -0.05), (0.95, 0.95, 0.95), RF, LF),
 (0.36, "RELEASE: low over the right leg", "inOut", (-20, -4, -0.52), (-53, -8, 24), (0.15, 0.35, -1.87), (0, 32, 0), (0.9, 0.8, 0.04), (0.92, 0.95, 1.0), RF, LF),
 (0.42, "the string hand slips off down and back", "snap", (-22, -2, -0.52), (-55, -4, 25), (0.15, 0.32, -1.85), (4, 32, 0), (1.15, 0.25, 1.1), (0.95, 0.9, 1.0), RF, LF),
 (0.52, "watching it land, still low", "inOut", (-16, -4, -0.46), (-46, -8, 19), (-0.05, 0.25, -1.7), (12, 28, 0), (1.35, -0.1, 0.7), (1.2, 0.7, 0.8), RF, LF),
 (0.64, "back out of the crouch", "inOut", (-6, -2, -0.12), (-18, -4, 4), (-0.8, 0.15, -0.95), (8, 10, 0), (1.2, 0.0, 0.25), (1.15, 0.75, 0.4), RF, LU, 0.4),
 (0.71, "feet home", "inOut", (-2, 0, -0.04), (-6, 0, 0), (-0.92, -0.06, -0.45), (6, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
LOOK = [(-25, -20), (-38, -50), (-38, -50), (-10, -15), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 5, LOOK)

print("== crossbow")
xrows = [
 (0.06, "the left foot slides out, the crossbow swings across", "out", (-14, -3, -0.18), (-28, -6, 8), (-0.3, 0.5, -1.2), (22, 0, -8), (1.1, 0.1, -0.5), (1.4, 0.75, 0.2), RF, LU),
 (0.13, "DIP: the bolt head in the pouch out by the right hip", "out", (-42, -5, -0.4), (-74, -11, 20), (0.64, 1.0, -0.36), (31, -30, -83), (1.58, 0.05, -0.2), (1.7, 0.75, 0.5), RF, LF),
 (0.175, "pressed in and held, the whole body coiled over it", "linear", (-44, -6, -0.47), (-76, -13, 24), (0.64, 0.88, -0.33), (36, -30, -85), (1.58, -0.08, -0.2), (1.7, 0.65, 0.5), RF, LF),
 (0.25, "uncoiling: the wet nose sweeps low past the knee", "in", (-28, -5, -0.48), (-50, -11, 20), (0.4, 0.72, -1.05), (24, -5, -42), (0.75, 0.25, -0.75), (1.5, 0.55, 0.1), RF, LF),
 (0.33, "onto the line", "out", (-13, -4, -0.51), (-22, -9, 16), (0.15, 0.42, -1.4), (2, 20, -2), ("stock", -0.3, -0.06), (1.35, 0.65, 0.0), RF, LF),
 (0.36, "RELEASE: level, low, leaning round the corner", "linear", (-12, -4, -0.52), (-20, -9, 16), (0.15, 0.38, -1.44), (0, 25, 0), ("stock", -0.3, -0.06), (1.35, 0.65, 0.0), RF, LF),
 (0.41, "a short dry kick", "out", (-14, -2, -0.55), (-30, -5, 18), (0.26, 0.54, -1.1), (-14, 20, 0), ("stock", -0.3, -0.06), (1.35, 0.8, 0.15), RF, LF),
 (0.51, "sinking back behind the corner, the nose down, the eyes on the prey", "inOut", (-18, -5, -0.58), (-30, -12, 21), (0.03, 0.3, -1.28), (16, 14, 0), ("stock", -0.3, -0.06), (1.45, 0.5, 0.15), RF, LF),
 (0.59, "round the ribs", "linear", (-12, -3, -0.35), (-23, -7, 12), (-0.25, 0.3, -1.2), (12, 5, 0), (0.7, 0.2, -0.65), (1.35, 0.6, 0.1), (0.62, -1.95, -0.22), (-1.0, -1.86, -0.22)),
 (0.66, "out of the crouch", "inOut", (-7, -2, -0.14), (-14, -4, 4), (-0.65, 0.2, -1.0), (12, 0, 0), (0.95, 0.05, -0.3), (1.15, 0.7, 0.2), RF, LU, 0.35),
 (0.73, "feet home", "inOut", (-2, 0, -0.04), (-5, 0, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.1), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
X = keys(Crossbow(), xrows, 5, LOOK[:8] + [(0, 0)] + LOOK[8:], "forward")
bridge(X, 0, "l")
bridge(X, 8, "l")
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": X}]
