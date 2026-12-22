HEADER = """Shield Sweep v1a "drzwi" (animacje.shieldSweep, R01): the shield slams open like a heavy door. The whole body winds up to
the right over the right leg with the shield standing upright beyond the right hip (0.12, held to 0.16), the sword goes low behind
the right hip and stays there. The hips turn first, the left foot stamps in and the upright board crosses the front flat to the
target at 0.24, far to the left at 0.33 and stops dead there, chest open. Then the feet close and the arms come down.
Solved by tools/anim/film/kin.py and tarcza.py from v1a.spec.py."""
META = {"recover": 0.28, "hit": 0.24, "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/shieldSweep")
from tarcza import solve_keys  # noqa: E402

RB = (0.55, -1.93, 0.5); LF = (-0.66, -1.95, -0.88)
UP = (0, 1, 0)
KEYS = solve_keys([
    (0.065, "the shield lifts across the front, the sword drops outside the hip", "linear", {
        "root": (0, -14, -0.17), "chest": (3, -28), "arm": ((1.35, -0.05, 0.1), -20, -95), "flat": True,
        "shield": ((-0.62, 0.7, -1.12), 0, 25, UP), "rAnk": (0.47, -1.9, 0.25), "lAnk": (-0.36, -1.85, -0.05)}),
    (0.13, "wound up: the board upright beyond the right hip, the weight on the right leg", "out", {
        "root": (-3, -38, -0.4), "chest": (2, -72), "arm": ((0.95, 0.0, 0.8), -36, -168), "flat": True,
        "shield": ((1.1, 0.95, -0.98), 0, -62, UP), "rAnk": RB, "lAnk": (-0.28, -1.7, -0.25)}),
    (0.17, "held, a last bit deeper", "linear", {
        "root": (-3, -43, -0.47), "chest": (3, -76), "arm": ((0.92, 0.0, 0.8), -36, -170), "flat": True,
        "shield": ((1.2, 0.92, -0.85), 0, -70, UP), "rAnk": RB, "lAnk": (-0.34, -1.66, -0.45)}),
    (0.205, "the hips go first, the board still on the right", "in", {
        "root": (4, -16, -0.5), "chest": (8, -44), "arm": ((1.05, -0.1, 0.6), -28, -155), "flat": True,
        "shield": ((0.2, 1.05, -1.5), 0, -32, UP), "rAnk": RB, "lAnk": (-0.6, -1.8, -0.9)}),
    (0.24, "HIT: the board flat at the target, left foot down", "linear", {
        "root": (10, 6, -0.5), "chest": (13, -6), "arm": ((1.2, -0.05, 0.45), -30, -142), "flat": True,
        "shield": ((-0.95, 1.2, -1.6), 0, 0, UP), "rAnk": RB, "lAnk": LF}),
    (0.28, "the board swings on to the left", "linear", {
        "root": (9, 17, -0.52), "chest": (10, 26), "arm": ((1.27, 0.0, 0.25), -32, -132), "flat": True,
        "shield": ((-1.9, 1.25, -0.95), 0, 55, UP), "rAnk": RB, "lAnk": LF}),
    (0.33, "slammed open: far to the left, the chest open", "out", {
        "root": (6, 24, -0.52), "chest": (3, 50), "arm": ((1.3, 0.05, 0.1), -34, -125), "flat": True,
        "shield": ((-2.1, 1.25, 0.15), 0, 108, UP), "rAnk": RB, "lAnk": LF}),
    (0.43, "the weight settles, the board stays out", None, {
        "root": (5, 22, -0.58), "chest": (2, 45), "arm": ((1.36, 0.08, 0.05), -26, -112), "flat": True,
        "shield": ((-2.1, 1.1, 0.08), 0, 104, UP), "rAnk": RB, "lAnk": LF}),
    (0.54, "up again, the sword comes round outside", None, {
        "root": (2, 11, -0.32), "chest": (3, 19), "arm": ((1.38, 0.05, -0.2), -8, -78), "flat": True,
        "shield": ((-1.75, 0.8, -0.3), 0, 90, UP), "rAnk": (0.48, -1.86, 0.38), "lAnk": (-0.58, -1.95, -0.72)}),
    (0.62, "the feet close", None, {
        "root": (1, 3, -0.1), "chest": (1, 6), "arm": ((1.1, 0.0, -0.65), 20, -25), "flat": True,
        "shield": ((-1.45, 0.55, -0.2), 0, 90, UP), "rAnk": (0.38, -1.93, 0.15), "lAnk": (-0.4, -1.83, -0.28)}),
])
