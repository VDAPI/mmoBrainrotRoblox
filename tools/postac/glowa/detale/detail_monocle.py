"""detail_monocle: a scholar mage's eyeglass over the character's left eye (-X, as Data/FaceParts): a gold rim with a
fluted edge that stands on two feet, one on the brow bone under the brow and one on the cheek; a slotted screw closes it
at the temple, a cut sapphire hangs under the screw, and a chain of real links falls over the cheek to a wire hooked
behind the ear.

Built over the right eye and mirrored at the end. The rim's plane lies over the highest of the eight skins (moved as the
game moves it), the feet reach under the lowest."""

import functools
import math

import dopasowanie
import numpy as np
import rzezba as rz
import twarze
from scipy.interpolate import CubicSpline
from wlosy import HEAD, Kit, V, unit, vertex_normals

SKINS = [(rz.Sculpt(shape), dopasowanie.fit(face, True)[0]["brow"]) for face, (shape, _) in twarze.MEN.items()]
FWD = V(0, 1.0, 0)
MID = (0.211, 0.013)  # the glass's middle from the front (x, z): all lids inside, the brows' lower edges outside
GLASS, RIM = 0.134, 0.151  # radii: the glass, the rim's outer edge
SCREW = 101.0  # where the screw sits (deg, clockwise from the top, 90 = the temple)
LINK, GAUGE = 0.058, 0.0064  # a link's length and its wire's radius


def skins(P, D):
    """How far along D (unit, from P near the skin) each face's skin lies: (lowest, highest) over the eight faces."""
    P = np.asarray(P, float)
    D = np.broadcast_to(D, P.shape)
    out = []
    for s, (_, fwd, up) in SKINS:
        t = np.zeros(P.shape[:-1])
        for _ in range(14):
            t -= 0.9 * s.sdf(P + D * t[..., None] + V(0, fwd, up))
        out.append(np.clip(t, -0.08, 0.08))
    return np.min(out, 0), np.max(out, 0)


@functools.lru_cache(1)
def plane():
    """(centre, right, up, out) of the rim: the closest plane that clears every skin round it and every eye."""
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    x, z, need = [], [], []
    for r, gap in ((RIM, 0.013), (GLASS, 0.013), (0.06, 0.004), (0.0, 0.004)):
        X, Z = MID[0] + r * np.sin(a), MID[1] + r * np.cos(a)
        P = HEAD.front(X, Z)
        x, z, need = np.append(x, X), np.append(z, Z), np.append(need, P[:, 1] + skins(P, FWD)[1] + gap)
    best = None
    for sx in np.linspace(-0.42, 0, 29):
        for sz in np.linspace(-0.12, 0.12, 13):
            y0 = (need - sx * (x - MID[0]) - sz * (z - MID[1])).max()
            if best is None or y0 < best[0]:
                best = (y0, sx, sz)
    y0, sx, sz = best
    N = unit(V(-sx, 1, -sz))
    R = unit(np.cross(N, V(0, 0, 1)))
    return V(MID[0], y0, MID[1]), R, np.cross(R, N), N


def on_rim(deg, r, h=0.0):
    C, R, U, N = plane()
    a = np.radians(np.asarray(deg, float))[..., None]
    return C + (R * np.sin(a) + U * np.cos(a)) * np.asarray(r, float)[..., None] + N * np.asarray(h, float)[..., None]


def faceted(k, role, v, faces, middle=None):
    """Every face with its own normal, turned away from `middle`: a cut, hard-edged piece."""
    v = np.asarray(v, float)
    c = v.mean(0) if middle is None else middle
    for f in faces:
        p = v[list(f)]
        n = unit(np.cross(p[1] - p[0], p[2] - p[0]))
        if n @ (p.mean(0) - c) < 0:
            p, n = p[::-1], -n
        k.add(role, p, np.repeat(n[None], len(p), 0), np.full((len(p), 2), 0.5), [tuple(range(len(p)))])


def sheet(k, role, rows, out, closed=False):
    """Rows of points joined to a smooth surface, its front along `out` at the first face."""
    m, n = len(rows), len(rows[0])
    v = np.concatenate(rows)
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
         for j in range(m - 1) for i in range(n if closed else n - 1)]
    p = v[list(f[0])]
    if np.cross(p[1] - p[0], p[2] - p[0]) @ out < 0:
        f = [q[::-1] for q in f]
    k.add(role, v, vertex_normals(v, f), np.full((len(v), 2), 0.5), f)


def rim(k, n=44):
    """The rim: a fluted outside, a crest, a smooth slope down to the glass."""
    d = np.arange(n) * 360 / n
    flute = np.where(np.arange(n) % 2, 0.0038, -0.0036)
    N = plane()[3]
    side = on_rim(0, 1.0) - on_rim(0, 0.0)
    sheet(k, "gold", [on_rim(d, RIM - 0.006 + flute, -0.013), on_rim(d, RIM + flute, 0.006),
                      on_rim(d, RIM - 0.0075 + flute * 0.8, 0.0145)], side, True)
    d = np.arange(n // 2) * 720 / n
    sheet(k, "gold", [on_rim(d, RIM - 0.0075 + 0 * d, 0.0145), on_rim(d, GLASS - 0.001 + 0 * d, 0.0045),
                      on_rim(d, GLASS + 0 * d, -0.012)], N - side * 0.5, True)


def bulge(r):
    return 0.006 + 0.020 * (1 - (np.asarray(r, float) / GLASS) ** 2)


def glass(k, n=24):
    """The glass, a shallow dome. Its middle is left clear (the lens role is a milky pane that would grey the eye): what
    you see of it is the ground edge all round, and the light it throws back, a sickle and a short stroke."""
    N = plane()[3]
    d = np.arange(n) * 360 / n
    sheet(k, "lens", [on_rim(d, r + 0 * d, bulge(r) + 0 * d) for r in (GLASS, GLASS * 0.90)], N, True)
    for a, b, r, w, m in ((-80, -14, 0.103, 0.038, 9), (118, 150, 0.105, 0.016, 5)):
        t = np.linspace(0, 1, m)
        half = w / 2 * np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) + 0.0004
        q = a + (b - a) * t
        lo, hi = r - half * 1.6, r + half * 0.4
        sheet(k, "lens", [on_rim(q, lo, bulge(lo) + 0.002), on_rim(q, hi, bulge(hi) + 0.002)], N)


def foot(k, a, b, n=4):
    """A curved foot under the rim from a to b (deg): it leaves the rim and ends in the skin with a small flare."""
    d = np.linspace(a, b, n)
    t = np.abs(np.linspace(-1, 1, n))
    N = plane()[3]
    side = unit(on_rim(d[0], 1.0) - on_rim(d[0], 0.0))
    top = on_rim(d, RIM - 0.004 + 0 * d, -0.006)
    P = on_rim(d, RIM + 0.004 + 0 * d, -0.02)
    lo, _ = skins(P, FWD)
    low = P + FWD * (lo - 0.010 + 0.004 * t ** 3)[:, None]
    inner = low - (on_rim(d, 1.0 + 0 * d) - on_rim(d, 0.0 * d)) * 0.016
    sheet(k, "gold", [top, top * 0.45 + low * 0.55 - (on_rim(d, 1.0 + 0 * d) - on_rim(d, 0.0 * d)) * 0.003, low], side)
    sheet(k, "gold", [on_rim(d, RIM - 0.016 + 0 * d, -0.006), inner], -side)
    for i in (0, -1):
        o = unit(on_rim(d[i], 1.0) - on_rim(d[i - 1 if i else 1], 1.0))
        sheet(k, "gold", [np.array([top[i], on_rim(d[i], RIM - 0.016, -0.006)]), np.array([low[i], inner[i]])], o)
    return N


def loop(k, c, along, across, length, width, r, n=8, role="gold"):
    """A closed oval of wire (a link, an eyelet): `length` over `along`, `width` over `across`, three-sided."""
    a = 2 * math.pi * (np.arange(n) + 0.5) / n
    e = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.85 * (length / 2 - r), np.sin(a) * (width / 2 - r)], -1)
    P = c + along * e[:, :1] + across * e[:, 1:]
    T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    B = unit(np.cross(along, across))
    O = np.cross(T, B)
    s = 2 * math.pi * np.arange(3) / 3
    Q = P[:, None] + (O[:, None] * np.cos(s)[None, :, None] + B * np.sin(s)[None, :, None]) * r
    v = Q.reshape(-1, 3)
    f = [(i * 3 + j, i * 3 + (j + 1) % 3, (i + 1) % n * 3 + (j + 1) % 3, (i + 1) % n * 3 + j)
         for i in range(n) for j in range(3)]
    k.closed(role, v, np.full((len(v), 2), 0.5), f)


def wire(k, P, r, sides=4):
    """A round wire along P with closed ends."""
    T = unit(np.gradient(P, axis=0))
    A = unit(np.cross(T, V(1, 0.05, 0.1)))
    B = np.cross(T, A)
    s = 2 * math.pi * np.arange(sides) / sides
    r = np.broadcast_to(r, (len(P),))
    Q = P[:, None] + (A[:, None] * np.cos(s)[None, :, None] + B[:, None] * np.sin(s)[None, :, None]) * r[:, None, None]
    v = np.concatenate([Q.reshape(-1, 3), [P[0] - T[0] * r[0], P[-1] + T[-1] * r[-1]]])
    m = len(P)
    f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j)
         for i in range(m - 1) for j in range(sides)]
    f += [((j + 1) % sides, j, m * sides) for j in range(sides)]
    f += [((m - 1) * sides + j, (m - 1) * sides + (j + 1) % sides, m * sides + 1) for j in range(sides)]
    k.closed("gold", v, np.full((len(v), 2), 0.5), f)


def screw(k):
    """The barrel on the rim's edge and the screw's head on it, split by its slot. Returns the barrel's middle."""
    N = plane()[3]
    c = on_rim(SCREW, RIM + 0.012, 0.0)
    X = unit(on_rim(SCREW, 1.0) - on_rim(SCREW, 0.0))
    Y = np.cross(N, X)
    n = 10
    a = 2 * math.pi * np.arange(n) / n
    ring = X * np.cos(a)[:, None] + Y * np.sin(a)[:, None]
    v = np.concatenate([c + ring * 0.0200 - N * 0.018, c + ring * 0.0215 + N * 0.011, c + ring * 0.0160 + N * 0.0155])
    faceted(k, "gold", v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
                           for j in range(2) for i in range(n)] + [tuple(range(2 * n, 3 * n))])
    slot = math.radians(35)
    for s in (0, math.pi):
        b = np.linspace(0.30, math.pi - 0.30, 5) + s + slot
        e = X * np.cos(b)[:, None] + Y * np.sin(b)[:, None]
        v = np.concatenate([c + e * 0.0140 + N * 0.014, c + e * 0.0125 + N * 0.0235])
        faceted(k, "gold", v, [(i, i + 1, 6 + i, 5 + i) for i in range(4)] + [(4, 0, 5, 9), (5, 6, 7, 8, 9)])
    return c


def drop(k, top, size=0.034):
    """The cut sapphire in its cap, hanging from `top`."""
    n = 6
    a = 2 * math.pi * np.arange(n) / n
    ring = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    Z = V(0, 0, 1)
    v = np.concatenate([top - Z * 0.018 + ring * size * 0.30, top - Z * 0.040 + ring * size * 0.52, [top - Z * 0.088]])
    faceted(k, "gem", v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)])
    v = np.concatenate([top - Z * 0.024 + ring * size * 0.44, [top + Z * 0.002]])
    faceted(k, "gold", v, [(i, (i + 1) % n, n) for i in range(n)])


def hook():
    """The wire round the ear's root: from before its top, over it, down behind it, out under the lobe."""
    p = np.array([(0.500, 0.058, 0.070), (0.500, 0.030, 0.118), (0.503, -0.040, 0.142), (0.506, -0.112, 0.108),
                  (0.505, -0.146, 0.020), (0.502, -0.138, -0.080), (0.500, -0.092, -0.152), (0.500, -0.040, -0.172)])
    return CubicSpline(np.arange(len(p)), p)(np.linspace(0, len(p) - 1, 12))


def chain(k, start, end):
    """Links over the cheek from the screw to the hook, each turned a quarter against the last."""
    way = [start, HEAD.front(0.388, -0.105), HEAD.front(0.415, -0.165)]
    way += [HEAD.shoot(V(0, 0, z)[None], V(math.sin(math.radians(a)), math.cos(math.radians(a)), 0)[None])[0]
            for a, z in ((72, -0.212), (84, -0.210))] + [end]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=-1))])
    P = CubicSpline(s, np.array(way))(np.linspace(0, s[-1], 60))
    N = HEAD.normal(P, 0.05)
    hi = skins(P, N)[1]
    free = np.minimum(np.linspace(0, 1, 60), np.linspace(1, 0, 60)) < 0.10  # the ends keep their own height
    P = P + N * np.where(free, np.maximum(hi + 0.012, 0), hi + 0.011)[:, None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    pitch = LINK - 4.2 * GAUGE + 0.004
    m = round(L[-1] / pitch)
    at = (np.arange(m) + 0.5) / m * L[-1]
    C = np.stack([np.interp(at, L, P[:, i]) for i in range(3)], -1)
    T = unit(np.stack([np.interp(np.minimum(at + 0.01, L[-1]), L, P[:, i]) - np.interp(at - 0.01, L, P[:, i])
                       for i in range(3)], -1))
    N = HEAD.normal(C, 0.05)
    for i in range(m):
        n = unit(N[i] - T[i] * (N[i] @ T[i]))
        b = np.cross(T[i], n)
        a = math.radians(24 if i % 2 else -58)
        loop(k, C[i], T[i], b * math.cos(a) + n * math.sin(a), LINK, 0.034, GAUGE, 6)
    return m


def mirror(k):
    for p in k.parts.values():
        p[0] = [v * [-1, 1, 1] for v in p[0]]
        p[1] = [n * [-1, 1, 1] for n in p[1]]
        p[3] = [f[::-1] for f in p[3]]
    return k


def build():
    k = Kit(1)
    N = plane()[3]
    rim(k)
    glass(k)
    foot(k, 12, 36)
    foot(k, 160, 186)
    c = screw(k)
    X = unit(on_rim(SCREW, 1.0) - on_rim(SCREW, 0.0))
    eye = c + X * 0.030 - N * 0.004
    loop(k, eye, X, unit(np.cross(N, X)), 0.034, 0.032, GAUGE, 6)
    drop(k, on_rim(SCREW + 9, RIM + 0.020, 0.004) - V(0, 0, 0.006))
    h = hook()
    wire(k, h, 0.0090, 3)
    chain(k, eye + X * 0.010 - V(0, 0, 0.012), h[-1])
    return mirror(k)


def check():
    """Per face: the lids inside the glass, the glass over the eye, the rim over the skin, the feet and chain."""
    C, R, U, N = plane()
    out = {}
    a = np.linspace(0, 360, 60)
    for name, (shape, _) in twarze.MEN.items():
        s = rz.Sculpt(shape)
        _, fwd, up = dopasowanie.fit(name)[0]["brow"]
        m = V(0, fwd, up)
        x, hi, lo = s.lids(np.linspace(0, 1, 30))
        E = np.concatenate([s.front(x, hi), s.front(x, lo)]) - m - C
        r = np.hypot(E @ R, E @ U)
        G = np.concatenate([on_rim(a, GLASS * q + 0 * a, bulge(GLASS * q) + 0 * a) for q in (0, .3, .6, .9)]) + m
        rm = np.concatenate([on_rim(a, RIM + 0 * a, -0.013), on_rim(a, GLASS + 0 * a, -0.012)]) + m
        brow = []
        for b in rz.BROWS:
            B = rz.brow_strip(s, b, 1)[0] - m - C
            d = B @ N
            q = np.hypot(B @ R, B @ U)
            brow.append(round(float((q - RIM - 0.0042)[d > -0.013].min(initial=9)), 3))
        out[name] = dict(oko=round(float(GLASS - r.max()), 3), szklo=round(float(s.sdf(G).min()), 3),
                         oprawa=round(float(s.sdf(rm).min()), 3), brwi=brow)
    return out


if __name__ == "__main__":
    print("plaszczyzna", *[np.round(v, 3) for v in plane()])
    print(build().report())
    for row in check().items():
        print(*row)
