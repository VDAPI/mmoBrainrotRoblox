"""Hailstorm: elementalVortex/wir.py's solver (arms and legs of every key, cleanest path between them) with short specs.

key(t, name, ease, ...): `grip`, `aim` = the weapon hand; `off` = the left hand's grip point, or a number: its distance along
the weapon from the right hand (both hands on the shaft); `feet` = (right, left) ankles, both in the world."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../elementalVortex"))
import wir  # noqa: E402
from wir import kin  # noqa: E402


def key(t, name, ease, grip, aim, off, feet, yaw=0, lift=0.0, tilt=(0, 0), waist=(0, 0, 0), look=(0, 0)):
    if not isinstance(off, tuple):
        d = kin.direction(*aim)
        off = tuple(g + q * off for g, q in zip(grip, d))
    neck = kin.neck_to({"root": [tilt[0], yaw, tilt[1], 0], "waist": list(waist)}, look)
    return (t, name, ease, dict(yaw=yaw, lift=lift, tilt=tilt, waist=waist, grip=grip, aim=aim, off=off, rAnk=feet[0],
                                lAnk=feet[1], stand="rl", neck=neck))


def solve(keys, mode, n=160, keep=36):
    return wir.solve(keys, mode, n=n, keep=keep)


def settle(keys, mode, start, hold=4e-5, tries=80, ends=False, seed=None,
           between=()):
    """The weapon arm again, spreading from key `start` (index) to both ends: each key begins at its neighbour's angles and
    may only leave them for a reason, so the weapon never flips between two ways of holding it. `keys` from solve()'s output
    keep their other joints; `targets` are read from the specs `solve` was given. ends = also keep the weapon out of the
    body on the way from the rest grip to the first key and from the last one back;
    seed = the six arm angles the start key begins at (which of the two ways of holding the weapon);
    between = keys solved last, halfway between both neighbours (a wrist that must turn over does it in two steps)."""
    solved, specs = keys
    s, k = "r", 1
    done = {}

    def way(pose, u):
        return {j: [a * u for a in v] for j, v in pose.items()}

    def put(i, near, sides=()):
        pose = dict(solved[i][3]["pose"])
        yaw = specs[i][3]["yaw"]
        pose["root"] = [pose["root"][0], 0, pose["root"][2], pose["root"][3]]
        sp = specs[i][3]
        want = kin.direction(*sp["aim"])
        f = kin.chain(pose, ["rShoulder", "rElbow", "rWrist"])

        def cost(p):
            m = f(wir.split(p))
            c = 6 * kin.d2(kin.ap(m, (.96 * k, -.16, -.01)), sp["grip"]) + 9 * kin.d2(kin.ap(m, kin.AXIS[mode], 0), want)
            c += 4 * wir.clip(wir.put(pose, s, p), s, mode)
            if near:
                c += hold * kin.d2(p, near)
                half = [(a + b) / 2 for a, b in zip(p, near)]
                c += 3 * wir.clip(wir.put(pose, s, half), s, mode)
            for x in sides:
                half = wir.put(pose, s, [(a + b) / 2 for a, b in zip(p, x)])
                c += 4 * kin.d2(kin.aim(half, s, mode)[0], want) + 6 * wir.clip(half, s, mode)
            if ends and i in (0, len(solved) - 1):
                for u in (.3, .55, .8):
                    c += 2 * wir.clip(wir.put(way(pose, u), s, [a + (b - a) * u for a, b in zip(wir.REST[mode], p)]), s, mode)
            return c

        if near:
            starts = [near] + [list(solved[i][3]["pose"][s + "Shoulder"]) + [solved[i][3]["pose"][s + "Elbow"][0],
                               solved[i][3]["pose"][s + "Wrist"][0], solved[i][3]["pose"][s + "Wrist"][2]]]
            if ends and i in (0, len(solved) - 1):
                starts.append([max(a, min(b, v)) for v, (a, b) in zip(wir.REST[mode], wir.LIM)])
        else:
            starts = [c[1] for c in wir.cands(pose, s, sp["grip"], sp["aim"], mode, tries, 12, wir.REST[mode])]
        x, c = min((kin.descend(cost, list(st), wir.LIM, (12, 6, 3, 1.5, .75)) for st in starts), key=lambda r: r[1])
        out = wir.put(pose, s, x)
        el, y = kin.aim(out, s, mode)[1:]
        print(f"  settle {solved[i][0]:.3f} cost {c:.2f} grip {[round(v, 2) for v in kin.grip(out, s)]} aim {el:.0f} {y:.0f} "
              f"clip {wir.clip(out, s, mode):.2f} joints {[round(v) for v in x]}")
        out["root"] = list(solved[i][3]["pose"]["root"])
        done[i] = out
        return x

    found = {}
    first = found[start] = put(start, seed)
    for step, stop in ((-1, -1), (1, len(solved))):
        near = first
        for i in range(start + step, stop, step):
            near = found[i] = put(i, near)
    for i in between:
        put(i, [(a + b) / 2 for a, b in zip(found[i - 1], found[i + 1])], (found[i - 1], found[i + 1]))
    return [(t, n, e, dict(sp, pose=done[i])) for i, (t, n, e, sp) in enumerate(solved)]
