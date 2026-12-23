"""Bow / crossbow helper of the aimedShot specs: full-orientation arm solver on top of tools/anim/film/kin.py.

key(...) turns world targets into a kin.py "pose": the hips (yaw, lean, lift), the chest (yaw, lean; lean + = away from
the target), the bow hand's grip point with the bow's upper limb (el, yaw) and its back towards the target, the string
hand's grip and elbow points, the ankles. Each arm starts from the previous key's angles, so keys never flip.
"""
import math
import random

import kin

R = math.radians


def rot(ax, d):
    c, s = math.cos(R(d)), math.sin(R(d))
    return {"x": ((1, 0, 0), (0, c, -s), (0, s, c)), "y": ((c, 0, s), (0, 1, 0), (-s, 0, c)),
            "z": ((c, -s, 0), (s, c, 0), (0, 0, 1))}[ax]


def mm(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def tr(a):
    return tuple(zip(*a))


def euler(m):
    return [math.degrees(math.asin(max(-1, min(1, -m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])),
            math.degrees(math.atan2(m[1][0], m[1][1]))]


def solve(f, seeds, lim):
    res = min((kin.descend(f, list(s), lim) for s in seeds), key=lambda r: r[1])
    return kin.descend(f, res[0], lim, (4, 2, 1, .5, .25))[0]


def inside(pose, elbow, hand):
    """How deep the forearm (elbow -> hand, world points) goes into the chest box plus its own thickness."""
    w = kin.worlds({j: pose[j] for j in ("root", "waist")})["waist"]
    out = 0
    for n in range(1, 7):
        d = [elbow[i] + (hand[i] - elbow[i]) * n / 6 - w[i][3] for i in range(3)]
        q = [sum(w[k][i] * d[k] for k in range(3)) for i in range(3)]
        gap = max(abs(q[0]) - .72, abs(q[1] - 1.05) - .45, abs(q[2]) - .38)
        out += max(0, .2 - gap) ** 2
    return out


class Rig:
    def __init__(self):
        self.l = self.r = None
        self.rng = random.Random(7)

    def bow(self, pose, grip, tip, home=0.0, aimw=1.0):
        """tip = (pitch, cant, yaw): the bow leaned to the target / to the right / aimed left, degrees."""
        f = kin.chain(pose, ["lShoulder", "lElbow", "lWrist"])
        o = mm(mm(rot("y", tip[2]), rot("x", -tip[0])), rot("z", -tip[1]))
        up, back = [o[i][1] for i in range(3)], [o[i][2] for i in range(3)]

        reg = [x * (1 - home) for x in self.l] if self.l else [0] * 6
        k = (3e-5 if home else 5e-6) if self.l else 1e-6

        def cost(p):
            m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
            c = .7 * kin.d2(kin.ap(m, (-.96, -.16, -.01)), grip)
            c += aimw * (kin.d2(kin.ap(m, (0, 1, 0), 0), up) + kin.d2(kin.ap(m, (0, 0, 1), 0), back))
            c += 2 * inside(pose, kin.ap(m, (-.96, .8, 0)), kin.ap(m, (-.96, -.16, 0)))
            return c + k * kin.d2(p, reg)

        lim = [(-90, 180), (-150, 150), (-150, 150), (0, 140), (-60, 60), (-60, 60)]
        if self.l:
            seeds = [self.l, reg] + [[v + self.rng.uniform(-25, 25) for v in self.l] for _ in range(4)]
            seeds = [[min(hi, max(lo, v)) for v, (lo, hi) in zip(s, lim)] for s in seeds]
        else:
            seeds = [[self.rng.uniform(0, 150), self.rng.uniform(-150, 150), self.rng.uniform(-150, 150), 20, -50, z]
                     for z in (-50, 50) * 14]
        p = self.l = solve(cost, seeds, lim)
        pose["lShoulder"], pose["lElbow"], pose["lWrist"] = p[:3], [p[3], 0, 0], [p[4], 0, p[5]]
        m = kin.worlds(pose)["lWrist"]
        off = [math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(kin.ap(m, v, 0), w))))))
               for v, w in (((0, 1, 0), up), ((0, 0, 1), back))]
        return math.sqrt(kin.d2(kin.grip(pose, "l"), grip)), off

    def string(self, pose, grip, elbow, wrist=0, home=0.0):
        f = kin.chain(pose, ["rShoulder", "rElbow", "rWrist"])
        g = kin.chain(pose, ["rShoulder"])

        reg = [x * (1 - home) for x in self.r] if self.r else [0] * 4
        k = (3e-5 if home else 6e-6) if self.r else 2e-6

        def cost(p):
            c = 2 * kin.d2(kin.ap(f([p[:3], [p[3]], [wrist]]), (.96, -.16, -.01)), grip)
            c += .25 * kin.d2(kin.ap(g([p[:3]]), kin.P["rElbow"]), elbow)
            c += 2 * inside(pose, kin.ap(g([p[:3]]), kin.P["rElbow"]),
                            kin.ap(f([p[:3], [p[3]], [wrist]]), (.96, -.16, -.01)))
            return c + k * kin.d2(p, reg)

        lim = [(-60, 180), (-150, 150), (-150, 150), (0, 150)]
        seeds = [self.r, reg] + [[v + self.rng.uniform(-30, 30) for v in self.r] for _ in range(4)] if self.r else [[x, y, z, 110] for x in (30, 90, 140) for y in (-90, -40, 20)
                                         for z in (-60, 0, 60)]
        seeds = [[min(hi, max(lo, v)) for v, (lo, hi) in zip(s, lim)] for s in seeds]
        p = self.r = solve(cost, seeds, lim)
        pose["rShoulder"], pose["rElbow"], pose["rWrist"] = p[:3], [p[3], 0, 0], [wrist, 0, 0]
        return math.sqrt(kin.d2(kin.grip(pose, "r"), grip))

    def key(self, t, name, ease, hips, chest, bow, tip, hand, elbow, rfoot, lfoot, home=0.0, aimw=1.0,
            wrist=0):
        h = mm(rot("x", hips[1]), rot("y", hips[0]))
        c = mm(rot("x", chest[1]), rot("y", chest[0]))
        pose = {"root": euler(h) + [hips[2]], "waist": euler(mm(tr(h), c))}
        e, off = self.bow(pose, bow, tip, home, aimw)
        e2 = self.string(pose, hand, elbow, wrist, home)
        w = kin.worlds(pose)
        print(f"{t:.2f} {name[:26]:26} bow miss {e:.2f} up {off[0]:.0f} aim {off[1]:.0f} deg | string miss {e2:.2f} "
              f"elbow {kin.fmt(kin.ap(w['rShoulder'], kin.P['rElbow']))} rElb {pose['rElbow'][0]:.0f} "
              f"lElb {pose['lElbow'][0]:.0f} lS {[round(x) for x in pose['lShoulder']]} lW {[round(x) for x in pose['lWrist']]} rS {[round(x) for x in pose['rShoulder']]}")
        return (t, name, ease, {"pose": pose, "rAnk": rfoot, "lAnk": lfoot})

    def track(self, rows, start):
        """Rows in time order; solved from row `start` (the release: free seeds) outwards both ways."""
        out = [None] * len(rows)
        out[start] = self.key(*rows[start])
        keep = (list(self.l), list(self.r))
        for i in range(start - 1, -1, -1):
            out[i] = self.key(*rows[i])
        self.l, self.r = keep
        for i in range(start + 1, len(rows)):
            out[i] = self.key(*rows[i])
        return out
