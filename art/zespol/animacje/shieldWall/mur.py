"""Pose helper of animacje.shieldWall: intercept/oslona.py, then one branch of hip angles for the whole motion. The same thigh has
several sets of Euler angles; key by key the nearest one can end far from rest and the leg kicks out in `recover`. Here the
chain is chosen for all keys together, with rest at both ends. A key with "show": 1 / -1 rolls the blade flat to the player's camera."""
import math
import sys

sys.path.insert(0, "art/zespol/animacje/intercept")
import kin  # noqa: E402
import oslona  # noqa: E402
import ramiona  # noqa: E402
import taran  # noqa: E402


def foot(root, hip, bend, s):
    return kin.ankle({"root": root, s + "Hip": hip, s + "Knee": [bend]}, s)


def swing(a, b, s):
    (ra, ha, ka), (rb, hb, kb) = a, b
    c, p, q = 3e-6 * kin.d2(ha, hb), foot(*a, s), foot(*b, s)
    for u in (.25, .5, .75):
        m = [[x + (y - x) * u for x, y in zip(v, w)] for v, w in ((ra, rb), (ha, hb), ([ka], [kb]))]
        c += kin.d2(foot(m[0], m[1], m[2][0], s), [x + (y - x) * u for x, y in zip(p, q)])
    return c


def width(pose):
    """How much of the blade's width the player's camera sees (1 = its full flat, 0 = the edge)."""
    c = [a / math.hypot(*taran.CAMERA) for a in taran.CAMERA]
    m = kin.worlds(pose)["rWrist"]
    d, y = kin.ap(m, (0, 0, -1), 0), kin.ap(m, (0, 1, 0), 0)
    q = (c[1] * d[2] - c[2] * d[1], c[2] * d[0] - c[0] * d[2], c[0] * d[1] - c[1] * d[0])
    return abs(sum(a * b for a, b in zip(q, y))) / max(1e-6, math.hypot(*q))


def show(pose, grip, el, yaw, near, side):
    """The right arm again, the blade rolled about its own line until the camera sees its flat; close to the angles `near`;
    the wrist bends to one side only (`side` 1 / -1), so the blade never rolls over between two keys."""
    d, f = kin.direction(el, yaw), kin.chain(pose, ["rShoulder", "rElbow", "rWrist"])

    def put(x):
        return {**pose, "rShoulder": x[:3], "rElbow": [x[3], 0, 0], "rWrist": [x[4], 0, x[5]]}

    def cost(x):
        m = f([x[:3], [x[3]], [x[4], 0, x[5]]])
        return (2 * kin.d2(kin.ap(m, (.96, -.16, -.01)), grip) + 2 * kin.d2(kin.ap(m, (0, 0, -1), 0), d)
                + .3 * max(0, .98 - width(put(x))) + 4e-6 * kin.d2(x, near))

    lim = taran.LIM[:5] + [(0, 60) if side > 0 else (-60, 0)]
    x, _ = min((kin.descend(cost, [max(a, min(b, float(v))) for v, (a, b) in zip(st, lim)], lim, (16, 4, 1, .3)) for st in
                [near] + [c[1] for c in taran.candidates(pose, "r", grip, (0, 0, -1), d, taran.facing(d))[:4]]), key=lambda r: r[1])
    pose.update({j: list(v) for j, v in put(x).items() if j in ("rShoulder", "rElbow", "rWrist")})
    e, a = kin.aim(pose)[1:]
    print(f"  show: hand off {math.dist(kin.grip(pose), grip):.2f} aim {e:.0f}/{a:.0f} width {width(pose):.2f} {[round(v) for v in x]}")
    return x


def solve(keys, tie=1.0):
    wish = [(sp["arm"], sp.get("show")) for *_, sp in keys]
    keys = oslona.solve([(t, n, e, {k: v for k, v in sp.items() if k != "show"}) for t, n, e, sp in keys], tie)
    near = None
    for (arm, on), (*_, sp) in zip(wish, keys):
        p = sp["pose"]
        if on:
            near = show(p, *arm, near or [*p["rShoulder"], p["rElbow"][0], p["rWrist"][0], p["rWrist"][2]], on)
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
