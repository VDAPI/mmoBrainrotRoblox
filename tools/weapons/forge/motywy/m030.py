"""Tier 30, the Old Forest of Duskwood: twisted roots and vines, moss, tarnished silver with scrolls, bone, sun rays, a misty pearl."""
import math

from geo import *
from mats import *

TIER = 30
MOSS = "#4d5220"
MATS = {
    "stal": metal("#9a9e9e", lo="#2e3133", wear="#e6e8e4", edge="#dfe1db", hammer=0.3, rough=0.3),
    "ryte": metal("#62625b", lo="#14130d", wear="#bdbbab", edge="#c9c7ba", engrave=0.75, scale=0.75, hammer=0.25, rust="#3b3d1e", rust_amount=0.12),
    "srebro": metal("#8f8d82", lo="#25231c", wear="#e2dfd2", hammer=0.45, rust="#474a25", rust_amount=0.12, rough=0.36),
    "jasne": metal("#d6d8d0", lo="#5d6256", wear="#ffffff", engrave=0.3, scale=0.6, rough=0.24),
    "slonce": metal("#b9ac8a", lo="#40361f", wear="#f6eed2", hammer=0.3, rough=0.34),
    "korzen": wood("#5b4733", lo="#1c130b", wear="#9b8160", bark=0.35, moss=MOSS, moss_amount=0.2),
    "drewno": wood("#38291e", lo="#120c08", wear="#6f573f"),
    "kora": wood("#3b2f23", lo="#0f0a06", wear="#7b654a", bark=0.9, moss=MOSS, moss_amount=0.32),
    "skora": leather("#3a2a22", lo="#120b08", wear="#74583f", wrap=0.1),
    "kosc": bone("#b3a176", lo="#4a3b20", wear="#eadfb8", cracks=0.7),
    "mrok": wood("#1c1610", lo="#0a0705", wear="#3a2f22"),
    "mech": fur("#484e1f", lo="#191c0a", wear="#7f8740"),
    "perla": gem("#b3bab9", lo="#646c70", core="#ffffff", veins=0.55, scale=1.1),
    "blask": gem("#b9dc8e", lo="#7fa958", core="#f6ffe0", veins=0.6),
    "lotka": feather("#75695a", lo="#2b2620", tip="#a09a8c"),
    "kartki": paper("#c3ab7a", "#6e5630"),
    "wstega": cloth("#46522a", lo="#1b2110", wear="#8c9a56"),
    "ciecwa": leather("#6f604a", lo="#3a3022", grain=0.1),
}


# ------------------------------------------------------------------------------------------------ the theme's own tools

_tufts, _band, _first = tufts, band, []


def frames(path):
    P = [np.asarray(p, float) for p in path]
    n = len(P)
    T = [unit(P[min(n - 1, i + 1)] - P[max(0, i - 1)]) for i in range(n)]
    ref = v3(0, 0, 1) if abs(T[0][2]) < 0.9 else v3(1, 0, 0)
    out = []
    for t in T:
        ref = unit(ref - t * np.dot(ref, t))
        out.append((np.cross(t, ref), ref))
    return P, out


def around(path, off, turns, start=0.0):
    """A path twisting round another one at the distance off (number or function of 0..1)."""
    P, fr = frames(path)
    n = len(P)
    out = []
    for i, (p, (a, b)) in enumerate(zip(P, fr)):
        t = i / (n - 1)
        q = math.radians(start) + TAU * turns * t
        o = off(t) if callable(off) else off
        out.append(p + (a * math.cos(q) + b * math.sin(q)) * o)
    return out


def ends(r, a=0.35, b=0.35, k=0.18):
    """A radius thinning to a and b of itself over the last k at both ends."""
    return lambda t: r * min(1, a + (1 - a) * t / k, b + (1 - b) * (1 - t) / k)


def twine(path, off, turns, r, mat="korzen", start=0.0, sides=5, flat=1.0, a=0.35, b=0.35):
    return sweep(around(path, off, turns, start), ends(r, a, b), mat, sides=sides, flat=flat)


def root(points, r, tip=0.25, n=9, sides=6, mat="korzen", seed=1, flat=1.0, up=None, caps=(True, True)):
    """A root: a knobbly tube through the points, from r to r * tip."""
    q = random.Random(seed)
    k = [1 + q.uniform(-0.16, 0.2) for _ in range(n)]
    return sweep(curve(points, n), lambda t: r * (1 + (tip - 1) * t) * k[int(round(t * (n - 1)))], mat, sides=sides, flat=flat, up=up, caps=caps)


LOBES = [(q * math.cos(TAU * i / 9), q * math.sin(TAU * i / 9)) for i, q in enumerate((1.16, 1.02, 0.84) * 3)]


def trunk(path, r, twist=120, mat="korzen", flat=1.0, caps=(True, True)):
    """Three roots grown together and twisted: twist in degrees per stud."""
    P = [np.asarray(p, float) for p in path]
    L = sum(np.linalg.norm(b - a) for a, b in zip(P, P[1:]))
    return sweep(P, r, mat, section=LOBES, twist=twist * L, flat=flat, caps=caps)


def wind(y0, y1, r, turns, w, mat="srebro", start=0.0, h=0.028, round_=False, wob=0.0, seed=0):
    """A strip (or, round_, a vine) wound flat on a haft of radius r (number or function of y); its back is open and sunk."""
    sec = [(-1, 0), (-0.62, 0.75), (0, 1), (0.62, 0.75), (1, 0)] if round_ else [(-1, 0), (-0.72, 1), (0.72, 1), (1, 0)]
    n = max(5, int(abs(turns) * 9) + 1)
    q = random.Random(seed)
    al, pitch = 0.0, (y1 - y0)
    V, F, U, E = [], [], [], []
    m = len(sec)
    pts = []
    for i in range(n):
        t = i / (n - 1)
        y = y0 + pitch * t
        rr = r(y) if callable(r) else r
        a = math.radians(start) + TAU * turns * t + (q.uniform(-wob, wob) if 0 < i < n - 1 else 0)
        rad = v3(math.cos(a), 0, math.sin(a))
        d = unit(v3(-math.sin(a) * rr * TAU * turns, pitch, math.cos(a) * rr * TAU * turns))
        side = np.cross(d, rad)
        k = min(1, 0.25 + 0.75 * t * 7, 0.25 + 0.75 * (1 - t) * 7)
        p = v3(0, y, 0) + rad * rr
        pts.append((p, al))
        if i:
            al += float(np.linalg.norm(p - pts[-2][0]))
        for s, z in sec:
            V.append(p + side * s * w * k + rad * (-0.1 * rr + (h * k + 0.1 * rr) * z))
        for j in range(m):
            U.append((j / (m - 1) * 2.2 * w, al))
            E.append(0.45 if j in (0, m - 1) else 0.9)
    for i in range(n - 1):
        for j in range(m - 1):
            f = [i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j]
            a, b, c = (V[f[k]] for k in (0, 1, 2))
            mid = (a + b + c) / 3
            if np.dot(np.cross(b - a, c - a), mid * v3(1, 0, 1)) < 0 and j not in (0, m - 2):
                f = f[::-1]
            F.append(f)
    # the winding of the whole strip follows its top faces
    top = F[(m - 1) // 2]
    want = top[0] < top[1]
    F = [f if (f[0] < f[1]) == want else f[::-1] for f in F]
    out = Mesh()
    out.add(V, F, [[U[k] for k in f] for f in F], [[E[k] for k in f] for f in F], mat)
    return out


def vine(y0, y1, r, turns, w=0.032, start=0.0, seed=0, mat="korzen"):
    return wind(y0, y1, r, turns, w, mat, start, h=w * 1.25, round_=True, wob=0.12, seed=seed)


def moss(y, r, n=5, l=0.3, start=0.0, arc_=360.0, fat=0.042):
    """A cushion of moss round a haft with strands hanging from it."""
    A = [math.radians(start + arc_ * i / n) for i in range(n)]
    return tufts([(v3(r * math.cos(a), y + 0.03 * math.sin(a * 5), r * math.sin(a)), v3(math.cos(a) * 0.32, -1, math.sin(a) * 0.32)) for a in A], "mech", length=l, r=fat,
                 seed=int(y * 100) % 97)


@shared
def pad(r=0.07):
    return ball(r, "mech", sides=6, rings=4, squash=0.75)


def pads(places, r=0.07):
    """Small cushions of moss at points."""
    return copies(pad(r), [dict(move=tuple(p)) for p in places])


@shared
def skull_():
    """A stylised beast's skull, muzzle down (-Y), a face on both flats: the pommel of the forest folk."""
    S = [(x * 0.06, -0.15, z * 0.098) for x in (1, -1) for z in (1, -1)]

    def f(x, y, z):
        d = soft(egg(x, y, z, (0, -0.09, 0), (0.135, 0.1, 0.115)), rod(x, y, z, (0, -0.16, 0), (0, -0.37, 0), 0.085, 0.05), rod(x, y, z, (0.03, -0.12, 0), (0.115, -0.2, 0), 0.05, 0.035),
                 rod(x, y, z, (-0.03, -0.12, 0), (-0.115, -0.2, 0), 0.05, 0.035), egg(x, y, z, (0, -0.38, 0), (0.06, 0.04, 0.055)), k=0.03)
        return carve(d, *[egg(x, y, z, s, (0.034, 0.045, 0.05)) for s in S], *[egg(x, y, z, (q * 0.022, -0.36, w * 0.056), (0.014, 0.035, 0.03)) for q in (1, -1) for w in (1, -1)], k=0.012)
    m = field(f, (-0.18, -0.46, -0.15), (0.18, 0.03, 0.15), "kosc", step=0.018, tris=380)
    return m.paint("mrok", lambda p: any(np.linalg.norm((p - v3(*s)) * v3(1.2, 1, 1)) < 0.045 for s in S))


def skull(y, k=1.0, squat=1.0):
    """squat < 1: a stubby one, so that the collar of the rarity ornaments (a fixed height over the end) sits on its neck."""
    return skull_().scale(k, k * squat, k).move(0, y, 0)


@shared
def beak_():
    """A raven's skull along +Y, hooked towards +X."""
    def f(x, y, z):
        d = soft(egg(x, y, z, (0, 0.06, 0), (0.105, 0.12, 0.092)), rod(x, y, z, (0.0, 0.14, 0), (0.0, 0.28, 0), 0.066, 0.045), rod(x, y, z, (0, 0.28, 0), (0.05, 0.42, 0), 0.045, 0.01), k=0.04)
        return carve(d, *[egg(x, y, z, (0.015, 0.1, q * 0.085), (0.042, 0.045, 0.04)) for q in (1, -1)], *[egg(x, y, z, (0.0, 0.24, q * 0.055), (0.016, 0.035, 0.02)) for q in (1, -1)], k=0.012)
    m = field(f, (-0.15, -0.08, -0.12), (0.15, 0.45, 0.12), "kosc", step=0.017, tris=280)
    return m.paint("mrok", lambda p: np.linalg.norm(np.abs(p) - v3(0.015, 0.1, 0.07)) < 0.042)


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def thorn(l, r, mat="korzen", bend=0.5):
    return horn([(0, 0, 0), (-bend * l * 0.2, l * 0.5, 0), (bend * l * 0.5, l, 0)], r, mat, sides=5, n=5)


@shared
def studs_(r, h, mat="srebro"):
    return turned([(r, -0.02), (r * 0.85, h * 0.45), (0, h)], mat, sides=6, e=0.8)


def charm(at, l=0.2):
    """A knuckle of bone on a cord."""
    x, y, z = at
    b = join(sweep([(0, 0, 0), (0, -0.1, 0)], 0.026, "kosc", sides=6), copies(ball(0.036, "kosc", sides=6, rings=4), [dict(move=(s * 0.024, h, 0)) for s in (1, -1) for h in (0.0, -0.11)]))
    return join(strand([(x, y, z), (x + 0.015, y - l, z)], 0.011, "ciecwa"), b.move(x + 0.015, y - l - 0.02, z))


def crown_collar(r, y, h, k=1.0, n=6, mat="srebro"):
    """A silver collar with a hem of leaf points running down the haft."""
    return join(band(r, y, h, mat, sides=10), ring(plate(poly([(-0.05 * k, 0), (0.05 * k, 0), (0.035 * k, -0.07 * k), (0, -0.17 * k), (-0.035 * k, -0.07 * k)]), 0.022, mat, bevel=0.016, back=False)
                                                      .move(0, y - h * 0.3, r + 0.004), n))


def flame(l, w, wave=0.18):
    """Polygon of a wavy sun ray along +Y."""
    n = 6
    L, R = [], []
    for i in range(n):
        s = i / (n - 1)
        c = math.sin(s * 5.2) * wave * l * (0.25 + s * 0.6)
        h = w * (1 - s) ** 0.75
        L.append((c - h, s * l)), R.append((c + h, s * l))
    return poly(L + R[-2::-1])


# ------------------------------------------------------------------------------------------------ one-handed

def quillon(L, r, tip, hook, seed=1, thorns=()):
    """The right arm of a cross guard: two roots twisted, capped with a silver claw."""
    P = curve([(0.05, 0, 0), (L * 0.35, 0.04, 0.0), (L * 0.7, -0.03, 0), (L, 0.02 * hook, 0)], 11)
    e_ = P[-1]
    return join(twine(P, r * 0.55, 1.4, r, start=0, a=1, b=0.75), twine(P, r * 0.6, 1.4, r * 0.85, start=180, a=1, b=0.7),
                horn([e_ - v3(0.05, 0, 0), e_ + v3(0.08, 0.02 * hook, 0), e_ + v3(0.12, 0.17 * hook, 0)], tip, "srebro", sides=6, n=6, power=0.55),
                horn([e_ - v3(0.02, 0, 0), e_ + v3(0.03, -0.05 * hook, 0), e_ + v3(0.1, -0.12 * hook, 0)], tip * 0.65, "srebro", sides=5, n=4),
                band(r * 1.35, 0, 0.05, "srebro", sides=8).turn(z=-90).move(*(e_ - v3(0.05, 0, 0))),
                *[thorn(l, r * 0.6, bend=b).turn(z=a).move(x, 0, 0) for x, l, a, b in thorns])


def sword1h():
    st = [(0.42, -0.13, 0.13, 0.06), (0.6, -0.135, 0.135, 0.06), (0.66, -0.2, 0.2, 0.058), (0.78, -0.165, 0.165, 0.056), (1.7, -0.155, 0.155, 0.05), (2.5, -0.14, 0.14, 0.042),
          (2.78, -0.1, 0.1, 0.036), (3.02, 0, 0, 0.01)]
    return join(
        grip(-0.34, 0.36, 0.098, "kosc"),
        copies(turned([(0.09, -0.035), (0.112, -0.022), (0.116, 0), (0.112, 0.022), (0.09, 0.035)], "mech", sides=10), [dict(move=(0, y, 0)) for y in (-0.27, -0.14, -0.01, 0.12, 0.25)]),
        # an acorn of silver leaves
        turned([(0.1, 0.02), (0.13, -0.02), (0.11, -0.06), (0.155, -0.12), (0.15, -0.2), (0.08, -0.31), (0, -0.36)], "ryte", at=(0, -0.34, 0), sides=10),
        ring(horn([(0.12, -0.41, 0), (0.175, -0.5, 0), (0.125, -0.62, 0), (0.03, -0.71, 0)], 0.034, "srebro", sides=4, n=5, power=0.4), 5),
        turned([(0.11, 0.33), (0.15, 0.38), (0.15, 0.46), (0.1, 0.52)], "srebro", sides=8),
        copies(quillon(0.44, 0.062, 0.06, 1), [dict(move=(0, 0.42, 0)), lambda c: c.turn(z=180).move(0, 0.42, 0)]),
        plate(poly([(-0.1, 0.3), (0, 0.24), (0.1, 0.3), (0.17, 0.42), (0.09, 0.5), (0.05, 0.62), (0, 0.8), (-0.05, 0.62), (-0.09, 0.5), (-0.17, 0.42)]), 0.115, "ryte", bevel=0.04),
        blade(st, "stal", bevel=0.36, fuller=0.55, fuller_mat="ryte"),
    )


def saber_stations():
    st = []
    n = 15
    for i in range(n):
        s = i / (n - 1)
        y = 0.42 + 2.62 * s
        c = 0.42 * math.sin(math.pi * min(1, s * 1.0) ** 0.8) - 0.12 * s
        w = 0.125 + 0.05 * math.sin(max(0, s - 0.25) * 4.2) if s < 0.8 else (0.125 + 0.05 * math.sin(0.55 * 4.2)) * ((1 - s) / 0.2) ** 0.8
        st.append((y, c - w, c + w, 0.055 * (1 - 0.6 * s)))
    a = st[11]
    st[11] = (a[0], a[1] - 0.045, a[2], a[3])  # the spur of the back
    return st


def saber1h():
    bow_ = curve([(0.02, 0.4, 0), (0.3, 0.36, 0), (0.44, 0.1, 0), (0.33, -0.2, 0), (0.03, -0.37, 0)], 17)
    return join(
        grip(-0.36, 0.34, 0.098, "kosc"),
        copies(turned([(0.09, -0.03), (0.112, 0), (0.09, 0.03)], "korzen", sides=10), [dict(move=(0, y, 0)) for y in (-0.31, 0.28)]),
        turned([(0.1, 0.03), (0.14, -0.02), (0.13, -0.09), (0.06, -0.15), (0, -0.16)], "korzen", at=(0, -0.36, 0), sides=8),
        tufts([(v3(0.05 * math.cos(a), -0.44, 0.05 * math.sin(a)), v3(math.cos(a) * 0.28, -1, math.sin(a) * 0.28)) for a in [TAU * i / 9 for i in range(9)]], "mech", length=0.32, r=0.048),
        blade(saber_stations(), "stal", single=True, bevel=0.75),
        # scrolls chased by the guard
        plate(poly([(-0.02, 0.44), (0.12, 0.44), (0.2, 0.7), (0.25, 0.98), (0.36, 1.32), (0.2, 1.08), (0.14, 0.86), (0.06, 0.74)]), 0.062, "ryte", bevel=0.02),
        twine(bow_, 0.042, 2.2, 0.052, a=0.9, b=0.6), twine(bow_, 0.042, 2.2, 0.046, start=180, a=0.9, b=0.6),
        root([(0.08, 0.36, 0), (-0.14, 0.38, 0), (-0.27, 0.5, 0.0), (-0.25, 0.68, 0), (-0.14, 0.7, 0), (-0.13, 0.62, 0)], 0.07, 0.3, n=12),
        root([(0.13, 0.32, 0.05), (0.0, 0.42, 0.1), (-0.14, 0.4, 0.05), (-0.22, 0.46, 0)], 0.045, 0.4, n=7, seed=3),
        root([(0.13, 0.32, -0.05), (0.0, 0.42, -0.1), (-0.14, 0.4, -0.05), (-0.22, 0.46, 0)], 0.045, 0.4, n=7, seed=4),
        thorn(0.16, 0.035).turn(z=-75).move(0.42, 0.2, 0), thorn(0.14, 0.03).turn(z=-120).move(0.38, -0.12, 0),
    )


def haft(a, b, r, hold=(-0.3, 0.3), hold2=None, mat="drewno", twist=110, seg=0.15):
    """A haft of twisted roots, smooth and round where the hands lie."""
    m = []
    cuts = [a, *hold, *(hold2 or ()), b]
    for i, (p, q) in enumerate(zip(cuts, cuts[1:])):
        if q - p < 0.02:
            continue
        if i % 2:
            m.append(sweep(line((0, p - 0.03, 0), (0, q + 0.03, 0), 3), r + 0.004, "skora" if mat != "drewno" else mat, sides=10))
        else:
            m.append(trunk(line((0, p, 0), (0, q, 0), max(3, int((q - p) / seg) + 1)), r * 1.02, twist))
    return join(*m)


def axe1h():
    b = axehead(1.0, -58, 22, neck=0.42, waist=0.34, beard=0.3, pinch=0.72)
    core = Point(-0.02, 0.12).buffer(0.76, 24)
    hole = poly([(0.47, 0.0), (0.6, 0.05), (0.63, -0.1), (0.57, -0.3), (0.53, -0.14)])
    return join(
        haft(-0.29, 1.3, 0.1), skull(-0.25, 1.12, 0.6), crown_collar(0.1, -0.23, 0.07, 0.6),
        vine(0.33, 1.2, 0.1, 1.6, 0.036, seed=2), wind(0.36, 1.16, 0.108, 1.5, 0.034, start=160), wind(0.34, 0.46, 0.105, 1.3, 0.03),
        turned([(0.1, 0), (0.15, 0.04), (0.13, 0.1), (0.155, 0.16), (0.155, 0.6), (0.13, 0.66), (0.165, 0.72), (0.12, 0.78), (0.06, 0.82), (0.045, 0.88), (0, 1.02)], "ryte", at=(0, 1.12, 0), sides=9),
        *[band(0.13, y, 0.08, "srebro") for y in (1.26, 1.56)],
        plate(b.difference(core), 0.05, "stal", bevel=0.09).move(0.04, 1.56, 0), plate(b.buffer(-0.02).intersection(core.buffer(0.05)).difference(hole), 0.068, "ryte", bevel=0.03, edge="srebro").move(0.04, 1.56, 0),
        # a root of silver branching over the cheek
        *[c for z in (1, -1) for c in (
            root([(0.1, 1.53, 0.066 * z), (0.38, 1.52, 0.07 * z), (0.58, 1.51, 0.062 * z), (0.8, 1.51, 0.045 * z)], 0.04, 0.3, n=7, sides=5, mat="srebro"),
            root([(0.42, 1.52, 0.07 * z), (0.58, 1.64, 0.055 * z), (0.76, 1.75, 0.045 * z)], 0.03, 0.3, n=5, sides=5, mat="srebro"),
            root([(0.4, 1.5, 0.07 * z), (0.56, 1.32, 0.06 * z), (0.66, 1.08, 0.045 * z)], 0.032, 0.3, n=6, sides=5, mat="srebro"))],
        thorn(0.24, 0.06, "srebro").turn(z=70).move(-0.1, 1.52, 0),
        pads([(0.07, 0.5, 0.07), (-0.08, 1.0, 0.05)], 0.06), moss(1.16, 0.1, 5, 0.22),
    )


def mace1h():
    R = 0.36
    c = (0, 1.68, 0)
    spots = []
    for b, n, s in ((50, 4, 0), (5, 6, 30), (-38, 5, 0)):
        for i in range(n):
            a = math.radians(s + 360 * i / n)
            b_ = math.radians(b)
            d = v3(math.cos(b_) * math.cos(a), math.sin(b_), math.cos(b_) * math.sin(a))
            spots.append(lambda m, d=d: m.point(d, v3(*c) + d * (R - 0.01), up=(0.01, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)))
    return join(
        haft(-0.29, 1.04, 0.1), skull(-0.25, 1.15, 0.6), crown_collar(0.1, -0.21, 0.07, 0.6),
        wind(0.32, 0.98, 0.106, 1.6, 0.036), wind(0.32, 0.98, 0.106, 1.6, 0.036, start=180), wind(0.34, 0.44, 0.105, 1.2, 0.028),
        vine(0.4, 0.96, 0.1, 1.2, 0.034, start=80, seed=5),
        turned([(0.1, 0), (0.17, 0.04), (0.13, 0.1), (0.12, 0.2), (0.15, 0.26), (0.2, 0.36), (0.2, 0.41), (0.15, 0.44)], "ryte", at=(0, 0.94, 0), sides=10),
        band(0.14, 1.0, 0.09, "srebro"), band(0.17, 1.33, 0.08, "srebro"),
        ball(R, "ryte", at=c, sides=16, rings=10),
        # silver roots over the ball
        *[torus(R + 0.004, 0.026, "srebro", axis="y", n=20, sides=5).turn(x=x, z=z).move(*c) for x, z in ((0, 0), (62, 20), (-62, 20), (90, 85))],
        copies(studs_(0.055, 0.13), spots), studs_(0.07, 0.2).move(0, 1.68 + R - 0.01, 0),
        pads([(0.08, 0.62, 0.06), (-0.06, 0.8, 0.09)], 0.06),
    )


def flail1h():
    c = v3(0.62, 1.28, 0)
    R = 0.27
    top = curve([(0, 1.27, 0), (0.03, 1.62, 0), (0.22, 1.95, 0), (0.48, 1.9, 0), (0.61, 1.56, 0)], 14)
    ds = [v3(math.cos(math.radians(b)) * math.cos(math.radians(a)), math.sin(math.radians(b)), math.cos(math.radians(b)) * math.sin(math.radians(a))) for a, b in
          [(q * 72, 28) for q in range(5)] + [(36 + q * 72, -20) for q in range(5)] + [(q * 120, -62) for q in range(3)]]
    return join(
        trunk(line((0, -0.2, 0), (0, 0.95, 0), 9), 0.1), grip(-0.26, 0.42, 0.104),
        turned([(0, -0.09), (0.09, -0.1), (0.13, -0.07), (0.15, 0), (0.125, 0.1), (0.14, 0.15), (0.1, 0.18)], "ryte", at=(0, -0.26, 0), sides=9),
        ring(thorn(0.13, 0.035, "srebro").turn(z=-164).move(0.12, -0.27, 0), 6), band(0.11, -0.12, 0.05, "srebro"), band(0.1, 0.44, 0.06, "srebro"),
        wind(0.48, 0.86, 0.108, 0.9, 0.032), vine(0.46, 0.9, 0.1, 0.8, 0.036, start=140),
        turned([(0.1, 0), (0.15, 0.03), (0.13, 0.08), (0.16, 0.16), (0.12, 0.22), (0, 0.23)], "ryte", at=(0, 0.84, 0), sides=9),
        # an eye of bone, moss hanging from it
        torus(0.135, 0.05, "kosc", at=(0, 1.17, 0), axis="z", n=14, sides=7),
        copies(ball(0.055, "kosc", sides=7, rings=5), [dict(move=(s * 0.08, 1.3, 0)) for s in (1, -1)]),
        copies(studs_(0.034, 0.11, "kosc"), [lambda m: m.turn(z=25).move(-0.1, 1.33, 0), lambda m: m.turn(z=-25).move(0.1, 1.33, 0)]),
        tufts([(v3(x, 1.16 + abs(x) * 0.3, z), v3(x * 1.2, -1, z)) for x in (-0.17, 0.17) for z in (-0.04, 0.0, 0.04)], "mech", length=0.28, r=0.042),
        chain(top, "stal", link=0.17, r=0.032),
        ball(R, "srebro", at=c, sides=14, rings=9), torus(R + 0.004, 0.026, "ryte", at=c, axis="y", n=16, sides=5), torus(R + 0.004, 0.026, "ryte", axis="x", n=16, sides=5).turn(z=20).move(*c),
        copies(join(turned([(0.065, -0.03), (0.06, 0.03), (0.04, 0.05)], "ryte", sides=6), turned([(0.046, 0.0), (0.03, 0.1), (0, 0.24)], "stal", sides=6, e=0.7)),
               [lambda m, d=d: m.point(d, c + d * (R - 0.01), up=(0.02, 1, 0.01)) for d in ds]),
        tufts([(c + v3(R * 0.75 * math.cos(a), -0.2, R * 0.75 * math.sin(a)), v3(math.cos(a) * 0.15, -1, math.sin(a) * 0.15)) for a in (0.6, 1.9, 3.3, 5.2)], "mech", length=0.25, r=0.05),
    )


@shared
def bough(k=1.0):
    """A silver bough forking twice, with buds for tips: it stands at the origin and leans to +X."""
    m = [root([(0, 0, 0), (0.2, 0.14, 0.02), (0.25, 0.34, 0), (0.2, 0.52, 0.03)], 0.042, 0.5, n=7, sides=5, mat="srebro")]
    tips = [((0.2, 0.52, 0.03), (-0.1, 1, 0)), ((0.42, 0.42, 0.05), (0.5, 1, 0.1)), ((0.36, 0.62, -0.1), (0.35, 1, -0.2)), ((0.08, 0.56, -0.02), (-0.4, 1, 0))]
    m += [root([(0.22, 0.2, 0.01), (0.36, 0.25, 0.04), (0.42, 0.42, 0.05)], 0.032, 0.5, n=5, sides=5, mat="srebro", seed=2),
          root([(0.25, 0.32, 0.0), (0.33, 0.45, -0.06), (0.36, 0.62, -0.1)], 0.03, 0.5, n=5, sides=5, mat="srebro", seed=3),
          root([(0.24, 0.3, 0.0), (0.13, 0.42, -0.02), (0.08, 0.56, -0.02)], 0.028, 0.5, n=5, sides=5, mat="srebro", seed=4)]
    bud = turned([(0.012, -0.03), (0.042, 0.03), (0.03, 0.08), (0, 0.15)], "stal", sides=5, e=0.7)
    m.append(copies(bud, [lambda c, p=p, d=d: c.point(d, p) for p, d in tips]))
    return join(*m).scale(k)


def scepter():
    return join(
        haft(-0.34, 1.3, 0.095), vine(0.32, 1.25, 0.095, 1.5, 0.042, seed=1), vine(0.34, 1.2, 0.095, 1.3, 0.036, start=200, seed=2), vine(0.6, 1.28, 0.105, -0.8, 0.03, start=90, seed=3),
        # a knot of roots in a silver gallery
        ball(0.13, "kora", at=(0, -0.46, 0), sides=9, rings=6),
        *[torus(0.125, 0.032, "korzen", axis="y", n=12, sides=5).turn(x=x, z=z).move(0, -0.46, 0) for x, z in ((70, 0), (-60, 50), (20, 70))],
        copies(torus(0.135, 0.018, "srebro", n=12, sides=5), [dict(move=(0, y, 0)) for y in (-0.27, -0.36)]), ring(studs_(0.018, 0.08).move(0.135, -0.35, 0), 8),
        moss(-0.36, 0.12, 5, 0.2), moss(1.2, 0.1, 6, 0.28, 20), pads([(0.09, 0.5, 0.06), (-0.09, 0.85, 0.05), (0.05, 1.05, -0.09)], 0.065),
        turned([(0.1, 0), (0.12, 0.04), (0.09, 0.16), (0.05, 0.24)], "ryte", at=(0, 1.2, 0), sides=8),
        ring(plate(poly([(-0.06, 0), (0.06, 0), (0.05, 0.1), (0, 0.24), (-0.05, 0.1)]), 0.024, "srebro", bevel=0.02).turn(x=10).move(0, 1.18, 0.1), 5),
        ring(bough(1.08), 4, start=20).move(0, 1.32, 0), root([(0, 1.3, 0), (0.02, 1.6, 0.02), (-0.02, 1.85, 0)], 0.045, 0.5, n=6, sides=5, mat="srebro"),
        turned([(0.012, -0.03), (0.045, 0.03), (0.03, 0.08), (0, 0.17)], "stal", at=(-0.02, 1.86, 0), sides=5, e=0.7),
    )


def wand():
    body = curve([(0, 0.28, 0), (0.025, 0.5, 0.015), (-0.02, 0.75, -0.015), (0.0, 0.98, 0)], 8)
    return join(
        sweep(line((0, -0.3, 0), (0, 0.3, 0), 3), 0.1, "drewno", sides=10), trunk(body, lambda t: 0.105 - 0.03 * t, 200),
        twine(body, 0.085, 1.2, 0.036, start=40), twine(body, 0.08, 1.2, 0.02, "srebro", start=170),
        turned([(0.1, 0.03), (0.13, 0), (0.12, -0.05), (0.14, -0.1), (0.11, -0.17), (0, -0.2)], "kora", at=(0, -0.26, 0), sides=9),
        band(0.1, -0.24, 0.05, "srebro"), ring(horn([(0.12, -0.24, 0), (0.155, -0.33, 0.04), (0.1, -0.43, 0.02), (0.02, -0.47, 0)], 0.026, "srebro", sides=4, n=5, power=0.4), 6),
        *[band(0.1, y, 0.045, "srebro") for y in (0.29, 0.34, 0.39)],
        moss(0.3, 0.1, 4, 0.12, 50), moss(0.72, 0.09, 4, 0.2, 10), moss(0.98, 0.08, 5, 0.18, 30), pads([(0.08, 0.55, 0.05), (-0.07, 0.86, 0.04)], 0.05),
        band(0.075, 0.95, 0.06, "srebro"),
        # the point: a raven's skull
        beak_().scale(1.05, 1.1, 1.05).move(0, 0.99, 0),
        ring(thorn(0.18, 0.03, bend=-0.6).turn(z=-24).move(0.07, 0.93, 0), 4, start=45),
    )


# ------------------------------------------------------------------------------------------------ two-handed

SWORD2 = [(1.4, -0.215, 0.215, 0.066), (1.56, -0.17, 0.17, 0.062), (2.5, -0.165, 0.165, 0.055), (3.4, -0.15, 0.15, 0.048), (3.8, -0.17, 0.17, 0.044), (4.3, 0, 0, 0.01)]


def sword2h():
    arm = quillon(0.72, 0.066, 0.055, 1, thorns=((0.3, 0.2, 10, 0.5), (0.52, 0.17, -170, 0.5), (0.6, 0.15, 14, 0.5)))
    arm = join(arm, root([(0.1, -0.05, 0), (0.28, -0.12, 0.05), (0.46, -0.04, 0.06), (0.6, -0.1, 0.0)], 0.036, 0.4, n=7, sides=5, seed=5))
    return join(
        grip(-0.7, 0.98, 0.096),
        skull(-0.64, 0.85), crown_collar(0.096, -0.6, 0.08, 0.55), band(0.096, 0.36, 0.05, "srebro"), band(0.096, 0.94, 0.08, "srebro"),
        turned([(0.1, 0), (0.15, 0.05), (0.15, 0.16), (0.1, 0.22)], "srebro", at=(0, 0.95, 0), sides=8),
        copies(arm, [dict(move=(0, 1.08, 0)), lambda c: c.turn(z=180).move(0, 1.08, 0)]),
        plate(poly([(-0.13, 0.92), (0.13, 0.92), (0.25, 1.08), (0.15, 1.2), (0.12, 1.34), (0.2, 1.5), (0.09, 1.56), (0, 1.86), (-0.09, 1.56), (-0.2, 1.5), (-0.12, 1.34), (-0.15, 1.2), (-0.25, 1.08)]),
              0.105, "ryte", bevel=0.045),
        ring(tufts([(v3(0.36, 1.0, 0), v3(0.1, -1, 0)), (v3(0.6, 1.02, 0.02), v3(0, -1, 0))], "mech", length=0.2, r=0.05), 2),
        blade(SWORD2, "stal", bevel=0.36, fuller=0.55, fuller_mat="ryte"),
    )


def axe2h():
    # a crescent on two scrolled arms, open between them
    o = crescent(0.98, 0.27, -62, 62, n=14)
    arm = poly([(0.08, 0.05), (0.3, 0.1), (0.48, 0.24), (0.72, 0.5), (0.86, 0.44), (0.74, 0.3), (0.66, 0.12), (0.72, 0.0), (0.66, -0.12), (0.74, -0.3), (0.86, -0.44), (0.72, -0.5), (0.48, -0.24), (0.3, -0.1), (0.08, -0.05)])
    curl = poly([(0.1, 0.02), (0.1, 0.24), (0.2, 0.2), (0.32, 0.34), (0.3, 0.14), (0.4, 0.1), (0.4, -0.1), (0.3, -0.14), (0.32, -0.34), (0.2, -0.2), (0.1, -0.24)])
    web = unary_union([arm, curl]).buffer(0.001)
    side = join(plate(o, 0.05, "stal", bevel=0.13), plate(web, 0.062, "ryte", bevel=0.05, edge="srebro"))
    return join(
        haft(-0.62, 2.3, 0.098, hold2=(0.52, 1.1)), skull(-0.58, 1.12, 0.68), crown_collar(0.1, -0.53, 0.08, 0.6), moss(-0.56, 0.11, 5, 0.26, 20),
        *[band(0.1, y, 0.06, "srebro") for y in (0.36, 0.46, 1.17)],
        wind(1.2, 2.2, 0.106, 1.7, 0.036), wind(-0.5, -0.3, 0.106, 0.8, 0.03), vine(1.2, 2.25, 0.1, 1.5, 0.036, start=170, seed=2), pads([(0.08, 1.5, 0.06), (-0.07, 1.95, 0.07)], 0.06),
        turned([(0.1, 0), (0.15, 0.05), (0.12, 0.11), (0.14, 0.2), (0.15, 0.8), (0.12, 0.88), (0.15, 0.94), (0.09, 1.02), (0.06, 1.1), (0, 1.42)], "ryte", at=(0, 2.2, 0), sides=9),
        band(0.13, 2.4, 0.07, "srebro"), band(0.13, 2.98, 0.07, "srebro"),
        ring(side, 2).move(0, 2.69, 0),
        copies(plate(poly([(0, 0.16), (0.05, 0.05), (0.13, 0), (0.05, -0.05), (0, -0.16), (-0.05, -0.05), (-0.13, 0), (-0.05, 0.05)]), 0.03, "stal", bevel=0.05), [dict(move=(0, 2.69, z)) for z in (0.145, -0.145)]),
    )


def hammer2h():
    y = 3.02
    face = plate(box(-0.27, -0.33, 0.27, 0.33), 0.12, "stal", bevel=0.05, sharp=False, rim=0.08).turn(y=90)
    neck = plate(poly([(0.05, -0.2), (0.3, -0.16), (0.52, -0.26), (0.64, -0.3), (0.64, 0.3), (0.52, 0.26), (0.3, 0.16), (0.05, 0.2)]), 0.2, "ryte", bevel=0.05, sharp=False, rim=0.15)
    # the back: a crown of three blades
    fork = plate(poly([(-0.05, -0.17), (-0.05, 0.17), (-0.28, 0.12), (-0.42, 0.2), (-0.52, 0.4), (-0.56, 0.2), (-0.7, 0.0), (-0.56, -0.2), (-0.52, -0.4), (-0.42, -0.2), (-0.28, -0.12)]), 0.13, "ryte", bevel=0.09, edge="srebro")
    wing = plate(poly([(-0.2, -0.1), (-0.2, 0.1), (-0.42, 0.13), (-0.5, 0.34), (-0.56, 0.12), (-0.62, 0), (-0.56, -0.12), (-0.5, -0.34), (-0.42, -0.13)]), 0.07, "srebro", bevel=0.05).turn(x=90)
    ros = join(plate(star(4, 0.21, 0.07, 45), 0.03, "stal", bevel=0.05), torus(0.15, 0.022, "srebro", axis="z", n=14, sides=5), studs_(0.05, 0.05).turn(x=90))
    return join(
        haft(-0.62, 2.7, 0.098, hold2=(0.52, 1.1)), skull(-0.58, 1.12, 0.68), crown_collar(0.1, -0.53, 0.08, 0.6), moss(-0.55, 0.11, 4, 0.2, 30),
        *[band(0.1, y_, 0.07, "srebro") for y_ in (0.4, 1.18)],
        wind(1.22, 2.5, 0.106, 2.0, 0.038), wind(1.22, 2.5, 0.106, 2.0, 0.038, start=180), wind(-0.5, -0.3, 0.106, 0.8, 0.03), vine(1.3, 2.4, 0.1, 1.4, 0.034, start=80, seed=4),
        turned([(0.1, 0), (0.16, 0.05), (0.13, 0.12), (0.13, 0.26), (0.19, 0.36), (0.2, 0.44)], "ryte", at=(0, 2.4, 0), sides=9), band(0.13, 2.46, 0.08, "srebro"),
        neck.move(0, y, 0), face.move(0.7, y, 0), fork.move(0, y, 0), wing.move(0, y, 0),
        plate(poly([(-0.2, -0.26), (0.2, -0.26), (0.26, 0), (0.2, 0.26), (0.09, 0.36), (-0.09, 0.36), (-0.2, 0.26), (-0.26, 0)]), 0.24, "ryte", bevel=0.05, sharp=False, rim=0.19).move(0, y, 0),
        copies(ros, [dict(move=(0, y, 0.25)), dict(turn=(0, 180, 0), move=(0, y, -0.25))]),
        studs_(0.09, 0.2).move(0, y + 0.34, 0),
        tufts([(v3(x, y - 0.17, z), v3(x * 0.2, -1, z * 0.5)) for x in (0.34, 0.42, -0.3) for z in (0.12, -0.12)], "mech", length=0.22, r=0.044),
    )


def spear2h():
    st = [(0, -0.05, 0.05, 0.05), (0.14, -0.07, 0.07, 0.055), (0.3, -0.19, 0.19, 0.06), (0.42, -0.2, 0.2, 0.06), (0.75, -0.14, 0.14, 0.05), (1.05, -0.07, 0.07, 0.035), (1.26, 0, 0, 0.008)]
    return join(
        haft(-1.55, 2.6, 0.084, hold=(-0.36, 0.36), hold2=(0.52, 1.14), seg=0.2, twist=80), skull(-1.52, 0.9, 0.75), crown_collar(0.084, -1.47, 0.08, 0.5),
        *[band(0.086, y, 0.06, "srebro") for y in (-0.42, 0.44, 1.2)], wind(-1.36, -0.5, 0.09, 1.3, 0.028), vine(-1.4, -0.5, 0.086, 1.2, 0.03, start=170), moss(-0.95, 0.09, 4, 0.24), moss(-1.4, 0.09, 4, 0.2, 40),
        wind(1.26, 2.35, 0.09, 1.5, 0.028), vine(1.7, 2.5, 0.086, 1.3, 0.03, start=170, seed=3), moss(2.42, 0.1, 6, 0.36, 10, fat=0.05), pads([(0.06, 1.95, 0.06), (0.05, -1.2, 0.07)], 0.05),
        turned([(0.084, 0), (0.13, 0.05), (0.1, 0.12), (0.085, 0.3), (0.12, 0.36), (0.09, 0.44), (0.05, 0.62)], "ryte", at=(0, 2.4, 0), sides=8),
        blade(st, "stal", bevel=0.62, fuller=0.0).move(0, 2.88, 0), plate(poly([(-0.06, 0), (0.06, 0), (0.05, 0.3), (0, 0.62), (-0.05, 0.3)]), 0.075, "ryte", bevel=0.03).move(0, 2.84, 0),
        # thorns curled back
        mirror(join(horn([(0.05, 2.76, 0), (0.24, 2.88, 0), (0.33, 3.08, 0), (0.24, 3.2, 0)], 0.05, "srebro", sides=6, n=8), horn([(0.06, 2.74, 0), (0.2, 2.74, 0), (0.3, 2.62, 0), (0.27, 2.52, 0)], 0.036, "srebro", sides=5, n=6))),
    )


def crook(a, b, r, seed, k=0.06):
    """A grown staff: straight where the hands lie, crooked above and below."""
    q = random.Random(seed)
    u = lambda f=1.0: q.uniform(-k, k) * f
    up = curve([(0, 0.55, 0), (u(), 0.55 + (b - 0.55) * 0.35, u()), (u(), 0.55 + (b - 0.55) * 0.7, u()), (0, b, 0)], 13)
    dn = curve([(0, -0.55, 0), (u(), a * 0.62, u()), (0, a, 0)], 9)
    return up, dn


def staff():
    up, dn = crook(-1.75, 2.45, 0.095, 7, 0.07)
    tine = join(root([(0.08, 0, 0), (0.28, 0.12, 0), (0.33, 0.36, 0), (0.26, 0.56, 0)], 0.075, 0.62, n=8), horn([(0.268, 0.5, 0), (0.24, 0.68, 0), (0.19, 0.82, 0), (0.12, 0.98, 0)], 0.062, "kosc", sides=6, n=6, power=0.7),
                band(0.05, 0, 0.05, "srebro", sides=7).turn(z=6).move(0.267, 0.52, 0))
    curl = horn([(0.1, 2.52, 0), (0.36, 2.55, 0), (0.42, 2.78, 0), (0.26, 2.84, 0), (0.24, 2.72, 0)], 0.042, "srebro", sides=5, n=10, power=0.4)
    return join(
        sweep(line((0, -0.58, 0), (0, 0.58, 0), 3), 0.1, "drewno", sides=10), trunk(up, 0.1, 150), trunk(dn, 0.095, 150),
        twine(up, 0.095, 2.2, 0.036), twine(dn, 0.09, 1.4, 0.034, start=90), twine(up, 0.09, 2.2, 0.022, "srebro", start=180),
        *[band(0.105, y, 0.09, "ryte") for y in (0.6, -0.6)], band(0.13, 1.72, 0.1, "ryte"),
        turned([(0.09, 0.05), (0.14, 0), (0.12, -0.08), (0.1, -0.16), (0.05, -0.24), (0.06, -0.28), (0, -0.4)], "ryte", at=(0, -1.72, 0), sides=8), crown_collar(0.1, -1.64, 0.07),
        turned([(0.1, 0), (0.16, 0.06), (0.12, 0.14), (0.17, 0.24), (0.1, 0.34)], "ryte", at=(0, 2.3, 0), sides=9),
        ball(0.15, "kora", at=(0, 2.62, 0), sides=9, rings=6),
        # five fingers opening round nothing but mist
        join(*[tine.copy(twin=i > 0).scale(1, k, 1).move(0, 2.44, 0).turn(y=72 * i + 10) for i, k in enumerate((1.0, 0.82, 0.95, 0.86, 1.04))]),
        ring(curl, 3, start=45), leaf(0.4, 0.12, 0.03, "kosc").move(0, 2.72, 0),
        moss(2.48, 0.2, 7, 0.36, fat=0.046), moss(1.68, 0.12, 5, 0.32, 30), moss(0.98, 0.1, 4, 0.3, 50), pads([(0.1, 2.05, 0.06), (0.06, 1.3, 0.1), (-0.08, -1.2, 0.06)], 0.065),
    )


@shared
def jaw():
    """A hanging jaw bone with teeth, open to +Z on both sides alike."""
    o = poly([(0, 0), (0.1, 0.02), (0.12, -0.16), (0.2, -0.32), (0.38, -0.42), (0.46, -0.36), (0.5, -0.42), (0.42, -0.54), (0.22, -0.48), (0.05, -0.34), (-0.04, -0.14)])
    t = turned([(0.022, -0.02), (0.018, 0.03), (0, 0.075)], "kosc", sides=4, e=0.8)
    return join(plate(o, 0.05, "kosc", bevel=0.035), copies(t, [dict(turn=(0, 0, a), move=(x, y, 0)) for x, y, a in ((0.15, -0.21, -70), (0.19, -0.29, -55), (0.26, -0.34, -30), (0.33, -0.385, -18), (0.4, -0.38, -5))]))


def runestaff():
    k = curve([(0, 2.3, 0), (-0.06, 2.6, 0.02), (0.0, 2.9, 0), (0.22, 3.08, 0), (0.46, 3.0, 0)], 13)
    rootlets = [((0.05, -1.75, 0.02), (0.17, -1.95, 0.05), (0.14, -2.16, 0.04)), ((-0.05, -1.75, 0.03), (-0.16, -1.92, 0.06), (-0.24, -2.1, 0.02)), ((0, -1.75, -0.05), (0.03, -1.96, -0.15), (-0.03, -2.2, -0.1)),
                ((0, -1.72, 0.05), (0.02, -1.95, 0.14), (0.08, -2.24, 0.09))]
    return join(
        # a silvered shaft, roots coiled on it in knots
        sweep(line((0, -1.8, 0), (0, -0.52, 0), 3), 0.082, "ryte", sides=9), sweep(line((0, 0.52, 0), (0, 2.35, 0), 4), 0.082, "ryte", sides=9), sweep(line((0, -0.55, 0), (0, 0.55, 0), 3), 0.098, "drewno", sides=10),
        *[vine(y, y + h, 0.084, t, 0.046, start=s, seed=i) for i, (y, h, t, s) in enumerate(((-1.75, 0.7, 1.4, 0), (-1.0, 0.44, 1.2, 60), (0.56, 0.4, 1.3, 0), (1.05, 0.42, 1.3, 140), (1.6, 0.44, 1.3, 60), (2.05, 0.42, 1.2, 0)))],
        *[root(p, 0.055, 0.3, n=5, sides=5, seed=i) for i, p in enumerate(rootlets)], ball(0.12, "kora", at=(0, -1.76, 0), sides=8, rings=5),
        moss(-1.62, 0.11, 5, 0.24), moss(0.62, 0.11, 4, 0.34, 20), moss(1.12, 0.11, 4, 0.32, 60), moss(1.68, 0.11, 4, 0.36, 0), moss(2.14, 0.11, 5, 0.34, 40), pads([(0.09, 1.4, 0.05), (0.09, 1.96, 0.04), (0.06, 2.42, 0.09), (0.05, -1.3, 0.09)], 0.06),
        # the crook: roots bent over like a beast's neck
        trunk(k, lambda t: 0.1 + 0.03 * t, 160), twine(k, 0.1, 1.4, 0.042), twine(k, 0.1, 1.4, 0.036, start=180),
        root([(0.02, 2.5, 0.06), (0.25, 2.62, 0.09), (0.3, 2.85, 0.05), (0.12, 2.98, 0.04)], 0.05, 0.6, n=8, sides=5, seed=8),
        # its head: a silver brow over a pearl
        ball(0.2, "ryte", at=(0.47, 2.99, 0), sides=11, rings=7).scale(1, 1, 0.85), torus(0.2, 0.028, "srebro", axis="x", n=12, sides=5).move(0.42, 3.0, 0),
        copies(join(turned([(0.075, -0.02), (0.078, 0.02), (0.055, 0.035)], "srebro", sides=9), ball(0.055, "blask", sides=8, rings=5)), [lambda c: c.turn(x=90).move(0.52, 3.02, 0.16), lambda c: c.turn(x=-90).move(0.52, 3.02, -0.16)]),
        # antlers of root
        *[c for z in (1, -1) for c in (horn([(0.36, 3.08, 0.07 * z), (0.3, 3.32, 0.18 * z), (0.1, 3.46, 0.22 * z), (-0.12, 3.38, 0.2 * z)], 0.062, "korzen", sides=6, n=8),
                                       horn([(0.28, 3.32, 0.18 * z), (0.34, 3.48, 0.22 * z), (0.3, 3.6, 0.22 * z)], 0.036, "korzen", sides=5, n=5),
                                       horn([(0.5, 3.1, 0.05 * z), (0.64, 3.26, 0.13 * z), (0.62, 3.46, 0.14 * z), (0.52, 3.55, 0.12 * z)], 0.05, "korzen", sides=5, n=7))],
        # the jaw hangs under it
        jaw().scale(1.2, 1.2, 1.5).turn(z=-4).move(0.34, 2.86, 0),
        tufts([(v3(x, 2.92, z), v3(0.1, -1, z)) for x, z in ((0.58, 0.07), (0.6, -0.06), (0.3, 0.1), (0.28, -0.1), (0.1, 0.1))], "mech", length=0.36, r=0.044),
    )


def sun(R, r, n, l, w, wave=0.2, short=0.62, t=0.035):
    """A ring of the sun in the XY plane with n wavy rays, every other one shorter."""
    a = plate(flame(l, w, wave), t, "slonce", bevel=w * 0.8)
    b = plate(flame(l * short, w * 0.8, -wave), t, "slonce", bevel=w * 0.7)
    return join(torus(R, r, "slonce", axis="z", n=24, sides=6), torus(R - r * 0.6, r * 0.45, "ryte", axis="z", n=20, sides=5).scale(1, 1, 2.2), ring(a.move(0, R + r * 0.4, 0), n, axis="z"),
                ring(b.move(0, R + r * 0.4, 0), n, axis="z", start=180 / n))


def holystaff():
    y = 3.12
    burst = join(plate(star(8, 0.21, 0.09), 0.05, "slonce", bevel=0.08), plate(star(8, 0.14, 0.07, 22.5), 0.07, "slonce", bevel=0.05), ball(0.085, "perla", sides=10, rings=6).scale(1, 1, 1.25))
    cap = join(plate(poly([(-0.05, -0.18), (0.05, -0.18), (0.035, 0.0), (-0.035, 0.0)]), 0.03, "slonce", bevel=0.012))
    lamp = join(turned([(0, 0.1), (0.05, 0.08), (0.07, 0.04), (0.045, 0.02)], "srebro", sides=7), turned([(0.05, 0.03), (0.062, -0.1), (0.045, -0.2)], "kosc", sides=7),
                turned([(0.05, -0.19), (0.062, -0.22), (0.02, -0.27), (0, -0.33)], "srebro", sides=7))
    return join(
        haft(-1.72, 2.5, 0.092, hold=(-0.55, 0.55), seg=0.2, twist=90),
        wind(0.62, 2.1, 0.098, 2.4, 0.05), wind(-1.5, -0.62, 0.098, 1.5, 0.05), vine(0.62, 2.2, 0.092, 2.1, 0.034, start=180, seed=2), vine(-1.5, -0.6, 0.092, 1.2, 0.032, start=160),
        *[band(0.1, q, 0.08, "srebro") for q in (0.58, -0.58)],
        turned([(0.09, 0.1), (0.14, 0.06), (0.13, -0.02), (0.15, -0.08), (0.13, -0.22), (0.07, -0.3), (0.045, -0.4), (0, -0.66)], "srebro", at=(0, -1.5, 0), sides=9), band(0.13, -1.52, 0.06, "slonce"),
        turned([(0.09, 0), (0.15, 0.05), (0.12, 0.12), (0.115, 0.26), (0.15, 0.32), (0.12, 0.4), (0.08, 0.56), (0.05, 0.62)], "srebro", at=(0, 2.18, 0), sides=9), band(0.12, 2.36, 0.06, "slonce"),
        # the sun looks forwards (+X)
        join(sun(0.35, 0.05, 8, 0.38, 0.066), burst, *[cap.copy(twin=False).turn(z=180).move(0, -0.33, 0)], ring(plate(box(-0.014, 0.12, 0.014, 0.33), 0.016, "srebro", bevel=0), 4, axis="z", start=45)).turn(y=90).move(0, y, 0),
        *[root([(0, 2.4, 0.1 * z), (0.05, 2.62, 0.2 * z), (0.0, 2.8, 0.3 * z), (0, 3.0, 0.36 * z)], 0.045, 0.4, n=7, sides=5) for z in (1, -1)],
        # a lantern of bone on a cord, on the side
        sweep(curve([(0, 2.42, 0.08), (0.02, 2.46, 0.2), (0.02, 2.4, 0.27)], 6), 0.026, "korzen", sides=5), strand([(0.02, 2.41, 0.26), (0.02, 2.06, 0.26)], 0.013, "ciecwa"), lamp.move(0.02, 1.97, 0.26),
        moss(2.5, 0.12, 5, 0.26, 20), pads([(0.07, 1.3, 0.08), (0.05, 2.02, 0.09), (0.08, -1.0, 0.05)], 0.055),
    )


# ------------------------------------------------------------------------------------------------ bows: the string at -X

SHORT = curve([(0, 0.28, 0), (0.12, 0.5, 0), (0.17, 0.74, 0), (0.02, 1.02, 0), (-0.27, 1.2, 0), (-0.44, 1.42, 0), (-0.38, 1.6, 0)], 15)
BOW = curve([(0, 0.28, 0), (0.09, 0.62, 0), (0.05, 1.0, 0), (-0.09, 1.35, 0), (-0.3, 1.62, 0), (-0.6, 1.76, 0)], 15)
LONG = curve([(0, 0.28, 0), (0.07, 0.7, 0), (0.04, 1.2, 0), (-0.12, 1.7, 0), (-0.36, 2.1, 0), (-0.5, 2.36, 0)], 16)


def shortbow():
    """The silver-cored serpent: a double curve with knots of root and fangs of bone."""
    r = lambda t: 0.098 - 0.042 * t
    knot = SHORT[6]
    one = join(
        sweep(SHORT, r, "drewno", sides=8, flat=0.75, up=(0, 0, 1)),
        *[twine(SHORT[1:], lambda t: 0.07 - 0.03 * t, 0, 0.026, "stal", start=s, sides=5) for s in (90, -90)],
        sweep([p + v3(0.03, 0, 0) for p in SHORT[1:14]], lambda t: 0.082 - 0.036 * t, "ryte", sides=6, flat=0.6, up=(0, 0, 1)),
        *[torus(0.095, 0.032, "korzen", axis="y", n=10, sides=5).turn(x=x, z=z).move(*knot) for x, z in ((14, 25), (-20, 60), (8, 95))],
        root([(0.13, 0.62, 0.04), (0.28, 0.76, 0.04), (0.2, 0.98, 0.0), (0.24, 1.1, 0)], 0.04, 0.35, n=8, sides=5), thorn(0.18, 0.035).turn(z=-50).move(0.06, 0.98, 0),
        horn([(-0.44, 1.4, 0), (-0.42, 1.52, 0), (-0.33, 1.66, 0), (-0.18, 1.74, 0)], 0.075, "kosc", sides=7, n=7, power=0.5), band(0.05, 0, 0.06, "korzen", sides=8).turn(z=8).move(-0.44, 1.42, 0),
        band(0.1, 0.31, 0.07, "ryte"), torus(0.1, 0.026, "korzen", at=(0.012, 0.38, 0), n=10, sides=5).turn(z=0), torus(0.096, 0.024, "korzen", at=(0.045, 0.43, 0), n=10, sides=5),
        tufts([(knot + v3(0.06 * math.cos(a), 0, 0.08 * math.sin(a)), v3(0.3, -0.8, math.sin(a) * 0.4)) for a in (0, 1.6, 3.1, 4.7)], "mech", length=0.17, r=0.05),
    )
    return join(grip(-0.32, 0.32, 0.102), mirror(one, "y"), strand([(-0.46, -1.42, 0), (-0.46, 1.42, 0)], 0.011, "ciecwa"))


def bow():
    """The great braid: three strands in a deep C, ending in long silver blades; a bone charm under the hand."""
    off = lambda t: 0.075 - 0.03 * t
    one = join(
        sweep(BOW, lambda t: 0.06 - 0.02 * t, "mrok", sides=6),
        twine(BOW, off, 1.9, 0.06, a=0.8, b=0.6), twine(BOW, off, 1.9, 0.055, start=120, a=0.8, b=0.6), twine(BOW, lambda t: off(t) + 0.012, 1.9, 0.034, "srebro", start=240, a=0.8, b=0.8),
        horn([(-0.44, 1.7, 0), (-0.6, 1.76, 0), (-0.76, 1.9, 0), (-0.82, 2.14, 0)], 0.085, "stal", sides=6, n=8, power=0.55, flat=0.6, up=(0, 0, 1)),
        horn([(-0.5, 1.74, 0), (-0.36, 1.85, 0), (-0.28, 1.98, 0)], 0.05, "srebro", sides=5, n=5), horn([(-0.62, 1.74, 0), (-0.72, 1.7, 0), (-0.78, 1.62, 0)], 0.035, "srebro", sides=5, n=4),
        band(0.1, 0.34, 0.09, "ryte"), band(0.1, 0.42, 0.05, "srebro"), thorn(0.17, 0.034).turn(z=-60).move(0.12, 0.9, 0), thorn(0.14, 0.03).turn(z=-40).move(0.0, 1.3, 0),
        tufts([(BOW[i] + v3(0.02, 0, z), v3(0.5, -0.8, z * 4)) for i, z in ((5, 0.06), (5, -0.06), (9, 0.05), (9, -0.05))], "mech", length=0.22, r=0.05),
        pads([BOW[3] + v3(0.05, 0, 0.07), BOW[7] + v3(0.03, 0, -0.06), BOW[11] + v3(0.02, 0, 0.05)], 0.05),
    )
    return join(grip(-0.32, 0.32, 0.1), mirror(one, "y"), strand([(-0.74, -1.84, 0), (-0.74, 1.84, 0)], 0.011, "ciecwa"), strand([(0.09, -0.42, 0), (0.19, -0.44, 0), (0.25, -0.48, 0)], 0.014, "ciecwa"), charm((0.25, -0.47, 0.0), 0.09))


def longbow():
    """A slender branch, jointed with silver, a raven's skull at each end."""
    r = lambda t: 0.094 - 0.038 * t

    def on(i, m):
        d = LONG[min(len(LONG) - 1, i + 1)] - LONG[max(0, i - 1)]
        return m.turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*LONG[i])
    joints = [on(i, band(r(i / 15) * 1.06, 0, 0.09, "srebro", sides=9, thick=0.018)) for i in (4, 8, 12)]
    one = join(
        trunk(LONG, r, 190), twine(LONG[:9], 0.08, 1.3, 0.03), twine(LONG[8:], 0.055, 1.2, 0.024, start=90), *joints,
        beak_().scale(0.8, 0.85, 0.8).turn(z=8).move(-0.5, 2.36, 0), band(0.05, 0, 0.07, "srebro", sides=8).turn(z=25).move(-0.49, 2.33, 0),
        band(0.095, 0.34, 0.1, "ryte"), on(2, thorn(0.16, 0.03).turn(z=-50).move(0.07, 0, 0)), on(10, thorn(0.15, 0.026).turn(z=-45).move(0.05, 0, 0)),
        tufts([(LONG[i] + v3(0.0, 0, z), v3(0.4, -0.9, z * 5)) for i, z in ((5, 0.05), (5, -0.05), (10, 0.05), (10, -0.04))], "mech", length=0.24, r=0.045),
        pads([LONG[3] + v3(0.06, 0, 0.05), LONG[7] + v3(0.04, 0, -0.05)], 0.048),
    )
    return join(grip(-0.32, 0.32, 0.1), mirror(one, "y"), strand([(-0.53, -2.36, 0), (-0.53, 2.36, 0)], 0.011, "ciecwa"))


# ------------------------------------------------------------------------------------------------ crossbows: +Y forwards, +X up

def rail(y0, y1, x0=0.07, x1=0.15, w=0.075):
    """Two silver rails with a dark groove between."""
    return join(plate(poly([(x0, y0), (x1, y0 + 0.03), (x1, y1), (x0, y1)]), w, "ryte", bevel=0.012, sharp=False, rim=w * 0.85),
                copies(plate(poly([(x1 - 0.02, y0 + 0.02), (x1 + 0.035, y0 + 0.05), (x1 + 0.035, y1 + 0.02), (x1 - 0.02, y1 + 0.02)]), 0.016, "stal", bevel=0.006, sharp=False, rim=0.012), [dict(move=(0, 0, s * (w - 0.018))) for s in (1, -1)]))


def crossbow():
    """A stock woven of living roots, a silver crescent for the prod."""
    butt = curve([(-0.01, -0.22, 0), (-0.04, -0.36, 0), (-0.1, -0.52, 0), (-0.14, -0.66, 0)], 6)
    fore = curve([(-0.02, 0.26, 0), (-0.05, 0.6, 0), (-0.04, 1.0, 0), (-0.01, 1.42, 0)], 9)
    # crescent in the YZ plane: X of the polygon becomes -Z
    c = crescent(1.16, 0.25, 32, 148, n=15)
    prod = join(plate(c, 0.045, "ryte", bevel=0.07, edge="stal"),
                mirror(horn([(0.93, 0.66, 0), (1.0, 0.56, 0), (1.05, 0.42, 0)], 0.055, "srebro", sides=6, n=5, power=0.5)),
                mirror(band(0.04, 0, 0.06, "srebro", sides=7).turn(z=35).move(0.95, 0.63, 0))).turn(y=90).move(0.05, 0.3, 0)
    return join(
        sweep(line((-0.01, -0.26, 0), (-0.01, 0.3, 0), 3), 0.105, "drewno", sides=10),
        sweep(butt, lambda t: 0.1 + 0.12 * t, "kora", sides=9, flat=0.68, up=(0, 0, 1)), sweep(fore, lambda t: 0.115 - 0.01 * t, "kora", sides=8, flat=0.85, up=(0, 0, 1)),
        *[sweep([v3(p[0], p[1], p[2] * 0.72) for p in around(butt, lambda t: 0.105 + 0.11 * t, k, s)], ends(0.042, 0.6, 1), "korzen", sides=5) for s, k in ((20, 0.6), (110, 0.6), (200, 0.6), (290, 0.6), (65, -0.6), (245, -0.6))],
        *[twine(fore, 0.116, t, 0.042, start=s, a=0.7, b=0.7) for s, t in ((60, 1.1), (180, 1.1), (300, 1.1), (100, -1.0), (240, -1.0))],
        # the silver shoe of the butt
        plate(poly([(-0.44, -0.08), (0.08, -0.19), (0.13, 0), (0.08, 0.19), (-0.44, 0.08)]), 0.055, "ryte", bevel=0.03, sharp=False, rim=0.03, edge="srebro").turn(x=90).turn(z=-12).move(-0.0, -0.68, 0),
        horn([(0.1, -0.68, 0), (0.1, -0.5, 0), (0.05, -0.34, 0)], 0.04, "srebro", sides=5, n=5), horn([(-0.4, -0.61, 0), (-0.26, -0.45, 0), (-0.14, -0.33, 0)], 0.04, "srebro", sides=5, n=5),
        rail(0.36, 1.46), plate(poly([(0.03, 0.28), (0.15, 0.3), (0.22, 0.4), (0.13, 0.48), (0.03, 0.48)]), 0.09, "srebro", bevel=0.025, sharp=False, rim=0.07),
        prod, plate(poly([(-0.12, 1.22), (0.12, 1.22), (0.15, 1.36), (0.1, 1.52), (-0.08, 1.52), (-0.16, 1.4)]), 0.12, "ryte", bevel=0.03, sharp=False, rim=0.09),
        copies(thorn(0.2, 0.04, "srebro").turn(z=20), [dict(move=(0.05, 1.46, s * 0.08)) for s in (1, -1)]),
        strand([(0.07, 0.94, 0.97), (0.19, 0.92, 0.0), (0.07, 0.94, -0.97)], 0.014, "ciecwa"),
        # a hooked bone for a trigger
        horn([(-0.1, 0.52, 0), (-0.24, 0.5, 0), (-0.32, 0.38, 0), (-0.27, 0.27, 0)], 0.04, "kosc", sides=6, n=7, power=0.4),
        moss(1.05, 0.09, 4, 0.2, 100, 200), pads([(0.02, 0.62, 0.11), (-0.02, 0.9, -0.11), (0.04, -0.5, 0.12), (-0.2, -0.56, 0.1)], 0.06),
    )


def heavycrossbow():
    """A hollowed trunk banded with silver, a wooden prod with claws, a windlass with a bone crank."""
    P = [(0.02, 1.22, 1.18), (0.04, 1.5, 0.78), (0.04, 1.63, 0.3), (0.04, 1.64, 0), (0.04, 1.63, -0.3), (0.04, 1.5, -0.78), (0.02, 1.22, -1.18)]
    Q = curve(P, 19)
    prod = sweep(Q, lambda t: 0.115 - 0.12 * abs(t - 0.5), "kora", sides=8, flat=0.75, up=(1, 0, 0))

    def on(i, m):
        d = Q[i + 1] - Q[i - 1]
        return m.point(d, Q[i], up=(1, 0, 0))
    stock = poly([(0.07, 1.6), (-0.1, 1.6), (-0.17, 1.2), (-0.17, 0.5), (-0.11, 0.3), (-0.11, -0.24), (-0.2, -0.42), (-0.4, -0.78), (0.05, -0.86), (0.08, -0.4), (0.07, -0.24)])
    crank = join(sweep([v3(0, 0, 0.1), v3(0, 0, 0.3), v3(-0.02, -0.02, 0.33), v3(-0.24, -0.16, 0.34), v3(-0.26, -0.17, 0.37), v3(-0.26, -0.17, 0.4)], 0.028, "stal", sides=6),
                 sweep(line((-0.26, -0.17, 0.38), (-0.26, -0.17, 0.6), 2), 0.036, "kosc", sides=7), copies(ball(0.05, "kosc", sides=7, rings=4), [dict(move=(-0.26 + s * 0.028, -0.17 + s * 0.018, 0.61)) for s in (1, -1)]))
    return join(
        plate(stock, 0.13, "kora", bevel=0.05, sharp=False, rim=0.07), sweep(line((-0.02, -0.26, 0), (-0.02, 0.28, 0), 3), 0.118, "skora", sides=10),
        # silver bands and shoe
        *[plate(poly([(-0.02 - q, -0.04), (-0.02 + q, -0.04), (-0.02 + q, 0.04), (-0.02 - q, 0.04)]), z, "srebro", bevel=0.02, sharp=False, rim=z - 0.02).turn(z=a).move(x, y, 0) for x, y, q, z, a in
          ((-0.07, -0.44, 0.17, 0.145, 14), (-0.03, 0.84, 0.14, 0.145, 0), (-0.02, 1.24, 0.13, 0.14, 0))],
        plate(poly([(-0.44, -0.88), (0.07, -0.92), (0.09, -0.74), (-0.37, -0.68)]), 0.155, "ryte", bevel=0.03, sharp=False, rim=0.125, edge="srebro"),
        # roots on the flanks
        *[root([(-0.13, 1.2, z * 0.12), (-0.02, 0.98, z * 0.14), (-0.13, 0.72, z * 0.14), (-0.04, 0.42, z * 0.12)], 0.04, 0.5, n=9, sides=5, seed=5) for z in (1, -1)],
        *[root([(0.0, -0.4, z * 0.1), (-0.12, -0.52, z * 0.13), (-0.08, -0.64, z * 0.13), (-0.24, -0.74, z * 0.12)], 0.04, 0.6, n=7, sides=5, seed=6) for z in (1, -1)],
        rail(0.36, 1.72, 0.05, 0.13, 0.085),
        prod, on(6, band(0.1, 0, 0.12, "srebro", sides=8, flat=0.8)), on(12, band(0.1, 0, 0.12, "srebro", sides=8, flat=0.8)), on(2, band(0.075, 0, 0.09, "srebro", sides=8)), on(16, band(0.075, 0, 0.09, "srebro", sides=8)),
        mirror(join(horn([(0.02, 1.28, 1.12), (0.02, 1.16, 1.24), (0.03, 1.1, 1.36), (0.04, 1.14, 1.48)], 0.07, "srebro", sides=6, n=7, power=0.5), horn([(0.02, 1.2, 1.18), (0.02, 1.06, 1.18), (0.02, 0.96, 1.22)], 0.04, "srebro", sides=5, n=4)), "z"),
        plate(poly([(-0.16, 1.46), (0.13, 1.46), (0.17, 1.58), (0.12, 1.8), (-0.1, 1.8), (-0.2, 1.64)]), 0.15, "ryte", bevel=0.035, sharp=False, rim=0.11, edge="srebro"),
        copies(thorn(0.22, 0.05, "srebro").turn(z=16), [dict(move=(0.06, 1.74, s * 0.1)) for s in (1, -1)]),
        strand([(0.05, 1.18, 1.18), (0.19, 1.14, 0.0), (0.05, 1.18, -1.18)], 0.017, "ciecwa"),
        # the windlass
        plate(poly([(0.0, 0.34), (0.2, 0.36), (0.26, 0.46), (0.26, 0.6), (0.18, 0.72), (0.0, 0.72)]), 0.035, "ryte", bevel=0.02, sharp=False, rim=0.025).move(0, 0, 0.125),
        plate(poly([(0.0, 0.34), (0.2, 0.36), (0.26, 0.46), (0.26, 0.6), (0.18, 0.72), (0.0, 0.72)]), 0.035, "ryte", bevel=0.02, sharp=False, rim=0.025).move(0, 0, -0.125),
        turned([(0.1, -0.13), (0.075, -0.09), (0.075, 0.09), (0.1, 0.13)], "drewno", axis=(0, 0, 1), at=(0.2, 0.53, 0), sides=10),
        turned([(0.1, -0.02), (0.11, 0.0), (0.05, 0.045), (0, 0.06)], "srebro", axis=(0, 0, -1), at=(0.2, 0.53, -0.16), sides=8), turned([(0.1, -0.02), (0.11, 0.0), (0.05, 0.045), (0, 0.06)], "srebro", axis=(0, 0, 1), at=(0.2, 0.53, 0.16), sides=8),
        crank.move(0.2, 0.53, 0.06),
        # a guard of root under the hand, a bone trigger
        sweep(curve([(-0.15, 0.62, 0), (-0.32, 0.55, 0), (-0.34, 0.38, 0), (-0.14, 0.3, 0)], 9), 0.024, "srebro", sides=5), horn([(-0.14, 0.5, 0), (-0.24, 0.47, 0), (-0.27, 0.4, 0)], 0.03, "kosc", sides=5, n=5),
        tufts([(v3(-0.14, y, z * 0.11), v3(-0.6, -0.8, z * 0.2)) for y in (1.05, 0.75, -0.5) for z in (1, -1)], "mech", length=0.2, r=0.044), pads([(0.04, 1.34, 0.13), (0.05, -0.55, 0.12), (-0.28, -0.6, -0.12), (0.0, 0.98, -0.13)], 0.06),
    )


# ------------------------------------------------------------------------------------------------ off-hands

HEATER = [(0, 1.13), (0.16, 0.98), (0.46, 0.88), (0.84, 0.92), (0.82, 0.62), (0.79, 0.3), (0.74, 0.0), (0.63, -0.34), (0.46, -0.66), (0.24, -0.93), (0, -1.13)]


def shield():
    """A heater of bark in a silver frame, roots grown over it, a boss of bone."""
    o = poly(HEATER + [(-x, y) for x, y in HEATER[-2:0:-1]])
    inner = o.buffer(-0.135, join_style=2)
    bark = []
    cuts = [-0.9, -0.42, -0.13, 0.17, 0.47, 0.9]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        s = poly([(a + 0.006, -1.3), (b - 0.006 + 0.05, -1.3), (b - 0.006 - 0.03, 1.3), (a + 0.006 - (0.03 if i else 0), 1.3)]).intersection(o.buffer(-0.06, join_style=2))
        bark.append(plate(s, 0.05 + 0.008 * (i % 2), "kora", bevel=0.018, sharp=False, rim=0.03))
    veins = [
        ([(0.62, 0.78), (0.42, 0.62), (0.46, 0.38), (0.24, 0.3), (0.34, 0.08), (0.52, -0.02)], 0.052), ([(0.45, 0.4), (0.58, 0.3), (0.6, 0.08)], 0.036), ([(0.05, 0.92), (0.2, 0.74), (0.42, 0.62)], 0.034),
        ([(-0.6, 0.8), (-0.42, 0.56), (-0.54, 0.3), (-0.34, 0.1), (-0.5, -0.12), (-0.38, -0.34)], 0.045), ([(-0.42, 0.56), (-0.24, 0.66), (-0.12, 0.88)], 0.032),
        ([(0.02, -0.92), (0.16, -0.68), (0.02, -0.5), (0.22, -0.36), (0.3, -0.18)], 0.052), ([(0.16, -0.68), (0.34, -0.56), (0.42, -0.38)], 0.034), ([(0.04, -0.52), (-0.18, -0.46), (-0.28, -0.6)], 0.036)]
    rv = [(0.25, 0.86), (0.6, 0.83), (0.75, 0.55), (0.715, 0.18), (0.64, -0.15), (0.5, -0.45), (0.3, -0.72)]
    # a point of the frame's own metal at the four places the icon has them
    spear_ = poly([(0, 0.34), (0.055, 0.13), (0.1, 0.07), (0.055, 0.0), (-0.055, 0.0), (-0.1, 0.07), (-0.055, 0.13)])
    face = join(
        *bark, *[root([(x, y, 0.055) for x, y in p], r, 0.4, n=3 * len(p) - 3, sides=5, flat=0.8, up=(0, 0, 1), seed=i) for i, (p, r) in enumerate(veins)],
        plate(o.difference(inner), 0.105, "ryte", bevel=0.032, sharp=False, rim=0.07, edge="srebro"),
        mirror(copies(turned([(0.032, 0), (0.026, 0.02), (0, 0.035)], "stal", sides=6).turn(x=90), [dict(move=(x, y, 0.1)) for x, y in rv])),
        # the keel at the crown and at the foot
        plate(poly([(0, 1.16), (0.13, 1.0), (0.08, 0.92), (0, 0.66), (-0.08, 0.92), (-0.13, 1.0)]), 0.14, "srebro", bevel=0.06), plate(poly([(0, -1.16), (0.17, -0.95), (0.08, -0.88), (0, -0.7), (-0.08, -0.88), (-0.17, -0.95)]), 0.14, "srebro", bevel=0.06),
        ring(plate(spear_, 0.045, "srebro", bevel=0.045).move(0, 0.2, 0.07), 4, axis="z"),
        turned([(0.27, 0), (0.26, 0.09), (0.215, 0.13), (0.19, 0.12)], "ryte", sides=18).turn(x=90).move(0, 0, 0.03), torus(0.235, 0.022, "srebro", axis="z", n=18, sides=5).move(0, 0, 0.15),
        ball(0.2, "kosc", sides=14, rings=8).scale(1, 1, 0.85).move(0, 0, 0.13),
        tufts([(v3(x, y, 0.08), v3(dx, -1, 0.25)) for x, y, dx in ((-0.6, 0.76, 0.2), (-0.5, 0.8, 0), (-0.68, 0.66, 0.1), (0.2, 0.84, 0), (0.5, 0.78, -0.1), (0.67, 0.3, -0.2), (-0.67, 0.12, 0.2), (0.48, -0.5, -0.5), (-0.4, -0.62, 0.6), (-0.5, -0.48, 0.5),
                                                             (0.14, -0.22, 0), (-0.12, -0.23, 0), (0.12, -0.8, -0.2))], "mech", length=0.22, r=0.07),
        copies(pad(0.075).scale(1, 1, 0.55), [dict(move=(x, y, 0.07)) for x, y in ((-0.63, 0.74), (0.24, 0.8), (0.66, 0.4), (-0.66, 0.2), (-0.44, -0.56), (0.5, -0.42), (0.1, -0.86))]),
    )
    # the back is flat
    return face.warp(lambda V: np.stack([V[:, 0], V[:, 1], np.maximum(V[:, 2], -0.06)], 1)).turn(y=90)


def quiver():
    r = lambda t: 0.27 + 0.045 * t
    R = lambda y: 0.27 + 0.045 * (y + 1.2) / 1.9
    fl = 0.8
    body = sweep(line((0, -1.2, 0), (0, 0.7, 0), 9), r, "kora", section=[(q * math.cos(TAU * i / 14), q * math.sin(TAU * i / 14)) for i, q in enumerate((1.0, 0.94) * 7)], twist=50, caps=(True, False))
    seat = [(0.0, 0.0, 0.62), (0.15, 0.1, 0.5), (-0.15, 0.08, 0.56), (0.13, -0.13, 0.58), (-0.13, -0.12, 0.5), (0.0, 0.2, 0.47), (0.02, -0.22, 0.52), (0.2, -0.02, 0.44), (-0.22, -0.01, 0.42)]
    arrow = join(sweep(line((0, 0.3, 0), (0, 1.12, 0), 2), 0.018, "drewno", sides=5), ring(plate(poly([(0.0, 0.72), (0.06, 0.8), (0.075, 1.0), (0.0, 1.1)]), 0.008, "lotka", bevel=0), 3),
                 turned([(0.02, 0), (0.034, 0.03), (0, 0.13)], "srebro", at=(0, 1.1, 0), sides=5))
    toggle = join(sweep(line((-0.12, 0, 0), (0.12, 0, 0), 3), [0.034, 0.026, 0.034], "kosc", sides=6), copies(ball(0.043, "kosc", sides=6, rings=4), [dict(move=(x * 0.13, y * 0.027, 0)) for x in (1, -1) for y in (1, -1)]))
    m = join(
        body, plate(disc(0.29, 14), 0.01, "mrok", bevel=0).turn(x=90).move(0, 0.62, 0),
        turned([(0.3, -0.02), (0.345, 0.0), (0.33, 0.04), (0.335, 0.2), (0.36, 0.23), (0.345, 0.27), (0.3, 0.27), (0.29, 0.1)], "ryte", at=(0, 0.48, 0), sides=16), torus(0.35, 0.02, "srebro", at=(0, 0.74, 0), n=16, sides=5), torus(0.342, 0.018, "srebro", at=(0, 0.49, 0), n=16, sides=5),
        turned([(0, -0.08), (0.2, -0.07), (0.3, 0.0), (0.29, 0.14), (0.305, 0.17), (0.27, 0.19)], "ryte", at=(0, -1.2, 0), sides=16), torus(0.3, 0.02, "srebro", at=(0, -1.03, 0), n=16, sides=5),
        wind(-1.0, -0.05, lambda y: R(y) + 0.012, 0.62, 0.065, start=60, h=0.03), wind(-0.62, 0.46, lambda y: R(y) + 0.012, -0.6, 0.06, start=140, h=0.022),
        *[root([(R(a_) * math.cos(q), a_, R(a_) * math.sin(q)), (R(m_) * math.cos(q + 0.4), m_, R(m_) * math.sin(q + 0.4)), (R(b_) * math.cos(q + 0.15), b_, R(b_) * math.sin(q + 0.15)), (R(c_) * math.cos(q + 0.7), c_, R(c_) * math.sin(q + 0.7))], 0.05, 0.5, n=8, sides=5, seed=i)
          for i, (q, a_, m_, b_, c_) in enumerate(((0.9, -1.0, -0.6, -0.2, 0.4), (2.3, -1.0, -0.5, 0.0, 0.42), (3.7, 0.4, 0.0, -0.5, -1.0), (5.0, -1.0, -0.6, -0.1, 0.4), (0.1, 0.42, 0.0, -0.4, -0.95)))],
        copies(arrow, [dict(turn=(z * 14, 0, -x * 18), move=(x * 0.85, h - 0.58, z * 0.85)) for x, z, h in seat]),
        tufts([(v3(R(y) * math.cos(a), y, R(y) * math.sin(a)), v3(math.cos(a) * 0.15, -1, math.sin(a) * 0.15)) for i, y in enumerate((0.42, 0.42, 0.42, 0.42, 0.42, 0.0, -0.1, -0.05, -0.55, -0.6, -0.95, -0.95)) for a in [i * 1.37 + 0.4]], "mech", length=0.26, r=0.048),
    ).scale(fl, 1, 1)
    clasp = join(toggle.turn(z=8), *[strand([(x, 0, 0.0), (x * 1.6, -0.42, -0.02)], 0.012, "ciecwa") for x in (-0.03, 0.035)])
    return join(m, clasp.move(0, 0.3, 0.345))


def tome():
    W, H, D = 0.42, 0.53, 0.14
    cover = plate(box(-W, -H, W, H), 0.03, "kora", bevel=0.015, sharp=False, rim=0.02)
    corner = plate(poly([(W + 0.012, H + 0.012), (W - 0.27, H + 0.012), (W - 0.17, H - 0.06), (W - 0.14, H - 0.14), (W - 0.06, H - 0.18), (W + 0.012, H - 0.31)]), 0.03, "srebro", bevel=0.016, sharp=False, rim=0.012, edge="srebro")
    oz = lambda a, b, s=1.0: [(0, b), (a * 0.35, b * 0.55), (a * 0.42, b * 0.4), (a, 0), (a * 0.42, -b * 0.4), (a * 0.35, -b * 0.55), (0, -b), (-a * 0.35, -b * 0.55), (-a * 0.42, -b * 0.4), (-a, 0), (-a * 0.42, b * 0.4), (-a * 0.35, b * 0.55)]
    vein = lambda p, r, s: root([(x, y, 0.028) for x, y in p], r, 0.4, n=3 * len(p) - 3, sides=5, flat=0.75, up=(0, 0, 1), seed=s)
    corners = mirror(corner, "y")
    face = join(
        # the lozenge of silver lines
        plate(poly(oz(0.2, 0.36)).difference(poly(oz(0.155, 0.27))), 0.05, "srebro", bevel=0.014), plate(poly(oz(0.09, 0.17)), 0.05, "stal", bevel=0.03), ball(0.034, "perla", at=(0, 0, 0.04), sides=8, rings=5),
        vein([(-0.33, -0.5), (-0.27, -0.3), (-0.34, -0.1), (-0.24, 0.1), (-0.33, 0.3), (-0.2, 0.5)], 0.046, 1), vein([(-0.25, 0.1), (-0.14, 0.22), (-0.16, 0.38), (-0.02, 0.5)], 0.034, 2),
        vein([(-0.28, -0.28), (-0.14, -0.34), (-0.08, -0.46), (0.1, -0.5)], 0.038, 3), vein([(-0.32, 0.3), (-0.38, 0.4), (-0.36, 0.52)], 0.028, 4), vein([(0.1, 0.51), (0.18, 0.4), (0.3, 0.34), (0.34, 0.16)], 0.03, 5), vein([(0.12, -0.42), (0.24, -0.34), (0.22, -0.22), (0.33, -0.12)], 0.032, 6),
    ).move(0.04, 0, 0)
    hook = join(sweep(curve([(0.24, 0.06, 0), (0.18, 0.0, 0), (0.24, -0.06, 0), (0.36, -0.045, 0), (0.38, 0.0, 0), (0.36, 0.045, 0)], 14, closed=True)[:-1], 0.024, "kosc", sides=5, closed=True, up=(0, 0, 1)),
                horn([(0.36, 0, 0.01), (0.48, 0.0, 0.0), (0.51, 0, -0.1), (0.5, 0, -0.2)], 0.04, "kosc", sides=6, n=7, power=0.35), copies(thorn(0.11, 0.022, "kosc"), [dict(turn=(0, 0, -30), move=(0.34, 0.04, 0)), dict(turn=(0, 0, -150), move=(0.34, -0.04, 0))]))
    f = D + 0.03
    spine = D + 0.035
    return join(
        cover.move(0, 0, D), cover.copy().move(0, 0, -2 * D), plate(box(-W + 0.03, -H + 0.035, W - 0.04, H - 0.035), D - 0.03, "kartki", bevel=0),
        sweep(line((-W, -H - 0.005, 0), (-W, H + 0.005, 0), 5), spine, "drewno", sides=12),
        copies(turned([(spine * 0.95, -0.05), (spine + 0.022, -0.04), (spine + 0.03, 0), (spine + 0.022, 0.04), (spine * 0.95, 0.05)], "srebro", sides=12), [dict(move=(-W, y, 0)) for y in (-0.47, -0.16, 0.16, 0.47)]),
        copies(sweep(line((0, -0.1, 0), (0, 0.1, 0), 2), spine + 0.01, "ryte", sides=12, caps=(False, False)), [dict(move=(-W, y, 0)) for y in (-0.315, 0, 0.315)]),
        face.move(0, 0, f), corners.move(0, 0, f), corners.copy().move(0, 0, -2 * f),
        plate(poly(oz(0.2, 0.36)).difference(poly(oz(0.155, 0.27))), 0.04, "srebro", bevel=0.014).move(0.04, 0, -f),
        plate(box(W - 0.05, -0.075, W + 0.05, 0.075), D + 0.02, "skora", bevel=0.02, sharp=False, rim=D), hook.move(0, 0, f + 0.035),
        tufts([(v3(x, y, z), v3(dx, -1, 0.1)) for x, y, z, dx in ((-0.3, H, 0.1, -0.1), (-0.16, H - 0.01, f + 0.02, 0.1), (0.12, H - 0.01, f + 0.02, 0.1), (-0.2, -H + 0.02, f, 0), (0.05, -H + 0.02, f, 0.1), (0.2, -H + 0.03, f, 0), (0.42, -0.1, f, 0), (0.42, 0.28, f - 0.02, 0), (-0.1, -0.33, f + 0.03, 0.1))], "mech", length=0.13, r=0.045),
        copies(pad(0.045).scale(1.2, 1, 0.6), [dict(move=p) for p in ((-0.26, H - 0.03, f + 0.02), (-0.1, H - 0.02, f + 0.02), (0.14, H - 0.03, f + 0.02), (-0.2, -H + 0.06, f + 0.02), (0.06, -H + 0.04, f + 0.02), (-0.15, 0.12, f + 0.02), (0.36, 0.26, f), (0.3, -0.3, f + 0.02))]),
    )


def orb():
    """A pearl of mist in the fingers of a root, on a ring of bones."""
    c = v3(0, 0.1, 0)
    R = 0.285
    link = join(sweep(line((-0.13, 0, 0), (0.13, 0, 0), 4), [0.045, 0.03, 0.03, 0.045], "kosc", sides=6), copies(ball(0.05, "kosc", sides=6, rings=4, squash=1.5), [dict(move=(x * 0.135, 0, 0)) for x in (1, -1)]),
                horn([(0, 0.02, 0.01), (0, -0.03, 0.06), (0, -0.12, 0.05)], 0.045, "kosc", sides=5, n=5, power=0.6), horn([(0, 0.0, 0.01), (0, 0.05, 0.05), (0, 0.11, 0.05)], 0.032, "kosc", sides=5, n=4))

    def finger(h, w, r, seed, a, bind=5):
        """A root rising from the foot, bowed out, its thin end lying on the pearl."""
        P = [(0.1, -0.36, 0), (0.33, -0.33, w * 0.4), (0.42, -0.17, -w), (0.375, -0.02, -w * 0.4), (0.345, 0.1, w), (0.29, 0.1 + h * 0.6, w * 1.1), (0.16, 0.13 + h, w * 0.2)]
        q = random.Random(seed)
        k = [1 + q.uniform(-0.1, 0.16) for _ in range(15)]
        C = curve(P, 15)
        m = [sweep(C, lambda t: 0 if t > 0.999 else r * (1.15 - 0.75 * t) * k[int(round(t * 14))], "korzen", sides=6)]
        for i in (bind, bind + 2):
            m.append(torus(r * (1.15 - 0.75 * i / 14) * 1.12, 0.013, "srebro", axis="y", n=9, sides=4).turn(x=18 if i == bind else -14).point(C[i + 1] - C[i - 1], C[i]))
        m.append(root([C[7], C[7] + v3(0.07, 0.03, 0.03), C[7] + v3(0.075, 0.13, 0.05)], r * 0.42, 0.2, n=5, sides=4, seed=seed))
        return join(*m).turn(y=a)
    return join(
        ball(R, "perla", at=c, sides=18, rings=11),
        turned([(0, -0.42), (0.3, -0.42), (0.36, -0.37), (0.3, -0.28), (0.2, -0.22), (0.12, -0.16)], "kora", sides=11),
        *[finger(h, w, r, i, a) for i, (a, h, w, r) in enumerate(((14, 0.2, 0.05, 0.08), (86, 0.25, -0.07, 0.075), (158, 0.22, 0.07, 0.085), (230, 0.25, -0.06, 0.075), (302, 0.21, 0.07, 0.08)))],
        # the short thick one in front
        root([(0.2, -0.36, -0.04), (0.4, -0.27, 0.05), (0.37, -0.12, -0.02), (0.325, 0.0, 0.03), (0.3, 0.1, 0.0)], 0.075, 0.2, n=9, sides=6, seed=21).turn(y=-22),
        *[root([(0.1, -0.24, 0), (0.26, -0.2, 0.08), (0.37, -0.25, 0.14), (0.42, -0.36, 0.2)], 0.055, 0.4, n=7, sides=5, seed=9 + i).turn(y=50 + 72 * i) for i in range(5)],
        ring(link.move(0, -0.33, 0.4), 8, start=11),
        tufts([(v3(0.33 * math.cos(a), -0.24, 0.33 * math.sin(a)), v3(math.cos(a) * 0.5, -1, math.sin(a) * 0.5)) for a in [0.3 + TAU * i / 7 for i in range(7)]], "mech", length=0.13, r=0.04),
        ring(pad(0.065).move(0.27, -0.21, 0.02), 5, start=20),
    )


def relic():
    """A monstrance: a sun of silver round a splinter of bone on moss; it looks forwards (+X)."""
    y = 0.2
    lens = join(turned([(0, -0.02), (0.16, -0.02), (0.165, 0.012), (0, 0.02)], "mrok", sides=18).turn(x=90), torus(0.175, 0.032, "slonce", axis="z", n=22, sides=6), torus(0.15, 0.016, "ryte", axis="z", n=18, sides=5).move(0, 0, 0.024))
    knuckle = join(sweep(line((0, -0.075, 0), (0, 0.075, 0), 4), [0.03, 0.022, 0.022, 0.03], "kosc", sides=7), copies(ball(0.032, "kosc", sides=7, rings=5), [dict(move=(x * 0.022, h * 0.085, 0)) for x in (1, -1) for h in (1, -1)]))
    ray = plate(flame(0.17, 0.026, 0.24), 0.018, "slonce", bevel=0.02)
    ray2 = plate(flame(0.115, 0.022, -0.24), 0.018, "slonce", bevel=0.018)
    side = join(knuckle.copy(twin=False).turn(z=38).move(0, 0, 0.045), copies(pad(0.04).scale(1.3, 1, 0.5), [dict(move=p) for p in ((-0.08, -0.08, 0.02), (0.02, -0.11, 0.02), (0.1, -0.04, 0.02), (-0.11, 0.02, 0.02), (0.07, 0.1, 0.016))]))
    head = join(
        lens, side, side.copy().turn(y=180),
        *[(ray if i % 2 == 0 else ray2).copy(twin=i > 2).move(0, 0.195, 0).turn(z=30 * i) for i in (0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11) if i],
        copies(studs_(0.02, 0.03).turn(x=90), [dict(move=(0.175 * math.cos(a), 0.175 * math.sin(a), 0.026)) for a in [TAU * i / 4 + TAU / 8 for i in range(4)]]),
        # the crown at the top, the leaf at the foot
        plate(poly([(0, 0.185), (0.05, 0.2), (0.075, 0.25), (0.03, 0.25), (0.025, 0.28), (0.055, 0.31), (0.018, 0.32), (0, 0.4), (-0.018, 0.32), (-0.055, 0.31), (-0.025, 0.28), (-0.03, 0.25), (-0.075, 0.25), (-0.05, 0.2)]), 0.03, "slonce", bevel=0.018),
        plate(poly([(0, -0.1), (0.045, -0.17), (0.075, -0.25), (0, -0.3), (-0.075, -0.25), (-0.045, -0.17)]), 0.05, "srebro", bevel=0.03),
    )
    return join(
        head.turn(y=90).move(0, y, 0),
        trunk(line((0, -0.4, 0), (0, -0.06, 0), 5), 0.056, 300), wind(-0.36, -0.1, 0.06, 1.3, 0.018, h=0.016), vine(-0.38, -0.08, 0.056, 1.0, 0.018, start=160),
        band(0.056, -0.38, 0.05, "srebro", sides=8, thick=0.02), turned([(0.055, 0), (0.09, -0.02), (0.075, -0.05), (0.04, -0.07), (0.05, -0.095), (0.02, -0.12), (0, -0.17)], "srebro", at=(0, -0.4, 0), sides=8),
        turned([(0.056, 0), (0.09, 0.02), (0.07, 0.05), (0.095, 0.08), (0.06, 0.11)], "ryte", at=(0, -0.1, 0), sides=9), moss(-0.05, 0.075, 6, 0.11, fat=0.03), moss(-0.27, 0.06, 3, 0.1, 40, fat=0.025),
    )


# ------------------------------------------------------------------------------------------------ ornaments of rarity

def tine_(mat, rich):
    """An antler of root: a curved tine with side points."""
    m = [horn([(0, 0, 0), (-0.13, 0.4, 0), (0.0, 0.78, 0), (0.24, 1, 0)], 0.105, mat, sides=5, n=5, power=0.7, flat=0.8)]
    side = horn([(0, 0, 0), (0.12, 0.13, 0), (0.17, 0.32, 0)], 0.06, mat, sides=3, n=3)
    m += [side.copy(twin=False).move(-0.1, 0.32, 0)] + ([side.copy().scale(-0.8, 0.8, 0.8).move(-0.08, 0.5, 0)] if rich else [])
    return join(*m)


MOTIF = dict(spur=lambda: tine_("korzen", False), noble=lambda: tine_("jasne", True), trim="srebro", gem="perla", glow="blask", cloth="wstega")
SPOTS = {
    "sword1h": dict(blade=[(0.78, -0.165, 0.165, 0.056), (1.7, -0.155, 0.155, 0.05), (2.5, -0.14, 0.14, 0.042), (3.02, 0, 0, 0.01)], guard=0.43, r=0.1, neck=0.345),
    "saber1h": dict(blade=saber_stations(), guard=0.42, r=0.1, neck=0.36),
    "sword2h": dict(blade=SWORD2, guard=1.1, r=0.098, neck=0.92),
    "axe1h": dict(socket=1.16, r=0.105, cheek=0.1), "mace1h": dict(socket=1.02, r=0.105), "flail1h": dict(socket=0.86, r=0.105, centre=(0.62, 1.28, 0), R=0.42),
    "scepter": dict(socket=1.24, r=0.105), "wand": dict(socket=0.96, r=0.08), "axe2h": dict(socket=2.22, r=0.105, hands=1.0), "hammer2h": dict(socket=2.45, r=0.105, hands=1.0, cheek=0.27),
    "spear2h": dict(socket=2.45, r=0.09, hands=1.0), "staff": dict(socket=2.3, r=0.11, hands=0.6), "runestaff": dict(socket=2.35, r=0.1, hands=0.6), "holystaff": dict(socket=2.2, r=0.1, hands=0.6, wings=90),
    "shortbow": dict(limb=SHORT, r=0.09, string=(-0.46, 1.45)), "bow": dict(limb=BOW, r=0.11, string=(-0.74, 1.88)), "longbow": dict(limb=LONG, r=0.095, string=(-0.53, 2.4)),
    "crossbow": dict(front=1.5, tip=(0.05, 0.98, 0.97), top=0.17), "heavycrossbow": dict(front=1.78, tip=(0.03, 1.24, 1.16), top=0.17),
    "relic": dict(rim=-0.34),
    "shield": dict(corners=(48, 132, 236, 304), outline=HEATER + [(-x, y) for x, y in HEATER]),
}
