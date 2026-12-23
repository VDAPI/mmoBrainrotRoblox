HEADER = """War Banner v1a "chorąży" (animacje.warBanner, R01): the sword stands for the banner's shaft: point up, both fists one over the other.
The legs hoist it over the head, the right foot leaves the ground (0.31), then it is driven straight down before him and the foot stamps
beside it (hit 0.40); the weight sinks after it (0.46), the back straightens and the hands do not move: it stands (0.54). The sword
comes off and goes down to the right side, the left hand stays on the shaft, the chin goes up to the cloth (0.77-0.85).
The shaft stands 1.2 studs ahead and 0.45 to the left. Solved by tools/anim/film/kin.py and drzewce.py from v1a.spec.py."""
META = {"recover": 0.25, "hit": 0.4, "lock": True}
import sys
sys.path.insert(0, "art/zespol/animacje/warBanner")
from drzewce import board, grip, solve  # noqa: E402

UP = (0, 1, 0)
R0 = dict(at=(0.36, 0.0)); L0 = dict(at=(-0.36, 0.0))
RF = dict(at=(1.05, -0.35), out=30); LF = dict(at=(-0.95, 0.2), out=36)
X, Z = -0.45, -1.2


def on(root, chest, y, face=45, x=X, z=Z, el=88, rf=RF, lf=LF, **more):
    """Both fists on the pole, the right one at height y."""
    return {"root": root, "chest": chest, "arm": ((x, y, z), el, 0), "flat": True, "shield": grip((x, y - .42, z), face),
            "rFoot": rf, "lFoot": lf, **more}


KEYS = solve([
    (0.1, "the knees give, the left hand takes the pole", "linear", on(
        (4, 4, -0.22), (8, 12), 0.45, 40, 0.0, -1.1, 60, R0, L0)),
    (0.19, "hoisted: the legs push, the pole goes up along the face", "linear", on(
        (0, 6, -0.03), (0, 20), 1.4, 25, -0.32, -1.15, 82, dict(air=(0.5, -1.8, -0.05)), dict(at=(-0.4, 0.05)))),
    (0.31, "as high as the arms go, the right foot off the ground", "out", on(
        (-6, 6, 0.04), (-11, 22), 2.2, 20, -0.42, -0.95, 85, dict(air=(0.85, -1.3, -0.3)), dict(at=(-0.6, 0.1), out=15), look=(16, 0))),
    (0.4, "HIT: driven straight down, the right foot stamps beside it", "in", on(
        (6, 8, -0.22), (12, 28), 0.55)),
    (0.46, "the whole weight goes after it", "out", on(
        (9, 8, -0.55), (17, 30), 0.34, look=(-6, 0))),
    (0.54, "it stands: the back straightens, the hands stay", "inOut", on(
        (4, 8, -0.24), (8, 28), 0.42, look=(6, 0))),
    (0.65, "the sword leaves the pole, forward and down", "linear", {
        "root": (1, 5, -0.18), "chest": (1, 14), "arm": ((0.95, 0.35, -1.15), 28, -18), "flat": True,
        "shield": grip((-0.55, 0.5, -1.15), 30), "rFoot": RF, "lFoot": LF, "look": (10, 3)}),
    (0.77, "he stands by it: the left hand stays on the pole, the sword goes down to the side, the chin goes up", "out", {
        "root": (-2, 2, -0.14), "chest": (-6, 6), "arm": ((1.5, -0.1, -0.35), -26, -62), "flat": True,
        "shield": grip((-0.5, 0.65, -1.1), 30), "rFoot": RF, "lFoot": LF, "look": (18, 6)}),
    (0.85, "a breath", "inOut", {
        "root": (-3, 2, -0.12), "chest": (-9, 6), "arm": ((1.52, -0.06, -0.32), -27, -64), "flat": True,
        "shield": grip((-0.5, 0.68, -1.08), 30), "rFoot": RF, "lFoot": LF, "look": (24, 6)}),
    (0.95, "back to the guard, the feet close", "inOut", {
        "root": (0, 0, -0.08), "chest": (0, 0), "arm": ((1.15, 0.1, -0.8), 24, -16), "flat": True,
        "shield": ((-1.36, 0.42, -0.2), 0, 85, UP), "rFoot": dict(at=(0.5, -0.05)), "lFoot": dict(at=(-0.45, 0.0))}),
])
