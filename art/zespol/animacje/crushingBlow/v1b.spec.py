HEADER = """Crushing Blow v1b "wieko" (animacje.crushingBlow, R01): the shield is the hammer. Both hands heave the shield straight up over the
head, the sword fist against its rim and the blade lying out to the right; the body stretches on its toes (0.22, held to 0.31).
The left foot stamps in and the board falls on the target like a heavy lid: at the hit (0.4) it is on the helmet, face down. The
whole weight then presses it down to the belt (0.5) and holds it there, before both arms open and the feet close.
Solved by tools/anim/film/kin.py and shieldSweep/tarcza.py from v1b.spec.py."""
META = {"recover": 0.3, "hit": 0.4, "trail": (0.31, 0.5), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/shieldSweep")
from tarcza import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0)
RB = (0.6, -1.93, 0.35); LF = (-0.62, -1.95, -1.05)
KEYS = solve_keys([
    (0.07, "the shield comes before the chest, the fist to its rim, the knees load", "linear", {
        "root": (4, 0, -0.32), "chest": (10, 0), "arm": ((0.85, 0.6, -0.95), 30, -50), "flat": True,
        "shield": ((-0.7, 0.7, -1.15), 0, 30, (-.4, .5, .3)), "rAnk": (0.42, -1.82, 0.12), "lAnk": (-0.34, -1.95, 0.0)}),
    (0.14, "heaved past the face", "linear", {
        "root": (2, 0, -0.1), "chest": (0, 0), "arm": ((0.75, 1.7, -0.95), 15, -78), "flat": True,
        "shield": ((-0.55, 1.65, -1.2), 10, 10, (-.6, -.6, .1)), "rAnk": RB, "lAnk": (-0.34, -1.95, 0.0)}),
    (0.22, "the lid stands over the head, on the toes", "out", {
        "root": (-5, 0, 0.12), "chest": (-14, 0), "arm": ((0.65, 2.5, -0.55), 12, -86), "flat": True,
        "shield": ((-0.4, 2.55, -0.65), 20, 5, (-.35, -.9, .2)), "rAnk": (0.6, -1.78, 0.32), "lAnk": (-0.36, -1.8, 0.0)}),
    (0.31, "hang: the left knee up, the hips go", "inOut", {
        "root": (0, 0, 0.1), "chest": (-14, 0), "arm": ((0.65, 2.52, -0.6), 12, -88), "flat": True,
        "shield": ((-0.4, 2.55, -0.7), 15, 5, (-.35, -.9, .2)), "rAnk": (0.6, -1.8, 0.33), "lAnk": (-0.55, -1.35, -0.75)}),
    (0.36, "it falls", "in", {
        "root": (6, 0, -0.1), "chest": (8, 0), "arm": ((0.55, 2.05, -1.35), 6, -86), "flat": True,
        "shield": ((-0.4, 2.15, -1.45), -20, 5, (-.3, -.7, .6)), "rAnk": RB, "lAnk": (-0.6, -1.65, -1.0)}),
    (0.4, "HIT: the lid on the helmet, the left foot stamps", "linear", {
        "root": (8, 0, -0.35), "chest": (22, 0), "arm": ((0.5, 1.2, -1.6), 2, -84), "flat": True,
        "shield": ((-0.45, 1.25, -1.75), -50, 5, (-.25, -.3, .8)), "rAnk": RB, "lAnk": LF}),
    (0.5, "the weight presses it down", "out", {
        "root": (11, 0, -0.78), "chest": (38, 0), "arm": ((0.55, 0.2, -1.65), 0, -84), "flat": True,
        "shield": ((-0.45, 0.2, -1.8), -65, 5, (-.25, 0, .9)), "rAnk": RB, "lAnk": LF}),
    (0.6, "it stays under", "inOut", {
        "root": (10, 0, -0.72), "chest": (33, 0), "arm": ((0.6, 0.3, -1.6), 2, -82), "flat": True,
        "shield": ((-0.5, 0.32, -1.72), -60, 8, (-.25, 0, .9)), "rAnk": RB, "lAnk": LF}),
    (0.69, "up, the arms open, the front foot leaves", "linear", {
        "root": (3, 0, -0.3), "chest": (12, 0), "arm": ((0.9, 0.25, -1.2), 14, -42), "flat": True,
        "shield": ((-1.0, 0.5, -1.15), -20, 45, (-.2, .5, .7)), "rAnk": RB, "lAnk": (-0.5, -1.7, -0.5)}),
    (0.78, "back to the guard, the feet close", "linear", {
        "root": (0, 0, -0.05), "chest": (0, 0), "arm": ((0.98, 0.1, -0.85), 30, -4), "flat": True,
        "shield": ((-1.32, 0.42, -0.2), 0, 85, (0, 1, .15)), "rAnk": (0.42, -1.82, 0.12), "lAnk": (-0.34, -1.95, 0.0)}),
])
