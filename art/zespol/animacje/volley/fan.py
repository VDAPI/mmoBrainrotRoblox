"""Shared bits of the volley specs: legs with flat soles (../frostTrap/noga.py), points and yaws given in the frame of a shot that is aimed `a` degrees to the left,
and stretch(), the same poses on the clock of eight arrows."""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "doubleShot"))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frostTrap"))
import kin
import noga
from ramiona import twins
from serie import Bow, Crossbow, keys as _keys  # noqa: F401

R0, L0 = (0.34, -1.95, 0.0), (-0.34, -1.95, 0.0)
FIRST, LAST, LAST8 = 0.22, 0.58, 0.64  # the first and the last arrow of the server (7 arrows, 8 with 5A)


def turn(p, a):
    """The point p turned `a` degrees to the left round the spine; a named hand ("draw", ...) stays as it is."""
    if isinstance(p[0], str):
        return p
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c)


def stretch(out):
    """Eight arrows: the beats spread evenly to the last arrow at 0.64, the ending 0.06 later."""
    def at(t):
        return t if t <= FIRST else FIRST + (t - FIRST) * (LAST8 - FIRST) / (LAST - FIRST) if t <= LAST else t + LAST8 - LAST
    return [(round(at(t), 3), n, e, copy.deepcopy(sp)) for t, n, e, sp in out]


def keys(rig, rows, start, out, looks=None, mode="upright"):
    """serie.keys, the legs by noga.py: an ankle on the ground (y -1.95) stands on a flat sole or on its toes, never in the
    ground; a higher one is in the air. `out` = (right, left) degrees the knees and toes are turned out,
    None = the legs of kin.py."""
    done = _keys(rig, rows, start, looks, mode)
    if not out:
        return done
    near = {"r": [0, 0, 0], "l": [0, 0, 0]}
    for t, _, _, sp in done:
        for s, o in zip("rl", out):
            a = sp[s + "Ank"]
            if a in (R0, L0):  # the feet under the body: kin.py's leg
                continue
            del sp[s + "Ank"]
            foot = dict(at=(a[0], a[2]), out=o) if a[1] < -1.94 else dict(air=a, out=o)
            miss = noga.leg(sp["pose"], s, foot)
            near[s] = sp["pose"][s + "Hip"] = [float(v) for v in min(twins(sp["pose"][s + "Hip"]), key=lambda w: kin.d2(w, near[s]))]
            if miss > .05:
                print(f"  !! {t:.2f} {s} leg short by {miss:.2f}")
    return done
