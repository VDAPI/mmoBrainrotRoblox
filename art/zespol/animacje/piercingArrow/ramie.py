"""Right arm of the piercingArrow specs: luk.Rig.string solved by geometry (elbow on its circle round the shoulder-hand
line) instead of a descent, and written with the shoulder angles nearest to the neighbouring key. The game mixes keys
angle by angle, so a wound-up shoulder would throw the hand far out between two good poses."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "heavyBolt"))
import kin
from kusza import Hold, Rig, euler, gap, tr, twins

RS, UP, FORE = (.95, 1.37, 0), .57, .96  # the shoulder in the chest frame; shoulder-elbow, elbow-grip


class Arm:
    def string(self, pose, grip, elbow, wrist=0, home=0.0):
        m = kin.worlds({j: pose[j] for j in ("root", "waist")})["waist"]
        loc = lambda p: [sum(m[k][i] * (p[k] - m[k][3]) for k in range(3)) for i in range(3)]
        g, want = loc(grip), loc(elbow)
        v = [g[i] - RS[i] for i in range(3)]
        d = math.sqrt(sum(x * x for x in v))
        n = [x / d for x in v]
        reach = min(max(d, FORE - UP + .19), UP + FORE - .004)
        u = (UP * UP - FORE * FORE + reach * reach) / (2 * reach)
        h = math.sqrt(max(1e-6, UP * UP - u * u))
        ref = (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0)
        dot = sum(ref[i] * n[i] for i in range(3))
        e1 = [ref[i] - dot * n[i] for i in range(3)]
        q = math.sqrt(sum(x * x for x in e1))
        e1 = [x / q for x in e1]
        e2 = [n[1] * e1[2] - n[2] * e1[1], n[2] * e1[0] - n[0] * e1[2], n[0] * e1[1] - n[1] * e1[0]]
        hand = [RS[i] + n[i] * reach for i in range(3)]
        base = [x * (1 - home) for x in self.r] if self.r else [0] * 4
        best = None
        for s in range(0, 360, 4):
            c, z = math.cos(math.radians(s)), math.sin(math.radians(s))
            e = [RS[i] + n[i] * u + h * (c * e1[i] + z * e2[i]) for i in range(3)]
            uy, fy = [(RS[i] - e[i]) / UP for i in range(3)], [(e[i] - hand[i]) / FORE for i in range(3)]
            cos = max(-1, min(1, sum(a * b for a, b in zip(uy, fy))))
            sin, bend = math.sqrt(1 - cos * cos), math.degrees(math.acos(cos))
            if sin < .02 or bend > 148:
                continue
            uz = [(fy[i] - cos * uy[i]) / sin for i in range(3)]
            ux = [uy[1] * uz[2] - uy[2] * uz[1], uy[2] * uz[0] - uy[0] * uz[2], uy[0] * uz[1] - uy[1] * uz[0]]
            ribs = sum(max(0, .15 - gap([e[i] + (hand[i] - e[i]) * t for i in range(3)])) for t in (.1, .3, .5, .7, .9))
            for a in twins(euler(tr((ux, uy, uz)))):
                p = a + [bend]
                w = .25 * kin.d2(e, want) * (1 - home) + 3 * ribs + kin.d2(p, base) * (3e-5 if self.r else 4e-6)
                if best is None or w < best[0]:
                    best = (w, p)
        p = self.r = best[1]
        pose["rShoulder"], pose["rElbow"], pose["rWrist"] = p[:3], [p[3], 0, 0], [0, 0, 0]
        return math.sqrt(kin.d2(kin.grip(pose, "r"), grip))


class Bow(Arm, Rig):
    pass


class Crossbow(Arm, Hold):
    pass
