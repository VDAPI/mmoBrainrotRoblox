"""Cytadela Lawy v01 (swiat.cytadela-lawy): the orcs' and golems' stronghold in Pustkowia, the party ground 62-68.

Black basalt and dark iron round open lava: battered walls with iron teeth, two giants of basalt as the gate under a
cracked volcano's tooth, a muster yard, a forge yard with an anvil for a giant, a yard of sleeping golems, and the
furnace keep whose front is a face with a burning maw. The lava springs beside the keep and runs down through all three
courtyards in raised stone gutters; every way over it is a level iron grating at least 16 wide.

The sign is invented: two bent tusks round an ember. No letters, no real symbols, nothing that hangs from an arm.

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up). ONE origin for all four files: on the axis of the way in, at the
courtyards' ground level (0). The gate looks to -Y. Courtyards, stair and the Elite's terrace stand where
twierdza-kultu has them. One mesh per material and file, `cytadela_<material>`, and the 1-stud marker cube `<file>__ref`.
SOLIDS lists what is solid, file by file; LAMPS the lights (tools/kit/world_models.py reads both).

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--shots 1234] [--samples 24] [--pct 50] [--threads 2] [--scratch DIR]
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
OUT = arg('--scratch', HERE)
VER = arg('--ver', 'v01')
FILES = {k: 'world_lava_citadel_%s_01' % k for k in ('gate', 'yard', 'forge', 'keep')}
PREFIX = 'cytadela_'

PAL = {
    # basalt, flags, iron (never quite black: it must read at dusk on a phone)
    'baz': '#54515A', 'baz2': '#6D6970', 'baz3': '#403E47', 'golem': '#7B7476', 'golem2': '#625C61',
    'plyta': '#58535A', 'plyta2': '#696269', 'plyta3': '#474349',
    'zel': '#3A3B46', 'zel2': '#666772', 'rdza': '#7E4630', 'rdza2': '#955A3A', 'stal': '#8B8A92',
    'skora': '#8A6548', 'skora2': '#A27C5A', 'skora3': '#6D4E3A', 'drewno': '#6A5039', 'drewno2': '#80623F', 'sznur': '#A08C68',
    'popiel': '#BDB4AA', 'popiel2': '#978E88', 'znak': '#D9481C', 'kosc': '#D2C5A8', 'zuzel': '#2A2629', 'mrok': '#0F0B0C',
    # light
    'lawa': '#FF6418', 'lawa2': '#FFA436', 'zar': '#D93A10', 'okno': '#FFB04C',
}
EMIT = {'lawa': 0.75, 'lawa2': 0.9, 'zar': 0.7, 'okno': 0.9}
ROUGH = {'zel': 0.5, 'zel2': 0.5, 'stal': 0.4, 'rdza': 0.7, 'rdza2': 0.7}
METAL = ('zel', 'zel2', 'stal', 'rdza', 'rdza2')
CTX = {'c_ground': '#6B5A4E', 'c_ground2': '#5E4F46', 'c_ground3': '#544A45', 'c_path': '#7C6856', 'c_hill': '#4E4241', 'c_hill2': '#5B4A45',
       'c_man': '#2F6FD0', 'c_man2': '#2E3A66', 'c_orc': '#6F8A4A', 'c_orc2': '#4A3A32', 'c_elite': '#B0402A'}
ALLPAL = dict(PAL, **CTX)
BAS, PLY, IRON, HIDE = ('baz', 'baz2', 'baz3'), ('plyta', 'plyta2', 'plyta3'), ('zel', 'rdza', 'zel2'), ('skora', 'skora2', 'skora3')
WOOD = ('drewno', 'drewno2')
D2R, PI = math.radians, math.pi
FIRE, EMBER = '#FF7A2A', '#FF9C50'

# ---------------------------------------------------------------- the plan (all four files, one frame)
GATE = (-182.0, -164.0)                 # the gatehouse from its face to its back
WALL1, WALL2 = -80.0, 7.0               # the walls between the courtyards
ELITE, ELITE_R, ELITE_Z = (0.0, 129.0), 31.0, 7.0
STAIR = (83.0, 98.0, 22.0)              # foot, head, half-width
FRONT = 157.0                           # the keep's front
EAST = [(40, -172), (86, -174), (130, -126), (120, -80), (112, -36), (118, 7), (142, 54), (138, 112), (98, 161), (70, 176)]
WEST = [(-40, -172), (-92, -169), (-128, -118), (-122, -80), (-108, -34), (-116, 7), (-144, 50), (-140, 110), (-100, 162), (-70, 176)]


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: file -> material -> bmesh
BM, SOLIDS, LAMPS = {}, {k: [] for k in FILES}, {k: [] for k in FILES}
G = 'gate'
XF = Matrix.Identity(4)


def part(name):
    global G
    G = name


def store(m):
    return BM.setdefault(G, {}).setdefault(m, bmesh.new())


def merge(src, m):
    b = store(m)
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
    """with place(c, rz): build in local coordinates (s: scaled)."""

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
    bmesh.ops.dissolve_limit(b, angle_limit=0.02, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def mir(pts):
    return [(s * x, y, z) for x, y, z in pts for s in (-1, 1)]


def box(m, c, s, rot=(0, 0, 0)):
    hull(m, [(sx * s[0] / 2, sy * s[1] / 2, sz * s[2] / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], mtx(c, rot))


def boxr(m, x, y, z):
    box(m, (sum(x) / 2, sum(y) / 2, sum(z) / 2), (x[1] - x[0], y[1] - y[0], z[1] - z[0]))


def beam(m, a, b_, t, w=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    w = w or t
    M = Matrix.Translation((a + b_) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    hull(m, [(sx * w / 2, sy * t / 2, sz * d.length / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], M)


def ring(c, r, n, z=0.0, a0=0.5):
    return [(c[0] + r * math.cos(2 * PI * (i + a0) / n), c[1] + r * math.sin(2 * PI * (i + a0) / n), z) for i in range(n)]


def loft(m, rings):
    """A closed skin over rings of equal length; a last ring of one point is a tip."""
    b = bmesh.new()
    vs = [[b.verts.new(Vector(p)) for p in r] for r in rings]
    for a, c in zip(vs, vs[1:]):
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            b.faces.new((a[i], a[j], c[0]) if len(c) == 1 else (a[i], a[j], c[j], c[i]))
    b.faces.new(vs[0][::-1])
    if len(vs[-1]) > 2:
        b.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def tube(m, pts, radii, n=5, flat=1.0):
    """A bent spine through pts, its radii along it (0 at the end: a point); `flat` narrows it across its bend."""
    P = [Vector(p) for p in pts]
    d0 = (P[1] - P[0]).normalized()
    bend = (P[-1] - P[0]).normalized()
    side = d0.cross(bend)
    side = side.normalized() if side.length > 1e-3 else d0.orthogonal().normalized()
    rings = []
    for i, (p, r) in enumerate(zip(P, radii)):
        if r <= 1e-3:
            rings.append([p])
            break
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = d.cross(side).normalized()
        rings.append([p + side * (r * flat * math.cos(2 * PI * k / n)) + u * (r * math.sin(2 * PI * k / n)) for k in range(n)])
    loft(m, rings)


def arc(p, az, h, reach, curl, n=5):
    """Points of a thorn from p: rises h, leans out `reach` along az, its tip curls back by `curl`."""
    out = []
    for i in range(n + 1):
        t = i / n
        o = reach * math.sin(t * PI * 0.62) / math.sin(PI * 0.62) - curl * t ** 3
        out.append((p[0] + math.cos(az) * o, p[1] + math.sin(az) * o, p[2] + h * (t * 1.15 - 0.15 * t * t)))
    return out


def thorn(p, az, h, r, reach=None, curl=None, m='ciern', n=5, segs=5):
    reach = h * 0.3 if reach is None else reach
    curl = h * 0.35 if curl is None else curl
    pts = arc(p, az, h, reach, curl, segs)
    tube(m, pts, [r * (1 - (i / segs) ** 1.35) for i in range(segs + 1)], n, 0.8)
    return pts


def rock(m, c, s, seed, n=11, flat=0.35):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, 2 * PI)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.75, 1.0)
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], max(z * k, -flat) * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))))


def quad(m, pts, out):
    v = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for i in range(len(v)):
        n += v[i].cross(v[(i + 1) % len(v)])
    if n.dot(Vector(out)) < 0:
        v.reverse()
    b = store(m)
    b.faces.new([b.verts.new(XF @ p) for p in v])


# ---------------------------------------------------------------- what is solid (the local frame turned about the vertical only)
def _turned(x, y):
    s = XF.to_scale().x
    p = XF @ Vector((x, y, 0))
    ex = XF.to_3x3() @ Vector((1, 0, 0))
    return p, s, math.degrees(math.atan2(ex.y, ex.x))


def sbox(x, y, z, yaw=0.0, kind='box'):
    p, s, turn = _turned(sum(x) / 2, sum(y) / 2)
    hx, hy = (x[1] - x[0]) / 2 * s, (y[1] - y[0]) / 2 * s
    a = (turn + yaw + 180) % 360 - 180
    z = (z[0] * s + p.z, z[1] * s + p.z)
    if kind == 'box':
        a = (a + 90) % 180 - 90
        if abs(abs(a) - 90) < 0.05:
            hx, hy, a = hy, hx, 0.0
    a = 0.0 if abs(a) < 0.05 else a
    SOLIDS[G].append((kind, (p.x - hx, p.x + hx), (p.y - hy, p.y + hy), z, a))


def scyl(x, y, r, z):
    p, s, _ = _turned(x, y)
    SOLIDS[G].append(('cyl', (round(p.x, 2), round(p.y, 2)), round(r * s, 2), (round(z[0] * s + p.z, 2), round(z[1] * s + p.z, 2))))


def lamp(p, rng, bright, colour, watt, lantern=False):
    LAMPS[G].append((tuple(round(q, 1) for q in XF @ Vector(p)), rng, bright, colour, watt, lantern))


def column(x, y, r, h, seed, z0=-1.2, m=None, slope=0.12, n=6):
    """One six-sided basalt column, its broken top aslant."""
    rr = random.Random(seed)
    a0, da = rr.uniform(0, 1), rr.uniform(0, 2 * PI)
    top = []
    for i in range(n):
        a = 2 * PI * (i + a0) / n
        top.append((x + r * 0.95 * math.cos(a), y + r * 0.95 * math.sin(a), h + slope * r * 2 * math.cos(a - da)))
    loft(m or BAS[rr.randrange(3)], [ring((x, y), r, n, z0, a0), top])


def columns(a, b_, r, h0, h1, seed, off=0.0, gap=1.55, skip=None):
    rr = random.Random(seed)
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    nrm = Vector((d.y, -d.x)).normalized()
    n = max(1, int(d.length / (r * gap)))
    for i in range(n):
        p = a + d * ((i + 0.5) / n) + nrm * (off + rr.uniform(-0.3, 0.3) * r)
        if skip and skip(p):
            continue
        t = rr.random()
        column(p.x, p.y, r * rr.uniform(0.85, 1.12), h0 + (h1 - h0) * t * t, seed * 31 + i)


def slab(x, y, rx, ry, rz, seed, z=0.22, mats=PLY):
    rr = random.Random(seed)
    n = 6
    pts = []
    for i in range(n):
        a = 2 * PI * (i + 0.5) / n + rr.uniform(-0.16, 0.16)
        k = rr.uniform(0.88, 1.08)
        pts.append((rx * k * math.cos(a), ry * k * math.sin(a)))
    M = mtx((x, y, 0), (0, 0, rz))
    loft(mats[rr.randrange(len(mats))], [[M @ Vector((p[0] * 1.03, p[1] * 1.03, -0.3)) for p in pts], [M @ Vector((p[0], p[1], z)) for p in pts]])


def flames(c, r, h, seed, mats=('lawa', 'lawa2'), n=6):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = 2 * PI * k / n + rr.uniform(-0.3, 0.3)
        q = r * (rr.uniform(0.45, 0.7) if k else 0)
        hh = h * (rr.uniform(0.45, 0.8) if k else 1.0)
        b = r * rr.uniform(0.30, 0.42)
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        lean = (rr.uniform(-0.12, 0.12) * h, rr.uniform(-0.12, 0.12) * h)
        loft(mats[1] if k % 3 == 0 else mats[0], [ring((px, py), b * 0.6, 5, z), ring((px, py), b, 5, z + hh * 0.26),
                                                  ring((px + lean[0] * 0.5, py + lean[1] * 0.5), b * 0.55, 5, z + hh * 0.62), [(px + lean[0], py + lean[1], z + hh)]])




# ---------------------------------------------------------------- small shapes
def prism(m, sec, x0, x1):
    """A convex section (y, z) drawn along local X."""
    hull(m, [(x, y, z) for x in (x0, x1) for y, z in sec])


def frustum(m, c, r0, r1, z0, z1, n=8, a0=0.5):
    loft(m, [ring(c, r0, n, z0, a0), ring(c, r1, n, z1, a0)])


def tooth(m, x, y, z, w, d, h, lean=0.0, k=0.45):
    """A broad iron or basalt tooth standing on (x, y, z)."""
    hull(m, [(x + sx * w / 2, y + sy * d / 2, z) for sx in (-1, 1) for sy in (-1, 1)]
         + [(x + sx * w * k / 2, y + lean + sy * d * k / 2, z + h) for sx in (-1, 1) for sy in (-1, 1)])


def tusk(m, pts, r, n=7):
    s = len(pts) - 1
    tube(m, pts, [r * (1 - (i / s) ** 1.6) for i in range(s + 1)], n)


def crack(at, pts, w=0.5, out=(0, -1, 0), mats=('lawa', 'lawa2')):
    """A glowing crack: a zigzag that thins out at both ends. at(u, v): the point of the surface, a little proud of it."""
    n = len(pts)
    ws = [w * (0.12 if i in (0, n - 1) else (1.0 if i % 2 else 0.7)) for i in range(n)]
    for i in range(n - 1):
        (u0, v0), (u1, v1) = pts[i], pts[i + 1]
        L = math.hypot(u1 - u0, v1 - v0) or 1
        a, b_ = -(v1 - v0) / L, (u1 - u0) / L
        quad(mats[i % 2 == 1 and n > 4], [at(u0 + a * ws[i], v0 + b_ * ws[i]), at(u0 - a * ws[i], v0 - b_ * ws[i]),
                                          at(u1 - a * ws[i + 1], v1 - b_ * ws[i + 1]), at(u1 + a * ws[i + 1], v1 + b_ * ws[i + 1])], out)


def zig(u, v0, v1, seed, amp=1.6, n=6):
    """The line of a crack from v0 up to v1: it wanders, long and short steps in turn."""
    rr = random.Random(seed)
    out_, x, v = [(u, v0)], u, v0
    for i in range(1, n + 1):
        x += rr.uniform(0.15, 1.0) * amp * (1 if (i % 2 == 0) != (seed % 2 == 0) else -1) + rr.uniform(-0.3, 0.3) * amp
        v = v0 + (v1 - v0) * (i - rr.uniform(0, 0.5) * (i < n)) / n
        out_.append((x, v))
    return out_


def cracked(at, u, v0, v1, seed, w, out, amp=1.4):
    """A crack with two or three side branches."""
    rr = random.Random(seed + 5)
    P = zig(u, v0, v1, seed, amp)
    crack(at, P, w, out)
    for i in rr.sample(range(1, 5), 3):
        s = rr.choice((-1, 1))
        a = P[i]
        L = (v1 - v0) * rr.uniform(0.14, 0.26)
        m = (a[0] + s * L * 0.6, a[1] + L * 0.25)
        crack(at, [a, m, (m[0] + s * L * 0.35, m[1] + L * rr.uniform(0.3, 0.7))], w * 0.62, out, ('lawa', 'zar'))


def sign(M, size, m='znak', ember='lawa2'):
    """Two bent tusks round an ember on the local XZ plane of M, facing its -Y; size: the sign's height."""
    o = M.to_3x3() @ Vector((0, -1, 0))
    out_ = [(0.10, -0.42), (0.34, -0.30), (0.46, -0.02), (0.42, 0.26), (0.24, 0.50)]
    in_ = [(0.10, -0.22), (0.22, -0.14), (0.28, 0.02), (0.29, 0.22), (0.24, 0.50)]
    for s in (-1, 1):
        for i in range(4):
            f = [out_[i], out_[i + 1], in_[i + 1], in_[i]] if i < 3 else [out_[3], out_[4], in_[3]]
            quad(m, [M @ Vector((s * x * size, 0, z * size)) for x, z in f], o)
    quad(ember, [M @ Vector((x * size, 0, z * size)) for x, z in ((0, -0.06), (0.12, 0.12), (0, 0.36), (-0.12, 0.12))], o)


def banner(M, w, h, seed, signed=True):
    """A torn banner of ash-grey cloth flat on a wall; M: the middle of its upper edge, it falls along -Z and looks to -Y."""
    rr = random.Random(seed)
    n = 4
    xs = [-w / 2 + w * i / n for i in range(n + 1)]
    low = [-h * (rr.uniform(0.78, 0.86) if i % 2 else rr.uniform(0.95, 1.05)) for i in range(n + 1)]
    dep = [0.7 if i % 2 else 0.3 for i in range(n + 1)]
    o = M.to_3x3() @ Vector((0, -1, 0))
    for i in range(n):
        f = [(xs[i], -dep[i], 0), (xs[i + 1], -dep[i + 1], 0), (xs[i + 1], -dep[i + 1] - 0.3, low[i + 1]), (xs[i], -dep[i] - 0.3, low[i])]
        quad('popiel' if i % 2 else 'popiel2', [M @ Vector(p) for p in f], o)
        quad('popiel2', [M @ Vector((p[0], p[1] + 0.12, p[2])) for p in f], -o)
    beam('zel', M @ Vector((-w * 0.6, -0.5, 0.2)), M @ Vector((w * 0.6, -0.5, 0.2)), 0.9)
    for s in (-1, 1):
        tusk('kosc', [M @ Vector((s * w * 0.58, -0.5, 0.2)), M @ Vector((s * w * 0.72, -0.5, 0.8)), M @ Vector((s * w * 0.74, -0.5, 2.6))], 0.55, 5)
    if signed:
        sign(M @ Matrix.Translation((0, -1.15, -h * 0.44)), w * 0.78, 'znak', 'zar')


def brazier(x, y, h, s, seed, light=None, solid=True, z=0.0):
    """A dark iron bowl on a stubby basalt block, four iron teeth round the coals."""
    with place((x, y, z)):
        if h > 0.5:
            frustum('baz3', (0, 0), 1.9 * s, 1.3 * s, -0.5, h, 6)
        loft('zel', [ring((0, 0), 1.2 * s, 8, h), ring((0, 0), 2.5 * s, 8, h + 1.5 * s), ring((0, 0), 2.2 * s, 8, h + 1.55 * s)])
        frustum('zuzel', (0, 0), 2.1 * s, 1.2 * s, h + 1.3 * s, h + 2.0 * s, 7)
        for k in range(4):
            a = PI / 4 + k * PI / 2
            with place((2.35 * s * math.cos(a), 2.35 * s * math.sin(a), h + 0.8 * s), a + PI / 2):
                tooth('rdza', 0, 0, 0, 0.9 * s, 0.5 * s, 2.1 * s)
        flames((0, 0, h + 1.6 * s), 1.6 * s, 5.0 * s, seed, n=5)
        if light:
            lamp((0, 0, h + 4.0 * s), light, 1.8, EMBER, light * 24)
        if solid:
            scyl(0, 0, 2.3 * s, (0, h + 1.6 * s))


# ---------------------------------------------------------------- walls
def wall(a, b_, h, seed, west=False, both=False, solid=True, cracks=1, teeth=True, w=1.0, fires=1):
    """A battered basalt wall from a to b: a thick foot, courses of proud blocks, ribs, an iron band, iron teeth on top.
    Its outer face is on the right of a -> b (west: on the left); both: an inner wall, dressed the same on both sides."""
    rr = random.Random(seed)
    if west:
        a, b_ = b_, a
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    m = (a + b_) / 2
    with place((m.x, m.y, 0), math.atan2(d.y, d.x)):
        X = L / 2
        f0, f1 = 5.0 * w, 3.2 * w                          # half thickness at the foot and at the top
        prism('baz', [(-f0, -1), (f0, -1), (f1, h), (-f1, h)], -X, X)
        prism('baz3', [(-f0 - 1.2, -1), (f0 + 1.0, -1), (f0 + 0.6, h * 0.16), (-f0 - 0.8, h * 0.16)], -X, X)

        def face(s, u, v, o=0.0):
            return (u, s * (f0 + (f1 - f0) * (v + 1) / (h + 1) + o), v)
        for s in (-1, 1):
            n = max(1, round(L / 17))
            for i in range(n):                             # ribs
                x = -X + L * (i + 0.5) / n + rr.uniform(-1.5, 1.5)
                t = h * rr.uniform(0.72, 0.9)
                hull('baz3' if i % 2 else 'baz2', [face(s, x + q * 2.0, -1, 2.6) for q in (-1, 1)] + [face(s, x + q * 1.5, t, 0.5) for q in (-1, 1)]
                     + [face(s, x + q * 2.0, -1, -1) for q in (-1, 1)] + [face(s, x + q * 1.5, t + 1.6, -0.5) for q in (-1, 1)])
            for i in range(max(2, round(L / 9))):          # proud blocks
                x, z = rr.uniform(-X + 3, X - 3), h * rr.uniform(0.2, 0.66)
                bw, bh = rr.uniform(2.2, 4.2), rr.uniform(1.0, 1.7)
                hull(BAS[1 if rr.random() < 0.6 else 2], [face(s, x + p * bw, z + q * bh, o) for p in (-1, 1) for q in (-1, 1) for o in (-0.5, 0.45)])
            if s > 0 or both:
                for i in range(4):                         # rubble along the foot
                    x = rr.uniform(-X + 3, X - 3)
                    q = rr.uniform(0.8, 1.9)
                    rock(BAS[i % 3], (x, s * (f0 + 1.6 + rr.uniform(0, 1.2)), 0.1), (q * 1.2, q, q), seed * 5 + i, 9)
                for i in range(fires):                     # an iron cresset on the wall
                    x = -X + L * (i + 0.5 + rr.uniform(-0.18, 0.18)) / fires + 5.0
                    if abs(x) > X - 3:
                        continue
                    z = h * 0.56
                    a_, b2 = face(s, x, z - 2.4, 0), face(s, x, z, 2.6)
                    beam('zel', a_, b2, 0.8)
                    loft('zel', [ring(b2, 0.7, 6, z - 0.4), ring(b2, 1.7, 6, z + 1.2)])
                    flames((b2[0], b2[1], z + 1.0), 1.2, 3.6, seed + i, n=3)
            hull('zel', [face(s, p * X, h * 0.80 + q * 0.9, o) for p in (-1, 1) for q in (-1, 1) for o in (-0.3, 0.5)])
            for i in range(cracks if s > 0 or both else 0):
                u = -X + L * (i + rr.uniform(0.3, 0.7)) / cracks
                cracked(lambda uu, vv: face(s, uu, vv, 0.62), u, 0.4, h * rr.uniform(0.4, 0.66), seed * 7 + i, 0.42, (0, s, 0))
        prism('baz2', [(-f1 - 0.9, h - 0.6), (f1 + 0.9, h - 0.6), (f1 + 0.9, h + 1.0), (-f1 - 0.9, h + 1.0)], -X, X)
        if teeth:
            n = max(2, round(L / 7.4))
            for i in range(n):
                x = -X + L * (i + 0.5) / n
                big = i % 3 == 1
                q = -1 if not both else (1 if i % 2 else -1)
                tooth('rdza' if big else 'baz3', x, q * f1 * 0.35, h + 0.9, 4.6 if big else 4.0, 3.6, (8.0 if big else 4.6) * (0.75 if both else 1), q * (1.8 if big else 0.3), 0.22 if big else 0.62)
        if solid:
            sbox((-X, X), (-f0 - 1.0, f0 + 1.0), (0, h))


def cliff(a, b_, h0, h1, seed, west=False, r=4.6):
    """A stretch where the fort's wall is the lava's own rock: organ pipes of basalt in two rows, molten seams between."""
    rr = random.Random(seed)
    if west:
        a, b_ = b_, a
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    m = (a + b_) / 2
    with place((m.x, m.y, 0), math.atan2(d.y, d.x)):
        n = max(3, round(L / (r * 1.62)))
        for row, y, k in ((0, 1.5, 1.0), (1, -3.6, 0.8), (2, 6.2, 0.34)):
            for i in range(n):
                if row == 2 and rr.random() < 0.3:
                    continue
                t = (i + (0.5 if row != 1 else 0.2)) / n
                hh = (h0 + (h1 - h0) * abs(math.sin(PI * (t * 1.4 + seed * 0.37)))) * k * rr.uniform(0.86, 1.1)
                column(-L / 2 + L * t, y + rr.uniform(-0.6, 0.6), r * (1.0 if row < 2 else 0.72) * rr.uniform(0.9, 1.08), hh, seed * 31 + i + row * 50, m=BAS[rr.choice((0, 0, 1, 2))])
        for i in range(max(2, round(L / 9))):              # the glow in the seams: tongues of lava that thin out upwards
            x = -L / 2 + 4 + (L - 8) * (i + rr.uniform(0.2, 0.8)) / max(2, round(L / 9))
            t = h0 * rr.uniform(0.5, 1.0)
            tusk('lawa' if i % 2 else 'zar', [(x, 5.4, -1), (x + rr.uniform(-1, 1), 5.3, t * 0.4), (x + rr.uniform(-1.6, 1.6), 4.9, t * 0.75), (x + rr.uniform(-2, 2), 4.4, t)], rr.uniform(1.3, 2.0), 5)
        sbox((-L / 2, L / 2), (-7.0, 5.6), (0, h0 * 0.8))


def pier(x, y, r, h, seed, cap='rdza'):
    """The stout stump where two walls meet."""
    frustum('baz2', (x, y), r * 1.12, r * 0.86, -1, h, 8, seed * 0.13)
    frustum('baz3', (x, y), r * 1.3, r * 1.2, -1, h * 0.17, 8, seed * 0.13)
    frustum('zel', (x, y), r * 0.98, r * 0.96, h * 0.76, h * 0.86, 8, seed * 0.13)
    for k in range(4):
        a = seed + k * PI / 2
        with place((x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), h - 0.2), a - PI / 2):
            tooth(cap if k % 2 else 'baz3', 0, 0, 0, r * 0.62, r * 0.4, r * (1.1 if k % 2 else 0.7), 0.8, 0.3)
    scyl(x, y, round(r * 1.12, 2), (0, h))


# ---------------------------------------------------------------- towers of four kinds
def slits(x, y, r, z, n, m='okno', w=0.9, h=2.6, a0=0.0):
    for k in range(n):
        a = a0 + 2 * PI * k / n
        with place((x + r * math.cos(a), y + r * math.sin(a), z), a + PI / 2):
            quad(m, [(-w, 0, -h), (w, 0, -h), (w * 0.8, 0, h), (-w * 0.8, 0, h)], (0, -1, 0))
            boxr('zel', (-w - 0.6, w + 0.6), (-0.5, 0.3), (h, h + 1.0))
            boxr('zel', (-w - 0.6, w + 0.6), (-0.5, 0.3), (-h - 1.0, -h))


def chimney(x, y, r, h, seed, n=8, solid=True, z0=-1.0, bands=3, fins=4):
    """A slag chimney: a waisted stack of basalt with iron hoops and a burning mouth."""
    rr = random.Random(seed)
    c = (x, y)
    loft('baz', [ring(c, r * 1.15, n, z0), ring(c, r * 0.9, n, z0 + (h - z0) * 0.32), ring(c, r * 0.66, n, h * 0.86)])
    loft('baz3', [ring(c, r * 0.66, n, h * 0.86), ring(c, r * 0.92, n, h * 0.94), ring(c, r * 0.86, n, h), ring(c, r * 0.6, n, h), ring(c, r * 0.5, n, h * 0.965)])
    frustum('lawa2', c, r * 0.58, r * 0.3, h * 0.965, h * 0.985, n)
    for k in range(bands):
        t = 0.30 + 0.5 * k / max(1, bands - 1)
        z = z0 + (h - z0) * t
        q = r * (0.9 - 0.24 * max(0, (t - 0.32) / 0.52)) if t > 0.32 else r * 0.92
        frustum(IRON[k % 2], c, q * 1.10, q * 1.07, z, z + r * 0.24, n)
    for k in range(fins):
        a = 2 * PI * (k + 0.5) / fins + 0.4
        with place((x, y, 0), a):
            hull('baz3', [(px, py, z) for px, z in ((r * 0.8, z0), (r * 1.6, z0), (r * 1.4, z0 + r * 0.6), (r * 0.8, z0 + (h - z0) * 0.30)) for py in (-r * 0.17, r * 0.17)])
    if solid:
        scyl(x, y, round(r * 1.2, 2), (0, h * 0.86))


def bastion(x, y, s, h, rz, seed):
    """A squat square bastion: battered sides sheathed in iron at the corners, a jutting fighting deck with teeth, a lit cupola."""
    with place((x, y, 0), rz):
        k = 0.80
        sq = lambda q, z: [(a * q, b_ * q, z) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        loft('baz', [sq(s, -1), sq(s * k, h)])
        loft('baz3', [sq(s * 1.12, -1), sq(s * 1.06, h * 0.2)])
        for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            hull('rdza', [(a * s * q * (1 - 0.32 * i) + o * a, b_ * s * q * (1 - 0.32 * j) + o * b_, z) for q, z in ((0.985, h * 0.2), (k, h)) for i, j in ((0, 0), (1, 0), (0, 1)) for o in (0.5,)])
        loft('baz2', [sq(s * k, h - 2.6), sq(s * 1.06, h + 0.6), sq(s * 1.06, h + 3.0)])
        for i in range(4):
            with place((0, 0, 0), i * PI / 2):
                Y = -s * 1.0
                for j in (-1, 0, 1):
                    tooth('rdza' if j == 0 else 'baz3', j * s * 0.72, Y, h + 2.9, s * 0.42, 2.6, 6.8 if j == 0 else 4.8, -1.2 if j == 0 else 0, 0.3 if j == 0 else 0.7)
                quad('okno', [(-0.9, -s * 0.885 - 0.35, h * 0.56), (0.9, -s * 0.885 - 0.35, h * 0.56), (0.8, -s * 0.84 - 0.35, h * 0.80), (-0.8, -s * 0.84 - 0.35, h * 0.80)], (0, -1, 0))
        frustum('baz', (0, 0), s * 0.62, s * 0.56, h + 2.5, h + 11, 8)
        slits(0, 0, s * 0.575, h + 7.4, 8, 'okno', 0.8, 1.9, PI / 8)
        loft('zel', [ring((0, 0), s * 0.9, 8, h + 10.4), ring((0, 0), s * 0.92, 8, h + 11.6), ring((0, 0), s * 0.34, 8, h + 18)])
        loft('rdza', [ring((0, 0), s * 0.38, 8, h + 17.4), ring((0, 0), s * 0.40, 8, h + 18.6), [(0, 0, h + 27)]])
        sbox((-s * 1.02, s * 1.02), (-s * 1.02, s * 1.02), (0, h + 3))


def fang(x, y, r, h, az, seed):
    """A leaning fang of raw basalt out of a heap of columns, seamed with lava, an iron crown of spikes at half its height."""
    rr = random.Random(seed)
    dx, dy = math.cos(az), math.sin(az)
    P, R = [], [1.1, 0.98, 0.84, 0.62, 0.36, 0]
    for i in range(6):
        t = i / 5
        o = h * 0.16 * t * t
        P.append((x + dx * o, y + dy * o, -1 + (h + 1) * t))
    rings = []
    for p, q in zip(P, R):
        rings.append([(p[0] + r * q * math.cos(2 * PI * k / 7 + 0.3) * rr.uniform(0.92, 1.06), p[1] + r * q * math.sin(2 * PI * k / 7 + 0.3) * rr.uniform(0.92, 1.06), p[2]) for k in range(7)] if q else [p])
    loft('baz3', rings)
    for k in range(7):                                     # seams of lava that climb its faces
        for i in ((0, 1), (0, 1, 2), (1, 2), (0, 1, 2, 3))[k % 4]:
            f = [Vector(rings[i][k]), Vector(rings[i][(k + 1) % 7]), Vector(rings[i + 1][(k + 1) % 7]), Vector(rings[i + 1][k])]
            o = (f[1] - f[0]).cross(f[3] - f[0]).normalized()
            at = lambda u, v, f=f, o=o: f[0].lerp(f[1], u).lerp(f[3].lerp(f[2], u), v) + o * 0.3
            m0, m1 = 0.5 + 0.13 * math.sin(i * 2.4 + k), 0.5 + 0.13 * math.sin(i * 2.4 + 2.4 + k)
            w0, w1 = 0.085 - 0.012 * i, 0.085 - 0.012 * (i + 1)
            mm = 0.5 + 0.2 * math.cos(i * 1.7 + k)
            quad('lawa', [at(m0 - w0, 0), at(m0 + w0, 0), at(mm + w0, 0.5), at(mm - w0, 0.5)], o)
            quad('lawa', [at(mm - w0, 0.5), at(mm + w0, 0.5), at(m1 + w1, 1), at(m1 - w1, 1)], o)
    for k in range(3):                                     # lesser fangs beside it
        a = az + 1.4 + k * 1.75
        tusk('baz', [(x + r * 0.7 * math.cos(a), y + r * 0.7 * math.sin(a), -1), (x + r * 1.0 * math.cos(a), y + r * 1.0 * math.sin(a), h * 0.2), (x + r * 1.1 * math.cos(a), y + r * 1.1 * math.sin(a), h * (0.36 + 0.07 * k))], r * 0.5, 6)
    c = (P[2][0], P[2][1])
    z = P[2][2]
    loft('zel', [ring(c, r * 0.8, 8, z - 1.5), ring(c, r * 1.22, 8, z), ring(c, r * 1.22, 8, z + 1.6), ring(c, r * 0.7, 8, z + 1.7)])
    for k in range(8):
        a = 2 * PI * k / 8
        thorn((c[0] + r * 1.12 * math.cos(a), c[1] + r * 1.12 * math.sin(a), z + 0.8), a, 6.5, 0.9, 2.4, 1.6, 'rdza', 4, 3)
    for k in range(9):
        a = 2 * PI * k / 9 + rr.uniform(-0.15, 0.15)
        column(x + r * 1.05 * math.cos(a), y + r * 1.05 * math.sin(a), r * 0.36, h * rr.uniform(0.12, 0.34), seed * 17 + k)
    scyl(x, y, round(r * 1.32, 2), (0, 30))


def drum(x, y, r, h, seed):
    """A round watchtower: a basalt drum, a timber gallery under a hide roof on tusks."""
    rr = random.Random(seed)
    c = (x, y)
    loft('baz2', [ring(c, r * 1.08, 10, -1), ring(c, r * 0.86, 10, h)])
    frustum('baz3', c, r * 1.22, r * 1.14, -1, h * 0.17, 10)
    frustum('zel', c, r * 1.0, r * 0.98, h * 0.45, h * 0.52, 10)
    slits(x, y, r * 0.955, h * 0.34, 5, 'okno', 0.7, 2.4, 2 * PI * 0.5 / 10 + PI / 10)
    loft('drewno', [ring(c, r * 0.8, 10, h - 3), ring(c, r * 1.28, 10, h), ring(c, r * 1.28, 10, h + 1.4)])
    for k in range(10):
        a = 2 * PI * (k + 0.5) / 10
        p, q = (x + r * 1.2 * math.cos(a), y + r * 1.2 * math.sin(a)), (x + r * 1.14 * math.cos(a), y + r * 1.14 * math.sin(a))
        beam('drewno2', (*p, h + 1), (*q, h + 12), 0.9)
        a1 = 2 * PI * (k + 1.5) / 10
        if k % 3 != 2:
            v = Vector((math.cos((a + a1) / 2), math.sin((a + a1) / 2), 0))
            w = r * 1.22 * math.sin(PI / 10)
            with place((x + v.x * r * 1.16, y + v.y * r * 1.16, h + 1.3), (a + a1) / 2 + PI / 2):
                hull('rdza' if k % 2 else 'zel2', [(sx * w * 0.86, d, z) for sx in (-1, 1) for d in (-0.35, 0.35) for z in (0, 4.6)] + [(0, -0.3, 6.2)])
    frustum('zar', c, r * 0.5, r * 0.4, h + 1.4, h + 4, 7)
    a0 = 0.5
    loft('skora', [ring(c, r * 1.5, 10, h + 11, a0), ring(c, r * 1.52, 10, h + 11.8, a0), ring(c, r * 0.8, 10, h + 17.5, a0), ring(c, r * 0.22, 10, h + 27, a0)])
    loft('skora3', [ring(c, r * 0.95, 10, h + 16.6, a0), ring(c, r * 0.97, 10, h + 17.4, a0), ring(c, r * 0.3, 10, h + 25, a0)])
    for k in range(5):
        a = 2 * PI * k / 5 + 0.3
        thorn((x + r * 1.36 * math.cos(a), y + r * 1.36 * math.sin(a), h + 10.5), a, 13, 1.1, 2.6, 6.5, 'kosc', 5, 4)
    frustum('rdza', c, r * 0.3, r * 0.05, h + 26, h + 32, 6)
    scyl(x, y, round(r * 1.14, 2), (0, h + 1))


# ---------------------------------------------------------------- the lava's gutters
GUT = 3.4                               # half the width of the lava


def gutter(pts, seed, grates=(), caps=(True, True), joints=True):
    """An open stone gutter along pts, lava to 1.3 over the ground; grates: (segment, from, to) stretches of level iron."""
    rr = random.Random(seed)
    for i, (a, b_) in enumerate(zip(pts, pts[1:])):
        a, b_ = Vector(a), Vector(b_)
        L = (b_ - a).length
        with place((a.x, a.y, 0), math.atan2(b_.y - a.y, b_.x - a.x)):
            cuts = sorted((u, v) for k, u, v in grates if k == i)
            runs, x = [], 0.0
            for u, v in cuts:
                if u - x > 1:
                    runs.append((x, u, x > 0, True))
                grate(u, v)
                x = v
            if L - x > 1:
                runs.append((x, L, x > 0, False))
            for x0, x1, m0, m1 in runs:
                g = GUT
                for s in (-1, 1):
                    n = max(1, round((x1 - x0) / 9))
                    for k in range(n):                      # curbs in lengths, each a little off its neighbour
                        u, v = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
                        t = 2.2 + rr.uniform(-0.25, 0.3)
                        prism(PLY[rr.randrange(3)], [(s * g, -0.5), (s * (g + 2.0), -0.5), (s * (g + 1.6), t), (s * g, t)], u + 0.08, v - 0.08)
                quad('lawa', [(x0, -g, 1.3), (x1, -g, 1.3), (x1, g, 1.3), (x0, g, 1.3)], (0, 0, 1))
                for k in range(max(1, round((x1 - x0) / 5))):       # its crust and its hottest streaks
                    u, v = rr.uniform(x0 + 1.5, x1 - 1.5), rr.uniform(-g + 1.1, g - 1.1)
                    q = rr.uniform(0.7, 1.5)
                    poly = [(u + q * 1.5 * math.cos(1.257 * j + k), max(-g, min(g, v + q * math.sin(1.257 * j + k))), 1.36) for j in range(5)]
                    quad('zuzel' if k % 3 else 'lawa2', poly, (0, 0, 1))
                for x, on, s in ((x0, m0, -1), (x1, m1, 1)):         # the mouths by a grating
                    if on:
                        prism('baz3', [(-g - 2.3, -0.5), (g + 2.3, -0.5), (g + 1.9, 2.9), (-g - 1.9, 2.9)], x - 1.1, x + 1.1)
                        X = x + s * 1.16
                        quad('lawa2', [(X, -g + 0.4, 0.45), (X, g - 0.4, 0.45), (X, g - 1.0, 1.9), (X, -g + 1.0, 1.9)], (s, 0, 0))
                sbox((x0 - (1.1 if m0 else 0), x1 + (1.1 if m1 else 0)), (-g - 1.9, g + 1.9), (0, 2.2))
    if joints:
        for i, p in enumerate(pts):
            if (i == 0 and not caps[0]) or (i == len(pts) - 1 and not caps[1]):
                continue
            basin(p[0], p[1], GUT + 2.4, 2.7, 1.42)


def basin(x, y, r, h, lava, n=8, rim=1.9, solid=True):
    """A low round basin of dressed stone with lava in it."""
    for k in range(n):
        a0, a1 = 2 * PI * k / n, 2 * PI * (k + 1) / n
        hull(PLY[k % 3], [(x + q * math.cos(a), y + q * math.sin(a), z) for a in (a0 + 0.01, a1 - 0.01) for q, z in ((r, -0.5), (r - 0.3, h), (r - rim, h), (r - rim, lava - 0.3))])
    quad('lawa', ring((x, y), r - rim + 0.15, n, lava, 0), (0, 0, 1))
    for k in range(3 if r < 7 else 7):
        a, q = k * 2.4, (r - rim) * (0.35 + 0.35 * (k % 2))
        quad('lawa2' if k % 3 == 0 else 'zuzel', [(x + q * math.cos(a) + r * 0.12 * math.cos(1.257 * j), y + q * math.sin(a) + r * 0.12 * math.sin(1.257 * j), lava + 0.06) for j in range(5)], (0, 0, 1))
    if solid:
        scyl(x, y, r, (0, h))


def grate(x0, x1, g=None):
    """A level iron grating over the lava, flush with the yard: walkable, no step (no collision of its own)."""
    g = (g or GUT) + 2.2
    quad('lawa', [(x0, -g, 0.14), (x1, -g, 0.14), (x1, g, 0.14), (x0, g, 0.14)], (0, 0, 1))
    n = max(3, round((x1 - x0) / 2.1))
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        prism('zel2' if k in (0, n) else 'zel', [(-g, -0.3), (g, -0.3), (g, 0.38), (-g, 0.38)], x - 0.62, x + 0.62)
    for y in (-g, 0, g):
        prism('zel2', [(y - 0.8, -0.3), (y + 0.8, -0.3), (y + 0.8, 0.44), (y - 0.8, 0.44)], x0 - 0.7, x1 + 0.7)


# ---------------------------------------------------------------- golems
def head(s=1.0, broken=False, m='golem', m2='golem2'):
    """A giant's head of basalt, its chin at the origin, 20 high, looking to -Y."""
    hull(m2, [(x * s, y * s, z * s) for x, y, z in mir([(5.0, -8.6, 0.0), (6.6, -4, -0.6), (6.4, 5, 0), (6.0, -8.8, 5.0), (8.4, -3, 5.4), (8.0, 6, 5)])])      # the jaw
    hull(m, [(x * s, y * s, z * s) for x, y, z in mir([(5.4, -6.4, 4.8), (8.8, -2, 5.0), (8.8, 6, 5), (7.2, -6.0, 13), (9.6, 0, 14), (8.6, 7, 14), (5.0, -4, 21), (6.4, 5, 21)])])
    hull(m2, [(x * s, y * s, z * s) for x, y, z in mir([(1.2, -9.8, 5.6), (1.8, -7, 5.4), (0.9, -8.6, 13.0), (1.6, -6, 13)])])                            # the nose
    for q in (-1, 1):
        k = 0.0 if q < 0 and broken else 1.0
        hull(m, [(q * x * s, y * s, z * s) for x, y, z in ((0.4, -9.4, 12.6), (0.6, -9.0, 16.2), (8.8, -7.4, 14.2 + k), (9.8, -4.0, 17.4 + k), (10.4, -1.0, 14.0 + k), (4, -4, 18), (8.6, -6.8, 12.6 + k))])     # the brow
        hull(m2, [(q * x * s, y * s, z * s) for x, y, z in ((5.4, -8.2, 5.4), (8.8, -5.4, 5.6), (9.4, -2, 9), (6.0, -7.8, 9.0), (8.8, -4.6, 9.8))])
        hull('mrok' if q < 0 and broken else 'lawa2', [(q * x * s, y * s, z * s) for x, y, z in ((2.6, -7.1, 10.6), (2.4, -7.1, 12.4), (7.0, -6.9, 12.8), (7.2, -6.6, 11.2), (5, -4, 11))])
        if not (q < 0 and broken):
            tusk('zel', [(q * 4.6 * s, -8.4 * s, 2.6 * s), (q * 5.8 * s, -10.8 * s, 4.0 * s), (q * 6.6 * s, -11.0 * s, 8.6 * s)], 1.35 * s, 6)
            thorn((q * 7.4 * s, 1.0 * s, 17 * s), 0 if q > 0 else PI, 11 * s, 2.0 * s, 4.4 * s, 2.0 * s, m2, 6, 4)
        else:
            rock(m2, (q * 7.0 * s, 1.0 * s, 19 * s), (2.6 * s, 2.6 * s, 2.0 * s), 8, 9)
    hull('mrok', [(x * s, y * s, z * s) for x, y, z in mir([(4.4, -8.95, 3.6), (4.0, -9.0, 5.0), (3.6, -7, 4.2)])])


def fist(m, c, s, rz, seed):
    with place(c, rz):
        rock(m, (0, 0, 0), (s, s * 0.9, s * 0.86), seed, 14, 0.9)
        for k in range(4):
            hull('golem2', [((k - 1.5) * s * 0.46 + x, -s * 0.72 + y, z) for x in (-0.2 * s, 0.2 * s) for y in (-0.3 * s, 0.35 * s) for z in (-0.55 * s, 0.45 * s)])


def golem(x, y, rz, s, seed, z=0.0, seated=False, arms=(1, 1), lit=True, headed=True):
    """A stone golem of the garrison, about 21 high (standing), its chest a barred furnace."""
    rr = random.Random(seed)
    with place((x, y, z), rz, s=s):
        dz = -4.6 if seated else 0.0
        for q in (-1, 1):
            if seated:
                hull('golem2', [(q * a, b_, c) for a, b_, c in ((1.4, 1, 0), (5.0, 1, 0), (1.6, 1, 4.6), (5, 1, 4.6), (2.0, -8.6, 0), (5.2, -8.6, 0), (2.2, -8.6, 4.0), (5.0, -8.6, 4.0))])
                hull('golem', [(q * a, b_, c) for a, b_, c in ((1.6, -8, 0), (6.0, -8, 0), (1.6, -11.4, 0), (6, -11.4, 0), (2.2, -8.4, 5.6), (5.4, -8.4, 5.6), (2.4, -10.4, 5.0), (5.2, -10.4, 5))])
            else:
                hull('golem', [(q * a, b_, c) for a, b_, c in ((1.0, 2.6, -0.4), (5.8, 2.6, -0.4), (1.0, -4.0, -0.4), (5.8, -4.0, -0.4), (1.4, 2.0, 3.0), (5.2, 2.0, 3.0), (1.6, -2.4, 2.6), (5, -2.4, 2.6))])
                hull('golem2', [(q * a, b_, c) for a, b_, c in ((1.2, 1.8, 2.6), (4.8, 1.8, 2.6), (1.2, -1.8, 2.6), (4.8, -1.8, 2.6), (0.8, 2, 8), (4.4, 2, 8), (0.8, -2, 8), (4.4, -2, 8))])
        with place((0, 1.0 if seated else 0, dz)):
            hull('golem', mir([(4.4, 2.6, 7.4), (4.2, -2.6, 7.4), (7.4, 3.2, 14.0), (7.0, -3.6, 14.0), (5.6, 3.0, 18.6), (4.6, -3.0, 18.6)]))
            hull('zel', [(a, b_, c) for a in (-2.7, 2.7) for b_ in (-3.8, -2.6) for c in (9.6, 15.2)])
            quad('lawa' if lit else 'zuzel', [(-2.1, -3.86, 10.2), (2.1, -3.86, 10.2), (2.1, -3.86, 14.6), (-2.1, -3.86, 14.6)], (0, -1, 0))
            for k in (-1, 0, 1):
                boxr('zel', (k * 1.3 - 0.25, k * 1.3 + 0.25), (-4.2, -3.8), (9.8, 15.0))
            for q, on in zip((-1, 1), arms):
                rock('golem2', (q * 8.0, 0, 16.4), (3.6, 3.6, 3.2), seed + q, 12, 0.8)
                if not on:
                    rock('lawa', (q * 10.2, -0.6, 14.4), (1.5, 1.5, 1.5), seed + 9, 9, 0.9)
                    continue
                hull('golem', [(q * a, b_, c) for a, b_, c in ((7.6, 1.6, 14.6), (10.6, 1.6, 14.6), (7.8, -1.6, 14.6), (10.6, -1.6, 14.6), (8.6, 1.6, 8.4), (11.6, 1.6, 8.4), (8.6, -2.0, 8.4), (11.4, -2, 8.4))])
                hull('golem2', [(q * a, b_, c) for a, b_, c in ((8.0, 2.0, 8.8), (12.2, 2.0, 8.8), (8.0, -2.6, 8.8), (12.2, -2.6, 8.8), (8.0, 2.2, 3.6), (12.6, 2.2, 3.6), (8.0, -3.0, 3.6), (12.6, -3, 3.6))])
            if headed:
                with place((0, -1.4, 17.6), s=0.34):
                    head(1.0, not lit)
        if seated:
            sbox((-8.4, 8.4), (-4, 5.4), (0, 16))
            sbox((-6.2, 6.2), (-11.4, -4), (0, 5.2))
        else:
            sbox((-10.5, 10.5), (-4.0, 3.8), (0, 20))


# ---------------------------------------------------------------- 1: the gate of two giants
def giant(s, broken):
    """One of the two basalt giants grown out of the gate's stone; s: its side. Its inner hand holds the lintel, its outer
    fist stands on the ground before the wall."""
    with place((s * 29.5, 0, 0)):
        # the seat of rough columns it rises from
        rr = random.Random(40 + s)
        for i in range(9):
            column(-15 + i * 3.9, -183.5 - 1.4 * (i % 2), 3.0, rr.uniform(9, 17), 300 + i + (s > 0) * 20)
        # belly, chest, the furnace grille in it
        hull('golem2', [(x, y, z) for x, y, z in mir([(14, -166, 6), (13.5, -181, 6), (15.5, -166, 26), (15.0, -183, 26)])])
        hull('golem', [(x, y, z) for x, y, z in mir([(13.5, -166, 23), (13.0, -185, 24), (17.5, -166, 43), (16.0, -186.5, 40), (9, -167, 51), (9, -181, 50)])])
        hull('zel', [(x, y, z) for x in (-7.4, 7.4) for y in (-187.4, -183) for z in (25.4, 38.4)] + [(0, -187.0, 41.5), (0, -183, 41.5)])
        quad('lawa', [(-6.0, -187.5, 26.8), (6.0, -187.5, 26.8), (6.0, -187.5, 37.2), (0, -187.5, 39.8), (-6.0, -187.5, 37.2)], (0, -1, 0))
        for k in range(-2, 3):
            hull('zel', [(k * 2.4 + a, b_, z) for a in (-0.55, 0.55) for b_ in (-188.3, -187.4) for z in (26.0, 40.0 - abs(k))])
        for sd, u, v0, v1 in ((50, -s * 11.6, 25, 40), (52, s * 11.4, 27, 44)):
            cracked(lambda p, q: (p, -185.35 - (q - 24) * 0.1, q), u, v0, v1, sd + s, 0.45, (0, -1, 0), 1.0)
        # lava from the grille into the basin at its feet
        hull('lawa', [(x, y, z) for x, y, z in ((-2.4, -187.6, 27), (2.4, -187.6, 27), (-2.0, -189.4, 26), (2.0, -189.4, 26), (-2.6, -190.2, 1.6), (2.6, -190.2, 1.6), (-2.6, -188.6, 1.6), (2.6, -188.6, 1.6))])
        hull('zel2', [(x, y, z) for x in (-3.4, 3.4) for y, z in ((-187, 24.0), (-190.0, 25.2), (-190.0, 26.4), (-187, 26.6))])
        basin(0, -193.5, 6.2, 3.4, 2.4, 10)
        # shoulders of broken rock, spikes of iron on them
        for q in (-1, 1):
            rock('golem2', (q * 17.5, -176, 43), (9.0, 10.0, 8.2), 60 + q + s * 3, 16, 0.8)
            for k in range(3):
                thorn((q * (15 + k * 3.6), -178 + k * 2.4, 48.6 - k * 1.2), 0 if q > 0 else PI, 11 - k * 2, 1.7, 3.4, 1.4, 'rdza', 5, 3)
        # the outer arm: down to a fist on the ground; the inner: across to the lintel
        hull('golem', [(s * x, y, z) for x, y, z in ((16, -172, 42), (25, -172, 42), (16, -183, 42), (25, -183, 40), (19, -180, 22), (28.5, -180, 22), (19, -190, 23), (28.5, -190, 23))])
        hull('golem2', [(s * x, y, z) for x, y, z in ((18, -179, 24), (30, -179, 24), (18, -192, 25), (30, -192, 25), (19.4, -184, 8), (28.6, -184, 8), (19.4, -195, 8), (28.6, -195, 8))])
        frustum('rdza', (s * 24, -188.0), 7.6, 7.2, 13, 17, 6, 0.5)
        fist('golem', (s * 24, -190.5, 5.0), 7.4, 0, 70 + s)
        hull('golem', [(-s * x, y, z) for x, y, z in ((13, -181, 44), (13, -188, 42), (13, -181, 34), (13, -187, 34), (20, -183, 45), (20, -192, 44), (20, -184, 36), (20, -192, 36))])
        fist('golem2', (-s * 21.5, -190.0, 40.5), 5.2, 0, 74 + s)
        with place((0, -178.5, 50.0), rz=-s * 0.10, rx=0.06):
            head(1.32, broken)
    sbox((12.0, 58) if s > 0 else (-58, -12.0), (-190, -163.5), (0, 60))
    scyl(s * 29.5, -193.5, 6.2, (0, 3.4))
    lamp((s * 29.5, -197, 12), 44, 2.0, FIRE, 1500)


def volcano(cx, cy, z0, r, h, seed):
    """The cracked volcano's tooth over the passage: a jagged cone with a burning mouth, lava down its face."""
    rr = random.Random(seed)
    n = 9
    R = [1.0, 0.72, 0.50, 0.34]
    Z = [0, 0.38, 0.72, 1.0]
    j = [[rr.uniform(0.9, 1.1) for _ in range(n)] for _ in R]
    rings = [[(cx + r * R[i] * j[i][k] * math.cos(2 * PI * k / n), cy + 0.62 * r * R[i] * j[i][k] * math.sin(2 * PI * k / n), z0 + h * Z[i] + (rr.uniform(-0.05, 0.05) * h if i == 3 else 0)) for k in range(n)] for i in range(4)]
    loft('baz3', rings)
    top = rings[-1]
    loft('lawa2', [[(cx + (x - cx) * 0.75, cy + (y - cy) * 0.75, z0 + h * 0.93) for x, y, z in top], [(cx, cy, z0 + h * 1.06)]])
    for k in range(n):                                      # the broken rim
        x, y, z = top[k]
        hull(BAS[k % 3], [(x + a, y + b_, z - 3) for a in (-1.7, 1.7) for b_ in (-1.4, 1.4)] + [(x + (x - cx) * 0.12, y + (y - cy) * 0.12, z + (4.6 if k % 2 else 2.2))])
    # streams on the side to the road and to the yard
    for face, ks in ((-1, (6, 7)), (1, (2,))):
        for k in ks:
            for i in range(3):
                a, b_ = Vector(rings[3 - i][k]), Vector(rings[2 - i][k])
                beam('lawa' if i else 'lawa2', a, b_, 1.5 - 0.2 * i, 2.6 - 0.5 * i)
    lamp((cx, cy - r * 0.62 - 6, z0 + h * 0.8), 50, 1.8, FIRE, 2400)


def gate_file():
    part('gate')
    y0, y1 = GATE
    for s in (-1, 1):
        giant(s, s < 0)
        # the block behind the giants, its passage faced with ribs of iron
        boxr('baz', sorted((s * 12.6, s * 45)), (y0 + 2, y1), (-1, 47))
        boxr('baz3', sorted((s * 12.2, s * 46)), (y0 + 1, y1 + 0.8), (-1, 6))
        for k in range(3):
            y = y0 + 3 + k * 6
            boxr('zel', sorted((s * 12.0, s * 13)), (y - 0.9, y + 0.9), (0, 30))
        for k, x in enumerate((16.5, 24, 31.5, 39)):       # the yard's side
            hull('baz3' if k % 2 else 'baz2', [(s * x + a, b_, z) for a in (-1.8, 1.8) for b_, z in ((y1 - 1, -1), (y1 + 2.8, -1), (y1 + 1.2, 40), (y1 - 1, 43))])
        for x in (20.2, 35.2):
            quad('okno', [(s * x + a, y1 + 0.5, z) for a, z in ((-1.1, 24), (1.1, 24), (1.0, 31), (-1.0, 31))], (0, 1, 0))
            boxr('zel', (s * x - 1.9, s * x + 1.9), (y1, y1 + 0.9), (31, 32.4))
        cracked(lambda u, v: (u, y1 + 0.35, v), s * 27.8, 6.5, 24, 91 + s, 0.5, (0, 1, 0))
        cracked(lambda u, v: (s * 12.45, u, v), y0 + 6, 6.2, 22, 95 + s, 0.4, (-s, 0, 0), 0.9)
        # the leaves of the gate, thrown open on the yard's side
        with place((s * 15.0, y1 + 3.0, 0), 1.25 if s > 0 else PI - 1.25):
            for k in range(3):
                boxr(('zel', 'rdza', 'zel')[k], (0.2 + k * 3.7, 3.75 + k * 3.7), (-0.7, 0.7), (0.3, 24 + (k % 2) * 1.5))
            for z in (4, 12, 20):
                boxr('zel2', (0, 11), (-1.1, 1.1), (z, z + 1.5))
            sbox((0, 11.3), (-1.1, 1.1), (0, 24))
        with place((s * 24.0, -209, 0)):
            brazier(0, 0, 3.6, 1.5, 60 + s, None)
        banner(mtx((s * 66, -177.9, 25.0), (0.05, 0, -0.04)), 9, 18, 70 + s)
        # teeth of iron and basalt before the wall
        rr = random.Random(20 + s)
        for i in range(5):
            x = s * (56 + i * 8.5)
            thorn((x, -186.5 + rr.uniform(-1, 1), -1), -PI / 2, rr.uniform(9, 13), 1.6, 5.5, 1.0, 'rdza' if i % 2 else 'zel', 5, 4)
            rock(BAS[i % 3], (x + 3.5, -186, 0.2), (2.6, 2.2, 1.9), 100 + i, 9)
        sbox((52, 94) if s > 0 else (-94, -52), (-190, -184), (0, 7))
    # the lintel: one split block of basalt in the giants' hands, the raised teeth of the portcullis under it
    for s in (-1, 1):
        hull('baz2', [(s * x, y, z) for x, y, z in ((0.5, y0 - 5.4, 32.6), (0.9, y0 - 5.4, 46), (17, y0 - 4.4, 31.0), (17, y0 - 4.4, 47), (0.5, y1, 32.6), (0.9, y1, 46), (17, y1, 31), (17, y1, 47))])
    crack(lambda u, v: (u, y0 - 5.35, v), [(-0.2, 33.4), (-1.5, 35.6), (0.9, 38.4), (-0.8, 41.4), (1.4, 43.6), (0.4, 46)], 1.0)
    hull('lawa', [(x, y, z) for x in (-0.8, 0.8) for y in (y0 - 5, y1 - 0.4) for z in (36, 45.8)])
    for k in range(7):
        X = -9.6 + 3.2 * k
        hull('zel', [(X + a, y0 + 5 + b_, 33) for a in (-0.7, 0.7) for b_ in (-0.7, 0.7)] + [(X, y0 + 5, 25.6 - (k % 2) * 1.6)])
    boxr('zel2', (-12.4, 12.4), (y0 + 4.2, y0 + 5.8), (28.6, 30.2))
    volcano(0, (y0 + y1) / 2 + 2, 45, 27, 45, 5)
    sbox((-12.5, 12.5), (y0 - 5, y1), (25.5, 62))
    for (a, b_), w, sd in (((EAST[0], EAST[1]), False, 101), ((WEST[0], WEST[1]), True, 102)):
        wall(a, b_, 25, sd, w, cracks=2)
    bastion(86, -174, 10.5, 31, -0.42, 110)
    chimney(-92, -169, 9.6, 66, 111)
    # the road's last steps: broken plates of iron and basalt
    way([(0, -222), (0, -158)], 10.5, 5, 7.0, 0.10)
    lamp((0, -150, 14), 36, 1.4, FIRE, 700)


def way(pts, half, seed, step=6.6, holes=0.12, mats=PLY):
    """A road of broken plates laid flat along pts."""
    rr = random.Random(seed)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        d = Vector((bx - ax, by - ay))
        n = max(1, round(d.length / step))
        t = d.normalized()
        q = Vector((-t.y, t.x))
        rows = max(1, round(half * 2 / step))
        for i in range(n):
            for k in range(rows):
                if rr.random() < holes:
                    continue
                p = Vector((ax, ay)) + d * ((i + 0.5 + (0.25 if k % 2 else -0.25)) / n) + q * (-half + 2 * half * (k + 0.5) / rows)
                slab(p.x + rr.uniform(-0.3, 0.3), p.y + rr.uniform(-0.3, 0.3), step * 0.55, half / rows * 1.05, math.atan2(t.y, t.x), rr.randrange(10 ** 6), rr.uniform(0.12, 0.26), mats)


# ---------------------------------------------------------------- 2: the muster yard
def hut(x, y, r, h, az, seed):
    """An orc hut: hides over bent tusks, a hole for the smoke, a low mouth with the hearth's light in it."""
    rr = random.Random(seed)
    with place((x, y, 0), az + PI / 2):
        n = 10
        P = [(1.0, 0), (0.98, 0.30), (0.78, 0.64), (0.34, 0.92)]
        R = [[(r * q * math.cos(2 * PI * (k + 0.5) / n), r * q * math.sin(2 * PI * (k + 0.5) / n), h * z + (rr.uniform(-0.03, 0.03) * h if 0 < z < 0.9 else -0.4 * (z == 0))) for k in range(n)] for q, z in P]
        for i in range(3):
            for k in range(n):
                j = (k + 1) % n
                f = [R[i][k], R[i][j], R[i + 1][j], R[i + 1][k]]
                quad(HIDE[(k * 2 + i + seed) % 3], f, (Vector(f[0]) + Vector(f[2])) / 2 - Vector((0, 0, h * 0.2)))
        loft('zel', [ring((0, 0), r * 0.36, n, h * 0.9), ring((0, 0), r * 0.42, n, h * 0.95), ring((0, 0), r * 0.26, n, h * 0.98)])
        quad('zar', ring((0, 0), r * 0.27, n, h * 0.985), (0, 0, 1))
        for k in range(6):
            a = 2 * PI * k / 6 + 0.52
            q = [(r * 1.08 * math.cos(a), r * 1.08 * math.sin(a), -0.6), (r * 1.05 * math.cos(a), r * 1.05 * math.sin(a), h * 0.34), (r * 0.82 * math.cos(a), r * 0.82 * math.sin(a), h * 0.70),
                 (r * 0.5 * math.cos(a), r * 0.5 * math.sin(a), h * 0.98), (r * 0.42 * math.cos(a), r * 0.42 * math.sin(a), h * 1.28)]
            tube('kosc' if k % 2 else 'drewno', q, [0.9, 0.8, 0.65, 0.5, 0], 5)
        # the mouth: a porch of two great tusks and a hide drawn aside
        hull('drewno', [(px, py, z) for px in (-3.6, 3.6) for py in (-r - 1.2, -r + 2.5) for z in (-0.3, 6.4)] + [(0, -r - 1.2, 8.4), (0, -r + 2.5, 8.8)])
        quad('okno', [(-2.5, -r - 1.26, 0), (2.5, -r - 1.26, 0), (2.5, -r - 1.26, 5.4), (0, -r - 1.26, 7.0), (-2.5, -r - 1.26, 5.4)], (0, -1, 0))
        quad('skora3', [(-2.6, -r - 1.36, 0), (-0.5, -r - 1.36, 0), (0.4, -r - 1.36, 6.6), (-2.6, -r - 1.36, 5.6)], (0, -1, 0))
        for s in (-1, 1):
            tusk('kosc', [(s * 3.9, -r - 1.6, -0.5), (s * 4.6, -r - 2.2, 4.5), (s * 3.4, -r - 2.0, 8.6), (s * 0.9, -r - 1.8, 11)], 1.0, 6)
        scyl(0, 0, round(r * 1.04, 2), (0, h * 0.7))
        sbox((-4.4, 4.4), (-r - 2, -r + 3), (0, 8))


def ballista(x, y, rz):
    """An iron ballista on its cart, a bolt laid on, a spare stack beside it."""
    with place((x, y, 0), rz):
        for s in (-1, 1):
            for Y in (-5, 6):
                with place((s * 5.0, Y, 2.8), ry=PI / 2):
                    loft('drewno2', [ring((0, 0), 2.9, 10, -0.6), ring((0, 0), 2.9, 10, 0.6)])
                    loft('rdza', [ring((0, 0), 1.0, 6, -0.95), ring((0, 0), 1.0, 6, 0.95)])
            hull('drewno', [(s * 3.4 + a, b_, z) for a in (-0.7, 0.7) for b_ in (-9, 9) for z in (2.6, 4.4)])
        for Y in (-5, 6):
            boxr('zel', (-5, 5), (Y - 0.5, Y + 0.5), (2.3, 3.3))
        hull('drewno2', [(a, b_, z) for a in (-2.4, 2.4) for b_, z in ((-1.5, 4), (2.5, 4), (0, 9.2), (1.4, 9.2))])
        beam('drewno', (0, 10, 6.6), (0, -12, 11.6), 1.8, 2.4)
        beam('zel2', (0, 10, 7.7), (0, -12, 12.7), 0.5, 1.2)
        for s in (-1, 1):
            tube('rdza', [(s * 1.2, -10.0, 11.4), (s * 6, -10.6, 11.9), (s * 11, -8.2, 11.6), (s * 14, -4.0, 11.0)], [1.5, 1.2, 0.9, 0.4], 6)
            beam('sznur', (s * 13.8, -4.4, 11.0), (0, 5.0, 9.0), 0.26)
        beam('zel', (0, 6, 9.0), (0, -14, 13.6), 0.7)
        hull('zel2', [(a, -14, 13.6 + c) for a, c in ((-1.1, 0), (1.1, 0), (0, 1), (0, -1))] + [(0, -18, 14.5)])
        sbox((-6, 6), (-10, 10), (0, 9.5))
        for k in range(5):
            with place((9.5 + (k % 3) * 1.7 + (k > 2) * 0.85, 1.5, 0.8 + (k > 2) * 1.45), rx=PI / 2):
                loft('drewno2' if k % 2 else 'drewno', [ring((0, 0), 0.75, 6, -6), ring((0, 0), 0.75, 6, 5)])
                loft('zel2', [ring((0, 0), 1.0, 4, 5), [(0, 0, 8.6)]])
        sbox((8.4, 14.2), (-7, 7.6), (0, 2.6))


def pen(x, y, rz, w, d, seed):
    """A pen of iron bars for the riding beasts: a rock den at its back, straw and gnawed bones, its gate ajar."""
    rr = random.Random(seed)
    with place((x, y, 0), rz):
        def bars(a, b_):
            a, b_ = Vector((*a, 0)), Vector((*b_, 0))
            n = max(2, round((b_ - a).length / 2.6))
            for k in range(n + 1):
                p = a.lerp(b_, k / n)
                if k in (0, n):
                    hull('baz2', [(p.x + q * u, p.y + r_ * u, z) for q in (-1, 1) for r_ in (-1, 1) for u, z in ((1.7, -0.5), (1.3, 9.4))])
                    tooth('rdza', p.x, p.y, 9.3, 2.0, 2.0, 3.2, 0, 0.1)
                else:
                    hull('zel', [(p.x + q, p.y + r_, z) for q in (-0.38, 0.38) for r_ in (-0.38, 0.38) for z in (-0.4, 8.6)] + [(p.x, p.y, 10.4)])
            for z in (2.2, 7.0):
                beam('zel2', a + Vector((0, 0, z)), b_ + Vector((0, 0, z)), 0.6, 0.9)
            c = (a + b_) / 2
            L = (b_ - a).length / 2
            if abs(a.y - b_.y) < 0.1:
                sbox((c.x - L - 1.4, c.x + L + 1.4), (c.y - 1.2, c.y + 1.2), (0, 10))
            else:
                sbox((c.x - 1.2, c.x + 1.2), (c.y - L - 1.4, c.y + L + 1.4), (0, 10))
        W, D = w / 2, d / 2
        bars((-W, -D), (-4, -D))
        bars((6, -D), (W, -D))
        bars((-W, -D), (-W, D))
        bars((W, -D), (W, D))
        for k in range(9):
            a = PI * k / 8
            column(W * 0.8 * math.cos(a), D - 2 + 4.5 * math.sin(a), 3.6, 9 + 8 * math.sin(a) + rr.uniform(-1.5, 1.5), seed * 9 + k)
        hull('mrok', [(px, D - 4.9, z) for px, z in ((-4.4, 0), (4.4, 0), (3.6, 5), (0, 7), (-3.6, 5))] + [(0, D, 3)])
        sbox((-W, W), (D - 5, D + 3), (0, 12))
        for k in range(5):
            slab(rr.uniform(-W + 4, W - 4), rr.uniform(-D + 4, D - 8), 3.0, 2.2, rr.uniform(0, 6), seed + k, 0.2, HIDE)
        for k in range(3):
            tusk('kosc', [(-6 + k * 5, -2 + k, 0.2), (-4.5 + k * 5, 0.4 + k, 1.6), (-2 + k * 5, 1.0 + k, 0.5)], 0.6, 5)


def rack(x, y, rz, seed):
    """A rack of orc arms: broad cleavers and a mace leaning on an iron rail."""
    with place((x, y, 0), rz):
        for s in (-1, 1):
            hull('drewno', [(s * 6.2 + a, b_, z) for a in (-0.6, 0.6) for b_, z in ((-1.6, -0.3), (1.6, -0.3), (0, 7.8), (0.8, 7.8))])
        beam('zel', (-6.6, 0, 6.6), (6.6, 0, 6.6), 0.8)
        for k in range(4):
            X = -4.5 + k * 3.0
            beam('drewno2', (X, -1.5, 0.1), (X, -0.6, 4.4), 0.55)
            if k == 2:
                rock('zel', (X, -0.3, 6.2), (1.5, 1.5, 1.7), seed, 12, 1)
            else:
                hull('stal' if k % 2 else 'zel2', [(X + a, -0.6 + 0.18 * (z - 4.4) + b_, z) for a, z in ((-0.5, 4.2), (0.6, 4.2), (1.7, 8.6), (-0.5, 10.6), (-0.7, 8)) for b_ in (-0.2, 0.2)])
        sbox((-7, 7), (-1.8, 1.6), (0, 8))


def striker(x, y, rz, seed):
    """A training stump: a basalt post in iron hoops with a dented round shield."""
    with place((x, y, 0), rz):
        frustum('baz2', (0, 0), 1.9, 1.5, -0.5, 8.2 + seed % 3, 6)
        frustum('zel', (0, 0), 1.95, 1.9, 2.0, 3.0, 6)
        with place((0, -1.7, 5.6), rx=PI / 2 - 0.12):
            loft('rdza' if seed % 2 else 'skora3', [ring((0, 0), 2.7, 9, -0.2), ring((0, 0), 2.5, 9, 0.35)])
            loft('zel2', [ring((0, 0), 0.9, 6, 0.3), ring((0, 0), 0.5, 6, 0.9)])
        scyl(0, 0, 2.0, (0, 9))


def barrels(x, y, rz, seed):
    rr = random.Random(seed)
    with place((x, y, 0), rz):
        for k, (a, b_, h) in enumerate(((0, 0, 4.6), (4.1, 0.6, 4.2), (1.7, -3.6, 3.8))):
            loft('drewno2' if k % 2 else 'drewno', [ring((a, b_), 1.6, 8, -0.2), ring((a, b_), 2.0, 8, h / 2), ring((a, b_), 1.6, 8, h)])
            frustum('zel', (a, b_), 2.05, 2.05, h * 0.5 - 0.35, h * 0.5 + 0.35, 8)
        with place((-4.0, -1.0, 0), rr.uniform(-0.3, 0.3)):
            boxr('drewno2', (-1.8, 1.8), (-1.8, 1.8), (-0.1, 3.4))
            for z in (0.4, 2.6):
                boxr('zel', (-1.95, 1.95), (-1.95, 1.95), (z, z + 0.5))
        sbox((-6, 6), (-5.4, 2.6), (0, 4.4))


def inner_wall(y, x0, x1, gaps, h, seed):
    """A wall between two courtyards along y, open at gaps [(a, b)], a pier at both sides of every gap."""
    x = x0
    k = 0
    for a, b_ in list(gaps) + [(x1, None)]:
        wall((x, y), (a - (4.2 if b_ is not None else 0), y), h, seed + k, both=True, cracks=1, w=0.82)
        k += 1
        if b_ is None:
            break
        x = b_ + 4.2
    return


def yard_file():
    part('yard')
    for k, (a, b_) in enumerate(((1, 2), (2, 3))):
        wall(EAST[a], EAST[b_], 24, 120 + k, cracks=2 - k)
        wall(WEST[a], WEST[b_], 24, 124 + k, True, cracks=2 - k)
    drum(130, -126, 11.5, 33, 131)
    fang(-128, -118, 10.0, 74, PI * 0.9, 132)
    # the wall to the forge yard: the middle way 30 wide, the side gap 20 wide in the west; the lava passes under it
    inner_wall(WALL1, -119, 118, ((-95, -75), (-15, 15)), 17, 140)
    for x, r, h in ((-100.2, 4.6, 19), (-69.8, 4.6, 19), (-21, 5.2, 25), (21, 5.2, 25)):
        pier(x, WALL1, r, h, abs(int(x)))
    for s in (-1, 1):        # iron tusks over the middle way, they never meet
        tusk('zel', [(s * 21, WALL1, 20), (s * 22, WALL1, 29), (s * 18, WALL1, 38), (s * 9, WALL1, 44)], 3.3, 8)
        for z, q in ((25, 21.6), (32, 21.0)):
            frustum('rdza', (s * q, WALL1), 3.6, 3.5, z, z + 1.6, 8)
        with place((s * 34, WALL1 - 4.6, 0)):
            banner(mtx((0, 0, 14.5), (0.08, 0, 0)), 7.5, 11.5, 160 + s)
    # the lava's gutter: under the wall in the east and the west, along its foot, down the east side to the quench pool
    gutter([(-50, WALL1), (-50, -91.5)], 170, caps=(False, True))
    gutter([(-50, -91.5), (52, -91.5)], 171, grates=((0, 28, 72),), joints=False)
    gutter([(50, WALL1), (52, -91.5), (54, -141)], 172, grates=((1, 16, 36),), caps=(False, False))
    basin(54, -147, 9.0, 3.0, 1.7, 12, 2.0)
    lamp((54, -145, 7), 40, 2.0, FIRE, 1300)
    lamp((-50, -96, 7), 34, 1.6, FIRE, 700)
    # the west: the warband's huts round their fire
    hut(-95, -139, 11.5, 13.5, 0.35, 1)
    hut(-103, -104, 10.5, 12.5, -0.15, 2)
    hut(-66, -149, 10, 12, 1.15, 3)
    for k in range(8):
        a = 2 * PI * k / 8
        rock(BAS[k % 3], (-71 + 3.8 * math.cos(a), -118 + 3.8 * math.sin(a), 0.4), (1.5, 1.2, 1.2), 400 + k, 9)
    flames((-71, -118, 0.4), 2.6, 7.0, 33)
    lamp((-71, -118, 5), 34, 1.8, EMBER, 900)
    scyl(-71, -118, 4.2, (0, 2.0))
    for k, (x, y, a) in enumerate(((-63, -114, 1.4), (-66, -127, 2.4), (-78, -109, 0.4))):
        with place((x, y, 0), a):
            hull(WOOD[k % 2], [(px, py, z) for px in (-3.8, 3.8) for py, z in ((-1.1, 0), (1.1, 0), (-0.8, 2.0), (0.8, 2.0))])
            sbox((-3.8, 3.8), (-1.1, 1.1), (0, 2.0))
    # the east beyond the gutter: the beasts' pens, the ballista, training stumps; arms under the wall
    pen(98, -108, -PI / 2, 27, 27, 180)
    ballista(83, -147, 0.75)
    for i, (x, y, a) in enumerate(((66, -124, 0.4), (70, -114, 1.2), (66, -103, 1.7))):
        striker(x, y, a, 20 + i)
    brazier(76, -129, 3.4, 1.35, 73, 40)
    rack(-34, -160.0, PI, 9)
    rack(34, -160.0, PI, 10)
    rack(75, -87.5, 0.0, 11)
    barrels(-111, -121, 1.2, 12)
    barrels(104, -88, 0.1, 13)
    # the war drums: hides over iron-hooped bowls, tilted to the ring
    for x, y, q, a in ((-50, -141, 4.6, 0.95), (-45, -150.5, 3.2, 0.6)):
        with place((x, y, 0), a):
            for sx in (-1, 1):
                hull('drewno2', [(sx * q * 0.8 + u, b_, z) for u in (-0.6, 0.6) for b_, z in ((-q * 0.7, -0.3), (q * 0.7, -0.3), (-0.8, q * 0.95), (0.8, q * 1.2))])
            with place((0, 0, q * 1.05), rx=0.5):
                loft('rdza', [ring((0, 0), q * 0.55, 10, -q * 0.75), ring((0, 0), q, 10, 0), ring((0, 0), q * 1.02, 10, q * 0.5)])
                loft('skora2', [ring((0, 0), q * 1.1, 10, q * 0.32), ring((0, 0), q * 1.1, 10, q * 0.56), ring((0, 0), q * 0.92, 10, q * 0.62)])
                frustum('znak', (0, 0), q * 0.42, q * 0.4, q * 0.60, q * 0.64, 7)
            scyl(0, 0, q * 1.05, (0, q * 1.7))
    # the sparring ring: trodden cinders in a ring of half sunk iron plates
    n = 26
    for k in range(n):
        a = 2 * PI * (k + 0.5) / n
        if abs(math.cos(a)) > 0.36:
            with place((27 * math.cos(a), -121 + 27 * math.sin(a), 0), a + PI / 2):
                boxr(('zel', 'rdza', 'zel2')[k % 3], (-2.7, 2.7), (-0.9, 0.9), (-0.4, 0.22))
    way([(0, -156), (0, -97)], 8.0, 15, 6.6, 0.24)
    rr = random.Random(3)
    lie = []
    while len(lie) < 14:
        x, y = rr.uniform(-46, 40), rr.uniform(-150, -100)
        if abs(x) < 13 or abs(math.hypot(x, y + 121) - 27) < 5 or any(math.hypot(x - q[0], y - q[1]) < 8 for q in lie):
            continue
        lie.append((x, y))
        slab(x, y, rr.uniform(2.2, 4), rr.uniform(1.8, 3), rr.uniform(0, 6.28), 800 + len(lie), 0.16)


# ---------------------------------------------------------------- 3: the forge yard
def anvil(x, y):
    """The giants' anvil on its stepped block, the hammer left leaning on it, a blade in the making across its face."""
    with place((x, y, 0), PI / 2):
        boxr('baz3', (-15, 15), (-9, 9), (-0.6, 3.0))
        boxr('baz2', (-12.5, 12.5), (-7.4, 7.4), (3.0, 6.0))
        for s in (-1, 1):
            hull('zel', [(s * a, b_, z) for a, z in ((2, 6), (10.4, 6), (9.6, 8.6), (3.4, 11), (2, 11)) for b_ in (-6.2, 6.2)])
        hull('zel', [(a, b_, z) for a, z in ((-4.6, 8), (4.6, 8), (-4.6, 15.5), (4.6, 15.5)) for b_ in (-4.4, 4.4)])
        hull('zel', [(a, b_, z) for a, b0, z in ((-8, 4.6, 14.0), (9, 4.6, 14.0), (-10.5, 5.8, 17), (10.5, 5.8, 17), (-10.5, 5.8, 20.6), (10.5, 5.8, 20.6)) for b_ in (-b0, b0)])
        boxr('zel2', (-10.6, 10.6), (-6.0, 6.0), (20.6, 21.4))
        loft('zel', [[(-10.4, 5.0 * math.cos(q * PI / 4), 18.2 + 2.6 * math.sin(q * PI / 4)) for q in range(8)], [(-16.5, 3.4 * math.cos(q * PI / 4), 19.4 + 1.9 * math.sin(q * PI / 4)) for q in range(8)], [(-23.5, 0, 21.6)]])
        # the blade: white-hot at one end
        hull('lawa2', [(a, b_, z) for a, b_ in ((-3, -1.6), (-3, 1.6), (6, -1.6), (6, 1.6)) for z in (21.5, 22.4)])
        hull('zar', [(a, b_, z) for a, b_ in ((6, -1.6), (6, 1.6), (12, -1.4), (12, 1.4)) for z in (21.5, 22.3)])
        hull('zel2', [(a, b_, z) for a, b_ in ((12, -1.3), (12, 1.3), (17, -0.7), (17, 0.7)) for z in (21.5, 22.2)])
        # the hammer: its head on the ground, its shaft against the block
        with place((13.0, -13.0, 0), 0.5, rx=-0.30):
            hull('zel2', mir([(6.2, -3.6, 0.4), (6.2, 3.6, 0.4), (6.2, -3.6, 7.8), (6.2, 3.6, 7.8), (4.2, -4.4, 4), (4.2, 4.4, 4)]))
            for s in (-1, 1):
                boxr('rdza', sorted((s * 4.4, s * 5.4)), (-4.0, 4.0), (0.1, 8.1))
            beam('drewno2', (0, 0, 7), (0, 0, 32), 1.7)
            for z in (14, 20, 26):
                boxr('skora3', (-1.2, 1.2), (-1.2, 1.2), (z, z + 2.4))
        sbox((-15.4, 15.4), (-9.4, 9.4), (0, 3.0))
        sbox((-12.6, 12.6), (-7.5, 7.5), (3.0, 6.0))
        sbox((-16, 11), (-6.2, 6.2), (6.0, 21.4))
        sbox((5.5, 20), (-18.5, -9), (0, 9))


def hearth(x, y, rz):
    """The great hearth behind the anvil: a bed of coals under an iron hood and a double chimney, bellows beside it."""
    with place((x, y, 0), rz):
        boxr('baz3', (-15, 15), (-6, 8), (-0.6, 4.4))
        boxr('baz', (-15, 15), (2, 9), (4, 24))
        for s in (-1, 1):
            hull('baz2', [(s * a, b_, z) for a in (11, 15.6) for b_, z in ((-6.6, -0.5), (3, -0.5), (-5.4, 16), (3, 20))])
        quad('lawa', [(-10.8, -5.4, 4.6), (10.8, -5.4, 4.6), (10.8, 2, 4.6), (-10.8, 2, 4.6)], (0, 0, 1))
        quad('zar', [(-10.8, 1.9, 4.6), (10.8, 1.9, 4.6), (10.8, 1.9, 14), (-10.8, 1.9, 14)], (0, -1, 0))
        for k in range(8):
            rock('lawa2' if k % 3 == 0 else 'zuzel', (-9 + 2.6 * k, -2.5 + (k % 3), 4.9), (1.7, 1.4, 1.2), 500 + k, 9)
        loft('zel', [[(a, b_, z) for a, b_ in ((-16, -7.4), (16, -7.4), (16, 8), (-16, 8))] if q == 0 else [(a, b_, z) for a, b_ in ((-7, 0.4), (7, 0.4), (7, 8), (-7, 8))] for q, z in ((0, 15.6), (0, 18), (1, 31))])
        for k in range(5):
            X = -13 + 6.5 * k
            tooth('rdza', X, -7.6, 14.2, 2.6, 0.9, 3.4, 0, 0.6)
        chimney(-6.5, 6, 6.4, 70, 510, solid=False, fins=0)
        chimney(7.5, 7, 5.0, 52, 511, solid=False, fins=0, bands=2)
        flames((0, -2, 5.2), 4.4, 8.0, 512, n=7)
        lamp((0, -9, 12), 54, 2.4, FIRE, 3000)
        sbox((-16, 16), (-7, 10), (0, 31))


def crucible(x, y):
    """A crucible as big as a hut, bedded in a cradle of basalt teeth, pouring over its lip into the basin below."""
    with place((x, y, 0), PI):
        for k in range(8):
            a = 2 * PI * (k + 0.5) / 8
            with place((8.0 * math.cos(a), 8.0 * math.sin(a), 0), a + PI / 2):
                hull('baz2' if k % 2 else 'baz3', [(px, py, z) for px in (-2.4, 2.4) for py, z in ((-3.4, -0.6), (2.6, -0.6), (-2.6, 11), (0.6, 12.4))])
        frustum('baz3', (0, 0), 7, 7, -0.6, 8, 8)
        loft('zel', [ring((0, 0), 5.6, 12, 7), ring((0, 0), 8.8, 12, 12), ring((0, 0), 9.6, 12, 20), ring((0, 0), 10.4, 12, 22.4), ring((0, 0), 8.9, 12, 22.5), ring((0, 0), 8.6, 12, 21)])
        frustum('lawa2', (0, 0), 8.8, 8.4, 20.6, 21.3, 12)
        frustum('rdza', (0, 0), 9.7, 9.8, 15, 17, 12)
        # the lip to the yard, the pour
        hull('zel2', [(px, py, z) for py in (-3.2, 3.2) for px, z in ((8.6, 19.6), (9.0, 22.6), (14.6, 22.0), (14.4, 20.8))])
        hull('lawa2', [(px, py, z) for py in (-2.0, 2.0) for px, z in ((8, 22.5), (14.7, 22.1), (8, 22.9), (14.9, 22.7))])
        hull('lawa', [(px, py, z) for py, w in ((-2.0, 1), (2.0, 1)) for px, z in ((14.3, 22.6), (15.6, 22.4), (15.6, 2.0), (17.4, 2.0))])
        scyl(0, 0, 10.6, (0, 22.4))
        lamp((16, 0, 14), 54, 2.4, FIRE, 2600)


def ingots(x, y, rz, seed, hot=0):
    with place((x, y, 0), rz):
        k = 0
        for lay, n in enumerate((4, 3, 2)):
            for i in range(n):
                X = (i - (n - 1) / 2) * 2.7
                z = lay * 1.6
                hull('zar' if k < hot else ('zel2', 'stal', 'rdza2')[(k + seed) % 3], [(X + a, b_, zz) for a, b_, zz in ((-1.25, -3.2, z), (1.25, -3.2, z), (-1.25, 3.2, z), (1.25, 3.2, z), (-0.9, -2.8, z + 1.5), (0.9, -2.8, z + 1.5), (-0.9, 2.8, z + 1.5), (0.9, 2.8, z + 1.5))])
                k += 1
        sbox((-5.4, 5.4), (-3.3, 3.3), (0, 4.7))


def moulds(x, y, rz):
    """Moulds in the ground with fresh castings cooling in them: blades for giants."""
    with place((x, y, 0), rz):
        for k in range(3):
            X = -7 + 7 * k
            boxr('baz3', (X - 2.9, X + 2.9), (-7.5, 7.5), (-0.4, 1.5))
            m = ('lawa2', 'lawa', 'zar')[k]
            quad(m, [(X - 1.4, -4, 1.58), (X + 1.4, -4, 1.58), (X + 1.6, 4, 1.58), (X, 6.6, 1.58), (X - 1.6, 4, 1.58)], (0, 0, 1))
            quad(m, [(X - 0.6, -6.6, 1.58), (X + 0.6, -6.6, 1.58), (X + 0.6, -4, 1.58), (X - 0.6, -4, 1.58)], (0, 0, 1))
        sbox((-10, 10), (-7.6, 7.6), (0, 1.5))


def forge_file():
    part('forge')
    cliff(EAST[3], EAST[4], 26, 44, 200)
    wall(EAST[4], EAST[5], 27, 201, cracks=2)
    wall(WEST[3], WEST[4], 27, 204, True, cracks=2)
    cliff(WEST[4], WEST[5], 27, 46, 205, True)
    chimney(118, 7, 11, 84, 211)
    bastion(-116, 7, 11.5, 35, 0.15, 212)
    pier(112, -36, 6.4, 31, 5)
    pier(120, -80, 6.4, 30, 11)
    pier(-122, -80, 6.4, 30, 12)
    pier(-108, -34, 6.4, 31, 6)
    # the way through: a paved round of iron and basalt, its inlay still hot; the ground inside is free
    rr = random.Random(5)
    for r, n, w in ((9.0, 8, 4.4), (18.5, 16, 4.2), (30.0, 26, 4.0)):
        for i in range(n):
            if rr.random() < (0.0 if r < 20 else 0.16):
                continue
            a = 2 * PI * (i + 0.5) / n
            slab(r * math.cos(a), -37 + r * math.sin(a), w, r * PI / n * 0.96, a, 900 + i + int(r), rr.uniform(0.14, 0.26), ('zel2', 'plyta', 'zel') if r == 18.5 else PLY)
    for r, n in ((13.6, 24), (24.2, 36)):
        for k in range(n):
            if (k * 7) % 11 == 3:
                continue
            a0, a1 = 2 * PI * (k + 0.06) / n, 2 * PI * (k + 0.94) / n
            quad('zar' if r > 20 else 'lawa', [(q * math.cos(a), -37 + q * math.sin(a), 0.34) for q, a in ((r - 0.5, a0), (r + 0.5, a0), (r + 0.5, a1), (r - 0.5, a1))], (0, 0, 1))
    way([(0, WALL1 + 5), (0, -72)], 11.0, 25, 6.4, 0.08)
    way([(0, -2), (0, WALL2 + 4)], 11.0, 26, 6.4, 0.08)
    # the west gutter past the anvil, the east one through the crucible's basin
    gutter([(-62, WALL2), (-50, -7), (-50, WALL1)], 220, grates=((1, 6, 26), (1, 40, 60)), caps=(False, False))
    gutter([(62, WALL2), (59, -6)], 221, caps=(False, False))
    gutter([(57, -55), (50, WALL1)], 222, grates=((0, 4, 23.5),), caps=(False, False))
    gutter([(59, -6), (57, -55)], 223, grates=((0, 7, 27),), caps=(True, False))
    basin(58, -46, 9.5, 3.2, 1.9, 12, 2.0)
    crucible(74.5, -46)
    # the west: the anvil, the hearth, castings
    anvil(-76, -35)
    hearth(-97, -35, PI / 2)
    moulds(-92, -5, 0.2)
    ingots(-63.5, -70.5, 0.0, 1, 3)
    ingots(-66, -6, 1.3, 2)
    # the east: the smelter's shaft behind the crucible, a golem not finished yet, its arm beside it
    with place((99, -44, 0)):
        loft('baz', [ring((0, 0), 11, 6, -1), ring((0, 0), 8.6, 6, 26), ring((0, 0), 5.0, 6, 40)])
        for z, r in ((10, 10.4), (22, 9.2), (34, 6.9)):
            frustum('rdza', (0, 0), r, r - 0.3, z, z + 2, 6)
        frustum('lawa2', (0, 0), 4.2, 2.0, 39.6, 41.5, 6)
        hull('zel', [(a, b_, z) for a, z in ((-13.5, 22.4), (-7, 26), (-13.5, 24.4), (-7, 28.4)) for b_ in (-2.6, 2.6)])
        hull('lawa', [(a, b_, z) for a, z in ((-14.4, 24.2), (-7, 28.2), (-14.4, 24.9), (-7, 29)) for b_ in (-1.7, 1.7)])
        scyl(0, 0, 10.8, (0, 38))
    golem(90, -67.5, -0.75 - PI / 2 + 0.2, 1.25, 230, seated=True, arms=(0, 1), lit=False)
    with place((72, -68, 0), 0.5):
        hull('golem', [(a, b_, z) for a in (-4.4, 3.4) for b_ in (-2, 2) for z in (0, 4)])
        rock('golem2', (6.4, 0, 2.6), (3.4, 3.0, 3.0), 232, 12, 0.85)
        rock('lawa', (-4.6, 0, 2.1), (1.0, 1.5, 1.5), 233, 9, 0.9)
        sbox((-5, 9.5), (-3, 3), (0, 5))
    ingots(79, -20, 1.4, 3, 1)
    barrels(101, -17, 0.8, 234)
    rack(-103, -61.0, PI / 2 + 0.2, 235)
    # the wall to the golems' yard: the middle way 30 wide under a yoke of iron, the side gap 20 wide in the east
    inner_wall(WALL2, -112, 113, ((-15, 15), (74.5, 94.5)), 20, 260)
    for x, r, h in ((-21.8, 6.0, 26), (21.8, 6.0, 26), (69.2, 4.6, 23), (99.8, 4.6, 23)):
        pier(x, WALL2, r, h, abs(int(x)))
    for s in (-1, 1):
        hull('zel', [(s * a, b_, z) for a, z in ((0.0, 33), (0.0, 38.5), (14, 28), (23, 25), (23, 30), (12, 35)) for b_ in (WALL2 - 2.4, WALL2 + 2.4)])
        for x, z in ((7, 35.5), (13, 33.5), (19, 30.6)):
            tooth('rdza', s * x, WALL2, z, 3.4, 3.0, 7.0, 0, 0.12)
            hull('zel2', [(s * x + a, WALL2 + b_, z - 6) for a in (-1.2, 1.2) for b_ in (-1.2, 1.2)] + [(s * x, WALL2, z - 10.5)])
    hull('rdza', [(a, b_, z) for a, z in ((-6, 33), (-4.4, 40), (4.4, 40), (6, 33), (0, 29.4)) for b_ in (WALL2 - 3.4, WALL2 + 3.4)])
    sign(mtx((0, WALL2 - 3.6, 35.0)), 8.6, 'lawa', 'lawa2')
    sbox((-20, 20), (WALL2 - 3.5, WALL2 + 3.5), (24, 40))
    for s in (-1, 1):
        with place((s * 38, WALL2 - 4.8, 0)):
            banner(mtx((0, 0, 17.0), (0.08, 0, 0)), 8.0, 13.5, 270 + s)


# ---------------------------------------------------------------- 4: the golems' yard, the Elite's terrace, the furnace keep
def elite_place():
    ex, ey = ELITE
    z = ELITE_Z
    n = 16
    loft('baz3', [ring(ELITE, ELITE_R + 0.6, n, -1), ring(ELITE, ELITE_R - 0.2, n, z - 0.2)])
    for i in range(n):                                      # an iron edge in plates, open to the stair and the ramps
        a0, a1 = 2 * PI * (i + 0.5) / n, 2 * PI * (i + 1.5) / n
        am = (a0 + a1) / 2
        x, y = math.cos(am) * ELITE_R, math.sin(am) * ELITE_R
        if (y < -18) or abs(y) < 8:
            continue
        P = [(ex + q * math.cos(a), ey + q * math.sin(a), zz) for a in (a0 + 0.012, a1 - 0.012) for q, zz in ((ELITE_R - 1.6, z - 1), (ELITE_R + 0.9, z - 2.6), (ELITE_R + 0.5, z + 0.5), (ELITE_R - 1.6, z + 0.5))]
        hull('rdza' if i % 2 else 'zel', P)
    rr = random.Random(17)
    for r, m, w in ((26.4, 24, 3.4), (18.0, 16, 4.2), (6.6, 6, 6.0)):
        for i in range(m):
            a = 2 * PI * (i + 0.5) / m
            with place((0, 0, z - 0.1)):
                slab(ex + r * math.cos(a), ey + r * math.sin(a), w * 0.96, r * PI / m * 0.97, a, 1000 + i + int(r), 0.2, PLY if r != 18.0 else ('zel', 'plyta3', 'zel2'))
    for r, m in ((22.4, 32), (13.4, 20)):                   # molten seams between the rings, broken here and there
        for k in range(m):
            if (k * 5) % 9 == 4:
                continue
            a0, a1 = 2 * PI * (k + 0.05) / m, 2 * PI * (k + 0.95) / m
            quad('lawa' if r > 20 else 'lawa2', [(ex + q * math.cos(a), ey + q * math.sin(a), z + 0.22) for q, a in ((r - 0.42, a0), (r + 0.42, a0), (r + 0.42, a1), (r - 0.42, a1))], (0, 0, 1))
    scyl(ex, ey, ELITE_R - 0.3, (0, z))
    y0, y1, hw = STAIR
    steps = 7
    run = (y1 - y0) / steps
    for k in range(steps):
        ya = y0 + run * k
        boxr(PLY[k % 3], (-hw - 0.4 * (steps - k), hw + 0.4 * (steps - k)), (ya, ey - 12 if k == steps - 1 else ya + run + 0.6), (-0.5, k + 1.0 - (0.06 if k == steps - 1 else 0)))
    sbox((-hw - 0.5, hw + 0.5), (y0 - 0.6, y1 - 1.0), (0, z), kind='ramp')
    sbox((-hw - 0.5, hw + 0.5), (y1 - 1.0, ey - 12), (0, z))
    for s in (-1, 1):
        # the stair's cheeks: two pylons like teeth with fire in their crowns
        x = s * (hw + 5.6)
        boxr('baz3', (x - 4.2, x + 4.2), (y0 + 2.4, y1 + 7.6), (-1, z + 2.4))
        for k in range(4):
            yy = y0 + 4.6 + k * 5.0
            for q in (-1, 1):
                hull('zel' if k % 2 else 'rdza', [(x + q * a, yy + b_, zz) for a, zz in ((4.0, -0.5), (5.3, -0.5), (4.6, z + 2.0), (4.0, z + 2.0)) for b_ in (-1.1, 1.1)])
        boxr('plyta2', (x - 4.7, x + 4.7), (y0 + 1.9, y1 + 8.1), (z + 2.4, z + 3.2))
        hull('zel', [(x + a, y0 + b_, zz) for a, zz in ((-3.4, 1.0), (3.4, 1.0), (3.4, z - 0.4), (0, z + 1.4), (-3.4, z - 0.4)) for b_ in (1.9, 3)])
        sign(mtx((x, y0 + 1.8, z * 0.56)), 5.6, 'lawa', 'lawa2')
        with place((x, y0 + 7.5, z + 2.3)):
            hull('baz', [(a * q, b_ * q, zz) for a in (-1, 1) for b_ in (-1, 1) for q, zz in ((3.3, 0), (2.2, 13))])
            boxr('rdza', (-2.9, 2.9), (-2.9, 2.9), (7.4, 9.2))
            cracked(lambda u, v: (u, -3.42 + v * 0.085, v), 0, 0.2, 7, 540 + s, 0.34, (0, -1, 0), 0.7)
        brazier(x, y0 + 7.5, 0, 1.5, 550 + s, 44, False, z + 15.3)
        sbox((x - 4.4, x + 4.4), (y0 + 2.4, y1 + 7.6), (0, z + 2.5))
        scyl(x, y0 + 7.5, 3.6, (z + 2.5, z + 16))
        # the side ramps down to the yard's aisles
        R0, R1 = ELITE_R - 1.0, ELITE_R + 16.0
        with place((ex, ey, 0), 0 if s > 0 else PI):
            hull('plyta', [(R0, y, q) for y in (-6, 6) for q in (-0.5, z)] + [(R1, y, q) for y in (-6, 6) for q in (-0.5, 0.05)])
            for k in range(7):
                t = (k + 0.5) / 7
                X, Z = R0 + (R1 - R0) * t, z * (1 - t)
                hull('zel' if k % 2 else 'zel2', [(X + d, y, Z - d * z / 17.0 + q) for d in (-0.6, 0.6) for y in (-5.6, 5.6) for q in (-0.2, 0.14)])
            for sy in (-1, 1):
                hull('baz3', [(X, y, q) for X, zt in ((R0 - 0.6, z + 1.5), (R1, 1.3)) for y in (sy * 6.0, sy * 7.6) for q in (-0.5, zt)])
            with place(((R0 + R1) / 2, 0, 0), PI / 2):
                sbox((-6.1, 6.1), (-8.5, 8.5), (0, z), kind='ramp')
                for sy in (-1, 1):
                    sbox((6.0, 7.6) if sy > 0 else (-7.6, -6.0), (-8.5, 0), (0, 4.4))
                    sbox((6.0, 7.6) if sy > 0 else (-7.6, -6.0), (0, 8.5), (0, 8.2))


def keep():
    F = FRONT
    # the body in three battered tiers, narrower and narrower; the lowest is the jaw
    def tier(m, x0, x1, ya0, ya1, yb, z0, z1):
        hull(m, [(s * x, y, z) for s in (-1, 1) for x, y, z in ((x0, ya0, z0), (x0, yb, z0), (x1, ya1, z1), (x1, yb - 1, z1))])
    for s in (-1, 1):       # the jaw's two sides: between them the maw
        hull('baz', [(s * x, y, z) for x, y, z in ((14.5, F, -1), (43, F + 4, -1), (43, 206, -1), (14.5, 206, -1), (14.5, F + 1, 37), (39, F + 5, 46), (39, 204, 46), (14.5, 204, 46))])
        hull('baz3', [(s * x, y, z) for x, y, z in ((14.2, F - 1.0, -1), (45, F + 2.4, -1), (45, 207, -1), (14.2, 207, -1), (14.2, F - 0.6, 12), (44, F + 3, 11), (44, 206, 11), (14.2, 206, 12))])
    boxr('baz3', (-15, 15), (F + 13, 200), (-1, 46))
    hull('baz', [(s * x, y, z) for s in (-1, 1) for x, y, z in ((14.8, F + 1.2, 36), (14.8, 200, 36), (39, F + 5, 45.9), (39, 204, 45.9), (14.8, F + 1.2, 45.9))])
    tier('baz2', 38, 33, F + 6, F + 9, 203, 45.5, 78)
    tier('baz', 31, 27, F + 11, F + 14, 201, 77.5, 104)
    # the maw: a hall of fire behind teeth of iron
    quad('lawa', [(-14.4, F + 12.6, 6), (14.4, F + 12.6, 6), (14.4, F + 12.6, 36), (-14.4, F + 12.6, 36)], (0, -1, 0))
    hull('lawa2', [(-8, F + 12.2, 8), (8, F + 12.2, 8), (9, F + 12.2, 18), (0, F + 12.2, 29), (-9, F + 12.2, 18), (0, F + 12.4, 15)])
    boxr('baz3', (-15, 15), (F - 0.6, F + 13), (6, 10.6))
    for k in range(7):
        x = -12 + 4 * k
        tooth('zel', x, F + 1.8, 10.4, 3.3, 2.6, 7.4 if k % 2 else 10.2, 0.4, 0.12)
        hull('zel2', [(x + a * 1.65, F + 1.6 + b_, 37) for a in (-1, 1) for b_ in (-1.4, 1.4)] + [(x, F + 1.2, 29.0 if k % 2 else 25.6)])
    hull('rdza', [(s * x, y, z) for s in (-1, 1) for x, y, z in ((16.5, F - 0.6, 36), (17.5, F - 0.6, 41.5), (16.5, F + 3, 36), (17.5, F + 3, 41.5), (8, F - 1.4, 43), (8, F + 3, 43), (9, F - 1.4, 36))])      # the upper lip
    hull('rdza', [(s * x, y, z) for s in (-1, 1) for x, y, z in ((16.0, F - 2.2, 6.4), (18.5, F - 1.6, 13), (16, F + 2, 6.4), (18.5, F + 2, 13), (13, F - 2.4, 10.8), (13, F + 2, 10.8))])                          # the lower
    for s in (-1, 1):
        tusk('kosc', [(s * 21, F + 2, 12), (s * 22.6, F - 4.6, 14.5), (s * 24.6, F - 7.4, 22), (s * 25.0, F - 7.0, 31), (s * 22.6, F - 5.0, 40)], 4.0, 8)
        frustum('zel', (s * 21.9, F - 1.0), 5.2, 4.9, 9.6, 14.0, 8)
        # cheek plates, riveted
        hull('zel', [(s * x, y, z) for x, y, z in ((20, F - 0.6, 26), (36, F + 2.6, 24), (39, F + 3.2, 40), (22, F + 0.2, 44), (20, F + 5, 26), (36, F + 7, 24), (39, F + 8, 40), (22, F + 5, 44))])
        for x, z in ((23, 28.4), (34.4, 27), (36.2, 38), (24.6, 41.4)):
            rock('zel2', (s * x, F + 0.2 + (x - 21) * 0.18, z), (1.1, 0.8, 1.1), 5, 8, 1)
        # eyes: burning slits under a brow like an axe
        hull('mrok', [(s * x, y, z) for x, y, z in ((5, F + 5.4, 53), (5, F + 5.4, 62), (28, F + 6.4, 57), (28, F + 6.4, 66), (16, F + 9, 60), (16, F + 5.4, 50.5))])
        hull('lawa2', [(s * x, y, z) for x, y, z in ((7.5, F + 4.8, 55.0), (8.5, F + 4.8, 58.8), (24, F + 5.4, 63.4), (24.5, F + 5.4, 60.6), (15, F + 4.8, 54.4), (16, F + 8, 58))])
        hull('baz3', [(s * x, y, z) for x, y, z in ((1.6, F - 1.6, 57.5), (1.6, F - 0.6, 65.5), (32, F + 2.6, 67.0), (37, F + 6, 74.5), (35, F + 8, 66), (1.6, F + 10, 62), (30, F + 10, 78), (6, F + 6, 73))])
        hull('baz2', [(s * x, y, z) for x, y, z in ((22, F + 3.4, 44.5), (35.5, F + 5.6, 45.5), (36.4, F + 6, 55), (25, F + 3.8, 52.4), (35, F + 9, 45), (24, F + 9, 46))])
        # the fall beside the keep: from the wing's spout into the pool where the gutters begin
        with place((s * 58, 170, 0), -s * 0.10):
            hull('baz3', [(a, b_, z) for a, b_, z in ((-15, -5, -1), (15, -5, -1), (-15, 12, -1), (15, 12, -1), (-13, -3, 40), (12, -3, 34), (-13, 11, 40), (12, 11, 34))])
            for k in range(5):
                x = -12 + 6 * k
                if k != 2:
                    column(x, -5.6, 3.4, 30 - abs(k - 2) * 5 + (k % 2) * 4, 700 + k + (s > 0) * 9)
                tooth('rdza' if k % 2 else 'baz', x, 0, 36 - 0.18 * (x + 12), 4.6, 4, 8 if k % 2 else 5.5, 0, 0.25)
            hull('zel2', [(a, b_, z) for a in (-4.4, 4.4) for b_, z in ((-3, 25.6), (-9.6, 26.4), (-9.6, 28.6), (-3, 29.6))])
            hull('lawa', [(a, b_, z) for a, b_, z in ((-3.2, -3, 29.8), (3.2, -3, 29.8), (-3.2, -10, 29.0), (3.2, -10, 29.0), (-3.0, -11.4, 27), (3.0, -11.4, 27), (-3.6, -13.0, 1.8), (3.6, -13.0, 1.8), (-3.6, -11, 1.8), (3.6, -11, 1.8))])
            hull('lawa2', [(a, b_, z) for a, b_, z in ((-1.0, -11.0, 27.6), (0.8, -11.2, 27.6), (-1.6, -13.3, 1.9), (0.2, -13.3, 1.9), (-0.4, -11, 10))])
            sbox((-15.4, 15.4), (-6, 13), (0, 34))
        for k in range(4):                                  # the crown: great teeth of basalt sheathed in iron
            x = 6 + k * 8.4
            hh = (26, 19, 24, 15)[k]
            zz = 103 if k < 3 else 77
            tooth('zel' if k % 2 else 'baz3', s * min(x, 32), F + 17 if k < 3 else F + 12, zz, 7.2, 6.5, hh, -4.5, 0.12)
            frustum('rdza', (s * min(x, 32), F + 16.6 if k < 3 else F + 11.6), 5.0, 4.6, zz + 1.5, zz + 4, 4, 0.5)
    # the nose: two vents
    hull('baz3', mir([(5.2, F - 1.6, 44), (6.4, F + 4, 43.6), (2.0, F - 0.6, 57), (3.4, F + 6, 58), (3.0, F - 3.4, 45.5)]))
    for s in (-1, 1):
        hull('lawa', [(s * x, y, z) for x, y, z in ((1.0, F - 3.3, 46.2), (3.0, F - 2.7, 46.0), (2.6, F - 2.4, 49), (1.2, F - 2.8, 49), (2, F, 47))])
    for s in (-1, 1):
        for x0, x1 in ((2.0, 11.6), (12.8, 22.4)):
            hull('rdza' if x0 > 10 else 'zel', [(s * x, y, z) for x, z in ((x0, 89), (x1, 89), (x1 - 0.8, 99.5), ((x0 + x1) / 2, 102.6), (x0 + 0.4, 99.5)) for y in (F + 11.0 + (z - 77.5) * 0.113 + o for o in (-1.1, 1.0))])
            for x in (x0 + 1.4, x1 - 1.4):
                rock('stal', (s * x, F + 11.2, 91), (0.9, 0.7, 0.9), 4, 8, 1)
        hull('baz3', [(s * x, y, z) for x, y, z in ((33, F + 9, 46), (40.5, F + 9, 46), (33, F + 22, 46), (41, F + 22, 46), (30, F + 12, 80), (33.6, F + 12, 78), (30, F + 21, 80), (33.6, F + 21, 78))])
        tusk('baz3', [(s * 32, F + 16, 72), (s * 43, F + 13, 75), (s * 50, F + 9, 84), (s * 51, F + 6, 97), (s * 46, F + 5, 108)], 6.0, 8)      # the helmet's horns
        for x, y, z, q in ((40.5, F + 13.6, 74.2, 6.0), (47.5, F + 10.8, 80, 5.3)):
            rock('rdza', (s * x, y, z), (q, q, q), 61, 13, 0.9)
    # belts of iron over the upper tiers, molten cracks
    hull('zel', [(s * x, y, z) for s in (-1, 1) for x, y, z in ((30.4, F + 11.0, 82), (30.4, 202, 82), (29.6, F + 11.6, 87), (29.6, 201.6, 87))])
    for s, u, a, b_ in ((-1, 25, 88, 103), (1, 25.4, 88, 102)):
        cracked(lambda p, q: (p, F + 11.0 + (q - 77.5) * 3 / 26.5 - 0.25, q), s * u, a, b_, 610 + s, 0.7, (0, -1, 0), 2.0)
    for s in (-1, 1):
        cracked(lambda p, q: (s * (43.35 - (q + 1) * 4 / 47), p, q), 172, 11, 38, 620 + s, 0.8, (s, 0, 0), 2.4)
    # three stacks behind the brow, all unlike in height
    chimney(-19, 190, 12, 152, 630, solid=False, z0=70, fins=0)
    chimney(10, 193, 14, 186, 631, solid=False, z0=70, fins=0, bands=4)
    chimney(33, 192, 8.5, 122, 632, solid=False, z0=40, fins=0, bands=2)
    for i, (x, y, h) in enumerate(((-46, 196, 58), (-41, 206, 72), (-28, 211, 50), (-14, 213, 64), (2, 214, 54), (18, 212, 70), (31, 210, 60), (45, 204, 48), (49, 194, 62))):
        column(x, y, 7.4, h, 640 + i)
    sbox((-43, 43), (F - 1.0, 207), (0, 100))
    lamp((0, F - 6, 24), 60, 2.8, FIRE, 5200)
    lamp((0, F - 14, 62), 60, 1.6, FIRE, 4200)


def longhouse(x, y, rz):
    """The warlord's hall: basalt walls bent inward, a roof of iron scales over a spine of tusks, a mouth with a fire in it."""
    with place((x, y, 0), rz):
        L, W, h = 23, 11.5, 11
        prism('baz2', [(-W, -1), (W, -1), (W - 1.4, h), (-W + 1.4, h)], -L, L)
        prism('baz3', [(-W - 1.0, -1), (W + 1.0, -1), (W + 0.5, 3), (-W - 0.5, 3)], -L - 0.8, L + 0.8)
        rr = random.Random(8)
        for s in (-1, 1):
            for k in range(4):
                t0, t1 = k / 4, (k + 1.18) / 4
                y0_, y1_ = (W + 1.8) * (1 - t0), (W + 1.8) * (1 - min(1, t1))
                z0_, z1_ = h - 1.2 + 11.5 * t0 ** 0.85, h - 1.2 + 11.5 * min(1, t1) ** 0.85
                for i in range(5):
                    a, b_ = -L - 1.6 + (2 * L + 3.2) * i / 5, -L - 1.6 + (2 * L + 3.2) * (i + 1) / 5
                    j = rr.uniform(-0.2, 0.2)
                    hull(('zel', 'rdza', 'zel2', 'zel', 'rdza2')[(i * 2 + k + (s > 0)) % 5], [(p, s * q, z + j) for p in (a + 0.12, b_ - 0.12) for q, z in ((y0_, z0_ - 0.4), (y0_ + 0.3, z0_ + 0.5), (y1_, z1_), (y1_, z1_ - 1.0))])
        for x_ in (-L + 0.4, L - 0.4):
            hull('drewno', [(x_ + d, a, z) for d in (-0.5, 0.5) for a, z in ((-W + 1, h - 2), (W - 1, h - 2), (0, h + 10))])
        for k in range(6):
            X = -L + 1 + (2 * L - 2) * k / 5
            for s in (-1, 1):
                tusk('kosc', [(X, s * (W + 2.2), h - 1), (X, s * (W * 0.62), h + 8), (X, s * 1.6, h + 13), (X, -s * 1.6, h + 17)], 1.0, 5)
        for X in (-15, -7.5, 7.5, 15):
            quad('okno', [(X + a, -W + 0.3 + z * 0.12 - 0.35, z) for a, z in ((-1.3, 5), (1.3, 5), (1.1, 8.4), (-1.1, 8.4))], (0, -1, 0))
            boxr('zel', (X - 2, X + 2), (-W + 0.2, -W + 1.6), (8.4, 9.4))
        hull('baz3', [(a, b_, z) for a in (-5, 5) for b_ in (-W - 3.6, -W + 3) for z in (-0.5, 9.6)] + [(0, -W - 3.6, 13), (0, -W + 3, 13)])
        quad('okno', [(-3.2, -W - 3.7, 0), (3.2, -W - 3.7, 0), (3.2, -W - 3.7, 7.2), (0, -W - 3.7, 10), (-3.2, -W - 3.7, 7.2)], (0, -1, 0))
        for k in (-1, 0, 1):
            boxr('zel', (k * 2 - 0.35, k * 2 + 0.35), (-W - 4.0, -W - 3.7), (0, 8.6))
        for s in (-1, 1):
            tusk('kosc', [(s * 5.6, -W - 4, -0.5), (s * 6.6, -W - 5, 6), (s * 4.8, -W - 4.8, 12), (s * 1.4, -W - 4.4, 16)], 1.4, 6)
        sbox((-L - 1, L + 1), (-W - 1, W + 1), (0, h))
        sbox((-L - 1, L + 1), (-W * 0.6, W * 0.6), (h, h + 10))
        sbox((-5.6, 5.6), (-W - 4.4, -W), (0, 11))


def keep_file():
    part('keep')
    wall(EAST[5], EAST[6], 28, 300, cracks=2)
    wall(EAST[6], EAST[7], 28, 301, cracks=2)
    cliff(EAST[7], EAST[8], 30, 54, 302)
    cliff(EAST[8], EAST[9], 34, 58, 303)
    cliff(WEST[5], WEST[6], 28, 48, 304, True)
    wall(WEST[6], WEST[7], 28, 305, True, cracks=2)
    wall(WEST[7], WEST[8], 28, 306, True, cracks=2)
    cliff(WEST[8], WEST[9], 34, 56, 307, True)
    pier(142, 54, 7.0, 33, 7)
    pier(-144, 50, 7.0, 33, 8)
    pier(98, 161, 7.5, 36, 9)
    pier(-100, 162, 7.5, 36, 10)
    fang(138, 112, 11.5, 92, 0.3, 310)
    drum(-140, 110, 11.0, 40, 311)
    # the lava from both pools down the yard to the wall
    for s in (-1, 1):
        basin(s * 58, 153.5, 9.4, 3.2, 1.9, 12, 2.0)
        gutter([(s * 60, 146), (s * 62, 112), (s * 62, WALL2)], 320 + s, grates=((1, 6, 26), (1, 52, 72)), caps=(False, False))
        lamp((s * 58, 150, 12), 50, 2.0, FIRE, 2000)
    # the processional way between low iron markers
    way([(0, WALL2 + 7), (0, STAIR[0] - 1)], 14.0, 35, 7.0, 0.06)
    for s in (-1, 1):
        for y in (18, 34, 60, 76):
            hull('zel', [(s * 17.4 + a, y + b_, z) for a in (-1.2, 1.2) for b_ in (-3.4, 3.4) for z in (-0.4, 0.24)])
            quad('zar', [(s * 17.4 + a, y + b_, 0.3) for a, b_ in ((-0.4, -2.6), (0.4, -2.6), (0.4, 2.6), (-0.4, 2.6))], (0, 0, 1))
    rr = random.Random(12)
    lie = []
    while len(lie) < 22:
        x, y = rr.uniform(20, 54) * rr.choice((-1, 1)), rr.uniform(17, 78)
        if abs(x) < 24 or any(math.hypot(x - q[0], y - q[1]) < 8.5 for q in lie):
            continue
        lie.append((x, y))
        slab(x, y, rr.uniform(2.4, 4.4), rr.uniform(2.0, 3.4), rr.uniform(0, 6.28), 860 + len(lie), 0.16)
    # west: the warlord's hall; east: the row of sleeping golems on their plinths
    longhouse(-102, 56, PI / 2)
    for i, (x, y, a, z) in enumerate(((114, 32, 0.0, 3), (121, 58, 0.0, 3), (117, 85, 0.05, 3))):
        with place((x, y, 0), -PI / 2 + a):
            y0_ = -13.6 if i == 1 else -6.4
            boxr('baz3', (-12, 12), (y0_, 6), (-0.6, 2.0))
            boxr('plyta2', (-11, 11), (y0_ + 0.8, 5.4), (2.0, 3.0))
            sbox((-12, 12), (y0_, 6), (0, 3.0))
        # the first keeps watch over its maul, the second still sits and glows, the third has lost an arm in some old fight
        golem(x, y, -PI / 2 + a, (1.2, 1.15, 1.05)[i], 330 + i, z, lit=(i < 2), arms=((1, 1), (1, 1), (1, 0))[i], seated=(i == 1), headed=True)
    for x, y in ((102.6, 32),):                             # its maul stands before it, head down
        for q, w in ((0, 3.4), (1, 2.6)):
            boxr('zel2' if q == 0 else 'rdza', (x - w, x + w), (y - 4.6 + q * 1.6, y + 4.6 - q * 1.6), (0, 5.4 + q * 0.5))
        beam('drewno2', (x, y, 5), (x + 1.0, y, 20), 1.3)
        frustum('rdza', (x + 1.0, y), 1.3, 0.6, 19, 21.4, 6)
        sbox((x - 3.4, x + 3.4), (y - 4.6, y + 4.6), (0, 18))
    golem(-92, 118, 0.95, 1.2, 334, seated=True, lit=True)
    ingots(-84, 92, 0.2, 5)
    rack(45, 17.5, PI, 23)
    rack(-84, 17.0, PI, 24)
    barrels(-112, 24, 0.2, 25)
    barrels(100, 108, 2.0, 26)
    rr = random.Random(44)
    for k in range(9):                                      # slag heaps, still warm, in the corners behind the ramps
        for s in (-1, 1):
            x, y = s * (84 + rr.uniform(-7, 9)), 138 + rr.uniform(-8, 8)
            rock('zuzel' if k % 4 else 'zar', (x, y, 0.3), (rr.uniform(2.4, 5), rr.uniform(2.2, 4.4), rr.uniform(1.8, 4.6)), 460 + k * 2 + s, 11)
    for s in (-1, 1):
        scyl(s * 85, 138, 11, (0, 4.4))
    elite_place()
    keep()


def build_scene():
    gate_file()
    yard_file()
    forge_file()
    keep_file()


# ---------------------------------------------------------------- the scene for the renders
def figure(x, y, z=0.0, yaw=0.0, m='c_man', m2='c_man2', s=1.0):
    with place((x, y, z), yaw, s=s):
        for sx in (-1, 1):
            boxr(m2, sorted((sx * 0.08, sx * 0.92)), (-0.45, 0.45), (0, 2))
            boxr(m, sorted((sx * 1.05, sx * 1.8)), (-0.45, 0.45), (2, 4))
        boxr(m, (-1, 1), (-0.5, 0.5), (2, 4))
        boxr('kosc', (-0.6, 0.6), (-0.6, 0.6), (4.05, 5.2))


def orc(x, y, z=0.0, yaw=0.0, s=1.4, m='c_orc2'):
    with place((x, y, z), yaw, s=s):
        for sx in (-1, 1):
            boxr('c_orc2', sorted((sx * 0.1, sx * 1.1)), (-0.5, 0.5), (0, 1.8))
            boxr('c_orc', sorted((sx * 1.3, sx * 2.2)), (-0.55, 0.55), (1.4, 4))
        hull(m, mir([(1.1, -0.5, 1.7), (1.1, 0.5, 1.7), (1.5, -0.6, 4.1), (1.5, 0.6, 4.1)]))
        boxr('c_orc', (-0.7, 0.7), (-0.9, 0.5), (3.7, 4.9))


def context_scene():
    part('ctx')
    rr = random.Random(4)
    st = 24
    for i in range(-22, 22):
        for j in range(-20, 24):
            x, y = i * st, j * st
            inside = abs(x + 12) < 128 and -170 < y + 12 < 160
            m = ('c_ground3' if rr.random() < 0.75 else 'c_ground2') if inside else ('c_ground' if rr.random() < 0.6 else 'c_ground2')
            quad(m, [(x, y, -0.02), (x + st, y, -0.02), (x + st, y + st, -0.02), (x, y + st, -0.02)], (0, 0, 1))
    boxr('c_path', (-12, 12), (-480, -216), (-0.5, 0.05))
    k = 0
    while k < 120:
        a, d = rr.uniform(0, 2 * PI), rr.uniform(215, 430)
        x, y = d * math.cos(a), d * math.sin(a)
        if (abs(x) < 160 and -210 < y < 222) or (abs(x) < 60 and y < 0):
            continue
        k += 1
        column(x, y, rr.uniform(4, 9), rr.uniform(6, 34), k, m=('c_hill', 'c_hill2')[k % 2])
    for k in range(26):
        a = 2 * PI * k / 26
        d = rr.uniform(640, 760)
        loft('c_hill' if k % 2 else 'c_hill2', [ring((d * math.cos(a), d * math.sin(a)), 170, 7, -10, rr.random()), ring((d * math.cos(a), d * math.sin(a)), 40, 7, rr.uniform(50, 150), rr.random())])
    for x, y, a in ((-3, -219, PI), (4, -215, PI), (0, -211, PI), (7, -221, PI), (-6, 22, PI), (5, 18, PI), (0, -70, PI), (-7, -150, PI)):
        figure(x, y, 0, a)
    for x, y, a in ((-20, -122, 0.4), (20, -130, -0.4), (2, -106, 0), (-26, -108, 0.5), (22, -110, -0.6), (-16, -50, 2.4), (18, -46, -2.2), (-22, -20, 0.9), (16, -14, -0.6), (28, -34, -1.4),
                    (-24, 46, 0.2), (26, 50, -0.2), (4, 62, 0), (-20, 30, 0.4), (24, 28, -0.4)):
        orc(x, y, 0, a)
    orc(0, 131, ELITE_Z, 0, 3.0, 'c_elite')
    figure(-12, 108, ELITE_Z, 2.8)


SHOTS = [
    ((24, -318, 9.5), (0, -172, 50), 25, 'PERSP'),            # 1 the way to the gate
    ((8, -154, 9), (-6, -40, 24), 18, 'PERSP'),               # 2 yard 1 from the gate
    ((22, -74, 9.5), (-26, 0, 20), 17, 'PERSP'),              # 3 yard 2: the anvil's side
    ((20, 20, 9), (-6, 140, 48), 18, 'PERSP'),                # 4 yard 3 with the keep
    ((0, 4, 700), (0, 0, 0), 0, 'ORTHO'),                     # 5 top view
    ((-250, -330, 230), (0, 0, 14), 30, 'PERSP'),             # 6 the whole from the air
    ((13, 99, 14), (-2, 160, 34), 17, 'PERSP'),               # 7 on the Elite's place
    ((-10, -118, 9), (-95, -124, 12), 20, 'PERSP'),           # 8 the huts
    ((20, -134, 9), (100, -112, 10), 20, 'PERSP'),            # 9 the pens and the ballista
    ((-20, -20, 9), (80, -46, 18), 19, 'PERSP'),              # a the crucible
    ((0, 113, 13), (0, -80, 24), 20, 'PERSP'),                # b back from the stair to the gate
    ((-18, -40, 9), (-90, -34, 22), 20, 'PERSP'),             # c the anvil from near
    ((190, -430, 60), (0, 40, 60), 34, 'PERSP'),              # d from afar
    ((0, -214, 7), (0, -165, 46), 18, 'PERSP'),               # e under the tooth
    ((-20, 66, 9), (118, 56, 14), 20, 'PERSP'),               # f the golems
    ((-88, 98, 10), (-8, 134, 24), 20, 'PERSP'),              # g the side ramp to the Elite's place
    ((14, 40, 9), (-102, 58, 14), 20, 'PERSP'),               # h the warlord's hall
]
KEYS = '123456789abcdefgh'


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
    p.inputs['Metallic'].default_value = 0.4 if name in METAL else 0.0
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def emit(coll, items, name):
    """One object per material of a file, triangulated."""
    objs = []
    for m in sorted(items):
        b = items[m]
        bmesh.ops.triangulate(b, faces=b.faces)
        bad = [f for f in b.faces if f.calc_area() < 1e-5]
        if bad:
            bmesh.ops.delete(b, geom=bad, context='FACES')
        me = bpy.data.meshes.new(name + m)
        b.to_mesh(me)
        b.free()
        me.materials.append(material(m))
        ob = bpy.data.objects.new(name + m, me)
        coll.objects.link(ob)
        objs.append(ob)
    return objs


def marker(coll, name):
    me = bpy.data.meshes.new(name + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(name + '__ref', me)
    ob.location = (0, 0, 0.5)
    ob.hide_render = True
    coll.objects.link(ob)
    return ob


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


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
    stops = [(0.0, '#D59A78'), (0.1, '#9A6E6A'), (0.3, '#5C4B5E'), (1.0, '#33304A')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        cr.elements.new(pos).color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.25


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(arg('--samples', '24'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '2'))
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.view_settings.exposure = float(arg('--exposure', '0.6'))
    setup_world()
    for name, en, col, rot in (('sun', 2.2, (1.0, 0.78, 0.58), (50, 0, -40)), ('fill', 1.0, (0.75, 0.75, 1.0), (48, 0, 140))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        L.data.energy = en
        L.data.color = col
        L.data.angle = 0.05
        L.rotation_euler = Euler([D2R(a) for a in rot], 'XYZ')
        sc.collection.objects.link(L)
    i = 0
    for f in FILES:
        for p, _, _, col, watt, _ in LAMPS[f]:
            L = bpy.data.lights.new('pt%d' % i, 'POINT')
            i += 1
            L.energy = watt * 1.6
            L.color = lin(col)
            L.shadow_soft_size = 1.0
            L.use_shadow = False
            o = bpy.data.objects.new(L.name, L)
            o.location = p
            sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for key in arg('--shots', '1234567'):
        loc, tgt, lens, kind = SHOTS[KEYS.index(key)]
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 760.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.view_settings.exposure = float(arg('--exposure', '0.6')) + (1.1 if kind == 'ORTHO' else 0.0)
        sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (VER, key))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath, flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sys.path.insert(0, os.path.join(HERE, '..'))
    from zbedne import cull
    sc = bpy.context.scene
    total = 0
    for f, name in FILES.items():
        gone = cull(list(BM[f].values()), lambda x, y: 0.0, 0.25) if '--no-cull' not in argv else 0
        coll = bpy.data.collections.new(f)
        sc.collection.children.link(coll)
        objs = emit(coll, BM[f], PREFIX)
        ref = marker(coll, name)
        bpy.context.view_layer.update()
        vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
        n = tris(objs)
        total += n
        print('FILE', name, 'tris', n, 'meshes', len(objs), 'largest', max(tris([o]) for o in objs), 'culled', gone, 'solids', len(SOLIDS[f]), 'lights', len(LAMPS[f]),
              'box', [round(min(v[i] for v in vs), 1) for i in range(3)], [round(max(v[i] for v in vs), 1) for i in range(3)], flush=True)
        bpy.ops.object.select_all(action='DESELECT')
        names = {}
        for o in objs + [ref]:
            names[o] = o.name.split('.')[0]
        for o, nm in names.items():        # the same names in every file: the others step aside for the export
            other = bpy.data.objects.get(nm)
            if other is not None and other != o:
                other.name = nm + '_x%d' % len(bpy.data.objects)
            o.name = nm
            o.select_set(True)
        if '--scratch' not in argv:
            path = os.path.join(HERE, '%s_%s.glb' % (VER, f))
            bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_yup=True, export_apply=True, export_format='GLB', export_materials='EXPORT')
            print('GLB', path, os.path.getsize(path))
    print('TOTAL', total)
    if '--no-render' not in argv:
        context_scene()
        ctx = bpy.data.collections.new('ctx')
        sc.collection.children.link(ctx)
        emit(ctx, BM['ctx'], 'ctx_')
        render_all()


main()
