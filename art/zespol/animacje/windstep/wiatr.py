"""Shared bits of the windstep specs. Arms and legs come from ../frostTrap/noga.py; here a row is written in the frame of
the hips (`H`: turned by the root's yaw and carried by its lift), and `spin` adds whole-body turns after the solving, so a
key in the middle of a pirouette is solved like a standing pose."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frostTrap"))
import kin
import noga
import ramiona


def row(t, name, root, waist, look, r, l, rf, lf, tilt=0, spin=0, neck=None):
    """r / l = dict(hand, elbow[, aim]) in the hips' frame (origin at the hips' yaw and lift, no tilt); feet as in noga
    (on the ground: character frame; `air`: hips' frame); spin = degrees of turn added to the root's yaw."""
    a = math.radians(root[1])

    def H(p, lift=root[3]):
        return (p[0] * math.cos(a) + p[2] * math.sin(a), p[1] + lift, -p[0] * math.sin(a) + p[2] * math.cos(a))

    def arm(d):
        d = dict(d, hand=H(d["hand"]), elbow=H(d["elbow"]))
        if "aim" in d:
            d["aim"] = (d["aim"][0], d["aim"][1] + root[1])
        return d

    def foot(d):
        if "air" not in d:
            return d
        return dict(d, air=H(d["air"]), knee=H(d.get("knee", (0, 0, -1)), 0))

    k = noga.key(t, name, None, list(root), waist, look, arm(r), arm(l), foot(rf), foot(lf), tilt)
    if neck:
        k[3]["pose"]["neck"] = list(neck)
    return k, spin


def solve(rows, start):
    keys = noga.solve([k for k, _ in rows], start, "upright", "bow")
    for (_, _, _, sp), (_, spin) in zip(keys, rows):
        sp["pose"]["root"][1] += spin
        sp["look"] = None
    for joint in ("rHip", "lHip", "rShoulder", "lShoulder"):
        unwind([sp["pose"] for _, _, _, sp in keys], joint)
    return keys


def unwind(poses, joint):
    """Of the equal angle triples of every key takes the chain that starts from rest, returns to rest and turns least
    (noga only looks at the key before: the recovery then kicked the leg round)."""
    zero = [0, 0, 0]
    best = [(0, zero, [])]
    for p in poses:
        best = [min((c + kin.d2(a, w), w, way + [w]) for c, a, way in best) for w in ramiona.twins(p[joint])]
    _, way = min((c + kin.d2(a, zero), way) for c, a, way in best)
    for p, w in zip(poses, way):
        p[joint] = w


def tangents(keys):
    """Logic/SkillPose.tangentsOf for a smooth motion without a loop: keys = [(t, pose)], the first one at rest."""
    out = [{j: [0] * len(v) for j, v in keys[0][1].items()}]
    for (ta, a), (tb, b), (tc, c) in zip(keys, keys[1:], keys[2:]):
        m = {}
        for j in b:
            m[j] = []
            for x, y, z in zip(a[j], b[j], c[j]):
                d, e = (y - x) / (tb - ta), (z - y) / (tc - tb)
                lim = 3 * min(abs(d), abs(e))
                m[j].append(0 if d * e <= 0 else max(-lim, min(lim, (d + e) / 2)))
        out.append(m)
    return out + [out[0]]


def between(keys, rows):
    """Adds keys on the motion's own curve with the legs solved again, so a standing foot neither sinks nor slides while the
    knees bend: rows = (t, name, right foot, left foot[, lift]); a foot as in noga (character frame) or None = as the
    curve has it."""
    for t, name, rf, lf, *lift in rows:
        poses = [(k[0], k[3]["pose"]) for k in keys]
        poses.insert(0, (0, {j: [0] * len(v) for j, v in poses[0][1].items()}))
        tan = tangents(poses)
        i = max(n for n, (s, _) in enumerate(poses) if s < t)
        (ta, a), (tb, b) = poses[i], poses[i + 1]
        h, u = tb - ta, (t - ta) / (tb - ta)
        w = (2 * u ** 3 - 3 * u * u + 1, (u ** 3 - 2 * u * u + u) * h, 3 * u * u - 2 * u ** 3, (u ** 3 - u * u) * h)
        pose = {j: [w[0] * p + w[1] * q + w[2] * r + w[3] * s for p, q, r, s in zip(a[j], tan[i][j], b[j], tan[i + 1][j])] for j in a}
        if lift:
            pose["root"][3] = lift[0]
        for s, foot in (("r", rf), ("l", lf)):
            if foot:
                near = pose[s + "Hip"]
                miss = noga.leg(pose, s, foot)
                pose[s + "Hip"] = min(ramiona.twins(pose[s + "Hip"]), key=lambda v: kin.d2(v, near))
                if miss > .03:
                    print(f"  !! {t} {name}: {s} foot misses by {miss:.2f}")
        keys.insert(i, (t, name, None, {"pose": pose, "look": None}))
    return keys
