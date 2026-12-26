"""Stare Wyrobisko v03 (swiat.stare-wyrobisko): the Old Quarry of Szepczące Łąki, a working kobold mine.

The bowl of v02 (its footprint, floor and rim heights: the terrain is cut to them) with everything in it built anew. The
rings of even terraces are gone: the horseshoe is cut in sectors, each with its own benches, one step profile a column
(`COLS`: height bands with their own depth), so the blocks taken out of the faces, the strata and the shadows are real:
  east      (-28..18)   the old overgrown benches,
  the fall  (18..50)    a wet natural cleft: the spring drops to a pool on a shelf and from it into the floor's basin,
  great face (50..108)  the sheer working face over the adit: drill rows, saw lines, the half-cut monolith, the scaffold,
  the wheel (108..142)  a deep bay with the kobolds' covered treadwheel house, its rope down the sledge ramp,
  the dens  (142..165)  small doors in the benches under patchwork awnings,
  the slide (165..208)  terraces that came down: the rubble fan one can walk up.
The adit (82) is the middle of it all: a cavern mouth in three timber frames, a shingled canopy, light deep inside. On the
floor: the rails, cart ruts, dust, puddles, the stone yard. West of the way in the foreman's court (the Elite): a stepped
seat made of an ore cart before a fan of tools, lamps and heaps of loot. Signs carry pictures only.

Units: 1 Blender unit = 1 stud; origin = the floor at the middle of the mouth line, the road from -Y. SOLIDS lists the
collision as it is built (tools/kit/world_models.py quarry_v03_collision), LIGHTS the lamps.

    /tmp/bpyenv/bin/python build_v03.py          -> v03.glb (pictures: tools/swiat/podglad_gracza.py, widoki_v03.py)
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else '.'
REF = 'world_old_quarry_01'
PREFIX = 'wyrob_'

PAL = {
    # cut limestone: warm, a step darker than v02 (pale stone burns out in the game), its strata, joints and tool marks
    'wap1': '#AFA083', 'wap2': '#998A6F', 'wap3': '#C2B495', 'wap_c': '#6C5F4C', 'zyla': '#9E7A50', 'zyla2': '#B79C70',
    # ledges, natural rock, wet rock, the adit's inside
    'polka': '#8A7D66', 'skala': '#8A8272', 'skala2': '#6F695D', 'skala3': '#9F9682', 'mokra': '#4E5552', 'glab': '#4A4036',
    # floor: gravel, dust, damp earth, ruts
    'zwir': '#978B73', 'zwir2': '#8A7E67', 'kurz': '#A99C80', 'ziemia': '#7C6A50', 'koleina': '#5B5040', 'kaluza': '#63716C',
    'trawa': '#6A9145', 'trawa2': '#557F39', 'mech': '#4A7038', 'lisc': '#4F7A3A', 'lisc2': '#628F40', 'brzoza': '#CFC9BA',
    'kora': '#4A3A2E', 'kwiat_z': '#E2BE45', 'kwiat_f': '#8E70B8',
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#3F2D20', 'stare': '#7E6A55', 'stare2': '#635443',
    'dach': '#5A4238', 'dach2': '#43322B', 'lina': '#B09A70',
    'metal': '#34343A', 'rdza': '#7A4A34', 'ruda2': '#3F8F72', 'zloto': '#D9A93A', 'czern': '#14100D',
    # the kobolds' rags, candles
    'lata1': '#8E4A3D', 'lata2': '#AF8447', 'lata3': '#466461', 'lata4': '#B8AA88', 'wosk': '#E6D9B4',
    'ogien': '#FFB35C', 'okno': '#F4B862',
    'woda': '#7FB6CC', 'piana': '#DCEBF0', 'woda3': '#467485',
}
ROUGH = {'kaluza': 0.1, 'metal': 0.5, 'rdza': 0.7, 'woda': 0.15, 'piana': 0.4, 'woda3': 0.08, 'zloto': 0.4}
METAL = {'metal': 0.5, 'zloto': 0.6}
EMIT = {'ogien': 4.0, 'okno': 1.8}
ALLPAL = PAL
LIGHTS, SOLIDS = [], []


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


CULL = None


def merge(src, m):
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: b.verts.new(XF @ v.co) for v in src.verts}
    src.normal_update()
    turn = XF.to_3x3()
    for f in src.faces:
        if CULL and CULL((turn @ f.normal).normalized(), XF @ f.calc_center_median()):
            continue
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class culled:
    """with culled(f): faces with f(normal, middle) (scene axes) are left out: they lie in the rock or on the ground."""

    def __init__(self, f):
        self.f = f

    def __enter__(self):
        global CULL
        self.old = CULL
        CULL = self.f

    def __exit__(self, *a):
        global CULL
        CULL = self.old


def flat_down(n, c):
    return n.z < -0.95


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


class scaled(place):
    """with scaled(c, s): the current frame moved to c and s times larger (no solids in it: `solid` knows no scale)."""

    def __init__(self, c, s):
        self.M = Matrix.Translation(Vector(c)) @ Matrix.Scale(s, 4)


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




# ---------------------------------------------------------------- helpers of this version
def quad(m, pts, want):
    """One flat face through `pts` (scene axes turned by XF), its front towards `want`."""
    p = [XF @ Vector(q) for q in pts]
    n = Vector((0, 0, 0))
    for i in range(1, len(p) - 1):
        n += (p[i] - p[0]).cross(p[i + 1] - p[0])
    if n.length < 1e-5:
        return
    if n.dot(XF.to_3x3() @ Vector(want)) < 0:
        p.reverse()
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    vs = [b.verts.new(q) for q in p]
    try:
        b.faces.new(vs)
    except ValueError:
        pass


def yaw_of():
    return math.atan2(XF[1][0], XF[0][0])


def solid(x0, x1, y0, y1, z0, z1, kind='box'):
    """A solid box of the current frame (turned about z only)."""
    c = XF @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    hx, hy = abs(x1 - x0) / 2, abs(y1 - y0) / 2
    SOLIDS.append((kind, (c.x - hx, c.x + hx), (c.y - hy, c.y + hy), (c.z + z0, c.z + z1), math.degrees(yaw_of()) % 360))


def solid_cyl(x, y, r, z0, z1):
    c = XF @ Vector((x, y, 0))
    SOLIDS.append(('cyl', (round(c.x, 2), round(c.y, 2)), round(r, 2), (round(c.z + z0, 1), round(c.z + z1, 1))))


def solid_ramp(a, b, half, za, zb):
    a, b = XF @ Vector((a[0], a[1], 0)), XF @ Vector((b[0], b[1], 0))
    L = math.hypot(b.x - a.x, b.y - a.y)
    cx, cy = (a.x + b.x) / 2, (a.y + b.y) / 2
    yaw = math.degrees(math.atan2(b.y - a.y, b.x - a.x)) - 90.0
    SOLIDS.append(('ramp', (cx - half, cx + half), (cy - L / 2, cy + L / 2), (a.z + za, a.z + zb), yaw % 360))


def lamp_at(p, power=240, col=(1.0, 0.66, 0.34)):
    LIGHTS.append((tuple(XF @ Vector(p)), power, col))


def lantern(c, s=1.0, light=True):
    """A squat mine lantern on whatever is under c (its foot)."""
    x, y, z = c
    cyl('metal', (x, y, z), 0.42 * s, 0.16 * s, 5)
    cyl('ogien', (x, y, z + 0.16 * s), 0.3 * s, 0.7 * s, 5, 0.34 * s)
    cyl('metal', (x, y, z + 0.86 * s), 0.52 * s, 0.4 * s, 5, 0.1 * s)
    if light:
        lamp_at((x, y, z + 0.6 * s))


def candle(c, h=0.7, r=0.16):
    x, y, z = c
    cyl('wosk', (x, y, z), r, h, 5, r * 0.85)
    cyl('ogien', (x, y, z + h), r * 0.62, r * 2.6, 4, 0.0)


def candles(c, n, spread, seed, light=False):
    rr = random.Random(seed)
    x, y, z = c
    for i in range(n):
        a, d = i * 2.4, spread * math.sqrt((i + 0.4) / n)
        candle((x + d * math.cos(a), y + d * math.sin(a), z), rr.uniform(0.35, 1.05), rr.uniform(0.13, 0.22))
    if light:
        lamp_at((x, y, z + 1.4))


def post_lamp(c, h=4.2, lean=0.0, light=True):
    x, y, z = c
    limb('belki', (x, y, z - 0.6), (x + lean, y, z + h), 0.3, 0.22, 5)
    box('drewno', (x + lean, y, z + h + 0.08), (1.0, 1.0, 0.2), (0, 0, 0.4))
    lantern((x + lean, y, z + h + 0.18), 1.0, light)
    solid_cyl(x, y, 0.45, -0.5 + z, z + h + 1)


def barrel(c, h=2.6, r=1.0, rot=(0, 0, 0)):
    M = mtx(c, rot)
    for z0, z1, r0, r1 in ((0, h * 0.5, r * 0.82, r), (h * 0.5, h, r, r * 0.82)):
        hull('stare2', [(q * math.cos(math.tau * i / 7), q * math.sin(math.tau * i / 7), zz) for i in range(7)
                        for q, zz in ((r0, z0), (r1, z1))], M)
    for zz in (h * 0.24, h * 0.76):
        hull('metal', [(r * 0.97 * math.cos(math.tau * i / 7), r * 0.97 * math.sin(math.tau * i / 7), zz + dz)
                       for i in range(7) for dz in (-0.1, 0.1)], M)


def crate(c, s=2.0, rz=0.0):
    x, y, z = c
    box('deski', (x, y, z + s / 2), (s, s, s), (0, 0, rz))
    for dz in (0.14, s - 0.14):
        box('belki', (x, y, z + dz), (s + 0.16, s + 0.16, 0.26), (0, 0, rz))


def loot(c, s=1.0, seed=0, chest=True):
    """A kobold's heap: coins, copper-green ore, a chest with its lid up, a barrel's hoop, a big spoon of a shovel."""
    rr = random.Random(seed)
    with place(c, rz=rr.uniform(0, 6)):
        cyl('zloto', (0, 0, -0.1), 1.7 * s, 0.85 * s, 8, 0.4 * s)
        cyl('zloto', (1.3 * s, 0.7 * s, -0.1), 0.9 * s, 0.45 * s, 6, 0.25 * s)
        for i in range(4):
            a = rr.uniform(0, 6.28)
            rock('ruda2' if i % 2 else 'rdza', (1.5 * s * math.cos(a), 1.5 * s * math.sin(a), 0.3 * s),
                 (0.5 * s, 0.42 * s, 0.5 * s), seed + i, 7)
        if chest:
            with place((-1.5 * s, 1.0 * s, 0), rz=0.7):
                box('stare2', (0, 0, 0.65 * s), (2.2 * s, 1.4 * s, 1.3 * s))
                box('metal', (0, 0, 0.65 * s), (0.34 * s, 1.5 * s, 1.36 * s))
                box('zloto', (0, 0, 1.36 * s), (1.9 * s, 1.1 * s, 0.24 * s))
                box('deski', (0, 0.85 * s, 1.75 * s), (2.3 * s, 0.3 * s, 1.3 * s), (-0.35, 0, 0))


def patchwork(pts, n, seed, sag=0.4):
    """A ragged cloth of n strips between the corners pts = (back left, back right, front right, front left): every
    strip its own colour and length, seen from above and below."""
    rr = random.Random(seed)
    A, B, C, D = [Vector(p) for p in pts]
    cols = ['lata1', 'lata4', 'lata2', 'lata3', 'lata1', 'lata2', 'lata4']
    k0 = rr.randrange(7)
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n + (0.02 if i < n - 1 else 0)
        a, b = A.lerp(B, t0), A.lerp(B, t1)
        k = rr.uniform(0.86, 1.18)
        c, d = b + (D.lerp(C, t1) - b) * k, a + (D.lerp(C, t0) - a) * (k * rr.uniform(0.92, 1.05))
        mid0, mid1 = (a + d) / 2 - Vector((0, 0, sag)), (b + c) / 2 - Vector((0, 0, sag))
        up = Vector((0, 0, 0.12 + 0.02 * (i % 2)))
        m = cols[(k0 + i) % 7]
        for q in ((a, b, mid1, mid0), (mid0, mid1, c, d)):
            quad(m, [p + up for p in q], (0, 0, 1))
            quad(m, q, (0, 0, -1))
        quad(m, (d, c, c + up, d + up), (d + c) / 2 - (a + b) / 2)


def rags(a, b, n, sag, seed):
    """A line of small rags between two points."""
    rr = random.Random(seed)
    a, b = Vector(a), Vector(b)
    pt = lambda t: a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
    for i in range(6):
        beam('lina', pt(i / 6), pt((i + 1) / 6), 0.1)
    side = (b - a).normalized()
    nrm = Vector((-side.y, side.x, 0)) * 0.05
    for i in range(n):
        p = pt((i + 0.5) / n)
        w, h = rr.uniform(0.45, 0.75), rr.uniform(1.0, 1.9)
        hull(['lata1', 'lata2', 'lata3', 'lata4'][i % 4],
             [p - side * w + nrm, p + side * w + nrm, p - side * w - nrm, p + side * w - nrm,
              p + side * rr.uniform(-0.3, 0.3) - Vector((0, 0, h))])


def ladder(a, b, w=1.4, step=1.0):
    a, b = Vector(a), Vector(b)
    d = b - a
    side = Vector((-d.y, d.x, 0))
    side = (side if side.length > 1e-3 else Vector((1, 0, 0))).normalized() * w / 2
    for s in (-1, 1):
        beam('drewno', a + side * s, b + side * s, 0.24)
    for i in range(1, int(d.length / step)):
        p = a + d * (i * step / d.length)
        beam('stare', p - side * 1.12, p + side * 1.12, 0.16)


# ---------------------------------------------------------------- the horseshoe
CX, CY = 0.0, 8.0
RX, RY = 35.0, 29.0                 # the floor's ellipse; every depth `d` is studs behind it
HS = [8.0, 16.0, 24.0, 32.0]        # the old benches; the cliff over them to 44, the rim to 49
A0, A1 = -28.0, 208.0
TAPER = 54.0
RIM_D, OUT_D = 25.5, 34.0


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def fall(a):
    """1 behind, down to the ground at both ends of the horseshoe."""
    d = min(a - A0, A1 - a)
    return 0.1 + 0.9 * smooth(d / TAPER) if d >= 0 else 0.0


def P(a, d, z=0.0):
    r = math.radians(a)
    return (CX + (RX + d) * math.cos(r), CY + (RY + d) * math.sin(r), z)


def fr(a, d):
    """The point of the face d at the angle a and the yaw that turns +Y into the rock, +X along it (towards the east)."""
    r = math.radians(a)
    x, y, _ = P(a, d)
    nx, ny = math.cos(r) / (RX + d), math.sin(r) / (RY + d)
    return x, y, math.atan2(-nx, ny)


def polar(x, y):
    """(angle, depth) of a point"""
    a = math.degrees(math.atan2((y - CY) / RY, (x - CX) / RX))
    a = a + 360 if a < -90 else a
    d = 0.0
    for _ in range(12):
        e = math.hypot((x - CX) / (RX + d), (y - CY) / (RY + d))
        d += (e - 1) * (RX + RY + 2 * d) / 2
    return math.degrees(math.atan2((y - CY) / (RY + d), (x - CX) / (RX + d))) % 360 if a > 90 else \
        math.degrees(math.atan2((y - CY) / (RY + d), (x - CX) / (RX + d))), d


BED = [0, 2.7, 5.2, 8, 10.6, 13.2, 15, 16, 18.8, 21.4, 24, 26.7, 29.4, 32]
FALL_A, ADIT_A, WHEEL_A, SLIDE_A = 35.0, 82.0, 125.0, 174.0
ADIT_W = (72.0, 92.0)
CLIFF = []       # (a0, a1, the foremost depth)
COLS = []        # (a0, a1, [(z0, z1, d, material)])  z before `fall`


def stone(z, rr):
    if 10.4 < z < 13.0:
        return rr.choice(['zyla', 'zyla', 'wap2'])
    if 21.0 < z < 23.8:
        return rr.choice(['wap2', 'wap2', 'wap1'])
    return rr.choice(['wap1', 'wap1', 'wap2', 'wap3', 'wap1'])


def sector(a):
    return ('east' if a < 18 else 'fall' if a < 50 else 'face' if a < 108 else 'wheel' if a < 142 else
            'dens' if a < 165 else 'slide')


BENCH = {'east': ((0, 8), (6, 16), (12, 24), (18, 32)), 'face': ((0, 15), (8, 32)),
         'wheel': ((0, 8), (14, 26), (19, 32)), 'dens': ((-0.6, 6.5), (6, 15), (12.5, 24), (18, 32)),
         'slide': ((0.5, 8), (7, 16), (13, 24), (18.5, 32))}


def courses(tiers, rr, rough):
    out, z0 = [], 0.0
    col = rr.uniform(-0.55, 0.55) * rough
    for ti, (d, zt) in enumerate(tiers):
        gap = (tiers[ti + 1][0] if ti + 1 < len(tiers) else 23.0) - d
        cuts = [z0] + [b for b in BED if z0 + 1.2 < b < zt - 1.2 and rr.random() < 0.8] + [zt]
        n = len(cuts) - 1
        for i in range(n):
            j = col + rr.choice([0, 0, 0.35, -0.35, 0.7]) * rough
            if n > 1 and i == n - 1 and gap > 4 and rr.random() < 0.34:
                j += rr.uniform(1.6, 2.6)          # a block already taken off the edge
            elif i == 0 and rr.random() < 0.16:
                j -= rr.uniform(1.0, 1.9)          # one left standing at the foot
            out.append((cuts[i], cuts[i + 1], d + j, stone((cuts[i] + cuts[i + 1]) / 2, rr)))
        z0 = zt
    return out


def make_cols():
    rr = random.Random(303)
    edges = [A0, 18.0, 50.0, 72.0, 92.0, 108.0, 142.0, 165.0, 188.0, A1]
    angs = []
    for lo, hi in zip(edges, edges[1:]):
        n = max(1, round((hi - lo) / (5.6 if lo in (50.0, 92.0, 108.0, 142.0) else 6.4)))
        w = [rr.uniform(0.75, 1.3) for _ in range(n)]
        t = lo
        for q in w:
            angs.append(t)
            t += (hi - lo) * q / sum(w)
    angs.append(A1)
    for a0, a1 in zip(angs, angs[1:]):
        am = (a0 + a1) / 2
        s = sector(am)
        if s == 'fall':
            k = abs(am - FALL_A) / 16
            c = [(0, 6.5, 6.0 - 4 * k, 'mokra'), (6.5, 13, 7.4 - 4.4 * k, 'mokra'), (13, 21.6, 8.6 - 5 * k, 'skala2'),
                 (21.6, 27, 17.5 - 3 * k, 'mokra' if k < 0.5 else 'skala2'), (27, 32, 18.6 - 2 * k, 'skala2')]
            c = [(p, q, d + rr.uniform(-0.6, 0.6), m) for p, q, d, m in c]
        elif ADIT_W[0] < am < ADIT_W[1]:
            c = [(0, 12.4, 12.0, 'glab')] + [b for b in courses(BENCH[s], rr, 0.6) if b[1] > 13]
            c[1] = (12.4, c[1][1], 0.0, c[1][3])
            c = [c[0]] + [b if b[0] >= 12.4 else (12.4,) + b[1:] for b in c[1:]]
        else:
            c = courses(BENCH[s], rr, {'face': 0.75, 'slide': 1.7, 'east': 1.2}.get(s, 1.0))
            if s == 'slide' and abs(am - SLIDE_A) < 9:      # the benches under the slide are broken back
                c = [(p, q, d + (3.0 if d < 17 else 1.0) + rr.uniform(-1, 1), m) for p, q, d, m in c]
        COLS.append((a0, a1, c))


def front(a, z0, z1):
    """The foremost depth of the faces at the angle a between two heights (before `fall`)."""
    if z0 >= 32:                                         # the wild rock over the benches
        return min([d for a0, a1, d in CLIFF if a0 - 1.2 <= a <= a1 + 1.2] or [22.5])
    best = 99.0
    for a0, a1, c in COLS:
        if a0 - 0.8 <= a <= a1 + 0.8:
            best = min([best] + [b[2] for b in c if b[1] > z0 + 0.05 and b[0] < z1 - 0.05])
    return best


def zz(z, a):
    return -1.0 if z <= 0 else z * fall(a)


def inward(a):
    x, y, rz = fr(a, 0)
    return Vector((math.sin(rz), -math.cos(rz), 0))


SEAM = (('wap2', 0.0), ('zyla', 0.16), ('wap1', 0.38), ('zyla2', 0.5), ('zyla', 0.68), ('wap2', 0.84))


def seam_z(k, a, z0, z1):
    """The k-th joint of the ochre seam at the angle a: neighbours meet in it, it runs crooked along the face."""
    t = SEAM[k][1] + (random.Random(round(a * 100) * 31 + k).uniform(-0.055, 0.055) if k else 0) if k < len(SEAM) else 1.0
    return z0 + (z1 - z0) * t


def walls():
    global G
    rr = random.Random(11)
    for ci, (a0, a1, c) in enumerate(COLS):
        am = (a0 + a1) / 2
        s = sector(am)
        G = 'sciany' if am < 72 else 'sciany2' if am < 142 else 'sciany3'
        inn = inward(am)
        for i, (z0, z1, d, m) in enumerate(c):
            if m == 'zyla':                      # no flat orange block: thin beds of ochre between the pale ones
                for k, (bed, _) in enumerate(SEAM):
                    lo, hi = [[zz(seam_z(k + e, q, z0, z1), q) for q in (a0, a1)] for e in (0, 1)]
                    quad(bed, (P(a0, d, lo[0]), P(a1, d, lo[1]), P(a1, d, hi[1]), P(a0, d, hi[0])), inn)
                m = 'wap2'
            else:
                quad(m, (P(a0, d, zz(z0, a0)), P(a1, d, zz(z0, a1)), P(a1, d, zz(z1, a1)), P(a0, d, zz(z1, a0))), inn)
            d2 = c[i + 1][2] if i + 1 < len(c) else 24.0
            if abs(d2 - d) > 0.01:
                up = d2 > d
                mm = ('polka' if d2 - d > 1.2 else m) if up else ('glab' if z1 < 13 else m)
                quad(mm, (P(a0, d, zz(z1, a0)), P(a1, d, zz(z1, a1)), P(a1, d2, zz(z1, a1)), P(a0, d2, zz(z1, a0))),
                     (0, 0, 1 if up else -1))
        # the side of whatever stands further out than its neighbour
        nxt = COLS[ci + 1][2] if ci + 1 < len(COLS) else [(0, 32, 24.0, 'wap1')]
        for left, right, sg in ((c, nxt, 1), (nxt, c, -1)):
            cuts = sorted({b[0] for b in left + right} | {b[1] for b in left + right})
            r = math.radians(a1)
            along = Vector((-math.sin(r), math.cos(r), 0)) * sg
            for u, v in zip(cuts, cuts[1:]):
                p = next(b for b in left if b[0] <= u and b[1] >= v)
                q = next(b for b in right if b[0] <= u and b[1] >= v)
                if p[2] < q[2] - 0.01:
                    quad({'glab': 'wap_c', 'zyla': 'wap2'}.get(p[3], p[3]), (P(a1, p[2], zz(u, a1)), P(a1, q[2], zz(u, a1)), P(a1, q[2], zz(v, a1)),
                                P(a1, p[2], zz(v, a1))), along)
        if ci == 0:
            for b in c:
                quad(b[3], (P(a0, b[2], zz(b[0], a0)), P(a0, 24, zz(b[0], a0)), P(a0, 24, zz(b[1], a0)), P(a0, b[2], zz(b[1], a0))),
                     (math.sin(math.radians(a0)), -math.cos(math.radians(a0)), 0))
        marks(a0, a1, c, s, inn, rr)
        # turf on the benches: thick in the old east, thin where they work
        G = 'zielen'
        for i in range(len(c)):
            d, z1 = c[i][2], c[i][1]
            d2 = c[i + 1][2] if i + 1 < len(c) else 23.4
            if d2 - d > 3 and rr.random() < {'east': 0.95, 'fall': 0.8, 'face': 0.12, 'wheel': 0.0, 'dens': 0.3, 'slide': 0.55}[s]:
                w0, w1 = [min(rr.uniform(1.4, 5.4), d2 - d + 0.3) for _ in range(2)]
                e0, e1 = zz(z1, a0) + 0.2, zz(z1, a1) + 0.2
                q = [P(a0, d2 - w0, e0), P(a1, d2 - w1, e1), P(a1, d2 + 0.1, e1 + 0.15), P(a0, d2 + 0.1, e0 + 0.15)]
                quad('trawa' if ci % 3 else 'trawa2', q, (0, 0, 1))
                drop = [rr.uniform(0.3, 2.2) if w > d2 - d else 0.4 for w in (w0, w1)]
                quad('mech', (q[0], q[1], P(a1, d2 - w1 - 0.12, e1 - drop[1]), P(a0, d2 - w0 - 0.12, e0 - drop[0])), inn)
        # what they stop: one box a bench
        i = 0
        while i < len(c):
            k = i
            while k + 1 < len(c) and abs(c[k + 1][2] - c[i][2]) < 1.5:
                k += 1
            if c[i][3] != 'glab' or c[i][2] > 11:
                d = sum(b[2] for b in c[i:k + 1]) / (k - i + 1)
                z0 = -1.0 if c[i][0] == 0 or c[i - 1][2] <= c[i][2] else c[i][0] * min(fall(a0), fall(a1))
                top = c[k][1] * (fall(a0) + fall(a1)) / 2
                if top > 0.5:
                    face_box(a0, a1, d, min(24.5, (c[k + 1][2] + 2.0) if k + 1 < len(c) else 24.5), z0, top)
            i = k + 1


def face_box(a0, a1, d, back, z0, z1):
    p, q = Vector(P(a0, d)), Vector(P(a1, d))
    mid = (p + q) / 2
    rz = math.atan2(p.y - q.y, p.x - q.x)
    depth = max(1.5, back - d)
    with place((mid.x, mid.y, 0), rz=rz):
        w = (p - q).length / 2 + 0.25
        solid(-w, w, 0, depth, z0, z1)


def marks(a0, a1, c, s, inn, rr):
    """Tool marks in the dark tone, a thumb's breadth over the faces: drill rows, saw lines, seams."""
    for (z0, z1, d, m) in c:
        if m in ('glab', 'mokra', 'skala2') or z1 - z0 < 1.6:
            continue
        p, q = Vector(P(a0, d)), Vector(P(a1, d))
        L = (q - p).length
        f = fall((a0 + a1) / 2)
        lo, hi = zz(z0, a0) if z0 else 0.0, z1 * f
        if hi - lo < 1.4:
            continue
        ends = [(zz(z0, a) if z0 else 0.0, zz(z1, a)) for a in (a0, a1)]          # the courses run down with the horseshoe

        def pt(t, z):
            foot_, head_ = [ends[0][i] + (ends[1][i] - ends[0][i]) * t for i in (0, 1)]
            return tuple(p.lerp(q, t) + inn * 0.07 + Vector((0, 0, foot_ + (z - lo) / (hi - lo) * (head_ - foot_))))
        k = rr.random()
        fresh = s in ('face', 'wheel', 'dens')
        if k < (0.36 if fresh else 0.08):                                  # half drill holes down from the edge
            n = int(L / 0.95)
            h = (hi - lo) * rr.uniform(0.45, 0.95)
            i0, i1 = (0, n) if rr.random() < 0.4 else (rr.randint(0, n // 2), n) if rr.random() < 0.5 else (0, rr.randint(n // 2, n))
            for i in range(i0, i1):
                t = (i + 0.5) / n
                w = 0.1 / L
                e = h * rr.uniform(0.55, 1.0)
                quad('wap_c', (pt(t - w, hi - 0.06), pt(t + w, hi - 0.06), pt(t + w, hi - e), pt(t - w, hi - e)), inn)
        elif k < (0.6 if fresh else 0.24):                               # saw lines
            for i in range(rr.randint(2, 3)):
                z = lo + (hi - lo) * rr.uniform(0.15, 0.85)
                dz = rr.uniform(-0.25, 0.25)
                quad('wap_c', (pt(0.04, z), pt(0.96, z + dz), pt(0.96, z + dz + 0.13), pt(0.04, z + 0.13)), inn)
        elif k < 0.84 and L > 3.4:                                         # an open joint: two blocks to the column
            t = rr.uniform(0.35, 0.65)
            w = 0.11 / L
            quad('wap_c', (pt(t - w, lo + 0.02), pt(t + w, lo + 0.02), pt(t + w * 1.6, hi - 0.02), pt(t - w * 1.6, hi - 0.02)), inn)


def outside(n, c):
    """Faces that look into the hill, or down on the bench under them."""
    out = Vector(((c.x - CX) / RX ** 2, (c.y - CY) / RY ** 2, 0)).normalized()
    return n.dot(out) > 0.55 or n.z < -0.9


def cliff():
    """The wild rock over the benches (32 -> 44): leaning columns of three strata, deep cracks, buttresses that come down
    over the top bench, no even crown; the spring's notch in it."""
    global G
    G = 'urwisko'
    rr = random.Random(23)
    a = A0
    angs = [A0]
    while a < A1 - 3:
        a += rr.uniform(2.6, 7.0)
        angs.append(min(a, A1))
    for a0, a1 in zip(angs, angs[1:]):
        am = (a0 + a1) / 2
        notch = abs(am - FALL_A) < 3.6
        big = rr.random() < 0.26 and not notch
        jut = rr.uniform(1.6, 3.4) if big else 0.0
        peak = rr.uniform(1.5, 4.0) if big else rr.uniform(-1.8, 1.4)
        ends = [(q, fall(q)) for q in (a0, a1)]
        cuts = [0.0, rr.uniform(0.28, 0.42), rr.uniform(0.6, 0.76), 1.0]
        off = [(-jut + rr.uniform(-0.2, 0.9), -jut + rr.uniform(-0.5, 0.6)), (-jut + rr.uniform(-1.0, 0.4), -jut + rr.uniform(-0.6, 0.9)),
               (-jut * 0.6 + rr.uniform(-1.3, 0.3), -jut * 0.5 + rr.uniform(-0.6, 1.0))]
        CLIFF.append((a0, a1, 23 + min(off[bi][0] for bi in range(3)) - 0.6))
        # the joints between the strata run crooked: every corner has its own height, the heads are broken
        lev = [[cuts[bi] + (rr.uniform(-0.09, 0.09) if 0 < bi < 3 else 0) for bi in range(4)] for _ in range(4)]
        head = [rr.uniform(-1.6, 1.0) for _ in range(4)]
        bands = ((0, 1), (1, 2), (2, 3)) if rr.random() < 0.6 else ((0, 1), (1, 3)) if rr.random() < 0.6 else ((0, 2), (2, 3))
        with culled(outside):
            for lo_i, hi_i in bands:
                pts = []
                for e, (q, f) in enumerate(ends):
                    b, t = 32 * f, (44 + peak - (4.0 if notch else 0)) * f
                    H_ = lambda k, i_: b + (t - b) * lev[k][i_] + (head[k] * f if i_ == 3 and not notch else 0)
                    n_ = 2.0 if notch else 0.0
                    qi = q + (0.5 if e == 0 else -0.5) * rr.uniform(0, 1.6)
                    pts += [P(q, 23 + off[lo_i][0] + n_, H_(e, lo_i) - (0.6 if lo_i == 0 else 0.05)), P(qi, 23 + off[hi_i - 1][1] + n_ + rr.uniform(0, 0.9), H_(e, hi_i)),
                            P(q, 26.8, H_(e + 2, lo_i) - 0.05), P(q, 26.8, H_(e + 2, hi_i))]
                qm = am + rr.uniform(-1, 1)            # an edge standing out of the middle
                fm = fall(qm)
                zm = 32 * fm + 12 * fm * ((cuts[lo_i] + cuts[hi_i]) / 2 + rr.uniform(-0.08, 0.08))
                pts.append(P(qm, 23 + min(off[lo_i][0], off[hi_i - 1][1]) - rr.uniform(0.3, 1.3) + n_, zm))
                hull(rr.choice(['skala', 'skala2', 'skala3', 'skala']) if not notch else 'mokra', pts)
        if fall(am) > 0.25:
            face_box(a0, a1, 23 - jut, 26.5, 32 * fall(am) - 0.5, (43.5 + min(peak, 0)) * fall(am))
    # great blocks that slid half off the crown, some with turf still on them
    for i, (q, d, s, z) in enumerate(((-6, 21.5, 2.6, 33), (12, 24, 3.4, 40), (54, 22.0, 3.0, 34.5), (66, 23.5, 3.8, 42),
                                      (101, 23.0, 3.4, 41.5), (113, 21.0, 2.2, 33), (138, 23.5, 4.0, 41), (151, 21.5, 2.6, 33.4),
                                      (170, 23.0, 3.6, 40), (190, 22.0, 3.0, 35))):
        x, y, _ = P(q, d)
        rock(['skala', 'skala3', 'skala2'][i % 3], (x, y, z * fall(q)), (s * 1.25, s, s * 1.15), 1700 + i, 12)


def rim():
    """The turf from the crown out into the hill, its lip hanging over the rock; tors, bushes and trees on it."""
    global G
    rr = random.Random(29)
    n = 46
    prof = lambda q, k: ((24.2 + rr2[k][0], 44.7), (28.5, 47.6 + rr2[k][1]), (35.9, 49.0), (37.0, 44.0))
    foot = lambda z, q, j: z * fall(q) - (6.0 * (1 - fall(q)) if j == 3 else 0)
    rr2 = [(rr.uniform(-1.4, 1.2), rr.uniform(-0.5, 0.6)) for _ in range(n + 1)]
    G = 'skarpa'
    for i in range(n):
        q0, q1 = A0 + (A1 - A0) * i / n, A0 + (A1 - A0) * (i + 1) / n
        A, B = prof(q0, i), prof(q1, i + 1)
        for j in range(3):
            pts = [P(q0, A[j][0], A[j][1] * fall(q0)), P(q1, B[j][0], B[j][1] * fall(q1)),
                   P(q1, B[j + 1][0], foot(B[j + 1][1], q1, j + 1)), P(q0, A[j + 1][0], foot(A[j + 1][1], q0, j + 1))]
            for tri in ((0, 1, 2), (0, 2, 3)):
                quad('trawa2' if noise(i, j * 2.2, 3.1, 9) > 0.62 else 'trawa', [pts[t] for t in tri], (0, 0, 1))
        lip = [rr.uniform(0.5, 2.6), rr.uniform(0.5, 2.6)]
        quad('mech', (P(q0, A[0][0], A[0][1] * fall(q0)), P(q1, B[0][0], B[0][1] * fall(q1)),
                      P(q1, B[0][0] - 0.3, B[0][1] * fall(q1) - lip[1]), P(q0, A[0][0] - 0.3, A[0][1] * fall(q0) - lip[0])), inward((q0 + q1) / 2))
    step = (A1 - A0) / n
    q = A0
    while q < A1 - 0.1:                          # what carries a player on it: wedges up into the hill, short ones where
        w = step if q < 26 or q > 153 else 2 * step                                       # it climbs along the arc
        m = q + w / 2
        if fall(m) > 0.2:
            half = (Vector(P(q, 36)) - Vector(P(q + w, 36))).length / 2 + 0.3
            solid_ramp(P(m, 25.4), P(m, 35.8), half, 45.6 * fall(m), 49.4 * fall(m))
            x, y, rz = fr(m, 26.0)
            with place((x, y, 0), rz=rz):
                solid(-half, half, 0, 11.4, -1.0, 45.0 * fall(m))
        q += w
    for q, sg in ((A0, -1), (A1, 1)):            # its two ends, closed
        A = prof(q, 0 if sg < 0 else n)
        along = (-math.sin(math.radians(q)) * sg, math.cos(math.radians(q)) * sg, 0)
        quad('trawa2', [P(q, A[0][0], -1)] + [P(q, d_, z_ * fall(q)) for d_, z_ in A[:3]] + [P(q, 37, -1.5)], along)
    G = 'urwisko'
    with culled(flat_down):
        for i, (q, d, s) in enumerate(((-12, 28, 2.4), (22, 29, 3.0), (48, 27, 2.4), (94, 29, 3.6), (120, 27.5, 2.6), (146, 29, 3.2),
                                       (182, 28, 2.8), (199, 29, 2.0))):
            x, y, _ = P(q, d)
            z = rim_z(x, y)
            rock(['skala3', 'skala', 'skala2'][i % 3], (x, y, z + s * 0.3), (s * 1.5, s * 1.1, s * 1.2), 1800 + i, 11, flat=0.4)
            rock('skala2', (x + s, y - s * 0.6, z + s * 0.2), (s * 0.7, s * 0.6, s * 0.8), 1850 + i, 8, flat=0.4)
            solid_cyl(x, y, s * 1.2, z - 1.0, z + s)
    # both ends of the horseshoe run out in boulders, not in a wall
    for i, (q, d, s, h) in enumerate(((-29, 2, 2.2, 1.6), (-30, 8, 3.0, 2.4), (-29.5, 15, 3.4, 3.2), (-30.5, 22, 3.6, 4.2), (-29.5, 29, 3.8, 4.6),
                                      (209, 3, 2.4, 1.8), (210, 9, 3.2, 2.6), (209.5, 16, 3.4, 3.6), (210.5, 23, 3.8, 4.4), (209.5, 30, 3.8, 4.8))):
        x, y, _ = P(q, d)
        rock(['skala', 'wap2', 'skala3'][i % 3], (x, y, h * 0.35), (s * 1.15, s, h), 1900 + i, 12, flat=0.4)
        solid_cyl(x, y, s * 0.95, -0.5, h)


def rim_z(x, y):
    a, d = polar(x, y)
    pr = ((24.2, 44.7), (28.5, 47.6), (35.9, 49.0), (37.0, 44.0))
    for (d0, z0), (d1, z1) in zip(pr, pr[1:]):
        if d <= d1:
            return (z0 + (z1 - z0) * max(0, (d - d0) / (d1 - d0))) * fall(a)
    return 43.0 * fall(a)


def bench_z(x, y):
    """The top of the bench or the rim under a point."""
    a, d = polar(x, y)
    if a > 270:
        a -= 360
    if d > 24.2:
        return rim_z(x, y)
    for a0, a1, c in COLS:
        if a0 <= a <= a1:
            z = 0.0
            for b in c:
                if b[2] <= d:
                    z = b[1]
                else:
                    break
            return z * fall(a)
    return 0.0


# ---------------------------------------------------------------- the spring, its shelf pool, the fall and the basin
def ring_pts(cx, cy, rx, ry, n, seed, z, rag=0.14):
    rr = random.Random(seed)
    return [(cx + rx * k * math.cos(math.tau * i / n), cy + ry * k * math.sin(math.tau * i / n), z)
            for i in range(n) for k in (1 + rr.uniform(-rag, rag),)]


def sheet(m, top, bottom, bulge, seed, rows=4, wob=0.3):
    """Falling water between two edges ((x, y, z) left, right): panes bent outwards, their sides never straight."""
    rr = random.Random(seed)
    a, b = [Vector(p) for p in top]
    c, d = [Vector(p) for p in bottom]
    line = []
    for i in range(rows + 1):
        t = i / rows
        out = Vector((0, -bulge * math.sin(math.pi * min(1, t * 1.15)) * (1 - 0.3 * t), 0))
        w = wob if 0 < i < rows else 0
        line.append((a.lerp(c, t) + out + Vector((rr.uniform(-w, w), 0, 0)), b.lerp(d, t) + out + Vector((rr.uniform(-w, w), 0, 0))))
    for (p, q), (r, s) in zip(line, line[1:]):
        mid0, mid1 = (p + q) / 2 + Vector((0, -0.25, 0)), (r + s) / 2 + Vector((0, -0.25, 0))
        quad(m, (p, mid0, mid1, r), (0, -1, 0.1))
        quad(m, (mid0, q, s, mid1), (0, -1, 0.1))


def streak(top, bottom, w0, w1, bulge, seed):
    """A torn ribbon of foam: a point above, widening and splitting on its way down."""
    rr = random.Random(seed)
    a, b = Vector(top), Vector(bottom)
    pts = []
    for i in range(5):
        t = i / 4
        out = Vector((0, -bulge * math.sin(math.pi * min(1, t * 1.15)) * (1 - 0.3 * t) - 0.34, 0))
        pts.append((a.lerp(b, t) + out + Vector((rr.uniform(-0.3, 0.3), 0, 0)), w0 + (w1 - w0) * t * rr.uniform(0.6, 1.3)))
    for (p, u), (q, v) in zip(pts, pts[1:]):
        quad('piana', (p - Vector((u, 0, 0)), p + Vector((u, 0, 0)), q + Vector((v, 0, 0)), q - Vector((v, 0, 0))), (0, -1, 0.1))


BASIN = (26.0, 23.4)


def waterfall():
    global G
    x, y, rz = fr(FALL_A, 0)
    rr = random.Random(41)
    with place((x, y, 0), rz=rz):                # -Y to the floor, +Y into the rock
        G = 'urwisko'
        with culled(lambda n, c: outside(n, c) and n.z > -0.9 or n.z < -0.95 and c.z < 1):
            # the cleft's two flanks: great leaning columns from the floor to the crown, broken in steps
            for (cx, cy, hx, hy, h, lean, m) in ((-10.4, 3.0, 3.6, 4.2, 25.5, 1.6, 'skala2'), (-7.0, 1.0, 2.6, 3.0, 13.5, 0.8, 'mokra'),
                                                 (-12.6, 8.5, 3.0, 4.0, 36.0, 1.6, 'skala'), (-6.6, 10.5, 2.4, 3.6, 30.0, 1.0, 'mokra'),
                                                 (9.6, 3.0, 3.4, 4.4, 28.0, 1.8, 'skala2'), (6.6, 0.4, 2.4, 2.8, 10.0, 0.7, 'mokra'),
                                                 (11.8, 9.0, 3.2, 4.0, 38.5, 1.6, 'skala'), (6.4, 11.0, 2.2, 3.4, 27.5, 0.8, 'mokra'),
                                                 (-3.8, 3.6, 1.7, 2.4, 16.8, 0.6, 'skala2'), (3.9, 4.0, 1.6, 2.2, 19.0, 0.6, 'mokra')):
                pts = []
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    pts.append((cx + sx * hx * rr.uniform(0.85, 1.12), cy + sy * hy * rr.uniform(0.85, 1.1), -0.8))
                    pts.append((cx + sx * hx * 0.9 + rr.uniform(-0.3, 0.3), cy + sy * hy * 0.85 + lean * 0.5, h * 0.55))
                    pts.append((cx + sx * hx * 0.62, cy + sy * hy * 0.6 + lean, h - (2.0 if sy < 0 else 0) + rr.uniform(-0.8, 0.8)))
                hull(m, pts)
                solid(cx - hx * 0.85, cx + hx * 0.85, cy - hy * 0.85, cy + hy, -0.8, h - 1.2)
            # the shelf's lip and the block half-way that breaks the fall
            hull('mokra', [(sx * 4.2, yy, zz_) for sx in (-1, 1) for yy, zz_ in ((5.0, 21.3), (5.4, 19.2), (9, 21.5), (9, 19))])
            rock('skala2', (0.4, 3.6, 9.4), (2.7, 2.6, 2.2), 4101, 12)
            hull('skala2', [(0.4 + sx * w, yy, zz_) for sx in (-1, 1) for w, yy, zz_ in ((1.9, 1.5, -0.5), (1.5, 2.2, 4.6), (1.0, 3.2, 8.6), (2.2, 6.5, -0.5), (1.6, 6.5, 8.8))] + [(0.7, 0.9, 2.4)])
            rock('mokra', (-0.6, 0.7, 1.0), (1.3, 1.0, 1.1), 4102, 9)
            for i in range(9):                    # wet boulders behind and beside the basin
                q = math.pi * (0.04 + 0.92 * i / 8)
                s = rr.uniform(0.9, 1.9)
                bx, by = 8.0 * math.cos(q), -3.0 + 5.6 * math.sin(q) - 1.0
                rock('mokra' if i % 3 else 'skala2', (bx, by, s * 0.3), (s * 1.2, s, s * 0.95), 4110 + i, 9, flat=0.4)
                if s > 1.3:
                    solid_cyl(bx, by, s, -0.5, s)
        G = 'woda'
        # out of the notch in the crown, down to the shelf
        sheet('woda', ((-1.2, 20.4, 40.0), (1.2, 20.4, 40.0)), ((-2.3, 15.4, 22.4), (2.1, 15.4, 22.4)), 1.4, 1)
        streak((-0.6, 20.4, 40.0), (-1.3, 15.2, 22.4), 0.1, 0.55, 1.4, 2)
        streak((0.5, 19.6, 36.0), (1.0, 15.2, 22.4), 0.05, 0.6, 1.0, 3)
        hull('mokra', [(sx * 2.4, yy, zz_) for sx in (-1, 1) for yy, zz_ in ((20.0, 39.8), (26, 40.2), (20.6, 38.2), (26, 38))])
        # the pool on the shelf
        quad('woda3', [(-4.6, 6.0, 22.15), (4.4, 6.0, 22.15), (5.4, 11, 22.15), (4.0, 17.5, 22.15), (-4.0, 17.5, 22.15), (-5.6, 11, 22.15)], (0, 0, 1))
        blob('piana', (0, 14.6, 22.2), (2.3, 1.3, 0.55), 4130, 9)
        # the great fall: over the lip, on to the block, off it in two ribbons
        sheet('woda', ((-3.2, 5.6, 22.2), (3.0, 5.6, 22.2)), ((-3.9, 2.6, 11.0), (3.9, 2.4, 11.2)), 0.9, 4)
        sheet('woda', ((-3.9, 2.6, 11.1), (-0.9, 2.2, 11.4)), ((-4.8, 1.0, 0.3), (-0.2, 0.7, 0.3)), 0.6, 5)
        sheet('woda', ((1.6, 2.0, 11.4), (3.9, 2.4, 11.3)), ((1.0, 0.7, 0.3), (4.9, 1.0, 0.3)), 0.6, 6)
        for i, (x0, z0, y0, x1, z1, y1, w0, w1) in enumerate(((-2.4, 22.2, 5.6, -3.2, 11.0, 2.5, 0.12, 0.6), (-0.4, 20.5, 5.0, -0.9, 11.6, 2.4, 0.06, 0.75),
                                                              (1.5, 22.2, 5.6, 1.9, 11.6, 2.3, 0.1, 0.45), (2.7, 17.5, 4.2, 3.3, 11.2, 2.4, 0.05, 0.4),
                                                              (-3.3, 11.0, 2.5, -3.9, 0.3, 0.9, 0.35, 0.8), (-1.7, 9.0, 2.0, -1.4, 0.3, 0.7, 0.08, 0.8),
                                                              (2.3, 11.3, 2.1, 1.9, 0.3, 0.7, 0.2, 0.7), (3.4, 8.0, 1.9, 4.1, 0.3, 0.9, 0.06, 0.6))):
            streak((x0, y0, z0), (x1, y1, z1), w0, w1, 0.75, 10 + i)
        G = 'urwisko'
        with culled(flat_down):
            hull('skala2', [(-1.5, 0.3, -0.5), (2.2, 0.2, -0.5), (0.3, -1.3, -0.5), (-1.35, 0.7, 4.6), (1.9, 0.6, 4.0), (0.5, -0.6, 3.4),
                           (-1.1, 1.3, 9.0), (1.75, 1.2, 8.8), (0.2, 0.5, 8.0), (-0.9, 2.2, 11.2), (1.6, 2.0, 11.1), (0.3, 1.5, 10.7),
                           (-1.4, 4.0, -0.5), (2.1, 4.0, -0.5), (-0.9, 4.0, 11.0), (1.6, 4.0, 11.0)])
            rock('mokra', (1.4, -0.7, 0.9), (1.2, 0.9, 1.5), 4103, 9)
            rock('skala3', (-1.0, -0.6, 0.6), (0.9, 0.8, 1.0), 4104, 8)
        G = 'woda'
        streak((-0.35, 2.0, 11.3), (-0.75, -0.1, 2.2), 0.2, 0.32, 0.25, 31)
        streak((1.0, 1.9, 11.2), (0.75, 0.5, 5.2), 0.16, 0.1, 0.25, 32)
        blob('piana', (0.35, 1.7, 11.5), (1.75, 0.8, 0.5), 4146, 9)
        blob('piana', (0.4, -1.3, 0.3), (2.2, 0.8, 0.5), 4147, 9)
        for i, (px, py, s) in enumerate(((-2.6, 0.4, 1.9), (2.9, 0.3, 1.7), (0.2, 0.6, 1.2))):
            blob('piana', (px, py, 0.3), (s, 1.2, 0.75), 4140 + i, 9)
        blob('piana', (0.8, 2.6, 11.7), (1.7, 0.7, 0.4), 4145, 8)
    # the basin: a stone kerb the water laps over, a runnel on to the puddles along the wall
    G = 'woda'
    bx, by = BASIN
    quad('woda3', ring_pts(bx, by, 6.9, 5.6, 13, 4150, 0.36), (0, 0, 1))
    for i, q in enumerate((0.2, 1.1, 3.5, 4.3, 5.3)):
        px, py = bx + 3.4 * math.cos(q), by + 2.6 * math.sin(q)
        t = Vector((math.cos(q + 1.5), math.sin(q + 1.5), 0))
        beam('piana', (px - t.x * 1.0, py - t.y * 1.0, 0.36), (px + t.x * 1.0, py + t.y * 1.0, 0.36), 0.12, 0.22)
    G = 'bloki'
    with culled(flat_down):
        for i in range(15):
            q = math.radians(150 + 262 * i / 14)
            k = rr.uniform(0.95, 1.12)
            s = rr.uniform(0.7, 1.15)
            rock(['mokra', 'skala2', 'mokra', 'wap2'][i % 4], (bx + 7.1 * k * math.cos(q), by + 5.8 * k * math.sin(q), 0.18), (s * 1.25, s, 0.62), 4160 + i, 8, flat=0.4)


# ---------------------------------------------------------------- the slide: benches that came down
def slide():
    global G
    rr = random.Random(51)
    a = SLIDE_A
    f = fall(a)
    G = 'usypisko'
    n, k = 8, 11
    grid = []
    for j in range(k + 1):
        v = j / k
        d = 17.5 - 28.5 * v
        half = 5.5 + 8.5 * v ** 0.8
        zc = 25.5 * f * (1 - v) ** 1.12
        x, y, _ = P(a, d)
        px, py, rz = fr(a, 0)
        ax, ay = math.cos(rz), math.sin(rz)
        row = []
        for i in range(n + 1):
            u = 2 * i / n - 1
            z = zc + (1 - v * 0.6) * 1.6 * (1 - u * u) - 1.6 * abs(u) ** 3 + rr.uniform(-0.8, 0.8) + (0.8 if j % 3 == 0 else 0)
            if j == k or i in (0, n):
                z = -0.4 if j > k - 3 or z < 1.5 else z - 2.2
            row.append((x + ax * half * u + rr.uniform(-0.5, 0.5), y + ay * half * u + rr.uniform(-0.5, 0.5), max(z, -0.4)))
        grid.append(row)
    for j in range(k):
        for i in range(n):
            p, q, r, s = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            for t in ((p, q, r), (p, r, s)):
                m = rr.choice(['zwir2', 'polka', 'zwir', 'ziemia'] if 1 < i < n - 1 else ['polka', 'ziemia', 'ziemia'])
                quad(m, t, (0, 0, 1))
    foot, head = P(a, -11), P(a, 15.5)
    solid_ramp(foot, head, 6.5, 0.1, 23.5 * f + 1.1)
    # what came down on it: slabs, cut blocks at all angles, boulders; bigger ones roll further
    with culled(flat_down):
        for i in range(46):
            v = rr.uniform(0.04, 1.08)
            u = rr.choice([-1, 1]) * rr.uniform(0.42, 1.12) if i < 32 else rr.uniform(-0.6, 0.6)
            x, y, _ = P(a, 17.5 - 28.5 * v)
            px, py, rz = fr(a, 0)
            half = 5.5 + 8.5 * min(v, 1) ** 0.8
            bx, by = x + math.cos(rz) * half * u, y + math.sin(rz) * half * u
            z = max(0.1, 25.5 * f * max(0, 1 - v) ** 1.12 * (1 if abs(u) < 0.9 else 0.8))
            if math.hypot(bx + 26, by + 20) < 6:
                continue
            s = rr.uniform(0.7, 1.7) * (0.7 + 0.5 * v) * (1 if i < 32 else 0.62)
            z -= 0 if i < 32 else 0.25 * s
            if i % 3 == 0:
                box(rr.choice(['wap1', 'wap3', 'wap2']), (bx, by, z + s * 0.5), (s * 1.5, s * 2.1, s * 1.25),
                    (rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), rr.uniform(0, 3)))
            else:
                rock(rr.choice(['wap2', 'skala', 'wap1', 'skala2']), (bx, by, z + s * 0.35), (s * 1.3, s, s * 0.9), 5100 + i, 9, flat=0.4)
            if s > 1.2 and z < 4:
                solid_cyl(bx, by, s * 1.0, z - 1.0, z + s)
        # one whole length of bench, tipped over and lying across the slide's flank
        x, y, rz = fr(SLIDE_A + 12.5, -4.5)
        with place((x, y, 1.8), rz=rz + 0.5, rx=0.42, ry=0.24):
            for i, (w, m) in enumerate(((3.2, 'wap1'), (2.6, 'wap3'), (3.8, 'wap2'))):
                box(m, (-4.6 + [0, 3.0, 6.3][i], 0, 0), (w, 4.2, 3.2 + 0.3 * i))
        with place((x, y, 0), rz=rz + 0.5):
            solid(-6.2, 3.8, -2.4, 2.4, -0.5, 3.6)
    # the cart it buried
    x, y, _ = P(SLIDE_A - 17, -8.5)
    cart((x, y, 1.1), 0.9, ry=1.25, load=False)
    solid_cyl(x, y, 1.9, -0.5, 2.4)


# ---------------------------------------------------------------- the adit: the middle of it all
def cart(c, rz, rx=0.0, ry=0.0, load=True):
    with place(c, rz=rz, rx=rx, ry=ry):
        hull('rdza', [(sx * w, sy * l, z) for sx in (-1, 1) for sy in (-1, 1) for (w, l, z) in ((1.05, 1.5, 0.7), (1.45, 2.0, 2.5))])
        for sx in (-1, 1):
            box('metal', (sx * 1.46, 0, 2.5), (0.2, 4.2, 0.26))
            box('metal', (0, sx * 2.02, 2.5), (3.0, 0.2, 0.26))
        quad('czern', [(-1.35, -1.9, 2.53), (1.35, -1.9, 2.53), (1.35, 1.9, 2.53), (-1.35, 1.9, 2.53)], (0, 0, 1))
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl('metal', (sx * 1.0 - 0.12, sy * 1.0, 0.52), 0.52, 0.24, 7, None, (0, math.pi / 2, 0))
        if load:
            blob('zyla', (0, 0, 2.5), (1.2, 1.7, 0.7), 41, 11)
            rock('ruda2', (0.4, 0.5, 3.0), (0.55, 0.5, 0.4), 42, 7)
            rock('ruda2', (-0.4, -0.6, 2.95), (0.45, 0.5, 0.4), 43, 7)


def flame_sign(c, s=1.0, ry=0.0):
    """The kobolds' own mark, no letter: a flame over a stub of candle, on whatever is behind it (front -Y)."""
    with place(c, ry=ry):
        hull('wosk', [(sx * 0.42 * s, yy, zz_) for sx in (-1, 1) for yy in (-0.12, 0.05) for zz_ in (-1.1 * s, -0.15 * s)])
        hull('ogien', [(0, yy, 1.35 * s) for yy in (-0.14, 0.05)] + [(sx * 0.5 * s, yy, 0.45 * s) for sx in (-1, 1) for yy in (-0.14, 0.05)] +
             [(sx * 0.2 * s, yy, 0.0) for sx in (-1, 1) for yy in (-0.14, 0.05)])


def adit():
    global G
    G = 'sztolnia'
    x, y, rz = fr(ADIT_A, 0)
    rr = random.Random(61)
    with place((x, y, 0), rz=rz):
        # three frames of whole logs, each a little more tired than the one before; the first stands out of the rock
        for i, (yy, w, h, r) in enumerate(((-1.6, 6.3, 12.6, 0.95), (4.0, 5.1, 10.6, 0.7), (8.6, 4.8, 9.6, 0.65))):
            for sx in (-1, 1):
                limb('drewno', (sx * w, yy, -0.6), (sx * (w - 0.55), yy, h), r, r * 0.82, 7)
                beam('belki', (sx * (w - 0.6), yy, h * 0.7), (sx * (w - 2.6), yy, h - 0.2), 0.55 * r + 0.1)
            limb('drewno', (-w - 1.6 + i, yy, h + 0.4), (w + 1.5 - i, yy, h + 0.4 + rr.uniform(-0.35, 0.35)), r * 0.95, r * 0.85, 7)
        for sx in (-1, 1):
            solid(sx * 6.0 - 0.95, sx * 6.0 + 0.95, -2.6, -0.7, -0.6, 12.6)
            cyl('metal', (sx * 6.1, -1.6, 3.4), 1.04, 0.35, 7)
            cyl('metal', (sx * 5.9, -1.6, 9.0), 0.98, 0.35, 7)
            hull('skala2', [(sx * 6.4 + dx, -1.6 + dy, dz) for dx in (-1.5, 1.5) for dy in (-1.4, 1.4) for dz in (-0.5, 0.7)])
        # lagging between the frames, some of it down
        for i in range(5):
            xx = -4.0 + 2.0 * i
            if i != 3:
                beam('stare2', (xx, -1.2, 13.0 - 0.1), (xx + 0.4, 9.2, 10.1), 0.25, 1.3)
        # the shingled canopy over the mouth: two crooked slopes with a gable that carries the flame
        for sx in (-1, 1):
            for j in range(4):
                t0, t1 = j / 4, (j + 1) / 4
                xo = lambda t: sx * (0.0 + 8.7 * t)
                zo = lambda t: 18.4 - 4.3 * t - 0.5 * math.sin(math.pi * t) + (0.5 if sx > 0 else 0) * (1 - t)
                m = ['dach', 'dach2', 'dach', 'dach2'][(j + (sx > 0)) % 4] if not (sx > 0 and j == 2) else 'deski'
                hull(m, [(xo(t), yy, zo(t) + dz + 0.14 * (3 - j) * 0) for t in (t0, t1 + 0.05) for yy in (-6.6 + 0.25 * (j % 2), 0.6) for dz in (0.05 + 0.12 * (j % 2), 0.42 + 0.12 * (j % 2))])
        beam('belki', (0.1, -6.9, 18.9), (0.1, 0.6, 18.9), 0.6)
        for sx in (-1, 1):
            beam('belki', (sx * 8.7, -6.2, 14.1), (sx * 0.1, -6.2, 18.3), 0.45, 0.5)
            beam('drewno', (sx * 6.7, -2.2, 10.4), (sx * 7.6, -6.0, 14.4), 0.5)
        beam('belki', (-8.4, -6.2, 14.1), (8.4, -6.2, 14.4), 0.55)
        hull('deski', [(-3.9, -6.05, 14.6), (3.9, -6.05, 14.7), (-1.0, -6.05, 17.6), (1.0, -6.05, 17.6), (-3.9, -5.8, 14.6), (3.9, -5.8, 14.7),
                       (-1.0, -5.8, 17.6), (1.0, -5.8, 17.6)])
        flame_sign((0, -6.15, 16.0), 1.05)
        candles((-5.6, -6.2, 14.42), 4, 0.8, 611)
        candles((5.4, -6.2, 14.6), 5, 0.9, 612)
        lamp_at((0, -7.4, 15.4), 300)
        # great lanterns on the frame's posts
        for sx in (-1, 1):
            beam('belki', (sx * 5.9, -2.4, 7.4), (sx * 5.9, -4.0, 7.4), 0.4)
            lantern((sx * 5.9, -3.7, 7.6), 1.5)
        # deep inside: the way down is boarded across, light and ore behind the boards
        with place((0, 11.4, 0)):
            quad('czern', [(-5.4, 0.35, 0), (5.4, 0.35, 0), (5.4, 0.35, 12.4), (-5.4, 0.35, 12.4)], (0, -1, 0))
            quad('okno', [(-2.6, 0.25, 1.0), (2.4, 0.25, 0.8), (2.9, 0.25, 5.6), (0.4, 0.25, 7.4), (-2.4, 0.25, 6.0)], (0, -1, 0))
            for j, (z, tilt, w) in enumerate(((1.0, 0.06, 7.8), (2.7, -0.09, 8.0), (4.5, 0.05, 7.6), (6.2, -0.14, 7.0))):
                box(['stare', 'stare2', 'deski', 'stare'][j], (rr.uniform(-0.4, 0.4), 0, z), (w, 0.3, 1.1), (0, tilt, 0))
        for x0, x1, m in ((-7.6, -1.9, 'ziemia'), (-1.9, 1.9, 'zwir2'), (1.9, 7.6, 'ziemia')):
            quad(m, [(x0, -2.6, 0.16), (x1, -2.6, 0.16), (x1, 12.2, 0.16), (x0, 12.2, 0.16)], (0, 0, 1))
        solid(-5.6, 5.6, 10.6, 13.0, -0.5, 12.4)
        lamp_at((0, 7.0, 4.5), 420, (1.0, 0.6, 0.28))
        for i, (px, py, s) in enumerate(((-4.4, 7.4, 1.0), (4.2, 6.6, 1.2), (-4.6, 2.2, 0.8), (4.6, 1.4, 0.7))):
            rock('glab' if i % 2 else 'ruda2', (px, py, 0.4), (s, s, s * 1.2), 620 + i, 9, flat=0.4)
        candles((-3.6, 5.2, 0.1), 5, 1.0, 613)
        candles((3.7, 4.0, 0.1), 4, 0.8, 614)
    return x, y, rz


def track(ax, ay, arz):
    """Rails out of the adit, past the basin to the tip on the east side; a full cart at their end, one in the mouth."""
    global G
    G = 'tory'
    fwd = Vector((math.sin(arz), -math.cos(arz)))
    p0 = Vector((ax, ay)) - fwd * 7.0
    p1 = Vector((ax, ay)) + fwd * 22.0
    p2 = Vector((26.6, 9.4))
    pts = [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / 24 for i in range(25)]]
    for i in range(len(pts) - 1):
        p, q = pts[i], pts[i + 1]
        t = (q - p).normalized()
        nn = Vector((-t.y, t.x))
        for s in (-1, 1):
            a, b = p + nn * s * 1.0, q + nn * s * 1.0
            beam('metal', (a.x, a.y, 0.42), (b.x, b.y, 0.42), 0.2)
        c = (p + q) / 2
        with culled(flat_down):
            box('stare2' if i % 3 else 'drewno', (c.x, c.y, 0.17), (0.65, 3.3, 0.3), (0, 0, math.atan2(t.y, t.x) + (0.12 if i % 5 == 2 else 0)))
    t = (pts[5] - pts[3]).normalized()
    p = pts[4]
    cart((p.x, p.y, 0.1), math.atan2(t.y, t.x) - math.pi / 2)
    solid_cyl(p.x, p.y, 1.9, -0.5, 2.6)
    t = (pts[-1] - pts[-3]).normalized()
    p = pts[-1] - t * 1.6
    cart((p.x, p.y, 0.1), math.atan2(t.y, t.x) - math.pi / 2)
    solid_cyl(p.x, p.y, 1.9, -0.5, 2.6)
    e = pts[-1] + t * 1.0                      # the buffer and the tipped ore behind it
    nn = Vector((-t.y, t.x))
    beam('drewno', (e.x - nn.x * 1.7, e.y - nn.y * 1.7, 0.9), (e.x + nn.x * 1.7, e.y + nn.y * 1.7, 0.9), 0.7)
    with culled(flat_down):
        c = e + t * 2.6
        blob('zyla', (c.x, c.y, 0.2), (2.6, 3.0, 1.7), 71, 12)
        blob('ziemia', (c.x - 0.6, c.y - 2.8, 0.1), (2.0, 1.8, 0.9), 72, 10)
        for i in range(6):
            rock('ruda2' if i % 2 else 'zyla', (c.x + 2.2 * math.cos(i * 1.1), c.y + 2.6 * math.sin(i * 1.1), 0.4), (0.7, 0.6, 0.6), 730 + i, 7)
        solid_cyl(c.x, c.y, 2.2, -0.5, 1.6)


# ---------------------------------------------------------------- the covered treadwheel, the sledge ramp
def wheelhouse():
    """A shed as tall as a barn on the wheel's bench: the great treadwheel turns inside its open front, the crooked gable
    boarded over it; the rope runs off the wheel's drum down the ramp to the sledge."""
    global G
    x, y, rz = fr(WHEEL_A, 0)
    zb = 8.0
    rr = random.Random(81)
    with place((x, y, zb), rz=rz):
        G = 'kolowrot'
        W, Y0, Y1, H, RZ = 8.2, 2.6, 12.4, 13.6, 20.6
        # floor, posts (the front pair whole trunks), side and back boards with gaps
        with culled(flat_down):
            box('stare2', (0, (Y0 + Y1) / 2, 0.15), (2 * W + 1, Y1 - Y0 + 1.6, 0.4))
        for sx in (-1, 1):
            limb('drewno', (sx * W, Y0, -0.4), (sx * (W - 0.3), Y0, H + 0.4), 0.8, 0.66, 7)
            limb('drewno', (sx * W, Y1, -0.4), (sx * W, Y1, H + 0.4), 0.6, 0.55, 5)
            for j in range(5):
                if (sx, j) != (1, 2):
                    yy = Y0 + 1.6 + j * 1.8
                    h = H - rr.uniform(0, 1.0)
                    box(['stare', 'deski', 'stare2'][j % 3], (sx * (W + 0.1), yy, h / 2), (0.35, 1.66, h), (0, 0, rr.uniform(-0.03, 0.03)))
            beam('belki', (sx * W, Y0 - 0.2, H), (sx * W, Y1 + 0.4, H), 0.7)
            beam('belki', (sx * (W - 0.3), Y0, H - 4.0), (sx * (W - 3.6), Y0, H - 0.3), 0.55)
            solid(sx * W - 0.8, sx * W + 0.8, Y0 - 0.7, Y1 + 0.4, 0, H)
        for j in range(8):
            if j != 5:
                box(['stare2', 'stare', 'stare2'][j % 3], (-W + 1.1 + j * 2.03, Y1 + 0.1, H / 2), (1.95, 0.3, H))
        solid(-W - 1, W + 1, Y1 - 0.4, Y1 + 5.0, 0, H)
        beam('belki', (-W - 0.8, Y0, H), (W + 0.8, Y0, H + 0.35), 0.85)
        # gable: boards of all lengths under the ridge, the flame, a patch of cloth nailed on
        for j in range(8):
            xx = -6.6 + j * 1.88
            t = 1 - abs(xx) / (W + 1.2)
            top = H + (RZ - H) * t - 0.2
            if top - H > 0.8:
                box(['deski', 'stare', 'deski', 'stare2'][j % 4], (xx, Y0 - 0.1, (H + top) / 2 + 0.2), (1.8, 0.3, top - H), (0, rr.uniform(-0.03, 0.03), 0))
        flame_sign((0.3, Y0 - 0.35, H + 3.4), 1.25)
        # the roof: a sagging ridge, courses of shingles out of line, two patches
        for sx in (-1, 1):
            for j in range(5):
                t0, t1 = j / 5, (j + 1) / 5 + 0.03
                X = lambda t: sx * (W + 2.0) * t
                Z = lambda t, yy: RZ - (RZ - H + 1.3) * t - 0.7 * math.sin(math.pi * t) - (0.8 if yy > 4 and yy < 10 else 0) * (1 - t)
                for y0, y1 in ((Y0 - 2.0, 7.5), (7.5, Y1 + 1.4)):
                    m = ['dach', 'dach2'][(j + (y0 > 5)) % 2]
                    if (sx, j) in ((-1, 2), (1, 3)) and y0 < 5:
                        m = 'lata1' if sx < 0 else 'lata3'
                    lift = 0.13 * (4 - j) + rr.uniform(0, 0.12)
                    hull(m, [(X(t), yy, Z(t, yy) + lift + dz) for t in (t0, t1) for yy in (y0, y1) for dz in (0, 0.35)])
        beam('belki', (0, Y0 - 2.4, RZ + 0.9), (0, 7.5, RZ + 0.5), 0.6)
        beam('belki', (0, 7.5, RZ + 0.5), (0, Y1 + 1.6, RZ + 0.9), 0.6)
        # the wheel: two rims of felloes, treads, seven spokes a side, its axle on two trestles, the drum before it
        R_, yc0, yc1, zc = 5.9, 5.0, 8.6, 6.5
        N = 14
        rim_pt = lambda i, r, yy: (r * math.cos(math.tau * i / N), yy, zc + r * math.sin(math.tau * i / N))
        for yy in (yc0, yc1):
            for i in range(N):
                hull('lina' if yy == yc0 else 'deski', [rim_pt(i + e, r, yy + dy) for e in (0, 1) for r in (R_ - 0.75, R_) for dy in (-0.22, 0.22)])
            for i in range(7):
                a = i * 2
                beam('deski', rim_pt(a, 0.5, yy), rim_pt(a, R_ - 0.6, yy), 0.4, 0.55)
        for i in range(N):
            p = rim_pt(i + 0.5, R_ - 0.55, 0)
            with place((p[0], (yc0 + yc1) / 2, p[2]), ry=-math.tau * (i + 0.5) / N):
                box('stare', (0, 0, 0), (0.22, yc1 - yc0, 1.5))
        limb('belki', (0, Y0 - 1.0, zc), (0, Y1 - 0.6, zc), 0.62, 0.62, 7)
        for yy in (3.7, 10.2):
            for sx in (-1, 1):
                beam('belki', (sx * 2.4, yy, 0.2), (sx * 0.3, yy, zc - 0.3), 0.55)
        limb('lina', (0, Y0 - 0.9, zc), (0, 3.4, zc), 1.15, 1.15, 9)
        for yy in (Y0 - 1.0, 3.35):
            limb('deski', (0, yy, zc), (0, yy + 0.25, zc), 1.6, 1.6, 9)
        solid(-W, W, 4.6, 12.4, 0, 12.4)
        for sx in (-1, 1):
            solid_ramp((sx * (W + 2), 7.0), (0, 7.0), 6.6, 12.6, RZ + 0.3)
        for (xx, yy, h, m) in ((W + 2.6, 7.4, 6.6, 'wap2'), (W + 2.4, 11.0, 7.4, 'wap1')):      # blocks stowed in the corner
            with culled(flat_down):
                box(m, (xx, yy, h / 2), (3.9, 3.5, h), (0, 0, 0.05))
        solid(W, W + 4.6, 5.4, 13.4, 0, 7.0)
        lantern((-6.9, 3.4, 0.4), 1.1)
        barrel((6.9, 10.6, 0.3))
        lamp_at((0, 3.2, 11.0), 260)
        drum = XF @ Vector((-1.0, Y0 - 0.4, zc - 0.5))
    # the sledge ramp, from the bench down to the floor beside the slide
    G = 'rampa'
    top = Vector((x, y, zb + 0.35)) + Vector((-math.sin(rz), math.cos(rz), 0)) * 1.0
    foot = Vector((-18.0, 9.6, 0.1))
    d = foot - top
    flat = Vector((d.x, d.y, 0)).normalized()
    nn = Vector((-flat.y, flat.x, 0))
    yaw, pitch = math.atan2(flat.y, flat.x), math.atan2(-d.z, Vector((d.x, d.y)).length)
    n = 20
    for i in range(n):
        p = top + d * ((i + 0.5) / n)
        box(['deski', 'stare', 'stare2', 'deski', 'stare'][i % 5], (p.x, p.y, p.z), (d.length / n - 0.06, 6.4 + rr.uniform(-0.5, 0.6), 0.3), (0, pitch, yaw + rr.uniform(-0.025, 0.025)))
    for s in (-1.35, 1.35):                              # the greased skids
        beam('drewno', top + nn * s + Vector((0, 0, 0.32)), foot + nn * s + Vector((0, 0, 0.3)), 0.36, 0.5)
    for s in (-2.8, 2.8):
        beam('belki', top + nn * s - Vector((0, 0, 0.4)), foot + nn * s - Vector((0, 0, 0.4)), 0.5, 0.5)
        for i in range(1, 5):
            p = top + d * (i / 5.6) + nn * s
            limb('drewno', (p.x, p.y, -0.5), (p.x, p.y, p.z - 0.4), 0.42, 0.36, 5)
        q0, q1 = top + d * (1 / 5.6), top + d * (3 / 5.6)
        beam('belki', (q1 + nn * s) * 1.0 - Vector((0, 0, 0.7)), Vector(((q0 + nn * s).x, (q0 + nn * s).y, 0.4)), 0.3)
    solid_ramp((foot.x, foot.y), (top.x, top.y), 3.1, 0.05, zb + 0.4)
    # the sledge at the foot with its block roped down, the rope up to the drum
    c = foot + flat * 4.0
    with place((c.x, c.y, 0), rz=yaw):
        for s in (-1.3, 1.3):
            hull('drewno', [(xx, s + dy, zz_) for dy in (-0.25, 0.25) for xx, zz_ in ((-2.9, 0.9), (-2.4, 0.15), (2.7, 0.15), (2.7, 0.75), (-2.9, 1.2))])
        for xx in (-1.9, 0, 1.9):
            box('stare', (xx, 0, 0.9), (0.6, 3.6, 0.3))
        box('wap3', (0.1, 0, 2.35), (3.9, 2.9, 2.6))
        for xx in (-1.0, 1.1):
            box('lina', (xx, 0, 2.36), (0.22, 3.04, 2.76))
        for j in range(5):
            quad('wap_c', [(-1.6 + j * 0.8, -1.52, 2.0), (-1.46 + j * 0.8, -1.52, 2.0), (-1.46 + j * 0.8, -1.52, 3.4), (-1.6 + j * 0.8, -1.52, 3.4)], (0, -1, 0))
        solid(-2.9, 2.7, -1.8, 1.8, -0.5, 3.6)
        hook = XF @ Vector((-2.7, 0, 1.1))
    mid = top + d * 0.12 + Vector((0, 0, 0.9))
    beam('lina', drum, mid, 0.2)
    beam('lina', mid, hook, 0.2)


# ---------------------------------------------------------------- dens, scaffold, ladders
def den(a, zt, w=3.1, seed=0, awn=3.2, light=True, sx_=1, chimney=True, feet=None):
    """A kobold's door in the rock: a frame of odd timbers and stones, a small crooked door (4 high), a round window of
    light, an awning of rags, a lantern, a stove pipe up the face."""
    global G
    G = 'nory'
    rr = random.Random(seed)
    zg = zt * fall(a)
    d = front(a, zt, zt + 5)
    # the deepest of the faces beside it hides the back of the frame
    x, y, rz = fr(a, d)
    with place((x, y, zg), rz=rz):
        with culled(flat_down):
            hull(rr.choice(['skala2', 'wap2']), [(sx * (w * 0.5 + 2.3 + rr.uniform(-0.3, 0.3)), yy, zz_) for sx in (-1, 1) for yy, zz_ in ((-1.0, -0.3), (1.2, -0.3), (-0.7, 3.4), (1.2, 4.6))] +
                 [(-1.2, -0.6, 6.3), (1.0, -0.5, 6.0), (0, 1.2, 6.6)])
        tilt = rr.uniform(-0.07, 0.07)
        quad('okno', [(-w / 2, -1.08, 0.1), (-w / 2 + 0.5, -1.08, 0.1), (-w / 2 + 0.5, -1.0, 4.0), (-w / 2, -1.0, 4.0)], (0, -1, 0))
        with place((0.15, -1.15, 0), ry=tilt):
            for j in range(3):
                box(['deski', 'stare', 'deski'][j], (-w / 2 + 0.75 + j * 0.95, 0, 2.0), (0.9, 0.24, 3.9 - 0.25 * j))
            box('belki', (0.2, -0.16, 1.0), (2.7, 0.14, 0.4))
            box('belki', (0.2, -0.16, 3.0), (2.7, 0.14, 0.4))
            cyl('zloto', (0.95, -0.2, 2.0), 0.17, 0.2, 6, None, (math.pi / 2, 0, 0))
        for sx in (-1, 1):
            limb('drewno', (sx * (w / 2 + 0.35), -1.2, -0.3), (sx * (w / 2 + 0.1), -1.15, 4.5), 0.34, 0.28, 5)
        limb('belki', (-w / 2 - 1.0, -1.25, 4.35), (w / 2 + 0.9, -1.25, 4.75), 0.36, 0.3, 5)
        # the window
        wx = sx_ * (w / 2 + 1.45)
        cyl('belki', (wx, -0.75, 2.8), 0.85, 0.5, 8, None, (math.pi / 2, 0, 0))
        cyl('okno', (wx, -1.2, 2.8), 0.6, 0.12, 8, None, (math.pi / 2, 0, 0))
        # the awning on two crooked sticks
        if awn:
            hw = w / 2 + 1.7
            patchwork([(-hw, -0.6, 6.4), (hw, -0.6, 6.1), (hw + 0.3, -awn - 1.2, 5.0), (-hw - 0.2, -awn - 1.2, 4.7)], 5, seed + 1, 0.35)
            for sx in (-1, 1):
                # each stick stands on what is really under it: the bench falls away, or ends and the next is a man lower
                at = XF @ Vector((sx * (hw + 0.1), -awn - 0.9, 0))
                foot = feet[(sx + 1) // 2] if feet else min(-0.2, bench_z(at.x, at.y) - zg - 0.25)
                limb('drewno', (sx * (hw + 0.1), -awn - 0.9, foot), (sx * (hw - 0.1), -awn - 0.7, 5.2), 0.2, 0.16, 5)
        lx = -sx_ * (w / 2 + 1.3)
        box('stare2', (lx, -1.7, 0.6), (1.1, 1.1, 1.2), (0, 0, 0.3))
        lantern((lx, -1.7, 1.2), 0.95, light)
        if chimney:
            limb('rdza', (sx_ * 1.6, -0.2, 5.6), (sx_ * 1.7, -0.6, 9.2), 0.3, 0.3, 6)
            cyl('metal', (sx_ * 1.7, -0.6, 9.3), 0.55, 0.45, 6, 0.1)
        solid(-w / 2 - 2.2, w / 2 + 2.2, -1.2, 1.0, -0.4, 5.6)
    return x, y, rz


def scaffold(a, z0, decks, nb=2, bay=4.6):
    """Timber stage against the great face: posts, plank decks, a rail in front, braces all one way, ladders inside."""
    global G
    G = 'rusztowanie'
    d = front(a, z0, z0 + decks[-1] - 0.5) - 0.2
    x, y, rz = fr(a, d)
    base = z0 * fall(a)
    top = decks[-1]
    with place((x, y, base), rz=rz):
        W = nb * bay
        xs = [-W / 2 + i * bay for i in range(nb + 1)]
        for px in xs:
            limb('drewno', (px, -4.3, -0.3), (px + 0.1, -4.2, top + 1.6), 0.34, 0.26, 5)
            limb('drewno', (px, -0.7, -0.3), (px, -0.7, top - 0.1), 0.3, 0.26, 5)
        for z in decks:
            for px in xs:
                box('belki', (px, -2.5, z - 0.35), (0.35, 4.6, 0.35))
            for j in range(4):
                box(['deski', 'stare', 'stare2', 'deski'][j], (0.12 * (j % 2), -0.95 - j * 0.92, z), (W + 0.9 - 0.4 * (j == 2), 0.86, 0.2))
            beam('belki', (-W / 2 - 0.3, -4.55, z + 1.5), (W / 2 + 0.3, -4.55, z + 1.6), 0.26)
            solid(-W / 2 - 0.4, W / 2 + 0.4, -4.2, -0.4, z - 0.6, z + 0.1)
        zs = [0.0] + list(decks)
        for i in range(len(decks)):
            for b in range(nb):
                beam('belki', (xs[b] + 0.2, -4.6, zs[i] + 0.4), (xs[b + 1] - 0.2, -4.6, zs[i + 1] - 0.6), 0.22)
        for j in range(len(decks)):
            lx = (-W / 2 + 1.5) if j % 2 == 0 else (W / 2 - 1.5)
            ladder((lx, -5.9, zs[j] + 0.1), (lx, -4.6, zs[j + 1] + 1.1))
            solid(lx - 1, lx + 1, -6.2, -4.2, zs[j], zs[j] + 2 * math.ceil((zs[j + 1] + 0.9 - zs[j]) / 2), 'truss')
        lantern((xs[-1] - 0.7, -1.6, decks[0] + 0.1), 0.95)
        cyl('stare2', (1.2, -1.6, decks[1] + 0.1), 0.55, 0.9, 7, 0.65)
        crate((-W / 2 + 1.1, -1.5, decks[1] + 0.1), 1.3, 0.3)


def face_ladder(a, z0, z1):
    global G
    G = 'rusztowanie'
    f = fall(a)
    d = front(a, z0, z1)
    x, y, rz = fr(a, d)
    with place((x, y, z0 * f), rz=rz):
        h = (z1 - z0) * f
        ladder((0, -2.0, 0), (0, -0.25, h + 1.2), 1.5)
        solid(-1, 1, -2.0, 0.0, 0, 2 * math.ceil((h + 0.6) / 2), 'truss')


def monolith():
    """The block they will never finish: cut free on three sides of the great face, wedges along its head."""
    global G
    G = 'bloki'
    a = 61.0
    x, y, rz = fr(a, 6.6)
    with place((x, y, 15 * fall(a)), rz=rz):
        with culled(flat_down):
            hull('wap3', [(sx * 3.4, yy, zz_) for sx in (-1, 1) for yy, zz_ in ((-1.4, 0), (4.0, 0), (-1.7, 11.6), (4.0, 12.2))])
            hull('wap1', [(-3.4 + dx, yy, zz_) for dx in (-1.9, -0.5) for yy, zz_ in ((-0.2, 0), (4, 0), (-0.4, 7.0), (4, 7.4))])
        for j in range(7):
            xx = -2.9 + j * 0.96
            quad('wap_c', [(xx - 0.12, -1.52, 4.4 + 0.3 * (j % 2)), (xx + 0.12, -1.52, 4.4 + 0.3 * (j % 2)), (xx + 0.12, -1.78, 11.5), (xx - 0.12, -1.78, 11.5)], (0, -1, 0))
            hull('metal', [(xx + dx, 0.6 + dy, zz_) for dx, zz_ in ((-0.22, 12.9), (0.22, 12.9), (0, 11.4)) for dy in (-0.12, 0.12)])
        quad('wap_c', [(-3.3, -1.5, 2.2), (3.3, -1.5, 2.4), (3.3, -1.51, 2.62), (-3.3, -1.51, 2.42)], (0, -1, 0))
        solid(-5.3, 3.4, -1.4, 4.0, 0, 11.6)


def stack(c, rz, rows, seed, solid_=True):
    global G
    rr = random.Random(seed)
    with place(c, rz=rz):
        for r_, cnt in enumerate(rows):
            for j in range(cnt):
                xx = (j - (cnt - 1) / 2) * 2.75 + rr.uniform(-0.2, 0.2)
                with culled(flat_down):
                    box(rr.choice(['wap1', 'wap3', 'wap2', 'wap1']), (xx, rr.uniform(-0.3, 0.3), 0.85 + r_ * 1.72), (2.6, 3.6, 1.7), (0, 0, rr.uniform(-0.08, 0.08)))
                if rr.random() < 0.6:
                    for k in range(3):
                        q = xx - 0.7 + 0.7 * k
                        quad('wap_c', [(q - 0.08, -2.2, 0.75 + r_ * 1.72), (q + 0.08, -2.2, 0.75 + r_ * 1.72), (q + 0.08, -2.2, 1.66 + r_ * 1.72), (q - 0.08, -2.2, 1.66 + r_ * 1.72)], (0, -1, 0))
        if solid_:
            solid(-rows[0] * 1.42, rows[0] * 1.42, -2.0, 2.0, -0.5, 1.72 * len(rows))


def stone_yard():
    """East of the plaza: a block as big as a cart half sawn through, the frame saw still in its cut, sand and water by it;
    stacks waiting for the sledge."""
    global G
    G = 'bloki'
    with place((30.6, -4.4, 0), rz=math.radians(62)):
        for sx in (-1, 1):
            beam('stare2', (sx * 2.4, -2.6, 0.3), (sx * 2.4, 2.6, 0.3), 0.6, 0.8)
        box('wap3', (0, 0, 1.55), (7.0, 4.2, 1.9))
        for x0, x1, m in ((-3.5, -1.32, 'wap1'), (-1.08, 1.18, 'wap3'), (1.42, 3.5, 'wap1')):
            box(m, ((x0 + x1) / 2, 0, 3.75), (x1 - x0, 4.2, 2.5))
        # the saw in the second cut
        with place((1.3, 0, 3.4), rx=0.06):
            box('metal', (0, 0, 0), (0.1, 8.4, 0.6))
            for sy in (-1, 1):
                box('drewno', (0, sy * 4.1, 1.5), (0.4, 0.4, 4.4))
            box('drewno', (0, 0, 2.3), (0.32, 8.4, 0.4))
            beam('lina', (0, -4.1, 3.6), (0, 4.1, 3.6), 0.2)
        blob('kurz', (1.2, -3.4, 0.1), (2.6, 1.7, 0.8), 901, 10)
        barrel((-2.4, -4.0, 0))
        solid(-3.5, 3.5, -2.2, 2.2, -0.4, 5.0)
        solid_cyl(-2.4, -4.0, 1.0, -0.3, 2.6)
        solid(1.0, 1.6, -4.4, 4.4, 1.6, 6.8)
    stack((33.4, -14.4, 0), 1.3, (3, 2, 1), 91)
    stack((-29.0, -3.4, 0), -1.15, (3, 2), 92)
    with culled(flat_down):
        for i, (x, y, s) in enumerate(((27.0, -13.0, 1.5), (24.6, 13.2, 1.2), (-15.4, 21.6, 1.5), (12.4, 31.4, 1.1), (-28.4, -11.4, 1.4))):
            box(['wap1', 'wap3', 'wap2'][i % 3], (x, y, s * 0.45), (s * 1.5, s * 2.1, s), (0.0, 0.0, i * 1.1))
            solid_cyl(x, y, s, -0.4, s)


def work_spot(c, rz):
    """A block being split at the plaza's edge: the row of wedges half driven, the crack opening, the mallet left on it."""
    global G
    G = 'bloki'
    with place(c, rz=rz):
        with culled(flat_down):
            for sx in (-1, 1):
                box('stare2', (sx * 1.7, 0, 0.25), (0.7, 3.9, 0.5))
            # two halves leaning a finger's breadth apart, the crack dark between them
            hull('wap3', [(xx, yy, zz_) for yy in (-1.6, 1.6) for xx, zz_ in ((-2.9, 0.5), (-0.06, 0.5), (-2.9, 3.5), (-0.24, 3.55))])
            hull('wap1', [(xx, yy, zz_) for yy in (-1.6, 1.65) for xx, zz_ in ((0.06, 0.5), (2.7, 0.5), (0.22, 3.5), (2.7, 3.35))])
        quad('czern', [(-0.1, -1.5, 0.5), (0.1, -1.5, 0.5), (0.24, -1.5, 3.4), (-0.24, -1.5, 3.4)], (0, -1, 0))
        quad('czern', [(-0.24, -1.6, 3.2), (0.22, -1.6, 3.2), (0.22, 1.6, 3.2), (-0.24, 1.6, 3.2)], (0, 0, 1))
        for j in range(5):
            y = -1.25 + j * 0.62
            up = 0.0 if j < 2 else 0.35
            hull('metal', [(dx, y + dy, zz_ + up) for dx, zz_ in ((-0.22, 3.95), (0.22, 3.95), (0, 3.0)) for dy in (-0.13, 0.13)])
        for j in range(4):                       # the next row is only drilled
            quad('wap_c', [(1.2 + j * 0.42, -1.64, 2.1), (1.34 + j * 0.42, -1.64, 2.1), (1.34 + j * 0.42, -1.64, 3.34), (1.2 + j * 0.42, -1.64, 3.34)], (0, -1, 0))
        limb('deski', (-2.75, -1.15, 3.68), (-1.35, 0.55, 3.9), 0.12, 0.11, 5)             # the mallet, its handle to us
        with place((-1.35, 0.55, 3.9), rz=-0.69):
            box('drewno', (0, 0, 0), (1.5, 0.7, 0.72))
            for sx in (-1, 1):
                box('metal', (sx * 0.55, 0, 0), (0.16, 0.78, 0.8))
        with culled(flat_down):
            crate((-4.3, 0.6, 0), 1.3, 0.3)
            for i, (x, y, s) in enumerate(((0.6, -2.7, 0.5), (-1.2, -2.5, 0.35), (2.4, -2.3, 0.42), (3.6, 0.8, 0.55), (0.2, 2.5, 0.4))):
                rock(['wap1', 'wap3', 'wap2'][i % 3], (x, y, s * 0.35), (s * 1.3, s, s * 0.8), 2300 + i, 7, flat=0.35)
        lantern((-4.3, 0.6, 1.3), 0.8, False)
        solid(-2.9, 2.7, -1.7, 1.7, -0.4, 3.5)


def tool_rack(c, rz, seed):
    global G
    G = 'bloki'
    rr = random.Random(seed)
    with place(c, rz=rz):
        for sx in (-1, 1):
            limb('belki', (sx * 2.3, 0, -0.4), (sx * 2.3, 0, 3.0), 0.28, 0.24, 5)
        beam('drewno', (-2.7, 0, 2.7), (2.7, 0, 2.8), 0.34)
        for j in range(5):
            x = -1.7 + j * 0.85
            a, b = Vector((x + rr.uniform(-0.3, 0.3), -1.4, 0.0)), Vector((x, -0.3, 3.4))
            limb('drewno', a, b, 0.11, 0.1, 4)
            if j % 3 == 0:
                pick_head(b, 1.0)
            elif j % 3 == 1:
                box('metal', tuple(b), (0.9, 0.5, 0.5))
            else:
                box('metal', tuple(a + Vector((0, 0.1, 0.5))), (0.8, 0.12, 1.1), (0.3, 0, 0))
        solid(-2.5, 2.5, -1.2, 0.3, -0.4, 3.0)


def pick_head(c, s=1.0, turn=0.0):
    """Both horns bent down: never a cross."""
    c = Vector(c)
    ux, uy = math.cos(turn), math.sin(turn)
    for sg in (-1, 1):
        p = c + Vector((ux * sg * 0.85 * s, uy * sg * 0.85 * s, -0.22 * s))
        q = c + Vector((ux * sg * 1.6 * s, uy * sg * 1.6 * s, -0.95 * s))
        beam('metal', c, p, 0.24 * s)
        limb('metal', p, q, 0.15 * s, 0.03, 4)


# ---------------------------------------------------------------- the ground: floor, ruts, puddles
# the game's ground before the mouth over the model's 0 (tools/world_audit.luau dump), every 7 x 6 studs from (-70, -22)
TER = ((2.2, 0.2) + (-0.1,) * 17 + (0.2, 2.2), (-0.1,) * 21, (-0.1,) * 21, (0.0,) + (-0.1,) * 19 + (0.1,), (0.6, 0.0) + (-0.1,) * 17 + (0.0, 0.6),
       (1.6, 0.5, 0.0) + (-0.1,) * 15 + (0.0, 0.6, 1.7), (3.0, 1.5, 0.6, 0.0) + (-0.1,) * 13 + (0.0, 0.6, 1.7, 3.2),
       (4.9, 3.1, 1.8, 0.8, 0.3, 0.0) + (-0.1,) * 9 + (0.0, 0.3, 0.9, 1.9, 3.3, 5.1),
       (9.2, 5.1, 3.4, 2.2, 1.3, 0.7, 0.2, 0.0, -0.1, 0.3, 0.3, 0.0, -0.1, 0.1, 0.3, 0.7, 1.4, 2.5, 3.8, 5.4, 7.1))


def ter(x, y):
    u, v = max(0.0, min(19.999, (x + 70) / 7)), max(0.0, min(7.999, (-22 - y) / 6))
    i, k = int(u), int(v)
    u, v = u - i, v - k
    return (TER[k][i] * (1 - u) + TER[k][i + 1] * u) * (1 - v) + (TER[k + 1][i] * (1 - u) + TER[k + 1][i + 1] * u) * v


def noise(x, y, s, seed=0):
    def h(i, k):
        return random.Random(i * 7919 + k * 104729 + seed * 31).random()
    x, y = x / s, y / s
    i, k = math.floor(x), math.floor(y)
    u, v = smooth(x - i), smooth(y - k)
    return (h(i, k) * (1 - u) + h(i + 1, k) * u) * (1 - v) + (h(i, k + 1) * (1 - u) + h(i + 1, k + 1) * u) * v


ELITE = (-34.0, -49.0)


def road_x(y):
    return 3 * math.sin((y + 68) / 42 * 2.2) - 1


def on_floor(x, y):
    w = (noise(x, y, 9, 5) - 0.5)
    if y > -8:
        return (x / (RX + 1.3)) ** 2 + ((y - CY) / (RY + 1.3)) ** 2 < 1
    half = 34 - 0.012 * (y + 8) ** 2 + w * 9
    if abs(x) < half and y > -57:
        return True
    if math.hypot(x - ELITE[0], y - ELITE[1]) < 21.5 + w * 6 or math.hypot(x + 56, y + 50) < 9 + w * 4:
        return True
    r, q = math.hypot(x - ELITE[0], y - ELITE[1]), math.degrees(math.atan2(y - ELITE[1], x - ELITE[0])) % 360
    if 128 < q < 236 and r < 36.5 and ter(x, y) < 2.4:          # the trodden yard of the foreman's court, to its rock
        return True
    return abs(x - road_x(y)) < 6.5 + w * 4 and y > -67


PUDDLES = ((28.6, 13.8, 1.8, 0.3, 1.5), (17.6, 19.0, 1.5, 0.5, 1.6), (-14.2, -17.6, 2.0, 2.1, 1.8), (17.6, -37.6, 1.8, 0.75, 1.8),
           (-6.5, 18.0, 1.7, 1.2, 1.4), (7.6, -47.0, 1.4, 1.2, 1.9), (-22, -36, 1.7, 0.2, 1.6))
WATER = 0.0                         # the puddles' water: 0.1 over the terrain, 0.05-0.1 under the gravel round it


def ground_z(x, y):
    return (max(0.0, ter(x, y) + 0.1) if y < -24 else 0.0) + 0.05 + 0.05 * noise(x, y, 5, 2)


def inside(p, ring, grow=0.0):
    """Is the point in the ring (2D; `grow`: or as near to it as that)?"""
    x, y, hit = p[0], p[1], False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]):
            hit = not hit
        if grow:
            d = b - a
            t = max(0.0, min(1.0, (Vector((x, y)) - a).dot(d) / d.length_squared))
            if (a + d * t - Vector((x, y))).length < grow:
                return True
    return hit


def ruts(skin, shores):
    """The carts' ruts: whole lines of dark trodden earth lying on the gravel (0.03-0.05 over it wherever it rises), thin
    where they begin and end and where they run into a puddle."""
    global G
    G = 'slady'
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([Vector(p) for q in skin for p in q], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(skin))])

    def top(x, y):
        hit = tree.ray_cast(Vector((x, y, 30)), Vector((0, 0, -1)))[0]
        return hit.z if hit else None

    rr = random.Random(17)
    ways = (((-1, -65), (1.5, -52), (1.0, -40), (-4, -24), (-11, -10), (-15.2, -2), (-17.2, 3.4)),
            ((1.0, -44), (6, -30), (15, -21), (22, -14), (25.5, -9)), ((2, -50), (-1, -33), (3, -12), (12, 1), (20, 6)))
    for w, line in enumerate(ways):
        P_ = [Vector((x, y, 0)) for x, y in line]
        P_ = [P_[0] * 2 - P_[1]] + P_ + [P_[-1] * 2 - P_[-2]]
        cur = []
        for i in range(1, len(P_) - 2):
            for j in range(7):
                t = j / 7
                a, b, c, d = P_[i - 1:i + 3]
                cur.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        cur.append(P_[-2])
        for sd in (-1.25, 1.25):
            runs, run = [], []
            for i, p in enumerate(cur):
                t = (cur[min(i + 1, len(cur) - 1)] - cur[max(i - 1, 0)]).normalized()
                n = Vector((-t.y, t.x, 0))
                c = p + n * sd
                if top(c.x, c.y) is None or any(inside(c, r[0], 0.25) for r in shores):
                    runs, run = runs + [run], []
                else:
                    run.append((c, n))
            for run in runs + [run]:
                if len(run) < 4:
                    continue
                N = len(run) - 1
                rows = []
                for i, (c, n) in enumerate(run):
                    wd = rr.uniform(0.3, 0.42) * min(1.0, (min(i, N - i) + 0.1) / 4.5)
                    e = [c - n * wd, c + n * wd]
                    for v in e:
                        z = top(v.x, v.y)
                        v.z = (z if z is not None else top(c.x, c.y)) + 0.035 + 0.005 * w
                    rows.append(e)
                for _ in range(3):                   # nowhere under the skin's own ridges between two rows
                    for (a, b), (d, c) in zip(rows, rows[1:]):
                        need = 0.0
                        for u in (0.2, 0.4, 0.6, 0.8):
                            for v in (0.0, 0.5, 1.0):
                                q = a.lerp(b, v).lerp(d.lerp(c, v), u)
                                z = top(q.x, q.y)
                                need = max(need, (z if z is not None else -9) + 0.03 - q.z)
                        if need > 0:
                            for v in (a, b, c, d):
                                v.z += need
                for (a, b), (d, c) in zip(rows, rows[1:]):
                    quad('koleina', (a, b, c), (0, 0, 1))
                    quad('koleina', (a, c, d), (0, 0, 1))


def floor():
    global G
    G = 'dno'
    rr = random.Random(13)
    S = 4.7
    pts, ok = [], []
    for k in range(-18, 11):
        for i in range(-16, 14):
            x = (i + 0.5 * (k % 2)) * S + rr.uniform(-1, 1)
            y = k * S * 0.866 + rr.uniform(-0.9, 0.9)
            good = on_floor(x, y)
            pts.append((x, y, ground_z(x, y) if good else ground_z(x, y) - 0.45))
            ok.append(good)
    # the puddles are let into the skin: an outer ring in the gravel, the damp bank sloping from it down to the water's edge
    edges, shores = [], []
    for i, (x, y, s, turn, k) in enumerate(PUDDLES):
        rag = random.Random(1300 + i)
        n = 13
        rings = []
        ks = [1 + rag.uniform(-0.13, 0.13) for _ in range(n)]
        for grow, z in ((1.0, None), (0.72, WATER)):
            at = len(pts)
            for j in range(n):
                q = math.tau * j / n
                u, v = s * k * 1.3 * grow * ks[j] * math.cos(q), s * 1.25 * grow * ks[j] * math.sin(q)
                px, py = x + u * math.cos(turn) - v * math.sin(turn), y + u * math.sin(turn) + v * math.cos(turn)
                pts.append((px, py, ground_z(px, py) if z is None else z))
                ok.append(True)
            edges += [(at + j, at + (j + 1) % n) for j in range(n)]
            rings.append([Vector(p[:2]) for p in pts[at:at + n]])
        shores.append(rings)
        quad('kaluza', pts[at:at + n], (0, 0, 1))
    from mathutils.geometry import delaunay_2d_cdt
    # (no grid point inside a puddle: its bank stays even)
    drop = {i for i, p in enumerate(pts) if i < len(pts) - 26 * len(PUDDLES) and any(inside(p, r[0], 0.7) for r in shores)}
    back = [i for i in range(len(pts)) if i not in drop]
    new = {o: n for n, o in enumerate(back)}
    co, _, faces, orig, _, _ = delaunay_2d_cdt([Vector(pts[i][:2]) for i in back], [(new[a], new[b]) for a, b in edges], [], 0, 1e-4)
    wet = lambda x, y: math.hypot(x - BASIN[0], y - BASIN[1])
    skin = []
    for f in faces:
        ids = [back[orig[v][0]] for v in f]
        q = [pts[i] for i in ids]
        x, y = sum(t[0] for t in q) / 3, sum(t[1] for t in q) / 3
        if not any(ok[i] for i in ids) or any(inside((x, y), r[1]) for r in shores):
            continue
        if max(math.dist(q[i][:2], q[i - 1][:2]) for i in range(3)) > 12:
            continue
        n = 0.62 * noise(x, y, 13, 1) + 0.38 * noise(x, y, 5, 3) + rr.uniform(-0.05, 0.05)
        m = 'kurz' if n < 0.36 else 'zwir' if n < 0.56 else 'zwir2' if n < 0.72 else 'ziemia'
        if any(inside((x, y), r[0]) for r in shores):
            m = 'ziemia'
        elif wet(x, y) < 10.5:
            m = 'koleina' if wet(x, y) < 8.6 else 'ziemia'
        elif math.hypot(x - 31, y + 5) < 8:
            m = 'kurz'
        elif abs(x - road_x(y)) < 4.6 and y < -26 or math.hypot(x - ELITE[0], y - ELITE[1]) < 15 and n > 0.42:
            m = 'ziemia'
        quad(m, q, (0, 0, 1))
        skin.append(q)
    ruts(skin, shores)
    G = 'dno'
    # chips and pebbles swept to the edges
    G = 'bloki'
    with culled(flat_down):
        for i in range(34):
            q = rr.uniform(-20, 200)
            x, y, _ = P(q, -rr.uniform(1.5, 6))
            if math.hypot(x - BASIN[0], y - BASIN[1]) < 8 or 74 < q < 90:
                continue
            s = rr.uniform(0.3, 0.75)
            rock(rr.choice(['wap1', 'wap2', 'wap3']), (x, y, s * 0.35), (s * 1.3, s, s * 0.8), 1400 + i, 6, flat=0.35)


# ---------------------------------------------------------------- the foreman's court (the Elite)
def at_court(q, r):
    return ELITE[0] + r * math.cos(math.radians(q)), ELITE[1] + r * math.sin(math.radians(q))


def cut_block(q, r, w, dp, h, seed, ln=0.0, wedges=False):
    """A block half cut out of the rock behind the court, its face r studs from the ring's middle at the angle q: courses
    out of line, the ochre seam through it, drill rows down from the head, turf left on top."""
    rr = random.Random(seed)
    x, y = at_court(q, r)
    z = ter(x, y)
    with place((x, y, z), rz=math.radians(q - 90) + ln):
        cuts = [-1.0 - z, h * rr.uniform(0.24, 0.34), h * rr.uniform(0.42, 0.5), h * rr.uniform(0.54, 0.6), h * rr.uniform(0.74, 0.82)]
        lev = [[c + (rr.uniform(-0.5, 0.5) if 0 < i else 0) for i, c in enumerate(cuts)] for _ in range(3)]
        split = rr.uniform(-0.22, 0.22) * w          # the joint that parts the lower courses
        for i, m in enumerate(('wap2', 'wap1', 'zyla', rr.choice(['wap1', 'wap3']))):
            hw = w / 2 + [0.6, 0.0, -0.15, 0.1][i]
            ends = ((-hw, split + rr.uniform(-0.8, 0.8), 0, 1), (None, hw, 1, 2)) if i in (0, 1, 3) else ((-hw, hw, 0, 2),)
            last = None
            for e0, e1, l0, l1 in ends:
                e0 = last if e0 is None else e0
                last = e1
                out = [-1.1, 0.0, 0.3, -0.2][i] + rr.uniform(-0.75, 0.45) * (i != 2)
                pts = []
                for xx, l in ((e0, l0), (e1, l1)):
                    lo, hi = lev[l][i], lev[l][i + 1]
                    pts += [(xx, out, lo), (xx, dp + 1.6 - i * 0.4, lo), (xx, out + rr.uniform(0.0, 0.4), hi), (xx, dp + 1.3 - i * 0.4, hi)]
                hull(['wap2', 'wap1', 'wap3', 'wap1'][(i + l0 + seed) % 4] if i != 2 else m, pts)
                wide = e1 - e0
                if i == 1 and l0 == seed % 2 or i == 3 and l0 != seed % 2:        # a drill row, never the whole face
                    lo, hi = max(lev[l0][i], lev[l1][i]) + 0.25, min(lev[l0][i + 1], lev[l1][i + 1]) - 0.12
                    n = max(2, int(wide * 0.7))
                    for j in range(n):
                        xx = e0 + 0.6 + j * 0.92
                        if xx < e1 - 0.4:
                            e = rr.uniform(0.35, 1.0) * (hi - lo)
                            quad('wap_c', [(xx - 0.1, out - 0.03, hi - e), (xx + 0.1, out - 0.03, hi - e)] +
                                 [(xx + 0.1, out - 0.03, hi), (xx - 0.1, out - 0.03, hi)], (0, -1, 0))
                elif i == 0 and l0 == 0:                                           # a saw line
                    quad('wap_c', [(e0 + 0.3, out - 0.04, h * 0.13), (e1 - 0.3, out - 0.04, h * 0.15), (e1 - 0.3, out - 0.04, h * 0.15 + 0.18), (e0 + 0.3, out - 0.04, h * 0.13 + 0.18)], (0, -1, 0))
        # the head: broken off, one shoulder far lower than the other, no even crown
        hi_side = -1 if seed % 2 else 1
        zb = min(l[4] for l in lev) - 0.2
        big = w * rr.uniform(0.52, 0.66)
        x0, x1 = (-w / 2 + 0.3, -w / 2 + big) if hi_side < 0 else (w / 2 - big, w / 2 - 0.3)
        hull('wap1', [(xx + rr.uniform(-0.3, 0.3), yy + rr.uniform(-0.3, 0.3), zz_) for xx in (x0, x1) for yy, zz_ in ((0.5, zb), (dp + 0.5, zb), (1.0, h - 0.4), (dp - 0.2, h + 0.5))] +
             [(x0 + (x1 - x0) * rr.uniform(0.3, 0.7), 0.4, h - 1.6), ((x0 + x1) / 2, 2.4, h + 0.7)])
        u0, u1 = (x1 - 0.2, w / 2 - 0.2) if hi_side < 0 else (-w / 2 + 0.2, x0 + 0.2)
        low = zb + (h - zb) * rr.uniform(0.3, 0.55)
        rock('skala3', ((u0 + u1) / 2, dp * 0.55, zb + 0.3), (abs(u1 - u0) * 0.62, dp * 0.5, low - zb + 0.6), seed + 7, 10)
        if wedges:
            for j in range(4):
                xx = x0 + 0.9 + j * (x1 - x0 - 1.8) / 3
                hull('metal', [(xx + dx, 1.9 + dy, h + zz_) for dx, zz_ in ((-0.2, 0.55), (0.2, 0.55), (0, -0.8)) for dy in (-0.14, 0.14)])
        else:
            blob('trawa', ((x0 + x1) / 2, dp * 0.6, h + 0.2), ((x1 - x0) * 0.56, dp * 0.5, 0.75), seed + 9, 11)
        solid(-w / 2 - 0.3, w / 2 + 0.3, -0.6, dp + 1.2, -1.2, h * 0.8)
        solid(x0, x1, 0.7, dp + 0.3, h * 0.7, h)


def spoil(q0, q1, r0, r1, h, seed, n):
    """A heap of quarry waste along the ring from q0 to q1: its foot r0 from the middle, steep, with blocks stuck in it."""
    rr = random.Random(seed)
    prof = (0.0, 0.62, 1.0, 0.7, 0.0)
    grid = []
    for i in range(n + 1):
        u = i / n
        k = min(1.0, 0.25 + 2.6 * min(u, 1 - u)) * (0.86 + 0.28 * rr.random())
        row = []
        for j, p in enumerate(prof):
            q = q0 + (q1 - q0) * u + rr.uniform(-0.8, 0.8)
            x, y = at_court(q, r0 + (r1 - r0) * j / 4 + (rr.uniform(-0.5, 0.5) if 0 < j < 4 else rr.uniform(0, 0.6)))
            edge = j in (0, 4) or i in (0, n)
            row.append(Vector((x, y, ter(x, y) + (-0.5 if edge else h * k * p + rr.uniform(-0.4, 0.4)))))
        grid.append(row)
    for i in range(n):
        for j in range(4):
            a, b, c, d = grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]
            for t in ((a, b, c), (a, c, d)):
                quad(rr.choice(['zwir2', 'polka', 'ziemia', 'zwir']), t, (0, 0, 1))
        if 0 < i < n:
            f, r = grid[i][0], grid[i][2]
            f, r = (f + grid[i + 1][0]) / 2, (r + grid[i + 1][2]) / 2
            half = (grid[i][1] - grid[i + 1][1]).length / 2 + 0.6
            z0, z1 = ter(f.x, f.y), max(ter(r.x, r.y) + 0.4, r.z)
            solid_ramp((f.x, f.y), (r.x, r.y), half, z0, z1)
            b = (grid[i][4] + grid[i + 1][4]) / 2
            solid_ramp((b.x, b.y), (r.x, r.y), half, min(z1 - 0.3, ter(b.x, b.y)), z1)
    with culled(flat_down):
        for i in range(n * 2 + 2):
            u, j = rr.uniform(0.04, 0.96), rr.uniform(0.1, 3.2)
            a = grid[int(u * n)][int(j)].lerp(grid[int(u * n) + 1][int(j) + 1], 0.5)
            s = rr.uniform(0.6, 1.5)
            if i % 3 == 0:
                box(rr.choice(['wap1', 'wap3', 'wap2']), (a.x, a.y, a.z + s * 0.2), (s * 1.6, s * 2.2, s * 1.3), (rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), rr.uniform(0, 3)))
            else:
                rock(rr.choice(['skala', 'wap2', 'skala2']), (a.x, a.y, a.z + s * 0.15), (s * 1.2, s, s), seed + i, 8, flat=0.6)


def court_rock():
    """What the court was cut out of: a broken rock face with five half-cut blocks behind the seat, wild rock between and
    over them, heaps of waste closing both sides. The ring's middle (23 studs) and its way to the plaza stay open."""
    global G
    G = 'dwor_skala'
    for a in ((181, 36.6, 11.5, 4.6, 17.5, 2101, 0.02), (163.5, 38.0, 10.5, 4.6, 20.0, 2102, -0.05, True), (147.0, 38.5, 9.5, 4.4, 14.6, 2103, 0.08),
              (196.6, 34.7, 9.0, 2.6, 15.4, 2104, 0.04), (209.5, 31.4, 7.4, 2.8, 11.0, 2105, -0.1)):
        cut_block(*a)
    for i, (q, r, sx, sz, m) in enumerate(((171, 40.8, 4.2, 17.0, 'skala2'), (169.4, 37.9, 2.1, 10.5, 'skala3'), (189.5, 40.6, 4.0, 18.6, 'skala'), (155, 42.0, 4.0, 14.6, 'skala3'), (204.5, 34.8, 2.6, 13.0, 'skala2'),
                                           (138.5, 38.2, 4.4, 8.4, 'skala'), (220, 32.6, 3.2, 8.6, 'skala3'))):
        x, y = at_court(q, r)                    # the uncut rock standing behind the joints
        z, rr = ter(x, y), random.Random(2150 + i)
        with place((x, y, z), rz=math.radians(q - 90)):
            hull(m, [(sx_ * sx * k * rr.uniform(0.85, 1.1), sy * 2.6 * k * rr.uniform(0.85, 1.1), sz * t + (rr.uniform(-1.4, 1.0) if t == 1 else -1.2 if t == 0 else 0))
                     for sx_ in (-1, 1) for sy in (-1, 1) for t, k in ((0, 1.15), (0.6, 1.0), (1, 0.6))])
            solid(-sx, sx, -2.4, 2.4, -1.2, sz - 0.5)
    with culled(flat_down):                      # what fell from the face, at its foot
        for i, (q, r, s) in enumerate(((190.5, 35.2, 1.5), (146.0, 36.9, 1.4), (203.5, 31.4, 1.2), (141.0, 34.6, 1.7))):
            x, y = at_court(q, r)
            rock(['wap2', 'skala', 'wap1'][i % 3], (x, y, ter(x, y) + s * 0.35), (s * 1.3, s, s), 2170 + i, 9, flat=0.4)
            solid_cyl(x, y, s, -0.6, ter(x, y) + s)
    G = 'dwor_haldy'
    spoil(119, 135.5, 26.8, 33.2, 6.2, 2201, 5)
    spoil(215, 256, 27.0, 33.0, 6.6, 2202, 11)


def court():
    global G
    rr = random.Random(101)
    G = 'dwor'
    with place((-63.8, -50.9, 0.35), rz=math.pi / 2):              # front -Y looks east over his ring
        with culled(flat_down):
            # the seat's steps: odd blocks, no two level
            with scaled((0, 0, 0), 1.15):
                for (x, y, w, d, h, m) in ((-3.4, -1.0, 3.6, 6.4, 1.1, 'wap2'), (0.4, -1.2, 3.8, 6.8, 1.3, 'wap1'), (4.0, -0.8, 3.2, 6.2, 1.0, 'wap2'),
                                           (-1.9, 0.0, 3.4, 5.0, 2.5, 'wap1'), (1.7, 0.1, 3.6, 5.2, 2.7, 'wap3'), (0.1, 0.8, 5.0, 3.6, 3.9, 'wap2')):
                    box(m, (x, y, h / 2 - 0.9), (w, d, h + 1.8), (0, 0, rr.uniform(-0.05, 0.05)))
            solid(-6.2, 6.5, -4.9, 3.2, -1.2, 1.3)
            solid(-4.2, 4.1, -2.9, 3.4, 1.2, 3.0)
            solid(-2.9, 3.0, -1.1, 3.4, 2.9, 10.0)
            # at both sides of him two half-worked stones, his colours nailed to them
            for sx, h, ln in ((-1, 15.5, 0.03), (1, 13.0, -0.04)):
                with place((sx * 8.3, 3.0, 0), ry=ln):
                    hull('wap1' if sx < 0 else 'wap2', [(dx * 2.3, dy * 1.6, -1.6) for dx in (-1, 1) for dy in (-1, 1)] +
                         [(dx * 1.9, dy * 1.3, h + (0.9 if dx * sx > 0 else -0.6)) for dx in (-1, 1) for dy in (-1, 1)])
                    for j in range(5):
                        quad('wap_c', [(-1.75 + j * 0.42, -1.72, 0.8), (-1.6 + j * 0.42, -1.72, 0.8), (-1.6 + j * 0.42, -1.66, 3.0), (-1.75 + j * 0.42, -1.66, 3.0)], (0, -1, 0))
                solid(sx * 8.3 - 2.3, sx * 8.3 + 2.3, 1.4, 4.6, -1.2, h)
            hull('wap2', [(sx * 5.9, 4.3 + dy, zz_) for sx in (-1, 1) for dy in (0, 1.9) for zz_ in (-1.4, 7.4)] + [(-1.9, 4.5, 11.0), (2.4, 4.5, 10.0), (0, 6.2, 10.2)])
            solid(-5.9, 5.9, 4.3, 6.2, -1.2, 9.0)
        for sx, h, m in ((-1, 15.0, 'lata1'), (1, 12.6, 'lata3')):
            xx = sx * 8.3 + (0.35 if sx < 0 else -0.4)
            for j, (z0, z1, w0, w1) in enumerate(((h - 1.4, h - 4.4, 1.5, 1.45), (h - 4.3, h - 7.4, 1.45, 1.35), (h - 7.3, h - 9.4, 1.3, 0.35))):
                hull([m, 'lata2' if sx > 0 else m, 'lata4' if sx < 0 else m][j], [(xx + s * w + (0.05 * j), yy, z) for s in (-1, 1) for z, w in ((z0, w0), (z1, w1)) for yy in (1.0 - 0.06 * (j % 2), 1.18)])
            beam('belki', (xx - 1.9, 1.05, h - 1.3), (xx + 1.9, 1.05, h - 1.2), 0.3)
            flame_sign((xx, 0.92, h - 5.2), 0.95)
        # the seat: an ore cart on its end, stuffed with rags and coin
        with scaled((0.05, 0.95, 4.42), 1.45), place((0, 0, 0), rx=-0.12):
            hull('rdza', [(sx * 1.9, yy, zz_) for sx in (-1, 1) for yy, zz_ in ((0.9, 0), (1.6, 0), (0.9, 4.6), (1.6, 4.4))])
            for sx in (-1, 1):
                hull('rdza', [(sx * q, yy, zz_) for q in (1.75, 2.05) for yy, zz_ in ((-1.5, 0), (1.5, 0), (-1.3, 2.0), (1.4, 4.4))])
                box('metal', (sx * 1.92, 0.0, 0.9), (0.5, 3.1, 0.3))
                cyl('zloto', (sx * 1.9, -1.2, 2.0), 0.3, 0.3, 6, 0.12)
            box('metal', (0, 1.2, 4.55), (4.3, 0.9, 0.3))
            box('lata1', (0, -0.2, 0.55), (3.4, 2.7, 0.9), (0.05, 0, 0.03))
            box('lata2', (0.5, 0.72, 2.2), (1.7, 0.3, 2.3), (0.05, 0.12, 0))
            box('lata4', (-0.8, 0.74, 2.0), (1.3, 0.28, 1.9), (0.05, -0.1, 0))
        # the fan of tools behind it: a crown of picks and shovels
        with scaled((0, 3.9, 6.4), 1.15):
            for i in range(5):
                t = math.radians(-30 + 15 * i)
                L = 7.4 + (1.2 if i % 2 == 0 else 0) + (0.4 if i == 2 else 0)
                a = Vector((math.sin(t) * 1.6, -0.1 * (i % 2), math.cos(t) * 1.6))
                b = Vector((math.sin(t) * L, -0.1 - 0.1 * (i % 2), math.cos(t) * L))
                limb('drewno', a, b, 0.24, 0.18, 5)
                with place(tuple(b), ry=t):
                    if i % 2 == 0:
                        hull('metal', [(sx * w, yy, zz_) for sx in (-1, 1) for w, zz_ in ((0.62, -0.4), (0.72, 0.9), (0.2, 1.9)) for yy in (-0.12, 0.1)])
                    else:
                        pick_head((0, 0, -0.1), 1.05)
            cyl('zloto', (0, -0.25, 4.6), 0.95, 0.25, 9, None, (math.pi / 2, 0, 0))
        with scaled((0, 0, 0), 1.15):
            candles((-3.7, -2.6, 0.95), 6, 1.1, 1010)
            candles((4.2, -2.4, 0.85), 5, 1.0, 1011)
            candles((-2.6, -1.6, 2.35), 3, 0.6, 1012)
            candles((2.8, -1.5, 2.55), 4, 0.6, 1013)
            lamp_at((-3.2, -3.4, 3.0), 300)
            lamp_at((3.6, -3.2, 3.0), 300)
        with culled(flat_down):
            loot((-6.1, -8.1, -0.2), 1.25, 105)
            loot((8.4, -2.4, -0.3), 0.8, 106, chest=False)
        solid_cyl(-6.1, -8.1, 2.2, -0.5, 1.8)
    court_rock()
    # his ring: worn stones let into the ground, four stumps with candle ends, two leaning stones towards the slide
    G = 'dwor'
    with culled(flat_down):
        for i in range(30):
            q = math.radians(12 * i + rr.uniform(-3, 3))
            if 40 < math.degrees(q) % 360 < 66 or 325 < math.degrees(q) % 360 or math.degrees(q) % 360 < 14:
                continue                                     # open towards the plaza and the road
            x, y = ELITE[0] + 22.0 * math.cos(q), ELITE[1] + 22.0 * math.sin(q)
            if math.hypot(x + 57, y + 50) < 5.6:
                continue                                     # before the seat
            w, h, z = rr.uniform(1.4, 2.0), rr.uniform(0.35, 0.75), max(ter(x, y), -0.1)
            with place((x, y, z), rz=q + rr.uniform(-0.12, 0.12)):
                hull(['wap2', 'wap1', 'skala2'][i % 3], [(sx * k, sy * w * k, zz_) for sx in (-0.85, 0.85) for sy in (-1, 1) for k, zz_ in ((1, -0.6), (0.94, h * rr.uniform(0.5, 1)), (0.6, h + 0.12))])
        for i, q in enumerate((112, 222, 262, 288)):
            x, y = ELITE[0] + 25.2 * math.cos(math.radians(q)), ELITE[1] + 25.2 * math.sin(math.radians(q))
            z = ter(x, y)
            hull('wap1' if i % 2 else 'wap2', [(x + sx * 1.2, y + sy * 1.1, z - 1.0) for sx in (-1, 1) for sy in (-1, 1)] +
                 [(x + sx * 0.95, y + sy * 0.9, z + 2.5 + 0.3 * sx) for sx in (-1, 1) for sy in (-1, 1)])
            solid_cyl(x, y, 1.15, z - 0.8, z + 2.6)
            candles((x, y, z + 2.5), 5, 0.7, 1020 + i, light=i in (0, 2))
        for x, y, h, ln, m in ((-46.5, -26.4, 9.0, 0.14, 'wap1'), (-38.0, -23.6, 6.4, -0.1, 'wap2')):
            with place((x, y, 0), rz=0.4, ry=ln):
                hull(m, [(sx * 1.9, sy * 1.3, -0.8) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 1.5, sy * 1.1, h + sx * 0.7) for sx in (-1, 1) for sy in (-1, 1)])
                for j in range(4):
                    quad('wap_c', [(-1.1 + j * 0.6, -1.3, h * 0.45), (-0.95 + j * 0.6, -1.3, h * 0.45), (-0.95 + j * 0.6, -1.19, h - 0.9), (-1.1 + j * 0.6, -1.19, h - 0.9)], (0, -1, 0))
            solid_cyl(x, y, 1.9, -0.5, h)
    G = 'szmaty'
    rags((-45.6, -26.6, 8.2), (-38.6, -23.9, 5.8), 6, 0.5, 1030)
    q = math.radians(222)
    x, y = ELITE[0] + 25.2 * math.cos(q), ELITE[1] + 25.2 * math.sin(q)
    limb('belki', (x, y, ter(x, y) + 1), (x - 0.6, y - 0.4, 10.5), 0.3, 0.22, 5)
    rags((-65.3, -58.2, 14.6), (x - 0.6, y - 0.4, 10.2), 7, 0.8, 1032)


# ---------------------------------------------------------------- the overseer's hut, signs, posts, lines of rags
def hut():
    global G
    G = 'chata'
    rr = random.Random(51)
    with place((41.0, -27.0, 0), rz=math.radians(-120)):
        W, D, H = 5.0, 4.0, 5.8
        with culled(flat_down):
            box('skala2', (0, 0, 0.05), (2 * W + 0.9, 2 * D + 0.9, 1.3))
        for i in range(6):
            x = -W + 0.83 + i * 1.667
            for sy in (-1, 1):
                if sy < 0 and i in (3, 4):
                    continue
                h = H + rr.uniform(-0.1, 0.5)
                box(['stare', 'deski', 'stare2', 'stare'][(i + (sy > 0)) % 4], (x, sy * D, 0.6 + h / 2), (1.62, 0.34, h), (0, rr.uniform(-0.02, 0.02), 0))
        for sx in (-1, 1):
            for i in range(5):
                y = -D + 0.8 + i * 1.6
                t = 1 - abs(y) / D
                h = H + 3.6 * t
                box(['deski', 'stare2', 'stare'][(i + (sx > 0)) % 3], (sx * W, y, 0.6 + h / 2), (0.34, 1.56, h), (rr.uniform(-0.02, 0.02), 0, 0))
        # the door ajar, light behind it; a round window; a patch where a board is gone
        box('stare', (1.65, -D, 5.9), (3.3, 0.34, 1.4))
        quad('okno', [(0.1, -D + 0.1, 0.7), (3.2, -D + 0.1, 0.7), (3.2, -D + 0.1, 5.2), (0.1, -D + 0.1, 5.2)], (0, -1, 0))
        with place((3.1, -D - 0.1, 0.7), rz=0.55):
            for j in range(3):
                box(['deski', 'stare2', 'deski'][j], (-0.5 - j * 0.98, 0, 2.2 - 0.1 * j), (0.93, 0.22, 4.3 - 0.2 * j))
            box('belki', (-1.45, -0.16, 1.2), (2.8, 0.12, 0.4))
            box('belki', (-1.45, -0.16, 3.4), (2.8, 0.12, 0.4))
        cyl('belki', (-2.7, -D + 0.1, 3.7), 1.05, 0.45, 8, None, (math.pi / 2, 0, 0))
        cyl('okno', (-2.7, -D - 0.3, 3.7), 0.78, 0.12, 8, None, (math.pi / 2, 0, 0))
        box('lata2', (W + 0.22, 1.0, 3.4), (0.12, 2.4, 2.6), (0.12, 0, 0))
        # a roof of everything they found
        for sy in (-1, 1):
            for j in range(4):
                t0, t1 = j / 4, (j + 1) / 4 + 0.04
                Y = lambda t: sy * (D + 1.5) * t
                Z = lambda t: 11.0 - 5.0 * t - 0.4 * math.sin(math.pi * t)
                for x0, x1 in ((-W - 1.0, -0.4), (-0.4, W + 1.0)):
                    m = ['dach', 'dach2'][(j + (x0 > -1)) % 2]
                    if (sy, j, x0 > -1) in ((-1, 1, False), (1, 2, True)):
                        m = 'lata3'
                    if (sy, j, x0 > -1) == (-1, 2, True):
                        m = 'deski'
                    lift = 0.13 * (3 - j) + rr.uniform(0, 0.13)
                    hull(m, [(xx, Y(t), Z(t) + lift + dz) for t in (t0, t1) for xx in (x0, x1) for dz in (0, 0.34)])
        beam('belki', (-W - 1.4, 0, 11.7), (W + 1.4, 0, 11.4), 0.55)
        for i in range(4):
            box(['skala', 'skala2'][i % 2], (-3.0 + 0.1 * (i % 2), 1.6, 8.6 + 1.5 * i), (1.9 - 0.12 * i, 1.8 - 0.1 * i, 1.6), (0, 0, 0.1 * i))
        cyl('metal', (-3.0, 1.6, 13.9), 0.8, 0.7, 6, 0.15)
        patchwork([(-0.6, -D - 0.1, 6.5), (4.2, -D - 0.1, 6.4), (4.6, -D - 3.6, 5.6), (-0.8, -D - 3.6, 5.3)], 4, 511, 0.3)
        for xx in (-0.7, 4.5):
            limb('drewno', (xx, -D - 3.4, -0.4), (xx, -D - 3.3, 5.6), 0.2, 0.17, 5)
        with culled(flat_down):
            barrel((-4.4, -D - 1.5, 0))
            crate((-2.4, -D - 1.7, 0), 1.8, 0.4)
            crate((1.6, 5.7, 0), 2.2, 0.2)
            crate((1.5, 5.6, 2.2), 1.5, 0.7)
            barrel((3.9, 5.5, 0), 2.4, 0.95)
        lantern((-2.4, -D - 1.7, 1.85), 1.0)
        solid(-5.4, 5.4, -4.4, 4.4, -0.5, 8.6)
        solid(-5.4, -1.5, -6.7, -4.4, -0.5, 2.4)
        solid(0.4, 4.9, 4.4, 6.9, -0.5, 3.4)


def sign(c, rz, kind, h=4.6, arrow=1):
    """A crooked board on a post: a picture, never a letter."""
    global G
    G = 'znaki'
    x, y, z = c
    with place(c, rz=rz):
        limb('belki', (0, 0, -0.7), (0.25, 0, h + 1.0), 0.32, 0.25, 5)
        with place((0.2, -0.36, h - 0.2), ry=0.08 * arrow):
            hull('deski', [(-1.9 * arrow, yy, zz_) for yy in (-0.13, 0.13) for zz_ in (-0.95, 1.0)] + [(1.5 * arrow, yy, zz_) for yy in (-0.13, 0.13) for zz_ in (-1.1, 0.9)] +
                 [(2.8 * arrow, yy, -0.05) for yy in (-0.13, 0.13)])
            if kind == 'flame':
                flame_sign((-0.1, -0.16, 0.0), 0.62)
            elif kind == 'pick':
                beam('lata4', (-0.75, -0.2, -0.75), (0.45, -0.2, 0.5), 0.12, 0.2)
                for a, b in (((-0.35, 0.72), (0.4, 0.62)), ((0.4, 0.62), (0.85, 0.0))):
                    beam('lata4', (a[0], -0.2, a[1]), (b[0], -0.2, b[1]), 0.12, 0.24)
            else:                                            # two eyes and a row of teeth: his ground
                for sx in (-1, 1):
                    hull('lata2', [(sx * 0.65 + dx, yy, dz) for dx, dz in ((-0.36, 0.25), (0.36, 0.25 + 0.14 * sx), (0, 0.62)) for yy in (-0.2, -0.1)])
                for j in range(4):
                    hull('lata4', [(-0.72 + j * 0.48 + dx, yy, dz) for dx, dz in ((-0.2, -0.12), (0.2, -0.12), (0, -0.62)) for yy in (-0.2, -0.1)])
    solid_cyl(x, y, 0.4, z - 0.5, z + h)


def way_in():
    global G
    G = 'znaki'
    for sx, x, h in ((-1, -15.2, 15.0), (1, 15.4, 13.4)):
        limb('drewno', (x, -30, -0.8), (x + sx * 0.8, -30, h), 0.62, 0.4, 6)
        with culled(flat_down):
            for i in range(4):
                rock(['skala2', 'wap2'][i % 2], (x + 1.0 * math.cos(i * 1.6), -30 + 1.0 * math.sin(i * 1.6), 0.4), (0.9, 0.8, 0.8), 1500 + i + sx * 5, 8, flat=0.4)
        beam('belki', (x + sx * 0.3, -30.2, 6.2), (x + sx * 0.3, -32.0, 6.4), 0.36)
        lantern((x + sx * 0.3, -31.7, 6.55), 1.35)
        solid_cyl(x, -30, 1.2, -0.5, h)
    G = 'szmaty'
    rags((-16.0, -30, 14.6), (16.2, -30, 13.0), 15, 1.0, 1520)
    sign((19.0, -29.0, 0), math.radians(10), 'pick', 4.6, 1)
    sign((-18.6, -29.0, 0), math.radians(-6), 'teeth', 4.8, -1)
    G = 'latarnie'
    for x, y, ln in ((-25.6, -13.6, 0.3), (24.6, -20.0, -0.2), (23.6, 2.8, 0.2), (-22.6, 18.6, 0.3)):
        post_lamp((x, y, 0), 4.2, ln)


def lines():
    """One line of rags from the scaffold to the great stone."""
    global G
    G = 'szmaty'
    c = Vector(P(64.0, 5.4, 26.2))
    rags(Vector(P(95.5, 4.2, 33.0)), c, 13, 1.2, 1602)


# ---------------------------------------------------------------- what grows
def blade(m, p, tip, r, turn):
    p, tip = Vector(p), Vector(tip)
    b = [p + Vector((r * math.cos(turn + k * 2.094), r * math.sin(turn + k * 2.094), 0)) for k in range(3)]
    for k in range(3):
        u, v = b[k], b[(k + 1) % 3]
        quad(m, (u, v, tip), (u + v) / 2 - p)


def tuft(c, s, rr):
    x, y, z = c
    for i in range(4):
        a = i * 1.57 + rr.uniform(-0.5, 0.5)
        d = rr.uniform(0.05, 0.3) * s
        blade(['trawa', 'trawa2', 'mech', 'trawa'][i], (x + d * math.cos(a), y + d * math.sin(a), z - 0.08),
              (x + (d + 0.55 * s) * math.cos(a), y + (d + 0.55 * s) * math.sin(a), z + rr.uniform(0.9, 1.7) * s), 0.17 * s, a)


def flower(c, rr):
    x, y, z = c
    col = rr.choice(['kwiat_z', 'kwiat_z', 'kwiat_f'])
    for j in range(3):
        fx, fy, h, s = x + rr.uniform(-0.8, 0.8), y + rr.uniform(-0.8, 0.8), rr.uniform(0.6, 1.2), 0.24
        blade('trawa2', (fx, fy, z - 0.08), (fx, fy, z + h), 0.1, 0)
        hull(col, [(fx - s, fy - s * 0.6, z + h), (fx + s, fy - s * 0.6, z + h), (fx, fy + s, z + h), (fx, fy, z + h - 0.3)])


def bush(c, s, seed):
    x, y, z = c
    rr = random.Random(seed)
    with culled(flat_down):
        for j in range(2):
            blob(['lisc', 'lisc2'][j], (x + rr.uniform(-0.7, 0.7) * s, y + rr.uniform(-0.7, 0.7) * s, z + 0.55 * s), (1.3 * s, 1.1 * s, 0.9 * s), seed * 3 + j, 10)


def tree(c, h, seed, birch=False):
    x, y, z = c
    rr = random.Random(seed)
    lx, ly = rr.uniform(-1, 1), rr.uniform(-1, 1)
    limb('brzoza' if birch else 'kora', (x, y, z - 1.2), (x + lx, y + ly, z + h), 0.5, 0.22, 6)
    for j in range(4):
        a = rr.uniform(0, 1) + j * 1.6
        r_ = [0.4, 1.7, 1.9, 1.5][j]
        blob(['lisc2', 'lisc', 'lisc', 'lisc2'][j], (x + lx + r_ * math.cos(a), y + ly + r_ * math.sin(a), z + h + [1.4, -0.6, -1.4, 0][j]),
             (rr.uniform(2.0, 2.9), rr.uniform(2.0, 2.9), rr.uniform(1.6, 2.4) * (1.25 if birch else 1.0)), seed * 7 + j, 12)
    solid_cyl(x, y, 0.6, z - 0.5, z + h * 0.6)


def moss():
    global G
    G = 'zielen'
    rr = random.Random(12)
    n = 0
    while n < 30:
        q = rr.uniform(-20, 200)
        s = sector(q)
        if rr.random() > {'east': 1, 'fall': 1, 'slide': 0.7, 'dens': 0.4, 'face': 0.12, 'wheel': 0.15}[s] or 70 < q < 94:
            continue
        zt = 44.3 if s == 'fall' or rr.random() < 0.3 else rr.choice(BENCH[s])[1]
        if zt * fall(q) < 4:
            continue
        d = 23.0 if zt > 40 else front(q, zt - 1.5, zt)
        x, y, rz = fr(q, d)
        top = zt * fall(q) + 0.25
        w, dr = rr.uniform(1.6, 4.2), rr.uniform(1.8, 5.5)
        with place((x, y, top), rz=rz):
            hull(rr.choice(['mech', 'lisc', 'trawa2']), [(-w / 2, -0.45, 0.1), (w / 2, -0.45, 0.1), (-w / 2, 1.1, 0.2), (w / 2, 1.1, 0.2), (-w * 0.3, -0.4, -dr),
                                                       (w * 0.25, -0.4, -dr * 0.7), (0, -0.75, -dr * 0.45), (-w * 0.45, -0.3, -dr * 0.4)])
        n += 1


def greenery():
    global G
    rr = random.Random(71)
    kept = [(-64, -50, 14), (-12.4, 27.6, 4), (41, -27, 10), (-61, -36.4, 6), (-15.8, -70.7, 6), (-26.3, -20.2, 6), (30.6, -4.4, 6), (33.4, -14.4, 5), (-29, -3.4, 5)]
    free = lambda x, y: all(math.hypot(x - a, y - b) > r for a, b, r in kept)
    G = 'trawa'
    n = f = tries = 0
    while (n < 118 or f < 34) and tries < 9000:
        tries += 1
        x, y = rr.uniform(-69, 69), rr.uniform(-66, 71)
        a, d = polar(x, y)
        a = a - 360 if a > 270 else a
        inn = A0 < a < A1
        if inn and d > 34 or not free(x, y):
            continue
        if inn and d > 0.5:
            s = sector(a)
            if d < 24 and rr.random() > {'east': 1, 'fall': 0.5, 'slide': 0.5, 'dens': 0.15, 'face': 0.05, 'wheel': 0.0}[s]:
                continue
            if d < 24 and any(abs(front(a, z0 + 0.5, z0 + 3) - d) < 0.9 for z0 in (8, 15, 16, 24)):
                continue
            if abs(a - SLIDE_A) < 13 and d < 18:
                continue
            z = bench_z(x, y)
        else:
            if on_floor(x, y) and not (inn and -3 < d and (a < 20 or a > 188)) or (x / 71) ** 2 + ((y - 8) / 75) ** 2 > 1:
                continue
            if abs(x - road_x(y)) < 9 and y < -26:
                continue
            z = max(ter(x, y), -0.1) if y < -22 else 0.0
        if n < 118:
            tuft((x, y, z), rr.uniform(0.8, 1.5), rr)
            n += 1
        elif not on_floor(x, y):
            flower((x, y, z), rr)
            f += 1
    G = 'drzewa'
    for i, (a, d, s) in enumerate(((2, 9.5, 1.5), (14, 21, 1.4), (-10, 15, 1.4), (24, 24.8, 1.6), (47, 24.6, 1.5), (100, 27, 1.7), (136, 28, 1.6), (160, 27, 1.5),
                                   (186, 21, 1.4), (199, 10, 1.4), (118, 24.8, 1.2), (72, 28, 1.6))):
        x, y, _ = P(a, d)
        bush((x, y, bench_z(x, y)), s, 80 + i)
    for (x, y, s) in ((-52, -27, 1.5), (53, -40, 1.6), (57, -20, 1.5), (30, -57, 1.4), (-68, -78, 1.6), (47, -50, 1.3)):
        bush((x, y, ter(x, y)), s, int(abs(x * 7 + y)))
    for i, (a, d, h, birch) in enumerate(((8, 28.5, 10.5, False), (30, 29.5, 9.0, True), (62, 28.0, 11.0, False), (88, 29.5, 8.5, True), (110, 29.0, 12.0, False),
                                          (130, 28.0, 9.0, True), (157, 29.0, 11.5, False), (190, 28.5, 8.5, True), (-14, 27.5, 7.5, True))):
        x, y, _ = P(a, d)
        tree((x, y, bench_z(x, y)), h, 90 + i, birch)
    for (x, y, h, birch) in ((54, -46, 9.5, False), (-47, -80, 9.0, True)):
        tree((x, y, ter(x, y)), h, int(abs(x + y)), birch)


# ---------------------------------------------------------------- scene, export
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


def build_scene():
    global G
    make_cols()
    walls()
    cliff()
    rim()
    waterfall()
    slide()
    ax, ay, arz = adit()
    track(ax, ay, arz)
    wheelhouse()
    # the quest's two side tunnels stand at the adit's shoulders (Data/Areas anchors tunnel_2, tunnel_3)
    den(101.5, 0, 3.2, 201, 3.0, True, 1)
    den(64.2, 0, 3.2, 202, 3.0, True, -1)
    den(78.5, 15, 3.4, 203, 3.4, True, 1, True, (2.7, 0.3))        # (its awning stands on the adit's canopy)
    den(153.0, 6.5, 3.0, 204, 3.2, True, -1)
    den(160.0, 15, 3.0, 205, 3.0, False, 1)
    den(5.0, 8, 3.0, 206, 3.0, True, 1)
    den(145.2, 15, 2.8, 207, 2.6, False, -1)
    monolith()
    scaffold(98.5, 15, (5.7, 11.4, 17.0))
    for a, z0, z1 in ((54.2, 0, 15), (147.5, 0, 6.5), (162.2, 6.5, 15), (152.4, 15, 24), (143.8, 24, 32), (-1.0, 8, 16), (121.0, 32, 43.5)):
        face_ladder(a, z0, z1)
    stone_yard()
    x, y, rz = fr(112.0, -1.3)
    tool_rack((x, y, 0), rz, 1701)
    work_spot((-12.4, 27.6, 0), 0.3)
    court()
    G = 'bloki'
    x, y, _ = P(147, 2.6, 0)
    with culled(flat_down):
        loot((x, y, 6.5 * fall(147)), 0.8, 1702, chest=False)
        x, y, _ = P(71.5, 4.4, 0)
        loot((x, y, 15), 0.85, 1703)
    hut()
    way_in()
    lines()
    floor()
    moss()
    greenery()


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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    coll = bpy.data.collections.new('stare_wyrobisko')
    bpy.context.scene.collection.children.link(coll)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], coll)
        objs.append(o)
        print('  %-22s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    ref = marker(coll)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'OBJECTS', len(objs), 'MATS', len({m.name for o in objs for m in o.data.materials}), 'SOLIDS', len(SOLIDS),
          'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)], [round(max(v[i] for v in vs), 1) for i in range(3)])
    for p, w, _ in LIGHTS:
        print('LIGHT', tuple(round(c, 1) for c in p), w)
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'v03.glb'), use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')


main()
