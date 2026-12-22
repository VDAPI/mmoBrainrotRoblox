import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from niebo import Bow, Crossbow, keys

HEADER = """Arrow Rain v1a (animacje.arrowRain, R04): the diagonal. The right foot steps back while the string hand takes a
handful of arrows from the quiver (0.09-0.15); the bow, low in front, sweeps up in one arc and is drawn on the way (0.22).
At the release (0.30) the weight sits on the bent right leg, the chest leans back and the bow points about 48 degrees up,
the string hand exactly behind it on the line of the shot, forward over the target, never behind the back. The string hand springs back and falls open, the bow stays in the sky
(0.47), then everything comes down. Crossbow variant: the same arc with the stock in the right shoulder.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms: ../piercingArrow/ramie.py, niebo.py)."""
META = {"recover": 0.3, "hit": 0.3, "release": 0.3, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RU = (0.46, -1.7, 0.4)
RF, LF = (0.74, -1.95, 0.88), (-0.52, -1.95, -0.7)
LU = (-0.38, -1.78, -0.4)

# bow: (elevation of the upper arm, yaw, elbow bend), (-elevation of the shot, 0, 0)
rows = [
 (0.09, "the right foot steps back, the hand at the quiver, the bow low", "out", (-6, 0, -0.08), (-28, -4), (-52, 4, 14), (16, 0, 0), (1.05, 1.75, 0.45), (1.45, 1.6, 0.0), RU, L0, 0.4),
 (0.16, "a handful of arrows on the string, the bow at the knees", "inOut", (-10, -4, -0.34), (-34, -10), (-42, 0, 8), (12, 0, 0), (0.1, 0.25, -0.95), (1.4, 0.6, -0.5), RF, LU),
 (0.22, "the bow sweeps up, drawn on the way", "inOut", (-12, 4, -0.32), (-16, 0), (0, -22, 6, 6, 4), (-26, 0, 0), ("draw", 0.7), (1.5, 1.0, -0.4), RF, LF),
 (0.27, "full draw at the sky", "out", (-14, 10, -0.44), (-4, 6), (25, -26, 6, 8, 6), (-44, 0, 0), ("draw", 0.95), (1.5, 0.95, -0.25), RF, LF),
 (0.3, "RELEASE: one diagonal into the sky, forward", "inOut", (-14, 12, -0.5), (-2, 9), (28, -26, 6, 8, 6), (-48, 0, 0), ("draw", 1.06), (1.5, 0.9, -0.2), RF, LF),
 (0.36, "the string hand springs open", "inOut", (-14, 13, -0.54), (-26, 13), (31, -18, 5, 7, 5), (-52, 0, 0), (1.15, 0.35, 0.55), (1.45, 0.75, 0.4), RF, LF),
 (0.47, "the hand falls, the bow stays in the sky", "inOut", (-12, 8, -0.36), (-28, 10), (27, -8, 5, 6, 4), (-48, 0, 0), (1.3, -0.25, 0.75), (1.25, 0.45, 0.8), RF, LF),
 (0.6, "the bow comes down after the arrows", "inOut", (-7, 1, -0.24), (-26, 2), (-30, 8, 10), (-12, 0, 0), (1.1, -0.15, 0.3), (1.1, 0.65, 0.4), RU, LF, 0.2),
 (0.67, "the right foot home, the left one lifts", "inOut", (-4, 0, -0.14), (-15, 0), (-56, 6, 14), (0, 0, 0), (1.08, -0.12, 0.12), (1.08, 0.75, 0.25), R0, LU, 0.4),
 (0.75, "feet home", "inOut", (-2, 0, -0.04), (-6, 0), (-72, 4, 16), (8, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
LOOK = [(0, 0), (-5, 0), (15, 0), (28, 0), (30, 0), (30, 0), (24, 0), (8, 0), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 4, LOOK)

print("== crossbow")
H = Crossbow()
P = (0.62, 1.42, -0.46)
xrows = [
 (0.09, "the right foot steps back, the crossbow low", "out", (-8, 0, -0.08), (-16, -2), (-0.5, 0.1, -0.95), (20, 0, 0), (0.75, 0.05, -0.5), (1.15, 0.6, 0.1), RU, L0, 0.3),
 (0.155, "gathered low, the bolts on the string", "inOut", (-14, -4, -0.32), (-24, -10), (-0.1, 0.2, -1.25), (24, 0, 0), (0.3, 0.3, -1.0), (1.15, 0.6, -0.1), RF, LU),
 (0.22, "the crossbow sweeps up", "inOut", (-16, 4, -0.3), (-30, 6), (0.05, 1.1, -1.4), (-14, 0, 0), (0.25, 1.0, -1.05), (1.15, 0.85, -0.3), RF, LF),
 H.braced(0.27, "the stock in the shoulder, the nose at the sky", "out", (-16, 9, -0.44), (-30, 18), P, (-46, 0, 0), (1.3, 1.1, -0.1), RF, LF),
 H.braced(0.3, "RELEASE: one diagonal into the sky, forward", "inOut", (-16, 10, -0.5), (-30, 20), P, (-48, 0, 0), (1.3, 1.05, -0.1), RF, LF),
 H.braced(0.36, "the kick runs down into the back leg", "snap", (-17, 12, -0.58), (-36, 25), P, (-58, 0, 0), (1.3, 1.1, 0.1), RF, LF, -0.06),
 H.braced(0.47, "the nose stays in the sky", "inOut", (-15, 9, -0.36), (-30, 18), P, (-46, 0, 0), (1.3, 0.95, 0.0), RF, LF),
 (0.6, "the crossbow comes down", "inOut", (-9, 1, -0.24), (-18, 1), (-0.45, 0.55, -1.2), (8, 0, 0), (0.75, 0.3, -0.5), (1.15, 0.75, 0.1), RU, LF, 0.3),
 (0.67, "the right foot home, the left one lifts", "inOut", (-5, 0, -0.14), (-12, 0), (-0.68, 0.2, -0.85), (8, 0, 0), (0.9, 0.1, -0.35), (1.1, 0.75, 0.1), R0, LU, 0.4),
 (0.75, "feet home", "inOut", (-2, 0, -0.04), (-5, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.12), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(H, xrows, 4, LOOK, "forward")}]
