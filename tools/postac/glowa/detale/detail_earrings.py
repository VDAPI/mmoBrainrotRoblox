"""detail_earrings: a pair of gold drop earrings. A cut stud sits in the lobe, two links of chain hang from it, and under
them a blue stone cut as a drop, both sides alike, in a gold collar with a bead at its point.

The ears are one shape on all eight faces (only face_bearded's are 8% bigger), so the stud goes deep into the lobe and
the chain hangs clear of the bigger ear. The stones are turned half to the front, half to the side: from the front, the
side and behind they are equally wide, and hang straight down, well off the widest jaw (face_stern: x 0.46)."""

import math

import numpy as np
import rzezba as rz
from detale.detail_circlet import drop, faceted
from wlosy import HEAD, Kit, V, unit, vertex_normals

TURN = math.radians(48)  # which way the stones look: 0 = the front, 90 = the side
LOBE = V(0.60, -0.046, -0.112)  # beside the lobe's middle
STONE_W, STONE_HI, STONE_LO = 0.046, 0.046, 0.066
N_CUT = 10


def lobe():
    """The skin of the right lobe at LOBE's height and the way out of it."""
    v, n, _, q = rz.ear_grid(HEAD, 1)
    best = None
    for f in q:
        for a, b, c in ((f[0], f[1], f[2]), (f[0], f[2], f[3])):
            m = np.stack([v[b] - v[a], v[c] - v[a], V(1, 0, 0)], -1)
            if abs(np.linalg.det(m)) < 1e-12:
                continue
            s, t, d = np.linalg.solve(m, LOBE - v[a])
            if s >= -1e-6 and t >= -1e-6 and s + t <= 1 + 1e-6 and (best is None or d < best[0]):
                best = d, unit(n[a] * (1 - s - t) + n[b] * s + n[c] * t)
    return LOBE - V(best[0], 0, 0), best[1]


def stud(k, P, N, r=0.025):
    """A low cut button, its shank wide and deep in the lobe."""
    A = unit(np.cross(V(0, 0, 1), N))
    B = np.cross(N, A)
    n = 8
    a = 2 * math.pi * (np.arange(n) + 0.5) / n

    def ring(rad, h, turn=0.0):
        b = a + turn
        return P + N * h + (np.cos(b)[:, None] * A + np.sin(b)[:, None] * B) * rad

    v = np.concatenate([ring(r, -0.020), ring(r, 0.010), ring(r * 0.52, 0.024, math.pi / n)])
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    for q in f:  # the button's wall, each face looking away from its axis
        faceted(k, "gold", v, [q], unit(v[list(q)].mean(0) - P - N * (N @ (v[list(q)].mean(0) - P))))
    f = [(n + i, n + (i + 1) % n, 2 * n + i) for i in range(n)]
    f += [(n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)]
    faceted(k, "gold", v, f + [tuple(range(2 * n, 3 * n))], N, 1.3)


def link(k, C, X, half, wide, wire, n=8, sides=3):
    """An upright oval link, `X` across it."""
    Z = V(0, 0, 1)
    Y = np.cross(Z, X)
    a = 2 * math.pi * np.arange(n) / n
    O = X * (np.sin(a) * wide)[:, None] + Z * (np.cos(a) * half)[:, None]
    R = unit(X * (np.sin(a) / wide)[:, None] + Z * (np.cos(a) / half)[:, None])
    b = 2 * math.pi * np.arange(sides) / sides
    v = (C + O[:, None] + (R[:, None] * np.cos(b)[None, :, None] + Y * np.sin(b)[None, :, None]) * wire).reshape(-1, 3)
    f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) % n * sides + (j + 1) % sides, (i + 1) % n * sides + j)
         for i in range(n) for j in range(sides)]
    k.closed("gold", v, np.full((len(v), 2), 0.5), f)


def pendant(k, C, X, Y, Z):
    """The stone in its collar, C the middle of the girdle, Y the way it looks; the back is cut like the front."""
    line = drop(N_CUT, STONE_W, STONE_HI, STONE_LO)
    n = N_CUT
    away = unit(np.roll(line, -1, 0) - np.roll(line, 1, 0))[:, ::-1] * [-1, 1]
    away *= np.sign(np.sum(away * line, -1, keepdims=True))

    def ring(o, y):
        q = line + away * o
        return C + X * q[:, :1] + Z * q[:, 1:] + Y * y

    # the collar: a wide outer face, lips folded in over the girdle on both sides
    prof = [ring(-0.003, 0.010), ring(0.007, 0.019), ring(0.015, 0.0), ring(0.007, -0.019), ring(-0.003, -0.010)]
    v = np.concatenate(prof)
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
         for j in range(4) for i in range(n)]
    p = v[list(f[n])]
    if np.cross(p[1] - p[0], p[2] - p[0]) @ (p.mean(0) - C) < 0:
        f = [q[::-1] for q in f]
    k.add("gold", v, vertex_normals(v, f), np.full((len(v), 2), 0.5), f)
    for s in (1, -1):
        t = (line + np.roll(line, -1, 0)) / 2 * 0.50
        top = C + X * t[:, :1] + Z * t[:, 1:] + Y * s * 0.034
        q = np.concatenate([ring(0.0, s * 0.008), top])
        g = [(i, (i + 1) % n, n + i) for i in range(n)] + [((i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        faceted(k, "gem", q, g + [tuple(range(n, 2 * n))], Y * s, 2.0)


def bead(k, C, r, tall=1.0, n=5):
    a = 2 * math.pi * np.arange(n) / n
    v = np.concatenate([C + np.stack([np.sin(a) * r, np.cos(a) * r, a * 0], -1),
                        [C + V(0, 0, r * tall), C - V(0, 0, r * tall)]])
    f = [(i, (i + 1) % n, n) for i in range(n)] + [((i + 1) % n, i, n + 1) for i in range(n)]
    k.closed("gold", v, np.full((len(v), 2), 0.5), f)


def build():
    k = Kit(12)
    P, N = lobe()
    right = Kit(12)
    stud(right, P, N)
    Y = V(math.sin(TURN), math.cos(TURN), 0)
    X, Z = np.cross(Y, V(0, 0, 1)), V(0, 0, 1)
    H = P + N * 0.016  # the chain's line: the front of the button
    link(right, V(H[0], H[1], P[2] - 0.040), X, 0.027, 0.014, 0.0052)
    link(right, V(H[0], H[1], P[2] - 0.079), Y, 0.024, 0.013, 0.0052)
    C = V(H[0], H[1], P[2] - 0.103 - 0.012 - STONE_HI)
    pendant(right, C, X, Y, Z)
    bead(right, C + Z * (STONE_HI + 0.015), 0.013, 0.9)
    bead(right, C - Z * (STONE_LO + 0.020), 0.0125, 1.35)
    for role, (v, n, uv, f) in right.meshes().items():
        k.add(role, v, n, uv, f)
        k.add(role, v * [-1, 1, 1], n * [-1, 1, 1], uv, [q[::-1] for q in f])
    return k
