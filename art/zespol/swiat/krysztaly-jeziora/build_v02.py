"""Krysztaly Zamarznietego Jeziora v02 (swiat.krysztaly-jeziora): the Crystal Heart of the Frozen Lake in Lodowe Szczyty
(lvl 82-90), the place where the ice elementals are born. v02 (2026-12-26): one clear bowl instead of a thicket of shards.

A pressure ridge of thick floes on edge walls in a floor of dark, cracked lake ice. From the way in one looks over the
plaza to the Elite's stage, a raised round of clear ice with light in its cracks, and over it to the heart: the pale
crystal in the great fan (to 87), held up by two colossi of ice over a cavern of blue ice that leads out to the lake
behind. A third colossus drags itself out of the ridge on the right; on the left the ice has lifted a fishing cog, its
bow and lit lantern over the plaza. Two tilted floes lead up: one to the ship's deck, one to a lookout over both circles.

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up). Origin = the middle of the model on the lake's ice; the way in
comes from -Y. One object per element group (krysztal_<group>) with its own material slots, object origin = bottom
centre; the 1-stud marker cube `world_crystal_heart_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build_v02.py [--ver v02] [--no-render] [--samples 24] [--shots 1234] [--pct 50] [--scratch DIR]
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
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_crystal_heart_01'
PREFIX = 'krysztal_'

PAL = {
    # the great crystals: three shades each of blue, teal and violet, pale edges, the glowing foot
    'nieb': '#5B9CCB', 'nieb2': '#2F6FAE', 'nieb3': '#1C4A84', 'turk': '#56AFB3', 'turk2': '#26818F', 'turk3': '#165668',
    'fiol': '#8580C6', 'fiol2': '#5A54A4', 'fiol3': '#3A3678', 'krawedz': '#BFE1EE', 'krawedz2': '#8FBDD2', 'zar_lodu': '#3FA6F0',
    # the heart and the light in the ice
    'serce': '#DDF8FF', 'serce2': '#8FDCFF', 'swiatlo': '#5CC4F5',
    # the lake's sheet: its plates, their pale edges, the deep; the ridge's old ice in three depths; frost and snow
    'lod_c': '#33698C', 'lod_c2': '#3F7A9B', 'lod_c3': '#285777', 'lod_k': '#5389A8', 'szron': '#4F88A8', 'lod_t': '#5E93B0',
    'lod2': '#4386AE', 'lod3': '#2A6188', 'lod4': '#1B4668', 'grota': '#2A6FA8', 'grota2': '#1D4F86',
    'glebia': '#123A5C', 'ryba': '#07192B', 'babel': '#9CCFE2', 'snieg': '#C3D0DF', 'snieg2': '#A5B8CC',
    # the unborn colossi: rough, dull ice
    'zyw': '#74A9C8', 'zyw2': '#437CA5', 'zyw3': '#234F78', 'mrok': '#0B1424',
    # the fishing cog
    'drewno': '#6B4A30', 'deski': '#8A6644', 'burta': '#5A4030', 'pas': '#8E4A34', 'zagiel': '#B9A98C', 'lina': '#A8946C',
    'metal': '#2B2B30', 'siec': '#5E6B66', 'ogien': '#FFB35C',
}
EMIT = {'serce': 3.2, 'serce2': 1.5, 'swiatlo': 1.1, 'zar_lodu': 0.55, 'grota': 0.35, 'grota2': 0.12, 'ogien': 5.0}
ROUGH = {'glebia': 0.06, 'snieg': 0.8, 'snieg2': 0.8, 'metal': 0.5, 'zyw': 0.45, 'zyw2': 0.45, 'zyw3': 0.45, 'lod_t': 0.45, 'lod_c': 0.25, 'lod_c2': 0.25, 'lod_c3': 0.25, 'lod_k': 0.35, 'szron': 0.7}
for _k in ('nieb', 'nieb2', 'nieb3', 'turk', 'turk2', 'turk3', 'fiol', 'fiol2', 'fiol3', 'krawedz', 'krawedz2', 'zar_lodu', 'serce', 'serce2', 'swiatlo', 'lod2', 'lod3', 'lod4', 'grota', 'grota2', 'babel'):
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
    poly('lod3', [ring(0.0, i) for i in range(N)][::-1])        # its foot, closed under the ice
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


# ---------------------------------------------------------------- the plan
PLAZA = (0.0, -36.0, 25.5)      # the pack's field
STAGE = (0.0, 9.0, 19.0)        # the Elite's: a raised round of clear ice before the cavern
STAGE_Z = 0.85
FLOOR_Z = 0.25
CX, CY = 0.0, 45.0              # the fan's axis
HEART = Vector((0.0, 41.5, 35.0))
# (the ridge: x, y, height, width of the floe, how far it leans back from the bowl in degrees, thickness)
RIDGE = [(19.5, -65, 8, 10, 26, 4), (29, -62, 15, 13, 17, 5), (41, -54, 10, 17, 36, 4), (49, -44, 19, 14, 15, 5.5), (56, -33, 13, 17, 27, 5),
         (55.5, -16, 22, 15, 14, 6), (59, -2, 12, 16, 32, 4.5), (57.5, 13, 24, 15, 14, 6), (55, 28, 14, 18, 29, 5), (46, 40, 23, 15, 16, 6), (35, 50, 14, 16, 28, 5),
         (-19.5, -65, 15, 11, 17, 5), (-30, -62, 9, 15, 32, 4), (-40, -53, 18, 14, 16, 5.5), (-49, -42, 11, 17, 31, 4.5), (-56, -30, 18, 14, 17, 5.5),
         (-62, 14, 11, 14, 32, 4.5), (-55.5, 25, 22, 16, 15, 6), (-47, 38, 13, 17, 29, 5), (-36, 49, 23, 15, 16, 6)]
OUTL = [(-15, -70), (15, -70), (32, -63), (52, -45), (60, -28), (60, 14), (56, 30), (36, 50), (10, 52), (9, 69), (-9, 69), (-10, 52), (-36, 50), (-57, 26), (-64, 10),
        (-62, -28), (-50, -44), (-32, -63)]


def within(q, x, y):
    c = False
    for i in range(len(q)):
        (x0, y0), (x1, y1) = q[i - 1], q[i]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def polar(a, r, z=0.0, c=(CX, CY)):
    a = math.radians(a)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)


def lean(a, deg, twist=0.0):
    a, s = math.radians(a + twist), math.sin(math.radians(deg))
    return (s * math.cos(a), s * math.sin(a), math.cos(math.radians(deg)))


# ---------------------------------------------------------------- the great fan
#        angle ring lean  L   r  shades     (the first three stand on the cavern's roof)
BIG = [(92, 11, 4, 76, 9.6, BLUE), (48, 13.5, 13, 58, 8.0, TEAL), (134, 13.5, 13, 63, 8.4, BLUE), (6, 18, 21, 60, 7.4, BLUE),
       (174, 18, 18, 66, 7.6, TEAL), (-20, 24, 31, 40, 5.6, VIOLET), (201, 24, 33, 43, 5.9, BLUE)]
MID = [(28, 21, 28, 40, 4.6, TEAL), (152, 21, 25, 42, 4.7, VIOLET), (66, 18, 13, 45, 5.0, BLUE), (115, 18, 12, 48, 5.2, TEAL)]


def fan():
    for i, (a, q, ln, L, r, ms) in enumerate(BIG):
        group('wielkie_%s' % ('tyl' if i < 3 else 'przod'))
        z = 12.0 if i < 3 else 0.0
        p, d = Vector(polar(a, q, z)), Vector(lean(a, ln, (-1) ** i * 5))
        crystal(p, d, L, r, 11 + i, ms, 0.13, buried=3.0)
        if i in (0, 3, 4):        # one bud on the greatest, turned outwards
            o = Vector(polar(a + (-70, 60, -60)[i % 3], 1.0, 0, (0, 0)))
            crystal(p + d * L * 0.3 + o * r * 0.6, d * 1.4 + o * 0.7, L * 0.24, r * 0.36, 150 + i, ms, 0.0, buried=1.5)
    group('srednie')
    for i, (a, q, ln, L, r, ms) in enumerate(MID):
        crystal(polar(a, q), lean(a, ln, (-1) ** i * 9), L, r, 31 + i, ms, 0.12)


def heart():
    """The pale heart: a tall double-pointed crystal over the cavern's mouth, its foot in the roof, held in the unborn's hands
    and claws of ice. Its facets go from white at the waist to deep blue at the points."""
    group('serce')
    c, n = HEART, 7
    prof = [(-17.5, 0.0), (-9, 4.6), (0.5, 7.4), (7.5, 5.6), (17, 0.0)]
    R = [[c + Vector((q * math.cos(2 * math.pi * (i + 0.5 * k) / n + 0.2), q * math.sin(2 * math.pi * (i + 0.5 * k) / n + 0.2), z)) for i in range(n)] for k, (z, q) in enumerate(prof)]
    for k in range(4):
        for i in range(n):
            j = (i + 1) % n
            if k == 0:
                face(('swiatlo', 'zar_lodu')[i % 2], [R[1][i], R[1][j], R[0][0]], c)
            elif k == 3:
                face(('serce2', 'swiatlo', 'serce2')[i % 3], [R[3][i], R[3][j], R[4][0]], c)
            else:
                face(('serce2', 'serce')[(i + k) % 2], [R[k][i], R[k][j], R[k + 1][i]], c)
                face(('serce', 'serce2', 'swiatlo')[(i + k) % 3], [R[k][j], R[k + 1][j], R[k + 1][i]], c)
    group('kolyska')
    for a, q, z1, z2, r in ((20, 10.5, 27, 42, 2.4), (75, 10.5, 30, 47, 2.6), (130, 10.5, 29, 45, 2.6), (165, 10.5, 26, 40, 2.4)):
        p0, p1, p2 = Vector(polar(a, q, 14, (0, 41.5))), Vector(polar(a, q * 1.05, z1, (0, 41.5))), Vector(polar(a, 6.6, z2, (0, 41.5)))
        limb('lod2', p0, p1, r, r * 0.62, 5)
        limb('krawedz', p1, p2, r * 0.62, 0.0, 5)
    LIGHTS.append(((0, 28, 31), 9000, (0.55, 0.85, 1.0)))
    LIGHTS.append(((-10, 40, 50), 5000, (0.55, 0.85, 1.0)))
    LIGHTS.append(((10, 46, 48), 4000, (0.55, 0.85, 1.0)))


# ---------------------------------------------------------------- the cavern of blue ice under the heart
TUN = [(28.5, 11.0, 15.0), (33, 10.0, 14.5), (38.5, 9.6, 15.0), (44, 9.4, 15.0), (49.5, 7.6, 12.5), (55, 5.8, 10.2), (61, 5.6, 10.4), (66, 6.6, 12.0)]


def bend(y):
    return 1.5 * math.sin((y - 40) / 28 * 2 * math.pi) if y > 40 else 0.0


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
            m = ('grota', 'grota2', 'lod3', 'grota2')[(i * 3 + k * 2) % 4]
            for t in ([A[i], A[i + 1], B[i]], [A[i + 1], B[i + 1], B[i]]):
                n = (t[1] - t[0]).cross(t[2] - t[0])
                cc = sum(t, Vector()) / 3
                poly(m, t if n.dot(mid - cc) > 0 else t[::-1])
    # the heart's root hangs through the roof; three crystals along the walls
    for i in range(7):
        a = 2 * math.pi * i / 7
        icicle((2.6 * math.cos(a), 41 + 2.6 * math.sin(a), 15.6), 2.6 + 1.6 * (i % 3), 0.95, 'swiatlo' if i % 2 else 'zar_lodu', 4)
    group('korona')
    for i, (x, y, dx, L, r) in enumerate(((-9.0, 36, 0.35, 7.0, 1.3), (8.6, 43, -0.35, 6.0, 1.2), (-6.8, 50.5, 0.3, 4.6, 0.9))):
        crystal((x, y, 0), (dx, -0.1, 1), L, r, 300 + i, (TEAL, BLUE, TEAL)[i], 0.35, bevel=False, buried=0.6)
    LIGHTS.append(((0, 40, 9.0), 1800, (0.35, 0.72, 1.0)))
    LIGHTS.append(((0, 30, 8.0), 700, (0.35, 0.72, 1.0)))
    LIGHTS.append(((0, 58, 7.0), 450, (0.35, 0.72, 1.0)))
    # the mound: big broken blocks on both sides and over the roof, the cavern's shell from outside
    group('kopiec')
    for i, (y, w, h) in enumerate(TUN[:-1]):
        y1, w1, h1 = TUN[i + 1]
        b0, b1 = bend(y), bend(y1)
        for s in (-1, 1):
            wi, wo = 1.12, (11.0, 10.0, 11.5, 9.5, 11.0, 8.5, 9.0)[i]
            top = max(h, h1)
            k0, k1 = rr.uniform(0.75, 1.0), rr.uniform(0.75, 1.0)
            pts = [(b0 + s * w * wi, y - 0.8, -1.5), (b1 + s * w1 * wi, y1 + 0.8, -1.5), (b0 + s * (w + wo), y - 0.6, -1.5), (b1 + s * (w1 + wo), y1 + 0.6, -1.5),
                   (b0 + s * w * wi, y - 0.8, h * 0.45), (b1 + s * w1 * wi, y1 + 0.8, h1 * 0.45),
                   (b0 + s * (w * 0.92 + 0.5), y - 0.5, h * 0.72), (b1 + s * (w1 * 0.92 + 0.5), y1 + 0.5, h1 * 0.72),
                   (b0 + s * (w + wo * 0.6), y, top * k0), (b1 + s * (w1 + wo * 0.65), y1, top * k1)]
            hull(('lod2', 'lod3', 'lod4')[(i + (s > 0)) % 3], pts)
        q = [(bend(yy) + s * ww, yy + dy, hh * 0.95 + 0.06 * (i % 2)) for (yy, ww, hh), dy in ((TUN[i], -0.7), (TUN[i + 1], 0.7)) for s in (-1, 1)]
        q += [(bend(yy) + u * ww, yy + dy, hh * 1.07 + rr.uniform(0.9, 2.4)) for (yy, ww, hh), dy in ((TUN[i], -0.7), (TUN[i + 1], 0.7)) for u in (-0.7, 0.7)]
        q += [(bend(yy), yy + dy, hh * 1.1) for (yy, ww, hh), dy in ((TUN[i], -0.7), (TUN[i + 1], 0.7))]
        hull(('lod3', 'lod2', 'lod4')[i % 3], q)
    # the mouths: two great floes lean together over each, long icicles between them
    group('paszcza')
    for y0, s, w, h in ((28.0, -1, 12.0, 19.5), (66.0, 1, 7.6, 15.0)):
        rr = random.Random(560 + s)
        for sx in (-1, 1):        # each a broad foot and, broken off it, a shard that leans on over the opening
            k = w / 12.0
            for j, (A, B, wa, wb, ta, tb, m) in enumerate((((1.02, -1.5), (0.74, 0.60), 6.4, 5.2, 3.0, 2.5, 'lod3'), ((0.80, 0.42), ((0.10, 1.10) if sx < 0 else (0.26, 0.96)), 4.4, 1.0, 2.3, 1.1, 'lod2'))):
                P = Vector((sx * w * A[0] + bend(y0), y0 + s * 0.5 * j, h * A[1] if j else A[1]))
                Q = Vector((sx * w * B[0] + bend(y0), y0 - s * 0.6 * j, h * B[1]))
                u = (Q - P).normalized()
                v = Vector((sx * abs(u.z), 0, abs(u.x)))
                pts = []
                for f, wid, th in ((0.0, wa, ta), (0.55, (wa + wb) * 0.54, (ta + tb) / 2), (1.0, wb, tb)):
                    for e, d in ((0, -0.55), (0.18, -1), (0.75, -0.85), (1, -0.3), (1, 0.5), (0.6, 1), (0, 0.7)):
                        pts.append(P.lerp(Q, f) + Vector((0, d * th * k, 0)) + v * (e * wid * k) + u * rr.uniform(-0.5, 0.5))
                hull(m, pts)
                hull('krawedz2', [P.lerp(Q, f) + v * (e * k) + Vector((0, s * d * k, 0)) for f, th in ((0.06 + 0.12 * j, ta), (0.96, tb)) for e, d in ((-0.18, th * 0.2), (-0.1, th * 1.0), (0.7 - 0.3 * j, th * 1.06), (0.7 - 0.3 * j, th * 0.3))])
        for k in range(7):
            u = -0.66 + 0.22 * k
            ww, hh = (10.6, 15.2) if s < 0 else (6.4, 12.0)
            icicle((bend(y0) + u * ww, y0 - 0.9 * s, hh * (1.04 - 0.55 * u * u)), 2.0 + 1.7 * ((k * 2) % 3) * (1 if s < 0 else 0.6), 0.55, 'krawedz' if k % 2 else 'nieb')


# ---------------------------------------------------------------- the ice underfoot
def cells(seeds, ghosts):
    """The Voronoi cells of the seeds (among the ghosts too): [(seed, corners, does its edge i meet a ghost)]."""
    every = seeds + ghosts
    out = []
    for i, (x, y) in enumerate(seeds):
        q = [((x - 40, y - 40), None), ((x + 40, y - 40), None), ((x + 40, y + 40), None), ((x - 40, y + 40), None)]
        for j, (a, b) in sorted(enumerate(every), key=lambda t: (t[1][0] - x) ** 2 + (t[1][1] - y) ** 2)[1:40]:
            nx, ny = a - x, b - y
            c = (a * a + b * b - x * x - y * y) / 2
            new = []
            for k in range(len(q)):
                (p, e), (r, f) = q[k], q[(k + 1) % len(q)]        # e: the edge p -> r
                dp, dr = p[0] * nx + p[1] * ny - c, r[0] * nx + r[1] * ny - c
                if dp <= 0:
                    new.append((p, e))
                if (dp <= 0) != (dr <= 0):
                    t = dp / (dp - dr)
                    m = (p[0] + (r[0] - p[0]) * t, p[1] + (r[1] - p[1]) * t)
                    new.append((m, j if dp <= 0 else e))
            q = new
        clean = [(p, e) for k, (p, e) in enumerate(q) if math.dist(p, q[(k + 1) % len(q)][0]) > 0.02]
        out.append(((x, y), [p for p, _ in clean], [e is None or e >= len(seeds) for _, e in clean]))
    return out


def jag(q, k=0.10):
    """The outline q with a bend in the middle of every long edge: the same for both plates that share the edge."""
    out = []
    for i in range(len(q)):
        a, b = q[i], q[(i + 1) % len(q)]
        out.append(a)
        L = math.dist(a, b)
        if L > 3.0:
            lo, hi = sorted((a, b))
            rr = random.Random('%.1f %.1f' % (lo[0] + hi[0], lo[1] + hi[1]))
            t, e = rr.uniform(0.3, 0.7), rr.uniform(-k, k) * min(L, 9.0)
            out.append((lo[0] + (hi[0] - lo[0]) * t - (hi[1] - lo[1]) / L * e, lo[1] + (hi[1] - lo[1]) * t + (hi[0] - lo[0]) / L * e))
    return out


def inset(q, d):
    """The corners q (counter-clockwise) moved in by d, corner for corner."""
    n, out = len(q), []
    for i in range(n):
        p, a, b = Vector(q[i]), Vector(q[i - 1]), Vector(q[(i + 1) % n])
        u, v = (p - a).normalized(), (b - p).normalized()
        nu, nv = Vector((-u.y, u.x)), Vector((-v.y, v.x))
        m = nu + nv
        m = m / max(0.45, m.length_squared / 2)
        out.append(tuple(p + m * d))
    return out


def ring2(m, A, za, B, zb):
    """The band between the outline A (outer, at za) and B (inner, at zb), corner for corner, seen from above."""
    for i in range(len(A)):
        j = (i + 1) % len(A)
        poly(m, [(*A[i], za), (*A[j], za), (*B[j], zb)])
        poly(m, [(*A[i], za), (*B[j], zb), (*B[i], zb)])


def plate(q, z, m, gap=0.3, edge=0.45, foot=0.03, low='glebia', rim='lod_k', skirt=None, detail=None):
    """One plate of the broken sheet over the outline q: the dark crack round it, a pale bevelled edge, its top."""
    o, i = inset(q, gap), inset(q, gap + edge)
    ring2(low, q, foot, inset(q, gap + 0.06), foot)
    n = len(o)
    for k in range(n):
        a, b = o[k], o[(k + 1) % n]
        poly('lod3', [(*a, foot - 0.05), (*b, foot - 0.05), (*b, z - 0.1), (*a, z - 0.1)])
    ring2(rim, o, z - 0.1, i, z)
    if detail:
        detail(i, z)
    else:
        inlay(i, [], z, m)
    if skirt:
        for k in range(n):
            a, b = q[k], q[(k + 1) % n]
            poly('lod3', [(*a, -0.6), (*b, -0.6), (*b, foot), (*a, foot)])


def inlay(base, shapes, z, ground):
    """The outline `base` as one flat sheet, the shapes [(material, corners)] cut into it (the later over the earlier)."""
    from mathutils.geometry import delaunay_2d_cdt
    V, F = [], []
    for q in [base] + [s for _, s in shapes]:
        F.append(list(range(len(V), len(V) + len(q))))
        V += [Vector(p[:2]) for p in q]
    vs, _, fs, *_ = delaunay_2d_cdt(V, [], F, 0, 1e-4)
    for f in fs:
        c = sum((vs[i] for i in f), Vector((0, 0))) / len(f)
        if not within([tuple(p[:2]) for p in base], c.x, c.y):
            continue
        m = ground
        for mm, q in shapes:
            if within([tuple(p[:2]) for p in q], c.x, c.y):
                m = mm
        p = [(vs[i].x, vs[i].y, z) for i in f]
        a = sum(p[k - 1][0] * p[k][1] - p[k][0] * p[k - 1][1] for k in range(len(p)))
        poly(m, p if a > 0 else p[::-1])


FISH = [(0.5, 0), (0.42, 0.08), (0.30, 0.125), (0.14, 0.14), (0.10, 0.30), (0.0, 0.33), (0.0, 0.145), (-0.16, 0.10), (-0.33, 0.045), (-0.5, 0.17), (-0.44, 0.01), (-0.5, -0.15), (-0.33, -0.035),
        (-0.16, -0.085), (0.02, -0.13), (0.03, -0.27), (0.13, -0.25), (0.16, -0.125), (0.32, -0.115), (0.43, -0.07)]


def fish2(x, y, L, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return ('ryba', [(x + L * (u * c - v * s), y + L * (u * s + v * c)) for u, v in FISH])


def round2(m, x, y, r, n=7, a0=0.0):
    return (m, [(x + r * math.cos(a0 + 2 * math.pi * i / n), y + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)])


def floor():
    group('tafla')
    rr = random.Random(77)
    px, py, pr = PLAZA
    J = [rr.uniform(-0.3, 0.3) for _ in range(9)]
    seeds = [(px + 1.0, py - 0.5)] + [(px + 23.0 * math.cos(2 * math.pi * (k + J[k]) / 9 + 0.35), py + 23.0 * math.sin(2 * math.pi * (k + J[k]) / 9 + 0.35)) for k in range(9)]
    ghosts = []
    for j in range(-10, 9):
        for i in range(-8, 9):
            x, y = i * 12.0 + (j % 2) * 6.0 + rr.uniform(-5.0, 5.0), j * 10.4 + rr.uniform(-4.4, 4.4)
            if min(math.dist((x, y), s) for s in seeds) < (17 if math.dist((x, y), (px, py)) < 24 else 6.0):
                continue
            (seeds if within(OUTL, x, y) and y > -63.5 else ghosts).append((x, y))
    for k, ((x, y), q, out) in enumerate(cells(seeds, ghosts)):
        if max(math.dist(p, STAGE[:2]) for p in q) < 18.3:
            continue        # under the stage
        if len(q) < 3:
            continue
        q, out = jag(q), any(out)
        if k == 0:
            def deep(i, z):
                sh = [fish2(px - 0.5, py + 0.8, 17.5, 2.75), fish2(px + 6.8, py - 5.2, 4.2, 0.6), fish2(px - 6.4, py - 5.6, 3.0, 1.2)]
                for bx, by in ((5.6, 4.0), (-7.2, 3.8), (1.2, -7.6)):
                    sh += [round2('babel', px + bx + 0.75 * t, py + by + 1.1 * t, 0.62 - 0.11 * t, 6, t) for t in range(4)]
                inlay(i, sh, z, 'glebia')
            plate(q, FLOOR_Z, None, 0.35, 0.8, skirt=out, detail=deep)
        else:
            ground, sh = ('lod_c', 'lod_c2', 'lod_c', 'lod_c3')[rr.randrange(4)], []
            if rr.random() < 0.55:        # rime blown over it in long tongues, all with the same wind
                fx, fy, L, W = x + rr.uniform(-3, 3), y + rr.uniform(-3, 3), rr.uniform(4.5, 9.0), rr.uniform(1.0, 2.2)
                cw, sw = math.cos(0.45), math.sin(0.45)
                T = [(2 * math.pi * (t + rr.uniform(-0.3, 0.3)) / 14, rr.uniform(0.72, 1.12)) for t in range(14)]
                sh.append(('szron', [(fx + u * L * cw - v * W * sw, fy + u * L * sw + v * W * cw) for u, v in ((math.cos(t) * e, math.sin(t) * e + 0.35 * math.sin(2 * t)) for t, e in T)]))
            for _ in range(rr.choice((0, 1, 1, 2))):        # hair cracks that end in the plate
                e = q[rr.randrange(len(q))]
                a = Vector(e)
                b = a.lerp(Vector((x, y)), rr.uniform(0.7, 1.25))
                d = (b - a).normalized()
                m = a.lerp(b, 0.5) + Vector((-d.y, d.x)) * rr.uniform(-1.2, 1.2)
                t = Vector((-d.y, d.x)) * 0.10
                sh.append(('glebia', [tuple(a - t), tuple(m - t * 0.8), tuple(b), tuple(m + t * 0.8), tuple(a + t)]))

            def top(i, z, ground=ground, sh=sh):
                inlay(i, sh, z, ground)
            plate(q, FLOOR_Z, ground, rr.uniform(0.10, 0.30), rr.uniform(0.2, 0.34), skirt=out, detail=top)
    # the Elite's stage: a round of thicker ice pushed up from under, light in its cracks
    group('scena')
    sx, sy, sr = STAGE
    n = 11
    an = [2 * math.pi * (k + rr.uniform(-0.3, 0.3)) / n + 0.12 for k in range(n)]
    ro = [sr + rr.uniform(0.7, 1.4) for _ in range(n)]
    ri = [8.2 + rr.uniform(-1.5, 1.5) for _ in range(n)]
    at = lambda r, a: (sx + r * math.cos(a), sy + r * math.sin(a))
    for k in range(n):
        a0, a1 = an[k], an[(k + 1) % n] + (2 * math.pi if k == n - 1 else 0)
        am = (a0 + a1) / 2
        q = [at(ri[k], a0), at(ro[k], a0), at(max(ro[k], ro[(k + 1) % n]) + rr.uniform(0.2, 0.6), am + rr.uniform(-0.06, 0.06)), at(ro[(k + 1) % n], a1), at(ri[(k + 1) % n], a1)]
        jq = jag(q)
        plate(jq, STAGE_Z, ('lod_c2', 'lod_c3', 'lod_c')[k % 3], 0.28, 0.45, 0.4, 'zar_lodu', 'krawedz2')
        i0, i1 = jq.index(q[1]), jq.index(q[3])
        for u, v in zip(jq[i0:i1], jq[i0 + 1:i1 + 1]):        # the round's own broken side
            poly(('lod2', 'lod3')[k % 2], [(*u, -0.4), (*v, -0.4), (*v, 0.4), (*u, 0.4)])
    q = jag([at(ri[k], an[k]) for k in range(n)])

    def eye(i, z):
        # the ice over the drowned heart's glow: a splinter of light under it, frozen bubbles rising round it
        c_, s_ = math.cos(1.15), math.sin(1.15)
        o = lambda u, v: (sx + u * c_ - v * s_, sy + u * s_ + v * c_)
        sh = [('nieb3', [o(-5.6, 0.2), o(-2.6, -2.1), o(2.4, -2.3), o(5.9, -0.3), o(2.6, 1.9), (o(-2.2, 2.2))]),        # another heart, still under the ice
              ('nieb2', [o(-5.6, 0.2), o(-2.6, -2.1), o(2.4, -2.3), o(1.8, -0.5), o(-2.0, -0.3)]), ('zar_lodu', [o(-2.0, -0.3), o(1.8, -0.5), o(5.9, -0.3), o(2.6, 1.9), o(1.6, 0.9)]),
              ('swiatlo', [o(-1.6, -0.1), o(1.5, -0.3), o(1.4, 0.7), o(-0.9, 0.8)])]
        for t in (0.9, 2.4, 3.6, 4.9):
            sh.append(round2('babel', sx + 6.0 * math.cos(t), sy + 6.0 * math.sin(t), 0.45, 6))
        inlay(i, sh, z, 'glebia')
    plate(q, STAGE_Z, None, 0.28, 0.6, 0.4, 'zar_lodu', 'krawedz2', detail=eye)
    # its crown: shards that grow towards the heart, three on each side
    group('korona')
    for i, (a, L, r, ms) in enumerate(((-34, 5.5, 1.5, BLUE), (-15, 8.5, 1.9, TEAL), (33, 12.5, 2.4, BLUE), (214, 5.0, 1.5, TEAL), (195, 9.0, 2.0, BLUE), (147, 13.0, 2.5, TEAL))):
        x, y, _ = polar(a, 24.2, 0, (sx, sy))
        crystal((x, y, 0), lean(a, 16, 0), L, r, 340 + i, ms, 0.22, buried=1.2)
        rock(('lod2', 'lod3')[i % 2], (x + 1.6 * math.cos(math.radians(a + 70)), y + 1.6 * math.sin(math.radians(a + 70)), 0.2), (r * 1.0, r * 0.8, r * 0.7), 350 + i, 10)


# ---------------------------------------------------------------- the pressure ridge: thick floes on edge
def floe(x, y, face_to, h, w, back, th, seed, snow=True):
    """A floe thrown up on its edge at (x, y): its broken face, `w` wide, looks to the angle `face_to` and leans `back`
    degrees away from it; three bands of old ice in its sides, a pale rim on its crest, snow behind."""
    rr = random.Random(seed)
    a, b = math.radians(face_to), math.radians(back)
    f = Vector((math.cos(a), math.sin(a), 0))        # to the bowl
    s = Vector((-f.y, f.x, 0))
    up = -f * math.sin(b) + Vector((0, 0, math.cos(b)))
    nrm = f * math.cos(b) + Vector((0, 0, math.sin(b)))
    L = h / math.cos(b)
    o = Vector((x, y, 0))
    hi = rr.choice((-1, 1))
    out = [(-0.56, -2.2 / L), (0.56, -2.2 / L), (0.54, 0.42 + rr.uniform(-0.1, 0.1)), (0.44, (0.72 if hi > 0 else 0.98) + rr.uniform(-0.05, 0.05)), (0.12 * hi, 0.80 + rr.uniform(-0.04, 0.06)),
           (-0.18 * hi, 1.0) if hi > 0 else (-0.2 * hi, 1.0), (-0.46, (0.95 if hi > 0 else 0.68) + rr.uniform(-0.05, 0.05)), (-0.56, 0.35 + rr.uniform(-0.1, 0.1))]
    out = [out[0], out[1], out[2], out[3]] + sorted(out[4:6], key=lambda p: -p[0]) + [out[6], out[7]]
    P = lambda u, v, d: o + s * (u * w) + up * (v * L) + nrm * d
    c = (0.0, 0.42)
    face0 = [(c[0] + (u - c[0]) * 0.88, c[1] + (v - c[1]) * 0.9) for u, v in out]
    N = len(out)
    mid = P(0, 0.4, -th / 2)
    A, B = [P(u, v, -0.55) for u, v in out], [P(u, v, 0) for u, v in face0]
    for i in range(N):        # the bevel round the broken face: pale on the crest
        j = (i + 1) % N
        crest = 2 <= i <= 5
        face('krawedz2' if crest else 'lod2', [A[i], A[j], B[j], B[i]], mid)
    # the face: split down its height by a stepped fracture, each half in broad flat facets
    f0, f1, f2 = P(0.10 * hi, -2.0 / L, -0.2), P(-0.10 * hi + rr.uniform(-0.05, 0.05), 0.30, -1.2), P(0.12 * hi, 0.62, -0.5)
    back_ = f1 - nrm * 4
    right, left = [B[1], B[2], B[3], B[4]], [B[0], B[7], B[6], B[5]]
    for side, ms in ((right, ('lod3', 'lod2', 'lod3', 'lod2')), (left, ('lod4', 'lod3', 'lod4', 'lod3'))):
        face(ms[0], [f0, side[0], f1], back_)
        face(ms[0], [side[0], side[1], f1], back_)
        face(ms[1], [side[1], f2, f1], back_)
        face(ms[2], [side[1], side[2], f2], back_)
        face(ms[3], [side[2], side[3], f2], back_)
    face('lod2', [B[4], B[5], f2], back_)
    prev, d0 = A, -0.55
    for d, sh, m in ((-th * 0.42, 1.0, 'lod2'), (-th * 0.55, 0.985, 'krawedz2'), (-th, 0.97, 'lod3')):
        cur = [P(c[0] + (u - c[0]) * sh + rr.uniform(-0.012, 0.012), c[1] + (v - c[1]) * sh, d) for u, v in out]
        for i in range(N):
            j = (i + 1) % N
            for t in ([prev[i], prev[j], cur[i]], [prev[j], cur[j], cur[i]]):
                face('snieg2' if snow and 2 <= i <= 5 and d < -th * 0.5 else m, t, mid)
        prev = cur
    for i in range(1, N - 1):
        face('lod2', [prev[0], prev[i], prev[i + 1]], mid)
    if snow:        # blown up against its back
        for q in (0,):
            hull('snieg', [P(-0.5, -1.6 / L, -th - 3.6), P(0.5, -1.6 / L, -th - 4), P(-0.52, -1.6 / L, -th + 0.6), P(0.52, -1.6 / L, -th + 0.6), P(-0.4, 0.42, -th + 0.6), P(0.36, 0.52, -th + 0.6),
                           P(-0.2, 0.3, -th - 1.5), P(0.25, 0.3, -th - 1.6)])


def ridge():
    group('wal')
    for i, (x, y, h, w, back, th) in enumerate(RIDGE):
        cx, cy = (0, -34) if y < -20 else (0, 2)
        a = math.degrees(math.atan2(cy - y, cx - x)) + (7 if i % 2 else -8)
        floe(x, y, a, h, w, back, th, 400 + i)
    # the blocks broken off it, one here and there at its foot, and the low outer floes
    group('zlom')
    for i, (x, y, a, h, w, back) in enumerate(((38, -47, 150, 4.5, 9, 42), (-37, -46, 35, 5.5, 10, 38), (-46, -34, 10, 3.6, 8, 48), (24.5, -58.5, 125, 3.6, 7, 45), (-25, -58, 60, 4.4, 7, 38), (47, 26, 215, 7.5, 10, 32),
                                              (-45, 28, -35, 7.0, 11, 34), (31, 42, 235, 9.0, 10, 24), (-31, 41, -50, 10.0, 10, 22), (-55, -19, 25, 8.0, 11, 32), (51, -21, 175, 9, 9, 28))):
        floe(x, y, a, h, w, back, 3.0, 950 + i, False)


# ---------------------------------------------------------------- the walks: tilted floes up to the ship and the lookout
def slab(out, th, seed, top='lod_t', side=None, frost=0.8, shrink=0.93):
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
    inn = [c + (p - c) * 0.9 for p in out]
    N = len(out)
    for i in range(N):        # a pale worn edge round the walked top
        j = (i + 1) % N
        face('krawedz2', [out[i], out[j], inn[j], inn[i]], c - n * th)
    poly(top, inn)
    A = [c + (p - c) * rr.uniform(0.985, 1.03) - n * th * rr.uniform(0.3, 0.48) for p in out]
    B = [c + (p - c) * shrink * rr.uniform(0.94, 1.02) - n * th * rr.uniform(0.9, 1.12) for p in out]
    m = c - n * th * 0.5
    for i in range(N):
        j = (i + 1) % N
        for (P, Q, mm) in ((out, A, 'lod2'), (A, B, side or ('lod3', 'lod4')[(i + seed) % 2])):
            for t in ([P[i], P[j], Q[i]], [P[j], Q[j], Q[i]]):
                face(mm, t, m)
    poly('lod4', B[::-1])


def way(a, b, w, th, seed, w1=None, ends=1.6):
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
        e = d.normalized() * (rr.uniform(-1.4, 1.4) if 0 < i < k else 0)
        L.append(p + e + s * ww * rr.uniform(1.0, 1.22))
        Q.append(p + e - s * ww * rr.uniform(1.0, 1.22))
    slab(L + [b + d.normalized() * ends] + Q[::-1] + [a - d.normalized() * ends], th, seed)


def deck(x, y, z, r, th, seed, n=9, ry=None):
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.25, 0.25)) / n
        q = rr.uniform(0.98, 1.16)
        pts.append((x + r * q * math.cos(a), y + (ry or r) * q * math.sin(a), z))
    slab(pts, th, seed)


def stack(x, y, r, h, seed, n=6):
    """A pier of broken blocks from the ice up to h."""
    rr = random.Random(seed)
    z = -1.5
    k = 0
    while z < h - 0.3:
        t = min(h, z + rr.uniform(4.2, 6.2))
        if h - t < 2.0:
            t = h
        kk = r * (1.12 - 0.22 * max(0, z) / max(h, 1))
        q = ngon(x + rr.uniform(-0.1, 0.1) * r, y + rr.uniform(-0.1, 0.1) * r, kk, kk, n, rr, rr.uniform(0, 1), 0.14)
        prism(('lod3', 'lod4', 'lod2')[(k + seed) % 3], q, z, t, rr.uniform(0.86, 1.0), rr, 0.0)
        z = t - 0.05
        k += 1


SHIP = Matrix.Translation(Vector((-47, -6, 4.5))) @ Euler((-0.10, -0.15, -0.60), 'XYZ').to_matrix().to_4x4() @ Matrix.Scale(1.25, 4)
SHIP_OUT = SHIP @ Vector((0.5, 6.1, 5.05))
_b = (SHIP.to_3x3() @ Vector((0, 1, 0))).normalized()
SHIP_FOOT = Vector((SHIP_OUT.x + 18.6, SHIP_OUT.y + 12.6, 0.3))
WAY_A = [Vector((27.0, 12.0, 0.3)), Vector((42.5, 10.0, 7.0))]
D1 = (47.5, 9.5, 7.0, 7.7)
WAY_B = [Vector((48.0, 3.0, 7.0)), Vector((44.5, -8.0, 12.0))]
PROW = Vector((40.5, -11.8, 12.0))


def walks():
    group('rampy')
    way(SHIP_FOOT, SHIP_OUT, 10.0, 2.6, 405, ends=1.0)
    way(WAY_A[0], WAY_A[1], 10.0, 2.6, 401)
    way(WAY_B[0], WAY_B[1], 10.0, 2.6, 402)
    group('pomosty')
    deck(D1[0], D1[1], D1[2], D1[3], 2.8, 411)
    deck(PROW.x, PROW.y, PROW.z, 6.8, 2.8, 416)        # the lookout over both circles
    group('filary')
    stack(48.0, 8.5, 6.0, 4.4, 431, 7)
    stack(42.5, -10.5, 4.4, 9.4, 432)
    stack(47.0, -2.5, 3.6, 6.4, 433)
    m = SHIP_FOOT.lerp(SHIP_OUT, 0.62)
    stack(m.x, m.y, 3.4, m.z - 2.4, 438)
    # what lifted the ship: broken blocks along its keel, three crystals at its sides
    group('pod_statkiem')
    for i, (u, v, r) in enumerate(((-9.5, 0.6, 4.2), (-4.5, -1.2, 4.6), (0.5, 0.8, 4.8), (5.5, -0.4, 4.4), (9.8, 0.0, 3.4))):
        p = SHIP @ Vector((u, v, 0.9))
        rr = random.Random(960 + i)
        prism(('lod2', 'lod3', 'lod4')[i % 3], ngon(p.x, p.y, r * 1.25, r * 1.1, 6, rr, 0.3 * i, 0.16), -1.5, p.z, 0.72, rr, 0.5)
    for i, (u, v, a, h, w, back, th) in enumerate(((10.5, -2.6, -75, 8.5, 12, 24, 3.5), (1.5, -6.6, -112, 9.5, 14, 30, 4), (11.5, 3.0, 20, 7.0, 9, 26, 3.2), (-8, -9.4, -150, 10, 13, 24, 4))):
        p = SHIP @ Vector((u, v, 0))
        floe(p.x, p.y, a, h, w, back, th, 980 + i, False)        # floes on edge against its sides
    for i, (u, v, dv, L, r, ms) in enumerate(((5.6, -7.6, -0.45, 14, 2.6, TEAL), (-12.0, -7.0, -0.45, 19, 3.0, BLUE))):
        p = SHIP @ Vector((u, v, 0))
        d = _b * dv
        crystal((p.x, p.y, 0), (d.x, d.y, 1), L, r, 930 + i, ms, 0.2)


# ---------------------------------------------------------------- the unborn: three colossi of ice
def bulk(m, a, b, ra, rb, seed, n=7, mid=1.12, flat=0.85):
    """A heavy faceted limb of ice from a (radius ra) to b (rb), swollen in its middle."""
    rr = random.Random(seed)
    a, b = Vector(a), Vector(b)
    d = b - a
    M = frame(a, d, rr.uniform(0, 1))
    pts = []
    for t, r in ((0.0, ra * 0.86), (0.42, (ra + rb) / 2 * mid), (1.0, rb)):
        for i in range(n):
            an = 2 * math.pi * (i + 0.5 * (t == 0.42) + rr.uniform(-0.16, 0.16)) / n
            q = r * rr.uniform(0.92, 1.08)
            pts.append((q * math.cos(an), q * flat * math.sin(an), d.length * t))
    hull(m, pts, M)


def hand(p, d, up, r, seed, curl=0.5):
    """A hand of ice at p, fingers along d, its back to `up`."""
    p, d = Vector(p), Vector(d).normalized()
    up = Vector(up)
    up = (up - d * up.dot(d)).normalized()
    s = d.cross(up)
    hull('zyw2', [p + d * u * r + s * v * r + up * w * r for u, v, w in ((-0.7, -0.75, -0.4), (-0.7, 0.75, -0.4), (-0.6, -0.65, 0.55), (-0.6, 0.65, 0.55), (0.9, -1.05, -0.3), (0.9, 1.05, -0.3), (0.75, -0.95, 0.45), (0.75, 0.95, 0.45))])
    for k in range(4):
        a = p + d * r * 0.8 + s * r * (k - 1.5) * 0.52
        e = a + (d + s * (k - 1.5) * 0.13 + up * 0.12).normalized() * r * (0.95 + 0.15 * (k in (1, 2)))
        limb('zyw', a - d * r * 0.2, e, r * 0.30, r * 0.27, 5)
        limb('zyw2', e - (e - a) * 0.12, e + (d - up * curl * 2.0).normalized() * r * 0.95, r * 0.27, r * 0.06, 5)
    t = p + s * r * 0.9 + d * r * 0.1
    limb('zyw2', t, t + (d * 0.6 + s * 0.8 - up * curl).normalized() * r * 1.25, r * 0.32, r * 0.1, 5)


def colossus(x, y, z, yaw, s, seed, pitch, elbows, hands, head=(0.25, 0.0), eyes='swiatlo'):
    """A colossus of ice, out of the lake to its waist (s 1: 23 to the crown). `elbows` and `hands`: the world's points of its
    -X and +X arm, hands with (point, fingers' way, back's way, curl); `head`: how far it bows and turns."""
    M = Matrix.Translation(Vector((x, y, z))) @ Euler((pitch, 0, yaw), 'XYZ').to_matrix().to_4x4() @ Matrix.Scale(s, 4)
    W = lambda *p: M @ Vector(p)
    # the trunk: a waist of dark old ice, the ribs' cage, two breastplates and three belly plates
    hull('zyw3', [W(sx * q, yy, zz) for sx in (-1, 1) for q, yy, zz in ((5.0, -3.0, -4), (5.4, 3.4, -4), (4.4, -2.7, 5), (4.8, 3.0, 5))])
    hull('zyw3', [W(sx * q, yy, zz) for sx in (-1, 1) for q, yy, zz in ((4.2, -2.8, 4), (4.6, 3.0, 4), (7.6, -3.0, 11), (8.0, 3.6, 11.5), (5.2, 3.2, 16.6), (5.4, -2.0, 15.8))])
    # its front: long broken blades of ice hanging from the collar, none like the next
    rr = random.Random(seed)
    for k, (u, top, foot_, w, m) in enumerate(((-6.6, 13.8, 6.0, 1.9, 'zyw2'), (6.4, 14.4, 4.2, 2.0, 'zyw2'), (-3.9, 15.6, 1.5, 2.1, 'zyw'), (3.6, 15.2, 3.4, 1.9, 'zyw3'), (1.3, 11.0, -1.5, 1.5, 'zyw2'),
                                               (-1.2, 10.4, 2.6, 1.3, 'zyw3'), (5.4, 11.0, 0.5, 1.5, 'zyw'), (-5.6, 9.0, -1.0, 1.6, 'zyw3'))):
        dy, e, zb = -0.5 * (k % 3), rr.uniform(-0.5, 0.5), top - (top - foot_) * 0.38
        hull(m, [W(u - w * 0.7, -2.6, top), W(u + w * 0.6, -2.6, top + 0.8 * e), W(u + e * 0.5, -4.0 + dy, top - 0.8), W(u - w, -2.6, zb), W(u + w, -2.6, zb + e), W(u + e * 0.6, -4.9 + dy, zb + 0.6),
                 W(u * 0.72 + e, -3.4 + dy * 0.4, foot_), W(u * 0.8, -1.6, zb), W(u * 0.8, -1.4, top - 1)])
    # the heart's own splinter in its breast
    crystal(W(0.1, -2.6, 12.2), (M.to_3x3() @ Vector((0.05, -0.75, 1))), 4.6 * s, 0.95 * s, seed + 70, ('swiatlo', 'zar_lodu', 'zar_lodu'), 0.0, False, 5, 0.8 * s)
    up = (M.to_3x3() @ Vector((0, 0.35, 1))).normalized()
    out = [(M.to_3x3() @ Vector((sx, 0.25, 0.75))).normalized() for sx in (-1, 1)]
    for k, sx in enumerate((-1, 1)):
        sh = W(sx * 8.8, 0.2, 14.6)
        bulk('zyw2', W(sx * 5.6, 0.4, 13.4), W(sx * 12.2, 0.0, 14.8), 3.6 * s, 3.0 * s, seed + 3 + k, 7, 1.2)
        for j, (u, L, r, ms) in enumerate(((7.4, 6.2, 1.25, BLUE), (10.2, 8.6, 1.6, TEAL))):        # two horns of crystal on each shoulder
            crystal(W(sx * u, 0.8, 16.8 - 0.25 * j), out[k] * (0.55 + 0.35 * j) + up, L * s, r * s, seed + 10 + j, ms, 0.0, j == 1, 6, 1.4 * s)
        el, (hd, fd, fb, curl) = Vector(elbows[k]), hands[k]
        hd = Vector(hd)
        bulk('zyw3', sh, el, 2.5 * s, 2.0 * s, seed + 20 + k)
        wr = hd - (hd - el).normalized() * 1.5 * s
        bulk('zyw', el, wr, 2.1 * s, 2.35 * s, seed + 30 + k, 7, 1.18)
        rock('zyw2', el, (2.3 * s, 2.3 * s, 2.3 * s), seed + 40 + k, 11)
        crystal(el, (el - (sh + hd) / 2).normalized() + up * 0.3, 4.4 * s, 0.8 * s, seed + 45 + k, TEAL, 0.0, False, 5, 0.6 * s)
        hand(hd, fd, fb, 1.85 * s, seed + 50 + k, curl)
    for k, (bx, bz, L, r) in enumerate(((-3.6, 14.5, 8.5, 1.5), (0.2, 15.0, 11.0, 1.8), (3.8, 14.0, 7.5, 1.4))):        # the back's splinters
        crystal(W(bx, 2.4, bz), M.to_3x3() @ Vector((bx * 0.07, 0.75, 1)), L * s, r * s, seed + 60 + k, (BLUE, TEAL, BLUE)[k], 0.0, True, 6, 1.5 * s)
    # the head: a wedge of a skull under a heavy brow, a jaw with a beard of icicles
    H = M @ Matrix.Translation(Vector((0, -3.0, 16.4))) @ Euler((head[0], 0, head[1]), 'XYZ').to_matrix().to_4x4()
    Q = lambda *p: H @ Vector(p)
    hull('zyw3', [W(sx * 2.0, yy, zz) for sx in (-1, 1) for yy, zz in ((-2.6, 14.4), (1.8, 15.0))] + [Q(sx * 1.7, yy, 1.0) for sx in (-1, 1) for yy in (-0.6, 1.8)])
    hull('zyw2', [Q(sx * q, yy, zz) for sx in (-1, 1) for q, yy, zz in ((2.1, 1.7, 0.4), (2.7, 1.6, 4.2), (1.7, 1.2, 6.2), (2.3, -1.0, 0.8), (2.5, -1.3, 3.0), (1.6, -1.7, 5.6))])
    hull('zyw', [Q(sx * q, yy, zz) for sx in (-1, 1) for q, yy, zz in ((2.95, -1.2, 4.1), (0.35, -2.75, 3.5), (0.3, -2.3, 4.9), (2.7, 0.3, 4.9), (2.0, -1.2, 5.6))])        # the brow
    for sx in (-1, 1):
        hull('zyw', [Q(sx * q, yy, zz) for q, yy, zz in ((0.7, -2.0, 1.4), (2.5, -1.3, 2.5), (2.6, -0.2, 1.4), (1.1, -2.15, 2.2), (1.6, -1.0, 0.8))])        # a cheekbone
        hull('mrok', [Q(sx * q, yy, zz) for q, yy, zz in ((0.5, -1.55, 2.5), (2.35, -1.3, 2.6), (0.5, -1.75, 3.5), (2.35, -1.45, 3.7), (0.5, -1.0, 3.0), (2.3, -0.8, 3.0))])
        hull(eyes, [Q(sx * q, yy, zz) for q, yy, zz in ((0.8, -1.92, 2.75), (1.95, -1.72, 3.32), (0.95, -1.96, 3.02), (1.4, -1.86, 2.88), (1.4, -1.3, 3.0))])        # a slit of light
    hull('zyw', [Q(*p) for p in ((0, -2.9, 1.9), (0.45, -2.0, 1.7), (-0.45, -2.0, 1.7), (0, -2.7, 3.7), (0.4, -1.8, 3.6), (-0.4, -1.8, 3.6))])        # the nose
    hull('zyw2', [Q(sx * q, yy, zz) for sx in (-1, 1) for q, yy, zz in ((2.1, 0.4, 0.9), (1.9, -0.4, -0.9), (0.9, -2.0, -1.1), (1.1, -2.1, 0.7), (2.0, -0.9, 0.8))])        # the jaw
    for k in range(5):
        u = -1.5 + 0.75 * k
        icicle(Q(u, -1.45 + 0.12 * abs(k - 2), -0.7), (2.4, 3.6, 4.8, 3.3, 2.2)[k] * s * 0.8, 0.45 * s, 'krawedz2' if k % 2 else 'nieb', 4)
    for sx, z1 in ((-1, 11.0), (1, 9.6)):        # two horns swept back, one broken short; a splinter between them
        p0, p1, p2 = Q(sx * 2.0, 0.4, 4.6), Q(sx * 4.6, 1.8, 6.6), Q(sx * 5.6, 2.6, z1)
        limb('turk2', p0, p1, 1.15 * s, 0.9 * s, 6)
        limb('turk', p1 - (p1 - p0) * 0.06, p2, 0.92 * s, 0.0 if sx < 0 else 0.42 * s, 6)
    crystal(Q(0.3, 0.6, 5.0), H.to_3x3() @ Vector((0.05, 0.4, 1)), 5.0 * s, 0.85 * s, seed + 80, BLUE, 0.0, False, 6, 0.8 * s)


def unborn():
    # two hold the heart they came from over the cavern's mouth
    group('kolos_lewy')
    colossus(-21.5, 30.0, 0.0, 0.34, 1.08, 600, 0.05, [(-36.0, 27.0, 11.5), (-14.0, 33.0, 28.0)],
             [((-31.5, 22.8, 2.2), (0.35, -0.75, -0.45), (0, 0, 1), 0.35), ((-7.2, 35.2, 29.5), (0.75, 0.25, 0.35), (-0.45, -0.2, -0.9), -0.45)], (0.30, 0.25))
    group('kolos_prawy')
    colossus(21.5, 30.0, -0.8, -0.34, 1.08, 640, 0.02, [(14.0, 33.0, 28.5), (36.0, 27.0, 12.0)],
             [((7.2, 35.0, 30.5), (-0.75, 0.25, 0.35), (0.45, -0.2, -0.9), -0.45), ((32.0, 21.6, 2.6), (-0.3, -0.75, -0.45), (0, 0, 1), 0.35)], (0.18, -0.2))
    # the third drags itself out of the ridge into the bowl
    group('kolos_pelznie')
    colossus(45.0, -28.0, -4.5, -1.32, 1.12, 680, 0.42, [(38.0, -18.5, 7.0), (39.0, -43.0, 8.5)],
             [((31.5, -21.5, 1.7), (-0.95, -0.2, -0.12), (0, 0, 1), 0.3), ((32.5, -41.0, 1.7), (-0.95, 0.15, -0.12), (0, 0, 1), 0.3)], (-0.32, -0.12))
    group('kolos_lod')
    for i, (x, y, r, h) in enumerate(((52, -35, 5, 6), (53, -23, 5, 7), (47, -38, 3.4, 3.0))):
        rr = random.Random(700 + i)
        prism(('lod2', 'lod3')[i % 2], ngon(x, y, r, r * 0.9, 6, rr, 0.4 * i, 0.2), -1.5, h, 0.7, rr, 0.9)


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
                for t in ([q[0], q[1], q[2]], [q[0], q[2], q[3]]):        # outwards also where the bow draws in
                    nn = (t[1] - t[0]).cross(t[2] - t[0])
                    if nn.length > 1e-6:
                        poly(m, t if nn.y * s - 0.5 * nn.z > 0 else t[::-1])
            # the bulwark's inside and its cap
            if not gap(i, s):
                a, b = L[i][5], L[i + 1][5]
                wa, wb = max(0.05, abs(a.y) - 0.45), max(0.05, abs(b.y) - 0.45)
                q = [Vector((a.x - (0.45 if a.x > 11 else 0), s * wa * (0.86 if a.x > 11 else 1), DK - 0.1)), Vector((b.x - (0.6 if b.x > 11 else 0), s * wb * (0.86 if b.x > 11 else 1), DK - 0.1)),
                     Vector((b.x - (0.2 if b.x > 11 else 0), s * wb, b.z)), Vector((a.x - (0.2 if a.x > 11 else 0), s * wa, a.z))]
                n = (q[1] - q[0]).cross(q[2] - q[0])
                poly('drewno', q if n.y * -s > 0 else q[::-1])
                hull('burta', [a + Vector((0, s * 0.2, z)) for z in (0, 0.35)] + [b + Vector((0, s * 0.2, z)) for z in (0, 0.35)] + [Vector((a.x, s * (wa - 0.12), a.z + z)) for z in (0, 0.35)] + [Vector((b.x, s * max(0, wb - 0.12), b.z + z)) for z in (0, 0.35)])
    # the stern is broken open: the walk comes in here
    x, w, kz, gz = ST[0]
    hull('drewno', [(x - dx, sy * u * w, z) for sy in (-1, 1) for dx in (0, 0.5) for u, z in ((0.2, kz + 0.2), (0.82, 3.6), (0.93, DK - 0.1))])
    for sy in (-1, 1):
        hull('burta', [(x + dx, sy * (w - dy), z) for dx in (-0.58, 0.4) for dy in (-0.06, 0.9) for z in (DK - 1.4, gz + 0.6)])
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
    pts = [(-15, 0, 0.9), (-6, 0, -0.5), (6, 0, -0.5), (12.5, 0, 0.8), (15.6, 0, 3.4), (16.8, 0, 8.0), (17.2, 0, 13.65)]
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


def lamp():
    box('ogien', (0, 0, 0), (1.15, 1.15, 1.5))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (dx * 0.66, dy * 0.66, 0), (0.18, 0.18, 1.7))
    box('metal', (0, 0, -0.95), (1.6, 1.6, 0.3))
    cyl('metal', (0, 0, 0.82), 1.15, 0.75, 4, 0.2, (0, 0, math.pi / 4))
    cyl('snieg', (0, 0, 1.45), 0.5, 0.35, 5, 0.15)


def build_scene():
    fan()
    heart()
    tunnel()
    floor()
    ridge()
    walks()
    unborn()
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
    figure(-3.5, -64, 0, 0.1)
    figure(PROW.x + 1, PROW.y, PROW.z, 0.8)
    figure(*(SHIP @ Vector((0.5, 2.6, DK)))[:], 0.4)
    walker(-12, -28, 0.5, 1.35)
    walker(9.5, -41, -0.5, 1.2)
    walker(-14, -45, 0.9, 1.1)
    walker(0, 10, 0.0, 2.0)


SHOTS = [
    ((4.0, -92.0, 9.0), (0.0, 0.0, 26.0), 20, 'PERSP'),            # (1) the way in
    ((-3.0, -57.0, 8.5), (0.0, 20.0, 19.0), 19, 'PERSP'),          # (2) on the plaza
    ((-10.0, -14.0, 9.0), (4.0, 30.0, 17.0), 18, 'PERSP'),         # (3) the Elite's stage
    ((50.0, -120.0, 92.0), (0.0, -2.0, 12.0), 25, 'PERSP'),        # (4) from above
    ((0.0, 0.0, 320.0), (0.0, 0.0, 0.0), 0, 'ORTHO'),              # (5) top-down
    ((6.0, -30.0, 8.0), (-46.0, -8.0, 12.0), 22, 'PERSP'),         # (6) the ship
    ((-12.0, -36.0, 7.0), (44.0, -24.0, 12.0), 22, 'PERSP'),       # (7) the crawling colossus
    ((0.0, 22.0, 6.0), (0.0, 60.0, 7.0), 18, 'PERSP'),             # (8) inside the cavern
    ((60.0, 120.0, 60.0), (0.0, 20.0, 20.0), 25, 'PERSP'),         # (9) from behind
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
