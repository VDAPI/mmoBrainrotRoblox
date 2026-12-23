"""Both arms of the shieldOfFaith specs, key after key (the solver of radiance/swit.py): the weapon arm from the grip point
and the aim, the free arm from the hand's place and the palm's normal; every key starts from the previous key's angles and
a small pull keeps it near them, so no joint jumps to another solution on the way."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../tools/anim/film"))
import kin  # noqa: E402

RLIM = [(-90, 180), (-90, 90), (-120, 120), (3, 145), (-60, 60), (-60, 60)]
STAFF = [(-20, 110), (-45, 45), (-20, 110), (3, 70), (-60, 5), (-50, 50)]  # a nearly straight arm, the hand never bent back round a staff
LLIM = [(-60, 175), (-90, 90), (-110, 60), (4, 140), (-58, 58), (-58, 58), (-25, 25)]
RSEEDS = [[40, 0, 20, 60, -30, 0], [150, 0, 10, 10, -50, 0], [20, 0, 60, 60, -40, 0], [60, 40, 0, 60, 0, 0], [90, -40, 0, 20, 0, 0]]
LSEEDS = [[60, 0, -10, 40, 0, 40, 0], [40, 30, 10, 70, 0, 50, 0], [20, 0, -50, 20, 0, 0, 0]]


def best(cost, starts, lim):
    return min((kin.descend(cost, list(s), lim) for s in starts), key=lambda r: r[1])[0]


def solve(keys, mode, r, l, pull=4e-6, free=True, rlim=RLIM):
    """keys: (t, name, ease, {"pose": root and waist, "arm": (grip, el, yaw), "palm": (hand, normal), ankles, look});
    "seed" = the weapon arm's angles to start from and stay near instead of the previous key's; "angles" = the weapon arm as it is, nothing solved."""
    out = []
    for t, name, ease, sp in keys:
        sp = dict(sp)
        pose = dict(sp["pose"])
        spot, el, yaw = sp.pop("arm")
        hand, palm = sp.pop("palm")
        r = sp.pop("seed", r)
        n = math.sqrt(sum(a * a for a in palm))
        palm = [a / n for a in palm]
        want = kin.direction(el, yaw)
        f = kin.chain(pose, ["rShoulder", "rElbow", "rWrist"])
        g = kin.chain(pose, ["lShoulder", "lElbow", "lWrist"])

        def right(p, prev=tuple(r)):
            m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
            return (2 * kin.d2(kin.ap(m, (.96, -.16, -.01)), spot) + 2 * kin.d2(kin.ap(m, kin.AXIS[mode], 0), want)
                    + pull * kin.d2(p, prev))

        def left(p, prev=tuple(l)):
            m = g([p[:3], [p[3]], p[4:]])
            return (4 * kin.d2(kin.ap(m, (-.96, -.16, -.01)), hand) + .12 * kin.d2(kin.ap(m, (1, 0, 0), 0), palm)
                    + pull * kin.d2(p, prev) + 4e-6 * (p[4] ** 2 + 2 * p[6] ** 2))

        fixed = sp.pop("angles", None)
        r = list(fixed) if fixed else best(right, [r] + (RSEEDS if free else []), rlim)
        l = best(left, [l] + LSEEDS, LLIM)
        pose.update(rShoulder=r[:3], rElbow=[r[3], 0, 0], rWrist=[r[4], 0, r[5]],
                    lShoulder=l[:3], lElbow=[l[3], 0, 0], lWrist=l[4:])
        _, e, y = kin.aim(pose, "r", mode)
        if fixed:
            spot, want = kin.grip(pose, "r"), kin.direction(e, y)
        off = math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(kin.direction(e, y), want))))))
        miss = [math.sqrt(kin.d2(kin.grip(pose, s), p)) for s, p in (("r", spot), ("l", hand))]
        print(f"  {t:.2f} miss r {miss[0]:.2f} aim off {off:3.0f} l {miss[1]:.2f}  R {[round(a) for a in r]} L {[round(a) for a in l]}"
              + ("   !!" if max(miss) > .12 or off > 10 else ""))
        sp["pose"] = pose
        out.append((t, name, ease, sp))
    return out
