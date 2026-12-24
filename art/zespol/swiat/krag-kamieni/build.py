"""Krąg Szeptów (swiat.krag-kamieni): the stone circle of Szepczące Łąki on the Wolf Hills ridge.

v02 (2026-12-24, after the critic's 70): in the middle an ancient hawthorn in blossom, higher than every stone, grown
round a split rune stone, its roots over a stepped dais with the great altar slab before it; a flagged walk goes from the
gate once round the circle and into the dais (the spiral of the stones' marks); round the stones an old earth bank, open
at the gate; from the merchant road at the ridge's foot a flagged avenue climbs to the gate between rune stones and
lanterns. The stones wear moss on their own facets and lichen on the rock, no strips. The ground of the hill and of the
avenue is the model's own (krag_trawa*, krag_ziemia: the game's terrain follows it, Geo.relief).

The ring: nine weathered stones on r 23 and the trilithon gate facing the path. One leans outward, one sideways, one
fell and broke in two, one is a stump; the tallest, the Whisper Stone, stands opposite the gate.

Units: 1 Blender unit = 1 stud. Origin = hill centre at the surrounding ground level. Blender Z up, GLB Y up.
The gate and path face Blender -Y. One mesh per material named krag_<material>.

    /tmp/bpyenv/bin/python build.py [--ver v02] [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb and <ver>_1..4.png (the avenue from its foot, the altar, before the gate, from above; 5-stud figures: 3.3 in the art's
studs, the game shows it 1.5 times as large). Ground plane, road, trees, hills, mountains and the figure are render-only.
"""
import json
import math
import os
import random
import sys

import bpy  # noqa: E402  (first: it provides bmesh and mathutils)
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '20'))
RENDER = '--no-render' not in argv

def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}


def bm(m):
    if m not in BM:
        BM[m] = bmesh.new()
    return BM[m]


def merge(src, m):
    b = bm(m)
    mp = {v: b.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


def boxM(m, M, c, s):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    b = bm(m)
    vs = [b.verts.new(M @ (Vector(c) + Vector(p))) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def box(m, c, s, rot=(0, 0, 0)):
    boxM(m, mtx(c, rot), (0, 0, 0), s)


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def drape(b, m, nz, thick, seed, hang=(0.4, 1.5), bare=0.0):
    """Moss or turf grown on a rock (its bmesh, scene coordinates before XF): the rock's own upward facets raised by
    `thick`, their edge running down the facets beside them: the green lies on the rock, no lid over it."""
    rr = random.Random(seed)
    b.normal_update()
    up = {f for f in b.faces if f.normal.z > nz and rr.random() >= bare}
    if not up:
        return
    out = bmesh.new()
    top, low = {}, {}
    for f in up:
        for v in f.verts:
            if v not in top:
                n = sum((g.normal for g in v.link_faces if g in up), Vector()).normalized()
                top[v] = out.verts.new(v.co + n * thick * rr.uniform(0.7, 1.3))
    for f in up:
        out.faces.new([top[v] for v in f.verts])
    for f in up:
        for lp in f.loops:
            e = lp.edge
            side = [g for g in e.link_faces if g not in up]
            if not side:
                continue
            for v in e.verts:
                if v in low:
                    continue
                fs = [g for g in v.link_faces if g not in up and any(h in up for ee in g.edges for h in ee.link_faces)]
                d = Vector()
                for g in fs:
                    n = g.normal
                    d += (Vector((0, 0, -1)) + n * n.z).normalized() * rr.uniform(*hang) + n * 0.1
                low[v] = out.verts.new(v.co + d / max(1, len(fs)))
            a, c = lp.vert, lp.link_loop_next.vert
            if low[a] is not low[c]:
                out.faces.new([low[a], low[c], top[c], top[a]])
    merge(out, m)


def hull(m, pts, M=None, moss=None):
    """moss = (material, least upward normal, thickness, seed, hang)"""
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if moss:
        drape(b, *moss)
    merge(b, m)


def beam(m, a, b_, t, w=None, roll=0.0):
    """A square timber from point a to point b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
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


def prism(m, pts2, depth, M):
    """A flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


def rock(m, c, s, seed, n=11, flat=0.0, moss=None):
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
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))), moss=moss)


# ---------------------------------------------------------------- palette (style C, cool dusk)
PAL = {
    'k_mid': '#7D8283', 'k_light': '#949998', 'k_dark': '#61666A', 'k_base': '#4E4C48', 'plyta': '#8C8B84', 'plyta2': '#777A78', 'plyta3': '#9A9688',
    'mech': '#4F6B36', 'mech2': '#6B7F3A', 'porost': '#A49C6C',
    'trawa': '#557A45', 'trawa2': '#4A6E3D', 'trawa3': '#668A4A', 'zdzblo': '#7C9A52', 'zdzblo2': '#5E8240',
    'ziemia': '#66573F', 'drewno': '#3B2A1F', 'kora': '#4A3A2C', 'metal': '#1E1E22',
    'glog': '#3E5E36', 'glog2': '#4C6E3E', 'kwiat_b': '#EDE6D6', 'kwiat_z': '#E8C95A', 'kwiat_f': '#9A7BC4', 'kwiat_r': '#D98AA0',
    'wstazka_c': '#B0573C', 'wstazka_n': '#3D5C9A', 'wstazka_z': '#D9B240', 'wosk': '#E9DFC6',
    'ogien': '#FFB35C', 'runa': '#A9D2FF',
}
EMIT = {'ogien': 2.2, 'runa': 2.4}
ROUGH = {'metal': 0.45, 'wstazka_c': 0.8, 'wstazka_n': 0.8, 'wstazka_z': 0.8}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4C7040', 'c_ground': '#5F5242', 'c_road': '#7E7B76',
       'c_oak': '#3B5E34', 'c_oak2': '#45693A', 'c_birch': '#5E8040', 'c_trunk': '#3A2D22', 'c_bark': '#D9D4C8',
       'c_far': '#3A4660', 'c_far2': '#465373', 'c_snow': '#DCE5F0', 'c_field': '#8C8550', 'c_field2': '#6F7A42',
       'c_man': '#C22A22', 'c_rock': '#7A7872', 'c_hill': '#4E7342'}

R = random.Random(20261218)

# ---------------------------------------------------------------- layout
KT = 8.0                 # the hilltop's height over the model's base
EDGE = 34.6              # the model's own hilltop reaches so far (the game's levelled ground goes on at 8.6)
RING = 23.0              # stone ring radius (stone centres)
FRONT = -math.pi / 2     # the gate and the path face Blender -Y (toward the road)
DAIS = (0.0, 8.5)        # the middle of the dais: the altar on its near side, the hawthorn on its far side
FOOT = -107.0            # the avenue's foot by the merchant road
LIGHTS = []              # warm point lights (pos, W, range)
BLUE = []                # faint cool lights by the brightest glyphs (pos, W, range)
SOLIDS = []              # collision besides the ring's stones: ('cyl', (x, y), r, (z0, z1)) or ('box', x, y, z, yaw degrees)

with open(os.path.join(HERE, 'teren.json')) as f_:
    TEREN = json.load(f_)   # the game's own ground south of the circle (teren.luau)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def natural(x, y):
    """The game's ground there: the ridge, levelled round the circle (the placement's pad: 8.6 to r 34, natural from 52)."""
    r_, x0, y0, st = TEREN['rows'], TEREN['x0'], TEREN['y0'], TEREN['step']
    u, v = min(max((x - x0) / st, 0), len(r_[0]) - 1.001), min(max((y - y0) / st, 0), len(r_) - 1.001)
    i, k = int(u), int(v)
    u, v = u - i, v - k
    z = (r_[k][i] * (1 - u) + r_[k][i + 1] * u) * (1 - v) + (r_[k + 1][i] * (1 - u) + r_[k + 1][i + 1] * u) * v
    return 8.6 + (z - 8.6) * smooth((math.hypot(x, y) - 34) / 18)


WAY = [(1.5, -110.0), (0.5, -98.0), (-3.5, -84.0), (-6.5, -70.0), (-5.0, -56.0), (-1.0, -43.0), (0.0, -33.0), (0.0, -20.0)]


def way_x(y):
    """The avenue's middle (a smooth line through WAY)."""
    P = WAY
    k = max(0, min(len(P) - 2, sum(1 for p in P if p[1] <= y) - 1))
    p0, p1, p2, p3 = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
    t = max(0.0, min(1.0, (y - p1[1]) / (p2[1] - p1[1])))
    return 0.5 * (2 * p1[0] + (p2[0] - p0[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t + (3 * p1[0] - p0[0] - 3 * p2[0] + p3[0]) * t ** 3)


def way_z(y):
    """The avenue's height along its middle: the ridge's, evened out over 12 studs."""
    return sum(natural(way_x(max(FOOT - 3, min(-33.0, y + d))), max(FOOT - 3, min(-33.0, y + d))) for d in range(-6, 7, 2)) / 7


def bank(a):
    """How much of the old earth bank stands at this angle: open at the gate, broken where the stone fell out over it."""
    k = 1.0
    for a0, w in ((FRONT, 0.40), (FRONT + math.radians(282), 0.30)):
        d = abs(math.atan2(math.sin(a - a0), math.cos(a - a0)))
        k = min(k, smooth((d - w * 0.55) / (w * 0.6)))
    return k * (0.86 + 0.14 * math.sin(5 * a + 1.0))


def hill_h(r, a):
    z = KT + 0.75 - 0.35 * smooth(r / 20.0)
    z += 1.45 * bank(a) * smooth((r - 24.8) / 3.6) * (1 - smooth((r - 29.2) / 5.2))
    return z + (8.55 - 8.40) * smooth((r - 30) / 4)


def ground(x, y):
    r = math.hypot(x, y)
    if r <= EDGE:
        return hill_h(r, math.atan2(y, x))
    if -34.0 >= y >= FOOT - 3:
        d = abs(x - way_x(y))
        z = way_z(y) * (1 - smooth((d - 2.8) / 3.6)) + natural(x, y) * smooth((d - 2.8) / 3.6)
        t = smooth((-34.0 - y) / 5.0)
        return 8.5 * (1 - t) + z * t
    return natural(x, y)


def solid_cyl(x, y, r, z0, z1):
    SOLIDS.append(('cyl', (round(x, 2), round(y, 2)), round(r, 2), (round(z0, 1), round(z1, 1))))


def solid_box(cx, cy, hx, hy, z0, z1, yaw=0.0):
    SOLIDS.append(('box', (cx - hx, cx + hx), (cy - hy, cy + hy), (z0, z1), yaw))


def up_faces(b):
    for f in b.faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()


# ---------------------------------------------------------------- the ground: the hilltop, its bank, the avenue's bed
def grass_of(x, y):
    v = math.sin(x * 0.31 + 1.7 * math.sin(y * 0.17)) + math.sin(y * 0.37 + 1.3 * math.sin(x * 0.23 + 2))
    return 'trawa2' if v > 0.85 else 'trawa3' if v < -0.95 else 'trawa'


def sheet(rows, closed, mat):
    """Quads between rows of points as triangles, each in the material mat(middle point) picks."""
    for A, B in zip(rows, rows[1:]):
        n = len(A)
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            for t in ((A[i], A[k], B[k]), (A[i], B[k], B[i])):
                c = sum((Vector(p) for p in t), Vector()) / 3
                b = bm(mat(c))
                f = b.faces.new([b.verts.new(p) for p in t])
                f.normal_update()
                if f.normal.z < 0:
                    f.normal_flip()


def hill():
    n = 52
    rows = []
    for ri, r in enumerate((0.01, 3, 6, 9, 12, 15, 18, 20.5, 23, 25.0, 26.7, 28.2, 29.6, 31.2, 32.8, EDGE)):
        row = []
        for i in range(n):
            a = math.tau * (i + (0.5 if ri % 2 else 0)) / n
            rr_ = r * (1 + (0.012 * math.sin(i * 3.7 + ri * 2.1) if 1 < ri < 15 else 0))
            row.append((rr_ * math.cos(a), rr_ * math.sin(a), hill_h(r, a) + (0.07 * math.sin(i * 5.3 + ri * 1.9) if ri > 1 else 0)))
        rows.append(row)
    sheet(rows, True, lambda c: grass_of(c.x, c.y))
    # the avenue's bed: worn earth in the middle, grass shoulders running into the ridge
    rows = []
    y = FOOT
    while y < -33.6:
        w = 1.0 + 0.9 * smooth((FOOT + 9 - y) / 9)
        x0 = way_x(y)
        rows.append([(x0 + o * w + 0.25 * math.sin(y * 1.3 + o), y, ground(x0 + o * w, y) + (0.0 if abs(o) > 5 else 0.05)) for o in (-7.0, -4.9, -3.2, -1.2, 1.2, 3.2, 4.9, 7.0)])
        y += 1.9
    rows.append([(o, -33.7, ground(o, -33.7) + 0.04) for o in (-7.0, -4.9, -3.2, -1.2, 1.2, 3.2, 4.9, 7.0)])
    sheet(rows, False, lambda c: 'ziemia' if abs(c.x - way_x(c.y)) < 2.6 * (1.0 + 0.9 * smooth((FOOT + 9 - c.y) / 9)) else grass_of(c.x, c.y))


def flag(x, y, r, seed, z=None, n=6, rx=1.0, yaw=0.0, thick=0.13, mats=('plyta', 'plyta2', 'plyta3')):
    """One flagstone lying in the ground, its top a hand's breadth over it, bevelled, tilted with the ground."""
    rr = random.Random(seed)
    ps = []
    for i in range(n):
        a = math.tau * (i + rr.uniform(-0.18, 0.18)) / n
        u, v = r * rx * math.cos(a) * rr.uniform(0.86, 1.08), r * math.sin(a) * rr.uniform(0.86, 1.08)
        ps.append((x + u * math.cos(yaw) - v * math.sin(yaw), y + u * math.sin(yaw) + v * math.cos(yaw)))
    lift = rr.uniform(0.0, 0.05)
    pts = []
    for px, py in ps:
        gz = ground(px, py) if z is None else z
        pts.append((px, py, gz - 0.25))
        pts.append((x + (px - x) * 0.93, y + (py - y) * 0.93, gz + thick + lift))
    hull(rr.choice(mats), pts)


def spiral_r(t):
    """The walk round the circle: t 0 at the gate .. 1 at the dais (once round and a little more, against the sun)."""
    return 20.4 - 9.0 * smooth(t * 0.55 + 0.45 * t * t)


TURN = math.tau * 1.0


def walk_pt(t):
    a = FRONT + TURN * t
    r = 19.6 - 7.4 * t ** 1.15
    # the middle of its rounds slides from the ring's to the dais's
    k = smooth(t)
    return DAIS[0] * k * 0.8 + r * math.cos(a), DAIS[1] * k * 0.55 + r * math.sin(a), a


def paving():
    rr = random.Random(5)
    # the avenue: flags where it is level, broad steps where it climbs
    y = FOOT + 0.6
    k = 0
    while y < -20.5:
        x0 = way_x(y)
        slope = (ground(way_x(y + 1.5), y + 1.5) - ground(way_x(y - 1.5), y - 1.5)) / 3.0 if y < -36 else 0.0
        yaw = -math.atan2(way_x(y + 1) - way_x(y - 1), 2.0)
        if slope > 0.095:
            gz = ground(x0, y)
            c, s_ = math.cos(yaw), math.sin(yaw)
            pts = []
            for u, v in ((-2.7, -0.62), (-2.85, 0.55), (-1.0, -0.78), (1.1, -0.74), (2.75, -0.55), (2.8, 0.6), (0, 0.72)):
                u, v = u * rr.uniform(0.94, 1.05), v * rr.uniform(0.9, 1.1)
                px, py = x0 + u * c - v * s_, y + u * s_ + v * c
                pts += [(px, py, gz - 0.5), (x0 + (px - x0) * 0.97, y + (py - y) * 0.94, gz + 0.27)]
            hull(('plyta', 'plyta2', 'plyta3')[k % 3], pts)
            y += 1.95
        else:
            for u in ((-1.75, 0.0, 1.75) if k % 2 else (-0.95, 0.95)):
                flag(x0 + u + rr.uniform(-0.12, 0.12), y + rr.uniform(-0.2, 0.2), rr.uniform(0.78, 0.92), 100 + k * 5 + int(u * 2), rx=1.05, yaw=yaw)
            y += 1.72
        k += 1
    # the walk from the gate round the circle into the dais: two flags abreast, one with a spark of light now and then
    L, t, k = 0.0, 0.012, 0
    while t < 0.985:
        x, y_, a = walk_pt(t)
        x2, y2, _ = walk_pt(t + 0.004)
        d = Vector((x2 - x, y2 - y_, 0)).normalized()
        q = Vector((-d.y, d.x, 0))
        if math.hypot(x - DAIS[0], y_ - DAIS[1]) > 9.9:
            for o in (-0.98, 0.98):
                flag(x + q.x * o + rr.uniform(-0.1, 0.1), y_ + q.y * o + rr.uniform(-0.1, 0.1), rr.uniform(0.84, 0.98), 700 + k * 3 + int(o), yaw=math.atan2(d.y, d.x))
            if k % 5 == 2:
                gz = ground(x, y_)
                hull('runa', [(x + u * q.x + v * d.x, y_ + u * q.y + v * d.y, z) for u, v in ((0.34, 0), (0, 0.6), (-0.34, 0), (0, -0.6)) for z in (gz - 0.05, gz + 0.24)])
        t += 1.95 / (math.tau * math.hypot(x, y_) + 14)
        k += 1
    # stones along the walk's outer edge, sunk in the grass
    for k in range(34):
        t = 0.03 + 0.92 * k / 34
        x, y_, a = walk_pt(t)
        r = math.hypot(x, y_)
        o = 2.45 + rr.uniform(-0.1, 0.3)
        px, py = x + o * math.cos(a), y_ + o * math.sin(a)
        rock(rr.choice(('k_mid', 'k_dark', 'plyta2')), (px, py, ground(px, py) + 0.02), (rr.uniform(0.35, 0.6), rr.uniform(0.3, 0.5), rr.uniform(0.25, 0.42)), 1000 + k, 7, 0.2)


# ---------------------------------------------------------------- marks laid on what stands there
def tree_of(keys, start=None):
    """The meshes of these materials (from the vertices `start` says on) as one ray tree."""
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for m in keys:
        b = BM.get(m)
        if not b:
            continue
        b.verts.ensure_lookup_table()
        b.verts.index_update()
        s0 = (start or {}).get(m, 0)
        n = len(verts) - s0
        verts += [v.co.copy() for v in b.verts[s0:]]
        faces += [[n + v.index for v in f.verts] for f in b.faces if f.verts[0].index >= s0]
    return BVHTree.FromPolygons(verts, faces)


def count(keys):
    return {m: (len(BM[m].verts) if m in BM else 0) for m in keys}


def _arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def _spiral(turns, r0, n, ccw=1):
    return [((r0 * (0.12 + 0.88 * i / n)) * math.cos(ccw * turns * math.tau * i / n), 0.5 + (r0 * (0.12 + 0.88 * i / n)) * math.sin(ccw * turns * math.tau * i / n)) for i in range(n + 1)]


# invented marks (no letters, no religious signs, nothing like a radio's waves): lines in a unit cell, x -0.5..0.5, z 0..1
GLYPHS = [
    [_arc(0, 0.5, 0.42, 0, math.tau, 10), _arc(0, 0.5, 0.10, 0, math.tau, 5)],                                # a ring round a stone
    [[(-0.6 + i * 0.075, 0.5 + 0.2 * math.sin(i * math.tau * 1.5 / 16)) for i in range(17)]],                 # one long wave of the wind (two would be a zodiac sign)
    [[(-0.5, 0.12), (-0.16, 0.92), (0.05, 0.5), (0.2, 0.72), (0.5, 0.12), (-0.5, 0.12)]],                         # two hills
    [[(0, 1.0), (0.34, 0.5), (0, 0.0), (-0.34, 0.5), (0, 1.0)], [(0, 0.42), (0, 0.58)]],                      # a seed
    [[(0.24 * math.sin(i * 0.95), 1.0 - i * 0.1) for i in range(11)]],                                        # a brook
    [_spiral(2.0, 0.46, 18)],                                                                                 # a small spiral
    [[(0.0, 1.0), (0.2, 0.6), (0.29, 0.34), (0.2, 0.1), (0.0, 0.0), (-0.2, 0.1), (-0.29, 0.34), (-0.2, 0.6), (0.0, 1.0)]],  # a drop of rain
]


def stroke(tree_, M, line, cx, cz, scale, face, wide, lift=0.10):
    """A glowing line cut in the stone's face, laid on the rock itself. M: the stone's frame, face -1 the inner side."""
    out = (M.to_3x3() @ Vector((0, face, 0))).normalized()
    pts = []
    for (gx, gz), (hx, hz) in zip(line, line[1:]):
        n = max(1, round(math.hypot(hx - gx, hz - gz) * scale / 0.9))
        pts += [(gx + (hx - gx) * i / n, gz + (hz - gz) * i / n) for i in range(n)]
    pts.append(line[-1])
    P = []
    for gx, gz in pts:
        o = M @ Vector((cx + gx * scale, 0, cz + gz * scale))
        P.append(o)
    b = bm('runa')
    row = []
    for i, o in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)])
        if line[0] == line[-1] and i in (0, len(P) - 1):
            d = P[1] - P[-2]
        q = d.cross(out).normalized() * wide / 2
        pair = []
        for e in (-1, 1):
            hit = tree_.ray_cast(o + q * e + out * 6, -out, 9)
            pair.append(hit[0] + out * lift if hit[0] is not None else None)
        row.append(pair if None not in pair else None)
    for A, B in zip(row, row[1:]):
        if A and B and (A[0] - B[0]).length < 2.5:
            f = b.faces.new([b.verts.new(p) for p in (A[0], A[1], B[1], B[0])])
            f.normal_update()
            if f.normal.dot(out) < 0:
                f.normal_flip()


def glyph_column(tree_, M, cells, top, scale, face, wide=0.24, cx=0.0):
    for k, g in enumerate(cells):
        for line in GLYPHS[g]:
            stroke(tree_, M, line, cx, top - k * scale * 1.42, scale, face, wide)


def patch(tree_, c, n, ru, rv, m, seed, lift=0.05):
    """Lichen or moss in a ragged patch on the rock met against n."""
    rr = random.Random(seed)
    n = Vector(n).normalized()
    up = Vector((0, 0, 1)) if abs(n.z) < 0.8 else Vector((0, 1, 0))
    side = up.cross(n).normalized()
    rings = [[Vector(c)]]
    N = 8
    ks = [rr.uniform(0.65, 1.1) for _ in range(N)]
    for f_ in (0.55, 1.0):
        rings.append([Vector(c) + side * ru * f_ * ks[i] * math.cos(i * math.tau / N) + up * rv * f_ * ks[i] * math.sin(i * math.tau / N) for i in range(N)])
    hit = []
    for ring in rings:
        row = []
        for p in ring:
            h = tree_.ray_cast(p + n * 5, -n, 8.5)
            row.append(h[0] + n * lift if h[0] is not None and abs(h[1].dot(n)) > 0.8 else None)
        hit.append(row)
    b = bm(m)
    for i in range(N):
        k = (i + 1) % N
        for t in ((hit[0][0], hit[1][i], hit[1][k]), (hit[1][i], hit[2][i], hit[2][k]), (hit[1][i], hit[2][k], hit[1][k])):
            if None in t or max((t[0] - t[1]).length, (t[1] - t[2]).length) > 2.2 * max(ru, rv):
                continue
            f = b.faces.new([b.verts.new(p) for p in t])
            f.normal_update()
            if f.normal.dot(n) < 0:
                f.normal_flip()


# ---------------------------------------------------------------- standing stones
def stone_frame(x, y, yaw, tilt=0.0, side=0.0, sink=1.6):
    """x along the ring, y outward, z up, the origin at the foot."""
    return mtx((x, y, ground(x, y) - sink), (0, 0, yaw)) @ Euler((tilt, side, 0), 'XYZ').to_matrix().to_4x4()


def slab_pts(w, d, h, rr):
    """A weathered upright slab: broad shoulders over a waist, chipped edges, a slanting broken top."""
    pts = []
    bend = rr.uniform(-0.25, 0.25)
    for t in (0.0, 0.16, 0.45, 0.72, 0.88):
        z = h * t
        k = 1.06 - 0.10 * math.sin(t * 5.0) - 0.20 * t
        sx, sy = w / 2 * k * rr.uniform(0.95, 1.05), d / 2 * (k + 0.03)
        off = bend * math.sin(t * 2.2) * w * 0.3
        for px, py in ((1, 0.5), (0.7, 1), (-0.7, 1), (-1, 0.5), (-1, -0.5), (-0.7, -1), (0.7, -1), (1, -0.5)):
            j = rr.uniform(0.76, 1.0) if abs(py) < 1 else rr.uniform(0.98, 1.06)
            pts.append((px * sx * j + off, py * sy * j, max(0.0, z + (rr.uniform(-0.5, 0.5) if t else 0))))
    slope = rr.choice((-1, 1)) * rr.uniform(0.18, 0.34) * w
    off = bend * math.sin(2.2) * w * 0.3
    for px in (-0.8, -0.25, 0.3, 0.75):
        for py in (-0.6, 0.55):
            pts.append((px * w * 0.36 + off, py * d * 0.4, h - abs(px) ** 1.5 * h * 0.06 + px * slope + rr.uniform(-0.3, 0.2)))
    return pts


def menhir(x, y, yaw, w, d, h, mat, seed, tilt=0.0, side=0.0, sink=1.6, green=1.0):
    """One stone with its moss (on its own upward facets and at its foot) and lichen; returns its frame and its ray tree."""
    rr = random.Random(seed)
    M = stone_frame(x, y, yaw, tilt, side, sink)
    n0 = count([mat])
    hull(mat, slab_pts(w, d, h, rr), M, moss=(rr.choice(('mech', 'mech', 'mech2')), 0.55, 0.09, seed, (0.2, 1.1 * green), 0.3))
    t_ = tree_of([mat], n0)
    R3 = M.to_3x3()
    for k in range(round(3 * green)):
        n = R3 @ Vector(rr.choice(((0, 1, 0), (0, -1, 0), (1, 0.15, 0), (-1, 0.15, 0))))
        patch(t_, M @ Vector((rr.uniform(-0.3, 0.3) * w * (abs(n.dot(R3 @ Vector((0, 1, 0)))) > 0.5), 0, h * rr.uniform(0.35, 0.85))), n, rr.uniform(0.3, 0.6), rr.uniform(0.3, 0.7), 'porost', seed * 7 + k)
    for k, v in enumerate(((0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0))):
        if rr.random() < 0.75 * green:
            patch(t_, M @ Vector((rr.uniform(-0.25, 0.25) * w * (k < 2), 0, sink + rr.uniform(0.15, 0.5))), R3 @ Vector(v), rr.uniform(1.3, 2.1) * (w / 4.6 if k < 2 else d / 3.4), rr.uniform(0.45, 1.0),
                  rr.choice(('mech', 'mech2')), seed * 11 + k, 0.07)
    for k in range(3):
        q = M @ Vector((rr.uniform(-0.65, 0.65) * w, rr.choice((-1, 1)) * (d * 0.5 + rr.uniform(0.2, 0.7)), sink))
        rock('k_dark', (q.x, q.y, ground(q.x, q.y) + 0.05), (rr.uniform(0.5, 0.95), rr.uniform(0.45, 0.8), 0.5), seed * 13 + k, 8, 0.2)
    return M, t_


STONES = []   # (name, angle, w, d, h, kind)


def stones():
    rr = random.Random(77)
    # ring positions, 0 = the gate: degrees from FRONT, w, d, h, kind, material, marks (a column) or 'spiral'
    spec = [
        (36, 4.8, 2.8, 15.0, 'up', 'k_mid', (0, 3, 1)),
        (72, 5.4, 3.0, 16.0, 'lean', 'k_light', 'spiral'),
        (106, 4.2, 2.6, 12.5, 'up', 'k_dark', (4, 0, 6)),
        (142, 5.0, 2.9, 17.5, 'up', 'k_mid', (1, 2, 5)),
        (180, 6.6, 3.4, 21.0, 'up', 'k_light', 'whisper'),     # the Whisper Stone, opposite the gate
        (218, 4.8, 2.8, 16.5, 'up', 'k_mid', (6, 3, 4)),
        (252, 4.6, 2.8, 7.0, 'stump', 'k_dark', None),
        (282, 5.0, 3.0, 14.0, 'fall', 'k_mid', (2, 0)),
        (322, 4.6, 2.7, 14.0, 'lean2', 'k_light', 'spiral'),
    ]
    for si, (deg, w, d, h, kind, mat, marks) in enumerate(spec):
        a = FRONT + math.radians(deg + rr.uniform(-2, 2))
        x, y = RING * math.cos(a), RING * math.sin(a)
        yaw = a - math.pi / 2 + rr.uniform(-0.1, 0.1)
        if kind == 'fall':
            # the stump it broke from and the stone lying outward in two pieces, bedded in the grass
            menhir(x, y, yaw, w, d, 4.6, mat, 300 + si, sink=1.4, green=1.2)
            for part, (off, L, roll) in enumerate(((3.2, 7.2, 0.06), (11.0, 5.4, -0.14))):
                px, py = (RING + off) * math.cos(a), (RING + off) * math.sin(a)
                e = (RING + off + L) * math.cos(a), (RING + off + L) * math.sin(a)
                dz = (ground(*e) if math.hypot(*e) < EDGE else 8.5) - ground(px, py)
                Mf = mtx((px, py, ground(px, py) + 0.45), (0, 0, yaw)) @ Euler((-math.pi / 2 + math.atan2(dz, L), roll, 0), 'XYZ').to_matrix().to_4x4()
                n0 = count([mat])
                hull(mat, slab_pts(w * (1 - part * 0.12), d, L, random.Random(330 + part)), Mf)
                tf = tree_of([mat], n0)
                for q in range(3):
                    patch(tf, Mf @ Vector((rr.uniform(-0.8, 0.8), 0, L * (0.2 + 0.3 * q))) + Vector((0, 0, 1)), (0, 0, 1), rr.uniform(0.8, 1.4), rr.uniform(0.7, 1.3), ('mech', 'mech2')[q % 2], 340 + part * 3 + q, 0.07)
            STONES.append(('fallen', a, w, d, h, kind))
            continue
        tilt = math.radians(-12) if kind == 'lean' else math.radians(4) if kind == 'lean2' else math.radians(rr.uniform(-2, 1))
        side = math.radians({'lean': 4, 'lean2': -10}.get(kind, rr.uniform(-2, 2)))
        M, t_ = menhir(x, y, yaw, w, d, h + 1.6, mat, 300 + si, tilt, side)
        hh = h + 1.6
        if kind == 'stump':
            for k in range(4):
                q = M @ Vector((rr.uniform(-3, 3), rr.uniform(2.2, 4.8), 0))
                rock(mat, (q.x, q.y, ground(q.x, q.y) + 0.25), (rr.uniform(0.9, 1.6), rr.uniform(0.8, 1.3), 0.85), 1500 + k, 9, 0.3, moss=('mech', 0.7, 0.09, 1510 + k, (0.1, 0.4)))
        if marks == 'spiral':
            for face in (-1, 1):
                stroke(t_, M, [(px, pz) for px, pz in _spiral(2.5, 1.0, 34, face)], 0.0, hh * 0.56, 1.75, face, 0.3)
        elif marks == 'whisper':
            # the great spiral towards the altar, the marks under it; a spiral on its back for who comes from behind
            stroke(t_, M, _spiral(3.0, 1.0, 44), 0.0, hh * 0.62, 2.45, -1, 0.36)
            glyph_column(t_, M, (1, 4), hh * 0.44, 2.1, -1, 0.3)
            stroke(t_, M, _spiral(2.5, 1.0, 34, -1), 0.0, hh * 0.58, 2.0, 1, 0.32)
            q = M @ Vector((0, -5.5, hh * 0.62))
            BLUE.append((tuple(q), 90, 16))
        elif marks:
            for face in (-1, 1):
                glyph_column(t_, M, marks, hh * 0.68, 1.9, face, 0.27)
        STONES.append(('stone%d' % si, a, w, d, h, kind))
    # ---- the gate: two uprights and the capstone, facing the path
    hgt, ups = 16.0, []
    for s in (-1, 1):
        a = FRONT + s * math.asin(5.2 / RING)
        x, y = RING * math.cos(a), RING * math.sin(a)
        M, t_ = menhir(x, y, 0.0 + s * 0.06, 4.6, 3.4, hgt + 1.6, 'k_mid' if s < 0 else 'k_light', 350 + s, 0, math.radians(1.2) * s, green=0.9)
        for face in (-1, 1):
            glyph_column(t_, M, (0, 1, 4) if s < 0 else (5, 2, 6), (hgt + 1.6) * 0.66, 1.75, face, 0.26)
        ups.append(M @ Vector((0, 0, hgt + 1.6)))
        STONES.append(('gate%d' % s, a, 4.6, 3.4, hgt, 'gate'))
    mid = (ups[0] + ups[1]) / 2
    L = 19.0
    Mc = mtx((mid.x + 0.2, mid.y, mid.z - 1.5), (0.0, math.radians(1.6), 0.0))
    pts = []
    for u, k in ((-1, 0.8), (-0.86, 1.0), (-0.3, 1.04), (0.25, 0.98), (0.84, 1.0), (1, 0.78)):
        for sy in (-1, 1):
            pts.append((u * L / 2 + rr.uniform(-0.2, 0.2), sy * 1.95 * k, 0.0 + 0.35 * (1 - k)))
            pts.append((u * L / 2 + rr.uniform(-0.2, 0.2), sy * 1.8 * k, 3.5 * k + rr.uniform(-0.25, 0.25)))
    n0 = count(['k_mid'])
    hull('k_mid', pts, Mc)
    t_ = tree_of(['k_mid'], n0)
    for k in range(9):
        c = Mc @ Vector((-8.2 + 2.05 * k + rr.uniform(-0.6, 0.6), rr.uniform(-0.9, 0.9), 3.0))
        patch(t_, c, (0, rr.uniform(-0.2, 0.2), 1), rr.uniform(1.0, 1.9), rr.uniform(0.8, 1.5), ('mech', 'mech2', 'mech')[k % 3], 3600 + k, 0.08 + 0.02 * (k % 3))
    for face in (-1, 1):
        stroke(t_, Mc, _spiral(2.5, 1.0, 34, -face), 0.0, 1.2, 1.3, face, 0.27)
        for u in (-5.2, 5.2):
            for line in GLYPHS[1]:
                stroke(t_, Mc, line, u, 0.75, 1.9, face, 0.24)
    BLUE.append(((mid.x, mid.y - 4.5, mid.z - 2.5), 50, 14))


# ---------------------------------------------------------------- the dais, the altar, the hawthorn
def lantern(c, size=1.0, light=True, energy=200):
    x, y, z = c
    s = size
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    if light:
        LIGHTS.append(((x, y, z), energy * s * s, 18))


def candle(x, y, z, h=0.7):
    cyl('wosk', (x, y, z - 0.05), 0.17, h + 0.05, 6)
    cyl('ogien', (x, y, z + h), 0.09, 0.32, 4, 0.0)


def wreath(c, r, rr, seed):
    x, y, z = c
    for k in range(11):
        a = math.tau * k / 11
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        rock('glog', (px, py, z + 0.12), (0.4, 0.4, 0.28), seed + k, 6)
        if k % 2 == 0:
            rock(rr.choice(('kwiat_b', 'kwiat_z', 'kwiat_r', 'kwiat_f')), (px, py, z + 0.38), (0.22, 0.22, 0.17), seed + 20 + k, 5)


TIER = (8.72, 9.42, 10.12)      # the tops: the hilltop before it, the lower step, the dais


def dais():
    """Two worn rings of fitted stones, a paved floor."""
    rr = random.Random(12)
    cx, cy = DAIS
    for k, (r0, r1, z, n) in enumerate(((6.9, 9.3, TIER[1], 17), (3.4, 7.3, TIER[2], 13))):
        off = rr.uniform(0, 1)
        for i in range(n):
            a0, a1 = math.tau * (i + off + 0.035) / n, math.tau * (i + 1 + off - 0.035) / n
            dz = rr.uniform(-0.07, 0.05)
            o = rr.uniform(-0.15, 0.2)
            pts = []
            for a in (a0, (a0 + a1) / 2, a1):
                pts += [(cx + (r1 + o) * math.cos(a), cy + (r1 + o) * math.sin(a), z - 1.5), (cx + (r1 + o) * math.cos(a), cy + (r1 + o) * math.sin(a), z - 0.12 + dz),
                        (cx + (r1 + o - 0.14) * math.cos(a), cy + (r1 + o - 0.14) * math.sin(a), z + dz), (cx + r0 * math.cos(a), cy + r0 * math.sin(a), z + dz),
                        (cx + r0 * math.cos(a), cy + r0 * math.sin(a), z - 1.5)]
            hull(rr.choice(('plyta', 'plyta2', 'plyta3')), pts, moss=('mech2', 0.95, 0.05, 1200 + i, (0.05, 0.3)) if rr.random() < 0.14 else None)
        solid_cyl(cx, cy, r1, z - 1.5, z)
    # its heart, dark earth round the tree's foot
    hull('ziemia', [(cx + 3.7 * math.cos(a), cy + 3.7 * math.sin(a), z) for a in [i * math.tau / 12 for i in range(12)] for z in (TIER[2] - 1.0, TIER[2] - 0.12)])


def altar():
    """The great slab on three boulders at the dais's near side: 11 x 5.6, its top 2.5 over the floor."""
    rr = random.Random(41)
    x, y, z = DAIS[0], DAIS[1] - 5.0, TIER[2]
    for k, (u, s) in enumerate(((-3.6, 1.5), (0.4, 1.25), (3.7, 1.55))):
        rock('k_dark', (x + u, y + 0.1 * k, z + 0.65), (s, 1.9, 1.35), 2200 + k, 12, 0.6)
    top = z + 1.55
    pts = []
    for u, v in ((-5.4, -1.6), (-4.9, -2.6), (-1.6, -2.9), (2.2, -2.75), (5.0, -2.5), (5.6, -1.0), (5.3, 1.9), (4.2, 2.6), (0, 2.8), (-4.4, 2.5), (-5.6, 1.2)):
        u, v = u * rr.uniform(0.97, 1.03), v * rr.uniform(0.96, 1.04)
        pts += [(u * 0.93, v * 0.9, 0.0), (u, v, 0.35), (u * 0.985, v * 0.97, 1.1), (u * 0.94, v * 0.93, 1.25)]
    M = mtx((x, y, top), (0.0, math.radians(1.2), 0.03))
    n0 = count(['k_light'])
    hull('k_light', pts, M)
    solid_box(x, y, 5.4, 2.6, z - 0.3, top + 1.2)
    # the marks along its front, a spiral cut in its top
    t_ = tree_of(['k_light'], n0)
    out = Vector((0, 0, 1))
    b = bm('runa')
    P = [(-2.7 + 1.55 * px, 1.55 * (pz - 0.5)) for px, pz in _spiral(2.6, 1.0, 34)]
    rows = []
    for i, (u, v) in enumerate(P):
        d = Vector((P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0], P[min(i + 1, len(P) - 1)][1] - P[max(i - 1, 0)][1], 0)).normalized()
        q = Vector((-d.y, d.x, 0)) * 0.13
        c = Vector((x + u, y + v, 0))
        rows.append([t_.ray_cast(c + q * e + out * 30, -out, 40)[0] + out * 0.06 for e in (-1, 1)])
    for A, B in zip(rows, rows[1:]):
        f = b.faces.new([b.verts.new(p) for p in (A[0], A[1], B[1], B[0])])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    st = top + 1.25
    # the offerings: a wreath, a bowl of grain, candles, a lantern
    wreath((x + 1.2, y - 0.7, st - 0.03), 1.05, rr, 2000)
    lantern((x + 4.0, y + 0.8, st + 0.68), 1.0, True, 320)
    for u, v, h in ((3.2, -1.5, 0.95), (3.8, -1.2, 0.6), (-4.6, 0.9, 0.8), (-4.2, 1.4, 0.5), (0.4, 1.5, 0.7)):
        candle(x + u, y + v, st - 0.06, h)
    LIGHTS.append(((x - 4.4, y - 0.5, st + 1.6), 40, 8))
    cyl('kora', (x + 2.6, y + 1.2, st - 0.05), 0.6, 0.5, 8, 0.85)
    rock('kwiat_z', (x + 2.6, y + 1.2, st + 0.42), (0.7, 0.7, 0.16), 2300, 8)
    # laid at its foot: wreaths and a lantern on the step
    wreath((x - 3.0, y - 2.8, TIER[1] + 0.02), 0.62, rr, 2050)
    lantern((x - 5.9, y - 1.3, TIER[1] + 0.68), 1.0, True, 220)
    for u, v, h in ((3.8, -2.6, 0.8), (4.3, -2.4, 0.5), (4.1, -2.8, 0.65)):
        candle(x + u, y + v, TIER[1], h)


def tube(m, pts, rs, n=8, seed=0, lob=0.12):
    """A gnarled limb: one skin of rings along the points."""
    rr = random.Random(seed)
    P = [Vector(p) for p in pts]
    k_ = [rr.uniform(1 - lob, 1 + lob) for _ in range(n)]
    b = bmesh.new()
    rows = []
    X = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        X = (Vector((1, 0, 0)) if X is None else X)
        X = (X - d * X.dot(d)).normalized()
        Y = d.cross(X)
        rows.append([b.verts.new(p + (X * math.cos(j * math.tau / n + i * 0.12) + Y * math.sin(j * math.tau / n + i * 0.12)) * rs[i] * k_[j]) for j in range(n)])
    for A, B in zip(rows, rows[1:]):
        for j in range(n):
            b.faces.new((A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]))
    b.faces.new(rows[-1])
    merge(b, m)


def hawthorn():
    """The ancient hawthorn: two trunks grown round a split rune stone, a broad wind-swept crown in blossom, 33 over the
    dais (after grow); its boughs start 8 over the floor, over every head and camera in the circle."""
    rr = random.Random(9)
    x, y, z = DAIS[0] + 0.2, DAIS[1] + 1.6, TIER[2]
    # the stone it swallowed, its face to the altar
    M, t_ = None, None
    n0 = count(['k_mid'])
    Ms = mtx((x, y - 0.4, z - 0.8), (math.radians(5), math.radians(-3), 0.05))
    hull('k_mid', slab_pts(3.2, 1.9, 9.6, random.Random(5)), Ms, moss=('mech', 0.5, 0.12, 91, (0.3, 1.0)))
    t_ = tree_of(['k_mid'], n0)
    stroke(t_, Ms, _spiral(2.5, 1.0, 32), 0.0, 5.9, 1.25, -1, 0.28)
    for line in GLYPHS[2]:
        stroke(t_, Ms, line, 0.0, 2.5, 1.9, -1, 0.26)
    BLUE.append(((x, y - 4.0, z + 5.5), 60, 12))
    # the trunks, twisting to both sides of it and closing over it
    L_ = [(x - 2.5, y + 0.6, z - 0.6), (x - 2.3, y + 0.5, z + 2.0), (x - 2.6, y + 0.4, z + 5.0), (x - 1.5, y + 0.3, z + 8.4), (x - 1.9, y + 0.4, z + 11.6), (x - 3.4, y + 0.2, z + 14.6)]
    R_ = [(x + 2.7, y + 0.8, z - 0.6), (x + 2.4, y + 0.7, z + 2.2), (x + 2.9, y + 0.6, z + 5.2), (x + 1.4, y + 0.5, z + 8.6), (x + 1.6, y + 0.6, z + 12.0), (x + 3.6, y + 0.6, z + 15.4)]
    tube('kora', L_, (2.0, 1.45, 1.25, 1.3, 1.05, 0.8), 8, 1)
    tube('kora', R_, (2.2, 1.6, 1.35, 1.4, 1.15, 0.85), 8, 2)
    tube('kora', [(x + 0.2, y + 2.0, z - 0.6), (x + 0.1, y + 1.9, z + 4.0), (x - 0.1, y + 1.2, z + 8.8), (x + 0.2, y + 1.2, z + 13.0), (x + 0.0, y + 0.8, z + 17.0)], (1.7, 1.3, 1.3, 1.0, 0.7), 8, 3)
    solid_cyl(x, y + 0.6, 3.6, z - 0.5, z + 14)
    # roots over the dais and down its steps
    for k, (a, l) in enumerate(((0.1, 7.6), (0.75, 6.6), (1.5, 6.2), (2.2, 7.0), (3.05, 8.0), (3.75, 6.6), (5.75, 7.0))):
        d = Vector((math.cos(a), math.sin(a), 0))
        s_ = Vector((-d.y, d.x, 0))
        pts = []
        for t in (0.0, 0.22, 0.45, 0.7, 1.0):
            p = Vector((x, y + 0.6, 0)) + d * (2.0 + l * t) + s_ * 0.9 * math.sin(t * 5 + k)
            dd = math.hypot(p.x - DAIS[0], p.y - DAIS[1])
            floor = TIER[2] if dd < 7.2 else TIER[1] if dd < 9.2 else ground(p.x, p.y)
            pts.append((p.x, p.y, floor + (1.7, 0.45, 0.28, 0.15, -0.25)[len(pts)]))
        tube('kora', pts, (1.05, 0.72, 0.52, 0.36, 0.12), 6, 20 + k)
    # boughs and the crown, drawn out to one side by the wind
    ends = []
    for k, (src, a, l, up) in enumerate(((L_[5], 3.3, 7.0, 2.6), (L_[4], 2.4, 7.5, 1.8), (L_[4], 4.3, 6.2, 2.4), (L_[5], 1.9, 5.0, 5.0), (R_[5], -0.2, 7.8, 2.2), (R_[4], -1.1, 6.6, 1.6),
                                         (R_[5], 0.8, 6.6, 3.4), (R_[4], 1.6, 7.2, 1.8), ((x, y + 0.8, z + 17.0), 0.4, 4.0, 4.6), ((x, y + 0.8, z + 17.0), 3.6, 4.2, 4.2))):
        s0 = Vector(src)
        d = Vector((math.cos(a), math.sin(a) * 0.86, 0))
        q = Vector((-d.y, d.x, 0))
        m1 = s0 + d * l * 0.4 + q * 0.9 + Vector((0, 0, up * 0.2))
        m2 = s0 + d * l * 0.75 - q * 0.5 + Vector((0, 0, up * 0.75))
        e = s0 + d * l + Vector((0.8, 0, up))
        tube('kora', [s0 - Vector((0, 0, 0.4)), m1, m2, e], (0.72, 0.5, 0.36, 0.16), 6, 40 + k)
        ends += [(m2, 0.72, k), (e, 1.0, k + 20)]
    n0 = count(['glog', 'glog2'])
    for i, (e, s, k) in enumerate(ends):
        r = rr.uniform(3.0, 3.8) * (s if s < 1 else 1.0)
        rock(('glog', 'glog2')[k % 2], (e.x + 0.3, e.y, e.z + 0.9 * s), (r * 1.12, r, r * 0.74), 3100 + k, 18)
    for k, (u, v, w, r) in enumerate(((0.4, 0.4, 20.2, 5.0), (-4.2, 0.8, 18.6, 4.4), (4.8, 0.8, 18.8, 4.6), (0.6, -3.6, 18.4, 3.9), (0.2, 4.6, 18.6, 4.1), (-6.8, -1.6, 17.0, 3.5),
                                      (7.6, -1.8, 17.2, 3.6), (-3.6, -3.8, 17.2, 3.3), (4.4, -4.0, 17.0, 3.4), (5.2, 4.6, 17.0, 3.6), (-4.8, 4.8, 17.0, 3.5), (2.2, 1.0, 22.6, 3.4))):
        rock(('glog2', 'glog', 'glog')[k % 3], (x + u, y + v, z + w), (r * 1.18, r, r * 0.72), 3200 + k, 20)
    # the blossom: clusters sitting on the leaves all over the crown, thickest on its sun side
    t_ = tree_of(['glog', 'glog2'], n0)
    c0 = Vector((x + 0.4, y, z + 16.4))
    n = 0
    while n < 250:
        a, up_ = rr.uniform(0, math.tau), rr.uniform(-0.25, 1.0)
        d = Vector((math.cos(a) * math.sqrt(1 - up_ * up_), math.sin(a) * math.sqrt(1 - up_ * up_), up_))
        o = c0 + Vector((rr.uniform(-5, 5), rr.uniform(-3, 3), rr.uniform(-1, 2)))
        hit = t_.ray_cast(o + d * 24, -d, 30)
        if hit[0] is None:
            continue
        r = rr.uniform(0.45, 1.05)
        rock('kwiat_r' if n % 6 == 0 else 'kwiat_b', tuple(hit[0] - d * 0.05), (r * 1.1, r, r * 0.7), 3700 + n, 7)
        n += 1
    # blossom fallen on the dais and the grass
    for k in range(46):
        a, d = rr.uniform(0, math.tau), rr.uniform(3.6, 13.5)
        px, py = DAIS[0] + d * math.cos(a), DAIS[1] + d * math.sin(a)
        gz = TIER[2] if d < 7.0 else TIER[1] if 7.6 < d < 9.0 else ground(px, py) if d > 9.7 else None
        if gz is None or (abs(px - DAIS[0]) < 6 and -8.2 < py - DAIS[1] < -2):
            continue
        s = rr.uniform(0.16, 0.3)
        b = bm('kwiat_b' if k % 3 else 'kwiat_r')
        f = b.faces.new([b.verts.new((px + s * math.cos(q + a), py + s * math.sin(q + a), gz + 0.07)) for q in (0, 1.3, 2.6, 3.9, 5.1)])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    # ribbons tied on the low boughs, a knot round the wood
    t_ = tree_of(['kora'])
    cols = ('wstazka_c', 'wstazka_n', 'wstazka_z')
    n = 0
    for i, (e, s, k) in enumerate(ends):
        if s == 1.0 or n >= 8:
            continue
        for o in (-0.5, 0.45):
            p = e + Vector((o, 0.2 * o, 6))
            hit = t_.ray_cast(e + Vector((o * 0.3, 0, -5)), Vector((0, 0, 1)), 8)[0]
            if hit is None or n >= 14:
                continue
            col = cols[n % 3]
            Lr = rr.uniform(1.8, 3.0)
            a = rr.uniform(0, 3)
            c, s_ = math.cos(a) * 0.19, math.sin(a) * 0.19
            rock(col, tuple(hit), (0.34, 0.34, 0.3), 3500 + n, 7)
            p0, p1, p2 = hit + Vector((0, 0, 0.1)), hit + Vector((0.12, 0.1, -Lr * 0.55)), hit + Vector((-0.1, 0.22, -Lr))
            hull(col, [p0 + Vector((c, s_, 0)), p0 - Vector((c, s_, 0)), p1 + Vector((c, s_, 0)), p1 - Vector((c, s_, 0)), p1 + Vector((s_, -c, 0)) * 0.25, p0 + Vector((s_, -c, 0)) * 0.25])
            hull(col, [p1 + Vector((c, s_, 0)), p1 - Vector((c, s_, 0)), p2 + Vector((c, s_, 0.25)), p2 - Vector((c, s_, 0)), p1 + Vector((s_, -c, 0)) * 0.25, p2 + Vector((s_, -c, 0.1)) * 0.25])
            n += 1


def grow(had):
    """Draws the hawthorn up over the gate, so that its crown stands on the hill's skyline from the road: from the top of
    the rune stone up the wood, leaves, blossom and ribbons go up together."""
    x, y, z0 = DAIS[0] + 0.2, DAIS[1] + 1.6, TIER[2]
    for m, b in BM.items():
        old = had.get(m, ())
        for v in b.verts:
            h = v.co.z - z0
            if v in old or h <= 9.0:
                continue
            k = 1 + 0.24 * smooth((h - 9) / 8)
            v.co = Vector((x + (v.co.x - x) * k, y + (v.co.y - y) * k, v.co.z + 0.5 * (h - 9)))


# ---------------------------------------------------------------- the avenue's stones and lanterns
def lamp_stone(x, y, seed, h=2.7, size=0.85):
    """A lantern standing on a short hewn stone."""
    rr = random.Random(seed)
    z = ground(x, y)
    M = mtx((x, y, z - 0.6), (rr.uniform(-0.03, 0.03), rr.uniform(-0.03, 0.03), rr.uniform(-0.4, 0.4)))
    pts = []
    for t, k in ((0, 1.15), (0.3, 1.0), (0.9, 0.86), (1.0, 0.74)):
        for i in range(7):
            a = i * math.tau / 7
            pts.append((0.92 * k * math.cos(a) * rr.uniform(0.94, 1.05), 0.8 * k * math.sin(a) * rr.uniform(0.94, 1.05), (h + 0.6) * t))
    hull('k_dark', pts, M, moss=None)
    for k in range(3):
        a = rr.uniform(0, math.tau)
        rock('k_mid', (x + 1.0 * math.cos(a), y + 1.0 * math.sin(a), z + 0.05), (0.5, 0.42, 0.35), seed * 3 + k, 7, 0.2)
    lantern((x, y, z + h + 0.68 * size), size, True, 280)
    solid_cyl(x, y, 1.0, z - 0.5, z + h + 1.5 * size)


def avenue():
    rr = random.Random(8)
    # the way's own two gate stones by the road, then pairs up the ridge, each looking down the way with one mark
    for k, (y, hl, hr, gl, gr) in enumerate(((-102.0, 9.5, 8.2, 'spiral', 'spiral'), (-86.0, 6.6, 7.2, 3, 1), (-71.0, 7.4, 6.2, 4, 0), (-57.0, 6.4, 7.6, 2, 6), (-44.5, 7.8, 6.8, 5, 3))):
        for s, h, g in ((-1, hl, gl), (1, hr, gr)):
            if k == 2 and s > 0:
                continue        # this one fell and lies in the grass
            o = 6.6 if k == 0 else 5.4
            x = way_x(y) + s * o
            w, d = h * 0.36 + 0.4, h * 0.2 + 0.5
            M, t_ = menhir(x, y + rr.uniform(-0.6, 0.6), -s * 0.22 + rr.uniform(-0.08, 0.08), w, d, h + 1.2, ('k_mid', 'k_light', 'k_dark')[(k + (s > 0)) % 3], 400 + k * 2 + (s > 0),
                           math.radians(rr.uniform(-3, 3)), math.radians(rr.uniform(-4, 4)), 1.2, 0.8)
            hh = h + 1.2
            for face in (-1, 1):
                if g == 'spiral':
                    stroke(t_, M, _spiral(2.5, 1.0, 30, s * face), 0.0, hh * 0.58, 1.15, face, 0.24)
                else:
                    for line in GLYPHS[g]:
                        stroke(t_, M, line, 0.0, hh * 0.54, 1.5, face, 0.22)
    # the fallen one
    y = -71.5
    x = way_x(y) + 5.6
    Mf = mtx((x, y - 2.6, ground(x, y) + 0.35), (0, 0, 0.35)) @ Euler((-math.pi / 2, 0.1, 0), 'XYZ').to_matrix().to_4x4()
    hull('k_mid', slab_pts(2.6, 1.7, 6.4, random.Random(71)), Mf)
    for k, (y, s) in enumerate(((-105.0, -1), (-94.0, 1), (-78.5, -1), (-64.0, 1), (-50.5, -1), (-31.5, 1), (-31.5, -1))):
        o = 4.6 if y < -34 else 5.6
        lamp_stone(way_x(y) + s * o, y, 500 + k)
    # kerb stones between them
    y = FOOT + 1.0
    k = 0
    while y < -34:
        for s in (-1, 1):
            if rr.random() < 0.62:
                x = way_x(y) + s * (3.45 + rr.uniform(-0.15, 0.35)) * (1.0 + 0.7 * smooth((FOOT + 9 - y) / 9))
                r = rr.uniform(0.35, 0.72)
                rock(rr.choice(('k_mid', 'k_dark', 'plyta2')), (x, y + rr.uniform(-0.6, 0.6), ground(x, y) + 0.02), (r * 1.3, r, r * 0.75), 1600 + k, 8, 0.25,
                     moss=('mech', 0.7, 0.06, 1700 + k, (0.05, 0.25)) if rr.random() < 0.25 else None)
            k += 1
        y += 1.9


# ---------------------------------------------------------------- grass tufts and wildflowers
def blade(b, p, t, u, w):
    for q in ((p - u, p + u, t), (p + u, p - w, t), (p - w, p - u, t)):
        b.faces.new([b.verts.new(v) for v in q])


def tuft(x, y, rr, s=1.0, n=5):
    z = ground(x, y) - 0.12
    for k in range(n):
        a = rr.uniform(0, math.tau)
        h = rr.uniform(1.1, 2.3) * s
        d = Vector((math.cos(a), math.sin(a), 0))
        p = Vector((x, y, z)) + d * 0.18
        blade(bm('zdzblo' if k % 2 else 'zdzblo2'), p, p + d * rr.uniform(0.25, 0.7) * s + Vector((0, 0, h)), Vector((-d.y, d.x, 0)) * 0.15 * s, d * 0.1)


def flower(x, y, rr, col=None):
    z = ground(x, y)
    h = rr.uniform(0.5, 1.2)
    col = col or rr.choice(('kwiat_b', 'kwiat_z', 'kwiat_f', 'kwiat_z', 'kwiat_b', 'kwiat_r'))
    blade(bm('zdzblo2'), Vector((x, y, z - 0.1)), Vector((x, y, z + h)), Vector((0.06, 0, 0)), Vector((0, 0.06, 0)))
    s = rr.uniform(0.2, 0.32)
    hull(col, [(x - s, y, z + h), (x + s, y, z + h), (x, y - s, z + h), (x, y + s, z + h), (x, y, z + h + s * 0.7)])


def off_the_walk(x, y):
    if math.hypot(x - DAIS[0], y - DAIS[1]) < 10.4:
        return False
    if y < -19 and abs(x - way_x(y)) < 3.3:
        return False
    return all(math.hypot(x - p[0], y - p[1]) > 2.4 for p in WALK)


WALK = [walk_pt(i / 90) for i in range(91)]


def meadow():
    rr, rb = random.Random(21), random.Random(22)
    for name, a, w, d, h, kind in STONES:
        for k in range(6):
            rad, ang = RING + rr.choice((-1, 1)) * rr.uniform(1.7, 2.9), a + rr.uniform(-0.13, 0.13)
            p = rad * math.cos(ang), rad * math.sin(ang)
            if off_the_walk(*p):
                (tuft if k % 3 else flower)(*p, rr)
    n = 0
    for _ in range(2000):
        if n >= 95:
            break
        r, a = 33.5 * math.sqrt(rr.uniform(0.02, 1)), rr.uniform(0, math.tau)
        x, y = r * math.cos(a), r * math.sin(a)
        if not off_the_walk(x, y) or abs(r - RING) < 2.6:
            continue
        # the bank flowers most
        if r < 25 and rr.random() < 0.55:
            continue
        if n % 5 < 2:
            # the plaza stays low: its tufts grow on the bank, out of the altar's view
            while r < 25.8 or not off_the_walk(x, y) or (y < 0 and abs(x) < 8):
                r, a = rb.uniform(25.8, 32.5), rb.uniform(0, math.tau)
                x, y = r * math.cos(a), r * math.sin(a)
            tuft(x, y, rr)
        else:
            flower(x, y, rr)
        n += 1
    # drifts of flowers along the avenue
    for k in range(120):
        y = rr.uniform(FOOT + 2, -35)
        x = way_x(y) + rr.choice((-1, 1)) * rr.uniform(3.9, 6.9)
        if k % 3 == 0:
            tuft(x, y, rr, rr.uniform(0.7, 1.1), 4)
        else:
            flower(x, y, rr, ('kwiat_z', 'kwiat_b', 'kwiat_f')[int((y + 200) / 9) % 3])
    # candles pilgrims left before three stones
    for name, a, w, d, h, kind in STONES:
        if name in ('stone4', 'stone0', 'stone5', 'stone1'):
            x, y = (RING - 2.6) * math.cos(a), (RING - 2.6) * math.sin(a)
            for k in range(3):
                px, py = x + (k - 1) * 0.55, y + 0.3 * (k % 2)
                candle(px, py, ground(px, py), rr.uniform(0.45, 0.95))
            LIGHTS.append(((x, y, ground(x, y) + 1.2), 20, 7))


def build_scene():
    hill()
    paving()
    stones()
    dais()
    altar()
    had = {m: set(b.verts) for m, b in BM.items()}
    hawthorn()
    grow(had)
    avenue()
    meadow()


# ---------------------------------------------------------------- render-only context
CTXBM = {}
FIGS = [(way_x(-80.0), -80.0), (0.2, -37.5), (-3.8, -7.0)]


def context_scene():
    """The ridge and its meadows round the model, the merchant road at its foot, figures of a player (5 studs in the game)."""
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)

    def far(x, y):
        r = math.hypot(x, y)
        if abs(x) <= 20 and y > -116 and y < 0:
            z = natural(x, y)
        else:
            z = natural(max(-20, min(20, x)), max(-115, min(-29, y)))
        if r < 52 and not (abs(x) <= 20 and y < 0):
            z = 8.6 + (z - 8.6) * smooth((r - 34) / 18)
        d = max(0.0, abs(x) - 20, y - 30)
        return z * (1 - smooth(d / 60)) + 1.0 * smooth(d / 60)

    def under(x, y):
        """The meadow as the game lays it: a little under the model, up to its rim outside it."""
        r = math.hypot(x, y)
        if r < EDGE - 2.5:
            return ground(x, y) - 1.2
        if abs(x - way_x(y)) < 5 and FOOT + 2 < y < -30:
            return ground(x, y) - 1.2
        t = smooth((r - 36) / 8)
        return 8.62 * (1 - t) + far(x, y) * t

    xs, ys = ([v * 2.5 - 150 for v in range(121)], [v * 2.5 - 190 for v in range(129)])
    b = bm('c_grass')
    g = {(x, y): b.verts.new((x, y, under(x, y))) for x in xs for y in ys}
    for x in xs[:-1]:
        for y in ys[:-1]:
            b.faces.new((g[x, y], g[x + 2.5, y], g[x + 2.5, y + 2.5], g[x, y + 2.5]))
    boxr('c_grass2', -3000, 3000, -3000, 3000, -1.0, 0.5)
    b = bm('c_road')
    R_ = [(x, -119 + 0.1 * x) for x in range(-150, 151, 6)]
    row = [[b.verts.new((x, y + o, max(far(x, y + o), 0.6) + 0.25)) for o in (-5, 0, 5)] for x, y in R_]
    for A, B in zip(row, row[1:]):
        for i in (0, 1):
            b.faces.new((A[i], B[i], B[i + 1], A[i + 1]))
    placed = 0
    while placed < 60:
        x, y = rr.uniform(-230, 230), rr.uniform(-240, 260)
        if math.hypot(x, y) < 62 or abs(y + 119 - 0.1 * x) < 14 or (abs(x) < 60 and y < -20):
            continue
        z = far(x, y) if abs(x) < 145 and -185 < y < 125 else 0.5
        s = rr.uniform(0.8, 1.4)
        cyl('c_trunk', (x, y, z - 0.6), 0.8 * s, 6.5 * s, 6, 0.5 * s)
        for j in range(4):
            rock('c_oak' if j % 2 else 'c_oak2', (x + rr.uniform(-2.5, 2.5) * s, y + rr.uniform(-2.5, 2.5) * s, z + (7 + rr.uniform(0, 3)) * s), (4.5 * s, 4.5 * s, 3.6 * s), 3000 + placed * 7 + j, 10)
        placed += 1
    for k in range(14):
        rock('c_hill', (-620 + k * 95 + rr.uniform(-20, 20), 260 + rr.uniform(-50, 60), -8), (rr.uniform(70, 120), 70, rr.uniform(24, 46)), 7000 + k, 10, 0.1)
    for k in range(13):
        x, y = -1000 + k * 160 + rr.uniform(-60, 60), 1150 + rr.uniform(-80, 220)
        h = rr.choice((0.6, 0.75, 0.9, 1.05)) * rr.uniform(150, 200)
        w = h * rr.uniform(0.75, 1.0)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -1), w, h, 6, 0.0, (0, 0, k * 0.4))
        cyl('c_snow', (x, y, h * 0.7 - 1), w * 0.3 * 1.03, h * 0.3 + 0.5, 6, 0.0, (0, 0, k * 0.4))
    for fx, fy in FIGS:
        z = ground(fx, fy)
        k = 1 / 1.5
        for x0, x1, z0, z1 in ((-0.55, -0.05, 0, 2.2), (0.05, 0.55, 0, 2.2), (-0.65, 0.65, 2.2, 4.0), (-1.0, -0.68, 2.0, 3.9), (0.68, 1.0, 2.0, 3.9), (-0.4, 0.4, 4.05, 5.0)):
            boxr('c_man', fx + x0 * k, fx + x1 * k, fy - 0.3 * k, fy + 0.3 * k, z + z0 * k, z + z1 * k)
    BM = keep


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
    if name == 'metal':
        p.inputs['Metallic'].default_value = 0.6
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
    stops = [(0.0, '#C98A6A'), (0.05, '#9C8AA0'), (0.16, '#4E5B86'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


SHOTS = [
    ((1.5, -123.0, 12.5), (-1.0, -30.0, 16.5), 31),       # (1) from the road at the avenue's foot
    ((0.6, -24.5, 14.6), (-0.6, 9.0, 24.5), 17),         # (2) the altar and the hawthorn
    ((-29.0, -27.5, 17.0), (3.0, 1.0, 21.0), 18),       # (3) the Elite's place, by the leaning stone
    ((34.0, -92.0, 62.0), (-2.0, -20.0, 12.0), 24),       # (4) from above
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
    sc.view_settings.exposure = 0.75
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(74), 0, math.radians(-50)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(140)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, rad) in enumerate(LIGHTS + BLUE):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = (1.0, 0.66, 0.34) if i < len(LIGHTS) else (0.6, 0.8, 1.0)
        L.shadow_soft_size = 0.5
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('krag')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'krag_', PAL, model)
    bpy.context.view_layer.update()
    n = tris(objs)
    zs = [(o.matrix_world @ v.co).z for o in objs for v in o.data.vertices]
    print('TRIS', n, 'HEIGHT', round(max(zs), 2), 'OBJECTS', len(objs))
    for o in sorted(objs, key=lambda o: -tris([o])):
        print('  ', o.name, tris([o]))
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    print('LIGHTS', [(tuple(round(c, 1) for c in p), w) for p, w, r in LIGHTS])
    print('BLUE', [(tuple(round(c, 1) for c in p), w) for p, w, r in BLUE])
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()


main()
