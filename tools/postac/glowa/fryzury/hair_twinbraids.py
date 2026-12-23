"""hair_twinbraids ("Dwa warkocze"): parted in the middle from the forehead to the nape, each half drawn down behind its
ear into a heavy braid that lies on the back beside the spine, bound with a leather strap; a light split fringe and a
wisp at each temple.

Each half is its own shell, so the parting is bare scalp. The shell is laid out in arcs from the parting outwards:
e = the place along the parting (deg from the face's axis, 90 = the crown, 180 = the back), f = the way down the side.
Every lock on it runs from the parting (or the hairline) to the knot behind the ear."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

LINE = w.Hairline({0: 0.385, 10: 0.362, 28: 0.325, 45: 0.265, 60: 0.170, 72: 0.020, 82: 0.060, 96: 0.150, 112: 0.105,
                   124: -0.130, 145: -0.300, 180: -0.350})
GAP = 0.024  # half the parting, radians
KNOT = (136.0, -21.0)  # azimuth, elevation of the braid's root
# the braid's middle line for the right side: over a standing collar, then on a cape's back
BRAID = np.array([(0.375, -0.375, -0.130), (0.385, -0.465, -0.250), (0.355, -0.550, -0.420), (0.310, -0.615, -0.620),
                  (0.275, -0.680, -0.850), (0.245, -0.722, -1.060), (0.215, -0.742, -1.260), (0.190, -0.735, -1.400)])


def ray(e, f, side):
    e, f = np.broadcast_arrays(np.radians(np.asarray(e, float)), np.asarray(f, float))
    return np.stack([side * np.sin(f), np.cos(f) * np.cos(e), np.cos(f) * np.sin(e)], -1)


def aim(az, el):
    a, e = math.radians(az), math.radians(el)
    return V(math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))


def shoot(D):
    return w.HEAD.shoot(np.zeros_like(D), D)


def put(k, role, v, uv, faces, soft=None):
    """`soft` = (normals, 0..1 how much of them) to shade with instead of the mesh's own."""
    f = np.array(faces)
    a = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    if np.sum(a * (v[f[:, 0]] - V(0, -0.05, 0))) < 0:
        faces = [f[::-1] for f in faces]
    n = w.vertex_normals(v, faces)
    if soft is not None:
        n = unit(n * (1 - soft[1][:, None]) + soft[0] * soft[1][:, None])
    k.add(role, v, n, uv, faces)


def shell(k, side, ne=17, nf=6):
    """One half of the scalp, from the bare parting down to the hairline."""
    es = np.linspace(40.0, 218.0, ne)
    fs = np.linspace(GAP, 1.5, 120)
    rows = []
    for e in es:
        P = shoot(ray(e, fs, side))
        low = P[:, 2] < LINE(np.arctan2(P[:, 0], P[:, 1]))
        rows.append(np.linspace(GAP, max(fs[int(np.argmax(low))] if low.any() else 1.5, GAP + 0.03), nf))
    F = np.array(rows)
    P = shoot(ray(es[:, None], F, side))
    N = w.HEAD.normal(P, 0.04)
    q = np.linspace(0, 1, nf)
    h = 0.030 * smooth(q / 0.18) * smooth((1 - q) / 0.25) + 0.004
    h = h[None] * smooth(np.minimum(np.arange(ne), np.arange(ne)[::-1]) / 1.5)[:, None] + 0.002
    G = P + N * h[..., None]
    G = np.concatenate([(P - N * 0.02)[:, :1], G, (P - N * 0.02)[:, -1:]], 1)
    m = nf + 2
    uv = np.stack([np.repeat(np.linspace(0, 1.4, ne)[:, None], m, 1),
                   np.broadcast_to(np.concatenate([[0.80], 0.78 - 0.45 * q, [0.30]]), (ne, m))], -1)
    faces = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(ne - 1) for j in range(m - 1)]
    put(k, "hairdark", G.reshape(-1, 3), uv.reshape(-1, 2), faces)


def sweep(k, side, a, b, width, height, role="hair", bow=0.0, base=0.0, n=8, root=0.55, tip=0.40, belly=0.45, rise=0.0,
          skew=0.0):
    """A lock over the shell from direction `a` to `b`, its edges sunk in: `bow` pushes its middle down (+) or up,
    `base` lifts it over other locks, `rise` swells it just off the parting, `skew` moves its ridge aside."""
    t = np.linspace(0, 1, n)
    a, b = a * V(side, 1, 1), b * V(side, 1, 1)
    th = math.acos(np.clip(a @ b, -1, 1))
    D = (np.sin((1 - t) * th)[:, None] * a + np.sin(t * th)[:, None] * b) / math.sin(th)
    across = unit(np.cross(a, b))
    across = across * (-1 if across[2] > 0 else 1)
    D = unit(D + across * (bow * np.sin(np.pi * t) ** 1.2)[:, None])
    C = shoot(D)
    T = unit(np.gradient(C, axis=0))
    N = w.HEAD.normal(C, 0.05)
    S = np.cross(T, N)
    f = np.where(t < belly, root + (1 - root) * smooth(t / belly), tip + (1 - tip) * (1 - smooth((t - belly) / (1 - belly))))
    c = np.array([-1, -0.60, skew * 0.4, 0.60, 1])
    top = np.array([-0.40, 0.70, 1.0, 0.70, -0.40])
    Q = unit(C[:, None] + S[:, None] * (c[None, :, None] * (f * width / 2)[:, None, None])).reshape(-1, 3)
    Q[:, 0] = side * np.maximum(side * Q[:, 0], math.sin(GAP) * 1.15)  # nothing crosses the parting
    P = shoot(unit(Q))
    M = w.HEAD.normal(P, 0.05)
    grow = smooth(t / 0.16)
    H = -0.010 + (0.036 + base + rise * np.sin(np.pi * np.clip(t / 0.6, 0, 1)) + height * top[None].T).T * grow[:, None]
    H = H.reshape(-1) * (0.10 + 0.90 * smooth((np.abs(P[:, 0]) - 0.012) / 0.17))  # it rounds down into the parting
    P = P + M * H[:, None]
    uv = np.stack([k.rand(0, 1) + np.broadcast_to((c + 1) / 2, (n, 5)) * width / 0.42,
                   np.repeat((0.90 - 0.62 * t)[:, None], 5, 1)], -1).reshape(-1, 2)
    faces = [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j) for i in range(n - 1) for j in range(4)]
    # by the parting the light sees one smooth scalp, not the locks' steep ends
    put(k, role, P, uv, faces, (M, 0.9 * (1 - smooth((np.abs(P[:, 0]) - 0.06) / 0.16))))


def curve(pts, t):
    """Catmull-Rom by length."""
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    s = np.linspace(0, len(pts) - 1, 161)
    i = np.minimum(s.astype(int), len(pts) - 2)
    u = (s - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    q = 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    return np.stack([np.interp(np.asarray(t) * L[-1], L, q[:, j]) for j in range(3)], -1)


def braid(k, side, width=0.285, turns=2.6, n=19, drop=0.0):
    """The heavy braid: three crossing strands, each swelling where it comes to the front, a strap wound round the end
    and a short brush under it."""
    pts = BRAID * V(side, 1, 1)
    pts[4:, 2] -= drop * np.linspace(0.3, 1, 4)
    t = np.linspace(0, 1, n)
    C = curve(pts, t)
    T = unit(np.gradient(C, axis=0))
    out = np.where(t[:, None] < 0.3, V(side * 0.45, -1, 0), V(side * 0.10, -1, 0))
    U = unit(out - T * np.sum(out * T, -1, keepdims=True))
    S = np.cross(T, U)
    slim = (0.72 + 0.28 * smooth(t / 0.22)) * (1 - 0.34 * smooth((t - 0.30) / 0.70))
    amp = (width / 2 * slim * (1 - 0.45 * smooth((t - 0.90) / 0.10)))[:, None]
    for i in range(3):
        a = 2 * math.pi * (side * t * turns + i / 3)
        P = C + S * np.sin(a)[:, None] * amp * 0.60 + U * np.sin(2 * a)[:, None] * amp * 0.36
        k.lock(P, width * 0.62, width * 0.36, tip=0.52, root=0.75, belly=0.25, role="hair", up=U, flat=0.8, v=(0.72, 0.18))
    r = width * 0.30
    end, ax = C[-1], T[-1]
    for j, (dz, tilt) in enumerate(((-0.095, 0.10), (0.005, -0.08))):
        k.ring(end + ax * dz, unit(ax + S[-1] * tilt), r * (1.26 - 0.08 * j), 0.075, "leather", 10)
    k.ring(end - ax * 0.045, ax, r * 1.30, 0.030, "gold", 10)
    for x, L, wd, role in ((0.0, 0.25, 0.150, "hair"), (0.035, 0.20, 0.085, "hair"), (-0.040, 0.17, 0.085, "hairdark")):
        s = np.linspace(-0.03, L, 6)
        k.lock(end + ax * s[:, None] + S[-1] * (x * (0.4 + 1.6 * smooth(s / L)))[:, None] + U[-1] * (abs(x) * 0.6),
               wd, wd * 0.55, tip=0.10, root=0.55, belly=0.42, role=role, up=U[-1], flat=0.8, prof=4, v=(0.35, 0.03))


def part(e, f=GAP * 1.1):
    return ray(e, f, 1)


def build(seed=23):
    k = w.Kit(seed)
    for s in (1, -1):
        shell(k, s)
        j = 1.0 if s > 0 else -1.0  # the halves are not mirror images
        knot = lambda da, de: aim(KNOT[0] + da, KNOT[1] + de)  # noqa: E731
        # large locks from the parting to the knot, the back first
        for e, wd, bow, da, de, role in (
                (206 + 2 * j, 0.24, 0.02, 9, -7, "hair"), (181 + 3 * j, 0.33, 0.06, 7, -2, "hair"),
                (152 - 3 * j, 0.36, 0.06, 4, 3, "hair"), (122 + 2 * j, 0.38, 0.02, 0, 5, "hair"),
                (94 - 1 * j, 0.36, -0.05, -2, 5, "hair"), (75 + 2 * j, 0.33, -0.09, -4, 3, "hair"),
                (108 + 2 * j, 0.34, -0.01, -1, 5, "hair"), (54 + j, 0.27, -0.11, -5, 1, "hair")):
            sweep(k, s, part(e), knot(da, de), wd, 0.040, role, bow, rise=0.018, skew=0.5 * j,
                  root=0.95 if e > 60 else 0.6, tip=0.40 if e > 70 else 0.28)
        # the hairline's own lock: from the forehead's corner over the ear
        sweep(k, s, part(42, 0.20), knot(-5, -1), 0.17, 0.036, "hair", -0.105, base=0.012, root=0.35, tip=0.25, n=8)
        # middle ones over them
        for e, f, wd, bow, da, de, role in (
                (168 + 5 * j, GAP, 0.13, 0.09, 6, 0, "hairlight" if s > 0 else "hair"),
                (136 - 4 * j, GAP, 0.15, 0.00, 2, 4, "hair" if s > 0 else "hairlight"),
                (116 + 3 * j, GAP, 0.12, 0.03, -2, 6, "hair"),
                (78 - 4 * j, GAP, 0.14, -0.10, -4, 5, "hairlight" if s > 0 else "hair")):
            sweep(k, s, part(e, f), knot(da, de), wd, 0.034, role, bow, base=0.026, n=8, root=0.30, tip=0.35, rise=0.018)
        braid(k, s, drop=0.03 * j)
        # the split fringe: a light lock and a thin one, off the parting to the temple
        for L, wd, x, el, n in ((0.50, 0.135, 0.050, 46, 8), (0.36, 0.070, 0.035, 42, 6)):
            L += 0.03 * j
            path = k.comb(w.on_head(s * x * 100, el), lambda p, t, s=s: V(s * (1.0 - 0.25 * t), 0.15 - 0.8 * t, -0.35 - 0.8 * t),
                          L, n=n, lift=lambda t: 0.012 + 0.052 * math.sin(math.pi * min(t * 0.95 + 0.05, 1)))
            k.lock(path, wd, 0.028, tip=0.08, root=0.45, belly=0.4)
        # the wisp before the ear, to the jaw
        path = k.comb(w.on_head(s * 61, 31), lambda p, t, s=s: V(s * (0.25 + 0.4 * t - 1.0 * t * t), 0.5 - 1.7 * t + 1.5 * t * t, -1),
                      0.68 + 0.05 * j, n=9, lift=lambda t: 0.0 + 0.045 * math.sin(math.pi * min(t * 0.9, 1)), gravity=0.3)
        k.lock(path, 0.075, 0.024, tip=0.10, root=0.5, belly=0.35)
    return k
