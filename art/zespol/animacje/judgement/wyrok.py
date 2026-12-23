"""Arms of the judgement specs: stormArmor/burza.py (hand / elbow / aim targets, the cleanest path between the keys) for a mace only.

    python3 art/zespol/animacje/judgement/wyrok.py SPEC.py [r|l]    solves both arms (or one) and writes ARMS into the spec; then kin.py build
A left target may carry "f": the elevation of the free hand's fingers, reached by the wrist after the solve (a palm pressing down:
the elbow out to the side turns the palm to the ground, "f" near 0 lays the hand flat)."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../stormArmor"))
import burza  # noqa: E402


def keys(rows, arms, left):
    out = burza.keys(rows, arms)
    for (_, _, _, sp), a in zip(out, left):
        if arms and "f" in a:
            pose, want = sp["pose"], burza.kin.math.sin(burza.kin.math.radians(a["f"]))

            def miss(z, pose=pose, want=want):
                m = burza.worlds({**pose, "lWrist": [0, 0, z]})["lWrist"]
                return abs(burza.ap(m, (0, -1, 0), 0)[1] - want) + 1e-4 * abs(z)

            pose["lWrist"] = [0, 0, min(range(-50, 51), key=miss)]
    return out


if __name__ == "__main__":
    spec, only = sys.argv[1], sys.argv[2:] or ["r", "l"]
    src = open(spec).read()
    sp = {"__file__": os.path.abspath(spec)}
    exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
    old = {} if len(only) == 2 else eval(re.search(r"^ARMS = (.*)$", src, re.M).group(1))
    out = {s: burza.solve(sp["ROWS"], sp[t], s, "forward") if s in only else old[s] for s, t in (("r", "RIGHT"), ("l", "LEFT"))}
    open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", src, flags=re.M))
