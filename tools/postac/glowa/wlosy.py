"""Head B's hair kit: a scalp cap and combed locks with painted strands, in the player's hair colour.

A hairstyle = a module `fryzury/<id>.py` with `build(k)` that calls the kit below; everything is built on the shared skull
(rzezba.Sculpt(): every face has the same skull and hairline), in headgeo's frame (+X the character's right, +Y the
face, +Z up; the eyes at z 0.03, brows 0.18, ears x +-0.51 y -0.05 z -0.14..0.12, mouth -0.28, chin -0.57, the
shoulders from about z -0.75). Rules the kit checks (`Kit.report`): <= 4500 triangles, nothing over the eyes, nothing
inside the head, how far it leaves the old block head's cube.

    k = Kit(seed)
    k.cap(line, top=0.05, ...)             the scalp's shell down to a hairline
    k.comb(root, direction, length, ...)   -> a path that flows over the head as the direction field says, hangs off it
    k.lock(path, width, thick, ...)        a tapered lens-shaped lock along a path, strands along it
    k.braid(path, width, ...)              a three-strand braid
    k.band(points, ...)                    a tie / ring in a fixed colour role

Roles (Data/FaceKit.ROLES): "hair" (default), "hairdark" (under layers), "hairlight" (a few lit locks), "gold",
"leather", "cloth"... One mesh per role goes to the game; the strands are one shared texture (`strands()`): dark and
light semi-transparent strokes over the part's colour, darker at the roots, lit at the tips, and its normal map.
"""

import inspect
import math
import os
import tempfile
import zipfile
import zlib

import numpy as np
from PIL import Image, ImageFilter

import rzezba as rz

HEAD = rz.Sculpt()
CREST = 0.62  # the highest a plain hairstyle should go over the centre (helmets: the old head's top is 0.60)


def V(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def torso(P):
    """Roughly body B's shoulders and neck with a light garment on (studs, head frame)."""
    P = np.asarray(P, float)
    d = rz.ellipsoid(P, (0, 0.0, -1.42), (0.93, 0.46, 0.66))
    neck = np.linalg.norm(P[..., :2] / np.array([1, 0.86]), axis=-1) - 0.30
    return rz.smin(d, np.maximum(neck, P[..., 2] + 0.55), 0.08)


class Grid:
    """Head, and head + shoulders, sampled once on a voxel grid (cached in the temp folder): combing asks for
    thousands of single points."""

    LO, STEP, N = np.array([-1.2, -1.2, -2.0]), 0.03, (81, 81, 97)

    def __init__(self):
        key = zlib.crc32(open(rz.__file__, "rb").read() + inspect.getsource(torso).encode())
        path = os.path.join(tempfile.gettempdir(), f"glowa_siatka_{key}.npz")
        try:
            z = np.load(path)
            self.head, self.solid = z["head"], z["solid"]
            return
        except (OSError, KeyError, ValueError, zipfile.BadZipFile):
            pass
        ax = [self.LO[i] + self.STEP * np.arange(self.N[i]) for i in range(3)]
        P = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
        self.head = HEAD.sdf(P)
        self.solid = np.minimum(self.head, torso(P))
        tmp = f"{path}.{os.getpid()}.npz"
        np.savez(tmp, head=self.head, solid=self.solid)
        os.replace(tmp, path)

    def at(self, field, p):
        """(distance, gradient) at one point, trilinear."""
        q = np.clip((p - self.LO) / self.STEP, 0, np.array(self.N) - 1.001)
        i = q.astype(int)
        f = q - i
        c = field[i[0]:i[0] + 2, i[1]:i[1] + 2, i[2]:i[2] + 2]
        x = c[0] * (1 - f[0]) + c[1] * f[0]
        y = x[0] * (1 - f[1]) + x[1] * f[1]
        dx = c[1] - c[0]
        dx = dx[0] * (1 - f[1]) + dx[1] * f[1]
        dy = x[1] - x[0]
        return (y[0] * (1 - f[2]) + y[1] * f[2],
                np.array([dx[0] * (1 - f[2]) + dx[1] * f[2], dy[0] * (1 - f[2]) + dy[1] * f[2], y[1] - y[0]]) / self.STEP)


GRID = Grid()


def on_head(az, el, lift=0.0):
    """The point of the scalp in a direction: az 0 = the front, 90 = +X, 180 = the back; el 90 = the crown (deg)."""
    a, e = np.radians(np.asarray(az, float)), np.radians(np.asarray(el, float))
    D = np.stack(np.broadcast_arrays(np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)), -1)
    P = HEAD.shoot(np.zeros_like(D), D)
    return P + lift * HEAD.normal(P, 0.02) if np.any(lift) else P


class Hairline:
    """The lowest z hair covers at each azimuth, from {degrees: z} (0..180, mirrored; or the full circle), smooth."""

    def __init__(self, pts, mirror=True):
        full = dict(pts)
        if mirror:
            full.update({-a: z for a, z in pts.items() if 0 < a < 180})
        a = sorted(full)
        self.a = np.radians([a[-2] - 360, a[-1] - 360] + a + [a[0] + 360, a[1] + 360])
        self.z = np.array([full[a[-2]], full[a[-1]]] + [full[i] for i in a] + [full[a[0]], full[a[1]]])

    def __call__(self, az):
        az = (np.asarray(az, float) + math.pi) % (2 * math.pi) - math.pi
        i = np.clip(np.searchsorted(self.a, az) - 1, 1, len(self.a) - 3)
        t = (az - self.a[i]) / (self.a[i + 1] - self.a[i])
        t = 0.5 * t + 0.5 * smooth(t)
        return self.z[i] + (self.z[i + 1] - self.z[i]) * t


# the usual hairlines
LINE_SHORT = Hairline({0: 0.335, 25: 0.330, 45: 0.27, 62: 0.16, 74: -0.06, 84: 0.02, 96: 0.13, 112: 0.10, 124: -0.16,
                       150: -0.31, 180: -0.33})
LINE_LONG = Hairline({0: 0.345, 25: 0.335, 45: 0.27, 62: 0.16, 76: 0.02, 90: 0.02, 110: -0.10, 125: -0.28, 150: -0.36,
                      180: -0.38})


class Kit:
    def __init__(self, seed=1):
        self.rng = np.random.default_rng(seed)
        self.parts = {}  # role -> [verts, normals, uvs, faces]
        self.warn = []

    def add(self, role, v, n, uv, faces):
        p = self.parts.setdefault(role, [[], [], [], [], 0])
        p[0].append(np.asarray(v, float))
        p[1].append(np.asarray(n, float))
        p[2].append(np.asarray(uv, float))
        p[3] += [tuple(int(i) + p[4] for i in f) for f in faces]
        p[4] += len(v)

    def rand(self, a, b):
        return self.rng.uniform(a, b)

    # -------------------------------------------------------------------------------------------------------------

    def cap(self, line, top=0.05, edge=0.004, band=0.16, crown=None, role="hair", nt=40, ns=11, uk=1.0, part_x=None,
            flow=None):
        """A shell over the scalp down to `line`: `top` thick, thinning to `edge` over `band` studs above the line, a
        skirt into the head; `crown(az_deg, k)` -> extra thickness (k 0 = the crown, 1 = the hairline). Strands run
        from the crown down."""
        az = np.linspace(-math.pi, math.pi, nt + 1)
        lz = line(az)
        k = np.linspace(0, 1, ns) ** 0.85
        # each column runs from the crown to its hairline point, evenly by angle
        elv = np.linspace(math.radians(89.5), math.radians(-60), 160)
        rows = []
        for a, z in zip(az, lz):
            P = on_head(np.degrees(a), np.degrees(elv))
            j = int(np.argmax(P[:, 2] < z)) if np.any(P[:, 2] < z) else len(elv) - 1
            rows.append(np.interp(k, [0, 1], [0, j]))
        idx = np.array(rows)
        E = np.degrees(np.interp(idx, np.arange(len(elv)), elv))
        A = np.repeat(np.degrees(az)[:, None], ns, 1)
        P = on_head(A, E)
        N = HEAD.normal(P, 0.03)
        L = np.concatenate([np.zeros((nt + 1, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1)], 1)
        left = L[:, -1:] - L
        t = edge + (top - edge) * smooth(left / band)
        if crown is not None:
            t = t + np.vectorize(crown)(A, np.broadcast_to(k, A.shape)) * smooth(left / band)
        Q = P + N * t[..., None]
        low = P[:, -1] - N[:, -1] * 0.02
        Q = np.concatenate([Q, low[:, None]], 1)
        L = np.concatenate([L, L[:, -1:] + 0.02], 1)
        ns += 1
        faces = [(i * ns + j, i * ns + j + 1, (i + 1) * ns + j + 1, (i + 1) * ns + j)
                 for i in range(nt) for j in range(ns - 1)]
        faces = [f[::-1] for f in faces]
        uv = np.stack([np.repeat(np.linspace(0, round(3 * uk), nt + 1)[:, None], ns, 1),
                       0.98 - 0.62 * L / L.max()], -1)
        n = vertex_normals(Q.reshape(-1, 3), faces, weld=[(j, nt * ns + j) for j in range(ns)]
                           + [(0, i * ns) for i in range(nt + 1)])
        self.add(role, Q.reshape(-1, 3), n, uv.reshape(-1, 2), faces)

    def comb(self, root, direction, length, n=10, lift=(0.015, 0.05), gravity=0.0, wave=0.0, waves=1.5, hold=0.0,
             avoid=True):
        """A path from `root` (a point; it is put on the scalp) flowing `length` studs. `direction` = a vector, or a
        function (p, t) -> vector; it is laid into the head's surface while the path is near it. `lift` = the height
        over the scalp at the root and at the tip (or a function of t): it must exceed the cap's thickness there, or the
        lock drowns in the cap; `gravity` 0..1 pulls the free end down;
        `wave` = side waves (studs); `hold` 0..1 keeps the path on the head (1 = never leaves it)."""
        sub = 5
        p = HEAD.snap(np.asarray(root, float)[None])[0]
        N = HEAD.normal(p[None], 0.03)[0]
        lf = lift if callable(lift) else (lambda t: lift[0] + (lift[1] - lift[0]) * t)
        p = p + N * lf(0.0)
        out = [p]
        step = length / ((n - 1) * sub)
        phase = self.rand(0, 6.28)
        vel = None
        for i in range((n - 1) * sub):
            t = i / ((n - 1) * sub)
            d = np.asarray(direction(p, t) if callable(direction) else direction, float)
            d = unit(d + V(0, 0, -1) * gravity * t * 2)
            dist, N = GRID.at(GRID.head, p)
            N = unit(N)
            near = max(hold, 1 - smooth((dist - lf(t) - 0.02) / 0.10)) if avoid else 0
            into = float(d @ N)
            if near > 0 and (hold > 0 or into < 0):
                d = unit(d - N * into * near)
            vel = d if vel is None else unit(vel * 0.6 + d * 0.4)
            p = p + vel * step
            if wave:
                side = unit(np.cross(vel, N))
                p = p + side * wave * math.cos(t * waves * 6.283 + phase) * step * 6
            if avoid:
                for _ in range(3):
                    sd, gr = GRID.at(GRID.solid, p)
                    lim = lf(t)
                    if sd >= lim:
                        break
                    p = p + unit(gr) * (lim - sd)
            if (i + 1) % sub == 0:
                out.append(p.copy())
        return np.array(out)

    def lock(self, path, width, thick=0.035, tip=0.12, root=0.7, belly=0.35, role="hair", up=None, twist=0.0, prof=5,
             flat=0.25, v=(0.97, 0.03), bend=0.0):
        """A lens-shaped tapered lock along `path`: `width` studs at its belly (at `belly` of the length), `root` and
        `tip` = the ends' widths against it, `thick` its height, `up` = which way its back looks (default: away from
        the head), `twist` turns it round its path (turns), `flat` the underside's depth against the top's."""
        P = np.asarray(path, float)
        n = len(P)
        t = np.linspace(0, 1, n)
        T = unit(np.gradient(P, axis=0))
        if up is None:
            far = unit(P - V(0, -0.03, 0.02) * 1.0)
            near = HEAD.normal(P, 0.05)
            w = 1 - smooth(HEAD.sdf(P) / 0.35)[:, None]
            U = unit(near * w + unit(far * V(1, 1, 0.15)) * (1 - w))
        else:
            U = np.broadcast_to(np.asarray(up, float), P.shape)
        U = unit(U - T * np.sum(U * T, -1, keepdims=True))
        S = np.cross(T, U)
        if twist or bend:
            a = (t * twist * 2 * math.pi + bend)[:, None]
            U, S = U * np.cos(a) + S * np.sin(a), S * np.cos(a) - U * np.sin(a)
        w = np.where(t < belly, root + (1 - root) * smooth(t / belly),
                     tip + (1 - tip) * (1 - smooth((t - belly) / (1 - belly)) ** 1.15)) * width / 2
        h = thick * np.sqrt(np.clip(w / (width / 2), 0, 1))
        c = np.linspace(-1, 1, prof)
        ring_x = np.concatenate([c, [0.0]])
        ring_y = np.concatenate([np.sqrt(np.clip(1 - np.abs(c) ** 2.2, 0, 1)), [-flat]])
        m = len(ring_x)
        Q = P[:, None] + S[:, None] * (ring_x[None, :, None] * w[:, None, None]) \
            + U[:, None] * (ring_y[None, :, None] * h[:, None, None])
        u0 = self.rand(0, 1)
        us = np.concatenate([(c + 1) / 2, [0.5]]) * max(width, 0.03) / 0.42
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
        L /= L[-1]
        uv = np.stack([np.broadcast_to(u0 + us, (n, m)), np.repeat((v[0] + (v[1] - v[0]) * L)[:, None], m, 1)], -1)
        V_, uv = Q.reshape(-1, 3), uv.reshape(-1, 2)
        faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m)
                 for i in range(n - 1) for j in range(m)]
        tipi = len(V_)
        V_ = np.vstack([V_, P[-1] + T[-1] * w[-1] * 1.2])
        uv = np.vstack([uv, [u0 + us[m // 2], v[1]]])
        faces += [((n - 1) * m + j, tipi, (n - 1) * m + (j + 1) % m) for j in range(m)]
        self.closed(role, V_, uv, faces)

    def closed(self, role, v, uv, faces):
        """Adds a (nearly) closed piece, its faces turned outward."""
        c = v.mean(0)
        vol = 0.0
        for f in faces:
            a = v[f[0]] - c
            for i in range(1, len(f) - 1):
                vol += a @ np.cross(v[f[i]] - c, v[f[i + 1]] - c)
        if vol < 0:
            faces = [f[::-1] for f in faces]
        self.add(role, v, vertex_normals(v, faces), uv, faces)

    def braid(self, path, width, thick=None, turns=None, role="hair", tip=0.45, end=True, tie="leather"):
        """A braid along a path: three strands crossing, a tie and a tuft at the end."""
        P = np.asarray(path, float)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
        turns = turns or L[-1] / (width * 2.1)
        n = max(int(turns * 7), 8)
        s = np.linspace(0, L[-1], n)
        C = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], -1)
        T = unit(np.gradient(C, axis=0))
        far = unit((C - V(0, -0.05, 0)) * V(1, 1, 0.2))
        U = unit(far - T * np.sum(far * T, -1, keepdims=True))
        S = np.cross(T, U)
        t = np.linspace(0, 1, n)
        w = width / 2 * (1 - (1 - tip) * smooth((t - 0.35) / 0.65))
        th = (thick or width * 0.42)
        for q in range(3):
            a = 2 * math.pi * (t * turns + q / 3)
            path_q = C + S * (np.sin(a) * w * 0.62)[:, None] + U * (np.sin(2 * a) * w * 0.32)[:, None]
            self.lock(path_q, width * 0.60, th, tip=tip, root=0.9, belly=0.3, role=role, up=None, flat=0.8)
        if end:
            tail = C[-1] + T[-1] * np.linspace(-0.01, width * 1.3, 5)[:, None]
            self.lock(tail, width * 0.85, th * 0.9, tip=0.15, root=0.5, belly=0.45, role=role, flat=0.9)
            self.ring(C[-1], T[-1], width * tip * 0.62, width * 0.22, tie)

    def ring(self, c, axis, radius, height, role="leather", n=10):
        """A short tube round an axis: a tie, a bead, a clasp."""
        a = unit(np.asarray(axis, float))
        s = unit(np.cross(a, V(0.3, 0.9, 0.2)))
        u = np.cross(a, s)
        th = np.linspace(0, 2 * math.pi, n, endpoint=False)
        prof = [(-0.5, 0.55), (-0.42, 1.0), (0.42, 1.0), (0.5, 0.55)]
        v = np.concatenate([c + a * (h * height) + (np.cos(th)[:, None] * s + np.sin(th)[:, None] * u) * radius * r
                            for h, r in prof])
        faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
                 for j in range(len(prof) - 1) for i in range(n)]
        uv = np.stack([np.tile(th / 6.283, len(prof)), np.repeat(np.linspace(0.4, 0.6, len(prof)), n)], -1)
        self.closed(role, v, uv, faces)

    # -------------------------------------------------------------------------------------------------------------

    def meshes(self):
        return {r: (np.concatenate(p[0]), np.concatenate(p[1]), np.concatenate(p[2]), p[3])
                for r, p in self.parts.items()}

    def report(self):
        tri = sum(len(f) - 2 for p in self.parts.values() for f in p[3])
        v = np.concatenate([np.concatenate(p[0]) for p in self.parts.values()])
        eyes = [HEAD.eye_centre(s) for s in (1, -1)]
        over = sum(int(np.sum((np.abs(v[:, 0] - x) < 0.105) & (np.abs(v[:, 2] - z) < 0.070) & (v[:, 1] > 0.3)))
                   for x, z in eyes)
        return {"trojkaty": tri, "nad_oczami": over, "wierzch": round(float(v[:, 2].max()), 3),
                "min": np.round(v.min(0), 2).tolist(), "max": np.round(v.max(0), 2).tolist(),
                "poza_glowa_1_2": round(float(np.abs(v[v[:, 2] > 0.1][:, :2]).max(initial=0.0) - 0.6), 3),
                "w_glowie": int(np.sum(HEAD.sdf(v) < -0.06)), "w_barkach": int(np.sum(torso(v) < -0.03))}


def vertex_normals(v, faces, weld=()):
    n = np.zeros_like(v)
    for f in faces:
        a = np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])
        if len(f) == 4:
            a = a + np.cross(v[f[2]] - v[f[0]], v[f[3]] - v[f[0]])
        for i in f:
            n[i] += a
    if len(weld):
        par = {}
        for a, b in weld:
            par.setdefault(a, []).append(b)
        for a, bs in par.items():
            s = n[a] + sum(n[b] for b in bs if b != a)
            for i in [a] + bs:
                n[i] = s
    return unit(n)


_strands = {}


def strands(w=512, h=1024, seed=5):
    """(colour RGBA, normal RGB): the shared strand texture, tiling across. v = 1 the roots, 0 the tips."""
    if seed in _strands:
        return _strands[seed]
    rng = np.random.default_rng(seed)
    u = np.arange(w) / w
    vv = 1 - (np.arange(h) + 0.5) / h
    hgt = np.zeros((h, w))
    # the strands' widths differ: the across axis runs unevenly (whole waves, so it still tiles)
    u = u + 0.042 * np.sin(6.283 * (2 * u + 0.13)) + 0.020 * np.sin(6.283 * (3 * u + 0.6)) + 0.009 * np.sin(6.283 * 7 * u)
    for k, amp in ((5, 1.0), (11, 0.9), (23, 0.6), (47, 0.30)):
        for _ in range(3):
            ph, f2, a2 = rng.uniform(0, 6.28), rng.integers(1, 4), rng.uniform(0.15, 0.6)
            sway = a2 * np.sin(vv * 6.28 * f2 * 0.5 + rng.uniform(0, 6.28))
            env = 0.6 + 0.4 * np.sin(vv * 6.28 * rng.uniform(0.6, 1.8) + rng.uniform(0, 6.28))
            hgt += amp / 3 * np.sin(2 * math.pi * k * u[None] + ph + sway[:, None]) * env[:, None]
    hgt = hgt / hgt.std()
    dark = smooth((-hgt - 0.15) / 1.6)
    light = smooth((hgt - 0.35) / 1.7)
    root = smooth((vv - 0.62) / 0.38)[:, None]
    tip = smooth((0.45 - vv) / 0.45)[:, None]
    ad = np.clip(0.33 * dark + 0.36 * root * (0.6 + 0.4 * dark), 0, 0.85)
    al = np.clip((0.09 + 0.10 * tip) * light + 0.06 * tip, 0, 0.6) * (1 - 0.6 * root)
    dc, lc = np.array([18, 10, 12]) / 255, np.array([236, 200, 158]) / 255
    a = 1 - (1 - ad) * (1 - al)
    rgb = (lc * al[..., None] + dc * (ad * (1 - al))[..., None]) / np.maximum(a, 1e-6)[..., None]
    col = Image.fromarray((np.dstack([rgb, a]) * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA")
    H = np.asarray(Image.fromarray(((hgt * 0.13 + 0.5).clip(0, 1) * 255).astype(np.uint8))
                   .filter(ImageFilter.GaussianBlur(0.8)), float) / 255
    gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 2.4
    gy = np.gradient(H, axis=0) * 1.0
    nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    nor = Image.fromarray((np.dstack([-gx * nz, gy * nz, nz]) * 127.5 + 127.5).clip(0, 255).astype(np.uint8), "RGB")
    _strands[seed] = (col, nor)
    return _strands[seed]


ROLE_COLORS = {"gold": "#C9A45C", "silver": "#B8BEC6", "leather": "#3A2A1E", "cloth": "#6E2E22", "gem": "#4A8FE7",
               "quill": "#E8E0CC", "tip": "#4A3A2A", "lens": "#E8F0F4"}


def shade(hex_, k):
    """Data/FaceKit.ROLES: hairdark = 30% to black, hairlight = 15% to white."""
    c = [int(hex_[i:i + 2], 16) for i in (1, 3, 5)]
    c = [round(x + (255 - x) * k) if k > 0 else round(x * (1 + k)) for x in c]
    return "#%02X%02X%02X" % tuple(c)


def to_blender(kit, name, hair="#5A3A24"):
    """The kit's meshes as objects with their materials: {role: object}."""
    import scena
    col, nor = strands()
    out = {}
    for role, (v, n, uv, f) in kit.meshes().items():
        ob = scena.mesh(f"{name}-{role}", v, f, n, uv)
        if role.startswith("hair"):
            c = {"hair": hair, "hairdark": shade(hair, -0.3), "hairlight": shade(hair, 0.15)}[role]
            m = scena.material(f"{name}-{role}", c, col, nor, rough=0.70)
        else:
            m = scena.material(f"{name}-{role}", ROLE_COLORS[role], rough=0.4 if role in ("gold", "silver") else 0.8,
                               metal=1.0 if role in ("gold", "silver") else 0.0, alpha=0.45 if role == "lens" else 1.0)
        out[role] = scena.wear(ob, m)
    return out
