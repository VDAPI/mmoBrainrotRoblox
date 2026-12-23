"""beard_stubble: a few days' growth, a thin smooth skin of hair over the jaw, the chin and the lip (the game draws it at
Transparency 0.45). Also the jaw shell the other short beards share.

    /tmp/bpyenv/bin/python -I beard_stubble.py --out DIR ...     podglad.py's arguments, this beard see-through

The shell is one grid round the jaw, ear to ear: columns by azimuth, rows by elevation, both from O (inside the jaw), so
its edges are curves (azimuth -> elevation) and not a cut through triangles; the mouth is a slit between two rows. One
mesh serves eight faces, so `fitted` lifts every point until it clears the skin of all of them and sinks every edge under
all of them."""
import math
import os
import sys

import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import dopasowanie
import rzezba as rz
import twarze
import wlosy as w
from fryzury.hair_short import strand

O = np.array([0.0, 0.0, -0.20])
_faces = []


def curve(pts):
    """A smooth function of |azimuth| through {degrees: value} (monotone between the points)."""
    a = np.array(sorted(pts), float)
    y = np.array([pts[k] for k in sorted(pts)], float)
    d = np.diff(y) / np.diff(a)
    m = np.concatenate([[0], np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(d[1:] + d[:-1] == 0, 1, d[1:] + d[:-1]),
                                      0), [d[-1]]])

    def f(az):
        x = np.clip(np.abs(np.asarray(az, float)), a[0], a[-1])
        i = np.clip(np.searchsorted(a, x) - 1, 0, len(a) - 2)
        h = a[i + 1] - a[i]
        t = (x - a[i]) / h
        return ((2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i]
                + (3 * t ** 2 - 2 * t ** 3) * y[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1])
    return f


def skin(az, el):
    """The middle face's skin seen from O, and its (wide) normal."""
    a, e = np.radians(np.asarray(az, float)), np.radians(np.asarray(el, float))
    a, e = np.broadcast_arrays(a, e)
    D = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], -1)
    P = w.HEAD.shoot(np.broadcast_to(O, D.shape), D)
    return P, w.HEAD.normal(P, 0.035)


def drawn(face):
    """The jaw of a face as the game draws it (its mesh's cells cut up to 0.03 under the sculpt there), moved so that it
    meets what is made on the middle face: triangles (a, ab, ac) and normals."""
    wide, fwd, up = dopasowanie.fit(face)[0]["chin"]
    v, _, _, q, _ = rz.head_grid(rz.Sculpt(twarze.FACES[face][0]))
    v = (v - [0, fwd, up]) / [wide, 1, 1]
    q = np.array(q)
    t = v[np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])]
    c = t.mean(1)
    t = t[(c[:, 2] < 0.25) & (c[:, 1] > -0.12)]
    ab, ac = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    n = np.cross(ab, ac)
    ok = np.linalg.norm(n, axis=-1) > 1e-9
    return t[ok, 0], ab[ok], ac[ok], n[ok]


def depths(P, N):
    """For each face, where the line P + t N meets its skin (the crossing nearest to P)."""
    if not _faces:
        _faces.extend(drawn(f) for f in twarze.FACES)
    if len(P.reshape(-1, 3)) > 48:  # in small batches, each against the triangles round it
        shape = P.shape[:-1]
        P, N = P.reshape(-1, 3), N.reshape(-1, 3)
        return np.concatenate([depths(P[i:i + 48], N[i:i + 48]) for i in range(0, len(P), 48)], 1).reshape(-1, *shape)
    p, d = P.reshape(-1, 1, 3), N.reshape(-1, 1, 3)
    lo, hi = p.min((0, 1)) - 0.15, p.max((0, 1)) + 0.15
    out = []
    for a, ab, ac, n in _faces:
        far = np.stack([a, a + ab, a + ac])
        near = np.all((far.max(0) > lo) & (far.min(0) < hi), -1)
        a, ab, ac, n = a[near], ab[near], ac[near], n[near]
        h = np.cross(d, ac[None])
        det = np.sum(ab * h, -1)
        det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        s = p - a
        u = np.sum(s * h, -1) / det
        q = np.cross(s, ab[None])
        v = np.sum(d * q, -1) / det
        t = np.sum(ac * q, -1) / det
        miss = (u < -1e-6) | (v < -1e-6) | (u + v > 1 + 1e-6) | (np.sum(n * d, -1) <= 0) | (np.abs(t) > 0.15)
        t = np.where(miss, 9.0, t)
        i = np.argmin(np.abs(t), 1)
        t = t[np.arange(len(t)), i]
        out.append(np.where(t > 1, 0.0, t).reshape(P.shape[:-1]))
    return np.stack(out)


def fitted(P, N, lift):
    """Skin points moved along N: `lift` over the fullest face's skin, or, when negative, that far under the leanest's."""
    d = depths(P, N)
    lift = np.asarray(lift, float)
    return P + N * np.where(lift < 0, d.min(0) + lift, d.max(0) + lift)[..., None]


def cleared(Q, N, cells, clear=0.002):
    """A grid raised where its triangles dip under a face between their corners (the chin's ridge)."""
    n, m = cells.shape
    left = np.arange(n)[:, None] < n // 2
    for _ in range(6):
        need = np.zeros(Q.shape[:2])
        for a, b, some in (((0, 0), (1, 0), cells), ((0, 0), (0, 1), cells), ((0, 1), (1, 1), cells),
                           ((1, 0), (1, 1), cells), ((0, 0), (1, 1), cells & ~left), ((0, 1), (1, 0), cells & left)):
            pick = [(slice(i, n + i), slice(j, m + j)) for i, j in (a, b)]
            U = w.unit(N[pick[0]] + N[pick[1]])[some]
            up = np.zeros(cells.shape)
            for f in (0.25, 0.5, 0.75):
                P = (Q[pick[0]] * (1 - f) + Q[pick[1]] * f)[some]
                up[some] = np.maximum(up[some], depths(P, U).max(0) + clear)
            for q in pick:
                need[q] = np.maximum(need[q], up)
        Q = Q + N * need[..., None] * 0.5
    return Q


def shell(k, top, low, thick, slit=None, cols=None, rows=(4, 5), role="hair", rim=5.0, sink=0.012, strands=1.0,
          v=(0.80, 0.25), along=False, faded=False):
    """`top`, `low`: the edges (elevation by azimuth); `thick(az, t)`: the height over the skin, t 0 the top edge .. 1 the
    low one, on the fullest face; `slit` (up, lo, az): the mouth's edges out to az; `rim`: degrees
    from an edge (sunk under the skin) to the full height; `along`: combed from the ears to the chin, not down; `faded`:
    v[0] inside, v[1] at both edges (the strands' pale tips)."""
    az = np.asarray(cols, float)
    az = np.concatenate([-az[::-1], az[1:]]) if az[0] == 0 else np.concatenate([-az[::-1], az])
    T, L = top(az), low(az)
    nu, nl = rows
    gap = np.minimum(rim, (T - L) / 3)

    def run(a, b, n, ra, rb):  # n rows from a to b, the first / last cell as wide as the rim
        t = [a] + [a - ra + (b + rb - a + ra) * q for q in np.linspace(0, 1, n - 2)] + [b]
        return np.stack(t, -1)

    if slit:
        up, lo, corner = slit
        inside = np.abs(az) < corner
        mid = np.where(inside, 0, 1)[:, None]
        U, D = up(az), lo(az)
        r2 = rim * 0.7 * np.clip((corner - np.abs(az)) / 5, 0.3, 1)
        E = np.concatenate([run(T, U, nu, np.minimum(gap, (T - U) * 0.35), np.minimum(r2, (T - U) * 0.35)),
                            run(D, L, nl, np.minimum(r2, (D - L) * 0.3), gap)], 1)
        even = np.concatenate([T[:, None], (T - gap)[:, None] + (L + 2 * gap - T)[:, None]
                               * np.linspace(0, 1, nu + nl - 2)[None], L[:, None]], 1)
        # beyond the mouth's corners the rows close ranks over a few columns
        s = w.smooth((np.abs(az) - corner) / 26)[:, None]
        E = E * (1 - s) + even * s
    else:
        inside = np.zeros(len(az), bool)
        E = run(T, L, nu + nl, gap, gap)
    m = E.shape[1]
    A = np.repeat(az[:, None], m, 1)
    P, N = skin(A, E)
    t = (T[:, None] - E) / (T - L)[:, None]
    h = np.vectorize(thick)(A, t)
    edge = np.zeros(E.shape, bool)
    edge[:, [0, -1]] = edge[[0, -1]] = True
    if slit:
        at = np.abs(az) <= corner + 1e-6
        edge[at, nu - 1] = edge[at, nu] = True
    Q = fitted(P, N, np.where(edge, -sink, h))
    inner = ~(edge[:-1, :-1] | edge[1:, :-1] | edge[:-1, 1:] | edge[1:, 1:])
    if slit:
        inner[np.abs(az[:-1] + az[1:]) / 2 < corner, nu - 1] = False
    Q = cleared(Q, N, inner)
    ds = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, m // 2], axis=0), axis=-1))])
    uv = np.stack([np.repeat(ds[:, None], m, 1) / 0.42 * strands, v[0] + (v[1] - v[0]) * t], -1)
    if faded:
        uv[:, :, 1] = v[1] + (v[0] - v[1]) * w.smooth(np.minimum(t, 1 - t) / 0.3)
    if along:
        far = np.abs(ds - ds[len(ds) // 2]) / (ds[-1] / 2)
        uv = np.stack([t * 0.5 * strands, np.repeat((v[1] + (v[0] - v[1]) * far)[:, None], m, 1)], -1)
    faces = []
    for i in range(len(az) - 1):
        for j in range(m - 1):
            if slit and j == nu - 1 and abs(az[i] + az[i + 1]) / 2 < corner:
                continue
            q = [i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j]
            if edge[i, j] and edge[i, j + 1] and edge[i + 1, j] and edge[i + 1, j + 1]:
                continue  # wholly under the skin
            faces += [q[:3], [q[0], q[2], q[3]]] if i >= (len(az) - 1) // 2 else [q[1:], [q[0], q[1], q[3]]]
    V_ = Q.reshape(-1, 3)
    f = faces[len(faces) // 2]
    if np.cross(V_[f[1]] - V_[f[0]], V_[f[2]] - V_[f[0]]) @ N.reshape(-1, 3)[f[0]] < 0:
        faces = [q[::-1] for q in faces]
    k.add(role, V_, w.vertex_normals(V_, faces), uv.reshape(-1, 2), faces)


def tuft(k, pts, width, thick, role="hair", n=5, prof=5, arch=1.3, **kw):
    """A short lock over the jaw through (azimuth, elevation, lift) points; the lift counts from the skin of the fullest
    face there, a negative one is under the skin of the leanest."""
    p = np.array(pts, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 9, endpoint=i == len(q) - 3)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.concatenate(out)
    P, N = skin(q[:, 0], q[:, 1])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    s = np.linspace(0, L[-1], n)
    q = np.stack([np.interp(s, L, q[:, i]) for i in range(3)], -1)
    P, N = skin(q[:, 0], q[:, 1])
    P = fitted(P, N, q[:, 2])
    strand(k, P, width, thick, role, prof=prof, arch=arch, **kw)


# the usual lines: the cheek, up to the hair before the ear; under the jaw; round the lips
CHEEK = curve({0: 7.0, 7: 6.0, 14: 1.0, 24: -4.0, 40: -6.0, 52: -2.0, 60: 6.0, 67: 20.0, 73: 30.0, 82: 32.0})
UNDER = curve({0: -51.0, 20: -50.0, 40: -44.5, 60: -36.0, 74: -26.0, 82: -18.0})
LIP_UP = curve({0: -4.4, 5: -4.2, 10: -6.4, 14: -9.4, 82: -9.6})
LIP_LO = curve({0: -17.0, 6: -16.4, 11: -13.6, 14: -10.2, 82: -10.4})
CORNER = 14.0
COLS = (0, 3.5, 7, 10, 12.3, 14, 16, 19, 23, 28, 33, 38, 43, 48, 53, 57.5, 61.5, 65, 68.5, 72, 77, 82)


def build(seed=5):
    k = w.Kit(seed)
    grown = {a: (-1) ** i * k.rand(0.3, 1.1) * (a > 14) for i, a in enumerate(COLS)}  # not shaved to a line
    shell(k, lambda a: CHEEK(a) + np.array([grown[x] for x in np.abs(a)]), UNDER, lambda a, t: 0.004, (LIP_UP, LIP_LO, CORNER), COLS, (5, 7), "hairdark",
          rim=4.5, strands=3.0, v=(0.62, 0.22), faded=True)
    return k


if __name__ == "__main__":
    import bpy  # noqa: F401
    import podglad
    import scena
    plain = scena.material
    scena.material = lambda name, *a, **kw: plain(
        name, *a, **{**kw, **({"alpha": 0.55} if name.startswith("beard_stubble") else {})})
    sys.argv += ["--beard", "beard_stubble"]
    podglad.main()
