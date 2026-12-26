"""Player's-eye previews of the placed world models, in the game's scale and on the game's ground (2026-12-24):

    lune run tools/world_audit.luau <map> dump=<folder>
    python (with bpy) tools/swiat/podglad_gracza.py <folder> <out folder> [placement ids...]

One sheet per place: the way in, two views inside (the plaza, the Elite's circle, or the largest free floors), and one
from above; with a dressing also up to two from the plaza and the Elite's circle to its pieces (`--bez-ozdob` draws the
same views without them: before / after). The red figure is a player, 5 studs tall. The ground is the terrain of the dump, painted in the map's
colour, the place's dressing (Data/WorldModels/Dressing) with it; the generators' builds and trees are not shown."""
import glob
import json
import math
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, '..', '..', 'art', 'zespol', 'swiat', 'do_importu')
W, H = 760, 470
GROUND = {'meadows': '#6f8f4a', 'duskwood': '#4a5a3c', 'ashen': '#8a7560', 'frostpeak': '#dfe6ee', 'coast': '#8f9a62'}
# the first models, whose GLBs are not in do_importu
EARLY = {'world_volcano_01': 'wulkan/v02a',
         'world_ash_guardians_01': 'posagi-schodow/v01'}
PAIRS = {'port_mists_town': ['port_mists'], 'crow_field': ['crow_field_grain'], 'giants_hold': ['giants_hold_keep'],
         'wyrm_lair': ['wyrm_lair_bones']}


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def material(name, colour, rough=0.95):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = srgb(colour)
    b.inputs['Roughness'].default_value = rough
    return m


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 14
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.3
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.42, 0.55, 0.78, 1)
    bg.inputs[1].default_value = 0.75
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.color, sun.data.angle = 3.2, (1, 0.86, 0.68), 0.03
    sun.rotation_euler = (math.radians(50), 0, math.radians(-40))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 5000
    cam.data.angle = math.radians(82)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


# a walk-in passage the game cuts behind a model's mouth (Logic/CaveTunnel; Blender half width, from y, to y, height): the
# dump's ground knows nothing of it and would fill the mouth with grass
PASSAGES = {'cave_cliff': (9.0, 0.0, 34.0, 19.0)}

# places without a camp whose way in is known (else the views stand on the widest free floors, wherever they are): the way's
# foot, the middle looked at, two places inside, in the art's studs; `size`: the part shown from above
VIEWS = {# (from the road, down the sunken lane; inside: the yard, looking on to the oak and the scarecrow; the Elite's ring, `look3`, the camera
         # tilted up by `rise3` to its scarecrow)
         'crow_field': {'door': (-101.0, -2.0), 'look': (30.0, -6.0), 'spots': [(-28.0, 3.0), (58.0, -50.0)], 'look3': (95.0, -64.0), 'rise3': 29.0, 'size': 300.0},
         # (from the lake, up the beaten track to the antler arch; inside: before the fire, and coming down from the road's side)
         'trapper_camp': {'door': (-13.0, 38.0), 'look': (-10.0, -24.0), 'spots': [(3.0, -3.4), (12.0, -49.0)], 'size': 100.0},
         # (from the crossroads, up the street through the gate; inside: the green, and coming from the bridge)
         'mill_village': {'door': (23.5, -60.0), 'look': (8.0, 0.0), 'spots': [(17.0, -27.0), (-3.4, 30.0)], 'size': 112.0},
         'windmill': {'door': (-5.6, -46.0), 'look': (4.0, -5.0), 'spots': [(-1.0, -15.5), (16.5, -17.0)], 'size': 74.0},
         'meadow_farm': {'door': (1.0, -66.0), 'look': (6.0, 20.0), 'spots': [(4.0, -10.0), (-46.0, 42.0)], 'size': 122.0},
         'whisper_circle': {'door': (0.8, -101.0), 'look': (0.0, 4.0), 'spots': [(3.5, -14.0), (-24.0, -26.0)], 'size': 92.0},
         # (from the coast road's cut, under the whale-jaw gate; inside: the ring plaza, the keeper's yard)
         'cape_lighthouse': {'door': (1.4, -62.0), 'look': (4.0, 20.0), 'spots': [(3.5, -10.0), (-10.0, -15.0)], 'size': 120.0},
         # (from the south, up the path to the heart's gate; inside: the north landing's side)
         'heart_tree': {'door': (6.0, 101.0), 'look': (0.0, 2.0), 'spots': [(-1.0, 60.0), (0.0, -66.0)], 'size': 130.0},
         # (from the city, up the road; inside: at the tower's foot, and coming back from Duskwood)
         'gorge_tower': {'door': (1.0, -84.0), 'look': (8.0, 0.0), 'spots': [(6.0, -44.0), (-2.0, 40.0)], 'size': 100.0},
         # (up the road from Duskwood; the two terraces before the bridge's ends: both the Elites' places)
         'hanging_bridge': {'door': (0.0, -78.0), 'look': (0.0, 0.0), 'spots': [(1.0, -60.0), (0.0, 60.0)], 'size': 112.0},
         'fisher_haven': {'door': (26.0, -72.0), 'look': (-2.0, -14.0), 'spots': [(6.0, -46.0), (-1.0, 24.0)], 'size': 92.0}}


class Ground:
    def __init__(self, d):
        self.h = np.array(d['rows'], float).T  # [x][y] (the dump: [y][x]), a stud apart, world studs in the model's frame
        self.x, self.y = d['x'], d['y']
        self.walked = list(zip(*d['walked']))

    def at(self, x, y):
        i = int(np.clip(round(x - self.x), 0, self.h.shape[0] - 1))
        k = int(np.clip(round(y - self.y), 0, self.h.shape[1] - 1))
        return self.h[i, k]

    def floor(self, x, y):
        """the lowest floor a player walks to there, else the ground"""
        i, k = round(x - self.x), round(y - self.y)
        if 0 <= i < len(self.walked) and 0 <= k < len(self.walked[0]) and self.walked[i][k]:
            return self.walked[i][k][0]
        return self.at(x, y)

    def passage(self, half, y0, y1, high):
        i0, i1 = round(-half - 1 - self.x), round(half + 1 - self.x)
        k0, k1 = round(y0 - self.y), round(y1 - self.y) + 1
        self.h[i0:i1 + 1, k0:k1 + 1] = np.minimum(self.h[i0:i1 + 1, k0:k1 + 1], -0.1)
        v = [(x, y, z) for y in (y0 + 11, y1) for x, z in ((-half, -0.05), (half, -0.05), (half, high), (-half, high))]
        me = bpy.data.meshes.new('passage')
        me.from_pydata(v, [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])
        me.materials.append(material('passage', '#2a2826'))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new('passage', me))

    def mesh(self, colour):
        step, far = 2, 500
        nx, ny = self.h.shape
        xs = [-far] + list(range(0, nx, step)) + [nx - 1 + far]
        ys = [-far] + list(range(0, ny, step)) + [ny - 1 + far]
        v = [(self.x + i, self.y + k, self.h[min(max(i, 0), nx - 1), min(max(k, 0), ny - 1)]) for i in xs for k in ys]
        n = len(ys)
        f = [(a * n + b, (a + 1) * n + b, (a + 1) * n + b + 1, a * n + b + 1)
             for a in range(len(xs) - 1) for b in range(n - 1)]
        me = bpy.data.meshes.new('ground')
        me.from_pydata(v, [], f)
        me.materials.append(material('ground', colour))
        for p in me.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new('ground', me)
        bpy.context.scene.collection.objects.link(o)

    def water(self, rows):
        """the sheet of the map's water over the ground (the dump's `water`, -999: dry)"""
        w = np.array(rows, float).T
        wet = np.argwhere(w > -900)
        if not len(wet):
            return
        v, f = [], []
        for i, k in wet:
            n = len(v)
            x, y, z = self.x + i - 0.5, self.y + k - 0.5, w[i, k]
            v += [(x, y, z), (x + 1, y, z), (x + 1, y + 1, z), (x, y + 1, z)]
            f.append((n, n + 1, n + 2, n + 3))
        me = bpy.data.meshes.new('water')
        me.from_pydata(v, [], f)
        me.materials.append(material('water', '#3f7f96', 0.15))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new('water', me))


def see_through(sc, model):
    """the game's own transparency of the model's meshes (`transparent` of its data: mist, water)"""
    path = os.path.join(HERE, '..', '..', 'src/shared/Data/WorldModels/Models', model + '.luau')
    text = open(path).read() if os.path.exists(path) else ''
    block = re.search(r'transparent = \{(.*?)\}', text, re.S)
    for name, t in re.findall(r'(\w+)"?\]? = ([\d.]+)', block.group(1) if block else ''):
        for o in sc.objects:
            for slot in o.material_slots if o.type == 'MESH' else []:
                if slot.material and slot.material.use_nodes and name in (o.name.split('.')[0], slot.material.name.split('.')[0]):
                    b = next((n for n in slot.material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                    if b:
                        b.inputs['Alpha'].default_value = 1 - float(t)


def towards(spot, items):
    """the turn (radians) from `spot` that has most of the pieces `items` in view (the camera sees 82 degrees)"""
    turns = [math.atan2(i['y'] - spot[1], i['x'] - spot[0]) for i in items]

    def seen(a):
        return [d for d in ((t - a + math.pi) % math.tau - math.pi for t in turns) if abs(d) < math.radians(35)]
    best = max((a + math.radians(k) for a in turns for k in range(-30, 31, 10)),
               key=lambda a: (len(seen(a)), -abs(sum(seen(a)))))
    return best


def dressing(sc, items):
    """the pieces of the seats' sets round the place (the dump's `dressing`), each under a `dressing` empty of its own"""
    for i, item in enumerate(items):
        old = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(ART, item['model'] + '.glb'))
        at = bpy.data.objects.new(f'dressing{i}', None)
        sc.collection.objects.link(at)
        at.location = (item['x'], item['y'], item['z'])
        at.rotation_euler = (0, 0, math.radians(item['yaw']))
        turn = Matrix.Rotation(-math.radians(item['artYaw']), 4, 'Z') @ Matrix.Translation(-Vector(item['origin']))
        bpy.context.view_layer.update()
        new = [o for o in sc.objects if o not in old and o is not at]
        for o in new:
            world = o.matrix_world.copy()
            if o.type == 'MESH' and o.name.startswith(item['piece']):
                o.parent = at
                o.matrix_local = turn @ world
        for o in new:
            if o.parent is not at:
                bpy.data.objects.remove(o)


def free_spots(g, blocked):
    """middles of the widest walked floors, largest first (chamfer distance)"""
    nx, ny = len(g.walked), len(g.walked[0])
    ok = np.array([[bool(c) for c in r] for r in g.walked]) & ~blocked[:nx, :ny]
    dist = np.where(ok, 1e3, 0.0)
    dist[0], dist[-1], dist[:, 0], dist[:, -1] = 0, 0, 0, 0
    for i in range(1, nx):
        for k in range(1, ny):
            dist[i, k] = min(dist[i, k], dist[i - 1, k] + 1, dist[i, k - 1] + 1, dist[i - 1, k - 1] + 1.41)
    for i in range(nx - 2, -1, -1):
        for k in range(ny - 2, -1, -1):
            dist[i, k] = min(dist[i, k], dist[i + 1, k] + 1, dist[i, k + 1] + 1, dist[i + 1, k + 1] + 1.41)
    out = []
    for _ in range(2):
        i, k = np.unravel_index(dist.argmax(), dist.shape)
        out.append((g.x + i, g.y + k))
        a, b = np.ogrid[:nx, :ny]
        dist[(a - i) ** 2 + (b - k) ** 2 < (dist[i, k] * 1.6 + 15) ** 2] = 0
    return out


def player(x, y, z):
    red = bpy.data.materials.get('red') or material('red', '#c22a22', 0.6)
    for w, h, dz in ((2, 2, 1), (3.2, 2, 3), (1.4, 1.2, 4.4)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + dz), scale=(w, 1.1, h))
        bpy.context.object.data.materials.append(red)
        bpy.context.object.name = 'player'


def aim(cam, eye, to):
    cam.location = eye
    cam.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


def sheet(folder, out, pid):
    from PIL import Image, ImageDraw, ImageFont
    d = json.load(open(os.path.join(folder, pid + '.json')))
    text = open(os.path.join(HERE, '..', '..', 'src/shared/Data/WorldModels/init.luau')).read()
    at = text.find(f'id = "{pid}"')
    region = text[at:].split('map = "', 1)[1].split('"', 1)[0] if at >= 0 else 'coast'  # (the port: its own file)
    sc, cam = scene()
    s = d.get('scale') or 1
    for name in [d['model']] + [json.load(open(os.path.join(folder, q + '.json')))['model'] for q in PAIRS.get(pid, [])
                                if os.path.exists(os.path.join(folder, q + '.json'))]:
        path = os.path.join(ART, name + '.glb')
        if name in EARLY:
            path = os.path.join(ART, '..', EARLY[name] + '.glb')
        bpy.ops.import_scene.gltf(filepath=path)
    pieces = d.get('dressing') or []
    dressing(sc, [] if '--bez-ozdob' in sys.argv else pieces)
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    root = bpy.data.objects.new('root', None)
    sc.collection.objects.link(root)
    for o in list(sc.objects):
        if o.type == 'MESH' and '__ref' in o.name:
            bpy.data.objects.remove(o)
        elif o.parent is None and o not in (root, cam) and not o.name.startswith('dressing') and o.type in ('MESH', 'EMPTY'):
            o.parent = root
    root.scale = (s, s, s)
    bpy.context.view_layer.update()
    for o in sc.objects:
        if o.type == 'MESH' and not (o.parent and o.parent.name.startswith('dressing')):
            c = np.array([o.matrix_world @ Vector(b) for b in o.bound_box])
            lo, hi = np.minimum(lo, c.min(0)), np.maximum(hi, c.max(0))
    g = Ground(d)
    # what stands over a floor within 12 studs hides the camera: rays straight up
    dg = bpy.context.evaluated_depsgraph_get()
    blocked = np.zeros(g.h.shape, bool)
    for i in range(0, blocked.shape[0], 3):
        for k in range(0, blocked.shape[1], 3):
            x, y = g.x + i, g.y + k
            hit = sc.ray_cast(dg, (x, y, g.floor(x, y) + 1.5), (0, 0, 1), distance=14)[0]
            blocked[i:i + 3, k:k + 3] = hit
    if pid in PASSAGES:
        g.passage(*PASSAGES[pid])
    g.mesh(GROUND[region])
    g.water(d.get('water') or [])
    see_through(sc, d['model'])
    mid = (lo + hi) / 2
    camp = d.get('camp') or {}
    spots = free_spots(g, blocked)
    if camp:
        plaza = camp['plaza'][0][:2]
        el = camp.get('elite')
        spots = [tuple(plaza), (el['x'], el['y']) if el else spots[0]]
        door = tuple(camp['door'])
    else:
        side = Vector((spots[0][0] - mid[0], spots[0][1] - mid[1]))
        side = side.normalized() if side.length > 4 else Vector((0, -1))
        r = max(hi[0] - lo[0], hi[1] - lo[1]) * 0.62
        door = (mid[0] + side.x * r, mid[1] + side.y * r)
    view = VIEWS.get(pid)
    if view:
        door = tuple(v * s for v in view['door'])
        spots = [tuple(v * s for v in p) for p in view['spots']]
        mid = np.array([view['look'][0] * s, view['look'][1] * s, mid[2]])
    shots = []

    def third(px, py, tx, ty, label, back=15, up=8, rise=6):
        """the game's camera: behind and over the player, looking on to (tx, ty)"""
        v = Vector((tx - px, ty - py))
        v = v.normalized() if v.length > 1 else Vector((0, 1))
        z = g.floor(px, py)
        for o in [o for o in sc.objects if o.name.startswith('player')]:
            bpy.data.objects.remove(o)
        player(px, py, z)
        head = Vector((px, py, z + 5))
        away = Vector((-v.x * back, -v.y * back, up))
        bpy.context.view_layer.update()
        hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), head + away.normalized() * 2, away.normalized(),
                          distance=away.length)
        far = (hit[1] - head).length - 1 if hit[0] else away.length
        eye = head + away.normalized() * max(far, 3)
        aim(cam, eye, (px + v.x * 40, py + v.y * 40, z + rise))
        shots.append((label, render(sc, out, pid, len(shots))))

    third(door[0], door[1], mid[0], mid[1], '1 wejscie')
    a, b = spots
    third(a[0], a[1], mid[0] * 2 - a[0] if abs(mid[0] - a[0]) + abs(mid[1] - a[1]) > 12 else b[0],
          mid[1] * 2 - a[1] if abs(mid[0] - a[0]) + abs(mid[1] - a[1]) > 12 else b[1], '2 plac')
    third(b[0], b[1], *((tuple(v * s for v in view['look3']) if 'look3' in view else (mid[0], mid[1])) if view else (a[0], a[1])), '3 miejsce elity' if camp.get('elite') else '3 drugi plac',
          **({'up': 1, 'rise': view['rise3']} if view and 'rise3' in view else {}))
    near = {0: [], 1: []}
    for item in pieces:
        near[int(math.dist((item['x'], item['y']), b) < math.dist((item['x'], item['y']), a))].append(item)
    for k, spot in enumerate((a, b)):
        if near[k]:
            t = towards(spot, near[k])
            third(spot[0], spot[1], spot[0] + 30 * math.cos(t), spot[1] + 30 * math.sin(t), f'{5 + k} ozdoby')
    size = view['size'] * s if view else max(hi[0] - lo[0], hi[1] - lo[1])
    v = Vector((door[0] - mid[0], door[1] - mid[1])).normalized()
    z = g.at(mid[0], mid[1])
    cam.data.angle = math.radians(50)
    aim(cam, (mid[0] + v.x * size * 0.85, mid[1] + v.y * size * 0.85, z + size * 0.75), (mid[0], mid[1], z + 5))
    shots.insert(3, ('4 z gory', render(sc, out, pid, 9)))
    im = Image.new('RGB', (W * 2, H * ((len(shots) + 1) // 2) + 26), '#101420')
    draw = ImageDraw.Draw(im)
    font = ImageFont.load_default(12)
    draw.font = font
    draw.text((8, 7), f'{pid}  {region}  skala {s}  {hi[0] - lo[0]:.0f} x {hi[1] - lo[1]:.0f} x {hi[2] - max(lo[2], 0):.0f} st.',
              fill='white')
    for i, (label, path) in enumerate(shots):
        x, y = (i % 2) * W, 26 + (i // 2) * H
        im.paste(Image.open(path).convert('RGB'), (x, y))
        draw.rectangle((x, y, x + 130, y + 16), fill='#101420')
        draw.text((x + 5, y + 3), label, fill='white')
        os.remove(path)
    im.save(os.path.join(out, pid + '.jpg'), quality=88)
    print('ok', pid, flush=True)


def render(sc, out, pid, i):
    path = os.path.join(out, f'_{pid}_{i}.png')
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


if __name__ == '__main__':
    folder, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    ids = [a for a in sys.argv[3:] if a != '--bez-ozdob'] or sorted(os.path.basename(f)[:-5] for f in glob.glob(folder + '/*.json'))
    for pid in ids:
        try:
            sheet(folder, out, pid)
        except Exception as e:  # one broken place must not stop the rest
            print('FAIL', pid, repr(e), flush=True)
