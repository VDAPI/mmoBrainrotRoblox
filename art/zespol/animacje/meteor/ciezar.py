"""Pose helper of the meteor specs: tempest/nawalnica.py, and the left hand may hold the weapon itself.

    python3 art/zespol/animacje/meteor/ciezar.py SPEC.py...    writes ARMS into the spec; then tools/anim/film/kin.py build
    python3 art/zespol/animacje/meteor/ciezar.py FILM.json     measures a dump.luau film (use fps 120)

An L row: on / onS = distance along the weapon from the right fist (wand / staff) instead of hand; needs the right arm first."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tempest"))
import nawalnica  # noqa: E402
from nawalnica import burza, keys, kin, measure  # noqa: E402,F401


def left(rows, col, arms, mode):
    """The left hand's targets once the right arm is known."""
    out = []
    for pose, a, x in zip(burza.bodies(rows), col, arms):
        a = dict(a)
        k = a.get("onS" if mode == "upright" else "on")
        if k is not None:
            p = dict(pose, rShoulder=list(x[:3]), rElbow=[x[3], 0, 0], rWrist=[x[4], 0, x[5]])
            g, d = kin.grip(p), kin.aim(p, "r", mode)[0]
            sh = kin.ap(kin.worlds(pose)["waist"], (-.95, 1.37, 0))
            a["handS" if mode == "upright" else "hand"] = tuple(g[i] + d[i] * k - sh[i] for i in range(3))
        a.setdefault("hand", a.get("handS"))
        out.append(a)
    return out


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        if spec.endswith(".json"):
            measure(spec)
            continue
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        out = {}
        for k, mode in (("W", "forward"), ("S", "upright")):
            r = nawalnica.solve(sp["ROWS"], sp["R"], "r", mode)
            out[k] = {"r": r, "l": nawalnica.solve(sp["ROWS"], left(sp["ROWS"], sp["L"], r, mode), "l", mode)}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", src, flags=re.M))
