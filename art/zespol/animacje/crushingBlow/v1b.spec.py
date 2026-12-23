HEADER = """Crushing Blow v1b "wieko" (animacje.crushingBlow, R01): the shield is the hammer. Both hands heave the shield straight up over the
head, the sword fist against its rim and the blade out to the right; the body stretches on its toes (0.22, held to 0.31).
The left foot stamps in, the blade turns forward out of the way and the board falls on the target like a heavy lid: at the hit (0.4) it is on the helmet, face down. The
whole weight then presses it down below the belt (0.5) and holds it there, before both arms open and the feet close.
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
        "root": (0, 0, 0.1), "chest": (-14, 0), "arm": ((0.65, 2.52, -0.6), 14, -66), "flat": True,
        "shield": ((-0.4, 2.55, -0.7), 15, 5, (-.35, -.9, .2)), "rAnk": (0.6, -1.8, 0.33), "lAnk": (-0.55, -1.35, -0.75)}),
    (0.36, "it falls", "in", {
        "root": (6, 0, -0.1), "chest": (8, 0), "arm": ((0.55, 2.05, -1.35), 8, -48), "flat": True,
        "shield": ((-0.6, 1.8, -1.35), -30, 5, (-.3, -.7, .6)), "rAnk": RB, "lAnk": (-0.6, -1.65, -1.0)}),
    (0.4, "HIT: the lid on the helmet, the left foot stamps", "linear", {
        "root": (8, 0, -0.35), "chest": (22, 0), "arm": ((0.5, 1.2, -1.6), 4, -40), "flat": True,
        "shield": ((-0.65, 1.0, -1.5), -55, 5, (-.25, -.3, .8)), "rAnk": RB, "lAnk": LF}),
    (0.5, "the weight presses it down", "out", {
        "root": (13, 0, -0.9), "chest": (38, 0), "arm": ((0.5, -0.1, -1.6), 2, -38), "flat": True,
        "shield": ((-0.6, -0.15, -1.7), -68, 5, (-.25, 0, .9)), "rAnk": RB, "lAnk": LF}),
    (0.6, "it stays under", "inOut", {
        "root": (12, 0, -0.84), "chest": (35, 0), "arm": ((0.55, 0.05, -1.55), 4, -38), "flat": True,
        "shield": ((-0.6, -0.08, -1.7), -67, 5, (-.25, 0, .9)), "rAnk": RB, "lAnk": LF}),
    (0.69, "up, the arms open, the front foot leaves", "linear", {
        "root": (3, 0, -0.3), "chest": (12, 0), "arm": ((0.9, 0.25, -1.2), 14, -30), "flat": True,
        "shield": ((-1.0, 0.5, -1.15), -20, 45, (-.2, .5, .7)), "rAnk": RB, "lAnk": (-0.5, -1.7, -0.5)}),
    (0.78, "back to the guard, the feet close", "linear", {
        "root": (0, 0, -0.05), "chest": (0, 0), "arm": ((0.98, 0.1, -0.85), 30, -4), "flat": True,
        "shield": ((-1.32, 0.42, -0.2), 0, 85, (0, 1, .15)), "rAnk": (0.42, -1.82, 0.12), "lAnk": (-0.34, -1.95, 0.0)}),
])
# the press is held: the left arm of 0.5 stays at 0.6, or the board tips over between the two keys
for joint in ("lShoulder", "lElbow", "lWrist"):
    KEYS[7][3]["pose"][joint] = list(KEYS[6][3]["pose"][joint])
