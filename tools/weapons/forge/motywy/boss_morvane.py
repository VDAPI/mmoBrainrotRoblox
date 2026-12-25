"""Morvane, Queen of the Crypts (tier 45): six trophies. What tells her: the tall thorny crown of old gold with amethysts, the torn violet
shroud, her pale hands with black nails, the lancet arches of her tomb and the cold cyan light of the souls she keeps. The two unique
pieces (scepter, bow) follow their own icons: yellowed bone, garnets, black wisps of shadow. Spur of the ornaments: a thorn of black
iron with barbs; the noble one is a tine of her crown."""
import math
import random

from geo import *
from mats import *

TIER = 45
IDS = {"scepter": "unique_morvane_scepter", "bow": "unique_morvane_bow", "saber1h": "legend_morvane_warrior", "crossbow": "legend_morvane_hunter",
       "staff": "legend_morvane_mage", "flail1h": "legend_morvane_cleric"}
ORDER = list(IDS)
MATS = {
    "kosc": bone("#c8b288", lo="#3d2c1a", wear="#fff3d6", cracks=0.28, rough=0.5),
    "zloto": metal("#b98f4a", lo="#2b1c0e", wear="#ffe6a8", edge="#e3bd74", hammer=0.4, rough=0.32),
    "zelazo": metal("#35303c", lo="#0a080d", wear="#9d90b0", edge="#b9a9cf", hammer=0.45, rough=0.42, metallic=0.6),
    "ostrze": metal("#6f6787", lo="#231d33", wear="#d5caee", edge="#f6f0ff", engrave=0.55, pattern="vines", scale=0.55, rough=0.26),
    "uchwyt": leather("#2a222d", lo="#08060a", wear="#7a6a80", wrap=0.075, cross=True),
    "krwawnik": leather("#6e1720", lo="#22060a", wear="#c06058", wrap=0.075),
    "calun": cloth("#5d3683", lo="#1f0f33", wear="#b08bd6", weave=0.4, trim="#8d63b8"),
    "cien": leather("#17131d", lo="#050407", wear="#4b3f5e", grain=0.3, rough=0.8),
    "blada": bone("#c9c1cf", lo="#6a5c78", wear="#ffffff", cracks=0.1, rough=0.55),
    "pazur": bone("#1c1622", lo="#060408", wear="#8c7a9e", cracks=0.0, rough=0.25),
    "mrok": stone("#0b0810", lo="#030204", wear="#1b1424", cracks=0.0, rough=0.6),
    "ametyst": gem("#8d35d8", lo="#35106a", core="#e2b0ff", veins=0.5, scale=0.7),
    "granat": gem("#b01024", lo="#40040c", core="#f2463e", veins=0.3, scale=0.6),
    "dusza": gem("#39d3cf", lo="#0c7a86", core="#dcfffa", veins=0.7, scale=0.8),
    "szklo": gem("#23a9b4", lo="#0a4c62", core="#a9fff4", veins=0.55, scale=1.1),
    "ciecwa": leather("#cfc6d8", lo="#6e637c", grain=0.1),
}
for _k, _d in dict(kosc=1.0, zloto=0.85, zelazo=0.7, ostrze=1.2, uchwyt=0.6, krwawnik=0.7, calun=0.6, cien=0.35, blada=1.3, pazur=0.6, mrok=0.3, szklo=0.8,
                   ciecwa=0.3).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ small parts

def pale(t):
    return 1 if t < 0.45 else 1 - 0.7 * (t - 0.45) / 0.55


def both(m):
    """On both faces (+-Z)."""
    return join(m, m.copy().turn(y=180))


@shared
def grip(a, b, r=0.095, mat="uchwyt"):
    return sweep(line((0, a, 0), (0, b, 0), 3), r, mat, sides=10, caps=(False, False))


@shared
def _hoop(r, h, mat, thick):
    return turned([(r * 0.92, -h / 2), (r + thick, -h * 0.36), (r + thick * 1.35, 0), (r + thick, h * 0.36), (r * 0.92, h / 2)], mat, sides=8, e=0.8)


def hoop(r, y, h=0.08, mat="zloto", thick=0.028):
    return _hoop(r, h, mat, thick).move(0, y, 0)


@shared
def _tine(l, mat, barbs):
    """A needle of her crown along +Y: a knot on its waist, a long point, two barbs under it."""
    r = 0.075 * l
    out = [turned([(r * 1.0, -0.06 * l), (r * 0.62, 0.2 * l), (r * 1.15, 0.32 * l), (r * 0.7, 0.42 * l), (0, l)], mat, sides=4, e=lambda t: 1 - 0.7 * t)]
    if barbs:
        b = turned([(r * 0.55, 0), (0, 0.24 * l)], mat, sides=3, e=0.6)
        out += [b.copy(twin=False).turn(z=-52).move(r * 0.5, 0.31 * l, 0), b.copy().turn(z=52).move(-r * 0.5, 0.31 * l, 0)]
    return join(*out)


def tine(l, fat=1.0, mat="zloto", barbs=True):
    b = min((0.2, 0.42), key=lambda q: abs(math.log(q / l)))
    k = l / b
    return _tine(b, mat, barbs).scale(k * fat, k, k * fat)


@shared
def _thorn(l, mat):
    return horn([(0, -0.05 * l, 0), (-0.06 * l, 0.4 * l, 0), (0.04 * l, 0.75 * l, 0), (0.3 * l, l, 0)], 0.13 * l, mat, sides=5, n=5, power=0.75, e=pale)


def thorn(l, fat=1.0, mat="kosc", left=False):
    k = l / 0.25
    return _thorn(0.25, mat).scale(k * fat * (-1 if left else 1), k, k * fat)


@shared
def _stone(mat, set_):
    """A cut stone in its setting, looking at +Z, its radius 0.1."""
    return join(turned([(0.1, 0), (0.07, 0.045), (0, 0.06)], mat, sides=6, smooth=False, e=0.6),
                turned([(0.13, -0.02), (0.135, 0.015), (0.1, 0.018)], set_, sides=6, e=0.7)).turn(x=90)


def stone_(r, mat="ametyst", set_="zloto", tall=1.0):
    k = r / 0.1
    return _stone(mat, set_).scale(k, k * tall, k)


@shared
def _gem6(mat):
    return turned([(0.05, -0.01), (0.036, 0.024), (0, 0.032)], mat, sides=6, smooth=False, e=0.6).turn(x=90)


def crown(R, h, n=6, squash=1.0, lean=12, mat="zloto", gems="ametyst", thick=0.03, sides=12, small=0.55):
    """The queen's crown on a ring of radius R round the Y axis: tall tines, small ones between, stones on the band; h = the tall tines."""
    b = 0.3 * h
    band_ = turned([(R - 0.012, 0), (R + thick, 0.02), (R + thick * 0.6, b * 0.5), (R + thick * 1.1, b * 0.92), (R - 0.012, b)], mat, sides=sides, e=0.75)
    inner = turned([(R - 0.02, b), (R - 0.02, 0)], mat, sides=sides, e=0.8)
    out = [band_, inner,
           ring(tine(h, 1.15, mat).turn(z=-lean).move(R + 0.005, b * 0.8, 0), n),
           ring(tine(h * small, 1.2, mat, False).turn(z=-lean).move(R + 0.005, b * 0.8, 0), n, start=180 / n)]
    if gems:
        out.append(ring(_gem6(gems).scale(b * 0.4 / 0.05).turn(y=90).move(R + thick * 0.7, b * 0.48, 0), n))
    return join(*out).scale(1, 1, squash)


@shared
def shred(l, w, seed=0, mat="calun", sway=0.12, cuts=4, t=0.011):
    """A torn strip of the shroud: it hangs from the origin down (-Y), l long, w wide at the top, with notches, a hole and a split end."""
    rng = random.Random(seed)
    n = 4
    up, dn = [(0, w / 2)], [(0, -w / 2)]
    for i in range(1, n + 1):
        s = i / (n + 0.6)
        k = w / 2 * (1 - 0.55 * s)
        for side, q in ((1, up), (-1, dn)):
            j = rng.uniform(-0.05, 0.08)
            q.append(((s + j) * l, side * k * rng.uniform(0.9, 1.25)))
            q.append(((s + j - 0.035) * l, side * k * rng.uniform(0.35, 0.7)))
    a, b = l * rng.uniform(0.92, 1.0), l * rng.uniform(0.78, 0.9)
    p = poly(up + [(a, w * 0.16), (l * 0.74, 0.0), (b, -w * 0.2)] + dn[::-1])
    p = max(getattr(p, "geoms", [p]), key=lambda q: q.area)
    p = p.difference(affinity.translate(affinity.scale(disc(1, 4), 0.07 * l, 0.12 * w), 0.45 * l, 0.03 * w)).simplify(0.002)
    m = plate(p, t, mat, bevel=0, strips=cuts)
    ph = rng.uniform(0, 6)

    def bend(V):
        s = V[:, 0] / l
        V[:, 2] += sway * l * (np.sin(5.2 * s + ph) - math.sin(ph)) * s ** 0.7 * 0.6 + 0.12 * w * np.sin(V[:, 1] / w * 5 + 3 * s)
        V[:, 1] += sway * l * np.sin(3.4 * s + ph * 1.7) * s * 0.5
        return V
    return m.warp(bend).turn(z=-90)


@shared
def wisp(seed, l=1.0, r=0.075, mat="cien"):
    """A lock of shadow or hair along +Y, waving towards +X."""
    rng = random.Random(seed)
    P = [(0, 0, 0)]
    for i in range(1, 5):
        s = i / 4
        P.append(((0.62 * s ** 1.6 + (0.075 if i % 2 else -0.065) * (1 if seed % 2 else -1) * rng.uniform(0.7, 1.2)) * l, s * l * 0.92, rng.uniform(-0.1, 0.1) * l * s))
    return horn(P, r, mat, sides=3, n=10, power=0.6, flat=0.6)


def along(P, t):
    """Point and direction at the share t of the length of a path."""
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(t + 0.02) - f(t - 0.02)), al[-1]


def on_back(P, t, piece, out=0.0):
    """A piece on a limb: its +Y runs up the limb, +X looks away from the archer."""
    p, d, _ = along(P, t)
    return piece.move(out, 0, 0).turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*p)


def slab(p, t, mat, b=0.025, rim=None, **kw):
    return plate(p, t, mat, bevel=b, sharp=False, rim=t - b * 0.8 if rim is None else rim, **kw)


def lancet(w, y0, y1, h, n=6):
    """Polygon of a pointed window: half width w, its sill at y0, its arch from y1 to the point at h."""
    side = [(w * math.cos(math.pi / 2 * i / n) ** 0.72 if i < n else 0.0, y1 + (h - y1) * (i / n) ** 0.92) for i in range(n + 1)]
    return poly([(w, y0)] + side + [(-x, y) for x, y in side[::-1][1:]] + [(-w, y0)])


def front_z(f, x, y, far=0.5):
    """Where a ray along -Z meets a sculpted face."""
    z = np.linspace(far, 0, 400)
    d = f(np.full(400, x), np.full(400, y), z)
    k = np.nonzero(d < 0)[0]
    return float(z[k[0]]) if len(k) else 0.0


# ------------------------------------------------------------------------------------------------ faces

def _skull_f(x, y, z):
    x, z = np.abs(x), np.abs(z)
    d = soft(egg(x, y, z, (0, 0.1, 0), (0.205, 0.19, 0.215)), egg(x, y, z, (0, -0.1, 0.08), (0.1, 0.14, 0.13)), k=0.05)
    d = soft(d, rod(x, y, z, (0.1, -0.085, 0.185), (0.205, -0.045, 0.04), 0.034, 0.036), k=0.02)
    d = soft(d, rod(x, y, z, (0.015, 0.05, 0.225), (0.165, 0.092, 0.14), 0.036, 0.034), egg(x, y, z, (0, -0.19, 0.12), (0.095, 0.05, 0.095)), k=0.022)
    return carve(d, egg(x, y, z, (0.088, -0.008, 0.21), (0.066, 0.058, 0.11), (0, 0, -20)), egg(x, y, z, (0.0, -0.105, 0.24), (0.03, 0.055, 0.075)),
                 egg(x, y, z, (0.21, -0.17, 0.09), (0.085, 0.085, 0.14)), k=0.01)


@shared
def skull():
    """A stylized skull with two faces: the one at +Z is awake (souls burn in its eyes), the one at -Z sleeps. 0.45 wide, y -0.3 .. 0.29."""
    head = field(_skull_f, (-0.27, -0.27, -0.29), (0.27, 0.31, 0.29), "kosc", step=0.018, tris=820)
    tooth_ = turned([(0.02, 0), (0.024, -0.05), (0.012, -0.095)], "kosc", sides=4, phase=45, e=0.7)
    teeth = ring(tooth_.move(0, -0.205, 0.195), 5, start=-46, arc=92)
    dark = mirror(turned([(0.07, -0.03), (0.055, 0.0), (0, 0.012)], "mrok", sides=8, flat=0.86).turn(x=90).turn(y=20).move(0.09, -0.008, 0.155))
    eye_ = mirror(ball(0.026, "dusza", at=(0.085, -0.008, 0.16), sides=7, rings=5))
    lid = mirror(sweep([(0.05, -0.0, 0.175), (0.088, -0.02, 0.172), (0.124, 0.004, 0.155)], 0.012, "kosc", sides=4)).turn(y=180)
    nose = plate(poly([(0, 0.05), (0.03, -0.035), (0.006, -0.02), (-0.006, -0.02), (-0.03, -0.035)]), 0.03, "mrok", bevel=0).move(0, -0.105, 0.165)
    return join(head, both(join(teeth, dark, nose)), eye_, lid)


def _mask_f(x, y, z):
    x, z = np.abs(x), np.abs(z)
    d = soft(egg(x, y, z, (0, 0.02, 0), (0.17, 0.25, 0.155)), egg(x, y, z, (0, -0.19, 0.06), (0.055, 0.055, 0.065)), k=0.09)
    d = soft(d, egg(x, y, z, (0.095, -0.045, 0.1), (0.045, 0.035, 0.04)), k=0.05)
    d = carve(d, egg(x, y, z, (0.07, 0.035, 0.18), (0.052, 0.032, 0.05)), egg(x, y, z, (0.12, -0.13, 0.13), (0.045, 0.07, 0.05)), k=0.035)
    d = soft(d, rod(x, y, z, (0, 0.065, 0.142), (0, -0.05, 0.183), 0.013, 0.02), egg(x, y, z, (0.068, 0.03, 0.118), (0.036, 0.022, 0.026)), k=0.02)
    d = soft(d, rod(x, y, z, (0.018, 0.078, 0.152), (0.115, 0.09, 0.1), 0.011, 0.007), k=0.02)
    return soft(d, egg(x, y, z, (0, -0.118, 0.145), (0.038, 0.014, 0.022)), k=0.015)


@shared
def mask():
    """The queen's own face, asleep: closed lids, dark lips, a crack with soul light in it. Two-faced; 0.34 wide, y -0.24 .. 0.27."""
    head = field(_mask_f, (-0.2, -0.27, -0.24), (0.2, 0.3, 0.24), "blada", step=0.014, tris=640)

    def drawn(pts, r, mat, lift=0.002):
        P = [v3(x, y, front_z(_mask_f, x, y) + lift) for x, y in pts]
        return sweep(P, r, mat, sides=3, flat=0.6, caps=(False, False))
    lids = mirror(drawn([(0.026, 0.024), (0.045, 0.01), (0.068, 0.005), (0.092, 0.011), (0.116, 0.03)], [0.003, 0.008, 0.009, 0.008, 0.002], "pazur"))
    brow = mirror(drawn([(0.022, 0.082), (0.06, 0.098), (0.115, 0.092)], [0.007, 0.007, 0.001], "pazur"))
    lips = join(drawn([(-0.038, -0.117), (-0.016, -0.11), (0, -0.114), (0.016, -0.11), (0.038, -0.117)], [0.003, 0.011, 0.01, 0.011, 0.003], "pazur"),
                drawn([(-0.026, -0.126), (0, -0.131), (0.026, -0.126)], [0.003, 0.01, 0.003], "pazur"))
    crack = drawn([(0.07, -0.004), (0.082, -0.05), (0.066, -0.085), (0.08, -0.125), (0.066, -0.16)], [0.004, 0.009, 0.007, 0.008, 0.002], "dusza")
    return join(head, both(join(lids, brow, lips, crack)))


def _wail_f(x, y, z):
    x, z = np.abs(x), np.abs(z)
    d = soft(egg(x, y, z, (0, 0.05, 0), (0.105, 0.12, 0.085)), egg(x, y, z, (0, -0.1, 0.0), (0.07, 0.13, 0.075)), k=0.05)
    return carve(d, egg(x, y, z, (0.043, 0.045, 0.085), (0.026, 0.036, 0.05), (0, 0, 24)), egg(x, y, z, (0, -0.105, 0.085), (0.034, 0.075, 0.06)), k=0.012)


@shared
def wail():
    """A wailing shade: a small mask of bone drawn long by its cry, on both faces."""
    head = field(_wail_f, (-0.13, -0.26, -0.11), (0.13, 0.2, 0.11), "kosc", step=0.0135, tris=330)
    dark = join(mirror(ball(0.026, "mrok", at=(0.043, 0.045, 0.045), sides=6, rings=4, squash=1.3)), ball(0.032, "dusza", at=(0, -0.105, 0.032), sides=6, rings=5, squash=2.1))
    return join(head, both(dark))


# ------------------------------------------------------------------------------------------------ the unique pieces

@shared
def ogee(l, w, r=0.03):
    """A pair of ribs along +Y that bow out from the haft and close in a point, on both faces."""
    P = [(0.02, 0.0, 0.085), (w * 0.8, 0.22 * l, 0.075), (w, 0.5 * l, 0.05), (w * 0.55, 0.86 * l, 0.08), (0.0, 1.3 * l, 0.1)]
    one = sweep(curve(P, 7), [r * 0.7, r * 1.15, r * 1.25, r, r * 0.35], "kosc", sides=4, e=0.8)
    return both(mirror(one))


def scepter():
    y = 1.55
    lamp = join(turned([(0.0, 1.06), (0.12, 1.08), (0.165, 1.16), (0.165, 1.36), (0.12, 1.42), (0, 1.43)], "dusza", sides=8, smooth=False, e=0.8),
                ring(sweep(curve([(0.12, 1.02, 0), (0.215, 1.12, 0), (0.215, 1.3, 0), (0.17, 1.44, 0)], 6), [0.032, 0.027, 0.024, 0.03], "kosc", sides=5), 6, start=30),
                turned([(0.09, 0.96), (0.16, 0.99), (0.13, 1.04), (0.19, 1.08), (0.14, 1.1)], "zloto", sides=9, e=0.8),
                ring(tine(0.2, 1.4).turn(z=-118).move(0.17, 1.06, 0), 6))
    foot = join(turned([(0.09, 0.03), (0.14, 0.0), (0.09, -0.05)], "zloto", at=(0, -0.3, 0), sides=8, e=0.8), ball(0.088, "granat", at=(0, -0.41, 0), sides=9, rings=6),
                ring(horn([(0.09, -0.32, 0), (0.135, -0.41, 0), (0.09, -0.5, 0), (0.02, -0.54, 0)], 0.024, "kosc", sides=4, n=5, power=0.35), 4, start=45),
                turned([(0.03, 0), (0.055, -0.03), (0.028, -0.07), (0, -0.17)], "zloto", at=(0, -0.49, 0), sides=6, e=0.7).flip().outward())
    return join(
        foot, grip(-0.3, 0.42, 0.093), hoop(0.093, -0.26, 0.08), hoop(0.093, 0.4, 0.09), grip(0.4, 1.0, 0.06, "zelazo"),
        # her ribs climb the haft, a garnet in each gap
        *[ogee(l, w).move(0, h, 0) for h, l, w in ((0.44, 0.22, 0.13), (0.6, 0.22, 0.15), (0.76, 0.27, 0.17))],
        *[both(stone_(0.032, "granat").move(0, h, 0.1)) for h in (0.54, 0.7, 0.9)],
        lamp, skull().scale(1.06).move(0, y + 0.08, 0),
        crown(0.2, 0.3, 6, lean=15, gems="granat").turn(y=-30).move(0, y + 0.19, 0),
    )


def bow_limb(n=17):
    return curve([(0, 0.3, 0), (0.07, 0.52, 0), (0.25, 0.84, 0), (0.28, 1.2, 0), (0.12, 1.54, 0), (-0.14, 1.8, 0), (-0.24, 1.94, 0)], n)


def bow():
    P = bow_limb()
    N = len(P)

    def twine(k, r, amp, turns, z=0.7):
        """One of the bones the limb is plaited from: it swings across the limb, so gaps open between them."""
        Q = []
        for i in range(N):
            t = i / (N - 1)
            p, d, _ = along(P, t)
            a = TAU * (turns * t) + TAU * k / 3
            g = amp * math.sin(math.pi * min(1, 0.12 + 0.95 * t)) ** 0.6 * (1 - 0.45 * t)
            Q.append(p + v3(d[1], -d[0], 0) * g * math.cos(a) + v3(0, 0, g * z * math.sin(a)))
        return sweep(Q[::1], lambda t: r * (1.1 - 0.5 * t) * (1 + 0.16 * math.sin(26 * t + 2 * k)), "kosc", sides=5, e=0.8)
    limb = [twine(0, 0.05, 0.085, 1.9), twine(1, 0.046, 0.085, 1.9), twine(2, 0.04, 0.085, 1.9)]
    thorns = [on_back(P, t, thorn(l, 1.0, left=s).turn(z=a if s else -a), -0.05 if s else 0.05) for t, l, a, s in
              ((0.3, 0.26, 46, 0), (0.46, 0.3, 40, 0), (0.62, 0.24, 36, 0), (0.78, 0.2, 30, 0), (0.4, 0.2, 50, 1), (0.58, 0.18, 44, 1))]
    # shades stream from the back and hang from the tip like hair
    hair = [on_back(P, t, wisp(s, 1.0).scale(l, l, l).turn(z=-a), 0.05) for t, l, a, s in
            ((0.22, 0.42, 34, 0), (0.36, 0.46, 24, 1), (0.52, 0.5, 26, 2), (0.66, 0.52, 20, 3), (0.8, 0.5, 30, 0))]
    e = P[-1]
    tuft = [wisp(s, 1.0).scale(l * f, l, l).turn(z=a).move(e[0] + 0.03, e[1] - 0.04, 0.02 * (i % 3 - 1)) for i, (s, l, a, f) in
            enumerate(((1, 0.62, -52, 1), (2, 0.7, -78, 1.3), (3, 0.78, -104, 1.2), (0, 0.6, -128, 1), (2, 0.36, -14, 1)))]
    one = join(*limb, *thorns, *hair, *tuft,
               turned([(0.095, 0), (0.15, 0.04), (0.11, 0.1), (0.14, 0.15), (0.09, 0.19)], "zloto", at=(0, 0.25, 0), sides=9, e=0.8),
               both(stone_(0.045, "granat", tall=1.3).move(0, 0.34, 0.115)),
               on_back(P, 0.17, wail().scale(1.35, 1.25, 1.75), 0.03),
               horn([tuple(P[-3]), tuple(e), (e[0] - 0.01, e[1] + 0.13, 0), (e[0] + 0.14, e[1] + 0.26, 0)], 0.062, "kosc", sides=6, n=7, power=0.6, e=pale),
               hoop(0.045, 0, 0.07, "zloto").turn(z=40).move(*(P[-2])))
    x = e[0] - 0.05
    return join(grip(-0.27, 0.27, 0.098, "krwawnik"), mirror(one, "y"), strand([(x, -1.92, 0), (x, 1.92, 0)], 0.013, "ciecwa"))


# ------------------------------------------------------------------------------------------------ the legends

def saber_stations(n=17):
    st = []
    for i in range(n):
        s = i / (n - 1)
        c = 0.34 * math.sin(2.5 * s) - 0.66 * s ** 2.4
        w = 0.125 + 0.075 * math.sin(min(1, s / 0.7) * math.pi / 2) ** 2 if s < 0.7 else 0.2 * (1 - ((s - 0.7) / 0.3) ** 1.7)
        st.append((0.46 + 2.62 * s, c - w, c + w, 0.05 * (1 - 0.5 * s)))
    return st


def saber1h():
    st = saber_stations()
    ys = [q[0] for q in st]
    at = lambda y, i: float(np.interp(y, ys, [q[i] for q in st]))
    mid = lambda y, f=0.5: at(y, 1) + f * (at(y, 2) - at(y, 1))
    lean = lambda y: math.degrees(math.atan2(-(mid(y + 0.05) - mid(y - 0.05)), 0.1))
    shape = poly([(q[1], q[0]) for q in st] + [(q[2], q[0]) for q in st[:-1]][::-1])
    # the windows of the crypt cut through the steel, soul light behind them
    put = lambda p, y, f: affinity.translate(affinity.rotate(p, lean(y), origin=(0, 0)), mid(y, f), y)
    windows = [put(lancet(0.058 * k, -0.12 * k, 0.03 * k, 0.16 * k, 4), y, 0.42) for y, k in ((0.98, 0.95), (1.4, 1.0), (1.82, 0.95), (2.2, 0.8), (2.5, 0.6))]
    light = unary_union([w.buffer(0.03, join_style=2) for w in windows])
    # her crown runs down the back of the blade
    spine = [(at(y, 1) + 0.045, y) for y in ys[1:-3]]
    back = tooth([(at(y, 1) - 0.0, y) for y in ys[1:-2]], [0.075] * 9 + [0.06, 0.05, 0.035, 0.02, 0.01])
    crest = [tine(l, 1.15).turn(z=lean(y) + a).move(at(y, 1) - 0.01, y, 0) for y, l, a in
             ((0.92, 0.34, 66), (1.22, 0.24, 62), (1.5, 0.36, 58), (1.78, 0.24, 54), (2.04, 0.32, 50), (2.3, 0.2, 46), (2.52, 0.22, 40))]
    bowp = curve([(0.12, 0.44, 0), (0.4, 0.36, 0), (0.53, 0.08, 0), (0.46, -0.24, 0), (0.2, -0.44, 0)], 13)
    return join(
        grip(-0.38, 0.36, 0.098), hoop(0.098, 0.34, 0.09), hoop(0.098, -0.35, 0.07),
        # the pommel: an amethyst held by black nails
        ball(0.105, "ametyst", at=(0, -0.5, 0), sides=9, rings=6, smooth=False), turned([(0.09, 0.05), (0.145, 0.02), (0.13, -0.05), (0.08, -0.07)], "zloto", at=(0, -0.38, 0), sides=8, e=0.8),
        ring(horn([(0.1, -0.4, 0), (0.155, -0.5, 0), (0.09, -0.61, 0), (0.02, -0.62, 0)], 0.03, "pazur", sides=4, n=5, power=0.45), 4, start=45),
        turned([(0.04, 0.03), (0.065, -0.02), (0.05, -0.06), (0.06, -0.09), (0.0, -0.092)], "zloto", at=(0, -0.6, 0), sides=7, e=0.7).outward(),
        plate(shape.difference(unary_union(windows)), 0.05, "ostrze", bevel=0.05), plate(light, 0.014, "dusza", bevel=0),
        plate(back, 0.058, "zloto", bevel=0.02), *crest,
        # the guard is the crown itself, the blade rises out of it
        crown(0.19, 0.36, 6, squash=0.62, lean=20, gems=None).move(0, 0.4, 0), turned([(0.0, 0), (0.12, 0.01), (0.2, 0.05), (0.18, 0.09), (0, 0.095)], "zloto", at=(0, 0.35, 0), sides=12, flat=0.62, e=0.8),
        both(stone_(0.07, tall=1.35).move(0.0, 0.47, 0.125)),
        sweep(bowp, lambda t: 0.042 - 0.012 * abs(t - 0.4), "zloto", sides=6), sweep([q + v3(-0.028, 0, 0) for q in bowp[2:-2]], 0.026, "zelazo", sides=5),
        *[tine(l, 1.2).turn(z=-a).move(*along(bowp, t)[0]) for t, l, a in ((0.22, 0.2, 36), (0.4, 0.26, 70), (0.58, 0.26, 96), (0.76, 0.2, 124))],
        horn([(-0.1, 0.44, 0), (-0.3, 0.42, 0), (-0.42, 0.54, 0), (-0.4, 0.74, 0)], 0.055, "zloto", sides=6, n=7, power=0.6, e=pale),
        shred(0.36, 0.15, 3).move(0.2, -0.42, 0.0),
    )


def _hood_f(x, y, z):
    x = np.abs(x)
    d = soft(egg(x, y, z, (0, 0.04, -0.02), (0.2, 0.25, 0.22)), rod(x, y, z, (0, 0.18, -0.06), (0, 0.36, -0.2), 0.12, 0.03), k=0.07)
    d = soft(d, rod(x, y, z, (0.12, -0.18, -0.02), (0.24, -0.34, -0.1), 0.11, 0.05), egg(x, y, z, (0, -0.24, 0), (0.17, 0.12, 0.15)), k=0.08)
    d = d + 0.007 * np.sin(38 * x + 9 * y) * np.clip((0.12 - y) * 5, 0, 1)
    return carve(d, egg(x, y, z, (0, -0.03, 0.17), (0.108, 0.15, 0.2)), egg(x, y, z, (0, 0.08, 0.17), (0.07, 0.17, 0.2)), k=0.02)


@shared
def hood():
    """A mourner of the tomb guard: an empty cowl looking at +Z, two souls for eyes. y -0.4 .. 0.4."""
    head = field(_hood_f, (-0.32, -0.42, -0.3), (0.32, 0.42, 0.26), "calun", step=0.02, tris=480)
    lip = curve([(0, 0.235), (0.055, 0.15), (0.102, 0.03), (0.098, -0.09), (0.05, -0.165), (0, -0.185), (-0.05, -0.165), (-0.098, -0.09), (-0.102, 0.03), (-0.055, 0.15)], 14, closed=True)
    rim = sweep([v3(p[0], p[1], 0.03 + front_z(_hood_f, p[0] * 1.24, 0.01 + (p[1] - 0.01) * 1.2)) for p in lip], 0.015, "zloto", sides=4, closed=True, up=(0, 0, 1))
    return join(head, rim, ball(0.12, "mrok", at=(0, 0.0, 0.0), sides=9, rings=6, squash=1.4), mirror(ball(0.025, "dusza", at=(0.043, 0.015, 0.12), sides=7, rings=5)))


def crossbow():
    """The bow is the vault of the crypt, the mourner sits on its keystone and the bolt leaves through her cowl."""
    top = curve([(0, 1.36), (0.24, 1.36), (0.5, 1.3), (0.72, 1.16), (0.9, 0.92)], 13)
    low = curve([(0, 1.02), (0.24, 1.06), (0.48, 1.02), (0.68, 0.94), (0.86, 0.86)], 13)
    body = poly([(p[0], p[1]) for p in top] + [(p[0], p[1]) for p in low[::-1]])
    wins = []
    for x, a, k in ((0.24, 2, 0.98), (0.39, 9, 0.94), (0.53, 18, 0.8), (0.655, 30, 0.6)):
        yy = (np.interp(x, [p[0] for p in top], [p[1] for p in top]) + np.interp(x, [p[0] for p in low], [p[1] for p in low])) / 2
        wins.append(affinity.translate(affinity.rotate(lancet(0.052 * k ** 0.5, -0.12 * k, 0.0, 0.125 * k, 3), -a, origin=(0, 0)), x, yy))
    wins = unary_union(wins)
    side = lambda m: m.turn(y=-90)
    half = join(
        side(plate(body.difference(wins), 0.055, "zelazo", bevel=0.022, edge="zloto", sharp=False, rim=0.036)), side(plate(wins.buffer(0.015, join_style=2), 0.012, "szklo", bevel=0)),
        *[side(tine(l, 1.2).turn(z=-a).move(x, y, 0)) for x, y, l, a in ((0.315, 1.34, 0.3, 10), (0.46, 1.3, 0.34, 20), (0.6, 1.235, 0.3, 32), (0.73, 1.14, 0.26, 46))],
        horn([(0, 1.02, 0.76), (0, 0.9, 0.88), (0, 0.76, 0.93), (0, 0.66, 0.86)], 0.06, "pazur", sides=6, n=7, power=0.6, e=pale), hoop(0.062, 0, 0.09).turn(x=40).move(0, 0.95, 0.835),
        # mourning crape hangs from the vault
        *[side(shred(l, w, s).move(x, y, 0.03)) for x, y, l, w, s in ((0.27, 1.07, 0.5, 0.2, 5), (0.46, 1.04, 0.62, 0.2, 6), (0.64, 0.97, 0.46, 0.17, 7))],
    )
    back = [(-0.27, -0.66, 0), (-0.2, -0.46, 0), (-0.09, -0.28, 0), (-0.03, -0.14, 0)]
    # the butt closes like the lid of a coffin
    lid = poly([(-0.2, -0.76), (0.0, -0.78), (0.03, -0.56), (-0.02, -0.34), (-0.1, -0.22), (-0.2, -0.34), (-0.34, -0.62)])
    return join(
        sweep(curve(back, 6), [0.17, 0.15, 0.12, 0.1], "zelazo", sides=8, flat=0.7, up=(0, 0, 1)), sweep(line((-0.03, -0.18, 0), (-0.03, 0.3, 0), 3), 0.102, "uchwyt", sides=10),
        slab(lid, 0.12, "zelazo", 0.03), both(plate(lid.buffer(-0.03).difference(lid.buffer(-0.065)), 0.016, "zloto", bevel=0, back=False).move(0, 0, 0.118)),
        both(plate(affinity.translate(affinity.rotate(lancet(0.05, -0.12, 0.0, 0.14, 4), -20, origin=(0, 0)), -0.13, -0.54), 0.014, "szklo", bevel=0, back=False).move(0, 0, 0.12)),
        join(plate(lancet(0.05, -0.12, 0.0, 0.12, 3).buffer(0.018, join_style=2), 0.012, "zloto", bevel=0, back=False).turn(y=90).turn(z=-3).move(0.017, -0.67, 0), plate(lancet(0.045, -0.115, 0.0, 0.11, 3), 0.02, "szklo", bevel=0, back=False).turn(y=90).turn(z=-3).move(0.017, -0.67, 0)),
        stone_(0.05, tall=1.3).turn(y=90).turn(z=18).move(0.0, -0.43, 0),
        *[tine(l, 1.3).turn(z=a).move(x, y, 0) for x, y, l, a in ((-0.33, -0.62, 0.2, 100), (0.02, -0.76, 0.18, 230))],
        slab(poly([(0.09, 0.22), (0.09, 1.2), (-0.1, 1.2), (-0.16, 0.9), (-0.18, 0.42), (-0.12, 0.22)]), 0.1, "zelazo", 0.03),
        slab(box(0.08, 0.26, 0.135, 1.16), 0.045, "zloto", 0.012), hoop(0.1, 0.27, 0.09).move(-0.03, 0, 0),
        # an arcade along both cheeks of the stock
        both(join(*[plate(lancet(0.045, -0.13, 0.0, 0.09, 3).buffer(0.014, join_style=2), 0.012, "zloto", bevel=0, back=False).turn(z=-90).move(-0.05, y, 0.097) for y in (0.5, 0.78)],
                  *[plate(lancet(0.04, -0.12, 0.0, 0.085, 3), 0.018, "szklo", bevel=0, back=False).turn(z=-90).move(-0.05, y, 0.098) for y in (0.5, 0.78)])),
        mirror(half, "z"),
        strand([(0.13, 0.9, 0.87), (0.155, 0.5, 0.0), (0.13, 0.9, -0.87)], 0.013, "ciecwa"),
        turned([(0.018, 0), (0.018, 0.36), (0.045, 0.38), (0, 0.54)], "kosc", at=(0.17, 0.5, 0), sides=5),
        hood().scale(1.0).turn(y=90).turn(z=16).move(0.05, 1.22, 0),
        sweep(curve([(-0.13, 0.5, 0), (-0.3, 0.42, 0), (-0.31, 0.24, 0), (-0.13, 0.18, 0)], 8), 0.025, "zloto", sides=5), thorn(0.15, 0.9, "pazur").turn(z=170).move(-0.14, 0.4, 0),
    )


def staff():
    """Her own likeness asleep in a lancet of the crypt, soul light in the glass behind her."""
    c = 2.96
    out_, in_ = lancet(0.49, 2.42, 3.02, 3.78, 6), lancet(0.4, 2.5, 3.03, 3.64, 6)
    bars = unary_union([tooth([(0, c + 0.05), (0.9 * math.cos(math.radians(a)), c + 0.05 + 0.9 * math.sin(math.radians(a)))], 0.022) for a in (18, 42, 66, 90, 114, 138, 162)] + [affinity.translate(disc(0.32, 9, 0.29), 0, c + 0.05)]).intersection(in_.buffer(0.02))
    foot = poly([(-0.49, 2.44), (0.49, 2.44), (0.36, 2.34), (0.2, 2.3), (0.13, 2.16), (-0.13, 2.16), (-0.2, 2.3), (-0.36, 2.34)])
    # the outer slopes of the arch and the thorns that grow on them
    edge = [p for p in out_.exterior.coords]
    slope = lambda y: max(p[0] for p in edge) if y < 3.02 else float(np.interp(y, *zip(*sorted((q[1], q[0]) for q in edge if q[0] >= 0 and q[1] >= 3.02))))
    crockets = mirror(join(*[tine(l, 1.2).turn(z=-a).move(slope(y) - 0.02, y, 0) for y, l, a in ((3.16, 0.34, 64), (3.38, 0.4, 50), (3.58, 0.34, 36))]))
    pinnacle = mirror(join(turned([(0.05, 2.3), (0.075, 2.36), (0.05, 2.42), (0.05, 2.9), (0.08, 2.94), (0.055, 3.0)], "zelazo", sides=6, e=0.75), hoop(0.06, 2.95, 0.07),
                           tine(0.42, 1.35).move(0, 3.0, 0), thorn(0.18, 1.0, "pazur").turn(z=180).move(0, 2.34, 0)).move(0.53, 0, 0))
    veil = mirror(join(shred(0.95, 0.24, 11, cuts=3).turn(z=9).move(0.6, 3.0, 0.0)))
    wrap_ = ribbon(spiral(1.5, 2.16, 0.105, 2.6, 17), 0.06, "calun", t=0.012, side=(0, 1, 0))
    return join(
        *[grip(p, q, 0.088, m) for p, q, m in ((-1.6, -0.72, "zelazo"), (-0.72, 0.72, "uchwyt"), (0.72, 2.2, "zelazo"))], *[hoop(0.088, y, 0.09, thick=0.032) for y in (-0.72, 0.72, 1.36, 2.12)],
        turned([(0.085, 0.05), (0.14, 0.0), (0.09, -0.07), (0.12, -0.12), (0.05, -0.2), (0, -0.4)], "zloto", at=(0, -1.58, 0), sides=6, e=0.7).outward(),
        ring(tine(0.2, 1.3, barbs=False).turn(z=-150).move(0.1, -1.56, 0), 4, start=45),
        wrap_, shred(0.7, 0.2, 14).move(0.1, 1.62, 0.02),
        slab(foot, 0.13, "zelazo", 0.03), slab(out_.difference(in_), 0.1, "zloto", 0.035), plate(in_.buffer(0.02), 0.016, "szklo", bevel=0), plate(bars, 0.036, "zelazo", bevel=0),
        ring(stone_(0.06, tall=1.3).move(0, 2.31, 0.13), 2), crockets, tine(0.44, 1.5).move(0, 3.7, 0), pinnacle, veil,
        mask().scale(1.3).move(0, c, 0), crown(0.2, 0.42, 5, lean=10, sides=8).turn(y=-90).move(0, c + 0.17, 0),
        # a high collar of black lace under the chin
        turned([(0.1, 2.42), (0.11, 2.52), (0.2, 2.66), (0.17, 2.66), (0.09, 2.54)], "calun", sides=9),
    )


FLAIL = (0.56, 1.6, 0)


@shared
def finger(l, seed=0):
    """A finger along +Y that closes towards +X: knuckles, a long black nail."""
    P = curve([(0, 0, 0), (-0.03 * l, 0.4 * l, 0), (0.14 * l, 0.74 * l, 0), (0.4 * l, 0.7 * l, 0), (0.46 * l, 0.5 * l, 0)], 9)
    r = 0.095 * l
    return join(sweep(P, [r, r * 0.8, r * 1.08, r * 1.1, r * 0.76, r * 1.0, r * 0.95, r * 0.72, r * 0.6], "blada", sides=5),
                horn([tuple(P[-2] + v3(0.015 * l, 0, 0)), (0.47 * l, 0.5 * l, 0), (0.4 * l, 0.3 * l, 0), (0.24 * l, 0.16 * l, 0)], r * 0.75, "pazur", sides=4, n=4, power=0.7, e=pale))


def hand():
    """The queen's hand rising from its sleeve, closed on the chain. Wrist at the origin, palm to +X."""
    f = lambda x, y, z: soft(rod(x, y, z, (0, -0.06, 0), (0, 0.1, 0), 0.066, 0.06), egg(x, y, z, (0, 0.24, 0), (0.06, 0.13, 0.12)), k=0.06)
    palm = field(f, (-0.1, -0.14, -0.15), (0.1, 0.4, 0.15), "blada", step=0.02, tris=150)
    fs = [finger(0.38).scale(k).turn(x=a).move(0.0, 0.31 + d, z) for z, a, k, d in ((-0.09, -9, 0.9, -0.02), (-0.031, -3, 1.04, 0.01), (0.03, 3, 1.08, 0.01), (0.088, 9, 0.98, -0.01))]
    thumb = finger(0.38).scale(0.82).turn(z=-34).turn(y=-38).move(0.04, 0.17, 0.1)
    return join(palm, *fs, thumb)


def flail1h():
    c, R = FLAIL, 0.27

    def bandage(tilt, off, w):
        """The shroud wound round the ball: a strip on a circle of the sphere."""
        q = math.sqrt(R * R - off * off) + 0.012
        P = [(q * math.cos(a), off, q * math.sin(a)) for a in [TAU * i / 14 for i in range(15)]]
        m = ribbon(P, w, "calun", t=0.016, side=(0, 1, 0))
        return m.turn(**tilt).move(*c)
    crown_ = join(turned([(R - 0.01, -0.06), (R + 0.045, -0.045), (R + 0.03, 0), (R + 0.045, 0.045), (R - 0.01, 0.06)], "zloto", sides=14, e=0.75),
                  ring(tine(0.34, 1.35).turn(z=-90).move(R + 0.01, 0, 0), 8), ring(stone_(0.042).turn(y=90).move(R + 0.03, 0, 0), 8, start=22.5)).turn(z=-16, x=16).move(*c)
    up = join(turned([(0.21, 0), (0.18, 0.07), (0.08, 0.12), (0.06, 0.17), (0.0, 0.18)], "zloto", at=(c[0], c[1] + 0.2, 0), sides=8, e=0.8),
              turned([(0.21, 0), (0.17, 0.07), (0.07, 0.12), (0.075, 0.16), (0, 0.42)], "zloto", at=(c[0], c[1] - 0.2, 0), axis=(0, -1, 0), sides=8, e=0.7).outward())
    tails = [shred(l, w, s).turn(z=a).turn(y=t).move(c[0] + x, y, z) for l, w, s, a, t, x, y, z in
             ((0.95, 0.24, 21, 10, 0, 0.14, 1.48, 0.16), (0.78, 0.22, 22, -8, 0, -0.14, 1.44, 0.12), (0.9, 0.22, 23, 0, 180, 0.0, 1.46, -0.16))]
    return join(
        grip(-0.28, 0.44, 0.1), hoop(0.1, -0.25, 0.08), hoop(0.1, 0.42, 0.09),
        turned([(0.09, 0.04), (0.14, 0.0), (0.12, -0.06), (0.05, -0.09)], "zloto", at=(0, -0.28, 0), sides=8, e=0.8).outward(), ball(0.075, "ametyst", at=(0, -0.38, 0), sides=8, rings=6, smooth=False),
        ring(tine(0.2, 1.3, barbs=False).turn(z=-160).move(0.09, -0.3, 0), 4, start=45),
        # a sleeve of torn lace, a bracelet of thorns, her hand
        turned([(0.09, 0.42), (0.13, 0.48), (0.18, 0.62), (0.155, 0.62), (0.08, 0.5)], "calun", sides=9), ring(shred(0.32, 0.18, 25, cuts=2).turn(z=16).move(0.15, 0.63, 0), 4, start=20),
        turned([(0.075, 0), (0.115, 0.02), (0.1, 0.05), (0.115, 0.08), (0.075, 0.1)], "zloto", at=(0, 0.6, 0), sides=9, e=0.8), ring(tine(0.2, 1.2, barbs=False).turn(z=-50).move(0.1, 0.66, 0), 5),
        hand().turn(y=-34).move(0, 0.74, 0),
        chain(curve([(0.09, 0.98, 0.05), (0.02, 1.3, 0.03), (0.02, 1.66, 0), (0.12, 2.06, 0), (0.34, 2.22, 0), (0.52, 2.13, 0), (c[0], 1.95, 0)], 16), "zloto", link=0.2, r=0.034),
        ball(R - 0.03, "dusza", at=c, sides=14, rings=9),
        bandage(dict(z=62, y=20), 0.02, 0.075), bandage(dict(z=-58, y=-25), 0.09, 0.06), bandage(dict(z=-48, y=40), -0.1, 0.065), bandage(dict(x=74, z=10), 0.0, 0.055),
        crown_, up, *tails,
    )


# ------------------------------------------------------------------------------------------------ ornaments

def spur_():
    """A thorn of black iron, two barbs on its outer side."""
    b = turned([(0.055, 0), (0, 0.3)], "zelazo", sides=3, e=0.4)
    return join(sweep(curve([(0, 0, 0), (-0.07, 0.36, 0), (0.0, 0.7, 0), (0.24, 1.0, 0)], 6), [0.1, 0.09, 0.115, 0.08, 0.055, 0], "zelazo", sides=5, caps=(False, False), e=pale),
                b.copy(twin=False).turn(z=48).move(-0.06, 0.36, 0), b.turn(z=-60).move(0.02, 0.5, 0))


def noble_():
    """A tine of the queen's crown: a needle over a pierced knot, an amethyst in it."""
    loop = sweep(arc((0, 0.36, 0), 0.088, -90, 270, 9, squash=1.7)[:-1], 0.03, "zloto", sides=3, closed=True, up=(0, 0, 1), e=0.6)
    needle = turned([(0.036, 0.48), (0.07, 0.55), (0.032, 0.62), (0, 1.0)], "zloto", sides=4, e=0.5)
    root = turned([(0.06, 0), (0.036, 0.24)], "zloto", sides=4, e=0.8)
    return join(loop, needle, root, turned([(0, 0.24), (0.056, 0.36), (0, 0.49)], "ametyst", sides=4, smooth=False, e=0.5))


MOTIF = dict(spur=spur_, noble=noble_, trim="zloto", gem="ametyst", glow="dusza", cloth="calun")
SPOTS = {
    "scepter": dict(socket=1.0, r=0.085, wing_y=1.1, wing_out=0.2, centre=(0, 2.0, 0)),
    "bow": dict(limb=bow_limb(), r=0.1, string=(-0.29, 1.92)),
    "saber1h": dict(blade=saber_stations(), guard=0.47, r=0.098, neck=0.33, guard_t=0.14, low=-0.69),
    "crossbow": dict(front=1.56, tip=(0.0, 0.92, 0.88), top=0.0, butt=0.12),
    "staff": dict(socket=2.18, r=0.095, hands=0.72, wing_y=2.3, wing_out=0.42, centre=(0, 3.92, 0)),
    "flail1h": dict(socket=0.5, r=0.1, centre=FLAIL, R=0.42, hands=0.36),
}
