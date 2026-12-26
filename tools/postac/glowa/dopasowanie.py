"""How brows and facial hair made on the middle face sit on each face: one mesh serves all eight.

    python -I dopasowanie.py            prints the residuals and the rows of Data/HeadB.faces

place(face, feature, points): x * wide, then forward and up (studs on the head of 1.2). `wide` keeps a beard on a broad
jaw and on a narrow one; the game does the same with the part's Size.X. Fitted so the middle face's skin lands on the
other face's skin.
"""

import os
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rzezba as rz  # noqa: E402

import twarze  # noqa: E402

CAST = rz.Sculpt()  # the face the beards and ornaments are sculpted on, and
MIDDLE = rz.Sculpt(twarze.short(rz.FaceShape(), {})[0])  # the middle one of the faces the game shows
FEATURES = ("brow", "mouth", "chin")
FOLLOWS = {"beard_moustache": "mouth", "beard_handlebar": "mouth", "detail_eyepatch": "brow", "detail_monocle": "brow"}
_cache = {}


def feature_of(group):
    if group in FOLLOWS:
        return FOLLOWS[group]
    return "brow" if group.startswith("brows_") else "chin" if group.startswith("beard_") else None


def _patch(feature, mid):
    if feature == "brow":
        x, z = np.meshgrid(np.linspace(0.07, 0.32, 9), rz.BROW_Z + np.linspace(-0.01, 0.05, 3))
        return mid.front(x.ravel(), z.ravel())
    if feature == "mouth":
        x, z = np.meshgrid(np.linspace(0.0, 0.17, 7), np.linspace(-0.245, -0.215, 3) + mid.s.mouth_dz)
        return mid.front(x.ravel(), z.ravel())
    az, el = np.meshgrid(np.radians(np.linspace(0, 88, 14)), np.radians(np.linspace(-58, -18, 9)))
    D = np.stack([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)], -1).reshape(-1, 3)
    P = mid.shoot(np.broadcast_to(np.array([0, 0.0, -0.05]), D.shape), D)
    return P[(P[:, 2] > -0.60) & (P[:, 1] > 0.02)]


def fit(face, cast=False):
    """{feature: (wide, forward, up)} and the worst gap in studs per feature. `cast`: between the first shapes, which the
    beards' and the eye ornaments' own scripts work with."""
    if (face, cast) in _cache:
        return _cache[face, cast]
    mid, shape = (CAST, twarze.MEN[face][0]) if cast else (MIDDLE, twarze.FACES[face][0])
    s = rz.Sculpt(shape)
    out, gap = {}, {}
    for f in FEATURES:
        P = _patch(f, mid)
        up = -0.5 * (shape.chin_z - mid.s.chin_z) if f == "chin" else 0.0

        def move(q):
            return P * [q[0], 1, 1] + [0, q[1], q[2]]

        def cost(q):
            # staying near the natural place costs a little: a smooth cheek does not tell up from forward
            return np.concatenate([s.sdf(move(q)), [0.15 * (q[0] - 1), 0.6 * (q[2] - up)]])

        q = least_squares(cost, [1.0, 0.0, up], bounds=([0.85, -0.06, -0.05], [1.15, 0.06, 0.05])).x
        if f != "chin":
            q[0] = 1.0
        out[f] = tuple(round(float(v), 3) for v in q)
        d = s.sdf(move(q))
        gap[f] = (round(float(d.min()), 3), round(float(d.max()), 3))
    _cache[face, cast] = out, gap
    return _cache[face, cast]


RISE = ((-0.90, 0.066), (-0.475, 0.060), (rz.MOUTH_Z, 0.020), (-0.170, 0.016), (-0.090, 0.0), (1.0, 0.0))


def settle(v, steps=8):
    """Points made on CAST moved to MIDDLE: up with the mouth and the chin, then as far from its skin as they were from
    CAST's. What hangs free of the face keeps its shape."""
    v = np.asarray(v, float)
    was = CAST.sdf(v)
    z, up = zip(*RISE)
    q = v + np.stack([0 * was, 0 * was, np.interp(v[:, 2], z, up)], -1)
    t = np.clip((0.30 - was) / 0.26, 0, 1)
    k = t * t * (3 - 2 * t)
    for _ in range(steps):
        q = q + MIDDLE.normal(q, 0.03) * (0.8 * k * (was - MIDDLE.sdf(q)))[:, None]
    return q


def settled(name, kit):
    """A finished beard or ornament (wlosy.Kit) on the faces the game shows."""
    if name.startswith(("beard_", "detail_")):
        for verts, *_ in kit.parts.values():
            verts[:] = [settle(p) for p in verts]
    return kit


def place(face, feature, v):
    if feature is None:
        return v
    w, fwd, up = fit(face)[0][feature]
    return np.asarray(v, float) * [w, 1, 1] + [0, fwd, up]


def matrix(face, feature):
    """place() as a 4 x 4."""
    w, fwd, up = fit(face)[0][feature] if feature else (1.0, 0.0, 0.0)
    return ((w, 0, 0, 0), (0, 1, 0, fwd), (0, 0, 1, up), (0, 0, 0, 1))


if __name__ == "__main__":
    for face in twarze.FACES:
        q, gap = fit(face)
        print(face, q, "pod / nad skora:", gap)
