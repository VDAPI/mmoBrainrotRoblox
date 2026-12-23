"""Both arms of the lightRay specs, solved key after key: every key starts from the previous key's angles and from a few
other postures, and a small pull keeps it near the previous key, so the arms reach their targets without changing to
another solution on the way (kin.py starts afresh at each key)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../tools/anim/film"))
import kin  # noqa: E402

LIM = [(-90, 180), (-90, 90), (-120, 120), (0, 150), (-60, 60), (-60, 60)]
R = [[40, 0, 20, 60, -30, 0], [20, 0, 60, 90, -40, 0], [0, 0, 15, 60, -55, 0], [-70, 65, 60, 125, -60, -60], [-35, 80, 55, 85, -50, -50]]
L = [[60, 0, -20, 40, 0, 0], [85, 0, 0, 5, 0, 0], [85, -40, 0, 10, 0, 0], [40, 0, 0, 60, 0, 0], [30, -40, 0, 120, 0, 0]]


def arm(body, s, grip, aim, mode, seed, pull):
    f = kin.chain(body, [s + "Shoulder", s + "Elbow", s + "Wrist"])
    k = kin.side_x(s)
    want = aim and kin.direction(*aim)

    def cost(p):
        m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
        c = 2 * kin.d2(kin.ap(m, (.96 * k, -.16, -.01)), grip) + pull * kin.d2(p, seed)
        return c + 2 * kin.d2(kin.ap(m, kin.AXIS[mode], 0), want) if want else c

    lim = LIM if want else LIM[:4] + [(seed[4], seed[4]), (0, 0)]
    starts = [seed] + [[*p[:4], seed[4], 0] if not want else p for p in (R if want else L)]
    return min((kin.descend(cost, list(p), lim, (16, 8, 4, 2, 1, .5)) for p in starts), key=lambda r: r[1])[0]


def solve(keys, mode, rseed, lseed, pull=3e-6):
    """keys: (t, name, ease, {"pose", "arm": (grip, el, yaw), "off", "lw": left wrist, ...}) -> both arms as angles."""
    out = []
    for t, name, ease, sp in keys:
        sp = dict(sp)
        pose = dict(sp["pose"])
        rseed = arm(pose, "r", sp["arm"][0], sp["arm"][1:3], mode, rseed, pull)
        lseed = arm(pose, "l", sp["off"], None, mode, [*lseed[:4], sp.get("lw", 0), 0], pull)
        for s, a in (("r", rseed), ("l", lseed)):
            pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = a[:3], [a[3], 0, 0], [a[4], 0, a[5]]
        miss = kin.d2(kin.grip(pose, "r"), sp["arm"][0]) ** .5, kin.d2(kin.grip(pose, "l"), sp["off"]) ** .5
        if max(miss) > .1:
            print(f"  !! {t:.2f} {name[:20]}: right misses {miss[0]:.2f}, left {miss[1]:.2f}")
        out.append((t, name, ease, {**{k: v for k, v in sp.items() if k not in ("arm", "off", "lw")}, "pose": pose}))
    return out
