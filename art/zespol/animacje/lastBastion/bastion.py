"""Pose helper of animacje.lastBastion: one arm drives the weapon point down (or across the body), which only works with the elbow
out and high, the other arm meets the weapon and may carry a shield. Both arms have the whole wrist (7 angles) and are solved for all
keys together, so no arm takes the long way round. Body and blade facing come from charge/taran.py, body boxes from tarcza.py.

Key spec: "root": (lean, yaw, lift), "chest": (lean, yaw)     as in taran.py
          "arm": ((x, y, z), elevation, yaw)                  the weapon hand
          "flat": weight (default 0.2)                        how much the blade's flat side should face the player's camera
          "rElb", "lElb": (x, y, z)                           about where the elbow should be (a wish, not a target)
          "on": (studs along the blade, off)                  the left hand on the weapon: -0.38 on the pommel, 2.2 out on the blade;
                                                              off = (x, y, z) added to that point
          "left": (x, y, z)                                   or the left hand free
          "face": (elevation, yaw)                            where a shield on that arm would look (a wish of weight "fw", default 0.25)
Every other field (rAnk, lAnk, look) goes on to kin.py."""
import sys

sys.path[:0] = ["art/zespol/animacje/shieldSweep", "art/zespol/animacje/charge", "tools/anim/film"]
import kin  # noqa: E402
import numpy as np  # noqa: E402
import taran  # noqa: E402

LIM = [(-90, 180), (-100, 100), (-130, 130), (0, 145), (-58, 58), (-45, 45), (-58, 58)]
STARTS = [[90, 0, 0, 30, -30, 0, 0], [40, 0, 0, 60, -30, 0, 0], [-60, 30, 90, 60, -50, 0, 0], [0, 40, 90, 60, -50, 0, 0],
          [-90, 60, 90, 40, -50, 0, 0], [60, 0, 60, 60, 0, 0, 0], [30, 30, 80, 100, 0, 0, 0], [40, 30, -30, 80, -30, 0, 0],
          [90, 30, 60, 90, 0, 0, 0], [130, 0, 30, 60, -30, 0, 0], [-30, 60, 60, 80, -40, 0, 0], [10, 0, 20, 90, 0, 0, 0]]
OFF = {"r": (.96, -.16, -.01), "l": (-.96, -.16, -.01)}


def angles(x):
    return [list(x[:3]), [x[3], 0, 0], [x[4], x[5], x[6]]]


def put(pose, s, x):
    pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = angles(x)


def candidates(pose, s, g, extra=()):
    f, up = kin.chain(pose, [s + "Shoulder", s + "Elbow", s + "Wrist"]), kin.chain(pose, [s + "Shoulder"])
    lo, hi = (np.array(v, float) for v in zip(*LIM))
    tie = g.get("soft", 0)

    def res(p):
        m = f(angles(p))
        r = [a - b for a, b in zip(kin.ap(m, OFF[s]), g["at"])]
        if g.get("aim"):
            r += [1.2 * (a - b) for a, b in zip(kin.ap(m, (0, 0, -1), 0), g["aim"])]
        if g.get("flat"):
            r += [g["w"] * (a - b) for a, b in zip(kin.ap(m, (1, 0, 0), 0), g["flat"])]
        if g.get("face"):
            r += [g.get("fw", .25) * (a - b) for a, b in zip(kin.ap(m, (-1, 0, 0), 0), g["face"])]
        if g.get("elbow"):
            r += [.15 * (a - b) for a, b in zip(kin.ap(up([p[:3]]), kin.P[s + "Elbow"]), g["elbow"])]
        return np.array(r + [.0012 * p[4], .003 * p[5], .0015 * p[6], .003 * max(0, p[3] - 120), .0004 * p[1], tie * p[0]])

    k = np.array([1, 1, 1, 1, 1, 1, 1] if s == "r" else [1, -1, -1, 1, 1, -1, -1], float)
    out = []
    for st in [np.array(a, float) * k for a in STARTS] + list(extra):
        x = np.clip(st, lo, hi)
        r, damp = res(x), 1e-4
        for _ in range(60):
            jac = np.array([(res(x + h) - r) / .05 for h in np.eye(7) * .05]).T
            y = np.clip(x + np.clip(np.linalg.solve(jac.T @ jac + damp * np.eye(7), -jac.T @ r), -25, 25), lo, hi)
            q = res(y)
            if q @ q < r @ r - 1e-10:
                x, r, damp = y, q, max(damp * .3, 1e-8)
            else:
                damp *= 6
                if damp > 10:
                    break
        if not any(np.abs(x - o[1]).max() < 4 for o in out):
            out.append((float(r @ r), x))
    return sorted(out, key=lambda o: o[0])[:9]


def between(a, b, s, x, y):
    """The hand between two keys: off the straight way, turned off the short way."""
    def hand(u):
        p = {j: [m + (n - m) * u for m, n in zip(a[j], b[j])] for j in ("root", "waist")}
        put(p, s, x + (y - x) * u)
        m = kin.worlds(p)[s + "Wrist"]
        return np.array(kin.ap(m, OFF[s])), np.array(kin.ap(m, (0, 0, -1), 0)), np.array(kin.ap(m, (1, 0, 0), 0))

    p, q = hand(0), hand(1)
    c = 4e-6 * float((y - x) @ (y - x))
    for u in (.25, .5, .75):
        for w, g, v, e in zip((.3, .2, .08), hand(u), p, q):
            d = v + (e - v) * u
            if w != .3:
                d = d / max(1e-3, np.linalg.norm(d))
            c += w * float((g - d) @ (g - d))
    return c


REST = {"root": [0, 0, 0, 0], "waist": [0, 0, 0]}


def path(poses, s, goals, tie, zero):
    cand = [candidates(p, s, g) for p, g in zip(poses, goals)]
    for i in list(range(1, len(poses))) + list(range(len(poses) - 2, -1, -1)):
        for j in (i - 1, i + 1):
            if 0 <= j < len(poses):
                seen = [c[1] for c in cand[i]]
                cand[i] += [c for c in candidates(poses[i], s, goals[i], [c[1] for c in cand[j][:4]])
                            if not any(np.abs(c[1] - o).max() < 4 for o in seen)]
    zero = np.array(zero, float)
    best = [[(c + tie * between(REST, poses[0], s, zero, x), None) for c, x in cand[0]]]
    for i in range(1, len(poses)):
        best.append([min((best[-1][j][0] + c + tie * between(poses[i - 1], poses[i], s, x, y), j)
                         for j, (_, x) in enumerate(cand[i - 1])) for c, y in cand[i]])
    k = min(range(len(best[-1])), key=lambda j: best[-1][j][0] + tie * between(poses[-1], REST, s, cand[-1][j][1], zero))
    for i in range(len(poses) - 1, -1, -1):
        put(poses[i], s, cand[i][k][1])
        k = best[i][k][1]


def off(v, w):
    return float(np.degrees(np.arccos(np.clip(np.dot(v, w) / np.linalg.norm(w), -1, 1))))


def solve_keys(keys, tie=1.0, side=1):
    keys = [(t, n, e, dict(sp)) for t, n, e, sp in keys]
    poses = [taran.body(sp.pop("root"), sp.pop("chest")) for *_, sp in keys]
    right = []
    for *_, sp in keys:
        g, el, yaw = sp.pop("arm")
        d = kin.direction(el, yaw)
        right.append({"at": g, "aim": d, "elbow": sp.pop("rElb", None),
                      "w": sp.pop("flat", .2),
                      "flat": [side * a for a in taran.facing(d)]})
    path(poses, "r", right, tie, [12, 0, 8, 55, -27, 0, 0])
    left = []
    for pose, (*_, sp) in zip(poses, keys):
        at, d = kin.grip(pose, "r"), kin.aim(pose, "r")[0]
        far, add = sp.pop("on", (0, (0, 0, 0)))
        free, face = sp.pop("left", None), sp.pop("face", None)
        left.append({"at": free or [at[i] + far * d[i] + add[i] for i in range(3)], "elbow": sp.pop("lElb", None),
                     "face": face and kin.direction(*face), "fw": sp.pop("fw", .25)})
    path(poses, "l", left, tie, [0] * 7)
    for (t, _, _, sp), pose, r, l in zip(keys, poses, right, left):
        w = kin.worlds(pose)
        print(f"  {t:.2f} hand off {kin.d2(kin.grip(pose, 'r'), r['at']) ** .5:.2f} aim {off(kin.aim(pose, 'r')[0], r['aim']):3.0f}"
              f" | left off {kin.d2(kin.grip(pose, 'l'), l['at']) ** .5:.2f}"
              + (f" face {off(kin.ap(w['lWrist'], (-1, 0, 0), 0), l['face']):3.0f}" if l["face"] else "")
              + f" | blade edge-on {90 - abs(90 - off(kin.ap(w['rWrist'], (1, 0, 0), 0), np.array(taran.CAMERA))):2.0f} | elbows r {[round(a, 1) for a in kin.ap(w['rShoulder'], kin.P['rElbow'])]}"
              f" l {[round(a, 1) for a in kin.ap(w['lShoulder'], kin.P['lElbow'])]}")
        sp["pose"] = {j: [float(a) for a in v] for j, v in pose.items()}
    return keys
