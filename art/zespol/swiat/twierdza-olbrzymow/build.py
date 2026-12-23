"""Twierdza Lodowych Olbrzymow v01 (swiat.twierdza-olbrzymow): the frost giants' hold in Lodowe Szczyty (lvl 78-86).

Everything is built for beings five times a player's height. The landmark is a roofless longhall of rough megaliths
and whole pine trunks (walls 45-60 studs) with a gigantic open doorway under a mammoth's old skull; inside a hearth as
big as a room, a cauldron resting on stones in the embers and a stone throne with a fur and a stone axe leaning on
it. In front a wide trodden snow yard: a table and benches one walks under, tankards the size of barrels, snow-shoes
and clubs leaning on the hall. West of the yard a giant staircase (steps as high as a player) up to the ledge the
giants throw boulders from, with a snow ramp beside it for players; behind it a woodpile of whole trunks. Round it all
a ring of stacked boulders and blue ice, a crag with an icefall, harpy nests on the wall tops.

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up). Origin = the middle of the model at the snow's level; the way
in comes from -Y between the two gate stones. One object per element group (twierdza_<group>) with its own material
slots, object origin = bottom centre; the 1-stud marker cube `world_giants_hold_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--pct 50] [--scratch DIR]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = arg('--scratch', HERE)            # previews go elsewhere: no GLB is written there
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_giants_hold_01'
PREFIX = 'twierdza_'

PAL = {
    # the hall's megaliths (warm grey), the ring's boulders (cold slate), flagstones, runes
    'megalit': '#77757A', 'megalit2': '#8A8788', 'megalit3': '#605F68', 'skala': '#5F6673', 'skala2': '#757C89',
    'skala3': '#4A505E', 'plyta': '#6C6C74', 'plyta2': '#7B7A80', 'runa': '#33343E',
    # snow, ice
    'snieg': '#E4EAF1', 'snieg2': '#CBD6E4', 'udeptany': '#B4C0D2', 'slad': '#8496B4',
    'lod': '#BFE3F0', 'lod2': '#86BCD6', 'lod3': '#4F8DB4', 'lod_g': '#2C86C8',
    # whole pines, planks, rope, iron
    'kora': '#4A382C', 'kora2': '#5B4636', 'drewno': '#7A5638', 'drewno2': '#8F6843', 'sloj': '#B48A5C',
    'lina': '#A8946C', 'metal': '#2B2B30', 'metal2': '#45454E', 'igly': '#24442F', 'igly2': '#2F5640',
    # fur, bones, food
    'futro': '#4E3F36', 'futro2': '#6E5A4A', 'kosc': '#DCD0B4', 'kosc2': '#B8AA8C', 'oczodol': '#18161A',
    'chleb': '#B07A42', 'ser': '#D9A94E', 'piana': '#E9DEC4', 'zupa': '#8A5A2C', 'pioro': '#5B6A86', 'jajo': '#D8D9CF',
    # fire
    'wegiel': '#231D1B', 'zar': '#FF5A14', 'ogien': '#FF8A2C', 'ogien2': '#FFC25C',
}
EMIT = {'lod_g': 0.55, 'zar': 1.8, 'ogien': 1.5, 'ogien2': 1.7}
ROUGH = {'lod': 0.25, 'lod2': 0.25, 'lod3': 0.25, 'lod_g': 0.18, 'snieg': 0.8, 'metal': 0.5, 'metal2': 0.5, 'zupa': 0.3}
METAL = {'metal': 0.5, 'metal2': 0.5}
CTX = {'c_snow': '#DDE4EE', 'c_snow2': '#C9D3E0', 'c_road': '#A7AFBC',
       'c_far': '#46506E', 'c_far2': '#3A4462', 'c_farsnow': '#CCD6E6', 'c_man': '#3C4560', 'c_man2': '#B4481E',
       'c_gig': '#7C97B4', 'c_gig2': '#5B4636', 'c_gig3': '#D8E2EC', 'c_eye': '#9BEAFF', 'c_harp': '#5B6A86', 'c_harp2': '#B9C2D0'}
EMIT['c_eye'] = 3.0
ALLPAL = dict(PAL, **CTX)
LIGHTS = []
ICE = ('lod', 'lod2', 'lod3')
ROCK = ('skala', 'skala2', 'skala3')
MEG = ('megalit', 'megalit2', 'megalit3')
FIRE = (1.0, 0.50, 0.20)
BLUE = (0.35, 0.68, 1.0)


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: group -> material -> bmesh
BM = {}
G = 'misc'
XF = Matrix.Identity(4)


def merge(src, m):
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: b.verts.new(XF @ v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class scaled:
    def __init__(self, s):
        self.M = Matrix.Scale(s, 4)

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


class place:
    """with place(c, rz): build in local coordinates."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0):
        self.M = mtx(c, (rx, ry, rz))

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bmesh.new()
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])
    merge(b, m)


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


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


def beam(m, a, b_, t, w=None, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    pts = [(sx * w / 2, sy * t / 2, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def limb(m, a, b_, r1, r2, n=5):
    """Tapered round timber/branch from a (radius r1) to b (radius r2)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r1 * math.cos(an), r1 * math.sin(an), 0))
        if r2 > 0.001:
            pts.append((r2 * math.cos(an), r2 * math.sin(an), d.length))
    if r2 <= 0.001:
        pts.append((0, 0, d.length))
    hull(m, pts, M)


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0)):
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(a), r * math.sin(a), 0))
        if r2 > 0:
            pts.append((r2 * math.cos(a), r2 * math.sin(a), h))
    if r2 <= 0:
        pts.append((0, 0, h))
    hull(m, pts, mtx(c, rot))


def rock(m, c, s, seed, n=11, flat=0.0):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, 2 * math.pi)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.72, 1.0)
        pz = z * k
        if flat and pz < -flat:
            pz = -flat
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))))


def blob(m, c, s, seed, n=10, rot=(0, 0, 0)):
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        z = -1 + 2 * (i + 0.5) / n
        a = i * 2.4 + rr.uniform(-0.3, 0.3)
        rad = math.sqrt(max(0.0, 1 - z * z))
        pts.append((rad * math.cos(a) * s[0], rad * math.sin(a) * s[1], z * s[2]))
    hull(m, pts, mtx(c, rot))

def poly(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    b.faces.new(vs)
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: BMg.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        BMg.faces.new([mp[v] for v in f.verts])
    b.free()


def strip(m, A, B, closed=True, mats=None):
    """Quads between two point loops of equal length (A outer/upper, B inner/lower)."""
    n = len(A)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        mm = mats(i) if mats else m
        b = bmesh.new()
        vs = [b.verts.new(XF @ Vector(p)) for p in (A[i], A[j], B[j], B[i])]
        b.faces.new(vs)
        BMg = BM.setdefault(G, {}).setdefault(mm, bmesh.new())
        mp = {v: BMg.verts.new(v.co) for v in b.verts}
        BMg.faces.new([mp[v] for v in vs])
        b.free()


def star_tier(m, c, r, h, n, seed, droop=0.8, inner=0.62):
    """One storey of a fir: a shallow star-shaped cone with drooping boughs."""
    rr = random.Random(seed)
    x, y, z = c
    a0 = rr.uniform(0, 6)
    ring = []
    for i in range(2 * n):
        a = a0 + math.pi * i / n
        rad = r * (rr.uniform(0.9, 1.08) if i % 2 == 0 else inner)
        ring.append((x + rad * math.cos(a), y + rad * math.sin(a), z - (droop if i % 2 == 0 else 0.15 * droop)))
    apex, low = (x, y, z + h), (x, y, z + h * 0.12)
    for i in range(2 * n):
        j = (i + 1) % (2 * n)
        poly(m, [ring[i], ring[j], apex])
        poly(m, [ring[j], ring[i], low])


def bone(a, b_, r, m='kosc'):
    a, b_ = Vector(a), Vector(b_)
    limb(m, a, b_, r * 0.8, r * 0.7, 4)
    for p in (a, b_):
        rock(m, p, (r * 1.6, r * 1.5, r * 1.4), int(abs(p.x * 13 + p.y * 7)) + 3, 7)


def curve_bone(pts, r0, r1, m='kosc'):
    n = len(pts) - 1
    for i in range(n):
        limb(m, pts[i], pts[i + 1], r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n, 4)


def skull(c, s, yaw, horns=True):
    """An old, clean skull of a mountain ram."""
    with place(c, rz=yaw):
        hull('kosc', [(x * s, y * s, z * s) for x in (-0.55, 0.55) for y in (-0.35, 0.45) for z in (0, 0.85)] + [(0, 0.05 * s, 1.05 * s), (0, 0.6 * s, 0.5 * s)])
        hull('kosc', [(x * s, y * s, z * s) for x in (-0.28, 0.28) for y in (-0.35, -1.45) for z in (0.05, 0.5)])
        for sx in (-1, 1):
            box('oczodol', (sx * 0.4 * s, -0.36 * s, 0.55 * s), (0.28 * s, 0.12 * s, 0.26 * s), (0, 0, sx * 0.5))
            if horns:
                curve_bone([(sx * u * s, v * s, w * s) for u, v, w in ((0.35, 0.25, 0.85), (0.95, 0.7, 1.25), (1.4, 1.05, 0.85), (1.3, 0.7, 0.3), (1.05, 0.25, 0.35))], 0.26 * s, 0.07 * s, 'rog')


def group(name):
    global G
    G = name


def icicle(p, ln, r=0.3, m='lod', n=3, rot=0.3):
    hull(m, [(p[0] + r * math.cos(2 * math.pi * k / n + rot), p[1] + r * math.sin(2 * math.pi * k / n + rot), p[2])
             for k in range(n)] + [(p[0], p[1], p[2] - ln)])


def blade(m, p, d, L, w, t, flat=(0, 1, 0)):
    """A wind-cut blade of ice from p along d: broad at a third of its length, ending in a point; thin along `flat`."""
    p, d = Vector(p), Vector(d).normalized()
    f = Vector(flat)
    f = (f - d * f.dot(d)).normalized()
    s = d.cross(f)
    pts = [p + s * w * 0.7 - d * 1.5, p - s * w * 0.7 - d * 1.5, p + f * t - d, p - f * t - d, p + d * L * 0.35 + s * w,
           p + d * L * 0.3 - s * w * 0.8, p + d * L * 0.3 + f * t, p + d * L * 0.3 - f * t, p + d * L + s * w * 0.12]
    hull(m, pts)


def prism(m, q, z0, z1, taper=0.9, rr=None, jz=0.0, shift=(0, 0)):
    """A block over the polygon q (x, y points) from z0 to z1, its top narrower, uneven and shifted."""
    cx, cy = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
    pts = [(x, y, z0) for x, y in q]
    pts += [(cx + (x - cx) * taper + shift[0], cy + (y - cy) * taper + shift[1], z1 + (rr.uniform(-jz, jz) if rr else 0)) for x, y in q]
    hull(m, pts)


def ngon(cx, cy, rx, ry, n, rr, a0=0.0, j=0.14):
    return [(cx + rx * rr.uniform(1 - j, 1 + j) * math.cos(a0 + 2 * math.pi * i / n),
             cy + ry * rr.uniform(1 - j, 1 + j) * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def crag(x, y, rx, ry, h, seed, lean=(0, 0), layers=3, snow=True, z=-1.5, ms=ROCK):
    """An outcrop of slate in thick tilted layers, each a little off the one below, snow on its steps and top."""
    rr = random.Random(seed)
    n = 7
    a0 = rr.uniform(0, 1)
    z0 = z
    for k in range(layers):
        t = k / layers
        s = 1 - 0.5 * t
        last = k == layers - 1
        hh = (h - z) / layers * rr.uniform(0.9, 1.1)
        cx, cy = x + lean[0] * t + rr.uniform(-0.1, 0.1) * rx, y + lean[1] * t + rr.uniform(-0.1, 0.1) * ry
        q = ngon(cx, cy, rx * s, ry * s, n, rr, a0 + k * 0.35, 0.2)
        da = rr.uniform(0, 6.28)
        tp = 0.5 if last else 0.8
        sl = (0.20 if last else 0.10) * hh
        top = []
        for px, py in q:
            f = ((px - cx) / rx * math.cos(da) + (py - cy) / ry * math.sin(da)) / s
            top.append((cx + (px - cx) * tp + lean[0] * 0.3, cy + (py - cy) * tp + lean[1] * 0.3, z0 + hh + f * sl + rr.uniform(-0.05, 0.05) * hh))
        hull(ms[(k + seed) % 3], [(px, py, z0 - 0.5) for px, py in q] + [(cx + (px - cx) * 1.04, cy + (py - cy) * 1.04, z0 + hh * 0.45) for px, py in q[::2]] + top)
        z0 += hh
        if snow and (last or rr.random() < 0.45):
            c = Vector((sum(p[0] for p in top) / n, sum(p[1] for p in top) / n, 0))
            e = 1.12 if last else 1.02
            hull('snieg', [(c.x + (p[0] - c.x) * e, c.y + (p[1] - c.y) * e, p[2] - 0.55) for p in top] + [(c.x + (p[0] - c.x) * 0.62, c.y + (p[1] - c.y) * 0.62, p[2] + 0.8) for p in top])


def ribbon(m, pts, w, z=0.0, thick=1.4, lip=0.45, seed=0):
    """A walkable band of snow along pts (x, y, z), level across, its edges rounded over."""
    P = [Vector(p) for p in pts]
    fr = []
    for i in range(len(P)):
        d = P[min(len(P) - 1, i + 1)] - P[max(0, i - 1)]
        d.z = 0
        d.normalize()
        fr.append((P[i] + Vector((0, 0, z)), Vector((d.y, -d.x, 0))))
    for (p, n), (q, o) in zip(fr, fr[1:]):
        hull(m, [c + k * s * v + Vector((0, 0, dz)) for c, k in ((p, n), (q, o)) for s in (-1, 1) for v, dz in ((w, 0), (w + lip, -0.6), (w * 0.9, -thick))])
    return fr


def drift(x, y, L, W, h, rz, seed, m='snieg'):
    """A drift carved by the wind: a long gentle windward side, a sharp curling crest, a hollow lee."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz):
        n = 6
        prev = None
        for i in range(n + 1):
            t = -1 + 2 * i / n
            e = max(0.0, 1 - t * t) ** 0.7
            cy = 0.25 * W * (1 - 2.2 * t * t) + rr.uniform(-0.1, 0.1) * W
            sec = [(t * L, cy - W * (0.25 + 0.9 * e), -0.3), (t * L, cy - W * 0.4 * e, h * e * 0.62), (t * L, cy + 0.12 * W * e, h * e + 0.02), (t * L, cy + 0.05 * W * e, h * e * 0.72), (t * L, cy + 0.45 * W * e + 0.1, -0.3)]
            if prev:
                hull(m, prev[:3] + [prev[4]] + sec[:3] + [sec[4]])
                if 0 < i < n:
                    hull('snieg2', [prev[2], sec[2], (prev[2][0], prev[2][1] + 0.12 * W, prev[2][2] - 0.3), (sec[2][0], sec[2][1] + 0.12 * W, sec[2][2] - 0.3), prev[3], sec[3]])
            prev = sec


def pine(x, y, h, seed, bend=0.5, az=0.0, tiers=5):
    """A dwarf mountain pine bowed over by the snow: the trunk arches away from the wind, a pillow on every storey."""
    rr = random.Random(seed)
    pts = []
    n = 6
    p = Vector((x, y, -0.4))
    an = 0.12
    dirs = []
    for i in range(n + 1):
        pts.append(p.copy())
        d = Vector((math.sin(an) * math.cos(az), math.sin(an) * math.sin(az), math.cos(an)))
        dirs.append(an)
        p = p + d * h / n
        an += bend * (0.35 + 0.32 * i)
    for i in range(n):
        limb('kora', pts[i], pts[i + 1], h * 0.042 * (1 - i / n * 0.75), h * 0.042 * (1 - (i + 1) / n * 0.75), 5)
    for k in range(tiers):
        t = 0.24 + 0.72 * k / (tiers - 1)
        i = min(n - 1, int(t * n))
        c = pts[i].lerp(pts[i + 1], t * n - i)
        r = h * 0.27 * (1 - 0.68 * t) + 0.3
        tilt = dirs[i] * 0.75
        with place(tuple(c), rz=az, ry=tilt):
            star_tier('igly' if k % 2 else 'igly2', (0, 0, 0), r, h * 0.17, 6, seed * 11 + k, droop=r * 0.42)
            ring = []
            for j in range(9):
                a = 2 * math.pi * j / 9
                q = r * rr.uniform(0.66, 0.84)
                ring += [(q * math.cos(a), q * math.sin(a), h * 0.03 - r * 0.12), (q * 0.6 * math.cos(a), q * 0.6 * math.sin(a), h * 0.03 + r * 0.30)]
            hull('snieg' if k % 2 else 'snieg2', ring + [(0, 0, h * 0.185)])


# ---------------------------------------------------------------- building blocks of the giants
def mega(x, y, w, t, h, rz, seed, lean=(0, 0), z=-2.0, ms=MEG, snow=True, top=0.10):
    """A rough standing stone: w along its face, t deep, h tall; chamfered, uneven, slanted top, a cap of snow."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz, rx=lean[0], ry=lean[1]):
        pts, last = [], []
        sl = rr.uniform(-top, top) * w
        for k, (zz, q) in enumerate(((z, 1.04), (h * rr.uniform(0.25, 0.4), 1.0), (h * rr.uniform(0.7, 0.82), 0.95), (h, 0.80))):
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                for ax, ay in ((0.72, 1.0), (1.0, 0.66)):
                    px = sx * ax * w / 2 * q * rr.uniform(0.94, 1.03)
                    py = sy * ay * t / 2 * q * rr.uniform(0.92, 1.05)
                    zq = zz + (sl * sx if k == 3 else 0) + (rr.uniform(-0.03, 0.03) * h if k in (1, 2) else 0)
                    pts.append((px, py, zq))
                    if k == 3:
                        last.append((px, py, zq))
        hull(ms[seed % len(ms)], pts)
        if snow:
            hull('snieg' if seed % 4 else 'snieg2', [(p[0] * 1.07, p[1] * 1.09, p[2] - 0.5) for p in last] + [(p[0] * 0.7, p[1] * 0.66, p[2] + rr.uniform(0.8, 1.3)) for p in last])


def trunk(a, b, r1, r2, seed, m='kora', n=7, stubs=4, cut=True):
    """A whole pine trunk from a to b: bark in two lengths, sawn pale ends, stubs of boughs."""
    rr = random.Random(seed)
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = d.orthogonal().normalized()
    mid = a.lerp(b, 0.5) + side * rr.uniform(-0.2, 0.2) * r1
    rm = (r1 + r2) / 2
    limb(m, a, mid + d * 0.05, r1, rm, n)
    limb(m if seed % 2 else ('kora2' if m == 'kora' else 'kora'), mid, b, rm, r2, n)
    if cut:
        limb('sloj', a - d * 0.1, a + d * 0.2, r1 * 0.84, r1 * 0.84, n)
        limb('sloj', b - d * 0.2, b + d * 0.1, r2 * 0.84, r2 * 0.84, n)
    for k in range(stubs):
        t = rr.uniform(0.15, 0.9)
        p = a.lerp(b, t)
        q = Matrix.Rotation(rr.uniform(0, 6.28), 3, d) @ side
        r = r1 + (r2 - r1) * t
        limb('kora2', p + q * r * 0.6, p + q * (r + rr.uniform(0.8, 1.8)) + d * 0.5, r * 0.26, r * 0.13, 4)


def lash(c, r, d=(0, 0, 1), w=1.2, n=7, m='lina'):
    """A band of thick rope round a trunk at c."""
    c, d = Vector(c), Vector(d).normalized()
    limb(m, c - d * w / 2, c + d * w / 2, r, r, n)


def fire(c, r, h, seed, n=7, light=0, zl=None):
    """Embers with low flames: tongues of fire leaning together."""
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = 2 * math.pi * k / n + rr.uniform(-0.3, 0.3)
        q = r * (rr.uniform(0.45, 0.8) if k else 0)
        p = Vector((x + q * math.cos(a), y + q * math.sin(a), z))
        hh = h * (rr.uniform(0.5, 0.85) if k else 1.0)
        b = r * rr.uniform(0.26, 0.36)
        tip = p + Vector((-0.25 * q * math.cos(a) + rr.uniform(-0.1, 0.1) * h, -0.25 * q * math.sin(a), hh))
        m = 'ogien2' if k % 3 == 0 else 'ogien'
        ring = [(p.x + b * math.cos(j * 1.257), p.y + b * math.sin(j * 1.257), z + hh * 0.28) for j in range(5)]
        hull(m, ring + [tuple(p + Vector((0, 0, -0.3))), tuple(tip)])
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z + (zl if zl is not None else h)))), light, FIRE))


def tusk(pts, r, m='kosc'):
    """A mammoth's tusk along pts, thinning to a point, a darker socket end."""
    P = [Vector(p) for p in pts]
    n = len(P) - 1
    for i in range(n):
        a, b = r * (1 - (i / n) ** 1.6), r * (1 - ((i + 1) / n) ** 1.6)
        limb(m if i else 'kosc2', P[i], P[i + 1], a * 1.02, b if i < n - 1 else 0, 7)


def nest(c, r, seed, eggs=3):
    """A harpy's nest: a thick ring of broken boughs, dark lining, eggs and long feathers."""
    rr = random.Random(seed)
    x, y, z = c
    n = 10
    for k in range(n * 2):
        a = 2 * math.pi * k / n + rr.uniform(-0.1, 0.1)
        q = r * rr.uniform(0.8, 1.0)
        L = r * rr.uniform(0.55, 0.85)
        p = Vector((x + q * math.cos(a), y + q * math.sin(a), z + (0.35 if k < n else 1.05) + rr.uniform(-0.15, 0.2)))
        d = Vector((-math.sin(a), math.cos(a), rr.uniform(-0.18, 0.3))) + Vector((math.cos(a), math.sin(a), 0)) * rr.uniform(-0.1, 0.45)
        beam(('kora2', 'kora', 'drewno')[k % 3], p - d * L * 0.6, p + d * L * 0.6, 0.34, 0.42)
    cyl('kora', (x, y, z - 0.6), r * 0.7, 1.2, 9, r * 0.86)
    for k in range(eggs):
        a = 2.1 * k + 0.4
        blob('jajo', (x + 0.32 * r * math.cos(a), y + 0.32 * r * math.sin(a), z + 1.15), (0.7, 0.7, 0.95), seed + k, 10)
    for k in range(4):
        a = rr.uniform(0, 6.28)
        p = Vector((x + r * 0.9 * math.cos(a), y + r * 0.9 * math.sin(a), z + 0.9))
        blade('pioro', p, (math.cos(a), math.sin(a), rr.uniform(-0.6, 0.6)), rr.uniform(2.2, 3.4), 0.45, 0.08, (0, 0, 1))


def icerow(p, q, n, l0, l1, seed, r=0.42):
    rr = random.Random(seed)
    p, q = Vector(p), Vector(q)
    for k in range(n):
        c = p.lerp(q, (k + rr.uniform(0.2, 0.8)) / n)
        ln = rr.uniform(l0, l1) * (1.35 if k % 4 == 1 else 0.8)
        icicle(c, ln, r * (0.6 + 0.4 * ln / l1), ICE[k % 2], 4, rr.uniform(0, 1))


# ---------------------------------------------------------------- the longhall
HX, HY0, HY1 = 9.0, 5.0, 63.0            # the hall's axis, the front wall's and the back wall's middle lines
HW = 26.5                               # the side walls' middle lines from the axis
FLOOR = 0.3


def hall():
    rr = random.Random(41)
    # side walls: a megalith, a whole pine trunk, a megalith ... ; the heights rise to the back
    for s, nm in ((-1, 'sciana_z'), (1, 'sciana_w')):
        group(nm)
        x = HX + s * HW
        n = 6
        step = (HY1 - HY0 - 9) / n
        for i in range(n):
            y = HY0 + 4.5 + step * (i + 0.5)
            h = 45 + 9 * i / (n - 1) + rr.uniform(-2.0, 2.4)
            if (s, i) == (1, 2):
                h = 38
            mega(x + rr.uniform(-0.3, 0.3), y, step - 1.9, 6.0, h, math.pi / 2 + rr.uniform(-0.05, 0.05), 100 + i * 7 + (s > 0) * 3, (0, 0))
            ty = y + step / 2
            if i < n - 1:
                ht = h + rr.uniform(3, 7)
                trunk((x + s * 1.2, ty, -2), (x + s * 0.6, ty, ht), 2.15, 1.45, 140 + i + (s > 0) * 20, stubs=5)
                for zz in (13, 32):
                    lash((x + s * 1.0, ty, zz + rr.uniform(-1, 1)), 2.25, w=1.5)
                blob('snieg', (x + s * 0.6, ty, ht + 0.1), (1.7, 1.7, 0.7), 170 + i, 8)
            icerow((x - s * 2.6, y - step * 0.3, h - 1.2), (x - s * 2.6, y + step * 0.3, h - 1.2), 3, 2.5, 6.0, 180 + i + (s > 0) * 9, 0.5)
            icerow((x + s * 2.6, y - step * 0.3, h - 1.2), (x + s * 2.6, y + step * 0.3, h - 1.2), 4, 2.5, 8.0, 200 + i + (s > 0) * 9, 0.55)
            # wedge stones at the foot
            rock(ROCK[i % 3], (x + s * 4.0, y + rr.uniform(-2, 2), 0.6), (2.6, 3.4, 2.4), 220 + i + (s > 0) * 9, 11, flat=0.4)
    # the back wall
    group('sciana_tyl')
    xs = (-20.5, -10.5, 0, 10.5, 20.5)
    for i, dx in enumerate(xs):
        h = (52, 56, 60, 57, 51)[i]
        mega(HX + dx, HY1, 9.4, 6.4, h, rr.uniform(-0.03, 0.03), 260 + i * 2, (0, 0))
        if i < 4:
            tx = HX + (dx + xs[i + 1]) / 2
            trunk((tx, HY1 + 1.2, -2), (tx, HY1 + 0.6, h + 5), 2.1, 1.4, 280 + i, stubs=5)
            lash((tx, HY1 + 1.1, 30 + i), 2.2, w=1.5)
            blob('snieg', (tx, HY1 + 0.6, h + 5.1), (1.7, 1.7, 0.7), 290 + i, 8)
        icerow((HX + dx - 3, HY1 - 2.9, h - 1.2), (HX + dx + 3, HY1 - 2.9, h - 1.2), 4, 2.5, 7.0, 300 + i, 0.55)
    # blue ice that has grown through the walls
    group('lod_scian')
    for k, (x, y, z, L, w) in enumerate(((HX + HW + 3.0, 24.5, 34, 33, 4.6), (HX + HW + 4.4, 28.0, 27, 26, 3.4), (HX + HW + 3.6, 20.5, 24, 23, 3.0),
                                         (HX + HW + 4.6, 33, 18, 17, 3.0), (HX - HW - 3.0, 39, 38, 37, 4.0), (HX - HW - 4.0, 43, 26, 25, 3.2),
                                         (HX - 5.4, HY1 + 3.4, 40, 39, 4.0), (HX + 15.6, HY1 + 3.4, 36, 35, 4.2))):
        blade(ICE[k % 3], (x, y, z), (0, 0, -1), L, w, 1.4, (1, 0, 0) if k < 6 else (0, 1, 0))
    # the front: corner stones and jambs, the lintel
    group('front')
    mega(HX - HW + 1.5, HY0, 9.5, 8.0, 50, 0.04, 320, (0, 0))
    mega(HX + HW - 1.5, HY0, 9.5, 8.0, 47, -0.04, 322, (0, 0))
    for s in (-1, 1):
        mega(HX + s * 17.2, HY0 - 0.6, 8.0, 9.0, 47.5, s * 0.03, 326 + (s > 0) * 3, (0, 0), snow=False, top=0.02)
    q = [(HX - 23.5, -4.6), (HX + 23.0, -4.4), (HX + 23.8, 3.9), (HX - 22.8, 4.2)]
    hull('megalit2', [(x, HY0 + y, z) for x, y in q for z in (47.2, 53.5)] + [(HX + (x - HX) * 0.93, HY0 + y * 0.72, 56.5 + (0.8 if x > HX else -0.6)) for x, y in q] +
         [(HX - 3, HY0 - 5.2, 48.5), (HX - 3, HY0 + 5.0, 48.5)])
    hull('snieg', [(HX + (x - HX) * 0.97, HY0 + y * 0.84, 56.0) for x, y in q] + [(HX + (x - HX) * 0.8, HY0 + y * 0.5, 58.2) for x, y in q])
    icerow((HX - 12.5, HY0 - 3.4, 47.6), (HX + 12.5, HY0 - 3.4, 47.6), 13, 2.5, 8.5, 330, 0.62)
    icerow((HX - 12.5, HY0 + 3.0, 47.6), (HX + 12.5, HY0 + 3.0, 47.6), 8, 2.0, 6.0, 331, 0.5)
    icerow((HX - 23, HY0 - 4.6, 50), (HX - 13, HY0 - 4.6, 50), 5, 2.0, 5.0, 332, 0.5)
    icerow((HX + 13, HY0 - 4.6, 50), (HX + 22, HY0 - 4.6, 50), 5, 2.0, 5.0, 333, 0.5)
    # a row of giants' marks on the jambs: chevrons and dots cut into the stone (invented)
    for s in (-1, 1):
        for k in range(4):
            z = 14 + k * 7.0
            cx = HX + s * 17.2
            beam('runa', (cx - 1.9, HY0 - 4.95, z), (cx, HY0 - 5.1, z + 2.2), 0.5, 0.75)
            beam('runa', (cx + 1.9, HY0 - 4.95, z), (cx, HY0 - 5.1, z + 2.2), 0.5, 0.75)
    # the old skull of a mammoth over the doorway, its tusks framing it
    group('czaszka')
    with place((HX, HY0 - 6.6, 47.0), rx=0.12):
        # a high two-domed crown, a long face down to the tusks' sockets, the great nose hollow between small eyes
        for s in (-1, 1):
            blob('kosc', (s * 3.0, 1.0, 14.6), (4.0, 4.0, 4.4), 335 + s, 16)
        hull('kosc', [(s * x, y, z) for s in (-1, 1) for x, y, z in ((6.6, -0.6, 11.0), (6.4, 3.0, 11.0), (5.4, -2.0, 14.0), (7.4, -1.0, 7.6), (6.8, 3.0, 6.4), (4.4, -3.0, 6.0), (4.2, -3.2, 10.6), (2.0, -2.4, 16.0))])
        hull('kosc', [(s * x, y, z) for s in (-1, 1) for x, y, z in ((4.4, -3.4, 8.0), (4.2, 1.0, 8.0), (3.6, -4.6, 0.0), (3.8, 0.5, 0.0), (4.4, -5.0, -4.6), (4.4, -1.0, -4.6), (1.2, -4.6, -3.0))])
        hull('oczodol', [(x, y, z) for x, z in ((-2.5, 9.6), (2.5, 9.6), (-3.0, 8.0), (3.0, 8.0), (-1.1, 5.2), (1.1, 5.2)) for y in (-4.25, -2.0)])
        hull('kosc2', [(x, y, z) for x, z in ((-0.5, 9.8), (0.5, 9.8), (-0.35, 7.4), (0.35, 7.4)) for y in (-4.6, -2.0)])
        for s in (-1, 1):
            hull('oczodol', [(s * x, y, z) for x, y, z in ((5.0, -3.0, 5.0), (6.6, -2.0, 5.4), (6.6, -2.0, 7.2), (5.0, -3.3, 7.0), (5.6, -0.5, 6.0))])
            hull('kosc2', [(s * x, y, z) for x, y, z in ((4.4, -3.9, 7.2), (7.6, -2.2, 7.6), (7.6, -1.0, 8.6), (4.4, -2.6, 8.8), (7.6, -2.0, 8.4), (4.4, -3.8, 8.4))])
            limb('kosc2', (s * 2.9, -2.6, 0.6), (s * 3.9, -3.8, -6.2), 1.9, 2.15, 8)
            tusk([(s * 3.8, -3.6, -5.0), (s * 6.6, -6.0, -11.5), (s * 11.4, -8.6, -15.6), (s * 17.0, -10.4, -15.2), (s * 21.4, -11.0, -10.4), (s * 23.0, -10.6, -4.0), (s * 21.8, -9.8, 1.6)], 1.85)
        rock('snieg', (0, 1.0, 18.2), (5.6, 3.0, 1.2), 340, 12, flat=0.2)
    # two great tusks planted at the jambs' feet, bowing over the way in
    group('kly')
    for s in (-1, 1):
        x = HX + s * 14.8
        tusk([(x, -2.6, -1.5), (x - s * 0.6, -5.8, 5), (x + s * 0.4, -8.2, 11.5), (x + s * 3.4, -9.4, 17.5), (x + s * 7.6, -9.6, 21.5)], 1.75)
        for k in range(4):
            a = k * 1.6 + 0.3
            rock(ROCK[k % 3], (x + 2.6 * math.cos(a), -2.8 + 2.4 * math.sin(a), 0.4), (2.0, 1.8, 1.7), 350 + k + (s > 0) * 5, 10, flat=0.4)
        lash((x - s * 0.35, -4.3, 2.0), 1.95, (-s * 0.1, -0.5, 1), 1.8)
    # the floor of giant flags
    group('posadzka')
    ys = [HY0 - 3.5, 13, 23, 33, 43, 52, HY1 - 3]
    for j in range(len(ys) - 1):
        cuts = [HX - 23.2] + sorted(HX + c + rr.uniform(-2, 2) for c in (-12, 0, 12)) + [HX + 23.2]
        if j == 0:
            cuts = [HX - 13] + [HX + rr.uniform(-2, 2)] + [HX + 13]
        for i in range(len(cuts) - 1):
            a, b = cuts[i] + 0.25, cuts[i + 1] - 0.25
            c, d = ys[j] + 0.25, ys[j + 1] - 0.25
            z = FLOOR - rr.uniform(0, 0.08)
            hull('plyta' if (i + j) % 2 else 'plyta2', [(x, y, -0.6) for x in (a, b) for y in (c, d)] +
                 [(a + 0.5, c, z), (b - 0.3, c, z), (a, c + 0.4, z), (b, c + 0.5, z), (a, d - 0.5, z), (b, d - 0.3, z), (a + 0.4, d, z), (b - 0.6, d, z)])
    for i, (x, y, a, b) in enumerate(((HX - 20, 20, 4.5, 7), (HX + 20, 46, 4.5, 8), (HX - 19, 54, 5, 5.5), (HX + 20, 14, 3.6, 4.5))):
        rock('snieg', (x, y, 0), (a, b, 2.4), 360 + i, 13, flat=0.1)


def hearth():
    group('palenisko')
    cx, cy = HX, 26.0
    rr = random.Random(51)
    n = 13
    for k in range(n):
        a = 2 * math.pi * k / n
        s = rr.uniform(2.3, 2.9)
        rock(MEG[k % 3], (cx + 10.0 * math.cos(a), cy + 10.0 * math.sin(a), 1.2), (s, s * 0.95, s * 0.95), 400 + k, 12, flat=0.5)
    cyl('wegiel', (cx, cy, 0), 9.0, 1.1, 14, 7.8)
    for k in range(20):
        a, q = rr.uniform(0, 6.28), rr.uniform(1.5, 7.4)
        rock('zar' if k % 3 else 'wegiel', (cx + q * math.cos(a), cy + q * math.sin(a), 1.2), (rr.uniform(0.9, 1.7), rr.uniform(0.8, 1.4), rr.uniform(0.6, 1.1)), 420 + k, 8)
    for k in range(5):
        a = 0.5 + k * 1.26
        c, s = math.cos(a), math.sin(a)
        if k in (2, 3):
            continue
        limb('wegiel', (cx + 8.2 * c, cy + 8.2 * s, 2.6), (cx + 0.8 * c, cy + 0.8 * s, 2.4 + k * 0.3), 1.2, 0.95, 7)
    fire((cx + 3.2, cy - 1.2, 1.4), 4.6, 9.5, 440, 8, light=7000, zl=8)
    fire((cx - 5.4, cy - 4.6, 1.3), 1.9, 3.6, 441, 4)
    fire((cx - 2.4, cy + 6.2, 1.3), 1.9, 4.0, 442, 4)
    LIGHTS.append(((cx + 3, cy + 6, 25), 6000, FIRE))
    # the cauldron on its three stones in the embers
    group('kociol')
    kx, ky = cx - 4.6, cy + 1.4
    for k in range(3):
        a = 0.6 + k * 2.09
        rock('megalit3', (kx + 3.0 * math.cos(a), ky + 3.0 * math.sin(a), 1.6), (1.5, 1.4, 1.9), 450 + k, 11, flat=0.7)
    prof = [(3.0, 2.6), (3.7, 4.3), (5.6, 5.1), (8.0, 4.9), (9.6, 4.3)]
    N = 12
    rg = [[(kx + r * math.cos(2 * math.pi * i / N), ky + r * math.sin(2 * math.pi * i / N), z) for i in range(N)] for z, r in prof]
    for a, b in zip(rg, rg[1:]):
        strip('metal', b, a)
    poly('metal', list(reversed(rg[0])))
    rim = [[(kx + r * math.cos(2 * math.pi * i / N), ky + r * math.sin(2 * math.pi * i / N), z) for i in range(N)] for r, z in ((4.3, 9.4), (4.95, 9.5), (4.95, 10.3), (4.0, 10.3), (4.0, 8.8))]
    for a, b in zip(rim, rim[1:]):
        strip('metal2', b, a)
    poly('zupa', rim[-1])
    for k in range(5):
        rock('ser' if k % 2 else 'chleb', (kx + 2.4 * math.cos(k * 1.3), ky + 2.4 * math.sin(k * 1.3), 8.9), (0.8, 0.7, 0.5), 460 + k, 8)
    for s in (-1, 1):       # two ears of the rim
        for d in (-1, 1):
            beam('metal2', (kx + s * 4.8, ky + d * 1.2, 9.4), (kx + s * 6.2, ky + d * 0.9, 8.6), 0.5)
        beam('metal2', (kx + s * 6.2, ky - 1.0, 8.6), (kx + s * 6.2, ky + 1.0, 8.6), 0.55)
    limb('drewno', (kx + 0.4, ky + 1.0, 8.6), (kx - 4.6, ky + 5.4, 18.5), 0.42, 0.34, 6)      # a ladle


def rune(cx, y, z, k, s=1.0, m='runa'):
    """One invented giants' mark: chevrons, peaks and dots cut into a slab's face (looks to -Y)."""
    S = ((((-1.2, -0.5, 0, 0.9), (0, 0.9, 1.2, -0.5)), ((0, -1.0),)), (((-1.2, 0.9, 0, -0.5), (0, -0.5, 1.2, 0.9)), ((0, 1.0),)),
         (((-1.3, -0.7, -0.6, 0.6), (-0.6, 0.6, 0, -0.7), (0, -0.7, 0.6, 0.6), (0.6, 0.6, 1.3, -0.7)), ()), ((), ((-1.1, -0.3), (0, 0.5), (1.1, -0.3))))[k % 4]
    for x0, z0, x1, z1 in S[0]:
        beam(m, (cx + x0 * s, y, z + z0 * s), (cx + x1 * s, y, z + z1 * s), 0.34, 0.42 * s)
    for x, zz in S[1]:
        cyl(m, (cx + x * s, y + 0.17, z + zz * s), 0.42 * s, 0.34, 6, rot=(math.pi / 2, 0, 0))


def throne():
    group('tron')
    cy = 52.0
    # (the seat is 15 studs up) a dais with a worn step for giants, a drift one can walk up
    hull('megalit3', [(HX + sx * a, cy + b, z) for sx in (-1, 1) for a, b, z in ((13, -10.5, -0.5), (13, 7, -0.5), (12.4, -9.9, 3.0), (12.4, 7, 3.0))])
    with place((HX, 0, 0)):
        # seat of one block, the back a tall stone, arms of two boulders
        hull('megalit2', [(sx * a, cy + b, z) for sx in (-1, 1) for a, b, z in ((7.4, -6.6, 2.8), (7.6, 5, 2.8), (7.2, -6.2, 12.2), (7.4, 5, 12.4), (6.6, -6.7, 11.0))])
        hull('megalit', [(sx * a, cy + b, z) for sx in (-1, 1) for a, b, z in ((11.4, 3.0, 2.8), (11.2, 8.4, 2.8), (11.6, 3.6, 25), (11.0, 8.4, 25.6))])
        hull('megalit2', [(sx * a, cy + b, z) for sx in (-1, 1) for a, b, z in ((8.4, 2.6, 20), (8.2, 8.6, 20), (8.2, 3.2, 37), (7.6, 8.4, 37), (5.0, 4.0, 42), (4.8, 7.8, 42))] + [(1.4, cy + 4.6, 44.5), (1.4, cy + 7.4, 44.5), (-1.6, cy + 4.6, 43.4)])
        for sx in (-1, 1):
            rock('snieg', (sx * 10.0, cy + 5.6, 25.3), (2.0, 2.8, 0.9), 484 + sx, 10, flat=0.2)
        hull('snieg', [(sx * a, cy + b, z) for sx in (-1, 1) for a, b, z in ((5.1, 3.9, 41.6), (5.0, 8.0, 41.6))] + [(1.5, cy + 4.4, 45.0), (1.5, cy + 7.6, 45.0), (-1.7, cy + 4.4, 44.0), (-1.7, cy + 7.6, 44.0)])
        for s in (-1, 1):
            hull('megalit3', [(s * a, cy + b, z) for a, b, z in ((6.6, -7.4, 2.8), (10.4, -7.0, 2.8), (6.6, 4, 2.8), (10.6, 4, 2.8), (6.8, -7.2, 17.4), (10.0, -6.8, 17.0), (6.8, 4, 18.6), (10.2, 4, 18.2), (8.4, -7.9, 10))])
            # tusks rising from the arms' backs
            tusk([(s * 11.6, cy + 4.0, 17), (s * 14.6, cy + 2.6, 25), (s * 15.4, cy + 1.0, 33), (s * 13.4, cy - 0.6, 40), (s * 10.2, cy - 1.4, 44)], 1.4)
        for k in range(4):
            rune(0.0, cy + 2.42 + 0.14 * k, 25.0 + 4.2 * k, (2, 0, 3, 1)[k], 1.7)
        # the fur: over the seat, down the front, over an arm
        hull('futro', [(x, cy + y, z) for x in (-6.2, 6.0) for y, z in ((-6.9, 12.0), (3.4, 12.4), (-6.4, 13.4), (3.4, 13.6))])
        hull('futro', [(x, cy + y, z) for x, z in ((-6.0, 13.0), (6.0, 13.0), (-5.0, 7.4), (4.6, 6.8), (-0.6, 5.6)) for y in (-7.8, -6.5)])
        hull('futro2', [(x, cy + y, z) for x, z in ((-3.4, 13.5), (3.2, 13.5), (-2.6, 8.4), (2.2, 8.0), (-0.2, 7.0)) for y in (-8.15, -6.9)])
        hull('futro2', [(x, cy + y, z) for x in (-3.6, 3.4) for y, z in ((-7.4, 13.2), (3.0, 13.6), (-6.4, 14.0), (3.0, 14.1))])
        hull('futro2', [(x, cy + y, z) for x, z in ((6.3, 18.0), (10.9, 17.6), (10.9, 11.4), (10.2, 10.0)) for y in (-5.6, 1.8)] + [(6.6, cy - 2, 18.9), (10.2, cy - 2, 18.7)])
        for k in range(11):      # shaggy ends in two rows, and along the arm
            x = -6.0 + k * 1.2
            limb('futro' if k % 2 else 'futro2', (x, cy - 7.3, 9.0), (x * 1.06, cy - 7.9, 4.2 + (k * 7 % 3) * 0.9), 0.95, 0.0, 4)
            if k % 2:
                limb('futro2', (x * 0.8, cy - 7.9, 12.6), (x * 0.86, cy - 8.5, 8.8 + (k % 3) * 0.6), 0.9, 0.0, 4)
        for k in range(6):
            limb('futro' if k % 2 else 'futro2', (10.9, cy - 5.0 + 1.25 * k, 12.6), (11.3, cy - 5.1 + 1.3 * k, 7.4 + (k * 5 % 3) * 0.9), 0.85, 0.0, 4)
        rock('snieg', (-9.6, cy - 12.0, 0), (5.4, 7.4, 3.3), 480, 13, flat=0.08)
    # the giant's stone axe, its head on the floor side of the throne, the haft against the back's shoulder
    group('topor')
    a, b = Vector((HX + 19.0, cy - 11.0, 0.6)), Vector((HX + 13.0, cy + 1.6, 37.0))
    d = (b - a).normalized()
    limb('drewno', a, a.lerp(b, 0.5), 1.0, 0.95, 8)
    limb('drewno2', a.lerp(b, 0.5), b, 0.95, 0.85, 8)
    limb('metal2', a - d * 0.4, a + d * 1.2, 1.2, 1.2, 8)
    for t in (0.16, 0.24, 0.32, 0.40):
        lash(a.lerp(b, t), 1.14, d, 0.8, 8)
    c = a.lerp(b, 0.84)
    out = (Vector((1, -0.35, 0)) - d * Vector((1, -0.35, 0)).dot(d)).normalized()      # the blade's side
    f = d.cross(out)
    hull('megalit3', [c + out * u + d * v + f * w for u, v, w in ((-3.2, -2.0, 1.3), (-3.2, 2.0, 1.3), (-3.2, -2.0, -1.3), (-3.2, 2.0, -1.3), (1.5, -2.7, 1.7), (1.5, 2.8, 1.7), (1.5, -2.7, -1.7), (1.5, 2.8, -1.7),
                                                                (7.4, -6.6, 0.25), (8.8, -2.6, 0.2), (9.0, 2.2, 0.2), (7.8, 6.0, 0.25), (7.4, -6.6, -0.25), (8.8, -2.6, -0.2), (9.0, 2.2, -0.2), (7.8, 6.0, -0.25))])
    hull('skala2', [c + out * u + d * v + f * w for u, v in ((6.3, -5.6), (7.9, -2.4), (8.1, 2.0), (6.8, 5.2), (9.1, -2.7), (9.3, 2.2), (7.6, -7.0), (8.1, 6.3)) for w in (0.55 if u < 8.2 and u != 7.6 else 0.05, -0.55 if u < 8.2 and u != 7.6 else -0.05)])
    for v in (-1.5, 0.0, 1.5):
        hull('lina', [c + out * u + d * (v + e) + f * w for u in (-1.3, 1.1) for e in (-0.42, 0.42) for w in (-1.95, 1.95)])


# ---------------------------------------------------------------- household things of giants
def tankard(c, s, seed, rot=(0, 0, 0), foam=True):
    M = place(c, rz=rot[2], rx=rot[0], ry=rot[1])
    with M:
        n = 10
        for k in range(n):       # staves
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n - 0.05
            hull('drewno' if k % 2 else 'drewno2', [(r * s * math.cos(a), r * s * math.sin(a), z * s) for a in (a0, a1) for r, z in ((1.75, 0), (1.45, 4.2), (1.15, 0), (1.15, 4.2))])
        for z, r in ((0.7, 1.78), (3.3, 1.6)):
            cyl('metal2', (0, 0, z * s), r * s, 0.45 * s, n, None)
        if foam:
            cyl('piana', (0, 0, 3.4 * s), 1.2 * s, 0.75 * s, 9, 1.0 * s)
            rock('piana', (0.5 * s, 0.3 * s, 4.25 * s), (0.7 * s, 0.6 * s, 0.35 * s), seed, 9)
        else:
            cyl('oczodol', (0, 0, 4.0 * s), 1.16 * s, 0.22 * s, 9)
        for a, b in (((1.5, 0.9), (2.7, 1.2)), ((2.7, 1.1), (2.7, 3.1)), ((2.7, 3.0), (1.4, 3.4))):
            beam('drewno', (a[0] * s, 0, a[1] * s), (b[0] * s, 0, b[1] * s), 0.42 * s, 0.6 * s)


TX, TY, TL = 44.0, -24.0, 36.0


def table():
    group('stol')
    rr = random.Random(61)
    for i in range(4):
        x = TX - 5.1 + i * 3.4
        e = rr.uniform(-0.9, 0.9)
        hull('drewno' if i % 2 else 'drewno2', [(x + sx * 1.63, TY + sy * TL / 2 + e, z) for sx in (-1, 1) for sy in (-1, 1) for z in (13.6, 15.2)] + [(x + sx * 1.35, TY + sy * TL / 2 + e, 13.0) for sx in (-1, 1) for sy in (-1, 1)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            trunk((TX + sx * 5.4, TY + sy * 14.0, -1), (TX + sx * 4.4, TY + sy * 13.2, 13.4), 1.75, 1.45, 500 + sx * 2 + sy, stubs=2, cut=False)
    for sy in (-1, 1):
        trunk((TX - 6.8, TY + sy * 13.2, 12.2), (TX + 6.8, TY + sy * 13.2, 12.2), 1.05, 0.95, 510 + sy, stubs=0)
    hull('snieg', [(TX + x, TY + y, z) for x, y in ((-6.0, 11), (0.5, 9.5), (-6.2, 17.4), (3.4, 17.2)) for z in (15.1,)] + [(TX - 4.4, TY + 13, 16.2), (TX - 1, TY + 15.5, 16.0)])
    icerow((TX - 6.7, TY - 15, 13.4), (TX - 6.7, TY + 15, 13.4), 9, 0.8, 2.2, 520, 0.3)
    group('lawy')
    for s in (-1, 1):
        x = TX + s * 11.0
        for dy in (-10, 10):
            mega(x, TY + dy, 4.6, 3.4, 5.2, 0.1 * s, 530 + s + dy, z=-1, snow=False, top=0.0)
        a, b = Vector((x, TY - 15.5, 5.0)), Vector((x, TY + 15.5, 5.0))
        n = 8
        pts = []
        for p, r in ((a, 2.7), (b, 2.5)):       # a split trunk, its flat side up
            pts += [p + Vector((r * math.cos(math.pi + math.pi * k / n), 0, r + 0.3 + r * math.sin(math.pi + math.pi * k / n))) for k in range(n + 1)]
        hull('kora' if s > 0 else 'kora2', pts)
        boxr('sloj', x - 2.35, x + 2.35, TY - 15.6, TY + 15.6, 7.6, 7.95)
        hull('snieg', [(x + u, TY + v, 7.9) for u, v in ((-2.3, 6), (2.2, 8), (-2.3, 15), (2.3, 15.4))] + [(x - 0.8, TY + 9, 8.7), (x + 0.7, TY + 13.5, 8.8)])
    group('kufle')
    tankard((TX - 3.2, TY - 12.0, 15.2), 1.05, 541, (0, 0, 2.6))
    tankard((TX + 3.4, TY - 5.4, 15.2), 1.0, 542, (0, 0, 0.4))
    tankard((TX - 3.0, TY + 4.4, 15.2), 1.05, 543, (0, 0, 3.4))
    tankard((TX - 17.8, TY - 13.0, 1.75), 1.0, 544, (0, math.pi / 2, 2.4), foam=False)     # one on the ground, rolled off
    rock('snieg', (TX - 19.0, TY - 11.0, -0.1), (3.2, 2.6, 0.9), 545, 11, flat=0.1)
    cyl('ser', (TX + 2.6, TY - 13.0, 15.2), 2.5, 1.9, 12, 2.4)
    cyl('drewno', (TX - 0.6, TY - 1.6, 15.2), 0.1, 0.1, 5)
    hull('chleb', [(TX - 1.8 + 2.9 * math.cos(a) * k, TY - 3.8 + 1.7 * math.sin(a) * k, z) for a in [i * 0.785 for i in range(8)] for k, z in ((0.9, 15.2), (1.0, 16.2), (0.55, 17.4))])
    cyl('megalit2', (TX + 3.0, TY + 4.6, 15.2), 1.7, 1.5, 10, 2.5)
    cyl('zupa', (TX + 3.0, TY + 4.6, 16.45), 2.1, 0.3, 10)
    limb('drewno2', (TX + 3.4, TY + 5.0, 16.4), (TX + 5.6, TY + 8.2, 18.6), 0.3, 0.24, 5)


def woodpile():
    group('stos')
    rr = random.Random(71)
    x0, y0, y1, r = -47.0, 31.0, 60.0, 2.75
    k = 0
    for row, n in enumerate((4, 3, 2)):
        for i in range(n):
            x = x0 + (i - (n - 1) / 2) * 5.6 + rr.uniform(-0.1, 0.1)
            z = r + row * 4.75
            e = rr.uniform(-1.6, 1.2)
            trunk((x, y0 + e, z), (x, y1 + e, z), r * rr.uniform(0.94, 1.02), r * 0.84, 600 + k, stubs=3, m='kora' if k % 2 else 'kora2', n=9)
            k += 1
    for s in (-1, 1):       # chocks
        rock('skala', (x0 + s * 12.2, y0 + 5, 1.2), (2.0, 2.4, 2.2), 620 + s, 11, flat=0.5)
        rock('skala2', (x0 + s * 12.0, y1 - 6, 1.2), (2.0, 2.4, 2.2), 624 + s, 11, flat=0.5)
    for i, (x, z) in enumerate(((x0 - 2.8, 14.9), (x0 + 2.8, 14.9), (x0 + 5.6, 10.0), (x0 - 5.6, 10.0))):
        rock('snieg', (x, (y0 + y1) / 2 + rr.uniform(-2, 2), z), (2.3, 13.0, 1.0), 630 + i, 13, flat=0.2)


def snowshoe(c, yaw, tilt, L, W, seed):
    """A giant's snow-shoe: a bent frame, slanting webbing, a tail; it stands on its tail, leaning back."""
    with place(c, rz=yaw, rx=tilt):
        N = 12
        pr = []
        for i in range(N):
            a = 2 * math.pi * i / N
            z = L * (0.56 + 0.44 * math.cos(a))
            x = W / 2 * math.sin(a) * (1.0 if z > L * 0.4 else 0.9)
            pr.append(Vector((x, 0, z)))
        for i in range(N):
            limb('drewno2' if i % 2 else 'drewno', pr[i], pr[(i + 1) % N], 0.5, 0.5, 5)
        limb('drewno', pr[N // 2] + Vector((0, 0, 0.6)), pr[N // 2] - Vector((0, 0, L * 0.13)), 0.55, 0.3, 5)

        def width(z):
            u = max(-1, min(1, (z / L - 0.56) / 0.44))
            return W / 2 * math.sqrt(max(0, 1 - u * u)) * 0.95
        for k in range(6):        # slanting thongs, all one way, and a few steeper ones the other way
            z = L * (0.22 + 0.115 * k)
            beam('lina', (-width(z), 0, z), (width(z + L * 0.13), 0, z + L * 0.13), 0.18, 0.3)
            if k < 5:
                beam('lina', (-width(z + L * 0.17), 0.12, z + L * 0.17), (width(z), 0.12, z), 0.18, 0.3)
        for z in (0.46, 0.66):
            hull('futro2', [(x * width(L * z), y, L * z + dz) for x in (-1, 1) for y in (-0.35, 0.3) for dz in (-0.5, 0.5)])


def yard_things():
    group('rakiety')
    snowshoe((-12.4, -7.6, 1.2), 0.06, -0.22, 21, 8.6, 1)
    snowshoe((-17.8, -5.6, 1.2), 0.20, -0.26, 20, 8.4, 2)
    group('maczugi')
    # the club rack: one long notched log on two boulders, four clubs leaning on it and the wall
    for s in (-1, 1):
        rock('skala' if s > 0 else 'skala3', (31.5 + s * 7.4, -4.6, 2.6), (2.6, 2.4, 3.6), 700 + s, 12, flat=0.7)
    trunk((22.6, -4.8, 6.6), (40.4, -4.4, 6.9), 1.15, 1.05, 703, stubs=0)
    for k in range(4):
        x = 25.6 + k * 4.1
        b = Vector((x, -7.8 - 0.2 * k, 0.4))
        t = Vector((x + (-0.6, 0.5, -0.3, 0.7)[k], -1.8, (24, 21, 26, 22)[k]))
        d = (t - b).normalized()
        L = (t - b).length
        limb(('drewno', 'kora2', 'drewno2', 'kora')[k], b, b + d * L * 0.55, 0.62, 0.85, 7)
        limb(('drewno', 'kora2', 'drewno2', 'kora')[k], b + d * L * 0.55, b + d * L * 0.9, 0.85, 2.0 if k != 1 else 0.9, 8)
        if k == 1:      # a boulder lashed to a haft
            rock('megalit3', b + d * L * 0.92, (2.6, 2.4, 3.0), 710, 13)
            lash(b + d * L * 0.80, 1.3, d, 1.4)
        else:
            limb(('drewno', 'kora2', 'drewno2', 'kora')[k], b + d * L * 0.9, b + d * L, 2.0, 1.4, 8)
            side = d.orthogonal().normalized()
            for j in range(7):       # stone teeth
                q = Matrix.Rotation(j * 2.4, 3, d) @ side
                p = b + d * L * (0.68 + 0.04 * j)
                limb('skala2', p + q * 1.0, p + q * 2.9, 0.55, 0.0, 4)
        lash(b + d * L * 0.12, 0.76, d, 1.6)
    # the giants' tracks over the trodden yard
    group('plac')
    rr = random.Random(77)
    ring = [(2 + 27 * rr.uniform(0.93, 1.05) * math.cos(2 * math.pi * k / 22), -27.5 + 23.5 * rr.uniform(0.95, 1.04) * math.sin(2 * math.pi * k / 22), 0.05) for k in range(22)]
    poly('udeptany', ring)
    poly('udeptany', [(-9.5, -47, 0.045), (-6.2, -53, 0.045), (-7.4, -58, 0.045), (-5.4, -63, 0.045), (-5.0, -68, 0.045), (-1.6, -70.5, 0.045), (3.2, -69.6, 0.045), (7.4, -71.0, 0.045), (9.2, -67, 0.045), (8.6, -61, 0.045), (11.2, -56, 0.045), (13.5, -47, 0.045)])
    poly('udeptany', [(-3, -8, 0.045), (21, -8, 0.045), (21, 2, 0.045), (-3, 2, 0.045)])
    way = [(-1.5, -66, 1.52), (4.6, -59, 1.55), (0.2, -51, 1.5), (5.4, -43.5, 1.5), (1.8, -35, 1.45), (7.0, -27.5, 1.5), (4.2, -19, 1.4), (10.4, -12, 1.5),
           (-8, -36, 2.7), (-14.5, -31, 2.8), (-20, -39, 3.4), (15, -33, 0.3), (21.5, -26.5, 0.2), (14, -20, 2.4), (-9.5, -18, 1.9), (-16, -13.5, 2.0)]
    for i, (x, y, a) in enumerate(way):
        with place((x, y, 0.09), rz=a):
            s = 1 if i % 2 else -1
            poly('slad', [(-3.2, -0.8, 0), (-2.4, -1.25, 0), (0.6, -1.3, 0), (2.4, -1.7, 0), (3.1, -0.6, 0), (3.0, 1.0, 0), (2.0, 1.6, 0), (-0.4, 1.15, 0), (-2.6, 1.15, 0), (-3.3, 0.4, 0)])
            for k in range(4):
                poly('slad', [(3.7 + 0.45 * math.cos(j * 1.05) - 0.12 * k, s * (1.1 - 0.75 * k) + 0.3 * math.sin(j * 1.05), 0) for j in range(6)])


# ---------------------------------------------------------------- the throwing ledge
LZ = 25.0
RAMP = [(-31.5, -51, 0.0), (-32, -45, 2.4), (-32.5, -34, 8.3), (-33, -22, 14.8), (-33, -10, 21.2), (-33.5, -2.5, LZ), (-35, 6, LZ)]


def ledge():
    rr = random.Random(81)
    # five steps, each as high as a player
    group('schody')
    for k in range(5):
        y0 = -44 + 7.5 * k
        z = 5.0 * (k + 1)
        cuts = [-56.5, -48.0 + rr.uniform(-2.5, 2.5), -38.2]
        for i in range(2):
            a, b = cuts[i] + 0.12, cuts[i + 1] - 0.12
            z_ = z - 0.05 * i - 0.15
            hull(MEG[(i + k) % 3], [(x, y, -1) for x in (a, b) for y in (y0, -4)] + [(x, y, z_) for x in (a + 0.4, b - 0.4) for y in (y0 + 0.5, -4)] + [(x, y0, z_ - 0.7) for x in (a + 0.5, b - 0.5)] + [(x, -4, z_ - 1) for x in (a, b)])
        if k % 2 == 0:
            rock('snieg', (-52 + k * 1.5, y0 + 4.6, z), (4.6, 2.2, 0.8), 800 + k, 11, flat=0.1)
        icerow((-55, y0 - 0.1, z - 0.6), (-40, y0 - 0.1, z - 0.6), 6, 0.9, 2.8, 810 + k, 0.33)
    # the ramp beside them
    group('rampa')
    fr = ribbon('snieg', RAMP, 4.0)
    for i in range(len(fr) - 1):
        core = []
        for p, n in (fr[i], fr[i + 1]):
            for s in (-1, 1):
                core += [p + n * s * 3.9 + Vector((0, 0, -0.9)), Vector((p.x, p.y, -1)) + n * s * 4.6]
        hull(ROCK[i % 3], core)
    for i in range(13):       # packed snow and stones along its outer edge
        t = 0.4 + i * 0.35
        j = int(t)
        p = fr[j][0].lerp(fr[j + 1][0], t - j)
        n = fr[j][1]
        c = p + n * 4.0 * (1 if n.x > 0 else -1)
        if i % 3 == 1:
            rock(ROCK[i % 2], (c.x + 0.3, c.y, p.z), (1.5, 1.7, 1.6), 820 + i, 10)
        else:
            rock('snieg', (c.x, c.y, p.z - 0.2), (1.0, 3.0, 1.0), 820 + i, 10, flat=0.2)
    for i in range(6):       # rocks at the foot
        p = Vector(RAMP[1]).lerp(Vector(RAMP[5]), (i + 0.5) / 6)
        crag(p.x + 4.6, p.y, 2.7, 4.2, p.z * 0.72 + 1.5, 840 + i, (-1, 0), 2 if i < 3 else 3)
    # the ledge: a stack of slabs and boulders, a flat top with a parapet of loose stones
    group('polka')
    q = [(-62.5, -7), (-38, -6), (-29, -3.5), (-28, 9), (-33, 20.5), (-46, 24.5), (-60, 22), (-65, 9)]
    cx, cy = -47, 8
    for k, (z0, z1, s) in enumerate(((-1.5, 8.6, 1.0), (8.2, 16.8, 0.95), (16.4, LZ - 0.6, 0.985))):
        for part in (0, 1):
            pp = q[:5] if part == 0 else q[4:] + q[:2]
            pp = [(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in pp]
            hull(ROCK[(k * 2 + part) % 3], [(x, y, z0) for x, y in pp] + [(cx + (x - cx) * 0.965, cy + (y - cy) * 0.965, z1) for x, y in pp] + [(cx + (x - cx) * 1.02, cy + (y - cy) * 1.02, (z0 + z1) / 2) for x, y in pp[::2]])
    hull('udeptany', [(cx + (x - cx) * 0.95, cy + (y - cy) * 0.95, z) for x, y in q for z in (LZ - 1.0, LZ - 0.08)])
    for i, (x, y, s) in enumerate(((-63, 2, 3.0), (-63.5, 11, 3.4), (-60, 20, 3.1), (-51, 24, 2.8), (-41, 23, 2.6), (-32.5, 18.5, 2.4))):
        rock(ROCK[i % 3], (x, y, LZ + 1.0), (s, s * 1.15, s * 0.95), 860 + i, 12, flat=0.6)
        rock('snieg', (x, y, LZ + 1.0 + s * 0.72), (s * 0.7, s * 0.75, s * 0.35), 870 + i, 9, flat=0.1)
    icerow((-28.4, -2, LZ - 1), (-28.2, 9, LZ - 1), 8, 2, 7, 880, 0.5)
    icerow((-29, 11, LZ - 1), (-34, 20.5, LZ - 1), 6, 2, 8, 881, 0.5)
    for k, (x, y, L, w) in enumerate(((-27.6, 5, 24, 3.4), (-29.4, 13.5, 24, 3.0), (-27.4, 1.0, 15, 2.2))):
        blade(ICE[k % 3], (x, y, LZ - 0.8), (0.03, 0, -1), L, w, 1.3, (1, 0, 0))
    # the heap of boulders ready to be thrown
    group('pociski')
    for i, (x, y, z, s) in enumerate(((-55, 11.5, 0, 3.5), (-48.4, 14.2, 0, 3.3), (-54, 17.6, 0, 3.0), (-52, 13.6, 4.9, 3.1), (-57, 3.5, 0, 2.7), (-41.5, 14.5, 0, 2.2))):
        rock(MEG[i % 3], (x, y, LZ + s * 0.85 + z), (s, s, s), 890 + i, 16)
        rock('snieg', (x, y, LZ + s * 1.66 + z), (s * 0.55, s * 0.55, s * 0.24), 900 + i, 9, flat=0.1)
    # craters' worth of boulders already thrown lie by the way in, see ring()


# ---------------------------------------------------------------- the ring wall, the gate, the crag
GX, GY = 2.0, -62.0


def sup(a, r=62.0, p=4.0):
    c, s = math.cos(a), math.sin(a)
    k = r / (abs(c) ** p + abs(s) ** p) ** (1 / p)
    return k * c, k * s


def ring():
    # points along the ring by arc length
    P = [sup(2 * math.pi * k / 720 - math.pi / 2) for k in range(721)]
    out, acc = [P[0]], 0.0
    for a, b in zip(P, P[1:]):
        acc += math.hypot(b[0] - a[0], b[1] - a[1])
        if acc >= 9.4:
            out.append(b)
            acc = 0.0
    rr = random.Random(91)
    names = ('mur_1', 'mur_2', 'mur_3', 'mur_4')
    for i, (x, y) in enumerate(out):
        if abs(x - GX) < 19.5 and y < 0:
            continue
        if x > 34 and 20 < y < 62:          # the crag stands there
            continue
        group(names[min(3, i * 4 // len(out))])
        x1, y1 = out[(i + 1) % len(out)]
        yaw = math.atan2(y1 - y, x1 - x)
        front = y < -40
        west = x < -50 and -52 < y < 30
        if y > -36 and i % 4 == 1 and not west:
            crag(x + 1.5 * (1 if x > 0 else -1), y, 5.6, 6.4, rr.uniform(25, 36), 1060 + i, (0, 0), 3, ms=ROCK)
            continue
        courses = 3 if not front else (2 if abs(x) < 34 else 3)
        z = 0.0
        for c in range(courses):
            s = (6.9, 6.0, 5.0)[c] * rr.uniform(0.92, 1.08)
            hh = (5.6, 4.8, 4.2)[c] * rr.uniform(0.95, 1.15)
            off = rr.uniform(-1.0, 1.0) + (2.2 if c == 1 else 0)
            with place((x, y, 0), rz=yaw):
                if (i * 3 + c * 5) % 11 == 4:
                    m = ICE[(i + c) % 3]
                else:
                    m = ROCK[(i + c * 2) % 3]
                rock(m, (off, rr.uniform(-0.5, 0.5), z + hh * 0.72), (s, s * 0.78, hh), 1000 + i * 5 + c, 14, flat=0.72)
                if c == courses - 1 or rr.random() < 0.3:
                    rock('snieg' if i % 3 else 'snieg2', (off, 0, z + hh * 1.52), (s * 0.78, s * 0.62, 1.5), 1300 + i * 5 + c, 12, flat=0.2)
            z += hh * 1.18
        if i % 3 == 0 and not west:         # teeth of ice rising out of the ring
            for k in range(3):
                h = rr.uniform(12, 21) * (1.25 if y > 30 else 1.0) * (1, 0.7, 0.55)[k]
                n = Vector((x, y, 0)).normalized()
                with place((x + n.x * 1.5 + rr.uniform(-3, 3), y + n.y * 1.5 + rr.uniform(-3, 3), 0)):
                    blade(ICE[(i + k) % 3], (0, 0, 1), (rr.uniform(-0.2, 0.2) + n.x * 0.2, n.y * 0.2 + rr.uniform(-0.2, 0.2), 1), h, 2.7, 2.0, (n.x, n.y, 0))
    # the gate: two leaning giants' stones with tusks, fire bowls on cairns before them
    group('brama')
    for s in (-1, 1):
        x = GX + s * 16.5
        mega(x, GY + 1, 9.0, 8.0, 31 + s * 1.5, s * 0.08, 940 + (s > 0) * 5, (0.03, s * 0.05), ms=ROCK)
        mega(x + s * 7.0, GY + 2.5, 7.0, 7.0, 20 - s, -s * 0.12, 950 + (s > 0) * 5, (0.0, s * 0.07), ms=ROCK)
        icerow((x - 3.4, GY - 3.4, 29), (x + 3.4, GY - 3.4, 29), 5, 2.5, 6, 955 + s, 0.5)
        for k in range(3):
            rune(x - s * 0.3 + s * 0.05 * (12 + 5 * k), GY - 3.55, 11 + 5.2 * k, k + (s > 0), 1.5)
        tusk([(x - s * 4.0, GY - 3.0, -1), (x - s * 5.6, GY - 5.6, 6), (x - s * 5.4, GY - 7.4, 13), (x - s * 3.2, GY - 8.4, 19.5), (x + s * 0.2, GY - 8.4, 24)], 1.5)
        lash((x - s * 4.6, GY - 4.0, 2.0), 1.75, (-s * 0.2, -0.35, 1), 1.6)
        with place((x + s * 5.6, GY - 7.0, 0)):
            for k in range(3):
                rock(MEG[(k + (s > 0)) % 3], (0, 0, 1.4 + 2.3 * k), (3.3 - 0.45 * k, 3.1 - 0.45 * k, 1.8), 960 + k + (s > 0) * 4, 12)
            cyl('megalit3', (0, 0, 7.2), 1.9, 2.2, 10, 3.2)
            cyl('zar', (0, 0, 9.1), 2.6, 0.45, 10, 2.2)
            fire((0, 0, 9.3), 2.1, 5.0, 970 + s, 5, light=1500, zl=4.5)
    group('zwiad')          # boulders thrown short: half sunk by the way
    for i, (x, y, s) in enumerate(((-27, -60, 3.4), (33, -62, 3.0), (20.5, -51.0, 2.0), (-20, -52, 1.8))):
        rock(MEG[i % 3], (x, y, s * 0.5), (s, s, s * 0.95), 980 + i, 15)
        rock('snieg', (x, y, s * 1.3), (s * 0.6, s * 0.6, s * 0.25), 984 + i, 9, flat=0.1)


def crags():
    """The crag at the hall's east shoulder with a frozen fall of blue ice."""
    group('turnia')
    crag(54, 46, 12, 15, 60, 1101, (1.5, 2), 5)
    crag(50, 28, 9.5, 9, 40, 1104, (3, 2), 4)
    crag(61, 30, 6.5, 9, 26, 1106, (0, 0), 3)
    crag(46, 60, 8, 7, 34, 1109, (0, 0), 3)
    group('lodospad')
    for k, (x, y, z, L, w) in enumerate(((45.8, 38.0, 41, 40, 4.6), (48.6, 34.6, 34, 33, 3.6), (44.2, 42.5, 30, 29, 3.6), (52.5, 18.6, 27, 26, 4.0), (47.4, 19.8, 21, 20, 3.0), (57.5, 20.2, 19, 18, 3.2), (43.2, 32.5, 15, 14, 2.8))):
        blade(('lod', 'lod2', 'lod', 'lod2', 'lod3', 'lod', 'lod2')[k], (x, y, z), (-0.06, -0.06, -1), L, w, 1.7, (0.8, 1, 0))
    for k, (x, y, z, L, w) in enumerate(((46.4, 36.2, 34, 32, 1.6), (50.4, 18.2, 23, 21, 1.5))):
        blade('lod_g', (x - 0.8, y - 1.2, z), (-0.07, -0.07, -1), L, w, 1.5, (0.8, 1, 0))
    rock('lod3', (47, 15.5, 0), (8, 4.5, 1.6), 1120, 13, flat=0.1)
    LIGHTS.append(((45.0, 13.0, 9.0), 900, BLUE))


def harpies():
    group('gniazda')
    nest((HX - HW + 1.2, HY0 + 0.2, 51.2), 4.2, 1201)
    nest((HX + HW - 1.8, HY0 + 0.2, 48.4), 3.8, 1202, 2)
    nest((HX + 20.5, HY1 - 0.3, 52.2), 4.0, 1203)
    nest((54.6, 47.4, 61.0), 4.6, 1204)
    nest((GX + 16.9, GY + 1.6, 33.4), 3.6, 1205, 2)


def nature():
    group('zaspy')
    for i, (x, y, L, W, h, rz) in enumerate(((-28, 12, 4, 3, 2.0, 1.4), (39.5, 6, 9, 4, 3.6, 1.2), (57, -46, 10, 6, 4.2, 0.6), (30, -55, 8, 4, 2.6, 0.1), (-30, -58, 9, 4.5, 3.0, -0.2),
                                             (-28, 42, 9, 4, 3.4, 1.5), (62, -10, 13, 3.6, 3.0, 1.5), (-59, 34, 8, 4, 3.6, 1.3), (-6, 68, 14, 3.4, 4, 0.0), (28, 68, 12, 3.4, 3.6, 0.0))):
        drift(x, y, L, W, h, rz, 1400 + i, 'snieg' if i % 3 else 'snieg2')
    group('kosci')
    # clean old mammoth bones by the woodpile's wall and the table: ribs half sunk, a leg bone, vertebrae
    with place((-21, -57, 0), rz=0.25):
        for i in range(5):
            for s in (-1, 1):
                if (i, s) == (3, 1):
                    continue
                tusk([(i * 2.6, s * 1.0, -0.8), (i * 2.6 + 0.3, s * 3.0, 3.0), (i * 2.6 + 0.7, s * 2.9, 6.6 - 0.5 * abs(i - 2)), (i * 2.6 + 1.2, s * 1.2, 8.6 - 0.6 * abs(i - 2))], 0.5, 'kosc' if i % 2 else 'kosc2')
    bone((24, -46, 0.9), (31, -48.5, 0.9), 0.9)
    bone((-24, 25, 0.8), (-26, 31, 0.8), 0.8)
    # the harpies' feathers below the nests
    group('sosny')
    for i, (x, y, h, b, az) in enumerate(((-63, -59, 15, 0.35, 0.6), (58, -62, 16, 0.32, 2.2), (47, -64, 11, 0.4, 2.8), (-52, -64, 11, 0.4, 0.1))):
        pine(x, y, h, 1500 + i, b, az)


def build_scene():
    hall()
    hearth()
    throne()
    table()
    woodpile()
    yard_things()
    ledge()
    ring()
    crags()
    harpies()
    nature()


# ---------------------------------------------------------------- the render's surroundings (not in the GLB)
def figure(x, y, z, yaw):
    with place((x, y, z), rz=yaw):
        boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
        boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
        boxr('c_man2', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        boxr('c_man2', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
        boxr('c_man2', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


def giant(x, y, z, yaw, s=5.0, club=True):
    """A frost giant's silhouette for scale, looking to -Y before its yaw (render only)."""
    with place((x, y, z), rz=yaw):
        with scaled(s):
            for sx in (-1, 1):
                limb('c_gig2', (sx * 0.45, 0, 0), (sx * 0.42, 0, 2.2), 0.36, 0.46, 7)
                limb('c_gig', (sx * 1.0, 0, 3.9), (sx * 1.35, -0.1, 2.9), 0.36, 0.3, 7)
                limb('c_gig', (sx * 1.35, -0.1, 2.9), (sx * 1.4, -0.5, 2.0), 0.3, 0.34, 7)
                blob('c_gig3', (sx * 0.95, 0.05, 4.0), (0.55, 0.5, 0.35), 5, 10)
            limb('c_gig', (0, 0, 2.1), (0, 0, 4.1), 0.72, 0.98, 8)
            limb('c_gig2', (0, 0, 1.6), (0, 0, 2.5), 0.85, 0.76, 8)
            blob('c_gig', (0, -0.12, 4.6), (0.42, 0.42, 0.5), 6, 14)
            hull('c_gig3', [(-0.38, -0.42, 4.55), (0.38, -0.42, 4.55), (-0.3, -0.1, 4.4), (0.3, -0.1, 4.4), (0, -0.5, 3.5)])
            for sx in (-1, 1):
                box('c_eye', (sx * 0.16, -0.52, 4.72), (0.1, 0.06, 0.07))
            if club:
                limb('c_gig2', (1.4, -0.55, 2.0), (1.9, -1.4, 0.1), 0.14, 0.36, 7)


def harpy(x, y, z, yaw, s=1.3):
    with place((x, y, z), rz=yaw):
        with scaled(s):
            limb('c_harp', (0, 0, 0), (0, -0.2, 2.2), 0.5, 0.35, 6)
            blob('c_harp2', (0, -0.3, 2.8), (0.42, 0.42, 0.5), 3, 10)
            for sx in (-1, 1):
                hull('c_harp', [(sx * 0.3, 0.1, 2.1), (sx * 0.3, 0, 1.0), (sx * 2.4, 0.4, 3.6), (sx * 4.2, 0.7, 2.6), (sx * 3.2, 0.7, 1.4), (sx * 1.8, 0.5, 0.6), (sx * 0.4, 0.4, 1.5)])


def context_scene():
    group('ctx')
    rr = random.Random(7)
    boxr('c_snow', -1400, 1400, -1400, 1400, -2.0, -0.03)
    for k in range(60):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(110, 330)
        x, y = d * math.cos(a), d * math.sin(a)
        if y < -50 and abs(x) < 85:
            continue
        rock('c_snow2' if k % 3 == 0 else 'c_snow', (x, y, -1.5), (rr.uniform(16, 34), rr.uniform(12, 26), rr.uniform(3, 8) + max(0, y) * 0.05), 3000 + k, 14, flat=0.05)
    strip('c_road', [(-3, -68, 0.0), (-3, -132, 0.0)], [(7, -68, 0.0), (7, -132, 0.0)], closed=False)
    strip('c_road', [(-420, -127, 0.01), (420, -127, 0.01)], [(-420, -141, 0.01), (420, -141, 0.01)], closed=False)
    for k in range(26):
        x, y = rr.uniform(-260, 260), rr.uniform(-240, 200)
        if abs(x) < 95 or -150 < y < -112:
            continue
        h = rr.uniform(13, 24)
        limb('kora', (x, y, -1), (x, y, h * 0.4), h * 0.035, h * 0.02, 5)
        for j in range(4):
            t = j / 4
            r = h * 0.28 * (1 - t) + 0.5
            cyl('igly', (x, y, h * (0.15 + 0.7 * t)), r, h * 0.3, 7, 0.0, (0, 0, k + j))
            cyl('c_snow', (x, y, h * (0.2 + 0.7 * t)), r * 0.74, h * 0.26, 7, 0.0, (0, 0, k + j))
    # the pass's ridge behind the hold and the far peaks
    for k in range(11):
        x = -420 + k * 84 + rr.uniform(-20, 20)
        h = rr.uniform(48, 88)
        cyl('c_far' if k % 2 else 'c_far2', (x, 250 + rr.uniform(-20, 30), -5), h * 1.05, h, 6, h * 0.12, (0, 0, 0.4 * k))
        cyl('c_farsnow', (x, 250, h * 0.62 - 5), h * 0.46, h * 0.40, 6, h * 0.10, (0, 0, 0.4 * k))
    for k in range(18):
        a = 2 * math.pi * k / 18 + rr.uniform(-0.1, 0.1)
        d = rr.uniform(750, 1050)
        x, y = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(170, 330)
        q = h * rr.uniform(0.75, 1.0)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), q, h, 6, 0.0, (0, 0, 0.3 * k))
        cyl('c_farsnow', (x, y, h * 0.6 - 5), q * 0.4 * 1.03, h * 0.4 + 1, 6, 0.0, (0, 0, 0.3 * k))
    figure(3.0, -58, 0, 0.1)
    figure(39, -30, 0, 1.2)
    figure(-33, -26, 12.6, 0.4)
    giant(-15, -20, 0, 0.35)
    giant(-47, 4, LZ, 0.5, club=False)
    harpy(HX + 20.5, HY1 - 0.3, 54, 0.3)
    harpy(HX - HW + 1.2, HY0 + 0.2, 53, -0.3)
    harpy(54.6, 47.4, 63, 0.5)


SHOTS = [
    ((48.0, -134.0, 58.0), (1.0, -3.0, 25.5), 25.5, 'PERSP'),       # (1) hero 3/4 from the road
    ((-92.0, -96.0, 92.0), (4.0, 2.0, 12.0), 25, 'PERSP'),         # (2) game camera from the other side
    ((10.0, -9.0, 13.0), (9.5, 52.0, 19.5), 20, 'PERSP'),          # (3) player eye at the doorway: hearth, throne, axe
    ((-2.0, -99.0, 5.4), (4.0, 0.0, 25.0), 22, 'PERSP'),           # (4) player eye on the approach
    ((0.0, 0.0, 320.0), (0.0, 0.0, 0.0), 0, 'ORTHO'),              # (5) top-down (check only)
    ((14.0, -46.0, 7.0), (44.0, -22.0, 11.0), 22, 'PERSP'),        # (6) table (check only)
    ((-4.0, -52.0, 24.0), (-44.0, -4.0, 16.0), 24, 'PERSP'),       # (7) stairs, ramp, ledge (check only)
    ((9.0, -58.0, 40.0), (9.0, 5.0, 36.0), 28, 'PERSP'),           # (8) front (check only)
    ((9.0, 14.0, 44.0), (12.0, 52.0, 14.0), 24, 'PERSP'),          # (9) hall from above (check only)
]


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(ALLPAL[name])
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_group(g, items, coll):
    out = bmesh.new()
    mats = sorted(items)
    for mi, mname in enumerate(mats):
        b = items[mname]
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        mp = {v: out.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            try:
                nf = out.faces.new([mp[v] for v in f.verts])
                nf.material_index = mi
            except ValueError:
                pass
        b.free()
    xs = [v.co.x for v in out.verts]
    ys = [v.co.y for v in out.verts]
    zs = [v.co.z for v in out.verts]
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = (PREFIX if g != 'ctx' else 'ctx_') + g
    me = bpy.data.meshes.new(name)
    out.to_mesh(me)
    out.free()
    for mname in mats:
        me.materials.append(material(mname))
    ob = bpy.data.objects.new(name, me)
    ob.location = org
    coll.objects.link(ob)
    return ob


def marker(coll):
    me = bpy.data.meshes.new(REF + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(REF + '__ref', me)
    ob.location = (0, 0, 0.5)
    ob.hide_render = True
    coll.objects.link(ob)
    return ob


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def setup_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('dusk')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp_ = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp_.inputs[0])
    nt.links.new(ramp_.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp_.color_ramp
    stops = [(0.0, '#D6936C'), (0.08, '#A68CA0'), (0.22, '#55628C'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.0


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.3'))
    setup_world()
    for name, en, col, rot in (('sun', 2.3, (1.0, 0.62, 0.44), (60, 0, 48)), ('fill', 0.55, (0.5, 0.62, 1.0), (45, 0, 35))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        L.data.energy = en
        L.data.color = col
        L.data.angle = 0.05
        L.rotation_euler = Euler([math.radians(a) for a in rot], 'XYZ')
        sc.collection.objects.link(L)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        o.visible_camera = False
        o.visible_glossy = False
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for i, (loc, tgt, lens, kind) in enumerate(SHOTS, 1):
        if str(i) not in arg('--shots', '1234'):
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 215.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(OUT, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('twierdza_olbrzymow')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-22s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', len(LIGHTS), [(tuple(round(c, 1) for c in p), w) for p, w, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    if '--scratch' not in argv:
        bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                                  export_format='GLB', export_materials='EXPORT')
        print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
