"""hair_k_sidebraid (a woman's): from a deep parting on the character's right all the hair is combed over to the left and
gathered low behind the left ear, under a ribbon. One thick, loose braid falls from there: it stands out from the neck,
lies along the back of the left shoulder and ends beside the chest with a bow, so the player sees all of it from behind
and its lower half beside the shoulder from the front. The right ear is bare, one loose strand hangs at the right temple.

The braid's middle line was fitted to body k3 in the base outfits: behind the wing of the mage's collar, over the
warrior's and the hunter's cape, touching none (moving a point can break that). Guide points = azimuth, elevation, lift
(0 = the front, 90 = +X, 180 = the back, 270 = -X)."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from .hair_bob import tress
from .hair_long import spline
from .hair_short import guide

LINE = w.Hairline({0: 0.392, 14: 0.400, 32: 0.375, 46: 0.300, 60: 0.185, 74: 0.130, 90: 0.135, 102: 0.10, 114: 0.02,
                   128: -0.10, 150: -0.24, 180: -0.29, -14: 0.375, -32: 0.325, -46: 0.255, -60: 0.180, -76: 0.13,
                   -95: 0.10, -115: -0.06, -132: -0.21, -152: -0.28}, mirror=False)

# the braid's middle line and which way its face looks there
LINE_B = np.array([(-0.335, -0.365, -0.170), (-0.480, -0.450, -0.265), (-0.625, -0.500, -0.395), (-0.735, -0.530, -0.560),
                   (-0.785, -0.560, -0.750), (-0.780, -0.640, -0.950), (-0.735, -0.715, -1.150), (-0.690, -0.740, -1.320)])
FACE_B = np.array([(-0.40, -1.0, 0.45), (-0.45, -1.0, 0.40), (-0.50, -1.0, 0.25), (-0.50, -1.0, 0.10), (-0.45, -1.0, 0.10),
                   (-0.35, -1.0, 0.20), (-0.30, -1.0, 0.20), (-0.30, -1.0, 0.10)])
TURNS = 2.6
TIED = 0.105  # where along the braid its upper ribbon sits
FULL = dict(root=0.60, tip=0.42, belly=0.5, sharp=2.2, under=False)


def ply(k, P, U, half, high, role, u_span=0.36, low=0.75, v=(0.78, 0.12),
        c=(-1, -0.62, 0, 0.62, 1.0)):
    """One strand of the braid: a rounded closed body, `c` = the points across its top, and one under."""
    n = len(P)
    T = unit(np.gradient(P, axis=0))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    c = np.array(c, float)
    y = np.append(1.35 * np.clip(1 - np.abs(c) ** 2.3, 0, 1) ** 0.5 - 0.35, -low)
    x = np.append(c, 0.0)
    m = len(x)
    Q = P[:, None] + S[:, None] * (x[None] * half[:, None])[..., None] + U[:, None] * (y[None] * high[:, None])[..., None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    u = k.rand(0, 1) + np.append((c + 1) / 2, 0.5) * u_span
    uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat((v[0] + (v[1] - v[0]) * L / L[-1])[:, None], m, 1)], -1)
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n - 1) for j in range(m)]
    k.closed(role, Q.reshape(-1, 3), uv.reshape(-1, 2), f)


def braid(k, ribbon, per=13):
    n = int(TURNS * per) + 1
    C, U = spline(LINE_B, n), spline(FACE_B, n)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(C, axis=0))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    # drawn in at both ribbons, full between them; no two turns alike
    wd = np.interp(t, [0, TIED, 0.18, 0.34, 0.60, 0.82, 0.95, 1], [0.29, 0.225, 0.30, 0.375, 0.375, 0.310, 0.20, 0.14])
    wd = wd * (1 + 0.05 * np.sin(2 * math.pi * 2.6 * t + 0.5) + 0.03 * np.sin(2 * math.pi * 6.1 * t))
    for q in range(3):
        a = -2 * math.pi * (t * TURNS + q / 3) - 0.4
        P = C + S * (np.sin(a) * wd * 0.30)[:, None] + U * (np.sin(2 * a) * wd * 0.155)[:, None]
        ply(k, P, U + S * (np.sin(a) * 0.55)[:, None], wd * 0.30, wd * 0.235, "hairlight" if q == 1 else "hair",
            c=(-1, -0.82, -0.45, 0, 0.45, 0.82, 1))
    # the band that gathers the hair, and the bow at the end
    i = round(TIED * (n - 1))
    k.ring(C[i], unit(T[i] + V(0, 0.08, 0)), 0.142, 0.095, "cloth", 10)
    c, ax, u, x = C[-1], T[-1], U[-1], S[-1]
    ribbon(k, c + ax * 0.010, ax, u, x, 0.086, 1.45, 1.0)
    # the brush under it
    for dx, l, r in ((-0.050, 0.20, 0.110), (0.050, 0.24, 0.115), (0.0, 0.30, 0.110)):
        q = np.linspace(0, 1, 5)[:, None]
        P = c + ax * (0.02 + l * q) + x * dx * np.sin(q * 2.2) * 1.2 + u * (0.02 if dx == 0 else 0.0)
        k.lock(P, r * 1.15, 0.056, tip=0.08, root=0.55, belly=0.4, role="hair", up=u, prof=3, flat=0.8, v=(0.3, 0.03))
    # hairs that slipped out of the plait
    C, U = spline(LINE_B, 101), spline(FACE_B, 101)
    S = unit(np.cross(np.gradient(C, axis=0), U))
    for a, b, side, off in ((26, 50, -1, 0.185), (52, 78, 1, 0.185)):
        i = np.linspace(a, b, 6).astype(int)
        q = np.vstack([[0.08], np.array([0.6, 0.95, 1.05, 1, 0.9])[:, None] * off])
        k.lock(C[i] + S[i] * q * side + unit(U[i]) * 0.03, 0.042, 0.018, tip=0.08, root=0.5, belly=0.4, up=U[i], prof=3,
               v=(0.5, 0.03))


class Base:
    """The kit with the locks' undersides in the hair's own colour: by the temple they are seen, and dark they gape."""

    def __init__(self, kit):
        self.kit, self.rand = kit, kit.rand

    def add(self, role, *mesh):
        self.kit.add("hair" if role == "hairdark" else role, *mesh)


def wisp(k, pts, width, thick=0.022, n=10, role="hair", head=(), **kw):
    """A loose strand: `head` = guide points on the hair, then (x, y, z) points."""
    P = np.array(pts, float)
    if len(head):
        P = np.vstack([guide(head, 4), P])
    k.lock(spline(P, n), width, thick, role=role, prof=3, **{"root": 0.45, "tip": 0.08, "belly": 0.4, **kw})


def build(seed=4):
    from .hair_k_twinbraids import ribbon  # that module takes `ply` and `wisp` from this one

    k = w.Kit(seed)
    k.cap(LINE, top=0.040, band=0.20, nt=24, ns=6, role="hairdark")
    base = Base(k)

    def lay(pts, width, thick=0.055, n=10, role="hair", **kw):
        tress(base, guide(pts, n), width, thick, role, **{**FULL, **kw})

    # the right side: from the parting along the hairline, over the bare ear and down across the nape to the band
    lay([(19, 47, -0.010), (34, 40.5, 0.026), (54, 31, 0.032), (78, 23, 0.028), (100, 16.5, 0.034), (124, 1, 0.042), (152, -12, 0.046),
         (184, -24, 0.048), (214, -28, 0.050), (232, -25, 0.050)], 0.21, 0.042, 14, root=0.35, ridge=0.3)
    lay([(116, 4, 0.004), (130, -11, 0.024), (152, -24, 0.030), (182, -31, 0.034), (212, -31, 0.042), (232, -26, 0.045)], 0.18, 0.036, 9, root=0.45, prof=4)
    lay([(20, 51, -0.006), (44, 48, 0.036), (78, 40, 0.046), (110, 30, 0.052), (142, 14, 0.054), (178, -8, 0.058), (212, -23, 0.060),
         (233, -24, 0.055)], 0.31, 0.060, 14, ridge=-0.3)
    lay([(21, 58, -0.006), (62, 63, 0.042), (118, 53, 0.054), (162, 31, 0.052), (199, 2, 0.056), (224, -18, 0.066), (234, -24, 0.06)],
        0.37, 0.060, 13, ridge=0.3)
    # over the crown to the left
    lay([(22, 66, -0.006), (80, 80, 0.040), (166, 68, 0.050), (200, 38, 0.056), (219, 9, 0.066), (232, -21, 0.070)], 0.38, 0.060, 12,
        ridge=-0.2)
    lay([(16, 68, -0.006), (-90, 84, 0.046), (-146, 60, 0.058), (-138, 28, 0.070), (-130, -2, 0.084), (-127, -23, 0.075)], 0.36, 0.060,
        11, ridge=0.3)
    # the left side: from the parting over the whole ear, down into the band
    lay([(16, 60, -0.006), (-36, 72, 0.052), (-98, 57, 0.072), (-112, 26, 0.088), (-120, -4, 0.106), (-128, -23, 0.075)], 0.35, 0.058, 12,
        ridge=0.3, under=True, tip=0.3)
    lay([(17, 52, -0.006), (-16, 57, 0.056), (-56, 46, 0.066), (-82, 24, 0.096), (-98, -2, 0.140), (-112, -20, 0.125), (-128, -26, 0.07)],
        0.32, 0.055, 14, ridge=-0.3, under=True, tip=0.15)
    # the sweep over the forehead's left, tucked under the big lock
    lay([(18, 48, -0.012), (-4, 49, 0.036), (-30, 40, 0.050), (-54, 23, 0.056), (-74, 0, 0.080), (-92, -17, 0.105)], 0.28, 0.042, 12,
        root=0.4, tip=0.3, under=True)
    # thinner ones over the seams
    thin = dict(prof=5, arch=4.5, root=0.2, tip=0.15)
    lay([(24, 54, 0.03), (72, 54, 0.084), (124, 42, 0.092), (170, 13, 0.090), (212, -15, 0.090)], 0.15, 0.040, 10, "hairlight", **thin)
    lay([(14, 72, 0.04), (-150, 80, 0.088), (-158, 46, 0.096), (-143, 14, 0.108), (-131, -13, 0.108)], 0.15, 0.040, 10, "hairlight", **thin)
    lay([(10, 58, 0.03), (-36, 61, 0.094), (-78, 46, 0.106), (-99, 14, 0.120), (-113, -10, 0.140)], 0.11, 0.030, 10, "hairlight", **thin)
    braid(k, ribbon)
    # the loose strand at the right temple
    wisp(k, [(0.474, 0.275, -0.04), (0.470, 0.305, -0.20), (0.430, 0.350, -0.36), (0.455, 0.350, -0.50)], 0.095, 0.026, 13,
         head=[(38, 43, -0.005), (48, 32, 0.002), (58, 18, 0.004)])
    # short ends at the nape
    for pts, wd in (([(158, -27, 0.02), (155, -36, 0.024), (160, -44, 0.012)], 0.090),
                    ([(188, -30, 0.02), (193, -38, 0.024), (191, -45, 0.012)], 0.075)):
        tress(k, guide(pts, 5), wd, 0.018, prof=3, under=False, root=0.7, belly=0.3, tip=0.05)
    return k
