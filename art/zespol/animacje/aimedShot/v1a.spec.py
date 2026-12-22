import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from luk import Rig

HEADER = """Aimed Shot v1a (animacje.aimedShot, R01): the classic full draw. A light skip sets the feet side-on while the right hand
takes an arrow over the shoulder (0.14), the arrow is nocked at chest height (0.24), the bow rises on the line (0.33) and
is drawn to the cheek (0.46), held while the back tightens. At the release (0.58) the bow stands upright and faces the
target, the string hand is at the jaw on the arrow's line; right after it the hand springs past the ear (0.65). A held
follow-through, a skip back to rest. Crossbow variant: the string hauled back, the stock levelled, the nose kicks up.
Generated: tools/anim/film/kin.py build v1a.spec.py (arms with the bow's full orientation: luk.py)."""
META = {"recover": 0.3, "release": 0.58, "lock": True}
MODE = "upright"
MAIN = "l"
R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RF, LF = (0.42, -1.95, 0.6), (-0.12, -1.95, -0.75)
RU, LU = (0.38, -1.72, 0.32), (-0.24, -1.68, -0.4)

rows = [
 (0.07, "skip into the stance, hand to the quiver", "out", (-24, 0, 0.02), (-24, 2), (-0.6, 0.35, -1.05), (0, 0, 0), (0.95, 1.75, 0.4), (1.45, 1.6, 0.0), RU, LU, 0.5, 0.3),
 (0.14, "feet planted, the arrow drawn from the quiver", "inOut", (-44, 2, -0.16), (-36, 3), (-0.3, 0.55, -1.45), (0, 0, 0), (0.85, 2.05, 0.75), (1.2, 1.8, 0.45), RF, LF),
 (0.24, "nocked at chest height", "inOut", (-46, 2, -0.16), (-28, 0), (-0.05, 0.75, -1.6), (0, 0, 0), (0.2, 0.9, -1.15), (0.95, 0.9, -0.1), RF, LF),
 (0.33, "the bow up on the line", "inOut", (-49, 4, -0.1), (-34, 8), (0.05, 1.2, -1.75), (0, 0, 0), (0.25, 1.3, -1.1), (0.95, 1.6, 0.1), RF, LF),
 (0.46, "full draw to the cheek", "out", (-52, 5, -0.1), (-57, 12), (0.2, 1.25, -1.75), (0, 0, 0), (0.36, 1.55, -0.1), (0.4, 1.75, 0.95), RF, LF),
 (0.53, "held, the back tightens", "inOut", (-52, 5, -0.11), (-59, 12), (0.2, 1.25, -1.77), (0, 0, 0), (0.36, 1.56, -0.04), (0.36, 1.78, 1.0), RF, LF),
 (0.58, "RELEASE: bow upright at the target, hand at the cheek", "inOut", (-52, 5, -0.12), (-60, 12), (0.2, 1.25, -1.78), (0, 0, 0), (0.36, 1.57, -0.02), (0.34, 1.8, 1.02), RF, LF),
 (0.65, "the string hand springs past the ear, the bow jumps", "snap", (-52, 6, -0.17), (-64, 14), (0.2, 1.12, -1.8), (8, 0, 0), (0.85, 1.85, 1.1), (0.3, 1.6, 1.2), RF, LF),
 (0.77, "follow-through held", "inOut", (-50, 5, -0.15), (-60, 11), (0.15, 1.0, -1.8), (12, 0, 0), (0.95, 1.7, 1.15), (0.4, 1.5, 1.2), RF, LF),
 (0.87, "skip back, the bow comes down", "inOut", (-24, 0, -0.03), (-26, 1), (-0.9, 0.3, -1.0), (10, 0, 0), (1.25, 0.6, 0.2), (1.2, 0.95, 0.5), RU, LU, 0.35, 0.5),
 (0.95, "feet home", "inOut", (-6, 0, -0.06), (-8, 0), (-0.9, -0.05, -0.5), (10, 0, 0), (1.05, -0.05, -0.1), (1.05, 0.8, 0.1), R0, L0, 0.6, 0.15),
]
KEYS = Rig().track(rows, 6)

print("== crossbow")
xrows = [
 (0.07, "skip into the stance, the crossbow comes up", "out", (-16, 0, 0.02), (-16, 0), (-0.45, 0.3, -1.05), (15, 0, 0), (0.75, 0.2, -0.5), (1.1, 0.6, 0.1), RU, LU),
 (0.14, "feet planted, the hand reaches the string", "inOut", (-32, 0, -0.18), (-22, -4), (-0.1, 0.4, -1.2), (22, 0, 0), (0.25, 0.75, -0.95), (0.95, 0.8, -0.3), RF, LF),
 (0.24, "the string hauled back", "inOut", (-36, 1, -0.2), (-24, -1), (-0.1, 0.55, -1.25), (14, 0, 0), (0.45, 0.85, -0.6), (1.2, 1.05, 0.0), RF, LF),
 (0.33, "the stock lifted to the shoulder", "inOut", (-38, 3, -0.12), (-24, 7), (0.0, 1.05, -1.28), (-6, 0, 0), (0.18, 1.0, -0.9), (1.15, 1.15, -0.3), RF, LF, 0, 2),
 (0.46, "levelled under the cheek", "out", (-39, 3, -0.13), (-25, 6), (0.0, 1.1, -1.28), (2, 0, 0), (0.18, 1.05, -0.9), (1.15, 1.3, -0.3), RF, LF, 0, 2),
 (0.53, "held, a breath", "inOut", (-39, 3, -0.14), (-25, 5), (0.0, 1.1, -1.28), (2, 0, 0), (0.18, 1.05, -0.9), (1.15, 1.26, -0.3), RF, LF, 0, 2),
 (0.58, "RELEASE: level at the target, the stock at the shoulder", "inOut", (-39, 3, -0.15), (-25, 5), (0.0, 1.1, -1.28), (2, 0, 0), (0.18, 1.05, -0.9), (1.15, 1.24, -0.3), RF, LF, 0, 2),
 (0.65, "recoil: the nose kicks up, the shoulders rock back", "snap", (-41, 7, -0.24), (-32, 14), (0.02, 1.2, -1.12), (-14, 0, 0), (0.22, 1.05, -0.72), (1.15, 1.35, -0.1), RF, LF),
 (0.77, "settles back on the line", "inOut", (-37, 3, -0.18), (-25, 6), (-0.02, 1.0, -1.25), (4, 0, 0), (0.18, 0.95, -0.88), (1.15, 1.15, -0.25), RF, LF),
 (0.87, "skip back, the crossbow comes down", "inOut", (-20, 0, -0.03), (-18, 0), (-0.4, 0.35, -1.15), (14, 0, 0), (0.75, 0.3, -0.4), (1.1, 0.7, 0.2), RU, LU, 0.3, 0.6),
 (0.95, "feet home", "inOut", (-5, 0, -0.06), (-6, 0), (-0.9, -0.05, -0.55), (14, 0, 0), (1.02, -0.08, -0.15), (1.05, 0.75, 0.1), R0, L0, 0.6, 0.15),
]
VARIANTS = [{"weapon": "crossbow", "mode": "forward", "keys": Rig().track(xrows, 6)}]
