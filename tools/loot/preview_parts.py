"""Renders the Part version of the loot pouch and chest (Logic/LootShapes, what the game builds until the Blender models
are imported) in Blender, to check shapes and proportions without Studio.

    lune run tools/loot/dump_shapes.luau > /tmp/loot_shapes.json
    python tools/loot/preview_parts.py /tmp/loot_shapes.json <out_dir> [--fast]

(bpy from pip, or `blender -b --python tools/loot/preview_parts.py -- <json> <out_dir>`.) Writes parts_pouch.png,
parts_chest_ajar.png, parts_chest_open.png and parts_overview.png (the game's camera distance, with the halos).
"""

import json
import math
import os
import sys

import bpy  # noqa: I001 (first: the pip module registers bmesh and mathutils)
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lootscene as ls  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
FAST = '--fast' in argv
ONLY = None
if '--only' in argv:
    i = argv.index('--only')
    ONLY = set(argv[i + 1].split(','))
    del argv[i:i + 2]
argv = [a for a in argv if a != '--fast']
SHAPES = json.load(open(argv[0], encoding='utf-8'))
OUT = argv[1]
os.makedirs(OUT, exist_ok=True)
PALETTE = SHAPES['palette']


def local_mesh(shape, size):
    """The primitive's mesh in its own frame (Roblox axes: X right, Y up, Z back)."""
    sx, sy, sz = size
    bm = bmesh.new()
    smooth = False
    if shape == 'block':
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1)))
    elif shape == 'wedge':
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        v = [bm.verts.new(p) for p in (
            (-hx, -hy, -hz), (hx, -hy, -hz),  # front bottom edge
            (-hx, -hy, hz), (hx, -hy, hz),  # back bottom edge
            (-hx, hy, hz), (hx, hy, hz),  # back top edge
        )]
        for face in ((0, 1, 3, 2), (2, 3, 5, 4), (0, 4, 5, 1), (0, 2, 4), (1, 5, 3)):
            bm.faces.new([v[i] for i in face])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    elif shape in ('blob', 'ball'):
        d = (sx, sy, sz) if shape == 'blob' else (sx, sx, sx)
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.5,
                                  matrix=Matrix.Diagonal((*d, 1)))
        smooth = True
    elif shape == 'cyl':
        # along X, Roblox's way: length sx, diameter min(sy, sz)
        d = min(sy, sz)
        turn = Matrix.Rotation(math.radians(90), 4, 'Y')
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.5, radius2=0.5, depth=1.0,
                              matrix=Matrix.Diagonal((d, d, 1, 1)))
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((1, 1, sx, 1)), verts=bm.verts)
        bmesh.ops.transform(bm, matrix=turn, verts=bm.verts)
        smooth = True
    mesh = bpy.data.meshes.new(shape)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for poly in mesh.polygons:
            # smooth sides, flat caps
            poly.use_smooth = shape != 'cyl' or abs(poly.normal.x) < 0.5
    return mesh


def place(prims, accent, at=(0.0, 0.0, 0.0), yaw=0.0, low=False):
    """Builds `prims` with `accent` as the rarity colour, the drop's ground point at `at` (Blender), turned `yaw`."""
    base = Matrix.Translation(Vector(at)) @ Matrix.Rotation(yaw, 4, 'Z') @ ls.R2B
    for p in prims:
        if low and p.get('detail'):
            continue
        right, up = Vector(p['right']), Vector(p['up'])
        back = right.cross(up)
        rot = Matrix((right, up, back)).transposed().to_4x4()
        mesh = local_mesh(p['shape'], p['size'])
        obj = bpy.data.objects.new(p['name'], mesh)
        obj.matrix_world = base @ Matrix.Translation(Vector(p['pos'])) @ rot
        bpy.context.scene.collection.objects.link(obj)
        hex_colour = accent if p['color'] == 'accent' else PALETTE[p['color']]
        alpha = 1.0 - (p.get('transparency') or 0.0)
        mesh.materials.append(ls.material(p['color'], hex_colour, p['mat'], alpha))
        if p.get('light'):
            power = 10.0 * (p.get('brightness') or 1.0) * p['light'] / 8
            ls.point_light(obj.matrix_world.translation + Vector((0, 0, 0.12)), accent, power, 0.3)


SAMPLES = 24 if FAST else 96


def close_up(name, prims, accent, target_z, distance):
    if ONLY and name.split('.')[0].replace('parts_', '') not in ONLY:
        return
    ls.reset()
    ls.light_rig()
    ls.ground()
    place(prims, accent)
    ls.camera((0, 0, target_z), distance, 32, 24, lens=55)
    ls.render(os.path.join(OUT, name), 1100, 850, SAMPLES)


close_up('parts_pouch.png', SHAPES['pouch'], ls.RARITY['unique'], 0.85, 5.5)
close_up('parts_chest_ajar.png', SHAPES['chest']['ajar'], ls.RARITY['unique'], 0.75, 5.5)
close_up('parts_chest_open.png', SHAPES['chest']['open'], ls.RARITY['heroic'], 0.75, 5.5)

# the game's view: about 16 studs away, looking down
if ONLY and 'overview' not in ONLY:
    sys.exit(0)
ls.reset()
ls.light_rig()
ls.ground()
row = [
    (SHAPES['pouch'], 'common', 0.0),
    (SHAPES['pouch'], 'unique', 0.55),
    (SHAPES['chest']['ajar'], 'unique', 0.55),
    (SHAPES['chest']['open'], 'heroic', 0.75),
]
for i, (prims, rarity, glow) in enumerate(row):
    x = (i - 1.5) * 3.6
    place(prims, ls.RARITY[rarity], at=(x, 0, 0), yaw=math.radians(-20 + 14 * i))
    if glow > 0:
        ls.halo((x, 0), (3.4 + glow * 1.6) / 2, ls.RARITY[rarity], 0.15 + glow * 0.45)
ls.camera((-0.6, 0, 0.6), 18, 12, 34, lens=42)
ls.render(os.path.join(OUT, 'parts_overview.png'), 1400, 800, SAMPLES)
print('done')
