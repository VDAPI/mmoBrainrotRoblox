"""Head B ("postac.glowa"): the sculpted head of the slim body B, as signed distance fields (numpy only).

Owner 2026-12-23: "Dopracuj wszystkie elementy garderoby + kreatora wyglądu"; the block head on the slim body was the
last boxy thing. Not a realistic human (KARTA.md): soft planes, a clear jaw, a small nose, simple ears, big eyes.

Frame = tools/faces/headgeo.py (what the face kit exports): +X the character's right, +Y the face, +Z up, origin = the
centre of the game's Head part (1.2 cube), studs. The head stays inside that cube (hoods, helmets and masks are made on
the block head), the nose tip and the ears at most a few hundredths out.

Every face is the same sculpt with other numbers (FaceShape); every head mesh is the same grid of rays shot at the
field, so all faces share topology, UVs, brows and hairlines.

    s = Sculpt(FaceShape(...));  s.sdf(P) -> distances;  s.shoot(origin, dirs) -> surface points;  s.normal(P)
    head_grid(s) -> verts, normals, uvs, quads;  ear_grid(s, side) -> the same;  eye_patch(s, side) -> the same
"""

import math
from dataclasses import dataclass, replace

import numpy as np

FACE_HALF = 0.552  # the face texture spans 2 x this (Data/FaceKit.FACE_HALF), planar from the front
EYE_X, EYE_Z = 0.208, 0.030  # the eyes' centres
BROW_Z = 0.182
NOSE_Z = -0.135
MOUTH_Z = -0.283
CENTRE = np.array([0.0, 0.0, 0.0])  # where the head's rays start
NECK_Z = -0.665


@dataclass(frozen=True)
class FaceShape:
    """What makes one face differ. Lengths in studs, 0 = the middle face."""

    jaw: float = 0.0  # jaw corners out (+) or in
    chin_w: float = 0.0  # chin wider
    chin_z: float = 0.0  # chin longer (+) or shorter
    chin_y: float = 0.0  # chin forward
    cheek: float = 0.0  # cheekbones out
    cheek_full: float = 0.0  # full (+) or hollow (-) cheeks
    brow: float = 0.0  # brow ridge forward
    nose_len: float = 0.0  # the tip lower
    nose_y: float = 0.0  # the tip forward
    nose_w: float = 0.0  # wings wider
    nose_bridge: float = 0.0  # a hump on the bridge
    nose_up: float = 0.0  # the tip turned up
    lips: float = 0.0  # fuller lips
    mouth_w: float = 0.0
    ear: float = 0.0  # ears bigger
    # the eye opening
    eye_w: float = 0.232
    eye_top: float = 0.080
    eye_bot: float = 0.050
    eye_tilt: float = 0.012  # the outer corner higher
    eye_hood: float = 0.0  # the lid's outer half hangs
    eye_dz: float = 0.0
    eye_dx: float = 0.0
    iris: float = 0.071  # iris radius
    look_z: float = 0.0  # iris up in the opening
    # the women's faces (twarze.FACES_K); the defaults change nothing
    taper: float = 0.0  # the lower face narrower from the cheekbones down (share of the width at the chin)
    nose_k: float = 1.0  # the nose's thickness
    ridge_k: float = 1.0  # the brow ridge's thickness
    chin_soft: float = 0.0  # the chin melts into the jaw instead of standing on it
    eye_under: float = 0.12  # how far the eye runs in under the lids: less leaves the painted lashes whole
    neck: float = 0.0  # a slimmer neck (share): women's bodies only (cialo_k), body B's own neck would show through
    oval: float = 0.0  # 0..1: a soft fill under the cheekbones, cheeks and jaw run round into the chin (no point)
    mound: float = 0.0  # the mouth's mound forward: lips that stand out in profile
    plump: float = 0.0  # 0..1: flesh on the bones (owner 2026-12-26 "zbyt kosciste"): round low cheeks, no cheekbone edge,
    #                     no jaw corner, a rounded underside of the chin
    socket: float = 1.0  # how deep the eyes sit
    block: float = 0.0  # 0..1: a short, wide lower face (owner 2026-12-26 "spiczaste, dziwnie wertykalnie"): the cheeks go
    #                     straight down into a broad round chin, no V
    square: float = 0.0  # the block's corners tighter (studs): a man's square jaw
    mouth_dz: float = 0.0  # the mouth higher (+)


def smin(a, b, k):
    """Smooth union."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ellipsoid(P, c, r):
    q = P - np.asarray(c)
    r = np.asarray(r)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def capsule(P, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[..., None] * ab), axis=-1) - (ra + (rb - ra) * t)


def chain(P, pts, rad):
    """A tube along a polyline, a radius per point."""
    d = capsule(P, pts[0], pts[1], rad[0], rad[1])
    for i in range(1, len(pts) - 1):
        d = np.minimum(d, capsule(P, pts[i], pts[i + 1], rad[i], rad[i + 1]))
    return d


def rbox(P, c, half, r):
    q = np.abs(P - np.asarray(c)) - (np.asarray(half) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0) - r


def bump(t, peak):
    """0 at both ends of 0..1, 1 at `peak`."""
    t = np.clip(t, 0, 1)
    u = t ** (math.log(0.5) / math.log(peak))
    return np.sin(np.pi * u)


class Sculpt:
    def __init__(self, shape=FaceShape()):
        self.s = shape

    # the eye opening: lids as curves over t = 0 (inner corner) .. 1 (outer corner)
    def eye_centre(self, side):
        return side * (EYE_X + self.s.eye_dx), EYE_Z + self.s.eye_dz

    def lids(self, t, side=1):
        s = self.s
        cx, cz = self.eye_centre(side)
        x = cx + side * (t - 0.5) * s.eye_w
        base = cz + s.eye_tilt * (t - 0.4) / 0.6
        up = base + s.eye_top * bump(t, 0.44) ** 0.85 - s.eye_hood * bump(t, 0.72)
        lo = base - s.eye_bot * bump(t, 0.56) ** 0.9
        return x, np.maximum(up, lo), lo

    def eyeball(self, side):
        cx, cz = self.eye_centre(side)
        return np.array([cx * 0.96, 0.305, cz]), 0.165

    def sdf(self, P):
        s = self.s
        P = np.asarray(P, float)
        mz = MOUTH_Z + s.mouth_dz
        ax = np.abs(P[..., 0])
        M = np.stack([ax, P[..., 1], P[..., 2]], -1)  # the left half mirrored
        H = M
        if s.taper:  # above the cheekbones the skull is every face's: hoods and hair are made on it
            H = M / np.stack([1 - s.taper * sstep(-0.04, -0.60, P[..., 2]), np.ones_like(ax), np.ones_like(ax)], -1)
        # the skull: an ellipsoid squared off a little
        d = ellipsoid(H, (0, -0.070, 0.150), (0.500, 0.520, 0.445))
        d = smin(d, rbox(H, (0, -0.045, 0.08), (0.468, 0.465, 0.42), 0.34), 0.09)
        # the face: forehead to chin, tapering
        d = smin(d, ellipsoid(H, (0, 0.10, -0.04), (0.440, 0.405, 0.42)), 0.12)
        # the jaw: corners under the ears, the bar to the chin
        cz = -0.475 - s.chin_z
        chin = (0.055 + 0.5 * s.chin_w, 0.345 + s.chin_y, cz + 0.004) if not s.plump else (
            0.055 + 0.5 * s.chin_w, 0.315 + s.chin_y, cz + 0.030)
        corner = (0.300 + s.jaw, 0.050, -0.280)
        d = smin(d, capsule(H, corner, chin, 0.105, 0.098), 0.135)
        d = smin(d, ellipsoid(H, (0, 0.15, -0.30), (0.33 + 0.6 * s.jaw, 0.30, 0.20)), 0.12)
        if s.plump:  # a ball of a chin: no edge between its front and its underside
            d = smin(d, ellipsoid(M, (0, 0.372 + s.chin_y, cz + 0.044), (0.118 + s.chin_w, 0.132, 0.118)), 0.09 + s.chin_soft)
        else:
            d = smin(d, ellipsoid(M, (0, 0.402 + s.chin_y, cz + 0.022), (0.110 + s.chin_w, 0.108, 0.088)), 0.09 + s.chin_soft)
        # cheekbones and cheeks
        d = smin(d, ellipsoid(M, (0.312 + s.cheek, 0.250, -0.085), (0.120, 0.125, 0.070)), 0.08)
        d = smin(d, ellipsoid(H, (0.235, 0.29, -0.215), (0.13, 0.115 + s.cheek_full, 0.12)), 0.09)
        if s.oval:
            k = 0.90 + 0.10 * s.oval
            d = smin(d, ellipsoid(M, (0, 0.105, -0.235), (0.405 * k, 0.335 * k, 0.285 * k)), 0.10)
        if s.plump:
            q = s.plump
            d = smin(d, ellipsoid(M, (0, 0.075, -0.195), (0.362 + 0.045 * q, 0.325 + 0.025 * q, 0.262 + 0.022 * q)), 0.13)
            d = smin(d, ellipsoid(M, (0.205, 0.236, -0.158), (0.158 + 0.020 * q, 0.142 + 0.020 * q, 0.125 + 0.015 * q)), 0.12)  # the round of the cheek
            d = smin(d, ellipsoid(M, (0, 0.245, cz + 0.060 if s.block else -0.415), (0.150 + 0.025 * q, 0.170 + 0.015 * q, 0.128 + 0.012 * q)), 0.12)  # chin and jaw in one curve
        if s.block:
            q = s.block
            d = smin(d, rbox(M, (0, 0.070, -0.175 + 0.5 * (cz + 0.475)), (0.375 + 0.055 * q - 0.35 * s.square, 0.360 - 0.2 * s.square, 0.275 - 0.5 * (cz + 0.475)), 0.215 - s.square), 0.10)
        # the mouth's mound
        d = smin(d, ellipsoid(M, (0, 0.384 + s.mound, mz), (0.16, 0.118, 0.105)), 0.08)
        # the neck
        neck = np.maximum(np.linalg.norm((M[..., :2] - np.array([0, -0.01])) / np.array([1, 0.86]), axis=-1)
                          - 0.262 * (1 - s.neck),
                          np.maximum(P[..., 2] - (-0.25), NECK_Z - 0.05 - P[..., 2]))
        d = smin(d, neck, 0.07)
        # sockets, then the brow ridge over them
        ex, ez = self.eye_centre(1)
        d = smax(d, -ellipsoid(M, (ex, 0.53, ez + 0.005), (0.160, 0.100 * s.socket, 0.105)), 0.08 if s.socket == 1 else 0.11)
        d = smin(d, capsule(M, (0.075, 0.435 + s.brow, BROW_Z - 0.012), (0.315, 0.345 + s.brow, BROW_Z + 0.004),
                            0.048 * s.ridge_k, 0.040 * s.ridge_k), 0.075)
        # the eyeball and the lids round it
        c, r = self.eyeball(1)
        d = smin(d, np.linalg.norm(M - c, axis=-1) - r, 0.03)
        d = self._lids(d, M)
        # the nose: bridge, tip, wings
        nz = NOSE_Z - s.nose_len
        tip = (0, 0.532 + s.nose_y, nz + 0.02 + s.nose_up)
        d = smin(d, capsule(M, (0, 0.415 + 0.5 * s.nose_bridge, 0.115), (0, 0.498 + s.nose_y + s.nose_bridge, nz + 0.055),
                            0.030 * s.nose_k, 0.036 * s.nose_k), 0.075 if s.plump else 0.05)
        d = smin(d, ellipsoid(M, tip, ((0.050 + 0.4 * s.nose_w) * s.nose_k, 0.046 * s.nose_k, 0.042 * s.nose_k)), 0.035)
        d = smin(d, ellipsoid(M, (0.055 + s.nose_w, 0.468 + 0.6 * s.nose_y, nz), (0.030 * s.nose_k, 0.042 * s.nose_k, 0.029 * s.nose_k)), 0.03)
        d = smax(d, -ellipsoid(M, (0.028 + 0.5 * s.nose_w, 0.505 + s.nose_y, nz - 0.040), (0.016, 0.026, 0.018)), 0.012)
        # lips: two soft rolls along the mouth's arc (tapering to the corners) and the line between them
        w = 0.105 + s.mouth_w
        t = np.linspace(0, 1, 7)
        y = 0.485 + s.mound - 0.058 * (t * w / 0.13) ** 2
        for z, rad, reach, k in ((mz + 0.019, 0.020 + 0.6 * s.lips, 1.0, 0.03),
                                 (mz - 0.024, 0.024 + 0.8 * s.lips, 0.82, 0.03)):
            z1 = np.where(t < 1, mz + (z - mz) * np.sqrt(1 - t ** 2), mz)
            d = smin(d, chain(M, np.stack([t * w * reach, y, z1], -1), rad * (1 - 0.75 * t ** 2)), k)
        d = smax(d, -chain(M, np.stack([t * w, y + 0.021, np.full_like(t, mz - 0.002)], -1),
                           0.0065 * (1 - 0.6 * t)), 0.014)
        return d

    def _lids(self, d, M):
        t = np.linspace(0, 1, 13)
        x, up, _ = self.lids(t)
        c, r = self.eyeball(1)
        rad = 0.022
        zs = up + rad * 0.85
        y = c[1] + np.sqrt(np.maximum((r + 0.004) ** 2 - (x - c[0]) ** 2 - (zs - c[2]) ** 2, 1e-4))
        return smin(d, chain(M, np.stack([x, y, zs], -1), np.full(len(t), rad)), 0.03)

    def normal(self, P, e=0.004):
        g = np.stack([self.sdf(P + e * v) - self.sdf(P - e * v) for v in np.eye(3)], -1)
        return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)

    def shoot(self, O, D, far=1.0, steps=90):
        """The last crossing outwards along rays from inside: marched back from outside, so overhangs resolve to
        the outer skin."""
        t = np.full(D.shape[:-1], far)
        for _ in range(steps):
            t = np.maximum(t - 0.75 * self.sdf(O + D * t[..., None]), 0.0)
        return O + D * t[..., None]

    def front(self, x, z, lift=0.0):
        """Surface points seen from the front at (x, z)."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        P = self.shoot(np.stack([x, np.zeros_like(x), z], -1), np.broadcast_to(np.array([0, 1.0, 0]), x.shape + (3,)))
        return P + lift * self.normal(P) if lift else P

    def snap(self, P, lift=0.0, it=12):
        """Nearest surface points (+ lift studs out)."""
        P = np.asarray(P, float).copy()
        for _ in range(it):
            P -= self.normal(P) * self.sdf(P)[..., None] * 0.9
        return P + lift * self.normal(P)


def spread(dense, n):
    """n samples of 0..1 placed by a density function (more where it is high)."""
    u = np.linspace(0, 1, 2001)
    c = np.cumsum(dense(u))
    c = (c - c[0]) / (c[-1] - c[0])
    return np.interp(np.linspace(0, 1, n), c, u)


def g(u, c, w):
    return np.exp(-((u - c) / w) ** 2)


COLS, ROWS = 50, 40


def head_grid(s, cols=COLS, rows=ROWS):
    """verts, normals, uvs (per vertex; planar front), quads. Column 0 = the back seam."""
    half = spread(lambda u: 0.40 + 1.3 * g(u, 0.0, 0.13) + 1.5 * g(u, 0.15, 0.11) + 0.75 * g(u, 0.44, 0.12), cols // 2 + 1) * math.pi
    az = np.concatenate([-half[::-1], half[1:]])  # -pi..pi, 0 = the front
    lat = spread(lambda u: 0.42 + 1.9 * g(u, 0.44, 0.085) + 1.3 * g(u, 0.580, 0.05) + 1.5 * g(u, 0.672, 0.055) + 0.9 * g(u, 0.765, 0.035), rows)
    el = math.pi / 2 - lat * math.radians(159)  # the top pole down to the neck
    A, E = np.meshgrid(az, el, indexing="ij")
    D = np.stack([np.sin(A) * np.cos(E), np.cos(A) * np.cos(E), np.sin(E)], -1)
    P = s.shoot(np.broadcast_to(CENTRE, D.shape), D)
    # the last ring flat at the neck's end
    last = P[:, -1]
    ring = 0.268 * (1 - s.s.neck)
    last[:, 0] = np.sin(az) * ring
    last[:, 1] = np.cos(az) * ring * 0.86 - 0.01
    last[:, 2] = NECK_Z
    P[:, 0] = P[:, 0].mean(0)
    N = s.normal(P, 0.011)  # wide: the small ridges shade softly between the grid's points
    N[:, 0] = (0, 0, 1)
    # planar from the front; past the ears the texture's bare edge, so neither the face nor a chin's paint shows on the
    # back and the nape (the crown stays planar: nothing is drawn there)
    back = (np.abs(A) > math.radians(97)) & (P[..., 2] < 0.45)
    side = np.where(back, np.sign(A) * 0.548, P[..., 0])
    uv = np.stack([0.5 - side / (2 * FACE_HALF), np.clip(0.5 + P[..., 2] / (2 * FACE_HALF), 0.004, 0.996)], -1)
    n, m = len(az), rows
    P, N, uv = P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2)
    behind, back = np.abs(az) > math.radians(97), back.ravel()
    twins = {}  # the neck's points on the seam once more, with the bare edge's UV: no strip runs across the painting

    def seam(p):
        if back[p] or P[p, 2] > -0.36:
            return p
        return twins.setdefault(p, len(P) + len(twins))

    quads = []
    for i in range(n - 1):
        for j in range(m - 1):
            q = ((i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1, i * m + j)
            quads.append(tuple(seam(p) for p in q) if behind[i] != behind[i + 1] else q)
    own = list(twins)
    edge = np.stack([0.5 - np.sign(P[own, 0]) * 0.548 / (2 * FACE_HALF), uv[own, 1]], -1)
    return np.vstack([P, P[own]]), np.vstack([N, N[own]]), np.vstack([uv, edge]), quads, az


class Ear:
    """The right (+X) ear as its own field: a tilted cup with a rim, a hollow and a lobe."""

    def __init__(self, s):
        self.k = 1.0 + s.s.ear
        self.c = np.array([0.0, 0.0, 0.0])

    def sdf(self, P):
        P = P / self.k
        d = ellipsoid(P, (0, 0, 0.012), (0.042, 0.088, 0.125))
        d = smin(d, ellipsoid(P, (0, 0.022, -0.098), (0.030, 0.045, 0.050)), 0.04)
        d = smax(d, -ellipsoid(P, (0.050, 0.012, 0.018), (0.036, 0.056, 0.085)), 0.018)
        d = smin(d, ellipsoid(P, (0.012, 0.052, -0.022), (0.022, 0.018, 0.030)), 0.02)
        return d * self.k

    normal = Sculpt.normal
    shoot = Sculpt.shoot


EAR_U, EAR_V = 0.070, 0.074  # the ears' place in the texture's corner (outside the face)


def ear_grid(s, side, cols=16, rows=9):
    e = Ear(s)
    az = np.linspace(0, 2 * math.pi, cols, endpoint=False)
    pol = np.linspace(0, math.pi, rows)  # 0 = straight out (+X)
    A, B = np.meshgrid(az, pol, indexing="ij")
    D = np.stack([np.cos(B), np.sin(B) * np.cos(A), np.sin(B) * np.sin(A)], -1)
    O = np.broadcast_to(np.array([-0.012, 0, 0.0]), D.shape)
    P = e.shoot(O, D, far=0.3)
    N = e.normal(P, 0.003)
    # seat: turned out from the head by 22 degrees, leaning back
    def turn(V):
        a, b = math.radians(-24), math.radians(-10)
        x, y, z = V[..., 0], V[..., 1], V[..., 2]
        x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        y, z = y * math.cos(b) - z * math.sin(b), y * math.sin(b) + z * math.cos(b)
        return np.stack([x, y, z], -1)
    P, N = turn(P), turn(N)
    seat = s.shoot(np.array([[0.0, -0.045, -0.015]]), np.array([[1.0, 0, 0]]))[0]
    P = P + seat + np.array([0.020, 0, 0])
    if side < 0:
        P, N = P * (-1, 1, 1), N * (-1, 1, 1)
    quads = []
    for i in range(cols):
        for j in range(rows - 1):
            q = (i * rows + j, i * rows + j + 1, (i + 1) % cols * rows + j + 1, (i + 1) % cols * rows + j)
            quads.append(q[::-1] if side < 0 else q)
    # the ear's own corner of the texture (outside the face): u from y, v from z
    y0 = P[..., 1].mean()
    z0 = P[..., 2].mean()
    uv = np.stack([EAR_U + (P[..., 1] - y0) * 0.45, EAR_V + (P[..., 2] - z0) * 0.45], -1)
    return P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2), quads


EYE_UV = 2.6  # the eye texture spans this many iris radii each way


def eye_patch(s, side, nt=14, nr=6):
    """The visible eye: the opening between the lids, on the eyeball, UV centred on the iris."""
    t = np.linspace(0.0, 1.0, nt)
    x, up, lo = s.lids(t, side)
    k = np.linspace(-0.12, 1.0 + s.s.eye_under, nr)  # a little under both lids
    X = np.repeat(x[:, None], nr, 1)
    Zs = lo[:, None] + (up - lo)[:, None] * k[None]
    c, r = s.eyeball(side)
    P = s.front(X, Zs)
    P[..., 1] = np.minimum(P[..., 1], c[1] + np.sqrt(np.maximum((r + 0.006) ** 2 - (X - c[0]) ** 2
                                                                - (Zs - c[2]) ** 2, 1e-6)))
    P[..., 1] += 0.007
    N = (P - c) / np.linalg.norm(P - c, axis=-1, keepdims=True)
    cx, cz = s.eye_centre(side)
    ix, iz = cx - side * 0.006, cz + 0.010 + s.s.look_z
    span = EYE_UV * s.s.iris
    uv = np.stack([0.5 - (X - ix) / (2 * span), 0.5 + (Zs - iz) / (2 * span)], -1)
    quads = []
    for i in range(nt - 1):
        for j in range(nr - 1):
            q = (i * nr + j, i * nr + j + 1, (i + 1) * nr + j + 1, (i + 1) * nr + j)
            quads.append(q if side > 0 else q[::-1])
    return P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2), quads


def variant(**kw):
    return replace(FaceShape(), **kw)


# ---------------------------------------------------------------------------------------------------------------
# brows: modelled in the hair colour, on the ridge every face shares

BROWS = {
    # x in/out, z in / peak / out (over BROW_Z), where the peak is, height in / mid / out, thickness, strands
    "brows_1": dict(x=(0.075, 0.320), z=(0.000, 0.022, 0.004), peak=0.60, h=(0.034, 0.040, 0.012), t=0.020),
    "brows_2": dict(x=(0.062, 0.330), z=(-0.022, 0.020, 0.000), peak=0.62, h=(0.046, 0.056, 0.016), t=0.023),
    "brows_3": dict(x=(0.080, 0.330), z=(0.004, 0.036, 0.006), peak=0.62, h=(0.028, 0.034, 0.008), t=0.018),
    "brows_4": dict(x=(0.085, 0.315), z=(0.008, 0.030, 0.008), peak=0.58, h=(0.024, 0.029, 0.009), t=0.016),
    "brows_5": dict(x=(0.078, 0.325), z=(0.026, 0.052, 0.014), peak=0.52, h=(0.032, 0.040, 0.012), t=0.020),
    "brows_6": dict(x=(0.050, 0.335), z=(-0.004, 0.020, -0.012), peak=0.55, h=(0.050, 0.060, 0.018), t=0.025),
    # the women's: thin, arched, the tail long and fine
    "brows_k1": dict(x=(0.088, 0.316), z=(0.024, 0.044, 0.012), peak=0.54, h=(0.025, 0.029, 0.007), t=0.014),
    "brows_k2": dict(x=(0.080, 0.334), z=(0.010, 0.052, 0.030), peak=0.70, h=(0.030, 0.035, 0.008), t=0.016),
    "brows_k3": dict(x=(0.086, 0.312), z=(0.030, 0.044, 0.020), peak=0.50, h=(0.031, 0.036, 0.013), t=0.016),
    "brows_k4": dict(x=(0.090, 0.330), z=(0.014, 0.038, 0.006), peak=0.60, h=(0.021, 0.025, 0.006), t=0.012),
}


def brow_strip(s, brow, side, n=16):
    """A tapered roll of hair along the ridge: verts, uvs (u along, v across: the hair texture's strands), quads."""
    b = BROWS[brow]
    t = np.linspace(0, 1, n)
    x = b["x"][0] + (b["x"][1] - b["x"][0]) * t
    u = np.where(t < b["peak"], t / b["peak"], (t - b["peak"]) / (1 - b["peak"]))
    e = u * u * (3 - 2 * u)
    z0, z1, z2 = b["z"]
    z = BROW_Z + np.where(t < b["peak"], z0 + (z1 - z0) * e, z1 + (z2 - z1) * u ** 1.6)
    h0, h1, h2 = b["h"]
    h = np.where(t < 0.4, h0 + (h1 - h0) * np.sin(np.clip(t / 0.4, 0, 1) * math.pi / 2),
                 h1 + (h2 - h1) * np.clip((t - 0.4) / 0.6, 0, 1) ** 1.4)
    h = h * np.sqrt(np.clip(t / 0.11, 0.06, 1))  # both ends run into the skin
    prof = [(-0.5, -0.012), (-0.42, 0.45), (0.0, 1.0), (0.42, 0.45), (0.5, -0.012)]
    P, uv = [], []
    for j, (dz, up) in enumerate(prof):
        base = s.front(side * x, z + dz * h)
        nn = s.normal(base, 0.02)
        P.append(base + nn * (b["t"] * (0.6 + 0.4 * h / max(h1, h0)) * up if up > 0 else -0.012)[..., None]
                 if up > 0 else base - nn * 0.012)
        uv.append(np.stack([np.full(n, 0.08 + 0.10 * j / 4), 0.9 - 0.45 * t], -1))
    P, uv = np.stack(P, 1), np.stack(uv, 1)
    m = len(prof)
    quads = []
    for i in range(n - 1):
        for j in range(m - 1):
            q = (i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j)
            quads.append(q if side > 0 else q[::-1])
    return P.reshape(-1, 3), uv.reshape(-1, 2), quads
