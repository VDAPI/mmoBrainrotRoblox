"""Tier 60, the scorpions of the Scorched Waste: blackened plate in old gold, green-grey hide, red desert leather, bronze claws and amber.
Three shapes carry the theme: a tail of overlapping rings, pincers and the sting. Spur of the ornaments: a sting on its bulb."""
import math

from geo import *
from mats import *

TIER = 60
MATS = {
    "stal": metal("#5f6168", lo="#15161a", wear="#b9bcc4", edge="#dfe2e8", hammer=0.35, engrave=0.0, rough=0.34),
    "zbrocze": metal("#2f3036", lo="#0c0c0f", wear="#7d7e86", engrave=0.5, pattern="scales", scale=0.55, hammer=0.2, rough=0.42),
    "czern": metal("#323136", lo="#0b0a0d", wear="#9a948b", hammer=0.45, rough=0.42),
    "ryta": metal("#3b393e", lo="#0a090c", wear="#a89c86", engrave=0.55, pattern="vines", scale=0.55, rough=0.42),
    "zloto": metal("#94672a", lo="#2b1807", wear="#efc878", hammer=0.45, rough=0.32),
    "zlotor": metal("#99692b", lo="#241405", wear="#f3cf82", engrave=0.8, pattern="runes", scale=0.42, rough=0.34),
    "zadlo": metal("#d3922a", lo="#5e3206", wear="#ffe9a6", edge="#ffedb0", hammer=0.15, rough=0.3),
    "luska": scales("#434c3a", lo="#090d0a", wear="#a3966a", size=0.105, metallic=0.3, rough=0.4),
    "uchwyt": scales("#394234", lo="#080b08", wear="#8f8560", size=0.075, metallic=0.25, rough=0.44),
    "plytka": metal("#3d4637", lo="#1a2017", wear="#626548", edge="#a5854c", hammer=0.5, rough=0.46, metallic=0.4),
    "skora": leather("#5a271a", lo="#220d0a", wear="#a5644a", wrap=0.1),
    "hebel": leather("#602b1b", lo="#240f0a", wear="#a9694c", grain=0.5),
    "szpon": bone("#68431f", lo="#211208", wear="#e6c78c", cracks=0.15, rings=0.45, tip="#dcb878"),
    "bursztyn": gem("#f09a18", lo="#6e2c05", core="#ffe9a0", veins=0.55, scale=0.8),
    "blask": gem("#ffb024", lo="#c4580a", core="#fff3bd", veins=0.6, scale=0.8),
    "kamien": stone("#3b3b41", lo="#131317", wear="#85817c", cracks=0.45),
    "tkanina": cloth("#7c2c1b", lo="#260c09", wear="#b8694a"),
    "piora": feather("#b7ab98", lo="#5d5348", tip="#e8dfcd"),
    "drzewce": wood("#3f2a1d", lo="#130b07", wear="#7c5a3e"),
    "kartki": paper("#c09c64", lo="#6e4d2b"),
    "ciecwa": leather("#a9854f", lo="#573d1d", grain=0.1),
}
for _k, _d in dict(stal=0.95, zloto=0.85, zlotor=0.9, czern=0.8, skora=0.75, hebel=0.7, luska=1.35, uchwyt=1.05, szpon=0.9, kamien=0.8, drzewce=0.35, piora=0.7, tkanina=0.5,
                   bursztyn=1.1, plytka=3.2, ciecwa=0.35).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ small parts

def pale(t):
    """Corner value along a claw: dark bronze from the root on, pale at the tip."""
    return 1 if t < 0.4 else 1 - 0.75 * (t - 0.4) / 0.6


def fit(m, k):
    """The charts of a piece built big and scaled by k, brought to its true size."""
    m.UV = [[(u * k, v * k) for u, v in q] for q in m.UV]
    return m


@shared
def grip(a, b, r=0.095, mat="uchwyt"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def _hoop(r, h, mat, thick):
    return turned([(r * 0.92, -h / 2), (r + thick, -h * 0.36), (r + thick * 1.25, 0), (r + thick, h * 0.36), (r * 0.92, h / 2)], mat, sides=9, e=0.8)


def hoop(r, y, h=0.08, mat="zloto", thick=0.028):
    """A gold ring at height y."""
    return _hoop(r, h, mat, thick).move(0, y, 0)


@shared
def _claw(l, mat):
    return horn([(0, -0.06 * l, 0), (-0.08 * l, 0.36 * l, 0), (0.02 * l, 0.74 * l, 0), (0.34 * l, 1.0 * l, 0)], 0.155 * l, mat, sides=5, n=5, power=0.75, flat=0.8,
                e=pale)


def claw(l, fat=1.0, mat="szpon", left=False):
    """A bronze claw along +Y hooked towards +X (left: -X). Painted in three sizes only."""
    b = min((0.16, 0.28, 0.5), key=lambda q: abs(math.log(q / l)))
    k = l / b
    return _claw(b, mat).scale(k * fat * (-1 if left else 1), k, k * fat)


@shared
def _sting(mat, tip):
    s = 0.35
    m = join(turned([(0.09, 0), (0.2, 0.12), (0.225, 0.26), (0.17, 0.42), (0.08, 0.5)], mat, sides=7, e=0.8),
             horn([(0, 0.4, 0), (-0.06, 0.62, 0), (0.06, 0.86, 0), (0.36, 1.0, 0)], 0.125, tip, sides=6, n=6, power=0.7, e=pale))
    return fit(m.scale(s), s)


def sting(l, mat="zloto", tip="szpon", left=False, fat=1.0):
    """The end of a scorpion's tail: a bulb and a hooked needle, along +Y, hooked to +X."""
    k = l / 0.35
    return _sting(mat, tip).scale(k * fat * (-1 if left else 1), k, k * fat)


@shared
def _seg(mat, sides, rim):
    s = 0.13
    m = turned([(0.6, 0), (1.0, 0.16), (1.03, 0.56), (0.93, 0.7)], mat, sides=sides, e=0.9)
    m = join(m, turned([(0.9, 0.66), (1.12, 0.7), (1.12, 0.9), (0.6, 1.0)], rim, sides=sides, e=0.7))
    return fit(m.scale(s), s)


def along(P, t):
    """Point and direction at the share t of the length of a path."""
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(t + 0.02) - f(t - 0.02)), al[-1]


def tail(P, r, n, mat="czern", rim="zloto", sides=7, end=0.0, left=False, spikes=0.0, spike_left=True, flat=1.0, frm=0.0, to=1.0, lap=1.22):
    """A scorpion's tail along the path P: n overlapping rings, r = (first, last) radius; end = length of its sting,
    spikes = length of the thorns on its back."""
    out = []
    for i in range(n):
        t0 = frm + (to - frm) * i / n
        p, _, L = along(P, t0)
        q, _, _ = along(P, t0 + (to - frm) / n)
        d = unit(q - p)
        h = L * (to - frm) / n * lap
        w = r[0] + (r[1] - r[0]) * (i / max(1, n - 1))
        c = _seg(mat, sides, rim).scale(w / 0.13, h / 0.13, w * flat / 0.13)
        if spikes:
            k = spikes * (0.7 + 0.3 * w / r[0])
            s = 1 if spike_left else -1
            c = join(c, claw(k, left=not spike_left).turn(z=s * 62).move(-s * w * 0.8, h * 0.55, 0))
        out.append(c.point(d, p))
    if end:
        p, d, _ = along(P, to)
        a = along(P, to - 0.06)[1]
        out.append(sting(end, left=left).point(a, p - a * end * 0.06))
    return join(*out)


@shared
def _stud(mat):
    return turned([(0.03, -0.004), (0.026, 0.014), (0, 0.024)], mat, sides=6, e=0.7).turn(x=90)


def stud(x, y, z, r=0.03, mat="zloto"):
    """A rivet on the +Z face."""
    return _stud(mat).scale(r / 0.03).move(x, y, z)


def studs(pts, z, r=0.03, mat="zloto"):
    """Rivets on both faces."""
    m = join(*[stud(x, y, z, r, mat) for x, y in pts])
    return join(m, *[stud(-x, y, z, r, mat).turn(y=180) for x, y in pts])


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


@shared
def pincer(l, mat="czern", tip="zloto"):
    """A scorpion's pincer in the XY plane along +Y: the thick finger on the left, the thumb on the right."""
    hand = path([(-0.1, 0), (-0.27, 0.16), (-0.33, 0.42), (-0.25, 0.74), (0.05, 1.02)], [(0.05, 1.02), (-0.06, 0.78), (-0.09, 0.62)], [(-0.09, 0.62), (-0.045, 0.57)], [(-0.045, 0.57), (-0.1, 0.5), (-0.06, 0.4)],
                [(-0.06, 0.4), (0.03, 0.36), (0.13, 0.26)], [(0.13, 0.26), (0.1, 0.0)])
    thumb = path([(0.02, 0.38), (0.12, 0.24), (0.24, 0.42), (0.26, 0.66), (0.1, 0.95)], [(0.1, 0.95), (0.11, 0.7), (0.07, 0.56)], [(0.07, 0.56), (0.02, 0.38)])
    s = lambda p: affinity.scale(p, l, l, origin=(0, 0))
    return join(plate(s(hand), 0.085 * l, mat, bevel=0.055 * l, edge=tip, sharp=False, rim=0.03 * l), plate(s(thumb), 0.075 * l, tip, bevel=0.055 * l, sharp=False, rim=0.025 * l))


@shared
def foot(r, l, claws=4):
    """The butt of a haft: a gold cup with little claws and a point, from the origin down."""
    m = [turned([(r * 0.95, 0.03), (r * 1.35, 0.0), (r * 1.2, -0.06), (r * 1.55, -l * 0.34), (r * 1.2, -l * 0.46)], "zloto", sides=8, e=0.8),
         turned([(r * 1.15, -l * 0.42), (r * 0.8, -l * 0.6), (0, -l)], "czern", sides=6, e=0.6, smooth=False)]
    if claws:
        m.append(ring(claw(l * 0.5).turn(z=-155).move(r * 1.25, -l * 0.26, 0), claws))
    return join(*m)


@shared
def drum(r, l):
    """A heavy black pommel between gold rings with a gold point."""
    return join(turned([(r * 0.95, 0.04), (r * 1.4, 0.02), (r * 1.45, -0.05), (r * 1.25, -0.08)], "zloto", sides=8, e=0.8), turned([(r * 1.2, -0.06), (r * 1.6, -l * 0.62)], "ryta", sides=8, smooth=False),
                turned([(r * 1.55, -l * 0.58), (r * 1.78, -l * 0.64), (r * 1.72, -l * 0.76), (r * 0.8, -l * 0.86), (0, -l)], "zloto", sides=8, e=0.8))


@shared
def _shingle(w, h, t, mat):
    """One hard scale on the XY plane, its point down, its lower rim standing off."""
    m = Mesh()
    V = [(-w, h / 2, 0), (w, h / 2, 0), (w, -0.08 * h, t), (0, -h / 2, t * 1.15), (-w, -0.08 * h, t), (0, 0.02 * h, t * 1.9), (w, -0.08 * h, 0), (0, -h / 2, 0), (-w, -0.08 * h, 0)]
    E = [0.8, 0.8, 0.12, 0.0, 0.12, 1, 0.3, 0.3, 0.3]
    F = [(5, 0, 4), (5, 4, 3), (5, 3, 2), (5, 2, 1), (5, 1, 0), (4, 8, 7, 3), (3, 7, 6, 2)]
    return_uv = [[(V[i][0], V[i][1] - (0.02 if i > 5 else 0)) for i in f] for f in F]
    m.add(V, F, return_uv, [[E[i] for i in f] for f in F], mat, smooth=False)
    return m


def shingles(shape, w=0.09, h=0.24, t=0.016, mat="plytka"):
    """Rows of hard scales over a polygon, looking at +Z."""
    x0, y0, x1, y1 = shape.bounds
    out, row, y = [], 0, y0 + h * 0.3
    while y < y1 + h * 0.1:
        n = int((x1 - x0) / (2 * w)) + 2
        for i in range(n):
            x = x0 + (i + (0.5 if row % 2 else 0)) * 2 * w
            if shape.buffer(0.01).contains(Point(x, min(max(y, y0), y1))):
                out.append(_shingle(w * 1.02, h, t, mat).move(x, y, 0.004 * (row % 2)))
        y += h * 0.56
        row += 1
    return join(*out)


def edge_line(y0, y1, w0, w1, n, barb, step=0.035, start=0.0):
    """One edge of a barbed blade as [(y, half width)]: it swells towards every barb and falls back."""
    ys = [y0 + (y1 - y0) * (i + start) / n for i in range(n + 1)]
    w = lambda y: float(np.interp(y, [y0, y1], [w0, w1]))
    out = [(y0, w(y0))]
    for a, b in zip([y0] + [q for q in ys if y0 < q < y1 - 0.02], [q for q in ys if y0 < q < y1 - 0.02] + [None]):
        if b is None:
            break
        out += [(b - step, w(b) + barb), (b, w(b))]
    return out + [(y1, w(y1))]


def barbed(left, right, tip, t0, t1, ystart=None):
    """Blade stations from its two edge lines and its tip height."""
    yl, xl = zip(*left)
    yr, xr = zip(*right)
    ys = sorted(set(round(q, 4) for q in (*yl, *yr)))
    y0 = ys[0]
    return [(y, -float(np.interp(y, yl, xl)), float(np.interp(y, yr, xr)), t0 + (t1 - t0) * (y - y0) / (tip - y0)) for y in ys] + [(tip, 0, 0, 0.006)]


# ------------------------------------------------------------------------------------------------ one hand

SWORD = barbed(edge_line(0.6, 2.66, 0.17, 0.15, 4, 0.075, start=0.1), edge_line(0.6, 2.66, 0.17, 0.15, 4, 0.075, start=0.55), 3.08, 0.062, 0.035)


def sword1h():
    arm = poly([(0, 0.38), (0.42, 0.36), (0.47, 0.27), (0.6, 0.29), (0.62, 0.46), (0.6, 0.63), (0.47, 0.65), (0.42, 0.56), (0, 0.6)])
    P = curve([(0, -0.4, 0), (0.0, -0.54, 0), (0.05, -0.66, 0), (0.17, -0.71, 0)], 9)
    return join(
        grip(-0.42, 0.36, 0.092, "skora"), hoop(0.092, -0.38), hoop(0.092, 0.34),
        tail(P, (0.115, 0.08), 3, end=0.27, left=True, spikes=0.0),
        mirror(slab(arm, 0.075, "zloto", 0.03)), mirror(plate(poly([(0.1, 0.42), (0.4, 0.41), (0.4, 0.52), (0.1, 0.55)]), 0.084, "luska", bevel=0)),
        slab(poly([(-0.13, 0.34), (0.13, 0.34), (0.17, 0.48), (0.1, 0.66), (0, 0.8), (-0.1, 0.66), (-0.17, 0.48)]), 0.1, "zloto", 0.04),
        studs([(0, 0.49)], 0.098, 0.055, "czern"), studs([(0.535, 0.46), (-0.535, 0.46)], 0.073, 0.034),
        blade(SWORD, "stal", bevel=0.42, fuller=0.45, fuller_mat="zbrocze"),
    )


def saber_stations():
    st = []
    for i in range(17):
        s = i / 16
        y = 0.46 + 2.54 * s
        c = 0.03 + 0.02 * s + 0.4 * math.sin(math.pi * s * 0.97) ** 1.3
        w = 0.105 + 0.105 * math.sin(min(1.0, s / 0.66) * math.pi / 2) ** 2 if s < 0.66 else 0.21 * (1 - ((s - 0.66) / 0.34) ** 1.7)
        st.append((y, c - w * 0.9, c + w, 0.052 * (1 - 0.6 * s)))
    return st


def saber1h():
    st = saber_stations()
    ys = [q[0] for q in st]
    back = lambda y: float(np.interp(y, ys, [q[1] for q in st]))
    spikes = []
    for i in range(7):
        y = 0.86 + 0.29 * i
        a = math.degrees(math.atan2(back(y + 0.05) - back(y - 0.05), 0.1))
        spikes.append(claw(0.25 + 0.03 * i, 1.05).turn(z=52 - a).move(back(y) + 0.045, y, 0))
    a = [(q[1] + 0.05, q[0]) for q in st[1:14]]
    b = [(q[1] + 0.05 + (q[2] - q[1]) * 0.34, q[0]) for q in st[1:14]]
    panel = plate(poly(a + b[::-1]), 0.012, "zbrocze", bevel=0.01, sharp=False, rim=0.004)
    side = panel.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.interp(V[:, 1], ys, [q[3] for q in st])], 1))
    bow = curve([(0.02, 0.45, 0), (0.28, 0.42, 0), (0.44, 0.22, 0), (0.45, -0.06, 0), (0.34, -0.32, 0), (0.06, -0.45, 0)], 13)
    beads = [stud(0, 0, 0, 0.034).turn(y=90).move(0.045, 0, 0).point(along(bow, t)[1], along(bow, t)[0]) for t in (0.3, 0.44, 0.58, 0.72)]
    return join(
        grip(-0.42, 0.36, 0.1), hoop(0.1, 0.33, 0.09), drum(0.1, 0.34).move(0, -0.4, 0),
        blade(st, "stal", single=True, bevel=0.62), side, side.copy().turn(y=180).scale(-1, 1, 1), *spikes,
        sweep(bow, lambda t: 0.042 + 0.022 * math.sin(math.pi * t), "zloto", sides=6, flat=1.5, up=(0, 0, 1)), *beads,
        # a short block of a guard, its back quillon a pincer's finger
        slab(poly([(-0.26, 0.4), (0.18, 0.38), (0.2, 0.52), (0.12, 0.62), (-0.1, 0.62), (-0.26, 0.54)]), 0.11, "zloto", 0.035), studs([(0.0, 0.5)], 0.108, 0.05, "czern"),
        slab(poly([(-0.24, 0.32), (-0.36, 0.34), (-0.38, 0.48), (-0.36, 0.64), (-0.24, 0.62)]), 0.085, "zloto", 0.03),
    )


def socket_block(w, h, z, mat="czern"):
    """A riveted box round the haft's end."""
    return join(slab(box(-w, -h, w, h), z, mat, 0.03), *[slab(box(-w - 0.02, y - 0.045, w + 0.02, y + 0.045), z + 0.018, "zloto", 0.016) for y in (-h + 0.03, h - 0.03)])


def axe1h():
    y = 1.7
    out = axehead(1.0, -52, 34, neck=0.34, waist=0.34, pinch=0.72, beard=0.22, n=11)
    rune = unary_union([tooth([(0.5, 0.2), (0.74, 0.14), (0.7, -0.06), (0.58, -0.02), (0.6, -0.2)], 0.045), tooth([(0.46, 0.06), (0.56, 0.08), (0.52, -0.16), (0.66, -0.3)], 0.045)])
    P = curve([(-0.08, y + 0.06, 0), (-0.34, y + 0.22, 0), (-0.62, y + 0.16, 0), (-0.8, y - 0.08, 0)], 13)
    return join(
        grip(-0.36, 0.9, 0.1), grip(0.86, 1.4, 0.098, "drzewce"), drum(0.1, 0.32).move(0, -0.33, 0),
        sweep(spiral(0.46, 0.92, 0.108, 1.5, 15), 0.02, "zloto", sides=4), hoop(0.1, 0.42), hoop(0.1, 0.96, 0.1),
        turned([(0.1, 0), (0.15, 0.04), (0.13, 0.12), (0.17, 0.3)], "zlotor", at=(0, 1.16, 0), sides=8),
        socket_block(0.17, 0.29, 0.15).move(0, y, 0), studs([(0.0, y)], 0.15, 0.06),
        turned([(0.12, 0), (0.15, 0.04), (0.06, 0.1), (0, 0.24)], "zloto", at=(0, y + 0.28, 0), sides=6),
        plate(out, 0.05, "ryta", bevel=0.12, edge="stal").move(0.06, y, 0), plate(rune, 0.058, "zloto", bevel=0.012, sharp=False, rim=0.045).move(0.06, y, 0),
        # the poll is a scorpion's tail
        tail(P, (0.17, 0.095), 5, mat="szpon", end=0.36, left=True, flat=0.85),
    )


def mace1h():
    y = 1.46
    fl = poly([(0.12, -0.5), (0.3, -0.52), (0.42, -0.42), (0.34, -0.16), (0.34, 0.16), (0.42, 0.42), (0.3, 0.52), (0.12, 0.5)])
    return join(
        grip(-0.3, 0.9, 0.1), drum(0.1, 0.32).move(0, -0.28, 0), hoop(0.1, 0.42), hoop(0.1, 0.7),
        turned([(0.1, 0), (0.16, 0.05), (0.13, 0.12), (0.2, 0.24)], "zlotor", at=(0, 0.76, 0), sides=8),
        turned([(0.14, -0.52), (0.27, -0.4), (0.25, 0), (0.27, 0.4), (0.14, 0.52)], "zbrocze", at=(0, y, 0), sides=12, phase=15),
        ring(slab(fl, 0.042, "czern", 0.03), 6).move(0, y, 0),
        turned([(0.3, -0.075), (0.365, -0.06), (0.365, 0.06), (0.3, 0.075)], "zlotor", at=(0, y, 0), sides=12, smooth=False, e=0.8),
        *[claw(0.34, 1.1).turn(z=-72 + 14 * (h > 0)).move(0.24, h, 0).turn(y=30 + 60 * i).move(0, y, 0) for i in range(6) for h in (-0.26, 0.24)],
        turned([(0.2, 0), (0.24, 0.04), (0.16, 0.1), (0.07, 0.14), (0, 0.32)], "zloto", at=(0, y + 0.47, 0), sides=6),
        *[stud(0, h, 0.36, 0.034).turn(y=90 + 60 * i).move(0, y, 0) for i in range(6) for h in (0.0,)],
    )


FLAIL = (0.5, 1.42, 0)


def flail1h():
    c, R = FLAIL, 0.3
    g = (1 + 5 ** 0.5) / 2
    dirs = [unit(q) for a in (1, -1) for b in (g, -g) for q in ((0, a, b), (a, b, 0), (b, 0, a))]
    strap = turned([(R - 0.01, -0.06), (R + 0.03, -0.045), (R + 0.03, 0.045), (R - 0.01, 0.06)], "zloto", sides=16, e=0.8)
    spike_ = join(turned([(0.085, -0.03), (0.08, 0.03), (0.05, 0.05)], "zloto", sides=6, e=0.8), claw(0.28, 1.15))
    return join(
        grip(-0.24, 0.9, 0.1), foot(0.105, 0.3, 4).move(0, -0.2, 0), hoop(0.1, 0.42), hoop(0.1, 0.72),
        turned([(0.1, 0), (0.15, 0.04), (0.13, 0.12), (0.16, 0.18), (0.12, 0.26), (0.06, 0.3), (0, 0.31)], "zlotor", at=(0, 0.84, 0), sides=8),
        torus(0.07, 0.026, "zloto", at=(0, 1.18, 0), axis="z", n=10, sides=5),
        chain(curve([(0, 1.2, 0), (0.0, 1.5, 0), (0.08, 1.86, 0), (0.28, 2.06, 0), (0.45, 1.96, 0), (0.5, 1.76, 0)], 16), "stal", link=0.14, r=0.026),
        ball(R, "kamien", at=c, sides=12, rings=8).rough(0.02, 0.2, 3),
        *[strap.copy(twin=i > 0).turn(*q).turn(z=20).move(*c) for i, q in enumerate(((0, 0, 0), (90, 0, 0)))],
        copies(spike_, [lambda m, d=d: m.point(unit(rot(z=20) @ d), v3(*c) + unit(rot(z=20) @ d) * R * 0.95) for d in dirs]),
    )


def scepter():
    y = 1.4
    crown_ = []
    for i in range(9):
        a = 40 * i
        if a == 0:
            continue
        crown_.append(claw(0.27, 1.1).turn(z=-28).move(0, 0.25, 0).turn(z=-a))
    return join(
        grip(-0.34, 0.46, 0.09, "skora"), foot(0.09, 0.28, 4).move(0, -0.28, 0), hoop(0.09, -0.26), hoop(0.09, 0.44),
        grip(0.44, 0.88, 0.086, "czern"), *[hoop(0.086, q, 0.07) for q in (0.6, 0.74)],
        ring(claw(0.16).turn(z=-40).move(0.09, 0.82, 0), 4),
        turned([(0.09, 0), (0.14, 0.05), (0.1, 0.12), (0.17, 0.24), (0.12, 0.32)], "zloto", at=(0, 0.84, 0), sides=8),
        # the eye: a shield of hide in a ring of claws
        join(slab(disc(0.27, 20, hole=0.19), 0.075, "zloto", 0.025), ball(0.2, "luska", sides=14, rings=8).scale(1, 1, 0.72), *crown_,
             studs([(0.23 * math.cos(math.radians(q)), 0.23 * math.sin(math.radians(q))) for q in range(0, 360, 60)], 0.073, 0.028, "czern"),
             # the needle on top
             blade([(0.24, -0.05, 0.05, 0.04), (0.34, -0.09, 0.09, 0.04), (0.38, -0.055, 0.055, 0.04), (0.62, 0, 0, 0.006)], "stal", bevel=0.8)).move(0, y, 0),
    )


def wand():
    fang = lambda: claw(0.2, 0.9).turn(z=-10).move(0.06, 0, 0)
    return join(
        grip(-0.28, 0.27, 0.088), drum(0.084, 0.24).move(0, -0.25, 0), hoop(0.088, 0.3, 0.1),
        ring(stud(0, 0.3, 0.118, 0.022, "czern"), 3),
        # a black joint of armour with four ribs
        turned([(0.055, 0.34), (0.1, 0.5), (0.105, 0.58), (0.05, 0.78)], "ryta", sides=8, smooth=False),
        ring(plate(poly([(0.05, 0.34), (0.12, 0.47), (0.15, 0.56), (0.11, 0.62), (0.05, 0.78)]), 0.016, "stal", bevel=0.014), 4),
        hoop(0.06, 0.8, 0.09), ring(claw(0.13).turn(z=-46).move(0.06, 0.82, 0), 3, start=30),
        grip(0.8, 0.98, 0.055, "czern"),
        # the sting itself
        ring(fang().move(0, 0.93, 0), 3, start=60),
        turned([(0.05, 0), (0.1, 0.06), (0.125, 0.16), (0.1, 0.26), (0.07, 0.3)], "zloto", at=(0, 0.9, 0), sides=9),
        horn([(0, 1.14, 0), (-0.03, 1.26, 0), (0.02, 1.4, 0), (0.16, 1.54, 0)], 0.09, "szpon", sides=8, n=8, power=0.65, e=pale),
    )


# ------------------------------------------------------------------------------------------------ two hands

SWORD2 = barbed(edge_line(1.3, 3.84, 0.2, 0.15, 5, 0.075, start=0.2), edge_line(1.3, 3.84, 0.2, 0.15, 5, 0.075, start=0.65), 4.28, 0.072, 0.036)


def sword2h():
    bar = path([(0.0, 1.0), (0.3, 1.0), (0.56, 0.95), (0.76, 0.84)], [(0.76, 0.84), (0.84, 0.92), (0.8, 1.02)], [(0.8, 1.02), (0.58, 1.12), (0.3, 1.16), (0.0, 1.18)])
    comb = [(0.24, 1.1, 0.24, -4), (0.38, 1.1, 0.27, 8), (0.52, 1.07, 0.27, 20), (0.66, 1.02, 0.25, 34), (0.78, 0.94, 0.22, 56)]
    return join(
        grip(-0.72, 0.96, 0.095), *[hoop(0.095, y, 0.08) for y in (-0.4, 0.42, 0.92)], foot(0.1, 0.42, 4).move(0, -0.68, 0),
        mirror(slab(bar, 0.07, "ryta", 0.03, edge="zloto")), mirror(join(*[claw(l, 1.05).turn(z=-a).move(x, y, 0) for x, y, l, a in comb])),
        mirror(claw(0.2, 1.0).turn(z=-150).move(0.72, 0.9, 0)),
        slab(poly([(-0.14, 0.92), (0.14, 0.92), (0.22, 1.08), (0.15, 1.28), (0.0, 1.5), (-0.15, 1.28), (-0.22, 1.08)]), 0.11, "zloto", 0.045), studs([(0, 1.1)], 0.108, 0.065, "czern"),
        blade(SWORD2, "stal", bevel=0.36, fuller=0.4, fuller_mat="zbrocze"),
        # pincers clasp the root of the blade
        mirror(claw(0.34, 0.9, left=True).turn(z=-20).move(0.16, 1.24, 0)),
        studs([(0, 1.7), (0, 2.05), (0, 2.4), (0, 2.75)], 0.045, 0.04),
    )


def axe2h():
    y = 2.74
    A = (0.12, 0.0)
    moon = affinity.translate(crescent(0.92, 0.36, -62, 62, 13), *A)
    grid = path([(0.1, 0.17), (0.34, 0.13), (0.56, 0.3), (0.68, 0.56)], [(0.68, 0.56), (0.8, 0.42), (0.78, 0.2)], [(0.78, 0.2), (0.6, 0.0), (0.78, -0.2)], [(0.78, -0.2), (0.8, -0.42), (0.68, -0.56)],
                [(0.68, -0.56), (0.56, -0.3), (0.34, -0.13), (0.1, -0.17)], [(0.1, -0.17), (0.1, 0.17)])
    side = join(plate(moon, 0.055, "ryta", bevel=0.13, edge="stal"), slab(grid, 0.078, "zloto", 0.03), studs([(0.36, 0.0), (0.68, 0.32), (0.68, -0.32)], 0.076, 0.036, "czern"),
                claw(0.24, 1.1).turn(z=-8).move(0.42, 0.12, 0), claw(0.24, 1.1, left=True).turn(z=-172).move(0.42, -0.12, 0))
    return join(
        grip(-0.62, 1.24, 0.1), foot(0.102, 0.46, 4).move(0, -0.56, 0), hoop(0.1, -0.44), hoop(0.1, 0.4), hoop(0.1, 1.24, 0.1),
        # the haft goes on as a tail with thorns on its back
        tail(line((0, 1.28, 0), (0, 2.32, 0), 3), (0.115, 0.125), 6, spikes=0.2),
        turned([(0.13, 0), (0.19, 0.05), (0.16, 0.14), (0.16, 0.72), (0.2, 0.8), (0.13, 0.9)], "czern", at=(0, y - 0.44, 0), sides=8, smooth=False),
        hoop(0.17, y - 0.24, 0.1), hoop(0.17, y + 0.24, 0.1),
        turned([(0.12, 0), (0.15, 0.05), (0.09, 0.12), (0, 0.42)], "zloto", at=(0, y + 0.44, 0), sides=6),
        mirror(side.move(0.0, y, 0)), studs([(0, y)], 0.165, 0.085),
    )


def hammer2h():
    y = 3.12
    cube = lambda x0, x1, h, mat, b=0.05: slab(box(x0, -h, x1, h), h, mat, b)
    face = join(slab(box(0.62, -0.38, 0.88, 0.38), 0.38, "ryta", 0.07, edge="kamien"), cube(0.57, 0.67, 0.42, "zloto", 0.025),
                plate(star(4, 0.24, 0.1, phase=0), 0.05, "zloto", bevel=0.05, back=False).turn(y=90).move(0.87, 0, 0))
    thorns = []
    for j, (z, h) in enumerate(((0, 0.24), (0, 0), (0, -0.24), (0.2, 0.12), (-0.2, 0.12), (0.2, -0.14), (-0.2, -0.14))):
        d = unit((-1, h * 2.4 + 0.12, z * 2.4))
        thorns.append(claw(0.44 if j < 3 else 0.36, 1.0).point(d, (-0.36, y + h, z), up=(0, 0, 1)))
    rune = unary_union([tooth([(-0.1, 0.16), (0.0, 0.05), (0.1, 0.16)], 0.05), tooth([(0, 0.2), (0, -0.2)], 0.05), tooth([(-0.1, -0.02), (0.0, -0.13), (0.1, -0.02)], 0.05)])
    return join(
        grip(-0.6, 1.24, 0.1), grip(1.24, 2.8, 0.09, "czern"), foot(0.105, 0.46, 4).move(0, -0.52, 0), hoop(0.1, -0.42), hoop(0.1, 0.4), hoop(0.1, 1.24, 0.1), hoop(0.09, 1.7),
        grip(1.72, 2.18, 0.098, "skora"), hoop(0.09, 2.2),
        turned([(0.09, 0), (0.15, 0.05), (0.13, 0.14), (0.21, 0.32)], "zlotor", at=(0, 2.52, 0), sides=8),
        cube(-0.4, 0.62, 0.31, "ryta").move(0, y, 0), *[cube(x - 0.055, x + 0.055, 0.345, "zloto", 0.02).move(0, y, 0) for x in (-0.36, 0.52)], face.move(0, y, 0),
        *[slab(box(-0.3, -0.05, 0.48, 0.05), 0.33, "zloto", 0.014).move(0, y + q, 0) for q in (0.24, -0.24)],
        copies(plate(rune, 0.02, "zloto", bevel=0.014, back=False), [dict(move=(0.1, y, 0.31)), dict(turn=(0, 180, 0), move=(0.1, y, -0.31))]),
        studs([(x, y + q) for x in (-0.36, 0.52) for q in (-0.2, 0.2)], 0.345, 0.04, "czern"), *thorns,
        # a tail lies over the head: rings and a sting that strikes with the face
        tail(curve([(-0.34, y + 0.3, 0), (-0.1, y + 0.48, 0), (0.2, y + 0.52, 0), (0.42, y + 0.44, 0)], 9), (0.12, 0.085), 5, end=0.28, flat=1.1),
    )


SPEAR = barbed(edge_line(3.02, 3.7, 0.15, 0.12, 2, 0.075, start=0.35), edge_line(3.02, 3.7, 0.15, 0.12, 2, 0.075, start=0.85), 4.22, 0.06, 0.036)


def rod_(a, b, r, stretches, rings_):
    """A long haft: stretches (from, to, material) and gold rings."""
    return [grip(p, q, r * (1.06 if m != "czern" else 1.0), m) for p, q, m in stretches] + [hoop(r * 1.04, y, 0.075) for y in rings_]


def spear2h():
    return join(
        *rod_(-1.5, 2.75, 0.084, ((-1.4, -0.44, "czern"), (-0.44, 1.12, "uchwyt"), (1.12, 2.8, "czern")), (-1.0, -0.44, 1.12, 1.66, 2.2)),
        turned([(0.09, 0.06), (0.125, 0.0), (0.09, -0.08), (0.12, -0.16), (0.075, -0.24), (0, -0.62)], "stal", at=(0, -1.36, 0), sides=6, smooth=False, e=0.6),
        ring(claw(0.18).turn(z=-160).move(0.09, -1.34, 0), 4),
        turned([(0.085, 0), (0.13, 0.05), (0.1, 0.14), (0.14, 0.28), (0.07, 0.42)], "zlotor", at=(0, 2.64, 0), sides=8),
        blade(SPEAR, "stal", bevel=0.55, fuller=0.35, fuller_mat="zbrocze"),
        # three pairs of legs along the neck of the head
        mirror(join(claw(0.34, 0.95).turn(z=-62).move(0.08, 2.78, 0), claw(0.32, 0.95).turn(z=-46).move(0.1, 2.94, 0), claw(0.28, 0.95).turn(z=-30).move(0.12, 3.1, 0))),
        slab(poly([(0, 2.86), (0.1, 3.0), (0.06, 3.2), (0, 3.46), (-0.06, 3.2), (-0.1, 3.0)]), 0.085, "zloto", 0.03), studs([(0, 3.04)], 0.083, 0.045, "czern"),
    )


def staff():
    # two scorpion's arms with open pincers, two claws before and behind them, a black heart between
    y = 2.62
    arm = join(tail(curve([(0.06, y, 0), (0.26, y + 0.04, 0), (0.42, y + 0.22, 0), (0.44, y + 0.4, 0)], 9), (0.1, 0.09), 3),
               pincer(0.86).scale(-1, 1, 1).turn(z=14).move(0.44, y + 0.36, 0), claw(0.22).turn(z=-70).move(0.42, y + 0.14, 0))
    prong = horn([(0.08, y, 0), (0.26, y + 0.12, 0), (0.28, y + 0.36, 0), (0.15, y + 0.62, 0)], 0.07, "szpon", sides=6, n=8, power=0.6, e=pale)
    return join(
        *rod_(-1.8, 2.6, 0.088, ((-1.62, -0.72, "czern"), (-0.72, 0.72, "uchwyt"), (0.72, 2.62, "czern")), (-1.24, -0.72, 0.72, 1.12, 1.52, 1.92, 2.28)),
        foot(0.09, 0.46, 4).move(0, -1.54, 0),
        turned([(0.09, 0), (0.15, 0.05), (0.12, 0.16), (0.17, 0.28), (0.1, 0.36)], "zlotor", at=(0, y - 0.26, 0), sides=8),
        mirror(arm), ring(prong, 2, start=90),
        turned([(0.07, 0), (0.12, 0.16), (0.1, 0.34), (0.13, 0.38), (0.06, 0.46), (0, 0.74)], "zloto", at=(0, y + 0.06, 0), sides=6, smooth=False),
    )


def runestaff():
    # a closed bud: a studded core between barbed fins
    y = 2.6
    fin = path([(0.1, y - 0.02), (0.24, y + 0.12), (0.33, y + 0.32)], [(0.33, y + 0.32), (0.47, y + 0.42)], [(0.47, y + 0.42), (0.36, y + 0.48), (0.35, y + 0.62)], [(0.35, y + 0.62), (0.46, y + 0.76)],
               [(0.46, y + 0.76), (0.32, y + 0.8), (0.27, y + 0.96), (0.32, y + 1.16)], [(0.32, y + 1.16), (0.18, y + 0.98), (0.19, y + 0.72), (0.24, y + 0.46), (0.19, y + 0.24), (0.06, y + 0.12)])
    return join(
        *rod_(-1.8, 2.6, 0.088, ((-1.62, -0.72, "skora"), (-0.72, 0.72, "uchwyt"), (0.72, 2.6, "skora")), (-1.3, -1.0, -0.72, 0.72, 1.06, 1.4, 1.74, 2.08)),
        drum(0.098, 0.4).move(0, -1.56, 0), ring(claw(0.2).turn(z=-150).move(0.13, -1.6, 0), 4),
        turned([(0.09, 0), (0.16, 0.05), (0.12, 0.14), (0.18, 0.26), (0.12, 0.34)], "zlotor", at=(0, y - 0.32, 0), sides=8),
        turned([(0.1, 0), (0.15, 0.06), (0.14, 0.84), (0.17, 0.87), (0.17, 0.95), (0.1, 1.0), (0, 1.03)], "czern", at=(0, y, 0), sides=10),
        *[hoop(0.142, y + q, 0.07, thick=0.022) for q in (0.24, 0.5, 0.76)],
        ring(join(plate(fin, 0.032, "szpon", bevel=0.028), slab(poly([(0.08, y - 0.04), (0.2, y + 0.04), (0.27, y + 0.18), (0.2, y + 0.22), (0.08, y + 0.1)]), 0.05, "zloto", 0.018)), 5, start=0),
        ring(stud(0, y + 0.37, 0.146, 0.032, "blask"), 5, start=126), ring(stud(0, y + 0.63, 0.146, 0.032, "blask"), 5, start=126),
        ring(claw(0.17).turn(z=-50).move(0.09, 2.2, 0), 4),
    )


def holystaff():
    y = 3.16
    sun = join(
        slab(disc(0.33, 24, hole=0.25), 0.05, "zloto", 0.02), slab(unary_union([box(-0.27, -0.028, 0.27, 0.028).buffer(0), *[affinity.rotate(box(-0.27, -0.028, 0.27, 0.028), a, origin=(0, 0)) for a in (45, 90, 135)]]), 0.03, "czern", 0.012),
        plate(star(8, 0.21, 0.11, phase=22.5), 0.07, "zloto", bevel=0.055), both_z(turned([(0.085, 0.0), (0.075, 0.05), (0, 0.11)], "bursztyn", sides=8).turn(x=90).move(0, 0, 0.055)),
        *[claw(0.46, 1.0).turn(z=-14).move(0, 0.29, 0).turn(z=-45 * i) for i in range(8)],
        *[turned([(0.045, 0), (0.05, 0.03), (0, 0.17)], "zloto", sides=5).move(0, 0.31, 0).turn(z=-45 * i - 22.5) for i in range(8)],
        studs([(0.29 * math.cos(math.radians(q)), 0.29 * math.sin(math.radians(q))) for q in range(0, 360, 45)], 0.048, 0.03, "czern"),
    )
    return join(
        *rod_(-1.8, 2.4, 0.086, ((-1.5, -0.72, "luska"), (-0.72, 0.72, "skora"), (0.72, 1.7, "luska"), (1.7, 2.6, "czern")), (-1.12, -0.72, 0.72, 1.2, 1.7, 2.0)),
        foot(0.1, 0.56, 4).move(0, -1.4, 0),
        turned([(0.085, 0), (0.14, 0.05), (0.1, 0.13), (0.15, 0.24), (0.1, 0.36), (0.06, 0.5)], "zlotor", at=(0, 2.34, 0), sides=8),
        # two arms hold the wheel
        join(mirror(horn([(0.07, 2.52, 0), (0.27, 2.62, 0), (0.33, 2.82, 0), (0.24, 2.98, 0)], 0.06, "zloto", sides=6, n=8, power=0.5)), sun.move(0, y, 0)).turn(y=90),
    )


def both_z(m):
    return join(m, m.copy().turn(y=180))


# ------------------------------------------------------------------------------------------------ bows

LIMBS = {
    # stout armoured limbs with a pincer's bar at the end
    "shortbow": [(0, 0.3, 0), (0.13, 0.52, 0), (0.15, 0.88, 0), (-0.02, 1.2, 0), (-0.3, 1.42, 0)],
    # deep recurves whose backs carry a comb of claws
    "bow": [(0, 0.3, 0), (0.05, 0.5, 0), (0.24, 0.78, 0), (0.24, 1.12, 0), (0.02, 1.42, 0), (-0.24, 1.66, 0), (-0.32, 1.86, 0), (-0.24, 2.04, 0)],
    # one long tail each
    "longbow": [(0, 0.3, 0), (0.12, 0.72, 0), (0.14, 1.2, 0), (0.02, 1.7, 0), (-0.22, 2.12, 0), (-0.5, 2.42, 0)],
}


def limb_(k):
    return curve(LIMBS[k], 17)


def on_back(P, t, piece, out=0.0):
    """A piece on a limb: its +Y runs up the limb, +X looks away from the archer."""
    p, d, _ = along(P, t)
    return piece.move(out, 0, 0).turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*p)


def shortbow():
    P = limb_("shortbow")
    e = P[-1]
    sleeve = slab(poly([(-0.1, -0.12), (0.1, -0.12), (0.17, 0.0), (0.11, 0.2), (0.0, 0.12), (-0.1, 0.2)]), 0.095, "zloto", 0.03)
    one = join(
        sweep(P, [0.095, 0.105, 0.125, 0.115, 0.095, 0.075], "czern", sides=8, flat=0.72, up=(0, 0, 1)),
        turned([(0.095, 0), (0.15, 0.04), (0.13, 0.12), (0.1, 0.18)], "zlotor", at=(0, 0.24, 0), sides=8),
        on_back(P, 0.7, sleeve.copy(twin=False).scale(0.9, 1, 0.92)), on_back(P, 0.16, sleeve.copy()),
        on_back(P, 0.2, claw(0.28, 1.1).turn(z=-48), 0.08),
        *[on_back(P, t, studs([(0.0, 0.0)], 0.082, 0.036)) for t in (0.34, 0.46, 0.58)],
        on_back(P, 0.46, plate(poly([(0.05, -0.3), (0.13, -0.16), (0.15, 0.0), (0.13, 0.16), (0.05, 0.3)]), 0.03, "zloto", bevel=0.025), 0.0),
        # the bar: two claws set across the tip
        on_back(P, 0.97, join(hoop(0.085, -0.05, 0.12).scale(1, 1, 0.8), horn([(0, 0.0, 0), (0.18, 0.05, 0), (0.36, -0.02, 0), (0.5, -0.18, 0)], 0.085, "szpon", sides=6, n=7, power=0.6, e=pale),
                              horn([(0, 0.0, 0), (-0.14, 0.05, 0), (-0.28, 0.0, 0), (-0.38, -0.12, 0)], 0.08, "szpon", sides=6, n=7, power=0.6, e=pale),
                              turned([(0.09, -0.04), (0.1, 0.03), (0.06, 0.1), (0, 0.17)], "zloto", sides=6))),
    )
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), strand([(-0.42, -1.4, 0), (-0.42, 1.4, 0)], 0.013, "ciecwa"),
                *[strand([(-0.42, s * 1.4, 0), (e[0] + 0.02, s * e[1], 0)], 0.015, "ciecwa") for s in (1, -1)])


def bow():
    P = limb_("bow")
    e = P[-1]
    one = join(
        sweep(P, [0.09, 0.1, 0.105, 0.09, 0.075, 0.055, 0.04], "czern", sides=8, flat=0.72, up=(0, 0, 1)),
        turned([(0.095, 0), (0.145, 0.05), (0.11, 0.14), (0.085, 0.22)], "zlotor", at=(0, 0.25, 0), sides=8),
        *[on_back(P, t, hoop(r, 0, 0.09).scale(1, 1, 0.78)) for t, r in ((0.2, 0.1), (0.52, 0.085), (0.84, 0.058))],
        # a spine of claws on both bends
        *[on_back(P, t, claw(l * 1.3, 1.05).turn(z=-34), r) for t, l, r in ((0.26, 0.24, 0.06), (0.335, 0.27, 0.06), (0.41, 0.27, 0.06), (0.485, 0.24, 0.055), (0.6, 0.22, 0.04), (0.67, 0.2, 0.04), (0.74, 0.17, 0.035))],
        horn([tuple(P[-3]), tuple(e), (e[0] + 0.1, e[1] + 0.05, 0), (e[0] + 0.22, e[1] - 0.0, 0)], 0.06, "szpon", sides=6, n=8, power=0.5, e=pale),
    )
    x = e[0] - 0.075
    return join(grip(-0.3, 0.3, 0.1, "skora"), mirror(one, "y"), strand([(x, -1.86, 0), (x, 1.86, 0)], 0.012, "ciecwa"))


def longbow():
    P = limb_("longbow")
    e = P[-1]
    one = join(
        turned([(0.09, 0), (0.135, 0.05), (0.1, 0.14), (0.1, 0.2)], "zlotor", at=(0, 0.25, 0), sides=8),
        tail(P, (0.098, 0.05), 11, frm=0.05, to=0.95, flat=0.85, sides=7),
        on_back(P, 0.95, sting(0.3).turn(z=-6)),
        # legs near the grip and at the tip
        on_back(P, 0.12, claw(0.28, 0.9).turn(z=-40), 0.07), on_back(P, 0.88, claw(0.2, 0.9).turn(z=-36), 0.03), on_back(P, 0.8, claw(0.2, 0.9).turn(z=-36), 0.03),
        on_back(P, 0.88, claw(0.17, 0.9, left=True).turn(z=36), -0.03),
    )
    return join(grip(-0.3, 0.3, 0.095), mirror(one, "y"), strand([(-0.5, -2.36, 0), (-0.5, 2.36, 0)], 0.011, "ciecwa"))


# ------------------------------------------------------------------------------------------------ crossbows

def out_z(m, lean):
    """A piece along +Y, its hook to +X, laid on the bow's right half: leaning by `lean` degrees outwards."""
    return m.turn(y=-90).turn(x=lean)


def prod_(out, mat, t, bevel, edge="zloto"):
    return plate(out, t, mat, bevel=bevel, edge=edge, sharp=False, rim=t * 0.4, strips=8).turn(y=-90)


def butt(P, r, mat, flat=0.7):
    return sweep(curve(P, 7), r, mat, sides=10, flat=flat, up=(0, 0, 1))


def crossbow():
    """A hunter's piece: a hide-covered butt, a slim black bow held in two pincers."""
    b = path([(0.92, 0.94), (0.8, 1.14), (0.45, 1.32), (0.0, 1.38)], [(0, 1.38), (-0.45, 1.32), (-0.8, 1.14), (-0.92, 0.94)], [(-0.92, 0.94), (-0.7, 1.0), (-0.4, 1.12), (0.0, 1.17)],
             [(0.0, 1.17), (0.4, 1.12), (0.7, 1.0), (0.92, 0.94)])
    ends = join(pincer(0.4).turn(y=-90).turn(x=122).move(0.06, 1.08, 0.82), claw(0.24).turn(y=-90).turn(x=34).move(0.06, 1.14, 0.72), claw(0.2).turn(y=-90).turn(x=22).move(0.06, 1.24, 0.54),
                slab(box(-0.06, -0.11, 0.06, 0.11), 0.07, "zloto", 0.02).turn(x=62).move(0.06, 1.12, 0.66))
    return join(
        butt([(-0.27, -0.66, 0), (-0.2, -0.48, 0), (-0.09, -0.3, 0), (-0.03, -0.14, 0)], [0.2, 0.2, 0.175, 0.145, 0.12, 0.108], "luska"),
        sweep(line((-0.03, -0.16, 0), (-0.03, 0.3, 0), 3), 0.105, "uchwyt", sides=10),
        slab(poly([(0.09, 0.24), (0.09, 1.3), (-0.1, 1.24), (-0.15, 0.9), (-0.16, 0.42), (-0.12, 0.24)]), 0.105, "czern", 0.03),
        slab(poly([(0.1, 0.24), (0.1, 0.38), (-0.17, 0.4), (-0.14, 0.24)]), 0.12, "zloto", 0.025), slab(poly([(0.02, 0.5), (0.06, 0.6), (0.02, 0.86), (-0.11, 0.82), (-0.12, 0.54)]), 0.115, "zlotor", 0.015),
        studs([(-0.045, 0.68)], 0.113, 0.045, "czern"),
        # the butt: a gold shoe with a tongue on either side
        fit(turned([(0.9, -0.03), (1.08, 0), (1.06, 0.07), (0.98, 0.1)], "zloto", sides=10), 0.2).scale(0.21, 1, 0.155).turn(z=-18).move(-0.27, -0.68, 0),
        plate(disc(0.205, 10), 0.015, "ryta", bevel=0.0).scale(1, 0.74, 1).turn(x=90).turn(z=-18).move(-0.275, -0.705, 0),
        slab(box(0.08, 0.3, 0.135, 1.44), 0.045, "zloto", 0.012), plate(box(0.13, 0.34, 0.15, 1.42), 0.018, "czern", bevel=0),
        slab(poly([(0.12, 1.12), (0.18, 1.3), (0.12, 1.44), (-0.06, 1.5), (-0.14, 1.34), (-0.1, 1.08)]), 0.13, "zloto", 0.035), studs([(0.0, 1.3)], 0.128, 0.05, "czern"),
        prod_(b, "ryta", 0.045, 0.02).move(0.06, 0, 0), mirror(ends, "z"),
        strand([(0.13, 0.98, 0.9), (0.155, 0.56, 0.0), (0.13, 0.98, -0.9)], 0.014, "ciecwa"),
        turned([(0.018, 0), (0.018, 0.84), (0.045, 0.87), (0, 1.04)], "stal", at=(0.17, 0.58, 0), sides=5),
        sweep(curve([(-0.12, 0.46, 0), (-0.28, 0.4, 0), (-0.3, 0.24, 0), (-0.13, 0.18, 0)], 9), 0.024, "zloto", sides=5),
        claw(0.15, 0.9, "czern").turn(z=170).move(-0.13, 0.38, 0),
    )


def heavycrossbow():
    """A siege piece: a long armoured stock, a windlass with a spoked wheel, a double bow with a comb of claws."""
    b = path([(1.12, 1.1), (1.04, 1.38), (0.7, 1.58), (0.36, 1.62), (0.0, 1.58)], [(0, 1.58), (-0.36, 1.62), (-0.7, 1.58), (-1.04, 1.38), (-1.12, 1.1)],
             [(-1.12, 1.1), (-0.86, 1.24), (-0.62, 1.34), (-0.36, 1.36), (0.0, 1.3)], [(0.0, 1.3), (0.36, 1.36), (0.62, 1.34), (0.86, 1.24), (1.12, 1.1)])
    comb = join(*[out_z(claw(l, 1.05), a).move(0.05, y, z) for z, y, l, a in ((0.34, 1.58, 0.24, 14), (0.5, 1.58, 0.25, 22), (0.66, 1.54, 0.26, 32), (0.82, 1.46, 0.26, 44), (0.96, 1.36, 0.26, 58), (1.06, 1.22, 0.26, 76))],
                horn([(0.05, 1.24, 0.96), (0.05, 1.08, 1.12), (0.05, 0.92, 1.16), (0.05, 0.78, 1.1)], 0.085, "szpon", sides=6, n=7, flat=0.8, power=0.6, e=pale),
                slab(box(-0.065, -0.14, 0.065, 0.14), 0.075, "zloto", 0.02).turn(x=68).move(0.05, 1.46, 0.6))
    wheel = join(torus(0.17, 0.026, "zloto", axis="z", n=12, sides=5), *[sweep(line((0, 0.0, 0), (0, 0.29, 0), 2), 0.02, "zloto", sides=5).turn(z=60 * i) for i in range(6)],
                 *[ball(0.036, "zloto", at=(0, 0.29, 0), sides=6, rings=4).turn(z=60 * i) for i in range(6)], turned([(0.06, -0.03), (0.06, 0.03), (0, 0.07)], "czern", axis=(0, 0, 1), sides=6))
    return join(
        butt([(-0.33, -0.76, 0), (-0.26, -0.56, 0), (-0.11, -0.34, 0), (-0.03, -0.16, 0)], [0.225, 0.225, 0.2, 0.165, 0.135, 0.115], "luska", 0.68),
        sweep(line((-0.03, -0.18, 0), (-0.03, 0.3, 0), 3), 0.108, "uchwyt", sides=10),
        slab(poly([(0.11, 0.24), (0.11, 1.62), (-0.1, 1.56), (-0.17, 1.2), (-0.2, 0.44), (-0.14, 0.24)]), 0.125, "czern", 0.035),
        slab(poly([(0.12, 0.26), (0.12, 0.42), (-0.21, 0.44), (-0.17, 0.26)]), 0.145, "zloto", 0.03), slab(poly([(0.12, 0.9), (0.12, 1.02), (-0.2, 1.04), (-0.2, 0.92)]), 0.145, "zloto", 0.03),
        *[slab(poly([(0.05, 1.08 + 0.1 * i), (0.05, 1.2 + 0.1 * i), (-0.15, 1.16 + 0.1 * i), (-0.17, 1.04 + 0.1 * i)]), 0.14 - 0.006 * i, "ryta", 0.018) for i in range(2)],
        fit(turned([(0.9, -0.04), (1.08, 0), (1.06, 0.09), (0.98, 0.12)], "zloto", sides=10), 0.2).scale(0.235, 1, 0.17).turn(z=-18).move(-0.33, -0.78, 0),
        plate(disc(0.23, 10), 0.015, "ryta", bevel=0.0).scale(1, 0.74, 1).turn(x=90).turn(z=-18).move(-0.335, -0.82, 0),
        hoop(0.15, 0, 0.09).scale(1, 1, 0.75).turn(z=-26).move(-0.09, -0.3, 0),
        # the windlass
        turned([(0.12, -0.2), (0.15, -0.17), (0.1, -0.13), (0.1, 0.13), (0.15, 0.17), (0.12, 0.2)], "zlotor", axis=(0, 0, 1), at=(0.06, 0.68, 0), sides=10),
        sweep(line((0.06, 0.68, -0.3), (0.06, 0.68, 0.3), 2), 0.045, "czern", sides=6), wheel.move(0.06, 0.68, 0.3), wheel.copy().scale(1, 1, -1),
        *[turned([(0.105, -0.03), (0.125, 0), (0.105, 0.03)], "ciecwa", axis=(0, 0, 1), at=(0.06, 0.68, z), sides=8) for z in (-0.06, 0.0, 0.06)],
        slab(box(0.1, 0.9, 0.16, 1.8), 0.05, "zloto", 0.014), plate(box(0.155, 0.94, 0.175, 1.78), 0.02, "czern", bevel=0),
        slab(poly([(0.14, 1.32), (0.22, 1.52), (0.14, 1.7), (-0.08, 1.78), (-0.17, 1.6), (-0.12, 1.28)]), 0.155, "zloto", 0.045), studs([(0.0, 1.52)], 0.153, 0.065, "czern"),
        prod_(b, "ryta", 0.055, 0.025).move(0.05, 0, 0), mirror(comb, "z"),
        strand([(0.13, 1.1, 1.1), (0.18, 0.92, 0.0), (0.13, 1.1, -1.1)], 0.018, "ciecwa"),
        turned([(0.022, 0), (0.022, 0.92), (0.055, 0.95), (0, 1.15)], "stal", at=(0.195, 0.92, 0), sides=5),
        sweep(curve([(-0.17, 0.52, 0), (-0.36, 0.44, 0), (-0.38, 0.26, 0), (-0.14, 0.18, 0)], 9), 0.028, "zloto", sides=5),
        claw(0.17, 0.9, "czern").turn(z=170).move(-0.17, 0.42, 0),
    )


# ------------------------------------------------------------------------------------------------ the other hand

SW, SY0, SY1 = 0.62, -0.94, 0.7


def shield():
    """A tower shield folded down the middle: two walls of hard scales in riveted frames, a row of claws on top."""
    a = 22
    deep = math.tan(math.radians(a)) * SW
    prism = plate(poly([(-SW, -0.05), (SW, -0.05), (SW, 0.0), (0, deep), (-SW, 0.0)]), (SY1 - SY0) / 2, "czern", bevel=0).turn(x=90).move(0, (SY0 + SY1) / 2, 0)
    peak = lambda V: np.stack([V[:, 0], V[:, 1] + np.where(V[:, 1] > 0.6, 0.12, np.where(V[:, 1] < -0.8, -0.1, 0)) * np.maximum(0, 1 - np.abs(V[:, 0]) / SW), V[:, 2]], 1)
    w = SW / math.cos(math.radians(a))
    wall = poly([(0.0, SY0 - 0.1), (w, SY0), (w, SY1), (0.0, SY1 + 0.12)])
    hole = poly([(0.09, SY0 + 0.05), (w - 0.1, SY0 + 0.12), (w - 0.1, SY1 - 0.12), (0.09, SY1 - 0.03)])
    half = join(
        slab(wall.difference(hole), 0.05, "ryta", 0.022, back=False), shingles(hole.buffer(0.03), 0.085, 0.27, 0.022),
        # gold: corners, and a belt over the scales
        slab(poly([(w + 0.03, SY1 + 0.03), (w + 0.03, SY1 - 0.24), (w - 0.1, SY1 - 0.16), (w - 0.24, SY1 - 0.1), (w - 0.27, SY1 + 0.07)]), 0.066, "zloto", 0.022, back=False),
        slab(poly([(w + 0.03, SY0 - 0.03), (w + 0.03, SY0 + 0.24), (w - 0.1, SY0 + 0.16), (w - 0.24, SY0 + 0.1), (w - 0.27, SY0 - 0.08)]), 0.066, "zloto", 0.022, back=False),
        slab(poly([(0.05, -0.62), (w + 0.01, -0.55), (w + 0.01, -0.45), (0.05, -0.52)]), 0.06, "ryta", 0.018, back=False),
        *[stud(w - 0.05, q, 0.05, 0.032) for q in (-0.5, -0.24, 0.02, 0.28, 0.52)], stud(w - 0.08, SY1 - 0.06, 0.064, 0.04, "czern"), stud(w - 0.08, SY0 + 0.06, 0.064, 0.04, "czern"),
        *[stud(0.3, q, 0.058, 0.032) for q in (-0.54,)],
        # the crest: claws leaning outwards
        *[claw(l, 1.15).turn(z=-g).move(x, SY1 + 0.1 - 0.16 * x, 0.0) for x, l, g in ((0.13, 0.42, 2), (0.31, 0.38, 10), (0.48, 0.34, 20), (0.63, 0.28, 34))],
        claw(0.2, 1.0).turn(z=-100).move(w, 0.62, 0.0),
    ).turn(y=a).move(0, 0, deep)
    spine = [slab(poly([(-0.075, SY0 - 0.12), (0.075, SY0 - 0.12), (0.075, SY1 + 0.1), (-0.075, SY1 + 0.1)]), 0.035, "zloto", 0.02, back=False).move(0, 0, deep + 0.012)]
    # the ridge is a tail: rings down the fold, its sting at the top
    m = join(prism.warp(peak), mirror(half), *spine, tail(line((0, SY0 - 0.02, deep + 0.03), (0, SY1 - 0.1, deep + 0.03), 3), (0.095, 0.075), 9, flat=0.6, sides=8),
             slab(poly([(0, SY1 + 0.26), (0.12, SY1 + 0.02), (0, SY1 - 0.24), (-0.12, SY1 + 0.02)]), 0.075, "zloto", 0.035).move(0, 0, deep + 0.03), stud(0, SY1 + 0.01, deep + 0.1, 0.05, "czern"),
             slab(poly([(0, SY0 + 0.2), (0.13, SY0 - 0.02), (0, SY0 - 0.22), (-0.13, SY0 - 0.02)]), 0.075, "zloto", 0.035).move(0, 0, deep + 0.03), stud(0, SY0 - 0.02, deep + 0.1, 0.05, "czern"),
             claw(0.44, 1.1).move(0, SY1 + 0.1, deep - 0.05).turn(y=0))
    m.V[:, 2] = np.maximum(m.V[:, 2], -0.06)
    return m.turn(y=90)


SEC = [(0.76, 0), (0.7, 0.5), (0.4, 0.94), (-0.4, 0.94), (-0.7, 0.5), (-0.76, 0), (-0.7, -0.5), (-0.4, -0.94), (0.4, -0.94), (0.7, -0.5)]


def quiver():
    """The scorpion's own tail as a quiver: three overlapping rings below, red leather in straps above, a black collar with claws."""
    lame = lambda r0, r1, h, mat="zbrocze": turned([(r0 * 0.9, 0), (r0, 0.03), (r1, h)], mat, section=SEC, smooth=False)
    rim = lambda r, h=0.05: turned([(r * 0.94, 0), (r + 0.03, 0.006), (r + 0.03, h - 0.006), (r * 0.9, h)], "zloto", section=SEC, smooth=False, e=0.75)
    face = lambda m: join(m, m.copy().turn(y=180))  # on both broad faces
    # broad faces look at +-X: pieces are built looking at +Z and turned
    V_ = slab(poly([(-0.3, 0.66), (0.3, 0.66), (0.3, 0.44), (0.12, 0.32), (0, 0.12), (-0.12, 0.32), (-0.3, 0.44)]), 0.05, "czern", 0.02, back=False, rim=0.03)
    Vg = slab(poly([(-0.3, 0.44), (-0.12, 0.32), (0, 0.12), (0.12, 0.32), (0.3, 0.44), (0.3, 0.37), (0.14, 0.24), (0, 0.02), (-0.14, 0.24), (-0.3, 0.37)]), 0.066, "zloto", 0.018, back=False)
    straps = unary_union([tooth([(-0.26, 0.24), (0.24, -0.3)], 0.075), tooth([(0.26, 0.24), (-0.24, -0.3)], 0.075)])
    front = join(V_, Vg, slab(straps, 0.034, "czern", 0.014, back=False), slab(poly([(0, 0.12), (0.09, -0.02), (0, -0.16), (-0.09, -0.02)]), 0.06, "zloto", 0.03, back=False), stud(0, -0.02, 0.058, 0.035, "czern"),
                 slab(poly([(0, 0.6), (0.075, 0.5), (0.045, 0.36), (0, 0.29), (-0.045, 0.36), (-0.075, 0.5)]), 0.075, "zlotor", 0.02, back=False),
                 *[stud(x, 0.55, 0.048, 0.028) for x in (-0.2, 0.2)], *[stud(x, y, 0.03, 0.026) for x in (-0.2, 0.2) for y in (0.14, -0.23)])
    front = front.turn(y=90).move(0.215, 0, 0).warp(lambda V: np.stack([V[:, 0] + 0.02 * V[:, 1] - 0.05 * np.abs(V[:, 2]), V[:, 1], V[:, 2]], 1))
    arrow = join(sweep(line((0, 0.3, 0), (0, 1.0, 0), 2), 0.02, "drzewce", sides=4), ring(plate(poly([(0.0, 0.68), (0.09, 0.76), (0.095, 1.02), (0.0, 0.98)]), 0.008, "piora", bevel=0), 3),
                 turned([(0.02, 0.98), (0.045, 1.05), (0.03, 1.1), (0, 1.3)], "zloto", sides=4, smooth=False, e=0.5))
    spots = ((0.02, 0.0, 0.1), (0.07, 0.13, 0.0), (-0.07, 0.14, 0.05), (0.08, -0.13, 0.04), (-0.07, -0.12, -0.02), (0.0, 0.24, -0.04), (0.01, -0.24, 0.02))
    strap = curve([(0, 0.4, -0.3), (0, 0.3, -0.48), (0, -0.1, -0.56), (0, -0.55, -0.48), (0, -0.76, -0.28)], 11)
    return join(
        # the leather body and the rings
        turned([(0.24, -0.5), (0.292, 0.12), (0.31, 0.6)], "hebel", section=SEC, smooth=False),
        lame(0.285, 0.262, 0.3).move(0, -0.6, 0), rim(0.29).move(0, -0.33, 0), lame(0.262, 0.242, 0.3).move(0, -0.86, 0), rim(0.268).move(0, -0.6, 0),
        lame(0.24, 0.222, 0.3).move(0, -1.1, 0), rim(0.246).move(0, -0.86, 0),
        turned([(0.12, -0.12), (0.2, -0.05), (0.245, 0.03), (0.24, 0.1)], "zloto", at=(0, -1.12, 0), section=SEC, smooth=False),
        mirror(claw(0.2, 1.1).turn(z=-150).turn(y=-90).move(0, -0.5, 0.26), "z"), mirror(claw(0.18, 1.1).turn(z=-150).turn(y=-90).move(0, -0.77, 0.235), "z"),
        sting(0.24, left=False).turn(z=180).turn(y=90).move(0, -1.18, 0),
        # the collar
        turned([(0.3, 0), (0.335, 0.02), (0.35, 0.2), (0.31, 0.21), (0.29, 0.14)], "ryta", at=(0, 0.47, 0), section=SEC, smooth=False), rim(0.345, 0.055).move(0, 0.64, 0), rim(0.325, 0.045).move(0, 0.45, 0),
        turned([(0.3, 0), (0, 0.002)], "czern", at=(0, 0.6, 0), section=SEC),
        mirror(join(claw(0.32, 1.15).turn(z=-30).turn(y=-90).move(0, 0.6, 0.3), claw(0.22, 1.1).turn(z=-58).turn(y=-90).move(0, 0.48, 0.3)), "z"),
        face(front), *[join(slab(box(-0.055, -0.27, 0.055, 0.45), 0.03, "czern", 0.012, back=False), *[stud(0, q, 0.028, 0.026) for q in (-0.16, 0.08, 0.32)]).turn(x=3).move(0, 0, 0.283)],
        copies(arrow, [lambda c, p=p: c.turn(y=40 * p[1] * 9).turn(x=p[1] * 22, z=-p[0] * 40).move(p[0], p[2] - 0.02, p[1]) for p in spots]),
        # the carrying strap of hide on one flank
        sweep(strap, 0.075, "luska", sides=6, flat=0.35, up=(0, 0.3, -1)), *[slab(box(-0.1, -0.05, 0.1, 0.05), 0.05, "zloto", 0.02).move(0, y, z) for y, z in ((0.4, -0.33), (-0.74, -0.27))],
    )


def tome():
    W, H, D = 0.41, 0.53, 0.14
    board_ = plate(box(-W, -H, W, H), 0.034, "kamien", bevel=0.016, sharp=False, rim=0.02)
    corner = slab(poly([(W + 0.014, H + 0.014), (W - 0.26, H + 0.014), (W - 0.21, H - 0.05), (W - 0.05, H - 0.21), (W + 0.014, H - 0.26)]), 0.024, "zloto", 0.014)
    # the sign of the scorpion: its tail a spear, its pincers a broken ring
    ringp = disc(0.215, 26, hole=0.17).difference(unary_union([box(-0.05, -1, 0.05, 1), box(-1, -0.03, -0.14, 0.03).buffer(0), box(0.14, -0.03, 1, 0.03)]))
    spear = poly([(0, 0.36), (0.075, 0.2), (0.03, 0.17), (0.03, 0.02), (0.07, -0.04), (0.03, -0.12), (0.022, -0.24), (0, -0.34), (-0.022, -0.24), (-0.03, -0.12), (-0.07, -0.04), (-0.03, 0.02), (-0.03, 0.17), (-0.075, 0.2)])
    hook = path([(0.03, -0.17), (0.09, -0.14), (0.12, -0.07), (0.12, 0.06)], [(0.12, 0.06), (0.155, 0.0), (0.15, -0.12), (0.1, -0.19), (0.03, -0.22)])
    lines = unary_union([tooth([(0.0, H - 0.07), (0.1, H - 0.07), (0.17, H - 0.15)], 0.014), tooth([(W - 0.07, 0.06), (W - 0.07, 0.2), (W - 0.15, 0.28)], 0.014)])
    face = join(
        mirror(mirror(corner, "x"), "y"), *[stud(x * (W - 0.09), y * (H - 0.09), 0.022, 0.028, "czern") for x in (1, -1) for y in (1, -1)],
        slab(ringp, 0.024, "zloto", 0.012, back=False), plate(spear, 0.042, "zloto", bevel=0.022, back=False), mirror(plate(hook, 0.03, "zloto", bevel=0.016, back=False)),
        stud(0, -0.04, 0.036, 0.032, "blask"), mirror(plate(lines, 0.007, "zloto", bevel=0, back=False)), mirror(plate(lines, 0.007, "zloto", bevel=0, back=False).scale(1, -1, 1)),
        *[plate(poly([(0, 0.045), (0.03, 0), (0, -0.045), (-0.03, 0)]), 0.02, "zloto", bevel=0.02, back=False).move(x, y, 0) for x, y in ((0, H - 0.09), (0, -H + 0.09), (-0.28, 0))],
    )
    clasp = join(slab(box(W - 0.13, -0.12, W + 0.05, 0.12), 0.026, "zloto", 0.014), slab(poly([(0.0, 0.085), (0.07, 0.0), (0.0, -0.085), (-0.07, 0.0)]), 0.044, "zloto", 0.02).move(W - 0.04, 0, 0), stud(W - 0.04, 0, 0.042, 0.03, "blask"))
    return join(
        copies(board_, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]),
        plate(box(-W + 0.03, -H + 0.035, W - 0.045, H - 0.035), D - 0.03, "kartki", bevel=0),
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.028, "uchwyt", sides=12),
        copies(turned([(D + 0.02, -0.05), (D + 0.052, -0.035), (D + 0.052, 0.035), (D + 0.02, 0.05)], "zloto", sides=12, e=0.8), [dict(move=(-W, y, 0)) for y in (-0.47, -0.17, 0.17, 0.47)]),
        # the hinge of red leather
        *[slab(box(-W + 0.1, -H, -W + 0.17, H), 0.012, "hebel", 0.006).move(0, 0, s * (D + 0.034)) for s in (1, -1)],
        face.move(0, 0, D + 0.034), face.copy().turn(y=180),
        slab(box(W - 0.03, -0.085, W + 0.05, 0.085), D + 0.045, "czern", 0.02),
        clasp.move(0, 0, D + 0.05), clasp.copy().scale(1, 1, -1),
        # two thorns stand on the spine
        *[claw(0.13, 1.1, left=True).turn(z=a).move(-W - 0.12, y, 0) for y, a in ((0.32, 62), (0.0, 80), (-0.32, 98))],
    )


def orb():
    c, R = (0, 0.1, 0), 0.25
    arm = []
    for a in (22, 70, 125, 175, 230, 278):  # claws close round the amber, every one on its own joint
        arm.append(join(horn([(0.27, -0.14, 0), (0.36, 0.04, 0), (0.335, 0.24, 0), (0.17, 0.42 if a in (22, 125, 175, 278) else 0.35, 0)], 0.055, "szpon", sides=6, n=8, power=0.55, e=pale),
                        claw(0.13, 1.0).turn(z=-48).move(0.345, 0.05, 0)).turn(y=a + 30))
    foot_ = join(slab(poly([(-0.09, -0.42), (0.09, -0.42), (0.085, -0.31), (0.05, -0.27), (-0.05, -0.27), (-0.085, -0.31)]), 0.085, "kamien", 0.025),
                 plate(poly([(0, 0.055), (0.04, 0), (0, -0.055), (-0.04, 0)]), 0.02, "zloto", bevel=0.025, back=False).move(0, -0.35, 0.084), slab(box(-0.045, -0.3, 0.045, -0.14), 0.03, "zloto", 0.014).turn(x=-12).move(0, 0.0, -0.09)).move(0, 0, 0.345)
    skirt = []
    for row, (r, y, n) in enumerate(((0.335, -0.3, 16), (0.31, -0.215, 16))):
        for i in range(n):
            skirt.append(_shingle(0.066, 0.17, 0.014, "plytka").turn(x=-10).move(0, y, r).turn(y=360 / n * (i + 0.5 * row)))
    emblem = slab(poly([(0, 0.11), (0.06, 0.04), (0.055, -0.05), (0, -0.12), (-0.055, -0.05), (-0.06, 0.04)]), 0.022, "zloto", 0.016)
    m = join(
        turned([(0, -0.41), (0.37, -0.41), (0.36, -0.38), (0.32, -0.2), (0.3, -0.14)], "czern", sides=16),
        turned([(0.3, -0.185), (0.365, -0.175), (0.365, -0.085), (0.3, -0.07), (0.2, -0.06)], "ryta", sides=16, e=0.8),
        torus(0.36, 0.016, "zloto", at=(0, -0.178, 0), n=16, sides=4), torus(0.355, 0.016, "zloto", at=(0, -0.08, 0), n=16, sides=4),
        ball(R, "bursztyn", at=c, sides=18, rings=12), *skirt, *arm, ring(foot_, 4, start=90),
        *[stud(0, -0.13, 0.363, 0.022).turn(y=45 * i + 22.5) for i in range(8)],
        ring(emblem.move(0, -0.13, 0.37), 4, start=90), *[stud(0, -0.13, 0.39, 0.024, "blask").turn(y=90 * i) for i in range(4)],
    )
    return m.scale(0.88)


def relic():
    """A chest of black iron walled with scales; at both ends claws rise over its lid."""
    X, Z, y0, y1 = 0.27, 0.42, -0.46, -0.02
    lid = [(-X, 0), (-X, 0.08), (-X * 0.72, 0.19), (0, 0.235), (X * 0.72, 0.19), (X, 0.08), (X, 0)]
    vault = lambda k, t, mat, b, z=0.0: slab(poly([(x * k, y * k) for x, y in lid]), t, mat, b).move(0, y1 + 0.015, z)
    yk, h = (y0 + y1) / 2, (y1 - y0) / 2

    def wall(w):
        return shingles(box(-w, -h + 0.03, w, h - 0.03), 0.052, 0.15, 0.012)
    post = join(slab(box(-0.045, y0, 0.045, y1), 0.045, "ryta", 0.014), slab(poly([(-0.085, y0 - 0.06), (0.085, y0 - 0.06), (0.075, y0 + 0.06), (-0.075, y0 + 0.06)]), 0.08, "zloto", 0.022),
                slab(box(-0.065, y1 - 0.07, 0.065, y1 + 0.03), 0.065, "zloto", 0.02))
    lock = join(slab(poly([(0, 0.17), (0.055, 0.1), (0.11, 0.08), (0.1, -0.1), (0.05, -0.14), (0, -0.2), (-0.05, -0.14), (-0.1, -0.1), (-0.11, 0.08), (-0.055, 0.1)]), 0.03, "zloto", 0.018),
                plate(unary_union([disc(0.03, 8), box(-0.013, -0.075, 0.013, 0)]), 0.036, "czern", bevel=0), *[stud(x, y, 0.028, 0.018, "czern") for x in (-0.07, 0.07) for y in (-0.07, 0.05)])
    # a bunch of claws at an end: they bend inwards over the lid
    bunch = []
    for x, l, lean in ((0.23, 0.2, 0.05), (0.06, 0.37, 0.0), (-0.13, 0.27, -0.03)):
        a = v3(x, y1 + 0.05 + (0.1 if abs(x) < 0.2 else 0), Z - 0.01)
        bunch += [horn([tuple(a), (x * 1.3, a[1] + 0.13, Z + 0.075), (x * 1.3 + lean, a[1] + 0.13 + l * 0.62, Z + 0.04), (x + lean * 1.6, a[1] + 0.12 + l, Z - 0.1 - 0.35 * l)], 0.07, "szpon", sides=6, n=8, power=0.6, e=pale),
                  turned([(0.055, -0.05), (0.08, 0.0), (0.066, 0.06), (0.05, 0.07)], "zloto", axis=(x * 0.4, 0.13, 0.085), at=tuple(a), sides=7, e=0.8)]
    bunch = join(*bunch)
    return join(
        slab(box(-X + 0.01, y0, X - 0.01, y1), Z - 0.01, "czern", 0.01),
        copies(wall(Z - 0.07), [lambda c: c.turn(y=90).move(X - 0.008, yk, 0), lambda c: c.turn(y=-90).move(-X + 0.008, yk, 0)]),
        copies(wall(X - 0.06), [lambda c: c.move(0, yk, Z - 0.008), lambda c: c.turn(y=180).move(0, yk, -Z + 0.008)]),
        *[slab(box(-X - 0.02, a, X + 0.02, b), Z + 0.02, "ryta", 0.012) for a, b in ((y0 - 0.02, y0 + 0.05), (y1 - 0.05, y1 + 0.02))],
        copies(post, [dict(move=(x * X, 0, z * Z)) for x in (1, -1) for z in (1, -1)]),
        *[slab(box(-0.03, y0, 0.03, y1), 0.018, "ryta", 0.01).turn(y=90).move(X + 0.006, 0, z) for z in (-0.14, 0.14)],
        vault(0.98, Z - 0.01, "ryta", 0.03), copies(vault(1.07, 0.035, "czern", 0.012), [dict(move=(0, 0, z)) for z in (0.17, -0.17)]), copies(vault(1.09, 0.05, "zloto", 0.016), [dict(move=(0, 0, z)) for z in (Z - 0.03, -Z + 0.03)]),
        mirror(bunch, "z"),
        lock.turn(y=90).move(X + 0.05, y1 - 0.06, 0), slab(box(-0.05, -0.1, 0.05, 0.1), 0.02, "zloto", 0.012).turn(x=-32).turn(y=90).move(X * 0.93, y1 + 0.15, 0),
        slab(poly([(0, 0.075), (0.06, 0.02), (0.05, -0.05), (0, -0.09), (-0.05, -0.05), (-0.06, 0.02)]), 0.024, "zloto", 0.014).turn(y=90).move(X + 0.03, y0 + 0.04, 0),
        *[stud(0, y1 - 0.015, 0, 0.02).move(0, 0, X + 0.018).turn(y=90).move(0, 0, z) for z in (-0.3, -0.2, 0.2, 0.3)],
    )


# ------------------------------------------------------------------------------------------------ rarity

def spur_():
    """A sting on its bulb."""
    return sweep(curve([(0, 0, 0), (-0.09, 0.24, 0), (-0.13, 0.5, 0), (0.02, 0.8, 0), (0.42, 1.0, 0)], 7), [0.075, 0.17, 0.15, 0.09, 0.075, 0.045, 0], "szpon", sides=5, flat=0.8, up=(0, 0, 1),
                 caps=(False, False), e=pale)


def noble_():
    """The golden sting with the last ring of the tail under it."""
    link = turned([(0.09, -0.04), (0.155, 0.14), (0.07, 0.25)], "czern", sides=5, e=0.6).turn(z=14)
    st = sweep(curve([(-0.06, 0.2, 0), (-0.15, 0.42, 0), (-0.12, 0.66, 0), (0.42, 1.0, 0)], 5), [0.06, 0.14, 0.105, 0.06, 0], "zadlo", sides=4, flat=0.85, up=(0, 0, 1), caps=(False, False), phase=45,
               e=lambda t: 0.9 - 0.7 * t)
    return join(link, st)


MOTIF = dict(spur=spur_, noble=noble_, trim="zloto", gem="bursztyn", glow="blask", cloth="tkanina")
SPOTS = {
    "sword1h": dict(blade=[(0.72, -0.18, 0.18, 0.06), (1.9, -0.18, 0.18, 0.05), (2.62, -0.17, 0.17, 0.042), (3.08, 0, 0, 0.01)], guard=0.48, r=0.092, neck=0.34, guard_t=0.1),
    "saber1h": dict(blade=saber_stations(), guard=0.5, r=0.1, neck=0.33, guard_t=0.11),
    "sword2h": dict(blade=[(1.4, -0.21, 0.21, 0.07), (2.8, -0.2, 0.2, 0.054), (3.8, -0.17, 0.17, 0.042), (4.28, 0, 0, 0.01)], guard=1.1, r=0.095, neck=0.92, guard_t=0.11),
    "axe1h": dict(socket=1.2, r=0.1, cheek=0.15), "mace1h": dict(socket=0.82, r=0.1), "flail1h": dict(socket=0.86, r=0.1, centre=FLAIL, R=0.4),
    "scepter": dict(socket=0.86, r=0.088), "wand": dict(socket=0.8, r=0.06, hands=0.42), "axe2h": dict(socket=2.32, r=0.1, hands=1.24, cheek=0.17),
    "hammer2h": dict(socket=2.54, r=0.095, hands=1.24, cheek=0.33), "spear2h": dict(socket=2.66, r=0.085, hands=1.12), "staff": dict(socket=2.38, r=0.09, hands=0.72),
    "runestaff": dict(socket=2.3, r=0.09, hands=0.72), "holystaff": dict(socket=2.36, r=0.088, hands=0.72, wings=90),
    "shortbow": dict(limb=limb_("shortbow"), r=0.1, string=(-0.42, 1.4)), "bow": dict(limb=limb_("bow"), r=0.09, string=(-0.315, 1.86)),
    "longbow": dict(limb=limb_("longbow"), r=0.095, string=(-0.5, 2.36)),
    "crossbow": dict(front=1.48, tip=(0.06, 1.02, 0.9), top=0.17, butt=0.145), "heavycrossbow": dict(front=1.78, tip=(0.05, 1.2, 1.05), top=0.2, butt=0.16),
    "shield": dict(outline=[(-SW, SY0), (SW, SY0), (SW, SY1), (0, SY1 + 0.12), (-SW, SY1), (0, SY0 - 0.1)], middle=(0.0, -0.05)),
    "quiver": dict(rim=0.55), "orb": dict(rim=-0.115), "relic": dict(rim=-0.05, sink=0.99),
}
