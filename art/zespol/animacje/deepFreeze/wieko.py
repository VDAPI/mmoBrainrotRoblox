"""Shared by the deepFreeze specs: stormArmor/burza.py keys, then
- left(): the left arm by counterspell/palm.py with the fingers' direction at every key, the keys solved in a given order,
  each from its neighbour, so the arm neither unwinds nor swings out between them;
- right(): single keys of the weapon arm solved again from a neighbour's angles (the staff does not wobble in a hold)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../stormArmor"), os.path.join(HERE, "../counterspell")]
import burza  # noqa: E402
import kin  # noqa: E402
import palm  # noqa: E402


def left(out, targets, fingers, order):
    """order: (key, the solved key it starts from, None = the hanging arm, or a pair of keys: half way)."""
    got = {}
    for i, j in order:
        if isinstance(j, tuple):
            near = [(a + b) / 2 for a, b in zip(got[j[0]], got[j[1]])]
        else:
            near = [0] * 6 if j is None else got[j]
        got[i] = palm.show(out[i][3]["pose"], targets[i]["hand"], near, fingers[i])


def right(out, targets, mode, order):
    names = ["rShoulder", "rElbow", "rWrist"]
    for i, j in order:
        pose, src, a = out[i][3]["pose"], out[j][3]["pose"], targets[i]
        was = [*src[names[0]], src[names[1]][0], src[names[2]][0], src[names[2]][2]]
        f, want = kin.chain(pose, names), kin.direction(*a["aim"])

        def cost(p):
            m = f([p[:3], [p[3]], [p[4], 0, p[5]]])
            return (kin.d2(kin.ap(m, (.96, -.16, -.01)), a["hand"]) + 2 * kin.d2(kin.ap(m, kin.AXIS[mode], 0), want)
                    + 1e-5 * kin.d2(p, was))

        v, c = kin.descend(cost, was, burza.LIM)
        pose[names[0]], pose[names[1]], pose[names[2]] = v[:3], [v[3], 0, 0], [v[4], 0, v[5]]
        if c > .1:
            print(f"  !! right {out[i][0]:.2f}: cost {c:.2f}")
