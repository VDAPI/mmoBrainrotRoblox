"""Back leg of the divineIntervention lunges: the toes stay on one spot of the ground, the heel is up and the leg is as straight as it goes
(frostTrap/noga.py `at` may choose a shin lying on the ground, which reads as kneeling). Arms: wheelOfFortune/kolo.py.
    toes(root, x, z, out)  -> dict(air=ankle, out=out) for a kolo row; z = where the toes stand"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../../../../tools/anim/film"), os.path.join(HERE, "../frostTrap")]
import noga  # noqa: E402


def toes(root, x, z, out=14):
    best = None
    for i in range(46):
        for j in range(61):
            a = (x, -1.95 + i * .02, z - .3 + j * .02)
            pose = {"root": list(root)}
            miss = noga.leg(pose, "r", dict(air=a, out=out))
            p = noga.sole(pose, "r")
            c = 9 * (min(q[1] for q in p) - noga.GROUND) ** 2 + ((p[0][2] + p[1][2]) / 2 - z) ** 2 + 9 * miss ** 2 + 8e-5 * pose["rKnee"][0]
            if best is None or c < best[0]:
                best = (c, a, pose["rKnee"][0])
    print("toes", [round(v, 2) for v in best[1]], f"knee {best[2]:.0f} cost {best[0]:.4f}")
    return dict(air=best[1], out=out)
