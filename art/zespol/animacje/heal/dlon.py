"""Left arm of heal: solves shoulder, elbow and wrist together from the hand's place and the palm's normal (kin.solve_hand keeps
the wrist as given, so it cannot turn the palm up). Every key starts from the previous one: the arm never flips between keys."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../tools/anim/film"))
import kin  # noqa: E402

LIM = [(-60, 175), (-90, 90), (-100, 60), (5, 145), (-58, 58), (-58, 58), (-25, 25)]


def solve(keys, seed=(20, 0, 0, 30, 0, 0, 0)):
    """keys: spec keys whose dict has "palm" = (hand, palm normal); fills lShoulder, lElbow, lWrist in "pose"."""
    x = list(seed)
    for key in keys:
        sp = key[3]
        hand, palm = sp.pop("palm")
        n = math.sqrt(sum(a * a for a in palm))
        palm = [a / n for a in palm]
        f = kin.chain(sp["pose"], ["lShoulder", "lElbow", "lWrist"])
        prev = list(x)

        def cost(p, hand=hand, palm=palm, f=f, prev=prev):
            m = f([p[:3], [p[3]], p[4:]])
            return (4 * kin.d2(kin.ap(m, (-.96, -.16, -.01)), hand) + .12 * kin.d2(kin.ap(m, (1, 0, 0), 0), palm)
                    + 4e-6 * kin.d2(p, prev) + 4e-6 * (p[4] ** 2 + 2 * p[6] ** 2))

        starts = [prev, [60, 0, -10, 40, 0, 40, 0], [40, 30, 10, 70, 0, 50, 0]]
        x, _ = min((kin.descend(cost, list(s), LIM) for s in starts), key=lambda r: r[1])
        m = f([x[:3], [x[3]], x[4:]])
        miss = math.sqrt(kin.d2(kin.ap(m, (-.96, -.16, -.01)), hand))
        q = kin.ap(m, (1, 0, 0), 0)
        off = math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(q, palm))))))
        print(f"   dlon {key[0]:.2f} miss {miss:.2f} palm off {off:3.0f} deg  arm {[round(a) for a in x]}")
        sp["pose"].update(lShoulder=x[:3], lElbow=[x[3], 0, 0], lWrist=x[4:])
    return keys
