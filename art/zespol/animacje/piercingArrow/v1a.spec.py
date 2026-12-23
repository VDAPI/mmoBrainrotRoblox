import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ramie import Bow, Crossbow

HEADER = """Piercing Bolt v1a (animacje.piercingArrow, R01): the spear. The Hunter gathers over the right leg, the front knee drawn
up, the crossbow pulled back to the right hip (0.17-0.26); then the whole body shoots out, both feet leave the ground
for a moment (0.33) and land in a very long, low lunge. At the release (0.40) the right heel, the back and the bolt make
one line at the target, both arms stretched behind the level crossbow. Only then the kick (0.45): the nose up, the
chest pushed back; the weapon settles on the line again (0.66), the feet come home. Main keys: the same lunge with a bow.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms: ../heavyBolt/kusza.py, ramie.py)."""
META = {"recover": 0.28, "hit": 0.4, "release": 0.4, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RB = (0.42, -1.95, 0.5)  # the right foot of the coil
LK = (-0.24, -1.45, -0.42)  # the front knee drawn up
RA, LA = (0.44, -1.68, 1.15), (-0.18, -1.62, -0.9)  # both feet in the air
RF, LF = (0.45, -1.76, 1.6), (-0.12, -1.95, -1.15)  # the lunge: back foot on its toes, front foot flat
RU, LU = (0.4, -1.62, 0.7), (-0.26, -1.6, -0.6)

rows = [
 (0.07, "the right foot steps back, the bow comes in", "out", (-16, 0, -0.1), (-22, 0), (-0.7, 0.1, -1.0), (10, 0, 0), (0.9, 0.5, -0.8), (1.3, 0.8, 0.0), (0.4, -1.75, 0.3), L0, 0.3, 0.4),
 (0.17, "gathered over the right leg, the front knee up", "inOut", (-40, 6, -0.34), (-50, 6), (-0.1, 0.55, -1.45), (8, 20, 0), (0.45, 0.85, -0.7), (1.0, 1.1, 0.1), RB, LK),
 (0.26, "wound, drawn to the ribs", "inOut", (-48, 8, -0.44), (-60, 10), (0.0, 0.5, -1.5), (6, 20, 0), (0.5, 1.0, 0.0), (0.7, 1.25, 0.9), RB, LK),
 (0.33, "the body shoots out", "in", (-44, -6, -0.5), (-58, -9), (0.1, 0.3, -1.85), (0, 0, 0), (0.42, 0.75, -0.2), (0.5, 1.0, 0.75), RA, LA),
 (0.38, "the lunge lands", "out", (-40, -12, -0.8), (-55, -14), (0.2, 0.14, -2.05), (0, 0, 0), (0.55, 0.44, -0.18), (1.4, 0.95, 0.8), RF, LF),
 (0.4, "RELEASE: one line from the heel to the arrow", "inOut", (-40, -12, -0.82), (-55, -15), (0.2, 0.12, -2.08), (0, 0, 0), (0.56, 0.44, -0.12), (1.4, 0.95, 0.85), RF, LF),
 (0.45, "the string hand flies back along the line", "snap", (-46, -8, -0.76), (-68, -11), (0.12, 0.15, -2.0), (-6, 0, 0), (0.95, 0.6, 1.72), (1.0, 0.8, 1.0), RF, LF),
 (0.58, "the line held", "inOut", (-44, -9, -0.78), (-64, -13), (0.1, 0.0, -1.95), (4, 0, 0), (1.08, 0.32, 1.55), (1.0, 0.7, 0.9), RF, LF),
 (0.73, "pushed up off the front foot, the bow comes down", "inOut", (-20, -2, -0.2), (-26, -4), (-0.85, 0.25, -1.05), (8, 0, 0), (1.2, 0.2, 0.4), (1.1, 0.8, 0.45), RU, LU, 0.35, 0.5),
 (0.84, "feet home", "inOut", (-6, 0, -0.05), (-8, 0), (-0.9, -0.05, -0.5), (6, 0, 0), (1.05, -0.05, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6, 0.15),
]
KEYS = Bow().track(rows, 5)

print("== crossbow")
H = Crossbow()
EL = (1.05, 0.35, -0.35)
xrows = [
 (0.07, "the right foot steps back, the crossbow comes in", "out", (-14, 0, -0.1), (-18, 0), (-0.55, 0.08, -0.9), (10, 0, 0), (0.7, 0.05, -0.45), (1.15, 0.65, 0.1), (0.4, -1.75, 0.3), L0, 0.3),
 (0.12, "it swings in clear of the ribs", "linear", (-26, 4, -0.26), (-32, 4), (-0.2, 0.2, -1.12), (8, 0, 0), (0.45, 0.16, -0.85), (1.2, 0.6, 0.2), (0.41, -1.85, 0.42), (-0.29, -1.68, -0.24)),
 (0.17, "gathered over the right leg, the front knee up", "inOut", (-38, 7, -0.42), (-46, 8), (0.16, 0.28, -1.05), (6, 0, 0), (0.46, 0.24, -0.78), (1.25, 0.6, 0.3), RB, LK),
 (0.26, "the crossbow drawn back past the hip", "inOut", (-50, 11, -0.54), (-62, 15), (0.34, 0.26, -0.88), (3, 0, 0), (0.55, 0.22, -0.52), (1.4, 0.6, 0.6), RB, LK),
 (0.33, "the body shoots out", "in", (-32, -8, -0.56), (-36, -16), (0.05, 0.2, -1.48), (0, -10, 0), (0.15, 0.14, -1.18), (1.05, 0.45, -0.2), RA, LA),
 (0.38, "the lunge lands, the arms stretched", "out", (-24, -20, -0.8), (-20, -38), (-0.02, 0.06, -1.9), (0, -20, 0), (0.06, 0.0, -1.6), EL, RF, LF),
 (0.4, "RELEASE: one line from the heel to the bolt", "inOut", (-24, -20, -0.82), (-20, -39), (-0.02, 0.05, -1.92), (0, -20, 0), (0.06, -0.01, -1.62), EL, RF, LF),
 (0.45, "the kick: the nose up, the arms driven back", "snap", (-32, -13, -0.8), (-32, -26), (0.0, 0.32, -1.62), (-18, -20, 0), (0.1, 0.17, -1.34), (1.1, 0.4, -0.15), RF, LF),
 (0.53, "held", "out", (-30, -14, -0.82), (-29, -28), (0.0, 0.2, -1.68), (-8, -20, 0), (0.09, 0.1, -1.39), (1.1, 0.38, -0.15), RF, LF),
 (0.64, "the nose pushed back onto the line", "inOut", (-26, -16, -0.8), (-24, -31), (-0.02, 0.1, -1.76), (2, -20, 0), (0.08, 0.05, -1.46), (1.08, 0.36, -0.2), RF, LF),
 (0.75, "pushed up off the front foot", "inOut", (-16, -2, -0.2), (-18, -5), (-0.5, 0.22, -1.1), (12, 0, 0), (0.7, 0.15, -0.5), (1.15, 0.7, 0.15), RU, LU, 0.3),
 (0.85, "feet home", "inOut", (-5, 0, -0.05), (-6, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.12), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": H.track(xrows, 6)}]
