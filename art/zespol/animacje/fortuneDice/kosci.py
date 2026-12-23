"""Keys of the fortuneDice specs: legs from the sole's place on the ground (frostTrap/noga.py: no toes in the ground or in the air),
arms key after key from the previous one (blindingLight/blysk.py: left hand by place, palm and elbow); level(): weapon by grip, aim and roll.
    key(t, name, ease, arm = (grip, elevation, yaw), root, waist, left hand, palm normal, left elbow, right foot, left foot)"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../blindingLight"), os.path.join(HERE, "../frostTrap")]
import blysk  # noqa: E402
import noga  # noqa: E402
from noga import kin, ramiona  # noqa: E402


def key(t, name, ease, arm, root, waist, hand, palm, elbow, r, l, look=(0, 0)):
    pose = {"root": root, "waist": waist}
    for s, foot in (("r", r), ("l", l)):
        miss = noga.leg(pose, s, foot)
        shin = noga.sole(pose, s)
        print(f"   {t:.2f} {s} foot {'!! short %.2f' % miss if miss > .04 else ''} toes {shin[0][1]:.2f} heel {shin[2][1]:.2f} knee {pose[s + 'Knee'][0]:.0f}")
    return (t, name, ease, {"pose": pose, "arm": arm, "spot": arm, "free": (hand, palm, elbow), "look": look})


def solve(keys, r, l):
    for s in ("r", "l"):
        near = [0, 0, 0]
        for k in keys:
            p = k[3]["pose"]
            near = p[s + "Hip"] = min(ramiona.twins(p[s + "Hip"]), key=lambda w: kin.d2(w, near))
    keys = blysk.solve(keys, "forward", r, l)
    return level(keys, r)


def level(keys, x):
    """The right arm again, with the thumb side of the fist kept up as well: the grip's roll decides how a staff (UPRIGHT mount) stands,
    a mace does not show it. Prints how far a staff leans and what it enters."""
    out = []
    for t, name, ease, sp in keys:
        sp = dict(sp, pose=dict(sp["pose"]))
        pose = sp["pose"]
        spot, el, yaw = sp.pop("spot")
        want = kin.direction(el, yaw)
        up = kin.direction(90 + el, yaw)
        f = kin.chain(pose, ["rShoulder", "rElbow", "rWrist"])
        prev = list(x)

        def cost(p, f=f, spot=spot, want=want, up=up, prev=prev):
            m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
            return (2 * kin.d2(kin.ap(m, blysk.GRIP), spot) + 1.2 * kin.d2(kin.ap(m, (0, 0, -1), 0), want)
                    + .8 * kin.d2(kin.ap(m, (0, 1, 0), 0), up) + 8e-6 * kin.d2(p, prev))

        x = min((kin.descend(cost, list(s), blysk.RLIM) for s in (prev, [-15, -30, 15, 50, -35, 0])), key=lambda r: r[1])[0]
        pose.update(rShoulder=x[:3], rElbow=[x[3], 0, 0], rWrist=[x[4], 0, x[5]])
        full = {**pose, "neck": kin.neck_to(pose, sp.get("look", (0, 0)))}
        m = kin.aim(pose, "r", "forward")
        s = kin.aim(pose, "r", "upright")
        print(f"   level {t:.2f} miss {math.sqrt(kin.d2(kin.grip(pose), spot)):.2f} mace {m[1]:.0f}/{m[2]:.0f} staff up {s[1]:.0f}/{s[2]:.0f}  R {[round(a) for a in x]}",
              {f"{a}>{b}": round(v, 2) for mode in ("forward", "upright") for (a, b), v in blysk.clip(full, mode).items()} or "")
        out.append((t, name, ease, sp))
    return out
