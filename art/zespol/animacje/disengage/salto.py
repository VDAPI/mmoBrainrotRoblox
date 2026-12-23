"""Shared bits of the disengage specs: rows of a body that flips over. Legs from ../frostTrap/noga.py, arms from
../falconDive/ramiona.py, unwound over the whole motion by ../windstep/wiatr.py.
stand(...): on the ground; targets in the character frame, root as it is seen (pitch - = forward), flip = degrees already
turned backwards, added after the solving. air(...): in the flight; hands, elbows, feet and the weapon's aim in the frame of
the hips (as if the body stood upright at rest), root = the real (pitch, yaw, roll, lift); a hand / elbow given as
W(x, y, z) is a point of the world (a palm on the ground).
A left arm with tip=(elevation, yaw, cant) holds the weapon exactly: the shot goes to (elevation, yaw), the weapon's own up is
canted to the left by `cant` degrees; hand = then the GRIP. The wrist only bends 58 degrees: the forearm has to slope to the
weapon from above (a hand well below the shoulder, or a canted weapon)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path[:0] = [os.path.join(HERE, "..", "doubleShot"), os.path.join(HERE, "..", "heavyBolt"), os.path.join(HERE, "..", "windstep"), os.path.join(HERE, "../../../../tools/anim/film")]
from wiatr import between, unwind  # noqa: E402,F401  (puts noga, ramiona and kin on the path)
import kin  # noqa: E402
from serie import flow  # noqa: E402
from kusza import LS, gap, mm, rot, tr, two_bone  # noqa: E402
import noga  # noqa: E402
import ramiona  # noqa: E402


class W(tuple):
    def __new__(cls, *p):
        return super().__new__(cls, p)


def stand(t, name, root, waist, look, r, l, rf, lf, flip=0, tilt=0):
    return noga.key(t, name, None, list(root), list(waist), look, r, l, rf, lf, tilt), (flip + root[0], *root[1:])


def air(t, name, root, waist, neck, r, l, rf, lf):
    m = kin.local("root", root)

    def loc(p):
        if not isinstance(p, W):
            return p
        return tuple(sum(m[a][i] * (p[a] - m[a][3]) for a in range(3)) for i in range(3))

    arms = [dict(d, hand=loc(d["hand"]), elbow=loc(d["elbow"])) for d in (r, l)]
    feet = [dict(air=f[0], knee=f[1] if len(f) > 1 else (0, 0.2, -1)) for f in (rf, lf)]
    k = noga.key(t, name, None, [0, 0, 0, 0.0], list(waist), (0, 0), *arms, *feet)
    k[3]["pose"]["neck"] = list(neck)
    return k, tuple(root)


RS = (.95, 1.37, 0)


def hold(pose, hand, tip, kind, near, draw=None):
    """The left arm that holds the weapon near `hand` (up to 0.45 off it) pointing exactly at tip; near = the elbow and the
    place of the exact key before (chest frame / world), so that a held weapon does not wander. draw = (behind, up) of the right wrist from the fist, along the weapon: the fist
    then stays where the right arm can reach that point. -> the elbow, the right wrist's place"""
    m = kin.worlds({j: pose[j] for j in ("root", "waist")})["waist"]
    inv = tr(tuple(r[:3] for r in m))
    turned = [(dc, mm(inv, mm(mm(rot("y", tip[1]), rot("x", tip[0])), rot("z", tip[2] + dc)))) for dc in range(-32, 33, 8)]
    best = None
    steps = (0, -.15, .15, -.3, .3)
    for d in ((x, y, z) for x in steps for y in steps for z in steps):
        g = [sum(inv[i][k] * (hand[k] + d[k] - m[k][3]) for k in range(3)) for i in range(3)]
        for dc, r in turned:
            fix = .4 * math.sqrt(sum(x * x for x in d)) + .006 * abs(dc)
            if best and fix > best[0]:
                continue
            for n in range(0, 360, 10):
                q = two_bone(LS, [g[i] + .24 * r[i][1] + .01 * r[i][2] for i in range(3)], r, n)
                if q is None:
                    continue
                e, arm, over, miss = q
                if draw:
                    h = [g[i] + r[i][2] * draw[0] + r[i][1] * draw[1] for i in range(3)]
                    fix2 = 8 * max(0, math.sqrt(kin.d2(h, RS)) - 1.27) + 3 * max(0, .2 - gap(h))
                else:
                    fix2 = 0
                c = fix + fix2 + .08 * over + 30 * miss + .3 * kin.d2(e, near or (-1.3, 1.1, -.2))
                if best and c > best[0]:
                    continue
                c += 6 * sum(max(0, .13 - gap([e[i] + (g[i] - e[i]) * f for i in range(3)])) for f in (0, .3, .6, .9))
                pose["lShoulder"], pose["lElbow"], pose["lWrist"] = arm[:3], [arm[3], 0, 0], arm[4:]
                c += 6 * ramiona.sink(pose, kind)[0]
                if best is None or c < best[0]:
                    best = (c, arm, e, over, miss, dc)
    c, arm, e, over, miss, dc = best
    pose["lShoulder"], pose["lElbow"], pose["lWrist"] = arm[:3], [arm[3], 0, 0], arm[4:]
    print(f"   hold cost {c:.2f} over {over:.0f} miss {miss:.2f} cant {dc:+d} grip {kin.fmt(kin.grip(pose, 'l'))} aim",
          [round(x) for x in kin.aim(pose, 'l', 'forward')[1:]], "sink", ramiona.sink(pose, kind))
    w = kin.worlds(pose)["lWrist"]
    g = kin.grip(pose, "l")
    return e, draw and tuple(g[i] + w[i][2] * draw[0] + w[i][1] * draw[1] for i in range(3))


def low(root, s, x, z, knee):
    """A foot on its toes or heel at x, z: the ankle at the height that puts the lowest edge of the sole on the ground."""
    y = -1.8
    for _ in range(12):
        pose = {"root": list(root)}
        noga.place(pose, s, (x, y, z), knee)
        y += noga.GROUND - min(p[1] for p in noga.sole(pose, s))
    return dict(air=(x, y, z), knee=knee)


def solve(rows, start, mode, kind):
    arms, near = {}, None
    for i, ((t, _, _, sp), _) in enumerate(rows):
        L = sp["L"]
        if "tip" in L:
            print(f"{t:.2f}", end="")
            pose = dict(sp["pose"])
            near, right = hold(pose, L["hand"], L["tip"], kind, near, L.get("draw"))
            arms[i] = {j: pose[j] for j in ("lShoulder", "lElbow", "lWrist")}
            if right:
                sp["R"] = dict(sp["R"], hand=right)
    keys = noga.solve([k for k, _ in rows], start, mode, kind)
    for i, arm in arms.items():
        keys[i][3]["pose"].update(arm)
    for (_, _, _, sp), (_, root) in zip(keys, rows):
        sp["pose"]["root"] = list(root)
        sp["look"] = None
    for joint in ("rHip", "lHip", "rShoulder", "lShoulder"):
        unwind([sp["pose"] for _, _, _, sp in keys], joint)
    for side in "rl":  # the elbows whose mixes keep the hands on the short way
        flow(keys, side, mode)
    return keys


def measure(path):
    """Every frame of a dump.luau film: soles, right hand and head over the ground, the fastest joint, weapon."""
    import json
    for m in json.load(open(path)):
        print("==", m["id"], m["weapon"], round(m["duration"] - 0.25, 2))
        up = "crossbow" not in m["weapon"]
        last = None
        for i, p in enumerate(m["frames"]):
            if i / m["fps"] > m["duration"] - .22:
                break
            w = kin.worlds(p)
            low = [min(q[1] for q in noga.sole(p, s)) + 2.22 for s in "rl"]
            head = min(kin.ap(w["neck"], (x, y, z))[1] for x in (-.5, .5) for y in (1.95, 2.9) for z in (-.5, .5)) + 2.22
            _, el, yaw = kin.aim(p, "l", "forward")
            d, name = ramiona.sink(p, "bow" if up else "crossbow")
            pts = [kin.grip(p, s) for s in "rl"] + [kin.ankle(p, s) for s in "rl"]
            jump = [kin.d2(a, b) ** .5 for a, b in zip(pts, last)] if last else [0] * 4
            last = pts
            print(f"{i / m['fps'] + m['offset']:.3f} pitch {p['root'][0]:4.0f} lift {p['root'][3]:5.2f} soles r {low[0]:5.2f} l {low[1]:5.2f} "
                  f"head {head:5.2f} rHand {kin.fmt(pts[0])} lHand {kin.fmt(pts[1])} el {el:4.0f} yaw {yaw:4.0f} in {name} {d:.2f} "
                  "step rH %.2f lH %.2f rF %.2f lF %.2f" % tuple(jump))


if __name__ == "__main__":
    measure(sys.argv[1])
