"""Keys of the holyChains specs: fortuneDice/kosci.py (feet on the ground, both arms from their targets, mace by its aim).
cross() prints how near the two forearms come between the keys (they are 0.16 thick each: under 0.32 they touch)."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fortuneDice"))
from kosci import key, kin, solve  # noqa: E402,F401


def segments(a, b, c, d, n=14):
    at = lambda p, q, u: [x + (y - x) * u for x, y in zip(p, q)]
    return min(math.dist(at(a, b, i / n), at(c, d, j / n)) for i in range(n + 1) for j in range(n + 1))


def cross(keys):
    for (t0, _, _, a), (t1, _, _, b) in zip(keys, keys[1:]):
        for u in (0, .25, .5, .75):
            p, q = a["pose"], b["pose"]
            pose = {j: [x + (y - x) * u for x, y in zip(p[j], q[j])] for j in p}
            w = kin.worlds(pose)
            e = [kin.ap(w[s + "Elbow"], kin.P[s + "Elbow"]) for s in "rl"]
            g = [kin.grip(pose, s) for s in "rl"]
            aim = kin.aim(pose)[0]
            head = [x + 1.8 * y for x, y in zip(g[0], aim)]
            arms, mace = segments(e[0], g[0], e[1], g[1]), segments(g[0], head, e[1], g[1])
            if min(arms, mace) < .45:
                print(f"   cross {t0 + (t1 - t0) * u:.3f} forearms {arms:.2f} mace-left forearm {mace:.2f}")
    return keys
