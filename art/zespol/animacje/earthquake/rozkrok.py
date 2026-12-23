"""Pose helper of animacje.earthquake: a broad straddle. kin.py keeps the hip's own turn, so a deep bent leg set wide cannot
reach its ankle; here the thigh turns out (toe degrees) and the knee goes over the foot. Also the jump helper `air`.

legs(KEYS): keys whose spec has "toe": degrees get both legs solved from rAnk / lAnk with that turn-out."""
import sys

sys.path.insert(0, "tools/anim/film")
import kin  # noqa: E402


def air(lift, sp):
    """Hands and feet given for a body standing at lift 0."""
    sp = dict(sp)
    sp["root"] = (*sp["root"], lift)
    for k in ("arm", "shield"):
        p = sp[k][0]
        sp[k] = ((p[0], p[1] + lift, p[2]), *sp[k][1:])
    for k in ("rAnk", "lAnk"):
        p = sp[k]
        sp[k] = (p[0], p[1] + lift, p[2])
    return sp


def legs(keys):
    out = []
    for t, n, e, sp in keys:
        sp = dict(sp)
        toe = sp.pop("toe", None)
        if toe is not None:
            pose = sp["pose"]
            for s in ("r", "l"):
                k, target = kin.side_x(s), sp.pop(s + "Ank")
                f = kin.chain(pose, [s + "Hip", s + "Knee"])

                def cost(p):
                    m = f([p[:3], [p[3]]])
                    return kin.d2(kin.ap(m, (.34 * k, -1.95, 0)), target) + 4e-6 * (p[1] + k * toe) ** 2

                x, _ = min((kin.descend(cost, st, [(-60, 125), (-80, 80), (-60, 60), (0, 120)], (8, 4, 2, 1, .5, .25))
                            for st in ([60, -k * toe, 10 * k, 90], [80, -k * toe, 0, 100], [30, -k * toe, 30 * k, 50])),
                           key=lambda r: r[1])
                pose[s + "Hip"], pose[s + "Knee"] = [float(v) for v in x[:3]], [float(x[3])]
                miss = kin.d2(kin.ankle(pose, s), target) ** .5
                if miss > .05:
                    print(f"  !! {t:.2f} {s} leg misses by {miss:.2f}")
        out.append((t, n, e, sp))
    return out
