"""Farma na Łąkach v02 (swiat.farma-lak): the Meadow Farmstead of Szepczące Łąki (lvl 1-20), Bartosz's farm.

v02 (2026-12-25, after the critics' review): one proud farmstead round a worn yard instead of scattered plots. From the
way in (the path from the south, -Y) you walk between ripe wheat and the mown meadow with its sheep, under an arch of
climbing roses, into the yard; straight ahead stands the farmhouse, its gabled porch wing facing you; on the left the tall
octagonal dovecote (the farm's own landmark: stone foot, plastered shaft, the overhanging loft with its pigeon holes, a steep
shingled cap with a lantern turret and a running hare for a vane); on the right the barn turned to the yard, its arched
doorway open on lit hay, and the granary on its staddle stones. The vegetable garden (west, the quest's fence_1..4), the hens'
and the pigs' pens, the hives, the orchard behind the house and the raided turnip patch (north-west: rabbits, boars, goblins).

Ground: `sheet` draws every worn or dug place as a skin that dips under the meadow at its rim: no cut edges, nothing
over the terrain by more than 0.2. Everything stands on the level 0.
Units: 1 Blender unit = 1 stud. Origin = the yard's middle at ground level, the way in from -Y (game +Z). Blender Z up,
the GLB is Y up. One object per material (farma_<material>); the marker cube `world_meadow_farm_01__ref` at the origin.
SOLIDS lists what a player walks round (tools/kit/world_models.py reads it).

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234] [--res 100] [--out dir]
(v01's script: git log of this file, commit before v02.)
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
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_meadow_farm_01'

PAL = {
    # ground
    'trawa3': '#557F40', 'klepisko': '#7E6B50', 'klepisko2': '#8C7858', 'sciezka': '#6E5C45', 'gleba': '#5F4A36',
    'gleba2': '#4E3D2D', 'bloto': '#4A3B2C', 'kaluza': '#3F4A4C', 'stern': '#8F9C58', 'stern2': '#A8A062',
    # crops
    'pszenica': '#D4AC4E', 'pszenica2': '#E3C26A', 'kapusta': '#7FA05A', 'kapusta2': '#A3C078', 'nac': '#4E8A3A',
    'marchew': '#D07A32', 'dynia': '#D88A2E', 'dynia2': '#B86A22', 'fasola': '#3F6E35', 'zdeptane': '#7A7A46',
    'siano': '#D2B866', 'siano2': '#B0924A', 'siano3': '#C4A85A',
    # buildings
    'tynk': '#E2D6BC', 'tynk2': '#D3C5A6', 'belki': '#3B2A1F', 'deski': '#8A6240', 'deski2': '#765234', 'drewno': '#5E4029',
    'stodola': '#7E4B32', 'stodola2': '#6B3F2A', 'stodola3': '#8C5A3E', 'drzwi': '#3A5A50', 'drzwi2': '#325048',
    'okiennice': '#2F5A4E', 'okno': '#F4B862',
    'strzecha': '#B2935A', 'strzecha2': '#A3864F', 'strzecha_l': '#7D6738',
    'gont': '#4C5563', 'gont2': '#434B59', 'gont3': '#586272', 'dach': '#6A4436', 'dach2': '#5C3A2E', 'dach3': '#775042',
    'mech': '#5C5A3C', 'kamien': '#8E8C88', 'kamien2': '#A7A49D', 'k_dark': '#6B6964', 'k_cieply': '#9C8F7C', 'fuga': '#77736B',
    'wnetrze2': '#4A3323', 'kwiat': '#E8D27A', 'kwiat2': '#C9505E', 'kwiat3': '#E9C9D2', 'lisc': '#4E7A3A', 'lisc2': '#5F8C46',
    # props
    'metal': '#2A2A2E', 'ogien': '#FFB35C', 'lina': '#A8926A', 'worek': '#B9A27A', 'worek2': '#9E8A64', 'zloto': '#C79A3E',
    'beczka': '#6E5238', 'kora': '#4A3A2E', 'sloj': '#C9A574', 'wiklina': '#8A7048', 'kapelusz': '#7A6438',
    'szmata': '#5E7296', 'szmata2': '#A65A44', 'plotno': '#E4DCCB', 'woda': '#3E6F7A',
    # orchard, hives, animals
    'pien': '#5A4230', 'korona': '#3F6E35', 'korona2': '#4E7E3E', 'korona3': '#5E8A44', 'jablko': '#C0392B',
    'ul': '#C9A55E', 'ul2': '#A8873E', 'kura': '#EDE6D6', 'kura2': '#A5653A', 'grzebien': '#B83A2E', 'dziob': '#E0A030',
    'swinia': '#D9A08E', 'swinia2': '#B88070', 'welna': '#E6E0D0', 'pysk': '#3A322E',
}
EMIT = {'okno': 1.7, 'ogien': 3.0}
ROUGH = {'woda': 0.1, 'kaluza': 0.15, 'metal': 0.5, 'jablko': 0.5, 'zloto': 0.45}
CTX = {'c_grass': '#5E8748', 'c_hill': '#5A8448', 'c_hill2': '#527A42', 'c_far': '#4A5A6E', 'c_far2': '#3E4C60',
       'c_tree': '#2B4C35', 'c_tree2': '#24442F', 'c_tree3': '#3F6136', 'c_trunk': '#3B2A1F', 'c_road': '#7E6B50',
       'c_red': '#c22a22', 'c_snow': '#DCE5F0'}

LIGHTS = []              # (position, energy in the render, radius)
FX = []
SOLIDS = []              # ('cyl', (x, y), r, z), ('box' | 'ramp', x, y, z, yaw)


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}
CTXBM = {}
XF = Matrix.Identity(4)


def bm(m):
    if m not in BM:
        BM[m] = bmesh.new()
    return BM[m]


def merge(src, m):
    b = bm(m)
    mp = {v: b.verts.new(XF @ v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class place:
    """with place(c, rz): build in local coordinates."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0, s=1.0):
        self.M = mtx(c, (rx, ry, rz)) @ Matrix.Scale(s, 4)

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
    M = XF @ mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in
          ((-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz))]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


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
    """A square timber from point a to point b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    M = Matrix.Translation((a + b_) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    hull(m, [(sx * w / 2, sy * t / 2, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], M)


def limb(m, a, b_, r1, r2=None, n=5):
    """A round timber or branch from a (radius r1) to b (radius r2)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    r2 = r1 if r2 is None else r2
    M = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts += [(r1 * math.cos(an), r1 * math.sin(an), 0), (r2 * math.cos(an), r2 * math.sin(an), d.length)]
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


def prism(m, pts2, depth, M=None):
    """A flat shape from a 2D outline in the local XZ plane, `depth` along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    bmesh.ops.translate(b, verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if M is not None:
        bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


def rock(m, c, s, seed, n=11, flat=0.0):
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        z = -1 + 2 * (i + 0.5) / n
        a = i * 2.4 + rr.uniform(-0.4, 0.4)
        rad = math.sqrt(max(0.0, 1 - z * z))
        k = rr.uniform(0.84, 1.04)
        pz = max(z * k, -flat) if flat else z * k
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))))


def blob(m, c, s, seed, n=10, rot=(0, 0, 0)):
    """as `rock`, its axes kept (an animal's body)"""
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        z = -1 + 2 * (i + 0.5) / n
        a = i * 2.4 + rr.uniform(-0.3, 0.3)
        rad = math.sqrt(max(0.0, 1 - z * z))
        pts.append((rad * math.cos(a) * s[0], rad * math.sin(a) * s[1], z * s[2]))
    hull(m, pts, mtx(c, rot))


def shell(m, vs, fs, up=None):
    """The faces `fs` over the points `vs`, turned outward; an open one so that its first face looks along `up`."""
    b = bmesh.new()
    v = [b.verts.new(Vector(p)) for p in vs]
    for f in fs:
        b.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.faces.ensure_lookup_table()
    b.normal_update()
    if up is not None and b.faces[0].normal.dot(Vector(up)) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    merge(b, m)


def leaf(m, pts):
    """a thin sheet seen from both its sides"""
    b = bm(m)
    P = [XF @ Vector(p) for p in pts]
    o = (P[1] - P[0]).cross(P[2] - P[0])
    o = o.normalized() * 0.006 if o.length > 1e-9 else Vector()
    b.faces.new([b.verts.new(p + o) for p in P])
    b.faces.new([b.verts.new(p - o) for p in reversed(P)])


# ---------------------------------------------------------------- what a player walks round
def solid_box(x, y, z, kind='box'):
    """a box of the current frame (`place`; turned about z only); a ramp climbs along its y from z[0] to z[1]"""
    c = XF @ Vector(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, 0))
    hx, hy = (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
    yaw = math.degrees(math.atan2(XF[1][0], XF[0][0]))
    SOLIDS.append((kind, (c.x - hx, c.x + hx), (c.y - hy, c.y + hy), z, round(yaw, 2) if abs(yaw) > 0.01 else 0))


def solid_cyl(x, y, r_, z0, z1):
    c = XF @ Vector((x, y, 0))
    SOLIDS.append(('cyl', (round(c.x, 2), round(c.y, 2)), r_, (round(z0, 2), round(z1, 2))))


def lit(p, energy=160, rad=14):
    LIGHTS.append((tuple(XF @ Vector(p)), energy, rad))


# ---------------------------------------------------------------- the ground: worn earth, soil, stubble, mud
def capsule(x, y, a, b, r):
    """studs inside a rounded bar from a to b, r to its side (positive inside)"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / max(1e-9, dx * dx + dy * dy)))
    return r - math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)


def ellipse(x, y, cx, cy, rx, ry, rot=0.0, p=2.0):
    c, s_ = math.cos(rot), math.sin(rot)
    u, v = (x - cx) * c + (y - cy) * s_, -(x - cx) * s_ + (y - cy) * c
    q = (abs(u / rx) ** p + abs(v / ry) ** p) ** (1 / p)
    return (1 - q) * min(rx, ry)


def wob(x, y, k=1.0):
    return k * (0.7 * math.sin(x * 0.42 + 1.1) + 0.6 * math.sin(y * 0.5 + 2.0) + 0.45 * math.sin((x + y) * 0.93) + 0.3 * math.sin((x - y) * 1.6 + 0.5))


PATH = [(1.0, -61.5), (-0.6, -52.0), (1.2, -42.0), (3.2, -33.0), (2.6, -24.0), (3.4, -14.0)]
YARD = (4.0, -3.0)
MUD = (-23.0, -11.5)


def worn(x, y):
    """studs inside the trodden earth: the path in, the yard, the ways to the doors, the gates and behind the house"""
    d = max(capsule(x, y, a, b, 3.5 if k else 2.4) for k, (a, b) in enumerate(zip(PATH, PATH[1:])))
    d = max(d, ellipse(x, y, YARD[0], YARD[1], 21.5, 18.5, 0.12, 2.3))
    d = max(d, capsule(x, y, (-14, 0), (-32, 0.4), 2.3), capsule(x, y, (8, 10), (8, 18), 5.5), capsule(x, y, (20, 2), (35, 9), 6.0),
            capsule(x, y, (-8, 8), (-15.5, 17), 3.0), capsule(x, y, (24, -8), (47, -8), 3.0), capsule(x, y, (24.5, 14), (27.5, 33), 2.0),
            capsule(x, y, (27.5, 33), (22, 45), 1.8))
    return d + wob(x, y, 0.55)


def sheet(inside, bbox, step, mats, seed, top=0.13, dip=0.22, bump=0.05, keep=None):
    """A thin skin of ground over the places where `inside` (studs inside, positive) holds: its rim dips under the meadow, so
    its edge is where the two meet; the triangles take one of `mats` (a function of their middle and a random number)."""
    rr = random.Random(seed)
    x0, x1, y0, y1 = bbox
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    P = {}
    for i in range(nx + 1):
        for k in range(ny + 1):
            x = x0 + (x1 - x0) * i / nx + rr.uniform(-0.3, 0.3) * step + (0.5 * step if k % 2 else 0)
            y = y0 + (y1 - y0) * k / ny + rr.uniform(-0.25, 0.25) * step
            d = inside(x, y)
            z = max(-0.35, min(top, top - 0.02 + (d - 1.1) * dip)) + (rr.uniform(-bump, bump) if d > 1.1 else 0)
            P[i, k] = (x, y, z, d)
    for i in range(nx):
        for k in range(ny):
            a, b_, c, d_ = P[i, k], P[i + 1, k], P[i + 1, k + 1], P[i, k + 1]
            for t in (((a, b_, d_), (b_, c, d_)) if k % 2 == 0 else ((a, b_, c), (a, c, d_))):
                if max(p[2] for p in t) < -0.02:
                    continue
                cx, cy = sum(p[0] for p in t) / 3, sum(p[1] for p in t) / 3
                if keep and not keep(cx, cy):
                    continue
                shell(mats(cx, cy, rr.random()), [p[:3] for p in t], ((0, 1, 2),), (0, 0, 1))


def tuft(x, y, rr, m='trawa3', h=1.0, n=3, z=0.0):
    for k in range(n):
        a = 2 * math.pi * k / n + rr.uniform(-0.5, 0.5)
        s = Vector((-math.sin(a), math.cos(a), 0)) * 0.16
        o = Vector((math.cos(a), math.sin(a), 0))
        p = Vector((x, y, z - 0.15)) + o * 0.12
        t = Vector((x, y, z + h * rr.uniform(0.7, 1.15))) + o * rr.uniform(0.3, 0.7)
        leaf(m, (p - s, p + s, t))


def pebble(x, y, r, rr, m=None, up=0.13):
    """a flat stone bedded in the ground"""
    n, a0 = rr.randrange(5, 7), rr.uniform(0, 6.28)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * (i + rr.uniform(-0.18, 0.18)) / n
        q = r * rr.uniform(0.8, 1.1)
        pts += [(x + q * math.cos(a), y + q * math.sin(a), up + 0.1), (x + q * 1.1 * math.cos(a), y + q * 1.1 * math.sin(a), -0.2)]
    hull(m or rr.choice(('kamien', 'kamien2', 'k_cieply')), pts)


def rim(inside, bbox, n, seed, d0=-0.4, d1=0.7, m='trawa3', keep=None):
    """tufts of grass along the edge of a sheet"""
    rr = random.Random(seed)
    got = 0
    for _ in range(n * 200):
        if got >= n:
            return
        x, y = rr.uniform(bbox[0], bbox[1]), rr.uniform(bbox[2], bbox[3])
        if d0 < inside(x, y) < d1 and (keep is None or keep(x, y)):
            tuft(x, y, rr, m, rr.uniform(0.7, 1.3))
            got += 1


# ---------------------------------------------------------------- parts of buildings
def lantern(c, size=1.0, light=True, energy=150):
    """A lantern standing on what is under it (its foot at c's height)."""
    x, y, z = c
    s = size
    z += 0.72 * s
    cyl('metal', (x, y, z + 0.5 * s), 0.68 * s, 0.5 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.36 * s, y + dy * 0.36 * s, z), (0.13 * s, 0.13 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.92 * s, 0.92 * s, 0.24 * s))
    if light:
        lit((x, y, z), energy * s * s, 16)


def lamp_post(x, y, h=5.0):
    beam('drewno', (x, y, -0.6), (x, y, h), 0.55)
    box('belki', (x, y, h + 0.1), (0.95, 0.95, 0.24))
    lantern((x, y, h + 0.2), 0.95)
    rr = random.Random(int(x * 10 + y))
    for k in range(4):
        a = k * 1.57 + 0.5
        rock('kamien' if k % 2 else 'k_cieply', (x + 0.55 * math.cos(a), y + 0.55 * math.sin(a), 0.05), (0.42, 0.36, 0.34), rr.randrange(9999), 7)
    solid_cyl(x, y, 0.45, -0.3, h)


def stones(w, z0, z1, n, seed, skip=None, mats=('kamien', 'kamien2', 'k_cieply', 'k_dark'), out=0.16):
    """Field stones standing out of the wall face y = 0 (outward -y), x -w/2 .. w/2."""
    rr = random.Random(seed)
    rows = max(1, round((z1 - z0) / 1.6))
    h = (z1 - z0) / rows
    got = 0
    for j in range(rows):
        x = -w / 2 + rr.uniform(0.0, 0.5)
        while x < w / 2 - 0.5 and got < n:
            L = min(rr.uniform(1.7, 3.3), w / 2 - x)
            if L < 0.9:
                break
            c = x + L / 2
            if rr.random() < 0.7 and not (skip and skip(c, z0 + (j + 0.5) * h)):
                za, zb = z0 + j * h + rr.uniform(0.04, 0.12), z0 + (j + 1) * h - rr.uniform(0.04, 0.12)
                o = out + rr.uniform(0, 0.12)
                hull(rr.choice(mats), [(c + sx * (L / 2 - 0.06), 0.08, z) for sx in (-1, 1) for z in (za, zb)] +
                     [(c + sx * (L / 2 - 0.2), -o, z) for sx in (-1, 1) for z in (za + 0.13, zb - 0.13)])
                got += 1
            x += L


def window(x, z, w=2.2, h=3.0, flowers=False, shutters=True, seed=0, glow=True):
    """A lit window in the wall face y = 0 (outward -y): frame, one upright bar, painted shutters, a sill or a box of flowers."""
    boxr('okno', x - w / 2, x + w / 2, -0.12, 0.1, z - h / 2, z + h / 2)
    for s in (-1, 1):
        boxr('belki', x + s * (w / 2 + 0.17) - 0.17, x + s * (w / 2 + 0.17) + 0.17, -0.34, 0.05, z - h / 2 - 0.1, z + h / 2 + 0.1)
    boxr('belki', x - 0.09, x + 0.09, -0.22, 0.0, z - h / 2, z + h / 2)
    boxr('belki', x - w / 2 - 0.5, x + w / 2 + 0.5, -0.42, 0.05, z + h / 2, z + h / 2 + 0.36)
    if flowers:
        boxr('deski2', x - w / 2 - 0.3, x + w / 2 + 0.3, -0.95, 0.0, z - h / 2 - 0.72, z - h / 2)
        n = 3 if w < 3 else 5
        for k in range(n):
            q = x - w / 2 + (k + 0.5) * w / n
            rock('lisc' if k % 2 else 'lisc2', (q, -0.55, z - h / 2 + 0.12), (0.5, 0.38, 0.36), seed * 9 + k, 7)
            rock(('kwiat2', 'kwiat3', 'kwiat2', 'kwiat', 'kwiat2')[k], (q + 0.1, -0.78, z - h / 2 + 0.3), (0.3, 0.24, 0.24), seed * 11 + k, 5)
    else:
        boxr('belki', x - w / 2 - 0.45, x + w / 2 + 0.45, -0.55, 0.05, z - h / 2 - 0.3, z - h / 2)
    if shutters:
        for s in (-1, 1):
            with place((x + s * (w / 2 + 0.36), -0.3, 0), rz=-s * 0.32):
                x0, x1 = sorted((0, s * w * 0.52))
                boxr('okiennice', x0, x1, -0.09, 0.09, z - h / 2, z + h / 2)
    if glow:
        lit((x, -1.6, z), 34, 8)


def framing(xs, z0, z1, brace=(), plates=True, t=0.55):
    """Timber posts at `xs` between a sill and a wall plate on the face y = 0; `brace`: (bay's index, lean -1 | 1)."""
    L0, L1 = xs[0], xs[-1]
    if plates:
        boxr('belki', L0 - 0.3, L1 + 0.3, -0.3, 0.05, z0, z0 + t)
        boxr('belki', L0 - 0.3, L1 + 0.3, -0.3, 0.05, z1 - t, z1)
    for x in xs:
        boxr('belki', x - t / 2, x + t / 2, -0.24, 0.05, z0 + t, z1 - t)
    for i, s in brace:
        a, b_ = xs[i] + t / 2, xs[i + 1] - t / 2
        lo, hi = (a, b_) if s > 0 else (b_, a)
        q = 0.62 * s
        hull('belki', [(x, y, z) for x, z in ((lo, z0 + t), (lo + q, z0 + t), (hi - q, z1 - t), (hi, z1 - t)) for y in (-0.18, 0.02)])


def thatch(hx, yl, yr, ridge, zl, zr, rows, cols, seed=0, sag=0.35, ends=0.0, half=(-1, 1), y0=0.0):
    """Thick thatch over a ridge along local x (-hx .. hx, at y = y0): slopes to the eaves (-yl, zl) and (yr, zr), laid in stepped
    courses that sag a little; the ridge a roll of twisted straw held by pegs."""
    sg = lambda x: sag * (1 - (x / hx) ** 2)
    for s in half:
        ye, ze = (yl, zl) if s < 0 else (yr, zr)
        L = math.hypot(ye, ridge - ze)
        ny, nz = (ridge - ze) / L, ye / L
        for j in range(rows):
            v0, v1 = j / rows, (j + 1) / rows
            for i in range(cols):
                xa, xb = -hx + 2 * hx * i / cols, -hx + 2 * hx * (i + 1) / cols
                q = 0.1 * ((i * 7 + j * 3 + seed) % 3 - 1)
                pts = []
                for x in (xa, xb):
                    for v, th in ((v0, 0.62), (v1, 0.98 if j < rows - 1 else 1.25)):
                        y, z = ye * v, ridge - (ridge - ze) * v - sg(x) * (1 - v * 0.5)
                        t = th + (q if v > v0 else 0)
                        pts += [(x, y0 + s * (y + ny * t), z + nz * t), (x, y0 + s * y, z - 0.12)]
                hull('strzecha_l' if j == rows - 1 and (i + seed) % 2 else ('strzecha', 'strzecha2', 'strzecha')[(i + j * 2 + seed) % 3], pts)
    n = max(3, round(hx * 0.8))
    for i in range(n):
        xa, xb = -hx - 0.2 + (2 * hx + 0.4) * i / n, -hx - 0.2 + (2 * hx + 0.4) * (i + 1) / n
        limb('strzecha_l' if i % 2 else 'siano2', (xa, y0, ridge + 0.5 - sg(xa)), (xb, y0, ridge + 0.5 - sg(xb)), 0.62, 0.62, 6)


def shingles(top, low, rows, n, seed, mats=('dach', 'dach', 'dach2', 'dach', 'dach3'), board=True):
    """Shingles over the slope between the edges `top` and `low` (two points each), a board under them."""
    rr = random.Random(seed)
    T, W = [Vector(p) for p in top], [Vector(p) for p in low]
    at = lambda e, u: e[0].lerp(e[1], min(max(u, 0.0), 1.0))
    nrm = (at(W, 0.5) - at(T, 0.5)).cross(W[1] - W[0]).normalized()
    if nrm.z < 0:
        nrm = -nrm
    for j in range(rows):
        v0, v1 = j / rows, (j + 1) / rows + 0.04
        o = 0.5 if j % 2 else 0.0
        nj = n if isinstance(n, int) else max(1, round(n[0] + (n[1] - n[0]) * (j + 0.5) / rows))
        for i in range(nj + (1 if o else 0)):
            u0, u1 = max(0.0, (i - o) / nj), min(1.0, (i + 1 - o) / nj)
            a, b_ = at(T, u0).lerp(at(W, u0), v0), at(T, u1).lerp(at(W, u1), v0)
            e = rr.uniform(-0.015, 0.03)
            c, d = at(T, u1).lerp(at(W, u1), v1 + e), at(T, u0).lerp(at(W, u0), v1 + e)
            up, th = nrm * rr.uniform(0.24, 0.36), nrm * 0.02
            fs = [(3, 2, 1, 0), (5, 4, 2, 3)] + ([(4, 1, 2)] if u1 > 0.999 else []) + ([(0, 5, 3)] if u0 < 0.001 else [])
            shell(rr.choice(mats), (a + th, b_ + th, c + up, d + up, c - nrm * 0.05, d - nrm * 0.05), fs, nrm)
    if board:
        hull('drewno', [p - nrm * k for p in T + W for k in (0.0, 0.25)])


def planks(x0, x1, foot, top, n, mats, seed, y=0.0, th=0.16):
    """Upright boards on the face y (outward -y) from `foot` to `top` (functions of x), each a little different."""
    rr = random.Random(seed)
    for i in range(n):
        a, b_ = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        if top((a + b_) / 2) - foot((a + b_) / 2) < 0.3:
            continue
        t = th + rr.uniform(0, 0.1)
        ga, gb = a + 0.035, b_ - 0.035
        hull(mats[(i * 3 + seed + rr.randrange(2)) % len(mats)], [(x, yy, z) for x in (ga, gb) for yy in (y - t, y + 0.05) for z in (foot(x), top(x))])


# ---------------------------------------------------------------- the farmhouse: its gabled porch wing faces the way in
HOUSE = (8.0, 29.5)
HX, HY = 15.0, 6.5       # half length, half depth of the ground floor (the upper one 0.8 out on every long side)


def bakery(x, y):
    """the bread oven on the west gable: a stone dome with its glowing mouth to the south, its own low chimney"""
    with place((x, y, 0)):
        rock('kamien', (0, 0, 0.9), (2.5, 2.3, 2.6), 71, 20, 0.45)
        boxr('k_dark', -1.5, 1.5, -2.9, -1.2, -0.3, 1.25)
        boxr('kamien2', -1.75, 1.75, -3.2, -1.3, 1.25, 1.5)
        prism('ogien', [(-0.62, 1.5), (0.62, 1.5), (0.62, 2.2), (0.3, 2.65), (-0.3, 2.65), (-0.62, 2.2)], 0.3, mtx((0, -1.98, 0)))
        for k in range(5):
            a0, a1 = math.pi * k / 5, math.pi * (k + 1) / 5
            hull('k_cieply' if k % 2 else 'kamien2', [(q * math.cos(a), yy, 1.95 + q * math.sin(a) * 1.05) for a in (a0 + 0.03, a1 - 0.03) for q in (0.66, 1.15) for yy in (-2.3, -1.3)])
        cyl('kamien', (0.2, 0.9, 2.6), 0.62, 3.2, 6, 0.5)
        cyl('k_dark', (0.2, 0.9, 5.7), 0.72, 0.35, 6)
        solid_cyl(0, -0.3, 2.4, -0.3, 3.4)
        lit((0, -3.2, 2.2), 60, 9)
    # the peel leaning on the dome
    beam('drewno', (x + 2.6, y - 2.9, 0.0), (x + 1.5, y - 1.4, 3.4), 0.13)


def farmhouse():
    with place((HOUSE[0], HOUSE[1], 0)):
        solid_box((-HX - 0.4, HX + 0.4), (-HY - 0.5, HY + 0.5), (-0.5, 17.5))
        solid_box((-5.2, 5.2), (-11.2, -6.5), (9.2, 19.0))
        solid_box((-5.3, 5.3), (-11.0, -6.6), (-0.6, 1.0))                 # the porch's floor and its step
        solid_box((-3.0, 3.0), (-12.9, -11.0), (-0.6, 0.55))
        # foot of field stones, plastered walls, the jettied floor
        boxr('fuga', -HX - 0.3, HX + 0.3, -HY - 0.3, HY + 0.3, -0.6, 2.2)
        for rz, w, d, n, seed in ((0, 2 * HX, HY, 30, 1), (math.pi / 2, 2 * HY, HX, 7, 2), (-math.pi / 2, 2 * HY, HX, 7, 3), (math.pi, 2 * HX, HY, 12, 4)):
            with place((0, 0, 0), rz=rz), place((0, -d - 0.28, 0)):
                stones(w + 0.6, -0.25, 2.2, n, seed, (lambda x, z: abs(x) < 4.8 and z < 1) if rz == 0 else None)
        boxr('tynk', -HX, HX, -HY, HY, 2.2, 9.4)
        boxr('belki', -HX - 0.35, HX + 0.35, -HY - 1.0, HY + 1.0, 9.4, 10.0)
        for k in range(10):                                               # the joists' ends under the jetty
            x = -HX + 0.7 + k * (2 * HX - 1.4) / 9
            if abs(x) > 5.5:
                boxr('drewno', x - 0.28, x + 0.28, -HY - 1.15, -HY, 8.95, 9.4)
        boxr('tynk', -HX, HX, -HY - 0.8, HY + 0.8, 10.0, 17.2)
        with place((0, -HY, 0)):                                          # the front below: two windows a side, the door
            for s in (-1, 1):
                framing(sorted((s * 14.7, s * 12.3, s * 9.1, s * 7.6, s * 4.4)), 2.2, 9.4, brace=[(0, 1)] if s < 0 else [(3, -1)])
                for x in (10.7, 6.0):
                    window(s * x, 5.9, 2.5, 3.2, flowers=True, seed=int(x) * (3 if s > 0 else 2))
            door((0, 1.0), 3.5, 6.9)
        with place((0, -HY - 0.8, 0)):                                    # the upper floor
            for s in (-1, 1):
                framing(sorted((s * 14.7, s * 12.2, s * 8.4, s * 5.4)), 10.0, 17.2, brace=[(0, 1), (2, -1)] if s < 0 else [(2, -1), (0, 1)])
                window(s * 10.3, 13.7, 2.5, 3.2, seed=5)
        for s in (-1, 1):                                                 # the gable ends
            with place((s * HX, 0, 0), rz=s * math.pi / 2):
                framing((-6.2, -2.3, 2.3, 6.2), 2.2, 9.4, brace=[(0, 1), (2, -1)])
                window(0, 5.9, 2.4, 3.2, flowers=s > 0, seed=21)
                framing((-7.0, -2.3, 2.3, 7.0), 10.0, 17.2, brace=[(0, 1), (2, -1)])
                window(0, 13.7, 2.4, 3.0, seed=22)
                prism('tynk2', [(-7.5, 17.0), (7.5, 17.0), (0, 26.9)], 0.5, mtx((0, 0.2, 0)))
                for x in (-3.4, 3.4):
                    boxr('belki', x - 0.27, x + 0.27, -0.22, 0.0, 17.2, 26.6 - 1.33 * abs(x))
                prism('okno', [(-0.7, 19.3), (0.7, 19.3), (0.7, 20.8), (0, 21.6), (-0.7, 20.8)], 0.2, mtx((0, -0.1, 0)))
                for t in (-1, 1):
                    beam('belki', (t * 0.85, -0.12, 19.0), (t * 0.85, -0.12, 21.0), 0.26)
                    beam('drewno', (0, -1.2, 27.3), (t * 9.0, -1.2, 15.3), 0.3, 0.75)
        with place((0, HY + 0.8, 0), rz=math.pi):                         # the back: plainer
            framing((-14.7, -9.5, -4.5, 0, 4.5, 9.5, 14.7), 10.0, 17.2, brace=[(0, 1), (5, -1)])
            for x in (-7.0, 7.0):
                window(x, 13.7, 2.4, 3.0, seed=23)
        with place((0, HY, 0), rz=math.pi):
            framing((-14.7, -9.5, -4.5, 1.2, 6.5, 14.7), 2.2, 9.4, brace=[(0, 1)])
            window(-7.0, 5.9, 2.4, 3.0, seed=24)
            door((-1.6, 0.6), 3.0, 6.4, hood=True)
        boxr('kamien2', -0.4, 3.6, HY + 0.2, HY + 1.7, -0.4, 0.6)
        # the porch wing: a stone floor, two stout posts, the best room over it, its gable of boards with a sheaf
        boxr('k_cieply', -5.3, 5.3, -11.0, -HY, -0.6, 0.98)
        with place((0, -11.0, 0)):
            stones(10.6, -0.25, 0.9, 9, 5)
        for x0, x1, y0, y1, zz in ((-3.0, 3.0, -12.9, -10.9, 0.55),):
            boxr('kamien2', x0, x1, y0, y1, -0.4, zz)
        for s in (-1, 1):
            hull('kamien', [(s * 4.55 + dx * q, -10.35 + dy * q, z) for dx in (-1, 1) for dy in (-1, 1) for q, z in ((0.72, 0.9), (0.6, 2.4))])
            beam('belki', (s * 4.55, -10.35, 2.3), (s * 4.55, -10.35, 9.4), 0.85)
            hull('belki', [(s * x, y, z) for x, z in ((4.2, 6.0), (4.2, 6.9), (1.9, 9.3), (1.0, 9.3)) for y in (-10.7, -10.05)])
            hull('belki', [(s * x, y, z) for y, z in ((-10.0, 6.6), (-10.0, 7.4), (-7.6, 9.3), (-8.4, 9.3)) for x in (4.3, 4.8)])
            # a low rail either side of the steps, its post bearing a lantern
            beam('belki', (s * 3.35, -11.2, 0.4), (s * 3.35, -11.2, 3.3), 0.5)
            box('belki', (s * 3.35, -11.2, 3.4), (0.8, 0.8, 0.2))
            lantern((s * 3.35, -11.2, 3.5), 0.8, energy=110)
            solid_cyl(s * 3.35, -11.2, 0.35, 0, 3.5)
            solid_cyl(s * 4.55, -10.35, 0.6, 0, 9.4)
        boxr('belki', -5.5, 5.5, -11.4, -HY, 9.3, 10.0)
        boxr('tynk', -5.0, 5.0, -11.0, -HY, 10.0, 17.4)
        with place((0, -11.0, 0)):
            framing((-4.75, -3.0, 3.0, 4.75), 10.0, 17.4)
            window(0, 13.8, 4.6, 3.6, flowers=True, shutters=True, seed=31)
            for x in (-1.15, 1.15):
                boxr('belki', x - 0.09, x + 0.09, -0.22, 0, 12.0, 15.6)
            planks(-5.0, 5.0, lambda x: 17.4, lambda x: 25.3 - 1.6 * abs(x), 8, ('stodola3', 'deski', 'stodola'), 3)
            sheaf_sign(0, 20.2)
            for t in (-1, 1):                                             # barge boards, their feet carved in a curl
                beam('belki', (0, -1.35, 26.0), (t * 6.5, -1.35, 15.6), 0.32, 0.85)
                cyl('belki', (t * 6.5, -1.55, 15.5), 0.62, 0.4, 7, None, (-math.pi / 2, 0, 0))
        for s in (-1, 1):
            with place((s * 5.0, -9.0, 0), rz=s * math.pi / 2):
                framing((-1.8, 2.2), 10.0, 17.4, brace=[(0, 1)])
        # the roofs
        thatch(HX + 1.4, 9.0, 9.0, 27.0, 15.2, 15.2, 4, 8, seed=1)
        with place((0, -5.75, 0), rz=math.pi / 2):
            thatch(6.8, 6.5, 6.5, 25.6, 15.2, 15.2, 4, 4, seed=2, sag=0.1)
        for s in (-1, 1):                                                 # a sleepy eyebrow in the thatch either side
            eyebrow(s * 10.6, -8.1, 18.4)
        chimney(9.6, 2.2)
        # on the porch: a bench, a churn, boots by the door, the cat
        boxr('deski', -4.4, -2.5, -8.2, -7.0, 2.35, 2.6)
        for y in (-8.0, -7.2):
            boxr('belki', -4.3, -2.6, y - 0.12, y + 0.12, 1.0, 2.35)
        cyl('deski2', (3.6, -7.6, 0.98), 0.62, 1.9, 8, 0.45)
        cyl('metal', (3.6, -7.6, 1.5), 0.61, 0.14, 8, 0.6)
        limb('drewno', (3.6, -7.6, 2.8), (3.6, -7.6, 4.2), 0.09, n=4)
        for k in (0, 1):
            hull('belki', [(2.4 + k * 0.45 + dx, -7.3 + dy, 0.98 + z) for dx in (-0.16, 0.16) for dy, z in ((0.25, 0), (-0.45, 0), (0.25, 0.8), (-0.05, 0.8), (-0.45, 0.22))])
        cat((-3.4, -7.6, 2.6), -0.6)
        # climbing roses on the wing's west post and corner
        rr = random.Random(12)
        for k in range(10):
            t = k / 9
            p = (-5.25 + (0.42 if k % 2 else -0.4) * (1 + 0.5 * t) + rr.uniform(-0.15, 0.15), -11.0 + rr.uniform(-0.3, 0.3), 0.6 + 15.2 * t)
            q = (1.15 - 0.3 * t) * rr.uniform(0.75, 1.15)
            rock('lisc' if k % 2 else 'lisc2', p, (q * 1.05, 0.8, 1.45), 300 + k, 9)
            for j in range(2):
                a = rr.uniform(math.pi * 0.85, math.pi * 1.7)
                rock('kwiat2' if (k + j) % 3 else 'kwiat3', (p[0] + 0.85 * q * math.cos(a), p[1] + 0.7 * q * math.sin(a), p[2] + rr.uniform(-0.4, 0.4)), (0.36, 0.36, 0.3), 340 + k * 2 + j, 6)
        # shrubs and tall flowers along the front, never a straight row
        for k, x in enumerate((-14.4, -12.6, -11.0, -8.8, -7.2, 7.0, 8.6, 10.6, 12.4, 14.2)):
            y = -HY - 1.4 - 0.35 * ((k * 3) % 4)
            rock('lisc' if k % 3 else 'lisc2', (x, y, 0.45), (1.05, 0.85, 0.75 + 0.12 * (k % 3)), 400 + k, 8)
            for j in range(2):
                rock(('kwiat', 'kwiat2', 'kwiat3')[(k + j) % 3], (x - 0.45 + 0.8 * j, y - 0.45, 0.95 + 0.25 * ((j + k) % 3)), (0.34, 0.34, 0.3), 430 + k * 3 + j, 6)
    bakery(-10.2, 32.5)


def door(at, w, h, hood=False):
    """An arched door of green boards in a stone surround on the face y = 0, its sill at height at[1]"""
    x, z = at
    top = lambda q: z + h - 1.3 + 1.3 * math.sqrt(max(0.0, 1 - (q / (w / 2)) ** 2))
    n = 6
    for k in range(n):
        a, b_ = -w / 2 + w * k / n + 0.03, -w / 2 + w * (k + 1) / n - 0.03
        hull('drzwi' if k % 2 else 'drzwi2', [(x + q, y, zz) for q in (a, b_) for y in (-0.2 - 0.04 * (k % 2), 0.05) for zz in (z, top(q))])
    for zz in (z + 1.4, z + h - 2.0):
        boxr('metal', x - w / 2 + 0.05, x + w / 2 - 0.5, -0.32, -0.2, zz - 0.13, zz + 0.13)
    cyl('zloto', (x + w / 2 - 0.55, -0.26, z + h * 0.45), 0.2, 0.16, 6, None, (math.pi / 2, 0, 0))
    for s in (-1, 1):
        for k in range(4):
            zz = z + (h - 1.3) * k / 4
            q = 0.5 + 0.2 * (k % 2)
            boxr('kamien2' if k % 2 else 'k_cieply', *sorted((x + s * w / 2, x + s * (w / 2 + q))), -0.38, 0.05, zz + 0.03, zz + (h - 1.3) / 4 - 0.03)
    for k in range(5):
        a0, a1 = math.pi * k / 5 + 0.02, math.pi * (k + 1) / 5 - 0.02
        hull('k_cieply' if k % 2 else 'kamien2', [(x + (w / 2 + o) * math.cos(a), y, z + h - 1.3 + (1.3 + o) * math.sin(a)) for a in (a0, a1) for o in (0.0, 0.62) for y in (-0.42, 0.05)])
    if hood:
        for s in (-1, 1):
            beam('belki', (x + s * 2.3, 0, z + h - 0.8), (x + s * 2.3, -1.9, z + h + 0.75), 0.28)
        shingles([(x - 2.8, 0, z + h + 2.1), (x + 2.8, 0, z + h + 2.1)], [(x - 2.8, -2.5, z + h + 0.8), (x + 2.8, -2.5, z + h + 0.8)], 2, 5, 9)


def sheaf_sign(x, z):
    """a carved, gilded sheaf of wheat on the gable: the farm's sign"""
    for k in range(7):
        a = (k - 3) * 0.27
        p, q = Vector((x + 0.1 * (k - 3), -0.36 - 0.02 * (k % 2), z - 0.1)), Vector((x + 2.1 * math.sin(a), -0.36 - 0.02 * (k % 2), z + 2.1 * math.cos(a)))
        beam('zloto', p, p.lerp(q, 0.62), 0.12, 0.16)
        m, d = p.lerp(q, 0.8), (q - p).normalized()
        u = Vector((d.z, 0, -d.x)) * 0.21
        hull('zloto', [m - d * 0.5, m + d * 0.55, m + u, m - u, m + Vector((0, -0.14, 0)), m + Vector((0, 0.1, 0))])
        beam('zloto', p, p + Vector((0.95 * math.sin(a * 0.8), 0, -1.25 * math.cos(a * 0.8))), 0.12, 0.16)
    boxr('kwiat2', x - 0.55, x + 0.55, -0.56, -0.2, z - 0.32, z + 0.05)


def eyebrow(x, y, z):
    """a low window under a swelling of the thatch"""
    arc = lambda w, h, zb, n=6: [(w * math.cos(math.pi * k / n), zb + h * math.sin(math.pi * k / n)) for k in range(n + 1)]
    prism('tynk2', arc(1.9, 2.3, z - 0.6), 1.6, mtx((x, y + 0.75, 0)))
    prism('okno', arc(1.25, 1.5, z), 0.2, mtx((x, y - 0.1, 0)))
    for s in (-1, 0, 1):
        boxr('belki', x + s * 0.62 - 0.08, x + s * 0.62 + 0.08, y - 0.3, y - 0.1, z, z + (1.5 if s == 0 else 1.2))
    boxr('belki', x - 1.7, x + 1.7, y - 0.45, y, z - 0.35, z)
    for k in range(5):
        a0, a1 = math.pi * k / 5, math.pi * (k + 1) / 5
        o = lambda q, e: (x + (1.95 + e) * math.cos(q), z - 0.5 + (2.25 + e) * math.sin(q))
        pts = []
        for q in (a0, a1):
            for e in (0.0, 0.95):
                px, pz = o(q, e)
                pts.append((px, y - 0.75, pz))
                pts.append((px, y + 1.4 + 1.7 * math.sin(q), pz - 0.12))
        hull(('strzecha', 'strzecha2')[k % 2], pts)
    lit((x, y - 1.6, z + 0.6), 30, 8)


def chimney(x, y):
    hull('fuga', [(x + sx * q, y + sy * q, z) for sx in (-1, 1) for sy in (-1, 1) for q, z in ((1.5, 19.0), (1.25, 32.0))])
    rr = random.Random(4)
    for j in range(5):
        z = 24.4 + j * 1.5
        for rz in range(4):
            if j < 2 and rz == 1:
                continue
            with place((x, y, 0), rz=rz * math.pi / 2), place((0, -1.5 + 0.25 * (z - 19) / 13, 0)):
                c, w = rr.uniform(-0.35, 0.35), rr.uniform(0.6, 0.95)
                boxr(rr.choice(('kamien', 'kamien2', 'k_cieply', 'k_dark')), c - w, c + w, -0.14, 0.1, z + 0.05, z + 1.4)
    boxr('kamien2', x - 1.6, x + 1.6, y - 1.6, y + 1.6, 32.0, 32.55)
    for k in (-1, 1):
        cyl('stodola3', (x + k * 0.6, y, 32.5), 0.5, 1.5, 7, 0.4)
    c = XF @ Vector((x, y, 34.2))
    FX.append(('smoke', (round(c.x, 1), round(c.y, 1), 34.2)))


def cat(c, rz):
    with place(c, rz=rz):
        blob('stodola3', (0, 0, 0.35), (0.62, 0.34, 0.35), 88, 8)
        rock('stodola3', (0.6, 0.1, 0.62), (0.27, 0.25, 0.25), 89, 8)
        for s in (-1, 1):
            hull('stodola3', [(0.55, 0.1 + s * 0.05, 0.75), (0.7, 0.1 + s * 0.05, 0.75), (0.6, 0.1 + s * 0.24, 0.7), (0.62, 0.1 + s * 0.17, 1.02)])
        limb('stodola3', (-0.5, 0.1, 0.2), (-0.6, 0.75, 0.12), 0.12, 0.07, 4)


# ---------------------------------------------------------------- the dovecote: the farm's landmark
TOWER = (-21.0, 22.5)
C8 = math.cos(math.pi / 8)


def octo(r, z, rot=0.0):
    return [(r * math.cos(rot + (i + 0.5) * math.pi / 4), r * math.sin(rot + (i + 0.5) * math.pi / 4), z) for i in range(8)]


def dove(c, rz, m='kura', s=1.0, wings=False):
    with place(c, rz=rz, s=s):
        hull(m, [(-0.5, 0, 0.32), (-0.1, 0.2, 0.28), (-0.1, -0.2, 0.28), (0.25, 0.17, 0.35), (0.25, -0.17, 0.35), (0, 0, 0.02), (0.1, 0, 0.5), (0.38, 0, 0.42)])
        hull(m, [(0.24, 0.1, 0.45), (0.24, -0.1, 0.45), (0.46, 0, 0.5), (0.3, 0, 0.76), (0.42, 0, 0.7)])
        hull('gont3' if m == 'kura' else m, [(-0.4, 0.09, 0.34), (-0.4, -0.09, 0.34), (-0.88, 0.14, 0.26), (-0.88, -0.14, 0.26), (-0.4, 0, 0.4)])


def dovecote():
    with place((TOWER[0], TOWER[1], 0)):
        for k in range(4):
            with place((0, 0, 0), rz=k * math.pi / 4):
                solid_box((-5.35, 5.35), (-2.3, 2.3), (-0.6, 24.5))
        # stone foot, tapering
        hull('k_dark', octo(6.5, -0.6) + octo(6.2, 0.5))
        hull('fuga', octo(5.75, 0.0) + octo(5.15, 9.6))
        for i in range(8):
            a = i * math.pi / 4
            for j in range(6):
                z = 0.5 + j * 1.5
                r = (5.75 - 0.6 * (z + 0.5) / 9.6)
                w = 2 * r * math.sin(math.pi / 8)
                with place((r * C8 * math.cos(a), r * C8 * math.sin(a), 0), rz=a + math.pi / 2):
                    if i == 7:                                 # the door's face (towards the yard)
                        continue
                    stones(w, z, z + 1.5, 1 if i in (1, 2, 3) else 2, i * 20 + j, out=0.14)
        # the plastered shaft in its timber
        hull('belki', octo(5.6, 9.4) + octo(5.6, 10.0))
        hull('tynk', octo(4.95, 10.0) + octo(4.5, 18.6))
        for p, q in zip(octo(5.05, 10.0), octo(4.6, 18.6)):
            beam('belki', p, q, 0.62)
        for i in range(8):
            a = i * math.pi / 4
            r0, r1 = 4.97 * C8, 4.52 * C8
            with place((r0 * math.cos(a), r0 * math.sin(a), 0), rz=a + math.pi / 2):
                if i % 2 == 0:
                    s = 1 if i % 4 else -1
                    hull('belki', [(s * x, y0 + dy, z) for x, y0, z in ((-1.5, 0.0, 10.0), (-0.9, 0.0, 10.0), (1.35, 0.42, 18.4), (0.75, 0.42, 18.4)) for dy in (-0.2, 0.1)])
                else:
                    with place((0, 0.2, 0)):
                        window(0, 14.3, 1.5, 2.8, shutters=i in (7, 5), seed=50 + i, flowers=i == 7)
        # brackets, the loft hanging out over the shaft, boarded, two rows of pigeon holes with landing boards
        for p, q in zip(octo(4.7, 16.0), octo(6.3, 18.7)):
            beam('belki', p, q, 0.5)
        hull('belki', octo(6.7, 18.5) + octo(6.7, 19.1))
        hull('stodola3', octo(6.25, 19.1) + octo(6.05, 25.6))
        for p, q in zip(octo(6.35, 19.1), octo(6.15, 25.6)):
            beam('belki', p, q, 0.55)
        rr = random.Random(9)
        for i in range(8):
            a = i * math.pi / 4
            with place((6.25 * C8 * math.cos(a), 6.25 * C8 * math.sin(a), 0), rz=a + math.pi / 2):
                for j, z in enumerate((19.9, 22.6)):
                    boxr('deski', -2.05, 2.05, -0.75, 0.2, z - 0.3, z - 0.05)
                    for x in (-1.1, 1.1):
                        prism('wnetrze2', [(x - 0.42, z), (x + 0.42, z), (x + 0.42, z + 0.95), (x, z + 1.45), (x - 0.42, z + 0.95)], 0.3, mtx((0, -0.02 + 0.03 * j, 0)))
                    if j == 0:
                        boxr('tynk', -0.4, 0.4, -0.08, 0.1, z + 0.05, z + 1.55)
        for k, (i, j, x) in enumerate(((7, 0, 1.2), (7, 1, -0.6), (6, 0, -1.1), (6, 1, 0.6), (5, 1, 1.2), (4, 0, 0.3))):
            a = i * math.pi / 4
            with place((6.25 * C8 * math.cos(a), 6.25 * C8 * math.sin(a), 0), rz=a + math.pi / 2):
                dove((x, -0.55, (19.85, 22.55)[j]), -math.pi / 2 + (k % 3 - 1) * 0.7, 'kura' if k % 4 else 'gont3')
        # the bell-cast cap
        z0, z1, z2 = 24.7, 28.0, 38.0
        E, F, H = octo(8.1, z0), octo(5.6, z1), octo(1.55, z2)
        for i in range(8):
            j = (i + 1) % 8
            shingles([F[i], F[j]], [E[i], E[j]], 2, 3, 60 + i, ('gont', 'gont2', 'gont3', 'gont'))
            shingles([H[i], H[j]], [F[i], F[j]], 5, (1, 4), 80 + i, ('gont', 'gont2', 'gont3', 'gont'), board=False)
        hull('gont2', octo(5.4, z1 - 0.15) + octo(1.45, z2))
        for p, q, r in zip(E, F, H):                                       # hips
            beam('gont2', Vector(p) + Vector((0, 0, 0.3)), Vector(q) + Vector((0, 0, 0.35)), 0.34)
            beam('gont2', Vector(q) + Vector((0, 0, 0.35)), Vector(r) + Vector((0, 0, 0.2)), 0.34)
        # the lantern turret, lit at dusk, and the running hare
        hull('belki', octo(1.9, z2 - 0.2) + octo(1.9, z2 + 0.25))
        cyl('ogien', (0, 0, z2 + 0.25), 0.72, 2.1, 6)
        for p in octo(1.45, z2 + 0.2)[::2] + octo(1.45, z2 + 0.2)[1::2]:
            beam('belki', p, (p[0], p[1], z2 + 2.5), 0.26)
        hull('belki', octo(1.75, z2 + 2.4) + octo(1.75, z2 + 2.7))
        hull('gont2', octo(2.5, z2 + 2.65) + octo(1.3, z2 + 4.0) + [(0, 0, z2 + 6.4)])
        limb('metal', (0, 0, z2 + 6.0), (0, 0, z2 + 7.5), 0.14, 0.1, 5)
        hare_vane(z2 + 7.4)
        lit((0, 0, z2 + 1.4), 220, 24)
        # the door towards the yard
        a = 7 * math.pi / 4
        with place((5.72 * C8 * math.cos(a), 5.72 * C8 * math.sin(a), 0), rz=a + math.pi / 2):
            door((0, 0.55), 2.7, 5.9)
            boxr('kamien2', -1.9, 1.9, -1.7, 0.4, -0.4, 0.55)
            solid_box((-1.9, 1.9), (-1.7, 0.4), (-0.5, 0.55))
            beam('belki', (2.6, -0.9, -0.4), (2.6, -0.9, 3.6), 0.4)
            box('belki', (2.6, -0.9, 3.7), (0.75, 0.75, 0.2))
            lantern((2.6, -0.9, 3.8), 0.75, energy=100)
            solid_cyl(2.6, -0.9, 0.35, -0.3, 3.8)
        # ivy up the west and the south of the stone
        for k in range(14):
            t = k / 13
            a = math.radians(225 + 34 * math.sin(k * 1.9) * (1 - 0.6 * t))
            r = 5.75 - 0.6 * t - 0.12
            rock(('lisc', 'korona', 'lisc2')[k % 3], (r * math.cos(a), r * math.sin(a), 0.4 + 12.0 * t), (1.0 - 0.35 * t, 1.0 - 0.35 * t, 1.0), 620 + k, 9)


def hare_vane(z):
    """a hare at full stretch, cut from sheet copper: the Meadows' own beast"""
    out = [(-2.0, 0.75), (-1.75, 1.15), (-1.1, 1.25), (-0.3, 1.0), (0.6, 1.15), (1.05, 1.5), (0.55, 2.05), (-0.25, 2.55), (0.0, 2.65), (0.95, 2.2),
           (1.4, 1.85), (1.85, 1.7), (2.05, 1.4), (1.6, 1.12), (1.25, 0.8), (2.1, 0.3), (2.6, 0.2), (2.55, 0.0), (1.9, 0.02), (0.75, 0.45), (-0.4, 0.3),
           (-1.0, 0.35), (-1.9, -0.15), (-2.6, -0.1), (-2.55, 0.12), (-1.85, 0.25)]
    prism('zloto', [(x * 0.95, z + y * 0.95) for x, y in out], 0.22, mtx((0, 0, 0), (0, 0, 0.35)))


# ---------------------------------------------------------------- the barn, turned to the yard
BARN = (45.5, 17.0)
BROT = math.radians(-50)
BW, BL = 10.0, 12.0


def barn():
    with place((BARN[0], BARN[1], 0), rz=BROT):
        ez, rz_ = 11.0, 26.0                                               # eaves, ridge
        sl = (rz_ - ez) / BW
        zh = 20.0                                                          # the half hip starts
        ow = 4.7
        arch = lambda q: 6.4 + 3.2 * math.sqrt(max(0.0, 1 - (q / ow) ** 2)) if abs(q) < ow else 0.0
        gab = lambda q: min(zh - 0.1, rz_ - sl * abs(q) - 0.25)
        solid_box((-BW - 0.3, -ow), (-BL - 0.3, BL + 0.3), (-0.6, 14.0))
        solid_box((ow, BW + 0.3), (-BL - 0.3, BL + 0.3), (-0.6, 14.0))
        solid_box((-ow, ow), (-6.0, BL + 0.3), (-0.6, 14.0))
        solid_box((-ow, ow), (-BL - 0.3, -6.0), (9.6, 14.0))
        # stone foot, the body behind the boards
        for s in (-1, 1):
            boxr('fuga', *sorted((s * ow, s * BW)), -BL, -BL + 1.0, -0.6, 4.2)
            boxr('stodola2', *sorted((s * ow, s * BW)), -BL + 0.12, -BL + 0.9, 4.2, 11.5)
            boxr('fuga', *sorted((s * (BW - 1.0), s * BW)), -BL, BL, -0.6, 4.2)
            boxr('stodola2', *sorted((s * (BW - 1.0), s * (BW - 0.12))), -BL, BL, 4.2, 11.0)
        for y, t in ((-BL + 0.5, 0.75), (BL - 0.5, 0.75)):
            hull('stodola2', [(q, y + d * t / 2, z) for d in (-1, 1) for q, z in ((-9.8, 11.0), (9.8, 11.0), (-3.9, zh), (3.9, zh))])
        boxr('fuga', -BW, BW, BL - 1.0, BL, -0.6, 4.2)
        boxr('stodola2', -BW, BW, BL - 0.9, BL - 0.12, 4.2, 11.0)
        # the threshing floor seen through the doorway: floor, back and side walls, a ceiling
        shell('wnetrze2', [(-ow - 0.2, -BL + 0.6, 0.1), (ow + 0.2, -BL + 0.6, 0.1), (ow + 0.2, -3.0, 0.1), (-ow - 0.2, -3.0, 0.1),
                           (-ow - 0.2, -BL + 0.6, 11.0), (ow + 0.2, -BL + 0.6, 11.0), (ow + 0.2, -3.0, 11.0), (-ow - 0.2, -3.0, 11.0)], ((2, 3, 7, 6),), (0, -1, 0))
        shell('wnetrze2', [(-ow - 0.2, -BL + 0.6, 0.1), (-ow - 0.2, -3.0, 0.1), (-ow - 0.2, -3.0, 11.0), (-ow - 0.2, -BL + 0.6, 11.0)], ((0, 1, 2, 3),), (1, 0, 0))
        shell('wnetrze2', [(ow + 0.2, -BL + 0.6, 0.1), (ow + 0.2, -3.0, 0.1), (ow + 0.2, -3.0, 11.0), (ow + 0.2, -BL + 0.6, 11.0)], ((0, 1, 2, 3),), (-1, 0, 0))
        shell('wnetrze2', [(-ow - 0.2, -BL + 0.6, 10.9), (ow + 0.2, -BL + 0.6, 10.9), (ow + 0.2, -3.0, 10.9), (-ow - 0.2, -3.0, 10.9)], ((0, 1, 2, 3),), (0, 0, -1))
        for k in range(6):
            a = -ow - 0.1 + (2 * ow + 0.2) * k / 6
            boxr(('deski', 'deski2')[k % 2], a + 0.03, a + (2 * ow + 0.2) / 6 - 0.03, -BL - 0.35, -3.0, -0.3, 0.2)
        rock('siano', (-1.6, -5.2, 0.6), (3.2, 2.4, 4.0), 91, 14, 0.2)
        rock('siano3', (2.2, -4.6, 0.5), (2.4, 1.8, 2.6), 92, 12, 0.2)
        rock('siano2', (-3.2, -7.2, 0.3), (1.5, 1.4, 1.2), 93, 10, 0.2)
        barrel((3.2, -8.2, 0.2))
        lantern((3.2, -8.2, 2.2), 0.95, energy=320)
        # boards of the front, over the arch and beside it
        planks(-BW, BW, lambda q: max(4.2, arch(q) + 0.1 if abs(q) < ow else 0), gab, 15, ('stodola', 'stodola3', 'stodola2'), 5, -BL)
        for s in (-1, 1):
            with place((s * (ow + BW) / 2, -BL, 0)):
                stones(BW - ow, 0.0, 4.2, 8, 95 + s)
            with place((s * BW, 0, 0), rz=s * math.pi / 2):
                stones(2 * BL, 0.0, 4.2, 14, 98 + s)
                planks(-BL, BL, lambda q: 4.2, lambda q: 11.0, 11, ('stodola', 'stodola3', 'stodola2'), 8 + s)
                for x in (-6.0, 5.0):
                    window(x, 7.6, 1.9, 2.3, shutters=False, seed=60, glow=s > 0)
            for y in (-BL, BL):
                beam('belki', (s * (BW - 0.1), y * 1.008, 3.9), (s * (BW - 0.1), y * 1.008, 11.2), 0.7)
        with place((0, BL, 0), rz=math.pi):
            stones(2 * BW, 0.0, 4.2, 11, 101)
            planks(-BW, BW, lambda q: 4.2, gab, 13, ('stodola2', 'stodola', 'stodola3'), 11)
            boxr('wnetrze2', -1.7, 1.7, -0.4, -0.1, 12.4, 16.2)
            for x in (-1.95, 1.95):
                boxr('belki', x - 0.25, x + 0.25, -0.5, 0, 12.1, 16.5)
            boxr('belki', -2.3, 2.3, -0.55, 0, 16.2, 16.7)
            rock('siano', (0, -0.3, 12.9), (1.6, 0.9, 0.9), 103, 10)
        # the arch of the doorway: a frame of bent timber on two stone jambs
        n = 8
        for k in range(n):
            a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
            hull('belki', [(q * math.cos(a), y, 6.4 + (q - ow + 3.2) * math.sin(a)) for a in (a0, a1) for q in (ow - 0.1, ow + 0.6) for y in (-BL - 0.5, -BL + 0.3)])
        for s in (-1, 1):
            beam('belki', (s * (ow + 0.25), -BL - 0.1, 1.4), (s * (ow + 0.25), -BL - 0.1, 6.5), 0.7, 0.8)
            hull('kamien2', [(s * (ow + 0.3) + dx * 0.6, -BL - 0.15 + dy * 0.6, z) for dx in (-1, 1) for dy in (-1, 1) for z in (-0.4, 1.5)])
        # the two leaves thrown open
        for s, turn in ((-1, math.radians(150)), (1, math.radians(128))):
            with place((s * (ow + 0.2), -BL - 0.55, 0), rz=-s * turn if s < 0 else turn):
                m = -s
                for k in range(5):
                    q0, q1 = k * 0.92 + 0.03, (k + 1) * 0.92 - 0.03
                    hull(('stodola3', 'stodola', 'stodola2')[k % 3], [(m * q, y, z) for q in (q0, q1) for y in (-0.14, 0.12) for z in (0.45, arch(ow - q) - 0.15)])
                for zz in (1.6, 5.4):
                    boxr('belki', *sorted((m * 0.05, m * 4.5)), -0.32, -0.14, zz, zz + 0.5)
                    boxr('belki', *sorted((m * 0.05, m * 4.5)), 0.12, 0.3, zz, zz + 0.5)
                solid_box(tuple(sorted((0, m * 4.6))), (-0.25, 0.25), (0.0, 9.0))
        # the loft's door full of hay
        boxr('wnetrze2', -1.9, 1.9, -BL - 0.3, -BL + 0.3, 12.6, 17.0)
        for s in (-1, 1):
            boxr('belki', s * 2.1 - 0.25, s * 2.1 + 0.25, -BL - 0.55, -BL, 12.3, 17.3)
        boxr('belki', -2.5, 2.5, -BL - 0.6, -BL, 17.0, 17.5)
        boxr('belki', -2.7, 2.7, -BL - 1.3, -BL, 12.0, 12.45)
        rock('siano', (-0.2, -BL - 0.4, 13.3), (1.8, 1.1, 1.5), 104, 12)
        rock('siano3', (0.9, -BL - 0.9, 12.8), (0.9, 0.7, 0.6), 105, 9)
        with place((2.4, -BL - 0.35, 0), rz=-0.5):
            for k in range(4):
                boxr(('stodola3', 'stodola')[k % 2], 0.05 + k * 0.9, 0.9 + k * 0.9, -0.2, 0.0, 12.7, 16.9)
            for zz in (13.4, 15.8):
                boxr('belki', 0.1, 3.5, -0.36, -0.2, zz, zz + 0.4)
        # the roof: steep shingled slopes, the gables' heads hipped, moss on it
        ex, ez2 = BW + 1.7, ez - sl * 1.7
        gy = BL + 1.4
        ry = 8.0
        mats = ('dach', 'dach2', 'dach3', 'dach', 'dach2', 'dach3', 'dach', 'mech')
        for s in (-1, 1):
            shingles([(s * 4.0, -gy, zh), (s * 4.0, gy, zh)], [(s * ex, -gy, ez2), (s * ex, gy, ez2)], 5, 7, 110 + s, mats)
            shingles([(0, -ry, rz_), (0, ry, rz_)], [(s * 4.0, -gy, zh), (s * 4.0, gy, zh)], 3, (5, 8), 115 + s, mats)
            shingles([(0.25, s * ry, rz_), (-0.25, s * ry, rz_)], [(4.0, s * gy, zh), (-4.0, s * gy, zh)], 3, (1, 4), 120 + s, mats)
            for t in (-1, 1):
                beam('belki', (s * 4.0, t * (gy + 0.05), zh - 0.15), (s * ex, t * (gy + 0.05), ez2 - 0.15), 0.3, 0.75)
                beam('dach2', (0, t * ry, rz_ + 0.35), (s * 4.0, t * gy, zh + 0.4), 0.45)
            beam('belki', (-4.0, s * (gy + 0.02), zh - 0.2), (4.0, s * (gy + 0.02), zh - 0.2), 0.4)
        for k in range(5):
            limb('dach2', (0, -ry - 0.2 + k * (2 * ry + 0.4) / 5, rz_ + 0.35), (0, -ry - 0.2 + (k + 1) * (2 * ry + 0.4) / 5, rz_ + 0.35), 0.55, n=6)
        # a hayrack and bales along its south side, a grindstone; a ladder on the wall
        for k, (x, y, z, r) in enumerate(((BW + 1.6, -7.2, 0, 1.6), (BW + 1.7, -4.4, 0, 1.5), (BW + 1.6, -5.8, 1.3, 1.62), (BW + 1.6, -1.6, 0, 1.55))):
            square_bale((x, y, z), r)
        solid_box((BW, BW + 2.6), (-8.6, -0.2), (-0.3, 1.8))
        with place((BW + 0.45, 7.0, 0), rz=math.pi / 2, rx=0.16):
            for sx in (-0.75, 0.75):
                beam('deski', (sx, -1.7, -0.2), (sx, -1.7, 9.4), 0.22)
            for k in range(8):
                beam('deski', (-0.75, -1.7, 0.9 + k * 1.05), (0.75, -1.7, 0.9 + k * 1.05), 0.16)


def square_bale(c, rz):
    with place(c, rz=rz):
        boxr('siano3', -1.25, 1.25, -0.75, 0.75, 0, 1.3)
        for x in (-0.6, 0.6):
            boxr('lina', x - 0.06, x + 0.06, -0.79, 0.79, -0.01, 1.34)


def barrel(c, h=2.0, r=0.85):
    x, y, z = c
    pts = []
    for zz, k in ((0, 0.82), (h * 0.35, 1.0), (h * 0.65, 1.0), (h, 0.82)):
        pts += [(x + r * k * math.cos(2 * math.pi * i / 8), y + r * k * math.sin(2 * math.pi * i / 8), z + zz) for i in range(8)]
    hull('beczka', pts)
    for zz in (h * 0.14, h * 0.78):
        q = r * (0.82 + 0.18 * min(1.0, min(zz + 0.07, h - zz - 0.07) / (h * 0.35))) + 0.05
        hull('metal', [(x + q * math.cos(2 * math.pi * i / 8), y + q * math.sin(2 * math.pi * i / 8), z + zz + d) for i in range(8) for d in (0, 0.15)])
    cyl('deski', (x, y, z + h - 0.02), r * 0.7, 0.05, 8)


def sack(c, s=1.0, rot=0.0, m='worek', seed=0):
    rr = random.Random(seed + 7)
    with place(c, rz=rot):
        pts = []
        for zz, rad in ((0.0, 0.66), (0.45, 0.84), (1.05, 0.72), (1.5, 0.36)):
            for k in range(7):
                a = 2 * math.pi * k / 7
                q = rad * rr.uniform(0.93, 1.06) * s
                pts.append((q * math.cos(a) * 1.1, q * math.sin(a) * 0.92, zz * s))
        hull(m, pts)
        cyl('lina', (0, 0, 1.45 * s), 0.3 * s, 0.16 * s, 6)
        cyl(m, (0, 0, 1.58 * s), 0.22 * s, 0.42 * s, 6, 0.44 * s)


# ---------------------------------------------------------------- the granary on its staddle stones
GRANARY = (54.0, -12.5)


def granary():
    with place((GRANARY[0], GRANARY[1], 0), rz=-math.pi / 2 + 0.12):
        hx, hy, zf = 4.4, 3.5, 2.2
        solid_box((-hx - 0.2, hx + 0.2), (-hy - 0.2, hy + 0.2), (zf - 0.3, zf + 8.0))
        solid_box((-1.5, 1.5), (-hy - 3.2, -hy), (0.0, zf), 'ramp')
        for x in (-3.5, 0, 3.5):
            for y in (-2.7, 2.7):
                cyl('kamien', (x, y, -0.4), 0.66, 1.75, 7, 0.42)
                cyl('kamien2', (x, y, 1.3), 0.6, 0.45, 8, 1.0)
                solid_cyl(x, y, 0.7, -0.4, zf - 0.3)
        for y in (-2.7, 2.7):
            boxr('belki', -hx - 0.4, hx + 0.4, y - 0.3, y + 0.3, 1.72, 2.2)
        boxr('deski2', -hx - 0.2, hx + 0.2, -hy - 0.25, hy + 0.25, zf, zf + 0.3)
        zt = zf + 5.6
        for rz, w, d in ((0, hx, hy), (math.pi / 2, hy, hx), (math.pi, hx, hy), (-math.pi / 2, hy, hx)):
            with place((0, 0, 0), rz=rz), place((0, -d, 0)):
                for k in range(4):
                    boxr(('deski', 'deski2', 'stodola3')[(k + int(rz * 2)) % 3], -w, w, -0.06 * (k % 2) - 0.08, 0.3, zf + 0.3 + k * 1.32, zf + 1.6 + k * 1.32)
                for s in (-1, 1):
                    boxr('belki', s * w - 0.3, s * w + 0.3, -0.3, 0.3, zf + 0.2, zt)
                boxr('belki', -w - 0.3, w + 0.3, -0.34, 0.3, zt - 0.1, zt + 0.35)
        for s in (-1, 1):
            hull('deski', [(s * hx + dx, y, z) for dx in (-0.2, 0.15) for y, z in ((-hy, zt + 0.3), (hy, zt + 0.3), (0, zt + 5.3))])
            with place((s * hx, 0, 0), rz=s * math.pi / 2):
                for x in (-1.6, 0, 1.6):
                    boxr('stodola3', x - 0.12, x + 0.12, -0.26, -0.1, zt + 0.3, zt + 5.0 - 1.45 * abs(x))
        with place((0, -hy - 0.1, 0)):
            door((0, zf + 0.3), 2.5, 4.7)
        for k in range(3):
            boxr('kamien' if k % 2 else 'kamien2', -1.7, 1.7, -hy - 3.3 + k * 0.95, -hy - 0.9, -0.3, 0.62 + k * 0.62)
        thatch(hx + 1.1, hy + 1.5, hy + 1.5, zt + 5.6, zt - 1.2, zt - 1.2, 3, 5, seed=4, sag=0.25)
    for k, (x, y, s) in enumerate(((47.2, -9.4, 1.0), (46.2, -10.6, 0.9))):
        sack((x, y, 0), s, k * 1.3, 'worek' if k % 2 else 'worek2', k)


# ---------------------------------------------------------------- fences
def spline(pts, step):
    """points along a smooth line through `pts`, about `step` apart"""
    P = [Vector((*p, 0)) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    fine = []
    for i in range(1, len(P) - 2):
        for k in range(12):
            t = k / 12
            a, b_, c, d = P[i - 1:i + 3]
            fine.append(0.5 * (2 * b_ + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    fine.append(P[-2])
    cum = [0.0]
    for p, q in zip(fine, fine[1:]):
        cum.append(cum[-1] + (q - p).length)
    n = max(1, round(cum[-1] / step))
    out, i = [], 0
    for k in range(n + 1):
        s = cum[-1] * k / n
        while i < len(cum) - 2 and cum[i + 1] < s:
            i += 1
        t = (s - cum[i]) / max(1e-9, cum[i + 1] - cum[i])
        q = fine[i].lerp(fine[i + 1], min(1.0, max(0.0, t)))
        out.append((q.x, q.y))
    return out


def rails(pts, seed, step=6.0, h=2.9, gaps=(), broken=(), smooth=True):
    """A farm fence of split rails between round posts, no two alike: the upper rail lies on the posts' tops, nothing stands
    over it. `gaps`: (x, y, r) bays left out whole; `broken`: bays without rails."""
    rr = random.Random(seed)
    if smooth:
        ps = spline(pts, step)
    else:
        ps = [pts[0]]
        for a, b_ in zip(pts, pts[1:]):
            n = max(1, round(math.dist(a, b_) / step))
            ps += [(a[0] + (b_[0] - a[0]) * k / n + (rr.uniform(-0.3, 0.3) if k < n else 0), a[1] + (b_[1] - a[1]) * k / n + (rr.uniform(-0.3, 0.3) if k < n else 0)) for k in range(1, n + 1)]
    hs = [h + rr.uniform(-0.16, 0.16) for _ in ps]
    off = lambda q: any(math.dist(q, g[:2]) < g[2] for g in gaps)
    opened = lambda q: off(q) or any(math.dist(q, g[:2]) < g[2] for g in broken)
    mids = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(ps, ps[1:])]
    for i, (x, y) in enumerate(ps):
        near = [m for m in mids[max(0, i - 1):i + 1]]
        if near and all(off(m) for m in near):
            continue
        limb('belki', (x, y, -0.5), (x + rr.uniform(-0.08, 0.08), y + rr.uniform(-0.08, 0.08), hs[i]), 0.36, 0.3, 4)
    for i, (p, q) in enumerate(zip(ps, ps[1:])):
        if opened(mids[i]):
            continue
        d = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized() * 0.32
        for z in (0.06, -1.35):
            a, b_ = Vector((*p, hs[i] + z)), Vector((*q, hs[i + 1] + z))
            beam(rr.choice(('drewno', 'deski2', 'drewno')), a - d + Vector((0, 0, rr.uniform(-0.06, 0.06))), b_ + d + Vector((0, 0, rr.uniform(-0.06, 0.06))), rr.uniform(0.24, 0.32), rr.uniform(0.28, 0.4))
        L = math.dist(p, q)
        with place((*mids[i], 0), rz=math.atan2(q[1] - p[1], q[0] - p[0])):
            solid_box((-L / 2, L / 2), (-0.3, 0.3), (-0.3, round(h, 1)))


def wattle(pts, seed, h=2.3, gaps=(), step=3.1):
    """a low fence of woven willow: stakes and wavy bands of withies"""
    rr = random.Random(seed)
    ps = spline(pts, step)
    mids = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(ps, ps[1:])]
    off = lambda q: any(math.dist(q, g[:2]) < g[2] for g in gaps)
    for i, (x, y) in enumerate(ps):
        near = mids[max(0, i - 1):i + 1]
        if not all(off(m) for m in near):
            limb('kora', (x, y, -0.4), (x, y, h + rr.uniform(0.0, 0.3)), 0.16, 0.12, 4)
    for i, (p, q) in enumerate(zip(ps, ps[1:])):
        if off(mids[i]):
            continue
        n = Vector((-(q[1] - p[1]), q[0] - p[0], 0)).normalized()
        for k in range(3):
            z = 0.28 + k * (h - 0.35) / 3
            o = n * 0.13 * (1 if (i + k) % 2 else -1)
            hull('wiklina' if (k + i) % 2 else 'ul2', [Vector((*e, z + dz)) + o + n * dn for e in (p, q) for dz in (0, (h - 0.3) / 3 - 0.07) for dn in (-0.07, 0.07)])
        L = math.dist(p, q)
        with place((*mids[i], 0), rz=math.atan2(q[1] - p[1], q[0] - p[0])):
            solid_box((-L / 2, L / 2), (-0.25, 0.25), (-0.3, h))


# ---------------------------------------------------------------- animals
def hen(x, y, rz, k):
    m = 'kura2' if k % 3 == 1 else 'kura'
    with place((x, y, 0.1), rz=rz):
        hull(m, ((-0.55, 0, 0.75), (-0.3, 0.28, 0.5), (-0.3, -0.28, 0.5), (0.25, 0.26, 0.5), (0.25, -0.26, 0.5), (0, 0.2, 0.28), (0, -0.2, 0.28), (0.42, 0, 0.75), (-0.1, 0, 0.88)))
        hull(m, ((0.3, 0.12, 0.65), (0.3, -0.12, 0.65), (0.42, 0.1, 1.05), (0.42, -0.1, 1.05), (0.62, 0.0, 1.12), (0.45, 0, 1.2)))
        hull(m, ((-0.45, 0.1, 0.72), (-0.45, -0.1, 0.72), (-0.85, 0, 1.15), (-0.7, 0, 0.7), (-0.6, 0, 1.05)))
        hull('dziob', ((0.58, 0.05, 1.0), (0.58, -0.05, 1.0), (0.78, 0, 0.98), (0.6, 0, 1.08)))
        hull('grzebien', ((0.4, 0.03, 1.15), (0.4, -0.03, 1.15), (0.6, 0, 1.12), (0.48, 0, 1.34)))
        for s in (-1, 1):
            beam('dziob', (0.03, s * 0.12, 0.35), (0.06, s * 0.13, -0.12), 0.08)


def pig(x, y, rz, s, seed, lie=False):
    with place((x, y, 0.02 if not lie else -0.5 * s), rz=rz, s=s):
        blob('swinia', (0, 0, 1.3), (1.5, 0.82, 0.8), seed, 14)
        blob('swinia', (1.35, 0, 1.4), (0.62, 0.52, 0.55), seed + 1, 10)
        limb('swinia2', (1.8, 0, 1.25), (2.12, 0, 1.18), 0.28, 0.27, 6)
        for q in (-1, 1):
            hull('swinia2', [(1.25, q * 0.3, 1.75), (1.6, q * 0.3, 1.78), (1.35, q * 0.5, 1.6), (1.62, q * 0.46, 2.12)])
            box('pysk', (1.77, q * 0.27, 1.6), (0.1, 0.1, 0.1))
            for dx in (-0.85, 0.8):
                limb('swinia2', (dx, q * 0.42, 1.0), (dx, q * 0.42, -0.15 if not lie else 0.45), 0.24, 0.17, 5)
        limb('swinia2', (-1.4, 0, 1.6), (-1.75, 0.15, 1.85), 0.08, 0.05, 4)


def sheep(x, y, rz, seed, graze=False):
    with place((x, y, 0), rz=rz):
        for k, (px, pz, q) in enumerate(((-0.75, 1.55, 0.85), (0.05, 1.68, 0.95), (0.8, 1.6, 0.8))):
            rock('welna', (px, 0, pz), (q, 0.88, 0.8), seed + k, 9)
        hx, hz = (1.75, 0.75) if graze else (1.75, 2.2)
        blob('pysk', (hx, 0, hz), (0.46, 0.27, 0.32), seed + 5, 9, (0, 0.9 if graze else 0.3, 0))
        limb('pysk', (1.2, 0, 1.7), (hx - 0.1, 0, hz + 0.1), 0.3, 0.24, 5)
        rock('welna', (hx - 0.18, 0, hz + 0.3), (0.33, 0.3, 0.24), seed + 6, 7)
        for q in (-1, 1):
            hull('pysk', [(hx - 0.2, q * 0.2, hz + 0.12), (hx - 0.05, q * 0.2, hz + 0.14), (hx - 0.12, q * 0.58, hz - 0.02), (hx - 0.12, q * 0.35, hz + 0.24)])
            for dx in (-0.8, 0.75):
                limb('pysk', (dx, q * 0.42, 1.1), (dx, q * 0.42, -0.12), 0.17, 0.14, 4)


# ---------------------------------------------------------------- the yard and what stands round it
WELL = (25.5, -14.5)


def well():
    with place((WELL[0], WELL[1], 0), rz=0.35):
        cyl('fuga', (0, 0, -0.4), 2.15, 2.9, 12, 2.05)
        rr = random.Random(6)
        for j in range(3):
            for k in range(7):
                a = 2 * math.pi * (k + 0.5 * (j % 2)) / 7
                w = 0.78
                pts = [((2.0 + o) * math.cos(a + q), (2.0 + o) * math.sin(a + q), 0.0 + j * 0.82 + z) for q in (-0.41, 0.41) for z in (0.05, 0.77) for o in (-0.1, rr.uniform(0.28, 0.42))]
                hull(rr.choice(('kamien', 'kamien2', 'k_cieply', 'k_dark')), pts)
        for k in range(8):                                                # the rim
            a0, a1 = 2 * math.pi * k / 8 + 0.03, 2 * math.pi * (k + 1) / 8 - 0.03
            hull('kamien2' if k % 2 else 'k_cieply', [(q * math.cos(a), q * math.sin(a), z) for a in (a0, a1) for q in (1.45, 2.55) for z in (2.45, 2.85)])
        cyl('woda', (0, 0, 2.3), 1.55, 0.22, 10)
        # four posts under a little shingled roof, the windlass between them, the rope wound on it
        for sx in (-1, 1):
            for sy in (-1, 1):
                beam('belki', (sx * 2.05, sy * 1.5, -0.3), (sx * 1.85, sy * 1.3, 6.9), 0.4)
            beam('belki', (sx * 1.98, -1.4, 4.3), (sx * 1.98, 1.4, 4.3), 0.4)
        limb('drewno', (-2.3, 0, 4.55), (2.3, 0, 4.55), 0.3, n=6)
        limb('lina', (-0.8, 0, 4.55), (0.8, 0, 4.55), 0.5, n=7)
        beam('metal', (2.4, 0, 4.55), (2.4, 0.75, 3.95), 0.16)
        beam('metal', (2.3, 0.75, 3.95), (2.95, 0.75, 3.95), 0.16)
        for s in (-1, 1):
            shingles([(-0.9, 0, 9.3), (0.9, 0, 9.3)], [(-2.9, s * 2.5, 6.5), (2.9, s * 2.5, 6.5)], 3, (2, 5), 40 + s)
            shingles([(s * 0.9, -0.05, 9.3), (s * 0.9, 0.05, 9.3)], [(s * 2.9, -2.5, 6.5), (s * 2.9, 2.5, 6.5)], 3, (1, 4), 44 + s)
        limb('dach2', (-1.05, 0, 9.35), (1.05, 0, 9.35), 0.3, n=5)
        bucket(0.6, -1.95, 2.85)
        solid_cyl(0, 0, 2.6, -0.3, 2.85)
        solid_box((-2.9, 2.9), (-2.4, 2.4), (6.4, 8.6))
    # the trough by it, a mossy hollowed log
    with place((WELL[0] - 0.4, WELL[1] - 4.7, 0), rz=0.12):
        hull('drewno', [(sx * 2.3, sy * q, z) for sx in (-1, 1) for sy in (-1, 1) for q, z in ((0.55, -0.2), (0.8, 0.5), (0.72, 1.25))])
        boxr('woda', -2.05, 2.05, -0.5, 0.5, 1.2, 1.29)
        solid_box((-2.3, 2.3), (-0.8, 0.8), (-0.3, 1.25))


def bucket(x, y, z):
    cyl('deski2', (x, y, z), 0.42, 0.85, 8, 0.54)
    cyl('metal', (x, y, z + 0.5), 0.52, 0.12, 8, 0.54)
    cyl('woda', (x, y, z + 0.8), 0.46, 0.06, 8)


def wheel(c, r, rz):
    M = mtx(c, (0, 0, rz))
    n = 10
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        hull('drewno', [(q * math.cos(a), y, q * math.sin(a)) for a in (a0, a1) for q in (r, r - 0.3) for y in (-0.16, 0.16)], M)
    for i in range(7):
        a = 2 * math.pi * i / 7
        beam('deski', M @ Vector((0.2 * math.cos(a), 0, 0.2 * math.sin(a))), M @ Vector(((r - 0.2) * math.cos(a), 0, (r - 0.2) * math.sin(a))), 0.17)
    hull('belki', [(0.36 * math.cos(k * 1.05), y, 0.36 * math.sin(k * 1.05)) for k in range(6) for y in (-0.32, 0.32)], M)


def cart(x, y, rz):
    """the hay wain: two wheels, boards and ladder sides, its shafts resting on a block"""
    with place((x, y, 0), rz=rz):
        for sy in (-1, 1):
            wheel((0.0, sy * 1.95, 1.62), 1.62, 0)
            for zz in (2.55, 3.55):
                boxr('drewno', -3.3, 3.3, sy * 1.5 - 0.12, sy * 1.5 + 0.12, zz, zz + 0.32)
            for k in range(5):
                boxr('belki', -3.1 + k * 1.5, -2.86 + k * 1.5, sy * 1.5 - 0.1, sy * 1.5 + 0.1, 2.1, 3.6)
            beam('drewno', (2.6, sy * 0.95, 2.0), (6.6, sy * 0.8, 1.32), 0.3)
        limb('belki', (0, -1.95, 1.62), (0, 1.95, 1.62), 0.18)
        boxr('deski', -3.2, 3.2, -1.45, 1.45, 2.0, 2.3)
        boxr('belki', -2.6, 2.6, -0.3, 0.3, 1.62, 2.0)
        cyl('sloj', (6.0, 0, -0.1), 0.95, 1.2, 8)
        rock('siano', (-0.9, 0, 3.5), (2.7, 1.9, 1.9), 401, 14, 0.6)
        rock('siano3', (1.4, 0.1, 3.2), (2.0, 1.7, 1.4), 402, 12, 0.6)
        rock('siano2', (-0.2, 0.2, 4.8), (1.7, 1.3, 0.9), 403, 10)
        beam('drewno', (0.4, -0.9, 4.2), (1.7, -1.5, 7.4), 0.13)
        for k in (-1, 0, 1):
            beam('metal', (0.42 + 0.0, -0.9 + 0.12 * k, 4.3), (0.15, -0.8 + 0.2 * k, 3.6), 0.07)
        solid_box((-3.4, 3.4), (-2.1, 2.1), (-0.3, 4.6))
        solid_cyl(6.0, 0, 1.0, -0.3, 1.2)


def pinwheel(x, y, h, rz, mats, seed):
    """a whirligig on a pole by the path: five painted boards whispering in the wind"""
    beam('drewno', (x, y, -0.5), (x, y, h + 0.15), 0.34)
    with place((x, y, h), rz=rz):
        limb('belki', (0, 0, 0), (0, -0.62, 0), 0.16, n=5)
        for k in range(5):
            a = 2 * math.pi * k / 5 + seed
            u, w = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
            c = Vector((0, -0.5, 0))
            hull(mats[k % len(mats)], [c + u * 0.2 + w * 0.1, c + u * 0.2 - w * 0.1, c + u * 1.7 + w * 0.62 + Vector((0, -0.16, 0)), c + u * 1.85 - w * 0.12 + Vector((0, 0.1, 0)),
                                       c + u * 0.2 + Vector((0, 0.08, 0)), c + u * 1.7 + w * 0.6 + Vector((0, -0.06, 0)), c + u * 1.85 - w * 0.12 + Vector((0, 0.2, 0))])
        cyl('zloto', (0, -0.55, 0), 0.24, 0.2, 6, 0.12, (math.pi / 2, 0, 0))
    solid_cyl(x, y, 0.3, -0.3, h)


def rose_arch():
    """the way in: an arch of bent ash poles under climbing roses, a lantern on a post either side"""
    cx, cy, r, z0 = 2.8, -24.5, 6.2, 6.0
    rr = random.Random(77)
    n = 7
    for dy in (-0.75, 0.75):
        for s in (-1, 1):
            beam('belki', (cx + s * r, cy + dy, -0.5), (cx + s * r, cy + dy, z0 + 0.1), 0.42)
        for k in range(n):
            a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
            limb('drewno', (cx + r * math.cos(a0), cy + dy, z0 + 0.82 * r * math.sin(a0)), (cx + r * math.cos(a1), cy + dy, z0 + 0.82 * r * math.sin(a1)), 0.2, n=5)
    pts = [(cx + s * r, cy, 0.7 + k * 1.25) for s in (-1, 1) for k in range(4)]
    pts = [(a, b_, 0.6 + (c - 0.7) * 1.3) for a, b_, c in pts] + [(cx + r * math.cos(math.pi * k / 11), cy, z0 + 0.82 * r * math.sin(math.pi * k / 11)) for k in range(12)]
    for k, p in enumerate(pts):
        q = rr.uniform(0.85, 1.25)
        rock(('lisc', 'lisc2', 'korona2')[k % 3], (p[0] + rr.uniform(-0.25, 0.25), p[1] + rr.uniform(-0.2, 0.2), p[2]), (q * 1.15, 1.25, q * 1.1), 700 + k, 9)
        for j in range(2):
            s = -1 if (j + k) % 3 else 1
            a = rr.uniform(0, 6.28)
            rock('kwiat2' if (k + j) % 4 else 'kwiat3', (p[0] + 0.45 * q * math.cos(a), p[1] + s * 0.95, p[2] + 0.45 * q * math.sin(a)), (0.46, 0.34, 0.44), 740 + 3 * k + j, 6)
    for s in (-1, 1):
        solid_box((cx + s * r - 0.8, cx + s * r + 0.8), (cy - 1.1, cy + 1.1), (-0.4, 6.0))
        lamp_post(cx + s * (r + 3.0), cy - 1.6, 4.8)


def yard():
    rr = random.Random(31)

    def tone(x, y, q):
        for k, (a, b_) in enumerate(zip(PATH, PATH[1:])):                 # wheel ruts down the path and into the yard
            if abs(abs(capsule(x, y, a, b_, 0)) - 1.7) < 0.75:
                return 'sciezka'
        v = math.sin(x * 0.31 + 0.7) + math.sin(y * 0.37 + x * 0.12) + (q - 0.5) * 1.5
        return 'klepisko2' if v > 0.85 else ('sciezka' if v < -1.15 else 'klepisko')
    sheet(worn, (-36, 54, -64, 48), 3.3, tone, 5)
    rim(worn, (-20, 30, -62, 20), 36, 8, -0.6, 0.55)
    # trodden-in stones: the walk to the porch, a few in the path
    for k in range(13):
        pebble(8 + rr.uniform(-1.5, 1.5) + (1.1 if k % 2 else -1.1), 15.6 - k * 1.0, rr.uniform(0.7, 1.05), rr)
    for k in range(6):
        pebble(rr.uniform(-14, 22), rr.uniform(-18, 10), rr.uniform(0.45, 0.7), rr, up=0.1)
    for k in range(7):
        y = -58 + k * 5.2
        pebble(1.2 + rr.uniform(-2.8, 2.8) + 1.2 * math.sin(y * 0.1), y, rr.uniform(0.45, 0.8), rr)
    for k in range(8):                                                    # straw trodden into the yard before the barn
        x, y = rr.uniform(17, 31), rr.uniform(-6, 8)
        a = rr.uniform(0, 3.1)
        leaf('siano', ((x, y, 0.24), (x + 0.9 * math.cos(a), y + 0.9 * math.sin(a), 0.24), (x + 0.5 * math.cos(a) - 0.16 * math.sin(a), y + 0.5 * math.sin(a) + 0.16 * math.cos(a), 0.25)))
    well()
    cart(35.5, -10.5, math.radians(-160))
    lamp_post(-15.5, 9.5, 5.2)
    lamp_post(23.6, 8.8, 5.2)
    lamp_post(45.5, -4.2, 4.8)
    for x, y, h, rz, c, s in ((-5.6, -36.5, 6.4, 0.25, ('szmata2', 'kwiat', 'plotno'), 0.3), (8.8, -47.0, 6.0, -0.3, ('szmata', 'plotno', 'kwiat'), 0.8),
                              (-6.6, -55.5, 5.6, 0.2, ('okiennice', 'kwiat', 'szmata2'), 0.1)):
        pinwheel(x, y, h, rz, c, s)
    # firewood stacked against the house, the chopping block with its axe
    with place((24.35, 27.5, 0), rz=math.pi / 2):
        for j in range(3):
            for k in range(6 - j % 2):
                x = -3.4 + k * 1.36 + 0.68 * (j % 2)
                limb(('sloj', 'kora', 'sloj')[(k + j) % 3], (x, -1.0 - 0.12 * ((k * 3 + j) % 3), 0.55 + j * 1.14), (x, 0.9, 0.55 + j * 1.14), 0.67, 0.67, 6)
        for x in (-4.35, 4.15):
            beam('belki', (x, 0, -0.3), (x, 0, 4.9), 0.3)
        shingles([(-4.8, 1.0, 6.2), (4.6, 1.0, 6.2)], [(-4.8, -1.5, 4.9), (4.6, -1.5, 4.9)], 2, 6, 77)
        solid_box((-4.6, 4.4), (-1.3, 1.0), (-0.3, 5.4))
    with place((18.6, 17.4, 0), rz=0.4):
        cyl('sloj', (0, 0, -0.2), 0.95, 1.5, 8, 0.88)
        beam('deski', (0.1, 0, 1.45), (1.35, 0.1, 2.65), 0.17)
        hull('metal', [(0.0 + dx, dy, 1.62 + dz) for dx, dz in ((-0.32, -0.42), (0.05, -0.5), (0.22, 0.12), (-0.05, 0.16)) for dy in (-0.05, 0.05)])
        for k, (x, y, a) in enumerate(((1.6, -1.0, 0.3), (2.1, 0.2, 1.4), (-1.3, -1.2, 2.2), (1.2, 1.4, 0.9))):
            limb('sloj', (x, y, 0.3), (x + 1.3 * math.cos(a), y + 1.3 * math.sin(a), 0.33), 0.3, 0.28, 4)
        solid_cyl(0, 0, 0.95, -0.2, 1.3)
    # by the door of the dovecote and the porch: barrels, sacks, milk cans, a basket of apples
    barrel((-2.0, 20.6, 0), 2.3, 0.95)
    barrel((-4.0, 21.2, 0), 2.0, 0.85)
    sack((-0.1, 20.0, 0), 0.9, 0.5, 'worek', 3)
    solid_cyl(-3.0, 20.8, 1.5, 0, 2.2)
    for k, (x, y) in enumerate(((14.8, 19.3), (15.9, 19.8))):
        cyl('metal' if k else 'gont3', (x, y, 0), 0.5, 1.3, 8, 0.48)
        cyl('metal' if k else 'gont3', (x, y, 1.3), 0.48, 0.35, 8, 0.28)
        cyl('gont2', (x, y, 1.65), 0.34, 0.2, 8)
    # the dog before its kennel, looking at who comes
    with place((-12.0, 13.4, 0), rz=0.75):
        boxr('deski', -1.3, 1.3, -0.9, 1.5, -0.2, 1.7)
        hull('deski', [(-1.3, y, 1.7) for y in (-0.9, 1.5)] + [(1.3, y, 1.7) for y in (-0.9, 1.5)] + [(0, y, 2.75) for y in (-0.9, 1.5)])
        prism('wnetrze2', [(-0.6, 0.12), (0.6, 0.12), (0.6, 1.2), (0, 1.75), (-0.6, 1.2)], 0.12, mtx((0, -0.92, 0)))
        for s in (-1, 1):
            hull('dach', [(s * q, y, z + dz) for q, z in ((0.0, 2.8), (1.75, 1.42)) for y in (-1.3, 1.8) for dz in (0, 0.22)])
        solid_box((-1.4, 1.4), (-1.0, 1.6), (-0.2, 2.8))
        with place((1.9, -2.5, 0), rz=-0.9):                              # it sits
            hull('kura2', [(-0.55, y, 0.02) for y in (-0.35, 0.35)] + [(0.35, y, 0.05) for y in (-0.3, 0.3)] + [(0.3, y, 1.35) for y in (-0.22, 0.22)] + [(-0.45, y, 0.75) for y in (-0.3, 0.3)] + [(0.0, 0, 1.6)])
            limb('kura2', (0.05, 0, 1.0), (0.32, 0, 1.8), 0.34, 0.26, 6)
            hull('kura2', [(x, s * w, z) for s in (-1, 1) for x, w, z in ((0.02, 0.2, 1.7), (0.05, 0.2, 2.1), (0.5, 0.24, 2.12), (0.68, 0.2, 1.95), (0.66, 0.2, 1.6), (0.3, 0.24, 1.58))])
            hull('plotno', [(0.6, y, z) for y in (-0.15, 0.15) for z in (1.62, 1.9)] + [(1.02, y, z) for y in (-0.11, 0.11) for z in (1.64, 1.8)])
            box('pysk', (1.0, 0, 1.8), (0.14, 0.16, 0.14))
            for s in (-1, 1):
                hull('stodola2', [(0.12, s * 0.2, 2.12), (0.42, s * 0.22, 2.12), (0.28, s * 0.4, 1.6), (0.22, s * 0.24, 1.65)])
                limb('kura2', (0.42, s * 0.2, 1.0), (0.5, s * 0.2, 0.0), 0.14, 0.12, 4)
            limb('kura2', (-0.5, 0, 0.15), (-1.1, 0.4, 0.25), 0.12, 0.06, 4)
    # washing on the line between the dovecote and the oak's side of the house
    for x, y in ((-14.0, 33.0), (-9.4, 38.2)):
        beam('drewno', (x, y, -0.4), (x, y, 5.6), 0.32)
        solid_cyl(x, y, 0.3, -0.3, 5.6)
    A, B = Vector((-14.0, 33.0, 5.5)), Vector((-9.4, 38.2, 5.5))
    mid = A.lerp(B, 0.5) - Vector((0, 0, 0.5))
    beam('lina', A, mid, 0.08)
    beam('lina', mid, B, 0.08)
    d = (B - A).normalized()
    for k, (t, w, h, m) in enumerate(((0.12, 1.3, 2.3, 'plotno'), (0.36, 1.2, 1.7, 'szmata'), (0.58, 1.5, 2.6, 'plotno'), (0.84, 0.8, 1.5, 'szmata2'))):
        o = A.lerp(B, t) - Vector((0, 0, 1.0 * (0.5 - abs(t - 0.5))))
        n = Vector((d.y, -d.x, 0)) * 0.25
        leaf(m, (o - d * w / 2, o + d * w / 2, o + d * w * 0.46 + n - Vector((0, 0, h)), o - d * w * 0.5 + n - Vector((0, 0, h * 0.94))))
    for k, (x, y, r) in enumerate(((-6, -7, 0.6), (-9.5, -4.5, 3.8), (14.5, 4.5, 2.4), (17.2, 3.2, 0.4), (-3.0, 6.2, 5.0))):
        hen(x, y, r, k)


# ---------------------------------------------------------------- the pens on the yard's west rim
def pens():
    # hens: the house on legs with its ladder, the run of woven willow
    with place((-25.3, 10.6, 0), rz=0.12):
        for sx in (-1, 1):
            for sy in (-1, 1):
                beam('belki', (sx * 2.2, sy * 1.6, -0.4), (sx * 2.2, sy * 1.6, 5.2 + (0.9 if sy > 0 else 0)), 0.42)
        boxr('deski2', -2.6, 2.6, -2.0, 2.0, 1.75, 2.05)
        for k in range(6):
            x = -2.3 + k * 0.79
            boxr(('deski', 'stodola3', 'deski2')[k % 3], x + 0.02, x + 0.77, -1.85, 1.85, 2.0, 5.0)
        prism('wnetrze2', [(-0.55, 2.1), (0.55, 2.1), (0.55, 3.1), (0, 3.6), (-0.55, 3.1)], 0.1, mtx((0, -1.88, 0)))
        hull('deski', [(x, y, z) for x in (-0.5, 0.5) for y, z in ((-1.8, 1.9), (-1.8, 2.1), (-5.0, -0.1), (-5.0, 0.15))])
        for k in range(5):
            t = (k + 0.5) / 5
            box('belki', (0, -1.8 - 3.2 * t, 2.16 - 1.98 * t), (1.0, 0.12, 0.12))
        thatch(3.2, 2.8, 2.8, 7.0, 4.5, 4.5, 2, 3, seed=3, sag=0.1)
        for s in (-1, 1):
            hull('deski2', [(s * 2.25 + dx, y, z) for dx in (-0.1, 0.1) for y, z in ((-1.85, 5.0), (1.85, 5.0), (0, 6.9))])
        solid_box((-2.7, 2.7), (-2.1, 2.1), (1.7, 5.4))
        for sx in (-1, 1):
            for sy in (-1, 1):
                solid_cyl(sx * 2.2, sy * 1.6, 0.3, -0.3, 1.8)
    wattle([(-28.8, 12.4), (-29.2, 7.5), (-28.0, 3.6), (-22.5, 2.9), (-18.0, 4.2), (-17.2, 8.6), (-19.0, 12.0)], 21, gaps=[(-20.2, 3.2, 1.5)])
    sheet(lambda x, y: ellipse(x, y, -23.3, 6.8, 5.6, 3.8, 0, 2.6) + wob(x, y, 0.3), (-31, -15, 1, 13), 2.0, lambda x, y, q: 'klepisko2' if q > 0.6 else 'klepisko', 14, keep=lambda x, y: worn(x, y) < 0.2)
    for k, (x, y, r) in enumerate(((-26.6, 6.4, 0.3), (-21.0, 7.4, 2.0), (-24.0, 4.9, 4.0), (-19.3, 5.9, 1.0), (-27.2, 9.2, 5.1))):
        hen(x, y, r, k + 1)
    # pigs: mud, a wallow, the sty of field stones under turf, the trough
    mud = lambda x, y: ellipse(x, y, MUD[0], MUD[1], 6.6, 7.0, 0.1, 2.6) + wob(x, y, 0.35)
    sheet(mud, (-32, -14, -21, -3), 1.9, lambda x, y, q: 'bloto' if q > 0.25 or math.dist((x, y), MUD) < 4 else 'gleba2', 15, keep=lambda x, y: worn(x, y) < 0.4)
    puddle(-21.2, -12.6, 2.3, 1.5, 0.4, 16)
    with place((-26.8, -15.6, 0), rz=0.35 + math.pi / 2):                # its doorway to the yard
        solid_box((-3.0, 3.0), (-2.2, 2.4), (-0.4, 4.4))
        for sx in (-1, 1):
            boxr('fuga', sx * 2.5 - 0.5, sx * 2.5 + 0.5, -2.0, 2.2, -0.5, 3.2)
            with place((sx * 3.0, 0.1, 0), rz=sx * math.pi / 2):
                stones(4.2, 0, 3.1, 9, 130 + sx)
        boxr('fuga', -3.0, 3.0, 1.4, 2.2, -0.5, 3.2)
        for sx in (-1, 1):
            with place((sx * 2.1, -2.0, 0)):
                stones(1.7, 0, 3.1, 3, 134 + sx)
        boxr('wnetrze2', -2.0, 2.0, 1.2, 1.45, 0, 3.1)
        boxr('belki', -3.3, 3.3, -2.3, -1.8, 3.0, 3.55)
        thatch(3.6, 3.2, 3.2, 5.8, 3.0, 3.0, 2, 4, seed=6, sag=0.15)
        for sx in (-1, 1):
            hull('deski2', [(sx * 2.9 + dx, y, z) for dx in (-0.12, 0.12) for y, z in ((-2.0, 3.2), (2.2, 3.2), (0, 5.6))])
        rock('siano2', (0, -0.6, 0.1), (1.7, 1.4, 0.55), 136, 10, 0.4)
    rails([(-29.4, -7.2), (-27.5, -4.6), (-21.5, -4.2), (-17.0, -6.6), (-16.2, -11.5), (-17.0, -16.4), (-21.5, -18.9), (-25.5, -19.0)], 22, step=4.6, h=2.7, gaps=[(-16.0, -9.6, 1.9)])
    # the gate leaf stands open
    with place((-16.6, -7.2, 0), rz=0.6):
        gate_leaf(3.6)
    with place((-20.2, -7.4, 0), rz=0.25):
        hull('drewno', [(sx * 1.9, sy * q, z) for sx in (-1, 1) for sy in (-1, 1) for q, z in ((0.45, -0.1), (0.75, 0.95))])
        boxr('siano2', -1.6, 1.6, -0.5, 0.5, 0.9, 1.0)
        solid_box((-1.9, 1.9), (-0.7, 0.7), (-0.3, 0.95))
    pig(-20.0, -9.6, 1.9, 0.95, 300)
    pig(-21.4, -13.0, -0.5, 1.05, 310, lie=True)
    pig(-24.2, -10.4, 2.7, 0.62, 320)
    pig(-23.4, -8.6, 1.2, 0.58, 325)


def gate_leaf(L):
    """a light field gate: two rails between two uprights and one slanting stay under the upper rail"""
    for z in (0.7, 2.2):
        boxr('drewno', 0, L, -0.12, 0.12, z, z + 0.3)
    for x in (0.12, L - 0.12):
        boxr('belki', x - 0.16, x + 0.16, -0.17, 0.17, 0.35, 2.64)
    hull('drewno', [(x, y, z) for x, z in ((0.3, 1.0), (0.75, 1.0), (L - 0.3, 2.2), (L - 0.75, 2.2)) for y in (-0.08, 0.08)])
    solid_box((0, L), (-0.2, 0.2), (0.0, 2.5))


def puddle(x, y, rx, ry, rot, seed, z=0.2):
    rr = random.Random(seed)
    n = 11
    c, s_ = math.cos(rot), math.sin(rot)
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        q = rr.uniform(0.82, 1.12)
        u, v = rx * q * math.cos(a), ry * q * math.sin(a)
        pts.append((x + u * c - v * s_, y + u * s_ + v * c, z))
    shell('kaluza', pts, (tuple(range(n)),), (0, 0, 1))
    for k in range(n):                                                    # a soft lip of mud round it
        p, q = Vector(pts[k]), Vector(pts[(k + 1) % n])
        o = lambda w, e: Vector((x + (w.x - x) * e, y + (w.y - y) * e, 0))
        shell('bloto', [p + Vector((0, 0, 0.0)), q, o(q, 1.18) + Vector((0, 0, z + 0.03)), o(p, 1.18) + Vector((0, 0, z + 0.03))], ((0, 1, 2, 3),), (0, 0, 1))
        shell('bloto', [o(p, 1.18) + Vector((0, 0, z + 0.03)), o(q, 1.18) + Vector((0, 0, z + 0.03)), o(q, 1.5), o(p, 1.5)], ((0, 1, 2, 3),), (0, 0, 1))


# ---------------------------------------------------------------- garden, wheat, meadow
GX0, GX1, GY0, GY1 = -51.0, -31.0, -20.0, 18.0   # vegetable garden = the quest's fence_1..4 corners


def scarecrow(c, rz, k, lean=0.0):
    """A forked pole in an old shirt stuffed with straw, arms hanging (never a T), a sack head under a floppy hat."""
    a_, b_ = ('szmata', 'szmata2') if k % 2 else ('szmata2', 'szmata')
    with place(c, rz=rz, ry=lean):
        limb('kora', (0, 0, -0.5), (0, 0, 5.2), 0.2, 0.17, 5)
        hull(a_, [(x, y, z) for x, z in ((-0.95, 6.9), (0.95, 6.9), (1.05, 6.4), (-1.05, 6.4), (0.75, 4.5), (-0.75, 4.5)) for y in (-0.42, 0.42)] + [(0, 0.55, 5.6), (0, -0.6, 5.6)])
        for x, z in ((-0.42, 5.2), (0.35, 6.0)):
            box(b_, (x, -0.56, z), (0.5, 0.08, 0.5), (0, 0.2, 0))
        for s in (-1, 1):
            limb(a_, (s * 0.85, 0, 6.65), (s * 1.42, -0.28, 4.5), 0.34, 0.27, 5)
            cyl('siano', (s * 1.43, -0.28, 4.6), 0.24, 0.75, 5, 0.05, (math.pi, 0, 0))
        for j in range(4):
            cyl('siano', (-0.5 + j * 0.33, 0.1 * (j % 2), 4.62), 0.22, 1.0, 4, 0.04, (math.pi + (j % 2) * 0.2, 0, 0))
        cyl('lina', (0, 0, 6.75), 0.42, 0.26, 6)
        rock('worek', (0, 0, 7.55), (0.62, 0.58, 0.72), 57 + k, 12)
        for s in (-1, 1):
            box('pysk', (s * 0.23, -0.55, 7.7), (0.16, 0.12, 0.16))
        with place((0, 0, 8.0), rx=0.12, ry=-0.12):
            cyl('kapelusz', (0, 0, 0), 1.25, 0.14, 9, 1.12)
            cyl('kapelusz', (0, 0, 0.1), 0.66, 0.85, 7, 0.42)
            cyl(b_, (0, 0, 0.12), 0.69, 0.24, 7, 0.64)


def cabbage(x, y, s, seed, z=0.3, flat=False):
    rr = random.Random(seed)
    if flat:
        rock('zdeptane', (x, y, z), (0.95 * s, 0.7 * s, 0.16), seed, 8)
        return
    for k in range(4):
        a = 2 * math.pi * k / 4 + rr.uniform(-0.2, 0.2)
        o, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * 1.2
        c = Vector((x, y, z))
        leaf('kapusta', (c + o * 0.15 * s, c + (o * 0.7 - t * 0.48) * s + Vector((0, 0, 0.22 * s)), c + o * 1.05 * s + Vector((0, 0, 0.5 * s)), c + (o * 0.7 + t * 0.48) * s + Vector((0, 0, 0.22 * s))))
    rock('kapusta2', (x, y, z + 0.38 * s), (0.54 * s, 0.54 * s, 0.48 * s), seed + 1, 8)


def pumpkin(x, y, s, seed, z=0.25):
    rr = random.Random(seed)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        rock('dynia' if k % 2 else 'dynia2', (x + 0.4 * s * math.cos(a), y + 0.4 * s * math.sin(a), z + 0.45 * s), (0.52 * s, 0.52 * s, 0.56 * s), seed + k, 7) if s > 0.8 else None
    if s <= 0.8:
        cyl('dynia', (x, y, z), 0.6 * s, 0.4 * s, 7, 0.95 * s)
        cyl('dynia2', (x, y, z + 0.4 * s), 0.95 * s, 0.45 * s, 7, 0.4 * s)
    limb('fasola', (x, y, z + 0.8 * s), (x + 0.15, y + 0.1, z + 1.25 * s), 0.13, 0.08, 4)
    for k in range(2):
        a = rr.uniform(0, 6.28)
        q, r = Vector((x + 1.35 * s * math.cos(a), y + 1.35 * s * math.sin(a), z + 0.35)), 0.62
        leaf('nac', [q + Vector((r * math.cos(j * 1.257), r * math.sin(j * 1.257), 0.12 * (j % 2))) for j in range(5)])


def sunflower(x, y, rz, h, seed):
    limb('nac', (x, y, -0.2), (x, y, h), 0.12, 0.09, 4)
    with place((x, y, h), rz=rz, rx=0.18):
        for k in range(8):
            a = 2 * math.pi * k / 8
            leaf('kwiat' if k % 2 else 'pszenica', ((0.32 * math.cos(a - 0.4), -0.2, 0.32 * math.sin(a - 0.4)), (0.32 * math.cos(a + 0.4), -0.2, 0.32 * math.sin(a + 0.4)), (0.98 * math.cos(a), -0.12, 0.98 * math.sin(a))))
        cyl('belki', (0, 0.02, 0), 0.5, 0.36, 7, 0.4, (math.pi / 2, 0, 0))
    for k in range(3):
        a = rz + 2.1 * k + 0.5
        z = h * (0.35 + 0.2 * k)
        leaf('nac', ((x, y, z), (x + 0.6 * math.cos(a) - 0.3 * math.sin(a), y + 0.6 * math.sin(a) + 0.3 * math.cos(a), z + 0.25), (x + 1.2 * math.cos(a), y + 1.2 * math.sin(a), z - 0.05),
                     (x + 0.6 * math.cos(a) + 0.3 * math.sin(a), y + 0.6 * math.sin(a) - 0.3 * math.cos(a), z + 0.25)))


def garden():
    rr = random.Random(41)
    beds = [-48.3, -44.6, -41.0, -37.4, -33.9]
    bow = lambda k, y: beds[k] + 0.55 * math.sin(y * 0.16 + k * 0.9)
    soil = lambda x, y: ellipse(x, y, -41.0, -1.0, 9.9, 18.6, 0, 5.0) + wob(x, y, 0.3)
    sheet(soil, (-53, -29, -22, 20), 3.0, lambda x, y, q: 'gleba2' if q > 0.72 else ('klepisko' if q < 0.12 else 'gleba'), 17, keep=lambda x, y: worn(x, y) < 0.3)
    for k in range(5):                                                    # raised, bowed beds
        ys = [-17.6 + j * 4.8 for j in range(8)]
        for a, b_ in zip(ys, ys[1:]):
            if k >= 3 and -2.5 < (a + b_) / 2 < 2.5:                       # the walk in from the gate
                continue
            hull('gleba2' if (k + int(a)) % 3 == 0 else 'gleba', [(bow(k, y) + s * w, y, z) for y in (a, b_ + 0.03) for s in (-1, 1) for w, z in ((1.42, -0.1), (0.85, 0.42 + rr.uniform(-0.04, 0.04)))])
        y, j = -17.0, 0
        while y < 15.8:
            x = bow(k, y)
            raided_ = y > 9.0 and k <= 2
            if k >= 3 and -3.0 < y < 3.2:
                y += 1.0
                continue
            if k in (0, 2):
                cabbage(x + (0.3 if j % 2 else -0.3), y, 1.1 + rr.uniform(-0.1, 0.12), 600 + j + 40 * k, 0.36, raided_ and j % 2 == 0)
                y += 3.1
            elif k == 1:
                for dx in (-0.5, 0.45):
                    if raided_ and rr.random() < 0.6:
                        continue
                    if (j + int(dx > 0)) % 3 == 0:
                        cyl('marchew', (x + dx, y, 0.35), 0.24, 0.22, 5, 0.15)
                    tuft(x + dx, y, rr, 'nac', 1.25, 3, 0.45)
                y += 2.0
            elif k == 3:
                pumpkin(x + (0.35 if j % 2 else -0.35), y, 1.0 if j % 3 else 0.72, 700 + 9 * j)
                y += 3.6
            else:                                                         # beans on tripods of poles
                for q in range(3):
                    a = 2.09 * q + j
                    limb('kora', (x + 0.95 * math.cos(a), y + 0.95 * math.sin(a), 0.1), (x - 0.12 * math.cos(a), y - 0.12 * math.sin(a), 5.2), 0.1, 0.07, 4)
                for q in range(4):
                    a = 1.7 * q + j
                    r = 0.8 - 0.17 * q
                    rock('fasola' if q % 2 else 'nac', (x + 0.4 * r * math.cos(a), y + 0.4 * r * math.sin(a), 1.0 + 1.1 * q), (r, r, 0.85), 800 + j * 7 + q, 8)
                y += 4.6
            j += 1
    # the fence on the quest's four corners (fence_1 .. fence_4); the gate to the yard (east), the north side torn
    rails([(GX1, GY0), (GX0, GY0), (GX0, GY1)], 23, step=6.3, h=2.8, smooth=False)
    rails([(GX0, GY1), (GX1, GY1)], 24, step=5.0, h=2.8, broken=[(-43.5, GY1, 3.2)], smooth=False)
    rails([(GX1, GY1), (GX1, GY0)], 25, step=6.3, h=2.8, gaps=[(GX1, -1.0, 3.2)], smooth=False)
    with place((GX1 - 0.4, 2.2, 0), rz=2.7):
        gate_leaf(4.2)
    for k, (x, y) in enumerate(((-32.4, -18.4), (-32.2, -15.6), (-32.5, -12.2), (-32.3, -8.8), (-32.2, 6.2), (-32.4, 9.6), (-32.2, 13.2))):
        sunflower(x, y, 0.9 + 0.2 * (k % 3 - 1), 5.3 + 0.55 * ((k * 2) % 3), k)
    scarecrow((-42.9, -6.5, 0), 0.5, 1, 0.05)
    # a can, a basket and a spade by the gate
    cyl('gont3', (-29.4, 4.4, 0.0), 0.5, 1.05, 8, 0.44)
    beam('gont3', (-29.1, 4.1, 0.5), (-28.4, 3.5, 1.25), 0.14)
    basket(-29.3, -4.2, 'kapusta2', 5)
    # hives on their bench under a lean roof, south of the garden among flowers
    with place((-41.0, -23.4, 0), rz=0.06):
        solid_box((-4.8, 4.8), (-1.0, 1.0), (-0.3, 3.6))
        boxr('deski', -4.8, 4.8, -0.9, 0.9, 1.25, 1.55)
        for x in (-4.2, 0, 4.2):
            for y in (-0.6, 0.6):
                beam('belki', (x, y, -0.4), (x, y, 1.3), 0.32)
        for k in range(4):
            x = -3.55 + k * 2.35
            for j, (r, z) in enumerate(((1.0, 1.55), (0.95, 2.2), (0.68, 2.85))):
                cyl('ul' if j % 2 else 'ul2', (x, 0, z), r, 0.67, 8, (1.0, 0.72, 0.2)[j])
            prism('wnetrze2', [(x - 0.24, 1.6), (x + 0.24, 1.6), (x + 0.16, 1.92), (x - 0.16, 1.92)], 0.12, mtx((0, -0.98, 0)))
    for k in range(12):
        x, y = -41 + rr.uniform(-7.5, 7.5), -23.4 + rr.choice((-1, 1)) * rr.uniform(1.6, 2.7)
        tuft(x, y, rr, 'nac', 0.9, 2)
        rock(('kwiat', 'kwiat2', 'kwiat3', 'szmata')[k % 4], (x, y, 0.75), (0.27, 0.27, 0.2), 860 + k, 6)


def basket(x, y, m, n, r=0.8):
    cyl('wiklina', (x, y, -0.05), r * 0.75, 0.95, 8, r)
    cyl('ul2', (x, y, 0.82), r * 1.05, 0.16, 8)
    for k in range(n):
        a = 2.4 * k
        q = 0.5 * r if k else 0
        rock(m, (x + q * math.cos(a), y + q * math.sin(a), 1.02), (0.36, 0.36, 0.34), k + 3, 7)


WHEAT = (37.5, -40.5, 21.8, 13.8)
wheat_in = lambda x, y: ellipse(x, y, WHEAT[0], WHEAT[1], WHEAT[2], WHEAT[3], -0.05, 3.2) + wob(x, y, 0.75)
reaped = lambda x, y: capsule(x, y, (13, -27), (30, -27.5), 5.6) + wob(x, y, 0.4)


def wheat():
    """Ripe wheat in rows that follow the slope of the land, its rim ragged; the corner by the yard already reaped, the sheaves
    stooked on the stubble."""
    rr = random.Random(55)
    sheet(wheat_in, (10, 66, -62, -22), 3.6, lambda x, y, q: ('stern2' if q > 0.35 else 'siano2') if reaped(x, y) > 0 else ('siano2' if q > 0.3 else 'klepisko2'), 18, keep=lambda x, y: worn(x, y) < 0.2)
    v, k = -58.0, 0
    while v < -22:                                                        # rows of standing corn: broad blades, between them bent ears
        x = 11.5 + (0.8 if k % 2 else 0.0)
        while x < 63:
            px, py = x + rr.uniform(-0.35, 0.35), v + 1.1 * math.sin(x * 0.11) + rr.uniform(-0.3, 0.3)
            if wheat_in(px, py) > 0.7 and reaped(px, py) < 0 and worn(px, py) < -0.6:
                f = min(1.0, 0.78 + 0.08 * wheat_in(px, py))
                for j in range(2):
                    a = rr.uniform(-0.75, 0.75) + (0 if j else math.pi * rr.randrange(2))
                    s, o = Vector((math.cos(a), math.sin(a), 0)), Vector((0.45, 0.12, 0)) * rr.uniform(0.6, 1.5)
                    p = Vector((px + 0.55 * j - 0.25, py + 0.4 * j - 0.2, -0.1))
                    if j:
                        h = rr.uniform(2.7, 3.5) * f
                        leaf('pszenica2' if rr.random() < 0.5 else 'pszenica', (p - s * 0.09, p + o * 0.6 + s * 0.24 + Vector((0, 0, h * 0.76)), p + o * 1.5 + Vector((0, 0, h)), p + o * 0.6 - s * 0.24 + Vector((0, 0, h * 0.7))))
                    else:
                        leaf('pszenica' if rr.random() < 0.7 else 'siano2', (p - s * 0.4, p + s * 0.4, p + o + Vector((0, 0, rr.uniform(2.1, 2.9) * f))))
            x += 1.88
        v += 1.95
        k += 1
    for k in range(22):                                                   # stubble
        x, y = rr.uniform(12, 34), rr.uniform(-32, -23)
        if reaped(x, y) > 0.3 and wheat_in(x, y) > 0.5:
            tuft(x, y, rr, 'pszenica', 0.55, 3)
    for k, (x, y) in enumerate(((17.0, -29.0), (22.2, -27.0), (27.6, -28.8))):
        for j in range(3):
            a = 2.09 * j + k
            sheaf(x + 0.75 * math.cos(a), y + 0.75 * math.sin(a), 0, 1.15, a, 0.24, k * 5 + j)
        solid_cyl(x, y, 1.3, -0.2, 3.0)
    scarecrow((43.0, -38.5, 0), 0.35, 2, -0.05)
    rails([(15.6, -55.0), (13.9, -48.0), (13.6, -40.0), (13.8, -32.5)], 26)
    rails([(35.0, -23.6), (42.0, -23.4), (50.0, -24.6), (57.0, -28.0), (61.0, -34.0), (61.6, -41.0)], 27)


def sheaf(x, y, z, s, rz, lean, seed):
    """a bound sheaf leaning on its fellows, its ears up"""
    with place((x, y, z), rz=rz, ry=-lean, s=s):
        n = 7
        ring = lambda r, zz, o=0.0: [(r * math.cos(2 * math.pi * (k + o) / n), r * math.sin(2 * math.pi * (k + o) / n), zz) for k in range(n)]
        hull('siano3', ring(0.62, -0.15) + ring(0.3, 1.35))
        hull('pszenica', ring(0.3, 1.3, 0.5) + ring(0.66, 2.15, 0.5) + [(0, 0, 2.75)])
        hull('szmata2', ring(0.36, 1.22) + ring(0.36, 1.44))


HAY = (-37.0, -44.5, 23.5, 13.6)
hay_in = lambda x, y: ellipse(x, y, HAY[0], HAY[1], HAY[2], HAY[3], 0.06, 2.8) + wob(x, y, 0.8)


def meadow():
    """The mown meadow west of the path: pale swathes between green ones, the hay raked and stacked, Bartosz's sheep."""
    rr = random.Random(66)
    band = lambda x, y: math.sin((y + 1.6 * math.sin(x * 0.09)) * 1.05)
    sheet(hay_in, (-64, -8, -62, -26), 3.4, lambda x, y, q: 'stern2' if band(x, y) + q * 0.7 > 0.75 else ('stern' if q > 0.12 else 'siano3'), 19, keep=lambda x, y: worn(x, y) < 0.1)
    rim(hay_in, (-64, -8, -62, -27), 20, 20, -0.7, 0.6)
    for k in range(4):                                                    # raked windrows, broken here and there
        y0 = -54.5 + k * 6.0
        x = -56.0 + rr.uniform(0, 3)
        while x < -15:
            y = y0 - 1.6 * math.sin(x * 0.09)
            if hay_in(x, y) > 1.8 and hay_in(x + 5, y) > 1.8 and math.dist((x + 2, y), (-36, -43)) > 7 and rr.random() < 0.8:
                L = rr.uniform(3.4, 5.6)
                y1 = y0 - 1.6 * math.sin((x + L) * 0.09)
                hull(rr.choice(('siano', 'siano3', 'siano2')), [(x + dx, yy + s * w, z) for dx, yy, e in ((0, y, 0.6), (L * 0.5, (y + y1) / 2, 1.0), (L, y1, 0.6)) for s in (-1, 1) for w, z in ((1.0 * e, -0.05), (0.42 * e, 0.62 * e + rr.uniform(-0.1, 0.1)))])
            x += rr.uniform(5.2, 7.5)
    haystack(-18.5, -36.5, 1.0, 1)
    haystack(-51.5, -36.0, 0.85, 2)
    beam('drewno', (-15.6, -37.8, 0.0), (-16.9, -37.1, 4.6), 0.14)
    for k in (-1, 0, 1):
        beam('metal', (-16.75 + 0.12 * k, -37.15 - 0.2 * k, 4.4), (-17.05 + 0.12 * k, -37.0 - 0.2 * k, 5.4), 0.07)
    for x, y, r, k, g in ((-27.5, -41.0, 0.6, 1, True), (-31.5, -47.5, 2.7, 2, False), (-24.8, -46.8, -0.6, 3, True), (-42.5, -39.5, 3.6, 4, True), (-22.0, -51.5, 1.4, 5, False)):
        sheep(x, y, r, k * 20, g)
    rails([(-10.6, -56.5), (-9.4, -49.0), (-9.0, -41.0), (-8.4, -33.0), (-11.5, -28.6), (-18.0, -27.4)], 28)
    rails([(-61.8, -36.0), (-62.0, -44.0), (-60.0, -52.5), (-54.0, -58.5), (-45.0, -60.2)], 29)
    # the salt stone and the sheep's trough by the fence
    rock('kamien2', (-13.4, -33.0, 0.3), (0.9, 0.7, 0.7), 91, 10, 0.5)


def haystack(x, y, s, seed):
    """a tall stack built round its pole, raked smooth, weighted with a withy band"""
    with place((x, y, 0), rz=seed, s=s):
        prof = ((2.6, -0.1), (3.05, 1.1), (2.8, 2.8), (2.0, 4.6), (0.95, 6.1), (0.25, 6.9))
        n = 8
        rr = random.Random(seed)
        R = [[(r * q * math.cos(2 * math.pi * (k + 0.5 * (j % 2)) / n), r * q * math.sin(2 * math.pi * (k + 0.5 * (j % 2)) / n), z) for k in range(n) for q in (rr.uniform(0.93, 1.05),)] for j, (r, z) in enumerate(prof)]
        for j, m in enumerate(('siano2', 'siano', 'siano3', 'siano', 'siano2')):
            hull(m, R[j] + R[j + 1])
        limb('kora', (0, 0, 6.5), (0.1, 0, 8.0), 0.13, 0.09, 4)
        cyl('lina', (0, 0, 5.0), 1.82, 0.2, 10, 1.7)
        solid_cyl(0, 0, round(2.6 * s, 2), -0.2, 5.2 * s)


# ---------------------------------------------------------------- the orchard and the old oak
def apple_tree(x, y, s, seed):
    rr = random.Random(seed)
    p = [Vector((x, y, -0.5)), Vector((x + 0.35 * s, y - 0.2 * s, 2.2 * s)), Vector((x + 0.05, y + 0.2 * s, 4.3 * s))]
    limb('pien', p[0], p[1], 0.72 * s, 0.5 * s, 6)
    limb('pien', p[1] - Vector((0, 0, 0.1)), p[2], 0.52 * s, 0.38 * s, 6)
    solid_cyl(x + 0.15, y, round(0.75 * s, 2), -0.3, 4.2 * s)
    for k in range(3):
        a = 2.09 * k + 0.4
        limb('pien', p[0] + Vector((1.3 * s * math.cos(a), 1.3 * s * math.sin(a), 0.3)), p[0] + Vector((0, 0, 1.4 * s)), 0.18 * s, 0.4 * s, 4)
    for k in range(5):
        a = 2 * math.pi * k / 4 + rr.uniform(-0.3, 0.3)
        q = p[2] + (Vector((2.1 * s * math.cos(a), 2.1 * s * math.sin(a), rr.uniform(0.6, 1.7) * s)) if k < 4 else Vector((0, 0, 2.7 * s)))
        limb('pien', p[2] - Vector((0, 0, 0.3)), q, 0.3 * s, 0.14 * s, 4)
        r = rr.uniform(1.95, 2.35) * s
        rock(('korona2', 'korona3', 'korona')[k % 3], q + Vector((0, 0, 0.5 * s)), (r, r, r * 0.82), seed * 10 + k, 11)
        for j in range(1):
            b_, c = rr.uniform(0, 6.28), rr.uniform(-0.8, 0.2)
            v = Vector((math.cos(b_) * math.cos(c), math.sin(b_) * math.cos(c), 0.82 * math.sin(c))) * r * 0.86
            rock('jablko', q + v + Vector((0, 0, 0.5 * s)), (0.31, 0.31, 0.3), seed * 50 + k * 5 + j, 6)


def orchard():
    rr = random.Random(61)
    for k, (x, y, s) in enumerate(((31.5, 44.5, 1.15), (42.5, 41.5, 1.3), (54.5, 43.5, 1.15), (37.5, 55.0, 1.25), (51.0, 55.5, 1.15))):
        apple_tree(x, y, s, 1000 + k * 7)
        for j in range(2):
            a = rr.uniform(0, 6.28)
            rock('jablko', (x + 2.6 * math.cos(a), y + 2.6 * math.sin(a), 0.18), (0.3, 0.3, 0.29), 1100 + k * 3 + j, 7)
    basket(33.6, 45.2, 'jablko', 6)
    basket(39.0, 43.6, 'jablko', 6, 0.75)
    # a ladder in the largest tree
    with place((40.9, 38.0, 0), rz=-0.25, rx=-0.32):
        for sx in (-0.62, 0.62):
            beam('deski', (sx, 0, -0.2), (sx * 0.75, 0, 8.4), 0.2)
        for k in range(7):
            beam('deski', (-0.62, 0, 0.9 + k * 1.05), (0.62, 0, 0.9 + k * 1.05), 0.15)
    # the old oak between the dovecote and the house: the farm's shade, its bench round the trunk
    x, y = -4.0, 50.0
    limb('pien', (x, y, -0.6), (x + 0.5, y, 7.5), 1.75, 1.15, 8)
    solid_cyl(x + 0.1, y, 1.8, -0.3, 8.0)
    for k in range(5):
        a = 1.257 * k
        limb('pien', (x + 3.0 * math.cos(a), y + 3.0 * math.sin(a), -0.15), (x, y, 2.4), 0.3, 1.0, 5)
        q = (x + 0.5 + 5.2 * math.cos(a + 0.4), y + 5.2 * math.sin(a + 0.4), 12.0 + (k % 2) * 1.8)
        limb('pien', (x + 0.4, y, 6.4), q, 0.75, 0.35, 5)
        rock(('korona', 'korona2', 'korona3')[k % 3], (q[0], q[1], q[2] + 1.2), (5.4, 5.2, 4.2), 1700 + k, 16)
    rock('korona2', (x + 0.5, y, 18.6), (5.4, 5.4, 4.2), 1710, 18)
    rock('korona', (x + 0.5, y, 13.8), (5.6, 5.6, 4.0), 1711, 16)


# ---------------------------------------------------------------- the raided turnip patch (rabbits, boars, goblins)
PATCH = (-46.5, 34.5, 13.8, 11.6)
patch_in = lambda x, y: ellipse(x, y, PATCH[0], PATCH[1], PATCH[2], PATCH[3], 0.08, 2.6) + wob(x, y, 0.9)


def turnip(x, y, rr, seed, z=0.3, lie=False):
    if lie:
        with place((x, y, 0.42), rz=rr.uniform(0, 6.28), ry=1.35):
            rock('kwiat3', (0, 0, 0), (0.42, 0.42, 0.44), seed, 9)
            for k in range(3):
                a = 2.09 * k
                leaf('nac', ((0.1 * math.cos(a), 0.1 * math.sin(a), 0.35), (0.32 * math.cos(a) - 0.2 * math.sin(a), 0.32 * math.sin(a) + 0.2 * math.cos(a), 0.9), (0.4 * math.cos(a), 0.4 * math.sin(a), 1.4), (0.32 * math.cos(a) + 0.2 * math.sin(a), 0.32 * math.sin(a) - 0.2 * math.cos(a), 0.9)))
        return
    rock('kwiat3', (x, y, z), (0.44, 0.44, 0.36), seed, 8)
    for k in range(4):
        a = 1.57 * k + rr.uniform(-0.3, 0.3)
        o, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        c = Vector((x, y, z + 0.2))
        leaf('nac' if k % 2 else 'fasola', (c, c + o * 0.5 + t * 0.26 + Vector((0, 0, 0.7)), c + o * 0.95 + Vector((0, 0, 0.95)), c + o * 0.5 - t * 0.26 + Vector((0, 0, 0.7))))


def burrow(x, y, rz, s, seed):
    """a rabbits' hole: the scraped-out soil in a fan before a dark mouth under a hummock"""
    with place((x, y, 0), rz=rz, s=s):
        rock('gleba', (0, 0.9, 0.0), (1.9, 1.6, 1.35), seed, 11, 0.25)
        rock('trawa3', (0.1, 1.35, 0.35), (1.6, 1.25, 1.2), seed + 1, 10, 0.35)
        prism('pysk', [(-0.72, 0.02), (0.72, 0.02), (0.6, 0.62), (0, 0.95), (-0.6, 0.62)], 0.3, mtx((0, -0.55, 0), (-0.3, 0, 0)))
        rock('gleba2', (0.1, -1.9, 0.0), (1.5, 1.2, 0.42), seed + 2, 10, 0.3)


def raided():
    rr = random.Random(77)
    wallow = lambda x, y: ellipse(x, y, -48.0, 36.5, 5.4, 3.9, 0.4) + wob(x, y, 0.5)
    sheet(patch_in, (-64, -29, 20, 50), 2.8, lambda x, y, q: 'bloto' if wallow(x, y) > 0 else ('gleba2' if q > 0.7 else 'gleba'), 21)
    rim(patch_in, (-64, -29, 20, 50), 22, 22, -0.7, 0.5)
    for row in range(5):                                                  # what is left of the furrows, whole towards the garden
        y0 = 26.0 + row * 4.0
        x = -58.0
        while x < -34:
            y = y0 + 0.7 * math.sin(x * 0.2 + row)
            hurt = wallow(x, y) > -2.0 or (x < -47 and y > 30)
            if patch_in(x, y) > 1.6 and patch_in(x + 3, y) > 1.6 and not hurt:
                hull('gleba2' if row % 2 else 'gleba', [(x + dx, y + s * w, z) for dx in (0, 3.6) for s in (-1, 1) for w, z in ((1.15, -0.05), (0.5, 0.4 + rr.uniform(-0.05, 0.05)))])
                for dx in (0.9, 2.6):
                    if rr.random() < 0.8:
                        turnip(x + dx, y, rr, int(x * 13 + row))
            elif patch_in(x, y) > 1.2 and wallow(x, y) < 0.5 and rr.random() < 0.5:
                turnip(x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), rr, int(x * 7 + row), lie=True)
            x += 3.6
    puddle(-48.0, 36.6, 3.4, 2.1, 0.4, 32, 0.2)
    for k in range(9):                                                    # clods the boars threw up round their wallow
        a, d = rr.uniform(0, 6.28), rr.uniform(5.6, 8.2)
        q = rr.uniform(0.35, 0.8)
        rock('gleba2' if k % 2 else 'gleba', (-48.0 + d * math.cos(a), 36.5 + d * 0.75 * math.sin(a), 0.1), (q, q * 0.8, q * 0.7), 440 + k, 8, 0.4)
    for x, y, rz, s, k in ((-57.5, 28.6, 2.4, 1.0, 50), (-37.6, 44.2, 0.4, 0.9, 54), (-57.0, 43.6, 1.2, 1.1, 58)):
        burrow(x, y, rz, s, 900 + k)
    # the fence round it, thrown down: posts askew, rails fallen from them to the ground
    posts = ((-61.8, 27.0, 0.0, 0.05), (-62.0, 33.5, 0.05, -0.4), (-60.6, 40.5, 0.3, -0.25), (-56.5, 46.6, -0.1, 0.0), (-50.0, 48.6, -0.5, 0.1), (-43.0, 48.8, 0.0, 0.05), (-36.0, 47.2, 0.04, 0.0))
    for x, y, rx, ry in posts:
        with place((x, y, 0), rx=rx, ry=ry):
            limb('belki', (0, 0, -0.7), (0, 0, 2.7), 0.33, 0.27, 5)
    beam('drewno', (-61.8, 27.0, 2.75), (-62.4, 33.0, 0.15), 0.3, 0.34)
    beam('drewno', (-43.2, 48.8, 2.76), (-35.8, 47.2, 2.76), 0.3, 0.34)
    beam('deski2', (-43.0, 48.8, 1.4), (-36.0, 47.2, 1.4), 0.28, 0.34)
    beam('deski2', (-56.5, 46.6, 2.75), (-51.0, 49.6, 0.16), 0.3, 0.34)
    for a, b_ in (((-61.5, 35.0), (-59.8, 41.0)), ((-49.0, 47.0), (-44.0, 49.8)), ((-46.2, 19.4), (-41.2, 20.6)), ((-45.4, 16.4), (-42.6, 21.8))):
        z = 0.2 if a[0] != -45.4 else 0.46
        beam('drewno', (*a, z), (*b_, z - (0.0 if z < 0.3 else 0.3)), 0.28, 0.34)
    # goblins: a patched sack spilling its loot, a crushed basket, a crude spear dropped in the dirt
    with place((-36.0, 33.5, 0.55), rz=2.9, ry=1.45):
        hull('worek2', [(q * math.cos(2 * math.pi * k / 8), q * math.sin(2 * math.pi * k / 8), z) for q, z in ((0.5, -1.2), (0.72, -0.5), (0.7, 0.4), (0.45, 1.0)) for k in range(8)])
        box('szmata2', (-0.66, 0, -0.2), (0.12, 0.7, 0.7), (0.3, 0, 0))
    for k, (x, y) in enumerate(((-38.0, 33.2), (-38.9, 34.0), (-38.7, 32.4), (-39.8, 33.1))):
        turnip(x, y, rr, 960 + k, lie=True)
    with place((-41.0, 28.6, 0.62), rz=0.6, rx=1.45):
        cyl('wiklina', (0, 0, -0.5), 0.62, 1.05, 8, 0.85)
        cyl('ul2', (0, 0, 0.5), 0.9, 0.12, 8)
        cyl('pysk', (0, 0, 0.6), 0.7, 0.04, 8)
    limb('kora', (-45.0, 42.4, 0.3), (-39.4, 41.0, 0.32), 0.13, 0.1, 5)
    hull('k_dark', [(-39.4, 41.25, 0.3), (-39.4, 40.7, 0.34), (-39.2, 41.0, 0.55), (-39.2, 40.95, 0.1), (-37.9, 40.6, 0.35)])
    cyl('szmata2', (-39.8, 41.1, 0.32), 0.2, 0.4, 5, 0.18, (0, math.pi / 2, -0.24))
    # hoof prints: pairs pressed in the mud, off to the gap in the garden's fence
    for k in range(8):
        x, y = -46.5 + 0.35 * k + 0.35 * (k % 2), 30.6 - k * 1.55
        for d in (-0.17, 0.17):
            with place((x + d, y, 0.2), rz=0.2 + d):
                hull('pysk', [(-0.13, -0.28, 0), (0.13, -0.28, 0), (0.1, 0.25, 0), (-0.1, 0.25, 0), (0, 0, 0.035)])


# ---------------------------------------------------------------- render-only context
def context_scene():
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    b = bm('c_grass')
    b.faces.new([b.verts.new(p) for p in ((-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0))])
    n = 0
    while n < 60:
        x, y = rr.uniform(-300, 300), rr.uniform(-240, 330)
        if math.hypot(x, y) < 100 or (y < 0 and abs(x) < 60 - y * 0.2):
            continue
        s = rr.uniform(0.9, 1.6)
        cyl('c_trunk', (x, y, -0.5), 0.8 * s, 6 * s, 6, 0.5 * s)
        for j in range(3):
            rock(('c_tree', 'c_tree2', 'c_tree3')[j], (x + rr.uniform(-2.5, 2.5) * s, y + rr.uniform(-2.5, 2.5) * s, (8 + rr.uniform(0, 3)) * s), (4.5 * s, 4.5 * s, 3.6 * s), 3000 + n * 7 + j, 10)
        n += 1
    for k in range(12):
        rock('c_hill' if k % 2 else 'c_hill2', (-520 + k * 95, 380 + rr.uniform(-40, 40), -6), (rr.uniform(70, 110), 60, rr.uniform(18, 34)), 7000 + k, 14, 0.1)
    for k in range(13):
        x, y = -1000 + k * 160 + rr.uniform(-60, 60), 1150 + rr.uniform(-80, 220)
        h = rr.choice((0.6, 0.75, 0.9, 1.05)) * rr.uniform(150, 200)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -1), h * 0.88, h, 6, 0.0, (0, 0, k * 0.4))
        cyl('c_snow', (x, y, h * 0.7 - 1), h * 0.88 * 0.309, h * 0.3 + 0.5, 6, 0.0, (0, 0, k * 0.4))
    for fx, fy in PLAYERS:                                                # players, 5 studs, for the scale
        for x0, x1, z0, z1 in ((-0.55, -0.05, 0, 2.0), (0.05, 0.55, 0, 2.0), (-0.62, 0.62, 2.0, 3.9), (-1.05, -0.66, 1.9, 3.9), (0.66, 1.05, 1.9, 3.9), (-0.42, 0.42, 4.0, 5.0)):
            boxr('c_red', fx + x0, fx + x1, fy - 0.33, fy + 0.33, z0, z1)
    BM = keep


PLAYERS = ((2.0, -50.0), (4.0, -8.0), (-39.0, 27.0), (26.0, 2.0))


# ---------------------------------------------------------------- materials, objects, export, render
def material(name, hexc):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    if name in ('metal', 'zloto'):
        p.inputs['Metallic'].default_value = 0.5
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, pal, coll):
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        me = bpy.data.meshes.new(prefix + mname)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(mname, pal[mname]))
        ob = bpy.data.objects.new(prefix + mname, me)
        coll.objects.link(ob)
        objs.append(ob)
    return objs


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
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()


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
    stops = [(0.0, '#C98A6A'), (0.05, '#9C8AA0'), (0.16, '#4E5B86'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


SHOTS = [
    ((-9.0, -92.0, 11.0), (4.0, 10.0, 15.0), 30),        # (1) from the way in, before the fields
    ((0.5, -27.5, 8.5), (8.0, 14.0, 10.5), 17),          # (2) under the roses, into the yard
    ((-60.0, 58.0, 13.0), (-25.0, 14.0, 7.5), 19),       # (3) the raided patch, the garden, the dovecote
    ((-78.0, -92.0, 78.0), (2.0, 0.0, 4.0), 28),         # (4) from above
]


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
    sc.view_settings.exposure = 0.8
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.color, sun.data.angle = 2.6, (1.0, 0.6, 0.4), 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(-48)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy, fill.data.color = 0.9, (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(140)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rad) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = wgt, (1.0, 0.66, 0.34), 0.5
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 4000
    for i, (loc, tgt, lens) in enumerate(SHOTS, 1):
        if str(i) not in arg('--shots', '1234'):
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def cull():
    """Faces nobody sees left out (the backs of stones in their wall, timber ends in timber, soles in the ground): a face goes
    (as do slivers under 0.05 and what looks down from under a player's eyes) when no ray from any of its sample points gets 5 studs away from it."""
    from mathutils.bvhtree import BVHTree
    V, F = [(-90, -90, 0), (90, -90, 0), (90, 90, 0), (-90, 90, 0)], [(0, 1, 2, 3)]
    for b in BM.values():
        b.verts.index_update()
        o = len(V)
        V += [tuple(v.co) for v in b.verts]
        F += [tuple(o + v.index for v in f.verts) for f in b.faces]
    tree = BVHTree.FromPolygons(V, F)
    dirs = []
    for i in range(64):                                                   # even over the ball
        z = 1 - 2 * (i + 0.5) / 64
        a = i * 2.39996
        q = math.sqrt(1 - z * z)
        dirs.append(Vector((q * math.cos(a), q * math.sin(a), z)))
    thin = lambda b: b in [BM.get(k) for k in ('nac', 'kapusta', 'pszenica', 'pszenica2', 'trawa3', 'fasola', 'siano', 'kwiat')]   # (sheets seen from both sides)
    coarse = ('belki', 'drewno', 'deski', 'deski2', 'stodola', 'stodola2', 'stodola3', 'kamien', 'kamien2', 'k_dark', 'k_cieply', 'fuga', 'tynk',
              'tynk2', 'dach', 'dach2', 'dach3', 'gont', 'gont2', 'strzecha', 'strzecha2', 'strzecha_l', 'drzwi', 'drzwi2', 'okiennice', 'wiklina', 'ul2', 'metal',
              'siano', 'siano2', 'siano3', 'lina', 'kora', 'pien', 'swinia2', 'szmata', 'szmata2', 'ul', 'fasola')
    gone = {}
    for m, b in BM.items():
        layer = b.faces.layers.int['part']
        dead = []
        for f in b.faces:
            f.normal_update()
            n, c = f.normal, f.calc_center_median()
            if n.length < 0.5 or f.calc_area() < (0.05 if m in coarse else 0.018) or (n.z < -0.55 and max(v.co.z for v in f.verts) < 3.6 and not thin(b)):
                dead.append(f)
                continue
            see = False
            pts = [c] + [c.lerp(v.co, 0.86) for v in f.verts]
            vs = [v.co for v in f.verts]
            for i in range(1, len(vs) - 1):                               # a wide face: a point a stud or so apart
                k = min(24, int(max((vs[i] - vs[0]).length, (vs[i + 1] - vs[0]).length) / 0.9))
                pts += [vs[0] + (vs[i] - vs[0]) * ((u + 0.5) / k) + (vs[i + 1] - vs[0]) * ((v + 0.5) / k) for u in range(k) for v in range(k - u) if u + v + 1 < k]
            for p in pts:
                q = p + n * 0.012
                if q.z < 0.0:
                    continue
                for d in dirs:
                    if d.dot(n) > 0.08 and tree.ray_cast(q, d, 5.0)[0] is None:
                        see = True
                        break
                if see:
                    break
            if not see:
                dead.append(f)
        for f in dead:
            gone[f[layer]] = gone.get(f[layer], 0) + len(f.verts) - 2
        bmesh.ops.delete(b, geom=dead, context='FACES')
    return gone


def build_scene():
    parts = (yard, rose_arch, farmhouse, dovecote, barn, granary, pens, garden, wheat, meadow, orchard, raided)
    for i, f in enumerate(parts, 1):
        f()
        for b in BM.values():
            layer = b.faces.layers.int.get('part') or b.faces.layers.int.new('part')
            for q in b.faces:
                if q[layer] == 0:
                    q[layer] = i
    return parts


def slim(parts):
    count = lambda: {i: sum(len(q.verts) - 2 for b in BM.values() for q in b.faces if q[b.faces.layers.int['part']] == i) for i in range(1, len(parts) + 1)}
    was = count()
    cull()
    now = count()
    for i, f in enumerate(parts, 1):
        print('  %-10s %6d -> %6d' % (f.__name__, was[i], now[i]))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    slim(build_scene())
    sc = bpy.context.scene
    model = bpy.data.collections.new('farma_lak')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'farma_', PAL, model)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)], [round(max(v[i] for v in vs), 1) for i in range(3)])
    for o in sorted(objs, key=lambda o: -tris([o]))[:6]:
        print('  ', o.name, tris([o]))
    print('LIGHTS', len(LIGHTS), 'SOLIDS', len(SOLIDS), 'FX', FX)
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(arg('--out', HERE), VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True, export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()
    for p, w, r in LIGHTS:
        if w >= 90:
            print('LIGHT', tuple(round(c, 1) for c in p), w, r)


if __name__ == '__main__':
    main()
