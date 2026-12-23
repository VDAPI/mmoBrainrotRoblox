"""Shared bits of the venomArrow specs: the arm solvers of ../piercingArrow/ramie.py with a chest that may also lean
sideways, chest = (yaw, lean back, lean right), and keys() of ../arrowRain/niebo.py (unwound shoulders, faces, a printout
of the shot standing and on the run)."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "arrowRain"))
import kin
from niebo import Crossbow as _Crossbow, euler, keys, mm, rot, tr  # noqa: F401  (niebo puts ramie.py on the path)
from kusza import gap
from ramie import Bow as _Bow

TRIGGER = 0.3


class Lean:
    def key(self, t, name, ease, hips, chest, bow, tip, hand, elbow, rfoot, lfoot, home=0.0, aimw=1.0):
        h = mm(rot("x", hips[1]), rot("y", hips[0]))
        c = mm(mm(rot("z", -chest[2]), rot("x", chest[1])), rot("y", chest[0]))
        pose = {"root": euler(h) + [hips[2]], "waist": euler(mm(tr(h), c))}
        miss, off = self.bow(pose, bow, tip, home, aimw)
        if hand[0] == "stock":  # the right hand on the crossbow, that far along it from the left fist
            m, g = kin.worlds(pose)["lWrist"], kin.grip(pose, "l")
            hand = [g[i] - m[i][2] * hand[1] + m[i][1] * hand[2] for i in range(3)]
        elif hand[0] == "draw":  # on the line of the shot, that far behind the bow hand
            m, g = kin.worlds(pose)["lWrist"], kin.grip(pose, "l")
            hand = [g[i] + m[i][2] * hand[1] for i in range(3)]
        miss2 = self.string(pose, hand, elbow, 0, home)
        print(f"{t:.2f} {name[:30]:30} weapon miss {miss:.2f} off {off[0]:.0f}/{off[1]:.0f} | right miss {miss2:.2f} "
              f"at {kin.fmt(kin.grip(pose, 'r'))} waist {[round(a) for a in pose['waist']]}")
        return (t, name, ease, {"pose": pose, "rAnk": rfoot, "lAnk": lfoot})


class Bow(Lean, _Bow):
    pass


class Crossbow(Lean, _Crossbow):
    pass


def bridge(out, i, s, weight=1.0):
    """Re-solves the arm `s` of key i as a stepping stone between its neighbours (rest before the first key), so that the
    joints mixed angle by angle carry the hand round the ribs instead of through them, on a short path with an even turn."""
    names = [s + "Shoulder", s + "Elbow", s + "Wrist"]
    pose = out[i][3]["pose"]
    ends = [out[i - 1][3]["pose"] if i else {}, out[i + 1][3]["pose"]]
    zero = lambda j: [0, 0, 0, 0] if j == "root" else [0, 0, 0]
    joints = ["root", "waist"] + names
    split = lambda v: {names[0]: v[:3], names[1]: [v[3], 0, 0], names[2]: v[4:]}
    steps = [(0, .35), (0, .7), (0, 1), (1, .35), (1, .7)]

    def at(vals, side, f):
        k = {**{j: pose[j] for j in ("root", "waist")}, **split(vals)}
        a, b = ({j: ends[0].get(j) or zero(j) for j in joints}, k) if side == 0 else (k, ends[1])
        return {j: [x + (y - x) * f for x, y in zip(a[j], b[j])] for j in joints}

    def cost(v):
        path = [{j: ends[0].get(j) or zero(j) for j in joints}] + [at(v, *st) for st in steps] + [ends[1]]
        c, last = 0, None
        for n, p in enumerate(path):
            g, d = kin.grip(p, s), kin.aim(p, s)[0]
            up = [r[1] for r in kin.worlds(p)[s + "Wrist"]]
            if 0 < n < len(path) - 1:
                w = kin.worlds(p)
                elbow = kin.ap(w[s + "Elbow"], (.96 * kin.side_x(s), .8, 0))
                m = w["waist"]
                for t in (0, .35, .7, 1):
                    q = [elbow[k] + (g[k] - elbow[k]) * t - m[k][3] for k in range(3)]
                    gap_ = gap([sum(m[k][r] * q[k] for k in range(3)) for r in range(3)])
                    c += 40 * max(0, .12 - gap_) ** 2 * weight
                head = kin.ap(m, (0, 2.42, 0))
                for t in (-.4, 0, .5, 1, 1.5):  # nor through the face, the crossbow included
                    c += 15 * max(0, .85 - math.sqrt(sum((g[k] + d[k] * t - head[k]) ** 2 for k in range(3)))) ** 2
                q = [g[k] - m[k][3] for k in range(3)]
                q = [sum(m[k][r] * q[k] for k in range(3)) for r in range(3)]  # and never round the back
                c += 20 * max(0, min(q[2] + .45, .8 - q[0] * kin.side_x(s))) ** 2
            if last:
                c += 1.5 * kin.d2(g, last[0]) + (2.5 * kin.d2(d, last[1]) + .5 * kin.d2(up, last[2]) if s == "l" else 0)
            last = (g, d, up)
        return c

    lim = [(-180, 180)] * 3 + [(0, 145)] + [(-58, 58)] * 3
    a = [(ends[0].get(j) or zero(j)) for j in names]
    b = [ends[1][j] for j in names]
    flat = lambda v: list(v[0]) + [v[1][0]] + list(v[2])
    a, b = flat(a), flat(b)
    now = flat([pose[j] for j in names])
    seeds = [now, [(x + y) / 2 for x, y in zip(a, b)]]
    seeds += [[x + dx for x, dx in zip(seeds[1], d)] for d in
              ((40, 0, 0, 30, 0, 0, 0), (0, 40, 0, 0, 0, 0, 0), (0, -40, 0, 30, 0, 0, 0), (60, 0, -40, 0, 0, 0, 0),
               (0, 0, 50, 40, 0, 0, 0))]
    rng = random.Random(3)
    seeds += [[x + rng.uniform(-60, 60) for x in seeds[n % 2]] for n in range(16)]
    seeds = [[min(hi, max(lo, x)) for x, (lo, hi) in zip(v, lim)] for v in seeds]
    v, c = min((kin.descend(cost, v, lim) for v in seeds), key=lambda r: r[1])
    pose.update(split(v))
    print(f"  bridge {out[i][0]:.2f} {s}: cost {c:.2f} {[round(x) for x in v]}")
