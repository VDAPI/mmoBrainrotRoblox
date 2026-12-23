"""Legs of the frostTrap specs. Body B has no ankle joint, so the foot tilts with the shin: a standing foot given only as
an ankle target sinks its toes or its heel into the ground whenever the knee goes over it. Here a standing foot is given
by its place on the ground and the leg finds the ankle that keeps the sole's lowest edge exactly on it.
    foot = dict(at=(x, z), out=degrees)          stands; at = the ankle's x, z with a flat sole, out = toes turned out
    foot = dict(air=(x, y, z), out=, knee=(x, y, z))   in the air: the ankle itself; knee = the side the knee points to
Both arms: falconDive/ramiona.py (hand / point, elbow side, weapon aim)."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "falconDive"))
import kin  # noqa: E402
import ramiona  # noqa: E402

THIGH, SHIN = .99, .93
GROUND = -2.215
TOE, HEEL = -.60, .30


def place(pose, s, ankle, pole):
    """Two-bone leg: ankle and knee side in the character frame -> hip, knee; returns how far the foot is out of reach."""
    k = kin.side_x(s)
    m = kin.local("root", pose["root"])
    inv = lambda v: [sum(m[a][i] * v[a] for a in range(3)) for i in range(3)]
    h = (.34 * k, -.03, 0)
    a, p = inv([ankle[i] - m[i][3] for i in range(3)]), inv(pole)
    v = [a[i] - h[i] for i in range(3)]
    d = math.sqrt(sum(x * x for x in v))
    n = [x / d for x in v]
    r = min(max(d, .5), THIGH + SHIN - .0005)
    u = (THIGH ** 2 - SHIN ** 2 + r * r) / (2 * r)
    q = math.sqrt(max(1e-9, THIGH ** 2 - u * u))
    dot = sum(p[i] * n[i] for i in range(3))
    e = [p[i] - dot * n[i] for i in range(3)]
    ln = math.sqrt(sum(x * x for x in e))
    e = [x / ln for x in e]
    knee = [h[i] + n[i] * u + e[i] * q for i in range(3)]
    foot = [h[i] + n[i] * r for i in range(3)]
    uy = [(h[i] - knee[i]) / THIGH for i in range(3)]
    fy = [(knee[i] - foot[i]) / SHIN for i in range(3)]
    dot = sum(p[i] * uy[i] for i in range(3))
    z = [-(p[i] - dot * uy[i]) for i in range(3)]
    ln = math.sqrt(sum(x * x for x in z))
    uz = [x / ln for x in z]
    ux = [uy[1] * uz[2] - uy[2] * uz[1], uy[2] * uz[0] - uy[0] * uz[2], uy[0] * uz[1] - uy[1] * uz[0]]
    bend = math.degrees(math.acos(max(-1, min(1, sum(uy[i] * fy[i] for i in range(3))))))
    pose[s + "Hip"], pose[s + "Knee"] = ramiona.euler(tuple(zip(ux, uy, uz))), [bend]
    return abs(d - r)


def sole(pose, s):
    """World points of the sole: toes and heel, both edges."""
    m, k = kin.worlds(pose)[s + "Knee"], kin.side_x(s)
    return [kin.ap(m, (.34 * k + dx, -2.22, z)) for z in (TOE, HEEL) for dx in (-.24, .24)]


def leg(pose, s, foot):
    k = kin.side_x(s)
    out = math.radians(foot.get("out", 6))
    pole = foot.get("knee") or (k * math.sin(out), 0, -math.cos(out))
    if "air" in foot:
        return place(pose, s, foot["air"], pole)
    x, z = foot["at"]
    f = (k * math.sin(out), -math.cos(out))  # toes

    def cost(a):
        miss = place(pose, s, a, pole)
        pts = sole(pose, s)
        low = min(p[1] for p in pts)
        toes = [(pts[0][i] + pts[1][i]) / 2 for i in range(3)]
        heel = [(pts[2][i] + pts[3][i]) / 2 for i in range(3)]
        w = min(1, max(0, .5 + (heel[1] - toes[1]) / .1))  # which end carries the foot: 1 = the toes
        dx = w * (x + f[0] * -TOE - toes[0]) + (1 - w) * (x - f[0] * HEEL - heel[0])
        dz = w * (z + f[1] * -TOE - toes[2]) + (1 - w) * (z - f[1] * HEEL - heel[2])
        return 9 * (low - GROUND) ** 2 + dx * dx + dz * dz + 9 * miss ** 2

    lim = [(x - .6, x + .6), (-1.97, -1.2), (z - .8, z + .7)]
    a, best = min((kin.descend(cost, st, lim, (.16, .08, .04, .02, .01, .005, .002)) for st in ([x, -1.95, z], [x, -1.93, z - .12],
                   [x, -1.8, z - .3], [x, -1.6, z - .3], [x, -1.6, z - .6])),
                  key=lambda r: r[1])
    place(pose, s, a, pole)
    return math.sqrt(best)


def key(t, name, ease, root, waist, look, r, l, rFoot, lFoot, tilt=0, **more):
    pose = {"root": root, "waist": waist}
    pose["neck"] = kin.neck_to(pose, look)[:2] + [tilt]
    for s, foot in (("r", rFoot), ("l", lFoot)):
        miss = leg(pose, s, foot)
        shin = kin.ap(kin.worlds(pose)[s + "Knee"], (0, 1, 0), 0)
        tip = math.degrees(math.acos(max(-1, min(1, shin[1]))))
        print(f"{t:.2f} {s} foot {'air' if 'air' in foot else 'on '} shin off plumb {tip:3.0f}  knee {pose[s + 'Knee'][0]:3.0f}"
              + (f"  !! leg short by {miss:.2f}" if miss > .02 else ""))
    print(f"{t:.2f} r shoulder", [round(v, 2) for v in kin.ap(kin.worlds(pose)["waist"], (.95, 1.37, 0))], "l",
          [round(v, 2) for v in kin.ap(kin.worlds(pose)["waist"], (-.95, 1.37, 0))])
    return (t, name, ease, dict(more, pose=pose, R=r, L=l))


def solve(keys, start, mode, kind):
    """Arms from key `start` outwards, hips to the angles nearest to the key before."""
    keys = ramiona.solve(keys, start, mode, kind)
    for s in ("r", "l"):
        near = [0, 0, 0]
        for _, _, _, sp in keys:
            near = sp["pose"][s + "Hip"] = min(ramiona.twins(sp["pose"][s + "Hip"]), key=lambda w: kin.d2(w, near))
    return keys
