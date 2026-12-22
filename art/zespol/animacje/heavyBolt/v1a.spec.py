import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kusza import SHOULDER, Hold, Rig

HEADER = """Heavy Bolt v1a (animacje.heavyBolt, R01): the wall. The left foot goes out while both hands gather the crossbow low
(0.14), the butt is slammed into the right shoulder and the nose falls onto the line (0.27), then the whole body leans
into the stock off the raised right heel, moving until the shot (0.30-0.42). The crossbow is canted, so its limbs stand
beside the head for the player's camera. At the release (0.42) the crossbow lies level at the target, the butt
in the shoulder, the right hand on the trigger with its elbow out. Only then the kick (0.46): the shoulder and the hips
driven back, the nose up, the right heel stamped down; the nose is pushed back onto the line (0.66), rest.
Main keys: the same wall with a bow. The crossbow variant is the one played (Hunter's crossbow pool).
Generated: tools/anim/film/kin.py build v1a.spec.py (the stock on the body: kusza.py)."""
META = {"recover": 0.28, "release": 0.42, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RF, LF = (0.45, -1.95, 0.72), (-0.16, -1.95, -0.85)
RH = (0.45, -1.78, 0.66)  # the right heel raised, pushing
RU, LU = (0.38, -1.75, 0.36), (-0.26, -1.68, -0.45)

rows = [
 (0.06, "the left foot goes out, hand to the quiver", "out", (-24, 0, -0.04), (-24, 2), (-0.6, 0.35, -1.05), (0, 0, 0), (0.95, 1.6, 0.4), (1.45, 1.5, 0.0), RU, LU, 0.4, 0.3),
 (0.14, "planted, the arrow on the string", "inOut", (-44, 1, -0.22), (-30, 0), (-0.05, 0.75, -1.6), (4, 0, 0), (0.2, 0.9, -1.15), (0.95, 0.9, -0.1), RF, LF),
 (0.27, "a heavy draw, the weight forward", "inOut", (-50, 0, -0.26), (-54, 5), (0.16, 1.1, -1.78), (0, 0, 0), (0.38, 1.4, -0.3), (0.55, 1.6, 0.8), RF, LF),
 (0.36, "full draw, the back tightens", "inOut", (-52, 1, -0.28), (-59, 7), (0.18, 1.12, -1.78), (0, 0, 0), (0.36, 1.42, -0.06), (0.36, 1.65, 1.0), RF, LF),
 (0.42, "RELEASE: bow upright at the target", "inOut", (-52, 1, -0.29), (-60, 7), (0.18, 1.12, -1.79), (0, 0, 0), (0.36, 1.43, -0.02), (0.34, 1.66, 1.02), RF, LF),
 (0.46, "the kick: the body thrown back", "snap", (-56, 7, -0.36), (-66, 14), (0.16, 1.15, -1.72), (-8, 0, 0), (0.85, 1.7, 1.0), (0.3, 1.5, 1.2), RF, LF),
 (0.64, "pushed back over the front foot", "inOut", (-48, 3, -0.26), (-56, 8), (0.1, 0.95, -1.78), (8, 0, 0), (0.95, 1.4, 1.05), (0.5, 1.4, 1.1), RF, LF),
 (0.77, "the bow comes down", "inOut", (-20, 0, -0.06), (-22, 0), (-0.9, 0.3, -0.95), (8, 0, 0), (1.2, 0.5, 0.2), (1.15, 0.9, 0.5), RU, LU, 0.35, 0.5),
 (0.84, "feet home", "inOut", (-6, 0, -0.05), (-8, 0), (-0.9, -0.05, -0.5), (6, 0, 0), (1.05, -0.05, -0.05), (1.05, 0.8, 0.1), R0, L0, 0.6, 0.15),
]
KEYS = Rig().track(rows, 4)

print("== crossbow")
H = Hold()
B = (0.36, SHOULDER[1], SHOULDER[2])  # the inner edge of the pocket: the stock clears the body on the camera's side
C = -54  # the cant: the limbs stand up beside the head, so the player's camera sees them
xrows = [
 (0.06, "the left foot goes out, the crossbow dips", "out", (-12, 0, -0.06), (-14, -4), (-0.75, 0.05, -0.85), (18, 0, 0), (0.7, 0.0, -0.5), (1.15, 0.6, 0.1), RU, LU, 0.4),
 (0.14, "planted, both hands gather it low", "inOut", (-30, 0, -0.24), (-30, -8), (-0.05, 0.3, -1.05), (22, 0, 0), (0.12, 0.38, -0.78), (1.1, 0.75, 0.1), RF, LF),
 H.braced(0.27, "the butt slammed into the shoulder", "out", (-37, 5, -0.23), (-23, 8), B, (-3, C, 0), (1.35, 1.35, 0.35), RF, LF),
 H.braced(0.36, "the body presses into the stock", "in", (-34, -2, -0.27), (-18, 2), B, (1, C, 0), (1.35, 1.35, 0.2), RH, LF),
 H.braced(0.42, "RELEASE: level, the whole weight behind it", "linear", (-32, -9, -0.32), (-15, -6), B, (0, C, 0), (1.35, 1.35, 0.15), RH, LF),
 H.braced(0.46, "the kick: shoulder and hips driven back", "snap", (-46, 9, -0.38), (-24, 18), B, (-23, C, 0), (1.25, 1.5, 0.55), RF, LF, 0.1),
 H.braced(0.54, "held back on the right leg", "out", (-44, 7, -0.44), (-24, 13), B, (-15, C, 0), (1.3, 1.4, 0.5), RF, LF, 0.1),
 H.braced(0.66, "the nose pushed back onto the line", "inOut", (-36, -1, -0.27), (-22, 1), B, (2, C, 0), (1.35, 1.2, 0.3), RF, LF),
 (0.77, "the crossbow comes down", "inOut", (-18, 0, -0.08), (-20, -3), (-0.5, 0.25, -1.05), (14, 0, 0), (0.75, 0.2, -0.45), (1.15, 0.7, 0.2), RU, LU, 0.3),
 (0.84, "feet home", "inOut", (-5, 0, -0.05), (-6, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.12), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": H.track(xrows, 4)}]
