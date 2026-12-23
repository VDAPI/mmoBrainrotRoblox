"""The prayer specs: legs that kneel or sit (../frostTrap/noga.py), both arms solved key after key from the previous
key's angles, and a calm breath for the loop.
    arm = (grip, mace, staff[, elbow]): the grip point; the wanted directions of the fist's front (a mace, a scepter)
          and of the fist's top (a holy staff), each (elevation, yaw) or None. One set of keys serves both mounts.
    free = (hand, palm normal[, elbow])
    breath(): the loop 0.4-2.0. A channel of 3 s leaves the loop at 1.4 and jumps to 2.0, so 0.4, 1.4 and 2.0 are the very
          same pose and 1.2 (where the film leaves it) is almost there: a deep breath, then a shallow one.
    python3 modlitwa.py FILM.json [step]    hands, aims, what is under the ground or in the body, jumps"""
import copy
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", d) for d in ("frostTrap", "brandOfLight")] + [os.path.join(HERE, "../../../../tools/anim/film")]
import kin  # noqa: E402
import noga  # noqa: E402
import pietno  # noqa: E402

LIM = {"r": [(-90, 180), (-90, 90), (-120, 120), (3, 145), (-60, 60), (-60, 60), (-60, 60)],
       "l": [(-60, 178), (-130, 90), (-150, 90), (3, 145), (-58, 58), (-58, 58), (-40, 40)]}
START = {"r": [10, 0, 10, 40, -30, 0, 0], "l": [20, 0, -10, 30, 0, 0, 0]}
SEEDS = {"r": [[40, 0, 30, 30, -40, 0, 0], [20, -40, 50, 50, 0, 0, 0], [50, 40, 0, 60, -40, 0, 0]],
         "l": [[70, 0, -10, 20, 0, 0, 0], [40, 0, -50, 40, 0, 0, 0], [40, 60, -30, 50, 0, 0, 0]]}


def arms(pose, s, spec, prev, pull):
    f = kin.chain(pose, [s + "Shoulder", s + "Elbow"])
    k = kin.side_x(s)
    hand, *dirs = spec[:3 if s == "r" else 2]
    elbow = spec[3 if s == "r" else 2] if len(spec) > (3 if s == "r" else 2) else None
    if s == "r":
        dirs = [(ax, kin.direction(*d)) for ax, d in zip(((0, 0, -1), (0, 1, 0)), dirs) if d]
        w = 1.2
    else:
        n = math.sqrt(sum(a * a for a in dirs[0]))
        dirs, w = [((1, 0, 0), [a / n for a in dirs[0]])], .12

    def cost(p):
        lo = f([p[:3], [p[3]]])
        m = kin.mul(lo, kin.local(s + "Wrist", [p[4], p[6], p[5]]))
        c = 4 * kin.d2(kin.ap(m, (.96 * k, -.16, -.01)), hand) + pull * kin.d2(p, prev) + 4e-6 * (p[4] ** 2 + p[5] ** 2 + 2 * p[6] ** 2)
        c += sum(w * kin.d2(kin.ap(m, ax, 0), d) for ax, d in dirs)
        return c + (.25 * kin.d2(kin.ap(lo, kin.P[s + "Elbow"]), elbow) if elbow else 0)

    p = min((kin.descend(cost, list(x), LIM[s], (16, 8, 4, 2, 1, .5, .2)) for x in [prev] + SEEDS[s]), key=lambda q: q[1])[0]
    pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = p[:3], [p[3], 0, 0], [p[4], p[6], p[5]]
    return p, math.sqrt(kin.d2(kin.grip(pose, s), hand))


def legs(pose, r, l, near):
    """at = (x, z), out: the sole on the ground; air = the ankle; knee = the side the knee points to. Always solved from the
    previous key's angles, so a level thigh (hip x near 90) never flips over."""
    root = kin.local("root", pose["root"])
    for s, foot in (("r", r), ("l", l)):
        k = kin.side_x(s)
        out = math.radians(foot.get("out", 6))
        fwd = (k * math.sin(out), 0, -math.cos(out))
        side = foot.get("knee") or fwd
        n = math.sqrt(sum(a * a for a in side))
        side = [a / n for a in side]
        prev = near.get(s, [0, 0, 0, 5])

        def cost(p):
            hip = kin.mul(root, kin.local(s + "Hip", p[:3]))
            m = kin.mul(hip, kin.local(s + "Knee", [p[3]]))
            knee, ank = kin.ap(m, (.34 * k, -1.02, 0)), kin.ap(m, (.34 * k, -1.95, 0))
            pts = [kin.ap(m, (.34 * k + dx, -2.22, z)) for z in (-.6, .3) for dx in (-.24, .24)]
            low = min(q[1] for q in pts)
            c = 3e-6 * sum((a - b) ** 2 for a, b in zip(p, prev))
            if "air" in foot:
                c += 6 * kin.d2(ank, foot["air"]) + 6 * max(0, noga.GROUND - .03 - low) ** 2
            else:
                x, z = foot["at"]
                c += 12 * (low - noga.GROUND) ** 2 + 6 * ((ank[0] - x) ** 2 + (ank[2] - z) ** 2)
                toe = kin.ap(m, (0, 0, -1), 0)
                c += .1 * ((toe[0] - fwd[0]) ** 2 + (toe[2] - fwd[2]) ** 2)
            h = kin.ap(root, (.34 * k, -.03, 0))
            mid = [knee[i] - (h[i] + ank[i]) / 2 for i in range(3)]
            ln = math.sqrt(sum(a * a for a in mid)) or 1
            return c + (.25 * min(1, ln * 3) * kin.d2([a / ln for a in mid], side)) + 6 * max(0, -2.03 - knee[1]) ** 2

        lim = [(-180, 180), (-180, 180), (-180, 180), (0, 120)]
        seeds = [list(prev), [15, 0, 0, 30], [50, 0, 0, 80]]
        for a in ([foot["air"]] if "air" in foot else [(foot["at"][0], -1.94, foot["at"][1] + d) for d in (0, -.15, .15)]):
            q = {"root": pose["root"]}
            noga.place(q, s, a, side)
            hip = min(noga.ramiona.twins(q[s + "Hip"]), key=lambda w: kin.d2(w, prev[:3]))
            seeds.append([max(lo, min(hi, v)) for v, (lo, hi) in zip(hip + q[s + "Knee"], lim)])
        p = min((kin.descend(cost, x, lim, (16, 8, 4, 2, 1, .5, .2)) for x in seeds), key=lambda q: q[1])[0]
        near[s] = p
        pose[s + "Hip"], pose[s + "Knee"] = p[:3], [p[3]]
        ank, want = kin.ankle(pose, s), foot.get("air") or (foot["at"][0], -1.95, foot["at"][1])
        if kin.d2(ank, want) > .15 ** 2:
            print(f"   {s} ankle {kin.fmt(ank)} wanted {want}")


def low(pose):
    """Lowest points: knees, soles / toes, seat."""
    w = kin.worlds(pose)
    out = {}
    for s in "rl":
        k = kin.side_x(s)
        out[s + "Knee"] = kin.ap(w[s + "Knee"], (.34 * k, -1.02, 0))[1] - .2
        out[s + "Foot"] = min(kin.ap(w[s + "Knee"], (.34 * k + x, -2.22, z))[1] for x in (-.24, .24) for z in (-.6, .3))
    out["seat"] = min(kin.ap(w.get("root", kin.IDENT), (x, -.35, z))[1] for x in (-.4, .4) for z in (-.3, .3))
    return {a: round(b, 2) for a, b in out.items()}


def solve(rows, pull=8e-6):
    """rows: (t, name, dict(root, waist, look, roll, arm, free, r, l[, like = t of the key whose legs to start from]))."""
    out, prev, near = [], dict(START), {}
    seen = {0: {}}
    for t, name, sp in rows:
        pose = {"root": list(sp["root"]), "waist": list(sp["waist"])}
        pose["neck"] = kin.neck_to(pose, sp.get("look", (0, 0)))[:2] + [sp.get("roll", 0)]
        near = dict(seen[sp["like"]]) if "like" in sp else near  # the way out: legs near the ones of a key on the way in
        legs(pose, sp["r"], sp["l"], near)
        seen[t] = dict(near)
        prev["r"], a = arms(pose, "r", sp["arm"], prev["r"], pull)
        prev["l"], b = arms(pose, "l", sp["free"], prev["l"], pull)
        e, y = kin.aim(pose, "r")[1:]
        e2, y2 = kin.aim(pose, "r", "upright")[1:]
        print(f"{t:.2f} miss {a:.2f} {b:.2f} mace {e:4.0f}/{y:4.0f} staff {e2:4.0f}/{y2:4.0f} R{[round(x) for x in prev['r']]} "
              f"L{[round(x) for x in prev['l']]} hips {[round(x) for x in near['r'][:3] + near['l'][:3]]} knees {pose['rKnee'][0]:.0f} {pose['lKnee'][0]:.0f} {low(pose)}",
              {f"{p}>{q}": round(v, 2) for (p, q), v in pietno.inside(pose).items()} or "", "!!" if max(a, b) > .12 else "")
        out.append((t, name, sp.get("ease"), {"pose": pose}))
    return out


def breath(out, rows, top, small=.32, left=.05):
    """out ends its way in at 0.4 (the loop's start) and has the key 0.8 = the top of the breath right after it."""
    i = next(n for n, k in enumerate(out) if k[0] == .4)
    rest, full = out[i][3]["pose"], out[i + 1][3]["pose"]
    sp = rows[i][2]

    def part(u):
        p = {j: [a + (b - a) * u for a, b in zip(rest[j], full[j])] for j in rest}
        legs(p, sp["r"], sp["l"], {s: rest[s + "Hip"] + rest[s + "Knee"] for s in "rl"})
        return {"pose": p}
    out[i + 1] = (top, *out[i + 1][1:])
    out[i + 2:i + 2] = [(1.2, "the breath runs out", None, part(left)),
                        (1.4, "the same pose as 0.4: a channel of 3 s leaves the loop here", None, copy.deepcopy(out[i][3])),
                        (1.68, "a shallow breath", None, part(small)),
                        (2.0, "the loop's end = 0.4", None, copy.deepcopy(out[i][3]))]
    return out


def between(out, t, r, l, name="the feet pass over the ground"):
    """A key halfway between its neighbours whose feet are set again (mixed angle by angle they would sink)."""
    i = next(n for n, k in enumerate(out) if k[0] > t)
    (ta, _, _, a), (tb, _, _, b) = out[i - 1], out[i]
    u = (t - ta) / (tb - ta)
    p = {j: [x + (y - x) * u for x, y in zip(a["pose"][j], b["pose"][j])] for j in a["pose"]}
    legs(p, r, l, {s: p[s + "Hip"] + p[s + "Knee"] for s in "rl"})
    out[i:i] = [(t, name, None, {"pose": p})]
    return out


if __name__ == "__main__":
    step = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    for m in json.load(open(sys.argv[1])):
        staff = "staff" in (m.get("weapon") or "")
        print("==", m["id"], m.get("weapon"))
        last, worst = None, []
        for i, fr in enumerate(m["frames"]):
            t = i / m["fps"] + m["offset"]
            pose = {j: (v if isinstance(v, list) else list(v)) for j, v in fr.items()}
            g, h = kin.grip(pose), kin.grip(pose, "l")
            d, e, y = kin.aim(pose, "r", "upright" if staff else "forward")
            tip = [a + (2.6 if staff else 1.9) * b for a, b in zip(g, d)]
            tail = [a - 1.7 * b for a, b in zip(g, d)] if staff else g
            now = [tip, g, h, kin.ankle(pose, "r"), kin.ankle(pose, "l"), kin.ap(kin.worlds(pose)["neck"], (0, 2.4, 0))]
            jump = [math.sqrt(kin.d2(a, b)) * m["fps"] for a, b in zip(now, last)] if last else [0] * 6
            last = now
            bad = {a: b for a, b in low(pose).items() if b < -2.27}
            if min(tip[1], tail[1]) < -2.2:
                bad["weapon"] = round(min(tip[1], tail[1]), 2)
            bad.update({f"{p}>{q}": round(v, 2) for (p, q), v in pietno.inside(pose).items() if v > .08 and not (staff and p == "mace")})
            worst.append((max(jump), t))
            if i % step == 0 or bad and i % 2 == 0:
                print(f"{t:.2f} aim {e:4.0f}/{y:4.0f} r{kin.fmt(g)} l{kin.fmt(h)} studs/s tip {jump[0]:.0f} r {jump[1]:.0f} l {jump[2]:.0f} feet {jump[3]:.0f} {jump[4]:.0f} head {jump[5]:.0f}", bad or "")
        print("fastest", sorted(worst)[-3:])
