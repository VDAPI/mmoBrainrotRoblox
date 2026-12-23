"""Frost Nova: thin layer over elementalVortex/wir.py (arms searched over the whole motion, body and ground kept clear):
a per-key look, and the left hand placed on the staff's shaft."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../elementalVortex"))
import wir  # noqa: E402

kin = wir.kin


def on(arm, along):
    """The point `along` studs up the weapon from the main hand (hips' frame)."""
    d = kin.direction(*arm[1])
    return tuple(arm[0][i] + d[i] * along for i in range(3))


def world(grip, aim, yaw):
    """A weapon planted in the world (the same place in every key), told in the frame of hips turned by yaw."""
    a = math.radians(-yaw)
    return ((grip[0] * math.cos(a) + grip[2] * math.sin(a), grip[1], -grip[0] * math.sin(a) + grip[2] * math.cos(a)),
            (aim[0], aim[1] - yaw))


def key(t, name, ease, arm, yaw, lift, tilt, waist, off, r, l, look=(0, 0), **o):
    """`look` = (elevation, yaw) of the face in the world; `arm` with a third value "w" = in the world; `off` a number = hold on to the shaft that far above the main hand."""
    if len(arm) == 3:
        arm = world(arm[0], arm[1], yaw)
    root = [tilt[0], yaw - 360 * round(yaw / 360), tilt[1], 0]
    neck = kin.neck_to({"root": root, "waist": list(waist)}, look) if look else [0, 0, 0]
    if isinstance(off, (int, float)):
        o["both"] = off
    return (t, name, ease, dict(yaw=yaw, lift=lift, tilt=tilt, waist=waist, grip=arm[0], aim=arm[1], neck=neck,
                                off=on(arm, off) if isinstance(off, (int, float)) else off, rAnk=r, lAnk=l, **o))


def solve(keys, mode, look=None):
    """wir.solve, then keys that name `both` (hands on one shaft) or `planted` are tightened: both arms searched
    together so the left hand really lies on the shaft and the planted end stays in its place; `stiff` (4) = how
    much the weapon's direction counts."""
    out, prev = [], None
    for (t, name, ease, sp), (_, _, _, res) in zip(keys, wir.solve(keys, mode, look)):
        pose = res["pose"]
        both, planted = sp.get("both"), sp.get("planted")
        if both is not None or planted:
            flat = dict(pose, root=[sp["tilt"][0], 0, sp["tilt"][1], sp["lift"]])
            seed = [x for s in "rl" for x in (*pose[s + "Shoulder"], pose[s + "Elbow"][0], pose[s + "Wrist"][0],
                                             pose[s + "Wrist"][2])]
            if both is None and prev:  # the hand that has just left the shaft: no jump to another solution
                seed[6:] = [*prev[6:10], 0, 0]
            want = kin.direction(*sp["aim"])

            def put(p):
                return wir.put(wir.put(flat, "r", p[:6]), "l", p[6:])

            def cost(p):
                q = put(p)
                g, d, h = kin.grip(q, "r"), kin.aim(q, "r", mode)[0], kin.grip(q, "l")
                c = (max(4, sp.get("stiff", 4) / 2) if planted else 1.5) * kin.d2(g, sp["grip"]) + sp.get("stiff", 4) * kin.d2(d, want) + 2e-5 * kin.d2(p, seed)
                goal = [g[i] + d[i] * both for i in range(3)] if both is not None else sp["off"]
                return c + (2 if planted else 1.5) * kin.d2(h, goal) + .6 * (wir.clip(q, "r", mode) + wir.clip(q, "l", None))

            free = both is not None
            p, _ = kin.descend(cost, seed, wir.LIM + (wir.LIM if free else wir.LIM[:4] + [(0, 0), (0, 0)]), (8, 4, 2, 1, .5))
            prev = p if free or prev else None
            q = put(p)
            for j in ("rShoulder", "rElbow", "rWrist", "lShoulder", "lElbow", "lWrist"):
                pose[j] = q[j]
            g, d, h = kin.grip(q, "r"), kin.aim(q, "r", mode)[0], kin.grip(q, "l")
            gap = kin.d2(h, [g[i] + d[i] * both for i in range(3)]) ** .5 if free else 0
            print(f"  {t:.2f} tightened: grip off {kin.d2(g, sp['grip']) ** .5:.2f}, left hand off the shaft {gap:.2f}")
        out.append((t, name, ease, res))
    return out
