"""The eye-line hold of the drawBead specs: a weapon raised in front of the eyes, on top of ../pinningShot/gwozdz.py.

E(x, y, z) as the weapon hand's place = the left fist in the character frame before the hips drop (the lift is added);
the arm is solved exactly (every elbow round the shoulder - wrist line, the wrist's three axes within 58 degrees), so the
weapon looks where `tip` says. A fist this high only holds a weapon canted to the left (tip cant -45 ... -85): upright it
would break the wrist. The places and cants used in v1a / v1b come from a search for the smallest distance between the
nearer eye and the top of the stock (or the arrow), without the weapon in the face, the stock's back in the right hand's
reach. turn(row, yaw) swings a whole aiming row round the feet: the arms keep their angles, the shot stays on the eye."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pinningShot"))
import gwozdz
import kin
import serie
from gwozdz import A, C, S  # noqa: F401
from kusza import LS, gap, two_bone


def E(x, y, z):
    return ("eye", x, y, z)


class Eye:
    def bow(self, pose, at, tip, home=0.0, aimw=1.0):
        if at[0] != "eye":
            self.l = self.l if self.l is None or len(self.l) == 7 else self.l[:5] + [0] + self.l[5:]
            if isinstance(self, Bow) and self.l:
                self.l = self.l[:5] + self.l[6:]
            return super().bow(pose, at, tip, home, aimw)
        m = kin.worlds({j: pose[j] for j in ("root", "waist")})["waist"]
        inv = kin_t(m)
        p = [at[1], at[2] + pose["root"][3], at[3]]
        g = [sum(inv[i][k] * (p[k] - m[k][3]) for k in range(3)) for i in range(3)]
        o = serie.mm(serie.mm(serie.rot("y", tip[2]), serie.rot("x", -tip[0])), serie.rot("z", -tip[1]))
        r = serie.mm(inv, o)
        best = None
        for n in range(0, 360, 2):
            q = two_bone(LS, [g[i] + .24 * r[i][1] + .01 * r[i][2] for i in range(3)], r, n)
            if q is None:
                continue
            e, arm, over, miss = q
            ribs = sum(max(0, .13 - gap([e[i] + (g[i] - e[i]) * t for i in range(3)])) for t in (0, .3, .6, .9))
            c = over + 60 * miss + 20 * ribs + (.5 * kin.d2(e, self.want) if self.want else 0)
            if best is None or c < best[0]:
                best = (c, e, arm, over, miss)
        _, self.want, arm, over, miss = best
        pose["lShoulder"], pose["lElbow"], pose["lWrist"] = arm[:3], [arm[3], 0, 0], arm[4:]
        self.l = list(arm)
        return miss, (over, 0)


def kin_t(m):
    return serie.tr(tuple(r[:3] for r in m))


class Bow(Eye, gwozdz.Bow):
    want = None


class Crossbow(Eye, gwozdz.Crossbow):
    pass


def keys(rig, rows, start, looks, rolls, mode="upright"):
    """gwozdz.keys, then the head tilted by rolls = {t: degrees, + to the left} onto the weapon."""
    out = gwozdz.keys(rig, rows, start, looks, mode)
    for t, _, _, sp in out:
        sp["pose"]["neck"][2] = rolls.get(t, 0)
    return out


def turn(aim, yaw, lean=0):
    """(chest, fist, tip) of an aiming row swung `yaw` degrees to the left (and the chest `lean` further back)."""
    (cy, cl, cr), (_, x, y, z), (p, c, w) = aim
    s, k = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    return (cy + yaw, cl + lean, cr), E(x * k + z * s, y, z * k - x * s), (p, c, w + yaw)


def bridge(out, t, eases, tip, feet, weapon="upright", u=.5, via=(0, 0, 0)):
    """Puts a key at `t` between two solved keys, so the weapon goes the straight way from the one to the other instead of
    the arc the mixed joint angles make (the nose of the crossbow kicked up by 34 degrees). tip = (elevation, yaw) of the
    weapon at the new key; via moves its fist off the straight line. The body is the mix of the neighbours (u), both arms are
    fitted over the whole way: the aim, the fist, the other hand on the weapon, the ribs and
    the head, the wrists."""
    import numpy as np
    n = next(i for i, k in enumerate(out) if k[0] > t)
    a, b = out[n - 1][3]["pose"], out[n][3]["pose"]
    mix = lambda p, q, w: {j: [x + (y - x) * w for x, y in zip(p[j], q[j])] for j in p}
    mid = mix(a, b, u)
    for s, foot in zip("rl", feet):
        kin_leg(mid, s, foot)
        mid[s + "Hip"] = min(serie.twins(mid[s + "Hip"]), key=lambda w: kin.d2(w, a[s + "Hip"]))
    axis = kin.AXIS[weapon]
    lim = {"l": ([-180] * 3 + [0] + [-58] * 3, [180] * 3 + [145] + [58] * 3), "r": ([-180] * 3 + [0, -40, -20, -20], [180] * 3 + [145, 40, 20, 20])}

    def put(pose, s, x):
        pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = [float(v) for v in x[:3]], [float(x[3]), 0, 0], [float(v) for v in x[4:]]

    def got(pose, s):
        return np.array([*pose[s + "Shoulder"], pose[s + "Elbow"][0], *(list(pose[s + "Wrist"]) + [0, 0])[:3]], float)

    def see(pose, s):
        w = kin.worlds(pose)
        inv = kin_t(w["waist"])
        ribs, m = [], w["neck"]
        for f in (.2, .5, .8, 1):
            e, g = kin.ap(w[s + "Elbow"], kin.P[s + "Elbow"]), kin.grip(pose, s)
            q = [e[i] + (g[i] - e[i]) * f for i in range(3)]
            p = [q[i] - w["waist"][i][3] for i in range(3)]
            h = [sum(m[k][i] * (q[k] - m[k][3]) for k in range(3)) for i in range(3)]  # on the resting head: a box
            head = max(abs(h[0]) - .52, abs(h[1] - 2.42) - .5, abs(h[2]) - .52)
            ribs += [max(0, .13 - gap([sum(inv[i][k] * p[k] for k in range(3)) for i in range(3)])), max(0, .1 - head)]
        return np.array(kin.grip(pose, s)), np.array(kin.ap(w[s + "Wrist"], axis, 0)), w["lWrist"], np.array(ribs)

    def rel(pose):
        m, g, h = kin.worlds(pose)["lWrist"], kin.grip(pose, "l"), kin.grip(pose, "r")
        return np.array([sum(m[i][k] * (h[i] - g[i]) for i in range(3)) for k in range(3)])

    ga, da, gb, db = *see(a, "l")[:2], *see(b, "l")[:2]
    ra, rb = rel(a), rel(b)
    goal = np.array(kin.direction(*tip))
    fist = ga + (gb - ga) * u + np.array(via)
    far = [np.linalg.norm(d - goal) for d in (da, db)]
    way = [(a, k, w) for w in (.3, .6, .85) for k in (0,)] + [(b, k, w) for w in (.3, .6, .85) for k in (1,)]

    def fit(s, cost, starts):
        """The best damped Gauss-Newton run of the starts -> (cost, angles)."""
        lo, hi = (np.array(v, float) for v in lim[s])
        best = None
        for x in starts:
            x, damp = np.clip(x, lo, hi), 1e-3
            r = cost(x)
            for _ in range(80):
                J = np.stack([(cost(x + d) - r) / .05 for d in .05 * np.eye(7)], 1)
                g = J.T @ r
                free = ~(((x <= lo) & (g > 0)) | ((x >= hi) & (g < 0)))
                step = np.zeros(7)
                step[free] = np.linalg.solve(J[:, free].T @ J[:, free] + damp * np.eye(int(free.sum())), -g[free])
                y = np.clip(x + step * min(1, 25 / max(1e-9, np.abs(step).max())), lo, hi)
                q = cost(y)
                if q @ q < r @ r - 1e-9:
                    x, r, damp = y, q, max(damp * .3, 1e-7)
                else:
                    damp *= 6
                    if damp > 100:
                        break
            if best is None or r @ r < best[0]:
                best = (r @ r, x)
        return best

    def left(x):
        put(mid, "l", x)
        g, d, _, ribs = see(mid, "l")
        r = [2 * (g - fist), 3 * (d - goal), 4 * ribs]
        for end, k, w in way:
            g, d, _, ribs = see(mix(end, mid, w), "l")
            e, f = (da, ga) if k == 0 else (db, gb)
            e = e + (goal - e) * w
            r += [.8 * (g - f - (fist - f) * w), 1.6 * (d - e / np.linalg.norm(e)), 3 * ribs]
        r += [.0015 * (x - got(a, "l")), .0015 * (x - got(b, "l"))]
        return np.concatenate(r)

    A, B = got(a, "l"), got(b, "l")
    starts = [A, B] + [A + (B - A) * w for w in (.25, .5, .75)]
    starts += [np.array([*w, *A[3:]]) for w in serie.twins(list((A[:3] + B[:3]) / 2))[:4]]
    q = fit("l", left, starts)
    put(mid, "l", q[1])

    def right(x):
        put(mid, "r", x)
        r = [3 * (rel(mid) - ra - (rb - ra) * u), 4 * see(mid, "r")[3], .003 * x[4:]]
        for end, k, w in way:
            p = mix(end, mid, w)
            v = w * u if k == 0 else 1 - w * (1 - u)
            r += [1 * (rel(p) - ra - (rb - ra) * v), 3 * see(p, "r")[3]]
        r += [.002 * (x - got(a, "r")), .002 * (x - got(b, "r"))]
        return np.concatenate(r)

    A, B = got(a, "r"), got(b, "r")
    z = fit("r", right, [A, B] + [A + (B - A) * w for w in (.25, .5, .75)])
    put(mid, "r", z[1])
    v = kin.aim(mid, "l", weapon)
    print(f"  bridge {t:.3f}: left {q[0]:.3f} right {z[0]:.3f} aim {v[1]:.0f} {v[2]:.0f} fist off {np.linalg.norm(see(mid, 'l')[0] - fist):.2f}",
          [round(float(e)) for e in q[1]])
    old = out[n]
    out[n - 1:n + 1] = [out[n - 1], (t, "on the straight way", eases[0], {"pose": mid}), (old[0], old[1], eases[1], old[3])]
    return out


def kin_leg(pose, s, foot):
    import noga
    miss = noga.leg(pose, s, foot)
    if miss > .03:
        print(f"  !! {s} leg short by {miss:.2f}")
