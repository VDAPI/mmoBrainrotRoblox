"""Krąg Szeptów (swiat.krag-kamieni): the stone-circle landmark of Szepczące Łąki, near the Wolf Hills.

An ancient megalithic circle on a wide grassy hilltop, open meadow all round (not the paved city circle):
nine weathered stones on a ring of r 23 plus a trilithon gate (two uprights and a capstone) facing the path.
One stone leans outward, one leans sideways, one fell outward and broke in two (its stump still stands), one is a
broken stump with chunks at its foot; the tallest, the Whisper Stone, stands opposite the gate. Carved spirals and
invented marks glow faintly blue-white (separate emissive mesh `krag_runa`). Moss caps and skirts, ochre lichen.
In the middle a low cracked slab on two supports with offerings (flower wreaths, a lantern, candles, a bowl of
grain, pebbles), a small wind-bent hawthorn tied with ribbons, a trodden dirt ring inside the stones, grass tufts
and wildflowers at the stones' feet, buttercups on the slopes, a worn path with sunk stone steps up to the gate,
lantern posts at the gate and at the path foot, candle clusters by three stones.

Units: 1 Blender unit = 1 stud. Origin = hill centre at the surrounding ground level. Blender Z up, GLB Y up.
The gate and path face Blender -Y. One mesh per material named krag_<material>.

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb and <ver>_1.png (from the path below), <ver>_2.png (3/4 overview), <ver>_3.png (player height
inside the circle, 5-stud figure). Ground plane, road, trees, hills, mountains and the figure are render-only.
"""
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
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '32'))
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
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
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


# ---------------------------------------------------------------- palette (style C, cool dusk)
PAL = {
    'k_mid': '#7D8283', 'k_light': '#949998', 'k_dark': '#61666A', 'k_base': '#4E4C48',
    'mech': '#4F6B36', 'mech2': '#6B7F3A', 'porost': '#A49C6C',
    'trawa': '#557A45', 'trawa2': '#4A6E3D', 'trawa3': '#668A4A', 'zdzblo': '#7C9A52', 'zdzblo2': '#5E8240',
    'ziemia': '#66573F', 'drewno': '#3B2A1F', 'kora': '#4A3A2C', 'metal': '#1E1E22',
    'glog': '#3E5E36', 'kwiat_b': '#EDE6D6', 'kwiat_z': '#E8C95A', 'kwiat_f': '#9A7BC4', 'kwiat_r': '#D98AA0',
    'wstazka_c': '#A8362E', 'wstazka_n': '#3D5C9A', 'wstazka_z': '#D9B240', 'wosk': '#E9DFC6',
    'ogien': '#FFB35C', 'runa': '#A9D2FF',
}
EMIT = {'ogien': 2.2, 'runa': 2.4}
ROUGH = {'metal': 0.45, 'wstazka_c': 0.8, 'wstazka_n': 0.8, 'wstazka_z': 0.8}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4C7040', 'c_ground': '#5F5242', 'c_road': '#7E7B76',
       'c_oak': '#3B5E34', 'c_oak2': '#45693A', 'c_birch': '#5E8040', 'c_trunk': '#3A2D22', 'c_bark': '#D9D4C8',
       'c_far': '#3A4660', 'c_far2': '#465373', 'c_snow': '#DCE5F0', 'c_field': '#8C8550', 'c_field2': '#6F7A42',
       'c_man': '#3C4560', 'c_rock': '#7A7872', 'c_hill': '#4E7342'}

R = random.Random(20261218)

# ---------------------------------------------------------------- layout
KT = 8.0                 # hilltop plateau height
PLAT = 31.0              # plateau radius
HR = 62.0                # hill foot radius
RING = 23.0              # stone ring radius (stone centres)
FRONT = -math.pi / 2     # the gate and the path face Blender -Y (toward the road)
LIGHTS = []              # warm point lights (pos, W, range)
BLUE = []                # faint cool lights by the brightest glyphs (pos, W, range)


def hill_r(a):
    """Foot radius modulated by angle, so the hill is not a perfect cone."""
    return HR * (1 + 0.08 * math.sin(3 * a + 0.7) + 0.05 * math.sin(5 * a + 2.1))


def hill_h(r, a=0.0):
    pr = PLAT * (1 + 0.04 * math.sin(4 * a + 1.3))
    if r <= pr:
        return KT + 0.9 * (1 - (r / pr) ** 2)      # a gently domed top
    hr = hill_r(a)
    if r >= hr:
        return -0.4
    t = (r - pr) / (hr - pr)
    s = 1 - (3 * t * t - 2 * t * t * t)
    return -0.4 + (KT + 0.4) * s


def ground(x, y):
    return hill_h(math.hypot(x, y), math.atan2(y, x))


# ---------------------------------------------------------------- hill
def hill():
    rings = [0, 4, 9, 14, 19, 23, 27, 30, 33, 37, 42, 47, 52, 57, 1.0, 1.06]   # last two: fractions of hill_r
    n = 40
    rr = random.Random(3)
    b = bmesh.new()
    grid = []
    for ri, r in enumerate(rings):
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n + (0.5 * math.pi / n if ri % 2 else 0)
            rad = r * hill_r(a) if r <= 1.06 and ri >= len(rings) - 2 else r
            if 0 < ri < len(rings) - 2:
                rad *= 1 + rr.uniform(-0.03, 0.03)
            z = hill_h(rad, a)
            if 6 < ri < len(rings) - 2:
                z += rr.uniform(-0.35, 0.35)
            if ri == len(rings) - 1:
                z = -0.8
            row.append(b.verts.new((rad * math.cos(a), rad * math.sin(a), z)))
        grid.append(row)
    for ri in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            if ri == 0:
                continue
            b.faces.new((grid[ri][i], grid[ri][j], grid[ri + 1][j], grid[ri + 1][i]))
    c = b.verts.new((0, 0, hill_h(0)))
    for i in range(n):
        b.faces.new((c, grid[1][i], grid[1][(i + 1) % n]))
    bmesh.ops.triangulate(b, faces=b.faces)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces:
        if f.normal.z < 0:
            f.normal_flip()
    merge(b, 'trawa')
    # darker and lighter grass patches over the hill (low flat hulls), keeping the path clear
    for k in range(56):
        a = rr.uniform(0, 2 * math.pi)
        if abs(math.atan2(math.sin(a - FRONT), math.cos(a - FRONT))) < 0.16:
            continue
        r = rr.uniform(8, 56)
        x, y = r * math.cos(a), r * math.sin(a)
        if abs(r - RING) < 3:
            continue
        rock('trawa2' if k % 3 else 'trawa3', (x, y, ground(x, y) - 0.12),
             (rr.uniform(1.6, 3.4), rr.uniform(1.4, 3.0), 0.42), 400 + k, 9, 0.1)
    # old grey bedrock breaking through the slope
    for k, (a, r, s) in enumerate([(0.3, 40, 3.2), (0.42, 43, 2.0), (2.3, 38, 3.6), (2.45, 41.5, 2.2),
                                   (3.6, 45, 2.8), (4.1, 36, 2.4), (5.6, 44, 3.0), (-1.2, 46, 1.8)]):
        x, y = r * math.cos(a), r * math.sin(a)
        rock(('k_dark', 'k_mid')[k % 2], (x, y, ground(x, y) - 0.3), (s * 1.4, s, s * 0.55), 900 + k, 10, 0.3)


def path():
    """The worn path from the hill foot (-Y) up to the gate, with sunk stone steps on the steepest bit."""
    w = 2.2
    pts = []
    y = -hill_r(FRONT) - 1.0
    while y < -RING + 1.0:
        pts.append(y)
        y += 1.4
    pts.append(-RING + 1.0)
    pts += [-RING + 3.0, -RING + 6.0, -14.0]

    def wob(y):
        return 2.2 * math.sin(y * 0.09 + 0.6)

    b = bmesh.new()
    rows = []
    for y in pts:
        ww = w * (1.25 if y > -RING + 1 else 1.0)
        rows.append([b.verts.new((x * ww / w + wob(y), y, ground(x + wob(y), y) + 0.1)) for x in (-w, -w * 0.35, w * 0.35, w)])
    for i in range(len(rows) - 1):
        for j in range(3):
            b.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces:
        if f.normal.z < 0:
            f.normal_flip()
    merge(b, 'ziemia')
    # sunk stone steps on the slope
    rr = random.Random(11)
    y = -RING - 3.0
    while y > -hill_r(FRONT) + 6:
        x = wob(y) + rr.uniform(-0.3, 0.3)
        z = ground(x, y)
        rock(rr.choice(('k_mid', 'k_light')), (x, y, z + 0.05), (w * 0.95, 0.9, 0.35), 700 + int(y * 10), 10, 0.3)
        y -= rr.uniform(2.3, 3.0)
    # loose stones along the edges
    for k in range(22):
        yy = rr.uniform(-hill_r(FRONT) + 2, -RING - 2)
        sx = rr.choice((-1, 1))
        xx = sx * (w + rr.uniform(0.5, 1.6)) + wob(yy)
        rock(rr.choice(('k_mid', 'k_dark')), (xx, yy, ground(xx, yy) + 0.05),
             (rr.uniform(0.35, 0.8),) * 2 + (0.35,), 600 + k, 8, 0.2)


def worn_ring():
    """A trodden dirt ring inside the stones and a bare patch round the slab (people walk the circle)."""
    for r0, r1, segs in ((15.5, 17.6, 48),):
        b = bmesh.new()
        inner, outer = [], []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            j = 0.35 * math.sin(a * 5 + 1)
            for rad, lst in ((r0 + j, inner), (r1 + j, outer)):
                x, y = rad * math.cos(a), rad * math.sin(a)
                lst.append(b.verts.new((x, y, ground(x, y) + 0.07)))
        for i in range(segs):
            k = (i + 1) % segs
            b.faces.new((inner[i], inner[k], outer[k], outer[i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        for f in b.faces:
            if f.normal.z < 0:
                f.normal_flip()
        merge(b, 'ziemia')
    b = bmesh.new()
    vs = []
    for i in range(14):
        a = 2 * math.pi * i / 14
        rad = 5.4 * (1 + 0.14 * math.sin(3 * a))
        x, y = rad * math.cos(a), rad * math.sin(a) * 0.85
        vs.append(b.verts.new((x, y, ground(x, y) + 0.08)))
    b.faces.new(vs)
    merge(b, 'ziemia')


# ---------------------------------------------------------------- standing stones
def _arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


# invented marks (no letters, no religious signs): polylines in a unit cell, x -0.5..0.5, z 0..1
GLYPHS = [
    [_arc(0, 0.5, 0.42, 0, 2 * math.pi, 10), [(-0.04, 0.5), (0.04, 0.5)]],                 # cup and ring
    [[(-0.5 + i * 0.125, 0.55 + 0.17 * math.sin(i * 1.57)) for i in range(9)],
     [(-0.5 + i * 0.125, 0.15 + 0.17 * math.sin(i * 1.57)) for i in range(9)]],           # double wave
    [[(0, 0), (0, 1)], [(0, 0.35), (0.36, 0.62)], [(0, 0.6), (0.36, 0.87)]],              # one-sided branch
    [_arc(0, 0.25, 0.45, 0, math.pi, 6), _arc(0, 0.25, 0.22, 0, math.pi, 4)],            # nested arcs
    [[(-0.3, 1), (0.3, 0.75), (-0.3, 0.5), (0.3, 0.25), (-0.3, 0)]],                       # zigzag
    [_arc(0, 0.2, 0.55, 0.55, math.pi - 0.55, 5), _arc(0, 0.8, 0.55, math.pi + 0.55, 2 * math.pi - 0.55, 5),
     [(-0.04, 0.5), (0.04, 0.5)]],                                                          # eye
    [_arc(0, 0.0, 0.5, 0.35, math.pi - 0.35, 5), [(-0.32, 0.62), (-0.24, 0.62)], [(-0.04, 0.86), (0.04, 0.86)],
     [(0.24, 0.62), (0.32, 0.62)]],                                                         # arc and three dots
    [_arc(-0.18, 0.5, 0.3, -math.pi / 2, math.pi / 2, 5), _arc(0.18, 0.5, 0.3, math.pi / 2, 3 * math.pi / 2, 5)],  # twin crescents
]


def ribbon(m, p0, p1, width, out):
    """A flat glowing stroke (2 tris) from p0 to p1, facing direction `out`."""
    p0, p1, out = Vector(p0), Vector(p1), Vector(out).normalized()
    d = (p1 - p0)
    if d.length < 1e-4:
        d = Vector((0, 0, 1)) * 0.08
        p1 = p0 + d
    side = d.cross(out).normalized() * (width / 2)
    ext = d.normalized() * (width * 0.35)
    q = [p0 - ext - side, p0 - ext + side, p1 + ext + side, p1 + ext - side]
    b = bm(m)
    vs = [b.verts.new(v) for v in q]
    f = b.faces.new(vs)
    f.normal_update()
    if f.normal.dot(out) < 0:
        f.normal_flip()


def stone_frame(a, r, tilt=0.0, side=0.0, sink=1.6):
    """Local frame of a stone on the ring: x along the ring, y outward, z up, origin at the foot."""
    x, y = r * math.cos(a), r * math.sin(a)
    z = ground(x, y) - sink
    tw = random.Random(int(a * 1000)).uniform(-0.14, 0.14)
    return mtx((x, y, z), (0, 0, a - math.pi / 2 + tw)) @ Euler((tilt, side, 0), 'XYZ').to_matrix().to_4x4()


def slab_pts(w, d, h, rr, top_cut=0.0):
    """A weathered upright slab: chipped rounded-rectangle sections, bulging and tapering, a ragged top."""
    pts = []
    bulge = rr.uniform(0.0, 0.07)
    bend = rr.uniform(-0.25, 0.25)
    for z in (0.0, h * 0.3, h * 0.6, h * 0.84):
        t = z / h
        sx = w / 2 * (1 - 0.22 * t + bulge * math.sin(t * math.pi)) * rr.uniform(0.94, 1.05)
        sy = d / 2 * (1 - 0.15 * t + bulge * 0.6 * math.sin(t * math.pi))
        off = bend * math.sin(t * 2.2) * w * 0.3
        for px, py in ((1, 0.5), (0.72, 1), (-0.72, 1), (-1, 0.5), (-1, -0.5), (-0.72, -1), (0.72, -1), (1, -0.5)):
            if abs(py) < 1:
                j = rr.uniform(0.8, 1.0)           # chipped edges
                zz = z + rr.uniform(-0.8, 0.8)
            else:
                j = rr.uniform(1.0, 1.05)
                zz = z + rr.uniform(-0.2, 0.2)
            pts.append((px * sx * j + off, py * sy * j, max(0.0, zz) if z == 0 else zz))
    top = h - top_cut
    sx, sy = w / 2 * 0.72, d / 2 * 0.8
    slope = rr.uniform(-0.22, 0.22) * w
    off = bend * math.sin(2.2) * w * 0.3
    for px in (-0.9, -0.35, 0.25, 0.85):
        for py in (-0.65, 0.6):
            zz = top - (abs(px) ** 1.5) * h * 0.09 + px * slope + rr.uniform(-0.45, 0.25)
            pts.append((px * sx + off, py * sy, zz))
    return pts


def sec(w, d, h, z):
    """Half-width / half-depth of the slab section at height z (matches slab_pts)."""
    return w / 2 * (1 - 0.2 * z / h), d / 2 * (1 - 0.14 * z / h)


def face_pt(M, w, d, h, x, z, face):
    sx, sy = sec(w, d, h, z)
    return M @ Vector((x, face * (sy * 1.13 + 0.08), z))


def glyph_strokes(M, w, d, h, face, cells, scale=1.3, z0=None, thick=0.2):
    """A column of glyphs on a face (face=-1 inner, +1 outer)."""
    zc = z0 if z0 is not None else h * 0.62
    out = (M.to_3x3() @ Vector((0, face, 0)))
    for ci, g in enumerate(cells):
        zb = zc - ci * scale * 1.5
        for line in GLYPHS[g]:
            pts = [face_pt(M, w, d, h, gx * scale, zb + gz * scale, face) for gx, gz in line]
            for p0, p1 in zip(pts, pts[1:]):
                ribbon('runa', p0, p1, thick, out)


def spiral(M, cx, cz, y, r0, turns=2.4, segs=18, thick=0.24, ccw=1, wdh=None):
    """A carved spiral on the stone's face (local XZ plane); y = face side (+-1) when wdh=(w, d, h) is given."""
    face = 1 if y > 0 else -1
    out = (M.to_3x3() @ Vector((0, face, 0)))
    pts = []
    for i in range(segs + 1):
        t = i / segs
        th = ccw * t * turns * 2 * math.pi
        rad = r0 * (0.1 + 0.9 * t)
        x, z = cx + rad * math.cos(th), cz + rad * math.sin(th)
        if wdh:
            pts.append(face_pt(M, *wdh, x, z, face))
        else:
            pts.append(M @ Vector((x, y, z)))
    for p0, p1 in zip(pts, pts[1:]):
        ribbon('runa', p0, p1, thick, out)


def moss(M, w, d, h, rr, amount=1.0):
    """Moss cap on the crown, a moss skirt at the foot, lichen spots on the faces."""
    sx, sy = sec(w, d, h, h * 0.9)
    if amount > 0.3:
        hull('mech', [M @ Vector((rr.uniform(-0.75, 0.75) * sx, rr.uniform(-1.05, 1.05) * sy, h * rr.uniform(0.86, 1.0) + 0.05))
                      for _ in range(9)] + [M @ Vector((0, 0, h * 0.8))])
    sx, sy = sec(w, d, h, 1.6)
    pts = []
    for k in range(10):
        a = 2 * math.pi * k / 10
        pts.append(M @ Vector((math.cos(a) * sx * 1.18, math.sin(a) * sy * 1.3, 1.25)))
        pts.append(M @ Vector((math.cos(a) * sx * 1.08, math.sin(a) * sy * 1.18, 1.6 + rr.uniform(0.3, 1.1) * amount)))
    hull('mech2' if rr.random() < 0.5 else 'mech', pts)
    if amount > 0.8:
        # a green streak where rain runs down from the crown
        face = rr.choice((-1, 1))
        cx = rr.uniform(-0.3, 0.3) * sx
        q = []
        for z, wd in ((h * 0.92, 0.5), (h * 0.7, 0.35), (h * 0.5, 0.18)):
            sx2, sy2 = sec(w, d, h, z)
            for e in (-1, 1):
                q.append(M @ Vector((cx + e * wd, face * (sy2 * 1.12 + 0.05), z)))
                q.append(M @ Vector((cx + e * wd, face * (sy2 * 0.9), z)))
        hull('mech', q)
    for k in range(int(3 * amount) + 1):
        face = rr.choice((-1, 1))
        z = rr.uniform(0.25, 0.8) * h
        sx, sy = sec(w, d, h, z)
        cx = rr.uniform(-0.5, 0.5) * sx
        rr2 = rr.uniform(0.35, 0.7)
        out = M.to_3x3() @ Vector((0, face, 0))
        q = [M @ Vector((cx + rr2 * math.cos(t * 1.25), face * (sy * 1.1 + 0.06), z + rr2 * 0.8 * math.sin(t * 1.25))) for t in range(5)]
        b = bm('porost')
        f = b.faces.new([b.verts.new(v) for v in q])
        f.normal_update()
        if f.normal.dot(out) < 0:
            f.normal_flip()


STONES = []   # (name, angle, w, d, h, kind) - filled in stones()


def stones():
    rr = random.Random(77)
    gate_half = math.asin(4.6 / RING)
    # ring positions, 0 = gate. kind: up / lean / fall / stump
    spec = [
        # angle offset from FRONT (deg), w, d, h, kind, mat, carving
        (36, 4.6, 2.6, 13.5, 'up', 'k_mid', 'glyph'),
        (72, 5.2, 2.8, 15.0, 'lean', 'k_light', 'spiral'),
        (106, 4.0, 2.4, 11.0, 'up', 'k_dark', 'glyph'),
        (142, 4.8, 2.7, 16.5, 'up', 'k_mid', 'glyph'),
        (180, 6.0, 3.0, 19.0, 'up', 'k_light', 'spiral2'),     # the Whisper Stone, opposite the gate
        (218, 4.6, 2.6, 15.5, 'up', 'k_mid', 'glyph'),
        (252, 4.2, 2.6, 5.5, 'stump', 'k_dark', None),
        (282, 4.8, 2.8, 14.0, 'fall', 'k_mid', 'glyph'),
        (322, 4.4, 2.5, 12.5, 'lean2', 'k_light', 'spiral'),
    ]
    for si, (deg, w, d, h, kind, mat, carve) in enumerate(spec):
        a = FRONT + math.radians(deg + rr.uniform(-3, 3))
        r = RING + rr.uniform(-0.8, 0.8)
        tilt = side = 0.0
        if kind == 'lean':
            tilt = math.radians(-13)          # leaning outward
            side = math.radians(4)
        if kind == 'lean2':
            side = math.radians(-11)
            tilt = math.radians(5)
        if kind == 'fall':
            # the stump it broke from, and the stone lying outward in the grass, broken in two
            M = stone_frame(a, r, 0, 0, 1.2)
            hull(mat, slab_pts(w, d, 3.2, rr, 0.0), M)
            moss(M, w, d, 3.2, rr, 1.4)
            x0, y0 = (r + 3.0) * math.cos(a), (r + 3.0) * math.sin(a)
            for part, (off, L, roll) in enumerate(((0.0, 6.8, 0.05), (7.6, 5.2, -0.12))):
                px, py = (r + 3.0 + off) * math.cos(a), (r + 3.0 + off) * math.sin(a)
                gz = ground(px, py)
                Mf = mtx((px, py, gz - 0.9), (0, 0, a - math.pi / 2)) @ Euler((-math.pi / 2 + 0.06, roll, 0), 'XYZ').to_matrix().to_4x4()
                hull(mat, slab_pts(w * (1 - part * 0.1), d, L, rr, 0.0), Mf)
                moss(Mf, w, d, L, rr, 0.8)
                if part == 0:
                    # the half-buried carved face looks at the sky, still faintly lit
                    glyph_strokes(Mf, w, d, L, 1, [2, 6], 1.1, L * 0.7, 0.18)
            STONES.append(('fallen', a, w, d, h, kind))
            continue
        M = stone_frame(a, r, tilt, side)
        hh = h + 1.6
        top_cut = 0.0
        if kind == 'stump':
            top_cut = 0.0
        hull(mat, slab_pts(w, d, hh, rr, top_cut), M)
        for k in range(3):
            q = M @ Vector((rr.uniform(-0.7, 0.7) * w, rr.choice((-1, 1)) * (d * 0.5 + rr.uniform(0.3, 0.9)), 1.6))
            rock('k_dark', (q.x, q.y, ground(q.x, q.y) + 0.05), (rr.uniform(0.6, 1.1), rr.uniform(0.5, 0.9), 0.55), 1700 + si * 7 + k, 7, 0.2)
        moss(M, w, d, hh, rr, 0.6 + rr.random() * 0.8)
        if kind == 'stump':
            # broken: chunks of the top lying at its foot
            for k in range(3):
                q = M @ Vector((rr.uniform(-3, 3), rr.uniform(1.5, 4.5), 0))
                rock(mat, (q.x, q.y, ground(q.x, q.y) + 0.2), (rr.uniform(0.9, 1.6), rr.uniform(0.8, 1.3), 0.8), 1500 + k, 9, 0.2)
        if carve == 'glyph':
            cells = rr.sample(range(len(GLYPHS)), 3)
            glyph_strokes(M, w, d, hh, -1, cells, 1.25, hh * 0.68)
            if math.sin(a) < 0.2:
                glyph_strokes(M, w, d, hh, 1, cells[::-1], 1.25, hh * 0.68)
        elif carve == 'spiral':
            for face in (-1, 1):
                sx, sy = sec(w, d, hh, hh * 0.6)
                spiral(M, 0.0, hh * 0.6, face, min(sx * 0.75, 1.7), 2.4, 30, 0.2, face, (w, d, hh))
        elif carve == 'spiral2':
            # the Whisper Stone: a big double spiral facing the gate and a column of marks under it
            sx, sy = sec(w, d, hh, hh * 0.66)
            y = -(sy * 1.05 + 0.08)
            spiral(M, -1.2, hh * 0.68, -1, 1.25, 2.3, 30, 0.22, 1, (w, d, hh))
            spiral(M, 1.2, hh * 0.68, -1, 1.25, 2.3, 30, 0.22, -1, (w, d, hh))
            ribbon('runa', face_pt(M, w, d, hh, -1.2, hh * 0.68 - 1.25, -1), face_pt(M, w, d, hh, 1.2, hh * 0.68 - 1.25, -1),
                   0.22, M.to_3x3() @ Vector((0, -1, 0)))
            glyph_strokes(M, w, d, hh, -1, [4, 0, 5], 1.15, hh * 0.5)
            BLUE.append(((M @ Vector((0, -sy - 2.5, hh * 0.62)))[:], 60, 14))
        STONES.append(('stone%d' % si, a, w, d, h, kind))
    # ---- the gate: two uprights and a capstone (trilithon) facing the path
    hgt = 15.0
    ups = []
    for sgn in (-1, 1):
        a = FRONT + sgn * gate_half
        M = stone_frame(a, RING, 0, sgn * math.radians(1.5))
        w, d = 4.2, 3.0
        hull('k_mid' if sgn < 0 else 'k_light', slab_pts(w, d, hgt + 1.6, rr, 0.0), M)
        moss(M, w, d, hgt + 1.6, rr, 0.5)
        cells = rr.sample(range(len(GLYPHS)), 3)
        glyph_strokes(M, w, d, hgt + 1.6, 1, cells, 1.2, (hgt + 1.6) * 0.64)
        ups.append(M @ Vector((0, 0, hgt + 1.6)))
    # capstone resting on the uprights, slightly skewed, with a spiral on the path face
    mid = (ups[0] + ups[1]) / 2
    L = (ups[1] - ups[0]).length + 4.8
    Mc = mtx((mid.x, mid.y, mid.z - 0.55), (0.0, math.radians(2.0), 0.0))
    pts = []
    for sx in (-1, -0.82, 0.82, 1):
        for sy in (-1, 1):
            for sz in (0, 1):
                k = 0.86 if abs(sx) == 1 else 1.0
                pts.append((sx * L / 2 + rr.uniform(-0.2, 0.2), sy * 1.55 * k, sz * 2.7 * (0.85 if abs(sx) == 1 else 1) + rr.uniform(-0.15, 0.15)))
    hull('k_mid', pts, Mc)
    hull('mech', [Mc @ Vector((rr.uniform(-L / 2.4, L / 2.4), rr.uniform(-1.4, 1.4), 2.75 + rr.uniform(0, 0.25))) for _ in range(10)]
         + [Mc @ Vector((0, 0, 2.2))])
    # spiral on the capstone (path side, -Y) and two short ones on the inner side
    spiral(Mc, 0.0, 1.35, -1.62, 1.0, 2.4, 28, 0.2, 1)
    for sx in (-3.2, 3.2):
        spiral(Mc, sx, 1.35, 1.62, 0.8, 2.0, 20, 0.18, -1 if sx < 0 else 1)
    BLUE.append(((mid.x, mid.y - 3.5, mid.z - 2.0), 40, 12))
    STONES.append(('gate', FRONT, L, 3.1, hgt, 'trilithon'))


# ---------------------------------------------------------------- the slab, offerings, hawthorn
def lantern(c, size=1.0, light=True, energy=200):
    x, y, z = c
    s = size
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    beam('metal', (x - 0.3 * s, y, z + 1.0 * s), (x + 0.3 * s, y, z + 1.0 * s), 0.08 * s)
    if light:
        LIGHTS.append(((x, y, z), energy * s * s, 18))


def candle(x, y, z, h=0.7, rr=None):
    cyl('wosk', (x, y, z), 0.16, h, 5)
    cyl('ogien', (x, y, z + h + 0.02), 0.09, 0.3, 4, 0.0)


def wreath(c, r, rr, tilt=0.0):
    x, y, z = c
    for k in range(12):
        a = 2 * math.pi * k / 12
        px, py = x + r * math.cos(a), y + r * math.sin(a) * math.cos(tilt)
        pz = z + r * math.sin(a) * math.sin(tilt)
        rock('glog', (px, py, pz), (0.42, 0.42, 0.3), 2000 + k + int(x * 10), 6)
        if k % 2 == 0:
            rock(rr.choice(('kwiat_b', 'kwiat_z', 'kwiat_r', 'kwiat_f')), (px, py, pz + 0.25 + 0.0), (0.22, 0.22, 0.18), 2100 + k, 5)


def altar():
    rr = random.Random(41)
    gz = ground(0, 0)
    # two squat supports and a low, cracked slab (the long axis along the gate line)
    for sy in (-1.9, 1.9):
        rock('k_dark', (0, sy, gz + 0.3), (2.6, 0.9, 1.1), 2200 + int(sy * 10), 10, 0.4)
    top = gz + 1.35
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz, k in ((0, 1.0), (0.85, 0.94)):
                pts.append((sx * 3.4 * k + rr.uniform(-0.12, 0.12), sy * 2.3 * k + rr.uniform(-0.1, 0.1), top + sz))
    for sx, sy in ((0, -1.04), (0, 1.04), (-1.04, 0), (1.04, 0)):
        pts.append((sx * 3.4, sy * 2.3, top + 0.45))
    hull('k_light', pts, mtx((0, 0, 0), (0, 0, 0.06)))
    st = top + 0.85
    # a ring of carved marks round the slab edge (faint)
    for k in range(10):
        a = 2 * math.pi * k / 10
        beam('runa', (2.6 * math.cos(a), 1.6 * math.sin(a), st + 0.01), (2.6 * math.cos(a + 0.34), 1.6 * math.sin(a + 0.34), st + 0.01), 0.08, 0.16)
    # offerings: a flower wreath, a lantern, candles, a bowl with grain, a few smooth pebbles
    wreath((-1.5, -0.3, st + 0.18), 0.95, rr)
    lantern((1.6, 0.7, st + 0.62), 0.9, True, 320)
    for cx, cy, ch in ((0.4, -1.4, 0.8), (0.85, -1.25, 0.55), (-0.2, 1.4, 0.65), (2.6, -1.3, 0.5)):
        candle(cx, cy, st, ch)
        LIGHTS.append(((cx, cy, st + ch + 0.4), 12, 6)) if ch > 0.7 else None
    cyl('kora', (0.3, 0.6, st), 0.55, 0.4, 7, 0.75)
    rock('kwiat_z', (0.3, 0.6, st + 0.42), (0.6, 0.6, 0.12), 2300, 7)
    for k in range(5):
        rock(rr.choice(('k_light', 'kwiat_b')), (-2.6 + k * 0.35, 1.3 + rr.uniform(-0.2, 0.2), st + 0.1), (0.2, 0.18, 0.14), 2400 + k, 6)
    # wreaths and a bundle of flowers laid against the slab, a lantern on the ground at the front
    wreath((0.0, -2.75, gz + 0.65), 0.85, rr, 1.15)
    wreath((-3.9, 0.4, gz + 0.12), 0.8, rr)
    lantern((2.6, -3.3, gz + 0.65), 0.8, True, 170)


def hawthorn():
    """A small wind-bent hawthorn by the slab, its branches tied with ribbons."""
    rr = random.Random(9)
    bx, by = 5.8, 3.8
    S = 1.4
    gz = ground(bx, by)
    trunk = [(bx, by, gz - 0.3), (bx + 0.4, by + 0.2, gz + 2.2 * S), (bx - 0.3, by + 0.7, gz + 4.2 * S), (bx + 0.5, by + 0.5, gz + 5.6 * S)]
    for p0, p1 in zip(trunk, trunk[1:]):
        beam('kora', p0, p1, 0.9, 0.9)
    branches = []
    for k in range(7):
        a = 2 * math.pi * k / 7 + rr.uniform(-0.3, 0.3)
        base = Vector(trunk[1 + k % 3])
        L = rr.uniform(2.4, 3.8) * S
        mid = base + Vector((math.cos(a) * L * 0.55, math.sin(a) * L * 0.55, L * 0.42))
        tip = base + Vector((math.cos(a) * L, math.sin(a) * L, L * rr.uniform(0.45, 0.85)))
        beam('kora', base, mid, 0.36)
        beam('kora', mid, tip, 0.22)
        branches.append((mid, tip, a))
    # sparse, clumpy crown with white-pink blossom
    for k, (mid, tip, a) in enumerate(branches):
        rock('glog', tip[:], (1.9, 1.9, 1.3), 3100 + k, 8)
        if k % 2 == 0:
            rock('glog', ((mid + tip) / 2 + Vector((0, 0, 0.6)))[:], (1.5, 1.5, 1.0), 3200 + k, 7)
        for j in range(6):
            q = tip + Vector((rr.uniform(-1.6, 1.6), rr.uniform(-1.6, 1.6), rr.uniform(0.3, 1.3)))
            rock(rr.choice(('kwiat_b', 'kwiat_b', 'kwiat_r')), q[:], (0.22, 0.22, 0.2), 3300 + k * 5 + j, 5)
    rock('glog', (bx + 0.3, by + 0.5, gz + 6.4 * S), (2.4, 2.4, 1.6), 3400, 9)
    # ribbons hanging from the branches (thin twisted strips) with a knot
    cols = ('wstazka_c', 'wstazka_n', 'wstazka_z', 'wstazka_c', 'kwiat_b', 'wstazka_n', 'wstazka_z')
    for k, (mid, tip, a) in enumerate(branches):
        for j, p in enumerate((mid, (mid + tip) / 2)):
            if (k + j) % 2 and j:
                continue
            L = rr.uniform(1.4, 2.6)
            sway = Vector((rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), 0))
            p2 = p + Vector((0, 0, -L * 0.5)) + sway * 0.5
            p3 = p + Vector((0, 0, -L)) + sway
            col = cols[(k + j) % len(cols)]
            beam(col, p, p2, 0.05, 0.3, a)
            beam(col, p2, p3, 0.05, 0.26, a + 0.5)
            box(col, p[:], (0.28, 0.28, 0.22))
    # roots
    for k in range(4):
        a = k * 1.6 + 0.3
        beam('kora', (bx, by, gz + 0.3), (bx + 1.6 * math.cos(a), by + 1.6 * math.sin(a), gz - 0.2), 0.4)


# ---------------------------------------------------------------- grass tufts and wildflowers
def tuft(x, y, rr, s=1.0, n=5):
    z = ground(x, y) - 0.1
    for k in range(n):
        a = rr.uniform(0, 2 * math.pi)
        h = rr.uniform(1.2, 2.4) * s
        lean = rr.uniform(0.2, 0.7) * s
        tip = (x + math.cos(a) * lean, y + math.sin(a) * lean, z + h)
        bx, by = x + math.cos(a) * 0.15, y + math.sin(a) * 0.15
        w = 0.22 * s
        hull('zdzblo' if k % 2 else 'zdzblo2',
             [(bx - w * math.sin(a), by + w * math.cos(a), z), (bx + w * math.sin(a), by - w * math.cos(a), z),
              (bx + 0.08 * math.cos(a), by + 0.08 * math.sin(a), z + 0.05), tip])


def flower(x, y, rr, col=None):
    z = ground(x, y)
    h = rr.uniform(0.6, 1.4)
    col = col or rr.choice(('kwiat_b', 'kwiat_z', 'kwiat_f', 'kwiat_z', 'kwiat_b', 'kwiat_r'))
    hull('zdzblo2', [(x - 0.06, y, z - 0.1), (x + 0.06, y, z - 0.1), (x, y + 0.06, z - 0.1), (x, y, z + h)])
    s = rr.uniform(0.2, 0.32)
    hull(col, [(x - s, y, z + h), (x + s, y, z + h), (x, y - s, z + h), (x, y + s, z + h), (x, y, z + h + s * 0.7)])


def meadow():
    rr = random.Random(21)
    # tufts and flowers at the foot of every stone (the circle is wild, not tended)
    for name, a, w, d, h, kind in STONES:
        if kind == 'trilithon':
            for sgn in (-1, 1):
                aa = FRONT + sgn * math.asin(4.6 / RING)
                for k in range(5):
                    rad = RING + rr.choice((-1, 1)) * rr.uniform(1.6, 2.8)
                    ang = aa + sgn * rr.uniform(0.04, 0.12)
                    tuft(rad * math.cos(ang), rad * math.sin(ang), rr, rr.uniform(1.1, 1.6), 6)
                    q = (RING + rr.uniform(-3, 3), aa + sgn * rr.uniform(0.05, 0.16))
                    flower(q[0] * math.cos(q[1]), q[0] * math.sin(q[1]), rr)
            continue
        for k in range(7 if kind != 'stump' else 8):
            side = rr.choice((-1, 1))
            rad = RING + side * rr.uniform(1.4, 3.0)
            ang = a + rr.uniform(-0.14, 0.14)
            tuft(rad * math.cos(ang), rad * math.sin(ang), rr, rr.uniform(1.1, 1.7), 6)
        for k in range(6):
            rad = RING + rr.uniform(-3.4, 3.4)
            ang = a + rr.uniform(-0.15, 0.15)
            x, y = rad * math.cos(ang), rad * math.sin(ang)
            if abs(rad - RING) < 1.6 and abs(ang - a) < 0.06:
                continue
            flower(x, y, rr)
    # scattered over the hilltop and slopes, off the path and the worn ring
    placed = 0
    for k in range(900):
        if placed > 140:
            break
        r = math.sqrt(rr.uniform(0.02, 1.0)) * 54
        a = rr.uniform(0, 2 * math.pi)
        x, y = r * math.cos(a), r * math.sin(a)
        if abs(x - 2.2 * math.sin(y * 0.09 + 0.6)) < 4.2 and y < -12:
            continue
        if 14.5 < r < 18.5 or r < 8.0:
            continue
        if r > hill_r(a) - 3:
            continue
        if placed % 2 == 0:
            tuft(x, y, rr, rr.uniform(0.9, 1.5), 4)
        else:
            col = None
            if r > 30 and rr.random() < 0.6:
                col = 'kwiat_z'           # buttercups on the slope
            flower(x, y, rr, col)
        placed += 1
    # a lantern on a crooked pilgrim post by the gate and one at the path foot
    for (px, py, sz) in ((5.4, -RING - 2.6, 1.0), (-3.8, -hill_r(FRONT) + 2.0, 0.9)):
        gz = ground(px, py)
        beam('drewno', (px, py, gz - 0.5), (px + 0.2, py, gz + 6.0 * sz), 0.42)
        beam('drewno', (px + 0.2, py, gz + 5.7 * sz), (px - 1.5, py, gz + 5.9 * sz), 0.3)
        beam('metal', (px - 1.3, py, gz + 5.8 * sz), (px - 1.3, py, gz + 5.0 * sz), 0.07)
        lantern((px - 1.3, py, gz + 4.4 * sz), 0.95, True, 300)
        for k in range(3):
            tuft(px + rr.uniform(-0.8, 0.8), py + rr.uniform(-0.8, 0.8), rr, 0.8, 4)
    # drifts of buttercups and white campion on the slope facing the path
    for k in range(7):
        a = FRONT + rr.choice((-1, 1)) * rr.uniform(0.25, 0.9)
        r = rr.uniform(32, 52)
        cx, cy = r * math.cos(a), r * math.sin(a)
        col = ('kwiat_z', 'kwiat_b', 'kwiat_z', 'kwiat_f')[k % 4]
        for j in range(9):
            flower(cx + rr.gauss(0, 1.8), cy + rr.gauss(0, 1.8), rr, col if j % 4 else None)
        tuft(cx + rr.uniform(-2, 2), cy + rr.uniform(-2, 2), rr, 1.2, 5)
    # a waymark stone at the path foot, one spiral facing the road
    mx, my = 7.0, -hill_r(FRONT) + 7.0
    Mm = mtx((mx, my, ground(mx, my) - 0.6), (math.radians(-6), math.radians(4), 0.25))
    hull('k_light', slab_pts(2.4, 1.5, 4.6, rr), Mm)
    moss(Mm, 2.4, 1.5, 4.6, rr, 0.5)
    spiral(Mm, 0.0, 2.9, -1, 0.7, 2.0, 18, 0.14, 1, (2.4, 1.5, 4.6))
    for k in range(4):
        tuft(mx + rr.uniform(-1.6, 1.6), my + rr.uniform(-1.6, 1.6), rr, 1.0, 5)
    # candle clusters at the foot of three stones (pilgrims leave them)
    for name, a, w, d, h, kind in STONES:
        if name in ('stone4', 'stone0', 'stone5', 'gate'):
            rad = RING - 2.4
            ang = a + (0.13 if name == 'gate' else 0.0)
            x, y = rad * math.cos(ang), rad * math.sin(ang)
            gz = ground(x, y)
            for k in range(3):
                candle(x + rr.uniform(-0.6, 0.6), y + rr.uniform(-0.6, 0.6), gz - 0.05, rr.uniform(0.4, 0.9))
            LIGHTS.append(((x, y, gz + 1.0), 18, 7))


# ---------------------------------------------------------------- render-only context
CTXBM = {}
ROAD = [(-260, -110), (-120, -96), (-40, -90), (0, -88), (60, -92), (160, -108), (420, -150)]


def road_dist(x, y):
    best = 1e9
    for (x0, y0), (x1, y1) in zip(ROAD, ROAD[1:]):
        a, b = Vector((x0, y0)), Vector((x1, y1))
        p = Vector((x, y))
        t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
        best = min(best, (p - (a + (b - a) * t)).length)
    return best


def context_scene(figs):
    global BM
    keep = BM
    BM = CTXBM
    rr = random.Random(7)
    boxr('c_grass2', -3000, 3000, -3000, 3000, -1.0, -0.3)
    for (x0, y0), (x1, y1) in zip(ROAD, ROAD[1:]):
        d = Vector((x1 - x0, y1 - y0, 0)).normalized()
        n = Vector((-d.y, d.x, 0)) * 6
        hull('c_ground', [(x0 + sx * n.x, y0 + sx * n.y, zz) for sx in (-1, 1) for zz in (-0.32, -0.2)] +
             [(x1 + sx * n.x, y1 + sx * n.y, zz) for sx in (-1, 1) for zz in (-0.32, -0.2)])
    # side path from the road to the hill foot
    yf = -hill_r(FRONT)
    hull('c_ground', [(x, y, z) for x, y in ((-2.6, yf + 1), (2.6, yf + 1), (-3.2, -88), (3.2, -88)) for z in (-0.3, -0.21)])
    # trees, kept off the road, the hill and the view from the path
    placed = 0
    for k in range(600):
        if placed > 60:
            break
        x, y = rr.uniform(-300, 300), rr.uniform(-200, 320)
        if math.hypot(x, y) < 72 or road_dist(x, y) < 12:
            continue
        if abs(x) < 70 and y < -60:
            continue
        s = rr.uniform(0.8, 1.4)
        if k % 3:
            cyl('c_trunk', (x, y, -0.3), 0.8 * s, 6 * s, 6, 0.5 * s)
            for j in range(4):
                rock('c_oak' if j % 2 else 'c_oak2', (x + rr.uniform(-2.5, 2.5) * s, y + rr.uniform(-2.5, 2.5) * s,
                                                      (7 + rr.uniform(0, 3)) * s), (4.5 * s, 4.5 * s, 3.6 * s), 3000 + k * 7 + j, 10)
        else:
            cyl('c_bark', (x, y, -0.3), 0.4 * s, 9 * s, 5, 0.25 * s)
            for j in range(3):
                rock('c_birch', (x + rr.uniform(-1, 1) * s, y + rr.uniform(-1, 1) * s, (6.5 + j * 2.2) * s),
                     (2.6 * s, 2.6 * s, 2.4 * s), 5000 + k * 5 + j, 9)
        placed += 1
    # meadow boulders
    for k in range(30):
        x, y = rr.uniform(-250, 250), rr.uniform(-180, 260)
        if math.hypot(x, y) < 70 or road_dist(x, y) < 9:
            continue
        rock('c_rock', (x, y, -0.4), (rr.uniform(1.5, 4), rr.uniform(1.5, 3.5), rr.uniform(1, 2.4)), 6000 + k, 9, 0.2)
    # the Wolf Hills rolling behind, then far snowy mountains
    for k in range(14):
        x = -620 + k * 95 + rr.uniform(-20, 20)
        rock('c_hill', (x, 260 + rr.uniform(-50, 60), -8), (rr.uniform(70, 120), 70, rr.uniform(24, 46)), 7000 + k, 10, 0.1)
    for k in range(13):
        x = -1000 + k * 160 + rr.uniform(-60, 60)
        y = 1150 + rr.uniform(-80, 220)
        h = rr.choice((0.6, 0.75, 0.9, 1.05)) * rr.uniform(150, 200)
        w = h * rr.uniform(0.75, 1.0)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -1), w, h, 6, 0.0, (0, 0, k * 0.4))
        cyl('c_snow', (x, y, h * 0.7 - 1), w * 0.3 * 1.03, h * 0.3 + 0.5, 6, 0.0, (0, 0, k * 0.4))
    # the 5-stud figure
    for fx, fy in figs:
        figure(fx, fy)
    BM = keep


def figure(fx, fy):
    fz = ground(fx, fy) - 0.1
    boxr('c_man', fx - 0.55, fx - 0.05, fy - 0.3, fy + 0.3, fz, fz + 2.2)
    boxr('c_man', fx + 0.05, fx + 0.55, fy - 0.3, fy + 0.3, fz, fz + 2.2)
    boxr('c_man', fx - 0.65, fx + 0.65, fy - 0.38, fy + 0.38, fz + 2.2, fz + 4.0)
    boxr('c_man', fx - 1.0, fx - 0.68, fy - 0.3, fy + 0.3, fz + 2.0, fz + 3.9)
    boxr('c_man', fx + 0.68, fx + 1.0, fy - 0.3, fy + 0.3, fz + 2.0, fz + 3.9)
    box('c_man', (fx, fy, fz + 4.5), (0.8, 0.8, 1.0))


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
    # (1) from the path below / the road, eye height
    ((-14.0, -98.0, 9.0), (0.0, 0.0, 13.0), 38, None),
    # (2) 3/4 overview from above (game camera ~35 deg)
    ((-44.0, -60.0, 44.0), (0.0, -1.0, 9.0), 30, None),
    # (3) player height inside the circle, looking past the slab to the Whisper Stone
    ((-8.0, -13.5, 0.0), (0.5, 9.0, KT + 7.8), 18, 5.4),
]
FIGS = [(-2.8, 11.0), (1.6, -27.5)]


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.2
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
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens, eye) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        if eye is not None:
            cam.location.z = ground(loc[0], loc[1]) + eye
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hill()
    path()
    worn_ring()
    stones()
    altar()
    hawthorn()
    meadow()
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
    if RENDER:
        context_scene(FIGS)
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects(CTXBM, 'ctx_', CTX, ctxc)
        render_all()


main()
print("LIGHTS", [(tuple(round(c, 1) for c in p), w) for p, w, r in LIGHTS])
print("BLUE", [(tuple(round(c, 1) for c in p), w) for p, w, r in BLUE])
print("STONES", [(n, round(math.degrees(a), 1), h, k) for n, a, w, d, h, k in STONES])
