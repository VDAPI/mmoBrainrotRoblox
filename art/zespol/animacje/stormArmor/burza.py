"""Pose helper of the stormArmor specs: both arms from hand / elbow / aim targets, the cleanest path between the keys.

    python3 art/zespol/animacje/stormArmor/burza.py SPEC.py...    solves the arms and writes ARMS into the spec; then kin.py build
    python3 art/zespol/animacje/stormArmor/burza.py FILM.json     measures a dump.luau film: weapon / arms in the body, soles, jumps

After emberShield/oslona.py (candidates and path costs), but the weapon arm may name its elbow too, and a target may ride
on the chest ("c": True = given on the resting chest, so a staff laid over the shoulders stays on them). Legs:
frostTrap/noga.py (the sole's lowest edge exactly on the ground, or an ankle in the air)."""
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../../../../tools/anim/film"), os.path.join(HERE, "../fireball"), os.path.join(HERE, "../falconDive"),
                os.path.join(HERE, "../frostTrap")]
import kin  # noqa: E402
import noga  # noqa: E402
from kin import AXIS, ap, chain, d2, descend, direction, side_x, worlds  # noqa: E402


def _load(name, folder):
    import importlib.util
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", folder, "ramiona.py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


fire, dive = _load("fire_ramiona", "fireball"), _load("dive_ramiona", "falconDive")
clip = fire.clip
LIM = [(-180, 180), (-180, 180), (-180, 180), (0, 145), (-60, 60), (-60, 60)]


def body(row):
    t, n, e, root, waist, look, rf, lf = row[:8]
    pose = {"root": list(root), "waist": list(waist)}
    pose["neck"] = kin.neck_to(pose, look)
    for s, f in (("r", rf), ("l", lf)):
        miss = noga.leg(pose, s, f)
        if miss > .03:
            print(f"  !! {t:.2f} {s} leg short by {miss:.2f}")
    return pose


def bodies(rows):
    out = [body(r) for r in rows]
    for s in "rl":
        near = [0, 0, 0]
        for p in out:
            near = p[s + "Hip"] = min(dive.twins(p[s + "Hip"]), key=lambda w: d2(w, near))
    return out


def solve(rows, arms, s, mode, twist=180, seeds=()):
    """twist: the shoulder's largest y (past 180: one unbroken way behind the back); seeds: a found path, tried at every key."""
    lim = [LIM[0], (-twist, twist), *LIM[2:]]
    random.seed(4)
    x = .96 * side_x(s)
    names = [s + "Shoulder", s + "Elbow", s + "Wrist"]
    cands = []
    for row, pose, a in zip(rows, bodies(rows), arms):
        t = row[0]
        f, fe = chain(pose, names), chain(pose, names[:1])
        m0 = worlds(pose)["waist"]
        on = (lambda p, w=1: ap(m0, p, w)) if a.get("c") else (lambda p, w=1: list(p))
        target, elb = on(a["hand"]), a.get("elb") and on(a["elb"])
        want = a.get("aim") and on(direction(*a["aim"]), 0)
        way = mode if s == "r" else None

        def cost(p):
            m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
            c = d2(ap(m, (x, -.16, -.01)), target)
            if way:
                c += 2 * d2(ap(m, AXIS[way], 0), want)
            if elb:
                c += .12 * d2(ap(fe([p[:3]]), (x, .8, 0)), elb)
            return c + (2e-6 if way else 2e-5) * (p[4] ** 2 + 4 * p[5] ** 2)

        found = []
        starts = [[random.uniform(-90, 175), random.uniform(-90, 90), random.uniform(-90, 90), random.uniform(5, 120),
                   random.uniform(-50, 50), random.uniform(-30, 30)] for _ in range(70)]
        near = [list(v) for i, c in enumerate(cands) for _, _, v in c[:32 if i == len(cands) - 1 else 6]]  # and from the ways before
        for i, x0 in enumerate(starts + near + [list(v) for v in seeds]):
            v, c = descend(cost, x0, lim, (16, 8, 4, 2, 1) if i < 70 else (4, 2, 1))
            p = dict(pose)
            p[names[0]], p[names[1]], p[names[2]] = v[:3], [v[3], 0, 0], [v[4], 0, v[5]]
            found.append((c * 12 + clip(p, s, way) * 3 + 2e-6 * d2(v, [0] * 6), p, v))
        kept = found[len(found) - len(seeds):] if seeds else []
        found.sort(key=lambda r: r[0])
        cands.append(found[:44] + kept)
        p = found[0][1]
        miss = d2(kin.grip(p, s), target) ** .5
        if miss > .15 or found[0][0] > .8:
            print(f"  !! {s} {t:.2f} {row[1][:30]}: misses {miss:.2f}, cost {found[0][0]:.2f}, clip {clip(p, s, way):.2f}")
    way = mode if s == "r" else None

    def trans(p, q):
        w0, w1 = worlds(p), worlds(q)
        ga, gb = (ap(w[names[2]], (x, -.16, -.01)) for w in (w0, w1))
        out = 2e-5 * sum(d2(p[j], q[j]) for j in names)
        for u in (.1, .25, .4, .6, .8, .9):
            m = {j: [a + (b - a) * u for a, b in zip(p[j], q[j])] for j in q}
            w = worlds(m)
            out += d2(ap(w[names[2]], (x, -.16, -.01)), [a + (b - a) * u for a, b in zip(ga, gb)]) * .35
            if way:
                da, db = (ap(v[names[2]], AXIS[way], 0) for v in (w0, w1))
                mid = [a + (b - a) * u for a, b in zip(da, db)]
                k = sum(a * a for a in mid) ** .5 or 1
                out += d2(ap(w[names[2]], AXIS[way], 0), [a / k for a in mid]) * .5
            out += clip(m, s, way) * 3
        return out

    zero = {j: [0] * len(v) for j, v in cands[0][0][1].items()}
    hold = dict(zero)
    if way == "upright":  # the film and the game fade the staff's resting hold (forearm level) out over the first frames
        hold[names[1]], hold[names[2]] = [70, 0, 0], [-60, 0, 0]

    def ends(p, q):
        return 1.5 * trans(zero if p is None else p, zero if q is None else q) + .4 * trans(hold if p is None else p, hold if q is None else q)

    best = [(c + ends(None, p), [i]) for i, (c, p, v) in enumerate(cands[0])]
    for k in range(1, len(cands)):
        best = [min((b + c + 2 * trans(cands[k - 1][path[-1]][1], p), path + [i]) for b, path in best)
                for i, (c, p, v) in enumerate(cands[k])]
    tot, path = min((b + ends(cands[-1][pt[-1]][1], None), pt) for b, pt in best)
    print(f"{s} {mode}: total {tot:.2f} keys", [round(cands[k][i][0], 2) for k, i in enumerate(path)], "ways",
          [round(trans(cands[k][path[k]][1], cands[k + 1][path[k + 1]][1]), 2) for k in range(len(path) - 1)])
    out = [tuple(round(v, 1) for v in cands[k][i][2]) for k, i in enumerate(path)]
    return out if seeds else solve(rows, arms, s, mode, twist, out)


def keys(rows, arms):
    """rows: (t, name, ease, root, waist, look, right foot, left foot); arms = {"r": [...], "l": [...]} solved angles."""
    out = []
    for i, (row, pose) in enumerate(zip(rows, bodies(rows))):
        for s in "rl":
            if arms:
                a = arms[s][i]
                pose.update({s + "Shoulder": list(a[:3]), s + "Elbow": [a[3], 0, 0], s + "Wrist": [a[4], 0, a[5]]})
        out.append((*row[:3], {"pose": pose}))
    return out


def measure(path):
    for m in json.load(open(path)):
        way = "upright" if "staff" in (m.get("weapon") or "") else "forward"
        print("==", m["id"], m.get("weapon"), "frames", len(m["frames"]), "fps", m["fps"])
        last = None
        for i, p in enumerate(m["frames"][:m["fps"]]):
            w = worlds(p)
            g, h = kin.grip(p), kin.grip(p, "l")
            d, el, yaw = kin.aim(p, "r", way)
            soles = [min(q[1] for q in noga.sole(p, s)) + 2.22 for s in "rl"]
            heads = [max(q[1] for q in noga.sole(p, s)) + 2.22 for s in "rl"]
            turn = kin.math.degrees(kin.math.acos(max(-1, min(1, sum(a * b for a, b in zip(d, last[0])))))) if last else 0
            go = [d2(g, last[1]) ** .5, d2(h, last[2]) ** .5] if last else [0, 0]
            cr, cl = clip(p, "r", way), clip(p, "l", None)
            low = min(g[1] + d[1] * k for k in fire.SPAN[way]) + 2.22
            print(f"{i / m['fps']:.2f} r({g[0]:5.2f} {g[1]:5.2f} {g[2]:5.2f}) el {el:4.0f} yaw {yaw:5.0f} turn {turn:3.0f} l({h[0]:5.2f} {h[1]:5.2f} {h[2]:5.2f})"
                  f" step {go[0]:.2f} {go[1]:.2f} clip {cr:.2f} {cl:.2f} sole {soles[0]:5.2f}/{heads[0]:4.2f} {soles[1]:5.2f}/{heads[1]:4.2f} low {low:5.2f}")
            last = (d, g, h)


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        if spec.endswith(".json"):
            measure(spec)
            continue
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        out = {}
        for k, mode in (("W", "forward"), ("S", "upright")):
            out[k] = {"r": solve(sp["ROWS"], sp["R" + k], "r", mode, sp.get("TWIST", 180)), "l": solve(sp["ROWS"], sp["L" + k], "l", mode)}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", src, flags=re.M))
