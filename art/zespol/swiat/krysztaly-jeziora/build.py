"""Krysztaly Zamarznietego Jeziora v01 (swiat.krysztaly-jeziora): the Crystal Heart of the Frozen Lake in Lodowe
Szczyty (lvl 82-90), the place where the ice elementals are born; the ice mammoths graze round it.

A cluster of colossal ice crystals (to ~70 studs; blue, teal, a hint of violet) has burst up through the lake's ice.
Between them hangs the pale heart, a glowing crystal in a cradle of shards; under it a cave tunnel runs from the plaza
right through to the lake behind. The burst sheet lies round it in thick tilted plates: up the east side to a prow of ice
that juts out over the plaza (the lookout), on behind the crystals over the tunnel's back mouth, and down to the deck of
a fishing cog the crystals have lifted out of the ice, its lantern still lit, and from its open rail back down to the
plaza. Half-formed elementals still sit in the ice; shards rest on slender pillars; under clear windows in the plaza's
ice there are fish and frozen bubbles.

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up). Origin = the middle of the model on the lake's ice; the way in
comes from -Y between two leaning crystals. One object per element group (krysztal_<group>) with its own material slots,
object origin = bottom centre; the 1-stud marker cube `world_crystal_heart_01__ref` sits at the scene origin.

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
REF = 'world_crystal_heart_01'
PREFIX = 'krysztal_'

PAL = {
    # the great crystals: three shades each of blue, teal and violet, pale edges, the glowing foot
    'nieb': '#7FBCE8', 'nieb2': '#4488CC', 'nieb3': '#27589E', 'turk': '#7AD6D4', 'turk2': '#34A3AE', 'turk3': '#1E6A80',
    'fiol': '#A9A2E8', 'fiol2': '#7A70CC', 'fiol3': '#4F4798', 'krawedz': '#D9F1FA', 'zar_lodu': '#3FA6F0',
    # the heart and the light in the ice
    'serce': '#DDF8FF', 'serce2': '#8FDCFF', 'swiatlo': '#5CC4F5',
    # the lake's sheet: polished top, broken sides, the deep, frost and snow
    'tafla': '#B4D3E2', 'tafla2': '#9CC2D6', 'lod2': '#6FAFCF', 'lod3': '#3F7FA8', 'grota': '#2A6FA8', 'grota2': '#1D4F86',
    'glebia': '#1F5F8A', 'ryba': '#07192B', 'babel': '#B9E4F2', 'snieg': '#E4EAF1', 'snieg2': '#CBD6E4',
    # the unborn elementals: rough, dull ice
    'zyw': '#93C4DE', 'zyw2': '#6099C0', 'zyw3': '#356A96', 'mrok': '#0B1424',
    # the fishing cog
    'drewno': '#6B4A30', 'deski': '#8A6644', 'burta': '#5A4030', 'pas': '#8E4A34', 'zagiel': '#B9A98C', 'lina': '#A8946C',
    'metal': '#2B2B30', 'siec': '#5E6B66', 'ogien': '#FFB35C',
}
EMIT = {'serce': 3.2, 'serce2': 1.5, 'swiatlo': 1.1, 'zar_lodu': 0.55, 'grota': 0.35, 'grota2': 0.12, 'ogien': 5.0}
ROUGH = {'glebia': 0.06, 'snieg': 0.8, 'snieg2': 0.8, 'metal': 0.5, 'zyw': 0.45, 'zyw2': 0.45, 'zyw3': 0.45, 'tafla': 0.3, 'tafla2': 0.3}
for _k in ('nieb', 'nieb2', 'nieb3', 'turk', 'turk2', 'turk3', 'fiol', 'fiol2', 'fiol3', 'krawedz', 'zar_lodu', 'serce', 'serce2', 'swiatlo', 'lod2', 'lod3', 'grota', 'grota2', 'babel'):
    ROUGH[_k] = 0.2
METAL = {'metal': 0.5}
CTX = {'c_ice': '#86ACC4', 'c_ice2': '#A3C3D5', 'c_snow': '#DDE4EE', 'c_snow2': '#C9D3E0', 'c_road': '#A7AFBC',
       'c_far': '#46506E', 'c_far2': '#3A4462', 'c_farsnow': '#CCD6E6', 'c_man': '#3C4560', 'c_man2': '#8E4A26',
       'c_igly': '#24442F', 'c_kora': '#3B2E26', 'c_futro': '#5E6478', 'c_futro2': '#8790A6', 'c_kiel': '#DCD0B4', 'c_eye': '#BFF4FF'}
EMIT['c_eye'] = 4.0
ROUGH.update({'c_ice': 0.28, 'c_ice2': 0.35})
ALLPAL = dict(PAL, **CTX)
LIGHTS = []
BLUE, TEAL, VIOLET = ('nieb', 'nieb2', 'nieb3'), ('turk', 'turk2', 'turk3'), ('fiol', 'fiol2', 'fiol3')
LIVE = ('zyw', 'zyw2', 'zyw3')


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

# ---------------------------------------------------------------- drifts, pines, boulders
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

def face(m, pts, c):
    """One flat face, turned so that it looks away from the point c."""
    pts = [Vector(p) for p in pts]
    n = Vector()
    for i in range(len(pts)):
        n += pts[i].cross(pts[(i + 1) % len(pts)])
    mid = sum(pts, Vector()) / len(pts)
    poly(m, pts if n.dot(mid - Vector(c)) >= 0 else pts[::-1])


def frame(p, d, roll=0.0):
    return Matrix.Translation(Vector(p)) @ Vector(d).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')


# ---------------------------------------------------------------- the crystals
def crystal(p, d, L, r, seed, ms=BLUE, glow=0.0, bevel=True, n=6, buried=2.0):
    """A six-sided crystal from p along d: flat faces in three shades, pale bevelled edges, a skew pointed tip; the
    lowest `glow` of its length shines."""
    rr = random.Random(seed)
    M = frame(p, d, rr.uniform(0, 1))
    an = []
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.13, 0.13)) / n
        an += [(a - 0.09, rr_) for rr_ in (1.0,)] + [(a + 0.09, 1.0)] if bevel else [(a, 1.0)]
    N = len(an)
    sh = [rr.uniform(0.72, 0.88) for _ in range(n)]
    ell = rr.uniform(0.74, 0.95)

    def ring(t, i):
        a = an[i][0]
        tt = t if t is not None else sh[i // 2 if bevel else i]
        q = r * (1.0 - 0.24 * tt)
        return M @ Vector((q * math.cos(a), q * ell * math.sin(a), tt * L if tt > 0 else -buried))
    tip = M @ Vector((r * rr.uniform(-0.3, 0.3), r * rr.uniform(-0.3, 0.3), L))
    ts = [0.0] + ([glow] if glow else []) + [None]
    for k in range(len(ts) - 1):
        for i in range(N):
            j = (i + 1) % N
            edge = bevel and i % 2 == 0
            base = i // 2 if bevel else i
            m = 'krawedz' if edge else ms[(base * 2 + seed) % 3]
            if glow and k == 0:
                m = 'swiatlo' if edge else 'zar_lodu'
            q = [ring(ts[k], i), ring(ts[k], j), ring(ts[k + 1], j), ring(ts[k + 1], i)]
            c = M @ Vector((0, 0, L * 0.4))
            face(m, q, c)
    for i in range(N):
        j = (i + 1) % N
        base = i // 2 if bevel else i
        edge = bevel and i % 2 == 0
        face('krawedz' if edge else ms[(base * 2 + seed + 1) % 3 if (base + seed) % 2 else 0], [ring(None, i), ring(None, j), tip], M @ Vector((0, 0, L * 0.5)))


def polar(a, r, z=0.0, c=(0, 20)):
    a = math.radians(a)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)


def lean(a, deg, twist=0.0):
    a, s = math.radians(a + twist), math.sin(math.radians(deg))
    return (s * math.cos(a), s * math.sin(a), math.cos(math.radians(deg)))


HX, HY = 0.0, 20.0           # the heart's axis
#        angle ring lean  L   r  shades
BIG = [(92, 13, 5, 63, 8.6, BLUE), (48, 14, 13, 50, 7.4, TEAL), (136, 14, 12, 54, 7.8, VIOLET), (6, 15, 20, 57, 6.8, BLUE),
       (176, 15, 15, 55, 6.9, TEAL), (-34, 16, 25, 38, 5.2, VIOLET), (214, 16, 26, 40, 5.4, BLUE)]
MID = [(55, 20, 12, 46, 4.2, VIOLET), (127, 20, 11, 45, 4.3, TEAL), (28, 19, 27, 36, 3.9, BLUE), (155, 19, 16, 36, 3.8, BLUE), (-14, 20, 24, 25, 3.3, TEAL),
       (195, 20, 21, 27, 3.3, VIOLET), (-52, 20, 32, 19, 3.0, BLUE), (232, 20, 33, 20, 3.0, TEAL)]


def crystals():
    for i, (a, q, ln, L, r, ms) in enumerate(BIG):
        group('wielkie_%s' % ('tyl' if i < 3 else 'przod'))
        z = 13.5 if i < 3 else 0.0        # the three at the back stand on the cave's roof
        p, d = Vector(polar(a, q, z)), Vector(lean(a, ln, (-1) ** i * 6))
        crystal(p, d, L, r, 11 + i, ms, 0.17, buried=3.0)
        for k in range(3):        # buds on its flanks, turned outwards
            aa = a + (-75, 70, 8)[k]
            o = Vector(polar(aa, 1.0, 0, (0, 0)))
            t = (0.16, 0.24, 0.36)[(k + i) % 3]
            crystal(p + d * L * t + o * r * (0.72 - 0.2 * t), d * 1.3 + o * (0.75, 0.6, 0.9)[k], L * (0.20, 0.26, 0.16)[k], r * 0.34, 150 + i * 5 + k, (ms, BLUE, TEAL)[(k + i) % 3], 0.0, bevel=False, buried=1.5)
    group('srednie')
    for i, (a, q, ln, L, r, ms) in enumerate(MID):
        crystal(polar(a, q), lean(a, ln, (-1) ** i * 9), L, r, 31 + i, ms, 0.12)
    # a skirt of small crystals round the foot, denser between the great ones
    group('male')
    rr = random.Random(5)
    for i in range(30):
        a = 12 * i + rr.uniform(-4, 4)
        if abs((a - 270 + 180) % 360 - 180) < 30 or abs((a - 90 + 180) % 360 - 180) < 28:
            continue
        crystal(polar(a, rr.uniform(20, 25)), lean(a, rr.uniform(25, 55), rr.uniform(-20, 20)), rr.uniform(6, 15), rr.uniform(0.9, 1.9), 60 + i, (BLUE, TEAL, BLUE, VIOLET)[i % 4], 0.0, bevel=False)


def heart():
    """The pale heart: a tall double-pointed crystal over the tunnel's chamber, held by a cradle of shards."""
    group('serce')
    c = Vector((HX, HY - 1, 31))
    n = 7
    prof = [(-13.5, 0.0), (-6, 4.4), (1.5, 6.3), (7, 4.9), (14.5, 0.0)]
    R = [[c + Vector((q * math.cos(2 * math.pi * (i + 0.5 * k) / n), q * math.sin(2 * math.pi * (i + 0.5 * k) / n), z)) for i in range(n)] for k, (z, q) in enumerate(prof)]
    for k in range(4):
        for i in range(n):
            j = (i + 1) % n
            m1, m2 = ('serce', 'serce2') if (i + k) % 3 else ('serce', 'serce')
            if k == 0:
                face(m2, [R[1][i], R[1][j], R[0][0]], c)
            elif k == 3:
                face(m1, [R[3][i], R[3][j], R[4][0]], c)
            else:
                j0 = (i + 1) % n
                face(m1, [R[k][i], R[k][j0], R[k + 1][i]], c)
                face(m2, [R[k][j0], R[k + 1][j0], R[k + 1][i]], c)
    group('kolyska')
    for i in range(6):        # the cradle: claws of ice bent in over the heart
        a = 60 * i + 30
        p0, p1, p2 = Vector(polar(a, 10.5, 12)), Vector(polar(a, 9.6, 24)), Vector(polar(a, 6.4, 35 + 3 * (i % 2)))
        if i in (3, 4):
            p1.z, p2 = 19, Vector(polar(a, 7.4, 25))
        limb('lod2', p0, p1, 2.2, 1.3, 5)
        limb('krawedz', p1, p2, 1.3, 0.0, 5)
    LIGHTS.append(((HX, HY - 12, 27), 9000, (0.55, 0.85, 1.0)))
    LIGHTS.append(((HX - 9, HY - 2, 46), 5000, (0.55, 0.85, 1.0)))
    LIGHTS.append(((HX + 9, HY + 6, 44), 4000, (0.55, 0.85, 1.0)))


# ---------------------------------------------------------------- the cave tunnel under the heart, the mound over it
TUN = [(-3.5, 6.6, 12.5), (1, 5.3, 10.5), (7, 5.2, 10.0), (12, 7.0, 11.5), (17, 9.0, 13.5), (23, 9.0, 13.5), (28, 7.0, 11.5), (34, 5.4, 10.0), (40, 5.3, 10.2), (45, 6.4, 12.0)]


def bend(y):
    return 1.6 * math.sin((y - 4) / 40 * 2 * math.pi)


def tunnel():
    group('tunel')
    rr = random.Random(21)
    prof = [(1.0, -0.4), (1.06, 0.28), (0.86, 0.62), (0.45, 0.9), (0.0, 1.04), (-0.45, 0.9), (-0.86, 0.62), (-1.06, 0.28), (-1.0, -0.4)]
    loops = []
    for y, w, h in TUN:
        loops.append([Vector((bend(y) + u * w * rr.uniform(0.94, 1.06), y + rr.uniform(-0.8, 0.8) * (0 < v), v * h * (rr.uniform(0.93, 1.05) if v > 0.5 else 1))) for u, v in prof])
    for k in range(len(loops) - 1):
        A, B = loops[k], loops[k + 1]
        mid = sum(A + B, Vector()) / (2 * len(A))
        for i in range(len(prof) - 1):
            m = ('grota', 'grota2', 'lod3', 'grota')[(i * 3 + k * 2) % 4]
            for t in ([A[i], A[i + 1], B[i]], [A[i + 1], B[i + 1], B[i]]):
                n = (t[1] - t[0]).cross(t[2] - t[0])
                cc = sum(t, Vector()) / 3
                poly(m, t if n.dot(mid - cc) > 0 else t[::-1])
    # glowing seams, crystals along the walls
    for i, (x, y, dx) in enumerate(((-5.9, 15.5, 1), (6.6, 24.5, -1), (-6.2, 25.5, 1), (6.2, 15, -1), (4.0, 6.0, -1), (-6.0, 34.5, 1))):
        crystal((x, y, 0), (dx * 0.35, 0.15, 1), 3.2 + (i % 3), 0.75, 300 + i, (TEAL, VIOLET, BLUE)[i % 3], 0.35, bevel=False, buried=0.6)
    for i in range(7):        # the heart's root comes through the chamber's roof
        a = 2 * math.pi * i / 7
        icicle((bend(20) + 2.6 * math.cos(a), 20 + 2.6 * math.sin(a), 13.6), 2.2 + 1.3 * (i % 3), 0.8, 'swiatlo' if i % 2 else 'zar_lodu', 4)
    LIGHTS.append(((0, 20, 9.0), 1500, (0.35, 0.72, 1.0)))
    LIGHTS.append(((0, 4, 7.0), 500, (0.35, 0.72, 1.0)))
    LIGHTS.append(((0, 38, 7.0), 450, (0.35, 0.72, 1.0)))
    # the mound: big broken blocks on both sides and over the roof, the cave's shell from outside
    group('kopiec')
    for i, (y, w, h) in enumerate(TUN[:-1]):
        y1, w1, h1 = TUN[i + 1]
        for s in (-1, 1):
            b0, b1 = bend(y), bend(y1)
            wi, wo = 1.12, rr.uniform(6.5, 9.5)
            top = max(h, h1)
            pts = [(b0 + s * w * wi, y - 0.8, -1.5), (b1 + s * w1 * wi, y1 + 0.8, -1.5), (b0 + s * (w + wo), y - 0.6, -1.5), (b1 + s * (w1 + wo), y1 + 0.6, -1.5),
                   (b0 + s * w * wi, y - 0.8, h * 0.45), (b1 + s * w1 * wi, y1 + 0.8, h1 * 0.45),
                   (b0 + s * (w * 0.92 + 0.5), y - 0.5, h * 0.72), (b1 + s * (w1 * 0.92 + 0.5), y1 + 0.5, h1 * 0.72),
                   (b0 + s * (w + wo * 0.6), y, top * rr.uniform(0.7, 0.95)), (b1 + s * (w1 + wo * 0.65), y1, top * rr.uniform(0.65, 0.95))]
            hull(('lod2', 'tafla2', 'lod3')[(i + (s > 0)) % 3], pts)
        q = [(bend(yy) + s * ww * 1.0, yy + dy, hh * zz) for (yy, ww, hh), dy in ((TUN[i], -0.7), (TUN[i + 1], 0.7)) for s in (-1, 1) for zz in (0.95,)]
        q += [(bend(yy) + u * ww, yy + dy, hh * 1.07 + rr.uniform(0.9, 2.4)) for (yy, ww, hh), dy in ((TUN[i], -0.7), (TUN[i + 1], 0.7)) for u in (-0.7, 0.7)]
        q += [(bend(yy), yy + dy, hh * 1.1) for (yy, ww, hh), dy in ((TUN[i], -0.7), (TUN[i + 1], 0.7))]
        if i in (0, len(TUN) - 2):        # the blocks over the mouths rise to a broken point
            q += [(bend(y) + 1.4, (y, y1)[i > 0] + (1.5 if i == 0 else -1.5), max(h, h1) * 1.1 + 5.2)]
        hull(('lod2', 'tafla2', 'lod3')[i % 3], q)
    # the front mouth: a pointed arch of shards, icicles in it; the same behind
    for y0, s in ((-4.5, -1), (46.0, 1)):
        for k, (a, L, r) in enumerate(((8, 15, 1.9), (24, 19, 2.1), (42, 15, 1.7), (-8, 14, 1.9), (-24, 17.5, 2.1), (-40, 16, 1.7))):
            sx = 1 if a > 0 else -1
            crystal((sx * (7.6 + abs(a) * 0.11), y0 + (k % 3) * 0.7 * -s, 0), (sx * math.sin(math.radians(abs(a) - 26)), 0.10 * s, 1), L, r, 330 + k + (s > 0) * 10, (BLUE, TEAL, BLUE)[k % 3], 0.0, bevel=k % 3 == 1)
        for k, (cx, h0, dx, L, r) in enumerate(((-6.4, 9.5, -0.5, 8.5, 1.3), (-3.9, 12.5, -0.28, 6.0, 1.1), (-1.4, 14.0, -0.08, 4.0, 0.9), (1.5, 14.0, 0.1, 4.6, 1.0), (4.2, 12.5, 0.3, 6.6, 1.2), (6.6, 9.5, 0.5, 9.0, 1.3))):
            crystal((bend(y0) + cx, y0 - 0.2 * s, h0), (dx, 0.22 * s, 1), L, r, 370 + k + (s > 0) * 10, (BLUE, VIOLET, TEAL)[k % 3], 0.0, bevel=False, buried=2.5)
        for k in range(7):
            u = -0.72 + 0.24 * k
            w, h = (6.6, 12.5) if s < 0 else (6.4, 12.0)
            icicle((bend(y0) + u * w, y0 + 0.9 * -s, h * (1.05 - 0.55 * u * u)), 1.5 + 1.3 * ((k * 2) % 3), 0.42, 'krawedz' if k % 2 else 'nieb')


# ---------------------------------------------------------------- the burst sheet: plates, ramps, platforms
def slab(out, th, seed, top='tafla', side=None, frost=0.8, shrink=0.93):
    """A plate of lake ice: `out` is its flat top's outline (3D, walkable); broken sides in two blue bands under it."""
    rr = random.Random(seed)
    out = [Vector(p) for p in out]
    c = sum(out, Vector()) / len(out)
    n = Vector()
    for i in range(len(out)):
        n += (out[i] - c).cross(out[(i + 1) % len(out)] - c)
    n.normalize()
    if n.z < 0:
        out, n = out[::-1], -n
    poly(top, out)
    A = [c + (p - c) * rr.uniform(0.985, 1.03) - n * th * rr.uniform(0.3, 0.48) for p in out]
    B = [c + (p - c) * shrink * rr.uniform(0.94, 1.02) - n * th * rr.uniform(0.9, 1.12) for p in out]
    m = c - n * th * 0.5
    for i in range(len(out)):
        j = (i + 1) % len(out)
        for (P, Q, mm) in ((out, A, ('tafla2', 'krawedz')[i % 3 == 0]), (A, B, side or ('lod2', 'lod3')[(i + seed) % 2])):
            for t in ([P[i], P[j], Q[i]], [P[j], Q[j], Q[i]]):
                face(mm, t, m)
    poly('lod3', B[::-1])
    if frost:        # wind-packed snow on the plate, off its edges
        q = [c + (p - c) * frost * rr.uniform(0.86, 1.06) + n * 0.1 for p in out]
        poly('snieg2' if seed % 3 == 0 else 'snieg', q)


def way(a, b, w, th, seed, w1=None, frost=0.8, ends=1.6):
    """A walkable plate from a to b (the middle of its top), jagged along both edges."""
    rr = random.Random(seed)
    a, b = Vector(a), Vector(b)
    d = (b - a)
    s = Vector((d.y, -d.x, 0)).normalized()
    w1 = w1 or w
    k = max(3, int(d.length / 6))
    L, Q = [], []
    for i in range(k + 1):
        t = i / k
        p = a.lerp(b, t)
        ww = (w + (w1 - w) * t) / 2
        e = d.normalized() * (rr.uniform(-1.6, 1.6) if 0 < i < k else 0)
        L.append(p + e + s * ww * rr.uniform(0.95, 1.25))
        Q.append(p + e - s * ww * rr.uniform(0.95, 1.25))
    mida, midb = a - d.normalized() * ends, b + d.normalized() * ends
    slab(L + [midb] + Q[::-1] + [mida], th, seed, frost=frost)


def deck(x, y, z, r, th, seed, tilt=(0, 0), frost=0.8, n=9, ry=None):
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.25, 0.25)) / n
        q = rr.uniform(0.9, 1.15)
        u, v = r * q * math.cos(a), (ry or r) * q * math.sin(a)
        pts.append((x + u, y + v, z + u * tilt[0] + v * tilt[1]))
    slab(pts, th, seed, frost=frost)


def stack(x, y, r, h, seed, n=6):
    """A pier of broken blocks from the ice up to h."""
    rr = random.Random(seed)
    z = -1.5
    k = 0
    while z < h - 0.3:
        t = min(h, z + rr.uniform(3.2, 5.2))
        if h - t < 1.4:
            t = h
        q = ngon(x + rr.uniform(-0.12, 0.12) * r, y + rr.uniform(-0.12, 0.12) * r, r * (1.12 - 0.25 * max(0, z) / max(h, 1)), r * (1.12 - 0.25 * max(0, z) / max(h, 1)), n, rr, rr.uniform(0, 1), 0.16)
        prism(('lod2', 'lod3', 'tafla2')[(k + seed) % 3], q, z, t, rr.uniform(0.86, 1.02), rr, 0.0)
        z = t - 0.05
        k += 1


SHIP = Matrix.Translation(Vector((-51, 8, 5.4))) @ Euler((-0.13, -0.09, -2.5), 'XYZ').to_matrix().to_4x4() @ Matrix.Scale(1.25, 4)
BENDW = Vector((-33, 42, 14.6))
P1, P2, P3 = Vector((49, -9, 8)), Vector((45, 29, 17)), Vector((3, 53, 22))
PROW = Vector((25.5, -4.5, 25.5))
SHIP_IN = SHIP @ Vector((-15.4, 0.3, 5.05))
SHIP_OUT = SHIP @ Vector((0.5, 6.1, 5.05))


def plates():
    group('rampy')
    way((21.5, -26, 0.05), (42, -13.2, 8), 9.5, 2.4, 401)
    way((49.7, -1.5, 8), (47.3, 21.5, 17), 9.5, 2.6, 402)
    way((41.5, 34, 17), (10, 53.5, 22), 9.5, 2.6, 403)
    way((-3.5, 53, 22), BENDW, 9.0, 2.6, 404, ends=1.0)
    way(BENDW, SHIP_IN, 9.0, 2.6, 404, ends=1.0)
    way((-30, -34, 0.05), SHIP_OUT, 9.0, 2.4, 405, ends=1.0)
    group('dziob')         # the lookout: one long plate thrown up over the plaza's edge
    way((42, 27.5, 17), PROW, 12.5, 3.2, 406, w1=8.0, ends=4.2)
    crystal((33.5, 11, 0), (-0.10, -0.16, 1), 22.5, 3.3, 407, TEAL, 0.2)
    crystal((38, 18, 0), (-0.05, -0.12, 1), 19.0, 2.8, 408, BLUE, 0.2)
    crystal((29.5, 5.5, 0), (-0.05, -0.18, 1), 23.4, 2.3, 409, BLUE, 0.2)
    crystal((41.5, 10, 0), (0.02, 0.2, 1), 14, 1.9, 410, VIOLET, 0.0, bevel=False)
    # a broken rim on the lookout's end: low shards to lean on
    d = (PROW - Vector((42, 27.5, 17))).normalized()
    s = Vector((d.y, -d.x, 0))
    for k, u in enumerate((-3.6, -2.0, 1.9, 3.7)):
        crystal(PROW + s * u + d * (2.2 - abs(u) * 0.55) - Vector((0, 0, 0.3)), (d.x * 0.3 + s.x * 0.1 * u, d.y * 0.3 + s.y * 0.1 * u, 1), 2.4 + (k % 2) * 0.9, 0.55, 420 + k, BLUE, 0.0, bevel=False, buried=0.3)
    group('pomosty')
    deck(49, -9, 8, 8.8, 2.8, 411)
    deck(45, 29.5, 17, 9.3, 3.0, 412)
    deck(-33, 42, 14.65, 5.6, 2.6, 414)
    deck(4, 53.5, 22, 8.8, 3.0, 413, ry=8.0)
    group('filary')
    stack(49.5, -9, 6.6, 5.3, 431, 7)
    stack(49, 9, 4.6, 9.2, 432)
    stack(46, 29.5, 7.0, 14.2, 433, 7)
    stack(29, 43, 4.4, 16.0, 434)
    stack(-10.5, 53, 4.2, 18.0, 435)
    stack(15, 53, 4.2, 18.4, 436)
    stack(-18.5, 47.5, 3.8, 15.4, 437)
    stack(-33.5, 41, 4.4, 12.2, 439)
    stack(-33.5, -15, 3.6, 3.6, 438)
    # plates thrown up round the eruption, leaning on each other
    group('kra')
    for i, (x, y, rx, ry, z, tx, ty) in enumerate((
            (18, -9, 6.5, 5, 3.0, -0.35, 0.42), (-19, -8, 7, 5, 3.4, 0.40, 0.45), (24, 6, 5, 7, 6.0, -0.75, 0.1), (-25.5, 3, 4.5, 6, 5.0, 0.70, 0.12),
            (59, 8, 5, 8, 4.0, -0.62, 0.05), (56.5, 41, 6, 6, 4.6, -0.5, -0.45), (31, 55, 8, 5, 5.0, 0.1, -0.7), (-20, 57.5, 8, 5, 4.6, 0.05, -0.62), (-46, 37, 6, 6, 4.2, 0.5, -0.35),
            (-60.5, 25, 5, 7, 3.6, 0.55, -0.15), (60, -24, 5, 5, 2.4, -0.45, 0.2), (-47, -21, 6, 4, 1.8, 0.25, 0.32), (13, 60.5, 5, 4, 2.2, 0.1, -0.5))):
        deck(x, y, z, rx, 2.2, 450 + i, (tx, ty), 0.72 if i % 2 else 0, 7, ry)
        prism(('lod2', 'lod3')[i % 2], ngon(x, y, rx * 0.7, ry * 0.7, 6, random.Random(i), 0.4), -1.5, max(1.0, z - 1.8), 0.8, random.Random(i), 0.5)


# ---------------------------------------------------------------- the ice underfoot: cracks, clear windows, frost
def crack(pts, w, seed, z=0.05):
    rr = random.Random(seed)
    P = [Vector((x, y, z)) for x, y in pts]
    fine = [P[0]]
    for a, b in zip(P, P[1:]):
        k = max(1, int((b - a).length / 5))
        s = Vector((-(b - a).y, (b - a).x, 0)).normalized()
        for i in range(1, k + 1):
            fine.append(a.lerp(b, i / k) + s * rr.uniform(-0.9, 0.9))
    A, B, C, D = [], [], [], []
    for i, p in enumerate(fine):
        d = (fine[min(i + 1, len(fine) - 1)] - fine[max(0, i - 1)]).normalized()
        s = Vector((-d.y, d.x, 0))
        t = w * (1 - i / (len(fine) - 1)) ** 0.7 * rr.uniform(0.75, 1.2) + 0.03
        A.append(p + s * t)
        B.append(p - s * t)
        C.append(p + s * (t * 1.7 + 0.12) - Vector((0, 0, 0.0015)))
        D.append(p - s * (t * 1.7 + 0.12) - Vector((0, 0, 0.0015)))
    strip('babel', D, C, closed=False)
    strip('glebia', B, A, closed=False)


def fish(x, y, L, yaw, z=0.12):
    c, s = math.cos(yaw), math.sin(yaw)
    P = [(0.5, 0), (0.34, 0.12), (0.08, 0.17), (-0.2, 0.09), (-0.33, 0.04), (-0.5, 0.17), (-0.43, 0), (-0.5, -0.17), (-0.33, -0.04), (-0.2, -0.09), (-0.05, -0.16), (0.02, -0.27), (0.12, -0.16), (0.34, -0.11)]
    poly('ryba', [(x + L * (u * c - v * s), y + L * (u * s + v * c), z) for u, v in P])


def window(x, y, rx, ry, seed, fishes, rz=0.0):
    """Clear ice swept free of snow: the dark lake under it, fish held in mid-turn, columns of frozen bubbles."""
    rr = random.Random(seed)
    n = 13
    q = [(math.cos(2 * math.pi * i / n) * rr.uniform(0.85, 1.12), math.sin(2 * math.pi * i / n) * rr.uniform(0.85, 1.12)) for i in range(n)]
    c, s = math.cos(rz), math.sin(rz)

    def at(u, v, k=1.0):
        u, v = u * rx * k, v * ry * k
        return (x + u * c - v * s, y + u * s + v * c)
    O = [(*at(u, v, 1.13), 0.07) for u, v in q]
    I = [(*at(u, v), 0.08) for u, v in q]
    strip('tafla', O, I)
    poly('glebia', I)
    for u, v, L, yaw in fishes:
        fish(*at(u, v), L, yaw + rz)
    for k in range(4):
        u, v = rr.uniform(-0.6, 0.6), rr.uniform(-0.55, 0.55)
        for j in range(4):
            r = rr.uniform(0.22, 0.6) * (1 - 0.12 * j)
            px, py = at(u + 0.07 * j, v + 0.11 * j)
            poly('babel', [(px + r * math.cos(2 * math.pi * i / 6), py + r * math.sin(2 * math.pi * i / 6), 0.15 + 0.01 * j) for i in range(6)])


def floor():
    group('tafla')
    for i, (pts, w) in enumerate((
            ([(-9, -10), (-13, -24), (-10, -40), (-16, -56)], 0.55), ([(10, -10), (14, -30), (22, -44), (24, -62)], 0.5), ([(20, -13), (36, -28), (56, -40)], 0.5),
            ([(-22, -10), (-36, -26), (-45, -46)], 0.5), ([(-13, -24), (-24, -36), (-28, -56)], 0.32), ([(14, -30), (4, -44), (-2, -58)], 0.26), ([(36, -28), (38, -44), (46, -56)], 0.3),
            ([(30, 40), (46, 48), (58, 56)], 0.5), ([(-26, 34), (-44, 48), (-60, 52)], 0.5), ([(-24, 6), (-30, -10), (-58, -18)], 0.4), ([(-9, -10), (0, -20), (11, -24)], 0.24))):
        crack(pts, w, 500 + i, 0.035 + 0.003 * i)
    window(17, -47, 8.5, 5.5, 520, ((-0.35, 0.15, 5.2, 0.5), (0.35, -0.2, 3.4, 2.7), (0.2, 0.5, 2.2, 0.2)), 0.35)
    window(-21, -47, 9.5, 6.0, 521, ((0.0, 0.0, 9.0, 2.6), (0.55, 0.4, 2.4, 0.9), (-0.55, -0.35, 2.6, 0.4)), -0.3)
    window(42, -46, 7.0, 6.0, 522, ((0.1, 0.2, 4.0, 1.2), (-0.3, -0.35, 3.0, 4.0)), 0.2)
    window(-3, -29, 6.0, 3.8, 523, ((-0.1, 0.0, 4.2, -0.3), (0.5, 0.35, 1.9, 0.8)), 0.15)


# ---------------------------------------------------------------- the unborn
def arm(sh, el, hd, r, fingers, seed):
    """A heavy arm of rough crystal: shoulder, elbow, hand; the fingers are shards pressed on the ice."""
    rr = random.Random(seed)
    sh, el, hd = Vector(sh), Vector(el), Vector(hd)
    limb('zyw3', sh, el, r * 0.8, r * 0.62, 5)
    rock('zyw2', el, (r * 0.95, r * 0.95, r * 0.95), seed + 1, 9)
    for k, (t, q, m) in enumerate(((0.28, 0.82, 'zyw'), (0.62, 1.02, 'zyw2'), (0.95, 1.0, 'zyw'))):        # the forearm: rough lumps, wider to the wrist
        rock(m, el.lerp(hd, t), (r * q, r * q, r * q * 1.25), seed + 40 + k, 11)
    limb('zyw3', el, hd, r * 0.6, r * 0.8, 5)
    d = (hd - el).normalized()
    s = d.cross(Vector((0, 0, 1)))
    s = s.normalized() if s.length > 0.1 else Vector((1, 0, 0))
    rock('zyw2', hd + d * r * 0.3, (r * 1.1, r * 1.1, r * 0.8), seed + 2, 10)
    for k in range(4):
        b = hd + d * r * 0.7 + s * (k - 1.5) * r * 0.55
        limb('zyw' if k % 2 else 'zyw2', b, b + (d if fingers == 'up' else Vector((d.x, d.y, -0.6)).normalized()) * r * 1.5 + s * (k - 1.5) * r * 0.25, r * 0.32, 0.05, 4)
    crystal(el, (el - hd) + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 1)), r * 2.2, r * 0.4, seed + 3, TEAL, 0.0, False, 5, 0.3)


def unborn(x, y, z, rz, s, seed, tilt=(0, 0), arms=('down', None), sink=0.0):
    """A half-formed ice elemental stuck in the ice from the waist: rough shoulders, a bowed head, dark dead eyes."""
    with place((x, y, z), rz=rz, rx=tilt[0], ry=tilt[1]):
        with scaled(s):
            z0 = -sink
            hull('zyw3', [(sx * q, yy, zz + z0) for sx in (-1, 1) for q, yy, zz in ((2.2, -0.8, -1.5), (2.4, 1.9, -1.5), (3.5, -1.0, 4.4), (3.9, 2.0, 5.0), (2.2, 1.6, 7.0), (2.0, -0.9, 6.4))])
            for k, (cx, cz, w, h, m) in enumerate(((-1.65, 5.2, 1.75, 1.35, 'zyw'), (1.6, 5.35, 1.8, 1.25, 'zyw'), (-1.2, 3.3, 1.35, 1.2, 'zyw2'), (1.35, 3.4, 1.3, 1.25, 'zyw'), (0.1, 1.7, 1.5, 1.2, 'zyw'), (-1.8, 0.8, 1.0, 1.3, 'zyw2'), (1.9, 0.9, 1.0, 1.2, 'zyw2'))):
                rock(m, (cx, -1.75, cz + z0), (w * 1.12, 1.2, h * 1.12), seed + 60 + k, 12)        # the chest: broken plates of ice
            crystal((0.05, -1.9, 4.4 + z0), (0.05, -0.55, 1), 2.6, 0.55, seed + 70, TEAL, 0.0, False, 5, 0.6)
            for sx in (-1, 1):
                rock('zyw2', (sx * 4.5, 0.1, 6.0 + z0), (2.3, 2.1, 1.9), seed + sx, 11)
                for k in range(3):
                    crystal((sx * (3.9 + 0.8 * k), 0.4, 7.0 - 0.4 * k + z0), (sx * (0.25 + 0.33 * k), 0.25 + 0.1 * k, 1), 3.4 - 0.6 * k, 0.62, seed + 10 + k, (BLUE, TEAL)[k % 2], 0.0, False, 5, 0.4)
            for k, (bx, bz, L) in enumerate(((-2.4, 6.6, 5.2), (0.2, 6.9, 6.4), (2.5, 6.4, 4.8), (-1.0, 4.6, 4.4), (1.5, 4.4, 4.2))):        # splinters down its back
                crystal((bx, 1.3, bz + z0), (bx * 0.14, 0.75, 1), L, 0.85, seed + 50 + k, (BLUE, TEAL, BLUE, VIOLET, BLUE)[k], 0.0, False, 5, 0.6)
            # the head, bowed: brow, cheeks, jaw, dark eyes, a crown of splinters
            with place((0, -1.9, 7.6 + z0), rx=0.28):
                hull('zyw', [(sx * q, yy, zz) for sx in (-1, 1) for q, yy, zz in ((1.0, 1.0, 0.0), (1.35, 1.0, 1.9), (0.7, -1.1, 0.3), (0.75, -0.9, -0.5), (1.25, -0.6, 1.25), (0.8, 0.3, 2.6))])
                hull('zyw2', [(sx * q, yy, zz) for sx in (-1, 1) for q, yy, zz in ((1.5, -0.65, 1.75), (0.1, -1.45, 1.45), (0.1, -1.0, 2.15), (1.35, 0.2, 2.35))])
                for sx in (-1, 1):
                    box('mrok', (sx * 0.6, -0.86, 1.0), (0.6, 0.42, 0.17), (0, sx * 0.38, sx * -0.35))
                for k, sx in enumerate((-0.9, 0.0, 0.9)):
                    crystal((sx, 0.5, 2.1), (sx * 0.45, 0.35, 1), 2.6 + (k == 1) * 1.1, 0.5, seed + 20 + k, BLUE, 0.0, False, 5, 0.3)
            for sx, kind in zip((-1, 1), arms):
                if kind == 'down':
                    arm((sx * 4.7, -0.3, 5.6 + z0), (sx * 6.6, -2.2, 3.9), (sx * 5.4, -5.4, 0.9), 1.25, 'down', seed + 30)
                elif kind == 'up':
                    arm((sx * 4.7, -0.3, 5.8 + z0), (sx * 7.4, -1.4, 7.4 + z0), (sx * 6.6, -2.6, 11.4 + z0), 1.2, 'up', seed + 30)


def collar(x, y, r, seed, n=7, skip=()):
    """Broken ice pushed up round something that comes out of it."""
    rr = random.Random(seed)
    for i in range(n):
        if i in skip:
            continue
        a = 2 * math.pi * i / n + rr.uniform(-0.2, 0.2)
        c = Vector((x + r * math.cos(a), y + r * math.sin(a), 0))
        d = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-d.y, d.x, 0))
        w, h = rr.uniform(1.2, 2.2), rr.uniform(1.2, 2.8)
        hull(('tafla', 'lod2', 'tafla2')[i % 3], [c - s * w - d * 0.8 - Vector((0, 0, 0.5)), c + s * w - d * 0.8 - Vector((0, 0, 0.5)), c - s * w * 0.8 + d * 1.3 + Vector((0, 0, h)), c + s * w * 0.6 + d * 1.5 + Vector((0, 0, h * 0.8)),
                                                      c - s * w + d * 0.7 - Vector((0, 0, 0.5)), c + s * w + d * 0.7 - Vector((0, 0, 0.5)), c - s * w * 0.8 + d * 2.0 + Vector((0, 0, h * 0.8)), c + s * w * 0.6 + d * 2.2 + Vector((0, 0, h * 0.6))])


def elementals():
    group('nienarodzone')
    unborn(-21.5, -12.5, 0, 0.35, 1.6, 600, (-0.10, 0.10), ('up', 'down'))
    unborn(22.0, -11.5, 0.5, -0.45, 1.35, 640, (0.05, -0.14), ('down', None), 1.0)
    group('nienarodzone2')
    unborn(-57.5, -33, 0, 1.0, 1.45, 680, (0.0, 0.12), ('up', 'down'), 1.2)
    unborn(58.5, -45, 0, -0.9, 1.0, 720, (0.08, -0.1), ('down', None), 0.6)
    collar(-57.5, -33, 7.4, 700, 7, (5, 6))
    collar(-21.5, -11.5, 8.6, 701, 7, (4, 5))
    collar(22, -10.5, 7.4, 702, 7, (3, 4))
    # one that got no further than a hand
    arm((34, -53.5, -2), (34.6, -54, 1.2), (33.6, -54.6, 5.6), 1.25, 'up', 760)
    collar(34.3, -54, 2.9, 703, 6)
    # another shut in the side of a clear block, head and one shoulder out
    prism('lod2', ngon(50, 52, 7, 5.5, 6, random.Random(8), 0.3), -1.5, 11.5, 0.72, random.Random(9), 1.2)
    unborn(49.5, 48.6, 2.4, 0.2, 1.15, 780, (0.12, 0.2), (None, 'down'), 0.8)


def pillars():
    """Shards that seem to float: each sits on the point of a slender ice pillar."""
    group('odlamki')
    for i, (x, y, h, s, ms) in enumerate(((-37, -50, 13, 2.9, TEAL), (-31, -59, 8, 2.0, BLUE), (52, -58, 11, 2.5, VIOLET), (62, -10, 15, 3.0, BLUE), (-63, 3, 12, 2.6, VIOLET), (-56, 46, 14, 3.0, BLUE), (30, -62, 6.5, 1.7, TEAL),
                                          (62, 28, 10, 2.3, TEAL), (-64, -16, 8, 1.9, TEAL))):
        rr = random.Random(800 + i)
        k1, k2 = Vector((x + rr.uniform(-0.9, 0.9), y + rr.uniform(-0.6, 0.6), h * 0.38)), Vector((x + rr.uniform(-0.5, 0.5), y, h * 0.72))
        limb('lod3', (x + rr.uniform(-1, 1), y, -1), k1, s * 0.62, s * 0.36, 6)
        limb('lod2', k1 - Vector((0, 0, 0.3)), k2, s * 0.38, s * 0.24, 6)
        limb('nieb', k2 - Vector((0, 0, 0.3)), (x, y, h + 0.6), s * 0.26, s * 0.13, 6)
        c = Vector((x, y, h))
        a = rr.uniform(-0.25, 0.25)
        d = Vector((math.sin(a), rr.uniform(-0.15, 0.15), 1)).normalized()
        N = 6
        M = frame(c, d, rr.uniform(0, 1))
        lo, hi = M @ Vector((0, 0, 0)), M @ Vector((s * 0.2, 0, s * 2.9))
        R1 = [M @ Vector((s * math.cos(2 * math.pi * k / N), s * 0.85 * math.sin(2 * math.pi * k / N), s * (1.25 + 0.2 * (k % 2)))) for k in range(N)]
        mid = M @ Vector((0, 0, s * 1.4))
        for k in range(N):
            face(ms[(k * 2 + 1) % 3], [R1[k], R1[(k + 1) % N], lo], mid)
            face(ms[(k * 2) % 3] if k % 3 else 'krawedz', [R1[k], R1[(k + 1) % N], hi], mid)
        collar(x, y, s * 0.7, 830 + i, 5)
    # the way in: two pairs of leaning crystals
    group('brama')
    for i, (x, y, dx, L, r, ms) in enumerate(((-11, -60, -0.16, 21, 2.5, BLUE), (-14.5, -57.5, -0.42, 13, 1.8, TEAL), (-13.0, -63, -0.6, 8, 1.3, VIOLET), (11.5, -60, 0.20, 18, 2.4, TEAL), (15, -58, 0.45, 11.5, 1.7, BLUE), (13.5, -63, 0.6, 7, 1.2, BLUE))):
        crystal((x, y, 0), (dx, -0.06, 1), L, r, 850 + i, ms, 0.16, bevel=i % 3 != 2)
    collar(-12, -60, 3.6, 860, 6)
    collar(12.5, -60, 3.6, 861, 6)
    group('zaspy')
    for i, (x, y, L, W, h, rz) in enumerate(((-46, -57, 11, 5, 2.6, 0.12), (46, -63, 10, 4, 2.2, -0.1), (62, -34, 8, 4, 2.4, 1.4), (-62, -46, 8, 4, 2.2, 1.2), (-52, 55, 10, 5, 3, -0.6), (58, 52, 9, 5, 2.8, 0.7), (-23, -63.5, 7, 3, 1.5, 0.1))):
        drift(x, y, L, W, h, rz, 880 + i, 'snieg' if i % 3 else 'snieg2')


# ---------------------------------------------------------------- the cog in the ice
ST = [(-14.5, 3.5, 1.6, 9.6), (-11, 4.7, 0.5, 8.6), (-6, 5.3, 0.1, 7.7), (-2.4, 5.5, 0.0, 7.4), (3.4, 5.4, 0.0, 7.5), (8, 4.6, 0.4, 8.2), (12, 2.9, 1.5, 9.6), (15.2, 0.35, 3.2, 11.6)]
DK = 5.0


def ship():
    global XF
    old = XF
    XF = XF @ SHIP
    group('statek')
    prof = [(0.0, 0.0), (0.55, 0.10), (0.84, 0.34), (0.97, 0.62), (1.0, 0.82), (1.0, 1.0)]
    gap = lambda i, s: s > 0 and i == 3        # the open rail amidships, on the plaza's side
    for s in (-1, 1):
        L = []
        for x, w, kz, gz in ST:
            L.append([Vector((x + (0.5 * v * v * (1 if x > 11 else 0)), s * u * w, kz + (gz - kz) * v)) for u, v in prof])
        for i in range(len(ST) - 1):
            for k in range(5):
                q = [L[i][k], L[i + 1][k], L[i + 1][k + 1], L[i][k + 1]]
                if k == 4 and gap(i, s):
                    continue
                if gap(i, s) and k == 3:
                    for v in (2, 3):
                        q[v] = Vector((q[v].x, q[v].y, DK + 0.05))
                m = ('burta', 'drewno', 'deski', 'drewno', 'pas')[k]
                c = Vector((q[0].x, 0, 4))
                face(m, [q[0], q[1], q[2]], c)
                face(m, [q[0], q[2], q[3]], c)
            # the bulwark's inside and its cap
            if not gap(i, s):
                a, b = L[i][5], L[i + 1][5]
                wa, wb = max(0.05, abs(a.y) - 0.45), max(0.05, abs(b.y) - 0.45)
                q = [Vector((a.x, s * wa, DK - 0.1)), Vector((b.x, s * wb, DK - 0.1)), Vector((b.x, s * wb, b.z)), Vector((a.x, s * wa, a.z))]
                n = (q[1] - q[0]).cross(q[2] - q[0])
                poly('drewno', q if n.y * -s > 0 else q[::-1])
                hull('burta', [a + Vector((0, s * 0.2, z)) for z in (0, 0.35)] + [b + Vector((0, s * 0.2, z)) for z in (0, 0.35)] + [Vector((a.x, s * (wa - 0.12), a.z + z)) for z in (0, 0.35)] + [Vector((b.x, s * max(0, wb - 0.12), b.z + z)) for z in (0, 0.35)])
    # the stern is broken open: the walk comes in here
    x, w, kz, gz = ST[0]
    hull('drewno', [(x - dx, sy * u * w, z) for sy in (-1, 1) for dx in (0, 0.5) for u, z in ((0.2, kz + 0.2), (0.82, 3.6), (0.93, DK - 0.1))])
    for sy in (-1, 1):
        hull('burta', [(x + dx, sy * (w - dy), z) for dx in (-0.5, 0.4) for dy in (0, 0.9) for z in (DK - 1.4, gz + 0.6)])
    # deck boards
    for i in range(len(ST) - 1):
        a, b = ST[i], ST[i + 1]
        wa, wb = max(0.1, a[1] - 0.4), max(0.1, b[1] - 0.4)
        if i in (3,):
            wb, wa = wb + 0.45, wa + 0.45
        k = 5
        for j in range(k):
            u0, u1 = -1 + 2 * j / k, -1 + 2 * (j + 1) / k
            poly('deski' if (j + i) % 2 else 'drewno', [(a[0], u0 * wa, DK), (b[0], u0 * wb, DK), (b[0], u1 * wb, DK), (a[0], u1 * wa, DK)])
    # keel, stem post curling up, the lantern sitting on it
    pts = [(-15, 0, 0.9), (-6, 0, -0.5), (6, 0, -0.5), (12.5, 0, 0.8), (15.6, 0, 3.4), (16.8, 0, 8.0), (17.2, 0, 13.2)]
    for a, b in zip(pts, pts[1:]):
        beam('burta', a, b, 0.8, 0.8)
    with place((17.2, 0, 14.5), ry=0.10, rx=0.1):
        lamp()
    LIGHTS.append((tuple(XF @ Vector((17.6, 1.8, 14.6))), 1500, (1.0, 0.6, 0.28)))
    # the deckhouse with a lit window, its roof under snow
    boxr('drewno', 6.2, 10.6, -2.6, 1.9, DK, DK + 4.2)
    hull('pas', [(x, y, z) for x in (5.6, 11.1) for y, z in ((-3.2, DK + 4.0), (2.5, DK + 4.0), (-0.35, DK + 6.0), (-3.2, DK + 4.35), (2.5, DK + 4.35))])
    hull('snieg', [(x, y, z) for x in (5.9, 10.9) for y, z in ((-3.0, DK + 4.4), (2.2, DK + 4.45), (-0.35, DK + 6.0), (-0.35, DK + 6.6), (-1.8, DK + 5.75), (1.3, DK + 5.75))])
    boxr('burta', 7.1, 9.7, 1.8, 2.05, DK + 1.5, DK + 3.4)
    boxr('ogien', 7.4, 8.3, 1.85, 2.12, DK + 1.8, DK + 3.1)
    boxr('ogien', 8.5, 9.4, 1.85, 2.12, DK + 1.8, DK + 3.1)
    boxr('burta', 6.0, 6.25, -1.5, 0.4, DK, DK + 3.4)
    LIGHTS.append((tuple(XF @ Vector((8.4, 4.0, DK + 2.4))), 260, (1.0, 0.6, 0.28)))
    # the mast, snapped halfway; the upper part lies along the deck's far side with the furled sail
    limb('burta', (1.4, -1.2, 1), (0.6, -1.4, 17.5), 0.62, 0.46, 8)
    for k in range(4):
        limb('deski', (0.6 + 0.25 * math.cos(k * 1.6), -1.4 + 0.25 * math.sin(k * 1.6), 17.2), (0.6 + 0.3 * math.cos(k * 1.6), -1.4 + 0.3 * math.sin(k * 1.6), 18.6 + 0.5 * (k % 3)), 0.2, 0.0, 4)
    for z in (9.5, 14.0):
        cyl('metal', (0.95 - (z - 9.5) * 0.05, -1.32, z), 0.68, 0.35, 8)
    limb('burta', (-12.5, -2.9, DK + 0.6), (4.6, -3.6, DK + 0.9), 0.42, 0.36, 7)
    for k in range(6):
        t = -11.2 + k * 2.3
        rock('zagiel', (t, -3.0 - 0.04 * k, DK + 1.2), (1.45, 0.95, 0.78), 900 + k, 10)
        if k < 5:
            cyl('lina', (t + 1.15, -3.05, DK + 1.15), 0.92, 0.22, 7, None, (0, math.pi / 2, 0))
    rock('snieg', (-6.5, -3.2, DK + 1.75), (3.6, 0.8, 0.5), 910, 10, flat=0.2)
    # fish barrels, a heap of stiff net, a coil of rope
    for k, (bx, by, h) in enumerate(((3.8, -1.2, 2.5), (4.9, 3.0, 2.3), (12.2, 0.4, 2.0))):
        M = mtx((bx, by, DK))
        hull('deski', [(q * math.cos(a), q * math.sin(a), z) for a in [i * math.pi / 4 for i in range(8)] for q, z in ((0.8, 0), (1.0, h / 2), (0.8, h))], M)
        for z in (0.2, 0.8):
            hull('metal', [(0.94 * math.cos(a), 0.94 * math.sin(a), h * z + dz) for a in [i * math.pi / 4 for i in range(8)] for dz in (-0.12, 0.12)], M)
    rock('siec', (-6.5, 4.0, DK + 0.4), (1.7, 0.9, 1.0), 920, 12, flat=0.3)
    rock('snieg2', (-6.7, 4.1, DK + 1.0), (1.0, 0.6, 0.5), 921, 9, flat=0.3)
    for k in range(3):
        cyl('lina', (4.6, 0.9 - 0.02 * k, DK + 0.18 * k), 0.8 - 0.1 * k, 0.18, 8)
    # icicles along the rail
    for k in range(13):
        t = -13 + k * 2.2
        if -3.4 < t < 4:
            continue
        i = max(j for j in range(len(ST)) if ST[j][0] <= t)
        a, b = ST[i], ST[min(i + 1, len(ST) - 1)]
        f = (t - a[0]) / max(0.01, b[0] - a[0])
        icicle((t, a[1] + (b[1] - a[1]) * f + 0.12, a[3] + (b[3] - a[3]) * f + 0.05), 1.2 + 1.1 * ((k * 5) % 3), 0.26, 'krawedz' if k % 2 else 'nieb')
    XF = old
    # what lifted it: crystals through the ice under the keel, the sheet broken round the hull
    group('pod_statkiem')
    for i, (x, y, dx, dy, L, r, ms) in enumerate(((-37, 9, 0.05, 0.0, 8.5, 2.9, TEAL), (-45, 4, -0.05, 0.05, 8.5, 3.0, BLUE), (-51, 7, 0.0, 0.0, 8.0, 2.7, VIOLET), (-44, 14, 0.0, 0.1, 9.5, 2.8, BLUE),
                                                  (-51, -4.5, -0.10, -0.55, 11, 1.7, BLUE), (-56, 9.5, -0.65, 0.35, 15, 2.1, TEAL), (-49, 17.5, -0.35, 0.55, 17, 2.3, VIOLET), (-61.0, -2, -0.7, -0.3, 9, 1.4, VIOLET),
                                                  (-33, 3.5, 0.28, -0.42, 7.5, 1.5, TEAL), (-41, 21, 0.05, 0.5, 13, 1.8, TEAL), (-55, -7, -0.35, -0.6, 7, 1.2, TEAL))):
        crystal((x, y, 0), (dx, dy, 1), L, r, 930 + i, ms, 0.2, bevel=r > 1.8)
    for i, (x, y, r, h) in enumerate(((-40, 3, 4.6, 5.0), (-49, 1, 4.6, 5.6), (-37, 15, 4.4, 5.0), (-50, 12, 4.8, 5.8), (-57, -1, 3.2, 3.2), (-31, 13, 3.0, 4.0))):
        rr = random.Random(950 + i)
        prism(('tafla2', 'lod2', 'lod3')[i % 3], ngon(x, y, r, r * 0.85, 6, rr, 0.3 * i, 0.2), -1.5, h, 0.8, rr, 0.8)


def lamp():
    box('ogien', (0, 0, 0), (1.15, 1.15, 1.5))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (dx * 0.66, dy * 0.66, 0), (0.18, 0.18, 1.7))
    box('metal', (0, 0, -0.95), (1.6, 1.6, 0.3))
    cyl('metal', (0, 0, 0.82), 1.15, 0.75, 4, 0.2, (0, 0, math.pi / 4))
    cyl('snieg', (0, 0, 1.45), 0.5, 0.35, 5, 0.15)


def build_scene():
    crystals()
    heart()
    tunnel()
    plates()
    floor()
    elementals()
    pillars()
    ship()


# ---------------------------------------------------------------- the render's surroundings (not in the GLB)
def figure(x, y, z, yaw):
    with place((x, y, z), rz=yaw):
        boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
        boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
        boxr('c_man2', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        boxr('c_man2', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
        boxr('c_man2', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


def walker(x, y, yaw, s):
    """An ice elemental that has got out (render only)."""
    with place((x, y, 0), rz=yaw):
        with scaled(s):
            for sx in (-1, 1):
                limb('nieb3', (sx * 0.8, 0, 2.6), (sx * 1.0, -0.2, 0), 0.6, 0.8, 5)
                rock('nieb2', (sx * 1.9, 0, 5.2), (1.1, 1.0, 0.95), 5 + sx, 9)
                limb('nieb2', (sx * 2.2, 0, 4.9), (sx * 2.6, -0.9, 2.2), 0.45, 0.8, 5)
                crystal((sx * 1.9, 0.3, 5.7), (sx * 0.4, 0.3, 1), 1.9, 0.35, 9, BLUE, 0, False, 5, 0.2)
                box('c_eye', (sx * 0.32, -1.02, 6.45), (0.3, 0.2, 0.16))
            hull('nieb', [(sx * q, yy, zz) for sx in (-1, 1) for q, yy, zz in ((0.9, -0.7, 2.4), (0.9, 0.7, 2.4), (1.9, -0.9, 5.0), (1.8, 0.9, 5.4))])
            blob('nieb', (0, -0.35, 6.4), (0.75, 0.75, 0.85), 4, 11)
            crystal((0, 0, 6.9), (0, 0.3, 1), 1.6, 0.35, 11, TEAL, 0, False, 5, 0.2)


def mammoth(x, y, yaw, s):
    with place((x, y, 0), rz=yaw):
        with scaled(s):
            blob('c_futro', (0, 0, 6), (4.6, 2.7, 3.1), 3, 18)
            blob('c_futro2', (0.8, 0, 7.8), (2.8, 2.0, 2.0), 4, 14)
            blob('c_futro', (4.4, 0, 7.6), (1.9, 1.7, 2.1), 5, 14)
            for sx in (-2.6, 2.4):
                for sy in (-1.3, 1.3):
                    limb('c_futro', (sx, sy, 5), (sx, sy, 0), 1.1, 0.95, 6)
            for a, b, q in (((5.8, 0, 7), (6.8, 0, 4), 0.7), ((6.8, 0, 4), (6.9, 0, 1.6), 0.5)):
                limb('c_futro2', a, b, q, q * 0.75, 6)
            for sy in (-1, 1):
                limb('c_kiel', (5.6, sy * 0.9, 6), (7.6, sy * 1.6, 3.9), 0.36, 0.3, 5)
                limb('c_kiel', (7.6, sy * 1.6, 3.9), (9.5, sy * 1.1, 5.2), 0.3, 0.05, 5)


def context_scene():
    group('ctx')
    rr = random.Random(7)
    boxr('c_snow', -1400, 1400, -1400, 1400, -3.0, -1.0)
    n = 40
    strip('c_ice', [(-10 + 215 * math.cos(2 * math.pi * i / n) * (1 + 0.05 * math.sin(3 * i)), 40 + 165 * math.sin(2 * math.pi * i / n) * (1 + 0.05 * math.sin(2 * i)), -0.02) for i in range(n)], [(0, 0, -0.02)] * n)
    for k in range(46):        # snow blown over the ice, floes of another shade
        a, d = rr.uniform(0, 6.28), rr.uniform(72, 170)
        x, y = d * math.cos(a), 25 + d * math.sin(a) * 0.8
        if y < -50 and abs(x) < 22:
            continue
        q = [(px, py, -0.015 + 0.0006 * k) for px, py in ngon(x, y, rr.uniform(8, 24), rr.uniform(3, 9), 9, rr, 0, 0.25)]
        poly('c_snow' if k % 3 else 'c_ice2', q)
    for k in range(90):        # the shore
        a = 2 * math.pi * k / 90
        x, y = -10 + 232 * math.cos(a), 40 + 180 * math.sin(a)
        rock('c_snow2' if k % 3 == 0 else 'c_snow', (x, y, -1.5), (rr.uniform(16, 30), rr.uniform(14, 24), rr.uniform(4, 10)), 3000 + k, 14, flat=0.05)
    for k in range(80):
        a, d = rr.uniform(0, 6.28), rr.uniform(1.12, 1.6)
        x, y = -10 + 225 * d * math.cos(a), 40 + 175 * d * math.sin(a)
        h = rr.uniform(14, 25)
        limb('c_kora', (x, y, 2), (x, y, h * 0.4 + 3), h * 0.035, h * 0.02, 5)
        for j in range(4):
            r = h * 0.28 * (1 - j / 4) + 0.5
            cyl('c_igly', (x, y, 3 + h * (0.15 + 0.7 * j / 4)), r, h * 0.3, 7, 0.0, (0, 0, k + j))
            cyl('c_snow', (x, y, 3 + h * (0.2 + 0.7 * j / 4)), r * 0.74, h * 0.26, 7, 0.0, (0, 0, k + j))
    for k in range(18):
        a = 2 * math.pi * k / 18 + rr.uniform(-0.1, 0.1)
        d = rr.uniform(700, 1000)
        x, y = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(170, 340)
        q = h * rr.uniform(0.75, 1.0)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), q, h, 6, 0.0, (0, 0, 0.3 * k))
        cyl('c_farsnow', (x, y, h * 0.6 - 5), q * 0.4 * 1.03, h * 0.4 + 1, 6, 0.0, (0, 0, 0.3 * k))
    figure(-3.5, -61, 0, 0.1)
    figure(26.5, -2.5, 25.2, 0.3)
    figure(*(SHIP @ Vector((0.5, 2.6, DK)))[:], 0.4)
    walker(-10, -25, 0.5, 1.35)
    walker(9.5, -31, -0.5, 1.2)
    walker(-14, -39, 0.9, 1.1)
    mammoth(46, -31, 2.5, 1.0)


SHOTS = [
    ((45.0, -108.0, 27.0), (-4.5, 0.0, 24.5), 25.5, 'PERSP'),        # (1) hero 3/4 from the way in
    ((-90.0, -94.0, 74.0), (-1.0, 2.0, 21.0), 25, 'PERSP'),         # (2) 3/4 game camera from the ship's side
    ((66.0, 104.0, 58.0), (2.0, 14.0, 20.0), 25, 'PERSP'),         # (3) from behind: the walk over the back mouth
    ((3.5, -90.0, 5.4), (-2.0, 0.0, 27.0), 22, 'PERSP'),           # (4) player eye on the approach
    ((0.0, 0.0, 320.0), (0.0, 0.0, 0.0), 0, 'ORTHO'),              # (5) top-down (check only)
    ((-28.0, -44.0, 22.0), (-46.0, 8.0, 12.0), 26, 'PERSP'),       # (6) the ship (check only)
    ((4.0, -30.0, 7.0), (0.0, 10.0, 9.0), 22, 'PERSP'),            # (7) tunnel mouth, the unborn (check only)
    ((0.0, -1.0, 5.0), (0.0, 30.0, 6.0), 18, 'PERSP'),             # (8) inside the tunnel (check only)
    ((-26.0, -50.0, 11.0), (-8.0, 5.0, 14.0), 28, 'PERSP'),        # (9) the unborn (check only)
    ((2.0, -70.0, 42.0), (0.0, -38.0, 0.0), 24, 'PERSP'),          # (9) the floor's windows (check only)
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
    sc.view_settings.exposure = float(arg('--exposure', '0.4'))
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
    model = bpy.data.collections.new('krysztaly_jeziora')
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
