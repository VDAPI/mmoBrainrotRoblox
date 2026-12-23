"""Pose helper of animacje.titansWrath: execute/wyrok.py (both hands on the greatsword, feet exactly on the ground) plus
"turn": degrees the whole body has already spun to the left; everything else in the key is written as if it had not (the
frame of the body), the turn goes into the root's yaw at the end. "rFoot" / "lFoot": "rest" = the straight
standing leg (root lift 0). The face looks at the target, in a spin (turn between
whole turns) it follows the chest. measure(FILM.json) prints soles, blade tip and blade-to-head distance of a dump.luau film."""
import json
import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path[:0] = ["art/zespol/animacje/execute", "tools/anim/film"]
import wyrok  # noqa: E402
from wyrok import noga  # noqa: E402

kin = noga.kin


def solve(keys, **opt):
    keys = [(t, n, e, dict(sp)) for t, n, e, sp in keys]
    turns = [sp.pop("turn", 0) for *_, sp in keys]
    rest = [[s for s in "rl" if sp[s + "Foot"] == "rest"] for *_, sp in keys]
    for (*_, sp), sides in zip(keys, rest):
        for s in sides:
            sp[s + "Foot"] = (0, 0, 0)
    keys = wyrok.solve(keys, **opt)
    for (*_, sp), sides in zip(keys, rest):
        for s in sides:
            del sp[s + "Ank"]
            sp["pose"][s + "Hip"], sp["pose"][s + "Knee"] = [0, 0, 0], [0]
    for (*_, sp), turn in zip(keys, turns):
        if turn:
            pose = sp["pose"]
            for s in "rl":  # kin.py would solve plain ankles in the world: do it here, before the turn
                if s + "Ank" in sp:
                    kin.solve_leg(pose, s, sp.pop(s + "Ank"))
            pose["neck"] = kin.neck_to(pose, sp.get("look", (0, 0)))
            pose["root"][1] += turn
    return keys


def measure(path):
    for m in json.load(open(path)):
        print("==", m["id"], m["weapon"], round(m["duration"], 2))
        for i, p in enumerate(m["frames"]):
            w = kin.worlds(p)
            low = {s: min(q[1] for q in noga.sole(p, s)) + 2.22 for s in "rl"}
            g, d, x = kin.grip(p), kin.aim(p)[0], kin.ap(w["rWrist"], (1, 0, 0), 0)
            gap = kin.d2(kin.grip(p, "l"), [g[k] - .38 * d[k] for k in range(3)]) ** .5
            head, chest = kin.ap(w["neck"], (0, 2.35, 0)), kin.ap(w["waist"], (0, 1.0, 0))

            def near(c):
                return min(kin.d2(c, [g[k] + d[k] * u / 5 for k in range(3)]) for u in range(-2, 25)) ** .5
            _, el, yaw = kin.aim(p)
            cam = abs(sum(a * b for a, b in zip(x, (.42, -.48, -.75))))
            print(f"{i / m['fps'] + m['offset']:.2f} el {el:4.0f} yaw {yaw:5.0f} tip {g[1] + 4.8 * d[1] + 2.22:5.2f} "
                  f"soles r {low['r']:5.2f} l {low['l']:5.2f} left off {gap:.2f} head {near(head):.2f} chest {near(chest):.2f} "
                  f"flat to camera {cam:.2f} root {p['root'][1]:4.0f} lift {p['root'][3]:.2f}")


if __name__ == "__main__":
    measure(sys.argv[1])
