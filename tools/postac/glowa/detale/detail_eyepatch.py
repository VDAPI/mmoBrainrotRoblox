"""detail_eyepatch: a leather patch over the character's right eye (+X, as Data/FaceParts), with a piped and stitched
edge, silver rivets and an embossed silver pole star. One strap leaves its inner corner between the brows, runs over the
other brow and right round the head, comes back under the right ear and ends on the cheek with a buckle; a second one goes
from the outer corner over the ear and meets the first behind the head, under a riveted leather disc.

Over the scalp the straps lie just above the thinnest hair there is (hair_warrior's shaved sides): whole on a bald or
shaved head, under the locks of every full hairstyle.

Everything sits on the skins of all eight faces at once (moved as the game moves it): the outside lies over the highest
of them, the skirts reach under the lowest."""

import functools
import math

import dopasowanie
import numpy as np
import rzezba as rz
import twarze
from fryzury.hair_warrior import LINE
from scipy.interpolate import CubicSpline
from wlosy import HEAD, Kit, V, smooth, unit, vertex_normals

SKINS = [(rz.Sculpt(shape), dopasowanie.fit(face, True)[0]["brow"]) for face, (shape, _) in twarze.MEN.items()]
UP = V(0, 1.0, 0)

# the flap's outline from the front (x, z), clockwise from the inner side: under the brow, clear of the nose
OUTLINE = [(0.068, 0.034), (0.076, 0.098), (0.130, 0.131), (0.215, 0.143), (0.300, 0.137), (0.350, 0.100),
           (0.358, 0.036), (0.326, -0.034), (0.246, -0.092), (0.160, -0.078), (0.098, -0.030)]
WIDTH = 0.046
SHAVED = 0.022  # hair_warrior's cap is 0.019 over the scalp


def skins(P, D):
    """How far along D (unit, from P near the skin) each face's skin lies: (lowest, highest) over the eight faces."""
    out = []
    for s, (_, fwd, up) in SKINS:
        t = np.zeros(P.shape[:-1])
        for _ in range(14):
            t -= 0.9 * s.sdf(P + D * t[..., None] + V(0, fwd, up))
        out.append(np.clip(t, -0.06, 0.06))
    return np.min(out, 0), np.max(out, 0)


def faceted(k, role, v, faces):
    """Every face with its own normal: a cut, hard-edged piece."""
    v = np.asarray(v, float)
    for f in faces:
        p = v[list(f)]
        n = unit(np.cross(p[1] - p[0], p[2] - p[0]))
        k.add(role, p, np.repeat(n[None], len(f), 0), np.full((len(f), 2), 0.5), [tuple(range(len(f)))])


def strap(k, front, n, w0=1.0):
    """A leather strap through points on the head: n sections, bevelled edges, skirts into the skin."""
    C = HEAD.snap(np.array(front, float))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=-1))])
    P = HEAD.snap(CubicSpline(L, C)(np.linspace(0, L[-1], n)))
    T = unit(np.gradient(P, axis=0))
    N = HEAD.normal(P, 0.06)
    N = unit(N - T * np.sum(N * T, -1, keepdims=True))
    S = np.cross(N, T)
    w = np.where(np.arange(n) < 6, WIDTH * w0, WIDTH)
    across = np.array([-0.5, -0.5, -0.36, 0.36, 0.5, 0.5])
    Q = P[:, None] + S[:, None] * (across[None] * w[:, None])[..., None]
    D = np.broadcast_to(N[:, None], Q.shape)
    lo, hi = skins(Q, D)
    lid = np.maximum(hi.max(1, keepdims=True) * 0.6 + hi * 0.4, hi) + 0.010
    # over shaved hair (it stays on the middle head when the patch moves with the brow): SHAVED plus the worst move
    move = np.max([-(D[..., 1] * fwd + D[..., 2] * up) for _, (_, fwd, up) in SKINS], 0)
    az = np.arctan2(P[:, 0], P[:, 1])
    scalp = smooth((P[:, 2] - LINE(az) + 0.05) / 0.05) * smooth((0.40 - P[:, 1]) / 0.08)
    lid = np.maximum(lid, lid + (SHAVED + move - lid) * scalp[:, None])
    crest = 0.007 - 0.003 * scalp
    h = np.stack([lo[:, 0] - 0.008, lid[:, 1], lid[:, 2] + crest, lid[:, 3] + crest, lid[:, 4], lo[:, 5] - 0.008], 1)
    Q = Q + D * h[..., None]
    m = len(across)
    faces = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    v = Q.reshape(-1, 3)
    if np.sum(np.cross(v[faces[2][1]] - v[faces[2][0]], v[faces[2][2]] - v[faces[2][0]]) * N[0]) < 0:
        faces = [f[::-1] for f in faces]
    k.add("leather", v, vertex_normals(v, faces), np.full((len(v), 2), 0.5), faces)
    return (Q[:, 2] + Q[:, 3]) / 2, N, T


def dome(k, c, n, r, h, role="silver", sides=8, foot=0.006):
    """A rivet: a flat collar's edge and a round head; its wall goes `foot` down."""
    a = unit(np.cross(n, V(0.2, 0.1, 1)))
    b = np.cross(n, a)
    th = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    ring = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
    v = np.concatenate([c - n * foot + ring * r, c + n * h * 0.45 + ring * r * 0.92, c + n * h * 0.9 + ring * r * 0.5,
                        [c + n * h]])
    f = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i)
         for j in range(2) for i in range(sides)]
    f += [(2 * sides + i, 2 * sides + (i + 1) % sides, 3 * sides) for i in range(sides)]
    k.closed(role, v, np.full((len(v), 2), 0.5), f)


class Flap:
    """The patch as a height over the front plane: a smooth base through the rim, domed over the eye."""

    def __init__(self, n=28):
        p = np.array(OUTLINE + OUTLINE[:1])
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=-1))])
        c = CubicSpline(L, p, bc_type="periodic")
        self.rim = lambda u: c(np.asarray(u) % 1.0 * L[-1])
        self.c = V(0.214, 0.030)
        self.n = n
        R = np.concatenate([self.scaled(r, np.linspace(0, 1, 48, endpoint=False)) for r in (1.0, 0.9)])
        P = HEAD.front(R[:, 0], R[:, 1])
        hi = P[:, 1] + skins(P, np.broadcast_to(UP, P.shape))[1]
        self.q = np.linalg.lstsq(self.basis(R), hi, rcond=None)[0]
        self.lift = max(0.0, float((hi - self.basis(R) @ self.q)[:48].max()) * 0.5)

    @staticmethod
    def basis(R):
        x, z = R[..., 0] - 0.2, R[..., 1]
        return np.stack([np.ones_like(x), x, z, x * x, x * z, z * z], -1)

    def scaled(self, r, u):
        return self.c + (self.rim(u) - self.c) * r

    def at(self, r, u, h=0.0):
        """The outside at `r` of the way to the rim, `h` over the leather."""
        R = self.scaled(np.asarray(r, float), u)
        y = self.basis(R) @ self.q + self.lift + 0.017 + 0.050 * (1 - np.clip(r, 0, 1) ** 2.1) + h
        return np.stack([R[..., 0], y, R[..., 1]], -1)

    def point(self, x, z, h=0.0):
        """The outside at (x, z), and its normal."""
        def y(x, z):
            d = V(x, z) - self.c
            u = np.linspace(0, 1, 721)
            e = self.rim(u) - self.c
            i = int(np.argmax((e @ d) / np.linalg.norm(e, axis=-1)))
            r = np.linalg.norm(d) / np.linalg.norm(e[i])
            return float(self.at(r, u[i])[1])
        n = unit(V(-(y(x + 0.004, z) - y(x - 0.004, z)) / 0.008, 1, -(y(x, z + 0.004) - y(x, z - 0.004)) / 0.008))
        return V(x, y(x, z), z) + n * h, n

    def build(self, k):
        n = self.n
        u = np.arange(n) / n
        # skirt, the piping's roll, the groove inside it, the dome
        rows = [self.at(1.0, u)]
        P = HEAD.front(rows[0][:, 0], rows[0][:, 2])
        lo = P[:, 1] + skins(P, np.broadcast_to(UP, P.shape))[0]
        rows[0][:, 1] = lo - 0.012
        rows += [self.at(r, u, h) for r, h in ((1.0, 0.003), (0.965, 0.015), (0.915, 0.013), (0.885, -0.003), (0.70, 0),
                                               (0.42, 0))]
        v = np.concatenate(rows + [self.at(0.0, np.zeros(1))])
        f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(len(rows) - 1) for i in range(n)]
        t = (len(rows) - 1) * n
        f += [(t + i, t + (i + 1) % n, len(v) - 1) for i in range(n)]
        k.closed("leather", v, np.full((len(v), 2), 0.5), f)

    def stitches(self, k, n=24, role="quill"):
        for i in range(n):
            a, b = self.at(0.80, np.array([(i + 0.24) / n, (i + 0.76) / n]))
            _, nn = self.point(a[0], a[2])
            s = unit(np.cross(nn, b - a)) * 0.0042
            m = (a + b) / 2 + nn * 0.0065
            v = [a - s - nn * 0.002, b - s - nn * 0.002, b + s - nn * 0.002, a + s - nn * 0.002, m]
            f = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
            k.closed(role, np.array(v), np.full((5, 2), 0.5), f)

    def star(self, k, cx, cz, big=0.066, small=0.036, waist=0.0165, role="silver"):
        """The pole star: four long points and four short ones, each cut to a ridge."""
        ring = []
        for i in range(16):
            a = i * math.pi / 8
            r = waist * 1.25 if i % 2 else (big if i % 4 == 0 else small)
            if i % 8 == 4:
                r *= 0.86
            ring.append(self.point(cx + math.sin(a) * r, cz + math.cos(a) * r, -0.001 if i % 2 == 0 else 0.0005)[0])
        top, _ = self.point(cx, cz, 0.013)
        v = np.array(ring + [top])
        faceted(k, role, v, [(16, i, (i + 1) % 16) for i in range(16)])


def buckle(k, c, n, t, w=0.040, h=0.036, bar=0.0085):
    """A square silver frame across the strap with its prong."""
    s = np.cross(n, t)
    def frame(o, up):
        return [c + t * (x * (h - o)) + s * (y * (w - o)) + n * up for x, y in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    v = np.array(frame(0, -0.012) + frame(0, 0.006) + frame(bar * 0.5, 0.011) + frame(bar * 1.5, 0.006)
                 + frame(bar * 1.5, -0.006))
    f = [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(4) for i in range(4)]
    g = f[0]
    if np.cross(v[g[1]] - v[g[0]], v[g[2]] - v[g[0]]) @ (v[g[0]] + v[g[1]] - 2 * c) < 0:
        f = [q[::-1] for q in f]
    faceted(k, "silver", v, f)
    a, b = c - t * h + n * 0.012, c + t * h * 1.05 + n * 0.012
    p = np.array([a - s * 0.005, a + s * 0.005, b + s * 0.0035, b - s * 0.0035, (a + b) / 2 + n * 0.007])
    k.closed("silver", p, np.full((5, 2), 0.5), [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])


JOIN = (158, 0.055)  # where the straps meet: azimuth, height


def side(az, z):
    a = math.radians(az)
    return HEAD.shoot(V(0, 0, z)[None], V(math.sin(a), math.cos(a), 0)[None])[0]


def face(x, z):
    return HEAD.front(x, z)


@functools.lru_cache(1)
def _flap():
    return Flap()


def build():
    k = Kit(1)
    flap = _flap()
    flap.build(k)
    flap.stitches(k)
    flap.star(k, 0.212, 0.028)
    # over the other brow, round the back, under the right ear, up the cheek
    P, N, T = strap(k, [face(0.105, 0.085), face(0.050, 0.140), face(0.018, 0.187), face(-0.018, 0.232),
                        face(-0.080, 0.268), face(-0.200, 0.293), side(-52, 0.290), side(-80, 0.235),
                        side(-110, 0.185),
                        side(-145, 0.150), side(180, 0.110), side(*JOIN), side(138, -0.075), side(118, -0.200),
                        side(97, -0.218), side(80, -0.180), side(62, -0.110), face(0.300, -0.010)], 35, 0.86)
    i = int(np.argmin(np.linalg.norm(P - side(72, -0.150), axis=-1)))
    buckle(k, P[i], N[i], T[i])
    strap(k, [face(0.300, 0.080), side(52, 0.110), side(66, 0.150), side(88, 0.190), side(112, 0.165),
              side(140, 0.105), side(*JOIN)], 14)
    j = int(np.argmin(np.linalg.norm(P - side(*JOIN), axis=-1)))
    dome(k, P[j] + N[j] * 0.002, N[j], 0.043, 0.010, "leather", 10, 0.045)
    dome(k, P[j] + N[j] * 0.011, N[j], 0.017, 0.009)
    for x, z in ((0.102, 0.088), (0.318, 0.092), (0.300, -0.024)):
        dome(k, *flap.point(x, z, 0.002), 0.0155, 0.012)
    return k


def check():
    """Per face: the eye wholly under the flap, the gap over the lids, the leather against the nose."""
    f = _flap()
    rim = f.rim(np.linspace(0, 1, 400))
    out = {}
    for name, (shape, _) in twarze.MEN.items():
        s = rz.Sculpt(shape)
        _, fwd, up = dopasowanie.fit(name)[0]["brow"]
        x, hi, lo = s.lids(np.linspace(0, 1, 30))
        E = np.concatenate([np.stack([x, hi], -1), np.stack([x, lo], -1)]) - V(0, up)
        a, e = rim - f.c, E - f.c
        ang, r = np.arctan2(a[:, 1], a[:, 0]), np.linalg.norm(a, axis=-1)
        o = np.argsort(ang)
        inside = np.interp(np.arctan2(e[:, 1], e[:, 0]), ang[o], r[o], period=2 * math.pi) - np.linalg.norm(e, axis=-1)
        u = np.linspace(0, 1, 60)
        G = np.concatenate([f.at(q, u) for q in (0.0, 0.2, 0.4, 0.6, 0.8, 0.9)]) + V(0, fwd, up)
        out[name] = (fwd, up, "zapas oka", round(float(inside.min()), 3), "nad skora", round(float(s.sdf(G).min()), 3))
    return out


if __name__ == "__main__":
    for row in check().items():
        print(*row)
