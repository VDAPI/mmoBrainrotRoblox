"""Keys of the sanctuary specs: legs by the sole's place on the ground (../resurrection/dzwig.leg), arms key after key from the
previous key's angles (../prayer/modlitwa.arms). One key serves both weapons, only the weapon arm differs:
    row(t, name, (pitch, yaw, roll, lift), waist, {"scepter": (grip, elevation, yaw[, elbow]), "staff": the same}, (left hand, palm normal[, elbow]),
        right foot, left foot, look, roll)
    rows = the list; solve(rows, "scepter" | "staff"); feet = noga.leg: dict(at=(x, z), out=) stands, dict(air=(x, y, z), knee=) flies.
    python3 krag_ziemi.py FILM.json [step]    hands, both ends of the weapon, soles, clipping, jumps"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../resurrection"))
import dzwig  # noqa: E402
from dzwig import kin, modlitwa, noga, start  # noqa: E402,F401

TIP = {"scepter": 1.9, "staff": 2.6}
BUTT = {"scepter": .4, "staff": 1.7}


def row(t, name, root, waist, arm, free, r, l, look=(0, 0), roll=0):
    return t, name, dict(root=list(root), waist=list(waist), arm=arm, free=free, r=r, l=l, look=look, roll=roll)


def ends(pose, kind):
    d, g = kin.aim(pose, "r", "upright" if kind == "staff" else "forward")[0], kin.grip(pose)
    return [a + TIP[kind] * b for a, b in zip(g, d)], [a - BUTT[kind] * b for a, b in zip(g, d)]


def solve(rows, kind, pull=8e-6):
    out, prev, near = [], dict(modlitwa.START), {"r": [0, 0, 0], "l": [0, 0, 0]}
    print("==", kind)
    for t, name, sp in rows:
        pose, note = {"root": list(sp["root"]), "waist": list(sp["waist"])}, []
        pose["neck"] = kin.neck_to(pose, sp["look"])[:2] + [sp["roll"]]
        for s in "rl":
            miss = dzwig.leg(pose, s, {"flat": .5, **sp[s]})
            near[s] = pose[s + "Hip"] = min(noga.ramiona.twins(pose[s + "Hip"]), key=lambda v: kin.d2(v, near[s]))
            if miss > .04:
                note.append(f"!! {s} leg short by {miss:.2f}")
        g, el, yaw, *elbow = sp["arm"][kind]
        arm = (g, (el, yaw), None, *elbow) if kind == "scepter" else (g, None, (el, yaw), *elbow)
        for s, x in (("r", arm), ("l", sp["free"])):
            prev[s], miss = modlitwa.arms(pose, s, x, prev[s], pull)
            if miss > .1:
                note.append(f"!! {s} hand misses by {miss:.2f}")
        a = kin.aim(pose, "r", "upright" if kind == "staff" else "forward")[1:]
        heel = [round(noga.sole(pose, s)[2][1] - noga.sole(pose, s)[0][1], 2) for s in "rl"]
        tip, butt = ends(pose, kind)
        print(f"{t:.2f} aim {a[0]:.0f}/{a[1]:.0f} (want {el}/{yaw}) r{kin.fmt(kin.grip(pose))} l{kin.fmt(kin.grip(pose, 'l'))} tip{kin.fmt(tip)} butt{kin.fmt(butt)} "
              f"R{[round(x) for x in prev['r']]} L{[round(x) for x in prev['l']]} knees {pose['rKnee'][0]:.0f} {pose['lKnee'][0]:.0f} heels {heel}", *note)
        out.append((t, name, None, {"pose": pose}))
    return out


def between(out, t, r, l, name="the feet pass over the ground"):
    """A key between two others whose feet are set again: mixed angle by angle they would sink."""
    i = next(n for n, k in enumerate(out) if k[0] > t)
    (ta, _, _, a), (tb, _, _, b) = out[i - 1], out[i]
    u = (t - ta) / (tb - ta)
    pose = {j: [x + (y - x) * u for x, y in zip(a["pose"][j], b["pose"][j])] for j in a["pose"]}
    for s, foot in (("r", r), ("l", l)):
        mid = pose[s + "Hip"]
        dzwig.leg(pose, s, {"flat": .5, **foot})
        pose[s + "Hip"] = min(noga.ramiona.twins(pose[s + "Hip"]), key=lambda v: kin.d2(v, mid))
    return out[:i] + [(t, name, None, {"pose": pose})] + out[i:]


if __name__ == "__main__":
    step = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    for m in json.load(open(sys.argv[1])):
        kind = "staff" if "staff" in (m.get("weapon") or "") else "scepter"
        print("==", m["id"], m.get("weapon"))
        last, worst, foul = None, [], {}
        for i, fr in enumerate(m["frames"]):
            t, pose = i / m["fps"] + m["offset"], {j: list(v) for j, v in fr.items()}
            tip, butt = ends(pose, kind)
            now = [tip, kin.grip(pose), kin.grip(pose, "l"), kin.ankle(pose, "r"), kin.ankle(pose, "l"), kin.ap(kin.worlds(pose)["neck"], (0, 2.4, 0))]
            jump = [math.sqrt(kin.d2(a, b)) * m["fps"] for a, b in zip(now, last)] if last else [0] * 6
            last = now
            worst.append((round(max(jump)), round(t, 3)))
            bad = {"ends": round(min(tip[1], butt[1]), 2)} if min(tip[1], butt[1]) < -2.25 else {}
            for s in "rl":
                if min(q[1] for q in noga.sole(pose, s)) < -2.27:
                    bad[s + "Sole"] = round(min(q[1] for q in noga.sole(pose, s)), 2)
            for (a, b), v in modlitwa.pietno.inside(pose).items():
                if v > .08 and not (kind == "staff" and a == "mace"):
                    bad[f"{a}>{b}"] = round(v, 2)
            if kind == "staff":
                w = kin.worlds(pose)
                for u in range(18):
                    p = [a + (b - a) * u / 17 for a, b in zip(tip, butt)]
                    for part, j, box in (("chest", "waist", modlitwa.pietno.CHEST), ("head", "neck", modlitwa.pietno.HEAD)):
                        v = modlitwa.pietno.depth(w[j], p, box) + .08
                        if v > .05:
                            bad[f"staff>{part}"] = max(round(v, 2), bad.get(f"staff>{part}", 0))
            for k, v in bad.items():
                foul.setdefault(k, []).append((round(t, 2), v))
            if i % step == 0:
                heel = [round(noga.sole(pose, s)[2][1] - noga.sole(pose, s)[0][1], 2) for s in "rl"]
                print(f"{t:.2f} tip{kin.fmt(tip)} r{kin.fmt(now[1])} l{kin.fmt(now[2])} v {' '.join(f'{x:.0f}' for x in jump)} heels {heel}", bad or "")
        print("fastest", sorted(worst)[-3:])
        for k, v in foul.items():
            print("  FOUL", k, v[0], v[-1], "worst", max(v, key=lambda q: abs(q[1])), len(v))
