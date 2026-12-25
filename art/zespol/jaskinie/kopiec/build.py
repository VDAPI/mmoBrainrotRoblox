"""Gobliński Kopiec (jaskinie.kopiec, map meadows_burrow): every GLB of the warren's inside, cave_warren_<what>_01.

    python3 build.py [name,name]        writes cave_warren_<name>_01.glb beside this file, prints the triangle counts

1 unit = 1 stud, Z up, front = -Y (towards the middle of the room), +Y goes into the wall, origin = floor. The models named
in HANG have their origin on the ceiling (Z goes down to minus). One mesh per colour: cave_warren_<what>_01_<colour>__<Roblox
material>. LIGHTS of every model land in lights.json (model axes), layout.py picks the ones the room can afford.
"""
import json, math, os, random, sys

import bpy, bmesh
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gobkit as K
from gobkit import (box, boxr, hull, beam, limb, cyl, rock, blob, flame, barrel, crate, sack, wheel, goblet, crown, plate,
                    chest, place, mtx, candlestick)

# colour name: (hex, Roblox material, roughness, metallic, emission, alpha)
PAL = {
    'drewno': ('#6E4A2E', 'Wood'), 'deski': ('#8A6240', 'WoodPlanks'), 'deski_s': ('#7E776A', 'WoodPlanks'),
    'deski_c': ('#5A4232', 'WoodPlanks'), 'belki': ('#4A3122', 'Wood'), 'beczka': ('#7A5233', 'WoodPlanks'),
    'korzen': ('#5B4634', 'Wood'), 'korzen_j': ('#7A6248', 'Wood'),
    'lata_z': ('#5E7A3A', 'Fabric'), 'lata_r': ('#9A5A36', 'Fabric'), 'lata_n': ('#4A6280', 'Fabric'),
    'aksamit': ('#4A1224', 'Fabric'), 'worek': ('#A8936A', 'Fabric'), 'lina': ('#B39B6E', 'Fabric'),
    'blacha': ('#8C8F94', 'Metal', 0.5, 0.6), 'rdza': ('#8A4E2C', 'CorrodedMetal', 0.75, 0.3),
    'metal': ('#33333A', 'Metal', 0.5, 0.5), 'zloto': ('#DDB24E', 'Metal', 0.32, 0.8),
    'farba_n': ('#3F6A8A', 'WoodPlanks'), 'farba_c': ('#A8463A', 'WoodPlanks'),
    'kamien2': ('#6A6A6E', 'Slate'), 'ruda': ('#4C4E56', 'Slate'), 'ziemia': ('#54432F', 'Ground'),
    'ziemia_c': ('#43362A', 'Ground'), 'mech': ('#55713C', 'Grass'), 'kosc': ('#CDC3A4', 'SmoothPlastic'),
    'cien': ('#17130F', 'SmoothPlastic'), 'klejnot_r': ('#C0303E', 'SmoothPlastic', 0.2),
    'pajeczyna': ('#C4CABB', 'SmoothPlastic', 0.9), 'plotno': ('#B4BCA8', 'SmoothPlastic', 0.9, 0, 0, 0.34),
    'osmol': ('#2B1E16', 'Wood'), 'mroz': ('#6FBCEB', 'Neon', 0.4, 0, 1.6),
    'wylinka': ('#B9AD90', 'SmoothPlastic', 0.6), 'zupa': ('#8FB83A', 'Neon', 0.5, 0, 1.6),
    'ogien': ('#FFB35C', 'Neon', 0.6, 0, 2.2), 'plomien': ('#FF7A30', 'Neon', 0.9, 0, 2.2),
    'sloj': ('#C6F04E', 'Neon', 0.4, 0, 2.6), 'zyla': ('#FFA24A', 'Neon', 0.5, 0, 2.0),
    'jajo': ('#A9C46A', 'SmoothPlastic', 0.5), 'jajo_z': ('#7B904C', 'Neon', 0.5, 0, 0.75), 'jajo_b': ('#A9AF94', 'SmoothPlastic', 0.6),
    'kolo': ('#A8632F', 'Wood'), 'szkarlat': ('#8E2F28', 'Fabric'), 'ochra': ('#C08A3C', 'Fabric'),
    'skora': ('#8A6B48', 'Fabric'), 'skora_c': ('#5A3E2A', 'Fabric'),
    'grzyb': ('#B7D86A', 'Neon', 0.6, 0, 1.5),
}
K.ALIAS.update({'obrecz': 'metal', 'kora': 'belki', 'deski_z': 'deski_c', 'kamien': 'kamien2',
                'zloto_c': 'zloto', 'worek2': 'worek', 'lata_m': 'lata_r', 'lata_f': 'aksamit', 'plomien2': 'ogien',
                'miedz': 'rdza', 'srebro': 'blacha', 'zeliwo': 'metal', 'tusz': 'cien', 'swieca': 'kosc',
                'lustro': 'blacha', 'popiol': 'cien', 'klejnot_n': 'farba_n', 'klejnot_z': 'lata_z'})
WARM, JAR, ORE, PALE = '#FFA24E', '#B9F04A', '#FF9A45', '#BFD98A'
JAR_REACH = 20  # the lime lamps stay small, so that the fires own the rooms
PI = math.pi
rr = random.Random(0)
TINT = ('deski', 'deski_s', 'deski_c', 'deski')
# close colours of a model become one mesh (fewer MeshParts): target colour: the ones it takes over
FOLD = {
    'beam_arch': 'belki<deski_c korzen_j metal cien;deski<drewno deski_s lata_r;ziemia<ziemia_c;kosc<lina',
    'boards': 'deski<deski_s;belki<deski_c metal', 'bones': 'belki<deski_c deski_s',
    'bridge_post': 'belki<metal;deski<deski_s drewno lina', 'cage': 'metal<deski_c',
    'cauldron': 'belki<deski_c;deski<deski_s drewno;metal<cien;kamien2<blacha;zupa<sloj;worek<lina kosc',
    'collapse': 'belki<deski_c cien;deski<deski_s farba_c;kamien2<ruda;ziemia<ziemia_c',
    'hang_rail': 'belki<deski_c;deski<deski_s drewno lina;metal<ruda', 'high_rail': 'belki<deski_c;drewno<lina;metal<ruda',
    'hut_perch': 'belki<deski_c metal ziemia;deski<deski_s drewno lina beczka',
    'huts_barrel': 'belki<deski_c ziemia;deski<drewno;deski_s<blacha;metal<cien;kosc<worek lina;rdza<lata_r farba_c',
    'huts_cart': 'belki<deski_c ziemia;deski<drewno;deski_s<blacha kamien2;metal<cien;kosc<worek lina;kolo<rdza beczka;farba_n<lata_z',
    'jar_post': 'belki<drewno metal kamien2 lina',
    'totem': 'cien<metal;osmol<belki drewno ziemia;plomien<ogien', 'junk_gate': 'belki<ziemia;deski<deski_s drewno;kolo<rdza;metal<cien;farba_c<lata_r;kosc<lina blacha',
    'minecart_rail': 'belki<deski_c drewno;metal<ruda', 'mushrooms': 'belki<ziemia_c;kosc<jajo_b', 'ore_pile': 'ruda<metal drewno',
    'palisade': 'belki<metal cien drewno;deski<deski_s worek lina;kolo<rdza blacha beczka;farba_c<szkarlat;zloto<kosc;ogien<plomien',
    'court_stand': 'belki<deski_c metal cien drewno;deski<deski_s;beczka<rdza kolo',
    'court_trio': 'ochra<zloto metal', 'court_wide': 'ochra<zloto metal',
    'pit_props': 'belki<deski_c ziemia ziemia_c;deski<deski_s drewno lina;metal<blacha',
    'roots_big': 'ziemia<ziemia_c;korzen_j<lina', 'roots_hang': 'korzen<ziemia', 'roots_wall': 'korzen<ziemia ziemia_c',
    'rope_bridge': 'belki<deski_c metal;deski<deski_s', 'scaffold': 'belki<deski_c;deski<drewno;deski_s<lina;ruda<metal',
    'spider_cart': 'belki<deski_c drewno;metal<ruda', 'spider_moult': 'belki<cien;pajeczyna<jajo_b',
    'stash': 'belki<metal;deski<drewno;beczka<kolo;worek<lina kosc zloto',
    'throne': 'belki<cien metal;deski<deski_s deski_c drewno;kolo<beczka lata_r rdza;aksamit<klejnot_r;plomien<ogien',
    'track_24': 'belki<drewno', 'web_canopy': 'pajeczyna<jajo_b',
    'winch': 'belki<deski_c;drewno<deski deski_s beczka;metal<cien ruda',
}
WEBS = []  # hubs and rim points of the webs: anchors.py ties them to the rock of the room
MODELS, HANG = {}, {'roots_hang', 'cocoons', 'web_canopy', 'cage'}


def model(f):
    MODELS[f.__name__] = f
    return f


def light(p, c=WARM, rng=26, b=1.6):
    if c == JAR:
        rng, b = min(rng, JAR_REACH), min(b, 1.6)
    p = K.XF @ Vector(p)
    K.LIGHTS.append({'p': [round(v, 1) for v in p], 'c': c, 'range': rng, 'b': b})


# ------------------------------------------------------------------------------------------------- shared small parts
def jar(c, hang=0.0, s=1.0, lit=None):
    """Glow-worm jar: the warren's lamp."""
    x, y, z = c
    if hang:
        beam('lina', (x, y, z + 1.0 * s), (x, y, z + 1.0 * s + hang), 0.1)
    cyl('sloj', (x, y, z - 0.6 * s), 0.42 * s, 1.2 * s, 6, 0.5 * s)
    cyl('metal', (x, y, z + 0.6 * s), 0.52 * s, 0.35 * s, 6, 0.36 * s)
    cyl('metal', (x, y, z - 0.75 * s), 0.46 * s, 0.18 * s, 6)
    if lit:
        light((x, y - 0.6, z), JAR, lit, 1.5)


def ladder(a, b_, w=1.9):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    side = Vector((d.y, -d.x, 0)) if abs(d.x) + abs(d.y) > 1 and abs(d.y) < abs(d.x) * 0.5 else Vector((1, 0, 0))
    side = side.normalized() * w / 2
    beam('drewno', a - side, b_ - side + d.normalized() * 1.6, 0.28)
    beam('drewno', a + side, b_ + side + d.normalized() * 1.1, 0.28)
    n = max(2, int(d.length / 1.5))
    for i in range(n):
        q = a + d * ((i + 0.6) / n)
        beam('deski', q - side * 1.25 + Vector((0, -0.12, rr.uniform(-.12, .12))), q + side * 1.25 + Vector((0, -0.12, 0)), 0.18, 0.3)


def panel(x0, x1, z0, z1, y, tints=TINT, holes=(), jag=0.35, w=(1.0, 1.7), th=0.3):
    """Upright planks along X, their outer face towards -Y; holes = (x0, x1, z0, z1)."""
    x = x0
    while x < x1 - 0.1:
        ww = min(rr.uniform(*w), x1 - x)
        if x1 - x - ww < 0.4:
            ww = x1 - x
        xc = x + ww / 2
        x += ww
        spans = [(z0, z1 + rr.uniform(-jag, jag))]
        for h in holes:
            if h[0] < xc + ww * 0.3 and h[1] > xc - ww * 0.3:
                spans = [s for a, b in spans for s in ((a, min(b, h[2])), (max(a, h[3]), b)) if s[1] - s[0] > 0.3]
        m = rr.choice(tints)
        t = rr.uniform(-0.035, 0.035)
        for a, b in spans:
            box(m, (xc, y + rr.uniform(-0.07, 0.07), (a + b) / 2), (ww - 0.07, th, b - a), (0, t, 0))


def window(x, z, w, h, y, bars=1):
    box('ogien', (x, y, z), (w, 0.16, h))
    for s in (-1, 1):
        beam('belki', (x + s * (w / 2 + 0.1), y - 0.2, z - h / 2 - 0.35), (x + s * (w / 2 + 0.05), y - 0.2, z + h / 2 + 0.3), 0.3, 0.34)
        beam('belki', (x - w / 2 - 0.45, y - 0.24, z + s * h / 2), (x + w / 2 + 0.45, y - 0.24, z + s * h / 2 + rr.uniform(-.15, .15)), 0.32, 0.3)
    for i in range(bars):
        u = x + w * ((i + 1) / (bars + 1) - 0.5)
        beam('belki', (u - 0.1, y - 0.18, z - h / 2), (u + 0.14, y - 0.18, z + h / 2), 0.16)


def round_window(x, z, r, y, bars=2):
    n = 10
    cyl('ogien', (x, y, z), r, 0.16, n, None, (PI / 2, 0, 0))
    for i in range(n):
        a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
        hull('belki', [(x + q * math.cos(a), y + dy, z + q * math.sin(a)) for a in (a0, a1) for q in (r * 0.95, r * 1.28)
                       for dy in (-0.36, 0.05)])
    for i in range(bars):
        u = r * 1.9 * ((i + 1) / (bars + 1) - 0.5)
        h = math.sqrt(max(0.1, r * r - u * u))
        beam('belki', (x + u, y - 0.25, z - h), (x + u + 0.1, y - 0.25, z + h), 0.17)


def cabin(L, W, H, holes=(), tints=TINT, z0=0.0, back=False, rails=True):
    """Crooked plank box, front wall at y = -W/2, dark inside; the roof is somebody else's."""
    hull('cien', [(sx * (L / 2 - 0.3), sy * (W / 2 - 0.3), z) for sx in (-1, 1) for sy in (-1, 1) for z in (z0, z0 + H - 0.1)])
    panel(-L / 2, L / 2, z0, z0 + H, -W / 2, tints, holes)
    for s in (-1, 1):
        with place((s * L / 2, 0, 0), rz=s * PI / 2):
            panel(-W / 2, W / 2, z0, z0 + H, 0, tints)
        limb('belki', (s * (L / 2 + .05), -W / 2 - .1, z0 - .4), (s * (L / 2 + rr.uniform(-.1, .25)), -W / 2 - .1, z0 + H + .5), .34, .28, 5)
    if rails:
        beam('belki', (-L / 2 - .3, -W / 2 - .28, z0 + H - .5), (L / 2 + .3, -W / 2 - .28, z0 + H - .35), 0.26, 0.4)


def tin_roof(x0, x1, yf, yb, zf, zb, tints=('blacha', 'rdza', 'deski_c', 'rdza', 'deski_s'), w=(1.6, 2.6)):
    x = x0
    a = math.atan2(zb - zf, yb - yf)
    L = math.hypot(zb - zf, yb - yf)
    k = 0
    while x < x1 - 0.2:
        ww = min(rr.uniform(*w), x1 - x)
        box(tints[k % len(tints)], (x + ww / 2, (yf + yb) / 2 + rr.uniform(-.3, .3), (zf + zb) / 2 + .1 + .12 * (k % 2)),
            (ww + 0.15, L + rr.uniform(-.3, .8), 0.18), (a + rr.uniform(-.03, .03), 0, rr.uniform(-.03, .03)))
        x += ww
        k += 1


def deck(x0, x1, y0, y1, z, along='y', tints=TINT):
    """Platform: planks on two joists, uneven ends."""
    for y in (y0 + 0.5, y1 - 0.5):
        beam('belki', (x0 - .4, y, z - .45), (x1 + .5, y, z - .45 + rr.uniform(-.1, .1)), 0.5, 0.45)
    x = x0
    while x < x1 - .1:
        ww = min(rr.uniform(1.2, 1.9), x1 - x)
        e = rr.uniform(-.2, .55)
        boxr(rr.choice(tints), x + .04, x + ww - .04, y0 - e, y1, z - .22, z + .02 + rr.uniform(0, .06))
        x += ww


def rail(a, b_, h=2.2, n=3):
    a, b_ = Vector(a), Vector(b_)
    for i in range(n):
        q = a.lerp(b_, i / (n - 1))
        limb('drewno', q, q + Vector((rr.uniform(-.2, .2), rr.uniform(-.15, .1), h + .3)), .17, .13, 4)
    beam('drewno', a + Vector((0, 0, h)), b_ + Vector((0, 0, h + rr.uniform(-.3, .3))), .2)
    beam('lina', a + Vector((0, 0, h * .5)), b_ + Vector((0, 0, h * .45)), .12)


def pipe(pts, r=.55):
    for i in range(len(pts) - 1):
        limb('blacha' if i % 2 else 'rdza', pts[i], pts[i + 1], r, r * .95, 6)
    cyl('rdza', Vector(pts[-1]) + Vector((0, 0, .1)), r * 1.7, .6, 6, .15)


def shield(c, r, rot=(PI / 2, 0, 0), m='farba_n'):
    cyl(m, c, r, .22, 8, None, rot)
    cyl('metal', c, r * .3, .5, 6, r * .14, rot)
    M = mtx(c, rot)
    for i in range(8):
        a0, a1 = 2 * PI * (i + .5) / 8, 2 * PI * (i + 1.5) / 8
        hull('metal', [(q * math.cos(a), q * math.sin(a), z) for a in (a0, a1) for q in (r * .9, r * 1.04) for z in (-.05, .3)], M)


def rope(a, b_, sag, n=8, m='lina', t=.16):
    a, b_ = Vector(a), Vector(b_)
    P = [a.lerp(b_, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for i in range(n):
        beam(m, P[i], P[i + 1], t)
    return P


def rag(x0, x1, z, L, y, m, n=4):
    """Torn curtain hanging from z."""
    w = (x1 - x0) / n
    for i in range(n):
        q = L * rr.uniform(.6, 1.05)
        x = x0 + i * w
        hull(m, [(x, y, z), (x + w * 1.05, y, z), (x + .1, y - .25, z - q * .5), (x + w, y - .1, z - q * .5),
                 (x + w * rr.uniform(.3, .7), y - .15, z - q), (x, y + .12, z), (x + w * 1.05, y + .12, z)])


def wagon(L=12.0, W=6.0, wh=2.6, load=False):
    """Farmer's hay wagon, bed floor at z 0, wheels below."""
    x = -L / 2
    while x < L / 2 - .1:
        ww = min(rr.uniform(1.3, 1.9), L / 2 - x)
        boxr(rr.choice(('deski', 'deski_s', 'deski')), x + .04, x + ww - .04, -W / 2, W / 2, -.15, .15)
        x += ww
    for s in (-1, 1):
        beam('belki', (-L / 2, s * 1.2, -.45), (L / 2, s * 1.2, -.45), .5)
        for z in (.7, 1.7):
            beam('deski', (-L / 2 - .2, s * (W / 2 + .1 + z * .22), z), (L / 2 + .2, s * (W / 2 + .1 + z * .22), z), .22, .75)
        for k in range(4):
            xx = -L / 2 + .4 + (L - .8) * k / 3
            beam('belki', (xx, s * (W / 2 + .15), -.3), (xx, s * (W / 2 + .85), 2.6), .3)
    for xx in (-L * .32, L * .32):
        beam('metal', (xx, -W / 2 - 1, -1.1), (xx, W / 2 + 1, -1.1), .36)
        for s in (-1, 1):
            wheel((xx, s * (W / 2 + .9), -1.1), wh, (PI / 2, rr.uniform(-.06, .06), rr.uniform(-.06, .06)))


def tun(L, r, n=12):
    """Giant wine barrel lying along Y, front lid at y = -L/2, centre at z = r."""
    M = mtx((0, -L / 2, r), (-PI / 2, 0, 0))
    pts = [(q * math.cos(2 * PI * (i + .5) / n), q * math.sin(2 * PI * (i + .5) / n), z)
           for z, q in ((0, r * .86), (L * .3, r * .99), (L * .7, r * .99), (L, r * .86)) for i in range(n)]
    hull('beczka', pts, M)
    for z, q in ((.25, .885), (L * .28, 1.0), (L * .72, 1.0), (L - .4, .89)):
        for i in range(n):
            a0, a1 = 2 * PI * (i + .5) / n, 2 * PI * (i + 1.5) / n
            hull('metal', [(k * r * q * math.cos(a), k * r * q * math.sin(a), z + dz) for a in (a0, a1) for k in (.97, 1.035)
                           for dz in (-.3, .3)], M)


def web(P0, spokes, rings=5, t=.09, sag=.12, m='pajeczyna', fill=0.0):
    """Orb web from a hub to anchor points: spokes, sagging rings, some translucent panels."""
    hub = Vector(P0)
    A = [Vector(p) for p in spokes]
    WEBS.append([[round(v, 2) for v in K.XF @ p] for p in [hub] + A])
    n = len(A)
    for p in A:
        limb(m, hub, p, t * .8, t * 1.5, 3)
    R_ = [[hub.lerp(p, ((k + 1) / (rings + .4)) ** .9) for p in A] for k in range(rings)]
    for k in range(rings):
        for i in range(n):
            a, b_ = R_[k][i], R_[k][(i + 1) % n]
            if (a - b_).length > .4 and rr.random() > .06:
                mid = (a + b_) / 2 + (hub - (a + b_) / 2) * sag
                limb(m, a, mid, t, t, 3)
                limb(m, mid, b_, t, t, 3)
                if fill and rr.random() < fill:
                    q0, q1 = (hub, hub) if k == 0 else (R_[k - 1][i], R_[k - 1][(i + 1) % n])
                    sheet('plotno', [a, b_, q1, q0] if k else [a, b_, hub])


def thread(a, b_, r0, r1):
    """Single strand; its far end b_ is tied to the rock by anchors.py."""
    limb('pajeczyna', a, b_, r0, r1, 3)
    WEBS.append([[round(v, 2) for v in K.XF @ Vector(p)] for p in (a, b_)])


def sheet(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p)) for p in pts]
    b.faces.new(vs)
    b2 = [b.verts.new(v.co) for v in vs]
    b.faces.new(list(reversed(b2)))
    K.merge(b, m)


def root(a, d, L, r, seg=6, bend=.35, m='korzen', n=5, down=0.0, tip=.12, fork=0):
    """Winding root from a, direction d."""
    p, d = Vector(a), Vector(d).normalized()
    s = L / seg
    for i in range(seg):
        r0, r1 = r + (tip - r) * (i / seg) ** .8, r + (tip - r) * ((i + 1) / seg) ** .8
        q = p + d * s
        limb(m, p - d * r0 * .25, q, r0, r1, n if r0 > .35 else 4)
        if fork and i in (1, 2, 3) and rr.random() < .7:
            e = (d + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-.6, .2)))).normalized()
            root(q, e, L * .4, r1 * .6, 3, bend, 'korzen_j', 4, down, tip * .7, fork - 1)
        p = q
        d = (d + Vector((rr.uniform(-bend, bend), rr.uniform(-bend, bend), rr.uniform(-bend, bend) - down))).normalized()
    return p


def ore(c, s, seed, veins=2):
    rock('ruda', c, s, seed, 10)
    q = random.Random(seed)
    for _ in range(veins):
        a = q.uniform(PI * 1.05, PI * 1.95)
        e = q.uniform(.1, .9)
        n = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        p = Vector(c) + Vector((n.x * s[0], n.y * s[1], n.z * s[2])) * .78
        rock('zyla', p, (s[0] * .24, s[1] * .24, s[2] * .3), seed + 7, 7)


def fire(c, s=1.0, logs=5):
    x, y, z = c
    for k in range(logs):
        a = k * 2 * PI / logs + .3
        limb('belki', (x + 1.5 * s * math.cos(a), y + 1.5 * s * math.sin(a), z), (x + .2 * s * math.cos(a), y + .2 * s * math.sin(a), z + 1.1 * s), .26 * s, .2 * s, 5)
    for k, (dx, dy, q) in enumerate(((0, 0, 1.5), (.8, .2, 1.0), (-.7, -.3, 1.05), (.1, -.8, .8))):
        flame((x + dx * s, y + dy * s, z + .1), q * s)


def minecart(load=True, body='metal'):
    """Iron-bound tub on four small wheels, along X, wheels on z .35 (rails)."""
    hull('deski_c', [(sx * (2.3 + z * .2), sy * (1.35 + z * .18), 1.1 + z * 2.4) for sx in (-1, 1) for sy in (-1, 1) for z in (0, 1)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam('metal', (sx * 2.3, sy * 1.37, 1.0), (sx * 2.55, sy * 1.58, 3.65), .34)
            cyl('metal', (sx * 1.4, sy * 1.5, .95), .65, .28, 8, None, (PI / 2, 0, 0))
        beam('metal', (sx * 2.5, -1.6, 3.5), (sx * 2.5, 1.6, 3.5), .3)
        beam('metal', (-2.5, sx * 1.6, 3.5), (2.5, sx * 1.6, 3.5), .3)
    boxr('belki', -2.7, 2.7, -.9, .9, .75, 1.15)
    if load:
        for i, (x, y) in enumerate(((-1.3, 0), (.2, .3), (1.4, -.2), (.4, -.7))):
            ore((x, y, 3.6), (1.0, .85, .8), 300 + i, 1 if i % 2 else 2)


def track(a, b_, gauge=2.7, step=2.0, z=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a).normalized()
    n = Vector((-d.y, d.x, 0))
    L = (b_ - a).length
    k = 0
    while k * step < L - .5:
        q = a + d * (k * step + .8)
        e = rr.uniform(-.25, .25)
        beam(rr.choice(('belki', 'drewno')), q - n * (gauge / 2 + .8) + d * e, q + n * (gauge / 2 + .8) - d * e, .2, .62)
        k += 1
    for s in (-1, 1):
        beam('metal', a + n * s * gauge / 2 + Vector((0, 0, .24)), b_ + n * s * gauge / 2 + Vector((0, 0, .24)), .22, .2)


# ------------------------------------------------------------------------------------------------------------ room 2
@model
def huts_cart():
    """Three storeys of junk glued to the wall: a store with a barn door, a cabin under an overturned hay wagon, a crow's
    nest. 32 wide; nothing under 14 comes nearer the room than y = -6."""
    # ground: the store (left), an open bay under the deck (right)
    with place((-7.5, 1.5, 0), rz=.04):
        cabin(13, 7, 9.6, holes=[(-3.6, 1.6, -3, 6.6), (3.2, 5.0, 3.4, 5.6)], z0=-2.5)
        boxr('ogien', -3.4, 1.4, -3.0, -2.8, -1.5, 6.4)
        beam('belki', (-4.0, -3.8, -2), (-3.8, -3.8, 6.9), .55)
        beam('belki', (1.8, -3.8, -2), (1.9, -3.8, 6.8), .55)
        beam('belki', (-4.7, -3.85, 6.8), (2.7, -3.85, 6.55), .6)
        with place((-3.6, -3.9, 0), rz=-.95):  # barn door, wide open, its brace a single diagonal
            panel(0, 4.6, .2, 6.3, 0, ('farba_c',), jag=.1)
            beam('deski_s', (.2, -.28, .8), (4.4, -.28, 5.8), .2, .5)
            for z in (.8, 5.8):
                beam('deski_s', (.1, -.26, z), (4.5, -.26, z), .2, .5)
        window(4.1, 4.5, 1.7, 2.0, -3.45)
        light((-1, -8.5, 6), WARM, 36, 2.1)
    for x, y in ((0.5, -5.2), (7.5, -5.4), (14.6, -4.8), (14.8, 3)):
        limb('belki', (x, y, -2.5), (x + rr.uniform(-.3, .3), y, 10.2), .6, .5, 6)
    beam('drewno', (7.5, -5.3, 6), (11.6, -5.2, 9.7), .45)
    beam('drewno', (7.5, -5.3, 6), (3.6, -5.2, 9.7), .45)
    boxr('cien', 0, 14.5, 3.0, 3.4, -2.5, 9.8)
    panel(0, 14.5, -2.5, 9.6, 3, ('deski_c', 'deski_s'))
    barrel((3.0, .8, -.4), 3.6, 1.5)
    barrel((6.2, 1.2, -.4), 3.6, 1.5)
    barrel((4.6, .8, 3.2), 3.4, 1.4, (0, .03, .4))
    crate((10.2, .9, 1.2), 3.2, .2)
    crate((10.6, 1.0, 4.0), 2.2, .6)
    sack((13.0, -1.4, -.2), 1.5, (0, .15, .3), 4)
    sack((12.0, -3.2, -.2), 1.2, (.1, -.2, 1), 5)
    jar((9.3, -4.6, 7.4), 2.0, 1.25, 24)
    # the deck
    deck(-15.2, 15.8, -6.0, 4, 10.3)
    rail((-15, -5.9, 10.4), (-6, -5.9, 10.4), 2.2, 3)
    rail((9.5, -5.9, 10.4), (15.6, -5.9, 10.4), 2.4, 3)
    ladder((-1.6, -7.0, -.6), (-2.2, -5.9, 10.4), 2.1)
    # the wagon house
    with place((5.0, .2, 10.3), rz=-.05):
        cabin(13, 8, 5.4, holes=[(-5.6, -2.6, 0, 4.4)])
        with place((0, 0, 0)):
            boxr('ogien', -5.4, -2.8, -3.6, -3.4, .3, 4.2)
        rag(-5.7, -3.6, 4.6, 4.2, -4.15, 'lata_z', 3)
        round_window(2.2, 2.9, 1.5, -4.15)
        shield((5.4, -4.25, 2.0), 1.25, (PI / 2, 0, 0), 'farba_n')
        light((1, -11, 6), WARM, 36, 2.2)
    with place((5.2, -1.6, 17.4), rx=PI + .17, rz=.07, ry=.05):
        wagon(15.5, 8.2, 2.9)
    # under the wagon's edge: pots on strings
    for i, x in enumerate((-1.6, .3, 8.6, 11.6)):
        beam('lina', (x, -6.1, 16.5), (x, -6.1, 14.9 - i % 2), .09)
        cyl(('blacha', 'rdza')[i % 2], (x, -6.1, 13.9 - i % 2), .5, .9, 6, .65)
    # the crow's nest on the store's roof
    for x in (-14.4, -8, -2.6):
        limb('belki', (x, -3.0, 10), (x + .2, -3.2, 16.4), .42, .36, 5)
    beam('drewno', (-14.3, -3.1, 11), (-8.2, -3.2, 15.8), .36)
    panel(-14.5, -2.6, 10.3, 16, 1.5, ('deski_c', 'deski_s'))
    deck(-15.5, -1.8, -4.6, 4, 16.6)
    ladder((-11.6, -5.5, 10.4), (-11.8, -4.6, 16.6), 1.7)
    with place((-8.6, .6, 16.6), rz=.09, ry=-.03):
        cabin(8.4, 6.4, 5.0, holes=[(-2.9, -.9, 0, 3.8)])
        window(1.8, 2.7, 2.6, 1.9, -3.3, 2)
        boxr('ogien', -2.8, -1.0, -2.9, -2.8, 0.1, 3.7)
        tin_roof(-5.2, 5.2, -5.0, 4.4, 5.4, 7.6)
        pipe([(2.6, 1.0, 6.2), (2.9, .9, 8.4), (2.3, .7, 9.9)], .6)
        for k in range(3):
            rock('kamien2', (-3.5 + 3 * k, -3.6, 6.1 + .1 * k), (.6, .5, .4), 20 + k, 8)
    jar((-15.0, -4.8, 14.6), 1.4, 1.2)
    # moss, a horned skull over the bay, a stolen milk can
    skull((7.4, -6.3, 9.2), 1.5)
    cyl('blacha', (-5.3, -4.6, 10.3), .8, 1.7, 7, .7)
    cyl('blacha', (-5.3, -4.6, 12.0), .45, .5, 7, .5)
    for k, (x, z) in enumerate(((-13.6, 1), (15.2, 1.5))):
        rock('ziemia', (x, -1, -1.2), (3.2, 3, 2.2), 60 + k, 11)


def skull(c, s=1.0):
    """Clean cow skull with horns, looking to -Y."""
    with place(c, s=s):
        hull('kosc', [(x, y, z) for x, y, z in ((-.62, 0, .55), (.62, 0, .55), (-.7, .3, .1), (.7, .3, .1), (-.3, -.35, -1.1),
                                                (.3, -.35, -1.1), (-.35, .1, -1.1), (.35, .1, -1.1), (0, -.3, .5))])
        for q in (-1, 1):
            box('cien', (q * .36, -.24, .1), (.3, .2, .36), (.2, 0, 0))
            limb('kosc', (q * .5, .1, .45), (q * 1.5, 0, .75), .2, .15, 5)
            limb('kosc', (q * 1.45, 0, .72), (q * 1.95, -.15, 1.6), .15, .03, 5)


@model
def huts_barrel():
    """A giant wine barrel for a house, a half-barrel roof over the cabin on top of it and a barrel tower: 30 wide."""
    with place((-6.5, .5, -.6), rz=.05):
        tun(11, 6.0)
        # lid: vertical boards, a round door ajar, a small round window
        round_window(-.4, 5.2, 2.5, -5.62, 0)
        with place((-3.1, -5.8, 5.2), rz=-1.0):
            cyl('farba_n', (2.4, 0, 0), 2.4, .3, 10, None, (PI / 2, 0, 0))
            beam('metal', (.2, -.4, 1.0), (4.0, -.4, 1.0), .16, .4)
            beam('metal', (.2, -.4, -1.0), (4.0, -.4, -1.0), .16, .4)
        round_window(3.3, 8.2, .85, -5.6, 1)
        light((1, -11, 7), WARM, 38, 2.2)
        for s in (-1, 1):  # chocks and steps
            hull('belki', [(s * 4.0, y, -2) for y in (-5, 5)] + [(s * 7.4, y, -2) for y in (-5, 5)] + [(s * 6.4, y, 3.2) for y in (-5, 5)])
        for k in range(3):
            boxr(('deski', 'deski_s', 'deski')[k], -2.8, 1.8, -7.4 + k * .75, -6.0, -1 + k * .5, 1.0 + k * .8)
    # deck on the barrel, posts on the right
    deck(-13.5, 14.5, -5.4, 4, 11.8)
    for x, y in ((3.6, -4.8), (9.0, -4.9), (13.9, -4.7), (13.8, 3)):
        limb('belki', (x, y, -2.5), (x + rr.uniform(-.3, .3), y, 11.6), .6, .5, 6)
    beam('drewno', (3.8, -4.9, 6.5), (8.6, -4.9, 11.2), .42)
    beam('drewno', (13.7, -4.8, 6.0), (9.4, -4.9, 11.0), .42)
    panel(1.6, 14, -2.5, 11.4, 2.6, ('deski_c', 'deski_s'))
    window(6.4, 6.0, 2.4, 2.2, 2.3, 2)
    crate((11.4, .4, 1.4), 3.4, -.2)
    barrel((11.6, .6, 3.1), 3.0, 1.25)
    sack((8.4, -.6, -.3), 1.6, (.1, .2, 0), 14)
    sack((6.6, .6, -.3), 1.4, (.1, -.2, 2), 15)
    ladder((5.8, -6.2, -.6), (6.2, -5.4, 11.8), 2.0)
    # cabin with a half-barrel roof
    with place((-6.0, .3, 11.8), rz=-.06, ry=.03):
        cabin(12.5, 7.6, 4.8, holes=[(2.6, 5.0, 0, 4.0)])
        boxr('ogien', 2.8, 4.8, -3.4, -3.2, .1, 3.9)
        rag(3.7, 5.0, 4.2, 3.8, -4.0, 'lata_r', 2)
        round_window(-2.6, 2.6, 1.35, -3.95)
        window(.9, 2.7, 1.5, 1.7, -3.9)
        r, n = 4.9, 9
        M = mtx((-7.4, 0, 4.4), (0, PI / 2, 0))
        arc = [(-r * .82 * math.sin(PI * i / n), -r * math.cos(PI * i / n)) for i in range(n + 1)]
        for i in range(n):  # staves
            (x0, y0), (x1, y1) = arc[i], arc[i + 1]
            hull(('beczka', 'deski_c', 'beczka', 'deski')[i % 4], [(x * k, y * k, z) for x, y in ((x0, y0), (x1, y1)) for k in (.94, 1.0) for z in (rr.uniform(-.3, .1), 14.8 + rr.uniform(-.2, .4))], M)
            for z in (1.2, 7.3, 13.4):
                hull('metal', [(x * k, y * k, z + d) for x, y in ((x0, y0), (x1, y1)) for k in (.99, 1.05) for d in (-.3, .3)], M)
        hull('deski_c', [(-6.9, y, 4.4 - x) for x, y in arc] + [(-6.6, y, 4.4 - x) for x, y in arc])
        hull('deski_c', [(6.6, y, 4.4 - x) for x, y in arc] + [(6.9, y, 4.4 - x) for x, y in arc])
        pipe([(-4, 1.2, 8.0), (-4.2, 1.1, 10.2), (-3.6, .9, 11.6)], .6)
        light((-1, -6, 2.5), WARM, 26, 1.7)
    # barrel tower on stilts with a tin hat
    with place((9.4, 0, 11.8), rz=.1, ry=.05):
        M = None
        n, r, h = 10, 3.5, 7.4
        hull('beczka', [(q * math.cos(2 * PI * i / n), q * math.sin(2 * PI * i / n), z) for z, q in ((0, r * .86), (h / 2, r), (h, r * .86)) for i in range(n)])
        for z, q in ((.8, .92), (h - .8, .92), (h / 2, 1.01)):
            cyl('metal', (0, 0, z - .25), r * q + .05, .5, n)
        cyl('blacha', (0, 0, h), r * 1.45, 1.4, 8, r * .85)
        cyl('rdza', (0, 0, h + 1.3), r * .9, 2.6, 8, .1)
        round_window(-.2, 4.0, 1.15, -r - .02, 2)
        jar((4.6, -2.6, h - 1.6), 1.2, 1.15)
    rail((-13.2, -5.4, 11.9), (-1.2, -5.4, 11.9), 1.9, 4)
    rail((8.4, -5.4, 11.9), (14.3, -5.4, 11.9), 2.2, 3)
    # a windmill's sail nailed up as a brace, shields, jars
    with place((14.6, -4.4, -1), rz=.1, ry=.24):
        beam('drewno', (0, 0, 0), (0, 0, 16.5), .42)
        for s in (.9, 2.6):
            beam('drewno', (s, -.1, 5), (s, -.1, 16.2), .22)
        for k in range(8):
            beam('drewno', (-.2, -.15, 5.2 + k * 1.5), (2.8, -.15, 5.2 + k * 1.5), .2)
        for k in range(3):
            boxr('worek', .2, 2.5, .0, .1, 5.4 + k * 3.6, 7.6 + k * 3.6)
    shield((-11.6, -5.4, 11.0), 1.3, (PI / 2, 0, 0), 'farba_c')
    jar((1.7, -5.6, 8.8), 2.2, 1.25, 22)
    skull((2.0, -6.0, 11.4), 1.3)
    rock('ziemia', (-13.4, -1, -1.4), (3, 3, 2.4), 70, 11)


@model
def hut_perch():
    """Barrel nest on struts high in the wall, rope ladder; floor to top 23."""
    for x in (-3.4, 3.4):
        beam('belki', (x, 5, 2.5), (x * 1.05, -3.2, 10.6), .6)
        beam('belki', (x * 1.05, 6, 10.8), (x * 1.05, -4.2, 10.8), .55)
    deck(-5.4, 5.6, -4.6, 5, 11.6)
    n, r, h = 10, 4.0, 7.0
    with place((0, .6, 11.6), rz=.12, ry=-.05):
        hull('beczka', [(q * math.cos(2 * PI * i / n), q * math.sin(2 * PI * i / n), z) for z, q in ((0, r * .86), (h / 2, r), (h, r * .86)) for i in range(n)])
        for z, q in ((.9, .92), (h - .8, .92)):
            cyl('metal', (0, 0, z - .25), r * q + .06, .5, n)
        cyl('rdza', (0, 0, h), r * 1.4, 1.3, 7, r * .9)
        cyl('deski_c', (0, 0, h + 1.2), r * .95, 2.8, 7, .15)
        round_window(.3, 3.6, 1.7, -r + .02, 2)
        pipe([(2.2, 1, h + 1), (2.5, 1, h + 3.2)], .45)
    light((.3, -6.4, 15), WARM, 24, 1.6)
    jar((-5.2, -4.4, 9.2), 1.4, 1.15)
    rail((1.8, -4.6, 11.7), (5.4, -4.5, 11.7), 1.9, 2)
    P = [Vector((-3.4, -5.0, 11.6)), Vector((-3.7, -5.0, 0.3))]
    for s in (-.75, .75):
        beam('lina', P[0] + Vector((s, 0, 0)), P[1] + Vector((s, 0, 0)), .13)
    for k in range(8):
        beam('drewno', (-4.4 - k * .03, -5.05, 10.6 - k * 1.35), (-2.5 - k * .03, -5.05, 10.5 - k * 1.35), .2)
    rock('ziemia', (0, 4.2, 5), (6.5, 4, 7), 80, 13)


@model
def rope_bridge():
    """Sagging footbridge along X, 46 long, deck 17 at the ends and 14.9 in the middle; jars on the hand ropes."""
    L, n = 46.0, 30
    f = lambda u, z=17.0, s=2.0: Vector((-L / 2 + L * u, 0, z - s * 4 * u * (1 - u)))
    for i in range(n):
        if i in (9, 21):
            continue
        u = (i + .5) / n
        p = f(u)
        box(rr.choice(TINT), p, (1.25, 3.4 + rr.uniform(-.4, .5), .2), (rr.uniform(-.06, .06), math.atan((u - .5) * 16 / L), rr.uniform(-.07, .07)))
    for s in (-1.5, 1.5):
        o = Vector((0, s, 0))
        rope(f(0) + o - Vector((0, 0, .15)), f(1) + o - Vector((0, 0, .15)), 2.0, 8, 'lina', .2)
        rope(f(0) + o * 1.15 + Vector((0, 0, 3)), f(1) + o * 1.15 + Vector((0, 0, 3)), 2.2, 8, 'lina', .18)
        for i in range(1, 12):
            u = i / 12
            beam('lina', f(u) + o, f(u, 20.0, 2.2) + o * 1.15, .1)
        for x in (-1, 1):
            limb('belki', (x * (L / 2 + .4), s * 1.2, 13.6), (x * (L / 2 + .6), s * 1.25, 21), .4, .32, 5)
            # a guy rope from the post's head up and outwards into the vault: the bridge pulls on the rock, not on the air
            limb('lina', (x * (L / 2 + .6), s * 1.25, 20.4), (x * (L / 2 + 8), s * 2.6, 36), .15, .19, 4)
            cyl('lina', (x * (L / 2 + .58), s * 1.25, 19.8), .52, .9, 6)
    for u, s in ((.22, -1.75), (.5, 1.75), (.78, -1.75)):
        q = f(u, 20.0, 2.2)
        jar((q.x, s, q.z - 1.5), .5, 1.0)
    rag(-4.5, -.5, 15.9, 0, 0, 'lata_r', 1) if False else None
    for u, m in ((.36, 'lata_r'), (.64, 'lata_n')):
        q = f(u, 20.0, 2.2)
        with place((q.x, -1.75, 0)):
            rag(-1.2, 1.2, q.z, 2.6, 0, m, 2)


@model
def cauldron():
    """The village cauldron: 9 across on a big fire, a crooked frame over it, a stair with a stirring deck, a tin hood and a
    patched pipe into the ceiling. 24 wide, 26 high."""
    for k in range(11):
        a = k * 2 * PI / 11
        rock('kamien2', (4.6 * math.cos(a), 4.6 * math.sin(a), .1), (1.25, 1.0, 1.1), 40 + k, 9)
    cyl('cien', (0, 0, -1), 4.2, 1.15, 10)
    fire((0, -1.2, .2), 1.8, 7)
    light((0, -4.5, 3.2), WARM, 38, 2.6)
    pts = []
    for z, r in ((3.0, 2.0), (3.7, 3.7), (5.6, 4.7), (8.0, 4.4), (8.7, 4.0)):
        pts += [(r * math.cos(2 * PI * (i + .5) / 12), r * math.sin(2 * PI * (i + .5) / 12), z) for i in range(12)]
    hull('metal', pts)
    cyl('rdza', (0, 0, 8.4), 4.6, .6, 12, 4.7)
    cyl('zupa', (0, 0, 8.8), 4.1, .34, 12)
    for k in range(5):
        a = k * 1.3
        blob('zupa', (2.4 * math.cos(a), 2.4 * math.sin(a), 9.1), (.6, .6, .5), k, 9)
    limb('kosc', (1.2, -1.0, 8.4), (2.4, -2.0, 11.4), .28, .22, 5)
    # frame: two crooked pairs of legs, a ridge log, chains
    for s in (-1, 1):
        for y in (-4.6, 4.6):
            limb('belki', (s * 7.0, y, -2.5), (s * 5.6 + (.4 if y > 0 else -.3), y * .12, 14.6), .62, .45, 6)
        beam('drewno', (s * 6.6, -3.2, 3.4), (s * 6.5, 3.2, 3.6), .4)
        beam('metal', (s * 4.4, 0, 8.6), (s * 4.0, 0, 13.6), .24)
    limb('belki', (-8.0, 0, 13.6), (8.2, 0, 14.0), .7, .55, 6)
    # hood and pipe
    cyl('rdza', (0, .8, 14.8), 4.6, 3.2, 8, 1.6)
    for i, (r, z) in enumerate(((1.25, 18), (1.15, 21.4), (1.25, 24.6))):
        cyl('blacha' if i % 2 else 'rdza', (0.3 * (i % 2), .8, z), r, 3.4, 8)
        cyl('metal', (0.3 * (i % 2), .8, z - .15), r + .2, .4, 8)
    # stirring deck on the right, ladle
    deck(7.6, 12.6, -3.4, 3.4, 6.6)
    for x, y in ((8, -3), (12.2, -3), (8, 3), (12.2, 3)):
        limb('belki', (x, y, -2.5), (x, y, 6.4), .42, .36, 5)
    for k in range(6):
        boxr(TINT[k % 4], 8.4, 11.8, -8.2 + k * .82, -7.1 + k * .82, .7 + k * 1.05, .95 + k * 1.05)
    for x in (8.6, 11.6):
        beam('belki', (x, -8.4, 0), (x, -3.2, 6.4), .4)
    limb('drewno', (1.0, 1.0, 8.0), (8.6, .4, 13.2), .24, .3, 5)
    rail((12.6, -3.4, 6.7), (12.6, 3.4, 6.7), 2.4, 2)
    # pantry on the left: turnips, sacks, a rack of pans
    sack((-9.4, -2.8, -.3), 1.7, (.1, .2, 0), 1)
    sack((-11.4, -1.4, -.3), 1.5, (0, -.2, 1), 2)
    crate((-10.4, 1.8, 1.4), 3.2, .3)
    for x in (-12.6, -7.8):
        limb('belki', (x, 3.6, -2), (x, 3.4, 9.6), .34, .28, 5)
    beam('belki', (-13, 3.3, 9), (-7.4, 3.3, 9.2), .34)
    for k in range(4):
        x = -12.2 + k * 1.35
        beam('metal', (x, 3.0, 8.9), (x, 3.0, 7.6), .12)
        cyl(('blacha', 'rdza')[k % 2], (x, 3.0, 6.9), .62, .3, 8, .7, (PI / 2, 0, 0))
    jar((-7.6, 2.6, 7.2), .9, 1.1)


@model
def roots_big():
    """The oak on the Mound pushes its roots through the vault: a knot of roots 30 across hanging over the room, nothing
    under 15. Origin = the floor under it, the ceiling at 34."""
    blob('ziemia', (0, 0, 35), (10, 9, 4.4), 3, 22)
    blob('ziemia_c', (3, -2, 33.6), (6, 6, 4), 4, 16)
    limb('korzen', (0, 0, 37), (.8, .5, 29), 4.2, 2.6, 8)
    for k in range(9):
        a = k * 2 * PI / 9 + rr.uniform(-.2, .2)
        root((1.6 * math.cos(a), 1.6 * math.sin(a), rr.uniform(30, 33)), (math.cos(a), math.sin(a), rr.uniform(-.55, -.1)),
             rr.uniform(13, 18), rr.uniform(1.1, 1.8), 6, .4, 'korzen', 6, .10, .14, 1)
    for k in range(4):
        a = k * PI / 2 + .5
        root((.8 * math.cos(a), .8 * math.sin(a), 29.5), (math.cos(a) * .4, math.sin(a) * .4, -1), rr.uniform(8, 12.5), 1.2, 5, .3, 'korzen_j', 5, .05)
    for x, y, h in ((-4.5, -3.2, 5), (4.2, -4.0, 7.2), (.6, 3.8, 6.2)):
        jar((x, y, 24 - h + 2), h, 1.35)
    light((0, -1, 17.5), JAR, 40, 2.0)


@model
def roots_wall():
    """Roots down a wall: from 27 to the floor, 24 wide, flat against the rock."""
    for k in range(7):
        x = -9 + 3 * k + rr.uniform(-1, 1)
        root((x * .55, 3.0 + rr.uniform(-.5, 1), 27), (x * .10, -.45, -1), rr.uniform(24, 30), rr.uniform(.8, 1.7), 8, .2,
             'korzen' if k % 3 else 'korzen_j', 5, .12, .25, 1)
    blob('ziemia', (0, 4.5, 26), (9, 4.5, 4), 9, 14)
    for k in range(4):
        rock('ziemia_c' if k % 2 else 'ziemia', (-8 + 5.4 * k, 2.4, -.6), (3.2, 2.6, 2.2 + k % 2), 30 + k, 10)


@model
def roots_hang():
    """Bunch of roots out of one clod in the ceiling (origin on the ceiling, down to -12); the clod reaches to -4.6, so that
    it shows under a ceiling 2 studs lower than the origin."""
    blob('ziemia', (0, 0, -1.0), (4.2, 3.7, 3.4), 5, 18)
    limb('korzen', (0, 0, -2), (.3, .2, -6.6), 1.7, .9, 7)
    for k in range(7):
        a = k * 2 * PI / 7 + .3
        root((.7 * math.cos(a), .7 * math.sin(a), -3.2 - .5 * (k % 3)), (math.cos(a), math.sin(a), -.7), rr.uniform(5.5, 8.5), rr.uniform(.6, .95), 4, .3,
             'korzen' if k % 2 else 'korzen_j', 5, .1, .08)


# ---------------------------------------------------------------------------------------------------- doors, entrance
@model
def beam_arch():
    """Crooked timber frame of a passage: 22 clear, 15.4 high, 34 overall, 7 deep; planks hold the earth over it."""
    for y in (-2.4, 2.4):
        for s in (-1, 1):
            limb('belki', (s * 13.0, y, -3), (s * 12.0 + rr.uniform(-.3, .3), y * .9, 17.2), 1.05, .85, 6)
            beam('drewno', (s * 11.9, y, 11.4), (s * 8.4, y, 16.0), .7)
        limb('belki', (-15.0, y, 16.5 + rr.uniform(-.3, .3)), (15.2, y, 17.1 + rr.uniform(-.4, .4)), .95, .85, 6)
    for k in range(6):
        x = -13.2 + k * 5.2
        limb('drewno', (x, -4.0, 18.1 + .2 * (k % 2)), (x + rr.uniform(-.6, .6), 4.4, 18.3), .5, .45, 5)
    for s in (-1, 1):  # lagging behind the posts, mounds at the feet
        for k in range(5):
            z = .6 + k * 3.0
            beam(rr.choice(TINT), (s * 14.0, -3.8 + rr.uniform(-.4, .3), z), (s * 14.3, 3.8, z + rr.uniform(-.5, .5)), .3, 1.5)
        rock('ziemia', (s * 17.6, 1.6, .4), (3.4, 4, 4.4), 11 + s, 12)  # none higher up: it hung in the air where the wall recedes
    rock('ziemia', (-3, 1.4, 21), (10, 3.4, 3.4), 19, 13)
    rock('ziemia_c', (8, 1.6, 20.8), (7, 3.2, 3), 21, 12)
    for a, b_ in (((-13.4, -3.4, 18), (-.15, -.15, -1)), ((13.6, -3.6, 18), (.2, -.1, -1))):
        root(a, b_, 13, .7, 6, .22, 'korzen_j', 5, .06)
    skull((.2, -3.7, 17.2), 1.7)
    jar((-9.8, -3.4, 14.8), .9, 1.1, 26)
    rag(4.6, 8.4, 17.0, 1.3, -3.3, 'lata_r', 3)


@model
def junk_gate():
    """Rampart of junk across the entrance hall's far side: wagon wheels, barn doors, shields, a cart on its nose; the way
    stays open between x = -11 and 11. 58 wide, 17 high."""
    for s in (-1, 1):
        for k in range(9):
            x = s * (12.6 + k * 2.0)
            h = rr.uniform(8, 13) - k * .35
            limb('belki' if k % 3 else 'drewno', (x, 0, -2.5), (x + rr.uniform(-.7, .7), rr.uniform(-.6, .6), h), .62, .16 if k % 2 else .5, 5)
        beam('belki', (s * 11.8, -.7, 6.4), (s * 28, -.6, 5.4), .5)
        beam('drewno', (s * 11.8, -.6, 2.4), (s * 28, -.5, 3.0), .45)
        limb('belki', (s * 11.8, 0, -3), (s * 11.6, 0, 19.6), 1.0, .8, 7)
        wheel((s * 15.6, -1.2, 4.0), 3.4, (PI / 2 - .12, 0, .1 * s))
        rock('ziemia', (s * 21, 1.4, -.8), (9, 3.6, 2.8), 3 + s, 13)
        jar((s * 9.9, -.8, 15.2), 2.0, 1.4)
    light((-9.5, -2.5, 14.5), JAR, 30, 1.8)
    shield((-20.4, -1.0, 5.6), 2.4, (PI / 2 - .1, 0, 0), 'farba_n')
    shield((24.2, -1.0, 3.8), 2.0, (PI / 2 - .1, .1, 0), 'farba_c')
    with place((20.6, -1.1, 1.0), rz=.06, ry=.16):  # a stolen barn door
        panel(-2.8, 2.8, 0, 8.4, 0, ('farba_c', 'farba_c', 'deski_s'), jag=.15)
        beam('deski_s', (-2.6, -.3, .8), (2.6, -.3, 7.6), .22, .6)
    with place((-25.6, -.6, 7.6), ry=-1.12, rz=.25):  # a hand cart on its nose
        wagon(8.4, 4.4, 2.0)
    limb('belki', (-14.6, 0, 18.8), (14.8, 0, 19.8), .75, .62, 6)
    limb('drewno', (-12.6, -.4, 17.3), (12.6, -.3, 17.0), .36, .3, 5)
    skull((0, -1.2, 19.6), 2.4)
    for i, x in enumerate((-7.2, -5.2, 3.8, 5.8, 7.4)):
        beam('lina', (x, -.4, 17.1), (x, -.5, 16.0 - (i % 2) * .4), .1)
        cyl(('blacha', 'rdza')[i % 2], (x, -.5, 15.0 - (i % 2) * .4), .55, 1.0, 6, .7)
    for s, m in ((-1, 'lata_z'), (1, 'lata_r')):
        rag(s * 13.2 - 1.5, s * 13.2 + 1.5, 18.9, 6.4, -1.1, m, 3)


@model
def totem():
    """Warning totem: a goblin's face hacked out of split, blackened logs under a crown of rusted sheet; only its eyes glow.
    A fire bowl at its foot lights it from below. 16 high."""
    rock('ziemia', (0, .2, -.6), (3.4, 3.2, 2), 5, 12)
    limb('belki', (0, .3, -3), (.2, .3, 8.6), 1.15, 1.0, 7)
    # the head: upright split logs of uneven length, black gaps between them
    hull('cien', [(x, y, z) for x, z in ((-1.9, 8.2), (1.9, 8.2), (-2.3, 13.4), (2.3, 13.4), (-1.1, 7.4), (1.1, 7.4)) for y in (-.75, 1.5)])
    for x, w, z0, z1, y in ((-2.25, .75, 9.0, 13.5, -.5), (-1.45, .7, 10.9, 13.9, -.95), (-.72, .62, 10.7, 14.1, -1.2), (0, .66, 11.2, 13.8, -1.3),
                            (.74, .7, 10.7, 14.2, -1.2), (1.5, .68, 10.9, 13.7, -.95), (2.28, .74, 8.8, 13.8, -.5)):
        q = rr.uniform(-.05, .05)
        hull('belki', [(x + sx * w / 2 * k + q * (z - 11), y + dy, z) for sx in (-1, 1) for z, k in ((z0, .75), ((z0 + z1) / 2, 1), (z1, .8))
                       for dy in (0, 1.1)] + [(x + q * (z1 - 11), y + .3, z1 + rr.uniform(.2, .6)), (x, y - .18, (z0 + z1) / 2)])
    for x, w, z1, y in ((-1.35, .8, 9.1, -1.0), (-.5, .85, 8.8, -1.25), (.42, .82, 8.7, -1.25), (1.3, .8, 9.2, -1.0)):  # jaw
        hull('belki', [(x + sx * w * .48, y + dy, z) for sx in (-1, 1) for z in (7.3 + abs(x) * .45, z1) for dy in (0, 1.2)])
    for s_ in (-1, 1):  # frowning brow, small eyes deep under it, notched ears
        beam('drewno', (s_ * 2.5, -1.15, 13.0), (s_ * .15, -1.75, 11.75), .5, .75)
        hull('cien', [(s_ * x, y, z) for x, z in ((.45, 11.7), (1.75, 12.3), (1.7, 11.2), (.6, 10.9)) for y in (-1.42, -.6)])
        hull('sloj', [(s_ * x, y, z) for x, z in ((.75, 11.42), (1.4, 11.62), (1.25, 11.18), (.85, 11.12)) for y in (-1.56, -1.3)])
        hull('belki', [(s_ * 2.4, -.2, 12.3), (s_ * 2.4, .5, 12.2), (s_ * 2.4, .1, 10.2), (s_ * 4.3, .5, 12.5), (s_ * 4.1, .3, 11.8)])
        hull('belki', [(s_ * 4.0, .2, 12.5), (s_ * 4.0, .6, 12.2), (s_ * 3.9, .3, 11.7), (s_ * (5.7 + .5 * (s_ > 0)), .9, 13.4 - .5 * (s_ > 0))])
    hull('drewno', [(-.3, -1.3, 11.7), (.3, -1.3, 11.7), (-.6, -1.3, 10.3), (.55, -1.3, 10.2), (.1, -2.5, 10.35), (0, -1.6, 9.95)])  # nose
    for x, h, w, up in ((-1.5, 1.2, .34, 1), (-.95, .5, .3, 0), (-.45, .75, .26, 0), (.1, .4, .34, 0), (.65, .95, .3, 0), (1.45, .75, .36, 1), (-.2, .45, .28, 1), (.95, .5, .26, 1)):
        z = 8.95 if up else 10.6
        d = h if up else -h
        hull('kosc', [(x - w / 2, -1.4, z), (x + w / 2, -1.4, z), (x, -1.05, z), (x + rr.uniform(-.12, .12), -1.55, z + d)])
    # crown: bent, torn plates of rusted sheet
    for i in range(8):
        a0, a1 = 2 * PI * (i - .06) / 8, 2 * PI * (i + 1.06) / 8
        h = (1.9, 1.1, 2.6, .7, 1.6, 2.2, 1.0, 2.0)[i]
        r = 2.45 + .12 * (i % 2)
        c0, c1, m = [Vector((r * math.cos(a), .1 + r * .72 * math.sin(a), 13.5 + .12 * (i % 3))) for a in (a0, a1, (a0 + a1) / 2 + rr.uniform(-.2, .2))]
        o = Vector((m.x, m.y - .1, 0)).normalized()
        hull('rdza', [q + o * d + Vector((0, 0, z)) for q in (c0, c1) for d in (0, .14) for z in (0, .9)] +
             [m + o * (.25 + d) + Vector((0, 0, .9 + h)) for d in (0, .1)])
    # below: crossed boards, a notched shield, skulls, a rag
    beam('drewno', (-3.9, -1.0, 4.6), (4.0, -.9, 5.6), .5, .7)
    beam('belki', (-2.8, -.9, 2.6), (2.6, -.8, 7.0), .45, .6)
    cyl('rdza', (-.1, -1.35, 5.2), 1.35, .25, 7, .5, (PI / 2, 0, 0))
    for x in (-3.4, 3.5):
        skull((x, -1.4, 4.6 + (x > 0) * .8), .8)
    rag(-1.4, 1.5, 4.2, 3.2, -1.25, 'rdza', 3)
    for k in range(5):  # nails
        limb('metal', (rr.uniform(-2, 2), -.8, 13 + rr.uniform(-.8, .4)), (rr.uniform(-2.6, 2.6), -2.1, 13.4 + rr.uniform(-.4, .8)), .1, .03, 4)
    fire_pot((-3.7, -3.2, -.2))
    light((-3.4, -4.6, 5.4), WARM, 24, 1.1)


@model
def jar_post():
    limb('belki', (0, 0, -2), (.3, 0, 8.4), .4, .3, 5)
    beam('drewno', (.2, 0, 7.8), (2.4, -.2, 8.6), .3)
    jar((2.1, -.2, 6.4), 1.1, 1.35)
    rock('kamien2', (0, 0, 0), (1.2, 1.1, .8), 3, 9)
    light((2.1, -.8, 6.4), JAR, 26, 1.6)


@model
def boards():
    """Trodden boardwalk of stolen doors and planks, flat (0.35): lies in the middle of a room. 26 x 12."""
    x = -13.0
    k = 0
    while x < 12:
        w = rr.uniform(1.5, 2.4)
        y = 1.6 * math.sin(x * .25)
        box(TINT[k % 4], (x + w / 2, y + rr.uniform(-.6, .6), .16), (w - .15, rr.uniform(5.6, 8.4), .28), (0, 0, rr.uniform(-.12, .12)))
        x += w
        k += 1
    for x, y, m, a in ((-7, 4.6, 'farba_n', .5), (5, -4.4, 'farba_c', -.3)):
        box(m, (x, y, .2), (5.8, 3.0, .26), (0, 0, a))
        with place((x, y, .36), rz=a):
            beam('metal', (-2, -1.3, 0), (-2, 1.3, 0), .08, .4)
            beam('metal', (2, -1.3, 0), (2, 1.3, 0), .08, .4)


@model
def stash():
    """Loot heap against a wall: 15 wide, 8 high."""
    crate((-3.4, 1.2, 1.9), 4.2, .15)
    crate((1.4, 1.8, 1.6), 3.6, -.25)
    crate((-2.6, 1.4, 5.4), 2.9, .5)
    barrel((5.2, .8, -.3), 4.2, 1.8)
    barrel((-7.2, .6, -.3), 3.8, 1.6)
    barrel((4.4, -2.6, 1.3), 3.4, 1.35, (0, PI / 2, .5))
    sack((-5.0, -2.2, -.2), 1.7, (0, .2, 0), 3)
    sack((-1.0, -2.0, -.2), 1.4, (.2, 0, 1), 4)
    sack((2.2, 1.6, 3.2), 1.3, (.2, .1, 2), 5)
    with place((-6.2, -.8, 3.7), ry=.15, rz=.3):
        wheel((0, 0, 1.6), 2.2, (PI / 2 - .25, 0, 0))
    goblet((.9, 1.0, 3.9), 1.7, 'beczka', (1.45, 0, .7))
    beam('drewno', (7.0, .6, -.5), (6.0, 1.8, 8.6), .26)  # hay fork
    for d in (-.6, 0, .6):
        beam('metal', (6.0 + d * .9, 1.8, 8.4), (5.9 + d, 1.9, 10.2), .16)
    beam('metal', (5.4, 1.8, 8.5), (6.6, 1.8, 8.5), .2)
    shield((-.4, -.2, 5.4), 1.35, (PI / 2 - .3, .1, .2), 'farba_n')


@model
def mushrooms():
    """Bed of glowing caps on a rotten log."""
    limb('belki', (-4.4, .6, .3), (4.6, .2, .7), 1.0, .8, 7)
    rock('ziemia_c', (0, 1.4, -.7), (5.6, 3, 1.7), 8, 12)
    for k, (x, y, z, h, r) in enumerate(((-3, .2, 1, 2.6, 1.2), (-1.4, 1.2, 1, 3.8, 1.6), (.6, 0, 1.1, 1.8, .9), (2.2, .9, 1.2, 3.0, 1.35), (3.6, 0, 1.0, 1.6, .75), (-4.6, -.8, 0, 1.4, .7), (.2, -1.4, -.2, 1.3, .6))):
        limb('kosc', (x, y, z - .4), (x + .15, y - .1, z + h), .2 * r + .08, .16 * r + .05, 5)
        cyl('grzyb', (x + .15, y - .1, z + h - .15), r, .28, 8, r * .92)
        cyl('jajo_b', (x + .15, y - .1, z + h + .1), r * 1.0, .55 * r, 8, r * .3)
    light((0, -2.2, 4), JAR, 22, 1.2)


# ------------------------------------------------------------------------------------------------------------ room 3
@model
def scaffold():
    """Kobolds' scaffold on the ore face: three bays, two decks, a bucket hoist with a treadwheel, a chute. 34 x 24."""
    X = (-15.5, -6, 3.5, 12.5)
    for x in X:
        for y in (-4.6, 3.0):
            limb('belki', (x, y, -3), (x + rr.uniform(-.4, .4), y, 22.6 if x < 4 else 17.4), .62, .46, 6)
    for a, b_ in (((-15.5, 0), (-6, 9)), ((3.5, 0), (-6, 9)), ((3.5, 9), (12.5, 0)), ((-6, 9.6), (3.5, 17))):
        beam('drewno', (a[0], -4.9, a[1]), (b_[0], -4.9, b_[1]), .42)
    deck(-16.5, 13.6, -5.2, 3.6, 9.2)
    deck(-16.5, 4.4, -4.9, 3.6, 17.2)
    rail((-16, -5.0, 9.3), (-7, -5.0, 9.3), 2.3, 3)
    rail((-15.8, -4.8, 17.3), (3.8, -4.8, 17.3), 2.2, 4)
    ladder((-9.6, -6.0, -.8), (-9.8, -5.1, 9.2), 2.0)
    ladder((.6, -5.6, 9.2), (.4, -4.9, 17.2), 1.9)
    # ore face behind: dark rock with glowing veins
    for k, (x, z, s) in enumerate(((-12, 5, 4.6), (-3, 4.2, 5), (7, 4.6, 4.8), (-9, 13.6, 4.8), (1, 13, 4.6), (9, 12.6, 4), (-6, 21, 5))):
        rock('ruda', (x, 5.4, z), (s * 1.15, 3.2, s), 90 + k, 13)
    P = [(-14, 2.4, 3), (-10.4, 2.0, 6.6), (-5.6, 2.0, 5.4), (-1, 1.8, 7.4), (4.6, 2.0, 5.2), (9.4, 2.0, 7.0)]
    Q = [(-13.4, 2.2, 12.2), (-8.8, 1.9, 14.8), (-3.6, 2.0, 12.6), (1.6, 1.9, 14.6), (6.4, 2.2, 12.6)]
    for L_ in (P, Q):  # veins: broken lenses of ore, thick in the middle
        for i in range(len(L_) - 1):
            a, b_ = Vector(L_[i]), Vector(L_[i + 1])
            limb('ruda', a + Vector((0, 1.6, 0)), b_ + Vector((0, 1.6, 0)), 1.9, 1.9, 6)
            for k in range(3):
                q = a.lerp(b_, (k + .5) / 3) + Vector((0, .1, rr.uniform(-.3, .3)))
                w = rr.uniform(.55, 1.0) * (1.3 if k == 1 else 1)
                rock('zyla', q, (1.75 * w, .95, 1.0 * w), 500 + i * 7 + k, 9)
    light((-3, -9, 6.5), ORE, 40, 3.6)
    light((-5, -9, 17), WARM, 40, 3.0)
    # hoist: treadwheel on the right, belt of buckets up to the top deck
    c = Vector((16.4, -1.6, 5.2))
    n, r = 12, 4.6
    for i in range(n):
        a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
        for y in (-1.5, 1.5):
            hull('drewno', [(c.x + q * math.cos(a), c.y + y + d, c.z + q * math.sin(a)) for a in (a0, a1) for q in (r, r - .5) for d in (-.18, .18)])
        beam(TINT[i % 4], (c.x + (r - .3) * math.cos(a0), c.y - 1.5, c.z + (r - .3) * math.sin(a0)), (c.x + (r - .3) * math.cos(a0), c.y + 1.5, c.z + (r - .3) * math.sin(a0)), .2, 1.4, -a0)
    for i in range(3):
        a = PI * i / 3 + .3
        for y in (-1.6, 1.6):
            beam('belki', (c.x - (r - .3) * math.cos(a), c.y + y, c.z - (r - .3) * math.sin(a)), (c.x + (r - .3) * math.cos(a), c.y + y, c.z + (r - .3) * math.sin(a)), .28)
    limb('metal', (c.x, c.y - 2.8, c.z), (c.x, c.y + 3.2, c.z), .35, .35, 6)
    for y in (-2.6, 2.4):
        beam('belki', (c.x - 3.2, c.y + y, -2.5), (c.x, c.y + y, c.z + .5), .5)
        beam('belki', (c.x + 3.2, c.y + y, -2.5), (c.x, c.y + y, c.z + .5), .5)
    top, bot = Vector((5.4, -3.4, 20.4)), Vector((14.0, -3.4, 1.2))
    for q in (-.75, .75):
        beam('lina', bot + Vector((q, 0, q * .5)), top + Vector((q, 0, q * .5)), .2)
    for i in range(6):
        p = bot.lerp(top, (i + .4) / 6)
        cyl('rdza', p + Vector((.7, -.2, -.1)), .7, 1.3, 7, .95, (0, -.42, 0))
        if i % 2:
            rock('zyla', p + Vector((.3, -.2, 1.2)), (.6, .6, .4), i, 7)
    limb('belki', (5.4, -4.8, 20.4), (5.4, 1.6, 20.4), .75, .75, 8)
    limb('belki', (3.6, -4.4, 17), (5.4, -4.4, 21), .4, .35, 5)
    # chute with spilled ore
    with place((-13.6, -5.4, 9.4), rx=.95, rz=-.12):
        boxr('deski', -1.4, 1.4, -10.4, 0, -.15, .1)
        for s in (-1.4, 1.4):
            boxr('belki', s - .15, s + .15, -10.4, 0, 0, 1.1)
    for k in range(5):
        ore((-13.8 + rr.uniform(-2.4, 2.4), -7.2 + rr.uniform(-.8, 1.2), .3), (1.1, 1.0, .9), 130 + k, 1)
    jar((-6, -5.4, 6.4), 1.8, 1.4)
    jar((11.6, -5.4, 13.0), 2.0, 1.3)
    jar((-15.2, -5.3, 20.2), 1.5, 1.2)


@model
def high_rail():
    """Hanging tramway along a wall: 48 of track on trestle bents and chains, deck at 19, a loaded cart and a tipped one."""
    L = 48.0
    for y in (-1.9, 1.9):
        for a, b_, z in ((-24.6, -7, 18.3), (-8, 9, 18.5), (8, 24.6, 18.2)):
            beam('belki', (a, y, z), (b_, y, z + rr.uniform(-.2, .2)), .7, .6)
    with place((0, 0, 18.9)):
        track((-24, 0, 0), (24, 0, 0))
    for k in range(4):
        x = -21 + k * 14 + rr.uniform(-.6, .6)
        for y, q in ((-2.2, -1), (2.2, 1)):
            limb('belki', (x + rr.uniform(-.6, .6), y * 2.1 + 1.2, -3), (x, y, 18.4), .62, .5, 6)
            beam('metal', (x + 3, y * 1.05, 18.4), (x + 3, y * 1.05, 27), .2)
        beam('drewno', (x, -3.4, 5.5), (x, 5.2, 9.5), .4)
        beam('drewno', (x, 4.4, 10), (x, -2.6, 14.6), .4)
        if k < 3:
            beam('drewno', (x + .2, -2.8, 13.0 + k % 2), (x + 13.6, -2.4, 17.2), .4)
    with place((-12, 0, 19.0)):
        minecart()
    with place((9.5, 0, 19.0)):
        minecart(True)
    jar((-4, -2.6, 15.4), 2.0, 1.5)
    jar((17, -2.6, 15.0), 2.2, 1.5)
    light((-4, -5, 15), JAR, 34, 1.7)
    for k in range(4):
        ore((9 + rr.uniform(-4, 4), -1.6 + rr.uniform(-1, 2), .3), (1.3, 1.2, 1.0), 160 + k, 1)


@model
def hang_rail():
    """Tramway hung on chains from the vault: a 58 long span, deck at 17.4, a cart on it; nothing under 14.5."""
    L = 58.0
    for y in (-1.9, 1.9):
        for k in range(3):
            a = -29.2 + k * 19.4
            beam('belki', (a, y, 16.7 + .2 * (k % 2)), (a + 20, y, 16.8 + rr.uniform(-.15, .15)), .75, .6)
    for k in range(int(L / 1.9)):
        if k in (7, 19, 20):
            continue
        x = -L / 2 + .9 + k * 1.9
        boxr(rr.choice(TINT), x - .75, x + .75, -2.9 + rr.uniform(-.5, .4), 2.9 + rr.uniform(-.4, .5), 17.1, 17.3)
    for s in (-1, 1):
        beam('metal', (-L / 2, s * 1.35, 17.45), (L / 2, s * 1.35, 17.45), .24)
    for k in range(4):
        x = -22 + k * 14.6
        limb('belki', (x, -3.6, 16.2), (x, 3.6, 16.2), .5, .5, 6)
        for s in (-1, 1):
            beam('metal', (x, s * 3.3, 16.2), (x + rr.uniform(-.4, .4), s * 2.6, 46), .24)
        if k < 3:
            beam('drewno', (x + .4, -2.6, 17.4), (x + 7, -2.6, 21.4), .3)
            beam('drewno', (x + 14.2, -2.6, 17.4), (x + 7, -2.6, 21.4), .3)
    with place((5, 0, 17.2)):
        minecart()
    jar((-7.4, -3.4, 18.6), 0, 1.5)
    beam('drewno', (-7.4, -2.6, 21.2), (-7.4, -3.6, 21.0), .25)
    beam('lina', (-7.4, -3.4, 21.0), (-7.4, -3.4, 20.0), .1)
    jar((21.8, 3.5, 15.2 + 2.2), .2, 1.4)
    light((-7.4, -6, 16.6), JAR, 40, 2.0)


@model
def bridge_post():
    """Crooked tower a rope bridge ends on: 17 high, 5 wide."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            limb('belki', (sx * 2.3, sy * 2.0 + .5, -3), (sx * 1.7, sy * 1.5, 17), .5, .4, 5)
        beam('drewno', (sx * 2.1, -1.8, 3), (sx * 1.8, 1.8, 9), .34)
        beam('drewno', (sx * 2.0, 1.9, 9.4), (sx * 1.7, -1.7, 15), .34)
    ladder((0, -2.4, 0), (0, -1.8, 16.6), 1.8)
    deck(-2.6, 2.6, -2.3, 2.6, 17.1)
    jar((2.4, -2.2, 14.6), 1.2, 1.2)


@model
def pit_props():
    """Shored wall: four crooked props, cap logs, lagging boards and a lamp; 30 wide, 19 high, tight to the wall."""
    X = [-13.5, -4.6, 4.8, 13.6]
    for i, x in enumerate(X):
        limb('belki', (x, -1.6, -3), (x + rr.uniform(-.8, .8), 1.4, 18.4), .85, .7, 6)
        beam('drewno', (x + 2.6, -1.4, 13.6), (x + .2, .9, 17), .5) if i < 3 else None
    limb('belki', (-16, .8, 17.8), (0, .9, 18.6), .8, .7, 6)
    limb('belki', (-1, 1.0, 18.9), (16, .8, 17.9), .75, .7, 6)
    for i in range(3):
        for k in range(6):
            if rr.random() < .85:
                z = 1 + k * 2.8
                beam(TINT[(i + k) % 4], (X[i] - .6, -.2 + z * .1, z + rr.uniform(-.4, .4)), (X[i + 1] + .6, -.2 + z * .1, z + rr.uniform(-.7, .7)), .3, 1.5)
    boxr('ziemia_c', -13, 13, 2.2, 2.6, -2, 17.5)
    for k in range(3):
        rock('ziemia', (-11 + 10.5 * k, 1.2, -1), (4, 2.6, 2.4), 40 + k, 11)
    jar((-4.6, -2.6, 12), 1.5, 1.35)
    # picks and a shovel leaned on the wall
    beam('drewno', (7.4, -2.6, 0), (7.9, -.9, 5.2), .28)
    hull('metal', [(x, y, z) for x, z in ((7.3, 5.0), (8.5, 5.0), (7.2, 6.4), (8.7, 6.4), (8.0, 7.3)) for y in (-1.05, -.85)])
    beam('drewno', (9.4, -2.6, 0), (9.9, -.9, 6.6), .28)
    beam('metal', (9.7, -.95, 6.7), (11.9, -.8, 5.2), .36)
    cyl('blacha', (-8.8, -2.6, -.2), 1.1, 1.9, 8, 1.4)
    light((-4.6, -5, 11), JAR, 32, 1.7)


@model
def ore_pile():
    q = random.Random(4)
    for k in range(11):
        a = q.uniform(0, 2 * PI)
        d = q.uniform(1.4, 4.8)
        s = q.uniform(1.4, 2.4)
        ore((d * math.cos(a), d * .7 * math.sin(a), q.uniform(0, .6)), (s, s, s * .85), 200 + k, 2)
    ore((0, .4, 2.0), (3.0, 2.6, 2.8), 230, 4)
    ore((1.8, 1.6, 3.0), (2.0, 1.8, 2.6), 231, 2)
    light((0, -4.5, 4), ORE, 26, 1.5)
    beam('drewno', (-3.4, -2.6, .5), (-1.2, -.4, 6.4), .28)
    beam('metal', (-2.9, -.6, 5.6), (.6, -.4, 6.4), .36)


@model
def minecart_rail():
    """A loaded cart on 14 studs of track with a buffer of logs."""
    track((-7, 0, 0), (7, 0, 0))
    with place((-1.4, 0, .05)):
        minecart()
    limb('belki', (6.4, -2.4, .9), (6.4, 2.4, .9), .9, .85, 7)
    for s in (-1, 1):
        beam('belki', (6.4, s * 1.8, -1), (6.4, s * 1.8, 3.4), .5)


@model
def track_24():
    """Flat track, 24 long (0.35 high): goes through the middle of the room."""
    track((-12, 0, 0), (12, 0, 0))


@model
def collapse():
    """Caved-in gallery: a broken frame, a wall of earth and boulders, planks and a crushed cart. 28 wide, 18 high."""
    q = random.Random(8)
    for k in range(13):
        x = q.uniform(-9, 9)
        z = q.uniform(0, 12) * (1 - abs(x) / 16)
        s = q.uniform(2.6, 4.6)
        rock(('ziemia', 'kamien2', 'ziemia_c', 'ruda')[k % 4], (x, 3.2 - z * .1 + q.uniform(-1, 1), z), (s, s * .8, s * .85), 50 + k, 11)
    limb('belki', (-11.6, -1.6, -3), (-10.6, -1.0, 16.6), 1.0, .85, 6)
    limb('belki', (11.4, -1.6, -3), (12.0, -1.2, 9.2), 1.0, .85, 6)
    limb('belki', (12.0, -1.2, 9.0), (9.4, -4.2, 13.4), .85, .5, 6)
    limb('belki', (-13.4, -1.2, 16.2), (2.0, -2.4, 13.4), .95, .8, 6)
    limb('belki', (2.4, -2.6, 13.0), (8.8, -4.4, 2.0), .85, .8, 6)
    for a, b_ in (((-7, -3.4, .4), (-1, -1.6, 7.4)), ((-2, -4.6, .3), (6, -2.4, 4.4)), ((4, -4.8, .3), (9.4, -2.2, 6.8)), ((-9.4, -2.4, 9), (-3, -1.8, 12.4))):
        beam(q.choice(TINT), a, b_, .34, 1.5)
    with place((-4.6, -4.4, 1.2), rx=.5, rz=.5, ry=.35):
        minecart(False)
    for k in range(5):
        rock('kamien2' if k % 2 else 'ziemia', (q.uniform(-9, 9), -5.4 + q.uniform(-1, 1), 0), (1.3, 1.1, .9), 80 + k, 9)
    box('farba_c', (0, -3.4, 10.6), (5.4, .3, 2.0), (0, .22, .05))
    skull((0, -3.9, 10.6), .8)
    limb('zyla', (-7.2, -.9, 6.2), (-4.6, -1.1, 8.8), .35, .15, 4)
    limb('zyla', (4.4, -.9, 8.0), (6.8, -1.0, 5.4), .4, .15, 4)


# ------------------------------------------------------------------------------------------------------------ room 4
@model
def winch():
    """Head frame over the chief's shaft: four leaning legs braced on every side, a deck with a wheel house and a big
    spoked wheel, a bucket as wide as a man on the rope; a log ring round the hole. 30 high from the pit's floor."""
    cyl('cien', (0, 0, .05), 7.6, .2, 14)
    n = 12
    for i in range(n):
        a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
        limb('belki' if i % 2 else 'drewno', (8.3 * math.cos(a0), 8.3 * math.sin(a0), .9 + .3 * (i % 2)), (8.3 * math.cos(a1), 8.3 * math.sin(a1), .9 + .3 * (i % 2)), .85, .8, 6)
        if i % 3 == 0:
            rock('zyla', (7.0 * math.cos(a0 + .2), 7.0 * math.sin(a0 + .2), .3), (.9, .7, .5), i, 7)
    B, Tp, H = 10.4, 3.6, 20.0
    legs = [(sx, sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    P = lambda s, z: Vector((s[0] * (B + (Tp - B) * z / H), s[1] * (B + (Tp - B) * z / H), z))
    for i, s in enumerate(legs):
        limb('belki', P(s, -4), P(s, H + .6), 1.0, .75, 7)
        t = legs[(i + 1) % 4]
        for z in (8.2, 14.4):
            beam('drewno', P(s, z), P(t, z + rr.uniform(-.2, .2)), .55)
        a, b_ = (s, t) if i % 2 else (t, s)
        if i != 0:
            beam('drewno', P(a, 1.2), P(b_, 8), .5)
        beam('drewno', P(b_, 8.4), P(a, 14.2), .45)
    deck(-6, 6, -5, 5, H + .6)
    c = Vector((0, 0, H + 5.0))
    for s in (-1, 1):
        for x in (-3.4, 3.4):
            beam('belki', (x, s * 1.9, H + .5), (0, s * 1.9, c.z + .4), .5)
    n, r = 14, 4.0
    for i in range(n):
        a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
        hull('metal', [(c.x + q * math.cos(a), y, c.z + q * math.sin(a)) for a in (a0, a1) for q in (r, r - .6) for y in (-.35, .35)])
    for i in range(4):
        a = PI * i / 4 + .2
        beam('drewno', c - Vector((math.cos(a), 0, math.sin(a))) * (r - .4), c + Vector((math.cos(a), 0, math.sin(a))) * (r - .4), .3)
    limb('metal', (0, -2.6, c.z), (0, 2.6, c.z), .45, .45, 7)
    # rope over the wheel: down to the bucket, back to the drum
    beam('lina', (-r + .2, 0, c.z), (-r + .2, 0, 13.0), .3)
    beam('lina', (r * .7, 0, c.z + r * .7), (13.5, 0, 3.6), .26)
    with place((-r + .2, 0, 7.4)):
        cyl('beczka', (0, 0, 0), 2.3, 4.2, 9, 2.9)
        for z, q in ((.6, 2.5), (3.4, 2.9)):
            cyl('metal', (0, 0, z), q, .45, 9)
        for s in (-1, 1):
            beam('metal', (s * 2.7, 0, 4.0), (0, 0, 5.8), .22)
        ore((.6, -.6, 4.2), (1.3, 1.2, .9), 3, 3)
        ore((-1.0, .6, 4.1), (1.2, 1.1, .8), 4, 2)
    # drum with a crank
    limb('drewno', (13.5, -2.6, 3.2), (13.5, 2.6, 3.2), 1.3, 1.3, 9)
    for y in (-3, 3):
        beam('belki', (11.8, y, -4), (13.5, y, 4.4), .5)
        beam('belki', (15.2, y, -4), (13.5, y, 4.4), .5)
    beam('metal', (13.5, -4.0, 3.2), (13.5, -4.0, 5.6), .3)
    beam('drewno', (13.5, -4.0, 5.6), (13.5, -5.6, 5.6), .34)
    jar((-6.4, -6.2, 11.6), 2.4, 1.5)
    jar((6.6, -6.0, 11.0), 2.8, 1.5)
    light((0, -12, 5), ORE, 40, 2.6)
    light((0, -9, 19), JAR, 40, 2.4)


@model
def frost_chest():
    """The secret by the shaft (laki.md 3.5): an open box of frost amulets, a petal and a thorn on its lid. 4 wide."""
    for k in range(3):
        boxr('beczka', -2.0, 2.0, -1.25, 1.15, -.6 + k * .75, .1 + k * .75, (0, 0, .02 * (k - 1)))
    for s in (-1, 1):
        for y in (-1.3, 1.2):
            boxr('metal', s * 1.85 - .22, s * 1.85 + .22, y - .16, y + .16, -.6, 1.75)
    boxr('metal', -2.05, 2.05, -1.38, 1.28, .62, .84)
    boxr('metal', -.35, .35, -1.45, -1.2, .7, 1.5)
    with place((0, 1.2, 1.65), rx=1.25):  # the lid stands open, its inside to the room
        boxr('beczka', -2.05, 2.05, 0, 2.3, -.1, .3)
        for s in (-1, 1):
            boxr('metal', s * 1.85 - .2, s * 1.85 + .2, -.05, 2.4, -.18, .38)
        for k in range(3):  # petal: three leaves; thorn below
            with place((0, 1.35, .34), rz=(k - 1) * .8):
                hull('kosc', [(x, y, z) for x, y in ((0, 0), (-.2, .4), (.2, .4), (0, .8)) for z in (-.08, .08)])
        hull('kosc', [(x, y, z) for x, y in ((-.12, 1.3), (.12, 1.3), (.1, .45)) for z in (.24, .42)])
    hull('mroz', [(x, y, 1.5) for x in (-1.6, 1.6) for y in (-.95, .85)] + [(-.6, 0, 1.75), (.7, .2, 1.8)])
    for k, (x, y, z, q) in enumerate(((-1.0, -.4, 1.85, .2), (.1, -.7, 1.8, -.3), (1.05, -.2, 1.95, .4), (-.3, .35, 2.0, 0))):
        with place((x, y, z), rx=.5, rz=q):  # amulet: a faceted drop in a tin ring
            hull('mroz', [(0, 0, .62), (0, 0, -.5), (.32, 0, .1), (-.32, 0, .1), (0, .2, .1), (0, -.2, .1)])
            cyl('kosc', (0, -.06, .58), .17, .12, 6, None, (PI / 2, 0, 0))
    for x, y, h in ((-2.7, -.6, 1.2), (2.6, .2, 1.6), (2.9, -.9, .8)):  # frost on the ground beside it
        limb('mroz', (x, y, -.4), (x + (.3 if x > 0 else -.3), y - .1, h), .28, 0, 5)


@model
def cage():
    """Cage on a chain (origin on the ceiling, down to -13): a lantern of glow-worm jars, bones on its floor."""
    for k in range(6):
        cyl('metal', (0, 0, -1.2 - k * .95), .34 if k % 2 else .2, .8, 5)
    n, r = 8, 2.4
    for z, q in ((-6.6, r * .55), (-8.0, r), (-12.4, r)):
        for i in range(n):
            a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
            beam('metal', (q * math.cos(a0), q * math.sin(a0), z), (q * math.cos(a1), q * math.sin(a1), z), .26)
    for i in range(n):
        a = 2 * PI * i / n
        beam('metal', (r * math.cos(a), r * math.sin(a), -12.4), (r * math.cos(a), r * math.sin(a), -8), .16)
        beam('metal', (r * math.cos(a), r * math.sin(a), -8), (r * .5 * math.cos(a), r * .5 * math.sin(a), -6.4), .16)
    cyl('deski_c', (0, 0, -12.7), r, .3, 8)
    jar((-.6, 0, -11.6), 0, 1.3)
    jar((.9, .5, -11.7), 0, 1.0)


@model
def throne():
    """The chief's throne of scrap: a wagon wheel for a halo with forks and spoons, a velvet seat on crates, a hoard of tin
    and gold at its feet. 26 wide, 18 high."""
    for k, (w, d, z) in enumerate(((20, 10, 1.2), (15, 8, 2.6), (10, 6.4, 4.0))):
        x = -w / 2
        while x < w / 2 - .2:
            ww = min(rr.uniform(1.6, 2.4), w / 2 - x)
            boxr(rr.choice(TINT), x + .04, x + ww - .04, 4 - d + rr.uniform(-.25, .1), 4, -2.5 if k == 0 else z - 1.6, z)
            x += ww
        beam('belki', (-w / 2, 4 - d - .25, z - .4), (w / 2, 4 - d - .25, z - .3), .4)
    # seat
    boxr('beczka', -2.9, 2.9, -.6, 3.4, 4, 6.4)
    hull('aksamit', [(x, y, z) for x in (-2.6, 2.6) for y in (-.8, 2.8) for z in (6.4, 7.0)] + [(0, 1, 7.4)])
    hull('aksamit', [(x, y, z) for x, z in ((-2.4, 7), (2.4, 7), (-2.4, 13.4), (2.4, 13.4), (0, 14.4)) for y in (2.4, 3.0)])
    for s in (-1, 1):
        limb('belki', (s * 2.8, 2.9, 3.6), (s * 3.2, 3.1, 15.4), .5, .4, 6)
        cyl('zloto', (s * 3.2, 3.1, 15.3), .75, 1.0, 7, .2)
        barrel((s * 3.7, .9, 4.0), 4.4, 1.15)
        skull((s * 3.7, -.5, 9.0), .8)
    old, K.XF = K.XF, K.XF @ Matrix.Diagonal((1 / 1.2, 1, 1, 1))  # places.py stands it 1.2 times wider than high: the halo stays round
    wheel((0, 3.6, 13.2), 4.8, (PI / 2, 0, .2))
    for i in range(9):  # rays: forks, blades, spoons, nailed to the wheel's rim
        a = PI * (i + .5) / 9
        d = Vector((math.cos(a), 0, math.sin(a)))
        t = Vector((-d.z, 0, d.x))
        p, q = Vector((0, 3.35, 13.2)) + d * 3.9, Vector((0, 3.3, 13.2)) + d * (5.7 if i % 2 else 5.3)
        beam('kolo', p, q, .34)
        beam('metal', p + d * .75 - t * .4, p + d * .75 + t * .4, .5, .3)
        if i % 3 == 0:
            beam('blacha', q - t * .8, q + t * .8, .26)
            for u in (-.8, 0, .8):
                limb('blacha', q + t * u, q + t * u + d * 1.6, .13, .05, 4)
        elif i % 3 == 1:
            hull('blacha', [q + d * 2.2, q - d * .1] + [q + d * .5 + t * x + Vector((0, y, 0)) for x, y in ((-.6, 0), (.6, 0), (0, -.2), (0, .2))])
        else:
            cyl('blacha', q + d * .6 + Vector((0, .1, 0)), .75, .22, 8, None, (PI / 2, 0, 0))
    K.XF = old
    crown((0, 2.6, 14.6), 1.1, .7, 'zloto', (0, 0, .2))
    # the hoard
    q = random.Random(2)
    for x, y, r, h in ((-8.6, -.6, 4.2, 3.6), (8.8, -.2, 4.6, 4.2), (-5.6, -2.8, 2.4, 1.6), (6.0, -3.2, 2.6, 1.7)):
        cyl('zloto', (x, y, -.6 + 1.2 * (abs(x) < 9)), r, h, 9, r * .22)
        for k in range(4):
            a = q.uniform(PI, 2 * PI)
            goblet((x + r * .6 * math.cos(a), y + r * .6 * math.sin(a), h * .5 + .3), 1.5, q.choice(('zloto', 'blacha')), (q.uniform(-.5, .5), q.uniform(-.5, .5), 0))
    chest((-10.6, -3.6, 0), .3, 1.5)
    chest((11.0, -3.6, 0), -.35, 1.5)
    plate((9.6, -1.6, 3.4), 1.3, 'blacha', (.9, 0, .2))
    goblet((-8.0, -2.5, 2.7), 2.7, 'zloto', (1.35, .1, .9))
    for s in (-1, 1):
        fire_pot((s * 7.0, -5.0, 0))
    light((7, -7.5, 5.5), WARM, 40, 1.6)  # over the two fires at its feet
    light((-7, -7.5, 5.5), WARM, 40, 1.6)


@model
def banner():
    """The chief's banner: a bent sapling rammed into the ground, 21 high, the cloth tied all along it (no crossbar), its hem torn,
    his crown painted on it. Cloth to +x; the other hand = turned by 180."""
    P = [(0, 0, -3), (-.2, 0, 7), (0, 0, 15), (.9, 0, 18.6), (3.2, 0, 20.6), (6.6, 0, 21.2)]
    for k in range(5):
        limb('belki', P[k], P[k + 1], .62 - .08 * k, .54 - .08 * k, 6)
    n, top, low = 6, (17.8, 19.4, 20.2, 20.6, 20.8, 20.9, 20.8), (4.6, 7.2, 4.0, 6.4, 3.2, 5.6, 2.6)
    X = lambda i: .25 + 1.12 * i
    Y = lambda i, z: .42 * math.sin(i * 1.15 + z * .22) * min(1, i / 2)
    for i in range(n):  # strips, folded: the hem band and one patch in ochre
        for m, u0, u1 in (('szkarlat', 0, .5), ('szkarlat', .5, .84), ('ochra', .84, 1)):
            z = lambda j, u: top[j] + (low[j] - top[j]) * u
            q = [(X(i), z(i, u0)), (X(i + 1), z(i + 1, u0)), (X(i + 1), z(i + 1, u1)), (X(i), z(i, u1))]
            hull(m, [(x, Y(i + k, zz) + d, zz) for (x, zz), k in zip(q, (0, 1, 1, 0)) for d in (-.09, .09)])
    for x0, x1, h in ((1.5, 2.9, 14.4), (2.9, 4.4, 15.6), (4.4, 5.8, 14.4)):  # crown, on both faces
        for y in (-.62, .62):
            hull('ochra', [(x, y + d, z) for x, z in ((x0, 11), (x1, 11), (x1, 12.6), ((x0 + x1) / 2, h), (x0, 12.6)) for d in (-.2, .2)])
    for z in (6.5, 9.5, 12.5, 15.5):
        limb('belki', (-.1, 0, z), (-.1, 0, z + .5), .72, .72, 6)
    for k in range(4):  # stones that hold it
        a = k * PI / 2 + .4
        rock('belki', (1.3 * math.cos(a), 1.3 * math.sin(a), .1), (1.0, .8, 1.0), 40 + k, 7)


def lamp_(c, s, hang):
    """A cheap lantern (R09): a glowing block between a cap and a base, on a rod."""
    x, y, z = c
    beam('metal', (x, y, z + .8 * s), (x, y, z + .8 * s + hang), .14)
    cyl('metal', (x, y, z + .5 * s), .6 * s, .45 * s, 4, 0, (0, 0, PI / 4))
    box('metal', (x, y, z - .55 * s), (.8 * s, .8 * s, .16 * s))
    box('ogien', (x, y, z), (.62 * s, .62 * s, 1.0 * s))


def buckler(c, r, rot, m):
    """A round shield of three plates: the iron rim behind, the painted face, the boss."""
    M = mtx(c, rot)
    for col, q, z0, z1 in (('metal', 1.0, -.1, .16), (m, .84, .1, .3)):
        hull(col, [M @ Vector((q * r * math.cos(a), q * r * math.sin(a), z)) for a in [PI * k / 4 for k in range(8)] for z in (z0, z1)])
    hull('metal', [M @ Vector((.28 * r * math.cos(a), .28 * r * math.sin(a), .25)) for a in [PI * k / 2.5 for k in range(5)]] + [M @ Vector((0, 0, .75))])


@model
def palisade():
    """The guard post at the way out (R09), in the exit portal's frame: sharpened stakes from wall to wall, a gateway of two crooked
    trunks (22 clear, 18.4 high: the portal's arch stands in it) under the chief's crown on a sign, a watch box on legs at the
    right with a lit window and a horn, the guards' fire and dice barrel at the left. 53 wide, 23 high."""
    q = random.Random(9)
    for s, n in ((-1, 9), (1, 8)):
        x = 14.4
        for k in range(n):
            r = q.uniform(.72, .98)
            h = q.uniform(9.0, 12.6) - (k == 3) * 2.6
            y = q.uniform(-.25, .25) + .012 * (x - 14) ** 2 * -1
            m = 'belki' if k % 3 == 1 else 'deski' if k % 3 else 'kolo'
            p = Vector((s * x, y, -2.5)), Vector((s * (x + q.uniform(-.35, .35)), y + q.uniform(-.2, .2), h))
            limb(m, p[0], p[1], r, r * .86, 5)
            limb('deski' if m == 'belki' else m, p[1], p[1] + Vector((q.uniform(-.2, .2), 0, 2.3)), r * .86, 0, 5)
            x += r * 1.72
        for z in (3.2, 7.4):
            limb('belki', (s * 12.4, -1.0, z), (s * 26.0, -2.4, z + q.uniform(-.5, .5)), .42, .36, 5)
    # the gateway
    for s in (-1, 1):
        limb('belki', (s * 12.6, 0, -3), (s * 13.2, .1, 9), 1.35, 1.15, 7)
        limb('belki', (s * 13.2, .1, 8.6), (s * 12.5, 0, 22.4 if s < 0 else 23.4), 1.15, .9, 7)
        for z in (7.8, 17.6):
            cyl('deski', (s * 13.0, 0, z), 1.42, 1.1, 7)
        lamp_((s * 10.6, -1.7, 15.2), 1.5, .9)
        beam('belki', (s * 12.8, -.4, 17.2), (s * 10.2, -1.9, 17.3), .34)
    limb('belki', (-15.4, 0, 19.7), (15.0, 0, 20.1), .92, .8, 6)
    limb('kolo', (-14.2, .3, 21.5), (14.6, .3, 21.1), .55, .5, 6)
    panel(-4.6, 4.6, 18.4, 23.0, -1.1, ('farba_c',), jag=.45, w=(1.6, 2.0), th=.35)
    hull('zloto', [(x, y, z) for x in (-2.7, 2.7) for y in (-1.65, -1.3) for z in (19.5, 20.5)])
    for x, w, h in ((-2.0, .75, 22.3), (0, .95, 22.9), (2.0, .75, 22.3)):
        hull('zloto', [(x + d, y, 20.4) for d in (-w, w) for y in (-1.65, -1.3)] + [(x, y, h) for y in (-1.65, -1.3)])
    # hung on the stakes: a wheel, two round shields, a patched barn door
    wheel((-18.2, -1.9, 6.2), 3.3, (PI / 2 - .1, 0, .3))
    buckler((-24.2, -2.9, 7.4), 2.0, (PI / 2 - .1, 0, .2), 'farba_n')
    with place((15.2, -1.9, .4), ry=.12):
        panel(-.2, 4.8, 0, 6.8, 0, ('farba_n', 'farba_n', 'deski'), jag=.2)
        beam('deski', (.2, -.3, 1.0), (4.4, -.3, 5.8), .2, .5)
    # the watch box
    with place((20.6, -2.2, 0), rz=-.22):
        for x in (-3.5, 3.5):
            for y in (-2.7, 3.0):
                limb('belki', (x * 1.15, y * 1.12, -2.5), (x, y, 19.4), .55, .42, 6)
            beam('kolo', (x * 1.1, -2.9, 5.6), (-x * .2, -2.8, 11.2), .4)
        deck(-4.6, 4.7, -3.9, 3.8, 12.2)
        panel(-3.9, 3.9, 12.2, 15.2, -3.3, jag=.35)
        for s in (-1, 1):
            with place((s * 3.8, 0, 0), rz=s * PI / 2):
                panel(-3.2, 3.2, 12.2, 15.2, 0, jag=.35)
        panel(-3.8, 3.8, 12.2, 19.2, 3.1, ('belki', 'deski_c'))
        tin_roof(-4.9, 4.9, -5.0, 4.6, 18.9, 21.4, ('rdza', 'farba_n', 'rdza', 'deski_s'))
        lamp_((-1.2, -2.2, 16.9), 1.5, .8)
        buckler((2.0, -3.8, 13.6), 1.4, (PI / 2, 0, 0), 'farba_c')
        P = [Vector(p) for p in ((-4.4, -4.3, 15.4), (-3.4, -4.7, 15.0), (-2.2, -4.9, 15.2), (-1.3, -5.0, 16.1))]  # the horn
        for k, (r0, r1) in enumerate(((.62, .42), (.42, .26), (.26, .12))):
            limb('zloto', P[k], P[k + 1], r0, r1, 6)
        ladder((-1.6, -6.8, -.3), (-1.6, -4.1, 12.4), 2.0)
    # the guards' corner
    fire_pot((-15.8, -6.4, 0))
    barrel((-20.4, -6.0, -.2), 3.2, 1.35)
    crown((-20.4, -6.0, 3.05), .62, .4, 'zloto', gem=False)
    boxr('deski', -24.6, -21.8, -7.0, -5.4, 1.3, 1.7)
    for x in (-24.2, -22.2):
        boxr('belki', x - .25, x + .25, -6.8, -5.6, -.6, 1.3)
    light((-13.5, -9.5, 8.0), WARM, 40, 2.4)
    light((14.0, -9.5, 12.5), WARM, 36, 1.7)


def court_pt(a, r, z=0.0):
    """A point of the court's stands: a degrees along their arc, r studs from the middle of the room."""
    a = math.radians(a)
    return Vector((r * math.sin(a), r * math.cos(a) - 58.0, z))


def court_banner(am, w, r, top, low, folds):
    """The chief's banner: a folded cloth (its front only: rock behind it) w degrees to each side of am, his crown on it."""
    n = len(low) - 1
    X = lambda j: am - w + 2 * w * j / n
    Y = lambda j, z: r - folds * math.sin(j * 1.9 + z * .4)
    for m, u0, u1 in (('szkarlat', 0, .5), ('szkarlat', .5, .82), ('ochra', .82, 1)):
        b = bmesh.new()
        A, B = [[b.verts.new(court_pt(X(j), Y(j, z), z)) for j in range(n + 1) for z in [top + (low[j] - top) * u]] for u in (u0, u1)]
        for j in range(n):
            b.faces.new((B[j], B[j + 1], A[j + 1], A[j]))
        K.merge(b, m)
    g, v = w * .27, min(1.3, w * .27)  # wide banners: a wide crown, clear of the benches
    c = top - 6.0
    W = lambda x, h: [court_pt(am + math.degrees(x * g / 60), r - d, c + h * v) for d in (.3, .8)]
    hull('zloto', W(-2, 0) + W(2, 0) + W(2, 1) + W(-2, 1))
    for x, h in ((-1.45, 2.9), (0, 3.6), (1.45, 2.9)):
        hull('zloto', W(x - .55, .9) + W(x + .55, .9) + W(x * 1.12, h))


@model
def court_trio():
    """The colours of the stand on the right of the way in (R09): three banners, four bucklers on the railing, cushions."""
    for i, am in enumerate((-11.75, 0, 11.75)):
        top = 16.6 + (i == 1) * 1.6
        court_banner(am, 3.7 + (i == 1) * .5, 60.0, top, [top - 9.4 - v for v in ((0, 1.8, .4, 2.3, .6, 1.6), (.8, 2.4, 1.2, 3.0, 1.0, 2.2), (1.4, .2, 2.2, .5, 1.9, .3))[i]], .3)
        limb('ochra', court_pt(am - 4.6, 59.9, top), court_pt(am + 4.6, 59.9, top + .1), .3, .26, 5)
    for a, m in ((-14.6, 'szkarlat'), (-8.8, 'ochra'), (8.6, 'ochra'), (14.6, 'szkarlat')):
        buckler(court_pt(a, 49.4, 3.0), 1.5, (PI / 2, 0, -math.radians(a)), m)
    for a, k in ((6, 0), (12.6, 1), (1.4, 2)):
        blob('szkarlat', court_pt(a, 52.8 + 3.5 * k, 3.75 + 2.5 * k), (1.1, .8, .5), k + 3, 9)


@model
def court_wide():
    """The colours of the stand on the left (R09), under a low vault: one wide banner with one great crown behind the benches, the
    war drum on them."""
    court_banner(0, 8.6, 59.9, 16.9, [8.2, 6.6, 7.9, 5.9, 7.6, 6.2, 7.8, 6.4, 8.0], .4)
    limb('ochra', court_pt(-9.4, 59.8, 16.9), court_pt(9.4, 59.8, 17.1), .36, .32, 5)
    with place(court_pt(-11.4, 52.6, 1.5), rz=math.radians(11)):
        with place((0, -.4, 2.5), rx=-1.05):
            cyl('szkarlat', (0, 0, -1.4), 1.9, 2.6, 9, 2.4)
            cyl('ochra', (0, 0, 1.2), 2.5, .4, 9)
    for a in (8.8, 14.2):
        buckler(court_pt(a, 49.4, 3.0), 1.5, (PI / 2, 0, -math.radians(a)), 'szkarlat')


@model
def court_stand():
    """The court's stand (R09): three rows of benches on barrels in an arc round the room (its middle 58 studs in front), masts
    with lanterns behind them. 36 wide, 19 high. Its colours are models of their own on the same spot: court_trio, court_wide."""
    q, pt = random.Random(4), court_pt
    A = [-17.4 + 5.8 * i for i in range(7)]
    for k in range(3):
        r0, z = 50.6 + 3.5 * k, 1.5 + 2.5 * k
        for i in range(6):
            a0, a1 = A[i] + .06, A[i + 1] - .06
            e = q.uniform(-.15, .15)
            hull(('deski', 'deski_s', 'deski', 'deski_c')[(i + k) % 4], [pt(a, r, z + d + e * .4) for a in (a0, a1) for r in (r0 - .3 + e, r0 + 3.6) for d in (-.35, 0)])
            hull(('deski_c', 'beczka', 'deski_c')[(i * 2 + k) % 3], [pt(a, r, h) for a in (a0, a1) for r in (r0, r0 + .3) for h in (z - 3.4, z - .3)])
        for i in range(3):  # benches: a split log on two kegs
            a0, a1 = -16.4 + 11.2 * i, -16.4 + 11.2 * i + 9.8 + q.uniform(-.4, .4)
            hull('kolo' if (i + k) % 2 else 'deski', [pt(a, r0 + 2.2 + d, z + h) for a in (a0, a1) for d, h in ((-.8, 1.75), (.8, 1.8), (.5, 1.25), (-.5, 1.25))])
            for a in (a0 + 1.6, a1 - 1.6):
                box('beczka', pt(a, r0 + 2.2, z + .6), (1.3, 1.2, 1.4), (0, 0, -math.radians(a)))
    # railing in front: posts and one long pole, bucklers on it
    for i in range(7):
        if i != 3:
            p = pt(A[i], 50.0)
            limb('belki', p + Vector((0, 0, -2)), p + Vector((0, 0, 4.4 + q.uniform(-.2, .4))), .36, .28, 5)
    for a0, a1 in ((-17.8, -5.4), (5.4, 17.8)):
        for u in (0, .5):
            limb('belki', pt(a0 + (a1 - a0) * u, 49.9, 3.6), pt(a0 + (a1 - a0) * (u + .5), 49.9, 3.8), .3, .26, 5)
    # masts behind the last row
    M_ = (-17.6, -5.9, 5.9, 17.6)
    for i, a in enumerate(M_):
        p, h = pt(a, 60.8), (17.4, 19.4, 19.0, 17.0)[i]
        limb('belki', p + Vector((0, 0, -2)), p + Vector((q.uniform(-.3, .3), 0, h)), .62, .42, 5)
        w = pt(a, 58.9, 14.4)
        beam('belki', pt(a, 60.8, 15.8), pt(a, 58.5, 15.9), .3)
        lamp_(w - Vector((0, 0, .4)), 1.5, .9)
    light((0, -13, 9.5), WARM, 40, 2.6)


@model
def hide_rug():
    """Hides sewn into one mat before the throne: 24 x 15, .35 high, flat for walking and fighting on. Long side along x."""
    def hide(m, c, rx, ry, rot, z, seed, n=16):
        q = random.Random(seed)
        with place((c[0], c[1], z), rz=rot):
            b = bmesh.new()
            r = [1 + (.22 if i % 4 == 2 else -.10) + q.uniform(-.06, .06) for i in range(n)]  # four lobes = the legs
            up = [K.XF @ Vector((rx * r[i] * math.cos(2 * PI * i / n), ry * r[i] * math.sin(2 * PI * i / n), 0)) for i in range(n)]
            t, d = [b.verts.new(v) for v in up], [b.verts.new(v + (v - K.XF @ Vector((0, 0, 0))) * .03 - Vector((0, 0, .5))) for v in up]
            b.faces.new(t)
            for i in range(n):
                b.faces.new((t[i], d[i], d[(i + 1) % n], t[(i + 1) % n]))
            old, K.XF = K.XF, Matrix.Identity(4)
            K.merge(b, m)
            K.XF = old
    for k, (m, m2, c, rx, ry, rot) in enumerate((('skora_c', 'skora', (-7.2, .6), 5.6, 6.4, .15), ('worek', 'skora_c', (7.0, -.4), 5.8, 6.2, -.2),
                                                 ('skora', 'worek', (0, .2), 6.0, 7.4, .05))):
        z = .14 + .07 * k
        hide(m, c, rx, ry, rot, z, k + 3)
        hide(m2, c, rx * .42, ry * .66, rot, z + .035, k + 9, 10)


def fire_pot(c):
    x, y, z = c
    for k in range(3):
        a = 2 * PI * k / 3
        limb('metal', (x + 1.1 * math.cos(a), y + 1.1 * math.sin(a), z - 1), (x + .5 * math.cos(a), y + .5 * math.sin(a), z + 3.4), .14, .12, 4)
    cyl('metal', (x, y, z + 3.0), .7, 1.3, 8, 1.4)
    flame((x, y, z + 4.0), 1.2)
    flame((x + .4, y, z + 3.9), .8)


# ------------------------------------------------------------------------------------------------------------ room 5
@model
def web_wall():
    """A web from the floor by the wall to the vault, 34 wide, 27 high, leaning into the room over the player's head."""
    A = [(-17, 3.5, 5), (-15, 1.5, 14), (-13, -3, 23), (-6, -7.5, 27.5), (2, -8.5, 28), (10, -6.5, 27), (16.5, -1.5, 21), (17.5, 1.5, 13),
         (16, 3.5, 4), (9, 2, -1), (0, 1.5, -1.5), (-9, 2, -1)]
    web((1, .2, 14.5), A, 8, .1, .13, fill=.34)
    B = [(9, 2.5, 17), (14, -1, 24), (17, -4, 27.5), (21.5, -1, 24), (22, 2.5, 15), (18, 3, 9), (12, 3, 10)]
    web((16, .5, 18), B, 5, .08, .14, fill=.3)
    for k in range(6):  # loose threads
        x = -14 + 5.4 * k
        thread((x + rr.uniform(-1, 1), -4.6, rr.uniform(16, 21)), (x, -5, 27), .03, .05)


@model
def web_canopy():
    """Great web under the vault, 46 across (origin at its rim's height, sags 4.5), bundles caught in it."""
    n = 12
    A = [(23 * math.cos(2 * PI * i / n) * rr.uniform(.9, 1.08), 23 * math.sin(2 * PI * i / n) * rr.uniform(.9, 1.08), rr.uniform(0, 3.5)) for i in range(n)]
    web((0, 0, -4.5), A, 7, .13, .12, fill=.4)
    for x, y, s in ((6, -4, 1.0), (-8, 5, 1.2), (-4, -9, .8)):
        blob('jajo_b', (x, y, -4.4), (1.5 * s, 1.2 * s, 2.3 * s), int(x + 50), 12)
        limb('pajeczyna', (x, y, -2.6), (x, y, -.4), .08, .1, 3)


@model
def cocoons():
    """Three wrapped bundles on threads (origin on the ceiling, down to -15)."""
    for k, (x, y, L, s) in enumerate(((-3.6, 0, 8.6, 1.25), (1.2, -1.6, 6.4, .95), (4.4, 1.0, 9.6, 1.05))):
        for d in (-.25, .3):
            thread((x, y, -L + 3 * s), (x + d * 3, y, .6), .07, .09)
        blob('jajo_b', (x, y, -L), (1.5 * s, 1.35 * s, 3.3 * s), 20 + k, 16)
        for i in range(4):
            z = -L + (-1.8 + i * 1.2) * s
            q = 1.42 * s * math.sqrt(max(.1, 1 - ((z + L) / (3.4 * s)) ** 2))
            with place((x, y, z), rx=.25 * (-1) ** i, ry=.2):
                cyl('pajeczyna', (0, 0, -.12), q, .24, 9)


@model
def eggs():
    """Nest: a mound of webbed earth, a heap of egg sacs, some with light inside. 13 wide, 7 high."""
    rock('ziemia_c', (0, 1.6, -.6), (7.2, 5, 2.6), 6, 14)
    q = random.Random(12)
    pts = [(-3.6, -1.2, 2.0, 1.9, 1), (-.6, -1.8, 1.8, 1.6, 0), (2.2, -1.4, 2.2, 2.1, 1), (4.8, -.2, 1.7, 1.6, 0), (-5.4, .6, 1.4, 1.4, 0),
           (-1.6, .8, 4.2, 2.0, 0), (1.4, 1.2, 4.6, 1.8, 1), (0, -3.6, .7, 1.0, 1), (3.6, -3.0, .6, .9, 0), (-3.4, -3.6, .5, .8, 0)]
    for k, (x, y, z, r, lit) in enumerate(pts):
        blob('jajo_z' if lit else 'jajo', (x, y, z), (r, r, r * 1.2), 60 + k, 16)
    for k in range(9):
        a = PI * (1 + (k + .5) / 9)
        limb('pajeczyna', (q.uniform(-2, 2), .5, q.uniform(4.5, 6.4)), (8.4 * math.cos(a), 2.4 + 6.6 * math.sin(a), -.4), .09, .13, 3)
    thread((-1.6, 1.4, 6), (-5, 5, 13), .1, .14)
    thread((1.4, 1.6, 6.4), (6, 5, 13), .1, .14)
    light((0, -5.4, 4), PALE, 24, .5)


@model
def spider_moult():
    """The mother's cast-off shell, 30 across, clinging to the wall: grey, empty, webbed over."""
    with place((0, 1.5, 9.5), rx=.75):
        hull('wylinka', [(3.6 * math.cos(2 * PI * i / 9), 3.2 * math.sin(2 * PI * i / 9) - 2.4, z * k) for i in range(9) for z, k in ((1.5, 1), (-1.2, .8))] + [(0, -2.4, 2.6)])
        blob('wylinka', (0, 5.2, 1.6), (5.2, 6.0, 4.4), 7, 26)
        for k in range(4):
            blob('jajo_b', (0, 2.6 + k * 2.0, 5.2 - abs(k - 1.2) * .5), (1.5 - .2 * k, .7, .7), 70 + k, 9)
        for s in (-1, 1):  # fangs, eyes
            limb('belki', (s * 1.0, -5.0, .6), (s * 1.1, -6.6, -.6), .6, .4, 5)
            limb('belki', (s * 1.1, -6.6, -.6), (s * .5, -6.8, -2.6), .4, .05, 5)
            for x, z in ((.6, 1.7), (1.5, 1.4), (1.0, .9)):
                box('cien', (s * x, -5.3, z), (.5, .3, .45))
        for s in (-1, 1):
            for k in range(4):
                a = (-.75, -.2, .35, .95)[k]
                p0 = Vector((s * 3.0, -2.4 + a * 1.6, .6))
                p1 = Vector((s * (8.4 + (k in (1, 2)) * 1.0), -2.4 + a * 8, 5.0 + (k % 2) * .8))
                p2 = Vector((s * (13.0 + (k in (1, 2)) * 1.6), -2.4 + a * 13.5, .8))
                p3 = Vector((s * (14.6 + (k in (1, 2)) * 1.8), -2.4 + a * 16, -3.4))
                limb('wylinka', p0, p1, .75, .95, 6)
                limb('wylinka', p1, p2, .85, .5, 6)
                limb('belki', p2, p3, .5, .08, 5)
    light((-10, -13, 7), '#CFE0F0', 38, 1.4)  # from the side: the shell stands off the wall
    for a, b_ in (((-10, 3, 18), (-3, 0, 12)), ((10, 3, 18), (4, 0, 12)), ((0, 4, 21), (0, 1, 14)), ((-13, 2, 4), (-6, 0, 9)), ((13, 2, 4), (6, 0, 9))):
        thread(b_, a, .1, .18)
    for tri in (((-12, 3, 19), (-3, 0, 13), (0, 4, 22)), ((12, 3, 19), (3, 0, 13), (0, 4, 22))):
        sheet('plotno', tri)


@model
def spider_cart():
    """Overturned ore cart on a torn track, webbed to the ground; a miner's helmet with a lamp still glowing."""
    with place((0, 0, 0), rz=.2):
        track((-9, -1, 0), (-1.5, -.6, 0))
        with place((2.6, .4, 1.9), rx=1.75, rz=.35, ry=.1):
            with place((0, 0, -2)):
                minecart(False)
        beam('metal', (-1.6, .7, .3), (2.0, 2.2, 3.4), .22)
        beam('metal', (-1.6, -2.0, .3), (1.2, -4.4, .5), .22)
        for k, (x, y, s) in enumerate(((1.4, -3.4, 1.2), (3.6, -4.2, 1.4), (5.8, -3.2, 1.1), (3.2, -5.6, .8), (.2, -4.8, .7))):
            ore((x, y, .4), (s, s, s * .8), 400 + k, 2)
    A = [(-6, -4, 0), (-2.5, 3, 7.5), (3, 4.5, 8.5), (8.5, 3, 5), (9, -3.4, 0), (2.4, -6.8, 0)]
    web((2.4, -.4, 5.0), A, 5, .08, .1, fill=.4)
    with place((-3.6, -4.2, 0), rx=.3, rz=.4):
        cyl('rdza', (0, 0, .2), 1.0, .2, 9)
        blob('rdza', (0, 0, .5), (.8, .8, .75), 3, 14)
        cyl('ogien', (0, -.7, .8), .32, .3, 7, None, (PI / 2, 0, 0))
    light((-3.6, -5.6, 1.6), WARM, 20, 1.3)
    light((3.4, -5.6, 2.4), ORE, 18, 1.0) if False else None


@model
def bones():
    """Flat scatter for the floor: clean bones, a cracked helmet's rim, a few boards (under 0.5)."""
    q = random.Random(5)
    for k in range(9):
        a, d = q.uniform(0, 2 * PI), q.uniform(1, 6)
        p = Vector((d * math.cos(a), d * math.sin(a), .2))
        e = q.uniform(0, PI)
        v = Vector((math.cos(e), math.sin(e), 0)) * q.uniform(.7, 1.3)
        limb('kosc', p - v, p + v, .16, .14, 5)
        for s in (-1, 1):
            box('kosc', p + v * s, (.42, .36, .3), (0, 0, e))
    box('deski_s', (3, 2.4, .14), (5, 1.2, .22), (0, 0, .5))
    box('deski_c', (-3, -2, .14), (4.4, 1.1, .22), (0, 0, -.3))


# ----------------------------------------------------------------------------------------------------------- export
def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    v = list(PAL[name]) + [None] * 6
    hexc, rough, metal, emit, alpha = v[0], v[2] or .9, v[3] or 0, v[4] or 0, v[5] or 1
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Alpha'].default_value = alpha
    if alpha < 1:
        m.surface_render_method = 'BLENDED'
    if emit:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = emit
    return m


def main():
    only = sys.argv[1].split(',') if len(sys.argv) > 1 else list(MODELS)
    lp = os.path.join(HERE, 'lights.json')
    lights = json.load(open(lp)) if os.path.exists(lp) else {}
    wp = os.path.join(HERE, 'webs.json')
    webs = json.load(open(wp)) if os.path.exists(wp) else {}
    total = 0
    for name in only:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K.BM.clear(); K.LIGHTS.clear(); WEBS.clear()
        K.XF = Matrix.Identity(4)
        rr.seed(sum(map(ord, name)))
        MODELS[name]()
        for part in filter(None, FOLD.get(name, '').split(';')):
            to, src = part.split('<')
            for q in src.split():
                if q in K.BM:
                    me = bpy.data.meshes.new('f'); K.BM[q].to_mesh(me); K.BM.pop(q).free()
                    K.BM.setdefault(to, bmesh.new()).from_mesh(me)
        if WEBS:
            webs[name] = list(WEBS)
        pre, n, worst = f'cave_warren_{name}_01', 0, 0
        lo, hi = [1e9] * 3, [-1e9] * 3
        for col in sorted(K.BM):
            b = K.BM[col]
            bmesh.ops.triangulate(b, faces=b.faces)
            me = bpy.data.meshes.new('m')
            b.to_mesh(me); b.free()
            me.materials.append(material(col))
            node = f'{pre}_{col}__{PAL[col][1]}'
            if len(node) > 50:  # Import 3D cuts longer names; the game shows the webs as Fabric anyway (CaveModels.material)
                node = f'{pre}_{col}__Fabric'
            assert len(node) <= 50, node
            ob = bpy.data.objects.new(node, me)
            bpy.context.scene.collection.objects.link(ob)
            n += len(me.polygons); worst = max(worst, len(me.polygons))
            for v in me.vertices:
                for i in range(3):
                    lo[i], hi[i] = min(lo[i], v.co[i]), max(hi[i], v.co[i])
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, pre + '.glb'), export_format='GLB', export_yup=True)
        lights[name] = list(K.LIGHTS)
        total += n
        print(f'  {name:14s} {n:5d} tris, {len(K.BM):2d} meshes (largest {worst}), ' + ' '.join(f'{a:.0f}..{b:.0f}' for a, b in zip(lo, hi)), flush=True)
    json.dump(lights, open(lp, 'w'), indent=1)
    json.dump(webs, open(wp, 'w'))
    print('TOTAL', total)


main()
