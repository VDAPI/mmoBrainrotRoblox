"""Both arms of the falconDive specs: two-bone arms solved from the wrist's place and the elbow's side, each key written
with the shoulder angles nearest to the neighbouring key (nothing winds up between keys). The left arm holds the weapon.
Fields of a key, "R" / "L" = dict(...):
    hand=(x, y, z)          the wrist joint in the character frame, or point=(el, yaw, reach): along that line from the
                            shoulder (yaw + left; reach 1 = a straight arm)
    elbow=(x, y, z)         the side the elbow points to (character frame)
    wrist=(x, z)            the hand's own bend, or aim=(el, yaw): the weapon's aim; the wrist and a small turn of the
                            elbow find it (keeping the weapon out of the body)
"""
import math

import kin

UP, FORE = .57, .72  # shoulder-elbow, elbow-wrist
CHEST, HEAD, HIPS = ((-.66, .5, -.36), (.66, 1.55, .36)), ((-.5, 1.95, -.5), (.5, 2.9, .5)), ((-.6, -.4, -.36), (.6, .5, .36))
WEAPON = {"bow": [(0, y / 4, (y / 7.9) ** 2 * .5 - .3) for y in range(-8, 9)],
          "crossbow": [(0, 0, -z / 4) for z in range(-1, 7)] + [(x / 4, 0, -1.4) for x in range(-4, 5)]}


def euler(m):
    return [math.degrees(math.asin(max(-1, min(1, -m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])),
            math.degrees(math.atan2(m[1][0], m[1][1]))]


def twins(v):
    out = []
    for x, y, z in (v, (180 - v[0], v[1] + 180, v[2] + 180)):
        for i in (-360, 0, 360):
            for j in (-360, 0, 360):
                for k in (-360, 0, 360):
                    w = [x + i, y + j, z + k]
                    if all(abs(a) <= 180 for a in w):
                        out.append(w)
    return out


def trunk(pose):
    return kin.worlds({j: pose[j] for j in ("root", "waist") if j in pose})["waist"]


def bones(m, s, sp, turn):
    """Shoulder matrix, elbow bend and the miss for the arm with its elbow turned by `turn` degrees off its side."""
    k = kin.side_x(s)
    rs = (.95 * k, 1.37, 0)
    loc = lambda p: [sum(m[a][i] * (p[a] - m[a][3]) for a in range(3)) for i in range(3)]
    if "point" in sp:
        el, yaw, reach = sp["point"]
        d, sh = kin.direction(el, yaw), kin.ap(m, rs)
        target = [sh[i] + d[i] * reach * (UP + FORE) for i in range(3)]
    else:
        target = sp["hand"]
    g, want = loc(target), loc(sp["elbow"])
    v = [g[i] - rs[i] for i in range(3)]
    d = math.sqrt(kin.d2(g, rs))
    n = [x / d for x in v]
    reach = min(max(d, .45), UP + FORE - .004)
    u = (UP * UP - FORE * FORE + reach * reach) / (2 * reach)
    h = math.sqrt(max(1e-6, UP * UP - u * u))
    q = [want[i] - rs[i] for i in range(3)]
    dot = sum(q[i] * n[i] for i in range(3))
    e1 = [q[i] - dot * n[i] for i in range(3)]
    ln = math.sqrt(sum(x * x for x in e1))
    e1 = [x / ln for x in e1]
    e2 = [n[1] * e1[2] - n[2] * e1[1], n[2] * e1[0] - n[0] * e1[2], n[0] * e1[1] - n[1] * e1[0]]
    c, w = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    e = [rs[i] + n[i] * u + h * (e1[i] * c + e2[i] * w) for i in range(3)]
    hand = [rs[i] + n[i] * reach for i in range(3)]
    uy, fy = [(rs[i] - e[i]) / UP for i in range(3)], [(e[i] - hand[i]) / FORE for i in range(3)]
    cos = max(-1, min(1, sum(a * b for a, b in zip(uy, fy))))
    sin, bend = max(1e-3, math.sqrt(1 - cos * cos)), math.degrees(math.acos(cos))
    uz = [(fy[i] - cos * uy[i]) / sin for i in range(3)]
    ux = [uy[1] * uz[2] - uy[2] * uz[1], uy[2] * uz[0] - uy[0] * uz[2], uy[0] * uz[1] - uy[1] * uz[0]]
    return tuple(zip(ux, uy, uz)), bend, math.sqrt(kin.d2(g, hand))


def sink(pose, kind):
    """Studs the weapon goes into the body (chest, head, hips, thighs) and under the ground."""
    w = kin.worlds(pose)
    worst = [0, "-"]
    for p in WEAPON[kind]:
        q = kin.ap(w["lWrist"], (-.96 + p[0], -.16 + p[1], -.01 + p[2]))
        for name, j, box in (("chest", "waist", CHEST), ("head", "neck", HEAD), ("hips", "root", HIPS),
                             ("rThigh", "rHip", ((.1, -1.0, -.24), (.58, 0, .24))),
                             ("lThigh", "lHip", ((-.58, -1.0, -.24), (-.1, 0, .24))),
                             ("rShin", "rKnee", ((.14, -2.2, -.2), (.54, -1.0, .2))),
                             ("lShin", "lKnee", ((-.54, -2.2, -.2), (-.14, -1.0, .2)))):
            d = depth(w.get(j, w.get("waist") if j == "neck" else w.get("root", kin.IDENT)), q, box)
            if d > worst[0]:
                worst = [d, name]
        if -2.2 - q[1] > worst[0]:
            worst = [-2.2 - q[1], "ground"]
    return worst


def depth(m, p, box):
    q = [sum(m[k][i] * (p[k] - m[k][3]) for k in range(3)) for i in range(3)]
    return max(0, min(min(q[i] - box[0][i], box[1][i] - q[i]) for i in range(3)))


def arm(pose, s, sp, near, mode, kind, last):
    m = trunk(pose)

    def put(turn, wx, wz):
        r, bend, miss = bones(m, s, sp, turn)
        pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = euler(r), [bend, 0, 0], [wx, 0, wz]
        return miss

    if "aim" in sp:
        want = kin.direction(*sp["aim"])

        def cost(p):
            put(*p)
            d = kin.aim(pose, s, mode)[0]
            return (2 * kin.d2(d, want) + 4 * sink(pose, kind)[0] + 2e-5 * p[0] ** 2 + 1e-5 * (p[1] ** 2 + p[2] ** 2)
                    + 4e-5 * ((p[1] - last[0]) ** 2 + (p[2] - last[1]) ** 2))

        best, _ = min((kin.descend(cost, [t, last[0], last[1]], [(-70, 70), (-58, 58), (-45, 45)])
                       for t in (-40, 0, 40)), key=lambda r: r[1])
    else:
        best = [0, *sp.get("wrist", (0, 0))]
    miss = put(*best)
    a = pose[s + "Shoulder"] = min(twins(pose[s + "Shoulder"]), key=lambda w: kin.d2(w, near))
    if miss > .06:
        print(f"  !! {s} arm out of reach by {miss:.2f}")
    return a, (best[1], best[2])


def solve(keys, start, mode, kind):
    """From key `start` outwards."""
    keys = [(t, n, e, dict(sp, pose=dict(sp["pose"]))) for t, n, e, sp in keys]
    for s, first in (("r", [90, 0, 0]), ("l", keys[start][3].get("lnear", [0, 0, -20]))):
        def one(i, near, last):
            sp = keys[i][3]
            return arm(sp["pose"], s, sp[s.upper()], near, mode, kind, last)
        base = one(start, first, (0, 0))
        at = base
        for i in range(start - 1, -1, -1):
            at = one(i, *at)
        at = base
        for i in range(start + 1, len(keys)):
            at = one(i, *at)
    for t, n, _, sp in keys:
        p = sp["pose"]
        d, name = sink(p, kind)
        r3 = lambda j: "[%4.0f %4.0f %4.0f]" % tuple(p[j])
        print(f"{t:.2f} rS {r3('rShoulder')} rE {p['rElbow'][0]:3.0f} | lS {r3('lShoulder')} lE {p['lElbow'][0]:3.0f} "
              f"lW [{p['lWrist'][0]:3.0f} {p['lWrist'][2]:3.0f}] weapon in {name} {d:.2f}")
        for x in ("R", "L", "lnear"):
            sp.pop(x, None)
    return keys


def key(t, name, ease, root, waist, look, r, l, rAnk, lAnk, tilt=0, **more):
    pose = {"root": root, "waist": waist}
    pose["neck"] = kin.neck_to(pose, look)[:2] + [tilt]
    return (t, name, ease, dict(more, pose=pose, R=r, L=l, rAnk=rAnk, lAnk=lAnk))
