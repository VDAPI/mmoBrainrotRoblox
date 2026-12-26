"""Pictures of the Burnt Ford in the world's scale, in the pass's own air (Data/WorldWays `air`: grey ash haze, low pale
sun from the south-west): the imported GLB on the terrain the audit writes.

    lune run tools/world_audit.luau ashen only=burnt_ford terrain=<folder> wide=110
    /tmp/bpyenv/bin/python widok_v03.py <folder>/burnt_ford.json <out prefix> [--view way,ford,back,top,deck] [--samples 16] [--glb file]

The haze is a guess at Roblox's Atmosphere (density 0.2): every surface fades to the fog's colour with the distance."""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
A = sys.argv
arg = lambda n, d: A[A.index(n) + 1] if n in A else d
D = json.load(open(A[1]))
OUT = A[2]
S = D['scale']
FOG, K = '#A3A5AA', float(arg('--haze', '0.0016'))
lin = lambda h: [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))] + [1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=arg('--glb', os.path.join(HERE, '..', 'do_importu', 'world_burnt_ford_01.glb')))
sc = bpy.context.scene
for o in list(sc.objects):
    if '__ref' in o.name:
        bpy.data.objects.remove(o)
root = bpy.data.objects.new('root', None)
sc.collection.objects.link(root)
for o in sc.objects:
    if o.parent is None and o is not root:
        o.parent = root
root.scale = (S, S, S)


def mat(name, colour, rough=0.95):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value = lin(colour), rough
    return m


def mesh(name, v, f, mats, idx=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    if idx:
        me.polygons.foreach_set('material_index', idx)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)


R, W = D['rows'], D['water']
ny, nx, st = len(R), len(R[0]), 3
V, F, I = [], [], []
xs, ys = list(range(0, nx, st)), list(range(0, ny, st))
for j in ys:
    for i in xs:
        V.append((D['x'] + i, D['y'] + j, R[j][i]))
for b in range(len(ys) - 1):
    for a in range(len(xs) - 1):
        q = [b * len(xs) + a, b * len(xs) + a + 1, (b + 1) * len(xs) + a + 1, (b + 1) * len(xs) + a]
        z = [V[k][2] for k in q]
        F.append(q)
        I.append(1 if max(z) - min(z) > 3.2 else 2 if max(z) > 14 else 0)
mesh('ground', V, F, [mat('ash', '#7C7773'), mat('rock', '#4B4644'), mat('top', '#6A625A')], I)
wv, wf = [], []
for j in range(0, ny - 2, 2):
    for i in range(0, nx - 2, 2):
        if W[j][i] > -900:
            n = len(wv)
            wv += [(D['x'] + i + a, D['y'] + j + b, W[j][i]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            wf.append((n, n + 1, n + 2, n + 3))
mesh('water', wv, wf, [mat('water', '#3A5E66', 0.15)])
RED = mat('red', '#c22a22', 0.6)
at = lambda x, y: R[min(max(round(y * S - D['y']), 0), ny - 1)][min(max(round(x * S - D['x']), 0), nx - 1)]


def player(x, y, z=None):
    z = at(x, y) if z is None else z * S
    for w, h, dz in ((2, 2, 1), (3.2, 2, 3), (1.4, 1.2, 4.4)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x * S, y * S, z + dz), scale=(w, 1.1, h))
        bpy.context.object.data.materials.append(RED)
    return Vector((x * S, y * S, z))


for m in bpy.data.materials:      # the haze
    if not m.use_nodes:
        continue
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    src = out.inputs[0].links[0].from_socket
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    glow = m.name.startswith(('zar', 'ogien', 'brod_zar', 'brod_ogien'))
    if glow and b:
        b.inputs['Emission Color'].default_value = b.inputs['Base Color'].default_value
        b.inputs['Emission Strength'].default_value = 1.6
    lp, em, mix, ex = (nt.nodes.new(t) for t in ('ShaderNodeLightPath', 'ShaderNodeEmission', 'ShaderNodeMixShader', 'ShaderNodeMath'))
    em.inputs[0].default_value, em.inputs[1].default_value = lin(FOG), 0.85
    ex.operation, ex.inputs[0].default_value = 'POWER', math.exp(-K)
    nt.links.new(lp.outputs['Ray Length'], ex.inputs[1])
    cam_ = nt.nodes.new('ShaderNodeMath')      # only what the camera sees
    cam_.operation = 'MULTIPLY_ADD'
    cam_.inputs[1].default_value, cam_.inputs[2].default_value = 1.0, 0.0
    nt.links.new(ex.outputs[0], cam_.inputs[0])
    nt.links.new(cam_.outputs[0], mix.inputs[0])
    nt.links.new(em.outputs[0], mix.inputs[1])
    nt.links.new(src, mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])

w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
nt = w.node_tree
nt.nodes.clear()
tc, sep, ramp, bg, lp = (nt.nodes.new(t) for t in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeValToRGB', 'ShaderNodeBackground', 'ShaderNodeLightPath'))
nt.links.new(tc.outputs['Generated'], sep.inputs[0])
nt.links.new(sep.outputs['Z'], ramp.inputs[0])
nt.links.new(ramp.outputs[0], bg.inputs[0])
nt.links.new(bg.outputs[0], nt.nodes.new('ShaderNodeOutputWorld').inputs[0])
e = ramp.color_ramp.elements
e[0].color, e[1].color = lin('#D9A67C'), lin('#7F7A80')
e[1].position = 0.7
q = e.new(0.2)
q.color = lin('#B9A294')
bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy, sun.data.color, sun.data.angle = 2.6, lin('#FFDDBC')[:3], 0.02
sun.rotation_euler = Vector((-0.62, 0.70, -0.62)).to_track_quat('-Z', 'Y').to_euler()
sc.collection.objects.link(sun)
for p, watts, col in [((12.3, -19.6, 13.4), 900, '#FFC27A'), ((48.0, -14.4, 13.4), 900, '#FFC27A'), ((10.2, 18.6, 13.4), 900, '#FFC27A'), ((46.2, 16.4, 13.4), 900, '#FFC27A'),
                      ((0, -39.2, 17.5), 900, '#FF7030'), ((3.0, 7.0, 5.6), 260, '#FF6020')]:
    L = bpy.data.objects.new('l', bpy.data.lights.new('l', 'POINT'))
    L.data.energy, L.data.color, L.data.shadow_soft_size = watts, lin(col)[:3], 1.0
    L.location = Vector(p) * S
    sc.collection.objects.link(L)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.clip_end = 5000
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = 'CYCLES'
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = int(arg('--samples', '16')), True, 3
sc.render.threads_mode, sc.render.threads = 'FIXED', 2
sc.render.resolution_x, sc.render.resolution_y = 1200, 675
sc.view_settings.view_transform = 'Standard'


def third(name, px, py, tx, ty, rise=10.0, z=None, fov=70.0, back=15.0, up=7.0):
    """the game's camera behind a player at (px, py) who looks to (tx, ty) (the art's studs)"""
    p = player(px, py, z)
    v = Vector(((tx - px), (ty - py), 0)).normalized()
    eye = p + Vector((0, 0, 5 + up)) - v * back
    shot(name, eye, p + v * 40 + Vector((0, 0, rise)), fov)


def shot(name, eye, to, fov):
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.angle = math.radians(fov)
    cam.location = eye
    cam.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = OUT + name + '.png'
    bpy.ops.render.render(write_still=True)


want = arg('--view', 'way,ford,back,top').split(',')
if 'way' in want:
    third('way', 21.5, -98.0, 21.0, -30.0, 18)
if 'near' in want:
    third('near', 32.0, -62.0, 8.0, 0.0, 16)
if 'ford' in want:
    third('ford', 36.0, -17.0, 14.0, 14.0, 16)
if 'back' in want:
    third('back', 44.0, 84.0, 14.0, 6.0, 18)
if 'side' in want:
    third('side', 58.0, 4.0, 0.0, 0.0, 20)
if 'deck' in want:
    third('deck', 0.0, -22.0, 0.0, 20.0, 8, z=12.45, back=11, up=4)
if 'ramp' in want:
    third('ramp', 0.0, -53.0, 0.0, 0.0, 14, z=8.0)
if 'top' in want:
    player(26.0, 1.0, 1.7)
    shot('top', Vector((98, -66, 92)) * S, Vector((10, 0, 10)) * S, 48)
