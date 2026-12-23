"""Render scene of build.py (exec'd there, never exported): the Rynek at dusk round the Hall of Fame. Pavilion at the
origin = Data/Town/fame board (240, -26); the town hall, the houses and the planters at their places in Data/Town/city
(relative x = X - 240, y = -Z - 26)."""
WARM = (1.0, 0.73, 0.43)
PCT = int(arg('--pct', '100'))
FONT = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf')
FONTB = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')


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
    bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @
                          Matrix.Diagonal((*s, 1)))


def lamp(loc, e, size=0.5):
    d = bpy.data.lights.new('l', 'POINT')
    d.energy, d.color, d.shadow_soft_size = e, WARM, size
    o = add(bpy.data.objects.new('l', d))
    o.location = loc


def glb(path, loc, yaw=0.0, keep=None, shift=(0, 0), scale=1.0):
    """Imports a GLB of the town, turns it round `shift` and puts it at loc."""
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
    root.location, root.rotation_euler, root.scale = loc, (0, 0, yaw), (scale,) * 3
    return [o for o in new if o.type == 'MESH']


R = random.Random(4)
# ground: worn setts on a dark joint bed, grass far off
cob = [material('cob%d' % i, c, 0.92) for i, c in enumerate(('#6F6C67', '#64615C', '#77736C', '#6A655D'))]
bs = [bmesh.new() for _ in cob]
for i in range(-52, 42):
    for j in range(-52, 14):
        cube(bs[R.randrange(4)], (i * 1.3 + (0.65 if j % 2 else 0), j * 1.3, -0.1 + R.uniform(-0.015, 0.035)),
             (1.2, 1.2, 0.2), R.uniform(-0.03, 0.03))
for b, m in zip(bs, cob):
    bm_obj(b, m)
b = bmesh.new()
cube(b, (0, -20, -0.35), (260, 160, 0.6))
bm_obj(b, material('joint', '#45423E', 0.98))
b = bmesh.new()
cube(b, (0, 0, -0.9), (1600, 1600, 1))
bm_obj(b, material('grass', '#3F6136', 0.98))

HALL = os.path.join(ART, 'ratusz/vA2.glb')
KAM = os.path.join(ART, 'kamienice/v3.glb')
PAT = os.path.join(ART, 'dom-patrycjusza/v3.glb')
if '--bare' not in sys.argv:
    if '4' not in SHOTS:    # behind that camera, its flag would cover the pavilion
        glb(HALL, (-14, 32, 1.6))
    for (keep, sh, x, y, yaw) in (('city_townhouse_3f', -10, 32, 4.5, -90), ('city_townhouse_narrow', 12, 34, -11, -90),
                                  ('city_townhouse_2f', 2, 33, -24, -90), ('city_townhouse_2f', 2, 18, 38, 0),
                                  ('city_townhouse_3f', -10, 31, 38, 0), ('city_townhouse_narrow', 12, 46, 36, 0),
                                  ('city_townhouse_3f', -10, -44, 36, 0), ('city_townhouse_narrow', 12, -55, 37, 0),
                                  ('city_townhouse_2f', 2, -66, 36, 0)):
        glb(KAM, (x, y, 0.5), math.radians(yaw), keep, (sh, 0))
    glb(PAT, (-84, 34, 0.5), 0, 'city_patrician_01', (-12.5, 0))
for o in bpy.data.objects:      # the imported windows glow
    if o.type == 'MESH' and 'Neon' in o.name:
        for m in o.data.materials:
            p = m.node_tree.nodes.get('Principled BSDF')
            p.inputs['Emission Color'].default_value = (*srgb('#FFB35C'), 1)
            p.inputs['Emission Strength'].default_value = 2.4

# marble stand-ins for the class statues the game builds (World/FameStatues): 1.35 of a player, feet at 3.7
marble = material('marble', '#CFC9BC', 0.7)
FIG = os.path.join(os.environ.get('STATUES', '/tmp/plac'), 'city_champion_%s.glb')
for (px, py), c in zip(PLINTHS, ('warrior', 'hunter', 'mage', 'cleric')):
    if os.path.exists(FIG % c):
        for o in glb(FIG % c, (px, py, 3.7), scale=0.86):
            o.data.materials.clear()
            o.data.materials.append(marble)


def text(s, x, z, y, size, m, align='LEFT', font=None):
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y = s, size, align, 'TOP'
    cu.font = font or FONTB
    cu.materials.append(m)
    o = add(bpy.data.objects.new('t', cu))
    o.location, o.rotation_euler = (x, y, z), (PI / 2, 0, 0)


ink, gold, mut = (material(n, h, 0.9, 0.25) for n, h in (('ink', '#F2E6C9'), ('gold', '#E3B85A'), ('mut', '#9C8F78')))
b = bmesh.new()     # the code's own parts: the board and the plaques
cube(b, (0, 0, 5), (12, 0.4, 6))
for px, py in PLINTHS:
    cube(b, (px, py - 1.46, 1.8), (2.6, 0.12, 1.3))
bm_obj(b, material('codeboard', '#3A2A1E', 0.8))
P = 1 / 50.0        # FameBoardController: 50 pixels per stud, 600 x 300
F = lambda px, py: (-6 + px * P, 8 - py * P, -0.215)


def row(s, px, py, h, m, font=None, align='LEFT'):
    x, z, y = F(px, py)
    text(s, x, z, y, h * P * 1.0, m, align, font)
    if '4' in SHOTS:        # the code writes on both faces
        text(s, -x, z, -y, h * P * 1.0, m, align, font)
        SC.collection.objects[-1].rotation_euler = (PI / 2, 0, PI)


row('Sala Sław', 300, 8, 32, gold, FONT, 'CENTER')
row('Najwyżsi poziomem', 12, 47, 17, gold, FONT)
for i, s in enumerate(('Rogan  ·  Wojownik  ·  100', 'Ilwena  ·  Mag  ·  98', 'Tarvis  ·  Łowca  ·  97',
                       'Beorn  ·  Kapłan  ·  95', 'Sigrun  ·  Mag  ·  93', 'Odo  ·  Wojownik  ·  92')):
    row('%d. %s' % (i + 1, s), 12, 70 + 19 * i, 13, ink)
row('Najpilniejsi tygodnia', 12, 196, 17, gold, FONT)
for i, s in enumerate(('Ilwena  ·  Mag  ·  347 pkt', 'Tarvis  ·  Łowca  ·  310 pkt', 'Odo  ·  Wojownik  ·  288 pkt')):
    row('%d. %s' % (i + 1, s), 12, 218 + 19 * i, 13, ink)
row('Pierwsi na setnym poziomie', 252, 47, 17, gold, FONT)
for c, k in enumerate(('Wojownik', 'Łowca', 'Mag', 'Kapłan')):
    row(k, 252 + c * 84, 70, 13, ink, FONT)
    for i in range(10):
        row('1. Rogan' if (c, i) == (0, 0) else 'Wolne miejsce', 252 + c * 84, 90 + 18 * i, 10.5,
            ink if (c, i) == (0, 0) else mut)
row('Pełne rankingi: okno Rankingi', 300, 282, 12, mut, None, 'CENTER')
for (px, py), k, n in zip(PLINTHS, ('Wojownik', 'Łowca', 'Mag', 'Kapłan'), ('Rogan', 'Tarvis', 'Ilwena', 'Beorn')):
    text('Pierwszy ' + k, px, 2.32, py - 1.53, 0.24, ink, 'CENTER')
    text(n, px, 1.98, py - 1.53, 0.42, gold, 'CENTER', FONT)


def person(x, y, c1, yaw=0.0):
    a, h = material('cl', c1, 0.9), material('sk', '#B08C70', 0.8)
    dk = material('dk', '#2B2420', 0.9)
    r = Matrix.Rotation(yaw, 4, 'Z')
    for m, parts in ((dk, [((-0.42, 0, 1.0), (0.7, 0.8, 2.0)), ((0.42, 0, 1.0), (0.7, 0.8, 2.0)), ((0, 0.05, 4.95), (1.1, 1.1, 0.45))]),
                     (a, [((0, 0, 2.95), (1.7, 0.9, 1.9)), ((-1.1, 0, 2.9), (0.55, 0.7, 1.8)), ((1.1, 0, 2.9), (0.55, 0.7, 1.8))]),
                     (h, [((0, 0, 4.4), (1.0, 1.0, 1.0))])):
        b = bmesh.new()
        for c, s in parts:
            p = r @ Vector(c)
            cube(b, (x + p.x, y + p.y, p.z), s, yaw)
        bm_obj(b, m)


person(5.2, -6.4, '#2F4652', 0.1)
person(-19.5, -20.0, '#6E3B30', -0.6)
for x, y in ((-31, 4), (20, 11.8), (30, -34), (-52, -16)):      # street lamps of the plan, roughly
    b = bmesh.new()
    cube(b, (x, y, 3.4), (0.35, 0.35, 6.8))
    cube(b, (x, y, 0.3), (0.9, 0.9, 0.6))
    cube(b, (x, y, 8.1), (1.2, 1.2, 0.25))
    bm_obj(b, material('iron', '#1E1E22', 0.5))
    b = bmesh.new()
    cube(b, (x, y, 7.4), (0.8, 0.8, 1.1))
    bm_obj(b, material('gl', '#FFB35C', 0.4, 5.0))
    lamp((x, y - 0.9, 7.2), 700)
# spill of the model's own neon (render only)
if VAR != 2:
    for s in (-1, 1):
        lamp((s * 7.45, -5.3, 6.2), 170, 0.3)
    lamp((0, -3.0, 9.0), 90, 0.8)
else:
    for s in (-1, 1):
        lamp((s * 8.0, -2.9, 6.0), 170, 0.3)
        lamp((s * 11, -11.6, 3.6), 60, 0.2)
    lamp((0, -2.6, 9.2), 80, 0.8)

if '4' in SHOTS:            # the back: the light of the town hall's arcade, houses over the square (stand-ins)
    lamp((-7, 9, 8), 900, 2.0)
    lamp((8, 12, 9), 500, 2.0)
    for keep, sh, x in (('city_townhouse_3f', -10, -46), ('city_townhouse_narrow', 12, -33), ('city_townhouse_2f', 2, -20),
                        ('city_townhouse_3f', -10, -5), ('city_townhouse_narrow', 12, 9), ('city_townhouse_2f', 2, 22)):
        glb(KAM, (x, -82, 0.0), PI, keep, (sh, 0))

# where the planters stand
A, B = MODELS['donica_a'], MODELS['donica_b']


def copy(root, loc):
    for c in root.children:
        o = add(c.copy())
        o.parent = None
        o.matrix_world = Matrix.Translation(loc)


if '3' in SHOTS or os.environ.get('PAIR'):
    A.location, B.location = (-4.4, -50, 0), (4.4, -50, 0)
    person(0.2, -49.0, '#4B5A3A', 0.15)
    lamp((-9, -58, 7), 500)
    lamp((10, -57, 6), 380)
else:
    A.location, B.location = (-26, -18, 0), (16, -18, 0)
    copy(B, (-26, -66, 0))
    copy(A, (16, -66, 0))

pine, mount, snow = material('pine', '#203C2A', 0.95), material('mount', '#36415A', 1), material('snow', '#AEBBD0', 0.9)
b = bmesh.new()
for _ in range(90):
    x, y, h = R.uniform(-240, 240), R.uniform(95, 190), R.uniform(18, 34)
    for k in range(3):
        bmesh.ops.create_cone(b, cap_ends=False, segments=7, radius1=h * (0.24 - k * 0.06), radius2=0, depth=h * 0.42,
                              matrix=Matrix.Translation((x, y, h * (0.2 + k * 0.24))))
bm_obj(b, pine)
for x, y, r, h in ((-420, 700, 280, 330), (-150, 820, 320, 430), (230, 760, 280, 370), (540, 560, 260, 300),
                   (760, 300, 260, 280), (-720, 500, 240, 280), (900, 0, 260, 300)):
    rad = [R.uniform(0.7, 1.15) for _ in range(11)]
    for m, f, z0 in ((mount, 1.0, 0), (snow, 0.34, 0.66)):
        b = bmesh.new()
        ring = [b.verts.new((x + math.cos(2 * PI * i / 11) * r * f * rad[i],
                             y + math.sin(2 * PI * i / 11) * r * f * rad[i], h * z0 + (4 if z0 else 0))) for i in range(11)]
        tip = b.verts.new((x, y, h + (6 if z0 else 0)))
        for i in range(11):
            b.faces.new((ring[i], ring[(i + 1) % 11], tip))
        bm_obj(b, m)

for e, col, rot, ang in ((1.5, (1.0, 0.70, 0.50), (70, 0, -48), 3), (0.8, (0.55, 0.64, 0.9), (38, 0, 35), 20)):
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

SC.render.engine = 'CYCLES'
SC.cycles.samples = int(arg('--samples', '24'))
SC.cycles.use_denoising = True
SC.cycles.max_bounces = 4
SC.render.threads_mode, SC.render.threads = 'FIXED', int(arg('--threads', '3'))
SC.view_settings.view_transform = 'Standard'
SC.view_settings.exposure = float(arg('--expo', '0.7'))
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 800, PCT
cd = bpy.data.cameras.new('c')
cam = add(bpy.data.objects.new('c', cd))
SC.camera = cam
cd.clip_end = 3000
VIEWS = {'1': (-33, -47, 8.0, 2, -2, 11.5, 25), '2': (-6.0, -33, 7.6, 0.6, -4, 10.4, 25),
         '3': (-1.5, -66.5, 7.2, 0.1, -50, 4.3, 32), '4': (9.5, 23, 7.0, 0.2, -1, 10.6, 24),
         'gora': (-20, -34, 30, 0, -4, 6, 30)}
for s in SHOTS:
    v = [float(t) for t in os.environ['CAM'].split(',')] if s == 'cam' else VIEWS[s]
    cam.location, cd.lens = v[:3], v[6]
    cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler()
    SC.render.filepath = os.path.join(os.environ.get('OUT', HERE), 'v%d_%s.png' % (VAR, s))
    bpy.ops.render.render(write_still=True)
