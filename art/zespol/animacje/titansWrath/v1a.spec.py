HEADER = """Titan's Wrath v1a "trzy gromy" (animacje.titansWrath, R01): three blows that grow. First a stamp: the right foot comes down wide and
the greatsword falls from the right shoulder into the earth on the right (0.30). Then a leap off both feet, the sword from the
left shoulder, into the earth on the left, deeper (0.75). Then the highest leap, arched, the sword over the head, and the whole
weight straight ahead into a wide straddle (1.20): the blade slants to the left, its whole length in the player's sight; he stays there while the ground still shakes, then rises. Four waves: the
blow on the right comes back as a leap before the last one.
Solved by tools/anim/film/kin.py and gromy.py from v1a.spec.py."""
META = {"recover": 0.24, "hit": 0.3, "land": 0.3, "lock": True, "trail": (0.2, 1.24)}
import os
import sys
sys.path.insert(0, "art/zespol/animacje/titansWrath")
from gromy import solve  # noqa: E402


def air(x, y, z, out=14, knee=None):
    f = dict(air=(x, y, z), out=out)
    if knee:
        f["knee"] = knee
    return f


def at(x, z, out):
    return dict(at=(x, z), out=out)


FIRST = [
 (0.06, "the right foot leaves the ground, the hilt goes up", "linear", {
   "root": (0, -6, 0.07), "chest": (0, -14), "arm": ((0.6, 0.9, -0.95), 66, -40),
   "rFoot": air(0.5, -1.6, -0.15), "lFoot": air(-0.36, -1.82, 0.0, 12)}),
 (0.13, "the sword on the right shoulder, the knee high", "out", {
   "root": (-4, -10, -0.1), "chest": (-10, -26), "arm": ((0.75, 2.1, -0.55), 66, -130), "flat": 1,
   "rFoot": air(0.75, -1.2, -0.55, 24), "lFoot": at(-0.36, 0.0, 12)}),
 (0.21, "it hangs over the shoulder", "inOut", {
   "root": (-5, -10, -0.08), "chest": (-14, -28), "arm": ((0.75, 2.25, -0.45), 58, -150),
   "rFoot": air(0.95, -1.1, -0.6, 26), "lFoot": at(-0.36, 0.0, 12)}),
 (0.26, "the stamp and the sword fall together", "in", {
   "root": (6, -12, -0.2), "chest": (12, -28), "arm": ((1.05, 1.35, -0.95), 38, -90), "soft": True,
   "rFoot": air(1.2, -1.55, -0.35, 36), "lFoot": at(-0.36, 0.0, 12)}),
 (0.30, "WAVE 1: into the earth on the right", "linear", {
   "root": (12, -14, -0.46), "chest": (46, -41), "arm": ((1.15, -0.4, -0.85), -23, -96), "flat": -1,
   "rFoot": at(1.2, -0.25, 40), "lFoot": at(-0.36, 0.0, 12)}),
 (0.37, "the knees take it", "out", {
   "root": (13, -14, -0.56), "chest": (50, -41), "arm": ((1.15, -0.45, -0.85), -22, -94), "flat": -1,
   "rFoot": at(1.2, -0.25, 40), "lFoot": at(-0.36, 0.0, 12)}),
]


def second(t):
    return [
 (t - .29, "torn out, across the front", "in", {
   "root": (8, -2, -0.4), "chest": (18, -6), "arm": ((0.4, 0.6, -1.3), 28, -20), "soft": True,
   "rFoot": at(1.2, -0.25, 40), "lFoot": at(-0.36, 0.0, 12)}),
 (t - .21, "off the ground, the sword goes up on the left", "linear", {
   "root": (0, 8, 0.45), "chest": (-4, 24), "arm": ((-0.45, 2.3, -0.75), 70, 55), "flat": 1, "soft": True,
   "rFoot": air(0.85, -1.4, 0.0, 20), "lFoot": air(-0.55, -1.25, -0.1, 16)}),
 (t - .13, "the top: the sword behind the left shoulder", "out", {
   "root": (-5, 12, 0.75), "chest": (-12, 32), "arm": ((-0.62, 2.85, -0.5), 60, 98), "flat": 1,
   "rFoot": air(0.8, -1.0, 0.35, 20), "lFoot": air(-0.85, -0.5, -0.45, 26)}),
 (t - .05, "falling", "in", {
   "root": (6, 14, 0.3), "chest": (14, 34), "arm": ((-0.8, 1.9, -1.3), 38, 80), "flat": 1, "soft": True,
   "rFoot": air(0.85, -1.4, 0.3, 20), "lFoot": air(-1.1, -1.25, -0.4, 30)}),
 (t, "WAVE 2: a leap into the earth on the left, deeper", "linear", {
   "root": (14, 16, -0.52), "chest": (52, 36), "arm": ((-0.6, -0.45, -1.4), -23, 74), "flat": 1,
   "rFoot": at(0.85, 0.3, 22), "lFoot": at(-1.15, -0.35, 36)}),
 (t + .07, "deeper", "out", {
   "root": (15, 16, -0.6), "chest": (55, 36), "arm": ((-0.6, -0.52, -1.4), -21, 72), "flat": 1,
   "rFoot": at(0.85, 0.3, 22), "lFoot": at(-1.15, -0.35, 36)}),
    ]


def again(t):  # four waves: the right side once more, now a leap
    return [
 (t - .29, "torn out, across the front", "in", {
   "root": (8, 2, -0.45), "chest": (18, 6), "arm": ((-0.1, 0.6, -1.4), 28, 20), "soft": True,
   "rFoot": at(0.85, 0.3, 22), "lFoot": at(-1.15, -0.35, 36)}),
 (t - .21, "off the ground, the sword goes up on the right", "linear", {
   "root": (0, -8, 0.6), "chest": (-4, -20), "arm": ((0.75, 2.5, -0.6), 72, -60), "flat": 1, "soft": True,
   "rFoot": air(0.6, -1.1, 0.0, 20), "lFoot": air(-0.85, -1.1, 0.0, 16)}),
 (t - .13, "the top: the sword behind the right shoulder", "out", {
   "root": (-5, -12, 1.3), "chest": (-12, -30), "arm": ((0.9, 3.5, -0.3), 58, -140), "flat": 1,
   "rFoot": air(0.8, -0.1, -0.45, 26), "lFoot": air(-0.8, -0.45, 0.35, 20)}),
 (t - .05, "falling", "in", {
   "root": (6, -14, 0.5), "chest": (14, -32), "arm": ((1.2, 2.1, -0.95), 38, -94), "soft": True,
   "rFoot": air(1.1, -1.15, -0.4, 30), "lFoot": air(-0.85, -1.3, 0.3, 20)}),
 (t, "WAVE 3: into the earth on the right again, from a leap", "linear", {
   "root": (16, -16, -0.58), "chest": (46, -42), "arm": ((1.1, -0.45, -0.95), -22, -96), "flat": -1,
   "rFoot": at(1.2, -0.35, 36), "lFoot": at(-0.9, 0.3, 22)}),
 (t + .07, "deeper", "out", {
   "root": (17, -16, -0.64), "chest": (50, -42), "arm": ((1.1, -0.5, -0.95), -21, -94), "flat": -1,
   "rFoot": at(1.2, -0.35, 36), "lFoot": at(-0.9, 0.3, 22)}),
    ]


WR, WL = at(1.42, -0.1, 46), at(-1.42, -0.1, 46)


def last(t, side):  # side: 1 = he comes from the blow on the left, -1 = from the right
    feet = (at(0.85, 0.3, 22), at(-1.15, -0.35, 36)) if side > 0 else (at(1.2, -0.35, 36), at(-0.9, 0.3, 22))
    return [
 (t - .31, "gathers: the sword comes to the middle", "in", {
   "root": (10, 5 * side, -0.62), "chest": (26, 12 * side), "arm": ((0.05, 0.1, -1.55), 12, 22 * side), **({"flat": 1} if side > 0 else {}), "soft": True,
   "rFoot": feet[0], "lFoot": feet[1]}),
 (t - .23, "he shoots up", "linear", {
   "root": (0, 0, 0.75), "chest": (-4, 0), "arm": ((0.2, 2.4, -1.1), 68, 4), "flat": 1, "soft": True,
   "rFoot": air(0.7, -1.05, 0.15, 20), "lFoot": air(-0.7, -1.05, 0.15, 20)}),
 (t - .14, "the highest top: arched like a bow, the sword far behind the head", "out", {
   "root": (-14, 0, 2.5), "chest": (-26, -4), "arm": ((0.45, 4.95, 0.1), 48, -172), "flat": 1,
   "rFoot": air(0.95, 1.05, 1.05, 20), "lFoot": air(-0.95, 1.05, 1.05, 20)}),
 (t - .05, "everything falls", "in", {
   "root": (6, 0, 1.15), "chest": (18, 0), "arm": ((0.05, 3.1, -1.35), 42, 16), "flat": 1, "soft": True,
   "rFoot": air(1.25, -0.5, -0.1, 38), "lFoot": air(-1.25, -0.5, -0.1, 38)}),
 (t, "LAST WAVE: straight ahead, a wide straddle, the whole weight", "linear", {
   "root": (22, 0, -0.95), "chest": (56, 8), "arm": ((-0.05, -0.75, -1.55), -17, 42), "flat": 1,
   "rFoot": WR, "lFoot": WL}),
 (t + .06, "the ground throws him", "out", {
   "root": (25, 0, -1.03), "chest": (59, 8), "arm": ((-0.05, -0.85, -1.55), -15, 42), "flat": 1,
   "rFoot": WR, "lFoot": WL, "look": (-16, 0)}),
 (t + .22, "he holds the blade in the earth", "inOut", {
   "root": (20, 0, -0.93), "chest": (50, 8), "arm": ((-0.05, -0.75, -1.55), -17, 42), "flat": 1,
   "rFoot": WR, "lFoot": WL, "look": (4, 0)}),
 (t + .32, "he rises, the left foot comes in", "in", {
   "root": (8, 0, -0.5), "chest": (22, 2), "arm": ((0.1, 0.0, -1.5), 0, 22), "flat": 1,
   "rFoot": WR, "lFoot": air(-0.85, -1.6, -0.1, 24)}),
 (t + .41, "the right foot comes in", "linear", {
   "root": (2, -2, 0.07), "chest": (8, -4), "arm": ((0.3, 0.3, -1.2), 20, 0), "flat": 1,
   "rFoot": air(0.75, -1.55, -0.12, 20), "lFoot": air(-0.36, -1.78, 0.0, 6)}),
 (t + .49, "the sword up, the feet together", "out", {
   "root": (0, -3, 0), "chest": (2, -6), "arm": ((0.42, 0.34, -0.98), 34, 0), "flat": 1,
   "rFoot": "rest", "lFoot": "rest"}),
    ]


def rnd(keys):
    return [(round(k[0], 3), *k[1:]) for k in keys]


KEYS = solve(rnd(FIRST + second(.75) + last(1.2, 1)), flat=.4)
if not os.environ.get("FAST"):  # FAST=1: the 3-wave keys only, while the poses are being tuned
    VARIANTS = [{"hits": 4, "trail": (0.2, 1.69), "keys": solve(rnd(FIRST + second(.75) + again(1.2) + last(1.65, -1)), flat=.4)}]
