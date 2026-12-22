HEADER = """Duel v1a "salut" (animacje.duel, R01): a fencer's challenge. The blade goes up before the face (0.12), then the whole body
turns side on and the straight right arm levels the point at the enemy (hit 0.22), the left hand out beside the hip. The body
stays tall, half a step forward, no lunge: a challenge, not a blow. The point holds the enemy, then the blade is whipped
down to the right: the salute is over, the fight may begin.
One set of keys for every weapon; the left arm also carries a shield clear of the body.
Solved by tools/anim/film/kin.py and charge/taran.py from v1a.spec.py."""
META = {"recover": 0.3, "hit": 0.22, "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/charge")
from taran import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
RF = (0.58, -1.95, -0.52); LB = (-0.5, -1.95, 0.15)
KEYS = solve_keys([
 (0.06, "the blade rises, the feet come together", "linear", {
   "root": (0, 4, 0), "chest": (0, 6), "arm": ((0.7, 0.75, -1.0), 60, 5),
   "shield": ((-1.05, 0.0, 0.2), 0, 95), "rAnk": R0, "lAnk": L0}),
 (0.12, "the salute: the blade upright before the face, the body tall", "out", {
   "root": (-2, 6, 0.02), "chest": (-4, 10), "arm": ((0.2, 1.35, -1.12), 88, 0), "flat": True,
   "shield": ((-1.05, 0.05, 0.3), 0, 105), "rAnk": (0.33, -1.85, -0.15), "lAnk": L0}),
 (0.17, "the hips turn side on, the point starts down", "in", {
   "root": (0, 16, 0), "chest": (-4, 28), "arm": ((0.13, 1.24, -1.55), 44, 1), "flat": True,
   "shield": ((-1.1, 0.05, 0.35), 0, 108), "rAnk": (0.5, -1.75, -0.45), "lAnk": (-0.42, -1.85, 0.08)}),
 (0.22, "HIT: the arm straight, the point at the enemy", "linear", {
   "root": (0, 26, -0.09), "chest": (-11, 46), "arm": ((0.1, 0.92, -1.75), 3, 0), "flat": True,
   "shield": ((-1.1, 0.05, 0.4), 0, 112), "rAnk": RF, "lAnk": LB}),
 (0.27, "the point settles", "out", {
   "root": (2, 28, -0.13), "chest": (-10, 49), "arm": ((0.1, 0.86, -1.78), 2, 0), "flat": True,
   "shield": ((-1.1, 0.05, 0.42), 0, 114), "rAnk": RF, "lAnk": LB}),
 (0.48, "it holds the enemy, a slow breath", "inOut", {
   "root": (0, 28, -0.09), "chest": (-14, 48), "arm": ((0.1, 0.97, -1.72), 5, 0), "flat": True,
   "shield": ((-1.1, 0.05, 0.42), 0, 114), "rAnk": RF, "lAnk": LB}),
 (0.57, "the blade whipped down to the right", "in", {
   "root": (1, 16, -0.06), "chest": (3, 26), "arm": ((1.2, 0.55, -1.5), -6, -32), "flat": True,
   "shield": ((-1.08, 0.05, 0.4), 0, 112), "rAnk": RF, "lAnk": LB}),
 (0.64, "low at the right side", "out", {
   "root": (1, 12, -0.07), "chest": (3, 18), "arm": ((1.65, 0.15, -0.68), -21, -74), "flat": True,
   "shield": ((-1.06, 0.05, 0.38), 0, 111), "rAnk": RF, "lAnk": LB}),
 (0.7, "it stays there", "inOut", {
   "root": (1, 11, -0.07), "chest": (3, 16), "arm": ((1.65, 0.15, -0.66), -20, -74), "flat": True,
   "shield": ((-1.05, 0.05, 0.36), 0, 110), "rAnk": RF, "lAnk": LB}),
 (0.79, "a calm wait, the front foot comes back", "inOut", {
   "root": (0, 6, -0.03), "chest": (1, 9), "arm": ((1.4, 0.05, -0.6), -14, -55),
   "shield": ((-1.0, 0.0, 0.25), 0, 105), "rAnk": (0.4, -1.85, -0.2), "lAnk": LB}),
], "shield")
