import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kusza import HIP, Hold, Rig

HEADER = """Heavy Bolt v1b (animacje.heavyBolt, R01): from the hip. The crossbow is drawn back past the right hip as the body
winds up over the bent right leg, the front foot light (0.24); then the hips turn in and ram the weapon forward like a
battering ram, the left foot stamping down (0.36). At the release (0.42) the crossbow lies level at waist height, the
butt under the right elbow, low wide stance. The kick (0.46) throws the nose up and the hip back, the right hand pulls
it down again (0.62), rest. Main keys: a low hip shot with a bow. The crossbow variant is the one played.
Generated: tools/anim/film/kin.py build v1b.spec.py (the stock on the body: kusza.py)."""
META = {"recover": 0.28, "release": 0.42, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RF, LF = (0.62, -1.95, 0.8), (-0.2, -1.95, -1.1)
LK = (-0.28, -1.66, -0.45)  # the front foot light
RU, LU = (0.45, -1.72, 0.42), (-0.28, -1.68, -0.55)

rows = [
 (0.06, "the right foot steps back, the bow comes in", "out", (-22, 0, -0.08), (-26, 0), (-0.75, 0.1, -1.0), (12, 0, 0), (0.95, 0.4, -0.7), (1.3, 0.8, 0.0), RU, L0, 0.3, 0.4),
 (0.14, "the arrow on the string, low", "inOut", (-50, 6, -0.32), (-52, 8), (-0.2, 0.5, -1.55), (10, 15, 0), (0.45, 0.7, -0.85), (1.1, 0.95, 0.0), RF, LK),
 (0.24, "wound over the back leg, drawn to the ribs", "inOut", (-62, 9, -0.42), (-68, 12), (0.05, 0.5, -1.6), (8, 15, 0), (0.55, 0.8, 0.05), (0.7, 1.1, 0.95), RF, LK),
 (0.36, "the stamp: the bow rammed forward", "in", (-56, -4, -0.55), (-60, -5), (0.12, 0.62, -1.85), (0, 15, 0), (0.5, 0.72, -0.1), (0.6, 1.0, 0.9), RF, LF),
 (0.42, "RELEASE: low, bow at the target", "inOut", (-56, -4, -0.58), (-61, -5), (0.12, 0.6, -1.87), (0, 15, 0), (0.5, 0.7, -0.05), (0.58, 0.98, 0.95), RF, LF),
 (0.46, "the arms fly apart", "snap", (-60, 4, -0.5), (-70, 8), (0.1, 0.75, -1.8), (-8, 10, 0), (0.9, 0.75, 1.4), (0.6, 1.1, 1.1), RF, LF),
 (0.62, "the weight rolls back", "inOut", (-50, 4, -0.4), (-58, 7), (0.05, 0.6, -1.75), (8, 0, 0), (1.1, 0.6, 1.2), (0.75, 1.0, 1.0), RF, LF),
 (0.76, "steps back in, the bow comes down", "inOut", (-22, 0, -0.1), (-26, 0), (-0.9, 0.2, -0.95), (8, 0, 0), (1.3, 0.2, 0.5), (1.15, 0.85, 0.4), RU, LU, 0.35, 0.5),
 (0.84, "feet home", "inOut", (-6, 0, -0.05), (-8, 0), (-0.9, -0.05, -0.5), (6, 0, 0), (1.05, -0.05, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6, 0.15),
]
KEYS = Rig().track(rows, 4)

print("== crossbow")
H = Hold()
B = HIP
EL = (1.3, 0.75, 0.75)
xrows = [
 (0.06, "the right foot steps back, the crossbow comes in", "out", (-16, 0, -0.08), (-20, 0), (-0.7, 0.0, -0.8), (6, 0, 0), (0.75, 0.0, -0.4), (1.15, 0.65, 0.2), RU, L0, 0.4),
 H.braced(0.14, "both hands on it, drawn to the hip", "inOut", (-42, 4, -0.3), (-52, 5), B, (8, -20, 0), EL, RF, LK),
 H.braced(0.24, "wound over the back leg, past the hip", "inOut", (-54, 8, -0.44), (-66, 10), B, (8, -20, 0), (1.0, 0.8, 1.0), RF, LK),
 H.braced(0.36, "the hips ram it forward, the foot stamps", "in", (-40, -4, -0.52), (-54, -8), B, (-1, -20, 0), EL, RF, LF, 0.05),
 H.braced(0.42, "RELEASE: level from the hip", "inOut", (-38, -5, -0.55), (-53, -9), B, (-2, -20, 0), EL, RF, LF, 0.05),
 H.braced(0.46, "the kick: the nose up, the hip back", "snap", (-52, 8, -0.46), (-64, 14), B, (-25, -20, 0), (1.05, 0.8, 1.0), RF, LF),
 H.braced(0.53, "held on the back leg", "out", (-50, 7, -0.46), (-61, 12), B, (-17, -20, 0), (1.05, 0.8, 1.0), RF, LF),
 H.braced(0.64, "the right hand pulls it down", "inOut", (-42, 1, -0.38), (-52, 0), B, (5, -20, 0), EL, RF, LF, 0.0),
 (0.76, "steps back in, the crossbow comes down", "inOut", (-20, 0, -0.1), (-24, -2), (-0.55, 0.12, -0.95), (12, 0, 0), (0.8, 0.1, -0.35), (1.15, 0.7, 0.2), RU, LU, 0.3),
 (0.84, "feet home", "inOut", (-5, 0, -0.05), (-6, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.12), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": H.track(xrows, 4)}]
