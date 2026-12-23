"""Pose helper of animacje.carnage: arms by lastBastion/bastion.py (free elbows, a shield that may face the enemy), feet by
frostTrap/noga.py (flat on the ground, "rFoot" / "lFoot" = dict(at=(x, z), out=) or dict(air=(x, y, z))), and one branch of hip
angles chosen for the whole motion like shieldWall/mur.py, so no leg kicks out between keys."""
import math
import sys

for d in ("lastBastion", "shieldSweep", "frostTrap", "intercept"):
    sys.path.insert(0, "art/zespol/animacje/" + d)
import bastion  # noqa: E402
import kin  # noqa: E402
import noga  # noqa: E402
import oslona  # noqa: E402
import ramiona  # noqa: E402


def foot(root, hip, bend, s):
    return kin.ankle({"root": root, s + "Hip": hip, s + "Knee": [bend]}, s)


def swing(a, b, s):
    (ra, ha, ka), (rb, hb, kb) = a, b
    c, p, q = 3e-6 * kin.d2(ha, hb), foot(*a, s), foot(*b, s)
    for u in (.25, .5, .75):
        m = [[x + (y - x) * u for x, y in zip(v, w)] for v, w in ((ra, rb), (ha, hb), ([ka], [kb]))]
        c += kin.d2(foot(m[0], m[1], m[2][0], s), [x + (y - x) * u for x, y in zip(p, q)])
    return c


def legs(keys):
    rest = ([0, 0, 0, 0], [0, 0, 0], 0)
    for s in ("r", "l"):
        near, rows = [0, 0, 0], [[rest]]
        for t, _, _, sp in keys:
            pose, f = sp["pose"], sp.pop(s + "Foot")
            miss = noga.leg(pose, s, f)
            if miss > .05 or pose[s + "Knee"][0] > 120:
                print(f"  !! {t:.2f} {s} leg off by {miss:.2f}, knee {pose[s + 'Knee'][0]:.0f}")
            near = pose[s + "Hip"] = [float(a) for a in oslona.calm(pose, s, near)]
            opts = []
            for h in ramiona.twins(near):
                h = [(a + 180) % 360 - 180 for a in h]
                opts += [h, *([*h[:i], h[i] + (-360 if h[i] > 0 else 360), *h[i + 1:]] for i in (1, 2))]
            rows.append([(pose["root"], h, pose[s + "Knee"][0]) for h in opts])
        rows.append([rest])
        best = [[(0, 0)]]
        for a, b in zip(rows, rows[1:]):
            best.append([min((best[-1][j][0] + swing(x, y, s), j) for j, x in enumerate(a)) for y in b])
        k = 0
        for i in range(len(rows) - 1, 0, -1):
            if i <= len(keys):
                keys[i - 1][3]["pose"][s + "Hip"] = [float(a) for a in rows[i][k][1]]
            k = best[i][k][1]
    return keys


def solve(keys, tie=3, side=1):
    return legs(bastion.solve_keys(keys, tie=tie, side=side))


def shake(keys, start, stop, times, amount=2, joints=("rShoulder", "lShoulder")):
    """Extra keys on the straight way between the keys at `start` and `stop`: the arms tremble under the strain."""
    a, b = (next(k for k in keys if k[0] == t)[3] for t in (start, stop))
    out = []
    for i, t in enumerate(times):
        u = (t - start) / (stop - start)
        pose = {j: [x + (y - x) * u for x, y in zip(a["pose"][j], b["pose"][j])] for j in b["pose"]}
        for j in joints:
            pose[j][0] += amount * math.copysign(1, .5 - i % 2)
        look = [x + (y - x) * u for x, y in zip(a.get("look", (0, 0)), b.get("look", (0, 0)))]
        out.append((t, "the arms shake", "linear", {"pose": pose, "look": tuple(look)}))
    return sorted(list(keys) + out, key=lambda k: k[0])
