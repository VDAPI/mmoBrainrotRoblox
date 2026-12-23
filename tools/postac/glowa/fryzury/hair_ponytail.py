"""hair_ponytail ("Kucyk"): a high ponytail. Everything is drawn up into a leather tie that stands off the back of the
crown on a short neck of hair; the tail leaves it upward, arcs over and falls between the shoulder blades in an S. A few
short hairs over the forehead, a lock before each ear.

The big locks run the short way from the hairline to the tie (`draw`); the tail is a bundle round one middle line.
`shell` and `sweep` (polar coordinates round a pole at the back) are blocks for other hairstyles."""
import math

import numpy as np

import wlosy as w
from fryzury.hair_long import spline
from fryzury.hair_short import guide, strand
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


# ---------------------------------------------------------------------------------------------------------------------
# hair_ponytail itself: the tie stands off the head on a neck of hair, higher than the scalp's pole above

KNOT = 49.0  # the tie's elevation on the back of the head (degrees)
OUT = unit(V(0, -0.86, 0.50))  # where the neck of hair points
FOOT = w.on_head(180, KNOT)
CAP = w.Hairline({0: 0.385, 13: 0.400, 30: 0.395, 43: 0.330, 56: 0.215, 68: 0.090, 76: 0.020, 84: 0.080, 96: 0.150,
                  110: 0.080, 124: -0.120, 150: -0.300, 180: -0.335})
# the tail's middle line: out of the head, through the tie, over in an arc and down the back in an S
TAIL = np.array([FOOT - OUT * 0.04, FOOT + OUT * 0.045, FOOT + OUT * 0.120, (0.006, -0.568, 0.500), (0.014, -0.586, 0.420),
                 (0.026, -0.574, 0.300), (0.042, -0.579, 0.150), (0.052, -0.640, -0.020), (0.040, -0.755, -0.250),
                 (-0.008, -0.815, -0.500), (-0.045, -0.770, -0.760), (-0.030, -0.715, -1.000), (0.030, -0.760, -1.230)])
CURVE = spline(TAIL, 240)
TIE = 0.058  # where on it (0..1) the tie sits


def tail(t):
    t = np.clip(np.asarray(t, float), 0, 1) * 239
    return np.stack([np.interp(t, np.arange(240), CURVE[:, i]) for i in range(3)], -1)


def tail_lock(k, a, width, thick, stop, role="hair", begin=0.0, r=1.0, fan=0.0, sway=0.0, ph=0.0, n=13, turn=0.0, over=0.0, **kw):
    """A lock of the tail at the angle `a` round it (0 = +X, 90 = its outer side), `r` = how far out; `fan` moves its end
    aside, `sway` is its own wave, `turn` = how far (deg) it winds round the tail, `over` = studs over its neighbours."""
    s = np.linspace(0, 1, n)
    t = begin + (stop - begin) * (0.62 * s + 0.38 * s ** 2)  # more cuts in the arc by the tie
    T = unit(tail(t + 0.015) - tail(t - 0.015))
    O = unit(np.cross(T, V(1, 0, 0)))  # the arc's outer side: up at the tie, off the back further down
    S = np.cross(O, T)
    S = S * np.sign(S[:, :1])
    wide = np.interp(t, [0, TIE, 0.10, 0.18, 0.30, 0.50, 0.70, 0.86, 1], [0.070, 0.055, 0.110, 0.150, 0.165, 0.160, 0.130, 0.080, 0.02])
    deep = np.interp(t, [0, TIE, 0.10, 0.18, 0.33, 0.46, 0.70, 0.86, 1], [0.070, 0.050, 0.040, 0.028, 0.026, 0.100, 0.090, 0.055, 0.02])
    an = np.radians(a + turn * smooth((t - TIE) / 0.8))[:, None]
    side = fan * smooth((t - 0.50) / 0.50) ** 1.4 + sway * np.sin(t * 9.0 + ph) * smooth((t - 0.16) / 0.25)
    rise = over * smooth((t - TIE + 0.02) / 0.05) * (1 - 0.6 * smooth((t - 0.75) / 0.25))
    P = tail(t) + S * (np.cos(an) * wide[:, None] * r + side[:, None]) + O * (np.sin(an) * deep[:, None] * r + rise[:, None])
    up = unit(S * np.cos(an) * 0.8 + O * (np.sin(an) + 0.25))
    kw = {"tip": 0.02, "root": 0.45, "belly": 0.36, "flat": 0.4, "v": (0.84, 0.03), **kw}
    k.lock(P, width, thick, role=role, up=up, **kw)


def draw(k, az, el, width, thick=0.050, lift=0.030, bow=0.0, role="hair", n=8, end=0.10, high=0.066, root=-0.012, root_w=0.45, **kw):
    """A lock from the hairline (azimuth, elevation) up into the tie the short way, `bow` = how far (rad) it swings
    aside on the way; it lies `lift` over the scalp and climbs the neck of hair at its end."""
    a, e = math.radians(az), math.radians(el)
    A, B = V(math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)), unit(FOOT)
    th = math.acos(np.clip(A @ B, -1, 1))
    s = np.linspace(0, 1, 40)
    g = s[:, None] * (th - end)
    D = (np.sin(th - g) * A + np.sin(g) * B) / math.sin(th)
    D = unit(D + unit(np.cross(A, B)) * (bow * np.sin(np.pi * s ** 0.8))[:, None])
    P = w.HEAD.shoot(np.zeros_like(D), D)
    left = (1 - s) * (th - end)
    h = root + (lift - root) * smooth(s / 0.28) + (high - lift) * smooth(1 - left / 0.30) ** 1.5
    P = P + w.HEAD.normal(P, 0.05) * h[:, None]
    strand(k, spline(P[::3], n), width, thick, role, **{"root": root_w, "tip": 0.30, "belly": 0.45, **kw})


def build(seed=11):
    k = w.Kit(seed)
    k.cap(CAP, top=0.038, band=0.22, nt=26, ns=7, role="hairdark")
    # big locks all round into the tie (azimuth and elevation of the start, width, bow), left and right not alike
    for az, el, wd, bow, lift, role in (
            (180, -33, 0.25, 0.03, 0.026, "hair"), (154, -29, 0.26, -0.03, 0.026, "hair"), (-153, -28, 0.26, 0.04, 0.026, "hair"),
            (129, -12, 0.25, -0.04, 0.028, "hair"), (-128, -11, 0.25, 0.05, 0.028, "hair"),
            (104, 12, 0.25, -0.06, 0.030, "hair"), (-105, 11, 0.24, 0.05, 0.030, "hair"),
            (74, 6, 0.24, -0.12, 0.032, "hair"), (-74, 5, 0.25, 0.12, 0.032, "hair"),
            (57, 22, 0.27, -0.10, 0.038, "hair"), (-55, 23, 0.25, 0.12, 0.038, "hair"),
            (38, 37, 0.27, -0.05, 0.046, "hair"), (-35, 38, 0.29, 0.06, 0.046, "hair"),
            (14, 42, 0.28, -0.02, 0.054, "hairlight"), (-12, 42, 0.27, 0.03, 0.054, "hair")):
        draw(k, az, el, wd, 0.050, lift, bow, role, root_w=0.45 if abs(az) < 90 else 0.75)
    # middle ones across the seams
    for az, el, wd, bow, lift, role in (
            (166, -31, 0.10, 0.03, 0.062, "hair"), (-140, -20, 0.11, 0.00, 0.062, "hairlight"), (117, 0, 0.11, -0.02, 0.064, "hair"),
            (-90, 16, 0.11, 0.09, 0.066, "hair"), (66, 14, 0.12, -0.14, 0.068, "hairlight"),
            (-46, 31, 0.12, 0.12, 0.076, "hair"), (27, 41, 0.12, -0.08, 0.080, "hair"), (0, 43, 0.11, 0.04, 0.082, "hair")):
        draw(k, az, el, wd, 0.034, lift, bow, role, tip=0.2, prof=3 if wd < 0.11 else 5)

    # the tail: a dark core, four big locks (the sides, then two over them, one lit), a middle and two thin ones
    tail_lock(k, 270, 0.27, 0.080, 0.84, "hairdark", r=0.35, flat=0.9, n=12)
    for a, wd, th, stop, fan, sway, ph, turn in (
            (178, 0.24, 0.070, 0.88, -0.06, 0.012, 0.0, 0), (2, 0.24, 0.070, 0.94, 0.07, 0.012, 1.0, 0)):
        tail_lock(k, a, wd, th, stop, "hair", fan=fan, sway=sway, ph=ph, turn=turn, n=15, belly=0.48)
    tail_lock(k, 58, 0.25, 0.058, 0.96, "hair", fan=0.02, sway=0.016, ph=0.2, n=15, turn=12, belly=0.48, over=0.008)
    tail_lock(k, 118, 0.27, 0.060, 1.00, "hairlight", fan=-0.01, sway=0.016, ph=0.2, n=15, turn=12, belly=0.48, over=0.022)
    tail_lock(k, 66, 0.120, 0.036, 0.86, "hair", fan=0.05, sway=0.030, ph=0.2, begin=0.27, turn=10, n=11, root=0.15, over=0.052)
    tail_lock(k, 180, 0.075, 0.030, 0.78, "hair", r=1.35, fan=-0.09, begin=0.16, n=9, prof=3)
    tail_lock(k, 0, 0.075, 0.030, 0.84, "hair", r=1.35, fan=0.10, begin=0.16, n=9, prof=3)
    # the tie: a wound leather strap with a gold thread
    c = tail(TIE)
    ax = unit(tail(TIE + 0.02) - tail(TIE - 0.02))
    k.ring(c - ax * 0.036, unit(ax + V(0.12, 0, 0)), 0.146, 0.072, "leather", 14)
    k.ring(c, ax, 0.153, 0.020, "gold", 14)
    k.ring(c + ax * 0.036, unit(ax + V(-0.10, 0, 0)), 0.142, 0.068, "leather", 14)

    # the hairline broken: short hairs that slipped out over the forehead and at the nape
    def slip(pts, width, thick=0.022, n=7, **kw):
        strand(k, guide(pts, n), width, thick, "hair", **{"root": 0.4, "belly": 0.45, "tip": 0.05, "arch": 0.5, "prof": 3, **kw})

    slip([(21, 45, 0.0), (12, 41, 0.028), (-3, 34, 0.018), (-18, 24, 0.008)], 0.130, 0.030, 8, prof=5)
    slip([(28, 43, 0.0), (23, 38, 0.022), (12, 31, 0.014), (2, 26, 0.006)], 0.070, 0.024)
    slip([(-20, 45, 0.0), (-29, 39, 0.026), (-41, 29, 0.018), (-49, 18, 0.008)], 0.095, 0.028)
    slip([(166, -28, 0.02), (170, -38, 0.030), (171, -46, 0.010)], 0.070, 0.018, 5)
    slip([(-170, -29, 0.02), (-175, -40, 0.030), (-177, -51, 0.010)], 0.075, 0.018, 5)
    # a lock before each ear: longer on the left, bent to the jaw
    root = guide([(-40, 44, 0.04), (-55, 32, 0.075), (-64, 17, 0.050)], 4)
    strand(k, spline(np.vstack([root, [(-0.530, 0.215, -0.02), (-0.505, 0.275, -0.18), (-0.520, 0.290, -0.32), (-0.470, 0.330, -0.45), (-0.440, 0.350, -0.50)]]), 13),
           0.140, 0.042, "hair", root=0.35, belly=0.50, tip=0.04, arch=0.4)
    root = guide([(43, 42, 0.04), (57, 31, 0.070), (66, 17, 0.045)], 4)
    strand(k, spline(np.vstack([root, [(0.530, 0.205, -0.02), (0.505, 0.255, -0.15), (0.515, 0.265, -0.26), (0.480, 0.300, -0.34)]]), 11),
           0.110, 0.036, "hair", root=0.35, belly=0.50, tip=0.04, arch=0.4)
    return k
