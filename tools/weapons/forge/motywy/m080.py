"""Tier 80, the harpies of the Ice Peaks: cold bright silver in overlapping plates, whole wings of white feathers dipped in ice blue, talons,
hoarfrost with icicles on the edges, dark hide on the grips. Spur of the ornaments: a harpy's talon."""
import math

import geo
from geo import *
from mats import *

TIER = 80
MATS = {
    "srebro": metal("#94a3b0", lo="#2a353f", wear="#f3f9ff", edge="#ffffff", hammer=0.35, rough=0.32, metallic=0.6),
    "jasne": metal("#c2cfd9", lo="#5f6e7a", wear="#ffffff", edge="#ffffff", hammer=0.3, rough=0.32, metallic=0.55),
    "piorost": metal("#606e7b", lo="#1c242c", wear="#dcebf6", edge="#f4fbff", engrave=0.5, pattern="feathers", scale=1.1, hammer=0.2, rough=0.33, metallic=0.6),
    "stal": metal("#4e5a65", lo="#161d24", wear="#b9cad8", hammer=0.5, rough=0.42, metallic=0.65),
    "czern": metal("#39434d", lo="#12181e", wear="#8fa2b2", hammer=0.6, rough=0.5),
    "ryta": metal("#6c7a87", lo="#19212a", wear="#dbe8f2", engrave=0.55, pattern="vines", scale=0.4, hammer=0.2, rough=0.36, metallic=0.6),
    "lod": gem("#35bfdc", lo="#0b5f8c", core="#d2faff", veins=0.6, scale=0.55),
    "blask": gem("#8ff0ff", lo="#2fb4dc", core="#ffffff", veins=0.6, scale=0.8),
    "sopel": gem("#c3ebf6", lo="#6bbdd8", core="#ffffff", veins=0.35, scale=0.5, rough=0.2),
    "szron": stone("#eaf4fb", lo="#a5c3d8", wear="#ffffff", cracks=0.0, rough=0.8),
    "pioro": feather("#f4f8fa", lo="#b9c5cf", tip="#43c6e2"),
    "piorob": feather("#e4eaef", lo="#96a4b1", tip="#f7fbfd"),
    "pioros": feather("#76838f", lo="#333d48", tip="#c4d6e2"),
    "dutka": bone("#c8d2d9", lo="#66727e", cracks=0.05),
    "skora": leather("#3d2c26", lo="#130c0a", wear="#8a6a58", wrap=0.11),
    "szpon": bone("#3a4752", lo="#141b22", wear="#a9c0d0", cracks=0.15, rings=0.2, rough=0.4, tip="#eefaff"),
    "hebel": leather("#2e2320", lo="#0f0a09", wear="#75604f", grain=0.25),
    "drewno": wood("#3c3230", lo="#141010", wear="#82736a"),
    "lupek": stone("#66757f", lo="#36424d", wear="#c3d3de", cracks=0.4, glow="#93b6c6"),
    "oprawa": leather("#465663", lo="#18212a", wear="#a5bccb", grain=0.35),
    "wstazka": cloth("#5f9db8", lo="#234a5e", wear="#c2e4f0"),
    "kartki": paper("#c9ccc6", lo="#7d8582"),
    "ciecwa": leather("#a8d3e2", lo="#5c8ea3", grain=0.1),
}
for _k, _d in dict(piorost=1.1, srebro=0.95, stal=0.65, czern=0.5, ryta=1.0, skora=0.75, hebel=0.4, drewno=0.4, pioro=1.25, piorob=1.15, pioros=1.1, dutka=0.5, sopel=0.6,
                   szron=0.45, lupek=0.9, oprawa=0.6, kartki=0.3, lod=1.0).items():
    MATS[_k]["density"] = _d

band_, turned_ = shared(band), shared(turned)


# ------------------------------------------------------------------------------------------------ feathers and wings

def vane(st, mat, shaft="dutka", t=0.02, sw=0.012, cup=0.08, q=0.7):
    """A feather along +Y from stations [(y, axis x, left width, right width, e), ...]; the last one ends in a point. The four half vanes share one
    chart whose X runs from the shaft outwards, so the barbs slant away from it on both sides. e = 1 the vane's colour, 0 its tip's colour.
    cup = how far the rims fall behind the shaft (share of the width). shaft=None: a plain ridge, cheaper."""
    n = len(st)
    V, right = [], max(a[3] for a in st) >= max(a[2] for a in st)
    k = 6
    for y, c, l, r, _ in st:
        s = min(sw, l * 0.6, r * 0.6) if shaft else 0.0
        z = lambda w: -cup * w * 1.6
        V += [(c - l, y, z(l)), (c - s, y, t), (c + s, y, t), (c + r, y, z(r)), (c - s, y, -t), (c + s, y, -t)]
    out = Mesh()
    out.V = np.array(V, float)
    ch, cs = next(geo._ids), next(geo._ids)

    def quad(i, a, b, rev, wide, chart, twin, m):
        """a, b = columns (inner, outer) of a strip."""
        f = [i * k + a, i * k + b, (i + 1) * k + b, (i + 1) * k + a]
        uv = []
        for j in (i, i + 1):
            y, c, l, r, _ = st[j]
            w = wide(l, r)
            uv.append(((0, y * q), (w * q, y * q)))
        uv = [uv[0][0], uv[0][1], uv[1][1], uv[1][0]]
        e = [st[i][4], st[i][4], st[i + 1][4], st[i + 1][4]]
        if rev:
            f, uv, e = f[::-1], uv[::-1], e[::-1]
        out.F.append(tuple(f)), out.UV.append(uv), out.E.append(e), out.M.append(m), out.C.append(chart), out.T.append(twin), out.S.append(True)
    for i in range(n - 1):
        quad(i, 2, 3, False, lambda l, r: r, ch, not right, mat)
        quad(i, 1, 0, True, lambda l, r: l, ch, right, mat)
        quad(i, 5, 3, True, lambda l, r: r, ch, True, mat)
        quad(i, 4, 0, False, lambda l, r: l, ch, True, mat)
        if shaft:
            quad(i, 1, 2, False, lambda l, r: sw * 2, cs, False, shaft)
            quad(i, 4, 5, True, lambda l, r: sw * 2, cs, True, shaft)
    return out.weld()


@shared
def feather_(kind="b"):
    """A feather a stud long, bent towards +X: b = white dipped in ice, k = a short white covert, s = a grey one with a pale rim."""
    if kind == "k":
        st = [(0, 0, 0.05, 0.05, 1), (0.25, 0.0, 0.17, 0.2, 1), (0.6, 0.03, 0.19, 0.22, 0.7), (0.86, 0.08, 0.11, 0.13, 0.2), (1.0, 0.13, 0, 0, 0)]
        return vane(st, "piorob", None, t=0.03, cup=0.12, q=0.5)
    y = [0, 0.09, 0.17, 0.42, 0.56, 0.6, 0.8, 0.93, 1.0]
    l = [0.015, 0.018, 0.1, 0.135, 0.135, 0.105, 0.1, 0.055, 0.0]
    r = [0.015, 0.018, 0.13, 0.185, 0.2, 0.125, 0.14, 0.075, 0.0]
    e = [1, 1, 1, 1, 0.95, 0.9, 0.42, 0.05, 0.0] if kind == "b" else [1, 1, 1, 1, 0.9, 1, 0.7, 0.2, 0.0]
    return vane([(a, 0.17 * a * a, b, c, d) for a, b, c, d in zip(y, l, r, e)], "pioro" if kind == "b" else "pioros", sw=0.014)


def quillf(kind, l, w=1.0, left=False):
    f = feather_(kind).scale(l * w, l, l * min(1.6, w))
    return f.scale(-1, 1, 1) if left else f


def wing(arm, rows, r=0.05, mat="srebro", power=0.5, knob=1.0):
    """A spread wing in the XY plane: `arm` = points of its bone from the shoulder to the wrist; rows = [(kind, n, t0, t1, a0, a1, l0, l1, width, z, left), ...]:
    n feathers rooted from the share t0 to t1 of the bone, leaning a0..a1 degrees from +Y towards +X, l0..l1 long; z = 0 one middle layer, > 0 a layer on both faces."""
    P = curve(arm, 13)
    out = [horn(arm, r, mat, n=9, sides=6, power=power, root=knob)] if r else []
    for kind, n, t0, t1, a0, a1, l0, l1, w, z, *left in rows:
        for i in range(n):
            s = i / max(1, n - 1)
            t = (t0 + (t1 - t0) * s) * 12
            k = min(11, int(t))
            p = P[k] + (P[k + 1] - P[k]) * (t - k)
            f = quillf(kind, l0 + (l1 - l0) * s, w, bool(left and left[0])).turn(z=-(a0 + (a1 - a0) * s))
            if z:
                g = f.copy().scale(1, 1, -1)
                out += [f.move(p[0], p[1], z + 0.006 * (i % 2)), g.move(p[0], p[1], -z - 0.006 * (i % 2))]
            else:
                out.append(f.turn(y=6).move(p[0], p[1], 0.011 * (i % 3 - 1)))
    return join(*out)


def hang(at, items, lean=30, turn=-20, w=1.0):
    """A bunch of feathers from one silver bead, swinging out towards +X: items = [(kind, length, spread in degrees, cord), ...]."""
    out = [turned_([(0, 0.05), (0.04, 0.02), (0.045, -0.02), (0, -0.05)], "srebro", sides=6)]
    for i, (kind, l, s, *c) in enumerate(items):
        c = c[0] if c else 0.03
        m = join(feather_(kind).scale(l * w * 1.25, l, l * w).turn(z=180, y=180 if i % 2 else 0), turned_([(0.0, 0.03), (0.028, 0.0), (0.032, -0.05), (0.02, -0.1), (0, -0.11)], "stal", sides=5))
        m.turn(y=(18, -26, 34, -14, 8)[i % 5]).move(0, -c, 0)
        if c > 0.05:
            m = join(m, sweep(line((0, 0, 0), (0, -c, 0), 2), 0.013, "hebel", sides=4, caps=(False, False)))
        out.append(m.turn(x=s * 0.35 * (1 if i % 2 else -1)).turn(z=lean + s))
    return join(*out).turn(y=turn).move(*at)


# ------------------------------------------------------------------------------------------------ silver, ice, frost

def barbs(l, w, bend=0.0, cuts=((0.42, 1), (0.6, -1), (0.7, 1)), depth=0.5, belly=0.45, root=0.3):
    """Outline of a feather cut from steel: l long, w half wide, its vane split into barbs at the cuts [(share, side), ...]."""
    def W(s):
        return w * (root + (1 - root) * math.sin(math.pi / 2 * s / belly)) if s < belly else w * max(0, 1 - ((s - belly) / (1 - belly)) ** 1.7)

    def at(s, x):
        return bend * s * s + x, s * l
    sides = {}
    for g in (1, -1):
        mine = [c for c, q in cuts if q == g]
        pts = []
        for s in (0, 0.14, 0.28, 0.45, 0.62, 0.78, 0.9):
            if all(not (c - 0.08 < s < c + 0.1) for c in mine):
                pts.append((s, W(s)))
        for c in mine:
            pts += [(c, W(c) * 1.05, 0), (c - 0.07, W(c) * (1 - depth), 1), (c + 0.07, W(c + 0.07) * 0.97, 2)]
        pts.sort(key=lambda p: next((c + 0.001 * p[2] for c in mine if len(p) > 2 and abs(p[0] - c) < 0.09), p[0]))
        sides[g] = [at(p[0], g * p[1]) for p in pts]
    return poly(sides[1] + [at(1, 0)] + sides[-1][::-1])


@shared
def steelf(l, w, bend=0.0, t=0.035, mat="piorost", bevel=0.035, cuts=((0.55, 1),), edge="srebro", belly=0.45, root=0.3):
    """A feather of silver plate along +Y from the origin."""
    return plate(barbs(l, w, bend, cuts, belly=belly, root=root), t, mat, bevel=bevel, edge=edge)


@shared
def talon(l, r, bend=0.5, mat="srebro", n=6, sides=6):
    """A claw from the origin along +Y, hooked towards +X."""
    return horn([(0, 0, 0), (-bend * l * 0.32, l * 0.42, 0), (-bend * l * 0.12, l * 0.82, 0), (bend * l * 0.45, l, 0)], r, mat, n=n, sides=sides, power=0.65)


@shared
def icicle_():
    return turned([(0.16, -0.06), (0.15, 0.1), (0.07, 0.55), (0, 1.0)], "sopel", sides=4, smooth=False, e=0.5)


def icicles(places, fat=1.0):
    """[(x, y, length, degrees from +Y towards +X[, z]), ...]"""
    return join(*[icicle_().scale(0.32 * fat * (0.6 + l), l, 0.32 * fat * (0.6 + l)).turn(z=-a).move(x, y, z[0] if z else 0) for x, y, l, a, *z in places])


def snow(path, r=0.045, flat=1.0, n=None, seed=1):
    """Hoarfrost lying along an edge: a lumpy roll that thins to nothing at both ends."""
    P = curve(path, n or max(5, 2 * len(path)))
    rng = random.Random(seed)
    q = [r * (0.75 + 0.5 * rng.random()) for _ in P]
    q[0] = q[-1] = 0.0
    return sweep(P, q, "szron", sides=5, flat=flat)


ROMB = [(0, 1.0), (-0.3, 0.32), (-0.62, 0.0), (-0.3, -0.32), (0, -1.0), (0.3, -0.32), (0.62, 0.0), (0.3, 0.32)]


@shared
def star_(h, rim=1.35):
    """A four-pointed star of ice in a silver setting, h = half its height, on the XY plane, looking at +Z."""
    return join(turned([(h, 0), (h * 0.55, h * 0.24), (0, h * 0.36)], "blask", section=ROMB, smooth=False, e=0.6),
                turned([(h * rim * 1.12, -h * 0.25), (h * rim, h * 0.12), (h * 0.9, h * 0.08)], "srebro", section=ROMB, e=0.6)).turn(x=90).scale(-1, 1, 1)


def stars(h, x, y, z, rim=1.35):
    return join(star_(h, rim).move(x, y, z), star_(h, rim).turn(y=180).move(x, y, -z))


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 5), r, mat, sides=10, caps=(False, False))


def ring_(r, y, h=0.08, mat="srebro"):
    return band_(r, 0, h, mat, sides=9).move(0, y, 0)


def haft(r, *parts, sides=9):
    return join(*[sweep(line((0, a, 0), (0, b, 0), 3), r + (0.012 if m == "skora" else 0), m, sides=sides) for a, b, m in parts])


@shared
def scute_(r, l, n=3, lean=0.05, w=1.0):
    """A cuff of pointed silver plates lying on a haft like the scales of a bird's foot, from the origin up."""
    a = TAU / n * 0.62 * w
    p = poly([(-a * r, 0), (a * r, 0), (a * r * 1.1, l * 0.5), (0, l), (-a * r * 1.1, l * 0.5)])
    one = plate(p, 0.016, "piorost", bevel=0.02, edge="srebro", strips=4)

    def f(V):
        q = r + 0.014 + lean * (V[:, 1] / l) ** 2 + V[:, 2]
        g = V[:, 0] / r
        return np.stack([q * np.sin(g), V[:, 1], q * np.cos(g)], 1)
    return ring(one.warp(f), n)


def scutes(r, y0, y1, k, n=3, lean=0.04):
    """k cuffs one above the other from y0 to y1, each turned against the last."""
    l = (y1 - y0) / k
    return join(*[scute_(r, round(l * 1.35, 3), n, lean).turn(y=180 / n * (i % 2)).move(0, y0 + i * l, 0) for i in range(k)])


@shared
def foot(r, l):
    """The end of a haft: a drop of ice between four flared silver fins; from the origin down, l long."""
    fin = plate(poly([(r * 0.3, 0.02), (r * 1.15, 0.02), (r * 2.1, -l * 0.2), (r * 1.35, -l * 0.42), (r * 0.75, -l * 0.7), (0.0, -l), (0.0, -l * 0.55), (r * 0.5, -l * 0.25)]), 0.022, "srebro", bevel=0.016, sharp=False, rim=0.01)
    return join(turned([(r, 0.05), (r * 1.35, 0.03), (r * 1.3, -0.03), (r * 0.8, -0.06)], "stal", sides=8), turned([(r * 0.7, -0.04), (r * 0.98, -l * 0.3), (r * 0.5, -l * 0.6), (0, -l * 0.9)], "lod", sides=4, smooth=False),
                ring(fin, 4))


def outline(*parts):
    """Smoothed stretches of points joined to one closed outline."""
    out = []
    for q in parts:
        out += [tuple(a[:2]) for a in curve(q, 2 * len(q) - 1)][:-1]
    return out


def slab(shape, t, mat, bevel=0.03, rim=None, **kw):
    return plate(shape, t, mat, bevel=bevel, sharp=False, rim=rim or max(0.004, t - bevel), **kw)


# ------------------------------------------------------------------------------------------------ one hand

SWORD = [(0.55, -0.13, 0.15, 0.06), (1.0, -0.15, 0.175, 0.058), (1.5, -0.17, 0.2, 0.054), (2.0, -0.2, 0.23, 0.048), (2.4, -0.2, 0.26, 0.04), (2.7, -0.08, 0.26, 0.03), (2.9, 0.08, 0.24, 0.02), (3.06, 0.2, 0.2, 0.008)]


def sword1h():
    # half a wing: silver plates overlap up the back and end in barbs, the other side is one clean ground edge
    plates = []
    for i in range(5):
        y, x = 0.56 + 0.39 * i, -0.13 - 0.018 * i
        p = poly([(0.075, y), (x - 0.02, y - 0.03), (x - 0.19, y + 0.4), (x - 0.03, y + 0.35), (-0.03, y + 0.55), (0.06, y + 0.34), (0.11, y + 0.16)])
        plates.append(plate(p, 0.092 - 0.006 * i, "piorost" if i % 2 == 0 else "srebro", bevel=0.034, edge="srebro"))
    guard = poly([(0.0, 0.3), (0.0, 0.62), (0.24, 0.6), (0.44, 0.68), (0.66, 0.6), (0.53, 0.52), (0.6, 0.34), (0.43, 0.42), (0.42, 0.25), (0.28, 0.36), (0.18, 0.28)])
    return join(
        grip(-0.36, 0.34), ring_(0.1, 0.3, 0.06), ring_(0.1, -0.33, 0.07),
        blade(SWORD, "stal", edge="srebro", bevel=0.55), *plates,
        mirror(plate(guard, 0.085, "piorost", bevel=0.045, edge="srebro")), mirror(snow([(0.1, 0.62, 0), (0.3, 0.63, 0), (0.45, 0.69, 0), (0.64, 0.61, 0)], 0.05)),
        mirror(icicles([(0.5, 0.5, 0.16, 172), (0.36, 0.34, 0.13, 180)])),
        stars(0.13, 0, 0.45, 0.085),
        foot(0.1, 0.3).move(0, -0.36, 0),
        # the first feather of the theme carries the painting of all: it hangs free, so no shadow of a neighbour is baked into it
        hang((0.1, -0.34, 0.0), [("b", 0.7, 30, 0.1), ("b", 0.6, -24)], lean=52),
    )


def saber_stations():
    st = []
    for i in range(15):
        s = i / 14
        c = 0.0 + 0.3 * math.sin(2.0 * s) - 0.78 * s ** 2.6
        w = 0.1 + 0.075 * math.sin(math.pi * min(1, s / 0.62) / 2) if s < 0.62 else 0.175 * (1 - ((s - 0.62) / 0.38) ** 1.6)
        st.append((0.42 + 2.52 * s, c - w * 0.8, c + w * 1.1, 0.052 * (1 - 0.6 * s)))
    return st


def saber1h():
    st = saber_stations()
    # the back is folded silver feathers, each a barb in the outline
    back = join(*[steelf(l, 0.105, -0.05, 0.062 - 0.004 * k, cuts=((0.62, -1),), belly=0.4, root=0.6, mat="piorost" if k % 2 else "srebro", bevel=0.03).turn(z=a).move(st[i][1] + 0.1, st[i][0] - 0.05, 0)
                  for k, (i, l, a) in enumerate(((0, 0.62, 12), (2, 0.62, 10), (4, 0.6, 12), (6, 0.56, 22), (8, 0.48, 34)))])
    bow_ = [(0.06, 0.42, 0), (0.3, 0.42, 0), (0.45, 0.2, 0), (0.42, -0.12, 0), (0.24, -0.34, 0), (0.03, -0.42, 0)]
    return join(
        grip(-0.38, 0.34, 0.098), ring_(0.098, -0.35, 0.06),
        blade(st, "stal", edge="srebro", single=True, bevel=0.75), back,
        sweep(curve(bow_, 13), lambda t: 0.035 + 0.03 * math.sin(math.pi * t), "srebro", sides=6, flat=1.3, up=(0, 0, 1)),
        icicles([(0.38, 0.36, 0.17, 60), (0.46, 0.22, 0.2, 84), (0.47, 0.05, 0.17, 95), (0.43, -0.11, 0.2, 112), (0.34, -0.25, 0.15, 130)], 1.25),
        # the shoulder of the guard: a frosted hook
        horn([(0.02, 0.42, 0), (-0.16, 0.4, 0), (-0.28, 0.5, 0), (-0.27, 0.68, 0)], 0.075, "srebro", n=7), snow([(-0.2, 0.47, 0), (-0.02, 0.5, 0), (0.2, 0.48, 0), (0.36, 0.38, 0)], 0.045),
        turned([(0.1, 0.28), (0.15, 0.34), (0.13, 0.44), (0.09, 0.52)], "stal", sides=8), stars(0.1, 0.0, 0.41, 0.115),
        turned([(0.1, 0.02), (0.14, -0.03), (0.12, -0.11), (0.05, -0.17), (0, -0.19)], "srebro", at=(0, -0.38, 0), sides=8),
        # a tail of white feathers
        hang((0.06, -0.42, 0.0), [("b", 0.86, 0), ("b", 0.76, 17), ("b", 0.5, -18), ("b", 0.56, 34), ("b", 0.28, -40)], lean=80),
    )


def axe1h():
    y = 1.55
    # the blade is a wing half folded: a straight bone above, long barbs hanging behind the ground edge
    head = poly(outline([(0.06, 0.24), (0.34, 0.24), (0.62, 0.36), (0.84, 0.6)], [(0.84, 0.6), (0.99, 0.3), (1.02, -0.06), (0.92, -0.46), (0.66, -0.94)]) +
                [(0.66, -0.94), (0.64, -0.5), (0.5, -0.72), (0.5, -0.3), (0.34, -0.5), (0.3, -0.16), (0.06, -0.2)])
    inner = poly([(0.1, 0.17), (0.36, 0.16), (0.7, 0.32), (0.76, 0.0), (0.68, -0.34), (0.58, -0.46), (0.52, -0.2), (0.42, -0.28), (0.36, -0.06), (0.1, -0.12)])
    crest = [steelf(0.6, 0.125, -0.12, 0.06 - 0.006 * i, cuts=((0.6, -1),), belly=0.4, root=0.6, mat="srebro" if i % 2 else "piorost").scale(1, l / 0.6, 1).turn(z=a).move(-0.04, y + dy, 0) for i, (l, a, dy) in
             enumerate(((0.66, 24, 0.14), (0.6, 56, 0.08), (0.46, 88, 0.0)))]
    return join(
        haft(0.09, (-0.36, 0.5, "skora"), (0.5, 1.4, "drewno")), ring_(0.1, 0.5), ring_(0.095, 1.14, 0.07), scutes(0.092, 0.55, 1.1, 2),
        turned([(0.1, 0), (0.15, 0.05), (0.13, 0.12), (0.165, 0.3), (0.14, 0.56), (0.08, 0.64), (0, 0.72)], "stal", at=(0, 1.22, 0), sides=6, flat=0.95, smooth=False),
        plate(head, 0.05, "srebro", bevel=0.09, edge="srebro").move(0, y, 0), plate(inner, 0.072, "piorost", bevel=0.026).move(0, y, 0),
        *crest, horn([(0.08, y + 0.2, 0), (0.36, y + 0.24, 0), (0.62, y + 0.36, 0), (0.86, y + 0.66, 0)], 0.085, "srebro", n=7, sides=6, power=0.45),
        snow([(0.1, y + 0.3, 0), (0.36, y + 0.3, 0), (0.62, y + 0.43, 0), (0.8, y + 0.6, 0)], 0.06),
        icicles([(1.0, y - 0.1, 0.22, 150), (0.94, y - 0.36, 0.25, 156), (0.83, y - 0.62, 0.22, 160), (0.5, y - 0.66, 0.22, 176), (0.34, y - 0.44, 0.18, 180)]),
        stars(0.15, 0.0, y + 0.08, 0.15),
        foot(0.1, 0.3).move(0, -0.32, 0),
        hang((0.09, 1.12, 0.05), [("b", 0.72, 6), ("b", 0.62, 28), ("b", 0.56, -16)], lean=20), hang((-0.09, 1.12, -0.04), [("b", 0.56, 0), ("b", 0.46, 22)], lean=30, turn=165),
    )


def mace1h():
    # a bell of six folded wings: broad plates that open towards the top, a ridge between every two, frost on the rims
    l = 0.86
    leaf_ = plate(poly([(-0.09, 0), (0.09, 0), (0.14, 0.4 * l), (0.31, 0.74 * l), (0.22, 0.82 * l), (0.0, l), (-0.22, 0.82 * l), (-0.31, 0.74 * l), (-0.14, 0.4 * l)]), 0.035, "piorost", bevel=0.04, edge="srebro", strips=2)
    out = lambda y: 0.1 + 0.46 * (y / l) ** 1.15 - 0.12 * (y / l) ** 5
    leaf_.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + out(V[:, 1]) - V[:, 0] ** 2 * 1.1], 1))
    fin = plate(poly([(0.0, 0.0), (0.12, 0.0), (0.2, 0.3), (0.42, 0.48), (0.68, 0.6), (0.53, 0.68), (0.54, 0.92), (0.36, 0.76), (0.0, 0.74)]), 0.04, "srebro", bevel=0.03)
    return join(
        haft(0.092, (-0.32, 0.5, "skora"), (0.5, 1.2, "drewno")), ring_(0.1, 0.5), scutes(0.094, 0.54, 1.0, 2),
        turned([(0.1, 0), (0.17, 0.05), (0.14, 0.12), (0.17, 0.2), (0.1, 0.3)], "stal", at=(0, 1.02, 0), sides=9),
        turned([(0.09, 0), (0.23, 0.45), (0.31, 0.66), (0.22, 0.76), (0, 0.82)], "czern", at=(0, 1.16, 0), sides=12), turned([(0.13, 0.0), (0.12, 0.08), (0, 0.32)], "lod", at=(0, 1.98, 0), sides=6, smooth=False),
        ring(leaf_.move(0, 1.18, 0), 6), ring(fin.move(0, 1.18, 0), 6),
        ring(snow([(-0.21, 0.79 * l + 1.18, out(0.8 * l) - 0.02), (0, l + 1.19, out(l) + 0.0), (0.21, 0.79 * l + 1.18, out(0.8 * l) - 0.02)], 0.055, n=5), 6),
        ring(icicle_().scale(0.18, 0.2, 0.18).turn(z=180).move(0.56, 1.8, 0), 6),
        foot(0.1, 0.34).move(0, -0.32, 0),
        hang((0.12, 1.06, 0.05), [("b", 0.72, 4), ("b", 0.62, 24), ("b", 0.52, -16)], lean=22), hang((-0.1, 1.06, -0.05), [("b", 0.56, 0), ("b", 0.44, 20)], lean=30, turn=165),
    )


FLAIL = (0.58, 1.4, 0.0)


def flail1h():
    c, R = v3(*FLAIL), 0.33
    # the head: three rows of pointed plates lapped over a ball, every point lifted off it
    p = poly([(-0.17, 0), (0.17, 0), (0.2, 0.18), (0.0, 0.46), (-0.2, 0.18)])
    scale_ = plate(p, 0.024, "jasne", bevel=0.045, edge="srebro", strips=2)

    def lap(V):
        # drawn along +Y, wrapped down the meridian of the ball; the tip stands off
        a = V[:, 1] / R
        q = R + 0.03 + V[:, 2] + 0.5 * np.maximum(0, V[:, 1] - 0.12) ** 1.6
        g = V[:, 0] / R
        return np.stack([q * np.sin(g), q * np.sin(a) * np.cos(g), q * np.cos(a) * np.cos(g)], 1)
    scale_.warp(lap)
    rows = join(*[ring(scale_.copy(twin=k > 0).turn(x=x), n, start=s) for k, (x, n, s) in enumerate(((-50, 6, 0), (-6, 7, 25), (38, 5, 0)))])
    # thorns all round, silver and ice by turns
    dirs = [v3(math.sqrt(1 - h * h) * math.cos(2.4 * i), h, math.sqrt(1 - h * h) * math.sin(2.4 * i)) for i, h in enumerate(np.linspace(-0.95, 0.66, 14))]
    prick = lambda mat: turned([(0.135, -0.05), (0.075, 0.12), (0, 0.29)], mat, sides=4, smooth=False, e=lambda t: 1 - t)
    spikes = join(*[copies(prick(m), [lambda q, d=d: q.point(d, d * (R + 0.02)) for d in ds]) for m, ds in (("jasne", [d for i, d in enumerate(dirs) if i % 4 != 1][::-1]), ("lod", dirs[1::4]))])
    head = join(ball(R, "stal", sides=10, rings=7), rows, spikes, turned([(0.15, -0.06), (0.13, 0.04), (0.17, 0.08), (0.08, 0.15)], "srebro", at=(0, R, 0), sides=7), torus(0.07, 0.03, "stal", at=(0, R + 0.2, 0), axis="z", n=8, sides=5)).turn(z=42)
    return join(
        haft(0.095, (-0.34, 0.5, "skora"), (0.5, 0.9, "stal")), ring_(0.104, 0.5, 0.09), scutes(0.098, 0.55, 0.84, 1), turned([(0.1, 0), (0.15, 0.05), (0.12, 0.14), (0.06, 0.22), (0, 0.24)], "srebro", at=(0, 0.82, 0), sides=8),
        torus(0.07, 0.03, "stal", at=(0, 1.1, 0), axis="z", n=8, sides=5),
        chain(curve([(0, 1.12, 0), (-0.03, 1.45, 0), (0.0, 1.76, 0), (0.12, 1.9, 0), (0.26, 1.8, 0)], 16), "stal", link=0.17, r=0.034), head.move(*c),
        snow([c + v3(-0.14, 0.32, 0.1), c + v3(0.06, 0.37, 0.12), c + v3(0.24, 0.27, 0.1), c + v3(0.36, 0.08, 0.06)], 0.1), icicles([(c[0] + 0.12, c[1] - R, 0.24, 176), (c[0] - 0.08, c[1] - R, 0.18, 184, 0.06), (c[0] + 0.3, c[1] - 0.24, 0.2, 172)], 1.2),
        foot(0.1, 0.2).move(0, -0.32, 0),
        hang((0.1, -0.26, 0.03), [("b", 0.7, 2), ("b", 0.62, 22), ("b", 0.38, -20)], lean=82),
    )


def scepter():
    # a bird bursting open: talons of silver round a heart of ice, two ruffs of white feathers behind them
    petal = horn([(0.09, 0, 0), (0.25, 0.16, 0), (0.27, 0.42, 0), (0.12, 0.72, 0)], 0.075, "srebro", n=8, sides=5, flat=1.5, power=0.55)
    out = quillf("b", 0.76, 1.05).turn(y=-48).turn(z=-50)
    out2 = quillf("b", 0.5, 1.1).turn(y=-52).turn(z=-34)
    return join(
        haft(0.09, (-0.34, 0.42, "skora"), (0.42, 1.04, "drewno")), ring_(0.095, 0.42), scutes(0.092, 0.46, 0.98, 2),
        turned([(0.09, 0), (0.15, 0.06), (0.12, 0.14), (0.14, 0.2), (0.08, 0.26)], "srebro", at=(0, 0.98, 0), sides=8),
        turned([(0.06, 0), (0.16, 0.26), (0.13, 0.5), (0, 0.84)], "lod", at=(0, 1.12, 0), sides=6, smooth=False),
        ring(petal, 5, start=20).move(0, 1.14, 0), ring(out.move(0.1, 1.1, 0), 7), ring(out2.move(0.11, 1.12, 0), 7, start=26),
        ring(icicle_().scale(0.2, 0.2, 0.2).turn(z=-150).move(0.15, 1.08, 0), 5),
        foot(0.095, 0.36).move(0, -0.34, 0),
    )


def wand():
    # a quill: one great white feather, its vane split, in a spiral of silver plate
    k = 0.8
    st = [(0, 0, 0.02, 0.02, 1), (0.06, 0, 0.07, 0.05, 1), (0.16, 0.0, 0.11, 0.13, 1), (0.2, 0.0, 0.17, 0.12, 1), (0.36, 0.01, 0.2, 0.2, 1), (0.4, 0.01, 0.14, 0.22, 1), (0.55, 0.03, 0.2, 0.21, 0.85), (0.6, 0.03, 0.21, 0.14, 0.75),
          (0.78, 0.07, 0.16, 0.17, 0.3), (0.92, 0.12, 0.08, 0.09, 0.05), (1.0, 0.16, 0, 0, 0)]
    plume = vane([(y * k, x * k, l * k, r * k, e) for y, x, l, r, e in st], "pioro", t=0.034, sw=0.02, cup=0.16, q=1.0)
    return join(
        grip(-0.28, 0.3, 0.095), ring_(0.095, -0.26, 0.07), ring_(0.095, 0.28, 0.08),
        turned([(0.095, 0), (0.115, 0.08), (0.09, 0.2), (0.06, 0.36), (0.05, 0.42)], "stal", at=(0, 0.3, 0), sides=8), scutes(0.09, 0.32, 0.6, 2, 3, 0.03), stars(0.07, 0, 0.31, 0.105),
        plume.move(0, 0.66, 0),
        # two little coverts and a claw hold the quill
        quillf("k", 0.3, 0.9).turn(z=-34).move(0.03, 0.62, 0.02), quillf("k", 0.28, 0.9, True).turn(z=30).move(-0.03, 0.62, 0.0), quillf("k", 0.24, 0.9).turn(z=-8).move(0.0, 0.62, 0.04),
        mirror(talon(0.24, 0.04, 0.8).turn(z=-50).move(0.04, 0.62, 0)), turned([(0.05, 0), (0.08, 0.03), (0.05, 0.08)], "srebro", at=(0, 0.6, 0), sides=7),
        foot(0.095, 0.22).move(0, -0.27, 0),
    )


# ------------------------------------------------------------------------------------------------ two hands

SWORD2 = [(1.2, -0.13, 0.13, 0.066), (1.5, -0.16, 0.16, 0.064), (1.58, -0.25, 0.17, 0.063), (1.7, -0.17, 0.18, 0.062), (1.95, -0.17, 0.2, 0.06), (2.03, -0.18, 0.29, 0.06), (2.15, -0.18, 0.19, 0.058), (2.42, -0.19, 0.19, 0.055),
          (2.5, -0.28, 0.19, 0.054), (2.62, -0.18, 0.19, 0.052), (2.86, -0.17, 0.19, 0.048), (2.94, -0.17, 0.27, 0.046), (3.06, -0.16, 0.17, 0.044), (3.3, -0.15, 0.15, 0.038), (3.37, -0.21, 0.14, 0.036), (3.5, -0.12, 0.13, 0.032), (4.22, 0.0, 0.0, 0.008)]


def sword2h():
    # the guard is a pair of raised white wings; the blade a dark steel core with ragged edges of ice
    w = wing([(0.06, 1.06, 0), (0.26, 1.02, 0), (0.46, 1.1, 0), (0.58, 1.32, 0)],
             [("b", 6, 1.0, 0.1, 12, 112, 0.95, 0.5, 0.95, 0), ("k", 4, 0.9, 0.2, 26, 96, 0.44, 0.34, 0.95, 0.045)], 0.085)
    core = [plate(poly([(0, y), (0.085, y + 0.16), (0.0, y + 0.56), (-0.085, y + 0.16)]), 0.082 - 0.006 * i, "piorost" if i % 2 else "srebro", bevel=0.03) for i, y in enumerate((1.36, 1.8, 2.24, 2.68, 3.1))]
    tuft = ring(quillf("b", 0.5, 1.15).turn(y=-50).turn(z=-146), 5).move(0, -0.78, 0)
    return join(
        grip(-0.72, 0.9, 0.095), *[ring_(0.097, y, 0.06) for y in (-0.34, 0.24)], ring_(0.097, 0.88, 0.1),
        blade(SWORD2, "stal", edge="sopel", bevel=0.5), *core, mirror(w),
        slab(poly([(-0.15, 0.92), (0.15, 0.92), (0.2, 1.08), (0.12, 1.26), (0, 1.46), (-0.12, 1.26), (-0.2, 1.08)]), 0.11, "srebro", 0.05), stars(0.16, 0, 1.1, 0.11),
        mirror(talon(0.3, 0.05, 0.8).turn(z=-126).move(0.12, 0.98, 0)),
        turned([(0.095, 0.04), (0.14, 0.0), (0.12, -0.06), (0.06, -0.12)], "srebro", at=(0, -0.7, 0), sides=8), tuft, turned([(0.05, 0), (0.07, -0.08), (0, -0.28)], "lod", at=(0, -0.8, 0), sides=5, smooth=False),
    )


def axe2h():
    y = 2.82
    # two wings of silver spread from the haft: the bone runs up and out, the tips of the primaries are the ground edge
    out = poly([(0.1, 0.12), (0.3, 0.3), (0.5, 0.58), (0.66, 0.88), (0.8, 0.86), (0.93, 0.7), (0.95, 0.58), (1.04, 0.4), (1.02, 0.28), (1.08, 0.06), (1.02, -0.04), (1.02, -0.26), (0.92, -0.32), (0.84, -0.56),
                (0.62, -0.76), (0.62, -0.5), (0.48, -0.56), (0.46, -0.32), (0.32, -0.34), (0.3, -0.12), (0.1, -0.1)])
    feather2 = lambda l, a, x, dy, i: steelf(0.74, 0.12, 0.05, 0.075 - 0.004 * i, cuts=((0.55, 1),), belly=0.45, root=0.6, mat="piorost" if i % 2 else "srebro", bevel=0.03).scale(1, l / 0.74, 1).turn(z=-a).move(x, y + dy, 0)
    side = join(
        plate(out, 0.05, "srebro", bevel=0.08, edge="srebro").move(0, y, 0),
        *[feather2(l, a, x, dy, i) for i, (l, a, x, dy) in enumerate(((0.62, 56, 0.42, 0.34), (0.68, 74, 0.32, 0.2), (0.7, 94, 0.24, 0.1), (0.66, 116, 0.18, 0.02)))],
        horn([(0.06, y + 0.08, 0), (0.28, y + 0.24, 0), (0.5, y + 0.56, 0), (0.64, y + 1.0, 0)], 0.105, "srebro", n=8, sides=6, power=0.45),
        snow([(0.16, y + 0.26, 0), (0.36, y + 0.44, 0), (0.52, y + 0.74, 0), (0.62, y + 0.96, 0)], 0.06),
        icicles([(0.98, y - 0.28, 0.2, 172), (0.84, y - 0.54, 0.2, 176), (0.62, y - 0.7, 0.24, 180), (0.47, y - 0.5, 0.2, 180), (0.31, y - 0.3, 0.16, 180)], 1.2),
    )
    return join(
        haft(0.095, (-0.6, 1.15, "skora"), (1.15, 2.55, "drewno")), ring_(0.104, 0.42, 0.06), ring_(0.104, 1.16, 0.09), scutes(0.097, 1.22, 1.66, 2), ring_(0.1, 1.7, 0.08), scutes(0.097, 1.96, 2.4, 2), ring_(0.1, 1.92, 0.08), 
        mirror(side), turned([(0.1, 0), (0.16, 0.06), (0.14, 0.14), (0.18, 0.36), (0.14, 0.62), (0.1, 0.72)], "stal", at=(0, 2.42, 0), sides=6, smooth=False), stars(0.2, 0, y, 0.15),
        crystal(0.1, 0.6, "lod", sides=5, cut=0.6, at=(0, 3.24, 0), top=0.36, base=0.24), ring(talon(0.3, 0.045, 0.7, n=5, sides=5).move(0.1, 3.06, 0), 3, start=90),
        foot(0.1, 0.34).move(0, -0.58, 0),
        hang((0.1, 1.82, 0.04), [("b", 0.8, 4), ("b", 0.68, 24)], lean=18), hang((0.1, -0.46, 0.04), [("b", 0.62, 4), ("b", 0.48, 24)], lean=34), hang((-0.09, 1.82, -0.04), [("b", 0.62, 6)], lean=18, turn=165),
    )


def hammer2h():
    y = 3.08
    # slabs of silver with four drawn-out corners, ice pressed between them
    q = lambda h, b: poly([(h, h), (0, b), (-h, h), (-b, 0), (-h, -h), (0, -b), (h, -h), (b, 0)])
    pl = lambda h, b, t, mat, x, bv=0.04: slab(q(h, b), t, mat, bv).turn(y=90).move(x, y, 0)
    side = join(pl(0.27, 0.235, 0.07, "stal", 0.25), pl(0.37, 0.27, 0.05, "srebro", 0.36), pl(0.25, 0.23, 0.07, "lod", 0.46, 0.02), pl(0.34, 0.27, 0.05, "piorost", 0.55), pl(0.47, 0.34, 0.085, "srebro", 0.7, 0.05), pl(0.3, 0.24, 0.035, "stal", 0.8, 0.02),
                snow([(0.62, y + 0.42, -0.44), (0.7, y + 0.36, -0.2), (0.7, y + 0.35, 0.02), (0.7, y + 0.37, 0.22), (0.62, y + 0.43, 0.44)], 0.075), snow([(0.36, y + 0.34, -0.34), (0.37, y + 0.28, 0.0), (0.36, y + 0.34, 0.34)], 0.055),
                icicles([(0.7, y - 0.4, 0.26, 180, 0.42), (0.72, y - 0.36, 0.17, 180, 0.24), (0.68, y - 0.4, 0.22, 180, -0.42), (0.36, y - 0.32, 0.2, 180, 0.33), (0.7, y - 0.34, 0.2, 180, 0.02)], 1.3))
    return join(
        haft(0.095, (-0.55, 1.15, "skora"), (1.15, 2.75, "drewno")), ring_(0.104, 0.42, 0.06), ring_(0.104, 1.16, 0.09), scutes(0.097, 1.22, 1.72, 2), ring_(0.1, 1.76, 0.08), scutes(0.097, 2.04, 2.5, 2), ring_(0.1, 2.0, 0.08),
        turned([(0.1, 0), (0.17, 0.06), (0.14, 0.14), (0.22, 0.34)], "srebro", at=(0, 2.54, 0), sides=8),
        slab(box(-0.22, -0.22, 0.22, 0.24), 0.24, "piorost", 0.06).move(0, y, 0), mirror(side), stars(0.2, 0, y, 0.24),
        turned([(0.19, 0), (0.13, 0.1), (0.05, 0.16), (0, 0.32)], "srebro", at=(0, y + 0.2, 0), sides=4, smooth=False),
        foot(0.105, 0.5).move(0, -0.54, 0),
        hang((0.1, 2.52, 0.06), [("b", 1.0, 2), ("b", 0.86, 22), ("b", 0.7, -14)], lean=16), hang((-0.1, 2.52, -0.05), [("b", 0.76, 4), ("b", 0.6, 24)], lean=18, turn=165),
    )


def spear2h():
    # a long blade of silver over two small spread wings; every bunch of feathers is as long as a forearm
    st = [(2.62, -0.09, 0.09, 0.07), (2.8, -0.21, 0.21, 0.075), (2.92, -0.27, 0.27, 0.074), (3.0, -0.2, 0.2, 0.07), (3.22, -0.17, 0.17, 0.06), (3.3, -0.21, 0.21, 0.058), (3.4, -0.145, 0.145, 0.05), (3.86, 0, 0, 0.01)]
    w = wing([(0.06, 2.5, 0), (0.24, 2.46, 0), (0.42, 2.56, 0), (0.52, 2.78, 0)], [("b", 5, 1.0, 0.1, 24, 122, 0.52, 0.46, 1.1, 0)], 0.075)
    return join(
        haft(0.09, (-1.5, -0.46, "drewno"), (-0.46, 1.1, "skora"), (1.1, 2.55, "drewno")), *[ring_(0.096, q, 0.08) for q in (-0.46, 0.44, 1.1, 1.72)],
        scutes(0.092, -1.42, -0.92, 2), scutes(0.092, 1.16, 1.66, 2), scutes(0.092, 1.9, 2.4, 2), ring_(0.096, 1.88, 0.07),
        turned([(0.09, 0), (0.15, 0.06), (0.12, 0.16), (0.14, 0.24), (0.08, 0.4)], "srebro", at=(0, 2.36, 0), sides=8),
        blade(st, "srebro", edge="srebro", bevel=0.55), plate(poly([(0, 2.6), (0.09, 2.86), (0, 3.62), (-0.09, 2.86)]), 0.095, "lod", bevel=0.05), mirror(w), stars(0.12, 0, 2.56, 0.13),
        mirror(icicles([(0.24, 2.88, 0.17, 172), (0.2, 3.27, 0.13, 172)])),
        turned([(0.09, 0.05), (0.13, 0), (0.1, -0.08), (0.07, -0.2), (0, -0.62)], "lod", at=(0, -1.5, 0), sides=5, smooth=False), ring(talon(0.3, 0.042, 0.6, n=5, sides=5).turn(z=-150).move(0.09, -1.44, 0), 4),
        hang((0.09, 1.8, 0.05), [("b", 0.92, 2), ("b", 0.76, 22), ("b", 0.6, -14)], lean=20), hang((-0.09, 1.8, -0.05), [("b", 0.7, 4)], lean=20, turn=165),
        hang((0.09, -0.56, 0.04), [("b", 0.84, 2), ("b", 0.68, 24)], lean=22), hang((-0.09, -0.56, -0.04), [("b", 0.6, 4)], lean=20, turn=165),
    )


def staff():
    # a harpy's foot closing on an orb of ice, its feathered shank falls open round the haft
    y = 3.18
    toe = join(horn([(0.04, -0.46, 0), (0.24, -0.42, 0), (0.42, -0.2, 0), (0.44, 0.08, 0)], 0.1, "stal", n=8, sides=6, power=0.22), horn([(0.44, -0.04, 0), (0.46, 0.2, 0), (0.36, 0.42, 0), (0.14, 0.52, 0)], 0.09, "srebro", n=8, sides=6, power=0.65),
               ball(0.1, "piorost", at=(0.44, 0.0, 0), sides=7, rings=4), ball(0.095, "piorost", at=(0.31, -0.33, 0), sides=7, rings=4))
    # the feathered shank: two rows of white feathers falling from under the toes
    skirt = lambda k, l, w, a: quillf(k, l, w).turn(y=-50).turn(z=-a)
    return join(
        haft(0.09, (-1.62, -0.55, "drewno"), (-0.55, 0.6, "skora"), (0.6, 2.7, "drewno")), *[ring_(0.096, q, 0.08) for q in (-0.56, 0.6, 1.3)], scutes(0.092, -1.5, -0.98, 2), scutes(0.092, 0.66, 1.18, 2), scutes(0.092, 1.42, 1.9, 2),
        foot(0.1, 0.44).move(0, -1.6, 0), ring(skirt("b", 0.86, 0.85, 156).move(0.07, 2.62, 0), 6), ring(skirt("b", 0.56, 1.0, 138).move(0.07, 2.7, 0), 6, start=30),
        turned([(0.1, 0), (0.17, 0.08), (0.2, 0.2), (0.12, 0.28)], "stal", at=(0, 2.58, 0), sides=9),
        ball(0.33, "lod", at=(0, y + 0.02, 0), sides=16, rings=10), ring(toe.move(0, y, 0), 4, start=35), icicles([(0.33, y - 0.36, 0.24, 180), (-0.33, y - 0.36, 0.24, 180)], 1.2),
    )


def runestaff():
    # one wing only: it stands behind a great leaning crystal, a talon holds it from the other side
    P = [(-0.04, 2.5, 0), (-0.24, 2.66, 0), (-0.34, 2.96, 0), (-0.26, 3.32, 0)]
    w = wing(P, [("b", 7, 1.0, 0.1, 2, -112, 0.72, 0.56, 1.0, 0, True), ("k", 5, 0.9, 0.2, -10, -100, 0.4, 0.32, 1.0, 0.045, True)], 0.095)
    ice = lambda a, b: turned_([(0.086, 0), (0.086, b - a)], "lod", sides=6, smooth=False).move(0, a, 0)
    return join(
        haft(0.09, (-1.62, -1.4, "stal"), (-1.18, -0.55, "drewno"), (-0.55, 0.6, "skora"), (0.6, 0.85, "drewno"), (1.15, 1.45, "stal"), (1.75, 2.05, "stal"), (2.3, 2.6, "stal")), ice(-1.42, -1.16), ice(0.85, 1.15), ice(1.45, 1.75), ice(2.05, 2.31),
        *[ring_(0.096, q, 0.08) for q in (-1.42, -1.16, -0.56, 0.6, 0.85, 1.15, 1.45, 1.75, 2.05, 2.31)],
        # the foot: a second crystal in a claw
        crystal(0.15, 1.0, "lod", sides=5, at=(0, -1.76, 0), top=0.16, base=0.44, cut=0.6), ring(horn([(0.09, -1.5, 0), (0.24, -1.66, 0), (0.2, -1.88, 0), (0.08, -2.06, 0)], 0.05, "srebro", n=6, sides=5), 4),
        turned([(0.09, 0), (0.17, 0.08), (0.13, 0.16), (0.19, 0.3), (0.12, 0.4)], "srebro", at=(0, 2.36, 0), sides=7, smooth=False),
        crystal(0.21, 1.3, "lod", sides=6, cut=0.5, at=(0, 0, 0), top=0.8, base=0.45).turn(z=-14).move(0.05, 3.06, 0), crystal(0.09, 0.6, "blask", sides=5, top=0.4, base=0.2).turn(z=-34).move(0.26, 2.86, 0.05), crystal(0.08, 0.5, "blask", sides=5, top=0.34, base=0.16).turn(z=-2, x=20).move(0.08, 2.86, 0.18),
        w, horn([(0.08, 2.52, 0), (0.34, 2.62, 0), (0.48, 2.9, 0), (0.42, 3.2, 0), (0.24, 3.36, 0)], 0.09, "srebro", n=10, sides=6, power=0.6), mirror(horn([(0.04, 2.5, 0.08), (0.14, 2.66, 0.24), (0.2, 2.98, 0.24), (0.18, 3.16, 0.14)], 0.06, "srebro", n=7, sides=5), "z"),
        icicles([(0.36, 2.64, 0.22, 180), (0.46, 2.86, 0.16, 170), (-0.22, 2.62, 0.2, 180)], 1.3),
        hang((0.36, 2.62, 0.0), [("b", 0.72, 0, 0.12), ("b", 0.5, 16, 0.05)], lean=4),
    )


def holystaff():
    # built facing +Z, turned at the end: a winter sun of silver blades, two falls of feathers from its rim
    y = 3.0
    ray = lambda l, w, m: plate(poly([(-w * 0.6, 0.28), (w * 0.6, 0.28), (w, 0.42), (0, l), (-w, 0.42)]), 0.05, m, bevel=0.03, edge="srebro")
    long_, short_ = ray(0.88, 0.1, "srebro"), ray(0.68, 0.065, "piorost")
    sun = join(slab(disc(0.4, 24, hole=0.2), 0.055, "ryta", 0.02), torus(0.4, 0.04, "srebro", axis="z", n=24, sides=6), torus(0.205, 0.045, "srebro", axis="z", n=16, sides=6), ball(0.2, "blask", sides=14, rings=9, squash=1.0).scale(1, 1, 0.75),
               ring(long_, 6, axis="z", start=30), ring(short_, 6, axis="z"), plate(poly([(-0.07, 0.5), (0.07, 0.5), (0.1, 0.64), (0, 1.06), (-0.1, 0.64)]), 0.055, "srebro", bevel=0.035))
    fall = hang((0.4, y - 0.06, 0), [("b", 0.92, 0, 0.12), ("b", 0.72, 12, 0.05), ("b", 0.62, -10, 0.22)], lean=2, turn=0)
    return join(
        haft(0.09, (-1.55, -0.55, "drewno"), (-0.55, 0.6, "skora"), (0.6, 2.62, "drewno")), *[ring_(0.096, q, 0.08) for q in (-0.56, 0.6, 1.26, 1.92)], scutes(0.092, 1.98, 2.3, 2), scutes(0.092, -1.42, -0.94, 2), foot(0.1, 0.5).move(0, -1.54, 0),
        turned([(0.09, 0), (0.16, 0.08), (0.12, 0.18), (0.14, 0.26), (0.09, 0.36)], "srebro", at=(0, 2.28, 0), sides=8),
        sun.move(0, y, 0), mirror(fall), snow([(-0.34, y + 0.26, 0.02), (-0.18, y + 0.42, 0.02), (0.1, y + 0.44, 0.02), (0.32, y + 0.3, 0.02)], 0.05), stars(0.1, 0, 2.44, 0.12),
        icicles([(0.24, y - 0.36, 0.2, 180), (-0.24, y - 0.36, 0.2, 180), (0.12, y - 0.42, 0.14, 180), (-0.12, y - 0.42, 0.14, 180)], 1.2),
    ).turn(y=90)


# ------------------------------------------------------------------------------------------------ bows

SHORT = [(0, 0.28), (0.16, 0.5), (0.3, 0.78), (0.26, 1.06), (0.02, 1.26), (-0.28, 1.4), (-0.5, 1.56)]
BOW = [(0, 0.28), (0.16, 0.56), (0.2, 0.92), (0.06, 1.3), (-0.2, 1.6), (-0.46, 1.8), (-0.54, 1.98)]
LONG = [(0, 0.28), (0.1, 0.72), (0.12, 1.2), (0.02, 1.66), (-0.2, 2.04), (-0.44, 2.28), (-0.52, 2.44)]


def string(x, y):
    return strand([(x, -y, 0), (x, y, 0)], 0.014, "ciecwa")


def along(P, t):
    """Point, direction and the bow's back at a share of the path."""
    k = t * (len(P) - 1)
    i = min(len(P) - 2, int(k))
    p = P[i] + (P[i + 1] - P[i]) * (k - i)
    d = unit(P[min(len(P) - 1, i + 2)] - P[max(0, i - 1)])
    return p, d, v3(d[1], -d[0], 0)


def on(P, t, m, lean=0.0, out=0.0):
    """m's +Y leaves the bow's back leaning `lean` (0 = straight out, 1 = along the limb)."""
    p, d, b = along(P, t)
    return m.point(unit(b * (1 - abs(lean)) + d * lean), p + b * out, up=(0, 0, 1))


def shortbow():
    # a broad bent wing bone of silver with panes of ice in it, a frosted elbow, feathers from both tips
    P = curve(SHORT, 21)
    a, b, wa, wb = [], [], [], []
    wide = lambda s: 0.06 + 0.13 * math.sin(math.pi * min(1, max(0, s * 1.15))) ** 0.8
    for i in range(1, 19):
        s = i / 20
        p, _, q = along(P, s)
        a.append(p + q * wide(s) * (1.45 if i in (5, 9, 13) else 0.8 if i in (6, 10, 14) else 1))
        b.append(p - q * (0.05 + 0.03 * math.sin(math.pi * s)))
    body = poly([(p[0], p[1]) for p in a + b[::-1]])
    panes = []
    for s0, s1 in ((0.2, 0.38), (0.42, 0.58), (0.62, 0.76)):
        r, l = [], []
        for k in range(5):
            s = s0 + (s1 - s0) * k / 4
            p, _, q = along(P, s)
            w = math.sin(math.pi * k / 4)
            r.append(p + q * (0.03 + wide(s) * 0.55 * w)), l.append(p + q * (0.03 - 0.045 * w))
        panes.append(poly([(p[0], p[1]) for p in r + l[-2:0:-1]]))
    glass = unary_union(panes)
    one = join(
        plate(body.difference(glass), 0.075, "piorost", bevel=0.026, sharp=False, rim=0.045, edge="srebro"), plate(glass.buffer(0.015), 0.042, "lod", bevel=0),
        horn([P[-4], P[-2], P[-1] + v3(-0.03, 0.06, 0), (-0.64, 1.6, 0)], 0.062, "srebro", n=7), turned([(0.1, 0), (0.14, 0.04), (0.115, 0.12), (0.1, 0.2)], "srebro", at=(0, 0.24, 0), sides=8), stars(0.08, 0.03, 0.38, 0.1),
        snow([along(P, s)[0] + along(P, s)[2] * wide(s) for s in (0.42, 0.52, 0.62, 0.72)], 0.05), on(P, 0.5, talon(0.3, 0.06, 0.6), 0.55, 0.12), on(P, 0.2, talon(0.24, 0.05, 0.6, n=5), 0.6, 0.08),
    )
    low = [along(P, s)[0] - along(P, s)[2] * 0.05 for s in (0.4, 0.52, 0.64)]
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), string(-0.47, 1.52), icicles([(p[0], p[1], l, 184) for p, l in zip(low, (0.16, 0.2, 0.16))], 1.2), icicles([(p[0] + 0.12, -p[1] + 0.0, l, 160) for p, l in zip(low, (0.16, 0.2, 0.18))], 1.2),
                hang((-0.48, 1.5, 0.04), [("b", 0.62, 0, 0.08), ("b", 0.5, 20, 0.05)], lean=-10), hang((-0.48, -1.42, 0.04), [("b", 0.44, 0, 0.04), ("b", 0.38, 26, 0.03)], lean=20))


def bow():
    # the wings themselves: a silver bone, two rows of white feathers sweeping off its back towards the tips
    P = curve(BOW, 21)

    def row(kind, places, w, z=0.0):
        out = []
        for i, (t, l, le) in enumerate(places):
            f = quillf(kind, l, w, True)
            if z:
                g = f.copy().scale(1, 1, -1)
                out += [on(P, t, f, le, 0.01).move(0, 0, z), on(P, t, g, le, 0.01).move(0, 0, -z)]
            else:
                out.append(on(P, t, f.turn(y=7), le, 0.0).move(0, 0, 0.012 * (i % 3 - 1)))
        return join(*out)
    one = join(
        sweep(P, [0.1, 0.085, 0.085, 0.08, 0.07, 0.055, 0.045], "srebro", sides=7, flat=0.85, up=(0, 0, 1)),
        row("b", ((0.18, 0.5, 0.3), (0.31, 0.64, 0.4), (0.44, 0.74, 0.48), (0.57, 0.8, 0.56), (0.7, 0.76, 0.64), (0.84, 0.62, 0.76)), 1.0), row("k", ((0.24, 0.3, 0.4), (0.38, 0.36, 0.48), (0.52, 0.38, 0.56), (0.66, 0.34, 0.64)), 1.05, 0.05),
        horn([P[-3], P[-1], (-0.5, 2.1, 0), (-0.36, 2.12, 0)], 0.05, "srebro", n=6), turned([(0.1, 0), (0.145, 0.04), (0.12, 0.12), (0.12, 0.22), (0.08, 0.34)], "srebro", at=(0.0, 0.24, 0), sides=8), stars(0.09, 0.02, 0.4, 0.105),
        ring_(0.058, 0, 0.08).point(P[17] - P[15], P[16]),
    )
    return join(grip(-0.3, 0.3, 0.098), mirror(one, "y"), string(-0.52, 1.9), hang((0.02, -0.34, 0.11), [("s", 0.62, 4), ("s", 0.48, 24)], lean=-6, turn=0))


def longbow():
    # two strands of dark and bright silver twisted together; at each end a talon closes on the string; frost and icicles along the back
    P = curve(LONG, 25)
    twin = []
    for g, m in ((0, "srebro"), (math.pi, "stal")):
        twin.append(sweep([P[i] + v3(0.062 * math.cos(0.72 * i + g), 0, 0.062 * math.sin(0.72 * i + g)) * (1 - 0.6 * i / 24) for i in range(0, 24)], lambda t: 0.08 - 0.036 * t, m, sides=6))
    p, d, b = along(P, 0.97)
    claw = join(*[horn([p - d * 0.08, p + d * 0.1 + b * x1 + v3(0, 0, z), p + d * 0.24 + b * x2 + v3(0, 0, z), p + d * 0.36 + b * x3], 0.064, "srebro", n=7, sides=5) for x1, x2, x3, z in ((0.2, 0.28, 0.1, 0), (0.02, -0.02, -0.2, 0.08), (0.02, -0.02, -0.2, -0.08))], ball(0.09, "srebro", at=p, sides=7, rings=5))
    leaf_ = lambda t, l, le: on(P, t, steelf(0.42, 0.095, -0.08, 0.035, cuts=((0.55, -1),), root=0.5).scale(1, l / 0.42, 1), le, 0.04)
    fringe = join(*[on(P, t, icicle_().scale(0.36 * (0.55 + l), l, 0.36 * (0.55 + l)), 0.12, 0.09) for t, l in ((0.3, 0.2), (0.36, 0.36), (0.42, 0.24), (0.52, 0.2), (0.58, 0.34), (0.64, 0.22), (0.73, 0.18), (0.79, 0.3), (0.85, 0.18))])
    one = join(
        *twin, claw, leaf_(0.17, 0.52, 0.62), fringe, *[snow([along(P, q)[0] + along(P, q)[2] * 0.11 for q in (t, t + 0.06, t + 0.12, t + 0.18)], 0.055, seed=k) for k, t in enumerate((0.28, 0.5, 0.7))],
        turned([(0.1, 0), (0.14, 0.04), (0.12, 0.14), (0.1, 0.22)], "srebro", at=(0, 0.24, 0), sides=8), ring_(0.075, 0, 0.09).point(P[12] - P[10], P[11]), ring_(0.062, 0, 0.08).point(P[19] - P[17], P[18]), stars(0.075, 0.01, 0.36, 0.105),
    )
    return join(grip(-0.3, 0.3, 0.098), mirror(one, "y"), string(-0.5, 2.38), 
                hang((0.05, 0.36, 0.1), [("b", 0.6, 0, 0.04)], lean=26, turn=0), hang((0.05, -0.36, 0.1), [("b", 0.86, 0, 0.05), ("b", 0.74, 20), ("s", 0.6, -14)], lean=14, turn=0))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

def lay(m):
    """Drawn in XY as (across, forwards), laid flat with its face up."""
    return m.turn(y=90)


OCT = [(1, 0.5), (0.55, 0.9), (-0.5, 0.9), (-1, 0.5), (-1, -0.5), (-0.5, -0.9), (0.55, -0.9), (1, -0.5)][::-1]


def stock(pts, rs, mat, flat=0.8):
    return sweep([v3(*p, 0) for p in pts], rs, mat, section=OCT, up=(0, 0, 1), flat=flat)


def bolt(y0, y1, x):
    return join(sweep(line((x, y0, 0), (x, y1, 0), 2), 0.022, "drewno", sides=5), turned([(0.02, -0.02), (0.065, 0.06), (0, 0.28)], "lod", at=(x, y1, 0), sides=4, smooth=False),
                *[vane([(0, 0, 0.0, 0.01, 1), (0.05, 0, 0.0, 0.07, 1), (0.24, 0, 0.0, 0.075, 0.6), (0.34, 0, 0.0, 0.0, 0)], "piorob", None, t=0.008, cup=0).turn(y=a).move(x, y0 + 0.02, 0) for a in (0, 120, 240)])


def crossbow():
    # a harpy in flight: the prod is her wings, the long feathers trail back towards the archer
    arm = [(0.0, 1.3, 0), (0.3, 1.42, 0), (0.62, 1.38, 0), (0.9, 1.14, 0), (1.0, 0.92, 0)]
    path = curve(arm, 12)
    bar = tooth([(p[0], p[1]) for p in path], [0.2, 0.21, 0.2, 0.19, 0.18, 0.17, 0.15, 0.135, 0.12, 0.1, 0.085, 0.07])
    w = wing(arm, [("b", 7, 1.0, 0.3, 146, 176, 0.62, 0.5, 1.05, 0), ], 0)
    cov = wing(arm, [("k", 6, 0.95, 0.26, 140, 172, 0.36, 0.34, 1.05, 0)], 0).move(0, 0, 0.035)
    return join(
        sweep(line((-0.02, -0.25, 0), (-0.02, 0.28, 0), 3), 0.1, "skora", sides=10),
        stock([(-0.03, -0.24), (-0.07, -0.38), (-0.12, -0.54)], [0.1, 0.13, 0.17], "drewno"), stock([(-0.11, -0.5), (-0.135, -0.6), (-0.15, -0.68)], [0.185, 0.2, 0.21], "srebro"),
        mirror(join(steelf(0.42, 0.1, 0.0, 0.025, cuts=((0.5, 1),), root=0.5).turn(z=180 - 8).move(-0.03, -0.2, 0.1), star_(0.09).move(-0.11, -0.52, 0.15)), "z"),
        slab(poly([(-0.13, 0.26), (0.07, 0.26), (0.07, 1.44), (-0.04, 1.44), (-0.13, 1.1)]), 0.09, "drewno", 0.03), mirror(steelf(0.8, 0.09, 0.03, 0.025, cuts=((0.45, 1), (0.65, -1)), root=0.5).move(-0.03, 0.34, 0.09), "z"),
        copies(slab(box(0.06, 0.34, 0.12, 1.46), 0.024, "srebro", 0.01), [dict(move=(0, 0, 0.055)), dict(move=(0, 0, -0.055))]),
        slab(poly([(-0.15, 1.12), (0.1, 1.12), (0.14, 1.26), (0.1, 1.52), (-0.06, 1.52), (-0.18, 1.34)]), 0.125, "stal", 0.035), mirror(star_(0.13).move(-0.01, 1.32, 0.125), "z"),
        lay(mirror(join(slab(bar, 0.05, "srebro", 0.032), w.move(0, 0, -0.03), cov.move(0, 0, 0)))).move(0.0, 0, 0), mirror(snow([(0.05, 1.42, 0.2), (0.055, 1.48, 0.42), (0.055, 1.42, 0.62), (0.05, 1.3, 0.8)], 0.045), "z"),
        mirror(talon(0.28, 0.055, 0.8).turn(y=-90).turn(x=54).move(0.0, 1.02, 0.96), "z"),
        strand([(0.08, 0.95, 0.99), (0.14, 0.58, 0.0), (0.08, 0.95, -0.99)], 0.014, "ciecwa"), turned_([(0.05, -0.06), (0.06, 0), (0.05, 0.06)], "srebro", axis=(0, 0, 1), sides=8).move(0.11, 0.55, 0), bolt(0.58, 1.4, 0.14),
        sweep(curve([(-0.1, 0.3, 0), (-0.25, 0.34, 0), (-0.26, 0.5, 0), (-0.12, 0.58, 0)], 7), 0.022, "stal", sides=4), horn([(-0.1, 0.46, 0), (-0.17, 0.45, 0), (-0.21, 0.4, 0)], 0.026, "srebro", n=4, sides=4),
    )


def heavycrossbow():
    # a siege piece: a prod of three stepped silver bars hung with icicles, claws for nocks, a drum with a crank
    bars = [((0.0, 1.46), (0.52, 1.5), 0.27, 0.085), ((0.42, 1.53), (0.92, 1.34), 0.22, 0.07), ((0.82, 1.4), (1.16, 1.0), 0.17, 0.055)]
    prod = []
    for i, (a, b, w, t) in enumerate(bars):
        a, b = np.array(a), np.array(b)
        d = unit(b - a)
        n = np.array([-d[1], d[0]])
        q = [a + n * w / 2, b + n * w * 0.62 + d * 0.02, b + d * 0.1, b - n * w * 0.5, a - n * w / 2]
        prod.append(slab(poly([tuple(p) for p in q]), t, ("piorost", "stal", "piorost")[i], 0.03))
    crank = [v3(-0.02, 0.66, 0.16), v3(-0.02, 0.66, 0.5), v3(-0.26, 0.56, 0.51), v3(-0.26, 0.56, 0.74)]
    ice = lambda z, y, l: icicle_().scale(0.42, l, 0.42).turn(z=180).move(-0.02, y, z)
    return join(
        sweep(line((-0.02, -0.26, 0), (-0.02, 0.3, 0), 3), 0.106, "skora", sides=10),
        stock([(-0.02, -0.25), (-0.07, -0.42), (-0.14, -0.64)], [0.11, 0.15, 0.2], "drewno", 0.85), stock([(-0.13, -0.6), (-0.17, -0.72), (-0.2, -0.87)], [0.22, 0.23, 0.26], "piorost", 0.85), stock([(-0.03, -0.24), (-0.05, -0.33)], [0.135, 0.15], "srebro", 0.85),
        mirror(join(star_(0.12).move(-0.15, -0.7, 0.19), steelf(0.46, 0.11, 0.0, 0.03, cuts=((0.5, 1),), root=0.5).turn(z=180 - 14).move(-0.03, -0.3, 0.125)), "z"), snow([(0.1, -0.3, 0), (0.1, -0.48, 0), (0.07, -0.66, 0), (0.05, -0.86, 0)], 0.06, 1.8),
        slab(poly([(-0.2, 0.3), (0.1, 0.3), (0.1, 1.74), (-0.1, 1.74), (-0.19, 1.3), (-0.15, 0.94)]), 0.12, "drewno", 0.035), mirror(steelf(0.6, 0.11, 0.0, 0.03, cuts=((0.5, 1), (0.7, -1)), root=0.5).move(-0.05, 0.78, 0.115), "z"),
        lay(slab(poly([(-0.08, 0.34), (0.08, 0.34), (0.08, 1.78), (-0.08, 1.78)]).difference(box(-0.024, 0.6, 0.024, 1.9)), 0.05, "srebro", 0.012)).move(0.12, 0, 0),
        slab(poly([(-0.22, 0.44), (0.12, 0.44), (0.14, 0.66), (0.12, 0.86), (-0.22, 0.86)]), 0.17, "stal", 0.03),
        slab(poly([(-0.22, 1.24), (0.1, 1.24), (0.15, 1.4), (0.12, 1.76), (-0.08, 1.82), (-0.24, 1.56)]), 0.17, "stal", 0.035), mirror(star_(0.17).move(-0.04, 1.5, 0.17), "z"),
        lay(mirror(join(*prod))), mirror(join(snow([(0.08, 1.58, 0.2), (0.09, 1.62, 0.4), (0.07, 1.6, 0.6), (0.06, 1.46, 0.86), (0.04, 1.26, 1.06)], 0.06), *[ice(z, y, l) for z, y, l in ((0.3, 1.34, 0.26), (0.44, 1.38, 0.4), (0.58, 1.36, 0.24), (0.72, 1.32, 0.36), (0.86, 1.22, 0.26), (0.98, 1.12, 0.32))]), "z"),
        mirror(join(talon(0.4, 0.075, 0.9).turn(y=-90).turn(x=28).move(0, 1.06, 1.08), talon(0.36, 0.07, 0.9).turn(y=90).turn(x=122).move(0, 1.02, 1.08)), "z"), 
        lay(slab(poly([(-0.26, 1.3), (0.26, 1.3), (0.2, 1.5), (0.26, 1.7), (0.07, 1.68), (0, 1.86), (-0.07, 1.68), (-0.26, 1.7), (-0.2, 1.5)]), 0.1, "piorost", 0.035)),
        strand([(0.07, 0.98, 1.16), (0.19, 0.76, 0.0), (0.07, 0.98, -1.16)], 0.02, "ciecwa"), turned([(0.05, -0.07), (0.07, 0), (0.05, 0.07)], "srebro", axis=(0, 0, 1), at=(0.15, 0.72, 0), sides=8), bolt(0.74, 1.66, 0.2).scale(1.2, 1, 1.2, at=(0.2, 0, 0)),
        turned([(0.17, 0.0), (0.17, 0.05), (0.1, 0.07), (0.1, 0.2), (0.17, 0.22), (0.17, 0.26), (0, 0.27)], "srebro", axis=(0, 0, 1), at=(-0.02, 0.66, 0.15), sides=10),
        sweep(crank, 0.034, "stal", sides=6), sweep(line(crank[3] - v3(0, 0, 0.14), crank[3] + v3(0, 0, 0.06), 2), 0.058, "skora", sides=7),
        sweep(curve([(-0.18, 0.34, 0), (-0.32, 0.38, 0), (-0.33, 0.56, 0), (-0.18, 0.62, 0)], 7), 0.026, "stal", sides=4),
    )


# ------------------------------------------------------------------------------------------------ the other hand

SW, SH = 0.6, 0.92


def shield():
    # a squared door of slate panes in a silver cross, corners drawn out like claws, a folded wing on either side
    half = [(0, 0.93), (0.2, 0.86), (0.4, 0.88), (0.62, 1.1), (0.64, 0.8), (0.56, 0.5), (0.54, 0.0), (0.56, -0.46), (0.66, -0.76), (0.6, -1.0), (0.4, -0.86), (0.2, -0.88), (0, -1.02)]
    out = poly(half + [(-x, y) for x, y in half[-2:0:-1]])
    core = out.buffer(-0.1, join_style=2)
    cross = unary_union([box(-0.075, -2, 0.075, 2), box(-2, -0.075, 2, 0.075), disc(0.27, 20)])
    panes = core.difference(cross)
    w = wing([(0.5, 0.24, 0), (0.62, 0.42, 0), (0.7, 0.62, 0), (0.86, 0.74, 0)], [("b", 5, 0.95, 0.0, 132, 184, 0.72, 1.0, 0.85, 0), ("k", 4, 0.9, 0.1, 128, 176, 0.4, 0.4, 0.95, 0.04)], 0.085)
    face = join(
        plate(out.buffer(-0.02, join_style=2), 0.03, "czern", bevel=0.0), plate(panes.buffer(0.02), 0.058, "lupek", bevel=0, back=False),
        plate(out.difference(panes), 0.1, "srebro", bevel=0.032, sharp=False, rim=0.05, back=False),
        # a raised cross of four blades from the boss
        *[plate(poly([(-0.045, 0.2), (0.045, 0.2), (0.075, 0.5), (0, l), (-0.075, 0.5)]), 0.05, "piorost", bevel=0.03, edge="srebro", back=False).turn(z=a).move(0, 0, 0.09) for a, l in ((0, 0.92), (90, 0.56), (180, 0.98), (270, 0.56))],
        turned([(0.28, 0), (0.28, 0.04), (0.23, 0.07), (0.19, 0.06), (0.14, 0.1), (0, 0.13)], "ryta", at=(0, 0, 0.08), axis=(0, 0, 1), sides=16),
        star_(0.2, 1.3).move(0, 0, 0.2), star_(0.2, 1.3).turn(z=90).move(0, 0, 0.185),
        *[mirror(star_(0.085).move(0.5, y, 0.095)) for y in (0.84, -0.8)],
        mirror(snow([(0.05, 0.92, 0.05), (0.22, 0.86, 0.05), (0.42, 0.89, 0.05), (0.6, 1.07, 0.05)], 0.06)), mirror(snow([(0.12, -0.76, 0.08), (0.28, -0.74, 0.08), (0.44, -0.72, 0.08)], 0.05)),
        mirror(icicles([(0.12, 0.8, 0.24, 180, 0.09), (0.26, 0.79, 0.17, 180, 0.09), (0.36, 0.8, 0.28, 180, 0.09), (0.3, -0.9, 0.16, 180, 0.03), (0.5, -0.94, 0.2, 180, 0.03), (0.12, -0.96, 0.14, 180, 0.03)], 1.15)),
    )
    return join(face, mirror(w.move(0, 0, 0.0))).turn(y=90)


SEC = [(math.cos(TAU * (k + 0.5) / 8) * 1.0, math.sin(TAU * (k + 0.5) / 8) * 1.12) for k in range(8)]


def quiver():
    # silver plates lapped like a folded wing round a dark leather case, a torn collar, a thicket of white fletching
    R = lambda y: 0.2 + 0.085 * (y + 1.1) / 1.7
    shape = poly([(-0.19, 0), (0.19, 0), (0.185, 0.16), (0.03, 0.42), (-0.12, 0.3), (-0.185, 0.18)])
    sc = plate(shape, 0.02, "piorost", bevel=0.028, edge="srebro", strips=2)

    sc2 = plate(shape, 0.02, "srebro", bevel=0.028, edge="srebro", strips=2)

    def row(y, n, start, first, s=1.0, down=True, sc=sc):
        r = R(y) + 0.02
        m = sc.copy(twin=not first).scale(s, s, 1)
        if down:
            m.turn(z=180)
        m.warp(lambda V: np.stack([(r + 0.045 + V[:, 2] + 0.05 * np.abs(V[:, 1])) * np.sin(V[:, 0] / r), V[:, 1] + y, (r + 0.045 + V[:, 2] + 0.05 * np.abs(V[:, 1])) * 1.1 * np.cos(V[:, 0] / r)], 1))
        return ring(m, n, start=start)
    collar = []
    for k, (h, a) in enumerate(((0.34, 0), (0.24, 60), (0.4, 120), (0.26, 180), (0.36, 240), (0.22, 300))):
        r = 0.315
        c = plate(poly([(-0.18, 0), (0.18, 0), (0.17, h * 0.6), (0.06, h * 0.72), (-0.03, h), (-0.1, h * 0.66), (-0.18, h * 0.74)]), 0.022, "srebro", bevel=0.026, strips=2)
        c.warp(lambda V: np.stack([(r + V[:, 2] + 0.08 * V[:, 1]) * np.sin(V[:, 0] / r), V[:, 1] + 0.42, (r + V[:, 2] + 0.08 * V[:, 1]) * 1.08 * np.cos(V[:, 0] / r)], 1))
        collar.append(c.turn(y=a))
    fl = vane([(0.56, 0, 0.0, 0.01, 1), (0.64, 0, 0.0, 0.085, 1), (0.9, 0, 0.0, 0.1, 0.8), (1.06, 0, 0.0, 0.05, 0.3), (1.12, 0, 0, 0.0, 0)], "pioro", None, t=0.01, cup=0)
    arrow = join(sweep(line((0, 0.2, 0), (0, 1.12, 0), 2), 0.02, "drewno", sides=4, caps=(False, False)), turned([(0.022, 1.1), (0.045, 1.16), (0, 1.27)], "lod", sides=4, smooth=False), ring(fl, 3))
    spots = [(0.0, 0.0, 0.03), (0.13, 0.08, -0.06), (-0.12, 0.1, -0.02), (0.1, -0.13, 0.0), (-0.11, -0.12, -0.08), (0.0, 0.2, -0.05), (0.0, -0.22, -0.1)]
    strap = curve([(0, 0.42, -0.34), (0, 0.32, -0.5), (0, -0.1, -0.6), (0, -0.55, -0.5), (0, -0.82, -0.26)], 11)
    return join(
        turned([(R(-1.1), -1.1), (R(-0.3), -0.3), (R(0.5), 0.5)], "hebel", section=SEC, smooth=False), turned([(0.3, 0), (0, 0.002)], "czern", at=(0, 0.46, 0), section=SEC),
        row(-0.62, 5, 0, True), row(-0.28, 5, 36, True, sc=sc2), row(0.06, 5, 0, False), row(0.4, 5, 36, False, 1.05, sc=sc2), *collar,
        turned([(0.3, 0), (0.345, 0.02), (0.345, 0.08), (0.3, 0.1)], "stal", at=(0, 0.36, 0), section=SEC, smooth=False),
        # the foot: a talon of ice in silver leaves
        turned([(0.18, 0.12), (0.235, 0.1), (0.22, 0.0), (0.14, -0.08), (0.05, -0.12)], "srebro", at=(0, -1.12, 0), section=SEC, smooth=False), crystal(0.09, 0.4, "lod", sides=5, at=(0, -1.18, 0), top=0.16, base=0.2),
        row(-1.12, 4, 45, False, 0.8, False), mirror(star_(0.12).move(0, 0.42, 0.37), "z"), mirror(star_(0.09).move(0, -0.94, 0.265), "z"),
        copies(arrow, [lambda c, p=p: c.turn(y=p[0] * 300).turn(x=p[1] * 26, z=-p[0] * 26).move(p[0], p[2], p[1]) for p in spots]),
        sweep(strap, 0.075, "hebel", sides=6, flat=0.35, up=(0, 0.3, -1)), *[slab(box(-0.1, -0.07, 0.1, 0.07).difference(box(-0.05, -0.03, 0.05, 0.03)), 0.045, "srebro", 0.02).turn(x=a).move(0, y, z) for y, z, a in ((0.24, -0.555, 18), (-0.42, -0.575, -14))],
        mirror(icicles([(0.1, 0.3, 0.22, 180, 0.37), (-0.1, 0.28, 0.16, 180, 0.37), (0.02, -1.14, 0.14, 180, 0.15)]), "z"),
        hang((0.0, 0.36, 0.36), [("b", 0.74, 0, 0.05), ("b", 0.58, 14)], lean=-2, turn=-70),
    )


def tome():
    W, H, D = 0.41, 0.52, 0.14
    board_ = slab(box(-W, -H, W, H), 0.034, "oprawa", 0.016)
    corner = slab(poly([(W + 0.016, H + 0.016), (W - 0.24, H + 0.016), (W - 0.17, H - 0.05), (W - 0.08, H - 0.09), (W - 0.05, H - 0.18), (W + 0.016, H - 0.26)]), 0.026, "srebro", 0.014)
    # a winged sword: the blade a long star, two wings of silver feathers lifted beside it
    wingf = [steelf(l, 0.055, -0.05, 0.022, cuts=((0.6, 1),), mat="srebro", edge="srebro", bevel=0.02, root=0.5).turn(z=-a).move(x, y, 0.008 + 0.006 * i) for i, (l, a, x, y) in
             enumerate(((0.24, 104, 0.05, -0.12), (0.3, 78, 0.05, -0.08), (0.34, 54, 0.05, -0.05), (0.36, 32, 0.04, -0.02)))]
    sword = poly([(0, 0.4), (0.03, 0.3), (0.028, 0.14), (0.12, 0.05), (0.03, 0.0), (0.035, -0.2), (0.06, -0.26), (0.0, -0.4), (-0.06, -0.26), (-0.035, -0.2), (-0.03, 0.0), (-0.12, 0.05), (-0.028, 0.14), (-0.03, 0.3)])
    arch = disc(0.25, 28, hole=0.225).intersection(box(-1, 0.06, 1, 1))
    frame = box(-W + 0.1, -H + 0.05, W - 0.05, H - 0.05).difference(box(-W + 0.12, -H + 0.07, W - 0.07, H - 0.07))
    face = join(
        plate(frame, 0.012, "srebro", bevel=0, back=False), mirror(mirror(corner, "x"), "y"), *[star_(0.05).move(x * (W - 0.08), y * (H - 0.08), 0.022) for x in (1, -1) for y in (1, -1)],
        plate(arch, 0.016, "stal", bevel=0.006, back=False).move(0, 0.02, 0), mirror(join(*wingf)), plate(sword, 0.05, "srebro", bevel=0.026, back=False), star_(0.085).move(0, 0.05, 0.045),
        snow([(-0.3, -0.44, 0.0), (-0.16, -0.47, 0.0), (0.0, -0.46, 0.0), (0.14, -0.47, 0.0)], 0.05, 0.6), snow([(0.1, 0.47, 0.0), (0.22, 0.45, 0.0), (0.32, 0.47, 0.0)], 0.04, 0.6),
    )
    back_ = join(mirror(mirror(corner.copy(), "x"), "y"), plate(frame, 0.012, "srebro", bevel=0, back=False), star_(0.16).move(0, 0, 0.01), star_(0.16).turn(z=90).scale(1, 0.6, 0.9).move(0, 0, 0.008))
    clasp = join(slab(box(W - 0.12, -0.075, W + 0.05, 0.075), 0.024, "stal", 0.012), star_(0.11, 1.35).move(W - 0.05, 0, 0.022), star_(0.11, 1.35).turn(z=90).move(W - 0.05, 0, 0.016))
    return join(
        copies(board_, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]), plate(box(-W + 0.03, -H + 0.035, W - 0.045, H - 0.035), D - 0.03, "kartki", bevel=0),
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.026, "oprawa", sides=12), copies(turned([(D + 0.02, -0.05), (D + 0.052, -0.035), (D + 0.052, 0.035), (D + 0.02, 0.05)], "srebro", sides=12, e=0.8), [dict(move=(-W, y, 0)) for y in (-0.46, -0.17, 0.17, 0.46)]),
        copies(star_(0.075), [dict(turn=(0, -90, 0), move=(-W - D - 0.03, y, 0)) for y in (-0.315, 0.0, 0.315)]),
        face.move(0, 0, D + 0.034), back_.turn(y=180).move(0, 0, -D - 0.034), slab(box(W - 0.03, -0.07, W + 0.05, 0.07), D + 0.045, "stal", 0.02), clasp.move(0, 0, D + 0.05), clasp.copy().scale(1, 1, -1),
        # the bookmark: two feathers out of the foot, their quills out of the head
        feather_("b").scale(0.34, 0.31, 0.3).turn(z=180 - 14).move(-0.24, -H + 0.12, 0.03), feather_("s").scale(0.3, 0.27, 0.26).turn(z=180 + 12).move(-0.26, -H + 0.12, -0.03),
        quillf("s", 0.22, 1.2).turn(z=-34).move(-0.22, H - 0.15, 0.0),
    )


def orb():
    R, y = 0.215, 0.04
    # built facing +Z: the globe on a throne of silver feet, a ruff of grey and white feathers spread behind it like a harpy's crest
    ruff = []
    for i in range(13):
        a = -132 + 22 * i
        l = 0.255 + 0.025 * math.cos(math.radians(a))
        ruff.append(quillf("s" if i % 2 else "b", l, 1.5, a < 0).turn(z=-a - (9 if a > 0 else -9 if a < 0 else 0)).move(0.175 * math.sin(math.radians(a)), y + 0.175 * math.cos(math.radians(a)), -0.08 - 0.02 * (i % 2)))
    leg = join(plate(poly([(0.1, -0.16), (0.2, -0.12), (0.25, 0.04), (0.29, 0.02), (0.29, -0.14), (0.27, -0.27), (0.36, -0.36), (0.36, -0.42), (0.14, -0.42), (0.14, -0.3)]), 0.055, "srebro", bevel=0.022, sharp=False, rim=0.03),
               snow([(0.25, 0.04, 0), (0.27, 0.055, 0), (0.3, 0.03, 0)], 0.045), snow([(0.26, -0.31, 0), (0.32, -0.34, 0), (0.37, -0.37, 0)], 0.045))
    return join(
        ball(R, "lod", at=(0, y, 0), sides=20, rings=13), *ruff, torus(0.235, 0.028, "srebro", at=(0, y, -0.07), axis="z", n=20, sides=5),
        ring(leg, 4, start=45), turned([(0.0, -0.36), (0.17, -0.35), (0.2, -0.28), (0.13, -0.24), (0.15, -0.17), (0.21, -0.12), (0.19, -0.1), (0, -0.1)], "stal", sides=8),
        plate(poly([(0, 0.06), (0.09, -0.06), (0.06, -0.2), (0, -0.33), (-0.06, -0.2), (-0.09, -0.06)]), 0.035, "srebro", bevel=0.026).move(0, -0.06, 0.24), star_(0.085).move(0, -0.18, 0.27),
        mirror(talon(0.22, 0.045, 0.7).turn(z=-70).move(0.17, -0.08, 0.1)), mirror(icicles([(0.2, -0.13, 0.12, 180, 0.2), (0.12, -0.15, 0.09, 180, 0.23)])),
    ).turn(y=90)


def relic():
    # a frozen shrine: eight walls, a lancet of ice in front, pinnacles at the corners, grey wings folded down its flanks
    s8 = [(math.cos(TAU * (k + 0.5) / 8) * 1.08, math.sin(TAU * (k + 0.5) / 8) * 1.08) for k in range(8)]
    tw = lambda prof, mat, **k: turned(prof, mat, section=s8, smooth=False, **k)
    r = 0.225
    pin = join(sweep(line((0, -0.38, 0), (0, 0.22, 0), 2), 0.034, "srebro", sides=4, phase=45, smooth=False), turned([(0.034, 0), (0.052, 0.02), (0.045, 0.05), (0, 0.17)], "srebro", at=(0, 0.2, 0), sides=4, smooth=False), slab(box(-0.06, -0.47, 0.06, -0.34), 0.06, "stal", 0.016))
    arch = lambda w, h: poly([(-w, -h), (w, -h), (w, h * 0.35), (w * 0.6, h * 0.75), (0, h), (-w * 0.6, h * 0.75), (-w, h * 0.35)])
    lancet = join(plate(arch(0.085, 0.26).difference(arch(0.055, 0.215)), 0.045, "srebro", bevel=0.014, sharp=False, back=False), plate(arch(0.06, 0.22), 0.016, "czern", bevel=0, back=False), turned([(0, -0.19), (0.05, -0.06), (0.04, 0.06), (0, 0.19)], "blask", sides=4, smooth=False).scale(1, 1, 0.8).move(0, 0, 0.02))
    small = join(plate(arch(0.045, 0.19), 0.018, "blask", bevel=0, back=False), plate(arch(0.062, 0.215).difference(arch(0.042, 0.185)), 0.03, "srebro", bevel=0.01, sharp=False, back=False))
    d = r * 1.0
    fold = join(*[quillf(k, l, w, q).turn(z=180 + a).move(x, y, z) for k, l, w, q, a, x, y, z in (("s", 0.66, 0.95, False, 26, 0.0, 0.2, 0.0), ("b", 0.62, 0.95, False, 14, 0.0, 0.19, 0.03), ("s", 0.5, 0.95, False, 38, 0.02, 0.2, -0.03), ("k", 0.24, 1.3, False, 24, 0.0, 0.22, 0.04))])
    return join(
        tw([(0, -0.52), (r + 0.1, -0.52), (r + 0.1, -0.45), (r + 0.05, -0.43), (r + 0.05, -0.38), (r, -0.36), (r - 0.01, 0.16), (r + 0.045, 0.18), (r + 0.045, 0.22), (r + 0.01, 0.23)], "ryta"),
        tw([(r + 0.02, 0.22), (0.11, 0.36), (0.075, 0.37), (0.07, 0.43), (0, 0.44)], "stal"), turned([(0.05, 0), (0.06, 0.05), (0.03, 0.13), (0, 0.2)], "blask", at=(0, 0.42, 0), sides=5, smooth=False), ring(talon(0.16, 0.028, 0.6, n=5, sides=4).move(0.055, 0.41, 0), 4, start=45),
        ring(pin.move((r + 0.03) * 1.05, 0, 0), 8, start=22.5), lancet.turn(y=90).move(d, -0.1, 0), *[small.copy(twin=i > 0).turn(y=90 + a).move(d * math.cos(math.radians(a)), -0.1, -d * math.sin(math.radians(a))) for i, a in enumerate((45, -45, 135, -135, 180))],
        ring(snow([(r + 0.06, 0.225, -0.09), (r + 0.065, 0.23, 0.0), (r + 0.06, 0.225, 0.09)], 0.035, n=5), 8), ring(snow([(r + 0.11, -0.45, -0.1), (r + 0.12, -0.45, 0.0), (r + 0.11, -0.45, 0.1)], 0.035, n=5), 8),
        ring(icicle_().scale(0.13, 0.12, 0.13).turn(z=180).move(r + 0.06, 0.18, 0.0), 8, start=8),
        mirror(join(turned_([(0, 0.05), (0.04, 0.02), (0.045, -0.02), (0, -0.05)], "srebro", sides=6).move(0, 0.21, 0), fold).turn(y=-90).move(0.04, 0, r + 0.1), "z"),
    )


# ------------------------------------------------------------------------------------------------ ornaments of rarity

def spur_():
    """A harpy's talon: a thick knuckle, then a long hook."""
    return sweep([v3(0, 0, 0), v3(-0.09, 0.2, 0), v3(-0.13, 0.42, 0), v3(-0.06, 0.72, 0), v3(0.2, 1.0, 0)], [0.11, 0.165, 0.12, 0.085, 0.0], "szpon", sides=6, caps=(False, False), e=lambda t: 1 - 0.55 * t)


def noble_():
    """A silver talon with a white feather lying along its back."""
    claw = sweep([v3(0.02, 0, 0), v3(0.03, 0.26, 0), v3(0.12, 0.5, 0), v3(0.32, 0.62, 0)], [0.07, 0.1, 0.06, 0.0], "srebro", sides=4, caps=(False, False), e=lambda t: 1 - 0.6 * t)
    f = vane([(0, -0.02, 0.04, 0.04, 1), (0.2, -0.06, 0.14, 0.09, 1), (0.62, -0.07, 0.17, 0.14, 0.8), (0.84, -0.01, 0.1, 0.12, 0.25), (1.0, 0.09, 0, 0, 0)], "pioro", None, t=0.05, cup=0.1)
    return join(f, claw)


MOTIF = dict(spur=spur_, noble=noble_, trim="srebro", gem="lod", glow="blask", cloth="wstazka")
SPOTS = {
    "sword1h": dict(blade=[(0.8, -0.2, 0.17, 0.09), (1.5, -0.22, 0.2, 0.08), (2.3, -0.26, 0.25, 0.07), (2.7, -0.08, 0.26, 0.03), (3.06, 0.2, 0.2, 0.008)], guard=0.45, r=0.1, neck=0.24, guard_t=0.1, low=-0.66),
    "saber1h": dict(blade=saber_stations(), guard=0.42, r=0.1, neck=0.33, guard_t=0.13, low=-0.56),
    "sword2h": dict(blade=[(1.5, -0.17, 0.17, 0.08), (2.5, -0.19, 0.19, 0.075), (3.3, -0.15, 0.15, 0.05), (4.22, 0, 0, 0.008)], guard=1.1, r=0.097, neck=0.88, guard_t=0.12, low=-0.8),
    "axe1h": dict(socket=1.2, r=0.1, cheek=0.15, centre=(0, 1.63, 0)), "mace1h": dict(socket=1.04, r=0.1), "flail1h": dict(socket=0.82, r=0.1, centre=FLAIL, R=0.42, low=-0.52),
    "scepter": dict(socket=1.0, r=0.092), "wand": dict(socket=0.62, r=0.055, hands=0.42),
    "axe2h": dict(socket=2.44, r=0.1, hands=1.2, cheek=0.17, centre=(0, 2.82, 0), low=-0.92), "hammer2h": dict(socket=2.56, r=0.1, hands=1.2, cheek=0.25, centre=(0, 3.08, 0)), "spear2h": dict(socket=2.42, r=0.092, hands=1.15, wing_y=2.44),
    "staff": dict(socket=2.66, r=0.095, hands=0.65), "runestaff": dict(socket=2.4, r=0.095, hands=0.65), "holystaff": dict(socket=2.3, r=0.095, hands=0.65, wings=90),
    "shortbow": dict(limb=curve(SHORT, 17), r=0.09, string=(-0.47, 1.52)), "bow": dict(limb=curve(BOW, 20), r=0.09, string=(-0.52, 1.9)), "longbow": dict(limb=curve(LONG, 20), r=0.095, string=(-0.5, 2.38)),
    "crossbow": dict(front=1.5, tip=(0.02, 1.0, 0.96), top=0.14), "heavycrossbow": dict(front=1.78, tip=(0.0, 1.08, 1.1), top=0.17, side=0.17, butt=0.2),
    "shield": dict(outline=[(-0.62, -0.95), (0.62, -0.95), (0.62, 1.0), (-0.62, 1.0)], middle=(0.0, 0.0)),
    "tome": dict(face=0.2), "quiver": dict(rim=0.45, sink=0.7), "orb": dict(rim=-0.3, sink=0.8), "relic": dict(rim=-0.4, sink=0.8),
}
