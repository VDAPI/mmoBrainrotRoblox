"""Twierdza Kultu v01 (swiat.twierdza-kultu): the cult's forest fortress, the party ground of Mroczny Bor (35-40).

Basalt columns and black timber under violet shingles, and everywhere the cult's thorns: curved black spines that break
out of the ground, crown the towers and close like claws round the keep. The way runs north through a gatehouse with a
horned beast's skull carved in wood, over three open courtyards in one row (the palisade yard with tents and training
posts, the ritual yard round the violet fire, the keep's yard), up a broad stair to the Elite's raised round place at
the foot of the keep, whose glowing eye and bent spire stand over the forest.

The signs are invented: the Thorned Eye (an almond eye, a slit pupil, bent thorns). No letters, no real symbols, no
crossing strokes, nothing that hangs from an arm; the training posts have no arms.

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up). ONE origin for all four files: on the axis of the way in, at the
courtyards' ground level (0). The gate looks to -Y. One mesh per material and file, `forteca_<material>`, and the 1-stud
marker cube `<file>__ref`. SOLIDS lists what is solid, file by file; LAMPS the lights (tools/kit/world_models.py reads both).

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
FILES = {'gate': 'world_cult_fortress_gate_01', 'yard': 'world_cult_fortress_yard_01',
         'ritual': 'world_cult_fortress_ritual_01', 'keep': 'world_cult_fortress_keep_01'}
PREFIX = 'forteca_'

PAL = {
    # basalt, flagstones, black timber (never quite black: it must read at dusk on a phone)
    'baz': '#565766', 'baz2': '#676877', 'baz3': '#434452', 'plyta': '#5F5F6E', 'plyta2': '#6F6E7C', 'plyta3': '#4C4B5A',
    'czarne': '#40353A', 'czarne2': '#4E4143', 'czarne3': '#332B31', 'deski': '#5C4A44', 'deski2': '#6B564B', 'sloj': '#A07F5E',
    'rzezba': '#69564D', 'rzezba2': '#857061', 'rzezba3': '#51413C',
    'ciern': '#352A3A', 'ciern2': '#4A3A50', 'kosc': '#D6CBB0',
    # violet and charcoal shingles, cloth, straw, leather, iron
    'dach_f': '#5A4376', 'dach_f2': '#6A5089', 'dach_f3': '#493661', 'dach_w': '#434654', 'dach_w2': '#505362', 'dach_w3': '#373A47',
    'plotno': '#4F3B67', 'plotno2': '#3B3646', 'plotno3': '#6C5A7E', 'sztandar': '#5B2F78', 'sztandar2': '#43245B', 'znak': '#E0D2EE',
    'sloma': '#A08A58', 'sloma2': '#86734A', 'skora': '#7A5C46', 'sznur': '#9C8A68', 'metal': '#2C2B33', 'metal2': '#5A5964',
    'ziemia': '#4B4038', 'mech': '#4B5F3A', 'mrok': '#0D0B12', 'wegiel': '#201C22', 'wosk': '#DCCFB4',
    # light
    'ogien_f': '#A050FF', 'ogien_f2': '#C890FF', 'ogien': '#FF8A2C', 'ogien2': '#FFC25C', 'oko': '#C77BFF', 'okno_f': '#B583F2',
    'okno': '#FFB65C', 'krag': '#8A4FD0',
}
EMIT = {'ogien_f': 1.2, 'ogien_f2': 1.3, 'ogien': 1.6, 'ogien2': 1.8, 'oko': 2.4, 'okno_f': 1.3, 'okno': 1.5, 'krag': 0.8}
ROUGH = {'metal': 0.5, 'metal2': 0.5}
CTX = {'c_ground': '#3C4F35', 'c_ground2': '#354730', 'c_ground3': '#4A4639', 'c_path': '#51463C', 'c_pine': '#233F30', 'c_pine2': '#2B4A37',
       'c_trunk': '#3A2E26', 'c_hill': '#2C4234', 'c_hill2': '#344C3D', 'c_man': '#D2341F', 'c_man2': '#2E3A66', 'c_cult': '#3A2352', 'c_cult2': '#1E1A26',
       'c_elite': '#7A2FB0'}
ALLPAL = dict(PAL, **CTX)
BAS, TIM, PLY = ('baz', 'baz2', 'baz3'), ('czarne', 'czarne2', 'czarne3'), ('plyta', 'plyta2', 'plyta3')
FIO, WEG = ('dach_f', 'dach_f2', 'dach_f3'), ('dach_w', 'dach_w2', 'dach_w3')
D2R, PI = math.radians, math.pi
VIOLET, WARM = '#A860FF', '#FF9A50'

# ---------------------------------------------------------------- the plan (all four files, one frame)
GATE = (-182.0, -164.0)                 # the gatehouse from its face to its back
PASS = 10.0                             # half of its passage
WALL1, WALL2 = -80.0, 7.0               # the walls between the courtyards
PIT = (0.0, -36.0)                      # the violet fire
ELITE, ELITE_R, ELITE_Z = (0.0, 129.0), 31.0, 7.0
STAIR = (83.0, 98.0, 22.0)              # foot, head, half-width
KEEP = (0.0, 181.0)
EAST = [(30, -172), (86, -174), (130, -126), (120, -80), (112, -36), (118, 7), (142, 54), (138, 112), (98, 161), (58, 173)]
WEST = [(-30, -172), (-92, -169), (-128, -118), (-122, -80), (-108, -34), (-116, 7), (-144, 50), (-140, 110), (-100, 162), (-58, 173)]
# towers on the walls: (x, y, r, stone, timber, roof, shingles)
TOWERS = {'gate': [(86, -174, 9.5, 30, 14, 30, WEG), (-92, -169, 11, 36, 15, 34, FIO)],
          'yard': [(130, -126, 10.5, 34, 14, 32, FIO), (-128, -118, 9, 28, 13, 28, WEG)],
          'ritual': [(118, 7, 10, 34, 15, 33, WEG), (-116, 7, 11, 40, 15, 36, FIO)],
          'keep': [(138, 112, 12, 46, 16, 40, FIO), (-140, 110, 10.5, 38, 15, 34, WEG)]}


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


# ---------------------------------------------------------------- the sign: the Thorned Eye
def _eye_faces():
    n = 8
    out = []
    for s in (-1, 1):
        o = [(-0.5 + i / n, s * 0.25 * math.sin(PI * i / n)) for i in range(n + 1)]
        q = [(x * 0.80, z * 0.60) for x, z in o]
        out += [[o[i], o[i + 1], q[i + 1], q[i]] for i in range(n)]
    out.append([(0, 0.135), (0.075, 0), (0, -0.135), (-0.075, 0)])

    def spine(x, z, dx, dz, bx, w):
        mx, mz = x + dx * 0.55 + bx, z + dz * 0.55
        return [[(x - w, z), (x + w, z), (mx + w * 0.62, mz), (mx - w * 0.62, mz)], [(mx - w * 0.62, mz), (mx + w * 0.62, mz), (x + dx, z + dz)]]
    out += spine(0.0, 0.27, 0.07, 0.40, -0.05, 0.055)
    for s in (-1, 1):
        out += spine(s * 0.24, 0.22, s * 0.05, 0.28, s * 0.07, 0.045)
        out += spine(s * 0.44, 0.10, s * 0.10, 0.17, s * 0.08, 0.035)
        out += spine(s * 0.17, -0.25, -s * 0.10, -0.26, s * 0.03, 0.04)
    return out


EYE = _eye_faces()


def sign(M, size, mat='znak', lift=0.1, iris=None):
    """The Thorned Eye on the local XZ plane of M round its origin, facing local -Y; size: the eye's width."""
    o = M.to_3x3() @ Vector((0, -1, 0))
    for f in EYE:
        quad(mat, [M @ Vector((x * size, -lift, z * size)) for x, z in f], o)
    if iris:
        n = 8
        q = [(-0.4 + 0.8 * i / n, 0.15 * math.sin(PI * i / n)) for i in range(n + 1)]
        quad(iris, [M @ Vector((x * size, -lift * 0.5, z * size)) for x, z in q + [(x, -z) for x, z in q[-2:0:-1]]], o)


# ---------------------------------------------------------------- basalt, timber, thorns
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


def stake(x, y, r, h, seed, lean=(0, 0), z0=-1.0, n=6):
    rr = random.Random(seed)
    a0 = rr.uniform(0, 1)
    zt = h - r * rr.uniform(1.8, 2.6)
    top = [(px + lean[0] * zt, py + lean[1] * zt, zt + rr.uniform(-0.25, 0.25) * r) for px, py, _ in ring((x, y), r * 0.9, n, 0, a0)]
    loft(TIM[rr.randrange(3)], [ring((x, y), r, n, z0, a0), top, [(x + lean[0] * h + rr.uniform(-0.3, 0.3) * r, y + lean[1] * h + rr.uniform(-0.3, 0.3) * r, h)]])


def palisade(a, b_, h, seed, out=1, foot=(4.5, 9.5), r=2.5, thorns=2, both=False, solid=True):
    """A wall of black stakes on a basalt foot from a to b; `out`: the side (right of a -> b: 1) its columns and thorns stand."""
    rr = random.Random(seed)
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    t = d.normalized()
    nrm = Vector((t.y, -t.x)) * out
    n = max(2, round(L / (r * 1.72)))
    for i in range(n):
        p = a + t * (L * (i + 0.5) / n) + nrm * rr.uniform(-0.25, 0.25)
        big = i % 5 == 2
        stake(p.x, p.y, r * (1.12 if big else rr.uniform(0.92, 1.0)), h * (rr.uniform(1.12, 1.22) if big else rr.uniform(0.9, 1.04)), seed * 53 + i)
    for s, zz in ((-1, 0.30), (-1, 0.70), (1, 0.62)):
        q = nrm * s * (r + 0.35)
        beam(TIM[1], (*(a + q), h * zz), (*(b_ + q), h * zz + rr.uniform(-0.5, 0.5)), 1.1, 1.7)
    columns(a, b_, 2.7, foot[0], foot[1], seed + 7, off=out * (r + 1.5), gap=1.75)
    if both:
        columns(a, b_, 2.3, foot[0] * 0.6, foot[1] * 0.6, seed + 8, off=-out * (r + 1.4), gap=2.6)
    for k in range(thorns):
        p = a + t * (L * (k + 0.5) / thorns + rr.uniform(-3, 3)) + nrm * (r + 1.0)
        thorn((p.x, p.y, -1), math.atan2(nrm.y, nrm.x) + rr.uniform(-0.4, 0.4), h * rr.uniform(0.95, 1.3), 1.9, h * 0.34, h * 0.42, 'ciern' if k % 2 else 'ciern2')
    if solid:
        m = (a + b_) / 2
        x = 2.6 + (1.2 if both else 0)
        with place((m.x, m.y, 0), math.atan2(t.y, t.x)):
            sbox((-L / 2, L / 2), (-5.0, x) if out > 0 else (-x, 5.0), (0, round(h * 0.95, 1)))


def spire(c, r, z0, h, mats, n=8, rows=5, tip=(0, 0), bell=0.75, seed=1, finial=True):
    """A bent witch's-hat roof in rows of shingles, each row's edge standing over the one below."""
    rr = random.Random(seed)
    a0 = rr.uniform(0, 1)

    def at(t):
        q = r * ((1 - t) * (1 - bell * t * (1 - t) * 1.1))
        return (c[0] + tip[0] * t ** 1.7, c[1] + tip[1] * t ** 1.7), q
    for k in range(rows):
        t0, t1 = (k / rows) ** 0.92, ((k + 1) / rows) ** 0.92
        (p, q), (p1, q1) = at(t0), at(t1)
        last = k == rows - 1
        e = 0.35 + 0.05 * r
        low = [(x, y, z0 + h * t0 - 0.12 * r * (1 if k == 0 else 0.4) + rr.uniform(-0.3, 0.3)) for x, y, _ in ring(p, q + e, n, 0, a0)]
        loft(mats[k % len(mats)], [[(x, y, z - 0.7) for x, y, z in ring(p, max(0.2, q - 0.8), n, low[0][2], a0)], low,
                                   [(p1[0], p1[1], z0 + h)] if last else ring(p1, q1, n, z0 + h * t1, a0)])
    if finial:
        x, y = c[0] + tip[0], c[1] + tip[1]
        thorn((x, y, z0 + h - 1.5), math.atan2(tip[1], tip[0]) if tip != (0, 0) else 0.0, 3 + h * 0.16, 0.45 + 0.02 * h, h * 0.05, -h * 0.03, 'metal', 4, 3)


def storey(c, r, z0, z1, n=8, wall='deski', seed=1, flare=1.0, windows=(), glow='okno_f', a0=0.5, posts=True):
    """An eight-sided timber storey: boards, corner posts, sill and plate, slit windows on the faces in `windows`."""
    lo, hi = ring(c, r, n, z0, a0), ring(c, r * flare, n, z1, a0)
    loft(wall, [lo, hi])
    for i in range(n):
        j = (i + 1) % n
        if posts:
            beam(TIM[i % 3], (*lo[i][:2], z0 - 0.6), (*hi[i][:2], z1 + 0.4), 0.10 * r + 0.45)
        for ringz, tt in ((lo, 0.09 * r + 0.4), (hi, 0.08 * r + 0.4)):
            beam(TIM[2], ringz[i], ringz[j], tt)
        if i in windows:
            p = (Vector(lo[i]) + Vector(lo[j]) + Vector(hi[i]) + Vector(hi[j])) / 4
            o = Vector((p.x - c[0], p.y - c[1], 0)).normalized()
            t = Vector((-o.y, o.x, 0))
            hw, hh = 0.085 * r + 0.25, (z1 - z0) * 0.27
            p = p + o * 0.22 + Vector((0, 0, 0.3))
            up = Vector((0, 0, 1))
            quad(glow, [p - t * hw - up * hh, p + t * hw - up * hh, p + t * hw + up * hh * 0.5, p + up * hh * 1.25, p - t * hw + up * hh * 0.5], o)
            for s in (-1, 1):
                beam(TIM[2], p + t * s * hw * 1.25 - up * hh * 1.15, p + t * s * hw * 1.25 + up * hh * 0.6, 0.45)
                beam(TIM[2], p + t * s * hw * 1.4 + up * hh * 0.5, p + up * hh * 1.5, 0.45)
            beam(TIM[2], p - t * hw * 1.6 - up * hh * 1.1, p + t * hw * 1.6 - up * hh * 1.1, 0.5)


def tower(x, y, r, hs, hw, hr, mats, seed, solid=True):
    """A wall tower: a bundle of basalt columns, a jettied timber storey, a bent roof, thorns for a crown."""
    rr = random.Random(seed)
    cyl_ = [ring((x, y), r * 0.86, 8, -1, 0.5), ring((x, y), r * 0.8, 8, hs, 0.5)]
    loft('baz3', cyl_)
    n = 9
    for i in range(n):
        a = 2 * PI * i / n + rr.uniform(-0.1, 0.1)
        low = i % 3 == 1
        column(x + r * 0.80 * math.cos(a), y + r * 0.80 * math.sin(a), r * 0.40, hs * (rr.uniform(0.45, 0.65) if low else rr.uniform(0.8, 0.97)), seed * 17 + i)
    for i in range(8):
        a = 2 * PI * (i + 0.5) / 8
        beam(TIM[i % 3], (x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), hs - 5), (x + r * 1.08 * math.cos(a), y + r * 1.08 * math.sin(a), hs + 0.6), 1.0)
    storey((x, y), r * 1.12, hs, hs + hw, 8, 'deski', seed, 1.06, windows=(0, 2, 4, 6) if seed % 2 else (1, 3, 5, 7))
    tip = (rr.uniform(-0.35, 0.35) * r, rr.uniform(-0.35, 0.35) * r)
    spire((x, y), r * 1.42, hs + hw - 0.5, hr, mats, 8, 5, tip, seed=seed)
    for k in range(4):
        a = PI / 4 + k * PI / 2 + rr.uniform(-0.2, 0.2)
        thorn((x + r * 1.0 * math.cos(a), y + r * 1.0 * math.sin(a), hs - 1), a, hw + hr * 0.42, 1.25, r * 0.95, r * 0.55, 'ciern' if k % 2 else 'ciern2', 5, 4)
    if solid:
        scyl(x, y, round(r * 1.16, 2), (0, hs + hw))


# ---------------------------------------------------------------- fires, cloth
def flames(c, r, h, seed, mats=('ogien_f', 'ogien_f2'), n=6):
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


def basket(x, y, h, s, seed, violet=True, light=None, solid=True):
    """An iron fire basket on a pole of three bent legs: bars like thorns round the coals."""
    with place((x, y, 0)):
        for k in range(3):
            a = 2 * PI * k / 3 + seed
            tube('metal', [(1.9 * s * math.cos(a), 1.9 * s * math.sin(a), -0.5), (0.7 * s * math.cos(a), 0.7 * s * math.sin(a), h * 0.35), (0.5 * s * math.cos(a), 0.5 * s * math.sin(a), h * 0.7), (1.3 * s * math.cos(a), 1.3 * s * math.sin(a), h)],
                 [0.36 * s, 0.3 * s, 0.28 * s, 0.3 * s], 4)
        loft('metal', [ring((0, 0), 0.8 * s, 6, h - 0.5 * s), ring((0, 0), 1.7 * s, 6, h + 0.5 * s)])
        loft('wegiel', [ring((0, 0), 1.35 * s, 6, h + 0.3 * s), ring((0, 0), 1.0 * s, 6, h + 1.0 * s)])
        for k in range(6):
            a = 2 * PI * k / 6
            thorn((1.45 * s * math.cos(a), 1.45 * s * math.sin(a), h + 0.1 * s), a, 2.6 * s, 0.26 * s, 0.75 * s, 0.35 * s, 'metal', 4, 3)
        loft('metal2', [ring((0, 0), 1.72 * s, 6, h + 0.35 * s), ring((0, 0), 1.86 * s, 6, h + 0.7 * s)])
        flames((0, 0, h + 0.7 * s), 1.25 * s, 4.6 * s, seed + 5, ('ogien_f', 'ogien_f2') if violet else ('ogien', 'ogien2'))
        if light:
            lamp((0, 0, h + 3.2 * s), light, 2.0 if light > 30 else 1.6, VIOLET if violet else WARM, light * 26)
        if solid:
            scyl(0, 0, 1.7 * s, (0, h + 1.5 * s))


def banner(M, w, h, seed, mat='sztandar', signed=True, rod=True):
    """A torn banner flat on a wall: M's origin is the middle of its upper edge, it hangs down local -Z and looks to -Y."""
    rr = random.Random(seed)
    n = 5
    xs = [-w / 2 + w * i / n for i in range(n + 1)]
    dep = [0.55 if i % 2 else 0.2 for i in range(n + 1)]
    low = [-h * rr.uniform(0.80, 0.90) if i % 2 else -h * rr.uniform(0.93, 1.06) for i in range(n + 1)]
    low[0], low[-1] = -h * rr.uniform(0.62, 0.78), -h * rr.uniform(0.7, 0.86)
    o = M.to_3x3() @ Vector((0, -1, 0))
    for i in range(n):
        f = [(xs[i], -dep[i], 0), (xs[i + 1], -dep[i + 1], 0), (xs[i + 1] * 1.03, -dep[i + 1] - 0.4, low[i + 1]), (xs[i] * 1.03, -dep[i] - 0.4, low[i])]
        mm = mat if i % 2 == 0 else (mat + '2' if mat + '2' in PAL else mat)
        quad(mm, [M @ Vector(p) for p in f], o)
        quad('sztandar2' if mat == 'sztandar' else mm, [M @ Vector((p[0], p[1] + 0.12, p[2])) for p in f], -o)
    if rod:
        a, b_ = M @ Vector((-w * 0.6, -0.3, 0.2)), M @ Vector((w * 0.6, -0.3, 0.2))
        beam(TIM[2], a, b_, 0.8)
    if signed:
        sign(M @ Matrix.Translation((0, -0.9, -h * 0.42)), w * 0.78, 'znak', 0.1)


# ---------------------------------------------------------------- roofs and houses
def saddle(x0, x1, half, ze, zr, mats, seed=1, rows=5, segs=4, ov=2.0, sag=0.8, th=0.8, wall='deski2', base=None):
    """A gable roof along local X in rows of shingles, sagging at its middle; its gables boarded; horns at the ridge's ends."""
    rr = random.Random(seed)
    L = x1 - x0

    def top(t, u):  # t: eave 0 .. ridge 1, u: along
        y = (half + ov) * (1 - t)
        z = ze - ov * 0.55 + (zr - ze + ov * 0.55) * (t ** 1.18) - sag * math.sin(PI * u) * t
        return y, z
    for s in (-1, 1):
        for k in range(rows):
            t0, t1 = k / rows, min(1.0, (k + 1.12) / rows)
            for i in range(segs):
                u0, u1 = i / segs, (i + 1) / segs
                xa = x0 - ov + (L + 2 * ov) * u0
                xb = x0 - ov + (L + 2 * ov) * u1
                j = rr.uniform(-0.25, 0.25)
                pts = []
                for x, u in ((xa, u0), (xb, u1)):
                    y, z = top(t0, u)
                    y2, z2 = top(t1, u)
                    pts += [(x, s * (y + 0.25), z + th * 0.7 + j), (x, s * y, z - th * 0.3 + j), (x, s * y2, z2 + 0.15), (x, s * y2, z2 - th * 0.8)]
                hull(mats[(k + i * 2 + (s > 0)) % 3], pts)
    for x in (x0 + 0.4, x1 - 0.4):
        sg = 1 if x > (x0 + x1) / 2 else -1
        hull(wall, [(x + d, y, z) for d in (-0.4, 0.4) for y, z in ((-half, ze), (half, ze), (0, zr - 0.7), (-half, ze - 1), (half, ze - 1))])
        for q in (-1, 1):
            beam(TIM[2], (x + sg * (ov + 0.2), q * (half + ov), ze - ov * 0.5 + 0.2), (x + sg * (ov + 0.2), 0, zr + 0.7), 0.9, 0.6)
        thorn((x + sg * (ov - 0.4), 0, zr - 0.6), 0 if sg > 0 else PI, 6.0, 0.9, 3.0, 1.2, 'ciern2', 5, 4)
    beam(TIM[0], (x0 - ov, 0, zr + 0.35), ((x0 + x1) / 2, 0, zr - sag + 0.35), 1.0)
    beam(TIM[0], ((x0 + x1) / 2, 0, zr - sag + 0.35), (x1 + ov, 0, zr + 0.35), 1.0)


def slit(M, w, h, glow='okno'):
    """A lit window with a pointed head on the plane of M (centre), facing -Y."""
    o = M.to_3x3() @ Vector((0, -1, 0))
    quad(glow, [M @ Vector(p) for p in ((-w / 2, -0.12, -h / 2), (w / 2, -0.12, -h / 2), (w / 2, -0.12, h * 0.25), (0, -0.12, h / 2), (-w / 2, -0.12, h * 0.25))], o)
    for s in (-1, 1):
        beam(TIM[2], M @ Vector((s * (w / 2 + 0.2), -0.15, -h / 2 - 0.4)), M @ Vector((s * (w / 2 + 0.2), -0.15, h * 0.28)), 0.5)
        beam(TIM[2], M @ Vector((s * (w / 2 + 0.3), -0.15, h * 0.22)), M @ Vector((0, -0.15, h / 2 + 0.35)), 0.5)
    beam(TIM[2], M @ Vector((-w / 2 - 0.7, -0.25, -h / 2 - 0.2)), M @ Vector((w / 2 + 0.7, -0.25, -h / 2 - 0.2)), 0.6)
    beam(TIM[2], M @ Vector((-w / 2, -0.2, -h * 0.1)), M @ Vector((w / 2, -0.2, -h * 0.1)), 0.28)


def lean_door(M, w, h, m='czarne'):
    """A heavy boarded door with iron bands and a pointed frame on the plane of M (its foot's middle)."""
    o = M.to_3x3() @ Vector((0, -1, 0))
    quad(m, [M @ Vector(p) for p in ((-w / 2, -0.15, 0), (w / 2, -0.15, 0), (w / 2, -0.15, h * 0.72), (0, -0.15, h), (-w / 2, -0.15, h * 0.72))], o)
    for k in range(1, 4):
        x = -w / 2 + w * k / 4
        quad(TIM[2], [M @ Vector(p) for p in ((x - 0.09, -0.2, 0), (x + 0.09, -0.2, 0), (x + 0.09, -0.2, h * 0.8), (x - 0.09, -0.2, h * 0.8))], o)
    for z in (0.2, 0.58):
        beam('metal2', M @ Vector((-w / 2, -0.25, h * z)), M @ Vector((w / 2, -0.25, h * z)), 0.25, 0.7)
    for s in (-1, 1):
        beam(TIM[1], M @ Vector((s * (w / 2 + 0.4), -0.3, -0.3)), M @ Vector((s * (w / 2 + 0.4), -0.3, h * 0.74)), 0.9)
        beam(TIM[1], M @ Vector((s * (w / 2 + 0.5), -0.3, h * 0.7)), M @ Vector((0, -0.3, h * 1.05)), 0.9)


def house(x, y, rz, L, W, h1, h2, rise, mats, seed, door=0.0, storeys=2, glow='okno'):
    """A long house: basalt foot, boarded walls with posts, a jettied upper floor, lit windows; the door on local -Y."""
    rr = random.Random(seed)
    with place((x, y, 0), rz):
        hx, hy = L / 2, W / 2
        boxr('baz3', (-hx, hx), (-hy, hy), (-1, 3.2))
        for s in (-1, 1):
            for sy in (0, 1):
                columns((-hx, s * hy) if not sy else (s * hx, -hy), (hx, s * hy) if not sy else (s * hx, hy), 1.8, 2.2, 4.6, seed + 3 + sy + (s > 0) * 5, gap=1.9,
                        skip=(lambda p: abs(p.x - door) < 5.0 and p.y < 0))
        boxr('deski', (-hx + 0.6, hx - 0.6), (-hy + 0.6, hy - 0.6), (2.5, h1))
        zt = h1
        nb = max(3, round(L / 7.5))
        floors = [(-hy + 0.6, 3.0, h1, 0.6)]
        if storeys > 1:
            boxr('deski2', (-hx - 0.6, hx + 0.6), (-hy - 1.4, hy + 1.4), (h1, h2))
            floors.append((-hy - 1.4, h1, h2, -0.6))
            zt = h2
        for yy, z0, z1, ins in floors:
            for s in (-1, 1):
                Y = s * abs(yy)
                for i in range(nb + 1):
                    X = -hx + ins + (L - 2 * ins) * i / nb
                    beam(TIM[i % 3], (X, Y, z0), (X, Y, z1), 0.95)
                for z in (z0 + 0.3, z1 - 0.3):
                    beam(TIM[2], (-hx + ins - 0.5, Y, z), (hx - ins + 0.5, Y, z), 1.0)
                for i in range(nb):
                    X = -hx + ins + (L - 2 * ins) * (i + 0.5) / nb
                    if s < 0 and z0 < 4 and abs(X - door) < 4.5:
                        continue
                    if (i + (z0 > 4) + seed) % 2 == 0:
                        slit(mtx((X, Y, (z0 + z1) / 2 + 0.3), (0, 0, 0 if s < 0 else PI)), 2.0, min(4.6, (z1 - z0) * 0.6), glow)
            for s in (-1, 1):
                X = s * (hx - ins)
                for k in range(3):
                    beam(TIM[k], (X, -abs(yy) + abs(yy) * k, z0), (X, -abs(yy) + abs(yy) * k, z1), 0.95)
                beam(TIM[2], (X, -abs(yy), z1 - 0.3), (X, abs(yy), z1 - 0.3), 1.0)
        lean_door(mtx((door, -hy + 0.4, 0.0)), 5.0, min(8.6, h1 - 0.4))
        e = 1.4 if storeys > 1 else 0
        saddle(-hx - (0.6 if storeys > 1 else 0), hx + (0.6 if storeys > 1 else 0), hy + e, zt, zt + rise, mats, seed, rows=5, segs=max(3, round(L / 11)))
        sbox((-hx - 0.8, hx + 0.8), (-hy - 1.4, hy + 1.4), (0, zt + rise * 0.5))


def tent(x, y, rz, L, W, H, mats, seed, lit=False):
    """A cult tent: two sagging slopes of patched cloth over a ridge pole, dark open front (-Y), a horned ridge end."""
    rr = random.Random(seed)
    with place((x, y, 0), rz):
        nx, nk = 3, 3

        def pt(s, t, u):
            q = (1 - t)
            sg = 0.10 * W * math.sin(PI * t) * (0.6 + 0.4 * math.sin(PI * u))
            return Vector((s * (W / 2 * q - sg * 0.6), -L / 2 + L * u, (H - 0.07 * H * math.sin(PI * u)) * t + (0.25 if t == 0 else 0)))
        for s in (-1, 1):
            for k in range(nk):
                for i in range(nx):
                    a, b_, c, d = pt(s, k / nk, i / nx), pt(s, k / nk, (i + 1) / nx), pt(s, (k + 1) / nk, (i + 1) / nx), pt(s, (k + 1) / nk, i / nx)
                    nrm = (b_ - a).cross(d - a).normalized() * (0.4 if s > 0 else -0.4)
                    nrm = nrm if nrm.x * s > 0 else -nrm
                    hull(mats[(i + (k == 1)) % len(mats)] if (i + k * 2 + seed) % 7 else 'plotno3', [a, b_, c, d, a - nrm, b_ - nrm, c - nrm, d - nrm])
        # the back and the front: cloth with a dark opening
        quad(mats[0], [(-W * 0.47, L / 2 - 0.5, 0), (W * 0.47, L / 2 - 0.5, 0), (0, L / 2 - 0.5, H * 0.96)], (0, 1, 0))
        quad('mrok', [(-W * 0.44, -L / 2 + 1.6, 0.1), (W * 0.44, -L / 2 + 1.6, 0.1), (0, -L / 2 + 1.6, H * 0.94)], (0, -1, 0))
        for s in (-1, 1):
            hull(mats[1], [(s * W * 0.48, -L / 2 + dy, 0) for dy in (0.3, 0.8)] + [(s * W * 0.24, -L / 2 - 0.4 + dy, 0) for dy in (0, 0.5)] + [(s * 0.3, -L / 2 + dy, H * 0.93) for dy in (0.3, 0.8)] + [(s * W * 0.17, -L / 2 - 0.2, H * 0.36)])
            beam(TIM[0], (s * W * 0.52, -L / 2 - 0.5, -0.4), (s * 0.55, -L / 2 - 0.5, H + 0.6), 0.7)
        beam(TIM[2], (0, -L / 2 - 1.6, H + 0.1), (0, L / 2 + 1.0, H + 0.1), 0.75)
        for s in (-1, 1):
            tube('kosc', [(s * 0.3, -L / 2 - 1.4, H), (s * 1.8, -L / 2 - 1.8, H + 0.8), (s * 2.7, -L / 2 - 1.6, H + 2.2), (s * 2.5, -L / 2 - 1.3, H + 3.7)], [0.55, 0.45, 0.3, 0], 5)
        for s in (-1, 1):
            for u in (0.15, 0.85):
                p = pt(s, 0.36, u)
                beam('sznur', p, (s * (W / 2 + 3.0), p.y, 0.1), 0.2)
                beam(TIM[2], (s * (W / 2 + 2.9), p.y, -0.5), (s * (W / 2 + 3.3), p.y, 1.2), 0.45)
        if lit:
            quad('okno', [(-1.0, -L / 2 + 1.5, 1.2), (1.0, -L / 2 + 1.5, 1.2), (0.9, -L / 2 + 1.5, 3.4), (-0.9, -L / 2 + 1.5, 3.4)], (0, -1, 0))
        sbox((-W * 0.40, W * 0.40), (-L / 2 + 1.0, L / 2), (0, round(H * 0.5, 1)))
        sbox((-W * 0.18, W * 0.18), (-L / 2 + 1.0, L / 2), (round(H * 0.5, 1), round(H * 0.95, 1)))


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


def way(pts, half, seed, step=6.2, holes=0.12, up=0.0):
    """A road of broken basalt flags laid flat along pts."""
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
                slab(p.x + rr.uniform(-0.3, 0.3), p.y + rr.uniform(-0.3, 0.3), step * 0.55, half / rows * 1.08, math.atan2(t.y, t.x), rr.randrange(10 ** 6), up + rr.uniform(0.12, 0.26))


def crates(x, y, rz, seed):
    rr = random.Random(seed)
    with place((x, y, 0), rz):
        for cx, cy, cz, s in ((0, 0, 0, 3.0), (3.3, 0.5, 0, 2.6), (0.6, 0.2, 3.0, 2.3)):
            a = rr.uniform(-0.2, 0.2)
            box('deski2', (cx, cy, cz + s / 2), (s, s, s), (0, 0, a))
            for z in (0.18, 0.82):
                box(TIM[1], (cx, cy, cz + s * z), (s * 1.08, s * 1.08, s * 0.16), (0, 0, a))
        c = (-3.0, 0.6)
        loft('deski', [ring(c, 1.1, 8, 0), ring(c, 1.4, 8, 1.6), ring(c, 1.1, 8, 3.2)])
        for z in (0.7, 2.3):
            loft('metal2', [ring(c, 1.36, 8, z), ring(c, 1.4, 8, z + 0.35)])
        sbox((-4.4, 4.7), (-1.7, 1.9), (0, 3.0))


def dummy(x, y, rz, seed, kind=0):
    """A training post without arms: a padded straw body bound with rope on a stout post, an old helmet, a shield or a target."""
    with place((x, y, 0), rz):
        loft(TIM[0], [ring((0, 0), 1.7, 6, -0.4), ring((0, 0), 1.2, 6, 0.9)])
        loft(TIM[1], [ring((0, 0), 0.55, 6, 0.5), ring((0, 0), 0.5, 6, 2.4)])
        loft('sloma', [ring((0, 0), 0.9, 8, 1.9), ring((0, 0), 1.45, 8, 3.0), ring((0, 0), 1.6, 8, 4.8), ring((0, 0), 0.7, 8, 5.9)])
        for z, r in ((2.8, 1.5), (4.5, 1.68)):
            loft('sznur', [ring((0, 0), r, 8, z), ring((0, 0), r + 0.05, 8, z + 0.4)])
        loft('sloma2', [ring((0, 0), 0.6, 7, 5.7), ring((0, 0), 0.95, 7, 6.6), ring((0, 0), 0.6, 7, 7.5)])
        loft('metal2', [ring((0, 0), 1.1, 7, 6.8), ring((0, 0), 0.95, 7, 7.6), ring((0, 0), 0.3, 7, 8.2)])
        if kind % 2 == 0:
            with place((0, -1.55, 3.9), rx=PI / 2):
                loft('deski', [ring((0, 0), 1.7, 8, -0.1), ring((0, 0), 1.6, 8, 0.25)])
                loft('metal2', [ring((0, 0), 0.6, 6, 0.2), ring((0, 0), 0.25, 6, 0.6)])
        else:
            beam('metal2', (0.5, -2.7, 3.2), (-0.1, -0.8, 4.6), 0.18, 0.5)
            beam(TIM[0], (0.75, -3.5, 2.6), (0.45, -2.6, 3.27), 0.32)
        scyl(0, 0, 1.6, (0, 7.5))


def target(x, y, rz, seed):
    """An archery butt: a round straw target leaning on its trestle."""
    with place((x, y, 0), rz):
        for s in (-1, 1):
            beam(TIM[s], (s * 2.4, -1.2, -0.3), (s * 1.0, 0.9, 7.4), 0.55)
        beam(TIM[0], (0, 3.2, -0.3), (0, 0.8, 7.0), 0.55)
        with place((0, -0.5, 4.3), rx=PI / 2 - 0.25):
            loft('sloma', [ring((0, 0), 2.9, 10, -0.4), ring((0, 0), 2.9, 10, 0.4)])
            for r, m, z in ((2.3, 'sztandar', 0.44), (1.5, 'sloma2', 0.5), (0.75, 'sztandar', 0.56)):
                loft(m, [ring((0, 0), r, 10, 0.3), ring((0, 0), r, 10, z)])
            for px, py in ((0.6, 0.3), (-0.8, 1.0)):
                beam('sznur', (px, py, 0.4), (px + 0.2, py - 0.2, 2.6), 0.13)
        sbox((-2.8, 2.8), (-1.6, 2.6), (0, 6.8))


def wall_banners(pts, z, w, h, seed):
    """Banners on the walls' inner faces: (x, y, the way they look, degrees from -Y)."""
    for i, (x, y, deg) in enumerate(pts):
        banner(mtx((x, y, z), (0, 0, D2R(deg))), w, h, seed + i)


def mushrooms(x, y, seed, n=6, s=1.0):
    rr = random.Random(seed)
    for k in range(n):
        a, d = rr.uniform(0, 6.28), rr.uniform(0.3, 3.2) * s
        p = (x + d * math.cos(a), y + d * math.sin(a))
        h, q = rr.uniform(0.9, 2.6) * s, rr.uniform(0.6, 1.3) * s
        loft('kosc', [ring(p, 0.26 * s, 5, -0.3), ring(p, 0.18 * s, 5, h)])
        loft('okno_f' if k % 3 else 'dach_f2', [ring(p, q, 7, h - 0.1), ring(p, q * 0.75, 7, h + q * 0.45), ring(p, q * 0.2, 7, h + q * 0.7)])


def rack(x, y, rz, seed):
    """Spears and axes standing in a rack."""
    rr = random.Random(seed)
    with place((x, y, 0), rz):
        for s in (-1, 1):
            beam(TIM[0], (s * 4.5, 0, -0.4), (s * 4.5, 0, 5.2), 0.8)
        for z in (1.4, 4.4):
            beam(TIM[1], (-5.0, 0, z), (5.0, 0, z), 0.55)
        for k in range(6):
            X = -3.6 + k * 1.45
            h = rr.uniform(7.0, 8.6)
            beam('deski2', (X, -0.9, 0), (X, 0.45, h), 0.26)
            if k % 3 == 1:
                hull('metal2', [(X + p, 0.42 + q, h - 0.3 + z) for p, z in ((-0.1, 0.3), (1.4, 0.7), (1.5, -1.0), (-0.1, -0.6)) for q in (-0.1, 0.1)])
            else:
                hull('metal2', [(X, 0.45, h + 1.6), (X - 0.4, 0.45, h + 0.3), (X + 0.4, 0.45, h + 0.3), (X, 0.25, h), (X, 0.6, h)])
        sbox((-5.0, 5.0), (-1.0, 0.7), (0, 5.2))


def monolith(x, y, h, w, seed, lean=0.0):
    """A standing stone of the ritual ring: raw, bare, leaning in, held by an iron band with thorns."""
    rr = random.Random(seed)
    az = math.atan2(PIT[1] - y, PIT[0] - x)
    with place((x, y, 0), az - PI / 2, rx=-lean):
        q = [(-1, -0.7), (-0.55, -1), (0.5, -1), (1, -0.6), (0.95, 0.7), (0.4, 1), (-0.6, 0.95), (-1, 0.5)]
        rings = []
        for z, k in ((-1.5, 1.0), (h * 0.35, rr.uniform(0.92, 1.0)), (h * 0.75, rr.uniform(0.78, 0.86))):
            rings.append([(px * w / 2 * k, py * w * 0.34 * k, z + rr.uniform(-0.3, 0.3)) for px, py in q])
        sl = rr.choice((-1, 1)) * 0.22
        rings.append([(px * w * 0.27 + sl * w * 0.3, py * w * 0.18, h + px * sl * w * 0.6) for px, py in q])
        loft(BAS[seed % 3], rings)
        z = h * 0.55
        loft('metal', [[(px * w * 0.485, py * w * 0.33, z) for px, py in q], [(px * w * 0.47, py * w * 0.32, z + 1.1) for px, py in q]])
        for s in (-1, 1):
            thorn((s * w * 0.44, 0, z + 0.4), 0 if s > 0 else PI, 4.0, 0.55, 2.0, 0.8, 'metal', 4, 3)
    for k in range(3):
        a = rr.uniform(0, 6.28)
        rock(BAS[k], (x + math.cos(a) * w * 0.62, y + math.sin(a) * w * 0.62, 0.2), (1.9, 1.6, 1.5), seed * 5 + k, 9)
    scyl(x, y, w * 0.5, (0, h * 0.95))


def hooded(x, y, rz, s, seed, light=26):
    """A faceless hooded figure of basalt holding a bowl of warm fire."""
    with place((x, y, 0), rz, s=s):
        boxr('baz3', (-6, 6), (-6, 6), (-0.6, 2.4))
        boxr('baz', (-5.2, 5.2), (-5.2, 5.2), (2.4, 4.0))
        n = 10

        def r_(rx, ry, z, cy=0.0):
            return [(rx * math.cos(2 * PI * (i + .5) / n) * (1.0 if i % 2 else 0.90), cy + ry * math.sin(2 * PI * (i + .5) / n) * (1.0 if i % 2 else 0.90), z) for i in range(n)]
        loft('baz2', [r_(4.7, 4.3, 4.0), r_(3.7, 3.3, 10.0), r_(3.2, 2.6, 16.0), r_(4.3, 2.7, 20.0, 0.1), r_(3.3, 2.3, 22.0, 0.1), r_(1.6, 1.5, 23.2)])
        hull('baz', [(sx * a, b, c) for sx in (-1, 1) for a, b, c in ((2.3, -1.6, 21.6), (2.5, 1.7, 21.6), (2.4, -2.5, 25.0), (2.1, 1.8, 26.0), (1.1, -2.3, 27.6), (0.8, 1.2, 28.0))] + [(0, 0.6, 29.4), (0, -2.9, 27.2)])
        hull('mrok', [(sx * a, b, c) for sx in (-1, 1) for a, b, c in ((1.7, -2.45, 22.4), (1.75, -2.72, 24.8), (0.75, -2.78, 26.6), (1.5, -1, 23.0), (1.5, -1, 25.0))])
        for sx in (-1, 1):
            tube('baz2', [(sx * 4.2, 0, 19.2), (sx * 4.6, -2.4, 15.8), (sx * 2.2, -5.0, 15.4)], [1.5, 1.6, 1.25], 6)
            hull('mrok', [(sx * 0.9 + dx, -2.78, 24.2 + dz) for dx, dz in ((-.1, 0), (.1, 0), (0, .1))] + [(sx * .9, -2.6, 24.2)])
            hull('oko', [(sx * 0.35, -2.88, 24.2), (sx * 1.15, -2.82, 24.75), (sx * 1.0, -2.82, 24.1), (sx * 0.7, -2.5, 24.3)])
        loft('metal', [ring((0, -5.6), 1.3, 8, 14.6), ring((0, -5.6), 2.8, 8, 16.6)])
        flames((0, -5.6, 16.3), 1.9, 5.5, seed, ('ogien', 'ogien2'), 5)
        if light:
            lamp((0, -5.6, 19.5), light, 1.6, WARM, light * 22)
        sbox((-6, 6), (-6, 6), (0, 4.0))
        scyl(0, 0, 4.4, (4.0, 28.0))


# ---------------------------------------------------------------- 1: the gatehouse and the front
def skull_head():
    """The horned beast's skull carved in wood over the passage; local origin: the middle of its teeth, face to -Y."""
    # the long snout, the face between the eyes, the high brow
    hull('rzezba', mir([(5.2, -11.0, 0.6), (6.6, -7.0, 0.0), (6.9, 1.0, 0.0), (5.6, -10.4, 6.0), (7.4, -4.0, 8.0), (4.4, -8.6, 15.0), (7.8, 1.0, 14.0)]))
    # (the ridge of the nose thins out under the brows: a bar crossing them would read as a sign)
    hull('rzezba', mir([(1.9, -11.8, 1.8), (1.9, -11.3, 9.0), (2.6, -9.4, 17.0), (0.4, -9.2, 21.0), (3.0, -7.4, 9.0), (4.6, -6.0, 19.0)]))
    for s in (-1, 1):       # the forehead's carved plates, a spread of three on either side, pointed at the brow
        for k, (x0, x1, top) in enumerate(((0.4, 3.4, 33.5), (3.9, 7.2, 35.0), (7.8, 11.6, 34.0))):
            z = 25.6 + k * 1.1
            hull('rzezba3' if k == 1 else 'rzezba2', [(s * x, y - 0.55 * (q == 0), zz) for q in (0, 1) for x, y, zz in (((x0 + x1) / 2, -7.0 + k * 0.9, z), (x0, -5.6 + k * 0.5, z + 4), (x1, -5.0 + k * 0.7, z + 4.4), ((x0 + x1) / 2 + 0.6, -3.9 + k * 0.6, top))])
        thorn((s * 3.2, -3.0, 34.0), -PI / 2 + s * 0.5, 9.0, 1.1, 3.0, 1.4, 'ciern2', 5, 4)
    hull('rzezba', mir([(5.6, -8.0, 13.0), (8.6, -4.2, 13.0), (9.0, 2.0, 12.0), (6.0, -7.4, 21.0), (11.5, 2.0, 22.0), (9.8, -3.6, 21.0)]))
    hull('rzezba', mir([(4.0, -7.2, 22.5), (12.6, -3.4, 24.0), (14.2, 2.0, 25.0), (12.0, -2.8, 31.0), (6.0, -4.6, 35.0), (8.0, 2.0, 37.0), (13.0, 2.0, 33.0)]))
    for s in (-1, 1):
        # cheekbones, brows drawn down in anger, deep sockets with the violet glow
        hull('rzezba2', [(s * x, y, z) for x, y, z in ((7.2, -7.2, 12.8), (9.6, -7.6, 15.4), (14.8, -3.4, 18.6), (16.0, 0.6, 22.0), (12.6, 1.0, 13.6), (9.0, -3.0, 11.6), (14.6, -3.0, 21.4))])
        hull('rzezba2', [(s * x, y, z) for x, y, z in ((1.6, -10.6, 20.4), (2.0, -10.0, 24.6), (9.0, -9.0, 26.2), (15.6, -4.2, 29.4), (15.2, -4.0, 26.8), (8.6, -9.2, 23.4), (3.0, -6.0, 24.0), (13.0, -1.0, 28.0))])
        hull('mrok', [(s * x, y, z) for x, y, z in ((3.6, -8.0, 16.6), (4.0, -8.4, 21.4), (12.6, -5.4, 25.4), (13.0, -4.6, 19.0), (8.0, -7.4, 15.6), (8.0, -2.0, 20.0))])
        hull('oko', [(s * x, y, z) for x, y, z in ((5.0, -8.9, 19.0), (6.0, -8.9, 17.6), (11.4, -6.7, 20.6), (11.2, -6.6, 22.8), (7.2, -8.3, 21.0), (8.4, -5.0, 20.0))])
        # nose hollows, teeth, the great fangs beside the passage
        hull('mrok', [(s * x, y, z) for x, y, z in ((0.9, -12.0, 4.4), (2.9, -11.5, 3.4), (3.7, -10.9, 6.4), (2.0, -11.3, 10.6), (1.6, -9.0, 6.0))])
        for k, (x, L) in enumerate(((1.1, 3.0), (2.9, 3.4), (4.5, 4.2))):
            tube('kosc', [(s * x, -10.4 + 0.2 * k, 1.4), (s * x * 1.02, -10.8 + 0.2 * k, 1.0 - L * 0.5), (s * x, -10.2 + 0.2 * k, 1.0 - L)], [0.85, 0.65, 0], 5)
        tube('kosc', [(s * 6.6, -8.4, 3.0), (s * 7.6, -9.6, -2.0), (s * 7.9, -9.6, -6.0), (s * 7.2, -8.6, -10.0)], [1.7, 1.5, 0.95, 0], 6)
        # horns: thick ridged roots, a wide sweep out and up, pale tips
        P = [(10.0, -1.5, 31.0), (17.0, -10.5, 32.0), (26.0, -15.0, 36.5), (32.5, -16.5, 45.5), (34.0, -15.5, 56.0), (31.0, -14.0, 66.0), (25.5, -14.0, 74.5)]
        P = [(s * x, y, z) for x, y, z in P]
        rad = [5.2, 4.5, 3.9, 3.2, 2.4, 1.5, 0]
        tube('rzezba3', P[:5], rad[:5], 7)
        tube('kosc', P[4:], rad[4:], 7)
        for i in range(4):
            a, b_ = Vector(P[i]), Vector(P[i + 1])
            for t in (0.2, 0.7):
                c = a.lerp(b_, t)
                r = rad[i] + (rad[i + 1] - rad[i]) * t
                e = (b_ - a).normalized() * 0.55
                tube('rzezba', [c - e, c + e], [r * 1.13, r * 1.13], 7)
    # iron that holds it to the gate: a band over the snout, bolts on the brow
    hull('metal', mir([(5.9, -10.9, 11.0), (6.3, -10.5, 12.6), (8.0, 0, 11.0), (8.0, 0, 12.6), (2.4, -11.6, 11.0), (2.4, -11.0, 12.6)]))
    for x, z in ((5.0, 31.0), (9.5, 30.0), (0, 32.0)):
        for s in ((-1, 1) if x else (1,)):
            rock('metal2', (s * x, -4.6 + x * 0.12, z), (0.9, 0.7, 0.9), 5, 8, 1)


def gatehouse():
    y0, y1 = GATE
    ym = (y0 + y1) / 2
    for s in (-1, 1):
        # the flanking towers: a stepped heap of columns, a boarded storey leaning over, bent roofs (the west one taller)
        cx = s * 21.5
        hs, hw, hr = (40, 17, 42) if s < 0 else (36, 15, 35)
        boxr('baz3', (cx - 10, cx + 10), (y0 + 1.5, y1 - 0.5), (-1, hs))
        rr = random.Random(11 + s)
        for i, (px, py) in enumerate([(-10, y0 + 1), (-5.2, y0 - .5), (0.2, y0), (5.4, y0 - .6), (10, y0 + 1), (-10, y1 - 1), (-5, y1), (0, y1 + .3), (5, y1), (10, y1 - 1),
                                      (-10.2, ym - 4), (10.2, ym - 4), (-10.2, ym + 1.5), (10.2, ym + 1.5)]):
            inner = px * s < -9
            top = hs * (0.97 if inner else rr.uniform(0.62, 0.98))
            column(cx + px * (0.93 if inner else 1.0), py, 3.0 if inner else 3.6, top, 300 + i + (s > 0) * 40)
        for i in range(5):
            column(cx + s * 1.5 + rr.uniform(-9, 11) * s, y0 - 4.0 - rr.uniform(0, 1.5), 2.6, rr.uniform(5, 15), 380 + i + (s > 0) * 10)
        for k in range(4):
            X = cx - 9.5 + 19 * k / 3
            beam(TIM[k % 3], (X, y0 + 1, hs - 7), (X, y0 - 3.4, hs + 0.5), 1.3)
        with place((cx, ym, 0)):
            boxr('deski', (-12, 12), (-12.4, 11.6), (hs, hs + hw))
            for sx in (-1, 1):
                for sy in (-12.4, 11.6):
                    beam(TIM[0], (sx * 12, sy, hs - 1), (sx * 12, sy, hs + hw + 0.5), 1.7)
            for sy in (-12.4, 11.6):
                for z in (hs + 0.4, hs + hw * 0.36, hs + hw - 0.3):
                    beam(TIM[2], (-12.6, sy, z), (12.6, sy, z), 1.3)
                for X in (-5.4, 5.4):
                    beam(TIM[1], (X, sy, hs), (X, sy, hs + hw), 1.1)
                M = mtx((0, sy - 0.1 if sy < 0 else sy + 0.1, hs + hw * 0.66), (0, 0, 0 if sy < 0 else PI))
                slit(M, 3.0, hw * 0.5, 'okno_f')
            for sx in (-1, 1):
                for z in (hs + 0.4, hs + hw * 0.36, hs + hw - 0.3):
                    beam(TIM[2], (sx * 12, -12.4, z), (sx * 12, 11.6, z), 1.3)
                slit(mtx((sx * 12.1, 0, hs + hw * 0.66), (0, 0, sx * PI / 2)), 3.0, hw * 0.5, 'okno_f')
            for px in (-1, 1):
                for py in (-1, 1):
                    thorn((px * 11.5, py * 11.5, hs - 1), math.atan2(py, px), hw + hr * 0.5, 1.7, 7.5, 5.0, 'ciern' if px > 0 else 'ciern2')
        spire((cx, ym), 17.8, hs + hw - 0.5, hr, FIO if s < 0 else WEG, 8, 6, (s * -3.0, 4.0), seed=21 + s)
        banner(mtx((s * 25.5, y0 - 3.9, 32.0)), 9.0, 25.0, 40 + s)
        sbox((cx - 11.5, cx + 13.0) if s > 0 else (cx - 13.0, cx + 11.5), (y0 - 2.5, y1 + 2.5), (0, 75))
        # the doors, thrown open against the passage's back
        with place((s * 11.6, y1 + 4.7, 0), 0.1 if s > 0 else PI - 0.1):
            for k in range(4):
                boxr(('deski', 'deski2')[k % 2], (0.2 + k * 2.4, 2.45 + k * 2.4), (-0.6, 0.6), (0.4, 21 + (k % 2) * 1.2))
            for z in (4, 11.5, 18.5):
                boxr('metal2', (0, 10), (-0.95, 0.95), (z, z + 1.1))
            sbox((0, 10), (-0.9, 0.9), (0, 21))
        basket(s * 17.5, -194.0, 9.0, 1.9, 60 + s, True, 44)
    # the bridge over the passage: beams, a boarded room, its own roof; the skull on its face
    for y in (y0 + 1, y0 + 6.5, y1 - 6, y1 - 0.5):
        beam(TIM[int(abs(y)) % 3], (-12, y, 25.2), (12, y, 25.2), 2.2)
    boxr('deski', (-12.5, 12.5), (y0 - 0.5, y1), (26.2, 46))
    for z in (27, 36.5, 45.6):
        beam(TIM[2], (-12, y1 + 0.2, z), (12, y1 + 0.2, z), 1.4)
    for X in (-7.5, 0, 7.5):
        beam(TIM[1], (X, y1 + 0.2, 26), (X, y1 + 0.2, 46), 1.2)
    for X in (-3.75, 3.75):
        slit(mtx((X, y1 + 0.3, 32), (0, 0, PI)), 2.6, 6.4, 'okno_f')
    # the raised iron grille's teeth in the passage's roof
    for k in range(7):
        X = -9 + 3 * k
        loft('metal2', [ring((X, ym + 3), 0.45, 4, 26), ring((X, ym + 3), 0.45, 4, 22.4), [(X, ym + 3, 21.0)]])
    beam('metal2', (-10.5, ym + 3, 23.4), (10.5, ym + 3, 23.4), 0.5, 0.9)
    with place((0, ym, 0), PI / 2):
        saddle(-9.5, 9.5, 11.5, 46, 62, WEG, 71, rows=4, segs=2, ov=1.0)
    sbox((-12, 12), (y0 - 1.0, y1 + 1), (24.0, 60))
    with place((0, y0 - 0.4, 24.0)):
        skull_head()


def approach():
    way([(0, -214), (0, -160)], 8.5, 5, 6.4, 0.10)
    rr = random.Random(8)
    # rows of thorns and sharpened stakes that narrow the last steps before the gate
    for s in (-1, 1):
        for i in range(4):
            x, y = s * (17 + i * 5.5), -205 + i * 5.0
            thorn((x, y, -1), PI / 2 - s * PI / 2 + (0 if s > 0 else 0) + rr.uniform(-0.3, 0.3), 15 + 5 * i, 1.5 + 0.2 * i, 5 + i, 8 + 2 * i, 'ciern' if i % 2 else 'ciern2')
            for k in range(2):
                rock(BAS[k], (x + rr.uniform(-2.5, 2.5), y + rr.uniform(-2.5, 2.5), 0.2), (2.2, 1.9, 1.6), 90 + i * 3 + k + (s > 0) * 20, 9)
            scyl(x, y, 1.8, (0, 12))
        for i in range(9):
            x = s * (42 + i * 5.2)
            y = -186 + 0.6 * rr.uniform(-1, 1)
            stake(x, y, 0.95, 9.5, 700 + i + (s > 0) * 20, lean=(0, -0.55))
        beam(TIM[1], (s * 40, -187.5, 1.9), (s * 86, -187.5, 1.9), 1.0)
        sbox((40, 86) if s > 0 else (-86, -40), (-190, -185), (0, 6))


def gate_file():
    part('gate')
    gatehouse()
    with place((0, -4, 0)):
        approach()
    palisade(EAST[0], EAST[1], 27, 101, thorns=3)
    palisade(WEST[0], WEST[1], 27, 102, out=-1, thorns=3)
    for i, t in enumerate(TOWERS['gate']):
        tower(*t, seed=110 + i)
    # behind the gate: a guards' fire and their benches in the west corner
    crates(-47, -164.0, 0.05, 5)
    rack(46, -163.5, PI, 6)


# ---------------------------------------------------------------- 2: the palisade yard
def fire_ring(x, y, r, violet=False, light=32):
    n = 9
    for k in range(n):
        a = 2 * PI * k / n
        rock(BAS[k % 3], (x + r * math.cos(a), y + r * math.sin(a), 0.4), (r * 0.36, r * 0.3, 1.1), 400 + k, 9)
    for k in range(4):
        a = k * 1.57 + 0.4
        beam(TIM[k % 3], (x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), 0.5), (x, y, 2.6), 0.75)
    flames((x, y, 0.4), r * 0.7, r * 1.7, 33, ('ogien_f', 'ogien_f2') if violet else ('ogien', 'ogien2'), 6)
    lamp((x, y, 4.0), light, 1.8, VIOLET if violet else WARM, light * 26)
    scyl(x, y, r * 1.1, (0, 2.0))


def yard_file():
    part('yard')
    for k, (a, b_) in enumerate(((1, 2), (2, 3))):
        palisade(EAST[a], EAST[b_], 25, 120 + k, thorns=2)
        palisade(WEST[a], WEST[b_], 25, 124 + k, out=-1, thorns=2)
    for i, t in enumerate(TOWERS['yard']):
        tower(*t, seed=130 + i)
    way([(0, -164), (0, -84)], 8.0, 15, 6.4, 0.22, 0.1)
    # the west side: the cultists' tents round their fire; the east side: posts, butts, racks under the wall
    tent(-94, -139, D2R(78), 21, 17, 13.5, ('plotno', 'plotno2'), 1, True)
    tent(-101, -118, D2R(88), 22, 18, 15, ('plotno2', 'plotno'), 2)
    tent(-68, -148, D2R(152), 19, 16, 12.5, ('plotno', 'plotno2'), 3, True)
    fire_ring(-70, -117, 3.4)
    for k, (x, y, a) in enumerate(((-63.5, -112, 1.0), (-66, -125, 2.2), (-75, -108.5, 0.1))):
        with place((x, y, 0), a):
            loft(TIM[k], [[(-3.6, py, pz + 1.0) for py, pz in [(1.0 * math.cos(q * 1.047), 1.0 * math.sin(q * 1.047)) for q in range(6)]],
                          [(3.6, py, pz + 1.0) for py, pz in [(0.9 * math.cos(q * 1.047), 0.9 * math.sin(q * 1.047)) for q in range(6)]]])
            sbox((-3.6, 3.6), (-1, 1), (0, 1.9))
    tent(90, -148, D2R(-52), 22, 18, 15, ('plotno', 'plotno2'), 4)
    for i, (x, y, a) in enumerate(((74, -128, -1.5), (84, -121, -1.3), (73, -115, -1.7), (85, -108, -1.5), (74, -101, -1.4))):
        dummy(x, y, a, 20 + i, i)
    target(108, -112, D2R(-82), 1)
    target(107, -98, D2R(-96), 2)
    rack(98, -88, PI + 0.0, 9)
    rack(-58, -88.5, PI, 10)
    crates(60, -89.5, 0.1, 12)
    basket(64, -139, 7.0, 1.4, 72, False, 34)
    crates(112, -128, 1.2, 13)
    dead_tree(-116, -96, 25, 14)
    for s in (-1, 1):  # fires on the broken columns beside the ribs
        with place((s * 20.4, -83.4, 6.6)):
            basket(0, 0, 4.6, 1.4, 70 + s, True, None, solid=False)
    lamp((0, -88, 13), 40, 1.7, VIOLET, 800)
    # the wall to the ritual yard: the middle way 26 wide between two bent ribs, a second gap 20 wide in the west
    h = 19
    palisade((13.0, WALL1), EAST[3], h, 140, thorns=3, both=True)
    palisade((-75.0, WALL1), (-13.0, WALL1), h, 141, thorns=2, both=True)
    palisade(WEST[3], (-95.0, WALL1), h, 142, thorns=1, both=True)
    for s in (-1, 1):
        # ribs of the gate: black timber bent like tusks, they never meet
        P = [(s * 15.0, WALL1, -1), (s * 17.0, WALL1, 9), (s * 16.5, WALL1, 19), (s * 12.5, WALL1, 28), (s * 6.0, WALL1, 34)]
        tube(TIM[1], P, [3.0, 2.8, 2.3, 1.6, 0], 7)
        for i in range(1, 4):
            thorn(P[i], 0 if s > 0 else PI, 6, 0.8, 3.2, 1.0, 'metal', 4, 3)
        for i in range(3):
            column(s * (17 + i * 3.2), WALL1 - 4 + i, 2.6, 9 - i * 2, 150 + i + (s > 0) * 5)
        scyl(s * 16.2, WALL1, 3.0, (0, 24))
        with place((s * 27, WALL1 - 4.3, 0)):
            banner(mtx((0, 0, 17.5)), 7.5, 13, 160 + s)
    for x in (-75, -95):
        column(x, WALL1, 3.4, 14, 170 + x)
        scyl(x, WALL1, 3.0, (0, 14))
    # the sparring ground: trodden earth in a ring of half sunk stones
    rr = random.Random(77)
    loft('ziemia', [[(x, y, z) for x, y, z in ring((0, -120), 20, 18, -0.4)], [(x * rr.uniform(0.95, 1.0), y, 0.1) for x, y, _ in ring((0, -120), 19.5, 18)]])
    for k in range(26):
        a = 2 * PI * k / 26
        if abs(math.cos(a)) > 0.35:
            slab(21.5 * math.cos(a), -120 + 21.5 * math.sin(a), 1.3, 2.2, a, 860 + k, 0.4)
    wall_banners(((121.5, -103, -90 - 12), (-121.0, -98, 90 + 9)), 20.5, 8, 15, 180)
    mushrooms(-112, -84, 190)
    mushrooms(106, -140, 191)
    lie = []
    while len(lie) < 16:            # loose flags, none over another (two level tops would flicker)
        x, y = rr.uniform(-50, 50), rr.uniform(-150, -90)
        if abs(x) < 13 or math.hypot(x, y + 120) < 27 or any(math.hypot(x - q[0], y - q[1]) < 8 for q in lie):
            continue
        lie.append((x, y))
        slab(x, y, rr.uniform(2, 3.6), rr.uniform(1.6, 2.8), rr.uniform(0, 6.28), 800 + len(lie), 0.14)


# ---------------------------------------------------------------- 3: the ritual yard
def mark(c, r, z, m='krag', seed=1):
    """A flat ring of thorns on the ground."""
    n = 28
    for i in range(n):
        a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n
        f = [(c[0] + q * math.cos(a), c[1] + q * math.sin(a), z) for q, a in ((r, a0), (r, a1), (r * 0.965, a1), (r * 0.965, a0))]
        quad(m, f, (0, 0, 1))
        if i % 2 == 0:
            am = (a0 + a1) / 2
            quad(m, [(c[0] + q * math.cos(a), c[1] + q * math.sin(a), z) for q, a in ((r * 0.968, am - 0.05), (r * 0.90, am + 0.02), (r * 0.82, am + 0.11), (r * 0.90, am + 0.055), (r * 0.968, am + 0.05))], (0, 0, 1))


def bramble(x, y, seed):
    """The great thorn bush that broke the ground by the east wall: thick stems arching over each other, spines along them."""
    rr = random.Random(seed)
    for k in range(6):
        a = 2 * PI * k / 6 + rr.uniform(-0.3, 0.3)
        h = rr.uniform(20, 36)
        P = arc((x + 5 * math.cos(a), y + 5 * math.sin(a), -1.5), a + 0.5, h, rr.uniform(12, 18), rr.uniform(-9, 14), 6)
        R = [3.0 * (1 - (i / 6) ** 1.4) for i in range(7)]
        tube('ciern' if k % 2 else 'ciern2', P, R, 6)
        for i in range(1, 6):
            for q in (0, 1):
                thorn(P[i], a + 1.6 + q * 3.1 + rr.uniform(-0.3, 0.3), R[i] * 1.9 + 1.2, R[i] * 0.42 + 0.1, R[i] * 1.3 + 1, 0.4, 'kosc' if i == 5 else 'ciern', 4, 2)
    for k in range(7):
        a = 2 * PI * k / 7
        rock(BAS[k % 3], (x + 8 * math.cos(a), y + 8 * math.sin(a), 0.5), (3.4, 2.8, 2.8), seed + k, 10)
    scyl(x, y, 8.6, (0, 20))


def candles(x, y, seed, n=4):
    rr = random.Random(seed)
    for k in range(n):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0.2, 1.4) if k else 0
        p = (x + d * math.cos(a), y + d * math.sin(a))
        h = rr.uniform(0.7, 2.2)
        loft('wosk', [ring(p, 0.3, 5, -0.2), ring(p, 0.26, 5, h)])
        loft('ogien_f2', [ring(p, 0.13, 4, h), [(p[0], p[1], h + 0.75)]])


def ritual_file():
    part('ritual')
    for k, (a, b_) in enumerate(((3, 4), (4, 5))):
        palisade(EAST[a], EAST[b_], 26, 200 + k, thorns=2)
        palisade(WEST[a], WEST[b_], 26, 204 + k, out=-1, thorns=2)
    for i, t in enumerate(TOWERS['ritual']):
        tower(*t, seed=210 + i)
    px, py = PIT
    # the floor: rings of flags round the fire, the thorn ring burnt into the ground
    rr = random.Random(5)
    for r, n, w in ((13.5, 14, 3.0), (20.5, 20, 3.2), (39.5, 34, 3.3)):
        for i in range(n):
            if rr.random() < (0.06 if r < 30 else 0.22):
                continue
            a = 2 * PI * (i + 0.5) / n
            slab(px + r * math.cos(a), py + r * math.sin(a), w, r * PI / n * 1.0, a, 900 + i + int(r), rr.uniform(0.14, 0.26))
    mark(PIT, 31.0, 0.22)
    way([(0, WALL1 + 4), (0, py - 42)], 8.0, 25, 6.0, 0.1)
    way([(0, py + 42), (0, WALL2 - 2)], 8.0, 26, 6.0, 0.1)
    # the fire pit
    n = 12
    for k in range(n):
        a = 2 * PI * k / n
        with place((px, py, 0), a):
            hull(BAS[k % 3], [(x, y, z) for x, z in ((5.4, -0.5), (9.4, -0.5), (8.6, 2.0), (5.8, 2.4)) for y in (-(x * 0.262), x * 0.262)])
            if k % 2 == 0:
                thorn((9.0, 0, -0.5), 0, 9.5, 0.95, 2.4, 4.6, 'metal', 5, 4)
    loft('wegiel', [ring(PIT, 6.2, 10, -0.5), ring(PIT, 5.4, 10, 1.3)])
    flames((px, py, 1.0), 5.0, 17.0, 3, n=9)
    lamp((px, py, 9.0), 60, 2.6, VIOLET, 5200)
    scyl(px, py, 9.2, (0, 2.6))
    scyl(px, py, 6.0, (2.6, 14))
    # the ring of bare stones, open to the ways in from the south, the north and both sides
    for k, (deg, h, w) in enumerate(((20, 22, 8.5), (44, 27, 9.5), (136, 25, 9), (160, 20, 8), (200, 24, 9), (224, 29, 10), (316, 21, 8.5), (340, 26, 9))):
        a = D2R(deg)
        r = 50.0
        monolith(px + r * math.cos(a) * 1.28, py + r * math.sin(a) * 0.86, h, w, 220 + k, 0.09)
        candles(px + r * 0.9 * math.cos(a + 0.09) * 1.28, py + r * 0.9 * math.sin(a + 0.09) * 0.86, 230 + k)
    # the witnesses: two hooded figures with bowls of warm fire; the bramble; the elders' house in the west
    hooded(-62, WALL2 - 8.0, 0.30, 1.0, 1)
    hooded(62, WALL2 - 8.0, -0.25, 1.0, 2)
    bramble(92, -44, 240)
    mushrooms(80, -34, 241, 8, 1.3)
    mushrooms(101, -58, 242, 7, 1.2)
    mushrooms(-98, -72, 243)
    house(-88, -34, PI / 2, 44, 17, 10, 19, 13, FIO, 250, door=6.0)
    basket(-70, -22, 7.0, 1.3, 251, False, 24)
    crates(-77, -5, 1.4, 14)
    # the wall to the keep's yard: the roofed gate in the middle (28 wide), a second gap 20 wide in the east
    h = 20
    palisade((14.0, WALL2), (74.0, WALL2), h, 260, thorns=2, both=True)
    palisade((95.0, WALL2), EAST[5], h, 261, thorns=1, both=True)
    palisade(WEST[5], (-14.0, WALL2), h, 262, thorns=3, both=True)
    for s in (-1, 1):
        for y in (-3.6, 3.6):
            beam(TIM[1], (s * 15.6, WALL2 + y, -1), (s * 14.6, WALL2 + y, 25), 2.4)
        for i in range(4):
            column(s * (15.8 + (i % 2) * 3.2), WALL2 + (-2.9 if i < 2 else 2.9), 2.7, 10 - (i % 2) * 4, 270 + i + (s > 0) * 5)
        beam(TIM[2], (s * 14.7, WALL2 - 3.6, 13.5), (s * 8.5, WALL2 - 3.6, 21.4), 1.1)
        beam(TIM[2], (s * 14.7, WALL2 + 3.6, 13.5), (s * 8.5, WALL2 + 3.6, 21.4), 1.1)
        scyl(s * 16.0, WALL2, 3.0, (0, 25))
        sbox((13.6, 20.5) if s > 0 else (-20.5, -13.6), (WALL2 - 5.0, WALL2 + 5.0), (0, 9))
    for y in (-3.6, 3.6):
        beam(TIM[0], (-19, WALL2 + y, 22.4), (19, WALL2 + y, 22.4), 2.0)
    with place((0, WALL2, 0)):
        saddle(-17.5, 17.5, 5.2, 24.2, 33, FIO, 280, rows=3, segs=4, ov=1.8)
        hull('czarne3', [(x, y, z) for y in (-8.0, -7.0) for x, z in ((-7.6, 24.6), (-5, 28.4), (5, 28.4), (7.6, 24.6), (4.4, 19.6), (-4.4, 19.6))])
        for q in (-1, 1):
            beam(TIM[2], (q * 5.6, -7.2, 26.4), (q * 5.6, -3.4, 26.4), 0.8)
        sign(mtx((0, -8.0, 23.6)), 10.0, 'oko', 0.08)
    sbox((-20, 20), (WALL2 - 6, WALL2 + 6), (20.0, 32))
    for x in (74, 95):
        column(x, WALL2, 3.4, 15, 290 + x)
        scyl(x, WALL2, 3.0, (0, 15))


# ---------------------------------------------------------------- 4: the keep's yard, the Elite's place, the keep
def elite_place():
    ex, ey = ELITE
    z = ELITE_Z
    loft('plyta3', [ring(ELITE, ELITE_R - 0.4, 32, -1), ring(ELITE, ELITE_R - 0.4, 32, z - 0.15)])
    n = 46
    for i in range(n):
        a = 2 * PI * (i + 0.5) / n
        x, y = ex + ELITE_R * math.cos(a), ey + ELITE_R * math.sin(a)
        if y > ey + 26 or (y < ey - 14 and abs(x) < STAIR[2] + 1) or (abs(y - ey) < 6.6):
            continue
        column(x, y, 2.35, z - 0.2 + 0.5 * math.sin(i * 2.4), 500 + i, slope=0.04)
    # flags in rings, flush with the floor; the glowing ring of thorns and the eye
    rr = random.Random(17)
    for r, m, w in ((27.6, 30, 2.9), (19.0, 18, 4.9), (8.6, 8, 4.6)):
        for i in range(m):
            a = 2 * PI * (i + 0.5) / m
            slab_top(ex + r * math.cos(a), ey + r * math.sin(a), w * 0.96, r * PI / m * 0.94, a, 1000 + i + int(r), z)
    mark(ELITE, 23.6, z + 0.2)
    sign(Matrix.Translation((ex, ey - 1.0, z + 0.2)) @ Euler((-PI / 2, 0, 0)).to_matrix().to_4x4(), 15.0, 'krag', 0.0)
    scyl(ex, ey, ELITE_R - 0.3, (0, z))
    # the broad stair
    y0, y1, hw = STAIR
    steps = 7
    run = (y1 - y0) / steps
    for k in range(steps):
        ya = y0 + run * k
        boxr(PLY[k % 3], (-hw - 0.4 * (steps - k), hw + 0.4 * (steps - k)), (ya, ey - 12), (-0.5 + k, k + 1.0)) if k == steps - 1 else \
            boxr(PLY[k % 3], (-hw - 0.4 * (steps - k), hw + 0.4 * (steps - k)), (ya, ya + run + 0.6), (-0.5, k + 1.0))
    sbox((-hw - 0.5, hw + 0.5), (y0 - 0.6, y1 - 1.0), (0, z), kind='ramp')
    sbox((-hw - 0.5, hw + 0.5), (y1 - 1.0, ey - 12), (0, z))
    # its cheeks: blocks with the great thorn pillars that carry the violet fire
    for s in (-1, 1):
        x = s * (hw + 5.6)
        boxr('baz', (x - 3.6, x + 3.6), (y0 + 3, y1 + 7), (-1, z + 1.6))
        for i in range(3):
            column(x + s * 3.0, y0 + 5 + i * 6, 2.6, z - 1 + i, 540 + i + (s > 0) * 5)
        boxr('plyta2', (x - 4.1, x + 4.1), (y0 + 2.5, y1 + 7.5), (z + 1.6, z + 2.5))
        with place((x, y0 + 7.5, z + 2.4)):
            basket(0, 0, 6.0, 1.7, 550 + s, True, 40, solid=False)
        sbox((x - 4.4, x + 4.4), (y0 + 2.4, y1 + 7.6), (0, z + 2.5))
        scyl(x, y0 + 7.5, 2.6, (z + 2.5, z + 11))
        # the side ramps down to the yard's aisles
        R0, R1 = ELITE_R - 1.0, ELITE_R + 16.0
        with place((ex, ey, 0), 0 if s > 0 else PI):
            hull('plyta', [(R0, y, q) for y in (-6, 6) for q in (-0.5, z)] + [(R1, y, q) for y in (-6, 6) for q in (-0.5, 0.05)])
            for k in range(6):
                t = (k + 0.5) / 6
                X, Z = R0 + (R1 - R0) * t, z * (1 - t)
                hull(PLY[k % 3], [(X + d, y, Z - d * z / 17.0 + q) for d in (-1.15, 1.15) for y in (-5.6, 5.6) for q in (-0.2, 0.12)])
            for sy in (-1, 1):
                hull('baz3', [(X, y, q) for X, zt in ((R0 - 0.6, z + 1.5), (R1, 1.3)) for y in (sy * 6.0, sy * 7.6) for q in (-0.5, zt)])
            with place(((R0 + R1) / 2, 0, 0), PI / 2):
                sbox((-6.1, 6.1), (-8.5, 8.5), (0, z), kind='ramp')
                for sy in (-1, 1):
                    sbox((6.0, 7.6) if sy > 0 else (-7.6, -6.0), (-8.5, 0), (0, 4.4))
                    sbox((6.0, 7.6) if sy > 0 else (-7.6, -6.0), (0, 8.5), (0, 8.2))
    # claws round the edge of the place, bent over it but high above any head
    for deg in (-38, 38, 142, 218):
        a = D2R(deg)
        x, y = ex + (ELITE_R + 1.6) * math.cos(a), ey + (ELITE_R + 1.6) * math.sin(a)
        thorn((x, y, -1), a, 34, 2.7, 5, 13, 'ciern2', 7, 7)
        for k in range(3):
            column(x + 2.6 * math.cos(a + k * 2.1), y + 2.6 * math.sin(a + k * 2.1), 2.2, 8.6 + k, 560 + k + int(deg))
        scyl(x, y, 3.0, (0, 20))


def slab_top(x, y, rx, ry, rz, seed, z):
    """A flag lying on the Elite's floor: 0.1 proud of it."""
    with place((x, y, z - 0.1)):
        slab(0, 0, rx, ry, rz, seed, 0.2)


def keep():
    kx, ky = KEEP
    F = ky - 26.0                       # the front's plane
    # the drum and its cloak of columns: tall behind, stepping down to both sides
    loft('baz3', [ring(KEEP, 25, 12, -1), ring(KEEP, 23.5, 12, 84)])
    rr = random.Random(31)
    n = 17
    for i in range(n):
        a = D2R(-52 + 284 * i / (n - 1))
        column(kx + 24.5 * math.cos(a), ky + 22.0 * math.sin(a), 5.6, rr.uniform(56, 82), 600 + i)
    for i in range(22):
        a = D2R(-44 + 268 * i / 21)
        r = rr.uniform(30, 35)
        column(kx + r * math.cos(a), ky + r * 0.86 * math.sin(a), rr.uniform(3.8, 5.0), rr.uniform(16, 46), 640 + i)
    for s in (-1, 1):
        for i, (x, h) in enumerate(((13.5, 66), (20.0, 54), (26.0, 38), (31.0, 25))):
            column(kx + s * x, F + 0.6 + i * 1.2, 4.6 - 0.3 * i, h - (4 if s > 0 else 0), 680 + i + (s > 0) * 7)
    boxr('baz', (kx - 10.5, kx + 10.5), (F, F + 6), (0, 70))
    # the door: closed, twice as high as an ogre, a frame of bent thorns, light through its eye
    lean_door(mtx((kx, F - 0.1, ELITE_Z)), 13.0, 23.0)
    for s in (-1, 1):
        P = [(s * 9.0, F - 1.5, 0), (s * 10.6, F - 2.4, 14), (s * 9.6, F - 2.8, 25), (s * 5.4, F - 3.0, 33), (s * 1.6, F - 3.2, 38)]
        tube('ciern2', P, [2.4, 2.2, 1.7, 1.1, 0], 7)
        for i in (1, 2, 3):
            thorn(P[i], 0 if s > 0 else PI, 5, 0.75, 2.6, 0.6, 'ciern', 4, 3)
        banner(mtx((s * 19.0, F - 3.2, 48.0)), 9.5, 30, 700 + s)
    sign(mtx((kx, F - 0.55, ELITE_Z + 13.6)), 8.0, 'oko', 0.12)
    # the master's balcony over the door: a boarded bay on bent brackets, lit from within
    with place((kx, F, 0)):
        for s in (-1, 1):
            tube('ciern2', [(s * 7.0, 1.0, 40), (s * 7.2, -3.4, 44.5), (s * 7.4, -7.0, 50.5)], [1.5, 1.3, 1.0], 6)
        hull('czarne2', mir([(8.6, 1, 50), (8.6, -5.0, 50), (5.4, -8.6, 50), (8.6, 1, 51.6), (8.6, -5.0, 51.6), (5.4, -8.6, 51.6)]))
        hull('deski', mir([(7.4, 1, 51.6), (7.4, -4.4, 51.6), (4.6, -7.4, 51.6), (7.7, 1, 64), (7.7, -4.6, 64), (4.8, -7.7, 64)]))
        for s in (-1, 1):
            for x, y in ((7.5, -4.5), (4.7, -7.5)):
                beam(TIM[2], (s * x, y, 51), (s * x * 1.03, y * 1.03, 64.4), 1.0)
            slit(mtx((s * 6.15, -6.1, 58.3), (0, 0, s * D2R(46))), 1.9, 6.6, 'okno')
        slit(mtx((0, -7.55, 58.3)), 4.4, 8.0, 'okno')
        for z in (54.0, 63.8):
            beam(TIM[2], (-4.8, -7.7, z), (4.8, -7.7, z), 0.8)
        for k, (q, za, zb) in enumerate(((1.22, 63.4, 68.5), (0.86, 67.6, 74.0))):
            loft(FIO[k], [[(x * q, y * q + (0 if q > 1 else 0.4), za) for x, y in ((8.6, 1.6), (-8.6, 1.6), (-8.6, -5.2), (-5.2, -8.8), (5.2, -8.8), (8.6, -5.2))],
                          [(x * q * (0.66 if k == 0 else 0.12), (y - 1.6) * q * (0.66 if k == 0 else 0.12) + 1.6, zb) for x, y in ((8.6, 1.6), (-8.6, 1.6), (-8.6, -5.2), (-5.2, -8.8), (5.2, -8.8), (8.6, -5.2))]])
    # the jettied timber head with the great Eye
    z0, z1 = 82, 108
    for i in range(16):
        a = 2 * PI * i / 16
        beam(TIM[i % 3], (kx + 23 * math.cos(a), ky + 23 * math.sin(a), z0 - 11), (kx + 29.5 * math.cos(a), ky + 29.5 * math.sin(a), z0 + 0.5), 1.9)
    storey(KEEP, 30.5, z0, z1, 8, 'deski', 9, 1.05, windows=(1, 3, 6, 7), a0=0.5)
    # the face towards the yard (-Y): the Eye on a boarded shield between two brow beams
    fy = ky - 30.5 * math.cos(PI / 8) - 0.9
    with place((kx, fy, (z0 + z1) / 2), rx=0.03):
        hull('czarne3', [(x, y, z) for x, z in ((-14, 0), (-7.5, 7.4), (0, 9.6), (7.5, 7.4), (14, 0), (7.5, -7.4), (0, -9.6), (-7.5, -7.4)) for y in (-1.2, 1.2)])
        sign(mtx((0, -1.25, 0)), 25.0, 'oko', 0.35)
        q = [(x * 25.0, z * 25.0) for x, z in [(-0.4 + 0.8 * i / 8, 0.15 * math.sin(PI * i / 8)) for i in range(9)]]
        quad('sztandar2', [(x, -1.4, z) for x, z in q + [(x, -z) for x, z in q[-2:0:-1]]], (0, -1, 0))
        for s in (-1, 1):
            tube('ciern2', [(s * 1.5, -2.2, 9.0), (s * 9, -2.8, 9.5), (s * 16, -2.4, 6.0), (s * 21, -1.0, 9.5), (s * 24.5, 0.5, 17.5)], [1.0, 1.5, 1.5, 1.0, 0], 6)
    lamp((kx, fy - 7, 95), 60, 1.8, VIOLET, 5200)
    # the skirt of shingles, the watch room, the bent spire
    loft(FIO[0], [ring(KEEP, 34.5, 8, z1 - 2.5), ring(KEEP, 35, 8, z1 - 1.2), ring(KEEP, 28.5, 8, z1 + 5)])
    loft(FIO[1], [ring(KEEP, 29.6, 8, z1 + 3.4), ring(KEEP, 30, 8, z1 + 4.6), ring(KEEP, 22, 8, z1 + 13)])
    storey(KEEP, 20.5, z1 + 9, z1 + 25, 8, 'deski2', 10, 1.04, windows=(1, 3, 5, 7, 0, 2, 4, 6), glow='okno')
    spire(KEEP, 27.5, z1 + 24, 58, FIO, 8, 7, (-6.0, 7.0), seed=77)
    # horns of the head: eight great thorns, the front pair the largest
    for k in range(8):
        a = PI / 8 + k * PI / 4
        big = k in (5, 6)
        thorn((kx + 29 * math.cos(a), ky + 29 * math.sin(a), z0 + 2), a, 62 if big else 48, 3.0 if big else 2.4, 15 if big else 12, 13 if big else 9, 'ciern' if k % 2 else 'ciern2', 7, 7)
    # two unequal turrets on the shoulders
    for x, y, r, hs, hw, hr, m, sd in ((-39, ky - 3, 10.5, 66, 16, 40, WEG, 5), (37, ky + 6, 9.0, 44, 14, 32, FIO, 8)):
        tower(x, y, r, hs, hw, hr, m, sd, solid=False)
    # the halls at the keep's feet close the yard to the walls
    for s in (-1, 1):
        with place((s * 49, 175, 0), s * -0.28):
            boxr('baz3', (-11, 11), (-8, 9), (-1, 9))
            columns((-11, -8), (11, -8), 2.6, 7, 13, 720 + s, off=0.8, gap=1.7)
            boxr('deski', (-11, 11), (-7.4, 8), (8, 20))
            for i in range(4):
                beam(TIM[i % 3], (-10.4 + i * 6.93, -7.6, 8), (-10.4 + i * 6.93, -7.6, 20), 1.0)
            for i in range(3):
                slit(mtx((-6.9 + i * 6.93, -7.5, 14.6)), 2.4, 6.0, 'okno')
            beam(TIM[2], (-11, -7.7, 19.6), (11, -7.7, 19.6), 1.1)
            saddle(-11, 11, 8.2, 20, 33, WEG if s > 0 else FIO, 730 + s, rows=4, segs=3)
            sbox((-12, 12), (-10, 10), (0, 30))
    sbox((-36, 36), (F - 0.6, ky + 24), (0, 80))
    # the claws of the ground: the giant thorns that close round the keep from behind
    for k, (x, y, h, r, reach, curl) in enumerate(((-66, 183, 92, 6.0, 15, 42), (64, 187, 78, 5.4, 13, 36), (-45, 207, 118, 6.6, 14, 46), (43, 209, 104, 6.2, 14, 42), (-2, 217, 90, 5.6, 9, 20))):
        a = math.atan2(y - ky, x - kx)
        P = thorn((x, y, -2), a, h, r, reach, curl, 'ciern' if k % 2 else 'ciern2', 8, 9)
        for i in (2, 4, 6):
            for q in (-1, 1):
                rad = r * (1 - (i / 9) ** 1.35)
                thorn(P[i], a + q * 1.25, rad * 2.6 + 2, rad * 0.45, rad * 2.0 + 1.0, 0.5, 'ciern', 5, 3)
        for i in range(4):
            q = a + i * 1.57 + 0.4
            rock(BAS[i % 3], (x + 7 * math.cos(q), y + 7 * math.sin(q), 1), (4.6, 3.8, 4.4), 760 + k * 5 + i, 11)


def keep_file():
    part('keep')
    for k, (a, b_) in enumerate(((5, 6), (6, 7), (7, 8), (8, 9))):
        palisade(EAST[a], EAST[b_], 28, 300 + k, thorns=2)
        palisade(WEST[a], WEST[b_], 28, 306 + k, out=-1, thorns=2)
    for i, t in enumerate(TOWERS['keep']):
        tower(*t, seed=310 + i)
    way([(0, WALL2 + 8), (0, STAIR[0])], 13.0, 35, 7.0, 0.06)
    # the barracks in the west, the open smithy in the east, both at the yard's edge
    house(-92, 52, PI / 2, 52, 19, 11, 21, 15, WEG, 320, door=-4.0)
    house(-102, 124, D2R(62), 30, 16, 10, 0, 13, FIO, 321, door=0.0, storeys=1)
    smithy(94, 52)
    for s in (-1, 1):
        basket(s * 62, 22, 8.0, 1.5, 330 + s, s > 0, None)
    lamp((-62, 22, 11), 34, 1.5, WARM, 900)
    lamp((62, 22, 11), 34, 1.5, VIOLET, 900)
    for s in (-1, 1):
        beast(s * 47, 92, s * 0.30, 400 + s)
        dead_tree(s * 118, 30 + s * 8, 24 + s * 3, 410 + s)
        for i in range(5):
            column(s * (56 + i * 4.2), WALL2 + 7.0 + (i % 2) * 1.8, 2.6, 13 - 2.2 * i, 420 + i + (s > 0) * 7)
        sbox((54, 76) if s > 0 else (-76, -54), (WALL2 + 3, WALL2 + 11), (0, 6)) if s < 0 else sbox((54, 74), (WALL2 + 3, WALL2 + 11), (0, 6))
    dead_tree(-116, 78, 27, 412)
    wall_banners(((131.5, 30, -90 - 29), (136.6, 82, -90 + 4), (-131.0, 26, 90 + 36)), 23, 8.5, 17, 430)
    mushrooms(118, 130, 440, 8, 1.2)
    mushrooms(-124, 98, 441)
    crates(-76, 92, 1.7, 21)
    crates(74, 88, 0.2, 22)
    rack(112, 84, D2R(-100), 23)
    dummy(98, 112, -2.2, 24, 0)
    dummy(88, 120, -2.0, 25, 1)
    elite_place()
    keep()


def beast(x, y, rz, seed):
    """A crouching horned beast of basalt on a block, watching the yard from the stair's side."""
    with place((x, y, 0), rz):
        boxr('baz3', (-5.4, 5.4), (-8, 8), (-0.6, 3.0))
        boxr('plyta2', (-6, 6), (-8.6, 8.6), (3.0, 3.9))
        hull('baz2', mir([(3.4, 7, 3.9), (3.9, 6, 9), (2.0, 7.2, 10.5), (3.6, 0, 10), (2.2, -2.5, 14.5), (4.4, -4, 12), (3.4, -5, 6.5)]))
        for s in (-1, 1):
            hull('baz', [(s * a, b, c) for a, b, c in ((2.0, -7.6, 3.9), (4.6, -7.6, 3.9), (4.8, -3.4, 3.9), (4.8, -3.6, 11), (3.0, -5.6, 11.2), (2.2, -4, 3.9))])
            hull('baz', [(s * a, b, c) for a, b, c in ((3.0, 7.4, 3.9), (5.2, 7.0, 3.9), (5.2, 0.6, 3.9), (4.8, 4.4, 9.4), (3.0, 6.6, 9.4), (3.2, 0.6, 3.9))])
            tube('ciern2', [(s * 2.0, -5.0, 18.2), (s * 4.6, -4.4, 19.4), (s * 6.2, -5.0, 22.0), (s * 5.6, -6.6, 25.0)], [1.2, 1.0, 0.65, 0], 6)
            hull('oko', [(s * a, b, c) for a, b, c in ((0.9, -9.25, 15.9), (2.1, -8.3, 16.9), (2.0, -8.35, 16.2), (1.4, -7.0, 16.2))])
            hull('ciern2', [(s * a, b, c) for a, b, c in ((0.5, -9.8, 16.8), (2.7, -8.2, 18.2), (2.8, -7.0, 17.2), (0.6, -8.0, 18.0), (2.6, -8.3, 17.5))])
        hull('baz2', mir([(1.5, -11.6, 12.4), (1.7, -11.2, 14.2), (2.6, -8.0, 12.2), (2.9, -6, 13.5), (2.7, -7.2, 17.6), (2.2, -3.6, 18.6), (1.2, -8.0, 18.6), (2.8, -2.6, 14.0)]))
        sbox((-6, 6), (-8.6, 8.6), (0, 3.9))
        sbox((-4.8, 4.8), (-7.6, 7.4), (3.9, 11))
        sbox((-3, 3), (-11, -2.5), (11, 19))


def dead_tree(x, y, h, seed):
    """A bare black tree, bowed, its boughs thinning to thorns."""
    rr = random.Random(seed)
    a = rr.uniform(0, 6.28)
    P = arc((x, y, -1), a, h, h * 0.22, h * 0.3, 6)
    R = [h * 0.085 * (1 - 0.8 * i / 6) for i in range(7)]
    tube('czarne', P, R, 7)
    for i in range(2, 7):
        for q in range(2):
            b = a + rr.uniform(0, 6.28)
            L = h * rr.uniform(0.28, 0.45) * (1.2 - i * 0.1)
            Q = arc(P[i], b, L * 0.7, L * 0.75, -L * 0.2, 4)
            tube('czarne2', Q, [R[i] * 0.62 * (1 - k / 4) for k in range(5)], 5)
    for k in range(4):
        b = a + k * 1.57
        tube('czarne', [(x, y, 1.6), (x + math.cos(b) * 2.6, y + math.sin(b) * 2.6, 0.9), (x + math.cos(b) * 5.5, y + math.sin(b) * 5.5, -0.5)], [h * 0.05, h * 0.035, 0], 5)
    scyl(x, y, h * 0.085, (0, h * 0.7))


def smithy(x, y):
    """The cult's open smithy: a roof on posts over a basalt furnace with a warm mouth, an anvil, thorn-blades in the making."""
    with place((x, y, 0), -PI / 2):
        for px in (-13, 0, 13):
            for py in (-8, 8):
                beam(TIM[(px + 13) // 13], (px, py, -0.6), (px, py, 13), 1.5)
                scyl(px, py, 1.0, (0, 13))
        for py in (-8, 8):
            beam(TIM[2], (-15, py, 13), (15, py, 13), 1.4)
        saddle(-14, 14, 9, 13.6, 25, WEG, 340, rows=4, segs=3, ov=2.2)
        sbox((-16, 16), (-11, 11), (13, 22))
        # the furnace at the back
        for i, (cx, cy, h) in enumerate(((-6, 6.5, 14), (-1.4, 7.2, 30), (3.2, 7.0, 27), (7.2, 6.4, 12), (0.8, 9.6, 34), (-9.8, 7.4, 8))):
            column(cx, cy, 3.0, h, 345 + i)
        quad('ogien', [(-3.4, 3.6, 1.6), (4.2, 3.6, 1.6), (3.4, 3.6, 6.0), (0.4, 3.6, 7.6), (-2.8, 3.6, 6.0)], (0, -1, 0))
        hull('baz3', [(px, py, z) for px in (-4.6, 5.4) for py in (3.7, 7) for z in (-0.5, 9.0)])
        flames((0.4, 3.0, 1.0), 1.7, 4.4, 350, ('ogien', 'ogien2'), 5)
        lamp((0.4, 0.5, 6.0), 34, 2.0, WARM, 1000)
        sbox((-12, 9.5), (3.4, 11), (0, 13))
        # the anvil on its block, a trough
        loft(TIM[0], [ring((0.5, -3.4), 1.7, 8, -0.3), ring((0.5, -3.4), 1.5, 8, 2.0)])
        hull('metal2', [(0.5 + a, -3.4 + b_, z) for a, b_, z in ((-1.5, -.7, 2.9), (-1.5, .7, 2.9), (1.4, -.7, 2.9), (1.4, .7, 2.9), (3.2, 0, 3.9), (-1.7, -.8, 4.0), (-1.7, .8, 4.0), (1.6, -.8, 4.0), (1.6, .8, 4.0))])
        hull('metal', [(0.5 + a, -3.4 + b_, z) for a in (-1, 1) for b_ in (-.6, .6) for z in (1.9, 3.0)])
        scyl(0.5, -3.4, 1.9, (0, 3.9))
        hull('deski', [(px, py, z) for px, q in ((8, 1), (13, 1)) for py in (-4.4, -1.6) for z in (-0.3, 2.6)])
        quad('metal2', [(8.4, -4.0, 2.65), (12.6, -4.0, 2.65), (12.6, -2.0, 2.65), (8.4, -2.0, 2.65)], (0, 0, 1))
        sbox((7.8, 13.2), (-4.6, -1.4), (0, 2.6))
        for k in range(4):
            thorn((-11 + k * 1.7, 0.6, -0.2), PI / 2, 8 - k * 0.6, 0.45, 1.6, 0.4, 'metal2', 4, 4)
        sbox((-12, -5), (-0.2, 2.6), (0, 6))


def build_scene():
    gate_file()
    yard_file()
    ritual_file()
    keep_file()


# ---------------------------------------------------------------- the scene for the renders
def figure(x, y, z=0.0, yaw=0.0, m='c_man', m2='c_man2', s=1.0):
    with place((x, y, z), yaw, s=s):
        for sx in (-1, 1):
            boxr(m2, sorted((sx * 0.08, sx * 0.92)), (-0.45, 0.45), (0, 2))
            boxr(m, sorted((sx * 1.05, sx * 1.8)), (-0.45, 0.45), (2, 4))
        boxr(m, (-1, 1), (-0.5, 0.5), (2, 4))
        boxr(m2 if m != 'c_man' else 'kosc', (-0.6, 0.6), (-0.6, 0.6), (4.05, 5.2))


def cultist(x, y, z=0.0, yaw=0.0, s=1.25, m='c_cult'):
    with place((x, y, z), yaw, s=s):
        loft(m, [ring((0, 0), 1.35, 7, 0), ring((0, 0), 0.95, 7, 2.6), ring((0, 0), 1.2, 7, 3.7), ring((0, 0), 0.6, 7, 4.3)])
        hull('c_cult2', [(sx * a, b, c) for sx in (-1, 1) for a, b, c in ((0.6, -0.6, 4.0), (0.65, 0.5, 4.0), (0.6, -0.7, 4.9), (0.5, 0.5, 5.1))] + [(0, 0.2, 5.8)])
        for sx in (-1, 1):
            box('oko', (sx * 0.24, -0.72, 4.6), (0.2, 0.08, 0.12))
        beam('c_trunk', (1.4, -0.6, 0), (1.4, -0.6, 5.6), 0.2)


def context_scene():
    part('ctx')
    rr = random.Random(4)
    # the forest floor: coarse patches; the trodden earth in the courts
    b = store('c_ground')
    st = 24
    for i in range(-22, 22):
        for j in range(-20, 24):
            x, y = i * st, j * st
            inside = abs(x + 12) < 128 and -170 < y + 12 < 160
            m = ('c_ground3' if rr.random() < 0.75 else 'c_path') if inside else ('c_ground' if rr.random() < 0.6 else 'c_ground2')
            for t in (((x, y), (x + st, y), (x + st, y + st)), ((x, y), (x + st, y + st), (x, y + st))):
                quad(m if rr.random() < 0.8 or inside else 'c_ground2', [(p[0], p[1], -0.02) for p in t], (0, 0, 1))
    boxr('c_path', (-9, 9), (-480, -200), (-0.5, 0.05))

    def inside(x, y):
        return abs(x) < 158 and -206 < y < 216
    k = 0
    while k < 330:
        a, d = rr.uniform(0, 2 * PI), rr.uniform(150, 420)
        x, y = d * math.cos(a), d * math.sin(a)
        if inside(x, y) or (abs(x) < 26 + (abs(y + 200) * 0.18 if y < -200 else 0) and y < 0) or (-330 < y < -200 and abs(x) < 70):
            continue
        k += 1
        h = rr.uniform(26, 58)
        loft('c_trunk', [ring((x, y), h * 0.03, 5, -1), ring((x, y), h * 0.02, 5, h * 0.4)])
        for t in range(4):
            q = t / 4
            loft('c_pine' if (t + k) % 2 else 'c_pine2', [ring((x, y), h * 0.2 * (1 - q * 0.8), 7, h * (0.2 + 0.62 * q), rr.random()), [(x, y, h * (0.2 + 0.62 * q) + h * 0.3)]])
    for k in range(26):
        a = 2 * PI * k / 26
        d = rr.uniform(640, 760)
        loft('c_hill' if k % 2 else 'c_hill2', [ring((d * math.cos(a), d * math.sin(a)), 170, 8, -10, rr.random()), ring((d * math.cos(a), d * math.sin(a)), 60, 8, rr.uniform(60, 120), rr.random())])
    for x, y, a in ((-3, -216, PI), (4, -212, PI), (0, -209, PI), (7, -218, PI)):
        figure(x, y, 0, a)
    for x, y, a in ((-20, -120, 0.4), (22, -128, -0.4), (0, -106, 0), (-34, -100, 0.5), (36, -104, -0.6), (12, -142, 0)):
        cultist(x, y, 0, a)
    for x, y, a in ((-18, -52, 2.4), (20, -48, -2.2), (-22, -20, 0.9), (16, -14, -0.6), (30, -34, -1.4)):
        cultist(x, y, 0, a)
    for x, y, a in ((-24, 46, 0.2), (26, 50, -0.2), (0, 62, 0), (-40, 30, 0.4), (44, 28, -0.4)):
        cultist(x, y, 0, a)
    cultist(0, 133, ELITE_Z, 0, 2.6, 'c_elite')
    for x, y, a in ((-6, 22, PI), (5, 18, PI), (0, -70, PI), (-7, -150, PI)):
        figure(x, y, 0, a)
    figure(-12, 108, ELITE_Z, 2.8)


SHOTS = [
    ((26, -300, 9.5), (0, -168, 40), 26, 'PERSP'),            # 1 the way to the gate
    ((5, -157, 9), (-3, -20, 21), 19, 'PERSP'),               # 2 yard 1 from the gate
    ((-10, -77, 9.5), (6, 30, 25), 18, 'PERSP'),               # 3 yard 2 from the middle gap
    ((24, 20, 9), (-6, 140, 50), 18, 'PERSP'),               # 4 yard 3 with the keep
    ((0, 4, 700), (0, 0, 0), 0, 'ORTHO'),                     # 5 top view
    ((-250, -330, 230), (0, 0, 10), 30, 'PERSP'),             # 6 the whole from the air
    ((14, 100, 14), (-2, 160, 32), 17, 'PERSP'),               # 7 on the Elite's place
    ((-6, -140, 9), (-95, -112, 12), 20, 'PERSP'),            # 8 the tents
    ((6, -140, 9), (100, -112, 12), 20, 'PERSP'),           # 9 the training side
    ((-34, 70, 10), (100, 48, 14), 20, 'PERSP'),              # a the smithy
    ((0, 113, 13), (0, -80, 24), 20, 'PERSP'),                # b back from the stair to the gate
    ((34, -66, 9), (-76, -14, 18), 20, 'PERSP'),              # c the elders' house, a hooded figure
    ((190, -430, 60), (0, 40, 60), 34, 'PERSP'),              # d from afar over the trees
    ((0, -206, 7), (0, -160, 46), 18, 'PERSP'),               # e under the skull
    ((28, -62, 9), (96, -26, 15), 20, 'PERSP'),                 # f the bramble, the second gap
    ((-88, 100, 10), (-8, 134, 24), 20, 'PERSP'),              # g the side ramp to the Elite's place
    ((14, 28, 9), (-100, 60, 14), 20, 'PERSP'),               # h the barracks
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
    p.inputs['Metallic'].default_value = 0.4 if name.startswith('metal') else 0.0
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
    stops = [(0.0, '#8F8FA8'), (0.1, '#7480A6'), (0.3, '#4A5C8C'), (1.0, '#2A3860')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        cr.elements.new(pos).color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.7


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
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.55'))
    setup_world()
    for name, en, col, rot in (('sun', 2.2, (1.0, 0.80, 0.66), (52, 0, -38)), ('fill', 0.6, (0.6, 0.66, 1.0), (48, 0, 140))):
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
        sc.view_settings.exposure = float(arg('--exposure', '0.55')) + (1.1 if kind == 'ORTHO' else 0.0)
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
