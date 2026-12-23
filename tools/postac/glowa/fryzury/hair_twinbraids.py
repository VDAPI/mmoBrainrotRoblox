"""hair_twinbraids ("Dwa warkocze"): parted in the middle, each half drawn down behind its ear into a heavy braid that
lies on the back beside the spine, bound with a leather strap; a light split fringe and a wisp at each temple.

The parting shows a thin uneven line of scalp from the forehead to the crown; behind it the halves close over a dark
crevice that a few locks cross. It is laid out in arcs: e = the place along the parting (deg from the face's axis, 90 =
the crown, 180 = the back), f = the way down the side. The large locks of a half are strips of ONE family of paths from
the parting to the knot behind the ear (`way`): neighbours share a border, so they never cut through one another."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

LINE = w.Hairline({0: 0.385, 10: 0.362, 28: 0.325, 45: 0.265, 60: 0.170, 72: 0.020, 82: 0.060, 96: 0.150, 112: 0.105,
                   124: -0.130, 145: -0.300, 180: -0.350})
CROWN = 98.0  # where the bare parting closes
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


def centre(e):
    """The parting's own wander off the middle, radians: a shaky line in front, a deeper zigzag behind."""
    e = np.asarray(e, float)
    back = smooth((e - CROWN + 8) / 30)
    return ((0.007 * np.sin(e * 0.17 + 0.6) + 0.004 * np.sin(e * 0.41)) * (1 - back)
            + (0.030 * np.sin(e * 0.125 + 0.4) + 0.012 * np.sin(e * 0.31)) * back)


def edge(e, side):
    """Where a half's hair starts, radians from the middle down its side."""
    e = np.asarray(e, float)
    gap = 0.0115 + 0.0045 * np.sin(e * 0.29 + side) + 0.003 * np.sin(e * 0.67 + 2 * side)
    return side * centre(e) + gap * (1 - smooth((e - CROWN + 22) / 22)) + 0.016 * smooth((e - CROWN) / 20)


def put(k, role, v, uv, faces):
    f = np.array(faces)
    a = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    if np.sum(a * (v[f[:, 0]] - V(0, -0.05, 0))) < 0:
        faces = [f[::-1] for f in faces]
    k.add(role, v, w.vertex_normals(v, faces), uv, faces)


def shell(k, side, ne=17, nf=5):
    """The dark ground of one half, from the parting down to the hairline; behind the crown the halves overlap."""
    es = np.linspace(40.0, 218.0, ne)
    rows = []
    for e in es:
        g = float(edge(e, side)) - 0.035 * float(smooth((e - CROWN) / 12))
        fs = np.linspace(g, 1.5, 120)
        P = shoot(ray(e, fs, side))
        low = P[:, 2] < LINE(np.arctan2(P[:, 0], P[:, 1]))
        rows.append(np.linspace(g, max(fs[int(np.argmax(low))] if low.any() else 1.5, g + 0.03), nf))
    F = np.array(rows)
    P = shoot(ray(es[:, None], F, side))
    N = w.HEAD.normal(P, 0.04)
    q = np.linspace(0, 1, nf)
    h = 0.014 * smooth(q / 0.30) * smooth((1 - q) / 0.25) + 0.003 + 0.010 * smooth((es - CROWN) / 12)[:, None]
    h = h * smooth(np.minimum(np.arange(ne), np.arange(ne)[::-1]) / 1.5)[:, None] + 0.002
    G = P + N * h[..., None]
    G = np.concatenate([(P - N * 0.02)[:, :1], G, (P - N * 0.02)[:, -1:]], 1)
    m = nf + 2
    uv = np.stack([np.repeat(np.linspace(0, 1.4, ne)[:, None], m, 1),
                   np.broadcast_to(np.concatenate([[0.80], 0.78 - 0.45 * q, [0.30]]), (ne, m))], -1)
    faces = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(ne - 1) for j in range(m - 1)]
    put(k, "hairdark", G.reshape(-1, 3), uv.reshape(-1, 2), faces)


def field(e, table):
    return np.interp(e, [r[0] for r in table], [r[1] for r in table])


# along the parting: how far a path bows towards the back and the nape, and where it ends round the knot (azimuth, elevation)
BOW = ((42, 0.115), (54, 0.11), (75, 0.09), (94, 0.06), (122, 0.045), (152, 0.055), (181, 0.06), (206, 0.02), (220, 0.0))
KAZ = ((42, -7), (75, -4), (122, 0), (152, 4), (181, 7), (206, 9), (220, 10))
KEL = ((42, 0), (60, 3), (94, 6), (122, 5), (152, 1), (181, -4), (206, -9), (220, -12))


def way(e, t, side):
    """Unit directions of the hair's flow: the path from the parting at `e`, `t` of the way to the knot (t < 0 = over
    the parting onto the other half)."""
    a = ray(e, edge(e, side), 1)
    z, h = np.radians(KNOT[0] + field(e, KAZ)), np.radians(KNOT[1] + field(e, KEL))
    b = np.stack([np.sin(z) * np.cos(h), np.cos(z) * np.cos(h), np.sin(h)], -1)
    th = np.arccos(np.clip(np.sum(a * b, -1), -1, 1))
    D = (np.sin((1 - t) * th)[..., None] * a + np.sin(t * th)[..., None] * b) / np.sin(th)[..., None]
    D = unit(D + unit(np.cross(b, a)) * (field(e, BOW) * np.sin(np.pi * np.clip(t, 0, 1)) ** 1.2)[..., None])
    return D * V(side, 1, 1)


def strip(k, side, e0, e1, height=0.040, base=0.0, role="hair", start=0.0, stop=1.0, n=9, root=1.0, tip=1.0, rise=0.018,
          lean=1, over=0.0):
    """A lock of the family between the paths `e0` and `e1`. Its section is a rounded shingle, the high edge on the
    `lean` side; `root`, `tip` = its ends' widths (1 = up to its neighbours), `over` = height of the end that crosses
    the parting."""
    t = start + (stop - start) * np.linspace(0, 1, n) ** 1.25
    q = np.array([0.0, 0.20, 0.56, 0.92, 1.0])
    top = np.array([0.0, 0.72, 1.0, 0.62, -0.10])
    if lean < 0:
        q, top = 1 - q[::-1], top[::-1]
    if root < 1 or tip < 1:  # a loose lock on top: both edges sunk
        q, top = np.array([0.0, 0.2, 0.5, 0.8, 1.0]), np.array([-0.55, 0.60, 1.0, 0.60, -0.55])
    m = len(q)
    s = (t - start) / (stop - start)
    wide = np.where(s < 0.45, root + (1 - root) * smooth(s / 0.45), tip + (1 - tip) * (1 - smooth((s - 0.45) / 0.55)))
    E = (e0 + e1) / 2 + (q[None] - 0.5) * (e1 - e0) * wide[:, None]
    Q = np.repeat(t[:, None], m, 1)
    D = way(E, Q, side)
    P = shoot(D)
    M = w.HEAD.normal(P, 0.05)
    foot = shoot(way(E, np.zeros_like(Q), side))
    off = np.linalg.norm(P - foot, axis=-1)
    up = smooth(s / 0.35)[:, None] if root < 1 else 1.0  # a loose lock comes up from among the others
    H = 0.026 + rise * np.sin(np.pi * np.clip(Q / 0.6, 0, 1)) + (base + height * top[None]) * up
    H = np.maximum(H, 0.016) * (0.22 + 0.78 * smooth(off / 0.16))  # it rounds down into the parting
    H = H + over * (1 - smooth(s / 0.4))[:, None]
    if root < 1:
        H[0] = 0.004
        H[-1] *= 0.6
    P = P + M * H[..., None]
    uv = np.stack([k.rand(0, 1) + np.broadcast_to(q, (n, m)) * np.radians(abs(e1 - e0)) * 0.55 / 0.42,
                   np.repeat((0.95 - 0.67 * s)[:, None], m, 1)], -1)
    faces = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    put(k, role, P.reshape(-1, 3), uv.reshape(-1, 2), faces)


def sweep(k, side, a, b, width, height, bow, base, root, tip, n=8, belly=0.45):
    """The hairline's lock from direction `a` to `b`, its edges sunk in."""
    t = np.linspace(0, 1, n)
    a, b = a * V(side, 1, 1), b * V(side, 1, 1)
    th = math.acos(np.clip(a @ b, -1, 1))
    D = (np.sin((1 - t) * th)[:, None] * a + np.sin(t * th)[:, None] * b) / math.sin(th)
    across = unit(np.cross(a, b))
    across = across * (-1 if across[2] > 0 else 1)
    D = unit(D + across * (bow * np.sin(np.pi * t) ** 1.2)[:, None])
    C = shoot(D)
    T = unit(np.gradient(C, axis=0))
    S = np.cross(T, w.HEAD.normal(C, 0.05))
    f = np.where(t < belly, root + (1 - root) * smooth(t / belly), tip + (1 - tip) * (1 - smooth((t - belly) / (1 - belly))))
    c = np.array([-1, -0.60, 0, 0.60, 1])
    top = np.array([-0.40, 0.70, 1.0, 0.70, -0.40])
    P = shoot(unit(C[:, None] + S[:, None] * (c[None, :, None] * (f * width / 2)[:, None, None])).reshape(-1, 3))
    M = w.HEAD.normal(P, 0.05)
    H = -0.010 + (0.036 + base + height * top[None]) * smooth(t / 0.16)[:, None]
    P = P + M * H.reshape(-1)[:, None]
    uv = np.stack([k.rand(0, 1) + np.broadcast_to((c + 1) / 2, (n, 5)) * width / 0.42,
                   np.repeat((0.90 - 0.62 * t)[:, None], 5, 1)], -1).reshape(-1, 2)
    faces = [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j) for i in range(n - 1) for j in range(4)]
    put(k, "hair", P, uv, faces)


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


def build(seed=23):
    k = w.Kit(seed)
    for s in (1, -1):
        shell(k, s)
        j = 1.0 if s > 0 else -1.0  # the halves are not mirror images
        knot = lambda da, de: aim(KNOT[0] + da, KNOT[1] + de)  # noqa: E731
        # large locks from the parting to the knot, border to border, of unequal widths
        cuts = (40, 60, 82, 101, 131, 152, 183, 218) if s > 0 else (40, 66, 85, 113, 134, 166, 190, 218)
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            strip(k, s, a, b, 0.040 + 0.010 * math.sin(i * 2.4 + j), rise=0.018 + 0.006 * math.sin(i * 1.7 - j), lean=-1)
        # the hairline's own lock: from the forehead's corner over the ear
        sweep(k, s, ray(42, 0.20, 1), knot(-5, -1), 0.17, 0.036, -0.105, 0.012, 0.35, 0.25)
        # middle ones over them, from off the parting
        for e, wd, start, stop, role in (((74, 13, 0.10, 0.93, "hairlight"), (118, 14, 0.16, 0.96, "hair"),
                                          (164, 14, 0.12, 0.92, "hairlight")) if s > 0 else
                                         ((90, 13, 0.14, 0.94, "hair"), (138, 14, 0.10, 0.95, "hairlight"))):
            strip(k, s, e - wd / 2, e + wd / 2, 0.034, 0.034, role, start, stop, 8, 0.12, 0.35)
        # locks that lie across the crevice behind the crown
        for e, wd, start, stop in ((126, 15, -0.10, 0.80), (160, 14, -0.09, 0.75)) if s > 0 else (
                (143, 14, -0.10, 0.78), (184, 15, -0.09, 0.80)):
            strip(k, s, e - wd / 2, e + wd / 2, 0.026, 0.030, "hair", start, stop, 9, 0.14, 0.35, over=0.020)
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
