HEADER = """War Stomp v1b "nożyce" (animacje.warStomp, R01): the leg and the sword pass each other like scissors. The sword drops low to the
left while the right leg swings high out to the right; at the hit (0.3) the foot crashes down far to the front right and both fists
are rammed down before the belly with it, the blade snaps upright beside the head. The weight rolls onto the foot and the fists sink
with it, he shoves himself off and the sword tips forward into its guard.
Solved by tools/anim/film/kin.py and tup.py from v1b.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.33, "hit": 0.3, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/warStomp")
from tup import air, at, solve  # noqa: E402

L0 = L = at(-1.1, 0.7, 38)
R = at(1.4, -0.7, 50)
UP = (1, 1, -1)

KEYS = solve([
 (0.045, "the left foot steps back and out", "linear", {
   "root": (0, 2, -0.01), "chest": (3, 8), "arm": ((0.75, 0.15, -1.0), 24, 22), "flat": 1, "left": (-0.75, 0.25, -0.65),
   "rFoot": at(0.34, 0.0, 8), "lFoot": air(-0.66, -1.52, 0.3, 22)}),
 (0.09, "the sword swings down across the front, the right foot leaves the ground", "linear", {
   "root": (0, 6, -0.3, 4), "chest": (4, 14, 4), "arm": ((0.45, 0.25, -1.15), 14, 48), "flat": 1, "left": (-0.55, 0.5, -0.95),
   "rFoot": air(0.65, -1.62, -0.1, 24), "lFoot": L0}),
 (0.17, "the sword low on the left, the leg swings out", "linear", {
   "root": (-6, 4, -0.36, 10), "chest": (-2, 30, 12), "arm": ((0.0, 0.1, -1.1), -4, 92), "flat": 1, "blade": 0.7,
   "rFoot": air(1.55, -1.0, -0.8, 48, UP), "lFoot": L0}),
 (0.235, "the leg at its highest", "out", {
   "root": (-12, 2, -0.38, 14), "chest": (-8, 34, 18), "arm": ((-0.05, 0.05, -1.05), -8, 104), "flat": 1, "blade": 0.7,
   "rFoot": air(1.75, -0.45, -0.95, 52, UP), "lFoot": L0}),
 (0.3, "HIT: the foot down on the front right, the fists rammed down with it, the blade upright", "in", {
   "root": (8, -16, -0.6, -4), "chest": (14, 8, -14), "arm": ((-0.2, -0.25, -1.25), 79, 65), "flat": 1, "blade": 0.7,
   "rFoot": R, "lFoot": L}),
 (0.37, "the weight rolls onto the foot", "out", {
   "root": (12, -20, -0.78, -6), "chest": (22, 2, -19), "arm": ((-0.2, -0.45, -1.3), 80, 65), "flat": 1, "blade": 0.7,
   "rFoot": R, "lFoot": L}),
 (0.5, "he stands on it", "inOut", {
   "root": (4, -17, -0.52, -2), "chest": (5, 6, -9), "arm": ((-0.2, -0.3, -1.2), 79, 65), "flat": 1, "blade": 0.7,
   "rFoot": R, "lFoot": L}),
 (0.6, "shoves himself off, the sword tips forward", "in", {
   "root": (2, -6, -0.42), "chest": (6, 4), "arm": ((0.1, -0.1, -1.25), 70, 40), "flat": 1, "blade": 0.7, "soft": True,
   "rFoot": air(1.05, -1.6, -0.5, 34), "lFoot": L}),
 (0.68, "the foot comes in", "linear", {
   "root": (0, -1, 0.0), "chest": (3, 0), "arm": ((0.55, 0.6, -1.1), 54, 24), "flat": 1, "soft": True, "left": (-0.6, 0.6, -0.8),
   "rFoot": at(0.38, 0.0, 12), "lFoot": air(-0.6, -1.56, 0.22, 20)}),
 (0.76, "into the guard", "out", {
   "root": (0, 0, 0), "chest": (1, -2), "arm": ((0.9, 0.12, -0.8), 45, 0), "flat": 1, "left": (-0.96, -0.02, -0.3),
   "rFoot": "rest", "lFoot": "rest"}),
], flat=.25)
