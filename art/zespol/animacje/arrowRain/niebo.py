"""Shared bits of the arrowRain specs, on top of the arm solvers of ../piercingArrow/ramie.py:
the shoulders written with the angles nearest to rest and to the neighbouring keys (the game mixes keys angle by angle,
so a wound-up shoulder throws the bow out sideways between two good poses), and a face that looks at (elevation, yaw)
with the head held level while the chest lies back."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "piercingArrow"))
import kin
from ramie import Arm, Crossbow, Rig, euler, tr, twins  # noqa: F401  (ramie puts kusza.py on the path)
from kusza import clip, mm, rot

LEVEL = 0.8  # how much of the head's sideways tilt the neck takes back


class Bow(Arm, Rig):
    """The bow arm set by angles instead of a hand point: `at` = (elevation of the upper arm, yaw, elbow bend) in the
    world and tip[0] = minus the elevation of the shot. The wrist folds at most 60 degrees, so the shot stays at least
    30 above the forearm, and only an arm in the plane of the shot (wrist x alone) keeps the arrow straight ahead:
    luk.Rig.bow, asked for a higher hand, turned the shot 20-45 degrees aside."""

    def bow(self, pose, at, tip, home=0.0, aimw=1.0):
        chest = tuple(r[:3] for r in kin.worlds({j: pose[j] for j in ("root", "waist")})["waist"])
        up, yaw, bend = at
        wrist = -tip[0] - (up + bend) - 90
        pose["lShoulder"] = euler(mm(tr(chest), mm(rot("y", yaw), rot("x", 90 + up))))
        pose["lElbow"], pose["lWrist"] = [bend, 0, 0], [max(-60, min(60, wrist)), 0, 0]
        self.l = pose["lShoulder"] + [bend] + pose["lWrist"]
        return 0, (abs(wrist) - 60 if abs(wrist) > 60 else 0, 0)


def unwind(rows, joint):
    """Shortest way rest -> every key -> rest among the equal writings of each key's shoulder."""
    best = [([0, 0, 0], 0, [])]
    for _, _, _, sp in rows:
        best = [min(((w, c + kin.d2(w, p), path + [w]) for p, c, path in best), key=lambda b: b[1])
                for w in twins(sp["pose"][joint])]
    path = min(best, key=lambda b: b[1] + kin.d2(b[0], (0, 0, 0)))[2]
    for (_, _, _, sp), w in zip(rows, path):
        sp["pose"][joint] = w


def neck(pose, look):
    chest = tuple(r[:3] for r in kin.worlds({j: pose[j] for j in ("root", "waist")})["waist"])
    x, y, z = euler(mm(tr(chest), mm(rot("y", look[1]), rot("x", look[0]))))
    return [max(-40, min(40, x)), max(-70, min(70, y)), max(-30, min(30, z * LEVEL))]


def keys(rig, rows, start, looks, mode="upright"):
    """rig.track, unwound, with the faces; prints the line string hand -> bow hand, the shot's elevation / yaw standing
    and on the run (no root), and what touches the head or the chest."""
    out = rig.track(rows, start)
    for j in ("rShoulder", "lShoulder"):
        unwind(out, j)
    for (t, _, _, sp), look in zip(out, looks):
        p = sp["pose"]
        p["neck"] = neck(p, look)
        l, r = kin.grip(p, "l"), kin.grip(p, "r")
        d = [l[i] - r[i] for i in range(3)]

        def shot(q):
            f = [-kin.worlds(q)["lWrist"][i][2] for i in range(3)]
            return f"{kin.math.degrees(kin.math.asin(f[1])):.0f}/{kin.math.degrees(kin.math.atan2(-f[0], -f[2])):.0f}"

        run = {j: v for j, v in p.items() if j != "root"}
        print(f"  {t:.2f} line up {kin.math.degrees(kin.math.atan2(d[1], kin.math.hypot(d[0], d[2]))):.0f} "
              f"shot {shot(p)} run {shot(run)} neck {[round(a) for a in p['neck']]} lS {[round(a) for a in p['lShoulder']]} "
              f"rS {[round(a) for a in p['rShoulder']]} clip {clip(p) if mode == 'forward' else ''}")
    return out
