HEADER = """Shield Wall v1a "wał" (animacje.shieldWall, R01): the Warrior builds a rampart. Both hands heave the shield over the head (0.29), then its
edge is driven into the ground before him and he drops on the left knee behind it (hit 0.46), small, the board upright, the sword laid along
its rim like a beam. He sinks in (0.54); something hits the wall and it tips onto him (0.66), he heaves it back (0.77). The lower edge
never leaves its line on the ground. Solved by tools/anim/film/kin.py and mur.py from v1a.spec.py."""
META = {"recover": 0.3, "hit": 0.46, "lock": True}
import math
import sys
sys.path.insert(0, "art/zespol/animacje/shieldWall")
from mur import solve  # noqa: E402

UP = (0, 1, 0); OUT = (-1, .25, .1)
R0 = dict(at=(0.36, 0.0)); L0 = dict(at=(-0.36, 0.0))
RF = dict(at=(1.25, -0.6), out=34, knee=(0.75, 1, -1)); LK = dict(kneel=(-0.5, -0.62), ank=(0.05, 0.12))


def wall(root, chest, tip, look=(0, 0), fist=(0, 0, 0)):
    """The lower edge never leaves its line on the ground; the board tips over it by `tip` degrees, the sword lies along its rim."""
    c, d = math.cos(math.radians(tip)), math.sin(math.radians(tip))
    return {"root": root, "chest": chest, "arm": ((0.5 + fist[0], -2.2 + 1.86 * c + fist[1], -1.72 + 1.86 * d + fist[2]), 6, 78), "flat": True, "show": -1,
            "shield": ((-0.8, -2.2 + .95 * c, -1.5 + .95 * d), tip, 4, UP), "rFoot": RF, "lFoot": LK, "look": look}


KEYS = solve([
    (0.06, "the knees give", "linear", {
        "root": (4, -1, -0.15), "chest": (10, -3), "arm": ((0.95, 0.0, -0.75), 14, 8), "flat": True,
        "shield": ((-1.2, 0.35, -0.75), 0, 50, UP), "rFoot": R0, "lFoot": L0}),
    (0.12, "gather: the knees give, the shield comes across the body", "linear", {
        "root": (10, -2, -0.4), "chest": (24, -8), "arm": ((0.85, 0.0, -1.05), 10, 20), "flat": True,
        "shield": ((-0.75, 0.2, -1.45), 0, 15, (-.5, 1, 0)), "rFoot": R0, "lFoot": L0}),
    (0.29, "both hands heave it over the head", "out", {
        "root": (-6, 0, 0.0), "chest": (-10, 0), "arm": ((0.75, 2.15, -0.95), 8, 70), "flat": True,
        "shield": ((-0.95, 2.45, -1.0), 8, 5, OUT), "rFoot": R0, "lFoot": L0}),
    (0.37, "it hangs there, the weight goes over the front foot", "inOut", {
        "root": (2, 0, -0.1), "chest": (4, 0), "arm": ((0.72, 2.0, -1.3), 6, 78), "flat": True,
        "shield": ((-0.95, 2.4, -1.02), 4, 5, OUT), "rFoot": dict(air=(0.9, -1.55, -0.35)), "lFoot": L0}),
    (0.418, "falling behind the edge", "in", {
        "root": (6, -2, -0.6), "chest": (22, -6), "arm": ((0.65, 0.95, -1.62), 4, 82), "flat": True,
        "shield": ((-0.88, 0.75, -1.38), 6, 5, (-.5, 1, .1)), "rFoot": dict(air=(1.15, -1.7, -0.5)), "lFoot": dict(air=(-0.3, -1.66, 0.22))}),
    (0.46, "HIT: the edge driven into the ground, down on the knee behind it", "linear", wall((12, -4, -1.18), (44, -12), 8)),
    (0.54, "the whole weight goes in after it", "out", wall((14, -4, -1.23), (44, -12), 9, (-14, 0))),
    (0.66, "something hits the wall: it gives, he does not", "inOut", wall((6, -4, -1.1), (30, -26), 15, (-6, 0), (.12, .12, .12))),
    (0.77, "and he heaves it back", "out", wall((21, -4, -1.08), (54, -8), -1, (4, 0))),
    (0.88, "it stands", "inOut", wall((14, -4, -1.2), (47, -12), 8)),
    (0.93, "the weight leaves the wall", "inOut", {
        "root": (13, -2, -0.9), "chest": (34, -9), "arm": ((0.75, -0.1, -1.4), 5, 65), "flat": True,
        "shield": ((-0.85, -0.7, -1.42), 7, 12, UP), "rFoot": RF, "lFoot": dict(air=(0.0, -1.8, 0.35), knee=(-.3, -1, -1))}),
    (1.0, "up, the shield swings outside", "linear", {
        "root": (12, 0, -0.7), "chest": (24, -6), "arm": ((0.95, 0.2, -1.05), 10, 35), "flat": True,
        "shield": ((-0.95, 0.1, -1.35), 4, 25, UP), "rFoot": dict(at=(1.25, -0.6), out=34), "lFoot": dict(air=(-0.42, -1.66, 0.42))}),
    (1.1, "back to the guard, the feet close", "inOut", {
        "root": (0, 0, -0.06), "chest": (0, 0), "arm": ((1.05, 0.05, -0.85), 24, -6), "flat": True,
        "shield": ((-1.36, 0.42, -0.1), 0, 90, UP), "rFoot": dict(at=(0.4, -0.1)), "lFoot": L0}),
])
