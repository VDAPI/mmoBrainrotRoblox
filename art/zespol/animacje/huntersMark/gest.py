"""Free (right) hand of the huntersMark specs: a two-bone arm solved from the elbow's side, each key written with the
shoulder angles nearest to the neighbouring key, so nothing winds up between keys. Key fields on top of kin.py's:
    "hand": (x, y, z)     the wrist joint in the character frame (or "point": (el, yaw, reach): along that line from
                          the shoulder, reach 1 = a straight arm)
    "elbow": (x, y, z)    the side the elbow points to
    "wrist": degrees      + bends the hand back (arm forward: fingers up, the palm at the target)
"""
import math

import kin

RS, UP, FORE = (.95, 1.37, 0), .57, .72  # shoulder in the chest frame; shoulder-elbow, elbow-wrist
CHEST, HEAD = ((-.72, .5, -.38), (.72, 1.6, .38)), ((-.5, 1.95, -.5), (.5, 2.9, .5))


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


def arm(pose, sp, near):
    m = kin.worlds({j: pose[j] for j in ("root", "waist") if j in pose})["waist"]
    loc = lambda p: [sum(m[k][i] * (p[k] - m[k][3]) for k in range(3)) for i in range(3)]
    if "point" in sp:
        el, yaw, reach = sp["point"]
        d, s = kin.direction(el, yaw), kin.ap(m, RS)
        target = [s[i] + d[i] * reach * (UP + FORE) for i in range(3)]
    else:
        target = sp["hand"]
    g, want = loc(target), loc(sp["elbow"])
    v = [g[i] - RS[i] for i in range(3)]
    d = math.sqrt(kin.d2(g, RS))
    n = [x / d for x in v]
    reach = min(max(d, .45), UP + FORE - .004)
    u = (UP * UP - FORE * FORE + reach * reach) / (2 * reach)
    h = math.sqrt(max(1e-6, UP * UP - u * u))
    q = [want[i] - RS[i] for i in range(3)]
    dot = sum(q[i] * n[i] for i in range(3))
    e1 = [q[i] - dot * n[i] for i in range(3)]
    ln = math.sqrt(sum(x * x for x in e1))
    e1 = [x / ln for x in e1]
    e = [RS[i] + n[i] * u + h * e1[i] for i in range(3)]
    hand = [RS[i] + n[i] * reach for i in range(3)]
    uy, fy = [(RS[i] - e[i]) / UP for i in range(3)], [(e[i] - hand[i]) / FORE for i in range(3)]
    cos = max(-1, min(1, sum(a * b for a, b in zip(uy, fy))))
    sin, bend = max(1e-3, math.sqrt(1 - cos * cos)), math.degrees(math.acos(cos))
    uz = [(fy[i] - cos * uy[i]) / sin for i in range(3)]
    ux = [uy[1] * uz[2] - uy[2] * uz[1], uy[2] * uz[0] - uy[0] * uz[2], uy[0] * uz[1] - uy[1] * uz[0]]
    r = tuple(zip(ux, uy, uz))
    a = min(twins(euler(r)), key=lambda w: kin.d2(w, near))
    pose["rShoulder"], pose["rElbow"], pose["rWrist"] = a, [bend, 0, 0], [sp.get("wrist", 0), 0, 0]
    miss = math.sqrt(kin.d2(g, hand))
    if miss > .06:
        print(f"  !! arm out of reach by {miss:.2f}")
    return a


def solve(keys, start):
    """From key `start` outwards; the first solution is the one nearest to a plainly raised arm."""
    keys = [(t, n, e, dict(sp, pose=dict(sp["pose"]))) for t, n, e, sp in keys]
    first = near = arm(keys[start][3]["pose"], keys[start][3], [90, 0, 0])
    for i in range(start - 1, -1, -1):
        near = arm(keys[i][3]["pose"], keys[i][3], near)
    near = first
    for i in range(start + 1, len(keys)):
        near = arm(keys[i][3]["pose"], keys[i][3], near)
    for t, n, _, sp in keys:
        print(f"{t:.2f} {n[:30]:30} rS {[round(x) for x in sp['pose']['rShoulder']]} rE {sp['pose']['rElbow'][0]:.0f}")
    return keys


def depth(m, p, box):
    q = [sum(m[k][i] * (p[k] - m[k][3]) for k in range(3)) for i in range(3)]
    return max(0, min(min(q[i] - box[0][i], box[1][i] - q[i]) for i in range(3)))


def clip(pose):
    """Studs the right forearm / hand sinks into the chest or the head."""
    w = kin.worlds(pose)
    a, b = kin.ap(w["rElbow"], (.96, .8, 0)), kin.ap(w["rWrist"], (.96, -.35, 0))
    c = kin.ap(w["rWrist"], (.96, .08, 0))
    pts = [[a[i] + (c[i] - a[i]) * n / 8 for i in range(3)] for n in range(9)] + [c, kin.grip(pose, "r"), b]
    return (max(depth(w["waist"], p, CHEST) for p in pts), max(depth(w.get("neck", w["waist"]), p, HEAD) for p in pts))
