"""Pose helper of the tempest specs: both arms from hand / elbow / aim targets, the cleanest path between the keys (numpy:
seconds instead of the minutes of stormArmor/burza.py, whose rows, legs, keys() and film measure it uses).

    python3 art/zespol/animacje/tempest/nawalnica.py SPEC.py...    writes ARMS into the spec; then tools/anim/film/kin.py build
    python3 art/zespol/animacje/tempest/nawalnica.py FILM.json     measures a dump.luau film (use fps 120)

A spec has ROWS (burza.py) and R / L, one dict per row: hand = offset from its own shoulder in world axes (so the reach stays
honest however low the crouch or high the leap), elb = where the elbow should be (same way), handS / elbS = for the staff;
wand / staff = the weapon's (elevation, yaw)."""
import math
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor"))
import burza  # noqa: E402
from burza import kin, keys, measure  # noqa: E402,F401

_body = burza.body


def body(row):
    """burza.body with the head kept half upright when the body tips to a side."""
    pose = _body(row)
    pose["neck"][2] = -.55 * (row[3][2] + row[4][2])
    return pose


burza.body = body
LO, HI = np.array([-180, -180, -180, 0, -60, -60.]), np.array([180, 180, 180, 145, 60, 60.])
SPAN = {"forward": (.15, 1.35), "upright": (-2.1, 2.3)}
REST = {"forward": [12, 0, 8, 55, -27, 0], "upright": [8, 0, 10, 82, -80, 0]}  # Data/WeaponLooks.REST_POSES


def turn(v):
    a = np.radians(v)
    (cx, cy, cz), (sx, sy, sz) = np.cos(a).T, np.sin(a).T
    return np.stack([np.stack([cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx], -1),
                     np.stack([cx * sz, cx * cz, -sx], -1), np.stack([-sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx], -1)], -2)


def fk(M, x, s):
    """M: the waist's world (3x4 or Nx3x4), x: Nx6 -> elbow, wrist, fist, grip points and the hand's rotation."""
    k, z = kin.side_x(s), np.zeros(len(x))
    R, T = M[..., :3], M[..., 3]
    at = lambda Q, p, v: p + np.einsum("...ij,j->...i", Q, np.array(v, float))
    p = np.broadcast_to(at(R, T, (.95 * k, 1.37, 0)), (len(x), 3))
    A = R @ turn(x[:, :3])
    e = at(A, p, (.01 * k, -.57, 0))
    B = A @ turn(np.stack([x[:, 3], z, z], -1))
    w = at(B, e, (0, -.72, 0))
    C = B @ turn(np.stack([x[:, 4], z, x[:, 5]], -1))
    return e, w, at(B, e, (0, -.38, 0)), at(C, w, (0, -.24, -.01)), C


def clip(W, x, s, mode):
    """W: worlds of neck, waist, root, hips, knees (each 3x4 or Nx3x4)."""
    e, w, f, g, C = fk(W["waist"], x, s)
    pts, fat = [g, w, f], [.05, .05, .05]
    if mode:
        d = C @ np.array(kin.AXIS[mode], float)
        a, b = SPAN[mode]
        for i in range(15):
            pts.append(g + d * (a + (b - a) * i / 14))
            fat.append(.12)
    q, m = np.stack(pts, 1), np.array(fat)
    into = lambda j: np.einsum("...ji,...nj->...ni", W[j][..., :3], q - W[j][..., 3][..., None, :])
    pos = lambda v: np.maximum(0, v)
    pen = pos(.68 + m - np.linalg.norm(into("neck") - [0, 2.45, 0], axis=-1))
    t = into("waist")
    pen = pen + pos(np.minimum(np.minimum(.72 + m - abs(t[..., 0]), .4 + m - abs(t[..., 2])), .75 - abs(t[..., 1] - 1.05)))
    t = into("root")
    pen = pen + pos(np.minimum(np.minimum(.62 + m - abs(t[..., 0]), .4 + m - abs(t[..., 2])), .4 - abs(t[..., 1] - .1)))
    for leg in "rl":
        for j, lo, hi in (("Hip", -1.02, 0), ("Knee", -1.95, -1.02)):
            v = into(leg + j)
            pen = pen + np.where((v[..., 1] > lo) & (v[..., 1] < hi), pos(.26 + m / 2 - np.hypot(v[..., 0] - kin.side_x(leg) * .34, v[..., 2])), 0)
    return (pen + pos(-2.15 - q[..., 1])).sum(-1)


def world(pose):
    return {j: np.array(m) for j, m in kin.worlds(pose).items()}


def solve(rows, col, s, mode, keep=60, tries=360):
    rng = np.random.default_rng(4)
    kind, aimed = ("S" if mode == "upright" else ""), mode if s == "r" else None
    bodies, cands = burza.bodies(rows), []
    for row, pose, a in zip(rows, bodies, col):
        W = world(pose)
        sh = W["waist"] @ np.array([.95 * kin.side_x(s), 1.37, 0, 1])
        hand = sh + np.array(a.get("hand" + kind, a["hand"]))
        elb = a.get("elb" + kind, a.get("elb"))
        want = np.array(kin.direction(*a["staff" if kind else "wand"])) if aimed else None

        def res(x):
            e, _, _, g, C = fk(W["waist"], x, s)
            r = [g - hand, x[:, 4:5] * 1e-3, x[:, 5:] * 1.6e-3, x[:, :4] * 3e-4]
            if aimed:
                r.append(1.3 * (C @ np.array(kin.AXIS[mode], float) - want))
            if elb:
                r.append(.35 * (e - sh - np.array(elb)))
            return np.concatenate(r, 1)

        x = np.stack([rng.uniform(-90, 175, tries), rng.uniform(-110, 110, tries), rng.uniform(-110, 110, tries),
                      rng.uniform(5, 120, tries), rng.uniform(-50, 50, tries), rng.uniform(-30, 30, tries)], 1)
        if cands:  # and from the ways before
            x = np.concatenate([x, cands[-1][1]])
        r, lam = res(x), np.full(len(x), 1e-3)
        c = (r ** 2).sum(1)
        for _ in range(45):
            J = np.stack([(res(np.clip(x + h, LO - 1, HI + 1)) - r) / .5 for h in np.eye(6) * .5], 2)
            H = np.einsum("nki,nkj->nij", J, J)
            H = H + lam[:, None, None] * np.eye(6) * 1e-2 + 1e-9 * np.eye(6)
            y = np.clip(x - np.linalg.solve(H, np.einsum("nki,nk->ni", J, r)[..., None])[..., 0], LO, HI)
            q = res(y)
            d = (q ** 2).sum(1)
            ok = d < c
            x[ok], r[ok], c[ok] = y[ok], q[ok], d[ok]
            lam = np.where(ok, lam * .4, lam * 5).clip(1e-7, 1e4)
        cost = 12 * c + 3 * clip(W, x, s, aimed)
        order, pick = np.argsort(cost), []
        for i in order:
            if all(((x[i] - x[j]) ** 2).sum() > 40 for j in pick[-25:]):
                pick.append(i)
            if len(pick) == keep:
                break
        cands.append((cost[pick], x[pick]))
        e, _, _, g, C = fk(W["waist"], x[pick[:1]], s)
        miss = np.linalg.norm(g[0] - hand)
        off = math.degrees(math.acos(np.clip((C[0] @ np.array(kin.AXIS[mode], float)) @ want, -1, 1))) if aimed else 0
        if miss > .15 or off > 10 or cost[pick[0]] > .8:
            print(f"  !! {s}{kind} {row[0]:.2f}: best misses {miss:.2f}, aim off {off:.0f}, cost {cost[pick[0]]:.2f}")

    def trans(p0, xa, p1, xb, rest=False):
        """All pairs: does the hand go straight, does the weapon turn the short way, does anything enter the body."""
        na, nb = len(xa), len(xb)
        A, B = np.repeat(xa, nb, 0), np.tile(xb, (na, 1))
        w0, w1 = world(p0), world(p1)
        ga, Ca = fk(w0["waist"], A, s)[3::1]
        gb, Cb = fk(w1["waist"], B, s)[3::1]
        out = 3e-5 * ((A - B) ** 2).sum(1)
        for u in (.12, .3, .5, .7, .88):
            m = {j: [a + (b - a) * u for a, b in zip(p0[j], p1[j])] for j in p1}
            W, X = world(m), A + (B - A) * u
            g, C = fk(W["waist"], X, s)[3::1]
            out += .4 * ((g - ga - (gb - ga) * u) ** 2).sum(1)
            if aimed:
                ax = np.array(kin.AXIS[mode], float)
                mid = Ca @ ax * (1 - u) + Cb @ ax * u
                mid /= np.linalg.norm(mid, axis=1, keepdims=True) + 1e-6
                out += .6 * ((C @ ax - mid) ** 2).sum(1)
            out += 3 * clip(W, X, s, aimed)
        return out.reshape(na, nb)

    zero = {j: [0] * len(v) for j, v in bodies[0].items()}
    rest = np.array([REST[mode] if s == "r" else [0] * 6], float)
    best, back = cands[0][0] + 1.5 * trans(zero, rest, bodies[0], cands[0][1])[0], []
    for i in range(1, len(rows)):
        t = best[:, None] + 2 * trans(bodies[i - 1], cands[i - 1][1], bodies[i], cands[i][1])
        back.append(t.argmin(0))
        best = t.min(0) + cands[i][0]
    best = best + 1.5 * trans(bodies[-1], cands[-1][1], zero, rest)[:, 0]
    path = [int(best.argmin())]
    for b in reversed(back):
        path.insert(0, int(b[path[0]]))
    xs = [cands[i][1][j] for i, j in enumerate(path)]
    print(f"{s} {mode}: total {best.min():.2f} keys", [round(float(cands[i][0][j]), 2) for i, j in enumerate(path)], "ways",
          [round(float(trans(bodies[i], xs[i][None], bodies[i + 1], xs[i + 1][None])[0, 0]), 2) for i in range(len(rows) - 1)])
    return [tuple(round(float(v), 1) for v in x) for x in xs]


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        if spec.endswith(".json"):
            measure(spec)
            continue
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        out = {k: {"r": solve(sp["ROWS"], sp["R"], "r", mode), "l": solve(sp["ROWS"], sp["L"], "l", mode)}
               for k, mode in (("W", "forward"), ("S", "upright"))}
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", src, flags=re.M))
