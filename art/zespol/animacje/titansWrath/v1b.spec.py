HEADER = """Titan's Wrath v1b "mlyn" (animacje.titansWrath, R01): a mill that never stops. The feet stay planted wide while the greatsword
wheels beside the body: down on the left (0.30), on round behind the back and over the head, down on the right (0.75). The blade
then drags him off the ground: one whole turn in the air to the left, and the slam at its end takes all the speed (1.20). He lands
in a long low lunge, one line from the back foot to the point, slides nowhere, and rises. Four waves: a second, higher turn.
Solved by tools/anim/film/kin.py and gromy.py from v1b.spec.py."""
META = {"recover": 0.24, "hit": 0.3, "land": 0.3, "lock": True, "trail": (0.12, 1.24)}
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


R, L = at(1.0, 0.1, 32), at(-1.0, -0.1, 32)
LF, RB = at(-0.8, -0.75, 45), air(1.0, -1.58, 1.3, knee=(-0.35, -0.7, -0.7))

MILL = [
 (0.07, "a step wide, the blade drops to the left", "linear", {
   "root": (4, 8, 0.08), "chest": (8, 24), "arm": ((-0.15, 0.35, -1.15), 8, 50), "flat": 1,
   "rFoot": air(0.7, -1.6, 0.0, 20), "lFoot": air(-0.7, -1.6, -0.1, 20)}),
 (0.14, "low past the left hip", "linear", {
   "root": (2, 14, -0.3), "chest": (2, 44), "arm": ((-0.65, 0.8, -0.85), 14, 110), "flat": 1,
   "rFoot": R, "lFoot": L}),
 (0.20, "up behind the shoulder", "linear", {
   "root": (-3, 14, -0.18), "chest": (-8, 34), "arm": ((-0.4, 2.0, -0.7), 60, 140), "flat": 1,
   "rFoot": R, "lFoot": L}),
 (0.255, "over the top", "linear", {
   "root": (4, 14, -0.25), "chest": (10, 34), "arm": ((-0.45, 1.7, -1.05), 46, 86), "flat": 1, "soft": True,
   "rFoot": R, "lFoot": L}),
 (0.30, "WAVE 1: the mill bites on the left", "linear", {
   "root": (10, 16, -0.5), "chest": (46, 38), "arm": ((-0.5, -0.35, -1.15), -23, 78), "flat": 1,
   "rFoot": R, "lFoot": L}),
 (0.36, "it ploughs on", "out", {
   "root": (10, 18, -0.58), "chest": (46, 44), "arm": ((-0.5, -0.38, -1.12), -21, 82), "flat": 1,
   "rFoot": R, "lFoot": L}),
 (0.40, "out of the earth", "in", {
   "root": (6, 18, -0.5), "chest": (28, 46), "arm": ((-0.5, 0.05, -1.15), -8, 92), "flat": 1,
   "rFoot": R, "lFoot": L}),
 (0.45, "back past the hip", "linear", {
   "root": (2, 15, -0.38), "chest": (4, 46), "arm": ((-0.6, 0.85, -0.85), 18, 114), "flat": 1,
   "rFoot": R, "lFoot": L}),
 (0.52, "round behind the back", "linear", {
   "root": (-4, 6, -0.18), "chest": (-10, 18), "arm": ((-0.1, 2.1, -0.65), 58, 160),
   "rFoot": R, "lFoot": L}),
 (0.60, "over the head to the right side", "linear", {
   "root": (-4, -6, -0.1), "chest": (-10, -18), "arm": ((0.55, 2.25, -0.65), 66, -140), "flat": 1,
   "rFoot": R, "lFoot": L}),
 (0.69, "down", "in", {
   "root": (4, -14, -0.25), "chest": (12, -36), "arm": ((1.0, 1.4, -0.95), 42, -92), "soft": True,
   "rFoot": R, "lFoot": L}),
 (0.75, "WAVE 2: the mill bites on the right", "linear", {
   "root": (12, -16, -0.62), "chest": (44, -44), "arm": ((1.1, -0.4, -0.85), -22, -96), "flat": -1,
   "rFoot": R, "lFoot": L}),
 (0.80, "he winds himself up on it", "out", {
   "root": (12, -20, -0.7), "chest": (44, -50), "arm": ((1.15, -0.45, -0.75), -21, -102), "flat": -1,
   "rFoot": R, "lFoot": L}),
]


def turn(t, base, high, first):
    """One whole turn to the left in the air, ending at base + 360. first: from the wide stance, else from the lunge."""
    a = {"rFoot": R, "lFoot": L} if first else {"rFoot": RB, "lFoot": LF}
    start = {"root": (10, -4, -0.6), "chest": (28, -14), "arm": ((0.75, 0.0, -1.2), -4, -56)} if first else {
        "root": (10, 44, -0.6), "chest": (28, 48), "arm": ((-0.6, 0.0, -1.2), -4, 62), "flat": 1}
    return [
 (t - .35, "the blade runs away with him", "in", {**start, "soft": True, "turn": base, **a}),
 (t - .27, "it drags him off the ground", "linear", {
   "root": (6, 0, .3 * high), "chest": (12, 4), "arm": ((0.2, 0.75 + .3 * high, -1.4), 6, 14), "flat": 1, "soft": True,
   "turn": base + (75 if first else 105), "rFoot": air(0.75, -1.5 + .3 * high, 0.35, 10), "lFoot": air(-0.6, -1.75 + .3 * high, -0.1, 20)}),
 (t - .19, "round, his back to the target", "linear", {
   "root": (0, 0, .8 * high), "chest": (0, 6), "arm": ((0.1, 1.5 + .8 * high, -1.3), 34, 18), "flat": 1, "soft": True,
   "turn": base + 185, "rFoot": air(0.6, -1.2 + .8 * high, 0.75, 6), "lFoot": air(-0.45, -1.15 + .8 * high, -0.4, 14)}),
 (t - .11, "the top: the sword goes over the head", "linear", {
   "root": (-8, 0, high), "chest": (-16, 0), "arm": ((0.35, 2.45 + high, -0.45), 68, 170), "flat": 1,
   "turn": base + 290, "rFoot": air(0.55, -1.25 + high, 0.8, 6), "lFoot": air(-0.5, -0.95 + high, -0.55, 14)}),
 (t - .045, "the turn becomes the blow", "in", {
   "root": (6, 24, .5 * high), "chest": (16, 28), "arm": ((-0.3, 1.75 + .5 * high, -1.15), 44, 34), "flat": 1, "soft": True,
   "turn": base + 360, "rFoot": air(0.85, -1.4 + .5 * high, 0.9, -10), "lFoot": air(-0.7, -1.25 + .5 * high, -0.75, 34)}),
 (t, "THE SLAM: a long low lunge behind the blade", "linear", {
   "root": (20, 42, -0.78), "chest": (54, 46), "arm": ((-0.95, -0.6, -1.2), -19, 50), "flat": 1,
   "turn": base + 360, "rFoot": RB, "lFoot": LF}),
 (t + .06, "all the speed goes into the ground", "out", {
   "root": (22, 44, -0.9), "chest": (58, 48), "arm": ((-0.95, -0.7, -1.2), -17, 52), "flat": 1,
   "turn": base + 360, "rFoot": RB, "lFoot": LF}),
    ]


def end(t, base):
    return [
 (t + .22, "he holds, looks up over the hilt", "inOut", {
   "root": (18, 42, -0.8), "chest": (48, 46), "arm": ((-0.95, -0.6, -1.2), -19, 50), "flat": 1,
   "turn": base, "rFoot": RB, "lFoot": LF}),
 (t + .32, "the back foot comes in", "in", {
   "root": (8, 26, -0.42), "chest": (22, 30), "arm": ((-0.45, 0.1, -1.35), 2, 34), "flat": 1,
   "turn": base, "rFoot": air(0.7, -1.35, 0.55, 0), "lFoot": LF}),
 (t + .41, "the left foot steps back", "linear", {
   "root": (3, 8, 0.08), "chest": (8, 10), "arm": ((0.15, 0.3, -1.2), 20, 12), "flat": 1,
   "turn": base, "rFoot": air(0.4, -1.62, 0.12, 4), "lFoot": air(-0.55, -1.45, -0.35, 14)}),
 (t + .49, "the sword up, the feet together", "out", {
   "root": (0, -3, 0), "chest": (2, -6), "arm": ((0.42, 0.34, -0.98), 34, 0), "flat": 1,
   "turn": base, "rFoot": "rest", "lFoot": "rest"}),
    ]


def rnd(keys):
    return [(round(k[0], 3), *k[1:]) for k in keys]


KEYS = solve(rnd(MILL + turn(1.2, 0, 1.5, True) + end(1.2, 360)), flat=.4)
if not os.environ.get("FAST"):  # FAST=1: the 3-wave keys only, while the poses are being tuned
    VARIANTS = [{"hits": 4, "trail": (0.12, 1.69),
                 "keys": solve(rnd(MILL + turn(1.2, 0, 0.9, True) + turn(1.65, 360, 1.9, False) + end(1.65, 720)), flat=.4)}]
