"""hair_bun: loosely gathered hair, a twisted bun at the back a little over the middle of the head, a straight pin through
it; strands slip out at the temples, the forehead and the nape.

The big locks run from the hairline to the bun's base and reach it aslant, the way the coil turns. The bun is a rope of
two thick strands wound from its base outward and in to the middle."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from fryzury.hair_long import spline
from fryzury.hair_short import guide, strand

LINE = w.Hairline({0: 0.362, 14: 0.378, 30: 0.372, 44: 0.315, 57: 0.205, 68: 0.105, 75: 0.090, 84: 0.150, 96: 0.185,
                   112: 0.130, 126: -0.090, 150: -0.290, 180: -0.330})
EL = 17.0  # the bun's height on the back of the head (degrees)
POLE = V(0, -math.cos(math.radians(EL)), math.sin(math.radians(EL)))
AXIS = unit(V(0.0, -1.0, 0.20))  # the way the bun looks
SIDE = V(1, 0, 0)
UP = np.cross(SIDE, AXIS) * -1
UP = UP * np.sign(UP[2])
BASE = w.HEAD.shoot(np.zeros((1, 3)), POLE[None])[0]


def bun(a, r, d):
    """A point round the bun: angle (deg; 0 = the character's right, 90 = up), radius, height off the scalp."""
    a = np.radians(np.asarray(a, float))[..., None]
    return BASE + 1.2 * (np.cos(a) * SIDE + np.sin(a) * UP) * np.asarray(r)[..., None] + 1.12 * AXIS * np.asarray(d)[..., None]


def gather(k, az, a, width, thick=0.05, puff=0.03, bow=0.0, start=0.0, role="hair", n=9, end=0.20, sit=0.045, **kw):
    """A lock from the hairline at azimuth `az` (`start` deg over it) to the bun's edge at angle `a`: `puff` = how loose
    it hangs off the scalp on the way, `bow` = its curve aside (rad)."""
    e = np.linspace(-60, 89, 150)
    P = w.on_head(np.full(150, float(az)), e)
    el = e[int(np.argmax(P[:, 2] > LINE(math.radians(az))))] + start
    b = math.radians(a)
    D0 = unit(w.on_head(az, el))
    D1 = unit(BASE + (math.cos(b) * SIDE + math.sin(b) * UP) * end)
    th = math.acos(np.clip(D0 @ D1, -1, 1))
    s = np.linspace(0, 1, 7)
    D = (np.sin((1 - s) * th)[:, None] * D0 + np.sin(s * th)[:, None] * D1) / math.sin(th)
    D = unit(D + np.cross(D0, D1)[None] / math.sin(th) * (bow * np.sin(np.pi * s))[:, None])
    h = -0.012 + (sit + 0.012) * smooth(s / 0.4) + puff * np.sin(np.pi * np.clip(s, 0, 1) ** 0.75)
    pts = np.stack([np.degrees(np.arctan2(D[:, 0], D[:, 1])), np.degrees(np.arcsin(D[:, 2])), h], -1)
    kw = {"root": 0.42, "belly": 0.45, "tip": 0.42, **kw}
    strand(k, guide(pts, n), width, thick, role, **kw)


def drape(k, pts, a, width, thick=0.055, end=0.21, sit=0.05, role="hair", n=11, **kw):
    """A lock from the parting through (az, el, lift) points to the bun's edge at angle `a`."""
    b = math.radians(a)
    D = unit(BASE + (math.cos(b) * SIDE + math.sin(b) * UP) * end)
    last = (math.degrees(math.atan2(D[0], D[1])), math.degrees(math.asin(D[2])), sit)
    kw = {"root": 0.40, "belly": 0.45, "tip": 0.36, **kw}
    strand(k, guide([*pts, last], n), width, thick, role, **kw)


def tube(k, C, O, wide, high, role, m=6, v=(0.85, 0.15)):
    """A closed strand along C: half width `wide`, half height `high` along O; tapered by the caller."""
    n = len(C)
    T = unit(np.gradient(C, axis=0))
    O = unit(O - T * np.sum(O * T, -1, keepdims=True))
    S = np.cross(T, O)
    a = np.linspace(0, 2 * math.pi, m, endpoint=False)
    Q = C[:, None] + S[:, None] * (np.cos(a)[None, :, None] * wide[:, None, None]) \
        + O[:, None] * (np.sin(a)[None, :, None] * high[:, None, None])
    u = k.rand(0, 1) + np.abs(np.linspace(-1, 1, m)) * 0.30
    uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat(np.linspace(*v, n)[:, None], m, 1)], -1).reshape(-1, 2)
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n - 1) for j in range(m)]
    q = Q.reshape(-1, 3)
    mid = f[len(f) // 2]
    c = Q[(len(f) // 2) // m].mean(0)
    if np.cross(q[mid[1]] - q[mid[0]], q[mid[2]] - q[mid[0]]) @ (q[mid[0]] - c) < 0:
        f = [x[::-1] for x in f]
    k.add(role, q, w.vertex_normals(q, f), uv, f)


# the rope's middle line: angle, radius, height, the rope's radius
COIL = np.array([(-150, 0.150, 0.050, 0.050), (-100, 0.165, 0.085, 0.080), (-40, 0.172, 0.105, 0.092),
                 (30, 0.172, 0.112, 0.096), (100, 0.168, 0.118, 0.096), (170, 0.162, 0.130, 0.094),
                 (235, 0.150, 0.150, 0.090), (290, 0.112, 0.190, 0.078), (350, 0.072, 0.232, 0.074),
                 (420, 0.046, 0.244, 0.062), (490, 0.022, 0.236, 0.044), (560, 0.012, 0.190, 0.012)])


def coil(k, n=46, pitch=0.50):
    t = np.linspace(0, len(COIL) - 1, 400)
    a, r, d, R = (np.interp(t, np.arange(len(COIL)), COIL[:, i]) for i in range(4))
    ker = np.ones(31) / 31
    r, d, R = (np.convolve(np.pad(x, 15, "edge"), ker, "valid") for x in (r, d, R))
    C = bun(a, r, d)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    g = np.concatenate([[0], np.cumsum(np.diff(L) / R[1:] ** 0.8)])  # closer together where the coil is tight
    s = np.interp(np.linspace(0, g[-1], n), g, L)
    C = np.stack([np.interp(s, L, C[:, i]) for i in range(3)], -1)
    R = np.interp(s, L, R)
    T = unit(np.gradient(C, axis=0))
    X = unit(np.cross(T, AXIS))
    Y = np.cross(X, T)
    for q in range(2):
        ph = (2 * math.pi * s / pitch + math.pi * q)[:, None]
        O = X * np.cos(ph) + Y * np.sin(ph)
        tube(k, C + O * (R * 0.60)[:, None], O, R * 0.98, R * 0.74, ("hair", "hairlight")[q])  # two tones: the twist reads from afar
    return C


def core(k):
    """The dark inside of the bun."""
    a = np.linspace(0, 360, 12, endpoint=False)
    rows = [(0.262, 0.0), (0.225, 0.085), (0.11, 0.19), (0.0, 0.20)]
    v = np.concatenate([bun(a, np.full(12, r), np.full(12, d)) for r, d in rows])
    f = [(j * 12 + i, j * 12 + (i + 1) % 12, (j + 1) * 12 + (i + 1) % 12, (j + 1) * 12 + i) for j in range(3) for i in range(12)]
    uv = np.stack([np.tile(a / 120, 4), np.repeat([0.9, 0.7, 0.5, 0.4], 12)], -1)
    k.closed("hairdark", v, uv, f)


def turned(k, p0, p1, prof, role, m=8):
    """A turned rod from p0 to p1: prof = (distance from p0 in studs, radius)."""
    ax = unit(p1 - p0)
    s = unit(np.cross(ax, V(0.2, 0.3, 1)))
    u = np.cross(ax, s)
    th = np.linspace(0, 2 * math.pi, m, endpoint=False)
    v = np.concatenate([p0 + ax * d + (np.cos(th)[:, None] * s + np.sin(th)[:, None] * u) * r for d, r in prof])
    f = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(len(prof) - 1)
         for i in range(m)]
    k.closed(role, v, np.zeros((len(v), 2)) + 0.5, f)


def pin(k):
    p0, p1 = bun(np.array([52.0, 219.0]), np.array([0.46, 0.44]), np.array([0.235, 0.140]))
    L = float(np.linalg.norm(p1 - p0))
    turned(k, p0, p1, [(0.10, 0.026), (L - 0.12, 0.022), (L, 0.004)], "leather", 7)
    turned(k, p0, p1, [(-0.005, 0.004), (0.014, 0.034), (0.048, 0.047), (0.082, 0.034), (0.090, 0.026), (0.100, 0.037),
                       (0.118, 0.037), (0.126, 0.022)], "gold", 8)


def wisp(k, pts, width, thick=0.02, n=8, role="hair", **kw):
    """A loose strand through (az, z, r) points round the head's axis."""
    P = np.array([V(r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), z) for a, z, r in pts])
    k.lock(spline(P, n), width, thick, role=role, prof=3, **{"root": 0.45, "tip": 0.08, "belly": 0.4, **kw})


def build(seed=7):
    k = w.Kit(seed)
    k.cap(LINE, top=0.036, band=0.22, nt=30, ns=8, role="hairdark")
    # the nape, combed up and aside
    for az, a, wd, bow, role in ((171, -62, 0.31, 0.12, "hair"), (205, -112, 0.33, 0.12, "hair"),
                                 (136, -20, 0.36, 0.03, "hair"), (227, -158, 0.36, -0.02, "hair")):
        gather(k, az, a, wd, 0.036, 0.012, bow, -3, role, n=8, ridge=0.4, root=0.6)
    # the sides from the temples over the ears, under everything
    for az, a, wd, puff, bow in ((112, -4, 0.25, 0.018, 0.07), (248, 187, 0.25, 0.018, -0.07), (76, 10, 0.24, 0.026, 0.13),
                                 (284, 174, 0.24, 0.026, -0.13)):
        gather(k, az, a, wd, 0.042, puff, bow, 2 if 90 < az < 270 else 4, n=8, sit=0.03, root=0.6)
    # the crown
    drape(k, [(70, 74, 0.0), (160, 72, 0.075), (176, 48, 0.085)], 88, 0.36, n=9)
    drape(k, [(62, 66, -0.012), (100, 66, 0.075), (142, 52, 0.090), (158, 38, 0.080)], 64, 0.36, n=9, ridge=0.4)
    # right of the parting: down past the temple and back
    drape(k, [(36, 41, -0.012), (56, 33, 0.055), (88, 23, 0.075), (128, 19, 0.070)], 16, 0.31, ridge=0.4)
    drape(k, [(40, 54, -0.012), (72, 48, 0.080), (112, 38, 0.100), (146, 30, 0.080)], 44, 0.36, ridge=0.4)
    # left of it: the big sweep over the top, the back rows first
    drape(k, [(62, 72, -0.012), (-60, 80, 0.080), (-150, 58, 0.105), (-164, 38, 0.085)], 112, 0.36, ridge=-0.4)
    drape(k, [(34, 57, -0.012), (-22, 68, 0.095), (-96, 54, 0.115), (-142, 36, 0.090)], 140, 0.38, ridge=-0.4, n=12)
    drape(k, [(23, 41, -0.012), (-8, 50, 0.100), (-52, 38, 0.105), (-98, 26, 0.095), (-140, 21, 0.075)], 166, 0.35, ridge=-0.4,
          n=13, role="hairlight")
    drape(k, [(8, 38, -0.012), (-22, 40, 0.050), (-52, 23, 0.060), (-90, 15, 0.060), (-132, 12, 0.055)], 182, 0.24, n=11)
    # thinner ones across them
    for pts, a, wd, role in (
            ([(30, 48, 0.02), (-14, 58, 0.125), (-74, 47, 0.150), (-134, 30, 0.128)], 152, 0.12, "hair"),
            ([(50, 64, 0.03), (-20, 78, 0.105), (-128, 60, 0.138), (-158, 40, 0.118)], 122, 0.10, "hair"),
            ([(38, 46, 0.02), (66, 40, 0.110), (104, 27, 0.120), (140, 26, 0.105)], 34, 0.12, "hairlight")):
        drape(k, pts, a, wd, 0.028, role=role, n=9, sit=0.08, prof=3, root=0.2, tip=0.3)
    gather(k, 158, -46, 0.11, 0.028, 0.026, 0.16, 1, n=7, sit=0.065, prof=3, root=0.2)
    core(k)
    coil(k)
    pin(k)
    # ends slipping out of the coil
    for a0, r0, d0, a1, r1, d1, a2, r2, d2, wd in (
            (128, 0.17, 0.07, 118, 0.29, 0.17, 102, 0.36, 0.13, 0.075), (150, 0.17, 0.06, 146, 0.29, 0.12, 136, 0.35, 0.07, 0.055),
            (-60, 0.17, 0.07, -70, 0.29, 0.13, -84, 0.38, 0.08, 0.070)):
        P = np.array([bun(a0, r0, d0), bun(a1, r1, d1), bun(a2, r2, d2)])
        k.lock(spline(P, 6), wd, 0.024, tip=0.08, root=0.4, belly=0.4, prof=3, up=AXIS)
    # the temples, the forehead, the nape
    wisp(k, [(62, 0.27, 0.505), (57, 0.13, 0.590), (57, -0.10, 0.600), (53, -0.33, 0.560), (43, -0.50, 0.545)], 0.085, n=12)
    wisp(k, [(68, 0.22, 0.510), (68, 0.04, 0.600), (71, -0.16, 0.575), (66, -0.29, 0.575)], 0.050)
    wisp(k, [(-62, 0.27, 0.505), (-57, 0.12, 0.595), (-59, -0.10, 0.600), (-54, -0.27, 0.590), (-46, -0.36, 0.60)], 0.075, n=9)
    strand(k, guide([(24, 47, 0.03), (2, 50, 0.150), (-19, 38, 0.115), (-27, 21, 0.030), (-26, 13, 0.020)], 9), 0.100, 0.026, "hair")
    strand(k, guide([(26, 45, 0.03), (14, 45, 0.110), (4, 34, 0.070), (6, 23, 0.022)], 8), 0.060, 0.020, "hair", prof=3)
    for pts, wd in (([(158, -0.24, 0.50), (156, -0.37, 0.505), (158, -0.50, 0.465), (166, -0.63, 0.470)], 0.080),
                    ([(174, -0.28, 0.49), (178, -0.39, 0.490), (175, -0.49, 0.480)], 0.045),
                    ([(206, -0.22, 0.50), (210, -0.36, 0.515), (207, -0.52, 0.470), (198, -0.68, 0.500)], 0.070)):
        wisp(k, pts, wd, n=9)
    return k
