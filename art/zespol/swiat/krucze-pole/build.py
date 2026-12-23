"""Krucze Pole v01 (swiat.krucze-pole): Crow Field in the Whispering Meadows (lvl 8-12), the home of the carrion crows.

A forsaken field gone golden and wild. At the back a rocky tor with cliffs and, on its top, a colossal dead oak whose
bare crown (69 studs over the field) is full of great stick nests stuffed with stolen shiny trinkets; its roots claw
down the rock, a dark hollow in the trunk glitters with more. A ramp climbs across the tor's face to the hollow. On the
left the stump of a stone mill-tower with a broken roof, a walkable spiral ledge round it up to a breach and an upper
floor. Right and left broken strips of overgrown wheat, collapsing rail fences, a half-buried plough, pumpkins and a
tipped cart; five giant patched scarecrows lean on forked poles, their coats down to the ground and their sleeves
drooping (a bell shape: never a T, a cross or a hanging figure). In the middle a trampled open plaza, a straight way
out through the old field gate.

Units: 1 Blender unit = 1 stud. Origin = the middle of the model at field level. The way in comes from -Y.
Blender Z up, the GLB is Y up. One object per element group (krucze_<group>), each with its own material slots, object
origin = bottom centre; the 1-stud marker cube `world_crow_field_01__ref` sits at the scene origin.
`krucze_wrony` (the perched crows) is an object of its own: it can be left out without touching the rest.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1,2,3,4] [--res 100] [--out DIR]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = arg('--out', HERE)
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_crow_field_01'

PAL = {
    # the dead oak: bleached grey bark, darker furrows, pale broken wood
    'kora': '#6A635E', 'kora2': '#565050', 'kora3': '#7E766F', 'drzazga': '#B59B78', 'dziupla': '#120E10',
    # the tor: cool grey rock, dry turf, moss, trodden earth
    'skala': '#6C7077', 'skala2': '#595D66', 'skala3': '#80838A', 'darn': '#7C7F45', 'darn2': '#92894A', 'mech': '#566B3C',
    'ziemia': '#75634E', 'ziemia2': '#6D5B47', 'ziemia3': '#7C6A53', 'slad': '#5E4D3C',
    # the nests, trinkets, eggs
    'patyk': '#5C4A3B', 'patyk2': '#7A6450', 'patyk3': '#44372E', 'zloto': '#E0A93A', 'srebro': '#C3CAD4', 'klejnot': '#3FA7B8', 'klejnot2': '#B2405A',
    'jajo': '#7FA39A', 'jajo_c': '#3F5450',
    # wheat, straw
    'zboze': '#C6A24C', 'zboze2': '#AD8B40', 'klos': '#DFC67C', 'zdzblo': '#94793C', 'sloma': '#CDB46E',
    # the tower
    'mur': '#8B8880', 'mur2': '#76746F', 'mur3': '#9C978B', 'gont': '#4B4650', 'gont2': '#5C5058', 'belka': '#4A3A2E', 'deska': '#7B6550', 'deska2': '#8F7860',
    # the scarecrows
    'worek': '#AE9A78', 'szew': '#2A211C', 'p_rdza': '#7A4A3A', 'p_granat': '#414B5E', 'p_mech': '#5A6146', 'p_wino': '#5E3E48', 'p_szary': '#6E6A68',
    'p_latka': '#94784C', 'p_latka2': '#7C848C', 'kapelusz': '#3A3034', 'kapelusz2': '#54443A',
    # the farm's things, crows, feathers, bones
    'zelazo': '#4A4C52', 'dynia': '#D0702A', 'dynia2': '#B65A24', 'lodyga': '#5E6B38', 'pioro': '#1D1E29', 'pioro2': '#2E3145', 'dziob': '#4A4640', 'oko': '#E8C24A',
    'kosc': '#D8D0BA', 'kosc2': '#BDB49C', 'ogien': '#FFB35C',
}
EMIT = {'ogien': 4.0}
ALPHA = {}
ROUGH = {'zloto': 0.28, 'srebro': 0.25, 'klejnot': 0.2, 'klejnot2': 0.2, 'pioro': 0.45, 'pioro2': 0.4, 'zelazo': 0.5, 'dynia': 0.6, 'dynia2': 0.6, 'jajo': 0.5}
METAL = {'zloto': 0.7, 'srebro': 0.75, 'zelazo': 0.5}
CTX = {'c_traw': '#5C7043', 'c_traw2': '#526640', 'c_traw3': '#6B7A48', 'c_road': '#7A664E', 'c_las': '#2F4A38', 'c_las2': '#28402F', 'c_las3': '#3A553C',
       'c_pien': '#3E322A', 'c_far': '#49506B', 'c_far2': '#3D4460', 'c_snow': '#A9B4C8', 'c_man': '#7E4636', 'c_man2': '#C8A88C'}
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261222)
LIGHTS = []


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


def tri(m, a, b, c):
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    try:
        BMg.faces.new([BMg.verts.new(XF @ Vector(p)) for p in (a, b, c)])
    except ValueError:
        pass


def ribbon(m, L, Rr):
    for i in range(len(L) - 1):
        poly(m, [L[i], Rr[i], Rr[i + 1], L[i + 1]])




# ---------------------------------------------------------------- swept tubes, patches
def smooth(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * min(1.0, max(0.0, t))


def quadf(m, a, b, c, d):
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    try:
        BMg.faces.new([BMg.verts.new(XF @ Vector(p)) for p in (a, b, c, d)])
    except ValueError:
        pass


def rings(m, L, cap0=False, cap1=True, tip=None):
    """Skin a list of equal rings (counter-clockwise seen from the end). m: a name or f(ring, side)."""
    f = m if callable(m) else (lambda i, j: m)
    n = len(L[0])
    for i in range(len(L) - 1):
        for j in range(n):
            k = (j + 1) % n
            quadf(f(i, j), L[i][j], L[i][k], L[i + 1][k], L[i + 1][j])
    if tip is not None:
        for j in range(n):
            tri(f(len(L) - 1, j), L[-1][j], L[-1][(j + 1) % n], tip)
    elif cap1:
        poly(f(len(L) - 1, 0), L[-1])
    if cap0:
        poly(f(0, 0), list(reversed(L[0])))


def tube(m, P, rad, n=6, tip=False, cap0=False, wob=0.0, seed=0, flute=None):
    """A bent limb through the points P with the radii rad; tip: ends in a point; flute(a): radius factor by angle."""
    rr = random.Random(seed)
    P = [Vector(p) for p in P]
    N = None
    L = []
    last = len(P) - 1 if tip else len(P)
    for i in range(last):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if N is None:
            N = d.orthogonal().normalized()
        N = (N - d * N.dot(d)).normalized()
        B = d.cross(N)
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            r = rad[i] * (1 + rr.uniform(-wob, wob)) * (flute(a, i) if flute else 1)
            ring.append(P[i] + N * (r * math.cos(a)) + B * (r * math.sin(a)))
        L.append(ring)
    rings(m, L, cap0, not tip, P[-1] if tip else None)


def patch(m, pts, z, skirt=1.3, c=None):
    """A flat patch of ground (star-shaped round c) whose edge slopes into the turf."""
    cx = c[0] if c else sum(p[0] for p in pts) / len(pts)
    cy = c[1] if c else sum(p[1] for p in pts) / len(pts)
    n = len(pts)
    f = m if callable(m) else (lambda i: m)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        tri(f(i), (cx, cy, z), (a[0], a[1], z), (b[0], b[1], z))
        o = []
        for p in (a, b):
            dx, dy = p[0] - cx, p[1] - cy
            k = 1 + skirt / max(1.0, math.hypot(dx, dy))
            o.append((cx + dx * k, cy + dy * k, -0.45))
        quadf(f(i), (a[0], a[1], z), o[0], o[1], (b[0], b[1], z))


def ragged(cx, cy, rx, ry, n, seed, jit=0.12, rot=0.0):
    rr = random.Random(seed)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + rr.uniform(-jit, jit)
        x, y = rx * k * math.cos(a), ry * k * math.sin(a)
        out.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    return out


# ---------------------------------------------------------------- the field's ground: the plaza, the way, the tilled strips
PLAZA = (0.0, -15.0, 16.0)


def ground():
    global G
    G = 'ziemia'
    rr = random.Random(3)
    # the way out (under the plaza's sheet)
    pts = [(-6.2, -24), (-7.0, -36), (-6.0, -47), (-7.4, -55), (-6.6, -63.0), (0, -63.6), (6.8, -63.0), (7.2, -54), (6.2, -46), (7.4, -36), (6.4, -24)]
    patch('ziemia', pts, 0.05, 1.4, (0, -42))
    patch('ziemia', ragged(0, -14.5, 20.5, 19.5, 22, 5, 0.07), 0.1, 1.8)
    for k, (x, y, rx, ry, rot) in enumerate(((-9, -5, 7, 3.6, 0.5), (8.5, -21, 7.5, 4, 0.7), (-8, -24, 6, 3.4, -0.4), (9, -4.5, 5.5, 3, -0.6), (0.5, -13, 5, 3.6, 0.2))):
        poly('ziemia3' if k % 2 else 'ziemia2', [(px, py, 0.115 + 0.002 * k) for px, py in ragged(x, y, rx, ry, 10, 300 + k, 0.16, rot)])
    # trodden arcs where the beasts keep circling
    for k, (r, a0, a1, w) in enumerate(((13.4, 0.2, 2.1, 1.5), (12.4, 2.7, 4.3, 1.7), (14.6, 4.9, 6.0, 1.3), (6.0, 0.9, 2.9, 1.3))):
        n = 7
        A, B = [], []
        for i in range(n):
            a = lerp(a0, a1, i / (n - 1))
            ww = w * math.sin(math.pi * (i + 0.25) / (n - 0.5)) * rr.uniform(0.8, 1.1)
            for L, s in ((A, 1), (B, -1)):
                L.append((math.cos(a) * (r + s * ww / 2), -15 + math.sin(a) * (r + s * ww / 2), 0.13))
        ribbon('slad', B, A)
    # the two fields' soil
    for (cx, cy, rx, ry, rot, s) in ((41, -23, 21, 24, 0.0, 11), (-42.5, -30, 19.5, 18, 0.0, 12)):
        patch(lambda i: 'ziemia2' if i % 3 else 'ziemia', ragged(cx, cy, rx, ry, 16, s, 0.08, rot), 0.03, 2.0)


# ---------------------------------------------------------------- the tor: profiles round the oak, a ramp across its face
MX, MY, TOP = 4.0, 31.0, 14.0
A0, A1 = 214.0, 384.0        # the ramp: angles of its foot and its top (counter-clockwise from above)
NA = 46


def ramp_z(t):
    return TOP * min(1.0, t / 0.9)


def ramp_at(t):
    a = math.radians(lerp(A0, A1, t))
    r = lerp(20.5, 11.0, t)
    return MX + r * 1.08 * math.cos(a), MY + r * math.sin(a), ramp_z(t)


def tor():
    global G
    G = 'skala_dab'
    rr = random.Random(41)
    prof = []
    kinds = []
    for i in range(NA):
        ad = A0 - 6 + 360.0 * i / NA
        t = (ad - A0) / (A1 - A0)
        wob = 0.9 * math.sin(math.radians(ad * 3 + 20)) + 0.7 * math.sin(math.radians(ad * 7))
        j = lambda k: rr.uniform(-k, k)  # noqa: E731
        if -0.02 <= t <= 1.0:
            t = max(0.0, t)
            rc, hr = lerp(20.5, 11.0, t), ramp_z(t)
            p = [(3.5, TOP + 0.5), (max(5.0, rc - 4.6), TOP + 0.2), (rc - 3.7 + j(0.3), lerp(hr, TOP, 0.62)), (rc - 2.9, hr + 0.05), (rc + 2.7, hr - 0.05),
                 (rc + 3.3 + j(0.4) + 0.4 * wob, hr * 0.5), (rc + 4.4 + j(0.4) + 0.5 * wob, -0.6)]
            kinds.append('ramp')
        else:
            p = [(3.5, TOP + 0.5), (10.5 + 0.4 * wob, TOP + j(0.2)), (13.2 + 0.6 * wob, TOP - 0.7), (14.4 + 0.8 * wob + j(0.4), 7.6 + j(0.5)), (17.6 + wob + j(0.4), 6.9 + j(0.4)),
                 (18.8 + wob + j(0.4), 3.2 + j(0.6)), (20.4 + wob + j(0.4), -0.6)]
            kinds.append('tier')
        a = math.radians(ad)
        prof.append([Vector((MX + r * 1.08 * math.cos(a), MY + r * math.sin(a), z)) for r, z in p])
    for i in range(NA):
        k = (i + 1) % NA
        tri('darn', (MX, MY, TOP + 0.6), prof[i][0], prof[k][0])
        for q in range(6):
            a, b, c, d = prof[i][q], prof[i][q + 1], prof[k][q + 1], prof[k][q]
            for T3 in ((a, b, c), (a, c, d)):
                n = (T3[1] - T3[0]).cross(T3[2] - T3[0])
                if n.length < 1e-6:
                    continue
                n.normalize()
                if abs(n.z) > 0.72:
                    m = ('ziemia3' if (i + q) % 3 else 'ziemia') if kinds[i] == 'ramp' and q == 3 else ('darn2' if rr.random() < 0.4 else 'darn')
                else:
                    m = rr.choice(('skala', 'skala', 'skala2', 'skala3'))
                tri(m, *T3)
    # slabs and boulders leaning on the face
    for k in range(17):
        ad = A0 + 12 + k * 20.5 + rr.uniform(-5, 5)
        t = (ad - A0) / (A1 - A0)
        r = (lerp(20.5, 11.0, t) + 4.2) if t <= 1 else 19.4
        a = math.radians(ad)
        h = lerp(1.6, 6.5, t) if t <= 1 else 5.0
        s = rr.uniform(0.8, 1.2)
        rock(('skala2', 'skala', 'skala3')[k % 3], (MX + r * 1.08 * math.cos(a), MY + r * math.sin(a), h * 0.35), (2.5 * s, 2.0 * s, h * s), 420 + k, 11, 0.45)
    # kerb stones on the ramp's open side (gaps left)
    for k in range(9):
        t = 0.2 + k * 0.085
        if k in (3, 6):
            continue
        x, y, z = ramp_at(t)
        a = math.radians(lerp(A0, A1, t))
        rock('skala3' if k % 2 else 'skala2', (x + 2.9 * math.cos(a), y + 2.9 * math.sin(a), z + 0.3), (0.9, 0.8, rr.uniform(0.8, 1.5)), 460 + k, 8, 0.3)


def crag(x, y, r, h, seed, lean=(0, 0)):
    """A cliff stack: craggy faceted walls (as the tor's), broken by turfed ledges, a tilted top."""
    rr = random.Random(seed)
    n = 9
    ph = rr.uniform(0, 6.28)
    f = [rr.uniform(0.82, 1.16) for _ in range(n)]
    dip = (rr.uniform(-0.35, 0.35), rr.uniform(-0.35, 0.35))
    b = rr.uniform(0.4, 0.55)
    prof = [(1.12, -0.05), (1.02, b * 0.5), (0.97, b), (0.74, b + 0.03), (0.74, (b + 1) / 2 + 0.04), (0.6, 1.0)]
    if h > 24:
        prof = [(1.12, -0.03), (1.0, 0.17), (0.98, 0.34), (0.82, 0.365), (0.8, 0.53), (0.77, 0.7), (0.58, 0.72), (0.5, 1.0)]
    L = []
    for i, (q, zq) in enumerate(prof):
        ring = []
        for j in range(n):
            a = ph + 2 * math.pi * j / n
            k = r * q * f[j] * rr.uniform(0.9, 1.1)
            px, py = k * math.cos(a), k * math.sin(a)
            z = zq * h + ((px * dip[0] + py * dip[1]) if i == len(prof) - 1 else 0) + (rr.uniform(-0.05, 0.05) * h * 0.6 if 0 < i else 0)
            if i and prof[i - 1][1] + 0.05 > zq:       # a ledge: as level as its own edge
                z = L[-1][j].z + rr.uniform(0.0, 0.5)
            ring.append(Vector((x + px + lean[0] * zq, y + py + lean[1] * zq, z)))
        L.append(ring)
    c = sum(L[-1], Vector()) / n + Vector((0, 0, 0.5))
    turf = 'darn' if seed % 2 else 'darn2'

    def face(a, b_, c_):
        nn = (b_ - a).cross(c_ - a)
        if nn.length > 1e-6:
            tri(turf if nn.normalized().z > 0.7 else rr.choice(('skala', 'skala', 'skala2', 'skala3')), a, b_, c_)
    for i in range(len(L) - 1):
        for j in range(n):
            k = (j + 1) % n
            if (i + j) % 2:
                face(L[i][j], L[i][k], L[i + 1][k])
                face(L[i][j], L[i + 1][k], L[i + 1][j])
            else:
                face(L[i][j], L[i][k], L[i + 1][j])
                face(L[i][k], L[i + 1][k], L[i + 1][j])
    for j in range(n):
        tri(turf, L[-1][j], L[-1][(j + 1) % n], c)


CRAGS = [(-55.5, 41, 7.6, 25), (-46, 49.5, 8.8, 37), (-33.5, 52.5, 7.6, 26), (-21, 54.5, 6.4, 14), (24, 55, 6.0, 13), (34, 52.5, 7.8, 25), (45.5, 48, 9.2, 39),
         (54, 36.5, 9.0, 47), (56.5, 23, 6.8, 29), (58.5, 11.5, 4.8, 14), (-59, 29.5, 4.4, 13),
         (-60, -54, 3.4, 7), (59, -54.5, 3.8, 9)]


def crags():
    global G
    G = 'skalki'
    for k, (x, y, r, h) in enumerate(CRAGS):
        crag(x, y, r, h, 500 + k, (random.Random(k).uniform(-1.5, 1.5), random.Random(k + 90).uniform(-1, 1)))
    rr = random.Random(77)
    for k, (x, y) in enumerate(((-52, 34), (-44, 41), (30, 49), (41, 39), (50, 19), (-22, 48), (52, 9), (-61, 20), (18, 53), (-8, 52), (26, 14), (-15, 9.5))):
        rock('skala' if k % 2 else 'skala2', (x, y, 0.4), (rr.uniform(1.6, 2.8), rr.uniform(1.5, 2.3), rr.uniform(1.4, 2.8)), 540 + k, 10, 0.3)


# ---------------------------------------------------------------- the dead oak
OX, OY, OZ = MX, MY, TOP - 0.4
LIMBS = {
    'lewy': ([(-1.5, -0.3, 14), (-8, -2, 19.5), (-14.5, -4, 22), (-20, -2.5, 28), (-26, -5, 30.5)], [2.7, 2.1, 1.7, 1.2, 0.6]),
    'prawy': ([(1.8, -0.4, 16), (8, -3, 23), (13.5, -2, 30), (20, -5, 33.5), (25.5, -3, 40)], [2.7, 2.1, 1.7, 1.2, 0.55]),
    'gora_l': ([(-0.8, 0.2, 19), (-5, 2, 27), (-7.5, 0, 35), (-13, 1, 41), (-14, -1, 49)], [2.6, 2.0, 1.6, 1.1, 0.5]),
    'gora_p': ([(1.0, 0.3, 19), (4, 2, 28), (9, 3, 35), (8, 1, 43), (12.5, 2, 51)], [2.5, 1.9, 1.5, 1.05, 0.5]),
    'srodek': ([(0, -0.2, 18), (-1.2, -2, 28), (1.2, -1, 37), (-2, 0, 46), (0.5, 1, 56)], [2.9, 2.1, 1.6, 1.05, 0.4]),
    'tyl': ([(0.4, 1.5, 17), (2.5, 9, 25), (5, 14, 32), (3, 19, 38)], [2.2, 1.6, 1.1, 0.5]),
    'przod': ([(-0.3, -1.5, 16.5), (-3, -8, 23), (0.5, -13, 27), (-2.5, -17, 33)], [2.2, 1.6, 1.1, 0.5]),
}


def limb_at(name, t):
    P, rad = LIMBS[name]
    s = t * (len(P) - 1)
    i = min(int(s), len(P) - 2)
    f = s - i
    p = Vector(P[i]).lerp(Vector(P[i + 1]), f) + Vector((OX, OY, OZ))
    d = (Vector(P[i + 1]) - Vector(P[i])).normalized()
    return p, lerp(rad[i], rad[i + 1], f), d


def oak():
    global G
    O = Vector((OX, OY, OZ))
    G = 'dab_pien'
    fl = lambda a, i: 1 + (0.13 if i < 5 else 0.06) * math.cos(5 * a + i * 0.35) + 0.05 * math.cos(3 * a - i * 0.5)  # noqa: E731
    P = [O + Vector(p) for p in ((0, 0, -1.2), (0, 0, 1.2), (-0.5, 0.2, 4.5), (-0.7, 0.3, 8.5), (0.4, 0.2, 12.5), (0.3, 0, 16), (0, 0, 19.5))]
    tube(lambda i, j: ('kora2', 'kora', 'kora', 'kora3', 'kora')[(j + i // 2) % 5], P, [8.0, 6.3, 5.2, 4.8, 4.7, 4.9, 3.6], 15, wob=0.045, seed=5, flute=fl)
    # the hollow: a tall almond in the front, a thick lip of bark round it, dark inside
    c = O + Vector((-0.5, -5.3, 7.2))
    loop = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        loop.append(c + Vector((2.05 * math.sin(a) * (0.75 + 0.25 * math.cos(a) ** 2), 0.35 * abs(math.sin(a)) + 0.1 * math.cos(a), 4.2 * math.cos(a))))
    for i in range(12):
        tri('dziupla', c + Vector((0, 0.35, 0)), loop[(i + 1) % 12], loop[i])
        tube('kora2' if i % 3 else 'kora3', [loop[i], loop[(i + 1) % 12]], [0.72, 0.72], 5, wob=0.1, seed=i)
    # roots: over the tor's edge and down the rock
    rr = random.Random(8)
    for k, ad in enumerate((232, 262, 292, 322, 20, 62, 110, 150, 190)):
        a = math.radians(ad)
        t = (ad - A0) / (A1 - A0) if ad >= A0 else 2
        ca, sa = math.cos(a), math.sin(a)
        top = [(5.0, 1.6), (7.6, 0.55), (9.4, 0.35)]
        if t < 1:
            rc = lerp(20.5, 11.0, t)
            hr = ramp_z(t)
            # down the cliff over the ramp, ending in its corner
            run = [(5.0, 1.7), (max(6.6, rc - 5.2), 0.7), (rc - 3.9, 0.3), (rc - 3.1, (hr - TOP) * 0.55), (rc - 2.9, hr - TOP + 0.3)]
        else:
            run = top + [(12.8, -0.2), (14.6, -4.6), (15.4, -6.6), (17.6, -7.2)]
        w = [rr.uniform(-0.7, 0.7) for _ in run]
        pts = [Vector((OX + r * 1.05 * ca - sa * w[i], OY + r * sa + ca * w[i], TOP + z)) for i, (r, z) in enumerate(run)]
        n = len(pts)
        tube('kora2' if k % 2 else 'kora', pts, [lerp(1.9, 0.5, i / (n - 1)) for i in range(n)], 6, tip=False, wob=0.12, seed=60 + k)
    G = 'dab_konary'
    for k, (name, (P, rad)) in enumerate(LIMBS.items()):
        tube(lambda i, j: ('kora', 'kora2', 'kora', 'kora3')[(i + j) % 4], [O + Vector(p) for p in P], [q * (1.22 - 0.05 * i) for i, q in enumerate(rad)], 7, wob=0.1, seed=20 + k, tip=False)
    # a snapped limb: a stub with pale splinters
    s0, s1 = O + Vector((3.2, -1.2, 9.5)), O + Vector((8.4, -3.4, 12.2))
    tube('kora', [s0, (s0 + s1) / 2 + Vector((0, 0, 0.5)), s1], [2.0, 1.6, 1.45], 7, wob=0.08, seed=31)
    d = (s1 - s0).normalized()
    for k in range(6):
        a = k * 1.05
        o = Vector((0, math.cos(a), math.sin(a))) * 0.85
        limb('drzazga', s1 + o - d * 0.2, s1 + o * 0.9 + d * rr.uniform(0.8, 2.4), 0.5, 0, 4)
    # its broken half lies at the tor's foot, by the plaza's edge
    tube('kora', [(17.6, 6.5, 0.9), (22.5, 8.0, 1.5), (27, 11.5, 1.2), (31.5, 13.0, 2.6)], [1.5, 1.3, 1.0, 0.4], 7, wob=0.1, seed=33, cap0=True)
    for (a, b) in (((22.5, 8, 1.6), (24, 4, 4.6)), ((26, 10.5, 1.4), (24.6, 13.6, 4.0)), ((28.5, 12, 1.4), (32, 9.4, 3.4))):
        a, b = Vector(a), Vector(b)
        tube('kora2', [a, a.lerp(b, 0.5) + Vector((0.3, 0.2, 0.3)), b], [0.6, 0.4, 0.1], 4, seed=34)
    # boughs and twigs: crooked, bare, reaching up and out
    G = 'dab_galezie'
    rr = random.Random(12)

    def bough(p, d, L, r, lvl, seed):
        q = random.Random(seed)
        n = 3 if lvl == 0 else 2
        pts, cur, dd = [p], p.copy(), d.copy()
        for i in range(n):
            dd = (dd + Vector((q.uniform(-0.55, 0.55), q.uniform(-0.55, 0.55), q.uniform(-0.1, 0.55)))).normalized()
            cur = cur + dd * (L / n)
            pts.append(cur.copy())
        tube('kora2' if seed % 3 else 'kora', pts, [r * (1 - 0.75 * i / n) for i in range(n + 1)], 5 if lvl == 0 else 3, tip=True, seed=seed)
        if lvl == 0:
            for k in range(3):
                i = 1 + k % 3
                s = 1 if k % 2 else -1
                side = dd.cross(Vector((0, 0, 1))).normalized() * s
                nd = ((pts[i] - pts[i - 1]).normalized() * 0.5 + side * q.uniform(0.5, 1.0) + Vector((0, 0, q.uniform(0.1, 0.7)))).normalized()
                base = pts[i - 1].lerp(pts[i], 0.85)
                bough(base, nd, L * q.uniform(0.4, 0.62), r * 0.42, 1, seed * 7 + k)
    k = 0
    for name in LIMBS:
        for t in (0.42, 0.56, 0.7, 0.85, 1.0):
            p, r, d = limb_at(name, t)
            side = d.cross(Vector((0, 0, 1)))
            side = side.normalized() if side.length > 0.2 else Vector((1, 0, 0))
            s = 1 if k % 2 else -1
            nd = (d * (0.55 if t < 1 else 1.4) + side * s * rr.uniform(0.7, 1.1) * (1 if t < 1 else 0.3) + Vector((0, 0, rr.uniform(0.1, 0.6)))).normalized()
            bough(p, nd, rr.uniform(6.0, 9.5) * (1.12 - 0.35 * t), max(0.42, r * 0.5), 0, 700 + k)
            k += 1


# ---------------------------------------------------------------- nests and stolen trinkets
def goblet(c, s, rot, m='zloto'):
    M = mtx(c, rot)
    with_m = lambda r, z: [M @ Vector((r * s * math.cos(i * math.pi / 3), r * s * math.sin(i * math.pi / 3), z * s)) for i in range(6)]  # noqa: E731
    rings(m, [with_m(0.55, 0), with_m(0.13, 0.5), with_m(0.62, 1.35), with_m(0.66, 2.0), with_m(0.2, 1.5)], True, True)


def coin(c, r, rot, m='zloto'):
    cyl(m, c, r, 0.14, 7, None, rot)


def crown(c, s, rot, m='zloto'):
    M = mtx(c, rot)
    n = 8
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        h0, h1 = (1.5 if i % 2 else 0.8), (0.8 if i % 2 else 1.5)
        q = [(math.cos(a), math.sin(a), 0), (math.cos(b), math.sin(b), 0), (1.12 * math.cos(b), 1.12 * math.sin(b), h1), (1.12 * math.cos(a), 1.12 * math.sin(a), h0)]
        quadf(m, *[M @ (Vector(p) * s) for p in q])
        quadf(m, *[M @ (Vector((p[0] * 0.93, p[1] * 0.93, p[2])) * s) for p in reversed(q)])
    for i in (0, 4):
        a = 2 * math.pi * (i + 0.5) / n
        blob('klejnot2', M @ (Vector((1.08 * math.cos(a), 1.08 * math.sin(a), 0.5)) * s), (0.2 * s,) * 3, i, 6)


def mirror(c, s, rot):
    M = mtx(c, rot)
    with_ = lambda r, z: [M @ Vector((r * s * math.cos(i * math.pi / 4), r * 1.15 * s * math.sin(i * math.pi / 4), z * s)) for i in range(8)]  # noqa: E731
    hull('zloto', with_(1.0, 0) + with_(1.0, 0.18))
    poly('srebro', with_(0.8, 0.2))
    limb('zloto', M @ Vector((0, -1.0 * s, 0.09 * s)), M @ Vector((0, -2.3 * s, 0.09 * s)), 0.16 * s, 0.2 * s, 4)


def spoon(c, s, rot):
    M = mtx(c, rot)
    limb('srebro', M @ Vector((0, 0, 0)), M @ Vector((0, 2.2 * s, 0.25 * s)), 0.09 * s, 0.09 * s, 3)
    blob('srebro', M @ Vector((0, 2.6 * s, 0.25 * s)), (0.36 * s, 0.55 * s, 0.12 * s), 3, 8, rot)


def egg(c, s, rot, seed):
    blob('jajo', c, (0.75 * s, 0.75 * s, 1.0 * s), seed, 14, rot)


def nest(c, r, seed, sticks=34, load=True):
    """A crows' nest: a bowl of criss-crossed sticks r wide, trinkets heaped over the rim."""
    global G
    rr = random.Random(seed)
    x, y, z = c
    G = 'gniazda'
    n = 9
    ring = lambda q, zz: [(x + q * r * math.cos(2 * math.pi * i / n), y + q * r * math.sin(2 * math.pi * i / n), z + zz * r) for i in range(n)]  # noqa: E731
    rings(lambda i, j: 'patyk3' if i != 1 else 'patyk', [ring(0.35, -0.28), ring(0.84, 0.05), ring(0.92, 0.36), ring(0.62, 0.22)], True, True)
    for k in range(sticks):
        a = 2 * math.pi * k / sticks + rr.uniform(-0.15, 0.15)
        lay = k % 3
        q = r * (0.8, 0.95, 0.93)[lay] * rr.uniform(0.94, 1.06)
        zz = z + r * (-0.02, 0.18, 0.38)[lay] + rr.uniform(-0.12, 0.12) * r
        L = r * rr.uniform(0.55, 0.95)
        tx, ty = -math.sin(a), math.cos(a)
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        out = rr.uniform(-0.1, 0.45)
        dv = Vector((tx + math.cos(a) * out, ty + math.sin(a) * out, rr.uniform(-0.28, 0.4))).normalized()
        P = Vector((px, py, zz))
        limb(('patyk', 'patyk2', 'patyk', 'patyk3')[k % 4], P - dv * L * 0.5, P + dv * L * 0.62, 0.17 * (r / 4) ** 0.5 + 0.03, 0.06, 3)
    if not load:
        return
    G = 'blyskotki'
    s = (r / 4.2) ** 0.5
    top = z + 0.3 * r
    cyl('zloto', (x, y, top - 0.25), r * 0.5, 0.7 * s, 8, r * 0.18, (0.06, 0, 0))
    a0 = rr.uniform(0, 6.28)
    items = ['goblet', 'crown', 'mirror', 'coin', 'spoon', 'gem', 'coin', 'silver']
    rr.shuffle(items)
    for k, it in enumerate(items[:5]):
        a = a0 + k * 1.256
        q = r * rr.uniform(0.45, 0.8)
        p = (x + q * math.cos(a), y + q * math.sin(a), top + 0.35 * s)
        if it == 'goblet':
            goblet(p, 0.95 * s, (rr.uniform(-0.7, 0.7), rr.uniform(-0.7, 0.7), a))
        elif it == 'silver':
            goblet(p, 0.85 * s, (0.4, -0.5, a), 'srebro')
        elif it == 'crown':
            crown(p, 1.0 * s, (rr.uniform(-0.5, 0.5), 0.5, a))
        elif it == 'mirror':
            mirror((p[0], p[1], p[2] + 0.5 * s), 0.85 * s, (1.1, 0.2, a + 1.57))
        elif it == 'spoon':
            spoon(p, 1.0 * s, (0.6, 0, a - 1.57))
        elif it == 'gem':
            blob('klejnot', (p[0], p[1], p[2] + 0.1), (0.5 * s, 0.5 * s, 0.65 * s), k, 7)
        else:
            coin(p, 0.62 * s, (rr.uniform(0.2, 1.3), rr.uniform(-0.6, 0.6), a))


NESTS = [('lewy', 0.74, 4.5), ('prawy', 0.5, 4.9), ('gora_l', 0.52, 4.5), ('gora_p', 0.74, 4.0), ('srodek', 0.72, 3.6), ('tyl', 0.72, 3.6), ('przod', 0.68, 3.7)]


def nests():
    global G
    for k, (name, t, r) in enumerate(NESTS):
        p, rad, d = limb_at(name, t)
        nest((p.x, p.y, p.z + rad * 0.5 + 0.3 * r), r, 800 + k, int(6 + r * 3))
    # one blown down: on its side by the tor's foot, trinkets and pale eggs spilt towards the plaza
    nest((-21.0, 9.5, 1.7), 4.4, 880, 28, False)
    G = 'blyskotki'
    for k, (x, y, rz) in enumerate(((-17.2, 6.6, 0.3), (-18.8, 5.0, 1.6), (-15.6, 8.4, 2.2))):
        coin((x, y, 0.1), 0.6, (0.08 * k, 0.1, rz))
    goblet((-19.8, 6.2, 0.55), 1.0, (1.4, 0.1, 2.5))
    crown((-21.4, 9.2, 2.9), 1.3, (0.25, 0.2, 0))
    spoon((-23.6, 6.0, 0.2), 1.1, (0.0, 0, 0.8))
    G = 'gniazda'
    egg((-20.0, 10.9, 3.3), 0.95, (0.5, 0.3, 0), 1)
    egg((-22.8, 10.6, 3.2), 0.95, (-0.4, 0.5, 0), 2)
    egg((-18.0, 9.2, 0.7), 0.95, (1.4, 0.2, 0.6), 3)
    # the hoard in the oak's hollow
    G = 'blyskotki'
    hx, hy, hz = OX - 0.5, OY - 5.7, OZ + 3.7
    cyl('zloto', (hx, hy + 0.4, hz), 1.35, 1.1, 8, 0.4)
    goblet((hx + 0.5, hy - 0.1, hz + 0.6), 0.75, (0.3, 0.3, 0))
    coin((hx - 0.7, hy - 0.4, hz + 0.5), 0.5, (1.0, 0.2, 0))
    blob('klejnot', (hx - 0.2, hy - 0.4, hz + 0.95), (0.4, 0.4, 0.5), 9, 7)
    for k in range(5):
        coin((hx + rr_(k) * 2.4, hy - 1.4 - 0.5 * k, TOP + 0.75 - 0.05 * k), 0.5, (0.1 * k, 0.12, k))


def rr_(k):
    return random.Random(k * 31 + 5).uniform(-1, 1)


# ---------------------------------------------------------------- the stump of the mill-tower
TX, TY = -42.0, 15.0
NS = 12
FLOOR = 17.0


def t_r(z):
    return lerp(9.2, 7.4, z / 27.0)


def ledge_at(t):
    """t 0..1: the ledge, clockwise from the front, one whole turn up to the breach."""
    a = math.radians(255 - 360 * t)
    r = t_r(FLOOR * t) + 2.0
    return TX + r * math.cos(a), TY + r * math.sin(a), FLOOR * t, a


def tower():
    global G
    G = 'wieza_mur'
    rr = random.Random(21)
    tops = [25.5, 27, 26, 27.5, 24, 20.5, 23, 19.5, 17.0, 18.8, 22.5, 24.5]     # by side; 8 = the breach, 11 = the door's side
    lv = [-0.8, 3, 6, 9, 12, 14.6, 17, 20, 23, 28]
    pt = lambda i, z, inn=0.0: (TX + (t_r(z) - inn) * math.cos(math.radians(30 * i)), TY + (t_r(z) - inn) * math.sin(math.radians(30 * i)), z)  # noqa: E731
    mats = ('mur', 'mur2', 'mur3', 'mur', 'mur2')
    for i in range(NS):
        zt = tops[i]
        zp, zn = min(zt, tops[i - 1]), min(zt, tops[(i + 1) % NS])
        for a, b in zip(lv, lv[1:]):
            if a >= zt:
                break
            if i == 11 and b <= 9:
                continue
            b = min(b, zt)
            quadf(rr.choice(mats), pt(i, a), pt(i + 1, a), pt(i + 1, b), pt(i, b))
        lo = 9 if i == 11 else -0.8
        for a, b in ((lo, FLOOR), (FLOOR, zt)):
            if b > a:
                quadf('mur2' if a < 5 else 'mur3', pt(i + 1, a, 1.5), pt(i, a, 1.5), pt(i, b, 1.5), pt(i + 1, b, 1.5))
        quadf('mur3', pt(i, zt), pt(i + 1, zt), pt(i + 1, zt, 1.5), pt(i, zt, 1.5))
        for e, zz in ((i, zp), (i + 1, zn)):         # the steps between two sides' tops
            if zz < zt:
                q = [pt(e, zz), pt(e, zt), pt(e, zt, 1.5), pt(e, zz, 1.5)]
                quadf('mur', *(q if e == i else reversed(q)))
        # loose stones along the broken rim
        for q in range(2):
            am = math.radians(30 * i + 8 + q * 15 + rr.uniform(-3, 3))
            r = t_r(zt) - 0.75
            if i == 8:
                continue
            box(rr.choice(mats), (TX + r * math.cos(am), TY + r * math.sin(am), zt + 0.35), (1.7, rr.uniform(1.4, 1.9), rr.uniform(0.7, 1.5)), (0, 0, am + rr.uniform(-0.2, 0.2)))
    # stones standing proud of the wall
    for k in range(34):
        i = rr.randrange(NS)
        z = rr.uniform(1, tops[i] - 1.5)
        am = 30 * i + rr.uniform(6, 24)
        t = ((255 - am) % 360) / 360
        if i == 11 and z < 11 or abs(z - FLOOR * t) < 1.6 or abs(z - 1 - FLOOR * t) < 1.6:
            continue
        am = math.radians(am)
        r = t_r(z) - 0.38
        box(rr.choice(mats), (TX + r * math.cos(am), TY + r * math.sin(am), z), (0.9, rr.uniform(1.4, 2.4), rr.uniform(0.8, 1.2)), (0, 0, am))
    # the doorway: jambs and a lintel
    for e in (330, 360):
        am = math.radians(e + (3.5 if e == 330 else -3.5))
        for q in range(4):
            box('mur3' if q % 2 else 'mur', (TX + 8.5 * math.cos(am), TY + 8.5 * math.sin(am), 1 + q * 2.1), (2.0, 1.2, 2.0), (0, 0, am + (0.06 if q % 2 else -0.05)))
    am = math.radians(345)
    box('mur3', (TX + 8.1 * math.cos(am), TY + 8.1 * math.sin(am), 9.1), (2.1, 6.0, 1.5), (0.04, 0, am))
    poly('ziemia2', [pt(i, 0.12, 1.5) for i in range(NS)])
    # the ledge: worn slabs on corbels
    G = 'wieza_polka'
    n = 34
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        a0, a1 = math.radians(255 - 360 * t0 + 0.6), math.radians(255 - 360 * t1 - 0.6)
        z = FLOOR * (k + 1) / n
        r0, r1 = t_r(z) - 0.4, t_r(z) + 3.9 + rr.uniform(-0.3, 0.3)
        th = 0.7 if k > 2 else z + 0.6
        pts = [(TX + r * math.cos(a), TY + r * math.sin(a), zz) for r in (r0, r1) for a in (a0, a1) for zz in (z - th, z)]
        hull(('mur3', 'mur', 'mur3', 'mur2')[k % 4], pts)
        if k > 3 and k % 2 == 0:
            am = (a0 + a1) / 2
            hull('mur2', [(TX + r * math.cos(am + s * 0.05), TY + r * math.sin(am + s * 0.05), zz) for s in (-1, 1) for r, zz in ((r0, z - 0.7), (r1 - 0.8, z - 0.7), (r0, z - 2.9), (r0 + 0.6, z - 2.9))])
    # inside: the upper floor (half of it left), the stub of the great shaft; the broken cone of the roof
    G = 'wieza_dach'
    for k in range(7):
        y = -5.6 + k * 1.75
        w = math.sqrt(max(0, 6.4 ** 2 - y * y))
        x1 = w if k < 5 else w * 0.3
        box('deska' if k % 2 else 'deska2', (TX + (x1 - w) / 2, TY + y, FLOOR - 0.2), (x1 + w, 1.66, 0.4), (0, 0, rr.uniform(-0.02, 0.02)))
    for y in (-3, 2.5):
        box('belka', (TX, TY + y, FLOOR - 0.75), (13.4, 0.8, 0.7))
    apex = Vector((TX - 0.6, TY + 1.4, 36.5))
    feet = []
    for i in range(NS + 1):
        a = math.radians(30 * i)
        z = 27.0
        feet.append(Vector((TX + 8.6 * math.cos(a), TY + 8.6 * math.sin(a), z)))
    for i in range(0, 6):
        rx = feet[i] + (apex - feet[i]) * (1.0 if i < 5 else 0.62)
        beam('belka', feet[i] + Vector((0, 0, -0.6)), rx, 0.55, 0.45)
    limb('belka', apex + Vector((0, 0, -1.6)), apex + Vector((-0.1, 0.1, 2.0)), 0.5, 0.12, 6)
    for i in (0, 1, 2, 3):
        cuts = {0: 0.42, 1: 0.95, 2: 0.95, 3: 0.72}[i]
        rows = 4
        for q in range(rows):
            f0, f1 = q / rows * cuts, (q + 1) / rows * cuts + 0.03
            A, B = feet[i], feet[i + 1]
            up = Vector((0, 0, 0.42))
            j = rr.uniform(-0.03, 0.03)
            p = [A.lerp(apex, f0) + up, B.lerp(apex, f0) + up, B.lerp(apex, f1 + j) + up * 0.6, A.lerp(apex, f1 - j) + up * 0.6]
            hull('gont' if (i + q) % 2 else 'gont2', [v for v in p] + [v - Vector((0, 0, 0.35)) for v in p])
    # wall plates that carry the rafters where the wall is lower
    for i in range(0, 5):
        beam('belka', feet[i] - Vector((0, 0, 0.6)), feet[i + 1] - Vector((0, 0, 0.6)), 0.6, 0.6)
    # a millstone leaning by the door, fallen stones, a watcher's lantern and bedroll inside the shade
    G = 'wieza_gruz'
    with place((TX + 13.8, TY - 9.4, 2.35), rz=-0.5, rx=1.25):
        cyl('mur3', (0, 0, -0.45), 2.7, 0.9, 14)
        cyl('dziupla', (0, 0, 0.42), 0.55, 0.06, 8)
    for k in range(13):
        a = math.radians(rr.uniform(190, 300))
        d = rr.uniform(13.5, 19)
        if k > 9:
            a = math.radians(rr.uniform(20, 70))
        s = rr.uniform(0.7, 1.6)
        x, y = TX + d * math.cos(a), TY + d * math.sin(a)
        if math.hypot(x - ledge_at(0)[0], y - ledge_at(0)[1]) < 6:
            continue
        box(rr.choice(mats), (x, y, s * 0.35), (s * 1.6, s * 1.2, s), (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3)))
    lantern((TX + 11.0, TY + 1.6, 0.0), 1.15)
    lantern((TX - 3.2, TY - 3.6, FLOOR + 0.05), 1.1)


def lantern(c, s=1.0):
    """A standing lantern: a plinth, four posts, a pointed cap, warm light."""
    x, y, z = c
    box('zelazo', (x, y, z + 0.1 * s), (1.0 * s, 1.0 * s, 0.2 * s))
    box('ogien', (x, y, z + 0.8 * s), (0.6 * s, 0.6 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('zelazo', (x + dx * 0.42 * s, y + dy * 0.42 * s, z + 0.8 * s), (0.12 * s, 0.12 * s, 1.3 * s))
    cyl('zelazo', (x, y, z + 1.4 * s), 0.8 * s, 0.7 * s, 4, 0.12 * s)
    LIGHTS.append((tuple(XF @ Vector((x, y, z + 2.6 * s))), 340 * s * s, (1.0, 0.64, 0.32)))


# ---------------------------------------------------------------- wheat
WHEAT = [   # broken strips: x0, y0, x1, y1, rows
    ('zboze_p', 25.5, -42, 27.5, -14, 2), ('zboze_p', 34, -45, 35, -31, 2), ('zboze_p', 35.5, -21, 36.5, -4, 2), ('zboze_p', 45, -44, 45.5, -29, 2), ('zboze_p', 47, -17, 47, -3, 2), ('zboze_p', 55.5, -40, 56, -12, 2),
    ('zboze_l', -26, -45, -27.5, -26, 2), ('zboze_l', -35, -46, -35.5, -35, 2), ('zboze_l', -36, -25, -36, -14, 2), ('zboze_l', -46, -46, -46.5, -33, 2), ('zboze_l', -55.5, -44, -56, -18, 2), ('zboze_l', -47, -20, -47, -10, 2)]


def tuft(x, y, h, seed, tilt=(0, 0)):
    """A clump of ripe wheat: a spiky sheaf of leaves opening upward, slender stalks with long ears nodding one way."""
    rr = random.Random(seed)
    n = 8
    ph = rr.uniform(0, 1)
    sway = Vector((tilt[0], tilt[1], 0)) * h * 0.35
    lo, hi = [], []
    for i in range(n):
        a = ph + 2 * math.pi * i / n
        lo.append(Vector((x + 0.95 * math.cos(a), y + 0.95 * math.sin(a), -0.2)))
        q, z = (rr.uniform(1.45, 1.9), h * rr.uniform(0.62, 0.86)) if i % 2 else (0.95, h * rr.uniform(0.22, 0.34))
        hi.append(Vector((x + q * math.cos(a), y + q * math.sin(a), z)) + sway * 0.7)
    c = Vector((x, y, h * 0.62)) + sway * 0.6
    m = ('zboze2', 'zboze', 'zboze2', 'zdzblo')[seed % 4]
    for i in range(n):
        j = (i + 1) % n
        quadf(m, lo[i], lo[j], hi[j], hi[i])
        tri('zboze', hi[i], hi[j], c)
    u, v = Vector((1, 0, 0)), Vector((0, 1, 0))
    for k in range(5):
        a = ph + 2 * math.pi * k / 5 + rr.uniform(-0.5, 0.5)
        q = rr.uniform(0.35, 1.2)
        o = Vector((math.cos(a), math.sin(a), 0))
        hh = h * rr.uniform(0.82, 1.1)
        b = Vector((x, y, h * 0.35)) + o * q * 0.7
        t1 = Vector((x, y, hh * 0.86)) + o * q * 1.25 + sway * 1.0
        t2 = Vector((x, y, hh * 1.12)) + o * q * 1.6 + sway * 1.8
        w = 0.25
        C = [t1 + u * w, t1 - u * w * 0.5 + v * w * 0.87, t1 - u * w * 0.5 - v * w * 0.87]
        for i in range(3):
            tri('zboze', b, C[(i + 1) % 3], C[i])
            tri('klos', C[i], C[(i + 1) % 3], t2)


def wheat():
    global G
    k = 0
    for (g, x0, y0, x1, y1, rows) in WHEAT:
        G = g
        L = math.hypot(x1 - x0, y1 - y0)
        n = int(L / 3.3) + 1
        rr = random.Random(int(x0 * 7))
        for i in range(n):
            t = i / max(1, n - 1)
            for q in range(rows):
                if rr.random() < 0.13:
                    continue
                x = lerp(x0, x1, t) + (q - (rows - 1) / 2) * 2.8 + rr.uniform(-0.45, 0.45)
                y = lerp(y0, y1, t) + rr.uniform(-0.5, 0.5) + (q % 2) * 1.2
                end = 1 - 0.28 * (abs(2 * t - 1) ** 6)
                tuft(x, y, rr.uniform(4.6, 6.4) * end, 1000 + k, (0.35 * math.sin(y * 0.18 + x), 0.25 * math.cos(x * 0.2)))
                k += 1
    # bare furrows and stubble between the strips
    G = 'bruzdy'
    for (x, y0, y1) in ((30.6, -42, -8), (40.2, -44, -27), (41, -16, -3), (51, -42, -8), (-31, -46, -20), (-41, -44, -28), (-51, -44, -14)):
        rr = random.Random(int(x * 3))
        y = y0
        while y < y1 - 3:
            L = min(y1 - y, rr.uniform(6, 11))
            hull('ziemia2' if rr.random() < 0.6 else 'slad', [(x + dx + rr.uniform(-0.2, 0.2), y + dy, z) for dx, z in ((-1.5, -0.2), (1.5, -0.2)) for dy in (0, L)] + [(x + rr.uniform(-0.3, 0.3), y + 0.8, 0.55), (x + rr.uniform(-0.3, 0.3), y + L - 0.8, 0.5)])
            for q in range(2):
                yy = y + rr.uniform(1, L - 1)
                cyl('sloma', (x + rr.uniform(-1.4, 1.4), yy, 0.0), 0.22, rr.uniform(0.8, 1.5), 3, 0, (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), 0))
            y += L + rr.uniform(0.6, 2)


# ---------------------------------------------------------------- fences, the field gate
def fence(pts, seed, gone=(), down=()):
    """Posts with two rails; gone: spans without rails, down: spans whose rails have slid to the ground at one end."""
    rr = random.Random(seed)
    P = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, round(L / 7.0))
        for i in range(n):
            P.append((lerp(x0, x1, i / n), lerp(y0, y1, i / n)))
    P.append(pts[-1])
    tops = []
    for k, (x, y) in enumerate(P):
        tx, ty = rr.uniform(-0.9, 0.9), rr.uniform(-0.9, 0.9)
        h = rr.uniform(4.6, 5.6)
        limb('belka' if k % 3 else 'deska', (x, y, -0.5), (x + tx, y + ty, h), 0.48, 0.38, 5)
        tops.append((Vector((x, y, 0)), Vector((tx, ty, h))))
    for k in range(len(P) - 1):
        if k in gone:
            continue
        (a, ta), (b, tb) = tops[k], tops[k + 1]
        d = (b - a).normalized()
        for q, zz in enumerate((2.1, 4.1)):
            pa, pb = a + ta * (zz / ta.z), b + tb * (zz / tb.z)
            if k in down:
                if q == 1:
                    pb = b + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0.35))
                else:
                    pa = a + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0.3))
            pa, pb = pa - d * 0.7, pb + d * 0.7
            beam('deska' if (k + q) % 2 else 'deska2', pa + Vector((0, 0, rr.uniform(-0.2, 0.2))), pb + Vector((0, 0, rr.uniform(-0.2, 0.2))), 0.34, 0.8)


def fences():
    global G
    G = 'ploty'
    fence([(13, -49.5), (22, -51), (57, -50)], 1, gone=(3,), down=(1, 5))
    fence([(60, -46), (61.5, -20), (60, 4)], 2, gone=(4,), down=(2,))
    fence([(-13.5, -50), (-24, -52), (-55, -50.5)], 3, gone=(4,), down=(2,))
    fence([(-60.5, -45), (-62, -14)], 4, gone=(2,), down=(1,))
    fence([(22, 1.5), (34, 2.5), (45, 1.0)], 5, gone=(1,), down=(0,))
    # the gate: two field-stone piers with lanterns, one leaf thrown down beside the way
    G = 'brama'
    rr = random.Random(6)
    for sx in (-1, 1):
        x, y = sx * 10.2, -48.5
        z = -0.5
        for q in range(5):
            h = rr.uniform(1.5, 1.9)
            s = 4.0 - q * 0.22
            box(('mur', 'mur2', 'mur3')[(q + (sx > 0)) % 3], (x + rr.uniform(-0.12, 0.12), y + rr.uniform(-0.12, 0.12), z + h / 2), (s, s, h), (0, 0, rr.uniform(-0.1, 0.1)))
            z += h - 0.02
        box('mur3', (x, y, z + 0.35), (4.3, 4.3, 0.7), (0, 0, 0.05 * sx))
        lantern((x, y, z + 0.7), 1.35)
    with place((15.5, -57.5, 0.45), rz=0.35, ry=0.05):
        for q in range(4):
            box('deska' if q % 2 else 'deska2', (0, -2.4 + q * 1.6, 0), (9.0, 0.9, 0.35))
        for x in (-3.8, 3.8):
            box('belka', (x, 0, 0.3), (0.8, 6.0, 0.4))


# ---------------------------------------------------------------- the giant scarecrows
def scarecrow(c, rz, s, coat, seed, hat='kapelusz', lean=0.0, patch_m=('p_latka', 'p_latka2'), arms=((2.35, 3.5), (2.5, 3.2)), turn=0.0):
    """~9.6 studs at s = 1: a tattered coat over a straw body that stands on the ground, on a forked pole; shoulders slope, sleeves droop: a bell, no T."""
    rr = random.Random(seed)
    with place(c, rz=rz, ry=lean), scaled(s):
        # the forked pole behind it: a Y whose horns rise behind the head
        tube('belka', [(0, 0.75, -0.6), (0.1, 0.8, 3.5), (0, 0.75, 6.6)], [0.36, 0.3, 0.32], 6, seed=seed)
        tube('patyk2', [(0, 0.75, 6.4), (-1.15, 0.95, 7.9), (-1.75, 1.0, 10.1)], [0.3, 0.24, 0.07], 5, seed=seed + 1)
        tube('patyk2', [(0, 0.75, 6.4), (1.1, 0.95, 7.6), (2.0, 0.9, 9.1)], [0.3, 0.22, 0.07], 5, seed=seed + 2)
        for a_, b_ in (((-1.4, 0.97, 8.9), (-2.4, 0.9, 9.6)), ((1.5, 0.93, 8.3), (1.35, 1.0, 9.5))):
            limb('patyk2', a_, b_, 0.13, 0, 3)
        # coat: a wide bell with a torn hem
        n = 12
        prof = [(1.3, 2.05, 1.65), (2.9, 1.5, 1.2), (4.4, 1.05, 0.86), (5.7, 1.2, 0.85), (6.5, 0.95, 0.72), (7.05, 0.45, 0.42)]
        L = []
        for i, (z, rx, ry) in enumerate(prof):
            ring = []
            for j in range(n):
                a = 2 * math.pi * j / n
                k = 1 + (0.1 if j % 2 else -0.08) * (1 if i < 3 else 0.35)
                ring.append(Vector((rx * k * math.cos(a), ry * k * math.sin(a), z + ((rr.uniform(0.3, 1.5) if j % 2 else rr.uniform(-0.9, 0.0)) if i == 0 else 0))))
            L.append(ring)
        pm = {(1, 8): 0, (2, 10): 1, (0, 6): 1, (0, 9): 0, (3, 8): 1, (1, 11): 1, (1, 4): 0, (2, 7): 0}
        rings(lambda i, j: patch_m[pm[(i, j)]] if (i, j) in pm else coat, L, False, True)
        # straw spilling under the hem, at the neck
        n2 = 10
        st = [[(q * k * math.cos(2 * math.pi * j / n2), q * k * 0.84 * math.sin(2 * math.pi * j / n2), z + (dz if j % 2 else 0)) for j in range(n2) for k in ((1.0,) if j % 2 else (0.84,))] for q, z, dz in ((1.75, -0.25, 0), (1.15, 1.4, 0), (1.3, 3.1, 0))]
        rings(lambda i, j: 'sloma' if (i + j) % 3 else 'zdzblo', st, False, False)
        for j in range(6):
            a = 2 * math.pi * j / 6
            limb('sloma', (0.25 * math.cos(a), 0.22 * math.sin(a), 6.9), (0.95 * math.cos(a), 0.85 * math.sin(a), 6.65 + 0.35 * (j % 2)), 0.2, 0.03, 3)
        tube('p_szary', [(1.25 * math.cos(a) * 0.98, 0.98 * math.sin(a), 4.25) for a in [2 * math.pi * i / 8 for i in range(9)]], [0.13] * 9, 3, seed=1)
        # sleeves: from the sloping shoulders straight down beside the coat
        for sx, (ax, az) in zip((-1, 1), arms):
            az += 0.55
            P = [(sx * 0.75, 0, 6.55), (sx * 1.45, -0.1, 5.9), (sx * (ax - 0.25), -0.3, 4.8), (sx * ax, -0.55, az)]
            tube(lambda i, j: patch_m[0] if (i, j) == (1, 2) or (i, j) == (2, 5) else coat, P, [0.42, 0.5, 0.5, 0.78], 7, wob=0.08, seed=seed + 5 + sx, cap0=False)
            wr = Vector((sx * (ax + 0.05), -0.62, az - 0.75))
            limb('patyk2', (sx * ax, -0.5, az + 0.6), wr, 0.2, 0.16, 5)
            for q in range(3):       # twig fingers hanging loose
                e = wr + Vector((sx * (0.45 * (q - 0.8)), -0.25 * (q % 2) - 0.1, -rr.uniform(0.9, 1.5)))
                limb('patyk2', wr, e, 0.13, 0.02, 3)
            for q in range(4):
                a = q * 1.57 + 0.4
                limb('sloma', (sx * ax + 0.4 * math.cos(a), -0.55 + 0.4 * math.sin(a), az + 0.4), (sx * ax + 0.75 * math.cos(a), -0.6 + 0.7 * math.sin(a), az - 0.5), 0.17, 0.03, 3)
        # the head: a stuffed sack, held high, stitched mouth, button eyes, a crooked hat
        with place((0, -0.12, 8.0), rz=turn, rx=0.06):
            blob('worek', (0, 0, 0), (0.98, 0.92, 1.12), seed, 22)
            cyl('p_szary', (0, 0, -1.1), 0.5, 0.25, 7)
            for sx in (-1, 1):       # two torn holes for eyes, a drooping seam for a mouth
                hull('szew', [(sx * 0.38 + 0.21 * math.cos(q) * (1 + 0.15 * (q > 3)), -0.62 - dy, 0.14 + 0.25 * math.sin(q)) for q in (0.3, 1.5, 2.6, 3.7, 4.9) for dy in (0, 0.24)])
            tube('szew', [(-0.5, -0.72, -0.44), (-0.15, -0.86, -0.5), (0.2, -0.85, -0.47), (0.46, -0.72, -0.52)], [0.04] * 4, 3)
            for q in range(3):
                x = -0.36 + q * 0.36
                box('szew', (x, -0.84 + 0.2 * abs(x), -0.46), (0.05, 0.1, 0.3), (0.2, 0.12, 0))
            box('szew', (0.0, -0.1, 0.55), (0.05, 1.8, 0.05), (0.0, 0, 0))
            if hat == 'wezel':       # no hat: the sack's gathered end tied up, straw bursting out
                tube('worek', [(0, 0, 0.8), (0.05, 0.05, 1.25), (0.1, 0.15, 1.6), (0.3, 0.3, 2.3)], [0.72, 0.28, 0.3, 0.62], 8, seed=seed)
                cyl('p_szary', (0.05, 0.05, 1.18), 0.36, 0.24, 7)
                for q in range(7):
                    a = q * 0.9
                    limb('sloma', (0.3, 0.3, 2.0), (0.3 + 0.9 * math.cos(a), 0.3 + 0.9 * math.sin(a), 2.9 + 0.3 * (q % 2)), 0.2, 0.03, 3)
            else:
                with place((0, 0, 0.55), ry=0.14 + rr.uniform(-0.12, 0.12), rx=-0.1):
                    br = [(1.9 * k * math.cos(2 * math.pi * i / 10), 1.8 * k * math.sin(2 * math.pi * i / 10), dz) for i, (k, dz) in enumerate(((1.05, -0.25), (0.95, -0.05), (0.9, 0.12), (1.0, -0.08), (1.12, -0.3), (0.95, -0.2), (0.8, 0.05), (0.98, 0.16), (1.08, 0.0), (0.9, -0.2)))]
                    cc = [(0.92 * math.cos(2 * math.pi * i / 10), 0.92 * math.sin(2 * math.pi * i / 10), 0.12) for i in range(10)]
                    rings(hat, [[(p[0] * 0.5, p[1] * 0.5, 0.0) for p in br], br, cc], True, False)
                    crown_ = [[(r * math.cos(2 * math.pi * i / 10) + ox, r * math.sin(2 * math.pi * i / 10), z + (tl * math.cos(2 * math.pi * i / 10))) for i in range(10)] for r, z, ox, tl in ((0.93, 0.1, 0, 0), (0.9, 0.42, 0, 0), (0.86, 0.95, 0.06, 0.1), (0.62, 1.22, 0.12, 0.16), (0.3, 0.98, 0.14, 0.1))]
                    rings(lambda i, j: patch_m[0] if i == 0 else hat, crown_, False, True)


CROWS = []
SCARE = [((-17.5, -40.5, 0), 0.32, 2.0, 'p_granat', 'kapelusz', -0.05, ('p_latka', 'p_rdza')),
         ((18.0, -41.0, 0), -0.35, 1.75, 'p_rdza', 'kapelusz2', 0.06, ('p_latka2', 'p_mech')),
         ((41.0, -24.0, 0), -0.75, 2.6, 'p_mech', 'kapelusz', -0.04, ('p_latka', 'p_wino')),
         ((-41.2, -21.5, 0), 0.8, 2.15, 'p_wino', 'wezel', 0.07, ('p_latka2', 'p_latka')),
         ((36.0, 12.0, 0), -0.7, 1.75, 'p_szary', 'kapelusz', -0.07, ('p_latka', 'p_granat'))]


def scarecrows():
    global G
    for k, (c, rz, s, coat, hat, lean, pm) in enumerate(SCARE):
        G = 'strachy_' + ('brama', 'pole')[k > 1]
        scarecrow(c, rz, s, coat, 60 + k, hat, lean, pm, ((2.3 + 0.1 * (k % 2), 3.3), (2.45, 3.6 - 0.3 * (k % 3))), (0.12, -0.15, 0.1, -0.1, 0.15)[k])


# ---------------------------------------------------------------- the farm's left things
def pumpkin(x, y, r, seed, m='dynia', z=0.0, rot=(0, 0, 0)):
    n = 10 if r > 1.4 else 8
    M = mtx((x, y, z + r * 0.62), rot)
    prof = [(-0.62, 0.5), (-0.1, 1.0), (0.42, 0.85), (0.64, 0.3)]
    L = [[M @ Vector((r * q * (1.0 if j % 2 else 0.88) * math.cos(2 * math.pi * j / n), r * q * (1.0 if j % 2 else 0.88) * math.sin(2 * math.pi * j / n), r * zz)) for j in range(n)] for zz, q in prof]
    rings(lambda i, j: m, L, False, True)
    limb('lodyga', M @ Vector((0, 0, r * 0.55)), M @ Vector((r * 0.25, r * 0.1, r * 1.05)), r * 0.16, r * 0.1, 5)


def wheel(c, r, rot, broken=0):
    M = mtx(c, rot)
    n = 10
    for i in range(n - broken):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        hull('belka' if i % 2 else 'deska', [((r - dr) * math.cos(a), (r - dr) * math.sin(a), dz) for a in (a0, a1) for dr in (0, 0.45) for dz in (-0.25, 0.25)], M)
    cyl('zelazo', M @ Vector((0, 0, -0.4)), 0.5, 0.8, 7, None, rot)
    for i in range(7):
        a = 2 * math.pi * (i + 0.3) / 7
        if broken and i == 6:
            continue
        beam('deska2', M @ Vector((0.35 * math.cos(a), 0.35 * math.sin(a), 0)), M @ Vector(((r - 0.3) * math.cos(a), (r - 0.3) * math.sin(a), 0)), 0.2, 0.26)


def farm():
    global G
    # the tipped cart: on its side at the right field's edge, pumpkins rolled out
    G = 'woz'
    with place((27.5, -4.0, 0), rz=2.55):
        with place((0, 0, 2.6), rx=1.22):
            for q in range(4):
                box('deska' if q % 2 else 'deska2', (0, -2.1 + q * 1.4, 0), (9.6, 1.32, 0.35))
            for sy in (-1, 1):
                for q in range(2):
                    box('deska2' if q else 'deska', (rr_(q) * 0.1, sy * 2.85, 0.75 + q * 1.15), (9.8, 0.28, 1.05), (0, 0.02 * sy, 0))
                for x in (-4.2, 0, 4.2):
                    box('belka', (x, sy * 3.05, 1.2), (0.45, 0.3, 2.9))
            box('deska', (-4.8, 0, 1.2), (0.3, 5.6, 1.9))
            box('belka', (1.5, 0, -0.55), (0.7, 7.6, 0.7))
            wheel((1.5, 4.1, -0.55), 2.7, (1.57, 0, 0))
            limb('belka', (4.6, -1.5, -0.3), (11.5, -1.0, -0.6), 0.3, 0.2, 5)
            limb('belka', (4.6, 1.5, -0.3), (9.0, 1.4, -0.2), 0.3, 0.24, 5)
    wheel((21.0, -7.8, 0.3), 2.7, (0.06, 0.05, 0.4), 2)
    G = 'dynie'
    for k, (x, y, r) in enumerate(((22.4, -2.6, 1.5), (24.6, -8.2, 1.1), (23.2, -11.0, 1.8), (30.4, -9.0, 1.2), (32.6, -12.4, 2.3), (30.0, -16.6, 1.5), (40.6, -10.5, 1.6),
                                   (-30.2, -11.6, 1.9), (-31.2, -16.4, 1.4), (13.8, -44.2, 1.5), (-13.6, -44.6, 1.2), (12.4, -46.0, 0.9))):
        pumpkin(x, y, r, k, 'dynia' if k % 3 else 'dynia2', 0, (rr_(k) * 0.35, rr_(k + 9) * 0.3, k))
    for k, P in enumerate((((33.5, -11), (31, -10.6), (29.5, -12), (28.4, -15.4), (30.6, -17.4)), ((-30, -10), (-28.6, -12), (-29.2, -15), (-32.4, -17.6)))):
        tube('lodyga', [(x, y, 0.35) for x, y in P], [0.2] * len(P), 4, seed=k)
        for q, (x, y) in enumerate(P):
            tri('mech', (x, y, 0.5), (x + 1.3, y + 0.5, 0.95), (x + 0.4, y + 1.4, 0.7))
            tri('mech', (x, y, 0.5), (x + 0.4, y + 1.4, 0.7), (x - 0.7, y + 0.9, 0.9))
    # the half-buried plough, its share deep in the last furrow
    G = 'plug'
    with place((-24.5, -20.0, 0), rz=-0.55, rx=0.0, ry=0.16), scaled(1.35):
        tube('belka', [(-4.6, 0, 1.3), (-1.0, 0, 2.2), (2.2, 0, 1.5), (4.0, 0, 0.6)], [0.34, 0.4, 0.42, 0.36], 6, cap0=True, seed=2)
        for sy in (-1, 1):
            tube('deska', [(2.0, sy * 0.2, 1.4), (4.2, sy * 0.8, 2.9), (6.2, sy * 1.15, 4.3), (7.2, sy * 1.2, 4.35)], [0.28, 0.25, 0.22, 0.2], 5, seed=3)
        beam('deska2', (4.7, -0.95, 3.2), (4.7, 0.95, 3.2), 0.2, 0.24)
        hull('zelazo', [(0.2, 0, 1.9), (2.6, 0.1, 1.5), (-1.6, 0, -0.5), (2.2, 1.3, -0.4), (2.7, 0.9, 1.4), (0.2, 0.5, -0.4)])
        hull('zelazo', [(-2.2, -0.1, 2.1), (-1.8, -0.1, 2.1), (-2.7, 0.1, -0.3), (-2.0, 0.1, -0.3), (-2.2, 0.1, 2.1)])
        wheel((-4.4, 0.75, 0.7), 1.3, (1.57, 0, 0.1))
        hull('ziemia2', [(-3.4, -1.8, -0.4), (3.6, -1.6, -0.4), (3.4, 2.4, -0.4), (-2.8, 2.0, -0.4), (0.4, 0.4, 0.95), (1.9, 0.7, 0.75), (-1.4, 0.1, 0.5)])
    # sheaves, a sack and a rake by the tower
    G = 'snopy'
    for k, (x, y, s, rz) in enumerate(((-25.4, 2.4, 1.25, 0), (-22.6, 0.2, 1.05, 1), (52.5, 5.8, 1.3, 2), (49.6, 7.4, 1.1, 3))):
        n = 9
        rg = lambda r, z: [(x + r * s * math.cos(2 * math.pi * i / n + rz), y + r * s * math.sin(2 * math.pi * i / n + rz), z * s) for i in range(n)]  # noqa: E731
        rings(lambda i, j: 'patyk2' if i == 1 else ('zboze' if j % 2 else 'zboze2'), [rg(1.35, -0.1), rg(0.72, 2.1), rg(0.74, 2.5), rg(1.4, 4.2)], False, True)
        for i in range(n):
            a = 2 * math.pi * i / n
            limb('klos', (x + 1.0 * s * math.cos(a), y + 1.0 * s * math.sin(a), 3.9 * s), (x + 1.9 * s * math.cos(a), y + 1.9 * s * math.sin(a), 4.9 * s), 0.32 * s, 0.03, 3)


# ---------------------------------------------------------------- crows, feathers, old bones
def crow(c, rz, s=1.0, head=0.0, alert=False):
    """A perched crow: its feet at c (~2.4 studs long at s = 1), wings folded."""
    with place(c, rz=rz, rx=-0.12 if alert else 0.0), scaled(s):
        rg = lambda y, z, rx, rz_: [(rx * math.cos(2 * math.pi * i / 6), y, z - rz_ * math.sin(2 * math.pi * i / 6)) for i in range(6)]  # noqa: E731
        rings('pioro', [rg(-0.75, 1.42, 0.28, 0.3), rg(-0.45, 1.2, 0.5, 0.52), rg(0.15, 0.98, 0.52, 0.5), rg(0.9, 0.78, 0.26, 0.24)], False, True)
        for sx in (-1, 1):
            hull('pioro2', [(sx * 0.42, -0.5, 1.5), (sx * 0.58, -0.3, 1.0), (sx * 0.6, 0.4, 1.1), (sx * 0.5, 0.5, 0.72), (sx * 0.2, 1.65, 0.72), (sx * 0.3, 0.3, 1.45)])
            limb('dziob', (sx * 0.2, 0.05, 0.6), (sx * 0.22, -0.05, 0.02), 0.08, 0.07, 3)
            hull('dziob', [(sx * 0.22 + dx, y, z) for dx, y, z in ((-0.13, -0.38, 0.02), (0.13, -0.38, 0.02), (0, 0.22, 0.02), (0, -0.05, 0.14), (0, -0.05, -0.05))])
        hull('pioro', [(-0.2, 0.8, 0.8), (0.2, 0.8, 0.8), (-0.42, 2.15, 0.42), (0.42, 2.15, 0.42), (0, 2.2, 0.55), (0, 0.8, 0.95), (0, 2.1, 0.36)])
        with place((0, -0.85, 1.72), rz=head):
            blob('pioro', (0, 0, 0), (0.42, 0.47, 0.42), 4, 9)
            hull('dziob', [(-0.17, -0.35, 0.1), (0.17, -0.35, 0.1), (-0.13, -0.35, -0.14), (0.13, -0.35, -0.14), (0, -1.12, -0.12), (0, -0.7, 0.12)])
            for sx in (-1, 1):
                blob('oko', (sx * 0.33, -0.2, 0.1), (0.07, 0.09, 0.09), 1, 4)


def crows():
    global G
    G = 'wrony'
    for k, (name, t, rz, s) in enumerate((('lewy', 0.93, 0.5, 1.15), ('prawy', 0.74, -0.4, 1.2), ('gora_l', 0.78, 0.2, 1.1), ('przod', 0.42, 0.1, 1.25), ('gora_p', 0.55, -0.7, 1.1))):
        p, r, d = limb_at(name, t)
        crow((p.x, p.y, p.z + r * 0.93), rz, s, 0.4 * rr_(k), k % 2 == 0)
        CROWS.append((round(p.x, 1), round(p.y, 1), round(p.z + r, 1)))
    # by the roost they choose: the giant's shoulder, a gatepost scarecrow's hat, the tipped cart, the tower's rim, a crag
    allp, polys = [], []
    for g, ms in BM.items():
        if g in ('wrony', 'dab_galezie'):
            continue
        for b in ms.values():
            b.verts.index_update()
            k = len(allp)
            allp += [v.co.copy() for v in b.verts]
            polys += [[k + v.index for v in f.verts] for f in b.faces]
    bv = BVHTree.FromPolygons(allp, polys)
    a = math.radians(315)
    for (x, y, rz, s, h) in ((38.6, -21.6, -0.9, 1.3, 0.5), (18.2, -40.7, 0.5, 1.2, -0.4), (28.6, -4.6, 1.2, 1.25, 0.3), (TX + 6.6 * math.cos(a), TY + 6.6 * math.sin(a), 0.6, 1.3, 0.5)):
        z = bv.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)), 70)[0].z
        crow((x, y, z - 0.03), rz, s, h)
        CROWS.append((round(x, 1), round(y, 1), round(z, 1)))


def feather(x, y, z, L, a, seed):
    rr = random.Random(seed)
    M = mtx((x, y, z), (rr.uniform(-0.12, 0.12), rr.uniform(-0.12, 0.12), a))
    p = [M @ Vector(v) * 1.0 for v in ((0, -0.55 * L, 0), (0.17 * L, -0.1 * L, 0.05), (0.13 * L, 0.32 * L, 0.05), (0, 0.55 * L, 0.02), (-0.13 * L, 0.3 * L, 0.05), (-0.15 * L, -0.12 * L, 0.05))]
    m = M @ Vector((0, 0.05 * L, 0.12))
    for i in range(6):
        tri('pioro' if i % 2 else 'pioro2', m, p[i], p[(i + 1) % 6])


def bits():
    global G
    G = 'piora'
    rr = random.Random(15)
    n = 0
    while n < 30:
        a, d = rr.uniform(0, 6.28), rr.uniform(3, 23)
        x, y = d * math.cos(a) * 1.1, -14 + d * math.sin(a)
        if y > 9.5:
            continue
        feather(x, y, 0.2, rr.uniform(1.5, 2.6), rr.uniform(0, 6.28), n)
        n += 1
    for k, t in enumerate((0.15, 0.32, 0.5, 0.7, 0.9)):
        x, y, z = ramp_at(t)
        feather(x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), z + 0.3, 2.0, rr.uniform(0, 6), 70 + k)
    # old clean bones: a cow's ribs sunk in the turf, two skulls
    G = 'kosci'
    with place((-25.5, -7.0, 0), rz=0.5):
        tube('kosc2', [(-4.6, 0, 0.7), (-2, 0, 1.6), (1, 0, 1.7), (4, 0, 0.8)], [0.32, 0.42, 0.42, 0.26], 5, cap0=True)
        for k in range(6):
            x = -3.2 + k * 1.15
            for sy in (-1, 1):
                if (k, sy) in ((1, 1), (4, -1)):
                    continue
                w = 2.0 - 0.13 * abs(k - 2.5) ** 1.6
                tube('kosc', [(x, 0, 1.55), (x + 0.1, sy * w * 0.8, 2.35), (x + 0.2, sy * w * 1.1, 1.0), (x + 0.3, sy * w * 0.85, -0.2)], [0.2, 0.22, 0.18, 0.12], 4, seed=k)
    for (x, y, rz, s) in ((-30.6, -5.2, 2.2, 1.35), (24.2, 3.8, -0.6, 1.0)):
        with place((x, y, 0), rz=rz), scaled(s):
            hull('kosc', [(sx * a, b, z) for sx in (-1, 1) for a, b, z in ((0.7, 0.6, 0.1), (0.72, 0.4, 1.0), (0.66, -0.5, 1.0), (0.55, -0.5, 0.05), (0.3, -2.1, 0.05), (0.26, -2.0, 0.55))])
            for sx in (-1, 1):
                box('dziupla', (sx * 0.56, -0.4, 0.68), (0.28, 0.42, 0.38), (0, 0, sx * 0.25))
                tube('kosc2', [(sx * 0.6, 0.35, 0.9), (sx * 1.5, 0.45, 1.05), (sx * 1.9, 0.0, 1.8)], [0.24, 0.18, 0.04], 5, tip=True)
    # tall dry grass at the feet of things
    G = 'trawy'
    spots = [(-14, 6), (-9, 10.5), (12, 8.5), (16, 12), (19, 3.5), (-20, -6), (24, -46), (-22, -48), (-12.5, -53), (12.5, -53), (-32, 1), (-55, 6), (52, 3), (46, 17), (32, 22), (-29, 30), (-25, 38), (31, 34), (43, -48),
             (-44, -49), (59, -8), (-59, -30), (20, -18), (-20.5, -27), (-52, 28)]
    for k, (x, y) in enumerate(spots):
        for q in range(5):
            a = rr.uniform(0, 6.28)
            d = rr.uniform(0, 1.6)
            h = rr.uniform(1.6, 3.6)
            bx, by = x + d * math.cos(a), y + d * math.sin(a)
            tip = (bx + rr.uniform(-1, 1), by + rr.uniform(-1, 1), h)
            limb(('darn2', 'zdzblo', 'darn', 'sloma')[q % 4], (bx, by, -0.2), tip, 0.26, 0, 3)


# ---------------------------------------------------------------- render-only context
FIGS = [(2.0, -36.0, 0.1, 0.1), (-4.5, -9.0, 2.6, 0.1), None, None]


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    n = 0
    poly('c_traw', [(-1500, -900, -0.1), (1500, -900, -0.1), (1500, 1500, -0.1), (-1500, 1500, -0.1)])
    for k in range(60):
        a, d = rr.uniform(0, 6.28), rr.uniform(20, 230)
        cyl('c_traw2' if k % 2 else 'c_traw3', (math.cos(a) * d, math.sin(a) * d, -0.4), rr.uniform(8, 22), 0.33 + 0.0008 * k, 9, rr.uniform(6, 16))
    poly('c_road', [(-5, -62, -0.02), (-5, -112, -0.02), (5, -112, -0.02), (5, -62, -0.02)])
    poly('c_road', [(-400, -109, 0.02), (-400, -120, 0.02), (400, -120, 0.02), (400, -109, 0.02)])

    def pine(x, y, h):
        limb('c_pien', (x, y, -1), (x, y, h * 0.3), h * 0.03, h * 0.025, 5)
        for q in range(4):
            cyl(('c_las', 'c_las2', 'c_las3')[(q + int(x)) % 3], (x, y, h * (0.16 + 0.2 * q)), h * (0.24 - 0.045 * q), h * 0.3, 7, 0, (0, 0, q))
    while n < 95:
        a, d = rr.uniform(0, 6.28), rr.uniform(105, 330)
        x, y = math.cos(a) * d * 1.25, math.sin(a) * d
        if y < -62 and abs(x) < 95 or -130 < y < -100 or (0 < x < 130 and y < -60):
            continue
        pine(x, y, rr.uniform(22, 40))
        n += 1
    for k in range(9):
        x = -520 + k * 130
        cyl('c_traw2' if k % 2 else 'c_las3', (x, 470 + rr.uniform(-40, 60), -8), rr.uniform(120, 170), rr.uniform(26, 46), 11, 34)
    for k in range(20):
        x = -1800 + k * 185 + rr.uniform(-60, 60)
        y, r, h = 1450 + rr.uniform(-150, 150), rr.uniform(190, 300), rr.uniform(150, 330)
        rot = rr.uniform(0, 3)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 6, 0.0, (0, 0, rot))
        cyl('c_snow', (x, y - 1.5, h * 0.7 - 5), r * 0.302, h * 0.302, 6, 0.0, (0, 0, rot))
    x, y, z = ramp_at(0.62)
    FIGS[2] = (x, y, 0.4, z + 0.1)
    x, y, z, a = ledge_at(0.62)
    FIGS[3] = (x, y, 0.9, FLOOR * 0.63 + 0.1)
    for fx, fy, frz, fz in FIGS:
        with place((fx, fy, fz), rz=frz):
            boxr('c_man', -0.95, -0.05, -0.45, 0.45, 0, 2.0)
            boxr('c_man', 0.05, 0.95, -0.45, 0.45, 0, 2.0)
            boxr('c_man', -0.95, 0.95, -0.48, 0.48, 2.0, 3.9)
            for sx in (-1, 1):
                box('c_man', (sx * 1.35, 0, 2.95), (0.7, 0.8, 1.9))
            box('c_man2', (0, 0, 4.45), (1.0, 1.0, 1.05))


# ---------------------------------------------------------------- materials, objects, export, render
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
    if name in ALPHA:
        p.inputs['Alpha'].default_value = ALPHA[name]
        m.surface_render_method = 'BLENDED'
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
    name = ('krucze_' if g != 'ctx' else 'ctx_') + g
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
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp.color_ramp
    stops = [(0.0, '#B9826C'), (0.05, '#8A6C7C'), (0.16, '#525474'), (0.4, '#2B2F50'), (1.0, '#15182E')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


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
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '1.1'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.5
    sun.data.color = (1.0, 0.8, 0.66)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(54), 0, math.radians(-30)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.2
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((-66.0, -112.0, 52.0), (1.0, 4.0, 25.0), 30, 'PERSP'),       # (1) 3/4 from the south-west: the tower, the oak
        ((30.0, -118.0, 84.0), (0.0, 3.0, 17.0), 27, 'PERSP'),        # (2) game camera from above: the plaza, the strips
        ((10.0, -31.0, 5.6), (-7.0, 22.0, 24.0), 16, 'PERSP'),        # (3) on the plaza: the tor, the ramp, the tower
        ((3.0, -71.0, 5.5), (0.5, 10.0, 28.0), 19.5, 'PERSP'),          # (4) player eye on the way in, through the gate
        ((0.0, 0.0, 320.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (5) top-down (check only)
        ((-26.0, -38.0, 9.0), (-17.5, -40.5, 9.0), 20, 'PERSP'),      # (6) a scarecrow (check only)
        ((24.0, -60.0, 12.0), (41.0, -24.0, 10.0), 24, 'PERSP'),      # (7) the giant in the wheat (check only)
        ((70.0, 120.0, 55.0), (0.0, 0.0, 22.0), 25, 'PERSP'),         # (8) the back (check only)
        ((14.0, -2.0, 42.0), (-3.0, 28.0, 44.0), 24, 'PERSP'),        # (9) nests in the crown (check only)
        ((-14.0, -12.0, 13.0), (-42.0, 15.0, 15.0), 22, 'PERSP'),     # (10) the tower (check only)
        ((10.0, -14.0, 9.0), (27.0, -5.0, 2.0), 22, 'PERSP'),         # (11) the cart (check only)
        ((-12.0, -6.0, 8.0), (-24.0, -8.0, 1.0), 20, 'PERSP'),        # (12) the plough, bones, fallen nest (check only)
    ]
    only = [int(c) for c in arg('--shots', '1,2,3,4').split(',')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 230.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(OUT if i < 5 else '/tmp/kp', '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def check():
    """The walks: plaza flat and empty, the way out free, headroom on the ramp and on the tower's ledge."""
    allp, polys = [], []
    for g, ms in BM.items():
        if g in ('ziemia', 'piora'):
            continue
        for b in ms.values():
            b.verts.index_update()
            k = len(allp)
            allp += [v.co.copy() for v in b.verts]
            polys += [[k + v.index for v in f.verts] for f in b.faces]
    bv = BVHTree.FromPolygons(allp, polys)
    for name, f in (('RAMP', ramp_at), ('LEDGE', lambda t: ledge_at(t)[:3])):
        for i in range(1, 40):
            x, y, z = f(i / 40)
            for dx, dy in ((0, 0), (0.9, 0), (-0.9, 0), (0, 0.9), (0, -0.9)):
                dn = bv.ray_cast(Vector((x + dx, y + dy, z + 2.2)), Vector((0, 0, -1)), 60)
                up = bv.ray_cast(Vector((x + dx, y + dy, z + 2.2)), Vector((0, 0, 1)), 60)
                room = up[3] + 2.2 if up[0] is not None else 99
                gz = dn[0].z if dn[0] is not None else -9
                if room < 6.5 or abs(gz - z) > 1.0:
                    print('  ', name, round(i / 40, 2), 'ground - path', round(gz - z, 1), 'room', round(room, 1))
    px, py, pr = PLAZA
    hit = lambda i, j, zz: bv.ray_cast(Vector((i, j, zz)), Vector((0, 0, -1)), zz - 0.25)[0] is not None  # noqa: E731
    bad = [(i, j) for i in range(-17, 18) for j in range(-32, 3) if math.hypot(i - px, j - py) < pr and hit(i, j, 12)]
    print('PLAZA obstacles under 12:', len(bad), bad[:6])
    bad = [(i, j) for i in range(-7, 8) for j in range(-66, -10) if hit(i, j, 14)]
    print('WAY OUT |x| < 8 obstacles:', len(bad), bad[:6])
    print('NESTS', [(n, [round(c, 1) for c in limb_at(n, t)[0]]) for n, t, r in NESTS])
    print('CROWS', CROWS)
    print('RAMP', [tuple(round(c, 1) for c in ramp_at(t / 6)) for t in range(7)])
    print('LEDGE', [tuple(round(c, 1) for c in ledge_at(t / 6)[:3]) for t in range(7)])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground()
    tor()
    crags()
    oak()
    nests()
    tower()
    wheat()
    fences()
    scarecrows()
    farm()
    crows()
    bits()
    check()
    sc = bpy.context.scene
    model = bpy.data.collections.new('krucze_pole')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(OUT, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


if __name__ == '__main__':     # v02 (build_v02.py) takes its helpers, the oak, the tor and the tower from here
    main()
