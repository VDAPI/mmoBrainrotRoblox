"""The world boss Hrimvald, forefather of the frost giants (tier 100): five named trophies. What tells them from every other ice: the
giant himself. His crown of broken ice on a band of black iron stands on each of them, his white beard hangs in plaits with rune beads,
and his barrow gives the stone: old grey vault blocks, ribbed horns with frozen tips, glowing runes. The ice is black in its depth and
white only where it broke. Spur of the ornaments: the barrow's stone horn with a frozen tip; the noble one is a tine of his crown.
The runes are invented (tines, lozenges, steps): none is a letter of a real alphabet."""
import math

from geo import *
from mats import *

TIER = 100
IDS = {"axe2h": "unique_hrimvald_axe", "longbow": "unique_hrimvald_bow", "staff": "unique_hrimvald_staff", "holystaff": "unique_hrimvald_crozier",
       "shield": "unique_hrimvald_shield"}
ORDER = ("axe2h", "longbow", "staff", "holystaff", "shield")
MATS = {
    "czlod": gem("#102a3e", lo="#040a13", core="#3a88b4", veins=0.4, rough=0.55, scale=1.5),
    "lod": gem("#62a9ce", lo="#1d5278", core="#d8f4ff", veins=0.35, rough=0.14, scale=1.6),
    "bialy": gem("#c4e8f7", lo="#79b7d8", core="#ffffff", veins=0.4, rough=0.2, scale=1.4),
    "brzeg": gem("#8fc9e4", lo="#4b93ba", core="#ddf5ff", veins=0.3, rough=0.18, scale=1.6),
    "runa": gem("#7be6ff", lo="#39b4ee", core="#f2fdff", veins=0.5, scale=0.8),
    "kamien": stone("#7c8b99", lo="#37424e", wear="#c3d3de", cracks=0.35),
    "plyta": stone("#36424f", lo="#141b24", wear="#8ea5b6", cracks=0.4, rough=0.6),
    "twarz": stone("#647f97", lo="#24384b", wear="#bfd8e8", cracks=0.12),
    "zelazo": metal("#2f3a46", lo="#0a0f15", wear="#a9c3d4", edge="#d9edf8", hammer=0.8, rough=0.42),
    "pas": metal("#465563", lo="#0a1017", wear="#c9deea", engrave=0.9, pattern="runes", scale=0.55, rough=0.4),
    "szron": metal("#a3b9c9", lo="#34495c", wear="#f6fcff", edge="#ffffff", hammer=0.5, rough=0.36, metallic=0.5),
    "wlosy": fur("#e2ebf2", lo="#8398ac", wear="#ffffff"),
    "skora": leather("#26303a", lo="#080c11", wear="#71879a", wrap=0.13, grain=0.4),
}
for _k, _d in dict(czlod=0.8, lod=0.8, bialy=0.7, runa=0.7, kamien=0.85, plyta=1.0, twarz=1.6, zelazo=0.7, pas=1.2, szron=0.85, wlosy=0.75, brzeg=0.8, skora=0.5).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ small parts

def pale(t):
    return 1 - 0.6 * t


def both(m):
    """On both faces (+-Z)."""
    return join(m, m.copy().turn(y=180))


def slab(p, t, mat, b=0.025, **kw):
    """A plate with walls: chamfer b."""
    return plate(p, t, mat, bevel=b, sharp=False, rim=t - b * 0.8, **kw)


def along(P, t):
    """Point and direction at the share t of the length of a path."""
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(t + 0.02) - f(t - 0.02)), al[-1]


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def bead(r=0.1, h=0.16):
    """A bead of the giant's beard: engraved iron between two rims. Round the Y axis, its middle at 0."""
    return turned([(r * 0.9, -h / 2), (r * 1.32, -h * 0.42), (r * 1.18, -h * 0.22), (r * 1.18, h * 0.22), (r * 1.32, h * 0.42), (r * 0.9, h / 2)],
                  "pas", sides=8, e=0.85)


@shared
def _tine(kind):
    """A tine of the crown, 1 high along +Y: black in its root, white where it broke; a splinter clings to its -X side."""
    root, mid, top = dict(dark=("czlod", "czlod", "lod"), full=("czlod", "lod", "bialy"), light=("lod", "lod", "bialy"))[kind]
    m = sweep([v3(0, -0.06, 0), v3(0.01, 0.3, 0), v3(-0.015, 0.66, 0), v3(0.05, 1, 0)], [0.13, 0.175, 0.125, 0], root, sides=5, flat=0.72, smooth=False, e=0.5)
    s = sweep([v3(-0.08, -0.04, 0), v3(-0.13, 0.26, 0), v3(-0.2, 0.58, 0)], [0.09, 0.1, 0], root, sides=4, flat=0.8, smooth=False, e=0.5)
    m = join(m, s)
    m.paint(mid, lambda p: p[1] > 0.3)
    m.paint(top, lambda p: p[1] > 0.62)
    return m


def tine(h, fat=1.0, kind="full", left=False):
    return _tine(kind).scale(h * fat, h, h * fat).turn(y=180 if left else 0)


CROWN = (1.0, 0.58, 0.8, 0.5, 0.92, 0.62, 0.74)


def crown(r, h, lean=10, n=7, kind="full", start=0.0, band=0.13, fat=1.0, squash=1.0):
    """Hrimvald's crown: a band of rune iron with teeth, uneven tines of broken ice standing in it. Its foot at y = 0."""
    out = [turned([(r * 0.86, 0), (r * 1.04, 0.01), (r * 1.08, 0.3 * band), (r * 1.0, 0.36 * band), (r * 1.05, 0.9 * band), (r * 1.13, band), (r * 0.9, band * 1.02)], "pas", sides=12, e=0.85)]
    for i in range(n):
        q = tine(h * CROWN[i % 7], fat, kind, left=i % 2 > 0).turn(y=90).turn(z=-lean * (0.7 + 0.6 * ((i * 3) % 4) / 3)).move(r * 0.93, band * 0.8, 0)
        out.append(q.turn(y=start + 360 / n * i))
    m = join(*out)
    return m.scale(1, 1, squash) if squash != 1 else m


@shared
def stonehorn(l=1.0, r=0.14, bend=0.42, n=8, white="lod", rib=0.12, sides=6):
    """The horn of the barrow's stone kings along +Y, its tip hooked to +X and frozen; ribs stand off it."""
    P = curve([(0, -0.05 * l, 0), (-bend * 0.5 * l, 0.34 * l, 0), (-bend * 0.35 * l, 0.72 * l, 0), (0.1 * l, l, 0)], n)
    m = sweep(P, lambda t: 0 if t > 0.999 else r * (1 - t) ** 0.62 * (1 + rib if int(round(t * (n - 1))) % 2 and t < 0.65 else 1 - rib * 0.8), "kamien", sides=sides, smooth=False, e=0.8)
    lim = float(P[int(n * 0.68)][1])
    return m.paint(white, lambda p: p[1] > lim) or m


@shared
def plait(l, r=0.05, turns=None, tail=True, two="wlosy"):
    """A plait of the beard hanging down from the origin: two locks wound round each other, a rune bead, a loose end."""
    turns = turns or l / (r * 6.5)
    n = max(6, int(turns * 5))
    body = l * (0.72 if tail else 1.0)
    out = []
    for a in (0, 180):
        out.append(sweep([v3(r * 0.62 * math.cos(math.radians(a + 360 * turns * i / n)), -body * i / n, r * 0.62 * math.sin(math.radians(a + 360 * turns * i / n))) for i in range(n + 1)],
                         lambda t: r * (0.85 - 0.25 * t), "wlosy" if a == 0 else two, sides=5))
    if tail:
        out += [bead(r * 0.95, r * 2.2).move(0, -body, 0), horn([(0, -body, 0), (0.01, -body - 0.12 * l, 0), (r * 0.9, -l, 0)], r * 0.95, "wlosy", sides=5, n=5, power=0.6)]
    return join(*out)


@shared
def caged(r=0.13, neck=0.1):
    """A pommel: a lump of glowing ice in four iron claws, from the origin down."""
    c = -r - 0.08
    claw_ = horn([(neck * 1.0, 0.0, 0), (r * 1.3, c + r * 0.5, 0), (r * 1.25, c - r * 0.5, 0), (r * 0.25, c - r * 1.55, 0)], 0.05, "szron", sides=4, n=7, power=0.45, e=pale)
    return join(turned([(neck * 0.9, 0.06), (neck * 1.5, 0.04), (neck * 1.55, -0.05), (neck * 0.8, -0.1)], "pas", sides=9, e=0.85),
                turned([(0, c - r * 1.15), (r * 0.8, c - r * 0.45), (r, c + r * 0.25), (r * 0.5, c + r * 0.95)], "runa", sides=6, smooth=False), ring(claw_, 4, start=45))


def rope(a, b, r, mats, turns, sides=5, n=None, fat=0.62, taper=None):
    """Thick strands wound to a haft of radius r between two heights."""
    n = n or max(8, int(abs(turns) * 7))
    k = len(mats)
    f = taper or (lambda t: 1.0)
    return join(*[sweep(spiral(a, b, lambda t: r * (1 - fat * 0.62) * f(t), turns, n, 360 / k * i), lambda t: r * fat * f(t), q, sides=sides, smooth=False, e=0.8) for i, q in enumerate(mats)])


# the runes: stroke polygons about 1 high round the origin
LOZ = lambda x, y, k: Polygon([(x, y + k), (x + 0.8 * k, y), (x, y - k), (x - 0.8 * k, y)])
GLYPHS = (
    lambda: [tooth([(-0.3, 0.46), (-0.26, -0.04), (0.26, -0.04), (0.3, 0.46)], 0.12), tooth([(0, -0.04), (0, 0.5)], 0.12), LOZ(0, -0.34, 0.14)],             # the crown
    lambda: [LOZ(0, 0.2, 0.3).difference(LOZ(0, 0.2, 0.13)), tooth([(0, -0.08), (0, -0.5)], 0.13)],                                                       # the eye
    lambda: [tooth([(-0.25, -0.5), (-0.25, 0.42), (0.25, 0.42), (0.25, -0.5)], 0.12), LOZ(0, -0.1, 0.16)],                                                # the barrow
    lambda: [tooth([(-0.27, 0.12), (0, 0.42), (0.27, 0.12)], 0.13), tooth([(-0.27, -0.2), (0, 0.1), (0.27, -0.2)], 0.13), LOZ(0, -0.36, 0.13)],            # the mountains
    lambda: [tooth([(-0.17, -0.5), (-0.17, 0.5)], 0.13), LOZ(0.14, 0.22, 0.16), LOZ(0.14, -0.22, 0.16)],                                                   # the beard's beads
)


def glyph(i, h, x=0.0, y=0.0, a=0.0):
    return affinity.translate(affinity.rotate(affinity.scale(unary_union(GLYPHS[i % 5]()), h, h, origin=(0, 0)), a, origin=(0, 0)), x, y)


def inlay(p, z, t=0.012, mat="runa"):
    """A glowing polygon lying on +Z at the height z."""
    return plate(p, t, mat, bevel=0, back=False).move(0, 0, z)


@shared
def star_(n, r1, r2, mat, core, t):
    return plate(star(n, r1, r2, phase=90), t, mat, edge=core, bevel=r2 * 0.6, back=False)


# ------------------------------------------------------------------------------------------------ the giant's face

@shared
def face(tris=300):
    """Hrimvald carved in stone, looking at +Z: 0.62 high, the origin between his eyes. Glowing eyes, moustache and a plaited beard."""
    def f(x, y, z):
        x = np.abs(x)
        d = soft(egg(x, y, z, (0, 0.04, -0.02), (0.27, 0.33, 0.2)), egg(x, y, z, (0.13, -0.1, 0.12), (0.09, 0.07, 0.08)), k=0.05)
        d = soft(d, rod(x, y, z, (0.0, 0.075, 0.2), (0.21, 0.15, 0.12), 0.055, 0.05), k=0.025)
        d = soft(d, rod(x, y, z, (0, 0.07, 0.2), (0, -0.12, 0.255), 0.034, 0.058), k=0.02)
        return carve(d, egg(x, y, z, (0.115, 0.02, 0.225), (0.075, 0.05, 0.075), (0, 0, 14)), k=0.015)
    head = field(f, (-0.36, -0.4, -0.06), (0.36, 0.44, 0.36), "twarz", step=0.026, tris=tris)
    eye_ = plate(poly([(-0.062, 0.0), (-0.01, -0.03), (0.055, -0.012), (0.066, 0.032), (0.0, 0.012)]), 0.03, "runa", bevel=0.012, sharp=False, back=False).scale(1.15, 1.4, 1).move(0.108, 0.01, 0.165)
    lock = lambda P, r, n=6, fl=0.6: horn(P, r, "wlosy", sides=5, n=n, power=0.55, flat=fl, up=(0, 0, 1))
    hair = join(lock([(0.02, -0.14, 0.22), (0.13, -0.2, 0.24), (0.21, -0.34, 0.2), (0.27, -0.42, 0.18)], 0.062, 5),
                lock([(0.2, -0.04, 0.09), (0.25, -0.24, 0.13), (0.2, -0.5, 0.16), (0.12, -0.76, 0.14)], 0.1, 5),
                lock([(0.08, -0.22, 0.16), (0.12, -0.46, 0.2), (0.07, -0.72, 0.18), (0.05, -0.98, 0.14)], 0.105, 5),
                tooth_brow())
    mid = join(lock([(0, -0.2, 0.17), (0.0, -0.5, 0.24), (0.01, -0.82, 0.19), (0.0, -1.16, 0.13)], 0.115, 7), bead(0.062, 0.12).scale(1, 1, 0.8).move(0.006, -0.86, 0.18))
    return join(head, mirror(eye_), mirror(hair), mid)


def tooth_brow():
    return horn([(0.02, 0.07, 0.25), (0.13, 0.135, 0.235), (0.25, 0.19, 0.15)], 0.04, "wlosy", sides=4, n=5, power=0.5)


# ------------------------------------------------------------------------------------------------ the five

def blade_side():
    """The +X blade of the axe about its own middle: a plate split from a glacier, white along the edge, openings and runes in its black."""
    out = poly([(0.12, 0.24), (0.36, 0.25), (0.5, 0.46), (0.52, 0.74), (0.66, 1.06), (0.82, 0.84), (0.85, 0.66), (0.93, 0.6), (1.03, 0.3), (1.0, 0.18), (1.08, 0.02),
                (1.05, -0.34), (0.97, -0.4), (0.96, -0.62), (0.76, -0.98), (0.5, -1.2), (0.58, -0.86), (0.5, -0.62), (0.44, -0.4), (0.3, -0.28), (0.12, -0.24)])
    gaps = [poly([(0.4, 0.12), (0.5, 0.2), (0.56, 0.42), (0.46, 0.28)]), poly([(0.45, -0.25), (0.53, -0.32), (0.6, -0.62), (0.54, -0.54)])]
    shape = out.difference(unary_union(gaps))
    runes = unary_union([glyph(i, 0.21, 0.82 * math.cos(q) - 0.02, 0.82 * math.sin(q), math.degrees(q) - 90) for i, q in zip((2, 1, 3), map(math.radians, (19, -5, -27)))]).intersection(shape.buffer(-0.1))
    return join(plate(shape, 0.075, "czlod", edge="brzeg", bevel=0.1), both(inlay(runes, 0.07)),
                # a second leaf of ice lies on the first where the iron holds it
                slab(poly([(0.08, 0.3), (0.34, 0.33), (0.42, 0.18), (0.36, 0.0), (0.42, -0.2), (0.32, -0.36), (0.08, -0.3)]), 0.115, "zelazo", 0.035))


def axe2h():
    y = 2.74
    right = blade_side()
    left = right.copy().scale(-0.8, 0.86, 0.95)
    f = face().scale(1.16)
    burst = lambda x, h, l, a, k="full": tine(l, 0.85, k).turn(z=-a).move(x, h, 0)
    return join(
        grip(-0.6, 1.24, 0.1), caged(0.15).move(0, -0.52, 0), bead(0.098, 0.12).move(0, -0.42, 0), bead(0.098, 0.12).move(0, 0.42, 0), bead(0.1, 0.16).move(0, 1.28, 0),
        rope(1.3, 2.36, 0.115, ("czlod", "zelazo", "czlod"), 2.2),
        turned([(0.12, 0), (0.17, 0.04), (0.15, 0.14), (0.24, 0.3), (0.24, 0.86), (0.2, 0.96)], "zelazo", at=(0, 2.2, 0), sides=8, smooth=False, e=0.8),
        right.move(0.13, y, 0), left.move(-0.13, y + 0.03, 0),
        both(f.move(0, y + 0.02, 0.07)),
        crown(0.31, 0.74, 8, band=0.17, start=90, squash=0.95, fat=1.05).move(0, y + 0.31, 0),
        # ice that burst out beside the iron
        burst(0.34, y + 0.34, 0.46, 38), burst(-0.32, y + 0.34, 0.42, -44), 
    )


BOW = [(0, 0.26, 0), (0.15, 0.52, 0), (0.3, 0.92, 0), (0.24, 1.36, 0), (0.0, 1.8, 0), (-0.28, 2.16, 0), (-0.4, 2.48, 0)]


def limb_():
    return curve(BOW, 17)


def longbow():
    P = limb_()
    e = P[-1]

    def strand_(ph, r, mat, t0=0.0, t1=1.0, turns=1.5, off=0.075, n=16):
        Q = []
        for i in range(n + 1):
            t = t0 + (t1 - t0) * i / n
            p, d, _ = along(P, t)
            nrm = v3(d[1], -d[0], 0)
            a = math.radians(ph + 360 * turns * t)
            k = off * (1 - 0.62 * t)
            Q.append(p + nrm * k * math.cos(a) + v3(0, 0, 1) * k * math.sin(a))
        return sweep(Q, lambda t: r * (1 - 0.6 * t), mat, sides=5, e=0.9)

    def gust(t, l, out, w, mat="wlosy", back=False):
        """A lock torn from the limb by the wind: it leaves along the limb, blows away from the archer and curls on."""
        p, d, _ = along(P, t)
        nrm = v3(d[1], -d[0], 0) * (-1 if back else 1)
        return horn([tuple(p - d * 0.12), tuple(p + d * l * 0.32 + nrm * out * 0.45), tuple(p + d * l * 0.66 + nrm * out), tuple(p + d * l + nrm * out * 0.82)], w, mat, sides=5, n=8, power=0.75, flat=0.4,
                    up=(0, 0, 1))

    def on(t, piece, out=0.0):
        p, d, _ = along(P, t)
        return piece.move(out, 0, 0).turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*p)
    cluster = lambda k: join(tine(0.52 * k, 0.8).turn(z=-58), tine(0.4 * k, 0.8, left=True).turn(z=-96), tine(0.36 * k, 0.85).turn(z=-26))
    one = join(
        sweep(P, lambda t: 0.075 * (1 - 0.6 * t), "czlod", sides=5, smooth=False),
        strand_(0, 0.068, "wlosy"), strand_(120, 0.066, "czlod"), strand_(240, 0.068, "wlosy"),
        gust(0.1, 0.95, 0.25, 0.115), gust(0.32, 0.9, 0.27, 0.105), gust(0.48, 0.8, 0.17, 0.09, "szron"), gust(0.62, 0.7, 0.23, 0.08), gust(0.36, 0.75, 0.16, 0.08, back=True),
        on(0.26, cluster(1.15), 0.06), on(0.6, cluster(0.92), 0.03), on(0.21, bead(0.15, 0.15)), on(0.56, bead(0.115, 0.13)), on(0.88, bead(0.07, 0.13)),
        # the nock: a hook of iron like the giant's gate horns
        horn([tuple(P[-2]), tuple(e), (e[0] + 0.03, e[1] + 0.16, 0), (e[0] + 0.2, e[1] + 0.2, 0)], 0.055, "szron", sides=6, n=7, power=0.55, e=pale),
        horn([(e[0] - 0.01, e[1] - 0.04, 0), (e[0] - 0.12, e[1] + 0.02, 0), (e[0] - 0.14, e[1] + 0.16, 0)], 0.04, "szron", sides=5, n=5, power=0.6, e=pale),
        # a block of the barrow over the hand, a rune in each face
        slab(poly([(-0.13, 0.26), (0.13, 0.25), (0.2, 0.38), (0.24, 0.62), (0.1, 0.72), (-0.05, 0.62), (-0.15, 0.4)]), 0.12, "kamien", 0.035), both(inlay(glyph(1, 0.27, 0.03, 0.48, -10), 0.118)),
    )
    # the string of his hair: two plies seen from the player's camera
    n = 34
    ply = lambda a: sweep([v3(e[0] + 0.011 * math.cos(a + 1.3 * i), -e[1] + 2 * e[1] * i / n, 0.011 * math.sin(a + 1.3 * i)) for i in range(n + 1)], 0.013, "wlosy", sides=3)
    return join(grip(-0.3, 0.3, 0.098), mirror(one, "y"), ply(0), ply(math.pi))


def staff():
    y = 2.62
    # the splinter of his heart: broken across, the light stands in the crack
    cut = lambda m, k: m.warp(lambda V: np.stack([V[:, 0], V[:, 1] + k(V) * V[:, 0], V[:, 2]], 1))
    low = turned([(0.1, -0.12), (0.25, 0.2), (0.27, 0.4), (0.0, 0.42)], "lod", sides=6, smooth=False, e=0.5)
    low = cut(low, lambda V: np.where(V[:, 1] > 0.3, 0.55, 0.0))
    high = turned([(0.0, 0.56), (0.275, 0.57), (0.24, 0.84), (0.0, 1.5)], "lod", sides=6, smooth=False, e=0.5)
    high = cut(high, lambda V: np.where(V[:, 1] < 0.7, 0.55, 0.15 * (V[:, 1] < 1.0)))
    high.paint("bialy", lambda p: p[1] > 1.0)
    heart = join(low, high.turn(z=-4).move(0.03, 0.0, 0), turned([(0.09, 0.2), (0.15, 0.45), (0.13, 0.62), (0.05, 0.9)], "runa", sides=5, smooth=False))
    horn_ = stonehorn(1.25, 0.125, 0.5, 11, rib=0.28).scale(-1, 1, 1).turn(z=-14).move(0.2, y - 0.2, 0)  # its tip turns in, over the heart
    thorns = [stonehorn(0.24, 0.045, 0.4, 5, "bialy").turn(z=-48).move(0.07, 0, 0).turn(y=a).move(0, h, 0) for h, a in ((0.92, 40), (1.24, 190), (1.56, 320), (1.88, 100), (-0.86, 220), (-1.2, 20))]
    return join(
        grip(-0.62, 0.62, 0.095), bead(0.096, 0.14).move(0, 0.66, 0), bead(0.096, 0.14).move(0, -0.66, 0), rope(0.7, 2.3, 0.115, ("czlod", "zelazo", "czlod"), 3.0), rope(-1.62, -0.7, 0.108, ("czlod", "zelazo", "czlod"), 1.7),
        *thorns, caged(0.15, 0.1).move(0, -1.6, 0),
        turned([(0.12, 0), (0.17, 0.03), (0.13, 0.12), (0.22, 0.34)], "zelazo", at=(0, 2.24, 0), sides=8, smooth=False, e=0.8),
        crown(0.25, 0.5, 26, 6, "full", band=0.16, start=30, fat=1.1).move(0, y - 0.08, 0), heart.scale(1.12, 1.1, 1.12).move(0, y + 0.02, 0),
        horn_, horn_.copy().turn(y=180),
        *[plait(l, 0.042).turn(z=5).move(0.24, y - 0.02, 0).turn(y=a) for l, a in ((0.72, 60), (0.6, 125), (0.66, 240), (0.56, 305))],
    )


@shared
def flake(l, w, barbs, mat="lod", edge="bialy", t=0.05):
    """An arm of the first snowflake along +Y from the origin: a long point with pairs of barbs."""
    g = [Polygon([(-w * 0.45, 0), (-w * 0.62, 0.45 * l), (0, l), (w * 0.62, 0.45 * l), (w * 0.45, 0)])]
    for s, b in barbs:
        for q in (1, -1):
            g.append(Polygon([(0, s * l - w * 0.4), (q * b, s * l + b * 0.85), (0, s * l + w * 0.55)]))
    return plate(unary_union(g), t, mat, edge=edge, bevel=w * 0.36)


@shared
def curl(l, mat="szron"):
    """A sickle of frost: the whirl between the arms."""
    return horn([(-0.03 * l, 0, 0), (-0.06 * l, 0.42 * l, 0), (0.06 * l, 0.8 * l, 0), (0.36 * l, 1.0 * l, 0)], 0.115 * l, mat, sides=4, n=6, power=0.6, flat=0.7, e=pale)


def holystaff():
    y = 3.1
    around = lambda m, n, start: ring(m, n, axis="z", start=start)
    runes = unary_union([glyph(i, 0.085, 0.185 * math.cos(q), 0.185 * math.sin(q), math.degrees(q) - 90) for i, q in enumerate([math.radians(22.5 + 45 * k) for k in range(8)])])
    medal = join(turned([(0.0, -0.075), (0.25, -0.075), (0.27, -0.04), (0.27, 0.04), (0.25, 0.075), (0.235, 0.08), (0.0, 0.08)], "plyta", sides=16, smooth=False).turn(x=90),
                 torus(0.262, 0.032, "szron", axis="z", n=16, sides=6), both(inlay(runes, 0.072, 0.014)),
                 both(turned([(0.115, 0.07), (0.1, 0.11), (0.05, 0.16), (0, 0.17)], "runa", sides=8, smooth=False).turn(x=90)))
    sun = join(around(flake(0.7, 0.15, ((0.4, 0.15),)).move(0, 0.17, 0), 4, 0), around(flake(0.5, 0.11, ((0.5, 0.07),), "szron", "bialy", 0.04).move(0, 0.17, 0), 4, 45),
               around(curl(0.44).move(0, 0.17, 0), 8, 22.5), medal.scale(0.82, 0.82, 1))
    cradle = stonehorn(0.62, 0.075, 0.5, 7).turn(z=-34).move(0.08, 2.36, 0)
    return join(
        grip(-0.62, 0.62, 0.092), bead(0.094, 0.14).move(0, 0.66, 0), bead(0.094, 0.14).move(0, -0.66, 0),
        rope(0.7, 1.5, 0.1, ("szron", "czlod"), 1.6), bead(0.1, 0.14).move(0, 1.54, 0), rope(1.58, 2.34, 0.1, ("szron", "czlod"), 1.5), rope(-1.5, -0.7, 0.1, ("szron", "czlod"), 1.6),
        # the foot: an icicle in a bead
        bead(0.1, 0.16).move(0, -1.5, 0), turned([(0.09, 0), (0.15, -0.08), (0.08, -0.26), (0, -0.52)], "lod", at=(0, -1.52, 0), sides=5, smooth=False), ring(tine(0.24, 0.9, "light").turn(z=-150).move(0.09, -1.52, 0), 3),
        turned([(0.09, 0), (0.15, 0.04), (0.1, 0.12), (0.17, 0.3)], "zelazo", at=(0, 2.26, 0), sides=8, smooth=False, e=0.8), crown(0.17, 0.34, 22, 7, "full", band=0.12, fat=1.1).move(0, 2.5, 0),
        join(sun.scale(1.08).move(0, y, 0), mirror(cradle), *[plait(l, 0.038).move(x, 2.52, 0.0) for l, x in ((0.74, 0.2), (0.74, -0.2))]).turn(y=90),
    )


VAULT = 0.2


def lift(x):
    """Height of the shield's bent face over its rim plane."""
    return VAULT * (1 - (abs(x) / 0.95) ** 2)


SHIELD = [(0.0, 1.06), (0.34, 0.98), (0.62, 0.82), (0.84, 0.74), (0.88, 0.36), (0.84, -0.04), (0.7, -0.44), (0.46, -0.78), (0.2, -1.02), (0.0, -1.14)]


def shield():
    """A stone of the barrow's vault: hewn blocks round a slab that broke and froze together again."""
    half = SHIELD
    shape = poly(half + [(-x, q) for x, q in half[1:-1][::-1]])
    inner = shape.buffer(-0.2, join_style=2)

    def bend(m):
        return m.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.vectorize(lift)(V[:, 0])], 1))
    # the rim: wedge blocks, each hewn by itself
    frame = []
    n = len(half) - 1
    ring_ = shape.difference(shape.buffer(-0.24, join_style=2))
    for i in range(n):
        a, b = np.array(half[i]), np.array(half[i + 1])
        ka, kb = a * 0.3, b * 0.3
        w = poly([tuple(a * 1.3), tuple(b * 1.3), tuple(kb), tuple(ka)]).intersection(ring_).buffer(-0.012, join_style=2)
        if i in (2, 5):
            w = w.difference(affinity.translate(poly([(0.12, 0.02), (0.0, 0.13), (-0.1, 0.02), (0.02, -0.06)]), *(a * 0.55 + b * 0.47)))
        c = w.centroid
        m = plate(w, 0.09 + 0.02 * (i % 2), "kamien", bevel=0.035, sharp=False, rim=0.06, back=False).move(-c.x, -c.y, 0)
        m.turn(y=math.degrees(math.atan(2 * VAULT * c.x / 0.9)) * 0.8, x=(-3, 2, 3, -2)[i % 4]).move(c.x, c.y, lift(c.x) - 0.02)
        frame.append(m)
    frame = join(*frame)
    # the slab in four pieces
    rays = [[(0.05, 0.0), (0.26, 0.3), (0.22, 0.56), (0.5, 1.2)], [(0.05, 0.0), (0.3, -0.2), (0.42, -0.5), (0.9, -0.8)], [(0.05, 0.0), (-0.22, -0.34), (-0.12, -0.62), (-0.24, -1.3)], [(0.05, 0.0), (-0.34, 0.2), (-0.46, 0.5), (-1.0, 0.8)]]
    cracks = unary_union([tooth(r, [0.03, 0.055, 0.035, 0.05]) for r in rays])
    pieces = inner.buffer(0.02).difference(cracks)
    body = bend(slab(pieces, 0.06, "plyta", 0.022, back=False, strips=5))
    glow = bend(plate(inner.buffer(0.03), 0.03, "runa", bevel=0, back=False, strips=5))
    back_ = plate(shape.buffer(-0.02), 0.03, "plyta", bevel=0).move(0, 0, -0.02)
    circle = disc(0.43, 20).difference(disc(0.395, 20))
    marks = unary_union([glyph((0, 1, 2, 3)[i], 0.22, (0.54 if i % 2 == 0 else 0.6) * math.cos(q), 0.6 * math.sin(q)) for i, q in enumerate([math.radians(a) for a in (0, 90, 180, 270)])])
    runes = bend(plate(unary_union([circle, marks]).intersection(inner), 0.012, "runa", bevel=0, back=False, strips=5).move(0, 0, 0.056))
    z = VAULT + 0.05
    star8 = join(star_(4, 0.42, 0.07, "lod", "bialy", 0.07).move(0, 0, z), star_(4, 0.33, 0.07, "szron", "szron", 0.055).turn(z=45).move(0, 0, z), turned([(0.12, 0), (0.1, 0.09), (0, 0.13)], "runa", sides=8, smooth=False).turn(x=90).move(0, 0, z))
    corner = join(tine(0.56, 0.85).turn(z=-36), tine(0.42, 0.9, left=True).turn(z=-66), tine(0.38, 0.9).turn(z=-8), tine(0.26, 0.9).turn(z=-98)).move(0.74, 0.68, 0.09)
    ice = [tine(l, 0.8).turn(z=180 - a).move(x, q, 0.07) for x, q, l, a in ((0.66, -0.5, 0.26, 26), (0.5, -0.72, 0.34, 14), (0.32, -0.9, 0.28, 10), (0.14, -1.04, 0.24, 6))]
    stud = turned([(0.07, -0.01), (0.075, 0.03), (0.045, 0.065), (0, 0.075)], "szron", sides=7, e=0.8).turn(x=90)
    spots = ((0.62, 0.68), (0.7, 0.0), (0.42, -0.64))
    ch = curve([(0.62, 0.68, lift(0.62) + 0.1), (0.62, 0.38, lift(0.6) + 0.13), (0.7, 0.0, lift(0.7) + 0.1), (0.52, -0.3, lift(0.55) + 0.13), (0.42, -0.64, lift(0.42) + 0.1)], 20)
    side = join(frame, corner, *ice, copies(stud, [dict(move=(x, q, lift(x) + 0.08)) for x, q in spots]), chain(ch, "zelazo", link=0.15, r=0.028))
    top = [tine(l, 0.85, left=x < 0).turn(z=-a).move(x, q, 0.14) for x, q, l, a in ((0.0, 1.0, 0.3, 0),)]
    m = join(back_, body, glow, runes, star8, mirror(side), *top)
    m.V[:, 2] = np.maximum(m.V[:, 2], -0.05)
    return m.scale(1.0, 0.96, 0.98).turn(y=90)


# ------------------------------------------------------------------------------------------------ ornaments

def spur_():
    """The barrow's stone horn, small: ribbed, its hooked tip frozen."""
    return stonehorn(1.0, 0.13, 0.34, 6, "lod", sides=4)


def noble_():
    """A tine of the crown in its iron socket."""
    m = join(sweep([v3(0, 0, 0), v3(0.01, 0.34, 0), v3(-0.015, 0.7, 0), v3(0.1, 1, 0)], [0.075, 0.115, 0.08, 0], "czlod", sides=4, flat=0.8, smooth=False, e=0.5),
             sweep([v3(0.05, 0.1, 0), v3(0.13, 0.3, 0), v3(0.25, 0.52, 0)], [0.05, 0.06, 0], "czlod", sides=3, smooth=False, e=0.5))
    m.paint("lod", lambda p: p[1] > 0.28)
    m.paint("bialy", lambda p: p[1] > 0.64)
    return join(m, turned([(0.07, -0.05), (0.14, 0.0), (0.085, 0.12)], "zelazo", sides=5, smooth=False, e=0.8).scale(1, 1, 0.85))


MOTIF = dict(spur=spur_, noble=noble_, trim="szron", gem="runa", glow="runa", cloth="wlosy")
SPOTS = {
    "axe2h": dict(socket=1.98, r=0.11, hands=1.36, centre=(0, 3.14, 0), cheek=0.3),
    "longbow": dict(limb=limb_(), r=0.1, string=(BOW[-1][0], BOW[-1][1])),
    "staff": dict(socket=2.3, r=0.11, hands=0.76, wings=90, wing_y=2.12, wing_out=0.14),
    "holystaff": dict(socket=2.3, r=0.1, hands=0.76, wings=90, wing_size=0.72, wing_y=1.72, wing_out=-0.04),
    "shield": dict(outline=[(x * s, q) for x, q in SHIELD for s in (1, -1)], middle=(0.0, 0.0)),
}
