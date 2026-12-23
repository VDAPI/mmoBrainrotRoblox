"""hair_ponytail: combed hard back into a leather tie high at the back, a thick tail over the shoulder blades, a loose
wisp at each temple.

The scalp is built round the tie, not round the crown: polar coordinates (phi, q) with the pole at the tie, so the shell's
strands and every lock on it run from the hairline into the knot by themselves."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

EL = 43.0  # the tie's height on the back of the head (degrees)
POLE = V(0, -math.cos(math.radians(EL)), math.sin(math.radians(EL)))
E1 = V(1, 0, 0)  # phi 0 = the character's right
E2 = np.cross(POLE, E1) * -1  # phi 90 = over the crown to the forehead, -90 = down to the nape
AXIS = unit(V(0, -1.0, -0.12))  # where the hair gathers off the head: into the tie
LINE = w.Hairline({0: 0.372, 13: 0.392, 30: 0.402, 43: 0.345, 56: 0.225, 70: 0.110, 82: 0.115, 96: 0.150, 112: 0.090, 126: -0.110,
                   150: -0.300, 180: -0.345})


def scalp(phi, q):
    phi, q = np.broadcast_arrays(np.asarray(phi, float), np.asarray(q, float))
    D = np.cos(q)[..., None] * POLE + np.sin(q)[..., None] * (np.cos(phi)[..., None] * E1 + np.sin(phi)[..., None] * E2)
    return w.HEAD.shoot(np.zeros_like(D), D)


def _edge():
    """The hairline as q(phi): the first crossing going out from the tie, a little smoothed."""
    phi = np.linspace(-math.pi, math.pi, 145)
    q = np.linspace(0.3, 2.2, 191)
    P = scalp(phi[:, None], q[None])
    out = P[..., 2] < LINE(np.arctan2(P[..., 0], P[..., 1]))
    e = q[np.argmax(out, 1)]
    e = np.convolve(np.concatenate([e[-4:-1], e, e[1:4]]), np.array([1, 2, 3, 4, 3, 2, 1]) / 16, "valid")
    return phi, e


PHI, EDGE = _edge()


def edge(phi):
    return np.interp((np.asarray(phi, float) + math.pi) % (2 * math.pi) - math.pi, PHI, EDGE)


def hair(phi, q, h):
    """A point h over the scalp; near the tie the hair rises into it."""
    P = scalp(phi, q)
    N = w.HEAD.normal(P, 0.05)
    rise = 0.075 * np.exp(-(np.asarray(q, float) / 0.19) ** 2)
    f = np.asarray(q, float) / edge(phi)  # combed up off the forehead before it goes back
    puff = 0.045 * np.exp(-((f - 0.68) / 0.17) ** 2) * np.clip(np.sin(phi), 0, 1) ** 1.5
    return P + N * (np.asarray(h, float) + puff)[..., None] + AXIS * rise[..., None]


def thick(f):
    """The shell's thickness; f = 0 at the tie, 1 at the hairline."""
    return 0.004 + 0.030 * smooth((1 - f) / 0.32)


def shell(k, na=44, ns=9):
    phi = np.linspace(-math.pi, math.pi, na + 1)
    f = np.concatenate([[0.004], np.linspace(0.12, 1, ns - 1)])
    F, A = np.meshgrid(f, phi)
    Q = F * edge(phi)[:, None]
    P = hair(A, Q, thick(F))
    low = hair(phi, edge(phi) * 1.01, np.full(na + 1, -0.02))
    P = np.concatenate([P, low[:, None]], 1)
    m = ns + 1
    faces = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(na) for j in range(m - 1)]
    uv = np.stack([np.repeat(np.linspace(0, 4, na + 1)[:, None], m, 1),
                   np.broadcast_to(np.concatenate([0.24 + 0.60 * f, [0.88]]), (na + 1, m))], -1)
    put(k, "hair", P.reshape(-1, 3), uv.reshape(-1, 2), faces, [(j, na * m + j) for j in range(m)])


def put(k, role, v, uv, faces, weld=()):
    f = faces[len(faces) // 2]
    if np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]) @ (v[f[0]] - V(0, -0.05, 0)) < 0:
        faces = [f[::-1] for f in faces]
    k.add(role, v, w.vertex_normals(v, faces, weld), uv, faces)


def sweep(k, phi, width, height, start=1.0, end=0.004, drift=0.0, role="hair", n=9, base=0.0, keen=0.35, belly=0.4):
    """A lock lying on the shell from the hairline (start x the edge) to the tie: `width` studs at its belly, `height`
    over the shell; its edges sink into the shell. `drift` = how far (rad) it starts aside, so it flows in a curve;
    `keen` = its width at the hairline against the belly's."""
    phi = math.radians(phi)
    t = np.linspace(0, 1, n)
    ph = phi + drift * (1 - t) ** 1.6
    f = start + (end - start) * t
    q = f * edge(ph)
    rad = np.maximum(np.sin(np.minimum(q, 1.75)), 0.03) * 0.56
    wide = np.where(t < belly, keen + (1 - keen) * smooth(t / belly), 1.0) * width
    ang = np.minimum(wide / rad / 2, width * 1.55)
    c = np.array([-1, -0.62, 0, 0.62, 1])
    top = np.array([-0.35, 0.72, 1.0, 0.72, -0.35])
    grow = smooth(t / 0.24) * (1 - 0.25 * smooth((t - 0.7) / 0.3))
    A = ph[:, None] + ang[:, None] * c[None]
    Q = np.repeat(q[:, None], 5, 1)
    under = np.where(f <= 1, thick(np.minimum(f, 1)), 0.004)
    H = under[:, None] + base * grow[:, None] + height * grow[:, None] * top[None] - 0.012 * (1 - grow[:, None])
    P = hair(A, Q, H).reshape(-1, 3)
    u0 = k.rand(0, 1)
    uv = np.stack([u0 + np.broadcast_to((c + 1) / 2, (n, 5)) * width / 0.40,
                   np.repeat((0.76 - 0.60 * t)[:, None], 5, 1)], -1).reshape(-1, 2)
    faces = [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j) for i in range(n - 1) for j in range(4)]
    put(k, role, P, uv, faces)


# the tail's middle line, from inside the tie to the ends
TAIL = np.array([(0, -0.490, 0.440), (0, -0.540, 0.470), (0.002, -0.580, 0.450), (0.006, -0.592, 0.380),
                 (0.012, -0.604, 0.280), (0.022, -0.622, 0.110), (0.040, -0.765, -0.110), (0.052, -0.815, -0.360),
                 (0.044, -0.785, -0.620), (0.018, -0.715, -0.870), (-0.016, -0.680, -1.100), (-0.045, -0.715, -1.300)])


def curve(pts, t):
    """Catmull-Rom by length."""
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    s = np.linspace(0, len(pts) - 1, 241)
    i = np.minimum(s.astype(int), len(pts) - 2)
    u = (s - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    q = 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    return np.stack([np.interp(np.asarray(t) * L[-1], L, q[:, j]) for j in range(3)], -1)


def tail_lock(k, x, y, width, th, stop=1.0, fork=0.0, role="hair", n=12, begin=0.0, tip=0.10, belly=0.42, swing=0.0):
    """One lock of the tail: `x`, `y` its place across (side, outward), `fork` how far its end leaves sideways."""
    t = np.linspace(begin, stop, n)
    C = curve(TAIL, t)
    T = unit(curve(TAIL, np.minimum(t + 0.01, 1)) - curve(TAIL, np.maximum(t - 0.01, 0)))
    O = unit(np.cross(np.broadcast_to(V(1, 0, 0), T.shape), T))
    O = O * np.sign(np.sum(O * (V(0, -1, 0.5)), -1, keepdims=True))
    s = np.cross(T, O)
    s = s * np.sign(s[:, :1])
    open_ = 0.38 + 0.80 * smooth((t - 0.110) / 0.24) - 0.65 * smooth((t - 0.55) / 0.45)
    flat = np.interp(t, [0, 0.08, 0.16, 0.27, 0.44, 0.75, 1], [1, 1, 0.45, 0.45, 1.9, 2.0, 1.0])
    if y < 0:
        flat = np.maximum(flat, 1.0)  # the inner locks fill the neck under the tie
    side = x * open_ + fork * smooth((t - 0.62) / 0.38) ** 1.3 + swing * np.sin((t - 0.22) * 6.6) * smooth((t - 0.15) / 0.3)
    P = C + s * side[:, None] + O * (y * flat)[:, None]
    k.lock(P, width, th, tip=tip, root=0.55, belly=belly, role=role, up=unit(O + s * (x * 2.6)), flat=0.55,
           v=(0.80, 0.03))


def build(seed=11):
    k = w.Kit(seed)
    shell(k)
    # big locks (phi, width, height, drift), left and right not alike
    for phi, wd, h, dr, role in (
            (97, 0.33, 0.034, 0.10, "hair"), (66, 0.27, 0.030, -0.06, "hair"), (126, 0.30, 0.032, 0.05, "hair"),
            (38, 0.30, 0.030, -0.10, "hair"), (152, 0.27, 0.030, 0.10, "hair"),
            (8, 0.26, 0.026, -0.10, "hair"), (178, 0.27, 0.026, 0.12, "hair"),
            (-24, 0.27, 0.026, -0.08, "hair"), (-155, 0.28, 0.026, 0.08, "hair"),
            (-54, 0.27, 0.026, 0.06, "hair"), (-124, 0.26, 0.026, -0.05, "hair"), (-90, 0.28, 0.028, 0.07, "hair")):
        sweep(k, phi, wd, h, start=k.rand(1.0, 1.035), drift=dr, role=role)
    # middle ones on them
    for phi, wd, h, dr, st, role in (
            (82, 0.15, 0.050, 0.05, 1.03, "hairlight"), (112, 0.14, 0.048, 0.14, 0.97, "hair"),
            (52, 0.14, 0.046, -0.12, 1.04, "hair"), (139, 0.14, 0.046, 0.12, 1.04, "hairlight"),
            (22, 0.13, 0.042, -0.14, 1.02, "hair"), (166, 0.13, 0.042, 0.05, 1.02, "hair"),
            (-8, 0.12, 0.040, -0.02, 1.02, "hairlight"), (-171, 0.12, 0.040, 0.02, 1.02, "hair"),
            (-40, 0.13, 0.040, 0.05, 1.03, "hair"), (-139, 0.13, 0.040, -0.02, 1.02, "hair"),
            (-74, 0.13, 0.042, -0.05, 1.04, "hair"), (-106, 0.12, 0.042, 0.06, 1.05, "hair")):
        sweep(k, phi, wd, h, start=st, drift=dr, role=role, n=8, keen=0.25)
    # the tail: dark inside, big outer locks, a few lit ones, the ends forked
    tail_lock(k, 0.0, -0.045, 0.27, 0.085, stop=0.88, role="hairdark", fork=0.02)
    for x, y, wd, th, stop, fork, role, sw in (
            (-0.125, -0.010, 0.20, 0.074, 0.86, -0.120, "hair", 0.020), (0.125, -0.014, 0.20, 0.074, 0.93, 0.110, "hair", 0.030),
            (-0.055, 0.020, 0.19, 0.056, 1.00, -0.045, "hair", 0.045), (0.062, 0.022, 0.18, 0.054, 0.95, 0.040, "hair", -0.030),
            (0.004, 0.056, 0.11, 0.040, 0.84, -0.015, "hairlight", 0.075), (-0.105, 0.046, 0.09, 0.036, 0.77, -0.090, "hair", 0.055),
            (0.110, 0.044, 0.09, 0.036, 0.80, 0.100, "hairlight", -0.015)):
        tail_lock(k, x, y, wd, th, stop, fork, role, swing=sw)
    tail_lock(k, 0.17, -0.03, 0.055, 0.022, 0.72, 0.12, "hair", n=9, begin=0.2)
    tail_lock(k, -0.17, -0.03, 0.055, 0.022, 0.78, -0.11, "hair", n=9, begin=0.2)
    # the tie: a wound leather strap
    at, ax = curve(TAIL, 0.090) + V(0, 0.014, 0), unit(curve(TAIL, 0.120) - curve(TAIL, 0.070))
    k.ring(at - ax * 0.031, unit(ax + V(0.12, 0, 0)), 0.116, 0.056, "leather", 14)
    k.ring(at, ax, 0.119, 0.013, "gold", 14)
    k.ring(at + ax * 0.031, unit(ax + V(-0.10, 0, 0)), 0.114, 0.052, "leather", 14)
    # a loose wisp at each temple
    for s, L, wd in ((1, 0.62, 0.060), (-1, 0.54, 0.052)):
        root = w.on_head(s * 61, 25)
        path = k.comb(root, lambda p, t, s=s: V(s * (0.10 + 0.7 * t - 1.3 * t * t), 0.75 - 2.2 * t + 1.6 * t * t, -1), L, n=9,
                      lift=lambda t: -0.006 + 0.055 * math.sin(math.pi * min(t * 0.9, 1)), gravity=0.3)
        k.lock(path, wd, 0.020, tip=0.10, root=0.5, belly=0.35)
    # short hairs that slipped out at the nape
    for az, L in ((158, 0.17), (171, 0.13), (196, 0.18), (208, 0.13)):
        s = 1 if az < 180 else -1
        root = w.on_head(az, -27)
        k.lock(k.comb(root, V(-0.35 * s, -0.1, -1), L, n=5, lift=(0.004, 0.022), hold=0.5), 0.045, 0.014, tip=0.12, root=0.6)
    return k
