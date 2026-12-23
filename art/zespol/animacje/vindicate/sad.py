"""Pose helper of animacje.vindicate: intercept/oslona.py (sword, shield, body, feet on the ground), but a leg given as an ankle
("rAnk" / "lAnk") is left to kin.py: body B has no ankle joint, so a nearly straight standing leg looks better flat than on its toes.
"rFoot" / "lFoot" stay as in frostTrap/noga.py.
swing(): the sword arm of all keys improved together (7 angles a key, the wrist also turns sideways), measured between the keys
too, so a fast backhand keeps its height instead of dipping while the game mixes joint angles."""
import math
import sys

sys.path.insert(0, "art/zespol/animacje/intercept")
import kin  # noqa: E402
import numpy as np  # noqa: E402
import oslona  # noqa: E402  (adds the folders of the next two)
import noga  # noqa: E402
import tarcza  # noqa: E402
import taran  # noqa: E402


ARM = [(-90, 180), (-178, 178), (-178, 178), (0, 140), (-57, 57), (-57, 57), (-57, 57)]


def put(pose, x):
    x = [float(v) for v in x]
    pose["rShoulder"], pose["rElbow"], pose["rWrist"] = x[:3], [x[3], 0, 0], [x[4], x[6], x[5]]


def swing(poses, goals, X=None, us=(.25, .5, .75), rounds=150, straight=.6):
    n, lo, hi = len(poses), *(np.array(v, float) for v in zip(*ARM))
    grips = [np.array(g[0], float) for g in goals]
    aims = [np.array(kin.direction(*g[1:3])) for g in goals]
    X = np.array(X if X is not None else [[*p["rShoulder"], p["rElbow"][0], p["rWrist"][0], p["rWrist"][2], p["rWrist"][1]] for p in poses])
    flats = [np.array(taran.facing(kin.direction(*g[1:3]))) * g[3] for g in goals]
    mid = {(i, u): {j: [a + (b - a) * u for a, b in zip(poses[i][j], poses[i + 1][j])] for j in ("root", "waist")}
           for i in range(n - 1) for u in us}

    def hand(body, x):
        p = {"root": body["root"], "waist": body["waist"]}
        put(p, x)
        m = kin.worlds(p)["rWrist"]
        return np.array(kin.ap(m, taran.OFF["r"])), np.array(kin.ap(m, (0, 0, -1), 0)), np.array(kin.ap(m, (1, 0, 0), 0))

    def at(i, x):
        g, d, f = hand(poses[i], x)
        sgn = 1 if f @ flats[i] >= 0 else -1
        k = goals[i][3]
        return np.concatenate([1.2 * (g - grips[i]), 1.1 * (d - aims[i]), .25 * (k * sgn * f - flats[i]), .0025 * x[4:],
                               [.003 * max(0, x[3] - 115)]])

    def way(i, x, y):
        out = [.0007 * (y - x)]
        for u in us:
            g, d, _ = hand(mid[i, u], x + (y - x) * u)
            e = aims[i] + (aims[i + 1] - aims[i]) * u
            out += [straight * (g - grips[i] - (grips[i + 1] - grips[i]) * u), .4 * (d - e / np.linalg.norm(e))]
        return np.concatenate(out)

    def res(X):
        return [at(i, X[i]) for i in range(n)] + [way(i, X[i], X[i + 1]) for i in range(n - 1)]

    X = np.clip(X, lo, hi)
    R, damp = res(X), 1e-3
    for _ in range(rounds):
        flat = np.concatenate(R)
        off = np.cumsum([0] + [len(r) for r in R])
        J = np.zeros((len(flat), 7 * n))
        for i in range(n):
            for k in range(7):
                Y = X[i].copy()
                Y[k] += .05
                for b, new in [(i, at(i, Y))] + ([(n + i, way(i, Y, X[i + 1]))] if i < n - 1 else []) + (
                        [(n + i - 1, way(i - 1, X[i - 1], Y))] if i else []):
                    J[off[b]:off[b + 1], 7 * i + k] = (new - R[b]) / .05
        grad = J.T @ flat
        x, step = X.ravel(), np.zeros(7 * n)
        free = ~(((x <= np.tile(lo, n)) & (grad > 0)) | ((x >= np.tile(hi, n)) & (grad < 0)))
        step[free] = np.linalg.solve(J[:, free].T @ J[:, free] + damp * np.eye(int(free.sum())), -grad[free])
        Y = np.clip(X + (step * min(1, 20 / max(1e-9, np.abs(step).max()))).reshape(n, 7), lo, hi)
        Q = res(Y)
        q = np.concatenate(Q)
        if q @ q < flat @ flat - 1e-9:
            X, R, damp = Y, Q, max(damp * .3, 1e-7)
        else:
            damp *= 5
            if damp > 1e3:
                break
    return X, float(sum(r @ r for r in R))


def ends(X, keys):
    """How much further than straight the sword hand goes from rest to the first key and home from the last one: between two
    ways that are as good through the swing, the one that does not whirl the arm at the start or the end."""
    out = 0
    for x, (*_, sp) in ((X[0], keys[0]), (X[-1], keys[-1])):
        way = []
        for u in np.linspace(0, 1, 9):
            p = {j: [v * u for v in sp["pose"][j]] for j in ("root", "waist")}
            put(p, np.array(x) * u)
            way.append(kin.grip(p))
        out += sum(math.dist(a, b) for a, b in zip(way, way[1:])) - math.dist(way[0], way[-1])
    return out


def solve(keys, fresh=(), straight=.6):
    """fresh: keys whose arm is also tried as the start of every other key (one way of the arm through the whole swing)."""
    goals = [(*sp["arm"], sp.pop("face", 1)) for *_, sp in keys]
    runs = []
    for tie in (1.0, 8.0):
        ks = tarcza.solve_keys(keys, tie)
        runs.append((*swing([sp["pose"] for *_, sp in ks], goals, straight=straight), ks))
        print("swing", tie, round(runs[-1][1], 3))
    for k in fresh:
        for X, _, ks in runs[:2]:
            runs.append((*swing([sp["pose"] for *_, sp in ks], goals, [X[k]] * len(ks), straight=straight), ks))
            print("swing", k, round(runs[-1][1], 3))
    for r in runs:
        print("run", round(r[1], 2), "ends", round(ends(r[0], r[2]), 2), [round(float(v)) for v in r[0][0][:3]], [round(float(v)) for v in r[0][-1][:3]])
    X, _, keys = min(runs, key=lambda r: r[1] + .6 * ends(r[0], r[2]))
    for x, (t, _, _, sp), g in zip(X, keys, goals):
        put(sp["pose"], x)
        a = kin.aim(sp["pose"])
        print(f"  {t:.3f} swing hand off {math.dist(kin.grip(sp['pose']), g[0]):.2f} aim {a[1]:.0f} {a[2]:.0f} arm {[round(float(v)) for v in x]}")
    near = {"r": [0, 0, 0], "l": [0, 0, 0]}
    for t, _, _, sp in keys:
        pose, line = sp["pose"], f"  {t:.3f}"
        for s in "rl":
            foot = sp.pop(s + "Foot", None)
            if foot is None:
                ank = sp.pop(s + "Ank")
                foot = dict(air=ank, out=sp.pop(s + "Out", 10))
            miss = noga.leg(pose, s, foot)
            pose[s + "Hip"] = near[s] = [float(a) for a in oslona.calm(pose, s, near[s])]
            pts = noga.sole(pose, s)
            line += (f" | {s} miss {miss:.2f} bend {pose[s + 'Knee'][0]:.0f} toes {pts[0][1]:.2f} heel {pts[2][1]:.2f}"
                     f" z {(pts[0][2] + pts[2][2]) / 2 + .15:.2f}" + ("  !!" if miss > .05 or pose[s + "Knee"][0] > 119 else ""))
        print(line, "clip", tarcza.clip({**pose, "neck": kin.neck_to(pose, (0, 0))}))
    return keys
