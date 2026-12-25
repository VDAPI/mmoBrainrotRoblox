"""Tier 95, the Ice Peaks: violet-blue star ice. Blades, heads and limbs are not forged but GROWN: flat six-sided crystals that sprout from one
another, so every outline is a staircase of slanted points. Each facet is dark in the middle and pale along its edges (the light sits in the rim).
Old silver claws and blue dragon scale hold them, bone shows on the hafts. Spur: a kinked icicle; noble: a brighter one in a silver setting."""
import math

import numpy as np

from geo import *
from geo import _ids
from mats import *

TIER = 95
MATS = {
    # `tip` colours a facet towards its edges (corner value e), `lo` its heart and cracks
    "krysztal": bone("#3322a4", lo="#140a52", wear="#f0eeff", tip="#bdb6ff", cracks=0.35, rough=0.22),
    "blekit": bone("#2648bd", lo="#0f2270", wear="#f0f8ff", tip="#acd6ff", cracks=0.35, rough=0.22),
    "jasny": bone("#6655dc", lo="#3425a0", wear="#ffffff", tip="#dcd6ff", cracks=0.2, rough=0.2),
    "mglawica": gem("#2c1c9c", lo="#0a0530", core="#8d78f6", veins=0.6, scale=0.55),
    "kula": gem("#3f2cc6", lo="#0b0534", core="#b9a2ff", veins=0.7, scale=0.6),
    "blysk": gem("#ab98ff", lo="#7258f0", core="#f4eeff", veins=0.6, scale=0.8, rough=0.35),
    "srebro": metal("#878190", lo="#1c1826", wear="#f4f1fa", edge="#ffffff", hammer=0.5, rough=0.36, metallic=0.5),
    "cyna": metal("#575467", lo="#121019", wear="#b5b1c6", edge="#d8d4ea", hammer=0.6, rough=0.42, metallic=0.45),
    "kosc": bone("#c3b9a6", lo="#5b5060", wear="#f3ecdf", cracks=0.6),
    "luski": scales("#4c6a9c", lo="#111833", wear="#a9cdf2", size=0.11),
    "skora": leather("#2c2450", lo="#0c0919", wear="#6a5fa6", wrap=0.11),
    "pas": leather("#2b2740", lo="#0c0a16", wear="#67608c", grain=0.4),
    "kartki": paper("#c9bfa8", lo="#7a6c78"),
    "lotka": feather("#3a32b4", lo="#1a1360", tip="#a5b9ff"),
    "ciecwa": leather("#a99cf6", lo="#6a5ad0", grain=0.1),
    "tkanina": cloth("#43349c", lo="#1a1248", wear="#a59af0", trim="#b9b4e8"),
}
for _k, _d in dict(krysztal=0.85, blekit=0.85, jasny=0.8, mglawica=0.95, kula=1.1, cyna=0.75, srebro=0.95, skora=0.65, pas=0.4, kosc=0.6, luski=0.9).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ crystals

PALE, DARK = 0.58, 1.0


def _facet(rows, P, U, E, mat, core=None, inset=0.4):
    """One flat facet, corners P (3D) with places U on the chart and corner values E: its middle is dark. core = material of an inset field."""
    P, U = [v3(*p) for p in P], [np.array(u, float) for u in U]
    n = len(P)
    if core:
        c, d = sum(P) / n, sum(U) / n
        side = min(np.linalg.norm(P[(i + 1) % n] - P[i]) for i in range(n))
        A, B = [], []
        if n == 4:  # the same margin all round a long field
            for i in range(4):
                j = i ^ 1
                k = 3 - i
                w, l = np.linalg.norm(P[j] - P[i]), np.linalg.norm(P[k] - P[i])
                a, b = inset * 0.62, min(0.4, inset * 0.62 * side / l)
                A.append(P[i] + (P[j] - P[i]) * a + (P[k] - P[i]) * b)
                B.append(U[i] + (U[j] - U[i]) * a + (U[k] - U[i]) * b)
        else:
            A, B = [p + (c - p) * 0.5 for p in P], [u + (d - u) * 0.5 for u in U]
        for i in range(n):
            j = (i + 1) % n
            rows.append((mat, [P[i], P[j], A[j], A[i]], [U[i], U[j], B[j], B[i]], [E[i], E[j], 0.92, 0.92]))
        rows.append((core, A, B, [0.9] * n))
        return
    if n == 4:
        l = np.linalg.norm((P[2] + P[3] - P[0] - P[1]) / 2)
        w = np.linalg.norm(P[1] - P[0])
        if l > 1.3 * w:
            a = min(0.4, 0.75 * w / l)
            m0, m1, u0, u1 = (P[0] + P[1]) / 2, (P[2] + P[3]) / 2, (U[0] + U[1]) / 2, (U[2] + U[3]) / 2
            A, B, C, D = m0 + (m1 - m0) * a, m1 + (m0 - m1) * a, u0 + (u1 - u0) * a, u1 + (u0 - u1) * a
            for p, u, e in (([P[0], P[1], A], [U[0], U[1], C], [E[0], E[1], DARK]), ([P[1], P[2], B, A], [U[1], U[2], D, C], [E[1], E[2], DARK, DARK]),
                            ([P[2], P[3], B], [U[2], U[3], D], [E[2], E[3], DARK]), ([P[3], P[0], A, B], [U[3], U[0], C, D], [E[3], E[0], DARK, DARK])):
                rows.append((mat, p, u, e))
            return
    c, d = sum(P) / n, sum(U) / n
    for i in range(n):
        j = (i + 1) % n
        rows.append((mat, [P[i], P[j], c], [U[i], U[j], d], [E[i], E[j], DARK]))


@shared
def ice(w, l, t=None, mat="krysztal", tip=0.3, slant=0.6, base=0.8, core=None, flat=0.5, foot=0.0, back=True):
    """A six-sided crystal growing from the origin along +Y: w = half width (X), t = half thickness (Z; default a regular prism), tip = share of the
    length taken by its point, slant -1..1 = how far the point is pushed to one side, base = its width at the root against the shoulders, foot =
    length of a second point below the root, core = material of a field let into the broad facets, back=False = only its +Z half."""
    t = 0.87 * w if t is None else t
    X, Z = [-w, -w * flat, w * flat, w], [0.0, t, t, 0.0]
    hs = [l * (1 - tip) + slant * x / w * tip * l * 0.62 for x in X]
    top = v3(slant * w * 0.55, l, 0)
    low = [v3(x * base, 0, z * base) for x, z in zip(X, Z)]
    high = [v3(x, h, z) for x, z, h in zip(X, Z, hs)]
    un = [0.0]
    for i in range(3):
        un.append(un[-1] + np.linalg.norm(high[i + 1] - high[i]))
    rows = []
    root = 0.8 if not foot else PALE
    for i in range(3):
        a, b = un[i], un[i + 1]
        mid, k = (a + b) / 2, (1 - base) * 0.5
        c = core if i == 1 else None
        _facet(rows, [low[i], low[i + 1], high[i + 1], high[i]], [(a + (mid - a) * 2 * k, 0), (b + (mid - b) * 2 * k, 0), (b, hs[i + 1]), (a, hs[i])], [root, root, PALE, PALE], mat, c)
        _facet(rows, [high[i], high[i + 1], top], [(a, hs[i]), (b, hs[i + 1]), (mid + top[0] * 0.3, l)], [PALE] * 3, mat, c)
        if foot:
            _facet(rows, [low[i + 1], low[i], v3(0, -foot, 0)], [(b + (mid - b) * 2 * k, 0), (a + (mid - a) * 2 * k, 0), (mid, -foot)], [PALE] * 3, mat, c)
    m = Mesh()
    chart = next(_ids)
    for q, P, U, E in rows:
        m.add(P, [tuple(range(len(P)))], [U], [E], q, chart=chart, smooth=False)
    if back:
        for q, P, U, E in rows:
            m.add([p * v3(1, 1, -1) for p in P][::-1], [tuple(range(len(P)))], [U[::-1]], [E[::-1]], q, chart=chart, twin=True, smooth=False)
    if not foot:
        R = low[::-1] + ([v3(p[0], p[1], -p[2]) for p in low[1:3]] if back else [])
        m.add(R, [tuple(range(len(R)))[::-1]], [[(un[1], 0.0)] * len(R)], [[DARK] * len(R)], mat, chart=chart, twin=True, smooth=False)
    return m.weld()


def grow(m, x=0.0, y=0.0, z=0.0, lean=0.0, spin=0.0, k=1.0, back=0.0):
    """A crystal set down: scaled by k, leaning `lean` degrees towards +X (`back` towards +Z), rooted at the place, then turned `spin` degrees round the Y axis."""
    c = m if k == 1.0 else m.scale(k)
    return c.turn(x=back, z=-lean).move(x, y, z).turn(y=spin)


@shared
def cut_ball(r, mat="krysztal", core=None):
    """A stone of twenty facets."""
    g = (1 + 5 ** 0.5) / 2
    V = [unit(v3(*p)) * r for p in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
         (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    m = Mesh()
    charts = [next(_ids) for _ in range(3)]
    s = np.linalg.norm(V[0] - V[11])
    for i, f in enumerate(F):
        rows = []
        _facet(rows, [V[a] for a in f], [(0, 0), (s, 0), (s / 2, s * 0.87)], [PALE] * 3, mat, core)
        for q, P, U, E in rows:
            m.add(P, [tuple(range(len(P)))], [U], [E], q, chart=charts[i % 3], twin=i > 2, smooth=False)
    return m.weld().outward()


def pane(shape, t, bevel, mat="krysztal", core="mglawica", **k):
    """A slab of ice cut from an outline: a broad pale bevel round a field of stars."""
    return plate(shape, t, core, bevel=bevel, edge=mat, sharp=k.pop("sharp", True), **k)


# ------------------------------------------------------------------------------------------------ silver, bone, scale

@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 3), r, mat, sides=10, caps=(False, False))


@shared
def cuff(r, h, mat="srebro", sides=8):
    """A collar with a sharp ridge."""
    return turned([(r * 0.9, -h / 2), (r * 1.14, -h * 0.45), (r * 1.34, 0), (r * 1.14, h * 0.45), (r * 0.9, h / 2)], mat, sides=sides, e=0.7)


def cuffs(r, ys, h=0.07, mat="srebro"):
    return join(*[cuff(r, h, mat).move(0, y, 0) for y in ys])


@shared
def claw(l, r, bend=0.5, mat="srebro", n=6):
    """A dragon's claw from the origin along +Y, belly to -X, its point thrown to +X."""
    return sweep(curve([(0, 0, 0), (-0.14 * l, 0.36 * l, 0), (-0.02 * l, 0.72 * l, 0), (bend * l * 0.6, l, 0)], n), lambda t: 0 if t > 0.99 else r * (1 - t) ** 0.65, mat, sides=4, flat=0.85,
                 up=(0, 0, 1), caps=(False, False), smooth=False, e=1.0)


def thorns(n, y, r, l, rad, lean=40, bend=0.5, start=0.0, mat="srebro"):
    return ring(claw(l, rad, bend, mat).turn(z=-lean).move(r, y, 0), n, start=start)


@shared
def pommel(r, l, n=4, mat="blekit"):
    """A crystal pointing down, held by claws: from the origin, l long."""
    return join(ice(r * 0.95, l * 0.98, mat=mat, tip=0.6, slant=0.25, base=0.9).turn(x=180),
                turned([(r * 0.7, 0.04), (r * 1.15, 0.02), (r * 1.22, -0.03), (r * 0.75, -0.06)], "srebro", sides=8, e=0.7),
                ring(claw(l * 0.66, r * 0.34, 0.5).scale(-1, -1, 1).turn(z=0).move(r * 1.02, 0, 0), n, start=45))


def haft(r, *parts):
    """Segments (from, to, material[, share of the radius])."""
    return join(*[sweep(line((0, p[0], 0), (0, p[1], 0), 2), r * (p[3] if len(p) > 3 else 1), p[2], sides=8 if p[2] != "skora" else 10, caps=(False, False)) for p in parts])


@shared
def rod_ice(r, l, mat="mglawica"):
    """A stretch of haft of clear ice: a six-sided bar with pale edges."""
    m = Mesh()
    ch = next(_ids)
    for k in range(6):
        a, b = TAU * k / 6, TAU * (k + 1) / 6
        P = [v3(r * math.cos(b), 0, r * math.sin(b)), v3(r * math.cos(a), 0, r * math.sin(a)), v3(r * math.cos(a), l, r * math.sin(a)), v3(r * math.cos(b), l, r * math.sin(b))]
        rows = []
        _facet(rows, P, [(0, 0), (r, 0), (r, l), (0, l)], [PALE] * 4, "krysztal", mat, 0.36)
        for q, p, u, e in rows:
            m.add(p, [tuple(range(len(p)))], [u], [e], q, chart=ch, twin=k > 0, smooth=False)
    return m.weld()


def vine(y0, y1, r, turns, w=0.026, start=0.0, mat="srebro"):
    """A silver tendril wound round a haft."""
    return sweep(spiral(y0, y1, r, turns, max(6, int(abs(turns) * 8)), start), lambda t: w * (0.35 + 0.65 * math.sin(math.pi * min(1, max(0, t)))), mat, sides=4, e=0.7)


def rhomb(w, h, t, z):
    """A gem in a silver lozenge on both faces."""
    a = join(plate(poly([(0, -h), (w, 0), (0, h), (-w, 0)]), t, "srebro", bevel=w * 0.36, sharp=False, rim=t * 0.3, back=False),
             ice(w * 0.55, h * 0.62, w * 0.5, "blekit", tip=0.95, slant=0, base=1, foot=h * 0.62, flat=0.3, back=False).move(0, 0, t * 0.7)).move(0, 0, z)
    return join(a, a.copy().turn(y=180))


# ------------------------------------------------------------------------------------------------ one hand

def sword1h():
    # one great crystal, lesser ones breaking out of it by turns
    arm = poly([(0, 0.34), (0.2, 0.35), (0.4, 0.28), (0.54, 0.08), (0.6, 0.02), (0.56, 0.24), (0.62, 0.44), (0.74, 0.62), (0.56, 0.58), (0.42, 0.5), (0.2, 0.54), (0, 0.56)])
    return join(
        haft(0.1, (-0.33, 0.33, "kosc")), cuffs(0.1, (-0.33, 0.33)), pommel(0.105, 0.34).move(0, -0.33, 0),
        mirror(pane(arm, 0.075, 0.045, "srebro", "luski", sharp=False, rim=0.03)),
        rhomb(0.12, 0.2, 0.05, 0.075).move(0, 0.46, 0),
        ice(0.2, 2.5, 0.085, core="mglawica", tip=0.24, slant=0.55, base=0.85, flat=0.42).move(0, 0.5, 0),
        grow(ice(0.13, 1.0, 0.075, "blekit", tip=0.42, slant=0.9), 0.1, 0.5, 0, 9), grow(ice(0.13, 1.0, 0.075, "blekit", tip=0.42, slant=0.9), 0.1, 0.56, 0, 8, 180, 0.8),
        grow(ice(0.12, 0.86, 0.066, tip=0.45, slant=0.9), 0.1, 1.08, 0, 8, 180), grow(ice(0.12, 0.86, 0.066, tip=0.45, slant=0.9), 0.1, 1.48, 0, 7, 0, 0.94),
        mirror(claw(0.42, 0.055, 0.35).turn(z=-14).move(0.13, 0.5, 0)),
    )


SABER = curve([(0.0, 0.4), (0.13, 0.9), (0.17, 1.4), (0.1, 1.9), (-0.1, 2.4), (-0.44, 2.86)], 25)


def saber_stations():
    out = []
    for i in range(0, 25, 3):
        p, s = SABER[i], i / 24
        w = 0.17 * (1 - max(0, (s - 0.6) / 0.4) ** 1.5) + 0.002
        out.append((float(p[1]), float(p[0]) - w, float(p[0]) + w * 1.1, 0.065 * (1 - 0.4 * s)))
    return out


def saber1h():
    # crystals follow one another along the curve; their points stand out of the cutting edge as teeth
    out = []
    for n, (i, w, l) in enumerate(((0, 0.17, 0.86), (3, 0.175, 0.86), (6, 0.18, 0.84), (9, 0.175, 0.82), (12, 0.165, 0.78), (15, 0.15, 0.74), (18, 0.13, 0.98))):
        d = SABER[min(24, i + 2)] - SABER[i]
        a = math.degrees(math.atan2(d[0], d[1]))
        last = n == 6
        c = ice(w, l, 0.072 - 0.003 * n, "krysztal" if n % 2 == 0 else "blekit", tip=0.5 if last else 0.42, slant=-0.9 if last else 0.95, base=0.9, core="mglawica" if n % 2 == 0 else None, flat=0.42)
        out.append(c.turn(z=-a).move(SABER[i][0], SABER[i][1], 0))
    bow_ = curve([(0.12, 0.38, 0), (0.36, 0.3, 0), (0.47, 0.04, 0), (0.38, -0.24, 0), (0.1, -0.36, 0)], 11)
    return join(
        haft(0.1, (-0.32, 0.33, "kosc")), *[cuff(0.088, 0.12, "kosc", 10).move(0, y, 0) for y in (-0.2, -0.08, 0.04, 0.16, 0.27)], pommel(0.11, 0.25).move(0, -0.31, 0),
        *out,
        sweep(bow_, lambda t: 0.066 - 0.024 * abs(2 * t - 0.7), "luski", sides=7, caps=(True, True)), *[claw(0.17, 0.034, 0.5).turn(z=-a).move(*bow_[i]) for i, a in ((3, 62), (5, 100), (7, 135))],
        cuff(0.135, 0.16).move(0, 0.38, 0), claw(0.46, 0.07, 0.9).turn(z=30).move(-0.08, 0.36, 0),
        claw(0.4, 0.055, 0.3).turn(z=-22).move(0.14, 0.4, 0), rhomb(0.08, 0.13, 0.04, 0.12).move(0, 0.38, 0),
    )


def axe1h():
    y = 1.62
    o = [(0.1, 0.17), (0.34, 0.24), (0.44, 0.42), (0.46, 0.62), (0.66, 0.5), (0.8, 0.28), (0.88, 0.02), (0.87, -0.26), (0.78, -0.52), (0.62, -0.76), (0.4, -0.98), (0.44, -0.66), (0.42, -0.42), (0.3, -0.24), (0.1, -0.17)]
    return join(
        haft(0.098, (-0.3, 0.42, "skora"), (0.42, 0.8, "kosc"), (0.8, 1.0, "cyna"), (1.0, 1.4, "kosc"), (1.4, 1.95, "cyna", 1.2)), cuffs(0.1, (-0.3, 0.42, 0.8, 1.0, 1.36)),
        vine(0.42, 1.36, 0.1, 1.4, 0.034), pommel(0.115, 0.3).move(0, -0.28, 0),
        pane(poly(o), 0.07, 0.1).move(0, y, 0),
        # two crystals grow through the blade from the socket and end as its horns
        along(ice(0.13, 0.86, 0.12, "blekit", tip=0.4, slant=0.7, base=0.7), v3(0.1, y + 0.1, 0), v3(0.62, y + 0.72, 0)), along(ice(0.12, 0.96, 0.11, "blekit", tip=0.45, slant=-0.7, base=0.7), v3(0.1, y - 0.08, 0), v3(0.5, y - 0.98, 0)),
        # the back: a spike with a lesser one either side
        grow(ice(0.13, 0.62, 0.12, "blekit", tip=0.7, slant=0.5), 0.06, y + 0.06, 0, 84, 180), grow(ice(0.09, 0.36, 0.09, tip=0.6), 0.06, y - 0.07, 0, 112, 180), grow(ice(0.09, 0.36, 0.09, tip=0.6), 0.05, y + 0.16, 0, 50, 180, 1.05),
        *[cuff(0.13, 0.1).move(0, h, 0) for h in (y - 0.2, y + 0.2)], mirror(claw(0.42, 0.06, 0.6).turn(z=-34).move(0.06, y + 0.2, 0)), mirror(claw(0.3, 0.05, 0.6).turn(z=-140).move(0.08, y - 0.2, 0)),
        rhomb(0.1, 0.17, 0.05, 0.1).move(0, y, 0),
    )


def mace1h():
    # a drum of standing crystals, pointed at both ends, bound by a silver hoop
    y = 1.68
    fl = ice(0.15, 0.62, 0.12, "krysztal", tip=0.55, slant=0.7, base=1.0, foot=0.42, core="mglawica")
    return join(
        haft(0.094, (-0.3, 0.42, "skora"), (0.42, 0.72, "kosc"), (0.72, 0.86, "luski"), (0.86, 1.14, "kosc"), (1.14, 1.5, "cyna", 1.1)), cuffs(0.098, (-0.3, 0.42, 0.72, 0.86, 1.14)), vine(0.42, 1.14, 0.096, 1.2, 0.03),
        pommel(0.12, 0.34).move(0, -0.28, 0),
        ring(fl.move(0.26, y - 0.13, 0), 6), ring(ice(0.12, 0.5, 0.1, "blekit", tip=0.55, slant=0.4, base=1.0, foot=0.34).turn(z=-14).move(0.23, y - 0.05, 0), 6, start=30),
        ice(0.17, 0.72, mat="blekit", tip=0.45, slant=0.5).move(0, y - 0.1, 0),
        turned([(0.24, -0.07), (0.4, -0.06), (0.43, 0), (0.4, 0.06), (0.24, 0.07)], "srebro", at=(0, y - 0.04, 0), sides=12, e=0.65),
        thorns(6, y - 0.04, 0.39, 0.24, 0.05, 74, 0.7, 30),
        ring(sweep(curve([(0.09, 1.2, 0), (0.2, 1.28, 0), (0.33, 1.45, 0), (0.4, 1.66, 0)], 5), lambda t: 0.052 - 0.02 * t, "srebro", sides=5, e=0.7), 3, start=0),
    )


FLAIL = (0.53, 1.36, 0)


def flail1h():
    c, R = FLAIL, 0.29
    dirs = [(1, 0.15, 0), (-1, 0.1, 0), (0, 0.1, 1), (0, 0.1, -1), (0, -1, 0), (0.7, -0.75, 0), (-0.7, -0.75, 0), (0.72, 0.8, 0), (-0.05, -0.7, 0.75), (-0.05, -0.7, -0.75), (0.7, 0, 0.72), (-0.7, 0, -0.72), (0.7, 0, -0.72), (-0.7, 0, 0.72)]
    one = ice(0.105, 0.34, 0.09, "blekit", tip=0.75, slant=0.3)
    return join(
        haft(0.097, (-0.22, 0.42, "kosc"), (0.42, 0.84, "luski", 1.04)), *[cuff(0.086, 0.12, "kosc", 10).move(0, y, 0) for y in (-0.1, 0.03, 0.16, 0.29)], cuffs(0.1, (-0.2, 0.42)), pommel(0.115, 0.22).move(0, -0.18, 0),
        cuff(0.105, 0.14).move(0, 0.86, 0), thorns(4, 0.86, 0.09, 0.28, 0.045, 24, -0.5), torus(0.075, 0.032, "srebro", at=(0, 1.0, 0), axis="z", n=8, sides=4),
        chain(curve([(0, 1.02, 0), (-0.03, 1.4, 0), (0.1, 1.78, 0), (0.32, 1.94, 0), (0.49, 1.84, 0), (c[0], c[1] + 0.32, 0)], 20), "srebro", link=0.19, r=0.042, width=0.52),
        cut_ball(R, "krysztal", "mglawica").move(*c),
        *[turned([(R - 0.03, -0.035), (R + 0.03, -0.03), (R + 0.045, 0), (R + 0.03, 0.03), (R - 0.03, 0.035)], "srebro", sides=14, e=0.6).turn(x=a, z=b).move(*c) for a, b in ((0, 0), (90, 0))],
        cuff(0.075, 0.12).move(c[0], c[1] + R + 0.02, 0),
        copies(one, [lambda m, d=unit(v3(*d)): m.point(d, v3(*c) + d * (R - 0.05), up=(0.3, 0.2, 1)) for d in dirs]),
    )


def scepter():
    # a peacock's fan of crystals behind an orb
    y = 1.36
    fan = []
    for i, a in enumerate((-96, -64, -32, 0, 32, 64, 96)):
        l = (0.46, 0.5, 0.54, 0.62, 0.54, 0.5, 0.46)[i]
        fan.append(grow(ice(0.105, 0.44, 0.055, "krysztal" if i % 2 else "blekit", tip=0.5, slant=0.0, base=0.6), 0, 0, 0, 0).scale(1, l / 0.62, 1).move(0, 0.19, 0).turn(z=-a).move(0, y, 0))
    return join(
        haft(0.09, (-0.3, 0.42, "skora"), (0.94, 1.2, "cyna", 1.1)), rod_ice(0.09, 0.56).move(0, 0.4, 0), cuffs(0.092, (-0.3, 0.4, 0.68, 0.96), 0.08), vine(0.4, 0.96, 0.095, -1.0, 0.03), pommel(0.1, 0.24).move(0, -0.28, 0),
        ball(0.205, "kula", at=(0, y, 0), sides=14, rings=9), *fan,
        torus(0.215, 0.035, "srebro", at=(0, y, 0), axis="z", n=16, sides=5),
        ring(sweep(curve([(0.08, 1.08, 0), (0.2, 1.14, 0), (0.25, 1.28, 0), (0.2, 1.46, 0), (0.07, 1.6, 0)], 7), lambda t: 0 if t > 0.99 else 0.045 * (1 - t) ** 0.5, "srebro", sides=5, e=0.65), 2, start=90),
        thorns(4, 1.0, 0.09, 0.2, 0.036, 50, 0.6, 45),
    )


def wand():
    # a bud: crystals wind round one another out of silver leaves
    return join(
        haft(0.095, (-0.28, 0.28, "kosc")), *[cuff(0.083, 0.11, "kosc", 10).move(0, y, 0) for y in (-0.16, -0.04, 0.08, 0.2)],
        turned([(0.09, 0.02), (0.13, 0), (0.17, -0.09), (0.12, -0.1), (0, -0.05)], "srebro", at=(0, -0.26, 0), sides=8, e=0.65), cuff(0.1, 0.09).move(0, 0.3, 0),
        rod_ice(0.088, 0.26).move(0, 0.32, 0), cuff(0.1, 0.1).move(0, 0.58, 0), vine(0.32, 0.6, 0.095, 0.8, 0.028),
        ice(0.13, 0.86, core="mglawica", tip=0.55, slant=0.7).move(0, 0.58, 0),
        *[grow(ice(0.1, 0.56, 0.08, "blekit", tip=0.55, slant=0.8), 0.07, 0.56, 0, lean, spin, k) for lean, spin, k in ((13, 15, 1.0), (17, 135, 0.85), (14, 255, 0.72))],
        *[grow(ice(0.07, 0.36, 0.06, tip=0.6, slant=0.6), 0.09, 0.56, 0, 30, s) for s in (75, 195, 315)],
        thorns(3, 0.54, 0.08, 0.32, 0.045, 24, -0.7, 45),
    )


# ------------------------------------------------------------------------------------------------ two hands

def sword2h():
    # a spire: matched pairs step up to one long point
    side = ice(0.13, 1.1, 0.075, "blekit", tip=0.4, slant=0.95)
    steps = [mirror(grow(side.copy(twin=i > 0), x, y, 0, a, 0, k)) for i, (x, y, a, k) in enumerate(((0.12, 1.2, 7, 1.0), (0.1, 1.82, 5.5, 0.9), (0.075, 2.4, 5, 0.78)))]
    return join(
        haft(0.094, (-0.68, 0.94, "skora")), cuffs(0.096, (-0.66, 0.36, 0.92)), pommel(0.12, 0.4).move(0, -0.66, 0),
        ice(0.175, 3.0, 0.09, core="mglawica", tip=0.2, slant=0.0, base=0.95, flat=0.42).move(0, 1.2, 0), *steps,
        # a scaled crossbar with hooked ends, crystals standing on it
        mirror(join(sweep(curve([(0.1, 1.06, 0), (0.38, 1.08, 0), (0.62, 1.0, 0)], 5), lambda t: 0.085 - 0.02 * t, "luski", sides=7), cuff(0.075, 0.1).turn(z=70).move(0.6, 1.01, 0),
                    claw(0.34, 0.07, 0.9).turn(z=-70).move(0.58, 1.02, 0), claw(0.26, 0.05, 0.7).turn(z=-160).move(0.6, 1.0, 0),
                    grow(ice(0.07, 0.3, 0.06, tip=0.55, slant=0.7), 0.3, 1.1, 0, 18), grow(ice(0.07, 0.3, 0.06, tip=0.55, slant=0.7), 0.44, 1.07, 0, 30, 0, 0.8), claw(0.5, 0.06, 0.4).turn(z=-10).move(0.14, 1.12, 0))),
        plate(poly([(-0.17, 1.0), (0, 0.9), (0.17, 1.0), (0.19, 1.18), (0, 1.5), (-0.19, 1.18)]), 0.115, "cyna", bevel=0.05, edge="srebro", sharp=False, rim=0.06), rhomb(0.1, 0.18, 0.045, 0.11).move(0, 1.13, 0),
    )


def axe2h():
    y = 2.72
    # a crescent: from the middle of the edge crystals sprout one after another up and down, the last ones are its horns
    def horn_(k, long_):
        P = [v3(0.8 * math.cos(math.radians(g)), 0.8 * math.sin(math.radians(g)), 0) for g in (-4, 20, 38)]
        A = [v3(0.8 + 0.02, 0.42, 0), v3(0.66, 0.72, 0), v3(0.38, long_, 0)]
        c = [ice(w, float(np.linalg.norm(b - a)) * 1.12, t, m, tip=0.45, slant=0.8 * k, base=0.85, core=q, flat=0.42) for w, a, b, t, m, q in
             ((0.17, P[0], A[0], 0.085, "krysztal", "mglawica"), (0.155, P[1], A[1], 0.095, "blekit", None), (0.145, P[2], A[2], 0.08, "krysztal", "mglawica"))]
        m = join(*[along(q, a, b) for q, a, b in zip(c, P, A)])
        return m if k > 0 else m.scale(1, -1, 1)
    web = pane(poly([(0.05, 0.15), (0.24, 0.2), (0.44, 0.46), (0.6, 0.62), (0.76, 0.3), (0.8, 0.0), (0.76, -0.3), (0.6, -0.62), (0.44, -0.46), (0.24, -0.2), (0.05, -0.15)]), 0.045, 0.06)
    wing = join(web, horn_(1, 1.04), horn_(-1, 1.18), *[along(ice(0.085, 0.62, 0.1, "blekit", tip=0.4, slant=0.5), v3(0.08, q * 0.08, 0), v3(0.6, q * 0.26, 0)) for q in (1, -1)])
    return join(
        haft(0.096, (-0.55, 0.42, "skora"), (0.42, 0.6, "kosc"), (0.6, 1.2, "skora"), (1.2, 1.5, "kosc"), (1.5, 1.72, "luski", 1.04), (1.72, 2.3, "kosc"), (2.3, 3.0, "cyna", 1.15)),
        cuffs(0.1, (-0.55, 0.42, 0.6, 1.2, 1.5, 1.72, 2.3)), vine(1.72, 2.3, 0.1, 1.0, 0.032), pommel(0.13, 0.34).move(0, -0.52, 0),
        mirror(wing.move(0.06, y, 0)),
        cuff(0.14, 0.14).move(0, y - 0.28, 0), cuff(0.14, 0.14).move(0, y + 0.26, 0), rhomb(0.15, 0.26, 0.06, 0.1).move(0, y, 0),
        ice(0.1, 0.52, mat="blekit", tip=0.6, slant=0.4).move(0, y + 0.26, 0), mirror(claw(0.4, 0.06, 0.6).turn(z=-22).move(0.1, y + 0.26, 0)), mirror(claw(0.4, 0.06, 0.6).turn(z=-152).move(0.1, y - 0.24, 0)),
    )


def hammer2h():
    # two boulders of ice in a silver cradle: hexagonal, blunt, with lesser crystals grown round them
    y = 3.12

    def block(l, r):
        rows = []
        pts = [(r * 0.8, 0.0), (r, l * 0.45), (r * 0.98, l * 0.78), (r * 0.7, l)]
        m = Mesh()
        charts = [next(_ids), next(_ids)]
        rim = [[v3(q * math.cos(TAU * (k + 0.5) / 6), h, q * math.sin(TAU * (k + 0.5) / 6)) for k in range(6)] for q, h in pts]
        for k in range(6):
            j = (k + 1) % 6
            for i in range(3):
                rows = []
                _facet(rows, [rim[i][j], rim[i][k], rim[i + 1][k], rim[i + 1][j]], [(-pts[i][0] / 2, pts[i][1]), (pts[i][0] / 2, pts[i][1]), (pts[i + 1][0] / 2, pts[i + 1][1] + 0.1 * (i == 2)), (-pts[i + 1][0] / 2, pts[i + 1][1] + 0.1 * (i == 2))],
                       [0.72] * 4, "krysztal", "mglawica" if i == 1 else None)
                for q, p, u, e in rows:
                    m.add(p, [tuple(range(len(p)))], [u], [e], q, chart=charts[k % 2], twin=k > 1, smooth=False)
        rows = []
        _facet(rows, rim[3][::-1], [(p[0], p[2]) for p in rim[3][::-1]], [0.66] * 6, "krysztal", "mglawica")
        ch = next(_ids)
        for q, p, u, e in rows:
            m.add(p, [tuple(range(len(p)))], [u], [e], q, chart=ch, smooth=False)
        return m.weld().outward()
    half = join(block(0.66, 0.4).turn(z=-90).move(0.12, 0, 0),
                *[grow(ice(0.13, 0.52, 0.11, "blekit", tip=0.5, slant=0.7), 0.16, 0.0, 0, 0).turn(z=-78).move(0, 0.34, 0).turn(x=a) for a in (0, 90, 180, 270)])
    strap = lambda x: turned([(0.34, -0.05), (0.45, -0.045), (0.475, 0), (0.45, 0.045), (0.34, 0.05)], "srebro", sides=6, phase=30, e=0.65, smooth=False).turn(z=-90).move(x, 0, 0)
    return join(
        haft(0.096, (-0.36, 0.42, "skora"), (0.42, 0.6, "kosc"), (0.6, 1.2, "skora"), (1.2, 1.62, "kosc"), (1.62, 1.95, "luski", 1.04), (1.95, 2.7, "kosc")), cuffs(0.1, (-0.36, 0.42, 0.6, 1.2, 1.62, 1.95, 2.56)),
        vine(1.95, 2.56, 0.1, 1.0, 0.034), pommel(0.15, 0.36).move(0, -0.34, 0),
        join(half, half.copy().turn(y=180), sweep([v3(-0.18, 0, 0), v3(0.18, 0, 0)], 0.42, "luski", sides=6, smooth=False, phase=30), strap(0.18), strap(-0.18)).move(0, y, 0),
        rhomb(0.13, 0.24, 0.06, 0.35).move(0, y, 0), thorns(4, 2.62, 0.09, 0.42, 0.07, 26, 0.3, 45),
        # a tuft of crystals on the crown
        ice(0.12, 0.4, mat="blekit", tip=0.55, slant=0.5).move(0, y + 0.32, 0), mirror(grow(ice(0.09, 0.3, tip=0.55, slant=0.5), 0.07, y + 0.32, 0, 24)),
    )


def spear2h():
    y = 2.62
    return join(
        haft(0.092, (-1.36, -0.5, "kosc"), (-0.5, 0.5, "skora"), (0.5, 0.62, "cyna"), (0.62, 1.2, "skora"), (1.2, 1.62, "kosc"), (2.06, 2.62, "luski", 1.08)), rod_ice(0.092, 0.46).move(0, 1.61, 0),
        cuffs(0.098, (-1.0, -0.5, 0.5, 0.62, 1.2, 1.62, 2.06), 0.09), vine(-1.36, -1.0, 0.095, 0.8, 0.03), vine(1.2, 1.62, 0.095, 1.0, 0.034),
        # the foot: a second blade
        ice(0.13, 0.52, 0.09, "blekit", tip=0.7, slant=0.2, base=0.7).turn(x=180).move(0, -1.28, 0), thorns(2, -1.3, 0.07, 0.3, 0.045, 150, 0.3), cuff(0.105, 0.12).move(0, -1.32, 0),
        # a broad leaf of ice, four barbs opening under it
        ice(0.25, 1.42, 0.1, core="mglawica", tip=0.68, slant=0.25, base=0.45, flat=0.42).move(0, y, 0),
        mirror(join(grow(ice(0.12, 0.72, 0.075, "blekit", tip=0.55, slant=0.8), 0.08, y - 0.02, 0, 27), grow(ice(0.1, 0.42, 0.06, "krysztal", tip=0.6, slant=0.8), 0.08, y - 0.1, 0, 56))),
        mirror(grow(ice(0.09, 0.44, 0.07, "blekit", tip=0.55, slant=0.6), 0.05, y - 0.02, 0, 16, 90), "z"),
        cuff(0.125, 0.16).move(0, y - 0.04, 0), thorns(2, y - 0.02, 0.1, 0.44, 0.055, 6, -0.5, 90), thorns(4, 2.08, 0.09, 0.26, 0.04, 30, 0.5, 45),
    )


def staff():
    # a crook: a scaled horn bends round an orb, plumes of ice on its back, icicles hang from it
    P = curve([(0, 2.4, 0), (-0.22, 2.62, 0), (-0.4, 2.94, 0), (-0.34, 3.26, 0), (-0.06, 3.44, 0), (0.28, 3.34, 0), (0.46, 3.06, 0)], 19)
    plume = ice(0.125, 0.52, 0.075, "blekit", tip=0.55, slant=0.8, base=0.7)
    hang = ice(0.07, 0.36, 0.06, "krysztal", tip=0.75, slant=0.2, base=0.7)
    pl = []
    for i, (n, k, lean) in enumerate(((4, 0.75, 30), (7, 0.95, 32), (10, 1.1, 34), (13, 0.95, 36))):
        d = unit(P[n + 1] - P[n - 1])
        a = math.degrees(math.atan2(-d[0], d[1]))
        pl.append(lambda c, k=k, a=a, lean=lean, p=P[n]: c.scale(k).scale(-1, 1, 1).turn(z=a + lean).move(*p))
    return join(
        haft(0.092, (-1.7, -1.2, "kosc"), (-0.6, 0.6, "skora"), (0.6, 0.9, "kosc"), (1.9, 2.4, "kosc")), rod_ice(0.092, 0.6).move(0, -1.2, 0), rod_ice(0.092, 1.0).move(0, 0.9, 0),
        cuffs(0.098, (-1.2, -0.6, 0.6, 0.9, 1.4, 1.9, 2.36), 0.1), vine(0.9, 1.9, 0.1, 1.5, 0.036), vine(-1.2, -0.6, 0.1, -0.8, 0.034), pommel(0.125, 0.36).move(0, -1.68, 0),
        sweep(P, lambda t: 0 if t > 0.99 else 0.105 * (1 - t) ** 0.38, "luski", sides=7, e=0.7), copies(plume, pl),
        sweep(curve([(0.04, 2.4, 0), (0.22, 2.5, 0), (0.36, 2.62, 0), (0.5, 2.62, 0)], 7), lambda t: 0 if t > 0.99 else 0.075 * (1 - t) ** 0.5, "srebro", sides=6, e=0.65),
        ball(0.225, "kula", at=(0.0, 2.98, 0), sides=14, rings=9), ring(claw(0.44, 0.045, 0.5).scale(-1, 1, 1).turn(z=-34).move(0.03, 2.62, 0), 2, start=90), ice(0.09, 0.4, mat="blekit", tip=0.4).move(0, 2.44, 0),
        copies(hang, [lambda c, x=x, y=y, k=k: c.scale(1, -k, 1).move(x, y, 0) for x, y, k in ((0.25, 3.32, 0.7), (0.41, 3.14, 1.15), (0.32, 2.56, 0.85))]),
    )


def runestaff():
    # a tower of ice, a band of light winding up it
    y = 2.46
    wisp = ribbon(spiral(y + 0.02, y + 1.08, lambda t: 0.2 + 0.16 * math.sin(math.pi * t) ** 0.7, 1.7, 20, 200), lambda t: 0.004 + 0.05 * math.sin(math.pi * t) ** 0.6, "blysk", t=0.014, side=(0, 1, 0))
    return join(
        haft(0.09, (-1.66, -0.6, "luski", 1.04), (-0.6, 0.6, "skora"), (1.7, 2.4, "luski", 1.04)), rod_ice(0.09, 1.12).move(0, 0.59, 0), cuffs(0.096, (-1.1, -0.6, 0.6, 1.7, 2.1), 0.1),
        ribbon(spiral(0.68, 1.66, 0.125, 2.0, 18, 0), lambda t: 0.004 + 0.04 * math.sin(math.pi * t) ** 0.6, "blysk", t=0.012, side=(0, 1, 0)),
        ice(0.11, 0.42, mat="blekit", tip=0.7, slant=0.2, base=0.9).turn(x=180).move(0, -1.62, 0), cuff(0.105, 0.14).move(0, -1.62, 0), thorns(3, -1.6, 0.09, 0.26, 0.042, 150, 0.5),
        ice(0.16, 1.4, core="mglawica", tip=0.32, slant=0.6, base=0.8).move(0, y, 0),
        *[grow(ice(0.11, 0.86, 0.1, "blekit", tip=0.42, slant=0.7), 0.1, y - 0.02, 0, 7, s, k) for s, k in ((40, 1.0), (165, 0.8), (285, 0.62))],
        *[grow(ice(0.08, 0.4, 0.07, tip=0.5, slant=0.6), 0.12, y - 0.04, 0, 26, s, k) for s, k in ((100, 1.0), (225, 0.9), (345, 1.1))],
        wisp, turned([(0.09, -0.16), (0.15, -0.08), (0.2, 0.02), (0.17, 0.05), (0.1, 0.0)], "srebro", at=(0, y - 0.02, 0), sides=8, e=0.65), thorns(3, y - 0.02, 0.17, 0.46, 0.06, 20, -0.6, 10),
    )


def holystaff():
    # a snowflake that looks forwards (+X): built facing +Z, then turned
    ray = ice(0.085, 0.5, 0.06, "krysztal", tip=0.42, slant=0.0, base=0.7).move(0, 0.16, 0)
    twig = ice(0.05, 0.21, 0.04, "blekit", tip=0.55, slant=0.3)
    arm = join(ray, *[mirror(grow(twig.copy(twin=i > 0), 0.04, h, 0, 52, 0, k)) for i, (h, k) in enumerate(((0.34, 1.0), (0.5, 0.72)))])
    y = 3.02
    flake_ = join(
        ring(arm, 6, axis="z"), grow(ice(0.085, 0.5, 0.06, "krysztal", tip=0.42, slant=0.0, base=0.7), 0, 0.3, 0).scale(1.0),
        turned([(0.3, -0.035), (0.35, -0.03), (0.365, 0), (0.35, 0.03), (0.3, 0.035)], "srebro", sides=18, e=0.6).turn(x=90),
        ring(claw(0.2, 0.034, 0.5).turn(z=-20).move(0, 0.34, 0), 6, axis="z", start=30),
        ice(0.17, 0.15, 0.13, "jasny", tip=0.999, slant=0.0, base=1.0, foot=0.15, flat=0.5), turned([(0.12, -0.07), (0.2, -0.06), (0.21, 0.06), (0.12, 0.07)], "srebro", sides=6, phase=0, smooth=False, e=0.65).turn(x=90))
    return join(
        haft(0.09, (-1.66, -1.1, "kosc"), (-1.1, -0.6, "luski", 1.04), (-0.6, 0.6, "skora"), (0.6, 1.1, "kosc"), (1.1, 1.6, "luski", 1.04), (1.6, 2.3, "kosc")), cuffs(0.096, (-1.1, -0.6, 0.6, 1.1, 1.6, 2.2), 0.1),
        ice(0.12, 0.4, 0.09, "blekit", tip=0.7, slant=0.0, base=0.8).turn(x=180, y=90).move(0, -1.62, 0), cuff(0.105, 0.12).move(0, -1.62, 0), mirror(claw(0.32, 0.05, 0.9).turn(z=-130).turn(y=90).move(0, -1.6, -0.07), "z"),
        flake_.turn(y=90).move(0, y, 0),
        mirror(sweep(curve([(0, 2.2, -0.05), (0, 2.38, -0.2), (0, 2.6, -0.24), (0, 2.76, -0.2)], 6), lambda t: 0.06 - 0.02 * t, "srebro", sides=6, e=0.65), "z"),
        ice(0.1, 0.5, 0.1, "blekit", tip=0.5, slant=0.0).turn(y=90).move(0, 2.24, 0), mirror(grow(ice(0.07, 0.34, 0.06, tip=0.6, slant=0.6), 0.08, 2.22, 0, 40, 90), "z"),
    )


# ------------------------------------------------------------------------------------------------ bows

LIMBS = {
    "shortbow": [v3(*p, 0) for p in ((0, 0.3), (0.12, 0.62), (0.22, 0.95), (-0.05, 1.22), (-0.3, 1.46), (-0.42, 1.56))],
    "bow": curve([(0, 0.3), (0.2, 0.58), (0.3, 0.92), (0.16, 1.28), (-0.14, 1.56), (-0.36, 1.8), (-0.38, 2.0)], 19),
    "longbow": curve([(0, 0.3), (0.16, 0.8), (0.17, 1.3), (0.02, 1.8), (-0.26, 2.22), (-0.52, 2.5)], 21),
}


def along(m, a, b):
    """A crystal from the point a towards b in the XY plane, kept flat."""
    d = v3(*b) - v3(*a)
    return m.turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*a)


def shortbow():
    # two great crystals a limb, a silver knee between them, a horned tip
    P = LIMBS["shortbow"]
    one = join(
        along(ice(0.17, 0.92, 0.105, core="mglawica", tip=0.36, slant=0.9, base=0.6, flat=0.42), v3(0.0, 0.32, 0), P[2]),
        along(ice(0.1, 0.5, 0.08, "blekit", tip=0.5, slant=0.8), v3(0.06, 0.36, 0), v3(0.36, 0.8, 0)),
        along(ice(0.14, 0.74, 0.095, "blekit", tip=0.36, slant=-0.8, base=0.75, core="mglawica", flat=0.42), v3(0.17, 0.98, 0), P[4]),
        cuff(0.125, 0.15).turn(z=24).move(0.17, 0.98, 0), claw(0.34, 0.055, 0.6).turn(z=-46).move(0.2, 0.98, 0), claw(0.4, 0.065, -0.5).turn(z=-12).move(0.07, 0.34, 0),
        cuff(0.085, 0.12).point(P[4] - P[3], v3(-0.27, 1.42, 0)),
        # the tip: a sickle of silver
        sweep(curve([(-0.24, 1.4, 0), (-0.42, 1.56, 0), (-0.36, 1.68, 0), (-0.12, 1.7, 0), (0.06, 1.58, 0)], 9), lambda t: 0 if t > 0.99 else 0.072 * (1 - t) ** 0.45, "srebro", sides=6, e=0.65),
        claw(0.2, 0.05, 0.4).turn(z=62).move(-0.38, 1.52, 0),
    )
    s = -0.43
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), cuffs(0.108, (0.3, -0.3), 0.1), strand([(s, -1.52, 0), (s, 1.52, 0)], 0.014, "ciecwa"))


def bow():
    # an open frame of two silver stems with a leaf of ice between them
    P = LIMBS["bow"]
    n = len(P)
    wd = lambda t: 0.012 + 0.125 * math.sin(math.pi * min(1, t / 0.86)) ** 0.8 if t < 0.86 else 0.012
    L, R = [], []
    for i, p in enumerate(P):
        d = unit(P[min(n - 1, i + 1)] - P[max(0, i - 1)])
        q, w = v3(d[1], -d[0], 0), wd(i / (n - 1))
        L.append(p - q * w)
        R.append(p + q * w * 1.25)
    leaf_ = poly([tuple(p[:2]) for p in R[1:17:2]] + [tuple(p[:2]) for p in L[1:17:2]][::-1])
    fin = []
    for i, k in ((5, 0.9), (8, 1.05), (11, 0.9)):
        d = unit(P[i + 1] - P[i - 1])
        fin.append(ice(0.075, 0.34, 0.055, "blekit", tip=0.55, slant=0.8, base=0.8).scale(k).turn(z=math.degrees(math.atan2(-d[0], d[1])) - 32).move(*R[i]))
    one = join(
        pane(leaf_, 0.05, 0.06), sweep(R[::2], lambda t: 0.07 - 0.042 * t, "srebro", sides=6, e=0.65), sweep(L[::2], lambda t: 0.062 - 0.034 * t, "srebro", sides=6, e=0.65),
        *[sweep([L[a], (L[a] + R[b]) / 2 + v3(0, 0, 0.0), R[b]], [0.04, 0.026, 0.04], "srebro", sides=5, e=0.7, flat=1.7, up=(0, 0, 1)) for a, b in ((4, 7), (11, 9))], *fin,
        claw(0.36, 0.06, 0.6).turn(z=30).move(P[-1][0] + 0.03, 1.84, 0), claw(0.3, 0.052, 0.7).turn(z=-40).move(P[-1][0] + 0.02, 1.84, 0), cuff(0.055, 0.1).move(P[-1][0], 1.86, 0),
        cuff(0.11, 0.16).turn(z=-20).move(0.03, 0.36, 0), claw(0.34, 0.055, 0.5).turn(z=-62).move(0.08, 0.4, 0),
    )
    s = -0.39
    return join(grip(-0.3, 0.3, 0.1, "luski"), mirror(one, "y"), cuffs(0.106, (0.3, -0.3), 0.08), strand([(s, -1.98, 0), (s, 1.98, 0)], 0.013, "ciecwa"))


def longbow():
    # icicles sprout one out of another up the whole limb, their points standing off its back
    P = LIMBS["longbow"]
    parts = []
    for n, (i, w, l) in enumerate(((0, 0.14, 0.98), (5, 0.145, 0.94), (10, 0.125, 0.84), (15, 0.1, 0.66))):
        d = unit(P[i + 3] - P[i])
        a = math.degrees(math.atan2(-d[0], d[1]))
        parts.append(ice(w, l, 0.1 - 0.01 * n, "krysztal" if n % 2 == 0 else "blekit", tip=0.42, slant=0.95, core="mglawica" if n % 2 == 0 else None, base=0.7, flat=0.42).turn(z=a - 6).move(*P[i]))
        if n < 3:
            parts.append(ice(0.09, 0.56, 0.065, "blekit" if n % 2 == 0 else "krysztal", tip=0.5, slant=0.8).scale(1 - 0.1 * n).turn(z=a - 24).move(*(P[i + 1] + v3(d[1], -d[0], 0) * w * 0.5)))
        if n:
            parts.append(cuff(w * 0.78, 0.1).turn(z=a).move(*P[i + 1]))
    one = join(sweep(P[::2], lambda t: 0.08 - 0.045 * t, "cyna", sides=6), *parts,
               claw(0.34, 0.055, 0.5).turn(z=44).move(-0.42, 2.34, 0), claw(0.26, 0.045, 0.7).turn(z=-34).move(-0.44, 2.36, 0), cuff(0.06, 0.1).turn(z=42).move(-0.42, 2.38, 0),
               claw(0.36, 0.055, 0.4).turn(z=-50).move(0.06, 0.34, 0))
    s = -0.55
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), cuffs(0.108, (0.3, -0.3), 0.1), strand([(s, -2.5, 0), (s, 2.5, 0)], 0.013, "ciecwa"))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

def across(m):
    """A piece drawn in XY as (across, forwards) laid flat, its face up (+X)."""
    return m.turn(y=90)


def stock(pts, w, mat, bevel=0.035, edge=None):
    """A body cut from its side view (X up, Y forwards), +-w wide."""
    return plate(poly(pts), w, mat, bevel=bevel, edge=edge, sharp=False, rim=w - bevel * 0.7)


def trigger(y, x=-0.12, s=1.0):
    return join(sweep([v3(x, y, 0), v3(x - 0.14 * s, y + 0.04, 0), v3(x - 0.15 * s, y + 0.2 * s, 0), v3(x, y + 0.28 * s, 0)], 0.024, "srebro", sides=4), claw(0.13, 0.026, 0.4).turn(z=80).move(x, y + 0.15 * s, 0))


def bolt(y, l, x):
    return join(sweep([v3(x, y, 0), v3(x, y + l, 0)], 0.024, "cyna", sides=5), ice(0.055, 0.3, 0.045, "jasny", tip=0.7, slant=0.0).turn(y=90).move(x, y + l - 0.04, 0))


def crossbow():
    # two scythes of ice on a silver spine
    o = [(0.05, 1.42), (0.3, 1.46), (0.58, 1.38), (0.84, 1.18), (1.02, 0.9), (1.08, 0.6), (0.92, 0.76), (0.78, 0.94), (0.68, 0.96), (0.6, 1.08), (0.46, 1.12), (0.38, 1.2), (0.22, 1.2), (0.05, 1.18)]
    spine = curve([(0.05, 1.44, 0), (0.32, 1.47, 0), (0.6, 1.38, 0), (0.86, 1.18, 0), (1.04, 0.9, 0), (1.1, 0.58, 0)], 10)
    wing = join(pane(poly(o), 0.05, 0.075), sweep(spine, lambda t: 0.062 * (1 - 0.55 * t), "srebro", sides=6, e=0.65),
                *[ice(0.07, 0.3, 0.055, "blekit", tip=0.6, slant=-0.7).scale(k).turn(z=-a).move(*spine[i]) for i, a, k in ((2, 22, 1.0), (4, 42, 1.05), (6, 62, 0.95), (8, 78, 0.8))])
    return join(
        sweep(line((-0.02, -0.25, 0), (-0.02, 0.28, 0), 2), 0.1, "skora", sides=10, caps=(False, False)),
        stock([(0.08, -0.22), (0.07, -0.4), (0.03, -0.66), (-0.28, -0.66), (-0.24, -0.42), (-0.12, -0.22)], 0.11, "luski", 0.035, "luski"),
        stock([(0.06, -0.6), (0.07, -0.7), (-0.36, -0.7), (-0.32, -0.6), (-0.15, -0.64)], 0.135, "srebro", 0.035), stock([(0.1, -0.18), (0.1, -0.26), (-0.14, -0.26), (-0.14, -0.18)], 0.125, "srebro", 0.03),
        stock([(0.06, 0.24), (0.08, 0.36), (0.08, 1.3), (-0.08, 1.3), (-0.13, 0.95), (-0.1, 0.7), (-0.16, 0.4), (-0.12, 0.24)], 0.088, "cyna", 0.035, "srebro"),
        mirror(ice(0.075, 0.42, 0.04, core="mglawica", tip=0.4, slant=0, base=0.8, foot=0.16, back=False).move(-0.01, 0.62, 0.075), "z"),
        copies(plate(box(-0.022, 0.3, 0.022, 1.46), 0.032, "srebro", bevel=0.012, sharp=False), [dict(turn=(0, 90, 0), move=(0.1, 0, z)) for z in (0.06, -0.06)]),
        stock([(0.13, 1.12), (0.14, 1.38), (0.05, 1.5), (-0.1, 1.44), (-0.14, 1.18)], 0.13, "cyna", 0.045, "srebro"), across(mirror(wing)).move(0.02, 0, 0),
        # hooked silver ends
        mirror(join(claw(0.34, 0.06, 0.9).turn(y=-90).turn(x=150).move(0.02, 0.78, 1.04), claw(0.24, 0.05, 0.6).turn(y=-90).turn(x=80).move(0.02, 0.72, 1.06), claw(0.32, 0.05, 0.5).turn(y=-90).turn(x=12).move(0.05, 1.42, 0.08)), "z"),
        strand([(0.07, 0.66, 1.05), (0.14, 0.46, 0.0), (0.07, 0.66, -1.05)], 0.014, "ciecwa"), turned([(0.055, -0.07), (0.055, 0.07)], "srebro", axis=(0, 0, 1), at=(0.11, 0.44, 0), sides=7),
        bolt(0.46, 0.94, 0.15), trigger(0.3),
    )


def heavycrossbow():
    # beams of ice, each growing out of the last, a hedge of points before them
    beams = join(
        along(ice(0.17, 0.66, 0.12, core="mglawica", tip=0.35, slant=-0.8, base=0.9, flat=0.42), v3(0.02, 1.4, 0), v3(0.6, 1.34, 0)),
        along(ice(0.145, 0.62, 0.105, "blekit", tip=0.35, slant=-0.8, base=0.9, core="mglawica", flat=0.42), v3(0.44, 1.33, 0), v3(0.94, 1.1, 0)),
        along(ice(0.12, 0.6, 0.09, tip=0.45, slant=-0.8, base=0.9, core="mglawica", flat=0.42), v3(0.82, 1.14, 0), v3(1.16, 0.7, 0)),
        *[ice(0.085, 0.44, 0.07, "blekit" if i % 2 else "krysztal", tip=0.6, slant=0.5).scale(k).turn(z=-a).move(x, y, 0) for i, (x, y, a, k) in enumerate(((0.24, 1.46, 8, 1.1), (0.42, 1.42, 18, 0.9), (0.64, 1.34, 28, 1.05), (0.82, 1.24, 42, 0.85), (1.0, 1.06, 54, 0.9)))])
    crank = [v3(-0.02, 0.62, 0.2), v3(-0.02, 0.62, 0.42), v3(-0.24, 0.52, 0.43), v3(-0.24, 0.52, 0.64)]
    return join(
        sweep(line((-0.02, -0.27, 0), (-0.02, 0.3, 0), 2), 0.106, "skora", sides=10, caps=(False, False)),
        stock([(0.08, -0.22), (0.06, -0.46), (0.03, -0.78), (-0.38, -0.78), (-0.3, -0.5), (-0.14, -0.22)], 0.13, "luski", 0.04, "luski"),
        stock([(0.08, -0.72), (0.09, -0.84), (-0.46, -0.84), (-0.42, -0.72), (-0.18, -0.76)], 0.165, "srebro", 0.04), stock([(0.11, -0.18), (0.11, -0.28), (-0.17, -0.28), (-0.17, -0.18)], 0.145, "srebro", 0.03),
        # crystals grow out of the butt
        grow(ice(0.08, 0.3, 0.07, "blekit", tip=0.55, slant=0.5), -0.24, -0.5, 0, 222), grow(ice(0.08, 0.3, 0.07, "blekit", tip=0.55, slant=0.5), -0.3, -0.62, 0, 240, 0, 0.8),
        stock([(0.08, 0.26), (0.11, 0.4), (0.11, 1.55), (-0.1, 1.55), (-0.18, 1.2), (-0.15, 0.9), (-0.2, 0.44), (-0.15, 0.26)], 0.12, "cyna", 0.045, "srebro"),
        mirror(ice(0.1, 0.4, 0.05, core="mglawica", tip=0.45, slant=0, base=0.85, foot=0.12, back=False).move(-0.01, 0.92, 0.105), "z"),
        copies(plate(box(-0.03, 0.36, 0.03, 1.72), 0.04, "srebro", bevel=0.015, sharp=False), [dict(turn=(0, 90, 0), move=(0.14, 0, z)) for z in (0.075, -0.075)]),
        stock([(0.13, 0.4), (0.16, 0.5), (0.16, 0.76), (0.12, 0.86), (-0.22, 0.86), (-0.24, 0.4)], 0.165, "cyna", 0.045, "srebro"), stock([(0.16, 1.22), (0.18, 1.54), (0.08, 1.7), (-0.14, 1.62), (-0.18, 1.26)], 0.18, "cyna", 0.055, "srebro"),
        across(mirror(beams)).move(0.02, 0, 0),
        mirror(join(cuff(0.15, 0.12).turn(x=68).move(0.02, 1.33, 0.48), cuff(0.13, 0.11).turn(x=50).move(0.02, 1.12, 0.87), claw(0.3, 0.06, 0.8).turn(y=-90).turn(x=165).move(0.02, 0.86, 1.06)), "z"),
        mirror(grow(ice(0.085, 0.44, 0.07, "blekit", tip=0.6, slant=0.5), 0, 0, 0, 0, 90, 0.9).turn(x=10).move(0.04, 1.58, 0.13), "z"),
        strand([(0.09, 0.78, 1.08), (0.18, 0.6, 0.0), (0.09, 0.78, -1.08)], 0.02, "ciecwa"),
        turned([(0.09, -0.2), (0.09, 0.2)], "blysk", axis=(0, 0, 1), at=(0.21, 0.5, 0), sides=8), copies(turned([(0.08, -0.04), (0.125, -0.03), (0.125, 0.03), (0.08, 0.04)], "srebro", axis=(0, 0, 1), sides=9), [dict(move=(0.21, 0.5, z)) for z in (-0.18, 0, 0.18)]),
        turned([(0.16, 0.0), (0.16, 0.05), (0.08, 0.06), (0.08, 0.1), (0, 0.11)], "srebro", axis=(0, 0, 1), at=(-0.02, 0.62, 0.16), sides=9, e=0.65),
        sweep(crank, 0.034, "srebro", sides=5), sweep([crank[3] - v3(0, 0, 0.12), crank[3] + v3(0, 0, 0.06)], 0.055, "kosc", sides=7), bolt(0.68, 1.02, 0.2), trigger(0.32, -0.16, 1.15),
    )


# ------------------------------------------------------------------------------------------------ the other hand

SHIELD = [(0.0, 1.1, -1.1), (0.24, 0.9, -0.86), (0.46, 0.98, -0.58), (0.65, 0.72, -0.26)]


def shield():
    # a palisade of standing crystals; silver and a skirt of scale hold it together. Built facing +Z, then turned
    pipes = []
    for i, (x, hi, lo) in enumerate(SHIELD):
        c = ice(0.17 if i == 0 else 0.15, 1.0, 0.13 - 0.016 * i, "krysztal" if i % 2 == 0 else "blekit", tip=0.26, slant=0.0 if i == 0 else -0.7 if i % 2 else 0.7, base=1.0, foot=0.4, core="mglawica", flat=0.55, back=False)
        k = (hi - lo) / 1.4
        c.scale(1, k, 1).move(x, lo + 0.4 * k, 0.03 + 0.02 * (3 - i))
        pipes.append(c if i == 0 else mirror(c))
    back = poly([(0, 1.0), (0.17, 0.74), (0.3, 0.68), (0.46, 0.8), (0.6, 0.6), (0.76, 0.42), (0.76, -0.02), (0.56, -0.4), (0.34, -0.66), (0.16, -0.86), (0, -1.0)] + [(-x, y) for x, y in
                [(0.16, -0.86), (0.34, -0.66), (0.56, -0.4), (0.76, -0.02), (0.76, 0.42), (0.6, 0.6), (0.46, 0.8), (0.3, 0.68), (0.17, 0.74)]])
    skirt = poly([(0, -0.16), (0.42, 0.02), (0.78, 0.2), (0.8, -0.04), (0.6, -0.42), (0.34, -0.7), (0, -0.98), (-0.34, -0.7), (-0.6, -0.42), (-0.8, -0.04), (-0.78, 0.2), (-0.42, 0.02)])
    hoop = lambda pts, r: sweep(curve(pts, 9), r, "srebro", sides=6, flat=0.8, e=0.65)
    side = curve([(0.78, 0.6, 0.06), (0.84, 0.3, 0.07), (0.82, -0.04, 0.07), (0.62, -0.44, 0.08), (0.35, -0.74, 0.1), (0.0, -1.02, 0.12)], 11)

    def lie(V):
        V[:, 2] = np.maximum(V[:, 2], 0.0)
        return V
    rim = join(sweep(side, lambda t: 0.055 + 0.012 * math.sin(math.pi * t), "srebro", sides=6, e=0.65), hoop([(0.8, 0.22, 0.12), (0.42, 0.02, 0.2), (0.0, -0.16, 0.25)], 0.05),
               claw(0.36, 0.065, 0.8).turn(z=-12).move(0.78, 0.56, 0.06), claw(0.24, 0.05, 0.6).turn(z=-70).move(0.83, 0.26, 0.07), claw(0.24, 0.05, 0.6).turn(z=-110).move(0.76, -0.16, 0.07), claw(0.24, 0.05, 0.6).turn(z=-130).move(0.52, -0.54, 0.09)).warp(lie)
    lift = lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.where(V[:, 2] > 0.004, 0.12 * np.maximum(0, 1 - np.abs(V[:, 0]) / 0.8), 0)], 1)
    return join(plate(back, 0.03, "cyna", bevel=0), *pipes, plate(skirt, 0.1, "luski", bevel=0.03, sharp=False, rim=0.06, strips=4, back=False).warp(lift), mirror(rim),
                rhomb_front(0.17, 0.26).move(0, -0.18, 0.24), ice(0.09, 0.3, 0.07, "blekit", tip=0.7, slant=0, back=False).turn(z=180).move(0, -0.92, 0.1)).turn(y=90)


def rhomb_front(w, h):
    return join(plate(poly([(0, -h), (w, 0), (0, h), (-w, 0)]), 0.07, "srebro", bevel=w * 0.36, sharp=False, rim=0.0201, back=False),
                ice(w * 0.55, h * 0.66, w * 0.45, "jasny", tip=0.95, slant=0, base=1, foot=h * 0.66, flat=0.3, back=False).move(0, 0, 0.05))


def quiver():
    k = 0.8
    stave = ice(0.125, 1.0, 0.07, core="mglawica", tip=0.24, slant=0.6, base=0.82, flat=0.6, back=False).turn(x=0)
    staves = []
    for i in range(9):
        a = 40 * i
        h = (1.04, 0.92, 0.98, 0.88, 1.0, 0.95, 0.9, 1.0, 0.92)[i]
        staves.append(lambda c, a=a, h=h: c.scale(1, h, 1).turn(x=4).move(0, -0.36, 0.245).turn(y=a).scale(k, 1, 1))
    flat = lambda m: m.scale(k, 1, 1)
    arrow = join(sweep(line((0, 0.35, 0), (0, 1.02, 0), 2), 0.02, "cyna", sides=5), ice(0.035, 0.2, 0.03, "jasny", tip=0.6, slant=0).move(0, 0.98, 0),
                 ring(plate(poly([(0.0, 0.7), (0.07, 0.78), (0.1, 0.98), (0.05, 1.1), (0.0, 1.14)]), 0.01, "lotka", bevel=0.03), 3))
    spots = [(0, 0, 0.04), (0.13, 0.09, -0.04), (-0.13, 0.1, 0.0), (0.12, -0.13, 0.02), (-0.12, -0.12, -0.05), (0.01, 0.21, -0.03), (0.0, -0.22, 0.0)]
    # silver ribs grip the flanks
    rib = lambda y, s: sweep([v3(math.sin(a) * 0.335, y + 0.2 * abs(math.cos(a)) ** 1.5, math.cos(a) * 0.335) for a in (s * (0.15 + 2.84 * i / 8) for i in range(9))], lambda t: 0.012 + 0.03 * math.sin(math.pi * t) ** 0.7, "srebro", sides=5, e=0.65)
    return join(
        flat(sweep(line((0, -1.0, 0), (0, 0.5, 0), 5), lambda t: 0.215 + 0.075 * t, "cyna", sides=12, caps=(True, False))), copies(stave, staves),
        flat(turned([(0.2, -1.04), (0.24, -1.0), (0.275, -0.62), (0.31, -0.3), (0.27, -0.27)], "luski", sides=12)),
        flat(turned([(0.27, -0.06), (0.335, -0.05), (0.36, 0), (0.335, 0.05), (0.27, 0.06)], "srebro", at=(0, -0.3, 0), sides=12, e=0.65)),
        flat(turned([(0.3, -0.06), (0.36, -0.05), (0.385, 0.01), (0.36, 0.07), (0.28, 0.07)], "srebro", at=(0, 0.42, 0), sides=12, e=0.65)),
        *[flat(rib(y, s)) for y in (-0.18, 0.06) for s in (1, -1)],
        flat(turned([(0.15, -0.05), (0.25, -0.04), (0.26, 0.02), (0.2, 0.05)], "srebro", at=(0, -1.0, 0), sides=10, e=0.65)),
        ice(0.13, 0.3, mat="blekit", tip=0.8, slant=0.3).turn(x=180).move(0, -1.0, 0), flat(ring(ice(0.09, 0.26, 0.08, tip=0.7, slant=0.4).turn(x=180, z=18).move(0.13, -0.98, 0), 5, start=36)),
        plate(disc(0.29, 10), 0.01, "cyna", bevel=0).turn(x=90).scale(k, 1, 1).move(0, 0.46, 0), mirror(rhomb_front(0.09, 0.15).move(0, 0.42, 0.36), "z"),
        # crystals on the front flank
        *[grow(ice(0.09, 0.4, 0.075, "blekit", tip=0.55, slant=0.5), 0, 0, 0, l, 0, q).turn(x=24).move(0, -0.34, 0.28) for l, q in ((0, 1.0), (24, 0.75), (-26, 0.8))],
        copies(arrow, [lambda c, x=x, z=z, h=h: c.turn(x=z * 32, z=-x * 24).move(x * 0.95, h - 0.02, z * 1.15) for x, z, h in spots]),
    )


def tome():
    W, H, D = 0.42, 0.53, 0.14
    f = D + 0.03
    cover = plate(box(-W, -H, W, H), 0.03, "cyna", bevel=0.015, sharp=False, rim=0.02)
    # a pane of ice, a burst of crystals frozen on it
    o = box(-W + 0.05, -H + 0.05, W - 0.05, H - 0.05)
    leads = [ice(0.075, l, 0.045, "blekit" if i % 2 else "jasny", tip=0.5, slant=0.0, base=0.6, back=False).move(0, 0.05, 0).turn(z=-a).move(0, 0.03, 0)
             for i, (a, l) in enumerate(((0, 0.36), (38, 0.36), (90, 0.27), (142, 0.38), (180, 0.4), (218, 0.38), (270, 0.27), (322, 0.36)))]
    front = join(pane(o, 0.03, 0.03, sharp=False, rim=0.01, back=False), *[q.move(0, 0, 0.03) for q in leads])
    corner = plate(poly([(W + 0.016, H + 0.016), (W - 0.26, H + 0.016), (W - 0.15, H - 0.05), (W - 0.12, H - 0.12), (W - 0.05, H - 0.15), (W + 0.016, H - 0.26)]), 0.032, "srebro", bevel=0.02, sharp=False, rim=0.012)
    m = mirror(mirror(corner, "x"), "y")
    frame = poly([(0, -0.27), (0.15, 0), (0, 0.27), (-0.15, 0)]).difference(poly([(0, -0.19), (0.1, 0), (0, 0.19), (-0.1, 0)]))
    emblem = join(plate(frame, 0.035, "srebro", bevel=0.018, sharp=False, rim=0.015, back=False), ice(0.105, 0.13, 0.075, "blekit", tip=0.75, slant=0.0, base=1, foot=0.13, flat=0.35, back=False).scale(1, 1.45, 1))
    # a claw closes over the edge
    finger = lambda y, q: sweep(curve([(W - 0.0, y * 0.4, -f + 0.02), (W + 0.1, y * 0.6, -0.08), (W + 0.1, y * 0.9, 0.1), (W, y, f + 0.06), (W - 0.12 - q, y * 1.1, f + 0.055)], 9), lambda t: 0 if t > 0.99 else 0.05 * (1 - t) ** 0.35, "srebro", sides=5, e=0.65)
    return join(
        copies(cover, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]), plate(box(-W + 0.03, -H + 0.03, W - 0.03, H - 0.03), D - 0.028, "kartki", bevel=0),
        front.move(0, 0, f), m.move(0, 0, f + 0.012), m.copy().move(0, 0, -2 * (f + 0.012)), emblem.move(0, 0.03, f + 0.03),
        sweep(line((-W, -H, 0), (-W, H, 0), 2), D + 0.03, "luski", sides=10),
        copies(turned([(D + 0.02, -0.045), (D + 0.06, -0.025), (D + 0.06, 0.025), (D + 0.02, 0.045)], "srebro", sides=10, e=0.6), [dict(move=(-W, y, 0)) for y in (-0.46, -0.15, 0.15, 0.46)]),
        finger(0.1, 0.0), finger(0.0, 0.04), finger(-0.1, 0.0),
        # ice has grown over two corners
        *[grow(ice(0.065, 0.26, 0.055, "blekit" if i % 2 else "jasny", tip=0.6, slant=0.5), 0, 0, 0, a, 0, q).move(x, y, z) for i, (x, y, z, a, q) in enumerate(
            ((-0.42, H - 0.12, 0.06, -34, 1.0), (-0.3, H - 0.12, -0.06, -4, 0.9), (-0.5, H - 0.2, -0.04, -66, 0.9), (0.36, -H + 0.16, 0.05, 130, 0.95), (0.38, -H + 0.24, -0.05, 98, 0.85), (0.26, -H + 0.12, -0.04, 165, 0.75)))],
    )


def orb():
    y, R = 0.08, 0.27
    arm = join(sweep(curve([(0.14, -0.3, 0), (0.33, -0.16, 0), (0.36, 0.08, 0), (0.28, 0.3, 0), (0.13, 0.42, 0)], 9), lambda t: 0 if t > 0.99 else 0.06 * (1 - t) ** 0.4, "srebro", sides=4, smooth=False, e=1.0),
               claw(0.18, 0.036, 0.8).turn(z=-40).move(0.35, 0.02, 0))
    return join(
        ball(R, "kula", at=(0, y, 0), sides=18, rings=12),
        turned([(0, -0.42), (0.34, -0.42), (0.35, -0.38), (0.22, -0.29), (0.15, -0.2), (0.17, -0.14), (0.1, -0.12)], "luski", sides=10), turned([(0.3, -0.03), (0.37, -0.025), (0.385, 0), (0.36, 0.02), (0.3, 0.025)], "srebro", at=(0, -0.4, 0), sides=10, e=0.65),
        ring(arm, 4, start=45), cuff(0.15, 0.06).move(0, -0.2, 0),
        # a crown of ice round the foot
        *[grow(ice(0.075, 0.3, 0.06, "blekit" if i % 2 else "krysztal", tip=0.55, slant=0.5), 0.27, -0.4, 0, 18, 45 * i, 0.95 if i % 2 == 0 else 0.62) for i in range(8)],
    )


def relic():
    # a lantern: a cluster of living ice behind silver ribs, a spire on its roof
    post = sweep(curve([(0.24, -0.38, 0), (0.31, -0.2, 0), (0.29, 0.02, 0), (0.24, 0.18, 0)], 6), lambda t: 0.04 + 0.009 * math.cos(6 * t), "srebro", sides=4, smooth=False, e=1.0)
    return join(
        turned([(0, -0.55), (0.35, -0.55), (0.36, -0.5), (0.3, -0.42), (0.22, -0.39), (0, -0.38)], "luski", sides=10), turned([(0.3, -0.025), (0.375, -0.02), (0.385, 0.01), (0.3, 0.03)], "srebro", at=(0, -0.53, 0), sides=10, e=0.65),
        turned([(0.2, -0.02), (0.29, -0.015), (0.3, 0.015), (0.2, 0.03)], "srebro", at=(0, -0.39, 0), sides=10, e=0.65),
        ring(post, 5, start=0), ring(claw(0.22, 0.045, 0.7).turn(z=-34).move(0.24, 0.17, 0), 5, start=0), ring(claw(0.18, 0.04, 0.6).turn(z=-120).move(0.3, -0.42, 0), 5, start=0),
        ice(0.13, 0.56, mat="jasny", core="blysk", tip=0.4, slant=0.4).move(0, -0.39, 0), *[grow(ice(0.075, 0.36, 0.065, "blekit" if i % 2 else "krysztal", tip=0.5, slant=0.6), 0.1, -0.39, 0, 9, 72 * i + 36, (1.05, 0.8, 1.15, 0.9, 1.0)[i]) for i in range(5)],
        turned([(0.17, 0.0), (0.27, 0.01), (0.29, 0.04), (0.24, 0.09), (0.14, 0.13), (0.09, 0.2), (0, 0.21)], "cyna", at=(0, 0.14, 0), sides=10), cuff(0.1, 0.06).move(0, 0.32, 0),
        ice(0.085, 0.32, mat="blekit", tip=0.6, slant=0.3).move(0, 0.29, 0), *[grow(ice(0.06, 0.2, 0.05, tip=0.6, slant=0.5), 0.05, 0.28, 0, 30, 120 * i + 30) for i in range(3)],
    )


# ------------------------------------------------------------------------------------------------ ornaments of rarity

def spur_(mat="krysztal"):
    """An icicle with a kink: a facetted shaft, then a long point thrown to +X."""
    w = [(0.085, 0.0, 0.0), (0.14, 0.32, -0.1), (0.11, 0.62, -0.02)]
    m = Mesh()
    ch = next(_ids)
    sec = [(-1, 0), (0, 0.8), (1, 0), (0, -0.8)]
    rims = [[v3(x + a * r, y, b * r) for a, b in sec] for r, y, x in w]
    tip = v3(0.4, 1.0, 0)
    for k in range(4):
        j = (k + 1) % 4
        rows = []
        for i in range(2):
            a, b = rims[i], rims[i + 1]
            P, U = [a[k], a[j], b[j], b[k]], [(-w[i][0] * 0.65, w[i][1]), (w[i][0] * 0.65, w[i][1]), (w[i + 1][0] * 0.65, w[i + 1][1]), (-w[i + 1][0] * 0.65, w[i + 1][1])]
            rows += [(P[:3], U[:3], [0.75, 0.5, 0.55]), ([P[0], P[2], P[3]], [U[0], U[2], U[3]], [0.75, 0.55, 0.9])]
        rows.append(([rims[2][k], rims[2][j], tip], [(-0.085, w[2][1]), (0.085, w[2][1]), (0, 1.08)], [0.9, 0.55, 0.45]))
        for P, U, E in rows:
            m.add(P, [(0, 1, 2)], [U], [E], mat, chart=ch, twin=k > 0, smooth=False)
    return m.weld().outward()


def noble_():
    """The brighter icicle in a silver setting."""
    return join(spur_("jasny"), turned([(0.09, -0.02), (0.15, 0.02), (0.125, 0.09), (0.08, 0.1)], "srebro", sides=5, e=0.2),
                sweep([v3(-0.13, 0.08, 0), v3(-0.24, 0.34, 0), v3(-0.09, 0.7, 0)], [0.04, 0.045, 0], "srebro", sides=3, caps=(False, False), e=0.2))


MOTIF = dict(spur=spur_, noble=noble_, trim="srebro", gem="blysk", glow="blysk", cloth="tkanina")
SPOTS = {
    "sword1h": dict(blade=[(0.7, -0.22, 0.22, 0.085), (1.5, -0.22, 0.22, 0.085), (2.4, -0.2, 0.2, 0.085), (3.0, 0.09, 0.11, 0.01)], guard=0.46, r=0.1, neck=0.33, guard_t=0.12),
    "saber1h": dict(blade=saber_stations(), guard=0.4, r=0.1, neck=0.33, guard_t=0.14),
    "sword2h": dict(blade=[(1.4, -0.22, 0.22, 0.09), (2.6, -0.2, 0.2, 0.09), (3.6, -0.175, 0.175, 0.09), (4.2, 0, 0, 0.01)], guard=1.13, r=0.095, neck=0.95, guard_t=0.15),
    "axe1h": dict(socket=1.3, r=0.1, cheek=0.16), "mace1h": dict(socket=1.14, r=0.1, wing_y=1.24, wing_out=0.16), "flail1h": dict(socket=0.84, r=0.1, centre=FLAIL, R=0.42), "scepter": dict(socket=1.0, r=0.092, wing_y=1.02, wing_out=0.14), "wand": dict(socket=0.56, r=0.095, hands=0.42, wing_y=0.56, wing_out=0.12),
    "axe2h": dict(socket=2.3, r=0.1, hands=1.24, cheek=0.17), "hammer2h": dict(socket=2.56, r=0.1, hands=1.24, cheek=0.42), "spear2h": dict(socket=2.5, r=0.095, hands=1.24), "staff": dict(socket=2.36, r=0.095, hands=0.64, wing_y=2.3, wing_out=0.12),
    "runestaff": dict(socket=2.36, r=0.095, hands=0.64, wing_y=2.3, wing_out=0.14), "holystaff": dict(socket=2.2, r=0.092, hands=0.64, wings=90, wing_y=2.3, wing_out=0.14),
    "shortbow": dict(limb=LIMBS["shortbow"], r=0.11, string=(-0.43, 1.52)), "bow": dict(limb=LIMBS["bow"], r=0.1, string=(-0.39, 1.98)), "longbow": dict(limb=LIMBS["longbow"], r=0.095, string=(-0.55, 2.5)),
    "crossbow": dict(front=1.46, tip=(0.02, 0.72, 1.05), top=0.14), "heavycrossbow": dict(front=1.68, tip=(0.02, 0.8, 1.1), top=0.18, side=0.17, butt=0.16),
    "quiver": dict(rim=0.42), "tome": dict(face=0.2), "orb": dict(rim=-0.38), "relic": dict(rim=-0.5),
}
