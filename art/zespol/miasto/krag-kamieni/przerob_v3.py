"""miasto.krag-kamieni v3 (R31, 2026-12-24): the ring on the flat Rynek. v2 was cut into a slope: its retaining wall is open at the
back and boulders lay on the earth behind it, which made a mound of paving on the square. This takes the earth and its boulders
off and closes the wall outside with courses of stone and a stepped foot. python3 przerob_v3.py v02.glb v03.glb [render.jpg]"""
import math
import random
import sys

import bpy  # first: it brings bmesh
import bmesh
import numpy as np
from mathutils import Vector

SRC, OUT = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
OB = {o.name.split('.')[0]: o for o in bpy.data.objects if o.type == 'MESH'}
bpy.data.objects.remove(OB.pop('ziemia__Ground'), do_unlink=True)

for name in ('skala__Rock', 'skala_ciemna__Basalt'):
    o = OB[name]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    m = o.matrix_world
    # islands by shared position (the GLB splits the vertices at the sharp edges)
    key = {v: tuple(round(c, 3) for c in m @ v.co) for v in bm.verts}
    at = {}
    for v, k in key.items():
        at.setdefault(k, []).append(v)
    seen, drop = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        stack, isl = [v], []
        while stack:
            u = stack.pop()
            if u in seen:
                continue
            seen.add(u)
            isl.append(u)
            stack += at[key[u]] + [e.other_vert(u) for e in u.link_edges]
        if min(key[u][2] for u in isl) > 3.9:
            drop += isl
    bmesh.ops.delete(bm, geom=drop, context='VERTS')
    bm.to_mesh(o.data)
    bm.free()

# the wall's top round the ring, per 6 degrees
top = {}
for name in ('kamien_ciemny__Slate', 'kamien_jasny__Slate', 'kamien__Slate'):
    o = OB[name]
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        r = math.hypot(p.x, p.y)
        if 11.0 < r < 13.6 and p.y > -10.6:
            k = round(math.degrees(math.atan2(p.y, p.x)) / 6)
            top[k] = max(top.get(k, -9), p.z)
print('TOP', {k * 6: round(z, 1) for k, z in sorted(top.items())})
new = {n: bmesh.new() for n in ('kamien__Slate', 'kamien_ciemny__Slate', 'kamien_jasny__Slate')}
rng = random.Random(31)


def block(name, a0, a1, r0, r1, z0, z1, inner=False):
    """A stone between two angles (degrees); its inner face is left open where it stands against the wall."""
    bm = new[name]
    c = [(r0, a0), (r1, a0), (r1, a1), (r0, a1)]
    lo = [bm.verts.new((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z0)) for r, a in c]
    hi = [bm.verts.new((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z1)) for r, a in c]
    bm.faces.new(hi)
    for i, j in ((0, 1), (1, 2), (2, 3)) + (((3, 0),) if inner else ()):
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


keys = sorted(k for k, z in top.items() if z > 1.0 and -46 <= k * 6 <= 226)
a0, a1 = keys[0] * 6 - 3, keys[-1] * 6 + 3
heights = lambda a: top.get(round(a / 6), top[min(top, key=lambda k: abs(k * 6 - a))])
print('ARC', a0, a1)
N = 22
step = (a1 - a0) / N
for row, (z0, z1, r1) in enumerate(((-1.5, 0.55, 14.1), (0.55, 1.75, 13.75), (1.75, 2.95, 13.6))):
    shift = 0.5 if row % 2 else 0.0
    for i in range(N + (1 if shift else 0)):
        b0, b1 = max(a0, a0 + (i - shift) * step), min(a1, a0 + (i + 1 - shift) * step)
        if b1 - b0 < 1:
            continue
        name = rng.choice(('kamien__Slate', 'kamien_ciemny__Slate', 'kamien_ciemny__Slate', 'kamien_jasny__Slate' if row else 'kamien__Slate'))
        block(name, b0 + 0.15, b1 - 0.15, 11.9, r1 + rng.uniform(-0.12, 0.12), z0, z1 - (0.06 if row < 2 else 0))
for i in range(N):  # the last course follows the wall's top, a light coping over it
    b0, b1 = a0 + i * step, a0 + (i + 1) * step
    t = max(3.35, *(heights(b0 + k * step / 4) for k in range(5))) + 0.06
    block('kamien__Slate' if i % 3 else 'kamien_ciemny__Slate', b0 + 0.15, b1 - 0.15, 11.9, 13.5 + rng.uniform(-0.1, 0.1), 2.95, t - 0.4)
    block('kamien_jasny__Slate', b0 + 0.05, b1 - 0.05, 11.7, 13.8 + rng.uniform(-0.08, 0.08), t - 0.4, t, True)

for name, bm in new.items():
    o = OB[name]
    full = bmesh.new()
    full.from_mesh(o.data)
    inv = o.matrix_world.inverted()
    bmesh.ops.transform(bm, matrix=inv, verts=bm.verts)
    tmp = bpy.data.meshes.new('t')
    bm.to_mesh(tmp)
    full.from_mesh(tmp)
    full.to_mesh(o.data)
    full.free()
tris = sum(len(p.vertices) - 2 for o in OB.values() for p in o.data.polygons)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True)
print('GLB', OUT, 'tris', tris, 'meshes', len(OB))

if len(sys.argv) > 3:
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 12
    sc.render.resolution_x, sc.render.resolution_y = 900, 500
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .8, 1)
    sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN'))
    sun.data.energy = 3
    sun.rotation_euler = (-.9, .4, 0)
    sc.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=200)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.image_settings.file_format = 'JPEG'
    for n, eye in enumerate(((18, 30, 9), (-30, 6, 6), (0, 30, 24), (0, -30, 12))):
        cam.location = eye
        cam.rotation_euler = (Vector((0, 2, 4)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = sys.argv[3].replace('.jpg', '_%d.jpg' % (n + 1))
        bpy.ops.render.render(write_still=True)
