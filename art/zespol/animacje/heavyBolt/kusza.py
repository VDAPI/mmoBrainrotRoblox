"""Crossbow hold of the heavyBolt specs, meant as the reference for every crossbow shot of the Hunter.

Builds on ../aimedShot/luk.py. The crossbow is not placed in the air: stock(...) puts its BUTT at a point of the chest
(the pocket of the right shoulder, or the hip under the right elbow) and derives both hands from it, so the stock stays
on the body whatever the hips, the chest and the recoil do. Data/WeaponLooks: the left fist holds the stock 0.5 studs in
front of the butt; the right hand sits on the trigger, 0.3 behind and a little under the left fist.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "aimedShot"))
import kin
from luk import Rig, euler, mm, rot, tr

BUTT, TRIGGER = 0.5, 0.3
SHOULDER = (0.5, 1.4, -0.45)  # chest frame at rest: the pocket inside the right shoulder
HIP = (0.46, 0.58, -0.54)     # low on the right side of the belly, under the elbow: any lower is out of the left arm's reach


def body(hips, chest):
    h = mm(rot("x", hips[1]), rot("y", hips[0]))
    c = mm(rot("x", chest[1]), rot("y", chest[0]))
    return {"root": euler(h) + [hips[2]], "waist": euler(mm(tr(h), c))}


def stock(hips, chest, butt, tip, slide=0.0):
    """Hands for the butt at chest point `butt` (moved `slide` studs along the aim) and the aim tip = (pitch, cant,
    yaw) of luk.Rig.bow (pitch + = nose down)."""
    m = kin.worlds(body(hips, chest))["waist"]
    b = kin.ap(m, butt)
    o = mm(mm(rot("y", tip[2]), rot("x", -tip[0])), rot("z", -tip[1]))
    fwd, up = [-o[i][2] for i in range(3)], [o[i][1] for i in range(3)]
    left = [b[i] + fwd[i] * (BUTT + slide) for i in range(3)]
    right = [left[i] - fwd[i] * TRIGGER - up[i] * 0.06 for i in range(3)]
    return left, right


def depth(p, box):
    """How deep a point sits in a box ((lo), (hi)); 0 outside."""
    return max(0, min(min(p[i] - box[0][i], box[1][i] - p[i]) for i in range(3)))


CHEST, HEAD = ((-.72, .5, -.38), (.72, 1.6, .38)), ((-.5, 1.95, -.5), (.5, 2.9, .5))


def clip(pose):
    """Deepest point of the forearms and the stock in the chest / the head: name -> studs."""
    w = kin.worlds(pose)
    out = {}
    lw = w["lWrist"]
    g = kin.ap(lw, (-.96, -.16, -.01))
    d = [-lw[i][2] for i in range(3)]
    segs = {"stock": ([g[i] - d[i] * .45 for i in range(3)], [g[i] + d[i] * 1.6 for i in range(3)])}
    for s in "rl":
        k = kin.side_x(s)
        segs[s + "Arm"] = (kin.ap(w[s + "Elbow"], (.96 * k, .8, 0)), kin.grip(pose, s))
    for name, (a, b) in segs.items():
        for bone, box in (("waist", CHEST), ("neck", HEAD)):
            m = w.get(bone, w["waist"])
            inv = tr(tuple(r[:3] for r in m))
            for n in range(13):
                p = [a[i] + (b[i] - a[i]) * n / 12 - m[i][3] for i in range(3)]
                q = [sum(inv[i][j] * p[j] for j in range(3)) for i in range(3)]
                v = depth(q, box)
                if v > out.get(name + ">" + bone, .03):
                    out[name + ">" + bone] = round(v, 2)
    return out


LS = (-.95, 1.37, 0)  # the left shoulder, chest frame at rest


def gap(p):
    """Distance of a chest-frame point from the ribs (negative inside)."""
    return max(abs(p[0]) - .72, abs(p[1] - 1.05) - .5, abs(p[2]) - .36)


def twins(v):
    """The same shoulder rotation written in every way that stays within +-180: the game mixes keys angle by angle."""
    out = []
    for x, y, z in (v, (180 - v[0], v[1] + 180, v[2] + 180)):
        for i in (-360, 0, 360):
            for j in (-360, 0, 360):
                for k in (-360, 0, 360):
                    w = [x + i, y + j, z + k]
                    if all(abs(a) <= 180 for a in w):
                        out.append(w)
    return out


def two_bone(s, w, r, swivel):
    """Left arm from the shoulder s to the wrist w with the hand frame r, the elbow at `swivel` degrees round the
    line between them. -> elbow, [shoulder x y z, elbow, wrist x y z], degrees over the wrist limit, studs out of reach."""
    a, b = .57, .72
    v = [w[i] - s[i] for i in range(3)]
    d = math.sqrt(sum(x * x for x in v))
    n = [x / d for x in v]
    reach = min(max(d, abs(a - b) + .3), a + b - .005)
    u = (a * a - b * b + reach * reach) / (2 * reach)
    h = math.sqrt(max(1e-6, a * a - u * u))
    e1 = [0 - n[0] * n[1], 1 - n[1] * n[1], 0 - n[2] * n[1]]
    q = math.sqrt(sum(x * x for x in e1))
    e1 = [x / q for x in e1]
    e2 = [n[1] * e1[2] - n[2] * e1[1], n[2] * e1[0] - n[0] * e1[2], n[0] * e1[1] - n[1] * e1[0]]
    c, z = math.cos(math.radians(swivel)), math.sin(math.radians(swivel))
    e = [s[i] + n[i] * u + h * (c * e1[i] + z * e2[i]) for i in range(3)]
    w2 = [s[i] + n[i] * reach for i in range(3)]
    uy, fy = [(s[i] - e[i]) / a for i in range(3)], [(e[i] - w2[i]) / b for i in range(3)]
    cos = max(-1, min(1, sum(x * y for x, y in zip(uy, fy))))
    sin = math.sqrt(1 - cos * cos)
    bend = math.degrees(math.acos(cos))
    if sin < .02 or bend > 148:
        return None
    uz = [(fy[i] - cos * uy[i]) / sin for i in range(3)]
    ux = [uy[1] * uz[2] - uy[2] * uz[1], uy[2] * uz[0] - uy[0] * uz[2], uy[0] * uz[1] - uy[1] * uz[0]]
    fore = mm(tr((ux, uy, uz)), rot("x", bend))
    wrist = euler(mm(tr(fore), r))
    over = sum(max(0, abs(x) - 58) for x in wrist)
    return e, euler(tr((ux, uy, uz))) + [bend] + [max(-58, min(58, x)) for x in wrist], over, abs(d - reach)


class Hold(Rig):
    """Rig with rows whose hands come from the stock on the body. The left arm crosses the chest to the stock, so its
    solver minds the way round the ribs and also turns the wrist (y), which luk.Rig.bow leaves at 0: without the twist the
    elbow can only bend against the chest and the fist never reaches a shouldered stock."""

    want = None  # the left elbow of the last key (chest frame), so it does not jump between keys

    def bow(self, pose, at, tip, home=0.0, aimw=1.0):
        m = kin.worlds(pose)["waist"]
        inv = tr(tuple(r[:3] for r in m))
        o = mm(mm(rot("y", tip[2]), rot("x", -tip[0])), rot("z", -tip[1]))
        local = lambda p: [sum(inv[i][k] * (p[k] - m[k][3]) for k in range(3)) for i in range(3)]
        best = None
        for cant in (0, -8, 8, -16, 16):  # a few degrees of cant are free, the muzzle is not
            r = mm(inv, mm(o, rot("z", cant)))
            hand = local(at)
            wr = [hand[i] + .24 * r[i][1] + .01 * r[i][2] for i in range(3)]
            for n in range(72):
                p = two_bone(LS, wr, r, n * 5)
                if p is None:
                    continue
                elbow, angles, over, miss = p
                pull = kin.d2(elbow, self.want) if self.want else .3 * kin.d2(elbow, (-1.2, 1.3, -.4))
                mid = lambda t: [elbow[i] + (hand[i] - elbow[i]) * t for i in range(3)]
                ribs = sum(max(0, .15 - gap(mid(t))) for t in (.25, .5, .75, 1))
                base = [x * (1 - home) for x in self.l] if self.l else [40, 10, 60, 40, 0, 0, 0]
                angles[:3] = min(twins(angles[:3]), key=lambda v: kin.d2(v, base))
                turn = kin.d2(angles, base) * (4e-5 if self.l else 1e-5)
                c = over * .05 + 6 * ribs + pull * (1 - home) + abs(cant) * .01 + 30 * miss + turn
                if best is None or c < best[0]:
                    best = (c, angles, elbow)
        _, a, elbow = best
        self.want, self.l = elbow, a
        pose["lShoulder"], pose["lElbow"], pose["lWrist"] = a[:3], [a[3], 0, 0], a[4:]
        lw = kin.worlds(pose)["lWrist"]
        off = [math.degrees(math.acos(max(-1, min(1, sum(lw[i][k] * o[i][k] for i in range(3)))))) for k in (1, 2)]
        return math.sqrt(kin.d2(kin.grip(pose, "l"), at)), off

    def braced(self, t, name, ease, hips, chest, butt, tip, elbow, rfoot, lfoot, slide=0.0, aimw=2.0):
        left, right = stock(hips, chest, butt, tip, slide)
        return (t, name, ease, hips, chest, left, tip, right, elbow, rfoot, lfoot, 0, aimw)

    def held(self, t, name, ease, hips, chest, butt, tip, elbow, rfoot, lfoot, aimw=2.0):
        """Like braced, but the butt is a point of the world (character frame), not of the chest: a stock carried outside
        the body under the forearm, where the player's camera sees it. Then the ram is simply the way the butt travels."""
        o = mm(mm(rot("y", tip[2]), rot("x", -tip[0])), rot("z", -tip[1]))
        fwd, up = [-o[i][2] for i in range(3)], [o[i][1] for i in range(3)]
        left = [butt[i] + fwd[i] * BUTT for i in range(3)]
        right = [left[i] - fwd[i] * TRIGGER - up[i] * 0.06 for i in range(3)]
        return (t, name, ease, hips, chest, left, tip, right, elbow, rfoot, lfoot, 0, aimw)

    def track(self, rows, start):
        out = super().track(rows, start)
        for t, name, _, sp in out:
            c = clip(sp["pose"])
            if c:
                print(f"  clip {t:.2f} {name[:24]}: {c}")
        return out
