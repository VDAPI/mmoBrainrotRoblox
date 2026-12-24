"""Render scene of build.py (exec'd there, never exported): one yard at dusk, on uneven grass by a sett road, with the
building it belongs to (or the town's houses and wall) behind. Run with one --only yard."""
KEY = next(iter(MODELS))
WARM = (1.0, 0.73, 0.43)


def add(ob):
    SC.collection.objects.link(ob)
    return ob


def bm_obj(b, m, name='r'):
    me = bpy.data.meshes.new(name)
    b.to_mesh(me)
    b.free()
    me.materials.append(m)
    return add(bpy.data.objects.new(name, me))


def cube(b, c, s, rz=0.0):
    bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((*s, 1)))


def lamp(loc, e, size=0.4):
    d = bpy.data.lights.new('l', 'POINT')
    d.energy, d.color, d.shadow_soft_size = e, WARM, size
    add(bpy.data.objects.new('l', d)).location = loc


def glb(path, loc, yaw=0.0, keep=None, shift=(0, 0)):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in old]
    root = add(bpy.data.objects.new('g', None))
    for o in new:
        if o.parent is None:
            if keep and o.name.split('.')[0] != keep:
                for c in o.children:
                    c.hide_render = True
                continue
            o.parent = root
            o.location.x -= shift[0]
    root.location, root.rotation_euler = loc, (0, 0, yaw)
    for o in new:
        if o.type == 'MESH' and 'Neon' in o.name:
            for m in o.data.materials:
                p = m.node_tree.nodes.get('Principled BSDF')
                p.inputs['Emission Color'].default_value = p.inputs['Base Color'].default_value
                p.inputs['Emission Strength'].default_value = 0.55


R = random.Random(4)
D = {'forge': 6.3, 'ore': 4.4, 'archery': 12.4, 'arena': 4.8}[KEY]
XW = {'forge': 9.3, 'ore': 5.3, 'archery': 7.4, 'arena': 7.3}[KEY]
G = lambda x, y: (noise.noise(Vector((x * .05, y * .05, 3))) * 1.4 *
                  min(1, max(0, (math.hypot(max(abs(x) - XW, 0), max(abs(y) - D, 0))) / 14)) - .05)
b = bmesh.new()
N, S = 80, 2.4
gv = [[b.verts.new(((i - N / 2) * S, (j - N / 2) * S, G((i - N / 2) * S, (j - N / 2) * S))) for j in range(N + 1)] for i in range(N + 1)]
for i in range(N):
    for j in range(N):
        b.faces.new((gv[i][j], gv[i + 1][j], gv[i + 1][j + 1], gv[i][j + 1]))
for f in b.faces:
    f.smooth = True
bm_obj(b, material('grass', '#4C6F3E', 0.98))
b = bmesh.new()
cube(b, (0, 0, -2.6), (1800, 1800, 1))
bm_obj(b, material('far', '#3F6136', 0.98))
cob = [material('cob%d' % i, c, 0.92) for i, c in enumerate(('#6F6C67', '#64615C', '#77736C', '#6A655D'))]
bs = [bmesh.new() for _ in cob]
for i in range(-34, 35):
    for j in range(6):
        x, y = i * 1.5 + (.7 if j % 2 else 0), -D - 5.0 - j * 1.4
        cube(bs[R.randrange(4)], (x, y, G(x, y) + .02), (1.4 + R.uniform(-.1, .05), 1.3, .24), R.uniform(-.05, .05))
for b, m in zip(bs, cob):
    bm_obj(b, m)
ZES = os.path.dirname(ART)
KAM = os.path.join(ART, 'kamienice/v3.glb')
if '--bare' not in sys.argv:
    if KEY == 'arena':
        glb(os.path.join(ZES, 'pvp/arena/game/city_arena_01.glb'), (-40, 84, 0), float(os.environ.get('AYAW', '0')))
    elif KEY == 'archery':
        glb(os.path.join(ART, 'strzelnica/v06.glb'), (22, 56, 3), 0)
    else:
        for keep, sh, x, y in (('city_townhouse_3f', -10, -26, 40), ('city_townhouse_narrow', 12, -13, 41), ('city_townhouse_2f', 2, 1, 40),
                               ('city_townhouse_3f', -10, 24, 44), ('city_townhouse_narrow', 12, 37, 42)):
            glb(KAM, (x, y, 0), 0, keep, (sh, 0))
    if any(s in ('2',) for s in SHOTS):
        for keep, sh, x, y in (('city_townhouse_3f', -10, -48, -4), ('city_townhouse_narrow', 12, -50, 9)):
            glb(KAM, (x, y, 0), PI / 2, keep, (sh, 0))


def person(x, y, c1, yaw=0.0):
    a, h, dk = material('cl', c1, 0.9), material('sk', '#B08C70', 0.8), material('dk', '#2B2420', 0.9)
    r = Matrix.Rotation(yaw, 4, 'Z')
    z = max(G(x, y), .2 if abs(x) < XW and abs(y) < D else -9)
    for m, parts in ((dk, [((-0.42, 0, 1.0), (0.7, 0.8, 2.0)), ((0.42, 0, 1.0), (0.7, 0.8, 2.0)), ((0, 0.05, 4.95), (1.1, 1.1, 0.45))]),
                     (a, [((0, 0, 2.95), (1.7, 0.9, 1.9)), ((-1.1, 0, 2.9), (0.55, 0.7, 1.8)), ((1.1, 0, 2.9), (0.55, 0.7, 1.8))]),
                     (h, [((0, 0, 4.4), (1.0, 1.0, 1.0))])):
        b = bmesh.new()
        for c, s in parts:
            p = r @ Vector(c)
            cube(b, (x + p.x, y + p.y, z + p.z), s, yaw)
        bm_obj(b, m)


# spill of the model's own neon (render only)
if KEY == 'forge':
    lamp((-1.6, -.9, 4.3), 60, .2)
    lamp((1.8, 1.4, 1.6), 55, .4)
    person(-10.6, -6.6, '#6E3B30', 2.2)
elif KEY == 'ore':
    lamp((3.6, -1.6, 3.8), 60, .2)
    person(-6.4, -1.2, '#4B5A3A', 1.9)
elif KEY == 'archery':
    for s in (-1, 1):
        lamp((s * 6.95, -7.0, 5.2), 110, .3)
    person(-9.6, -9.6, '#2F4652', 2.2)
else:
    lamp((-3.1, -.9, 4.2), 90, .4)
    lamp((2.0, .9, 4.6), 160, .4)
    person(-8.6, -5.4, '#4B5A3A', 2.4)
for x, y in ((-XW - 9, -D - 3.5), (XW + 10, -D - 3)):      # street lamps
    z = G(x, y)
    b = bmesh.new()
    cube(b, (x, y, z + 3.4), (0.35, 0.35, 6.8))
    cube(b, (x, y, z + 0.3), (0.9, 0.9, 0.6))
    cube(b, (x, y, z + 8.1), (1.2, 1.2, 0.25))
    bm_obj(b, material('iron', '#1E1E22', 0.5))
    b = bmesh.new()
    cube(b, (x, y, z + 7.4), (0.8, 0.8, 1.1))
    bm_obj(b, material('gl', '#FFB35C', 0.4, 5.0))
    lamp((x + (.9 if x < 0 else -.9), y, z + 7.2), 800)
pine, mount, snow = material('pine', '#203C2A', 0.95), material('mount', '#36415A', 1), material('snow', '#AEBBD0', 0.9)
b = bmesh.new()
for _ in range(110):
    a = R.uniform(0, 2 * PI)
    q, h = R.uniform(120, 200), R.uniform(18, 34)
    if math.sin(a) < -.5:
        continue
    for k in range(3):
        bmesh.ops.create_cone(b, cap_ends=False, segments=7, radius1=h * (0.24 - k * 0.06), radius2=0, depth=h * 0.42,
                              matrix=Matrix.Translation((q * math.cos(a), q * math.sin(a), h * (0.2 + k * 0.24) - 2)))
bm_obj(b, pine)
for x, y, r, h in ((-420, 700, 280, 330), (-150, 820, 320, 430), (230, 760, 280, 370), (540, 560, 260, 300), (760, 300, 260, 280),
                   (-720, 500, 240, 280), (900, 0, 260, 300), (-900, 100, 280, 330)):
    rad = [R.uniform(0.7, 1.15) for _ in range(11)]
    for m, f, z0 in ((mount, 1.0, 0), (snow, 0.34, 0.66)):
        b = bmesh.new()
        ring = [b.verts.new((x + math.cos(2 * PI * i / 11) * r * f * rad[i], y + math.sin(2 * PI * i / 11) * r * f * rad[i],
                             h * z0 + (4 if z0 else 0))) for i in range(11)]
        tip = b.verts.new((x, y, h + (6 if z0 else 0)))
        for i in range(11):
            b.faces.new((ring[i], ring[(i + 1) % 11], tip))
        bm_obj(b, m)
for e, col, rot, ang in ((1.6, (1.0, 0.70, 0.50), (66, 0, -42), 3), (0.9, (0.55, 0.64, 0.9), (38, 0, 35), 20)):
    d = bpy.data.lights.new('s', 'SUN')
    d.energy, d.color, d.angle = e, col, math.radians(ang)
    add(bpy.data.objects.new('s', d)).rotation_euler = [math.radians(a) for a in rot]
W = bpy.data.worlds.new('w')
SC.world = W
W.use_nodes = True
nt = W.node_tree
tc, sp, rp = (nt.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeValToRGB'))
nt.links.new(tc.outputs['Generated'], sp.inputs[0])
nt.links.new(sp.outputs['Z'], rp.inputs['Fac'])
nt.links.new(rp.outputs['Color'], nt.nodes['Background'].inputs['Color'])
rp.color_ramp.elements[0].color = (*srgb('#6C7698'), 1)
rp.color_ramp.elements[1].position = 0.5
rp.color_ramp.elements[1].color = (*srgb('#1B2540'), 1)
rp.color_ramp.elements.new(0.14).color = (*srgb('#46557C'), 1)

DAY = '--day' in sys.argv
if DAY:         # clear daylight, as the game's noon
    for el, h in zip(rp.color_ramp.elements, ('#C9D8E8', '#9DBBDD', '#6E9BD0')):
        el.color = (*srgb(h), 1)
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            if o.data.type == 'POINT':
                o.data.energy *= .15
            elif o.data.energy > 1:
                o.data.energy, o.data.color = 7.0, (1, .94, .84)
                o.rotation_euler = [math.radians(a) for a in (48, 0, -35)]
            else:
                o.data.energy = .5
    mount.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb('#7F93AD'), 1)
SC.render.engine = 'CYCLES'
SC.cycles.samples = int(arg('--samples', '16'))
SC.cycles.use_denoising = True
SC.cycles.max_bounces = 4
SC.render.threads_mode, SC.render.threads = 'FIXED', int(arg('--threads', '2'))
SC.view_settings.view_transform = 'Standard'
SC.view_settings.exposure = float(arg('--expo', '0' if DAY else '0.8'))
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 960, 540, int(arg('--pct', '100'))
cd = bpy.data.cameras.new('c')
cam = add(bpy.data.objects.new('c', cd))
SC.camera = cam
cd.clip_end = 3000
VIEWS = {'forge': {'1': (-11, -21, 7.0, -.4, 0, 3.6, 29), '2': (17, 13, 9, .5, 0, 1.8, 30), '3': (-7.5, -9.5, 6.6, -1.8, -.6, 2.0, 27)},
         'ore': {'1': (5.5, -14.5, 6.0, -.6, 0, 2.2, 30), '2': (-11.5, 9, 6.5, -.3, 0, 1.4, 32), '3': (1.2, -8.8, 7.0, .3, 0, 1.2, 25)},
         'archery': {'1': (-14, -27, 8.5, .6, -2, 2.0, 30), '2': (15, 17, 12, 0, 0, 1.0, 28), '3': (-8.5, -14.5, 6.0, -1.2, -6, 2.6, 28)},
         'arena': {'1': (8.5, -20.5, 6.6, -.4, 0, 5.8, 28), '2': (-17, 17, 7.5, .4, 0, 5.8, 27), '3': (-4.6, -9.8, 5.6, -2.4, 0, 5.2, 27)}}[KEY]
EYE = {'forge': (-6, -19, 6.0, .3, 0, 2.8, 27), 'ore': (3, -13.5, 6.0, -.4, 0, 2.0, 30), 'archery': (-2.2, -23.5, 6.2, .3, 0, 2.6, 27),
       'arena': (4.5, -20, 6.0, -.4, 0, 5.6, 27)}[KEY]
VIEWS['eye'] = EYE
for s in SHOTS:
    v = [float(t) for t in os.environ['CAM'].split(',')] if s.startswith('cam') else VIEWS[s]
    cam.location, cd.lens = v[:3], v[6]
    cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler()
    SC.render.filepath = os.path.join(os.environ.get('OUT', HERE), '%s_%s_%s.png' % ('v4' if KEY == 'ore' else 'v3', KEY, s))
    bpy.ops.render.render(write_still=True)
