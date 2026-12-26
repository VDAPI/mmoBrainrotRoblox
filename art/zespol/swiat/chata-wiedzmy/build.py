"""Chata Wiedźmy (swiat.chata-wiedzmy) v03: the seat of the marsh's witches, Wiedźmie Moczary, Mroczny Bór.

The witch's house grown into a huge dead willow: it stands on bent roots over a black pool, its mossy roof swept up to a crooked
peak, the round tower under the crumpled hat at its shoulder, the willow's boughs reaching over all of it with their bare
withies hanging. Before it the great cauldron in a claw of roots, its brew running over the witches' plaza, which the
marsh closes in: a fallen willow over the way in, knees of roots and drowned trees along the rim, the drying house on its
stilts. East of the hut the Elite's place: the round floor of the Three Sisters, hooded figures of mossy stone; the middle one
pours the brew into the floor's ring. North the boardwalk to the shore. (v01, v02 of this file: git, 2026-12-17, 2026-12-24.)

Units: 1 Blender unit = 1 stud of the art (the game stands it at 1.4). Origin = the water's level under the hut's middle, as in
v01. Z up here, the GLB is Y up; the porch, the steps and the boardwalk face Blender -Y. PLAZA and ELITE are the game's free
circles (Data/WorldModels witch_hut): nothing solid stands in them. One mesh per material, chata_<material>. SOLIDS: the
collision (tools/kit/world_models.py reads it). teren_v03.json: the game's ground here (tools/world_audit.luau terrain=).

    /tmp/bpyenv/bin/python build.py [--ver v03]      (pictures: widoki.py)
"""
import json
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import rzezba as rz  # noqa: E402
import zbedne  # noqa: E402

VER = arg('--ver', 'v03')

PAL = {
    # wood of the marsh: dark, wet, its ridges bleached
    'kora': '#4A4036', 'kora_c': '#2F2822', 'kora_j': '#6A5C4B', 'mech': '#5C6A32', 'mech2': '#454F28', 'wic': '#4C4A30',
    'dach': '#4C572E', 'dach2': '#3D4627', 'dach3': '#5E6A38', 'podbitka': '#33291F',
    'deski': '#5E4836', 'deski2': '#4C3A2C', 'deski3': '#6E5641', 'belki': '#33271E', 'pal': '#453628', 'ciemno': '#1C1613',
    'hat': '#43375B', 'hat2': '#362C4A', 'hat3': '#514369', 'wstega': '#76602F', 'mosiadz': '#A8853F',
    'kamien': '#686860', 'kamien2': '#484A46', 'kamien3': '#7A786C',
    'posag': '#586058', 'posag_c': '#363C38', 'posag_j': '#767C70',
    'bloto': '#3B3127', 'bloto2': '#4A3E30', 'sloj': '#7C623F', 'plyta': '#5A5D59', 'plyta2': '#4B4F4C',
    'kociol': '#232528', 'metal': '#2B2B2E', 'okno': '#FFB35C', 'ogien': '#FFA84E', 'plomyk': '#FFC06A', 'zar': '#FF6A2A',
    'wywar': '#6CC23E', 'wywar_c': '#46702C', 'czarna_woda': '#0F1917', 'rzesa': '#4F5E2C',
    'trzcina': '#5A6034', 'palka': '#4A3324', 'ziola': '#66733F', 'ziola2': '#7A6A48', 'lawenda': '#685A7C', 'sznur': '#77684E',
    'sloik': '#6F8A7C', 'eliksir_z': '#7CC858', 'eliksir_b': '#DD9A3C', 'eliksir_f': '#8A68B8', 'wiklina': '#77603F',
    'grzyb': '#8A5A44', 'grzyb2': '#B5A283', 'kosc': '#C9BFA2',
}

EMIT = {'okno': 1.6, 'ogien': 2.0, 'plomyk': 2.0, 'zar': 1.8, 'wywar': 0.75, 'eliksir_z': 0.5, 'eliksir_b': 0.5, 'eliksir_f': 0.5}

GT = json.load(open(os.path.join(HERE, 'teren_v03.json')))


def ground(x, y):
    """The game's ground (or the marsh's bottom) at a point of the art."""
    k, s = GT['scale'], GT['step']
    u, v = (x * k - GT['x']) / s, (y * k - GT['y']) / s
    R_ = GT['rows']
    u, v = min(max(u, 0), len(R_[0]) - 1.001), min(max(v, 0), len(R_) - 1.001)
    i, j = int(u), int(v)
    a, b_ = u - i, v - j
    return ((R_[j][i] * (1 - a) + R_[j][i + 1] * a) * (1 - b_) + (R_[j + 1][i] * (1 - a) + R_[j + 1][i + 1] * a) * b_) / k


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}
WARP = None   # optional vertex warp (crooked hut)


def W(p):
    p = Vector(p)
    return WARP(p) if WARP else p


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


def merge_split(src, up, down, nz=0.25):
    """Like merge, but faces pointing up go to `up`, the rest (soffit, rims) to `down`."""
    for m, keep in ((up, lambda f: f.normal.z > nz), (down, lambda f: f.normal.z <= nz)):
        b = bm(m)
        mp = {}
        for f in src.faces:
            if not keep(f):
                continue
            vs = []
            for v in f.verts:
                if v not in mp:
                    mp[v] = b.verts.new(v.co)
                vs.append(mp[v])
            try:
                b.faces.new(vs)
            except ValueError:
                pass
    src.free()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(W(M @ Vector(p))) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(W(Vector(p) if M is None else M @ Vector(p))) for p in pts]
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
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def pole(m, a, b_, r, n=6, r2=None):
    """Round log from a to b."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    r2 = r if r2 is None else r2
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(an), r * math.sin(an), 0))
        pts.append((r2 * math.cos(an), r2 * math.sin(an), d.length))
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


def blob(m, c, s, seed, n=12, flat=0.0, rot=None):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, 2 * math.pi)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.75, 1.0)
        pz = z * k
        if flat and pz < -flat:
            pz = -flat
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    hull(m, pts, mtx(c, rot if rot is not None else (0, 0, rr.uniform(0, 6.28))))


def ellipsoid(m, c, s, rot=(0, 0, 0), nu=8, nv=5):
    pts = []
    for j in range(1, nv):
        th = math.pi * j / nv
        for i in range(nu):
            ph = 2 * math.pi * (i + 0.5 * (j % 2)) / nu
            pts.append((math.sin(th) * math.cos(ph) * s[0], math.sin(th) * math.sin(ph) * s[1], math.cos(th) * s[2]))
    pts += [(0, 0, s[2]), (0, 0, -s[2])]
    hull(m, pts, mtx(c, rot))


def prism(m, pts2, depth, M):
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    for v in b.verts:
        v.co = W(v.co)
    merge(b, m)


def poly(m, pts):
    b = bm(m)
    vs = [b.verts.new(W(p)) for p in pts]
    try:
        b.faces.new(vs)
    except ValueError:
        pass


def face(m, pts, out):
    """One polygon turned so that its normal points along `out`."""
    v = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for i in range(len(v)):
        n += v[i].cross(v[(i + 1) % len(v)])
    poly(m, v if n.dot(Vector(out)) >= 0 else v[::-1])


def hsh(*v):
    """A steady pseudo-random share 0..1 of a few numbers."""
    x = 0.0
    for i, q in enumerate(v):
        x += q * (12.9898, 78.233, 37.719, 4.581)[i % 4]
    x = math.sin(x) * 43758.5453
    return x - math.floor(x)


def curve(P, sub):
    """Catmull-Rom through P, `sub` stretches between two points."""
    V = [Vector(p) for p in P]
    Q = []
    for i in range(len(V) - 1):
        a, b_, c, d = V[max(0, i - 1)], V[i], V[i + 1], V[min(len(V) - 1, i + 2)]
        for k in range(sub):
            t = k / sub
            Q.append(0.5 * ((2 * b_) + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    Q.append(V[-1])
    return Q


def tube(m, P, R, n=5, sub=2, moss=None, under=None, jit=0.12, seed=1.0, tip=True, foot=True, strips=()):
    """A closed gnarled tube along P (radii R at the points): `moss` on the faces looking up, `under` on those looking down."""
    Q = curve(P, sub)
    k = len(Q)
    rs = []
    for i in range(k):
        t = i / sub
        j = min(int(t), len(R) - 2)
        rs.append(R[j] + (R[j + 1] - R[j]) * (t - j))
    d0 = (Q[1] - Q[0]).normalized()
    up = Vector((0.13, 0.31, 1.0)) if abs(d0.z) < 0.85 else Vector((1.0, 0.2, 0.1))
    u = (up - d0 * up.dot(d0)).normalized()
    rings = []
    for i in range(k):
        d = (Q[min(k - 1, i + 1)] - Q[max(0, i - 1)]).normalized()
        u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        rings.append([Q[i] + (u * math.cos(a) + v * math.sin(a)) * rs[i] * (1 + jit * (2 * hsh(seed, i, q) - 1))
                      for q, a in enumerate([math.tau * (q + 0.5) / n for q in range(n)])])
    for i in range(k - 1):
        c = (Q[i] + Q[i + 1]) / 2
        for q in range(n):
            f = [rings[i][q], rings[i][(q + 1) % n], rings[i + 1][(q + 1) % n], rings[i + 1][q]]
            o = sum(f, Vector()) / 4 - c
            nz = o.normalized().z
            mm = strips[q % len(strips)] if strips else m
            if moss and nz > 0.45 and hsh(seed, i // 2, 7) < 0.7:
                mm = moss
            elif under and nz < -0.4:
                mm = under
            face(mm, f, o)
    if foot:
        face(under or m, rings[0], Q[0] - Q[1])
    if tip:
        d = (Q[-1] - Q[-2]).normalized()
        a = Q[-1] + d * rs[-1] * 1.5
        for q in range(n):
            f = [rings[-1][q], rings[-1][(q + 1) % n], a]
            face(m, f, sum(f, Vector()) / 3 - Q[-1] + d * 0.01)
    else:
        face(m, rings[-1], Q[-1] - Q[-2])
    return Q


def withy(p, L, seed, m='wic', w=0.17, drift=(0, 0)):
    """A bare hanging withy: a thin three-sided whip that sways a little, thickest where it leaves the bough; sometimes a last
    ragged tuft of leaves on it."""
    p = Vector(p)
    a = 6.28 * hsh(seed, 1)
    s = Vector((math.cos(a), math.sin(a), 0))
    o = Vector((drift[0], drift[1], 0))
    Q = [p + Vector((0, 0, 0.2)), p + s * 0.55 + o * 0.5 - Vector((0, 0, L * 0.5)), p + s * 0.3 + o - Vector((0, 0, L))]
    T = [Vector((math.cos(b), math.sin(b), 0)) for b in (a, a + 2.094, a + 4.189)]
    A, B = [Q[0] + t * w for t in T], [Q[1] + t * w * 0.75 for t in T]
    for q in range(3):
        r = (q + 1) % 3
        face(m, [A[q], A[r], B[r], B[q]], T[q] + T[r])
        face(m, [B[q], B[r], Q[2]], T[q] + T[r])


def moss_rag(p, L, seed, m='mech2', w=0.45):
    """Hanging moss: a three-sided strand."""
    a = 6.28 * hsh(seed, 3)
    p = Vector(p)
    A = [p + Vector((math.cos(a + k * 2.094) * w, math.sin(a + k * 2.094) * w, 0.15)) for k in range(3)]
    b = p + Vector((0.3 * (hsh(seed, 4) - 0.5), 0.3 * (hsh(seed, 5) - 0.5), -L))
    for i in range(3):
        f = [A[i], A[(i + 1) % 3], b]
        face(m, f, sum(f, Vector()) / 3 - p.lerp(b, 0.3))


def patch(m, x, y, rx, ry, seed, h=0.1, n=11, rot=0.0, k0=0.86, z=None, sink=0.3, jag=0.75):
    """A flat stain on the ground, its outline uneven, its rim sunk into the earth."""
    rr = random.Random(seed)
    A = [math.tau * (i + rr.uniform(-0.3, 0.3)) / n for i in range(n)]
    J = [rr.uniform(jag, 1.12) for _ in A]
    z = G if z is None else z

    def pt(a, j, k, dz):
        u, v = rx * j * k * math.cos(a), ry * j * k * math.sin(a)
        return Vector((x + u * math.cos(rot) - v * math.sin(rot), y + u * math.sin(rot) + v * math.cos(rot), z + dz))
    I = [pt(a, j, k0, h) for a, j in zip(A, J)]
    O = [pt(a, j, 1.0, -sink) for a, j in zip(A, J)]
    c = pt(0, 0, 0, h)
    for i in range(n):
        j = (i + 1) % n
        face(m, [c, I[i], I[j]], (0, 0, 1))
        face(m, [I[i], O[i], O[j], I[j]], (0, 0, 1))


SOLIDS = []                      # what a player walks round: ('cyl', (x, y), r, z), ('box' | 'ramp', x, y, z, yaw)


def solid_box(x, y, z, yaw=0.0, kind='box'):
    SOLIDS.append((kind, x, y, z, yaw))


def solid_cyl(x, y, r, z0, z1):
    SOLIDS.append(('cyl', (round(x, 2), round(y, 2)), round(r, 2), (round(z0, 1), round(z1, 1))))


def solid_run(P, R, sub=2, high=5.2):
    """Boxes along a leaning bole or a root (points P, radii R) as far as it stands in a player's way."""
    Q = curve(P, sub)
    for i in range(len(Q) - 1):
        a, b_ = Q[i], Q[i + 1]
        t = (i + 0.5) / sub
        j = min(int(t), len(R) - 2)
        r = (R[j] + (R[j + 1] - R[j]) * (t - j)) * 0.92
        z0, z1 = min(a.z, b_.z) - r, max(a.z, b_.z) + r * 0.8
        mx, my = (a.x + b_.x) / 2, (a.y + b_.y) / 2
        g = ground(mx, my)
        if z0 > g + high or z1 < g + 0.4:
            continue
        L = math.hypot(b_.x - a.x, b_.y - a.y)
        if L < 0.6 * r:
            solid_cyl(mx, my, r + L / 2, max(z0, g - 1), z1)
        else:
            solid_box((mx - L / 2 - 0.1, mx + L / 2 + 0.1), (my - r, my + r), (max(z0, g - 1), z1), math.degrees(math.atan2(b_.y - a.y, b_.x - a.x)))


def sculpt(fn, lo, hi, step, n, mats, M=None):
    """A distance field's mesh into the store: `mats(centre, normal, openness)` picks each triangle's material."""
    s = rz.Shape(fn, lo, hi, step, n)
    c, nn, op = s.tone(0.9)
    V = [Vector(p) for p in s.v]
    if M is not None:
        V = [M @ p for p in V]
    vid = {}
    for t, (i, j, k) in enumerate(s.f):
        m = mats(c[t], nn[t], op[t])
        b = bm(m)
        vs = []
        for q in (int(i), int(j), int(k)):
            if (m, q) not in vid:
                vid[(m, q)] = b.verts.new(V[q])
            vs.append(vid[(m, q)])
        try:
            b.faces.new(vs)
        except ValueError:
            pass
    return s


def lantern(c, s=1.0):
    """A squat iron lantern on a flat foot."""
    x, y, z = c
    cyl('metal', (x, y, z + 0.5 * s), 0.66 * s, 0.5 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.66 * s, 0.66 * s, 0.96 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):                         # its corner irons: the two outer faces of each
            c, t, h = Vector((x + dx * 0.43 * s, y + dy * 0.43 * s, z)), 0.15 * s, Vector((0, 0, 0.53 * s))
            for d, o in ((Vector((-dx * t, 0, 0)), (0, dy, 0)), (Vector((0, -dy * t, 0)), (dx, 0, 0))):
                face('metal', [c - h, c + d - h, c + d + h, c + h], o)
    box('metal', (x, y, z - 0.6 * s), (0.88 * s, 0.88 * s, 0.22 * s))


def lantern_post(x, y, h, seed, s=0.95, z=None):
    """A crooked post, a bough's elbow at its top, the lantern standing on it."""
    z = ground(x, y) if z is None else z
    a = 6.28 * hsh(seed, 9)
    u = Vector((math.cos(a), math.sin(a), 0))
    p = Vector((x, y, z))
    tube('pal', [p - Vector((0, 0, 1.0)), p + u * 0.3 + Vector((0, 0, h * 0.4)), p - u * 0.15 + Vector((0, 0, h))], [0.38, 0.3, 0.26], 5, 2, None, None, 0.1, seed, False)
    q = p - u * 0.15 + Vector((0, 0, h))
    cyl('belki', tuple(q + Vector((0, 0, -0.04))), 0.62 * s, 0.22, 6, None)
    lantern(tuple(q + Vector((0, 0, 0.18 + 0.71 * s))), s)
    solid_cyl(x, y, 0.45, z - 0.5, z + h)


# ---------------------------------------------------------------- layout
G = 0.93                         # the mud island's ground (Data/Terrain/duskwood: 0.3 over the sea, the water at -1; scale 1.4)
PLAZA = (-33.8, -25.7, 18.0)     # the witches' open ground (Data/WorldModels camp): nothing stands in it
ELITE = (32.0, -26.0, 13.6)      # and the Elite's
DECK = 9.0
HX0, HX1, HY0, HY1 = -7.4, 5.8, -0.6, 8.0      # the hut's walls
POT = (-9.5, -13.5)              # the great cauldron; the quest anchor dw_cauldron stands at (-6.2, -18.4)
WILLOW = (12.4, 8.4)
TOWER = (-15.4, 4.6)


def lean(p):
    """The house leans: the higher the more to the tower's side."""
    h = p.z - DECK
    return Vector((p.x - 0.045 * h - 0.0016 * h * abs(h), p.y - 0.02 * h, p.z + 0.02 * (p.x + 1)))


# ---------------------------------------------------------------- the willow, its roots, the house's legs
BOUGHS = {   # the willow's great limbs: points, radii
    'top': ([(12.4, 8.6, 24), (12.4, 8.4, 31), (15.6, 7.4, 38.4), (13.6, 5.2, 45), (16.2, 3.0, 52)], [3.7, 3.0, 2.2, 1.45, 0.3]),
    'roof': ([(11.8, 9.4, 25), (7.5, 11.5, 32), (0.5, 12.5, 36.2), (-6.5, 11.0, 36.4), (-12.0, 8.5, 40.5)], [3.0, 2.5, 1.9, 1.3, 0.28]),
    'front': ([(12.6, 7.6, 25), (12.5, 1.5, 32), (8.5, -5.5, 36.6), (2.5, -11.0, 36.0), (-3.5, -15.0, 38.6)], [2.9, 2.3, 1.75, 1.15, 0.25]),
    'east': ([(13.4, 8.4, 22), (18.5, 6.0, 27.5), (25.0, 1.5, 30.0), (31.0, -4.0, 28.6), (36.0, -9.0, 31.0)], [2.8, 2.2, 1.6, 1.0, 0.22]),
    'back': ([(13.0, 9.6, 23), (16.0, 15.0, 29), (19.5, 18.0, 35.5), (24.5, 18.5, 40.0)], [2.3, 1.6, 0.9, 0.2]),
}
ROOTS = [   # the willow's own: over the bank and into the pool
    ([(12.6, 6.0, 5.2), (13.8, -0.2, 4.6), (15.6, -5.2, 2.0), (17.4, -9.6, 0.6)], [2.3, 1.7, 1.2, 0.45]),
    ([(15.4, 8.6, 5.0), (20.2, 7.4, 5.8), (24.2, 4.4, 4.0), (27.4, 0.8, 2.6)], [2.3, 1.6, 1.0, 0.4]),
    ([(14.0, 11.2, 5.0), (18.2, 15.4, 6.0), (22.4, 18.0, 4.0)], [2.2, 1.5, 0.6]),
    ([(9.8, 10.8, 4.4), (5.8, 14.6, 3.4), (1.4, 16.8, 0.2), (-2.4, 17.2, -2.2)], [2.2, 1.6, 1.1, 0.5]),
    ([(10.4, 6.0, 4.6), (9.6, 0.4, 3.0), (10.8, -4.6, 0.4), (11.6, -7.4, -2.0)], [2.0, 1.5, 1.1, 0.6]),
]
LEGS = [    # the bent roots the house stands on: a knee out over the water, a foot spread in it
    ([(-5.6, -3.4, 8.7), (-9.4, -5.0, 6.8), (-10.6, -5.8, 2.6), (-9.2, -6.6, -2.4)], [1.25, 1.35, 1.0, 1.5]),
    ([(4.0, -3.6, 8.7), (8.0, -4.8, 7.4), (8.6, -5.2, 3.0), (6.6, -5.8, -2.4)], [1.25, 1.3, 0.95, 1.4]),
    ([(-6.4, 7.0, 8.7), (-10.0, 10.2, 7.0), (-10.4, 11.4, 2.4), (-9.0, 12.0, -2.4)], [1.25, 1.35, 1.0, 1.5]),
    ([(-1.2, 1.6, 8.8), (-2.2, 0.2, 5.0), (-0.4, 1.4, 1.2), (-1.6, 0.6, -2.4)], [1.9, 1.3, 1.5, 2.2]),
    ([(4.2, 7.6, 8.7), (5.4, 9.6, 5.0), (3.4, 9.8, 1.2), (3.6, 9.8, -2.4)], [1.5, 1.2, 1.2, 1.7]),
]


def willow_d(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    bole = rz.chain(P, [(12.4, 8.6, -2.6), (12.6, 8.4, 3), (13.4, 9.0, 13), (12.4, 8.6, 25)], [6.4, 4.7, 3.9, 3.7], 0.8)
    a = np.arctan2(y - 8.6, x - 12.7)
    ridges = np.cos(7 * a + 0.16 * z) + 0.6 * np.cos(11 * a - 0.12 * z + 1.0)
    bole = bole - 0.36 * ridges * np.clip((30 - z) / 8, 0, 1) - 0.18 * rz.noise(P, 0.5, 2)
    d = bole
    for P_, R_ in BOUGHS.values():
        d = rz.smin(d, rz.chain(P, [tuple(q) for q in curve(P_, 2)], np.interp(np.arange(len(P_) * 2 - 1) / 2, range(len(R_)), R_), 0.4), 1.5)
    for P_, R_ in ROOTS:
        d = rz.smin(d, rz.chain(P, [tuple(q) for q in curve(P_, 2)], np.interp(np.arange(len(P_) * 2 - 1) / 2, range(len(R_)), R_), 0.4), 1.4)
    # the hollow with the witch's lit window, a rot hole high up
    d = rz.cut(d, rz.ball(P, (9.4, 5.2, 21.0), (2.0, 2.2, 1.5)), 0.4)
    d = rz.cut(d, rz.ball(P, (13.4, 4.6, 16.0), (1.5, 1.9, 2.5)), 0.4)
    return d - 0.12 * rz.noise(P, 1.1, 5)


def legs_d(P):
    d = None
    for P_, R_ in LEGS:
        e = rz.chain(P, [tuple(q) for q in curve(P_, 2)], np.interp(np.arange(len(P_) * 2 - 1) / 2, range(len(R_)), R_), 0.5)
        d = e if d is None else rz.smin(d, e, 0.9)
    # toes gripping the mud
    for P_, R_ in LEGS[:3]:
        f = P_[-1]
        for k in range(3):
            a = 2.1 * k + f[0]
            d = rz.smin(d, rz.cone(P, (f[0], f[1], -0.6), (f[0] + 2.7 * math.cos(a), f[1] + 2.7 * math.sin(a), -2.4), 1.0, 0.4), 0.7)
    d = np.maximum(d, P[..., 2] - (DECK - 0.45))
    return d - 0.16 * rz.noise(P, 1.3, 9)


def bark(c, n, op):
    """Bark: moss on what looks up, dark in the hollows and underneath, bleached on the ridges."""
    k = hsh(round(c[0] / 3), round(c[1] / 3), round(c[2] / 4))
    if n[2] > 0.55 and k < 0.8 and c[2] < 40:
        return 'mech' if hsh(c[0], c[1]) < 0.6 else 'mech2'
    if op < 0.72 or n[2] < -0.45:
        return 'kora_c'
    if op > 1.04 and k > 0.3:
        return 'kora_j'
    return 'kora'


def twigs(p, d, L, r, seed, depth=0):
    """A forking dead bough of three-sided tubes; its withies hang from the bends."""
    rr = random.Random(seed)
    p, d = Vector(p), Vector(d).normalized()
    s = d.cross(Vector((0, 0, 1)))
    s = s.normalized() if s.length > 0.1 else Vector((1, 0, 0))
    q1 = p + d * L * 0.5 + s * L * rr.uniform(-0.15, 0.15) + Vector((0, 0, L * rr.uniform(0.0, 0.12)))
    q2 = q1 + d * L * 0.5 + s * L * rr.uniform(-0.25, 0.25) - Vector((0, 0, L * rr.uniform(-0.1, 0.16)))
    P_, R_ = ([p, q1, q2], [r, r * 0.66, r * 0.3]) if depth == 0 else ([p, q2], [r, r * 0.35])
    tube('kora', P_, R_, 3, 1, None, None, 0.05, seed, True, False)
    out = [q1, q2]
    if depth < 1:
        for k in (-1, 1):
            out += twigs(q1, s * k * rr.uniform(0.6, 1.0) + d * 0.7 + Vector((0, 0, rr.uniform(0.1, 0.5))), L * 0.62, r * 0.5, seed * 3 + k, depth + 1)
    return out


def willow():
    sculpt(willow_d, (-15, -18, -3), (39, 23, 53.5), 0.6, 3600, bark)
    sculpt(legs_d, (-14, -11, -3), (12, 16, 10), 0.45, 960, bark)
    for P_, R_ in ROOTS:
        solid_run(P_, R_)
    for P_, R_ in LEGS:                          # the house's own legs, up to its floor
        solid_run(P_, [r * 0.95 for r in R_], 2, 9)
    solid_cyl(12.6, 8.6, 4.7, -2.4, 24)
    # the witch's lit windows in the hollows
    for (x, y, z), s, a in (((10.6, 6.0, 20.9), 1.0, -2.25), ((13.3, 5.9, 15.8), 1.15, -1.5)):
        round_window((x, y, z), a, s)
    rr = random.Random(12)
    n = 0
    for name, (P_, R_) in BOUGHS.items():
        Q = curve(P_, 6)
        m = len(Q)
        for i in range(int(m * 0.36), m, 4):
            p = Q[i]
            d = (Q[min(i + 1, m - 1)] - Q[i - 1]).normalized()
            s = d.cross(Vector((0, 0, 1))).normalized()
            k = 1 if (i // 3) % 2 else -1
            ends = twigs(p, s * k + d * 0.5 + Vector((0, 0, 0.35)), rr.uniform(4.2, 7.0) * (0.7 if i > m - 5 else 1), 0.34 if i < m - 5 else 0.22, 100 + n)
            for e in ends[1::2]:
                for j in range(2 if i % 3 else 1):
                    n += 1
                    q = e + Vector((rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), 0))
                    withy(q, rr.uniform(6.5, 12.5) * (0.75 if name == 'top' else 1), n, drift=(0.6, -0.3))
            for j in range(2):
                n += 1
                t = Q[max(0, i - rr.randint(0, 2))]
                withy(t - Vector((0, 0, 0.3)), rr.uniform(5, 11), n, drift=(0.6, -0.3))
            if i % 2:
                moss_rag(p - Vector((0, 0, 0.2)), rr.uniform(2.2, 4.4), n, 'mech2' if n % 2 else 'mech', 0.6)


# ---------------------------------------------------------------- the house
def round_window(c, a, s, pane='okno'):
    """A round window looking along the angle a: a thick wooden ring, its pane lit, two crooked twigs across it, both slanting
    the same way."""
    M = Matrix.Translation(Vector(c)) @ Euler((0, 0, a + math.pi / 2)).to_matrix().to_4x4()
    hull(pane, [M @ Vector((s * math.cos(t), y, s * 1.12 * math.sin(t))) for t in [math.pi * k / 4 for k in range(8)] for y in (-0.2, 0.25)])
    for k in range(8):
        t0, t1 = math.pi * k / 4, math.pi * (k + 1) / 4
        beam('belki', M @ Vector((1.16 * s * math.cos(t0), -0.22, 1.3 * s * math.sin(t0))), M @ Vector((1.16 * s * math.cos(t1), -0.22, 1.3 * s * math.sin(t1))), 0.36, 0.4)
    beam('belki', M @ Vector((-0.75 * s, -0.24, -0.8 * s)), M @ Vector((0.2 * s, -0.24, 1.12 * s)), 0.15)
    beam('belki', M @ Vector((-0.15 * s, -0.24, -1.1 * s)), M @ Vector((0.8 * s, -0.24, 0.78 * s)), 0.15)


RX, RIDGE = -0.8, 31.5
RY0, RY1 = -5.0, 10.2


def roof_pt(side, u, v):
    """The roof: u along the ridge from the front, v from the ridge down; steep above, flaring at the eaves, the ridge
    sagging, the front peak drawn up and forward."""
    y = RY0 + (RY1 - RY0) * u
    eave = 14.6 if side < 0 else 15.6
    ridge = RIDGE - 2.2 * math.sin(math.pi * min(1, u * 1.05)) + 0.8 * u
    z = eave + (ridge - eave) * (1 - v) ** 1.5
    x = RX + side * (0.12 + 9.4 * v) + 0.4 * math.sin(u * 5 + 0.6) * (1 - 0.4 * v)
    if u < 0.34:
        t = (0.34 - u) / 0.34
        z += 4.6 * t * t * (1 - v) ** 2 + 0.7 * t * v
        y -= 3.4 * t * t * (1 - v) ** 1.6
    z += (0.3 * math.sin(u * 9 + side)) * v
    x += 0.3 * math.sin(u * 7 + side * 2) * v
    return Vector((x, y, z))


def roof():
    rr = random.Random(23)
    nu, nv = 11, 9
    for side in (-1, 1):
        P = [[W(roof_pt(side, i / nu, (j / nv) ** 0.92)) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):                      # courses of moss-grown shingles, each tile's foot lifted off the next
            for i in range(nu):
                a, b_, c, d = P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]
                n = (d - a).cross(b_ - a)
                n = n.normalized() * (1 if n.z > 0 else -1)
                l0, l1 = rr.uniform(0.28, 0.5), rr.uniform(0.28, 0.5)
                f = (d - a).normalized() * rr.uniform(0.05, 0.4)
                e0, e1 = d + n * l0 + f, c + n * l1 + f
                q = rr.random()
                m = 'dach' if q < 0.5 else 'dach2' if q < 0.8 else 'dach3'
                poly_w(m, [a + n * 0.06, b_ + n * 0.06, e1, e0], n)
                poly_w('dach2' if m != 'dach2' else 'podbitka', [e0, e1, c + f - n * 0.05, d + f - n * 0.05], d - a)
                if i == 0:
                    poly_w('podbitka', [a + n * 0.06, e0, d + f - n * 0.05], a - b_)
                if i == nu - 1:
                    poly_w('podbitka', [b_ + n * 0.06, e1, c + f - n * 0.05], b_ - a)
        # the underside
        for j in range(0, nv, 3):
            for i in range(nu):
                a, b_, c, d = P[j][i], P[j][i + 1], P[min(j + 3, nv)][i + 1], P[min(j + 3, nv)][i]
                n = (d - a).cross(b_ - a)
                n = n.normalized() * (1 if n.z > 0 else -1)
                poly_w('podbitka', [p - n * 0.55 for p in (a, b_, c, d)], -n)
                if i in (0, nu - 1):
                    k = [a, d] if i == 0 else [b_, c]
                    poly_w('podbitka', [k[0] + n * 0.05, k[1] + n * 0.05, k[1] - n * 0.55, k[0] - n * 0.55], (a - b_) if i == 0 else (b_ - a))
        for i in range(nu):
            a, b_, u0, u1 = P[nv][i], P[nv][i + 1], P[nv - 1][i], P[nv - 1][i + 1]
            n = (a - u0).cross(b_ - a)
            n = n.normalized() * (1 if n.z > 0 else -1)
            poly_w('podbitka', [a + n * 0.05, b_ + n * 0.05, b_ - n * 0.55, a - n * 0.55], a - u0)
            if rr.random() < 0.75:               # moss hanging from the eave
                moss_rag(a.lerp(b_, 0.5) + Vector((0, 0, -0.2)), rr.uniform(1.2, 3.2), i + side * 40, 'mech2' if i % 2 else 'mech', 0.4)
        for k in range(6):                       # cushions of moss
            j, i = rr.uniform(1.5, nv - 1.2), rr.uniform(3.2, nu - 1.0)
            j0, i0 = int(j), int(i)
            p, n = P[j0][i0], (P[j0 + 1][i0] - P[j0][i0]).cross(P[j0][i0 + 1] - P[j0][i0])
            n = n.normalized() * (1 if n.z > 0 else -1)
            blob('mech', p + n * 0.5, (rr.uniform(0.8, 1.2), rr.uniform(0.9, 1.4), 0.36), 400 + k + side * 50, 12, 0.0, n.to_track_quat('Z', 'Y').to_euler())
    # the ridge: a crooked log that ends in a hooked peak
    Q = [W(roof_pt(-1, i / nu, 0).lerp(roof_pt(1, i / nu, 0), 0.5) + Vector((0, 0, 0.35))) for i in range(nu + 1)]
    tip = Q[0] + (Q[0] - Q[1]).normalized() * 1.2
    tube('belki', [tip + Vector((0.1, -1.6, 0.4)), tip + Vector((0, 0.1, 0.5))] + Q[0::2] + [Q[-1] + Vector((0, 0.8, 0.1))], [0.12, 0.42, 0.6, 0.62, 0.6, 0.58, 0.58, 0.55, 0.5], 6, 1, 'mech2', None, 0.08, 3.0)
    for side in (-1, 1):                         # barge boards
        C = [W(roof_pt(side, 0, j / 6) + Vector((0, -0.16, -0.25))) for j in range(7)]
        for a, b_ in zip(C, C[1:]):
            beam('belki', a, b_, 0.42, 0.62)


def poly_w(m, pts, out):
    """`face` without the lean (its points are leaned already)."""
    global WARP
    w, WARP = WARP, None
    face(m, pts, out)
    WARP = w


def under_roof(x, y):
    """The roof's underside over a point of the house."""
    side = -1 if x < RX else 1
    v = min(1.0, max(0.0, abs(x - RX) - 0.12) / 9.4)
    u = min(1.0, max(0.0, (y - RY0) / (RY1 - RY0)))
    return roof_pt(side, u, v).z - 1.0


DOOR = (-1.7, 1.9, 14.7)
W1 = (-0.7, 21.4)                # the round window over the door


def house():
    global WARP
    WARP = lean
    rr = random.Random(41)
    # its dark inside
    WARP = None
    hull('ciemno', [lean(Vector((x, y, z))) for x in (HX0 + 0.35, HX1 - 0.35) for y in (HY0 + 0.4, HY1 - 0.4) for z in (DECK + 0.05, 15.6)] +
         [lean(Vector((RX, y, 27.0))) for y in (HY0 + 0.4, HY1 - 0.4)])
    WARP = lean
    # front wall: planks up into the peak; the door and the windows left out
    x = HX0
    k = 0
    while x < HX1 - 0.3:
        w = min(rr.uniform(0.95, 1.35), HX1 - x)
        xm = x + w / 2
        ta, tb = under_roof(x + 0.03, HY0) + 0.55, under_roof(x + w - 0.03, HY0) + 0.55
        top = min(ta, tb)
        lo = DECK
        parts = [(lo, top)]
        if x + w > DOOR[0] and x < DOOR[1]:
            parts = [(DOOR[2], top)]
        out = []
        for a, b_ in parts:
            cut = [(12.0, 14.2)] if (-6.4 < xm < -4.0 or 3.2 < xm < 5.0) else []
            if abs(xm - W1[0]) < 1.6:
                cut.append((W1[1] - 1.7, W1[1] + 1.7))
            for c0, c1 in cut:
                if a < c0 and b_ > c1:
                    out.append((a, c0))
                    a = c1
            out.append((a, b_))
        for a, b_ in out:
            if b_ - a > 0.3:
                m = ('deski', 'deski2', 'deski', 'deski3')[(k * 7 + int(a)) % 4]
                e = rr.uniform(0, 0.14)
                hull(m, [(px, py, pz) for px, pt in ((x + 0.03, ta), (x + w - 0.03, tb)) for py in (HY0 - 0.12 - e, HY0 + 0.3) for pz in (a, pt if b_ == top else b_)])
        x += w
        k += 1
    # side walls and the back
    for sx, s in ((HX0, -1), (HX1, 1)):
        y = HY0
        while y < HY1 - 0.2:
            w = min(rr.uniform(1.2, 1.7), HY1 - y)
            top = under_roof(sx, y + w / 2) + 0.3
            e = rr.uniform(0, 0.14)
            hull(rr.choice(('deski', 'deski2', 'deski3', 'deski')), [(sx + s * q, py, pz) for q in (-0.3, 0.12 + e) for py in (y + 0.03, y + w - 0.03) for pz in (DECK, top)])
            y += w
    x, k = HX0, 0
    while x < HX1 - 0.3:
        w = min(rr.uniform(1.5, 2.1), HX1 - x)
        tops = [under_roof(q, HY1) + 0.5 for q in (x + 0.03, x + w - 0.03)]
        e = rr.uniform(0, 0.14)
        hull(('deski2', 'deski', 'deski2', 'deski3')[k % 4], [(q, py, pz) for q, t in zip((x + 0.03, x + w - 0.03), tops) for py in (HY1 - 0.3, HY1 + 0.12 + e) for pz in (DECK, t)])
        x += w
        k += 1
    # posts and beams of crooked timber
    for px, py in ((HX0, HY0), (HX1, HY0), (HX0, HY1), (HX1, HY1)):
        beam('belki', (px, py - 0.1, DECK - 0.2), (px, py - 0.1, under_roof(px, py) + 0.7), 0.75)
    beam('belki', (HX0 - 0.4, HY0 - 0.32, 15.9), (HX1 + 0.4, HY0 - 0.32, 15.7), 0.6, 0.5)
    beam('belki', (-4.4, HY0 - 0.3, 16.1), (-2.5, HY0 - 0.3, 24.8), 0.45)
    beam('belki', (3.0, HY0 - 0.3, 16.0), (1.0, HY0 - 0.3, 24.6), 0.45)
    # the door, a slab of dark planks ajar in its crooked frame, light behind it
    x0, x1, zt = DOOR
    box('okno', ((x0 + x1) / 2, HY0 + 0.28, (DECK + zt) / 2), (x1 - x0, 0.2, zt - DECK))
    for a, b_ in (((x0 - 0.1, DECK), (x0 - 0.3, zt + 0.1)), ((x1 + 0.1, DECK), (x1 + 0.35, zt - 0.1)), ((x0 - 0.7, zt + 0.1), (x1 + 0.7, zt - 0.05))):
        beam('belki', (a[0], HY0 - 0.35, a[1]), (b_[0], HY0 - 0.35, b_[1]), 0.6, 0.6)
    for i in range(3):
        a = 0.42
        q0, q1 = 0.04 + i * 1.03, 1.0 + i * 1.03
        c, s = math.cos(-a), math.sin(-a)
        hull(('deski2', 'deski', 'deski2')[i], [(x0 + 0.15 + q * c - t * s, HY0 - 0.35 + q * s + t * c, z) for q in (q0, q1) for t in (-0.13, 0.13) for z in (DECK + 0.12, zt - 0.3 - 0.06 * i)])
    # square windows, their panes in two slanting halves
    for wx in (-5.2, 4.1):
        box('okno', (wx, HY0 + 0.12, 13.1), (1.9, 0.2, 2.2))
        for a, b_ in (((wx - 1.0, 11.95), (wx + 1.05, 11.8)), ((wx - 1.05, 14.3), (wx + 1.0, 14.45)), ((wx - 1.0, 11.8), (wx - 1.05, 14.5)), ((wx + 1.05, 11.8), (wx + 1.0, 14.5)), ((wx - 0.95, 12.6), (wx + 0.95, 13.9))):
            beam('belki', (a[0], HY0 - 0.28, a[1]), (b_[0], HY0 - 0.28, b_[1]), 0.3 if a[1] != 12.6 else 0.16, 0.4)
    WARP = None
    c = lean(Vector((W1[0], HY0 - 0.05, W1[1])))
    round_window(c, -math.pi / 2, 1.45)
    c = lean(Vector((HX0 - 0.1, 4.0, 13.2)))
    round_window(c, math.pi, 1.0)
    solid_box((HX0 - 0.6, HX1), (HY0 - 0.2, HY1), (DECK, 22))


def deck():
    rr = random.Random(5)
    # planks running out from the wall, their ends uneven
    x = -10.4
    while x < 8.6:
        w = rr.uniform(0.95, 1.4)
        y0 = -7.0 + rr.uniform(-0.5, 0.3)
        box(rr.choice(('deski', 'deski2', 'deski3')), (x + w / 2, (y0 + 0.2) / 2 - 0.2, DECK - 0.17 - rr.uniform(0, 0.05)), (w - 0.08, 0.4 - y0, 0.34), (0, 0, rr.uniform(-0.02, 0.02)))
        x += w
    boxr('deski2', -8.2, 6.6, -0.2, 8.6, DECK - 0.42, DECK - 0.06)
    for y, r in ((-6.2, 0.5), (-2.6, 0.45)):
        tube('belki', [(-10.9, y + 0.2, DECK - 0.8), (-1, y - 0.1, DECK - 0.72), (9.0, y + 0.1, DECK - 0.78)], [r, r * 1.1, r], 5, 2, None, None, 0.06, y, False)
    solid_box((-10.4, 8.4), (-7.0, 8.6), (DECK - 0.9, DECK))
    # the rail of bent sticks
    posts = [(-10.1, -0.6), (-10.2, -3.6), (-10.1, -6.7), (-6.6, -6.8), (-3.2, -6.8), (0.6, -6.8), (4.9, -6.8), (8.1, -6.7), (8.1, -3.2), (8.0, -0.4)]
    T = []
    for i, (x, y) in enumerate(posts):
        h = 2.6 + 0.5 * hsh(i, 3)
        q = (x + rr.uniform(-0.15, 0.15), y, DECK + h)
        beam('pal', (x, y, DECK - 1.0), q, 0.36)
        T.append(Vector(q))
    for i in range(len(T) - 1):
        if i == 5:
            continue                             # the steps
        a, b_ = T[i] - Vector((0, 0, 0.3)), T[i + 1] - Vector((0, 0, 0.35))
        tube('pal', [a, a.lerp(b_, 0.5) + Vector((0, 0, -0.25)), b_], [0.17, 0.2, 0.16], 4, 1, None, None, 0.05, i + 0.5)
        beam('pal', (a.x, a.y, DECK + 0.5), (b_.x, b_.y, DECK + 1.7), 0.2)
    solid_box((-10.4, 0.6), (-7.0, -6.6), (DECK, DECK + 2.7))
    solid_box((4.9, 8.4), (-7.0, -6.6), (DECK, DECK + 2.7))
    solid_box((-10.4, -9.9), (-7.0, -0.4), (DECK, DECK + 2.7))
    solid_box((7.9, 8.4), (-7.0, -0.2), (DECK, DECK + 2.7))
    # the steps: split logs on two bent stringers
    X0, X1, y0, y1 = 0.9, 4.6, -7.0, -17.0
    n = 11
    for s, x in ((-1, X0 + 0.3), (1, X1 - 0.3)):
        tube('belki', [(x, y0 + 0.3, DECK - 0.75), (x + s * 0.15, (y0 + y1) / 2, 4.2), (x, y1 - 0.3, G - 0.5)], [0.42, 0.45, 0.4], 5, 2, None, None, 0.06, x, False)
        P_ = [Vector((x + s * 0.5, y0 - 0.1, DECK + 2.6)), Vector((x + s * 0.7, -10.4, 8.9)), Vector((x + s * 0.55, -13.8, 6.0)), Vector((x + s * 0.7, y1 + 0.2, 3.6))]
        tube('pal', P_, [0.17, 0.2, 0.18, 0.16], 4, 2, None, None, 0.06, x + 1)
        for q, h in ((P_[1], 3.0), (P_[2], 3.0), (P_[3], 3.4)):
            beam('pal', (q.x, q.y, q.z - h), (q.x, q.y, q.z + 0.25), 0.28)
    for i in range(n):
        t = (i + 0.5) / n
        y, z = y0 + (y1 - y0) * t, DECK + (G + 0.1 - DECK) * (i + 1) / (n + 1)
        box(('deski3', 'deski', 'deski3', 'deski2')[i % 4], ((X0 + X1) / 2 + rr.uniform(-0.12, 0.12), y, z - 0.15), (X1 - X0 + rr.uniform(-0.1, 0.4), 1.02, 0.3), (0, rr.uniform(-0.03, 0.03), rr.uniform(-0.04, 0.04)))
    solid_box((X0, X1), (y1 - 0.4, y0), (G + 0.05, DECK), 0.0, 'ramp')


def chimney():
    """The crooked chimney of field stones behind the right slope, a tin cowl on it."""
    rr = random.Random(8)
    A = [Vector((5.2, 5.4, 15.5)), Vector((5.6, 5.6, 20)), Vector((5.0, 5.5, 25)), Vector((5.6, 5.4, 30.4))]
    Q = curve(A, 2)
    for i in range(len(Q) - 1):
        r = 1.45 - 0.06 * i
        n = 6
        for k in range(n):
            a0, a1 = math.tau * (k + 0.5 * (i % 2)) / n + 0.03, math.tau * (k + 1 + 0.5 * (i % 2)) / n - 0.03
            q = r + rr.uniform(-0.1, 0.16)
            hull(rr.choice(('kamien', 'kamien2', 'kamien2', 'kamien3')), [c + Vector((p * math.cos(a), p * math.sin(a), dz)) for a in (a0, a1) for p, c, dz in ((r - 0.7, Q[i], 0.02), (q, Q[i], 0.02), (r - 0.7, Q[i + 1], -0.02), (q, Q[i + 1], -0.02))])
    c = Q[-1]
    cyl('kamien2', tuple(c), 1.5, 0.45, 6, 1.35)
    for k in range(3):
        a = math.tau * k / 3
        beam('metal', c + Vector((math.cos(a) * 0.95, math.sin(a) * 0.95, 0.3)), c + Vector((math.cos(a) * 0.95, math.sin(a) * 0.95, 1.6)), 0.16)
    cyl('metal', tuple(c + Vector((0, 0, 1.5))), 1.6, 0.9, 6, 0.15, (0.12, 0.1, 0))
    return c


SMOKE_BASE = None


def bunch(p, L, m, seed):
    """A bunch of herbs drying head down under a beam."""
    p = Vector(p)
    a = 6.28 * hsh(seed, 1)
    ring = lambda r, z, n: [p + Vector((r * math.cos(a + math.tau * k / n), r * math.sin(a + math.tau * k / n), z)) for k in range(n)]
    hull(m, ring(0.1, 0.0, 3) + ring(0.42, -L * 0.62, 5) + ring(0.24, -L, 3))


def jar(c, s, m, seed):
    """A jar: dark glass, its brew or powder glowing dimly, a cork."""
    x, y, z = c
    cyl(m, (x, y, z), 0.36 * s, 0.72 * s, 5, 0.38 * s)
    cyl('deski2', (x, y, z + 0.7 * s), 0.28 * s, 0.24 * s, 4)


def porch():
    """What the witch keeps on her porch: shelves of jars either side of the door, herbs under the eave beam, a crock."""
    rr = random.Random(66)
    beam('belki', (-9.4, -5.2, 15.1), (7.6, -5.4, 15.3), 0.42)
    for x in (-9.2, 7.4):
        beam('belki', (x, -5.4, DECK), (x + 0.1, -5.3, 15.2), 0.5)
        beam('belki', (x, -5.3, 14.6), (x * 0.86, -0.5, 16.0), 0.36)
    for i in range(13):
        x = -8.7 + i * 1.28
        if 0.0 < x < 3.4 or hsh(i, 8) < 0.12:
            continue
        bunch((x, -5.3, 14.95), rr.uniform(1.4, 2.4), ('ziola', 'ziola2', 'lawenda', 'ziola')[i % 4], i)
    for k, z in enumerate((DECK + 0.9, DECK + 2.3, DECK + 3.7)):          # the jar rack at the left end
        box('deski3', (-6.0, -1.35, z), (3.2, 0.95, 0.16))
        for i in range(4):
            if hsh(i, k) < 0.15:
                continue
            jar((-7.2 + i * 0.8, -1.4, z + 0.09), rr.uniform(0.85, 1.2), ('sloik', 'eliksir_z', 'sloik', 'eliksir_b', 'sloik', 'eliksir_f')[(i * 5 + k * 2) % 6], i)
    for x in (-7.55, -4.45):
        beam('belki', (x, -1.35, DECK), (x, -1.35, DECK + 4.4), 0.26, 0.9)
    solid_box((-7.7, -4.3), (-1.9, -0.8), (DECK, DECK + 4.4))
    cyl('kamien2', (6.4, -2.0, DECK), 0.75, 1.5, 7, 0.95)              # the water crock
    cyl('deski3', (6.4, -2.0, DECK + 1.5), 1.0, 0.18, 7)
    solid_cyl(6.4, -2.0, 0.9, DECK, DECK + 1.6)
    for x, y in ((-10.1, -6.7), (8.1, -6.7), (-3.2, -6.8)):               # lanterns on the rail's posts
        z = DECK + 3.0
        cyl('belki', (x, y, z - 0.1), 0.6, 0.24, 6)
        lantern((x, y, z + 0.12 + 0.68), 0.92)
# ---------------------------------------------------------------- the tower under the hat
HAT_TO = Vector((-0.72, -0.69, 0))                 # the way the buckle looks: to the plaza


def tower():
    """The round tower at the house's shoulder: stones in the pool, a leaning drum of planks bound with hoops, over it a roof
    like a crumpled witch's hat: brim, band, a tip fallen over to the plaza."""
    x0, y0 = TOWER
    rr = random.Random(77)

    def ax(z):                                        # its middle: it leans off from the hut the higher it gets
        h = max(0.0, z - 4)
        return Vector((x0 - 0.035 * h - 0.0022 * h * h, y0 - 0.02 * h, z))
    N = 10

    def ring(z, r, a):
        return ax(z) + Vector((r * math.cos(a), r * math.sin(a), 0))
    for k, (r, zz, h) in enumerate(((4.9, -2.4, 3.3), (4.5, 0.9, 2.2), (4.2, 3.1, 1.9))):
        n = 9
        for i in range(n):
            a0, a1 = math.tau * (i + 0.5 * (k % 2)) / n + 0.02, math.tau * (i + 1 + 0.5 * (k % 2)) / n - 0.02
            q = r + rr.uniform(-0.12, 0.2)
            hull(rr.choice(('kamien', 'kamien2', 'kamien2', 'kamien3')), [ring(zz + dz, p, a) for a in (a0, a1) for p in (q - 1.0, q) for dz in (0.03, h - 0.03)])
    Z = [4.9, 11.6, 19.0, 26.6]
    RAD = [3.75, 3.35, 3.35, 3.95]
    for i in range(N):                                # planks, some a little proud
        a0, a1 = math.tau * i / N, math.tau * (i + 1) / N
        for j, (u0, u1) in enumerate(((0.0, 0.46), (0.46, 1.0))):
            b0, b1 = a0 + (a1 - a0) * u0 + 0.012, a0 + (a1 - a0) * u1 - 0.012
            for q in range(3):
                e = rr.uniform(0, 0.13)
                hull(('deski', 'deski2', 'deski3', 'deski2')[(i * 2 + j + q) % 4], [ring(z + dz, p + r, a) for z, r, dz in ((Z[q], RAD[q], 0.02), (Z[q + 1], RAD[q + 1], -0.02)) for a in (b0, b1) for p in (-0.35, e)])
    for za, zb, r in ((-2.3, 4.7, 3.2), (4.7, 11.6, 3.0), (11.6, 19, 2.85), (19, 27.2, 2.95)):
        hull('ciemno', [ring(z, r, math.pi * k / 4) for k in range(8) for z in (za, zb)])
    for z, r in ((5.0, 3.95), (11.6, 3.55), (19.0, 3.55), (26.2, 4.15)):    # hoops of bent timber
        for i in range(N):
            beam('belki', ring(z, r, math.tau * i / N), ring(z, r, math.tau * (i + 1) / N), 0.46, 0.5)
    for a, z, s, r in ((-2.25, 21.6, 1.25, 3.62), (-0.75, 16.6, 1.0, 3.35), (-2.6, 14.4, 1.0, 3.35), (-1.6, 8.6, 0.85, 3.5)):
        round_window(ring(z, r, a), a, s)
    # the hat: rings along a bent axis, shingle courses stepping out over one another
    K = 1.3
    axis = [Vector((0, 0, 0)), Vector((-0.1, 0, 1.4)), Vector((-0.2, 0, 3.7)), Vector((0.1, -0.05, 6.6)), Vector((0.55, -0.1, 9.4)), Vector((0.4, -0.25, 11.9)), Vector((-0.8, -0.6, 13.8)), Vector((-2.9, -1.1, 14.5)), Vector((-4.8, -1.6, 13.5)), Vector((-5.6, -1.9, 12.0))]
    rad = [6.1, 3.9, 3.3, 2.7, 2.1, 1.6, 1.2, 0.85, 0.5, 0.14]
    top = ax(Z[3] - 0.2)
    axis = [top + p * K for p in axis]
    rad = [r * K for r in rad]
    n = 12
    side = Vector((0.3, -1.0, 0)).normalized()        # level, across the plane the hat bends in
    rings = []
    for i, (c, r) in enumerate(zip(axis, rad)):
        d = (axis[min(i + 1, len(axis) - 1)] - axis[max(i - 1, 0)]).normalized() if i > 1 else Vector((0, 0, 1))
        v = (side - d * side.dot(d)).normalized()
        u = v.cross(d)
        rg = []
        for k in range(n):
            t = math.tau * k / n
            q = r * (1 if i in (1, 2) else 1 + 0.06 * math.sin(3 * t))
            rg.append(c + u * (q * math.cos(t)) + v * (q * math.sin(t)) + Vector((0, 0, (0.75 * math.sin(2 * t + 0.6) - 0.35) if i == 0 else 0)))
        rings.append(rg)
    for i in range(len(rings) - 1):
        steps = 2 if i in (0, 2, 3, 4) else 1
        for s in range(steps):
            A = [p.lerp(q, s / steps) for p, q in zip(rings[i], rings[i + 1])]
            B = [p.lerp(q, (s + 1) / steps) for p, q in zip(rings[i], rings[i + 1])]
            c = axis[i].lerp(axis[i + 1], (s + 0.5) / steps)
            e = 3 if i > 6 else 2 if i > 5 else 1
            for k in range(0, n, e):
                k1 = (k + e) % n
                a0, a1, b0, b1 = A[k], A[k1], B[k], B[k1]
                o = ((a0 + a1) / 2 - c)
                o = o.normalized() * (0.2 + 0.14 * hsh(k, s, i)) if i != 1 else o.normalized() * 0.14
                mm = 'wstega' if i == 1 else ('hat', 'hat2', 'hat3')[(k * 5 + i * 2 + s) % 3]
                w = 1.0 if i == 1 else 0.2
                hull(mm, [a0 + o, a1 + o, b0 + o * w, b1 + o * w, a0.lerp(c, 0.12), a1.lerp(c, 0.12)])
    # its buckle, sunk a little into the band's facet that looks to the plaza
    best = None
    for k in range(n):
        a0, a1, b0, b1 = rings[1][k], rings[1][(k + 1) % n], rings[2][k], rings[2][(k + 1) % n]
        o = ((a0 + a1) / 2 - (axis[1] + axis[2]) / 2).normalized() * 0.14
        c = (a0 + a1 + b0 + b1) / 4 + o
        nn = (a1 - a0).cross(b0 - a0).normalized()
        nn = nn if nn.dot(o) > 0 else -nn
        q = nn.dot(HAT_TO)
        if best is None or q > best[0]:
            ux = (a1 - a0).normalized()
            best = (q, c, nn, ux, nn.cross(ux))
    _, c, nn, ux, uz = best
    for x0_, x1_, z0_, z1_ in ((-1.25, 1.25, 0.85, 1.25), (-1.25, 1.25, -1.25, -0.85), (-1.25, -0.85, -0.87, 0.87), (0.85, 1.25, -0.87, 0.87)):
        hull('mosiadz', [c + ux * x + uz * z + nn * y for x in (x0_, x1_) for z in (z0_, z1_) for y in (-0.05, 0.3)])
    for k in range(8):                                # moss on the brim, rags of it hanging down
        i = int((k + 0.3) / 8 * n) % n
        e = (rings[0][i] - rings[1][i]).normalized()
        u = e.cross(Vector((0, 0, 1))).normalized()
        q = u.cross(e) if u.cross(e).z > 0 else e.cross(u)
        if k % 2:
            blob('mech', rings[0][i].lerp(rings[1][i], 0.4) + q * 0.3, (1.5, 1.2, 0.4), 500 + k, 10, 0.0, q.to_track_quat('Z', 'Y').to_euler())
        moss_rag(rings[0][i] + Vector((0, 0, 0.0)), rr.uniform(1.6, 3.6), k + 70, 'mech2' if k % 2 else 'mech', 0.42)
    solid_cyl(x0 - 0.4, y0 - 0.1, 4.1, -2.4, 26)
    # the bridge from the deck to its door
    for i in range(4):
        box(('deski', 'deski3', 'deski2')[i % 3], (-10.6 - i * 0.72, 1.6, DECK - 0.17), (0.68, 2.6, 0.32), (0, 0, 0.03 * (i % 3 - 1)))
    for y in (0.5, 2.7):
        beam('belki', (-9.6, y, DECK - 0.55), (-13.0, y, DECK - 0.5), 0.4)
    boxr('deski2', -10.4, -8.0, 0.2, 3.0, DECK - 0.4, DECK - 0.02)
    solid_box((-13.0, -8.0), (0.3, 2.9), (DECK - 0.8, DECK))


# ---------------------------------------------------------------- the great cauldron
def pot_ring(r, z, n=16, j=0.0):
    return [Vector((POT[0] + r * math.cos(math.tau * k / n), POT[1] + r * math.sin(math.tau * k / n), z)) for k in range(n)]


def cauldron():
    rr = random.Random(31)
    cx, cy = POT
    prof = [(1.5, 1.75), (2.9, 2.35), (3.65, 3.5), (3.8, 4.6), (3.45, 5.7), (3.2, 6.15), (3.75, 6.5), (3.75, 6.85), (3.2, 6.85), (3.05, 6.4)]
    rg = [pot_ring(r, z) for r, z in prof]
    n = 16
    for i in range(len(rg) - 1):
        for k in range(n):
            q = (k + 1) % n
            f = [rg[i][k], rg[i][q], rg[i + 1][q], rg[i + 1][k]]
            c = sum(f, Vector()) / 4
            o = Vector((c.x - cx, c.y - cy, (c.z - 4.2) * (0.8 if i < 6 else 0)))
            if i == 6:
                o = Vector((c.x - cx, c.y - cy, 0))
            elif i == 7:
                o = Vector((0, 0, 1))
            elif i == 8:
                o = -Vector((c.x - cx, c.y - cy, 0))
            face('kociol', f, o)
    face('kociol', rg[0], (0, 0, -1))
    # an iron band with rivets
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        box('metal', (cx + 3.86 * math.cos(a), cy + 3.86 * math.sin(a), 4.5), (0.34, 0.34, 0.34), (0, 0, a))
    # the brew, its froth, its bubbles
    s = pot_ring(3.12, 6.5)
    face('wywar', s, (0, 0, 1))
    for k in range(7):
        a, r = rr.uniform(0, 6.28), rr.uniform(0.3, 2.3)
        ellipsoid('wywar' if k % 3 else 'wywar_c', (cx + r * math.cos(a), cy + r * math.sin(a), 6.5), (rr.uniform(0.4, 0.85),) * 2 + (rr.uniform(0.3, 0.6),), (0, 0, 0), 6, 4)
    # it boils over: tongues down the outside
    for a, w, z1 in ((3.35, 0.75, 1.9), (3.72, 0.4, 3.4), (4.3, 0.45, 4.3), (2.6, 0.4, 3.9), (5.3, 0.4, 4.6), (0.4, 0.45, 4.2)):
        pts = []
        for r, z in ((3.1, 6.62), (3.35, 6.98), (3.92, 6.9), (3.92, 6.45), (3.42, 6.0), (3.68, 5.5), (4.0, 4.6), (3.85, 3.5), (3.15, 2.35), (2.6, 1.9)):
            if z >= z1:
                pts.append((r, z))
        for i in range(len(pts) - 1):
            (r0, z0), (r2, z2) = pts[i], pts[i + 1]
            w0, w2 = w * (1 - 0.55 * i / len(pts)), w * (1 - 0.55 * (i + 1) / len(pts)) * (0.25 if i == len(pts) - 2 else 1)
            f = [Vector((cx + r * math.cos(a + d / r), cy + r * math.sin(a + d / r), z)) for r, z, d in ((r0, z0, -w0), (r0, z0, w0), (r2, z2, w2), (r2, z2, -w2))]
            face('wywar', f, Vector((0, 0, 1)) if i < 2 else Vector((math.cos(a), math.sin(a), 0.2)))
    # the hearth: a ring of blackened stones, embers
    for k in range(11):
        a = math.tau * k / 11 + rr.uniform(-0.08, 0.08)
        r = 3.9 + rr.uniform(-0.1, 0.25)
        blob(('kamien2', 'kamien', 'kamien2', 'kamien3')[k % 4], (cx + r * math.cos(a), cy + r * math.sin(a), G + 0.3), (1.05, 0.8, 0.85), 700 + k, 12, 0.0, (0, 0, a))
    patch('zar', cx, cy, 3.1, 3.1, 3, 0.28, 10, z=G)
    for k in range(6):
        a = k * 1.05 + 0.2
        beam('ciemno', (cx + 2.9 * math.cos(a), cy + 2.9 * math.sin(a), G + 0.25), (cx + 0.5 * math.cos(a), cy + 0.5 * math.sin(a), G + 0.75), 0.42)
    # three roots hold it like a claw
    for a, h in ((1.45, 9.6), (3.02, 8.6), (6.1, 9.0)):
        u = Vector((math.cos(a), math.sin(a), 0))
        c = Vector((cx, cy, 0))
        s = Vector((-u.y, u.x, 0))
        P_ = [c + u * 6.6 + s * 0.9 + Vector((0, 0, G - 0.9)), c + u * 5.6 + s * 0.3 + Vector((0, 0, 2.6)), c + u * 4.75 + Vector((0, 0, 5.2)), c + u * 4.6 - s * 0.2 + Vector((0, 0, 7.4)), c + u * 3.3 - s * 0.5 + Vector((0, 0, h))]
        tube('kora', P_, [0.95, 0.8, 0.68, 0.5, 0.12], 6, 2, 'mech', 'kora_c', 0.14, a, True)
        for k in (-1, 1):
            q = P_[0] + Vector((0, 0, 0.9))
            tube('kora', [q + (c + u * 5 - q) * 0.1 + Vector((0, 0, 0.9)), q + s * k * 1.5 + u * 0.4 + Vector((0, 0, 0.3)), q + s * k * 2.4 + u * 0.8 - Vector((0, 0, 0.4))], [0.55, 0.42, 0.16], 5, 1, None, None, 0.1, a + k)
        solid_cyl(cx + 5.7 * u.x, cy + 5.7 * u.y, 0.9, G - 1, 6)
    solid_cyl(cx, cy, 4.35, G - 1, 6.85)
    # the great paddle standing in the brew
    d = Vector((0.62, 0.5, 1.55)).normalized()
    p = Vector((cx + 0.7, cy + 0.6, 6.0))
    pole('deski3', p, p + d * 7.4, 0.24, 6, 0.2)
    pole('belki', p + d * 5.6, p + d * 6.4, 0.32, 6)


# ---------------------------------------------------------------- the marsh closes the place in
def drowned(x, y, h, r, seed, lx, ly, n=3, solid=True, withies=1.0):
    """A dead willow standing in the water or on the bank: a twisted bole leaning by (lx, ly), its foot spread in roots, its boughs
    drooping with bare withies."""
    rr = random.Random(seed)
    z = min(ground(x, y), G)
    p0 = Vector((x, y, z - 1.0))
    P_ = [p0, Vector((x + lx * 0.12 + rr.uniform(-.3, .3), y + ly * 0.12, z + h * 0.22)), Vector((x + lx * 0.45 + rr.uniform(-.8, .8), y + ly * 0.45 + rr.uniform(-.8, .8), z + h * 0.55)), Vector((x + lx * 0.8, y + ly * 0.8, z + h * 0.82)), Vector((x + lx * 1.15, y + ly * 1.15, z + h))]
    tube('kora', P_, [r * 1.35, r, r * 0.75, r * 0.5, r * 0.16], 6, 2, 'mech2', None, 0.2, seed, True, True, ('kora', 'kora_j', 'kora', 'kora_c', 'kora', 'kora_c'))
    for k in range(5):
        a = math.tau * k / 5 + rr.uniform(-0.3, 0.3)
        d = Vector((math.cos(a), math.sin(a), 0))
        g = min(ground(x + d.x * r * 3, y + d.y * r * 3), G + 0.5)
        tube('kora', [p0 + Vector((0, 0, 1.0 + r * 1.3)), p0 + d * r * 1.8 + Vector((0, 0, 1.0 + r * 0.45)), Vector((x + d.x * r * 3.1, y + d.y * r * 3.1, g - 0.45))], [r * 0.62, r * 0.45, r * 0.16], 4, 1, 'mech', None, 0.1, seed + k, True, False)
    Q = curve(P_, 4)
    for k in range(n):
        i = [9, 12, 15][k % 3]
        q = Q[i]
        a = rr.uniform(0, 1.2) + k * 2.2 + seed
        ends = twigs(q, Vector((math.cos(a), math.sin(a), 0.35)), h * rr.uniform(0.2, 0.3), r * 0.36, seed * 5 + k)
        for j, e in enumerate(ends):
            if j % 2 or hsh(seed, k, j) < 0.35 * withies:
                L = min(rr.uniform(0.18, 0.34) * h, e.z - G - 5.4)
                if L > 1.5:
                    withy(e, L, seed * 11 + k * 5 + j, w=0.12)
        moss_rag(q, rr.uniform(1.4, 3.0), seed + k, 'mech2' if k % 2 else 'mech', 0.4)
    if solid:
        solid_run(P_[:3], [r * 1.35, r, r * 0.75], 3, 5)
    return Q


def knees(P, R, seed, n=6, sub=2):
    """A root thick as a man that heaves itself out of the mud along the plaza's rim, moss on its back."""
    tube('kora', P, R, n, sub, 'mech', 'kora_c', 0.15, seed)
    solid_run(P, R, sub, 4.4)


def rim():
    """Round the plaza: roots humped out of the pond's bank to the south, drowned willows behind them; on the north shore more of both
    either side of the drying house."""
    knees([(-19.5, -4.6, -0.8), (-21.5, -4.4, 3.8), (-26.0, -4.0, 6.6), (-31.5, -3.6, 5.0), (-34.5, -4.2, 0.2), (-35.4, -4.6, -1.2)], [0.9, 1.15, 1.3, 1.2, 1.0, 0.8], 3.1)
    knees([(-28.0, -5.6, -0.8), (-30.2, -5.2, 2.6), (-35.0, -5.0, 4.6), (-40.6, -5.6, 4.4), (-45.0, -7.0, 1.4), (-47.4, -8.4, -0.6)], [0.7, 0.95, 1.15, 1.2, 0.9, 0.5], 4.7)
    knees([(-44.6, -3.8, -0.8), (-47.6, -5.8, 3.4), (-51.2, -8.6, 3.8), (-53.4, -11.0, 0.0)], [0.8, 1.05, 1.0, 0.5], 5.9)
    knees([(-50.8, -47.8, -0.8), (-48.4, -47.2, 2.6), (-44.6, -47.4, 3.0), (-42.4, -48.2, -0.6)], [0.8, 1.05, 1.0, 0.6], 6.1)
    knees([(-24.6, -46.8, -0.8), (-22.2, -45.4, 2.8), (-18.4, -44.2, 3.2), (-15.2, -43.8, -0.4)], [0.8, 1.05, 1.0, 0.6], 7.3)
    drowned(-27.0, 1.5, 30, 2.0, 21, -5.5, -5.0)
    drowned(-43.5, 1.0, 26, 1.7, 22, 3.5, -5.5)
    drowned(-46.5, -51.5, 29, 1.9, 23, 4.5, 4.0)
    drowned(-20.5, -50.0, 24, 1.6, 24, -4.0, 2.5)
    # beyond the plaza, by the boardwalk and the Elite's floor
    drowned(13.5, -46.5, 27, 1.8, 25, 3.0, 4.5)
    drowned(27.5, -46.8, 22, 1.5, 26, 3.5, -2.0)
    drowned(29.0, -5.0, 21, 1.5, 27, 5.0, -2.0)


GATE_P = [(-54.4, -43.8, -0.6), (-55.2, -43.2, 6.0), (-57.0, -39.4, 11.2), (-58.4, -31.6, 13.8), (-58.2, -23.4, 13.6), (-57.6, -15.6, 13.4), (-56.4, -8.6, 15.6)]
GATE_R = [3.0, 2.35, 2.0, 1.65, 1.35, 0.95, 0.2]
STUMP_P = [(-57.8, -15.0, -0.6), (-57.2, -15.4, 5.0), (-57.6, -15.2, 9.0)]


def gate_d(P):
    d = rz.chain(P, [tuple(q) for q in curve(GATE_P, 2)], np.interp(np.arange(13) / 2, range(7), GATE_R), 0.4)
    a = np.arctan2(P[..., 1] + 43, P[..., 0] + 55)
    d = d - 0.2 * rz.noise(P, 0.9, 3) - 0.14 * np.cos(6 * a + 0.4 * P[..., 2]) * (P[..., 2] < 12)
    s = rz.chain(P, STUMP_P, [2.7, 2.0, 1.9], 0.5)
    s = rz.smin(s, rz.chain(P, [(-57.6, -15.2, 8.4), (-60.0, -14.8, 13.4), (-61.2, -14.0, 20.0)], [1.4, 1.0, 0.2], 0.3), 0.7)
    s = rz.smin(s, rz.chain(P, [(-57.6, -15.2, 8.4), (-55.2, -15.6, 13.0), (-54.2, -15.0, 17.4)], [1.3, 0.9, 0.2], 0.3), 0.7)
    d = np.minimum(d, s - 0.18 * rz.noise(P, 1.0, 7))
    for x, y, r in ((-54.6, -43.6, 1.35), (-57.8, -15.0, 1.15)):
        for k in range(6):
            b = math.tau * k / 6 + 0.4 + x
            ux, uy = math.cos(b), math.sin(b)
            g = ground(x + ux * r * 3.7, y + uy * r * 3.7)
            d = rz.smin(d, rz.chain(P, [(x, y, 3.0), (x + ux * r * 1.9, y + uy * r * 1.9, 1.9), (x + ux * r * 3.7, y + uy * r * 3.7, g - 0.35)], [1.1 * r, 0.75 * r, 0.3 * r], 0.3), 0.6)
    return d


def gate():
    """The way in: an old willow fallen over the path into the fork of a dead one."""
    sculpt(gate_d, (-65, -51, -1.5), (-48, -8, 26), 0.46, 1150, bark)
    solid_run(GATE_P[:4], GATE_R, 3, 6)
    solid_run(STUMP_P, [2.7, 2.0, 1.9], 2, 6)
    rr = random.Random(9)
    Q = curve(GATE_P, 6)
    for i in range(9, len(Q) - 2, 2):
        p = Q[i]
        L = min(rr.uniform(3.5, 8.0), p.z - G - 6.4)
        if L > 1.2:
            withy(p + Vector((rr.uniform(-.8, .8), 0, -0.9)), L, i, w=0.14)
        if i % 4 == 1:
            moss_rag(p - Vector((0, 0, 0.9)), min(rr.uniform(2, 4), p.z - G - 6.6), i, 'mech', 0.55)
    for k, (i, a) in enumerate(((13, 1.7), (18, -0.6), (24, 0.5), (29, 2.2))):
        ends = twigs(Q[i], Vector((math.cos(a), 0.4 * math.sin(a), 0.9)), rr.uniform(4, 6.5), 0.5, 300 + k)
        for e in ends[1::2]:
            withy(e, min(rr.uniform(3, 6), e.z - G - 7.6), 330 + k)
    lantern_post(-61.6, -18.8, 5.0, 1.0)
    lantern_post(-59.6, -41.0, 5.4, 2.0)


# ---------------------------------------------------------------- the plaza's own floor
def logs(P, seed, r=(1.0, 1.5)):
    """Stepping rounds: slices of a felled willow trodden into the mud along P."""
    rr = random.Random(seed)
    Q = curve([(x, y, 0) for x, y in P], 6)
    acc, last = 0.0, Q[0]
    for q in Q[1:]:
        acc += (q - last).length
        last = q
        if acc < 2.7:
            continue
        acc = 0
        x, y, s = q.x + rr.uniform(-0.5, 0.5), q.y + rr.uniform(-0.5, 0.5), rr.uniform(*r)
        a = rr.uniform(0, 3)
        g = max(G, ground(x, y) + 0.02)
        for k, (m, u, h) in enumerate((('kora_c', 1.0, 0.13), ('sloj', 0.84, 0.17), ('deski2', 0.42, 0.2))):
            n = 8 if k < 2 else 5
            pts = [Vector((x + s * u * (1 + 0.1 * math.sin(3 * t + a)) * math.cos(t), y + s * u * (1 + 0.1 * math.sin(3 * t + a)) * math.sin(t), g + h)) for t in [math.tau * i / n + a for i in range(n)]]
            face(m, pts, (0, 0, 1))
            if k < 1:
                for i in range(n):
                    p, w = pts[i], pts[(i + 1) % n]
                    d = 0.25
                    face(m, [p, w, w - Vector((0, 0, d)), p - Vector((0, 0, d))], (p + w) / 2 - Vector((x, y, g)))


def rill(P, W_, seed, m='wywar', bank='kora_c', h=0.16):
    """The spilled brew's rill along P (x, y), half widths W_: a dark wet groove, the brew in it."""
    Q = curve([(x, y, 0) for x, y in P], 3)
    k = len(Q)
    rows = []
    for i, q in enumerate(Q):
        t = i / 3
        j = min(int(t), len(W_) - 2)
        w = (W_[j] + (W_[j + 1] - W_[j]) * (t - j)) * (0.75 + 0.5 * hsh(seed, i))
        d = (Q[min(k - 1, i + 1)] - Q[max(0, i - 1)]).normalized()
        s = Vector((-d.y, d.x, 0))
        rows.append([q + s * off + Vector((0, 0, G + dz)) for off, dz in ((w + 0.75, -0.2), (w + 0.28, h - 0.03), (w, h), (-w, h), (-w - 0.28, h - 0.03), (-w - 0.75, -0.2))])
    for a, b_ in zip(rows, rows[1:]):
        for c in range(5):
            face(m if c == 2 else bank, [a[c], a[c + 1], b_[c + 1], b_[c]], (0, 0, 1))


def plaza_floor():
    """Trodden mud in two tones, puddles of the black water, the path of willow slices from the gate to the cauldron and on to the
    Sisters, the brew's rill that ends in a pool where nothing grows."""
    x, y, r = PLAZA
    patch('bloto', x, y, r + 1.4, r + 0.6, 1, 0.075, 26, 0, 0.93)
    patch('bloto', -57.5, -29.6, 8.5, 6.6, 2, 0.085, 14, 0.1)
    patch('bloto', -9.5, -21.5, 11.5, 6.8, 3, 0.085, 16, 0.0)
    patch('bloto', 11.5, -26.0, 10.0, 5.6, 4, 0.08, 14, 0.0)
    for k, (px, py, a, b_, t) in enumerate(((-40, -34, 6.5, 4.2, 0.4), (-26, -34, 5.0, 3.4, -0.3), (-42, -18, 5.5, 3.6, 0.9), (-20, -24.5, 3.6, 2.8, 0.1), (-55, -31, 4.4, 2.8, 0.1), (4, -26.5, 4.6, 2.6, 0.2))):
        patch('bloto2', px, py, a, b_, 20 + k, 0.115, 11, t)
    for k, (px, py, a, b_, t) in enumerate(((-45.4, -27.0, 2.6, 1.5, 0.5), (-36.5, -39.6, 3.2, 1.5, 0.1), (-24.6, -38.2, 1.8, 1.1, 0.9), (-22.8, -12.6, 2.6, 1.3, -0.4), (-39.8, -12.4, 2.3, 1.2, 0.2), (14.0, -21.6, 2.2, 1.2, 0.3))):
        patch('czarna_woda', px, py, a, b_, 40 + k, 0.16, 10, t)
    logs([(-77, -37.4), (-70, -35.4), (-63, -32.4), (-55, -29.6), (-46, -31.5), (-37, -30), (-28, -27.5), (-19, -23.2), (-12.5, -20.6), (-4, -21.6), (6, -24.6), (17, -26)], 5)
    logs([(-3.6, -20.6), (1.6, -19.4)], 6)
    rill([(-13.6, -15.3), (-17.2, -17.4), (-20.6, -17.0), (-24.4, -19.6), (-28.6, -19.0), (-31.0, -20.6)], [0.42, 0.3, 0.26, 0.24, 0.3, 0.6], 3)
    patch('kora_c', -33.6, -21.4, 4.2, 3.0, 61, 0.115, 16, 0.3, jag=0.92)
    patch('wywar', -33.6, -21.4, 3.1, 2.1, 61, 0.165, 16, 0.3, 0.94, None, 0.05, 0.92)
    patch('wywar_c', -34.2, -21.7, 1.5, 0.9, 62, 0.21, 10, 0.3, 0.94, None, 0.04, 0.88)
    for k in range(5):
        a = k * 1.9
        ellipsoid('wywar', (-33.6 + 1.7 * math.cos(a), -21.4 + 1.1 * math.sin(a), G + 0.14), (0.3 + 0.08 * (k % 3),) * 2 + (0.16,), (0, 0, 0), 6, 4)


# ---------------------------------------------------------------- the drying house
SHED = (-33.6, -48.4)


def shed():
    """The drying house on the north shore: a platform on stakes, bent posts under one sweep of mossy roof; herbs in bunches, jars, a
    bench with a mortar, a crate."""
    X, Y = SHED
    rr = random.Random(14)
    F = G + 0.5
    x = X - 7.0
    while x < X + 6.8:
        w = rr.uniform(0.9, 1.3)
        box(rr.choice(('deski', 'deski2', 'deski3')), (x + w / 2, Y - 0.2 + rr.uniform(-0.15, 0.15), F - 0.16), (w - 0.07, 6.2, 0.32), (0, 0, rr.uniform(-0.02, 0.02)))
        x += w
    for dy in (-2.4, 2.2):
        beam('belki', (X - 7.1, Y + dy, F - 0.5), (X + 7.0, Y + dy, F - 0.52), 0.45)
        for dx in (-6.4, 0.2, 6.4):
            pole('pal', (X + dx, Y + dy, -2.2), (X + dx, Y + dy, F - 0.4), 0.34, 4)
    solid_box((X - 7.0, X + 7.0), (Y - 3.3, Y + 2.9), (F - 1.4, F))
    for dx in (-6.5, -0.2, 6.5):
        tube('belki', [(X + dx, Y + 2.3, F - 0.1), (X + dx + 0.5, Y + 2.6, F + 3.6), (X + dx * 0.95, Y + 2.2, F + 7.6)], [0.4, 0.34, 0.32], 5, 2, None, None, 0.1, dx, False)
        tube('belki', [(X + dx, Y - 2.7, F - 0.1), (X + dx - 0.3, Y - 2.9, F + 2.6), (X + dx * 0.97, Y - 2.6, F + 5.4)], [0.36, 0.32, 0.3], 5, 2, None, None, 0.1, dx + 1, False)
        solid_cyl(X + dx, Y + 2.35, 0.45, F, F + 6)
    beam('belki', (X - 7.2, Y + 2.25, F + 7.6), (X + 7.1, Y + 2.3, F + 7.8), 0.5)
    beam('belki', (X - 7.1, Y - 2.6, F + 5.3), (X + 7.0, Y - 2.6, F + 5.2), 0.5)
    # the roof: courses from the back's low eave up to a peak drawn out over the front
    nu, nv = 9, 6

    def pt(u, v):
        return Vector((X - 8.4 + 16.8 * u, Y - 4.3 + 8.4 * v - 0.5 * math.sin(math.pi * u), F + 4.7 + 4.6 * v ** 1.5 - 0.7 * math.sin(math.pi * u) * (0.4 + v) + 1.7 * abs(2 * u - 1) ** 3 * v))
    P = [[pt(i / nu, 1 - j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            a, b_, c, d = P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]
            n = (d - a).cross(b_ - a).normalized()
            n = n * (1 if n.z > 0 else -1)
            f = (d - a).normalized() * rr.uniform(0.05, 0.3)
            e0, e1 = d + n * rr.uniform(0.22, 0.4) + f, c + n * rr.uniform(0.22, 0.4) + f
            m = ('dach', 'dach2', 'dach', 'dach3')[int(rr.random() * 4)]
            face(m, [a + n * 0.05, b_ + n * 0.05, e1, e0], n)
            face('podbitka', [e0, e1, c + f, d + f], d - a)
            face('podbitka', [p - n * 0.3 for p in (a, b_, c, d)], -n)
            if i in (0, nu - 1):
                p, q, e = (a, d, e0) if i == 0 else (b_, c, e1)
                face('podbitka', [p + n * 0.05, e, q - n * 0.3, p - n * 0.3], (a - b_) if i == 0 else (b_ - a))
            if j == 0:
                face('podbitka', [a + n * 0.05, b_ + n * 0.05, b_ - n * 0.3, a - n * 0.3], a - d)
            if j == nv - 1:
                face('podbitka', [d + f, c + f, c - n * 0.3, d - n * 0.3], d - a)
    for i in range(nu):
        if i % 2 == 0:
            moss_rag(P[0][i].lerp(P[0][i + 1], 0.5) - Vector((0, 0, 0.1)), rr.uniform(0.9, 1.9), 90 + i, 'mech', 0.35)
    for k in range(4):
        q = P[1 + k % 3][1 + 2 * k]
        blob('mech', q + Vector((0, 0.1, 0.35)), (1.3, 1.0, 0.4), 640 + k, 11, 0.0, (0.45, 0, 0))
    # herbs in rows
    for i in range(12):
        dx = -6.0 + i * 1.08
        if abs(dx - 0.0) < 0.5:
            continue
        bunch((X + dx, Y + 2.28, F + 7.4), rr.uniform(1.5, 2.6), ('ziola', 'lawenda', 'ziola2', 'ziola')[(i * 3) % 4], i + 30)
    # shelves at the back
    for k, z in enumerate((F + 1.2, F + 2.7, F + 4.2)):
        box('deski3', (X - 3.2, Y - 2.35, z), (6.2, 1.0, 0.18))
        for i in range(6):
            if hsh(i, k, 3) < 0.16:
                continue
            jar((X - 5.8 + i * 1.05, Y - 2.3, z + 0.1), rr.uniform(0.95, 1.4) * (1.0 if k < 2 else 0.8), ('sloik', 'eliksir_b', 'sloik', 'eliksir_z', 'sloik', 'eliksir_f', 'sloik')[(i * 3 + k) % 7], i)
    for dx in (-6.35, -0.05):
        beam('belki', (X + dx, Y - 2.35, F), (X + dx, Y - 2.35, F + 5.0), 0.28, 0.95)
    solid_box((X - 6.5, X + 0.1), (Y - 2.9, Y - 1.8), (F, F + 5.2))
    # the bench: a split log, mortar, knife-cut roots, an open book
    box('deski3', (X + 3.5, Y - 1.9, F + 2.35), (5.0, 1.7, 0.3))
    for dx in (1.5, 5.5):
        box('belki', (X + dx, Y - 1.9, F + 1.1), (0.4, 1.4, 2.2))
    cyl('kamien', (X + 2.3, Y - 1.8, F + 2.5), 0.38, 0.65, 7, 0.55)
    beam('deski2', (X + 2.3, Y - 1.8, F + 2.9), (X + 2.65, Y - 1.6, F + 3.8), 0.2)
    for s in (-1, 1):
        hull('grzyb2', [(X + 4.0 + s * u, Y - 1.8 + v, F + 2.52 + w) for u, w in ((0.02, 0.0), (0.02, 0.14), (0.75, 0.0), (0.72, 0.09)) for v in (-0.5, 0.5)])
    for k in range(3):
        beam('ziola2', (X + 5.0 + 0.3 * k, Y - 2.2, F + 2.6), (X + 5.2 + 0.25 * k, Y - 1.4, F + 2.62), 0.2)
    solid_box((X + 0.9, X + 6.1), (Y - 2.8, Y - 1.0), (F, F + 2.5))
    lantern((X + 5.6, Y - 1.9, F + 2.5 + 0.7), 0.85)
    lantern_post(X - 9.0, Y + 3.6, 4.4, 3.0)


def cage(x, y, yaw, seed, s=1.0):
    """An empty wicker cage: hoops and bent rods under a knot, its door open, straw spilt before it."""
    z = ground(x, y)
    M = Matrix.Translation((x, y, z)) @ Euler((0, 0, yaw)).to_matrix().to_4x4()
    n = 7
    r, h = 1.75 * s, 3.4 * s
    P = lambda a, q, w: M @ Vector((q * math.cos(a), q * math.sin(a), w))
    cyl('deski2', (x, y, z - 0.35), r * 1.08, 0.6, 9)
    for k in range(n):
        a = math.tau * k / n
        if k not in (0,):
            for (q0, w0), (q1, w1) in (((r, 0.2), (r * 1.06, h * 0.55)), ((r * 1.06, h * 0.55), (r * 0.72, h * 0.88)), ((r * 0.72, h * 0.88), (0.1, h * 1.06))):
                pole('wiklina', P(a, q0, w0), P(a, q1, w1), 0.12 * s, 3)
        for q, w in ((r * 1.05, h * 0.4), (r * 0.76, h * 0.86)):
            if k in (n - 1, 0) and w < h * 0.5:
                continue
            pole('wiklina', P(a, q, w), P(a + math.tau / n, q, w), 0.11 * s, 3)
    pole('belki', M @ Vector((0, 0, h * 1.0)), M @ Vector((0, 0, h * 1.18)), 0.26 * s, 5)
    # the door swung open
    e = P(-math.tau / n, r * 1.04, 0)
    d = M.to_3x3() @ Vector((1, -0.45, 0)).normalized()
    for w in (0.35, h * 0.28, h * 0.54):
        beam('wiklina', e + Vector((0, 0, w)), e + d * 1.6 * s + Vector((0, 0, w)), 0.14 * s)
    for q in (0.0, 0.55, 1.1, 1.6):
        beam('wiklina', e + d * q * s + Vector((0, 0, 0.25)), e + d * q * s + Vector((0, 0, h * 0.6)), 0.14 * s)
    solid_cyl(x, y, r + 0.1, z - 0.5, z + h)


# ---------------------------------------------------------------- the Three Sisters
SISTERS = [   # x, y, looks at (degrees), scale, what she holds
    (51.6, -29.8, 171.0, 1.18, 'bowl'), (43.6, -10.0, 233.0, 0.95, 'staff'), (41.8, -42.0, 122.0, 0.95, 'cup')]


def sister_d(kind):
    def d(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        a = np.arctan2(y - 0.2, x)
        sway = 0.5 if kind == 'staff' else -0.4 if kind == 'cup' else 0.0
        robe = rz.chain(P, [(0, 0.2, -1.5), (0, 0.2, 2), (sway, 0.5, 8), (sway * 0.6, 0.4, 13.6)], [4.3, 3.7, 2.7, 2.35], 0.8)
        fold = np.cos(9 * a + 0.12 * z) + 0.5 * np.cos(15 * a - 0.2 * z)
        robe = robe - 0.3 * fold * np.clip((14 - z) / 9, 0, 1)
        # the train of the robe, lying out behind and to the sides
        robe = rz.smin(robe, rz.chain(P, [(sway, 0.8, 4), (0.4, 3.8, 0.8), (1.0, 5.6, -0.6)], [2.6, 1.7, 0.8], 0.5), 1.2)
        sh = rz.chain(P, [(-2.5, 0.2, 13.4), (0, 0.6, 14.4), (2.5, 0.2, 13.4)], [1.35, 1.8, 1.35], 0.5)
        f = rz.smin(robe, sh, 1.0)
        # the hood, its peak fallen back
        hood = rz.ball(P, (0, -1.7, 17.6), (2.35, 2.75, 2.85))
        hood = rz.smin(hood, rz.chain(P, [(0, -0.6, 19.2), (0.2, 1.4, 20.6), (0.6, 3.0, 19.9)], [1.7, 0.9, 0.25], 0.5), 0.9)
        hood = rz.smin(hood, rz.cone(P, (0, 0.2, 14), (0, -1.0, 17), 1.9, 2.0), 1.0)
        f = rz.smin(f, hood, 0.7)
        f = rz.cut(f, rz.ball(P, (0, -4.4, 17.1), (1.6, 2.5, 2.15)), 0.25)
        # her face in it: cheekbones, a hooked nose, a long chin
        face_ = rz.ball(P, (0, -2.1, 17.0), (1.35, 1.0, 1.9))
        face_ = rz.smin(face_, rz.cone(P, (0, -2.9, 17.7), (0, -4.3, 16.6), 0.42, 0.22), 0.25)
        face_ = rz.smin(face_, rz.cone(P, (0, -4.3, 16.6), (0, -4.2, 16.1), 0.22, 0.12), 0.1)
        face_ = rz.smin(face_, rz.cone(P, (0, -2.7, 15.7), (0, -3.7, 15.2), 0.6, 0.3), 0.3)
        face_ = rz.smin(face_, rz.chain(P, [(-1.0, -2.8, 17.9), (0, -3.0, 18.15), (1.0, -2.8, 17.9)], [0.28, 0.34, 0.28], 0.2), 0.2)
        f = np.minimum(f, face_)
        # sleeves and bony hands
        for s in (-1, 1):
            if kind == 'staff' and s > 0:
                el, ha, w = (3.7, -1.9, 11.2), (2.9, -4.6, 12.0), 1.05
            elif kind == 'staff':
                el, ha, w = (-3.1, -1.4, 10.4), (-0.6, -3.6, 9.6), 1.1
            else:
                el, ha, w = (s * 3.4, -1.8, 10.2), (s * 1.35, -4.7, 10.5), 1.1
            sl = rz.chain(P, [(s * 2.6, 0, 13.4), el, ha], [1.4, 1.35, w], 0.4)
            sl = rz.smin(sl, rz.cone(P, ha, (ha[0] * 1.15, ha[1] + 0.5, ha[2] - 2.6), 1.0, 0.35), 0.5)          # the sleeve's hanging mouth
            f = rz.smin(f, sl, 0.5)
            hx = np.array(ha) + ((0.15 if kind == 'staff' and s > 0 else -s * 0.25), -1.1, 0.1)
            f = np.minimum(f, rz.ball(P, hx, (0.62, 0.8, 0.5)))
            for k in range(3):
                b = np.array(hx) + (0.36 * (k - 1), -0.55, 0.05)
                f = np.minimum(f, rz.chain(P, [b, b + (0.05 * (k - 1), -0.7, 0.05), b + (0, -0.95, 0.5)], [0.24, 0.2, 0.13]))
        return f - 0.1 * rz.noise(P, 1.2, 4)
    return d


def stone_skin(c, n, op):
    if n[2] > 0.5 and hsh(round(c[0]), round(c[1]), 5) < 0.72 and c[2] > 1:
        return 'mech' if hsh(c[0], c[2]) < 0.5 else 'mech2'
    if op < 0.62 or n[2] < -0.6:
        return 'posag_c'
    if op > 1.05:
        return 'posag_j'
    return 'posag'


def bowl(M, c, r, m='wywar'):
    """A wide shallow bowl of black iron, the brew in it to the brim."""
    n = 10
    prof = [(0.35, -0.95), (0.8, -0.75), (r * 0.8, -0.3), (r, 0.3), (r * 0.84, 0.3), (r * 0.78, 0.12)]
    R_ = [[M @ Vector((c[0] + q * math.cos(math.tau * k / n), c[1] + q * math.sin(math.tau * k / n), c[2] + z)) for k in range(n)] for q, z in prof]
    mid = M @ Vector((c[0], c[1], c[2] + 0.3))
    for i in range(5):
        for k in range(n):
            f = [R_[i][k], R_[i][(k + 1) % n], R_[i + 1][(k + 1) % n], R_[i + 1][k]]
            o = sum(f, Vector()) / 4 - mid
            face('kociol', f, Vector((0, 0, 1)) if i == 3 else -o if i == 4 else o)
    face('kociol', R_[0], (0, 0, -1))
    face(m, R_[5], (0, 0, 1))
    return mid


def flames(p, s, seed, m='wywar'):
    for k in range(4):
        a = k * 1.7 + seed
        r = 0.42 * s * (k > 0)
        b = Vector(p) + Vector((r * math.cos(a), r * math.sin(a), 0))
        hull(m, [b + Vector((0.34 * s * math.cos(t), 0.34 * s * math.sin(t), 0)) for t in (0.3, 1.87, 3.44, 5.0)] + [b + Vector((0.4 * s * math.cos(t), 0.4 * s * math.sin(t), 0.5 * s)) for t in (1.1, 2.7, 4.2, 5.8)] +
             [b + Vector((0.15 * s * math.cos(a), 0.15 * s * math.sin(a), (1.9 - 0.35 * k) * s))])


def sisters():
    for i, (x, y, a, s, kind) in enumerate(SISTERS):
        z = min(ground(x + q * math.cos(k * 0.785), y + q * math.sin(k * 0.785)) for k in range(8) for q in (0, 3.4)) - 0.2
        M = Matrix.Translation((x, y, z)) @ Euler((0, 0, math.radians(a + 90))).to_matrix().to_4x4() @ Matrix.Scale(s, 4)
        sculpt(sister_d(kind), (-7, -9, -1.2), (7, 8, 22.5), 0.36, 1080, stone_skin, M)
        for e in (-1, 1):                         # her eyes: two dim slits
            hull('wywar', [M @ Vector((e * 0.52 + u, -3.12 + v, 17.45 + w)) for u in (-0.24, 0.24) for v in (0, 0.3) for w in (-0.09 + 0.1 * e * u * 4, 0.11 + 0.1 * e * u * 4)])
        ang = math.radians(a)
        solid_cyl(x, y, 3.8 * s, z - 1, z + 14 * s)
        # roots of the marsh climb her hem
        for k in range(4):
            b = ang + math.pi * (0.55 + 0.3 * k)
            u = Vector((math.cos(b), math.sin(b), 0))
            v = Vector((-u.y, u.x, 0))
            c = Vector((x, y, z))
            q = c + u * 6.4 * s
            tube('kora', [Vector((q.x, q.y, ground(q.x, q.y) - 0.5)), c + u * 4.6 * s + v * 0.8 + Vector((0, 0, 1.0 * s)), c + u * 3.5 * s + v * 1.8 + Vector((0, 0, 3.4 * s)), c + u * 2.7 * s + v * 2.6 + Vector((0, 0, 5.6 * s))], [0.3 * s, 0.55 * s, 0.42 * s, 0.12 * s], 5, 2, 'mech', None, 0.12, i * 7 + k)
        if kind == 'bowl':
            mid = bowl(M, (0, -6.1, 10.75), 1.95)
            # the brew runs over the bowl's lip down into the ring of the floor
            L = Vector((math.cos(ang), math.sin(ang), 0))
            S = Vector((-L.y, L.x, 0))
            top = mid + L * 2.0 * s
            Q = [mid + L * 1.4 * s + Vector((0, 0, -0.1)), top + Vector((0, 0, 0.08)), top + L * 0.45 + Vector((0, 0, -0.7)), top + L * 0.62 + Vector((0, 0, -3.2)), top + L * 0.7 + Vector((0, 0, -6.5)), Vector((top.x + L.x * 0.75, top.y + L.y * 0.75, G + 0.1))]
            W_ = [0.7, 0.75, 0.6, 0.42, 0.36, 0.5]
            for (p, w), (q, v) in zip(zip(Q, W_), list(zip(Q, W_))[1:]):
                for o in (1, -1):                 # a three-sided cord of it
                    f = [p + S * w * o, p + L * 0.3, q + L * 0.3, q + S * v * o]
                    face('wywar', f, L + S * o)
                face('wywar', [p + S * w, p - S * w, q - S * v, q + S * v], -L)
            POUR.append((Q[-1].x, Q[-1].y))
        elif kind == 'cup':
            mid = bowl(M, (0, -6.7, 10.7), 1.7, 'zar')
            flames(mid + Vector((0, 0, -0.2)), 1.05, 2.0, 'plomyk')
        else:
            p0, p1 = M @ Vector((3.05, -5.6, -0.6)), M @ Vector((3.2, -5.6, 16.4))
            tube('kora', [p0, p0.lerp(p1, 0.35) + Vector((0.2, 0.1, 0)), p0.lerp(p1, 0.7) - Vector((0.15, 0.1, 0)), p1], [0.34, 0.3, 0.27, 0.24], 5, 2, None, None, 0.12, 2.2, False)
            q = p1
            for k in range(3):                    # the staff's fork grips a lantern
                b = math.tau * k / 3
                u = Vector((math.cos(b), math.sin(b), 0))
                tube('kora', [q - Vector((0, 0, 0.4)), q + u * 1.05 + Vector((0, 0, 0.7)), q + u * 0.95 + Vector((0, 0, 1.9)), q + u * 0.35 + Vector((0, 0, 2.7))], [0.24, 0.2, 0.15, 0.06], 4, 1, None, None, 0.05, k)
            lantern(tuple(q + Vector((0, 0, 0.75))), 1.05)
            solid_cyl(p0.x, p0.y, 0.5, z, z + 14)


POUR = []


def ring_seg(m, r0, r1, a0, a1, n, h, lip=0.0):
    x, y = ELITE[0], ELITE[1]
    for i in range(n):
        b0, b1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        face(m, [Vector((x + r * math.cos(b), y + r * math.sin(b), G + h)) for r, b in ((r0, b0), (r1, b0), (r1, b1), (r0, b1))], (0, 0, 1))


def elite_floor():
    """The Sisters' floor: worn slabs in three rings round a dark middle, between them the groove the brew runs in."""
    rr = random.Random(55)
    x, y, r = ELITE
    patch('bloto', x, y, r + 1.6, r + 1.2, 71, 0.07, 24, 0, 0.93)
    for r0, r1, n, seed in ((0.9, 5.7, 7, 1), (7.3, 10.4, 15, 2), (10.55, 13.1, 20, 3)):
        a = seed * 0.7
        for k in range(n):
            w = math.tau / n * rr.uniform(0.94, 1.06)
            if hsh(k, seed, 2) < (0.0 if seed < 3 else 0.2):
                a += math.tau / n
                continue
            g = 0.13 / ((r0 + r1) / 2)
            m = ('plyta', 'plyta2', 'plyta', 'posag_c')[int(hsh(k, seed) * 4)]
            q0, q1 = r0 + rr.uniform(0, 0.12), r1 - rr.uniform(0, 0.3 if seed < 3 else 0.7)
            z = G + 0.15 + rr.uniform(0, 0.05)
            C = [(q0, a + g * (1 if seed > 1 else 2)), (q1, a + g), (q1 * 1.012, a + math.pi / n), (q1, a + math.tau / n - g), (q0, a + math.tau / n - g * (1 if seed > 1 else 2))]
            T = [Vector((x + p * math.cos(b), y + p * math.sin(b), z)) for p, b in C]
            face(m, T, (0, 0, 1))
            mid = sum(T, Vector()) / 5
            for i in range(5):
                p, q = T[i], T[(i + 1) % 5]
                face('posag_c', [p, q, q - Vector((0, 0, 0.16)), p - Vector((0, 0, 0.16))], (p + q) / 2 - mid)
            a += math.tau / n
    ring_seg('posag_c', 5.75, 7.25, 0, math.tau, 28, 0.11)
    ring_seg('wywar', 6.15, 6.85, 0, math.tau, 32, 0.155)
    cyl('posag_c', (x, y, G - 0.2), 0.95, 0.38, 9)
    # the feed from under the Sister's bowl
    if POUR:
        p = POUR[0]
        rill([(p[0] + 0.9, p[1] - 0.2), (p[0], p[1]), (x + 9.0, y - 1.8), (x + 6.6, y - 0.6)], [0.8, 0.6, 0.32, 0.32], 8, h=0.24)


def candles(x, y, seed, n=4):
    """Fat candles of old wax on a stump."""
    z = ground(x, y)
    cyl('kora', (x, y, z - 0.4), 1.15, 1.5, 7, 1.0)
    cyl('sloj', (x, y, z + 1.09), 0.86, 0.07, 7)
    for k in range(n):
        a = k * 2.3 + seed
        h = 0.55 + 0.6 * hsh(seed, k)
        px, py = x + 0.48 * math.cos(a), y + 0.48 * math.sin(a)
        cyl('kosc', (px, py, z + 1.1), 0.24, h, 4, 0.19)
        hull('plomyk', [(px + 0.1 * math.cos(t), py + 0.1 * math.sin(t), z + 1.12 + h) for t in (0, 2.1, 4.2)] + [(px, py, z + 1.6 + h)])
    solid_cyl(x, y, 1.0, z - 0.5, z + 1.2)


# ---------------------------------------------------------------- water, reeds, small things
def water():
    """The marsh's black skin just over the water, under the banks where the land begins; duckweed on it."""
    q = 3.0
    xs = np.arange(-74, 40, q)
    ys = np.arange(-72, 22, q)
    ok = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            ok[(i, j)] = min(ground(x + a * q, y + b * q) for a in (0, 0.5, 1) for b in (0, 0.5, 1)) < 0.35
    done = set()
    for i in range(len(xs)):                        # long strips, few faces
        j = 0
        while j < len(ys):
            if ok[(i, j)]:
                k = j
                while k + 1 < len(ys) and ok[(i, k + 1)]:
                    k += 1
                x0, x1, y0, y1 = xs[i], xs[i] + q, ys[j], ys[k] + q
                face('czarna_woda', [(x0, y0, 0.14), (x1, y0, 0.14), (x1, y1, 0.14), (x0, y1, 0.14)], (0, 0, 1))
                j = k + 1
            else:
                j += 1
    rr = random.Random(19)
    n = 0
    for _ in range(900):
        x, y = rr.uniform(-60, 20), rr.uniform(-62, 16)
        if ground(x, y) > -0.35 or n > 46:
            continue
        s = rr.uniform(0.6, 2.0)
        k = 7
        t = rr.uniform(0, 6)
        face('rzesa', [Vector((x + s * rr.uniform(0.7, 1.1) * math.cos(t + math.tau * i / k), y + 0.75 * s * rr.uniform(0.7, 1.1) * math.sin(t + math.tau * i / k), 0.2 + 0.0008 * n)) for i in range(k)], (0, 0, 1))
        n += 1


def reeds():
    rr = random.Random(20)
    n = 0
    for _ in range(2500):
        x, y = rr.uniform(-60, 30), rr.uniform(-62, 14)
        g = ground(x, y)
        if not -0.7 < g < 0.55 or n >= 26:
            continue
        if math.hypot(x - PLAZA[0], y - PLAZA[1]) < 19.5 or math.hypot(x - ELITE[0], y - ELITE[1]) < 15 or (x > 0 and x < 6 and y > -18 and y < -6):
            continue
        n += 1
        for k in range(rr.randint(4, 6)):
            px, py = x + rr.uniform(-1.1, 1.1), y + rr.uniform(-1.1, 1.1)
            h = rr.uniform(2.4, 5.0)
            d = Vector((rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8), 0))
            b = Vector((px, py, -0.6))
            a = rr.uniform(0, 6)
            u = Vector((math.cos(a), math.sin(a), 0)) * 0.16
            v = Vector((-u.y, u.x, 0))
            A = [b + u, b - u * 0.6 + v, b - u * 0.6 - v]
            t = b + d + Vector((0, 0, h))
            for i in range(3):
                f = [A[i], A[(i + 1) % 3], t]
                face('trzcina', f, sum(f, Vector()) / 3 - b.lerp(t, 0.33))
            if k % 3 == 0:
                e = (t - b).normalized()
                pole('palka', t - e * 1.5, t - e * 0.5, 0.18, 3)


def toadstools(x, y, seed, n=4):
    rr = random.Random(seed)
    z = ground(x, y)
    for k in range(n):
        a = rr.uniform(0, 6.28)
        px, py, s = x + rr.uniform(0.2, 1.2) * math.cos(a), y + rr.uniform(0.2, 1.2) * math.sin(a), rr.uniform(0.45, 0.95)
        cyl('grzyb2', (px, py, z - 0.2), 0.16 * s, 0.2 + 1.1 * s, 3, 0.12 * s)
        cyl('grzyb', (px, py, z + 0.95 * s), 0.85 * s, 0.5 * s, 6, 0.0, (rr.uniform(-.2, .2), rr.uniform(-.2, .2), 0))


def small():
    cage(-18.6, -40.6, 1.9, 1, 1.05)
    cage(-51.4, -44.0, 0.9, 3, 0.95)
    for i, (x, y, n) in enumerate(((-14.6, -8.6, 4), (-49.6, -12.6, 3), (22.0, -9.8, 3), (-46.2, -46.2, 3), (48.6, -18.6, 3), (-26.4, -6.4, 3))):
        toadstools(x, y, 50 + i, n)
    for i, (x, y) in enumerate(((47.6, -20.2), (47.4, -36.4), (22.6, -39.8), (22.8, -12.0))):
        candles(x, y, i + 0.5)
    lantern_post(17.0, -14.8, 4.8, 4.0)
    lantern_post(17.4, -37.0, 5.2, 5.0)
    lantern_post(-17.6, -9.0, 4.6, 6.0)
    # a crate and a barrel of black water by the steps
    z = ground(8.2, -14.4)
    cyl('deski2', (8.4, -14.4, z - 0.2), 0.95, 1.4, 9, 1.12)
    cyl('deski', (8.4, -14.4, z + 1.2), 1.12, 1.35, 9, 0.95)
    for h in (0.45, 1.2, 1.95):
        cyl('metal', (8.4, -14.4, z + h), 1.13 if h == 1.2 else 1.08, 0.16, 9)
    cyl('czarna_woda', (8.4, -14.4, z + 2.5), 0.84, 0.08, 9)
    solid_cyl(8.4, -14.4, 1.1, z - 0.5, z + 2.6)


def walkway():
    """The boardwalk over the ponds to the north shore: loose planks, bent posts, a rope, lanterns."""
    rr = random.Random(91)
    path = [Vector(p) for p in WALK]
    z = 1.35
    pts = []
    for i in range(len(path) - 1):
        a, b_ = path[i], path[i + 1]
        n = int((b_ - a).length / 1.05)
        pts += [a.lerp(b_, k / n) for k in range(n)]
    pts.append(path[-1])
    for k, p in enumerate(pts[:-1]):
        d = (pts[k + 1] - p).normalized()
        ang = math.atan2(d.y, d.x) - math.pi / 2
        if k in (14, 29):
            continue                               # missing planks
        box(('deski3', 'deski', 'deski2')[k % 3], (p.x + rr.uniform(-0.2, 0.2), p.y, z - 0.11 + rr.uniform(-0.08, 0.06)),
            (4.0 + rr.uniform(-0.3, 0.5), 0.88, 0.24), (rr.uniform(-0.05, 0.05), rr.uniform(-0.04, 0.04), ang + rr.uniform(-0.09, 0.09)))
    prev = None
    for k in range(0, len(pts) - 4, 5):
        a, b_ = pts[k], pts[min(k + 5, len(pts) - 1)]
        d = (b_ - a).normalized()
        nrm = Vector((-d.y, d.x))
        for s in (-1, 1):
            pa, pb = a + nrm * s * 1.5, b_ + nrm * s * 1.5
            beam('belki', (pa.x, pa.y, z - 0.42), (pb.x, pb.y, z - 0.42), 0.35)
            q = a + nrm * s * 2.15
            h = 2.6 if s < 0 else 0.3 + 0.6 * hsh(k)
            pole('pal', (q.x, q.y, -2.2), (q.x + rr.uniform(-0.2, 0.2), q.y, z + h), 0.3, 4, 0.24)
        q = a - nrm * 2.15
        top = Vector((q.x, q.y, z + 2.3))
        if prev is not None:
            mid = prev.lerp(top, 0.5) + Vector((0, 0, -0.5))
            beam('sznur', prev, mid, 0.12)
            beam('sznur', mid, top, 0.12)
        prev = top
    for a, b_ in zip(WALK, WALK[1:]):
        L = math.hypot(b_[0] - a[0], b_[1] - a[1])
        cx, cy = (a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2
        solid_box((cx - L / 2 - 0.5, cx + L / 2 + 0.5), (cy - 2.0, cy + 2.0), (z - 0.5, z), math.degrees(math.atan2(b_[1] - a[1], b_[0] - a[0])))
    lantern_post(-7.4, -43.4, 5.8, 7.0, z=0.6)
    lantern_post(-10.4, -56.0, 5.4, 9.0)


WALK = [(-5.0, -64.0), (-6.5, -50.0), (-1.5, -38.0), (0.8, -30.0), (0.5, -23.5)]


# ---------------------------------------------------------------- scene
def material(name, hexc):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = 0.88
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
        key = mname.split(':')[-1]
        me.materials.append(material(key, pal[key]))
        ob = bpy.data.objects.new(prefix + mname, me)
        coll.objects.link(ob)
        objs.append(ob)
    return objs


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def cull_hidden(far=14.0, rays=36):
    """Take away the faces nobody can see: planks' backs, ends inside another beam. A face stays if any ray from it runs `far`
    studs without meeting another part."""
    from mathutils.bvhtree import BVHTree
    vs, ps = [], []
    for m, b in BM.items():
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) == 4])       # (a bent quad would hide itself)
        b.normal_update()
        for f in b.faces:
            ps.append(list(range(len(vs), len(vs) + len(f.verts))))
            vs += [v.co.copy() for v in f.verts]
    xs, ys = range(-70, 62, 4), range(-72, 28, 4)       # the game's ground
    at = len(vs)
    vs += [Vector((x, y, ground(x, y) - 0.1)) for x in xs for y in ys]
    n = len(ys)
    ps += [[at + i * n + j, at + (i + 1) * n + j, at + (i + 1) * n + j + 1, at + i * n + j + 1] for i in range(len(xs) - 1) for j in range(n - 1)]
    tree = BVHTree.FromPolygons(vs, ps)
    dirs = []
    for k in range(rays * 2):
        z = 1 - (2 * k + 1) / (rays * 2)
        dirs.append(Vector((math.sqrt(1 - z * z) * math.cos(k * 2.39996), math.sqrt(1 - z * z) * math.sin(k * 2.39996), z)))

    def seen(f):
        c = f.calc_center_median()
        vv = [v.co for v in f.verts]
        for p in [c] + [c.lerp(q, t) for t in (0.9, 0.5) for q in vv + [(a + b) / 2 for a, b in zip(vv, vv[1:] + vv[:1])]]:
            o = p + f.normal * 0.012
            for d in dirs:
                if d.dot(f.normal) > 0.04 and tree.ray_cast(o, d, far)[0] is None:
                    return True
        return False
    gone = 0
    for m, b in BM.items():
        if m not in ('ciemno', 'czarna_woda'):
            dead = [f for f in b.faces if not seen(f)]
            gone += sum(len(f.verts) - 2 for f in dead)
            bmesh.ops.delete(b, geom=dead, context='FACES')
    return gone


def build_scene():
    global WARP, SMOKE_BASE
    WARP = None
    willow()
    WARP = lean
    roof()
    WARP = None
    house()
    deck()
    SMOKE_BASE = chimney()
    porch()
    tower()
    cauldron()
    rim()
    gate()
    plaza_floor()
    shed()
    sisters()
    elite_floor()
    water()
    reeds()
    small()
    walkway()
    for b in BM.values():
        b.normal_update()
    n = zbedne.cull(list(BM.values()), ground, 0.45)
    m = cull_hidden()
    print('CULLED', n, m)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('chata_wiedzmy')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'chata_', PAL, model)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'MATERIALS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)], 'SOLIDS', len(SOLIDS))
    for o in sorted(objs, key=lambda o: -tris([o]))[:22]:
        print('  ', o.name, tris([o]))
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(arg('--out', HERE), VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb), 'SMOKE_BASE', tuple(round(c, 1) for c in SMOKE_BASE), 'POUR', POUR)


if __name__ == '__main__':
    main()
