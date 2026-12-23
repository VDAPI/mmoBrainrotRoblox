"""Old and new model from the same camera, the old picture left, the new one right (Cycles, flat colours and no
backfaces like in the game). Metres = studs.

python3 porownaj.py <out.png> <old.glb> <new.glb> --cam x,y,z --at x,y,z [--copies n,step] [--lens 35] [--size 640x720]
  [--sun elevation,azimuth]"""
import math
import os
import sys

import bpy
from mathutils import Vector

A = sys.argv[1:]


def arg(n, d=None):
    return A[A.index(n) + 1] if n in A else d


def vec(s):
    return Vector([float(v) for v in s.split(',')])


out, old, new = A[:3]
one = arg('--one')
if not one:  # each picture in its own process, then side by side
    import subprocess
    from PIL import Image
    shots = []
    for which in ('old', 'new'):
        shots.append('%s.%s.png' % (out, which))
        subprocess.run([sys.executable, __file__, shots[-1]] + A[1:] + ['--one', which], check=True,
                       stdout=subprocess.DEVNULL)
    a, b = (Image.open(p).convert('RGB') for p in shots)
    pic = Image.new('RGB', (a.width + b.width + 6, a.height), (255, 255, 255))
    pic.paste(a, (0, 0))
    pic.paste(b, (a.width + 6, 0))
    pic.save(out)
    for p in shots:
        os.remove(p)
    sys.exit()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for path in (old if one == 'old' else new,):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    fresh = [o for o in bpy.data.objects if o not in before]
    copies = [float(v) for v in arg('--copies', '1,0').split(',')]
    for o in fresh:
        if '__ref' in o.name:
            bpy.data.objects.remove(o)
            continue
        if o.type != 'MESH':
            continue
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        for m in o.data.materials:
            m.use_backface_culling = True
            if o.name.startswith('posag_'):  # the game's paint (Data/Town/Models/city_arena_01 statueColors)
                b = m.node_tree.nodes['Principled BSDF']
                for link in list(b.inputs['Base Color'].links) + list(b.inputs['Metallic'].links):
                    m.node_tree.links.remove(link)
                b.inputs['Base Color'].default_value = (0.58, 0.36, 0.07, 1) if 'zloto' in o.name else (0.078, 0.06, 0.037, 1)
                b.inputs['Metallic'].default_value = 0.0
                b.inputs['Roughness'].default_value = 0.5
            if '__Neon' in o.name:
                b = m.node_tree.nodes['Principled BSDF']
                b.inputs['Emission Color'].default_value = b.inputs['Base Color'].default_value
                b.inputs['Emission Strength'].default_value = 1.2
        for k in range(1, int(copies[0])):
            c = o.copy()
            c.location.y += k * copies[1]
            sc.collection.objects.link(c)
if arg('--floor', '1') == '1':
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.02))
    g = bpy.data.materials.new('g')
    g.use_nodes = True
    g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.09, 0.1, 0.06, 1)
    g.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
    bpy.context.object.data.materials.append(g)
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.65, 0.8, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.7
el, az = (math.radians(v) for v in vec(arg('--sun', '42,215') + ',0')[:2])
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 3.2
sun.data.color = (1, 0.93, 0.82)
d = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)))
sun.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
sc.collection.objects.link(sun)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
cam.data.lens = float(arg('--lens', '35'))
cam.data.clip_end = 2000
cam.location = vec(arg('--cam'))
cam.rotation_euler = (vec(arg('--at')) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = 'CYCLES'
sc.cycles.samples = int(arg('--samples', '32'))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 2
sc.render.threads_mode = 'FIXED'
sc.render.threads = 2
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in arg('--size', '640x720').split('x'))
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
