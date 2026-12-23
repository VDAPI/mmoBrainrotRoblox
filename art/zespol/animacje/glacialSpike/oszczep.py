"""Both arms of the Glacial Spike specs: like fireball/ramiona.py (many solutions per key, the cleanest chain), but the
chain starts and ends in the held weapon's real rest grip and the keys of the loop share one pair of arms.

    python3 art/zespol/animacje/glacialSpike/oszczep.py SPEC.py...   then kin.py build     (writes ARMS into the spec)

SAME in the spec = the loop's keys (one solution for all of them)."""
import contextlib
import io
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../../../../tools/anim/film"), os.path.join(HERE, "../fireball"),
                os.path.join(HERE, "../iceBarrier")]
import kin  # noqa: E402
from kin import AXIS, ap, d2, descend  # noqa: E402
from ramiona import clip  # noqa: E402

REST = {"forward": (12, 0, 8, 55, -27, 0), "upright": (8, 0, 10, 82, -60, 0), None: (0, 0, 0, 0)}
WRIST = {"forward": -27, "upright": -80, None: 0}  # the real rest wrist (Data/WeaponLooks.REST_POSES)
LIM = [(-90, 180), (-120, 120), (-130, 130), (0, 140), (-60, 60), (-60, 60)]


def solve(ks, s, mode, same):
    random.seed(7)
    names = [s + "Shoulder", s + "Elbow", s + "Wrist"]
    x = .96 * kin.side_x(s)
    n = 6 if mode else 4

    def put(pose, v):
        return dict(pose, **{names[0]: v[:3], names[1]: [v[3], 0, 0], names[2]: [v[4], 0, v[5]] if n == 6 else [0, 0, 0]})

    poses, cands = [], []
    for i, (t, _, _, sp) in enumerate(ks):
        with contextlib.redirect_stdout(io.StringIO()):
            poses.append(kin.solve("x", {k: v for k, v in sp.items() if k not in ("arm", "off")}, mode or "forward", "r", False))
        if i in same[1:]:
            cands.append(cands[same[0]])
            continue
        pose = poses[i]
        f = kin.chain(pose, names)
        target = sp["arm"][0] if mode else sp["off"]
        want = kin.direction(*sp["arm"][1:3]) if mode else None

        def cost(v):
            m = f([v[:3], [v[3]], [v[4], 0, v[5]] if mode else [0, 0, 0]])
            return d2(ap(m, (x, -.16, -.01)), target) + (d2(ap(m, AXIS[mode], 0), want) if mode else 0)

        found = []
        rest = list(REST[mode])
        for k in range(70):
            v = rest if k == 0 else [random.uniform(*q) for q in LIM[:n]]
            v, c = descend(lambda q: cost(q) + 1e-6 * d2(q, rest), list(v), LIM[:n], (16, 8, 4, 2, 1))
            found.append((c * 6 + clip(put(pose, v), s, mode) * 3, v))
        for _, w in cands[-1][:18] if cands else ():  # the same way of bending as the key before
            for pull in (3e-5, 1e-4) if mode else ():
                v, _ = descend(lambda q: cost(q) + pull * d2(q, w), list(w), LIM[:n], (16, 8, 4, 2, 1))
                found.append((cost(v) * 6 + clip(put(pose, v), s, mode) * 3, v))
        found.sort(key=lambda r: r[0])
        cands.append(found[:60])

    def spot(p):
        m = kin.worlds(p)[names[2]]
        g = ap(m, (x, -.16, -.01))
        return g + ([a + b * 1.2 for a, b in zip(g, ap(m, AXIS[mode], 0))] if mode else ap(kin.worlds(p)[names[1]], (x, .8, 0)))

    def way(p, q, end=0):
        """Extra length of the hand's and the weapon's way over the straight one, the fastest step, the clipping.
        end 1 / -1: out of / back into the rest grip, blended like SkillPose.withGrip."""
        rest = put({}, (*REST[mode][:4], WRIST[mode], 0))
        a = spot(home if end > 0 else p)
        last, long, top, pen = a, 0, 0, 0
        for u in (.2, .4, .6, .8, 1):
            if end:
                w, o = (u, q) if end > 0 else (1 - u, p)
                m = {j: [y * w * w + z * (1 - w) for y, z in zip(o[j], rest.get(j, [0] * 4))] for j in o}
            else:
                m = {j: [y + (z - y) * u for y, z in zip(p.get(j, [0] * len(q[j])), q[j])] for j in q}
            now = spot(m)
            step = math.dist(now[:3], last[:3]) + math.dist(now[3:], last[3:])
            long, top = long + step, max(top, step)
            pen += clip(m, s, mode) if u < 1 else 0
            last = now
        return long - math.dist(a[:3], last[:3]) - math.dist(a[3:], last[3:]) + top * .6 + pen * 2 + 1e-5 * sum(
            d2(p.get(j, [0] * 3)[:len(q[j])], q[j]) for j in names)

    free = {j: [0] * len(v) for j, v in poses[0].items()}
    home = put(free, (*REST[mode][:4], WRIST[mode], 0))
    best = [(c + way(home, put(poses[0], v), 1), [i]) for i, (c, v) in enumerate(cands[0])]
    for k in range(1, len(ks)):
        if k in same[1:]:
            best = [(b, p + [p[-1]]) for b, p in best]
            continue
        prev = [put(poses[k - 1], v) for _, v in cands[k - 1]]
        best = [min(((b + c + 1.7 * way(prev[p[-1]], put(poses[k], v)), p + [i]) for b, p in best), key=lambda r: r[0])
                for i, (c, v) in enumerate(cands[k])]
    tot, path = min(((b + way(put(poses[-1], cands[-1][p[-1]][1]), home, -1), p) for b, p in best), key=lambda r: r[0])
    vs = [cands[k][i][1] for k, i in enumerate(path)]
    print(f"{s} {mode}: {tot:.2f} keys", [round(cands[k][i][0], 2) for k, i in enumerate(path)], "ways",
          [round(way(put(poses[k], vs[k]), put(poses[k + 1], vs[k + 1])), 2) for k in range(len(vs) - 1)])
    return [tuple(round(a, 1) for a in v) for v in vs]


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        src = open(spec).read()
        sp = {"__file__": os.path.abspath(spec)}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        s = {}
        for name, ks, mode in (("W", sp["KEYS"], "forward"), ("S", sp["VARIANTS"][0]["keys"], "upright")):
            print("==", spec[-12:], name)
            s[name] = {"r": solve(ks, "r", mode, sp["SAME"]), "l": solve(ks, "l", None, sp["SAME"])}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {s}", src, flags=re.M))
