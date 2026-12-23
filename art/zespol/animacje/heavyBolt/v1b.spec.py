import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kusza import Hold, Rig

HEADER = """Heavy Bolt v1b (animacje.heavyBolt, R01): from the hip. The crossbow is drawn back past the right hip as the body
winds up over the bent right leg, the front foot light (0.24); then the hips turn in and ram the weapon forward like a
battering ram, the left foot stamping down (0.36), the ram driving on until the shot. At the release (0.42) the crossbow
lies level at waist height, low wide stance, canted, so its limbs stand out beside the body for the player's camera.
The kick (0.46) throws the nose up and the hip back, the right hand pulls it down again (0.62), rest. Main keys: a low hip shot with a bow. The crossbow variant is the one played.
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
C = -56  # the cant: the limbs stand up beside the body, so the player's camera sees them
EL = (1.3, 0.7, 0.35)
xrows = [
 (0.06, "the right foot steps back, the crossbow comes in", "out", (-22, 0, -0.08), (-24, 4), (-0.55, 0.1, -0.95), (4, -25, 0), (0.75, 0.05, -0.45), (1.15, 0.65, 0.2), RU, L0, 0.4),
 H.held(0.14, "both hands on it, drawn to the hip", "inOut", (-56, 1, -0.3), (-56, 15), (0.42, 0.55, -0.25), (4, C, 0), EL, RF, LK),
 H.held(0.24, "wound over the back leg, past the hip", "inOut", (-76, 0, -0.42), (-80, 19), (0.5, 0.58, 0.0), (2, C, 0), (1.0, 0.7, 0.6), RF, LK),
 H.held(0.30, "the hips start to turn in", "in", (-67, 0, -0.46), (-68, 18), (0.46, 0.55, -0.2), (1, C, 0), (1.15, 0.7, 0.5), RF, LK),
 H.held(0.36, "the hips ram it forward, the foot stamps", "linear", (-51, 0, -0.52), (-48, 13), (0.42, 0.5, -0.48), (0, C, 0), EL, RF, LF),
 H.held(0.39, "the ram goes on over the planted foot", "linear", (-43, -2, -0.54), (-38, 11), (0.42, 0.47, -0.61), (0, C, 0), EL, RF, LF),
 H.held(0.42, "RELEASE: level from the hip, still driving", "out", (-37, -3, -0.55), (-30, 10), (0.42, 0.46, -0.7), (0, C, 0), (1.25, 0.7, 0.1), RF, LF),
 H.held(0.46, "the kick: the nose up, the hip back", "snap", (-58, 7, -0.46), (-60, 18), (0.44, 0.5, -0.3), (-25, C, 0), (1.1, 0.8, 0.8), RF, LF),
 H.held(0.53, "held on the back leg", "out", (-56, 6, -0.46), (-58, 15), (0.44, 0.5, -0.32), (-17, C, 0), (1.1, 0.8, 0.8), RF, LF),
 H.held(0.64, "the right hand pulls it down", "inOut", (-42, 1, -0.38), (-42, 8), (0.4, 0.45, -0.48), (5, -40, 0), EL, RF, LF),
 (0.76, "steps back in, the crossbow comes down", "inOut", (-22, 0, -0.1), (-26, -2), (-0.55, 0.12, -0.95), (12, 0, 0), (0.8, 0.1, -0.35), (1.15, 0.7, 0.2), RU, LU, 0.3),
 (0.84, "feet home", "inOut", (-5, 0, -0.05), (-6, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.12), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": H.track(xrows, 6)}]
