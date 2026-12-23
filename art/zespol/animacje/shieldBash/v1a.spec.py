HEADER = """Shield Bash v1a "prosta" (animacje.shieldBash, R01): a straight punch with the flat of the shield. The body winds up to the
LEFT over a long back leg, the shield cocked behind the left shoulder with its face to the player's camera (0.115, held to
0.155). The hips fire first, the left foot stamps and at 0.22 the upright board stands flat in the target's face, the left
shoulder thrown forward. It presses on (0.275), throws the shield back and down to the shoulder (0.35), presses again (0.44) and comes home outside.
The sword fist sits at the right hip, the blade along the camera's view, so only the shield is seen to strike.
Solved by tools/anim/film/kin.py and shieldSweep/tarcza.py from v1a.spec.py."""
META = {"recover": 0.28, "hit": 0.22, "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/shieldSweep")
from tarcza import solve_keys  # noqa: E402

RB = (0.52, -1.74, 1.28); LF = (-0.5, -1.95, -1.14)
KEYS = solve_keys([
    (0.06, "the shield swings back past the hip, the sword comes in front", "linear", {
        "root": (-2, 12, -0.15), "chest": (0, 26), "arm": ((1.05, 0.1, -0.7), 5, -20), "flat": True,
        "shield": ((-1.5, 0.7, 0.1), 0, 95, (0, -.2, .95)), "rAnk": (0.45, -1.66, 0.6), "lAnk": (-0.36, -1.85, -0.05)}),
    (0.115, "cocked: chest turned left, the shield behind the shoulder, its face to the camera", "out", {
        "root": (-7, 24, -0.34), "chest": (-6, 56), "arm": ((0.8, 0.1, -1.05), -12, -12), "flat": True,
        "shield": ((-1.55, 0.95, 0.6), 0, 112, (0, -.6, .75)), "rAnk": RB, "lAnk": (-0.4, -1.65, -0.3)}),
    (0.155, "held, sinking on the right leg", "linear", {
        "root": (-8, 30, -0.5), "chest": (-8, 64), "arm": ((0.8, 0.05, -1.0), -16, -14), "flat": True,
        "shield": ((-1.55, 1.0, 0.8), 0, 118, (0, -.6, .75)), "rAnk": RB, "lAnk": (-0.45, -1.5, -0.55)}),
    (0.19, "the hips go first, the shield still at the shoulder", "in", {
        "root": (4, -4, -0.42), "chest": (6, 18), "arm": ((0.98, 0.0, -0.4), -26, -26), "flat": True,
        "shield": ((-1.35, 1.35, -0.8), 0, 50, (0, -.95, .3)), "rAnk": RB, "lAnk": (-0.5, -1.7, -0.98)}),
    (0.22, "HIT: the left foot stamps, the shield flat in the target's face", "linear", {
        "root": (14, -24, -0.52), "chest": (17, -54), "arm": ((0.98, -0.05, 0.5), -30, -30), "flat": True,
        "shield": ((-0.85, 1.5, -2.1), 0, 0, (0, -1, 0)), "rAnk": RB, "lAnk": LF}),
    (0.275, "driven through with the shoulder", "out", {
        "root": (18, -30, -0.66), "chest": (24, -64), "arm": ((1.0, -0.1, 0.55), -28, -32), "flat": True,
        "shield": ((-0.85, 1.2, -2.25), -6, 0, (0, -1, 0)), "rAnk": RB, "lAnk": LF}),
    (0.35, "the blow rings back through the arm", None, {
        "root": (7, -15, -0.42), "chest": (4, -32), "arm": ((1.02, -0.05, 0.42), -28, -32), "flat": True,
        "shield": ((-1.2, 1.05, -1.05), 10, 10, (0.12, -1, 0)), "rAnk": RB, "lAnk": LF}),
    (0.44, "pressed out again", None, {
        "root": (15, -26, -0.6), "chest": (19, -54), "arm": ((1.02, -0.05, 0.48), -28, -32), "flat": True,
        "shield": ((-0.92, 1.25, -2.08), 0, 3, (0, -1, 0)), "rAnk": RB, "lAnk": LF}),
    (0.54, "the shield comes home outside, the back foot follows", None, {
        "root": (5, -10, -0.3), "chest": (5, -18), "arm": ((1.12, 0.0, -0.25), -8, -30), "flat": True,
        "shield": ((-1.4, 1.0, -1.05), 0, 62, (0, -.6, .75)), "rAnk": (0.46, -1.7, 0.55), "lAnk": (-0.48, -1.95, -0.85)}),
    (0.62, "the feet close", None, {
        "root": (1, -2, -0.1), "chest": (1, -3), "arm": ((1.1, 0.0, -0.65), 20, -20), "flat": True,
        "shield": ((-1.45, 0.65, -0.3), 0, 88, (0, .4, .9)), "rAnk": (0.38, -1.87, 0.12), "lAnk": (-0.4, -1.83, -0.35)}),
])
