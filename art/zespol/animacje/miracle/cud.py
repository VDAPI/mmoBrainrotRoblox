"""Both arms of the miracle specs, key after key from the previous key's angles, so no joint jumps to another
solution on the way. "arm" = (grip point, elevation, yaw[, elbow]); "free" = (left hand, palm normal[, elbow]): an elbow
point is a wish (weaker than the hand), it raises the forearm before the eyes; "cover" = `free` is given in the chest's
rest frame and leans with it. Prints what misses and what enters the body.
    python3 cud.py FILM.json     every frame of a dump.luau film: hands, aim, soles, clipping, jumps of the weapon"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../../../../tools/anim/film"), os.path.join(HERE, "../brandOfLight")]
import kin  # noqa: E402
import pietno  # noqa: E402  (inside(): what the weapon and the forearms enter)

RLIM = [(-90, 180), (-90, 90), (-120, 120), (3, 145), (-60, 60), (-60, 60)]
LLIM = [(-60, 178), (-130, 90), (-150, 90), (3, 145), (-58, 58), (-58, 58), (-25, 25)]
SEEDS = [[44, 4, 16, 3, -60, 1], [20, 0, 40, 20, -40, 0], [60, -20, 10, 20, -50, 0]]
LSEEDS = [[150, 0, -10, 10, 0, 0, 0], [70, 0, -10, 20, 0, 0, 0]]
GRIP = (.96, -.16, -.01)


def clip(pose, mode):
    """pietno.inside for both mounts (staff: 1.7 studs down and 2.6 up the shaft)."""
    out = {k: v for k, v in pietno.inside(pose).items() if k[0] != "mace" or mode == "forward"}
    if mode == "upright":
        w, g, d = kin.worlds(pose), kin.grip(pose), kin.aim(pose, "r", mode)[0]
        for s in (-1.6, -1.2, -.8, -.4, 0, .4, .8, 1.2, 1.6, 2, 2.4):
            p = [g[i] + d[i] * s for i in range(3)]
            for part, j, box in (("chest", "waist", pietno.CHEST), ("head", "neck", pietno.HEAD)):
                v = pietno.depth(w[j], p, box) + .08
                if v > .05:
                    out["staff", part] = max(v, out.get(("staff", part), 0))
    return out


def solve(keys, mode, r, l, pull=6e-6):
    """"same" = t: the pose of the key at t again (the loop's end); "roll": the head's roll against the chest. arm = (grip point, elevation, yaw[, elbow]) or the weapon arm's six angles as they are (shoulder, elbow, wrist x and z)."""
    out = []
    for t, name, ease, sp in keys:
        if "same" in sp:  # the loop's end is its start, angle for angle
            again = next(k for k in out if k[0] == sp["same"])
            r, l = again[3]["last"]
            out.append((t, name, ease, again[3]))
            continue
        sp = dict(sp)
        pose = dict(sp["pose"])
        fixed = sp.pop("arm")
        spot, el, yaw, *relb = fixed if len(fixed) < 6 else ((0, 0, 0), 0, 0)
        hand, palm, *lelb = sp.pop("free")
        n = math.sqrt(sum(a * a for a in palm))
        palm = [a / n for a in palm]
        want = kin.direction(el, yaw)
        base = kin.worlds({j: pose[j] for j in ("root", "waist")})["waist"]

        if sp.pop("cover", False):
            hand, palm, lelb = kin.ap(base, hand), kin.ap(base, palm, 0), [kin.ap(base, lelb[0])]

        def side(p, s, prev):
            up = kin.mul(base, kin.local(s + "Shoulder", p[:3]))
            lo = kin.mul(up, kin.local(s + "Elbow", [p[3]]))
            m = kin.mul(lo, kin.local(s + "Wrist", [p[4], p[6] if len(p) > 6 else 0, p[5]]))
            return kin.ap(lo, kin.P[s + "Elbow"]), m, pull * kin.d2(p, prev)

        def right(p, prev=tuple(r)):
            e, m, c = side(p, "r", prev)
            c += 2 * kin.d2(kin.ap(m, GRIP), spot) + 2 * kin.d2(kin.ap(m, kin.AXIS[mode], 0), want)
            return c + (.15 * kin.d2(e, relb[0]) if relb else 0)

        def left(p, prev=tuple(l)):
            e, m, c = side(p, "l", prev)
            c += 4 * kin.d2(kin.ap(m, (-.96, -.16, -.01)), hand) + .1 * kin.d2(kin.ap(m, (1, 0, 0), 0), palm)
            return c + 4e-6 * (p[4] ** 2 + 2 * p[6] ** 2) + (.5 * kin.d2(e, lelb[0]) if lelb else 0)

        r = list(fixed) if len(fixed) == 6 else min((kin.descend(right, list(x), RLIM) for x in [r] + SEEDS), key=lambda q: q[1])[0]
        l = min((kin.descend(left, list(x), LLIM) for x in [l] + LSEEDS), key=lambda q: q[1])[0]
        pose.update(rShoulder=r[:3], rElbow=[r[3], 0, 0], rWrist=[r[4], 0, r[5]],
                    lShoulder=l[:3], lElbow=[l[3], 0, 0], lWrist=[l[4], l[6], l[5]])
        d, e, y = kin.aim(pose, "r", mode)
        if len(fixed) == 6:
            spot, want = kin.grip(pose, "r"), d
        off = math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(d, want))))))
        miss = [math.sqrt(kin.d2(kin.grip(pose, s), p)) for s, p in (("r", spot), ("l", hand))]
        full = {**pose, "neck": sp["pose"].get("neck") or kin.neck_to(pose, sp.get("look", (0, 0)))}
        print(f"  {t:.2f} miss r {miss[0]:.2f} aim off {off:3.0f} l {miss[1]:.2f}  R {[round(a) for a in r]} L {[round(a) for a in l]}",
              "!!" if max(miss) > .15 or off > 10 else "", {f"{a}>{b}": round(v, 2) for (a, b), v in clip(full, mode).items()} or "")
        sp["pose"], sp["last"] = pose, (r, l)
        if "roll" in sp:  # the head nearer upright than the chest
            pose["neck"] = kin.neck_to(pose, sp.get("look", (0, 0)))[:2] + [sp["roll"]]
        out.append((t, name, ease, sp))
    return out


if __name__ == "__main__":
    for m in json.load(open(sys.argv[1])):
        mode = "upright" if "staff" in (m.get("weapon") or "") else "forward"
        print("==", m["id"], m.get("weapon"))
        prev = None
        for i, fr in enumerate(m["frames"]):
            d, el, yaw = kin.aim(fr, "r", mode)
            g = kin.grip(fr)
            tip = [a + 1.7 * b for a, b in zip(g, d)]
            low = min(g[1] - 1.6 * d[1], tip[1]) if mode == "upright" else tip[1]
            w = kin.worlds(fr)
            toe = [math.degrees(math.asin(kin.ap(w[j], (0, 0, -1), 0)[1])) for j in ("rKnee", "lKnee")]
            print(f"{i / m['fps']:.2f} aim {el:4.0f}/{yaw:4.0f} r{kin.fmt(g)} l{kin.fmt(kin.grip(fr, 'l'))} tip {kin.d2(tip, prev) ** .5 if prev else 0:.2f} "
                  f"low {low:5.2f} toes {toe[0]:3.0f} {toe[1]:3.0f} ank {kin.fmt(kin.ankle(fr, 'r'))} {kin.fmt(kin.ankle(fr, 'l'))}",
                  {f"{a}>{b}": round(v, 2) for (a, b), v in clip(fr, mode).items()} or "")
            prev = tip
