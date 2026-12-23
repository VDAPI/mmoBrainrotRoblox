"""A place of a map from the game's own data (tools/maps/placeview.luau) with the Blender models, drawn in bpy (Cycles):
  python3 tools/maps/placeview.py place.json <glb dirs, comma separated> out.jpg --eye x y z --look x y z
      [--fov 60] [--size 1400x790] [--samples 24]
Map studs (x, y up, z).
"""
import json, math, os, sys
import bpy
from mathutils import Matrix, Vector

A = sys.argv[1:]


def opt(name, n, default):
    if name not in A:
        return default
    i = A.index(name)
    return [float(v) for v in A[i + 1:i + 1 + n]] if n > 1 else A[i + 1]


data = json.load(open(A[0]))
W, H = (int(v) for v in opt('--size', 1, '1400x790').split('x'))
G = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # game (x, y up, z) -> Blender
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v) + (1,)


MATS = {}


def mat(hexc, neon=False):
    key = (hexc, neon)
    if key not in MATS:
        m = bpy.data.materials.new(str(key))
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = lin(hexc)
        b.inputs['Roughness'].default_value = 0.85
        if neon:
            b.inputs['Emission Color'].default_value = lin(hexc)
            b.inputs['Emission Strength'].default_value = 1.6
        MATS[key] = m
    return MATS[key]


# the Peaks' terrain colours (Data/Maps frostpeak), the usual ones for the rest
GROUND = {'Snow': '#DCE5F0', 'Glacier': '#A9CFE4', 'Ice': '#9CC8E0', 'Rock': '#5C6470', 'Slate': '#565E6B', 'Basalt': '#3C4048',
          'Salt': '#B9C0C8', 'Cobblestone': '#6E7682', 'Ground': '#6B6258', 'Pavement': '#7C828A', 'Limestone': '#A9ACB0'}
ny, nx = len(data['heights']), len(data['heights'][0])
st, x1, z1 = data['step'], data['x1'], data['z1']
verts = [(x1 + i * st, -(z1 + j * st), data['heights'][j][i]) for j in range(ny) for i in range(nx)]
faces = [(j * nx + i, (j + 1) * nx + i, (j + 1) * nx + i + 1, j * nx + i + 1) for j in range(ny - 1) for i in range(nx - 1)]
me = bpy.data.meshes.new('ground')
me.from_pydata(verts, [], faces)
names = sorted({m for r in data['materials'] for m in r})
for n in names:
    me.materials.append(mat(GROUND.get(n, '#8A8F96')))
me.polygons.foreach_set('material_index', [names.index(data['materials'][f[0] // nx][f[0] % nx]) for f in faces])
me.polygons.foreach_set('use_smooth', [True] * len(faces))
sc.collection.objects.link(bpy.data.objects.new('ground', me))


def shape(kind):
    if kind in ('box', 'wedge', 'corner'):
        v = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        if kind != 'box':
            v = [(-.5, -.5, -.5), (.5, -.5, -.5), (-.5, -.5, .5), (.5, -.5, .5), (-.5, .5, .5), (.5, .5, .5)]
            f = [(0, 1, 3, 2), (2, 3, 5, 4), (0, 4, 5, 1), (0, 2, 4), (1, 5, 3)]
        return v, f
    n = 12
    if kind == 'cyl':
        v = [(s, .5 * math.cos(2 * math.pi * k / n), .5 * math.sin(2 * math.pi * k / n)) for s in (-.5, .5) for k in range(n)]
        return v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    v = [(.5 * math.sin(math.pi * j / 6) * math.cos(2 * math.pi * k / n), .5 * math.cos(math.pi * j / 6), .5 * math.sin(math.pi * j / 6) * math.sin(2 * math.pi * k / n))
         for j in range(7) for k in range(n)]
    return v, [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(6) for k in range(n)]


by = {}
for p in data['pieces']:
    by.setdefault((p['c'], p['m'] == 'Neon'), []).append(p)
for key, ps in by.items():
    V, F = [], []
    for p in ps:
        v, f = shape(p['s'])
        r, s, o = p['r'], p['size'], p['p']
        base = len(V)
        for a in v:
            q = [a[i] * s[i] for i in range(3)]
            w = [o[i] + r[i * 3] * q[0] + r[i * 3 + 1] * q[1] + r[i * 3 + 2] * q[2] for i in range(3)]
            V.append((w[0], -w[2], w[1]))
        F += [tuple(base + i for i in g) for g in f]
    me = bpy.data.meshes.new('pieces')
    me.from_pydata(V, [], F)
    me.materials.append(mat(*key))
    sc.collection.objects.link(bpy.data.objects.new('pieces', me))

ART = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Blender art -> the model's frame
for m in data['models']:
    path = next((os.path.join(d, m['model'] + '.glb') for d in A[1].split(',') if os.path.isfile(os.path.join(d, m['model'] + '.glb'))), None)
    if not path or not (x1 - 200 < m['x'] < x1 + nx * st + 200 and z1 - 200 < m['z'] < z1 + ny * st + 200):
        continue
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    M = G @ Matrix.Translation((m['x'], m['y'], m['z'])) @ Matrix.Rotation(math.radians(m['rot']), 4, 'Y') @ Matrix.Scale(m['scale'], 4) @ ART
    new = [o for o in bpy.data.objects if o not in old]
    keep = {o: o.matrix_world.copy() for o in new}
    for o in new:
        o.parent = None
        o.matrix_world = M @ keep[o]
        if o.type != 'MESH':
            continue
        if '__ref' in o.name:
            o.hide_render = True
        elif '__Neon' in o.name and o.data.materials and o.data.materials[0].use_nodes:
            b = o.data.materials[0].node_tree.nodes.get('Principled BSDF')
            if b:
                b.inputs['Emission Color'].default_value = b.inputs['Base Color'].default_value
                b.inputs['Emission Strength'].default_value = 1.6
    print('MODEL', m['id'], path)

for l in data.get('lights', []):
    pl = bpy.data.lights.new('l', 'POINT')
    pl.color, pl.energy, pl.shadow_soft_size = lin(l['color'])[:3], l['range'] ** 2 * l['brightness'] * 12, 2
    o = bpy.data.objects.new('l', pl)
    o.location = (l['p'][0], -l['p'][2], l['p'][1])
    sc.collection.objects.link(o)

sun = bpy.data.lights.new('sun', 'SUN')
sun.energy, sun.angle, sun.color = 3.4, 0.03, (1.0, 0.93, 0.85)
so = bpy.data.objects.new('sun', sun)
so.rotation_euler = Vector((0.75, -0.25, -0.62)).to_track_quat('-Z', 'Y').to_euler()  # from the west
sc.collection.objects.link(so)
w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = lin('#9DB9DA')
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
sc.world = w
cam = bpy.data.cameras.new('c')
cam.angle, cam.clip_end = math.radians(float(opt('--fov', 1, '60'))), 6000
co = bpy.data.objects.new('c', cam)
eye, look = (G @ Vector(opt(k, 3, d)) for k, d in (('--eye', [0, 50, 0]), ('--look', [0, 0, -100])))
co.location = eye
co.rotation_euler = (look - eye).to_track_quat('-Z', 'Y').to_euler()
sc.collection.objects.link(co)
sc.camera = co
sc.render.engine = 'CYCLES'
sc.cycles.samples = int(opt('--samples', 1, '24'))
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 90
sc.render.filepath = os.path.abspath(A[2])
bpy.ops.render.render(write_still=True)
