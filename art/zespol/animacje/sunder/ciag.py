"""Both arms of animacje.sunder solved as one movement. charge/taran.py finds the ways (elbow in, out...) to reach every
key; this picks the chain of ways and moves all keys together until the hilt and the point also travel straight BETWEEN
the keys (the game mixes joint angles, so a pose that is right at two keys can throw the blade up in the middle) and the
left hand stays on the grip all the way. "flat": 1 / -1 = which side of the blade the camera sees (True = whichever is nearer).
solve(KEYS) takes taran.solve_keys's key spec (mode "two");
"soft": True marks a key on the way, whose hilt may pass beside the target as long as the blade points right."""
import math
import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, "art/zespol/animacje/charge")
import numpy as np  # noqa: E402
import taran  # noqa: E402
from taran import OFF, kin  # noqa: E402

LIM = [(-180, 180), (-180, 180), (-180, 180), (0, 140), (-60, 60), (-60, 60)]
LO, HI = (np.array(v, float) for v in zip(*LIM))
MID = (.2, .4, .6, .8)


def _q(v):
    """CFrame.fromEulerAnglesYXZ of rows of degrees."""
    c, s = np.cos(np.radians(v)), np.sin(np.radians(v))
    (cx, cy, cz), (sx, sy, sz) = c.T, s.T
    return np.stack([np.stack([cy * cz + sy * sx * sz, sy * sx * cz - cy * sz, sy * cx], -1),
                     np.stack([cx * sz, cx * cz, -sx], -1),
                     np.stack([cy * sx * sz - sy * cz, sy * sz + cy * sx * cz, cy * cx], -1)], -2)


def hand(base, s, x):
    """Rows of six angles -> the grip, the weapon's direction, the blade's thin axis."""
    n = np.zeros(len(x))
    sh, el, wr = (np.array(kin.P[s + j]) for j in ("Shoulder", "Elbow", "Wrist"))
    a, b, c = _q(x[:, :3]), _q(np.stack([x[:, 3], n, n], -1)), _q(np.stack([x[:, 4], n, x[:, 5]], -1))
    ab = a @ b
    r = base[:, :3] @ (ab @ c)
    p = sh + a @ (el - sh) + ab @ (wr - el) + (ab @ c) @ (np.array(OFF[s]) - wr)
    return p @ base[:, :3].T + base[:, 3], -r[:, :, 2], r[:, :, 0]


def relax(x, key, seg, rounds=80):
    n, eye = len(x), np.vstack([np.zeros(6), np.eye(6) * .05])

    def value(x):
        return sum(float((key(i, x[i:i + 1]) ** 2).sum()) for i in range(n)) + sum(
            float((seg(i, x[i:i + 1], x[i + 1:i + 2]) ** 2).sum()) for i in range(n - 1))

    cost, damp = value(x), 1e-3
    for _ in range(rounds):
        h, g = np.zeros((6 * n, 6 * n)), np.zeros(6 * n)

        def add(blocks, r):
            for i, a in blocks:
                g[6 * i:6 * i + 6] += a.T @ r
                for j, b in blocks:
                    h[6 * i:6 * i + 6, 6 * j:6 * j + 6] += a.T @ b

        for i in range(n):
            k = key(i, x[i] + eye)
            add([(i, ((k[1:] - k[0]) / .05).T)], k[0])
        for i in range(n - 1):
            same = np.repeat(x[i:i + 2, None], 7, 1)
            p, q = seg(i, x[i] + eye, same[1]), seg(i, same[0], x[i + 1] + eye)
            add([(i, ((p[1:] - p[0]) / .05).T), (i + 1, ((q[1:] - q[0]) / .05).T)], p[0])
        won = False
        while damp < 1e4:
            step = np.linalg.solve(h + damp * np.diag(np.diag(h) + 1e-6), -g).reshape(n, 6)
            y = np.clip(x + np.clip(step, -20, 20), LO, HI)
            c = value(y)
            if c < cost - 1e-6:
                won, x, damp, cost = True, y, damp * .3, c
                break
            damp *= 5
        if not won:
            break
    return x, cost


def chain(cands, key, seg, keep=6):
    """Every candidate and its twin (the same pose, other angles); the best chains through all keys."""
    rows = []
    for i, cs in enumerate(cands):
        row = list(cs)
        for c in cs:
            t = c.copy()
            t[0], t[1], t[2] = (180 - c[0] if c[0] >= 0 else -180 - c[0]), c[1] - math.copysign(180, c[1]), \
                c[2] - math.copysign(180, c[2])
            row.append(t)
        rows.append(np.array(row))
    cost = [(key(0, rows[0]) ** 2).sum(1) + 2e-5 * (rows[0][:, :3] ** 2).sum(1)]
    back = []
    for i in range(1, len(rows)):
        a, b = rows[i - 1], rows[i]
        m = np.array([(seg(i - 1, a, np.repeat(y[None], len(a), 0)) ** 2).sum(1) for y in b])
        tot = m + cost[-1][None]
        back.append(tot.argmin(1))
        cost.append(tot.min(1) + (key(i, b) ** 2).sum(1))
    end = cost[-1] + 2e-5 * (rows[-1][:, :3] ** 2).sum(1)
    out = []
    for k in np.argsort(end)[:keep]:
        idx = [k]
        for b in reversed(back):
            idx.append(b[idx[-1]])
        out.append(np.array([rows[i][j] for i, j in enumerate(reversed(idx))]))
    return out


def solve(keys, back=.38, flat=.2, aim=2.2):
    keys = [(t, n, e, dict(sp)) for t, n, e, sp in keys]
    pose = [taran.body(sp.pop("root"), sp.pop("chest")) for *_, sp in keys]
    arm, left, turned = ([sp.pop(k, None) for *_, sp in keys] for k in ("arm", "left", "flat"))
    soft = [.6 if sp.pop("soft", None) else 1 for *_, sp in keys]
    n = len(keys)
    goal = [np.array(a[0], float) for a in arm]
    want = [np.array(kin.direction(*a[1:])) for a in arm]
    side = [0 if f is None or f is True else f for f in turned]
    face = [np.array(taran.facing(w)) if f else None for w, f in zip(want, turned)]

    def world(p):
        return np.array(kin.worlds(p)["waist"], float)

    base = [world(p) for p in pose]
    path = [[world({j: [m + (k - m) * u for m, k in zip(pose[i][j], pose[i + 1][j])] for j in ("root", "waist")})
             for u in MID] for i in range(n - 1)]

    def ends(i, x):  # the grip is blended in and out at the ends: stay near the rest arm there
        far = x[:, :3] - np.array([12, 0, 8])
        return .004 * far if i in (0, n - 1) else 0 * far

    def key(i, x):
        g, d, f = hand(base[i], "r", x)
        r = [soft[i] * (g - goal[i]), aim * (d - want[i]), .002 * x[:, 5:], .003 * np.maximum(0, x[:, 3:4] - 115),
             .006 * np.minimum(0, x[:, 3:4] - 14), ends(i, x)]
        if face[i] is not None:
            c = side[i] or np.where(f @ face[i] >= 0, 1, -1)[:, None]
            r.append(flat * (f - c * face[i]))
        return np.concatenate(r, 1)

    def seg(i, x, y):
        r = [.0012 * (y - x)]
        for u, b in zip(MID, path[i]):
            g, d, f = hand(b, "r", x + (y - x) * u)
            if face[i] is not None and face[i + 1] is not None and side[i] == side[i + 1]:  # never through the edge: the blade would blink
                t = face[i] + (face[i + 1] - face[i]) * u
                r.append(.7 * flat * (f - (side[i] or np.where(f @ t >= 0, 1, -1)[:, None]) * t))
            e = want[i] + (want[i + 1] - want[i]) * u
            r += [.5 * min(soft[i:i + 2]) * (g - goal[i] - (goal[i + 1] - goal[i]) * u), 1.2 * (d - e / np.linalg.norm(e))]
        return np.concatenate(r, 1)

    def pick(s, key, seg, cands):
        best = min((relax(x, key, seg) for x in chain(cands, key, seg)), key=lambda r: r[1])
        x = best[0]
        rough = [float((seg(i, x[i:i + 1], x[i + 1:i + 2]) ** 2).sum()) for i in range(n - 1)]
        print(f"  {s} arm: cost {best[1]:.3f}, between keys", *(f"{keys[i][0]:.2f}:{r:.2f}" for i, r in enumerate(rough) if r > .03))
        print("   ", *(f"{k[0]}:{a[:4].round()}" for k, a in zip(keys, x)))
        return best[0]

    xr = pick("right", key, seg, [[x for _, x in taran.candidates(p, "r", list(g), (0, 0, -1), list(w), f)]
                                  for p, g, w, f in zip(pose, goal, want, [None if f is None else list(f) for f in face])])
    hilt = []
    for i in range(n):
        g, d, _ = hand(base[i], "r", xr[i:i + 1])
        hilt.append(np.array(left[i], float) if left[i] else (g - back * d)[0])

    def lkey(i, x):
        return np.concatenate([hand(base[i], "l", x)[0] - hilt[i], .002 * x[:, 4:], .001 * x[:, 1:2],
                               .006 * np.minimum(0, x[:, 3:4] - 14), .003 * np.maximum(0, x[:, 3:4] - 115), ends(i, x)], 1)

    def lseg(i, x, y):
        r = [.0012 * (y - x)]
        for u, b in zip(MID, path[i]):
            if left[i] or left[i + 1]:
                to = hilt[i] + (hilt[i + 1] - hilt[i]) * u
            else:
                g, d, _ = hand(b, "r", (xr[i] + (xr[i + 1] - xr[i]) * u)[None])
                to = (g - back * d)[0]
            r.append(.6 * (hand(b, "l", x + (y - x) * u)[0] - to))
        return np.concatenate(r, 1)

    xl = pick("left", lkey, lseg, [[x for _, x in taran.candidates(p, "l", list(h), (0, 0, -1), None, None)]
                                   for p, h in zip(pose, hilt)])
    for (t, _, _, sp), p, a, b, g, h, w, bs in zip(keys, pose, xr, xl, goal, hilt, want, base):
        gr, d, _ = hand(bs, "r", a[None])
        m = np.linalg.norm(hand(bs, "l", b[None])[0][0] - h)
        e, bad = np.linalg.norm(gr[0] - g), math.degrees(math.acos(max(-1, min(1, float(d[0] @ w)))))
        if e > .12 or m > .1 or bad > 8:
            print(f"  .. {t:.3f} right hand {e:.2f} off, aim {bad:.0f} deg off, left hand {m:.2f} off")
        taran.put(p, "r", [float(v) for v in a])
        taran.put(p, "l", [float(v) for v in b])
        sp["pose"] = p
    return keys
