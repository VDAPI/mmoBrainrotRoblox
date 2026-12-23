"""Pose helper of the auraOfEndurance specs. Legs: frostTrap/noga.py (soles exactly on the ground, toes turned out); arms:
the two-bone arm of falconDive/ramiona.py with its elbow side, solved key after key from the rest grip outwards.
    K(t, name, ease, root, waist, look, r, l, rFoot, lFoot)
    r = dict(hand=wrist joint, elbow=side, aim=(el, yaw) of the mace)      l = dict(hand=, elbow=, wrist=(x, z))
    chest=True: hand and elbow are given on the resting chest and ride with it (a fist lying on the breast).
    python3 sila.py FILM.json     measures a dump.luau film: mace and fists in the body, soles, jumps between frames"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../../../../tools/anim/film"), os.path.join(HERE, "../frostTrap"), os.path.join(HERE, "../falconDive")]
import kin  # noqa: E402
import noga  # noqa: E402
import ramiona  # noqa: E402

CHEST, HEAD = ((-.62, .45, -.36), (.62, 1.65, .36)), ((-.5, 1.95, -.5), (.5, 2.95, .5))


def K(t, name, ease, root, waist, look, r, l, rFoot, lFoot):
    pose = {"root": root, "waist": waist}
    pose["neck"] = kin.neck_to(pose, look)
    for s, foot in (("r", rFoot), ("l", lFoot)):
        miss = noga.leg(pose, s, foot)
        if miss > .03:
            print(f"  !! {t:.2f} {s} leg short by {miss:.2f}")
    return (t, name, ease, {"pose": pose, "R": r, "L": l})


def inside(pose):
    """Deepest overlap of the mace and of the forearms with the chest and the head."""
    w = kin.worlds(pose)
    g, d = kin.grip(pose), kin.aim(pose)[0]
    pts = [("mace", [g[i] + d[i] * s for i in range(3)], r) for s, r in
           ((-.3, .07), (.3, .07), (.7, .07), (1.1, .07), (1.45, .25), (1.9, .25))]
    for s in "rl":
        a, b = kin.ap(w[s + "Elbow"], kin.P[s + "Elbow"]), kin.grip(pose, s)
        pts += [(s + "Arm", [a[i] + (b[i] - a[i]) * u for i in range(3)], .15) for u in (.3, .65, 1)]
    out = {}
    for n, p, r in pts:
        for part, j, box in (("chest", "waist", CHEST), ("head", "neck", HEAD)):
            big = tuple(tuple(v + e * r for v in c) for c, e in zip(box, (-1, 1)))
            v = ramiona.depth(w[j], p, big)
            if v > .03:
                out[n + ">" + part] = max(round(v, 2), out.get(n + ">" + part, 0))
    return out


def solve(keys):
    keys = [(t, n, e, dict(sp, pose=dict(sp["pose"]))) for t, n, e, sp in keys]
    near = {"r": [12, 0, 8], "l": [0, 0, -4], "rHip": [0, 0, 0], "lHip": [0, 0, 0]}
    last = [-27, 0]
    for t, _, _, sp in keys:
        pose = sp["pose"]
        for s in ("r", "l"):
            a = dict(sp.pop(s.upper()))
            m = ramiona.trunk(pose)
            if a.get("chest"):
                a["hand"], a["elbow"] = kin.ap(m, a["hand"]), kin.ap(m, a["elbow"])

            def put(turn, wx, wz):
                r, bend, miss = ramiona.bones(m, s, a, turn)
                pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = ramiona.euler(r), [bend, 0, 0], [wx, 0, wz]
                return miss

            if "aim" in a:
                want = kin.direction(*a["aim"])

                def cost(p):
                    put(*p)
                    return (2 * kin.d2(kin.aim(pose, s)[0], want) + 2e-5 * p[0] ** 2 + 1e-5 * (p[1] ** 2 + p[2] ** 2)
                            + 3e-5 * ((p[1] - last[0]) ** 2 + (p[2] - last[1]) ** 2))

                best, _ = min((kin.descend(cost, [q, *last], [(-70, 70), (-58, 58), (-50, 50)]) for q in (-40, 0, 40)), key=lambda r: r[1])
                last = best[1:]
            else:
                best = [0, *a.get("wrist", (0, 0))]
            miss = put(*best)
            if miss > .05:
                print(f"  !! {t:.2f} {s} arm out of reach by {miss:.2f}")
            if "aim" in a:
                off = math.degrees(math.acos(min(1, sum(x * y for x, y in zip(kin.aim(pose, s)[0], want)))))
                if off > 10:
                    print(f"  !! {t:.2f} mace off its aim by {off:.0f}")
            near[s] = pose[s + "Shoulder"] = min(ramiona.twins(pose[s + "Shoulder"]), key=lambda v: kin.d2(v, near[s]))
        for j in ("rHip", "lHip"):
            near[j] = pose[j] = min(ramiona.twins(pose[j]), key=lambda v: kin.d2(v, near[j]))
        print(f"{t:.2f} rS {[round(v) for v in pose['rShoulder']]} rE {pose['rElbow'][0]:.0f} rW {[round(v) for v in pose['rWrist']]} "
              f"lS {[round(v) for v in pose['lShoulder']]} lE {pose['lElbow'][0]:.0f} knees {pose['rKnee'][0]:.0f} {pose['lKnee'][0]:.0f}", inside(pose) or "")
    return keys


if __name__ == "__main__":
    for m in json.load(open(sys.argv[1])):
        print("==", m["id"])
        old = None
        for i, fr in enumerate(m["frames"][:36]):
            g, (d, el, yaw) = kin.grip(fr), kin.aim(fr)
            now = [[a + 1.7 * b for a, b in zip(g, d)], kin.grip(fr, "l"), kin.ankle(fr, "r"), kin.ankle(fr, "l")]
            jump = [math.sqrt(kin.d2(a, b)) for a, b in zip(now, old)] if old else [0] * 4
            old = now
            low = [min(p[1] for p in noga.sole(fr, s)) + 2.215 for s in "rl"]
            print(f"{i / m['fps']:.2f} aim {el:4.0f}/{yaw:4.0f} r {kin.fmt(g)} l {kin.fmt(now[1])} moves head {jump[0]:.2f} fist {jump[1]:.2f} "
                  f"feet {jump[2]:.2f} {jump[3]:.2f} soles {low[0]:5.2f} {low[1]:5.2f}", inside(fr) or "")
