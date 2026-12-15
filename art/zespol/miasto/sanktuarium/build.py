"""Cleric sanctuary "Garden of Dawn" (miasto.sanktuarium) for the city of Vaelthorn, version 2.

v2 (style C "cool dusk"): the garden stands on a stone terrace above the street, reached by a wide flight of stairs.
The front of the cloister is an open gallery of 6 round arches (3 on each side of the gate), so the garden and the
healing pool are visible from the street. One golden sun ring (14 studs across) hangs on chains between two 30-stud
columns and throws a bright shaft of light into the pool with warm glowing lilies. Walls are aged stone and plaster
(block courses, mortar joints, darker plinth, fallen plaster, moss, grime), roofs matte slate with shingle strips.
The bell tower in the back-right corner is ~40% taller than v1 (landmark from the market). White trees with fine
golden leaves, floating candles, a candle altar with a flame bowl, two candle shrines, the cleric merchant's counter
under the front gallery left of the gate. No real religious symbols.

Every output mesh is named `<name>__<RobloxMaterial>` (one MeshPart, one material and colour after import).
Entrance faces -Y (Blender). 1 Blender unit = 1 stud, Z up (GLB exported Y up). Street level z = 0, terrace z = T.

python3 art/zespol/miasto/sanktuarium/build.py            -> v02.glb + triangle count
python3 art/zespol/miasto/sanktuarium/build.py render N   -> also renders shot N (1, 2, 3) to v02_N.png
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = 'v02'
rnd = random.Random(7)
BEVEL_MIN = 4.0   # only boxes at least this long get chamfered edges (triangle budget)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


# ---------------------------------------------------------------- scene / materials
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS = {}
MESH = {}       # material -> output mesh name (name__RobloxMaterial)
SMOOTH = set()  # materials whose faces are smooth shaded
parts = {}


def mat(name, color, mesh, rough=0.85, metal=0.0, emit=None, strength=0.0, alpha=1.0, smooth=False):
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
    MESH[name] = mesh
    parts[name] = []
    if smooth:
        SMOOTH.add(name)
    return m


# palette: docs/wyglad/STYL.md (direction C)
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('Mortar', '#4A4845', 'fugi__Slate', 0.97)
mat('Plaster', '#CFC7B6', 'tynk__Plaster', 0.95)
mat('Grime', '#9F9886', 'tynk_brudny__Plaster', 0.97)
mat('Roof', '#343B47', 'dach__Slate', 0.9)
mat('RoofStrip', '#252A33', 'dach_listwy__Slate', 0.92)
mat('Wood', '#3B2A1F', 'belki__Wood', 0.85)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.6, 0.3)
mat('Gold', '#C9A050', 'zloto__Foil', 0.32, 0.85, '#E0B060', 0.6)
mat('GoldDim', '#9C7A3A', 'zloto_ciemne__Foil', 0.45, 0.8)
mat('Banner', '#1E2A44', 'sztandar__Fabric', 0.95)
mat('Grass', '#557A45', 'trawa__Grass', 0.97)
mat('Moss', '#3F6136', 'mech__Grass', 1.0, smooth=True)
mat('Earth', '#5F5242', 'ziemia__Ground', 1.0)
mat('Rock', '#5C6168', 'skala__Rock', 0.95)
mat('Cobble', '#7E7B76', 'bruk__Cobblestone', 0.95)
mat('Bark', '#E6E1D6', 'pnie__SmoothPlastic', 0.7, smooth=True)
mat('LeafA', '#D9B44A', 'liscie__SmoothPlastic', 0.6, 0.0, '#FFC45A', 0.35)
mat('LeafB', '#B8913F', 'liscie_ciemne__SmoothPlastic', 0.7, 0.0, '#E0A040', 0.12, smooth=True)
mat('LilyPad', '#3F6136', 'liscie_lilii__SmoothPlastic', 0.6)
mat('Lily', '#FFE6C4', 'lilie__Neon', 0.4, 0.0, '#FFC27A', 6.0)
mat('Wax', '#E9E2D0', 'swiece__SmoothPlastic', 0.6)
mat('Flame', '#FFB35C', 'swiatlo__Neon', 0.5, 0.0, '#FFB35C', 18.0)
mat('Core', '#FFE2A8', 'rdzen__Neon', 0.3, 0.0, '#FFD08A', 40.0)
mat('Water', '#17585F', 'woda__Glass', 0.05, 0.0, '#1E6A70', 0.15, 0.85)
mat('Shaft', '#FFD9A0', 'snop__Neon', 0.5, 0.0, '#FFBE70', 5.0, 0.12)


def link(bm, m, name='p'):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts[m].append(o)
    return o


def xform(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*scale, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)


def box(size, loc, m, rot=(0, 0, 0), bevel=0.0):
    """Box of `size` with its base centred at `loc`; optional single-segment chamfer."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, 0.5), verts=bm.verts)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0 and min(size) >= 0.3 and max(size) >= BEVEL_MIN:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5)
    xform(bm, loc, rot)
    return link(bm, m)


def block(size, loc, m, rot=0.0, top=True):
    """Wall block: box without its back (+y) and bottom faces (8 tris, 6 without top); base centred at loc."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, 0.5), verts=bm.verts)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    dead = [f for f in bm.faces if f.normal.y > 0.9 or f.normal.z < -0.9 or (not top and f.normal.z > 0.9)]
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    xform(bm, loc, (0, 0, rot))
    return link(bm, m)


def cyl(r, h, loc, m, segs=8, r2=None, rot=(0, 0, 0), caps=True):
    """Cylinder / truncated cone of height h, base at loc (r2 = top radius, 0 = point)."""
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=max(r2, 0.0001), depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    xform(bm, loc, rot)
    return link(bm, m)


def ico(r, loc, m, sub=1, scale=(1, 1, 1), rot=None, jitter=0.0, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if jitter:
        rr = random.Random(seed)
        for v in bm.verts:
            v.co *= 1.0 + rr.uniform(-jitter, jitter)
    xform(bm, loc, rot if rot is not None else (0, 0, rnd.random() * 6), scale)
    return link(bm, m)


def torus(R, r, loc, m, seg=24, ring=6, rot=(0, 0, 0)):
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
    return link(bm, m)


def prism(pts2d, depth, loc, m, rot=(0, 0, 0)):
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
    return link(bm, m)


def arch_pts(a, hs, ht, n=8):
    """Spandrel of a round arch: half width a, springing at hs, top at ht (the opening is below)."""
    pts = [(a, hs), (a, ht), (-a, ht), (-a, hs)]
    for i in range(1, n):
        t = math.pi - math.pi * i / n
        pts.append((a * math.cos(t), hs + a * math.sin(t)))
    return pts


def blade(length, width, thick, loc, angle, m):
    """Flat diamond ray in the XZ plane pointing outward at `angle` (radians from +X)."""
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((0, 0, 0), (length * 0.35, -thick, width / 2), (length, 0, 0),
                                   (length * 0.35, -thick, -width / 2), (length * 0.35, thick, width / 2),
                                   (length * 0.35, thick, -width / 2))]
    bm.faces.new((v[0], v[1], v[2]))
    bm.faces.new((v[0], v[2], v[3]))
    bm.faces.new((v[0], v[2], v[4]))
    bm.faces.new((v[0], v[5], v[2]))
    bm.faces.new((v[1], v[4], v[2]))
    bm.faces.new((v[3], v[2], v[5]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    xform(bm, loc, (0, -angle, 0))
    return link(bm, m)


def seg_between(p0, p1, r, m, segs=5, r2=None):
    d = Vector(p1) - Vector(p0)
    o = cyl(r, d.length, (0, 0, 0), m, segs=segs, r2=r2)
    o.matrix_world = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o


def P(rot, x, y):
    c, s = math.cos(rot), math.sin(rot)
    return (x * c - y * s, x * s + y * c)


def voussoirs(cx, cy, hs, a, depth, rot, n=9, thick=0.75, m='StoneL', key='StoneM'):
    """Ring of wedge stones round a round arch opening (half width a, springing at hs), larger keystone."""
    for i in range(n):
        t0 = math.pi * i / n
        t1 = math.pi * (i + 1) / n
        tm = (t0 + t1) / 2
        k = i == n // 2
        r_out = a + thick * (1.35 if k else 1.0)
        chord = 2 * (a + thick / 2) * math.sin((t1 - t0) / 2) - 0.08
        lx = math.cos(tm) * a
        lz = hs + math.sin(tm) * a
        wx, wy = P(rot, lx, 0)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.translate(bm, vec=(0, 0, 0.5), verts=bm.verts)
        bmesh.ops.scale(bm, vec=(chord * (1.15 if k else 1.0), depth + (0.12 if k else 0.06), r_out - a), verts=bm.verts)
        M = (Matrix.Translation((cx + wx, cy + wy, lz)) @ Matrix.Rotation(rot, 4, 'Z')
             @ Matrix.Rotation(-(tm - math.pi / 2), 4, 'Y'))
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        link(bm, key if k else m)


def leaf_card(loc, size, m, r):
    """Small double-sided diamond leaf, random orientation (2 tris)."""
    bm = bmesh.new()
    w, l = size * 0.55, size
    v = [bm.verts.new(p) for p in ((-w, 0, 0), (0, 0.08 * size, l * 0.5), (w, 0, 0), (0, 0.08 * size, -l * 0.5))]
    bm.faces.new((v[0], v[1], v[2]))
    bm.faces.new((v[0], v[2], v[3]))
    xform(bm, loc, (r.uniform(0, 6.28), r.uniform(0, 6.28), r.uniform(0, 6.28)))
    return link(bm, m)


# ---------------------------------------------------------------- layout constants
T = 4.0           # terrace height above the street
H = 20.0          # half size of the garden / cloister outer line
IN = 15.0         # inner arcade line
EDGE = 21.6       # terrace edge (front and sides)
WALL_H = 9.4      # outer wall height above the terrace
GATE = 4.6        # half width of the gatehouse


def ashlar(rot, x0, x1, z0, z1, yf, row_h, lmin, lmax, mats, seed, core='Mortar', proud=0.1, gap=0.13,
           core_depth=1.0, skip=None):
    """Stone wall face at local y = yf (outward -y) between x0..x1, z0..z1: mortar core + proud block courses."""
    r = random.Random(seed)
    cx, cy = P(rot, (x0 + x1) / 2, yf + core_depth / 2)
    box((x1 - x0, core_depth, z1 - z0), (cx, cy, z0), core, rot=(0, 0, rot))
    rows = max(1, round((z1 - z0) / row_h))
    rh = (z1 - z0) / rows
    for ri in range(rows):
        z = z0 + ri * rh
        x = x0 - r.uniform(0, lmax * 0.6)
        while x < x1:
            L = r.uniform(lmin, lmax)
            a, b = max(x, x0), min(x + L, x1)
            x += L
            if b - a < 0.4:
                continue
            if skip and skip((a + b) / 2, z + rh / 2):
                continue
            m = mats[r.randrange(len(mats))]
            p = proud * r.uniform(0.6, 1.3)
            bx, by = P(rot, (a + b) / 2, yf - p + 0.2)
            block((b - a - gap, 0.4, rh - gap), (bx, by, z + gap / 2), m, rot, top=ri == rows - 1)


def roof(rot, ya, za, yb, zb, width, x=0.0, strips=1.15):
    """Slate roof plane between local (ya, za) and (yb, zb), shingle strips across the slope, timber fascia at a."""
    low_first = za <= zb
    if ya > yb:
        ya, za, yb, zb = yb, zb, ya, za
        low_first = not low_first
    ang = math.atan2(zb - za, yb - ya)
    L = math.hypot(yb - ya, zb - za)
    my, mz = (ya + yb) / 2, (za + zb) / 2
    wx, wy = P(rot, x, my)
    M = Matrix.Translation((wx, wy, mz)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Rotation(ang, 4, 'X')
    box((width, L + 0.6, 0.4), (wx, wy, mz - 0.2), 'Roof', rot=(ang, 0, rot))
    t = -L / 2 + 0.45
    while t < L / 2 - 0.2:
        p = M @ Vector((0, t, 0.2))
        box((width - 0.1, 0.16, 0.12), tuple(p), 'RoofStrip', rot=(ang, 0, rot))
        t += strips
    p = M @ Vector((0, (-L / 2 - 0.3) if low_first else (L / 2 + 0.3), -0.35))
    box((width + 0.2, 0.35, 0.5), tuple(p), 'Wood', rot=(ang, 0, rot))


def pyramid_roof(x, y, z, half, h, m='Roof'):
    cyl(half * 1.4142, h, (x, y, z), m, segs=4, r2=0, rot=(0, 0, math.pi / 4))
    for k in range(1, 3):
        f = k / 3
        cyl(half * 1.4142 * (1 - f) + 0.12, 0.18, (x, y, z + h * f - 0.09), 'RoofStrip', segs=4,
            r2=half * 1.4142 * (1 - f - 0.04) + 0.12, rot=(0, 0, math.pi / 4))


def lantern(x, y, ztop, hang=1.2, s=1.0):
    """Hanging iron lantern with a warm light, top of the chain at ztop."""
    cyl(0.05, hang, (x, y, ztop - hang), 'Metal', segs=4)
    z = ztop - hang
    cyl(0.42 * s, 0.35 * s, (x, y, z - 0.35 * s), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    box((0.5 * s, 0.5 * s, 0.75 * s), (x, y, z - 1.1 * s), 'Flame')
    box((0.62 * s, 0.62 * s, 0.12 * s), (x, y, z - 1.2 * s), 'Metal')


def flame(x, y, z, r, h):
    """Small flame: 4-sided bipyramid with its widest point at z (8 tris)."""
    cyl(r, h, (x, y, z), 'Flame', segs=4, r2=0, caps=False)
    cyl(r, h * 0.35, (x, y, z), 'Flame', segs=4, r2=0, caps=False, rot=(math.pi, 0, 0))


def candle(x, y, z, hh, r=0.13):
    cyl(r, hh, (x, y, z), 'Wax', segs=4, rot=(0, 0, rnd.random()))
    flame(x, y, z + hh + r * 0.8, r * 0.85, r * 3.0)


def moss(x, y, z, s, seed):
    ico(s, (x, y, z), 'Moss', sub=1, scale=(1.6, 1.0, 0.35), jitter=0.25, seed=seed)


# ---------------------------------------------------------------- terrain: terrace, retaining walls, stairs
# terrace body (hidden core) and the street-side retaining walls of large dark blocks
box((2 * EDGE, 2 * EDGE, T + 0.6), (0, 0, -0.6), 'Earth')
def side_ground(y):
    """Height of the sloping ground along the sides of the terrace at world y."""
    return -0.1 + (y + EDGE + 2.0) / (2 * EDGE + 6.0) * (T - 0.7)


for k, rot in ((0, 0.0), (1, math.pi / 2), (3, -math.pi / 2)):
    def skip_stairs(x, z, k=k):
        if k == 0:
            return abs(x) < 7.6
        wy = x if k == 1 else -x
        return z + 0.4 < side_ground(wy)
    ashlar(rot, -EDGE, EDGE, -0.6, T - 0.45, -EDGE - 0.05, 1.15, 2.4 if k == 0 else 2.8, 3.8 if k == 0 else 4.6,
           ('StoneD', 'StoneD', 'StoneM'), 100 + k, core_depth=0.8, skip=skip_stairs)
    # coping stones on the terrace edge
    cx, cy = P(rot, 0, -EDGE + 0.5)
    box((2 * EDGE + 0.6, 1.4, 0.45), (cx, cy, T - 0.45), 'StoneL', rot=(0, 0, rot), bevel=0.08)
    # buttress piers of the retaining wall
    for t in (-14.0, 14.0) if k == 0 else (-14.0, 0.0, 14.0):
        bx, by = P(rot, t, -EDGE - 0.6)
        box((1.6, 1.4, T - 0.2), (bx, by, -0.6), 'StoneM', rot=(0, 0, rot), bevel=0.15)
        bx, by = P(rot, t, -EDGE - 0.75)
        box((1.8, 1.0, 0.35), (bx, by, T - 0.6), 'StoneL', rot=(0, 0, rot - 0.0), bevel=0.06)

# wide stairs up from the street (8 steps), with side cheeks and lantern posts
NSTEP, RISE, TREAD, SW = 8, T / 8, 1.15, 14.0
for i in range(NSTEP):
    y = -EDGE - (NSTEP - i) * TREAD
    box((SW, TREAD + 0.15, RISE * (i + 1)), (0, y + TREAD / 2, 0.0 if i else -0.2), 'StoneM' if i % 2 else 'StoneL')
    # worn darker edge on each tread
    box((SW - 0.4, 0.18, 0.06), (0, y + 0.12, RISE * (i + 1) - 0.03), 'StoneD')
STAIR_Y0 = -EDGE - NSTEP * TREAD
for sx in (-1, 1):
    x = sx * (SW / 2 + 0.7)
    # stepped cheek wall following the stairs
    pts = [(STAIR_Y0 - 0.4, 0.0), (-EDGE, 0.0), (-EDGE, T + 1.0), (STAIR_Y0 + 1.0, 1.6), (STAIR_Y0 - 0.4, 1.6)]
    prism([(p[0], p[1]) for p in pts], 1.4, (x, 0, 0), 'StoneM', rot=(0, 0, math.pi / 2))
    L = math.hypot(-EDGE - (STAIR_Y0 + 1.0), T + 1.0 - 1.6)
    ang = math.atan2(T + 1.0 - 1.6, -EDGE - (STAIR_Y0 + 1.0))
    box((1.7, L + 0.4, 0.3), (x, (STAIR_Y0 + 1.0 - EDGE) / 2, (1.6 + T + 1.0) / 2), 'StoneL', rot=(ang, 0, 0))
    # lantern posts at the foot of the stairs
    px, py = x, STAIR_Y0 + 0.2
    box((1.2, 1.2, 1.8), (px, py, 0.0), 'StoneD', bevel=0.1)
    cyl(0.16, 4.2, (px, py, 1.8), 'Metal', segs=6)
    box((0.9, 0.9, 0.15), (px, py, 6.0), 'Metal')
    box((0.62, 0.62, 0.9), (px, py, 6.15), 'Flame')
    cyl(0.62, 0.55, (px, py, 7.05), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    moss(px + sx * 0.5, py + 0.4, 0.0, 0.7, 5 + sx)

# sloping ground along the sides: the street rises towards the back (wedges of earth with a grass top, boulders)
for sx in (-1, 1):
    x = sx * (EDGE + 3.2)
    pts = [(-EDGE - 2.0, -0.6), (EDGE + 4.0, -0.6), (EDGE + 4.0, T - 0.8), (-EDGE - 2.0, -0.1)]
    prism(pts, 6.4, (x, 0, 0), 'Earth', rot=(0, 0, math.pi / 2))
    ang = math.atan2(T - 0.8 + 0.1, 2 * EDGE + 6.0)
    box((6.4, 2 * EDGE + 6.4, 0.2), (x, 1.0, (T - 0.9) / 2 - 0.12), 'Grass', rot=(ang, 0, 0))
# back: rising rocky ground behind the cloister
pts = [(-EDGE - 6.4, -0.6), (EDGE + 6.4, -0.6), (EDGE + 6.4, T + 1.4), (-EDGE - 6.4, T + 0.6)]
prism([(p[0], p[1]) for p in pts], 5.0, (0, EDGE + 2.5, 0), 'Earth')
box((2 * EDGE + 12.8, 5.0, 0.2), (0, EDGE + 2.5, T + 0.55), 'Grass', rot=(0, -0.0125, 0))
for i, (x, y, s) in enumerate(((-EDGE - 1.5, -12, 1.8), (-EDGE - 2.0, 6, 2.4), (EDGE + 1.8, -6, 2.0),
                               (EDGE + 2.6, 13, 2.8), (-14, EDGE + 2.2, 2.6), (2, EDGE + 2.6, 3.2),
                               (-EDGE - 3.0, EDGE + 2.0, 3.4), (EDGE + 3.0, EDGE + 3.0, 3.8),
                               (-10.5, STAIR_Y0 + 2.0, 1.3), (10.8, STAIR_Y0 + 3.0, 1.1))):
    zb = max(0.0, (y + EDGE) / (2 * EDGE) * (T - 0.6)) if abs(x) > EDGE else T * 0.8 if y > EDGE else 0.2
    ico(s, (x, y, zb), 'Rock' if i % 3 else 'StoneD', sub=1, scale=(1.3, 1.0, 0.75), jitter=0.22, seed=40 + i)
    moss(x + 0.3, y - 0.2, zb + s * 0.55, s * 0.55, 60 + i)

# ---------------------------------------------------------------- terrace floor
box((2 * EDGE - 1.4, 2 * EDGE - 1.4, 0.2), (0, 0, T - 0.2), 'Cobble')
box((2 * IN - 0.6, 2 * IN - 0.6, 0.14), (0, 0, T), 'Grass')
# paved path from the gate to the pool and a ring round the pool
PX, PY = 0.0, 2.0
PR = 6.0
box((4.6, IN - PR - 0.4 + PY, 0.12), (0, (-IN + PY - PR) / 2, T + 0.06), 'Cobble', bevel=0.03)
cyl(PR + 2.4, 0.12, (PX, PY, T + 0.06), 'Cobble', segs=24)
for i in range(10):  # flagstone edging, slightly uneven
    a = 2 * math.pi * (i + 0.5) / 10
    box((1.4, 0.7, 0.16), (PX + math.cos(a) * (PR + 2.2), PY + math.sin(a) * (PR + 2.2), T + 0.08), 'StoneL',
        rot=(0, 0, a + math.pi / 2), bevel=0.05)

# ---------------------------------------------------------------- outer walls (sides and back): aged stone and plaster
PLINTH = 2.6


def outer_wall(rot, seed, windows):
    yf = -H - 0.6
    # dark plinth of big blocks
    big = rot > 0.1  # +X side and back are seen less: larger blocks
    ashlar(rot, -H, H, T, T + PLINTH, yf, 1.3 if big else 0.9, 2.6 if big else 1.8, 4.2 if big else 3.0,
           ('StoneD', 'StoneD', 'Mortar'), seed, core='StoneD', core_depth=1.2, proud=0.12)
    # plaster wall body
    cx, cy = P(rot, 0, yf + 0.6)
    box((2 * H, 1.2, WALL_H - PLINTH - 0.6), (cx, cy, T + PLINTH), 'Plaster', rot=(0, 0, rot))
    # grime band above the plinth and under the cornice
    cx, cy = P(rot, 0, yf - 0.02)
    box((2 * H - 0.4, 0.06, 0.7), (cx, cy, T + PLINTH), 'Grime', rot=(0, 0, rot))
    box((2 * H - 0.4, 0.06, 0.5), (cx, cy, T + WALL_H - 1.15), 'Grime', rot=(0, 0, rot))
    r = random.Random(seed)
    # patches of fallen plaster showing the stone behind, with streaks of grime running down
    for k in range(2):
        px = r.uniform(-H + 4, H - 4)
        pz = T + r.uniform(PLINTH + 1.2, WALL_H - 3.0)
        bx, by = P(rot, px, yf - 0.03)
        box((2.6, 0.08, 1.6), (bx, by, pz - 0.2), 'Mortar', rot=(0, 0, rot))
        for j, (ox, oz, w) in enumerate(((-0.6, 0.0, 1.1), (0.55, 0.0, 1.0), (0.0, 0.75, 1.3), (-0.75, 0.75, 0.6))):
            bx, by = P(rot, px + ox, yf - 0.1)
            box((w, 0.12, 0.6), (bx, by, pz - 0.15 + oz), 'StoneM' if j % 2 else 'StoneL', rot=(0, 0, rot))
        bx, by = P(rot, px + r.uniform(-1, 1), yf - 0.02)
        box((0.35, 0.06, 2.4), (bx, by, pz - 2.6), 'Grime', rot=(0, 0, rot))
    # cornice
    cx, cy = P(rot, 0, yf + 0.5)
    box((2 * H + 0.4, 1.7, 0.6), (cx, cy, T + WALL_H - 0.6), 'StoneL', rot=(0, 0, rot), bevel=0.1)
    # buttresses with stone quoin courses
    for t in (-10.0, 0.0, 10.0):
        for q in range(3):
            bx, by = P(rot, t, yf - 0.5)
            w = 1.3 if q % 2 else 1.6
            box((w, 1.2 - q * 0.1, 2.5), (bx, by, T + q * 2.5), 'StoneM' if q % 2 else 'StoneL', rot=(0, 0, rot))
        bx, by = P(rot, t, yf - 0.35)
        prism([(-0.7, 0), (0.7, 0), (0.7, 0.2), (0, 1.0), (-0.7, 0.2)], 0.9, (bx, by, T + 7.5), 'StoneL',
              rot=(0, 0, rot))
        if t == 0.0:
            moss(*P(rot, t + 0.6, yf - 0.9), T + 0.1, 0.6, seed + int(t))
    # small arched windows glowing warm (between the buttresses)
    for t in windows:
        bx, by = P(rot, t, yf - 0.04)
        prism([(-0.6, 0), (0.6, 0)] + [(0.6 * math.cos(a), 1.6 + 0.6 * math.sin(a)) for a in
                                       (0.0, 0.6, 1.2, 1.94, 2.54, math.pi)], 0.12, (bx, by, T + 4.6), 'Flame',
              rot=(0, 0, rot))
        bx, by = P(rot, t, yf - 0.1)
        box((1.7, 0.25, 0.25), (bx, by, T + 4.35), 'StoneL', rot=(0, 0, rot))
        hx, hy = P(rot, t, yf - 0.12)
        prism([(-0.95, 0), (0.95, 0), (0.0, 0.75)], 0.3, (hx, hy, T + 6.25), 'StoneL', rot=(0, 0, rot))


for k, rot in ((1, math.pi / 2), (2, math.pi), (3, -math.pi / 2)):
    outer_wall(rot, 200 + k, (-5.0, 5.0) if k != 2 else (-15.0, -5.0, 5.0))


# ---------------------------------------------------------------- inner arcades (all four sides) and their roofs
def pier(x, y, h, w=1.1):
    box((w + 0.5, w + 0.5, 0.6), (x, y, T), 'StoneD')
    cyl(w * 0.5, h - 1.1, (x, y, T + 0.6), 'StoneL', segs=6)
    box((w + 0.4, w + 0.4, 0.5), (x, y, T + h - 0.5), 'StoneM')


def inner_arcade(rot, n_bays=5):
    bay = 2 * IN / n_bays
    for i in range(1, n_bays):
        x = -IN + i * bay
        pier(*P(rot, x, -IN), 5.2)
    for i in range(n_bays):
        x = -IN + (i + 0.5) * bay
        px, py = P(rot, x, -IN)
        prism(arch_pts(bay / 2, T + 5.2, T + 8.0, 6), 1.0, (px, py, 0), 'Plaster', rot=(0, 0, rot))
        kx, ky = P(rot, x, -IN - 0.06)
        box((0.6, 1.12, 0.9), (kx, ky, T + 7.1), 'StoneM', rot=(0, 0, rot))
    mx, my = P(rot, 0, -IN)
    box((2 * IN + 1.2, 1.5, 0.5), (mx, my, T + 8.0), 'StoneL', rot=(0, 0, rot), bevel=0.08)
    box((2 * IN + 0.6, 1.1, 0.4), (mx, my, T + 7.6), 'Grime', rot=(0, 0, rot))


for rot in (math.pi / 2, math.pi, -math.pi / 2):
    inner_arcade(rot)  # the front stays open: its gallery is a free-standing arcade so the garden shows
# corner piers of the inner arcade
for sx in (-1, 1):
    for sy in (-1, 1):
        box((1.6, 1.6, 8.0), (sx * IN, sy * IN, T), 'StoneM', bevel=0.12)
# lean-to roofs (sides, back): low at the arcade, high at the outer wall
for rot in (math.pi / 2, math.pi, -math.pi / 2):
    roof(rot, -IN + 1.6, T + 8.6, -H - 1.6, T + WALL_H + 1.3, 2 * H + 1.0, strips=1.35)
# walk paving under the cloisters
for rot in (0, math.pi / 2, math.pi, -math.pi / 2):
    wx, wy = P(rot, 0, -(H + IN) / 2)
    box((2 * H - 1, H - IN, 0.1), (wx, wy, T), 'StoneM', rot=(0, 0, rot))

# ---------------------------------------------------------------- front gallery: 6 open arches + gatehouse
FY = -H              # front arcade line
BAY = (H - GATE) / 3
SPRING = T + 5.4
for side in (-1, 1):
    for i in range(4):
        x = side * (GATE + i * BAY)
        if i == 0:
            continue
        w = 1.5 if i < 3 else 2.0
        # pier: alternating stone courses
        box((w + 0.6, 1.9, 0.8), (x, FY, T), 'StoneD', bevel=0.1)
        for q in range(4):
            box((w + (0.12 if q % 2 else 0.0), 1.5, 1.15), (x, FY, T + 0.8 + q * 1.15),
                'StoneM' if q % 2 else 'StoneL', bevel=0.08)
        box((w + 0.5, 1.8, 0.4), (x, FY, SPRING - 0.4), 'StoneL', bevel=0.06)
    for i in range(3):
        x0 = side * (GATE + i * BAY)
        x1 = side * (GATE + (i + 1) * BAY)
        cxm = (x0 + x1) / 2
        a = BAY / 2 - (0.75 if i < 2 else 0.85)
        prism(arch_pts(BAY / 2, SPRING, T + 9.0, 8), 1.3, (cxm, FY, 0), 'Plaster')
        voussoirs(cxm, FY - 0.05, SPRING, a, 1.3, 0.0, n=7, thick=0.7)
        lantern(cxm, FY + 0.4, SPRING + a - 0.1, hang=1.0)
    # long grime streaks and a patch of fallen plaster over the arches
    gx = side * (GATE + 1.5 * BAY)
    box((1.8, 0.06, 0.8), (gx + side * 0.5, FY - 0.66, T + 8.0), 'Mortar')
    box((0.9, 0.14, 0.4), (gx + side * 0.1, FY - 0.7, T + 8.05), 'StoneL')
    box((0.8, 0.14, 0.38), (gx + side * 1.0, FY - 0.7, T + 8.45), 'StoneM')
# cornice of the front gallery
box((2 * H + 0.4, 1.9, 0.55), (0, FY, T + 9.0), 'StoneL', bevel=0.1)
box((2 * H, 1.4, 0.35), (0, FY, T + 8.65), 'Grime')
# stepped merlons on the open front arcade (no roof, so the garden and pool are seen from the street)
for side in (-1, 1):
    for i in range(6):
        x = side * (GATE + 1.6 + i * (H - GATE - 2.6) / 5)
        box((1.3, 1.3, 1.0 if i % 2 else 1.4), (x, FY, T + 9.55), 'StoneL' if i % 2 else 'StoneM')

# gatehouse: two tall stone pylons with pyramid caps, a big round arch of voussoirs, banners
GH = T + 16.0
for sx in (-1, 1):
    x = sx * (GATE - 0.2)
    box((3.0, 3.4, 1.2), (x, FY, T), 'StoneD', bevel=0.15)
    for q in range(9):
        w = 2.6 if q % 2 else 2.8
        box((w, 3.0, 1.4), (x, FY, T + 1.2 + q * 1.4), 'StoneL' if q % 3 else 'StoneM')
    box((3.1, 3.5, 0.5), (x, FY, T + 13.8), 'StoneL', bevel=0.1)
    pyramid_roof(x, FY, T + 14.3, 1.8, 4.6)
    cyl(0.12, 1.4, (x, FY, T + 18.8), 'Gold', segs=6)
    ico(0.35, (x, FY, T + 20.3), 'Gold', sub=1)
    # banner (5 x 12 in style C, a little smaller here) with a golden lozenge
    bx = x - sx * 0.0
    box((2.2, 0.12, 6.4), (bx, FY - 1.62, T + 5.6), 'Banner')
    box((2.5, 0.25, 0.25), (bx, FY - 1.7, T + 12.0), 'Metal')
    prism([(-0.6, 0), (0, 0.9), (0.6, 0), (0, -0.9)], 0.06, (bx, FY - 1.7, T + 9.6), 'Gold')
    prism([(-1.1, 0), (1.1, 0), (0, -0.9)], 0.12, (bx, FY - 1.62, T + 5.6), 'Banner')
    moss(x + sx * 1.3, FY - 1.4, T + 0.1, 0.55, 80 + sx)
GA = GATE - 1.6   # half width of the gate opening
prism(arch_pts(GATE - 1.5, T + 7.6, T + 13.8, 10), 2.8, (0, FY, 0), 'StoneM')
voussoirs(0, FY - 0.08, T + 7.6, GA, 2.9, 0.0, n=11, thick=1.0)
box((2 * GATE + 1.0, 3.2, 0.6), (0, FY, T + 13.8), 'StoneL', bevel=0.1)
# crenellated parapet over the gate
for i in range(5):
    box((1.0, 3.0, 1.0), (-2.4 + i * 1.2, FY, T + 14.4), 'StoneL' if i % 2 else 'StoneM', bevel=0.06)
# golden lozenge herald over the gate (no religious symbol), lantern under the arch
prism([(-1.0, 0), (0, 1.5), (1.0, 0), (0, -1.5)], 0.2, (0, FY - 1.5, T + 11.7), 'Gold')
prism([(-0.6, 0), (0, 0.9), (0.6, 0), (0, -0.9)], 0.24, (0, FY - 1.52, T + 11.7), 'Banner')
lantern(0, FY, T + 7.6 + GA - 0.2, hang=1.4, s=1.3)
# open gate leaves (dark wood, iron bands) folded back against the arch
for sx in (-1, 1):
    box((0.25, 2.6, 6.6), (sx * (GA - 0.1), FY + 1.8, T), 'Wood', rot=(0, 0, sx * 0.0))
    for z in (1.2, 4.8):
        box((0.3, 2.6, 0.25), (sx * (GA - 0.12), FY + 1.8, T + z), 'Metal')

# corner towers (front two and back-left); the bell tower takes the back-right corner
for sx, sy in ((-1, -1), (1, -1), (-1, 1)):
    x, y = sx * (H - 1.0), sy * (H - 1.0)
    box((4.8, 4.8, 1.6), (x, y, T), 'StoneD', bevel=0.15)
    box((4.0, 4.0, 10.0), (x, y, T + 1.6), 'Plaster')
    for q in range(5):  # corner quoins (only the corners seen from the street and the garden)
        for cx in (-1, 1):
            for cy in (-1, 1):
                if cy == sy and cx == sx:
                    continue  # outer back corner is hidden against the wall/roof
                L = 1.2 if q % 2 else 0.8
                box((0.25 + (L if q % 2 else 0.0), 0.25 + (0.0 if q % 2 else L), 1.6),
                    (x + cx * 1.9, y + cy * 1.9, T + 1.65 + q * 2.0), 'StoneL' if (q + cx) % 2 else 'StoneM')
    box((4.6, 4.6, 0.6), (x, y, T + 11.6), 'StoneL', bevel=0.12)
    box((3.9, 3.9, 0.6), (x, y, T + 11.0), 'Grime')
    pyramid_roof(x, y, T + 12.2, 2.9, 7.2)
    cyl(0.12, 1.6, (x, y, T + 19.2), 'Gold', segs=6)
    ico(0.36, (x, y, T + 21.0), 'Gold', sub=1)
    # glowing slit window on the street faces
    if sy < 0:
        box((0.6, 0.12, 1.8), (x, y - 2.03, T + 7.0), 'Flame')
        box((1.0, 0.3, 0.2), (x, y - 2.08, T + 6.85), 'StoneL')

# ---------------------------------------------------------------- healing pool
cyl(PR + 1.1, 0.6, (PX, PY, T), 'StoneD', segs=24)
torus(PR + 0.5, 0.55, (PX, PY, T + 0.65), 'StoneL', seg=24, ring=4)
cyl(PR, 0.05, (PX, PY, T + 0.62), 'Water', segs=24)
for i in range(4):
    a = 2 * math.pi * i / 4 + 0.4
    moss(PX + math.cos(a) * (PR + 0.6), PY + math.sin(a) * (PR + 0.6), T + 1.0, 0.7, 90 + i)
for i in range(10):
    a = 2 * math.pi * i / 10 + rnd.random() * 0.4
    d = 2.0 + rnd.random() * 3.2
    x, y = PX + math.cos(a) * d, PY + math.sin(a) * d
    cyl(0.8 + rnd.random() * 0.25, 0.04, (x, y, T + 0.68), 'LilyPad', segs=7)
    for p in range(6):
        b = 2 * math.pi * p / 6 + i
        bm = bmesh.new()
        v = [bm.verts.new(q) for q in ((0, 0, 0), (0.2, -0.13, 0.28), (0.48, 0, 0.46), (0.2, 0.13, 0.28))]
        bm.faces.new(v)
        xform(bm, (x, y, T + 0.72), (0, 0, b))
        link(bm, 'Lily')
    flame(x, y, T + 0.82, 0.14, 0.4)

# ---------------------------------------------------------------- the sun ring between two columns (the only sun)
RR = 6.0                 # rim radius -> ~14 studs across with the outer rim
RZ = T + 21.0            # ring centre height
COL_H = 30.0
COL_X = 12.0
for sx in (-1, 1):
    x = sx * COL_X
    box((3.0, 3.0, 1.2), (x, PY, T), 'StoneD', bevel=0.15)
    box((2.3, 2.3, 0.8), (x, PY, T + 1.2), 'StoneL', bevel=0.1)
    # drums of the shaft in two stone shades (visible joints), slight taper
    n = 7
    for d in range(n):
        h0 = T + 2.0 + d * (COL_H - 4.0) / n
        r0 = 0.85 - 0.18 * d / n
        cyl(r0, (COL_H - 4.0) / n - 0.08, (x, PY, h0), 'StoneL' if d % 2 else 'StoneM', segs=8, caps=d == 0,
            r2=0.85 - 0.18 * (d + 1) / n)
    for z in (6.0, 15.0, 23.0):
        torus(0.8 - 0.1 * z / 23, 0.11, (x, PY, T + z), 'Gold', seg=8, ring=3)
    moss(x + 0.8, PY - 0.9, T + 1.25, 0.5, 120 + sx)
    cyl(0.75, 0.8, (x, PY, T + COL_H - 2.0), 'StoneL', segs=10, r2=1.3)
    box((2.8, 2.8, 0.5), (x, PY, T + COL_H - 1.2), 'StoneL', bevel=0.08)
    # flame bowl on top
    cyl(0.4, 0.5, (x, PY, T + COL_H - 0.7), 'Gold', segs=8, r2=0.6)
    cyl(0.6, 0.5, (x, PY, T + COL_H - 0.2), 'Gold', segs=8, r2=1.1)
    ico(0.75, (x, PY, T + COL_H + 0.55), 'Flame', sub=1, scale=(1, 1, 1.6))
    # two sagging golden chains from the column head to the ring rim
    for (ex, ez, z0) in ((sx * RR * 0.72, RZ + RR * 0.72, T + COL_H - 1.0), (sx * (RR + 0.3), RZ, T + COL_H - 3.0)):
        p0 = Vector((x - sx * 0.9, PY, z0))
        p1 = Vector((ex, PY, ez))
        n = 4
        pts = []
        for li in range(n + 1):
            t = li / n
            q = p0.lerp(p1, t)
            q.z -= math.sin(t * math.pi) * 0.8
            pts.append(q)
        for qa, qb in zip(pts, pts[1:]):
            seg_between(qa, qb, 0.12, 'GoldDim', segs=4)
# ring itself: facing the gate (in the XZ plane), double rim
torus(RR, 0.5, (0, PY, RZ), 'Gold', seg=32, ring=6, rot=(math.pi / 2, 0, 0))
torus(RR - 1.0, 0.18, (0, PY, RZ), 'Gold', seg=24, ring=3, rot=(math.pi / 2, 0, 0))
for i in range(24):
    a = 2 * math.pi * i / 24
    if i % 2 == 0:
        L, w = 3.4 if i % 4 == 0 else 2.4, 0.9
    else:
        L, w = 1.3, 0.5
    blade(L, w, 0.16, (math.cos(a) * (RR + 0.35), PY, RZ + math.sin(a) * (RR + 0.35)), a, 'Gold')
for i in range(8):
    a = 2 * math.pi * i / 8 + math.pi / 8
    blade(RR - 1.6, 0.35, 0.08, (math.cos(a) * 1.0, PY, RZ + math.sin(a) * 1.0), a, 'GoldDim')
ico(1.15, (0, PY, RZ), 'Core', sub=2)
torus(1.35, 0.14, (0, PY, RZ), 'Gold', seg=16, ring=4, rot=(math.pi / 2, 0, 0))
# shaft of light: two nested open cones from the core down into the pool
cyl(5.0, RZ - T - 1.2, (0, PY, T + 0.62), 'Shaft', segs=24, r2=1.2, caps=False)
cyl(3.0, RZ - T - 1.2, (0, PY, T + 0.62), 'Shaft', segs=16, r2=0.6, caps=False)

# ---------------------------------------------------------------- bell tower (back-right corner), +40% height
TX, TY = H - 2.4, H - 2.4
SH = 30.0                 # shaft height above its plinth
box((8.0, 8.0, 2.0), (TX, TY, T), 'StoneD', bevel=0.2)
box((6.4, 6.4, SH), (TX, TY, T + 2.0), 'Plaster')
for z in (11.0, 21.0):
    box((6.9, 6.9, 0.45), (TX, TY, T + 2.0 + z), 'StoneL', bevel=0.08)
    box((6.5, 6.5, 0.8), (TX, TY, T + 2.0 + z - 0.8), 'Grime')
# corner quoins up the whole shaft
q = 0
z = T + 2.0
while z < T + 2.0 + SH - 0.6:
    for cx, cy in ((-1, -1), (1, -1), (-1, 1)):  # the outer back corner is hidden
        if True:
            L = 1.4 if q % 2 else 0.9
            box((0.3 + (L if q % 2 else 0.0), 0.3 + (0.0 if q % 2 else L), 1.9),
                (TX + cx * 3.12, TY + cy * 3.12, z), 'StoneL' if q % 3 else 'StoneM')
    z += 2.0
    q += 1
# glowing slit windows and a round glowing window (rosette) on the faces seen from the town
for f in range(4):
    a = f * math.pi / 2
    px, py = TX + 3.25 * math.cos(a - math.pi / 2), TY + 3.25 * math.sin(a - math.pi / 2)
    for zz in (8.0, 15.0):
        box((0.8, 0.12, 2.8), (px, py, T + 2.0 + zz), 'Flame', rot=(0, 0, a))
        box((1.3, 0.35, 0.25), (px, py, T + 2.0 + zz - 0.2), 'StoneL', rot=(0, 0, a))
for (dx, dy, rz) in ((0, -3.25, 0.0), (-3.25, 0, -math.pi / 2)):
    cyl(1.3, 0.14, (TX + dx, TY + dy, T + 27.0), 'Flame', segs=12, rot=(math.pi / 2, 0, rz))
    torus(1.45, 0.22, (TX + dx * 1.02, TY + dy * 1.02, T + 27.0), 'StoneL', seg=14, ring=4, rot=(math.pi / 2, 0, rz))
    for k in range(4):
        b = k * math.pi / 4
        o = box((2.5, 0.12, 0.14), (0, 0, -0.07), 'Metal')
        o.matrix_world = (Matrix.Translation((TX + dx * 1.01, TY + dy * 1.01, T + 27.0)) @ Matrix.Rotation(rz, 4, 'Z')
                          @ Matrix.Rotation(b, 4, 'Y'))
# belfry: four corner piers, open round arches with voussoirs on every side
BZ = T + 2.0 + SH
for sx in (-1, 1):
    for sy in (-1, 1):
        box((1.5, 1.5, 8.0), (TX + sx * 2.55, TY + sy * 2.55, BZ), 'StoneL', bevel=0.12)
for f in range(4):
    a = f * math.pi / 2
    px, py = TX + 2.6 * math.cos(a - math.pi / 2), TY + 2.6 * math.sin(a - math.pi / 2)
    prism(arch_pts(1.95, BZ + 5.0, BZ + 8.0, 8), 1.0, (px, py, 0), 'Plaster', rot=(0, 0, a))
    voussoirs(px, py, BZ + 5.0, 1.8, 1.05, a, n=5, thick=0.5)
    box((3.9, 1.0, 1.0), (px, py, BZ), 'StoneM', rot=(0, 0, a))
box((7.2, 7.2, 0.8), (TX, TY, BZ + 8.0), 'StoneL', bevel=0.12)
# corner pinnacles
for sx in (-1, 1):
    for sy in (-1, 1):
        cyl(0.55, 2.6, (TX + sx * 3.1, TY + sy * 3.1, BZ + 8.8), 'Roof', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
        ico(0.22, (TX + sx * 3.1, TY + sy * 3.1, BZ + 11.5), 'Gold', sub=0)
# spire (octagonal slate with strips), golden orb and a small lantern on top
SPH = 13.0
cyl(3.8, SPH, (TX, TY, BZ + 8.8), 'Roof', segs=8, r2=0.0, rot=(0, 0, math.pi / 8))
for k in range(1, 5):
    f = k / 5
    cyl(3.8 * (1 - f) + 0.1, 0.22, (TX, TY, BZ + 8.8 + SPH * f - 0.11), 'RoofStrip', segs=8,
        r2=3.8 * (1 - f - 0.017) + 0.1, rot=(0, 0, math.pi / 8))
# dormers with a warm light on the spire (front and left)
for (dx, dy, rz) in ((0, -2.6, 0.0), (-2.6, 0, -math.pi / 2)):
    prism([(-0.7, 0), (0.7, 0), (0.7, 1.4), (0, 2.2), (-0.7, 1.4)], 1.6, (TX + dx, TY + dy, BZ + 9.2), 'Roof',
          rot=(0, 0, rz))
    ox, oy = P(rz, 0, -0.82)
    box((0.7, 0.1, 1.1), (TX + dx + ox, TY + dy + oy, BZ + 9.4), 'Flame', rot=(0, 0, rz))
cyl(0.14, 2.0, (TX, TY, BZ + 8.8 + SPH - 0.6), 'Gold', segs=6)
ico(0.6, (TX, TY, BZ + 8.8 + SPH + 1.8), 'Gold', sub=1)
cyl(0.08, 1.4, (TX, TY, BZ + 8.8 + SPH + 2.3), 'Gold', segs=4)
ico(0.3, (TX, TY, BZ + 8.8 + SPH + 3.9), 'Flame', sub=1, scale=(1, 1, 1.5))
# bell beam and three bells
box((6.0, 0.5, 0.5), (TX, TY, BZ + 6.4), 'Wood', rot=(0, 0, math.pi / 4))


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
    link(bm, 'GoldDim')
    box((0.4 * s, 0.4 * s, 0.4 * s), (x, y, ztop), 'Wood')


bell(TX, TY, BZ + 6.3, 2.2)
d = 1.8 * 0.7071
bell(TX - d, TY + d, BZ + 6.4, 1.2)
bell(TX + d, TY - d, BZ + 6.4, 1.2)
lantern(TX, TY, BZ + 7.9, hang=0.6, s=0.9)
moss(TX - 3.8, TY - 3.2, T + 0.1, 0.9, 140)


# ---------------------------------------------------------------- white trees with fine golden leaves
def tree(x, y, h, seed):
    r = random.Random(seed)
    base = Vector((x, y, T + 0.1))
    lean = Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)).normalized() * 0.35
    pts = [base]
    for k in range(1, 4):
        pts.append(pts[-1] + Vector((0, 0, h * 0.18)) + lean * k * 0.4
                   + Vector((r.uniform(-.25, .25), r.uniform(-.25, .25), 0)))
    rads = [0.6, 0.45, 0.34, 0.24]
    for a, b, ra, rb in zip(pts, pts[1:], rads, rads[1:]):
        seg_between(a, b, ra, 'Bark', segs=5, r2=rb)
    # root flare
    for k in range(3):
        ang = k * 2 * math.pi / 3 + r.uniform(-.3, .3)
        seg_between(base + Vector((0, 0, 0.9)), base + Vector((math.cos(ang) * 1.3, math.sin(ang) * 1.3, -0.1)), 0.28,
                    'Bark', segs=4, r2=0.08)
    top = pts[-1]
    clusters = []
    for k in range(5):
        ang = k * 2 * math.pi / 5 + r.uniform(-.4, .4)
        mid = pts[-2] + Vector((math.cos(ang) * h * 0.12, math.sin(ang) * h * 0.12, h * 0.16))
        tip = mid + Vector((math.cos(ang) * h * 0.16, math.sin(ang) * h * 0.16, h * r.uniform(0.04, 0.14)))
        seg_between(pts[-2], mid, 0.22, 'Bark', segs=4, r2=0.14)
        seg_between(mid, tip, 0.14, 'Bark', segs=4, r2=0.05)
        clusters.append(tip)
    clusters.append(top + Vector((0, 0, h * 0.16)))
    # soft inner masses (smooth shaded) with many small leaf cards over them
    for i, c in enumerate(clusters):
        s = r.uniform(1.4, 1.8) if i < 5 else 2.0
        ico(s, tuple(c), 'LeafB', sub=1, scale=(1.2, 1.2, 0.85), jitter=0.12, seed=seed * 10 + i)
        for j in range(18):
            u = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1) * 0.8)).normalized()
            p = c + Vector((u.x * s * 1.25, u.y * s * 1.25, u.z * s * 0.95))
            leaf_card(tuple(p), r.uniform(0.35, 0.55), 'LeafA', r)
    # a few fallen leaves on the grass
    for k in range(10):
        a = r.uniform(0, 6.28)
        d_ = r.uniform(0.8, 3.2)
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in ((-0.18, 0, 0), (0, 0.32, 0), (0.18, 0, 0), (0, -0.2, 0))]
        bm.faces.new(v)
        xform(bm, (x + math.cos(a) * d_, y + math.sin(a) * d_, T + 0.16), (0, 0, a))
        link(bm, 'LeafA')


for i, (x, y) in enumerate(((-9.5, -9.5), (9.5, -9.5), (-10.0, 10.5), (8.0, 11.0))):
    tree(x, y, 11.0 + (i % 2) * 1.5, 30 + i)

# ---------------------------------------------------------------- floating candles round the pool
for i in range(14):
    a = 2 * math.pi * i / 14 + rnd.uniform(-0.1, 0.1)
    d = rnd.uniform(6.8, 9.0)
    z = T + rnd.uniform(2.0, 7.0)
    x, y = PX + math.cos(a) * d, PY + math.sin(a) * d
    if abs(x) > 9.5 and abs(y - PY) < 2.2:
        continue  # keep clear of the columns
    candle(x, y, z, rnd.uniform(0.6, 1.1), 0.16)

# ---------------------------------------------------------------- back altar: candle bank and a flame bowl
AY = IN - 2.4
box((7.4, 3.0, 0.8), (0, AY, T), 'StoneD', bevel=0.15)
box((6.0, 2.2, 1.6), (0, AY, T + 0.8), 'StoneL', bevel=0.12)
box((6.4, 2.6, 0.3), (0, AY, T + 2.4), 'StoneM', bevel=0.06)
prism(arch_pts(2.4, T + 4.8, T + 8.2, 8), 1.0, (0, AY + 0.8, T + 0.0), 'StoneL')
box((5.6, 1.0, 1.5), (0, AY + 0.8, T + 2.7), 'StoneM')
voussoirs(0, AY + 0.75, T + 4.8, 2.0, 1.05, 0.0, n=7, thick=0.45)
# warm niche glow behind the bowl
box((3.6, 0.1, 4.2), (0, AY + 1.25, T + 2.9), 'Grime')
cyl(0.35, 0.9, (0, AY - 0.2, T + 2.7), 'Gold', segs=8, r2=0.25)
cyl(0.5, 0.5, (0, AY - 0.2, T + 3.6), 'Gold', segs=10, r2=1.1)
ico(0.8, (0, AY - 0.2, T + 4.5), 'Flame', sub=1, scale=(1, 1, 1.5))
for k in range(9):
    x = -2.8 + k * 0.7
    if abs(x) < 0.8:
        continue
    candle(x, AY - 0.8 - (k % 2) * 0.35, T + 2.7, 0.4 + (4 - abs(k - 4)) * 0.12)
for k in range(7):
    candle(-2.6 + k * 0.85, AY - 1.8, T + 0.8, 0.3 + (k % 3) * 0.15)


def shrine(x, y, rot):
    c, s = math.cos(rot), math.sin(rot)
    box((2.4, 1.8, 0.8), (x, y, T), 'StoneD', rot=(0, 0, rot), bevel=0.1)
    box((1.6, 1.1, 3.0), (x, y, T + 0.8), 'StoneL', rot=(0, 0, rot), bevel=0.1)
    pyramid_roof(x, y, T + 3.8, 1.1, 1.6)
    ico(0.18, (x, y, T + 5.5), 'Gold', sub=0)
    fx, fy = x - s * -0.58, y + c * -0.58
    box((0.9, 0.1, 1.3), (fx, fy, T + 1.9), 'Flame', rot=(0, 0, rot))
    for k in (-0.6, 0.0, 0.6):
        cx, cy = x + c * k - s * -1.15, y + s * k + c * -1.15
        candle(cx, cy, T + 0.8, 0.45 if k else 0.7, 0.12)


shrine(-13.0, -5.0, -math.pi / 2)
shrine(13.0, 7.0, math.pi / 2)

# ---------------------------------------------------------------- merchant counter (front gallery, left of the gate)
MX, MY = -11.0, -17.2
box((6.4, 1.6, 2.0), (MX, MY, T + 0.1), 'Wood', bevel=0.08)
box((6.8, 2.0, 0.25), (MX, MY, T + 2.1), 'StoneL', bevel=0.06)
box((6.5, 0.1, 1.2), (MX, MY - 0.82, T + 0.6), 'Banner')
box((6.5, 0.12, 0.2), (MX, MY - 0.84, T + 1.7), 'Gold')
# goods: jars of warm salve (glowing), a book, a small lamp
for k, x in enumerate((-2.6, -2.1, -1.6, 2.0, 2.5)):
    cyl(0.22, 0.45, (MX + x, MY, T + 2.35), 'Flame' if k % 2 else 'Wax', segs=6)
    cyl(0.08, 0.2, (MX + x, MY, T + 2.8), 'Wood', segs=4)
box((0.9, 0.7, 0.18), (MX - 0.3, MY + 0.1, T + 2.35), 'Banner', rot=(0, 0, 0.3))
box((0.8, 0.6, 0.14), (MX - 0.3, MY + 0.1, T + 2.53), 'Wax', rot=(0, 0, 0.3))
for x in (-2.7, 2.7):
    box((0.25, 0.25, 4.6), (MX + x, MY + 0.9, T), 'Wood')
box((6.0, 0.3, 0.3), (MX, MY + 0.9, T + 4.6), 'Wood')
roof(0, FY + 0.9, T + 8.4, MY + 1.4, T + 4.8, 7.4, x=MX, strips=0.9)
lantern(MX + 2.0, MY + 0.9, T + 4.6, hang=0.5, s=0.8)

# ---------------------------------------------------------------- join and export
bpy.context.view_layer.update()
finals = []
for m, objs in parts.items():
    if not objs:
        continue
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = MESH[m]
    o.data.name = MESH[m]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for p in o.data.polygons:
        p.use_smooth = m in SMOOTH
    finals.append(o)

tris = 0
for o in finals:
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    tris += n
    print('%-30s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 1) for x in lo], [round(x, 1) for x in hi])

for o in bpy.data.objects:
    o.select_set(o in finals)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)


# ---------------------------------------------------------------- render (direction C: cool dusk)
def world_gradient(world, zenith, horizon, strength):
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hexcol(horizon)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = hexcol(zenith)
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    return bg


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
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(os.environ.get('THREADS', '2'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast' if shot != 3 else 'None'
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.6'))
    world = bpy.data.worlds.new('w')
    sc.world = world
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_end = 2000
    if shot in (1, 2):
        world_gradient(world, '#1A2236', '#3A4A6A', 1.0)
        # street, surrounding ground, a few neighbour blocks and distant snowy peaks (render only)
        mat('RGround', '#3F5A36', 'x', 1.0)
        mat('RSnow', '#DCE5F0', 'x', 0.8)
        mat('RMount', '#2C3448', 'x', 1.0)
        mat('RHouse', '#2C3038', 'x', 1.0)
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=400)
        bmesh.ops.translate(bm, vec=(0, 0, -0.02), verts=bm.verts)
        link(bm, 'RGround')
        box((140, 16, 0.1), (0, STAIR_Y0 - 8.5, -0.05), 'Cobble')
        for k, (x, y, w, d, h) in enumerate(((-48, -36, 14, 10, 14), (-62, -10, 12, 16, 12), (46, -38, 16, 10, 13),
                                             (60, -8, 12, 14, 15), (-40, 48, 20, 12, 16), (44, 46, 18, 12, 14))):
            box((w, d, h), (x, y, 0), 'RHouse')
            cyl(max(w, d) * 0.62, h * 0.55, (x, y, h), 'Roof', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
            box((1.2, 0.2, 1.8), (x + w * 0.2, y - d / 2 - 0.12, h * 0.45), 'Flame')
            box((1.2, 0.2, 1.8), (x - w * 0.25, y - d / 2 - 0.12, h * 0.45), 'Flame')
        def peak(x, y, r_, h, seed):
            rr = random.Random(seed)
            for m_, f, zf in (('RMount', 1.0, 0.0), ('RSnow', 0.34, 0.66)):
                bm = bmesh.new()
                n = 11
                ring = [bm.verts.new((math.cos(2 * math.pi * i / n) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                      math.sin(2 * math.pi * i / n) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                      0.0)) for i in range(n)]
                tip = bm.verts.new((rr.uniform(-0.1, 0.1) * r_, rr.uniform(-0.1, 0.1) * r_, h * (1 - zf) + 1.0))
                for i in range(n):
                    bm.faces.new((ring[i], ring[(i + 1) % n], tip))
                xform(bm, (x, y, h * zf - 5 + (1.5 if zf else 0.0)), (0, 0, 0))
                link(bm, m_)
        for k, (x, y, r_, h) in enumerate(((-420, 760, 260, 420), (-120, 880, 300, 560), (220, 820, 260, 470),
                                           (520, 700, 240, 380), (-700, 600, 230, 330), (760, 560, 220, 320))):
            peak(x, y, r_, h, 500 + k * 17)
        # low, weak, warm-orange sun from the left
        sun_d = bpy.data.lights.new('sun', 'SUN')
        sun_d.energy = 1.4
        sun_d.color = (1.0, 170 / 255, 120 / 255)
        sun_d.angle = math.radians(3)
        sun = bpy.data.objects.new('sun', sun_d)
        sc.collection.objects.link(sun)
        sun.rotation_euler = (math.radians(80), 0, math.radians(-60))
        # cool sky fill from above
        fill_d = bpy.data.lights.new('fill', 'SUN')
        fill_d.energy = 0.35
        fill_d.color = (0.55, 0.62, 0.85)
        fill = bpy.data.objects.new('fill', fill_d)
        sc.collection.objects.link(fill)
        fill.rotation_euler = (math.radians(20), 0, math.radians(150))
        # warm point lights (in-game PointLights 255,186,110)
        warm = (1.0, 186 / 255, 110 / 255)
        lights = [((0, PY, RZ), 9000), ((0, PY, T + 2.0), 1800), ((0, AY - 1.5, T + 4.5), 700),
                  ((0, FY - 2.0, T + 8.0), 900), ((-COL_X, PY, T + COL_H + 1.5), 900), ((COL_X, PY, T + COL_H + 1.5), 900),
                  ((TX, TY, BZ + 6.0), 900), ((MX + 2.0, MY - 1.0, T + 3.4), 250)]
        for sx in (-1, 1):
            lights.append(((sx * (SW / 2 + 0.7), STAIR_Y0 - 0.8, 6.6), 500))
            for i in range(3):
                lights.append(((sx * (GATE + (i + 0.5) * BAY), FY - 0.6, SPRING + 0.6), 220))
        for loc, e in lights:
            ld = bpy.data.lights.new('pl', 'POINT')
            ld.energy = e
            ld.color = warm
            ld.shadow_soft_size = 0.8
            lo_ = bpy.data.objects.new('pl', ld)
            lo_.location = loc
            sc.collection.objects.link(lo_)
        # light atmosphere: thin homogeneous volume in a big box round the scene
        vol = bpy.data.materials.new('mist')
        vol.use_nodes = True
        nt = vol.node_tree
        nt.nodes.remove(nt.nodes['Principled BSDF'])
        vs = nt.nodes.new('ShaderNodeVolumeScatter')
        vs.inputs['Density'].default_value = float(os.environ.get('MIST', '0.0009'))
        vs.inputs['Color'].default_value = hexcol('#8294B9')
        nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
        MATS['mist'] = vol
        parts['mist'] = []
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(1400, 1400, 700), verts=bm.verts)
        link(bm, 'mist')
    if shot == 1:
        # 3/4 at the player's eye height, standing in the street before the stairs
        cam.location = (26.0, -58.0, 6.0)
        target = Vector((-2.0, 0.0, 17.0))
        cam_d.lens = 22
    elif shot == 2:
        # game camera, about 35 degrees down, further away
        cam.location = (-52.0, -76.0, 62.0)
        target = Vector((0.0, 2.0, 12.0))
        cam_d.lens = 30
    else:
        # silhouette on a light background, straight at the facade
        bg = world_gradient(world, '#E9ECF2', '#E9ECF2', 1.0)
        dark = mat('Sil', '#1E1E22', 'x', 1.0)
        sc.view_layers[0].material_override = dark
        cam.location = (14.0, -95.0, 16.0)
        target = Vector((2.0, 0.0, 20.0))
        cam_d.lens = 35
        sc.cycles.samples = 8
    d = target - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VERSION, shot))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)
