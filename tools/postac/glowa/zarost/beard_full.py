"""beard_full: a thick, rounded beard from ear to ear with its moustache: big locks fanning off the cheeks over a dark
shell on the jaw. Its sign: the wide, round, heavy outline.

Also the beards' shared tools (beard_goatee and beard_vandyke import them):
    J(az, el, lift)   a point over the jaw: az 0 = the front, 90 = +X; el = degrees up from JAW
    F(x, z, lift)     a point over the face seen from the front
    A(x, y, z)        a free point (a hanging tip)
    path(points, n)   a spline through them that keeps their lift over the skin
    shell(...)        a thin shell on the jaw, its edges buried in the skin
    tuft(...)         a lock pointed at both ends, ridged, turned outward from the jaw"""
import numpy as np

import wlosy as w
from zarost._skorupa import mouth

JAW = np.array([0.0, 0.0, -0.05])


def J(az, el, lift=0.0):
    a, e = np.radians(az), np.radians(el)
    D = np.array([[np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]])
    P = w.HEAD.shoot(JAW[None], D)
    return np.append((P + w.HEAD.normal(P, 0.04) * lift)[0], lift)


def F(x, z, lift=0.0):
    P = w.HEAD.front(np.array([x]), np.array([z]))
    return np.append((P + w.HEAD.normal(P, 0.04) * lift)[0], lift)


def A(x, y, z):
    return np.array([x, y, z, 0.02])


def path(pts, n):
    q = np.array(pts, float)
    q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 12, endpoint=i == len(q) - 3)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.concatenate(out)
    P, lift = q[:, :3], q[:, 3]
    for _ in range(4):
        P = P + w.HEAD.normal(P, 0.04) * np.maximum(lift - w.HEAD.sdf(P), 0)[:, None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, P[:, i]) for i in range(3)], -1)


def outward(P):
    """Which way hair on the jaw faces: off the skin near it, off the jaw's axis where it hangs."""
    near = w.HEAD.normal(P, 0.06)
    near[:, 2] = np.maximum(near[:, 2], -0.25)
    far = w.unit((P - np.array([0, 0.05, 0])) * np.array([1, 1, 0]))
    k = w.smooth(w.HEAD.sdf(P) / 0.16)[:, None]
    return w.unit(w.unit(near) * (1 - k) + far * k)


def tuft(k, P, width, thick, role="hair", root=0.35, belly=0.4, tip=0.08, arch=0.9, ridge=0.0, prof=3, v=(0.80, 0.03),
         up=None, rise=0.0):
    """`arch` = how far the edges drop to the skin, `ridge` -1..1 = its crest off the middle, `rise` = the part of the
    length over which it grows thick (a root lying flat on the skin)."""
    n = len(P)
    t = np.linspace(0, 1, n)
    T = w.unit(np.gradient(P, axis=0))
    U = outward(P) if up is None else np.broadcast_to(np.asarray(up, float), P.shape)
    U = w.unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    f = np.where(t < belly, root + (1 - root) * np.sin(np.clip(t / belly, 0, 1) * np.pi / 2),
                 tip + (1 - tip) * (1 - np.clip((t - belly) / (1 - belly), 0, 1) ** 1.5))
    hw = f * width / 2
    h = thick * np.sqrt(f) * (0.2 + 0.8 * w.smooth(t / rise) if rise else 1.0)
    c = np.linspace(-1, 1, prof)
    top = np.sqrt(np.clip(1 - np.abs(c) ** 2.2, 0, 1))
    x = np.concatenate([c + ridge * 0.4 * top, [0.0]])
    y = np.concatenate([top, [-0.35]])
    m = prof + 1
    drop = arch * (np.concatenate([c, [0.5]])[None] * hw[:, None]) ** 2 / 0.6
    Q = P[:, None] + S[:, None] * (x[None, :, None] * hw[:, None, None]) \
        + U[:, None] * (y[None] * h[:, None] - drop)[..., None]
    u = k.rand(0, 1) + np.concatenate([(c + 1) / 2, [0.5]]) * width / 0.42
    vv = v[0] + (v[1] - v[0]) * t
    uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat(vv[:, None], m, 1)], -1).reshape(-1, 2)
    V_ = np.vstack([Q.reshape(-1, 3), P[-1] + T[-1] * hw[-1] * 2.0])
    uv = np.vstack([uv, [u[prof // 2], v[1]]])
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m)
             for i in range(n - 1) for j in range(m)]
    faces += [((n - 1) * m + j, n * m, (n - 1) * m + (j + 1) % m) for j in range(m)]
    k.closed(role, V_, uv, faces)


def shell(k, top, low, thick, az=100, nt=20, ns=7, role="hairdark", bury=0.03):
    """`top`, `low` = {az: el} edges (mirrored), `thick` = {az: studs}; full in the middle, `bury` under the skin all
    round. Strands run down."""
    a = np.linspace(-az, az, nt + 1)

    def at(d):
        x = sorted(d)
        return np.interp(np.abs(a), x, [d[i] for i in x])
    et, el, th = at(top), at(low), at(thick)
    s = np.linspace(0, 1, ns)
    E = et[:, None] + (el - et)[:, None] * s
    R = np.radians(np.repeat(a[:, None], ns, 1))
    e = np.radians(E)
    D = np.stack([np.sin(R) * np.cos(e), np.cos(R) * np.cos(e), np.sin(e)], -1)
    P = w.HEAD.shoot(np.broadcast_to(JAW, D.shape), D)
    N = w.HEAD.normal(P, 0.05)
    full = np.sin(np.pi * s) ** 0.6 * np.sqrt(np.clip((az - np.abs(a)) / (0.35 * az), 0, 1))[:, None]
    Q = P + N * (full * (th[:, None] + bury) - bury)[..., None]
    faces = [(i * ns + j, i * ns + j + 1, (i + 1) * ns + j + 1, (i + 1) * ns + j) for i in range(nt)
             for j in range(ns - 1)]
    n = w.vertex_normals(Q.reshape(-1, 3), faces)
    if np.sum(n * N.reshape(-1, 3)) < 0:
        faces, n = [f[::-1] for f in faces], -n
    uv = np.stack([R / 1.1, 0.75 - 0.5 * s[None] + 0 * R], -1)
    k.add(role, Q.reshape(-1, 3), n, uv.reshape(-1, 2), faces)


def build(seed=4):
    k = w.Kit(seed)
    mouth(k)
    shell(k, {0: -37, 12: -36, 20: -26, 32: -19, 50: -15, 68: -4, 80: 12, 96: 14},
          {0: -64, 30: -64, 60: -58, 80: -50, 96: -40}, {0: 0.085, 30: 0.075, 60: 0.055, 80: 0.035, 96: 0.02},
          az=96, nt=18, ns=6)

    for s in (1, -1):
        def lay(pts, width, thick, n=7, role="hair", **kw):
            pts = [p * np.array([s, 1, 1, 1]) for p in pts]
            tuft(k, path(pts, n), width, thick, role, ridge=s * kw.pop("ridge", 0.0), **kw)
        # under the jaw, dark: they round the outline off
        lay([J(72, -30, 0.02), J(64, -45, 0.05), A(0.225, 0.20, -0.610)], 0.27, 0.05, 5, "hairdark", tip=0.3)
        lay([J(40, -40, 0.03), J(36, -54, 0.07), A(0.11, 0.345, -0.715)], 0.29, 0.05, 5, "hairdark", tip=0.3)
        # the sideburn, out of the hairline before the ear, down to the jaw's corner
        lay([J(80, 16, -0.03), J(80, -4, 0.030), J(74, -24, 0.055), J(68, -42, 0.075), A(0.275, 0.175, -0.560)], 0.18,
            0.045, 8, root=0.6, tip=0.2)
        # the cheek's big locks, each over the one behind it, turning in to the chin
        lay([J(68, 0, -0.03), J(62, -18, 0.045), J(55, -35, 0.080), J(47, -46, 0.110), A(0.180, 0.315, -0.680)], 0.26,
            0.055, 8, ridge=0.4, tip=0.2)
        lay([J(50, -13, -0.03), J(45, -26, 0.050), J(38, -40, 0.095), A(0.200, 0.420, -0.610), A(0.095, 0.375, -0.715)],
            0.26, 0.060, 8, "hairlight", ridge=0.4, tip=0.2)
        lay([J(33, -18, -0.03), J(29, -30, 0.045), J(23, -40, 0.090), A(0.115, 0.500, -0.640), A(0.035, 0.430, -0.740)],
            0.23, 0.060, 8, ridge=0.3, tip=0.2)
        # beside the chin, closing the space under the mouth's corner
        lay([F(0.105, -0.345, -0.025), F(0.105, -0.410, 0.045), F(0.085, -0.480, 0.095), A(0.045, 0.545, -0.640)], 0.15,
            0.045, 7, tip=0.15, rise=0.4)
        # the moustache: from under the nose over the mouth's corner into the beard
        lay([F(0.012, -0.212, 0.0), F(0.085, -0.222, 0.030), F(0.165, -0.275, 0.040), F(0.215, -0.375, 0.050)],
            0.115, 0.036, 8, root=0.6, belly=0.45, tip=0.12, ridge=0.2)
        # a thin loose lock
        lay([J(58, -14, 0.03), J(48, -34, 0.115), A(0.225, 0.37, -0.620)], 0.075, 0.025, 6)
    # the chin
    tuft(k, path([F(0.0, -0.365, -0.02), F(0.0, -0.44, 0.065), A(0.0, 0.560, -0.590), A(-0.012, 0.470, -0.735)], 8),
         0.20, 0.050, root=0.5, tip=0.2, rise=0.4)
    tuft(k, path([F(0.03, -0.395, 0.03), F(0.035, -0.46, 0.115), A(0.045, 0.575, -0.600), A(0.03, 0.520, -0.690)], 6),
         0.08, 0.025, "hairlight")
    return k
