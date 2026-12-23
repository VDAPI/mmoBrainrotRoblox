"""Pose helper of the hammerOfHeaven specs (mace only): tempest/nawalnica.py with both fists on one shaft (`on`)
and the legs written like on the ground however high the leap is (`fly`).

    python3 art/zespol/animacje/hammerOfHeaven/kowal.py SPEC.py...    writes ARMS into the spec; then tools/anim/film/kin.py build
    python3 art/zespol/animacje/hammerOfHeaven/kowal.py FILM.json     measures a dump.luau film (use fps 120)

RIGHT / LEFT, one per row: h(x, y, z, elevation, yaw, elb=) = the grip point from its own shoulder (world axes, reach 1.5) and the mace's
aim; on(d) = the left fist on the shaft, d studs from the right one towards the head (-0.38 = under it); elb = the elbow, the same way.
fly(x, y, z) = an ankle in the air, y as if the lift were 0."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tempest"))
import nawalnica  # noqa: E402
from nawalnica import burza, keys, kin  # noqa: E402,F401


def h(x, y, z, el=None, yaw=None, elb=None):
    return {k: v for k, v in dict(hand=(x, y, z), wand=None if el is None else (el, yaw), elb=elb).items() if v}


def on(d=-.38, elb=None):
    return {k: v for k, v in dict(on=d, elb=elb).items() if v}


def fly(lift, x, y, z, out=8, knee=None):
    return dict(air=(x, y + lift, z), out=out, **({"knee": knee} if knee else {}))


def targets(rows, col, s, right=None):
    out = []
    for i, (row, pose, a) in enumerate(zip(rows, burza.bodies(rows), col)):
        a = dict(a)
        sh = kin.ap(kin.worlds(pose)["waist"], (.95 * kin.side_x(s), 1.37, 0))
        if "on" in a:
            x = right[i]
            p = dict(pose, rShoulder=list(x[:3]), rElbow=[x[3], 0, 0], rWrist=[x[4], 0, x[5]])
            g, d = kin.grip(p), kin.aim(p, "r", "forward")[0]
            a["hand"] = tuple(g[k] + d[k] * a["on"] - sh[k] for k in range(3))
        far = sum(v * v for v in a["hand"]) ** .5
        if far > 1.54:
            print(f"  .. {s} {row[0]:.2f}: hand {far:.2f} from the shoulder")
        out.append(a)
    return out


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        if spec.endswith(".json"):
            burza.measure(spec)
            continue
        src = open(spec).read()
        sp = {"__file__": os.path.abspath(spec)}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        rows = sp["ROWS"]
        r = nawalnica.solve(rows, targets(rows, sp["RIGHT"], "r"), "r", "forward")
        arms = {"r": r, "l": nawalnica.solve(rows, targets(rows, sp["LEFT"], "l", r), "l", "forward")}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {arms}", src, flags=re.M))
