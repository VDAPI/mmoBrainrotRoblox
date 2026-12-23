HEADER = """Battle Cry v1a "spire" (animacje.battleCry, R01): a deep coil, then the whole Warrior shoots up into one vertical line: the
weapon straight at the sky at the hit (0.30), the left fist driven down at the hip, both feet stamped wide, the head thrown back.
Two hard shakes of the weapon follow (the troops answer), then it sinks back to the grip.
The main keys carry a shield low at the left hip; the variants (two-handed weapons) are the same motion with a bare fist.
Solved by tools/anim/film/kin.py and lastBastion/bastion.py from v1a.spec.py."""
META = {"recover": 0.3, "hit": 0.3, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/lastBastion")
from bastion import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
RF = (0.9, -1.95, 0.05); LF = (-0.9, -1.95, -0.05)
ON = {"rAnk": RF, "lAnk": LF}


def keys(shield):
    def left(bare, board, elbow, yaw=70):
        out = {"left": board if shield else bare, "lElb": elbow}
        return {**out, "face": (0, yaw), "fw": .5} if shield else out
    return solve_keys([
        (0.08, "the knees give, the arms close in", "linear", {
            "root": (8, 0, -0.26), "chest": (16, -4), "arm": ((1.25, -0.02, -0.6), 28, -10), "flat": .3,
            **left((-0.75, 0.2, -0.65), (-0.95, 0.15, -0.6), (-1.35, 0.55, -0.1)), "rAnk": R0, "lAnk": L0, "look": (-8, 0)}),
        (0.17, "coiled: the weapon low, the shout held in", "out", {
            "root": (16, -4, -0.62), "chest": (34, -10), "arm": ((1.3, -0.45, -0.6), 14, -14), "flat": .3,
            **left((-0.62, 0.35, -1.08), (-0.8, 0.35, -0.95), (-1.35, 0.5, -0.45), 50), "rAnk": R0, "lAnk": L0, "look": (-22, 0)}),
        (0.235, "shooting up, both feet off the ground", "linear", {
            "root": (4, -2, -0.1), "chest": (10, -3), "arm": ((1.35, 1.0, -1.0), 54, -10), "flat": .25,
            **left((-0.95, 0.5, -0.75), (-1.1, 0.45, -0.65), (-1.45, 0.75, -0.1)), "rAnk": (0.65, -1.72, 0.03), "lAnk": (-0.65, -1.76, -0.03), "look": (6, 0)}),
        (0.3, "HIT: the weapon at the sky, the feet stamp wide", "linear", {
            "root": (-3, 0, -0.14), "chest": (-7, 3), "arm": ((1.62, 2.24, -0.52), 86, 20), "flat": .4,
            **left((-1.05, 0.05, 0.02), (-1.2, 0.02, 0.0), (-1.5, 0.65, 0.35)), **ON, "look": (24, 0)}),
        (0.37, "stretched to the limit", "out", {
            "root": (-4, 0, -0.1), "chest": (-11, 4), "arm": ((1.65, 2.36, -0.36), 87, 20), "flat": .4,
            **left((-1.1, -0.05, 0.1), (-1.25, -0.05, 0.05), (-1.5, 0.6, 0.4)), **ON, "look": (32, 0)}),
        (0.45, "the first shake: the arm pulled down", "inOut", {
            "root": (2, 0, -0.55), "chest": (0, -2), "arm": ((1.62, 1.2, -0.65), 84, -20), "flat": .4,
            **left((-1.12, -0.15, 0.0), (-1.27, -0.18, 0.0), (-1.5, 0.45, 0.35)), **ON, "look": (18, 0)}),
        (0.52, "thrust up again", "out", {
            "root": (-4, 0, -0.12), "chest": (-10, 3), "arm": ((1.65, 2.34, -0.38), 87, 20), "flat": .4,
            **left((-1.1, -0.03, 0.08), (-1.25, -0.03, 0.05), (-1.5, 0.6, 0.4)), **ON, "look": (30, 0)}),
        (0.61, "the second shake, deeper", "inOut", {
            "root": (3, 0, -0.72), "chest": (3, -3), "arm": ((1.62, 0.85, -0.65), 83, -25), "flat": .4,
            **left((-1.12, -0.32, -0.02), (-1.27, -0.34, -0.02), (-1.5, 0.3, 0.3)), **ON, "look": (16, 0)}),
        (0.69, "the last thrust", "out", {
            "root": (-4, 0, -0.12), "chest": (-10, 3), "arm": ((1.65, 2.36, -0.36), 87, 20), "flat": .4,
            **left((-1.1, -0.03, 0.08), (-1.25, -0.03, 0.05), (-1.5, 0.6, 0.4)), **ON, "look": (28, 0)}),
        (0.85, "the weapon comes down, the feet close", "inOut", {
            "root": (1, 0, -0.1), "chest": (2, 0), "arm": ((1.45, 0.55, -0.7), 58, -14), "flat": .3,
            **left((-1.0, -0.05, -0.15), (-1.1, -0.05, -0.15), (-1.2, 0.65, 0.1)), "rAnk": (0.6, -1.84, 0.02), "lAnk": (-0.62, -1.95, -0.03), "look": (6, 0)}),
    ], tie=1, side=-1)


KEYS = keys(True)
FREE = keys(False)
VARIANTS = [{"weapon": w, "keys": FREE, "recover": 0.3} for w in ("slash2h", "thrust")]
