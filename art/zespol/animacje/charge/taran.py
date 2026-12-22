"""Pose helpers of animacje.charge: a body that leans at the target while it is turned sideways, a shield that faces the
target, a weapon arm (and the second hand on the grip) solved for all keys together, so nothing takes the long way round or lies
down between two keys. solve_keys(KEYS, mode) fills the angles into every key's pose; kin.py then solves legs and neck.

Key spec: "root": (lean, yaw, lift)     degrees the hips lean at the target, turned left (+) / right (-), studs
          "chest": (lean, yaw)          the chest's own, in the world
          "arm": (grip, elevation, yaw) the weapon hand
          "flat": True                  the blade turned so the player's camera (behind, above) sees its flat, not its edge
          "shield": (grip, elevation, yaw)  the left grip and where the shield's face looks (mode "shield")
          mode "two": the left hand on the weapon, `back` studs behind the right one, or free at "left": (x, y, z)."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools/anim/film"))
import kin  # noqa: E402
import numpy as np  # noqa: E402

CAMERA = (.42, -.48, -.75)  # the player's camera looks this way (render.py "gra")
LIM = [(-90, 180), (-90, 90), (-120, 120), (0, 140), (-60, 60), (-60, 60)]


def _rot(lean, yaw):
    a, b = math.radians(-lean), math.radians(yaw)
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    return [[cb, 0, sb], [sa * sb, ca, -sa * cb], [-ca * sb, sa, ca * cb]]


def _yxz(r):
    return [math.degrees(v) for v in (math.asin(max(-1, min(1, -r[1][2]))), math.atan2(r[0][2], r[2][2]),
                                      math.atan2(r[1][0], r[1][1]))]


def body(root, chest):
    hips, top = _rot(*root[:2]), _rot(*chest)
    waist = [[sum(hips[k][i] * top[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return {"root": _yxz(hips) + [root[2]], "waist": _yxz(waist)}


OFF = {"r": (.96, -.16, -.01), "l": (-.96, -.16, -.01)}


def candidates(pose, s, target, axis, want, flat, extra=()):
    """Every way (elbow in, out, high, low) the arm reaches the target: [(cost, six angles)], damped least squares."""
    k = 1 if s == "r" else -1
    f = kin.chain(pose, [s + "Shoulder", s + "Elbow", s + "Wrist"])
    lo, hi = (np.array(v, float) for v in zip(*LIM))
    w = (1.2 if axis[2] == 0 else 1.3) if want else 0

    def res(p):
        m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
        r = [a - b for a, b in zip(kin.ap(m, OFF[s]), target)]
        if want:
            r += [w * (a - b) for a, b in zip(kin.ap(m, axis, 0), want)]
        if flat:
            x = kin.ap(m, (1, 0, 0), 0)
            c = sum(a * b for a, b in zip(x, flat))
            r += [.18 * (a - (1 if c >= 0 else -1) * b) for a, b in zip(x, flat)]
        return np.array(r + [.002 * p[5], .001 * p[1], .003 * max(0, p[3] - 115), .001 * p[4]])

    starts = [[90, 0, 0, 30, -30, 0], [40, 20 * k, -30 * k, 20, -40, 0], [70, 30 * k, -30 * k, 50, -30, 0],
              [60, 0, 50 * k, 60, 0, 0], [40, 30 * k, -20 * k, 90, -30, 0], [-30, 0, 20 * k, 40, 0, 0],
              [-30, -40 * k, 20 * k, 80, 20, 0], [70, 0, 0, 100, 0, 0], [60, 60 * k, -60 * k, 70, 0, 0],
              [30, -60 * k, 60 * k, 70, 0, 0], [110, 0, 60 * k, 80, 20, 0], *extra]
    out = []
    for st in starts:
        x = np.clip(np.array(st, float), lo, hi)
        r, damp = res(x), 1e-4
        for _ in range(60):
            jac = np.array([(res(x + h) - r) / .05 for h in np.eye(6) * .05]).T
            step = np.linalg.solve(jac.T @ jac + damp * np.eye(6), -jac.T @ r)
            y = np.clip(x + np.clip(step, -25, 25), lo, hi)
            q = res(y)
            if q @ q < r @ r - 1e-10:
                x, r, damp = y, q, max(damp * .3, 1e-8)
            else:
                damp *= 6
                if damp > 10:
                    break
        if not any(np.abs(x - o[1]).max() < 4 for o in out):
            out.append((float(r @ r), x))
    return sorted(out, key=lambda o: o[0])[:8]


def facing(d):
    # the blade's thin side is the hand's X axis (Data/WeaponLooks: width up the hand), so X looks at the camera
    v = np.array(CAMERA, float) - np.dot(CAMERA, d) * np.array(d, float) / np.dot(d, d)
    return [float(a) for a in v / np.linalg.norm(v)]


def put(pose, s, x):
    pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = list(x[:3]), [x[3], 0, 0], [x[4], 0, x[5]]


def between(a, b, s, x, y, axis, aimed):
    """What the hand does between two keys (the game mixes joint angles): off the straight way, turned off the way."""
    def hand(u):
        p = {j: [m + (n - m) * u for m, n in zip(a[j], b[j])] for j in ("root", "waist")}
        put(p, s, x + (y - x) * u)
        m = kin.worlds(p)[s + "Wrist"]
        return np.array(kin.ap(m, OFF[s])), np.array(kin.ap(m, axis, 0))

    (ga, da), (gb, db) = hand(0), hand(1)
    c = 2e-6 * float((y - x) @ (y - x))
    for u in (.25, .5, .75):
        g, d = hand(u)
        e = da + (db - da) * u
        e /= max(1e-3, np.linalg.norm(e))
        c += .3 * float((g - ga - (gb - ga) * u) @ (g - ga - (gb - ga) * u))
        c += .15 * float((d - e) @ (d - e)) * aimed
    return c


def path(poses, s, goals, axis, tie):
    """One arm through all keys: of every key's candidates the chain that hits the targets and moves straight."""
    cand = [candidates(p, s, *g) for p, g in zip(poses, goals)]
    for i in list(range(1, len(poses))) + list(range(len(poses) - 2, -1, -1)):  # the neighbours' ways, tried here too
        for j in (i - 1, i + 1):
            if 0 <= j < len(poses):
                seen = [c[1] for c in cand[i]]
                cand[i] += [c for c in candidates(poses[i], s, *goals[i], [c[1] for c in cand[j][:4]])
                            if not any(np.abs(c[1] - o).max() < 4 for o in seen)]
    best = [[(c, None) for c, _ in cand[0]]]
    for i in range(1, len(poses)):
        row = []
        for c, y in cand[i]:
            row.append(min((best[-1][j][0] + c + tie * between(poses[i - 1], poses[i], s, x, y, axis,
                                                                1 if goals[i][2] else 0), j)
                           for j, (_, x) in enumerate(cand[i - 1])))
            row[-1] = (row[-1][0], row[-1][1])
        best.append(row)
    k = min(range(len(best[-1])), key=lambda j: best[-1][j][0])
    for i in range(len(poses) - 1, -1, -1):
        put(poses[i], s, cand[i][k][1])
        k = best[i][k][1]


def solve_keys(keys, mode, back=0.38, tie=1.0):
    keys = [(t, n, e, dict(sp)) for t, n, e, sp in keys]
    poses = [body(sp.pop("root"), sp.pop("chest")) for _, _, _, sp in keys]
    arms, shields = [sp.pop("arm") for *_, sp in keys], [sp.pop("shield", None) for *_, sp in keys]
    free = [sp.pop("left", None) for *_, sp in keys]
    flats = [sp.pop("flat", None) for *_, sp in keys]
    flats = [f and facing(kin.direction(el, yaw)) for f, (_, el, yaw) in zip(flats, arms)]
    path(poses, "r", [(g, (0, 0, -1), kin.direction(el, yaw), v) for (g, el, yaw), v in zip(arms, flats)],
         (0, 0, -1), tie)
    goals = []
    for pose, sh, left in zip(poses, shields, free):
        d, at = kin.aim(pose, "r")[0], kin.grip(pose, "r")
        if mode == "two":
            goals.append((left or [at[i] - back * d[i] for i in range(3)], (0, 0, -1), None, None))
        else:
            goals.append((sh[0], (-1, 0, 0), kin.direction(*sh[1:]), None))
    path(poses, "l", goals, goals[0][1], tie)
    for (t, _, _, sp), pose, (g, el, yaw), goal in zip(keys, poses, arms, goals):
        def off(v, want):
            return math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(v, want))))))
        e, m = kin.d2(kin.grip(pose, "r"), g) ** .5, kin.d2(kin.grip(pose, "l"), goal[0]) ** .5
        bad = off(kin.aim(pose, "r")[0], kin.direction(el, yaw))
        turn = off(kin.ap(kin.worlds(pose)["lWrist"], (-1, 0, 0), 0), goal[2]) if goal[2] else 0
        if e > .12 or m > .1 or bad > 8 or turn > 20:
            print(f"  .. {mode} {t:.2f} right hand {e:.2f} off, aim {bad:.0f} deg off, left hand {m:.2f} off, "
                  f"shield {turn:.0f} deg off")
        sp["pose"] = {j: [float(a) for a in v] for j, v in pose.items()}
    return keys
