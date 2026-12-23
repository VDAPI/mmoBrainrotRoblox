"""Pose helper of animacje.shieldSweep: the shield is the weapon. Per key it takes where the MIDDLE of the shield is, where its face
looks and which way its long side stands, and solves the left arm for all keys together, so the shield neither lies down nor
spins between two keys. Body, right arm and candidate chain come from charge/taran.py.

Key spec: "root", "chest", "arm", "flat" as in taran.py
          "shield": ((x, y, z), elevation, yaw, (ux, uy, uz))   middle of the board, its face, its long side (towards the elbow)
clip(pose) says how deep the shield / the sword sits in the body (studs)."""
import math
import sys

sys.path.insert(0, "art/zespol/animacje/charge")
sys.path.insert(0, "tools/anim/film")
import kin  # noqa: E402
import numpy as np  # noqa: E402
import taran  # noqa: E402

LIM = [(-90, 180), (-120, 120), (-140, 140), (0, 145), (-55, 55), (-55, 55), (-55, 55)]
MID = (-.96 - .32, -.16 + .55, -.01)  # the board's middle in the left hand's rest frame (render.py, WeaponLooks.MOUNTS.shield)
STARTS = [[90, 0, 0, 30, -30, 0, 0], [40, -20, 30, 20, -40, 0, 0], [70, -30, 30, 50, -30, 0, 0], [60, 0, -50, 60, 0, 0, 0],
          [40, -30, 20, 90, -30, 0, 0], [-30, 0, -20, 40, 0, 0, 0], [70, 0, 0, 100, 0, 0, 0], [60, -60, 60, 70, 0, 0, 0],
          [30, 60, -60, 70, 0, 0, 0], [110, 0, -60, 80, 20, 0, 0], [100, -60, -60, 60, 0, 0, 0], [80, 60, -90, 60, 0, 0, 0],
          [60, -90, 0, 60, 0, 0, 0]]


def split(p):
    return [p[:3], [p[3]], [p[4], p[6], p[5]]]


def frame(goal):
    c, el, yaw, up = goal
    n = np.array(kin.direction(el, yaw))
    u = np.array(up, float) - np.dot(up, n) * n
    return np.array(c, float), n, u / np.linalg.norm(u)


def candidates(pose, goal, extra=()):
    f = kin.chain(pose, ["lShoulder", "lElbow", "lWrist"])
    c, n, u = frame(goal)
    lo, hi = (np.array(v, float) for v in zip(*LIM))

    def res(p):
        m = f(split(p))
        return np.concatenate([np.array(kin.ap(m, MID)) - c, .9 * (np.array(kin.ap(m, (-1, 0, 0), 0)) - n),
                               .5 * (np.array(kin.ap(m, (0, 1, 0), 0)) - u),
                               [.0015 * p[4], .0015 * p[5], .002 * p[6], .003 * max(0, p[3] - 115), .0004 * p[1]]])

    out = []
    for st in [*STARTS, *extra]:
        x = np.clip(np.array(st, float), lo, hi)
        r, damp = res(x), 1e-4
        for _ in range(60):
            jac = np.array([(res(x + h) - r) / .05 for h in np.eye(7) * .05]).T
            y = np.clip(x + np.clip(np.linalg.solve(jac.T @ jac + damp * np.eye(7), -jac.T @ r), -25, 25), lo, hi)
            q = res(y)
            if q @ q < r @ r - 1e-10:
                x, r, damp = y, q, max(damp * .3, 1e-8)
            else:
                damp *= 6
                if damp > 10:
                    break
        if not any(np.abs(x - o[1]).max() < 4 for o in out):
            out.append((float(r @ r), x))
    return sorted(out, key=lambda o: o[0])[:9]


def put(pose, x):
    a, b, c = split(list(x))
    pose["lShoulder"], pose["lElbow"], pose["lWrist"] = list(a), [b[0], 0, 0], list(c)


def between(a, b, x, y):
    def board(u):
        p = {j: [m + (n - m) * u for m, n in zip(a[j], b[j])] for j in ("root", "waist")}
        put(p, x + (y - x) * u)
        m = kin.worlds(p)["lWrist"]
        return [np.array(kin.ap(m, MID)), np.array(kin.ap(m, (-1, 0, 0), 0)), np.array(kin.ap(m, (0, 1, 0), 0))]

    p, q = board(0), board(1)
    c = 3e-6 * float((y - x) @ (y - x))
    for u in (.25, .5, .75):
        for w, g, s, e in zip((.3, .3, .15), board(u), p, q):
            d = s + (e - s) * u
            if w != .3 or g is not None and s is not p[0]:
                d = d / max(1e-3, np.linalg.norm(d))
            c += w * float((g - d) @ (g - d))
    return c


REST = {"root": [0, 0, 0, 0], "waist": [0, 0, 0]}


def shield_path(poses, goals, tie):
    cand = [candidates(p, g) for p, g in zip(poses, goals)]
    for i in list(range(1, len(poses))) + list(range(len(poses) - 2, -1, -1)):
        for j in (i - 1, i + 1):
            if 0 <= j < len(poses):
                seen = [c[1] for c in cand[i]]
                cand[i] += [c for c in candidates(poses[i], goals[i], [c[1] for c in cand[j][:4]])
                            if not any(np.abs(c[1] - o).max() < 4 for o in seen)]
    zero = np.zeros(7)  # the arm starts and ends hanging
    best = [[(c + tie * between(REST, poses[0], zero, x), None) for c, x in cand[0]]]
    for i in range(1, len(poses)):
        best.append([min((best[-1][j][0] + c + tie * between(poses[i - 1], poses[i], x, y), j)
                         for j, (_, x) in enumerate(cand[i - 1])) for c, y in cand[i]])
    k = min(range(len(best[-1])), key=lambda j: best[-1][j][0] + tie * between(poses[-1], REST, cand[-1][j][1], zero))
    for i in range(len(poses) - 1, -1, -1):
        put(poses[i], cand[i][k][1])
        k = best[i][k][1]


def solve_keys(keys, tie=1.0):
    keys = [(t, n, e, dict(sp)) for t, n, e, sp in keys]
    poses = [taran.body(sp.pop("root"), sp.pop("chest")) for *_, sp in keys]
    arms, shields = [sp.pop("arm") for *_, sp in keys], [sp.pop("shield") for *_, sp in keys]
    flats = [sp.pop("flat", None) for *_, sp in keys]
    taran.path(poses, "r", [(g, (0, 0, -1), kin.direction(el, yaw), f and taran.facing(kin.direction(el, yaw)))
                            for (g, el, yaw), f in zip(arms, flats)], (0, 0, -1), tie)
    shield_path(poses, shields, tie)
    for (t, _, _, sp), pose, arm, goal in zip(keys, poses, arms, shields):
        m = kin.worlds(pose)["lWrist"]
        c, n, u = frame(goal)

        def off(v, w):
            return math.degrees(math.acos(max(-1, min(1, float(np.dot(v, w))))))
        print(f"  {t:.3f} hand off {math.dist(kin.grip(pose, 'r'), arm[0]):.2f} aim {off(kin.aim(pose, 'r')[0], kin.direction(*arm[1:])):3.0f}"
              f" | shield off {math.dist(kin.ap(m, MID), c):.2f} face {off(kin.ap(m, (-1, 0, 0), 0), n):3.0f}"
              f" long {off(kin.ap(m, (0, 1, 0), 0), u):3.0f} | clip {clip(pose)}")
        sp["pose"] = {j: [float(a) for a in v] for j, v in pose.items()}
    return keys


# body boxes at rest: bone -> (low, high)
BOX = {"chest": ("waist", (-.68, .45, -.36), (.68, 1.7, .36)), "head": ("neck", (-.5, 1.95, -.5), (.5, 2.9, .5)),
       "hips": ("root", (-.6, -.3, -.34), (.6, .45, .34)), "rThigh": ("rHip", (.1, -1.0, -.25), (.58, -.1, .25)),
       "lThigh": ("lHip", (-.58, -1.0, -.25), (-.1, -.1, .25)), "rShin": ("rKnee", (.12, -2.0, -.2), (.56, -1.0, .2)),
       "lShin": ("lKnee", (-.56, -2.0, -.2), (-.12, -1.0, .2)), "rArm": ("rElbow", (.8, .0, -.15), (1.12, .8, .15))}


def clip(pose):
    w = kin.worlds(pose)
    l, r = w["lWrist"], w["rWrist"]
    pts = {"shield": [kin.ap(l, (MID[0] + .02, MID[1] + a * .95, MID[2] + b * .75)) for a in np.linspace(-1, 1, 9)
                      for b in np.linspace(-1, 1, 7)],
           "sword": [kin.ap(r, (.96, -.16, -.01 - d)) for d in np.linspace(.3, 3.4, 18)]}
    out = {}
    for name, ps in pts.items():
        for part, (bone, lo, hi) in BOX.items():
            if part == "rArm" and name == "sword":
                continue
            m = np.array(w.get(bone) or w["waist" if bone == "neck" else "root"])
            q = (np.array(ps) - m[:, 3]) @ m[:, :3]
            v = float(np.minimum(q - lo, np.array(hi) - q).min(axis=1).max())
            if v > .04:
                out[f"{name}>{part}"] = round(v, 2)
        low = min(p[1] for p in ps)
        if low < -2.2:
            out[name + ">ground"] = round(-2.2 - low, 2)
    return out
