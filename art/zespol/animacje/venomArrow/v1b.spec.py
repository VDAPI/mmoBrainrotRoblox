import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jad import Bow, Crossbow, bridge, keys

HEADER = """Venom Arrow v1b (animacje.venomArrow, R06): the coating. The crossbow is raised upright beside the face (0.11) and the
right palm is drawn slowly along the bolt up to its head, the eyes following (0.19); the palm flicks off (0.24) while the
nose falls and the weight goes back, the left foot leaving the ground. At the release (0.36) the crossbow is level at the
target, all the weight on the bent right leg, the left knee up. A soft kick is swallowed by the back leg (0.42), the toes
come down without a sound (0.53), feet home.
Main keys: the bow turned flat before the chest, the palm runs out along the arrow past the bow, then the same stork draw.
Generated: tools/anim/film/kin.py build v1b.spec.py (arms: jad.py)."""
META = {"recover": 0.3, "release": 0.36, "run": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RF = (0.36, -1.95, -0.1)
RU = (0.36, -1.8, -0.05)
LK = (-0.24, -1.68, -0.6)  # the front foot on its toes
LH = (-0.24, -1.42, -0.65)  # and off the ground: all the weight on the back leg

# the bow lies flat in front of the chest, the arrow on it pointing ahead and up; the palm runs out along the shaft
rows = [
 (0.07, "the bow turns flat before the chest", "out", (0, 0, -0.06), (4, -2, 0), (-0.6, 0.6, -1.15), (-10, 40, 0), (0.95, 0.55, -0.7), (1.45, 0.85, -0.05), RU, L0, 0.1),
 (0.13, "the palm on the shaft", "inOut", (4, 1, -0.18), (14, -2, 0), (-0.35, 1.0, -1.25), (-25, 80, 0), (0.1, 1.0, -0.8), (1.25, 1.15, -0.45), RF, L0),
 (0.165, "the palm runs out along the shaft", "in", (5, 1, -0.21), (21, -1, 0), (-0.4, 1.05, -1.2), (-28, 82, 0), (-0.02, 1.2, -1.2), (1.1, 1.35, -0.7), RF, (-0.28, -1.8, -0.3)),
 (0.2, "COATED to the head: the palm past the bow", "out", (6, 2, -0.24), (28, 0, 0), (-0.4, 1.1, -1.15), (-30, 85, 0), (-0.2, 1.4, -1.5), (0.95, 1.6, -0.9), RF, LK),
 (0.27, "the bow rolls upright, the hand on the string", "inOut", (-8, 4, -0.34), (-20, 4, 0), (-0.15, 0.85, -1.65), (-6, 35, 0), (0.3, 0.95, -1.0), (1.2, 1.25, -0.1), RF, LH),
 (0.33, "drawn, the weight back", "inOut", (-22, 7, -0.42), (-54, 10, 0), (0.15, 0.95, -1.62), (0, 8, 0), (0.38, 1.3, -0.02), (0.6, 1.5, 1.05), RF, LH),
 (0.36, "RELEASE: off the back leg", "inOut", (-23, 7, -0.44), (-56, 11, 0), (0.15, 0.95, -1.62), (0, 6, 0), (0.38, 1.3, 0.05), (0.5, 1.5, 1.1), RF, LH),
 (0.42, "the string hand opens out to the side", "snap", (-26, 8, -0.46), (-59, 13, 0), (0.15, 0.9, -1.62), (2, 6, 0), (1.05, 1.05, 1.5), (0.75, 1.2, 1.2), RF, LH),
 (0.52, "the hand sinks", "inOut", (-20, 5, -0.36), (-50, 8, 0), (0.05, 0.75, -1.62), (8, 6, 0), (1.35, 0.3, 1.1), (1.0, 0.95, 1.0), RF, LK),
 (0.64, "steps back in", "inOut", (-6, 1, -0.1), (-20, 1, 0), (-0.75, 0.3, -1.05), (8, 4, 0), (1.25, 0.05, 0.5), (1.1, 0.75, 0.45), RU, L0, 0.35),
 (0.71, "feet home", "inOut", (-2, 0, -0.04), (-6, 0, 0), (-0.92, -0.06, -0.45), (6, 0, 0), (1.05, -0.08, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6),
]
LOOK = [(5, 10), (10, 18), (10, 18), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)]
KEYS = keys(Bow(), rows, 6, [LOOK[0]] + LOOK)
bridge(KEYS, 0, "r")
bridge(KEYS, 9, "r")

print("== crossbow")
xrows = [
 (0.06, "the nose swings up", "out", (0, 0, -0.06), (8, -2, 0), (-0.78, 0.4, -1.05), (-40, 0, 0), (0.6, 0.75, -0.75), (1.3, 0.9, -0.2), RU, L0, 0.1),
 (0.11, "upright beside the face, the palm at the foot of the bolt", "inOut", (6, 1, -0.16), (30, -2, 0), (-0.62, 0.75, -1.1), (-80, 0, -20), ("stock", 0.32, 0.12), (0.95, 0.95, -0.85), RF, L0),
 (0.19, "COATED: the palm drawn slowly up to the bolt head", "inOut", (10, 2, -0.22), (40, 1, 0), (-0.64, 0.66, -1.08), (-82, 0, -20), ("stock", 1.15, 0.12), (0.7, 1.7, -1.0), RF, LK),
 (0.24, "the palm flicks off, the nose starts to fall", "in", (2, 4, -0.28), (20, 4, 0), (-0.45, 0.78, -1.15), (-58, 4, -10), (0.35, 1.75, -1.2), (0.95, 1.5, -0.7), RF, LH),
 (0.32, "the nose sinks onto the line, the weight back", "out", (-9, 8, -0.38), (-16, 11, 0), (-0.05, 1.0, -1.25), (-3, 8, 0), ("stock", -0.3, -0.06), (1.4, 1.15, -0.1), RF, LH),
 (0.36, "RELEASE: level, all the weight on the back leg", "inOut", (-10, 9, -0.42), (-18, 12, 0), (-0.05, 1.02, -1.25), (0, 12, 0), ("stock", -0.3, -0.06), (1.4, 1.15, -0.1), RF, LH),
 (0.42, "a soft kick swallowed by the back leg", "out", (-13, 11, -0.52), (-28, 18, 0), (0.0, 1.08, -1.05), (-12, 12, 0), ("stock", -0.3, -0.06), (1.4, 1.15, 0.15), RF, LH),
 (0.53, "the toes come down without a sound, the nose sinks", "inOut", (-9, 4, -0.34), (-16, 5, 0), (-0.1, 0.75, -1.2), (16, 8, 0), ("stock", -0.3, -0.06), (1.35, 0.85, 0.05), RF, LK),
 (0.65, "steps back in", "inOut", (-6, 1, -0.1), (-12, 1, 0), (-0.65, 0.3, -1.05), (14, 0, 0), (0.95, 0.1, -0.3), (1.15, 0.7, 0.2), RU, L0, 0.35),
 (0.72, "feet home", "inOut", (-2, 0, -0.04), (-5, 0, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.1), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
XLOOK = [(8, 12), (14, 22), (20, 22), (12, 14), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": keys(Crossbow(), xrows, 5, XLOOK, "forward")}]
