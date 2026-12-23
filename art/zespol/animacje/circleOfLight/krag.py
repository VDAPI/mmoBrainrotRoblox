"""Arms and legs of Circle of Light. One set of keys serves every Cleric weapon, because the mace and the holy staff share the
"smash" family: the weapon hand is solved for BOTH mounts at once. `aim` = where a mace / scepter points (elevation, yaw), `roll` =
how far the staff leans round that line (0 = as upright as the aim lets it be, + = its head to the character's front when the aim is to
the right). Every target is given in the frame that turns with the hips, so a full turn solves like a standing pose.
Per key many arm solutions are searched, then the chain whose sampled in-betweens stay smooth and clear of the body wins."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../tools/anim/film"))
import kin  # noqa: E402

LIM = [(-60, 175), (-80, 80), (-100, 100), (4, 140), (-59, 58), (-45, 45), (-56, 56)]
REST = {"r": [12, 0, 8, 55, -27, 0, 0], "l": [0, 0, 0, 5, 0, 0, 0]}
JOINTS = ("Shoulder", "Elbow", "Wrist")
GROUND = -2.16
SOLE = -2.215  # the sole of a standing foot


def unit(v):
    n = math.sqrt(sum(a * a for a in v)) or 1
    return [a / n for a in v]


def staff_dir(el, yaw, roll):
    f = kin.direction(el, yaw)
    u = unit([(1 if i == 1 else 0) - f[1] * f[i] for i in range(3)])
    s = [f[1] * u[2] - f[2] * u[1], f[2] * u[0] - f[0] * u[2], f[0] * u[1] - f[1] * u[0]]
    c, k = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    return [u[i] * c - s[i] * k for i in range(3)]


def split(a):
    return a[:3], [a[3], 0, 0], [a[4], a[5], a[6]]


def put(pose, s, a):
    return dict(pose, **dict(zip((s + j for j in JOINTS), split(list(a)))))


def inv(m, p):
    q = [p[i] - m[i][3] for i in range(3)]
    return [sum(m[i][k] * q[i] for i in range(3)) for k in range(3)]


def depth(p, s, kinds=("mace", "staff")):
    """{part of the weapon arm: how deep it sinks into the body or the ground (sum over sample points)}."""
    w = kin.worlds(p)
    k = kin.side_x(s)
    h = w[s + "Wrist"]
    g = kin.ap(h, (.96 * k, -.16, -.01))
    pts = {"arm": [(kin.ap(h, (.96 * k, 0, 0)), .08), (kin.ap(w[s + "Elbow"], (.96 * k, .4, 0)), .08),
                   (kin.ap(w[s + "Elbow"], (.96 * k, .8, 0)), .1)]}
    if s == "r":
        f, u = kin.ap(h, (0, 0, -1), 0), kin.ap(h, (0, 1, 0), 0)
        if "mace" in kinds:
            pts["mace"] = [([g[i] + f[i] * (.1 + 1.75 * n / 8) for i in range(3)], .1 if n < 7 else .3) for n in range(9)]
        if "staff" in kinds:
            pts["staff"] = [([g[i] + u[i] * (-2.2 + 5.2 * n / 18) for i in range(3)], .1) for n in range(19)]
    out = {}
    for name, li in pts.items():
        pen = 0
        for q, m in li:
            pen += max(0, .66 + m - math.dist(inv(w["neck"], q), (0, 2.45, 0)))
            t = inv(w["waist"], q)
            pen += max(0, min(.7 + m - abs(t[0]), .38 + m - abs(t[2]), .75 - abs(t[1] - 1.05)))
            t = inv(w["root"], q)
            pen += max(0, min(.6 + m - abs(t[0]), .38 + m - abs(t[2]), .4 - abs(t[1] - .1)))
            for leg in "rl":
                for j, a, b in (("Hip", -1.02, 0), ("Knee", -1.95, -1.02)):
                    v = inv(w[leg + j], q)
                    if a < v[1] < b:
                        pen += max(0, .24 + m / 2 - math.hypot(v[0] - kin.side_x(leg) * .34, v[2]))
            pen += 2 * max(0, GROUND - q[1])
        out[name] = pen
    return out


def clip(p, s):
    return sum(depth(p, s).values())


def leg(pose, s, target, hy):
    f = kin.chain(pose, [s + "Hip", s + "Knee"])
    hz = 4 * kin.side_x(s)

    def cost(p):
        return kin.d2(kin.ap(f([[p[0], hy, p[1]], [p[2]]]), (.34 * kin.side_x(s), -1.95, 0)), target) + 1e-5 * (p[1] - hz) ** 2

    x, _ = min((kin.descend(cost, st, [(-60, 120), (-70, 70), (0, 120)], (8, 4, 2, 1, .5, .25))
                for st in ([20, hz, 40], [-20, hz, 40], [40, hz, 80], [0, hz, 20], [10, 60 * kin.side_x(s), 5])), key=lambda r: r[1])
    pose[s + "Hip"], pose[s + "Knee"] = [x[0], hy, x[1]], [x[2]]
    return math.dist(kin.ankle(pose, s), target)


def sole(pose, s):
    """Height of the sole's lowest corner (toes and heel, both edges)."""
    m = kin.worlds(pose)[s + "Knee"]
    return min(kin.ap(m, (.34 * kin.side_x(s) + dx, -2.22, z))[1] for z in (-.6, .3) for dx in (-.24, .24))


def ball(pose, s, spot, hy):
    """The leg that stands on the ball of its foot (toes on `spot` = (x, z), the heel as the shin leaves it): the point of a turn."""
    f = kin.chain(pose, [s + "Hip", s + "Knee"])
    k = kin.side_x(s)

    def cost(p):
        m = f([[p[0], hy, p[1]], [p[2]]])
        low = min(kin.ap(m, (.34 * k + dx, -2.22, z))[1] for z in (-.6, .3) for dx in (-.24, .24))
        at = kin.ap(m, (.34 * k, -2.22, -.4))
        return (at[0] - spot[0]) ** 2 + (at[2] - spot[1]) ** 2 + 4 * (low - SOLE) ** 2 + 1e-5 * (p[1] - 4 * k) ** 2

    x, _ = min((kin.descend(cost, st, [(-60, 120), (-70, 70), (0, 120)], (8, 4, 2, 1, .5, .25))
                for st in ([30, 4 * k, 60], [60, 4 * k, 100], [60, -20 * k, 90], [20, 20 * k, 80])), key=lambda r: r[1])
    pose[s + "Hip"], pose[s + "Knee"] = [x[0], hy, x[1]], [x[2]]
    at = kin.ap(kin.worlds(pose)[s + "Knee"], (.34 * k, -2.22, -.4))
    print(f"  {s} on its ball: misses by {math.hypot(at[0] - spot[0], at[2] - spot[1]):.2f}, sole {sole(pose, s) - SOLE:+.2f}, knee {x[2]:.0f}")


def cands(pose, s, sp, n, keep):
    f = kin.chain(pose, [s + j for j in JOINTS])
    k = kin.side_x(s)
    if s == "r":
        spot, axes = sp["grip"], [((0, 0, -1), kin.direction(*sp["aim"]), 1.2), ((0, 1, 0), staff_dir(*sp["aim"], sp.get("roll", 0)), .5)]
    else:
        spot, axes = sp["off"], [((1, 0, 0), unit(sp["palm"]), .12)]

    def cost(p):
        m = f(split(p))
        c = 2 * kin.d2(kin.ap(m, (.96 * k, -.16, -.01)), spot) + 6e-6 * (p[4] ** 2 + p[5] ** 2 + p[6] ** 2)
        return c + sum(w * kin.d2(kin.ap(m, a, 0), d) for a, d, w in axes)

    out = []
    for i in range(n):
        if i % 2:
            x0 = [max(a, min(b, v + random.uniform(-30, 30))) for v, (a, b) in zip(REST[s], LIM)]
        else:
            x0 = [random.uniform(-50, 170), random.uniform(-70, 70), random.uniform(-80, 80), random.uniform(5, 120)] + [
                random.uniform(-35, 35) for _ in range(3)]
        x, c = kin.descend(cost, x0, LIM, (16, 8, 4, 2, 1))
        out.append((8 * c + 3 * clip(put(pose, s, x), s), x))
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


def path(poses, s, lists):
    k = kin.side_x(s)
    axes = [((0, 0, -1), .5), ((0, 1, 0), .4)] if s == "r" else [((1, 0, 0), .1)]

    def trans(p, q):
        wp, wq = kin.worlds(p), kin.worlds(q)
        ga, gb = (kin.ap(w[s + "Wrist"], (.96 * k, -.16, -.01)) for w in (wp, wq))
        c = 0
        for u in (.25, .5, .75):
            m = {j: [x + (y - x) * u for x, y in zip(p[j], q[j])] for j in q}
            w = kin.worlds(m)
            c += .8 * kin.d2(kin.ap(w[s + "Wrist"], (.96 * k, -.16, -.01)), arc(ga, gb, u)) + 4 * clip(m, s)
            for a, wt in axes:
                e = unit([x + (y - x) * u for x, y in zip(kin.ap(wp[s + "Wrist"], a, 0), kin.ap(wq[s + "Wrist"], a, 0))])
                c += wt * kin.d2(kin.ap(w[s + "Wrist"], a, 0), e)
        return c + 2e-5 * sum(kin.d2(p[s + j], q[s + j]) for j in JOINTS)

    start = put({j: [0] * len(v) for j, v in poses[0].items()}, s, REST[s])
    full = [[(c, put(po, s, x), x) for c, x in li] for po, li in zip(poses, lists)]
    best = [(c + .5 * trans(start, p), [i]) for i, (c, p, _) in enumerate(full[0])]
    for n in range(1, len(full)):
        best = [min((b + c + trans(full[n - 1][pa[-1]][1], p), pa + [i]) for b, pa in best)
                for i, (c, p, _) in enumerate(full[n])]
    tot, pa = min((b + .5 * trans(full[-1][pa[-1]][1], start), pa) for b, pa in best)
    print(f"  {s} arm: path {tot:.2f}, keys", [round(full[n][i][0], 2) for n, i in enumerate(pa)])
    return [full[n][i][2] for n, i in enumerate(pa)]


def solve(keys, n=120, keep=26):
    """keys: (t, name, ease, spec), spec: yaw, tilt (pitch, roll), lift, waist, neck or look, grip, aim, roll, off, palm (normal of the
    left palm), rAnk, lAnk, all in the hips' yaw frame; "reach": (length, elevation, yaw) of the left hand from its shoulder instead of "off"; "stand": the feet named there have world targets; "turnout": (r, l) hip yaw;
    "flat": the feet named there stand with the sole on the ground (the target's height is only a start);
    "ball": the feet that stand on the ball, their toes at the target's x, z."""
    random.seed(7)
    keys = [(t, name, ease, dict(sp)) for t, name, ease, sp in keys]
    poses, right, left = [], [], []
    for t, name, _, sp in keys:
        yaw = sp.get("yaw", 0)
        pose = {"root": [sp["tilt"][0], 0, sp["tilt"][1], sp["lift"]], "waist": list(sp["waist"])}
        near = yaw - 360 * round(yaw / 360)
        if "look" in sp:
            pose["neck"] = kin.neck_to(dict(pose, root=[sp["tilt"][0], near, sp["tilt"][1], 0]), sp["look"])
        else:
            pose["neck"] = list(sp["neck"])
        for i, s in enumerate("rl"):
            tg, hy = sp[s + "Ank"], sp.get("turnout", (0, 0))[i]
            if s in sp.get("ball", ""):
                ball(pose, s, (tg[0], tg[2]), hy)
                continue
            if s in sp.get("stand", ""):
                a = math.radians(-yaw)
                tg = (tg[0] * math.cos(a) + tg[2] * math.sin(a), tg[1], -tg[0] * math.sin(a) + tg[2] * math.cos(a))
                hy = max(-45, min(45, hy - near * .8))
            e = leg(pose, s, tg, hy)
            if s in sp.get("flat", ""):  # body B has no ankle: the foot tilts with the shin, so the ankle goes up until the sole's
                for _ in range(6):  # lowest edge is on the ground
                    tg = (tg[0], tg[1] + SOLE - sole(pose, s), tg[2])
                    e = leg(pose, s, tg, hy)
                print(f"  {t} {s} ankle {tg[1]:.2f}, sole {sole(pose, s) - SOLE:+.2f}")
            if e > .06:
                print(f"  !! {t} {name}: {s} foot misses by {e:.2f}")
        if "reach" in sp:  # the left hand as (length, elevation, yaw) from its shoulder
            far, el, yw = sp["reach"]
            at = kin.ap(kin.worlds(pose)["waist"], kin.P["lShoulder"])
            sp["off"] = [a + far * b for a, b in zip(at, kin.direction(el, yw))]
        poses.append(pose)
        right.append(cands(pose, "r", sp, n, keep))
        left.append(cands(pose, "l", sp, n // 2, keep))
    r, li = path(poses, "r", right), path(poses, "l", left)
    out = []
    for (t, name, ease, sp), pose, a, b in zip(keys, poses, r, li):
        pose = put(put(pose, "r", a), "l", b)
        miss = math.dist(kin.grip(pose, "r"), sp["grip"]), math.dist(kin.grip(pose, "l"), sp["off"])
        w = kin.worlds(pose)["rWrist"]
        off = [math.degrees(math.acos(max(-1, min(1, sum(x * y for x, y in zip(kin.ap(w, ax, 0), d))))))
               for ax, d in (((0, 0, -1), kin.direction(*sp["aim"])), ((0, 1, 0), staff_dir(*sp["aim"], sp.get("roll", 0))))]
        bad = {k: round(v, 2) for s in "rl" for k, v in ((s + " " + a, b) for a, b in depth(pose, s).items()) if v > .02}
        print(f"  {t:.2f} R {[round(v) for v in a]} L {[round(v) for v in b]} miss {miss[0]:.2f} {miss[1]:.2f} aim off mace {off[0]:.0f} staff {off[1]:.0f}", bad or "")
        pose["root"][1] = sp.get("yaw", 0)
        out.append((t, name, ease, {"pose": pose, "look": None}))
    return out
