"""R26 v5 pictures: one GLB by day or in the evening with a 5-stud man. Neon is drawn as the game draws it: one flat colour,
no shading, a little bloom. No backfaces.

python3 render_v5.py <out.png> <a.glb> --cam x,y,z --at x,y,z --man x,y,z [--time day|dusk] [--lens 35] [--size 900x560]
    [--ground z | --water z --banks x0,z0,x1,z1] [--house glb,x,y] [--samples 24]"""
import math
import os
import sys

import bpy
from mathutils import Vector

A = [w for a in sys.argv[1:] for w in (a.split('=', 1) if a.startswith('--') else [a])]     # --cam=-3,1,2 too
arg = lambda n, d=None: A[A.index(n) + 1] if n in A else d
vec = lambda s: Vector([float(v) for v in s.split(',')])
out, glb = A[:2]
DAY = arg('--time', 'dusk') == 'day'
EXPO = 0.3 if DAY else 0.75
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def flat(h, rough=0.9):
    m = bpy.data.materials.new(h)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(h), 1)
    b.inputs['Roughness'].default_value = rough
    return m


def load(path, at=(0, 0, 0)):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    for o in [o for o in bpy.data.objects if o not in old]:
        if o.type != 'MESH' or '__ref' in o.name or 'smuga' in o.name:
            if '__ref' in o.name or 'smuga' in o.name:
                bpy.data.objects.remove(o)
            continue
        if o.parent is None:
            o.location += Vector(at)
        for m in o.data.materials:
            nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
            b.inputs['Metallic'].default_value = 0.0
            if '__Neon' in o.name:
                c = b.inputs['Base Color'].default_value
                b.inputs['Emission Color'].default_value = c
                b.inputs['Emission Strength'].default_value = 1 / 2 ** EXPO
                b.inputs['Base Color'].default_value = (0, 0, 0, 1)
                b.inputs['Specular IOR Level'].default_value = 0
            geo, mix, tr = (nt.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'MixShader', 'BsdfTransparent'))
            nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
            nt.links.new(b.outputs[0], mix.inputs[1])
            nt.links.new(tr.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])


def box(c, s, m, rz=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, scale=s, rotation=(0, 0, rz))
    bpy.context.object.data.materials.append(m)


load(glb)
if arg('--house'):
    for h in arg('--house').split(';'):
        p, x, y = h.split(',')
        load(p, (float(x), float(y), 0))
if arg('--water'):
    x0, z0, x1, z1 = (float(v) for v in arg('--banks').split(','))
    box((0, 0, float(arg('--water')) - 1), (3000, 3000, 2), flat('#17585F', 0.2))
    box((x0 - 300, 0, z0 / 2 - 5.05), (600, 1500, z0 + 10), flat('#6E6B66'))
    box((x1 + 25, 0, z1 / 2 - 5.05), (50, 60, z1 + 10), flat('#4E545B'))
    for k in range(22):                                  # far slopes: the skyline the crystals stand against
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=90, radius2=0, depth=60 + 37 * (k * 7 % 5),
                                        location=(-900 + 130 * k, 620 + 60 * (k % 3), 20), rotation=(0, 0, k))
        bpy.context.object.data.materials.append(flat('#3A465E'))
else:
    box((0, 0, float(arg('--ground', '-0.02')) - 1), (600, 600, 2), flat('#4C6A3C'))
for man in arg('--man').split(';'):                     # 5 studs tall
    p = vec(man)
    skin, coat, dark = flat('#C08F6C'), flat('#4B5A44'), flat('#2E2A28')
    for sx in (-1, 1):
        box(p + Vector((0.45 * sx, 0, 1)), (0.86, 0.9, 2), dark)
        box(p + Vector((1.35 * sx, 0, 3)), (0.8, 0.9, 2), coat)
    box(p + Vector((0, 0, 3)), (1.86, 0.95, 2), coat)
    box(p + Vector((0, 0, 4.5)), (1.1, 1.1, 1), skin)
    box(p + Vector((0, 0, 4.92)), (1.2, 1.2, 0.35), dark)
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
nt = w.node_tree
tc, sep, ramp = (nt.nodes.new('ShaderNode' + n) for n in ('TexCoord', 'SeparateXYZ', 'ValToRGB'))
nt.links.new(tc.outputs['Generated'], sep.inputs[0])
nt.links.new(sep.outputs['Z'], ramp.inputs[0])
nt.links.new(ramp.outputs[0], nt.nodes['Background'].inputs[0])
e = ramp.color_ramp.elements
e[0].color, e[1].color = ((0.42, 0.52, 0.66, 1), (0.16, 0.3, 0.56, 1)) if DAY else ((0.13, 0.17, 0.28, 1), (0.03, 0.05, 0.12, 1))
e[1].position = 0.6
nt.nodes['Background'].inputs[1].default_value = 0.8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy, sun.data.color, sun.data.angle = (2.6, (1, 0.93, 0.82), 0.02) if DAY else (0.75, (1, 0.7, 0.48), 0.08)
el, az = (math.radians(v) for v in ((48, 215) if DAY else (20, 215)))
sun.rotation_euler = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el))).to_track_quat('Z', 'Y').to_euler()
sc.collection.objects.link(sun)
if arg('--lamps') and not DAY:
    for l in arg('--lamps').split(';'):                  # x,y,z,hex
        *q, h = l.split(',')
        L = bpy.data.objects.new('l', bpy.data.lights.new('l', 'POINT'))
        L.data.energy, L.data.color, L.data.shadow_soft_size = 260, lin(h), 0.4
        L.location = [float(v) for v in q]
        sc.collection.objects.link(L)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
cam.data.lens, cam.data.clip_end = float(arg('--lens', '35')), 4000
cam.location = vec(arg('--cam'))
cam.rotation_euler = (vec(arg('--at')) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = 'CYCLES'
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = int(arg('--samples', '24')), True, 3, 16
sc.view_settings.view_transform, sc.view_settings.exposure = 'Standard', EXPO
sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in arg('--size', '900x560').split('x'))
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = os.path.abspath(out)
bpy.ops.render.render(write_still=True)
if not DAY:
    from PIL import Image, ImageChops, ImageFilter
    im = Image.open(out).convert('RGB')
    lum = im.convert('L').point(lambda v: 255 if v > 150 else 0)
    glow = Image.composite(im, Image.new('RGB', im.size), lum).filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.35))
    ImageChops.screen(im, glow).save(out)
