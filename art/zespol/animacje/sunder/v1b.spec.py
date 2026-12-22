HEADER = """Sunder v1b "przebicie" (animacje.sunder, R01): the point finds the gap in the plates. The sword is drawn back level beside
the right ribs, both hands at the grip, well out to the right of the head, the body coiled over the right leg with
the left knee up; the left foot steps and the hips drive a long low thrust at the hit (0.32): the body goes sideways
behind it, one straight line from the right heel over the back to the hands. At once (0.35) the whole body turns on to the
left and tears the blade out sideways, hilt to the left hip, ripping the plate off with it.
Solved by tools/anim/film/kin.py and ciag.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.32, "trail": (0.26, 0.45), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/sunder")
from ciag import solve  # noqa: E402  both arms as one movement

LF = (-0.52, -1.95, -1.0); RB = (0.65, -1.88, 1.42); L0 = (-0.34, -1.95, 0.0)
KEYS = solve([
 (0.035, "the left hand takes the grip, the right foot lifts", "linear", {
   "root": (0, -7, -0.1), "chest": (2, -16), "arm": ((0.75, 0.35, -0.75), 42, 0),
   "left": (-0.05, 0.3, -0.8), "rAnk": (0.37, -1.68, 0.12), "lAnk": L0}),
 (0.075, "the right foot steps far back, in the air", "linear", {
   "root": (-1, -17, -0.22), "chest": (0, -36), "arm": ((0.78, 0.5, -0.68), 27, 2),
   "soft": True, "rAnk": (0.56, -1.46, 1.05), "lAnk": L0}),
 (0.12, "it lands, the hilt goes back past the shoulder", "linear", {
   "root": (-4, -28, -0.38), "chest": (-5, -56), "arm": ((1.03, 0.62, -0.34), 14, 4),
   "soft": True, "flat": -1, "rAnk": RB, "lAnk": (-0.36, -1.85, -0.1)}),
 (0.17, "drawn back, level", "out", {
   "root": (-7, -35, -0.45), "chest": (-10, -68), "arm": ((1.25, 0.7, -0.06), 8, 4),
   "flat": -1, "rAnk": RB, "lAnk": (-0.42, -1.48, -0.42)}),
 (0.22, "coiled: the point at the target, the left knee up", "inOut", {
   "root": (-8, -37, -0.48), "chest": (-12, -71), "arm": ((1.28, 0.68, 0.0), 7, 4),
   "flat": -1, "rAnk": RB, "lAnk": (-0.45, -1.32, -0.6)}),
 (0.265, "the hips go first, the blade waits", "in", {
   "root": (6, -16, -0.58), "chest": (8, -36), "arm": ((0.62, 0.4, -0.78), 5, 4),
   "soft": True, "rAnk": RB, "lAnk": (-0.5, -1.6, -0.95)}),
 (0.295, "the hilt drives forward, level", "linear", {
   "root": (15, 6, -0.68), "chest": (30, 8), "arm": ((0.12, 0.32, -1.5), 1, 2),
   "soft": True, "flat": 1, "rAnk": RB, "lAnk": (-0.52, -1.82, -1.0)}),
 (0.32, "HIT: the long thrust, one line from the heel to the hands", "linear", {
   "root": (21, 22, -0.76), "chest": (48, 50), "arm": ((-0.25, 0.25, -2.05), -3, 0),
   "flat": 1, "rAnk": RB, "lAnk": LF}),
 (0.35, "deeper, already turning", "linear", {
   "root": (20, 25, -0.79), "chest": (45, 55), "arm": ((-0.4, 0.2, -1.98), -2, 12),
   "flat": 1, "rAnk": RB, "lAnk": LF}),
 (0.385, "the wrench: the whole body turns away with the hilt", "linear", {
   "root": (14, 27, -0.77), "chest": (29, 59), "arm": ((-0.62, 0.22, -1.55), 3, 42),
   "soft": True, "flat": 1, "rAnk": RB, "lAnk": LF}),
 (0.415, "tearing through", "linear", {
   "root": (9, 29, -0.74), "chest": (15, 62), "arm": ((-0.78, 0.22, -1.1), 6, 66),
   "soft": True, "flat": 1, "rAnk": RB, "lAnk": LF}),
 (0.45, "torn out to the left, the plate ripped off sideways", "out", {
   "root": (5, 30, -0.76), "chest": (2, 64), "arm": ((-0.88, 0.2, -0.75), 9, 86),
   "flat": 1, "rAnk": RB, "lAnk": LF}),
 (0.53, "held", "inOut", {
   "root": (5, 28, -0.74), "chest": (4, 60), "arm": ((-0.85, 0.16, -0.8), 6, 80),
   "flat": 1, "rAnk": RB, "lAnk": LF}),
 (0.57, "the front foot comes back, in the air", "linear", {
   "root": (3, 20, -0.62), "chest": (4, 40), "arm": ((-0.52, 0.25, -0.98), 13, 56),
   "soft": True, "flat": 1, "rAnk": RB, "lAnk": (-0.43, -1.6, -0.5)}),
 (0.61, "it stands, the rear foot lifts", "linear", {
   "root": (2, 9, -0.32), "chest": (3, 18), "arm": ((-0.15, 0.33, -1.04), 22, 32),
   "soft": True, "flat": 1, "rAnk": (0.58, -1.62, 1.05), "lAnk": L0}),
 (0.645, "the rear foot comes in, in the air", "linear", {
   "root": (1, 2, -0.2), "chest": (2, 4), "arm": ((0.1, 0.4, -1.04), 30, 14),
   "flat": 1, "rAnk": (0.45, -1.52, 0.4), "lAnk": L0}),
 (0.68, "the feet are together", "inOut", {
   "root": (1, -2, -0.1), "chest": (2, -4), "arm": ((0.25, 0.42, -1.02), 36, 4),
   "rAnk": (0.36, -1.93, 0.04), "lAnk": L0}),
])
