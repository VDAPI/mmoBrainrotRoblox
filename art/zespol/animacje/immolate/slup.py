"""Pose helper of the immolate specs: tempest/nawalnica.py (both arms, cleanest path between the keys), but the hands are
given as places in the character frame, and the left hand may be put on the weapon.

    python3 art/zespol/animacje/immolate/slup.py SPEC.py...    writes ARMS into the spec; then tools/anim/film/kin.py build
    python3 art/zespol/animacje/immolate/slup.py FILM.json     measures a dump.luau film (use fps 120): adds the left hand's
                                                               distance from the weapon's shaft

ROWS as in stormArmor/burza.py. R: dict(at=(x, y, z), wand=(el, yaw), staff=(el, yaw), atS=, elb=, elbS=).
L: dict(at=(x, y, z), atS=, elb=) or dict(on=wand, onS=staff) = distance along the weapon from the right grip."""
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tempest"))
import nawalnica  # noqa: E402
from nawalnica import burza, keys, kin  # noqa: E402,F401


def shoulder(pose, s):
    return np.array(kin.ap(kin.worlds(pose)["waist"], (.95 * kin.side_x(s), 1.37, 0)))


def arms(sp, kind):
    """The rows of R and L for one weapon, as nawalnica wants them (offsets from the shoulders)."""
    right, left = [], []
    aimed = "staff" if kind else "wand"
    for pose, r, l in zip(burza.bodies(sp["ROWS"]), sp["R"], sp["L"]):
        grip = np.array(r.get("at" + kind, r.get("at")), float)
        e = {"elb": r["elb" + kind]} if "elb" + kind in r else {}
        right.append({"hand": tuple(grip - shoulder(pose, "r")), aimed: r[aimed], **e})
        if "on" + kind in l:
            to = grip + l["on" + kind] * np.array(kin.direction(*r[aimed]))
        else:
            to = np.array(l.get("at" + kind, l.get("at")), float)
        e = {"elb": l["elb" + kind]} if "elb" + kind in l else {}
        left.append({"hand": tuple(to - shoulder(pose, "l")), **e})
    # nawalnica reads the staff's fields with an S
    if kind:
        right = [{("handS" if k == "hand" else "elbS" if k == "elb" else k): v for k, v in a.items()} | {"hand": a["hand"]} for a in right]
    return right, left


def gap(path):
    """The largest distance of the left hand from the weapon's line, frame by frame (0.02 s apart)."""
    for m in json.load(open(path)):
        way = "upright" if "staff" in (m.get("weapon") or "") else "forward"
        row = []
        for i, p in enumerate(m["frames"]):
            if i % max(1, m["fps"] // 40):
                continue
            g, h, d = np.array(kin.grip(p)), np.array(kin.grip(p, "l")), np.array(kin.aim(p, "r", way)[0])
            k = (h - g) @ d
            row.append(f"{i / m['fps']:.2f}:{np.linalg.norm(h - g - k * d):.2f}@{k:.2f}")
        print("left hand off the shaft", m.get("weapon"), " ".join(row[:28]))


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        if spec.endswith(".json"):
            nawalnica.measure(spec)
            gap(spec)
            continue
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        out = {}
        for k, mode, kind in (("W", "forward", ""), ("S", "upright", "S")):
            r, l = arms(sp, kind)
            same = kind and not any("onS" in a or "atS" in a for a in sp["L"])  # the left arm is free: one way for both weapons
            out[k] = {"r": nawalnica.solve(sp["ROWS"], r, "r", mode), "l": out["W"]["l"] if same else nawalnica.solve(sp["ROWS"], l, "l", mode)}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", src, flags=re.M))
