"""Shared by the counterspell specs: stormArmor/burza.py (both arms solved, legs with standing soles) plus the bend of the
left wrist, which burza leaves to the solver: +60 = fingers up, the palm shown to the target; 0 = in line with the forearm.

    python3 art/zespol/animacje/counterspell/palm.py SPEC.py...    solves ARMS into the spec; then kin.py build"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stormArmor"))
import burza  # noqa: E402
import kin  # noqa: E402


def show(pose, target, start, fingers=(-.2, .95, .15)):
    """The left arm to `target` with the fingers along `fingers` (up: the palm faces the enemy), nearest to `start`."""
    names = ["lShoulder", "lElbow", "lWrist"]
    f = kin.chain(pose, names)
    ln = sum(v * v for v in fingers) ** .5

    def cost(p):
        m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
        return (kin.d2(kin.ap(m, (-.96, -.16, -.01)), target) + .5 * kin.d2(kin.ap(m, (0, -1, 0), 0), [v / ln for v in fingers])
                + 4e-6 * kin.d2(p, start))

    best = min((kin.descend(cost, [*start[:4], w, z], burza.LIM, (24, 12, 6, 3, 1, .5)) for w in (0, 50) for z in (0, 40, -40)), key=lambda r: r[1])[0]
    for j, v in zip(names, (best[:3], [best[3], 0, 0], [best[4], 0, best[5]])):
        pose[j] = list(v)
    return best


def keys(rows, arms, wrists, targets=()):
    """wrists: the bend at each key, or "up" = show() the palm at that key's target."""
    out = burza.keys(rows, arms)
    last = None
    for i, ((*_, sp), w) in enumerate(zip(out, wrists)):
        if arms and w == "up":
            last = show(sp["pose"], targets[i]["hand"], last or arms["l"][i])
        elif arms:
            sp["pose"]["lWrist"] = [w, 0, 0]
    return out


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        left = burza.solve(sp["ROWS"], sp["L"], "l", "forward")
        out = {k: {"r": burza.solve(sp["ROWS"], sp["R" + k], "r", mode), "l": left} for k, mode in (("W", "forward"), ("S", "upright"))}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", src, flags=re.M))
