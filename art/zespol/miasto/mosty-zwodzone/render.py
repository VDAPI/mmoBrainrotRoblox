"""Scenes for mosty-zwodzone: the gate's real ground (teren.json: Logic/TownTerrain as drawn, in the bridge's frame, 2 studs a cell),
the owner's gate GLB, the town wall as plain boxes, dusk.
    python3 render.py --version 1 --shots 1,2,3 [--gate east] [--samples 24] [--size 1280x800] [--out dir]"""
import bpy, json, math, os, random, sys
from mathutils import Vector
sys.argv, ARG = [sys.argv[0]], sys.argv
import build as B
import brama_latarnie as BL

def arg(n, d):
    return ARG[ARG.index(n) + 1] if n in ARG else d

VER, GATE = int(arg('--version', 1)), arg('--gate', 'east')
OUT, SIZE = arg('--out', B.HERE), arg('--size', '1280x800').split('x')
KN = 'furtka' if GATE == 'southeast' else 'brama'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
B.build(VER, KN)
B.emit()
T = json.load(open(os.path.join(B.HERE, 'teren.json')))[GATE]
WATER = -T['top']
if VER == 3:                                # the road brought onto the bridge's axis (WPISY: the new road point, y -20)
    HALF = 3 if KN == 'furtka' else 6
    LINE = [(0, 7), (0, -20), (14.2, -45.3), (0, -97.3)]
    def on_road(x, y):
        for (ax, ay), (bx_, by) in zip(LINE, LINE[1:]):
            dx, dy = bx_ - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            if math.hypot(x - ax - t * dx, y - ay - t * dy) <= HALF:
                return True
    M = [list(r) for r in T['m']]
    for j, r in enumerate(M):
        for i in range(len(r)):
            x, y = -90 + 2 * i + 1, -130 + 2 * j + 1
            if y < -11 and abs(x) < 24:
                r[i] = '3' if on_road(x, y) else '0' if r[i] == '3' else r[i]
    T['m'] = [''.join(r) for r in M]
NX, NY = len(T['h'][0]), len(T['h'])


def gh(x, y):
    i, j = max(0, min(NX - 1.001, (x + 90) / 2)), max(0, min(NY - 1.001, (y + 130) / 2))
    a, b = int(i), int(j)
    u, v = i - a, j - b
    H = T['h']
    return (H[b][a] * (1 - u) + H[b][a + 1] * u) * (1 - v) + (H[b + 1][a] * (1 - u) + H[b + 1][a + 1] * u) * v


def mat(n, c, r=.9, emit=0, c2=None, sc_=.8, metal=0):
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*B.srgb(c), 1)
    p.inputs['Roughness'].default_value = r
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*B.srgb(c), 1)
        p.inputs['Emission Strength'].default_value = emit
    if c2:
        g, z, w = nt.nodes.new('ShaderNodeNewGeometry'), nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeMix')
        z.inputs['Scale'].default_value = sc_
        w.data_type = 'RGBA'
        w.inputs[6].default_value, w.inputs[7].default_value = (*B.srgb(c), 1), (*B.srgb(c2), 1)
        nt.links.new(g.outputs['Position'], z.inputs['Vector'])
        nt.links.new(z.outputs['Fac'], w.inputs['Factor'])
        nt.links.new(w.outputs[2], p.inputs['Base Color'])
    return m


def mesh(n, v, f, m, mi=None):
    me = bpy.data.meshes.new(n)
    me.from_pydata(v, [], f)
    for x in (m if isinstance(m, list) else [m]):
        me.materials.append(x)
    if mi:
        me.polygons.foreach_set('material_index', mi)
    o = bpy.data.objects.new(n, me)
    sc.collection.objects.link(o)
    return o


def boxes(n, L, m):
    v, f = [], []
    for (x0, x1, y0, y1, z0, z1) in L:
        k = len(v)
        v += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        f += [[k + i for i in q] for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    return mesh(n, v, f, m)


rr = random.Random(5)
tm = [mat('t0', '#4C6D3F', c2='#3F6136', sc_=.3), mat('t1', '#4E4334', c2='#5F5242'), mat('t2', '#6E6B66', c2='#5C5954', sc_=1.5),
      mat('t3', '#5F5242', c2='#4C4133'), mat('t4', '#8A7F68'), mat('t5', '#4E545B'), mat('t6', '#6E6B66')]
V = [(-90 + 2 * i, -130 + 2 * j, T['h'][j][i]) for j in range(NY) for i in range(NX)]
F, MI = [], []
for j in range(NY - 1):
    for i in range(NX - 1):
        F.append((j * NX + i, j * NX + i + 1, (j + 1) * NX + i + 1, (j + 1) * NX + i))
        MI.append(int(T['m'][j][i]))
o = mesh('ground', V, F, tm, MI)
o.data.polygons.foreach_set('use_smooth', [True] * len(F))
water = mat('water', '#17585F', .08)
mesh('water', [(-90, -30, WATER), (90, -30, WATER), (90, 13, WATER), (-90, 13, WATER)], [(0, 1, 2, 3)], water)
mesh('far', [(-1500, -1500, -8), (1500, -1500, -8), (1500, 1500, -8), (-1500, 1500, -8)], [(0, 1, 2, 3)], tm[0])
# the gate and the wall
g = os.path.join(B.HERE, '..', 'furtka' if KN == 'furtka' else 'brama-kupiecka', 'v3.glb')
bpy.ops.import_scene.gltf(filepath=g)
for ob in bpy.context.selected_objects:
    if VER == 3 and ob.type == 'MESH':
        BL.shift(ob, KN)
    if ob.parent is None:
        ob.location = (0, 13, T['step'])
    if ob.type == 'MESH' and 'Neon' in ob.name:
        for m in ob.data.materials:
            p = m.node_tree.nodes['Principled BSDF']
            p.inputs['Emission Color'].default_value = (*B.srgb('#FFA94A'), 1)
            p.inputs['Emission Strength'].default_value = 4
half = 15 if KN == 'furtka' else 16.4
W, C = [], []
for s in (-1, 1):
    for k in range(4):
        x0, x1 = sorted((s * (half + 18 * k), s * (half + 18 * (k + 1))))
        z = min(gh(x0, 10), gh(x1, 10), T['step'])
        zt = T['step'] + 16.5
        W.append((x0, x1, 10, 16, z - 6, zt))
        W.append((x0, x1, 9.8, 10.8, zt, zt + 1.4))
        W += [(x0 + 1 + 3 * q, x0 + 2.8 + 3 * q, 9.8, 10.8, zt + 1.4, zt + 3) for q in range(6)]
        C.append((x0, x1, 9.4, 10.2, z - 6, T['step'] + 2.6))
boxes('wall', W, mat('wall', '#7B776F', c2='#66635D', sc_=.5))
boxes('plinth', C, mat('plinth', '#575148'))
# trees, grass, peaks
pm = [mat('p%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
def cone(x, y, z, r, h, m, n=7):
    a0 = rr.uniform(0, 6)
    v = [(x + r * math.cos(a0 + 6.283 * i / n), y + r * math.sin(a0 + 6.283 * i / n), z) for i in range(n)] + [(x, y, z + h)]
    mesh('c', v, [(i, (i + 1) % n, n) for i in range(n)], m)
for _ in range(120):
    x, y = rr.uniform(-88, 88), rr.uniform(-128, -34)
    if abs(x) < 20 and y > -90 or abs(x) < 46 and y > -52:
        continue
    h, z, m = rr.uniform(13, 24), gh(x, y), rr.choice(pm)
    for k in range(3):
        cone(x, y, z + h * (.08 + .24 * k), h * (.3 - .07 * k), h * .44, m)
pk, sn = mat('pk', '#3E4A64'), mat('sn', '#C9D3E2')
for k in range(24):
    a, d, h = math.radians(k * 15 + rr.uniform(-5, 5)), rr.uniform(430, 560), rr.uniform(190, 330)
    x, y = d * math.sin(a), d * math.cos(a)
    cone(x, y, -30, h * .85, h, pk); cone(x, y, -30 + h * .68, h * .85 * .335, h * .335, sn)
gv, gf = [], []
for _ in range(5200):
    x, y = rr.uniform(-55, 55), rr.uniform(-60, 9)
    i, j = int((x + 90) / 2), int((y + 130) / 2)
    if T['m'][j][i] != '0' or abs(x) < 9.8 and y > -17 or abs(x) < 8 or gh(x, y) < WATER + 1 or abs(x) < 20 and y > 1:
        continue
    z = gh(x, y) - .1
    for k in range(3):
        a, n, h = rr.uniform(0, 6.28), len(gv), rr.uniform(.6, 1.5)
        gv += [(x - .1 * math.cos(a), y - .1 * math.sin(a), z), (x + .1 * math.cos(a), y + .1 * math.sin(a), z),
               (x + .4 * math.sin(a), y - .4 * math.cos(a), z + h)]
        gf.append((n, n + 1, n + 2))
mesh('grass', gv, gf, mat('gr', '#4C6D3F', c2='#3F6136'))
sk, co, be = mat('skin', '#B99A80'), mat('coat', '#1E2A44'), mat('belt', '#3B2A1F')
def man(x, y, yaw, z=None):
    z = gh(x, y) if z is None else z
    for m, L in ((co, [(-.45, .45, -.25, .25, 1.9, 3.6), (-.8, -.5, -.2, .2, 1.8, 3.5), (.5, .8, -.2, .2, 1.8, 3.5)]),
                 (be, [(-.45, -.05, -.22, .22, 0, 1.9), (.05, .45, -.22, .22, 0, 1.9), (-.42, .42, -.42, .42, 4.5, 4.75)]),
                 (sk, [(-.36, .36, -.36, .36, 3.7, 4.5)])):
        o = boxes('man', L, m)
        o.location, o.rotation_euler = (x, y, z), (0, 0, yaw)
# town side houses seen through the gate and behind the camera of shot 3
hw_, hr, hn = mat('hw', '#B8AF9D'), mat('hr', '#4B3A35'), mat('hn', '#FFB35C', emit=4)
for s in (-1, 1):
    for k in range(3):
        x0, x1 = sorted((s * 14, s * 28))
        y = 30 + 15 * k
        boxes('h', [(x0, x1, y, y + 13, -9, 13)], hw_)
        mesh('r', [(x0 - 1, y - 1, 12.5), (x1 + 1, y - 1, 12.5), (x1 + 1, y + 14, 12.5), (x0 - 1, y + 14, 12.5),
                   ((x0 + x1) / 2, y - 1, 25), ((x0 + x1) / 2, y + 14, 25)],
             [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)], hr)
        boxes('n', [(s * 13.9 - .1, s * 13.9 + .1, y + q, y + q + 1.6, z, z + 2.4) for q in (2.5, 8.5) for z in (2, 8.5)], hn)


def lamp(kind, loc, e, c, rot=None, size=.5):
    l = bpy.data.lights.new('L', kind)
    l.energy, l.color = e, c
    if kind == 'SUN':
        l.angle = .06
    else:
        l.shadow_soft_size = size
    o = bpy.data.objects.new('L', l)
    sc.collection.objects.link(o)
    o.location = loc
    if rot:
        o.rotation_euler = [math.radians(a) for a in rot]
WARM = (1, .68, .38)
lamp('SUN', (0, 0, 60), 3.0, (1, .74, .55), (62, 0, -52))
lamp('SUN', (0, 0, 60), 2.6, (.62, .68, .88), (46, 0, 66))
hw = B.KIND[KN]['hw']
for s in (-1, 1):
    lamp('POINT', (s * (hw + .8), -13.1, 6.7), 170, WARM)                                # Neon's glow (the game: LightBudget)
    px, py = (8.6, .8) if KN == 'brama' else (8, 4.1)
    px += VER == 3
    lamp('POINT', (s * px, py, T['step'] + 6.8), 170, WARM)
lamp('POINT', (0, 14, T['step'] + 9), 200, WARM)
w = bpy.data.worlds.new('sky')
sc.world = w
w.use_nodes = True
nt = w.node_tree
tc, sp, rp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sp.inputs[0])
nt.links.new(sp.outputs['Z'], rp.inputs[0])
nt.links.new(rp.outputs[0], nt.nodes['Background'].inputs['Color'])
e = rp.color_ramp.elements
e[0].color, e[1].position, e[1].color = (*B.srgb('#7D7F92'), 1), .5, (*B.srgb('#1B2542'), 1)
e.new(.14).color = (*B.srgb('#475678'), 1)
nt.nodes['Background'].inputs['Strength'].default_value = 1.5

cd = bpy.data.cameras.new('c')
cam = bpy.data.objects.new('c', cd)
sc.collection.objects.link(cam)
sc.camera = cam
cd.clip_end = 3000
sc.render.engine = 'CYCLES'
sc.cycles.samples = int(arg('--samples', 24))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = int(SIZE[0]), int(SIZE[1])
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = .95
CX = -4.0 if VER == 3 else -6.5
SHOTS = {  # location, target, lens
    '1': ((CX, -34, gh(CX, -34) + 8), (0.5, -2, 4.4), 25), '2': ((30, -12.5, 4.6), (1.5, -1.6, .6), 25),
    '3': ((-1.5, 10.5, 8.4), (.6, -14, -1.2), 21), '4': ((13.5, -17.5, 6), (3, -2, 0), 26),
    '5': ((23, -2.5, 2.0), (0, -1.5, -1.2), 26), '6': ((-6, -10, 7), (3, 2, .5), 22), '7': ((0, -40, 40), (0, -2, 0), 30)}
man(3.5, -30, 0.1)
if '3' in arg('--shots', '1'):
    man(-3, -9.5, 2.6, 0)
for s in arg('--shots', '1').split(','):
    loc, tgt, cd.lens = SHOTS[s]
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'v{VER}_{s}.png' if GATE == 'east' else f'v{VER}_{GATE}_{s}.png')
    bpy.ops.render.render(write_still=True)
