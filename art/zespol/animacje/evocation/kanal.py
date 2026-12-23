"""The evocation specs: a loop made of one long circle (0.4-1.4) and one short circle (1.4-2.0).

A channel of 3 s leaves the loop at 1.4 and jumps to 2.0, so 0.4, 1.4 and 2.0 are the same pose. turn(A, u) describes
both circles: the short one is smaller by as much as it is quicker, so the speed is the same at every seam too.
Arms: prayer/modlitwa.py (solved key after key from the previous key's angles), legs: frostTrap/noga.py. Four sets of keys: wand,
staff, and both for a mage who walks through the channel (move, 5A): no root and no legs there, the walk keeps them."""
import copy
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "prayer"))
import kin  # noqa: E402
import modlitwa  # noqa: E402
import noga  # noqa: E402

LONG = (.4, .6, .8, 1.0, 1.2)
SHORT = (1.55, 1.7, 1.85)
START, LEFT, RIGHT = 0.4, 1.4, 2.0
PULL = 2e-5  # how much an arm holds on to the previous key's angles


def loop(state, ease=0.0, small=0.6):
    """state(c, s): the row at a point of the circle; c = 0 out .. 1 in, s = the sideways part (both start at 0).
    ease: how much the circle slows down at its outer point."""
    rows = []
    for ts, a, t0, span in ((LONG, 1, .4, 1.0), (SHORT, small, 1.4, .6)):
        for t in ts:
            u = 2 * math.pi * (t - t0) / span
            k = 1 - (1 - ease) / a * span if a < 1 else ease  # equal speed at the seam
            u -= k * math.sin(u)
            rows.append((t, "HIT, the loop starts" if t == .4 else f"{'long' if a == 1 else 'short'} circle {(t - t0) / span:.2f}",
                         state(a * (1 - math.cos(u)) / 2, a * math.sin(u))))
    return rows


def stand(pose, s, foot):
    """noga.leg, but of all the ways to keep the sole on its place the one with the straightest knee: a rear foot goes up
    on its toes behind a long leg, a front one stays flat."""
    k = kin.side_x(s)
    out = math.radians(foot.get("out", 6))
    pole, f, (x, z) = (k * math.sin(out), 0, -math.cos(out)), (k * math.sin(out), -math.cos(out)), foot["at"]
    want = [(x + f[0] * d, z + f[1] * d) for d in (-noga.TOE, -noga.HEEL)]

    def cost(a):
        miss = noga.place(pose, s, a, pole)
        p = noga.sole(pose, s)
        ends = [[(p[i][n] + p[i + 1][n]) / 2 for n in range(3)] for i in (0, 2)]
        w = min(1, max(0, .5 + (ends[1][1] - ends[0][1]) / .1))
        slip = sum(q * ((e[0] - t[0]) ** 2 + (e[2] - t[1]) ** 2) for q, e, t in zip((w, 1 - w), ends, want))
        return 9 * (min(q[1] for q in p) - noga.GROUND) ** 2 + slip + 9 * miss ** 2 + 1.5e-6 * pose[s + "Knee"][0] ** 2

    lim = [(x - .6, x + .6), (-1.97, -1.2), (z - .8, z + .7)]
    a, _ = min((kin.descend(cost, st, lim, (.16, .08, .04, .02, .01, .005, .002)) for st in
                ([x, -1.95, z], [x, -1.85, z - .1], [x, -1.75, z - .2], [x, -1.6, z - .3], [x, -1.9, z + .1])), key=lambda r: r[1])
    noga.place(pose, s, a, pole)
    return abs(min(q[1] for q in noga.sole(pose, s)) - noga.GROUND)


def legs(pose, sp, near):
    """A standing sole on the ground, or an ankle in the air (frostTrap/noga.py); hips nearest to the key before."""
    for s in "rl":
        miss = noga.leg(pose, s, sp[s]) if "air" in sp[s] else stand(pose, s, sp[s])
        near[s] = pose[s + "Hip"] = min(noga.ramiona.twins(pose[s + "Hip"]), key=lambda w: kin.d2(w, near[s]))
        if miss > .04:
            print(f"  !! {s} leg short by {miss:.2f}")


def keys(rows, mode, walk):
    """rows: (t, name, dict(root, waist, look, wand=(hand, aim), staff=(hand, aim[, the fist's front]), free=(hand, palm), r, l));
    heights are given without the root's lift when the row has "ride". A walking mage's hands keep their place to the chest."""
    print("== solve", mode, "walk" if walk else "")
    out, prev, near = [], {"r": [10, 0, 10, 40, -30, 0, 0], "l": [20, 0, -10, 30, 0, 0, 0]}, {"r": [0] * 3, "l": [0] * 3}
    for t, name, sp in rows:
        lift = sp["root"][3]
        up = (0 if walk else lift) if sp.get("ride") else -lift if walk else 0
        pose = {"root": [0] * 4 if walk else list(sp["root"]), "waist": list(sp["waist"])}
        pose["neck"] = kin.neck_to(pose, sp["look"])[:2] + [0]
        if not walk:
            foot = {s: dict(sp[s], air=(sp[s]["air"][0], sp[s]["air"][1] + (up if sp.get("ride") else 0), sp[s]["air"][2]))
                    if "air" in sp[s] else sp[s] for s in "rl"}
            legs(pose, foot, near)
        hand, aim, *front = sp["staff" if mode == "upright" else "wand"]
        hand = (hand[0], hand[1] + up, hand[2])
        arm = (hand, front[0] if front else None, aim) if mode == "upright" else (hand, aim, None)
        p, palm = sp["free"]
        prev["r"], a = modlitwa.arms(pose, "r", arm, prev["r"], PULL)
        prev["l"], b = modlitwa.arms(pose, "l", ((p[0], p[1] + up, p[2]), palm), prev["l"], PULL)
        e, y = kin.aim(pose, "r", mode)[1:]
        knees = "" if walk else f"knees {pose['rKnee'][0]:.0f} {pose['lKnee'][0]:.0f}"
        print(f"{t:.2f} miss {a:.2f} {b:.2f} aim {e:4.0f}/{y:4.0f} R{[round(x) for x in prev['r']]} L{[round(x) for x in prev['l']]} {knees}",
              {f"{q}>{w}": round(v, 2) for (q, w), v in modlitwa.pietno.inside(pose).items() if q != "mace" or mode == "forward"} or "",
              "!!" if max(a, b) > .12 else "")
        out.append((t, name, None, {"pose": pose, "look": None}))  # the neck is solved here
    seam = next(k for k in out if k[0] == START)
    for t, name in ((LEFT, "= 0.4: a channel of 3 s leaves the loop here"), (RIGHT, "the loop's end = 0.4")):
        out.append((t, name, None, copy.deepcopy(seam[3])))
    out.sort(key=lambda k: k[0])
    if walk:
        for k in out:
            del k[3]["pose"]["root"]
    return out


def sets(rows):
    return keys(rows, "forward", False), [
        {"weapon": "staff", "move": True, "mode": "upright", "keys": keys(rows, "upright", True)},
        {"weapon": "staff", "mode": "upright", "keys": keys(rows, "upright", False)},
        {"move": True, "keys": keys(rows, "forward", True)}]
