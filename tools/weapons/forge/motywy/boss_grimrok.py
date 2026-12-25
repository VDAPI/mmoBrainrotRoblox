"""Grimrok, the Goblin Warlord (tier 20): four trophies of his hall. Rusty riveted plates with chipped edges, cream horns bound with hide, moss-green
rags, ochre war paint and the green light of his shaman. Every weapon wears a face: the axe is held in the jaws of his own helmeted head, the bow
grows out of two beast skulls as his pauldrons, the wand is his totem pole, the scepter is a war drum painted, horned and helmeted as himself.
Spur of the ornaments: a goblin's horn tied with hide; the noble one sits in a ferrule of looted brass."""
import math

from geo import *
from mats import *

TIER = 20
IDS = {"axe2h": "legend_grimrok_warrior", "shortbow": "legend_grimrok_hunter", "wand": "legend_grimrok_mage", "scepter": "legend_grimrok_cleric"}
ORDER = list(IDS)
MATS = {
    "blacha": metal("#5a4538", lo="#1a100b", wear="#b59c84", hammer=0.9, rough=0.52, metallic=0.55, rust="#8a3d17", rust_amount=0.45),
    "ostrze": metal("#77726b", lo="#27211d", wear="#c9c0b2", edge="#ddd5c6", hammer=0.8, rough=0.38, metallic=0.6, rust="#7d3b1b", rust_amount=0.4),
    "mosiadz": metal("#b98330", lo="#3f2208", wear="#ffdc8c", edge="#ffe39a", hammer=0.6, rough=0.34),
    "rog": bone("#cda768", lo="#5e3a1a", wear="#f6dfaf", cracks=0.25, rings=0.45, rough=0.45, tip="#fff2cf"),
    "rogc": bone("#6b4a2c", lo="#24140a", wear="#c79c66", cracks=0.2, rings=0.5, rough=0.5),
    "kosc": bone("#d9c69c", lo="#5a4126", wear="#fff2d2", cracks=0.35, rough=0.6),
    "cera": leather("#747a30", lo="#262f10", wear="#b4bd62", grain=0.6, rough=0.6),
    "cerac": leather("#8a5232", lo="#3a1e10", wear="#c08458", grain=0.4, rough=0.6),
    "farba": leather("#f0e3bd", lo="#b79c62", wear="#fff8e2", grain=0.3, rough=0.7),
    "ochra": leather("#e0a01e", lo="#8a5a0c", wear="#ffd56a", grain=0.2, rough=0.75),
    "czerwien": leather("#a3250f", lo="#5c1006", wear="#d85a34", grain=0.2, rough=0.75),
    "sadza": stone("#1a100b", lo="#080403", wear="#3a2416", cracks=0.0, rough=0.85),
    "blona": leather("#d8b27a", lo="#8d5f32", wear="#f6dcaa", grain=0.12, rough=0.65),
    "skora": leather("#5d3520", lo="#1d0e07", wear="#a56f45", wrap=0.105),
    "rzemien": leather("#6e3f22", lo="#2a150a", wear="#b27a48", grain=0.5),
    "szmata": cloth("#7d7c36", lo="#383a16", wear="#b9b668"),
    "drewno": wood("#6b4428", lo="#26140a", wear="#a9774a", bark=0.45),
    "piora": feather("#3c3630", lo="#171310", tip="#f2a21c"),
    "czar": gem("#7ee614", lo="#2f8a06", core="#e6ff8a", veins=0.6, scale=0.7),
    "nefryt": gem("#3fa03a", lo="#0f4a18", core="#b4f58a", veins=0.5, scale=0.8),
    "ciecwa": leather("#a88452", lo="#5a3f20", grain=0.1),
}
for _k, _d in dict(blacha=1.0, ostrze=1.1, rog=0.95, rogc=0.6, kosc=1.0, cera=1.2, cerac=0.6, farba=1.0, ochra=0.6, czerwien=0.6, sadza=0.5, blona=0.9, skora=0.6,
                   rzemien=0.5, szmata=0.7, drewno=0.5, piora=0.9, ciecwa=0.3, mosiadz=0.9).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ small parts

def pale(t):
    return 1 if t < 0.4 else 1 - 0.6 * (t - 0.4) / 0.6


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def hoop(r, h=0.09, mat="blacha", thick=0.03):
    """A hammered band with three rivets, its middle at the origin."""
    b = turned([(r * 0.9, -h / 2), (r + thick, -h * 0.4), (r + thick, h * 0.4), (r * 0.9, h / 2)], mat, sides=8, smooth=False, e=0.7)
    return join(b, ring(turned([(0.024, -0.01), (0.018, 0.016), (0, 0.022)], "ostrze", sides=5, e=0.7).turn(z=-90).move((r + thick) * 0.96, 0, 0), 4, start=22.5))


def band_(r, y, h=0.09, **k):
    return hoop(r, h, **k).move(0, y, 0)


@shared
def rivet(r=0.035, mat="ostrze"):
    return turned([(r, -0.01), (r * 0.8, r * 0.5), (0, r * 0.75)], mat, sides=6, e=0.7).turn(x=90)


def studs(z, *at, r=0.035, mat="ostrze"):
    """Rivets on both faces of a plate."""
    q = [rivet(r, mat).move(x, y, z) for x, y in at]
    return both(join(*q))


def both(m):
    return join(m, m.copy().turn(y=180).scale(-1, 1, 1))


@shared
def cord(r, a, b, turns, w=0.03, mat="rzemien", start=0.0):
    """A strap wound round something of radius r."""
    return sweep(spiral(a, b, r + 0.006, turns, max(8, int(turns * 6)), start), w, mat, sides=4, flat=0.6)


@shared
def tooth_(l, r=0.05, mat="rog", sides=5):
    """A short straight fang along +Y."""
    return turned([(r, -0.2 * l), (r * 0.85, 0.3 * l), (0, l)], mat, sides=sides, e=0.8)


@shared
def tusk(l=0.5, r=0.07, bend=0.32, mat="rog", n=7, sides=6):
    """A horn along +Y curling to +X, its root dark and bound with a thong."""
    P = [(0, -0.05 * l, 0), (-0.02 * l, 0.35 * l, 0), (0.08 * l, 0.72 * l, 0), (bend * l, l, 0)]
    return join(horn(P, r, mat, sides=sides, n=n, power=0.62, e=pale), turned([(r * 0.95, -0.06 * l), (r * 1.25, 0.0), (r * 1.2, 0.12 * l), (r * 0.8, 0.16 * l)], "rzemien", sides=6, e=0.8))


@shared
def rag(l=0.5, w=0.08, sway=0.12):
    """A torn strip hanging from the origin."""
    return ribbon(curve([(0, 0, 0), (sway * 0.7, -0.35 * l, 0.03), (sway * 0.2, -0.7 * l, -0.03), (sway, -l, 0.01)], 6), [w * 0.6, w, w * 0.8, w * 0.9, w * 0.2], "szmata", t=0.014)


@shared
def bell(r=0.07):
    """A looted brass bell hanging from the origin."""
    return join(turned([(0, -0.02), (r * 0.5, -0.3 * r), (r * 0.72, -1.2 * r), (r * 1.1, -1.9 * r), (r * 0.8, -1.9 * r)], "mosiadz", sides=8, e=0.8), ball(r * 0.36, "blacha", at=(0, -2.0 * r, 0), sides=5, rings=3),
                torus(r * 0.35, r * 0.12, "mosiadz", at=(0, 0.1 * r, 0), axis="z", n=6, sides=3))


@shared
def plume(l=0.5, w=0.13):
    """A feather along +Y from its quill."""
    return join(leaf(l, w, 0.016, "piora", n=5, belly=0.62, bend=0.06 * l), sweep(line((0, -0.1 * l, 0), (0.02 * l, 0.75 * l, 0), 3), [0.014, 0.01, 0.0], "kosc", sides=4))


EAR = [(-0.09, 0.0), (0.08, 0.0), (0.15, 0.16), (0.13, 0.34), (0.05, 0.52), (-0.03, 0.72), (-0.05, 0.5), (-0.1, 0.42), (-0.08, 0.3), (-0.14, 0.2)]


@shared
def ear(ringed=True):
    """A torn goblin's ear 0.72 long along +Y, its hollow at +Z and -Z, a brass ring in it."""
    p = poly(EAR)
    inner = affinity.translate(affinity.scale(p, 0.52, 0.66, origin=(0, 0.02)), 0.005, 0.05)
    m = join(plate(p, 0.036, "cera", bevel=0.04, sharp=False, rim=0.014), plate(inner, 0.041, "cerac", bevel=0))
    return join(m, torus(0.055, 0.016, "mosiadz", at=(0.13, 0.26, 0), axis="x", n=8, sides=4)) if ringed else m


@shared
def eyeball(r=0.05):
    return join(ball(r, "czar", sides=6, rings=4), plate(poly([(0, -0.8 * r), (0.26 * r, 0), (0, 0.8 * r), (-0.26 * r, 0)]), 0.006, "sadza", bevel=0, back=False).move(0, 0, r * 0.98))


# ------------------------------------------------------------------------------------------------ the faces

@shared
def warlord():
    """Grimrok's own head, about 0.9 high, looking at +Z with its jaws wide open: a hooked nose, long ears, a riveted helmet with two horns and a spike."""
    def f(x, y, z):
        x = np.abs(x)
        d = soft(egg(x, y, z, (0, 0.1, -0.06), (0.25, 0.26, 0.29)), egg(x, y, z, (0.0, -0.02, 0.12), (0.19, 0.13, 0.2)), k=0.08)
        d = soft(d, rod(x, y, z, (0, 0.1, 0.24), (0, 0.08, 0.5), 0.066, 0.07), k=0.05)
        d = soft(d, rod(x, y, z, (0, 0.07, 0.51), (0, -0.09, 0.6), 0.064, 0.026), rod(x, y, z, (0.05, -0.01, 0.34), (0.05, 0.0, 0.38), 0.04), k=0.03)
        d = soft(d, rod(x, y, z, (0.05, 0.135, 0.27), (0.21, 0.2, 0.14), 0.05, 0.05), rod(x, y, z, (0.17, -0.02, 0.22), (0.22, -0.06, 0.0), 0.06, 0.05), k=0.04)
        jaw = soft(rod(x, y, z, (0.2, -0.12, -0.02), (0.12, -0.31, 0.3), 0.075, 0.062), rod(x, y, z, (0.0, -0.33, 0.38), (0.11, -0.31, 0.3), 0.075, 0.066), rod(x, y, z, (0, -0.37, 0.43), (0, -0.41, 0.47), 0.045), k=0.05)
        d = soft(d, jaw, k=0.05)
        d = soft(d, rod(x, y, z, (0, -0.1, -0.12), (0, -0.42, -0.1), 0.15, 0.14), k=0.06)
        return carve(d, egg(x, y, z, (0.125, 0.07, 0.29), (0.065, 0.045, 0.07)), k=0.02)
    head = field(f, (-0.35, -0.6, -0.42), (0.35, 0.42, 0.68), "cera", step=0.03, tris=660)
    # war paint: a white bar over the nose and cheeks, ochre under it
    head.paint("farba", lambda p: 0.1 < p[2] and -0.035 < p[1] < 0.045 and abs(p[0]) > 0.08)
    head.paint("ochra", lambda p: p[2] > 0.0 and -0.11 < p[1] < -0.035 and abs(p[0]) > 0.13)
    head.paint("farba", lambda p: p[1] < -0.27 and p[2] > 0.2 and abs(abs(p[0]) - 0.09) < 0.045)
    dome = [(0.305, 0.1), (0.31, 0.2), (0.26, 0.32), (0.15, 0.41), (0.0, 0.44)]
    cap = turned(dome, "blacha", sides=10, smooth=False, e=0.8).scale(1, 1, 1.12).move(0, 0, -0.06)
    rim = turned([(0.3, 0.09), (0.345, 0.1), (0.345, 0.18), (0.3, 0.19)], "ostrze", sides=10, smooth=False, e=0.7).scale(1, 1, 1.12).move(0, 0, -0.06)
    comb = plate(poly([(-0.32, 0.18), (-0.36, 0.3), (-0.24, 0.42), (-0.22, 0.52), (-0.1, 0.48), (0.02, 0.5), (0.14, 0.44), (0.27, 0.32), (0.3, 0.18)]), 0.04, "blacha", bevel=0.02, sharp=False, rim=0.03).turn(y=-90)
    spike = turned([(0.13, 0.38), (0.12, 0.46), (0.075, 0.5), (0.04, 0.55), (0, 0.63)], "ostrze", sides=6, smooth=False, e=0.6).move(0, 0, -0.06)
    cheek = plate(poly([(-0.15, 0.13), (0.13, 0.13), (0.11, -0.02), (0.02, -0.04), (0.0, -0.26), (-0.1, -0.16), (-0.15, -0.02)]), 0.035, "blacha", bevel=0.02, sharp=False, rim=0.03).turn(y=90).turn(z=-5).scale(1, 1, 0.8).move(0.29, 0.04, -0.13)
    side = join(
        cheek, rivet(0.03).turn(y=90).move(0.325, 0.1, -0.07), rivet(0.03).turn(y=90).move(0.325, 0.1, -0.19), rivet(0.028).turn(y=90).move(0.31, -0.09, -0.1),
        eyeball(0.07).turn(y=38, x=4).move(0.137, 0.075, 0.23),
        ear().point((0.55, 0.16, -0.95), (0.27, 0.02, -0.2), up=(1, 0, 0.5)),
        turned([(0.13, 0), (0.135, 0.05), (0.1, 0.1)], "rzemien", axis=(1, 0.15, -0.2), at=(0.24, 0.26, -0.09), sides=8, e=0.8),
        horn([(0.27, 0.27, -0.1), (0.47, 0.29, -0.16), (0.63, 0.42, -0.1), (0.62, 0.6, 0.1), (0.48, 0.68, 0.34)], 0.115, "rog", sides=7, n=10, power=0.6, e=pale),
        tooth_(0.24, 0.046).turn(x=12, z=-8).move(0.105, -0.27, 0.42),
        tooth_(0.13, 0.034).turn(x=180).move(0.075, -0.07, 0.31), tooth_(0.09, 0.028).turn(x=180).move(0.13, -0.08, 0.25), tooth_(0.09, 0.028).move(0.155, -0.25, 0.22),
    )
    return join(head, join(cap, rim, comb, spike).turn(x=-7).move(0, 0.055, -0.01), mirror(side))


@shared
def totem(horns=False, tris=230):
    """A carved goblin face looking at both +Z and -Z, 0.56 high, its ears along +-X."""
    def f(x, y, z):
        x, z = np.abs(x), np.abs(z)
        d = soft(egg(x, y, z, (0, 0.05, 0), (0.23, 0.22, 0.2)), egg(x, y, z, (0, -0.15, 0.02), (0.16, 0.13, 0.17)), k=0.06)
        d = soft(d, rod(x, y, z, (0, 0.06, 0.19), (0, -0.08, 0.32), 0.035, 0.055), rod(x, y, z, (0.03, 0.09, 0.2), (0.2, 0.17, 0.11), 0.045, 0.045), k=0.03)
        d = soft(d, rod(x, y, z, (0.14, -0.04, 0.16), (0.19, -0.08, 0.05), 0.05), k=0.04)
        return carve(d, egg(x, y, z, (0.11, 0.045, 0.2), (0.07, 0.04, 0.06), (0, 0, 14)), egg(x, y, z, (0, -0.185, 0.2), (0.13, 0.045, 0.09)), k=0.015)
    head = field(f, (-0.32, -0.34, -0.42), (0.32, 0.34, 0.42), "cera", step=0.03, tris=tris)
    head.paint("farba", lambda p: abs(p[2]) > 0.1 and -0.075 < p[1] < 0.0 and abs(p[0]) > 0.07)
    front = join(eyeball(0.05).turn(y=16).move(0.105, 0.045, 0.145), tooth_(0.13, 0.03, sides=4).turn(z=-6).move(0.085, -0.2, 0.17))
    front = join(front, front.copy().scale(-1, 1, 1))
    out = [head, front, front.copy().turn(y=180), mirror(ear(horns).scale(0.8).turn(z=-68).move(0.19, 0.0, 0))]
    if horns:
        out.append(mirror(join(horn([(0.13, 0.17, 0), (0.32, 0.24, 0), (0.42, 0.42, 0), (0.3, 0.66, 0)], 0.085, "rog", sides=6, n=8, power=0.6, e=pale),
                               turned([(0.105, 0), (0.105, 0.05), (0.08, 0.08)], "rzemien", axis=(1, 0.4, 0), at=(0.13, 0.17, 0), sides=6))))
        out.append(turned([(0.24, 0.13), (0.255, 0.2), (0.2, 0.28), (0.1, 0.33)], "blacha", sides=8, smooth=False, e=0.7))
    return join(*out)


@shared
def beast():
    """The skull of his pauldrons, a stud long, looking at +Z: long snout, hollow eyes with a green spark, curved tusks."""
    def f(x, y, z):
        x = np.abs(x)
        d = soft(egg(x, y, z, (0, 0.05, -0.1), (0.25, 0.22, 0.28)), rod(x, y, z, (0, 0.0, 0.1), (0, -0.08, 0.52), 0.15, 0.09), k=0.07)
        d = soft(d, rod(x, y, z, (0.08, 0.13, 0.12), (0.23, 0.13, -0.02), 0.05), rod(x, y, z, (0.2, -0.05, 0.2), (0.27, -0.05, -0.12), 0.05), k=0.035)
        d = soft(d, rod(x, y, z, (0.18, -0.17, 0.0), (0.05, -0.33, 0.36), 0.075, 0.055), rod(x, y, z, (0.17, 0.0, -0.08), (0.18, -0.17, 0.0), 0.08), k=0.05)
        return carve(d, egg(x, y, z, (0.18, 0.05, 0.14), (0.09, 0.075, 0.1), (0, 25, 0)), egg(x, y, z, (0.05, -0.04, 0.6), (0.035, 0.05, 0.07)), k=0.015)
    head = field(f, (-0.4, -0.4, -0.42), (0.4, 0.35, 0.66), "kosc", step=0.034, tris=420)
    head.paint("czerwien", lambda p: p[1] > 0.12 and abs(p[0]) < 0.08)
    fangs = join(horn([(0.08, -0.31, 0.34), (0.2, -0.27, 0.44), (0.23, -0.06, 0.54), (0.17, 0.12, 0.6)], 0.056, "rog", sides=5, n=6, power=0.6, e=pale),
                 *[tooth_(l, 0.03, sides=4).turn(x=180).move(x, -0.13, z) for l, x, z in ((0.14, 0.07, 0.48), (0.1, 0.1, 0.34), (0.09, 0.12, 0.24))],
                 ball(0.062, "sadza", sides=6, rings=4).scale(1, 1, 1.3).move(0.155, 0.05, 0.13), ball(0.036, "czar", sides=6, rings=4).move(0.2, 0.05, 0.17))
    return join(head, mirror(fangs))


@shared
def butt(r=0.1):
    """The foot of a haft: a riveted cap, a cream tusk and three hooks, from the origin down (0.42)."""
    return join(turned([(r * 0.95, 0.06), (r * 1.45, 0.05), (r * 1.55, -0.05), (r * 1.1, -0.12)], "blacha", sides=8, smooth=False, e=0.7),
                turned([(r * 1.05, -0.08), (r * 0.95, -0.2), (r * 0.5, -0.34), (0, -0.44)], "rog", sides=7, e=0.8),
                ring(tusk(0.2, 0.032, 0.4, n=5, sides=5).turn(z=-150).move(r * 1.3, -0.02, 0), 4, start=45))


# ------------------------------------------------------------------------------------------------ the weapons

def notched(p, *cuts):
    """Chips out of an edge: (x, y, half width, depth, degrees) = a triangle whose point looks at the haft."""
    q = [affinity.translate(affinity.rotate(poly([(0.12, -w * 1.7), (0.12, w * 1.4), (0.02, w * 0.8), (-d, 0.1 * w), (-0.3 * d, -w * 0.5)]), a, origin=(0, 0)), x, y) for x, y, w, d, a in cuts]
    return p.difference(unary_union(q))


def slashes(z, x, y, l=0.5, a=0, mat="ochra", n=3, w=0.055, gap=0.12):
    """The warlord's mark: three strokes of a claw."""
    one = poly([(-0.1 * w, l / 2), (w * 0.55, l * 0.2), (w * 0.4, -l * 0.25), (-w * 0.2, -l / 2), (-w * 0.5, -l * 0.1), (-w * 0.35, l * 0.25)])
    return join(*[plate(affinity.translate(affinity.scale(one, 1, 1 - 0.16 * abs(i - 0.6)), (i - (n - 1) / 2) * gap, 0.05 * i), 0.008, mat, bevel=0, back=False) for i in range(n)]).turn(z=a).move(x, y, z)


def axe2h():
    y = 2.62
    # the blade: a broken moon with a long beard, held by its neck in the warlord's jaws
    moon = axehead(1.2, -56, 44, neck=0.3, waist=0.4, pinch=0.86, beard=0.3, n=15)
    at = lambda a, r=1.2: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    moon = notched(moon, (*at(27, 1.2), 0.045, 0.13, 26), (*at(8, 1.2), 0.03, 0.06, 18), (*at(-12, 1.2), 0.06, 0.17, -14), (1.0, -0.72, 0.035, 0.08, -34))
    moon = moon.difference(unary_union([poly([(0.55, 0.5), (0.66, 0.36), (0.74, 0.56)]), poly([(0.4, -0.72), (0.52, -0.56), (0.58, -0.76)])]))
    inner = poly([(0.4, 0.1), (0.46, 0.2), (0.6, 0.4), (0.82, 0.5), (0.86, 0.3), (0.76, 0.22), (0.92, 0.06), (0.84, -0.12), (0.9, -0.34), (0.72, -0.42), (0.66, -0.66), (0.5, -0.46), (0.4, -0.2), (0.34, -0.04)])
    patch = poly([(0.5, 0.12), (0.78, 0.2), (0.8, -0.02), (0.72, -0.2), (0.52, -0.14)])
    return join(
        grip(-0.56, 0.42, 0.1), grip(0.42, 1.24, 0.1), grip(1.22, 2.3, 0.1, "drewno").rough(0.02, 0.3, 3), butt(0.105).move(0, -0.54, 0), band_(0.1, 0.4), band_(0.1, 1.24, 0.1), band_(0.1, 1.72, 0.08),
        cord(0.104, 1.3, 1.66, 2.0, 0.036, "szmata"), cord(0.106, 1.8, 2.1, 2.4, 0.034), 
        # what hangs under the head: his tusks, rags and a bell
        *[tusk(l, 0.06, 0.3).turn(z=168).turn(y=a).move(0.1 * math.cos(math.radians(a)), 2.06, -0.1 * math.sin(math.radians(a))) for l, a in ((0.4, 62), (0.34, -68), (0.36, 180))],
        *[rag(l, 0.075).turn(y=a).move(0.09 * math.cos(math.radians(a)), 2.1, -0.09 * math.sin(math.radians(a))) for l, a in ((0.62, 150), (0.5, 215), (0.44, 20))],
        turned([(0.11, 0), (0.18, 0.05), (0.16, 0.16), (0.2, 0.2)], "blacha", at=(0, 2.08, 0), sides=8, smooth=False, e=0.7),
        warlord().turn(y=90).move(-0.04, y + 0.18, 0),
        plate(moon, 0.075, "ostrze", bevel=0.13).move(0.2, y, 0), plate(inner, 0.1, "blacha", bevel=0.025, sharp=False, rim=0.085).move(0.22, y, 0),
        plate(patch, 0.122, "ostrze", bevel=0.02, sharp=False, rim=0.105).move(0.22, y, 0),
        studs(0.1, (0.86, y + 0.3), (1.0, y + 0.41), (1.02, y - 0.33), (0.84, y - 0.5), (0.66, y - 0.25), r=0.04, mat="mosiadz"),
        both(slashes(0.122, 0.88, y + 0.0, 0.3, -18, "czerwien", w=0.05, gap=0.075)),
    )


BOW = [(0, 0.3, 0), (0.05, 0.5, 0), (0.2, 0.78, 0), (0.27, 1.08, 0), (0.14, 1.4, 0), (-0.05, 1.63, 0), (0.0, 1.8, 0), (0.2, 1.88, 0)]


def limb_():
    return curve(BOW, 19)


def along(P, t):
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(t + 0.02) - f(t - 0.02))


def on_back(P, t, piece, out=0.0):
    """A piece on a limb: its +Y runs up the limb, +X looks away from the archer."""
    p, d = along(P, t)
    return piece.move(out, 0, 0).turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*p)


def shortbow():
    P = limb_()
    one = join(
        sweep(P[:8], [0.1, 0.115, 0.115], "drewno", sides=8, up=(0, 0, 1)).rough(0.012, 0.3, 5),
        # the limb is one great horn of his helmet, dark at the root
        sweep(P[6:], lambda t: 0.0 if t > 0.999 else 0.125 * (1 - t) ** 0.5 + 0.006, "rog", sides=8, flat=0.85, up=(0, 0, 1), e=lambda t: 1 - 0.5 * t),
        beast().scale(0.56).turn(y=90).turn(z=12).move(0.17, 0.54, 0),
        on_back(P, 0.33, hoop(0.128, 0.13)), on_back(P, 0.6, hoop(0.1, 0.09)), on_back(P, 0.44, cord(0.12, -0.02, 0.16, 2.0, 0.03, "szmata")),
        # thorns of iron on the back, as the spikes of his helmet
        *[on_back(P, t, tooth_(l, 0.05, "ostrze", 4).turn(z=-68), 0.07) for t, l in ((0.52, 0.26),)],
        # a scout's feathers and a bell by the tip
        *[on_back(P, 0.8, plume(l).turn(y=t).turn(z=a), 0.03) for l, a, t in ((0.5, -84, 0), (0.52, -108, 8), (0.46, -132, -8))],
        on_back(P, 0.8, hoop(0.075, 0.07, "mosiadz")),
        band_(0.1, 0.31, 0.08),
    )
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), rag(0.4, 0.07).move(-0.06, -0.42, 0.05), strand([(-0.1, -1.62, 0), (-0.1, 1.62, 0)], 0.015, "ciecwa"))


def wand():
    fan = [plume(l, 0.12).turn(y=t).turn(z=-a).move(0.05, 0.53, z) for l, a, t, z in ((0.44, 84, 0, 0.0), (0.4, 110, 16, 0.02), (0.34, 136, -16, -0.02))]
    return join(
        grip(-0.28, 0.3, 0.095), band_(0.095, 0.3, 0.08), butt(0.09).scale(1, 0.55, 1).move(0, -0.25, 0), grip(0.3, 0.55, 0.075, "drewno"), cord(0.08, 0.36, 0.48, 1.4, 0.03, "szmata"),
        mirror(join(*fan)),
        totem().scale(0.5).move(0, 0.6, 0), totem().scale(0.56).move(0, 0.845, 0), totem(True, 420).scale(0.7).move(0, 1.12, 0),
        turned([(0.1, 0), (0.13, 0.03), (0.1, 0.06)], "rzemien", at=(0, 0.7, 0), sides=7), turned([(0.11, 0), (0.14, 0.03), (0.11, 0.06)], "rzemien", at=(0, 0.95, 0), sides=7),
        # the shaman's fire between the horns
        ball(0.08, "czar", at=(0, 1.385, 0), sides=7, rings=5, smooth=False),
        *[horn([(0.0, 1.35, 0), (0.05, 1.42, 0), (0.0, 1.5, 0), (0.03, h, 0)], 0.052, "czar", sides=4, n=5, power=0.7).turn(y=a) for a, h in ((0, 1.59), (125, 1.55), (240, 1.52))],
    )


def scepter():
    y, R, Z = 1.28, 0.4, 0.2
    skin = turned([(R * 1.0, 0.1), (R * 1.02, Z - 0.02), (R * 0.95, Z + 0.02), (R * 0.6, Z + 0.022), (0, Z + 0.024)], "blona", axis=(0, 0, 1), sides=18, e=0.9)
    n = 14
    lace = [v3((R + 0.03) * math.cos(TAU * i / (2 * n)), (R + 0.03) * math.sin(TAU * i / (2 * n)), 0.12 if i % 2 else -0.12) for i in range(2 * n)]
    # his face painted on the skin
    z = Z + 0.026
    eye_ = poly([(0.05, 0.02), (0.1, 0.09), (0.27, 0.15), (0.24, 0.04), (0.14, 0.0)])
    lips = poly([(-0.27, -0.27), (-0.2, -0.17), (-0.08, -0.13), (0, -0.15), (0.08, -0.13), (0.2, -0.17), (0.27, -0.27), (0.18, -0.225), (0.08, -0.19), (0, -0.205), (-0.08, -0.19), (-0.18, -0.225)])
    seam = [tooth([(q, h - 0.05), (q + 0.012, h + 0.05)], 0.02) for q, h in ((-0.17, -0.19), (-0.07, -0.165), (0.05, -0.165), (0.16, -0.185))]
    paint = join(plate(unary_union([lips, *seam]), 0.01, "sadza", bevel=0, back=False),
                 *[join(plate(affinity.scale(eye_.buffer(0.024, join_style=2), s, 1, origin=(0, 0)), 0.01, "sadza", bevel=0, back=False),
                        plate(affinity.scale(eye_, s, 0.8, origin=(0, 0.06)), 0.03, "czar", bevel=0.02, sharp=False, back=False),
                        *[plate(poly([(s * 0.1, h), (s * 0.35, h + 0.05), (s * 0.355, h - 0.0), (s * 0.12, h - 0.035)]), 0.008, m, bevel=0, back=False) for h, m in ((-0.03, "ochra"), (-0.095, "farba"))],
                        tooth_(0.17, 0.036).turn(z=s * 10, x=8).move(s * 0.125, -0.2, 0.01)) for s in (1, -1)]).move(0, 0, z)
    # half a helmet over the drum, its nose guard between the eyes
    outer = [(R + 0.07) * v3(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in np.linspace(24, 156, 13)]
    brow = poly([tuple(p[:2]) for p in outer] + [(-0.34, 0.2), (-0.2, 0.21), (-0.07, 0.15), (0, -0.05), (0.07, 0.15), (0.2, 0.21), (0.34, 0.2)])
    helm = plate(brow, Z + 0.075, "blacha", bevel=0.03, sharp=False, rim=Z + 0.055)
    side = join(
        horn([(0.33, 0.3, 0), (0.52, 0.36, 0), (0.66, 0.54, 0), (0.61, 0.76, 0), (0.46, 0.88, 0)], 0.115, "rog", sides=8, n=11, power=0.55, e=pale),
        turned([(0.14, 0), (0.15, 0.05), (0.12, 0.11)], "rzemien", axis=(1, 0.35, 0), at=(0.36, 0.3, 0), sides=8, e=0.8),
        ear().scale(0.86).turn(z=-80).move(0.38, -0.04, 0),
        bell(0.062).move(0.3, -0.36, 0),
    )
    return join(
        grip(-0.32, 0.46, 0.094), butt(0.094).scale(1, 0.62, 1).move(0, -0.3, 0), band_(0.094, 0.44), grip(0.46, 0.9, 0.082, "drewno"), cord(0.086, 0.5, 0.68, 1.6, 0.034, "szmata"),
        turned([(0.09, 0), (0.16, 0.05), (0.13, 0.12), (0.22, 0.2), (0.2, 0.25)], "blacha", at=(0, 0.72, 0), sides=8, smooth=False, e=0.7),
        join(
            turned([(R - 0.03, -0.17), (R, -0.08), (R, 0.08), (R - 0.03, 0.17)], "drewno", axis=(0, 0, 1), sides=18, e=0.9), skin, skin.copy().turn(y=180),
            sweep(lace, 0.022, "ciecwa", sides=3, closed=True, up=(0, 0, 1)), *[torus(R + 0.02, 0.03, "blacha", at=(0, 0, q), axis="z", n=16, sides=4) for q in (0.12, -0.12)], paint, paint.copy().turn(y=180), helm,
            studs(Z + 0.07, (0.3, 0.27), (0.12, 0.33), (-0.12, 0.33), (-0.3, 0.27), r=0.034), mirror(side),
            turned([(0.1, 0), (0.09, 0.07), (0.045, 0.14), (0, 0.36)], "ostrze", at=(0, R + 0.05, 0), sides=6, smooth=False, e=0.6),
            mirror(turned([(0.07, 0), (0.06, 0.05), (0, 0.24)], "ostrze", sides=5, smooth=False, e=0.6).turn(z=-26).move(0.21, R - 0.0, 0)),
        ).move(0, y, 0),
        *[rag(l, 0.07).turn(y=a).move(0.12 * math.cos(math.radians(a)), 0.8, -0.12 * math.sin(math.radians(a))) for l, a in ((0.44, 40), (0.36, 200))],
    )


# ------------------------------------------------------------------------------------------------ rarity

def spur_():
    """A goblin's horn, its root in a thong."""
    P = curve([(0, 0, 0), (-0.1, 0.32, 0), (0.0, 0.7, 0), (0.42, 1.0, 0)], 6)
    return join(sweep(P, [0.13, 0.12, 0.105, 0.085, 0.055, 0], "rog", sides=5, caps=(False, False), e=pale),
                turned([(0.13, 0.02), (0.17, 0.08), (0.12, 0.2)], "rzemien", sides=5))


def noble_():
    """The horn in a toothed ferrule of brass, a brass ring round its middle."""
    P = curve([(0, 0, 0), (-0.1, 0.32, 0), (0.0, 0.7, 0), (0.42, 1.0, 0)], 6)
    return join(sweep(P, [0.13, 0.125, 0.11, 0.09, 0.06, 0], "rog", sides=5, caps=(False, False), e=pale),
                turned([(0.13, 0.0), (0.185, 0.05), (0.15, 0.3)], "mosiadz", sides=5, smooth=False, e=0.8, at=(-0.03, 0, 0)))


MOTIF = dict(spur=spur_, noble=noble_, trim="mosiadz", gem="nefryt", glow="czar", cloth="szmata")
SPOTS = {
    "axe2h": dict(socket=2.12, r=0.1, hands=1.24, cheek=0.12, centre=(0.0, 2.2, 0)),
    "shortbow": dict(limb=limb_()[5:], r=0.095, string=(-0.1, 1.62)),
    "wand": dict(socket=0.5, r=0.08, hands=0.36, wing_y=0.46, wing_out=0.1, centre=(0, 1.4, 0)),
    "scepter": dict(socket=0.8, r=0.09, wing_y=0.8, wing_out=0.12, centre=(0, 0.88, 0)),
}
