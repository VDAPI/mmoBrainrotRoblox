"""Studio view of the kit: python pokaz.py glb_dir out.jpg WxH samples name[:palette[:x,y[:rot[:sx,sy,sz]]]] ... [--cam ex,ey,ez:lx,ly,lz:fov]
Rocks stand on a dark floor in cool light with one warm lamp; a 5.6-stud figure gives the scale."""
import json, math, os, sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PAL = json.load(open(os.path.join(HERE, 'palety.json')))['palety']


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


def mat(name, h, rough=0.95):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*lin(h), 1); b.inputs['Roughness'].default_value = rough
    return m


args = sys.argv[1:]
cam = ((0, -95, 24), (0, 0, 11), 50)
if '--cam' in args:
    i = args.index('--cam'); q = args[i + 1].split(':'); del args[i:i + 2]
    cam = (tuple(map(float, q[0].split(','))), tuple(map(float, q[1].split(','))), float(q[2]))
src, out, size, smp, *items = args
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.samples = int(smp); S.cycles.use_denoising = True; S.cycles.max_bounces = 3
S.render.resolution_x, S.render.resolution_y = map(int, size.split('x'))
S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 93
S.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (*lin('#5A6B86'), 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.7
bpy.ops.mesh.primitive_plane_add(size=900); bpy.context.object.data.materials.append(mat('floor', '#3A4048'))


def sun(rot, col, e):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.color = lin(col); l.angle = 0.15
    o = bpy.data.objects.new('s', l); o.rotation_euler = [math.radians(v) for v in rot]; S.collection.objects.link(o)


sun((42, 12, -38), '#FFE2C0', 3.0); sun((70, 0, 120), '#7FA0D8', 0.8)
for it in items:
    q = it.split(':'); n = q[0]; pal = q[1] if len(q) > 1 and q[1] else 'skala'
    x, y = map(float, q[2].split(',')) if len(q) > 2 and q[2] else (0, 0)
    rot = float(q[3]) if len(q) > 3 and q[3] else 0
    s = list(map(float, q[4].split(','))) if len(q) > 4 else [1, 1, 1]
    if n == 'fig':
        for sz, z, c in (((1.9, .9, 2.1), 1.05, '#3A3F4A'), ((2.6, 1.1, 2.1), 3.1, '#8A3F35'), ((1.2, 1.2, 1.3), 4.8, '#C9A083')):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z)); o = bpy.context.object; o.scale = sz
            o.data.materials.append(mat('f' + c, c))
        continue
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(src, f'cave_rock_{n}.glb'))
    z = 21 if n.startswith('hang') else 0
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Diagonal((*s, 1))
    for o in set(bpy.data.objects) - old:
        if o.type == 'MESH':
            part = o.name.split('__')[0].split('_')[-1]
            o.data.materials.clear(); o.data.materials.append(mat(f'{pal}_{part}', PAL[pal][part]['kolor']))
            o.matrix_world = M @ o.matrix_world
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(c); S.camera = c
c.location = cam[0]; c.rotation_euler = (Vector(cam[1]) - Vector(cam[0])).to_track_quat('-Z', 'Y').to_euler()
c.data.angle = math.radians(cam[2]); c.data.clip_end = 3000
S.render.filepath = out
bpy.ops.render.render(write_still=True)
