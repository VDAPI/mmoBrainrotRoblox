"""The jaw's shell the short beards share (not a beard itself: a name with _ is left out of the export).

Points are given as (azimuth, elevation) from O, inside the jaw, on the middle face. One mesh serves eight faces, so
`fitted` lifts every point until it clears the skin of all of them and sinks every edge under all of them."""
import os
import tempfile
import zipfile
import zlib

import bpy  # noqa: F401,I001  (mathutils needs it first)
import numpy as np
from mathutils.bvhtree import BVHTree

import dopasowanie
import rzezba as rz
import twarze
import wlosy as w
from fryzury.hair_short import strand

O = np.array([0.0, 0.0, -0.20])
_grids, _trees = {}, []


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


def grids():
    """{face: (verts, normals, uvs, quads, fit)}: the head meshes of all the faces as the game draws them, and how a beard
    made on the middle face is moved to each (dopasowanie). Kept in the temp folder: eight sculpts take seconds."""
    if _grids:
        return _grids
    src = b"".join(open(m.__file__, "rb").read() for m in (rz, twarze, dopasowanie))
    path = os.path.join(tempfile.gettempdir(), f"glowa_twarze_{zlib.crc32(src)}.npz")
    try:
        z = np.load(path)
        data = {k: z[k] for k in z.files}
    except (OSError, ValueError, zipfile.BadZipFile):
        data = {}
        for f, (shape, _) in twarze.MEN.items():
            v, n, uv, q, _ = rz.head_grid(rz.Sculpt(shape))
            data |= {f + ".v": v, f + ".n": n, f + ".uv": uv, f + ".q": np.array(q),
                     f + ".fit": np.array(dopasowanie.fit(f, True)[0]["chin"])}
        tmp = f"{path}.{os.getpid()}.npz"
        np.savez(tmp, **data)
        os.replace(tmp, path)
    for f in twarze.MEN:
        _grids[f] = tuple(data[f"{f}.{k}"] for k in ("v", "n", "uv", "q", "fit"))
    return _grids


def skin(az, el):
    """The middle face's skin seen from O, and its (wide) normal."""
    a, e = np.radians(np.asarray(az, float)), np.radians(np.asarray(el, float))
    a, e = np.broadcast_arrays(a, e)
    D = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], -1)
    t = np.full(D.shape[:-1], 0.85)  # from outside in, as Sculpt.shoot, but no longer than it takes
    for _ in range(90):
        d = w.HEAD.sdf(O + D * t[..., None])
        t = np.maximum(t - 0.75 * d, 0.0)
        if np.abs(d).max() < 2e-4:
            break
    P = O + D * t[..., None]
    return P, w.HEAD.normal(P, 0.035)


def trees():
    """Each face's head mesh, moved so that it meets what is made on the middle face."""
    if not _trees:
        for v, _, _, q, (wide, fwd, up) in grids().values():
            q = q.tolist()
            _trees.append(BVHTree.FromPolygons(((v - [0, fwd, up]) / [wide, 1, 1]).tolist(),
                                               [t for a, b, c, d in q for t in ((a, b, c), (a, c, d))],
                                               all_triangles=True))
    return _trees


def depths(P, N, reach=0.15):
    """For each face, where the line P + t N meets its skin from inside (the crossing nearest to P)."""
    p, n = P.reshape(-1, 3).tolist(), N.reshape(-1, 3).tolist()
    out = np.zeros((len(twarze.MEN), len(p)))
    for k, tree in enumerate(trees()):
        for i, (a, d) in enumerate(zip(p, n)):
            best, t = reach, -reach
            while True:
                hit, nor, _, dist = tree.ray_cast([a[j] + d[j] * t for j in range(3)], d, reach - t)
                if hit is None:
                    break
                t += dist
                if abs(t) < best and nor[0] * d[0] + nor[1] * d[1] + nor[2] * d[2] > 0:
                    best, out[k, i] = abs(t), t
                t += 1e-5
    return out.reshape(-1, *P.shape[:-1])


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
          v=(0.80, 0.25)):
    """`top`, `low`: the edges (elevation by azimuth); `thick(az, t)`: the height over the skin, t 0 the top edge .. 1 the
    low one, on the fullest face; `slit` (up, lo, az): the mouth's edges out to az; `rim`: degrees
    from an edge (sunk under the skin) to the full height."""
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


def through(p, m=9):
    """A smooth line through points, m steps from one to the next."""
    p = np.array(p, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, m, endpoint=i == len(q) - 3)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out)


def evenly(q, P, n):
    """n of the rows of q, even by the length of the line P."""
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, q[:, i]) for i in range(q.shape[1])], -1)


def ribbon(k, pts, lift, n=29, across=(1, 0.62, 0.15, -0.30, -0.72, -1), role="hair", sink=0.012, v=(0.75, 0.30)):
    """A flat band of hair along the jaw, ear to ear, combed to the chin. `pts`: (azimuth, elevation, half the width in
    studs) from the ear to the chin (azimuth 0), mirrored; `lift`: its height over the fullest face, one for each line
    `across` (1 the upper edge .. -1 the lower); the first and the last line are the edges, under the skin whatever it says."""
    p = np.array(pts, float)
    p = np.vstack([p, p[-2::-1] * [-1, 1, 1]])
    q = through(p)
    q = evenly(q, skin(q[:, 0], q[:, 1])[0], n)
    P, N = skin(q[:, 0], q[:, 1])
    T = w.unit(np.gradient(P, axis=0))
    S = w.unit(np.cross(T, N))
    S = S * np.sign(S[:, 2:].sum())  # up
    c = np.array(across, float)
    R = P[:, None] + S[:, None] * (c[None, :, None] * q[:, None, None, 2]) - O
    az, el = np.degrees(np.arctan2(R[..., 0], R[..., 1])), np.degrees(np.arctan2(R[..., 2], np.hypot(R[..., 0], R[..., 1])))
    P, N = skin(az, el)
    m = len(c)
    edge = np.zeros((n, m), bool)
    edge[:, [0, -1]] = edge[[0, -1]] = True
    Q = fitted(P, N, np.where(edge, -sink, np.broadcast_to(lift, (n, m))))
    Q = cleared(Q, N, ~(edge[:-1, :-1] | edge[1:, :-1] | edge[:-1, 1:] | edge[1:, 1:]))
    L = np.linspace(-1, 1, n)
    uv = np.stack([np.broadcast_to((1 - c) * 0.17, (n, m)), np.repeat((v[1] + (v[0] - v[1]) * np.abs(L))[:, None], m, 1)], -1)
    quads = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    V_ = Q.reshape(-1, 3)
    f = quads[len(quads) // 2]
    if np.cross(V_[f[1]] - V_[f[0]], V_[f[2]] - V_[f[0]]) @ N.reshape(-1, 3)[f[0]] < 0:
        quads = [f[::-1] for f in quads]
    k.add(role, V_, w.vertex_normals(V_, quads), uv.reshape(-1, 2), quads)


def tuft(k, pts, width, thick, role="hair", n=5, prof=5, arch=1.3, **kw):
    """A short lock over the jaw through (azimuth, elevation, lift) points; the lift counts from the skin of the fullest
    face there, a negative one is under the skin of the leanest."""
    q = through(pts)
    q = evenly(q, skin(q[:, 0], q[:, 1])[0], n)
    P, N = skin(q[:, 0], q[:, 1])
    P = fitted(P, N, q[:, 2])
    strand(k, P, width, thick, role, prof=prof, arch=arch, **kw)
    # shaded a good part as the jaw under it: a lock's steep rim does not turn into a black slit beside the next one
    part = k.parts[role]
    part[1][-1] = w.unit(part[1][-1] + 0.9 * w.HEAD.normal(part[0][-1], 0.05))


def mouth(k, role="hairdark", inner=(0.130, 0.050, 0.057), outer=(0.255, 0.082, 0.150), lift=(0.010, 0.016, 0.014), n=36):
    """The hair round the lips of a full beard: one smooth oval edge that the moustache and the locks lie on, so no bare skin
    shows in wedges between their ends (Studio, 2026-12-24). `inner`, `outer`: the oval's half width, its height over and
    under the lips' line; `lift`: over the fullest face from the inner edge out, both edges sunk under the skin."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    f = np.array([0.0, 0.10, 0.45, 0.80, 1.0])
    rad = [i + (o - i) * f[None] for i, o in zip(inner, outer)]
    # the corners a little narrower than an ellipse's, as lips are
    x = rad[0] * c[:, None]
    z = rz.MOUTH_Z + np.where(s[:, None] > 0, rad[1], rad[2]) * (np.sign(s) * np.abs(s) ** 1.15)[:, None]
    P = w.HEAD.front(x, z)
    N = w.HEAD.normal(P, 0.035)
    h = np.array([-0.010, lift[0], lift[1], lift[2], -0.010])
    Q = fitted(P, N, np.broadcast_to(h, x.shape))
    m = len(f)
    quads = [(i * m + j, i * m + j + 1, (i + 1) % n * m + j + 1, (i + 1) % n * m + j) for i in range(n) for j in range(m - 1)]
    V_ = Q.reshape(-1, 3)
    q = quads[1]
    if np.cross(V_[q[1]] - V_[q[0]], V_[q[2]] - V_[q[0]]) @ N.reshape(-1, 3)[q[0]] < 0:
        quads = [q[::-1] for q in quads]
    # combed down on both sides of the lips
    uv = np.stack([V_[:, 0] / 0.42, 0.55 + V_[:, 2] * 0.6], -1)
    k.add(role, V_, w.vertex_normals(V_, quads), uv, quads)


# the usual lines: the cheek, up to the hair before the ear; under the jaw; round the lips
CHEEK = curve({0: 7.0, 7: 6.0, 14: 1.0, 24: -4.0, 40: -6.0, 52: -2.0, 60: 6.0, 67: 20.0, 73: 30.0, 82: 32.0})
UNDER = curve({0: -51.0, 20: -50.0, 40: -44.5, 60: -36.0, 74: -26.0, 82: -18.0})
LIP_UP = curve({0: -4.4, 5: -4.2, 10: -6.4, 14: -9.4, 82: -9.6})
LIP_LO = curve({0: -17.0, 6: -16.4, 11: -13.6, 14: -10.2, 82: -10.4})
