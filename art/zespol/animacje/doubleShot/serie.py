"""Shared bits of the doubleShot specs: the solvers of ../venomArrow/jad.py with hips that may also roll,
hips = (yaw, lean back, lift, lean right), and shots() that joins the first beats and the ending of each shot count."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "venomArrow"))
import numpy as np

import kin
from jad import Bow as _Bow, Crossbow as _Crossbow, euler, keys as _keys, mm, rot, tr  # jad puts the rest on the path
from kusza import LS, gap, twins, two_bone
from niebo import Bow as Angles
from ramie import FORE, RS, UP

GRIP, SIGHT = 0.42, 1.05  # the right hand that far behind the left fist; the fist that far left of the chest on screen


class Roll:
    def key(self, t, name, ease, hips, chest, bow, tip, hand, elbow, rfoot, lfoot, home=0.0, aimw=1.0):
        h = mm(mm(rot("z", -(hips[3] if len(hips) > 3 else 0)), rot("x", hips[1])), rot("y", hips[0]))
        c = mm(mm(rot("z", -chest[2]), rot("x", chest[1])), rot("y", chest[0]))
        pose = {"root": euler(h) + [hips[2]], "waist": euler(mm(tr(h), c))}
        miss, off = self.bow(pose, bow, tip, home, aimw)
        m, g = kin.worlds(pose)["lWrist"], kin.grip(pose, "l")
        if hand[0] == "stock":  # on the crossbow, that far along it from the left fist
            hand = [g[i] - m[i][2] * hand[1] + m[i][1] * hand[2] for i in range(3)]
        elif hand[0] == "draw":  # on the line of the shot, that far behind the bow hand (and that far to the right)
            hand = [g[i] + m[i][2] * hand[1] + (hand[2] if i == 0 else 0) for i in range(3)]
        miss2 = self.string(pose, hand, elbow, 0, home)
        print(f"{t:.3f} {name[:34]:34} weapon miss {miss:.2f} off {off[0]:.0f}/{off[1]:.0f} | right miss {miss2:.2f} "
              f"at {kin.fmt(kin.grip(pose, 'r'))} waist {[round(a) for a in pose['waist']]}")
        return (t, name, ease, {"pose": pose, "rAnk": rfoot, "lAnk": lfoot})


class Bow(Roll, _Bow):
    LIM = 58

    def bow(self, pose, at, tip, home=0.0, aimw=1.0):
        """at = ("arm", elevation of the forearm, its yaw (+ left), elbow bend): the straight-ish bow arm of
        ../arrowRain/niebo.py, exact in its aim; else a hand point (the way in and out)."""
        if at[0] == "arm":
            return Angles.bow(self, pose, (at[1], at[2], at[3], tip[2], -tip[1]), tip)
        if self.l and len(self.l) == 7:
            self.l = self.l[:5] + self.l[6:]
        return super().bow(pose, at, tip, home, aimw)


class Crossbow(Roll, _Crossbow):
    fist = None  # of the last key, so it does not jump

    def bow(self, pose, at, tip, home=0.0, aimw=1.0):
        """at = ("stock",): the fist and the elbow are found, not given: the stock aims true, the right hand reaches the
        back of it, the arm and the stock stay clear of the ribs, and the crossbow stays in the player's sight on the left
        of the body; ("stock", studs): one hand carries it that far out to the left; ("stock", studs, up): both hands,
        that far out and the fist that far above the middle of the chest (None = free). Else a hand point (feet home)."""
        if at[0] != "stock":
            return super().bow(pose, at, tip, home, aimw)
        sight, reach = (at[1], 0 if len(at) == 2 else 40) if len(at) > 1 else (SIGHT, 40)
        up, firm = (at[2], 8) if len(at) > 2 else (None, 3)
        near = self.fist
        m = kin.worlds({j: pose[j] for j in ("root", "waist")})["waist"]
        inv = tr(tuple(r[:3] for r in m))
        r = mm(inv, mm(mm(rot("y", tip[2]), rot("x", -tip[0])), rot("z", -tip[1])))
        loc = lambda p: [sum(inv[i][k] * (p[k] - m[k][3]) for k in range(3)) for i in range(3)]
        mid = kin.ap(m, (0, 1.1, 0))
        last = self.l if self.l and len(self.l) == 7 else [40, 0, 0, 60, 0, 0, 0]

        def cost(v, parts=False):
            g = loc(v[:3])
            p = two_bone(LS, [g[i] + .24 * r[i][1] + .01 * r[i][2] for i in range(3)], r, v[3] * 90)
            if p is None:
                return 99
            e, arm, over, out = p
            grip = [g[i] + r[i][2] * GRIP - r[i][1] * .06 for i in range(3)]
            miss = max(0, math.sqrt(kin.d2(grip, RS)) - (UP + FORE - .02))
            ribs = sum(max(0, .13 - gap([e[i] + (g[i] - e[i]) * t for i in range(3)])) for t in (0, .3, .6, .9))
            ribs += max(0, .05 - gap([g[i] + r[i][2] * .45 for i in range(3)])) + max(0, .13 - gap(grip))
            hidden = max(0, .87 * (v[0] - mid[0]) + .5 * (v[2] - mid[2]) + sight)
            low = max(0, mid[1] - .75 - v[1])
            c = .02 * over * over + 60 * out * out + reach * miss * miss + 25 * ribs * ribs + firm * hidden * hidden
            c += 2 * low * low if up is None else 3 * (v[1] - mid[1] - up) ** 2 + .01 * max(0, arm[3] - 95) ** 2
            c += .05 * kin.d2(e, self.want or (-1.35, .95, -.2))
            c += .2 * kin.d2(v[:3], near) if near else 0
            return (over, out, miss, ribs, hidden) if parts else c

        lim = [(-2, 1), (-1, 2), (-2.2, 0), (-9, 9)]
        seeds = [[x + mid[0], y + mid[1], z, q] for x, y, z in ((-.6, -.2, -1), (-.3, -.5, -.9)) for q in (0, 1, 2, 3)]
        v = min((kin.descend(cost, q, lim, (.3, .15, .07, .03)) for q in seeds), key=lambda c: c[1])[0]
        g = loc(v[:3])
        e, a, _, _ = two_bone(LS, [g[i] + .24 * r[i][1] + .01 * r[i][2] for i in range(3)], r, v[3] * 90)
        a[:3] = min(twins(a[:3]), key=lambda w: kin.d2(w, last))
        self.want, self.l, self.fist = e, a, v[:3]
        pose["lShoulder"], pose["lElbow"], pose["lWrist"] = a[:3], [a[3], 0, 0], a[4:]
        print("   fist", kin.fmt(v[:3]), "elbow bend %.0f" % a[3],
              "over %.0f out %.2f reach miss %.2f ribs %.2f hidden %.2f" % cost(v, True))
        return 0, (0, 0)


# Between two keys the game mixes the joints angle by angle, so two good poses can still throw a hand over the head.
# flow() lists every elbow and every writing of the shoulder that puts the hand of a key where it is, and picks the row of
# them (dynamic programming) whose mixes keep the hand and the elbow on the short way, off the ribs and the face.

def _rows(e):
    """Batch of kin.local rotations: n x 3 angles -> n x 3 x 3."""
    e = np.radians(e)
    cx, sx, cy, sy, cz, sz = (f(e[..., i]) for i in range(3) for f in (np.cos, np.sin))
    return np.stack([np.stack([cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx], -1),
                     np.stack([cx * sz, cx * cz, -sx], -1),
                     np.stack([-sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx], -1)], -2)


def _arm(a, s):
    """Chest frame: angles n x 7 -> elbow, grip, hand rotation."""
    k = kin.side_x(s)
    sh = np.array([k * .95, 1.37, 0])
    r1 = _rows(a[..., :3])
    el = r1 @ np.array([k * .01, -.57, 0]) + sh
    r2 = r1 @ _rows(np.stack([a[..., 3], 0 * a[..., 3], 0 * a[..., 3]], -1))
    wr = r2 @ np.array([0, -.72, 0]) + el
    r3 = r2 @ _rows(a[..., 4:7])
    return el, wr + r3 @ np.array([0, -.24, -.01]), r3


def _gap(p):
    q = np.abs(p - np.array([0, 1.05, 0])) - np.array([.72, .5, .36])
    return q.max(-1)


def _choices(pose, s):
    names = [s + "Shoulder", s + "Elbow", s + "Wrist"]
    v = np.array([list(pose[names[0]]) + [pose[names[1]][0]] + list(pose[names[2]])], float)
    el, g, r = (x[0] for x in _arm(v, s))
    out = [list(w) + list(v[0][3:]) for w in twins(list(v[0][:3]))]
    r = tuple(map(tuple, r))
    if s == "l":
        wr = [g[i] + .24 * r[i][1] + .01 * r[i][2] for i in range(3)]
        for n in range(0, 360, 10):
            p = two_bone(LS, wr, r, n)
            if p and p[2] < 1 and p[3] < .02:
                out += [w + p[1][3:] for w in twins(p[1][:3])]
    else:  # the right wrist stays straight
        d = g - np.array(RS)
        reach = min(np.linalg.norm(d), UP + FORE - .004)
        n = d / np.linalg.norm(d)
        u = (UP * UP - FORE * FORE + reach * reach) / (2 * reach)
        h = math.sqrt(max(1e-6, UP * UP - u * u))
        e1 = np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(n, e1)
        for q in range(0, 360, 8):
            e = np.array(RS) + n * u + h * (math.cos(math.radians(q)) * e1 + math.sin(math.radians(q)) * e2)
            hand = np.array(RS) + n * reach
            uy, fy = (np.array(RS) - e) / UP, (e - hand) / FORE
            c = float(np.clip(uy @ fy, -1, 1))
            if not .02 < math.sqrt(1 - c * c) or math.degrees(math.acos(c)) > 148:
                continue
            uz = (fy - c * uy) / math.sqrt(1 - c * c)
            ux = np.cross(uy, uz)
            out += [w + [math.degrees(math.acos(c)), 0, 0, 0] for w in twins(euler(tuple(zip(ux, uy, uz))))]
    a = np.array(out, float)
    e2, g2, _ = _arm(a, s)
    fore = np.stack([_gap(e2 + (g2 - e2) * f) for f in (.15, .4, .7, 1)], -1)
    want = np.linalg.norm(e2 - el, axis=-1)
    cost = (.8 if s == "r" else .5) * want ** 2 + 30 * (np.maximum(0, .14 - fore) ** 2).sum(-1)
    return a, cost


def _edge(a, b, s, weapon):
    """Cost matrix of going from every choice of a key to every choice of the next."""
    A, B = a[:, None, :], b[None, :, :]
    ea, ga, ra = _arm(A, s)
    eb, gb, rb = _arm(B, s)
    c = 1e-5 * ((A - B) ** 2).sum(-1)
    last = np.broadcast_to(ga, c.shape + (3,))
    for u in (.2, .4, .6, .8, 1):
        e, g, r = _arm(A + (B - A) * u, s)
        c = c + 3 * ((g - last) ** 2).sum(-1)
        last = g
        if u == 1:
            break
        c = c + .8 * ((e - (ea + (eb - ea) * u)) ** 2).sum(-1)
        for f in (.2, .6, 1):
            c = c + 12 * np.maximum(0, .13 - _gap(e + (g - e) * f)) ** 2
        c = c + 12 * np.maximum(0, .85 - np.linalg.norm(g - np.array([0, 2.42, 0]), axis=-1)) ** 2
        if s == "l":
            for i in (1, 2):
                want = ra[..., i] + (rb[..., i] - ra[..., i]) * u
                want = want / np.maximum(.3, np.linalg.norm(want, axis=-1, keepdims=True))
                c = c + 1.2 * ((r[..., i] - want) ** 2).sum(-1)
            tip = -r[..., 2] if weapon == "forward" else r[..., 1]
            for f in ((.6, 1.2) if weapon == "forward" else (-1.3, .8, 1.5)):
                c = c + 12 * np.maximum(0, .8 - np.linalg.norm(g + tip * f - np.array([0, 2.42, 0]), axis=-1)) ** 2
    return c


def flow(out, s, weapon):
    zero = np.zeros((1, 7))
    sets = [(zero, np.zeros(1))] + [_choices(sp["pose"], s) for _, _, _, sp in out] + [(zero, np.zeros(1))]
    best, back = sets[0][1], []
    for (a, _), (b, cb) in zip(sets, sets[1:]):
        m = best[:, None] + _edge(a, b, s, weapon)
        back.append(m.argmin(0))
        best = m.min(0) + cb
    i, total = 0, best[0]
    for n in range(len(out), 0, -1):
        i = back[n][i]
        v = sets[n][0][i]
        p = out[n - 1][3]["pose"]
        p[s + "Shoulder"], p[s + "Elbow"], p[s + "Wrist"] = [[float(x) for x in w] for w in (v[:3], (v[3], 0, 0), v[4:])]
    print(f"  flow {s}: {total:.2f}", [[round(x) for x in sp["pose"][s + "Shoulder"]] for _, _, _, sp in out])


def keys(rig, rows, start, looks=None, mode="upright"):
    out = _keys(rig, rows, start, looks or [(0, 0)] * len(rows), mode)
    for s in "rl":
        flow(out, s, mode)
    return out
