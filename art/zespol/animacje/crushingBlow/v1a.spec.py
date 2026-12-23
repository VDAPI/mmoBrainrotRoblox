HEADER = """Crushing Blow v1a "głowica" (animacje.crushingBlow, R01): the pommel is the hammer. The shield shoves the target's guard (0.14)
and drags it down while the sword hand climbs over the right shoulder, the blade lying back. The right foot stamps in and the
fist comes down with the hilt first: at the hit (0.4) the pommel is in the target's chest, the elbow high, the blade over the
right shoulder. The weight leans in after it, then the blade comes up and over to the guard.
Solved by tools/anim/film/kin.py and shieldSweep/tarcza.py from v1a.spec.py."""
META = {"recover": 0.3, "hit": 0.4, "trail": (0.3, 0.46), "run": True}
import sys
sys.path.insert(0, "art/zespol/animacje/shieldSweep")
from tarcza import solve_keys  # noqa: E402

R0 = (0.34, -1.95, 0.0); L0 = (-0.34, -1.95, 0.0)
LB = (-0.55, -1.93, 0.3); RF = (0.62, -1.95, -1.0)
UP = (0, 1, 0)
KEYS = solve_keys([
    (0.07, "the shield comes up, the sword hand starts to climb", "linear", {
        "root": (0, -4, -0.12), "chest": (3, -8), "arm": ((1.0, 0.75, -0.75), 72, -10), "flat": True,
        "shield": ((-0.8, 0.75, -1.1), 0, 45, UP), "rAnk": R0, "lAnk": (-0.45, -1.8, 0.12)}),
    (0.14, "the shield shoves the guard, the blade goes back over the shoulder", "out", {
        "root": (5, -12, -0.22), "chest": (6, -24), "arm": ((1.15, 1.65, -0.35), 78, -150), "flat": True,
        "shield": ((-0.4, 1.1, -1.65), 0, 5, UP), "rAnk": R0, "lAnk": LB}),
    (0.23, "the shield drags the guard down, the fist is high, the right knee up", "inOut", {
        "root": (-3, -20, -0.05), "chest": (-6, -36), "arm": ((1.1, 2.45, -0.05), 32, -165), "flat": True,
        "shield": ((-0.7, 0.35, -1.45), -15, 30, UP), "rAnk": (0.5, -1.4, -0.5), "lAnk": LB}),
    (0.31, "hang: the hips already go forward", "inOut", {
        "root": (3, -10, -0.02), "chest": (-4, -26), "arm": ((1.0, 2.55, -0.35), 30, -160), "flat": True,
        "shield": ((-1.2, 0.2, -0.95), 0, 60, UP), "rAnk": (0.6, -1.45, -0.85), "lAnk": LB}),
    (0.36, "the hilt falls", "in", {
        "root": (8, 0, -0.15), "chest": (12, -4), "arm": ((0.45, 1.95, -1.3), 38, -146), "flat": True,
        "shield": ((-1.45, 0.15, -0.35), 0, 85, UP), "rAnk": (0.62, -1.75, -1.0), "lAnk": LB}),
    (0.4, "HIT: the pommel in the chest, the foot stamps, the blade over the shoulder", "linear", {
        "root": (10, 8, -0.35), "chest": (21, 34), "arm": ((-0.28, 1.0, -1.72), 45, -128), "flat": True,
        "shield": ((-1.5, 0.1, 0.15), 0, 100, UP), "rAnk": RF, "lAnk": LB}),
    (0.47, "the weight leans in after it", "out", {
        "root": (13, 10, -0.5), "chest": (29, 42), "arm": ((-0.33, 0.55, -1.75), 45, -115), "flat": True,
        "shield": ((-1.5, 0.05, 0.3), 0, 105, UP), "rAnk": RF, "lAnk": LB}),
    (0.6, "it holds, a breath back", "inOut", {
        "root": (9, 7, -0.42), "chest": (23, 34), "arm": ((-0.18, 0.7, -1.68), 49, -119), "flat": True,
        "shield": ((-1.5, 0.1, 0.1), 0, 98, UP), "rAnk": RF, "lAnk": LB}),
    (0.69, "the blade comes up, the foot leaves", "linear", {
        "root": (3, 2, -0.2), "chest": (6, 3), "arm": ((0.72, 0.75, -1.25), 82, -60), "flat": True,
        "shield": ((-1.4, 0.4, -0.1), 0, 92, UP), "rAnk": (0.5, -1.7, -0.5), "lAnk": LB}),
    (0.78, "back to the guard, the feet close", "linear", {
        "root": (0, 0, -0.05), "chest": (0, 0), "arm": ((0.98, 0.2, -0.85), 40, 0), "flat": True,
        "shield": ((-1.32, 0.45, -0.1), 0, 90, UP), "rAnk": R0, "lAnk": (-0.42, -1.82, 0.12)}),
])
