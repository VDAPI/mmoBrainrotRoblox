HEADER = """Vindicate v1b "szala" (animacje.vindicate, R01): the scales tip. He takes the blows behind the shield, wound up to the left, the
sword raised over the left shoulder (0.17). Then the shield opens like a gate and the blade falls backhanded over it to the height of
the neck: at the hit (0.3) the right foot stamps wide to the side and the point crosses the target. The cut runs on to the right and
stops like a pair of scales: the blade level out to the right like a beam, the shield low on the left (0.42), held to 0.52.
Solved by tools/anim/film/kin.py and vindicate/sad.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.3, "trail": (0.2, 0.42), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/vindicate")
from sad import solve  # noqa: E402

UP = (0, 1, 0)
R0 = (0.34, -1.95, -0.04); RF = (0.98, -1.93, -0.42)
LB = (-0.62, -1.93, 0.12)
KEYS = solve([
    (0.08, "the shield before the face, the sword crosses to the left", "out", {
        "root": (5, 10, -0.2), "chest": (12, 18), "arm": ((0.0, 1.35, -1.1), 58, 35), "flat": True,
        "shield": ((-0.86, 0.92, -1.24), 4, 12, UP), "rAnk": R0, "lAnk": (-0.6, -1.8, 0.1), "lOut": 25}),
    (0.17, "wound up behind the shield, the blade over the left shoulder", "out", {
        "root": (5, 22, -0.36), "chest": (12, 42), "arm": ((-0.45, 1.65, -0.95), 54, 100), "flat": True,
        "shield": ((-1.1, 0.5, -1.16), 4, 20, UP), "rAnk": (0.34, -1.78, -0.1), "lAnk": LB, "lOut": 32}),
    (0.225, "the hips go, the shield opens", "in", {
        "root": (5, 16, -0.38), "chest": (10, 38), "arm": ((-0.4, 1.65, -1.2), 45, 70), "flat": True,
        "shield": ((-1.45, 0.35, -0.7), 2, 50, UP), "rAnk": (0.6, -1.6, -0.35), "rOut": 20, "lAnk": LB, "lOut": 32}),
    (0.265, "the blade out over the shield", "linear", {
        "root": (6, 10, -0.42), "chest": (11, 28), "arm": ((-0.27, 1.6, -1.3), 22, 42), "flat": True, "face": 2.5,
        "shield": ((-1.55, 0.27, -0.5), 1, 66, UP), "rAnk": (0.88, -1.72, -0.45), "rOut": 25, "lAnk": LB, "lOut": 32}),
    (0.3, "HIT: the blade crosses the neck, the right foot stamps", "linear", {
        "root": (7, 4, -0.45), "chest": (12, 18), "arm": ((-0.12, 1.48, -1.5), 3, 26), "flat": True, "face": 2.5,
        "shield": ((-1.62, 0.2, -0.3), 0, 80, UP), "rAnk": RF, "rOut": 28, "lAnk": LB, "lOut": 32}),
    (0.322, "the blow bites: the blade hangs in the target for a beat", "linear", {
        "root": (7, 2, -0.46), "chest": (12, 13), "arm": ((-0.05, 1.47, -1.5), 2, 20), "flat": True, "face": 2.5,
        "shield": ((-1.62, 0.19, -0.27), 0, 81, UP), "rAnk": RF, "rOut": 28, "lAnk": LB, "lOut": 32}),
    (0.365, "it runs on to the right", "linear", {
        "root": (4, -8, -0.44), "chest": (3, -18), "arm": ((1.3, 1.5, -0.9), 1, -58), "flat": True, "face": 2.5,
        "shield": ((-1.65, 0.12, 0.0), 0, 95, UP), "rAnk": RF, "rOut": 28, "lAnk": LB, "lOut": 32}),
    (0.42, "the scales: the blade level on the right, the shield low left", "out", {
        "root": (0, -14, -0.38), "chest": (-6, -30), "arm": ((1.72, 1.32, 0.0), 0, -105), "flat": True,
        "shield": ((-1.62, 0.12, 0.1), 0, 100, UP), "rAnk": RF, "rOut": 28, "lAnk": LB, "lOut": 32}),
    (0.52, "they hang", "inOut", {
        "root": (1, -12, -0.42), "chest": (-3, -25), "arm": ((1.74, 1.24, -0.03), 0, -102), "flat": True,
        "shield": ((-1.62, 0.16, 0.05), 0, 97, UP), "rAnk": RF, "rOut": 28, "lAnk": LB, "lOut": 32}),
    (0.6, "the sword comes down outside, the feet close", "linear", {
        "root": (2, -5, -0.25), "chest": (2, -10), "arm": ((1.6, 0.72, -0.75), 12, -55), "flat": True,
        "shield": ((-1.5, 0.3, -0.1), 0, 92, UP), "rAnk": (0.65, -1.72, -0.25), "rOut": 18, "lAnk": LB, "lOut": 32}),
    (0.67, "back to the guard", "linear", {
        "root": (0, 0, -0.03), "chest": (0, 0), "arm": ((1.12, 0.12, -0.85), 28, -8), "flat": True,
        "shield": ((-1.34, 0.42, -0.15), 0, 88, UP), "rAnk": R0, "lAnk": (-0.42, -1.85, 0.05)}),
], fresh=(1, 4, 7, 10), straight=1.3)
