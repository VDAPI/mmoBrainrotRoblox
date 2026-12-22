import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from luk import Rig

HEADER = """Aimed Shot v1b (animacje.aimedShot, R01): the stamp. The right foot steps far back and the body coils on it, the bow
held low, the front foot light, the string hand already set at the cheek (0.27). Then the front foot stamps out towards
the target and the bow swings up onto the line (0.38), a deep lunge holds the full draw. At the release (0.58) the bow
stands upright and faces the target; the arms fly apart along the shot (0.65), the weight rolls onto the back leg, a step
back to rest. Crossbow variant: the string hauled back in the coil, both arms braced behind the stock in the lunge.
Generated: tools/anim/film/kin.py build v1b.spec.py (arms with the bow's full orientation: luk.py)."""
META = {"recover": 0.3, "release": 0.58, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RF, LF = (0.45, -1.95, 0.95), (-0.08, -1.95, -1.3)
RU, LU = (0.4, -1.7, 0.5), (-0.24, -1.65, -0.65)
LK = (-0.3, -1.68, -0.15)  # the front foot lifted light under the coiled body

rows = [
 (0.06, "the right foot steps back, the bow comes in", "out", (-22, 2, -0.08), (-26, 2), (-0.75, 0.1, -1.0), (12, 0, 0), (0.95, 0.75, -0.85), (1.3, 0.9, -0.1), RU, L0, 0.3, 0.4),
 (0.15, "coiled on the back leg, the front foot light, the bow held low", "inOut", (-50, 8, -0.3), (-54, 12), (-0.25, 0.55, -1.6), (18, 0, 0), (0.55, 1.0, -0.8), (1.1, 1.15, 0.0), RF, LK, 0, 0.7),
 (0.27, "wound tight, the string hand set at the cheek", "inOut", (-58, 10, -0.36), (-66, 14), (-0.05, 0.52, -1.65), (18, 0, 0), (0.36, 1.35, 0.05), (0.45, 1.6, 1.05), RF, (-0.28, -1.6, -0.3), 0, 0.7),
 (0.38, "the stamp: the front foot lands, the bow swings up", "in", (-58, 1, -0.5), (-60, 4), (0.12, 0.85, -1.55), (0, 0, 0), (0.36, 1.18, -0.1), (0.4, 1.4, 0.9), RF, LF),
 (0.46, "full draw, pushed open on the line", "out", (-60, 0, -0.56), (-64, 5), (0.15, 0.8, -1.9), (0, 0, 0), (0.36, 1.12, -0.08), (0.34, 1.35, 0.95), RF, LF),
 (0.58, "RELEASE: low lunge, bow upright, hand at the cheek", "inOut", (-60, 0, -0.6), (-66, 5), (0.15, 0.8, -1.92), (0, 0, 0), (0.36, 1.1, -0.03), (0.32, 1.32, 1.0), RF, LF),
 (0.65, "the arms fly apart along the shot", "snap", (-62, 5, -0.5), (-74, 12), (0.12, 0.85, -1.85), (6, 0, 0), (0.75, 1.15, 1.8), (0.5, 1.3, 1.1), RF, LF),
 (0.78, "open, the weight rolls onto the back leg", "inOut", (-58, 6, -0.42), (-70, 12), (0.08, 0.75, -1.8), (10, 0, 0), (0.95, 0.85, 1.75), (0.65, 1.15, 1.05), RF, LF),
 (0.88, "steps back in, the bow comes down", "inOut", (-26, 1, -0.1), (-30, 2), (-0.9, 0.25, -0.95), (10, 0, 0), (1.35, 0.2, 0.7), (1.15, 0.85, 0.5), RU, LU, 0.35, 0.5),
 (0.96, "feet home", "inOut", (-6, 0, -0.06), (-8, 0), (-0.9, -0.05, -0.5), (10, 0, 0), (1.05, -0.05, 0.05), (1.05, 0.8, 0.1), R0, L0, 0.6, 0.15),
]
KEYS = Rig().track(rows, 5)

print("== crossbow")
xrows = [
 (0.06, "the right foot steps back, the crossbow comes in", "out", (-18, 2, -0.08), (-18, 2), (-0.45, 0.3, -1.0), (10, 0, 0), (0.7, 0.3, -0.45), (1.15, 0.65, 0.1), RU, L0, 0.4, 0.5),
 (0.15, "coiled on the back leg, the front foot light, the string caught", "inOut", (-42, 8, -0.3), (-28, 10), (-0.15, 0.65, -1.1), (12, 0, 0), (0.15, 0.85, -0.9), (1.05, 0.95, -0.25), RF, LK),
 (0.27, "wound tight, the string hauled back to the hip", "inOut", (-50, 10, -0.36), (-46, 13), (0.0, 0.75, -1.05), (6, 0, 0), (0.95, 0.85, -0.1), (1.0, 1.1, 0.8), RF, (-0.28, -1.6, -0.3)),
 (0.38, "the stamp: the front foot lands, the crossbow thrust out", "in", (-48, 1, -0.5), (-28, 1), (-0.05, 0.75, -1.3), (4, 0, 0), (0.2, 0.75, -0.85), (1.1, 0.9, -0.15), RF, LF, 0, 2),
 (0.46, "both arms braced behind the stock", "out", (-50, 0, -0.56), (-26, 0), (0.0, 0.75, -1.38), (2, 0, 0), (0.18, 0.7, -0.98), (1.1, 0.9, -0.3), RF, LF, 0, 2),
 (0.58, "RELEASE: low lunge, level at the target", "inOut", (-50, 0, -0.6), (-26, 0), (0.0, 0.72, -1.4), (2, 0, 0), (0.18, 0.66, -1.0), (1.1, 0.86, -0.3), RF, LF, 0, 2),
 (0.65, "recoil: the hand torn off the string, the nose up", "snap", (-54, 8, -0.46), (-46, 15), (0.05, 0.95, -1.15), (-16, 0, 0), (1.25, 1.0, 0.0), (1.05, 1.2, 0.8), RF, LF),
 (0.78, "the weight rolls onto the back leg", "inOut", (-50, 7, -0.4), (-42, 11), (0.0, 0.75, -1.2), (2, 0, 0), (1.3, 0.75, 0.1), (1.1, 1.0, 0.75), RF, LF),
 (0.88, "steps back in, the crossbow comes down", "inOut", (-22, 1, -0.1), (-22, 1), (-0.45, 0.25, -1.1), (12, 0, 0), (0.95, 0.2, -0.05), (1.1, 0.8, 0.3), RU, LU, 0.3, 0.6),
 (0.96, "feet home", "inOut", (-5, 0, -0.06), (-6, 0), (-0.9, -0.05, -0.55), (14, 0, 0), (1.02, -0.08, -0.1), (1.05, 0.75, 0.1), R0, L0, 0.6, 0.15),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": Rig().track(xrows, 5)}]
