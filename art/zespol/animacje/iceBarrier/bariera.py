"""Both arms of an Ice Barrier spec from their targets (both hands meet on the weapon); writes their angles (ARMS) into it.

    python3 art/zespol/animacje/iceBarrier/bariera.py SPEC.py...   then kin.py build

Uses fireball/ramiona.py's solver. A row's left hand is a point, or a number: the distance along the weapon from the
right hand. The body is shared, the weapon and the left hand have their own columns for the wand (W) and the staff (S)."""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../../tools/anim/film"))
sys.path.insert(0, os.path.join(HERE, "../fireball"))
import contextlib
import io

import kin
import ramiona
from kin import ap, chain, d2, descend


def upright(root, waist, el, yaw):
    """The neck that faces (el, yaw) and also keeps the head from tipping to a side, however the body leans."""
    w = kin.worlds({"root": root, "waist": waist})["waist"]
    h = kin.local("waist", [el, yaw, 0])
    m = [[sum(w[k][i] * h[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return [round(math.degrees(a), 1) for a in (math.asin(-m[1][2]), math.atan2(m[0][2], m[2][2]), math.atan2(m[1][0], m[1][1]))]


def keys(rows, col, arms):
    """rows (look: a third value = head upright, see upright()): (t, name, ease, root, waist, rAnk, lAnk, look); col: ((right grip, elevation, yaw), left) per row."""
    out = []
    for i, (t, n, e, root, waist, rank, lank, look) in enumerate(rows):
        sp = {"pose": {"root": root, "waist": waist}, "rAnk": rank, "lAnk": lank, "look": look[:2]}
        if len(look) > 2:
            sp["pose"]["neck"] = upright(root, waist, *look[:2])
        if arms:
            for s in "rl":
                a = arms[s][i]
                sp["pose"].update({s + "Shoulder": list(a[:3]), s + "Elbow": [a[3], 0, 0]})
                if len(a) > 4:
                    sp["pose"][s + "Wrist"] = [a[4], 0, a[5]]
        else:
            arm, left = col[i]
            sp["arm"] = arm
            sp["both" if isinstance(left, (int, float)) else "off"] = left
        out.append((t, n, e, sp))
    return out


def near(ks, arms, mode, rows):
    """Solves the keys again from a neighbour's angles, so the braced weapon does not swing or wobble between them.
    rows: (key, the key it follows or the right arm's six angles to start from)."""
    for i, j in rows:
        sp = ks[i][3]
        with contextlib.redirect_stdout(io.StringIO()):
            pose = kin.solve("x", {k: v for k, v in sp.items() if k not in ("arm", "off", "both")}, mode, "r", False)
        names, was, want = ["rShoulder", "rElbow", "rWrist"], list(j if isinstance(j, tuple) else arms["r"][j]), kin.direction(*sp["arm"][1:3])
        f = chain(pose, names)

        def put(s, p):
            pose.update({s + "Shoulder": list(p[:3]), s + "Elbow": [p[3], 0, 0]})
            if len(p) > 4:
                pose[s + "Wrist"] = [p[4], 0, p[5]]
            return pose

        def right(p):
            m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
            return (d2(ap(m, (.96, -.16, -.01)), sp["arm"][0]) + 2 * d2(ap(m, kin.AXIS[mode], 0), want) + 1e-5 * d2(p, was)
                    + .3 * ramiona.clip(put("r", p), "r", mode))

        lim = [(-90, 180), (-140, 140), (-150, 150), (0, 140), (-60, 60), (-60, 60)]
        a, c = descend(right, was, lim)
        put("r", a)
        arms["r"][i] = tuple(round(v, 1) for v in a)
        g, d = kin.grip(pose, "r"), kin.aim(pose, "r", mode)[0]
        to = [x + q * sp["both"] for x, q in zip(g, d)] if "both" in sp else sp["off"]
        f2, was2 = chain(pose, ["lShoulder", "lElbow", "lWrist"]), list(arms["l"][i if isinstance(j, tuple) else j])[:4]

        def left(p):
            m = f2([p[:3], [p[3]], [0, 0, 0]])
            return d2(ap(m, (-.96, -.16, -.01)), to) + 1e-5 * d2(p, was2) + .3 * ramiona.clip(put("l", p), "l", None)

        ways = [was2, list(arms["l"][i])[:4], list(arms["l"][i - 1])[:4]]
        v, c2 = min((descend(left, w, lim[:4]) for w in ways), key=lambda r: r[1])
        put("l", v)
        arms["l"][i] = tuple(round(x, 1) for x in v)
        print(f"  near {ks[i][0]:.2f}: right misses {d2(g, sp['arm'][0]) ** .5:.2f}, cost {c:.2f}; left misses"
              f" {d2(kin.grip(pose, 'l'), to) ** .5:.2f}, cost {c2:.2f}")


def turned(rows, col):
    """Weapon columns given in the body's own frame (right, up, FORWARD; yaw from its facing) -> the character's frame."""
    out = []
    for row, ((g, el, yaw), left) in zip(rows, col):
        a = math.radians(row[3][1] + row[4][1])
        c, s = math.cos(a), math.sin(a)

        def t(p):
            return (p[0] * c - p[2] * s, p[1], -p[0] * s - p[2] * c)
        out.append(((t(g), el, yaw + row[3][1] + row[4][1]), left if isinstance(left, (int, float)) else t(left)))
    return out


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        src = open(spec).read()
        sp = {"__file__": spec}
        exec(re.sub(r"^ARMS = .*$", "ARMS = {}", src, flags=re.M), sp)
        s = {}
        for name, ks, mode in (("W", sp["KEYS"], "forward"), ("S", sp["VARIANTS"][0]["keys"], "upright")):
            r = ramiona.solve(ks, "r", mode)
            s[name] = {"r": r, "l": ramiona.solve(ks, "l", None, (r, mode))}
            near(ks, s[name], mode, sp.get("NEAR", {}).get(name, ()))
        open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {s}", src, flags=re.M))
