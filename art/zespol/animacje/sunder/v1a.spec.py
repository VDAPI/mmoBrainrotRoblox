HEADER = """Sunder v1a "kilof" (animacje.sunder, R01): the greatsword used as a pickaxe on armour. Both hands heave it straight up over
the head, the body stands on its toes with the right knee rising; the right foot stamps wide and the blade comes down steeply
onto the target's shoulder at the hit (0.32), arms high, the body still tall. It bites for a moment, then the whole body
throws itself back onto the left leg and rips the blade to the right hip, as if tearing a plate off.
Solved by tools/anim/film/kin.py and ciag.py from v1a.spec.py."""
META = {"recover": 0.28, "hit": 0.32, "trail": (0.24, 0.46), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/sunder")
from ciag import solve  # noqa: E402  both arms as one movement

RF = (0.9, -1.95, -0.85); LB = (-0.7, -1.93, 0.35); R0 = (0.34, -1.95, 0.0)
KEYS = solve([
 (0.04, "the left hand takes the grip", "linear", {
   "root": (2, 0, -0.1), "chest": (4, -4), "arm": ((0.55, 0.3, -0.95), 55, 0), "left": (-0.25, 0.1, -0.8),
   "rAnk": R0, "lAnk": (-0.38, -1.7, 0.08)}),
 (0.08, "up past the chest, the left foot in the air", "linear", {
   "root": (3, -1, -0.2), "chest": (3, -5), "arm": ((0.4, 0.75, -1.02), 70, 0), "flat": 1,
   "rAnk": R0, "lAnk": (-0.56, -1.62, 0.24)}),
 (0.12, "heave: the blade goes straight up in front, the knees load", "inOut", {
   "root": (4, -2, -0.28), "chest": (2, -6), "arm": ((0.25, 1.2, -1.0), 84, 0), "flat": 1,
   "rAnk": R0, "lAnk": LB}),
 (0.2, "the top: over the head, on the toes, the right knee up", "out", {
   "root": (-4, -4, 0.13), "chest": (-14, -10), "arm": ((0.3, 2.65, -0.62), 72, 180), "flat": 1,
   "rAnk": (0.5, -1.35, -0.4), "lAnk": (-0.7, -1.78, 0.3)}),
 (0.24, "hang: the hips already go forward", "inOut", {
   "root": (3, 0, 0.08), "chest": (-6, -6), "arm": ((0.25, 2.5, -0.85), 80, 0), "flat": 1,
   "rAnk": (0.64, -1.4, -0.7), "lAnk": (-0.7, -1.82, 0.32)}),
 (0.28, "the blade comes over", "in", {
   "root": (4, 2, -0.18), "chest": (10, 0), "arm": ((0.16, 1.95, -1.2), 38, 0), "flat": 1,
   "rAnk": (0.82, -1.7, -0.84), "lAnk": LB}),
 (0.32, "HIT: steeply down onto the shoulder, the foot stamps", "linear", {
   "root": (4, 3, -0.36), "chest": (24, 2), "arm": ((-0.12, 1.3, -1.6), -27, -3), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.36, "it bites", "out", {
   "root": (5, 3, -0.44), "chest": (29, 2), "arm": ((-0.12, 1.12, -1.6), -31, -3), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.41, "the rip: the body throws itself back", "in", {
   "root": (2, -8, -0.5), "chest": (6, -18), "arm": ((0.42, 0.6, -1.15), -8, -14), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.47, "torn off to the right hip, the weight on the left leg", "out", {
   "root": (-22, -18, -0.62), "chest": (-34, -44), "arm": ((0.85, 0.35, -0.45), 22, -48), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.55, "held", "inOut", {
   "root": (-16, -17, -0.55), "chest": (-25, -39), "arm": ((0.84, 0.3, -0.5), 16, -45), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.59, "the front foot comes back, in the air", "linear", {
   "root": (-9, -13, -0.4), "chest": (-14, -30), "arm": ((0.68, 0.33, -0.7), 20, -36), "flat": 1,
   "rAnk": (0.6, -1.6, -0.42), "lAnk": LB}),
 (0.625, "it stands, the left foot lifts", "linear", {
   "root": (-3, -9, -0.27), "chest": (-4, -20), "arm": ((0.5, 0.36, -0.85), 25, -25), "flat": 1,
   "rAnk": R0, "lAnk": (-0.6, -1.68, 0.26)}),
 (0.68, "the feet are together, the blade up", "inOut", {
   "root": (0, -4, -0.1), "chest": (1, -9), "arm": ((0.25, 0.42, -1.02), 35, -6),
   "rAnk": R0, "lAnk": (-0.36, -1.93, 0.03)}),
], flat=0.6)  # the falling blade must not roll through its edge
