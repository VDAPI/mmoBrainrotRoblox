HEADER = """Shield Wall v1b "brama" (animacje.shieldWall, R01): the Warrior is the gate. The shield flies wide open to the left with the whole body
wound up behind it (0.31), then slams shut across the front, forearm level, while the left foot stamps into a low square stance (hit 0.46).
A blow drives the board in to the chin (0.65), the legs take it and he shoves the whole wall forward (0.78). The sword waits level
at the right hip, turned out so the player sees its whole flat. Solved by tools/anim/film/kin.py and mur.py from v1b.spec.py."""
META = {"recover": 0.3, "hit": 0.46, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/shieldWall")
from mur import solve  # noqa: E402

UP = (0, 1, 0); ACROSS = (-1, .05, .1); BACK = (.2, 0, 1)
R0 = dict(at=(0.36, 0.0)); L0 = dict(at=(-0.36, 0.0))
RF = dict(at=(0.95, 0.1), out=32); LF = dict(at=(-0.95, -0.25), out=28)


def gate(root, chest, mid, el=0, sword=((1.25, 0.0, -0.25), -6, -33)):
    return {"root": root, "chest": chest, "arm": sword, "flat": True, "show": 1, "shield": (mid, el, 6, ACROSS), "rFoot": RF, "lFoot": LF}


KEYS = solve([
    (0.14, "the gate opens: the body winds up to the left, the shield goes out", "inOut", {
        "root": (0, 14, -0.12), "chest": (0, 32), "arm": ((0.9, 0.2, -0.9), 12, -10), "flat": True, "show": 1,
        "shield": ((-1.85, 0.8, -0.3), 5, 100, BACK), "rFoot": dict(at=(0.5, 0.0)), "lFoot": dict(at=(-0.36, 0.0))}),
    (0.31, "wide open, high, the left foot off the ground", "out", {
        "root": (-5, 24, -0.05), "chest": (-10, 50), "arm": ((1.05, 0.4, -0.95), 8, -30), "flat": True, "show": 1,
        "shield": ((-1.95, 1.6, 0.1), 14, 125, (.3, -.2, 1)), "rFoot": dict(at=(0.8, 0.1), out=20), "lFoot": dict(air=(-0.75, -1.4, -0.1))}),
    (0.46, "HIT: slammed shut across the front, the left foot stamps", "in", gate((8, -8, -0.7), (12, -28), (-0.68, 0.75, -1.65))),
    (0.53, "the stance bites", "out", gate((12, -8, -0.8), (20, -30), (-0.68, 0.35, -1.75))),
    (0.65, "something hits the gate: the knees take it, the board comes in to the chin", "inOut", gate((-2, -8, -0.72), (-4, -20), (-0.68, 0.75, -1.15), -4)),
    (0.78, "the wall shoves forward", "out", gate((22, -8, -0.74), (34, -32), (-0.62, 0.6, -2.25), 8)),
    (0.9, "and holds", "inOut", gate((15, -8, -0.68), (25, -28), (-0.64, 0.62, -1.95), 5)),
    (1.0, "the gate opens", "inOut", {
        "root": (4, 0, -0.3), "chest": (6, 2), "arm": ((1.25, 0.05, -0.65), 10, -35), "flat": True, "show": 1,
        "shield": ((-1.35, 0.7, -0.9), 3, 50, (-.5, .7, .4)), "rFoot": dict(at=(0.95, 0.1), out=20), "lFoot": dict(air=(-0.6, -1.6, -0.1))}),
    (1.1, "back to the guard, the feet close", "inOut", {
        "root": (0, 0, -0.06), "chest": (0, 0), "arm": ((1.05, 0.05, -0.85), 24, -6), "flat": True, "show": 1,
        "shield": ((-1.36, 0.42, -0.1), 0, 90, UP), "rFoot": dict(at=(0.42, 0.0)), "lFoot": L0}),
])
