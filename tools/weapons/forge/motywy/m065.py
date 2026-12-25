"""Tier 65, the sun tombs of the Scorched Wastes: scorched black metal split by embers, old gold cut into flat triangular sun rays and small
pyramids, everything held together by strips of tomb linen. Spur of the ornaments: a sun ray, flat and three-sided."""
import math

from geo import *
from mats import *

TIER = 65
MATS = {
    "zloto": metal("#a9742a", lo="#2f1b08", wear="#f6d383", engrave=0.3, scale=0.5, hammer=0.45, rough=0.32),
    "blask": metal("#cf9434", lo="#5a350f", wear="#ffe6a4", hammer=0.25, rough=0.24),
    "jasne": metal("#e0a030", lo="#7a4a10", wear="#ffd978", edge="#ffe49a", hammer=0.1, rough=0.28),
    "czern": metal("#2f2721", lo="#0c0907", wear="#92785a", engrave=0.25, scale=0.6, hammer=0.6, rough=0.46),
    "ryte": metal("#2b221b", lo="#33220f", wear="#8d6c40", edge="#d9cdb6", engrave=0.75, scale=0.42, hammer=0.3, rough=0.4),
    "stal": metal("#6d655c", lo="#201b18", wear="#cfc4b2", edge="#efe6d4", hammer=0.4, rough=0.34),
    "ostrze": metal("#ee6a10", lo="#9c2c07", wear="#ffb03a", edge="#ffe3a0", hammer=0.5, rough=0.36, metallic=0.25),
    "spalona": stone("#2b2521", lo="#0d0a08", wear="#8a7156", cracks=0.7, glow="#4e1d08", rough=0.6),
    "lupek": stone("#2b2521", lo="#0f0c0a", wear="#80694f", cracks=0.25, rough=0.65),
    "zar": gem("#ff7612", lo="#d8420a", core="#ffc850", veins=0.35, scale=0.7),
    "bursztyn": gem("#c2650c", lo="#3c1503", core="#ffcf5e", veins=0.4, scale=0.55),
    "iskra": gem("#ffab2e", lo="#e05a08", core="#fff2b8", veins=0.6, scale=0.8),
    "plotno": cloth("#c39c66", lo="#5e4227", wear="#ecd09a", weave=0.4),
    "stare": cloth("#96754a", lo="#3f2b18", wear="#bfa478", weave=0.4),
    "owijka": leather("#a5834f", lo="#2f2116", wear="#dcc08a", wrap=0.12, grain=0.25),
    "drzewce": wood("#33271f", lo="#0f0b09", wear="#7a6146"),
    "skora": leather("#33251c", lo="#100b08", wear="#7d6046", grain=0.4),
    "lotka": feather("#4a3b2e", lo="#1c1510", tip="#a08a6a"),
    "kartki": paper("#c9ae7c", lo="#7a5c34"),
    "ciecwa": leather("#8a7350", lo="#4a3a26", grain=0.1),
}
for _k, _d in dict(zloto=1.05, blask=0.95, czern=0.7, ryte=1.15, spalona=1.1, lupek=0.6, plotno=0.65, stare=0.5, owijka=0.75, drzewce=0.4, skora=0.45, bursztyn=1.2, zar=0.9).items():
    MATS[_k]["density"] = _d
LOOK = 35  # degrees: discs of one-handed things look between the cheek (+Z) and forwards (+X)


# ------------------------------------------------------------------------------------------------ parts

band_ = shared(band)
turned_ = shared(turned)


def gold(y, r, h=0.08, mat="zloto", **kw):
    return band_(r, 0, h, mat, sides=9, **kw).move(0, y, 0)


def tasma(C, N, A, w, mat, lift=0.018):
    """A strip lying on something: centre points, normals out of the surface, directions of its width. Its underside is left out."""
    C, N, A = (np.asarray(q, float) for q in (C, N, A))
    n = len(C)
    W = np.array([w(i / (n - 1)) if callable(w) else w for i in range(n)])[:, None]
    V = np.concatenate([C - A * W / 2 - N * 0.004, C - A * W * 0.4 + N * lift, C + A * W * 0.4 + N * lift, C + A * W / 2 - N * 0.004])
    al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    m, F, U, E = Mesh(), [], [], []
    for i in range(n - 1):
        for k in range(3):
            f = [k * n + i, (k + 1) * n + i, (k + 1) * n + i + 1, k * n + i + 1]
            q = [(float(W[j, 0]) * s, al[j]) for s, j in ((k / 3, i), ((k + 1) / 3, i), ((k + 1) / 3, i + 1), (k / 3, i + 1))]
            F.append(f), U.append(q), E.append([0.8] * 4)
    m.add(V, F, U, E, mat)
    f = m.F[1]
    if np.dot(np.cross(m.V[f[1]] - m.V[f[0]], m.V[f[2]] - m.V[f[0]]), N[0]) < 0:
        m.flip()
    return m


def wind(P, r, t0, t1, turns, w, mat="plotno", flat=1.0, sides=7, seed=0, wob=0.25, lift=0.018, phase=0.0):
    """A strip wound round a path in the XY plane from share t0 to t1 of it: linen, uneven as if by hand (wob), or a gold spiral."""
    P = np.array([v3(*p) for p in P])
    al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    L = al[-1]
    at = lambda t: np.array([np.interp(t * L, al, P[:, k]) for k in range(3)])
    rng = random.Random(seed)
    n = max(3, int(round(turns * sides)) + 1)
    a1, a2, a3 = (rng.uniform(0, 6) for _ in range(3))
    C, N, A = [], [], []
    for i in range(n):
        s = i / (n - 1)
        t = t0 + (t1 - t0) * s
        t += (t1 - t0) / max(1, turns) * 0.16 * wob * 4 * math.sin(i * 2.4 + a1) * (0 < i < n - 1) * 0.5
        d = unit(at(min(1, t + 0.02)) - at(max(0, t - 0.02)))
        x = v3(-d[1], d[0], 0)
        a = TAU * turns * s + math.radians(phase)
        q = r(t) if callable(r) else r
        nn = x * math.cos(a) + v3(0, 0, 1) * math.sin(a)
        C.append(at(t) + x * math.cos(a) * q + v3(0, 0, 1) * math.sin(a) * q * flat)
        N.append(nn), A.append(d)
    return tasma(C, N, A, lambda s: w * (1 + wob * math.sin(s * turns * 5 + a2) * math.cos(s * 9 + a3)), mat, lift)


def linen(y0, y1, r, turns, w=0.12, seed=0, mat="plotno"):
    """Linen wound round a straight haft."""
    return wind([(0, y0, 0), (0, y1, 0)], r, 0.0, 1.0, turns, w, mat, seed=seed)


@shared
def strip(k):
    """One torn strip of linen a stud long, hanging down from the origin."""
    q = [[(0, 0, 0), (0.07, -0.3, 0.04), (-0.04, -0.64, -0.03), (0.08, -1, 0.02)], [(0, 0, 0), (-0.05, -0.33, -0.04), (0.06, -0.7, 0.04), (-0.05, -1, 0)],
         [(0, 0, 0), (0.05, -0.36, 0.02), (0.1, -0.7, -0.04), (0.0, -1, 0.02)]][k % 3]
    w = [[0.05, 0.07, 0.055, 0.075, 0.05, 0.045, 0.004], [0.045, 0.055, 0.07, 0.045, 0.06, 0.028, 0.004], [0.05, 0.075, 0.05, 0.06, 0.03, 0.04, 0.004]][k % 3]
    return ribbon(curve(q, 7), w, "plotno" if k < 3 else "stare", t=0.01, side=(0.9, 0.1, 0.45 if k % 2 else -0.45))


def rag(l, n=2, lean=30, spread=26, w=1.0, k=0):
    """Loose ends: n strips from the origin fanned round `lean` degrees from -Y towards +X."""
    out = []
    for i in range(n):
        s = i / max(1, n - 1) - 0.5
        q = l * (1 - 0.3 * ((i * 2 + k) % 3) / 2)
        out.append(strip((i + k) % 3 + (3 if i % 2 else 0)).scale(q ** 0.5 * w, q, q ** 0.5 * w).turn(z=lean + spread * s).move(0, 0, 0.012 * i))
    return join(*out)


@shared
def ray(l, w, t=0.45, mat="zloto", b=0.12):
    """A sun ray along +Y: flat, three-sided, with a ridge down each face; the root reaches b back. t = thickness against the width."""
    return turned([(0, -b * l), (w, 0), (0, l)], mat, sides=4, flat=t, smooth=False, e=0.75)


@shared
def flame(l, w, s=1, mat="zloto", t=0.5):
    """A wavy sun ray along +Y."""
    return sweep(curve([(0, 0, 0), (0.1 * l * s, 0.32 * l, 0), (-0.07 * l * s, 0.66 * l, 0), (0.05 * l * s, l, 0)], 7), lambda q: w * (1 - q) ** 0.75 if q < 0.99 else 0, mat, sides=4,
                 flat=t, up=(0, 0, 1), caps=(False, False), smooth=False, e=0.8)


@shared
def chip(l, w, h, mat="blask", b=0.0):
    """Half a ray lying on a face (+Z), its underside left out."""
    m = Mesh()
    V = [(-w, 0, 0), (0, -b, 0), (w, 0, 0), (0, l, 0), (0, 0, h)]
    F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)] if b else [(0, 2, 4), (2, 3, 4), (3, 0, 4)]
    m.add(V, F, [[V[i][:2] for i in f] for f in F], [[0.55 if i != 4 else 1 for i in f] for f in F], mat, smooth=False)
    return m


@shared
def dome(R, h, mat="blask", rim="zloto", sides=14):
    """A sun's boss lying on a face: a dome in a turned rim, looking at +Z."""
    return join(turned([(R * 0.86, 0.0), (R * 0.8, h * 0.55), (R * 0.5, h * 0.9), (0, h)], mat, sides=sides, e=0.9),
                turned([(R * 1.1, 0), (R * 1.1, h * 0.3), (R * 0.98, h * 0.46), (R * 0.82, h * 0.3)], rim, sides=sides, e=0.7)).turn(x=90)


def vein(points, w, seed=0):
    """An ember crack on a face (+Z): jagged between the points, widest in the middle, running out to nothing."""
    rng = random.Random(seed)
    P = []
    for a, b in zip(points, points[1:]):
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        P += [a, a + d * rng.uniform(0.35, 0.6) + np.array([-d[1], d[0]]) * rng.choice((-1, 1)) * rng.uniform(0.1, 0.2)]
    P.append(np.array(points[-1], float))
    n = len(P)
    return plate(tooth(P, [max(0.003, w * math.sin(math.pi * (i + 0.15) / (n - 0.7)) ** 0.6 * rng.uniform(0.7, 1.1)) for i in range(n)]), 0.008, "zar", bevel=0, back=False)


def seam(points, w, z):
    """A burning seam down both faces of a blade: a long needle; z = how high it lies at every point."""
    m = plate(tooth(points, w), 0.004, "zar", bevel=0, back=False)
    ys = [q[1] for q in points]
    m.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.interp(V[:, 1], ys, z)], 1))
    return both_(m)


def both_(m):
    c = m.copy()
    c.V[:, 2] *= -1
    return join(m, c.flip())


def fan(piece, r, n, start=0.0, arc_=360.0):
    """n pieces standing round the Z axis at radius r."""
    return ring(piece.move(0, r, 0), n, axis="z", start=start, arc=arc_)


def knob(r, n=6, l=0.6, w=0.36):
    """A little sun for the end of something: a ball with rays round it (in the XY plane)."""
    return join(ball(r, "blask", sides=9, rings=6), fan(ray(r * (0.2 + l), r * w, 0.7), r * 0.9, n))


@shared
def pyramid(r, l, mat="czern"):
    """The foot of a haft, looking down: a square gold collar, a pyramid of black stone in gold edges."""
    c = [(r * 1.15 * math.cos(math.radians(a)), r * 1.15 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]
    return join(turned([(r * 0.8, 0.12), (r * 1.0, 0.06), (r * 1.45, 0.02), (r * 1.55, -0.05), (r * 1.1, -0.07)], "zloto", sides=4, phase=45, smooth=False, e=0.7),
                turned([(r * 1.3, -0.05), (0, -l)], mat, sides=4, phase=45, smooth=False),
                *[sweep([v3(x * 1.16, -0.05, z * 1.16), v3(0, -l * 1.03, 0)], [r * 0.17, r * 0.12], "zloto", sides=4, caps=(False, True)) for x, z in c],
                ring(ray(r * 0.95, r * 0.42, 0.45).turn(z=-160).move(r * 1.05, 0.04, 0), 4))


def foot(y, r=0.13, l=0.28):
    return pyramid(r, l).move(0, y, 0)


@shared
def grip(a, b, r=0.1):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, "owijka", sides=10, caps=(False, False))


def haft(r, *parts, sides=9):
    """A haft of stretches [(from, to, material), ...]; wound linen lies a little proud."""
    return join(*[sweep(line((0, a, 0), (0, b, 0), 2), r + (0.012 if m == "owijka" else 0), m, sides=sides, caps=(False, False)) for a, b, m in parts])


def both(m):
    return join(m, m.copy().turn(y=180))


def slab(shape, t, mat, z=0.0, bevel=0.02, edge=None, **kw):
    return plate(shape, t, mat, bevel=bevel, edge=edge, sharp=False, rim=max(0.004, t - bevel * 0.8), **kw).move(0, 0, z)


def moon(r, d, a0, a1, n=13, tip=0.0):
    """An axe's moon: outer arc of radius r about the origin, inner side hollowed by d in the middle."""
    o = [(p[0], p[1]) for p in arc((0, 0, 0), r, a0, a1, n)]
    i = []
    for k in range(1, n - 1):
        s = k / (n - 1)
        a = math.radians(a1 + (a0 - a1) * s)
        q = r - d * math.sin(math.pi * s) ** 0.7
        i.append((q * math.cos(a), q * math.sin(a)))
    return poly(o + i)


# ------------------------------------------------------------------------------------------------ one hand

# an obelisk stood on a waist: steps at the shoulder, straight sides, a second pair of steps, a pyramid for a point
SWORD = [(0.56, -0.13, 0.13, 0.07), (0.72, -0.2, 0.2, 0.066), (0.96, -0.2, 0.2, 0.062), (1.02, -0.145, 0.145, 0.06), (1.86, -0.165, 0.165, 0.055), (1.93, -0.235, 0.235, 0.055),
         (2.36, -0.22, 0.22, 0.046), (3.02, 0, 0, 0.008)]


def sword1h():
    arm = poly([(0.08, 0.36), (0.26, 0.37), (0.44, 0.3), (0.6, 0.27), (0.6, 0.36), (0.46, 0.42), (0.3, 0.52), (0.16, 0.6), (0.08, 0.6)])
    return join(
        grip(-0.36, 0.34), gold(-0.35, 0.1, 0.07), gold(0.33, 0.1, 0.07),
        knob(0.14, 7, 0.62).move(0, -0.47, 0), copies(dome(0.07, 0.04), [dict(move=(0, -0.47, 0.115)), dict(turn=(0, 180, 0), move=(0, -0.47, -0.115))]),
        mirror(slab(arm, 0.07, "zloto", bevel=0.03)), mirror(knob(0.082, 5, 0.75, 0.42).turn(z=-36).move(0.64, 0.3, 0)),
        blade(SWORD, "ryte", edge="stal", bevel=0.34),
        seam([(0, 0.6), (0, 1.0), (0, 1.8), (0, 2.05), (0, 2.5), (0, 2.86)], [0.05, 0.075, 0.06, 0.09, 0.05, 0.004], [0.069, 0.061, 0.056, 0.054, 0.04, 0.02]),
        # the rising sun over the guard
        both(join(dome(0.115, 0.07).move(0, 0.47, 0.07), *[chip(l, 0.035, 0.03, b=0.1).turn(z=a).move(0, 0.52, 0.058) for l, a in ((0.44, 13), (0.44, -13), (0.3, 32), (0.3, -32))])),
        both(chip(0.36, 0.09, 0.028, "zloto", b=0.12).move(0, 2.14, 0.044)),
    )


def saber_stations():
    st = []
    for i in range(14):
        s = i / 13
        c = 0.02 + 0.3 * math.sin(2.3 * s) - 0.66 * s ** 2.2
        w = 0.105 + 0.085 * math.sin(min(1, s / 0.72) * math.pi / 2) ** 2 if s < 0.74 else 0.19 * (1 - ((s - 0.74) / 0.26) ** 1.6)
        st.append((0.5 + 2.52 * s, c - w, c + w, 0.056 * (1 - 0.55 * s)))
    for k, d in ((7, 0.1), (8, 0.05)):  # a step on the back
        st[k] = (st[k][0], st[k][1] - d, *st[k][2:])
    return st


def saber1h():
    st = saber_stations()
    mid = lambda i, f: (st[i][1] + (st[i][2] - st[i][1]) * f, st[i][0])
    bow_ = curve([(0.06, 0.42, 0), (0.33, 0.33, 0), (0.45, 0.08, 0), (0.36, -0.22, 0), (0.06, -0.36, 0)], 11)
    vine = tooth([mid(i, 0.24) for i in range(1, 9)], [0.05, 0.04, 0.03, 0.05, 0.035, 0.03, 0.035, 0.004])
    return join(
        grip(-0.34, 0.34), linen(-0.3, 0.32, 0.098, 4, 0.1, 3),
        turned([(0.09, 0.06), (0.13, 0.0), (0.12, -0.05), (0.06, -0.12), (0, -0.14)], "zloto", at=(0, -0.36, 0), sides=9),
        sweep(bow_, [0.045, 0.06, 0.05, 0.045, 0.045, 0.04], "zloto", sides=6, flat=1.5, up=(0, 0, 1)),
        turned([(0.1, 0), (0.17, 0.02), (0.15, 0.07), (0.12, 0.1), (0.15, 0.13), (0.15, 0.26), (0.12, 0.28)], "zloto", at=(0, 0.34, 0), sides=10, flat=0.85),
        flame(0.42, 0.075, -1).turn(z=62).move(-0.08, 0.4, 0),
        blade(st, "ryte", edge="ostrze", single=True, bevel=0.62), both(dome(0.08, 0.05).move(0.0, 0.47, 0.12)),
        plate(vine, 0.062, "zloto", bevel=0.0), ray(0.3, 0.07, 0.6).turn(z=62).move(*mid(7, 0.12), 0),
        rag(0.3, 2, 28, 34, 0.9).move(0.07, 0.02, 0.09), rag(0.22, 1, 20, 0, 0.8, 1).move(0.08, 0.2, 0.09),
    )


def axe1h():
    y = 1.76
    b = affinity.translate(moon(0.94, 0.4, -66, 48), -0.04, -0.02)
    return join(
        haft(0.09, (-0.36, 0.42, "owijka"), (0.4, 2.0, "drzewce")), foot(-0.3, 0.14, 0.24),
        gold(0.44, 0.1, 0.09), gold(1.3, 0.1, 0.1), gold(1.42, 0.1, 0.06), linen(0.52, 1.24, 0.092, 5, 0.13, 1),
        rag(0.42, 2, 34, 22).move(0.08, 1.18, 0.05), rag(0.34, 1, 26, 0, 1, 2).move(0.08, 0.76, 0.05),
        # the moon rides on three rays of the sun in the socket
        plate(b, 0.06, "ryte", bevel=0.1, edge="ostrze").move(0, y, 0),
        slab(poly([(0.05, 0.2), (0.3, 0.14), (0.56, 0.2), (0.5, 0.0), (0.46, -0.24), (0.27, -0.16), (0.05, -0.2)]), 0.035, "spalona", bevel=0.0).move(0, y, 0), both_(join(vein([(0.2, 0.12), (0.34, 0.06), (0.5, 0.14)], 0.05, 3), vein([(0.3, -0.12), (0.4, -0.04), (0.46, -0.2)], 0.05, 5)).move(0, y, 0.035)),
        *[ray(l, 0.075, 0.95).turn(z=-a).move(0.1, y, 0) for l, a in ((0.72, 62), (0.74, 94), (0.78, 128))],
        turned([(0.11, -0.22), (0.15, -0.18), (0.15, 0.18), (0.11, 0.22)], "zloto", at=(0, y, 0), sides=8),
        both(join(dome(0.15, 0.09), fan(chip(0.11, 0.035, 0.03), 0.15, 10)).move(0, y, 0.12)),
        # flames of the crown behind
        flame(0.6, 0.1, -1).turn(z=68).move(-0.1, y + 0.08, 0), ray(0.36, 0.075, 0.6).turn(z=118).move(-0.1, y - 0.08, 0), ray(0.34, 0.08, 0.8).move(0, y + 0.2, 0),
    )


def globe(R, c, tilt, belt, up="zloto", low="czern", sides=12):
    """A ball of two shells with embers showing in the gap."""
    w = belt / R
    top = [(R * math.cos(a), R * math.sin(a)) for a in np.linspace(w, math.pi / 2, 5)]
    m = join(ball(R * 0.95, "zar", sides=sides, rings=8), turned([(R * 0.88, top[0][1] - 0.012), *top], up, sides=sides),
             turned([(-0.0 + q, -h) for q, h in top[::-1]] + [(R * 0.88, -top[0][1] + 0.012)], low, sides=sides),
             *[torus(math.cos(w * 1.25) * (R + 0.004), 0.026, "zloto", at=(0, s * R * math.sin(w * 1.25), 0), n=sides, sides=4) for s in (1, -1)])
    return m.turn(z=tilt).move(*c)


def quills(c, R, dirs, piece, tilt=0):
    """Copies of a piece standing on a ball at [(longitude, latitude), ...]."""
    out = []
    for a, b in dirs:
        a, b = math.radians(a), math.radians(b)
        d = rot(z=tilt) @ v3(math.cos(b) * math.cos(a), math.sin(b), math.cos(b) * math.sin(a))
        out.append(lambda m, d=d: m.point(d, v3(*c) + d * R, up=(0.1, 0.99, 0.1) if abs(d[1]) < 0.9 else (0, 0, 1)))
    return copies(piece, out)


@shared
def pyra(r, h, mat="stal"):
    """A square spike in a gold setting."""
    return join(turned([(r * 1.35, -0.05), (r * 1.4, 0.03), (r * 0.9, 0.05)], "zloto", sides=4, phase=45, smooth=False, e=0.7), turned([(r, 0.03), (0, h)], mat, sides=4, phase=45, smooth=False, e=0.8))


def mace1h():
    c, R, t = (0, 1.68, 0), 0.36, 28
    dirs = [(a * 60 + 30, 38) for a in range(6)] + [(a * 60, -38) for a in range(6)]
    return join(
        haft(0.095, (-0.36, 0.42, "owijka"), (0.4, 1.36, "czern")), foot(-0.32, 0.14, 0.24),
        gold(0.45, 0.105, 0.1), gold(0.98, 0.1, 0.07), gold(1.1, 0.1, 0.1), linen(0.52, 0.94, 0.096, 3, 0.13, 5), rag(0.36, 2, 30, 24).move(0.09, 0.88, 0.05),
        turned([(0.1, 0), (0.17, 0.05), (0.13, 0.13), (0.17, 0.22), (0.23, 0.27), (0.18, 0.31)], "zloto", at=(0, 1.12, 0), sides=8, smooth=False),
        globe(R, c, t, 0.055, "zloto", "ryte"),
        quills(c, R - 0.02, dirs[0::2] + dirs[7::2], pyra(0.1, 0.28), t), quills(c, R - 0.02, dirs[1::2] + dirs[6::2], pyra(0.1, 0.28, "blask"), t), quills(c, R - 0.02, [(0, 90)], pyra(0.1, 0.28), t),
    )


def flail1h():
    c, R = (0.6, 1.36, 0), 0.32
    top = curve([(0, 1.12, 0), (0.0, 1.5, 0), (0.12, 1.94, 0), (0.38, 2.1, 0), (0.58, 1.94, 0), (0.6, 1.74, 0)], 16)
    dirs = [(a * 72, 30) for a in range(5)] + [(a * 72 + 36, -34) for a in range(5)]
    sun = lambda: join(turned([(0.15, 0), (0.14, 0.03), (0.05, 0.055), (0, 0.07)], "blask", sides=10), ring(ray(0.13, 0.03, 0.8).turn(z=-80).move(0.13, 0.0, 0), 8))
    return join(
        haft(0.095, (-0.32, 0.42, "owijka"), (0.4, 0.96, "czern")), foot(-0.24, 0.135, 0.21), gold(0.45, 0.1, 0.08), linen(0.5, 0.78, 0.096, 2, 0.13, 8), rag(0.38, 2, 30, 24).move(0.09, 0.72, 0.05),
        turned([(0.1, 0), (0.15, 0.04), (0.12, 0.1), (0.12, 0.2), (0.16, 0.24), (0.12, 0.3), (0.05, 0.36), (0, 0.37)], "zloto", at=(0, 0.78, 0), sides=9),
        chain(top, "zloto", link=0.14, r=0.026, width=0.56),
        globe(R, c, -8, 0.04, "czern", "czern"),
        quills(c, R - 0.015, dirs, pyra(0.075, 0.2)), sun().move(c[0], c[1] + R - 0.02, 0), sun().turn(x=180).move(c[0], c[1] - R + 0.02, 0),
        quills(c, R - 0.03, [(90, 0), (-90, 0), (18, 0), (162, 0), (-18, 0), (-162, 0)], dome(0.055, 0.05).turn(x=-90)),
    )


def scepter():
    y = 1.42
    R = 0.29
    disc_ = join(
        both(join(dome(R * 0.92, 0.07, "zloto", "blask", sides=18).move(0, 0, 0.02), dome(0.075, 0.05).move(0, 0, 0.075), fan(chip(0.15, 0.028, 0.026), 0.075, 10).move(0, 0, 0.076))),
        turned([(R * 0.9, -0.03), (R * 1.16, -0.022), (R * 1.16, 0.022), (R * 0.9, 0.03)], "zar", sides=20).turn(x=90),
        # black arms hold it, the crown burns above
        *[sweep(curve([(0.04, -0.52, 0), (s * 0.2, -0.36, 0), (s * 0.38, -0.12, 0), (s * 0.38, 0.12, 0), (s * 0.28, 0.27, 0)], 9), [0.07, 0.075, 0.065, 0.055, 0.04, 0.0], "czern", sides=6, flat=1.1) for s in (1, -1)],
        *[flame(l, 0.05, s).turn(z=a).move(0.34 * math.cos(math.radians(90 + a)), 0.34 * math.sin(math.radians(90 + a)), 0) for l, a, s in ((0.24, 34, 1), (0.24, -34, -1))],
        ray(0.36, 0.06, 0.8).move(0, 0.33, 0),
        *[ray(0.2, 0.045, 0.7).turn(z=a).move(0.38 * math.cos(math.radians(90 + a)), 0.38 * math.sin(math.radians(90 + a)), 0) for a in (75, 108, -75, -108)],
    )
    return join(
        haft(0.082, (-0.36, 0.42, "owijka"), (0.4, 0.66, "czern")), foot(-0.27, 0.125, 0.23), gold(0.42, 0.09, 0.08), linen(0.46, 0.62, 0.084, 1.6, 0.11, 2), rag(0.4, 2, 30, 26).move(0.08, 0.58, 0.05),
        turned([(0.085, 0), (0.13, 0.03), (0.1, 0.09), (0.09, 0.2), (0.13, 0.3), (0.15, 0.36), (0.09, 0.42)], "zloto", at=(0, 0.62, 0), sides=8, smooth=False),
        disc_.turn(y=LOOK).move(0, y, 0),
    )


def wand():
    P = [(0, 0.4, 0), (0, 0.98, 0)]
    return join(
        sweep(line((0, -0.26, 0), (0, 0.3, 0), 3), 0.1, "owijka", sides=10, caps=(False, False)), foot(-0.22, 0.115, 0.15), gold(0.3, 0.1, 0.08), gold(0.39, 0.09, 0.05),
        turned([(0.085, 0.38), (0.06, 0.5), (0.055, 0.94), (0.09, 1.04)], "zar", sides=8),
        # two straps of gold twist round the burning core
        wind(P, lambda t: 0.082 - 0.012 * t, 0.0, 1.0, 1.7, 0.13, "zloto", wob=0.0, lift=0.022), wind(P, lambda t: 0.082 - 0.012 * t, 0.0, 1.0, 1.7, 0.13, "czern", wob=0.0, lift=0.03, phase=180),
        turned([(0.07, 0), (0.12, 0.03), (0.09, 0.08), (0.11, 0.13), (0.06, 0.16)], "zloto", at=(0, 0.95, 0), sides=8),
        # a bud of three black leaves lets a gold point through
        turned([(0.07, 0), (0.1, 0.1), (0, 0.42)], "blask", at=(0, 1.04, 0), sides=4, smooth=False),
        ring(horn([(0.05, 1.04, 0), (0.2, 1.1, 0), (0.18, 1.24, 0), (0.28, 1.4, 0)], 0.058, "zloto", sides=5, n=6, flat=0.8), 4, start=45), ring(ray(0.24, 0.045, 0.6).turn(z=-128).move(0.08, 1.04, 0), 4, start=0),
        rag(0.26, 2, 40, 40, 0.7).move(0.08, 0.34, 0.06),
    )


# ------------------------------------------------------------------------------------------------ two hands

def teeth_blade(y0, y1, w0, w1, n, d=0.055):
    """Stations of a blade with n pairs of small rays along its edges."""
    st = []
    for i in range(n):
        a = y0 + (y1 - y0) * i / n
        b = y0 + (y1 - y0) * (i + 1) / n
        w = lambda y: w0 + (w1 - w0) * (y - y0) / (y1 - y0)
        st += [(a + 0.01, w(a), 0), (b - 0.13, w(b), 0), (b - 0.02, w(b) + d, 0)]
    return [(y, -w, w, 0.06 - 0.02 * (y - 1.5) / 2.7) for y, w, _ in st]


SWORD2 = [(1.24, -0.12, 0.12, 0.07), (1.5, -0.12, 0.12, 0.066), *teeth_blade(1.56, 3.5, 0.15, 0.14, 4), (3.52, -0.14, 0.14, 0.045), (4.18, 0, 0, 0.008)]


def sword2h():
    # the guard is a barge of the sun: a long crescent with its ends turned up
    arm = poly([(0, 1.0), (0.3, 1.02), (0.55, 0.94), (0.72, 0.82), (0.8, 0.66), (0.86, 0.86), (0.84, 1.06), (0.96, 1.26), (0.76, 1.16), (0.52, 1.18), (0.28, 1.26), (0, 1.3)])
    return join(
        grip(-0.72, 1.0, 0.095), gold(-0.7, 0.1, 0.08), gold(0.98, 0.1, 0.09), linen(0.78, 0.96, 0.095, 2, 0.1, 6), linen(-0.66, -0.4, 0.095, 2, 0.12, 7), rag(0.4, 2, 34, 24).move(0.08, -0.45, 0.05), rag(0.32, 1, 30, 0, 1, 1).move(0.08, 0.86, 0.05),
        ball(0.12, "blask", at=(0, -0.84, 0), sides=9, rings=6), fan(ray(0.16, 0.05, 0.8), 0.09, 6, start=60).move(0, -0.84, 0), ring(ray(0.14, 0.05, 0.8).turn(x=90).move(0, -0.84, 0.1), 2, at=(0, -0.84, 0)),
        mirror(slab(arm, 0.075, "zloto", bevel=0.035)),
        blade(SWORD2, "ryte", edge="stal", bevel=0.3),
        seam([(0, 1.3), (0, 1.56), (0, 2.6), (0, 3.52), (0, 4.05)], [0.05, 0.075, 0.075, 0.06, 0.004], [0.07, 0.0605, 0.053, 0.046, 0.017]),
        both(join(dome(0.15, 0.09).move(0, 1.13, 0.07), *[chip(l, 0.045, 0.035, b=0.12).turn(z=a).move(0, 1.18, 0.066) for l, a in ((0.62, 0), (0.42, 17), (0.42, -17))],
                  *[chip(0.3, 0.04, 0.03).turn(z=a).move(0, 1.13, 0.072) for a in (75, 98, -75, -98)])),
    )


def axe2h():
    y = 2.68
    b = affinity.translate(moon(0.98, 0.42, -50, 50), 0.0, 0.0)
    one = join(
        plate(b, 0.065, "ryte", bevel=0.11, edge="ostrze").move(0, y, 0),
        # stepped shoulders between the haft and the moon
        slab(poly([(0.06, 0.3), (0.24, 0.3), (0.24, 0.22), (0.42, 0.22), (0.42, 0.13), (0.6, 0.13), (0.6, -0.13), (0.42, -0.13), (0.42, -0.22), (0.24, -0.22), (0.24, -0.3), (0.06, -0.3)]), 0.05, "spalona", bevel=0.02, edge="zloto").move(0, y, 0),
        both_(join(vein([(0.2, 0.26), (0.32, 0.14), (0.56, 0.1)], 0.05, 3), vein([(0.2, -0.24), (0.36, -0.16), (0.5, -0.06)], 0.05, 5)).move(0, y, 0.05)),
        *[ray(l, 0.07, 0.95).turn(z=-a).move(0.12, y, 0) for l, a in ((0.76, 58), (0.62, 90), (0.76, 122))],
    )
    return join(
        haft(0.095, (-0.66, 0.42, "owijka"), (0.4, 0.62, "czern"), (0.62, 1.04, "owijka"), (1.02, 3.0, "drzewce")), foot(-0.56, 0.16, 0.24),
        gold(0.44, 0.1, 0.07), gold(0.6, 0.1, 0.07), gold(1.06, 0.1, 0.09), gold(2.2, 0.105, 0.1), linen(1.12, 2.14, 0.096, 6, 0.14, 4),
        rag(0.44, 2, 30, 22).move(0.09, 2.06, 0.05), rag(0.36, 1, 24, 0, 1, 1).move(0.09, 1.5, 0.05), rag(0.3, 1, 30, 0, 1, 0).move(0.09, -0.4, 0.05),
        mirror(one),
        turned([(0.1, -0.36), (0.16, -0.32), (0.15, -0.2), (0.15, 0.2), (0.17, 0.3), (0.1, 0.36), (0.0, 0.8)], "zloto", at=(0, y, 0), sides=4, phase=45, smooth=False),
        both(join(dome(0.17, 0.1), fan(chip(0.17, 0.045, 0.035), 0.165, 12)).move(0, y, 0.115)),
        mirror(ray(0.42, 0.075, 0.7).turn(z=-32).move(0.08, y + 0.3, 0)),
    )


def hammer2h():
    y = 3.02
    def step(x0, x1, h, z, mat, bv=0.025, edge=None):
        return slab(box(x0, -h, x1, h), z, mat, bevel=bv, edge=edge).move(0, y, 0)
    # two stepped pyramids, base outwards
    face = join(slab(box(-0.33, -0.4, 0.33, 0.4).difference(box(-0.25, -0.32, 0.25, 0.32)), 0.05, "zloto", bevel=0.02), slab(box(-0.26, -0.33, 0.26, 0.33), 0.02, "czern", bevel=0.0),
                dome(0.1, 0.06).move(0, 0, 0.02), fan(chip(0.17, 0.045, 0.035), 0.1, 8).move(0, 0, 0.02)).turn(y=90)
    one = join(step(0.1, 0.32, 0.19, 0.18, "spalona", 0.0), step(0.3, 0.44, 0.25, 0.22, "zloto"), step(0.42, 0.62, 0.31, 0.27, "spalona", 0.0), step(0.6, 0.8, 0.4, 0.33, "czern", 0.03, "zloto"), face.move(0.8, y, 0),
               both_(join(vein([(0.12, -0.12), (0.24, 0.02), (0.31, 0.16)], 0.06, 1).move(0, y, 0.18), vein([(0.42, 0.26), (0.5, 0.05), (0.47, -0.1), (0.6, -0.26)], 0.07, 2).move(0, y, 0.27))),
               vein([(0.44, 0.2), (0.52, 0.0), (0.46, -0.22)], 0.06, 4).turn(x=-90).move(0, y + 0.31, 0),
               *[ray(0.15, 0.06, 1.0).turn(z=0 if s > 0 else 180).move(0.71, y + s * 0.39, z) for s in (1, -1) for z in (0.2, -0.2)])
    return join(
        haft(0.095, (-0.56, 0.42, "owijka"), (0.4, 0.62, "czern"), (0.62, 1.04, "owijka"), (1.02, 2.8, "drzewce")), foot(-0.44, 0.17, 0.26), ring(ray(0.2, 0.05, 0.8).turn(z=-70).move(0.12, -0.38, 0), 4, start=45),
        gold(0.44, 0.1, 0.07), gold(0.6, 0.1, 0.07), gold(1.06, 0.1, 0.09), gold(2.3, 0.105, 0.1), linen(1.12, 2.24, 0.096, 6.5, 0.14, 9),
        rag(0.46, 2, 26, 22).move(0.09, 2.18, 0.05), rag(0.4, 1, 26, 0, 1, 1).move(0.09, 1.72, 0.05), rag(0.34, 1, 22, 0, 1, 2).move(0.09, 1.3, 0.05),
        turned([(0.1, 0), (0.15, 0.04), (0.12, 0.12), (0.16, 0.24), (0.2, 0.3)], "zloto", at=(0, 2.44, 0), sides=8, smooth=False),
        slab(box(-0.15, -0.26, 0.15, 0.26), 0.22, "zloto", bevel=0.04).move(0, y, 0), both(join(dome(0.13, 0.08), fan(chip(0.09, 0.04, 0.03), 0.13, 8)).move(0, y, 0.215)),
        turned([(0.17, 0.24), (0.17, 0.3), (0, 0.58)], "blask", at=(0, y, 0), sides=4, phase=45, smooth=False),
        mirror(one),
    )


SPEAR = poly([(0.05, 0), (0.09, 0.2), (0.21, 0.36), (0.15, 0.54), (0.21, 0.64), (0, 1.44), (-0.21, 0.64), (-0.15, 0.54), (-0.21, 0.36), (-0.09, 0.2), (-0.05, 0)])


def spear2h():
    y = 2.76
    return join(
        haft(0.082, (-1.4, -0.44, "drzewce"), (-0.46, 0.42, "owijka"), (0.4, 0.62, "czern"), (0.62, 1.04, "owijka"), (1.02, 2.6, "drzewce")),
        turned([(0.085, 0.08), (0.12, 0.05), (0.09, 0), (0.12, -0.06), (0.1, -0.1), (0, -0.44)], "zloto", at=(0, -1.32, 0), sides=4, phase=45, smooth=False),
        ring(ray(0.16, 0.045, 0.7).turn(z=-155).move(0.09, -1.3, 0), 4),
        *[gold(q, 0.088, 0.07) for q in (-0.47, 0.42, 0.61, 1.05, 2.42)],
        linen(-1.22, -0.8, 0.084, 3, 0.12, 1), linen(1.12, 1.5, 0.084, 2.5, 0.12, 2), linen(1.9, 2.3, 0.084, 3, 0.12, 3),
        rag(0.4, 1, 22, 0, 1, 0).move(0.07, -0.86, 0.04), rag(0.46, 2, 24, 18, 1, 1).move(0.07, 1.42, 0.04), rag(0.52, 2, 26, 22, 1, 2).move(0.07, 2.26, 0.04),
        turned([(0.09, 0), (0.13, 0.05), (0.1, 0.12), (0.11, 0.3), (0.07, 0.4)], "zloto", at=(0, 2.46, 0), sides=8, smooth=False),
        plate(SPEAR, 0.06, "ryte", bevel=0.06, edge="stal").move(0, y, 0),
        both(plate(poly([(0, 0.3), (0.045, 0.5), (0, 1.16), (-0.045, 0.5)]), 0.02, "zar", bevel=0.015, back=False).move(0, y, 0.052)),
        # half a sun under the blade
        both(join(dome(0.1, 0.07).move(0, y + 0.12, 0.055), chip(0.3, 0.04, 0.03).move(0, y + 0.16, 0.056))),
        mirror(join(ray(0.46, 0.075, 0.6).turn(z=-36), ray(0.42, 0.07, 0.6).turn(z=-68), ray(0.32, 0.06, 0.6).turn(z=-100)).move(0.05, y + 0.1, 0)),
    )


def shaft(y0, y1, r, seed=0):
    """A stretch of haft burning under a gold spiral."""
    P = [(0, y0, 0), (0, y1, 0)]
    return join(sweep(line(*P, 2), r * 0.86, "zar", sides=8, caps=(False, False)), wind(P, r * 0.9, 0, 1, (y1 - y0) * 2.2, 0.27, "czern", wob=0.0, lift=0.02, sides=8, phase=40 * seed))


def staff():
    y = 3.22
    arm = curve([(0.08, 2.72, 0), (0.32, 2.84, 0), (0.46, 3.12, 0), (0.37, 3.42, 0), (0.5, 3.7, 0)], 9)
    low = curve([(0.09, 2.78, 0), (0.24, 2.8, 0), (0.36, 2.68, 0), (0.42, 2.5, 0)], 6)
    return join(
        haft(0.09, (-1.7, -1.2, "czern"), (-1.22, -0.58, "drzewce"), (-0.6, 0.6, "owijka"), (0.58, 2.3, "drzewce"), (2.3, 2.6, "czern")),
        turned([(0.1, 0.16), (0.15, 0.12), (0.12, 0.04), (0.16, 0.0), (0.13, -0.08), (0.17, -0.14), (0.12, -0.2), (0, -0.44)], "zloto", at=(0, -1.6, 0), sides=6, smooth=False),
        *[gold(q, 0.095, h) for q, h in ((-1.2, 0.09), (-0.6, 0.08), (0.6, 0.08), (1.7, 0.08))], linen(0.68, 1.62, 0.092, 5.5, 0.14, 12),
        rag(0.46, 2, 28, 20).move(0.08, 1.54, 0.04), rag(0.4, 1, 24, 0, 1, 1).move(0.08, 1.0, 0.04),
        ring(ray(0.2, 0.05, 0.8).turn(z=-60).move(0.09, 2.04, 0), 4), turned([(0.09, -0.1), (0.13, -0.05), (0.14, 0.05), (0.09, 0.12)], "zloto", at=(0, 2.04, 0), sides=8, smooth=False),
        turned([(0.09, 0), (0.14, 0.05), (0.11, 0.12), (0.12, 0.2), (0.2, 0.3), (0.13, 0.36)], "zloto", at=(0, 2.46, 0), sides=8, smooth=False),
        # four hooked arms round the ember
        ring(sweep(arm, [0.075, 0.08, 0.075, 0.07, 0.06, 0.045, 0], "zloto", sides=6, flat=0.7), 4, start=45), ring(horn([tuple(p) for p in low], 0.055, "czern", sides=5, n=5), 4, start=0),
        ring(ray(0.2, 0.05, 0.7).turn(z=-100).move(0.4, 3.1, 0), 4, start=45),
        ball(0.24, "bursztyn", at=(0, y, 0), sides=14, rings=9), torus(0.25, 0.022, "czern", at=(0, y, 0), n=14, sides=4).turn(z=24, at=(0, y, 0)),
        turned([(0.15, -0.03), (0.13, 0.05), (0.05, 0.12), (0.07, 0.17), (0.04, 0.22), (0, 0.42)], "zloto", at=(0, y + 0.18, 0), sides=8, smooth=False),
    )


def runestaff():
    y = 3.2
    # a crescent of gold, thick in the belly, carries the great amber; a spear of light leaves it upwards
    P = [(p[0], p[1]) for p in arc((0, y + 0.02, 0), 0.42, 270, 402, 13)]
    Q = [(p[0], p[1]) for p in arc((-0.0, y + 0.16, 0), 0.37, 395, 270, 11)]
    half = poly(P + Q)
    return join(
        haft(0.088, (-1.72, -1.34, "owijka"), (-1.34, -0.58, "czern"), (-0.6, 0.6, "owijka"), (0.58, 2.44, "czern")),
        foot(-1.72, 0.12, 0.32), rag(0.4, 2, 26, 22).move(0.08, -1.46, 0.04), linen(-1.66, -1.38, 0.09, 2, 0.12, 4),
        *[gold(q, 0.092, h) for q, h in ((-1.32, 0.08), (-0.6, 0.08), (0.6, 0.08), (1.22, 0.06), (1.9, 0.06))],
        wind([(0, 0.66, 0), (0, 2.4, 0)], 0.088, 0, 1, 4.2, 0.075, "blask", wob=0.0, lift=0.03), wind([(0, -1.28, 0), (0, -0.66, 0)], 0.088, 0, 1, 1.5, 0.075, "blask", wob=0.0, lift=0.03),
        turned([(0.09, 0), (0.15, 0.06), (0.11, 0.14), (0.13, 0.28), (0.2, 0.4), (0.1, 0.46)], "zloto", at=(0, 2.4, 0), sides=8, smooth=False), linen(2.44, 2.62, 0.13, 2, 0.11, 6),
        mirror(join(slab(half, 0.085, "zloto", bevel=0.035), ray(0.34, 0.075, 0.7).turn(z=-118).move(0.3, y - 0.3, 0), ray(0.26, 0.06, 0.7).turn(z=-86).move(0.4, y - 0.08, 0))),
        ring(horn([(0.12, y - 0.42, 0), (0.3, y - 0.26, 0), (0.3, y - 0.02, 0), (0.2, y + 0.16, 0)], 0.06, "czern", sides=5, n=6), 2, start=90),
        ball(0.23, "bursztyn", at=(0, y, 0), sides=14, rings=9),
        turned([(0.09, 0.0), (0.1, 0.05), (0.04, 0.1), (0.035, 0.24), (0.09, 0.28), (0, 0.5)], "blask", at=(0, y + 0.2, 0), sides=4, smooth=False),
        # long tails of linen
        *[strip(k).scale(1.25, l, 1.1).turn(z=a).move(0.1 * s, 2.54, z) for k, l, a, s, z in ((0, 1.05, 14, 1, 0.05), (1, 0.8, 26, 1, 0.0), (3, 0.9, 6, 1, -0.05), (2, 0.6, -14, -1, 0.02))],
    )


def holystaff():
    # a whole wheel of long rays, open in the middle, a small sun hung in it: looks forwards (+X)
    R = 0.38
    wheel = join(
        slab(disc(R, 28, hole=R - 0.075), 0.05, "zloto", bevel=0.018),
        fan(ray(0.4, 0.062, 0.7, "blask"), R - 0.02, 8, start=0), fan(ray(0.24, 0.05, 0.7, "blask"), R - 0.02, 8, start=22.5),
        slab(poly([(p[0], p[1]) for p in arc((0, 0, 0), R - 0.03, 200, 340, 11)] + [(p[0], p[1]) for p in arc((0, 0.1, 0), R - 0.06, 325, 215, 9)]), 0.065, "czern", bevel=0.02, edge="zloto"),
        ball(0.135, "iskra", sides=11, rings=7), fan(ray(0.09, 0.03, 0.8, "blask"), 0.12, 10),
        torus(0.14, 0.022, "zloto", axis="z", n=14, sides=4),
    )
    y = 3.02
    return join(
        haft(0.086, (-1.5, -1.0, "czern"), (-0.6, 0.6, "owijka"), (1.5, 2.3, "czern")), shaft(-1.02, -0.58, 0.09), shaft(0.58, 1.5, 0.09, 1),
        *[gold(q, 0.092, h) for q, h in ((-1.02, 0.09), (-0.6, 0.09), (0.6, 0.09), (1.5, 0.1), (2.1, 0.08))], linen(1.6, 2.05, 0.088, 3, 0.12, 2), rag(0.46, 2, 26, 22).move(0.08, 2.0, 0.04),
        # the foot: an arrow of the sun
        turned([(0.09, 0.08), (0.13, 0.04), (0.08, -0.06), (0.13, -0.16), (0, -0.54)], "zloto", at=(0, -1.48, 0), sides=4, smooth=False), ring(ray(0.22, 0.055, 0.7).turn(z=-150).move(0.08, -1.48, 0), 4),
        turned([(0.09, 0), (0.15, 0.05), (0.11, 0.13), (0.14, 0.22), (0.17, 0.27), (0.1, 0.33), (0.07, 0.42)], "zloto", at=(0, 2.2, 0), sides=8, smooth=False),
        wheel.turn(y=90).move(0, y, 0),
    )


# ------------------------------------------------------------------------------------------------ bows

SHORT = curve([(0, 0.28), (0.1, 0.5), (0.19, 0.78), (0.14, 1.08), (-0.1, 1.32), (-0.42, 1.46)], 16)
BOW = curve([(0, 0.28), (0.08, 0.5), (0.02, 0.78), (0.12, 1.12), (0.1, 1.46), (-0.14, 1.74), (-0.4, 1.9)], 17)
LONG = curve([(0, 0.28), (0.09, 0.66), (0.14, 1.06), (0.02, 1.5), (-0.24, 1.94), (-0.46, 2.26), (-0.52, 2.44)], 18)


def on(P, t):
    """Middle and direction (degrees from +Y, counted as `turn(z=)`) of a limb at the share t."""
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(q - p) for p, q in zip(P, P[1:])])])
    f = lambda s: np.array([np.interp(s * al[-1], al, [p[k] for p in P]) for k in range(3)])
    d = f(min(1, t + 0.03)) - f(max(0, t - 0.03))
    return f(t), math.degrees(math.atan2(-d[0], d[1]))


def put(P, t, m, out=0.0):
    p, a = on(P, t)
    return m.move(out, 0, 0).turn(z=a).move(*p)


def cuff(P, t, r, h=0.07, mat="zloto"):
    return put(P, t, band_(r, 0, h, mat, sides=8))


def shortbow():
    P = SHORT
    seed = lambda t: 0.075 + 0.085 * math.sin(math.pi * min(1, max(0, (t - 0.12) / 0.5))) ** 1.3 - 0.03 * t
    a, b = on(P, 0.37)
    one = join(
        # gold seeds swell beside the hand, thin black ends
        sweep(P, seed, "zloto", sides=8, flat=[0.95, 0.8, 0.62, 0.7, 0.9, 0.95], up=(0, 0, 1)),
        sweep(P[10:], [0.058, 0.052, 0.045, 0.042], "czern", sides=8),
        *[put(P, 0.37, slab(poly([(0, -0.3), (0.07, 0), (0, 0.3), (-0.07, 0)]), 0.014, "zar", bevel=0.012, edge="blask", back=False).turn(y=y).move(0, 0, z)) for y, z in ((0, 0.085), (180, -0.085))],
        cuff(P, 0.03, 0.1, 0.09), cuff(P, 0.64, 0.066, 0.08), cuff(P, 0.9, 0.044, 0.05), wind(P, 0.056, 0.7, 0.86, 2.5, 0.09, seed=3),
        # a crescent for a nock
        plate(poly([(-0.05, -0.12), (0.05, -0.12), (0.06, 0.02), (0.18, 0.0), (0.34, -0.16), (0.3, 0.06), (0.12, 0.18), (-0.1, 0.17), (-0.2, 0.05), (-0.06, 0.03)]), 0.05, "blask", bevel=0.04).turn(z=46).move(*(P[-1] + v3(-0.02, 0.02, 0))),
    )
    x = -0.5
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), strand([(x, -1.46, 0), (x, 1.46, 0)], 0.012, "ciecwa"), rag(0.3, 2, 10, 30, 0.9).move(0.02, -0.34, 0.09), rag(0.24, 1, -10, 0, 0.8, 1).move(*(on(P, 0.72)[0] + v3(0, 0, 0.05))))


def bow():
    P = BOW
    q = [p + v3(0.0, 0, 0) for p in P]
    one = join(
        sweep(q, lambda t: 0.09 - 0.05 * t, "czern", sides=8, flat=0.85, up=(0, 0, 1)),
        # a half sun rises beside the hand, its rays along the back of the bow
        *[put(P, t, ray(l, w, 0.6).turn(z=-a), 0.04) for t, l, w, a in ((0.1, 0.4, 0.06, 78), (0.16, 0.46, 0.065, 58), (0.22, 0.4, 0.06, 38))],
        put(P, 0.14, both(dome(0.1, 0.06).move(0.01, 0, 0.06))), put(P, 0.14, ray(0.22, 0.05, 0.6).turn(z=100), -0.05),
        # the broad leaf of the outer limb: gold ribs over embers
        plate(poly([tuple(on(P, t)[0][:2] + np.array([math.cos(math.radians(on(P, t)[1])), math.sin(math.radians(on(P, t)[1]))]) * s * w) for s, ts in ((1, (0.36, 0.45, 0.56, 0.68, 0.8, 0.9)), (-1, (0.9, 0.8, 0.68, 0.56, 0.45, 0.36)))
                    for t in ts for w in [0.045 + 0.075 * math.sin(math.pi * (t - 0.34) / 0.58) ** 0.8]]), 0.05, "spalona", bevel=0.035, edge="zloto"),
        both_(vein([tuple(on(P, t)[0][:2]) for t in (0.4, 0.5, 0.62, 0.74, 0.86)], 0.055, 4).move(0, 0, 0.05)),
        cuff(P, 0.3, 0.078, 0.1), cuff(P, 0.9, 0.048, 0.07), cuff(P, 0.03, 0.095, 0.08),
        put(P, 0.985, ray(0.34, 0.07, 0.75, "blask").turn(z=8)), put(P, 0.97, ray(0.2, 0.05, 0.7).turn(z=-70), 0.02),
    )
    x = -0.43
    return join(grip(-0.3, 0.3, 0.095), mirror(one, "y"), strand([(x, -1.9, 0), (x, 1.9, 0)], 0.012, "ciecwa"), rag(0.3, 2, 14, 30, 0.9, 1).move(0.02, -0.32, 0.08))


def longbow():
    P = LONG
    one = join(
        sweep(P, lambda t: 0.092 - 0.05 * t, "drzewce", sides=8, flat=0.85, up=(0, 0, 1)),
        # groups of gold hoops, linen between two of them
        *[cuff(P, t, 0.092 - 0.05 * t, h) for t, h in ((0.03, 0.09), (0.09, 0.05), (0.31, 0.05), (0.35, 0.1), (0.39, 0.05), (0.62, 0.05), (0.655, 0.09), (0.69, 0.05), (0.86, 0.06))],
        wind(P, lambda t: 0.09 - 0.05 * t, 0.11, 0.2, 2.5, 0.11, flat=0.85, seed=2),
        both_(vein([tuple(on(P, t)[0][:2]) for t in (0.42, 0.48, 0.54, 0.6)], 0.055, 4).move(0, 0, 0.056)), both_(vein([tuple(on(P, t)[0][:2]) for t in (0.71, 0.77, 0.83)], 0.045, 7).move(0, 0, 0.042)),
        *[put(P, t, ray(0.26, 0.05, 0.6).turn(z=-62), 0.04) for t in (0.35, 0.655)],
        # the ends: an open arrow-head
        put(P, 0.965, plate(poly([(-0.07, 0), (-0.03, -0.12), (0.03, -0.12), (0.2, -0.08), (0.12, 0.12), (0.0, 0.46), (-0.07, 0.14)]).difference(poly([(0.0, 0.03), (0.06, 0.02), (0.01, 0.2)])), 0.05, "blask", bevel=0.03)),
    )
    x = -0.55
    return join(grip(-0.3, 0.3, 0.095), mirror(one, "y"), strand([(x, -2.42, 0), (x, 2.42, 0)], 0.012, "ciecwa"), rag(0.36, 2, 6, 26, 0.9, 2).move(*(on(P, 0.12)[0] * v3(1, -1, 1) + v3(0, -0.04, 0.08))))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

BOX = [(1, 0.5), (0.5, 1), (-0.5, 1), (-1, 0.5), (-1, -0.5), (-0.5, -1), (0.5, -1), (1, -0.5)]


def across(m):
    """A piece drawn in XY as (across, forwards) laid flat, its face up (+X)."""
    return m.turn(y=90)


def stock(P, r, mat, flat=0.72):
    return sweep(curve(P, 7), r, mat, section=BOX, up=(0, 0, 1), flat=flat, smooth=False)


def buttplate(at, tilt, h, w, rim=0.05):
    """A gold plate over the end of a stock, a sunrise on it."""
    s = poly([(-w * 0.75, -h), (w * 0.75, -h), (w, -h * 0.6), (w, h * 0.6), (w * 0.75, h), (-w * 0.75, h), (-w, h * 0.6), (-w, -h * 0.6)])
    m = join(slab(s, rim, "zloto", bevel=0.025), dome(w * 0.42, 0.035).move(0, -h * 0.35, rim), fan(chip(h * 0.4, w * 0.13, 0.02), w * 0.4, 7, start=-75, arc_=150).move(0, -h * 0.35, rim))
    # +Z of the plate looks back (-Y), its Y up (+X)
    return m.turn(y=180).warp(lambda V: np.stack([V[:, 1], V[:, 2], -V[:, 0]], 1) * v3(1, 1, -1)).outward().turn(z=tilt).move(*at)


def guard_(x0, y0, y1, d, r=0.022):
    return sweep(curve([(x0, y0, 0), (x0 - d, y0 + 0.04, 0), (x0 - d * 1.1, (y0 + y1) / 2 + 0.05, 0), (x0, y1, 0)], 8), r, "zloto", sides=5)


def crossbow():
    P = [(-0.03, -0.2, 0), (-0.07, -0.34, 0), (-0.13, -0.48, 0), (-0.17, -0.6, 0)]
    path = curve([(-1.0, 0.8), (-0.8, 1.08), (-0.45, 1.28), (0, 1.36), (0.45, 1.28), (0.8, 1.08), (1.0, 0.8)], 17)
    q = [(p[0], p[1]) for p in path]
    w = [0.08 + 0.13 * math.sin(math.pi * i / 16) ** 0.7 for i in range(17)]
    inner = tooth(q[2:7], [0.02, 0.1, 0.125, 0.12, 0.03])
    return join(
        sweep(line((-0.03, -0.24, 0), (-0.02, 0.28, 0), 3), 0.1, "owijka", sides=10, caps=(False, False)),
        stock(P, [0.11, 0.135, 0.17, 0.2], "lupek"), wind(P, lambda t: 0.125 + 0.075 * t, 0.06, 0.8, 2.6, 0.085, flat=0.84, seed=4, wob=0.18), buttplate((-0.18, -0.62, 0), -16, 0.215, 0.16),
        rag(0.36, 2, -40, 30, 1, 1).turn(y=-60).move(-0.2, -0.42, 0.08),
        gold(0.28, 0.1, 0.07).move(-0.02, 0, 0),
        slab(poly([(-0.14, 0.3), (0.07, 0.3), (0.07, 1.36), (-0.08, 1.36), (-0.13, 0.86)]), 0.09, "spalona", bevel=0.0),
        *[mirror(slab(s, 0.02, "zloto", 0.088, 0.012, back=False), "z") for s in (poly([(-0.14, 0.3), (0.07, 0.3), (0.07, 0.46), (0.0, 0.58), (-0.14, 0.44)]), poly([(0.03, 0.4), (0.075, 0.4), (0.075, 1.2), (0.03, 1.2)]))],
        across(slab(poly([(-0.07, 0.3), (0.07, 0.3), (0.07, 1.42), (0.0, 1.5), (-0.07, 1.42)]).difference(box(-0.016, 0.5, 0.016, 1.6)), 0.035, "zloto", bevel=0.012)).move(0.09, 0, 0),
        slab(poly([(-0.16, 1.14), (0.1, 1.14), (0.14, 1.26), (0.1, 1.42), (-0.12, 1.42), (-0.18, 1.3)]), 0.12, "zloto", bevel=0.03), turned([(0.08, 0), (0, 0.22)], "blask", at=(-0.02, 1.4, 0), sides=4, phase=45, smooth=False),
        # the bow: gold over burning black, arrow-heads for ends
        across(plate(tooth(q, w), 0.05, "zloto", bevel=0.03, sharp=False, rim=0.03)).move(0.0, 0, 0),
        mirror(across(join(slab(inner, 0.058, "spalona", bevel=0.0), vein([q[2], q[3], q[4], q[5]], 0.05, 3).move(0, 0, 0.058))), "z"),
        mirror(vein([(-0.1, 0.56), (-0.02, 0.7), (-0.06, 0.86), (0.0, 1.1)], 0.05, 6).move(0, 0, 0.09), "z"),
        mirror(join(wind([(0, 0, 0), (0, 0.24, 0)], 0.075, 0, 1, 2, 0.11, flat=0.75, seed=1).turn(y=90).turn(x=-36.0 + 0).move(0.0, 0.98, 0.86), ray(0.36, 0.1, 0.7, "blask", 0.3).turn(y=90).turn(x=152).move(0, 0.86, 0.97)), "z"),
        mirror(rag(0.26, 1, -80, 0, 0.9, 2).move(-0.05, 0.95, 0.92), "z"),
        strand([(0.05, 0.84, 0.95), (0.145, 0.5, 0.0), (0.05, 0.84, -0.95)], 0.013, "ciecwa"),
        ball(0.045, "blask", at=(0.13, 0.47, 0), sides=7, rings=5), turned([(0.02, 0), (0.02, 0.82), (0.045, 0.85), (0, 1.02)], "stal", at=(0.14, 0.5, 0), sides=5),
        guard_(-0.12, 0.32, 0.58, 0.13), horn([(-0.1, 0.46, 0), (-0.18, 0.45, 0), (-0.22, 0.4, 0)], 0.025, "stal", n=4, sides=4),
    )


def heavycrossbow():
    P = [(-0.03, -0.22, 0), (-0.09, -0.42, 0), (-0.16, -0.6, 0), (-0.22, -0.78, 0)]
    # a prod of stepped gold plates, square like masonry
    wing = [poly([(0.1, 1.36), (0.5, 1.36), (0.5, 1.68), (0.1, 1.72)]), poly([(0.46, 1.34), (0.84, 1.18), (0.95, 1.42), (0.5, 1.63)]), poly([(0.8, 1.2), (1.1, 0.88), (1.24, 1.02), (0.92, 1.4)])]
    end = across(join(ray(0.3, 0.075, 0.9, "blask").turn(z=-138), ray(0.2, 0.06, 0.9).turn(z=-50), ray(0.22, 0.06, 0.9).turn(z=138), ball(0.09, "zloto", sides=7, rings=5)))
    crank = [v3(-0.02, 0.62, 0.16), v3(-0.02, 0.62, 0.34), v3(-0.2, 0.46, 0.36), v3(-0.2, 0.46, 0.46)]
    return join(
        sweep(line((-0.03, -0.26, 0), (-0.02, 0.3, 0), 3), 0.106, "owijka", sides=10, caps=(False, False)),
        stock(P, [0.12, 0.155, 0.2, 0.235], "drzewce", 0.74), buttplate((-0.23, -0.8, 0), -17, 0.25, 0.185, 0.06),
        wind(P, lambda t: 0.135 + 0.1 * t, 0.08, 0.5, 2, 0.1, flat=0.86, seed=7, wob=0.18), wind(P, lambda t: 0.135 + 0.1 * t, 0.62, 0.84, 1.2, 0.1, flat=0.86, seed=8, wob=0.18), rag(0.34, 2, -40, 30, 1, 0).turn(y=-60).move(-0.2, -0.5, 0.1),
        gold(0.3, 0.106, 0.08).move(-0.02, 0, 0),
        slab(poly([(-0.18, 0.32), (0.1, 0.32), (0.1, 1.78), (-0.12, 1.78), (-0.17, 1.2)]), 0.12, "lupek", bevel=0.03),
        mirror(slab(poly([(-0.14, 0.86), (0.04, 0.86), (0.04, 1.26), (-0.05, 1.32), (-0.14, 1.26)]), 0.018, "spalona", 0.118, 0.012, "zloto", back=False), "z"), mirror(vein([(-0.1, 0.9), (-0.02, 1.04), (-0.08, 1.24)], 0.05, 2).move(0, 0, 0.136), "z"),
        # two rails like a sluice, hoops across them
        copies(slab(box(0.08, 0.34, 0.17, 1.86), 0.03, "czern", bevel=0.012), [dict(move=(0, 0, 0.065)), dict(move=(0, 0, -0.065))]), *[slab(box(0.06, a, 0.185, a + 0.07), 0.12, "zloto", bevel=0.015) for a in (0.34, 1.12)],
        slab(poly([(-0.21, 1.32), (0.13, 1.32), (0.18, 1.42), (0.18, 1.62), (0.1, 1.74), (-0.14, 1.74), (-0.24, 1.6)]), 0.16, "zloto", bevel=0.035),
        mirror(turned([(0.09, 0), (0, 0.24)], "blask", sides=4, phase=45, smooth=False).move(0.0, 1.72, 0.08), "z"),
        # the prod
        mirror(join(across(slab(wing[0], 0.09, "zloto", bevel=0.03)), across(slab(wing[1], 0.075, "czern", bevel=0.03, edge="zloto")), across(slab(wing[2], 0.06, "zloto", bevel=0.025)), end.move(0, 0.92, 1.2),
                    wind([(0, 0, 0), (0, 0.2, 0)], 0.125, 0, 1, 1.8, 0.11, flat=0.7, seed=5).turn(y=90).turn(x=-46.0).move(0, 1.0, 1.1)), "z"),
        mirror(rag(0.32, 1, -80, 0, 1, 1).move(-0.06, 1.08, 1.06), "z"),
        strand([(0.06, 0.9, 1.18), (0.2, 0.74, 0.0), (0.06, 0.9, -1.18)], 0.018, "ciecwa"),
        turned([(0.026, 0), (0.026, 1.0), (0.06, 1.04), (0, 1.22)], "stal", at=(0.19, 0.74, 0), sides=5),
        # the drum and its crank with a pear of gold
        turned([(0.17, -0.2), (0.19, -0.17), (0.17, -0.14), (0.12, -0.13), (0.12, 0.13), (0.17, 0.14), (0.19, 0.17), (0.17, 0.2)], "zloto", axis=(0, 0, 1), at=(-0.02, 0.62, 0), sides=12),
        mirror(join(dome(0.1, 0.05), fan(chip(0.075, 0.03, 0.02), 0.09, 8)).move(-0.02, 0.62, 0.19), "z"),
        sweep(crank, 0.03, "stal", sides=5), turned([(0.03, 0), (0.05, 0.04), (0.085, 0.16), (0.07, 0.24), (0, 0.27)], "blask", axis=(0, 0, 1), at=(-0.2, 0.46, 0.4), sides=8),
        guard_(-0.17, 0.32, 0.5, 0.13, 0.024),
    )


# ------------------------------------------------------------------------------------------------ the other hand

def planar(m, axes=(0, 1)):
    """Charts lying as the face lies: a turned dish painted as one sheet."""
    m.UV = [[(m.V[i][axes[0]], m.V[i][axes[1]]) for i in f] for f in m.F]
    return m


def shield():
    n = 32
    R = 0.86
    z = lambda r: 0.05 + 0.12 * (1 - (r / R) ** 2)
    dish = planar(turned([(R, 0.05), (R * 0.7, z(R * 0.7)), (R * 0.36, z(R * 0.36)), (0.0, 0.17)], "spalona", sides=n).turn(x=90))
    rim = turned([(R + 0.05, -0.05), (R + 0.08, 0.02), (R + 0.05, 0.075), (R - 0.02, 0.1), (R - 0.09, 0.09), (R - 0.12, 0.05)], "czern", sides=n).turn(x=90)
    hoops = join(*[torus(q, 0.024, "zloto", at=(0, 0, h), axis="z", n=n, sides=5) for q, h in ((R + 0.05, 0.07), (R - 0.11, 0.085))])
    a = lambda r, t: (r * math.cos(math.radians(t)), r * math.sin(math.radians(t)))
    # the rim itself is a sun: eight teeth and four great rays
    m = join(
        plate(disc(R + 0.05, n), 0.012, "drzewce", bevel=0).move(0, 0, -0.04), dish, rim, hoops,
        fan(ray(0.17, 0.09, 0.45, "zloto", 0.5), R + 0.05, 8, start=22.5).move(0, 0, 0.02),
        fan(join(ray(0.24, 0.12, 0.6, "blask", 1.3), dome(0.05, 0.04).move(0, -0.04, 0.06)), R + 0.02, 4).move(0, 0, 0.09),
        ring(ball(0.032, "blask", sides=6, rings=4).move(0, R - 0.035, 0.1), 16, axis="z", start=11.25),
        # the emblem
        dome(0.29, 0.15, "blask", "zloto", 18).move(0, 0, 0.12), fan(chip(0.1, 0.03, 0.02), 0.07, 8).move(0, 0, 0.262),
        fan(flame(0.4, 0.075, 1, "blask"), 0.3, 8, start=22.5).turn(x=0).move(0, 0, 0.125), fan(ray(0.44, 0.06, 0.5, "zloto"), 0.3, 8).move(0, 0, 0.125),
    )
    cr = join(*[vein(q, 0.06, i) for i, q in enumerate(([(0.12, 0.72), (0.2, 0.52), (0.42, 0.44), (0.5, 0.3)], [(-0.7, 0.2), (-0.52, 0.12), (-0.46, -0.1), (-0.6, -0.3)], [(-0.3, -0.68), (-0.16, -0.5), (0.1, -0.52), (0.2, -0.68)],
                                                               [(0.72, -0.1), (0.52, -0.22), (0.5, -0.4), (0.36, -0.6)], [(-0.5, 0.56), (-0.34, 0.42), (-0.3, 0.3)]))])
    cr.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + z(np.hypot(V[:, 0], V[:, 1])) - 0.004], 1))
    m = join(m, cr)
    # linen round the rim, its ends hang free
    for t0, t1, turns, s in ((112, 152, 4, 1), (-32, -8, 2.5, 2), (18, 34, 2, 3)):
        P = [v3(*a(R - 0.02, t0 + (t1 - t0) * i / 8), 0.03) for i in range(9)]
        m = join(m, wind(P, 0.115, 0, 1, turns, 0.13, flat=0.8, seed=s, sides=8))
    m = join(m, *[strip(k).scale(1.5, l, 1).turn(z=t).move(x, y, 0.1) for k, l, t, x, y in ((0, 0.62, 3, -0.8, 0.28), (1, 0.5, -4, -0.88, 0.2), (3, 0.55, 8, -0.72, 0.34), (2, 0.5, -3, 0.83, -0.22), (4, 0.4, 5, 0.76, -0.38))])
    m.V[:, 2] = np.maximum(m.V[:, 2], -0.052)
    return m.turn(y=90)


OCT = [(1, 0.55), (0.6, 1), (-0.6, 1), (-1, 0.55), (-1, -0.55), (-0.6, -1), (0.6, -1), (1, -0.55)]
QY = [-1.2, -1.0, -0.96, -0.1, 0.34, 0.56]
QR = [0.255, 0.27, 0.225, 0.275, 0.3, 0.385]
QF = 0.8


def quiver():
    """An upturned obelisk: eight flat sides, gold edges, a stepped foot, a crown of sun rays for a mouth."""
    rad = lambda y: float(np.interp(y, QY, QR))
    body = sweep([v3(0, y, 0) for y in QY], lambda t: QR[int(round(t * 5))], "spalona", section=OCT, flat=QF, up=(1, 0, 0), smooth=False, caps=(True, False))
    corner = lambda i, y, out=0.0: v3(OCT[i][1] * (rad(y) + out) * QF, y, OCT[i][0] * (rad(y) + out))

    def hoop(y, h, r, mat="zloto"):
        return sweep([v3(0, y - h / 2, 0), v3(0, y - h * 0.4, 0), v3(0, y + h * 0.4, 0), v3(0, y + h / 2, 0)], [r - 0.03, r, r, r - 0.03], mat, section=OCT, flat=QF, up=(1, 0, 0), smooth=False, caps=(False, False))

    def wrap(y, tilt, w, mat="plotno", lift=0.02):
        """A turn of linen, higher on +Z by tilt."""
        C, N, A = [], [], []
        for i in list(range(8)) + [0]:
            yy = y + tilt * OCT[i][0] + tilt * 0.4 * OCT[i][1]
            C.append(corner(i, yy, 0.012)), N.append(unit(v3(OCT[i][1], 0, OCT[i][0]))), A.append(v3(0, 1, 0))
        return tasma(C, N, A, w, mat, lift)
    # flank: three nested chevrons under a sun, in gold
    chev = lambda y, w, h, t: tooth([(-w, y + h), (0, y), (w, y + h)], t)
    fl = join(*[slab(chev(y, w, h, t), 0.022, "zloto", bevel=0.012, back=False) for y, w, h, t in ((-0.62, 0.1, 0.36, 0.05), (-0.42, 0.13, 0.42, 0.055), (-0.2, 0.15, 0.4, 0.06))],
              slab(poly([(0, -0.86), (0.045, -0.7), (0, -0.34), (-0.045, -0.7)]), 0.024, "blask", bevel=0.018, back=False),
              dome(0.1, 0.06).move(0, 0.16, 0.0), fan(chip(0.09, 0.03, 0.025), 0.1, 10).move(0, 0.16, 0.002))
    fl = join(fl, *[vein(q, 0.045, i) for i, q in enumerate(([(-0.13, 0.32), (-0.08, 0.16), (-0.14, 0.02)], [(0.1, 0.02), (0.05, -0.1), (0.13, -0.26), (0.06, -0.4)], [(-0.1, -0.4), (-0.06, -0.58), (-0.1, -0.7)]))])
    fl.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.interp(V[:, 1], QY, QR) - 0.003], 1))
    side = both(join(vein([(-0.05, 0.26), (-0.09, 0.05), (-0.01, -0.2), (-0.05, -0.45)], 0.045, 9)).warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.interp(V[:, 1], QY, QR) * 0.996 - 0.003], 1)).turn(y=48))
    points = []
    for i in range(8):  # the crown: a ray over every side, the broad ones taller
        a, b = corner(i, 0.5), corner((i + 1) % 8, 0.5)
        mid = (a + b) / 2
        d = v3(mid[0], 0, mid[2])
        big = i in (1, 3, 5, 7)
        h = 0.3 if i % 2 else 0.22
        p = plate(poly([(-0.5, -0.12), (0.5, -0.12), (0.5, 0.05), (0.2, 0.09), (0, h), (-0.2, 0.09), (-0.5, 0.05)]).intersection(box(-1, -1, 1, 1)), 0.022, "blask" if i % 2 else "zloto", bevel=0.016, sharp=False, rim=0.008)
        w = np.linalg.norm(b - a) + 0.03
        p.V[:, 0] *= w
        p.UV = [[(u * w, v) for u, v in f] for f in p.UV]
        p.turn(x=20).turn(y=math.degrees(math.atan2(d[0], d[2]))).move(*(mid + v3(0, 0.02, 0)))
        points.append(p)
    arrow = lambda dark: join(sweep(line((0, 0.2, 0), (0, 1.12, 0), 2), 0.017, "drzewce", sides=4, caps=(False, False)), turned([(0.03, 0), (0, 0.13)], "blask", at=(0, 1.1, 0), sides=4, smooth=False),
                              ring(plate(poly([(0.0, 0.7), (0.085, 0.78), (0.095, 1.0), (0.055, 1.08), (0.0, 1.02)]), 0.007, "lotka" if dark else "plotno", bevel=0), 3))
    spots = [(0, 0, 0.0, 1), (0.13, 0.1, -0.05, 0), (-0.12, 0.13, -0.02, 1), (0.12, -0.13, -0.03, 1), (-0.13, -0.1, -0.07, 0), (0.0, 0.25, -0.05, 1), (0.02, -0.25, -0.02, 0)]
    dark, light = arrow(1), arrow(0)
    seat = lambda x, z, h: dict(turn=(z * 42, 0, -x * 40), move=(x, h - 0.02, z))
    strap = curve([(0, 0.4, -0.3), (0, 0.3, -0.42), (0, -0.05, -0.5), (0, -0.5, -0.5), (0, -0.88, -0.38), (0, -1.0, -0.22)], 10)
    return join(
        body, plate(disc(0.3, 10), 0.008, "skora", bevel=0).turn(x=90).scale(QF, 1, 1).move(0, 0.5, 0),
        *[sweep([corner(i, y, 0.004) for y in (-0.96, -0.1, 0.34, 0.52)], 0.022, "zloto", sides=4, caps=(False, False)) for i in range(8)],
        hoop(0.36, 0.1, 0.335), hoop(-1.02, 0.1, 0.3), hoop(-1.12, 0.1, 0.325), *points,
        sweep([v3(0, -1.2, 0), v3(0, -1.28, 0)], [0.24, 0.12], "zloto", section=OCT[::-1], flat=QF, up=(1, 0, 0), smooth=False),
        both(fl), side, wrap(-0.82, 0.07, 0.15), wrap(-0.72, -0.1, 0.13, "stare", 0.026), wrap(-0.68, 0.05, 0.1, "plotno", 0.03),
        ribbon(strap, 0.055, "skora", t=0.016, side=(1, 0, 0)), torus(0.062, 0.016, "zloto", at=(0, -0.06, -0.5), axis="z", n=8, sides=4).scale(1, 1.3, 1, at=(0, -0.06, -0.5)),
        *[torus(0.05, 0.02, "zloto", at=(0, y, z), n=8, sides=4) for y, z in ((0.38, -0.36), (-0.98, -0.3))],
        copies(dark, [seat(x, z, h) for x, z, h, k in spots if k]), copies(light, [seat(x, z, h) for x, z, h, k in spots if not k]),
        rag(0.42, 2, 0, 26, 1, 1).turn(y=-90).move(0, -0.62, 0.27),
    )


def tome():
    W, H, D = 0.42, 0.53, 0.14
    board_ = plate(box(-W, -H, W, H), 0.032, "spalona", bevel=0.014, sharp=False, rim=0.02)
    q = [(p[0], p[1]) for p in arc((W + 0.014, H + 0.014, 0), 0.24, 180, 270, 6)]
    corner = join(slab(poly([(W + 0.014, H + 0.014)] + q), 0.02, "zloto", bevel=0.014),
                  *[chip(0.17, 0.022, 0.018).turn(z=180 - a).move(W - 0.01, H - 0.01, 0.017) for a in (18, 45, 72)])
    face = join(
        mirror(mirror(corner, "x"), "y"),
        # the needle of a sundial through a sun
        slab(disc(0.2, 22, hole=0.165), 0.02, "zloto", bevel=0.01), dome(0.085, 0.06, "blask"), fan(chip(0.1, 0.022, 0.02), 0.195, 12, start=15), slab(disc(0.165, 18), 0.008, "lupek", bevel=0),
        chip(0.32, 0.04, 0.03, "blask", 0.1).move(0, 0.13, 0.008), chip(0.36, 0.034, 0.03, "blask", 0.1).turn(z=180).move(0, -0.1, 0.008),
        slab(poly([(0, 0.48), (0.17, 0.36), (0.27, 0.12), (0.27, -0.12), (0.17, -0.36), (0, -0.48), (-0.17, -0.36), (-0.27, -0.12), (-0.27, 0.12), (-0.17, 0.36)]).difference(
            poly([(0, 0.455), (0.155, 0.345), (0.25, 0.11), (0.25, -0.11), (0.155, -0.345), (0, -0.455), (-0.155, -0.345), (-0.25, -0.11), (-0.25, 0.11), (-0.155, 0.345)])), 0.01, "zloto", bevel=0.0),
        *[vein(q, 0.035, i) for i, q in enumerate(([(0.12, 0.46), (0.2, 0.33), (0.17, 0.22), (0.26, 0.1)], [(-0.16, 0.44), (-0.12, 0.3), (-0.2, 0.18)], [(-0.12, -0.12), (-0.17, -0.27), (-0.08, -0.42)], [(0.3, -0.1), (0.2, -0.2), (0.24, -0.36), (0.12, -0.48)]))],
    ).move(0.03, 0, 0)

    def bandage(x0, y0, x1, y1, w, over=0.0, mat="plotno"):
        """Linen across the front, over both edges to the back."""
        z = D + 0.05 + over
        P = [(x0, y0, -z), (x0, y0, z), (x0 + (x1 - x0) * 0.33, y0 + (y1 - y0) * 0.36 + 0.012, z + 0.016), (x0 + (x1 - x0) * 0.66, y0 + (y1 - y0) * 0.62 - 0.012, z + 0.016), (x1, y1, z), (x1, y1, -z), (x0, y0, -z)]
        a = unit(v3(-(y1 - y0), x1 - x0, 0))
        N = [v3(*(unit(v3(x, y, 0)) * (0.0 if i in (2, 3) else 0.4))) + v3(0, 0, 1 if q > 0 else -1) for i, (x, y, q) in enumerate(P)]
        return tasma(P, [unit(k) for k in N], [a] * 7, lambda s: w * (1 + 0.16 * math.sin(s * 19 + x0 * 7)), mat, 0.008)
    X, Y = W + 0.03, H + 0.03
    return join(
        board_.move(0, 0, D), board_.copy().turn(y=180),
        plate(box(-W + 0.03, -H + 0.035, W - 0.04, H - 0.035), D - 0.025, "kartki", bevel=0),
        # a scroll for a spine: black, hooped with gold
        sweep(line((-W - 0.01, -H - 0.02, 0), (-W - 0.01, H + 0.02, 0), 2), D + 0.02, "spalona", sides=12),
        copies(band_(D + 0.022, 0, 0.09, "zloto", sides=12, thick=0.022), [dict(move=(-W - 0.01, y, 0)) for y in (-0.5, -0.17, 0.17, 0.5)]),
        face.move(0, 0, D + 0.034), face.copy().turn(y=180),
        bandage(-X - 0.1, -0.2, X, -0.31, 0.1, 0.012), bandage(-X - 0.1, -0.33, X, -0.2, 0.075, 0.0, "stare"),
        bandage(-0.27, Y, -0.21, -Y, 0.1, 0.004), bandage(-0.17, Y, -0.29, -Y, 0.065, 0.014, "stare"),
        *[strip(k).scale(0.62, l, 0.4).turn(z=a).move(x, -0.3, D + 0.075) for k, l, a, x in ((0, 0.3, 4, -0.28), (4, 0.26, -8, -0.2))],
        # the clasp: half a sun on a strap
        plate(box(W - 0.05, -0.06, W + 0.05, 0.06), D + 0.052, "zloto", bevel=0.02, sharp=False, rim=D + 0.036),
        join(slab(poly([(W - 0.02 + p[0], p[1]) for p in arc((0, 0, 0), 0.13, 90, 270, 9)]), 0.022, "zloto", bevel=0.012), fan(chip(0.07, 0.024, 0.018), 0.125, 5, start=18, arc_=144).move(W - 0.02, 0, 0), ball(0.045, "zar", at=(W - 0.05, 0, 0.02), sides=8, rings=5)).move(0, 0, D + 0.055),
    )


def orb():
    R, c = 0.235, 0.175
    claw = sweep(curve([(0.05, -0.12, 0), (0.2, -0.06, 0), (0.29, 0.1, 0), (0.27, 0.28, 0), (0.31, 0.43, 0)], 8), [0.05, 0.055, 0.046, 0.036, 0.024, 0.0], "zloto", sides=5, flat=0.9)
    leg = plate(poly([(-0.13, 0.2), (0.13, 0.2), (0.15, 0.05), (0.05, -0.01), (0, -0.1), (-0.05, -0.01), (-0.15, 0.05)]), 0.018, "czern", bevel=0.018, edge="zloto", sharp=False, rim=0.01)
    loz = join(plate(poly([(0, -0.1), (0.055, 0), (0, 0.13), (-0.055, 0)]), 0.028, "zloto", bevel=0.022), plate(poly([(0, -0.045), (0.022, 0), (0, 0.055), (-0.022, 0)]), 0.036, "zar", bevel=0.01))
    return join(
        ball(R, "bursztyn", at=(0, c, 0), sides=20, rings=13),
        # the cup, its stem in linen, a foot of five black petals
        turned([(0.07, -0.12), (0.12, -0.08), (0.2, -0.0), (0.235, 0.08), (0.255, 0.1), (0.24, 0.12), (0.2, 0.1)], "spalona", at=(0, 0, 0), sides=12), torus(0.24, 0.02, "zloto", at=(0, 0.1, 0), n=15, sides=4),
        turned([(0.17, -0.42), (0.1, -0.34), (0.075, -0.24), (0.08, -0.16), (0.12, -0.08)], "lupek", sides=9),
        wind([(0, -0.38, 0), (0, -0.09, 0)], lambda t: 0.125 - 0.045 * math.sin(math.pi * min(1, t * 1.1)), 0, 1, 3.4, 0.085, seed=3, lift=0.014),
        ring(leg.turn(x=-52).move(0, -0.405, 0.15), 5, start=36), ring(loz.copy(twin=False).scale(0.8).turn(x=-52).move(0, -0.375, 0.205), 5, start=36), turned([(0.2, -0.43), (0.21, -0.405), (0.1, -0.35)], "czern", sides=10),
        ring(claw, 5), ring(ray(0.13, 0.035, 0.7).turn(z=-78).move(0.28, 0.12, 0), 5), ring(loz.turn(x=22).move(0, 0.03, 0.245), 5, start=36 + 18),
        strip(0).scale(0.6, 0.24, 0.5).turn(z=6).turn(y=-60).move(0.05, -0.17, 0.09), strip(1).scale(0.5, 0.2, 0.5).turn(y=40).move(0.09, -0.2, -0.03),
    )


def relic():
    """A domed tomb on eight sides: burning walls, gilded niches, a sun over the roof. Built looking at +Z, then turned."""
    o = dict(sides=8, phase=22.5, smooth=False)
    k = 1 / math.cos(math.pi / 8)
    B = 0.255  # to the middle of a side
    niche = lambda w, h: poly([(-w, -h), (-w, h * 0.45), (-w * 0.6, h * 0.82), (0, h), (w * 0.6, h * 0.82), (w, h * 0.45), (w, -h)])
    door = join(slab(niche(0.085, 0.165).difference(niche(0.06, 0.135)), 0.03, "zloto", bevel=0.012, back=False), plate(niche(0.062, 0.137), 0.006, "zar", bevel=0, back=False),
                *[slab(box(x - 0.008, -0.13, x + 0.008, 0.115), 0.018, "blask", bevel=0, back=False) for x in (-0.026, 0.026)], chip(0.1, 0.026, 0.026, "blask", 0.08).move(0, -0.02, 0.012))
    panel = slab(niche(0.06, 0.13), 0.014, "czern", bevel=0.012, edge="zloto", back=False)
    post = join(turned([(0.03, -0.44), (0.045, -0.4), (0.03, -0.36), (0.026, 0.06), (0.045, 0.09), (0.03, 0.12), (0.04, 0.15), (0, 0.27)], "zloto", sides=6), ray(0.1, 0.05, 1.0).turn(z=180).move(0, -0.42, 0))
    sun = join(both(dome(0.095, 0.06)), fan(ray(0.11, 0.028, 0.8, "blask"), 0.09, 12), torus(0.1, 0.014, "zloto", axis="z", n=12, sides=4))
    m = join(
        turned([(0, -0.44), (B * 1.16 * k, -0.44), (B * 1.2 * k, -0.4), (B * 1.12 * k, -0.35), (B * 1.0 * k, -0.33)], "czern", **o),
        turned([(B * 1.17 * k, -0.445), (B * 1.27 * k, -0.43), (B * 1.27 * k, -0.4), (B * 1.12 * k, -0.375)], "zloto", **o),
        turned([(B * k, -0.36), (B * k, 0.03)], "spalona", **o),
        turned([(B * k, 0.0), (B * 1.14 * k, 0.03), (B * 1.18 * k, 0.07), (B * 0.95 * k, 0.09)], "zloto", **o),
        turned([(B * 0.96 * k, 0.08), (B * 0.9 * k, 0.17), (B * 0.62 * k, 0.26), (0.05, 0.31)], "spalona", **o),
        ring(sweep([v3(B * q * k, y, 0) for q, y in ((0.98, 0.08), (0.92, 0.175), (0.64, 0.268), (0.15, 0.315))], 0.016, "zloto", sides=4, caps=(False, False)), 8, start=22.5),
        turned([(0.09, 0.28), (0.1, 0.31), (0.05, 0.34), (0.035, 0.38)], "zloto", sides=8), sun.move(0, 0.45, 0),
        ring(door.move(0, -0.155, B), 4), ring(panel.move(0, -0.155, B), 4, start=45),
        *[post.copy(twin=i > 0).move(B * 1.16 * k, 0, 0).turn(y=a) for i, a in enumerate((67.5, 112.5, 247.5, 292.5))],
        ring(sweep(line((B * 1.0 * k, -0.35, 0), (B * 1.0 * k, 0.03, 0), 2), 0.02, "zloto", sides=4, caps=(False, False)), 8, start=22.5),
        ring(ring(vein([(-0.07, 0.24), (-0.02, 0.17), (0.03, 0.19), (0.07, 0.11)], 0.03, 5).turn(x=0), 1).warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.interp(V[:, 1], [0.08, 0.17, 0.26], [B * 0.96, B * 0.9, B * 0.62])], 1)), 4),
        *[strip(q).scale(0.62, l, 0.5).turn(z=t).move(0.0, 0.02, 0.325).turn(y=a) for q, l, t, a in ((0, 0.42, 6, 58), (4, 0.34, -6, 76), (2, 0.4, 4, -52), (1, 0.32, -8, -76), (3, 0.36, 5, 160), (5, 0.4, 0, 205))],
        *[tasma([v3(r_ * math.sin(math.radians(a + 6 * i)), 0.03 - 0.085 * math.sin(math.pi * i / 6), r_ * math.cos(math.radians(a + 6 * i))) for i in range(7) for r_ in [0.315]],
                [v3(math.sin(math.radians(a + 6 * i)), 0, math.cos(math.radians(a + 6 * i))) for i in range(7)], [v3(0, 1, 0)] * 7, 0.055, "plotno", 0.012) for a in (26, -64)],
    )
    return m.turn(y=90)


# ------------------------------------------------------------------------------------------------ ornaments

def promien(mat="blask", stone=False):
    """A sun ray: flat, three-sided, a notch at the root, the tip leaning a little; the richer one bright, with a stone in it."""
    m = sweep([v3(0, 0, 0), v3(-0.03, 0.14, 0), v3(-0.035, 0.5, 0), v3(0.1, 1, 0)], [0.075, 0.145, 0.095, 0.0], mat, sides=4, flat=0.36, up=(0, 0, 1), caps=(False, False), smooth=False, e=lambda t: 1 - 0.5 * t)
    if stone:
        g = turned([(0.075, 0), (0.05, 0.045), (0, 0.055)], "zar", sides=5, smooth=False, e=0.6).turn(x=90).move(-0.03, 0.2, 0.04)
        m = join(m, both(g.scale(0.8, 1.5, 1, at=(-0.03, 0.2, 0))))
    return m


MOTIF = dict(spur=promien, noble=lambda: promien("jasne", True), trim="blask", gem="zar", glow="iskra", cloth="plotno")
SPOTS = {
    "sword1h": dict(blade=[(0.96, -0.2, 0.2, 0.062), (1.02, -0.145, 0.145, 0.06), (1.86, -0.165, 0.165, 0.055), (1.93, -0.235, 0.235, 0.055), (2.36, -0.22, 0.22, 0.046), (3.02, 0, 0, 0.008)], low=-0.62, guard=0.47, r=0.1, neck=0.33, guard_t=0.14),
    "saber1h": dict(blade=saber_stations(), guard=0.47, r=0.1, neck=0.33, guard_t=0.16),
    "sword2h": dict(blade=[(1.56, -0.15, 0.15, 0.06), (3.5, -0.14, 0.14, 0.038), (4.18, 0, 0, 0.008)], guard=1.13, r=0.095, neck=0.98, guard_t=0.16),
    "axe1h": dict(socket=1.44, r=0.1, cheek=0.2, centre=(0, 1.76, 0), low=-0.5), "mace1h": dict(low=-0.52, socket=1.16, r=0.1), "flail1h": dict(low=-0.41, socket=0.8, r=0.1, centre=(0.6, 1.36, 0), R=0.38),
    "scepter": dict(low=-0.46, socket=0.7, r=0.085, wings=LOOK, centre=(0, 1.42, 0), R=0.4), "wand": dict(low=-0.33, socket=0.96, r=0.085, hands=0.42), "axe2h": dict(low=-0.75, socket=2.24, r=0.1, hands=1.1, cheek=0.2, centre=(0, 2.68, 0)),
    "hammer2h": dict(low=-0.65, socket=2.46, cheek=0.28, r=0.1, hands=1.1, centre=(0, 3.02, 0)), "spear2h": dict(low=-1.68, socket=2.48, r=0.085, hands=1.1), "staff": dict(low=-1.97, socket=2.48, r=0.095, hands=0.65, wings=45),
    "runestaff": dict(low=-1.98, socket=2.42, r=0.092, hands=0.65), "holystaff": dict(low=-1.93, socket=2.28, r=0.092, hands=0.65, wings=90),
    "shortbow": dict(limb=SHORT, r=0.1, string=(-0.5, 1.5)), "bow": dict(limb=BOW, r=0.095, string=(-0.43, 1.95)), "longbow": dict(limb=LONG, r=0.09, string=(-0.55, 2.45)),
    "crossbow": dict(front=1.49, tip=(0.0, 0.86, 0.97), top=0.13, butt=0.15), "heavycrossbow": dict(front=1.74, tip=(0.0, 0.92, 1.2), top=0.18, butt=0.17),
    "tome": dict(face=0.196), "quiver": dict(rim=0.36), "orb": dict(rim=-0.33), "relic": dict(rim=0.06, sink=0.9),
}
