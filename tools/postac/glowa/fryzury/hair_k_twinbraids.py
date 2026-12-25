"""hair_k_twinbraids (a woman's): parted in the middle from the forehead over the crown, soft and full on top; at the back
the halves cross over each other. Each falls over its ear and gathers behind it, under a ribbon, into a short full braid
that stands out from the neck and hangs down behind the shoulder, wide of the spine, tied with a big bow: the player sees
both from behind, and from the front they show on both sides of the neck. Loose strands frame the face.

A half's big locks run from the parting to the braid's root: `fall` takes the place along the parting (degrees from the
face over the crown: 90 = the crown, 180 = the back) and bows the way there. Guide points = azimuth, elevation, lift (0 =
the front, 90 = +X, 180 = the back); s = +1 the character's right, -1 the left; the halves differ a little."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from .hair_bob import tress
from .hair_k_sidebraid import ply, wisp
from .hair_long import spline
from .hair_short import guide

LINE = w.Hairline({0: 0.400, 14: 0.385, 32: 0.335, 46: 0.262, 60: 0.185, 76: 0.13, 95: 0.10, 115: -0.06, 132: -0.21,
                   152: -0.28, 180: -0.27})
KNOT = (127.0, -24.0)  # azimuth, elevation of the braid's root

# the right braid's middle line and which way its face looks there
BRAID = np.array([(0.345, -0.360, -0.170), (0.470, -0.440, -0.265), (0.590, -0.490, -0.390), (0.660, -0.515, -0.540),
                  (0.680, -0.535, -0.700), (0.655, -0.610, -0.880), (0.592, -0.694, -1.060)])
FACE = np.array([(0.5, -0.9, 0.4), (0.55, -0.9, 0.35), (0.6, -0.9, 0.2), (0.6, -1.0, 0.1), (0.5, -1.0, 0.1),
                 (0.4, -1.0, 0.15), (0.3, -1.0, 0.2)])
TURNS = 2.0
TIED = 0.13  # where along the braid its upper ribbon sits
FULL = dict(root=0.72, tip=0.42, belly=0.45, sharp=2.2, under=False)


def aim(az, el):
    a, e = math.radians(az), math.radians(el)
    return V(math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))


def fall(s, e, lift, bow=0.0, end=(0, 0), t0=0.0, t1=1.0, n=10, off=0.030):
    """The way from the parting at `e` to the braid's root; `lift` = its height at the start, 1/3, 2/3 and the end."""
    a = unit(V(off, math.cos(math.radians(e)), math.sin(math.radians(e))))
    b = aim(KNOT[0] + end[0], KNOT[1] + end[1])
    th = math.acos(np.clip(a @ b, -1, 1))
    side = unit(np.cross(b, a))
    pts = []
    for q, h in zip((0, 0.14, 0.42, 0.72, 1.0), (lift[0], 0.7 * lift[1], lift[1], lift[2], lift[3])):
        t = t0 + (t1 - t0) * q
        d = (math.sin((1 - t) * th) * a + math.sin(t * th) * b) / math.sin(th)
        d = unit(d + side * bow * math.sin(math.pi * t))
        pts.append((s * math.degrees(math.atan2(d[0], d[1])), math.degrees(math.asin(d[2])), h))
    # the spline runs through directions, so the azimuth's jump at the back does not matter
    return guide(pts, n)


def settle(v, s):
    """Keeps a lock on its own side of the parting and rounds it down into it."""
    v = v.copy()
    on = v[:, 2] > -0.35
    mid = 0.010 * np.sin(8 * v[:, 1] + 5 * v[:, 2]) + 0.005 * np.sin(23 * v[:, 1] - 9 * v[:, 2])  # no ruler drew it
    x = np.maximum((v[:, 0] - mid) * s, 0.009)
    d = w.HEAD.sdf(v)
    down = d * 0.66 * (1 - smooth(x / 0.10)) * (d > 0) * on
    v[:, 0] = np.where(on, x * s + mid, v[:, 0])
    return v - w.HEAD.normal(v, 0.08) * down[:, None]


def ribbon(k, c, ax, u, x, radius, size, tails):
    """A cloth band round a braid with a bow on its `u` side: two loops and two hanging ends (`tails` = their length)."""
    k.ring(c, unit(ax + x * 0.10), radius, 0.075, "cloth", 9)
    knot = c + u * radius * 1.03
    for d in (1, -1):
        loop = knot + size * np.array([x * d * p + ax * z + u * o for p, z, o in
                                       ((0.0, 0.0, 0.0), (0.045, -0.026, 0.020), (0.090, -0.030, 0.016), (0.115, -0.010, 0.0))])
        k.lock(loop, 0.080 * size, 0.024, tip=0.55, root=0.35, belly=0.7, role="cloth", up=u, prof=3, flat=0.6)
        end = knot + np.array([x * d * p * size + ax * z * tails + u * o for p, z, o in
                               ((0.0, 0.0, 0.004), (0.035, 0.070, 0.016), (0.040, 0.140, 0.006), (0.060, 0.205 + 0.02 * d, 0.004))])
        k.lock(end, 0.046 * size, 0.010, tip=0.75, root=0.6, belly=0.6, role="cloth", up=u, prof=3, flat=0.6)


def braid(k, s, per=8):
    n = int(TURNS * per) + 1
    m = V(s, 1, 1)
    pts = BRAID.copy()
    if s < 0:
        pts[4:, 2] += (0.010, 0.025, 0.045)  # no two braids are alike
    C, U = spline(pts * m, n), spline(FACE * m, n)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(C, axis=0))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    wd = np.interp(t, [0, TIED, 0.20, 0.38, 0.62, 0.84, 0.95, 1], [0.26, 0.205, 0.255, 0.325, 0.330, 0.275, 0.19, 0.13])
    wd = wd * (1 + 0.05 * np.sin(2 * math.pi * 2.3 * t + 0.5 + s) + 0.03 * np.sin(2 * math.pi * 5.3 * t))
    for q in range(3):
        a = s * 2 * math.pi * (t * TURNS + q / 3) + 0.4 * s
        P = C + S * (np.sin(a) * wd * 0.30)[:, None] + U * (np.sin(2 * a) * wd * 0.155)[:, None]
        ply(k, P, U + S * (np.sin(a) * 0.55)[:, None], wd * 0.30, wd * 0.235, "hairlight" if q == 1 else "hair")
    # the ribbons: a small one at the root that shows from the front too, a bigger one at the end
    i = round(TIED * (n - 1))
    out = V(s, 0.10, 0.15)
    u = unit(out - T[i] * (out @ T[i]))
    ribbon(k, C[i], T[i], u, np.cross(T[i], u), 0.118, 0.90, 0.6)
    c, ax, u, x = C[-1], T[-1], U[-1], S[-1]
    ribbon(k, c + ax * 0.010, ax, u, x, 0.080, 1.35, 1.0)
    # the brush under it
    for dx, l, r in ((-0.045, 0.20, 0.100), (0.045, 0.23, 0.105), (0.0, 0.28, 0.100)):
        q = np.linspace(0, 1, 5)[:, None]
        P = c + ax * (0.02 + l * q) + x * dx * np.sin(q * 2.2) * 1.2 + u * (0.02 if dx == 0 else 0.0)
        k.lock(P, r * 1.15, 0.052, tip=0.08, root=0.55, belly=0.4, role="hair", up=u, prof=3, flat=0.8, v=(0.3, 0.03))
    # hairs that slipped out of the plait
    C, U = spline(pts * m, 101), spline(FACE * m, 101)
    S = unit(np.cross(np.gradient(C, axis=0), U))
    for a, b, side, off in ((30, 58, s, 0.165),) if s > 0 else ((50, 80, s, 0.165),):
        i = np.linspace(a, b, 6).astype(int)
        q = np.array([0.6, 0.95, 1.05, 1, 0.9])[:, None] * off
        q = np.vstack([[0.08], q])
        k.lock(C[i] + S[i] * q * side + unit(U[i]) * 0.03, 0.040, 0.018, tip=0.08, root=0.5, belly=0.4, up=U[i], prof=3,
               v=(0.5, 0.03))


class Base:
    """The kit with the locks' undersides in the hair's own colour: behind the ear they are seen, and dark they gape."""

    def __init__(self, kit):
        self.kit, self.rand = kit, kit.rand

    def add(self, role, *mesh):
        self.kit.add("hair" if role == "hairdark" else role, *mesh)


def half(k, s):
    j = 1.0 if s > 0 else -1.0
    base = Base(k)

    def lay(P, width, thick=0.055, role="hair", part=True, **kw):
        tress(base, P, width, thick, role, **{**FULL, **kw})
        if part:
            k.parts[role][0][-1] = settle(k.parts[role][0][-1], s)

    # the back and the crown: from the nape's edge up, each over the seam of the one below
    # below the middle of the back the halves cross: each lock starts beyond the middle, under the other half's next one
    for e, reach, h, wd in (((196, -0.12, 0.040, 0.26), (164, -0.10, 0.062, 0.29)) if s > 0 else
                            ((184, -0.12, 0.052, 0.27), (160, -0.08, 0.070, 0.27))):
        lay(fall(s, e, (-0.025, h, h + 0.006, 0.055), 0.03, (2, -2), off=reach, n=8), wd, 0.050, part=False, root=0.75, tip=0.2,
            ridge=0.25 * s)
    lay(fall(s, 142 - 1 * j, (-0.008, 0.058, 0.070, 0.07), 0.05, (4, 1), n=9), 0.37, 0.060, root=0.9, ridge=0.3 * s)
    lay(fall(s, 116 - 1 * j, (-0.008, 0.066, 0.076, 0.08), 0.05, (0, 4), n=10), 0.37, 0.060, root=0.95, ridge=-0.3 * s)
    lay(fall(s, 90 + 1 * j, (-0.008, 0.074, 0.084, 0.09), 0.06, (-5, 5), n=11), 0.36, 0.062, root=0.95, ridge=0.3 * s)
    # the crown's gap between the back's locks and the side's
    lay(fall(s, 78, (-0.004, 0.056, 0.066, 0.07), 0.02, t1=0.55, n=5), 0.32, 0.058, root=0.95, tip=0.6)
    # the side: over the whole ear, down into the braid
    lay(guide([(s * 5, 66, -0.008), (s * 40, 65, 0.064), (s * 86, 49, 0.080), (s * 106, 20, 0.096), (s * 116, -8, 0.116),
               (s * 129, -24, 0.07)], 11), 0.35, 0.058, tip=0.3, ridge=0.3 * s, under=True)
    lay(guide([(s * 4, 53, -0.008), (s * 24, 53, 0.060), (s * 56, 43, 0.070), (s * 81, 23, 0.096), (s * 97, -2, 0.140),
               (s * 111, -20, 0.125), (s * 128, -27, 0.07)], 13), 0.31, 0.055, tip=0.12, ridge=0.3 * s, under=True)
    # the hairline's edge, tucked under the one above
    lay(guide([(s * 3, 47.5, -0.012), (s * 17, 45, 0.034), (s * 38, 37, 0.050), (s * 58, 24, 0.064), (s * 77, 5, 0.086),
               (s * 93, -14, 0.105)], 11), 0.22, 0.040, root=0.4, tip=0.3, under=True)
    # thinner ones over the seams
    thin = dict(prof=5, arch=4.5, root=0.2, tip=0.15)
    lay(fall(s, 134 + 9 * j, (-0.02, 0.100, 0.112, 0.09), 0.05, (2, 2), 0.10, 0.97, 8), 0.13, 0.038, "hairlight", **thin)
    lay(fall(s, 78 + 2 * j, (0.03, 0.128, 0.132, 0.10), 0.05, (-8, 5), 0.08, 0.97, 9), 0.14, 0.038, "hairlight", **thin)
    braid(k, s)
    # by the face: a long soft strand and a short thin one
    d = 0.05 * j
    wisp(k, [(s * 0.500, 0.300, -0.06), (s * 0.480, 0.345, -0.22), (s * 0.430, 0.385, -0.36 - d), (s * 0.450, 0.395, -0.47 - d)],
         0.100, 0.028, 11, head=[(s * 27, 43, 0.03), (s * 42, 32, 0.066), (s * 55, 17, 0.066)])
    wisp(k, [(s * 0.545, 0.215, -0.04), (s * 0.530, 0.255, -0.18), (s * 0.500, 0.280, -0.27 + d)], 0.050, 0.02, 7,
         head=[(s * 44, 38, 0.03), (s * 57, 25, 0.080), (s * 64, 11, 0.080)])
    # short ends at the nape
    for pts, wd in (([(s * 150, -24, 0.02), (s * 149, -34, 0.024), (s * 154, -42 - 2 * j, 0.012)], 0.090),
                    ([(s * 170, -26, 0.02), (s * 167, -35, 0.024), (s * 169, -41 + 2 * j, 0.012)], 0.075)):
        tress(k, guide(pts, 5), wd, 0.018, prof=3, under=False, root=0.7, belly=0.3, tip=0.05)


def build(seed=7):
    k = w.Kit(seed)
    k.cap(LINE, top=0.044, band=0.20, nt=20, ns=6, role="hairdark")
    # the cap is open at its pole, and here nothing lies over it
    top = w.on_head(np.arange(4) * 90 + 45, 88, 0.0445)
    k.add("hairdark", top, np.tile(V(0, 0, 1), (4, 1)), top[:, :2] + 0.5, [(3, 2, 1, 0)])
    for s in (1, -1):
        half(k, s)
    return k
