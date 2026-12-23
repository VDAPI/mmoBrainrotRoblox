"""Pose solver for skill motions (animacje umiejętności, 2026-12-22): keys from targets instead of guessed angles.

A spec says where the hands, the weapon and the ankles are at each key; this solves the joint angles of body B
(the same joint maths as Anim/JointPose and render.py) and writes a version module for tools/anim/film/dump.luau.

    python3 tools/anim/film/kin.py build SPEC.py OUT.luau      solve, report every key, write the module
    python3 tools/anim/film/kin.py face OUT.luau...            add a neck that faces the target to hand-made poses
    python3 tools/anim/film/kin.py report FILM.json            measure a dump.luau film (weapon aim, hands, ankles)

Character frame (Roblox): x right, y up, z back, origin at the HumanoidRootPart; forward = -z. Soles at y -2.22,
ankles at rest (+-0.34, -1.95, 0), shoulders (+-0.95, 1.37, 0), grips at rest (+-0.96, -0.16, 0), arm reach ~1.5.
Aim = (elevation, yaw) degrees of the weapon: elevation 0 level / 90 up / -90 down, yaw 0 forward, + left, 180 back.
FORWARD weapons (swords, maces, scepters, crossbows) aim along the hand's -Z, UPRIGHT ones (staff head, bow's upper
limb) along its +Y.

SPEC.py (plain Python) defines:
    HEADER  = "..."            the module's comment lines (without --!strict)
    META    = {"recover": 0.3, "hit": 0.3, "trail": (0.2, 0.4), "smooth": True, "loop": (a, b), "lock": True, ...}
              the events exactly like the current motion (dump.luau refuses other hit / release / land / lock)
    KEYS    = [(t, "name", ease or None, spec), ...]
    VARIANTS = [{"weapon": "slash2h", "mode": "forward", "two": True, "keys": KEYS2, "recover":, "trail":,
                 "hits":, "move":}, ...]          optional
    MODE    = "forward" | "upright"               of the main keys (default "forward")
    MAIN    = "r" | "l"                           the weapon hand (default "r"; bows and crossbows "l")
    TWO     = True                                both hands on the main keys' weapon (default False)
spec (every field optional):
    "pose": {joint: values}    the angles you set yourself (root = pitch, yaw, roll, lift; waist; free arm; legs)
    "arm":  ((x, y, z), elevation, yaw[, seed])   the weapon hand's grip point and aim -> shoulder, elbow, wrist
    "off":  (x, y, z)          the other hand's grip point -> its shoulder and elbow
    "rAnk", "lAnk": (x, y, z)  ankle targets -> hip and knee (feet that stand keep the same target in every key)
    "look": (elevation, yaw) or None   where the face points; default (0, 0) = at the target in every key, solved
                               into the neck (yaw up to 70, pitch up to 40). None = the head follows the chest
                               (then use None in every key of the motion, or the neck jumps back)
    "both": distance along the weapon of the other hand's grip when TWO (default -0.38, behind the main hand)
"""

import json
import math
import sys

P = {"root": (0, 0, 0), "waist": (0, .46, 0), "rShoulder": (.95, 1.37, 0), "rElbow": (.96, .8, 0),
     "rWrist": (.96, .08, 0), "lShoulder": (-.95, 1.37, 0), "lElbow": (-.96, .8, 0), "lWrist": (-.96, .08, 0),
     "neck": (0, 1.86, 0), "rHip": (.34, -.03, 0), "rKnee": (.34, -1.02, 0), "lHip": (-.34, -.03, 0), "lKnee": (-.34, -1.02, 0)}
PARENT = {"root": None, "waist": "root", "rShoulder": "waist", "rElbow": "rShoulder", "rWrist": "rElbow",
          "lShoulder": "waist", "lElbow": "lShoulder", "lWrist": "lElbow", "neck": "waist", "rHip": "root", "rKnee": "rHip",
          "lHip": "root", "lKnee": "lHip"}
ORDER = ["root", "waist", "rShoulder", "rElbow", "rWrist", "lShoulder", "lElbow", "lWrist", "rHip", "lHip", "rKnee",
         "lKnee", "neck"]
SIZE = {"root": 4, "rKnee": 1, "lKnee": 1}
AXIS = {"forward": (0, 0, -1), "upright": (0, 1, 0)}
IDENT = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0))


def mul(a, b):
    """Affine 3x4 product."""
    return tuple(
        tuple(a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j] + (a[i][3] if j == 3 else 0) for j in range(4))
        for i in range(3))


def ap(m, v, w=1):
    return [m[i][0] * v[0] + m[i][1] * v[1] + m[i][2] * v[2] + m[i][3] * w for i in range(3)]


def local(j, v):
    """T(pivot) * q * T(-pivot), q = fromEulerAnglesYXZ (knees Rx(-bend)); the root also lifts."""
    v = list(v) + [0] * (5 - len(v))
    if j in ("rKnee", "lKnee"):
        v = [-v[0], 0, 0, 0, 0]
    cx, sx = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
    cy, sy = math.cos(math.radians(v[1])), math.sin(math.radians(v[1]))
    cz, sz = math.cos(math.radians(v[2])), math.sin(math.radians(v[2]))
    r = ((cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx),
         (cx * sz, cx * cz, -sx),
         (-sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx))
    p = P[j]
    off = (0, v[3], -v[4]) if j == "root" else (0, 0, 0)
    return tuple((*r[i], p[i] + off[i] - sum(r[i][k] * p[k] for k in range(3))) for i in range(3))


def worlds(pose):
    out = {}
    for j in ORDER:
        base = out[PARENT[j]] if PARENT[j] else IDENT
        out[j] = mul(base, local(j, pose[j])) if j in pose else base
    return out


def side_x(s):
    return 1 if s == "r" else -1


def grip(pose, s="r"):
    return ap(worlds(pose)[s + "Wrist"], (.96 * side_x(s), -.16, -.01))


def ankle(pose, s):
    return ap(worlds(pose)[s + "Knee"], (.34 * side_x(s), -1.95, 0))


def aim(pose, s="r", mode="forward"):
    d = ap(worlds(pose)[s + "Wrist"], AXIS[mode], 0)
    return d, math.degrees(math.asin(max(-1, min(1, d[1])))), math.degrees(math.atan2(-d[0], -d[2]))


def direction(el, yaw):
    e, y = math.radians(el), math.radians(yaw)
    return (-math.cos(e) * math.sin(y), math.sin(e), -math.cos(e) * math.cos(y))


def d2(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def descend(f, x, bounds, steps=(16, 8, 4, 2, 1, .5)):
    best = f(x)
    for st in steps:
        moved = True
        while moved:
            moved = False
            for i in range(len(x)):
                for sgn in (st, -st):
                    y = list(x)
                    y[i] += sgn
                    if not bounds[i][0] <= y[i] <= bounds[i][1]:
                        continue
                    v = f(y)
                    if v < best - 1e-9:
                        best, x, moved = v, y, True
    return x, best


def chain(pose, joints):
    """The fixed world of the chain's parent, and a function: angles of `joints` -> the last joint's world."""
    base = worlds({j: v for j, v in pose.items() if j in ("root", "waist")})[PARENT[joints[0]]]

    def f(vals):
        m = base
        for j, v in zip(joints, vals):
            m = mul(m, local(j, v))
        return m

    return f


def solve_arm(pose, s, target, el, yaw, mode, seed=None):
    k = side_x(s)
    f = chain(pose, [s + "Shoulder", s + "Elbow", s + "Wrist"])
    want = direction(el, yaw)

    def cost(p):
        m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
        reg = 3e-5 * d2(p, seed) if seed else 1e-5 * (p[5] ** 2 + .3 * p[1] ** 2 + .3 * max(0, p[3] - 110) ** 2)
        return d2(ap(m, (.96 * k, -.16, -.01)), target) + 2 * d2(ap(m, AXIS[mode], 0), want) + reg

    starts = [list(seed)] if seed else [
        [90, 0, 0, 30, -30, 0], [150, 0, 20 * k, 60, -30, 0], [30, 20 * k, -30 * k, 20, -40, 0],
        [60, 0, 60 * k, 60, 0, 0], [20, 0, 10 * k, 90, -60, 0], [-20, 0, 20 * k, 40, 0, 0]]
    lim = [(-90, 180), (-90, 90), (-120, 120), (0, 150), (-60, 60), (-60, 60)]
    x, _ = min((descend(cost, st, lim) for st in starts), key=lambda r: r[1])
    pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = x[:3], [x[3], 0, 0], [x[4], 0, x[5]]
    _, e, y = aim(pose, s, mode)
    off = math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(direction(e, y), want))))))
    return math.sqrt(d2(grip(pose, s), target)), off


def solve_hand(pose, s, target):
    k = side_x(s)
    f = chain(pose, [s + "Shoulder", s + "Elbow", s + "Wrist"])
    wrist = pose.get(s + "Wrist", [0, 0, 0])

    def cost(p):
        return d2(ap(f([p[:3], [p[3]], wrist]), (.96 * k, -.16, -.01)), target) + 1e-6 * p[1] ** 2

    starts = [[90, 0, 0, 60], [150, 0, 0, 90], [60, 30 * k, -30 * k, 40], [30, 20 * k, -20 * k, 20], [40, 0, 50 * k, 60]]
    lim = [(-60, 180), (-90, 90), (-120, 120), (0, 150)]
    x, _ = min((descend(cost, st, lim) for st in starts), key=lambda r: r[1])
    pose[s + "Shoulder"], pose[s + "Elbow"] = x[:3], [x[3], 0, 0]
    return math.sqrt(d2(grip(pose, s), target))


def solve_leg(pose, s, target):
    hz = 4 * side_x(s)
    hy = -pose.get("root", [0, 0])[1] * .8  # turned back against the hips' yaw, so a standing foot stays put
    f = chain(pose, [s + "Hip", s + "Knee"])

    def cost(p):
        return d2(ap(f([[p[0], hy, p[1]], [p[2]]]), (.34 * side_x(s), -1.95, 0)), target) + 1e-5 * (p[1] - hz) ** 2

    starts = [[20, hz, 40], [-20, hz, 40], [40, hz, 80], [0, hz, 20]]
    x, _ = min((descend(cost, st, [(-60, 120), (-40, 40), (0, 120)], (8, 4, 2, 1, .5, .25)) for st in starts),
               key=lambda r: r[1])
    pose[s + "Hip"], pose[s + "Knee"] = [x[0], hy, x[1]], [x[2]]
    return math.sqrt(d2(ankle(pose, s), target))


def neck_to(pose, look):
    """The neck that points the face at (elevation, yaw) whatever the root and waist do."""
    w = worlds({j: v for j, v in pose.items() if j in ("root", "waist")})["waist"]
    d = direction(*look)
    d = [sum(w[i][k] * d[i] for i in range(3)) for k in range(3)]
    return [max(-40, min(40, math.degrees(math.asin(max(-1, min(1, d[1])))))),
            max(-70, min(70, math.degrees(math.atan2(-d[0], -d[2])))), 0]


def face(path):
    """Adds a neck looking at the target to every literal pose of a version module that has none."""
    import re

    def one(m):
        body = m.group(0)
        if "neck" in body:
            return body
        pose = {}
        for j in ("root", "waist"):
            a = re.search(j + r"\s*=\s*\{([^}]*)\}", body)
            if a:
                pose[j] = [float(x) for x in a.group(1).split(",") if x.strip()]
        n = ", ".join(num(round(x, 1)) for x in neck_to(pose, (0, 0)))
        return body[:-1] + f"\tneck = {{ {n} }},\n}}"

    src = open(path).read()
    out, n = re.subn(r"\{(?:\s*(?:%s)\s*=\s*\{[^{}]*\},?)+\s*\}" % "|".join(ORDER), one, src)
    open(path, "w").write(out)
    print(path, n, "poses")


def limits(name, pose):
    for j, v in pose.items():
        if len(v) != SIZE.get(j, 3):
            print(f"  !! {name}: {j} needs {SIZE.get(j, 3)} values, has {len(v)}")
        lo, hi = ((-180, 180) if "Shoulder" in j else (0, 150) if "Elbow" in j else (-60, 60) if "Wrist" in j
                  else (-35, 35) if j == "waist" else (0, 120) if "Knee" in j else (-1e9, 1e9))
        vals = v[:1] if "Elbow" in j else v[:2] if j == "waist" else v
        if any(not lo <= a <= hi for a in vals):
            print(f"  !! {name}: {j} {v} outside {lo}..{hi}")


def solve(name, sp, mode, main, two):
    pose = {j: list(v) for j, v in sp.get("pose", {}).items()}
    other = "l" if main == "r" else "r"
    notes = []
    if "arm" in sp:
        a = sp["arm"]
        e, off = solve_arm(pose, main, a[0], a[1], a[2], mode, a[3] if len(a) > 3 else None)
        if e > .12 or off > 8:
            notes.append(f"weapon hand misses by {e:.2f} studs, aim by {off:.0f} deg")
    if two:
        d = aim(pose, main, mode)[0]
        g = grip(pose, main)
        e = solve_hand(pose, other, [g[i] + d[i] * sp.get("both", -.38) for i in range(3)])
        if e > .12:
            notes.append(f"second hand misses the weapon by {e:.2f}")
    elif "off" in sp:
        e = solve_hand(pose, other, sp["off"])
        if e > .12:
            notes.append(f"other hand misses by {e:.2f}")
    look = sp.get("look", (0, 0))
    if look and "neck" not in pose:
        pose["neck"] = neck_to(pose, look)
    for s in ("r", "l"):
        if s + "Ank" in sp:
            e = solve_leg(pose, s, sp[s + "Ank"])
            if e > .05:
                notes.append(f"{s} leg misses by {e:.2f}")
    pose = {j: [round(x, 2 if j == "root" and i == 3 else 1) for i, x in enumerate(v)] for j, v in pose.items()}
    limits(name, pose)
    line(name, pose, main, mode)
    for n in notes:
        print("  !!", name, n)
    return pose


def fmt(v):
    return "(%5.2f %5.2f %5.2f)" % tuple(v)


def line(name, pose, main, mode):
    _, el, yaw = aim(pose, main, mode)
    print(f"{name:28.28} aim el {el:4.0f} yaw {yaw:4.0f}  rHand {fmt(grip(pose, 'r'))} lHand {fmt(grip(pose, 'l'))} "
          f"rAnk {fmt(ankle(pose, 'r'))} lAnk {fmt(ankle(pose, 'l'))}")


def num(x):
    x = round(x, 3)
    return str(int(x)) if x == int(x) else repr(x)


def keys_lua(keys, ind):
    out = "{\n"
    for t, name, ease, pose in keys:
        out += f"{ind}\t-- {name}\n{ind}\t{{\n{ind}\t\tt = {num(t)},\n{ind}\t\tpose = {{\n"
        for j in ORDER:
            if j in pose:
                out += f"{ind}\t\t\t{j} = {{ {', '.join(num(a) for a in pose[j])} }},\n"
        out += f"{ind}\t\t}},\n" + (f'{ind}\t\tease = "{ease}",\n' if ease else "") + f"{ind}\t}},\n"
    return out + ind + "}"


def field(name, v):
    if isinstance(v, tuple):
        return f"{name} = {{ from = {num(v[0])}, to = {num(v[1])} }}"
    if isinstance(v, bool):
        return f"{name} = {str(v).lower()}"
    if isinstance(v, str):
        return f'{name} = "{v}"'
    return f"{name} = {num(v)}"


def build(spec_path, out_path):
    spec = {"__file__": spec_path}
    exec(compile(open(spec_path).read(), spec_path, "exec"), spec)
    main = spec.get("MAIN", "r")

    def run(keys, mode, two):
        return [(t, n, e, solve(f"{t:.2f} {n}", sp, mode, main, two)) for t, n, e, sp in keys]

    header = "".join(f"-- {ln}\n" if ln else "--\n" for ln in spec["HEADER"].strip().splitlines())
    lua = "--!strict\n" + header + "\nreturn {\n\tkeys = "
    lua += keys_lua(run(spec["KEYS"], spec.get("MODE", "forward"), spec.get("TWO", False)), "\t") + ",\n"
    lua += "".join(f"\t{field(k, v)},\n" for k, v in spec["META"].items())
    if spec.get("VARIANTS"):
        lua += "\tvariants = {\n"
        for v in spec["VARIANTS"]:
            print("== variant", {k: v[k] for k in ("weapon", "hits", "move") if k in v})
            lua += "\t\t{\n" + "".join(f"\t\t\t{field(k, v[k])},\n" for k in ("weapon", "hits", "move", "recover", "trail")
                                      if k in v)
            lua += "\t\t\tkeys = " + keys_lua(run(v["keys"], v.get("mode", spec.get("MODE", "forward")),
                                                  v.get("two", False)), "\t\t\t") + ",\n\t\t},\n"
        lua += "\t},\n"
    open(out_path, "w").write(lua + "}\n")
    print("->", out_path)


def report(path):
    for m in json.load(open(path)):
        weapon = m.get("weapon") or ""
        mode = "upright" if "staff" in weapon or weapon.endswith("bow") and "cross" not in weapon else "forward"
        main = "l" if weapon.endswith("bow") else "r"
        print("==", m["id"], weapon, "hit/release/land", m.get("hit"), m.get("release"), m.get("land"))
        for i, fr in enumerate(m["frames"]):
            line(f"{i / m['fps']:.2f}", {j: v for j, v in fr.items()}, main, mode)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "build":
        build(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "report":
        report(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "face":
        for f in sys.argv[2:]:
            face(f)
    else:
        sys.exit(__doc__)
