"""Pose helper of the pyroblast specs: tempest/nawalnica.py (both arms from hand / elbow / aim targets, numpy) for a motion
with a very short focus loop. The rows between the loop's ends are not solved: they reuse the arms of the hold, so the loop
closes angle for angle and nothing trembles.

    python3 art/zespol/animacje/pyroblast/pozoga.py SPEC.py...   writes ARMS into the spec; then tools/anim/film/kin.py build
    python3 art/zespol/animacje/pyroblast/pozoga.py FILM.json    measures a dump.luau film (use fps 120)

A spec has ROWS / R / L like nawalnica.py (one entry per solved row) and HOLD = the hold's row. keys() inserts the loop:
the strain row (STRAIN: root and waist added to the hold's, arm = degrees added to both arms) and the hold again."""
import math
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tempest"))
import nawalnica  # noqa: E402
from nawalnica import burza, kin  # noqa: E402

_body = burza.body


def body(row):
    """The head upright whatever the body does (iceBarrier/bariera.py upright()), a quarter of the lean kept."""
    pose = _body(row)
    w = kin.worlds({"root": row[3], "waist": row[4]})["waist"]
    h = kin.local("waist", [*row[5], .25 * (row[3][2] + row[4][2])])
    m = [[sum(w[k][i] * h[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    pose["neck"] = [round(math.degrees(a), 1) for a in (math.asin(-m[1][2]), math.atan2(m[0][2], m[2][2]), math.atan2(m[1][0], m[1][1]))]
    return pose


burza.body = body


def keys(rows, arms, hold, strain, loop):
    if not arms:
        return nawalnica.keys(rows, arms)
    row = rows[hold]
    mid = ((loop[0] + loop[1]) / 2, "strain", None, [a + b for a, b in zip(row[3], strain[0])],
           [a + b for a, b in zip(row[4], strain[1])], *row[5:])
    end = (loop[1], "the loop closes", None, *row[3:])
    n = hold + 1
    more = {s: [*v[:n], tuple(a + b for a, b in zip(v[hold], strain[2][s])), v[hold], *v[n:]] for s, v in arms.items()}
    return nawalnica.keys([*rows[:n], mid, end, *rows[n:]], more)


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        if spec.endswith(".json"):
            nawalnica.measure(spec)
            continue
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        out = {k: {"r": nawalnica.solve(sp["ROWS"], sp["R"], "r", mode), "l": nawalnica.solve(sp["ROWS"], sp["L"], "l", mode)}
               for k, mode in (("W", "forward"), ("S", "upright"))}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", src, flags=re.M))
