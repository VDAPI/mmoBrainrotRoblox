HEADER = """Rend v1b "zerwanie z ostrza" (animacje.rend, R01): stabbed in high, kicked off the blade. The hilt goes up to the right
shoulder with the point at the target, a running step onto the right leg drives it in from above at the hit (0.32). The left
foot swings through and plants on the target, and the leg and the back tear the blade out: the body leans away on one leg,
the sword flies out wide to the right. Then the foot comes down.
Solved by tools/anim/film/kin.py and sunder/ciag.py from v1b.spec.py."""
META = {"recover": 0.27, "hit": 0.32, "trail": (0.24, 0.54), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/sunder")
from ciag import solve  # noqa: E402  both arms as one movement

RF = (0.68, -1.95, -0.55); LB = (-1.05, -1.86, 0.72); R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
KEYS = solve([
 (0.05, "the left hand takes the grip", "linear", {
   "root": (0, -4, -0.06), "chest": (0, -8), "arm": ((0.6, 0.45, -0.95), 40, 0), "left": (-0.05, 0.35, -0.8),
   "rAnk": R0, "lAnk": (-0.4, -1.72, 0.2)}),
 (0.1, "the hilt rises on the right", "linear", {
   "root": (-2, -12, -0.1), "chest": (-6, -16), "arm": ((0.55, 0.7, -1.05), 26, 6), "flat": 1,
   "rAnk": (0.35, -1.8, 0.0), "lAnk": (-0.45, -1.93, 0.5)}),
 (0.15, "past the shoulder, the elbow swings out", "linear", {
   "root": (-5, -19, -0.16), "chest": (-14, -22), "arm": ((0.45, 1.05, -1.1), 10, 6), "flat": 1,
   "rAnk": (0.36, -1.5, -0.2), "lAnk": (-0.45, -1.93, 0.5)}),
 (0.2, "at the shoulder, the point on the target, the right knee up", "out", {
   "root": (-8, -20, -0.2), "chest": (-20, -28), "arm": ((0.42, 1.55, -0.85), -2, 8), "flat": 1,
   "rAnk": (0.36, -1.35, -0.4), "lAnk": (-0.45, -1.93, 0.5)}),
 (0.25, "falling onto the target", "inOut", {
   "root": (4, -16, -0.2), "chest": (0, -24), "arm": ((0.4, 1.62, -1.1), -6, 8), "flat": 1,
   "rAnk": (0.5, -1.55, -0.6), "lAnk": (-0.6, -1.9, 0.6)}),
 (0.32, "HIT: driven in from above, the whole body behind it", "in", {
   "root": (24, 4, -0.36), "chest": (30, -4), "arm": ((-0.02, 1.15, -1.75), -12, 4), "flat": 1,
   "rAnk": RF, "lAnk": LB}),
 (0.355, "it sticks, the left knee swings through", "out", {
   "root": (12, 0, -0.34), "chest": (20, -4), "arm": ((-0.02, 1.02, -1.6), -11, 4), "flat": 1,
   "rAnk": RF, "lAnk": (-0.62, -1.25, -0.3)}),
 (0.39, "the foot on the target", "out", {
   "root": (-6, -8, -0.3), "chest": (4, -14), "arm": ((0.22, 0.98, -1.1), -6, 2), "flat": 1,
   "rAnk": RF, "lAnk": (-0.25, -0.5, -1.45)}),
 (0.43, "the leg presses, the blade still holds", "inOut", {
   "root": (-10, -10, -0.4), "chest": (2, -16), "arm": ((0.25, 1.0, -1.08), -5, 0), "flat": 1,
   "rAnk": RF, "lAnk": (-0.25, -0.5, -1.45)}),
 (0.48, "RIP: kicked off the blade", "in", {
   "root": (-24, -18, -0.32), "chest": (-24, -44), "arm": ((0.88, 1.2, -0.25), 12, -50), "flat": 1,
   "rAnk": RF, "lAnk": (-0.2, -0.3, -1.75)}),
 (0.53, "the sword flies out to the right", "out", {
   "root": (-26, -22, -0.32), "chest": (-28, -54), "arm": ((1.05, 1.3, 0.0), 18, -86), "flat": 1,
   "rAnk": RF, "lAnk": (-0.2, -0.35, -1.72)}),
 (0.6, "held", "inOut", {
   "root": (-20, -20, -0.32), "chest": (-22, -50), "arm": ((1.12, 1.2, -0.25), 14, -82), "flat": 1,
   "rAnk": RF, "lAnk": (-0.24, -0.75, -1.4)}),
 (0.67, "the foot comes down", "inOut", {
   "root": (-4, -14, -0.3), "chest": (-4, -34), "arm": ((0.9, 0.75, -0.75), 20, -52), "flat": 1,
   "rAnk": RF, "lAnk": (-0.34, -1.8, -0.4)}),
 (0.72, "it stands", "linear", {
   "root": (0, -7, -0.2), "chest": (0, -16), "arm": ((0.65, 0.5, -0.95), 30, -24), "flat": 1,
   "rAnk": (0.34, -1.75, -0.2), "lAnk": L0}),
 (0.76, "feet together", "inOut", {
   "root": (0, -2, -0.08), "chest": (2, -4), "arm": ((0.42, 0.4, -1.0), 40, -4), "left": (-0.1, 0.35, -0.8),
   "rAnk": R0, "lAnk": L0}),
], flat=0.6)
