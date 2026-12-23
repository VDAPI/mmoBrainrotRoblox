"""Pose helper of animacje.shieldWall: intercept/oslona.py, then one branch of hip angles for the whole motion. The same thigh has
several sets of Euler angles; key by key the nearest one can end far from rest and the leg kicks out in `recover`. Here the
chain is chosen for all keys together, with rest at both ends."""
import sys

sys.path.insert(0, "art/zespol/animacje/intercept")
import kin  # noqa: E402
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


def solve(keys, tie=1.0):
    keys = oslona.solve(keys, tie)
    rest = ([0, 0, 0, 0], [0, 0, 0], 0)
    for s in ("r", "l"):
        rows = [[rest]]
        for *_, sp in keys:
            p, opts = sp["pose"], []
            for h in ramiona.twins(p[s + "Hip"]):
                h = [(a + 180) % 360 - 180 for a in h]
                opts += [h, [h[0], h[1] - 360 * (h[1] > 0) + 360 * (h[1] <= 0), h[2]], [h[0], h[1], h[2] - 360 * (h[2] > 0) + 360 * (h[2] <= 0)]]
            rows.append([(p["root"], h, p[s + "Knee"][0]) for h in opts])
        rows.append([rest])
        best = [[(0, 0)]]
        for a, b in zip(rows, rows[1:]):
            best.append([min((best[-1][j][0] + swing(x, y, s), j) for j, x in enumerate(a)) for y in b])
        k = 0
        for i in range(len(rows) - 1, 0, -1):
            if i <= len(keys):
                keys[i - 1][3]["pose"][s + "Hip"] = [float(a) for a in rows[i][k][1]]
            k = best[i][k][1]
        print(s, "hips", [[round(a) for a in sp["pose"][s + "Hip"]] for *_, sp in keys], f"cost {best[-1][0][0]:.2f}")
    return keys
