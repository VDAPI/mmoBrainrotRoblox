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
