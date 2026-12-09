"""Owner 2026-12-08 (POPRAWKI1 #1, "the drops should look better"; Blender models "from many more pieces"): the loot pouch
and the loot chest as detailed meshes for ReplicatedStorage.Assets.Loot (Vfx/LootModel uses them instead of the Part
version of Logic/LootShapes once imported).

    lune run tools/loot/dump_shapes.luau > /tmp/loot_shapes.json
    python tools/loot/build_loot.py /tmp/loot_shapes.json <out_dir> [--render] [--fast]

(bpy from pip, or `blender -b --python tools/loot/build_loot.py -- <json> <out_dir>`.) Writes <out_dir>/loot_pouch.glb
and loot_chest.glb; with --render also hq_pouch.png, hq_chest_ajar.png, hq_chest_open.png and hq_overview.png.

Built in Roblox's axes (studs, +Y up, the front at -Z, the ground at y = 0, the same sizes as Logic/LootShapes) and
turned to Blender's at the end. Every mesh is `<piece>-<colour key>` (object and mesh data, Import 3D names the
MeshPart after the mesh): the game paints it from LootShapes.PALETTE / MESH_MATERIAL, "accent" in the rarity's colour
(LootShapes.ACCENT: bead, heapGem, heapJewel, lidGem), and turns the "lid…" pieces on the `loot_chest__hinge` marker. Markers
`<model>__ref` (a 1-stud cube at the ground centre), `__up` (2 studs up), `__fwd` (2 studs forward) give the frame back
whatever the import does (Util/MarkerFrame); tools/studio/sort_imports.luau moves the models into Assets.Loot.
Shapes are procedural with fixed seeds: a rebuild gives the same models.
"""

import json
import math
import os
import random
import re
import sys

import bpy  # noqa: I001 (first: the pip module registers bmesh and mathutils)
import bmesh
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lootscene as ls  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
RENDER = '--render' in argv
FAST = '--fast' in argv
ONLY = next((a.split('=', 1)[1].split(',') for a in argv if a.startswith('--only=')), None)
argv = [a for a in argv if not a.startswith('--')]
SHAPES = json.load(open(argv[0], encoding='utf-8'))
OUT = argv[1]
os.makedirs(OUT, exist_ok=True)
PALETTE = SHAPES['palette']
MESH_MATERIAL = SHAPES['meshMaterial']
ACCENT = SHAPES['accent']
HINGE = Vector(SHAPES['hinge'])
TAU = 2 * math.pi


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------------- mesh building


class Kit:
    """Meshes of one model by (piece, colour key), built in Roblox axes."""

    def __init__(self, name, seed):
        self.name = name
        self.rng = random.Random(seed)
        self.groups = {}
        self.flat = set()  # groups shaded flat (faceted gems)

    def bm(self, piece, key):
        k = (piece, key)
        if k not in self.groups:
            self.groups[k] = bmesh.new()
        return self.groups[k]


def bridge(bm, ra, rb, closed=True):
    n = len(ra)
    faces = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        faces.append(bm.faces.new((ra[i], ra[j], rb[j], rb[i])))
    return faces


def cap(bm, ring, flip=False, centre=None):
    c = centre if centre is not None else sum((v.co for v in ring), Vector()) / len(ring)
    cv = bm.verts.new(c)
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring[j], ring[i], cv) if flip else (ring[i], ring[j], cv))


def box(bm, size, mat=Matrix(), bevel=0.0, segments=1):
    """A box of `size` round its centre, placed by `mat` (no scale in `mat`), its edges bevelled."""
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat @ Matrix.Diagonal((*size, 1.0)))
    if bevel > 0:
        verts = set(res['verts'])
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=min(bevel, min(size) * 0.45), segments=segments, affect='EDGES',
                        profile=0.5, clamp_overlap=True)


def cylinder(bm, radius, depth, mat=Matrix(), segments=24, radius2=None):
    """A cylinder (or a cone) along local Y round its centre."""
    turn = Matrix.Rotation(math.radians(-90), 4, 'X')
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                          radius2=radius if radius2 is None else radius2, depth=depth, matrix=mat @ turn)


def sphere(bm, radius, mat=Matrix(), u=24, v=12, scale=(1, 1, 1)):
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=radius, matrix=mat @ Matrix.Diagonal((*scale, 1)))


def gem(bm, radius, mat=Matrix(), stretch=1.25):
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius, matrix=mat @ Matrix.Diagonal((1, stretch, 1, 1)))


def lathe(bm, profile, mat=Matrix(), segments=24, closed_bottom=False, closed_top=False):
    """Revolves [(r, y), ...] about local Y."""
    rings = []
    for r, y in profile:
        ring = []
        for j in range(segments):
            a = TAU * j / segments
            ring.append(bm.verts.new(mat @ Vector((math.cos(a) * r, y, math.sin(a) * r))))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        bridge(bm, a, b)
    if closed_bottom:
        cap(bm, rings[0], flip=True)
    if closed_top:
        cap(bm, rings[-1])
    return rings


def frame(origin, x_axis, y_axis):
    """The matrix whose X and Y axes are `x_axis` and `y_axis` (Y kept, X made square to it) at `origin`."""
    y = Vector(y_axis).normalized()
    x = Vector(x_axis)
    x = (x - y * x.dot(y)).normalized()
    z = x.cross(y)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def along(origin, direction):
    """A matrix at `origin` whose Y axis runs along `direction`."""
    d = Vector(direction).normalized()
    hint = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 0, 1))
    return frame(origin, hint, d)


def tube(bm, points, radius, segments=10, caps=True, groove=0.0, twist=0.0):
    """A tube along `points` (a rope with `groove`: strands twisted `twist` turns per stud)."""
    rings = []
    length = 0.0
    prev = None
    for i, p in enumerate(points):
        if prev is not None:
            length += (p - prev).length
        prev = p
        if i == 0:
            d = points[1] - points[0]
        elif i == len(points) - 1:
            d = points[-1] - points[-2]
        else:
            d = points[i + 1] - points[i - 1]
        m = along(p, d)
        r_here = radius(i / (len(points) - 1)) if callable(radius) else radius
        ring = []
        for j in range(segments):
            a = TAU * j / segments
            r = r_here * (1 - groove * (0.5 + 0.5 * math.sin(3 * a + TAU * twist * length)))
            ring.append(bm.verts.new(m @ Vector((math.cos(a) * r, 0, math.sin(a) * r))))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        bridge(bm, a, b)
    if caps:
        cap(bm, rings[0], flip=True)
        cap(bm, rings[-1])


def coin(bm, mat, detail=True):
    """A coin of 0.3 studs lying on local XZ round `mat`'s origin: a raised rim and middle when `detail`."""
    if detail:
        profile = [(0.0, 0.021), (0.055, 0.021), (0.06, 0.016), (0.118, 0.016), (0.124, 0.025), (0.146, 0.025),
                   (0.15, 0.019), (0.15, -0.019), (0.146, -0.025), (0.124, -0.025), (0.118, -0.016), (0.06, -0.016),
                   (0.055, -0.021), (0.0, -0.021)]
        lathe(bm, profile, mat, 24)
    else:
        profile = [(0.0, 0.019), (0.12, 0.019), (0.135, 0.024), (0.15, 0.018), (0.15, -0.018), (0.135, -0.024),
                   (0.12, -0.019), (0.0, -0.019)]
        lathe(bm, profile, mat, 16)


def project(tree, origin, direction):
    """Where a ray hits the surface and the surface's normal facing the ray (None, None on a miss)."""
    d = Vector(direction).normalized()
    hit = tree.ray_cast(Vector(origin), d, 20.0)
    if hit[0] is None:
        return None, None
    n = hit[1].normalized()
    return hit[0], (-n if n.dot(d) > 0 else n)


def tree_of(bm):
    return BVHTree.FromBMesh(bm)


def finish(kit, markers):
    """Objects in Blender's axes, named `<piece>-<key>`, plus the markers; returns them."""
    objs = []
    for (piece, key), bm in kit.groups.items():
        name = f'{piece}-{key}'
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.transform(bm, matrix=ls.R2B, verts=bm.verts)
        uv = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for loop in f.loops:
                c = loop.vert.co
                u, v = [(c.y, c.z), (c.x, c.z), (c.x, c.y)][ax]
                loop[uv].uv = (u / 4, v / 4)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        flat = (piece, key) in kit.flat
        for p in mesh.polygons:
            p.use_smooth = not flat
        if not flat:
            try:
                mesh.set_sharp_from_angle(angle=math.radians(50))
            except AttributeError:
                pass
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        objs.append(obj)
    for suffix, at, size in markers:
        name = f'{kit.name}{suffix}'
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=size, matrix=Matrix.Translation(ls.R2B @ Vector(at)))
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        objs.append(obj)
    return objs


FRAME_MARKERS = [('__ref', (0, 0, 0), 1.0), ('__up', (0, 2, 0), 0.1), ('__fwd', (0, 0, -2), 0.1)]


# ---------------------------------------------------------------------------------------------------- pouch

# The sack's outline from the middle of its foot to the neck under the cord (radius, height).
SACK = [(0.3, 0.0), (0.5, 0.012), (0.64, 0.045), (0.74, 0.1), (0.81, 0.18), (0.855, 0.29), (0.87, 0.41),
        (0.86, 0.53), (0.83, 0.65), (0.77, 0.77), (0.69, 0.88), (0.6, 0.98), (0.51, 1.07), (0.43, 1.16), (0.36, 1.25),
        (0.31, 1.33), (0.285, 1.4), (0.27, 1.46), (0.265, 1.52), (0.27, 1.57)]
# The ruffled mouth above the cord, outside then inside (the rim at the turn).
RUFFLE = [(0.27, 1.57), (0.3, 1.62), (0.35, 1.67), (0.4, 1.72), (0.44, 1.765), (0.455, 1.8), (0.445, 1.825)]
MOUTH = [(0.445, 1.825), (0.42, 1.83), (0.385, 1.81), (0.34, 1.77), (0.29, 1.72), (0.24, 1.68), (0.17, 1.655),
         (0.1, 1.652)]
SEG = 72


def sack_shape(a, i, r, y, seed):
    """Lumps of what is inside, gathered pleats towards the neck, a slumped foot."""
    if r < 1e-4:
        return r, y
    p = Vector((math.cos(a) * 0.9, y * 0.9, math.sin(a) * 0.9))
    lump = noise.noise(p * 1.4 + Vector((seed, 0, 0))) * 0.065 + noise.noise(p * 3.1 + Vector((0, seed, 0))) * 0.02
    body = smoothstep(0.02, 0.2, y) * (1 - smoothstep(1.1, 1.38, y))
    gather = smoothstep(0.85, 1.42, y) * (1 - smoothstep(1.5, 1.57, y))
    pleat = math.sin(11 * a + 0.6 * math.sin(3 * a + 1.3)) * 0.075 * gather
    rr = r * (1 + lump * body + pleat)
    return rr, y + 0.025 * gather * math.cos(11 * a)


def ruffle_shape(a, t, r, y):
    """The mouth's rim waves up and down and in and out more towards its edge."""
    w = smoothstep(0.0, 1.0, t)
    return r * (1 + 0.11 * w * math.sin(9 * a + 0.5)), y + 0.055 * w * math.sin(9 * a + 2.0)


def revolve(bm, profile, shape, segments=SEG):
    rings = []
    for i, (r, y) in enumerate(profile):
        ring = []
        for j in range(segments):
            a = TAU * j / segments
            rr, yy = shape(a, i, r, y)
            ring.append(bm.verts.new((math.cos(a) * rr, yy, math.sin(a) * rr)))
        rings.append(ring)
    for ra, rb in zip(rings, rings[1:]):
        bridge(bm, ra, rb)
    return rings


def build_pouch():
    kit = Kit('loot_pouch', 11)
    seed = 3.7
    sack = kit.bm('sack', 'leather')
    rings = revolve(sack, SACK, lambda a, i, r, y: sack_shape(a, i, r, y, seed))
    cap(sack, rings[0], flip=True, centre=Vector((0, 0.0, 0)))
    bmesh.ops.recalc_face_normals(sack, faces=sack.faces)
    tree = tree_of(sack)

    n = len(RUFFLE) - 1
    ruffle = kit.bm('ruffle', 'leatherLight')
    revolve(ruffle, RUFFLE, lambda a, i, r, y: ruffle_shape(a, i / n, r, y))
    mouth = kit.bm('mouth', 'leatherDark')
    inner = revolve(mouth, MOUTH, lambda a, i, r, y: ruffle_shape(a, max(0.0, 1 - i / 2), r, y))
    cap(mouth, inner[-1], centre=Vector((0, MOUTH[-1][1], 0)))

    gold = kit.bm('coin', 'gold')
    # coins peeking out of the mouth
    coin(gold, frame((0.07, 1.84, -0.02), (1, 0, 0.25), (0.25, 0.32, -0.92)))
    coin(gold, frame((-0.1, 1.81, 0.08), (0, 0, 1), (-0.7, 0.45, 0.4)))
    # spilled on the ground
    coin(gold, frame((0.86, 0.021, -0.58), (1, 0, 0.3), (0, 1, 0)))
    coin(gold, frame((1.05, 0.04, -0.2), (1, 0, 0), (0.12, 1, 0.05)))
    coin(gold, frame((0.72, 0.2, -0.76), (0.6, 0, 0.6), (0.5, 0.6, -0.6)))
    coin(gold, frame((-0.82, 0.021, -0.62), (1, 0, -0.4), (0, 1, 0)))

    # the cord wound twice round the neck, its knot in front and two tails with beads
    cord = kit.bm('cord', 'cord')
    front = -math.pi / 2  # -Z
    turns = []
    start, end = front + 0.35, front + 0.35 + TAU * 1.85
    steps = 120
    for k in range(steps + 1):
        t = k / steps
        a = start + (end - start) * t
        y = 1.475 + 0.065 * t
        r = 0.292 + 0.01 * math.sin(a * 2)
        turns.append(Vector((math.cos(a) * r, y, math.sin(a) * r)))
    tube(cord, turns, 0.036, segments=10, groove=0.28, twist=9)
    knot_at = Vector((0, 1.505, -0.322))
    sphere(cord, 0.085, Matrix.Translation(knot_at), 16, 10, scale=(1.25, 1.05, 0.95))
    loop = []
    for k in range(25):
        a = TAU * k / 24
        loop.append(knot_at + Vector((0, math.sin(a) * 0.075, math.cos(a) * 0.06 - 0.01)))
    tube(cord, loop, 0.028, segments=8, caps=False, groove=0.25, twist=9)
    beads = kit.bm('bead', 'accent')
    for side, (x, y) in ((-1, (-0.21, 0.99)), (1, (0.18, 1.04))):
        pts = []
        start_pt = knot_at + Vector((side * 0.045, -0.05, -0.03))
        for k in range(15):
            t = k / 14
            px = start_pt.x + (x - start_pt.x) * t
            py = start_pt.y + (y - start_pt.y) * t - 0.04 * math.sin(math.pi * t)
            # lie on the sack: cast from in front towards the axis
            origin = Vector((px, py, -2.0))
            hit, normal = project(tree, origin, Vector((0, 0, 1)))
            if hit is None:
                hit, normal = Vector((px, py, -0.6)), Vector((0, 0, -1))
            lift = 0.04 + 0.02 * (1 - t)
            pts.append(hit + normal * lift if k > 0 else start_pt)
        tube(cord, pts, lambda t: 0.03 - 0.006 * t, segments=8, groove=0.25, twist=9)
        tip = pts[-1]
        normal = (pts[-1] - pts[-2]).normalized()
        cylinder(gold, 0.034, 0.05, along(tip + normal * 0.02, normal), 12, radius2=0.042)
        sphere(beads, 0.075, Matrix.Translation(tip + normal * 0.09), 20, 12)

    # a stitched patch on the front, laid on the sack
    patch = kit.bm('patch', 'patch')
    thread = kit.bm('stitch', 'thread')
    facing = Vector((0.3, 0, -0.954)).normalized()
    side_dir = Vector((-facing.z, 0, facing.x))  # to the right of the patch as seen from the front
    centre_y, half_w, half_h = 0.56, 0.2, 0.17
    grid = 8

    def on_sack(u, v, lift):
        origin = side_dir * u + Vector((0, centre_y + v, 0)) + facing * 2.0
        hit, normal = project(tree, origin, -facing)
        if hit is None:
            return None, None
        return hit + normal * lift, normal

    front_rows, back_rows = [], []
    for i in range(grid + 1):
        fr, br = [], []
        for j in range(grid + 1):
            u = -half_w + 2 * half_w * j / grid
            v = -half_h + 2 * half_h * i / grid
            v += 0.012 * math.sin(u * 9)  # a little uneven
            p, n = on_sack(u, v, 0.016)
            fr.append(patch.verts.new(p))
            br.append(patch.verts.new(p - n * 0.024))
        front_rows.append(fr)
        back_rows.append(br)
    for i in range(grid):
        for j in range(grid):
            patch.faces.new((front_rows[i][j], front_rows[i][j + 1], front_rows[i + 1][j + 1], front_rows[i + 1][j]))
            patch.faces.new((back_rows[i][j], back_rows[i + 1][j], back_rows[i + 1][j + 1], back_rows[i][j + 1]))
    edge = ([(0, j) for j in range(grid + 1)] + [(i, grid) for i in range(1, grid + 1)]
            + [(grid, j) for j in range(grid - 1, -1, -1)] + [(i, 0) for i in range(grid - 1, 0, -1)])
    for k in range(len(edge)):
        a, b = edge[k], edge[(k + 1) % len(edge)]
        patch.faces.new((front_rows[a[0]][a[1]], back_rows[a[0]][a[1]], back_rows[b[0]][b[1]],
                         front_rows[b[0]][b[1]]))

    def stitch(p, n, direction, length=0.045):
        d = (direction - n * direction.dot(n)).normalized()
        box(thread, (0.014, length, 0.012), frame(p, n.cross(d), d), bevel=0.004)

    inset = 0.035
    for k in range(7):
        t = (k + 0.5) / 7
        u = -half_w + inset + (2 * half_w - 2 * inset) * t
        for v in (-half_h + inset, half_h - inset):
            p, n = on_sack(u, v, 0.03)
            if p is not None:
                stitch(p, n, side_dir, 0.024)
    for k in range(5):
        t = (k + 0.5) / 5
        v = -half_h + inset + (2 * half_h - 2 * inset) * t
        for u in (-half_w + inset, half_w - inset):
            p, n = on_sack(u, v, 0.03)
            if p is not None:
                stitch(p, n, Vector((0, 1, 0)), 0.024)
    # a seam of cross stitches down the right side
    for k in range(13):
        y = 0.2 + k * 0.085
        hit, n = project(tree, Vector((2.0, y, 0.05)), Vector((-1, 0, 0)))
        if hit is None:
            continue
        p = hit + n * 0.012
        for tilt in (0.7, -0.7):
            d = Vector((0, math.cos(tilt), math.sin(tilt)))
            stitch(p, n, d, 0.05)
    return kit


# ---------------------------------------------------------------------------------------------------- chest

W, D, TOP = 1.9, 1.25, 0.92  # body width, depth, the rim's height
WALL = 0.1
LID_A, LID_B = 0.625, 0.595  # the lid's half depth and height (outer face of the planks)
PLANK = 0.07
BAND = 0.035


def lid_point(phi, grow=0.0, x=0.0):
    """A point on the lid's half ellipse (phi 0 at the front, pi at the back), `grow` studs outside the planks."""
    return Vector((x, TOP + (LID_B + grow) * math.sin(phi), -(LID_A + grow) * math.cos(phi)))


def arc_slab(bm, phi0, phi1, inner, outer, x0, x1, steps=8):
    """A curved slab of the lid between angles and between two offsets from its outer face."""
    rows = []
    for k in range(steps + 1):
        phi = phi0 + (phi1 - phi0) * k / steps
        rows.append([bm.verts.new(lid_point(phi, g, x)) for g, x in
                     ((outer, x0), (outer, x1), (inner, x1), (inner, x0))])
    for a, b in zip(rows, rows[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rows[0])
    bm.faces.new(list(reversed(rows[-1])))


def build_chest():
    kit = Kit('loot_chest', 23)
    rng = kit.rng
    wood = kit.bm('plank', 'wood')
    base = kit.bm('base', 'woodDark')
    iron = kit.bm('band', 'iron')
    brass = kit.bm('brass', 'brass')
    keyhole = kit.bm('keyhole', 'keyhole')
    gold = kit.bm('gold', 'gold')
    heap_coins = kit.bm('heapCoin', 'gold')  # its own mesh: Import 3D thins a mesh over ~8.5k triangles
    gems = kit.bm('heapGem', 'accent')  # the glowing core (Neon, the light)
    jewels = kit.bm('heapJewel', 'accent')  # faceted, shiny
    kit.flat.add(('heapGem', 'accent'))
    kit.flat.add(('heapJewel', 'accent'))

    # walls of four planks each, a floor and bun feet
    rows = 4
    h = (TOP - 0.1) / rows
    for i in range(rows):
        y = 0.1 + h * (i + 0.5)
        for z in (-(D - WALL) / 2, (D - WALL) / 2):
            off = rng.uniform(-0.004, 0.004)
            box(wood, (W, h - 0.012, WALL), Matrix.Translation((0, y, z + off)), bevel=0.014, segments=2)
        for x in (-(W - WALL) / 2, (W - WALL) / 2):
            off = rng.uniform(-0.004, 0.004)
            box(wood, (WALL, h - 0.012, D - 2 * WALL + 0.02), Matrix.Translation((x + off, y, 0)), bevel=0.014,
                segments=2)
    box(base, (W - 2 * WALL, 0.08, D - 2 * WALL), Matrix.Translation((0, 0.14, 0)))
    for fx in (-0.8, 0.8):
        for fz in (-0.5, 0.5):
            sphere(base, 0.13, Matrix.Translation((fx, 0.075, fz)), 16, 8, scale=(1, 0.6, 1))

    # iron: bands round the foot and the rim, straps front and back and on the sides
    for y, hh in ((0.155, 0.09), (TOP - 0.045, 0.08)):
        for z in (-1, 1):
            box(iron, (W + 0.06, hh, 0.03), Matrix.Translation((0, y, z * (D / 2 + 0.015))), bevel=0.008)
        for x in (-1, 1):
            box(iron, (0.03, hh, D + 0.06), Matrix.Translation((x * (W / 2 + 0.015), y, 0)), bevel=0.008)
    for x in (-0.62, 0.62):
        for z in (-1, 1):
            box(iron, (0.12, TOP - 0.1, 0.03), Matrix.Translation((x, (TOP + 0.1) / 2, z * (D / 2 + 0.02))),
                bevel=0.008)
    for x in (-1, 1):
        box(iron, (0.03, TOP - 0.1, 0.12), Matrix.Translation((x * (W / 2 + 0.02), (TOP + 0.1) / 2, 0)), bevel=0.008)
    # side handles: two mounts and a hanging bow
    for x in (-1, 1):
        xo = x * (W / 2 + 0.045)
        for z in (-0.19, 0.19):
            box(iron, (0.03, 0.11, 0.08), Matrix.Translation((x * (W / 2 + 0.03), 0.66, z)), bevel=0.008)
        pts = []
        for k in range(17):
            t = k / 16
            a = math.pi * t
            pts.append(Vector((xo + x * 0.03 * math.sin(a), 0.66 - 0.16 * math.sin(a), -0.19 + 0.38 * t)))
        tube(iron, pts, 0.022, segments=10)

    # brass: corner caps wrapped round the corners, rivets on every strap and band, the lock plate
    for x in (-1, 1):
        for y in (0.2, TOP - 0.06):
            for z in (-1, 1):
                cx, cz = x * (W / 2 + 0.025), z * (D / 2 + 0.025)
                box(brass, (0.02, 0.17, 0.17), Matrix.Translation((cx, y, z * (D / 2 - 0.06))), bevel=0.006)
                box(brass, (0.17, 0.17, 0.02), Matrix.Translation((x * (W / 2 - 0.06), y, cz)), bevel=0.006)
    rivets = []
    for x in (-0.62, 0.62):
        for z in (-1, 1):
            for y in (0.25, 0.42, 0.59, 0.76):
                rivets.append(((x, y, z * (D / 2 + 0.036)), (0, 0, z)))
    for x in (-1, 1):
        for y in (0.25, 0.42, 0.59, 0.76):
            rivets.append(((x * (W / 2 + 0.036), y, 0), (x, 0, 0)))
    for y in (0.155, TOP - 0.045):
        for z in (-1, 1):
            for x in (-0.85, -0.32, 0.32, 0.85):
                rivets.append(((x, y, z * (D / 2 + 0.031)), (0, 0, z)))
        for x in (-1, 1):
            for z in (-0.4, 0.4):
                rivets.append(((x * (W / 2 + 0.031), y, z), (x, 0, 0)))
    for at, n in rivets:
        sphere(brass, 0.022, along(Vector(at), Vector(n)), 10, 5, scale=(1, 0.6, 1))
    # the lock plate: a shield with a pointed foot, its keyhole and four rivets
    plate = []
    outline = [(-0.17, 0.17), (0.17, 0.17), (0.17, -0.07), (0.1, -0.15), (0.0, -0.19), (-0.1, -0.15), (-0.17, -0.07)]
    zf = -(D / 2 + 0.02)
    for px, py in outline:
        plate.append((brass.verts.new((px, 0.68 + py, zf - 0.015)), brass.verts.new((px, 0.68 + py, zf + 0.015))))
    brass.faces.new([a for a, _ in plate])
    brass.faces.new([b for _, b in reversed(plate)])
    for k in range(len(plate)):
        a, b = plate[k], plate[(k + 1) % len(plate)]
        brass.faces.new((a[0], b[0], b[1], a[1]))
    for px, py in ((-0.12, 0.12), (0.12, 0.12), (-0.12, -0.06), (0.12, -0.06)):
        sphere(brass, 0.02, along(Vector((px, 0.68 + py, zf - 0.016)), Vector((0, 0, -1))), 10, 5, scale=(1, 0.6, 1))
    cylinder(keyhole, 0.03, 0.012, along(Vector((0, 0.7, zf - 0.016)), Vector((0, 0, -1))), 16)
    box(keyhole, (0.03, 0.08, 0.012), Matrix.Translation((0, 0.655, zf - 0.016)))

    # inside: a heap of gold up to the rim, coins on it, a cup and gems of the rarity's colour
    hw, hd = W / 2 - WALL - 0.01, D / 2 - WALL - 0.01
    nx, nz = 22, 14
    grid = []
    for i in range(nx + 1):
        row = []
        for j in range(nz + 1):
            x = -hw + 2 * hw * i / nx
            z = -hd + 2 * hd * j / nz
            mound = (1 - (x / (hw + 0.15)) ** 2) * (1 - (z / (hd + 0.12)) ** 2)
            bump = noise.noise(Vector((x * 3.2, z * 3.2, 1.7))) * 0.035
            y = 0.5 + 0.38 * mound + bump
            row.append(gold.verts.new((x, y, z)))
        grid.append(row)
    for i in range(nx):
        for j in range(nz):
            gold.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    heap_tree = tree_of(gold)

    def heap_at(x, z):
        hit, n = project(heap_tree, Vector((x, 3.0, z)), Vector((0, -1, 0)))
        return (hit, n) if hit is not None else (Vector((x, 0.8, z)), Vector((0, 1, 0)))

    gem_spots = (((-0.42, 0.05), 0.13), ((0.3, -0.15), 0.11), ((0.02, 0.2), 0.1), ((-0.68, -0.2), 0.085))

    def clear_of_gems(x, z):
        return all((x - gx) ** 2 + (z - gz) ** 2 > (r + 0.13) ** 2 for (gx, gz), r in gem_spots)

    placed = 0
    while placed < 26:
        x, z = rng.uniform(-hw + 0.12, hw - 0.12), rng.uniform(-hd + 0.12, hd - 0.12)
        if not clear_of_gems(x, z):
            continue
        placed += 1
        p, n = heap_at(x, z)
        tilt = Vector((rng.uniform(-0.6, 0.6), 1, rng.uniform(-0.6, 0.6)))
        up = (n + tilt).normalized()
        coin(heap_coins, frame(p + up * 0.02, Vector((1, 0, rng.uniform(-1, 1))), up), detail=False)
    # a few coins standing on edge, half sunk
    placed = 0
    while placed < 4:
        x, z = rng.uniform(-hw + 0.2, hw - 0.2), rng.uniform(-hd + 0.15, hd - 0.15)
        if not clear_of_gems(x, z):
            continue
        placed += 1
        p, n = heap_at(x, z)
        face = Vector((rng.uniform(-1, 1), rng.uniform(-0.2, 0.2), rng.uniform(-1, 1)))
        coin(heap_coins, frame(p + Vector((0, 0.07, 0)), Vector((0, 1, 0)), face), detail=False)
    # a goblet lying on its side
    p, _ = heap_at(0.45, 0.12)
    cup = [(0.0, 0.0), (0.09, 0.0), (0.095, 0.012), (0.03, 0.02), (0.022, 0.06), (0.03, 0.12), (0.075, 0.14),
           (0.095, 0.2), (0.1, 0.27), (0.09, 0.27), (0.084, 0.205), (0.065, 0.15), (0.0, 0.14)]
    lathe(heap_coins, cup, frame(p + Vector((0, 0.06, 0)), Vector((0, 1, 0)), Vector((-0.9, 0.25, 0.35))), 20)
    # gems of the rarity's colour sitting on the gold
    for k, ((x, z), r) in enumerate(gem_spots):
        p, n = heap_at(x, z)
        gem(gems if k == 0 else jewels, r, frame(p + n * r * 0.9, Vector((1, 0, rng.uniform(-0.5, 0.5))), (n + Vector((0.2, 0, 0.1)))))
    # coins spilled on the ground in front
    for x, z, nrm in ((0.55, -0.88, (0, 1, 0)), (0.76, -1.0, (-0.1, 1, 0.15)), (-0.62, -0.92, (0, 1, 0)),
                      (-0.4, -1.05, (0.2, 1, -0.1))):
        coin(gold, frame((x, 0.025 + 0.03 * abs(nrm[0] + nrm[2]), z), Vector((1, 0, 0.2)), Vector(nrm)))

    # the lid: seven curved planks with flat ends, iron bands and end rims with rivets, the hasp and its gem
    planks = kit.bm('lidPlank', 'woodLid')
    lid_iron = kit.bm('lidBand', 'iron')
    lid_brass = kit.bm('lidBrass', 'brass')
    lid_gem = kit.bm('lidGem', 'accent')
    kit.flat.add(('lidGem', 'accent'))
    n_planks = 7
    gap = 0.012
    for k in range(n_planks):
        phi0 = math.pi * k / n_planks + (gap if k > 0 else 0)
        phi1 = math.pi * (k + 1) / n_planks - (gap if k < n_planks - 1 else 0)
        sink = rng.uniform(0, 0.006)
        arc_slab(planks, phi0, phi1, -PLANK, -sink, -W / 2, W / 2, steps=4)
    # the flat ends inside the planks
    for x in (-1, 1):
        x0, x1 = x * (W / 2 - 0.065), x * (W / 2 - 0.005)
        steps = 24
        outer_a, outer_b = LID_A - PLANK + 0.01, LID_B - PLANK + 0.01
        for xs in ((x0, x1),):
            ring_a, ring_b = [], []
            for k in range(steps + 1):
                phi = math.pi * k / steps
                y = TOP + outer_b * math.sin(phi)
                z = -outer_a * math.cos(phi)
                ring_a.append(planks.verts.new((xs[0], y, z)))
                ring_b.append(planks.verts.new((xs[1], y, z)))
            planks.faces.new(ring_a)
            planks.faces.new(list(reversed(ring_b)))
            for k in range(steps):
                planks.faces.new((ring_a[k], ring_a[k + 1], ring_b[k + 1], ring_b[k]))
            planks.faces.new((ring_a[-1], ring_a[0], ring_b[0], ring_b[-1]))
    for x, width in ((-0.62, 0.12), (0.62, 0.12), (-(W / 2 - 0.04), 0.075), (W / 2 - 0.04, 0.075)):
        arc_slab(lid_iron, 0.0, math.pi, 0.0, BAND, x - width / 2, x + width / 2, steps=28)
        if abs(x) < 0.7:
            for k in range(1, 8):
                phi = math.pi * k / 8
                p = lid_point(phi, BAND + 0.004, x)
                n = (p - Vector((x, TOP, 0)))
                n = Vector((0, n.y / (LID_B ** 2), n.z / (LID_A ** 2))).normalized()
                sphere(lid_brass, 0.021, along(p, n), 10, 5, scale=(1, 0.6, 1))
    # hasp: a strap from the lid's front over the rim, a plate with the gem's setting
    arc_slab(lid_brass, 0.0, 0.42, 0.0, 0.03, -0.075, 0.075, steps=6)
    zf2 = -(LID_A + 0.03)
    box(lid_brass, (0.15, 0.24, 0.028), Matrix.Translation((0, TOP - 0.1, zf2)), bevel=0.008)
    gem_at = Vector((0, TOP - 0.1, zf2 - 0.03))
    ring = []
    for k in range(25):
        a = TAU * k / 24
        ring.append(gem_at + Vector((math.cos(a) * 0.062, math.sin(a) * 0.062, 0.012)))
    tube(lid_brass, ring, 0.014, segments=8, caps=False)
    gem(lid_gem, 0.065, frame(gem_at, (1, 0, 0), (0, 0, -1)), stretch=0.9)
    return kit


# ---------------------------------------------------------------------------------------------------- export, preview


def export(kit, extra_markers=()):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = finish(kit, FRAME_MARKERS + list(extra_markers))
    for o in bpy.context.scene.objects:
        o.select_set(o in objs)
    path = os.path.join(OUT, f'{kit.name}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_yup=True, export_materials='NONE', export_normals=True)
    tris = 0
    for o in objs:
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
        print('MESH', o.name, len(o.data.loop_triangles))
    print('GLB', path, len(objs), 'objects', tris, 'triangles')


def paint(objs, accent):
    for o in objs:
        name = re.sub(r'\.\d+$', '', o.name)
        if '__' in name:
            o.hide_render = True
            continue
        piece, key = name.split('-')
        if key == 'accent':
            kind = ACCENT.get(piece, {}).get('mat', 'Glass')
            hex_colour = accent
        else:
            kind = MESH_MATERIAL.get(key, 'SmoothPlastic')
            hex_colour = PALETTE[key]
        o.data.materials.append(ls.material(key, hex_colour, kind))
        spec = ACCENT.get(piece) if key == 'accent' else None
        if spec and spec.get('light'):
            centre = sum((o.matrix_world @ v.co for v in o.data.vertices), Vector()) / max(1, len(o.data.vertices))
            ls.point_light(centre + Vector((0, 0, 0.1)), accent, 10.0 * spec.get('brightness', 1) * spec['light'] / 8,
                           0.3)


def place_model(build, accent, at=(0, 0, 0), yaw=0.0, open_angle=0.0):
    kit = build()
    objs = finish(kit, FRAME_MARKERS)
    hinge = ls.R2B @ HINGE
    lid_turn = (Matrix.Translation(hinge) @ Matrix.Rotation(open_angle, 4, 'X') @ Matrix.Translation(-hinge))
    world = Matrix.Translation(Vector(at)) @ Matrix.Rotation(yaw, 4, 'Z')
    for o in objs:
        if o.name.startswith('lid'):
            o.matrix_world = world @ lid_turn
        else:
            o.matrix_world = world
    bpy.context.view_layer.update()
    paint(objs, accent)
    return objs


SAMPLES = 24 if FAST else 128


def render_views():
    lid = SHAPES['lid']
    shots = [
        ('hq_pouch.png', build_pouch, ls.RARITY['unique'], 0.0, 0.9),
        ('hq_chest_ajar.png', build_chest, ls.RARITY['unique'], lid['ajar'], 0.75),
        ('hq_chest_open.png', build_chest, ls.RARITY['heroic'], lid['open'], 0.75),
    ]
    for name, build, accent, open_angle, target_z in shots:
        if ONLY and name[3:-4] not in ONLY:
            continue
        ls.reset()
        ls.light_rig()
        ls.ground()
        place_model(build, accent, open_angle=open_angle)
        ls.camera((0, 0, target_z), 5.5, 32, 24, lens=55)
        ls.render(os.path.join(OUT, name), 1100, 850, SAMPLES)
    if ONLY and 'overview' not in ONLY:
        return
    ls.reset()
    ls.light_rig()
    ls.ground()
    row = [(build_pouch, 'common', 0.0, 0.0), (build_pouch, 'unique', 0.55, 0.0),
           (build_chest, 'unique', 0.55, lid['ajar']), (build_chest, 'heroic', 0.75, lid['open'])]
    for i, (build, rarity, glow, open_angle) in enumerate(row):
        x = (i - 1.5) * 3.6
        place_model(build, ls.RARITY[rarity], at=(x, 0, 0), yaw=math.radians(-20 + 14 * i), open_angle=open_angle)
        if glow > 0:
            ls.halo((x, 0), (3.4 + glow * 1.6) / 2, ls.RARITY[rarity], 0.15 + glow * 0.45)
    ls.camera((-0.6, 0, 0.6), 18, 12, 34, lens=42)
    ls.render(os.path.join(OUT, 'hq_overview.png'), 1400, 800, SAMPLES)


export(build_pouch())
export(build_chest(), [('__hinge', tuple(HINGE), 0.1)])
if RENDER:
    render_views()
print('done')
