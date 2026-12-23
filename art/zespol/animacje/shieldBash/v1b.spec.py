HEADER = """Shield Bash v1b "hak" (animacje.shieldBash, R01): an uppercut with the rim of the shield. A deep crouch turned left, the
shield low behind the left hip with its face to the player's camera (0.115, held to 0.155), then the legs drive and the rim
swings up through the front: under the target's chin at 0.22, high in front of the left shoulder at 0.29 with the left knee up
and the body tall on the right leg. At 0.49 the left foot stamps down and the shield drops into the guard. The face stays
turned to the camera all the way; the sword fist sits at the right hip, the blade along the camera's view.
Solved by tools/anim/film/kin.py and shieldSweep/tarcza.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.22, "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/shieldSweep")
from tarcza import solve_keys  # noqa: E402

LB = (-0.6, -1.74, 0.42); RC = (0.42, -1.77, -0.45); RF = (0.42, -1.95, -0.35)
KEYS = solve_keys([
    (0.06, "the knees give", "linear", {
        "root": (6, 12, -0.4), "chest": (14, 24), "arm": ((1.28, 0.05, -0.65), 0, -26), "flat": True,
        "shield": ((-1.5, 0.2, 0.05), 0, 95, (0, .8, .6)), "rAnk": (0.4, -1.76, -0.32), "lAnk": (-0.48, -1.78, 0.2)}),
    (0.115, "crouched, the shield low behind the left hip, its face to the camera", "out", {
        "root": (14, 26, -0.76), "chest": (27, 52), "arm": ((1.52, -0.3, -0.8), -22, -30), "flat": True,
        "shield": ((-1.42, -0.4, 0.42), 8, 108, (0, .55, .85)), "rAnk": RC, "lAnk": LB}),
    (0.155, "held, a last bit lower", "linear", {
        "root": (16, 30, -0.86), "chest": (31, 58), "arm": ((1.5, -0.36, -0.78), -24, -30), "flat": True,
        "shield": ((-1.38, -0.55, 0.5), 8, 110, (0, .5, .85)), "rAnk": RC, "lAnk": LB}),
    (0.19, "the legs drive, the rim swings forward from below", "in", {
        "root": (10, 6, -0.62), "chest": (14, 14), "arm": ((1.05, -0.05, -0.4), -24, -28), "flat": True,
        "shield": ((-1.15, 0.45, -1.15), 10, 92, (0, .1, 1)), "rAnk": (0.42, -1.84, -0.42), "lAnk": (-0.56, -1.66, 0.35)}),
    (0.22, "HIT: the rim under the chin, the body shooting up", "linear", {
        "root": (2, -16, -0.14), "chest": (0, -38), "arm": ((1.0, 0.2, 0.3), -28, -30), "flat": True,
        "shield": ((-0.85, 1.6, -1.6), 12, 88, (0, -.75, .65)), "rAnk": RF, "lAnk": (-0.45, -1.45, -0.15)}),
    (0.29, "on up through the chin, the left knee follows", "out", {
        "root": (-7, -24, 0.06), "chest": (-15, -52), "arm": ((1.02, 0.25, 0.4), -26, -30), "flat": True,
        "shield": ((-0.85, 2.4, -1.3), 12, 90, (0, -.95, .3)), "rAnk": (0.42, -1.84, -0.3), "lAnk": (-0.42, -1.02, -0.55)}),
    (0.4, "he hangs on the toes", None, {
        "root": (-4, -20, -0.06), "chest": (-9, -44), "arm": ((1.02, 0.22, 0.36), -26, -30), "flat": True,
        "shield": ((-0.92, 2.12, -1.35), 12, 90, (0, -.88, .45)), "rAnk": (0.42, -1.92, -0.33), "lAnk": (-0.42, -1.25, -0.66)}),
    (0.49, "the left foot stamps down, the shield drops into the guard", "in", {
        "root": (5, -8, -0.38), "chest": (8, -16), "arm": ((1.1, 0.0, -0.1), -14, -30), "flat": True,
        "shield": ((-1.2, 1.25, -1.25), 5, 85, (0, -.5, .85)), "rAnk": RF, "lAnk": (-0.5, -1.95, -0.65)}),
    (0.62, "the feet close", None, {
        "root": (1, -2, -0.1), "chest": (1, -3), "arm": ((1.1, 0.0, -0.65), 20, -20), "flat": True,
        "shield": ((-1.45, 0.6, -0.3), 0, 88, (0, .6, .8)), "rAnk": (0.4, -1.95, -0.15), "lAnk": (-0.42, -1.88, -0.25)}),
])
