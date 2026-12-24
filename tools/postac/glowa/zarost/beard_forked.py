"""beard_forked ("Rozwidlona broda"): a full beard that parts under the chin into two strong points curling outwards.

Also the shared kit of the three big beards (beard_braided, beard_twinbraids import it): `skin` (a point of the face by
azimuth and height), `shell` (the thin dark layer over the jaw), `tuft` (a lock lying on the face, then hanging free),
`moustache`. Azimuth 0 = the front, 90 = +X; mirrored by `side`. Made on the middle face; roots and edges sit 0.03 under
its skin, so they stay hidden on every face (dopasowanie.py)."""
import math

import numpy as np

import wlosy as w
from fryzury.hair_long import spline
from wlosy import V, smooth, unit
from zarost._skorupa import mouth

ELS = np.linspace(26, -72, 99)
_col = {}

# the beard's upper edge: azimuth, z (under the lip, up beside the mouth, the cheek, the sideburn in front of the ear)
TOP = np.array([(0, -0.352), (9, -0.350), (15, -0.300), (20, -0.245), (30, -0.235), (42, -0.215), (54, -0.150),
                (63, -0.040), (68, 0.070), (79, 0.070), (84, -0.110), (92, -0.170)], float)
# its lower edge under the jaw: azimuth, elevation
LOW = np.array([(0, -66), (25, -64), (50, -57), (75, -50), (92, -40)], float)


def column(az):
    a = round(float(az), 1)
    if a not in _col:
        _col[a] = w.on_head(a, ELS)
    return _col[a]


def skin(az, z, lift=0.0):
    """The face's skin at an azimuth and a height (the first from above), `lift` studs out."""
    P = column(az)
    j = int(np.argmax(P[:, 2] <= z))
    a, b = P[j - 1], P[j]
    p = a + (b - a) * (a[2] - z) / max(a[2] - b[2], 1e-6)
    return p + w.HEAD.normal(p[None], 0.035)[0] * lift


def shell(k, thick, role="hairdark", n=25, rows=6):
    """A thin layer from the cheek line to under the jaw, sinking under the skin all round; `thick(az)` = its height."""
    u = np.linspace(-1, 1, n)
    az = np.sign(u) * 92 * np.abs(u) ** 0.92
    r = np.array([0, 0.10, 0.30, 0.55, 0.80, 1.0])[:rows]
    G = np.zeros((n, rows, 3))
    for i, a in enumerate(np.abs(az)):
        P = column(a)
        top = np.interp(-np.interp(a, TOP[:, 0], TOP[:, 1]), -P[:, 2], ELS) if a > 1 else -34.5
        low = np.interp(a, LOW[:, 0], LOW[:, 1])
        for j, q in enumerate(r):
            p = w.on_head(np.sign(az[i]) * a, top + (low - top) * q)
            h = thick(a) * smooth(min(q / 0.30, (1 - q) / 0.35, 1))
            side = 1 - smooth((a - 80) / 12)
            G[i, j] = p + w.HEAD.normal(p[None], 0.04)[0] * (-0.032 + (h + 0.032) * side * (q > 0) * (q < 1))
    v = G.reshape(-1, 3)
    f = [(i * rows + j, i * rows + j + 1, (i + 1) * rows + j + 1, (i + 1) * rows + j)
         for i in range(n - 1) for j in range(rows - 1)]
    q = f[len(f) // 2]
    if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] < 0:
        f = [q[::-1] for q in f]
    uv = np.stack([np.repeat(u[:, None] * 2.5, rows, 1), np.repeat((0.70 - 0.45 * r)[None], n, 0)], -1).reshape(-1, 2)
    k.add(role, v, w.vertex_normals(v, f), uv, f)


def way(face, free=(), n=9, side=1):
    """A path: (az, z, lift) points on the face, then free points (x, y, z); mirrored for side -1."""
    P = [skin(*q) for q in face] + [V(*q) for q in free]
    P = spline(np.array(P) * [side, 1, 1], 6 * n)
    for _ in range(3 * n):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return spline(P[::3], n)


def tuft(k, P, width, thick, role="hair", root=0.35, belly=0.45, tip=0.08, sharp=1.6, ridge=0.0, prof=5, under=False,
         arch=0.8, v=(0.80, 0.03)):
    """A lock along P: a rounded back, its edges dropping with the jaw's curve; `under` closes it with a flat dark
    underside (free ends)."""
    n = len(P)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(P, axis=0))
    near = ((1 - smooth((w.HEAD.sdf(P) - 0.05) / 0.14)) * smooth((P[:, 2] + 0.50) / 0.15))[:, None]
    U = unit(w.HEAD.normal(P, 0.06) * V(1, 1, 0.5) * near + unit(P * V(1, 1, 0)) * (1 - near))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    f = np.where(t < belly, root + (1 - root) * np.sin(np.clip(t / belly, 0, 1) * np.pi / 2),
                 tip + (1 - tip) * (1 - np.clip((t - belly) / (1 - belly), 0, 1) ** sharp))
    hw = f * width / 2
    c = np.linspace(-1, 1, prof)
    top = np.sqrt(np.clip(1 - np.abs(c) ** 2.2, 0, 1))
    drop = arch * (c[None] * hw[:, None]) ** 2 / 0.72
    Q = P[:, None] + S[:, None] * ((c + ridge * 0.35 * top)[None] * hw[:, None])[..., None] \
        + U[:, None] * ((1.28 * top - 0.28)[None] * (thick * np.sqrt(f))[:, None] - drop)[..., None]
    # the edges on the face go down to the skin: no sky shows under a lock on the far cheek
    for j in (0, -1):
        E = Q[:, j]
        d = w.HEAD.sdf(E)
        E -= w.HEAD.normal(E, 0.03) * ((d + 0.012) * ((d > -0.012) & (d < 0.085) & (E[:, 2] > -0.46)))[:, None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    vv = v[0] + (v[1] - v[0]) * L / L[-1]
    uv = np.stack([np.broadcast_to(k.rand(0, 1) + (c + 1) / 2 * width / 0.40, (n, prof)),
                   np.repeat(vv[:, None], prof, 1)], -1).reshape(-1, 2)
    end = P[-1] + T[-1] * hw[-1] * 1.6
    vs, uv = np.vstack([Q.reshape(-1, 3), end]), np.vstack([uv, [uv[-1 - prof // 2 - 1][0], v[1]]])
    m = prof
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    F += [((n - 1) * m + j, (n - 1) * m + j + 1, n * m) for j in range(m - 1)]
    q = F[(n // 2) * (m - 1) + m // 2]
    flip = np.cross(vs[q[1]] - vs[q[0]], vs[q[2]] - vs[q[0]]) @ U[n // 2] < 0
    if flip:
        F = [q[::-1] for q in F]
    k.add(role, vs, w.vertex_normals(vs, F), uv, F)
    if under:
        # a keel: the underside is as round as half the back, so the point reads as a body from the side and below
        mid = P - U * (thick * 0.7 * np.sqrt(f) + drop[:, 0])[:, None]
        ub = np.vstack([Q[:, 0], mid, Q[:, -1], end[None]])
        fb = [(a * n + i, a * n + i + 1, (a + 1) * n + i + 1, (a + 1) * n + i) for a in (0, 1) for i in range(n - 1)]
        fb += [(n - 1, 3 * n, 2 * n - 1), (2 * n - 1, 3 * n, 3 * n - 1)]
        if flip:
            fb = [q[::-1] for q in fb]
        k.add("hairdark", ub, w.vertex_normals(ub, fb),
              np.vstack([uv[0:n * m:m], uv[m // 2:n * m:m], uv[m - 1:n * m:m], uv[-1:]]), fb)


def moustache(k, face, free=(), width=0.10, thick=0.045, role="hair", n=9, **kw):
    """Two halves meeting under the nose."""
    a = dict(root=0.55, belly=0.35, tip=0.06, sharp=1.4, v=(0.62, 0.03))
    a.update(kw)
    for s in (1, -1):
        tuft(k, way(face, free, n, s), width, thick, role, ridge=0.3 * s, **a)


def cheeks(k, lay, s, ends, lit=0, full=True, back=((0.300, 0.310, -0.54), (0.270, 0.415, -0.68))):
    """The cheek line's locks, from the sideburn to the mouth's corner, falling inwards to `ends` (three lists of free
    points); every root lies under the skin on the beard's edge. `full` = more triangles; `back` = the free points of
    the closed dark lock behind them (into a braid's band, so nothing is see-through from behind)."""
    sb, ck, fr = ends
    m = 5 if full else 4
    lay([(74, 0.112, -0.036), (74.5, 0.030, 0.012), (74, -0.09, 0.022), (69, -0.23, 0.034), (57, -0.36, 0.050)],
        sb, 0.21, 0.048, n=10 if full else 9, root=0.5, belly=0.55, ridge=0.4 * s)
    lay([(62, -0.050, -0.040), (59, -0.13, 0.010), (52, -0.25, 0.040), (42, -0.37, 0.062)],
        ck, 0.21, 0.052, n=10 if full else 9, belly=0.5, ridge=-0.2 * s, role="hairlight" if s == lit else "hair")
    lay([(43, -0.185, -0.045), (38, -0.25, 0.010), (31, -0.35, 0.050)],
        fr, 0.19, 0.048, n=8 if full else 7, belly=0.5, ridge=0.2 * s, prof=m)
    # behind them, off the jaw's corner
    lay([(86, -0.165, -0.036), (80, -0.27, 0.022), (68, -0.39, 0.045)], back,
        0.19, 0.045, "hairdark", n=7 if full else 6, under=True, prof=m, tip=0.35)


def bulk(a):
    """The shell's height by azimuth: full at the chin, thin on the cheeks."""
    return 0.070 - 0.052 * smooth((a - 25) / 50)


def layer(k, s):
    def lay(face, free, *a, n=9, **kw):
        tuft(k, way(face, free, n, s), *a, **kw)
    return lay


def build(seed=3):
    k = w.Kit(seed)
    mouth(k)
    shell(k, bulk, n=21)
    for s in (1, -1):
        lay = layer(k, s)
        # the points: one heavy body each, from beside the chin down and out
        lay([(7, -0.385, -0.02), (12, -0.46, 0.060)],
            [(0.145, 0.575, -0.58), (0.205, 0.580, -0.72), (0.305, 0.585, -0.87), (0.430, 0.585, -0.97),
             (0.530, 0.575, -0.96)],
            0.28, 0.085, "hair", n=12, under=True, root=0.45, belly=0.36, tip=0.05, ridge=0.3 * s)
        cheeks(k, lay, s, ([(0.315, 0.390, -0.52), (0.285, 0.470, -0.64), (0.335, 0.510, -0.76), (0.440, 0.525, -0.84)],
                           [(0.265, 0.525, -0.55), (0.245, 0.590, -0.67), (0.315, 0.620, -0.81), (0.435, 0.615, -0.90)],
                           [(0.195, 0.590, -0.52), (0.190, 0.637, -0.63), (0.240, 0.665, -0.76), (0.330, 0.660, -0.86)]),
               lit=1)
        # the fork's inner edge, short
        lay([(2, -0.375, -0.02), (4, -0.45, 0.075)], [(0.055, 0.625, -0.56), (0.105, 0.640, -0.66), (0.195, 0.635, -0.76)],
            0.12, 0.036, n=8, ridge=-0.4 * s, prof=4)
    moustache(k, [(0.3, -0.214, 0.004), (6, -0.209, 0.024), (13, -0.232, 0.032), (19, -0.29, 0.045), (22, -0.38, 0.075)],
              [(0.210, 0.590, -0.48), (0.215, 0.650, -0.60)], width=0.115, thick=0.038, n=11)
    return k
