"""Bog serpent: the snake (tail tip, inner coil, neck, head, jaw) and the closed ring it lies in.

The mesh is two shells: the snake itself, from the tail's tip to the head, and a big ring closed on itself. The snake is
a true chain of joints down the middle of the tube. A closed ring cannot be a chain (its ends would tear apart), so each
stretch of it hangs on Root by a joint far ahead along its own tangent: a small turn about it shifts the stretch in or
out, and the wave of the `coil` chain then runs round the ring as a bulge. The levers are longer where the engine's wave
is weaker (its amplitude grows down a chain), so the ring moves the same all the way round and its ends meet.
The skin goes by the shells, not by distance: the ring never takes a bone of the coil that touches it.
"""
import json
import sys

import numpy as np

MODEL = "bogSerpent"

# ---- which shell every vertex belongs to (from the mesh the tool was given)
_d = json.load(open(f"{sys.argv[sys.argv.index('--meshes') + 1]}/Monsters.{MODEL}.json"))
_p = next(p for p in _d["parts"] if p.get("mesh"))
_P = np.array(_p["mesh"]["verts"], float).reshape(-1, 3) + _p["cf"][:3]
_F = np.array(_p["mesh"]["faces"], int).reshape(-1, 3)


def _shells():
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    _, first, weld = np.unique(np.round(_P, 3), axis=0, return_index=True, return_inverse=True)
    f, q = weld.ravel()[_F], _P[first]
    a = np.concatenate([f[:, 0], f[:, 1]]), np.concatenate([f[:, 1], f[:, 2]])
    _, s = connected_components(sparse.csr_matrix((np.ones(len(a[0])), a), shape=(len(q),) * 2), directed=False)
    big = np.argsort(-np.bincount(s))[:2]
    top = [q[s == b][:, 1].max() for b in big]
    snake, ring = big[int(np.argmax(top))], big[int(np.argmin(top))]
    key = {tuple(p): (1 if s[i] == ring else 2 if s[i] == snake else 0) for i, p in enumerate(np.round(q, 3))}
    return lambda x, y, z: np.array([key[tuple(p)] for p in np.round(np.stack([x, y, z], 1), 3)])


_shell = _shells()
on_ring = lambda x, y, z: _shell(x, y, z) != 2
on_snake = lambda x, y, z: _shell(x, y, z) != 1

# ---- the ring: (clockwise from above, degrees from the front; the middle of the tube there: radius, height)
RINGS = 10
START = 205
_mid = {0: (0.86, 0.21), 30: (0.91, 0.27), 60: (0.94, 0.34), 90: (0.84, 0.37), 120: (0.79, 0.34), 150: (0.82, 0.31),
        180: (0.91, 0.29), 210: (0.96, 0.26), 240: (0.91, 0.25), 270: (0.88, 0.25), 300: (0.88, 0.23), 330: (0.85, 0.21)}


def _ring(i):
    a = (START + 360 / RINGS * i) % 360
    k = sorted(_mid) + [360]
    v = [_mid[x % 360] for x in k]
    r, y = np.interp(a, k, [q[0] for q in v]), np.interp(a, k, [q[1] for q in v])
    a = np.radians(a)
    at = np.array([r * np.sin(a), y, -r * np.cos(a)])
    ahead = np.array([np.cos(a), 0, np.sin(a)])
    lever = 0.7 / (0.55 + 0.45 * i / (RINGS - 1))  # Logic/RigidMotion waveChain's share
    return f"Coil_{i + 1}", "Root", tuple(at + ahead * lever), tuple(at)


SNAKE = [(-0.25, 0.38, -0.22), (-0.46, 0.41, 0.08), (-0.46, 0.46, 0.36), (-0.26, 0.5, 0.6), (0.02, 0.45, 0.61),
         (0.24, 0.36, 0.44), (0.31, 0.3, 0.06)]
NECK = [(-0.15, 0.4, -0.4), (-0.04, 0.62, -0.53), (-0.04, 0.85, -0.48), (-0.08, 1.03, -0.34), (-0.12, 1.2, -0.23),
        (-0.13, 1.4, -0.24)]
BONES = [("Root", None, (0, 0, 0), (0, 0.3, 0))]
BONES += [_ring(i) for i in range(RINGS)]
BONES += [(f"Tail_{i + 1}", f"Tail_{i}" if i else "Root", SNAKE[i], SNAKE[i + 1]) for i in range(6)]
BONES += [(f"Neck_{i + 1}", f"Neck_{i}" if i else "Root", NECK[i], NECK[i + 1]) for i in range(5)]
BONES += [("Head", "Neck_5", NECK[5], (-0.1, 1.5, -0.65)), ("Jaw", "Head", (-0.12, 1.4, -0.35), (-0.09, 1.33, -0.63))]


def _jaw(x, y, z):
    """Under the lips' line; the fangs, which hang down to the lower lip, stay with the head."""
    lip = np.interp(-z, [0.34, 0.4, 0.5, 0.58, 0.59, 0.7], [1.38, 1.408, 1.405, 1.35, 1.342, 1.342])
    return on_snake(x, y, z) & (z < -0.36) & (y < lip) & (y > 1.28)


MASK = {n: on_ring if n.startswith("Coil") else on_snake for n, *_ in BONES[1:]}
MASK["Jaw"] = _jaw
MASK["Head"] = lambda x, y, z: on_snake(x, y, z) & ~_jaw(x, y, z) & (y > 1.1)
RADIUS = {"Jaw": 1.0}  # what the mask gives the jaw is the jaw's
SMOOTH = {"": 14, "Head": 5, "Jaw": 2}
NOSKIN = ["Root"]
