"""Tier 100, the dragon of the Ice Peaks: old dragon bone in a jagged rim of gold, black scales, black ribbed horns and the amber eye with
its upright pupil. Four shapes carry the theme: the eye, the wing on its clawed fingers, the skull and the hooked thorns of gold that grow
from every edge. Spur of the ornaments: a ribbed dragon's horn; the noble one is a golden winglet."""
import math

from geo import *
from mats import *

TIER = 100
MATS = {
    "kosc": bone("#c2ab7e", lo="#4e3a20", wear="#fbeac2", cracks=0.22, rough=0.5),
    "zab": bone("#d6c194", lo="#5a452a", wear="#fff6df", cracks=0.15, rough=0.4, tip="#f6ead0"),
    "zloto": metal("#c0811f", lo="#3a1c04", wear="#ffdf8c", edge="#ffe08a", hammer=0.35, rough=0.28),
    "zlotor": metal("#a56d1c", lo="#241204", wear="#ffd884", engrave=0.75, pattern="vines", scale=0.42, rough=0.34),
    "czern": metal("#2c2a2f", lo="#070608", wear="#9b8a66", hammer=0.4, rough=0.4),
    "luska": scales("#2d2b30", lo="#050506", wear="#9c8f74", size=0.115, metallic=0.3, rough=0.36),
    "uchwyt": scales("#29272b", lo="#050506", wear="#83786a", size=0.075, metallic=0.25, rough=0.42),
    "plytka": metal("#29272c", lo="#0b0a0d", wear="#7b7364", edge="#a98a4e", hammer=0.5, rough=0.4, metallic=0.45),
    "rog": bone("#2b272b", lo="#080708", wear="#a08c68", cracks=0.1, rings=0.5, rough=0.36, tip="#c99a44"),
    "blona": leather("#33211a", lo="#0c0605", wear="#a07a42", grain=0.35, rough=0.85),
    "blonak": leather("#a8926a", lo="#4b3820", wear="#efdcb0", grain=0.35, rough=0.5),
    "skora": leather("#33251e", lo="#0e0806", wear="#80644a", grain=0.5),
    "oko": gem("#f07c08", lo="#7a2203", core="#ffc23c", veins=0.4, scale=0.6),
    "blask": gem("#ffc52a", lo="#e07a08", core="#fff6c4", veins=0.6, scale=0.8),
    "zrenica": stone("#0a0606", lo="#030202", wear="#2a1608", cracks=0.0, rough=0.25),
    "tkanina": cloth("#c08a26", lo="#5a3508", wear="#ffe09a"),
    "drzewce": wood("#33241b", lo="#0f0906", wear="#7a5c40"),
    "kartki": paper("#cdaf74", lo="#75552d"),
    "ciecwa": leather("#8a6a3c", lo="#43301a", grain=0.1),
}
for _k, _d in dict(kosc=0.95, zloto=0.8, zlotor=0.9, czern=0.7, luska=1.25, uchwyt=1.05, plytka=2.4, rog=0.85, skora=0.55, drzewce=0.35, tkanina=0.5, oko=1.3,
                   blask=1.0, zrenica=0.5, ciecwa=0.3, blona=0.75, blonak=0.75).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ small parts

def pale(t):
    """Corner value along a claw: its own colour from the root on, the tip's at the end."""
    return 1 if t < 0.45 else 1 - 0.7 * (t - 0.45) / 0.55


def fit(m, k):
    """The charts of a piece built big and scaled by k, brought to its true size."""
    m.UV = [[(u * k, v * k) for u, v in q] for q in m.UV]
    return m


@shared
def grip(a, b, r=0.095, mat="uchwyt"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def _hoop(r, h, mat, thick):
    return turned([(r * 0.92, -h / 2), (r + thick, -h * 0.36), (r + thick * 1.3, 0), (r + thick, h * 0.36), (r * 0.92, h / 2)], mat, sides=9, e=0.8)


def hoop(r, y, h=0.08, mat="zloto", thick=0.028):
    return _hoop(r, h, mat, thick).move(0, y, 0)


@shared
def _claw(l, mat):
    return horn([(0, -0.06 * l, 0), (-0.09 * l, 0.36 * l, 0), (0.02 * l, 0.74 * l, 0), (0.36 * l, 1.0 * l, 0)], 0.15 * l, mat, sides=5, n=5, power=0.7, flat=0.8, e=pale)


def claw(l, fat=1.0, mat="zloto", left=False):
    """A thorn along +Y hooked towards +X (left: -X). Painted in three sizes only."""
    b = min((0.16, 0.28, 0.5), key=lambda q: abs(math.log(q / l)))
    k = l / b
    return _claw(b, mat).scale(k * fat * (-1 if left else 1), k, k * fat)


@shared
def ribbed(P, r, n=12, mat="rog", sides=6, power=0.7, bump=0.13, flat=1.0):
    """A dragon's horn along the curve through P: rings stand off it, its tip is bare."""
    def rad(t):
        if t >= 0.999:
            return 0
        i = int(round(t * (n - 1)))
        return r * (1 - t) ** power * (1 + (bump if i % 2 else -bump) * (1 if t < 0.75 else 0))
    return sweep(curve(P, n), rad, mat, sides=sides, flat=flat, e=pale)


def lens(R, w, h, mat, lift=0.02, n=7, turn=0.0):
    """A pointed patch lying on the +Z side of an ellipsoid of radii R: w, h = its half angles in degrees (pupils and irises)."""
    V, U = [], []
    rx, ry, rz = R
    for i in range(n):
        f = -1 + 2 * i / (n - 1)
        a = math.radians(h * f)
        q = math.radians(w) * max(0.0, math.cos(math.pi / 2 * f)) ** 0.8
        for s in (-1, 0, 1):
            k = 1 + lift * (1 if s == 0 else 0.7)
            V.append((rx * k * math.cos(a) * math.sin(q * s), ry * k * math.sin(a), rz * k * math.cos(a) * math.cos(q * s)))
            U.append((rx * q * s, ry * a))
    F = []
    for i in range(n - 1):
        for s in (0, 1):
            a, b = 3 * i + s, 3 * (i + 1) + s
            F.append([a, a + 1, b + 1, b])
    m = Mesh()
    m.add(V, F, [[U[q] for q in f] for f in F], [[0.9] * 4] * len(F), mat)
    return m.weld().turn(z=turn)


def ring_poly(n, r1, r2, hole, stretch=1.0, phase=90.0):
    return affinity.scale(star(n, r1, r2, phase=phase), 1, stretch, origin=(0, 0)).difference(disc(hole, 14, squash=1.0))


@shared
def _eye(lid):
    """The dragon's eye on the XY plane looking at +Z, its radius 0.2: an amber dome, an upright pupil and a gold lid with points."""
    r = 0.2
    dome = turned([(r, -0.02), (r * 0.94, 0.05), (r * 0.7, 0.1), (r * 0.36, 0.132), (0, 0.14)], "oko", sides=12).turn(x=90)
    out = [dome, lens((r, r, 0.14), 15, 66, "zrenica", 0.05, n=7)]
    o = curve([(0, 1.95 * r), (0.62 * r, 1.05 * r), (1.32 * r, 0.42 * r), (1.32 * r, -0.42 * r), (0.62 * r, -1.05 * r), (0, -1.95 * r), (-0.62 * r, -1.05 * r), (-1.32 * r, -0.42 * r),
               (-1.32 * r, 0.42 * r), (-0.62 * r, 1.05 * r)], 20, closed=True)
    frame = Polygon([(p[0], p[1]) for p in o]).difference(disc(r * 0.9, 12))
    out.append(plate(frame, 0.075, lid, bevel=0.035, sharp=False, rim=0.035, back=False))
    return join(*out)


def eye(r, lid="zloto"):
    return _eye(lid).scale(r / 0.2)


def both(m):
    """On both faces (+-Z)."""
    return join(m, m.copy().turn(y=180))


@shared
def _eyeball(r, sides, rings, faces):
    b = ball(r, "oko", sides=sides, rings=rings)
    b.UV = [[(-v, u) for u, v in f] for f in b.UV]  # its chart stands upright
    iris, slit = lens((r, r, r), 36, 62, "blask", 0.012, n=9), lens((r, r, r), 13, 58, "zrenica", 0.035, n=9)
    pair = join(iris, slit)
    return join(b, copies(pair, [dict(turn=(0, 360 / faces * i, 0)) for i in range(faces)]))


def eyeball(r, sides=14, rings=9, faces=2):
    """The whole eye; it looks at +Z and, with more faces, round about."""
    return _eyeball(r, sides, rings, faces)


@shared
def _stud(mat):
    return turned([(0.03, -0.004), (0.026, 0.014), (0, 0.024)], mat, sides=6, e=0.7).turn(x=90)


def stud(x, y, z, r=0.03, mat="zloto"):
    return _stud(mat).scale(r / 0.03).move(x, y, z)


def slab(p, t, mat, b=0.025, rim=None, **kw):
    """A plate with walls: chamfer b."""
    return plate(p, t, mat, bevel=b, sharp=False, rim=t - b * 0.8 if rim is None else rim, **kw)


def path(*parts):
    """An outline from smoothed stretches: each a list of points; two points stay straight."""
    out = []
    for p in parts:
        q = [(a[0], a[1]) for a in (curve(p, 3 * len(p) - 2) if len(p) > 2 else p)]
        out += q if not out or math.dist(out[-1], q[0]) > 1e-6 else q[1:]
    return poly(out if math.dist(out[0], out[-1]) > 1e-6 else out[:-1])


def hookp(x, y, l, a, w=None, left=False):
    """Polygon of a hooked thorn from (x, y): it leans `a` degrees from +Y to +X and its tip curls back to +Y (left: mirrored)."""
    w = w or l * 0.42
    P = [(-w * 0.5, -l * 0.3), (-w * 0.34, l * 0.2), (-w * 0.36, l * 0.6), (-w * 0.6, l), (w * 0.12, l * 0.68), (w * 0.46, l * 0.26), (w * 0.62, -l * 0.3)]
    p = affinity.rotate(Polygon(P), -a, origin=(0, 0))
    if left:
        p = affinity.scale(p, -1, 1, origin=(0, 0))
    return affinity.translate(p, x, y)


def along(P, t):
    """Point and direction at the share t of the length of a path."""
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(t + 0.02) - f(t - 0.02)), al[-1]


def on_back(P, t, piece, out=0.0):
    """A piece on a limb: its +Y runs up the limb, +X looks away from the archer."""
    p, d, _ = along(P, t)
    return piece.move(out, 0, 0).turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*p)


def quad(a, c, b, n, end=1.0):
    a, c, b = (np.array(q[:2], float) for q in (a, c, b))
    return [(1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b for t in [end * i / (n - 1) for i in range(n)]]


def flat3(P, z=0.0):
    return [v3(q[0], q[1], z) for q in P]


@shared
def wing(S, W, tips, R, mem="blona", bon="zloto", r=0.04, sag=0.34, t=0.014, thumb=0.2, bow=0.1):
    """A dragon's wing in the XY plane: a thick arm S -> W with an elbow, a clawed finger to each tip (the first leads), the
    membrane hollow between them and tied to the body at R."""
    S, W, R = (np.array(q, float) for q in (S, W, R))
    T = [np.array(q, float) for q in tips]
    mid = np.mean([R, *T], 0)

    def bent(a, b, k):
        d = b - a
        p = np.array([-d[1], d[0]])
        return (a + b) / 2 + (p if p @ ((a + b) / 2 - mid) > 0 else -p) * k
    fc = [bent(W, q, bow * (1 - 0.7 * i / max(1, len(T) - 1))) for i, q in enumerate(T)]
    ac = bent(S, W, 0.16)
    pts = quad(S, ac, W, 4) + quad(W, fc[0], T[0], 5)[1:]
    ends = T + [R]
    for a, b in zip(ends, ends[1:]):
        m = (a + b) / 2
        pts += quad(a, m + (W - m) * 2 * sag * 0.62, b, 6)[1:]
    out = [plate(poly([tuple(p) for p in pts]), t, mem, bevel=0)]
    for i, (c, q) in enumerate(zip(fc, T)):
        k = 1.0 if i == 0 else 0.8
        out.append(sweep(flat3(quad(W, c, q, 5, 1.12)), lambda s, k=k: r * k * (1.1 - 0.5 * s if s < 0.85 else 0.68 * (1 - s) / 0.15), bon, sides=5, e=0.7))
    out.append(sweep(flat3(quad(S, ac, W, 5)), lambda s: r * (1.7 - 0.7 * abs(s - 0.45) ** 0.5), bon, sides=6, e=0.75))
    d = unit(W - (S + R) / 2)
    side = unit(T[0] - W)
    if thumb:
        out.append(horn([(*(W - d * r), 0), (*(W + d * thumb * 0.55), 0), (*(W + d * thumb + side * thumb * 0.45), 0)], r * 1.35, bon, sides=5, n=5, e=pale))
    return join(*out)


@shared
def talon(l, mat="kosc", tip="rog", w=1.0):
    """A finger of the dragon's hand along +Y closing towards -X: two knuckled bones and a black claw, length about l."""
    b = lambda a, c, r0, r1: join(sweep(line(a, c, 4), [r0 * l, r0 * 0.62 * l, r1 * 0.66 * l, r1 * l], mat, sides=6))
    return join(b((0, -0.04 * l, 0), (0.13 * l, 0.36 * l, 0), 0.12 * w, 0.125 * w), b((0.14 * l, 0.34 * l, 0), (0.07 * l, 0.68 * l, 0), 0.115 * w, 0.1 * w),
                horn([(0.09 * l, 0.62 * l, 0), (0.05 * l, 0.82 * l, 0), (-0.09 * l, 0.98 * l, 0), (-0.27 * l, 1.02 * l, 0)], 0.105 * w * l, tip, sides=6, n=6, power=0.6, e=pale))


@shared
def goldpoint(l, r=0.1):
    """The foot of a haft: a gold spearhead between four hooked thorns, from the origin down."""
    return join(turned([(r * 0.95, 0.05), (r * 1.35, 0.03), (r * 1.4, -0.05), (r * 0.9, -0.1), (r * 1.15, -0.16), (r * 0.7, -0.3 * l - 0.06), (0, -l)], "zloto", sides=6, smooth=False, e=0.7),
                ring(claw(0.2 * l / 0.4, 1.1).turn(z=-152).move(r * 1.1, -0.03, 0), 4, start=45))


@shared
def eyefoot(r=0.14, neck=0.1):
    """A pommel: the eye in a claw of gold, from the origin down (2 r + 0.08)."""
    c = -r - 0.07
    prong = horn([(neck * 1.05, 0.0, 0), (r * 1.22, c + r * 0.3, 0), (r * 1.08, c - r * 0.62, 0), (r * 0.42, c - r * 1.12, 0)], 0.036 * r / 0.14, "zloto", sides=5, n=7, power=0.4, e=pale)
    return join(turned([(neck * 0.95, 0.05), (neck * 1.45, 0.02), (neck * 1.5, -0.04), (neck * 0.9, -0.09)], "zloto", sides=8, e=0.8),
                eyeball(r, 12, 7).move(0, c, 0), ring(prong, 4, start=0),
                ring(claw(0.14 * r / 0.14, 1.1).turn(z=-118).move(neck * 1.3, -0.02, 0), 4, start=45))


@shared
def clawfoot(r=0.1, l=0.4):
    """A dragon's fist closed on nothing: a gold cuff and four bone talons that meet in a point, from the origin down."""
    t = join(sweep(curve([(r * 0.8, 0.0, 0), (r * 1.75, -0.32 * l, 0), (r * 1.5, -0.62 * l, 0)], 4), [0.1 * l, 0.12 * l, 0.085 * l, 0.1 * l], "kosc", sides=5),
             horn([(r * 1.55, -0.56 * l, 0), (r * 1.2, -0.78 * l, 0), (r * 0.1, -l, 0)], 0.095 * l, "zloto", sides=5, n=4, power=0.6, e=pale))
    return join(turned([(r * 0.95, 0.06), (r * 1.35, 0.04), (r * 1.45, -0.04), (r * 1.1, -0.1), (0, -0.55 * l)], "zloto", sides=8, e=0.8), ring(t, 4, start=45))


@shared
def coil(a, b, r, turns, w=0.026, start=0.0, mat="zloto"):
    """A gold tendril wound openly round a haft."""
    n = int(abs(turns) * 8) + 2
    return sweep(spiral(a, b, r + 0.008, turns, n, start), lambda t: w * (0.25 + min(1, 6 * t, 6 * (1 - t)) * 0.75), mat, sides=4, flat=0.8)


@shared
def cup(r, h, mat="zlotor", flare=1.7):
    """A socket of gold on a haft from y=0 to h."""
    return turned([(r, 0), (r * 1.5, 0.05), (r * 1.15, h * 0.4), (r * flare, h * 0.88), (r * (flare - 0.3), h)], mat, sides=8, e=0.8)


@shared
def dragon(tris=460, mat="kosc", gape=1.0, horns=True, ribs=False):
    """A dragon's head about a stud long, looking at +Z, up +Y: a long wedge of a snout, thorny brows, black ribbed horns, fangs, amber eyes."""
    dy = -0.16 * gape

    def f(x, y, z):
        x = np.abs(x)
        d = soft(egg(x, y, z, (0, 0.02, -0.04), (0.23, 0.19, 0.27)), rod(x, y, z, (0, 0.0, 0.12), (0, -0.05, 0.56), 0.13, 0.075), k=0.06)
        d = soft(d, rod(x, y, z, (0.055, -0.05, 0.2), (0.055, -0.055, 0.58), 0.07, 0.06), k=0.04)
        d = soft(d, rod(x, y, z, (0.08, 0.07, 0.36), (0.21, 0.17, 0.0), 0.034, 0.05), rod(x, y, z, (0.2, -0.05, 0.12), (0.26, -0.1, -0.16), 0.05, 0.06), k=0.035)
        d = soft(d, egg(x, y, z, (0.05, 0.015, 0.6), (0.045, 0.045, 0.05)), k=0.02)
        jaw = soft(rod(x, y, z, (0.17, -0.12, -0.08), (0.045, -0.14 + dy, 0.48), 0.062, 0.045), rod(x, y, z, (0, -0.15 + dy * 0.9, 0.36), (0, -0.15 + dy, 0.5), 0.06, 0.05), k=0.05)
        d = soft(d, jaw, k=0.035)
        return carve(d, egg(x, y, z, (0.17, 0.055, 0.17), (0.075, 0.055, 0.1), (0, 30, 0)), egg(x, y, z, (0.055, 0.04, 0.655), (0.02, 0.02, 0.03)), k=0.015)
    head = field(f, (-0.4, -0.5, -0.4), (0.4, 0.35, 0.74), mat, step=0.032, tris=tris)
    fang = lambda l, r: turned([(r, -0.03), (r * 0.8, l * 0.4), (0, l)], "zab", sides=4, e=0.7)
    out = [head, mirror(join(
        fang(0.17, 0.034).turn(x=186).move(0.072, -0.1, 0.55), fang(0.1, 0.025).turn(x=184).move(0.09, -0.1, 0.43), fang(0.08, 0.022).turn(x=184).move(0.1, -0.09, 0.33),
        fang(0.14, 0.03).turn(x=-6).move(0.05, -0.12 + dy, 0.47), fang(0.08, 0.022).turn(x=-6).move(0.075, -0.11 + dy * 0.85, 0.37),
        join(ball(0.066, "blask", sides=8, rings=6), lens((0.066,) * 3, 17, 70, "zrenica", 0.05, n=5).turn(y=62)).move(0.155, 0.055, 0.165), claw(0.17, 1.0).turn(x=-52).turn(y=0).move(0.14, 0.14, 0.18),
        claw(0.2, 1.0, "zab").turn(z=-90).turn(y=62).move(0.24, -0.1, -0.14)))]
    out.append(claw(0.15, 1.0).turn(y=-90).turn(x=20).move(0, 0.0, 0.56))
    if horns:
        out.append(mirror(join(ribbed(((0.12, 0.13, -0.08), (0.2, 0.3, -0.24), (0.3, 0.38, -0.5), (0.34, 0.6, -0.68)), 0.085, 11, sides=6),
                               ribbed(((0.2, 0.0, -0.16), (0.32, 0.03, -0.32), (0.42, 0.12, -0.46)), 0.055, 7, sides=5))))
    return join(*out)


def sidehead(k, **kw):
    """The dragon's head looking to +X, its cheeks to +-Z."""
    return dragon(**kw).scale(k).turn(y=90)


@shared
def _shingle(w, h, t, mat):
    """One hard scale on the XY plane, its point down, its lower rim standing off."""
    m = Mesh()
    V = [(-w, h / 2, 0), (w, h / 2, 0), (w, -0.08 * h, t), (0, -h / 2, t * 1.15), (-w, -0.08 * h, t), (0, 0.02 * h, t * 1.9), (w, -0.08 * h, 0), (0, -h / 2, 0), (-w, -0.08 * h, 0)]
    E = [0.8, 0.8, 0.12, 0.0, 0.12, 1, 0.3, 0.3, 0.3]
    F = [(5, 0, 4), (5, 4, 3), (5, 3, 2), (5, 2, 1), (5, 1, 0), (4, 8, 7, 3), (3, 7, 6, 2)]
    m.add(V, F, [[(V[i][0], V[i][1] - (0.02 if i > 5 else 0)) for i in f] for f in F], [[E[i] for i in f] for f in F], mat, smooth=False)
    return m


def shingles(shape, w=0.09, h=0.24, t=0.016, mat="plytka", inside=0.01):
    """Rows of hard scales over a polygon, looking at +Z."""
    x0, y0, x1, y1 = shape.bounds
    out, row, y = [], 0, y0 + h * 0.3
    while y < y1 + h * 0.1:
        n = int((x1 - x0) / (2 * w)) + 2
        for i in range(n):
            x = x0 + (i + (0.5 if row % 2 else 0)) * 2 * w
            if shape.buffer(inside).contains(Point(x, min(max(y, y0), y1))):
                out.append(_shingle(w * 1.02, h, t, mat).move(x, y, 0.004 * (row % 2)))
        y += h * 0.56
        row += 1
    return join(*out)


def boneblade(st, hooks, rim=0.045, t=0.03, bevel=0.03, ridge=0.3, slits=(), tip=0.12):
    """A blade of dragon bone in a thin plate of gold whose edge grows hooked thorns. st = stations (as blade), hooks = polygons,
    slits = [(y, x, length, width), ...] dark openings along its middle."""
    a = [(q[1] - rim, q[0]) for q in st[:-1]]
    b = [(q[2] + rim, q[0]) for q in st[:-1]]
    e = st[-1]
    gold = unary_union([poly(a + [(e[1], e[0] + tip)] + b[::-1]), *hooks]).simplify(0.004)
    m = [plate(gold, t, "zloto", bevel=bevel), blade(st, "kosc", bevel=ridge)]
    ys = [q[0] for q in st]
    for y, x, l, w in slits:
        z = float(np.interp(y, ys, [q[3] for q in st]))
        m.append(plate(poly([(0, -l / 2), (w / 2, -l * 0.1), (w * 0.2, l / 2), (-w / 2, l * 0.12)]), z + 0.004, "czern", bevel=0).move(x, y, 0))
    return join(*m)


# ------------------------------------------------------------------------------------------------ one hand

SWORD = [(0.5, -0.12, 0.12, 0.062), (0.72, -0.13, 0.13, 0.062), (0.95, -0.17, 0.17, 0.06), (1.6, -0.15, 0.15, 0.055), (2.2, -0.155, 0.155, 0.048), (2.6, -0.12, 0.12, 0.04), (2.95, 0, 0, 0.012)]


def sword1h():
    H = lambda y, l, a, left: hookp(-0.17 if left else 0.17, y, l, a, left=left)
    hooks = [H(0.92, 0.36, 58, 0), H(1.36, 0.24, 48, 0), H(1.84, 0.32, 50, 0), H(2.32, 0.24, 40, 0), H(0.74, 0.28, 60, 1), H(1.14, 0.34, 52, 1), H(1.6, 0.24, 46, 1), H(2.06, 0.3, 48, 1), H(2.48, 0.2, 34, 1)]
    return join(
        grip(-0.36, 0.36), hoop(0.095, 0.33, 0.09), hoop(0.095, -0.34, 0.07), eyefoot(0.15).move(0, -0.36, 0),
        boneblade(SWORD, hooks, slits=[(0.98, 0.03, 0.34, 0.08), (1.34, -0.04, 0.3, 0.07), (1.72, 0.03, 0.26, 0.06)]),
        slab(poly([(0, 0.36), (0.13, 0.38), (0.2, 0.5), (0.13, 0.62), (0.06, 0.78), (0, 0.96), (-0.06, 0.78), (-0.13, 0.62), (-0.2, 0.5), (-0.13, 0.38)]), 0.1, "zloto", 0.04),
        both(eye(0.075).move(0, 0.52, 0.075)),
        # folded wings of black hide hang from the guard
        mirror(wing((0.12, 0.52), (0.6, 0.76), ((0.94, 0.28), (0.72, 0.08), (0.46, 0.14)), (0.15, 0.4), r=0.042, thumb=0.24)),
    )


def saber_stations(n=15):
    st = []
    for i in range(n):
        s = i / (n - 1)
        c = 0.0 + 0.42 * math.sin(2.15 * s) - 0.62 * s ** 2.2
        w = 0.11 + 0.1 * math.sin(min(1, s / 0.66) * math.pi / 2) ** 2 if s < 0.66 else 0.21 * (1 - ((s - 0.66) / 0.34) ** 1.9)
        st.append((0.44 + 2.6 * s, c - w, c + w, 0.056 * (1 - 0.6 * s)))
    return st


def saber1h():
    st = saber_stations()
    ys = [q[0] for q in st]
    back = lambda y: float(np.interp(y, ys, [q[1] for q in st]))
    front = lambda y: float(np.interp(y, ys, [q[2] for q in st]))
    # the gold back with its thorns, and flames of gold licking over the bone from both edges
    spine = [(back(y) - 0.045, y) for y in ys[:-1]] + [(back(ys[-1]) - 0.01, ys[-1] + 0.05)] + [(back(y) + 0.05, y) for y in ys[:-1]][::-1]
    hooks = [hookp(back(y) - 0.02, y, l, a, left=True) for y, l, a in ((0.98, 0.34, 78), (1.46, 0.3, 62), (1.94, 0.32, 48), (2.4, 0.22, 26))]
    bow = curve([(0.1, 0.46, 0), (0.38, 0.38, 0), (0.52, 0.1, 0), (0.46, -0.24, 0), (0.22, -0.46, 0)], 15)
    seg = lambda t: (0.052 if int(round(t * 14)) % 2 else 0.068) * (1.15 - 0.4 * t)
    return join(
        grip(-0.38, 0.36, 0.098), hoop(0.098, 0.33, 0.09), hoop(0.098, -0.36, 0.07), eyefoot(0.13).move(0, -0.38, 0),
        blade(st, "kosc", edge="zloto", single=True, bevel=0.42), plate(unary_union([poly(spine), *hooks]).simplify(0.004), 0.05, "zloto", bevel=0.035),
        # bone lit through by a long vein of gold
        both_flat(poly([(back(y) + 0.32 * (front(y) - back(y)) - 0.018 * math.sin(math.pi * i / 8), y) for i, y in enumerate(np.linspace(0.8, 2.5, 9))] +
                       [(back(y) + 0.32 * (front(y) - back(y)) + 0.02 * math.sin(math.pi * i / 8), y) for i, y in enumerate(np.linspace(0.8, 2.5, 9))][::-1]), 0.058, "zloto"),
        slab(poly([(-0.14, 0.36), (0.16, 0.36), (0.22, 0.48), (0.16, 0.6), (0.24, 0.86), (0.08, 0.72), (0.0, 0.92), (-0.06, 0.7), (-0.16, 0.6), (-0.2, 0.48)]), 0.092, "zloto", 0.035),
        both(eye(0.07).move(0.0, 0.52, 0.07)),
        # the knuckle bow is the dragon's tail, its thorns outwards; its other end the horn of the guard
        sweep(bow, seg, "luska", sides=7), *[claw(l, 1.1).turn(z=-a).move(*(along(bow, t)[0] + v3(0.0, 0, 0))) for t, l, a in ((0.2, 0.2, 30), (0.4, 0.2, 66), (0.6, 0.19, 92), (0.8, 0.17, 124))],
        horn([(0.3, -0.38, 0), (0.18, -0.5, 0), (0.06, -0.52, 0)], 0.055, "zloto", sides=6, n=5),
        ribbed(((-0.1, 0.46, 0), (-0.32, 0.44, 0), (-0.5, 0.56, 0), (-0.52, 0.8, 0)), 0.082, 10),
    )


def both_flat(p, z, mat):
    return plate(p, z, mat, bevel=0)


def holes(*rows):
    """Openings in bone: (x, y, length, width, degrees) as pointed ovals."""
    return unary_union([affinity.translate(affinity.rotate(poly([(0, -l / 2), (w / 2, -l * 0.12), (w * 0.3, l * 0.3), (0, l / 2), (-w * 0.45, l * 0.16), (-w * 0.4, -l * 0.25)]), a, origin=(0, 0)), x, y)
                        for x, y, l, w, a in rows])


def axe1h():
    y = 1.62
    head = axehead(1.02, -58, 34, neck=0.42, waist=0.3, pinch=0.8, beard=0.16, n=13)
    edge = crescent(1.07, 0.3, -58, 34, 13)
    edge = Polygon([(px, py - 0.16 * max(0, (0.57 - py) / 1.45) ** 2) for px, py in edge.exterior.coords])
    edge = unary_union([edge, hookp(0.8, 0.5, 0.26, 40, left=True), affinity.scale(hookp(0.6, 0.86, 0.22, 60, left=True), 1, -1, origin=(0, 0))])
    head = unary_union([head, *[affinity.scale(hookp(x, h, l, a, left=True), 1, -1, origin=(0, 0)) for x, h, l, a in ((0.4, 0.34, 0.3, 14), (0.52, 0.6, 0.26, 30))], hookp(0.4, 0.2, 0.3, -20)])
    bone_ = head.difference(holes((0.44, 0.12, 0.26, 0.11, 60), (0.56, -0.2, 0.34, 0.12, 20), (0.42, -0.08, 0.16, 0.08, 40), (0.66, 0.1, 0.2, 0.08, 10)))
    # the crest: three bone spines with hide between them
    crest = wing((-0.02, 1.76), (-0.16, 1.98), ((-0.12, 2.26), (-0.48, 2.2), (-0.66, 1.92), (-0.56, 1.6)), (-0.1, 1.5), mem="blona", bon="kosc", r=0.05, thumb=0, bow=0.18)
    return join(
        grip(-0.36, 0.9, 0.098), clawfoot(0.1, 0.34).move(0, -0.29, 0), hoop(0.098, 0.42), hoop(0.098, 0.92, 0.1), grip(0.9, 1.4, 0.095, "czern"), coil(0.5, 0.88, 0.096, 1.2),
        cup(0.1, 0.24).move(0, 1.08, 0), ring(claw(0.2).turn(z=-34).move(0.13, 1.2, 0), 4, start=45),
        slab(poly([(-0.16, -0.36), (0.12, -0.34), (0.22, -0.2), (0.2, 0.2), (0.1, 0.34), (0.0, 0.56), (-0.1, 0.34), (-0.2, 0.18), (-0.2, -0.18)]), 0.13, "zloto", 0.05).move(0, y, 0),
        slab(bone_, 0.055, "kosc", 0.03).move(0.03, y, 0), plate(edge, 0.09, "zloto", bevel=0.13).move(0.05, y, 0),
        both(eye(0.13).move(0.02, y, 0.115)), crest,
    )


def mace1h():
    y = 1.62
    return join(
        grip(-0.32, 0.92, 0.1), goldpoint(0.36).move(0, -0.26, 0), hoop(0.1, 0.42), coil(0.48, 0.9, 0.1, 1.3), hoop(0.1, 0.94, 0.1), cup(0.1, 0.3, flare=2.0).move(0, 1.0, 0),
        ring(claw(0.26, 1.1).turn(z=-38).move(0.14, 1.16, 0), 6),
        sidehead(1.22, tris=600).turn(z=-6).move(-0.1, y + 0.02, 0),
        # a crown of gold on the skull, a collar under it
        turned([(0.18, 0), (0.27, 0.05), (0.24, 0.12), (0.12, 0.2)], "zloto", at=(-0.04, 1.26, 0), sides=9, e=0.8),
        *[claw(l, 1.0).turn(z=a).move(x, h, 0) for x, h, l, a in ((0.06, 1.86, 0.24, -6), (-0.1, 1.88, 0.28, 14), (-0.3, 1.8, 0.3, 44), (-0.4, 1.62, 0.28, 74))],
    )


FLAIL = (0.54, 1.4, 0)


def flail1h():
    c, R = FLAIL, 0.31
    dirs = [unit(v3(math.cos(math.radians(b)) * math.cos(math.radians(a)), math.sin(math.radians(b)), math.cos(math.radians(b)) * math.sin(math.radians(a))))
            for b, n, o in ((-90, 1, 0), (-36, 4, 0), (20, 4, 45)) for a in [360 * i / n + o for i in range(n)]]
    fang = join(turned([(0.1, -0.03), (0.095, 0.035), (0.06, 0.06)], "zloto", sides=6, e=0.8), claw(0.36, 1.3, "zab"))
    return join(
        grip(-0.26, 0.5, 0.1), eyefoot(0.12).move(0, -0.24, 0), hoop(0.1, 0.44, 0.09),
        # the head of the haft opens like jaws
        turned([(0.1, 0), (0.15, 0.05), (0.12, 0.13), (0.17, 0.28), (0.12, 0.42), (0.07, 0.5), (0, 0.52)], "zlotor", at=(0, 0.5, 0), sides=8),
        ring(claw(0.3, 1.1).turn(z=-22).move(0.14, 0.72, 0), 4, start=45),
        torus(0.08, 0.03, "zloto", at=(0, 1.08, 0), axis="z", n=10, sides=5),
        chain(curve([(0, 1.1, 0), (-0.02, 1.5, 0), (0.1, 1.92, 0), (0.34, 2.08, 0), (0.52, 1.96, 0), (0.54, 1.76, 0)], 16), "zloto", link=0.17, r=0.034),
        ball(R, "kosc", at=c, sides=14, rings=9).rough(0.025, 0.2, 4),
        join(turned([(R - 0.02, -0.075), (R + 0.03, -0.055), (R + 0.03, 0.055), (R - 0.02, 0.075)], "zlotor", sides=16, e=0.8)).turn(z=-24).move(*c),
        turned([(0.2, 0), (0.17, 0.07), (0.09, 0.11), (0.07, 0.16)], "zloto", at=(c[0], c[1] + 0.24, 0), sides=8),
        both(eye(0.125).turn(z=0).move(0, 0, R - 0.03)).move(*c),
        copies(fang, [lambda m, d=d: m.point(d, v3(*c) + d * R * 0.92, up=(0.1, 0.4, 1)) for d in dirs]),
    )


def scepter():
    y = 1.56
    return join(
        grip(-0.32, 0.46, 0.09), goldpoint(0.42, 0.09).move(0, -0.28, 0), hoop(0.09, 0.44), grip(0.44, 1.12, 0.074, "luska"),
        coil(0.5, 1.06, 0.074, 1.6), cup(0.085, 0.26).move(0, 0.98, 0), ring(claw(0.17).turn(z=-40).move(0.1, 1.0, 0), 5),
        eyeball(0.235).move(0, y, 0),
        # five fingers of bone close on the eye
        ring(talon(0.78, w=0.95).turn(z=-22).move(0.1, 1.17, 0), 5, start=36),
        turned([(0.12, 0), (0.2, 0.05), (0.15, 0.14), (0.05, 0.18)], "zloto", at=(0, 1.16, 0), sides=10, e=0.8),
    )


def wand():
    strand_ = lambda a: sweep(spiral(0.3, 1.0, lambda t: 0.062 + 0.012 * math.sin(math.pi * t), 1.2, 13, start=a), lambda t: 0.06 - 0.018 * t, "kosc", sides=5)
    return join(
        grip(-0.28, 0.28, 0.092), hoop(0.092, 0.27, 0.09), hoop(0.092, -0.26, 0.08),
        # a horn of gold below, crooked as a spur
        ribbed(((0, -0.26, 0), (0.0, -0.36, 0), (0.05, -0.46, 0), (0.18, -0.52, 0)), 0.1, 7, mat="zloto", bump=0.08), ring(claw(0.14).turn(z=-140).move(0.1, -0.26, 0), 3, start=60),
        # bone twisted like a narwhal's tusk, gold running in its groove
        *[strand_(a) for a in (0, 120, 240)], coil(0.32, 1.0, 0.09, 1.2, 0.022, start=60),
        eyeball(0.13, 12, 7).move(0, 1.13, 0),
        ring(horn([(0.05, 0.96, 0), (0.16, 1.04, 0), (0.17, 1.2, 0), (0.12, 1.36, 0)], 0.034, "zloto", sides=5, n=6, power=0.6, e=pale), 3, start=90),
        ring(claw(0.17).turn(z=-58).move(0.06, 0.98, 0), 3, start=30),
    )


# ------------------------------------------------------------------------------------------------ two hands

SWORD2 = [(1.2, -0.15, 0.15, 0.075), (1.5, -0.17, 0.17, 0.074), (2.0, -0.2, 0.2, 0.07), (2.8, -0.18, 0.18, 0.06), (3.5, -0.15, 0.15, 0.05), (3.86, -0.11, 0.11, 0.042), (4.2, 0, 0, 0.014)]


def sword2h():
    H = lambda y, l, a, left: hookp(-0.19 if left else 0.19, y, l, a, left=left)
    hooks = [H(y + d, l, a, s) for s, d in ((0, 0.0), (1, 0.0)) for y, l, a in ((1.76, 0.38, 56), (2.16, 0.28, 50), (2.54, 0.36, 52), (2.94, 0.27, 46))] + \
            [hookp(-0.15 if s else 0.15, y, l, 44, left=s) for s in (0, 1) for y, l in ((3.32, 0.3), (3.66, 0.2))]
    # a spine inlaid down the bone
    rib = unary_union([box(-0.014, -0.11, 0.014, 0.11), *[tooth([(0, q), (sx * 0.085, q + 0.075)], 0.026) for q in (-0.07, 0.03) for sx in (1, -1)]])
    ys, ts = [q[0] for q in SWORD2], [q[3] for q in SWORD2]
    ribs = [both(plate(rib, 0.012, "zloto", bevel=0, back=False).move(0, y, float(np.interp(y, ys, ts)) - 0.002)) for y in np.arange(1.82, 3.4, 0.215)]
    up = wing((0.13, 1.06), (0.62, 0.92), ((1.06, 1.52), (0.84, 1.62), (0.6, 1.66), (0.38, 1.5)), (0.16, 1.2), mem="blonak", r=0.045, thumb=0.26, bow=0.14, sag=0.4)
    return join(
        grip(-0.7, 0.94, 0.096), hoop(0.096, -0.4), hoop(0.096, 0.28), hoop(0.096, 0.9, 0.1), eyefoot(0.16).move(0, -0.68, 0),
        boneblade(SWORD2, hooks, rim=0.05, t=0.036, bevel=0.034, tip=0.14), *ribs,
        slab(poly([(0, 0.92), (0.15, 0.94), (0.25, 1.08), (0.17, 1.24), (0.1, 1.46), (0, 1.72), (-0.1, 1.46), (-0.17, 1.24), (-0.25, 1.08), (-0.15, 0.94)]), 0.12, "zloto", 0.045),
        both(eye(0.1).move(0, 1.12, 0.1)), mirror(up),
    )


def axe2h():
    y = 2.72
    # a wing of openworked bone; its gold hem is the edge
    moon = affinity.translate(crescent(0.92, 0.28, -58, 52, 15), 0.08, 0)
    moon = unary_union([moon, hookp(0.6, 0.7, 0.32, 20, left=True), affinity.scale(hookp(0.55, 0.77, 0.32, 26, left=True), 1, -1, origin=(0, 0))])
    web = unary_union([path([(0.1, 0.24), (0.3, 0.26), (0.46, 0.44), (0.62, 0.72)], [(0.62, 0.72), (0.8, 0.45), (0.88, 0.0), (0.8, -0.45), (0.56, -0.78)],
                            [(0.56, -0.78), (0.46, -0.46), (0.32, -0.25), (0.1, -0.2)])])
    web = web.difference(holes((0.36, 0.1, 0.24, 0.1, 80), (0.56, 0.32, 0.32, 0.12, -12), (0.64, 0.04, 0.26, 0.11, 10), (0.54, -0.26, 0.34, 0.13, 24), (0.36, -0.08, 0.16, 0.07, 70), (0.56, -0.48, 0.18, 0.07, 36)))
    web = unary_union([web, hookp(0.34, 0.3, 0.3, -30), affinity.scale(hookp(0.36, 0.3, 0.28, -30), 1, -1, origin=(0, 0))])
    side = join(slab(web, 0.055, "kosc", 0.026), plate(moon, 0.09, "zloto", bevel=0.12), claw(0.26, 1.1).turn(z=-34).move(0.2, 0.26, 0), claw(0.22, 1.1, left=True).turn(z=-150).move(0.2, -0.24, 0))
    return join(
        grip(-0.6, 1.24, 0.1), clawfoot(0.105, 0.46).move(0, -0.55, 0), hoop(0.1, -0.42), hoop(0.1, 0.4), hoop(0.1, 1.24, 0.1), grip(1.24, 2.5, 0.09, "luska"),
        coil(1.32, 2.2, 0.092, 2.0, 0.032), cup(0.1, 0.3).move(0, 2.2, 0), ring(claw(0.24, 1.1).turn(z=-150).move(0.12, 2.32, 0), 4, start=45),
        slab(poly([(-0.13, -0.34), (0.13, -0.34), (0.24, 0.0), (0.13, 0.34), (0.06, 0.4), (0, 0.72), (-0.06, 0.4), (-0.13, 0.34), (-0.24, 0.0)]), 0.13, "zloto", 0.05).move(0, y, 0),
        mirror(side.move(0.02, y, 0)), both(eye(0.155).move(0, y, 0.115)),
    )


def hammer2h():
    y = 3.1
    # a joint of the dragon's bones: two broken knuckles in thorns of gold, the eye between them
    prof = [(0.12, 0.25), (0.3, 0.23), (0.5, 0.3), (0.66, 0.41), (0.78, 0.43), (0.84, 0.37)]
    knob = sweep([v3(x, 0, 0) for x, _ in prof], lambda t: prof[int(round(t * 5))][1] * 1.16, "kosc", sides=8, phase=22.5, up=(0, 1, 0), smooth=False)
    knob = knob.rough(0.035, 0.35, 7)
    grab = lambda a: join(horn([(0.24, 0.27, 0), (0.42, 0.4, 0), (0.62, 0.5, 0), (0.86, 0.45, 0)], 0.085, "zloto", sides=5, n=6, power=0.55, flat=1.3, e=pale)).turn(x=a)
    half = join(knob, turned([(0.27, 0), (0.35, 0.05), (0.33, 0.13), (0.24, 0.17)], "zloto", axis=(1, 0, 0), at=(0.2, 0, 0), sides=8, phase=22.5, e=0.8), *[grab(a) for a in (45, 135, 225, 315)],
                ring(turned([(0.13, -0.05), (0.12, 0.08), (0.05, 0.2), (0, 0.27)], "kosc", sides=5, smooth=False, e=0.7).turn(z=-78).move(0.7, 0.38, 0), 8, axis="x", start=0),
                turned([(0.2, 0), (0.17, 0.05), (0.06, 0.08), (0, 0.13)], "zloto", axis=(1, 0, 0), at=(0.82, 0, 0), sides=8, smooth=False, e=0.7))
    return join(
        grip(-0.6, 1.24, 0.1), clawfoot(0.105, 0.44).move(0, -0.52, 0), hoop(0.1, -0.42), hoop(0.1, 0.4), hoop(0.1, 1.24, 0.1), grip(1.24, 2.7, 0.092, "luska"),
        coil(1.32, 2.4, 0.094, 2.2, 0.034), cup(0.1, 0.34, flare=2.1).move(0, 2.44, 0), ring(claw(0.26, 1.1).turn(z=-148).move(0.13, 2.6, 0), 4, start=45),
        slab(path([(-0.26, -0.3), (0.0, -0.36), (0.26, -0.3)], [(0.26, -0.3), (0.3, 0.0), (0.24, 0.34)], [(0.24, 0.34), (0.1, 0.38), (0.0, 0.58), (-0.1, 0.38), (-0.24, 0.34)], [(-0.24, 0.34), (-0.3, 0), (-0.26, -0.3)]),
             0.3, "zlotor", 0.06, rim=0.22).move(0, y, 0),
        half.move(0, y, 0), half.copy().turn(y=180, at=(0, 0, 0)), both(eye(0.2).move(0, 0, 0.275)).move(0, y, 0),
        mirror(claw(0.26, 1.1).turn(z=-24).move(0.18, y + 0.32, 0)),
    )


SPEAR = [(2.86, -0.12, 0.12, 0.08), (3.04, -0.24, 0.24, 0.085), (3.2, -0.28, 0.28, 0.08), (3.56, -0.2, 0.2, 0.062), (3.96, -0.12, 0.12, 0.045), (4.24, 0, 0, 0.012)]


def rod_(r, stretches, rings_):
    """A long haft: stretches (from, to, material) and gold rings."""
    return [grip(p, q, r, m) for p, q, m in stretches] + [hoop(r, y, 0.08, thick=0.032) for y in rings_]


def spear2h():
    hooks = [hookp(-x if s else x, y, l, a, w, left=s) for s in (0, 1) for x, y, l, a, w in ((0.24, 3.04, 0.36, 70, 0.19), (0.2, 3.44, 0.28, 50, 0.13))]
    hooks += [affinity.scale(hookp(-0.16 if s else 0.16, -2.98, 0.32, 58, 0.14, left=s), 1, -1, origin=(0, 0)) for s in (0, 1)]
    return join(
        *rod_(0.088, ((-1.4, -0.44, "luska"), (-0.44, 1.12, "uchwyt"), (1.12, 2.6, "luska")), (-1.02, -0.44, 1.12, 1.62)),
        goldpoint(0.62, 0.095).move(0, -1.24, 0), coil(1.7, 2.34, 0.09, 1.5, 0.032),
        cup(0.095, 0.34).move(0, 2.34, 0), ring(claw(0.26, 1.1).turn(z=-150).move(0.11, 2.42, 0), 4, start=45),
        boneblade(SPEAR, hooks, rim=0.045, t=0.036, bevel=0.034, ridge=0.36, slits=[(3.46, 0.0, 0.4, 0.09)], tip=0.18),
        slab(poly([(0, 2.6), (0.13, 2.66), (0.2, 2.84), (0.11, 3.02), (0, 3.26), (-0.11, 3.02), (-0.2, 2.84), (-0.13, 2.66)]), 0.1, "zloto", 0.04), both(eye(0.09).move(0, 2.85, 0.08)),
    )


@shared
def vertebra(r, thorn=0.0):
    """One bone of the spine along +Y, 1.1 r high: a waist between two rims, wings of bone at its sides."""
    m = turned([(r * 0.7, 0), (r * 1.08, r * 0.14), (r * 0.72, r * 0.5), (r * 1.0, r * 0.95), (r * 0.6, r * 1.1)], "kosc", sides=7, e=0.8)
    if thorn:
        m = join(m, claw(thorn, 1.1).turn(z=-62).move(r * 0.7, r * 0.5, 0))
    return m


def staff():
    # the spine of a dragon's tail: it climbs the haft and coils round the eye
    c = v3(0.06, 2.96, 0)
    P = curve([(0, 2.24, 0), (-0.16, 2.44, 0), (-0.36, 2.72, 0), (-0.36, 3.08, 0), (-0.1, 3.36, 0), (0.26, 3.32, 0), (0.44, 3.04, 0), (0.36, 2.74, 0), (0.18, 2.62, 0)], 41)
    coils = []
    n = 12
    for i in range(n):
        t = 0.02 + 0.8 * i / n
        p, d, L = along(P, t)
        r = 0.13 * (1 - 0.5 * i / n)
        h = L * 0.8 / n * 1.02
        big = r > 0.095
        q = vertebra(0.12, 0.17)
        coils.append(q.scale(-r / 0.12, h / 0.132, r / 0.12).point(d, p, up=(0, 0, 1)))
    tail_ = horn([tuple(along(P, t)[0]) for t in (0.8, 0.88, 0.95, 1.0)], 0.07, "zloto", sides=6, n=7, power=0.7, e=pale)
    spine = [vertebra(0.13).move(0, 1.26 + 0.141 * i, 0) for i in range(7)]
    return join(
        *rod_(0.09, ((-1.6, -0.72, "luska"), (-0.72, 0.72, "uchwyt"), (0.72, 1.24, "luska"), (1.24, 2.2, "czern")), (-1.14, -0.72, 0.72, 1.2, 2.2)),
        clawfoot(0.1, 0.46).move(0, -1.52, 0), *spine, ring(claw(0.22, 1.1).turn(z=-34).move(0.1, 2.2, 0), 4, start=45),
        *coils, tail_, sweep(P[:36], lambda t: 0.06 * (1 - 0.5 * t), "czern", sides=5),
        eyeball(0.235).move(*c),
        *[horn([tuple(c + v3(0.22 * math.cos(q), 0.22 * math.sin(q), 0)), tuple(c + v3(0.3 * math.cos(q), 0.3 * math.sin(q), 0)), tuple(c + v3(0.38 * math.cos(q), 0.38 * math.sin(q), 0))], 0.05, "zloto", sides=5, n=4)
          for q in map(math.radians, (90, 200, 320))],
    )


def runestaff():
    # a skull gaping at the sky, a flame of amber between its jaws, black horns about it
    y = 2.72
    head = dragon(tris=520, horns=False, gape=1.5).scale(1.08).turn(x=-90).turn(y=90)
    return join(
        *rod_(0.088, ((-1.6, -0.72, "luska"), (-0.72, 0.72, "uchwyt"), (0.72, 2.4, "luska")), (-0.72, 0.72)), coil(-1.5, -0.78, 0.09, 1.7, 0.032), coil(0.78, 2.2, 0.09, 3.2, 0.034),
        *[claw(0.17, 1.1).turn(z=-50).move(0.09, h, 0).turn(y=a) for h, a in ((1.0, 20), (1.35, 200), (1.7, 60), (2.02, 250))],
        eyefoot(0.15, 0.1).move(0, -1.55, 0), cup(0.1, 0.36, flare=2.1).move(0, 2.2, 0),
        head.move(0.0, y + 0.02, 0), ring(claw(0.24, 1.1).turn(z=-40).move(0.16, 2.44, 0), 4, start=45),
        mirror(join(ribbed(((0.12, 2.62, 0), (0.42, 2.66, 0), (0.62, 2.92, 0), (0.56, 3.28, 0), (0.36, 3.52, 0)), 0.1, 15), ribbed(((0.14, 2.5, 0), (0.36, 2.44, 0), (0.54, 2.52, 0), (0.62, 2.66, 0)), 0.06, 8, sides=5))),
        crystal(0.085, 0.5, "blask", at=(-0.06, 3.3, 0), sides=6, cut=0.6),
    )


def ray(l, w, s=1):
    """Polygon of a waving sun ray along +Y."""
    a = [(-w / 2, 0), (-w * 0.62, l * 0.25), (-w * 0.1, l * 0.55), (-w * 0.35 * 0 + w * 0.05, l * 0.78), (w * 0.75, l), (w * 0.62, l * 0.7), (w * 0.52, l * 0.45), (w * 0.35, l * 0.22), (w / 2, 0)]
    return affinity.scale(Polygon(a), s, 1, origin=(0, 0))


def holystaff():
    y = 3.2
    long_ = unary_union([affinity.rotate(affinity.translate(ray(0.44, 0.19), 0, 0.2), -45 * i, origin=(0, 0)) for i in range(8)] + [disc(0.25, 16)]).difference(disc(0.17, 12))
    short = unary_union([affinity.rotate(affinity.translate(ray(0.27, 0.13), 0, 0.2), -45 * i - 22.5, origin=(0, 0)) for i in range(8)] + [disc(0.24, 16)]).difference(disc(0.16, 12))
    eye_ = eyeball(0.195, 14, 9, 2)
    sun = join(plate(long_, 0.085, "zloto", bevel=0.05), plate(short, 0.05, "kosc", bevel=0.035), torus(0.215, 0.035, "zloto", axis="z", n=16, sides=6), eye_)
    return join(
        *rod_(0.086, ((-1.5, -0.72, "czern"), (-0.72, 0.72, "uchwyt"), (0.72, 2.4, "czern")), (-1.1, -0.72, 0.72, 1.28, 1.84)), goldpoint(0.62, 0.095).move(0, -1.3, 0),
        *[ring(claw(0.17, 1.1).turn(z=-36).move(0.09, h, 0), 3) for h in (1.3, 1.86)],
        cup(0.095, 0.34).move(0, 2.3, 0), turned([(0.08, 0), (0.12, 0.06), (0.07, 0.2), (0.09, 0.28), (0.05, 0.4)], "zloto", at=(0, 2.6, 0), sides=7),
        # two small wings bear the sun up
        join(mirror(wing((0.07, 2.5), (0.36, 2.44), ((0.52, 2.78), (0.36, 2.82), (0.2, 2.76)), (0.08, 2.62), mem="blonak", r=0.03, thumb=0.14)), sun.scale(1.12).move(0, y, 0)).turn(y=90),
    )


# ------------------------------------------------------------------------------------------------ bows

LIMBS = {
    # short and strong, ending in black horns that curl forwards
    "shortbow": [(0, 0.3, 0), (0.04, 0.5, 0), (0.18, 0.74, 0), (0.17, 1.06, 0), (-0.08, 1.34, 0)],
    # two wings: deep recurves whose backs are a saw of bone
    "bow": [(0, 0.3, 0), (0.05, 0.48, 0), (0.27, 0.74, 0), (0.3, 1.1, 0), (0.1, 1.44, 0), (-0.16, 1.7, 0), (-0.26, 1.88, 0), (-0.16, 2.06, 0)],
    # a long even arch of bone with a fin of scales under it
    "longbow": [(0, 0.3, 0), (0.12, 0.7, 0), (0.15, 1.2, 0), (0.04, 1.7, 0), (-0.2, 2.12, 0), (-0.48, 2.4, 0)],
}


def limb_(k):
    return curve(LIMBS[k], 17)


def saw(P, t0, t1, n, h, root=-0.03, lean=0.55, side=1):
    """Polygon of a fin along a limb: n hooked teeth on its outer side (side=-1: inner), h = function of the share or number."""
    pts, base = [], []
    for i in range(n):
        for f, k in ((0.0, 0.32), (0.62, 0.62), (1.0 + lean * 0.5, 1.0), (0.96, 0.34)):
            t = t0 + (t1 - t0) * (i + f) / n
            s = min(1, (i + min(f, 1)) / n)
            p, d, _ = along(P, min(1, t))
            nrm = v3(d[1], -d[0], 0) * side
            q = p + nrm * _at_(h, s) * k
            pts.append((q[0], q[1]))
    for j in range(3 * n, -1, -1):
        p, d, _ = along(P, t0 + (t1 - t0) * j / (3 * n))
        q = p + v3(d[1], -d[0], 0) * side * root
        base.append((q[0], q[1]))
    g = poly(pts + base)
    return max(getattr(g, "geoms", [g]), key=lambda q: q.area)


def _at_(h, s):
    return h(s) if callable(h) else h


def shortbow():
    P = limb_("shortbow")
    e = P[-1]
    Q = P[6:]
    one = join(
        sweep(P[:9], [0.095, 0.115, 0.125, 0.1], "luska", sides=8, flat=0.8, up=(0, 0, 1)), sweep(P[6:], [0.09, 0.1, 0.085, 0.07], "kosc", sides=8, flat=0.75, up=(0, 0, 1)),
        plate(saw(P, 0.5, 0.92, 4, 0.2), 0.03, "kosc", bevel=0.03),
        turned([(0.095, 0), (0.15, 0.04), (0.12, 0.12), (0.1, 0.18)], "zlotor", at=(0, 0.24, 0), sides=8),
        on_back(P, 0.4, hoop(0.115, 0, 0.12).scale(1, 1, 0.82)), on_back(P, 0.4, claw(0.3, 1.1).turn(z=-40), 0.08), on_back(P, 0.4, claw(0.22, 1.1, left=True).turn(z=40), -0.08),
        on_back(P, 0.94, hoop(0.075, 0, 0.12)),
        # the black horn at the end
        ribbed((tuple(P[-2]), tuple(e), (-0.12, 1.52, 0), (0.1, 1.68, 0), (0.33, 1.56, 0), (0.36, 1.34, 0)), 0.092, 17, bump=0.1, power=0.6), on_back(P, 1.0, claw(0.2, 1.1, left=True).turn(z=30), -0.03),
    )
    eyes = both(eye(0.1).scale(1, 1, 1).move(0.05, 0.47, 0.075))
    return join(grip(-0.3, 0.3, 0.098), mirror(one, "y"), eyes, eyes.copy().turn(x=180), strand([(e[0] - 0.05, -e[1], 0), (e[0] - 0.05, e[1], 0)], 0.014, "ciecwa"))


def bow():
    P = limb_("bow")
    e = P[-1]
    one = join(
        sweep(P, [0.088, 0.1, 0.1, 0.085, 0.066, 0.05, 0.036], "kosc", sides=8, flat=0.7, up=(0, 0, 1)),
        # one sawn fin of bone from the shoulder to the tip
        plate(saw(P, 0.17, 0.8, 8, lambda s: 0.27 * (0.55 + 0.45 * math.sin(math.pi * min(1, s * 1.5))) * (1 - 0.45 * s)), 0.032, "kosc", bevel=0.04, edge="zab"),
        sweep(P[:6], [0.1, 0.112, 0.1], "luska", sides=8, flat=0.8, up=(0, 0, 1)), turned([(0.095, 0), (0.15, 0.05), (0.11, 0.14), (0.09, 0.2)], "zlotor", at=(0, 0.25, 0), sides=8),
        on_back(P, 0.17, join(hoop(0.105, 0, 0.13).scale(1, 1, 0.85), claw(0.34, 1.1).turn(z=-24).move(0.08, 0, 0), claw(0.24, 1.1, left=True).turn(z=26).move(-0.07, 0, 0))),
        on_back(P, 0.84, hoop(0.055, 0, 0.09)),
        horn([tuple(P[-3]), tuple(e), (e[0] + 0.12, e[1] + 0.07, 0), (e[0] + 0.3, e[1] + 0.04, 0)], 0.06, "zloto", sides=6, n=8, power=0.5, e=pale),
    )
    x = e[0] - 0.09
    eyes = both(eye(0.07).move(0.01, 0.42, 0.075))
    return join(grip(-0.3, 0.3, 0.098), mirror(one, "y"), eyes, eyes.copy().turn(x=180), strand([(x, -1.88, 0), (x, 1.88, 0)], 0.012, "ciecwa"))


def longbow():
    P = limb_("longbow")
    e = P[-1]
    # the fin: a strip of black hide stretched on the belly side
    a = [along(P, t) for t in np.linspace(0.16, 0.72, 9)]
    fin = poly([(p[0], p[1]) for p, _, _ in a] + [(p[0] - d[1] * w, p[1] + d[0] * w) for (p, d, _), w in zip(a[::-1], (0.0, 0.2, 0.08, 0.24, 0.1, 0.27, 0.11, 0.24, 0.05))])
    one = join(
        sweep(P, [0.09, 0.1, 0.085, 0.07, 0.055, 0.045], "kosc", sides=8, flat=0.75, up=(0, 0, 1)), slab(fin, 0.045, "luska", 0.02),
        sweep(P[:4], [0.1, 0.115, 0.1], "luska", sides=8, flat=0.85, up=(0, 0, 1)), turned([(0.092, 0), (0.14, 0.05), (0.1, 0.14), (0.1, 0.2)], "zlotor", at=(0, 0.25, 0), sides=8),
        # a fork of bone where the hide begins, thorns farther on
        on_back(P, 0.2, join(hoop(0.105, 0, 0.12).scale(1, 1, 0.85), claw(0.42, 1.0, "zab").turn(z=-26).move(0.07, 0, 0))), on_back(P, 0.31, claw(0.34, 1.0, "zab").turn(z=-26), 0.04),
        *[on_back(P, t, claw(l, 1.0, "zloto").turn(z=-34), 0.03) for t, l in ((0.5, 0.24), (0.66, 0.22), (0.8, 0.2))], on_back(P, 0.72, hoop(0.06, 0, 0.1)), on_back(P, 0.92, hoop(0.048, 0, 0.08)),
        ribbed((tuple(P[-2]), tuple(e), (e[0] - 0.06, e[1] + 0.1, 0), (e[0] + 0.06, e[1] + 0.24, 0), (e[0] + 0.22, e[1] + 0.2, 0)), 0.062, 10),
    )
    eyes = both(eye(0.075).move(0.03, 0.42, 0.075))
    return join(grip(-0.3, 0.3, 0.095), mirror(one, "y"), eyes, eyes.copy().turn(x=180), strand([(e[0], -e[1], 0), (e[0], e[1], 0)], 0.011, "ciecwa"))


# ------------------------------------------------------------------------------------------------ crossbows

def out_z(m, lean):
    """A piece along +Y, its hook to +X, laid on the bow's right half: leaning by `lean` degrees outwards."""
    return m.turn(y=-90).turn(x=lean)


def butt(P, r, mat, flat=0.7):
    return sweep(curve(P, 7), r, mat, sides=10, flat=flat, up=(0, 0, 1))


def crossbow():
    """A hunter's piece: two bone horns for a bow, gold claws at their ends, a butt that opens like a gaping snout."""
    h = curve([(0.05, 1.18, 0.02), (0.05, 1.32, 0.3), (0.05, 1.28, 0.62), (0.05, 1.04, 0.86)], 11)
    half = join(sweep(h, lambda t: 0.085 + 0.045 * math.sin(math.pi * min(1, t * 1.25)) - 0.03 * t, "kosc", sides=7, flat=0.75, up=(1, 0, 0)),
                horn([tuple(h[-2]), tuple(h[-1]), (0.05, 0.88, 0.9), (0.05, 0.74, 0.82)], 0.09, "zloto", sides=6, n=7, power=0.55, e=pale),
                *[sweep([along(h, t)[0] - along(h, t)[1] * 0.045, along(h, t)[0] + along(h, t)[1] * 0.045], r, "zloto", sides=8) for t, r in ((0.12, 0.13), (0.5, 0.145), (0.86, 0.11))],
                *[out_z(claw(l, 1.1), a).move(0.05, y, z) for y, z, l, a in ((1.38, 0.42, 0.26, 20), (1.3, 0.66, 0.24, 48), (1.16, 0.84, 0.22, 74))])
    shoe = join(fit(turned([(0.86, 0.2), (0.98, 0.17), (0.96, 0.08), (1.14, -0.02), (1.08, -0.08), (0.7, -0.1), (0, -0.101)], "zloto", sides=10, e=0.8), 0.2).scale(0.21, 1, 0.155),
                claw(0.18, 1.3, left=True).turn(z=-112).move(0.18, 0.02, 0), claw(0.24, 1.3).turn(z=112).move(-0.18, 0.02, 0)).turn(z=-19).move(-0.25, -0.64, 0)
    return join(
        butt([(-0.25, -0.66, 0), (-0.2, -0.48, 0), (-0.09, -0.3, 0), (-0.03, -0.14, 0)], [0.19, 0.19, 0.175, 0.145, 0.12, 0.108], "luska"),
        sweep(line((-0.03, -0.16, 0), (-0.03, 0.3, 0), 3), 0.105, "uchwyt", sides=10), # the shoe of the butt: gold, with the eye looking back and hooked corners
        shoe, eye(0.1).turn(x=90).turn(z=-19).move(-0.265, -0.73, 0),
        both(slab(poly([(-0.13, -0.24), (-0.07, -0.46), (-0.2, -0.66), (-0.32, -0.5), (-0.24, -0.4)]), 0.03, "zloto", 0.02, back=False).move(0, 0, 0.11)),
        slab(poly([(0.09, 0.24), (0.09, 1.26), (-0.08, 1.24), (-0.14, 0.9), (-0.17, 0.42), (-0.12, 0.24)]), 0.1, "czern", 0.03),
        slab(poly([(0.1, 0.26), (0.1, 0.4), (-0.02, 0.62), (-0.2, 0.5), (-0.14, 0.26)]), 0.12, "zloto", 0.03), both(eye(0.085).turn(z=0).move(-0.05, 0.44, 0.1)),
        slab(box(0.08, 0.3, 0.135, 1.4), 0.045, "zloto", 0.012), plate(box(0.13, 0.34, 0.15, 1.38), 0.018, "czern", bevel=0),
        slab(poly([(0.13, 1.06), (0.2, 1.2), (0.12, 1.34), (0.02, 1.52), (-0.1, 1.34), (-0.14, 1.2), (-0.1, 1.04)]), 0.13, "zloto", 0.035),
        mirror(half, "z"),
        strand([(0.13, 0.96, 0.86), (0.155, 0.56, 0.0), (0.13, 0.96, -0.86)], 0.014, "ciecwa"), turned([(0.018, 0), (0.018, 0.84), (0.05, 0.87), (0, 1.06)], "zab", at=(0.17, 0.56, 0), sides=5),
        sweep(curve([(-0.13, 0.5, 0), (-0.3, 0.42, 0), (-0.31, 0.24, 0), (-0.13, 0.18, 0)], 9), 0.026, "zloto", sides=5), claw(0.15, 0.9, "rog").turn(z=170).move(-0.14, 0.4, 0),
    )


def heavycrossbow():
    """A siege piece: the dragon looks out over the muzzle, its bow the bare fingers of two wings, a crank on its flank."""
    rib = lambda P, r: sweep(curve(P, 8), lambda t: r * (1.2 - 0.5 * t) * (1 + 0.25 * (abs(t - 0.5) > 0.45)), "kosc", sides=6, up=(1, 0, 0), flat=0.8)
    tip = (0.05, 1.12, 1.08)
    out = [(0.05, 1.5, 0.1), (0.05, 1.6, 0.44), (0.05, 1.46, 0.82), tip]
    half = join(rib(out, 0.085), rib([(0.05, 1.36, 0.1), (0.05, 1.42, 0.42), (0.05, 1.34, 0.76), (0.05, 1.12, 1.04)], 0.06), rib([(0.05, 1.22, 0.1), (0.05, 1.25, 0.4), (0.05, 1.2, 0.72), (0.05, 1.08, 1.0)], 0.05),
                *[out_z(claw(l, 1.1), a).move(0.05, y, z) for y, z, l, a in ((1.62, 0.3, 0.26, 8), (1.63, 0.5, 0.28, 18), (1.57, 0.7, 0.28, 32), (1.45, 0.88, 0.27, 48), (1.27, 1.02, 0.26, 68))],
                slab(box(-0.075, -0.25, 0.075, 0.2), 0.07, "zloto", 0.025).turn(x=20).move(0.05, 1.42, 0.62), slab(box(-0.09, -0.25, 0.09, 0.22), 0.08, "zloto", 0.03).move(0.05, 1.38, 0.16),
                horn([(0.05, 1.22, 0.98), (0.05, 1.08, 1.12), (0.05, 0.92, 1.14), (0.05, 0.78, 1.06)], 0.1, "zloto", sides=6, n=7, power=0.55, e=pale))
    crank = join(turned([(0.19, -0.02), (0.2, 0.05), (0.15, 0.09), (0.05, 0.1)], "zloto", axis=(0, 0, 1), sides=10, e=0.8), eye(0.1).move(0, 0, 0.08),
                 sweep(curve([(0.06, -0.1, 0.09), (0.02, -0.22, 0.16), (-0.02, -0.34, 0.2)], 5), 0.036, "zloto", sides=5), turned([(0.045, 0), (0.062, 0.04), (0.05, 0.16), (0.068, 0.26), (0, 0.32)], "luska", axis=(0, 0, 1), at=(-0.02, -0.35, 0.16), sides=7),
                 *[claw(0.12, 1.1).turn(z=-60 * i).move(0.19 * math.sin(math.radians(60 * i)), 0.19 * math.cos(math.radians(60 * i)), 0.02) for i in (0, 1, 2, 4, 5)])
    return join(
        butt([(-0.33, -0.76, 0), (-0.26, -0.56, 0), (-0.11, -0.34, 0), (-0.03, -0.16, 0)], [0.225, 0.225, 0.2, 0.165, 0.135, 0.115], "luska", 0.68),
        sweep(line((-0.03, -0.18, 0), (-0.03, 0.3, 0), 3), 0.108, "uchwyt", sides=10),
        slab(poly([(0.12, -0.02 + 0), (0.13, 0.1), (-0.24, 0.1), (-0.26, -0.02)]), 0.17, "zloto", 0.04).turn(z=-22).move(-0.32, -0.8, 0), plate(poly([(-0.2, -0.02), (0.08, -0.02), (0.08, 0.02), (-0.2, 0.02)]), 0.13, "czern", bevel=0).turn(z=-22).move(-0.325, -0.815, 0),
        *[claw(l, 1.1, left=True).turn(z=a).move(x, y, 0) for x, y, l, a in ((-0.36, -0.4, 0.2, 60), (-0.26, -0.24, 0.17, 50))],
        slab(poly([(0.11, 0.24), (0.11, 1.5), (-0.1, 1.5), (-0.17, 1.2), (-0.2, 0.44), (-0.14, 0.24)]), 0.12, "czern", 0.035),
        slab(poly([(0.12, 0.26), (0.12, 0.4), (0.0, 0.56), (-0.22, 0.46), (-0.17, 0.26)]), 0.14, "zloto", 0.03), slab(poly([(0.1, 0.96), (0.1, 1.16), (-0.17, 1.2), (-0.2, 1.0)]), 0.135, "zlotor", 0.025),
        crank.move(-0.04, 0.74, 0.13), turned([(0.13, 0), (0.12, 0.05), (0, 0.08)], "zloto", axis=(0, 0, -1), at=(-0.04, 0.74, -0.11), sides=8),
        slab(box(0.1, 0.4, 0.155, 1.56), 0.05, "zloto", 0.014), plate(box(0.15, 0.44, 0.17, 1.54), 0.02, "czern", bevel=0),
        mirror(half, "z"),
        # the head: its snout forwards, its crown up
        dragon(tris=440, horns=False, gape=0.7).scale(0.72).turn(x=-90).turn(y=90).scale(1, 1, 1).turn(y=180).move(0.03, 1.66, 0),
        mirror(ribbed(((0.06, 1.62, 0.06), (0.2, 1.5, 0.12), (0.28, 1.34, 0.16), (0.3, 1.18, 0.16)), 0.05, 8, sides=5), "z"),
        strand([(0.13, 1.0, 1.08), (0.185, 0.86, 0.0), (0.13, 1.0, -1.08)], 0.018, "ciecwa"), turned([(0.022, 0), (0.022, 0.5), (0.055, 0.53), (0, 0.72)], "zab", at=(0.195, 0.86, 0), sides=5),
        sweep(curve([(-0.17, 0.54, 0), (-0.37, 0.46, 0), (-0.39, 0.26, 0), (-0.14, 0.18, 0)], 9), 0.03, "zloto", sides=5), claw(0.17, 0.9, "rog").turn(z=170).move(-0.18, 0.44, 0),
    )


# ------------------------------------------------------------------------------------------------ the other hand

SHIELD = [(0.0, 1.1), (0.08, 0.92), (0.3, 0.82), (0.56, 0.84), (0.82, 1.02), (0.78, 0.76), (0.86, 0.6), (0.74, 0.42), (0.72, 0.1), (0.86, 0.02), (0.68, -0.18), (0.58, -0.44), (0.62, -0.58), (0.42, -0.7), (0.2, -0.94), (0.0, -1.18)]


def shield():
    """A kite with thorned flanks, folded down the middle: a skeleton of bone and gold over four fields of black scales."""
    a = 13
    deep = math.tan(math.radians(a)) * 0.86
    half = poly(SHIELD)
    inner = half.buffer(-0.1, join_style=2).intersection(box(0.09, -2, 2, 2))
    upper = path([(0.1, 0.12), (0.16, 0.34), (0.12, 0.72)], [(0.12, 0.72), (0.4, 0.68), (0.66, 0.74)], [(0.66, 0.74), (0.62, 0.5), (0.62, 0.22)], [(0.62, 0.22), (0.42, 0.2), (0.26, 0.05), (0.1, 0.12)]).intersection(inner)
    lower = path([(0.1, -0.14), (0.3, -0.06), (0.44, 0.06), (0.6, 0.07)], [(0.6, 0.07), (0.56, -0.24), (0.44, -0.5)], [(0.44, -0.5), (0.26, -0.68), (0.1, -0.88)], [(0.1, -0.88), (0.14, -0.6), (0.18, -0.36), (0.1, -0.14)]).intersection(inner)
    fields = unary_union([upper, lower])
    back_ = plate(half, 0.03, "czern", bevel=0)
    rear = back_.V[:, 2] < 0
    back_.turn(y=a).move(0, 0, deep)
    back_.V[rear, 2] = -0.05
    bone_ = half.buffer(-0.05, join_style=2).difference(fields)
    part = join(slab(half.difference(half.buffer(-0.075, join_style=2).union(box(-1, -2, 0.0001, 2))), 0.075, "zloto", 0.026, back=False), slab(bone_, 0.06, "kosc", 0.03, back=False), shingles(fields, 0.1, 0.3, 0.02).move(0, 0, 0.032),
                # gold tendrils round the fields
                *[claw(l, 1.0).turn(z=-g).move(x, y, 0.06) for x, y, l, g in ((0.16, 0.14, 0.24, -8), (0.3, 0.09, 0.22, 60), (0.17, -0.2, 0.24, 188), (0.33, -0.04, 0.2, 100))],
                horn([(0.6, 0.86, 0.03), (0.74, 0.98, 0.04), (0.88, 1.1, 0.02), (0.92, 1.24, 0)], 0.075, "zloto", sides=6, n=6, e=pale), claw(0.26, 1.1).turn(z=-62).move(0.72, 0.03, 0.03), claw(0.2, 1.1).turn(z=-100).move(0.55, -0.56, 0.03),
                ).turn(y=a).move(0, 0, deep)
    m = join(mirror(join(back_, part)),
             slab(poly([(0, 1.22), (0.1, 0.94), (0.055, 0.6), (0.05, 0.36), (-0.05, 0.36), (-0.055, 0.6), (-0.1, 0.94)]), 0.09, "zloto", 0.04, back=False).move(0, 0, deep),
             slab(poly([(0, -1.26), (0.1, -0.94), (0.05, -0.66), (0.05, -0.34), (-0.05, -0.34), (-0.05, -0.66), (-0.1, -0.94)]), 0.09, "zloto", 0.04, back=False).move(0, 0, deep),
             eye(0.22).move(0, 0, deep + 0.05), *[claw(0.3, 1.1, left=s < 0).turn(z=-s * g).move(s * 0.24, y, deep + 0.03) for s in (1, -1) for y, g in ((0.12, 34), (-0.12, 146))])
    m.V[:, 2] = np.maximum(m.V[:, 2], -0.05)
    m.V[:, 1] += 0.02
    return m.turn(y=90)


SEC = [(0.8 * math.cos(TAU * k / 12), 0.98 * math.sin(TAU * k / 12)) for k in range(12)]


def quiver():
    """A length of the dragon's neck: black scales, its spine and ribs lying outside, a torn crown of gold for a mouth."""
    bodyr = lambda y: float(np.interp(y, [-1.05, -0.5, 0.2, 0.6], [0.225, 0.265, 0.3, 0.315]))
    crown = []
    for i in range(10):
        q = 36 * i
        l = 0.3 if i % 2 == 0 else 0.2
        c, s = math.cos(math.radians(q)), math.sin(math.radians(q))
        crown.append(claw(l, 1.25).turn(z=-24).turn(y=-q).move(0.8 * 0.33 * c, 0.62, 0.98 * 0.33 * s))
    # the ribs of one broad face, built looking at +Z
    ribs = []
    for i, y in enumerate((0.12, -0.14, -0.38, -0.6, -0.8)):
        k = 1 - 0.09 * i
        for s in (1, -1):
            ribs.append(horn([(0.0, y - 0.05, 0.02), (s * 0.13 * k, y - 0.01, 0.015), (s * 0.23 * k, y + 0.09, -0.07), (s * 0.26 * k, y + 0.2, -0.17)], 0.05 * k, "kosc", sides=5, n=6, power=0.55, e=pale))
    spine = [plate(poly([(0, 0.11), (0.055, 0.03), (0.035, -0.09), (-0.035, -0.09), (-0.055, 0.03)]), 0.045, "kosc", bevel=0.03, back=False).move(0, 0.1 - 0.2 * i, 0.02) for i in range(6)]
    face = join(*ribs, *spine).turn(y=90)
    face = face.warp(lambda V: np.stack([V[:, 0] + np.interp(V[:, 1], [-1.05, -0.5, 0.2, 0.6], [0.225, 0.265, 0.3, 0.315]) * 0.8, V[:, 1], V[:, 2]], 1))
    arrow = join(sweep(line((0, 0.3, 0), (0, 1.02, 0), 2), 0.022, "drzewce", sides=4), ring(plate(poly([(0.0, 0.66), (0.085, 0.76), (0.075, 0.98), (0.0, 1.04)]), 0.01, "rog", bevel=0), 3),
                 turned([(0.022, 0.99), (0.058, 1.05), (0.036, 1.14), (0, 1.32)], "zab", sides=4, smooth=False, e=0.5))
    spots = ((0.02, 0.0, 0.08), (0.08, 0.12, -0.02), (-0.08, 0.13, 0.03), (0.09, -0.13, 0.02), (-0.08, -0.12, -0.05), (0.0, 0.24, -0.06), (0.01, -0.24, -0.02))
    strap = curve([(0, 0.42, -0.32), (0, 0.34, -0.5), (0, -0.1, -0.57), (0, -0.56, -0.47), (0, -0.76, -0.27)], 11)
    eyes = eye(0.1).turn(y=90).move(0.245, 0.37, 0)
    ring_ = lambda y, h, mat="zloto", k=0.03: turned([(bodyr(y) * 0.95, -h / 2), (bodyr(y) + k, -h * 0.35), (bodyr(y) + k, h * 0.35), (bodyr(y) * 0.95, h / 2)], mat, at=(0, y, 0), section=SEC, e=0.8)
    return join(
        turned([(0.225, -1.05), (0.265, -0.5), (0.3, 0.2), (0.315, 0.6)], "luska", section=SEC), turned([(0.3, 0), (0, 0.002)], "czern", at=(0, 0.6, 0), section=SEC),
        ring_(0.6, 0.1, k=0.04), ring_(0.24, 0.07), ring_(-1.0, 0.08), ring_(0.42, 0.28, "zlotor", 0.012), *crown,
        # the foot: a gold cap with three talons
        turned([(0.235, 0.02), (0.24, -0.06), (0.15, -0.16), (0, -0.22)], "zloto", at=(0, -1.02, 0), section=SEC, e=0.8),
        *[claw(0.24, 1.2).turn(z=-158).turn(y=-q).move(0.15 * math.cos(math.radians(q)), -1.06, 0.19 * math.sin(math.radians(q))) for q in (0, 90, 180, 270)],
        face, face.copy().turn(y=180), eyes, eyes.copy().turn(y=180),
        # thorns down the flank that is not carried
        *[claw(l, 1.1).turn(z=-46).turn(y=-90).move(0, y, bodyr(y) * 0.95) for y, l in ((0.1, 0.24), (-0.16, 0.22), (-0.4, 0.2), (-0.62, 0.18), (-0.82, 0.16))],
        copies(arrow, [lambda c, p=p: c.turn(y=300 * p[1]).turn(x=p[1] * 22, z=-p[0] * 40).move(p[0], p[2] - 0.02, p[1]) for p in spots]),
        sweep(strap, 0.075, "skora", sides=6, flat=0.4, up=(0, 0.3, -1)), *[slab(box(-0.1, -0.05, 0.1, 0.05), 0.05, "zloto", 0.02).move(0, y, z) for y, z in ((0.42, -0.35), (-0.74, -0.27))],
        slab(box(-0.09, -0.04, 0.09, 0.04), 0.06, "zloto", 0.02).move(0, -0.1, -0.57),
    )


def tome():
    W, H, D = 0.41, 0.53, 0.14
    board_ = plate(box(-W, -H, W, H), 0.034, "czern", bevel=0.016, sharp=False, rim=0.02)
    # corners of bone with a torn inner edge, gold under them
    cor = [(W + 0.014, H + 0.014), (W - 0.3, H + 0.014), (W - 0.24, H - 0.05), (W - 0.17, H - 0.03), (W - 0.17, H - 0.12), (W - 0.09, H - 0.11), (W - 0.12, H - 0.2), (W - 0.04, H - 0.22), (W + 0.014, H - 0.34)]
    corner = join(slab(poly(cor), 0.03, "kosc", 0.016), slab(poly([(W + 0.03, H + 0.03), (W - 0.2, H + 0.03), (W - 0.16, H - 0.035), (W - 0.035, H - 0.035), (W - 0.035, H - 0.17), (W + 0.03, H - 0.22)]), 0.042, "zloto", 0.014))
    sign = path([(0, 0.4), (0.03, 0.26), (0.1, 0.2)], [(0.1, 0.2), (0.17, 0.25), (0.2, 0.33)], [(0.2, 0.33), (0.21, 0.2), (0.16, 0.09)], [(0.16, 0.09), (0.21, 0.06), (0.26, 0.0)], [(0.26, 0.0), (0.21, -0.06), (0.16, -0.09)],
                [(0.16, -0.09), (0.21, -0.2), (0.2, -0.33)], [(0.2, -0.33), (0.17, -0.25), (0.1, -0.2)], [(0.1, -0.2), (0.03, -0.26), (0, -0.42)], [(0, -0.42), (0, 0.4)])
    field_ = box(-W + 0.12, -H + 0.03, W - 0.02, H - 0.03)
    face = join(shingles(field_, 0.056, 0.15, 0.012, inside=-0.02), mirror(mirror(corner, "x"), "y"), *[stud(x * (W - 0.06), y * (H - 0.06), 0.04, 0.026) for x in (1, -1) for y in (1, -1)],
                mirror(plate(sign, 0.034, "zloto", bevel=0.02, back=False)), eye(0.125).move(0, 0, 0.026), slab(box(-W + 0.08, -H + 0.02, -W + 0.115, H - 0.02), 0.026, "zloto", 0.01))
    clasp = join(slab(poly([(W - 0.2, 0), (W - 0.1, 0.1), (W + 0.02, 0.14), (W + 0.05, 0.05), (W + 0.05, -0.05), (W + 0.02, -0.14), (W - 0.1, -0.1)]), 0.034, "zloto", 0.018), stud(W - 0.06, 0, 0.03, 0.05, "blask"))
    return join(
        copies(board_, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]), plate(box(-W + 0.03, -H + 0.035, W - 0.045, H - 0.035), D - 0.03, "kartki", bevel=0),
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.028, "uchwyt", sides=12),
        copies(turned([(D + 0.02, -0.05), (D + 0.055, -0.03), (D + 0.055, 0.03), (D + 0.02, 0.05)], "zloto", sides=12, e=0.8), [dict(move=(-W, y, 0)) for y in (-0.48, -0.24, 0.0, 0.24, 0.48)]),
        face.move(0, 0, D + 0.034), face.copy().turn(y=180).scale(1, 1, 1), slab(box(W - 0.03, -0.06, W + 0.05, 0.06), D + 0.045, "czern", 0.02), clasp.move(0, 0, D + 0.05), clasp.copy().scale(1, 1, -1),
        # the ridge of the dragon's back stands on the spine
        *[claw(l, 1.15, left=True).turn(z=80).move(-W - 0.14, y, 0) for y, l in ((0.36, 0.13), (0.12, 0.16), (-0.12, 0.16), (-0.36, 0.13))],
    )


def orb():
    """The eye itself, gripped by the dragon's hand; the wrist ends in a torn cuff of gold."""
    c, R = (0, 0.1, 0), 0.265
    fing = lambda l, a: talon(l, w=1.05).warp(lambda V: np.stack([V[:, 0] - 1.1 * np.maximum(0, V[:, 1] - 0.36) ** 2, V[:, 1], V[:, 2]], 1)).turn(z=-14).move(0.2, -0.17, 0).turn(y=a)
    m = join(
        eyeball(R, 20, 13, 2).turn(y=90).move(*c),
        *[fing(l, a) for l, a in ((0.64, 38), (0.7, 90), (0.64, 142), (0.66, 218), (0.66, 322), (0.72, 270))],
        turned([(0.1, -0.3), (0.2, -0.2), (0.21, -0.13), (0.1, -0.1)], "kosc", sides=9), turned([(0.19, -0.44), (0.14, -0.36), (0.13, -0.28), (0.17, -0.22)], "luska", sides=10),
        turned([(0.0, -0.47), (0.22, -0.47), (0.24, -0.44), (0.18, -0.4), (0.15, -0.38)], "zloto", sides=10, e=0.8), hoop(0.135, -0.29, 0.05), ring(claw(0.2, 1.2).turn(z=-116).move(0.17, -0.4, 0), 6, start=0),
        ring(claw(0.12, 1.2).turn(z=-50).move(0.17, -0.2, 0), 6, start=20),
    )
    return m.scale(0.74)


def relic():
    """The eye on an altar: horns of gold before it, a black wing folded round its back."""
    c = (0.04, 0.06, 0)
    leg = horn([(0.08, -0.36, 0), (0.18, -0.4, 0), (0.28, -0.5, 0), (0.36, -0.56, 0)], 0.075, "zloto", sides=6, n=6, power=0.4, e=pale)
    # feathers of scale in the wing: a fan of plates about the eye, on the -X side
    pl = []
    for row, (r, n, l) in enumerate(((0.34, 9, 0.26), (0.36, 7, 0.24))):
        for i in range(n):
            q = -80 + 160 * i / (n - 1)
            pl.append(leaf(l, 0.2, 0.02, "plytka", n=4, belly=0.4, bevel=0.3).turn(y=90).turn(z=8).turn(x=q).move(-0.16 - 0.05 * row, 0.06 + 0.0 * row + r * math.cos(math.radians(q)), r * math.sin(math.radians(q))))
    back_ = turned([(0.36, 0), (0.37, 0.06), (0.22, 0.14), (0, 0.17)], "luska", axis=(-1, 0, 0), at=(-0.12, 0.06, 0), sides=16)
    front = lambda z, s: join(sweep(curve([(0.06, -0.3, z * 0.5), (0.2, -0.26, z), (0.27, -0.14, z * 1.2)], 5), [0.075, 0.09, 0.07, 0.08], "kosc", sides=6),
                              horn([(0.265, -0.17, z * 1.18), (0.305, -0.08, z * 1.25), (0.3, 0.0, z * 1.2), (0.265, 0.07 + 0.02 * s, z * 1.0)], 0.066, "zloto", sides=6, n=6, power=0.6, e=pale))
    big = join(sweep(curve([(0, -0.28, 0.14), (0.02, -0.16, 0.32), (0.02, 0.04, 0.4)], 5), [0.08, 0.1, 0.085, 0.095], "kosc", sides=6),
               horn([(0.02, 0.0, 0.4), (0.03, 0.2, 0.43), (0.05, 0.38, 0.36), (0.08, 0.5, 0.2)], 0.088, "zloto", sides=6, n=8, power=0.6, e=pale))
    top = join(horn([(-0.18, 0.4, 0), (-0.06, 0.55, 0), (0.12, 0.54, 0), (0.24, 0.36, 0)], 0.1, "zloto", sides=6, n=8, power=0.55, e=pale), turned([(0.09, -0.05), (0.12, 0), (0.1, 0.06)], "zlotor", axis=(0.6, 0.7, 0), at=(-0.17, 0.42, 0), sides=8))
    return join(
        eyeball(0.235, 18, 11, 1).turn(y=90).move(*c), back_, *pl, mirror(big, "z"), front(0.125, 0), front(-0.125, 1), top,
        turned([(0.0, -0.5), (0.26, -0.5), (0.25, -0.46), (0.13, -0.38), (0.11, -0.3), (0.2, -0.22), (0.12, -0.18)], "luska", sides=10), hoop(0.115, -0.33, 0.07, thick=0.03), turned([(0.25, 0), (0.285, 0.012), (0.27, 0.05), (0.2, 0.06)], "zloto", at=(0, -0.51, 0), sides=10, e=0.8),
        ring(leg, 6, start=30), ring(claw(0.15, 1.1).turn(z=-50).move(0.12, -0.32, 0), 6),
    )


# ------------------------------------------------------------------------------------------------ rarity

def spur_():
    """A ribbed dragon's horn."""
    rs = [0.12, 0.16, 0.115, 0.14, 0.095, 0.105, 0.05, 0]
    return sweep(curve([(0, 0, 0), (-0.1, 0.3, 0), (-0.06, 0.66, 0), (0.4, 1.0, 0)], 8), rs, "rogj", sides=4, phase=45, flat=0.85, up=(0, 0, 1), caps=(False, False), e=pale)


def noble_():
    """A golden winglet: a clawed arm with hide stretched behind it."""
    arm = sweep(curve([(0, 0, 0), (-0.14, 0.4, 0), (-0.04, 0.76, 0), (0.4, 1.0, 0)], 5), [0.1, 0.115, 0.1, 0.07, 0], "zloto", sides=4, phase=45, up=(0, 0, 1), caps=(False, False), e=pale)
    web = plate(poly([(0.0, 0.05), (-0.12, 0.4), (-0.03, 0.74), (0.34, 0.97), (0.12, 0.72), (0.2, 0.5), (0.05, 0.4), (0.08, 0.12)]), 0.02, "zlota_blona", bevel=0)
    return join(arm, web)


MATS["rogj"] = bone("#b9a37a", lo="#3c2a16", wear="#fff0cc", cracks=0.1, rings=0.55, rough=0.42, tip="#ffe2a0")
MATS["zlota_blona"] = metal("#5c3312", lo="#241004", wear="#e0a94e", hammer=0.5, rough=0.5, metallic=0.4)
MOTIF = dict(spur=spur_, noble=noble_, trim="zloto", gem="oko", glow="blask", cloth="tkanina")
SPOTS = {
    "sword1h": dict(blade=[(0.9, -0.2, 0.2, 0.062), (1.6, -0.19, 0.19, 0.056), (2.2, -0.19, 0.19, 0.05), (2.6, -0.16, 0.16, 0.042), (2.95, 0, 0, 0.012)], guard=0.5, r=0.095, neck=0.34, guard_t=0.03),
    "saber1h": dict(blade=saber_stations()[2:], guard=0.5, r=0.098, neck=0.33, guard_t=0.03),
    "sword2h": dict(blade=[(1.6, -0.23, 0.23, 0.076), (2.0, -0.24, 0.24, 0.072), (2.8, -0.22, 0.22, 0.062), (3.5, -0.19, 0.19, 0.052), (3.86, -0.15, 0.15, 0.044), (4.2, 0, 0, 0.014)], guard=1.1, r=0.096, neck=0.92, guard_t=0.03),
    "axe1h": dict(socket=1.14, r=0.1, cheek=0.03), "mace1h": dict(socket=1.02, r=0.1), "flail1h": dict(socket=0.52, r=0.1, centre=FLAIL, R=0.42, hands=0.36),
    "scepter": dict(socket=1.02, r=0.085), "wand": dict(socket=0.92, r=0.1, hands=0.42), "axe2h": dict(socket=2.3, r=0.1, hands=1.24, cheek=0.03),
    "hammer2h": dict(socket=2.5, r=0.1, hands=1.24, cheek=0.1), "spear2h": dict(socket=2.44, r=0.09, hands=1.12, wing_y=2.7), "staff": dict(socket=2.26, r=0.1, hands=0.72, wing_y=2.18),
    "runestaff": dict(socket=2.24, r=0.095, hands=0.72), "holystaff": dict(socket=2.34, r=0.09, hands=0.72, wings=90),
    "shortbow": dict(limb=limb_("shortbow"), r=0.1, string=(-0.13, 1.34)), "bow": dict(limb=limb_("bow"), r=0.095, string=(-0.25, 1.88)),
    "longbow": dict(limb=limb_("longbow"), r=0.09, string=(-0.48, 2.4)),
    "crossbow": dict(front=1.42, tip=(0.05, 1.04, 0.86), top=0.17, butt=0.15), "heavycrossbow": dict(front=1.62, tip=(0.05, 1.12, 1.08), top=0.2, butt=0.17),
    "shield": dict(outline=[(-0.8, 0.95), (0.8, 0.95), (0.84, 0.0), (0, -1.16), (-0.84, 0.0), (0, 1.12)], middle=(0.0, 0.02)),
    "quiver": dict(rim=0.58), "orb": dict(rim=-0.17), "relic": dict(rim=-0.2),
}
