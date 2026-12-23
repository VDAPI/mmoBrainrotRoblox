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

MIDDLE = rz.Sculpt()
FEATURES = ("brow", "mouth", "chin")
FOLLOWS = {"beard_moustache": "mouth", "beard_handlebar": "mouth", "detail_eyepatch": "brow", "detail_monocle": "brow"}
_cache = {}


def feature_of(group):
    if group in FOLLOWS:
        return FOLLOWS[group]
    return "brow" if group.startswith("brows_") else "chin" if group.startswith("beard_") else None


def _patch(feature):
    if feature == "brow":
        x, z = np.meshgrid(np.linspace(0.07, 0.32, 9), rz.BROW_Z + np.linspace(-0.01, 0.05, 3))
        return MIDDLE.front(x.ravel(), z.ravel())
    if feature == "mouth":
        x, z = np.meshgrid(np.linspace(0.0, 0.17, 7), np.linspace(-0.245, -0.215, 3))
        return MIDDLE.front(x.ravel(), z.ravel())
    az, el = np.meshgrid(np.radians(np.linspace(0, 88, 14)), np.radians(np.linspace(-58, -18, 9)))
    D = np.stack([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)], -1).reshape(-1, 3)
    P = MIDDLE.shoot(np.broadcast_to(np.array([0, 0.0, -0.05]), D.shape), D)
    return P[(P[:, 2] > -0.60) & (P[:, 1] > 0.02)]


def fit(face):
    """{feature: (wide, forward, up)} and the worst gap in studs per feature."""
    if face in _cache:
        return _cache[face]
    import twarze
    shape = twarze.FACES[face][0]
    s = rz.Sculpt(shape)
    out, gap = {}, {}
    for f in FEATURES:
        P = _patch(f)
        up = -0.5 * shape.chin_z if f == "chin" else 0.0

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
    _cache[face] = out, gap
    return _cache[face]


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
    import twarze
    for face in twarze.FACES:
        q, gap = fit(face)
        print(face, q, "pod / nad skora:", gap)
