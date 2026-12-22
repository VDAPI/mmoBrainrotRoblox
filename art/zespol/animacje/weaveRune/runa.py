"""Arm chains of Woven Rune: every key's arm is solved from the previous key's angles, so the joints never jump to another
solution between two keys (kin.py starts afresh at each key and the staff then spins between them)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../tools/anim/film"))
import kin  # noqa: E402

LIM = [(-90, 180), (-90, 90), (-120, 120), (0, 150), (-60, 60), (-60, 60)]


def arm(body, s, grip, aim, mode, seed, pull=2e-5):
    """Angles (shoulder 3, elbow, wrist x, wrist z) of hand `s` at `grip`, the weapon along `aim` (None = free hand)."""
    f = kin.chain(body, [s + "Shoulder", s + "Elbow", s + "Wrist"])
    k = kin.side_x(s)
    want = aim and kin.direction(*aim)

    def cost(p):
        m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
        c = 2 * kin.d2(kin.ap(m, (.96 * k, -.16, -.01)), grip) + pull * kin.d2(p, seed) + 2e-4 * max(0, abs(p[1]) - 60) ** 2
        return c + 2 * kin.d2(kin.ap(m, kin.AXIS[mode], 0), want) if want else c

    lim = LIM if want else LIM[:4] + [(seed[4], seed[4]), (0, 0)]
    return kin.descend(cost, list(seed), lim, (8, 4, 2, 1, .5))[0]


def solve(keys, mode, rseed, lseed):
    """keys: (t, name, ease, {"pose", "arm", "off", ...}) -> the same with both arms as angles in "pose".
    A 4th value of "arm" = the angles to start this key from (else the previous key's)."""
    out = []
    for t, name, ease, sp in keys:
        sp = dict(sp)
        pose = dict(sp["pose"])
        rseed = arm(pose, "r", sp["arm"][0], sp["arm"][1:3], mode, sp["arm"][3] if len(sp["arm"]) > 3 else rseed)
        lseed = arm(pose, "l", sp["off"], None, mode, [*lseed[:4], sp.get("lw", 0), 0])
        for s, a in (("r", rseed), ("l", lseed)):
            pose[s + "Shoulder"], pose[s + "Elbow"], pose[s + "Wrist"] = a[:3], [a[3], 0, 0], [a[4], 0, a[5]]
        miss = kin.d2(kin.grip(pose, "r"), sp["arm"][0]) ** .5, kin.d2(kin.grip(pose, "l"), sp["off"]) ** .5
        if max(miss) > .15:
            print(f"  !! {name}: right misses {miss[0]:.2f}, left {miss[1]:.2f}")
        for k in ("arm", "off", "lw"):
            sp.pop(k, None)
        sp["pose"] = pose
        out.append((t, name, ease, sp))
    return out
