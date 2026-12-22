"""Pose helpers of animacje.charge: a body that leans at the target while it is turned sideways, a shield that faces the
target, a weapon arm (and the second hand on the grip) that follows on from the key before, so nothing takes the long way
round between two keys. solve_keys(KEYS, mode) fills the angles into every key's pose; kin.py then solves legs and neck.

Key spec: "root": (lean, yaw, lift)     degrees the hips lean at the target, turned left (+) / right (-), studs
          "chest": (lean, yaw)          the chest's own, in the world
          "arm": (grip, elevation, yaw) the weapon hand
          "shield": (grip, elevation, yaw)  the left grip and where the shield's face looks (mode "shield")
          mode "two": the left hand on the weapon, `back` studs behind the right one."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools/anim/film"))
import kin  # noqa: E402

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


def arm(pose, s, target, axis, want, prev, near=6e-6):
    k = 1 if s == "r" else -1
    f = kin.chain(pose, [s + "Shoulder", s + "Elbow", s + "Wrist"])

    def cost(p):
        m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
        c = kin.d2(kin.ap(m, (.96 * k, -.16, -.01)), target)
        if want:
            c += (1.5 if axis[2] else .5) * kin.d2(kin.ap(m, axis, 0), want)
        else:
            c += 2e-5 * (p[4] ** 2 + p[5] ** 2)
        return c + (near * kin.d2(p, prev) if prev else 0) + 3e-6 * (p[5] ** 2 + .3 * p[1] ** 2)

    starts = [[90, 0, 0, 30, -30, 0], [40, 20 * k, -30 * k, 20, -40, 0], [70, 30 * k, -30 * k, 50, -30, 0],
              [60, 0, 50 * k, 60, 0, 0], [40, 30 * k, -20 * k, 90, -30, 0], [-30, 0, 20 * k, 40, 0, 0],
              [-30, -40 * k, 20 * k, 80, 20, 0], [70, 0, 0, 100, 0, 0]]
    if prev:
        starts.append(prev)
    x, _ = min((kin.descend(cost, st, LIM) for st in starts), key=lambda r: r[1])
    pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = x[:3], [x[3], 0, 0], [x[4], 0, x[5]]
    return x


def solve_keys(keys, mode, back=0.38, near=6e-6):
    out, pr, pl = [], None, None
    for t, name, ease, sp in keys:
        sp = dict(sp)
        pose = body(sp.pop("root"), sp.pop("chest"))
        g, el, yaw = sp.pop("arm")
        pr = arm(pose, "r", g, (0, 0, -1), kin.direction(el, yaw), pr, near)
        sh = sp.pop("shield", None)
        d, at = kin.aim(pose, "r")[0], kin.grip(pose, "r")
        if mode == "two":
            goal, want, axis = [at[i] - back * d[i] for i in range(3)], None, (0, 0, -1)
        else:
            goal, want, axis = sh[0], kin.direction(*sh[1:]), (-1, 0, 0)
        pl = arm(pose, "l", goal, axis, want, pl, near)
        e, m = kin.d2(at, g) ** .5, kin.d2(kin.grip(pose, "l"), goal) ** .5
        _, ae, ay = kin.aim(pose, "r")
        bad = math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(d, kin.direction(el, yaw)))))))
        if e > .12 or m > .1 or bad > 8:
            print(f"  .. {mode} {t:.2f} right hand {e:.2f} off, aim {bad:.0f} deg off, left hand {m:.2f} off")
        if want:
            n = kin.ap(kin.worlds(pose)["lWrist"], (-1, 0, 0), 0)
            off = math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(n, want))))))
            if off > 20:
                print(f"  .. {mode} {t:.2f} shield face {off:.0f} deg off")
        sp["pose"] = pose
        out.append((t, name, ease, sp))
    return out
