"""Kryjówka Przemytników, wnętrze (jaskinie.kryjowka, meadows_hideout): every model of the cave.

    python3 build.py [name ...]      builds cave_smugglers_<name>_01.glb (all without arguments)

1 unit = 1 stud, Z up, front = -Y (towards the middle of the hall), the back (+Y) goes into the rock, origin = floor in
the middle of the base. One mesh per colour, `cave_smugglers_<name>_01_<colour>__<Roblox material>`, flat colours.
Helpers follow art/zespol/swiat/kryjowka-przemytnikow (the same gang), the models are new.
"""
import math, os, random, sys
import bpy, bmesh
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PRE = 'cave_smugglers_'
# colour: hex, Roblox material, roughness, metallic, emission
PAL = {
    'belka': ('#5C4431', 'Wood', .9, 0, 0), 'bal': ('#453326', 'Wood', .92, 0, 0), 'deska': ('#7C5F42', 'WoodPlanks', .9, 0, 0),
    'deska2': ('#604632', 'WoodPlanks', .9, 0, 0), 'skrzynia': ('#8F6D47', 'WoodPlanks', .88, 0, 0),
    'beczka': ('#74492C', 'Wood', .85, 0, 0), 'zelazo': ('#2A2B32', 'Metal', .5, .5, 0), 'lina': ('#A98B5E', 'Fabric', .95, 0, 0),
    'worek': ('#9D8A66', 'Fabric', .97, 0, 0), 'zagiel': ('#94492C', 'Fabric', .95, 0, 0), 'plotno': ('#C4B08A', 'Fabric', .95, 0, 0),
    'granat': ('#27406B', 'Fabric', .95, 0, 0), 'wino': ('#6F2A35', 'Fabric', .95, 0, 0), 'morski': ('#2C6D70', 'Fabric', .9, 0, 0),
    'zloto': ('#D9A441', 'Metal', .4, .6, 0), 'srebro': ('#B7BEC9', 'Metal', .35, .6, 0), 'papier': ('#D9C89C', 'SmoothPlastic', .95, 0, 0),
    'tusz': ('#38291F', 'SmoothPlastic', .95, 0, 0), 'siano': ('#AD9150', 'Fabric', .97, 0, 0), 'kosc': ('#CFC6AE', 'SmoothPlastic', .8, 0, 0),
    'swiatlo': ('#FFB35C', 'Neon', .6, 0, 4.0), 'okno': ('#FFA84C', 'Neon', .6, 0, 1.6), 'korzen': ('#43362B', 'Wood', .95, 0, 0),
    'ksiezyc': ('#C9DBFF', 'Neon', 1, 0, 1.0), 'kamien': ('#4B5464', 'Slate', .95, 0, 0),
}
ALPHA = {'ksiezyc': .014}

BM, XF, RN = {}, Matrix.Identity(4), random.Random(7)


def merge(src, m):
    b = BM.setdefault(m, bmesh.new())
    mp = {v: b.verts.new(XF @ v.co) for v in src.verts}
    for f in src.faces:
        b.faces.new([mp[v] for v in f.verts])
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler([math.radians(r) for r in rot], 'XYZ').to_matrix().to_4x4()


class at:
    """with at(c, rz, rx, ry): local coordinates (degrees)."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0, s=1.0):
        self.M = mtx(c, (rx, ry, rz)) @ Matrix.Scale(s, 4)

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def box(m, c, s, rot=(0, 0, 0)):
    hull(m, [(x * s[0] / 2, y * s[1] / 2, z * s[2] / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], mtx(c, rot))


def beam(m, a, b, t, w=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    w = w or t
    M = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    hull(m, [(x * w / 2, y * t / 2, z * d.length / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], M)


def limb(m, a, b, r1, r2=None, n=6):
    """Round timber from a to b; r2 = 0 gives a point."""
    a, b = Vector(a), Vector(b)
    r2 = r1 * .85 if r2 is None else r2
    d = b - a
    M = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    p = [(r1 * math.cos(q), r1 * math.sin(q), 0) for q in [2 * math.pi * (i + .5) / n for i in range(n)]]
    p += [(r2 * x / r1, r2 * y / r1, d.length) for x, y, _ in p] if r2 > 0 else [(0, 0, d.length)]
    hull(m, p, M)


def log(a, b, r, tip=0.0, n=6):
    """A log with a lighter sawn end or a sharpened tip (length `tip`)."""
    a, b = Vector(a), Vector(b)
    if tip:
        u = (b - a).normalized()
        limb('bal', a, b - u * tip, r, r * .9, n)
        limb('belka', b - u * tip, b, r * .9, 0, n)
    else:
        limb('bal', a, b, r, r * .92, n)


def ball(m, c, s, seed=0, n=12, rot=(0, 0, 0)):
    rr = random.Random(seed)
    p = []
    for i in range(n):
        z = -1 + 2 * (i + .5) / n
        q = math.sqrt(max(0, 1 - z * z))
        a = i * 2.4 + rr.uniform(-.3, .3)
        p.append((q * math.cos(a) * s[0], q * math.sin(a) * s[1], z * s[2]))
    hull(m, p, mtx(c, rot))


def quad(m, pts, two=True):
    """A thin sheet: polygon with both sides."""
    b = bmesh.new()
    p = [Vector(q) for q in pts]
    b.faces.new([b.verts.new(q) for q in p])
    if two:
        b.faces.new([b.verts.new(q) for q in reversed(p)])
    merge(b, m)


def cloth(m, P, nu, nv, two=True, pick=None):
    """Sheet from P(u, v); pick(i, j) may choose another colour per cell (stripes)."""
    for i in range(nu):
        for j in range(nv):
            q = [Vector(P((i + a) / nu, (j + b) / nv)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            mm = pick(i, j) if pick else m
            quad(mm, (q[0], q[1], q[2]), two)
            quad(mm, (q[0], q[2], q[3]), two)


def rope(a, b, sag=0.0, n=1, t=.16, m='lina'):
    a, b = Vector(a), Vector(b)
    prev = a
    for i in range(1, n + 1):
        u = i / n
        p = a.lerp(b, u) - Vector((0, 0, sag * 4 * u * (1 - u)))
        beam(m, prev, p, t)
        prev = p


def lantern(c, s=1.0, hang=0.0):
    x, y, z = c
    if hang:
        beam('zelazo', (x, y, z + .9 * s), (x, y, z + .9 * s + hang), .12)
    hull('zelazo', [(x + a * .62 * s, y + b * .62 * s, z + .55 * s) for a in (-1, 1) for b in (-1, 1)] + [(x, y, z + 1.15 * s)])
    box('zelazo', (x, y, z - .62 * s), (.95 * s, .95 * s, .16 * s))
    box('swiatlo', (x, y, z), (.72 * s, .72 * s, 1.1 * s))


def ring(m, c, r, t, w, n, rot=(0, 0, 0)):
    M = mtx(c, rot)
    for i in range(n):
        q = (2 * math.pi * i / n, 2 * math.pi * (i + 1) / n)
        hull(m, [((r - d) * math.cos(a), (r - d) * math.sin(a), z) for a in q for d in (0, t) for z in (-w / 2, w / 2)], M)


def hook(c, s, m='zloto', d=.16, rz=0.0):
    """The gang's sign: a big fish hook with an eye and a barb, facing -Y."""
    with at(c, rz):
        def b(x, z, w, h, r=0.0):
            box(m, (x * s, 0, z * s), (w * s, d, h * s), (0, r, 0))
        b(.36, .34, .18, .95)
        for i in range(5):
            a = math.radians(-18 - 36 * i)
            b(.36 * math.cos(a), -.12 + .36 * math.sin(a), .18, .27, -math.degrees(a))
        b(-.27, .06, .16, .44, 28)
        b(.36, .92, .32, .32, 45)


# ------------------------------------------------------------------------------------------------------------ goods
def crate(c, s=2.8, rz=0.0, h=None, m='skrzynia', mark=False):
    h = h or s
    with at(c, rz):
        box(m, (0, 0, h / 2), (s, s, h))
        for z in (.2, h - .2):
            box('belka', (0, 0, z), (s + .2, s + .2, .4))
        beam('belka', (-s / 2 + .3, -s / 2 - .04, .3), (s / 2 - .3, -s / 2 - .04, h - .3), .1, .34)
        if mark:
            hook((0, -s / 2 - .14, h * .45), s * .42, 'plotno', .06)


def barrel(c, h=3.4, r=1.3, rz=0.0, lie=False):
    n = 8
    with at(c, rz, 90 if lie else 0):
        q = [2 * math.pi * (i + .5) / n for i in range(n)]
        hull('beczka', [(k * r * math.cos(a), k * r * math.sin(a), z) for a in q for k, z in ((.8, 0), (1, h * .35), (1, h * .65), (.8, h))])
        for z in (.2, .8):
            limb('zelazo', (0, 0, h * z - .16), (0, 0, h * z + .16), r * .985, r * .985, n)


def sack(c, s=1.0, rz=0.0, seed=1):
    x, y, z = c
    ball('worek', (x, y, z + .95 * s), (1.15 * s, .95 * s, 1.05 * s), seed, 13, (0, 0, rz))
    limb('worek', (x, y, z + 1.7 * s), (x + .1, y, z + 2.35 * s), .3 * s, .55 * s, 5)
    limb('lina', (x, y, z + 1.72 * s), (x, y, z + 1.9 * s), .42 * s, .42 * s, 5)


def silk(c, L=4.4, r=.6, rz=0.0, m='morski'):
    with at(c, rz):
        limb(m, (-L / 2, 0, r), (L / 2, 0, r), r, r, 7)
        for x in (-L / 4, L / 4):
            limb('lina', (x - .12, 0, r), (x + .12, 0, r), r * 1.05, r * 1.05, 7)


def silks(c, rz=0.0, L=4.4, r=.6, cols=('morski', 'wino', 'granat', 'plotno', 'zagiel')):
    k = 0
    with at(c, rz):
        for row, n in enumerate((3, 2)):
            for q in range(n):
                silk((RN.uniform(-.25, .25), (q - (n - 1) / 2) * 2.05 * r, row * 1.75 * r), L, r, 0, cols[k % len(cols)])
                k += 1


def coil(c, r=1.2):
    ring('lina', (c[0], c[1], c[2] + .25), r, .55, .5, 8)
    ring('lina', (c[0], c[1], c[2] + .72), r * .88, .5, .45, 8)


def coffer(c, rz=0.0, s=1.0, opened=False):
    with at(c, rz, s=s):
        box('beczka', (0, 0, .9), (3.4, 2.1, 1.8))
        for x in (-1.25, 1.25):
            box('zloto', (x, 0, .92), (.32, 2.24, 1.86))
        prof = [(-1.05, 0), (1.05, 0), (.9, .6), (0, .95), (-.9, .6)]
        with at((0, 1.05 if opened else 0, 1.8), 0, -100 if opened else 0):
            oy = -1.05 if opened else 0
            for m, a, b, k in (('beczka', -1.7, 1.7, 1), ('zloto', -1.41, -1.09, 1.06), ('zloto', 1.09, 1.41, 1.06)):
                hull(m, [(x, oy + y * k, z * k) for x in (a, b) for y, z in prof])
        if opened:
            hull('zloto', [(x, y, 1.75) for x in (-1.45, 1.45) for y in (-.85, .85)] + [(-.6, 0, 2.5), (.5, .2, 2.6), (.2, -.4, 2.45)])
        else:
            box('zloto', (0, -1.1, 1.75), (.6, .2, .7))


def candle(c, h=1.0, r=.22):
    x, y, z = c
    limb('papier', (x, y, z), (x, y, z + h), r, r, 5)
    limb('swiatlo', (x, y, z + h), (x, y, z + h + .55), r * .7, 0, 4)


def candlestick(c, h=2.6):
    x, y, z = c
    limb('srebro', (x, y, z), (x, y, z + .3), .6, .3, 6)
    limb('srebro', (x, y, z + .3), (x, y, z + h), .16, .16, 5)
    limb('srebro', (x, y, z + h), (x, y, z + h + .25), .22, .45, 6)
    candle((x, y, z + h + .25), .8, .2)


def ladder(a, b, w=1.8):
    a, b = Vector(a), Vector(b)
    d = b - a
    side = Vector((-d.y, d.x, 0))
    side = side.normalized() if side.length > .05 else Vector((1, 0, 0))
    for s in (-1, 1):
        beam('belka', a + side * s * w / 2, b + d.normalized() * 1.8 + side * s * w / 2, .32)
    n = int(d.length / 1.4)
    for i in range(1, n + 1):
        q = a.lerp(b, i / (n + .3))
        beam('deska', q - side * w / 2, q + side * w / 2, .22)


def stool(c, s=1.0):
    limb('beczka', c, (c[0], c[1], c[2] + 1.6 * s), .8 * s, .9 * s, 7)


def netload(z0, z1, r=2.6, top=None):
    """A rope net full of goods, hanging: bottom at z0, the rope goes up to `top`."""
    zc = (z0 + z1) / 2
    with at((0, 0, z0 + .7), 12):
        crate((-.9, .4, 0), 2.3, 10)
        crate((1.0, -.7, .1), 1.9, 34)
        barrel((.9, 1.2, .1), 2.4, .9)
        sack((-.2, 0, 2.1), .85, 20, 3)
    n = 8
    lv = [(z0, .5), (z0 + 1.1, r * .92), (zc, r), (z1 - .9, r * .62), (z1, .18)]
    for i in range(n):
        for (za, ra), (zb, rb) in zip(lv, lv[1:]):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + .5) / n
            for q, w in ((a, b), (2 * math.pi * (i + 1) / n, b)):
                beam('lina', (ra * math.cos(q), ra * math.sin(q), za), (rb * math.cos(w), rb * math.sin(w), zb), .13)
    if top:
        beam('lina', (0, 0, z1 - .1), (0, 0, top), .24)


def rail(pts, z, h=3.0):
    """Posts at pts with a pole and a rope between them."""
    prev = None
    for p in pts:
        a, b = Vector((p[0], p[1], z - .3)), Vector((p[0], p[1], z + h + RN.uniform(-.1, .25)))
        limb('belka', a, b, .24, .2, 5)
        if prev:
            q = Vector((p[0], p[1], z))
            beam('deska', prev + Vector((0, 0, h - .15)), q + Vector((0, 0, h - .15)), .24, .34)
            beam('lina', prev + Vector((0, 0, h * .52)), q + Vector((0, 0, h * .48)), .16)
        prev = Vector((p[0], p[1], z))


def window(c, w=2.2, h=2.6, rz=0.0):
    """A lit window facing -Y: a pane, a frame, one bar up and two shutters."""
    with at(c, rz):
        box('okno', (0, 0, 0), (w, .16, h))
        for x in (-w / 2, w / 2, 0):
            box('bal', (x, -.1, 0), (.24 if x else .16, .24, h + .2))
        for z in (-h / 2, h / 2):
            box('bal', (0, -.12, z), (w + .5, .3, .3))
        for s in (-1, 1):
            box('deska2', (s * (w / 2 + .75), -.2, 0), (1.1, .16, h), (0, 0, -s * 14))


def hut(w, d, h, door=0.0, wins=(), roof='zagiel', peak=2.6):
    """A plank cabin on a deck; origin = middle of its front wall at the deck, it goes back to +Y."""
    n = int(w / 1.5)
    for i in range(n):
        x = -w / 2 + (i + .5) * w / n
        box('deska' if (i * 7) % 3 else 'deska2', (x, .15, h / 2), (w / n - .06, .3, h + RN.uniform(-.1, .25)))
    for s in (-1, 1):
        box('deska2', (s * (w / 2 - .15), d / 2, h / 2), (.3, d, h))
        box('bal', (s * w / 2, 0, h / 2), (.6, .6, h + .3))
    box('bal', (0, -.1, h), (w + 1.2, .6, .55))
    # a lean-to roof of patched sails over poles
    for i in range(5):
        x = -w / 2 - .7 + i * (w + 1.4) / 4
        limb('belka', (x, -1.9, h - .15), (x, d, h + peak), .2, .2, 5)
    cloth(roof, lambda u, v: (-w / 2 - 1.0 + u * (w + 2), -2.3 + v * (d + 2.3), h + .1 + v * (peak + .15) - .35 * math.sin(v * math.pi) * abs(math.sin(u * math.pi * 4)) + .15),
          8, 2, True, (lambda i, j: 'plotno' if roof == 'zagiel' and i in (2, 5) else roof))
    if door is not None:
        box('bal', (door, -.12, 2.9), (3.1, .3, 5.9))
        box('okno', (door, -.3, 2.8), (2.3, .1, 5.2))
        cloth('granat', lambda u, v: (door - 1.15 + u * 1.5, -.42 - .12 * math.sin(u * 9), 5.4 - v * 5.0), 3, 1)
    for x in wins:
        window((x, -.12, h * .58))


# ------------------------------------------------------------------------------------------------------------ hall 1
def gate():
    """The lookout: a palisade from wall to wall with a free way of 24 and a guard walk over it."""
    rr = random.Random(3)
    for s in (-1, 1):
        x = 13.4
        while x < 26:
            r = rr.uniform(.85, 1.1)
            h = rr.uniform(8.2, 10.6) + (x - 13) * .14
            log((s * x, rr.uniform(-.2, .3), -3), (s * (x + rr.uniform(-.2, .2)), .2, h), r, 2.0)
            x += r * 1.95
        for z in (3.4, 7.0):
            limb('belka', (s * 12.6, -1.05, z), (s * 26, -1.15, z + rr.uniform(-.3, .3)), .4, .36, 5)
        # two great posts of the gate, a lashed brace
        for y in (-2.6, 2.8):
            log((s * 13.2, y, -3), (s * 12.9, y, 24.5 if s > 0 else 21.5), 1.0, 0, 7)
            limb('lina', (s * 13.0, y, 14.0), (s * 13.0, y, 15.2), 1.2, 1.2, 7)
        beam('belka', (s * 13, -2.6, 10), (s * 8.4, -2.6, 14.6), .7)
        beam('belka', (s * 13, 2.8, 10), (s * 8.4, 2.8, 14.6), .7)
        log((s * 21.5, 2.6, -3), (s * 21.5, 2.6, 15.0), .8, 0, 6)
    for y in (-2.6, 2.8):
        log((-15.6, y, 15.0), (24.0, y, 15.0), .62, 0, 6)
    for i in range(22):
        box('deska' if i % 3 else 'deska2', (-15.0 + i * 1.8, .1 + rr.uniform(-.2, .2), 15.8), (1.65, 7.4 + rr.uniform(-.5, .5), .3))
    rail([(x, -3.3) for x in (-15.4, -11, -6.6, -2.2, 2.2, 6.6)], 15.95)
    with at((16.2, -2.2, 15.95)):
        hut(13.5, 6.4, 6.4, None, (-3.4, 3.4), 'zagiel', 2.0)
    # the gang's banner hangs before the left pier, the horn and the lanterns
    cloth('granat', lambda u, v: (-20.6 + u * 6.2, -1.9 - .35 * math.sin(u * 6 + v * 2), 14.6 - v * (9.6 - abs(u - .5) * 3)), 4, 3)
    limb('belka', (-21.4, -1.8, 14.8), (-13.0, -1.8, 14.8), .26, .26, 5)
    hook((-17.8, -2.35, 9.9), 3.1, 'zloto', .14)
    for x in (-11.2, 11.2):
        lantern((x, -3.3, 14.1), 1.15, .8)
    lantern((13.2, -4.1, 8.4), 1.35, 1.2)
    beam('zelazo', (13.1, -2.8, 10.9), (13.2, -4.4, 10.9), .2)
    ladder((-19.5, 6.6, -.5), (-16.0, 4.0, 15.8), 2.0)
    # the barricade before the palisade: crates, bales, sandbags
    crate((-16.6, -5.2, -.2), 3.6, 8, None, 'skrzynia', True)
    crate((-20.8, -5.0, -.2), 3.2, -14)
    crate((-18.4, -4.8, 3.4), 2.8, 22, None, 'deska')
    barrel((-23.6, -5.4, -.2), 3.8, 1.5)
    crate((17.8, -5.0, -.2), 3.4, -10)
    barrel((21.4, -5.2, -.2), 3.8, 1.5)
    barrel((14.4, -5.6, -.2), 3.6, 1.4)
    for i in range(3):
        sack((23.8 - i * 1.1, -7.4 + i * .4, -.2), 1.05, i * 40, i + 5)


def bell():
    """The alarm bell on a tripod, a brazier-lantern, the sentry's barrel with dice and a mug."""
    top = Vector((0, 0, 12.6))
    for a in (90, 210, 330):
        q = Vector((5.2 * math.cos(math.radians(a)), 5.2 * math.sin(math.radians(a)), -1.2))
        log(q, top + (top - q).normalized() * 1.4, .5, 0, 6)
    limb('lina', (0, 0, 11.6), (0, 0, 12.9), .95, .8, 7)
    beam('zelazo', (0, 0, 11.6), (0, 0, 10.0), .3)
    pro = [(10.2, .5), (9.9, 1.0), (8.6, 1.35), (7.4, 1.7), (6.7, 2.25)]
    for (za, ra), (zb, rb) in zip(pro, pro[1:]):
        limb('zloto', (0, 0, zb), (0, 0, za), rb, ra, 10)
    ball('zelazo', (0, 0, 6.5), (.5, .5, .6), 1, 10)
    rope((0, 0, 6.2), (1.6, -2.6, 2.0), -.3, 3, .18)
    barrel((-4.6, -3.4, -.3), 3.0, 1.35)
    box('kosc', (-4.9, -3.7, 2.95), (.4, .4, .4), (0, 0, 20))
    box('kosc', (-4.2, -3.2, 2.95), (.4, .4, .4), (0, 0, 50))
    limb('srebro', (-4.5, -2.7, 2.7), (-4.5, -2.7, 3.5), .32, .32, 6)
    stool((-7.2, -4.2, -.3))
    coil((4.0, -3.6, 0), 1.3)
    limb('belka', (5.6, 1.8, -1), (5.6, 1.8, 7.6), .3, .26, 5)
    beam('zelazo', (5.6, 1.8, 7.4), (4.4, .6, 7.4), .16)
    lantern((4.4, .6, 5.8), 1.2, .5)


def cargo1():
    """Contraband by a wall: stacked crates, barrels, sacks, a coil of rope."""
    crate((-3.6, 1.4, -.8), 4.0, 6, 4.4, 'skrzynia', True)
    crate((.9, 1.8, -.8), 3.6, -9)
    crate((-1.8, 1.7, 3.5), 3.2, 18, None, 'deska')
    crate((3.9, -.6, -.8), 2.8, 24, None, 'deska')
    barrel((5.2, 2.6, -.8), 4.0, 1.5)
    barrel((8.0, 1.6, -.8), 3.8, 1.45)
    barrel((6.5, -1.4, -.4), 3.4, 1.15, 70, True)
    sack((-6.8, .4, -.5), 1.3, 10, 2)
    sack((-6.0, -1.6, -.4), 1.1, 60, 3)
    sack((-8.6, -.8, -.4), 1.0, 90, 4)
    coil((-2.6, -2.6, 0), 1.4)
    silks((1.2, 1.7, 2.75), 12, 4.0, .55)


def cargo2():
    """Barrels in a pyramid under a tarpaulin, oil and a lantern on a pole."""
    for row, n in enumerate((4, 3, 2)):
        for i in range(n):
            barrel(((i - (n - 1) / 2) * 2.95, 2.4, .85 + row * 2.5), 4.4, 1.45, RN.uniform(-2, 2), True)
    cloth('zagiel', lambda u, v: (-6.9 + u * 7.6, .2 + v * 2.4 - 2.6 * (1 - v) ** 2 * .9, (1.2 + 6.4 * v) + .5 * math.sin(u * 8 + v)), 5, 3)
    for x in (-6.4, 6.4):
        hull('bal', [(x + a, y, z) for a in (-.6, .6) for y, z in ((-2.0, -.6), (2.6, -.6), (.3, 1.4))])
    crate((8.6, .6, -.8), 3.2, -12, None, 'skrzynia', True)
    sack((8.4, .6, 2.4), 1.0, 0, 8)
    limb('belka', (5.6, -1.8, -1), (5.6, -1.6, 8.4), .3, .26, 5)
    beam('belka', (5.6, -1.6, 8.0), (4.0, -2.2, 8.4), .24)
    lantern((4.1, -2.2, 6.6), 1.25, .8)
    coil((-8.6, -.4, 0), 1.3)


def hang():
    """A net of goods and two lanterns on ropes from the roof (origin at the floor, everything over 14)."""
    netload(15.2, 20.6, 2.9, 27)
    for x, y, z in ((5.4, 2.2, 17.2), (-5.0, -2.4, 18.6)):
        beam('lina', (x, y, z + 1), (x * .8, y, 27), .14)
        lantern((x, y, z), 1.25)
    limb('belka', (-4.2, 0, 24.6), (4.4, .4, 24.9), .3, .3, 5)


def frame():
    """A timber frame round a passage (free 21 x 15.6), bent with age, with two lanterns."""
    for s in (-1, 1):
        log((s * 12.6, 0, -2.5), (s * 11.6, .1, 17.2), 1.05, 0, 7)
        log((s * 14.8, 1.8, -2.5), (s * 13.0, 1.9, 14.5), .7, 0, 6)
        beam('belka', (s * 11.8, 0, 11.4), (s * 7.2, 0, 16.4), .8)
        limb('lina', (s * 11.75, 0, 15.6), (s * 11.65, 0, 17.0), 1.25, 1.25, 7)
        lantern((s * 10.9, -2.0, 11.0), 1.25, .7)
        beam('zelazo', (s * 11.8, -.6, 12.8), (s * 10.9, -2.2, 12.8), .18)
    log((-15.4, 0, 17.0), (15.4, .2, 17.6), .95, 0, 7)
    log((-13.5, 1.8, 18.8), (13.8, 1.9, 18.5), .6, 0, 6)
    for i in range(9):
        box('deska2' if i % 2 else 'deska', (-10.4 + i * 2.6, .9, 18.0 + (i % 3) * .1), (2.3, 3.2, .3), (0, RN.uniform(-3, 3), 0))
    hook((0, -1.1, 17.6), 2.0, 'zloto', .2)


# ------------------------------------------------------------------------------------------------------------ hall 2
def dock():
    """The quay on piles at the left (front edge = origin) with a jetty 32 long into the basin; right of it lies the boat."""
    rr = random.Random(5)
    for i in range(9):
        x = -25.4 + i * 1.92
        box('deska' if i % 3 else 'deska2', (x, 4.4 + rr.uniform(-.25, .25), .75), (1.78, 9.2 + rr.uniform(-.5, .5), .4))
    for y in (.6, 8.0):
        limb('belka', (-26.6, y, .25), (-9, y, .25), .4, .4, 6)
    for x in (-25.6, -18, -9.8):
        for y in (.4, 8.6):
            log((x, y, -8), (x, y, 2.4 if y > 5 else .5), .7, 0, 7)
    for i in range(13):
        y = 9.6 + i * 1.75
        box('deska2' if i % 3 == 0 else 'deska', (-15.0 + rr.uniform(-.2, .2), y, .75), (7.4 + rr.uniform(-.5, .5), 1.6, .4))
    for y in (12, 21.5, 31):
        for x in (-18.8, -11.2):
            log((x, y, -9), (x + rr.uniform(-.2, .2), y, 3.6), .75, 0, 7)
            limb('lina', (x, y, 1.2), (x, y, 1.9), .9, .9, 7)
        beam('belka', (-19, y, .3), (-11, y, .3), .5)
    for x0, y0, x1, y1 in ((-25.6, 8.6, -18.8, 12), (-18.8, 12, -18.8, 21.5), (-18.8, 21.5, -18.8, 31), (-18.8, 31, -11.2, 31)):
        rope((x0, y0, 1.9), (x1, y1, 2.2), .7, 3, .24)
    for x, y, d in ((-25.6, 8.6, 1), (-11.2, 31, 1), (-11.2, 12, 1), (-9.8, .4, 1)):
        limb('belka', (x, y, 1), (x, y, 9.6), .36, .3, 6)
        beam('belka', (x, y, 9.2), (x + 1.9, y - .5, 9.6), .28)
        beam('belka', (x, y, 7.8), (x + 1.2, y - .3, 9.4), .2)
        lantern((x + 1.8, y - .5, 7.4), 1.5, .9)
    # goods on the quay
    crate((-23.2, 5.4, .95), 3.6, 5, None, 'skrzynia', True)
    crate((-19.6, 6.2, .95), 2.8, -12, None, 'deska')
    crate((-22.4, 5.6, 4.5), 2.8, 25)
    barrel((-24.6, 1.8, .95), 3.4, 1.3)
    barrel((-21.8, 2.0, .95), 3.4, 1.3)
    silks((-17.0, 3.0, .95), 4, 5.0, .65)
    crate((-16.8, 28.6, .95), 2.8, 12)
    barrel((-16.4, 25.4, .95), 3.2, 1.2)
    sack((-13.0, 28.8, .95), 1.2, 0, 3)
    coil((-12.8, 17, .95), 1.3)
    for i in range(2):
        box('deska', (-13.5, -.6 - i * 1.0, .45 - i * .35), (7, 1.1, .3))
    # the crane's own staging on the right shore, mooring posts in the water
    for i in range(5):
        box('deska' if i % 2 else 'deska2', (18.2 + i * 1.9, 5.0 + rr.uniform(-.2, .2), .75), (1.76, 9.4, .4))
    for x in (17.8, 26.4):
        for y in (.8, 9.2):
            log((x, y, -8), (x, y, .5 if y < 5 else 2.6), .7, 0, 7)
    crate((24.4, 2.2, .95), 3.0, -10, None, 'skrzynia', True)
    coil((19.6, 1.6, .95), 1.2)
    for x, y in ((-7.0, 25.0), (21.0, 24.0)):
        log((x, y, -8), (x + .3, y, 3.4), .8, 0, 7)
        limb('lina', (x + .2, y, 1.4), (x + .25, y, 2.2), 1.0, 1.0, 7)
    rope((-11.2, 12, 2.0), (-8.0, 15.6, 3.2), .5, 3, .22)
    rope((17.8, 9.2, 2.2), (17.0, 14.6, 3.6), .4, 3, .22)


def crane():
    """A hand crane: a post, a long jib with a strut, a tread drum and a net of goods over the boat."""
    log((0, 0, -7), (0, 0, 17.0), 1.15, 0, 8)
    limb('zelazo', (0, 0, 3.2), (0, 0, 4.0), 1.35, 1.35, 8)
    limb('zelazo', (0, 0, 12.6), (0, 0, 13.4), 1.3, 1.3, 8)
    tip = Vector((-15.0, 0, 18.6))
    beam('belka', (3.8, 0, 14.6), tip, 1.0, 1.2)
    beam('belka', (-.4, 0, 6.4), (-8.6, 0, 16.6), .8, .9)
    beam('belka', (0, 0, 17), (-1, 0, 19.6), .8)
    rope((-1, 0, 19.4), tip, 0, 1, .26)
    rope((-1, 0, 19.4), (3.8, 0, 14.8), 0, 1, .26)
    crate((4.6, 0, 11.6), 2.8, 0, 2.6, 'deska')  # the counterweight
    for s in (-1, 1):
        beam('zelazo', (4.6, s * 1.3, 14.4), (4.6, s * 1.3, 11.6), .2)
    ring('zelazo', (-14.6, 0, 17.4), .8, .35, .5, 8, (90, 0, 0))
    with at((-14.7, 0, 0)):
        netload(7.4, 12.4, 2.7, 16.8)
    # the drum
    for y in (-1.9, 1.9):
        ring('belka', (2.4, y, 3.6), 2.6, .5, .4, 10, (90, 0, 0))
        for a in range(0, 180, 60):
            c, s = math.cos(math.radians(a)) * 2.4, math.sin(math.radians(a)) * 2.4
            beam('deska', (2.4 - c, y, 3.6 - s), (2.4 + c, y, 3.6 + s), .28)
        beam('bal', (2.4, y * 1.5, -3), (2.4, y * 1.35, 4.2), .7)
    limb('lina', (2.4, -1.7, 3.6), (2.4, 1.7, 3.6), 1.15, 1.15, 9)
    rope((2.4, 0, 4.7), (.4, 0, 14.8), 0, 1, .22)
    for a, b in (((0, 0, 1), (4.8, 3.4, -2)), ((0, 0, 1), (4.8, -3.4, -2)), ((0, 0, 1), (-3.6, 0, -4))):
        beam('bal', a, b, .8)
    lantern((-7.6, -.9, 12.6), 1.3, 2.4)


def boat():
    """A smugglers' lugger, 30 long, bow at -Y, origin = waterline amidships. One gaff sail, brailed up."""
    #      y     half beam rail/water, z rail, z water, keel
    ST = [(-15.0, .25, .15, 5.6, .6, -.6), (-11.5, 2.5, 1.4, 4.7, -.2, -1.6), (-6.5, 4.3, 3.2, 3.8, -.4, -2.2), (0, 5.0, 4.0, 3.4, -.4, -2.4),
          (7, 4.7, 3.6, 3.8, -.4, -2.2), (12, 3.9, 2.4, 4.9, 0, -1.4), (14.6, 3.3, 1.5, 5.9, .8, -.2)]

    def sec(i):
        y, a, b, zr, zw, zk = ST[i]
        return [Vector((a, y, zr)), Vector((a * .97 + .25, y, zr - (zr - zw) * .32)), Vector((a * .6 + b * .4 + .25, y, zr - (zr - zw) * .66)), Vector((b, y, zw)), Vector((0, y, zk))]
    for i in range(len(ST) - 1):
        a, b = sec(i), sec(i + 1)
        for s in (-1, 1):
            f = Vector((s, 1, 1))
            for j, m in enumerate(('deska2', 'morski', 'bal', 'bal')):
                quad(m, [p * f for p in (a[j], b[j], b[j + 1])])
                quad(m, [p * f for p in (a[j], b[j + 1], a[j + 1])])
            beam('deska', a[0] * f, b[0] * f, .34, .6)
            beam('belka', a[2] * f + Vector((s * .1, 0, 0)), b[2] * f + Vector((s * .1, 0, 0)), .3)
    q = sec(len(ST) - 1)
    quad('deska2', [p * Vector((s, 1, 1)) for s, ps in ((1, q), (-1, list(reversed(q))[1:])) for p in ps])
    for x in (-1.5, 1.5):
        box('zloto', (x, 14.72, 4.3), (1.9, .16, 1.9))
        box('okno', (x, 14.84, 4.3), (1.5, .12, 1.5))
    beam('belka', (0, -13.6, -1.6), (0, -15.6, 7.2), .8, .9)
    limb('belka', (0, -13.2, 5.4), (0, -21.4, 9.2), .36, .2, 6)
    for i in range(12):    # deck
        y = -10 + i * 1.85
        k = next(e for e in range(len(ST) - 1) if ST[e][0] <= y <= ST[e + 1][0])
        u = (y - ST[k][0]) / (ST[k + 1][0] - ST[k][0])
        w = ST[k][1] * (1 - u) + ST[k + 1][1] * u
        box('deska' if i % 2 else 'deska2', (0, y, 1.7), (2 * w - .2, 1.75, .3))
    box('deska', (0, 11.6, 3.6), (7.0, 5.4, .3))
    box('deska2', (0, 8.9, 2.7), (8.4, .3, 1.9))
    # mast with a gaff, the sail brailed to it (a one-sided spar: never a cross)
    limb('belka', (0, -2.2, -1), (0, -1.6, 21.5), .5, .28, 7)
    pk = Vector((0, 9.6, 20.4))
    limb('belka', (0, -1.6, 14.6), pk, .3, .18, 6)
    limb('belka', (0, -1.6, 5.4), (0, 12.6, 7.4), .32, .22, 6)
    cloth('zagiel', lambda u, v: (.9 * math.sin(v * 3.1) * math.sin(u * 3.1) * (1 - u * .4), -1.3 + u * (2.6 + 4.2 * abs(v - .5) * 2 * (1.6 if v > .5 else 1.9)),
                                  6.0 + v * 8.4 + u * (1.2 if v < .5 else 4.6) * abs(v - .5) * 2), 4, 6, True,
          lambda i, j: 'plotno' if j in (2, 3) else 'zagiel')
    limb('lina', (0, -1.7, 9.6), (0, -1.6, 10.2), 1.0, 1.0, 7)
    for s in (-1, 1):
        rope((s * 4.9, -1, 3.8), (0, -1.6, 19.6), 0, 1, .16)
        rope((s * 4.6, 2.6, 3.8), (0, -1.6, 19.6), 0, 1, .16)
    rope((0, -21, 9.0), (0, -1.6, 20.6), 0, 1, .16)
    rope(pk, (0, -1.6, 21), 0, 1, .14)
    crate((-2.0, 3.4, 1.85), 2.8, 6, None, 'skrzynia', True)
    crate((1.6, 4.2, 1.85), 2.4, -14, None, 'deska')
    barrel((2.4, .8, 1.85), 3.0, 1.1)
    barrel((-2.6, -5.6, 1.85), 3.0, 1.1)
    silks((.6, -5.4, 1.85), 82, 4.0, .55)
    coffer((-1.2, 11.6, 3.75), 12, .85)
    for x, y, z in ((2.9, 14.2, 8.2), (0, -16.6, 5.2)):
        if y > 0:
            beam('zelazo', (x, 14.2, 5.6), (x, 14.2, 7.4), .2)
        lantern((x, y, z), 1.35, 0 if y > 0 else 1.2)


def rack():
    """The store: three shelves 30 wide against the rock, full of marked goods, with a ladder and lanterns."""
    W, dz = 30, 5.0
    for i in range(5):
        x = -W / 2 + i * W / 4
        for y in (-2.2, 2.6):
            log((x, y, -2.5), (x, y, 15.6 + (i % 2) * .8), .5, 0, 6)
        beam('belka', (x, -2.4, 1.0), (x, 3, 4.4), .35)
    for k in range(3):
        z = .7 + k * dz
        for y in (-1.6, .1, 1.8):
            box('deska' if (k + int(y)) % 2 else 'deska2', (0, y, z), (W + 1.4, 1.6, .35))
        for y in (-2.55, 2.75):
            beam('belka', (-W / 2 - 1, y, z - .3), (W / 2 + 1, y, z - .3), .4)
    rr = random.Random(11)
    for k in range(3):
        x = -W / 2 + 1.8
        q = k * 2
        while x < W / 2 - 1.6:
            z = .9 + k * dz
            t = q % 5
            if t in (0, 3):
                s = rr.uniform(2.6, 3.5)
                crate((x + .3, .1, z), s, rr.uniform(-8, 8), None, 'skrzynia' if q % 2 else 'deska', t == 0)
                x += s + .7
            elif t == 1:
                barrel((x, .2, z), 3.3, 1.25)
                barrel((x + 2.7, .3, z), 3.3, 1.25)
                x += 5.4
            elif t == 2:
                silks((x + 1.6, 0, z), 90, 3.8, .6)
                x += 5.0
            else:
                sack((x, 0, z), 1.15, rr.uniform(0, 90), q)
                sack((x + 2.1, .3, z), 1.05, rr.uniform(0, 90), q + 1)
                x += 4.4
            q += 1
    ladder((9.4, -6.4, -.4), (9.0, -2.9, 12.0), 2.2)
    for x in (-7.5, 15):
        beam('zelazo', (x, -2.4, 14.6), (x, -4.0, 14.6), .2)
        lantern((x, -3.9, 12.8), 1.3, .6)
    cloth('zagiel', lambda u, v: (-15.6 + u * 14.4, 3.2 - v * 7.4, 17.2 - v * 1.6 - .5 * abs(math.sin(u * 9.4)) * v), 8, 2, True, lambda i, j: 'plotno' if i % 4 == 1 else 'zagiel')


# ------------------------------------------------------------------------------------------------------------ hall 3
R0 = 66.0   # the galleries' origin lies 66 from the middle of the hall


def A(r, deg, z=0.0):
    a = math.radians(deg)
    return Vector((r * math.sin(a), r * math.cos(a) - R0, z))


def deck(r0, r1, a0, a1, z, posts=True, rl=True, gaps=(), base=-3.0, seed=0):
    rr = random.Random(seed)
    n = max(2, int(math.radians(a1 - a0) * r0 / 2.7))
    for i in range(n):
        u, w = a0 + (a1 - a0) * (i + .03) / n, a0 + (a1 - a0) * (i + .97) / n
        ri = r0 - rr.uniform(0, .5)
        hull('deska' if rr.random() < .62 else 'deska2', [A(r, a, z - d) for r in (ri, r1) for a in (u, w) for d in (0, .4)])
    k = max(1, round(math.radians(a1 - a0) * r0 / 11))
    an = [a0 + .8 + (a1 - a0 - 1.6) * i / k for i in range(k + 1)]
    for i, a in enumerate(an):
        p = A(r0 + .5, a)
        if posts:
            log((p.x, p.y, base), (p.x, p.y, z - .4), .72, 0, 7)
            for s in (-1, 1):
                if 0 <= i + s <= k:
                    q = A(r0 + .5, a + s * 2.6)
                    beam('belka', (p.x, p.y, z - 3.2), (q.x, q.y, z - .7), .42)
        else:
            q = A(r1, a, z - 5)
            beam('belka', q, (p.x, p.y, z - .7), .6)
        beam('bal', A(r0 + .1, a, z - .75), A(r1, a, z - .75), .6)
        if i < k:
            beam('belka', A(r0 + .45, a, z - .8), A(r0 + .45, an[i + 1], z - .8), .55, .7)
    if rl:
        m = max(2, round(math.radians(a1 - a0) * r0 / 5.2))
        run = []
        for i in range(m + 1):
            a = a0 + .7 + (a1 - a0 - 1.4) * i / m
            if any(g0 < a < g1 for g0, g1 in gaps):
                if len(run) > 1:
                    rail(run, z)
                run = []
                continue
            p = A(r0 + .3, a)
            run.append((p.x, p.y))
        if len(run) > 1:
            rail(run, z)


def athut(r, a, z, *args, **kw):
    p = A(r, a, z)
    with at(p, -a):
        hut(*args, **kw)


def alantern(r, a, z, s=1.3, hang=.9):
    lantern(A(r, a, z), s, hang)


def laundry(a, b, seed=1):
    """A rope with cloths drying."""
    a, b = Vector(a), Vector(b)
    rope(a, b, 1.0, 4, .14)
    rr = random.Random(seed)
    d = (b - a).normalized()
    n = int((b - a).length / 2.6)
    for i in range(n):
        u = (i + .6) / (n + .2)
        p = a.lerp(b, u) - Vector((0, 0, 4 * u * (1 - u)))
        w, h = rr.uniform(1.3, 2.0), rr.uniform(1.6, 2.8)
        quad(('plotno', 'wino', 'granat', 'plotno', 'zagiel')[i % 5], [p, p + d * w, p + d * w - Vector((0, 0, h)), p - Vector((0, 0, h * .92))])


Z1, Z2 = 10.0, 19.6


def gallery1():
    """Two storeys of galleries, 48 degrees of the wall: two cabins below, a wide one above, stairs and a ladder."""
    deck(61.6, 80, -24, 24, Z1, True, True, ((-23.9, -18.2),), seed=1)
    deck(66.4, 82, -21, 17, Z2, False, True, ((-3.2, 3.2),), seed=2)
    deck(63.8, 67, -3.4, 3.4, Z2, False, False, seed=3)              # the landing of the rope bridge
    for a in (-3.2, 3.2):
        p = A(64.3, a)
        log((p.x, p.y, Z1 - .3), (p.x, p.y, Z2 + 5.4), .55, 0, 6)
        alantern(63.6, a, Z2 + 3.4, 1.25, .85)
        q = A(63.4, a, Z2 + 5.4)
        beam('zelazo', (p.x, p.y, Z2 + 5.4), q, .2)
    athut(69.5, -10.5, Z1, 12.5, 9, 7.4, -2.6, (2.6,), 'zagiel', 1.4)
    athut(69.0, 13, Z1, 13.5, 9, 7.4, 3.4, (-2.8,), 'granat', 1.4)
    athut(71.5, -12, Z2, 14, 9, 5.8, 3.6, (-2.4,), 'granat', 1.8)
    athut(71.0, 11, Z2, 10, 9, 5.4, None, (0,), 'zagiel', 1.6)
    # posts from the lower deck carry the upper one
    for a in (-19.8, -11.2, 11.2, 16):
        p = A(66.8, a)
        log((p.x, p.y, Z1), (p.x, p.y, Z2 - .4), .5, 0, 6)
    # stairs up along the gallery's edge, a ladder to the second storey
    a, b = A(63.6, -34.5, 0), A(64.2, -23.6, Z1)
    d = (b - a)
    fl = Vector((d.x, d.y, 0)).normalized()
    sd = Vector((-fl.y, fl.x, 0))
    n = 10
    rz = math.degrees(math.atan2(fl.y, fl.x))
    for i in range(n):
        q = a.lerp(b, (i + .5) / n)
        box('deska' if i % 2 else 'deska2', (q.x, q.y, (i + 1) * Z1 / n - .2), (d.length / n * .95, 4.6, .35), (0, 0, rz))
    for s in (-1, 1):
        beam('belka', a + sd * s * 2.2 - Vector((0, 0, .6)), b + sd * s * 2.2 - Vector((0, 0, .7)), .5, .9)
    pr = None
    for i in range(4):
        q = a.lerp(b, i / 3) - sd * 2.3
        limb('belka', q, q + Vector((0, 0, 3.3)), .24, .2, 5)
        if pr:
            beam('deska', pr, q + Vector((0, 0, 3.0)), .26, .34)
        pr = q + Vector((0, 0, 3.0))
    ladder(A(63.8, 6.2, Z1), A(66.2, 6.2, Z2), 2.0)
    # life: goods, lanterns under the eaves, a banner, washing
    crate(A(65.0, 19.5, Z1), 2.8, -20, None, 'skrzynia', True)
    barrel(A(64.6, 22.4, Z1), 3.2, 1.2)
    sack(A(64.8, -20.2, Z1), 1.1, 0, 4)
    for r, a, z in ((60.6, -17.5, 6.6), (60.6, 0, 6.8), (60.6, 17.5, 6.6), (65.2, -16, Z2 - 3.0), (65.2, 9, Z2 - 3.0), (65.6, 15.6, Z2 + 2.0)):
        alantern(r, a, z, 1.35, 1.0)
        if z < 8:
            beam('zelazo', A(r - .3, a, z + 2.2), A(62.2, a, z + 2.2), .2)
    p, q = A(61.2, -7.4), A(61.2, 6.6)
    for k, (c, w) in enumerate(((p, 5.0), (q, 5.0))):
        with at((c.x, c.y, Z1 - .9), 0):
            cloth('granat' if k == 0 else 'wino', lambda u, v: (-w / 2 + u * w, -.25 - .3 * math.sin(u * 6 + v * 2), -v * (6.2 - 1.6 * abs(math.sin(u * math.pi * 2)))), 4, 2)
            hook((0, -.72, -2.6), 1.9, 'zloto', .1)
    laundry(A(64.6, -19.5, Z2 + 3.2), A(65.0, -5, Z2 + 3.2), 3)


def gallery2():
    """A narrower gallery, 36 degrees: hammocks and a balcony below, one cabin with a big window above."""
    deck(61.8, 78, -18, 18, Z1, True, True, ((9.5, 14.5),), seed=5)
    deck(65.6, 80, -13, 13, Z2, False, True, ((-3.2, 3.2),), seed=6)
    deck(63.8, 66.2, -3.4, 3.4, Z2, False, False, seed=7)
    for a in (-3.2, 3.2):
        p = A(64.3, a)
        log((p.x, p.y, Z1 - .3), (p.x, p.y, Z2 + 5.4), .55, 0, 6)
        alantern(63.6, a, Z2 + 3.4, 1.25, .85)
        beam('zelazo', (p.x, p.y, Z2 + 5.4), A(63.4, a, Z2 + 5.4), .2)
    athut(70.5, 0, Z2, 15, 9, 5.8, 4.2, (-3.6, -.2), 'zagiel', 1.7)
    athut(69.4, -10, Z1, 11, 8, 7.2, 2.0, (-2.6,), 'granat', 1.4)
    for a in (-12, 12):
        p = A(66.0, a)
        log((p.x, p.y, Z1), (p.x, p.y, Z2 - .4), .5, 0, 6)
    ladder(A(59.5, 12, -.4), A(61.6, 12, Z1), 2.2)
    ladder(A(63.6, -5.4, Z1), A(65.4, -5.4, Z2), 2.0)
    # two hammocks between posts
    for a in (4.4, 11.6):
        b = a + 6
        for q in (a, b):
            p = A(66.6, q)
            limb('belka', (p.x, p.y, Z1), (p.x, p.y, Z1 + 7.4), .3, .28, 5)
        p, q = A(66.6, a, Z1 + 4.6), A(66.6, b, Z1 + 4.6)
        cloth('plotno' if a < 5 else 'zagiel', lambda u, v: p.lerp(q, u) + Vector((0, (v - .5) * 2.6 * math.sin(.35 + u * 2.45), -2.6 * 4 * u * (1 - u) * .7 - 1.2 * math.sin(v * math.pi) * math.sin(u * 3.14))), 6, 2)
    crate(A(64.4, -16, Z1), 3.0, 10, None, 'skrzynia', True)
    crate(A(65.0, -13.0, Z1), 2.4, 30, None, 'deska')
    for r, a, z in ((60.8, -14, 6.6), (60.8, 4, 6.6), (64.8, 9, Z2 - 3.0), (64.8, -9, Z2 - 3.0)):
        alantern(r, a, z, 1.35, 1.0)
        if z < 8:
            beam('zelazo', A(r - .3, a, z + 2.2), A(62.4, a, z + 2.2), .2)
    c = A(61.4, -5)
    with at((c.x, c.y, Z1 - .9)):
        cloth('zagiel', lambda u, v: (-3.4 + u * 6.8, -.25 - .3 * math.sin(u * 6 + v * 2), -v * (5.8 - 1.4 * abs(math.sin(u * math.pi * 2)))), 4, 2)
        hook((0, -.72, -2.5), 1.9, 'plotno', .1)
    laundry(A(64.6, 4, Z2 + 3.1), A(65.0, 12.4, Z2 + 3.1), 5)


def bridge():
    """A rope bridge from the hub (y 8) to a gallery's landing (y 64); origin = the middle of the hall, all over 14."""
    a, b = Vector((0, 8.4, 17.6)), Vector((0, 64.2, Z2))
    f = lambda u: a.lerp(b, u) - Vector((0, 0, 1.5 * 4 * u * (1 - u)))
    n = 34
    rr = random.Random(9)
    for i in range(n):
        q, t = f((i + .5) / n), f((i + 1) / n) - f(i / n)
        box('deska' if rr.random() < .6 else 'deska2', q, (3.6 + rr.uniform(-.4, .5), 1.38, .24), (math.degrees(math.atan2(t.z, t.y)), rr.uniform(-3, 3), rr.uniform(-3, 3)))
    k = 10
    up = lambda u: Vector((0, 0, 3.4 - .8 * math.sin(math.pi * u)))
    for s in (-1, 1):
        o = Vector((s * 1.8, 0, 0))
        for i in range(k):
            u, w = i / k, (i + 1) / k
            beam('lina', f(u) + o, f(w) + o, .24)
            beam('lina', f(u) + o + up(u), f(w) + o + up(w), .28)
            if i:
                beam('lina', f(u) + o, f(u) + o + up(u), .15)
            if s == 1 and i in (1, 3, 5, 7, 9):
                lantern(f(u) + o + up(u) - Vector((0, 0, 1.75)), 1.05, .75)
            if s == -1:
                for j in range(2):
                    v = (i + .25 + j * .5) / k
                    q = f(v) + o + up(v)
                    quad(('zagiel', 'plotno', 'morski', 'wino')[(i * 2 + j) % 4], [q + Vector((0, -.6, 0)), q + Vector((0, .6, 0)), q - Vector((0, 0, 1.6))])


def hub():
    """The look-out hanging from the roof in the middle of the hall: a round deck, a sail tent, a ring of lanterns."""
    z = 17.6
    n = 12
    for i in range(-5, 6):
        x = i * 1.5
        w = math.sqrt(max(0, 8.6 ** 2 - (abs(x) + .5) ** 2))
        box('deska' if i % 3 else 'deska2', (x, 0, z - .2), (1.42, 2 * w, .4))
    ring('belka', (0, 0, z - .55), 8.7, .7, .6, n)
    for a in (0, 60, 120):
        c, s = math.cos(math.radians(a)) * 8.4, math.sin(math.radians(a)) * 8.4
        beam('bal', (-c, -s, z - .75), (c, s, z - .75), .7)
    for i in range(4):      # a rope at each corner, up to the roof
        a = math.radians(45 + 90 * i)
        c = Vector((math.cos(a), math.sin(a), 0))
        limb('belka', c * 8.2 + Vector((0, 0, z - .6)), c * 8.2 + Vector((0, 0, z + 7.4)), .42, .36, 6)
        beam('lina', c * 8.2 + Vector((0, 0, z + 7)), c * 4.2 + Vector((0, 0, 38.6)), .34)
        lantern(c * 9.2 + Vector((0, 0, z + 4.4)), 1.5, 1.1)
        beam('zelazo', c * 8.2 + Vector((0, 0, z + 6.9)), c * 9.5 + Vector((0, 0, z + 6.9)), .22)
        for da in (-1, 1):  # short rails beside the bridges
            q = Vector((math.cos(a + da * .4), math.sin(a + da * .4), 0))
            limb('belka', q * 8.3 + Vector((0, 0, z - .3)), q * 8.3 + Vector((0, 0, z + 3.2)), .24, .2, 5)
            beam('deska', c * 8.2 + Vector((0, 0, z + 3)), q * 8.3 + Vector((0, 0, z + 3)), .26)
    # the tent: a patched sail on a middle mast
    limb('belka', (0, 0, z), (0, 0, z + 12.4), .5, .3, 7)
    m = 16
    for i in range(m):
        a, b = 2 * math.pi * i / m + math.pi / 4, 2 * math.pi * (i + 1) / m + math.pi / 4
        e = lambda q, r, h: Vector((r * math.cos(q), r * math.sin(q), h))
        ra = 8.9 if i % 4 == 0 else (7.4 if i % 4 != 2 else 6.9)
        rb = 8.9 if (i + 1) % 4 == 0 else (7.4 if (i + 1) % 4 != 2 else 6.9)
        ha = 7.2 if i % 4 == 0 else (6.3 if i % 4 != 2 else 6.0)
        hb = 7.2 if (i + 1) % 4 == 0 else (6.3 if (i + 1) % 4 != 2 else 6.0)
        c = 'zagiel' if (i // 2) % 2 else 'plotno'
        quad(c, [e(a, ra, z + ha), e(b, rb, z + hb), e(b, 3.6, z + 8.8)])
        quad(c, [e(a, ra, z + ha), e(b, 3.6, z + 8.8), e(a, 3.6, z + 8.8)])
        quad(c, [e(a, 3.6, z + 8.8), e(b, 3.6, z + 8.8), Vector((0, 0, z + 12.0))])
    ball('swiatlo', (0, 0, z + 5.6), (.9, .9, 1.1), 3, 12)
    ring('zelazo', (0, 0, z + 5.6), 1.15, .2, .2, 8)
    crate((-3.6, 2.8, z), 2.8, 20, None, 'skrzynia', True)
    barrel((3.6, 3.2, z), 3.2, 1.2)
    # lanterns under the deck
    for i in range(6):
        a = math.radians(60 * i + 30)
        lantern((6.4 * math.cos(a), 6.4 * math.sin(a), z - 2.6), 1.15, .7)


def moon():
    """Under the sinkhole: roots over its rim, faint moonbeams, a rope with a bucket. Origin at the floor."""
    rr = random.Random(21)
    for i in range(16):
        a = 2 * math.pi * i / 16 + rr.uniform(-.12, .12)
        r = rr.uniform(14.6, 16.6)
        p = Vector((r * math.cos(a), r * math.sin(a), 33))
        th = rr.uniform(.45, 1.0)
        L = rr.uniform(9, 17) if i % 2 else rr.uniform(5, 9)
        for k in range(4):
            q = p + Vector((-math.cos(a) * rr.uniform(.2, 1.9) + rr.uniform(-1.2, 1.2), -math.sin(a) * rr.uniform(.2, 1.9) + rr.uniform(-1.2, 1.2), -L / 4))
            limb('korzen', p, q, th * (1 - k * .22), th * (1 - (k + 1) * .22) + .04, 5)
            if k == 1:
                limb('korzen', q, q + Vector((rr.uniform(-2.4, 2.4), rr.uniform(-2.4, 2.4), -rr.uniform(2.5, 5))), th * .4, .05, 4)
            p = q
    for (r0, r1, dx, dy) in ((11, 13, 0, 0), (6.5, 8, 2.0, -1.4), (3.2, 4.2, -3.6, 2.2)):
        m = 24
        for i in range(m):
            a, b = 2 * math.pi * i / m, 2 * math.pi * (i + 1) / m
            quad('ksiezyc', [(dx + r0 * math.cos(a), dy + r0 * math.sin(a), 36), (dx + r0 * math.cos(b), dy + r0 * math.sin(b), 36),
                             (dx + 3 + r1 * math.cos(b), dy - 3 + r1 * math.sin(b), -.5), (dx + 3 + r1 * math.cos(a), dy - 3 + r1 * math.sin(a), -.5)], False)


def bar():
    """The barrel bar: a counter of planks over barrels, a wall of casks with taps, shelves with jugs (20 wide)."""
    for i in range(5):
        barrel((-8 + i * 4, -3.4, -.6), 4.0, 1.5)
    box('deska', (0, -3.8, 3.55), (20.6, 2.0, .35))
    box('deska2', (0, -2.4, 3.5), (20.2, .9, .35))
    for row, n in enumerate((5, 4)):
        for i in range(n):
            x = (i - (n - 1) / 2) * 3.9
            barrel((x, 4.6, 1.7 + row * 3.4), 4.8, 1.9, 0, True)
            limb('zloto', (x, -.2, 1.0 + row * 3.4), (x, -.75, .9 + row * 3.4), .16, .2, 5)
    for x in (-10.6, 10.6):
        beam('bal', (x, 1.6, -2), (x, 1.6, 9.8), .8)
        beam('belka', (x, 1.6, 9.3), (x * .97, -4.4, 9.7), .5)
    for i in range(6):
        x = -7.6 + i * 2.7
        k = i % 3
        if k == 0:
            limb('srebro', (x, -3.9, 3.7), (x, -3.9, 4.6), .36, .4, 6)
        elif k == 1:
            limb('morski', (x, -3.7, 3.7), (x, -3.7, 4.9), .45, .4, 6)
            limb('morski', (x, -3.7, 4.9), (x, -3.7, 5.6), .2, .16, 5)
        else:
            candle((x, -3.6, 3.7), .9)
    for x in (-9, -3.6, 2.2, 7.4):
        stool((x, -6.8, -.2), 1.15)
    log((-10.4, -4.0, 9.6), (10.4, -4.0, 9.6), .36, 0, 6)
    for x in (-6.5, 6.5):
        lantern((x, -4.0, 7.2), 1.3, 1.4)


def table():
    """The council's long table (20) with the map, candles, knives and mugs, two benches and the chief's chair."""
    for y in (-1.25, 0, 1.25):
        box('deska' if y else 'deska2', (0, y, 3.1), (20, 1.2, .4))
    for x in (-8, 0, 8):
        for s in (-1, 1):
            beam('bal', (x, s * 1.9, -.6), (x, s * .7, 3.0), .5)
        beam('belka', (x, -1.6, 1.4), (x, 1.6, 1.4), .35)
    for s in (-1, 1):
        box('deska', (0, s * 3.4, 1.7), (17.6, 1.4, .35))
        for x in (-7, 0, 7):
            box('bal', (x, s * 3.4, .5), (.6, 1.1, 2.2))
    with at((-1.5, 0, 3.34), 4):
        box('papier', (0, 0, 0), (7.6, 3.2, .06))
        for a, b in (((-3.2, -.6), (-1.4, .5)), ((-1.4, .5), (.4, -.2)), ((.4, -.2), (2.8, .8)), ((.4, -.2), (1.2, -1.2))):
            beam('tusz', (*a, .06), (*b, .06), .05, .16)
        box('wino', (2.8, .8, .07), (.6, .6, .05), (0, 0, 45))
    limb('srebro', (1.6, .7, 3.3), (1.9, .75, 5.0), .1, .1, 4)
    for x in (-8.2, 4.6, 8.4):
        candlestick((x, .2, 3.3), 1.2)
    for x, y in ((-6.6, -1), (5.8, -1.1), (7.2, 1), (-5.8, 1.1)):
        limb('srebro', (x, y, 3.3), (x, y, 4.1), .34, .38, 6)
    with at((11.8, 0, 0), 90):
        box('deska2', (0, 0, 2.0), (2.6, 2.4, .4))
        box('deska2', (0, 1.1, 4.4), (2.6, .4, 5.0))
        for x in (-1.1, 1.1):
            box('bal', (x, 0, 1), (.4, 2.2, 2.4))
            box('bal', (x, 1.1, 4.8), (.4, .5, 6.2))


def rug():
    """Overlapping rugs, flat (0.36 high at most): 30 x 15."""
    def one(c, w, d, rz, m, e, z):
        with at((c[0], c[1], 0), rz):
            box(m, (0, 0, z), (w, d, .1))
            for s in (-1, 1):
                box(e, (s * (w / 2 - .8), 0, z + .02), (.6, d - .8, .1))
                box(e, (0, s * (d / 2 - .8), z + .02), (w - 1.8, .5, .1))
                for i in range(int(d / 1.5)):
                    box('plotno', (s * (w / 2 + .3), -d / 2 + .7 + i * 1.5, z), (.6, .6, .08))
            for x in (-w / 4, 0, w / 4):
                box(e, (x, 0, z + .025), (d * .22, d * .22, .1), (0, 0, 45))
    one((-6, .6), 16, 9, 7, 'granat', 'zloto', .06)
    one((7.4, -1.0), 15, 8.4, -9, 'wino', 'plotno', .16)
    one((.4, 3.6), 9, 5.4, 24, 'morski', 'plotno', .26)


# ------------------------------------------------------------------------------------------------------------ hall 4
def throne():
    """The chief's corner (44 wide): a stage of ship's planks, a sail canopy, the bed, the high chair, the loot."""
    rr = random.Random(31)
    for k, (w, y0, z) in enumerate(((32, -3.6, .9), (28, -1.0, 2.0))):
        n = int(w / 2)
        for i in range(n):
            box('deska' if rr.random() < .6 else 'deska2', (-w / 2 + (i + .5) * w / n, y0 + 11, z - .2), (w / n - .08, 22 + rr.uniform(-.3, .3), .4))
        box('bal', (0, y0 + .2, z - .9), (w, .5, 1.5))
        for x in range(-int(w / 2) + 1, int(w / 2), 5):
            box('zloto', (x, y0 - .08, z - .75), (.5, .14, .5), (0, 45, 0))
    # the back: a dark sail
    cloth('granat', lambda u, v: (-13 + u * 26, 16.4 - .5 * math.sin(u * 15) + .8 * math.sin(v * 3), 17.0 - v * 15), 13, 3)
    for s in (-1, 1):       # gilded lozenges down its sides
        for i in range(4):
            box('zloto', (s * 9.6, 15.3, 14.2 - i * 2.6), (1.0, .16, 1.0), (0, 45, 0))
    # four masts, spars, the canopy falling in two great wings
    for s in (-1, 1):
        log((s * 13.4, 0, -2), (s * 13.0, .3, 17.6), .8, 0, 7)
        log((s * 13.4, 15.6, -2), (s * 13.2, 15.6, 19.0), .7, 0, 7)
        limb('zloto', (s * 13.0, .3, 17.6), (s * 13.0, .3, 19.4), .75, 0, 7)
        limb('lina', (s * 13.1, .3, 14.6), (s * 13.05, .3, 15.8), 1.0, 1.0, 7)
    log((-13.2, .2, 15.4), (13.2, .2, 15.4), .5, 0, 6)
    st = lambda i, j: ('zagiel', 'zagiel', 'plotno')[i % 3]
    cloth('zagiel', lambda u, v: (-13.6 + u * 27.2, -.9 + v * 17.4, 15.9 + 4.6 * (1 - (2 * u - 1) ** 2) * (.35 + .65 * v) - 1.0 * abs(math.sin(u * 9.42)) * (1 - v)), 12, 3, True, st)
    cloth('zagiel', lambda u, v: (-13.6 + u * 27.2, -1.05 - .15 * math.sin(u * 30), 15.9 + 4.6 * (1 - (2 * u - 1) ** 2) * .35 - 1.0 * abs(math.sin(u * 9.42)) - v * (2.6 - 1.2 * abs(math.sin(u * 18.8)))), 24, 1, True,
          lambda i, j: 'plotno' if (i // 2) % 3 == 2 else 'zagiel')
    for s in (-1, 1):       # curtains tied to the front masts
        cloth('wino', lambda u, v: (s * (13.3 - u * (4.6 if v < .1 else 4.6 * (1 - 1.35 * math.sin(min(1, v * 1.25) * 1.57) * .62))), -.5 - .45 * math.sin(u * 14), 15.2 - v * 13.2), 6, 5)
        ring('zloto', (s * 12.2, -.4, 6.6), 1.25, .3, .5, 7)
    # the high chair on a rug before the hook
    box('wino', (0, 4.6, 2.08), (9.0, 11.6, .14))
    for s in (-1, 1):
        box('zloto', (s * 4.0, 4.6, 2.12), (.4, 11.0, .14))
    with at((0, 9.6, 2.1)):
        box('deska2', (0, 0, 1.4), (5.0, 4.2, 1.0))
        box('wino', (0, -.2, 2.1), (4.0, 3.6, .6))
        hull('deska2', [(x, y, z) for x, z in ((-2.4, 1), (2.4, 1), (2.2, 7.4), (0, 9.4), (-2.2, 7.4)) for y in (1.8, 2.4)])
        hull('wino', [(x, y, z) for x, z in ((-1.7, 2), (1.7, 2), (1.5, 6.6), (0, 7.9), (-1.5, 6.6)) for y in (1.6, 1.8)])
        for s in (-1, 1):
            box('bal', (s * 2.5, 0, 2.0), (.7, 4.2, 4.0))
            box('zloto', (s * 2.5, -2.0, 4.1), (.9, .9, .5))
            limb('bal', (s * 2.3, 2.1, 6.8), (s * 3.2, 1.9, 10.2), .4, 0, 5)
    # the bed on the left, furs and cushions
    with at((-9.0, 9.2, 2.0), 8):
        box('bal', (0, 0, .9), (7.0, 10.0, 1.4))
        box('plotno', (0, 0, 1.9), (6.4, 9.4, 1.0))
        box('morski', (0, -1.6, 2.45), (6.9, 6.4, .5))
        ball('worek', (.4, -2.6, 2.7), (3.0, 1.9, .5), 4, 14, (0, 0, 20))
        for x in (-1.6, 1.6):
            ball('wino' if x < 0 else 'zagiel', (x, 3.3, 2.9), (1.5, .9, .6), 6, 12)
        hull('deska2', [(x, y, z) for x, z in ((-3.6, 0), (3.6, 0), (3.6, 4.4), (0, 6.2), (-3.6, 4.4)) for y in (4.8, 5.3)])
        for x in (-3.3, 3.3):
            box('bal', (x, -4.9, 1.6), (.6, .6, 3.4))
    # loot on the right and on the steps
    coffer((8.6, 6.4, 2.0), -24, 1.35, True)
    coffer((10.4, 10.8, 2.0), -50, 1.15)
    coffer((7.0, 11.6, 2.0), -10, 1.0, True)
    hull('zloto', [(8 + 3.8 * math.cos(a), 3.0 + 1.9 * math.sin(a), 2.0) for a in [i * .7 for i in range(9)]] + [(7.4, 3.2, 3.3), (8.6, 2.8, 3.0)])
    silks((10.8, 2.6, 2.0), 80, 4.4, .6)
    for x, y, z in ((-4.2, .6, 2.0), (4.2, .6, 2.0), (-14.6, -2.2, .9), (14.6, -2.2, .9)):
        candlestick((x, y, z), 4.2)
    for x in (-13.1, 13.1):
        lantern((x * .86, -1.6, 12.2), 1.6, 1.6)
    coffer((-13.0, -2.4, .9), 14, 1.0)


def banners():
    """Two long sails with the gang's hook on a rail between poles (18 wide, 16 high), an iron fire bowl between them."""
    for x in (-9, 9):
        log((x, 1.0, -2.5), (x, 1.0, 15.9), .55, 0, 6)
        limb('lina', (x, .7, 14.7), (x, .7, 15.7), .8, .8, 7)
    log((-9.3, .4, 15.4), (9.3, .4, 15.4), .4, 0, 6)
    for s in (-1, 1):
        cloth('wino', lambda u, v: (s * 4.9 - 3.2 + u * 6.4, -.1 - .4 * math.sin(u * 7 + v * 3), 15.2 - v * (13.4 - 2.6 * abs(u - .5) * 2)), 5, 4, True,
              (lambda i, j: 'granat' if j < 3 else 'zloto') if s < 0 else (lambda i, j: 'zagiel' if j < 3 else 'plotno'))
        hook((s * 4.9 - .3, -.75, 9.6), 2.9, 'zloto' if s < 0 else 'plotno', .14)
    for a in (90, 210, 330):
        q = Vector((1.5 * math.cos(math.radians(a)), -3 + 1.5 * math.sin(math.radians(a)), -.8))
        limb('zelazo', q, (0, -3, 4.2), .2, .2, 5)
    limb('zelazo', (0, -3, 3.8), (0, -3, 5.4), .8, 1.7, 8)
    for i in range(4):
        a = i * 1.7
        limb('swiatlo', (math.cos(a) * .7, -3 + math.sin(a) * .7, 5.2), (math.cos(a) * .5, -3 + math.sin(a) * .5, 6.6 + (i % 2) * .8), .55, 0, 5)


def chandelier():
    """A wagon wheel with eight lanterns, on chains from the roof (the wheel at 15.6)."""
    z = 17.4
    ring('belka', (0, 0, z), 7.4, 1.0, .9, 16)
    ring('zelazo', (0, 0, z), 7.6, .22, .6, 16)
    limb('bal', (0, 0, z - 1.0), (0, 0, z + 1.2), 1.2, 1.0, 9)
    for i in range(8):
        a = math.pi * i / 4
        c = Vector((math.cos(a), math.sin(a), 0))
        beam('deska', c * .9 + Vector((0, 0, z)), c * 6.6 + Vector((0, 0, z)), .5, .6)
        lantern(c * 7.0 + Vector((0, 0, z - 1.6 + .55 if i % 2 else z + 1.6)), 1.25)
        if i % 2 == 0:
            beam('zelazo', c * 6.8 + Vector((0, 0, z + .4)), Vector((0, 0, z + 7.6)), .2)
    beam('zelazo', (0, 0, z + 7.2), (0, 0, z + 13), .4)
    ring('zelazo', (0, 0, z + 7.6), .8, .25, .3, 7)
    for i in range(8):
        a, b = math.pi * i / 4, math.pi * (i + 1) / 4
        rope((7.2 * math.cos(a), 7.2 * math.sin(a), z - .4), (7.2 * math.cos(b), 7.2 * math.sin(b), z - .4), .7, 2, .12, 'zloto')


def loot():
    """A heap of loot (16 wide): open coffers, coins, silver, silk, a rolled rug and a gilded frame."""
    hull('zloto', [(5.6 * math.cos(a), .4 + 2.6 * math.sin(a), -.6) for a in [i * .63 for i in range(10)]] +
         [(3.2 * math.cos(a), .8 + 1.4 * math.sin(a), 1.2) for a in [i * 1.05 for i in range(6)]] + [(.3, .9, 2.0)])
    coffer((-4.6, 1.2, -.3), 18, 1.4, True)
    coffer((4.8, 1.6, -.3), -22, 1.2, True)
    coffer((.2, 3.4, .4), 4, 1.5)
    crate((-8.2, 2.4, -.8), 3.2, -8)
    silks((-7.6, -1.2, -.2), 24, 4.4, .6)
    silk((-8.2, 2.2, 2.4), 4.2, .6, 30, 'wino')
    for x, y, z in ((1.8, -.6, .9), (2.8, -1.4, .3), (-1.2, -1.0, .8)):
        limb('srebro', (x, y, z), (x, y, z + .9), .25, .65, 7)
    candlestick((7.4, -.6, -.2), 3.6)
    candlestick((-2.0, 3.4, .4), 4.4)
    with at((6.6, 4.0, 3.2), -14, -12):
        box('zloto', (0, 0, 0), (5.6, .4, 7.0))
        box('granat', (0, -.24, 0), (4.4, .1, 5.8))
        hull('plotno', [(x, -.32, z) for x, z in ((-1.6, -2.4), (1.6, -2.4), (.9, .4), (-.9, .4))])
        ball('plotno', (0, -.3, 1.3), (.8, .12, 1.0), 2, 12)
    silk((2.4, 4.6, .2), 7.0, .8, 78, 'zagiel')


def mapwall():
    """The planning wall (24 wide): a big map with pins and thread, the wanted poster, weapons, a desk with a ledger."""
    for i in range(10):
        box('deska2' if i % 3 == 1 else 'deska', (-10.6 + i * 2.35, 1.2, 6.2 + RN.uniform(-.2, .2)), (2.25, .4, 12.6))
    for x in (-12, 0, 12):
        log((x, 2.0, -2.5), (x, 2.0, 14.0), .6, 0, 6)
    beam('bal', (-12.2, .9, 13.6), (12.2, .9, 13.6), .6)
    box('papier', (-4.6, .92, 8.0), (11.6, .1, 7.4), (0, 1.5, 0))
    pts = [(-9, 6.2), (-7, 8.4), (-4.4, 7.4), (-2.2, 9.6), (.2, 8.8)]
    for a, b in zip(pts, pts[1:]):
        beam('wino', (a[0], .8, a[1]), (b[0], .8, b[1]), .1, .2)
    for i, (x, z) in enumerate(pts):
        limb('zloto', (x, .85, z), (x, .5, z), .2, .28, 6)
    for x, z, w, h in ((-7.6, 10.2, 2.2, 1.0), (-3.4, 5.6, 3.0, .9), (-1.0, 6.6, 1.2, 1.6)):
        hull('tusz', [(x + a * w / 2, .84, z + b * h / 2) for a, b in ((-1, -.3), (-.4, 1), (.6, .7), (1, -.4), (0, -1))] + [(x, .86, z)])
    # the wanted poster of Ruben the Scar pinned with a dagger
    box('papier', (5.2, .88, 8.8), (4.2, .1, 5.8), (0, -3, 0))
    ball('tusz', (5.2, .82, 9.6), (.95, .06, 1.15), 5, 12)
    box('tusz', (5.2, .8, 7.7), (2.2, .06, 1.0))
    box('tusz', (5.2, .8, 6.6), (3.0, .06, .35))
    limb('srebro', (5.3, -.4, 11.3), (5.3, .9, 11.2), .22, .1, 4)
    limb('bal', (5.3, -1.4, 11.4), (5.3, -.4, 11.3), .2, .24, 5)
    # sabres and an axe on the right
    for i in range(3):
        x = 8.8 + i * 1.1
        beam('srebro', (x, .7, 5.4), (x + .5, .7, 10.4), .12, .4)
        beam('beczka', (x - .15, .7, 4.0), (x, .7, 5.4), .3)
        ball('zloto', (x, .6, 5.3), (.42, .3, .36), 1, 9)
    box('deska2', (-4, -2.6, 3.2), (12, 3.6, .4))
    for x in (-9, 1):
        box('bal', (x, -2.6, 1.0), (.7, 3.0, 4.2))
    box('beczka', (-5.6, -2.6, 3.55), (2.6, 1.9, .3))
    box('papier', (-5.6, -2.6, 3.75), (2.3, 1.7, .1))
    candlestick((-1.0, -2.2, 3.4), 1.6)
    candle((-8.4, -2.2, 3.4), 1.2)
    limb('papier', (.2, -3.4, 3.8), (-2.6, -3.0, 3.8), .35, .35, 6)
    coffer((8.6, -1.8, -.3), -8, 1.1)
    lantern((-11.4, -.6, 10.2), 1.35, 1.4)
    lantern((11.6, -.6, 10.6), 1.35, 1.2)


# ------------------------------------------------------------------------------------------------------------ hall 5
def garland():
    """A rope with seven lanterns and pennants, 72 long along X, from 22.5 down to 16.4 (all over 14)."""
    f = lambda u: Vector((-36 + 72 * u, 0, 22.6 - 5.0 * 4 * u * (1 - u)))
    for i in range(14):
        beam('lina', f(i / 14), f((i + 1) / 14), .22)
    for i in range(7):
        lantern(f((i + .5) / 7) - Vector((0, 0, 1.75)), 1.25, .5)
    for i in range(21):
        if i % 3 != 1:
            q = f((i + .5) / 21)
            quad(('zagiel', 'plotno', 'morski', 'wino')[i % 4], [q - Vector((.75, 0, 0)), q + Vector((.75, 0, 0)), q - Vector((0, 0, 2.0))])


def deckfloor():
    """The ring in the middle of the council hall: a round floor of ship's planks with the painted hook (0.3 high)."""
    rr = random.Random(3)
    R = 17.0
    for i in range(-8, 9):
        x = i * 2.0
        w = math.sqrt(max(0, R * R - (abs(x) + .4) ** 2))
        y = -w
        while y < w - .5:
            e = min(w, y + rr.uniform(7, 13))
            if w - e < 2.5:
                e = w
            box('deska' if rr.random() < .5 else 'deska2', (x, (y + e) / 2, -.1), (1.9, e - y - .14, .56 + rr.uniform(-.04, .04)))
            y = e
    ring('bal', (0, 0, -.1), R + .7, .8, .62, 20)
    with at((0, 0, .235), 0, -90):
        hook((0, 0, 0), 10.5, 'plotno', .05)
    ring('plotno', (0, 0, .24), 14.6, .4, .05, 20)


def runner():
    """A worn carpet 8 x 44 along Y (0.2 high)."""
    box('wino', (0, 0, .06), (8, 44, .16))
    for s in (-1, 1):
        box('zloto', (s * 3.3, 0, .08), (.5, 43, .16))
        for i in range(9):
            box('plotno', (-3.6 + i * .9, s * 22.4, .05), (.3, .8, .1))
    for i in range(7):
        box('zloto', (0, -18 + i * 6, .085), (2.2, 2.2, .16), (0, 0, 45))
        box('granat', (0, -18 + i * 6, .1), (1.3, 1.3, .16), (0, 0, 45))


def stand():
    """The betting stand by the boar pit (28 wide): three rows of benches, a sail awning, the board with stakes."""
    rr = random.Random(51)
    for k in range(3):
        for i in range(7):
            box('deska' if (i + k) % 3 else 'deska2', (-12 + i * 4, -3.2 + k * 3.4, 1.6 + k * 2.2), (3.9, 2.0, .4))
        for x in (-13, -4.4, 4.4, 13):
            box('bal', (x, -3.2 + k * 3.4, .2 + k * 1.1), (.7, 1.4, 2.6 + k * 2.2))
    for s in (-1, 0, 1):
        log((s * 14, -5.0, -3), (s * 14, -5.0, 13.4), .75, 0, 7) if s else None
        log((s * 14, 6.4, -3), (s * 14, 6.4, 17.4), .7, 0, 6)
    log((-15.4, -5.0, 13.2), (15.4, -5.0, 13.4), .5, 0, 6)
    cloth('zagiel', lambda u, v: (-15 + u * 30, -6.6 + v * 13.4, 12.6 + v * 4.6 - 1.1 * abs(math.sin(u * math.pi * 4)) * math.sin(.4 + v * 2.6)), 16, 3, True, lambda i, j: 'plotno' if (i // 2) % 2 else 'zagiel')
    cloth('zagiel', lambda u, v: (-15 + u * 30, -6.65, 12.6 - .45 * abs(math.sin(u * math.pi * 4)) - v * (2.0 - 1.2 * abs(math.sin(u * math.pi * 8)))), 32, 1, True, lambda i, j: 'plotno' if (i // 4) % 2 else 'zagiel')
    for x in (-8, 8):
        lantern((x, -5.6, 9.8), 1.5, 2.2)
    with at((0, -5.4, 0)):      # the stakes' board: marks in chalk and a boar's skull over it
        box('deska2', (0, 0, 5.0), (7.0, .4, 4.6))
        for x in (-3.2, 3.2):
            box('bal', (x, .1, 3.0), (.5, .5, 9.0))
        for i in range(4):
            for j in range(2 + (i * 2) % 4):
                box('plotno', (-2.6 + j * .55, -.24, 6.4 - i * 1.0), (.14, .08, .7), (0, 12, 0))
            box('zloto', (2.2, -.26, 6.4 - i * 1.0), (.6, .1, .6))
        ball('kosc', (0, -.4, 8.8), (1.3, .9, 1.6), 3, 12)
        for s in (-1, 1):
            limb('kosc', (s * .8, -.9, 8.0), (s * 1.9, -1.5, 8.9), .32, .26, 5)
            limb('kosc', (s * 1.9, -1.5, 8.9), (s * 2.0, -1.7, 10.2), .26, 0, 5)
    barrel((11.0, -6.6, -.3), 3.2, 1.25)
    stool((-10.6, -6.8, -.3), 1.1)
    stool((8.2, -7.0, -.3), 1.0)


def stable():
    """The boars' stalls (46 wide, 14 deep): log walls, barred gates, a sagging thatch, hay, a trough before them."""
    rr = random.Random(41)
    W = 46
    xs = [-23, -11.5, 0, 11.5, 23]
    for x in xs:
        log((x, -4.0, -3), (x, -4.2, 13.6), .95, 0, 7)
        log((x, 7.0, -3), (x, 7.0, 16.6), .8, 0, 6)
        for z in (1.0, 2.8, 4.6):
            limb('bal', (x, -4, z), (x, 7, z + .2), .7, .7, 6)
    log((-24.6, -4.1, 13.2), (24.6, -4.1, 13.6), .75, 0, 7)
    log((-24.6, 6.8, 16.4), (24.6, 6.8, 16.2), .6, 0, 6)
    for i in range(12):      # the thatch in shaggy bundles
        x = -W / 2 - .6 + (i + .5) * (W + 1.2) / 12
        y0 = -7.2 + rr.uniform(-.7, .5)
        hull('siano' if i % 4 else 'worek', [(x + s * 2.1, y0, 12.0 + rr.uniform(-.5, .3)) for s in (-1, 1)] + [(x + s * 2.0, y0 + .6, 13.6) for s in (-1, 1)] +
             [(x + s * 2.05, 9, z) for s in (-1, 1) for z in (17.0, 18.6)] + [(x, 0, 15.9 + rr.uniform(-.2, .5))])
    for i in range(4):
        a, b = xs[i] + 1.0, xs[i + 1] - 1.0
        if i == 2:           # one gate stands open
            with at((a, -4.4, 0), -28):
                gate_leaf(b - a)
        else:
            with at((a, -4.4, 0)):
                gate_leaf(b - a)
        ball('siano', ((a + b) / 2, 3.6, .2), (4.2, 3.4, 1.7), i, 14)
        if i != 1:
            lantern(((a + b) / 2, -5.4, 10.4), 1.35, 1.9)
    # tusks on the front beam: the war boars' house
    for x in (-11.5, 0, 11.5):
        ball('kosc', (x, -5.4, 12.0), (1.15, .9, 1.5), 3, 12)
        for s in (-1, 1):
            limb('kosc', (x + s * .7, -6.0, 11.2), (x + s * 1.7, -6.6, 12.0), .3, .24, 5)
            limb('kosc', (x + s * 1.7, -6.6, 12.0), (x + s * 1.8, -6.8, 13.2), .24, 0, 5)
    ring('zelazo', (18, -5.5, 8.6), 1.0, .22, .3, 8, (90, 0, 0))
    rope((18, -5.4, 9.4), (18.6, -5.5, 5.6), 0, 1, .2)


def gate_leaf(w):
    for x in (.3, w - .3):
        box('belka', (x, 0, 3.0), (.6, .5, 6.4))
    for z in (.9, 5.4):
        box('belka', (w / 2, 0, z), (w, .4, .7))
    n = int(w / 1.5)
    for i in range(1, n):
        limb('zelazo', (i * w / n, 0, .4), (i * w / n, 0, 6.6), .17, .17, 5)


def fence():
    """A pen's fence, 26 long: crossed logs, uneven sharpened posts, a trough and trampled hay behind."""
    rr = random.Random(43)
    for i in range(6):
        x = -13 + i * 5.2
        log((x, 0, -2.5), (x + rr.uniform(-.4, .4), .1, rr.uniform(5.6, 6.8)), .62, 1.2, 6)
    for z in (1.5, 3.2, 4.8):
        limb('belka', (-14.2, -.7, z + rr.uniform(-.2, .2)), (14.2, -.65, z + rr.uniform(-.3, .3)), .4, .34, 6)
    for x in (-7.8, 2.6):
        limb('lina', (x, -.72, 4.3), (x, -.72, 5.3), .62, .62, 6)
    with at((3.6, 4.0, 0), 4):
        hull('deska2', [(x, y, z) for x in (-5, 5) for y, z in ((-.8, -.4), (.8, -.4), (1.4, 1.9), (-1.4, 1.9))])
        box('siano', (0, 0, 1.75), (9.2, 2.1, .5))
        for x in (-5.1, 5.1):
            box('bal', (x, 0, .8), (.4, 3.2, 2.6))
    ball('siano', (-7.6, 4.4, .1), (3.4, 2.4, 1.3), 3, 14)


def hay():
    """A hay cart with a broken wheel, a stack of hay, a fork, buckets and sacks of feed (16 wide)."""
    ball('siano', (-4.6, 2.6, .6), (5.0, 3.8, 4.4), 5, 20)
    ball('siano', (-8.4, .4, .2), (3.0, 2.4, 2.0), 6, 14)
    with at((4.6, 1.2, 0), -14, 0, 7):
        box('deska', (0, 0, 2.9), (9.0, 4.8, .4))
        for s in (-1, 1):
            box('deska2', (0, s * 2.4, 3.9), (9.2, .3, 1.8))
            for x in (-3.8, 0, 3.8):
                box('belka', (x, s * 2.6, 3.9), (.4, .3, 2.6))
            beam('belka', (4.4, s * 1.5, 2.6), (10.0, s * 1.1, 1.0), .4)
        ball('siano', (-.4, 0, 3.6), (4.6, 2.5, 2.6), 8, 18)
        for s, x in ((-1, -1.8), (1, -1.8)):
            ring('belka', (x, s * 3.0, 2.2), 2.4, .45, .45, 10, (90, 0, 0))
            for a in (0, 45, 90, 135):
                c, q = 2.2 * math.cos(math.radians(a)), 2.2 * math.sin(math.radians(a))
                beam('deska', (x - c, s * 3.0, 2.2 - q), (x + c, s * 3.0, 2.2 + q), .26)
    limb('belka', (-2.6, -1.6, 0), (-4.6, 1.6, 7.6), .18, .18, 5)
    sack((9.4, -2.0, -.2), 1.2, 0, 7)
    sack((11.2, -.6, -.2), 1.1, 50, 8)
    limb('beczka', (.6, -3.6, -.1), (.6, -3.6, 1.7), .8, 1.05, 8)


MODELS = {f.__name__: f for f in (gate, bell, cargo1, cargo2, hang, frame, dock, crane, boat, rack, gallery1, gallery2, bridge, hub, moon, bar,
                                  table, rug, deckfloor, garland, runner, stand, banners, throne, chandelier, loot, mapwall, stable, fence, hay)}
NAMES = {'cargo1': 'cargo_01', 'cargo2': 'cargo_02', 'gallery1': 'gallery_01', 'gallery2': 'gallery_02', 'deckfloor': 'floor_01'}


def fname(n):
    return PRE + NAMES.get(n, n + '_01')


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def material(n):
    m = bpy.data.materials.get(n)
    if m:
        return m
    h, _, ro, me, em = PAL[n]
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*lin(h), 1)
    p.inputs['Roughness'].default_value = ro
    p.inputs['Metallic'].default_value = me
    if em:
        p.inputs['Emission Color'].default_value = (*lin(h), 1)
        p.inputs['Emission Strength'].default_value = em
    if n in ALPHA:
        p.inputs['Alpha'].default_value = ALPHA[n]
        m.surface_render_method = 'BLENDED'
    m.use_backface_culling = n in ALPHA
    return m


def main():
    global RN
    total = 0
    for n in ([a for a in sys.argv[1:] if a in MODELS] or list(MODELS)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        BM.clear()
        RN = random.Random(7)
        MODELS[n]()
        t, big, parts = 0, 0, []
        lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
        for c in sorted(BM):
            me = bpy.data.meshes.new(c)
            b = BM[c]
            bmesh.ops.triangulate(b, faces=b.faces)
            b.to_mesh(me)
            b.free()
            me.materials.append(material(c))
            o = bpy.data.objects.new(f'{fname(n)}_{c}__{PAL[c][1]}', me)
            bpy.context.scene.collection.objects.link(o)
            k = len(me.polygons)
            t += k
            big = max(big, k)
            for v in me.vertices:
                lo, hi = Vector(map(min, lo, v.co)), Vector(map(max, hi, v.co))
        p = os.path.join(HERE, fname(n) + '.glb')
        bpy.ops.export_scene.gltf(filepath=p, export_yup=True, export_format='GLB', export_materials='EXPORT')
        total += t
        print(f'{"MODEL":6}{fname(n):32}{t:6} tris, biggest {big:5}, {len(BM):2} meshes, x {lo.x:.1f}..{hi.x:.1f} y {lo.y:.1f}..{hi.y:.1f} z {lo.z:.1f}..{hi.z:.1f}')
    print('TOTAL', total)


main()
