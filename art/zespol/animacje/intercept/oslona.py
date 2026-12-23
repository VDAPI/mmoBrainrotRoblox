"""Pose helper of animacje.intercept: shieldSweep/tarcza.py for the shield, the sword and the body, frostTrap/noga.py for the
feet, plus a leg that kneels. "rFoot" / "lFoot" of a key:
    dict(at=(x, z), out=), dict(air=(x, y, z), knee=)   as in noga.py
    dict(kneel=(x, z), ank=(x, z))                      the knee on the ground there, the shin lying back to `ank`, no toe
                                                        under the ground (body B has no ankle joint)
sword(...) keeps the blade off the ground: its point `gap` studs over it."""
import math
import sys

for d in ("shieldSweep", "frostTrap"):
    sys.path.insert(0, "art/zespol/animacje/" + d)
import kin  # noqa: E402
import noga  # noqa: E402
import ramiona  # noqa: E402
import tarcza  # noqa: E402

KNEE = -2.0  # the knee's middle when it rests on the ground


def knee(pose, s):
    return kin.ap(kin.worlds(pose)[s + "Hip"], (.34 * kin.side_x(s), -1.02, 0))


def kneel(pose, s, foot):
    (x, z), (ax, az) = foot["kneel"], foot["ank"]
    y = foot.get("y", KNEE)

    def cost(v):
        miss = noga.place(pose, s, v[:3], (math.sin(v[3]) * math.cos(v[4]), math.sin(v[4]), -math.cos(v[3]) * math.cos(v[4])))
        k = knee(pose, s)
        low = min(p[1] for p in noga.sole(pose, s))
        return (4 * (k[1] - y) ** 2 + (k[0] - x) ** 2 + (k[2] - z) ** 2 + 6 * (low - noga.GROUND) ** 2 * (low < noga.GROUND or y == KNEE)
                + .25 * ((v[0] - ax) ** 2 + (v[2] - az) ** 2) + 9 * miss ** 2
                + .01 * max(0, pose[s + "Knee"][0] - 116) ** 2)

    lim = [(-2, 2), (-1.97, .5), (-2, 2), (-3.2, 3.2), (-1.5, 1.5)]
    v, best = min((kin.descend(cost, [ax, h, az, a, b], lim, (.16, .08, .04, .02, .01, .005)) for h in (-1.9, -1.5)
                   for a in (0, .8 * kin.side_x(s), 1.5 * kin.side_x(s)) for b in (-.8, 0)), key=lambda r: r[1])
    noga.place(pose, s, v[:3], (math.sin(v[3]) * math.cos(v[4]), math.sin(v[4]), -math.cos(v[3]) * math.cos(v[4])))
    return math.sqrt(best)


def calm(pose, s, near):
    """The hip close to the key before: with a level thigh two of its angles do the same, and the leg would swing between keys."""
    h, k = s + "Hip", kin.side_x(s)

    def marks(v):
        w = kin.worlds({"root": pose["root"], h: v, s + "Knee": pose[s + "Knee"]})
        return [kin.ap(w[h], (.34 * k, -1.02, 0)), kin.ap(w[s + "Knee"], (.34 * k, -1.95, 0)), kin.ap(w[s + "Knee"], (.34 * k, -2.2, -.6))]

    want = marks(pose[h])

    def cost(v):
        return sum(kin.d2(a, b) for a, b in zip(marks(v), want)) + 1.5e-6 * kin.d2(v, near)

    starts = [min(ramiona.twins(pose[h]), key=lambda w: kin.d2(w, near)), list(near), [pose[h][0], near[1], near[2]]]
    return min((kin.descend(cost, st, [(-180, 180)] * 3, (8, 4, 2, 1, .5, .2)) for st in starts), key=lambda r: r[1])[0]


def sword(grip, yaw, gap=.05, length=3.4):
    drop = grip[1] - noga.GROUND - gap
    return (grip, -math.degrees(math.asin(max(-1, min(1, drop / length)))), yaw)


def solve(keys, tie=1.0):
    keys = tarcza.solve_keys(keys, tie)
    near = {"r": [0, 0, 0], "l": [0, 0, 0]}
    for t, _, _, sp in keys:
        pose, line = sp["pose"], f"  {t:.3f}"
        for s in ("r", "l"):
            foot = sp.pop(s + "Foot")
            miss = kneel(pose, s, foot) if "kneel" in foot else noga.leg(pose, s, foot)
            if pose[s + "Knee"][0] > 120 or miss > .1:
                line += "  !!"
            pose[s + "Hip"] = near[s] = [float(a) for a in calm(pose, s, near[s])]
            line += (f" | {s} miss {miss:.2f} knee {[round(v, 2) for v in knee(pose, s)]} sole "
                     f"{min(p[1] for p in noga.sole(pose, s)):.2f} hip {[round(v) for v in near[s]]} bend {pose[s + 'Knee'][0]:.0f}")
        print(line, "clip", tarcza.clip({**pose, "neck": kin.neck_to(pose, (0, 0))}))
    return keys
