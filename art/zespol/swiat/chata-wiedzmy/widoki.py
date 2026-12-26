"""Pictures of the Witch's house in the world's scale, on the game's ground (teren_v03.json), a red player of 5 studs:

    /tmp/bpyenv/bin/python widoki.py [--glb v03.glb] [--out DIR] [--shots wejscie,plac,elita,z_gory] [--dzien] [--samples 24]

Everything here is in studs of the world (the art x 1.4). `--dzien`: the light of tools/swiat/podglad_gracza.py; without it the
dusk of the forest (docs/zespol/styl/WZORZEC.md C) with the model's point lights."""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
argv = sys.argv[1:]


def arg(n, d=None):
    return argv[argv.index(n) + 1] if n in argv else d


K = 1.4
GLB = arg('--glb', os.path.join(HERE, 'v03.glb'))
OUT = arg('--out', HERE)
DAY = '--dzien' in argv
T = json.load(open(os.path.join(HERE, 'teren_v03.json')))
# point lights of the game (tools/kit/world_models.py): x, y, z of the art, colour, watts
LIGHTS = [((-9.5, -13.5, 9.5), (0.45, 1.0, 0.3), 900), ((-9.5, -18.0, 2.6), (1.0, 0.45, 0.15), 260), ((-33.6, -21.4, 3.2), (0.45, 1.0, 0.3), 160),
          ((0.2, -3.6, 12.0), (1.0, 0.62, 0.3), 220), ((-0.7, -3.4, 21.4), (1.0, 0.62, 0.3), 160), ((36.5, -26.5, 5.0), (0.45, 1.0, 0.3), 420),
          ((40.0, -27.0, 14.5), (0.45, 1.0, 0.3), 300), ((39.0, -16.0, 14.0), (1.0, 0.62, 0.3), 200), ((-33.6, -44.0, 6.0), (1.0, 0.7, 0.4), 260)]


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def mat(n, h, r=0.95):
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(h)
    b.inputs['Roughness'].default_value = r
    return m


def ground(x, y):
    u, v = (x - T['x']) / T['step'], (y - T['y']) / T['step']
    R = T['rows']
    u, v = min(max(u, 0), len(R[0]) - 1.001), min(max(v, 0), len(R) - 1.001)
    i, j = int(u), int(v)
    a, b = u - i, v - j
    return (R[j][i] * (1 - a) + R[j][i + 1] * a) * (1 - b) + (R[j + 1][i] * (1 - a) + R[j + 1][i + 1] * a) * b


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = int(arg('--samples', '16'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--res', '60'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.3 if DAY else 0.9
    bpy.ops.import_scene.gltf(filepath=GLB)
    root = bpy.data.objects.new('root', None)
    sc.collection.objects.link(root)
    for o in list(sc.objects):
        if '__ref' in o.name:
            bpy.data.objects.remove(o)
        elif o is not root and o.parent is None:
            o.parent = root
    root.scale = (K, K, K)
    R = T['rows']
    nx, ny, st = len(R[0]), len(R), T['step']
    far = 400
    xs = [-far] + [i * st for i in range(nx)] + [(nx - 1) * st + far]
    ys = [-far] + [j * st for j in range(ny)] + [(ny - 1) * st + far]
    v = [(T['x'] + x, T['y'] + y, R[min(max(int(y / st), 0), ny - 1)][min(max(int(x / st), 0), nx - 1)]) for x in xs for y in ys]
    n = len(ys)
    me = bpy.data.meshes.new('ground')
    me.from_pydata(v, [], [(a * n + b, (a + 1) * n + b, (a + 1) * n + b + 1, a * n + b + 1) for a in range(len(xs) - 1) for b in range(n - 1)])
    me.materials.append(mat('ground', '#4a5a3c'))
    for p in me.polygons:
        p.use_smooth = True
    sc.collection.objects.link(bpy.data.objects.new('ground', me))
    v, f = [], []
    for j, r in enumerate(T['water']):
        for i, w in enumerate(r):
            if w:
                k = len(v)
                x, y = T['x'] + i * st - st / 2, T['y'] + j * st - st / 2
                v += [(x, y, 0), (x + st, y, 0), (x + st, y + st, 0), (x, y + st, 0)]
                f.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new('water')
    me.from_pydata(v, [], f)
    me.materials.append(mat('water', '#2f5f6c', 0.15))
    sc.collection.objects.link(bpy.data.objects.new('water', me))
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    bg = next(q for q in w.node_tree.nodes if q.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.42, 0.55, 0.78, 1) if DAY else (0.10, 0.145, 0.28, 1)
    bg.inputs[1].default_value = 0.75 if DAY else 0.95
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.color, sun.data.angle = (3.2, (1, 0.86, 0.68), 0.03) if DAY else (1.7, (1.0, 0.68, 0.5), 0.05)
    sun.rotation_euler = (math.radians(50 if DAY else 58), 0, math.radians(-40))
    sc.collection.objects.link(sun)
    if not DAY:
        for i, (p, c, e) in enumerate(LIGHTS):
            o = bpy.data.objects.new('p%d' % i, bpy.data.lights.new('p%d' % i, 'POINT'))
            o.data.energy, o.data.color, o.data.shadow_soft_size = e * 6, c, 0.8
            o.location = [q * K for q in p]
            sc.collection.objects.link(o)
        for o in [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('chata_ogien')]:      # every lantern's own
            seen = []
            for vv in o.data.vertices:
                q = Vector((vv.co.x * K, vv.co.y * K, vv.co.z * K))
                if all((q - s).length > 4 for s in seen):
                    seen.append(q)
            for i, q in enumerate(seen):
                l = bpy.data.objects.new('l%d' % i, bpy.data.lights.new('l%d' % i, 'POINT'))
                l.data.energy, l.data.color, l.data.shadow_soft_size = 500, (1.0, 0.62, 0.3), 1.0
                l.data.use_shadow = False
                l.location = q
                sc.collection.objects.link(l)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 3000
    sc.collection.objects.link(cam)
    sc.camera = cam
    red = mat('red', '#c22a22', 0.6)

    def man(x, y, z):
        for o in [o for o in sc.objects if o.name.startswith('player')]:
            bpy.data.objects.remove(o)
        for wd, h, dz in ((2, 2, 1), (3.2, 2, 3), (1.4, 1.2, 4.4)):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + dz), scale=(wd, 1.1, h))
            bpy.context.object.data.materials.append(red)
            bpy.context.object.name = 'player'

    def third(p, to, back=15, up=8, deg=82, tilt=6):
        """behind and over the player, as the game's camera (points of the art)"""
        x, y, tx, ty = p[0] * K, p[1] * K, to[0] * K, to[1] * K
        d = Vector((tx - x, ty - y)).normalized()
        z = max(ground(x, y), 0.2)
        man(x, y, z)
        cam.data.angle = math.radians(deg)
        cam.location = (x - d.x * back, y - d.y * back, z + 5 + up)
        cam.rotation_euler = (Vector((x + d.x * 40, y + d.y * 40, z + tilt)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

    def free(eye, to, deg):
        man(PL[0] * K, PL[1] * K, 1.3 * 1)
        cam.data.angle = math.radians(deg)
        cam.location = [q * K for q in eye]
        cam.rotation_euler = (Vector([q * K for q in to]) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    PL = (-33.8, -25.7)
    shots = {
        'wejscie': lambda: third((-78.0, -37.4), (-14.0, -12.0), tilt=8),
        'plac': lambda: third((-36.0, -30.0), (-7.0, -4.0), tilt=8),
        'elita': lambda: third((27.0, -25.5), (50.0, -27.4), tilt=8),
        'z_gory': lambda: free((-36.0, -98.0, 76.0), (-1.0, -12.0, 8.0), 62),
        'kociol': lambda: third((-22.0, -20.0), (-9.0, -12.0), tilt=9),
        'polnoc': lambda: third((-34.0, -20.0), (-33.0, -48.0), tilt=9),
        'poludnie': lambda: third((-34.0, -32.0), (-34.0, 0.0), tilt=8),
        'z_kregu': lambda: third((32.0, -26.0), (-33.8, -25.7), tilt=9),
        'ganek': lambda: third((3.0, -20.0), (0.0, 0.0), tilt=14),
        'daleko': lambda: free((-95.0, -75.0, 16.0), (-2.0, -8.0, 20.0), 50),
        'most': lambda: third((-6.0, -54.0), (0.0, -10.0), tilt=8),
        'tyl': lambda: free((34.0, 34.0, 26.0), (0.0, 4.0, 16.0), 60),
        'pod_domem': lambda: free((-22.0, -14.0, 4.5), (0.0, 3.0, 5.0), 65),
        'susznia': lambda: free((-30.0, -38.0, 6.0), (-34.0, -48.4, 4.6), 65),
        'siostra': lambda: free((33.0, -28.0, 9.0), (43.5, -10.5, 13.0), 60),
    }
    for name in arg('--shots', 'wejscie,plac,elita,z_gory').split(','):
        shots[name]()
        num = {'wejscie': '1_', 'plac': '2_', 'elita': '3_', 'z_gory': '4_'}.get(name, '') if OUT == HERE else ''
        sc.render.filepath = os.path.join(OUT, f'v03_{num}{name}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath, flush=True)


if __name__ == '__main__':
    main()
