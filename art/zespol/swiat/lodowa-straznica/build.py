"""Lodowa Strażnica v01 (swiat.lodowa-straznica): half-ruined mountain fortress of the old northern guard on a snowy
ridge, Lodowe Szczyty (lvl 70-100).

One clear subject: a squat grey-stone keep with a snow-laden slate roof (its right end fallen in, bare rafters), one
intact round tower with a conical roof and a teal pennant, one collapsed round tower broken open, a thick curtain wall
with a breach, and in front a gatehouse with a half-raised iron portcullis (passage 17 wide, 14.5 clear under the
spikes). Snow on every ledge, icicles under every ledge. Beside the keep a rock crag with a frozen waterfall ending in a
frozen pool. The last defenders camp here: braziers at the gate, a campfire with a canvas lean-to in the courtyard,
lit windows in the keep and the tower, a weapon rack and frozen supply crates by the gate. Tattered dark-teal banners
with an invented white bear over three peaks. Cyan glowing ice crystals grow through the cracks.

Units: 1 Blender unit = 1 stud. Origin = road centre at the outer gate face, courtyard level. Players come up the
ridge road from -Y (front faces -Y). Blender Z up, GLB Y up. One mesh per material, named straz_<material>.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb, <ver>_1.png (approach up the ridge road), <ver>_2.png (3/4 from above), <ver>_3.png (player height
at the gate, 5-stud figure). Ridge, road, pines, peaks and figure are render-only.
"""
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
import rzezba as rzb  # noqa: E402

VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    # stone: warm grey (style C stone #8E8C88/#A7A49D), so it is not a blue-white blob
    'k_mid': '#8A8885', 'k_light': '#A9A59E', 'k_dark': '#5C5A58', 'k_v': '#958D84', 'fuga': '#3E3A36',
    'skala': '#626973', 'skala2': '#757C86',
    'snieg': '#E4EAF1', 'lod': '#A9D6EA', 'lod2': '#6EA7C4', 'lod_blask': '#7FE8FF',
    'drewno': '#5C3E27', 'deski': '#7C5636', 'belki': '#3C281A', 'dach': '#474650', 'listwy': '#34333B',
    'metal': '#2B2B30', 'mosiadz': '#B08A4A', 'sztandar': '#1A4E58', 'herb': '#ECE8DC', 'plotno': '#8E7B5C',
    'futro': '#6B5A48', 'ogien': '#FFB35C', 'plomien': '#FF7A1F', 'okno': '#F4B862', 'szczelina': '#14161E',
    'posag': '#ADA99F', 'zbroja': '#74839A', 'zbroja2': '#434E60',   # v02: the frozen knights' steel
}
EMIT = {'ogien': 1.6, 'plomien': 0.9, 'okno': 1.5, 'lod_blask': 2.2}
ROUGH = {'metal': 0.45, 'mosiadz': 0.4, 'zbroja': 0.45, 'zbroja2': 0.5, 'sztandar': 0.9, 'lod': 0.25, 'lod2': 0.3, 'snieg': 0.75}
CTX = {'c_snow': '#DDE4EE', 'c_snow2': '#C9D3E0', 'c_rock': '#615A53', 'c_rock2': '#4F4A45', 'c_road': '#8A8075',
       'c_road2': '#776E64', 'c_pine': '#22402D', 'c_pine2': '#294A35', 'c_trunk': '#3A2D22', 'c_far': '#3A4660',
       'c_far2': '#465373', 'c_man': '#C22A22', 'c_man2': '#7A4A2E'}

R = random.Random(20261217)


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
            b.faces.new([mp[v] for v in f.verts]).smooth = f.smooth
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
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def block(m, c, s, back):
    """a box without the face it leans on: back = its outward direction there (axis, sign)"""
    ax, sg = back
    h = [q / 2 for q in s]
    P = [Vector((c[0] + a * h[0], c[1] + b * h[1], c[2] + d * h[2])) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    b_ = bmesh.new()
    vs = [b_.verts.new(p) for p in P]
    for k, f in (((0, -1), (0, 1, 3, 2)), ((0, 1), (4, 6, 7, 5)), ((1, -1), (0, 4, 5, 1)), ((1, 1), (2, 3, 7, 6)), ((2, -1), (0, 2, 6, 4)), ((2, 1), (1, 5, 7, 3))):
        if k != (ax, sg):
            b_.faces.new([vs[i] for i in f])
    merge(b_, m)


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


def beam(m, a, b_, t, w=None):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4()
    pts = [(sx * w / 2, sy * t / 2, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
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


def prism(m, pts2, depth, M, back=True):
    """Flat shape from a 2D outline in local XZ, depth along local Y (centred). Outline may be concave."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if not back:   # (what lies on a wall or a cloth)
        bmesh.ops.delete(b, geom=[f for f in b.faces if all(v.co.y > depth / 2 - 1e-5 for v in f.verts)], context='FACES_ONLY')
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


def rock(m, c, s, seed, n=13, flat=0.0):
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


LIGHTS = []   # (pos, watts, colour)


# ---------------------------------------------------------------- small kit
def icicles(a, b, z, seed, n=None, lmax=3.2, out=None):
    """A fringe of icicles hanging from z along the segment a->b (xy). out = xy offset added to each."""
    rr = random.Random(seed)
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    L = (b - a).length
    n = n or max(2, int(L / 1.55))
    for i in range(n):
        t = (i + rr.uniform(0.15, 0.85)) / n
        p = a + (b - a) * t
        if out:
            p += Vector((out[0], out[1], 0))
        ln = rr.uniform(0.6, lmax) * (1.0 if rr.random() < 0.8 else 0.5)
        r = rr.uniform(0.22, 0.42) * (0.6 + ln / lmax * 0.5)
        b_ = bmesh.new()   # (three faces: the top hides in the ledge)
        q = [b_.verts.new((p.x + r * math.cos(k * 2.1 + 0.3), p.y + r * math.sin(k * 2.1 + 0.3), z)) for k in range(3)] + [b_.verts.new((p.x, p.y, z - ln))]
        for k in range(3):
            b_.faces.new((q[(k + 1) % 3], q[k], q[3]))
        merge(b_, 'lod')


def snowcap(x0, x1, y0, y1, z, t=0.55, over=0.25, seed=0):
    """A soft snow slab on a ledge: bevelled top, slightly overhanging."""
    rr = random.Random(seed)
    o, tt = over, t * rr.uniform(0.8, 1.2)
    hull('snieg', [(x0 - o, y0 - o, z), (x1 + o, y0 - o, z), (x1 + o, y1 + o, z), (x0 - o, y1 + o, z),
                   (x0 + 0.1, y0 + 0.1, z + tt), (x1 - 0.1, y0 + 0.1, z + tt), (x1 - 0.1, y1 - 0.1, z + tt),
                   (x0 + 0.1, y1 - 0.1, z + tt)])


def crystal(c, h, seed, tilt=0.5, n=3, glow=True):
    """A cluster of glowing ice crystals (5-sided spikes) growing out of a crack."""
    rr = random.Random(seed)
    for k in range(n):
        hh = h * (1.0 if k == 0 else rr.uniform(0.45, 0.75))
        r = hh * rr.uniform(0.12, 0.17)
        rot = (rr.uniform(-tilt, tilt), rr.uniform(-tilt, tilt), rr.uniform(0, 6.28))
        M = mtx(c, rot)
        pts = []
        for i in range(5):
            a = 2 * math.pi * i / 5
            pts += [(r * math.cos(a), r * math.sin(a), -0.6), (r * math.cos(a), r * math.sin(a), hh * 0.72)]
        pts.append((0, 0, hh))
        hull('lod_blask' if glow else 'lod', pts, M)
    LIGHTS.append((Vector(c) + Vector((0, 0, h * 0.5)), 60 * h, (0.45, 0.85, 1.0)))


def masonry(axis, fixed, out, u0, u1, z0, z1, n, seed, skip=()):
    """Raised stone blocks on a flat face. axis 'x': face normal along Y at y=fixed; 'y': normal along X at x=fixed."""
    rr = random.Random(seed)
    for _ in range(n):
        w = rr.uniform(1.8, 3.4)
        hgt = rr.choice((1.2, 1.4, 1.6))
        u = rr.uniform(u0 + w / 2 + 0.3, u1 - w / 2 - 0.3)
        z = z0 + 0.8 + round(rr.uniform(0, z1 - z0 - 1.6) / 1.5) * 1.5
        if any(a0 - w / 2 < u < a1 + w / 2 and b0 - 0.8 < z < b1 + 0.8 for a0, a1, b0, b1 in skip):
            continue
        m = rr.choice(('k_light', 'k_light', 'k_v', 'k_dark'))
        d = rr.uniform(0.14, 0.26)
        if axis == 'x':
            block(m, (u, fixed + out * d / 2, z), (w, d, hgt), (1, -out))
        else:
            block(m, (fixed + out * d / 2, u, z), (d, w, hgt), (0, -out))


def masonry_round(cx, cy, r, z0, z1, n, seed, a0=-math.pi, a1=0.3):
    rr = random.Random(seed)
    for _ in range(n):
        a = rr.uniform(a0, a1)
        z = z0 + 0.8 + round(rr.uniform(0, z1 - z0 - 1.6) / 1.5) * 1.5
        w = rr.uniform(1.8, 3.0)
        d = rr.uniform(0.14, 0.26)
        m = rr.choice(('k_light', 'k_light', 'k_v', 'k_dark'))
        box(m, (cx + (r + d / 2 - 0.05) * math.cos(a), cy + (r + d / 2 - 0.05) * math.sin(a), z),
            (d, w, rr.choice((1.2, 1.4))), (0, 0, a))


def quoins(cx, cy, z0, z1, sx, sy, seed):
    rr = random.Random(seed)
    z, i = z0, 0
    while z < z1 - 0.6:
        hgt = min(1.6, z1 - z)
        lx, ly = (2.8, 1.6) if i % 2 == 0 else (1.6, 2.8)
        m = 'k_light' if rr.random() < 0.85 else 'k_v'
        box(m, (cx - sx * (lx / 2 - 0.3), cy - sy * (ly / 2 - 0.3), z + hgt / 2), (lx, ly, hgt - 0.12))
        z += hgt
        i += 1


def merlons(x0, x1, y0, y1, z, axis='x', w=2.2, gap=1.5, h=2.6, seed=0, broken=()):
    """Battlement along a wall top; axis 'x' runs along X. broken: (u0,u1) ranges with no merlons."""
    rr = random.Random(seed)
    if axis == 'x':
        u0, u1 = x0, x1
    else:
        u0, u1 = y0, y1
    L = u1 - u0
    k = max(1, int((L + gap) / (w + gap)))
    step = (L - w) / max(1, k - 1) if k > 1 else 0
    for i in range(k):
        u = u0 + w / 2 + i * step
        if any(b0 < u < b1 for b0, b1 in broken):
            continue
        hh = h * (1.0 if rr.random() > 0.15 else rr.uniform(0.45, 0.7))
        m = 'k_mid' if rr.random() > 0.3 else 'k_v'
        if axis == 'x':
            boxr(m, u - w / 2, u + w / 2, y0, y1, z, z + hh)
            snowcap(u - w / 2, u + w / 2, y0, y1, z + hh, 0.5, 0.18, seed + i)
        else:
            boxr(m, x0, x1, u - w / 2, u + w / 2, z, z + hh)
            snowcap(x0, x1, u - w / 2, u + w / 2, z + hh, 0.5, 0.18, seed + i)


def lit_window(c, face, w=2.0, h=3.0, lamp=True):
    """Deep-set warm window: dark reveal, glowing panes behind upright bars, stone surround, snowy sill."""
    nx, ny = face
    rot = (0, 0, 0) if ny else (0, 0, math.pi / 2)
    off = Vector((nx, ny, 0))
    C = Vector(c)
    box('okno', C + off * 0.05, (w, 0.3, h), rot)
    for du in (-w / 6, w / 6):   # (upright bars only: a mullion with a transom reads as a cross)
        box('belki', C + off * 0.22 + (Vector((du, 0, 0)) if ny else Vector((0, du, 0))), (0.2, 0.2, h), rot)
    for du in (-1, 1):
        d = Vector((du * (w / 2 + 0.35), 0, 0)) if ny else Vector((0, du * (w / 2 + 0.35), 0))
        box('k_light', C + d + off * 0.2, (0.7, 0.45, h + 0.5), rot)
    # round head of 5 voussoirs
    for i in range(5):
        a = math.pi * (i + 0.5) / 5
        r = w / 2 + 0.35
        du, dz = r * math.cos(a), h / 2 + r * math.sin(a) * 0.8
        d = Vector((du, 0, dz)) if ny else Vector((0, du, dz))
        box('k_light', C + d + off * 0.22, (0.75, 0.45, 0.8), (0, -(a - math.pi / 2), 0))
    box('szczelina', C + off * 0.04 + Vector((0, 0, h / 2 + 0.4)), (w, 0.3, 0.8), rot)
    sill = C + off * 0.45 + Vector((0, 0, -h / 2 - 0.25))
    box('k_dark', sill, (w + 1.3, 0.9, 0.45), rot)
    sw = Vector((w + 1.1, 0.8, 0)) if ny else Vector((0.8, w + 1.1, 0))
    snowcap(sill.x - sw.x / 2, sill.x + sw.x / 2, sill.y - sw.y / 2, sill.y + sw.y / 2, sill.z + 0.22, 0.35, 0.05)
    icicles((sill.x - sw.x / 2, sill.y - sw.y / 2 * 0) if ny else (sill.x, sill.y - sw.y / 2),
            (sill.x + sw.x / 2, sill.y) if ny else (sill.x, sill.y + sw.y / 2), sill.z - 0.22, int(c[0] * 13 + c[2]),
            3, 1.6, (ny * 0 + nx * 0.3, ny * 0.3))
    if lamp:
        LIGHTS.append((C + off * 1.6, 220, (1.0, 0.66, 0.34)))


def slit(c, face, h=3.0):
    nx, ny = face
    x, y, z = c
    rot = (0, 0, 0) if ny else (0, 0, math.pi / 2)
    off = Vector((nx, ny, 0)) * 0.12
    box('szczelina', Vector(c) + off, (0.5, 0.25, h), rot)
    for dz in (-h / 2 - 0.35, h / 2 + 0.35):
        box('k_light', Vector((x, y, z + dz)) + off * 1.6, (1.9, 0.35, 0.7), rot)
    snowcap(x - 0.95 if ny else x - 0.3 + nx * 0.2, x + 0.95 if ny else x + 0.3 + nx * 0.2,
            y - 0.3 + ny * 0.2 if ny else y - 0.95, y + 0.3 + ny * 0.2 if ny else y + 0.95, z - h / 2, 0.25, 0.02)


# ---------------------------------------------------------------- heraldry: white bear over three peaks
BEAR = [(-0.50, 0.04), (-0.47, 0.10), (-0.40, 0.15), (-0.37, 0.23), (-0.31, 0.19), (-0.20, 0.24), (-0.05, 0.29),
        (0.12, 0.26), (0.30, 0.24), (0.42, 0.17), (0.47, 0.06), (0.46, -0.24), (0.34, -0.24), (0.32, -0.07),
        (0.20, -0.05), (0.18, -0.24), (0.06, -0.24), (0.05, -0.07), (-0.12, -0.07), (-0.13, -0.24), (-0.25, -0.24),
        (-0.26, -0.05), (-0.33, -0.02), (-0.43, -0.04), (-0.50, -0.02)]
PEAKS = [(-0.5, -0.52), (-0.28, -0.32), (-0.14, -0.44), (0.05, -0.27), (0.24, -0.44), (0.36, -0.34), (0.5, -0.52)]


def emblem(M, size, depth):
    S = M @ Matrix.Scale(size, 4)
    prism('herb', BEAR, depth / size, S @ Matrix.Translation((0, 0, 0.12)), False)
    prism('herb', PEAKS, depth / size, S @ Matrix.Translation((0, 0, 0.02)), False)


def banner(c, w, h, face_rot, seed, tatter=0.28):
    """Tattered banner: dark teal cloth, cream trim, iron rod, white bear over three peaks. Top centre at c."""
    rr = random.Random(seed)
    pts = [(-w / 2, 0), (w / 2, 0), (w / 2, -h * (1 - tatter * rr.uniform(0.3, 0.8)))]
    k = 7
    for i in range(1, k):
        u = w / 2 - w * i / k
        pts.append((u + rr.uniform(-0.15, 0.15), -h * (1 - tatter * rr.uniform(0.0, 1.0) * (i % 2))))
    pts.append((-w / 2, -h * (1 - tatter * rr.uniform(0.2, 0.6))))
    M = mtx(c, face_rot)
    prism('sztandar', pts, 0.16, M)
    beam('metal', M @ Vector((-w / 2 - 0.5, 0, 0.15)), M @ Vector((w / 2 + 0.5, 0, 0.15)), 0.3)
    for sx in (-1, 1):
        cyl('metal', M @ Vector((sx * (w / 2 + 0.6), 0, 0.15)), 0.28, 0.01, 4, 0.28)
    e = 0.24
    prism('herb', [(-w / 2, -0.3), (w / 2, -0.3), (w / 2, -0.3 - e), (-w / 2, -0.3 - e)], 0.22, M)
    for sx in (-1, 1):
        x0 = sx * (w / 2 - 0.25)
        prism('herb', [(x0 - e / 2, -0.3), (x0 + e / 2, -0.3), (x0 + e / 2, -h * 0.62), (x0 - e / 2, -h * 0.62)], 0.22, M)
    emblem(M @ Matrix.Translation((0, 0, -h * 0.36)), w * 0.78, 0.24)
    # frost on the rod
    hull('snieg', [M @ Vector(p) for p in [(-w / 2 - 0.3, -0.2, 0.3), (w / 2 + 0.3, -0.2, 0.3), (-w / 2 - 0.3, 0.2, 0.3),
                                         (w / 2 + 0.3, 0.2, 0.3), (-w / 2, 0, 0.55), (w / 2, 0, 0.55)]])


def brazier(c, s=1.0, light=True, cold=False):
    x, y, z = c
    hot, fl = ('lod_blask', 'lod') if cold else ('ogien', 'plomien')
    cyl('metal', (x, y, z), 0.6 * s, 1.4 * s, 6, 0.4 * s)
    cyl('metal', (x, y, z + 1.4 * s), 0.6 * s, 1.0 * s, 8, 1.3 * s)
    for k in range(3):
        a = k * 2.1
        beam('metal', (x + 0.3 * s * math.cos(a), y + 0.3 * s * math.sin(a), z + 1.2 * s),
             (x + 1.3 * s * math.cos(a), y + 1.3 * s * math.sin(a), z + 2.5 * s), 0.16 * s)
    cyl(hot, (x, y, z + 2.2 * s), 1.05 * s, 0.4 * s, 8, 0.9 * s)
    rr = random.Random(int(x * 7 + y * 3))
    for k in range(4):
        a = k * 1.6 + rr.uniform(0, 0.5)
        r = 0.45 * s if k else 0
        hh = (2.4 if k == 0 else rr.uniform(1.2, 1.8)) * s
        cyl(fl if k else hot, (x + r * math.cos(a), y + r * math.sin(a), z + 2.5 * s), 0.45 * s, hh, 5, 0.0,
            (rr.uniform(-0.12, 0.12), rr.uniform(-0.12, 0.12), 0))
    if light:
        LIGHTS.append(((x, y, z + 4.0 * s), 900 * s * s, (0.45, 0.8, 1.0) if cold else (1.0, 0.6, 0.3)))


def lantern(c, bracket=None, size=1.0):
    x, y, z = c
    s = size
    if bracket is not None:
        bx, by, bz = bracket
        beam('metal', (bx, by, bz + 0.9 * s), (x, y, bz + 0.9 * s), 0.22 * s)
        beam('metal', (bx, by, bz - 0.5 * s), (x + (bx - x) * 0.2, y + (by - y) * 0.2, bz + 0.9 * s), 0.18 * s)
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    LIGHTS.append(((x, y, z), 240 * s * s, (1.0, 0.66, 0.34)))


def crate(c, s, rot, seed, frozen=True):
    x, y, z = c
    M = mtx((x, y, z + s / 2), (0, 0, rot))
    rr = random.Random(seed)
    hull('deski', [M @ Vector((sx * s / 2, sy * s / 2, sz * s / 2)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    for sz in (-1, 1):   # dark frame bands
        for sy in (-1, 1):
            box('belki', M @ Vector((0, sy * (s / 2 + 0.02), sz * (s / 2 - 0.2))), (s + 0.1, 0.12, 0.35), (0, 0, rot))
        for sx in (-1, 1):
            box('belki', M @ Vector((sx * (s / 2 + 0.02), 0, sz * (s / 2 - 0.2))), (0.12, s + 0.1, 0.35), (0, 0, rot))
    beam('belki', M @ Vector((-s / 2 + 0.2, -s / 2 - 0.05, -s / 2 + 0.2)), M @ Vector((s / 2 - 0.2, -s / 2 - 0.05, s / 2 - 0.2)), 0.12, 0.3)
    if frozen:
        t = rr.uniform(0.35, 0.6)
        hull('snieg', [M @ Vector(p) for p in [(-s / 2 - 0.1, -s / 2 - 0.1, s / 2), (s / 2 + 0.1, -s / 2 - 0.1, s / 2),
                                             (s / 2 + 0.1, s / 2 + 0.1, s / 2), (-s / 2 - 0.1, s / 2 + 0.1, s / 2),
                                             (-s / 4, -s / 4, s / 2 + t), (s / 4, s / 4, s / 2 + t * 0.8)]])
        # ice glaze dripping down one face
        for k in range(3):
            u = rr.uniform(-s / 2 + 0.3, s / 2 - 0.3)
            ln = rr.uniform(0.6, s * 0.7)
            hull('lod', [M @ Vector(p) for p in [(u - 0.2, -s / 2 - 0.08, s / 2), (u + 0.2, -s / 2 - 0.08, s / 2),
                                               (u, -s / 2 - 0.2, s / 2), (u, -s / 2 - 0.08, s / 2 - ln)]])


def barrel(c, seed):
    x, y, z = c
    cyl('deski', (x, y, z), 1.0, 1.4, 8, 1.15)
    cyl('deski', (x, y, z + 1.4), 1.15, 1.4, 8, 1.0)
    for zz in (0.5, 2.3):
        cyl('metal', (x, y, z + zz), 1.12, 0.2, 8)
    cyl('snieg', (x, y, z + 2.8), 1.05, 0.35, 8, 0.6)


# ---------------------------------------------------------------- layout
WALL_T = 5.0          # curtain wall y 0..5
WALL_H = 18.0
GX = 14.0             # gatehouse x -14..14, y -4..13
GY0, GY1 = -4.0, 13.0
GH = 30.0
PW = 8.5              # passage half width (17 wide)
SPRING = 14.5         # arch springs here; semicircle top 23
KEEP = (-24.0, 18.0, 27.0, 49.0)    # x0 x1 y0 y1
KH = 44.0
TI = (-27.0, 29.5, 8.2)   # intact tower centre + radius
TC = (36.5, 6.0, 8.0)    # collapsed tower
LAMPS = ((-19.0, -11.5), (30.5, -11.5))   # the lantern pillars
# frozen knights: (x, y, yaw: 0 faces -y, pose, seed); between the plaza (68, -20) and the frozen fall, the way in from the
# west and the patrol road round it (its other sides) open, and
# at the edges of the ward behind the keep (-2, 78)
KNIGHTS = ((52.6, -3.4, 0.75, 'stand', 1), (59.5, 1.4, 0.3, 'kneel', 2), (84.6, -5.2, -0.8, 'stride', 3),
           (74.3, 0.7, -0.2, 'stand', 4), (45.5, -9.0, 1.0, 'stride', 6),
           (-21.5, 67.0, 1.1, 'stride', 8), (18.5, 69.0, -1.2, 'kneel', 9))


# ---------------------------------------------------------------- sculpted pieces (v02: ../rzezba.py)
def put(m, v, f, M=None, smooth=True):
    """a sculpted mesh (arrays) set by the matrix M; m: a material or a list, one per triangle"""
    if len(f) == 0:
        return
    ms = np.array([m] * len(f) if isinstance(m, str) else m)
    for mm in sorted(set(ms.tolist())):
        b = bmesh.new()
        vs = {}
        for t in f[ms == mm]:
            q = []
            for i in t:
                if i not in vs:
                    vs[i] = b.verts.new(Vector(v[i]) if M is None else M @ Vector(v[i]))
                q.append(vs[i])
            try:
                b.faces.new(q).smooth = smooth
            except ValueError:
                pass
        merge(b, mm)


def sym(P, e=0.01):
    return np.stack([np.sqrt(P[..., 0] ** 2 + e), P[..., 1], P[..., 2]], -1)


def column(P, prof, y0=0.0):
    """an upright form of elliptic sections: prof = (z, rx, ry) rows"""
    z = P[..., 2]
    zs = [q[0] for q in prof]
    a, b = np.interp(z, zs, [q[1] for q in prof]), np.interp(z, zs, [q[2] for q in prof])
    k = np.sqrt((P[..., 0] / a) ** 2 + ((P[..., 1] - y0) / b) ** 2)
    return np.maximum((k - 1) * np.minimum(a, b) * 0.9, np.maximum(zs[0] - z, z - zs[-1]))


def bay(x, sharp=1.0):
    """carved folds: rounded ridges with sharp valleys, -1 (valley) .. 0"""
    return -(1 - np.abs(np.sin(x))) ** sharp


def crag(m, c, w, d, h, seed, lean=(0.0, 0.0), top=0.5, snow=True):
    """A slate crag w x d at its foot, h high: beds of rock broken back one over another, clefts down its sides, snow on
    every ledge (v02: sculpted; before: one smooth dark prism)."""
    rr = random.Random(seed)
    n = max(3, round(h / rr.uniform(4.2, 6.2)))
    zs = [0.0]
    for i in range(n):
        zs.append(zs[-1] + rr.uniform(0.6, 1.4))
    zs = [q / zs[-1] for q in zs]
    yaw = rr.uniform(-0.25, 0.25)
    beds = []
    for i in range(n):
        t = (zs[i] + zs[i + 1]) / 2
        k = (1 + (top - 1) * t ** 1.2) * rr.uniform(0.80, 1.02)
        beds.append((lean[0] * t + rr.uniform(-0.05, 0.05) * w, lean[1] * t + rr.uniform(-0.05, 0.05) * d, w / 2 * k, d / 2 * k * rr.uniform(0.9, 1.05),
                     zs[i] * h - (1.8 if i == 0 else 0.3), zs[i + 1] * h, yaw + rr.uniform(-0.16, 0.16)))
    small = h < 20

    def fn(P):
        f = None
        for (x, y, a, b, z0, z1, ya) in beds:
            q = rzb.slab(rzb.rot(P, (x, y, (z0 + z1) / 2), rz=ya), (a, b, (z1 - z0) / 2), min(a, b, (z1 - z0) / 2) * 0.35)
            f = q if f is None else rzb.smin(f, q, 0.4)
        # (upright joints: the beds' faces broken into columns)
        an = np.arctan2(P[..., 1], P[..., 0])
        return f - (0.05 * min(w, d)) * bay(an * 4.0 + 1.5 * rzb.noise(P, 0.10, seed), 1.0) * (0 if small else np.clip(np.hypot(P[..., 0], P[..., 1]) / (0.3 * w) - 0.6, 0, 1)) + (0.42 if small else 0.8) * rzb.noise(P, 0.42 if small else 0.22, seed)
    ex, ey = w * 0.56 + abs(lean[0]) + 0.8, d * 0.56 + abs(lean[1]) + 0.8
    lo, hi = (-ex, -ey, -1.7), (ex, ey, h + 1.4)
    step = max(max(w, d) / 26, h / 70, 0.42)
    m2 = {'skala': 'skala2', 'skala2': 'skala'}[m]
    zones = [] if small or m[:2] == 'c_' else [(m2, lambda P: np.cos(P[:, 2] * 0.24 + 0.8 * rzb.noise(P, 0.10, seed)) + 0.35)]
    sh = rzb.Shape(fn, lo, hi, step, 420 if h > 40 else 210 if h > 20 else 100)
    v, f, mats = rzb.paint(sh.v, sh.f, zones, m)
    M = Matrix.Translation(Vector(c))
    put(mats, v, f, M)
    if snow:
        sv, sf = rzb.snow(fn, lo, (hi[0], hi[1], hi[2] + 1.6), step, 180 if h > 40 else 100 if h > 20 else 44, 1.7, 0.7, (), 0.6, 0.25, seed, 5.0)
        put('snieg', sv, sf, M)


def icefall(paths, tris, step, seed, zones=True, snow=0):
    """frozen water: strands of ice run together, each a line of (x, y, z, radius) from the lip down"""
    A = np.array(paths, float)

    def fn(P):
        f = None
        for q in A:
            d = rzb.chain(P, q[:, :3], q[:, 3], 0.8)
            f = d if f is None else rzb.smin(f, d, 0.22)
        return f + 0.22 * rzb.noise(P * np.array([1, 1, 0.45]), 0.9, seed)
    r = A[..., 3].max() + 0.8
    lo = [A[..., i].min() - r for i in range(3)]
    hi = [A[..., i].max() + r for i in range(3)]
    sh = rzb.Shape(fn, lo, hi, step, tris)
    v, f, mats = rzb.paint(sh.v, sh.f, [('lod2', lambda P: rzb.noise(P * np.array([1.6, 1.6, 0.22]), 0.55, seed + 2) + 0.42)] if zones else (), 'lod')
    put(mats, v, f)
    if snow:
        put('snieg', *rzb.snow(fn, lo, (hi[0], hi[1], hi[2] + 1.0), step, snow, 1.1, 0.7, (), 0.6, 0.2, seed, 2.5))
    return sh


# a knight of the watch, 4.9 high: feet at the origin, the face to -y; the spear apart
def knight_parts(P, pose):
    S = sym(P, 0.002)
    dz = {'stand': 0.0, 'kneel': 1.12, 'stride': 0.12}[pose]
    Q = P + np.array([0, 0, dz])
    if pose != 'stand':
        Q = rzb.rot(Q, (0, 0, 2.3), rx=0.14) + np.array([0, 0, 2.3])
    T = sym(Q, 0.002)
    x, y, z = Q[..., 0], Q[..., 1], Q[..., 2]
    hip = 2.3 - dz
    if pose == 'stand':
        legs = [((0.48, -0.05, 0.2), (0.52, -0.1, 1.2)), ((-0.48, -0.05, 0.2), (-0.52, -0.1, 1.2))]
    elif pose == 'kneel':
        legs = [((0.5, 1.0, 0.2), (0.48, -0.05, 0.3)), ((-0.5, -1.0, 0.2), (-0.48, -1.0, 1.25))]
    else:
        legs = [((0.5, 0.95, 0.25), (0.52, 0.25, 1.2)), ((-0.5, -0.95, 0.2), (-0.5, -0.65, 1.25))]
    leg = None
    for (ft, kn) in legs:
        sx = 1 if ft[0] > 0 else -1
        d = rzb.chain(P, [ft, kn, (sx * 0.38, 0.0, hip)], [0.27, 0.32, 0.4], 0.05)
        d = np.minimum(d, rzb.ball(P, kn, 0.4))
        d = np.minimum(d, rzb.ball(P, (ft[0], ft[1] - 0.22, 0.17), (0.28, 0.5, 0.22)))
        leg = d if leg is None else np.minimum(leg, d)
    skirt = np.maximum(column(Q, [(1.55, 0.92, 0.7), (2.5, 0.66, 0.5)], 0.0) - 0.06 * bay(np.arctan2(x, y) * 4, 1.0), 0 * z - 9)
    body = rzb.smin(rzb.ball(Q, (0, 0.0, 2.75), (0.66, 0.5, 0.75)), rzb.ball(T, (0.28, -0.12, 3.25), (0.55, 0.52, 0.52)), 0.2)
    paul = np.minimum(rzb.ball(T, (0.92, 0.02, 3.62), (0.5, 0.5, 0.36)), rzb.ball(T, (1.02, 0.02, 3.32), (0.44, 0.45, 0.3)))
    gorg = rzb.cone(Q, (0, 0, 3.6), (0, 0, 4.0), 0.42, 0.3)
    helm = rzb.ball(Q, (0, 0.02, 4.38), (0.43, 0.5, 0.52))
    helm = rzb.smin(helm, rzb.cone(Q, (0, -0.28, 4.26), (0, -0.66, 4.14), 0.3, 0.17), 0.12)
    helm = np.minimum(helm, rzb.ball(T, (0.27, 0.06, 4.83), (0.15, 0.09, 0.17)))   # the bear's ears
    helm = np.minimum(helm, rzb.chain(Q, [(0, -0.3, 4.8), (0, 0.1, 4.98), (0, 0.5, 4.75)], [0.05, 0.09, 0.05]))
    slit_ = rzb.slab(rzb.rot(T, (0.2, -0.45, 4.47), rz=0.45), (0.2, 0.2, 0.055))
    helm = rzb.cut(helm, slit_, 0.03)
    ra = rzb.chain(Q, [(-0.95, 0, 3.5), (-1.2, -0.12, 2.7), (-0.98, -0.72, 2.75)], [0.3, 0.25, 0.23])
    up = 0.2 if pose == 'stride' else 0.0
    la = rzb.chain(Q, [(0.95, 0, 3.5), (1.15, -0.25, 2.75 + up * 0.6), (0.62, -0.78, 2.75 + up)], [0.3, 0.25, 0.23])
    arms = np.minimum(np.minimum(ra, la), np.minimum(rzb.ball(Q, (-0.96, -0.78, 2.76), 0.29), rzb.ball(Q, (-1.2, -0.12, 2.7), 0.32)))
    a = np.arctan2(x, y)
    t = np.clip((3.7 - z) / 3.3, 0, 1)
    cape = column(Q, [(0.35 + dz * 0.9, 1.25, 0.95), (2.4, 1.0, 0.72), (3.75, 0.72, 0.5)], 0.08) - (0.03 + 0.2 * t) * bay(a * 4.5 + 0.4, 0.8)
    cape = np.maximum(cape, 0.12 - y + 0.25 * t * 0 - 0.0)
    cape = np.maximum(cape, (0.45 + dz * 0.9 + 0.3 * np.abs(np.sin(a * 5))) - z)
    steel = np.minimum(np.minimum(body, paul), np.minimum(helm, np.minimum(arms, leg)))
    return steel, np.minimum(skirt, gorg), cape, slit_


KN = {}


def knight_shape(pose, tris=510):
    if (pose, tris) not in KN:
        def fn(P):
            a, b, c, _ = knight_parts(P, pose)
            return np.minimum(np.minimum(a, b), c)
        zones = [('zbroja2', lambda P: knight_parts(P, pose)[1] - 0.03), ('sztandar', lambda P: knight_parts(P, pose)[2] - 0.03),
                 ('lod_blask', lambda P: knight_parts(P, pose)[3] - 0.05)]
        s = rzb.Shape(fn, (-1.9, -1.7, 0.0), (1.9, 1.7, 5.3), 0.085, tris)
        KN[(pose, tris)] = (fn, s) + rzb.paint(s.v, s.f, zones, 'zbroja')
    return KN[(pose, tris)]


def knight(c, yaw, pose, seed, k=1.15, stone=None, ice=True):
    """a knight of the old watch, frozen where the cold caught them (or carved: `stone`): the ice has climbed their
    legs and one shoulder, snow on helm and shoulders, a cold light behind the visor"""
    rr = random.Random(seed)
    fn, sh, v, f, mats = knight_shape(pose)
    M = mtx(c, (0, 0, yaw)) @ Matrix.Scale(k, 4)
    if stone:
        mats = np.where(np.isin(mats.astype(str), ['zbroja', 'lod_blask']), stone[0], stone[1])
    put(mats, v, f, M)
    # the spear, upright in the right hand; the emblem on the shield
    hand = {'stand': (-0.96, -0.78), 'kneel': (-0.96, -0.95), 'stride': (-0.96, -0.82)}[pose]
    top = {'stand': 6.3, 'kneel': 5.4, 'stride': 6.4}[pose]
    m1, m2 = ('drewno', 'zbroja') if not stone else (stone[1], stone[0])
    beam(m1, M @ Vector((hand[0], hand[1], 0.0)), M @ Vector((hand[0], hand[1], top)), 0.13 * k)
    hull(m2, [M @ Vector((hand[0] + dx, hand[1] + dy, top + dz)) for dx, dy, dz in ((0.2, 0, 0.25), (-0.2, 0, 0.25), (0, 0.07, 0.2), (0, -0.07, 0.2), (0, 0, 0.95), (0, 0, -0.1))])
    # the shield on the left arm: bowed, rimmed, with the peaks of the watch
    dz = {'stand': 0.0, 'kneel': -1.12, 'stride': 0.0}[pose]
    S = M @ mtx((0.66, -1.06, 2.75 + dz), (-0.1, 0, 0.2))
    out = [(-0.85, 0.95), (0.85, 0.95), (0.86, 0.2), (0.6, -0.65), (0.0, -1.35), (-0.6, -0.65), (-0.86, 0.2)]
    for (mm, k1, y0, y1) in ((m2, 1.12, 0.12, 0.0), (m1 if stone else 'sztandar', 1.0, 0.0, -0.1)):
        hull(mm, [S @ Vector((a * k1, y0 + 0.2 * a * a, b * k1)) for a, b in out] + [S @ Vector((a * k1, y1 + 0.2 * a * a, b * k1)) for a, b in out] +
             [S @ Vector((0, y1 - 0.03, 0.95 * k1)), S @ Vector((0, y1 - 0.12, 0.0))])
    if not stone:
        for (a, b, h) in ((-0.3, -0.1, 0.5), (0.25, -0.1, 0.75)):
            hull('herb', [S @ Vector((a + q * 0.36, w, b - 0.1)) for q in (-1, 1) for w in (-0.18, 0.0)] + [S @ Vector((a, w, b + h)) for w in (-0.26, 0.0)])
    if not ice:
        sv, sf = rzb.snow(fn, (-1.9, -1.7, 1.0), (1.9, 1.7, 5.6), 0.16, 42, 0.3, 0.19, (), 1.2, 0.03, seed, 0.15)
        put('snieg', sv, sf, M)
        return
    side = -1 if seed % 2 else 1

    def crust(P):
        d = rzb.ball(P, (0, 0.05, 0.1), (1.55, 1.45, 0.75))
        d = rzb.smin(d, rzb.chain(P, [(side * 0.9, 0.5, 0.3), (side * 1.05, 0.45, 1.6), (side * 0.8, 0.5, 2.6)], [0.75, 0.5, 0.18]), 0.4)
        d = rzb.smin(d, rzb.chain(P, [(-side * 0.7, -0.4, 0.3), (-side * 0.75, -0.3, 1.3)], [0.6, 0.15]), 0.4)
        d = rzb.smin(d, rzb.cone(P, (0.1, 0.8, 0.2), (0.15, 0.95, 1.8), 0.7, 0.15), 0.4)
        return d + 0.14 * rzb.noise(P, 2.2, seed)
    ci = rzb.Shape(crust, (-2.2, -2.0, -0.2), (2.2, 2.0, 3.2), 0.2, 72)
    put('lod', ci.v, ci.f, M)
    crystal(M @ Vector((side * 1.5, 0.9, 0.1)), 2.6, seed * 7, 0.35, 2)
    LIGHTS.append((M @ Vector((side * 0.8, -2.2, 2.2)), 150, (0.45, 0.8, 1.0)))
    sv, sf = rzb.snow(fn, (-1.9, -1.7, 1.0), (1.9, 1.7, 5.6), 0.16, 42, 0.3, 0.19, (), 2.2, 0.03, seed, 0.15)
    put('snieg', sv, sf, M)
    hull('snieg', [(c[0] + rr.uniform(2.2, 2.9) * math.cos(i * 0.785), c[1] + rr.uniform(1.9, 2.5) * math.sin(i * 0.785), c[2] - 0.2) for i in range(8)] +
         [(c[0] + 1.3 * math.cos(i * 1.57 + 0.4), c[1] + 1.2 * math.sin(i * 1.57 + 0.4), c[2] + 0.55) for i in range(4)])


# ---------------------------------------------------------------- the ward behind the keep (v02)
BUTTRESS = (-22.6, -9.6, 3.6, 16.6)


def rear():
    """The keep's rear wall, over the Elite's ward: four stepped buttresses, the order's sealed portal under its bear,
    grown over with ice, a knight of stone in a niche on either side, lit windows, banners, a frozen fall from the
    broken roof, two bowls of cold fire."""
    x0, x1, _, Y = KEEP
    niches = ((-16.1, 2.7, 10.2), (-3.0, 4.0, 9.4), (10.1, 2.7, 10.2))   # middle, half width, spring
    masonry('x', Y, 1, x0, x1, 0, KH, 60, 56, [(c - w - 1.5, c + w + 1.5, 0, 14.6) for c, w, _ in niches] + [(c - 2.6, c + 2.6, 17.5, 27) for c in (-16.1, -3.0, 10.1)])
    for y in (33.0, 42.5):   # the right wall, over the fallen tower: arrow slits
        slit((x1, y, 23.0), (1, 0), 3.2)
    slit((x1, 37.8, 36.5), (1, 0), 3.2)
    for z in (15.0, 29.0):
        snowcap(x0 - 0.4, x1 + 0.4, Y - 0.3, Y + 0.4, z + 0.7, 0.4, 0.1, int(z) + 50)
        icicles((x0, Y + 0.5), (x1, Y + 0.5), z, int(z) + 53, None, 2.2)
    for i, u in enumerate(BUTTRESS):
        for (za, zb, d) in ((-1.0, 9.0, 4.4), (9.0, 20.0, 2.9), (20.0, 30.5, 1.6)):
            boxr('k_mid' if i % 2 else 'k_v', u - 1.4, u + 1.4, Y - 0.2, Y + d, za, zb)
            hull('k_dark', [(u + sx * 1.6, Y - 0.1, zb) for sx in (-1, 1)] + [(u + sx * 1.6, Y + d + 0.2, zb) for sx in (-1, 1)] + [(u + sx * 1.6, Y - 0.1, zb + 1.5) for sx in (-1, 1)])
            hull('snieg', [(u + sx * 1.5, Y + 0.3, zb + 1.35) for sx in (-1, 1)] + [(u + sx * 1.6, Y + d + 0.2, zb + 0.1) for sx in (-1, 1)] +
                 [(u + sx * 1.3, Y + 0.4, zb + 1.9) for sx in (-1, 1)] + [(u + sx * 1.3, Y + d, zb + 0.6) for sx in (-1, 1)])
            for j in range(int((zb - max(za, 0)) / 3.4)):
                z = max(za, 0) + 1.6 + j * 3.4
                block('k_light' if (i + j) % 2 else 'k_dark', (u + (0.5 if j % 2 else -0.4), Y + d + 0.05, z), (1.7, 0.2, 1.2), (1, -1))
            icicles((u - 1.5, Y + d + 0.15), (u + 1.5, Y + d + 0.15), zb, 700 + i * 5 + int(zb), 3, 1.8)
    for k, (c, w, sp) in enumerate(niches):
        n = 9 if k == 1 else 7
        arc = [(c + w * math.cos(math.pi * i / 10), sp + w * math.sin(math.pi * i / 10)) for i in range(11)]
        prism('szczelina' if k != 1 else 'k_dark', [(x - c, z) for x, z in [(c + w, 0.0)] + arc + [(c - w, 0.0)]], 0.3, mtx((c, Y + 0.02, 0)))
        for sx in (-1, 1):
            boxr('k_light', *sorted((c + sx * w, c + sx * (w + 1.0))), Y - 0.1, Y + 1.5, 0, sp)
            boxr('k_dark', *sorted((c + sx * (w - 0.15), c + sx * (w + 1.2))), Y - 0.1, Y + 1.7, sp - 0.7, sp)
        for i in range(n):
            a = math.pi * (i + 0.5) / n
            r = w + 0.55
            box('k_light' if i % 2 else 'k_v', (c + r * math.cos(a), Y + 0.75, sp + r * math.sin(a)), (math.pi * r / n * 1.04, 1.5 if i != n // 2 else 2.0, 1.15), (0, -(a - math.pi / 2), 0))
        if k != 1:   # the stone knights on their plinths
            boxr('k_dark', c - 2.0, c + 2.0, Y - 0.1, Y + 3.4, -0.5, 1.7)
            boxr('k_light', c - 1.75, c + 1.75, Y - 0.1, Y + 3.1, 1.7, 2.1)
            knight((c, Y + 1.7, 2.1), math.pi, 'stand', 20 + k, 1.5, ('posag', 'k_mid'), False)
    # the portal: oak leaves bound with iron, the bear over them, two steps, ice grown over its foot
    c, w, sp = niches[1]
    for i in range(8):
        u = c - w + 0.5 + i * (2 * w - 1.0) / 7
        h = sp + math.sqrt(max(0.0, w * w - (u - c) ** 2)) - 0.25
        boxr('deski' if i % 2 else 'drewno', u - 0.48, u + 0.48, Y + 0.15, Y + 0.5, 0, h)
    for z in (2.2, 6.0):
        boxr('metal', c - w + 0.1, c + w - 0.1, Y + 0.5, Y + 0.68, z, z + 0.5)
    boxr('szczelina', c - 0.09, c + 0.09, Y + 0.45, Y + 0.6, 0, sp + w - 0.5)
    for sx in (-1, 1):
        cyl('metal', (c + sx * 0.75, Y + 0.6, 4.3), 0.42, 0.18, 8, None, (-math.pi / 2, 0, 0))
    emblem(mtx((c, Y + 0.75, sp + 0.1), (0, 0, math.pi)), 4.6, 0.4)
    for i in range(2):
        boxr('k_dark' if i else 'k_mid', c - w - 1.6 + i * 0.9, c + w + 1.6 - i * 0.9, Y, Y + 3.4 - i * 1.3, -0.4, 0.55 + i * 0.5)
    icefall([[(c - 3.6, Y + 0.7, 12.0, 0.35), (c - 3.4, Y + 0.9, 7.0, 0.5), (c - 3.0, Y + 1.2, 3.0, 0.7), (c - 3.2, Y + 2.0, 0.3, 1.0)],
             [(c - 2.6, Y + 0.7, 12.6, 0.3), (c - 2.4, Y + 0.8, 8.5, 0.35), (c - 2.0, Y + 1.1, 3.6, 0.55), (c - 1.4, Y + 2.2, 0.3, 0.9)],
             [(c + 3.7, Y + 0.8, 10.0, 0.3), (c + 3.5, Y + 0.9, 6.0, 0.45), (c + 3.2, Y + 1.2, 2.4, 0.6), (c + 3.0, Y + 2.2, 0.3, 1.0)]], 230, 0.24, 31)
    crystal((c - 5.4, Y + 3.0, 0.4), 4.6, 720, 0.4, 4)
    crystal((c + 5.0, Y + 3.2, 0.2), 3.2, 721, 0.45, 3)
    # lit windows over the string course, banners between them under the battlements
    for i, u in enumerate((-16.1, -3.0, 10.1)):
        lit_window((u, Y + 0.02, 21.6), (0, 1), 2.4, 3.8, lamp=i != 1)
    for i, u in enumerate((-9.6, 3.6)):
        banner((u, Y + 0.9, 43.0), 5.4, 12.0, (0, 0, math.pi), 150 + i)
    for i in range(11):
        u = x0 + 0.8 + i * (x1 - x0 - 1.6) / 10
        box('k_dark', (u, Y + 0.5, KH - 0.6), (0.8, 0.8, 1.2))
    icicles((x0 - 0.8, Y + 0.9), (9.0, Y + 0.9), KH, 126, None, 3.0)
    merlons(x0 + 0.7, x1 - 0.7, Y - 0.6, Y + 0.8, KH + 1.0, 'x', 2.4, 1.6, 2.6, 127, broken=((8.0, 17.0),))
    snowcap(x0 - 0.8, x1 + 0.8, Y - 0.6, Y + 0.8, KH + 1.0, 0.35, 0.0, 128)
    # the melt of the open roof, frozen as it ran over the wall's edge
    q = []
    for i, (u, zb) in enumerate(((10.4, 33.0), (11.8, 25.5), (13.2, 19.0), (14.4, 28.0), (15.6, 34.5))):
        q.append([(u, Y - 1.2, KH + 1.4, 0.8), (u, Y + 1.0, KH + 0.9, 0.85), (u + 0.1, Y + 1.15, (KH + zb) / 2, 0.75), (u + 0.2, Y + 0.75, zb, 0.12)])
    icefall(q, 200, 0.4, 37)
    # bowls of cold fire on stone posts
    for sx in (-1, 1):
        x, y = c + sx * 9.8, Y + 8.0
        boxr('k_mid', x - 1.3, x + 1.3, y - 1.3, y + 1.3, -1, 3.0)
        boxr('k_dark', x - 1.6, x + 1.6, y - 1.6, y + 1.6, 3.0, 3.6)
        brazier((x, y, 3.6), 1.15, cold=True)
        hull('snieg', [(x + a * 2.6, y + b * 2.4, -0.2) for a in (-1, 1) for b in (-1, 1)] + [(x + a * 1.3, y + b * 1.3, 0.7) for a in (-1, 1) for b in (-1, 1)])
    # drifts along the wall's foot, fallen blocks at the corner under the broken roof
    for (a, b, d, h) in ((x0 - 2, x0 + 2.0, 6.5, 2.0), (-10.4, -7.6, 6.0, 1.2), (2.0, 5.0, 6.0, 1.3), (12.8, x1 + 2, 7.0, 2.6)):
        hull('snieg', [(a, Y, -0.3), (b, Y, -0.3), (a, Y + d, -0.3), (b, Y + d, -0.3), (a + 0.8, Y + 1, h), (b - 0.8, Y + 1, h), ((a + b) / 2, Y + d * 0.55, h * 0.5)])
    rr = random.Random(740)
    for k in range(9):
        box(('k_mid', 'k_v', 'k_light')[k % 3], (rr.uniform(13, 21), Y + rr.uniform(3.5, 9.0), rr.uniform(0.3, 0.9)), (rr.uniform(1.2, 2.4), rr.uniform(1.0, 1.8), rr.uniform(0.8, 1.4)),
            (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), rr.uniform(0, 3)))


def knights():
    for (x, y, yaw, pose, seed) in KNIGHTS:
        knight((x, y, 0.0), yaw, pose, seed)


def gatehouse():
    x0, x1 = -GX, GX
    # battered plinth
    for a, b in ((x0, -PW), (PW, x1)):   # plinth only under the piers: the passage floor stays level
        ea, eb = (a - 1.4, b) if a < 0 else (a, b + 1.4)
        ia, ib = (a - 0.3, b) if a < 0 else (a, b + 0.3)
        hull('k_dark', [(ea, GY0 - 1.5, -3), (eb, GY0 - 1.5, -3), (ia, GY0 - 0.3, 2.5), (ib, GY0 - 0.3, 2.5),
                        (ea, GY0 + 3, -3), (eb, GY0 + 3, -3), (ia, GY0 + 3, 2.5), (ib, GY0 + 3, 2.5)])
    # piers
    for s in (-1, 1):
        a, b = sorted((s * PW, s * GX))
        boxr('k_mid', a, b, GY0, GY1, 0, SPRING)
    # arch block: spandrels (concave prisms) + solid top
    arc = [(PW * math.cos(math.pi * i / 12), SPRING + PW * math.sin(math.pi * i / 12)) for i in range(13)]
    M = mtx((0, (GY0 + GY1) / 2, 0))
    D = GY1 - GY0
    left = [(-GX, SPRING), (-PW, SPRING)] + [p for p in reversed(arc) if p[0] <= 0.001] + [(0.0, 23.6), (-GX, 23.6)]
    right = [(GX, SPRING), (GX, 23.6), (0.0, 23.6)] + [p for p in reversed(arc) if p[0] >= -0.001]
    prism('k_mid', left, D, M)
    prism('k_mid', right, D, M)
    boxr('k_mid', x0, x1, GY0, GY1, 23.6, GH - 4.0)
    # front: voussoirs (13, keystone bigger)
    for i in range(13):
        a = math.pi * (i + 0.5) / 13
        r = PW + 0.9
        big = i == 6
        box('k_light' if i % 3 else 'k_v', (r * math.cos(a), GY0 - 0.3, SPRING + r * math.sin(a)),
            (1.5 if not big else 2.0, 0.8, 2.0 if not big else 2.8), (0, -(a - math.pi / 2), 0))
    for s in (-1, 1):
        for j in range(5):
            box('k_light', (s * (PW + 0.7 + (j % 2) * 0.3), GY0 - 0.25, 1.3 + j * 2.6), (1.7 + (j % 2) * 0.6, 0.6, 2.4))
        # portcullis slot in the pier faces
        boxr('szczelina', s * PW - 0.3, s * PW + 0.3, 1.6, 2.6, 0, SPRING + 1)
    # portcullis half raised: iron grid at y 2.1, spiked bottom at 15.0
    PB = 15.0
    for i in range(13):
        u = -PW + 0.6 + i * (2 * PW - 1.2) / 12
        boxr('metal', u - 0.28, u + 0.28, 1.8, 2.4, PB, 26.0)
        hull('metal', [(u - 0.28, 1.8, PB), (u + 0.28, 1.8, PB), (u - 0.28, 2.4, PB), (u + 0.28, 2.4, PB), (u, 2.1, PB - 0.9)])
    for z in (PB + 0.8, PB + 3.6, PB + 6.4):
        boxr('metal', -PW, PW, 1.7, 2.5, z, z + 0.5)
    icicles((-PW + 0.5, 2.1), (PW - 0.5, 2.1), PB + 0.8, 51, 9, 1.4)
    # passage inner walls: masonry and two torches in brackets
    for s in (-1, 1):
        masonry('y', s * PW, -s, GY0, GY1, 0.5, SPRING - 0.5, 10, 60 + s)
        lantern((s * (PW - 1.0), 8.5, 9.0), bracket=(s * PW, 8.5, 9.0), size=0.9)
    # snowy floor of the passage (a little drift at the sides)
    for s in (-1, 1):
        hull('snieg', [(s * PW, GY0 - 1, 0), (s * PW, GY1, 0), (s * (PW - 2.2), GY0 - 1, 0), (s * (PW - 1.6), GY1, 0),
                       (s * PW, GY0 - 1, 1.2), (s * PW, GY1, 0.8)])
    # masonry on front
    skip = ((-PW - 1.5, PW + 1.5, 0, 25.0), (-GX, -GX + 6.5, 10, 27), (GX - 6.5, GX, 10, 27))
    masonry('x', GY0, -1, x0, x1, 0, GH - 4, 30, 11, skip)
    masonry('y', x0, -1, GY0, 0, 0, GH - 4, 3, 12)
    masonry('y', x1, 1, GY0, 0, 0, GH - 4, 3, 13)
    quoins(x0 + 0.05, GY0 - 0.05, 2.5, GH - 4, -1, -1, 3)
    quoins(x1 - 0.05, GY0 - 0.05, 2.5, GH - 4, 1, -1, 4)
    # string course with snow and icicles
    boxr('k_dark', x0 - 0.4, x1 + 0.4, GY0 - 0.5, GY1 + 0.4, 24.4, 25.1)
    snowcap(x0 - 0.4, x1 + 0.4, GY0 - 0.5, GY0 + 0.6, 25.1, 0.45, 0.1, 5)
    icicles((x0, GY0 - 0.6), (-PW - 2.2, GY0 - 0.6), 24.4, 6, None, 2.6)
    icicles((PW + 2.2, GY0 - 0.6), (x1, GY0 - 0.6), 24.4, 7, None, 2.6)
    icicles((-PW - 2.2, GY0 - 0.6), (PW + 2.2, GY0 - 0.6), 24.4, 8, None, 3.6)
    # machicolations: corbels and a jettied parapet
    for i in range(9):
        u = x0 + 1.2 + i * (2 * GX - 2.4) / 8
        hull('k_dark', [(u - 0.6, GY0, 25.1), (u + 0.6, GY0, 25.1), (u - 0.6, GY0 - 1.3, 26.0), (u + 0.6, GY0 - 1.3, 26.0),
                        (u - 0.6, GY0, 26.0), (u + 0.6, GY0, 26.0), (u - 0.6, GY0 - 0.2, 25.1), (u + 0.6, GY0 - 0.2, 25.1)])
    boxr('k_mid', x0 - 0.6, x1 + 0.6, GY0 - 1.4, GY0 + 0.8, 26.0, GH - 1.0)
    boxr('k_mid', x0 - 0.6, x0 + 1.2, GY0 + 0.8, GY1, 26.0, GH - 1.0)
    boxr('k_mid', x1 - 1.2, x1 + 0.6, GY0 + 0.8, GY1, 26.0, GH - 1.0)
    boxr('k_dark', x0 + 1.2, x1 - 1.2, GY0 + 0.8, GY1, 25.0, 26.2)  # roof walk
    snowcap(x0 + 1.2, x1 - 1.2, GY0 + 0.8, GY1, 26.2, 0.7, 0.0, 9)
    snowcap(x0 - 0.6, x1 + 0.6, GY0 - 1.4, GY0 + 0.8, GH - 1.0, 0.5, 0.15, 10)
    icicles((x0 - 0.6, GY0 - 1.6), (x1 + 0.6, GY0 - 1.6), 26.0, 14, None, 2.2)
    merlons(x0 - 0.6, x1 + 0.6, GY0 - 1.4, GY0 + 0.8, GH - 1.0 + 0.0, 'x', 2.4, 1.6, 2.8, 20, broken=((6.0, 10.5),))
    merlons(x0 - 0.6, x0 + 1.2, GY0 + 0.8, GY1, GH - 1.0, 'y', 2.2, 1.6, 2.6, 21)
    merlons(x1 - 1.2, x1 + 0.6, GY0 + 0.8, GY1, GH - 1.0, 'y', 2.2, 1.6, 2.6, 22)
    # broken merlon fragments + a crack with ice
    for k in range(3):
        box('k_v', (7.5 + k * 1.1, GY0 - 0.6, GH - 0.6 + k * 0.2), (1.1, 1.0, 0.8), (0.3, 0.2, k))
    crystal((8.2, GY0 - 0.4, GH - 1.0), 2.6, 31, 0.6, 3)
    # banners left and right of the arch
    for s in (-1, 1):
        banner((s * 10.6, GY0 - 1.0, 24.0), 5.0, 13.0, (0, 0, 0), 70 + s)
    # small lit window high on the gatehouse back (the guard room)
    lit_window((0, GY1 + 0.05, 19.5), (0, 1), 2.0, 2.8)
    slit((-10.5, GY0 + 0.0, 6.5), (0, -1), 2.6)
    # signal brazier on the gatehouse roof
    brazier((-8.5, 8.0, 26.9), 1.1)
    # a crack at the base of the right pier with ice crystals
    for (u, z) in ((11.3, 1.8), (11.0, 3.0), (11.6, 4.2)):
        box('fuga', (u, GY0 - 0.08, z), (0.45, 0.2, 1.3))
    crystal((11.8, GY0 - 0.6, 0.0), 3.4, 33, 0.45, 4)


def curtain():
    # left wall x -46..-14 with a breach; right wall 14..30
    segs = ((-46.0, -GX, 1), (GX, 30.0, 2))
    for x0, x1, sd in segs:
        hull('k_dark', [(x0, -1.5, -3), (x1, -1.5, -3), (x0, -0.3, 2.0), (x1, -0.3, 2.0),
                        (x0, WALL_T, -3), (x1, WALL_T, -3), (x0, WALL_T, 2.0), (x1, WALL_T, 2.0)])
    BR = (-36.0, -27.0)
    # left wall in columns so the breach steps down
    x = -46.0
    while x < -GX - 0.01:
        w = min(2.0, -GX - x)
        c = x + w / 2
        if BR[0] < c < BR[1]:
            t = abs(c - (BR[0] + BR[1]) / 2) / ((BR[1] - BR[0]) / 2)
            h = 7.0 + 11.0 * t ** 1.6 + R.uniform(-0.6, 0.6)
        else:
            h = WALL_H
        boxr('k_mid' if R.random() > 0.25 else 'k_v', x, x + w, 0, WALL_T, 0, h)
        if h < WALL_H:
            snowcap(x, x + w, 0, WALL_T, h, 0.6, 0.12, int(x * 3))
        x += w
    boxr('k_mid', GX, 30.0, 0, WALL_T, 0, WALL_H)
    # parapets and walks
    for x0, x1, br in ((-46.0, -GX, ((BR[0] - 1.5, BR[1] + 1.5),)), (GX, 30.0, ())):
        merlons(x0, x1, -0.4, 1.3, WALL_H, 'x', 2.2, 1.5, 2.6, int(x0), br)
        # walk snow + corbel course with icicles
        if not br:
            snowcap(x0, x1, 1.3, WALL_T, WALL_H, 0.55, 0.05, int(x1))
            boxr('k_dark', x0, x1, -0.7, 0, WALL_H - 1.6, WALL_H - 0.8)
            snowcap(x0, x1, -0.7, 0, WALL_H - 0.8, 0.3, 0.05, int(x1) + 1)
            icicles((x0, -0.75), (x1, -0.75), WALL_H - 1.6, int(x1) + 2, None, 2.8)
        else:
            for a, b in ((x0, br[0][0]), (br[0][1], x1)):
                snowcap(a, b, 1.3, WALL_T, WALL_H, 0.55, 0.05, int(a))
                boxr('k_dark', a, b, -0.7, 0, WALL_H - 1.6, WALL_H - 0.8)
                snowcap(a, b, -0.7, 0, WALL_H - 0.8, 0.3, 0.05, int(a) + 1)
                icicles((a, -0.75), (b, -0.75), WALL_H - 1.6, int(a) + 2, None, 2.8)
    masonry('x', 0, -1, -46, -GX, 0, WALL_H - 1.8, 28, 41, skip=((BR[0] - 1, BR[1] + 1, 5, 20),))
    masonry('x', 0, -1, GX, 30, 0, WALL_H - 1.8, 16, 42)
    # left end: corner stub turning back
    boxr('k_mid', -50.0, -44.0, -2.0, 40.0, 0, WALL_H - 2)
    hull('k_dark', [(-51.5, -3.5, -3), (-51.5, 40, -3), (-50, -2, 2), (-50, 40, 2), (-44, -3.5, -3), (-44, 40, -3), (-44, -2, 2), (-44, 40, 2)])
    quoins(-50.05, -2.05, 2.0, WALL_H - 2, -1, -1, 44)
    merlons(-50.0, -48.4, -2.0, 40.0, WALL_H - 2, 'y', 2.2, 1.5, 2.6, 45)
    merlons(-50.0, -44.0, -2.0, -0.4, WALL_H - 2, 'x', 2.0, 1.4, 2.6, 46)
    snowcap(-48.4, -44.0, -0.4, 40.0, WALL_H - 2, 0.55, 0.05, 47)
    masonry('y', -50.0, -1, -2.0, 40.0, 0, WALL_H - 3, 22, 48)
    masonry('x', -2.0, -1, -50, -44, 0, WALL_H - 3, 4, 49)
    slit((-47.0, -2.0, 9.0), (0, -1), 2.6)
    slit((-50.0, 12.0, 9.0), (-1, 0), 2.6)
    # (v02) its inner face and its broken end, seen from the ward: blocks, a string with ice, drifts along the foot
    masonry('y', -44.0, 1, 6.0, 40.0, 1, WALL_H - 3, 17, 50)
    masonry('x', 40.0, 1, -50, -44, 1, WALL_H - 3, 6, 51)
    boxr('k_dark', -44.0, -43.4, 5.0, 40.0, WALL_H - 3.6, WALL_H - 2.8)
    snowcap(-44.0, -43.4, 5.0, 40.0, WALL_H - 2.8, 0.3, 0.05, 52)
    q = [(-43.3, 7.0 + 2.7 * i) for i in range(12)]
    for i, (x, y) in enumerate(q):
        cyl('lod', (x, y, WALL_H - 3.6), 0.2, 1.2 + (i * 7 % 5) * 0.4, 4, 0.0, (math.pi, 0, 0))
    for i, (zt, y1) in enumerate(((12.5, 42.6), (8.0, 45.4), (3.6, 48.6))):
        boxr('k_v' if i % 2 else 'k_mid', -49.6 + i * 0.4, -44.5 - i * 0.3, 39.5, y1, -3, zt)
        snowcap(-49.6 + i * 0.4, -44.5 - i * 0.3, 40.0, y1, zt, 0.6, 0.1, 53 + i)
    for (a, b, sx, h) in ((8, 22, 1, 2.4), (24, 39, 1, 1.8), (2, 20, -1, 2.0), (21, 38, -1, 2.6)):
        x = -44.0 if sx > 0 else -50.0
        hull('snieg', [(x, a, -0.5), (x, b, -0.5), (x + sx * 5.5, a + 1, -0.5), (x + sx * 5.5, b - 1, -0.5), (x, a + 2, h), (x, b - 2, h * 0.8), (x + sx * 2.4, (a + b) / 2, h * 0.6)])
    # rubble from the breach spilling out onto the snow, ice crystals in the gap
    for k in range(16):
        box(R.choice(('k_mid', 'k_v', 'k_light', 'k_dark')),
            (R.uniform(BR[0] - 2, BR[1] + 2), R.uniform(-7.5, -0.5), R.uniform(0.2, 1.2)),
            (R.uniform(1.2, 2.4), R.uniform(1.0, 1.8), R.uniform(0.8, 1.4)),
            (R.uniform(-0.4, 0.4), R.uniform(-0.4, 0.4), R.uniform(0, 3)))
    hull('snieg', [(BR[0] - 3, -9, 0), (BR[1] + 3, -9, 0), (BR[0] - 1, -1, 0), (BR[1] + 1, -1, 0),
                   (BR[0] + 1, -2.5, 2.2), (BR[1] - 1, -2.5, 2.4), (-31.5, -1.5, 3.2)])
    crystal((-31.5, 2.0, 7.0), 5.5, 81, 0.35, 5)
    crystal((-29.0, -3.5, 1.5), 3.0, 82, 0.5, 3)
    crystal((-34.5, -5.0, 0.8), 2.2, 83, 0.5, 2)
    # snow drifts against the wall foot
    for x0, x1 in ((-46, -38), (-25, -GX - 1), (GX + 1, 31)):
        hull('snieg', [(x0, -0.5, -0.5), (x1, -0.5, -0.5), (x0, -4.5, -0.5), (x1, -4.5, -0.5),
                       (x0 + 1.5, -0.6, 2.2), (x1 - 1.5, -0.6, 1.8)])


def keep():
    x0, x1, y0, y1 = KEEP
    hull('k_dark', [(x0 - 1.4, y0 - 1.4, -3), (x1 + 1.4, y0 - 1.4, -3), (x0 - 1.4, y1 + 1.4, -3), (x1 + 1.4, y1 + 1.4, -3),
                    (x0 - 0.3, y0 - 0.3, 3), (x1 + 0.3, y0 - 0.3, 3), (x0 - 0.3, y1 + 0.3, 3), (x1 + 0.3, y1 + 0.3, 3)])
    boxr('k_mid', x0, x1, y0, y1, 0, KH)
    for z in (15.0, 29.0):
        boxr('k_dark', x0 - 0.4, x1 + 0.4, y0 - 0.4, y1 + 0.4, z, z + 0.7)
        snowcap(x0 - 0.4, x1 + 0.4, y0 - 0.4, y0 + 0.3, z + 0.7, 0.4, 0.1, int(z))
        icicles((x0, y0 - 0.5), (x1, y0 - 0.5), z, int(z) + 3, None, 2.0)
    win = [(-14.0, 21.5), (-3.0, 21.5), (8.0, 21.5), (-8.5, 36.0), (2.5, 36.0)]
    skip = [(u - 2.5, u + 2.5, z - 3, z + 3.5) for u, z in win] + [(-21, -15, 0, 9)]
    masonry('x', y0, -1, x0, x1, 0, KH, 44, 101, skip)
    masonry('y', x1, 1, y0, y1, 0, KH, 14, 102)
    masonry('y', x0, -1, y0, y1, 0, KH, 9, 103)
    for i, (u, z) in enumerate(win):
        lit_window((u, y0 - 0.02, z), (0, -1), 2.2, 3.4, lamp=i in (0, 3, 4))
        box('fuga', (u + 0.3, y0 - 0.07, z - 3.8), (0.5, 0.15, 2.2))   # meltwater stain below
    for u in (-19.0, 13.0):
        slit((u, y0, 34.0), (0, -1), 2.8)
    # keep door (dark oak, iron bands) with a lantern: where the defenders go in and out
    dx = -18.0
    boxr('szczelina', dx - 2.2, dx + 2.2, y0 - 0.1, y0 + 0.4, 0.0, 7.0)
    for i in range(5):
        u = dx - 1.8 + i * 0.9
        boxr('deski' if i % 2 else 'drewno', u - 0.43, u + 0.43, y0 - 0.35, y0, 0.0, 6.4)
    for z in (1.6, 4.6):
        boxr('metal', dx - 2.0, dx + 2.0, y0 - 0.5, y0 - 0.3, z, z + 0.35)
    for i in range(7):
        a = math.pi * (i + 0.5) / 7
        box('k_light', (dx + 2.9 * math.cos(a), y0 - 0.25, 6.4 + 1.8 * math.sin(a)), (1.0, 0.6, 1.5), (0, -(a - math.pi / 2), 0))
    for s in (-1, 1):
        for j in range(3):
            box('k_light', (dx + s * 2.75, y0 - 0.25, 1.0 + j * 2.0), (0.9 + (j % 2) * 0.4, 0.6, 1.8))
    lantern((dx + 3.8, y0 - 1.1, 6.0), bracket=(dx + 3.8, y0, 6.2))
    # corbel course and battlements; the roof sits inside
    boxr('k_dark', x0 - 0.8, x1 + 0.8, y0 - 0.8, y1 + 0.8, KH, KH + 1.0)
    for i in range(14):
        u = x0 + 0.8 + i * (x1 - x0 - 1.6) / 13
        box('k_dark', (u, y0 - 0.5, KH - 0.6), (0.8, 0.8, 1.2))
    icicles((x0 - 0.8, y0 - 0.9), (x1 + 0.8, y0 - 0.9), KH, 120, None, 3.0)
    merlons(x0 - 0.8, x1 + 0.8, y0 - 0.8, y0 + 0.6, KH + 1.0, 'x', 2.4, 1.6, 2.6, 121, broken=((9.0, 19.0),))
    merlons(x0 - 0.8, x0 + 0.6, y0 + 0.6, y1 + 0.8, KH + 1.0, 'y', 2.4, 1.6, 2.6, 122)
    merlons(x1 - 0.6, x1 + 0.8, y0 + 0.6, y1 + 0.8, KH + 1.0, 'y', 2.4, 1.6, 2.0, 123, broken=((26.0, 40.0),))
    snowcap(x0 - 0.8, x1 + 0.8, y0 - 0.8, y0 + 0.6, KH + 1.0, 0.35, 0.0, 124)
    # broken corner at the front right: a stepped gap where the merlons fell, ice in the crack
    for k in range(4):
        box('k_v', (11 + k * 2.0, y0 - 2.8 - k * 0.6, 28.7 + 0.2 * k), (1.3, 1.2, 0.9), (0.3, 0.2, k))
    for (u, z) in ((15.2, 39.0), (15.6, 37.6), (15.0, 36.2), (15.5, 34.8)):
        box('fuga', (u, y0 - 0.08, z), (0.5, 0.2, 1.4))
    crystal((15.5, y0 - 0.5, KH + 0.6), 3.4, 125, 0.4, 4)
    # the roof: slate gable along X with heavy snow; its right end fell in (bare rafters)
    ry0, ry1, ryc, ez, rz = y0 + 1.0, y1 - 1.0, (y0 + y1) / 2, KH + 0.6, KH + 14.0
    xr0, xr1 = x0 + 1.0, 4.0
    hull('dach', [(xr0, ry0, ez), (xr1, ry0, ez), (xr0, ry1, ez), (xr1, ry1, ez), (xr0, ryc, rz), (xr1, ryc, rz)])
    for t0 in (0.0,):
        def P(t, side, x, lift):
            yy = ry0 + (ryc - ry0) * t if side < 0 else ry1 + (ryc - ry1) * t
            return (x, yy - side * 0 + (-lift * 0.7 if side < 0 else lift * 0.7), ez + (rz - ez) * t + lift)
        sn = []
        for side in (-1, 1):
            for x in (xr0 - 0.3, xr1 + 0.3):
                sn += [P(0.22, side, x, 0.0), P(0.22, side, x, 0.9)]
        sn += [(xr0 - 0.3, ryc, rz + 1.1), (xr1 + 0.3, ryc, rz + 1.1)]
        hull('snieg', sn)
    # slate courses on the bare lower band
    for k in range(2):
        t = 0.05 + k * 0.09
        for side in (-1, 1):
            yy = ry0 + (ryc - ry0) * t if side < 0 else ry1 + (ryc - ry1) * t
            beam('listwy', (xr0, yy + side * 0.25 * 0, ez + (rz - ez) * t + 0.2), (xr1, yy, ez + (rz - ez) * t + 0.2), 0.3, 0.5)
    icicles((xr0, ry0 - 0.2), (xr1, ry0 - 0.2), ez, 130, None, 3.4)
    # gable end at x0 (stone triangle behind the battlement)
    prism('k_mid', [(ry0 - ryc, 0), (ry1 - ryc, 0), (0, rz - ez - 0.6)], 1.4,
          mtx((xr0 - 0.2, ryc, ez), (0, 0, math.pi / 2)))
    # chimney with smoke-dark top
    boxr('k_mid', -15.0, -12.6, ryc + 3, ryc + 5.4, ez + 6, rz + 5.0)
    boxr('k_dark', -15.4, -12.2, ryc + 2.6, ryc + 5.8, rz + 5.0, rz + 5.8)
    snowcap(-15.4, -12.2, ryc + 2.6, ryc + 5.8, rz + 5.8, 0.4, 0.0, 131)
    # fallen part: rafters, a ridge beam, broken ends, snow on them
    beam('belki', (xr1, ryc, rz - 0.3), (14.0, ryc, rz - 2.5), 0.9)
    rr = random.Random(132)
    for i in range(6):
        x = xr1 + 1.6 + i * 2.2
        for side in (-1, 1):
            if (i + (side > 0)) % 3 == 2:
                continue
            frac = rr.uniform(0.45, 1.0)
            ye = ry0 if side < 0 else ry1
            top = (x, ryc, rz - 0.3 - (x - xr1) * 0.2)
            bot = (x + rr.uniform(-0.6, 0.6), ye, ez)
            a = Vector(bot)
            b_ = Vector(top)
            e = a + (b_ - a) * frac
            beam('belki', a, e, 0.7)
            sa, se = a + Vector((0, 0, 0.45)), e + Vector((0, 0, 0.45))
            beam('snieg', sa + (se - sa) * 0.1, se, 0.35, 0.8)
    # snow heaped inside the open part, with ice
    hull('snieg', [(xr1, y0 + 1, ez - 1.5), (x1 - 1, y0 + 1, ez - 1.5), (xr1, y1 - 1, ez - 1.5), (x1 - 1, y1 - 1, ez - 1.5),
                   (xr1 + 2, ryc, ez + 2.0), (x1 - 4, ryc - 3, ez + 1.2)])
    crystal((12.0, ryc - 2, ez + 0.5), 4.0, 133, 0.4, 4)
    # banner on the keep face, centred between the upper windows
    banner((-3.0, y0 - 0.5, 42.0), 5.4, 14.0, (0, 0, 0), 140)


def round_tower(cx, cy, r, top, seed, intact=True):
    n = 16
    hull('k_dark', [(cx + (r + 1.4) * math.cos(a), cy + (r + 1.4) * math.sin(a), -3) for a in [2 * math.pi * i / n for i in range(n)]]
         + [(cx + (r + 0.3) * math.cos(a), cy + (r + 0.3) * math.sin(a), 3.0) for a in [2 * math.pi * i / n for i in range(n)]])
    if intact:
        cyl('k_mid', (cx, cy, 0), r, top, n)
        for z in (18.0, 34.0):
            cyl('k_dark', (cx, cy, z), r + 0.4, 0.7, n)
            cyl('snieg', (cx, cy, z + 0.7), r + 0.42, 0.35, n, r + 0.1)
            for k in range(9):
                a = -math.pi * (k + 0.5) / 9 - 0.2
                icicles((cx + (r + 0.5) * math.cos(a), cy + (r + 0.5) * math.sin(a)),
                        (cx + (r + 0.5) * math.cos(a - 0.3), cy + (r + 0.5) * math.sin(a - 0.3)), z, seed + k + int(z), 2, 2.2)
        masonry_round(cx, cy, r, 0, top, 70, seed)
    else:
        rr = random.Random(seed)
        ri = r - 2.4
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            am = (a0 + a1) / 2
            # broken top: high at the back (+Y), low at front-right
            f = 0.5 + 0.5 * math.sin(am)          # 1 at back, 0 at front
            h0 = 9 + 27 * f ** 1.3 + rr.uniform(-3.0, 3.0)
            h1 = h0 + rr.uniform(-2.5, 2.5)
            pts = []
            for a, h in ((a0, h0), (a1, h1)):
                for rad in (r, ri):
                    pts += [(cx + rad * math.cos(a), cy + rad * math.sin(a), 0),
                            (cx + rad * math.cos(a), cy + rad * math.sin(a), h - (0.0 if rad == r else rr.uniform(0, 1.5)))]
            hull('k_mid' if i % 3 else 'k_v', pts)
            hm = min(h0, h1)
            # snow on the broken top of each segment
            sp = []
            for a in (a0, a1):
                for rad in (r + 0.2, ri - 0.2):
                    sp += [(cx + rad * math.cos(a), cy + rad * math.sin(a), hm - 0.4), (cx + rad * math.cos(a), cy + rad * math.sin(a), hm + 0.5)]
            hull('snieg', sp)
            if -2.6 < am - math.pi * 2 * (am > math.pi) < 0.6 or am > 4.6:
                for k in range(3):
                    z = rr.uniform(2, hm - 2)
                    box(rr.choice(('k_light', 'k_v', 'k_dark')), (cx + (r + 0.08) * math.cos(am), cy + (r + 0.08) * math.sin(am), z),
                        (0.22, rr.uniform(1.8, 2.6), 1.3), (0, 0, am))
        # dark interior floor + rubble heap spilling out to the front-right
        cyl('k_dark', (cx, cy, 0), ri + 0.1, 2.0, n)
        for k in range(26):
            a = rr.uniform(-1.6, 0.2)
            d = rr.uniform(r - 1, r + 9)
            box(rr.choice(('k_mid', 'k_v', 'k_light', 'k_dark')), (cx + d * math.cos(a), cy + d * math.sin(a), rr.uniform(0.2, 2.6) * max(0.2, 1 - (d - r) / 10)),
                (rr.uniform(1.2, 2.6), rr.uniform(1.0, 2.0), rr.uniform(0.8, 1.5)), (rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), rr.uniform(0, 3)))
        hull('snieg', [(cx + r * math.cos(a), cy + r * math.sin(a), 0) for a in (-1.6, -0.8, 0.0, 0.4)] +
             [(cx + (r + 9) * math.cos(a), cy + (r + 9) * math.sin(a), -0.3) for a in (-1.5, -0.7, 0.1)] +
             [(cx + (r + 2) * math.cos(-0.7), cy + (r + 2) * math.sin(-0.7), 3.4)])
        # glowing crystals growing up from inside the broken shell
        crystal((cx - 1.0, cy + 0.5, 1.5), 9.0, seed + 1, 0.3, 5)
        crystal((cx + 3.0, cy - 2.5, 1.5), 5.0, seed + 2, 0.4, 3)
        crystal((cx + r + 3, cy - 6, 0.5), 3.0, seed + 3, 0.5, 3)


def intact_tower():
    cx, cy, r = TI
    top = 54.0
    round_tower(cx, cy, r, top, 200, True)
    # corbelled parapet
    for k in range(18):
        a = 2 * math.pi * k / 18
        box('k_dark', (cx + (r + 0.4) * math.cos(a), cy + (r + 0.4) * math.sin(a), top - 0.6), (1.0, 0.9, 1.4), (0, 0, a))
    cyl('k_mid', (cx, cy, top), r + 1.0, 3.0, 16)
    for k in range(10):
        a = -math.pi * (k + 0.5) / 10
        icicles((cx + (r + 1.1) * math.cos(a), cy + (r + 1.1) * math.sin(a)),
                (cx + (r + 1.1) * math.cos(a - 0.3), cy + (r + 1.1) * math.sin(a - 0.3)), top, 210 + k, 2, 3.0)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        M = mtx((cx + (r + 0.3) * math.cos(a), cy + (r + 0.3) * math.sin(a), top + 3.0), (0, 0, a))
        hh = 2.4
        hull('k_mid' if k % 3 else 'k_v', [M @ Vector((dx, dy, dz)) for dx in (-0.7, 0.7) for dy in (-1.2, 1.2) for dz in (0, hh)])
        hull('snieg', [M @ Vector((dx, dy, dz)) for dx in (-0.85, 0.85) for dy in (-1.35, 1.35) for dz in (hh, hh + 0.45)])
    # conical slate roof with snow mantle, teal pennant
    rz = top + 3.0
    cyl('dach', (cx, cy, rz), r + 0.2, 11.0, 16, 0.0)
    cyl('snieg', (cx, cy, rz + 4.2), (r + 0.2) * (1 - 4.2 / 11) + 0.45, 6.8 + 0.3, 16, 0.0)
    for k in range(16):   # snow tongues running down the slate
        a = 2 * math.pi * (k + 0.3) / 16
        rr0 = (r + 0.2) * (1 - 4.2 / 11) + 0.4
        hull('snieg', [(cx + rr0 * math.cos(a - 0.12), cy + rr0 * math.sin(a - 0.12), rz + 4.2),
                       (cx + rr0 * math.cos(a + 0.12), cy + rr0 * math.sin(a + 0.12), rz + 4.2),
                       (cx + (r + 0.5) * math.cos(a), cy + (r + 0.5) * math.sin(a), rz + (0.4 if k % 2 else 1.8))])
    beam('metal', (cx, cy, rz + 10), (cx, cy, rz + 16), 0.35)
    M = mtx((cx, cy, rz + 15.6))
    prism('sztandar', [(0.2, 0), (5.6, -0.6), (4.6, -1.3), (5.2, -2.0), (0.2, -2.6)], 0.15, M)
    # lit window where the defenders keep watch, and the tower banner
    lit_window((cx + 0.8, cy - r - 0.1, 44.0), (0, -1), 2.0, 3.2)
    slit((cx - r - 0.05, cy, 24.0), (-1, 0), 2.8)
    slit((cx - 3.0, cy - r + 0.6, 22.0), (0, -1), 2.8)
    banner((cx - 0.5, cy - r - 0.6, 36.0), 4.8, 11.5, (0, 0, 0), 230)


def crag_and_falls():
    """Rock crag beside the keep, a frozen waterfall down its front into a frozen pool."""
    rocks = [((52, 32, 0), (12, 20, 34), 301), ((56, 46, 0), (16, 16, 50), 302), ((74, 34, 0), (14, 22, 44), 303),
             ((72, 14, 0), (10, 10, 22), 304), ((50, 16, 0), (7, 8, 16), 305), ((64, 52, 0), (18, 14, 58), 306),
             ((80, 22, 0), (10, 14, 30), 307)]
    for i, (c, s, sd) in enumerate(rocks):   # (v02: beds of rock with snow on every ledge)
        crag('skala' if sd % 2 else 'skala2', c, s[0] * 1.75, s[1] * 1.75, s[2] * 0.9, sd, top=0.45)
    # the frozen fall: strands of ice run together over three rock steps down to the pool, the old clear ice between
    fx, fy = 64.0, 27.0
    lip = 46.0
    rr = random.Random(310)
    strands = []
    for i in range(8):
        u = (i - 3.5) / 3.5
        j = (lambda q: rr.uniform(-q, q))
        o = (0.0, -0.9)[i % 2] + j(0.3)   # every other strand stands out
        strands.append([(fx + u * 4.6, fy + 3.0, lip + 0.4, 1.0), (fx - 0.8 + u * 5.0 + j(0.3), fy - 0.8 + o * 0.6, lip - 1.2 + j(0.5), 1.05),
                        (fx - 0.8 + u * 5.2, fy - 1.8 + o, 35.5, 0.8 + j(0.2)), (fx + 0.6 + u * 6.4 + j(0.4), fy - 4.6 + o, 33.2 + j(0.8), 1.25),
                        (fx + 0.6 + u * 6.8, fy - 5.4 + o, 23.5, 0.95 + j(0.2)), (fx - 0.4 + u * 8.0 + j(0.4), fy - 8.0 + o, 21.2 + j(0.8), 1.45),
                        (fx - 0.4 + u * 8.4, fy - 8.8 + o, 12.0, 1.15 + j(0.2)), (fx + 0.2 + u * 9.6 + j(0.5), fy - 11.4 + o, 9.6 + j(0.8), 1.6),
                        (fx + 0.2 + u * 10.2, fy - 12.6 + o, -0.3, 1.7)])
    hull('lod2', [(fx + a * w, y, z) for (w, y, z) in ((4.8, fy + 0.6, lip - 0.5), (5.6, fy - 0.9, 34.5)) for a in (-1, 1)] + [(fx + a * 5.4, fy + 6, z) for a in (-1, 1) for z in (34.5, lip - 0.5)])
    hull('lod2', [(fx + a * w, y, z) for (w, y, z) in ((6.6, fy - 3.6, 33.0), (7.0, fy - 4.4, 22.5)) for a in (-1, 1)] + [(fx + a * 7, fy + 4, z) for a in (-1, 1) for z in (22.5, 33.0)])
    hull('lod2', [(fx + a * w, y, z) for (w, y, z) in ((8.0, fy - 7.0, 21.0), (8.6, fy - 7.8, 11.0)) for a in (-1, 1)] + [(fx + a * 8, fy + 2, z) for a in (-1, 1) for z in (11.0, 21.0)])
    hull('lod2', [(fx + a * w, y, z) for (w, y, z) in ((9.6, fy - 10.4, 9.4), (10.4, fy - 11.6, -0.5)) for a in (-1, 1)] + [(fx + a * 9, fy - 2, z) for a in (-1, 1) for z in (-0.5, 9.4)])
    icefall(strands, 770, 0.52, 41, True, 130)
    for (z, w, y) in ((33.0, 6.2, fy - 6.4), (21.0, 7.8, fy - 10.0), (9.4, 9.4, fy - 13.6)):   # curtains under every step
        icicles((fx - w, y), (fx + w, y), z, 312 + int(z), int(w * 1.8), 5.5)
    # lip icicle curtain + pool + glow crystals at the foot
    icicles((fx - 5, fy + 0.6), (fx + 4, fy + 0.6), lip + 1.0, 311, 8, 4.0)
    cyl('lod', (fx, fy - 14, -0.4), 12.0, 0.9, 12, 11.0)
    cyl('lod2', (fx, fy - 14, 0.45), 7.0, 0.1, 10)
    for k in range(7):
        a = rr.uniform(0, 6.28)
        hull('lod', [(fx + 12 * math.cos(a) + dx, fy - 14 + 12 * math.sin(a) + dy, 0) for dx, dy in ((1.5, 0), (-1.5, 0.4), (0, 1.8))]
             + [(fx + 12 * math.cos(a), fy - 14 + 12 * math.sin(a), rr.uniform(1.4, 3.0))])
    crystal((fx - 7, fy - 6, 0.3), 4.5, 320, 0.45, 4)
    crystal((fx + 6, fy - 4, 1.0), 3.5, 321, 0.45, 3)
    crystal((56.5, 13.0, 14.0), 3.0, 322, 0.5, 3)


def gate_props():
    # braziers on stone posts flanking the approach
    for s in (-1, 1):
        x, y = s * 12.5, -9.5
        boxr('k_mid', x - 1.3, x + 1.3, y - 1.3, y + 1.3, -1, 3.0)
        boxr('k_dark', x - 1.6, x + 1.6, y - 1.6, y + 1.6, 3.0, 3.6)
        brazier((x, y, 3.6), 1.1)
        hull('snieg', [(x - 1.6, y - 1.6, 3.6), (x + 1.6, y - 1.6, 3.6), (x - 1.6, y - 0.9, 3.6), (x + 1.6, y - 0.9, 3.6), (x, y - 1.4, 4.0)])
    # weapon rack against the left wall: spears, two shields with the bear
    rx, ry = -24.0, -2.0
    for u in (rx - 3.0, rx + 3.0):
        boxr('drewno', u - 0.3, u + 0.3, ry - 0.3, ry + 0.3, 0, 5.2)
    for z in (1.2, 4.2):
        boxr('deski', rx - 3.4, rx + 3.4, ry - 0.35, ry + 0.25, z, z + 0.5)
    snowcap(rx - 3.4, rx + 3.4, ry - 0.35, ry + 0.25, 4.7, 0.3, 0.05, 401)
    for k in range(6):
        u = rx - 2.3 + k * 0.92
        beam('drewno', (u, ry - 0.6, 0.2), (u + 0.1, ry + 0.2, 7.2), 0.22)
        hull('metal', [(u + 0.1 - 0.3, ry + 0.2, 7.2), (u + 0.1 + 0.3, ry + 0.2, 7.2), (u + 0.1, ry + 0.25, 8.6), (u + 0.1, ry - 0.05, 7.0)])
    for k, u in enumerate((rx - 5.0, rx + 4.6)):
        M = mtx((u, ry - 0.6, 2.6), (math.radians(-80), 0, 0.2 * (1 - 2 * k)))
        cyl('sztandar', M @ Vector((0, 0, 0)), 1.6, 0.25, 10, None, (math.radians(-80), 0, 0.2 * (1 - 2 * k)))
        cyl('metal', M @ Vector((0, 0, -0.06)), 1.75, 0.2, 10, None, (math.radians(-80), 0, 0.2 * (1 - 2 * k)))
        emblem(mtx((u, ry - 0.95, 2.6), (math.radians(10), 0, 0.2 * (1 - 2 * k))), 2.2, 0.15)
    # frozen supply crates and barrels by the right wall
    crate((19.0, -4.0, 0), 3.0, 0.15, 410)
    crate((22.4, -3.4, 0), 2.6, -0.2, 411)
    crate((20.4, -3.8, 3.0), 2.4, 0.35, 412)
    crate((16.6, -10.5, 0), 2.2, 0.6, 413)
    barrel((16.8, -7.2, 0), 414)
    barrel((25.0, -3.2, 0), 415)
    # sledge with a covered load
    sx, sy = 22.0, -17.0
    for s in (-1, 1):
        beam('belki', (sx - 4, sy + s * 1.4, 0.3), (sx + 3.5, sy + s * 1.4, 0.3), 0.3)
        beam('belki', (sx - 4, sy + s * 1.4, 0.3), (sx - 4.8, sy + s * 1.4, 1.3), 0.3)
    boxr('deski', sx - 3.8, sx + 3.4, sy - 1.6, sy + 1.6, 0.9, 1.3)
    hull('plotno', [(sx - 3.4, sy - 1.5, 1.3), (sx + 3.0, sy - 1.5, 1.3), (sx - 3.4, sy + 1.5, 1.3), (sx + 3.0, sy + 1.5, 1.3),
                    (sx - 2.6, sy, 3.2), (sx + 2.2, sy, 3.0)])
    hull('snieg', [(sx - 2.8, sy - 0.6, 2.8), (sx + 2.4, sy - 0.6, 2.6), (sx - 2.8, sy + 0.6, 2.8), (sx + 2.4, sy + 0.6, 2.6),
                   (sx - 2.2, sy, 3.6), (sx + 1.8, sy, 3.4)])
    # two waymark pillars by the wall's foot, a lantern standing on each (v02: before, posts with an arm on the road)
    for (x, y) in LAMPS:
        hull('k_dark', [(x + sx * 1.2, y + sy * 1.2, -1.0) for sx in (-1, 1) for sy in (-1, 1)] + [(x + sx * 1.0, y + sy * 1.0, 1.0) for sx in (-1, 1) for sy in (-1, 1)])
        hull('k_mid', [(x + sx * 0.8, y + sy * 0.8, 1.0) for sx in (-1, 1) for sy in (-1, 1)] + [(x + sx * 0.62, y + sy * 0.62, 5.0) for sx in (-1, 1) for sy in (-1, 1)])
        boxr('k_light', x - 1.0, x + 1.0, y - 1.0, y + 1.0, 5.0, 5.6)
        snowcap(x - 1.0, x + 1.0, y - 1.0, y + 1.0, 5.6, 0.3, 0.05, 430)
        lantern((x, y, 6.6), size=1.35)


def camp():
    """The defenders' camp in the courtyard, seen through the gate: fire, pot, lean-to, bedrolls, logs."""
    fx, fy = -1.5, 18.5
    for k in range(8):
        a = 2 * math.pi * k / 8
        box('k_dark', (fx + 1.9 * math.cos(a), fy + 1.9 * math.sin(a), 0.3), (1.0, 0.8, 0.7), (0, 0, a))
    for k in range(4):
        a = k * 1.57 + 0.4
        beam('belki', (fx + 1.4 * math.cos(a), fy + 1.4 * math.sin(a), 0.2), (fx - 0.3 * math.cos(a), fy - 0.3 * math.sin(a), 1.0), 0.4)
    cyl('ogien', (fx, fy, 0.3), 0.9, 1.0, 6, 0.4)
    cyl('plomien', (fx + 0.3, fy, 0.6), 0.6, 2.2, 5, 0.0)
    cyl('ogien', (fx - 0.2, fy + 0.2, 0.6), 0.5, 2.8, 5, 0.0)
    LIGHTS.append(((fx, fy, 2.5), 2200, (1.0, 0.58, 0.28)))
    for a in (0.0, 2.1, 4.2):
        beam('belki', (fx + 2.6 * math.cos(a), fy + 2.6 * math.sin(a), 0), (fx, fy, 5.2), 0.25)
    beam('metal', (fx, fy, 5.0), (fx, fy, 3.0), 0.1)
    cyl('metal', (fx, fy, 2.0), 0.6, 1.0, 8, 0.85)
    # lean-to of canvas on poles against the keep wall, bedrolls under it, a lantern on the wall
    lx0, lx1, yl, yw = 3.0, 11.0, 21.0, 26.9
    for u in (lx0, lx1):
        beam('drewno', (u, yl, 0), (u, yl, 4.4), 0.35)
    beam('drewno', (lx0 - 0.4, yl, 4.4), (lx1 + 0.4, yl, 4.4), 0.35)
    hull('plotno', [(lx0, yl - 0.4, 4.4), (lx1, yl - 0.4, 4.4), (lx0, yw, 8.0), (lx1, yw, 8.0),
                    (lx0, yl - 0.4, 4.2), (lx1, yl - 0.4, 4.2), (lx0, yw, 7.8), (lx1, yw, 7.8)])
    hull('snieg', [(lx0 + 0.3, yl, 4.6), (lx1 - 0.3, yl, 4.6), (lx0 + 0.3, yw - 0.4, 8.1), (lx1 - 0.3, yw - 0.4, 8.1),
                   (lx0 + 0.6, (yl + yw) / 2, 6.8), (lx1 - 0.6, (yl + yw) / 2, 6.8)])
    for k, u in enumerate((5.0, 8.6)):
        boxr('futro', u - 0.9, u + 0.9, 22.0, 26.2, 0, 0.5)
        cyl('futro', (u, 22.3, 0.45), 0.55, 1.6, 6, None, (0, math.pi / 2, 0))
    lantern((-6.0, 26.0, 7.5), bracket=(-6.0, 27.0, 7.6))
    crate((9.5, 15.0, 0), 2.2, 0.4, 503, frozen=False)
    crate((11.2, 17.2, 0), 1.8, -0.3, 504, frozen=False)
    # log seat and a stack of firewood
    beam('drewno', (-5.6, 16.0, 0.6), (-5.0, 21.0, 0.6), 1.1)
    for k in range(5):
        beam('deski', (-11.0, 14.0 + k * 0.9, 0.5 + (k % 2) * 0.9), (-8.0, 14.0 + k * 0.9, 0.5 + (k % 2) * 0.9), 0.8)
    crate((-14.5, 15.0, 0), 2.4, 0.3, 501, frozen=False)
    barrel((-9.0, 21.5, 0), 502)
    # courtyard snow (trampled darker path in the middle is the ground below)
    for x0, x1 in ((-24.0, -6.0), (14.0, 24.0)):
        hull('snieg', [(x0, 13.5, 0), (x1, 13.5, 0), (x0, 26.5, 0), (x1, 26.5, 0), ((x0 + x1) / 2, 25.5, 1.2), (x0 + 1, 14, 0.6)])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gatehouse()
    curtain()
    keep()
    intact_tower()
    round_tower(TC[0], TC[1], TC[2], 0, 250, False)
    crag_and_falls()
    gate_props()
    camp()
    rear()
    knights()
    # courtyard paving (stone) so the gate passage reads as a floor
    boxr('k_dark', -24.0, 24.0, GY0 - 1.0, 27.0, -0.6, 0.02)
    sc = bpy.context.scene
    model = bpy.data.collections.new('lodowa_straznica')
    sc.collection.children.link(model)
    objs = build_objects(BM, 'straz_', PAL, model)
    n = tris(objs)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    bb0 = [round(min(v[i] for v in vs), 1) for i in range(3)]
    bb1 = [round(max(v[i] for v in vs), 1) for i in range(3)]
    print('TRIS', n, 'MATERIALS', len(objs), 'BBOX', bb0, bb1)
    with open(os.path.join(HERE, 'stats.txt'), 'w') as f:
        f.write('%s tris=%d zmax=%.1f x=%.0f..%.0f y=%.0f..%.0f\n' % (VER, n, bb1[2], bb0[0], bb1[0], bb0[1], bb1[1]))
        for o in objs:
            f.write('%s %d\n' % (o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)))
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all(objs)


# ---------------------------------------------------------------- render-only context
CTXBM = {}
FIGS = [(-5.0, -29.0), (2.5, 78.0), (62.0, -15.0)]


def road_z(y):
    return min(0.0, (y + 12.0) * 0.15)


def ground_z(x, y):
    """The ridge: flat shelf under the fortress, the road climbing from -Y, falling flanks, mountains behind."""
    base = road_z(y)
    ax = abs(x)
    shelf = 72 if y > -16 else 16
    d = max(0.0, ax - shelf)
    fall = 70 * (1 - math.exp(-d / 45)) + d * 0.04
    k = max(0.0, 1 - max(0.0, math.hypot(x - 68, y + 20) - 34) / 26)   # the plaza (68, -20) and the ward behind the keep
    fall *= 1 - k * k * (3 - 2 * k)
    n = 1.6 * math.sin(x * 0.07 + y * 0.05) + 1.1 * math.sin(x * 0.13 - y * 0.09)
    z = base * (1 - k) - fall + (n if ax > shelf + 4 and k == 0 else 0)
    if y > 100:
        z += (y - 100) * 0.12
    return z


def grid(m, x0, x1, y0, y1, step, f):
    b = ctx_bm(m)
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    V = [[b.verts.new((x0 + i * step, y0 + j * step, f(x0 + i * step, y0 + j * step))) for j in range(ny)] for i in range(nx)]
    for i in range(nx - 1):
        for j in range(ny - 1):
            b.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))


def ctx_bm(m):
    if m not in CTXBM:
        CTXBM[m] = bmesh.new()
    return CTXBM[m]


def context_scene():
    global BM
    keep_ = BM
    BM = CTXBM
    rr = random.Random(7)
    grid('c_snow', -400, 400, -400, 300, 8, ground_z)
    # road: packed snow and stone flags climbing to the gate
    b = ctx_bm('c_road')
    ys = [-300 + k * 4 for k in range(74)] + [-4.0]
    prev = None
    for y in ys:
        row = [b.verts.new((x, y, road_z(y) + 0.08)) for x in (-9, -3, 3, 9)]
        if prev:
            for i in range(3):
                b.faces.new((prev[i], prev[i + 1], row[i + 1], row[i]))
        prev = row
    for k in range(150):
        y = rr.uniform(-160, -6)
        x = rr.uniform(-7.5, 7.5)
        box('c_road2' if k % 2 else 'c_rock2', (x, y, road_z(y) + 0.12), (rr.uniform(1.4, 2.4), rr.uniform(1.2, 2.0), 0.25),
            (0, 0, rr.uniform(0, 3)))
    # snow banks on the road edges
    for s in (-1, 1):
        for k in range(40):
            y = -200 + k * 5
            hull('c_snow2', [(s * 9.5, y, road_z(y)), (s * 9.5, y + 6, road_z(y + 6)), (s * 12.5, y, road_z(y) - 0.5),
                             (s * 12.5, y + 6, road_z(y + 6) - 0.5), (s * 10.3, y + 3, road_z(y + 3) + rr.uniform(0.8, 1.6))])
    # rock outcrops on the flanks
    for k in range(40):
        x = rr.choice((-1, 1)) * rr.uniform(24, 160)
        y = rr.uniform(-220, 120)
        if abs(x) < 60 and y > -20:
            continue
        z = ground_z(x, y)
        s = rr.uniform(4, 12)
        rock('c_rock' if k % 2 else 'c_rock2', (x, y, z), (s, s * rr.uniform(0.7, 1.2), s * rr.uniform(0.5, 1.1)), 600 + k, 11)
        rock('c_snow', (x, y, z + s * 0.45), (s * 0.7, s * 0.6, s * 0.3), 700 + k, 10, flat=0.2)
    # snowy pines
    for k in range(110):
        x = rr.choice((-1, 1)) * rr.uniform(22, 200)
        y = rr.uniform(-260, 160)
        if (abs(x) < 72 and y > -24) or math.hypot(x - 68, y + 20) < 48 or math.hypot(x, y - 78) < 50:
            continue
        z = ground_z(x, y) - 0.5
        sc_ = rr.uniform(1.0, 1.8)
        cyl('c_trunk', (x, y, z), 0.5 * sc_, 2.0 * sc_, 5)
        for i, (rad, zz) in enumerate(((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6))):
            cyl('c_pine' if k % 2 else 'c_pine2', (x, y, z + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
            cyl('c_snow', (x, y, z + (zz + 1.5) * sc_), rad * sc_ * 0.62, 2.1 * sc_, 6, 0.0)
    boxr('c_snow2', -3000, 3000, -3000, 3000, -90, -76)
    for k in range(14):
        a = math.radians(200 + k * 11)
        d = rr.uniform(700, 900)
        x, y = d * math.cos(a), d * math.sin(a) + 100
        h = rr.uniform(200, 320)
        r = rr.uniform(120, 170)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -80), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow2', (x, y, -80 + h * 0.62 - 0.5), r * 0.38 * 1.03, h * 0.38 + 0.8, 5, 0.0)
    for k in range(60):
        x = rr.choice((-1, 1)) * rr.uniform(15, 70)
        y = rr.uniform(-190, -30)
        if y > -112 and abs(x) < 34:
            continue
        z = ground_z(x, y) - 0.5
        sc_ = rr.uniform(0.8, 1.5)
        cyl('c_trunk', (x, y, z), 0.5 * sc_, 2.0 * sc_, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl('c_pine' if k % 2 else 'c_pine2', (x, y, z + zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
            cyl('c_snow', (x, y, z + (zz + 1.5) * sc_), rad * sc_ * 0.62, 2.1 * sc_, 6, 0.0)
    # far peaks behind
    for k in range(12):
        x = -560 + k * 100 + rr.uniform(-25, 25)
        y = 560 + rr.uniform(-60, 120)
        h = rr.uniform(220, 340)
        r = rr.uniform(110, 160)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -20), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        f = 0.38
        cyl('c_snow2', (x, y, -20 + h * (1 - f) - 0.5), r * f * 1.03, h * f + 0.8, 5, 0.0)
    # the red player, 5 studs in the game (the place's scale is 1.4)
    q = 1 / 1.4
    for (fx, fy) in FIGS:
        z = max(ground_z(fx, fy), 0.02 if fy > -5 and fy < 27 else -99) + 0.08
        for sx in (-1, 1):
            boxr('c_man', *sorted((fx + sx * 0.05 * q, fx + sx * 0.75 * q)), fy - 0.3 * q, fy + 0.3 * q, z, z + 2.0 * q)
            boxr('c_man', *sorted((fx + sx * 0.8 * q, fx + sx * 1.35 * q)), fy - 0.3 * q, fy + 0.3 * q, z + 2.0 * q, z + 4.0 * q)
        boxr('c_man', fx - 0.8 * q, fx + 0.8 * q, fy - 0.4 * q, fy + 0.4 * q, z + 2.0 * q, z + 4.0 * q)
        boxr('c_man', fx - 0.45 * q, fx + 0.45 * q, fy - 0.45 * q, fy + 0.45 * q, z + 4.05 * q, z + 5.0 * q)
    BM = keep_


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
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
    if name == 'metal':
        p.inputs['Metallic'].default_value = 0.6
    if name == 'mosiadz':
        p.inputs['Metallic'].default_value = 0.8
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_objects(store, prefix, pal, coll):
    objs = []
    for mname, b in sorted(store.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        for e in b.edges:   # sculpted (smooth) faces keep their hard edges
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < 0.6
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
    stops = [(0.0, '#D6936C'), (0.08, '#A68CA0'), (0.22, '#55628C'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.0


def render_all(model_objs):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '1'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exp', '0.0'))
    setup_world()
    fm = bpy.data.materials.get('plomien')
    if fm:
        pn = fm.node_tree.nodes.get('Principled BSDF')
        pn.inputs['Base Color'].default_value = (0.05, 0.015, 0.0, 1)
        pn.inputs['Emission Color'].default_value = (1.0, 0.16, 0.02, 1)
        pn.inputs['Emission Strength'].default_value = 2.2
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.2
    sun.data.color = (1.0, 0.6, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(74), 0, math.radians(-38)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.8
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
        ((-13.0, -53.0, 8.5), (7.0, 6.0, 15.0), 21),      # (1) the road, a player's height
        ((9.0, 95.0, 9.0), (-3.5, 49.0, 16.0), 20),       # (2) the ward behind the keep (the Elite's place)
        ((66.0, -27.0, 5.6), (62.0, 2.0, 7.0), 21),       # (3) the plaza with the frozen knights
        ((96.0, -76.0, 66.0), (20.0, 10.0, 8.0), 25),   # (4) from above
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


main()
