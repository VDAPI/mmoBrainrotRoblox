"""Tier 35, the cultists of Duskwood: blackened bronze-steel in thorny tracery, windows of iridescent snake skin, violet crystals, torn purple
cloth. Spur of the ornaments: a sickle-shaped ritual blade."""
import math

from geo import *
from mats import *

TIER = 35
MATS = {
    "stal": metal("#78727a", lo="#1f1c22", wear="#c6bfca", edge="#cdc6d6", hammer=0.3, engrave=0.15, scale=0.5, rough=0.36),
    "ryta": metal("#4b4444", lo="#0f0c10", wear="#a3968c", engrave=0.9, scale=0.42, hammer=0.2, rough=0.42),
    "okucie": metal("#52473e", lo="#110d0c", wear="#b5a187", engrave=0.4, scale=0.45, hammer=0.4, rough=0.42),
    "tarcza": metal("#6f655d", lo="#221c1a", wear="#b9aa98", engrave=0.6, scale=0.55, hammer=0.4, rough=0.42),
    "czern": metal("#2c272c", lo="#0a080b", wear="#7d7278", engrave=0.3, scale=0.5, rough=0.45),
    "zloto": metal("#a9803a", lo="#3d270e", wear="#f2d48c", engrave=0.25, scale=0.45, hammer=0.4, rough=0.3),
    "fiolet": metal("#3d1f70", lo="#120526", wear="#b487f0", edge="#c89cff", engrave=0.2, scale=0.5, rough=0.24),
    "luska": scales("#27505f", lo="#100a1c", wear="#7a55c4", size=0.115, metallic=0.35, rough=0.32),
    "luskaf": scales("#4a2f7c", lo="#0f081b", wear="#4f9aa2", size=0.115, metallic=0.35, rough=0.32),
    "waz": scales("#33284a", lo="#0a0711", wear="#6a94a8", size=0.1, metallic=0.3, rough=0.36),
    "wazf": scales("#3f2a62", lo="#0c0716", wear="#8d6ad0", size=0.1, metallic=0.3, rough=0.34),
    "skora": leather("#33231f", lo="#110b0b", wear="#6b5044", wrap=0.1),
    "hebel": leather("#4a352a", lo="#1a100e", wear="#86684e", grain=0.18),
    "drzewce": wood("#3a271d", lo="#120b09", wear="#7a5a40"),
    "kiel": bone("#a08562", lo="#3b281d", wear="#e8d3a6", cracks=0.3),
    "opal": gem("#2a5c60", lo="#4c2792", core="#8d86cc", veins=0.2, scale=0.8, rough=0.1),
    "krysztal": gem("#6a1fe0", lo="#26075c", core="#b87aff", veins=0.35, scale=0.6),
    "blask": gem("#7a26ee", lo="#3a0b8a", core="#cf9dff", veins=0.6, scale=0.8),
    "kula": gem("#5817c2", lo="#1b064a", core="#b068ff", veins=0.55, scale=0.6),
    "szklo": gem("#341257", lo="#12051f", core="#7a35c8", veins=0.4, scale=0.5),
    "tkanina": cloth("#43204f", lo="#140a1b", wear="#7d5098"),
    "ciemna": cloth("#241730", lo="#0b060f", wear="#5b3d6e"),
    "kartki": paper("#b9955c", lo="#6b4a28"),
    "ciecwa": leather("#6d4d86", lo="#3a2450", grain=0.1),
}
# where the pixels of the atlas go: skins and chased steel before leather, cloth and dark wood
for _k, _d in dict(luska=1.5, luskaf=1.5, waz=1.3, wazf=1.3, stal=0.9, okucie=0.85, ryta=1.15, czern=0.7, tkanina=0.5, ciemna=0.4, skora=0.8, hebel=0.45, drzewce=0.4,
                   szklo=0.6, kula=1.2, tarcza=1.0, zloto=0.8).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ small parts

@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 5), r, mat, sides=10, caps=(False, False))


def fit(m, k):
    """The charts of a piece built big and scaled by k, brought to its true size (the atlas is paid by the stud)."""
    m.UV = [[(u * k, v * k) for u, v in q] for q in m.UV]
    return m


band_ = shared(band)
turned_ = shared(turned)


def bands_(r, y, h, mat, **kw):
    """A collar at height y; collars of one size are painted once."""
    return band_(r, 0, h, mat, **kw).move(0, y, 0)


def rings_(profile, mat, ys, sides=8):
    """The same turned ring at several heights."""
    return [turned_(profile, mat, sides=sides).move(0, y, 0) for y in ys]


def path(*parts):
    """An outline from smoothed stretches: each a list of points; two points stay straight."""
    out = []
    for p in parts:
        q = [(a[0], a[1]) for a in (curve(p, 3 * len(p) - 2) if len(p) > 2 else p)]
        out += q if not out or math.dist(out[-1], q[0]) > 1e-6 else q[1:]
    return poly(out if math.dist(out[0], out[-1]) > 1e-6 else out[:-1])


def lens(w, h, n=6, sharp=0.75):
    """An almond standing on its point: half width w, half height h."""
    r = [(w * math.sin(math.pi * i / n) ** (1 / sharp), -h + 2 * h * i / n) for i in range(n + 1)]
    return poly(r + [(-x, y) for x, y in r[-2:0:-1]])


@shared
def tongue(k):
    """One torn strip of cloth, a stud long, hanging down from the origin."""
    q = [[(0, 0, 0), (0.05, -0.25, 0.05), (-0.05, -0.55, -0.04), (0.06, -0.82, 0.04), (0.16, -1, 0)],
         [(0, 0, 0), (-0.03, -0.3, -0.05), (0.07, -0.58, 0.04), (0.0, -0.8, 0.0), (-0.1, -1, 0.05)],
         [(0, 0, 0), (0.06, -0.3, 0.02), (0.12, -0.6, -0.05), (0.02, -0.85, 0.03), (0.05, -1, 0.0)]][k % 3]
    w = [[0.035, 0.075, 0.1, 0.075, 0.095, 0.05, 0.065, 0.025, 0.0], [0.035, 0.06, 0.08, 0.095, 0.05, 0.075, 0.03, 0.04, 0.0],
         [0.035, 0.085, 0.06, 0.09, 0.055, 0.07, 0.04, 0.02, 0.0]][k % 3]
    return ribbon(curve(q, 9), w, "tkanina" if k < 3 else "ciemna", t=0.012, side=(0.86, 0.1, 0.5 if k % 2 else -0.5))


def rag(l, n=3, lean=30, spread=34, w=1.0, k=0, dark=True):
    """A tattered tail from the origin: n strips fanned round the direction `lean` degrees from -Y towards +X."""
    out = []
    n, spread = n + 1, spread * 1.5
    for i in range(n):
        s = (i / max(1, n - 1)) - 0.5
        q = l * (1.0 - 0.32 * ((i * 2 + k) % 3) / 2)
        c = tongue((i + k) % 3 + (3 if dark and i % 3 == 1 else 0))
        out.append(c.scale(q ** 0.6 * w * 1.25, q, q ** 0.6 * w).turn(z=lean + spread * s).move(0, 0, 0.015 * (i - 1)))
    return join(*out)


@shared
def binding(r, h, n=3, mat="tkanina"):
    """Cloth wound round a haft: n uneven tilted turns, h tall, centred at the origin."""
    out = []
    for i in range(n):
        y = -h / 2 + h * (i + 0.5) / n
        t = turned([(r * 0.92, -h / n * 0.72), (r * 1.25, -h / n * 0.3), (r * 1.25, h / n * 0.3), (r * 0.92, h / n * 0.7)], mat, sides=8, e=0.8)
        out.append(t.turn(x=(9, -11, 7, -8)[i % 4], z=(-8, 6, 11, -9)[i % 4]).move(0, y, 0))
    return join(*out)


def above(m, y0, low):
    """A pommel's tail kept above y = low: the ornaments put their last gem at the lowest point of the whole model."""
    k = min(1.0, (y0 - low - 0.01) / max(1e-6, y0 - m.V[:, 1].min()))
    m.V[:, 1] = np.where(m.V[:, 1] < y0, y0 + (m.V[:, 1] - y0) * k, m.V[:, 1])
    return m


def knot(y, r, h, l, n=3, lean=30, w=1.0, k=0, turns=3, side=0, dark=True):
    """A binding with its loose ends at the blade side."""
    return join(binding(r, h, turns).move(0, y, 0), ball(0.055, "tkanina", at=(r * 1.25, y, 0), sides=6, rings=4),
                rag(l, n, lean, w=w, k=k, dark=dark).move(r * 1.25, y, 0).turn(y=side))


@shared
def jewel(r, h=1.5, mat="krysztal"):
    """A long violet stone in its setting on the XY plane, looking at +Z."""
    return fit(join(turned([(1.0, 0), (0.7, 0.45), (0, 0.62)], mat, sides=6, smooth=False, e=0.6),
                turned([(1.35, -0.3), (1.32, 0.12), (0.97, 0.12)], "okucie", sides=8, e=0.6)).turn(x=90).scale(r, r * h, r), r * 1.4)


def jewels(r, x, y, z, h=1.5):
    return join(jewel(r, h).move(x, y, z), jewel(r, h).turn(y=180).move(x, y, -z))


@shared
def ferrule(r, l, mat="okucie", stone=True):
    """The pointed end of a haft with its thorny collar: from the origin down, l long."""
    m = [turned([(r, 0.0), (r * 1.35, -0.03), (r * 1.2, -0.09), (r * 1.6, -l * 0.3), (r * 1.25, -l * 0.42), (r * 0.62, -l * 0.62), (0, -l)], mat, sides=8, e=0.8),
         ring(horn([(r * 1.3, -l * 0.3, 0), (r * 2.0, -l * 0.26, 0), (r * 2.4, -l * 0.42, 0)], r * 0.36, mat, sides=4, n=4), 4)]
    if stone:
        m.append(ring(jewel(r * 0.42, 1.5).turn(y=90).move(r * 1.42, -l * 0.27, 0), 2, start=90))
    return join(*m)


@shared
def crown(r, l, n=5, mat="okucie", out=0.5):
    """A calyx of thorns standing on a haft of radius r: from the origin up."""
    leaf_ = plate(poly([(-0.32 * l, 0), (0.32 * l, 0), (0.24 * l, 0.42 * l), (0, l), (-0.24 * l, 0.42 * l)]), 0.02, mat, bevel=0.03)
    leaf_.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + r + out * l * (V[:, 1] / l) ** 2], 1))
    return ring(leaf_, n)


def tendril(pts, r, mat="okucie", n=10, sides=5, **kw):
    return horn(pts, r, mat, sides=sides, n=n, power=0.6, **kw)


@shared
def thorn(l, r, bend=0.3, mat="okucie"):
    return horn([(0, 0, 0), (-bend * l * 0.2, l * 0.45, 0), (bend * l, l, 0)], r, mat, sides=5, n=5)


@shared
def snakehead(s, mat="waz", crest=4):
    """A serpent's open head: the snout along +Y, its brow towards +X; s = length."""
    def f(x, y, z):
        up = soft(egg(x, y, z, (0.03, 0.02, 0), (0.21, 0.32, 0.25)), rod(x, y, z / 1.15, (0.04, 0.1, 0), (0.0, 0.66, 0), 0.17, 0.095), k=0.08)
        up = soft(up, rod(x, y, abs(z), (0.17, 0.02, 0.1), (0.09, 0.46, 0.1), 0.06, 0.04), rod(x, y, abs(z), (0.07, 0.68, 0.05), (0.08, 0.7, 0.05), 0.035), k=0.05)
        jaw = rod(x, y, z / 1.25, (-0.13, 0.0, 0), (-0.33, 0.52, 0), 0.105, 0.05)
        return soft(up, jaw, rod(x, y, z, (0, 0, 0), (-0.05, -0.42, 0), 0.2, 0.2), k=0.06)
    m = field(f, (-0.45, -0.6, -0.35), (0.35, 0.85, 0.35), mat, step=0.042, tris=330)
    parts = [m, mirror(ball(0.05, "blask", at=(0.12, 0.27, 0.165), sides=6, rings=4), "z"),
             mirror(horn([(-0.05, 0.62, 0.06), (-0.16, 0.62, 0.07), (-0.27, 0.56, 0.06)], 0.035, "kiel", sides=4, n=4), "z"),
             mirror(horn([(0.13, 0.05, 0.13), (0.28, -0.2, 0.2), (0.3, -0.55, 0.24)], 0.065, "okucie", sides=5, n=6), "z"),
             mirror(horn([(0.0, -0.05, 0.2), (0.05, -0.25, 0.32), (0.02, -0.5, 0.36)], 0.05, "okucie", sides=4, n=5), "z")]
    if crest:
        parts.append(copies(horn([(0.16, 0.1, 0), (0.3, -0.02, 0), (0.36, -0.2, 0)], 0.05, "okucie", sides=4, n=4),
                            [dict(move=(-0.02 * i, -0.13 * i, 0)) for i in range(crest)]))
    m = join(*parts).scale(s / 1.1)
    return fit(m, s / 1.1)


def spines(pts, l, r, away, mat="okucie", every=2, start=2, stop=1):
    """Thorns along a snake's back: `away` = function (point, direction) -> where the back looks."""
    P = [np.asarray(p, float) for p in pts]
    out = []
    one = thorn(l, l * 0.3, 0.45, mat)
    for i in range(start, len(P) - stop, every):
        d = unit(P[i + 1] - P[i - 1])
        a = unit(away(P[i], d))
        out.append(lambda c, p=P[i], a=a, d=d: c.turn(y=0).point(unit(a - d * 0.5), p + a * r * 0.85, up=np.cross(a, d)))
    return copies(one, out)


# ------------------------------------------------------------------------------------------------ one hand

SWORD = [(0.52, -0.13, 0.13, 0.06), (0.62, -0.2, 0.2, 0.06), (0.72, -0.24, 0.24, 0.058), (0.8, -0.16, 0.16, 0.057), (0.92, -0.2, 0.2, 0.056), (1.0, -0.145, 0.145, 0.055),
         (1.9, -0.135, 0.135, 0.048), (2.5, -0.112, 0.112, 0.042), (2.86, -0.07, 0.07, 0.032), (3.1, 0, 0, 0.008)]


def sword1h():
    arm = path([(0.0, 0.52), (0.18, 0.5), (0.36, 0.43), (0.55, 0.45), (0.68, 0.6)], [(0.68, 0.6), (0.78, 0.5), (0.8, 0.36)], [(0.8, 0.36), (0.7, 0.34), (0.56, 0.32)],
               [(0.56, 0.32), (0.36, 0.3), (0.16, 0.36), (0.0, 0.34)])
    inlay = path([(0.14, 0.45), (0.36, 0.385), (0.56, 0.395)], [(0.56, 0.395), (0.56, 0.36)], [(0.56, 0.36), (0.36, 0.34), (0.14, 0.41)])
    return join(
        grip(-0.42, 0.36, 0.095),
        bands_(0.095, -0.4, 0.08, "okucie"),
        turned([(0.1, 0), (0.13, -0.05), (0.15, -0.13), (0.1, -0.24), (0, -0.4)], "okucie", at=(0, -0.42, 0), sides=6, flat=0.85),
        jewels(0.055, 0, -0.55, 0.115, 1.6),
        mirror(plate(arm, 0.06, "okucie", bevel=0.035, sharp=False, rim=0.025)),
        mirror(plate(inlay, 0.072, "luskaf", bevel=0.008, sharp=False, rim=0.05)),
        plate(poly([(-0.16, 0.36), (0, 0.27), (0.16, 0.36), (0.17, 0.52), (0.07, 0.66), (0, 0.86), (-0.07, 0.66), (-0.17, 0.52)]), 0.1, "okucie", bevel=0.045, sharp=False, rim=0.05),
        jewels(0.05, 0, 0.47, 0.1, 1.5),
        blade(SWORD, "stal", bevel=0.44, fuller=0.4, fuller_mat="ryta"),
        ball(0.05, "tkanina", at=(0.12, -0.5, 0), sides=6, rings=4),
        above(rag(0.72, 4, 86, 26, w=0.9).move(0.12, -0.52, 0), -0.46, -0.82),
    )


def saber_stations():
    st = []
    for i in range(16):
        s = i / 15
        y = 0.44 + 2.56 * s
        c = 0.02 + 0.36 * math.sin(math.pi * s * 1.02) ** 1.15 if s < 0.97 else 0.02
        w = 0.1 + 0.075 * math.sin(min(1.0, s / 0.72) * math.pi / 2) ** 2 if s < 0.72 else 0.175 * (1 - ((s - 0.72) / 0.28) ** 1.5)
        st.append((y, c - w, c + w, 0.052 * (1 - 0.6 * s)))
    st[11] = (st[11][0], st[11][1] - 0.055, *st[11][2:])  # the clipped point
    return st


def saber1h():
    st = saber_stations()
    # a dark chased panel down the flat
    a = [(q[1] + 0.055, q[0]) for q in st[1:13]]
    b = [(q[2] - 0.13, q[0]) for q in st[1:13]]
    a[10] = (a[10][0] + 0.05, a[10][1])
    panel = plate(poly(a + [(st[13][1] + 0.06, st[13][0])] + b[::-1]), 0.012, "ryta", bevel=0.01, sharp=False, rim=0.004)
    side = panel.copy(twin=False).warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.interp(V[:, 1], [q[0] for q in st], [q[3] for q in st])], 1))
    bow = curve([(0.04, 0.44, 0), (0.3, 0.42, 0), (0.45, 0.2, 0), (0.45, -0.08, 0), (0.3, -0.33, 0), (0.06, -0.42, 0)], 14)
    return join(
        grip(-0.4, 0.34, 0.1),
        turned([(0.105, 0), (0.15, -0.04), (0.16, -0.12), (0.12, -0.2), (0.05, -0.25), (0, -0.36)], "okucie", at=(0, -0.38, 0), sides=8),
        jewels(0.06, 0, -0.5, 0.125, 1.4),
        bands_(0.105, 0.34, 0.1, "okucie", bulge=0.25),
        blade(st, "stal", single=True, bevel=0.6),
        side, side.copy().turn(y=180).scale(-1, 1, 1),
        # a shell of two serpents' bodies: bronze outside, skin inside
        sweep(bow, lambda t: 0.05 + 0.035 * math.sin(math.pi * min(1, t * 1.5)) if t < 0.66 else 0.05, "okucie", sides=6, flat=1.5, up=(0, 0, 1)),
        mirror(sweep(curve([(0.05, 0.5, 0.06), (0.24, 0.46, 0.1), (0.37, 0.24, 0.12), (0.4, 0.02, 0.07), (0.4, -0.12, 0.01)], 9), lambda t: 0.055 * (1 - 0.7 * t), "luskaf", sides=6), "z"),
        mirror(tendril([(0.0, 0.56, 0.05), (0.14, 0.52, 0.12), (0.26, 0.34, 0.15), (0.24, 0.2, 0.13)], 0.034), "z"),
        # the quillon curls up like a snake's tail
        tendril([(0.0, 0.42, 0), (-0.2, 0.42, 0), (-0.34, 0.52, 0), (-0.33, 0.68, 0), (-0.2, 0.68, 0), (-0.22, 0.58, 0)], 0.062, n=13, sides=6),
        thorn(0.2, 0.035, 0.3).turn(z=80).move(-0.27, 0.5, 0),
        turned([(0.11, 0), (0.17, 0.05), (0.13, 0.12), (0.1, 0.18)], "okucie", at=(0.0, 0.38, 0), sides=8, flat=0.8),
        rag(0.9, 4, 66, 36, w=1.0, k=1).move(0.36, 0.4, 0), ball(0.07, "tkanina", at=(0.36, 0.41, 0), sides=6, rings=4),
    )


def haft(a, b, r, bend=0.0, mat="skora", swell=0.0):
    """Leather over wood; straight round the hands, the butt leaning by `bend` towards +X and thicker by `swell`."""
    P = [(bend * max(0, (-0.3 - y)) if y < -0.3 else 0, y, 0) for y in np.linspace(a, b, 9)]
    return sweep(P, lambda t: r * (1 + swell * max(0, 0.16 - t) / 0.16), mat, sides=9)


AXE1 = dict(
    out=lambda: path([(0.42, 0.62), (0.76, 0.5), (0.99, 0.16), (1.02, -0.26), (0.72, -0.86)], [(0.72, -0.86), (0.76, -0.5), (0.62, -0.24), (0.34, -0.17), (0.05, -0.2)],
                     [(0.05, -0.2), (0.05, 0.22)], [(0.05, 0.22), (0.24, 0.2), (0.42, 0.32), (0.42, 0.62)]),
    win=lambda g=0.0: path([(0.24 - g, 0.05 + g), (0.44, 0.14 + g), (0.62, 0.22 + g)], [(0.62, 0.22 + g), (0.74 + g, 0.0), (0.72 + g, -0.32 - g)],
                           [(0.72 + g, -0.32 - g), (0.62, -0.14 - g), (0.4, -0.05 - g), (0.24 - g, 0.05 + g)]))


def axe1h():
    y = 1.72
    return join(
        haft(-0.34, 1.95, 0.095, mat="hebel"),
        *[sweep(line((0, p, 0), (0, q, 0), 3), 0.108, "skora", sides=9) for p, q in ((-0.3, 0.42), (1.02, 1.3))],
        turned([(0.12, 0.06), (0.145, 0), (0.15, -0.06), (0.13, -0.13), (0.07, -0.2), (0, -0.28)], "okucie", at=(0, -0.32, 0), sides=6),
        jewels(0.06, 0, -0.4, 0.125, 1.2),
        bands_(0.105, 0.98, 0.1, "okucie"), bands_(0.105, 1.36, 0.08, "okucie"),
        knot(0.76, 0.1, 0.28, 0.52, 3, 30, w=1.1, k=2),
        # the socket: a thorny sleeve with a hammer-like beak
        turned([(0.11, 0), (0.16, 0.06), (0.14, 0.18), (0.165, 0.32), (0.15, 0.5), (0.18, 0.56), (0.1, 0.62), (0, 0.64)], "okucie", at=(0, 1.42, 0), sides=8, flat=0.9),
        plate(path([(-0.42, 0.72), (-0.2, 0.66), (0.0, 0.7), (0.2, 0.68), (0.34, 0.76)], [(0.34, 0.76), (0.18, 0.56), (0.06, 0.42)], [(0.06, 0.42), (-0.08, 0.42)], [(-0.08, 0.42), (-0.2, 0.56), (-0.42, 0.72)]),
              0.06, "okucie", bevel=0.04).scale(0.8, 0.8, 1).move(0, y - 0.1, 0),
        thorn(0.34, 0.075, -0.4).turn(z=80).move(-0.1, y - 0.02, 0),
        plate(AXE1["out"]().difference(AXE1["win"](0.0)), 0.055, "ryta", bevel=0.05, edge="okucie", sharp=False, rim=0.02).move(0.04, y, 0),
        plate(AXE1["win"](0.02), 0.036, "luska", bevel=0).move(0.04, y, 0),
        # the ground edge: a pale crescent over the rim
        plate(path([(0.40, 0.66), (0.79, 0.53), (1.04, 0.16), (1.07, -0.28), (0.70, -0.94)], [(0.70, -0.94), (0.88, -0.26), (0.83, 0.12), (0.62, 0.42), (0.40, 0.66)]), 0.062, "stal", bevel=0.09).move(0.04, y, 0),
        copies(tendril([(0.1, -0.12, 0.05), (0.3, -0.1, 0.075), (0.45, -0.02, 0.07), (0.42, 0.08, 0.06)], 0.028), [dict(move=(0, y, 0)), lambda c: c.scale(1, 1, -1).move(0, y, 0)]),
    )


def mace1h():
    rib = path([(0.09, 0.0), (0.2, 0.08), (0.34, 0.36), (0.38, 0.56)], [(0.38, 0.56), (0.5, 0.62)], [(0.5, 0.62), (0.36, 0.7)], [(0.36, 0.7), (0.3, 0.78), (0.2, 0.96)],
               [(0.2, 0.96), (0.2, 0.74), (0.24, 0.55), (0.18, 0.28), (0.09, 0.12)])
    return join(
        haft(-0.34, 1.4, 0.095, mat="hebel"),
        sweep(line((0, -0.32, 0), (0, 0.4, 0), 3), 0.105, "skora", sides=9),
        ferrule(0.1, 0.28).move(0, -0.3, 0),
        bands_(0.105, -0.33, 0.08, "okucie"), bands_(0.1, 0.46, 0.08, "okucie"),
        sweep(spiral(0.5, 1.1, 0.1, 2.5, 18), 0.022, "luskaf", sides=5),
        turned([(0.1, 0), (0.13, 0.03), (0.115, 0.08), (0.14, 0.12), (0.12, 0.17), (0.16, 0.23), (0.13, 0.32)], "okucie", at=(0, 1.08, 0), sides=10),
        # the scaled heart in a cage of six ribs
        turned([(0.1, 0), (0.2, 0.18), (0.27, 0.42), (0.26, 0.6), (0.14, 0.78), (0.06, 0.84)], "luska", at=(0, 1.32, 0), sides=12),
        ring(plate(rib, 0.05, "okucie", bevel=0.04, sharp=False, rim=0.016).move(0, 1.3, 0), 6),
        turned([(0.06, 0), (0.12, 0.04), (0.05, 0.12), (0.09, 0.18), (0, 0.33)], "stal", at=(0, 2.06, 0), sides=6),
        above(rag(0.62, 4, 88, 24, k=1).move(0.12, -0.4, 0), -0.34, -0.58), ball(0.05, "tkanina", at=(0.12, -0.42, 0), sides=6, rings=4),
    )


FLAIL = (0.47, 1.5, 0)


def flail1h():
    c, R = FLAIL, 0.34
    dirs = [(1, 0, 0), (-0.75, -0.3, 0.6), (0.3, -0.2, 0.95), (0.3, -0.2, -0.95), (-0.75, -0.3, -0.6), (0, -1, 0), (0.75, 0.6, 0.35), (0.7, 0.6, -0.4), (-0.7, 0.55, 0.0),
            (0.72, -0.68, 0.1), (-0.25, 0.45, 0.85), (-0.25, 0.45, -0.85)]
    # three broad chased bands leave eight windows of skin
    strap = turned([(R - 0.02, -0.1), (R + 0.012, -0.085), (R + 0.034, 0), (R + 0.012, 0.085), (R - 0.02, 0.1)], "ryta", sides=18, e=0.7)
    return join(
        haft(-0.2, 0.95, 0.095, mat="hebel"),
        sweep(line((0, -0.2, 0), (0, 0.36, 0), 3), 0.104, "skora", sides=9),
        turned([(0.105, 0.06), (0.15, 0.02), (0.14, -0.06), (0.16, -0.12), (0.1, -0.2), (0, -0.25)], "okucie", at=(0, -0.28, 0), sides=8),
        jewels(0.05, 0, -0.38, 0.13, 1.3),
        bands_(0.105, 0.42, 0.08, "okucie"),
        turned([(0.1, 0), (0.14, 0.04), (0.115, 0.1), (0.14, 0.16), (0.11, 0.24), (0.06, 0.3), (0, 0.31)], "okucie", at=(0, 0.88, 0), sides=8),
        crown(0.12, 0.2, 4, out=0.35).move(0, 0.98, 0),
        torus(0.07, 0.026, "stal", at=(0, 1.22, 0), axis="z", n=10, sides=5),
        chain(curve([(0, 1.22, 0), (0.02, 1.6, 0), (0.1, 1.95, 0), (0.28, 2.08, 0), (0.44, 1.98, 0), (0.47, 1.82, 0)], 16), "okucie", link=0.135, r=0.026),
        ball(R, "luskaf", at=c, sides=14, rings=9),
        *[strap.copy(twin=i > 0).turn(*q).turn(z=24).move(*c) for i, q in enumerate(((0, 0, 0), (90, 0, 0), (0, 0, 90)))],
        copies(turned([(0.075, -0.02), (0.06, 0.03), (0.035, 0.06), (0, 0.2)], "stal", sides=6), [lambda m, d=d: m.point(d, v3(*c) + unit(d) * R) for d in dirs]),
        above(rag(0.58, 4, 90, 24, k=2).move(0.12, -0.36, 0), -0.32, -0.53), ball(0.05, "tkanina", at=(0.12, -0.4, 0), sides=6, rings=4),
    )


def opal(r, h, y, mat="opal"):
    """An egg of iridescent stone, its narrow end up."""
    return turned([(r * math.sin(math.pi * i / 8) * (1 + 0.16 * math.cos(math.pi * i / 8)), -h * math.cos(math.pi * i / 8)) for i in range(9)], mat, sides=12, at=(0, y, 0))


def scepter():
    prong = tendril([(0.08, 1.18, 0), (0.26, 1.34, 0), (0.27, 1.6, 0), (0.16, 1.8, 0), (0.24, 1.9, 0)], 0.042, n=11)
    curl = tendril([(0.24, 1.4, 0), (0.36, 1.5, 0), (0.36, 1.64, 0), (0.28, 1.64, 0)], 0.026, n=8, sides=4)
    return join(
        haft(-0.36, 1.0, 0.085, mat="skora"),
        ferrule(0.09, 0.32).move(0, -0.32, 0), bands_(0.09, -0.32, 0.07, "okucie"),
        bands_(0.09, 0.42, 0.08, "okucie"),
        sweep(line((0, 0.46, 0), (0, 1.02, 0), 3), 0.092, "ryta", sides=9), bands_(0.095, 0.66, 0.09, "okucie"),
        knot(0.98, 0.09, 0.2, 0.74, 3, 38, w=1.05, k=0, turns=2),
        turned([(0.09, 0), (0.15, 0.05), (0.11, 0.11), (0.17, 0.2), (0.12, 0.28)], "okucie", at=(0, 1.06, 0), sides=8),
        opal(0.185, 0.27, 1.5),
        ring(prong, 5, start=36), ring(curl, 5, start=36),
        # one prong outgrows the others: the cultists' trident
        turned([(0.02, 0), (0.05, 0.04), (0.03, 0.1), (0.05, 0.15), (0, 0.34)], "okucie", at=(0, 1.74, 0), sides=5),
        mirror(tendril([(0.0, 1.8, 0), (0.09, 1.82, 0), (0.12, 1.95, 0)], 0.026, n=5, sides=4)),
    )


def wand():
    leaf_ = lambda l, w: plate(lens(w, l / 2, 6), 0.016, "okucie", bevel=0.02).move(0, l / 2, 0)

    def cup(l, w, r, q):
        m = leaf_(l, w)
        return m.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + r + q * np.sin(np.clip(V[:, 1] / l, 0, 1) * 2.6)], 1))
    return join(
        # the grip swells below the hand and ends in a point
        grip(-0.26, 0.26, 0.082, "skora"),
        turned([(0.09, 0.05), (0.12, 0.02), (0.105, -0.03), (0.13, -0.08), (0.11, -0.13), (0.05, -0.18), (0, -0.25)], "okucie", at=(0, -0.24, 0), sides=8),
        turned([(0.09, 0), (0.125, 0.03), (0.1, 0.07), (0.1, 0.12), (0.075, 0.18)], "okucie", at=(0, 0.26, 0), sides=8),
        ring(jewel(0.032, 1.6).move(0, 0.36, 0.095), 3),
        ring(thorn(0.16, 0.03, 0.4).turn(z=-20).move(0.08, 0.4, 0), 3, start=30),
        sweep(line((0, 0.4, 0), (0, 0.98, 0), 6), lambda t: 0.066 - 0.024 * math.sin(math.pi * t) ** 0.8, "stal", sides=8, twist=70),
        sweep(spiral(0.44, 0.9, 0.055, 1.6, 14), 0.014, "luskaf", sides=4),
        binding(0.06, 0.18, 3).move(0, 0.9, 0),
        rag(0.62, 3, 26, 34, w=0.85, k=0).move(0.07, 0.9, 0),
        turned([(0.06, 0), (0.095, 0.04), (0.06, 0.09)], "okucie", at=(0, 0.98, 0), sides=8),
        # a bud: the opal flame between bronze leaves
        turned([(0.05, 0), (0.115, 0.13), (0.12, 0.2), (0.075, 0.33), (0, 0.45)], "opal", at=(0.0, 1.05, 0), sides=8, smooth=True),
        ring(cup(0.36, 0.06, 0.05, 0.085).move(0, 1.0, 0), 3), ring(cup(0.24, 0.055, 0.06, 0.09).move(0, 0.99, 0), 3, start=60),
    )


# ------------------------------------------------------------------------------------------------ two hands

SWORD2 = [(1.3, -0.15, 0.15, 0.07), (1.5, -0.17, 0.17, 0.07), (1.62, -0.26, 0.26, 0.066), (1.72, -0.175, 0.175, 0.065), (2.7, -0.165, 0.165, 0.055), (3.5, -0.145, 0.145, 0.047),
          (3.95, -0.1, 0.1, 0.038), (4.25, 0, 0, 0.01)]


def sword2h():
    end = poly([(0, -0.05), (0.08, -0.06), (0.1, -0.2), (0.17, -0.05), (0.32, 0), (0.17, 0.05), (0.1, 0.2), (0.08, 0.06), (0, 0.05)])
    bar = path([(0.0, 1.2), (0.3, 1.14), (0.6, 1.1), (0.8, 1.12)], [(0.8, 1.12), (0.8, 1.02)], [(0.8, 1.02), (0.55, 1.0), (0.3, 1.02), (0.0, 1.0)])
    return join(
        grip(-0.76, 0.94, 0.095),
        *[bands_(0.095, y, 0.07, "okucie") for y in (-0.36, 0.42, 0.92)],
        turned([(0.1, 0), (0.13, -0.04), (0.1, -0.1), (0.16, -0.22), (0.13, -0.3), (0.05, -0.36), (0, -0.38)], "okucie", at=(0, -0.72, 0), sides=6),
        crown(0.13, -0.2, 6, out=-0.1).move(0, -0.86, 0) if False else ring(thorn(0.17, 0.035, 0.3).turn(z=-155).move(0.13, -0.88, 0), 6),
        mirror(plate(bar, 0.055, "okucie", bevel=0.03, sharp=False, rim=0.02)),
        mirror(plate(end, 0.05, "okucie", bevel=0.035).turn(z=-8).move(0.76, 1.07, 0)),
        mirror(tendril([(0.12, 1.16, 0), (0.24, 1.3, 0), (0.4, 1.3, 0), (0.42, 1.2, 0)], 0.034, n=8)),
        plate(poly([(-0.17, 0.98), (0, 0.88), (0.17, 0.98), (0.2, 1.12), (0.1, 1.3), (-0.1, 1.3), (-0.2, 1.12)]), 0.11, "okucie", bevel=0.04, sharp=False, rim=0.06),
        jewels(0.06, 0, 1.06, 0.11, 1.4),
        # the ricasso bound in purple
        blade(SWORD2, "stal", bevel=0.4, fuller=0.4, fuller_mat="ryta"),
        binding(0.15, 0.3, 4).scale(1.0, 1, 0.66).move(0, 1.34, 0),
        rag(0.62, 3, 36, 40, k=1).move(0.16, 1.3, 0.06), rag(0.55, 2, -12, 30, k=2).move(0.02, 1.26, 0.13), rag(0.5, 2, -20, 30, k=0).move(-0.04, 1.26, -0.13),
    )


def axe2h():
    out = path([(0.44, 0.78), (0.82, 0.58), (1.06, 0.12), (1.0, -0.44), (0.52, -0.98)], [(0.52, -0.98), (0.66, -0.62), (0.58, -0.36)], [(0.58, -0.36), (0.46, -0.44)],
               [(0.46, -0.44), (0.4, -0.24), (0.24, -0.16), (0.05, -0.16)], [(0.05, -0.16), (0.05, 0.16)], [(0.05, 0.16), (0.22, 0.16), (0.36, 0.22), (0.4, 0.34)], [(0.4, 0.34), (0.5, 0.28)],
               [(0.5, 0.28), (0.56, 0.46), (0.44, 0.78)])
    win = path([(0.26, 0.02), (0.42, 0.12), (0.62, 0.2), (0.74, 0.1), (0.76, -0.14), (0.66, -0.34)], [(0.66, -0.34), (0.6, -0.16), (0.48, -0.06), (0.26, 0.02)])
    edge = path([(0.41, 0.84), (0.85, 0.61), (1.11, 0.12), (1.05, -0.46), (0.48, -1.06)], [(0.48, -1.06), (0.84, -0.42), (0.92, 0.1), (0.72, 0.5), (0.41, 0.84)])
    y = 2.72
    side = join(plate(out.difference(win), 0.06, "ryta", bevel=0.045, edge="okucie", sharp=False, rim=0.022), plate(win.buffer(0.02), 0.04, "luska", bevel=0),
                plate(edge, 0.068, "stal", bevel=0.09))
    return join(
        haft(-0.66, 2.5, 0.095, mat="hebel"),
        sweep(line((0, -0.4, 0), (0, 1.2, 0), 3), 0.104, "skora", sides=9),
        ferrule(0.1, 0.44).move(0, -0.56, 0),
        *[bands_(0.102, y_, 0.08, "okucie") for y_ in (0.4, 1.24, 1.62, 2.1)],
        sweep(line((0, 1.28, 0), (0, 1.6, 0), 3), 0.108, "luska", sides=9),
        knot(-0.48, 0.095, 0.12, 0.4, 1, 40, w=0.8, turns=2), knot(1.4, 0.108, 0.12, 0.6, 2, 28, w=0.9, k=1, turns=2), knot(1.98, 0.098, 0.2, 0.7, 2, 24, k=2, turns=2),
        mirror(side.move(0.05, y, 0)),
        turned([(0.12, 0), (0.17, 0.06), (0.15, 0.2), (0.2, 0.42), (0.19, 0.62), (0.13, 0.76), (0.16, 0.84), (0.06, 0.92), (0.05, 0.98), (0, 1.36)], "okucie", at=(0, 2.22, 0), sides=8),
        ring(thorn(0.26, 0.045, 0.5).turn(z=-24).move(0.12, 3.02, 0), 3, start=90),
        jewels(0.09, 0, y + 0.02, 0.19, 1.45),
    )


def hammer2h():
    y = 3.16
    arch = path([(-0.18, -0.24), (-0.2, 0.02), (-0.12, 0.18), (0, 0.27)], [(0, 0.27), (0.12, 0.18), (0.2, 0.02), (0.18, -0.24)], [(0.18, -0.24), (-0.18, -0.24)])
    grille = plate(box(-0.23, -0.29, 0.23, 0.29).difference(arch), 0.03, "okucie", bevel=0.02, sharp=False, rim=0.01, back=False)
    # tracery of pointed windows on the four sides of both halves
    walls = [lambda c, x=x, a=a: c.turn(z=(90 if x > 0 else -90)).move(x, 0, 0.29).turn(x=a) for x in (0.36, -0.36) for a in (0, 90, 180, 270)]
    block = lambda x0, x1, h, b=0.05, mat="stal": plate(box(x0, -h, x1, h), h, mat, bevel=b, sharp=False, rim=h - b)
    return join(
        haft(-0.6, 2.9, 0.095, mat="hebel"),
        *[sweep(line((0, p, 0), (0, q, 0), 3), 0.104, "skora", sides=9) for p, q in ((-0.34, 0.36), (0.55, 1.2))],
        turned([(0.105, 0.08), (0.15, 0.03), (0.12, -0.03), (0.17, -0.12), (0.12, -0.2), (0, -0.3)], "okucie", at=(0, -0.54, 0), sides=6),
        ring(thorn(0.17, 0.045, 0.4).turn(z=-110).move(0.14, -0.64, 0), 6),
        *[bands_(0.102, y_, 0.08, "okucie") for y_ in (-0.38, 0.4, 1.25, 1.75, 2.3)],
        sweep(line((0, 1.3, 0), (0, 1.72, 0), 3), 0.106, "luska", sides=9),
        knot(-0.46, 0.098, 0.12, 0.4, 2, 44, w=0.8, turns=2, k=1), knot(1.9, 0.098, 0.2, 0.75, 2, 22, k=2), knot(2.16, 0.098, 0.16, 0.6, 3, 40, k=0, turns=2),
        turned([(0.1, 0), (0.15, 0.05), (0.13, 0.16), (0.2, 0.34)], "okucie", at=(0, 2.52, 0), sides=8),
        plate(box(-0.62, -0.28, 0.62, 0.28), 0.28, "luska", bevel=0).move(0, y, 0),
        copies(grille, walls).move(0, y, 0),
        block(-0.12, 0.12, 0.335, mat="okucie").move(0, y, 0),
        block(0.58, 0.68, 0.34, mat="okucie").move(0, y, 0), block(0.66, 0.9, 0.42, 0.06).move(0, y, 0), block(0.88, 0.94, 0.32, 0.03).move(0, y, 0),
        block(-0.68, -0.58, 0.34, mat="okucie").move(0, y, 0), block(-0.84, -0.66, 0.38, 0.05).move(0, y, 0),
        copies(thorn(0.2, 0.05, 0.0), [dict(turn=(a, 0, 0), move=(x, y + 0.33 * c, 0.33 * s)) for x in (0.0,) for a, c, s in ((45, 0.98, 0.98), (-45, 0.98, -0.98))]),
        thorn(0.3, 0.08, 0.0).move(0, y + 0.32, 0),
        jewels(0.085, 0, y, 0.335, 1.6),
    )


def spear2h():
    y = 3.0
    emblem = plate(unary_union([disc(0.13, 14, hole=0.1).difference(box(-0.2, 0.04, 0.2, 0.3)), poly([(-0.018, -0.24), (0.018, -0.24), (0.018, 0.14), (0, 0.24), (-0.018, 0.14)])]),
                   0.02, "kiel", bevel=0)
    banner = join(*[tongue(k).scale(s * w, l, s).turn(z=a).move(x, 0, z) for k, l, w, s, a, x, z in
                    ((3, 1.5, 2.3, 1.2, 14, 0.05, 0.0), (1, 1.2, 1.2, 1.2, 38, 0.08, 0.04), (5, 1.7, 1.5, 1.25, 4, 0.02, -0.04), (2, 1.3, 1.1, 1.1, -5, 0.0, 0.05), (0, 1.45, 1.2, 1.1, 27, 0.06, -0.07))])
    head = [(0, -0.05, 0.05, 0.05), (0.12, -0.13, 0.13, 0.06), (0.2, -0.1, 0.1, 0.06), (0.38, -0.21, 0.21, 0.065), (0.64, -0.165, 0.165, 0.055), (0.92, -0.08, 0.08, 0.037), (1.16, 0, 0, 0.008)]
    return join(
        sweep(line((0, -1.5, 0), (0, y - 0.1, 0), 7), 0.082, "czern", sides=9),
        sweep(line((0, -0.45, 0), (0, 1.1, 0), 3), 0.09, "skora", sides=9),
        *rings_([(0.08, -0.07), (0.115, -0.03), (0.1, 0), (0.115, 0.03), (0.08, 0.07)], "okucie", (-1.15, -0.5, 1.16, 1.75, 2.2), sides=8),
        ferrule(0.085, 0.46).move(0, -1.4, 0),
        turned([(0.085, 0), (0.12, 0.05), (0.09, 0.12), (0.125, 0.2), (0.07, 0.34)], "okucie", at=(0, y - 0.32, 0), sides=8),
        blade([(q[0] + y, *q[1:]) for q in head], "okucie", edge="stal", bevel=0.5),
        copies(plate(lens(0.085, 0.3, 6), 0.09, "blask", bevel=0.05).move(0, y + 0.5, 0), [dict()]),
        # thorns climbing the head like ivy
        mirror(thorn(0.26, 0.04, 0.5).turn(z=-42).move(0.06, y - 0.04, 0)), mirror(thorn(0.2, 0.034, -0.4).turn(z=-110).move(0.08, y + 0.1, 0)),
        ring(thorn(0.22, 0.034, 0.5).turn(z=-30).move(0.08, y - 0.12, 0), 2, start=90),
        binding(0.09, 0.26, 3).move(0, 2.46, 0), banner.move(0.1, 2.46, 0),
        copies(emblem, [dict(turn=(0, 0, 14), move=(0.32, 1.72, 0.09)), dict(turn=(0, 0, 14), move=(0.32, 1.72, -0.11))]),
        rag(0.45, 2, 20, 26, w=0.7, k=1).move(0.09, 1.7, 0),
    )


def pole(a, b, r, mats_, seams):
    """A staff's shaft of stretches in different materials between bronze rings at `seams`."""
    ys = [a, *seams, b]
    m = [sweep(line((0, p, 0), (0, q, 0), 3), r * (1.06 if mats_[i % len(mats_)] != "czern" else 1), mats_[i % len(mats_)], sides=9) for i, (p, q) in enumerate(zip(ys, ys[1:]))]
    return m


def staff():
    # a nest of tendrils round the opal, open to one side like a hand; a crystal hangs from its thumb
    y = 3.2
    arms = []
    for a, h, o in ((0, 0.46, 0.1), (62, 0.62, 0.02), (128, 0.72, 0.0), (180, 0.78, -0.02), (232, 0.72, 0.0), (298, 0.62, 0.02)):
        arms.append(tendril([(0.08, y - 0.52, 0), (0.28, y - 0.36, 0), (0.385, y - 0.02, 0), (0.24 + o, y + h * 0.42, 0), (0.33 + o, y + h * 0.62, 0), (0.42 + o, y + h * 0.56, 0)], 0.055, n=12).turn(y=a))
    fork = tendril([(0.31, y - 0.2, 0), (0.45, y - 0.1, 0), (0.47, y + 0.08, 0), (0.39, y + 0.1, 0)], 0.03, n=8, sides=4)
    return join(
        *pole(-1.75, 2.5, 0.088, ("drzewce", "skora", "czern", "drzewce", "czern"), (-0.72, 0.72, 1.35, 1.95)),
        *rings_([(0.085, -0.09), (0.125, -0.05), (0.1, 0), (0.125, 0.05), (0.085, 0.09)], "okucie", (-1.3, -0.72, 0.72, 1.35, 1.95), sides=8),
        turned([(0.1, 0.06), (0.14, 0), (0.09, -0.07), (0.16, -0.17), (0.09, -0.26)], "okucie", at=(0, -1.72, 0), sides=8),
        crystal(0.1, 0.34, "krysztal", at=(0, -1.95, 0), sides=6), ring(tendril([(0.09, -1.8, 0), (0.17, -1.95, 0), (0.06, -2.13, 0)], 0.028, n=6, sides=4), 4),
        turned([(0.09, 0), (0.13, 0.05), (0.1, 0.12), (0.16, 0.26), (0.12, 0.36)], "okucie", at=(0, 2.42, 0), sides=8),
        opal(0.31, 0.42, y + 0.05), *arms, ring(fork, 3, start=62, arc=236),
        chain([(0.47, y + 0.02, 0), (0.47, y - 0.36, 0)], "okucie", link=0.09, r=0.016), crystal(0.05, 0.2, "krysztal", at=(0.47, y - 0.44, 0), sides=5),
        knot(2.36, 0.09, 0.22, 1.2, 4, 18, k=0), knot(1.18, 0.088, 0.14, 0.6, 2, 14, w=0.8, k=1, turns=2), knot(-0.95, 0.088, 0.14, 0.6, 2, 14, w=0.8, k=2, turns=2),
    )


def runestaff():
    # a serpent wound round the top, a violet orb between its jaws
    body = curve([(0.0, 2.2, 0.13), (-0.14, 2.32, 0), (0, 2.42, -0.15), (0.17, 2.54, 0), (0.02, 2.68, 0.18), (-0.2, 2.8, 0.02), (-0.04, 2.9, -0.2), (0.24, 3.0, -0.1), (0.27, 3.16, 0.06), (0.02, 3.26, 0.12),
                  (-0.26, 3.3, 0.05), (-0.4, 3.5, 0), (-0.3, 3.74, 0), (-0.06, 3.82, 0), (0.12, 3.74, 0)], 42)
    r = lambda t: 0.03 + 0.105 * min(1, t * 2.2) if t < 0.86 else 0.135 - 0.03 * (t - 0.86) / 0.14
    head = snakehead(0.66).turn(z=-104).move(0.14, 3.74, 0)
    up = lambda p, d: v3(p[0] - 0.02, p[1] - 3.42, p[2]) if p[1] > 3.25 else v3(p[0], 0, p[2])
    return join(
        *pole(-1.8, 2.95, 0.088, ("czern", "drzewce", "skora", "drzewce", "czern", "drzewce"), (-1.25, -0.72, 0.72, 1.3, 1.9)),
        *rings_([(0.085, -0.05), (0.118, -0.03), (0.118, 0.03), (0.085, 0.05)], "okucie", (-1.25, -0.72, 0.72, 1.3, 1.9), sides=6),
        ferrule(0.09, 0.52).move(0, -1.62, 0),
        turned([(0.09, 0), (0.13, 0.04), (0.12, 0.2), (0.06, 0.34), (0, 0.4)], "okucie", at=(0, 2.85, 0), sides=8),
        sweep(body, r, "waz", sides=8, flat=1.0),
        spines(body, 0.17, 0.12, up, every=2, start=22, stop=2),
        head, ball(0.15, "blask", at=(0.42, 3.5, 0), sides=12, rings=8),
        knot(2.08, 0.088, 0.24, 1.15, 4, 22, k=1, dark=True), rag(0.8, 3, 6, 30, k=2, dark=True).move(0.03, 2.1, 0.12), rag(0.8, 3, 6, 30, k=0, dark=True).move(0.03, 2.1, -0.12),
        torus(0.07, 0.016, "kiel", at=(0.16, 1.9, 0.14), axis="z", n=10, sides=4), thorn(0.22, 0.026, 0, "kiel").turn(z=180).move(0.16, 1.86, 0.14),
    )


def wavy(l, w, k=1.0):
    """A sun's ray as a flame, along +Y."""
    n = 9
    P = [(0.075 * k * math.sin(i / (n - 1) * 5.6) * (0.3 + i / (n - 1)), l * i / (n - 1)) for i in range(n)]
    return plate(tooth(P, [w * (1 - i / (n - 1)) ** 0.7 + 0.006 for i in range(n)]), 0.032, "zloto", bevel=0.03)


def holystaff():
    y = 3.18
    sun = join(
        ring(wavy(0.5, 0.085, 1.25).move(0, 0.17, 0), 8, axis="z"), ring(wavy(0.36, 0.07, -1.1).move(0, 0.17, 0), 8, axis="z", start=22.5),
        turned([(0.215, -0.05), (0.235, 0), (0.215, 0.05), (0.15, 0.09)], "zloto", sides=16).turn(x=90), turned([(0.15, 0.09), (0.215, 0.05), (0.215, -0.02)], "zloto", sides=16).turn(x=-90),
        ball(0.165, "blask", sides=14, rings=8).scale(1, 1, 0.72))
    return join(
        *pole(-1.6, 2.6, 0.085, ("luskaf", "skora", "luska", "czern"), (-0.72, 0.72, 1.7)),
        *rings_([(0.085, -0.12), (0.12, -0.08), (0.095, -0.03), (0.14, 0), (0.095, 0.03), (0.12, 0.08), (0.085, 0.12)], "zloto", (-0.74, 0.74, 1.7, 2.22), sides=8),
        # a lance of gold for a foot
        turned([(0.09, 0.1), (0.13, 0.06), (0.1, 0), (0.12, -0.05), (0.1, -0.1), (0.13, -0.2), (0.07, -0.36), (0, -0.62)], "zloto", at=(0, -1.5, 0), sides=6),
        ring(tendril([(0.1, -1.56, 0), (0.24, -1.66, 0), (0.2, -1.86, 0), (0.06, -1.98, 0)], 0.036, "zloto", n=7), 4),
        turned([(0.085, 0), (0.14, 0.06), (0.1, 0.14), (0.12, 0.2), (0.07, 0.34)], "zloto", at=(0, 2.46, 0), sides=8),
        ring(tendril([(0.08, 2.6, 0), (0.2, 2.7, 0), (0.2, 2.86, 0), (0.12, 2.88, 0)], 0.034, "zloto", n=7), 4, start=45),
        sun.scale(1.14).turn(y=90).move(0, y, 0),
        # two long embroidered bands
        binding(0.09, 0.14, 2).move(0, 2.4, 0),
        *[tongue(k).scale(1.7, l, 1.4).turn(z=a).move(0.1, 2.4, z) for k, l, a, z in ((0, 1.35, 8, 0.05), (2, 1.15, 32, -0.05), (4, 1.2, 20, -0.07))],
    )


# ------------------------------------------------------------------------------------------------ bows

LIMBS = {
    # a deep plain bend with heavy arrow-shaped ends
    "shortbow": [(0, 0.3, 0), (0.1, 0.5, 0), (0.06, 0.86, 0), (-0.16, 1.2, 0), (-0.44, 1.42, 0)],
    # a swan's neck: the limbs leave forwards, dive back and hook out again
    "bow": [(0, 0.3, 0), (0.17, 0.52, 0), (0.26, 0.82, 0), (0.1, 1.12, 0), (0.0, 1.4, 0), (-0.14, 1.7, 0), (-0.42, 1.88, 0)],
    # slender, two stems twisted together
    "longbow": [(0, 0.3, 0), (0.1, 0.75, 0), (0.1, 1.2, 0), (-0.02, 1.62, 0), (-0.22, 2.05, 0), (-0.52, 2.42, 0)],
}


def limb_(k):
    return curve(LIMBS[k], 17)


def on_limb(P, t):
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(t + 0.02) - f(t - 0.02))


def scaled_limb(P, r, wide, mat, frm=0.1, to=0.62, deep=0.55):
    """A dark limb with a window of snake skin on both faces, framed by bronze stems that meet at its ends."""
    n = 13
    Q = [on_limb(P, frm + (to - frm) * i / (n - 1)) for i in range(n)]
    s = lambda i: math.sin(math.pi * i / (n - 1)) ** 0.7
    rail = lambda k: [p + v3(-d[1], d[0], 0) * k * (r * 0.75 + wide * s(i)) * -1 for i, (p, d) in enumerate(Q)]
    return join(
        sweep(P, lambda t: r * (1.0 - 0.4 * t), "okucie", sides=7, flat=0.8, up=(0, 0, 1)),
        sweep([p for p, _ in Q], [r * 0.7 + wide * s(i) for i in range(n)], mat, sides=8, flat=[0.9 if i in (0, n - 1) else deep * r / (r * 0.7 + wide * s(i)) * 1.55 for i in range(n)], up=(0, 0, 1)),
        *[sweep(rail(k), lambda t: 0.024 + 0.016 * math.sin(math.pi * t), "okucie", sides=5) for k in (1, -1)],
    )


def bow_common(k, r):
    P = limb_(k)
    e = P[-1]
    return P, e


def shortbow():
    P, e = bow_common("shortbow", 0.09)
    one = join(
        scaled_limb(P, 0.085, 0.1, "luska", 0.1, 0.68),
        turned([(0.1, 0), (0.15, 0.04), (0.12, 0.12), (0.14, 0.18), (0.08, 0.3)], "okucie", at=(0, 0.26, 0), sides=8),
        thorn(0.24, 0.05, 0.5).turn(z=-52).move(0.08, 0.4, 0),
        # the arrow-shaped nock
        plate(path([(0.02, -0.26), (-0.04, -0.06), (0.1, 0.1), (0.02, 0.42)], [(0.02, 0.42), (-0.16, 0.12), (-0.3, 0.02)], [(-0.3, 0.02), (-0.14, -0.04), (-0.08, -0.26)]), 0.05, "okucie", bevel=0.035)
        .turn(z=36).move(e[0] + 0.04, e[1] - 0.02, 0),
        jewels(0.035, e[0] + 0.0, e[1] + 0.03, 0.05, 1.5).turn(z=36, at=(e[0], e[1], 0)),
        bands_(0.06, 0, 0.07, "okucie").turn(z=44).move(*on_limb(P, 0.8)[0]),
    )
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), strand([(-0.62, -1.4, 0), (-0.62, 1.4, 0)], 0.012, "ciecwa"),
                *[strand([(-0.62, s * 1.4, 0), (-0.48, s * 1.46, 0)], 0.014, "ciecwa") for s in (1, -1)],
                rag(0.4, 2, 24, 30, w=0.8).move(0.1, -0.34, 0))


def bow():
    P, e = bow_common("bow", 0.09)
    mid = lambda t: on_limb(P, t)
    one = join(
        sweep(P, lambda t: 0.09 - 0.045 * t, "okucie", sides=8, flat=0.8, up=(0, 0, 1)),
        # two windows, one on each bend
        *[scaled_limb(P, 0.07, w, m, a, b) for w, m, a, b in ((0.075, "luska", 0.08, 0.42),)],
        *scaled_window(P, 0.055, 0.065, "luskaf", 0.46, 0.84),
        turned([(0.1, 0), (0.15, 0.05), (0.11, 0.14), (0.08, 0.24)], "okucie", at=(0, 0.26, 0), sides=8),
        tendril([(-0.02, 0.34, 0), (-0.13, 0.42, 0), (-0.12, 0.58, 0), (-0.04, 0.56, 0)], 0.04, n=8),
        thorn(0.26, 0.05, -0.5).turn(z=-70).move(*(mid(0.44)[0] + v3(0.02, 0, 0))),
        # the ends hook forwards again
        horn([tuple(P[-3]), tuple(e), (e[0] - 0.16, e[1] + 0.06, 0), (e[0] - 0.22, e[1] + 0.2, 0)], 0.06, "okucie", sides=6, n=9, power=0.5),
        thorn(0.2, 0.035, 0.4).turn(z=-60).move(e[0] + 0.03, e[1] - 0.05, 0),
    )
    x = e[0] - 0.13
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), strand([(x, -1.92, 0), (x, 1.92, 0)], 0.012, "ciecwa"), rag(0.5, 2, 20, 30, w=0.85, k=1).move(0.1, -0.36, 0))


def scaled_window(P, r, wide, mat, frm, to):
    m = 9
    Q = [on_limb(P, frm + (to - frm) * i / (m - 1)) for i in range(m)]
    s = lambda i: math.sin(math.pi * i / (m - 1)) ** 0.7
    rail = lambda k: [p + v3(-d[1], d[0], 0) * k * (r * 0.8 + wide * s(i)) for i, (p, d) in enumerate(Q)]
    return [sweep([p for p, _ in Q], [r * 0.7 + wide * s(i) for i in range(m)], mat, sides=8, flat=[0.9 if i in (0, m - 1) else 0.085 / (r * 0.7 + wide * s(i)) * 0.8 for i in range(m)], up=(0, 0, 1)),
            *[sweep(rail(k), lambda t: 0.02 + 0.014 * math.sin(math.pi * t), "okucie", sides=5) for k in (1, -1)]]


def longbow():
    P, e = bow_common("longbow", 0.08)
    n = 30

    def stem(ph, amp, r0, mat, sides=6):
        out = []
        for i in range(n):
            t = i / (n - 1)
            p, d = on_limb(P, t)
            a = TAU * 2.6 * t + ph
            q = amp * math.sin(math.pi * min(1, t * 1.02 + 0.02)) ** 0.6 * (1 - 0.45 * t)
            out.append(p + v3(-d[1], d[0], 0) * q * math.cos(a) + v3(0, 0, 1) * q * math.sin(a))
        return sweep(out, lambda t: r0 * (1 - 0.6 * t) + 0.004, mat, sides=sides)
    one = join(
        stem(0, 0.085, 0.056, "okucie"), stem(math.pi, 0.085, 0.062, "luskaf"), stem(math.pi / 2, 0.075, 0.026, "stal", 5),
        turned([(0.1, 0), (0.14, 0.04), (0.11, 0.12), (0.12, 0.18), (0.07, 0.32)], "okucie", at=(0, 0.24, 0), sides=8),
        tendril([(0.05, 0.36, 0.03), (0.15, 0.5, 0.05), (0.2, 0.66, 0.02), (0.14, 0.72, 0)], 0.036, n=8),
        thorn(0.24, 0.036, 0.5).turn(z=-30).move(*(on_limb(P, 0.5)[0] + v3(0.05, 0, 0))),
        thorn(0.2, 0.032, 0.5).turn(z=-10).move(*(on_limb(P, 0.78)[0] + v3(0.03, 0, 0))),
        horn([tuple(on_limb(P, 0.93)[0]), tuple(e), (e[0] - 0.05, e[1] + 0.14, 0)], 0.05, "okucie", sides=6, n=6, power=0.6),
    )
    return join(grip(-0.3, 0.3, 0.095), mirror(one, "y"), strand([(-0.52, -2.44, 0), (-0.52, 2.44, 0)], 0.011, "ciecwa"),
                rag(0.55, 2, 16, 24, w=0.8, k=2).move(0.1, -0.36, 0), binding(0.1, 0.12, 2).move(0, -0.36, 0), binding(0.1, 0.12, 2).move(0, 0.36, 0))


# ------------------------------------------------------------------------------------------------ crossbows

def prod_(out, mat, t, bevel, edge="stal"):
    """A crossbow's bow cut from a polygon in (z, y), lying flat: its right half, mirrored."""
    return plate(out, t, mat, bevel=bevel, edge=edge, sharp=False, rim=t * 0.4, strips=8).turn(y=-90)


def crossbow():
    """A hunting piece: a round stock sheathed in snake skin and bound with cloth, a slim engraved bow."""
    P = [(-0.27, -0.66, 0), (-0.2, -0.5, 0), (-0.09, -0.3, 0), (-0.03, -0.12, 0), (-0.03, 0.2, 0), (-0.03, 0.6, 0), (-0.02, 1.3, 0)]
    b = path([(1.0, 0.86), (0.82, 1.14), (0.45, 1.36), (0.0, 1.44)], [(0, 1.44), (-0.45, 1.36), (-0.82, 1.14), (-1.0, 0.86)], [(-1.0, 0.86), (-0.7, 1.04), (-0.4, 1.17), (0.0, 1.22)],
             [(0.0, 1.22), (0.4, 1.17), (0.7, 1.04), (1.0, 0.86)])
    # the ends: a hooked fang back and a barb out
    nock = join(horn([(0.06, 0.98, 0.9), (0.06, 0.84, 1.03), (0.06, 0.74, 1.05), (0.06, 0.62, 0.98)], 0.07, "okucie", sides=6, n=7, flat=0.7),
                thorn(0.26, 0.05, 0.25).turn(y=-90).turn(x=30).move(0.06, 0.84, 1.0))
    return join(
        sweep(curve(P[:4], 7), [0.205, 0.2, 0.18, 0.155, 0.13, 0.112, 0.105], "luska", sides=10, flat=0.72, up=(0, 0, 1)),
        sweep(line((-0.03, -0.14, 0), (-0.03, 0.28, 0), 3), 0.108, "skora", sides=10),
        sweep(line((-0.03, 0.28, 0), (-0.02, 1.2, 0), 5), [0.12, 0.14, 0.14, 0.13, 0.11], "luskaf", sides=10, flat=0.85, up=(0, 0, 1)),
        # the butt plate with its pointed tongue
        fit(turned([(0.9, -0.03), (1.08, 0), (1.06, 0.06), (0.98, 0.1)], "okucie", sides=10), 0.2).scale(0.215, 1, 0.16).turn(z=-18).move(-0.27, -0.68, 0),
        plate(disc(0.21, 10, squash=1), 0.015, "ryta", bevel=0.0).scale(1, 0.74, 1).turn(x=90).turn(z=-18).move(-0.275, -0.705, 0),
        # rail, nose and bolt
        plate(box(0.075, 0.24, 0.13, 1.5), 0.05, "okucie", bevel=0.012, sharp=False, rim=0.04), plate(box(0.125, 0.3, 0.15, 1.46), 0.02, "czern", bevel=0),
        plate(path([(0.13, 1.1), (0.2, 1.3), (0.12, 1.42), (0.1, 1.66)], [(0.1, 1.66), (0.0, 1.5), (-0.1, 1.46)], [(-0.1, 1.46), (-0.17, 1.28), (-0.12, 1.06)]), 0.12, "okucie", bevel=0.045, sharp=False, rim=0.05),
        prod_(b, "ryta", 0.045, 0.018).move(0.06, 0, 0),
        mirror(nock, "z"),
        mirror(binding(0.05, 0.12, 2).turn(x=58).move(0.06, 1.05, 0.84), "z"),
        strand([(0.14, 0.92, 1.0), (0.155, 0.56, 0.0), (0.14, 0.92, -1.0)], 0.014, "ciecwa"),
        turned([(0.018, 0), (0.018, 0.82), (0.045, 0.85), (0, 1.02)], "stal", at=(0.17, 0.58, 0), sides=5),
        # tracery over the skin
        mirror(tendril([(0.05, 0.3, 0.09), (-0.05, 0.42, 0.125), (-0.03, 0.62, 0.13), (0.04, 0.72, 0.115), (0.02, 0.62, 0.12)], 0.024, n=9, sides=4), "z"),
        mirror(tendril([(0.05, 1.08, 0.09), (-0.06, 0.98, 0.115), (-0.04, 0.82, 0.125), (0.03, 0.78, 0.118)], 0.024, n=8, sides=4), "z"),
        # trigger and its curled guard
        sweep(curve([(-0.12, 0.42, 0), (-0.27, 0.36, 0), (-0.3, 0.22, 0), (-0.2, 0.2, 0)], 9), lambda t: 0.024 * (1 - 0.4 * t), "okucie", sides=5),
        tendril([(-0.12, 0.33, 0), (-0.2, 0.31, 0), (-0.23, 0.26, 0)], 0.022, "stal", n=4, sides=4),
        binding(0.125, 0.18, 3).move(-0.03, 0.4, 0), rag(0.4, 3, 78, 30, w=0.9, k=1).turn(y=-90).move(-0.05, 0.43, 0.13),
        binding(0.125, 0.12, 2).move(-0.02, 1.0, 0), rag(0.42, 2, 40, 40, w=0.9, k=0).turn(y=-90).move(-0.04, 1.0, 0.12),
        binding(0.16, 0.1, 2).scale(1, 1, 0.8).turn(z=-22).move(-0.115, -0.34, 0), rag(0.34, 2, -26, 40, w=0.8, k=2).move(-0.26, -0.36, 0),
    )


def heavycrossbow():
    """A siege engine: a square armoured stock, a windlass with two cranks, a deep double bow with claws."""
    y1 = 1.72
    stock = path([(0.12, y1), (0.12, 0.2)], [(0.12, 0.2), (0.07, 0.0), (0.06, -0.3), (0.06, -0.86)], [(0.06, -0.86), (-0.42, -0.8)], [(-0.42, -0.8), (-0.24, -0.4), (-0.12, -0.1), (-0.16, 0.3)], [(-0.16, 0.3), (-0.18, 1.5)], [(-0.18, 1.5), (-0.1, y1)])
    b = path([(1.22, 1.02), (1.16, 1.36), (0.8, 1.62), (0.4, 1.68), (0.0, 1.62)], [(0, 1.62), (-0.4, 1.68), (-0.8, 1.62), (-1.16, 1.36), (-1.22, 1.02)],
             [(-1.22, 1.02), (-0.98, 1.26), (-0.72, 1.38), (-0.4, 1.42), (0.0, 1.34)], [(0.0, 1.34), (0.4, 1.42), (0.72, 1.38), (0.98, 1.26), (1.22, 1.02)])
    slab = lambda x0, y0, x1, y2, z, mat="okucie", bv=0.025: plate(box(x0, y0, x1, y2), z, mat, bevel=bv, sharp=False, rim=z - bv)
    crank = join(sweep([v3(0, 0.62, 0.18), v3(0, 0.62, 0.4), v3(-0.12, 0.36, 0.44), v3(-0.12, 0.36, 0.72)], 0.03, "okucie", sides=6),
                 turned([(0.04, 0), (0.06, 0.03), (0.05, 0.2), (0.06, 0.23), (0.03, 0.26), (0, 0.33)], "czern", axis=(0, 0, 1), at=(-0.12, 0.36, 0.5), sides=7),
                 ball(0.055, "okucie", at=(0, 0.62, 0.41), sides=7, rings=5))
    return join(
        plate(stock, 0.115, "drzewce", bevel=0.03, sharp=False, rim=0.085),
        sweep(line((-0.03, -0.22, 0), (-0.03, 0.28, 0), 3), 0.125, "skora", sides=10).scale(0.9, 1, 0.86, at=(-0.03, 0, 0)),
        # snake skin and steel plates round the butt
        plate(path([(0.075, -0.26), (0.075, -0.62)], [(0.075, -0.62), (-0.32, -0.62)], [(-0.32, -0.62), (-0.24, -0.38), (-0.165, -0.26)], [(-0.165, -0.26), (0.075, -0.26)]), 0.125, "luska", bevel=0),
        slab(-0.38, -0.7, 0.085, -0.6, 0.14), slab(-0.18, -0.28, 0.08, -0.22, 0.135),
        plate(poly([(0.1, -0.76), (0.1, -0.88), (-0.2, -0.86), (-0.48, -0.94), (-0.42, -0.74)]), 0.15, "okucie", bevel=0.035, sharp=False, rim=0.115),
        jewels(0.05, -0.14, -0.81, 0.148, 1.4),
        # stepped armour before the windlass
        *[slab(-0.19 + 0.012 * i, 0.3 + 0.075 * i, 0.14 + 0.012 * i, 0.38 + 0.075 * i, 0.13 + 0.01 * i, "okucie" if i % 2 else "czern") for i in range(3)],
        # the drum bound with purple rope between toothed cheeks
        turned([(0.13, -0.15), (0.155, -0.1), (0.14, -0.05), (0.158, 0), (0.14, 0.05), (0.155, 0.1), (0.13, 0.15)], "tkanina", axis=(0, 0, 1), at=(0.09, 0.62, 0), sides=10),
        mirror(plate(star(9, 0.215, 0.17), 0.03, "okucie", bevel=0.015).move(0.09, 0.62, 0.17), "z"),
        mirror(crank.move(0.09, 0, 0), "z"),
        slab(-0.19, 0.5, 0.0, 0.76, 0.15),
        # rail and nose
        slab(0.11, 0.78, 0.17, 1.8, 0.055, bv=0.012), plate(box(0.165, 0.8, 0.185, 1.78), 0.02, "czern", bevel=0),
        slab(-0.2, 1.36, 0.14, 1.64, 0.17, bv=0.04),
        plate(poly([(-0.14, 1.6), (0.16, 1.6), (0.12, 1.8), (0.02, 1.92), (-0.08, 1.8)]), 0.13, "stal", bevel=0.05, sharp=False, rim=0.05),
        prod_(b, "ryta", 0.075, 0.035).move(0.04, 0, 0),
        mirror(horn([(0.04, 1.3, 1.1), (0.04, 1.02, 1.22), (0.04, 0.84, 1.18), (0.04, 0.72, 1.06)], 0.085, "okucie", sides=6, n=7, flat=0.8), "z"),
        mirror(thorn(0.26, 0.06, 0.3).turn(y=-90).turn(x=42).move(0.04, 1.16, 1.2), "z"),
        mirror(bands_(0.1, 0, 0.09, "okucie").turn(x=-108).scale(1, 1, 1).move(0.04, 1.52, 0.7), "z"),
        strand([(0.17, 1.0, 1.2), (0.195, 0.84, 0.0), (0.17, 1.0, -1.2)], 0.018, "ciecwa"),
        turned([(0.022, 0), (0.022, 0.9), (0.06, 0.94), (0, 1.14)], "stal", at=(0.205, 0.84, 0), sides=5),
        sweep(curve([(-0.14, 0.5, 0), (-0.32, 0.42, 0), (-0.34, 0.22, 0), (-0.22, 0.17, 0)], 9), 0.024, "okucie", sides=5),
        tendril([(-0.14, 0.37, 0), (-0.23, 0.34, 0), (-0.26, 0.28, 0)], 0.026, "stal", n=4, sides=4),
        rag(0.42, 3, 52, 34, w=1.0, k=0).turn(y=-90).move(-0.02, 0.6, 0.17), rag(0.42, 2, -24, 36, w=0.9, k=1).move(-0.26, -0.4, 0),
        binding(0.2, 0.09, 2).scale(1, 1, 0.68).turn(z=-10).move(-0.09, -0.42, 0),
    )


# ------------------------------------------------------------------------------------------------ the other hand

def shield_outline():
    right = [(0.0, 1.12), (0.2, 0.93), (0.44, 0.84), (0.7, 0.86)], [(0.7, 0.86), (0.76, 0.4), (0.66, -0.12), (0.42, -0.52), (0.0, -0.84)]
    return path(*right, *[[(-x, y) for x, y in p[::-1]] for p in right[::-1]])


def shield():
    o = shield_outline()

    def bulge(V):
        k = np.clip(1 - (V[:, 0] / 0.8) ** 2, 0, 1) * np.clip(1 - ((V[:, 1] - 0.15) / 1.2) ** 2, 0, 1)
        V[:, 2] = np.where(V[:, 2] > 0.0, V[:, 2] + 0.17 * k, V[:, 2])
        return V
    face = plate(o.buffer(-0.09), 0.055, "tarcza", bevel=0.02, sharp=False, rim=0.03, strips=9).warp(bulge)
    frame = plate(o.difference(o.buffer(-0.12)), 0.09, "okucie", bevel=0.03, sharp=False, rim=0.05, strips=7).warp(bulge)
    # the serpent: up from the point in three bends
    # (the bends lie on the bulge, `bulge` lifts them with the face)
    S = curve([(0.1, -0.56, 0), (0.0, -0.4, 0), (0.16, -0.3, 0), (0.36, -0.22, 0), (0.34, -0.02, 0), (0.08, 0.03, 0), (-0.2, 0.1, 0), (-0.26, 0.3, 0), (-0.06, 0.4, 0), (0.18, 0.46, 0), (0.24, 0.66, 0), (0.04, 0.78, 0), (-0.14, 0.7, 0)], 32)
    r = lambda t: 0.025 + 0.085 * min(1, t * 2.4)
    body = sweep([p + v3(0, 0, 0.09) for p in S], r, "wazf", sides=8, flat=0.8, up=(0, 0, 1)).warp(bulge)
    belly = sweep([p + v3(0, 0, 0.125) + unit(np.cross(unit(b - a), v3(0, 0, 1))) * 0.03 * 0 for p, a, b in zip(S[2:-2:2], S[1:-3:2], S[3:-1:2])], lambda t: 0.012 + 0.05 * min(1, t * 2.4), "luskaf", sides=5, flat=0.9,
                  up=(0, 0, 1)).warp(bulge)
    turn_ = lambda p, d: np.cross(d, v3(0, 0, 1)) * (1 if p[1] < 0.0 or p[1] > 0.45 else 1)
    thorns = spines([p + v3(0, 0, 0.09) for p in S], 0.13, 0.1, turn_, every=2, start=15, stop=2).warp(bulge)
    head = snakehead(0.56, "wazf").turn(z=112).scale(1, 1, 0.8)
    head = head.scale(1, 1, 1).move(-0.16, 0.68, 0.24)
    finial = join(turned([(0.05, -0.02), (0.075, 0.03), (0.045, 0.08), (0.03, 0.1), (0, 0.2)], "okucie", sides=6))
    post = join(sweep(line((0, -0.2, 0), (0, 0.2, 0), 3), 0.035, "okucie", sides=6), finial.copy(twin=False).move(0, 0.18, 0), finial.copy().turn(z=180).move(0, -0.18, 0))
    m = join(
        face, frame, body, belly, thorns, head,
        plate(poly([(0, 1.17), (0.1, 1.0), (0.06, 0.78), (0, 0.66), (-0.06, 0.78), (-0.1, 1.02)]), 0.05, "okucie", bevel=0.04).move(0, 0, 0.13),
        mirror(post.scale(1.35, 1, 1.35).turn(z=-2).move(0.72, 0.62, 0.08)), mirror(finial.copy(twin=False).turn(z=-125).move(0.63, -0.1, 0.06)),
        # the point: a hanging blade and swags of cloth
        plate(poly([(0, -0.52), (0.07, -0.68), (0.16, -0.74), (0.05, -0.8), (0, -1.06), (-0.05, -0.8), (-0.16, -0.74), (-0.07, -0.68)]), 0.05, "okucie", bevel=0.04).move(0, 0, 0.12),
        jewel(0.04, 1.6).move(0, -0.74, 0.165),
        *[tongue(k).scale(1.7, l, 0.55).turn(z=a).move(x, y, 0.03) for k, l, a, x, y in ((0, 0.62, 6, 0.3, -0.56), (1, 0.66, 2, 0.14, -0.7), (2, 0.6, -4, -0.12, -0.7), (0, 0.55, -10, -0.32, -0.52), (3, 0.6, 0, 0.0, -0.76),
                                                                                (4, 0.5, 10, 0.44, -0.46), (5, 0.46, -10, -0.46, -0.44))],
    )
    lo = m.V[:, 2].min()
    m.V[:, 2] = np.maximum(m.V[:, 2], -0.06)
    return m.turn(y=90)


def quiver():
    r = lambda t: 0.235 + 0.085 * t
    ry = lambda y: r((y + 1.2) / 1.85)
    body = sweep(line((0, -1.16, 0), (0, 0.65, 0), 7), r, "hebel", sides=12, flat=0.78, up=(1, 0, 0), caps=(True, False))

    def on(piece, grow=0.012):
        """A piece cut in XY (x = along Z), wrapped on the +Z flank... and round it."""
        def f(V):
            a = V[:, 0] / 0.29
            q = np.array([ry(y) for y in V[:, 1]]) + V[:, 2] + grow
            return np.stack([-q * 0.78 * np.sin(a), V[:, 1], q * np.cos(a)], 1)
        return piece.warp(f).flip()  # the wrap mirrors it
    win = lens(0.23, 0.5, 8, 1.3)
    lip = path([(-0.46, 0.66), (-0.46, 0.44)], [(-0.46, 0.44), (-0.3, 0.42), (-0.12, 0.3), (0, 0.04)], [(0, 0.04), (0.12, 0.3), (0.3, 0.42), (0.46, 0.44)], [(0.46, 0.44), (0.46, 0.66)], [(0.46, 0.66), (-0.46, 0.66)])
    boot = path([(-0.46, -1.16), (-0.46, -0.98)], [(-0.46, -0.98), (-0.3, -0.98), (-0.12, -0.86), (0, -0.62)], [(0, -0.62), (0.12, -0.86), (0.3, -0.98), (0.46, -0.98)], [(0.46, -0.98), (0.46, -1.16)], [(0.46, -1.16), (-0.46, -1.16)])
    moon = plate(poly([(p[0], p[1]) for p in arc((0, 0, 0), 0.09, 130, 410, 10)] + [(p[0], p[1]) for p in arc((0.0, 0.035, 0), 0.07, 390, 150, 8)]), 0.02, "stal", bevel=0.012)
    flank = join(
        on(plate(win.buffer(0.045).difference(win), 0.03, "okucie", bevel=0.014, sharp=False, rim=0.012, strips=3).move(0, -0.32, 0)),
        on(plate(win, 0.014, "luskaf", bevel=0, strips=5).move(0, -0.32, 0)),
        on(plate(lip, 0.028, "okucie", bevel=0.02, sharp=False, rim=0.012, strips=4)), on(plate(boot, 0.028, "okucie", bevel=0.02, sharp=False, rim=0.012, strips=4)),
        on(moon.move(0, 0.42, 0.03)), jewel(0.04, 1.7).move(0, 0.2, ry(0.2) + 0.02),
        ball(0.03, "kiel", at=(0, -0.32, ry(-0.32) + 0.02), sides=6, rings=4).scale(1, 1, 1),
    )
    arrow = join(sweep(line((0, 0.3, 0), (0, 1.06, 0), 2), 0.018, "drzewce", sides=4),
                 ring(plate(poly([(0.0, 0.74), (0.09, 0.82), (0.1, 1.08), (0.0, 1.02)]), 0.008, "tkanina", bevel=0), 3), thorn(0.13, 0.026, 0.0, "kiel").move(0, 1.05, 0))
    spots = ((0, 0, 0.14), (0.12, 0.1, 0.02), (-0.11, 0.12, 0.08), (0.11, -0.13, 0.1), (-0.12, -0.1, 0.0), (0.01, 0.22, 0.04))
    return join(
        body, plate(disc(0.27, 12), 0.01, "czern", bevel=0).turn(x=90).scale(0.8, 1, 1).move(0, 0.6, 0),
        torus(0.325, 0.035, "okucie", at=(0, 0.66, 0), n=14, sides=5).scale(0.8, 1, 1), torus(0.25, 0.03, "okucie", at=(0, -1.0, 0), n=12, sides=4).scale(0.8, 1, 1),
        turned([(0, -0.13), (0.1, -0.12), (0.2, -0.05), (0.245, 0.04), (0.24, 0.1)], "okucie", at=(0, -1.16, 0), sides=10).scale(0.8, 1, 1),
        *mirrored_flanks(flank),
        copies(arrow, [lambda c, p=p: c.turn(x=p[1] * 24, z=-p[0] * 24).move(p[0], p[2] - 0.02, p[1]) for p in spots]),
        rag(0.75, 3, 0, 34, k=1).turn(y=-90).move(0, 0.42, 0.34).turn(y=62), rag(0.65, 1, 0, 34, k=2).turn(y=-90).move(0, 0.42, 0.34).turn(y=242),
    )


def mirrored_flanks(f):
    return f, f.copy().turn(y=180)


def tome():
    W, H, D = 0.41, 0.53, 0.13
    board_ = plate(box(-W, -H, W, H), 0.032, "hebel", bevel=0.016, sharp=False, rim=0.02)
    corner = plate(path([(W + 0.012, H + 0.012), (W - 0.27, H + 0.012)], [(W - 0.27, H + 0.012), (W - 0.18, H - 0.05), (W - 0.15, H - 0.12)], [(W - 0.15, H - 0.12), (W - 0.09, H - 0.09)], [(W - 0.09, H - 0.09), (W - 0.12, H - 0.15)],
                        [(W - 0.12, H - 0.15), (W - 0.05, H - 0.18), (W + 0.012, H - 0.27)]), 0.02, "okucie", bevel=0.014, sharp=False, rim=0.008)
    win = lens(0.15, 0.31, 6, 1.0)
    pts = []
    for i in range(16):  # the thorny frame round the window
        a = TAU * i / 16
        k = 1.62 if i in (0, 8) else 1.36 if i in (4, 12) else (1.5 if i % 2 == 0 else 1.18)
        c, s = math.cos(a), math.sin(a)
        rr = 1 / (abs(c) / 0.17 + abs(s) / 0.33) * (1 + 0.32 * abs(math.sin(2 * a)))
        pts.append((c * rr * k, s * rr * k))
    face = join(
        mirror(mirror(corner, "x"), "y"),
        plate(poly(pts).difference(win), 0.034, "okucie", bevel=0.016, sharp=False, rim=0.012),
        plate(win, 0.02, "luska", bevel=0),
        plate(poly([(0, 0.13), (0.035, 0.03), (0.08, 0), (0.035, -0.03), (0, -0.13), (-0.035, -0.03), (-0.08, 0), (-0.035, 0.03)]), 0.036, "okucie", bevel=0.016),
        jewel(0.026, 1.4).move(0, 0, 0.034),
    )
    # a snake's teeth stitched along the hinge
    teeth = copies(horn([(0, 0, 0), (0.05, 0.01, 0.035), (0.1, -0.03, 0.012)], 0.02, "kiel", sides=5, n=5), [dict(move=(-W + 0.045, y, D + 0.03)) for y in (-0.36, -0.2, -0.04, 0.12, 0.28)])
    return join(
        board_.move(0, 0, D), board_.copy().turn(y=180).move(0, 0, -D),
        plate(box(-W + 0.03, -H + 0.035, W - 0.05, H - 0.035), D - 0.025, "kartki", bevel=0),
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.032, "skora", sides=10, flat=1),
        copies(bands_(D + 0.034, 0, 0.1, "okucie", sides=10), [dict(move=(-W, y, 0)) for y in (-0.44, -0.15, 0.15, 0.44)]),
        face.move(0, 0, D + 0.03), face.copy().turn(y=180).move(0, 0, -D - 0.03),
        teeth, teeth.copy().scale(1, 1, -1),
        # the clasp: a strap with a thorned buckle
        plate(box(W - 0.1, -0.075, W + 0.05, 0.075), D + 0.05, "skora", bevel=0.02, sharp=False, rim=D + 0.03),
        plate(poly([(0.13, 0), (0.24, 0.05), (0.3, 0.12), (0.44, 0.1), (0.44, -0.1), (0.3, -0.12), (0.24, -0.05)]), 0.02, "okucie", bevel=0.018, sharp=False, rim=0.008).move(0, 0, D + 0.055),
        jewel(0.032, 1.0).move(W - 0.05, 0, D + 0.072),
        # the bookmark hangs below the spine
        tongue(0).scale(0.55, 0.24, 0.5).move(-0.3, -H + 0.04, 0.05), tongue(1).scale(0.5, 0.2, 0.5).move(-0.24, -H + 0.04, 0.03),
    )


def orb():
    c = (0, 0.09, 0)
    R = 0.265
    B = []
    for i in range(22):  # round the foot of the orb, up its back
        t = i / 21
        a = math.radians(40 - 400 * t)
        B.append((0.335 * math.cos(a), -0.2 + 0.14 * t + 0.07 * t ** 3, 0.335 * math.sin(a)))
    a = math.radians(-360)
    B = B[:19]
    last = B[-1]
    B += [(0.2, 0.06, 0.32), (0.02, 0.2, 0.36), (-0.14, 0.34, 0.24), (-0.14, 0.42, 0.06), (-0.02, 0.415, -0.05)]
    body = curve(B, 46)
    r = lambda t: (0.02 + 0.06 * min(1, t * 4)) * (1 - 0.12 * max(0, t - 0.7) / 0.3)
    skirt = [tongue(k).scale(0.9, 0.27 if k != 1 else 0.22, 0.4).turn(y=-90).move(0.345, -0.235, 0).turn(y=q) for q, k in ((20, 0), (52, 1), (-28, 2), (-62, 0), (100, 2), (150, 0), (200, 1), (250, 2))]
    thornleaf = plate(poly([(-0.07, -0.1), (0.07, -0.1), (0.11, 0.05), (0.05, 0.04), (0, 0.17), (-0.05, 0.04), (-0.11, 0.05)]), 0.018, "okucie", bevel=0.02)
    head = snakehead(0.36).turn(z=-112).move(0.0, 0.0, 0).turn(y=18).move(0.07, 0.43, -0.09)
    m = join(
        turned([(0, -0.42), (0.38, -0.42), (0.39, -0.385), (0.34, -0.36), (0.325, -0.25), (0.36, -0.225), (0.35, -0.2), (0.24, -0.18), (0.2, -0.1)], "ryta", sides=16),
        torus(0.375, 0.02, "okucie", at=(0, -0.395, 0), n=18, sides=4), torus(0.35, 0.018, "okucie", at=(0, -0.225, 0), n=18, sides=4),
        ball(R, "kula", at=c, sides=18, rings=12),
        ring(thornleaf.turn(x=16).move(0, -0.12, 0.27), 6, start=0),
        sweep(body, r, "waz", sides=8),
        spines(body, 0.09, 0.07, lambda p, d: v3(p[0], (p[1] - 0.1) if p[1] > 0.1 else 0, p[2]), every=2, start=26, stop=1),
        head, *skirt,
        *[jewel(0.032, 1.6).turn(y=90).move(0.35, -0.3, 0).turn(y=q) for q in (0, 72, 144, 216, 288)],
    )
    return m.scale(0.86)


def relic():
    """A small shrine: arcades with violet glass, a vaulted lid, a handle of snake skin."""
    X, Z, y0, y1 = 0.25, 0.4, -0.5, -0.06
    arch = lambda w, h: poly([(-w, -h), (-w, h * 0.25), (-w * 0.62, h * 0.7), (0, h), (w * 0.62, h * 0.7), (w, h * 0.25), (w, -h)])
    ym = (y0 + y1) / 2
    hh = (y1 - y0) / 2 - 0.03

    def wall(half, n):
        w = half / n
        holes = unary_union([shapely.affinity.translate(arch(w * 0.66, hh * 0.78), -half + w * (2 * i + 1), -0.01) for i in range(n)])
        g = plate(box(-half, -hh, half, hh).difference(holes), 0.024, "okucie", bevel=0.012, sharp=False, rim=0.01)
        bars = [plate(unary_union([disc(0.035, 8), box(-0.028, -0.17, 0.028, 0)]).intersection(box(-0.05, -0.15, 0.05, 0.1)), 0.012, "czern", bevel=0.008).move(-half + w * (2 * i + 1), 0.02, -0.004) for i in range(n)]
        return join(g, *bars)
    front, end = wall(Z - 0.03, 4), wall(X - 0.03, 2)
    post = join(sweep(line((0, y0 - 0.0, 0), (0, y1 + 0.02, 0), 2), 0.042, "okucie", sides=6),
                turned([(0.045, 0), (0.06, 0.02), (0.035, 0.05), (0.035, 0.08), (0, 0.17)], "okucie", at=(0, y1, 0), sides=6),
                turned([(0.06, 0.04), (0.065, 0), (0.035, -0.04), (0, -0.09)], "okucie", at=(0, y0, 0), sides=6))
    # the lid: a pointed vault along Z
    lid = [(-X - 0.02, 0), (-X, 0.09), (-X * 0.66, 0.19), (0, 0.25), (X * 0.66, 0.19), (X, 0.09), (X + 0.02, 0)]
    P = [(0, y1, -Z), (0, y1, Z)]
    vault = plate(poly(lid), Z, "ryta", bevel=0.05, sharp=False, rim=Z - 0.05).move(0, y1, 0)
    rib = plate(poly([(x * 1.06, y * 1.08 + 0.004) for x, y in lid]).difference(poly([(x * 0.9, y * 0.86 - 0.01) for x, y in lid])), 0.022, "okucie", bevel=0.012, sharp=False, rim=0.01)
    hy = y1 + 0.24
    handle = curve([(0, hy + 0.14, -0.26), (0, hy + 0.24, -0.18), (0, hy + 0.285, 0), (0, hy + 0.24, 0.18), (0, hy + 0.14, 0.26)], 11)
    return join(
        plate(box(-X, y0, X, y1), Z, "szklo", bevel=0).scale(0.95, 1, 0.965),
        front.copy(twin=False).turn(y=90).move(X - 0.005, ym, 0), front.copy().turn(y=-90).move(-X + 0.005, ym, 0),
        end.copy(twin=False).move(0, ym, Z - 0.005), end.copy().turn(y=180).move(0, ym, -Z + 0.005),
        *[plate(box(-X - q, a, X + q, b), Z + q, "okucie", bevel=0.012, sharp=False, rim=Z + q - 0.012) for a, b, q in ((y0 - 0.02, y0 + 0.04, 0.035), (y1 - 0.045, y1 + 0.02, 0.035))],
        copies(post, [dict(move=(x * (X + 0.015), 0, z * (Z + 0.015))) for x in (1, -1) for z in (1, -1)]),
        vault, copies(rib, [dict(move=(0, y1, z)) for z in (-0.39, -0.15, 0.15, 0.39)]),
        # the great stone on the lid's front, thorns round it, the lock below
        join(jewel(0.09, 1.2, "blask"), ball(0.085, "blask", sides=10, rings=6).scale(1, 1.2, 0.75)).turn(x=-32).turn(y=90).move(X * 0.8, y1 + 0.14, 0),
        ring(thorn(0.09, 0.022, 0.3).move(0, 0.115, 0), 7, axis="z").turn(x=-32).turn(y=90).move(X * 0.8, y1 + 0.14, 0),
        plate(poly([(0, 0.12), (0.07, 0.06), (0.05, 0.0), (0.075, -0.06), (0, -0.17), (-0.075, -0.06), (-0.05, 0.0), (-0.07, 0.06)]), 0.025, "okucie", bevel=0.02).turn(y=90).move(X + 0.045, y1 - 0.03, 0),
        jewel(0.024, 1.6).turn(y=90).move(X + 0.066, y1 - 0.03, 0),
        # the handle on two pillars
        mirror(turned([(0.055, -0.1), (0.06, 0.0), (0.035, 0.03), (0.032, 0.1), (0.05, 0.13), (0.045, 0.18), (0, 0.24)], "okucie", at=(0, hy, 0.27), sides=7), "z"),
        sweep(handle, 0.048, "luskaf", sides=8), mirror(bands_(0.05, 0, 0.05, "okucie", sides=8).turn(x=62).move(0, hy + 0.21, 0.215), "z"),
        ball(0.04, "tkanina", at=(0.03, hy + 0.16, 0.3), sides=6, rings=4),
        *[tongue(k).scale(0.95, l, 0.6).turn(y=-90).turn(x=a).move(0.05, hy + 0.17, 0.3) for k, l, a in ((0, 0.62, -20), (1, 0.5, -34), (2, 0.56, -9))],
    )


# ------------------------------------------------------------------------------------------------ rarity

def spur_(mat):
    """A sickle of the ritual with a barb on its back."""
    p = poly([(-0.06, 0), (-0.15, 0.3), (-0.29, 0.4), (-0.16, 0.48), (-0.05, 0.76), (0.4, 1.0), (0.13, 0.72), (0.0, 0.32), (0.06, 0)])
    return plate(p, 0.055, mat, bevel=0.04)




MOTIF = dict(spur=lambda: spur_("okucie"), noble=lambda: spur_("fiolet"), trim="okucie", gem="krysztal", glow="blask", cloth="tkanina")
SPOTS = {
    "sword1h": dict(blade=SWORD[5:], guard=0.47, r=0.095, neck=0.33, guard_t=0.1),
    "saber1h": dict(blade=saber_stations(), guard=0.44, r=0.1, neck=0.33),
    "sword2h": dict(blade=SWORD2[3:], guard=1.07, r=0.095, neck=0.9, guard_t=0.11),
    "axe1h": dict(socket=1.42, r=0.1, cheek=0.14), "mace1h": dict(socket=1.1, r=0.1), "flail1h": dict(socket=0.9, r=0.1, centre=FLAIL, R=0.42),
    "scepter": dict(socket=1.08, r=0.09), "wand": dict(socket=0.98, r=0.065), "axe2h": dict(socket=2.24, r=0.1, hands=1.0, cheek=0.21),
    "hammer2h": dict(socket=2.54, r=0.1, hands=1.0, cheek=0.345), "spear2h": dict(socket=2.7, r=0.085, hands=1.0), "staff": dict(socket=2.44, r=0.09, hands=0.6),
    "runestaff": dict(socket=2.2, r=0.09, hands=0.6), "holystaff": dict(socket=2.46, r=0.09, hands=0.6, wings=90),
    "shortbow": dict(limb=limb_("shortbow"), r=0.095, string=(-0.62, 1.4)), "bow": dict(limb=limb_("bow"), r=0.095, string=(-0.55, 1.92)),
    "longbow": dict(limb=limb_("longbow"), r=0.1, string=(-0.52, 2.44)),
    "crossbow": dict(front=1.5, tip=(0.06, 0.95, 0.95), top=0.15, butt=0.145), "heavycrossbow": dict(front=1.8, tip=(0.05, 1.2, 1.15), top=0.19, butt=0.15),
    "shield": dict(outline=[(-p[0], p[1]) for p in shield_outline().exterior.coords], middle=(0.0, 0.2)),
    "quiver": dict(rim=0.52), "orb": dict(rim=-0.26), "relic": dict(rim=-0.31, sink=0.99),
}
