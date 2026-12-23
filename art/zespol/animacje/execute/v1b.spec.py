HEADER = """Execute v1b "dobicie" (animacje.execute, R01): the last thrust, from above. The hilt goes up in front of the face, elbows high, and the blade
looks down at the target; he stands on the right leg, left knee high, and aims (0.31). The left foot falls far forward
and the point goes steeply down into the target's chest, hands in front of the shoulders, clear of the chin (hit 0.40); then the whole weight follows on to the
hilt, the rear foot off the ground, and drives it lower (0.47), once more with a second push (0.61). He steps back and the blade comes free.
Solved by tools/anim/film/kin.py and wyrok.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.4, "trail": (0.33, 0.48), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/execute")
from wyrok import solve  # noqa: E402

R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RB = (0.52, -1.95, 0.12)
LF = dict(at=(-0.5, -1.15), out=4)

KEYS = solve([
 (0.06, "the left hand takes the grip", "linear", {
   "root": (0, -4, -0.03), "chest": (0, -8), "flat": .3, "arm": ((0.7, 0.75, -1.0), 32, 0),
   "rFoot": dict(air=(0.44, -1.7, 0.08), out=14), "lFoot": L0}),
 (0.13, "the hilt climbs past the shoulder, the point stays on the target", "linear", {
   "root": (-2, -8, 0.0), "chest": (-4, -18), "flat": .5, "arm": ((0.62, 1.7, -1.05), 8, 2),
   "rFoot": RB, "lFoot": (-0.34, -1.88, -0.04)}),
 (0.22, "the hilt before the face, elbows high, the point looks down", "out", {
   "root": (-6, -10, 0.05), "chest": (-12, -22), "arm": ((0.55, 2.25, -0.92), -8, 6),
   "rFoot": RB, "lFoot": dict(air=(-0.4, -1.4, -0.4), out=4)}),
 (0.32, "he aims: tall on the right leg, the left knee high", "inOut", {
   "root": (-7, -11, 0.07), "chest": (-15, -24), "arm": ((0.55, 2.32, -0.86), -14, 6),
   "rFoot": (0.52, -1.9, 0.12), "lFoot": dict(air=(-0.42, -1.1, -0.6), out=4)}),
 (0.365, "the hips fall forward", "in", {
   "root": (4, -4, -0.1), "chest": (1, 10), "lElb": (-0.9, 1.45, -0.5), "arm": ((-0.1, 1.95, -1.3), -25, 0),
   "rFoot": dict(at=(0.52, 0.12), out=10), "lFoot": dict(air=(-0.48, -1.5, -1.0), out=4)}),
 (0.4, "HIT: down into the chest from above", "linear", {
   "root": (12, 4, -0.36), "chest": (15, 34), "lElb": (-1.4, 1.2, -0.6), "flat": .7, "arm": ((-0.8, 1.15, -1.52), -36, -9),
   "rFoot": dict(air=(0.62, -1.55, 0.75), out=14), "lFoot": LF}),
 (0.47, "the whole weight on the hilt, the rear foot off the ground", "out", {
   "root": (22, 6, -0.52), "chest": (36, 38), "lElb": (-1.4, 0.7, -0.5), "flat": .7, "arm": ((-0.86, 0.7, -1.5), -36, -8),
   "rFoot": dict(air=(0.62, -1.4, 1.15), out=14), "lFoot": LF}),
 (0.54, "a breath: the hips come up again, the hilt slides up", "inOut", {
   "root": (15, 6, -0.25), "chest": (25, 34), "lElb": (-1.4, 0.8, -0.5), "flat": .7, "arm": ((-0.86, 1.02, -1.4), -40, -8),
   "rFoot": dict(air=(0.62, -1.5, 1.1), out=14), "lFoot": LF}),
 (0.61, "pressed home", "in", {
   "root": (27, 6, -0.68), "chest": (42, 40), "lElb": (-1.4, 0.6, -0.6), "flat": .7, "arm": ((-0.88, 0.45, -1.5), -32, -8),
   "rFoot": dict(air=(0.62, -1.35, 1.2), out=14), "lFoot": LF}),
 (0.7, "the rear foot lands, he draws it out", "in", {
   "root": (6, -2, -0.3), "chest": (10, 8), "flat": .5, "arm": ((-0.15, 0.95, -1.35), -16, 0),
   "rFoot": dict(at=(0.5, 0.35), out=14), "lFoot": LF}),
 (0.76, "the front foot comes back", "linear", {
   "root": (0, -4, -0.08), "chest": (0, -10), "flat": .3, "arm": ((0.4, 0.75, -1.15), 8, 0),
   "rFoot": dict(at=(0.45, 0.2), out=8), "lFoot": dict(air=(-0.42, -1.65, -0.5), out=4)}),
 (0.83, "the feet close, the blade up", "out", {
   "root": (0, -3, -0.03), "chest": (1, -6), "flat": 0, "arm": ((0.6, 0.45, -1.0), 28, 0),
   "rFoot": (0.36, -1.93, 0.03), "lFoot": L0}),
], high=True, tie=4, side=-1)
