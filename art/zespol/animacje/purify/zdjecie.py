"""Weapon arm of the purify specs: the whole motion at once with the path solver of ../tempest/nawalnica.py (the arm goes over the head
and down behind without a turn-over between two keys), then the free hand and the report with ../miracle/cud.py.
Keys as in cud.solve ("arm" = (grip point, elevation, yaw)), the feet already solved (../frostTrap/noga.py)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("frostTrap", "tempest", "miracle"):
    sys.path.insert(1, os.path.join(HERE, "..", d))
import cud  # noqa: E402
import nawalnica  # noqa: E402
import noga  # noqa: E402
from cud import kin  # noqa: E402


def key(t, name, arm, root, waist, hand, palm, r, l, look=(0, 0), elbow=None):
    pose = {"root": root, "waist": waist}
    for s, foot in (("r", r), ("l", l)):
        miss = noga.leg(pose, s, foot)
        if miss > .03:
            print(f"  {t:.2f} !! {s} leg short by {miss:.2f}")
    return (t, name, None, {"pose": pose, "arm": arm, "free": (hand, palm, *([elbow] if elbow else [])), "look": look})


def solve(keys, mode, l0=(30, 0, -10, 40, 0, 0, 0)):
    poses, col = [], []
    for _, _, _, sp in keys:
        pose = dict(sp["pose"])
        pose["neck"] = kin.neck_to(pose, sp["look"])
        sh = kin.ap(kin.worlds(pose)["waist"], (.95, 1.37, 0))
        spot, el, yaw = sp["arm"]
        poses.append(pose)
        col.append({"hand": [a - b for a, b in zip(spot, sh)], "wand": (el, yaw), "staff": (el, yaw)})
    nawalnica.burza.bodies = lambda rows: poses
    arms = nawalnica.solve([(k[0],) for k in keys], col, "r", mode)
    return cud.solve([(t, n, e, dict(sp, arm=a)) for (t, n, e, sp), a in zip(keys, arms)], mode, [0] * 6, list(l0))
