HEADER = """Shield Sweep v1b "zagarniecie" (animacje.shieldSweep, R01): the shield scoops the enemies up. A deep crouch over the right
knee with the board low outside it (0.13, held to 0.17), then the legs straighten and the board, tilted, climbs through the front
in one slanting line: flat at the target's chest at 0.24, high over the left shoulder at 0.33 with the body tall on the left
leg and the right heel off the ground. The sword stays low behind the right hip.
Solved by tools/anim/film/kin.py and tarcza.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.24, "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/shieldSweep")
from tarcza import solve_keys  # noqa: E402

RB = (0.75, -1.93, 0.2); LF = (-0.6, -1.95, -0.36)
KEYS = solve_keys([
    (0.065, "the knees give, the shield drops across the front", "linear", {
        "root": (10, -12, -0.35), "chest": (18, -24), "arm": ((1.35, 0.0, 0.1), -15, -100), "flat": True,
        "shield": ((-0.6, 0.25, -1.2), -5, 20, (-.2, 1, 0)), "rAnk": (0.6, -1.88, 0.1), "lAnk": (-0.45, -1.92, -0.2)}),
    (0.13, "crouched over the right knee, the board low outside it", "out", {
        "root": (22, -34, -0.95), "chest": (42, -58), "arm": ((1.08, -0.15, 0.6), -24, -145), "flat": True,
        "shield": ((1.1, -0.45, -1.15), -8, -58, (-.7, .75, 0)), "rAnk": RB, "lAnk": LF}),
    (0.17, "held, a last bit lower", "linear", {
        "root": (24, -37, -1.05), "chest": (46, -62), "arm": ((1.05, -0.18, 0.6), -24, -148), "flat": True,
        "shield": ((1.2, -0.6, -1.0), -8, -64, (-.7, .75, 0)), "rAnk": RB, "lAnk": LF}),
    (0.205, "the legs drive, the board starts up", "in", {
        "root": (18, -18, -0.75), "chest": (24, -36), "arm": ((1.12, -0.1, 0.6), -25, -146), "flat": True,
        "shield": ((0.05, 0.2, -1.75), 5, -28, (-.6, .8, 0)), "rAnk": RB, "lAnk": LF}),
    (0.24, "HIT: the tilted board flat at the target, climbing", "linear", {
        "root": (8, 2, -0.38), "chest": (10, -6), "arm": ((1.2, 0.0, 0.45), -28, -150), "flat": True,
        "shield": ((-0.95, 1.45, -1.5), 12, 0, (-.6, .8, 0)), "rAnk": RB, "lAnk": LF}),
    (0.28, "on up to the left", "linear", {
        "root": (1, 14, -0.12), "chest": (-3, 18), "arm": ((1.28, 0.05, 0.25), -34, -130), "flat": True,
        "shield": ((-1.45, 2.15, -0.8), 20, 35, (-.45, .7, .5)), "rAnk": (0.73, -1.85, 0.2), "lAnk": LF}),
    (0.33, "tall: the board high over the left shoulder", "out", {
        "root": (-3, 22, -0.05), "chest": (-14, 38), "arm": ((1.3, 0.15, 0.2), -38, -115), "flat": True,
        "shield": ((-1.6, 2.4, -0.05), 22, 88, (.15, .75, .6)), "rAnk": (0.7, -1.72, 0.2), "lAnk": LF}),
    (0.43, "it hangs there, the heel comes down", None, {
        "root": (-3, 20, -0.1), "chest": (-9, 32), "arm": ((1.34, 0.12, 0.1), -30, -110), "flat": True,
        "shield": ((-1.65, 2.22, -0.05), 20, 88, (.15, .78, .55)), "rAnk": (0.7, -1.88, 0.2), "lAnk": LF}),
    (0.54, "the board sinks, the sword comes round outside", None, {
        "root": (2, 10, -0.2), "chest": (2, 16), "arm": ((1.38, 0.05, -0.2), -8, -78), "flat": True,
        "shield": ((-1.75, 1.0, -0.4), 5, 85, (-.2, 1, 0)), "rAnk": (0.6, -1.9, 0.18), "lAnk": (-0.52, -1.95, -0.4)}),
    (0.62, "the feet close", None, {
        "root": (1, 3, -0.1), "chest": (1, 6), "arm": ((1.1, 0.0, -0.65), 20, -25), "flat": True,
        "shield": ((-1.45, 0.55, -0.2), 0, 90, (0, 1, 0)), "rAnk": (0.42, -1.87, 0.08), "lAnk": (-0.42, -1.93, -0.2)}),
])
