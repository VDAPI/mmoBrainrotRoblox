"""Arms and legs of Elemental Vortex: every target is given in the frame that turns with the hips (root yaw), so a full
turn solves like a standing pose. Per key many arm solutions are searched; the chain of keys whose sampled in-betweens
keep the hand on its arc, the weapon steady and out of the body wins (dynamic programming)."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../tools/anim/film"))
import kin  # noqa: E402

LIM = [(-90, 180), (-90, 90), (-110, 110), (0, 140), (-60, 60), (-60, 60)]
LENGTH = {"forward": (.1, 1.45), "upright": (-2.15, 2.9)}
REST = {"forward": [12, 0, 8, 55, -27, 0], "upright": [8, 0, 10, 82, -80, 0]}  # Data/WeaponLooks.REST_POSES


def split(a):
    return a[:3], [a[3], 0, 0], [a[4], 0, a[5]]


def put(pose, s, a):
    return dict(pose, **dict(zip((s + "Shoulder", s + "Elbow", s + "Wrist"), split(list(a)))))


def inv(m, p):
    q = [p[i] - m[i][3] for i in range(3)]
    return [sum(m[i][k] * q[i] for i in range(3)) for k in range(3)]


def clip(p, s, mode):
    """How deep the weapon and the forearm of hand s sink into the head, the chest, the hips and the legs, and the ground."""
    w = kin.worlds(p)
    k = kin.side_x(s)
    pts = [(kin.ap(w[s + "Wrist"], (.96 * k, 0, 0)), .08), (kin.ap(w[s + "Elbow"], (.96 * k, .4, 0)), .08),
           (kin.ap(w[s + "Elbow"], (.96 * k, .8, 0)), .1)]
    if mode:
        d, g = kin.ap(w[s + "Wrist"], kin.AXIS[mode], 0), kin.ap(w[s + "Wrist"], (.96 * k, -.16, -.01))
        lo, hi = LENGTH[mode]
        pts += [([g[i] + d[i] * (lo + (hi - lo) * n / 14) for i in range(3)], .12) for n in range(15)]
    pen = 0
    for q, m in pts:
        pen += max(0, .68 + m - math.dist(inv(w["neck"], q), (0, 2.45, 0)))
        t = inv(w["waist"], q)
        pen += max(0, min(.72 + m - abs(t[0]), .4 + m - abs(t[2]), .75 - abs(t[1] - 1.05)))
        t = inv(w["root"], q)
        pen += max(0, min(.62 + m - abs(t[0]), .4 + m - abs(t[2]), .4 - abs(t[1] - .1)))
        for leg in "rl":
            for j, a, b in (("Hip", -1.02, 0), ("Knee", -1.95, -1.02)):
                v = inv(w[leg + j], q)
                if a < v[1] < b:
                    pen += max(0, .26 + m / 2 - math.hypot(v[0] - kin.side_x(leg) * .34, v[2]))
        pen += max(0, -2.15 - q[1])
    return pen


def leg(pose, s, target, hy):
    f = kin.chain(pose, [s + "Hip", s + "Knee"])
    hz = 4 * kin.side_x(s)

    def cost(p):
        return kin.d2(kin.ap(f([[p[0], hy, p[1]], [p[2]]]), (.34 * kin.side_x(s), -1.95, 0)), target) + 1e-5 * (p[1] - hz) ** 2

    x, _ = min((kin.descend(cost, st, [(-60, 120), (-60, 60), (0, 120)], (8, 4, 2, 1, .5, .25))
                for st in ([20, hz, 40], [-20, hz, 40], [40, hz, 80], [0, hz, 20])), key=lambda r: r[1])
    pose[s + "Hip"], pose[s + "Knee"] = [x[0], hy, x[1]], [x[2]]
    return math.dist(kin.ankle(pose, s), target)


def cands(pose, s, grip, aim, mode, n, keep, hint):
    f = kin.chain(pose, [s + "Shoulder", s + "Elbow", s + "Wrist"])
    k = kin.side_x(s)
    want = aim and kin.direction(*aim)
    lim = LIM if aim else LIM[:4] + [(-15, 25), (0, 0)]

    def cost(p):
        m = f(split(p))
        c = kin.d2(kin.ap(m, (.96 * k, -.16, -.01)), grip) + 2e-4 * max(0, abs(p[1]) - 60) ** 2
        return c + (1.2 * kin.d2(kin.ap(m, kin.AXIS[mode], 0), want) if want else 1e-6 * p[4] ** 2)

    out = []
    for i in range(n):
        x0 = [random.uniform(-50, 170), random.uniform(-70, 70), random.uniform(-80, 80), random.uniform(5, 110),
              random.uniform(-50, 30) if aim else 0, random.uniform(-40, 40) if aim else 0]
        if hint and i % 2:
            x0 = [max(a, min(b, v + random.uniform(-25, 25))) for v, (a, b) in zip(hint, lim)]
        x, c = kin.descend(cost, x0, lim, (16, 8, 4, 2, 1))
        out.append((8 * c + 3 * clip(put(pose, s, x), s, mode if aim else None), x))
    out.sort(key=lambda r: r[0])
    uniq = []
    for c, x in out:
        if all(kin.d2(x, y) > 60 for _, y in uniq):
            uniq.append((c, x))
    return uniq[:keep]


def arc(a, b, u):
    """Between two points round the body axis (a hand in a turn stays on its circle)."""
    ra, rb = math.hypot(a[0], a[2]), math.hypot(b[0], b[2])
    ta, tb = math.atan2(a[0], a[2]), math.atan2(b[0], b[2])
    d = (tb - ta + math.pi) % (2 * math.pi) - math.pi
    r, t = ra + (rb - ra) * u, ta + d * u
    return [r * math.sin(t), a[1] + (b[1] - a[1]) * u, r * math.cos(t)]


def path(poses, s, mode, lists, rest):
    aimed = mode if s == "r" else None

    def trans(p, q):
        wp, wq = kin.worlds(p), kin.worlds(q)
        k = kin.side_x(s)
        ga, gb = (kin.ap(w[s + "Wrist"], (.96 * k, -.16, -.01)) for w in (wp, wq))
        da, db = (kin.ap(w[s + "Wrist"], kin.AXIS[aimed or "upright"], 0) for w in (wp, wq))
        c = 0
        for u in (.25, .5, .75):
            m = {j: [x + (y - x) * u for x, y in zip(p[j], q[j])] for j in q}
            w = kin.worlds(m)
            c += (.4 if aimed else 1.5) * kin.d2(kin.ap(w[s + "Wrist"], (.96 * k, -.16, -.01)), arc(ga, gb, u)) + 4 * clip(m, s, aimed)
            if aimed:
                e = [x + (y - x) * u for x, y in zip(da, db)]
                n = math.sqrt(sum(x * x for x in e)) or 1
                c += .6 * kin.d2(kin.ap(w[s + "Wrist"], kin.AXIS[aimed], 0), [x / n for x in e])
        a, b = (p[s + j] for j in ("Shoulder", "Elbow")), (q[s + j] for j in ("Shoulder", "Elbow"))
        return c + 1e-5 * sum(kin.d2(x, y) for x, y in zip(a, b))

    zero = {j: [0] * len(v) for j, v in poses[0].items()}
    start = put(zero, s, rest)
    full = [[(c, put(po, s, x), x) for c, x in li] for po, li in zip(poses, lists)]
    best = [(c + trans(start, p), [i]) for i, (c, p, _) in enumerate(full[0])]
    for n in range(1, len(full)):
        best = [min((b + c + trans(full[n - 1][pa[-1]][1], p), pa + [i]) for b, pa in best)
                for i, (c, p, _) in enumerate(full[n])]
    tot, pa = min((b + trans(full[-1][pa[-1]][1], start), pa) for b, pa in best)
    print(f"  {s} arm: path {tot:.2f}, keys", [round(full[n][i][0], 2) for n, i in enumerate(pa)])
    return [full[n][i][2] for n, i in enumerate(pa)]


def solve(keys, mode, look=(0, 0), n=140, keep=30):
    """keys: (t, name, ease, spec), spec: yaw, tilt (pitch, roll), lift, waist, grip, aim (elevation, yaw), off, rAnk, lAnk,
    all in the hips' yaw frame; "stand": the feet named there have world targets; "turnout": (right, left) hip yaw."""
    random.seed(7)
    poses, L, R = [], [], []
    for t, name, _, sp in keys:
        yaw = sp["yaw"]
        pose = {"root": [sp["tilt"][0], 0, sp["tilt"][1], sp["lift"]], "waist": list(sp["waist"])}
        pose["neck"] = list(sp["neck"]) if "neck" in sp else [0, 0, 0]
        if look and "neck" not in sp:
            pose["neck"] = kin.neck_to(dict(pose, root=[sp["tilt"][0], yaw, sp["tilt"][1], 0]), look)
        near = yaw - 360 * round(yaw / 360)
        for i, s in enumerate("rl"):
            tg, hy = sp[s + "Ank"], sp.get("turnout", (0, 0))[i]
            if s in sp.get("stand", ""):
                a = math.radians(-yaw)
                tg = (tg[0] * math.cos(a) + tg[2] * math.sin(a), tg[1], -tg[0] * math.sin(a) + tg[2] * math.cos(a))
                hy = max(-45, min(45, -near * .8))
            e = leg(pose, s, tg, hy)
            if e > .06:
                print(f"  !! {t} {name}: {s} foot misses by {e:.2f}")
        poses.append(pose)
        R.append(cands(pose, "r", sp["grip"], sp["aim"], mode, n, keep, REST[mode]))
        L.append(cands(pose, "l", sp["off"], None, mode, n // 2, keep, [10, 0, -10, 20, 0, 0]))
    r, li = path(poses, "r", mode, R, REST[mode]), path(poses, "l", mode, L, [0] * 6)
    out = []
    for (t, name, ease, sp), pose, a, b in zip(keys, poses, r, li):
        pose = put(put(pose, "r", a), "l", b)
        miss = math.dist(kin.grip(pose, "r"), sp["grip"]), math.dist(kin.grip(pose, "l"), sp["off"])
        if max(miss) > .15:
            print(f"  !! {t} {name}: right misses {miss[0]:.2f}, left {miss[1]:.2f}")
        pose["root"][1] = sp["yaw"]
        out.append((t, name, ease, {"pose": pose, "look": None}))
    return out
