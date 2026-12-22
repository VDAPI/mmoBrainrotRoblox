HEADER = """Sunder v1b "przebicie" (animacje.sunder, R01): the point finds the gap in the plates. The sword is drawn back beside the
right cheek, level, both hands on the grip, the body coiled over the right leg with the left knee up; the left foot steps
and the hips drive a long level thrust at the hit (0.32), one line from the right heel to the point. Then the
whole body turns left and tears the blade out sideways, hilt to the left hip, ripping the plate off with it.
Solved by tools/anim/film/kin.py and charge/taran.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.32, "trail": (0.26, 0.47), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/charge")
from taran import solve_keys  # noqa: E402

LF = (-0.48, -1.95, -1.05); RB = (0.5, -1.88, 1.12)
KEYS = solve_keys([
 (0.04, "the left hand takes the grip", "linear", {
   "root": (0, -6, -0.1), "chest": (2, -14), "arm": ((0.65, 0.35, -0.85), 48, 0),
   "left": (-0.25, 0.3, -0.85), "rAnk": (0.37, -1.9, 0.15), "lAnk": (-0.34, -1.95, 0)}),
 (0.12, "the hilt goes up to the right cheek, the weight back", "inOut", {
   "root": (-3, -20, -0.28), "chest": (-4, -40), "arm": ((0.65, 0.85, -0.7), 28, 6),
   "flat": True, "rAnk": RB, "lAnk": (-0.35, -1.85, -0.1)}),
 (0.17, "drawn back, level", "linear", {
   "root": (-5, -24, -0.37), "chest": (-7, -50), "arm": ((0.75, 0.98, -0.52), 17, 10),
   "flat": True, "rAnk": RB, "lAnk": (-0.4, -1.5, -0.3)}),
 (0.22, "coiled: the point at the target, the left knee up", "out", {
   "root": (-7, -28, -0.45), "chest": (-10, -58), "arm": ((0.85, 1.0, -0.4), 7, 14),
   "flat": True, "rAnk": RB, "lAnk": (-0.4, -1.3, -0.55)}),
 (0.27, "the hips go first, the blade waits", "in", {
   "root": (8, -14, -0.52), "chest": (10, -36), "arm": ((0.58, 0.85, -0.88), 6, 8),
   "flat": True, "rAnk": RB, "lAnk": (-0.42, -1.7, -1.0)}),
 (0.295, "the hilt drives forward, level", "linear", {
   "root": (9, -5, -0.57), "chest": (20, -14), "arm": ((0.32, 0.82, -1.35), 5, 3),
   "flat": True, "rAnk": RB, "lAnk": (-0.45, -1.84, -1.04)}),
 (0.32, "HIT: the long thrust, one line from the heel to the point", "linear", {
   "root": (8, 4, -0.62), "chest": (30, 10), "arm": ((0.2, 0.7, -1.8), -2, 0),
   "flat": True, "rAnk": RB, "lAnk": LF}),
 (0.365, "deeper", "out", {
   "root": (9, 6, -0.7), "chest": (34, 14), "arm": ((0.18, 0.55, -1.9), -3, 0),
   "flat": True, "rAnk": RB, "lAnk": LF}),
 (0.415, "the wrench: the whole body turns away with the hilt", "in", {
   "root": (7, 12, -0.7), "chest": (20, 24), "arm": ((-0.2, 0.5, -1.4), 2, 32),
   "flat": True, "rAnk": RB, "lAnk": LF}),
 (0.44, "tearing through", "linear", {
   "root": (5, 17, -0.68), "chest": (12, 36), "arm": ((-0.45, 0.36, -1.1), 5, 57),
   "flat": True, "rAnk": RB, "lAnk": LF}),
 (0.47, "torn out to the left, the plate ripped off sideways", "out", {
   "root": (4, 22, -0.66), "chest": (4, 46), "arm": ((-0.65, 0.25, -0.8), 8, 80),
   "flat": True, "rAnk": RB, "lAnk": LF}),
 (0.55, "held", "inOut", {
   "root": (4, 20, -0.62), "chest": (5, 42), "arm": ((-0.62, 0.2, -0.85), 4, 74),
   "flat": True, "rAnk": RB, "lAnk": LF}),
 (0.62, "the blade comes round to the front, the front foot steps back", "inOut", {
   "root": (2, 9, -0.38), "chest": (3, 18), "arm": ((-0.2, 0.3, -1.05), 16, 38),
   "flat": True, "rAnk": RB, "lAnk": (-0.4, -1.72, -0.5)}),
 (0.68, "the feet close", "inOut", {
   "root": (1, -2, -0.14), "chest": (2, -4), "arm": ((0.18, 0.42, -1.04), 34, 6),
   "rAnk": (0.38, -1.8, 0.35), "lAnk": (-0.34, -1.95, -0.03)}),
], "two")
