"""Pose helper of the manaShield specs: tempest/nawalnica.py (both arms, seconds) with the hands given as points of the
character frame ("at", "atS" for the staff) instead of offsets from the shoulder, and the left hand on the weapon ("on" =
its distance along the weapon from the right grip; "onS" with "at": only on the staff, the wand's left hand is free).

    python3 art/zespol/animacje/manaShield/zaslona.py SPEC.py...    solves ARMS into the spec; then tools/anim/film/kin.py build"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../tempest"), os.path.join(HERE, "../deepFreeze")]
import nawalnica  # noqa: E402
import wieko  # noqa: E402,F401
from nawalnica import burza, kin  # noqa: E402

keys = nawalnica.keys


def column(rows, col, s, kind, right=None):
    """Targets of one arm for nawalnica.solve; `right`: the solved right arm the left hand holds on to."""
    out = []
    for i, (pose, a) in enumerate(zip(burza.bodies(rows), col)):
        W = nawalnica.world(pose)["waist"]
        sh = W @ np.array([.95 * kin.side_x(s), 1.37, 0, 1])
        if right and ("on" in a or "on" + kind in a):
            v = right[i]
            p = dict(pose, rShoulder=list(v[:3]), rElbow=[v[3], 0, 0], rWrist=[v[4], 0, v[5]])
            on = a["on" + kind] if "on" + kind in a else a["on"]
            at = np.array(kin.grip(p)) + np.array(kin.aim(p, "r", "upright" if kind else "forward")[0]) * on
        else:
            at = np.array(a.get("at" + kind, a.get("at")), float)
        b = dict(hand=at - sh)
        for k in ("wand", "staff"):
            if k in a:
                b[k] = a[k]
        e = a.get("elb" + kind, a.get("elb"))
        if e:
            b["elb"] = (np.array(e, float) - sh).tolist()
        out.append(b)
    return out


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        out = {}
        for k, kind, mode in (("W", "", "forward"), ("S", "S", "upright")):
            r = nawalnica.solve(sp["ROWS"], column(sp["ROWS"], sp["R"], "r", kind), "r", mode)
            out[k] = {"r": r, "l": nawalnica.solve(sp["ROWS"], column(sp["ROWS"], sp["L"], "l", kind, r), "l", mode)}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", src, flags=re.M))
