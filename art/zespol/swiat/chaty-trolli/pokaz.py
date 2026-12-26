"""Pictures of the village as it stands in the game: the GLB at scale 1.45 on the terrain and water of the walk audit's dump.

    mkdir -p /tmp/d; lune run tools/world_audit.luau duskwood only=troll_village deep dump=/tmp/d
    /tmp/bpyenv/bin/python art/zespol/swiat/chaty-trolli/pokaz.py /tmp/d v03.glb <out prefix> [shots 1,2,..] [samples] [WxH] [day]
The red figure is a player, 5 studs tall. Dusk by default (the owner's style C); `day`: flat daylight, to judge shapes."""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1.45
dump, glb, out = sys.argv[1], sys.argv[2], sys.argv[3]
shots = [int(v) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 else [1, 2, 3, 4]
samples = int(sys.argv[5]) if len(sys.argv) > 5 else 24
res = tuple(int(v) for v in sys.argv[6].split('x')) if len(sys.argv) > 6 else (1280, 800)
DAY = 'day' in sys.argv

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
root = bpy.data.objects.new('root', None)
sc.collection.objects.link(root)
for o in list(sc.objects):
    if o.parent is None and o is not root:
        o.parent = root
root.scale = (S, S, S)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def mat(name, hx, rough=1.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = lin(hx)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Alpha'].default_value = alpha
    return m


# flames: pure emission; the glow at the doors softer
for m in bpy.data.materials:
    k = m.name.split('.')[0].replace('ct_', '')
    e = {'plomien': ('#FF7A20', 2.2), 'ogien': ('#FFC060', 3.0), 'zar': ('#FF5A1A', 1.6), 'wnetrze': ('#FF9A48', 1.1), 'grzyb': ('#48DCC4', 1.5)}.get(k)
    if e:
        nt = m.node_tree
        nt.nodes.clear()
        em, o = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial')
        em.inputs['Color'].default_value, em.inputs['Strength'].default_value = lin(e[0]), e[1]
        nt.links.new(em.outputs[0], o.inputs[0])

# the game draws no backs of faces
for m in bpy.data.materials:
    nt = m.node_tree
    o = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None) if nt else None
    if o and o.inputs[0].links:
        src = o.inputs[0].links[0].from_socket
        geo, mix, tr = (nt.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'MixShader', 'BsdfTransparent'))
        nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], o.inputs[0])

d = json.load(open(os.path.join(dump, 'troll_village.json')))
H, W = np.array(d['rows'], float).T, np.array(d['water'], float).T
nx, ny = H.shape


def ground():
    far, st = 420, 2
    xs, ys = [-far] + list(range(0, nx, st)) + [nx - 1 + far], [-far] + list(range(0, ny, st)) + [ny - 1 + far]
    g = lambda i, k: H[min(max(i, 0), nx - 1), min(max(k, 0), ny - 1)]
    v = [(d['x'] + i, d['y'] + k, g(i, k)) for i in xs for k in ys]
    n = len(ys)
    me = bpy.data.meshes.new('g')
    f = [(a * n + b, (a + 1) * n + b, (a + 1) * n + b + 1, a * n + b + 1) for a in range(len(xs) - 1) for b in range(n - 1)]
    me.from_pydata(v, [], f)
    me.materials.append(mat('grass', '#465636'))
    me.materials.append(mat('mud', '#4B4032'))
    for p in me.polygons:
        z = sum(me.vertices[i].co.z for i in p.vertices) / 4
        p.material_index = 1 if z < 1.9 else 0
        p.use_smooth = True
    sc.collection.objects.link(bpy.data.objects.new('ground', me))
    v, f = [], []
    for i, k in np.argwhere(W > -900):
        n = len(v)
        x, y, z = d['x'] + i - 0.5, d['y'] + k - 0.5, W[i, k]
        v += [(x, y, z), (x + 1, y, z), (x + 1, y + 1, z), (x, y + 1, z)]
        f.append((n, n + 1, n + 2, n + 3))
    me = bpy.data.meshes.new('w')
    me.from_pydata(v, [], f)
    me.materials.append(mat('water', '#1C4A4C', 0.08, 0.86))
    sc.collection.objects.link(bpy.data.objects.new('water', me))


def pines():
    rr = random.Random(5)
    V, F = [], []
    for k in range(150):
        a, r = rr.uniform(0, 6.283), rr.uniform(125, 300)
        x, y = r * math.cos(a), r * math.sin(a)
        if abs(x) < 60 and y < 0:
            continue
        s = rr.uniform(1.8, 3.4)
        z = H[min(max(round(x - d['x']), 0), nx - 1), min(max(round(y - d['y']), 0), ny - 1)] - 1
        for rad, zz, h in ((3.6, 2.0, 5), (2.8, 5.0, 4.6), (1.9, 8.0, 4.4)):
            n = len(V)
            V += [(x + rad * s * math.cos(t * 1.0472 + k), y + rad * s * math.sin(t * 1.0472 + k), z + zz * s) for t in range(6)] + [(x, y, z + (zz + h) * s)]
            F += [(n + t, n + (t + 1) % 6, n + 6) for t in range(6)] + [tuple(n + t for t in range(5, -1, -1))]
    me = bpy.data.meshes.new('p')
    me.from_pydata(V, [], F)
    me.materials.append(mat('pine', '#24402E'))
    sc.collection.objects.link(bpy.data.objects.new('pines', me))


def player(x, y, z):
    red = bpy.data.materials.get('red') or mat('red', '#c22a22', 0.6)
    for w, dep, h, dz in ((2, 1.1, 2, 1), (3.2, 1.1, 2, 3), (1.4, 1.2, 1.2, 4.4)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + dz), scale=(w, dep, h))
        bpy.context.object.data.materials.append(red)


ground()
pines()
sys.argv = ['build', '--out', '/tmp/x']
src = open(os.path.join(HERE, 'build.py')).read().rstrip()
ns = {'__name__': 'art', '__file__': os.path.join(HERE, 'build.py')}
exec(compile(src[:-len('main()')], 'build.py', 'exec'), ns)
ns['build_all']()
if not DAY:
    for p, kind, rng, br in ns['LIGHTS']:
        L = bpy.data.lights.new('l', 'POINT')
        L.energy = br * rng ** 2 * (5.0 if kind != 'cold' else 2.5)
        L.color = {'fire': (1, 0.5, 0.2), 'lamp': (1, 0.6, 0.3), 'cold': (0.4, 1, 0.9)}[kind]
        L.shadow_soft_size = 1.2
        o = bpy.data.objects.new('l', L)
        o.location = p * S
        sc.collection.objects.link(o)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy, sun.data.color, sun.data.angle = (3.2, (1, 0.9, 0.75), 0.03) if DAY else (2.3, (1.0, 0.68, 0.46), 0.03)
sun.rotation_euler = (math.radians(50), 0, math.radians(-40)) if DAY else (math.radians(62), 0, math.radians(-48))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.42, 0.55, 0.78, 1) if DAY else (0.20, 0.27, 0.46, 1)
bg.inputs[1].default_value = 0.8 if DAY else 0.75
sc.render.engine = 'CYCLES'
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.cycles.transparent_max_bounces = 16
sc.render.threads_mode = 'FIXED'
sc.render.threads = 2
sc.render.resolution_x, sc.render.resolution_y = res
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.35 if DAY else 0.55
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.clip_end = 5000
sc.collection.objects.link(cam)
sc.camera = cam


def at(x, y):
    """the walked floor at a point of the art, world studs"""
    i, k = round(x * S - d['x']), round(y * S - d['y'])
    f = d['walked'][k][i] if 0 <= k < ny and 0 <= i < nx else None
    return f[0] if f else H[i, k]


# art studs: (the player | None, camera (x, y, height over the ground), looked at (x, y, z), lens)
SHOTS = {
    1: ((1.0, -61.0), (1.6, -72.5, 9.0), (-1.0, -20.0, 10.0), 22),     # the way in
    2: ((-2.0, -36.0), (-1.2, -46.0, 8.0), (-3.0, 0.0, 11.0), 20),     # the plaza
    3: ((-29.0, -44.0), (-19.5, -39.5, 7.5), (-46.0, -51.5, 5.0), 22),  # the Elite's place
    4: (None, (-34.0, -92.0, 74.0), (-1.0, -9.0, 2.0), 24),            # from above
    5: ((9.0, -14.0), (13.5, -24.5, 8.0), (-14.0, 6.0, 12.0), 20),     # the island: totem, cauldron, hat tower
    6: ((-14.0, -4.0), (-23.0, -9.0, 9.0), (26.0, 6.0, 10.0), 20),     # east: tree, shell
    7: ((12.0, -36.0), (3.0, -30.0, 8.0), (38.0, -33.0, 4.0), 24),     # the sunken hut
    8: ((-20.0, -32.0), (-10.0, -36.0, 8.0), (-44.0, -16.0, 10.0), 24),  # the scrap shack
    12: ((22.6, -43.0), (13.5, -47.5, 8.0), (40.0, -33.0, 5.0), 26),  # the sunken hut from its walk
    15: (None, (28.0, -60.0, 6.0), (17.4, -51.8, 0.8), 30),            # the dugout from the water
    14: (None, (12.5, -63.5, 7.0), (17.4, -51.8, 0.8), 30),             # the dugout
    13: ((2.0, -69.0), (9.0, -76.0, 4.0), (0.0, -62.0, 0.5), 28),          # the first planks at the shore
    9: ((-14.0, 10.0), (-11.0, 1.0, 9.0), (-34.0, 28.0, 10.0), 22),     # north-west: the tent
    16: ((-37.0, -47.5), (-32.0, -44.0, 6.5), (-48.5, -53.0, 7.5), 24),  # the chief's seat, near
    17: ((0.0, 15.0), (9.0, -1.0, 15.0), (0.0, 24.0, 17.0), 32),         # the hall's front: tusks, the skull on its beams
    19: (None, (-11.0, 4.0, 19.0), (0.0, 20.0, 20.0), 34),             # the hall's skull from the side
    18: (None, (-24.0, -36.0, 26.0), (-34.0, -49.0, 0.0), 20),         # the Elite's ring from above
    10: (None, (0.0, -8.0, 150.0), (0.0, -7.99, 0.0), 30),             # the plan
    11: (None, (62.0, 60.0, 50.0), (2.0, 4.0, 4.0), 26),               # from behind
}
for n in shots:
    who, eye, to, lens = SHOTS[n]
    for o in [o for o in sc.objects if o.name.startswith('Cube')]:
        bpy.data.objects.remove(o)
    if who:
        player(who[0] * S, who[1] * S, at(*who))
    cam.location = (eye[0] * S, eye[1] * S, eye[2] * S + (at(eye[0], eye[1]) if who and abs(eye[1]) < 68 else 0))
    cam.rotation_euler = (Vector((to[0] * S, to[1] * S, to[2] * S)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    sc.render.filepath = os.path.abspath('%s_%d.png' % (out, n))
    bpy.ops.render.render(write_still=True)
    print('ok', n, flush=True)
