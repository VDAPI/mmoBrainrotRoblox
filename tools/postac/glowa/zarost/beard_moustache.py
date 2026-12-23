"""beard_moustache: a thick drooping moustache. Two mirrored groups of locks part under the nose, run over the upper lip,
turn round the corners of the mouth and hang beside the chin; the lower lip and the chin stay bare.

Also the shared pieces of the moustaches and mutton chops: `lip` / `cheek` (paths on the face), `free` (a spline through
any points), `hair` (a mirrored lock) and `shell` (a thin skin of hair sunk at its edges)."""
import numpy as np

import wlosy as w
from fryzury.hair_short import strand

H = w.HEAD


def spline(p, n, sub=10):
    p = np.asarray(p, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, sub, endpoint=i == len(q) - 3)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return even(np.concatenate(out), n)


def even(q, n):
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[:, :3], axis=0), axis=-1))])
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, q[:, i]) for i in range(q.shape[1])], -1)


def at_lip(q):
    """(x, z, lift) -> points over the front of the face."""
    S = H.front(q[:, 0], q[:, 1])
    return S + H.normal(S, 0.05) * q[:, 2:3]


def at_cheek(q):
    """(azimuth, elevation, lift) -> points over the cheeks and the jaw: 0 = the front, 90 = +X."""
    a, e = np.radians(q[:, 0]), np.radians(q[:, 1])
    D = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], -1)
    S = H.shoot(np.zeros_like(D), D)
    return S + H.normal(S, 0.05) * q[:, 2:3]


def lip(pts, n=8):
    return even(at_lip(spline(pts, 40)), n)


def cheek(pts, n=8):
    return even(at_cheek(spline(pts, 40)), n)


def free(pts, n=8):
    return spline(pts, n)


def hair(k, P, width, thick=0.035, role="hair", side=0, **kw):
    """A lock on the right (+X) and its mirror on the left; `side` +-1 = only one of them."""
    kw.setdefault("arch", 1.2)
    for s in (1, -1):
        if side in (0, s):
            strand(k, P * (s, 1, 1), width, thick, role, **kw)


def shell(k, top, low, thick=0.022, sink=0.030, nu=9, nv=6, role="hairdark", at=at_cheek):
    """Both sides: a skin of hair between two edges (polylines of `at`'s coordinates), `thick` over the skin in the
    middle and `sink` under it along the whole border."""
    A, B = spline(top, nu), spline(low, nu)
    v = np.linspace(0, 1, nv)
    u = np.linspace(0, 1, nu)
    G = A[:, None] * (1 - v)[None, :, None] + B[:, None] * v[None, :, None]
    rim = np.minimum(np.minimum(u, 1 - u)[:, None] * (nu - 1), np.minimum(v, 1 - v)[None] * (nv - 1))
    lift = np.where(rim < 0.5, -sink, np.where(rim < 1.5, thick * 0.75, thick))
    P = at(np.concatenate([G, lift[..., None]], -1).reshape(-1, 3))
    faces = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
    uv = np.stack([np.repeat(u * 1.2, nv), np.tile(0.72 - 0.6 * v, nu)], -1)
    for s in (1, -1):
        Q = P * (s, 1, 1)
        f = faces
        a, b, c = (Q[i] for i in faces[len(faces) // 2][:3])
        if np.cross(b - a, c - a) @ H.normal(a[None], 0.05)[0] < 0:
            f = [x[::-1] for x in faces]
        k.add(role, Q, w.vertex_normals(Q, f), uv, f)


def build(seed=11):
    k = w.Kit(seed)
    # the dark body under the locks
    hair(k, lip([(-0.012, -0.215, -0.012), (0.07, -0.226, 0.012), (0.140, -0.262, 0.012), (0.176, -0.330, 0.010),
                 (0.182, -0.405, -0.012)], 9), 0.105, 0.030, "hairdark", root=0.7, belly=0.5, tip=0.3, prof=3)
    # the hanging ends, the outer behind
    hair(k, lip([(0.085, -0.200, -0.014), (0.160, -0.234, 0.022), (0.218, -0.300, 0.030), (0.240, -0.375, 0.030),
                 (0.236, -0.432, 0.026)], 8), 0.088, 0.034, "hair", belly=0.45)
    hair(k, lip([(0.030, -0.202, -0.012), (0.110, -0.226, 0.036), (0.178, -0.290, 0.044), (0.199, -0.390, 0.038),
                 (0.182, -0.505, 0.018)], 10), 0.118, 0.046, "hair", belly=0.45, ridge=0.4)
    # over the lip, from the parting outwards
    hair(k, lip([(0.004, -0.194, -0.012), (0.045, -0.220, 0.036), (0.105, -0.254, 0.044), (0.148, -0.318, 0.038),
                 (0.146, -0.415, 0.014)], 9), 0.090, 0.042, "hair", belly=0.40)
    hair(k, lip([(0.006, -0.212, -0.008), (0.030, -0.240, 0.026), (0.070, -0.262, 0.030), (0.112, -0.292, 0.016)], 5),
         0.058, 0.030, "hairdark", belly=0.4)
    # one lit strand down the middle of each half
    hair(k, lip([(0.040, -0.202, 0.020), (0.105, -0.226, 0.074), (0.172, -0.292, 0.084), (0.196, -0.380, 0.070),
                 (0.196, -0.455, 0.036)], 8), 0.042, 0.018, "hairlight", belly=0.45, prof=3)
    return k
