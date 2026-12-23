HEADER = """Intercept v1a "dach" (animacje.intercept, R01): a living roof. A quick coil, then a tiger leap: at 0.15, when the server moves the
body, he hangs in the air with the knees under the chest and the shield thrown up in front of his head, the sword trailing low
behind. He drops on the left knee (0.24), the weight bends him down over it (0.34) and the shield is pushed back up over the ally (0.44).
He breathes under it (down 0.53, up 0.61), then rises. The board stays clear of the face. Solved by tools/anim/film/kin.py and oslona.py from v1a.spec.py."""
META = {"recover": 0.28, "hit": 0.15}
import sys
sys.path.insert(0, "art/zespol/animacje/intercept")
from oslona import solve, sword  # noqa: E402

UP = (0, 1, 0); ELBOW = (-.25, -1, .3)
RF = dict(at=(0.52, -1.02), out=12, knee=(0.25, 1, -1)); LK = dict(kneel=(-0.42, 0.05), ank=(-0.4, 0.95))
KEYS = solve([
    (0.045, "coil: low behind the shield", "linear", {
        "root": (14, -4, -0.62), "chest": (32, -14), "arm": ((1.35, -0.3, -0.35), 6, -52), "flat": True,
        "shield": ((-1.1, 0.2, -1.42), 5, 20, UP), "rFoot": dict(at=(0.36, 0.0)), "lFoot": dict(at=(-0.36, 0.0))}),
    (0.095, "off the ground, the shield pulls him up", "linear", {
        "root": (18, -4, 0.4), "chest": (22, -8), "arm": ((1.5, 0.7, -0.1), -2, -95), "flat": True,
        "shield": ((-1.22, 2.1, -1.65), 10, 0, ELBOW), "rFoot": dict(air=(0.4, -1.25, 0.6)), "lFoot": dict(air=(-0.4, -1.35, 0.4))}),
    (0.15, "HIT: in the air, the knees at the belly, the shield over the head", "out", {
        "root": (12, -4, 1.45), "chest": (24, -10), "arm": ((1.42, 1.85, 0.35), -12, -122), "flat": True,
        "shield": ((-1.38, 3.55, -1.68), 14, -10, ELBOW), "rFoot": dict(air=(0.46, 0.42, 0.15)), "lFoot": dict(air=(-0.46, 0.3, 0.35))}),
    (0.205, "falling, the right foot reaches for the ground", "in", {
        "root": (8, -4, 0.15), "chest": (12, -10), "arm": ((1.5, 0.75, 0.0), -8, -112), "flat": True,
        "shield": ((-1.25, 2.45, -1.4), 18, -10, ELBOW), "rFoot": dict(air=(0.5, -1.55, -0.65)), "lFoot": dict(air=(-0.42, -1.2, 0.75))}),
    (0.24, "down on the left knee", "linear", {
        "root": (6, -4, -0.97), "chest": (12, -10), "arm": sword((1.42, -0.75, 0.35), -120, .25), "flat": True,
        "shield": ((-1.2, 1.2, -1.4), 15, -10, ELBOW), "rFoot": RF, "lFoot": LK}),
    (0.285, "the weight goes through him, the shield gives", "out", {
        "root": (24, -4, -1.05), "chest": (42, -18), "arm": sword((1.45, -1.15, -0.15), -108), "flat": True,
        "shield": ((-1.35, 0.5, -2.15), 16, -8, ELBOW), "rFoot": RF, "lFoot": LK}),
    (0.335, "bent right down over the knee", "linear", {
        "root": (24, -4, -1.05), "chest": (43, -18), "arm": sword((1.45, -1.15, -0.15), -108), "flat": True,
        "shield": ((-1.4, 0.5, -2.22), 16, -8, ELBOW), "rFoot": RF, "lFoot": LK}),
    (0.44, "pushed up: the roof over the ally, the back straight", "back", {
        "root": (-3, -4, -0.93), "chest": (-6, -8), "arm": sword((1.4, -0.75, 0.1), -112, .35), "flat": True,
        "shield": ((-1.02, 1.44, -1.3), 13, -12, ELBOW), "rFoot": RF, "lFoot": LK}),
    (0.53, "he breathes: down under it", "inOut", {
        "root": (12, -4, -1.03), "chest": (24, -11), "arm": sword((1.4, -0.9, 0.1), -112, .2), "flat": True,
        "shield": ((-1.12, 0.78, -1.75), 14, -10, ELBOW), "rFoot": RF, "lFoot": LK}),
    (0.61, "and up again", "inOut", {
        "root": (1, -4, -0.94), "chest": (2, -9), "arm": sword((1.4, -0.75, 0.05), -110, .35), "flat": True,
        "shield": ((-1.05, 1.36, -1.35), 13, -8, ELBOW), "rFoot": RF, "lFoot": LK}),
    (0.69, "the shield opens outward past the head", "inOut", {
        "root": (8, -3, -0.8), "chest": (13, -7), "arm": ((1.45, -0.5, -0.1), -18, -90), "flat": True,
        "shield": ((-1.4, 1.1, -1.15), 8, 28, ELBOW), "rFoot": RF, "lFoot": dict(air=(-0.4, -1.6, 0.85))}),
    (0.76, "up from the knee, the shield comes down outside", "linear", {
        "root": (8, -2, -0.45), "chest": (12, -4), "arm": ((1.45, -0.2, -0.35), -8, -70), "flat": True,
        "shield": ((-1.5, 1.05, -0.8), 5, 50, UP), "rFoot": RF, "lFoot": dict(air=(-0.4, -1.52, 0.6))}),
    (0.87, "back to the guard, the feet close", "inOut", {
        "root": (0, 0, -0.06), "chest": (0, 0), "arm": ((1.05, 0.05, -0.85), 24, -6), "flat": True,
        "shield": ((-1.36, 0.42, -0.1), 0, 90, UP), "rFoot": dict(at=(0.38, -0.15)), "lFoot": dict(at=(-0.36, 0.0))}),
])
