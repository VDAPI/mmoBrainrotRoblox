"""Vaelgrath, the Frost Dragon (tier 100, the last boss): eight named trophies cut from the dragon himself.

What says "Vaelgrath": ashen, cracked hide; long dark ribbed horns; a mane of jagged pale ice that grows from every joint, slate at the root and
white at the points; a cold cyan eye with an upright slit. The four unique_* follow their icons (ivory and old gold about the ice), the four
legend_* come from the boss: his gaping head breathes the spear's blade, his horns are the crossbow's prod, his frozen wing crowns the staff, an
egg from his nest the scepter. Spur of the ornaments: a lock of the mane; the noble one is his horn with ice along its back."""
import math

from geo import *
from geo import _ids
from mats import *

TIER = 100
IDS = {
    "sword2h": "unique_vaelgrath_fang", "shield": "unique_vaelgrath_scale", "orb": "unique_vaelgrath_eye", "bow": "unique_vaelgrath_bow",
    "spear2h": "legend_vaelgrath_warrior", "heavycrossbow": "legend_vaelgrath_hunter", "staff": "legend_vaelgrath_mage", "scepter": "legend_vaelgrath_cleric",
}
ORDER = list(IDS)
MATS = {
    # ice of the mane: `tip` colours it towards its edges and points (corner value e)
    "lod": bone("#5a8cc0", lo="#234569", wear="#ffffff", tip="#e4f5ff", cracks=0.4, rough=0.2),
    "lodc": bone("#34577f", lo="#152a45", wear="#e4f4ff", tip="#a9d4f4", cracks=0.4, rough=0.24),
    "blona": gem("#5f93c4", lo="#234a74", core="#d8efff", veins=0.55, scale=0.6, rough=0.24),
    "blask": gem("#6fe0ff", lo="#2fa6e0", core="#f2feff", veins=0.6, scale=0.8, rough=0.2),
    "zyla": gem("#a9d3f4", lo="#5f9bd0", core="#ffffff", veins=0.5, scale=0.7),
    "oko": gem("#86b2e0", lo="#335c94", core="#f0f8ff", veins=0.75, scale=0.75),
    "tecz": bone("#4f8fd2", lo="#1c437c", wear="#ffffff", tip="#eefaff", cracks=0.1, rough=0.15),
    "toczen": stone("#14284a", lo="#070e1e", wear="#3c68a4", cracks=0.0, rough=0.2),
    "zrenica": stone("#05070d", lo="#020308", wear="#101828", cracks=0.0, rough=0.2),
    "bursztyn": gem("#f29a1c", lo="#a04806", core="#ffd668", veins=0.4, scale=0.5),
    "leb": bone("#a3abb5", lo="#343c48", wear="#f2f7fc", cracks=0.75, rough=0.55),
    "popiol": scales("#8b95a2", lo="#262d38", wear="#e8f0f8", size=0.105, metallic=0.1, rough=0.45),
    "tarcz": stone("#1f3353", lo="#081020", wear="#9fc4e8", cracks=0.4, glow="#3d6494", rough=0.35),
    "rog": bone("#23262e", lo="#07080c", wear="#7f90a4", cracks=0.1, rings=0.6, rough=0.36, tip="#5f7288"),
    "czern": metal("#30353f", lo="#0a0c12", wear="#8d9db0", hammer=0.5, rough=0.42, metallic=0.5),
    "uchwyt": scales("#2f3541", lo="#080a0f", wear="#7788a0", size=0.075, metallic=0.2, rough=0.45),
    "skora": leather("#4a3226", lo="#150c08", wear="#9a7450", wrap=0.12, grain=0.5),
    "opaska": leather("#a4501f", lo="#3a1607", wear="#eaa05c", wrap=0.085, grain=0.4),
    "rudy": bone("#9c4c1e", lo="#3c1808", wear="#f0b070", cracks=0.2, rings=0.5, rough=0.4, tip="#d98a44"),
    "kosc": bone("#d3c6b0", lo="#5a4634", wear="#fffaf0", cracks=0.3, rough=0.45),
    "kiel": bone("#d6d2ca", lo="#6d6a6c", wear="#ffffff", cracks=0.12, rough=0.3, tip="#ffffff"),
    "zloto": metal("#b57d26", lo="#371b06", wear="#ffe09a", edge="#ffe6a6", hammer=0.35, rough=0.3),
    "zlotor": metal("#a06c22", lo="#241205", wear="#ffd88c", engrave=0.7, pattern="vines", scale=0.42, rough=0.34),
    "jajo": scales("#1c5c72", lo="#06202b", wear="#7fdcec", size=0.12, metallic=0.15, rough=0.3),
    "tkanina": cloth("#23365c", lo="#0b1326", wear="#a9cdf0", trim="#a9cdf0"),
    "ciecwa": leather("#b59a78", lo="#5a4430", grain=0.1),
}
for _k, _d in dict(lod=0.85, lodc=0.75, blona=0.8, leb=1.1, popiol=0.9, tarcz=1.15, rog=0.8, czern=0.6, uchwyt=0.9, skora=0.6, opaska=0.7, kosc=0.85, kiel=1.0,
                   zloto=0.8, zlotor=0.85, tkanina=0.45, ciecwa=0.3, zrenica=0.5, toczen=0.6, oko=1.2, jajo=0.9, blask=0.8).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ small parts

def pale(t):
    return 1 if t < 0.5 else 1 - 0.7 * (t - 0.5) / 0.5


def both(m):
    """On both faces (+-Z)."""
    return join(m, m.copy().turn(y=180))


def loft(rows, mats, es, smooth=False):
    """A two-sided solid along Y: rows = [[(x, y, z), ...], ...] across from the back to the edge, z = half thickness (the same points
    with -z make the other face, which shares the painting); mats = the material of every strip between two columns."""
    n, k = len(rows), len(rows[0])
    V = [p for r in rows for p in r] + [(p[0], p[1], -p[2]) for r in rows for p in r]
    m, chart = Mesh(), next(_ids)
    m.V = np.array(V, float)

    def face(f, uv, e, mat, twin):
        keep = [i for i in range(len(f)) if np.linalg.norm(m.V[f[i]] - m.V[f[i - 1]]) > 1e-7]
        if len(keep) < 3:
            return
        m.F.append(tuple(f[i] for i in keep)), m.UV.append([uv[i] for i in keep]), m.E.append([e[i] for i in keep])
        m.M.append(mat), m.C.append(chart), m.T.append(twin), m.S.append(smooth)
    E = lambda i, j: es(i / (n - 1), j) if callable(es) else es[j]
    for i in range(n - 1):
        for j in range(k - 1):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            f = [a * k + b for a, b in q]
            uv = [(rows[a][b][0], rows[a][b][1]) for a, b in q]
            e = [E(a, b) for a, b in q]
            face(f, uv, e, mats[j], False)
            face([a + n * k for a in f[::-1]], uv[::-1], e[::-1], mats[j], True)
        for j, s in ((0, 1), (k - 1, -1)):  # walls where the rim is thick
            if max(rows[i][j][2], rows[i + 1][j][2]) > 1e-6:
                a, b = i * k + j, (i + 1) * k + j
                f = [a, b, b + n * k, a + n * k][::s]
                p, q = rows[i][j][:2], rows[i + 1][j][:2]
                face(f, [p, q, q, p][::s], [0.6] * 4, mats[min(j, k - 2)], True)
    for i, s in ((0, -1), (n - 1, 1)):
        if max(p[2] for p in rows[i]) > 1e-6:
            f = [i * k + j for j in range(k)] + [i * k + j + n * k for j in range(k - 1, -1, -1)]
            uv = [rows[i][j][:2] for j in range(k)]
            face(f[::s], (uv + uv[::-1])[::s], [0.8] * len(f), mats[1 if k > 2 else 0], True)
    return m.weld().outward()


@shared
def _ice(l, w, bend, mat):
    """One blade of the mane, l long along +Y, leaning to +X: a broken, two-edged splinter."""
    c = lambda s: bend * l * s * s
    st = [(-0.06, 0.62, 0.7), (0.2, 1.0, 1.0), (0.46, 0.66, 0.8), (0.5, 0.86, 0.75), (1.0, 0.0, 0.0)]
    rows = [[(c(max(0, s)) - q * w, s * l - (0.04 * l if i == 3 else 0), 0), (c(max(0, s)) + 0.12 * w, s * l, d * w * 0.5), (c(max(0, s)) + q * w * 0.85, s * l, 0)] for i, (s, q, d) in enumerate(st)]
    return loft(rows, [mat, mat], lambda t, j: (1.0 if j == 1 else 0.72) - 0.62 * max(0, (t - 0.35) / 0.65) ** 1.2)


def ice(l, w=0.24, bend=0.12, mat="lod", left=False):
    """Painted in three sizes only."""
    b = min((0.18, 0.4, 0.8), key=lambda q: abs(math.log(q / l)))
    k = l / b
    return _ice(b, b * 0.17, bend, mat).scale(k * w / 0.17 * 0.6 * (-1 if left else 1), k, k * w / 0.17 * 0.6)


def burst(n, l, a0, a1, seed=0, w=0.26, spread=0.05, mat="lod", tilt=16):
    """A tuft of the mane in the XY plane: from a0 to a1 degrees (0 = +Y, 90 = +X), the longest inside, uneven."""
    r = random.Random(seed)
    out = []
    for i in range(n):
        s = i / max(1, n - 1)
        k = l * (0.55 + 0.45 * math.sin(math.pi * (0.2 + 0.7 * s))) * r.uniform(0.8, 1.12)
        a = a0 + (a1 - a0) * s
        out.append(ice(k, w * r.uniform(0.85, 1.2), 0.1, mat, left=a1 < a0).turn(y=r.uniform(-30, 30)).turn(x=(tilt if i % 2 else -tilt) * r.uniform(0.6, 1)).turn(z=-a)
                   .move((s - 0.5) * spread, 0, (0.3 if i % 2 else -0.3) * spread))
    return join(*out)


@shared
def _claw(l, mat):
    return horn([(0, -0.06 * l, 0), (-0.09 * l, 0.36 * l, 0), (0.02 * l, 0.74 * l, 0), (0.36 * l, 1.0 * l, 0)], 0.15 * l, mat, sides=5, n=5, power=0.7, flat=0.8, e=pale)


def claw(l, fat=1.0, mat="zloto", left=False):
    """A thorn along +Y hooked towards +X (left: -X)."""
    b = min((0.16, 0.3), key=lambda q: abs(math.log(q / l)))
    k = l / b
    return _claw(b, mat).scale(k * fat * (-1 if left else 1), k, k * fat)


@shared
def grip(a, b, r=0.095, mat="uchwyt"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def _hoop(r, h, mat, thick):
    return turned([(r * 0.92, -h / 2), (r + thick, -h * 0.36), (r + thick * 1.3, 0), (r + thick, h * 0.36), (r * 0.92, h / 2)], mat, sides=9, e=0.8)


def hoop(r, y, h=0.08, mat="zloto", thick=0.028):
    return _hoop(r, h, mat, thick).move(0, y, 0)


@shared
def ribbed(P, r, n=14, mat="rog", sides=7, power=0.6, bump=0.12, flat=1.0, bare=0.78):
    """The dragon's horn along the curve through P: rings stand off it, its tip is bare."""
    def rad(t):
        if t >= 0.999:
            return 0
        i = int(round(t * (n - 1)))
        return r * (1 - t) ** power * (1 + (bump if i % 2 else -bump) * (1 if t < bare else 0))
    return sweep(curve(P, n), rad, mat, sides=sides, flat=flat, e=pale)


def slab(p, t, mat, b=0.025, rim=None, **kw):
    return plate(p, t, mat, bevel=b, sharp=False, rim=t - b * 0.8 if rim is None else rim, **kw)


def along(P, t):
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(min(1, t + 0.02)) - f(max(0, t - 0.02))), al[-1]


def on(P, t, piece, out=0.0):
    """A piece on a path in the XY plane: its +Y runs along it, +X to its right."""
    p, d, _ = along(P, t)
    return piece.move(out, 0, 0).turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*p)


def onball(p, R, k):
    """A point of the plane (studs along the ball) laid on the +Z side of a ball."""
    a = math.hypot(*p)
    q = math.sin(a / R) / a * k if a > 1e-9 else 0
    return (p[0] * q, p[1] * q, math.cos(a / R) * k)


def annulus(R, r0, r1, lift, mat, n=28, rows=1, jag=0.0, streak=False):
    """A ring lying on the +Z side of a ball of radius R; streak = bright and dark rays."""
    V, U, E, F = [], [], [], []
    for i in range(rows + 1):
        for j in range(n):
            q = r0 + (r1 - r0) * i / rows + (jag * (0.5 if j % 2 else -0.5) if i in (0, rows) and r0 + i > 0 else 0)
            c = (q * math.cos(TAU * j / n), q * math.sin(TAU * j / n))
            V.append(onball(c, R, R + lift)), U.append(c)
            E.append((1.0 if j % 2 else 0.5) + (0.0 if i < rows else 0.3) if streak else 0.9)
    for i in range(rows):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            F.append([b, a, a + n, b + n] if r0 > 0 or i else [a, a + n, b + n])
    m = Mesh()
    m.add(V, F, [[U[q] for q in f] for f in F], [[min(1, E[q]) for q in f] for f in F], mat)
    return m.weld()


def pupil(R, w, h, lift, n=9):
    V, U = [], []
    for f in np.linspace(-1, 1, n):
        x = w * max(0, math.cos(math.pi / 2 * f)) ** 0.8
        for q in (-1, 0, 1):
            V.append(onball((x * q, h * f), R, R + lift)), U.append((x * q, h * f))
    F = [[3 * i + q, 3 * i + q + 1, 3 * i + q + 4, 3 * i + q + 3] for i in range(n - 1) for q in (0, 1)]
    m = Mesh()
    m.add(V, F, [[U[q] for q in f] for f in F], [[0.9] * 4] * len(F), "zrenica")
    return m.weld()


@shared
def slit_eye(r, mat, sides=10, rings=7):
    """A small eye looking at +Z, its pupil upright (+Y)."""
    # the pupil is a narrow raised lens on the ball
    V, U, n = [], [], 7
    for i in range(n):
        f = -1 + 2 * i / (n - 1)
        a, q = math.radians(64) * f, math.radians(17) * max(0.0, math.cos(math.pi / 2 * f)) ** 0.8
        for s in (-1, 0, 1):
            k = r * (1.06 if s == 0 else 1.04)
            V.append((k * math.cos(a) * math.sin(q * s), k * math.sin(a), k * math.cos(a) * math.cos(q * s))), U.append((r * q * s, r * a))
    F = [[3 * i + s, 3 * i + s + 1, 3 * i + s + 4, 3 * i + s + 3] for i in range(n - 1) for s in (0, 1)]
    m = Mesh()
    m.add(V, F, [[U[q] for q in f] for f in F], [[0.9] * 4] * len(F), "zrenica")
    return join(ball(r, mat, sides=sides, rings=rings), m.weld())


def clean(m):
    """Without faces that lie on the same corners as another (where a two-sided piece runs out to nothing) and without folded ones."""
    seen = {}
    for i, f in enumerate(m.F):
        k = frozenset(f)
        if len(k) == len(f) >= 3:
            seen.setdefault(k, []).append(i)
    keep = sorted(q[0] for q in seen.values() if len(q) == 1)
    for a in ("F", "UV", "E", "M", "C", "T", "S"):
        setattr(m, a, [getattr(m, a)[i] for i in keep])
    return m


# ------------------------------------------------------------------------------------------------ his head

@shared
def skull(gape, tris):
    """Vaelgrath's bare head about 1.1 long: snout along +Y, crown to +X, the hinge of its jaws near the origin; gape = degrees between them."""
    up, dn = math.radians(gape * 0.42), math.radians(-gape * 0.58)
    U = lambda x, y, z=0.0: (0.02 + x * math.cos(up) + y * math.sin(up), y * math.cos(up) - x * math.sin(up), z)
    D = lambda x, y, z=0.0: (-0.09 + x * math.cos(dn) + y * math.sin(dn), y * math.cos(dn) - x * math.sin(dn), z)

    def f(x, y, z):
        z = np.abs(z)
        d = soft(egg(x, y, z, (0.03, -0.05, 0), (0.18, 0.27, 0.2)), rod(x, y, z, U(0.05, 0.1), U(0.01, 0.56), 0.13, 0.075), k=0.06)
        d = soft(d, rod(x, y, z, U(-0.02, 0.2, 0.06), U(-0.02, 0.62, 0.05), 0.072, 0.056), k=0.04)
        d = soft(d, egg(x, y, z, U(0.05, 0.62, 0.045), (0.05, 0.06, 0.045)), k=0.025)          # nostrils
        d = soft(d, rod(x, y, z, U(0.1, 0.36, 0.075), U(0.2, 0.0, 0.2), 0.035, 0.06), k=0.03)   # the frowning brow
        d = soft(d, rod(x, y, z, U(-0.03, 0.2, 0.16), (-0.03, -0.2, 0.25), 0.05, 0.065), k=0.04)  # cheekbone
        d = soft(d, rod(x, y, z, U(0.13, 0.42), U(0.19, -0.1), 0.03, 0.055), k=0.04)
        jaw = soft(rod(x, y, z, (-0.07, -0.14, 0.17), D(-0.03, 0.44, 0.05), 0.07, 0.048), rod(x, y, z, D(-0.04, 0.3), D(-0.03, 0.55), 0.06, 0.055), k=0.06)
        d = soft(d, jaw, k=0.03)
        return carve(d, egg(x, y, z, U(0.075, 0.17, 0.185), (0.06, 0.11, 0.07)), egg(x, y, z, U(0.075, 0.68, 0.05), (0.02, 0.03, 0.018)), k=0.015)
    lo = (min(-0.32, D(-0.12, 0.6)[0]), -0.42, -0.36)
    head = field(f, lo, (max(0.32, U(0.16, 0.66)[0]), 0.78, 0.36), "leb", step=0.032, tris=tris)
    fang = lambda l, r: turned([(r, -0.03), (r * 0.8, l * 0.4), (0, l)], "kiel", sides=4, e=0.7)
    a, b = math.degrees(up), math.degrees(dn)
    half = [
        fang(0.17, 0.036).turn(z=90 - a - 8).move(*U(-0.06, 0.6, 0.055)), fang(0.1, 0.027).turn(z=90 - a - 4).move(*U(-0.07, 0.49, 0.075)), fang(0.1, 0.027).turn(z=90 - a).move(*U(-0.06, 0.38, 0.095)),
        fang(0.15, 0.032).turn(z=-90 - b + 8).move(*D(0.0, 0.5, 0.055)), fang(0.09, 0.024).turn(z=-90 - b).move(*D(0.0, 0.38, 0.07)), fang(0.08, 0.022).turn(z=-90 - b).move(*D(0.01, 0.28, 0.09)),
    ]
    eye_ = slit_eye(0.085, "blask", 8, 6).turn(z=70).turn(x=-16).move(*U(0.08, 0.17, 0.152))
    return join(head, mirror(join(*half, eye_), "z"))


def head(gape=6, tris=620, horns=None, frill=1.0, beard=1.0, crest=1.0):
    """The whole face: skull, ice on brow, cheeks and chin; horns = (points of one, radius) or None."""
    up, dn = math.radians(gape * 0.42), math.radians(-gape * 0.58)
    U = lambda x, y, z=0.0: (0.02 + x * math.cos(up) + y * math.sin(up), y * math.cos(up) - x * math.sin(up), z)
    D = lambda x, y, z=0.0: (-0.09 + x * math.cos(dn) + y * math.sin(dn), y * math.cos(dn) - x * math.sin(dn), z)
    side = []
    if frill:
        for x, y, l, dx, dz, w in ((0.14, -0.04, 0.42, 0.5, 0.7, 0.26), (0.05, -0.16, 0.5, 0.18, 0.85, 0.26), (-0.05, -0.14, 0.44, -0.22, 0.85, 0.26), (-0.12, -0.02, 0.34, -0.62, 0.65, 0.28), (-0.14, 0.12, 0.24, -0.8, 0.5, 0.3)):
            side.append(ice(l * frill, w).point((dx, -1.0, dz), (x, y, 0.2), up=(1, 0, 0.4)))
        side.append(ice(0.2, 0.3).point((0.7, -0.9, 0.5), U(0.17, 0.12, 0.17), up=(1, 0, 0)))
    if beard:
        side += [ice(l * beard, 0.26).point((-1, -0.75, 0.25), D(-0.06, y, 0.05), up=(0, 0, 1)) for y, l in ((0.42, 0.22), (0.2, 0.26))]
    if horns:
        side.append(ribbed(*horns))
    mid = [ice(l * crest, 0.3).point((1, -0.95, 0), U(x, y), up=(0, 0, 1)) for x, y, l in ((0.12, 0.34, 0.16), (0.17, 0.16, 0.24), (0.2, -0.02, 0.36), (0.16, -0.18, 0.46), (0.08, -0.3, 0.44))] if crest else []
    if beard:
        mid.append(ice(0.3 * beard, 0.26).point((-1, -0.35, 0), D(-0.07, 0.54), up=(0, 0, 1)))
    return join(skull(gape, tris), mirror(join(*side), "z") if side else None, *mid)


# ------------------------------------------------------------------------------------------------ the uniques

def fang_axis(s):
    return 0.02 + 0.34 * math.sin(math.pi * min(1, s * 0.95)) ** 1.2 - 0.34 * s ** 3


FANG = []
for _i in range(25):
    _s = _i / 24
    _w = 0.19 + 0.1 * math.sin(math.pi / 2 * min(1, _s / 0.62)) ** 1.5 if _s < 0.62 else 0.29 * (1 - ((_s - 0.62) / 0.38) ** 1.7)
    FANG.append((1.16 + 3.0 * _s, fang_axis(_s) - _w, fang_axis(_s) + _w, 0.105 * (1 - 0.62 * _s)))


def sword2h():
    """The fang: ivory, thick at the back; ice has eaten into it from the edge."""
    rows = []
    for i, (y, a, b, t) in enumerate(FANG):
        w = b - a
        j = (0.6 if i % 2 else 0.8) + 0.05 * math.sin(i * 2.3)
        b2 = b + (0.035 if i % 3 == 1 and 2 < i < 20 else 0)
        rows.append([(a, y, t * 0.5), (a + 0.3 * w, y, t), (a + 0.52 * w, y, t * 0.86), (a + j * w, y + (0.05 if i % 2 else -0.02), t * (1.1 - j) * 1.25), (b2, y, 0)])
    rows[-1] = [(p[0], FANG[-1][0], 0) for p in rows[-1]]
    m = [loft(rows, ["kosc", "kiel", "kiel", "lod"], lambda t, j: (0.8, 1, 1, 0.95, 0.0)[j], smooth=True)]
    ys = [q[0] for q in FANG]
    back = lambda y: float(np.interp(y, ys, [q[1] for q in FANG]))
    front = lambda y: float(np.interp(y, ys, [q[2] for q in FANG]))
    # splinters of ivory stand off the back, longest by the guard; small teeth of ice off the edge
    for y, l, a in ((1.24, 0.46, -30), (1.46, 0.6, -17), (1.78, 0.44, -26), (2.0, 0.62, -15), (2.36, 0.4, -26), (2.58, 0.56, -15), (2.94, 0.36, -22), (3.12, 0.44, -14), (3.44, 0.28, -20)):
        m.append(ice(l, 0.3, 0.14, "kiel", left=True).scale(1, 1, 1.25).turn(z=-a).move(back(y) + 0.05, y, 0))
    for y, l, a in ((1.3, 0.34, 62), (1.5, 0.24, 48), (1.76, 0.3, 46), (2.06, 0.22, 36), (2.4, 0.24, 30), (2.8, 0.18, 22)):
        m.append(ice(l, 0.34).turn(z=-a).move(front(y) - 0.05, y, 0))
    # ice climbs out of the guard over the root of the fang
    root = [ice(l, 0.24, 0.05, "lod").turn(z=-a).turn(x=-4).move(x, 1.16, 0.085) for x, l, a in ((-0.12, 0.5, -10), (0.02, 0.78, 3), (0.15, 0.46, 14))]
    # the guard: two arms of dark hide that end in golden crescents
    arm = sweep(curve([(0.1, 1.02, 0), (0.32, 1.06, 0), (0.52, 0.94, 0), (0.68, 0.92, 0)], 7), [0.12, 0.09, 0.105, 0.08, 0.095, 0.075, 0.07], "uchwyt", sides=7, flat=0.85)
    moon = unary_union([crescent(0.3, 0.13, -78, 74, 12)])
    moon = join(plate(affinity.translate(moon, 0.5, 0.93), 0.05, "zloto", bevel=0.055), turned([(0.075, -0.05), (0.11, 0), (0.075, 0.05)], "zlotor", axis=(1, 0, 0), at=(0.67, 0.93, 0), sides=8))
    thorn = [claw(l, 1.1).turn(z=-a).move(x, y, 0) for x, y, l, a in ((0.28, 1.12, 0.2, 14), (0.46, 1.03, 0.17, 24), (0.36, 0.95, 0.16, 150), (0.54, 0.89, 0.14, 160))]
    guard = mirror(join(arm, moon, *thorn))
    hub = slab(poly([(0, 0.86), (0.15, 0.93), (0.24, 1.08), (0.16, 1.24), (0.07, 1.3), (0, 1.44), (-0.07, 1.3), (-0.16, 1.24), (-0.24, 1.08), (-0.15, 0.93)]), 0.13, "zlotor", 0.045)
    gem_ = both(turned([(0.085, 0), (0.06, 0.045), (0, 0.06)], "blask", sides=6, smooth=False, e=0.6).turn(x=90).move(0, 1.08, 0.12))
    # the amber eye of the pommel in its ring of thorns
    pom = join(ball(0.13, "bursztyn", sides=12, rings=8), both(pupil(0.13, 0.038, 0.14, 0.008)),
               torus(0.15, 0.04, "zloto", axis="z", n=14, sides=6), *[claw(0.14, 1.2).turn(z=-a).move(0.17 * math.sin(math.radians(a)), 0.17 * math.cos(math.radians(a)), 0) for a in (60, 100, 140, 180, 220, 260, 300)])
    return clean(join(*m, *[both(q) for q in root], grip(-0.62, 0.92, 0.096, "skora"), hoop(0.096, 0.86, 0.1), hoop(0.096, 0.3, 0.07), hoop(0.096, -0.4, 0.07), hoop(0.1, -0.62, 0.1),
                guard, hub, gem_, pom.move(0, -0.82, 0)))


SHIELD = [(0.0, 1.0), (0.2, 0.9), (0.46, 0.8), (0.72, 0.8), (0.735, 0.5), (0.7, 0.15), (0.6, -0.2), (0.44, -0.53), (0.23, -0.82), (0.0, -1.02)]


def bone_run(A, B, r=0.066):
    """One long bone of the rim from A to B with its two knuckles."""
    A, B = v3(*A), v3(*B)
    return sweep([A + (B - A) * t for t in (0.0, 0.14, 0.5, 0.86, 1.0)], [r * 0.8, r * 1.15, r * 0.8, r * 1.15, r * 0.8], "kosc", sides=6, caps=(False, False))


def shield():
    """One scale of the dragon: rows of ragged plates folded down the middle, ice in the seam, a rim of bones bound in gold."""
    a = 15
    deep = math.tan(math.radians(a)) * 0.78 + 0.02
    half = Polygon(SHIELD)
    back_ = plate(half, 0.03, "czern", bevel=0)
    rear = back_.V[:, 2] < 0
    back_.turn(y=a).move(0, 0, deep)
    back_.V[rear, 2] = -0.05
    inner = half.buffer(-0.03, join_style=2)
    rows, h = [], 0.3
    xs = np.linspace(-0.02, 0.8, 8)
    r = random.Random(5)
    for i in range(9):
        y0 = -1.14 + h * i
        low = lambda x, y0=y0: y0 + 0.5 * x ** 1.15 if x > 0 else y0
        jag = [(x + (0.035 if k % 2 else 0), low(max(0, x)) + (0.06 if k % 2 else -0.05) * r.uniform(0.6, 1.2) * (0 if k == 0 else 1)) for k, x in enumerate(xs)]
        strip = Polygon(jag + [(x, low(max(0, x)) + h * 1.3) for x in xs[::-1]]).intersection(inner)
        strip = max(getattr(strip, "geoms", [strip]), key=lambda q: q.area)
        if strip.is_empty or strip.area < 0.01:
            continue
        p = plate(strip, 0.035, "tarcz", bevel=0.018, edge="lod", sharp=False, rim=0.012, back=False)
        p.V[:, 2] += 0.03 + 0.085 * np.clip(1 - (p.V[:, 1] - np.array([low(max(0, x)) for x in p.V[:, 0]])) / (h * 1.2), 0, 1)
        rows.append(p)
    # the seam and its branches: bright ice
    veins = [ice(l, 0.11, 0.05, "zyla").turn(z=-58).turn(y=0).move(0.0, y, 0.11) for y, l in ((-0.62, 0.4), (-0.34, 0.56), (-0.07, 0.62), (0.2, 0.62), (0.47, 0.5))]
    P = [(q[0], q[1], 0.05) for q in SHIELD]
    bones, bands = [], []
    for i, (A, B) in enumerate(zip(P, P[1:])):
        A, B = v3(*A), v3(*B)
        if i in (0, 8):
            A, B = (A + (B - A) * 0.3, B) if i == 0 else (A, A + (B - A) * 0.75)
        bones.append(bone_run(A, B))
        d = unit(B - A)
        ang = math.degrees(math.atan2(-d[0], d[1]))
        if i < 8 and i != 2:
            q = join(turned([(0.07, -0.06), (0.1, -0.03), (0.1, 0.03), (0.07, 0.06)], "zlotor", sides=7, e=0.8), claw(0.19, 1.3, left=True).turn(z=52 if i > 2 else 40).move(-0.06, 0, 0))
            bands.append(q.turn(z=ang).move(*B))
    corner = join(horn([(0.6, 0.76, 0.05), (0.74, 0.8, 0.06), (0.84, 0.92, 0.04), (0.8, 1.08, 0.02)], 0.1, "zloto", sides=6, n=6, power=0.55, e=pale), claw(0.26, 1.3).turn(z=-72).move(0.76, 0.84, 0.05),
                  turned([(0.07, 0), (0.115, 0.03), (0.09, 0.1), (0.05, 0.12)], "zlotor", axis=(0.1, -1, 0), at=(0.76, 0.84, 0.06), sides=7),
                  # the fang that hangs outside the corner
                  horn([(0.79, 0.76, 0.06), (0.86, 0.64, 0.06), (0.84, 0.48, 0.05), (0.77, 0.36, 0.04)], 0.075, "kosc", sides=6, n=6, power=0.6))
    part = join(*rows, *veins, *bones, *bands, corner).turn(y=a).move(0, 0, deep)
    point = lambda s: join(blade([(0, -0.045, 0.045, 0.05), (0.16, -0.1, 0.1, 0.08), (0.3, -0.13, 0.13, 0.085), (0.42, -0.06, 0.06, 0.06), (0.62, 0, 0, 0.01)], "zloto", bevel=0.8),
                           mirror(claw(0.2, 1.2).turn(z=-60).move(0.07, 0.26, 0))).scale(1, s, 1)
    seam = [ice(l, 0.2, 0.0, "zyla").scale(1, 1, 1.2).move(0, y, deep + 0.1) for y, l in ((-0.86, 0.5), (-0.5, 0.55), (-0.12, 0.6), (0.3, 0.55))]
    m = join(mirror(join(back_, part)), point(1.0).move(0, 0.64, deep + 0.07), point(-1.0).move(0, -0.66, deep + 0.07), *seam)
    m.V[:, 2] = np.maximum(m.V[:, 2], -0.05)
    return m.turn(y=90)


def orb():
    """The Eye of Winter: a storm of ice with an upright pupil, held from behind by a ring of golden thorns and the dragon's own talons."""
    R = 0.33
    b = ball(R, "oko", sides=20, rings=13)
    iris = join(annulus(R, 0.19, 0.235, 0.006, "toczen", jag=0.007), annulus(R, 0.07, 0.2, 0.012, "tecz", rows=3, streak=True), annulus(R, 0.0, 0.085, 0.016, "blask", jag=0.012, rows=1),
                pupil(R, 0.055, 0.2, 0.024)).turn(y=90)

    def at(th, ph, k):
        """th = round the rim (0 = +Z .. 90 = up), ph = degrees from the axis +X, k = distance."""
        t, p = math.radians(th), math.radians(ph)
        return v3(k * math.cos(p), k * math.sin(p) * math.sin(t), k * math.sin(p) * math.cos(t))

    def talon(th, curl, reach=34, s=1.0, l=1.0):
        ph = lambda q: 104 - (104 - reach) * q ** 0.8
        P = curve([tuple(at(th + curl * q ** 1.6, ph(q), R + (0.045 + 0.1 * math.sin(math.pi * min(1, q * 1.05))) * s)) for q in (0, 0.2, 0.42, 0.64, 0.84, 1.0)], 19)
        k = 0.066 * s
        cut = lambda i, j, r, m, **kw: sweep(P[i:j], r, m, sides=7, **kw)
        return join(cut(0, 4, [k * 1.1, k * 1.35, k * 0.9], "zlotor", caps=(False, False)), cut(2, 9, [k * 0.95, k * 0.85, k * 1.1], "kosc", caps=(False, False)), cut(8, 11, [k * 1.05, k * 1.45, k * 1.05], "zloto"),
                    cut(10, 19, lambda t: 0 if t > 0.999 else k * 1.12 * (1 - t) ** 0.72, "zloto", e=pale), claw(0.13 * s, 1.3).point(unit(P[9]) + v3(-0.5, 0, 0), P[9] + unit(P[9]) * 0.05))
    ring_ = sweep([at(q, 96, R + 0.045) for q in np.linspace(-90, 270, 25)[:-1]], [0.04, 0.052] * 12, "zlotor", sides=6, closed=True, up=(1, 0, 0), flat=1.3)
    thorns = [claw(0.17, 1.3).point(at(q, 92, 1), at(q, 96, R + 0.07), up=(1, 0, 0)) for q in (68, 112, 148, 196, 240, 300, 344, 32)]
    foot = blade([(0, -0.07, 0.07, 0.07), (0.1, -0.14, 0.14, 0.09), (0.14, -0.06, 0.06, 0.06), (0.21, 0, 0, 0.01)], "zloto", bevel=0.8).turn(y=90).turn(x=180).move(0, -R - 0.02, 0)
    m = join(b, iris, iris.copy().turn(y=180), ring_, *thorns, foot,
             talon(130, -58, 46, 1.05), talon(182, -50, 44, 1.1), talon(196, 52, 42, 1.2), talon(334, -48, 44, 1.15), talon(352, 54, 48, 1.0),
             *[talon(q, c, 48, 0.95).turn(y=180) for q, c in ((60, 40), (190, -40), (330, 40))])
    return m.scale(0.785)


BOW = curve([(0.0, 0.24, 0), (0.1, 0.48, 0), (0.12, 0.76, 0), (0.0, 1.08, 0), (-0.22, 1.4, 0), (-0.38, 1.7, 0), (-0.4, 1.86, 0)], 15)


def bow():
    """A rib of the dragon, knuckled where it was broken and bound in rust-red sinew; the frost still grows from the breaks."""
    rib = [0.088, 0.12, 0.13, 0.1, 0.1, 0.125, 0.14, 0.11, 0.085, 0.092, 0.115, 0.095, 0.07, 0.066, 0.06]
    wrap = lambda a, b, r: sweep(BOW[a:b], [r * 0.92, r * 1.12, r * 1.12, r * 0.92], "opaska", sides=8, flat=0.82)
    P = BOW
    one = join(
        sweep(P, rib, "kosc", sides=8, flat=0.72),
        wrap(0, 3, 0.135), wrap(4, 7, 0.145), wrap(9, 12, 0.118),
        # splinters of the rib lift off at the joints, towards the archer and away
        on(P, 0.2, ice(0.42, 0.24, 0.2, "kosc").turn(z=-28).move(0.06, 0, 0)), on(P, 0.42, ice(0.4, 0.26, 0.2, "kosc", left=True).turn(z=24).move(-0.07, 0, 0)), on(P, 0.72, ice(0.38, 0.24, 0.2, "kosc").turn(z=-22).move(0.05, 0, 0)),
        # frost
        on(P, 0.16, burst(4, 0.42, 20, 112, 3, 0.3, 0.12), 0.08), on(P, 0.46, burst(6, 0.56, 8, 118, 7, 0.28, 0.2), 0.08), on(P, 0.78, burst(5, 0.42, 14, 112, 11, 0.3, 0.14), 0.05),
        on(P, 0.46, burst(2, 0.24, -60, -110, 5, 0.34, 0.1), -0.08),
        # the horn of the tip curls away
        ribbed(((-0.385, 1.76, 0), (-0.38, 1.92, 0), (-0.27, 2.07, 0), (-0.08, 2.1, 0), (0.06, 2.02, 0)), 0.088, 11, "rudy", bump=0.09), on(P, 0.95, hoop(0.068, 0, 0.1, "opaska", 0.026)),
    )
    # charms on the lower limb: two fangs on a cord
    charm = join(strand(curve([(-0.07, -0.36, 0), (-0.16, -0.46, 0.02), (-0.17, -0.6, 0.03)], 5), 0.016, "ciecwa"), turned([(0.03, 0), (0.05, 0.03), (0.03, 0.07)], "blask", at=(-0.17, -0.64, 0.03), sides=6),
                 ice(0.46, 0.24, 0.1, "kiel").turn(z=172).move(-0.17, -0.64, 0.03), ice(0.32, 0.26, 0.1, "rudy").turn(z=190).move(-0.13, -0.5, -0.03))
    return join(grip(-0.27, 0.27, 0.095, "skora"), mirror(one, "y"), hoop(0.1, 0.27, 0.09, "opaska", 0.03), hoop(0.1, -0.27, 0.09, "opaska", 0.03), charm, strand([(-0.42, -1.82, 0), (-0.42, 1.82, 0)], 0.014, "ciecwa"))


# ------------------------------------------------------------------------------------------------ the legends

def haft(r, parts, rings_):
    return [*[grip(a, b, r, m) for a, b, m in parts], *[hoop(r, y, 0.08) for y in rings_]]


@shared
def icefoot(r=0.095, l=0.55):
    """The foot of a haft: a dark cuff, a long splinter of ice and four short ones round it, from the origin down."""
    return join(turned([(r * 0.95, 0.06), (r * 1.4, 0.03), (r * 1.45, -0.06), (r * 1.05, -0.12)], "zlotor", sides=8, e=0.8), crystal(r * 0.95, 0.1, "lod", sides=5, base=l, top=0.05, cut=0.7),
                ring(ice(0.26, 0.32, 0.1).turn(z=-155).move(r * 1.0, -0.04, 0), 4, start=45))


def spear2h():
    """Vaelgrath's head on the haft, his jaws thrown open: the blade is his last breath, frozen."""
    y0 = 2.62
    face = head(58, 760, horns=(((0.13, -0.12, 0.11), (0.3, -0.3, 0.22), (0.42, -0.62, 0.3), (0.36, -0.98, 0.3), (0.2, -1.22, 0.24)), 0.095, 17), beard=0.9, frill=0.95).scale(1.1).move(0.0, y0, 0)
    # the breath: a jagged leaf grown from splinters
    st = [(0.0, -0.09, 0.09, 0.07), (0.2, -0.13, 0.12, 0.085), (0.42, -0.2, 0.17, 0.09), (0.46, -0.15, 0.2, 0.088), (0.66, -0.24, 0.24, 0.085), (0.71, -0.17, 0.25, 0.082), (0.88, -0.21, 0.17, 0.072), (1.06, -0.13, 0.16, 0.06), (1.12, -0.14, 0.1, 0.055), (1.52, 0, 0, 0.0)]
    rows = [[(a, y + 2.72, 0), (a * 0.5 + 0.01, y + 2.73, t * 0.8), (0.015 * (-1) ** i, y + 2.72, t), (b * 0.5 + 0.01, y + 2.73, t * 0.8), (b, y + 2.72, 0)] for i, (y, a, b, t) in enumerate(st)]
    breath = loft(rows, ["lod", "blask", "blask", "lod"], [0.0, 0.9, 1, 0.9, 0.0])
    side = [ice(l, 0.24, 0.12, left=s < 0).turn(z=-s * a).move(s * 0.05, y, 0) for s, y, l, a in ((1, 2.95, 0.62, 24), (-1, 2.9, 0.7, 26), (1, 3.2, 0.5, 17), (-1, 3.24, 0.42, 16))]
    # his neck comes up round the haft
    neck = join(sweep(line((0, 1.86, 0), (0, 2.6, 0), 6), [0.1, 0.13, 0.15, 0.175, 0.2, 0.19], "popiol", sides=10), *[ice(l, 0.28).point((-0.75, -1, 0), (-0.12 - 0.06 * k, 2.02 + 0.17 * k, 0), up=(0, 0, 1)) for k, l in enumerate((0.2, 0.26, 0.3))])
    return join(*haft(0.09, ((-1.4, -0.44, "rog"), (-0.44, 1.12, "uchwyt"), (1.12, 1.9, "rog")), (-1.0, -0.44, 1.12, 1.5, 1.88)), icefoot(0.095, 0.5).move(0, -1.36, 0),
                neck, face, breath, *side)


def out_z(m, lean):
    """A piece of the XY plane turned so its +Y looks forwards leaning `lean` degrees to +Z."""
    return m.turn(y=-90).turn(x=lean)


HORN = [(0.13, 1.06, 0.1), (0.17, 1.27, 0.34), (0.15, 1.35, 0.68), (0.1, 1.22, 0.99), (0.06, 0.94, 1.17), (0.05, 0.66, 1.2)]


def heavycrossbow():
    """The dragon's head for a muzzle and his two horns for a bow; the bolt leaves through his jaws."""
    P = curve(HORN, 23)
    face = head(24, 760, frill=0.8, beard=0.7, crest=0.8).scale(0.92).move(0.04, 1.14, 0)
    half = join(ribbed(HORN, 0.135, 23, sides=6, power=0.42, bump=0.1, bare=0.85),
                *[ice(l, 0.3, 0.14).point(d, along(P, t)[0] + v3(0, 0.05, 0), up=(1, 0, 0)) for t, l, d in
                  ((0.24, 0.26, (0.1, 1, 0.1)), (0.34, 0.38, (0.25, 1, 0.22)), (0.44, 0.32, (0, 1, 0.42)), (0.54, 0.4, (0.2, 1, 0.75)), (0.64, 0.3, (0, 0.8, 1)), (0.74, 0.32, (0.15, 0.4, 1)))],
                *[_hoop(r, 0.1, "zlotor", 0.028).point(along(P, t)[1], along(P, t)[0]) for t, r in ((0.2, 0.125), (0.86, 0.06))])
    mane = [ice(l, 0.3).point((0.55, -1, z), (0.13, y, z * 0.2), up=(0, 0, 1)) for y, l, z in ((0.86, 0.4, 0.45), (0.86, 0.4, -0.45), (0.74, 0.34, 0.0))]
    belly = [ice(l, 0.3).point((-1, -0.7, 0), (x, y, 0), up=(0, 0, 1)) for x, y, l in ((-0.2, 0.84, 0.3), (-0.18, 0.62, 0.26), (-0.16, 0.42, 0.2))]
    # a winch on the flank, its handle a tooth
    crank = join(turned([(0.17, -0.02), (0.18, 0.05), (0.13, 0.09), (0.05, 0.1)], "zlotor", axis=(0, 0, 1), sides=10, e=0.8), slit_eye(0.085, "blask", 8, 6).move(0, 0, 0.07), sweep(curve([(0.05, -0.1, 0.09), (0.0, -0.22, 0.16), (-0.03, -0.32, 0.2)], 4), 0.034, "zloto", sides=5),
                 horn([(-0.03, -0.32, 0.14), (-0.03, -0.33, 0.32), (0.02, -0.34, 0.46)], 0.06, "kosc", sides=6, n=5))
    return join(
        # butt: a thick stub of the tail
        sweep(curve([(-0.33, -0.8, 0), (-0.26, -0.58, 0), (-0.11, -0.34, 0), (-0.03, -0.16, 0)], 6), [0.21, 0.225, 0.2, 0.165, 0.135, 0.115], "popiol", sides=10, flat=0.7),
        slab(poly([(0.13, -0.02), (0.13, 0.1), (-0.26, 0.1), (-0.3, -0.04), (-0.1, -0.08)]), 0.17, "zlotor", 0.04).turn(z=-22).move(-0.32, -0.83, 0),
        *[ice(l, 0.3, left=True).turn(z=a).move(x, y, 0) for x, y, l, a in ((-0.46, -0.66, 0.3, 120), (-0.36, -0.46, 0.26, 125), (-0.24, -0.3, 0.2, 130))],
        sweep(line((-0.03, -0.18, 0), (-0.03, 0.3, 0), 3), 0.108, "uchwyt", sides=10),
        # the neck is the stock
        sweep(curve([(-0.03, 0.26, 0), (-0.04, 0.5, 0), (-0.03, 0.8, 0), (0.02, 1.12, 0)], 6), [0.12, 0.17, 0.175, 0.18, 0.2, 0.17], "popiol", sides=10, flat=0.85), hoop(0.115, 0.29, 0.1, thick=0.035).move(-0.03, 0, 0),
        slab(box(0.08, 0.36, 0.165, 1.0), 0.06, "czern", 0.016), plate(box(0.16, 0.4, 0.178, 0.98), 0.024, "blask", bevel=0),
        crank.move(-0.04, 0.62, 0.13), turned([(0.12, 0), (0.11, 0.05), (0, 0.08)], "zlotor", axis=(0, 0, -1), at=(-0.04, 0.62, -0.12), sides=8),
        face, *mane, *belly, mirror(half, "z"),
        strand([(0.06, 0.74, 1.19), (0.19, 0.5, 0.0), (0.06, 0.74, -1.19)], 0.018, "ciecwa"), turned([(0.024, 0), (0.024, 0.5)], "kosc", at=(0.2, 0.48, 0), sides=5),
        # the breaker of scales between his teeth
        crystal(0.075, 0.1, "blask", at=(0.0, 1.62, 0), sides=4, top=0.44, base=0.3, cut=0.72), ring(ice(0.24, 0.26).turn(z=-24).move(0.03, 1.6, 0), 2, start=0),
        sweep(curve([(-0.17, 0.5, 0), (-0.35, 0.44, 0), (-0.37, 0.26, 0), (-0.13, 0.18, 0)], 8), 0.03, "zloto", sides=5), claw(0.17, 0.9, "rog").turn(z=170).move(-0.17, 0.42, 0),
    )


def staff():
    """His wing, frozen in mid-beat: dark fingers, a torn sheet of ice between them, icicles along its hem; a cold star in the crook."""
    S, E, W = v3(0.0, 2.1, 0), v3(-0.62, 2.62, 0), v3(-0.36, 3.42, 0)
    tips = [v3(0.3, 4.12, 0), v3(0.92, 3.8, 0), v3(1.2, 3.2, 0), v3(1.04, 2.52, 0)]
    root = v3(0.2, 2.42, 0)
    fing = []
    for i, t in enumerate(tips):
        d = t - W
        nn = v3(-d[1], d[0], 0) * (0.2 - 0.05 * i)
        fing.append(curve([tuple(W), tuple(W + d * 0.45 + nn), tuple(W + d * 0.8 + nn * 0.7), tuple(t)], 9))
    bulge = lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + 0.2 * np.sin(np.clip((V[:, 0] + 0.4) / 1.5, 0, 1) * math.pi)], 1)
    # the sheet: between every two fingers its hem is a row of broken points
    r = random.Random(9)
    sheets = []
    last = curve([tuple(W), (0.08, 3.18), (0.3, 2.86), tuple(root + v3(0.3, 0.12, 0))], 9)
    lines = fing + [last]
    for k, (A, B) in enumerate(zip(lines, lines[1:])):
        a, b = A[-2] * 0.6 + A[-1] * 0.4, B[-2] * 0.6 + B[-1] * 0.4
        hem = []
        for j in range(1, 8):
            s = j / 8
            sag = 0.15 * math.sin(math.pi * s) ** 0.8
            p = a + (b - a) * s
            p = p + (W - p) * sag + unit(p - W) * (0.11 if j % 2 else -0.03) * r.uniform(0.6, 1.2)
            hem.append(tuple(p[:2]))
        pts = [tuple(p[:2]) for p in A[:-1]] + [tuple(a[:2])] + hem + [tuple(b[:2])] + [tuple(p[:2]) for p in B[:-1][::-1]]
        sheets.append(plate(Polygon(pts).buffer(0), 0.018, "blona", bevel=0.05, edge="lod", sharp=True, strips=5))
    bones = [sweep(f, lambda t, i=i: 0.052 * (1 - 0.12 * i) * (1 - t) ** 0.45 if t < 0.999 else 0, "rog", sides=5, e=pale) for i, f in enumerate(fing)]
    bones.append(sweep(last, lambda t: 0.036 * (1 - 0.6 * t), "rog", sides=5))
    arm = [ribbed((tuple(S), (-0.3, 2.3, 0), tuple(E), (-0.6, 3.05, 0), tuple(W)), 0.12, 15, "popiol", power=0.12, bump=0.05, bare=1.1, sides=8)]
    # icicles off the hem, the mane along the arm
    hang = [ice(l, 0.24, 0.08).turn(z=-a).move(x, y, 0) for x, y, l, a in ((1.0, 2.6, 0.36, 165), (0.7, 2.7, 0.3, 175), (1.14, 3.2, 0.3, 120), (0.88, 3.76, 0.26, 70), (0.28, 4.08, 0.22, 30))]
    A = curve([tuple(S), (-0.3, 2.3, 0), tuple(E), (-0.6, 3.05, 0), tuple(W)], 15)
    mane = [on(A, t, ice(l, 0.28, 0.12, left=True).turn(x=tz).turn(z=ang), -0.07) for t, l, ang, tz in
            ((0.2, 0.34, 70, 10), (0.32, 0.46, 62, -12), (0.44, 0.5, 58, 12), (0.55, 0.58, 46, -10), (0.66, 0.5, 40, 12), (0.77, 0.56, 34, -10), (0.88, 0.44, 26, 8), (0.98, 0.42, 10, -6))]
    spread = join(*sheets, *bones, *hang).warp(bulge)
    wrist = join(ball(0.12, "leb", at=tuple(W), sides=8, rings=6), claw(0.36, 1.2, "rog").turn(z=18).move(W[0] - 0.03, W[1] + 0.05, 0))
    c = (0.02, 2.62, 0)
    star = join(crystal(0.17, 0.64, "blask", at=c, sides=6, cut=0.6), *[horn([(0.1 * sx, 2.14, 0.1 * sz), (0.24 * sx, 2.34, 0.24 * sz), (0.21 * sx, 2.56, 0.2 * sz), (0.12 * sx, 2.72, 0.12 * sz)], 0.042, "zloto", sides=5, n=6, power=0.6, e=pale) for sx, sz in ((0.9, 1), (0.9, -1), (-0.5, 1), (-0.5, -1))])
    cup = turned([(0.1, 0), (0.16, 0.05), (0.115, 0.14), (0.19, 0.3), (0.13, 0.36)], "zlotor", at=(0, 1.86, 0), sides=9)
    return clean(join(*haft(0.092, ((-1.55, -0.72, "rog"), (-0.72, 0.72, "uchwyt"), (0.72, 1.9, "rog")), (-1.1, -0.72, 0.72, 1.3)), icefoot(0.095, 0.56).move(0, -1.5, 0),
                *[ice(l, 0.26, left=s < 0).turn(z=-s * 24).move(s * 0.06, y, 0) for s, y, l in ((1, 0.84, 0.28), (-1, 1.02, 0.28), (1, 1.42, 0.3), (-1, 1.58, 0.28))],
                cup, *arm, spread, *mane, wrist, star))


def scepter():
    """An egg from Vaelgrath's nest, the light of the hatchling between its plates, in a crown of horns and ice."""
    y, ry, rx, n = 1.5, 0.36, 0.265, 16
    prof = lambda s: (rx * math.sin(math.pi * s) ** 0.8 * (1.14 - 0.32 * s), -ry + 2 * ry * s)
    shares = [0.02, 0.12, 0.26, 0.42, 0.56, 0.68]
    V, U, E, F = [], [], [], []
    for i in range(len(shares) + 2):
        for j in range(n):
            # the last rows: the broken rim, then its inner wall
            q = shares[i] if i < len(shares) else 0.74 + (0.1 if j % 2 else -0.05) * (0.6 + 0.4 * math.sin(j * 2.1))
            rr, h = prof(q)
            rr -= 0.045 if i > len(shares) else 0
            t = TAU * j / n
            V.append((rr * math.cos(t), y + h, rr * math.sin(t))), U.append((0.26 * t, h + (0.03 if i > len(shares) else 0))), E.append(0.15 if i >= len(shares) else 1.0)
    for i in range(len(shares) + 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            u = [U[a], U[a + n], (U[a + n][0] + 0.26 * TAU / n, U[b + n][1]), (U[a][0] + 0.26 * TAU / n, U[b][1])]
            F.append(([a, a + n, b + n, b], u))
    egg_ = Mesh()
    egg_.add(V, [q for q, _ in F], [u for _, u in F], [[E[i] for i in q] for q, _ in F], "jajo")
    core = turned([(prof(q)[0] * 0.8, prof(q)[1]) for q in (0.5, 0.62, 0.74, 0.8)] + [(0, 0.24)], "blask", at=(0, y, 0), sides=9)

    def crack(pts, w):
        """A glowing split running down the shell from its broken rim: pts = (degrees round, share of the height)."""
        L, R_, out = [], [], Mesh()
        for k, (a, q) in enumerate(pts):
            ww = w * (1 - k / (len(pts) - 1)) + 0.003
            rr, h = prof(q)
            for side, d in ((L, -ww), (R_, ww)):
                t = math.radians(a) + d / max(0.05, rr)
                side.append(((rr + 0.012) * math.cos(t), y + h, (rr + 0.012) * math.sin(t)))
        k = len(pts)
        V = L + R_
        F = [[i, k + i, k + i + 1, i + 1] for i in range(k - 1)]
        out.add(V, F, [[(0.03 * (q >= k), V[q][1]) for q in f] for f in F], [[0.9] * 4] * len(F), "blask")
        for i, f in enumerate(out.F):
            p = [out.V[q] for q in f]
            if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), p[0] * v3(1, 0, 1)) < 0:
                out.F[i], out.UV[i], out.E[i] = f[::-1], out.UV[i][::-1], out.E[i][::-1]
        return out
    split = [join(crack(((c, 0.72), (c + 13, 0.62), (c - 4, 0.55), (c + 10, 0.44), (c - 8, 0.36), (c + 2, 0.24)), 0.032), crack(((c + 8, 0.45), (c + 24, 0.4), (c + 30, 0.3)), 0.018), crack(((c - 3, 0.56), (c - 22, 0.52), (c - 34, 0.42)), 0.018)) for c in (82, 262)]
    flame = [crystal(q, 0.1, "blask", sides=5, top=l, base=0.12, cut=0.7).turn(z=-a).move(0.05 * k, y + 0.16, 0).turn(y=80 * k) for k, (q, l, a) in enumerate(((0.09, 0.5, 0), (0.065, 0.34, 20), (0.06, 0.3, 18), (0.055, 0.28, 18)))]
    tusk = ribbed(((0.13, 1.1, 0), (0.34, 1.16, 0), (0.44, 1.42, 0), (0.36, 1.74, 0), (0.24, 1.94, 0)), 0.082, 13)
    crown = [ice(l, 0.27, 0.05).turn(z=-a).move(0.15, 1.1, 0).turn(y=q) for l, a, q in ((0.36, 34, 45), (0.26, 46, 22), (0.26, 46, 68), (0.36, 34, 135), (0.26, 46, 112), (0.26, 46, 158),
                                                                                    (0.36, 34, 225), (0.26, 46, 202), (0.26, 46, 248), (0.36, 34, 315), (0.26, 46, 292), (0.26, 46, 338))]
    return join(grip(-0.3, 0.44, 0.092, "uchwyt"), icefoot(0.09, 0.3).move(0, -0.26, 0), hoop(0.092, 0.42), grip(0.42, 1.0, 0.078, "popiol"),
                sweep(spiral(0.48, 0.94, 0.086, 1.4, 14), lambda t: 0.028 * (0.3 + min(1, 6 * t, 6 * (1 - t)) * 0.7), "zloto", sides=4),
                turned([(0.09, 0), (0.15, 0.04), (0.11, 0.12), (0.19, 0.24), (0.21, 0.28), (0.12, 0.3)], "zlotor", at=(0, 0.88, 0), sides=10), core, egg_.outward(), *split, *flame, *crown, ring(tusk, 2), ring(claw(0.2, 1.2).turn(z=-46).move(0.13, 0.96, 0), 4, start=45))


# ------------------------------------------------------------------------------------------------ rarity

def spur_():
    """A lock of the mane: three splinters grown together."""
    rows = lambda k, w, b: [[(b * q * q * k - g * w * k, q * k, 0), (b * q * q * k + 0.1 * w * k, q * k, d * w * k * 0.5), (b * q * q * k + g * w * k, q * k, 0)] for q, g, d in ((0.0, 0.7, 0.8), (0.35, 1.0, 1.0), (1.0, 0, 0))]
    a = loft(rows(1.0, 0.17, 0.3), ["lod"] * 2, lambda t, j: (1.0 if j == 1 else 0.72) - 0.5 * t)
    return join(a, a.copy().scale(0.62).turn(z=-36).move(0.05, 0.08, 0.03), a.copy().scale(0.52).turn(z=22).move(-0.06, 0.14, -0.03))


def noble_():
    """His horn: dark, ringed, with ice along its back."""
    P = curve([(0, 0, 0), (-0.13, 0.36, 0), (-0.05, 0.74, 0), (0.36, 1.0, 0)], 5)
    h = sweep(P, [0.15, 0.14, 0.12, 0.08, 0], "rog", sides=3, phase=0, up=(0, 0, 1), caps=(False, False), e=lambda t: 1 - 0.4 * t)
    at = lambda y: (float(np.interp(y, [p[1] for p in P], [p[0] for p in P])) + 0.02, y, 0.035)
    fin = loft([[(x, y + 0.07, 0), at(y)] for x, y in ((-0.06, 0.06), (-0.34, 0.34), (-0.17, 0.34), (-0.3, 0.62), (-0.02, 0.7))], ["lod"], (0.3, 0.8))
    return join(h, fin)


MOTIF = dict(spur=spur_, noble=noble_, trim="zloto", gem="blask", glow="blask", cloth="tkanina")
SPOTS = {
    "sword2h": dict(blade=[q for q in FANG[4::2]], guard=1.18, r=0.096, neck=0.9, guard_t=0.15),
    "shield": dict(outline=[(p[0] * s, p[1]) for p in SHIELD for s in (1, -1)], middle=(0.0, 0.0)),
    "orb": dict(rim=0.2, sink=0.8),
    "bow": dict(limb=[tuple(p) for p in BOW], r=0.11, string=(-0.42, 1.82)),
    "spear2h": dict(socket=1.86, r=0.1, hands=1.12, wing_y=1.56, R=0.3, centre=(0, 3.3, 0)),
    "heavycrossbow": dict(front=1.5, tip=(0.06, 0.98, 1.12), top=0.24, butt=0.16, side=0.16),
    "staff": dict(socket=1.96, r=0.1, hands=0.72, wing_y=1.62, wing_out=0.1, R=0.3, centre=(0, 2.24, 0)),
    "scepter": dict(socket=0.96, r=0.088, wing_y=0.96, wing_out=0.2, R=0.34, centre=(0, 1.14, 0)),
}
