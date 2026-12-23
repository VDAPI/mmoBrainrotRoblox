HEADER = """Rend v1a "wydarcie" (animacje.rend, R01): the greatsword goes in low and is torn out upwards. The blade drops to the right
of the knees while the body sinks over the right leg, then the hips drive it up under the target's ribs at the hit (0.32).
It sticks there for a moment, the shoulders get under the hilt, and the legs rip it free: the body springs from the crouch
into the air and both arms fling the blade up and back out to the right, the way it came. No second cut: the tearing is the second beat.
Solved by tools/anim/film/kin.py and sunder/ciag.py from v1a.spec.py."""
META = {"recover": 0.28, "hit": 0.32, "trail": (0.22, 0.5), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/sunder")
from ciag import solve  # noqa: E402  both arms as one movement

RF = (1.1, -1.95, -1.05); LB = (-0.78, -1.93, 0.45); R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
LL = (-0.95, -1.95, 0.35); RL = (1.1, -1.95, -0.6)
KEYS = solve([
 (0.05, "the left hand takes the grip", "linear", {
   "root": (2, -4, -0.12), "chest": (6, -10), "arm": ((0.55, 0.1, -0.95), 34, -12), "left": (-0.1, 0.1, -0.75),
   "rAnk": R0, "lAnk": (-0.44, -1.7, 0.12)}),
 (0.11, "the blade falls to the right, the left foot steps back", "linear", {
   "root": (8, -14, -0.45), "chest": (18, -30), "arm": ((0.75, 0.0, -0.8), 2, -42), "flat": 1,
   "rAnk": R0, "lAnk": LB}),
 (0.19, "coiled low on the right leg, the blade beside the knees", "out", {
   "root": (14, -26, -0.85), "chest": (36, -52), "arm": ((0.92, -0.25, -0.55), -8, -76), "flat": 1,
   "rAnk": R0, "lAnk": LB}),
 (0.245, "the hips go first, the right foot in the air", "inOut", {
   "root": (16, -10, -0.92), "chest": (38, -38), "arm": ((0.78, -0.3, -0.85), -8, -60), "flat": 1,
   "rAnk": (0.8, -1.7, -0.6), "lAnk": LB}),
 (0.285, "driven in from below", "in", {
   "root": (16, 4, -0.92), "chest": (34, -12), "arm": ((0.42, -0.25, -1.25), 2, -26), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.32, "HIT: under the ribs", "linear", {
   "root": (16, 10, -0.9), "chest": (30, 6), "arm": ((0.0, -0.05, -1.5), 14, 0), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.38, "it sticks: the hips sink under the hilt", "out", {
   "root": (12, 14, -1.0), "chest": (26, 14), "arm": ((-0.08, -0.02, -1.4), 21, 5), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.42, "the legs tear it loose", "in", {
   "root": (4, 4, -0.45), "chest": (6, 0), "arm": ((0.1, 0.95, -1.35), 46, -6), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.455, "RIP: torn out upwards, both feet leave the ground", "linear", {
   "root": (-6, -14, 0.2), "chest": (-8, -28), "arm": ((0.6, 1.8, -0.98), 68, -40), "flat": 1,
   "rAnk": (1.0, -1.5, -0.76), "lAnk": (-0.86, -1.5, 0.52)}),
 (0.5, "in the air, both arms fling the blade out to the right", "out", {
   "root": (-10, -28, 0.45), "chest": (-18, -58), "arm": ((1.12, 1.95, -0.35), 56, -92), "flat": 1,
   "rAnk": (1.02, -1.2, -0.58), "lAnk": (-0.95, -1.25, 0.46)}),
 (0.555, "both feet land hard, the blade still high", "in", {
   "root": (0, -28, -0.55), "chest": (0, -60), "arm": ((1.15, 1.3, -0.4), 58, -98), "flat": 1,
   "rAnk": RL, "lAnk": LL}),
 (0.62, "held", "out", {
   "root": (-2, -25, -0.42), "chest": (-4, -54), "arm": ((1.12, 1.35, -0.42), 61, -92), "flat": 1,
   "rAnk": RL, "lAnk": LL}),
 (0.68, "the blade comes down in front, the right foot steps back", "linear", {
   "root": (0, -12, -0.26), "chest": (0, -26), "arm": ((0.75, 0.95, -0.85), 54, -46), "flat": 1,
   "rAnk": (0.6, -1.65, -0.3), "lAnk": LL}),
 (0.715, "the left foot follows", "linear", {
   "root": (0, -4, -0.18), "chest": (1, -8), "arm": ((0.45, 0.7, -1.02), 42, -16), "flat": 1,
   "rAnk": R0, "lAnk": (-0.6, -1.7, 0.18)}),
 (0.75, "feet together", "inOut", {
   "root": (0, -1, -0.08), "chest": (2, -3), "arm": ((0.38, 0.42, -1.02), 40, 2), "left": (-0.1, 0.35, -0.8),
   "rAnk": R0, "lAnk": L0}),
], flat=0.6)
