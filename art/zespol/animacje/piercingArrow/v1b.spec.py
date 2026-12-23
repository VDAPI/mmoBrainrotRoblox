import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ramie import Bow, Crossbow

HEADER = """Piercing Bolt v1b (animacje.piercingArrow, R01): the fencer. The Hunter turns side-on to the target, the crossbow and
both hands gathered at the chest, the front foot on its toes (0.17-0.27); then the front foot glides out and the left arm
thrusts the crossbow like a rapier while the right hand whips straight back. At the release (0.40) both arms and the
bolt are one level line, the body upright and side-on. Then the kick (0.45) lifts the nose a little up and to the
left, it settles back onto the line (0.65) while the right arm sinks, the feet come home. Main keys: a side-on bow shot
in a wider, lower stance.
Generated: tools/anim/film/kin.py build v1b.spec.py (arms: ../heavyBolt/kusza.py, ramie.py)."""
META = {"recover": 0.28, "hit": 0.4, "release": 0.4, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RF, LF = (0.3, -1.95, 0.95), (-0.05, -1.95, -1.15)
RB, LB = (0.32, -1.86, 1.25), (-0.05, -1.95, -1.22)  # the lower bow stance
LK = (-0.12, -1.78, -0.35)  # the front foot on its toes
RU, LU = (0.36, -1.7, 0.42), (-0.24, -1.68, -0.55)

rows = [
 (0.07, "turning side-on, the bow comes in", "out", (-26, 0, -0.06), (-32, 0), (-0.65, 0.2, -1.05), (8, 0, 0), (0.8, 0.7, -0.85), (1.3, 0.95, 0.0), RU, L0, 0.3, 0.4),
 (0.17, "en garde, the arrow on the string", "inOut", (-60, 2, -0.2), (-68, 3), (0.0, 0.85, -1.5), (6, 0, 0), (0.42, 1.0, -0.72), (0.95, 1.2, 0.1), RB, LK),
 (0.28, "drawn, the weight back", "inOut", (-64, 5, -0.24), (-74, 7), (0.15, 0.95, -1.55), (2, 0, 0), (0.36, 1.35, 0.0), (0.42, 1.5, 1.0), RB, LK),
 (0.36, "the front foot glides out", "in", (-62, -1, -0.67), (-72, -1), (0.2, 0.32, -1.9), (0, 0, 0), (0.38, 0.72, 0.05), (0.42, 0.92, 1.05), RB, LB),
 (0.4, "RELEASE: side-on, the bow at the target", "inOut", (-62, -1, -0.72), (-73, -1), (0.2, 0.27, -1.92), (0, 0, 0), (0.38, 0.67, 0.08), (0.42, 0.87, 1.08), RB, LB),
 (0.45, "the string hand whips straight back", "snap", (-64, 3, -0.68), (-80, 4), (0.15, 0.39, -1.88), (-6, 0, 0), (0.55, 0.79, 1.95), (0.5, 0.79, 1.35), RB, LB),
 (0.54, "the string hand starts to sink", "inOut", (-62, 2, -0.67), (-76, 4), (0.15, 0.32, -1.86), (0, 0, 0), (0.72, 0.55, 1.88), (0.6, 0.7, 1.3), RB, LB),
 (0.64, "the bow still on the line, the string arm down", "inOut", (-56, 2, -0.6), (-68, 3), (0.1, 0.38, -1.8), (4, 0, 0), (1.02, 0.15, 1.45), (0.85, 0.65, 1.0), RB, LB),
 (0.75, "steps back in, the bow comes down", "inOut", (-26, 0, -0.1), (-32, 0), (-0.8, 0.25, -1.0), (8, 0, 0), (1.2, 0.05, 0.6), (1.05, 0.7, 0.5), RU, LU, 0.35, 0.5),
 (0.84, "feet home", "inOut", (-6, 0, -0.05), (-8, 0), (-0.9, -0.05, -0.5), (6, 0, 0), (1.05, -0.05, 0.0), (1.05, 0.8, 0.1), R0, L0, 0.6, 0.15),
]
KEYS = Bow().track(rows, 4)

print("== crossbow")
H = Crossbow()
xrows = [
 (0.07, "turning side-on, the crossbow comes in", "out", (-20, 0, -0.06), (-24, 0), (-0.5, 0.2, -1.12), (8, 0, 0), (0.6, 0.3, -0.68), (1.2, 0.7, 0.0), RU, L0, 0.3),
 (0.12, "it swings in clear of the ribs", "linear", (-38, 1, -0.13), (-38, 1), (-0.12, 0.5, -1.25), (4, 0, 0), (0.42, 0.52, -0.95), (1.15, 0.75, 0.0), (0.33, -1.8, 0.7), (-0.22, -1.86, -0.18)),
 (0.17, "en garde, both hands on it at the chest", "inOut", (-52, 2, -0.2), (-50, 3), (0.2, 0.75, -1.2), (2, 0, 0), (0.28, 0.72, -0.88), (1.1, 0.8, 0.0), RF, LK),
 (0.28, "the right hand hauls the string back", "inOut", (-60, 5, -0.28), (-56, 7), (0.3, 0.75, -1.15), (2, 0, 0), (0.52, 0.8, -0.25), (0.85, 0.95, 0.65), RF, LK),
 (0.36, "the front foot glides out, the arm thrusts", "in", (-62, 0, -0.52), (-53, 0), (0.28, 0.59, -1.76), (0, 0, 0), (0.62, 0.8, 1.35), (0.7, 0.8, 1.2), RF, LF),
 (0.4, "RELEASE: one level line of both arms", "inOut", (-62, -2, -0.56), (-52, -2), (0.28, 0.57, -1.87), (0, 0, 0), (0.5, 0.95, 2.05), (0.52, 0.9, 1.4), RF, LF),
 (0.45, "the kick: the nose up and a little left", "snap", (-61, 3, -0.54), (-52, 5), (0.1, 0.72, -1.78), (-16, 0, 9), (0.68, 0.9, 1.98), (0.65, 0.9, 1.32), RF, LF),
 (0.54, "it settles, the right arm starts to sink", "out", (-60, 3, -0.54), (-54, 4), (0.05, 0.58, -1.8), (-7, 0, 6), (0.85, 0.66, 1.88), (0.75, 0.78, 1.25), RF, LF),
 (0.65, "back on the line, the right arm down", "inOut", (-56, 2, -0.48), (-56, 3), (0.12, 0.46, -1.78), (2, 0, 0), (1.08, 0.2, 1.4), (0.9, 0.7, 0.95), RF, LF),
 (0.76, "steps back in, the crossbow comes down", "inOut", (-26, 0, -0.1), (-26, 0), (-0.55, 0.2, -1.1), (12, 0, 0), (1.2, 0.2, 0.6), (1.1, 0.75, 0.4), RU, LU, 0.3),
 (0.85, "feet home", "inOut", (-5, 0, -0.05), (-6, 0), (-0.92, -0.08, -0.4), (8, 0, 0), (1.02, -0.1, -0.12), (1.05, 0.75, 0.1), R0, L0, 0.6),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": H.track(xrows, 5)}]
