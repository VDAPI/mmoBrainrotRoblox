"""Both arms solved together on one hilt (cleave): kin.py solves the right arm first and the left hand then often
cannot reach the hilt when the blade lies behind the hip. Here the blade's aim and the left hand on the hilt are
strict, the grip point gives way; every key starts from the previous one, so the arms never flip between keys."""
import kin

BOTH = .38
LIM = [(-90, 180), (-90, 90), (-120, 120), (0, 150), (-60, 60), (-60, 60)]
SEED = [40, 20, 0, 40, -50, 0, 50, -20, 20, 60, 0, 0]


def arms(body, target, el, yaw, seed=None, keep=6e-6):
    """keep: how strongly the solution holds on to `seed` (higher near the rest grip, where the arms must hang easy)."""
    r = kin.chain(body, ["rShoulder", "rElbow", "rWrist"])
    l = kin.chain(body, ["lShoulder", "lElbow", "lWrist"])
    want = kin.direction(el, yaw)

    def cost(p):
        m = r([p[:3], [p[3]], [p[4], 0, p[5]]])
        n = l([p[6:9], [p[9]], [p[10], 0, p[11]]])
        g, d = kin.ap(m, (.96, -.16, -.01)), kin.ap(m, (0, 0, -1), 0)
        h = kin.ap(n, (-.96, -.16, -.01))
        c = .5 * kin.d2(g, target) + 4 * kin.d2(d, want) + 4 * kin.d2(h, [g[i] - BOTH * d[i] for i in range(3)])
        return c + (keep * kin.d2(p, seed) if seed else 1e-6 * sum(x * x for x in p))

    starts = [seed] if seed else [SEED, [60, 30, 0, 60, -40, 0, 60, 0, 10, 80, 0, 0], [20, 60, 0, 60, -40, 0, 20, 0, 0, 90, 0, 0]]
    x, _ = min((kin.descend(cost, list(st), LIM * 2, (16, 8, 4, 2, 1, .5, .25)) for st in starts), key=lambda q: q[1])
    return x


def keys(raw, hit):
    """raw: (t, name, ease, body pose, (target, el, yaw[, seed, keep]) or None, right ankle, left ankle); solved from the
    hit outwards, each key from its neighbour unless it brings its own seed."""
    sol = {}
    at = next(i for i, k in enumerate(raw) if k[0] == hit)
    for order in (range(at, len(raw)), range(at - 1, -1, -1)):
        for i in order:
            if raw[i][4]:
                near = sol.get(i - 1) if i > at else sol.get(i + 1)
                a = raw[i][4]
                sol[i] = arms(raw[i][3], *a[:3], *(a[3:] or (near,)))
    out = []
    for i, (t, name, ease, body, arm, r, l) in enumerate(raw):
        pose = dict(body)
        if arm:
            x = sol[i]
            pose.update(rShoulder=x[:3], rElbow=[x[3], 0, 0], rWrist=[x[4], 0, x[5]],
                        lShoulder=x[6:9], lElbow=[x[9], 0, 0], lWrist=[x[10], 0, x[11]])
        out.append((t, name, ease, {"pose": pose, "rAnk": r, "lAnk": l}))
    return out
