HEADER = """War Banner v1b "przysięga" (animacje.warBanner, R01): an oath by the banner. The right arm swings the shaft (the sword, point up)
out to the right and round in one wide arc over the head (0.30), plants it upright beside him and he drops on the left knee, the
fist with the shield on the heart (hit 0.40). The head bows (0.47-0.58), then the face rises to the cloth and the shield opens high to the left,
its crest to the allies (0.70); he gets up along the shaft (0.82).
The shaft stands 1.45 studs to the right and 0.6 ahead. Solved by tools/anim/film/kin.py and drzewce.py from v1b.spec.py."""
META = {"recover": 0.28, "hit": 0.4, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/warBanner")
from drzewce import board, solve  # noqa: E402

UP = (0, 1, 0); ACROSS = (-1, .15, .1)
R0 = dict(at=(0.36, 0.0)); L0 = dict(at=(-0.36, 0.0))
RF = dict(at=(1.1, -0.72), out=38); LK = dict(kneel=(-0.64, -0.08), ank=(-1.05, 0.66))
POLE = ((1.45, 0.2, -0.6), 88, 0)


def oath(root, chest, heart, look, arm=POLE, **more):
    """On the left knee, the right fist on the pole beside him, the left one on the heart."""
    return {"root": root, "chest": chest, "arm": arm, "flat": True, "shield": board(heart, 0, 12, ACROSS),
            "rFoot": RF, "lFoot": LK, "look": look, **more}


KEYS = solve([
    (0.12, "the pole swings out to the right, low, the weight goes with it", "linear", {
        "root": (4, -8, -0.24), "chest": (8, -20), "arm": ((1.55, 0.05, -0.2), 6, -62), "flat": True,
        "shield": board((-0.95, 0.3, -0.65), 0, 45, UP), "rFoot": dict(at=(0.5, 0.0)), "lFoot": L0}),
    (0.21, "round and up in one wide arc", "linear", {
        "root": (0, -6, -0.08), "chest": (0, -14), "arm": ((2.1, 1.2, -0.3), 40, -92), "flat": True, "show": 1,
        "shield": board((-0.9, 0.5, -0.8), 0, 35, UP), "rFoot": dict(at=(0.55, 0.0)), "lFoot": L0}),
    (0.3, "upright, as high as the arm goes", "out", {
        "root": (-3, -4, 0.04), "chest": (-6, -10), "arm": ((1.4, 2.15, -0.75), 82, -110), "flat": True, "show": 1,
        "shield": board((-0.7, 0.8, -0.85), 0, 25, (-.6, 1, 0)), "rFoot": dict(air=(0.6, -1.4, -0.6)), "lFoot": dict(air=(-0.52, -1.5, 0.32)), "look": (18, -10)}),
    (0.4, "HIT: planted, down on the left knee beside it, the fist on the heart", "in", oath(
        (3, -4, -0.98), (10, -8), (-0.25, 0.1, -0.85), (0, 0))),
    (0.47, "the weight sinks, the head bows", "out", oath(
        (3, -4, -1.0), (17, -8), (-0.25, 0.0, -0.95), (-32, 0))),
    (0.58, "the oath", "inOut", oath(
        (3, -4, -0.99), (16, -8), (-0.25, 0.02, -0.92), (-34, 0))),
    (0.7, "the head rises to the banner, the shield opens for the allies", "inOut", oath(
        (0, -4, -0.98), (-4, -2), (-0.25, 0.1, -0.85), (24, -28), shield=board((-1.75, 0.75, -0.5), 8, 98, UP))),
    (0.82, "up", "inOut", {
        "root": (6, -2, -0.5), "chest": (10, -4), "arm": ((1.4, 0.75, -0.65), 75, -60), "flat": True,
        "shield": board((-1.4, 0.35, -0.4), 0, 98, UP), "rFoot": RF, "lFoot": dict(air=(-0.4, -1.7, 0.45))}),
    (0.92, "back to the guard, the feet close", "inOut", {
        "root": (0, 0, -0.1), "chest": (0, 0), "arm": ((1.1, 0.1, -0.85), 30, -10), "flat": True,
        "shield": ((-1.36, 0.42, -0.15), 0, 88, UP), "rFoot": dict(at=(0.46, -0.15)), "lFoot": L0}),
])
