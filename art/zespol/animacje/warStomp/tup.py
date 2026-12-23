"""Pose helper of animacje.warStomp: titansWrath/gromy.py (both hands on the greatsword, feet exactly on the ground) plus targets given
in the chest's own frame ("on": True = the grip, the free left hand and the aim's yaw move with the chest: a sword lying across the neck
stays there while the body bends) and "blade": studs = the left hand on the blade that far
ahead of the right one. measure(FILM.json) prints soles, blade against head / chest / ground and jumps of a dump.luau film."""
import json
import math
import sys

sys.dont_write_bytecode = True
sys.path[:0] = ["art/zespol/animacje/titansWrath", "tools/anim/film"]
import gromy  # noqa: E402
from gromy import kin  # noqa: E402

taran = gromy.wyrok.ciag.taran


def body(root, chest):
    """taran.body with a third angle: "root": (lean, yaw, lift, roll), "chest": (lean, yaw, roll); roll + = tipped to the left."""
    def rot(lean, yaw, roll):
        c, s, r = math.cos(math.radians(roll)), math.sin(math.radians(roll)), taran._rot(lean, yaw)
        return [[c * r[0][j] - s * r[1][j] for j in range(3)], [s * r[0][j] + c * r[1][j] for j in range(3)], r[2]]

    hips, top = rot(*root[:2], root[3] if len(root) > 3 else 0), rot(*chest[:2], chest[2] if len(chest) > 2 else 0)
    waist = [[sum(hips[k][i] * top[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return {"root": taran._yxz(hips) + [root[2]], "waist": taran._yxz(waist)}


taran.body = body


def air(x, y, z, out=14, knee=None):
    """knee = the side the knee points to; a foot lifted high needs one that looks up, or the leg folds the wrong way."""
    return dict(air=(x, y, z), out=out, **({"knee": knee} if knee else {}))


def at(x, z, out):
    return dict(at=(x, z), out=out)


def solve(keys, **opt):
    out = []
    for t, n, e, sp in keys:
        sp = dict(sp)
        if sp.pop("on", False):
            w = kin.worlds(body(sp["root"], sp["chest"]))["waist"]
            g, el, yaw = sp["arm"]
            d = kin.ap(w, kin.direction(el, yaw), 0)
            sp["arm"] = (tuple(kin.ap(w, g)), math.degrees(math.asin(d[1])), math.degrees(math.atan2(-d[0], -d[2])))
            if "left" in sp:
                sp["left"] = tuple(kin.ap(w, sp["left"]))
        if "blade" in sp:  # the left hand on the blade, this far ahead of the right one
            g, el, yaw = sp["arm"]
            sp["left"] = tuple(a + b * sp["blade"] for a, b in zip(g, kin.direction(el, yaw)))
            del sp["blade"]
        out.append((t, n, e, sp))
    return gromy.solve(out, **opt)


def box(m, q, c, h):
    p = [sum(m[k][i] * (q[k] - m[k][3]) for k in range(3)) for i in range(3)]
    return max(abs(p[i] - c[i]) - h[i] for i in range(3))  # < 0 = inside


def measure(path):
    for m in json.load(open(path)):
        print("==", m["id"], m["weapon"], round(m["duration"], 2))
        old = None
        for i, p in enumerate(m["frames"]):
            w = kin.worlds(p)
            low = {s: min(q[1] for q in gromy.noga.sole(p, s)) + 2.22 for s in "rl"}
            g, (d, el, yaw) = kin.grip(p), kin.aim(p)
            blade = [[g[k] + d[k] * u / 6 for k in range(3)] for u in range(-3, 29)]
            left = kin.grip(p, "l")
            head = min(box(w["neck"], q, (0, 2.4, 0), (.48, .5, .48)) for q in blade)
            chest = min(box(w["waist"], q, (0, 1.05, 0), (.66, .6, .36)) for q in blade)
            now = [blade[-1], g, left, kin.ankle(p, "r"), kin.ankle(p, "l")]
            jump = [math.dist(a, b) for a, b in zip(now, old)] if old else [0] * 5
            old = now
            print(f"{i / m['fps'] + m['offset']:.2f} el {el:4.0f} yaw {yaw:5.0f} blade: head {head:5.2f} chest {chest:5.2f} floor "
                  f"{min(q[1] for q in blade) + 2.22:5.2f} left hand off {min(math.dist(left, q) for q in blade):.2f} soles r {low['r']:5.2f} l {low['l']:5.2f} "
                  "moves tip %.2f r %.2f l %.2f feet %.2f %.2f" % tuple(jump) + f" lift {p['root'][3]:.2f}")


if __name__ == "__main__":
    measure(sys.argv[1])
