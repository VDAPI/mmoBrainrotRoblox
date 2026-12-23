HEADER = """Execute v1a "kat" (animacje.execute, R01): the sentence and the axe. The greatsword is drawn round low on the right and up behind the
back in one slow wheel, he rises over it and stands still, tall and narrow (0.31); then everything drops: the left knee hits
the ground as the straight arms bring the blade level into the target's chest (hit 0.40). The point sinks to the earth (0.47) and he
stays there on one knee, head bowed, for a moment of silence before he rises.
Solved by tools/anim/film/kin.py and wyrok.py from v1a.spec.py."""
META = {"recover": 0.28, "hit": 0.4, "trail": (0.31, 0.47), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/execute")
from wyrok import solve  # noqa: E402

R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
RF = dict(at=(0.95, -0.95), out=20)
RS = dict(at=(0.62, -0.3), out=16)
KNEEL = dict(air=(-0.72, -1.62, 0.74), knee=(-0.3, -1, -0.6))
LH = dict(at=(-0.36, 0.0), out=6)  # the heel lifts, the toes stay

KEYS = solve([
 (0.05, "the left hand takes the grip, the right foot steps out", "linear", {
   "root": (2, -4, -0.03), "chest": (4, -10), "arm": ((0.7, 0.25, -0.95), 32, -22), "left": (0.0, 0.1, -0.85),
   "rFoot": dict(air=(0.48, -1.78, -0.15), out=10), "lFoot": L0}),
 (0.11, "the blade swings down round the right side", "linear", {
   "root": (2, -14, -0.14), "chest": (5, -34), "arm": ((1.05, 0.25, -0.65), 2, -75), "flat": 1,
   "rFoot": RS, "lFoot": LH}),
 (0.17, "low behind him, the weight on the right leg", "linear", {
   "root": (0, -20, -0.17), "chest": (2, -46), "arm": ((1.25, 0.7, -0.15), 4, -128), "flat": 1,
   "rFoot": RS, "lFoot": LH}),
 (0.23, "it climbs behind the shoulder", "linear", {
   "root": (-2, -12, -0.04), "chest": (-6, -28), "arm": ((0.98, 2.05, -0.12), 34, -150), "flat": 1,
   "rFoot": RS, "lFoot": LH}),
 (0.28, "the top: over the head, on the toes", "out", {
   "root": (-4, -4, 0.1), "chest": (-10, -10), "arm": ((0.64, 2.85, -0.46), 72, -160), "flat": 1,
   "rFoot": dict(air=(0.56, -1.7, -0.25), out=10), "lFoot": dict(air=(-0.34, -1.84, 0.02), out=4)}),
 (0.33, "the silence before: it hangs", "inOut", {
   "root": (-5, -3, 0.13), "chest": (-13, -8), "arm": ((0.62, 2.87, -0.46), 68, -160), "flat": 1,
   "rFoot": dict(air=(0.62, -1.4, -0.45), out=12), "lFoot": dict(air=(-0.34, -1.82, 0.03), out=4)}),
 (0.37, "everything drops", "in", {
   "root": (3, 0, -0.38), "chest": (6, -2), "arm": ((0.12, 1.75, -1.1), 48, -4), "flat": 1, "soft": True,
   "rFoot": dict(air=(0.85, -1.62, -0.8), out=18), "lFoot": dict(air=(-0.58, -1.45, 0.5), knee=(-0.2, -.6, -1))}),
 (0.4, "HIT: on the left knee, arms straight, the blade in the chest", "linear", {
   "root": (8, 2, -0.88), "chest": (24, 2), "arm": ((-0.3, 0.72, -1.55), -16, 0), "flat": 1,
   "rFoot": RF, "lFoot": KNEEL}),
 (0.47, "through to the earth", "out", {
   "root": (14, 2, -1.0), "chest": (36, 2), "arm": ((-0.3, -0.35, -1.65), -24, 2), "flat": 1,
   "rFoot": RF, "lFoot": KNEEL, "look": (-14, 0)}),
 (0.61, "silence, the head bowed", "inOut", {
   "root": (12, 2, -0.97), "chest": (33, 2), "arm": ((-0.3, -0.32, -1.62), -24, 2), "flat": 1,
   "rFoot": RF, "lFoot": KNEEL, "look": (-32, 0)}),
 (0.65, "the weight comes back over the right foot", "in", {
   "root": (9, 1, -0.76), "chest": (26, 1), "arm": ((-0.18, -0.14, -1.52), -14, 1), "flat": 1,
   "rFoot": RF, "lFoot": dict(air=(-0.62, -1.5, 0.6), knee=(-0.2, -.2, -1)), "look": (-24, 0)}),
 (0.69, "he rises, the left foot comes in", "linear", {
   "root": (6, 0, -0.5), "chest": (16, 0), "arm": ((0.05, 0.15, -1.35), 0, 0), "flat": 1,
   "rFoot": RF, "lFoot": dict(air=(-0.48, -1.45, 0.35), out=4), "look": (-10, 0)}),
 (0.76, "the right foot steps back", "linear", {
   "root": (2, -2, -0.12), "chest": (6, -4), "arm": ((0.28, 0.35, -1.1), 18, 0), "flat": 1,
   "rFoot": dict(air=(0.62, -1.62, -0.5), out=10), "lFoot": dict(at=(-0.34, -0.05), out=4)}),
 (0.82, "the feet are together, the blade up", "out", {
   "root": (0, -3, -0.03), "chest": (2, -6), "arm": ((0.42, 0.36, -0.98), 32, 0), "flat": 1,
   "rFoot": R0, "lFoot": L0}),
], flat=0.5)
