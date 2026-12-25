"""Day renders with the game's colours (Data/KitColors), no backfaces as in Roblox.

python3 render.py <out.jpg> <view,view> <glb> [glb ...]    one row per GLB, one column per view
views: tl / tp back from the left / right, l / p sides, t back, f front, ftl / ftp front three-quarter"""
import math
import os
import re
import sys

import bpy
from mathutils import Vector
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = open(os.path.join(HERE, '..', '..', '..', '..', 'src', 'shared', 'Data', 'KitColors.luau')).read()
VIEWS = {'tl': (-0.75, 1), 'tp': (0.75, 1), 'l': (-1, 0.12), 'p': (1, 0.12), 't': (0.1, 1), 'f': (0, -1),
         'ftl': (-0.8, -1), 'ftp': (0.8, -1)}
out, views, files = sys.argv[1], sys.argv[2].split(','), sys.argv[3:]
W, H = 640, 640
sheet = Image.new('RGB', (W * len(views), H * len(files)))


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]


for row, path in enumerate(files):
    name = re.search(r'city_\w+?_lt_01', path).group()
    block = re.search(r'\t%s = table.freeze\(\{(.*?)\n\t\}\)' % name, KIT, re.S).group(1)
    colours = dict(re.findall(r'(\w+) = "(#\w+)"', block))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    sc = bpy.context.scene
    pts = []
    for o in list(bpy.data.objects):
        if '__ref' in o.name:
            bpy.data.objects.remove(o)
            continue
        pts += [v.co for v in o.data.vertices]
        m = o.data.materials[0]
        b = m.node_tree.nodes['Principled BSDF']
        nt = m.node_tree  # Cycles has no backface culling: a transparent back side, to see holes as Roblox shows them
        mix, clear, geo = (nt.nodes.new('ShaderNode' + k) for k in ('MixShader', 'BsdfTransparent', 'NewGeometry'))
        nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
        nt.links.new(b.outputs[0], mix.inputs[1])
        nt.links.new(clear.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
        b.inputs['Base Color'].default_value = (*lin(colours[o.name.split('__')[0]]), 1)
        if 'Neon' in o.name:  # daytime: World/CityLights paints the panes dark blue
            b.inputs['Base Color'].default_value = (*lin('#22385C'), 1)
            b.inputs['Emission Strength'].default_value = 0
            b.inputs['Roughness'].default_value = 0.3
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.02))
    g = bpy.data.materials.new('g')
    g.use_nodes = True
    g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.12, 0.16, 0.07, 1)
    bpy.context.object.data.materials.append(g)
    sc.world = w = bpy.data.worlds.new('w')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.7, 0.9, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.75
    sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN'))
    sun.data.energy, sun.data.color = 3.0, (1, 0.94, 0.84)
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    cam.data.lens = 34
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 14, True, 2
    sc.cycles.transparent_max_bounces = 16
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = W, H
    ground = os.environ.get('PARTER')
    for col, v in enumerate(views):
        d = Vector((*VIEWS[v], 0)).normalized()
        side = Vector((-d.y, d.x, 0))
        L = (d * 1.0 + side * 0.8 + Vector((0, 0, 1.1))).normalized()
        sun.rotation_euler = L.to_track_quat('Z', 'Y').to_euler()
        r = max(p.x * d.x + p.y * d.y for p in pts)
        cam.location = d * (r + (9 if ground else 23)) + Vector((0, 0, 5.5 if ground else 8))
        at = Vector((0, 0, 4.0 if ground else 10.5))
        cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler()
        tmp = '/tmp/_db_%d.png' % os.getpid()
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(tmp).convert('RGB'), (col * W, row * H))
        os.remove(tmp)
sheet.save(out, quality=88)
