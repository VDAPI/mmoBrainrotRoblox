"""Cleric sanctuary "Garden of Dawn" (miasto.sanktuarium) for the city of Vaelthorn.

A 40 x 40 stud garden ringed by a cloister; in the middle a healing pool with glowing lilies, above it a great golden
sun ring with rays hung on chains between two slender columns (22 studs), a translucent emissive shaft of light falls
from the ring into the pool. A slender bell tower with 3 bells in the back corner (35 studs + finial), white trees with
golden leaves, floating candles, a back sun altar and two candle shrines, the cleric merchant's counter under the front
cloister left of the gate. Entrance faces -Y (Blender). 1 Blender unit = 1 stud, Z up (GLB exported Y up).

python3 art/zespol/miasto/sanktuarium/build.py            -> v01.glb + triangle count
python3 art/zespol/miasto/sanktuarium/build.py render N   -> also renders shot N (1, 2, 3) to v01_N.png
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = 'v01'
rnd = random.Random(7)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


# ---------------------------------------------------------------- scene / materials
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS = {}


def mat(name, color, rough=0.8, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = hexcol(emit)
        b.inputs['Emission Strength'].default_value = strength
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    MATS[name] = m
    return m


mat('Stone', '#B9AE96', 0.85)
mat('StoneDark', '#8A8070', 0.9)
mat('Plaster', '#D8CBB0', 0.9)
mat('Marble', '#EEE8DC', 0.45)
mat('Gold', '#FFD27A', 0.28, 1.0)
mat('GoldDim', '#C9A04E', 0.4, 1.0)
mat('RoofTile', '#8E3A2A', 0.75)
mat('Wood', '#4A3426', 0.8)
mat('Grass', '#6F8A48', 0.95)
mat('Bark', '#F3EFE6', 0.6)
mat('Leaves', '#EDB54A', 0.55, 0.2, '#FFC85A', 0.12)
mat('LilyPad', '#4E7A45', 0.6)
mat('Lily', '#FFF6E0', 0.4, 0.0, '#FFF1C8', 2.5)
mat('Flame', '#FFE3A0', 0.5, 0.0, '#FFC860', 12.0)
mat('Wax', '#F6F0E2', 0.5)
mat('Core', '#FFF4D0', 0.3, 0.0, '#FFE6A0', 20.0)
mat('Glass', '#FFE7A8', 0.2, 0.0, '#FFD27A', 3.0)
mat('Water', '#8FCBE0', 0.05, 0.0, '#9ED8EA', 0.4, 0.82)
mat('Shaft', '#FFE9B0', 0.5, 0.0, '#FFE2A0', 2.5, 0.1)
mat('Cloth', '#F7F2E6', 0.9)
mat('Potion', '#BFE8FF', 0.2, 0.0, '#9FE0FF', 2.0)

# objects grouped by output mesh: 'main' (opaque), 'glow' (emissive bits), 'water', 'shaft'
parts = {'main': [], 'glow': [], 'water': [], 'shaft': []}


def link(bm, m, group='main', name='p'):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts[group].append(o)
    return o


def xform(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*scale, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)


def box(size, loc, m, rot=(0, 0, 0), bevel=0.0, group='main'):
    """Box of `size` with its base centred at `loc`; optional single-segment chamfer."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, 0.5), verts=bm.verts)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5)
    xform(bm, loc, rot)
    return link(bm, m, group)


def cyl(r, h, loc, m, segs=8, r2=None, rot=(0, 0, 0), caps=True, group='main'):
    """Cylinder / truncated cone of height h, base at loc (r2 = top radius, 0 = point)."""
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=max(r2, 0.0001), depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    xform(bm, loc, rot)
    return link(bm, m, group)


def ico(r, loc, m, sub=1, scale=(1, 1, 1), group='main'):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    xform(bm, loc, (0, 0, rnd.random() * 6), scale)
    return link(bm, m, group)


def torus(R, r, loc, m, seg=24, ring=6, rot=(0, 0, 0), group='main'):
    bm = bmesh.new()
    vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            d = R + r * math.cos(b)
            row.append(bm.verts.new((d * math.cos(a), d * math.sin(a), r * math.sin(b))))
        vs.append(row)
    for i in range(seg):
        for j in range(ring):
            bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % ring], vs[i][(j + 1) % ring]))
    xform(bm, loc, rot)
    return link(bm, m, group)


def prism(pts2d, depth, loc, m, rot=(0, 0, 0), group='main'):
    """Extrudes a simple 2D polygon (x, z) by `depth` along Y, centred on y."""
    bm = bmesh.new()
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in pts2d]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in pts2d]
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    xform(bm, loc, rot)
    return link(bm, m, group)


def arch_pts(a, hs, ht, n=8):
    """Spandrel of a round arch: half width a, springing at hs, top at ht (the opening is below)."""
    pts = [(a, hs), (a, ht), (-a, ht), (-a, hs)]
    for i in range(1, n):
        t = math.pi - math.pi * i / n
        pts.append((a * math.cos(t), hs + a * math.sin(t)))
    return pts


def blade(length, width, thick, loc, angle, m, group='main'):
    """Flat diamond ray in the XZ plane pointing outward at `angle` (radians from +X)."""
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((0, 0, 0), (length * 0.35, -thick, width / 2), (length, 0, 0),
                                   (length * 0.35, -thick, -width / 2), (length * 0.35, thick, width / 2),
                                   (length * 0.35, thick, -width / 2))]
    for f in ((0, 1, 2), (0, 2, 3), (0, 4, 2), (0, 2, 5)):
        pass
    # front (-Y) and back (+Y) halves
    bm.faces.new((v[0], v[1], v[2]))
    bm.faces.new((v[0], v[2], v[3]))
    bm.faces.new((v[0], v[2], v[4]))
    bm.faces.new((v[0], v[5], v[2]))
    bm.faces.new((v[1], v[4], v[2]))
    bm.faces.new((v[3], v[2], v[5]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    xform(bm, loc, (0, -angle, 0))
    return link(bm, m, group)


def column(x, y, h, r=0.55, base=0.0, m='Marble', cap='Stone'):
    box((1.5 * r * 2, 1.5 * r * 2, 0.5), (x, y, base), 'Stone', bevel=0.08)
    cyl(r, h - 1.0, (x, y, base + 0.5), m, segs=8)
    cyl(r * 1.05, 0.25, (x, y, base + h - 0.5), cap, segs=8, r2=r * 1.6)
    box((r * 3.4, r * 3.4, 0.3), (x, y, base + h - 0.3), cap, bevel=0.05)


# ---------------------------------------------------------------- ground
H = 20.0          # half size of the garden
IN = 15.0         # cloister arcade line
box((42, 42, 0.6), (0, 0, -0.5), 'StoneDark', bevel=0.15)
box((40, 40, 0.2), (0, 0, 0.0), 'Stone')
box((29.6, 29.6, 0.12), (0, 0, 0.12), 'Grass')
# paved path from the gate to the pool, and a paved ring round the pool
box((5, 10.5, 0.1), (0, -10.0, 0.2), 'Stone', bevel=0.03)
cyl(9.2, 0.1, (0, 1, 0.2), 'Stone', segs=24)
# golden rays inlaid round the pool
for i in range(16):
    a = 2 * math.pi * (i + 0.5) / 16
    L = 2.4 if i % 2 else 1.6
    box((0.28, L, 0.04), (math.cos(a) * (7.8 + L / 2), 1 + math.sin(a) * (7.8 + L / 2), 0.3), 'Gold',
        rot=(0, 0, a - math.pi / 2))

# ---------------------------------------------------------------- cloister
WALL_H = 9.6
ROOF_IN = 7.8


def arcade_side(rot, n_bays, gate_bay=None):
    """One inner arcade side along local X at local y = -IN, turned by `rot` about Z."""
    c, s = math.cos(rot), math.sin(rot)

    def P(x, y):
        return (x * c - y * s, x * s + y * c)

    bay = 2 * IN / n_bays
    for i in range(n_bays + 1):
        x = -IN + i * bay
        if abs(abs(x) - IN) < 0.01:
            continue  # corners get a pier instead
        px, py = P(x, -IN)
        column(px, py, 5.0)
    for i in range(n_bays):
        x = -IN + (i + 0.5) * bay
        px, py = P(x, -IN)
        hs, ht = (5.0, 7.4)
        prism(arch_pts(bay / 2, hs - 0.2, ht, 8), 1.0, (px, py, 0), 'Plaster', rot=(0, 0, rot))
    # cornice, gilded band and the lean-to roof up to the outer wall
    mx, my = P(0, -IN)
    box((2 * IN + 1.4, 1.6, 0.6), (mx, my, 7.4), 'Stone', rot=(0, 0, rot), bevel=0.1)
    box((2 * IN + 1.0, 1.65, 0.18), (mx, my, 7.7), 'Gold', rot=(0, 0, rot))
    run = H - IN + 1.6
    rise = WALL_H + 0.6 - ROOF_IN
    ang = math.atan2(rise, run)
    L = math.hypot(run, rise)
    rx, ry = P(0, -(IN - 1.0 + H + 0.6) / 2)
    box((2 * H + 1.2, L, 0.45), (rx, ry, (ROOF_IN + WALL_H + 0.6) / 2 - 0.2), 'RoofTile', rot=(-ang, 0, rot))
    # walk paving
    wx, wy = P(0, -(H + IN) / 2)
    box((2 * H, H - IN, 0.08), (wx, wy, 0.2), 'StoneDark', rot=(0, 0, rot))


for k, rot in enumerate((0, math.pi / 2, math.pi, -math.pi / 2)):
    arcade_side(rot, 5, gate_bay=2 if k == 0 else None)

# corner piers of the arcade
for sx in (-1, 1):
    for sy in (-1, 1):
        box((1.6, 1.6, 7.9), (sx * IN, sy * IN, 0.2), 'Stone', bevel=0.12)

# outer walls (plaster, stone plinth, buttresses); gate gap in the front
GATE = 4.0
for k, rot in enumerate((0, math.pi / 2, math.pi, -math.pi / 2)):
    c, s = math.cos(rot), math.sin(rot)
    segs = [(-H, -GATE - 1.0), (GATE + 1.0, H)] if k == 0 else [(-H, H)]
    for a, b in segs:
        mid = (a + b) / 2
        x, y = mid * c - (-H) * s, mid * s + (-H) * c
        box((b - a, 1.2, WALL_H - 1.4), (x, y, 1.4), 'Plaster', rot=(0, 0, rot))
        box((b - a + 0.2, 1.45, 3.4), (x, y, 0.0), 'StoneDark', rot=(0, 0, rot), bevel=0.15)
        box((b - a + 0.2, 1.4, 0.5), (x, y, WALL_H - 0.3), 'Stone', rot=(0, 0, rot), bevel=0.1)
    for t in (-12.5, -7.5, 7.5, 12.5):
        x, y = t * c - (-H - 0.6) * s, t * s + (-H - 0.6) * c
        box((1.0, 1.0, 7.0), (x, y, 0.0), 'Stone', rot=(0, 0, rot), bevel=0.12)
        if k == 0:
            # golden round windows (rosettes) between the buttresses of the facade
            pass
    for t in (-10.0, 10.0, -15.5, 15.5) if k == 0 else (-10.0, 0.0, 10.0):
        x, y = t * c - (-H - 0.62) * s, t * s + (-H - 0.62) * c
        cyl(0.95, 0.2, (x, y, 6.4), 'Glass', segs=12, rot=(math.pi / 2, 0, rot), group='glow')
        torus(1.05, 0.18, (x, y + 0.0, 6.4), 'Gold', seg=12, ring=4, rot=(math.pi / 2, 0, rot))

# corner caps (front two and back-left); the bell tower takes the back-right corner
for sx, sy in ((-1, -1), (1, -1), (-1, 1)):
    x, y = sx * (H - 1.2), sy * (H - 1.2)
    box((4.0, 4.0, 11.0), (x, y, 0.0), 'Stone', bevel=0.2)
    box((4.6, 4.6, 0.6), (x, y, 11.0), 'Stone', bevel=0.12)
    cyl(3.0, 4.5, (x, y, 11.6), 'RoofTile', segs=4, r2=0, rot=(0, 0, math.pi / 4))
    cyl(0.12, 1.6, (x, y, 15.6), 'Gold', segs=6)
    ico(0.38, (x, y, 17.3), 'Gold', sub=1)

# ---------------------------------------------------------------- gate
for sx in (-1, 1):
    x = sx * (GATE + 1.0)
    box((2.4, 2.6, 14.0), (x, -H, 0.0), 'Stone', bevel=0.18)
    box((2.9, 3.1, 0.6), (x, -H, 14.0), 'Stone', bevel=0.12)
    cyl(1.0, 2.2, (x, -H, 14.6), 'Gold', segs=8, r2=0)
prism(arch_pts(GATE - 0.2, 8.0, 12.6, 10), 2.0, (0, -H, 0), 'Stone')
box((2 * GATE + 4.4, 2.4, 0.5), (0, -H, 12.6), 'Stone', bevel=0.1)
box((2 * GATE + 0.6, 2.45, 0.2), (0, -H, 12.3), 'Gold')
# sunburst over the gate
torus(1.6, 0.28, (0, -H - 1.3, 15.6), 'Gold', seg=20, ring=6, rot=(math.pi / 2, 0, 0))
cyl(1.25, 0.2, (0, -H - 1.25, 15.6), 'Glass', segs=16, rot=(math.pi / 2, 0, 0), group='glow')
for i in range(12):
    a = 2 * math.pi * i / 12
    blade(1.6 if i % 2 else 2.4, 0.55, 0.12, (math.cos(a) * 1.8, -H - 1.3, 15.6 + math.sin(a) * 1.8), a, 'Gold')
box((3.0, 0.8, 1.6), (0, -H - 0.9, 13.0), 'Stone', bevel=0.1)
# banners hanging from the facade
for x in (-12.5 - 2.5, 12.5 + 2.5):
    box((2.0, 0.12, 5.0), (x, -H - 0.8, 3.6), 'Cloth')
    box((2.0, 0.14, 0.4), (x, -H - 0.8, 4.4), 'Gold')
    cyl(0.6, 0.06, (x, -H - 0.88, 7.0), 'Gold', segs=10, rot=(math.pi / 2, 0, 0))
    box((2.4, 0.3, 0.2), (x, -H - 0.8, 8.6), 'GoldDim')

# ---------------------------------------------------------------- healing pool
PX, PY = 0.0, 1.0
PR = 6.0
torus(PR + 0.45, 0.55, (PX, PY, 0.55), 'Marble', seg=28, ring=6)
cyl(PR + 1.0, 0.55, (PX, PY, 0.2), 'Stone', segs=28)
cyl(PR, 0.05, (PX, PY, 0.62), 'Water', segs=28, group='water')
for i in range(9):
    a = 2 * math.pi * i / 9 + rnd.random() * 0.4
    d = 2.2 + rnd.random() * 2.8
    x, y = PX + math.cos(a) * d, PY + math.sin(a) * d
    cyl(0.75 + rnd.random() * 0.25, 0.04, (x, y, 0.68), 'LilyPad', segs=8)
    for p in range(6):
        b = 2 * math.pi * p / 6 + i
        bm = bmesh.new()
        v = [bm.verts.new(q) for q in ((0, 0, 0), (0.18, -0.12, 0.25), (0.42, 0, 0.42), (0.18, 0.12, 0.25))]
        bm.faces.new(v)
        v2 = [bm.verts.new(q.co) for q in v]
        bm.faces.new(v2[::-1])
        xform(bm, (x, y, 0.72), (0, 0, b))
        link(bm, 'Lily', 'glow')
    ico(0.12, (x, y, 0.8), 'Flame', sub=0, group='glow')

# ---------------------------------------------------------------- the sun ring between two columns
RZ = 16.5      # ring centre height
RR = 5.6       # ring radius
for sx in (-1, 1):
    x = sx * 11.2
    box((2.4, 2.4, 1.0), (x, PY, 0.2), 'Stone', bevel=0.15)
    box((1.8, 1.8, 0.6), (x, PY, 1.2), 'Marble', bevel=0.1)
    cyl(0.7, 20.6, (x, PY, 1.8), 'Marble', segs=10, r2=0.55)
    for z in (5.0, 11.0, 17.0):
        torus(0.68 if z < 8 else 0.62, 0.1, (x, PY, z), 'Gold', seg=10, ring=4)
    cyl(0.6, 0.6, (x, PY, 22.4), 'Gold', segs=10, r2=1.1)
    box((2.4, 2.4, 0.4), (x, PY, 23.0), 'Marble', bevel=0.08)
    cyl(0.25, 1.3, (x, PY, 23.4), 'Gold', segs=6, r2=0.0)
    ico(0.45, (x, PY, 24.9), 'Core', sub=1, group='glow')
    # two sagging golden chains (rod segments) from the column head to the ring rim, a bead at each end
    for (ex, ez, z0) in ((sx * RR * 0.72, RZ + RR * 0.72, 22.8), (sx * (RR + 0.3), RZ, 21.2)):
        p0 = Vector((x - sx * 0.7, PY, z0))
        p1 = Vector((ex, PY, ez))
        n = 5
        pts = []
        for li in range(n + 1):
            t = li / n
            q = p0.lerp(p1, t)
            q.z -= math.sin(t * math.pi) * 0.7
            pts.append(q)
        for qa, qb in zip(pts, pts[1:]):
            d = qb - qa
            o = cyl(0.11, d.length, (0, 0, 0), 'GoldDim', segs=5)
            o.matrix_world = Matrix.Translation(qa) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for q in pts[1:-1]:
            ico(0.2, tuple(q), 'Gold', sub=0)
# ring itself: facing the gate (in the XZ plane), double rim
torus(RR, 0.42, (0, PY, RZ), 'Gold', seg=36, ring=8, rot=(math.pi / 2, 0, 0))
torus(RR - 0.85, 0.16, (0, PY, RZ), 'Gold', seg=32, ring=4, rot=(math.pi / 2, 0, 0))
for i in range(24):
    a = 2 * math.pi * i / 24
    if i % 2 == 0:
        L, w = 4.6 if i % 4 == 0 else 3.2, 0.9
    else:
        L, w = 1.7, 0.5
    blade(L, w, 0.16, (math.cos(a) * (RR + 0.25), PY, RZ + math.sin(a) * (RR + 0.25)), a, 'Gold')
# inner spokes to a glowing core
for i in range(8):
    a = 2 * math.pi * i / 8 + math.pi / 8
    blade(RR - 1.4, 0.35, 0.08, (math.cos(a) * 0.9, PY, RZ + math.sin(a) * 0.9), a, 'GoldDim')
ico(1.0, (0, PY, RZ), 'Core', sub=2, group='glow')
torus(1.2, 0.12, (0, PY, RZ), 'Gold', seg=16, ring=4, rot=(math.pi / 2, 0, 0))
# shaft of light: two nested open cones from the core down into the pool
cyl(4.8, RZ - 0.6, (0, PY, 0.62), 'Shaft', segs=28, r2=1.1, caps=False, group='shaft')
cyl(3.2, RZ - 0.6, (0, PY, 0.62), 'Shaft', segs=20, r2=0.5, caps=False, group='shaft')

# ---------------------------------------------------------------- bell tower (back-right corner)
TX, TY = H - 2.6, H - 2.6
box((7.4, 7.4, 1.4), (TX, TY, 0.0), 'StoneDark', bevel=0.2)
box((6.0, 6.0, 20.0), (TX, TY, 1.4), 'Stone', bevel=0.22)
for z in (8.0, 14.5):
    box((6.4, 6.4, 0.4), (TX, TY, z), 'Stone', bevel=0.08)
for sx in (-1, 1):
    for sy in (-1, 1):
        box((1.0, 1.0, 20.0), (TX + sx * 2.9, TY + sy * 2.9, 1.4), 'Marble', bevel=0.1)
# sun dial on the two faces seen from the town (-Y and -X)
for (dx, dy, rz) in ((0, -3.12, 0.0), (-3.12, 0, -math.pi / 2)):
    torus(1.5, 0.18, (TX + dx, TY + dy, 18.0), 'Gold', seg=16, ring=4, rot=(math.pi / 2, 0, rz))
    cyl(1.3, 0.12, (TX + dx * 0.98, TY + dy * 0.98, 18.0), 'Glass', segs=16, rot=(math.pi / 2, 0, rz), group='glow')
for f in range(4):
    a = f * math.pi / 2
    c, s = math.cos(a), math.sin(a)
    # tall slit windows with golden glass
    for z in (10.0, 16.0):
        x, y = TX - 3.02 * s, TY + 3.02 * c
        x, y = TX + 3.02 * s * 0 + (-3.02 * s), TY + 3.02 * c
    for z in (10.0, 16.0):
        px, py = TX + 3.03 * math.cos(a - math.pi / 2), TY + 3.03 * math.sin(a - math.pi / 2)
        box((0.9, 0.12, 2.6), (px, py, z), 'Glass', rot=(0, 0, a), group='glow')
# belfry: four corner piers, open round arches on every side
BZ = 21.4
for sx in (-1, 1):
    for sy in (-1, 1):
        box((1.3, 1.3, 7.0), (TX + sx * 2.35, TY + sy * 2.35, BZ), 'Marble', bevel=0.12)
for f in range(4):
    a = f * math.pi / 2
    px, py = TX + 2.4 * math.cos(a - math.pi / 2), TY + 2.4 * math.sin(a - math.pi / 2)
    prism(arch_pts(1.75, BZ + 4.4, BZ + 7.0, 8), 1.0, (px, py, 0), 'Marble', rot=(0, 0, a))
    box((3.6, 0.9, 0.9), (px, py, BZ), 'Stone', rot=(0, 0, a))
box((6.6, 6.6, 0.7), (TX, TY, BZ + 7.0), 'Stone', bevel=0.12)
box((6.0, 6.0, 0.15), (TX, TY, BZ + 7.7), 'Gold')
# spire
cyl(4.0, 6.0, (TX, TY, BZ + 7.85), 'RoofTile', segs=8, r2=0.0, rot=(0, 0, math.pi / 8))
cyl(0.14, 2.2, (TX, TY, BZ + 13.2), 'Gold', segs=6)
torus(0.9, 0.12, (TX, TY, BZ + 15.6), 'Gold', seg=14, ring=4, rot=(math.pi / 2, 0, math.pi / 4))
ico(0.45, (TX, TY, BZ + 15.6), 'Core', sub=1, group='glow')
for i in range(8):
    a = 2 * math.pi * i / 8
    bm_loc = (TX + math.cos(a) * 1.0 * 0.7071, TY + math.cos(a) * 1.0 * 0.7071, BZ + 15.6 + math.sin(a) * 1.0)
    o = blade(0.9 if i % 2 else 1.4, 0.3, 0.06, (0, 0, 0), a, 'Gold')
    o.matrix_world = Matrix.Translation((TX, TY, BZ + 15.6)) @ Matrix.Rotation(math.pi / 4, 4, 'Z') @ \
        Matrix.Translation((math.cos(a) * 1.0, 0, math.sin(a) * 1.0))
# bell beam and three bells: a great one in the middle, two smaller higher on the sides
box((5.4, 0.5, 0.5), (TX, TY, BZ + 5.9), 'Wood', rot=(0, 0, math.pi / 4))


def bell(x, y, ztop, s):
    bm = bmesh.new()
    prof = [(0.05, 0.0), (0.42, -0.02), (0.55, -0.25), (0.6, -0.6), (0.72, -0.95), (0.95, -1.15), (0.9, -1.22)]
    segs = 12
    rings = []
    for (r, z) in prof:
        rings.append([bm.verts.new((r * s * math.cos(2 * math.pi * k / segs), r * s * math.sin(2 * math.pi * k / segs),
                                    z * s)) for k in range(segs)])
    for a_, b_ in zip(rings, rings[1:]):
        for k in range(segs):
            bm.faces.new((a_[k], a_[(k + 1) % segs], b_[(k + 1) % segs], b_[k]))
    bm.faces.new(rings[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    xform(bm, (x, y, ztop))
    link(bm, 'Gold')
    box((0.4 * s, 0.4 * s, 0.4 * s), (x, y, ztop), 'Wood')


bell(TX, TY, BZ + 5.8, 2.0)
d = 1.6 * 0.7071
bell(TX - d, TY + d, BZ + 5.9, 1.1)
bell(TX + d, TY - d, BZ + 5.9, 1.1)

# ---------------------------------------------------------------- white trees with golden leaves


def tree(x, y, h, seed):
    r = random.Random(seed)
    pts = [Vector((x, y, 0.3))]
    lean = Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)).normalized() * 0.5
    for k in range(1, 4):
        p = pts[-1] + Vector((0, 0, h * 0.22)) + lean * k * 0.3 + Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), 0))
        pts.append(p)
    rads = [0.55, 0.42, 0.32, 0.22]
    for a, b, ra, rb in zip(pts, pts[1:], rads, rads[1:]):
        d = b - a
        o = cyl(ra, d.length, (0, 0, 0), 'Bark', segs=6, r2=rb)
        o.matrix_world = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    top = pts[-1]
    tips = []
    for k in range(4):
        ang = k * math.pi / 2 + r.uniform(-.4, .4)
        tip = top + Vector((math.cos(ang) * h * 0.22, math.sin(ang) * h * 0.22, h * r.uniform(0.08, 0.2)))
        d = tip - pts[-2]
        o = cyl(0.2, d.length, (0, 0, 0), 'Bark', segs=5, r2=0.06)
        o.matrix_world = Matrix.Translation(pts[-2]) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        tips.append(tip)
    for tip in tips:
        s = r.uniform(1.5, 2.1)
        ico(s, tuple(tip + Vector((0, 0, 0.4))), 'Leaves', sub=1, scale=(1.15, 1.15, 0.8))
    ico(2.2, tuple(top + Vector((0, 0, h * 0.18))), 'Leaves', sub=1, scale=(1.2, 1.2, 0.85))
    # a few fallen golden leaves (flat clumps) at the foot
    for k in range(3):
        a = r.uniform(0, 6.28)
        box((0.9, 0.7, 0.05), (x + math.cos(a) * 1.4, y + math.sin(a) * 1.4, 0.24), 'Leaves', rot=(0, 0, a))


for i, (x, y) in enumerate(((-10.5, -9.5), (10.5, -9.5), (-11.0, 10.5), (9.0, 10.0))):
    tree(x, y, 10.0 + (i % 2) * 1.5, 30 + i)

# ---------------------------------------------------------------- floating candles round the pool
for i in range(22):
    a = 2 * math.pi * i / 22 + rnd.uniform(-0.1, 0.1)
    d = rnd.uniform(6.5, 9.5)
    z = rnd.uniform(2.0, 7.5)
    x, y = PX + math.cos(a) * d, PY + math.sin(a) * d
    if abs(x) > 8.6 and abs(y - PY) < 1.6:
        continue  # keep clear of the columns
    hh = rnd.uniform(0.6, 1.1)
    cyl(0.16, hh, (x, y, z), 'Wax', segs=6)
    ico(0.13, (x, y, z + hh + 0.14), 'Flame', sub=0, scale=(1, 1, 1.8), group='glow')

# ---------------------------------------------------------------- back sun altar and two candle shrines
AY = IN - 2.2
box((7.0, 2.6, 1.0), (0, AY, 0.2), 'Stone', bevel=0.15)
box((5.6, 2.0, 1.6), (0, AY, 1.2), 'Marble', bevel=0.12)
box((6.0, 2.4, 0.3), (0, AY, 2.8), 'Stone', bevel=0.06)
prism(arch_pts(2.2, 4.2, 7.4, 8) + [], 1.0, (0, AY + 0.6, 3.1), 'Marble')
box((5.2, 1.2, 1.1), (0, AY + 0.6, 3.1), 'Marble')
cyl(1.4, 0.2, (0, AY + 0.05, 5.3), 'Gold', segs=16, rot=(math.pi / 2, 0, 0))
for i in range(12):
    a = 2 * math.pi * i / 12
    blade(0.9 if i % 2 else 1.4, 0.4, 0.08, (math.cos(a) * 1.4, AY - 0.05, 5.3 + math.sin(a) * 1.4), a, 'Gold')
for k in range(7):
    x = -2.4 + k * 0.8
    hh = 0.5 + (3 - abs(k - 3)) * 0.18
    cyl(0.14, hh, (x, AY - 0.6, 3.1), 'Wax', segs=6)
    ico(0.12, (x, AY - 0.6, 3.1 + hh + 0.13), 'Flame', sub=0, scale=(1, 1, 1.8), group='glow')


def shrine(x, y, rot):
    c, s = math.cos(rot), math.sin(rot)
    box((2.2, 1.6, 0.8), (x, y, 0.2), 'Stone', rot=(0, 0, rot), bevel=0.1)
    box((1.6, 1.1, 3.0), (x, y, 1.0), 'Marble', rot=(0, 0, rot), bevel=0.1)
    cyl(1.25, 1.4, (x, y, 4.0), 'Gold', segs=4, r2=0.0, rot=(0, 0, rot + math.pi / 4))
    fx, fy = x - s * -0.58, y + c * -0.58
    box((1.0, 0.1, 1.4), (fx, fy, 2.0), 'Glass', rot=(0, 0, rot), group='glow')
    for k in (-0.6, 0.0, 0.6):
        cx, cy = x + c * k - s * -1.1, y + s * k + c * -1.1
        hh = 0.45 if k else 0.7
        cyl(0.12, hh, (cx, cy, 1.0), 'Wax', segs=6)
        ico(0.1, (cx, cy, 1.0 + hh + 0.12), 'Flame', sub=0, scale=(1, 1, 1.8), group='glow')


shrine(-13.0, 1.0, -math.pi / 2)
shrine(13.0, -3.0, math.pi / 2)

# ---------------------------------------------------------------- merchant counter (front cloister, left of the gate)
MX, MY = -10.5, -17.0
box((6.4, 1.6, 2.0), (MX, MY, 0.25), 'Wood', bevel=0.08)
box((6.8, 2.0, 0.25), (MX, MY, 2.25), 'Marble', bevel=0.06)
box((6.5, 0.1, 1.2), (MX, MY - 0.82, 0.7), 'Cloth')
box((6.5, 0.12, 0.25), (MX, MY - 0.84, 1.75), 'Gold')
cyl(0.45, 0.06, (MX, MY - 0.9, 1.2), 'Gold', segs=10, rot=(math.pi / 2, 0, 0))
# goods on the counter: potions (glowing), a book, a small sun-lamp
for k, x in enumerate((-2.6, -2.1, -1.6, 2.0, 2.5)):
    cyl(0.22, 0.45, (MX + x, MY, 2.5), 'Potion', segs=6, group='glow')
    cyl(0.08, 0.2, (MX + x, MY, 2.95), 'Wood', segs=4)
box((0.9, 0.7, 0.18), (MX - 0.3, MY + 0.1, 2.5), 'RoofTile', rot=(0, 0, 0.3))
box((0.8, 0.6, 0.14), (MX - 0.3, MY + 0.1, 2.68), 'Cloth', rot=(0, 0, 0.3))
# shelves on the outer wall behind the merchant
for z in (3.2, 4.8):
    box((5.6, 0.8, 0.15), (MX, -H + 1.05, z), 'Wood')
    for k in range(6):
        cyl(0.2, 0.5, (MX - 2.3 + k * 0.92, -H + 1.05, z + 0.15), 'Potion' if k % 2 else 'Glass', segs=6,
            group='glow')
for x in (-2.7, 2.7):
    box((0.2, 0.8, 3.0), (MX + x, -H + 1.05, 2.2), 'Wood')
# canopy of white-and-gold cloth under the cloister and a hanging lantern
box((7.2, 2.6, 0.12), (MX, MY + 0.4, 5.3), 'Cloth', rot=(0.18, 0, 0))
box((7.2, 0.14, 0.4), (MX, MY + 1.65, 5.0), 'Gold')
cyl(0.05, 1.3, (MX + 3.4, MY + 0.9, 4.4), 'GoldDim', segs=4)
cyl(0.3, 0.6, (MX + 3.4, MY + 0.9, 3.8), 'Glass', segs=6, group='glow')
cyl(0.38, 0.25, (MX + 3.4, MY + 0.9, 4.4), 'Gold', segs=6, r2=0.0)

# ---------------------------------------------------------------- join and export
bpy.context.view_layer.update()
names = {'main': 'Sanctuary', 'glow': 'Sanctuary_Glow', 'water': 'Sanctuary_Water', 'shaft': 'Sanctuary_LightShaft'}
finals = []
for g, objs in parts.items():
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = names[g]
    o.data.name = names[g]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    finals.append(o)
    # merge duplicate materials slots left by the join
    for p in o.data.polygons:
        p.use_smooth = False

tris = sum(len(p.vertices) - 2 for o in finals for p in o.data.polygons)
for o in finals:
    print('%-24s %6d tris' % (o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)))
print('TOTAL TRIS', tris)
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 1) for x in lo], [round(x, 1) for x in hi])

for o in bpy.data.objects:
    o.select_set(o in finals)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)

# ---------------------------------------------------------------- render
if len(sys.argv) >= 3 and sys.argv[1] == 'render':
    shot = int(sys.argv[2])
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.view_settings.exposure = -0.35
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast' if shot != 3 else 'None'
    # ground around the site
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=160)
    bmesh.ops.translate(bm, vec=(0, 0, -0.45), verts=bm.verts)
    mat('Cobble', '#857B6B', 0.95)
    g = link(bm, 'Cobble', 'main', 'ground')
    world = bpy.data.worlds.new('w')
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    if shot in (1, 2):
        sky = nt.nodes.new('ShaderNodeTexSky')
        sky.sky_type = 'MULTIPLE_SCATTERING' if hasattr(sky, 'sky_type') else sky.sky_type
        sky.sun_elevation = math.radians(32)
        sky.sun_rotation = math.radians(-50)
        sky.sun_disc = False
        nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = 0.25
        sun_d = bpy.data.lights.new('sun', 'SUN')
        sun_d.energy = 3.2
        sun_d.color = (1.0, 0.84, 0.64)
        sun_d.angle = math.radians(2)
        sun = bpy.data.objects.new('sun', sun_d)
        sc.collection.objects.link(sun)
        sun.rotation_euler = (math.radians(50), 0, math.radians(40))
        # warm glow from the core of the ring and the pool (in-game PointLights)
        for loc, e, col in (((0, PY, RZ), 4000, (1, .85, .55)), ((0, PY, 2.0), 900, (1, .9, .7)),
                            ((MX + 3.4, MY + 0.9, 3.6), 250, (1, .8, .5))):
            ld = bpy.data.lights.new('pl', 'POINT')
            ld.energy = e
            ld.color = col
            ld.shadow_soft_size = 1.0
            lo_ = bpy.data.objects.new('pl', ld)
            lo_.location = loc
            sc.collection.objects.link(lo_)
    if shot == 1:
        # 3/4 at the player's eye height, standing in the gate, looking in
        cam.location = (24.0, -48.0, 5.5)
        target = Vector((-1.0, 2.0, 13.5))
        cam_d.lens = 22
    elif shot == 2:
        # game camera, about 35 degrees down, further away
        cam.location = (-46.0, -62.0, 54.0)
        target = Vector((1.0, 4.0, 11.0))
        cam_d.lens = 28
    else:
        # silhouette on a light background, straight at the facade
        bg.inputs['Color'].default_value = (0.92, 0.93, 0.95, 1)
        bg.inputs['Strength'].default_value = 1.0
        g.hide_render = True
        dark = mat('Sil', '#1E1E22', 1.0)
        sc.view_layers[0].material_override = dark
        cam.location = (16.0, -75.0, 12.0)
        target = Vector((2.0, 0.0, 15.0))
        cam_d.lens = 35
        sc.cycles.samples = 8
    d = target - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VERSION, shot))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)
