"""beard_long ("Długa broda"): heavy waving locks to the middle of the chest, narrowing to a few uneven ends, a full
moustache that runs into it.

Also the kit of the big beards (beard_bushy, beard_sage import it): `Beard` = one surface in (a, z), a = degrees round
the vertical axis (0 = the face, +90 = +X). Above the jaw it is the skin, under it the outline of the hanging beard, so
the dark core (`core`) and every lock (`lay`) run over the jaw and off it without a seam."""
import math

import numpy as np

import wlosy as w
from wlosy import smooth, unit
from zarost._skorupa import mouth

# the beard's upper edge: under the lower lip, round the mouth's corner, over the cheek, up to the hairline by the ear
EDGE = w.Hairline({0: -0.348, 10: -0.350, 16: -0.325, 21: -0.255, 30: -0.215, 43: -0.200, 55: -0.150, 63: -0.060,
                   69: 0.050, 75: 0.095, 80: 0.060, 85: -0.090, 91: -0.200, 110: -0.25, 180: -0.30})
COLS = (0, 9, 16, 21, 32, 46, 60, 68, 75, 82, 91)


def spline(q, m=12):
    q = np.asarray(q, float)
    q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, m, endpoint=False)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [q[-2:-1]])


class Beard:
    """`outline`: rows (z, half width, y of the sides, y of the front), from the jaw down."""

    def __init__(self, k, outline, leave=(-0.28, -0.56)):
        self.k = k
        self.o = np.array(sorted(outline), float)
        self.leave = leave

    def row(self, z):
        return [np.interp(z, self.o[:, 0], self.o[:, i]) for i in (1, 2, 3)]

    def at(self, a, z):
        a, z = np.broadcast_arrays(np.radians(np.asarray(a, float)), np.asarray(z, float))
        zf = np.maximum(z, -0.47)
        O = np.stack([0 * zf, 0 * zf, zf], -1)
        F = w.HEAD.shoot(O, np.stack([np.sin(a), np.cos(a), 0 * a], -1))
        F = np.stack([F[..., 0], F[..., 1], z], -1)
        W, side, front = self.row(z)
        B = np.stack([W * np.sin(a), side + (front - side) * np.cos(a), z], -1)
        s = smooth((self.leave[0] - z) / (self.leave[0] - self.leave[1]))[..., None]
        return F + (B - F) * s

    def normal(self, a, z):
        da, dz = 7.0, 0.05
        n = np.cross(self.at(np.add(a, da), z) - self.at(np.subtract(a, da), z),
                     self.at(a, np.add(z, dz)) - self.at(a, np.subtract(z, dz)))
        n = unit(n)
        P = self.at(a, z)
        out = np.stack([P[..., 0], P[..., 1] - 0.05, 0 * P[..., 0]], -1)
        return n * np.where(np.sum(n * out, -1, keepdims=True) < 0, -1, 1)

    def points(self, a, z, lift):
        N = self.normal(a, z)
        return self.at(a, z) + N * np.asarray(lift, float)[..., None], N

    def core(self, hem, thick=0.045, rows=7, role="hairdark", cols=COLS, band=0.09):
        """The dark mass: from under the skin at EDGE down to `hem(a)`, closed behind by a sheet."""
        a = np.array([-c for c in cols[:0:-1]] + list(cols), float)
        top = EDGE(np.radians(a))
        r = np.concatenate([[0, 0.0], np.linspace(0, 1, rows)[1:] ** 1.1])
        low = np.array([hem(x) for x in a])
        Z = top[:, None] + (low - top)[:, None] * r[None]
        Z[:, 1] = top - np.minimum(band * 0.55, 0.4 * (top - low))
        Z[:, 2] = np.minimum(Z[:, 2], Z[:, 1] - 0.03)
        A = np.repeat(a[:, None], Z.shape[1], 1)
        lift = -0.032 + (0.032 + thick) * smooth((top[:, None] - Z) / band)
        P, _ = self.points(A, Z, lift)
        n, m = Z.shape
        v = P.reshape(-1, 3)
        f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
        u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 3], axis=0), axis=-1))]) / 0.6
        uv = np.stack([np.repeat(u[:, None], m, 1), 0.80 - 0.7 * (top[:, None] - Z) / (top[:, None] - Z).max()], -1)
        q = f[(n // 2) * (m - 1) + 2]
        if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] < 0:
            f = [q[::-1] for q in f]
        self.k.add(role, v, w.vertex_normals(v, f), uv.reshape(-1, 2), f)
        # behind: from side to side, following the front's hem
        pick = [0, n // 4, n // 2, n - 1 - n // 4, n - 1]
        B = P[pick][:, 3:].copy()
        for i in range(5):
            if 0 < i < 4:
                d = np.maximum(B[i, :-1, 1] - 0.22, self.row(B[i, :-1, 2])[1] - 0.04)
                B[i, :-1, 1] = d + (B[i, :-1, 1] - d) * np.linspace(0, 1, len(d)) ** 2.5
        n, m = B.shape[:2]
        v = B.reshape(-1, 3)
        f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
        if np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][2]] - v[f[0][0]])[1] > 0:
            f = [q[::-1] for q in f]
        uv = np.stack([v[:, 0] / 0.6, 0.6 + v[:, 2] * 0.3], -1)
        self.k.add(role, v, w.vertex_normals(v, f), uv, f)

    def lay(self, keys, width, thick=0.05, n=8, role="hair", wave=0.0, length=0.55, ph=0.0, root=0.35, belly=0.45,
            tip=0.10, top=4, skew=0.0, under=True, end=1.6, rise=0.0):
        """A lock through (a, z, lift) keys: `top` points over its back, a flat underside; `wave` studs from side to
        side, one per `length` studs of height; `rise` = the part of its length over which it grows thick and wide out of the
        skin."""
        q = spline(keys)
        P, N = self.points(q[:, 0], q[:, 1], q[:, 2])
        for X in (P, N):  # off the jaw's edge without a corner
            for _ in range(10):
                X[1:-1] = 0.25 * X[:-2] + 0.5 * X[1:-1] + 0.25 * X[2:]
        if wave:
            T = unit(np.gradient(P, axis=0))
            x = 2 * math.pi * q[:, 1] / length + ph
            g = (wave * smooth((q[0, 1] - q[:, 1]) / 0.35))[:, None]
            P = P + np.cross(T, N) * g * np.sin(x)[:, None] + N * g * 0.35 * np.cos(x)[:, None]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
        s = np.linspace(0, L[-1], n)
        P, N = (np.stack([np.interp(s, L, X[:, i]) for i in range(3)], -1) for X in (P, N))
        t = s / L[-1]
        T = unit(np.gradient(P, axis=0))
        U = unit(N - T * np.sum(N * T, -1, keepdims=True))
        S = np.cross(T, U)
        f = np.where(t < belly, root + (1 - root) * np.sin(np.clip(t / belly, 0, 1) * np.pi / 2),
                     tip + (1 - tip) * (1 - np.clip((t - belly) / (1 - belly), 0, 1) ** 1.5))
        if rise:
            f = f * (0.12 + 0.88 * smooth(t / rise))
        hw = f * width / 2
        c = np.linspace(-1, 1, top)
        h = np.sqrt(np.clip(1 - np.abs(c) ** 2.4, 0, 1))
        x = c + skew * h
        R = np.clip(self.row(P[:, 2])[0], 0.13, 0.42)
        off = x[None] * hw[:, None]
        y = h[None] * (thick * np.sqrt(f))[:, None] - np.minimum(off ** 2 / (2 * R[:, None]), 0.6 * np.abs(off))
        Q = P[:, None] + S[:, None] * off[..., None] + U[:, None] * y[..., None]
        m = top
        u = self.k.rand(0, 1) + (c + 1) / 2 * width / 0.80
        uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat((0.90 - 0.86 * t)[:, None], m, 1)], -1)
        v = np.vstack([Q.reshape(-1, 3), P[-1] + T[-1] * hw[-1] * end])
        uv = np.vstack([uv.reshape(-1, 2), [u[m // 2], 0.02]])
        r = m if under else m - 1
        faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m)
                 for i in range(n - 1) for j in range(r)]
        faces += [((n - 1) * m + j, n * m, (n - 1) * m + (j + 1) % m) for j in range(r)]
        q = faces[r + 1]
        if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]) @ U[1] < 0:
            faces = [q[::-1] for q in faces]
        self.k.add(role, v, w.vertex_normals(v, faces), uv, faces)
        return P


OUTLINE = ((-0.30, 0.43, 0.06, 0.52), (-0.45, 0.42, 0.13, 0.57), (-0.62, 0.38, 0.27, 0.61), (-0.80, 0.335, 0.38, 0.64),
           (-1.00, 0.27, 0.46, 0.65), (-1.18, 0.19, 0.49, 0.64), (-1.40, 0.10, 0.49, 0.61))


def moustache(b, end, width=0.12, thick=0.045, n=9, **kw):
    """Two halves from under the nose round the mouth's corners; `end` = the keys after the corner."""
    for s in (1, -1):
        b.lay([(s * x, z, h) for x, z, h in [(0.5, -0.208, -0.012), (8, -0.216, 0.036), (18, -0.262, 0.050)] + end], width,
              thick, n, root=0.55, belly=0.4, **kw)


def cheeks(b, thick=0.04):
    """Short locks that break the upper edge: they grow out of the skin over the cheek, down and back, and at the ear
    up under the hair."""
    for s in (1, -1):
        for keys, wd in (([(23, -0.215, -0.02), (29, -0.265, 0.014), (37, -0.38, 0.048), (43, -0.54, 0.055)], 0.17),
                         ([(36, -0.170, -0.02), (44, -0.225, 0.014), (54, -0.35, 0.048), (59, -0.52, 0.055)], 0.18),
                         ([(51, -0.110, -0.02), (59, -0.175, 0.014), (68, -0.31, 0.048), (72, -0.48, 0.050)], 0.17),
                         ([(70, 0.130, -0.02), (72, 0.010, 0.018), (74, -0.13, 0.036), (77, -0.32, 0.045)], 0.16)):
            b.lay([(s * a, z, h) for a, z, h in keys], wd, thick, 6, root=0.5, belly=0.45, rise=0.45,
                  under=keys[0][1] > 0)


def build(seed=5):
    k = w.Kit(seed)
    mouth(k)
    b = Beard(k, OUTLINE)
    b.core(lambda a: -1.16 + 0.55 * smooth(abs(a) / 90) + 0.04 * math.cos(a * 0.21), thick=0.02)
    lay = b.lay
    for s in (1, -1):
        def side(keys, *a, **kw):
            lay([(s * x, y, z) for x, y, z in keys], *a, **kw)
        # the jaw: down and forward, off the jaw's corner
        side([(80, -0.16, -0.015), (80, -0.34, 0.030), (76, -0.56, 0.05), (62, -0.82, 0.03)], 0.24, 0.055, 7, wave=0.02, ph=s)
        side([(60, -0.22, 0.0), (58, -0.36, 0.050), (54, -0.58, 0.060), (52, -0.82, 0.05), (32, -1.08 - 0.05 * s, 0.03)],
             0.28, 0.065, 10, wave=0.050, length=0.62, ph=1 + 2 * s, under=False)
        side([(36, -0.26, 0.0), (35, -0.38, 0.05), (33, -0.62, 0.065), (34, -0.92, 0.06), (12, -1.25 + 0.06 * s, 0.04)],
             0.28, 0.070, 12, wave=0.060, length=0.62, ph=2.2 - s, under=False)
    cheeks(b)
    # the chin: two big locks winding round each other, the longest ends
    lay([(10, -0.372, -0.01), (12, -0.47, 0.055), (17, -0.75, 0.070), (4, -1.05, 0.070), (12, -1.42, 0.03)], 0.29, 0.075,
        13, wave=0.060, length=0.62, ph=0.5, under=False)
    lay([(-9, -0.372, -0.01), (-11, -0.47, 0.060), (-20, -0.72, 0.075), (-10, -1.00, 0.080), (-30, -1.33, 0.03)], 0.27,
        0.075, 13, wave=0.060, length=0.62, ph=0.2, under=False)
    # under the lip, over the parting of the two
    lay([(1, -0.356, -0.02), (0, -0.415, 0.050), (-1, -0.60, 0.115), (3, -0.86, 0.115), (-4, -1.12, 0.09)], 0.15, 0.045, 9,
        role="hairlight", wave=0.035, length=0.62, ph=0.3, root=0.5)
    moustache(b, [(24, -0.38, 0.085), (27, -0.52, 0.115), (24, -0.68, 0.125)])
    # thin ones over the big locks
    lay([(27, -0.50, 0.08), (22, -0.72, 0.13), (30, -0.95, 0.11), (24, -1.18, 0.09)], 0.075, 0.03, 8, wave=0.03, top=3)
    lay([(-44, -0.40, 0.08), (-38, -0.62, 0.12), (-46, -0.84, 0.11), (-52, -1.02, 0.10)], 0.075, 0.03, 8, wave=0.03, top=3,
        role="hairlight")
    return k
