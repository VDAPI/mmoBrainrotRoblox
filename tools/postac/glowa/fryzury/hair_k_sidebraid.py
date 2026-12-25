"""hair_k_sidebraid (a woman's): a thick, loosely plaited side braid. From a deep parting on the character's right all the
hair is swept over to the left: across the forehead and over the left ear, and round the back, where a soft twist runs
along the nape from behind the bare right ear. There it becomes one full braid: it shows left of the neck from behind (the
game's camera), goes over the left shoulder and lies on the chest, tied off with a leather thong; loose strands hang by
the face.

The braid lies on the left: the outfits carry their quiver, pauldron and cloak clasp on the right. Its middle line was
fitted to body k3 in the base outfits: over the hood and the cape, over the back of the mage's high collar and inside its
left wing, touching none (moving a point can break that). Guide points = azimuth,
elevation, lift (0 = the front, 90 = +X, 180 = the back, 270 = -X)."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from .hair_bob import tress
from .hair_long import spline
from .hair_short import guide

LINE = w.Hairline({0: 0.392, 14: 0.400, 32: 0.375, 46: 0.300, 60: 0.200, 74: 0.150, 90: 0.150, 102: 0.10, 114: 0.02,
                   128: -0.10, 150: -0.24, 180: -0.30, -14: 0.375, -32: 0.325, -46: 0.255, -60: 0.180, -76: 0.13,
                   -95: 0.10, -115: -0.06, -132: -0.21, -152: -0.27}, mirror=False)

# the braid's middle line and which way its face looks there
LINE_B = np.array([(-0.173, -0.543, -0.174), (-0.393, -0.574, -0.281), (-0.591, -0.496, -0.388), (-0.620, -0.280, -0.282),
                   (-0.573, -0.039, -0.246), (-0.492, 0.250, -0.290), (-0.372, 0.505, -0.450), (-0.339, 0.620, -0.714),
                   (-0.344, 0.705, -0.969), (-0.352, 0.763, -1.192), (-0.359, 0.776, -1.386)])
FACE_B = np.array([(-0.1, -1.0, 0.50), (-0.25, -1.0, 0.50), (-0.65, -0.85, 0.45), (-1.0, -0.35, 0.30), (-1.0, 0.1, 0.15),
                   (-0.9, 0.45, 0.30), (-0.55, 0.9, 0.40), (-0.35, 1.0, 0.3), (-0.3, 1.0, 0.2), (-0.25, 1.0, 0.1),
                   (-0.25, 1.0, 0.0)])
TURNS = 5.4


def ply(k, P, U, half, high, role, u_span=0.36, low=0.75, v=(0.78, 0.12)):
    """One strand of the braid: a rounded closed body, five points over and one under."""
    n = len(P)
    T = unit(np.gradient(P, axis=0))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    c = np.array([-1, -0.62, 0, 0.62, 1.0])
    y = np.append(1.35 * np.clip(1 - np.abs(c) ** 2.3, 0, 1) ** 0.5 - 0.35, -low)
    x = np.append(c, 0.0)
    m = len(x)
    Q = P[:, None] + S[:, None] * (x[None] * half[:, None])[..., None] + U[:, None] * (y[None] * high[:, None])[..., None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    u = k.rand(0, 1) + np.append((c + 1) / 2, 0.5) * u_span
    uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat((v[0] + (v[1] - v[0]) * L / L[-1])[:, None], m, 1)], -1)
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n - 1) for j in range(m)]
    k.closed(role, Q.reshape(-1, 3), uv.reshape(-1, 2), f)


def braid(k, per=8):
    n = int(TURNS * per) + 1
    C, U = spline(LINE_B, n), spline(FACE_B, n)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(C, axis=0))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    # full below the shoulder, drawn in at the tie; no two turns alike
    wd = np.interp(t, [0, 0.12, 0.28, 0.42, 0.60, 0.80, 0.93, 1], [0.27, 0.325, 0.31, 0.29, 0.335, 0.30, 0.225, 0.13])
    wd = wd * (1 + 0.05 * np.sin(2 * math.pi * 2.6 * t + 0.5) + 0.03 * np.sin(2 * math.pi * 6.1 * t))
    for q in range(3):
        a = 2 * math.pi * (t * TURNS + q / 3) + 0.4
        P = C + S * (np.sin(a) * wd * 0.30)[:, None] + U * (np.sin(2 * a) * wd * 0.155)[:, None]
        ply(k, P, U + S * (np.sin(a) * 0.55)[:, None], wd * 0.30, wd * 0.235, "hairlight" if q == 1 else "hair")
    # the thong and the tuft under it
    c, ax = C[-1], T[-1]
    k.ring(c - ax * 0.012, unit(ax + V(0.10, 0, 0)), 0.074, 0.055, "leather", 9)
    k.ring(c + ax * 0.030, unit(ax + V(-0.10, 0, 0)), 0.071, 0.050, "leather", 9)
    for dx, l, r in ((-0.05, 0.22, 0.090), (0.045, 0.26, 0.095), (0.0, 0.31, 0.085)):
        s = np.linspace(0, 1, 6)[:, None]
        P = c + ax * (0.02 + l * s) + S[-1] * dx * np.sin(s * 2.2) * 1.2 + U[-1] * (0.02 if dx == 0 else 0.0)
        k.lock(P, r * 1.15, 0.050, tip=0.08, root=0.55, belly=0.4, role="hair", up=U[-1], prof=3, flat=0.8, v=(0.3, 0.03))


FULL = dict(root=0.50, tip=0.40, belly=0.5, sharp=2.4, under=False)


def twist(k):
    """Two fat locks wound round each other along the nape, from behind the right ear into the braid."""
    n = 26
    C = guide([(104, 8, -0.01), (122, -7, 0.050), (146, -22, 0.080), (176, -29, 0.095), (200, -28, 0.105),
               (212, -24, 0.105)], n)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(C, axis=0))
    U = w.HEAD.normal(C, 0.08)
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    wd = np.interp(t, [0, 0.25, 0.6, 1], [0.12, 0.245, 0.315, 0.27])
    for q in range(2):
        a = 2 * math.pi * (t * 2.3 + q / 2) + 0.6
        P = C + S * (np.sin(a) * wd * 0.27)[:, None] + U * (np.cos(a) * wd * 0.20)[:, None]
        ply(k, P, U * 1.0 + S * (np.sin(a) * 0.8)[:, None], wd * 0.36, wd * 0.27, "hair", low=0.5)


def groove(k):
    """The dark hollow between the skull's locks and the twist: a band that stands proud of the locks' tucked ends."""
    P = guide([(110, 15, 0.046), (130, 9, 0.074), (152, -1, 0.090), (178, -7, 0.098), (202, -8, 0.100), (222, -9, 0.096)], 11)
    tress(k, P, 0.19, 0.022, "hairdark", prof=4, root=0.4, tip=0.7, belly=0.4, under=False)


def wisp(k, pts, width, thick=0.022, n=10, role="hair", head=(), **kw):
    """A loose strand: `head` = guide points on the hair, then (x, y, z) points."""
    P = np.array(pts, float)
    if len(head):
        P = np.vstack([guide(head, 4), P])
    k.lock(spline(P, n), width, thick, role=role, prof=3, **{"root": 0.45, "tip": 0.08, "belly": 0.4, **kw})


def build(seed=4):
    k = w.Kit(seed)
    k.cap(LINE, top=0.036, band=0.20, nt=26, ns=6, role="hairdark")

    def lay(pts, width, thick=0.050, n=9, role="hair", **kw):
        tress(k, guide(pts, n), width, thick, role, **{**FULL, **kw})

    # the right side: from the parting along the hairline, over the bare ear, round the nape
    lay([(19, 47, -0.010), (34, 41.5, 0.026), (54, 34, 0.036), (78, 27, 0.036), (102, 21, 0.040), (128, 6, 0.046), (154, -9, 0.05),
         (180, -18, 0.05)], 0.21, 0.042, 13, root=0.35, ridge=0.3)
    lay([(20, 51, -0.006), (44, 49, 0.036), (78, 42, 0.044), (110, 32, 0.050), (142, 14, 0.054), (178, -5, 0.058), (214, -17, 0.060)],
        0.30, 0.060, 13, ridge=-0.3)
    lay([(21, 58, -0.006), (62, 63, 0.042), (118, 53, 0.054), (162, 31, 0.058), (199, 4, 0.062), (224, -15, 0.066)], 0.37, 0.060, 12, ridge=0.3)
    # over the crown to the left
    lay([(22, 66, -0.006), (80, 80, 0.040), (166, 68, 0.054), (197, 38, 0.060), (216, 11, 0.066), (228, -13, 0.070)], 0.38, 0.060, 12, ridge=-0.2)
    lay([(16, 68, -0.006), (-90, 84, 0.044), (-146, 60, 0.060), (-139, 28, 0.070), (-134, -4, 0.100), (-131, -22, 0.135)], 0.34, 0.060, 11, ridge=0.3)
    # the left side: from the parting over the whole ear, down into the braid
    lay([(16, 60, -0.006), (-36, 72, 0.050), (-98, 57, 0.068), (-113, 26, 0.084), (-121, -4, 0.112), (-126, -23, 0.150)], 0.33, 0.055, 12,
        ridge=0.3, under=True)
    lay([(17, 52, -0.006), (-16, 57, 0.054), (-56, 46, 0.064), (-82, 25, 0.094), (-98, -2, 0.140), (-110, -24, 0.130), (-121, -34, 0.09)], 0.31, 0.055,
        14, ridge=0.3, under=True)
    # thinner ones over the seams
    lay([(24, 54, 0.03), (72, 54, 0.084), (124, 42, 0.092), (170, 13, 0.096), (212, -11, 0.094)], 0.15, 0.040, 10, "hairlight", prof=5, arch=4.5, root=0.2, tip=0.15)
    lay([(14, 72, 0.04), (-150, 80, 0.086), (-162, 46, 0.098), (-149, 14, 0.108), (-134, -12, 0.108)], 0.15, 0.040, 10, "hairlight", prof=5, arch=4.5, root=0.2, tip=0.15)
    lay([(10, 58, 0.03), (-36, 61, 0.092), (-78, 46, 0.112), (-99, 14, 0.128), (-112, -12, 0.150)], 0.11, 0.030, 10, "hairlight", prof=5, arch=4.5, root=0.2, tip=0.15)
    groove(k)
    twist(k)
    braid(k)
    # the sweep over the forehead's left: a wide one tucked under the big lock, a narrow one on its edge
    lay([(18, 50, -0.010), (-4, 51, 0.040), (-32, 43, 0.056), (-56, 28, 0.066), (-76, 8, 0.086), (-92, -12, 0.105)], 0.25, 0.040, 11,
        root=0.4, tip=0.3, under=True)
    lay([(18, 46, -0.010), (0, 45, 0.042), (-24, 36, 0.056), (-46, 22, 0.054), (-60, 7, 0.048), (-67, -8, 0.050)], 0.12, 0.030, 10,
        prof=4, root=0.4, belly=0.4, tip=0.08)
    wisp(k, [(-0.478, 0.298, -0.06), (-0.465, 0.340, -0.24), (-0.425, 0.385, -0.40), (-0.445, 0.395, -0.52)], 0.095, 0.028, 13,
         head=[(-26, 44, 0.03), (-43, 32, 0.045), (-56, 17, 0.032)])
    wisp(k, [(0.474, 0.275, -0.04), (0.470, 0.305, -0.20), (0.430, 0.350, -0.36), (0.455, 0.350, -0.50)], 0.090, 0.026, 13,
         head=[(38, 43, -0.005), (48, 32, 0.002), (58, 18, 0.004)])
    wisp(k, [(0.508, 0.180, -0.02), (0.503, 0.210, -0.16), (0.490, 0.240, -0.27)], 0.050, 0.02, 9,
         head=[(52, 34, -0.005), (61, 25, 0.004), (67, 13, 0.008)])
    # short ends at the nape
    for pts, wd in (([(118, -2, 0.02), (122, -14, 0.022), (130, -25, 0.012)], 0.075),
                    ([(152, -22, 0.02), (150, -33, 0.024), (156, -42, 0.012)], 0.090),
                    ([(184, -28, 0.02), (190, -37, 0.024), (188, -45, 0.012)], 0.075)):
        tress(k, guide(pts, 5), wd, 0.018, prof=3, under=False, root=0.7, belly=0.3, tip=0.05)
    # hairs that slipped out of the braid
    C, U = spline(LINE_B, 101), spline(FACE_B, 101)
    S = unit(np.cross(np.gradient(C, axis=0), U))
    for a, b, side, off in ((30, 50, 1, 0.175), (47, 68, -1, 0.185), (66, 84, 1, 0.165)):
        i = np.linspace(a, b, 7).astype(int)
        x = np.array([0.09, 0.15, 1, 1.05, 1, 0.9, 0.95])[:, None] * off
        x[0], x[1] = 0.10, 0.150
        k.lock(C[i] + S[i] * x * side + unit(U[i]) * 0.03, 0.042, 0.018, tip=0.08, root=0.5, belly=0.4, up=U[i], prof=3, v=(0.5, 0.03))
    return k
