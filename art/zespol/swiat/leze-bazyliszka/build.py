"""Leze Bazyliszka v01 (swiat.leze-bazyliszka): the Basilisk's Lair on the Ash Road, Spalone Pustkowia (lvl 61-69).

A horseshoe amphitheatre of black basalt columns (12-65 studs) round a flat ash floor. At the back the rock itself has
the shape of a colossal serpent's head with a crown of broken columns: its open jaw is the way into the lair, a dim
green glow deep in the throat and in the eye slits. The left arm of the amphitheatre is a walkable spiral of column
tops (0 -> 9 -> 18 studs, a lookout at its end), the right arm steps up in terraces. On the floor eleven petrified
figures: travellers frozen in flight, a knight behind a raised shield, a horse, hyenas; some toppled and broken like
old masonry (dry grey stone, no blood, nothing gruesome). A ring nest of crushed stone with mottled eggs, a great shed
skin draped over the columns, coiled drag marks in the ash, sulphur vents, ember cracks, dead thorn bushes.

Units: 1 Blender unit = 1 stud. Origin = the middle of the plaza at floor level. The way in comes from -Y (game +Z).
Blender Z up, the GLB is Y up. One object per element group (bazyl_<group>), each with its own material slots, object
origin = bottom centre; the 1-stud marker cube `world_basilisk_lair_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 100]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = arg('--out', HERE)
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_basilisk_lair_01'

PAL = {
    # basalt columns: three cool blacks, a rusty one by the embers, ash-dusted tops
    'bazalt': '#30333D', 'bazalt2': '#3D404B', 'bazalt3': '#262830', 'bazalt_r': '#4E3833',
    'szczyt': '#53545D', 'szczyt_p': '#787572', 'stopien': '#8A8580',
    # the serpent's head
    'glowa': '#47494A', 'glowa2': '#3A3D3F', 'glowa3': '#565A57', 'luska': '#5F655D', 'kiel': '#B8B09C', 'mrok': '#0A0D0B',
    'zielen': '#59C46A', 'zielen2': '#2E7A48',
    # ash floor
    'popiol': '#6C6867', 'popiol2': '#605C5C', 'popiol3': '#7A7573', 'slad': '#494648', 'wal': '#8A8580',
    # petrified figures (dry pale stone, clean broken faces)
    'posag': '#A3A29C', 'posag2': '#8D8D89', 'posag3': '#B6B4AC', 'zlom': '#CBC8BE',
    # nest, eggs, shed skin
    'gruz': '#6A655F', 'gruz2': '#857F77', 'gruz3': '#524E4B', 'jajo': '#A9AD86', 'jajo_c': '#5F6B4C', 'jajo_j': '#C9C8A4',
    'wylinka': '#B9BC98', 'wylinka2': '#9FA67E', 'wylinka3': '#D0CFB0',
    # sulphur, embers, thorns
    'siarka': '#B9AE3E', 'siarka2': '#8E9A3C', 'siarka3': '#D6CB62', 'zar': '#FF5A14', 'zar2': '#FF8A2A', 'zuzel': '#1C1819',
    'ciern': '#2E2623', 'ciern2': '#41352F',
}
EMIT = {'zar': 2.6, 'zar2': 2.2, 'zielen': 1.5, 'zielen2': 0.5}
ALPHA = {}
ROUGH = {'zielen': 0.4, 'jajo': 0.55, 'jajo_c': 0.55, 'jajo_j': 0.55, 'wylinka': 0.5, 'wylinka2': 0.5, 'wylinka3': 0.5}
METAL = {}
CTX = {'c_ash': '#5E5A5A', 'c_ash2': '#524F50', 'c_ash3': '#696462', 'c_road': '#7C7672', 'c_rock': '#35333A', 'c_rock2': '#413E46',
       'c_far': '#454159', 'c_far2': '#383650', 'c_volc': '#2C272B', 'c_lava': '#FF6A1F', 'c_smoke': '#3E3C48', 'c_smoke2': '#4A4754',
       'c_man': '#7E4636', 'c_man2': '#C8A88C', 'c_dead': '#2A2320', 'c_baz': '#59643F', 'c_baz2': '#3F4A30', 'c_baz3': '#8C8A5A', 'c_oko': '#FFC23A',
       'c_para': '#8A8A86'}
EMIT.update({'c_lava': 3.0, 'c_oko': 3.0})
ALPHA.update({'c_para': 0.13})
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


# ---------------------------------------------------------------- the basalt amphitheatre: a field of hexagonal columns
CX, CY = 0.0, 4.0            # centre of the horseshoe
HEX = 1.98                   # circumradius of one column
MOUTH = 11.5                 # half width of the passage into the lair


def polar(x, y):
    dx, dy = x - CX, y - CY
    return math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) % 360


def smooth(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * min(1.0, max(0.0, t))


def interp(tab, t):
    for (a, va), (b, vb) in zip(tab, tab[1:]):
        if t <= b:
            return lerp(va, vb, (t - a) / (b - a))
    return tab[-1][1]


# crest of the rampart by the angle seen from the centre (0 = right, 90 = back, 180 = left)
CREST = [(-60, 16), (-42, 28), (-30, 19), (-14, 31), (2, 43), (16, 33), (34, 45), (54, 62), (66, 57), (76, 38), (90, 34), (103, 42), (112, 62),
         (121, 72), (132, 60), (145, 41), (160, 54), (174, 40), (190, 34), (203, 41), (218, 24), (232, 32), (244, 16)]
WALK = []


def cell_h(x, y, rr, key):
    """Intervals [(z0, z1, kind)] of the column at (x, y); None = no column here. kind: step (walked), rock, roof."""
    r, a = polar(x, y)
    if a > 300:
        a -= 360
    if a < -60 or a > 244:
        return None
    inner = 38.0 + 1.6 * math.sin(math.radians(a * 5))
    outer = 61.0 + 2.2 * math.sin(math.radians(a * 4 + 40)) - (5.0 if a < -30 or a > 222 else 0)
    if r < inner or r > outer:
        return None
    # the lair: an open passage, further in a roof of hanging columns over it
    if abs(x) < MOUTH + 1.8 and y > 0:
        if abs(x) < MOUTH - 0.4 and y < 55.0:
            if y < 45:
                return None
            return [(17.5 + rr.uniform(-1.6, 1.6) + 0.12 * abs(x), interp(CREST, a) + rr.uniform(-2, 2), 'roof')]
        if y < 55 and y > 40:
            return [(-1.5, interp(CREST, a) * 0.95 + rr.uniform(-2, 2), 'rock')]
        if y <= 40:
            return [(-1.5, 10.5 + rr.uniform(-1.5, 1.5), 'rock')]
    # the left arm: a spiral of column tops, band A 0 -> 9 (217..150 deg), the landing, band B 9 -> 18 (128..190), the lookout
    if a > 104 and r < 52.6:
        if r < 45.4:
            if a > 219:
                return [(-1.5, 2.2 + rr.uniform(0, 2.6), 'rock')]
            h = 9.0 * min(1.0, max(0.0, (217 - a) / 66)) if a > 150 else 9.0
            return [(-1.5, max(0.5, h) + rr.uniform(-0.12, 0.12), 'step')]
        if a > 128:
            if a > 219:
                return [(-1.5, 14 + rr.uniform(-3, 3), 'rock')]
            h = 9.0 + 9.0 * min(1.0, (a - 128) / 62)
            return [(-1.5, h + rr.uniform(-0.12, 0.12), 'step')]
        return [(-1.5, 9.0 + rr.uniform(-0.12, 0.12), 'step')]
    # the right arm: broad terraces, each one or two short jumps over the last
    if a < 74 and r < 53:
        if a < -34:
            return [(-1.5, 3 + rr.uniform(-1.5, 3) + (r - 38) * 0.6, 'rock')]
        if r < 42.6:
            h = 3.4 if a < 52 else 6.0
        elif r < 47.6:
            h = 6.8 if a < 30 else 10.2
        else:
            h = 13.6 if a > 8 else 10.2
        k = noise2(x * 0.11 + 5, y * 0.11)
        if k > 0.62:
            h += 2.6
        return [(-1.5, h + rr.uniform(-0.15, 0.15), 'step')]
    # the rampart
    h = interp(CREST, a)
    c = noise2(x * 0.085 + 31, y * 0.085 + 7)
    c2 = noise2(x * 0.21 + 3, y * 0.21 + 17)
    t = (r - 52) / (outer - 52)
    h *= 0.74 + 0.5 * c
    h -= 5.5 * round(c2 * 3) / 3 * (1 if h > 25 else 0.4)
    if t > 0.72:                                   # the outer foot steps down like a scree of columns
        h *= lerp(0.92, 0.34, (t - 0.72) / 0.28) * rr.uniform(0.85, 1.12)
    elif t < 0.16:
        h *= rr.uniform(0.55, 0.95)
    return [(-1.5, max(3.5, h + rr.uniform(-1.6, 1.6)), 'rock')]


def noise2(x, y):
    def h(i, j):
        return random.Random((i * 73856093) ^ (j * 19349663) ^ 911).random()
    i, j = math.floor(x), math.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return lerp(lerp(h(i, j), h(i + 1, j), u), lerp(h(i, j + 1), h(i + 1, j + 1), u), v)


CELLS = {}
CORN = {}


def corner(x, y):
    """Shared corner of the honeycomb, pushed off its place so no two columns are alike."""
    k = (round(x * 20), round(y * 20))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if (k[0] + dx, k[1] + dy) in CORN:
                return CORN[(k[0] + dx, k[1] + dy)]
    rr = random.Random(k[0] * 7919 + k[1])
    CORN[k] = (x + rr.uniform(-0.42, 0.42), y + rr.uniform(-0.42, 0.42))
    return CORN[k]


NB = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]


def hexpos(q, s):
    return HEX * math.sqrt(3) * (q + s / 2), HEX * 1.5 * s


def columns():
    global G
    for q in range(-40, 41):
        for s in range(-26, 27):
            x, y = hexpos(q, s)
            rr = random.Random(q * 1009 + s * 9176 + 5)
            c = cell_h(x, y, rr, (q, s))
            if c:
                CELLS[(q, s)] = c
    for (q, s), iv in sorted(CELLS.items()):
        x, y = hexpos(q, s)
        rr = random.Random(q * 31 + s * 7717 + 9)
        r, a = polar(x, y)
        # corner k between neighbours k-1 and k: pointy-top hexagon, neighbour k at the angle 60 k
        P = [corner(x + HEX * math.cos(math.radians(60 * k - 30)), y + HEX * math.sin(math.radians(60 * k - 30))) for k in range(6)]
        tone = rr.choice(('bazalt', 'bazalt', 'bazalt2', 'bazalt3', 'bazalt2'))
        for z0, z1, kind in iv:
            if a > 300:
                a -= 360
            G = 'kolumny_l' if a > 140 and a < 300 else 'kolumny_p' if a < 45 else 'kolumny_tyl'
            if kind == 'step':
                G = 'tarasy'
            tilt = (0, 0) if kind == 'step' else (rr.uniform(-0.28, 0.28), rr.uniform(-0.28, 0.28))
            top = [z1 + (px - x) * tilt[0] + (py - y) * tilt[1] for px, py in P]
            mt = 'stopien' if kind == 'step' else 'szczyt_p' if rr.random() < 0.3 else 'szczyt'
            if kind == 'step' and rr.random() < 0.3:
                mt = 'szczyt_p'
            poly(mt, [(P[k][0], P[k][1], top[k]) for k in range(6)])
            if kind == 'roof':
                bz = [z0 + (px - x) * 0.3 + (py - y) * tilt[0] for px, py in P]
                poly('bazalt3', [(P[k][0], P[k][1], bz[k]) for k in reversed(range(6))])
            for k in range(6):
                nq = (q + NB[k][0], s + NB[k][1])
                lo = z0
                for n0, n1, nk in CELLS.get(nq, []):
                    if n0 <= z0 + 0.1:
                        lo = max(lo, n1 - 1.3)
                    elif kind != 'roof':            # a pillar beside the hanging roof: covered from n0 up
                        pass
                if kind == 'roof' and nq in CELLS and CELLS[nq][0][2] == 'roof':
                    lo = max(lo, CELLS[nq][0][1] - 1.3) if CELLS[nq][0][1] - 1.3 > z0 else z0
                hi0, hi1 = top[k], top[(k + 1) % 6]
                if lo > min(hi0, hi1):
                    lo = min(hi0, hi1) - 0.2 if max(hi0, hi1) > lo else None
                if lo is None:
                    # the roof's lower rim still shows under the neighbour's
                    continue
                A, B = P[k], P[(k + 1) % 6]
                if kind == 'roof':
                    b0, b1 = (bz[k], bz[(k + 1) % 6]) if lo == z0 else (lo, lo)
                else:
                    b0 = b1 = lo
                m = tone
                if kind != 'step' and hi0 - lo > 11:         # a cross joint: the upper part a shade off
                    zj = lo + (hi0 - lo) * rr.uniform(0.35, 0.7)
                    m2 = rr.choice(('bazalt', 'bazalt2', 'bazalt3'))
                    poly(m, [(A[0], A[1], b0), (B[0], B[1], b1), (B[0], B[1], zj), (A[0], A[1], zj)])
                    poly(m2, [(A[0], A[1], zj), (B[0], B[1], zj), (B[0], B[1], hi1), (A[0], A[1], hi0)])
                else:
                    poly(m, [(A[0], A[1], b0), (B[0], B[1], b1), (B[0], B[1], hi1), (A[0], A[1], hi0)])
                if kind == 'roof' and lo != z0:
                    n0 = CELLS[nq][0][0]
                    if n0 > z0 + 0.3:
                        poly(tone, [(A[0], A[1], b0 * 0 + bz[k]), (B[0], B[1], bz[(k + 1) % 6]), (B[0], B[1], n0 + 1), (A[0], A[1], n0 + 1)])
    # the walk up the left arm (centre line), checked at the end
    for a in range(212, 126, -6):
        h = 9.0 * min(1.0, max(0.0, (217 - a) / 66)) if a > 150 else 9.0
        WALK.append((CX + 42 * math.cos(math.radians(a)), CY + 42 * math.sin(math.radians(a)), h))
    for a in range(122, 216, 6):
        h = 9.0 + 9.0 * min(1.0, max(0.0, (a - 128) / 62))
        WALK.append((CX + 49 * math.cos(math.radians(a)), CY + 49 * math.sin(math.radians(a)), h))


def prism(c, h, rot, r=1.9, seed=0, m='bazalt2', top='szczyt'):
    """A loose basalt column (leaning, fallen or broken off)."""
    rr = random.Random(seed)
    M = mtx(c, rot)
    pts = []
    for k in range(6):
        a = math.radians(60 * k + 30)
        q = r * rr.uniform(0.86, 1.1)
        pts += [(q * math.cos(a), q * math.sin(a), 0), (q * math.cos(a), q * math.sin(a), h + rr.uniform(-0.6, 0.6) * min(1, h / 4))]
    hull(m, pts, M)


def gate():
    """Two leaning clusters of columns at the ends of the arms: the way in runs between them."""
    global G
    G = 'brama'
    spec = [(-24, -47, 27, 2.3, 0.0, 0.10), (-28, -45, 21, 2.3, 0.0, 0.05), (-26.4, -50.6, 17, 2.2, -0.06, 0.05), (-30.6, -49, 12, 2.2, 0, -0.06),
            (-21, -50, 11, 2.0, -0.05, 0.12), (-32.6, -44, 16, 2.3, 0, 0), (-20, -46.4, 15, 2.0, 0.04, 0.12), (-34.6, -47.6, 6, 2.1, 0, -0.1),
            (25, -46, 19, 2.3, 0, -0.10), (29, -44.4, 25, 2.3, 0, -0.04), (28, -49, 14, 2.2, -0.06, -0.05), (32.4, -47, 17, 2.2, 0, 0.05),
            (22, -49, 8, 2.0, -0.08, -0.12), (33.6, -42.6, 11, 2.2, 0, 0.0), (36, -46.6, 6.5, 2.1, 0, 0.1), (21.6, -45, 11, 1.9, 0.0, -0.13)]
    for i, (x, y, h, r, rx, ry) in enumerate(spec):
        prism((x, y, -1), h + 1, (rx, ry, i * 0.7), r, 300 + i, ('bazalt', 'bazalt2', 'bazalt3')[i % 3])
        # an ash-dusted cap so the broken tops read
        M = mtx((x, y, -1), (rx, ry, i * 0.7))
        hull('szczyt_p' if i % 2 else 'szczyt', [(r * 0.86 * math.cos(math.radians(60 * k + 30)), r * 0.86 * math.sin(math.radians(60 * k + 30)), h + 1 + dz)
                                                 for k in range(6) for dz in (-0.3, 0.35)], M)
    # fallen columns: off the way, some snapped in two
    G = 'zwaly'
    for i, (x, y, L, rz, dip) in enumerate(((-35, -31, 12, 2.4, 0.06), (-39.0, -24.5, 5, 1.2, 0.0), (34, -31, 11, 0.6, 0.08), (39, -23, 5, 1.8, 0.02),
                                            (19.5, -39.5, 6.5, 2.7, 0.05), (-44, -36, 9, 0.3, 0.1), (44, -36, 8, 1.0, 0.05),
                                            (-17.5, 31, 6, 1.9, 0.1), (31, 26, 7, 2.2, 0.12))):
        with place((x, y, 1.35), rz=rz):
            prism((-L / 2, 0, 0), L, (0, math.pi / 2 - dip, 0), 1.75, 340 + i, ('bazalt2', 'bazalt')[i % 2])
            prism((L / 2 + 1.0, 0.7, -0.1), 2.6, (0.2, math.pi / 2, 0.35), 1.6, 360 + i, 'bazalt2')
    rr = random.Random(17)
    for i in range(46):
        a = math.radians(rr.uniform(-48, 232))
        d = rr.uniform(34, 38.5)
        x, y = CX + d * math.cos(a), CY + d * math.sin(a)
        if (abs(x) < 15 and y > 0) or (-44 < x < -25 and -30 < y < -14):
            continue
        s = rr.uniform(0.5, 1.5)
        rock(rr.choice(('bazalt', 'bazalt2', 'gruz3')), (x, y, s * 0.25), (s, s * rr.uniform(0.7, 1.1), s * 0.7), 400 + i, 9, 0.4)


# ---------------------------------------------------------------- the serpent's head over the lair
def head():
    global G
    G = 'glowa_weza'
    rr = random.Random(71)
    # upper jaw and skull: sections from the neck in the cliff to the snout. (y, half width, roof z, brow z, lip z, palate z)
    S = [(47, 16.0, 36.0, 32.0, 16.0, 18.0), (42, 17.6, 38.0, 34.0, 15.0, 17.5), (36, 17.8, 37.0, 33.5, 13.5, 17.0), (31, 16.0, 33.5, 31.0, 12.8, 16.6),
         (26, 13.6, 28.6, 25.5, 12.9, 16.2), (21, 11.6, 25.2, 22.2, 13.2, 15.8), (17, 9.0, 22.6, 19.8, 13.8, 15.6), (14.6, 5.4, 19.8, 17.8, 14.4, 15.4)]
    rings = []
    for y, w, zr, zb, zl, zp in S:
        half = [(0.0, zr), (0.34 * w, zr - 0.5), (0.72 * w, zb + 0.6), (0.98 * w, lerp(zb, zl, 0.33)), (1.0 * w, lerp(zb, zl, 0.68)), (0.93 * w, zl),
                (0.72 * w, zl + 0.6), (0.42 * w, zp)]
        ring = [Vector((x, y, z)) for x, z in half] + [Vector((-x, y, z)) for x, z in reversed(half[1:])]
        for i, p in enumerate(ring):
            j = rr.uniform(-0.35, 0.35)
            ring[i] = p + Vector((j, rr.uniform(-0.5, 0.5), rr.uniform(-0.3, 0.3)))
        rings.append(ring)
    n = len(rings[0])
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            under = 5 <= j <= 9
            for t in ((rings[i][j], rings[i + 1][k], rings[i][k]), (rings[i][j], rings[i + 1][j], rings[i + 1][k])):
                m = 'glowa2' if under else rr.choice(('glowa', 'glowa', 'glowa3', 'glowa2'))
                tri(m, t[0], t[1], t[2])
    c = sum(rings[-1], Vector()) / n + Vector((0, -0.9, 0))
    for j in range(n):
        tri('glowa', rings[-1][(j + 1) % n], rings[-1][j], c)
    # the rostral shield over the snout and the lip scales along the upper jaw
    hull('glowa3', [(x, y, z) for x, y, z in ((-2.7, 13.2, 19.6), (2.7, 13.2, 19.6), (0, 14.6, 21.9), (-3.4, 14.0, 16.4), (3.4, 14.0, 16.4), (0, 12.3, 17.6), (0, 13.6, 14.7), (0, 16.5, 18.0))])
    for sx in (-1, 1):
        lip = [(5.2, 13.9, 15.6), (8.9, 16.6, 15.2), (11.6, 20.9, 14.7), (13.8, 26.0, 14.4), (16.2, 31.0, 14.4), (17.9, 36.2, 15.0)]
        for k, (a, b) in enumerate(zip(lip, lip[1:])):
            a, b = Vector((sx * a[0], a[1], a[2])), Vector((sx * b[0], b[1], b[2]))
            o = Vector((sx * 0.75, -0.35, 0))
            hull('glowa3' if k % 2 else 'luska', [a.lerp(b, t) + o * q + Vector((0, 0, z)) for t, q, z in ((0.04, 1, -0.9), (0.96, 1, -0.9), (0.08, 0.9, 1.0), (0.92, 0.9, 1.0), (0.5, 1.7, 0.1), (0.1, -1, -0.8), (0.9, -1, -0.8), (0.1, -1, 0.9), (0.9, -1, 0.9))])
    for sx in (-1, 1):
        # brow ridge, eye socket, eye slit
        hull('glowa3', [(sx * 9.0, 22.0, 26.4), (sx * 13.2, 21.4, 25.2), (sx * 17.6, 28.4, 30.4), (sx * 18.6, 33.0, 31.4), (sx * 13.0, 34.0, 36.0), (sx * 10.6, 26.0, 31.0),
                        (sx * 13.8, 22.0, 24.2), (sx * 18.2, 30.0, 28.6)])
        n_ = Vector((sx * 0.88, -0.47, 0.05)).normalized()         # the way the eye looks
        t_ = Vector((sx * 0.47, 0.88, 0.22)).normalized()
        u_ = n_.cross(t_) * (-1 if n_.cross(t_).z < 0 else 1)
        o_ = Vector((sx * 14.9, 24.6, 24.0))
        hull('mrok', [o_ + t_ * a_ + u_ * b_ + n_ * d_ for a_, b_ in ((-3.9, -0.9), (-1.6, 1.9), (2.0, 2.3), (4.0, 1.0), (1.8, -2.1), (-1.4, -2.0)) for d_ in (-2.6, 0.15)])
        hull('zielen', [o_ + t_ * a_ + u_ * b_ + n_ * d_ for a_, b_, d_ in ((-3.1, -0.6, 0.1), (-1.3, 1.3, 0.3), (1.5, 1.6, 0.3), (3.1, 0.7, 0.1), (1.4, -1.35, 0.3), (-1.2, -1.35, 0.3), (0, 0, 0.75))])
        hull('mrok', [o_ + t_ * a_ + u_ * b_ + n_ * d_ for a_, b_ in ((0.05, 1.75), (0.42, 0.1), (0.05, -1.55), (-0.32, 0.1)) for d_ in (0.0, 0.95)])
        # nostril
        hull('mrok', [(sx * 3.4, 14.7, 18.2), (sx * 5.0, 15.4, 18.6), (sx * 4.4, 15.2, 17.4), (sx * 4.2, 17.2, 18.0)])
        # fangs: two great ones and a row of small teeth (pale limestone, dry)
        for x, y, z, L, r, dy in ((8.7, 19.4, 14.4, 9.0, 1.25, 2.4), (11.4, 25.4, 13.6, 4.4, 0.8, 0.8), (13.4, 29.6, 13.4, 3.6, 0.75, 0.6), (14.6, 34.0, 13.8, 3.2, 0.7, 0.4)):
            a, b, d = Vector((sx * x, y, z + 0.8)), Vector((sx * (x + 0.1), y - 0.3, z - L * 0.45)), Vector((sx * (x - 0.3), y + dy * 0.55, z - L))
            limb('kiel', a, b, r, r * 0.72, 6)
            limb('kiel', b, d, r * 0.72, 0.0, 6)
        # the crown: spikes of basalt behind the brow, leaning back
        for k, (x, y, z, L, r) in enumerate(((3.2, 34.0, 34.0, 17.5, 1.9), (8.2, 35.0, 33.6, 14.0, 1.8), (13.0, 36.6, 31.6, 10.5, 1.7), (16.6, 38.6, 27.6, 8.0, 1.5))):
            limb('bazalt2' if k % 2 else 'glowa3', (sx * x, y, z), (sx * (x + 0.9 + k * 1.3), y + 3.5, z + L), r, 0.35, 6)
        # cheek plates down to the ground: the jaw's hinge
        for k, (y, x, zt) in enumerate(((41, 17.2, 17.5), (36, 17.0, 14.5), (31.4, 15.8, 11.0), (27, 14.4, 7.0), (23, 12.8, 4.0), (19.4, 11.4, 2.2))):
            hull(('glowa2', 'glowa', 'glowa3')[k % 3], [(sx * (x + dx), y + dy, z) for dx, dy, z in ((-3.2, -2.6, -1), (-3.2, 2.6, -1), (2.0, 2.6, -1), (2.0, -2.6, -1), (-2.4, -2.2, zt * 0.92),
                                                                                                (-2.2, 2.4, zt), (0.9, 2.2, zt * 0.84), (0.8, -2.0, zt * 0.72))])
        for k, (y, x, z, L) in enumerate(((31.0, 13.6, 10.0, 2.8), (26.6, 12.4, 6.2, 2.6), (22.6, 10.8, 3.4, 2.2), (19.0, 9.6, 1.6, 2.0))):
            limb('kiel', (sx * x, y, z - 0.6), (sx * (x - 0.5), y + 0.4, z + L), 0.62, 0.0, 5)
    # scale plates over the skull: rows of overlapping shields
    for row, (y, z, wd) in enumerate(((17.6, 22.6, 4), (21.0, 25.2, 5), (24.6, 27.8, 5), (28.6, 31.2, 5), (32.4, 34.2, 4))):
        for k in range(-(wd // 2), wd // 2 + 1):
            if wd % 2 == 0 and k == 0 and row == 0:
                continue
            x = k * (2.6 + row * 0.22)
            zz = z - 0.045 * x * x * (1.25 - row * 0.12) + 0.2
            M = mtx((x, y, zz), (-0.52, 0.09 * x * (1 if x else 0), 0))
            s = 1.25 + 0.12 * row
            hull('luska' if (row + k) % 2 else 'glowa3', [(px * s, py * s, pz) for px, py, pz in ((0, -1.7, 0.5), (-1.05, -0.5, 0.35), (1.05, -0.5, 0.35), (-0.9, 1.3, 0), (0.9, 1.3, 0), (0, 0, 0.75),
                                                                                                (0, -1.6, -0.4), (0, 1.3, -0.5))], M)
    # the throat: walls run into the dark, green crystals and a dim glow at the back
    G = 'gardziel'
    for x in (-1, 1):
        hull('bazalt3', [(x * 11.0, y, z) for y in (40, 56) for z in (-1, 19)] + [(x * 14, y, z) for y in (40, 56) for z in (-1, 19)])
    hull('mrok', [(x, y, z) for x in (-12, 12) for y in (52.6, 56.4) for z in (-1, 20)])
    for i, (x, y, z, s, rz) in enumerate(((-9.6, 44, 0, 1.0, 0.4), (-8.2, 50, 0, 1.5, 1.2), (8.8, 47.6, 0, 1.3, 2.2), (9.8, 41.8, 0, 0.8, 3.0), (6.6, 51.0, 0, 1.5, 0.8), (-4.4, 51.4, 0, 1.1, 2.0))):
        for k in range(3):
            a = rz + k * 2.1
            limb('zielen' if k == 0 else 'zielen2', (x + math.cos(a) * 0.5 * s, y + math.sin(a) * 0.5 * s, -0.3),
                 (x + math.cos(a) * 1.3 * s, y + math.sin(a) * 1.3 * s, (3.4 - k * 0.8) * s), 0.5 * s, 0.0, 5)
        rock('bazalt3', (x, y, 0.2), (1.5 * s, 1.3 * s, 0.8 * s), 500 + i, 9, 0.3)
    LIGHTS.append(((0, 47.5, 6), 2300, (0.36, 1.0, 0.48)))
    LIGHTS.append(((0, 40, 9), 900, (0.36, 1.0, 0.48)))


# ---------------------------------------------------------------- the ash floor, drag marks, embers, sulphur
PLAZA = (0.0, -12.0, 16.0)


def floor():
    global G
    G = 'dno'
    rr = random.Random(31)
    n = 34
    edge = [(41.0 * math.cos(2 * math.pi * j / n) * rr.uniform(0.98, 1.03), CY - 6 + 43.5 * math.sin(2 * math.pi * j / n) * rr.uniform(0.98, 1.03)) for j in range(n)]
    pts = [Vector(p) for p in edge]
    st = 5.6
    for i in range(-9, 10):
        for j in range(-10, 11):
            x, y = (i + 0.5 * (j % 2)) * st + rr.uniform(-1.5, 1.5), j * st * 0.87 + CY - 6 + rr.uniform(-1.5, 1.5)
            if (x / 38.5) ** 2 + ((y - CY + 6) / 41) ** 2 < 1:
                pts.append(Vector((x, y)))
    vs, _, fs, *_ = delaunay_2d_cdt(pts, [(j, (j + 1) % n) for j in range(n)], [], 1, 1e-4)

    def fm(p):
        k = noise2(p.x * 0.085 + 9, p.y * 0.085 + 4) + rr.uniform(-0.13, 0.13)
        return 'popiol3' if k > 0.62 else 'popiol2' if k < 0.36 else 'popiol'
    for f in fs:
        q = [Vector((vs[i].x, vs[i].y, 0.1)) for i in f]
        if (q[1] - q[0]).cross(q[2] - q[0]).z < 0:
            q.reverse()
        tri(fm((q[0] + q[1] + q[2]) / 3), *q)
    for j in range(n):
        a, b = edge[j], edge[(j + 1) % n]
        poly('popiol2', [(a[0] * 1.07, a[1] * 1.07, -0.8), (b[0] * 1.07, b[1] * 1.07, -0.8), (b[0], b[1], 0.1), (a[0], a[1], 0.1)])
    # the floor of the passage into the lair and of the way in (its edges ragged, thinning out into the ash plain)
    for y0, y1 in ((38, 44), (44, 50), (50, 56)):
        poly('popiol2' if y0 != 44 else 'popiol', [(-12, y0, 0.12), (12, y0, 0.12), (12, y1, 0.12), (-12, y1, 0.12)])
    rows = []
    for i, y in enumerate((-62, -58, -53.5, -49, -45, -41, -36.5)):
        z = (-0.1, 0.05, 0.13, 0.13, 0.13, 0.13, 0.13)[i]
        w = (7.5, 11.5, 13, 14.5, 16, 18, 15)[i]
        rows.append([Vector((x + (rr.uniform(-1.3, 1.3)), y + rr.uniform(-1.0, 1.0) * (0 if i == 0 else 1), z)) for x in (-w, -w * 0.36, w * 0.3, w)])
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(3):
            tri(fm((r0[j] + r0[j + 1] + r1[j]) / 3), r0[j], r0[j + 1], r1[j + 1])
            tri(fm((r0[j] + r1[j + 1] + r1[j]) / 3), r0[j], r1[j + 1], r1[j])
        for p, q, sx in ((r1[0], r0[0], -1), (r0[3], r1[3], 1)):          # sloping edges down into the terrain
            o = Vector((sx * 1.6, 0, -0.9))
            poly('popiol2', [p, p + o, q + o, q])
    G = 'zaspy'
    # drifts of ash against the walls
    for i, (x, y, L, W, h, rz) in enumerate(((-33, -34, 7, 3, 1.6, 0.6), (33, -26, 6, 2.6, 1.4, 1.9), (24.5, 27, 6, 2.6, 1.6, 2.3), (-27, 29, 7, 3, 1.8, 0.8), (37, -4, 6, 2.2, 1.3, 1.6),
                                             (-14, -55, 5, 2.2, 1.1, 0.2), (17, -56, 6, 2.4, 1.2, -0.2), (46, -46, 7, 4, 2.0, 0.9), (-46, -44, 8, 4, 2.2, 2.2))):
        cr = random.Random(610 + i)
        pts = [(L * math.cos(a) * cr.uniform(0.85, 1.1), W * math.sin(a) * cr.uniform(0.85, 1.1), -0.2) for a in [k * math.pi / 5 for k in range(10)]]
        pts += [(t * L, W * 0.2, h * (1 - 1.1 * t * t)) for t in (-0.55, -0.1, 0.35, 0.65)]
        hull('popiol3' if i % 2 else 'popiol', pts, mtx((x, y, 0), (0, 0, rz)))


def trail(pts, w, seed, taper=True):
    """A drag mark: a dark shallow groove with low pushed-up ash along both sides (all walkable)."""
    P = [Vector((x, y, 0)) for x, y in pts]
    n = len(P)
    rr = random.Random(seed)
    rows = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        nr = Vector((d.y, -d.x, 0))
        t = i / (n - 1)
        k = w * (min(1.0, 5 * t, 5 * (1 - t)) if taper else 1.0)
        k = max(0.15, k)
        rows.append((p, nr, k * rr.uniform(0.93, 1.07)))
    z = Vector((0, 0, 1))
    for a, b, m in ((-1.0, 1.0, 'slad'),):
        ribbon(m, [p + nr * a * k + z * 0.17 for p, nr, k in rows], [p + nr * b * k + z * 0.17 for p, nr, k in rows])
    for s in (-1, 1):
        inn = [p + nr * s * 0.95 * k + z * 0.16 for p, nr, k in rows]
        top = [p + nr * s * 1.18 * k + z * (0.17 + 0.42 * min(1, k / w)) for p, nr, k in rows]
        out = [p + nr * s * 1.6 * k + z * 0.08 for p, nr, k in rows]
        if s > 0:
            ribbon('popiol3', inn, top)
            ribbon('wal', top, out)
        else:
            ribbon('wal', top, inn)
            ribbon('popiol3', out, top)


def marks():
    global G
    G = 'slady'
    # out of the jaw, an S over the floor west of the plaza's middle, a coil by the nest, a last one towards the gate
    s = [(0.6 + 4.2 * math.sin(t * 1.05), 42 - t * 7.0) for t in [i * 0.5 for i in range(8)]]
    trail(s + [(-1.0, 13.0), (-6.5, 9.5), (-14, 8.6), (-20.5, 5.0), (-23.5, -2.0), (-22.0, -9.5), (-24.5, -17), (-29, -22.0)], 1.9, 1)
    coil = []
    for i in range(30):
        a = 0.6 + i * 0.42
        r = 1.9 + 0.225 * i
        coil.append((-18.2 + r * math.cos(a) * 1.08, 16.0 + 0 * r + r * math.sin(a) * 0.92))
    trail(coil, 1.0, 2)
    w = [(20.5 + 2.6 * math.sin(i * 0.95), 6 - i * 3.6) for i in range(13)]
    trail(w, 1.3, 3)


def crack(pts, w, seed, light=0):
    """An ember crack: slag lips and a glowing line."""
    rr = random.Random(seed)
    P = [Vector((x, y, 0)) for x, y in pts]
    n = len(P)
    rows = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        nr = Vector((d.y, -d.x, 0))
        k = w * (0.12 if i in (0, n - 1) else rr.uniform(0.7, 1.2))
        rows.append((p, nr, k))
    ribbon('zuzel', [p - nr * (k * 2.4 + 0.2) + Vector((0, 0, 0.18)) for p, nr, k in rows], [p + nr * (k * 2.4 + 0.2) + Vector((0, 0, 0.18)) for p, nr, k in rows])
    ribbon('zar', [p - nr * k + Vector((0, 0, 0.24)) for p, nr, k in rows], [p + nr * k + Vector((0, 0, 0.24)) for p, nr, k in rows])
    if light:
        q = P[n // 2]
        LIGHTS.append(((q.x, q.y, 1.6), light, (1.0, 0.42, 0.14)))


def embers():
    global G
    G = 'zar_szczeliny'
    crack([(35.4, 8), (31.5, 5.6), (30.4, 1.6), (27.0, -0.6), (26.4, -4.4)], 0.42, 1, 520)
    crack([(30.4, 1.6), (33.0, -2.2), (32.0, -6.0)], 0.3, 2)
    crack([(-35.6, 20.5), (-31.0, 19.0), (-29.4, 15.4), (-25.6, 14.6)], 0.4, 3, 420)
    crack([(-25.0, -33.4), (-27.0, -36.4), (-24.4, -39.4), (-25.6, -42.8)], 0.42, 4, 520)
    crack([(18.4, -34.2), (21.6, -36.0), (24.0, -40.4), (27.6, -41.6)], 0.42, 5, 520)
    crack([(13.4, 24.0), (16.4, 27.2), (20.8, 27.0), (23.0, 30.6)], 0.4, 6, 480)
    crack([(-12.6, 22.4), (-15.6, 26.6), (-20.4, 27.4), (-22.0, 31.4)], 0.36, 7, 420)
    # embers down in the joints of the wall: thin glowing seams between columns
    rr = random.Random(5)
    for i, a in enumerate((8, 24, 47, 61, 118, 137, 158, 176)):
        r = 38.6
        x, y = CX + r * math.cos(math.radians(a)), CY + r * math.sin(math.radians(a))
        if abs(x) < 17:
            continue
        crack([(x * 0.99, y - 1.6), (x * 0.955, y - 0.4), (x * 0.965, y + 1.6)], 0.3, 20 + i)


VENTS = []


def vent(x, y, s, seed):
    """A sulphur vent: a low crusted cone with a dark throat, yellow-green terraces of crust round it."""
    rr = random.Random(seed)
    VENTS.append((x, y, 1.7 * s))
    n = 9
    for k, (r, z, m) in enumerate(((4.3, 0.22, 'siarka2'), (3.1, 0.42, 'siarka'), (2.2, 0.7, 'siarka3'))):
        hull(m, [(x + r * s * math.cos(a) * q, y + r * s * math.sin(a) * q, zz) for a in [2 * math.pi * j / n + k for j in range(n)]
                 for q in [rr.uniform(0.75, 1.12)] for zz in (0.0, z * s if z > 0.3 else z)])
    hull('gruz', [(x + 1.7 * s * math.cos(a) * rr.uniform(0.9, 1.1), y + 1.7 * s * math.sin(a), 0.3) for a in [j * 0.9 for j in range(7)]] +
         [(x + 0.95 * s * math.cos(a), y + 0.95 * s * math.sin(a), s * rr.uniform(1.4, 1.8)) for a in [j * 0.9 + 0.4 for j in range(7)]])
    hull('siarka3', [(x + 1.12 * s * math.cos(a), y + 1.12 * s * math.sin(a), s * z) for a in [j * 0.9 + 0.2 for j in range(7)] for z in (1.35, 1.62)])
    cyl('mrok', (x, y, 1.5 * s), 0.68 * s, 0.28 * s, 7)
    for k in range(7):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(3.2, 5.6) * s
        q = rr.uniform(0.3, 0.75) * s
        rock(('siarka', 'siarka2', 'siarka3')[k % 3], (x + d * math.cos(a), y + d * math.sin(a), 0.15), (q, q * 0.8, q * 0.6), seed * 9 + k, 8, 0.3)


def sulphur():
    global G
    G = 'siarka'
    for i, (x, y, s) in enumerate(((30.6, 13.6, 1.25), (34.4, -13.0, 1.0), (-33.0, 8.6, 1.1), (-34.6, 13.4, 0.7), (-17.6, -42.6, 0.9), (26.4, -33.4, 0.8), (35.0, 8.6 + 9, 0.7))):
        vent(x, y, s, 700 + i)


def thorn(x, y, s, seed, z=0.0):
    """A dead thorn bush: arching bare canes with long spines."""
    rr = random.Random(seed)
    for k in range(6):
        a = 6.28 * k / 6 + rr.uniform(-0.4, 0.4)
        L = rr.uniform(2.2, 3.6) * s
        up = rr.uniform(1.6, 3.0) * s
        p0 = Vector((x, y, z - 0.2))
        p1 = p0 + Vector((math.cos(a) * L * 0.45, math.sin(a) * L * 0.45, up))
        p2 = p0 + Vector((math.cos(a) * L, math.sin(a) * L, up * 0.75))
        limb('ciern' if k % 2 else 'ciern2', p0, p1, 0.2 * s, 0.13 * s, 3)
        limb('ciern2' if k % 2 else 'ciern', p1, p2, 0.13 * s, 0.0, 3)
        q = p0.lerp(p1, 0.6)
        limb('ciern2', q, q + Vector((math.cos(a + 1.4) * 0.8 * s, math.sin(a + 1.4) * 0.8 * s, 0.5 * s)), 0.08 * s, 0.0, 3)


def thorns():
    global G
    G = 'ciernie'
    for i, (x, y, s) in enumerate(((-37, -30, 1.3), (-30.5, -41, 1.0), (37.0, -29.5, 1.2), (30.5, -38, 0.9), (36.4, 1.0, 1.0), (-35.6, 25, 1.2), (28.0, 24.0, 1.1), (-19.6, 33.0, 1.0),
                                   (-41, -52, 1.2), (43, -53, 1.3), (17.6, 32.6, 0.9), (-13.5, -58, 0.8))):
        thorn(x, y, s, 800 + i)
    for i, (a, r, z) in enumerate(((168, 53.0, 12), (205, 50.5, 18), (20, 45, 6.9), (62, 41, 6.0))):
        thorn(CX + r * math.cos(math.radians(a)), CY + r * math.sin(math.radians(a)), 0.8, 830 + i, z)


# ---------------------------------------------------------------- the nest and the shed skin
NEST = (22.0, 15.5)


def egg(c, h, rot, seed):
    """A mottled egg: a tapered ellipsoid, dark blotches where a few seeded points are near."""
    rr = random.Random(seed)
    M = mtx(c, rot)
    n, k = 11, 8
    r = h * 0.36
    spots = [(rr.uniform(0, 6.28), rr.uniform(-0.75, 0.95), rr.uniform(0.3, 0.55)) for _ in range(9)]
    rows = []
    for i in range(k + 1):
        t = -1 + 2 * i / k
        q = math.sqrt(max(0.0, 1 - t * t)) * (1 - 0.16 * t)
        rows.append([M @ Vector((r * q * math.cos(2 * math.pi * (j + 0.5 * (i % 2)) / n), r * q * math.sin(2 * math.pi * (j + 0.5 * (i % 2)) / n), h * 0.5 * (t + 1))) for j in range(n)])

    def mm(i, j):
        t = -1 + 2 * (i + 0.5) / k
        a = 2 * math.pi * (j + 0.5) / n
        for sa, st, sr in spots:
            d = math.hypot(math.cos(a) - math.cos(sa), math.sin(a) - math.sin(sa)) * math.sqrt(max(0.05, 1 - t * t))
            if d * d + (t - st) ** 2 < sr * sr:
                return 'jajo_c'
        return 'jajo_j' if rr.random() < 0.22 else 'jajo'
    for i in range(k):
        for j in range(n):
            a, b, c_, d = rows[i][j], rows[i][(j + 1) % n], rows[i + 1][(j + 1) % n], rows[i + 1][j]
            m_ = mm(i, j)
            tri(m_, a, b, c_)
            tri(m_, a, c_, d)


def nest():
    global G
    G = 'gniazdo'
    x0, y0 = NEST
    rr = random.Random(91)
    cyl('gruz3', (x0, y0, -0.1), 6.6, 0.7, 14, 6.0)
    # the ring: crushed stone packed in three layers, the biggest blocks outside, a dip towards the floor
    for lay, (r, z, s, cnt) in enumerate(((8.3, 0.5, 1.75, 17), (7.4, 1.7, 1.5, 15), (6.7, 2.7, 1.15, 13))):
        for i in range(cnt):
            a = 2 * math.pi * (i + 0.5 * lay) / cnt + rr.uniform(-0.08, 0.08)
            dip = 0.55 if abs((math.degrees(a) - 235 + 180) % 360 - 180) < 34 else 1.0
            if dip < 1 and lay == 2:
                continue
            q = s * rr.uniform(0.85, 1.2)
            m = rr.choice(('gruz', 'gruz2', 'gruz3', 'gruz', 'bazalt2')) if rr.random() < 0.86 else 'posag2'
            hull(m, [(px * q * rr.uniform(0.75, 1.05), py * q * rr.uniform(0.6, 0.95), pz * q * rr.uniform(0.6, 0.9)) for px in (-1, 1) for py in (-1, 1) for pz in (-1, 1)],
                 mtx((x0 + r * math.cos(a), y0 + r * math.sin(a), z * dip), (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), a + math.pi / 2)))
    for i in range(14):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(9.6, 11.8)
        q = rr.uniform(0.3, 0.8)
        rock(rr.choice(('gruz', 'gruz2', 'posag2')), (x0 + d * math.cos(a), y0 + d * math.sin(a), 0.2), (q, q * 0.8, q * 0.7), 900 + i, 8, 0.3)
    G = 'jaja'
    for i, (dx, dy, h, rx, ry) in enumerate(((0.2, 0.6, 6.4, 0.08, -0.05), (-3.3, 1.8, 5.4, -0.12, -0.25), (2.9, 2.9, 5.6, -0.2, 0.2), (3.2, -1.6, 5.0, 0.2, 0.28), (-1.8, -2.7, 4.8, 0.32, -0.1),
                                             (-0.6, 4.3, 4.8, -0.3, 0.0))):
        egg((x0 + dx, y0 + dy, 0.35), h, (rx, ry, i * 1.1), 950 + i)


def ground_top(x, y):
    """The highest column top under (x, y) (0.1 over the floor)."""
    s = y / (HEX * 1.5)
    q = x / (HEX * math.sqrt(3)) - s / 2
    best, bd = None, 9e9
    for qi in range(math.floor(q) - 1, math.floor(q) + 3):
        for si in range(math.floor(s) - 1, math.floor(s) + 3):
            px, py = hexpos(qi, si)
            d = (px - x) ** 2 + (py - y) ** 2
            if d < bd:
                bd, best = d, (qi, si)
    c = CELLS.get(best)
    return c[-1][1] if c else 0.1


def skin(path, w, seed, tail=0.2):
    """A shed skin: a flattened hollow tube with belly bands and a zigzag of darker scales down its back. `path` =
    [(x, y, z)]; it is laid just over what it lies on."""
    rr = random.Random(seed)
    # resample
    P = [Vector(p) for p in path]
    pts = [P[0]]
    for a, b in zip(P, P[1:]):
        k = max(1, round((b - a).length / 2.1))
        pts += [a.lerp(b, i / k) for i in range(1, k + 1)]
    n = len(pts)
    sm = pts[:]
    for _ in range(1):
        sm = [sm[0]] + [(sm[i - 1] + sm[i] * 2 + sm[i + 1]) / 4 for i in range(1, n - 1)] + [sm[-1]]
    pts = sm
    prof = [(-1.0, 0.0), (-0.8, 0.24), (-0.36, 0.3), (0.0, 0.42), (0.36, 0.3), (0.8, 0.24), (1.0, 0.0)]
    rows = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        side = Vector((d.y, -d.x, 0))
        if side.length < 0.2:
            side = rows[-1][1] if rows else Vector((1, 0, 0))
        side.normalize()
        up = side.cross(d).normalized()
        if up.z < 0 and abs(d.z) < 0.8:
            up = -up
        if rows and up.dot(rows[-1][2]) < 0:
            up = -up
        t = i / (n - 1)
        k = w * (tail + (1 - tail) * min(1.0, (1 - t) * 2.4)) * (1 + 0.07 * math.sin(i * 1.7))
        rows.append((p, side, up, k))
    L = [[p + s * a * k + u * b * k * (1.0 + 0.12 * (i % 2)) for a, b in prof] for i, (p, s, u, k) in enumerate(rows)]
    for i in range(n - 1):
        for j in range(len(prof) - 1):
            zig = (j in (2, 3)) and ((i + j) % 3 != 0)
            m = 'wylinka2' if zig else ('wylinka3' if j in (0, 5) else 'wylinka')
            q = [L[i][j], L[i][j + 1], L[i + 1][j + 1], L[i + 1][j]]
            nn = (q[1] - q[0]).cross(q[3] - q[0]).normalized() * 0.1
            if nn.dot(rows[i][2]) < 0:
                q.reverse()
                nn = -nn
            tri(m, q[0], q[1], q[2])
            tri(m, q[0], q[2], q[3])
            q = [p - nn for p in reversed(q)]       # the inside of the hollow skin
            tri('wylinka2', q[0], q[1], q[2])
            tri('wylinka2', q[0], q[2], q[3])
    return rows


def sheds():
    global G
    G = 'wylinka'

    def drape(pts, off=0.5, step=1.2):
        """Lay a plan path over the columns: along tops, straight down the faces."""
        out = []
        for a, b in zip(pts, pts[1:]):
            if len(a) > 2:          # a point given with its height: laid down a face, not over the tops
                out.append(a)
                continue
            k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
            for i in range(k):
                x, y = a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k
                z = max(ground_top(x + dx, y + dy) for dx, dy in ((0, 0), (0.8, 0), (-0.8, 0), (0, 0.8), (0, -0.8)))
                z += off
                if out and abs(z - out[-1][2]) > 2.4:
                    px, py, pz = out[-1]
                    out.append((px, py, z) if z > pz else (x, y, pz))
                out.append((x, y, z))
        return out

    def pol(a, r):
        return CX + r * math.cos(math.radians(a)), CY + r * math.sin(math.radians(a))
    # the great one: hung over the rampart right of the head, along the terraces, over their edges to the floor by the nest
    skin(drape([pol(60, 58.5), pol(58, 57), pol(56, 54.5), (*pol(55.4, 50.6), 50), (*pol(54.0, 50.2), 42), (*pol(50.0, 50.2), 35.5), (*pol(45.6, 50.2), 30.5), (*pol(43.6, 50.4), 24), (*pol(43.4, 50.2), 17.5), pol(42, 49.6), pol(38, 50), pol(30, 48.5), pol(22, 46), pol(14, 43.5), pol(7, 41), pol(3, 37.4), (33.4, 0.0), (29.5, -6.6), (26.4, -13.4), (28.4, -19.4), (32.4, -22.2)]), 3.3, 1)
    # a smaller old one over the left rampart
    skin(drape([pol(160, 58.5), pol(162, 57), pol(164, 54.5), (*pol(164.6, 50.8), 40), (*pol(167, 50.4), 33), (*pol(171.6, 50.4), 27.5), (*pol(174.6, 50.4), 21.5), pol(175, 49.4), pol(177, 47), pol(183, 44.5), pol(186, 40), pol(188, 36.6), (-33.4, -8.0)]), 2.3, 2)


# ---------------------------------------------------------------- the petrified figures
def T(m, pts, M=None):
    hull(m, pts, M)


def person(c, rz, J, s=1.12, cloak=None, hood=False, pack=False, robe=False, helm=False, skip=(), seed=0):
    """A figure of plain stone. J: joints in body space (x right, y back, z up; the figure faces -Y): hip, chest, head,
    kneeL, footL, kneeR, footR, elbL, handL, elbR, handR."""
    with place(c, rz=rz), scaled(s):
        V_ = {k: Vector(v) for k, v in J.items()}
        hip, ch, hd = V_['hip'], V_['chest'], V_['head']
        up = (ch - hip).normalized()
        sh = V_.get('sh', Vector((1, 0, 0))).normalized()
        fw = up.cross(sh).normalized()
        if 'torso' not in skip:
            hull('posag', [hip + sh * a * 0.62 + fw * b * 0.4 for a in (-1, 1) for b in (-1, 1)] + [hip + up * 0.7 + sh * a * 0.52 + fw * b * 0.36 for a in (-1, 1) for b in (-1, 1)]
                 + [ch + sh * a * 0.86 + fw * b * 0.42 for a in (-1, 1) for b in (-1, 1)] + [ch + up * 0.42 + sh * a * 0.5 + fw * b * 0.3 for a in (-1, 1) for b in (-1, 1)])
            hull('posag2', [hip + up * z + sh * a * 0.66 + fw * b * 0.45 for a in (-1, 1) for b in (-1, 1) for z in (0.28, 0.52)])
        if 'head' not in skip:
            limb('posag2', ch + up * 0.3, hd, 0.24, 0.22, 5)
            blob('posag3', hd + Vector((0, 0, 0.3)), (0.44, 0.5, 0.56), seed + 1, 12)
            f = V_.get('look', Vector((0, -1, 0))).normalized()
            hull('posag3', [hd + f * 0.46 + Vector((0, 0, 0.42)), hd + f * 0.68 + Vector((0, 0, 0.2)), hd + f * 0.44 + f.cross(Vector((0, 0, 1))) * 0.12 + Vector((0, 0, 0.14)),
                            hd + f * 0.44 - f.cross(Vector((0, 0, 1))) * 0.12 + Vector((0, 0, 0.14)), hd + f * 0.3 + Vector((0, 0, 0.25))])
            if hood:
                b_ = -f
                side = f.cross(Vector((0, 0, 1)))
                hull('posag2', [hd + side * a * 0.56 + f * 0.12 + Vector((0, 0, z)) for a in (-1, 1) for z in (-0.12, 0.62)] + [hd + f * 0.2 + Vector((0, 0, 0.98)), hd + b_ * 0.6 + Vector((0, 0, 0.7)),
                                                                                                     hd + b_ * 0.62 + Vector((0, 0, -0.1)), hd + b_ * 0.4 + side * 0.5 - Vector((0, 0, 0.3)), hd + b_ * 0.4 - side * 0.5 - Vector((0, 0, 0.3))])
            if helm:
                side = f.cross(Vector((0, 0, 1)))
                hull('posag2', [hd + side * a * 0.52 + f * b * 0.54 + Vector((0, 0, z)) for a in (-1, 1) for b in (-1, 1) for z in (0.34, 0.6)] + [hd + Vector((0, 0, 1.06)), hd + f * 0.3 + Vector((0, 0, 0.98)), hd - f * 0.3 + Vector((0, 0, 0.98))])
                hull('posag3', [hd + f * a + Vector((0, 0, z)) + side * q for a, z in ((0.5, 0.86), (0.0, 1.42), (-0.7, 1.05), (-0.6, 0.7), (0.1, 0.95)) for q in (-0.09, 0.09)])
        for S_, a in (('L', -1), ('R', 1)):
            if 'leg' + S_ not in skip:
                h0 = hip + sh * a * 0.34
                kn, ft = V_['knee' + S_], V_['foot' + S_]
                limb('posag', h0, kn, 0.4, 0.3, 6)
                limb('posag2', kn, ft + Vector((0, 0, 0.2)), 0.31, 0.24, 6)
                d = V_.get('toe' + S_, Vector((0, -1, 0))).normalized()
                q = d.cross(Vector((0, 0, 1)))
                hull('posag2', [ft + d * t + q * b * 0.23 + Vector((0, 0, z)) for t, z in ((-0.28, 0), (0.62, 0), (0.6, 0.2), (0.1, 0.42), (-0.28, 0.42)) for b in (-1, 1)])
            if 'arm' + S_ not in skip:
                s0 = ch + sh * a * 0.92 + up * 0.05
                el, ha = V_['elb' + S_], V_['hand' + S_]
                limb('posag', s0, el, 0.3, 0.24, 5)
                limb('posag3', el, ha, 0.24, 0.17, 5)
                blob('posag3', ha, (0.22, 0.22, 0.24), seed + 5 + a, 7)
        if robe:
            pts = [hip + up * 0.5 + sh * a * 0.6 + fw * b * 0.42 for a in (-1, 1) for b in (-1, 1)]
            for S_ in 'LR':
                f_ = V_['foot' + S_]
                pts += [f_ + Vector((dx, dy, 0.35)) for dx, dy in ((-0.5, -0.4), (0.5, -0.4), (-0.5, 0.6), (0.5, 0.6))]
            hull('posag', pts)
        if cloak:
            # two or three folds of cloth thrown back from the shoulders, thick enough to be stone
            for k, (dx, dy, dz, wd) in enumerate(cloak):
                base = ch - fw * -0.0 + up * 0.35
                off = (k - (len(cloak) - 1) / 2) * 0.62
                a0, a1 = base + sh * (off - 0.42) + Vector((0, 0.42, 0)), base + sh * (off + 0.42) + Vector((0, 0.42, 0))
                e = hip + Vector((dx, dy, dz))
                b0, b1 = e - sh * wd, e + sh * wd
                mid = (a0 + a1 + b0 + b1) / 4 + Vector((0, 0.25, 0.25))
                hull('posag2' if k % 2 else 'posag', [a0, a1, b0, b1, mid, a0 + Vector((0, 0.22, 0)), a1 + Vector((0, 0.22, 0)), b0 + Vector((0, 0.2, 0.1)), b1 + Vector((0, 0.2, 0.1))])
        if pack:
            q = ch - up * 0.2 + Vector((0, 0.95, 0))
            hull('posag2', [q + sh * a * 0.75 + up * b * 0.85 + Vector((0, d, 0)) for a in (-1, 1) for b in (-1, 1) for d in (-0.45, 0.45)])
            limb('posag3', q + up * 1.05 - sh * 0.95, q + up * 1.05 + sh * 0.95, 0.34, 0.34, 7)


def foot_ash(x, y, s, seed):
    rr = random.Random(seed)
    hull('popiol3', [(x + s * math.cos(a) * rr.uniform(0.8, 1.1), y + s * 0.8 * math.sin(a) * rr.uniform(0.8, 1.1), 0.02) for a in [k * 0.785 for k in range(8)]]
         + [(x + s * 0.45 * math.cos(a), y + s * 0.4 * math.sin(a), 0.42) for a in [k * 1.57 for k in range(4)]])


RUN = dict(hip=(0, 0, 2.35), chest=(0, -0.5, 3.75), head=(0, -0.85, 4.45), kneeL=(-0.35, -1.1, 1.7), footL=(-0.35, -1.35, 0.25), kneeR=(0.35, 0.55, 1.3), footR=(0.35, 1.75, 0.75),
           toeR=(0, -0.5, -0.8), elbL=(-1.1, 0.5, 3.0), handL=(-0.95, -0.1, 2.35), elbR=(1.15, -0.75, 2.85), handR=(0.85, -1.55, 3.3))


def quad(c, rz, s, kind, legs, neck, seed, tail=None, ry=0.0, rx=0.0, dz=0.0):
    """Horse or hyena of stone. legs = 4 x (knee, foot) offsets from FL, FR, BL, BR hips; faces -Y."""
    H = kind == 'horse'
    with place((c[0], c[1], c[2] + dz), rz=rz, rx=rx, ry=ry), scaled(s):
        zs, zh = (5.0, 5.0) if H else (3.0, 2.35)
        w = 1.05 if H else 0.62
        yl = 2.5 if H else 1.55
        fore, hind = Vector((0, -yl, zs)), Vector((0, yl, zh))
        k = 1.35 if H else 0.8
        hull('posag', [fore + Vector((a * w, b * 0.7 * k, zz * k)) for a in (-1, 1) for b in (-1, 1) for zz in (-0.62, 0.55)] + [Vector((a * w * 0.95, 0, (zs + zh) / 2 + zz * k)) for a in (-1, 1) for zz in (-0.6, 0.62)]
             + [fore + Vector((0, 0, 0.95 * k)), fore + Vector((0, -0.2, -0.95 * k))])
        hull('posag2' if not H else 'posag', [hind + Vector((a * w * 1.02, b * 0.75 * k, zz * k)) for a in (-1, 1) for b in (-1, 1) for zz in (-0.45, 0.62)] + [Vector((a * w * 0.93, -0.1, (zs + zh) / 2 + zz * k)) for a in (-1, 1) for zz in (-0.5, 0.6)]
             + [hind + Vector((0, 0.3, 0.9 * k))])
        for i, (kn, ft) in enumerate(legs):
            a = -1 if i % 2 == 0 else 1
            h0 = (fore if i < 2 else hind) + Vector((a * w * 0.72, 0, -0.35 * k))
            kn, ft = h0 + Vector(kn), h0 + Vector(ft)
            limb('posag', h0 + Vector((0, 0, 0.3)), kn, 0.62 if H else 0.4, 0.34 if H else 0.23, 6)
            limb('posag2', kn, ft, 0.32 if H else 0.22, 0.24 if H else 0.17, 6)
            hull('posag3', [ft + Vector((dx, dy, dz_)) for dx in (-0.32 * w, 0.32 * w) for dy, dz_ in ((-0.42, -0.35), (0.25, -0.35), (0.2, 0.2), (-0.15, 0.2))])
        n0 = fore + Vector((0, -0.3 * k, 0.45 * k))
        n1 = n0 + Vector(neck[0])
        limb('posag', n0, n1, 0.95 if H else 0.62, 0.55 if H else 0.45, 7)
        h1 = n1 + Vector(neck[1])
        d = (h1 - n1).normalized()
        side = d.cross(Vector((0, 0, 1))).normalized()
        u = side.cross(d).normalized()
        ln = (h1 - n1).length
        hq = 0.62 if H else 0.5
        hull('posag3', [n1 - d * 0.35 + side * a * hq * 0.8 + u * b * hq for a in (-1, 1) for b in (-1, 0.9)] + [n1 + d * ln * 0.45 + side * a * hq * 0.62 + u * b * hq * 0.72 for a in (-1, 1) for b in (-1, 1)]
             + [h1 + side * a * hq * 0.42 + u * b * hq * 0.42 for a in (-1, 1) for b in (-1, 0.8)])
        if not H:
            hull('posag2', [n1 + d * 0.1 + side * a * 0.28 - u * 0.62 for a in (-1, 1)] + [h1 - d * 0.1 + side * a * 0.16 - u * 0.78 for a in (-1, 1)] + [n1 + side * a * 0.28 - u * 0.4 for a in (-1, 1)])
        for a in (-1, 1):
            e = n1 - d * 0.2 + side * a * hq * 0.6 + u * hq * 0.8
            hull('posag2', [e + side * 0.18, e - side * 0.18, e + d * 0.28, e - d * 0.15, e + u * (0.75 if H else 0.55) - d * 0.12 + side * a * (0.1 if H else 0.25)])
        for t in (0.05, 0.3, 0.55, 0.8):   # mane / bristle
            p = n0.lerp(n1, t) - (n1 - n0).normalized().cross(side) * 0
            bk = (n1 - n0).normalized().cross(side)
            if bk.y < 0:
                bk = -bk
            r_ = lerp(0.9, 0.5, t) if H else lerp(0.6, 0.42, t)
            hull('posag2', [p + bk * r_ * 0.8 + side * q for q in (-0.16, 0.16)] + [p + bk * (r_ + 0.55) + (n1 - n0).normalized() * z for z in (0.1, 0.7)] + [p + bk * r_ * 0.8 + (n1 - n0).normalized() * 0.8])
        if tail:
            q = hind + Vector((0, 0.7 * k, 0.5 * k))
            prev = q
            for i, t in enumerate(tail):
                nx = prev + Vector(t)
                limb('posag2', prev, nx, (0.36, 0.42, 0.3)[min(i, 2)] * (1 if H else 0.6), (0.42, 0.3, 0.0)[min(i, 2)] * (1 if H else 0.6), 5)
                prev = nx
        if H:
            hull('posag2', [Vector((a * 1.16, y, z)) for a in (-1, 1) for y, z in ((-0.9, 5.4), (0.9, 5.4), (-0.7, 4.7), (0.7, 4.7))] + [Vector((a * 0.5, y, 6.05)) for a in (-1, 1) for y in (-0.7, 0.7)])
            hull('posag3', [Vector((a * 0.4, y, z)) for a in (-1, 1) for y, z in ((-0.85, 6.0), (-0.65, 6.0), (-0.95, 6.75))])
            hull('posag3', [Vector((a * 0.6, y, z)) for a in (-1, 1) for y, z in ((0.75, 6.0), (0.95, 5.8), (1.15, 6.7))])


def jagged(c, r, seed, rot=(0, 0, 0)):
    """A clean break: a pale rough face like snapped masonry."""
    rr = random.Random(seed)
    hull('zlom', [(r * math.cos(a) * rr.uniform(0.8, 1.0), r * 0.75 * math.sin(a) * rr.uniform(0.8, 1.0), z) for a in [k * 0.9 for k in range(7)] for z in (-0.08, rr.uniform(0.05, 0.32))], mtx(c, rot))


def rubble(x, y, n, spread, seed):
    rr = random.Random(seed)
    for i in range(n):
        a, d = rr.uniform(0, 6.28), rr.uniform(0.2, 1) * spread
        q = rr.uniform(0.2, 0.55)
        rock(rr.choice(('posag', 'posag2', 'zlom')), (x + d * math.cos(a), y + d * math.sin(a), 0.2), (q, q * 0.8, q * 0.7), seed * 7 + i, 7, 0.3)


FIGLIST = []


def statues():
    global G
    J = dict

    def reg(name, x, y):
        FIGLIST.append((name, x, y))
        foot_ash(x, y, 2.0, int(x * 13 + y))
    G = 'posagi_ludzie'
    # 1 the knight: braced low behind a raised kite shield, facing the jaw, the sword back and down
    reg('rycerz', -11.5, 8.0)
    person((-11.5, 8.0, 0.1), math.radians(155), J(hip=(0, 0.25, 2.0), chest=(0.05, -0.15, 3.35), head=(0.1, -0.45, 4.0), kneeL=(-0.75, -1.15, 1.5), footL=(-0.75, -1.25, 0.05), kneeR=(0.7, 0.6, 0.75), footR=(0.75, 1.9, 0.05),
                                                 sh=(1, 0.35, 0), elbL=(-1.2, -1.0, 3.5), handL=(-0.75, -1.75, 3.9), elbR=(1.35, 0.7, 2.7), handR=(1.75, 0.9, 1.75)), 1.3, helm=True,
           cloak=[(-0.35, 1.7, -1.1, 0.5), (0.5, 1.9, -1.2, 0.45)], seed=10)
    with place((-11.5, 8.0, 0.1), rz=math.radians(155)), scaled(1.3):
        M = mtx((-0.45, -2.05, 3.5), (-0.38, 0, 0.12))
        out = [(-1.25, 1.35), (0, 1.6), (1.25, 1.35), (1.2, 0.0), (0.7, -1.3), (0, -2.2), (-0.7, -1.3), (-1.2, 0.0)]
        hull('posag2', [(x, y, z) for x, z in out for y in (0.0, 0.16)] + [(0, -0.3, 0.2), (0, -0.25, -0.8)], M)
        hull('posag3', [(x * 0.42, -0.34, z * 0.42 + 0.05) for x, z in out] + [(0, -0.1, 0.0)], M)        # a plain boss
        limb('posag3', (1.75, 0.9, 1.75), (2.15, 1.9, 0.3), 0.16, 0.05, 4)
        limb('posag2', (1.62, 0.6, 2.2), (1.75, 0.9, 1.75), 0.12, 0.12, 5)
        blob('posag2', (1.76, 0.93, 1.7), (0.26, 0.26, 0.12), 12, 8)        # a round guard (no cross-hilt)
    # 2-3 two travellers running for the gate, one looking back over the shoulder
    reg('biegnący wędrowiec', -18.5, -20.0)
    person((-18.5, -20.0, 0.1), 0.42, J(RUN, look=(0, -1, 0)), 1.22, cloak=[(-0.5, 2.3, 0.1, 0.45), (0.1, 2.7, 0.4, 0.4), (0.6, 2.2, -0.1, 0.4)], hood=True, seed=20)
    reg('wędrowiec oglądający się', -23.0, -26.5)
    m = {k: ((-v[0], v[1], v[2]) if k in ('hip', 'chest', 'head') else v) for k, v in RUN.items()}
    m.update(kneeR=(0.35, -1.1, 1.7), footR=(0.35, -1.35, 0.25), kneeL=(-0.35, 0.55, 1.3), footL=(-0.35, 1.75, 0.75), toeL=(0, -0.5, -0.8), toeR=(0, -1, 0), look=(0.8, 0.75, 0.1),
             elbL=(-1.15, -0.75, 2.9), handL=(-0.8, -1.5, 3.35), elbR=(1.15, 0.45, 3.0), handR=(1.0, 0.0, 2.3))
    person((-23.0, -26.5, 0.1), 0.25, m, 1.2, pack=True, seed=30)
    # 4 a traveller shielding the face with both forearms, leaning away
    reg('zasłaniający twarz', 14.2, 3.6)
    person((14.2, 3.6, 0.1), math.radians(196), J(hip=(0, 0, 2.2), chest=(0, 0.5, 3.5), head=(0, 0.75, 4.15), kneeL=(-0.6, -0.85, 1.5), footL=(-0.7, -0.9, 0.05), kneeR=(0.5, 0.55, 1.15), footR=(0.6, 1.6, 0.05),
                                                  elbL=(-1.0, -0.65, 3.9), handL=(0.15, -0.55, 4.75), elbR=(1.0, -0.7, 3.6), handR=(-0.2, -0.75, 4.3)), 1.22, hood=True, cloak=[(-0.3, 1.5, -1.5, 0.5), (0.4, 1.6, -1.6, 0.5)], seed=40)
    # 5 the scholar kneeling behind a rock, arms over the head
    reg('klęczący uczony', 20.4, -21.5)
    person((20.4, -21.5, 0.1), 0.9, J(hip=(0, 0.35, 1.15), chest=(0, -0.45, 2.15), head=(0, -1.0, 2.45), kneeL=(-0.45, -0.75, 0.35), footL=(-0.45, 0.85, 0.05), kneeR=(0.45, -0.75, 0.35), footR=(0.45, 0.85, 0.05),
                                      elbL=(-0.95, -1.15, 2.6), handL=(-0.25, -0.95, 3.25), elbR=(0.95, -1.15, 2.6), handR=(0.25, -1.0, 3.25)), 1.22, robe=True, seed=50)
    rock('bazalt2', (17.9, -23.4, 0.7), (1.8, 1.4, 1.7), 77, 11, 0.4)
    # 6 the hunter backing off with a spear held low towards the lair
    reg('łowca z włócznią', 9.4, 6.4)
    person((9.4, 6.4, 0.1), math.radians(176), J(hip=(0, 0.1, 2.15), chest=(0.05, -0.1, 3.55), head=(0.05, -0.3, 4.2), kneeL=(-0.6, -1.0, 1.45), footL=(-0.65, -1.4, 0.05), kneeR=(0.6, 0.55, 1.1), footR=(0.7, 1.6, 0.05), sh=(1, 0.5, 0),
                                                 elbL=(-0.75, -1.2, 2.9), handL=(-0.1, -1.9, 2.95), elbR=(1.2, 0.5, 2.75), handR=(0.65, 0.1, 2.35)), 1.22, seed=60, cloak=[(0.1, 1.2, -1.2, 0.62)])
    with place((9.4, 6.4, 0.1), rz=math.radians(176)), scaled(1.22):
        a, b = Vector((1.5, 2.3, 1.65)), Vector((-0.85, -3.8, 3.6))
        limb('posag2', a, b, 0.1, 0.1, 5)
        d = (b - a).normalized()
        hull('posag3', [b, b + d * 1.3, b + d * 0.4 + Vector((0.26, 0, 0.0)), b + d * 0.4 - Vector((0.26, 0, 0.0)), b + d * 0.35 + Vector((0, 0, 0.12))])
    # 7 the merchant fallen backwards, half risen on one hand, the other hand up before the face
    reg('przewrócony kupiec', -6.4, 15.8)
    person((-6.4, 15.8, 0.1), math.radians(170), J(hip=(0, 0, 0.55), chest=(0, 1.0, 1.6), head=(0, 1.25, 2.25), kneeL=(-0.5, -1.2, 1.6), footL=(-0.55, -2.0, 0.05), kneeR=(0.55, -1.35, 0.9), footR=(0.7, -2.6, 0.05),
                                                   elbL=(-1.05, 0.1, 2.35), handL=(-0.25, -0.05, 3.1), elbR=(1.25, 1.55, 0.95), handR=(1.35, 2.0, 0.12)), 1.22, seed=70)
    # 8 broken: the legs still stand on their own, the upper half has fallen like a column drum
    G = 'posagi_zwalone'
    reg('złamany posąg', -26.5, -6.2 - 9)
    x, y = -26.5, -15.2
    person((x, y, 0.1), 0.5, J(RUN), 1.25, skip=('torso', 'head', 'armL', 'armR'), seed=80)
    with place((x, y, 0.1), rz=0.5), scaled(1.25):
        hull('posag', [(a * 0.6, b * 0.42, z) for a in (-1, 1) for b in (-1, 1) for z in (2.0, 2.65)])
        jagged((0, 0, 2.68), 0.62, 81)
        hull('posag2', [(-0.6, 0.4, 2.6), (0.6, 0.4, 2.6), (-0.7, 1.2, 1.2), (0.7, 1.3, 1.1), (-0.5, 0.55, 2.4), (0.6, 1.0, 1.3)])
    with place((x - 0.6, y - 4.0, 1.0), rz=2.3, rx=1.45), scaled(1.25):
        J8 = J(hip=(0, 0, 0), chest=(0, 0, 1.35), head=(0, 0, 2.0), elbL=(-1.0, -0.5, 0.7), handL=(-0.6, -1.0, 1.3), elbR=(0.95, 0.1, 0.4), handR=(0.7, -0.6, -0.1), kneeL=(0, 0, 0), footL=(0, 0, 0), kneeR=(0, 0, 0), footR=(0, 0, 0))
        person((0, 0, 0), 0, J8, 1.0, skip=('legL', 'legR'), hood=True, seed=85)
        jagged((0, 0, -0.05), 0.62, 82, (math.pi, 0, 0))
    rubble(x - 1.2, y - 2.0, 8, 2.4, 83)
    # 9 a whole statue toppled off its feet, cracked across, half sunk in ash
    reg('przewrócony strażnik', 27.6, -27.6)
    with place((27.6, -27.6, 0.72), rz=1.9, rx=-1.5):
        person((0, 0, -2.4), 0, J(hip=(0, 0, 2.3), chest=(0, 0, 3.75), head=(0, -0.05, 4.4), kneeL=(-0.4, -0.3, 1.2), footL=(-0.4, 0, 0.05), kneeR=(0.4, 0.1, 1.2), footR=(0.45, 0.3, 0.05),
                                  elbL=(-1.05, -0.35, 2.9), handL=(-0.3, -0.75, 3.2), elbR=(1.05, -0.35, 2.85), handR=(0.35, -0.8, 2.8)), 1.3, helm=True, seed=90)
    hull('popiol3', [(27.6 + dx, -27.6 + dy, z) for dx, dy, z in ((-4, 0, 0), (4, 1, 0), (0, -2.4, 0), (1, 2.4, 0), (-2.6, -1.6, 0), (3, -1.4, 0), (-2, 1.8, 0), (0.4, 0, 0.75), (-1.6, 0.2, 0.6), (2.2, 0.1, 0.55))])
    rubble(27.0, -24.6, 6, 1.8, 92)
    # 10 the rearing horse, saddle empty, wheeling away from the jaw
    G = 'posagi_zwierzeta'
    reg('koń stający dęba', -17.0, -32.5)
    # hind feet under the origin: pitched up about the hind quarters
    quad((-17.0, -32.5, 0.1), 1.05, 1.25, 'horse', [((-0.1, -1.5, -0.7), (0.0, -1.3, -2.2)), ((0.1, -1.7, -0.2), (0.1, -2.2, -1.7)), ((-0.1, 0.4, -1.7), (-0.1, 1.55, -2.95)), ((0.1, 0.0, -1.8), (0.15, 0.85, -3.3))],
         ((0, -1.5, 2.5), (0.35, -1.9, -0.75)), 110, tail=[(0.5, 1.0, 0.9), (0.9, 1.3, 0.1), (1.0, 1.2, -0.9)], rx=-0.62, dz=2.05)
    hull('gruz2', [(-17 + dx, -32.5 + dy, z) for dx, dy, z in ((-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0), (-1.8, -1.8, 0.55), (1.8, -1.8, 0.55), (1.8, 1.8, 0.55), (-1.8, 1.8, 0.55))])
    # 11 hyenas: one turned at bay, one fallen on its side with a leg snapped off
    reg('hiena', -13.2, 2.6 + 26)
    quad((-24.6, 3.8, 0.1), 2.7, 1.25, 'hyena', [((0, -0.5, -1.2), (0, -0.9, -2.35)), ((0, -0.1, -1.3), (0, 0.2, -2.35)), ((0, -0.35, -0.9), (0, 0.35, -1.75)), ((0, 0.2, -0.95), (0, 0.8, -1.75))],
         ((0.2, -1.1, 0.35), (0.5, -1.25, -0.25)), 120, tail=[(0, 0.7, -0.1), (0, 0.5, -0.6), (0, 0.1, -0.6)])
    FIGLIST[-1] = ('hiena', -24.6, 3.8)
    reg('przewrócona hiena', -31.0, -4.2)
    quad((-31.0, -4.2, 0.1), 0.9, 1.25, 'hyena', [((0, -0.7, -0.9), (0, -1.5, -1.9)), ((0, -0.5, -0.8), (0, -0.7, -1.3)), ((0, 0.3, -0.9), (0, 1.1, -1.7)), ((0, 0.1, -0.9), (0, 0.9, -1.6))],
         ((0, -1.1, 0.3), (0, -1.3, -0.3)), 130, tail=[(0, 0.7, -0.2), (0, 0.6, -0.4)], ry=1.45, dz=0.75)
    rubble(-29.0, -7.4, 6, 2.0, 131)


# ---------------------------------------------------------------- render-only context
FIGS = [(-3.0, -36.0, 0.2, 0.13), (3.4, -1.5, 2.9, 0.12), (-41.0, 18.0, 1.2, 8.7)]


def basilisk(c, rz, s):
    """A stand-in for the monster (render only, for scale)."""
    with place(c, rz=rz), scaled(s):
        P = [Vector(p) for p in ((0, -3.4, 2.2), (0, -1.6, 1.5), (0, 0.6, 1.5), (0.5, 2.6, 1.1), (1.4, 4.4, 0.8), (1.0, 6.4, 0.5), (0.0, 7.8, 0.3))]
        for i, (r0, r1) in enumerate(((0.75, 1.15), (1.15, 1.25), (1.25, 0.9), (0.9, 0.6), (0.6, 0.35), (0.35, 0.05))):
            limb('c_baz' if i % 2 else 'c_baz2', P[i], P[i + 1], r0, r1, 7)
        hull('c_baz', [(a * 0.7, -3.0, z) for a in (-1, 1) for z in (1.8, 2.8)] + [(a * 0.4, -5.2, z) for a in (-1, 1) for z in (1.75, 2.3)] + [(a * 0.8, -3.9, 2.2) for a in (-1, 1)])
        for a in (-1, 1):
            hull('c_oko', [(a * 0.68, -4.1, 2.55), (a * 0.82, -3.7, 2.6), (a * 0.72, -3.9, 2.8)])
            for y in (-1.4, 1.2):
                limb('c_baz2', (a * 0.9, y, 1.5), (a * 2.0, y - 0.2, 1.3), 0.42, 0.3, 5)
                limb('c_baz2', (a * 2.0, y - 0.2, 1.3), (a * 2.2, y - 0.6, 0.0), 0.3, 0.25, 5)
        for i in range(7):
            y = -2.8 + i * 0.75
            limb('c_baz3', (0, y, 2.4 - 0.05 * i), (0, y + 0.5, 3.5 - 0.12 * i), 0.22, 0, 4)


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    poly('c_ash', [(-900, -900, -0.06), (900, -900, -0.06), (900, 900, -0.06), (-900, 900, -0.06)])
    for k in range(30):
        a, d = rr.uniform(0, 6.28), rr.uniform(78, 220)
        if math.sin(a) * d < -118:
            continue
        cyl('c_ash2' if k % 2 else 'c_ash3', (math.cos(a) * d, math.sin(a) * d, -0.4), rr.uniform(8, 24), 0.36 + 0.0012 * k, 9, rr.uniform(6, 18))
    pts = [(0, -61), (1, -80), (0, -100), (0, -122)]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        poly('c_road', [(x0 - 5, y0, 0.0), (x0 + 5, y0, 0.0), (x1 + 5, y1, 0.0), (x1 - 5, y1, 0.0)])
    poly('c_road', [(-400, -119, 0.01), (-400, -133, 0.01), (400, -133, 0.01), (400, -119, 0.01)])
    # the terraced edge of the map behind the lair
    for k in range(26):
        x = -260 + k * 21
        h = rr.uniform(14, 34)
        y = 118 + 0.0006 * x * x + rr.uniform(-8, 14)
        rock('c_rock' if k % 2 else 'c_rock2', (x, y, h * 0.2), (18, 14, h), 3100 + k, 12, 0.3)
    for k in range(26):
        a, d = rr.uniform(0, 6.28), rr.uniform(92, 190)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -50 and abs(x) < 40 or -140 < y < -110 or y > 80:
            continue
        limb('c_dead', (x, y, -0.5), (x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), 10), 0.8, 0.3, 5)
        for j in range(3):
            aa = rr.uniform(0, 6.28)
            limb('c_dead', (x, y, 5 + j * 1.5), (x + 3 * math.cos(aa), y + 3 * math.sin(aa), 8 + j * 1.5), 0.3, 0.05, 4)
    for k in range(20):
        x = -1700 + k * 180 + rr.uniform(-60, 60)
        cyl('c_far' if k % 2 else 'c_far2', (x, 1350 + rr.uniform(-150, 150), -5), rr.uniform(170, 280), rr.uniform(90, 210), 6, 0.0, (0, 0, rr.uniform(0, 3)))
    VX, VY = 640.0, 1500.0
    cyl('c_volc', (VX, VY, -10), 560, 520, 12, 80)
    cyl('c_lava', (VX, VY, 507), 74, 4, 12, 66)
    for k in range(5):
        a = -math.pi / 2 + (k - 2.6) * 0.3
        p0 = Vector((VX + 74 * math.cos(a), VY + 74 * math.sin(a), 506))
        p1 = Vector((VX + 330 * math.cos(a), VY + 330 * math.sin(a), 214 + rr.uniform(-30, 30)))
        beam('c_lava', p0, p1, 4.0, 11.0)
    for k in range(8):
        blob('c_smoke' if k % 2 else 'c_smoke2', (VX - k * 60 + rr.uniform(-15, 15), VY + 40, 570 + k * 62), (74 + k * 20, 70 + k * 12, 50 + k * 10), 3300 + k, 14)
    for x, y, z in VENTS:       # steam over the vents (ParticleEmitter in the game)
        for k in range(5):
            blob('c_para', (x + 0.5 * k + rr.uniform(-0.3, 0.3), y, z + 0.8 + k * 1.7), (0.6 + 0.34 * k, 0.6 + 0.34 * k, 0.6 + 0.3 * k), int(x * 10) + k, 10)
    basilisk((9.0, -8.0, 0.1), 0.6, 1.25)
    basilisk((1.5, 23.0, 0.1), 0.25, 1.7)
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
    name = ('bazyl_' if g != 'ctx' else 'ctx_') + g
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
        ((58.0, -112.0, 60.0), (-3.0, 3.0, 17.0), 26, 'PERSP'),       # (1) 3/4 from the south-east: the spiral arm
        ((12.0, -122.0, 88.0), (0.0, 1.0, 15.5), 26, 'PERSP'),        # (2) game camera from above: the floor, the terraces
        ((-13.0, -25.0, 6.4), (6.0, 22.0, 13.5), 19, 'PERSP'),        # (3) on the floor among the petrified, towards the jaw
        ((3.0, -64.0, 5.5), (-1.0, 10.0, 19.0), 18, 'PERSP'),          # (4) player eye on the way in, through the gate
        ((0.0, 0.0, 320.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (5) top-down (check only)
        ((4.0, 2.0, 8.0), (28.0, 14.0, 4.0), 18, 'PERSP'),            # (6) the nest (check only)
        ((-44.0, -22.0, 24.5), (18.0, 14.0, 10.0), 17, 'PERSP'),      # (7) from the lookout (check only)
        ((85.0, 130.0, 60.0), (0.0, 0.0, 20.0), 25, 'PERSP'),         # (8) the back (check only)
        ((-2.0, -5.0, 6.0), (-26.0, -14.0, 3.0), 20, 'PERSP'),        # (9) the west statues (check only)
        ((2.0, -14.0, 6.0), (24.0, -28.0, 3.0), 22, 'PERSP'),         # (10) the east statues
        ((0.0, 0.0, 6.0), (0.0, 30.0, 14.0), 17, 'PERSP'),            # (11) the jaw
        ((-2.0, 1.0, 5.5), (-2.0, 14.0, 3.0), 18, 'PERSP'),           # (12) statues before the jaw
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
        sc.render.filepath = os.path.join(OUT if i < 5 else '/tmp/lb', '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def check():
    """The walks: the arm's spiral at its heights with headroom, the plaza flat and empty, the way out free."""
    allp, polys = [], []
    for g, ms in BM.items():
        if g in ('dno', 'slady'):
            continue
        for b in ms.values():
            b.verts.index_update()
            k = len(allp)
            allp += [v.co.copy() for v in b.verts]
            polys += [[k + v.index for v in f.verts] for f in b.faces]
    bv = BVHTree.FromPolygons(allp, polys)
    for x, y, z in WALK:
        up = bv.ray_cast(Vector((x, y, z + 1.6)), Vector((0, 0, 1)), 60)
        dn = bv.ray_cast(Vector((x, y, z + 1.6)), Vector((0, 0, -1)), 60)
        room = up[3] if up[0] is not None else 99
        gz = dn[0].z if dn[0] is not None else 0.1
        if room < 7 or abs(gz - z) > 0.9:
            print('  WALK?', (round(x, 1), round(y, 1), round(z, 1)), 'ground', gz, 'room', round(room, 1))
    px, py, pr = PLAZA
    bad = [(i, j) for i in range(-17, 18) for j in range(-30, 5) if math.hypot(i - px, j - py) < pr and bv.ray_cast(Vector((i, j, 60)), Vector((0, 0, -1)), 59.75)[0] is not None]
    print('PLAZA obstacles:', len(bad), bad[:6])
    bad = [(i, j) for i in range(-7, 8) for j in range(-64, 5) if bv.ray_cast(Vector((i, j, 60)), Vector((0, 0, -1)), 59.75)[0] is not None]
    print('WAY OUT |x| < 8 obstacles:', len(bad), bad[:6])
    low = min([h[0].z for i in range(-7, 8) for j in range(12, 54) for h in [bv.ray_cast(Vector((i, j, 2)), Vector((0, 0, 1)), 60)] if h[0] is not None] or [99])
    print('JAW |x| < 8 lowest rock overhead', round(low, 1), ' STATUES', len(FIGLIST), [(n, round(x, 1), round(y, 1)) for n, x, y in FIGLIST])
    print('VENTS', [tuple(round(c, 1) for c in v) for v in VENTS])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    columns()
    gate()
    head()
    floor()
    marks()
    embers()
    sulphur()
    thorns()
    nest()
    sheds()
    statues()
    check()
    sc = bpy.context.scene
    model = bpy.data.collections.new('leze_bazyliszka')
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


main()
