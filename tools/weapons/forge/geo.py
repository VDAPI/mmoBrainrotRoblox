"""Shapes of the weapon forge (2026-12-25): every weapon is a sum of swept, turned, cut and sculpted pieces.

The frame is the game's Grip frame (docs/GRAFIKA.md 3.3), in studs: +Y towards the tip / head / top edge, +X the cutting
edge, a shield's face, a bow's back, a crossbow's top; Z the flat of a blade. The palm is the origin (off-hands: any
origin, the game centres them).

A Mesh keeps, for every face corner, the place on its chart in studs (`uv`: around / across, along) and `e` (0 on a
cutting edge or rim, 1 on the flat): the painters in mats.py read both, so wood grain runs along a haft and steel is
bright on its edge. Charts are packed into the theme's one atlas by build.py. Copies made with `copies`, `mirror` or
`ring` share the chart of the first, so repeated spikes and the two flats of a blade cost texture once.
"""
import itertools
import math
import random

import numpy as np
import mapbox_earcut
import shapely
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

_ids = itertools.count(1)
TAU = math.tau


def v3(*p):
    return np.array(p, float)


def unit(a):
    a = np.asarray(a, float)
    return a / max(1e-12, np.linalg.norm(a))


def rot(x=0, y=0, z=0):
    """Rotation matrix from degrees about X, then Y, then Z."""
    a, b, c = (math.radians(q) for q in (x, y, z))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def aim(d, up=(0, 0, 1)):
    """Matrix whose +Y is the direction d (and +Z near `up`)."""
    y = unit(d)
    x = np.cross(y, unit(up))
    if np.linalg.norm(x) < 1e-6:
        x = np.cross(y, (1, 0, 0))
    x = unit(x)
    return np.stack([x, y, np.cross(x, y)], 1)


class Mesh:
    def __init__(self):
        self.V = np.zeros((0, 3))
        self.F, self.UV, self.E = [], [], []  # per face: corner indices, corner uv, corner e
        self.M, self.C, self.T, self.S = [], [], [], []  # per face: material, chart, twin (chart painted elsewhere), smooth

    def add(self, verts, faces, uvs, es, mat, chart=None, twin=False, smooth=True):
        n = len(self.V)
        self.V = np.vstack([self.V, np.asarray(verts, float).reshape(-1, 3)])
        chart = chart if chart is not None else next(_ids)
        for f, uv, e in zip(faces, uvs, es):
            self.F.append(tuple(int(i) + n for i in f))
            self.UV.append([tuple(map(float, q)) for q in uv])
            self.E.append([float(q) for q in e])
            self.M.append(mat)
            self.C.append(chart)
            self.T.append(twin)
            self.S.append(smooth)
        return chart

    def __add__(self, o):
        return join(self, o)

    def copy(self, twin=True):
        m = Mesh()
        m.V = self.V.copy()
        m.F, m.UV, m.E = list(self.F), list(self.UV), list(self.E)
        m.M, m.C, m.S = list(self.M), list(self.C), list(self.S)
        m.T = [True] * len(self.F) if twin else list(self.T)
        return m

    # moves (in place, chainable)
    def move(self, x=0, y=0, z=0):
        self.V = self.V + v3(x, y, z)
        return self

    def turn(self, x=0, y=0, z=0, at=(0, 0, 0)):
        self.V = (self.V - v3(*at)) @ rot(x, y, z).T + v3(*at)
        return self

    def scale(self, x=1, y=None, z=None, at=(0, 0, 0)):
        s = v3(x, x if y is None else y, x if z is None else z)
        self.V = (self.V - v3(*at)) * s + v3(*at)
        if np.prod(s) < 0:
            self.flip()
        return self

    def flip(self):
        self.F = [f[::-1] for f in self.F]
        self.UV = [u[::-1] for u in self.UV]
        self.E = [e[::-1] for e in self.E]
        return self

    def point(self, d, at=(0, 0, 0), up=(0, 0, 1)):
        """Its +Y turned to the direction d, its origin put at `at`."""
        self.V = self.V @ aim(d, up).T + v3(*at)
        return self

    def warp(self, fn):
        """fn(V n x 3) -> V: bends, twists, dents."""
        self.V = np.asarray(fn(self.V.copy()), float)
        return self

    def rough(self, amp, size=0.25, seed=0):
        """Hand-made unevenness: every vertex moved by smooth noise of up to `amp` studs, lumps of about `size`."""
        r = np.random.default_rng(seed)
        k = r.normal(size=(6, 3)) * (TAU / size / 2.2)
        ph = r.uniform(0, TAU, (6, 3))
        d = np.stack([np.sin(self.V @ k[i:i + 1].T + ph[i]).mean(1) if False else np.sin(self.V @ k[i] + ph[i, 0])
                      for i in range(6)], 1)
        w = r.normal(size=(6, 3))
        self.V = self.V + (d @ w) / 6 * amp * 1.6
        return self

    def paint(self, mat, where=None):
        """Another material on all faces, or on those whose middle passes where(p)."""
        for i, f in enumerate(self.F):
            if where is None or where(self.V[list(f)].mean(0)):
                self.M[i] = mat
        return self

    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    def box(self):
        return self.V.min(0), self.V.max(0)


def join(*ms):
    out = Mesh()
    for m in ms:
        if m is None:
            continue
        if isinstance(m, (list, tuple)):
            m = join(*m)
        n = len(out.V)
        out.V = np.vstack([out.V, m.V])
        out.F += [tuple(i + n for i in f) for f in m.F]
        out.UV += m.UV
        out.E += m.E
        out.M += m.M
        out.C += m.C
        out.T += m.T
        out.S += m.S
    return out


def mirror(m, axis="x", at=0.0):
    """The mesh with its mirror image (which shares its charts)."""
    c = m.copy()
    i = "xyz".index(axis)
    c.V[:, i] = 2 * at - c.V[:, i]
    return join(m, c.flip())


def copies(m, places):
    """The mesh at every place: each a function (mesh) -> mesh, or a dict of `turn`, `scale`, `move`, applied in this order."""
    out = []
    for i, p in enumerate(places):
        c = m.copy(twin=i > 0)
        if callable(p):
            c = p(c) or c
        else:
            if "scale" in p:
                s = p["scale"]
                c.scale(*(s if isinstance(s, (tuple, list)) else (s,)))
            if "turn" in p:
                c.turn(*p["turn"])
            if "move" in p:
                c.move(*p["move"])
        out.append(c)
    return join(*out)


def ring(m, n, axis="y", at=(0, 0, 0), start=0.0, arc=360.0):
    """n copies turned about an axis through `at` (degrees; arc < 360 spreads them from start to start + arc)."""
    step = arc / n if arc >= 360 else arc / max(1, n - 1)
    out = []
    for i in range(n):
        a = start + i * step
        c = m.copy(twin=i > 0)
        c.turn(**{axis: a}, at=at)
        out.append(c)
    return join(*out)


# ------------------------------------------------------------------------------------------------ paths

def line(a, b, n=2):
    a, b = v3(*a), v3(*b)
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def arc(centre, r, a0, a1, n=8, plane="xy", squash=1.0):
    """Points of an arc, degrees, in a plane ("xy": 0 = +X, 90 = +Y)."""
    out = []
    i, j = "xyz".index(plane[0]), "xyz".index(plane[1])
    for k in range(n):
        a = math.radians(a0 + (a1 - a0) * k / (n - 1))
        p = v3(*centre)
        p[i] += r * math.cos(a)
        p[j] += r * squash * math.sin(a)
        out.append(p)
    return out


def curve(points, n=12, closed=False):
    """A smooth path (Catmull-Rom) through the points, n samples."""
    P = [v3(*(tuple(p) + (0,) * (3 - len(p)))) for p in points]
    m = len(P)
    segs = m if closed else m - 1
    out = []
    count = n if closed else n - 1
    for k in range(n):
        t = k / count * segs
        i = min(int(t), segs - 1)
        f = t - i
        if closed:
            a, b, c, d = P[(i - 1) % m], P[i % m], P[(i + 1) % m], P[(i + 2) % m]
        else:
            b, c = P[i], P[i + 1]
            a = P[i - 1] if i > 0 else 2 * b - c
            d = P[i + 2] if i + 2 < m else 2 * c - b
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return out


def spiral(y0, y1, r, turns, n=None, start=0.0, wobble=0.0, seed=0):
    """A helix about the Y axis; r = number or function of the share 0..1."""
    n = n or max(6, int(abs(turns) * 9))
    rng = random.Random(seed)
    out = []
    for k in range(n):
        t = k / (n - 1)
        a = math.radians(start) + TAU * turns * t
        q = r(t) if callable(r) else r
        q *= 1 + wobble * rng.uniform(-1, 1)
        out.append(v3(q * math.cos(a), y0 + (y1 - y0) * t, q * math.sin(a)))
    return out


# ------------------------------------------------------------------------------------------------ swept and turned

def shared(fn):
    """Decorator for a theme's small parts (grips, pommels, claws): the same call twice gives the same piece and paints it
    once, so the atlas keeps its room for what differs."""
    seen = {}

    def go(*a, **k):
        key = repr((a, sorted(k.items())))
        if key in seen:
            return seen[key].copy(twin=True)
        m = fn(*a, **k)
        seen[key] = m.copy(twin=False)
        seen[key].T = list(m.T)
        return m
    return go


def _at(x, i, n):
    if callable(x):
        return x(i / max(1, n - 1))
    if isinstance(x, (list, tuple, np.ndarray)):
        return float(np.interp(i / max(1, n - 1), np.linspace(0, 1, len(x)), x))
    return x


def sweep(path, r, mat, sides=8, flat=1.0, twist=0.0, up=None, closed=False, caps=(True, True), section=None,
          smooth=True, phase=0.0, e=1.0):
    """A tube along the path. r = radius: number, list along the path or function of the share 0..1 (0 = ends in a
    point). `flat` = thickness across `up` against the width (0.4 = a flat strap; number, list or function). `section` = closed list of (x, y) in
    units of r instead of a circle. twist in degrees over the whole length; `up` = the direction of the section's second
    axis at the start. e = 0..1 or function of the share (0 = painted as a bright worn edge)."""
    P = [np.asarray(p, float) for p in path]
    n = len(P)
    T = []
    for i in range(n):
        if closed:
            T.append(unit(P[(i + 1) % n] - P[(i - 1) % n]))
        else:
            T.append(unit(P[min(n - 1, i + 1)] - P[max(0, i - 1)]))
    ref = v3(*up) if up is not None else (v3(0, 0, 1) if abs(T[0][2]) < 0.9 else v3(1, 0, 0))
    N = []
    b = unit(ref - T[0] * np.dot(ref, T[0]))
    for i in range(n):
        if i:
            ax = np.cross(T[i - 1], T[i])
            s, c = np.linalg.norm(ax), float(np.dot(T[i - 1], T[i]))
            if s > 1e-9:
                ax = ax / s
                a = math.atan2(s, c)
                b = b * math.cos(a) + np.cross(ax, b) * math.sin(a) + ax * np.dot(ax, b) * (1 - math.cos(a))
            b = unit(b - T[i] * np.dot(b, T[i]))
        N.append(b)
    if section is None:
        section = [(math.cos(TAU * k / sides + math.radians(phase)), math.sin(TAU * k / sides + math.radians(phase)))
                   for k in range(sides)]
    m = len(section)
    girth = [0.0]
    for k in range(m):
        q, w = section[k], section[(k + 1) % m]
        girth.append(girth[-1] + math.hypot(w[0] - q[0], w[1] - q[1]))
    along = [0.0]
    for i in range(1, n + (1 if closed else 0)):
        along.append(along[-1] + math.hypot(np.linalg.norm(P[i % n] - P[i - 1]), _at(r, i % n, n) - _at(r, i - 1, n)))
    V, idx, R = [], [], []
    for i in range(n):
        q = _at(r, i, n)
        R.append(q)
        a = math.radians(twist) * i / max(1, n - 1)
        x0, z0 = np.cross(N[i], T[i]), N[i]
        x = x0 * math.cos(a) + z0 * math.sin(a)
        z = z0 * math.cos(a) - x0 * math.sin(a)
        if q < 1e-4 and not closed:
            idx.append([len(V)] * m)
            V.append(P[i])
        else:
            idx.append(list(range(len(V), len(V) + m)))
            f = _at(flat, i, n)
            V += [P[i] + x * s[0] * q + z * s[1] * q * f for s in section]
    rm = max(R)
    F, U, E = [], [], []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(m):
            l = (k + 1) % m
            q = [idx[i][k], idx[j][k], idx[j][l], idx[i][l]]
            uv = [(girth[k] * R[i], along[i]), (girth[k] * R[j], along[i + 1]), (girth[k + 1] * R[j], along[i + 1]),
                  (girth[k + 1] * R[i], along[i])]
            es = [_at(e, i, n), _at(e, j, n), _at(e, j, n), _at(e, i, n)]
            keep = [0]
            for c in range(1, 4):
                if q[c] not in [q[a] for a in keep]:
                    keep.append(c)
            if len(keep) >= 3:
                F.append([q[c] for c in keep])
                # centred, so a taper narrows evenly
                U.append([(uv[c][0] + girth[-1] * (rm - (R[i] if c in (0, 3) else R[j])) / 2, uv[c][1]) for c in keep])
                E.append([es[c] for c in keep])
    out = Mesh()
    out.add(V, F, U, E, mat, smooth=smooth)
    if not closed:
        for end, on in ((0, caps[0]), (n - 1, caps[1])):
            if on and R[end] >= 1e-4:
                f = _at(flat, end, n)
                face = idx[end] if end == 0 else idx[end][::-1]
                sec = section if end == 0 else section[::-1]
                c = out.add([V[q] for q in face], [list(range(m))], [[(s[0] * R[end], s[1] * R[end] * f) for s in sec]],
                            [[0.6] * m], mat, smooth=False)
    return out.outward()


def turned(profile, mat, sides=10, at=(0, 0, 0), axis=(0, 1, 0), flat=1.0, smooth=True, e=1.0, phase=0.0, section=None):
    """A turned piece: profile = [(radius, height), ...] along the axis from `at` (pommels, collars, orbs, sockets)."""
    prof = [(max(0.0, q), h) for q, h in profile]
    ax = unit(axis)
    path = [v3(*at) + ax * h for _, h in prof]
    # a flat step (same height) needs a hair of length to keep its direction
    for i in range(1, len(path)):
        if np.linalg.norm(path[i] - path[i - 1]) < 1e-5:
            path[i] = path[i] + ax * 1e-4
    m = sweep(path, 1.0, mat, sides=sides, caps=(False, False), flat=1.0, phase=phase, section=section)
    # radii along the profile (np.interp would blur them): rebuild with exact values
    rs = [q for q, _ in prof]
    n = len(rs)
    m = sweep(path, lambda t: rs[int(round(t * (n - 1)))], mat, sides=sides, flat=flat, phase=phase, smooth=smooth, e=e,
              section=section)
    return m


def ball(r, mat, at=(0, 0, 0), sides=12, rings=8, squash=1.0, **kw):
    return turned([(r * math.sin(math.pi * i / rings), -r * squash * math.cos(math.pi * i / rings)) for i in
                   range(rings + 1)], mat, sides=sides, at=at, **kw)


def torus(R, r, mat, at=(0, 0, 0), axis="y", n=14, sides=6, flat=1.0, squash=1.0):
    plane = {"y": "xz", "z": "xy", "x": "yz"}[axis]
    p = arc(at, R, 0, 360, n + 1, plane, squash)[:-1]
    up = {"y": (0, 1, 0), "z": (0, 0, 1), "x": (1, 0, 0)}[axis]
    return sweep(p, r, mat, sides=sides, closed=True, up=up, flat=flat)


@shared
def _band(r, h, mat, sides, bulge, flat, thick):
    q = r + thick
    return turned([(r * 0.9, 0), (q, h * 0.08), (q * (1 + bulge), h * 0.5), (q, h * 0.92), (r * 0.9, h)], mat, sides=sides, flat=flat, e=0.75)


def band(r, y, h, mat, sides=10, bulge=0.12, flat=1.0, thick=0.03):
    """A metal collar round a haft of radius r at height y (equal collars are painted once)."""
    return _band(r, h, mat, sides, bulge, flat, thick).move(0, y - h / 2, 0)


def horn(points, r, mat, sides=7, n=9, power=0.8, flat=1.0, root=1.0, up=None, e=None):
    """Claws, horns, fangs, thorns: a tube along a smooth curve through the points, from radius r to a point."""
    return sweep(curve(points, n), lambda t: 0 if t >= 0.999 else r * (root + (1 - root) * min(1, t * 5)) * (1 - t) ** power,
                 mat, sides=sides, flat=flat, up=up, e=e or (lambda t: 1 - 0.55 * t))


def spike(r, h, mat, sides=6, base=0.0, **kw):
    """A straight spike along +Y from the origin."""
    return turned([(r, -base), (r * 0.95, 0.0), (r * 0.42, h * 0.55), (0, h)], mat, sides=sides, e=0.7, **kw)


def ribbon(path, w, mat, t=0.018, side=(0, 0, 1), fray=0, seed=0):
    """Cloth, straps, feathers' vanes: a thin closed strip along the path, w = half width (number, list, function), `side` =
    the direction of its width. fray = the last `fray` share of it torn to a point on one side."""
    P = [np.asarray(p, float) for p in path]
    n = len(P)
    s = unit(side)
    L, Rr, nrm = [], [], []
    for i in range(n):
        d = unit(P[min(n - 1, i + 1)] - P[max(0, i - 1)])
        a = unit(s - d * np.dot(s, d))
        w1 = _at(w, i, n)
        L.append(P[i] - a * w1)
        Rr.append(P[i] + a * w1)
        nrm.append(np.cross(d, a))
    al = [0.0]
    for i in range(1, n):
        al.append(al[-1] + np.linalg.norm(P[i] - P[i - 1]))
    V = [p + q * t for p, q in zip(L, nrm)] + [p + q * t for p, q in zip(Rr, nrm)] + \
        [p - q * t for p, q in zip(L, nrm)] + [p - q * t for p, q in zip(Rr, nrm)]
    wm = max(_at(w, i, n) for i in range(n))
    out = Mesh()
    A, UA, EA, B, UB = [], [], [], [], []
    W = [_at(w, i, n) for i in range(n)]
    for i in range(n - 1):
        A.append([i, i + 1, n + i + 1, n + i])
        uv = [(wm - W[i], al[i]), (wm - W[i + 1], al[i + 1]), (wm + W[i + 1], al[i + 1]), (wm + W[i], al[i])]
        UA.append(uv)
        EA.append([0.5] * 4)
        B.append([2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1])
        UB.append([uv[0], uv[3], uv[2], uv[1]])
    c = out.add(V, A, UA, EA, mat)
    m = Mesh()
    m.add(V, B, UB, EA, mat, chart=c, twin=True)
    # sides
    S, US = [], []
    for i in range(n - 1):
        for a0, b0 in ((0, 2 * n), (3 * n, n)):
            S.append([a0 + i, b0 + i, b0 + i + 1, a0 + i + 1])
            u = 0 if a0 == 0 else 2 * wm
            US.append([(u, al[i]), (u, al[i]), (u, al[i + 1]), (u, al[i + 1])])
    S += [[0, n, 3 * n, 2 * n], [n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1]]
    US += [[(0, 0)] * 4, [(0, al[-1])] * 4]
    m.add(V, S, US, [[0.2] * 4] * len(S), mat, chart=c, twin=True)
    out = join(out, m)
    return out.weld().outward()


def strand(path, r, mat, sides=4):
    """A bow string, cord or wire."""
    return sweep(path, r, mat, sides=sides, caps=(False, False))


# ------------------------------------------------------------------------------------------------ blades and plates

def blade(stations, mat, edge=None, bevel=0.32, fuller=0.0, fuller_mat=None, single=False):
    """A forged blade along +Y. stations = [(y, x_left, x_right, half_thickness), ...] from the guard to the tip
    (x_left == x_right closes a point; jagged x values make notches). Two bevels run to sharp edges at x_left and x_right
    (single=True: only x_right is sharp, x_left is a flat back). bevel = the bevel's share of the half width. fuller = depth
    of a groove down the middle in shares of the thickness. `edge` = material of the bevels."""
    edge = edge or mat
    n = len(stations)
    cols = 7  # left edge, left bevel line, fuller left, middle, fuller right, right bevel line, right edge
    V, X = [], []
    for y, a, b, t in stations:
        w = b - a
        c = (a + b) / 2
        bl = 0.04 if single else bevel
        xs = [a, a + w / 2 * bl, c - w * 0.13, c, c + w * 0.13, b - w / 2 * bevel, b]
        zs = [t * 0.8 if single else 0.0, t, t, t * (1 - fuller), t, t, 0.0]
        X.append(xs)
        for x, z in zip(xs, zs):
            V.append((x, y, z))
        for x, z in zip(xs, zs):
            V.append((x, y, -z))
    out = Mesh()
    es = [0.55 if single else 0.0, 1, 1, 1, 1, 1, 0.0]
    groups = {}
    for i in range(n - 1):
        for k in range(cols - 1):
            m = edge if (k == 5 or (k == 0 and not single)) else (fuller_mat if fuller_mat and k in (2, 3) else mat)
            i0, i1 = i * cols * 2, (i + 1) * cols * 2
            f = [i0 + k, i0 + k + 1, i1 + k + 1, i1 + k]
            uv = [(X[i][k], stations[i][0]), (X[i][k + 1], stations[i][0]), (X[i + 1][k + 1], stations[i + 1][0]),
                  (X[i + 1][k], stations[i + 1][0])]
            groups.setdefault(m, []).append((f, uv, [es[k], es[k + 1], es[k + 1], es[k]]))
    chart = next(_ids)
    back = Mesh()
    first = True
    for m, rows in groups.items():
        out.add(V if first else np.zeros((0, 3)), [], [], [], m, chart=chart)
        first = False
    base = Mesh()
    base.V = np.array(V, float)
    for m, rows in groups.items():
        for f, uv, e in rows:
            base.F.append(tuple(f)), base.UV.append(uv), base.E.append(e)
            base.M.append(m), base.C.append(chart), base.T.append(False), base.S.append(True)
        for f, uv, e in rows:
            base.F.append(tuple(q + cols for q in f[::-1])), base.UV.append(uv[::-1]), base.E.append(e[::-1])
            base.M.append(m), base.C.append(chart), base.T.append(True), base.S.append(True)
    # the butt, and the back of a single edge
    f = list(range(cols)) + [cols + k for k in range(cols - 1, -1, -1)]
    if single:
        for i in range(n - 1):
            i0, i1 = i * cols * 2, (i + 1) * cols * 2
            a = X[i][0], stations[i][0]
            b = X[i + 1][0], stations[i + 1][0]
            base.F.append((i0, i1, i1 + cols, i0 + cols)), base.UV.append([a, b, b, a]), base.E.append([0.6] * 4)
            base.M.append(mat), base.C.append(chart), base.T.append(True), base.S.append(False)
    base.F.append(tuple(f[::-1]))
    uv = [(X[0][k], stations[0][0]) for k in range(cols)]
    base.UV.append((uv + uv[::-1])[::-1]), base.E.append([1.0] * len(f))
    base.M.append(mat), base.C.append(chart), base.T.append(True), base.S.append(False)
    return base.weld().outward()


def leaf(length, width, t, mat, n=7, belly=0.38, edge=None, bend=0.0, **kw):
    """A spearhead, dagger point or feather along +Y: widest at `belly` of its length; bend = sideways studs at the tip."""
    st = []
    for i in range(n + 1):
        s = i / n
        w = (s / belly) ** 0.7 * 0.65 + 0.35 if s < belly else max(0.0, 1 - ((s - belly) / (1 - belly)) ** 1.6)
        c = bend * s * s
        st.append((s * length, c - w * width / 2, c + w * width / 2, max(0.004, t * (1 - 0.6 * s))))
    return blade(st, mat, edge=edge, **kw)


def poly(points, smooth=0):
    """A shapely polygon from (x, y) points; smooth = samples of a closed curve through them (0 = straight sides)."""
    if smooth:
        points = [(p[0], p[1]) for p in curve(points, smooth, closed=True)]
    p = Polygon(points)
    return p if p.is_valid else p.buffer(0)


def _rings(p):
    parts = p.geoms if isinstance(p, MultiPolygon) else [p]
    for q in parts:
        if q.geom_type == "Polygon" and not q.is_empty:
            yield q


def _cut(q):
    """Triangles of a polygon with holes: points, index triples."""
    rings = [np.array(q.exterior.coords)[:-1]] + [np.array(h.coords)[:-1] for h in q.interiors]
    pts = np.vstack(rings)[:, :2]
    ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    t = mapbox_earcut.triangulate_float64(pts.astype(np.float64), ends)
    t = np.asarray(t).reshape(-1, 3)
    a, b, c = pts[t[:, 0]], pts[t[:, 1]], pts[t[:, 2]]
    back = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) < 0
    t[back] = t[back][:, ::-1]
    return pts, t


def plate(shape, t, mat, bevel=0.06, edge=None, sharp=True, rim=0.0, strips=0, back=True, dome=0.0, facet=False):
    """A flat piece cut from a polygon (shapely, holes allowed) in the XY plane, +-t thick (axe heads, guards, wings,
    book boards, emblems, sun rays). A bevel of `bevel` studs runs round it: to a sharp edge (sharp=True) or to walls of
    +-rim. `edge` = material of the bevel. strips = extra cuts across X, needed before `warp` bends it. dome = extra studs of
    thickness in the middle. back=False leaves the -Z side open (a piece lying on something)."""
    edge = edge or mat
    if bevel > 0 and not sharp and rim <= 0:
        rim = t * 0.55
    out = Mesh()
    z0 = 0.0 if sharp and bevel > 0 else (rim if bevel > 0 else t)
    for q in _rings(shape):
        q = shapely.geometry.polygon.orient(shapely.segmentize(q, 10), 1.0)  # walls below count on it
        inner = q.buffer(-bevel, join_style=2) if bevel > 0 else q
        chart = next(_ids)

        def put(region, m, zfun, efun):
            for r in _rings(region):
                parts = [r]
                if strips:
                    a, _, b, _ = r.bounds
                    x0, _, x1, _ = q.bounds
                    cuts = [x0 + (x1 - x0) * i / strips for i in range(strips + 1)]
                    parts = []
                    for u, v in zip(cuts, cuts[1:]):
                        g = r.intersection(box(u, -1e3, v, 1e3))
                        parts += list(_rings(g)) if g.geom_type in ("Polygon", "MultiPolygon") else \
                            [h for h in getattr(g, "geoms", []) if h.geom_type == "Polygon"]
                for part in parts:
                    pts, tri = _cut(part)
                    if not len(tri):
                        continue
                    z = [zfun(*p) for p in pts]
                    es = [efun(*p) for p in pts]
                    V = [(p[0], p[1], h) for p, h in zip(pts, z)]
                    f = [list(k) for k in tri]
                    out.add(V, f, [[tuple(pts[i]) for i in k] for k in f], [[es[i] for i in k] for k in f], m, chart=chart,
                            smooth=not facet)
                    if back:
                        V = [(p[0], p[1], -h) for p, h in zip(pts, z)]
                        f = [k[::-1] for k in f]
                        out.add(V, f, [[tuple(pts[i]) for i in k] for k in f], [[es[i] for i in k] for k in f], m,
                                chart=chart, twin=True, smooth=not facet)

        far = max(1e-6, max((inner.boundary.distance(Point(p)) for p in [inner.representative_point()]), default=1)) \
            if not inner.is_empty else 1

        def top(x, y):
            return t + (dome * min(1, inner.boundary.distance(Point(x, y)) / far) if dome else 0)

        if bevel > 0 and not inner.is_empty:
            ib = inner.boundary
            put(q.difference(inner), edge, lambda x, y: t if ib.distance(Point(x, y)) < 1e-6 else z0,
                lambda x, y: 1.0 if ib.distance(Point(x, y)) < 1e-6 else 0.0)
            put(inner, mat, top, lambda x, y: 1.0)
        elif bevel > 0:  # too thin for a flat: a ridge
            put(q, edge, lambda x, y: max(z0, min(t, q.boundary.distance(Point(x, y)))), lambda x, y: 0.3)
        else:
            put(q, mat, top, lambda x, y: 1.0)
        if z0 > 1e-6:
            for rg in [q.exterior] + list(q.interiors):
                p = np.array(rg.coords)[:, :2]
                if strips:
                    x0, _, x1, _ = q.bounds
                    extra = []
                    for a, b in zip(p, p[1:]):
                        extra.append(a)
                        ts = sorted((x0 + (x1 - x0) * i / strips - a[0]) / (b[0] - a[0]) for i in range(strips + 1)) \
                            if abs(b[0] - a[0]) > 1e-9 else []
                        extra += [a + (b - a) * s for s in ts if 1e-6 < s < 1 - 1e-6]
                    p = np.array(extra + [p[-1]])
                al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
                k = len(p)
                low = -z0 if back else 0.0
                V = [(a[0], a[1], z0) for a in p] + [(a[0], a[1], low) for a in p]
                f = [[i, k + i, k + i + 1, i + 1] for i in range(k - 1)]
                out.add(V, f, [[(0, al[i]), (z0 - low, al[i]), (z0 - low, al[i + 1]), (0, al[i + 1])] for i in range(k - 1)],
                        [[0.35] * 4] * (k - 1), edge)
    return out.weld()


def crescent(r, depth, a0, a1, n=12, back=0.0):
    """Polygon of an axe blade: an arc of radius r about the origin from a0 to a1 degrees, its inner side an arc sunk by
    `depth`; back = how far its middle reaches back towards the haft (studs, a square of that half width/2)."""
    o = [(p[0], p[1]) for p in arc((0, 0, 0), r, a0, a1, n)]
    i = []
    for k in range(1, n - 1):
        s = k / (n - 1)
        a = math.radians(a1 + (a0 - a1) * s)
        q = r - depth * math.sin(math.pi * s) ** 0.8
        i.append((q * math.cos(a), q * math.sin(a)))
    p = poly(o + i)
    if back:
        m = math.radians((a0 + a1) / 2)
        root = affinity.rotate(box(0, -back / 2, r - depth * 0.5, back / 2), math.degrees(m), origin=(0, 0))
        p = unary_union([p, root])
    return p


def axehead(r, a0, a1, neck=0.3, waist=0.45, pinch=0.6, n=12, beard=0.0):
    """Polygon of an axe blade seen from the side, the haft at x = 0: a cutting edge of radius r from a0 to a1 degrees whose
    two horns sweep back in hollow curves to a neck `neck` studs high. waist = where along r the neck starts to flare,
    pinch 0..1 = how hollow the curves are, beard = studs the lower horn hangs down."""
    o = [np.array(p[:2]) for p in arc((0, 0, 0), r, a0, a1, n)]
    for i, p in enumerate(o):
        p[1] -= beard * (1 - i / (n - 1)) ** 2
    hi, lo = o[-1], o[0]

    def side(tip, s):
        a, b = np.array([r * waist, s * neck / 2]), np.array([0.0, s * neck / 2])
        c = np.array([a[0] + (tip[0] - a[0]) * pinch, a[1] + (tip[1] - a[1]) * (1 - pinch) * 0.4])
        return [(1 - t) ** 2 * tip + 2 * t * (1 - t) * c + t * t * a for t in (0.2, 0.4, 0.6, 0.8, 1.0)] + [b]
    return poly([tuple(p) for p in o] + [tuple(p) for p in side(hi, 1)] + [tuple(p) for p in side(lo, -1)[::-1]])


def star(n, r1, r2, phase=0.0, twist=0.0):
    """Polygon of a star or toothed wheel: n points at r1, valleys at r2 (degrees phase; twist bends the points)."""
    pts = []
    for i in range(n):
        a = math.radians(phase + 360 * i / n)
        b = a + math.pi / n
        pts += [(r1 * math.cos(a + math.radians(twist)), r1 * math.sin(a + math.radians(twist))), (r2 * math.cos(b), r2 * math.sin(b))]
    return poly(pts)


def disc(r, n=24, hole=0.0, squash=1.0):
    p = Polygon([(r * math.cos(TAU * i / n), r * squash * math.sin(TAU * i / n)) for i in range(n)])
    if hole:
        p = p.difference(Polygon([(hole * math.cos(TAU * i / n), hole * squash * math.sin(TAU * i / n)) for i in range(n)]))
    return p


def tooth(points, w):
    """A polyline as a polygon of width w (number, or list along it): runes, branches, bars of a grille."""
    if isinstance(w, (int, float)):
        return LineString(points).buffer(w / 2, cap_style=2, join_style=2)
    P = np.array(points, float)[:, :2]
    a, b = [], []
    for i in range(len(P)):
        d = P[min(len(P) - 1, i + 1)] - P[max(0, i - 1)]
        d = d / max(1e-9, np.linalg.norm(d))
        nn = np.array([-d[1], d[0]]) * w[min(i, len(w) - 1)] / 2
        a.append(P[i] + nn)
        b.append(P[i] - nn)
    return poly([tuple(q) for q in a + b[::-1]])


# ------------------------------------------------------------------------------------------------ gems, chains, organic

def crystal(r, h, mat, sides=6, cut=0.55, at=(0, 0, 0), top=None, base=None):
    """A faceted crystal along +Y centred at `at`: belt of radius r, points `top` above and `base` below (default h/2)."""
    top = h / 2 if top is None else top
    base = h / 2 if base is None else base
    m = turned([(0, -base), (r, -base * (1 - cut)), (r, top * (1 - cut)), (0, top)], mat, sides=sides, at=at, smooth=False, e=0.5)
    return m


def shard(r, h, mat, seed=0, sides=5):
    """A rough crystal growing along +Y from the origin, slanted tip."""
    rng = random.Random(seed)
    m = turned([(r * 0.75, -h * 0.05), (r, h * 0.25), (r * 0.78, h * 0.68), (0, h)], mat, sides=sides, smooth=False, e=0.5)
    lean = rng.uniform(-0.2, 0.2) * r * 2, rng.uniform(-0.2, 0.2) * r * 2
    m.V[:, 0] += lean[0] * (m.V[:, 1] / h) ** 2
    m.V[:, 2] += lean[1] * (m.V[:, 1] / h) ** 2
    return m


def chain(path, mat, link=0.13, r=0.022, width=0.5):
    """Links along the path, every other one turned a quarter."""
    P = [np.asarray(p, float) for p in path]
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    n = max(1, int(round(al[-1] / (link * 1.35))))
    loop = [(link * width * math.cos(a) , link * (0.55 if math.sin(a) >= 0 else -0.55) + link * 0.45 * math.sin(a), 0) for a in
            [TAU * (i + 0.5) / 8 for i in range(8)]]
    one = sweep([v3(*p) for p in loop], r, mat, sides=4, closed=True, up=(0, 0, 1))

    def at(s):
        return np.array([np.interp(s, al, [p[k] for p in P]) for k in range(3)])

    def place(i):
        s = (i + 0.5) / n * al[-1]
        d = at(min(al[-1], s + 0.02)) - at(max(0, s - 0.02))

        def put(c):
            c.turn(y=90 * (i % 2))
            return c.point(d, at(s))
        return put
    return copies(one, [place(i) for i in range(n)])


@shared
def _tuft(mat, droop):
    return horn([(0, 0, 0), (0, 0.5, 0.04), (0, 1.0, 0.18 * droop * 3)], 0.24, mat, sides=4, n=4, power=0.7, flat=0.5)


def tufts(places, mat, length=0.22, r=0.05, seed=0, droop=0.35):
    """Tufts of fur: places = [(root, direction), ...]; each a flattened, bent cone."""
    rng = random.Random(seed)
    out = []
    for p, d in places:
        c = _tuft(mat, droop)
        s = length * rng.uniform(0.75, 1.25)
        c.scale(r / 0.24 * rng.uniform(0.85, 1.2), s, r / 0.24)
        c.turn(y=rng.uniform(-40, 40))
        c.point(np.asarray(d, float) + v3(*(rng.uniform(-0.18, 0.18) for _ in range(3))), p, up=(rng.uniform(-1, 1), rng.uniform(-1, 1), 1))
        out.append(c)
    return join(*out)


def field(fn, lo, hi, mat, step=0.03, tris=400, seams=True):
    """A sculpted piece from a signed distance function fn(x, y, z) (numpy arrays, negative inside): marching cubes on a
    grid of `step`, then simplified to about `tris` triangles. For skulls, heads, claws of beasts. See `soft`, `egg`,
    `rod` for the parts of such a function."""
    from skimage import measure
    import bpy
    import bmesh
    lo, hi = v3(*lo) - 2 * step, v3(*hi) + 2 * step
    ax = [np.arange(lo[i], hi[i] + step, step) for i in range(3)]
    G = np.meshgrid(*ax, indexing="ij")
    d = fn(*G)
    V, F, _, _ = measure.marching_cubes(d, 0.0, spacing=(step,) * 3)
    V = V + lo
    me = bpy.data.meshes.new("field")
    me.from_pydata(V.tolist(), [], F.tolist())
    ob = bpy.data.objects.new("field", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("d", "DECIMATE")
    mod.ratio = min(1.0, tris / max(1, len(F)))
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = np.array([v.co[:] for v in ev.vertices])
    F = [tuple(p.vertices) for p in ev.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return boxed(V, F, mat).outward()


def soft(*ds, k=0.06):
    """Smooth union of distances."""
    out = ds[0]
    for d in ds[1:]:
        h = np.clip(0.5 + 0.5 * (d - out) / k, 0, 1)
        out = d * (1 - h) + out * h - k * h * (1 - h)
    return out


def carve(d, *cuts, k=0.03):
    """Smooth subtraction."""
    for c in cuts:
        d = -soft(-d, c, k=k)
    return d


def egg(x, y, z, at, r, turn=(0, 0, 0)):
    """Distance to an ellipsoid of radii r at `at`."""
    p = np.stack([x - at[0], y - at[1], z - at[2]], -1) @ rot(*turn)
    r = v3(*(r if isinstance(r, (tuple, list)) else (r,) * 3))
    k0 = np.linalg.norm(p / r, axis=-1)
    k1 = np.linalg.norm(p / (r * r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def rod(x, y, z, a, b, r0, r1=None):
    """Distance to a rounded cone from a (radius r0) to b (radius r1)."""
    r1 = r0 if r1 is None else r1
    a, b = v3(*a), v3(*b)
    p = np.stack([x, y, z], -1)
    d = b - a
    t = np.clip((p - a) @ d / max(1e-12, d @ d), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)


def boxed(V, F, mat):
    """Any triangles as a Mesh: charts by the six directions a face can look to."""
    V = np.asarray(V, float)
    F = [tuple(f) for f in F]
    N = np.array([np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) for f in F])
    N = N / np.maximum(1e-12, np.linalg.norm(N, axis=1))[:, None]
    k = [(int(np.argmax(np.abs(q))), bool(q[int(np.argmax(np.abs(q)))] > 0)) for q in N]
    nb = {}
    for i, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]):
            nb.setdefault((min(a, b), max(a, b)), []).append(i)
    # small islands join their neighbours
    for _ in range(3):
        for i, f in enumerate(F):
            near = [k[j] for a, b in zip(f, f[1:] + f[:1]) for j in nb[(min(a, b), max(a, b))] if j != i]
            if near and k[i] not in near:
                k[i] = max(set(near), key=near.count)
    comp = [-1] * len(F)
    c = 0
    for i in range(len(F)):
        if comp[i] >= 0:
            continue
        st = [i]
        comp[i] = c
        while st:
            q = st.pop()
            f = F[q]
            for a, b in zip(f, f[1:] + f[:1]):
                for j in nb[(min(a, b), max(a, b))]:
                    if comp[j] < 0 and k[j] == k[i]:
                        comp[j] = c
                        st.append(j)
        c += 1
    out = Mesh()
    out.V = V
    ids = [next(_ids) for _ in range(c)]
    pick = {0: (2, 1), 1: (0, 2), 2: (0, 1)}
    for i, f in enumerate(F):
        a, b = pick[k[i][0]]
        out.F.append(f), out.UV.append([(V[q][a], V[q][b]) for q in f]), out.E.append([0.8] * len(f))
        out.M.append(mat), out.C.append(ids[comp[i]]), out.T.append(False), out.S.append(True)
    return out


def _weld(self, eps=1e-4):
    """Vertices at the same place become one; faces that collapse go."""
    key = np.round(self.V / eps).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = np.asarray(inv).reshape(-1)
    self.V = self.V[first]
    keep = {k: [] for k in "F UV E M C T S".split()}
    for i, f in enumerate(self.F):
        g, u, e = [], [], []
        for j, q in enumerate(f):
            q = int(inv[q])
            if q not in g:
                g.append(q), u.append(self.UV[i][j]), e.append(self.E[i][j])
        if len(g) < 3:
            continue
        keep["F"].append(tuple(g)), keep["UV"].append(u), keep["E"].append(e)
        for k in "MCTS":
            keep[k].append(getattr(self, k)[i])
    for k, q in keep.items():
        setattr(self, k, q)
    return self


def _outward(self):
    """Every closed part wound outwards (consistent winding assumed inside a part)."""
    parent = list(range(len(self.V)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    key = {}
    for i, p in enumerate(np.round(self.V / 1e-4).astype(np.int64)):
        key.setdefault(tuple(p), []).append(i)
    for q in key.values():
        for a in q[1:]:
            parent[find(q[0])] = find(a)
    for f in self.F:
        for a in f[1:]:
            parent[find(f[0])] = find(a)
    vol, mid = {}, {}
    for f in self.F:
        mid.setdefault(find(f[0]), []).append(self.V[f[0]])
    mid = {k: np.mean(v, 0) for k, v in mid.items()}
    for f in self.F:
        r = find(f[0])
        a = self.V[f[0]] - mid[r]
        for i in range(1, len(f) - 1):
            vol[r] = vol.get(r, 0) + float(np.dot(a, np.cross(self.V[f[i]] - mid[r], self.V[f[i + 1]] - mid[r])))
    for i, f in enumerate(self.F):
        if vol[find(f[0])] < 0:
            self.F[i], self.UV[i], self.E[i] = f[::-1], self.UV[i][::-1], self.E[i][::-1]
    return self


Mesh.weld = _weld
Mesh.outward = _outward
