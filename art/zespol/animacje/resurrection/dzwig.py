"""Keys of the resurrection specs: legs by the sole's place on the ground (../frostTrap/noga.py), arms key after key by
../prayer/modlitwa.py (one set of keys for the mace and the holy staff).
    row(t, name, root, waist, arm, free, r, l, look, roll, yaw)
    root = (pitch, roll, lift); yaw = the hips; every hand and direction is given in the frame of the turned hips.
    arm = (grip, mace aim, staff aim or None[, elbow]); free = (hand, palm normal[, elbow]);
    a hand ("reach", length, elevation, yaw) is measured from its shoulder (a straight arm that hangs in a load: 1.5)
    feet = noga.leg: dict(at=(x, z), out=) stands, dict(air=(x, y, z), knee=) flies, always in the character's frame"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../prayer"))
import modlitwa  # noqa: E402
import kin  # noqa: E402
import noga  # noqa: E402


def turn(p, yaw):
    a = math.radians(yaw)
    return (p[0] * math.cos(a) + p[2] * math.sin(a), p[1], -p[0] * math.sin(a) + p[2] * math.cos(a))


def row(t, name, root, waist, arm, free, r, l, look=(0, 0), roll=0, yaw=0):
    return t, name, dict(root=[root[0], yaw, root[1], root[2]], waist=waist, arm=arm, free=free, r=r, l=l, look=look, roll=roll, yaw=yaw)


def leg(pose, s, foot):
    """noga.leg that keeps the heel down when it can (noga alone may stand a straight leg on its toes)."""
    if "air" in foot:
        return noga.leg(pose, s, foot)
    k, (x, z) = kin.side_x(s), foot["at"]
    out = math.radians(foot.get("out", 6))
    pole = foot.get("knee") or (k * math.sin(out), 0, -math.cos(out))
    f = (k * math.sin(out), -math.cos(out))

    def cost(a):
        miss = noga.place(pose, s, a, pole)
        p = noga.sole(pose, s)
        toes, heel = [(p[0][i] + p[1][i]) / 2 for i in range(3)], [(p[2][i] + p[3][i]) / 2 for i in range(3)]
        w = min(1, max(0, .5 + (heel[1] - toes[1]) / .3))
        c = 9 * (min(q[1] for q in p) - noga.GROUND) ** 2 + 9 * miss ** 2 + foot.get("flat", .06) * (toes[1] - heel[1]) ** 2
        return c + sum((w * (o + d * .6 - toes[i]) + (1 - w) * (o - d * .3 - heel[i])) ** 2 for i, o, d in ((0, x, f[0]), (2, z, f[1])))

    lim = [(x - .6, x + .6), (-1.97, -1.2), (z - .8, z + .7)]
    a = min((kin.descend(cost, st, lim, (.16, .08, .04, .02, .01, .005, .002)) for st in
             ([x, -1.95, z], [x, -1.9, z - .12], [x, -1.9, z + .12], [x, -1.75, z - .3], [x, -1.5, z - .5])), key=lambda r: r[1])[0]
    return noga.place(pose, s, a, pole)


def solve(rows, pull=8e-6):
    out, prev, near = [], dict(modlitwa.START), {"r": [0, 0, 0], "l": [0, 0, 0]}
    for t, name, sp in rows:
        pose, yaw, note = {"root": list(sp["root"]), "waist": list(sp["waist"])}, sp["yaw"], []
        pose["neck"] = kin.neck_to(pose, sp["look"])[:2] + [sp["roll"]]
        w = kin.worlds(pose)["waist"]
        for s in "rl":
            miss = leg(pose, s, sp[s])
            near[s] = pose[s + "Hip"] = min(noga.ramiona.twins(pose[s + "Hip"]), key=lambda v: kin.d2(v, near[s]))
            if miss > .04:
                note.append(f"!! {s} leg short by {miss:.2f}")

        def spot(p, s):
            if p[0] == "reach":
                d = kin.direction(p[2], p[3] + yaw)
                return [a + p[1] * b for a, b in zip(kin.ap(w, kin.P[s + "Shoulder"]), d)]
            return turn(p, yaw)
        a, b = sp["arm"], sp["free"]
        arm = (spot(a[0], "r"), (a[1][0], a[1][1] + yaw), a[2] and (a[2][0], a[2][1] + yaw), *[turn(e, yaw) for e in a[3:]])
        free = (spot(b[0], "l"), turn(b[1], yaw), *[turn(e, yaw) for e in b[2:]])
        for s, x in (("r", arm), ("l", free)):
            prev[s], miss = modlitwa.arms(pose, s, x, prev[s], pull)
            if miss > .1:
                note.append(f"!! {s} hand misses by {miss:.2f}")
        tilt = [round(noga.sole(pose, s)[2][1] - noga.sole(pose, s)[0][1], 2) for s in "rl"]
        m, u = kin.aim(pose, "r")[1:], kin.aim(pose, "r", "upright")[1:]
        print(f"{t:.2f} miss mace {m[0]:.0f}/{m[1]:.0f} staff {u[0]:.0f}/{u[1]:.0f} r{kin.fmt(kin.grip(pose))} l{kin.fmt(kin.grip(pose, 'l'))} R{[round(x) for x in prev['r']]} "
              f"L{[round(x) for x in prev['l']]} hips {[round(x) for x in near['r'] + near['l']]} knees {pose['rKnee'][0]:.0f} {pose['lKnee'][0]:.0f} heels {tilt}", *note)
        out.append((t, name, None, {"pose": pose}))
    return out


def start(keys, r, l, t=.045, u=.4):
    """A key between rest and the first one with the feet set again: mixed angle by angle the knees bend first and the toes sink."""
    first = keys[0][3]["pose"]
    pose = {j: [a * u for a in v] for j, v in first.items()}
    for s, foot in (("r", r), ("l", l)):
        leg(pose, s, foot)
        pose[s + "Hip"] = min(noga.ramiona.twins(pose[s + "Hip"]), key=lambda v: kin.d2(v, first[s + "Hip"]))
        print(f"{t:.3f} {s} sole {min(q[1] for q in noga.sole(pose, s)):.2f}")
    return [(t, "the feet leave the ground", None, {"pose": pose})] + keys
