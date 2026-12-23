"""beard_handlebar (paid): a long waxed moustache. Full combed halves over the lip run out into tapering ends that leave the
cheeks and close in a big upward curl on each side."""
import numpy as np

import wlosy as w
from zarost.beard_moustache import free, hair, lip


def horn(k, P, radius, role="hair", sides=6, ridge=0.75):
    """A waxed end: a round tapering rope along `P` (`radius` per point), its section turned with the path, mirrored."""
    n = len(P)
    T = w.unit(np.gradient(P, axis=0))
    U = w.unit(np.array([0.15, 1.0, 0.1]) - T * (T @ np.array([0.15, 1.0, 0.1]))[:, None])
    S = np.cross(T, U)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    Q = P[:, None] + (S[:, None] * np.cos(a)[None, :, None] + U[:, None] * (ridge * np.sin(a))[None, :, None]) * radius[:, None, None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    vv = 0.62 - 0.50 * L / L[-1]
    u = np.minimum(np.arange(sides), sides - np.arange(sides)) / sides * 0.45
    for s in (1, -1):
        uv = np.stack([np.broadcast_to(u + k.rand(0, 1), (n, sides)), np.repeat(vv[:, None], sides, 1)], -1).reshape(-1, 2)
        V = np.vstack([Q.reshape(-1, 3), P[-1] + T[-1] * radius[-1]]) * (s, 1, 1)
        f = [(i * sides + j, (i + 1) * sides + j, (i + 1) * sides + (j + 1) % sides, i * sides + (j + 1) % sides)
             for i in range(n - 1) for j in range(sides)]
        f += [((n - 1) * sides + j, n * sides, (n - 1) * sides + (j + 1) % sides) for j in range(sides)]
        # wound like a spring, so its centre says nothing about the outside: turn the faces by the section
        x, y, z = (V[i] for i in f[0][:3])
        if np.cross(y - x, z - x) @ (x - P[0] * (s, 1, 1)) < 0:
            f = [q[::-1] for q in f]
        k.add(role, V, w.vertex_normals(V, f), np.vstack([uv, uv[-1]]), f)


def build(seed=12):
    k = w.Kit(seed)
    hair(k, lip([(-0.012, -0.212, -0.012), (0.07, -0.226, 0.014), (0.150, -0.252, 0.016), (0.215, -0.262, -0.005)], 7),
         0.095, 0.030, "hairdark", root=0.7, belly=0.5, tip=0.3)
    # the waxed end and its curl, standing off the cheek
    # a wide sweep out and up, then a spiral wound inwards
    a = np.radians(np.linspace(-100, 330, 13))
    r = np.linspace(0.108, 0.026, 13)
    curl = np.stack([0.302 + r * np.cos(a), np.linspace(0.482, 0.502, 13), -0.160 + r * np.sin(a)], -1)
    P = free(np.vstack([[(0.090, 0.500, -0.240), (0.170, 0.496, -0.266), (0.235, 0.488, -0.274)], curl]), 60)
    # more rings where it turns tighter
    P = P[np.round(60 * (1 - (1 - np.linspace(0, 1, 25)) ** 1.35) * 59 / 60).astype(int)]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    horn(k, P, np.interp(L / L[-1], [0, 0.15, 0.40, 0.75, 1], [0.030, 0.042, 0.030, 0.017, 0.007]))
    # the halves over the lip, drawn out into the ends
    hair(k, lip([(0.030, -0.196, -0.012), (0.090, -0.212, 0.030), (0.165, -0.240, 0.038), (0.245, -0.254, 0.050)], 8),
         0.070, 0.034, "hair", belly=0.45, tip=0.15)
    hair(k, lip([(0.004, -0.198, -0.012), (0.050, -0.224, 0.040), (0.125, -0.254, 0.050), (0.215, -0.268, 0.056)], 9),
         0.092, 0.044, "hair", belly=0.42, tip=0.15, ridge=0.3)
    hair(k, lip([(0.008, -0.205, 0.012), (0.055, -0.226, 0.066), (0.125, -0.250, 0.074), (0.205, -0.260, 0.066)], 7),
         0.036, 0.018, "hairlight", belly=0.45, prof=3)
    hair(k, lip([(0.004, -0.218, -0.008), (0.035, -0.244, 0.028), (0.085, -0.268, 0.034), (0.150, -0.284, 0.024)], 6),
         0.050, 0.028, "hair", belly=0.45)
    return k
