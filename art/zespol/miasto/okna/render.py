"""One evening picture of a GLB (Cycles, flat colours, no backfaces like in the game), or a before / after pair.

python3 render.py <out.jpg> <a.glb> [<b.glb>] --cam x,y,z --at x,y,z [--lens 35] [--size 640x540] [--samples 16]
    [--ground z] [--water z,y0] [--only prefix]"""
import math
import os
import subprocess
import sys

A = sys.argv[1:]


def arg(n, d=None):
    return A[A.index(n) + 1] if n in A else d


pos = []
i = 0
while i < len(A):
    if A[i].startswith('--'):
        i += 2
    else:
        pos.append(A[i])
        i += 1
out, glbs = pos[0], pos[1:]
if len(glbs) > 1:
    from PIL import Image
    shots = []
    rest = [a for a in A if a not in pos]
    for k, g in enumerate(glbs):
        shots.append('%s.%d.png' % (out, k))
        subprocess.run([sys.executable, os.path.abspath(__file__), shots[-1], g] + rest, check=True, stdout=subprocess.DEVNULL)
    ims = [Image.open(p).convert('RGB') for p in shots]
    pic = Image.new('RGB', (sum(m.width for m in ims) + 6 * (len(ims) - 1), ims[0].height), (255, 255, 255))
    x = 0
    for m in ims:
        pic.paste(m, (x, 0))
        x += m.width + 6
    pic.save(out, quality=90)
    for p in shots:
        os.remove(p)
    sys.exit()

import bpy
from mathutils import Vector


def vec(s):
    return Vector([float(v) for v in s.split(',')])


def flat(name, c):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Roughness'].default_value = 0.9
    return m


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glbs[0])
for o in list(bpy.data.objects):
    if o.type != 'MESH':
        continue
    if '__ref' in o.name or not o.name.startswith(arg('--only', '')) or 'smuga' in o.name:
        bpy.data.objects.remove(o)
        continue
    for m in o.data.materials:
        m.use_backface_culling = True
        nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
        b.inputs['Metallic'].default_value = 0.0
        if '__Neon' in o.name:
            c = b.inputs['Base Color'].default_value
            b.inputs['Emission Color'].default_value = c
            b.inputs['Emission Strength'].default_value = 1.6
        # Cycles draws both sides: a back face is see-through here
        geo, mix, tr = (nt.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'MixShader', 'BsdfTransparent'))
        nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
        nt.links.new(b.outputs[0], mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
gz = float(arg('--ground', '-0.02'))
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, gz))
g = bpy.context.object
g.data.materials.append(flat('g', (0.075, 0.08, 0.06)))
if arg('--water'):
    wz, y0 = (float(v) for v in arg('--water').split(','))
    g.location.y = y0 + 300
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, wz))
    w = flat('w', (0.02, 0.07, 0.09))
    w.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.25
    bpy.context.object.data.materials.append(w)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y0 + 0.5, (gz + wz) / 2 - 0.05), scale=(600, 1, gz - wz))
    bpy.context.object.data.materials.append(flat('q', (0.12, 0.12, 0.12)))
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes['Background']
tc, sep, ramp = (nt.nodes.new('ShaderNode' + n) for n in ('TexCoord', 'SeparateXYZ', 'ValToRGB'))
nt.links.new(tc.outputs['Generated'], sep.inputs[0])
nt.links.new(sep.outputs['Z'], ramp.inputs[0])
nt.links.new(ramp.outputs[0], bg.inputs[0])
e = ramp.color_ramp.elements
e[0].color, e[1].color = (0.19, 0.24, 0.38, 1), (0.045, 0.07, 0.16, 1)
e[1].position = 0.6
bg.inputs[1].default_value = 1.35
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 1.5
sun.data.color = (1, 0.72, 0.5)
sun.data.angle = 0.1
el, az = (math.radians(float(v)) for v in arg('--sun', '24,215').split(','))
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
sc.cycles.samples = int(arg('--samples', '16'))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3
sc.cycles.transparent_max_bounces = 16
sc.render.threads_mode = 'FIXED'
sc.render.threads = 2
sc.view_settings.view_transform = 'Standard'
sc.view_settings.exposure = float(arg('--expo', '0.5'))
sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in arg('--size', '640x540').split('x'))
sc.render.image_settings.file_format = 'PNG' if out.endswith('.png') else 'JPEG'
sc.render.filepath = os.path.abspath(out)
bpy.ops.render.render(write_still=True)
