"""Shared bits of the pinningShot specs: the arms of ../doubleShot/serie.py with the legs of ../frostTrap/noga.py, so a
standing sole lies on the ground and a foot in the air is given with the side its knee points to:
S(x, z, out) stands, A(x, y, z, knee) is in the air (the ankle). Rows are serie's, feet in place of the ankle points; a crossbow fist, a string hand or an elbow
may also be C(x, y, z), a point of the chest at rest, so a folding body carries the hold with it."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("frostTrap", "doubleShot"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import kin
import noga
import serie



def S(x, z, out=8):
    return dict(at=(x, z), out=out)


def A(x, y, z, knee=(0, .2, -1)):
    return dict(air=(x, y, z), knee=knee)


def C(x, y, z):
    return ("chest", x, y, z)


class Carried:
    def key(self, t, name, ease, hips, chest, bow, tip, hand, elbow, *rest, **more):
        h = serie.mm(serie.rot("x", hips[1]), serie.rot("y", hips[0]))
        c = serie.mm(serie.mm(serie.rot("z", -chest[2]), serie.rot("x", chest[1])), serie.rot("y", chest[0]))
        m = kin.worlds({"root": serie.euler(h) + [hips[2]], "waist": serie.euler(serie.mm(serie.tr(h), c))})["waist"]
        bow, hand, elbow = (kin.ap(m, p[1:]) if p[0] == "chest" else p for p in (bow, hand, elbow))
        return super().key(t, name, ease, hips, chest, bow, tip, hand, elbow, *rest, **more)


class Bow(Carried, serie.Bow):
    pass


class Crossbow(Carried, serie.Crossbow):
    pass


def keys(rig, rows, start, looks=None, mode="upright"):
    out = serie.keys(rig, rows, start, looks, mode)
    near = {"r": [0, 0, 0], "l": [0, 0, 0]}
    for t, name, _, sp in out:
        for s in "rl":
            miss = noga.leg(sp["pose"], s, sp.pop(s + "Ank"))
            near[s] = sp["pose"][s + "Hip"] = min(serie.twins(sp["pose"][s + "Hip"]), key=lambda w: kin.d2(w, near[s]))
            if miss > .03:
                print(f"  !! {t:.2f} {name[:24]}: {s} leg short by {miss:.2f}")
    return out
