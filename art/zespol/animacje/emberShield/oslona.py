"""Both arms of an Ember Shield spec from their targets, cleanest path between the keys; writes their angles (ARMS) into it.

    python3 art/zespol/animacje/emberShield/oslona.py SPEC.py...   then kin.py build

After fireball/ramiona.py (its clipping and path costs); the left hand may also give "elb" (where the elbow points: a
point) and "palm" (the palm's normal): a shield gesture is read from the forearm, not only from the hand's place."""
import contextlib
import io
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../../tools/anim/film"))
sys.path.insert(0, os.path.join(HERE, "../fireball"))
import kin
from kin import AXIS, ap, chain, d2, descend, direction, side_x, worlds
from ramiona import clip

LIM = [(-90, 180), (-150, 150), (-120, 120), (0, 140), (-60, 60), (-60, 60)]


def solve(keys, s, mode):
    random.seed(4)
    x = .96 * side_x(s)
    names = [s + "Shoulder", s + "Elbow", s + "Wrist"]
    cands = []
    for t, n, e, sp in keys:
        base = {k: v for k, v in sp.items() if k in ("pose", "rAnk", "lAnk", "look")}
        with contextlib.redirect_stdout(io.StringIO()):
            pose = kin.solve("x", base, mode or "forward", "r", False)
        f, fe = chain(pose, names), chain(pose, names[:1])
        target = sp["arm"][0] if mode else sp["off"]
        want = direction(*sp["arm"][1:3])
        elb, palm = sp.get("elb"), sp.get("palm")

        def cost(p):
            m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
            c = d2(ap(m, (x, -.16, -.01)), target)
            if mode:
                return c + 2 * d2(ap(m, AXIS[mode], 0), want)
            if elb:
                c += .15 * d2(ap(fe([p[:3]]), (x, .8, 0)), elb)
            if palm:
                c += .03 * d2(ap(m, (1, 0, 0), 0), palm)
            return c + 3e-6 * (p[4] ** 2 + 4 * p[5] ** 2)

        found = []
        starts = [[random.uniform(-60, 175), random.uniform(-80, 80), random.uniform(-90, 90), random.uniform(5, 110),
                   random.uniform(-50, 30), random.uniform(-30, 30)] for _ in range(40)]
        near = [list(v) for _, _, v in cands[-1]] if cands else []  # from the last key's ways: the arm does not swing between keys
        for i, x0 in enumerate(starts + near):
            v, c = descend(cost, x0, LIM, (16, 8, 4, 2, 1) if i < 40 else (4, 2, 1))
            p = dict(pose)
            p[names[0]], p[names[1]], p[names[2]] = v[:3], [v[3], 0, 0], [v[4], 0, v[5]]
            found.append((c * 12 + clip(p, s, mode) * 3 + 2e-6 * d2(v, [0] * 6), p, v))
        found.sort(key=lambda r: r[0])
        cands.append(found[:24])
        miss = min(d2(kin.grip(p, s), target) ** .5 for _, p, _ in found[:3])
        if miss > .15 or found[0][0] > 1.2:
            print(f"  !! {s} {t:.2f} {n[:30]}: misses {miss:.2f}, cost {found[0][0]:.2f}, clip {clip(found[0][1], s, mode):.2f}")

    def trans(p, q):
        w0, w1 = worlds(p), worlds(q)
        ga, gb = (ap(w[names[2]], (x, -.16, -.01)) for w in (w0, w1))
        out = 1.5e-5 * sum(d2(p[j], q[j]) for j in names)
        for u in (.1, .25, .4, .6, .8, .9):
            m = {j: [a + (b - a) * u for a, b in zip(p[j], q[j])] for j in q}
            w = worlds(m)
            out += d2(ap(w[names[2]], (x, -.16, -.01)), [a + (b - a) * u for a, b in zip(ga, gb)]) * .35
            if mode:
                da, db = (ap(v[names[2]], AXIS[mode], 0) for v in (w0, w1))
                mid = [a + (b - a) * u for a, b in zip(da, db)]
                k = sum(a * a for a in mid) ** .5 or 1
                out += d2(ap(w[names[2]], AXIS[mode], 0), [a / k for a in mid]) * .5
            out += clip(m, s, mode) * 3
        return out

    rest = {j: [0] * len(v) for j, v in cands[0][0][1].items()}
    if mode == "upright":  # the staff's resting hold: the forearm level, the wrist bent down
        rest[names[1]], rest[names[2]] = [70, 0, 0], [-60, 0, 0]
    best = [(c + .4 * trans(rest, p), [i]) for i, (c, p, v) in enumerate(cands[0])]
    for k in range(1, len(cands)):
        best = [min((b + c + 2 * trans(cands[k - 1][path[-1]][1], p), path + [i]) for b, path in best)
                for i, (c, p, v) in enumerate(cands[k])]
    tot, path = min((b + .4 * trans(cands[-1][pt[-1]][1], rest), pt) for b, pt in best)
    print(f"{s} {mode}: total {tot:.2f} keys", [round(cands[k][i][0], 2) for k, i in enumerate(path)], "ways",
          [round(trans(cands[k][path[k]][1], cands[k + 1][path[k + 1]][1]), 2) for k in range(len(path) - 1)])
    return [tuple(round(v, 1) for v in cands[k][i][2]) for k, i in enumerate(path)]


def keys(rows, weapon, arms):
    """rows: (t, name, ease, root, waist, off, elbow, palm, rAnk, lAnk, look); weapon: (grip, elevation, yaw) per row."""
    out = []
    for i, (t, n, e, root, waist, off, elb, palm, rank, lank, look) in enumerate(rows):
        sp = {"pose": {"root": root, "waist": waist}, "rAnk": rank, "lAnk": lank, "look": look}
        if arms:
            for s in "rl":
                a = arms[s][i]
                sp["pose"].update({s + "Shoulder": list(a[:3]), s + "Elbow": [a[3], 0, 0], s + "Wrist": [a[4], 0, a[5]]})
        else:
            sp.update(arm=weapon[i], off=off, elb=elb, palm=palm)
        out.append((t, n, e, sp))
    return out


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        left = solve(sp["KEYS"], "l", None)
        s = {"W": {"r": solve(sp["KEYS"], "r", "forward"), "l": left},
             "S": {"r": solve(sp["VARIANTS"][0]["keys"], "r", "upright"), "l": left}}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {s}", src, flags=re.M))
