"""Both arms on one grip, solved key after key (animacje.brutalStrike): kin.py's solver picks every key on its own, so
between two keys the arms may take different ways round and the second hand leaves the grip. Here each key starts from
the key before it and pays for turning away from it. hold(KEYS) fills the arm angles into every key's pose."""
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "tools/anim/film"))
import kin  # noqa: E402

LIM = [(-60, 180), (-90, 90), (-120, 120), (0, 140), (-60, 60), (-60, 60)]
BACK = 0.38


def _arm(pose, s, target, want, prev, near):
    k = 1 if s == "r" else -1
    f = kin.chain(pose, [s + "Shoulder", s + "Elbow", s + "Wrist"])

    def cost(p):
        m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
        c = kin.d2(kin.ap(m, (.96 * k, -.16, -.01)), target)
        if want:
            c += 1.5 * kin.d2(kin.ap(m, (0, 0, -1), 0), want)
        else:
            c += 2e-5 * (p[4] ** 2 + p[5] ** 2)
        return c + (near * kin.d2(p, prev) if prev else 0) + 3e-6 * (p[5] ** 2 + .3 * p[1] ** 2)

    starts = [[90, 0, 0, 30, -30, 0], [140, 0, 20 * k, 60, -30, 0], [40, 20 * k, -30 * k, 20, -40, 0],
              [70, 30 * k, -30 * k, 50, -30, 0], [100, 40 * k, -20 * k, 80, 0, 0], [60, 0, 50 * k, 60, 0, 0],
              [40, 30 * k, -20 * k, 90, -30, 0]]
    if prev:
        starts.append(prev)
    x, _ = min((kin.descend(cost, st, LIM) for st in starts), key=lambda r: r[1])
    pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = x[:3], [x[3], 0, 0], [x[4], 0, x[5]]
    return x


def hold(keys, near=4e-6):
    out, pr, pl = [], None, None
    for t, name, ease, sp in keys:
        sp = dict(sp)
        pose = {j: list(v) for j, v in sp["pose"].items()}
        g, el, yaw = sp.pop("arm")
        pr = _arm(pose, "r", g, kin.direction(el, yaw), pr, near)
        d, at = kin.aim(pose, "r")[0], kin.grip(pose, "r")
        goal = [at[i] - BACK * d[i] for i in range(3)]
        pl = _arm(pose, "l", goal, None, pl, near)
        e, l = (kin.d2(at, g) ** .5, kin.d2(kin.grip(pose, "l"), goal) ** .5)
        if e > .1 or l > .08:
            print(f"  .. {t:.2f} right hand {e:.2f} off its target, left hand {l:.2f} off the grip")
        sp["pose"] = pose
        out.append((t, name, ease, sp))
    return out
