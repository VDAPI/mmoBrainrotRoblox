"""Boss Azgor, Lord of Flames (tier 70): five trophies cut out of him and his forge. What tells them from the common fire themes: his thick ringed
horns that grow hotter towards the tip (light in the grooves, a molten point), the furnace face with slanted eyes, the crown of jagged iron
and the volcano itself. Black basalt and soot-brown iron, fittings of the forge's brass, lava from red to yellow.
  staff      Kostur Pozogi: its icon - a burning globe in two unequal thorned crescents, a haft with fire under the iron windings
  hammer2h   the Furnace Mouth of his hall with a volcano for a crown
  longbow    both his horns on one riser, a string of ash with embers in it
  runestaff  his own head on a pillar of runes
  holystaff  a gate of iron with his heart of stone burning in it, two fire pans on chains
Spur of the ornaments: his horn; the noble one is a brass horn split open over molten metal."""
import math
import random

from geo import *
from mats import *

TIER = 70
IDS = {"staff": "unique_azgor_staff", "hammer2h": "legend_azgor_warrior", "longbow": "legend_azgor_hunter", "runestaff": "legend_azgor_mage",
       "holystaff": "legend_azgor_cleric"}
ORDER = ["staff", "hammer2h", "longbow", "runestaff", "holystaff"]
MATS = {
    "bazalt": stone("#2e2a2c", lo="#0b090a", wear="#85776f", cracks=0.45, rough=0.75),
    "twarz": stone("#5a3529", lo="#150805", wear="#c08a68", cracks=0.7, glow="#ff5a10", rough=0.65),
    "skala": stone("#2a2425", lo="#0c0809", wear="#7c6a60", cracks=1.0, glow="#ff6a14", rough=0.7),
    "zelazo": metal("#4a372e", lo="#0e0807", wear="#b89a82", edge="#cbb6a2", hammer=0.8, rough=0.44, metallic=0.55, rust="#6a2a14", rust_amount=0.2),
    "stal": metal("#2a2627", lo="#080607", wear="#8e8077", edge="#d8c4ae", hammer=0.5, rough=0.38, metallic=0.5),
    "mosiadz": metal("#94501c", lo="#2c1004", wear="#f0b060", edge="#ffce80", hammer=0.45, rough=0.32, metallic=0.65),
    "rog": bone("#3a2a24", lo="#0e0706", wear="#a5836a", cracks=0.25, rings=0.6, rough=0.45),
    "lawa": gem("#ff5c0a", lo="#d12a03", core="#ffc93c", veins=0.75, scale=0.8, rough=0.4),
    "jasna": gem("#ffa01c", lo="#ff6a08", core="#ffe98a", veins=0.6, scale=0.8, rough=0.4),
    "kula": gem("#f04606", lo="#6a0a02", core="#ffd850", veins=0.9, scale=0.9, rough=0.25),
    "zyla": gem("#d63c06", lo="#5a0e03", core="#ffa02a", veins=0.8, scale=0.6, rough=0.45),
    "skora": leather("#39231b", lo="#0e0604", wear="#8a5c42", wrap=0.12),
    "popiol": stone("#8a807a", lo="#3a3230", wear="#cfc4ba", cracks=0.6, glow="#ff7a1e", rough=0.95),
    "tkanina": cloth("#6e1d0e", lo="#200604", wear="#d8642a"),
}
for _k, _d in dict(bazalt=0.8, skala=1.0, zelazo=0.85, stal=0.9, mosiadz=0.9, rog=1.0, lawa=0.8, jasna=0.7, kula=1.2, zyla=0.6, skora=0.6, popiol=0.4, tkanina=0.5).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ small parts

def both(m):
    """On both faces (+-Z)."""
    return join(m, m.copy().turn(y=180))


def slab(p, t, mat, b=0.025, rim=None, **kw):
    """A plate with walls: chamfer b."""
    return plate(p, t, mat, bevel=b, sharp=False, rim=t - b * 0.8 if rim is None else rim, **kw)


def along(P, t):
    """Point and direction at the share t of the length of a path."""
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(t + 0.015) - f(t - 0.015))


@shared
def grip(a, b, r=0.095, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def _hoop(r, h, mat, thick):
    return turned([(r * 0.92, -h / 2), (r + thick, -h * 0.4), (r + thick, h * 0.4), (r * 0.92, h / 2)], mat, sides=9, e=0.7)


def hoop(r, y, h=0.08, mat="mosiadz", thick=0.032):
    return _hoop(r, h, mat, thick).move(0, y, 0)


def heated(t0=0.45, t1=0.8, dark="rog", hot="lawa", tip="jasna"):
    """Which material a horn has at the share t of its length: (ring, groove)."""
    return lambda t: (tip if t > t1 + 0.1 else hot if t > t1 else dark, tip if t > t1 else hot if t > t0 else dark)


@shared
def ram(P, r, rings=8, sides=7, t0=0.4, t1=0.8, power=0.75, flat=1.0, dark="rog", swell=0.0):
    """Azgor's horn along the curve through P: overlapping rings, fire in the grooves from the share t0, a molten point from t1."""
    path = curve(P, 60)
    ts, rs, ms = [], [], []
    pick = heated(t0, t1, dark)
    rad = lambda t: r * (1 - t) ** power * (1 + swell * math.sin(math.pi * min(1, t * 1.6)))
    for i in range(rings):
        a, b = 0.93 * i / rings, 0.93 * (i + 1) / rings
        ring_, groove = pick((a + b) / 2)
        for f, k, m in ((0.0, 1.13, ring_), (0.72, 1.0, groove), (0.86, 0.84, groove)):
            ts.append(a + (b - a) * f), rs.append(rad(a + (b - a) * f) * k), ms.append(m)
    ts.append(0.93), rs.append(rad(0.93)), ms.append(pick(1)[0])
    ts.append(1.0), rs.append(0)
    n = len(ts)
    m = sweep([along(path, t)[0] for t in ts], lambda q: rs[int(round(q * (n - 1)))], "?", sides=sides, flat=flat, up=(0, 0, 1), e=lambda q: 0.75)
    for i in range(len(m.F)):
        m.M[i] = ms[min(len(ms) - 1, i // sides)] if i < sides * (n - 1) else dark
    return m


@shared
def _claw(l, mat):
    return horn([(0, -0.08 * l, 0), (-0.1 * l, 0.36 * l, 0), (0.0, 0.72 * l, 0), (0.34 * l, 1.0 * l, 0)], 0.17 * l, mat, sides=5, n=5, power=0.7, flat=0.8)


def claw(l, fat=1.0, mat="zelazo"):
    """A thorn along +Y hooked towards +X, painted in two sizes."""
    b = 0.16 if l < 0.22 else 0.32
    k = l / b
    return _claw(b, mat).scale(k * fat, k, k * fat)


@shared
def _thorn(mat, sides):
    return turned([(0.16, -0.1), (0.14, 0.12), (0.075, 0.55), (0, 1)], mat, sides=sides, smooth=False, e=0.7)


def thorn(l, fat=1.0, mat="stal", sides=4):
    """A straight jagged spike of his crown."""
    m = _thorn(mat, sides).scale(l * fat, l, l * fat)
    return m


@shared
def coil(a, b, r, turns, w=0.026, start=0.0, mat="zelazo"):
    """An iron root wound openly round a haft."""
    n = int(abs(turns) * 8) + 2
    return sweep(spiral(a, b, r + 0.008, turns, n, start), lambda t: w * (0.25 + min(1, 6 * t, 6 * (1 - t)) * 0.75), mat, sides=4, flat=0.9)


@shared
def _drop(r, n, mat):
    return turned([(0, -0.5 * r), (0.62 * r, -0.28 * r), (0.8 * r, 0.15 * r), (0.5 * r, 0.8 * r), (0.2 * r, 1.4 * r), (0, 2.0 * r)], mat, sides=n)


def flame(r, mat="lawa", lean=0.5, sides=7):
    """A tongue of fire standing on the origin, 2.5 r high, its tip bent to +X."""
    return _drop(r, sides, mat).warp(lambda V: np.stack([V[:, 0] + lean * r * np.maximum(0, V[:, 1] / r) ** 2 * 0.35 - 0.25 * r * np.sin(np.clip(V[:, 1] / r, 0, 2) * 2.2), V[:, 1], V[:, 2]], 1))


@shared
def spearfoot(l=0.75, r=0.1):
    """The icon's foot: an iron socket with four barbs and a glowing point, from the origin down."""
    return join(turned([(r * 0.95, 0.04), (r * 1.55, 0.0), (r * 1.6, -0.06), (r * 1.1, -0.12), (r * 1.4, -0.2), (r * 1.15, -0.34)], "zelazo", sides=8, e=0.7),
                turned([(r * 1.0, -0.3), (r * 1.15, -0.36), (r * 0.55, -0.36 - (l - 0.36) * 0.55), (0, -l)], "lawa", sides=6, smooth=False, e=0.6),
                ring(claw(0.3, 1.0).turn(z=-152).move(r * 1.15, -0.1, 0), 4, start=45), ring(claw(0.2, 1.0, "mosiadz").turn(z=-160).move(r * 1.05, -0.28, 0), 4))


@shared
def crust(r, seed=1, share=0.5, sides=12, rings=8, lift=1.045):
    """A ball of fire with the cooled crust broken over it."""
    b = ball(r, "kula", sides=sides, rings=rings)
    s = ball(r * lift, "bazalt", sides=8, rings=6, smooth=False).rough(0.06, 0.22, seed)
    rng = random.Random(seed)
    # it holds together below and is torn above
    cut = [(i, t) for i, f in enumerate(s.F) for t in (((0, 1, 2), (0, 2, 3)) if len(f) == 4 else ((0, 1, 2),))]
    for k in ("F", "UV", "E"):
        setattr(s, k, [type(getattr(s, k)[i])(getattr(s, k)[i][j] for j in t) for i, t in cut])
    for k in ("M", "C", "T", "S"):
        setattr(s, k, [getattr(s, k)[i] for i, _ in cut])
    keep = [i for i, f in enumerate(s.F) if rng.random() < share * (1.1 - 1.0 * s.V[list(f)][:, 1].mean() / r)]
    for k in ("F", "UV", "E", "M", "C", "T", "S"):
        setattr(s, k, [getattr(s, k)[i] for i in keep])
    # every piece of crust gets walls: its outline drawn in to the fire
    out = Mesh()
    for i, f in enumerate(s.F):
        P = s.V[list(f)]
        c = P.mean(0)
        top = c + (P - c) * 0.9
        low = P * (0.93 / lift)
        n = len(f)
        out.add(np.vstack([top, low]), [tuple(range(n))] + [(j, n + j, n + (j + 1) % n, (j + 1) % n) for j in range(n)],
                [s.UV[i]] + [[s.UV[i][j], s.UV[i][j], s.UV[i][(j + 1) % n], s.UV[i][(j + 1) % n]] for j in range(n)],
                [[1] * n] + [[0.8, 0.2, 0.2, 0.8]] * n, "bazalt", smooth=False)
    return join(b, out)


# ------------------------------------------------------------------------------------------------ staff

def staff():
    c = v3(0.02, 3.02, 0)
    # the long jaw grips the globe from the left and flicks out at its tip, the short one stands on the right like a blade
    L = curve([(-0.02, 2.36, 0), (-0.3, 2.46, 0), (-0.55, 2.76, 0), (-0.6, 3.14, 0), (-0.4, 3.5, 0), (-0.1, 3.62, 0), (0.03, 3.9, 0)], 22)
    R = curve([(0.02, 2.36, 0), (0.32, 2.4, 0), (0.6, 2.64, 0), (0.72, 3.02, 0), (0.66, 3.4, 0), (0.44, 3.8, 0)], 20)
    thick = lambda top: lambda t: top * (0.62 + 0.38 * math.sin(math.pi * min(1, t * 1.25 + 0.1))) * (1 if t < 0.55 else max(0, (1 - t) / 0.45) ** 0.7)
    jaw = lambda P, w: sweep(P, thick(w), "zelazo", sides=7, flat=0.85, up=(0, 0, 1), e=lambda t: 0.8)

    def vein(P, w, t0, t1, off):
        """Fire welling out of a jaw on the side of the globe."""
        Q = []
        for t in np.linspace(t0, t1, 11):
            p, _ = along(P, t)
            d = unit(c - p)
            Q.append(p + d * off * (1 - 0.7 * max(0, t - 0.5)))
        return sweep(Q, lambda t: w * max(0.0, math.sin(math.pi * t)) ** 0.5, "lawa", sides=6, flat=0.9, up=(0, 0, 1))

    def out(P, t, l, a, mat="zelazo", fat=1.1):
        p, d = along(P, t)
        n = v3(p[0] - c[0], p[1] - c[1], 0)
        ang = math.degrees(math.atan2(-n[0], n[1]))
        return claw(l, fat, mat).scale(1 if a >= 0 else -1, 1, 1).turn(z=ang + a).move(*(p + unit(n) * 0.06))
    prong = horn([(0, 2.3, 0.05), (0, 2.4, 0.24), (0, 2.66, 0.4), (0, 2.88, 0.42), (0, 3.02, 0.36)], 0.07, "stal", sides=5, n=8, power=0.55)
    spark = lambda x, y, z, s: turned([(0, -0.5), (0.3, 0), (0, 0.5)], "jasna", sides=4, smooth=False).scale(s).turn(z=30 * x * 9).move(x, y, z)
    return join(
        grip(-0.62, 0.62), *[grip(a, b, 0.078, "zyla") for a, b in ((-1.22, -0.62), (0.62, 2.0))],
        hoop(0.095, 0.62, 0.1), hoop(0.095, -0.62, 0.1), hoop(0.08, 1.32, 0.1, thick=0.04), spearfoot(0.85, 0.095).move(0, -1.2, 0),
        coil(0.7, 1.28, 0.082, 1.4, 0.044), coil(1.38, 1.98, 0.082, 1.4, 0.044), coil(-1.18, -0.68, 0.082, 1.2, 0.044),
        *[claw(0.17, 1.2).turn(z=-48).move(0.09, h, 0).turn(y=a) for h, a in ((0.86, 30), (1.08, 200), (1.56, 300), (1.78, 120), (-0.9, 60))],
        # the icon's double collar with fire in it, then a molten neck up to the globe
        turned([(0.085, 0), (0.19, 0.03), (0.2, 0.1), (0.13, 0.14)], "zelazo", at=(0, 1.92, 0), sides=9, e=0.7), turned([(0.13, 0), (0.15, 0.05), (0.13, 0.1)], "lawa", at=(0, 2.05, 0), sides=9),
        turned([(0.13, 0), (0.21, 0.04), (0.19, 0.12), (0.12, 0.18)], "zelazo", at=(0, 2.13, 0), sides=9, e=0.7), turned([(0.12, 0), (0.09, 0.2), (0.13, 0.5)], "lawa", at=(0, 2.28, 0), sides=7),
        ring(claw(0.3, 1.1, "mosiadz").turn(z=-128).move(0.17, 2.16, 0), 4, start=45),
        jaw(L, 0.145), jaw(R, 0.135), vein(L, 0.085, 0.14, 0.76, 0.1), vein(R, 0.08, 0.16, 0.86, 0.095), both(prong),
        *[out(L, t, l, a) for t, l, a in ((0.16, 0.34, -14), (0.3, 0.46, -20), (0.42, 0.3, -24), (0.54, 0.5, -26), (0.68, 0.34, -30))],
        *[out(R, t, l, a) for t, l, a in ((0.16, 0.34, 12), (0.3, 0.48, 18), (0.44, 0.34, 20), (0.57, 0.24, 24))],
        crust(0.33, 11, 0.42).move(*c),
        *[spark(*q) for q in ((0.28, 3.5, 0.05, 0.13), (0.42, 3.36, -0.06, 0.09), (0.2, 3.72, -0.03, 0.09), (0.33, 3.68, 0.08, 0.06))],
    )


# ------------------------------------------------------------------------------------------------ hammer

VOLCANO = [(1.0, 0.0), (0.92, 0.1), (0.7, 0.2), (0.62, 0.34), (0.47, 0.46), (0.42, 0.62), (0.38, 0.74)]


def slope(y):
    return float(np.interp(y, [q[1] for q in VOLCANO], [q[0] for q in VOLCANO]))


def volcano(rx, rz, h):
    """His crown: a stepped cone of basalt, its broken crater boiling over: streams widen on the way down, fire leaps out. On the origin."""
    n, H = 16, 0.74
    m = turned([*VOLCANO, (0.3, 0.72), (0.24, 0.56)], "bazalt", sides=n, smooth=False)

    def ridges(V):
        a = np.arctan2(V[:, 2], V[:, 0])
        k = 1 + 0.1 * np.cos(8 * a + 0.4) * (V[:, 1] < 0.6)
        y = V[:, 1] + (0.075 * np.cos(4 * a + 0.7) + 0.04 * np.cos(8 * a)) * (V[:, 1] > 0.7)
        return np.stack([V[:, 0] * k * rx, y * h / H, V[:, 2] * k * rz], 1)
    m.warp(ridges)
    lake = turned([(0.31, 0.6), (0.27, 0.72), (0.12, 0.78), (0, 0.79)], "jasna", sides=10).scale(rx, h / H, rz)

    def stream(a, y0, w, seed):
        rng = random.Random(seed)
        P = [v3(0.26 * rx * math.cos(math.radians(a)), 0.74 * h / H, 0.26 * rz * math.sin(math.radians(a)))]
        for i, y in enumerate(np.linspace(0.74, y0, 7)):
            q, b = slope(y) * 1.02 + 0.02, math.radians(a + rng.uniform(-10, 10) * (i > 0))
            P.append(v3(q * rx * math.cos(b), y * h / H, q * rz * math.sin(b)))
        return sweep(P, lambda t: w * (0.6 + 1.1 * t) * (1 if t < 0.95 else 0.55), "lawa", sides=5, flat=0.6)
    jets = [flame(r, mat, lean, 6).turn(z=tilt).turn(y=yaw).move(x * rx, 0.68 * h / H, z * rz) for r, mat, lean, tilt, yaw, x, z in
            ((0.15, "jasna", 0.5, -4, 20, 0.02, 0.0), (0.12, "lawa", 0.7, -34, 0, 0.16, 0.05), (0.12, "lawa", 0.7, -32, 170, -0.16, -0.04), (0.07, "lawa", 0.6, -30, 80, 0.0, -0.14), (0.07, "lawa", 0.6, -30, 265, -0.02, 0.15))]
    return join(m, lake, *jets, *[stream(*q) for q in ((97, 0.02, 0.042, 1), (28, 0.12, 0.036, 2), (150, 0.2, 0.036, 3), (277, 0.02, 0.042, 4), (208, 0.12, 0.036, 6), (330, 0.2, 0.036, 9))])


@shared
def furnace(w, h):
    """The Furnace Mouth on the XY plane looking at +Z: slanted eyes under a heavy brow, a wide arch of fire behind iron teeth."""
    arch_ = lambda a, b, top: poly([(-a, -b), (-a * 1.05, -b * 0.1), (-a * 0.72, top * 0.66), (0, top), (a * 0.72, top * 0.66), (a * 1.05, -b * 0.1), (a, -b)])
    jaws = arch_(0.3 * w, 0.44 * h, 0.2 * h).difference(arch_(0.22 * w, 0.36 * h, 0.12 * h))
    fire = plate(arch_(0.25 * w, 0.4 * h, 0.15 * h), 0.025, "jasna", bevel=0, back=False)
    tooth_ = lambda x, l, up: plate(poly([(-0.035 * w, 0), (0.035 * w, 0), (0.0, l)]), 0.055, "stal", bevel=0.012, back=False).turn(z=0 if up else 180).move(x, -0.38 * h if up else 0.0, 0)
    eye = mirror(plate(poly([(0.07 * w, 0.24 * h), (0.2 * w, 0.29 * h), (0.32 * w, 0.4 * h), (0.16 * w, 0.355 * h)]), 0.06, "jasna", bevel=0.01, back=False))
    brow = poly([(0, 0.23 * h), (0.09 * w, 0.36 * h), (0.36 * w, 0.46 * h), (0.42 * w, 0.62 * h), (0.16 * w, 0.52 * h), (0, 0.62 * h), (-0.16 * w, 0.52 * h), (-0.42 * w, 0.62 * h), (-0.36 * w, 0.46 * h), (-0.09 * w, 0.36 * h)])
    return join(fire, plate(jaws, 0.085, "mosiadz", bevel=0.022, sharp=False, rim=0.06, back=False), eye, plate(brow, 0.12, "zelazo", bevel=0.03, sharp=False, rim=0.075, back=False),
                *[tooth_(x * w, l * h, 1) for x, l in ((-0.17, 0.2), (-0.06, 0.26), (0.06, 0.26), (0.17, 0.2))], *[tooth_(x * w, l * h, 0).move(0, (0.1 - abs(x) * 0.35) * h, 0) for x, l in ((-0.115, 0.16), (0, 0.2), (0.115, 0.16))])


def hammer2h():
    y = 2.82
    body = slab(poly([(-0.42, -0.36), (-0.3, -0.44), (0.3, -0.44), (0.42, -0.36), (0.46, 0.0), (0.42, 0.36), (-0.42, 0.36), (-0.46, 0.0)]), 0.37, "zelazo", 0.05)
    prof = [(0.36, 0.3), (0.42, 0.4), (0.5, 0.4), (0.53, 0.34)]
    prof2 = [(0.6, 0.34), (0.63, 0.46), (0.68, 0.49), (0.84, 0.49), (0.91, 0.41)]
    sq = lambda p, mat, **k: sweep([v3(x, 0, 0) for x, _ in p], lambda t: p[int(round(t * (len(p) - 1)))][1], mat, sides=8, section=SQUARE, up=(0, 1, 0), smooth=False, e=0.7, **k)
    end = join(sq(prof, "mosiadz"), sq([(0.5, 0.31), (0.62, 0.31)], "lawa"), sq(prof2, "bazalt"),
               # brass claws bite the stone; the blows have split the striking face like a star
               *[claw(0.4, 1.1, "mosiadz").turn(z=-90).turn(x=a).move(0.5, 0.44 * math.cos(math.radians(a)), 0.44 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)],
               plate(poly([(q * math.cos(math.radians(a)), q * math.sin(math.radians(a))) for a, q in SPLIT]), 0.02, "lawa", bevel=0.0, back=False).turn(y=90).move(0.905, 0, 0))
    chain_ = chain(curve([(0.26, y - 0.4, 0.3), (0.2, y - 0.66, 0.24), (0.03, y - 0.78, 0.17)], 6), "stal", link=0.12, r=0.022)
    return join(
        grip(-0.42, 1.2, 0.1), hoop(0.1, -0.42, 0.1), hoop(0.1, 0.42), hoop(0.1, 1.2, 0.12), grip(1.2, 2.5, 0.092, "stal"),
        coil(1.28, 2.02, 0.094, 1.8, 0.042, mat="lawa"), hoop(0.092, 1.66, 0.09), hoop(0.092, 2.08, 0.12, thick=0.05),
        ring(claw(0.3, 1.2).turn(z=-32).move(0.12, 2.14, 0), 4, start=0),
        # the foot is a small anvil's horn with a coal in it
        turned([(0.1, 0.04), (0.17, 0.0), (0.18, -0.1), (0.12, -0.15)], "zelazo", at=(0, -0.44, 0), sides=8, e=0.7), crystal(0.115, 0.36, "lawa", at=(0, -0.62, 0), sides=6, top=0.16, base=0.18),
        ring(horn([(0.13, -0.5, 0), (0.2, -0.6, 0), (0.16, -0.74, 0), (0.05, -0.82, 0)], 0.045, "zelazo", sides=5, n=6, power=0.5), 4, start=45),
        body.move(0, y, 0), mirror(end).move(0, y, 0), both(furnace(1.08, 0.86).move(0, y - 0.0, 0.36)), slab(box(-0.52, -0.05, 0.52, 0.05), 0.43, "mosiadz", 0.025).move(0, y + 0.4, 0),
        volcano(0.68, 0.54, 0.6).move(0, y + 0.43, 0), both(mirror(chain_)),
    )


SPLIT = [(8, 0.3), (30, 0.1), (62, 0.2), (80, 0.09), (104, 0.34), (128, 0.1), (160, 0.22), (178, 0.09), (212, 0.33), (236, 0.1), (262, 0.24), (286, 0.09), (318, 0.32), (342, 0.1)]
SQUARE = [(0.98, 0.7), (0.7, 0.98), (-0.7, 0.98), (-0.98, 0.7), (-0.98, -0.7), (-0.7, -0.98), (0.7, -0.98), (0.98, -0.7)]


# ------------------------------------------------------------------------------------------------ bow

HORN = [(0.0, 0.34, 0), (0.12, 0.6, 0), (0.33, 1.0, 0), (0.36, 1.5, 0), (0.12, 1.98, 0), (-0.26, 2.28, 0), (-0.46, 2.56, 0), (-0.36, 2.86, 0)]


def longbow():
    P = curve(HORN, 40)
    nock, _ = along(P, 0.86)

    def on(t, piece, off=0.0):
        p, d = along(P, t)
        return piece.move(off, 0, 0).turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*p)
    one = join(
        ram(HORN, 0.185, 12, 8, t0=0.3, t1=0.8, power=0.6),
        # the riser's end is a fist of iron round the root of the horn; his crown stands on its back
        turned([(0.093, 0), (0.17, 0.04), (0.19, 0.12), (0.15, 0.2), (0.21, 0.3), (0.17, 0.36)], "zelazo", sides=9, e=0.7).turn(z=-10).move(0, 0.27, 0), on(0.13, hoop(0.17, 0, 0.09, thick=0.03)),
        *[thorn(l, 1.0, "stal").turn(z=-a).move(x, y, 0) for l, a, x, y in ((0.52, 58, 0.1, 0.42), (0.4, 36, 0.2, 0.62), (0.32, 84, 0.12, 0.3))],
        *[on(t, thorn(l, 1.1, "stal").turn(z=-62), 0.1) for t, l in ((0.3, 0.3), (0.4, 0.26), (0.5, 0.22))],
        # slanted eyes on the fist
        slab(poly([(-0.16, 0.35), (0.1, 0.32), (0.25, 0.48), (0.27, 0.74), (0.12, 0.86), (0.08, 0.7), (-0.08, 0.66), (-0.17, 0.52)]), 0.2, "zelazo", 0.03),
        plate(poly([(-0.1, 0.45), (0.08, 0.485), (0.215, 0.7), (0.05, 0.56)]), 0.215, "jasna", bevel=0.012, sharp=False, rim=0.19),
        # his shackles brace the horn from the inside
        chain([along(P, 0.2)[0] + v3(-0.14, 0, 0), along(P, 0.44)[0] + v3(-0.2, 0.0, 0), along(P, 0.66)[0] + v3(-0.02, -0.14, 0)], "mosiadz", link=0.15, r=0.028),
        on(0.665, hoop(0.095, 0, 0.09, thick=0.035)), on(0.86, hoop(0.05, 0, 0.07, "stal", thick=0.03)),
    )
    x, y = float(nock[0]), float(nock[1])
    knots = {0.0: 0.02, 0.16: 0.012, 0.2: 0.03, 0.24: 0.012, 0.45: 0.013, 0.5: 0.034, 0.55: 0.013, 0.7: 0.012, 0.74: 0.026, 0.78: 0.012, 1.0: 0.02}
    string = sweep([v3(x, -y + 2 * y * t, 0) for t in knots], lambda q: list(knots.values())[int(round(q * (len(knots) - 1)))], "popiol", sides=5, caps=(False, False))
    ember = turned([(0, -0.5), (0.24, 0), (0, 0.5)], "jasna", sides=4, smooth=False)
    return join(grip(-0.3, 0.3, 0.098), mirror(one, "y"), string, copies(ember, [dict(scale=s, move=(x, h, 0)) for s, h in ((0.22, 1.1), (0.16, 0.62), (0.2, -0.46), (0.15, -1.28), (0.16, 1.62))]))


# ------------------------------------------------------------------------------------------------ rune staff

@shared
def azgor():
    """His head about 0.8 high looking at +Z: a face of burnt stone, eyes and mouth of fire, a crown of iron, a beard of molten drops, the horns."""
    def f(x, y, z):
        x = np.abs(x)
        d = soft(egg(x, y, z, (0, 0.12, -0.02), (0.25, 0.27, 0.25)), rod(x, y, z, (0.07, -0.1, 0.07), (0.05, -0.24, 0.13), 0.14, 0.09), k=0.07)
        d = soft(d, rod(x, y, z, (0.03, 0.09, 0.27), (0.23, 0.2, 0.12), 0.05, 0.055), k=0.03)  # brow
        d = soft(d, rod(x, y, z, (0, 0.1, 0.25), (0, -0.04, 0.32), 0.032, 0.05), rod(x, y, z, (0.18, -0.02, 0.17), (0.1, -0.1, 0.22), 0.05, 0.04), k=0.03)
        d = soft(d, rod(x, y, z, (0.2, -0.05, 0.02), (0.1, -0.27, 0.12), 0.06, 0.05), k=0.04)
        return carve(d, egg(x, y, z, (0.115, 0.06, 0.27), (0.075, 0.04, 0.08), (0, 0, -20)), egg(x, y, z, (0, -0.14, 0.27), (0.12, 0.05, 0.12)), k=0.015)
    face = field(f, (-0.35, -0.4, -0.35), (0.35, 0.45, 0.42), "twarz", step=0.026, tris=620)
    eye = plate(poly([(-0.085, -0.045), (0.03, -0.035), (0.11, 0.055), (-0.02, 0.03)]), 0.035, "jasna", bevel=0.012, back=False).turn(y=22).move(0.12, 0.065, 0.222)
    mouth = ball(0.1, "jasna", at=(0, -0.14, 0.17), sides=8, rings=5, squash=0.6)
    fang = lambda l: turned([(0.024, -0.02), (0, l)], "mosiadz", sides=4)
    # the horns leave the temples sideways and rise, their points turned in, like on his picture
    big = ram([(0.17, 0.2, -0.02), (0.38, 0.18, 0.0), (0.62, 0.3, 0.06), (0.68, 0.6, 0.08), (0.52, 0.88, 0.04), (0.44, 1.1, -0.04)], 0.135, 9, 7, t0=0.35, t1=0.76, power=0.55)
    crown = [thorn(l, 0.95).turn(z=-a).turn(x=b).move(x, y, z) for l, a, b, x, y, z in ((0.46, 12, -8, 0.09, 0.32, 0.1), (0.36, 24, -16, 0.18, 0.28, -0.06), (0.24, 40, 10, 0.2, 0.24, 0.12))]
    beard = [turned([(0.05, 0.04), (0.055, -0.03), (0.022, -0.6 * l), (0, -l)], m, sides=5).turn(z=a).move(x, y, z) for l, a, x, y, z, m in
             ((0.26, 8, 0.075, -0.27, 0.17, "lawa"), (0.22, 16, 0.15, -0.21, 0.12, "stal"), (0.18, 26, 0.2, -0.12, 0.05, "stal"))]
    return join(face, mirror(join(eye, big, *crown, *beard, fang(0.075).turn(x=180).move(0.05, -0.095, 0.28), fang(0.08).move(0.08, -0.19, 0.25))), mouth,
                thorn(0.56, 0.95, "mosiadz").turn(x=-4).move(0, 0.3, 0.14), turned([(0.05, 0.04), (0.06, -0.03), (0.025, -0.2), (0, -0.34)], "lawa", sides=5).move(0, -0.3, 0.17),
                plate(poly([(0, 0.13), (0.045, 0.24), (0, 0.38), (-0.045, 0.24)]), 0.03, "lawa", bevel=0.02, back=False).turn(x=-14).move(0, 0.0, 0.235))


# letters of his own forge, taken from no real script: horns, a flame, a gate, an eye, a hammer
RUNES = [[[(-0.36, 0.5), (-0.3, 0.06), (0, -0.16), (0.3, 0.06), (0.36, 0.5)], [(0, 0.24), (0, -0.5)]],
         [[(-0.3, -0.5), (-0.34, -0.05), (0, 0.5), (0.34, -0.05), (0.3, -0.5)], [(0, 0.02), (0, -0.5)]],
         [[(-0.36, 0.0), (0, 0.4), (0.36, 0.0), (0, -0.4), (-0.36, 0.0)], [(-0.1, 0.0), (0.1, 0.0)]],
         [[(-0.36, 0.44), (0.36, 0.44)], [(-0.36, 0.44), (-0.2, 0.08), (0.2, 0.08), (0.36, 0.44)], [(0.0, 0.08), (0.0, -0.24)], [(-0.26, -0.44), (0.26, -0.44)]]]


@shared
def rune(i, h):
    """A letter of fire on the XY plane."""
    return plate(unary_union([tooth([(x * h, y * h) for x, y in s], 0.17 * h) for s in RUNES[i]]), 0.02, "jasna", bevel=0, back=False)


def runestaff():
    top = 3.18
    # a four-sided pillar, wider at its head, each side with its column of letters
    pillar = sweep([v3(0, y, 0) for y in (1.66, 1.72, 2.4, 2.5)], [0.19, 0.2, 0.25, 0.22], "bazalt", sides=4, phase=45, smooth=False)
    letters = [join(*[rune((i + j) % 4, 0.2).turn(x=-3).move(0, y, 0.148 + 0.033 * (y - 1.72) / 0.7) for j, y in enumerate((1.86, 2.07, 2.28))]).turn(y=90 * i) for i in range(4)]
    sq = lambda y, r, h, mat: sweep([v3(0, y + q * h, 0) for q in (-0.5, -0.4, 0.4, 0.5)], [r * 0.85, r, r, r * 0.85], mat, sides=4, phase=45, smooth=False, e=0.7)
    return join(
        grip(-0.62, 0.62), *[grip(a, b, 0.085, "stal") for a, b in ((-1.36, -0.62), (0.62, 1.66))], *[hoop(0.095, y, 0.1) for y in (-0.62, 0.62)],
        *[join(hoop(0.085, y, 0.09, "lawa", 0.012), hoop(0.085, y - 0.075, 0.05), hoop(0.085, y + 0.075, 0.05)) for y in (1.06, 1.42, -1.04)],
        pillar, *letters, sq(1.64, 0.27, 0.12, "mosiadz"), sq(2.48, 0.33, 0.12, "mosiadz"), ring(claw(0.26, 1.1, "stal").turn(z=-150).move(0.2, 1.66, 0), 4, start=45), ring(claw(0.24, 1.1, "stal").turn(z=-40).move(0.25, 2.48, 0), 4, start=45),
        turned([(0.2, 0), (0.12, 0.1), (0.15, 0.24)], "zelazo", at=(0, 2.52, 0), sides=8),
        azgor().scale(1.3).turn(y=38).move(0, top, 0),
        # the foot: three of his claws round a coal
        turned([(0.09, 0.04), (0.16, 0.0), (0.16, -0.1), (0.1, -0.15)], "zelazo", at=(0, -1.36, 0), sides=8, e=0.7), crystal(0.11, 0.5, "lawa", at=(0, -1.66, 0), sides=6, top=0.2, base=0.32),
        ring(ram([(0.1, -1.4, 0), (0.24, -1.52, 0), (0.24, -1.76, 0), (0.1, -1.96, 0)], 0.06, 4, 5, t0=0.5, t1=0.8), 3, start=30),
    )


# ------------------------------------------------------------------------------------------------ holy staff

@shared
def censer():
    """A pan of fire on three chains, its hook at the origin."""
    link = chain([(0, 0.02, 0), (0, -0.24, 0)], "zelazo", link=0.11, r=0.02)
    pan = turned([(0, -0.5), (0.06, -0.49), (0.15, -0.42), (0.185, -0.34), (0.15, -0.335), (0.0, -0.36)], "mosiadz", sides=8, e=0.8)
    stay = strand([(0, -0.22, 0), (0.165, -0.345, 0)], 0.014, "zelazo", 3)
    return join(link, pan, ring(stay, 3, start=30), flame(0.115, "lawa", 0.4, 6).move(0, -0.33, 0), spike(0.035, 0.12, "zelazo", 4).turn(x=180).move(0, -0.48, 0))


@shared
def heart():
    """The Heart of Azgor: a lump of basalt with fire in its cracks, wide above, pointed below, about 0.62 high; tongues of flame stand on it."""
    def f(x, y, z):
        d = soft(egg(x, y, z, (-0.1, 0.09, 0), (0.15, 0.17, 0.14)), egg(x, y, z, (0.1, 0.07, 0), (0.15, 0.16, 0.14)), k=0.05)
        return soft(d, rod(x, y, z, (0, 0.0, 0), (0.01, -0.27, 0), 0.15, 0.03), k=0.08)
    lump = field(f, (-0.3, -0.36, -0.2), (0.3, 0.3, 0.2), "skala", step=0.03, tris=230)
    crack = [plate(tooth(p, w), 0.0 + 0.012, "jasna", bevel=0, back=False) for p, w in (([(-0.1, 0.2), (-0.03, 0.08), (-0.07, -0.02), (0.01, -0.2)], [0.03, 0.05, 0.045, 0.01]), ([(-0.05, 0.03), (0.07, 0.1), (0.14, 0.05)], [0.045, 0.03, 0.01]))]
    for q in crack:
        q.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + 0.142 - 0.35 * np.maximum(0, -V[:, 1]) ** 1.3], 1))
    return join(lump, both(join(*crack)), flame(0.12, "lawa", 0.6).move(-0.09, 0.22, 0), flame(0.085, "jasna", -0.5).move(0.1, 0.2, 0.0))


GATE = [(-0.74, 0), (-0.94, 0.16), (-1.0, 0.34), (-0.97, 0.5), (-0.84, 0.66), (-0.6, 0.8), (-0.3, 0.91), (0, 1.0)]


def holystaff():
    base = 2.5
    pts = lambda w, h, lo: [(x * w, lo + y * h) for x, y in GATE] + [(-x * w, lo + y * h) for x, y in GATE[-2::-1]]
    gate = poly(pts(0.54, 1.4, base - 0.06)).difference(poly(pts(0.38, 1.08, base + 0.1)))
    lining = poly(pts(0.425, 1.16, base + 0.06)).difference(poly(pts(0.35, 1.02, base + 0.13)))
    spikes = [thorn(l, 1.05).turn(z=-a).move(x, y, 0) for l, a, x, y in ((0.36, 78, 0.5, base + 0.62), (0.42, 58, 0.42, base + 0.88), (0.42, 34, 0.24, base + 1.12))]
    arm = ram([(0.2, base + 0.04, 0), (0.5, base - 0.1, 0), (0.78, base + 0.0, 0), (0.88, base + 0.24, 0), (0.8, base + 0.46, 0)], 0.1, 7, 6, t0=0.35, t1=0.74, power=0.6)
    head = join(
        slab(gate, 0.1, "zelazo", 0.035), slab(lining, 0.125, "mosiadz", 0.02), mirror(join(*spikes, arm, censer().scale(1.45).move(0.74, base - 0.12, 0))), thorn(0.5, 1.15, "mosiadz").move(0, base + 1.24, 0),
        # a keystone with his brow and eyes
        both(join(plate(poly([(0, 1.0), (0.12, 1.12), (0.2, 1.3), (0, 1.24), (-0.2, 1.3), (-0.12, 1.12)]), 0.15, "stal", bevel=0.025, sharp=False, rim=0.1, back=False).move(0, base - 0.06, 0),
                  mirror(plate(poly([(0.03, 1.04), (0.12, 1.12), (0.09, 1.16)]), 0.165, "jasna", bevel=0.0, back=False).move(0, base - 0.03, 0)))),
        chain([(0, base + 1.1, 0), (0, base + 0.78, 0)], "stal", link=0.12, r=0.022),
        heart().scale(1.12).move(0, base + 0.5, 0),
        # embers under it on the sill
        *[shard(0.07, l, "lawa", s, 5).turn(z=a).move(x, base + 0.06, 0) for x, l, a, s in ((-0.17, 0.17, 14, 1), (0.02, 0.13, 0, 2), (0.18, 0.19, -12, 3))],
    )
    return join(
        grip(-0.62, 0.62), *[grip(a, b, 0.085, m) for a, b, m in ((-1.2, -0.62, "zelazo"), (0.62, 1.4, "zelazo"), (1.4, 2.2, "stal"))], *[hoop(0.095, y, 0.1) for y in (-0.62, 0.62)],
        hoop(0.085, 1.4, 0.12, thick=0.045), *[sweep(spiral(1.46, 2.16, 0.1, 0.75, 9, a), 0.034, "lawa" if a % 180 else "mosiadz", sides=4) for a in (0, 90, 180, 270)],
        turned([(0.085, 0), (0.17, 0.04), (0.12, 0.14), (0.24, 0.28), (0.3, 0.34), (0.2, 0.4)], "zelazo", at=(0, 2.12, 0), sides=9, e=0.7), ring(claw(0.24, 1.1, "mosiadz").turn(z=-140).move(0.14, 2.18, 0), 4, start=45),
        spearfoot(0.62, 0.09).move(0, -1.18, 0), head.turn(y=90),
    )


# ------------------------------------------------------------------------------------------------ rarity

def spur_():
    """Azgor's horn: out, then up; ringed, its point still molten."""
    rs = [0.13, 0.15, 0.115, 0.135, 0.095, 0.105, 0.06, 0]
    m = sweep(curve([(0, 0, 0), (-0.16, 0.3, 0), (-0.1, 0.68, 0), (0.3, 1.0, 0)], 8), rs, "rog", sides=4, phase=45, up=(0, 0, 1), caps=(False, False), e=0.8)
    for i in range(len(m.F)):
        m.M[i] = "jasna" if i >= 20 else "lawa" if i in range(12, 16) else "rog"
    return m


def noble_():
    """The horn of a lord: heavy brass with two raised rings and a molten point, bent like the horns on his brow."""
    P = curve([(0, 0, 0), (-0.11, 0.24, 0), (-0.13, 0.52, 0), (0.02, 0.8, 0), (0.36, 1.0, 0)], 9)
    rs = [0.125, 0.165, 0.135, 0.15, 0.12, 0.125, 0.085, 0.055, 0]
    ms = ["mosiadz"] * 6 + ["lawa", "jasna"]
    m = sweep(P, rs, "mosiadz", sides=4, phase=0, flat=0.8, up=(0, 0, 1), caps=(False, False), e=lambda t: 0.9 - 0.4 * (t > 0.6))
    for i in range(len(m.F)):
        m.M[i] = ms[min(7, i // 4)]
    return m


MOTIF = dict(spur=spur_, noble=noble_, trim="mosiadz", gem="lawa", glow="jasna", cloth="tkanina")
SPOTS = {
    "staff": dict(socket=2.3, r=0.1, hands=0.66, wing_y=1.72, wing_out=0.12, R=0.4, centre=(0, 2.36, 0)),
    "hammer2h": dict(socket=2.36, r=0.1, hands=1.2, cheek=0.24, centre=(0, 2.26, 0)),
    "longbow": dict(limb=curve(HORN, 24), r=0.13, string=(-0.4, 2.5)),
    "runestaff": dict(socket=1.66, r=0.1, hands=0.66, wing_y=1.22, wing_out=0.12, R=0.31, centre=(0, 3.86, 0)),
    "holystaff": dict(socket=2.2, r=0.1, hands=0.66, wings=0, wing_size=0.72, wing_y=1.2, wing_out=0.12, R=0.4, centre=(0, 2.32, 0)),
}
