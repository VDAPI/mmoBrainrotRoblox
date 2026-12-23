"""Pose helper of the blizzard specs: meteor/ciezar.py (both arms), and `ground`: keys set again on the smooth curve itself.

A foot that stands at two keys still sinks between them, because the angles are mixed, not the foot's place. ground() samples
the motion exactly as Logic/SkillPose plays a smooth motion (monotone cubic), solves the legs there again and adds the key,
so the upper body keeps its flow and the soles stay on the ground.

    out = ground(keys, [(t, right foot, left foot), ...])      feet as in frostTrap/noga.py; None = leave that leg alone"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../meteor"))
import ciezar  # noqa: E402
from ciezar import burza, kin  # noqa: E402

keys, noga = ciezar.keys, burza.noga


def _tangent(ks, i, j, c):
    if i == len(ks) - 1:
        return 0
    t, p = ks[i][0], ks[i][3]["pose"][j][c]
    t0, p0 = (ks[i - 1][0], ks[i - 1][3]["pose"][j][c]) if i else (0, 0)
    t1, p1 = ks[i + 1][0], ks[i + 1][3]["pose"][j][c]
    a, b = (p - p0) / max(1e-4, t - t0), (p1 - p) / max(1e-4, t1 - t)
    if a * b <= 0:
        return 0
    m = 3 * min(abs(a), abs(b))
    return max(-m, min(m, (a + b) / 2))


def sample(ks, t):
    i = next(n for n, k in enumerate(ks) if k[0] > t)
    b, a = ks[i], ks[i - 1] if i else None
    ta = a[0] if a else 0
    span = b[0] - ta
    u = (t - ta) / span
    pose = {}
    for j, v in b[3]["pose"].items():
        pose[j] = []
        for c, y in enumerate(v):
            x = a[3]["pose"][j][c] if a else 0
            if b[2]:
                e = {"in": u * u, "out": 1 - (1 - u) ** 2, "linear": u}[b[2]]
                pose[j].append(x + (y - x) * e)
                continue
            m0, m1 = _tangent(ks, i - 1, j, c) if a else 0, _tangent(ks, i, j, c)
            pose[j].append((2 * u ** 3 - 3 * u * u + 1) * x + (u ** 3 - 2 * u * u + u) * span * m0
                           + (3 * u * u - 2 * u ** 3) * y + (u ** 3 - u * u) * span * m1)
    return i, pose


def ground(ks, feet):
    out = list(ks)
    for t, r, l in feet:
        i, pose = sample(ks, t)
        for s, foot in (("r", r), ("l", l)):
            if foot:
                mid = pose[s + "Hip"]
                noga.leg(pose, s, foot)
                pose[s + "Hip"] = min(noga.ramiona.twins(pose[s + "Hip"]), key=lambda v: kin.d2(v, mid))
        n = next(n for n, k in enumerate(out) if k[0] > t)
        out.insert(n, (t, "the feet stay on the ground", out[n][2] if out[n][2] == "linear" else None, {"pose": pose}))
    return out
