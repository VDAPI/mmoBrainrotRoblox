"""Both arms of the flameWave specs (fireball/ramiona.py with more draws); writes their angles (ARMS) into the spec.

    python3 art/zespol/animacje/flameWave/ramiona2.py SPEC.py...   then kin.py build

Differences: 80 draws and 50 candidates a key, every key also starts from the candidates of the key before (no arm that
flips over between two keys), the way in starts from the weapon's rest grip, and a key may name `palm`: the way the left
palm faces (its wrist is then solved too)."""
import contextlib
import io
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../tools/anim/film"))
import kin
from kin import AXIS, ap, chain, d2, descend, direction, side_x, worlds

SPAN = {"forward": (.15, 1.3), "upright": (-2.0, 2.2)}


def inv(m, p):
    q = [p[i] - m[i][3] for i in range(3)]
    return [sum(m[i][k] * q[i] for i in range(3)) for k in range(3)]


def inside(w, q, m, legs=True):
    h = inv(w["neck"], q)
    pen = max(0, .68 + m - math.dist(h, (0, 2.45, 0)))
    t = inv(w["waist"], q)
    pen += max(0, min(.72 + m - abs(t[0]), .38 + m - abs(t[2]), .75 - abs(t[1] - 1.05)))
    if legs:
        for s in "rl":
            for j, lo, hi in (("Hip", -1.02, 0), ("Knee", -1.95, -1.02)):
                k = inv(w[s + j], q)
                if lo < k[1] < hi:
                    pen += max(0, .26 + m / 2 - math.hypot(k[0] - side_x(s) * .34, k[2]))
    return pen + max(0, -2.15 - q[1])


def clip(p, s, mode):
    w = worlds(p)
    x = .96 * side_x(s)
    g = ap(w[s + "Wrist"], (x, -.16, -.01))
    pen = sum(inside(w, q, .05) for q in (g, ap(w[s + "Wrist"], (x, 0, 0)), ap(w[s + "Elbow"], (x, .8, 0)),
                                          ap(w[s + "Elbow"], (x, .45, 0))))
    if mode:
        d = ap(w["rWrist"], AXIS[mode], 0)
        a, b = SPAN[mode]
        pen += sum(inside(w, [g[i] + d[i] * (a + (b - a) * k / 10) for i in range(3)], .12) for k in range(11))
    return pen


def solve(keys, s, mode, right=None):
    random.seed(4)
    x = .96 * side_x(s)
    names = [s + "Shoulder", s + "Elbow", s + "Wrist"]
    cands = []
    for i, (t, n, e, sp) in enumerate(keys):
        base = {k: v for k, v in sp.items() if k not in ("arm", "off", "both", "palm")}
        with contextlib.redirect_stdout(io.StringIO()):
            pose = kin.solve("x", base, mode or "forward", "r", False)
        f = chain(pose, names)
        target = sp["arm"][0] if mode else sp.get("off")
        if right and "both" in sp:
            a, way = right[0][i], right[1]
            held = dict(pose, rShoulder=a[:3], rElbow=[a[3], 0, 0], rWrist=[a[4], 0, a[5]])
            d = kin.aim(held, "r", way)[0]
            target = [g + q * sp["both"] for g, q in zip(kin.grip(held, "r"), d)]
        wrist = pose.get(s + "Wrist", [0, 0, 0])
        want = direction(sp["arm"][1], sp["arm"][2])
        palm = None if mode else sp.get("palm")

        def cost(p):
            m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
            c = d2(ap(m, (x, -.16, -.01)), target)
            if palm:
                c += .35 * d2(ap(m, (1, 0, 0), 0), palm) + 2e-5 * (p[4] ** 2 + p[5] ** 2)
            return c + (2 * d2(ap(m, AXIS[mode], 0), want) if mode else 0)

        lim = [(-90, 180), (-90, 90), (-120, 120), (0, 140)] + ([(-60, 60), (-60, 60)] if mode or palm else [(0, 0), (0, 0)])
        found = []
        near = [v for _, _, v in cands[-1][:24]] if cands else []
        for r in range(80 + len(near)):
            x0 = [random.uniform(-60, 175), random.uniform(-80, 80), random.uniform(-90, 90), random.uniform(5, 110)]
            x0 += [random.uniform(-60, 30), random.uniform(-40, 40)] if mode or palm else [0, 0]
            if r >= 80:
                x0 = [max(a, min(b, q)) for q, (a, b) in zip(near[r - 80], lim)]
            v, c = descend(cost, x0, lim, (16, 8, 4, 2, 1))
            p = dict(pose)
            p[names[0]], p[names[1]] = v[:3], [v[3], 0, 0]
            p[names[2]] = [v[4], 0, v[5]]
            found.append((c * 12 + clip(p, s, mode) * 3 + 2e-6 * d2(v, [0] * len(v)), p, v))
        found.sort(key=lambda r: r[0])
        cands.append(found[:50])
        c = min(cost(v) for _, _, v in found[:3])
        if c > .02:
            print(f"  !! {s} {mode} {t:.2f}: best target cost {c:.3f}")

    def trans(p, q):
        w0, w1 = worlds(p), worlds(q)
        ga, gb = (ap(w[names[2]], (x, -.16, -.01)) for w in (w0, w1))
        out = 1.5e-5 * sum(d2(p[j], q[j]) for j in names)
        for u in (.2, .4, .6, .8):
            m = {j: [a + (b - a) * u for a, b in zip(p[j], q[j])] for j in q}
            w = worlds(m)
            out += d2(ap(w[names[2]], (x, -.16, -.01)), [a + (b - a) * u for a, b in zip(ga, gb)]) * .35
            if mode:
                da, db = (ap(v[names[2]], AXIS[mode], 0) for v in (w0, w1))
                mid = [a + (b - a) * u for a, b in zip(da, db)]
                k = math.sqrt(sum(a * a for a in mid)) or 1
                out += d2(ap(w[names[2]], AXIS[mode], 0), [a / k for a in mid]) * .5
            out += clip(m, s, mode) * 1.5
        return out

    rest = {j: [0] * len(v) for j, v in cands[0][0][1].items()}
    if mode:
        g = {"forward": [12, 0, 8, 55, -27, 0], "upright": [8, 0, 10, 82, -80, 0]}[mode]
        rest.update({names[0]: g[:3], names[1]: [g[3], 0, 0], names[2]: [g[4], 0, g[5]]})
    best = [(c + (1.5 if mode else .3) * trans(rest, p), [i]) for i, (c, p, v) in enumerate(cands[0])]
    for k in range(1, len(cands)):
        best = [min((b + c + trans(cands[k - 1][path[-1]][1], p), path + [i]) for b, path in best)
                for i, (c, p, v) in enumerate(cands[k])]
    tot, path = min((b + .4 * trans(cands[-1][pt[-1]][1], rest), pt) for b, pt in best)
    print(f"{s} {mode}: total {tot:.2f} keys", [round(cands[k][i][0], 2) for k, i in enumerate(path)], "ways",
          [round(trans(cands[k][path[k]][1], cands[k + 1][path[k + 1]][1]), 2) for k in range(len(path) - 1)])
    return [tuple(round(v, 1) for v in cands[k][i][2]) for k, i in enumerate(path)]


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        s = {}
        for name, keys, mode in (("W", sp["KEYS"], "forward"), ("S", sp["VARIANTS"][0]["keys"], "upright")):
            print(name)
            r = solve(keys, "r", mode)
            s[name] = {"r": r, "l": solve(keys, "l", None, (r, mode))}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {s}", src, flags=re.M))
