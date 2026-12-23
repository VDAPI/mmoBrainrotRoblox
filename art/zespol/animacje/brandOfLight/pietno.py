"""Arms of the brandOfLight specs, solved key after key from the previous key's angles (no jump to another solution
between the keys), and clip(): how deep the mace and the forearms enter the chest or the head of a filmed motion.

arm = (grip point, elevation, yaw, roll): roll = the wrist's z, a turn of the mace about its own shaft (the twist of a seal);
None leaves it to the solver. off = the free hand's grip point, or ("on", d): on the shaft, d studs ahead of the fist.
    python3 pietno.py FILM.json     clip report of a dump.luau film"""
import json
import math
import os
import sys

if "__file__" in globals() and os.path.basename(__file__) == "pietno.py":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../tools/anim/film"))
import kin  # noqa: E402

LIM = [(-90, 180), (-90, 90), (-120, 120), (0, 150), (-60, 60), (-60, 60)]
R = [[60, 0, 10, 70, -40, 0], [80, 20, -10, 20, -50, 0], [40, -20, 30, 90, -40, 0], [80, 60, 60, 60, -40, 0], [30, 0, 0, 100, -20, 0]]
L = [[60, 0, -20, 60, 0, 0], [80, -40, 0, 30, 0, 0], [40, -40, 0, 100, 0, 0], [120, 0, -20, 40, 0, 0], [-30, 0, -40, 20, 0, 0],
     [60, -60, -40, 50, 0, 0]]
CHEST = ((0, 1.05, 0), (.62, .62, .36))  # centre, half sizes at rest, moved by the waist
HEAD = ((0, 2.45, 0), (.5, .55, .5))  # moved by the neck


def depth(m, p, box):
    """How deep (studs) the world point p is inside the box carried by the joint world m."""
    d = [p[i] - m[i][3] for i in range(3)]
    q = [sum(m[i][k] * d[i] for i in range(3)) for k in range(3)]
    return min(h - abs(a - c) for a, c, h in zip(q, *box))


def inside(pose):
    w = kin.worlds(pose)
    g, d = kin.grip(pose), kin.aim(pose)[0]
    pts = [("mace", [g[i] + d[i] * s for i in range(3)], r) for s, r in ((-.3, .07), (0, .07), (.5, .07), (1, .07), (1.45, .2), (1.9, .2))]
    for s in "rl":
        a, b = kin.ap(w[s + "Elbow"], kin.P[s + "Elbow"]), kin.grip(pose, s)
        pts += [(s + "Arm", [a[i] + (b[i] - a[i]) * u for i in range(3)], .16) for u in (.4, .7, 1)]
    out = {}
    for name, p, r in pts:
        for part, j, box in (("chest", "waist", CHEST), ("head", "neck", HEAD)):
            v = depth(w[j], p, box) + r
            if v > .05:
                out[name, part] = max(v, out.get((name, part), 0))
    return out


def arm(body, s, target, aim, roll, seed, wrist=None, before=None, pull=3e-6):
    """before = (pose, grip, direction) of the previous key: halfway between the keys (the game mixes angles) the hand
    must be near the middle of the two grips and the weapon near the middle of the two aims."""
    f = kin.chain(body, [s + "Shoulder", s + "Elbow", s + "Wrist"])
    k = kin.side_x(s)
    want = aim and kin.direction(*aim)
    lim = list(LIM)
    if roll is not None:
        lim[5] = (roll, roll)
    if wrist is not None:
        lim[4] = (wrist, wrist)

    if before:
        half = {j: [(a + c) / 2 for a, c in zip(before[0].get(j, [0] * 4), body.get(j, [0] * 4))] for j in ("root", "waist")}
        fh = kin.chain(half, [s + "Shoulder", s + "Elbow", s + "Wrist"])
        pa = [*before[0][s + "Shoulder"], before[0][s + "Elbow"][0], before[0][s + "Wrist"][0], before[0][s + "Wrist"][2]]
        mid = [(a + c) / 2 for a, c in zip(before[1], target)]
        if want:
            n = [a + c for a, c in zip(before[2], want)]
            ln = max(.3, sum(a * a for a in n) ** .5)
            n = [a / ln for a in n]

    def cost(p):
        m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
        c = 2 * kin.d2(kin.ap(m, (.96 * k, -.16, -.01)), target) + pull * kin.d2(p, seed)
        if want:
            c += 2 * kin.d2(kin.ap(m, (0, 0, -1), 0), want)
        if before:
            q = [(a + b) / 2 for a, b in zip(pa, p)]
            h = fh([q[:3], [q[3]], [q[4], 0, q[5]]])
            c += .12 * max(0, kin.d2(kin.ap(h, (.96 * k, -.16, -.01)), mid) - .03)
            if want:
                c += .08 * max(0, kin.d2(kin.ap(h, (0, 0, -1), 0), n) - .03)
        full = {**body, s + "Shoulder": p[:3], s + "Elbow": [p[3]], s + "Wrist": [p[4], 0, p[5]]}
        w = kin.worlds(full)
        a, b = kin.ap(w[s + "Elbow"], kin.P[s + "Elbow"]), kin.grip(full, s)
        for u in (0, .4, .7, 1):
            c += 2 * max(0, depth(w["waist"], [a[i] + (b[i] - a[i]) * u for i in range(3)], CHEST) + .16) ** 2
        return c

    starts = []
    for p in [seed] + (R if s == "r" else L):
        p = list(p)
        if roll is not None:
            p[5] = roll
        if wrist is not None:
            p[4] = wrist
        starts.append(p)
    return min((kin.descend(cost, p, lim, (16, 8, 4, 2, 1, .5)) for p in starts), key=lambda r: r[1])[0]


def solve(keys, r=(12, 0, 8, 55, -27, 0), l=(0, 0, 0, 10, 0, 0)):
    out = []
    r, l = list(r), list(l)
    old = {"rShoulder": r[:3], "rElbow": [r[3]], "rWrist": [r[4], 0, r[5]], "lShoulder": l[:3], "lElbow": [l[3]], "lWrist": [l[4], 0, 0]}
    for t, name, ease, sp in keys:
        sp = dict(sp)
        pose = dict(sp["pose"])
        g, el, yaw, roll = sp.pop("arm")
        off, lw = sp.pop("off"), sp.pop("lw", 0)
        r = arm(pose, "r", g, (el, yaw), roll, r, None, (old, kin.grip(old), kin.aim(old)[0]))
        pose.update(rShoulder=r[:3], rElbow=[r[3], 0, 0], rWrist=[r[4], 0, r[5]])
        if off[0] == "on":
            d, h = kin.aim(pose)[0], kin.grip(pose)
            off = [h[i] + d[i] * off[1] for i in range(3)]
        l = arm(pose, "l", off, None, 0, l, lw, (old, kin.grip(old, "l")))
        pose.update(lShoulder=l[:3], lElbow=[l[3], 0, 0], lWrist=[l[4], 0, 0])
        old = pose
        miss = kin.d2(kin.grip(pose), g) ** .5, kin.d2(kin.grip(pose, "l"), off) ** .5
        if max(miss) > .1:
            print(f"  !! {t:.2f}: right misses {miss[0]:.2f}, left {miss[1]:.2f}")
        for (a, b), v in inside({**pose, "neck": kin.neck_to(pose, sp.get("look", (0, 0)))}).items():
            print(f"  !! {t:.2f}: {a} in {b} by {v:.2f}")
        out.append((t, name, ease, {**sp, "pose": pose}))
    return out


if __name__ == "__main__":
    for m in json.load(open(sys.argv[1])):
        print("==", m["id"])
        prev = None
        for i, fr in enumerate(m["frames"][:24]):
            g, (_, el, yaw) = kin.grip(fr), kin.aim(fr)
            tip = [a + 1.7 * b for a, b in zip(g, kin.aim(fr)[0])]
            jump = kin.d2(tip, prev) ** .5 if prev else 0
            prev = tip
            w = kin.worlds(fr)
            toe = [math.degrees(math.asin(kin.ap(w[j], (0, 0, -1), 0)[1])) for j in ("rKnee", "lKnee")]
            print(f"{i / m['fps']:.2f} toes {toe[0]:3.0f} {toe[1]:3.0f} aim {el:4.0f}/{yaw:4.0f} r {kin.fmt(g)} l {kin.fmt(kin.grip(fr, 'l'))} head moves {jump:.2f} "
                  f"ank {kin.fmt(kin.ankle(fr, 'r'))} {kin.fmt(kin.ankle(fr, 'l'))}", {f"{a}>{b}": round(v, 2) for (a, b), v in inside(fr).items()} or "")
