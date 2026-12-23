HEADER = """War Stomp v1a "jarzmo" (animacje.warStomp, R01): the greatsword is swung over the shoulder and lies level across the back of the neck,
both hands over it like on a yoke. The right knee climbs to the chest while he stands on the left leg alone; at the hit (0.3) the right
foot comes down wide and ahead with the whole weight under the iron. The knees take it, he pushes the bar up again, then the sword comes back
over the shoulder. Solved by tools/anim/film/kin.py and tup.py from v1a.spec.py; joints as in Data/SkillMotions."""
META = {"recover": 0.33, "hit": 0.3, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/warStomp")
from tup import air, at, solve  # noqa: E402

L = at(-1.05, 0.2, 34)
UP = (0.9, 1, -0.8)
R = at(1.45, -0.5, 44)
BAR = {"on": True, "arm": ((1.22, 1.66, 0.62), 0, 90), "left": (-1.22, 1.68, 0.62), "flat": 1}

KEYS = solve([
 (0.045, "the left foot steps out", "linear", {
   "root": (1, 0, -0.01), "chest": (0, -6), "arm": ((1.0, 0.7, -0.75), 62, -20), "left": (-1.0, 0.3, -0.5), "soft": True,
   "rFoot": at(0.34, 0.0, 8), "lFoot": air(-0.68, -1.6, 0.08, 18)}),
 (0.09, "on the left leg, the sword up beside the head", "linear", {
   "root": (0, 0, -0.17, 4), "chest": (0, -10, 4), "arm": ((1.15, 1.35, -0.45), 84, -80), "left": (-1.15, 0.8, -0.5), "soft": True,
   "rFoot": air(0.65, -1.6, -0.15, 20), "lFoot": L}),
 (0.15, "over the shoulder, the knee climbs", "linear", {
   "root": (-4, 0, -0.19, 8), "chest": (-6, -6, 10), "arm": ((1.35, 1.9, 0.35), 42, 112), "left": (-1.2, 1.5, -0.1), "soft": True,
   "rFoot": air(1.1, -1.05, -0.35, 34, UP), "lFoot": L}),
 (0.21, "the sword lies across the neck, the knee at the chest", "out", {
   "root": (-8, 0, -0.19, 10), "chest": (-10, 0, 14), **BAR,
   "rFoot": air(1.3, -0.4, -0.65, 40, UP), "lFoot": L, "look": (4, 0)}),
 (0.255, "the foot hangs over the ground", "linear", {
   "root": (-7, 0, -0.2, 9), "chest": (-8, 0, 12), **BAR,
   "rFoot": air(1.4, -0.35, -0.65, 42, UP), "lFoot": L}),
 (0.3, "HIT: the right foot alone hits the ground, far ahead", "linear", {
   "root": (10, 0, -0.56, -2), "chest": (24, 0, -5), **BAR, "rFoot": R, "lFoot": L}),
 (0.36, "the whole weight and the iron sink into it", "out", {
   "root": (16, 0, -0.87, -3), "chest": (35, 0, -7), **BAR, "rFoot": R, "lFoot": L, "look": (-6, 0)}),
 (0.48, "he pushes the bar up again", "inOut", {
   "root": (3, 0, -0.44, 1), "chest": (2, 0, 2), **BAR, "rFoot": R, "lFoot": L, "look": (4, 0)}),
 (0.53, "the bar is lifted off the neck, the left hand lets go", "linear", {
   "root": (3, 0, -0.38, 1), "chest": (2, -2, 1), "arm": ((1.3, 1.75, 0.6), 25, 100), "left": (-1.25, 1.5, 0.2), "soft": True,
   "rFoot": R, "lFoot": L}),
 (0.57, "the sword leaves the neck, the right foot comes back", "linear", {
   "root": (2, 0, -0.3), "chest": (2, -6), "arm": ((1.4, 1.7, 0.7), 40, 110), "left": (-1.2, 1.3, -0.2), "soft": True,
   "rFoot": air(1.1, -1.6, -0.3, 28), "lFoot": L}),
 (0.67, "over the shoulder", "linear", {
   "root": (0, 0, 0.0), "chest": (1, -8), "arm": ((1.15, 1.1, -0.55), 82, -60), "left": (-1.05, 0.5, -0.5), "soft": True,
   "rFoot": at(0.36, 0.0, 10), "lFoot": air(-0.6, -1.62, 0.08, 16)}),
 (0.76, "into the guard", "out", {
   "root": (0, 0, 0), "chest": (1, -2), "arm": ((0.98, 0.1, -0.75), 45, 0), "left": (-0.96, -0.05, -0.25),
   "rFoot": "rest", "lFoot": "rest"}),
], flat=.25)
