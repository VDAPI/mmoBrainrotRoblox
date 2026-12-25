"""Tier 75, the Ice Peaks at night: blades of deep blue sky with stars in them, silver compass stars cut in facets, and the snow panther: ivory
claws, white fur in locks, spotted hide and long spotted tails. Spur of the ornaments: a ray of a star, slim and four-sided."""
import math
import random

import geo
from geo import *
from mats import *

TIER = 75
MATS = {
    "noc": metal("#16255c", lo="#050a1c", wear="#4d74c8", edge="#c4dcff", hammer=0.1, rough=0.3, metallic=0.55, rust="#2f56a8", rust_amount=0.12),
    "ostrze": metal("#4a69b4", lo="#1a2c66", wear="#a9c4f6", edge="#eaf3ff", hammer=0.1, rough=0.26, metallic=0.6),
    "nocz": metal("#15204a", lo="#060916", wear="#4c69a8", hammer=0.25, rough=0.4, metallic=0.5),
    "granat": metal("#14214e", lo="#070b1c", wear="#5674b8", hammer=0.15, rough=0.5, metallic=0.3, rust="#2f55a8", rust_amount=0.2),
    "srebro": metal("#d3d7e1", lo="#6c7183", wear="#ffffff", edge="#ffffff", hammer=0.2, rough=0.32, metallic=0.2),
    "cien": metal("#747c94", lo="#30364a", wear="#cdd5e8", edge="#dfe6f4", hammer=0.25, rough=0.38, metallic=0.3),
    "stal": metal("#777a87", lo="#292b36", wear="#dfe4ee", edge="#eef3ff", hammer=0.4, rough=0.34),
    "okucie": metal("#4a4c5a", lo="#14151d", wear="#b4bacb", hammer=0.45, rough=0.42),
    "gwiazda": gem("#a8cfff", lo="#4d8cf0", core="#ffffff", veins=0.3, scale=0.8),
    "niebo": gem("#10226c", lo="#040817", core="#6d97ea", veins=0.75, scale=0.95, rough=0.08),
    "kiel": bone("#d9caad", lo="#7d6a52", wear="#fffaf0", cracks=0.15, rings=0.15, tip="#fff8ea"),
    "futro": fur("#e6e7ee", lo="#8f97ae", wear="#ffffff"),
    "futerko": fur("#dcd8d3", lo="#a8a3a2", wear="#f6f4f2"),
    "cetka": leather("#26232a", lo="#0e0d12", wear="#4a4650", grain=0.1),
    "rzemien": leather("#33303b", lo="#0f0e14", wear="#75728a", grain=0.3),
    "wstega": cloth("#2b4699", lo="#0c1538", wear="#87a8ee"),
    "pioro": feather("#eceef4", lo="#9aa3ba", tip="#5e86d8"),
    "kartki": paper("#c9bd9f", lo="#7a6c55"),
    "ciecwa": leather("#aebbd8", lo="#5d6a8c", grain=0.1),
}
for _k, _d in dict(noc=1.05, nocz=0.6, granat=0.75, srebro=0.85, cien=0.7, stal=0.7, okucie=0.55, gwiazda=0.8, niebo=1.1, kiel=0.8, futro=0.8, futerko=0.4, cetka=0.25,
                   rzemien=0.35, wstega=0.5, pioro=1.0, kartki=0.3, ciecwa=0.3).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ stars

@shared
def compass(rays, r2, h, light="srebro", dark="cien", back=True, phase=0.0):
    """A star cut in facets, on the XY plane: rays = lengths of its points from +Y on, clockwise; r2 = radius of the valleys, h = height of its middle.
    Every ray is half light, half dark, as on a wind rose."""
    n = len(rays)
    pts, es = [], []
    for i, R in enumerate(rays):
        a, b = math.radians(90 - phase - 360 * i / n), math.radians(90 - phase - 360 * (i + 0.5) / n)
        pts += [(R * math.cos(a), R * math.sin(a), 0), (r2 * math.cos(b), r2 * math.sin(b), 0)]
        es += [0.35, 0.8]
    m = Mesh()
    V = pts + [(0, 0, h)]
    c, k = len(pts), len(pts)
    F = [(c, (i + 1) % k, i) for i in range(k)]
    out = Mesh()
    ch = next(geo._ids)
    for mat, q in ((light, 1), (dark, 0)):
        fs = [f for i, f in enumerate(F) if i % 2 == q]
        out.add(V, fs, [[V[j][:2] for j in f] for f in fs], [[(es + [1])[j] for j in f] for f in fs], mat, chart=ch, smooth=False)
    if back:
        return join(out, out.copy().scale(1, 1, -1)).weld()
    m.add(V, [tuple(range(k))], [[p[:2] for p in pts]], [[0.8] * k], dark, chart=ch, twin=True, smooth=False)
    return out


def rose(R, h=0.09, n=8, short=0.55, valley=0.2, light="srebro", dark="cien", back=True):
    """The panther people's sign: a star of long and short rays."""
    rays = tuple(R if i % (n // 4) == 0 else R * short for i in range(n)) if n > 4 else (R,) * n
    return compass(rays, R * valley, h, light, dark, back)


@shared
def ray(l, r, light="srebro", dark="cien", belly=0.16, flat=1.0):
    """One ray in the round: four sides, along +Y from the origin; two sides light, two dark."""
    m = turned([(r * 0.45, 0), (r, l * belly), (0, l)], light, sides=4, smooth=False, e=0.75, flat=flat)
    for i in range(len(m.F)):
        if i % 2:
            m.M[i] = dark
    return m


@shared
def star3(R, b, light="srebro", dark="cien", diag=0.0, long=1.0, tip=None):
    """A star with rays to all six sides (diag = length of eight small ones between), long = share by which the upper one is longer."""
    one = lambda l, q: turned([(q, 0), (0, l)], light, sides=4, smooth=False, e=0.8, phase=45)
    r = turned([(b, 0), (b * 0.4, R * 0.6), (b * 0.4 + 0.012, R * 0.6), (0, R)], light, sides=4, smooth=False, e=0.8, phase=45) if tip else one(R, b)
    for i in range(len(r.F)):
        if i % 2:
            r.M[i] = dark
        if tip and r.V[list(r.F[i])][:, 1].min() > R * 0.55:
            r.M[i] = tip
    s = b * 0.5
    dirs = [(0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)]
    m = copies(r, [lambda c, d=d, i=i: c.scale(1, long if i == 0 else 1, 1).point(d, v3(*d) * s) for i, d in enumerate(dirs)])
    if diag:
        q = one(diag, b * 0.62)
        for i in range(len(q.F)):
            if i % 2:
                q.M[i] = dark
        m = join(m, copies(q, [lambda c, d=d: c.point(d, unit(d) * s) for d in [(x, y, z) for x in (1, -1) for y in (1, -1) for z in (1, -1)]]))
    return m


@shared
def _spark():
    s = 0.06
    V = [(0, s, 0), (s * 0.2, s * 0.2, 0), (s, 0, 0), (s * 0.2, -s * 0.2, 0), (0, -s, 0), (-s * 0.2, -s * 0.2, 0), (-s, 0, 0), (-s * 0.2, s * 0.2, 0), (0, 0, s * 0.16)]
    m = Mesh()
    F = [(8, (i + 1) % 8, i) for i in range(8)]
    m.add(V, F, [[V[j][:2] for j in f] for f in F], [[0.8] * 3] * 8, "gwiazda", smooth=False)
    return m


def sparks(places):
    """Little stars lying on the XY plane: [(x, y, radius), ...]."""
    return join(*[_spark().scale(r / 0.06, r / 0.06 * 1.25, r / 0.06).move(x, y, 0) for x, y, r in places])


def signs(places, links=(), w=0.012):
    """A constellation: stars and the silver lines between them."""
    m = [sparks(places)]
    for a, b in links:
        p, q = v3(*places[a][:2], 0), v3(*places[b][:2], 0)
        d = unit(q - p)
        p, q = p + d * places[a][2] * 0.8, q - d * places[b][2] * 0.8
        s = np.array([-d[1], d[0], 0]) * w / 2
        g = Mesh()
        V = [p - s, p + s, q + s, q - s]
        g.add([v + v3(0, 0, 0.001) for v in V], [(0, 3, 2, 1)], [[(0, 0), (0, 0.2), (0.02, 0.2), (0.02, 0)]], [[1] * 4], "srebro", smooth=False)
        m.append(g)
    return join(*m)


def on_faces(m, lift):
    """A flat picture put on both faces of something: lift = its height there, a number or fn(x, y)."""
    if callable(lift):
        m.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.array([lift(x, y) for x, y in V[:, :2]])], 1))
    else:
        m.move(0, 0, lift)
    return join(m, m.copy().scale(1, 1, -1))


def on_blade(m, st, over=0.004):
    ys, ts = [q[0] for q in st], [q[3] for q in st]
    return on_faces(m, lambda x, y: float(np.interp(y, ys, ts)) + over)


# ------------------------------------------------------------------------------------------------ the panther

SPOTS_ = ([[(1.0, 0.15), (0.75, 0.8), (-0.1, 1.0), (-0.85, 0.65), (-1.0, -0.1), (-0.5, -0.05), (-0.35, 0.45), (0.2, 0.5), (0.45, 0.05)], [(-0.75, -0.45), (-0.2, -0.45), (0.5, -0.4), (0.85, -0.3), (0.45, -0.95), (-0.35, -0.95)]],
          [[(0.95, 0.5), (0.3, 1.0), (-0.35, 0.8), (0.1, 0.45), (0.5, -0.1), (0.4, -0.7), (0.95, -0.35)], [(-0.55, 0.6), (-1.0, 0.1), (-0.8, -0.65), (-0.05, -0.95), (0.1, -0.5), (-0.4, -0.3), (-0.45, 0.1)]],
          [[(0.65, 0.1), (0.2, 0.7), (-0.5, 0.5), (-0.6, -0.25), (0.05, -0.65)]])


@shared
def _spot(k):
    """A rosette on the XY plane: a broken dark ring (kinds 0 and 1) or a plain patch. A stud wide; charts are tiny."""
    m = Mesh()
    for p in SPOTS_[k]:
        pts, tri = geo._cut(poly(p))
        m.add([(a, b, 0) for a, b in pts], [tuple(int(q) for q in f) for f in tri], [[(pts[j][0] * 0.04, pts[j][1] * 0.04) for j in f] for f in tri], [[1] * 3] * len(tri), "cetka")
    return m


def spots(places, z=0.004, seed=0):
    """Rosettes on a flat hide looking to +Z: [(x, y, radius), ...]."""
    rng = random.Random(seed)
    return join(*[_spot(i % 3).scale(r * rng.uniform(0.85, 1.1), r * rng.uniform(0.9, 1.25), 0.003).turn(z=rng.uniform(0, 360)).move(x, y, z) for i, (x, y, r) in enumerate(places)])


def scatter(shape, step, seed=0, r=0.42):
    """Places for rosettes over a polygon: a shaken honeycomb of `step` studs."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = shape.bounds
    out, row, y = [], 0, y0 + step * 0.4
    while y < y1:
        x = x0 + step * (0.4 if row % 2 else 0.9)
        while x < x1:
            q = (x + rng.uniform(-0.16, 0.16) * step, y + rng.uniform(-0.16, 0.16) * step, step * r * rng.uniform(0.75, 1.05))
            if shape.contains(Point(q[0], q[1]).buffer(q[2] * 0.95)):
                out.append(q)
            x += step
        y += step * 0.88
        row += 1
    return out


def along(P, t):
    """Point and direction at the share t of the length of a path."""
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(t + 0.02) - f(t - 0.02)), al[-1]


def furred(P, r, step=0.1, size=0.4, seed=0, frm=0.02, to=0.98, only=None, lift=1.05):
    """Rosettes wound round a tube: P = its path, r = radius (number or fn of the share). only = filter fn(point) -> bool."""
    rng = random.Random(seed)
    L = along(P, 0)[2]
    R = r if callable(r) else (lambda t: r)
    out, s, row = [], frm * L + step * 0.4, 0
    while s < to * L - step * 0.3:
        q = R(s / L)
        n = max(3, int(round(TAU * q / step)))
        for i in range(n):
            a0 = TAU * (i + (0.5 if row % 2 else 0) + rng.uniform(-0.14, 0.14)) / n
            s0 = s + rng.uniform(-0.14, 0.14) * step
            k = step * size * rng.uniform(0.8, 1.08)
            c = _spot((i + row) % 3).scale(k, k * rng.uniform(1.0, 1.25), 1).turn(z=rng.uniform(-40, 40))
            V = []
            for x, y, z in c.V:
                t = (s0 + y) / L
                p, d, _ = along(P, t)
                u = unit(np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
                w = np.cross(d, u)
                rr = max(0.01, R(min(1, max(0, t))))
                a = a0 + x / max(q, 0.02)
                V.append(p + (u * math.cos(a) + w * math.sin(a)) * rr * lift)
            c.V = np.array(V)
            if only is None or only(c.V.mean(0)):
                f = c.F[0]
                if np.dot(np.cross(c.V[f[1]] - c.V[f[0]], c.V[f[2]] - c.V[f[0]]), c.V.mean(0) - along(P, s0 / L)[0]) < 0:
                    c.flip()
                out.append(c)
        s += step * 0.9
        row += 1
    return join(*out)


@shared
def grip(a, b, r=0.1, mat="futerko", step=0.115, sides=10):
    """A stretch of haft; in hide with its rosettes, else plain."""
    P = line((0, a, 0), (0, b, 0), 4)
    m = sweep(P, r, mat, sides=sides, caps=(False, False))
    return join(m, furred(P, r, step, seed=int(b * 10))) if mat == "futerko" else m


def swell(t, r, r0=0.7, r1=1.25, end=0.12):
    """Radius of a panther's tail: thin at the root, thicker to the tip, round at the end."""
    q = r * (r0 + (r1 - r0) * t)
    return q if t < 1 - end else q * math.sqrt(max(0.0, 1 - ((t - 1 + end) / end) ** 2))


def cattail(points, r, n=16, sides=8, step=0.13, seed=0, r0=0.7, r1=1.25, mat="futerko", dark=True, only=None):
    """The long tail of a snow panther along a smooth curve through the points, its tip dark-ringed."""
    P = curve(points, n)
    # more samples at the round end
    P = [along(P, t)[0] for t in [*np.linspace(0, 0.9, n - 4), 0.94, 0.97, 0.99, 1.0]]
    ts = [*np.linspace(0, 0.9, n - 4), 0.94, 0.97, 0.99, 1.0]
    f = lambda t: swell(t, r, r0, r1)
    m = sweep(P, [f(t) for t in ts], mat, sides=sides, caps=(True, False))
    if mat != "futerko":
        return m
    m = join(m, furred(P, f, step, seed=seed, to=0.8 if dark else 0.93, only=only))
    if dark:
        for t in (0.86,):
            p, d, L = along(P, t)
            m = join(m, turned([(f(t) * 0.99, -0.028), (f(t) * 1.06, -0.012), (f(t) * 1.06, 0.012), (f(t) * 0.99, 0.028)], "cetka", sides=sides).point(d, p))
    return m


@shared
def fringe(frames, l, closed, lift, thick, seed, bias, mat="futro"):
    """A jagged edge of locks of fur (as in m025): frames = ((root, out, down), ...), a lock at every odd one. One closed mesh."""
    q = random.Random(seed)
    n = len(frames)
    V, U = [], []
    u = 0.0
    for i, (p, o, d) in enumerate(frames):
        p, o, d = v3(*p), v3(*o), v3(*d)
        if i:
            u += np.linalg.norm(p - v3(*frames[i - 1][0]))
        s = np.cross(o, d) * bias
        k = i % 2
        ll = l * (q.uniform(0.7, 1.2) if k else q.uniform(0.42, 0.56))
        side = s * ll + np.cross(o, d) * q.uniform(-0.2, 0.2) * l * k
        a = p + o * (thick * (1.25 if k else 0.75) + lift * ll * 0.45) + d * ll * 0.42 + side * 0.4
        b = p + o * lift * ll * (1.0 if k else 0.8) + d * ll + side
        V += [p, a, b]
        U += [(u, 0.0), (u, ll * 0.42), (u, ll)]
    if closed:
        u += np.linalg.norm(v3(*frames[0][0]) - v3(*frames[-1][0]))
    F, UV = [], []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        far = lambda c: (u if closed and j == 0 else U[3 * j][0], U[3 * j + c][1])
        for c in (0, 1):
            F.append([3 * i + c, 3 * i + c + 1, 3 * j + c + 1, 3 * j + c])
            UV.append([U[3 * i + c], U[3 * i + c + 1], far(c + 1), far(c)])
        F.append([3 * i, 3 * j, 3 * j + 2, 3 * i + 2])
        UV.append([U[3 * i], far(0), far(2), U[3 * i + 2]])
    if not closed:
        F += [[0, 2, 1], [3 * n - 3, 3 * n - 2, 3 * n - 1]]
        UV += [[U[0], U[2], U[1]], [U[-3], U[-2], U[-1]]]
    m = Mesh()
    wide = max(2, 2 * int(l * 0.4 / max(1e-6, u / n)))
    parts = {}
    for f, t in zip(F, UV):
        parts.setdefault(min(f) // 3 // wide if len(f) == 4 and not (closed and max(f) - min(f) > 3 * n - 6) else (n - 1) // wide, []).append((f, t))
    for rows in parts.values():
        # the hidden back of a lock lies on the same piece of the atlas: it must not be baked over the front with its shadow
        front = [q for q in rows if len(q[0]) == 3 or not {0, 2} == {i % 3 for i in q[0]}]
        rear = [q for q in rows if not any(q is o for o in front)]
        ch = m.add(V, [f for f, _ in front], [t for _, t in front], [[0.8] * len(f) for f, _ in front], mat)
        if rear:
            m.add(V, [f for f, _ in rear], [t for _, t in rear], [[0.8] * len(f) for f, _ in rear], mat, chart=ch, twin=True)
    return m.weld().outward()


@shared
def pelt(r, l, n=7, lift=0.4, thick=0.05, seed=1, bias=0.12):
    """A skirt of n locks round the Y axis from y=0 down to -l."""
    fr = []
    for i in range(2 * n):
        a = -TAU * i / (2 * n)
        fr.append(((r * math.cos(a), 0, r * math.sin(a)), (math.cos(a), 0, math.sin(a)), (0, -1, 0)))
    return fringe(tuple(fr), l, True, lift, thick, seed, bias)


def cuff(y, r, l, n=7, layers=2, lift=0.4, step=0.4, up=False, thick=0.05):
    """A cuff of white fur round a haft of radius r: skirts one over another; its upper rim at y (up = the locks stand up from y)."""
    out = []
    for i in range(layers):
        k = 1 - 0.1 * i
        out.append(pelt(r, l, n, lift, thick).scale(k, k, k).turn(y=i * 180 / n + 17 * i).move(0, i * l * step, 0))
    m = join(*out).move(0, -(layers - 1) * l * step, 0)
    if up:
        m.V[:, 1] *= -1
        m.flip()
    return m.move(0, y, 0)


@shared
def _claw(l, mat):
    return horn([(0, -0.04 * l, 0), (-0.1 * l, 0.36 * l, 0), (0.0, 0.74 * l, 0), (0.36 * l, 1.0 * l, 0)], 0.17 * l, mat, sides=6, n=6, power=0.72, flat=0.82,
                e=lambda t: 1 if t < 0.35 else 1 - 0.7 * (t - 0.35) / 0.65)


def claw(l, fat=1.0, left=False, mat="kiel"):
    """An ivory claw along +Y hooked towards +X (left: -X). Painted in three sizes only."""
    b = min((0.16, 0.3, 0.6), key=lambda q: abs(math.log(q / l)))
    k = l / b
    return _claw(b, mat).scale(k * fat * (-1 if left else 1), k, k * fat)


@shared
def socketed(l, fat=1.0):
    """A claw in its silver cup."""
    r = 0.17 * l * fat
    return join(claw(l, fat), turned([(r * 0.7, -0.08 * l), (r * 1.3, -0.02 * l), (r * 1.22, 0.1 * l), (r * 0.9, 0.15 * l)], "okucie", sides=6, e=0.8))


def hide(w, l, seed=0, curl=0.05, step=0.12):
    """A strip of spotted hide hanging from the origin: w wide, l long, narrowing to a torn end; looks to +-Z."""
    n = 9
    ys = np.linspace(0, -l, n)
    ws = [w * k for k in (0.36, 0.5, 0.44, 0.42, 0.48, 0.5, 0.42, 0.3, 0.06)]
    dx, dz = curl * 0.8 * np.sin(np.linspace(0, 5, n)), curl * (np.cos(np.linspace(0, 6, n)) - 1)
    m = ribbon([v3(0, y, 0) for y in ys], ws, "futerko", t=0.014, side=(1, 0, 0))
    q = scatter(poly([(a, y) for a, y in zip(ws, ys)] + [(-a, y) for a, y in zip(ws, ys)][::-1]), step, seed, 0.44)
    m = join(m, spots(q, 0.019, seed), spots(q, 0.019, seed).turn(y=180))
    up = lambda V, d: np.interp(-V[:, 1], -ys, d)
    return m.warp(lambda V: np.stack([V[:, 0] + up(V, dx), V[:, 1], V[:, 2] + up(V, dz)], 1))


# ------------------------------------------------------------------------------------------------ fittings

@shared
def _hoop(r, h, mat, thick):
    return turned([(r * 0.92, -h / 2), (r + thick, -h * 0.34), (r + thick, h * 0.34), (r * 0.92, h / 2)], mat, sides=9, e=0.8)


def hoop(r, y, h=0.07, mat="stal", thick=0.024):
    return _hoop(r, h, mat, thick).move(0, y, 0)


@shared
def thong(a, b, r, turns, w=0.016, mat="rzemien", start=0):
    """A narrow strap wound round a haft."""
    return sweep(spiral(a, b, r, turns, max(8, int(abs(turns) * 9)), start=start), w, mat, sides=4, caps=(True, True))


@shared
def foot(r, l, cross=0.0):
    """The butt of a haft: a dark cup and a silver ray pointing down; cross = length of four small rays round it."""
    m = [turned([(r * 0.95, 0.04), (r * 1.4, 0.01), (r * 1.45, -0.06), (r * 0.9, -0.11)], "okucie", sides=8, e=0.8),
         ray(l - 0.08, r * 1.15, belly=0.22).turn(z=180).move(0, -0.08, 0)]
    if cross:
        m.append(ring(ray(cross, r * 0.4).turn(z=-90).move(r * 0.6, -0.08 - 0.22 * (l - 0.08), 0), 4, start=45))
    return join(*m)


@shared
def calyx(r, l, n=4, lean=0.4, mat="nocz", w=0.4):
    """Pointed leaves standing round a haft of radius r: from the origin up."""
    leaf_ = plate(poly([(-0.55 * w * l, 0), (0.55 * w * l, 0), (0.75 * w * l, 0.35 * l), (0, l), (-0.75 * w * l, 0.35 * l)]), 0.018, mat, bevel=0.024, edge="srebro")
    leaf_.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + r + lean * l * (V[:, 1] / l) ** 1.6 - V[:, 0] ** 2 * 1.2], 1))
    return ring(leaf_, n)


def path(*parts):
    """An outline from smoothed stretches: each a list of points; two points stay straight."""
    out = []
    for p in parts:
        q = [(a[0], a[1]) for a in (curve(p, 3 * len(p) - 2) if len(p) > 2 else p)]
        out += q if not out or math.dist(out[-1], q[0]) > 1e-6 else q[1:]
    return poly(out if math.dist(out[0], out[-1]) > 1e-6 else out[:-1])


def slab(p, t, mat, b=0.025, rim=None, **kw):
    """A plate with walls: chamfer b."""
    return plate(p, t, mat, bevel=b, sharp=False, rim=t - b * 0.8 if rim is None else rim, **kw)


def stations(left, right, tip, t0, t1):
    """Blade stations from its two edges [(y, half width), ...] and its tip height."""
    yl, xl = zip(*left)
    yr, xr = zip(*right)
    ys = sorted(set(round(q, 4) for q in (*yl, *yr)))
    y0 = ys[0]
    return [(y, -float(np.interp(y, yl, xl)), float(np.interp(y, yr, xr)), t0 + (t1 - t0) * (y - y0) / (tip - y0)) for y in ys] + [(tip, 0, 0, 0.006)]


# ------------------------------------------------------------------------------------------------ one hand

SWORD = stations([(0.52, 0.13), (0.7, 0.14), (0.74, 0.27), (0.98, 0.17), (1.56, 0.16), (1.6, 0.25), (2.5, 0.16)],
                 [(0.52, 0.13), (0.7, 0.14), (0.74, 0.27), (0.98, 0.17), (2.0, 0.155), (2.04, 0.235), (2.5, 0.16)], 3.02, 0.062, 0.036)


def sword1h():
    bar = poly([(0, 0.37), (0.4, 0.39), (0.44, 0.33), (0.52, 0.45), (0.44, 0.57), (0.4, 0.51), (0, 0.56)])
    return join(
        grip(-0.36, 0.36, 0.095), hoop(0.095, -0.36), hoop(0.095, 0.35),
        # the pommel is a white brush of fur
        cuff(-0.36, 0.085, 0.3, 7, 2, 0.5, 0.24), cuff(-0.44, 0.05, 0.26, 6, 1, 0.2),
        mirror(slab(bar, 0.07, "okucie", 0.028)),
        mirror(join(socketed(0.4, 1.0).turn(z=-22).move(0.44, 0.5, 0), socketed(0.32, 1.0).scale(-1, 1, 1).turn(z=-150).move(0.44, 0.4, 0))),
        blade(SWORD, "noc", edge="ostrze", bevel=0.36, fuller=0.35, fuller_mat="nocz"),
        on_faces(compass((0.4, 0.2, 0.26, 0.2), 0.055, 0.05, back=False).move(0, 0.47, 0), 0.07),
        on_blade(sparks([(0.0, 1.16, 0.05), (0.03, 1.42, 0.035), (-0.02, 1.72, 0.065), (0.03, 2.02, 0.04), (0.0, 2.3, 0.05)]), SWORD, 0.002),
    )


def saber_stations():
    st = []
    for i in range(15):
        s = i / 14
        y = 0.46 + 2.56 * s
        c = 0.03 - 0.1 * math.sin(math.pi * min(1, s * 1.6)) + 0.62 * s ** 2.1
        w = 0.1 + 0.085 * math.sin(min(1.0, s / 0.62) * math.pi / 2) ** 2 if s < 0.62 else 0.185 * (1 - ((s - 0.62) / 0.38) ** 1.8)
        st.append((y, c - w * 0.9, c + w, 0.05 * (1 - 0.6 * s)))
    return st


def saber1h():
    st = saber_stations()
    ys = [q[0] for q in st]
    mid = lambda y: float(np.interp(y, ys, [(q[1] * 0.6 + q[2] * 0.4) for q in st]))
    dots = [(mid(y), y, r) for y, r in ((0.95, 0.04), (1.2, 0.06), (1.46, 0.035), (1.7, 0.05), (1.98, 0.065), (2.26, 0.035), (2.48, 0.04))]
    return join(
        grip(-0.4, 0.36, 0.1, "futro"), *[hoop(0.1, y, 0.055, "okucie", 0.02) for y in (-0.38, 0.33)], thong(-0.34, 0.3, 0.104, 1.5, 0.02),
        # the guard is the panther's own tail, curled round the fist
        cattail([(-0.02, -0.42, 0), (0.12, -0.52, 0), (0.34, -0.46, 0), (0.5, -0.24, 0), (0.54, 0.04, 0), (0.44, 0.27, 0), (0.29, 0.3, 0), (0.25, 0.2, 0)], 0.075, n=18, sides=8, step=0.105, r0=1.1, r1=0.72, dark=False),
        turned([(0.09, 0.02), (0.135, -0.02), (0.12, -0.1), (0.05, -0.15), (0, -0.16)], "okucie", at=(0, -0.38, 0), sides=8),
        blade(st, "noc", edge="ostrze", single=True, bevel=0.5),
        # silver runs up the back from a beak of a guard
        slab(path([(-0.2, 0.36), (0.16, 0.36)], [(0.16, 0.36), (0.24, 0.46), (0.17, 0.58)], [(0.17, 0.58), (0.05, 0.74), (0.0, 1.02), (-0.03, 1.5)], [(-0.03, 1.5), (-0.13, 1.1), (-0.16, 0.76), (-0.17, 0.62)],
                  [(-0.17, 0.62), (-0.26, 0.6), (-0.38, 0.74)], [(-0.38, 0.74), (-0.36, 0.5), (-0.2, 0.36)]), 0.075, "stal", 0.03),
        on_faces(rose(0.17, 0.035, 4, valley=0.26, back=False).move(-0.02, 0.5, 0), 0.074),
        on_blade(sparks(dots), st, 0.002),
    )


def axe1h():
    y = 1.68
    out = axehead(1.02, -58, 30, neck=0.34, waist=0.3, pinch=0.74, beard=0.16, n=13)
    window = affinity.translate(poly([(0, 0.27), (0.05, 0.05), (0.2, 0), (0.05, -0.05), (0, -0.27), (-0.05, -0.05), (-0.2, 0), (-0.05, 0.05)]), 0.56, -0.08)
    return join(
        grip(-0.34, 0.62, 0.1), foot(0.1, 0.34).move(0, -0.32, 0), hoop(0.1, 0.64, 0.09), grip(0.62, 1.42, 0.09, "nocz"), thong(0.72, 1.3, 0.094, 1.5, 0.02, "stal"),
        hoop(0.09, 1.34, 0.12, "okucie", 0.05),
        slab(poly([(-0.17, -0.27), (0.17, -0.27), (0.21, 0), (0.17, 0.27), (-0.17, 0.27), (-0.21, 0)]), 0.135, "okucie", 0.04).move(0, y, 0),
        ray(0.36, 0.13, belly=0.12).move(0, y + 0.24, 0),
        # a star is cut through the blade
        plate(out.difference(window), 0.052, "noc", bevel=0.085, edge="srebro").move(0.05, y, 0),
        on_faces(sparks([(0.8, 0.16, 0.05), (0.84, -0.32, 0.06), (0.62, -0.42, 0.035), (0.34, 0.08, 0.035), (0.72, -0.62, 0.035)]).move(0.05, y, 0), 0.053),
        on_faces(rose(0.16, 0.045, 4, valley=0.26, back=False).move(0, y, 0), 0.133),
        # the poll: one great claw
        turned([(0.17, 0), (0.2, 0.05), (0.17, 0.14), (0.13, 0.16)], "stal", sides=8, at=(-0.12, y + 0.04, 0), axis=(-1, 0.18, 0)),
        horn([(-0.2, y + 0.06, 0), (-0.42, y + 0.1, 0), (-0.64, y + 0.0, 0), (-0.76, y - 0.26, 0)], 0.15, "kiel", sides=8, n=9, power=0.7, e=lambda t: 1 - 0.7 * t),
    )


def mace1h():
    y = 1.62
    diag = [(x, h, z) for x in (1, -1) for h in (0.75, -0.75) for z in (1, -1)]
    return join(
        grip(-0.32, 0.66, 0.1), foot(0.1, 0.36, 0.0).move(0, -0.3, 0), hoop(0.1, 0.68, 0.09), thong(-0.26, 0.62, 0.104, 1.6),
        turned([(0.09, 0), (0.09, 0.3), (0.15, 0.36), (0.12, 0.46), (0.17, 0.56)], "okucie", at=(0, 0.7, 0), sides=8, smooth=False), hoop(0.09, 0.86),
        # a star with six rays, a claw between every three
        star3(0.52, 0.25, "noc", "ostrze", long=1.12, tip="srebro").move(0, y, 0),
        copies(socketed(0.32, 1.15), [lambda c, d=d: c.point(d, v3(0, y, 0) + unit(d) * 0.2, up=(d[2], 0, -d[0])) for d in diag]),
    )


FLAIL = (0.52, 1.38, 0)


def flail1h():
    c, R = FLAIL, 0.29
    dirs = [unit(v3(math.cos(a), math.sin(a), 0)) for a in [math.radians(18 + 60 * i) for i in range(6)]] + [unit(v3(0.85 * math.cos(a), 0.85 * math.sin(a), s)) for s in (1, -1) for a in (1.0, 3.1, 5.2)]
    return join(
        grip(-0.22, 0.62, 0.1), foot(0.1, 0.34).move(0, -0.2, 0), hoop(0.1, 0.64, 0.09),
        turned([(0.1, 0), (0.1, 0.1), (0.15, 0.15), (0.13, 0.26), (0.06, 0.32), (0, 0.33)], "okucie", at=(0, 0.64, 0), sides=8, smooth=False),
        ring(claw(0.2).turn(z=-24).move(0.12, 0.78, 0), 4, start=45),
        torus(0.075, 0.028, "stal", at=(0, 1.0, 0), axis="z", n=10, sides=5),
        chain(curve([(0, 1.03, 0), (-0.02, 1.4, 0), (0.05, 1.82, 0), (0.28, 2.08, 0), (0.47, 1.96, 0), (0.52, 1.7, 0)], 16), "stal", link=0.165, r=0.034),
        ball(R, "granat", at=c, sides=12, rings=8),
        # claws all bent one way, as if it spun
        copies(socketed(0.4, 1.0), [lambda m, d=d: m.point(d, v3(*c) + d * R * 0.95, up=(0, 0, 1) if abs(d[2]) < 0.5 else (0, 1, 0)) for d in dirs]),
        on_faces(rose(0.17, 0.04, 8, valley=0.24, back=False), R * 0.985).move(*c),
        copies(_spark(), [lambda m, d=d: m.scale(0.9).turn(x=-90).point(unit(d), v3(*c) + unit(d) * (R + 0.002)) for d in
                          ((0.7, 0.4, 0.6), (-0.7, 0.45, 0.55), (0.1, 0.8, 0.6), (0.7, -0.35, -0.6), (-0.6, 0.6, -0.5), (0.0, -0.8, -0.6))]),
    )


def scepter():
    y = 1.46
    petals = []
    for i in range(6):
        petals.append(claw(0.44, 1.05).turn(z=-10).move(0, 0.12, 0).turn(z=-60 * i - 30))
    return join(
        # a thick waist of hide, slim night above it
        sweep(line((0, -0.38, 0), (0, 0.42, 0), 6), [0.09, 0.1, 0.1, 0.1, 0.1, 0.085], "futerko", sides=10), furred(line((0, -0.38, 0), (0, 0.42, 0), 4), 0.1, 0.115, seed=4),
        foot(0.092, 0.3).move(0, -0.36, 0), calyx(0.08, 0.2, 4, 0.12, "okucie", 0.5).move(0, 0.36, 0), hoop(0.09, 0.4, 0.08),
        grip(0.42, 1.1, 0.062, "nocz", sides=8), hoop(0.062, 0.78, 0.07), hoop(0.062, 0.98, 0.05), thong(0.5, 0.96, 0.064, 1.0, 0.013, "srebro"),
        turned([(0.06, 0), (0.11, 0.05), (0.07, 0.12), (0.1, 0.18)], "okucie", at=(0, 1.02, 0), sides=8),
        # a star in a wheel of claws
        *[p.move(0, y, 0) for p in petals],
        rose(0.31, 0.16, 8, short=0.7, valley=0.4, light="srebro", dark="cien").move(0, y, 0), on_faces(turned([(0.05, 0.0), (0.03, 0.03), (0, 0.04)], "gwiazda", sides=6, smooth=False).turn(x=90), 0.14).move(0, y, 0),
    )


def wand():
    return join(
        sweep(line((0, -0.28, 0), (0, 0.3, 0), 6), [0.085, 0.095, 0.1, 0.1, 0.095, 0.08], "futerko", sides=10), furred(line((0, -0.28, 0), (0, 0.3, 0), 4), 0.098, 0.115, seed=2),
        foot(0.088, 0.24).move(0, -0.26, 0), hoop(0.085, 0.31, 0.08),
        cuff(0.42, 0.06, 0.16, 6, 1, 0.55, up=False, thick=0.03),
        sweep(line((0, 0.36, 0), (0, 0.98, 0), 5), [0.06, 0.056, 0.055, 0.065], "nocz", sides=8), thong(0.44, 0.92, 0.062, 1.25, 0.017, "srebro"),
        # one long claw rises from leaves of night
        calyx(0.075, 0.38, 5, 0.3, "noc", 0.36).move(0, 0.86, 0), hoop(0.068, 0.88, 0.07),
        horn([(0, 0.9, 0), (-0.06, 1.1, 0), (-0.03, 1.32, 0), (0.17, 1.56, 0)], 0.098, "kiel", sides=8, n=9, power=0.55, e=lambda t: 1 - 0.7 * t),
    )


# ------------------------------------------------------------------------------------------------ two hands

SWORD2_L = [(1.28, 0.15), (1.5, 0.16), (1.54, 0.3), (1.86, 0.19), (2.62, 0.17), (2.66, 0.26), (3.7, 0.13)]
SWORD2_R = [(1.28, 0.15), (1.5, 0.16), (1.54, 0.3), (1.86, 0.19), (2.2, 0.18), (2.24, 0.27), (3.1, 0.165), (3.14, 0.225), (3.7, 0.13)]
SWORD2 = stations(SWORD2_L, SWORD2_R, 4.3, 0.066, 0.036)


def sword2h():
    out = poly([(b, y) for y, a, b, _ in SWORD2] + [(a, y) for y, a, b, _ in SWORD2[:-1]][::-1])
    # the heart of the blade is open: stars hang in the slit
    slit = poly([(0, 1.7), (0.045, 1.84), (0.042, 2.6), (0, 2.8), (-0.042, 2.6), (-0.045, 1.84)])
    arm = path([(0.0, 0.94), (0.24, 0.93), (0.42, 0.98)], [(0.42, 0.98), (0.5, 1.1), (0.4, 1.17)], [(0.4, 1.17), (0.22, 1.13), (0, 1.2)])
    return join(
        grip(-0.6, 0.9, 0.095), *[hoop(0.095, q) for q in (-0.36, 0.42, 0.9)], hoop(0.095, -0.6),
        compass((0.2, 0.22, 0.34, 0.22), 0.07, 0.09).move(0, -0.76, 0),
        plate(out.difference(slit), 0.055, "noc", bevel=0.05, edge="ostrze"),
        *[compass((0.13, 0.055, 0.13, 0.055), 0.022, 0.03, "gwiazda", "gwiazda").move(0, q, 0) for q in (1.94, 2.24, 2.54)],
        mirror(slab(arm, 0.075, "okucie", 0.03)),
        # two horns of the great cat's claws
        mirror(join(socketed(0.62, 0.95).scale(-1, 1, 1).turn(z=-46).move(0.42, 1.06, 0), claw(0.24, 1.1).turn(z=-160).move(0.3, 0.96, 0), claw(0.2, 1.1).turn(z=-10).move(0.26, 1.14, 0))),
        on_faces(compass((0.44, 0.2, 0.24, 0.2), 0.07, 0.06, back=False).move(0, 1.08, 0), 0.074),
        on_faces(sparks([(0.02, 3.2, 0.05), (-0.03, 3.45, 0.035), (0.02, 3.68, 0.03)]), 0.055),
    )


def axe2h():
    y = 2.78
    moon = affinity.translate(crescent(0.86, 0.42, -68, 68, 15), 0.16, 0)
    side = join(
        plate(moon, 0.055, "noc", bevel=0.1, edge="srebro"),
        # the side rays of the star hold the moons
        ray(0.86, 0.15, belly=0.14, flat=0.8).turn(z=-90).move(0.1, 0, 0),
        socketed(0.32, 1.1).turn(z=-34).move(0.2, 0.2, 0), socketed(0.32, 1.1).scale(-1, 1, 1).turn(z=-146).move(0.2, -0.2, 0),
        on_faces(sparks([(0.86, 0.3, 0.055), (0.9, -0.26, 0.045), (0.74, 0.55, 0.04), (0.76, -0.52, 0.055)]), 0.056),
    )
    return join(
        grip(-0.56, 1.16, 0.1), hoop(0.1, -0.4), hoop(0.1, 0.4), hoop(0.1, 1.18, 0.09), hoop(0.1, -0.56), compass((0.18, 0.21, 0.32, 0.21), 0.07, 0.09).move(0, -0.7, 0),
        grip(1.16, 2.5, 0.088, "nocz"), thong(1.3, 2.2, 0.09, 2.0, 0.018, "stal"), hoop(0.088, 2.26, 0.09, "okucie", 0.045),
        slab(poly([(-0.17, -0.3), (0.17, -0.3), (0.25, 0), (0.17, 0.3), (-0.17, 0.3), (-0.25, 0)]), 0.14, "okucie", 0.045).move(0, y, 0),
        ray(0.66, 0.15, belly=0.14).move(0, y + 0.22, 0), mirror(side.move(0, y, 0)),
        on_faces(rose(0.24, 0.05, 4, valley=0.24, back=False).move(0, y, 0), 0.138),
    )


def hammer2h():
    y = 3.1
    cube = lambda x0, x1, h, mat, b=0.05: slab(box(x0, -h, x1, h), h, mat, b)
    sign = rose(0.33, 0.07, 8, valley=0.24, back=False)
    frame = lambda h, w: slab(box(-h, -h, h, h).difference(box(-h + w, -h + w, h - w, h - w)), 0.03, "stal", 0.014, back=False)
    return join(
        grip(-0.56, 1.2, 0.1), foot(0.102, 0.46, 0.16).move(0, -0.52, 0), hoop(0.1, -0.44), hoop(0.1, 0.4), hoop(0.1, 1.22, 0.09),
        grip(1.2, 2.8, 0.09, "nocz"), thong(1.34, 2.1, 0.092, 1.6, 0.018, "stal"), hoop(0.09, 2.2), cuff(2.62, 0.09, 0.3, 7, 2, 0.45),
        turned([(0.1, 0), (0.17, 0.05), (0.16, 0.14), (0.22, 0.2)], "okucie", at=(0, 2.6, 0), sides=8),
        slab(box(-0.26, -0.26, 0.2, 0.26), 0.24, "okucie", 0.05).move(0, y, 0), ray(0.32, 0.12, belly=0.1).move(0, y + 0.22, 0),
        # a block of the night sky in a silver frame, a wind rose on every face
        cube(0.16, 0.92, 0.4, "granat", 0.04).move(0, y, 0),
        *[m.move(0.54, y, 0) for m in (join(frame(0.42, 0.075), sign.copy(twin=False), sparks([(q * 0.24, p * 0.24, 0.05) for q in (1, -1) for p in (1, -1)])).move(0, 0, 0.4),)],
        *[join(frame(0.42, 0.075), sign, sparks([(q * 0.24, p * 0.24, 0.05) for q in (1, -1) for p in (1, -1)])).move(0, 0, 0.4).turn(**r).move(0.54, y, 0) for r in
          (dict(y=180), dict(y=90), dict(x=90), dict(x=-90))],
        # the other end: one great claw in a riveted cup
        turned([(0.24, 0), (0.27, 0.05), (0.24, 0.16), (0.19, 0.22)], "stal", sides=9, at=(-0.22, y, 0), axis=(-1, 0.1, 0)),
        horn([(-0.3, y + 0.02, 0), (-0.56, y + 0.12, 0), (-0.82, y + 0.08, 0), (-1.04, y - 0.18, 0)], 0.21, "kiel", sides=9, n=10, power=0.68, e=lambda t: 1 - 0.7 * t),
    )


def rod_(r, stretches, rings_, windings=()):
    """A long haft: stretches (from, to, material), rings, silver threads (from, to, turns)."""
    return [grip(p, q, r * (1.08 if m == "futerko" else 1.0), m) for p, q, m in stretches] + [hoop(r * 1.06, y) for y in rings_] + [thong(a, b, r * 1.03, n, 0.017, "stal") for a, b, n in windings]


def spear2h():
    # the head is a star with one ray grown into a blade
    y = 3.0
    tip = 1.36
    head = poly([(0, tip), (0.15, 0.74), (0.21, 0.4), (0.11, 0.12), (0.52, 0.0), (0.11, -0.12), (0.0, -0.4), (-0.11, -0.12), (-0.52, 0.0), (-0.11, 0.12), (-0.21, 0.4), (-0.15, 0.74)])
    return join(
        *rod_(0.084, ((-1.42, -0.42, "nocz"), (-0.42, 1.1, "futerko"), (1.1, 2.72, "nocz")), (-1.0, -0.42, 1.1, 1.5), ((-1.36, -0.5, 1.6), (1.6, 2.3, 1.4))),
        foot(0.088, 0.6, 0.2).move(0, -1.38, 0), ring(claw(0.2).turn(z=-155).move(0.08, -1.36, 0), 4),
        # a collar of claws over white fur makes the neck thick enough to see
        cuff(2.6, 0.085, 0.36, 7, 2, 0.42), hoop(0.09, 2.62, 0.12, "okucie", 0.045),
        ring(socketed(0.36, 0.95).turn(z=-34).move(0.1, 2.62, 0), 4, start=45),
        plate(head, 0.07, "noc", bevel=0.07, edge="srebro").move(0, y, 0),
        compass((0.5, 0.42, 0.34, 0.42), 0.085, 0.125).move(0, y, 0), plate(poly([(-0.02, 0), (0.0, -0.01), (0.02, 0), (0, 0.7)]), 0.08, "srebro", bevel=0.01).move(0, y + 0.3, 0),
        on_faces(turned([(0.06, 0.0), (0.04, 0.03), (0, 0.045)], "gwiazda", sides=6, smooth=False).turn(x=90).move(0, y, 0), 0.1),
    )


def staff():
    # a living star between four tall claws
    y = 3.04
    prong = horn([(0.09, 2.5, 0), (0.33, 2.62, 0), (0.42, 2.98, 0), (0.25, 3.46, 0)], 0.1, "kiel", sides=7, n=9, power=0.62, e=lambda t: 1 - 0.7 * t)
    return join(
        *rod_(0.088, ((-1.6, -0.72, "nocz"), (-0.72, 0.72, "futerko"), (0.72, 2.5, "nocz")), (-1.2, -0.72, 0.72, 1.16, 2.0), ((-1.5, -0.8, 1.2), (1.2, 1.96, 1.4))),
        foot(0.09, 0.3).move(0, -1.56, 0), ring(claw(0.3, 0.9, left=True).turn(z=-140).move(0.1, -1.56, 0), 3),
        turned([(0.09, 0), (0.15, 0.06), (0.11, 0.14), (0.16, 0.3), (0.12, 0.36), (0.0, 0.4)], "okucie", at=(0, 2.2, 0), sides=8, smooth=False),
        ring(prong, 4, start=45), ring(turned([(0.07, -0.03), (0.13, 0.02), (0.115, 0.12)], "stal", sides=7).point((0.75, 0.6, 0), (0.1, 2.5, 0)), 4, start=45),
        ring(claw(0.24, 1.0).turn(z=-100).move(0.1, 2.36, 0), 4),
        star3(0.42, 0.13, "gwiazda", "gwiazda", diag=0.2, long=1.15).move(0, y, 0),
    )


def runestaff():
    # the panther's paw holds the night
    y, R = 3.12, 0.33
    toe = curve([(0.1, 2.56, 0), (0.28, 2.66, 0), (0.42, 2.88, 0), (0.42, 3.1, 0), (0.33, 3.24, 0)], 9)
    rt = lambda t: 0.095 + 0.03 * math.sin(math.pi * min(1, max(0, (t - 0.35) / 0.65)))
    finger = join(sweep(toe, [0.09, 0.09, 0.095, 0.115, 0.125, 0.105, 0.06], "futerko", sides=8), furred(toe, lambda t: float(np.interp(t, np.linspace(0, 1, 7), [0.09, 0.09, 0.095, 0.115, 0.125, 0.105, 0.06])), 0.13, 0.36, seed=3, frm=0.15, to=0.82,
                  only=lambda p: p[0] > 0.24),
                  horn([(0.36, 3.18, 0), (0.33, 3.34, 0), (0.22, 3.48, 0), (0.05, 3.54, 0)], 0.068, "kiel", sides=6, n=7, power=0.6, e=lambda t: 1 - 0.7 * t))
    arm = line((0, 1.75, 0), (0, 2.66, 0), 7)
    ra = lambda t: float(np.interp(t, [0, 0.35, 0.75, 1], [0.1, 0.115, 0.16, 0.2]))
    return join(
        *rod_(0.088, ((-1.62, -0.72, "nocz"), (-0.72, 0.72, "futro"), (0.72, 1.8, "nocz")), (-1.2, -0.72, 0.72, 1.3), ((-1.5, -0.8, 1.2), (0.8, 1.24, 0.8))),
        thong(-0.66, -0.36, 0.1, 1.0), thong(0.4, 0.66, 0.1, 1.0),
        foot(0.095, 0.52, 0.18).move(0, -1.56, 0),
        sweep(arm, ra, "futerko", sides=10), furred(arm, ra, 0.14, 0.38, seed=8, frm=0.12, to=0.92), cuff(1.86, 0.1, 0.3, 7, 2, 0.4), hoop(0.105, 1.92, 0.09, "okucie", 0.04),
        ring(finger, 4, start=45), ball(R, "niebo", at=(0, y, 0), sides=16, rings=10),
        copies(_spark(), [lambda m, d=d, k=k: m.scale(k).turn(x=-90).point(unit(d), v3(0, y, 0) + unit(d) * (R + 0.002)) for d, k in
                          (((1, 0.1, 0.1), 1.3), ((0.1, 0.2, 1), 1.4), ((-1, 0.25, 0.1), 1.2), ((0, 0.1, -1), 1.3), ((0.9, 0.7, 0.2), 0.8), ((0.3, 0.8, 0.9), 0.8), ((-0.5, 0.9, -0.6), 0.9), ((0.2, -0.45, 1), 0.7))]),
    )


def holystaff():
    y = 3.26
    sun = join(
        rose(0.72, 0.15, 8, short=0.7, valley=0.27, light="srebro", dark="ostrze"),
        slab(disc(0.44, 24, hole=0.35), 0.04, "stal", 0.016),
        on_faces(rose(0.28, 0.09, 4, valley=0.36, light="gwiazda", dark="gwiazda", back=False), 0.1),
    )
    drop = lambda l, k, a, z: join(_plume(l), turned([(0, 0.05), (0.035, 0.01), (0.03, -0.05), (0, -0.07)], "stal", sides=6)).turn(y=a).turn(z=k).move(0.13 * (1 if k > 0 else -1), 2.42, z)
    return join(
        *rod_(0.086, ((-1.5, -0.72, "nocz"), (-0.72, 0.72, "futerko"), (0.72, 2.6, "nocz")), (-1.12, -0.72, 0.72, 1.7), ((-1.44, -0.8, 1.2), (0.8, 1.64, 1.8))),
        foot(0.09, 0.62, 0.2).move(0, -1.42, 0),
        turned([(0.085, 0), (0.15, 0.05), (0.1, 0.13), (0.14, 0.24), (0.07, 0.36), (0.05, 0.46)], "stal", at=(0, 2.4, 0), sides=8),
        # a white collar, spotted hide and feathers hang from it
        cuff(2.5, 0.09, 0.28, 7, 2, 0.6),
        join(hide(0.24, 0.85, 3, step=0.11).turn(z=12).move(0.12, 2.36, 0.04), drop(0.8, -13, 25, 0.06), drop(0.6, -4, -30, -0.1), sun.move(0, y, 0)).turn(y=90),
    )


@shared
def _plume(l, w=0.075):
    """A white feather hanging from the origin."""
    p = poly([(0, 0), (w * 0.3, -0.1 * l), (w, -0.3 * l), (w * 0.95, -0.66 * l), (w * 0.4, -0.88 * l), (0.02, -l), (-w * 0.7, -0.8 * l), (-w * 0.85, -0.56 * l), (-w * 0.5, -0.5 * l), (-w * 0.85, -0.42 * l), (-w * 0.8, -0.24 * l), (-w * 0.25, -0.1 * l)])
    return plate(p, 0.014, "pioro", bevel=0.02, edge="pioro").warp(lambda V: np.stack([V[:, 0] + 0.05 * (V[:, 1] / l) ** 2, V[:, 1], V[:, 2]], 1))


# ------------------------------------------------------------------------------------------------ bows

LIMBS = {
    # a short, strongly bent recurve
    "shortbow": [(0, 0.28, 0), (0.1, 0.5, 0), (0.2, 0.8, 0), (0.12, 1.12, 0), (-0.14, 1.36, 0), (-0.34, 1.5, 0), (-0.42, 1.62, 0)],
    # the horn of a crescent moon
    "bow": [(0, 0.3, 0), (0.1, 0.62, 0), (0.12, 1.0, 0), (0.02, 1.4, 0), (-0.22, 1.74, 0), (-0.52, 2.0, 0)],
    # straight lines from star to star
    "longbow": [(0, 0.3, 0), (0.15, 0.86, 0), (0.12, 1.42, 0), (-0.1, 1.94, 0), (-0.48, 2.4, 0)],
}


def limb_(k):
    return [v3(*p) for p in LIMBS[k]] if k == "longbow" else curve(LIMBS[k], 17)


def on_back(P, t, piece, out=0.0):
    """A piece on a limb: its +Y runs up the limb, +X looks away from the archer."""
    p, d, _ = along(P, t)
    return piece.move(out, 0, 0).turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*p)


def shortbow():
    P = limb_("shortbow")
    e = P[-1]
    vine = lambda s: sweep([p + v3(0, 0, 0) + v3(math.cos(a) * r, 0, math.sin(a) * r * 0.8) for p, a, r in ((along(P, t)[0], s + 7 * t, 0.115 - 0.06 * t) for t in np.linspace(0.08, 0.86, 13))],
                           lambda t: 0.024 - 0.01 * t, "stal", sides=4)
    one = join(
        sweep(P, [0.09, 0.105, 0.125, 0.115, 0.085, 0.06, 0.045], "noc", sides=8, flat=0.75, up=(0, 0, 1)), vine(0.4), vine(3.5),
        cuff(0.42, 0.095, 0.2, 7, 1, 0.42), hoop(0.095, 0.26, 0.09, "okucie", 0.035),
        on_back(P, 0.3, claw(0.26, 1.05).turn(z=-52), 0.08),
        # the string hangs from a star
        compass((0.25, 0.2, 0.2, 0.2), 0.055, 0.065).turn(z=20).move(*e),
    )
    return join(
        grip(-0.28, 0.28, 0.1, "futro"), thong(-0.22, 0.22, 0.102, 1.0), mirror(one, "y"), strand([(e[0], -e[1], 0), (e[0], e[1], 0)], 0.013, "ciecwa"),
        # a tail swings below the hand
        ball(0.05, "stal", at=(0.13, -0.5, 0), sides=6, rings=4),
        cattail([(0.13, -0.5, 0), (0.34, -0.56, 0), (0.5, -0.78, 0), (0.55, -1.08, 0), (0.68, -1.36, 0), (0.86, -1.46, 0)], 0.088, n=15, step=0.13, r0=0.42, r1=1.3, seed=2),
    )


def crescentlimb(P, wide, inner, t, mat, edge, bevel=0.045, s1=1.0, n=16):
    """A flat limb: `wide` studs to the back, `inner` to the string side, functions of the share."""
    a, b = [], []
    for i in range(n + 1):
        s = s1 * i / n
        p, d, _ = along(P, s)
        q = v3(d[1], -d[0], 0)
        a.append(tuple((p + q * wide(s))[:2])), b.append(tuple((p - q * inner(s))[:2]))
    return plate(poly(a + b[::-1]), t, mat, bevel=bevel, edge=edge)


def bow():
    # one broad crescent moon, stars all over it
    P = limb_("bow")
    e = P[-1]
    hump = lambda s: math.sin(math.pi * min(1, s * 0.8 + 0.2)) ** 0.9
    place = lambda t, o, r: (*(along(P, t)[0] + v3(along(P, t)[1][1], -along(P, t)[1][0], 0) * o)[:2], r)
    sky = [place(0.2, 0.06, 0.05), place(0.32, 0.1, 0.035), place(0.44, 0.05, 0.06), place(0.57, 0.09, 0.04), place(0.7, 0.04, 0.05), place(0.82, 0.03, 0.03)]
    one = join(
        crescentlimb(P, lambda s: 0.03 + 0.21 * hump(s), lambda s: 0.02 + 0.055 * hump(s), 0.062, "noc", "srebro", 0.05),
        on_faces(signs(sky, ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5)), 0.012), 0.063),
        slab(poly([(-0.13, 0.26), (0.13, 0.26), (0.2, 0.4), (0.13, 0.48), (0.06, 0.68), (0.0, 0.48), (-0.12, 0.44)]), 0.1, "okucie", 0.035),
        on_faces(rose(0.13, 0.04, 4, valley=0.26, back=False).move(0.02, 0.4, 0), 0.098),
        claw(0.3, 1.0).turn(z=-46).move(0.13, 0.42, 0),
        # the tip ends in a claw that hooks away
        horn([tuple(P[-2]), tuple(e), (e[0] - 0.05, e[1] + 0.1, 0), (e[0] + 0.03, e[1] + 0.2, 0)], 0.055, "kiel", sides=6, n=7, power=0.55), hoop(0.05, 0, 0.07).point(along(P, 0.95)[1], along(P, 0.95)[0]),
    )
    return join(grip(-0.28, 0.28, 0.1), mirror(one, "y"), strand([(e[0], -e[1], 0), (e[0], e[1], 0)], 0.012, "ciecwa"))


def longbow():
    # a constellation: straight rods of night, a star at every bend
    P = limb_("longbow")
    e = P[-1]
    rods = []
    for i, (a, b) in enumerate(zip(P, P[1:])):
        r0, r1 = 0.095 - 0.011 * i, 0.085 - 0.011 * i
        rods.append(sweep(line(tuple(a), tuple(b), 3), [r0 * 0.8, r0 * 1.1, r1 * 0.8], "noc", sides=6, flat=0.85, up=(0, 0, 1), smooth=False))
    turn = lambda i: math.degrees(math.atan2(-(P[i + 1] - P[i - 1])[0], (P[i + 1] - P[i - 1])[1]))
    one = join(
        *rods, *[compass((0.24 * k, 0.4 * k, 0.24 * k, 0.24 * k), 0.085 * k, 0.12 * k).turn(z=turn(i)).move(*P[i]) for i, k in ((1, 1.0), (2, 0.9), (3, 0.8))],
        hoop(0.09, 0.3, 0.09, "okucie", 0.03), cuff(0.56, 0.075, 0.24, 7, 2, 0.4),
        *[on_back(P, t, hoop(r, 0, 0.055)) for t, r in ((0.36, 0.07), (0.6, 0.06), (0.86, 0.05))],
        ray(0.3, 0.06, belly=0.2).point(unit(P[-1] - P[-2]), P[-1]),
    )
    return join(grip(-0.3, 0.3, 0.095), mirror(one, "y"), strand([(e[0], -e[1], 0), (e[0], e[1], 0)], 0.011, "ciecwa"))


# ------------------------------------------------------------------------------------------------ crossbows

def prod_(out, mat, t, bevel, edge="srebro", strips=8):
    return plate(out, t, mat, bevel=bevel, edge=edge, sharp=False, rim=t * 0.4, strips=strips).turn(y=-90)


def out_z(m, lean):
    """A piece along +Y, its hook to +X, laid on the bow's right half: leaning by `lean` degrees outwards."""
    return m.turn(y=-90).turn(x=lean)


def furbutt(P, r, seed, flat=0.72):
    """A butt wrapped in hide: rosettes on it."""
    C = curve(P, 8)
    R = lambda t: float(np.interp(t, np.linspace(0, 1, len(r)), r))
    m = join(sweep(C, r, "futerko", sides=10), furred(C, R, 0.135, 0.4, seed=seed, frm=0.1, to=0.95))
    return m.scale(1, 1, flat)


def crossbow():
    """A hunter's piece: a butt in white fur, a slim moon of a bow with stars at its ends."""
    b = path([(0.98, 0.78), (0.84, 1.1), (0.46, 1.34), (0.0, 1.42)], [(0, 1.42), (-0.46, 1.34), (-0.84, 1.1), (-0.98, 0.78)], [(-0.98, 0.78), (-0.74, 1.0), (-0.4, 1.14), (0.0, 1.18)],
             [(0.0, 1.18), (0.4, 1.14), (0.74, 1.0), (0.98, 0.78)])
    sky = [(0.24, 1.29, 0.045), (0.46, 1.23, 0.03), (0.63, 1.14, 0.05), (0.8, 0.99, 0.03)]
    lay = lambda m: m.turn(y=90).scale(1, 1, 1)
    return join(
        furbutt([(-0.27, -0.66, 0), (-0.2, -0.48, 0), (-0.09, -0.3, 0), (-0.03, -0.14, 0)], [0.21, 0.2, 0.18, 0.145, 0.118], 5),
        cuff(0, 0.122, 0.27, 8, 2, 0.4).scale(1.05, 1, 0.85).turn(z=-20).move(-0.06, -0.22, 0),
        sweep(line((-0.03, -0.18, 0), (-0.03, 0.3, 0), 3), 0.104, "futro", sides=10), thong(-0.1, 0.22, 0.107, 1.0).move(-0.03, 0, 0),
        slab(path([(0.09, 0.24), (0.09, 1.34)], [(0.09, 1.34), (-0.08, 1.28), (-0.11, 0.98), (-0.17, 0.72), (-0.15, 0.4), (-0.12, 0.24)]), 0.1, "nocz", 0.03),
        slab(poly([(0.1, 0.22), (0.1, 0.36), (-0.0, 0.5), (-0.17, 0.38), (-0.14, 0.22)]), 0.118, "stal", 0.025),
        on_faces(sparks([(0.0, 0.62, 0.045), (-0.05, 0.8, 0.035), (0.0, 0.98, 0.045)]), 0.101),
        turned([(0.205, -0.04), (0.235, 0), (0.23, 0.07), (0.2, 0.09)], "okucie", sides=10).scale(1, 1, 0.75).turn(z=-18).move(-0.275, -0.68, 0),
        plate(disc(0.2, 10), 0.015, "granat", bevel=0.0).scale(1, 0.74, 1).turn(x=90).turn(z=-18).move(-0.285, -0.715, 0),
        slab(box(0.08, 0.3, 0.135, 1.46), 0.045, "stal", 0.012), plate(box(0.13, 0.34, 0.15, 1.44), 0.018, "okucie", bevel=0),
        slab(poly([(0.12, 1.12), (0.18, 1.3), (0.12, 1.44), (-0.06, 1.5), (-0.14, 1.34), (-0.1, 1.08)]), 0.13, "okucie", 0.035), on_faces(rose(0.13, 0.04, 4, valley=0.26, back=False).move(0.02, 1.3, 0), 0.128),
        prod_(b, "noc", 0.045, 0.028).move(0.06, 0, 0),
        mirror(join(sparks([(-x, y, r) for x, y, r in sky]).turn(y=90).move(0.108, 0, 0), sparks([(x, y, r) for x, y, r in sky]).turn(y=-90).move(0.012, 0, 0),
                    compass((0.2, 0.17, 0.17, 0.17), 0.05, 0.07).turn(y=90).turn(x=20).move(0.06, 0.78, 0.98), out_z(claw(0.22), 40).move(0.06, 1.16, 0.74)), "z"),
        strand([(0.1, 0.78, 0.96), (0.155, 0.5, 0.0), (0.1, 0.78, -0.96)], 0.014, "ciecwa"),
        turned([(0.018, 0), (0.018, 0.9), (0.045, 0.93), (0, 1.1)], "srebro", at=(0.17, 0.52, 0), sides=5),
        sweep(curve([(-0.12, 0.46, 0), (-0.28, 0.4, 0), (-0.3, 0.24, 0), (-0.13, 0.18, 0)], 9), 0.024, "stal", sides=5), claw(0.15, 0.9).turn(z=170).move(-0.13, 0.38, 0),
    )


def heavycrossbow():
    """A siege piece: a double bow of straight star rays, a windlass turned by a wind rose, white fur in rings on the butt."""
    ray2 = lambda l, w: poly([(0, w), (0.2, w * 0.95), (l, 0.0), (0.2, -w * 0.95), (0, -w)])
    big, low = ray2(1.24, 0.18), ray2(0.74, 0.15)
    arm = lambda p, t, a, y: plate(affinity.translate(affinity.rotate(p, a, origin=(0, 0)), 0, y), t, "noc", bevel=0.036, edge="srebro", sharp=False, rim=t * 0.4).turn(y=-90)
    tipz, tipy = 1.24 * math.cos(math.radians(-20)), 1.5 + 1.24 * math.sin(math.radians(-20))
    wheel = join(compass((0.3, 0.2) * 4, 0.1, 0.05), torus(0.17, 0.022, "stal", axis="z", n=12, sides=5))
    return join(
        furbutt([(-0.33, -0.76, 0), (-0.26, -0.56, 0), (-0.11, -0.34, 0), (-0.03, -0.16, 0)], [0.235, 0.225, 0.2, 0.165, 0.125], 9, 0.7),
        cuff(0, 0.13, 0.2, 8, 1, 0.4).scale(1.1, 1, 0.86).turn(z=-28).move(-0.06, -0.2, 0), cuff(0, 0.19, 0.22, 8, 1, 0.35).scale(1.08, 1, 0.8).turn(z=-24).move(-0.22, -0.47, 0),
        sweep(line((-0.03, -0.2, 0), (-0.03, 0.3, 0), 3), 0.108, "futerko", sides=10), furred(line((-0.03, -0.12, 0), (-0.03, 0.28, 0), 3), 0.108, 0.12, seed=6),
        slab(poly([(0.11, 0.24), (0.11, 1.62), (-0.1, 1.56), (-0.17, 1.2), (-0.2, 0.44), (-0.14, 0.24)]), 0.125, "nocz", 0.035),
        slab(poly([(0.12, 0.26), (0.12, 0.42), (-0.21, 0.44), (-0.17, 0.26)]), 0.145, "stal", 0.03), slab(poly([(0.12, 0.92), (0.12, 1.04), (-0.2, 1.06), (-0.2, 0.94)]), 0.145, "stal", 0.03),
        turned([(0.225, -0.05), (0.26, 0), (0.255, 0.08), (0.22, 0.1)], "okucie", sides=10).scale(1, 1, 0.74).turn(z=-18).move(-0.33, -0.78, 0),
        plate(disc(0.225, 10), 0.015, "granat", bevel=0.0).scale(1, 0.74, 1).turn(x=90).turn(z=-18).move(-0.345, -0.825, 0),
        # the windlass
        turned([(0.12, -0.2), (0.15, -0.17), (0.1, -0.13), (0.1, 0.13), (0.15, 0.17), (0.12, 0.2)], "okucie", axis=(0, 0, 1), at=(0.04, 0.68, 0), sides=10),
        sweep(line((0.04, 0.68, -0.3), (0.04, 0.68, 0.3), 2), 0.045, "stal", sides=6), wheel.move(0.04, 0.68, 0.3), wheel.copy().scale(1, 1, -1),
        *[turned([(0.105, -0.03), (0.125, 0), (0.105, 0.03)], "ciecwa", axis=(0, 0, 1), at=(0.04, 0.68, z), sides=8) for z in (-0.06, 0.0, 0.06)],
        slab(box(0.1, 0.92, 0.16, 1.8), 0.05, "stal", 0.014), plate(box(0.155, 0.96, 0.175, 1.78), 0.02, "okucie", bevel=0),
        slab(poly([(0.14, 1.26), (0.22, 1.5), (0.14, 1.7), (-0.08, 1.78), (-0.17, 1.56), (-0.12, 1.22)]), 0.155, "okucie", 0.045), on_faces(rose(0.2, 0.05, 4, valley=0.26, back=False).move(0.02, 1.5, 0), 0.153),
        # the two bows, one over the other, a star at each end
        mirror(join(arm(big, 0.055, -20, 1.5), arm(low, 0.045, -36, 1.26).move(-0.0, 0, 0), sparks([(-0.36, 1.37, 0.06), (-0.62, 1.275, 0.045), (-0.86, 1.19, 0.035)]).turn(y=90).move(0.058, 0, 0),
                    compass((0.24, 0.2, 0.2, 0.2), 0.06, 0.08).turn(y=90).turn(x=20).move(0.0, tipy, tipz), out_z(socketed(0.32, 1.0), 34).move(0, 1.38, 0.52), out_z(socketed(0.28, 1.0), 46).move(0, 1.27, 0.82)).move(0.05, 0, 0), "z"),
        strand([(0.1, tipy, tipz), (0.18, 0.9, 0.0), (0.1, tipy, -tipz)], 0.018, "ciecwa"),
        turned([(0.022, 0), (0.022, 0.92), (0.055, 0.95), (0, 1.15)], "srebro", at=(0.195, 0.92, 0), sides=5),
        sweep(curve([(-0.17, 0.52, 0), (-0.36, 0.44, 0), (-0.38, 0.26, 0), (-0.14, 0.18, 0)], 9), 0.028, "stal", sides=5), claw(0.17, 0.9).turn(z=170).move(-0.17, 0.42, 0),
    )


# ------------------------------------------------------------------------------------------------ the other hand

SHIELD = [(-0.74, 0.62), (-0.5, 0.76), (0.0, 0.7), (0.5, 0.76), (0.74, 0.62), (0.74, 0.1), (0.62, -0.42), (0.36, -0.84), (0.0, -1.18), (-0.36, -0.84), (-0.62, -0.42), (-0.74, 0.1)]


def shield():
    """A heater of night sky with a great wind rose, a snow panther's pelt thrown over its shoulder."""
    out = path(SHIELD[:5], SHIELD[4:9], SHIELD[8:12] + SHIELD[:1])
    bulge = lambda x: 0.13 * (1 - (abs(x) / 0.76) ** 2)
    bow_ = lambda m: m.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.where(V[:, 2] > 0.001, bulge(V[:, 0]), 0)], 1))
    inner = out.buffer(-0.1, join_style=2)
    sky = [(-0.44, 0.2, 0.075), (0.44, 0.2, 0.075), (-0.34, -0.38, 0.065), (0.34, -0.38, 0.065), (0.0, -0.82, 0.07), (-0.5, 0.02, 0.05), (0.5, 0.02, 0.05), (0.18, -0.56, 0.035), (-0.16, -0.62, 0.035),
           (0.24, 0.24, 0.03), (-0.22, 0.26, 0.035), (0.44, -0.16, 0.03), (-0.46, -0.18, 0.03)]
    thorns = [((0.76, 0.1), -90), ((0.64, -0.42), -108), ((0.38, -0.84), -128)]
    face = join(
        bow_(slab(inner.buffer(0.03), 0.04, "granat", 0.015, back=False, strips=8)), bow_(slab(out.difference(inner), 0.075, "stal", 0.028, back=False, strips=8)),
        plate(out, 0.012, "okucie", bevel=0).move(0, 0, -0.01),
        rose(0.6, 0.09, 8, short=0.6, valley=0.23, back=False).move(0, -0.18, bulge(0.12) + 0.035),
        sparks(sky).warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + 0.042 + bulge(V[:, 0])], 1)),
        *[mirror(ray(0.16, 0.055, belly=0.15).turn(z=a).move(*p, 0.05)) for p, a in thorns], ray(0.26, 0.075, belly=0.12).turn(z=180).move(0, -1.12, 0.09),
    )
    # the mantle: a pad of fur over the shoulders, rows of long locks falling down it one over another
    top = path([(-0.8, 0.44), (-0.78, 0.68), (-0.5, 0.84), (0.0, 0.8), (0.5, 0.84), (0.78, 0.68), (0.8, 0.44)], [(0.8, 0.44), (0.4, 0.5), (0.0, 0.42), (-0.4, 0.5), (-0.8, 0.44)])
    hair = [bow_(slab(top, 0.12, "futro", 0.05, back=False, strips=8))]
    for k, (y, z, l, half, m) in enumerate(((0.56, 0.1, 0.36, 0.78, 20), (0.68, 0.125, 0.33, 0.76, 18), (0.8, 0.11, 0.3, 0.64, 14))):
        fr = []
        for i in range(m + 1):
            x = -half + 2 * half * i / m
            q = x / 0.8
            fr.append(((x, y - 0.12 * q ** 4 - (0.05 if k == 2 else 0) * (1 - q * q), z + bulge(x)), tuple(unit(v3(0.3 * q, 0.1, 1))), tuple(unit(v3(0.75 * q ** 3, -1, 0.02)))))
        hair.append(fringe(tuple(fr), l, False, 0.16, 0.06, 5 + k, 0.0))
    # and a crest of short ones along the edge
    ridge = curve([(-0.76, 0.36, 0), (-0.76, 0.62, 0), (-0.5, 0.8, 0), (0.0, 0.77, 0), (0.5, 0.8, 0), (0.76, 0.62, 0), (0.76, 0.36, 0)], 30)
    fr = []
    for i in range(25):
        p, d, _ = along(ridge, i / 24)
        nn = v3(-d[1], d[0], 0)
        fr.append((tuple(p + v3(0, 0, 0.07)), (0, 0, 1), tuple(unit(nn + v3(p[0] * 0.5, -0.1, 0)))))
    hair.append(fringe(tuple(fr), 0.17, False, -0.1, 0.05, 3, 0.0))
    tail = hide(0.34, 1.4, 2, curl=0.08, step=0.13).turn(z=9).move(0.76, 0.62, 0.2)
    m = join(face, *hair, tail, rose(0.15, 0.06, 4, valley=0.3, back=False).move(0.74, 0.52, 0.24), turned([(0.1, 0), (0.1, 0.05), (0.07, 0.07)], "okucie", sides=8).turn(x=90).move(0.74, 0.52, 0.17))
    m.V[:, 2] = np.maximum(m.V[:, 2], -0.022)
    return m.turn(y=90)


SEC = [(0.72, 0), (0.64, 0.5), (0.4, 0.86), (0, 1.0), (-0.4, 0.86), (-0.64, 0.5), (-0.72, 0), (-0.64, -0.5), (-0.4, -0.86), (0, -1.0), (0.4, -0.86), (0.64, -0.5)]


def quiver():
    """The panther's hide rolled into a quiver: a waist drawn in by a belt, thick white cuffs, a collar of night cut into points."""
    rad = lambda y: float(np.interp(y, [-1.05, -0.8, -0.3, 0.1, 0.62], [0.24, 0.285, 0.235, 0.285, 0.33]))
    body = sweep(line((0, -1.05, 0), (0, 0.62, 0), 9), lambda t: rad(-1.05 + 1.67 * t), "futerko", sides=14, caps=(True, False))
    skin = join(body, furred(line((0, -1.05, 0), (0, 0.62, 0), 9), lambda t: rad(-1.05 + 1.67 * t), 0.165, 0.4, seed=11, frm=0.16, to=0.86, lift=1.02)).scale(0.72, 1, 1)
    fl = lambda m: m.scale(0.76, 1, 1)
    flap = slab(poly([(-0.33, 0.6), (0.33, 0.6), (0.33, 0.4), (0.19, 0.32), (0, 0.0), (-0.19, 0.32), (-0.33, 0.4)]), 0.028, "granat", 0.012, back=False, strips=6)
    trim = slab(poly([(-0.33, 0.42), (-0.19, 0.34), (0, 0.04), (0.19, 0.34), (0.33, 0.42), (0.33, 0.35), (0.21, 0.28), (0, -0.07), (-0.21, 0.28), (-0.33, 0.35)]), 0.042, "stal", 0.012, back=False, strips=6)
    front = join(flap, trim, rose(0.17, 0.045, 4, valley=0.26, back=False).move(0, 0.34, 0.028), sparks([(-0.17, 0.45, 0.035), (0.17, 0.45, 0.035)]).move(0, 0, 0.03))
    front = front.turn(y=90).move(0.262, 0, 0).warp(lambda V: np.stack([V[:, 0] - 0.27 * (1 - np.sqrt(np.maximum(0, 1 - (V[:, 2] / 0.345) ** 2))) + 0.06 * (V[:, 1] - 0.5), V[:, 1], V[:, 2]], 1))
    arrow = join(sweep(line((0, 0.3, 0), (0, 1.02, 0), 2), 0.018, "rzemien", sides=4), ring(plate(poly([(0.0, 0.64), (0.09, 0.72), (0.095, 0.98), (0.0, 0.94)]), 0.009, "pioro", bevel=0), 3),
                 turned([(0.02, 0.96), (0.05, 1.02), (0, 1.22)], "nocz", sides=4, smooth=False, e=0.5))
    places = ((0.02, 0.0, 0.1), (0.07, 0.13, 0.0), (-0.07, 0.14, 0.05), (0.08, -0.13, 0.04), (-0.07, -0.12, -0.02), (0.0, 0.25, -0.04), (0.01, -0.25, 0.02))
    belt = [(0.31 * 0.76 * math.cos(a), -0.3 + 0.18 * math.sin(a), 0.31 * math.sin(a)) for a in [TAU * i / 16 for i in range(16)]]
    return join(
        skin, sweep(belt, 0.05, "rzemien", sides=6, flat=0.4, closed=True, up=(1, 0, 0)),
        *[join(slab(box(-0.075, -0.06, 0.075, 0.06), 0.02, "stal", 0.01, back=False), rose(0.075, 0.03, 4, valley=0.3, light="gwiazda", dark="gwiazda", back=False).move(0, 0, 0.02)).turn(y=q).move(0.235 if q > 0 else -0.235, -0.3, 0) for q in (90, -90)],
        # white fur: a collar turned out, a thick cuff over the foot
        fl(cuff(0.52, 0.3, 0.3, 11, 2, 0.35, 0.36)), fl(cuff(-0.7, 0.25, 0.32, 10, 2, 0.32, 0.4)),
        fl(turned([(0.31, 0.5), (0.37, 0.53), (0.365, 0.62), (0.345, 0.66), (0.29, 0.62)], "stal", sides=14)), fl(plate(disc(0.32, 12), 0.01, "okucie", bevel=0).turn(x=90).move(0, 0.6, 0)),
        front, front.copy().turn(y=180),
        # the foot: a cup of night that ends in a ray
        fl(turned([(0.24, 0), (0.28, -0.03), (0.27, -0.14), (0.2, -0.24), (0.08, -0.3), (0, -0.31)], "granat", at=(0, -0.96, 0), sides=12)), fl(turned([(0.27, -0.05), (0.3, -0.02), (0.3, 0.03), (0.27, 0.06)], "stal", at=(0, -1.0, 0), sides=12)),
        copies(arrow, [lambda c, p=p: c.turn(y=40 * p[1] * 9).turn(x=p[1] * 22, z=-p[0] * 40).move(p[0], p[2] - 0.02, p[1]) for p in places]),
        # its tail still hangs on one flank
        ball(0.055, "stal", at=(0, 0.36, 0.34), sides=6, rings=4),
        cattail([(0, 0.36, 0.34), (0, 0.16, 0.44), (0, -0.2, 0.46), (0, -0.55, 0.43), (0, -0.8, 0.52), (0, -0.86, 0.66)], 0.062, n=15, step=0.115, r0=0.6, r1=1.3, seed=6),
    )


def tome():
    W, H, D = 0.41, 0.53, 0.14
    cover = box(-W, -H, W, H)
    diamond = path([(0, 0.42), (0.1, 0.24), (0.25, 0.0)], [(0.25, 0.0), (0.1, -0.24), (0, -0.42)], [(0, -0.42), (-0.1, -0.24), (-0.25, 0.0)], [(-0.25, 0.0), (-0.1, 0.24), (0, 0.42)])
    board_ = plate(cover, 0.034, "futerko", bevel=0.016, edge="okucie", sharp=False, rim=0.02)
    corner = slab(poly([(W + 0.014, H + 0.014), (W - 0.24, H + 0.014), (W - 0.1, H - 0.1), (W + 0.014, H - 0.24)]), 0.024, "stal", 0.014)
    free = box(-W + 0.03, -H + 0.03, W - 0.04, H - 0.03).difference(diamond.buffer(0.035)).difference(unary_union([Point(x * W, y * H).buffer(0.19) for x in (1, -1) for y in (1, -1)]))
    ringp = disc(0.19, 24, hole=0.17)
    face = join(
        spots(scatter(free, 0.105, 7, 0.44), 0.002, 7), slab(diamond, 0.016, "granat", 0.006, back=False), slab(diamond.buffer(0.022, join_style=2).difference(diamond.buffer(-0.006)), 0.026, "stal", 0.01, back=False),
        mirror(mirror(corner, "x"), "y"), *[turned([(0.032, 0), (0.026, 0.02), (0, 0.03)], "gwiazda", sides=7).turn(x=90).move(x * (W - 0.075), y * (H - 0.075), 0.022) for x in (1, -1) for y in (1, -1)],
        slab(ringp, 0.026, "cien", 0.007, back=False), compass((0.3, 0.12, 0.19, 0.12, 0.3, 0.12, 0.19, 0.12), 0.05, 0.05, back=False).move(0, 0, 0.018),
        turned([(0.04, 0), (0.03, 0.02), (0, 0.03)], "gwiazda", sides=8).turn(x=90).move(0, 0, 0.05),
        sparks([(0, 0.35, 0.035), (0, -0.35, 0.035), (0.12, 0.14, 0.022), (-0.12, 0.14, 0.022), (0.12, -0.14, 0.022), (-0.12, -0.14, 0.022)]).move(0, 0, 0.018),
    )
    clasp = join(slab(box(W - 0.13, -0.085, W + 0.05, 0.085), 0.022, "okucie", 0.012), rose(0.1, 0.03, 4, valley=0.4, back=False).move(W - 0.05, 0, 0.022), turned([(0.03, 0), (0.024, 0.02), (0, 0.03)], "gwiazda", sides=7).turn(x=90).move(W - 0.05, 0, 0.044))
    fluff = [pelt(D + 0.035, 0.25, 9, 0.16, 0.035, 2 + i % 2).turn(y=20 * i).move(-W, y, 0) for i, y in enumerate((0.5, 0.25, 0.0, -0.25))]
    return join(
        copies(board_, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]),
        plate(box(-W + 0.03, -H + 0.035, W - 0.045, H - 0.035), D - 0.03, "kartki", bevel=0),
        # a spine of white fur between bands
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.028, "futro", sides=12), *fluff,
        copies(turned([(D + 0.02, -0.045), (D + 0.075, -0.03), (D + 0.075, 0.03), (D + 0.02, 0.045)], "okucie", sides=12, e=0.8), [dict(move=(-W, y, 0)) for y in (-0.49, -0.245, 0.0, 0.245, 0.49)]),
        face.move(0, 0, D + 0.034), face.copy().turn(y=180),
        slab(box(W - 0.03, -0.065, W + 0.05, 0.065), D + 0.045, "rzemien", 0.02),
        clasp.move(0, 0, D + 0.036), clasp.copy().scale(1, 1, -1),
        # a star for a bookmark
        sweep(line((-0.12, -0.45, 0.02), (-0.12, -0.58, 0.02), 2), 0.016, "wstega", sides=4), compass((0.05, 0.045, 0.08, 0.045), 0.016, 0.02).move(-0.12, -0.6, 0.02),
    )


def orb():
    """The night in a globe: it rests in a silver crescent with four spires, two tails are wound round its foot."""
    R = 0.33
    y = 0.1
    spire = join(plate(path([(0.2, -0.27), (0.36, -0.2), (0.45, -0.02), (0.43, 0.16)], [(0.43, 0.16), (0.38, 0.0), (0.31, -0.14), (0.18, -0.2)]), 0.035, "stal", bevel=0.025, edge="srebro"),
                 ray(0.32, 0.045, belly=0.3).move(0.43, 0.08, 0), compass((0.08, 0.07, 0.08, 0.07), 0.024, 0.03).move(0.43, 0.15, 0))
    wrap = lambda a0, turns, r0, r1, y0, y1: [(q * math.cos(a), h, q * math.sin(a)) for a, q, h in ((math.radians(a0 + 360 * turns * t), r0 + (r1 - r0) * t, y0 + (y1 - y0) * t) for t in np.linspace(0, 1, 9))]
    return join(
        ball(R, "niebo", at=(0, y, 0), sides=20, rings=12),
        copies(_spark(), [lambda m, d=d, k=k: m.scale(k).turn(x=-90).point(unit(d), v3(0, y, 0) + unit(d) * (R + 0.002)) for d, k in
                          (((1, 0.35, 0.25), 1.2), ((1, 0.8, -0.5), 0.7), ((1, 0.1, -0.45), 0.8), ((0.5, 0.9, 0.5), 0.8), ((0.2, 0.3, 1), 1.1), ((-1, 0.4, 0.2), 1.2), ((-0.6, 0.8, -0.5), 0.8), ((0.1, 0.2, -1), 1.1), ((1, -0.15, 0.55), 0.6))]),
        ring(spire, 4, start=45),
        turned([(0.0, -0.4), (0.12, -0.4), (0.16, -0.34), (0.12, -0.28), (0.2, -0.22), (0.24, -0.16)], "okucie", sides=12),
        # one tail white, one spotted
        cattail(wrap(150, 1.02, 0.24, 0.31, -0.27, -0.2), 0.082, n=18, sides=8, r0=0.8, r1=1.15, mat="futro"),
        cattail(wrap(60, -1.05, 0.28, 0.36, -0.32, -0.25), 0.076, n=18, sides=8, step=0.105, r0=0.8, r1=1.2, seed=3, only=lambda p: math.hypot(p[0], p[2]) > 0.27),
        cuff(-0.2, 0.2, 0.17, 10, 1, 0.75),
        # it stands on the points of a star
        ring(ray(0.36, 0.06, belly=0.2).turn(z=-104).move(0.05, -0.36, 0), 4),
    )


def relic():
    """A monstrance of the pole star: a claw behind glass in a ring of eight rays, its handle in white fur, a tail swinging from it."""
    y = 0.2
    sun = join(
        slab(disc(0.2, 20, hole=0.14), 0.06, "stal", 0.02),
        *[ray(l, 0.062, belly=0.12, flat=0.8).move(0, 0.17, 0).turn(z=-45 * i) for i, l in enumerate((0.26, 0.18) * 4)],
        *[ray(0.09, 0.03, belly=0.12).move(0, 0.18, 0).turn(z=-45 * i - 22.5) for i in range(8)],
        ball(0.15, "niebo", sides=14, rings=8).scale(1, 1, 0.4),
        on_faces(join(claw(0.17, 1.0).move(-0.015, -0.085, 0).scale(1, 1, 0.5), sparks([(-0.07, 0.05, 0.025), (0.07, -0.05, 0.025)])), 0.052),
        *[turned([(0.017, 0), (0, 0.018)], "gwiazda", sides=5).turn(x=90).move(0.17 * math.cos(a), 0.17 * math.sin(a), s * 0.058) if s > 0 else None for a in [TAU * i / 8 for i in range(8)] for s in (1,)],
    )
    return join(
        sun.turn(y=90).move(0, y, 0),
        grip(-0.42, -0.12, 0.066, "futro"), *[cuff(q, 0.062, 0.11, 7, 1, 0.45, thick=0.03) for q in (-0.12, -0.22, -0.32)], hoop(0.066, -0.42, 0.05, "okucie", 0.03),
        turned([(0.06, 0), (0.11, 0.03), (0.08, 0.08), (0.05, 0.12)], "okucie", at=(0, -0.13, 0), sides=8), ray(0.13, 0.05, belly=0.2).turn(z=180).move(0, -0.42, 0),
        cattail([(0, -0.1, 0.06), (0, -0.14, 0.2), (0, -0.28, 0.32), (0, -0.46, 0.32), (0, -0.55, 0.18), (0, -0.52, 0.06)], 0.062, n=16, step=0.1, r0=0.5, r1=1.35, seed=5),
    )


# ------------------------------------------------------------------------------------------------ rarity

def spur_():
    """A ray of a star: slim, four-sided, bent a little."""
    m = sweep(curve([(0, 0, 0), (-0.03, 0.24, 0), (0.0, 0.62, 0), (0.11, 1.0, 0)], 5), [0.05, 0.12, 0.085, 0.045, 0], "srebro", sides=4, up=(0, 0, 1), caps=(False, False), smooth=False, e=lambda t: 0.9 - 0.5 * t)
    for i in range(len(m.F)):
        if i % 4 in (1, 2):
            m.M[i] = "ostrze"
    return m


def noble_():
    """A silver ray with a bright stone at its root and two small rays crossing it."""
    m = sweep(curve([(0, 0.05, 0), (-0.03, 0.3, 0), (0.0, 0.64, 0), (0.12, 1.0, 0)], 5), [0.06, 0.115, 0.08, 0.042, 0], "srebro", sides=4, up=(0, 0, 1), caps=(False, False), smooth=False, e=lambda t: 0.9 - 0.5 * t)
    for i in range(len(m.F)):
        if i % 4 in (1, 2):
            m.M[i] = "cien"
    cross = turned([(0, -0.27), (0.055, 0), (0, 0.27)], "srebro", sides=4, smooth=False).turn(z=90).move(-0.04, 0.27, 0)
    stone_ = turned([(0, -0.17), (0.135, 0), (0, 0.17)], "gwiazda", sides=4, smooth=False).move(-0.04, 0.27, 0)
    return join(m, cross, stone_)


MOTIF = dict(spur=spur_, noble=noble_, trim="srebro", gem="gwiazda", glow="gwiazda", cloth="wstega")
SPOTS = {
    "sword1h": dict(blade=[(0.98, -0.17, 0.17, 0.058), (1.6, -0.19, 0.16, 0.05), (2.1, -0.18, 0.18, 0.045), (2.5, -0.16, 0.16, 0.042), (3.02, 0, 0, 0.01)], guard=0.47, r=0.095, neck=0.34, guard_t=0.12),
    "saber1h": dict(blade=saber_stations(), guard=0.5, r=0.1, neck=0.33, guard_t=0.11),
    "sword2h": dict(blade=[(1.86, -0.19, 0.19, 0.055), (2.7, -0.18, 0.18, 0.055), (3.7, -0.13, 0.13, 0.055), (4.3, 0, 0, 0.01)], guard=1.08, r=0.095, neck=0.9, guard_t=0.13),
    "axe1h": dict(socket=1.34, r=0.095, cheek=0.17), "mace1h": dict(socket=1.12, r=0.095), "flail1h": dict(socket=0.72, r=0.1, centre=FLAIL, R=0.4),
    "scepter": dict(socket=1.06, r=0.07, centre=(0, 1.46, 0), R=0.3, wing_out=0.28, wing_y=1.28), "wand": dict(socket=0.9, r=0.062, hands=0.46), "axe2h": dict(socket=2.3, r=0.092, hands=1.2, cheek=0.18),
    "hammer2h": dict(socket=2.6, r=0.095, hands=1.24, cheek=0.27), "spear2h": dict(socket=2.62, r=0.09, hands=1.12, wing_y=2.74), "staff": dict(socket=2.24, r=0.092, hands=0.72),
    "runestaff": dict(socket=1.9, r=0.1, hands=0.72, wing_y=2.6), "holystaff": dict(socket=2.44, r=0.09, hands=0.72, wings=90, wing_out=0.36, wing_y=2.84, centre=(0, 3.26, 0)),
    "shortbow": dict(limb=limb_("shortbow"), r=0.1, string=(-0.42, 1.62)), "bow": dict(limb=limb_("bow"), r=0.1, string=(-0.52, 2.0)), "longbow": dict(limb=limb_("longbow"), r=0.085, string=(-0.48, 2.4)),
    "crossbow": dict(front=1.48, tip=(0.06, 0.8, 0.96), top=0.17, butt=0.15), "heavycrossbow": dict(front=1.74, tip=(0.05, 1.08, 1.16), top=0.2, butt=0.17),
    "shield": dict(outline=SHIELD, middle=(0.0, -0.1)), "tome": dict(face=0.196), "quiver": dict(rim=0.56, sink=0.7), "orb": dict(rim=-0.2, sink=0.8), "relic": dict(rim=-0.1, sink=0.75),
}
