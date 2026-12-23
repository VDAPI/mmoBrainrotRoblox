HEADER = """Duel v1b "ty, tutaj!" (animacje.duel, R01): the brawler's challenge. The weapon is slung onto the right shoulder, the left foot
stamps half a step ahead and the straight left arm points at the enemy, all at the hit (0.22), the chin up. Then the arm
is lashed down twice at the ground between the two: here, in this circle. The weapon rests on the shoulder all the time.
One set of keys for every weapon; the left arm also carries a shield clear of the body.
Solved by tools/anim/film/kin.py and charge/taran.py from v1b.spec.py."""
META = {"recover": 0.3, "hit": 0.22, "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/charge")
from taran import solve_keys  # noqa: E402

RB = (0.5, -1.95, 0.25); LF = (-0.45, -1.95, -0.65); L0 = (-0.34, -1.95, 0.0)
REST = ((0.68, 1.15, -0.8), 32, -155)
KEYS = solve_keys([
 (0.07, "the weapon swings up at the right side", "linear", {
   "root": (0, 4, -0.04), "chest": (0, 6), "arm": ((1.25, 0.7, -0.85), 75, -10),
   "shield": ((-1.05, 0.2, -0.45), 0, 90), "rAnk": (0.45, -1.88, 0.12), "lAnk": L0}),
 (0.14, "over the shoulder, the left fist drawn to the chest", "linear", {
   "root": (-4, 10, -0.02), "chest": (-6, 18), "arm": ((0.95, 1.25, -0.85), 72, -160),
   "shield": ((-0.85, 0.95, -0.75), 0, 70), "rAnk": RB, "lAnk": (-0.4, -1.55, -0.4)}),
 (0.22, "HIT: YOU. The foot stamps, the arm points, the weapon lands on the shoulder", "linear", {
   "root": (-3, -14, -0.14), "chest": (-3, -26), "arm": REST, "flat": True,
   "shield": ((-0.85, 1.2, -1.9), 0, 90), "rAnk": RB, "lAnk": LF}),
 (0.27, "settles", "out", {
   "root": (-4, -16, -0.17), "chest": (-5, -30), "arm": REST, "flat": True,
   "shield": ((-0.85, 1.22, -1.96), 0, 90), "rAnk": RB, "lAnk": LF}),
 (0.4, "holds the enemy, the chin up", "inOut", {
   "root": (-5, -16, -0.12), "chest": (-8, -30), "arm": REST, "flat": True, "look": (6, 0),
   "shield": ((-0.85, 1.32, -1.92), 2, 90), "rAnk": RB, "lAnk": LF}),
 (0.5, "HERE: the arm lashed down at the ground between them", "in", {
   "root": (4, -14, -0.26), "chest": (13, -28), "arm": REST, "flat": True,
   "shield": ((-1.0, 0.18, -1.42), 0, 90), "rAnk": RB, "lAnk": LF}),
 (0.57, "the arm lifts high again", "inOut", {
   "root": (0, -14, -0.16), "chest": (2, -28), "arm": REST, "flat": True,
   "shield": ((-0.95, 1.0, -1.8), 0, 90), "rAnk": RB, "lAnk": LF}),
 (0.64, "HERE, once more", "in", {
   "root": (4, -14, -0.27), "chest": (13, -28), "arm": REST, "flat": True,
   "shield": ((-1.0, 0.14, -1.4), 0, 90), "rAnk": RB, "lAnk": LF}),
 (0.74, "the weapon lifts off the shoulder", "inOut", {
   "root": (0, -6, -0.1), "chest": (2, -8), "arm": ((1.25, 1.0, -0.85), 80, 0),
   "shield": ((-0.95, 0.1, -0.8), 0, 90), "rAnk": RB, "lAnk": (-0.4, -1.8, -0.35)}),
 (0.82, "down before him", "inOut", {
   "root": (0, -2, -0.04), "chest": (1, -3), "arm": ((1.1, 0.3, -0.8), 40, 0),
   "shield": ((-1.02, 0.0, -0.4), 0, 90), "rAnk": (0.42, -1.85, 0.12), "lAnk": L0}),
], "shield")
