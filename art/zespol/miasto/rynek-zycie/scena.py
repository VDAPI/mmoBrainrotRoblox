"""Render scene of build.py (exec'd there, never exported): the Rynek at dusk. Shots <model>_<1|2|3> or razem_<1|2|3>."""
WARM = (1.0, 0.73, 0.43)
R = random.Random(4)
add = lambda ob: (SC.collection.objects.link(ob), ob)[1]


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
    o = add(bpy.data.objects.new('l', d))
    o.location = loc
    return o


def glb(path, loc, yaw=0.0, keep=None, shift=0):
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
            o.location.x -= shift
    root.location, root.rotation_euler = loc, (0, 0, yaw)
    for o in new:
        if o.type == 'MESH' and 'Neon' in o.name:
            for m in o.data.materials:
                p = m.node_tree.nodes.get('Principled BSDF')
                p.inputs['Emission Color'].default_value = (*srgb('#FFB35C'), 1)
                p.inputs['Emission Strength'].default_value = 0.55


cob = [material('cob%d' % i, c, 0.92) for i, c in enumerate(('#6F6C67', '#64615C', '#77736C', '#6A655D'))]
bs = [bmesh.new() for _ in cob]
for i in range(-34, 35):
    for j in range(-30, 26):
        cube(bs[R.randrange(4)], (i * 1.3 + (0.65 if j % 2 else 0), j * 1.3, -0.1 + R.uniform(-0.02, 0.0)), (1.2, 1.2, 0.2), R.uniform(-0.03, 0.03))
for b, m in zip(bs, cob):
    bm_obj(b, m)
b = bmesh.new()
cube(b, (0, 0, -0.4), (400, 400, 0.6))
bm_obj(b, material('joint', '#45423E', 0.98))
KAM = os.path.join(ART, 'kamienice/v3.glb')
for keep, sh, x, y, yaw in (('city_townhouse_3f', -10, -30, 40, 0), ('city_townhouse_narrow', 12, -16, 41, 0), ('city_townhouse_2f', 2, -2, 40, 0),
                            ('city_townhouse_3f', -10, 13, 41, 0), ('city_townhouse_narrow', 12, 27, 40, 0), ('city_townhouse_2f', 2, 42, 38, -20),
                            ('city_townhouse_2f', 2, -46, 30, 40), ('city_townhouse_3f', -10, 0, -62, 180), ('city_townhouse_2f', 2, -20, -62, 180),
                            ('city_townhouse_2f', 2, 22, -62, 180)):
    glb(KAM, (x, y, 0), math.radians(yaw), keep, sh)


def person(x, y, c1, yaw=0.0):
    r = Matrix.Rotation(yaw, 4, 'Z')
    out = []
    for m, parts in ((material('dk', '#2B2420', 0.9), [((-0.42, 0, 1.0), (0.7, 0.8, 2.0)), ((0.42, 0, 1.0), (0.7, 0.8, 2.0)), ((0, 0.05, 4.95), (1.1, 1.1, 0.45))]),
                     (material('cl', c1, 0.9), [((0, 0, 2.95), (1.7, 0.9, 1.9)), ((-1.1, 0, 2.9), (0.55, 0.7, 1.8)), ((1.1, 0, 2.9), (0.55, 0.7, 1.8))]),
                     (material('sk', '#B08C70', 0.8), [((0, 0, 4.4), (1.0, 1.0, 1.0))])):
        b = bmesh.new()
        for c, s in parts:
            p = r @ Vector(c)
            cube(b, (x + p.x, y + p.y, p.z), s, yaw)
        out.append(bm_obj(b, m))
    return out


# model -> spill of its own neon (render only), a figure for the scale, cameras (from, to, lens)
SPILL = {'ogrodek': [(-5.5, -2.5, 3.9, 60), (-4.6, 2.7, 3.9, 60), (4.6, 3.2, 3.9, 60), (7, -2.7, 3.9, 60), (4.8, -6.0, 7.0, 70), (4.8, 5.2, 6.6, 70), (9.6, 0, 6.6, 60)],
         'herold': [(-5.5, -4.3, 5.0, 200), (5.5, -4.3, 5.0, 200)], 'woz': [(-4.2, -0.6, 4.2, 110)],
         'owoce': [(-4.75, -3.1, 5.4, 90), (4.75, -3.1, 5.4, 90), (-1.1, 2.0, 5.2, 90)]}
MAN = {'ogrodek': (1.9, -4.2, 0.2), 'herold': (-6.9, -2.2, 0.6), 'woz': (-7.6, 0.6, 0.9), 'owoce': (7.4, -1.4, 0.9)}
CAMS = {'ogrodek': ((-15, -23, 9.5, -0.5, 0, 3.6, 30), (19, 17, 9, 0, 0, 3.4, 28), (3.4, -11.5, 6.4, -3.6, 0.8, 3.4, 25)),
        'herold': ((-10.5, -21, 8, 0, 0, 6.9, 28), (15, 17, 9.5, 0, 0, 6.9, 27), (3.2, -11.5, 6.8, -0.2, 0.5, 5.4, 28)),
        'woz': ((-9.5, -17, 8.5, -0.2, -0.3, 2.9, 30), (14, 11.5, 8.0, 0, 0, 3.0, 32), (8.5, -10.5, 6.5, 1.2, -0.5, 2.9, 30)),
        'owoce': ((-8.5, -17.5, 7.0, 0.1, -0.3, 4.6, 29), (14, 12.5, 8, 0, 0, 4.6, 28), (3.0, -9.0, 6.0, -0.4, -0.3, 3.1, 30)),
        'razem': ((-7, -44, 11.5, 1.5, 0, 4.6, 32), (-34, -26, 27, 1, 1, 1, 28), (27, -20, 7.5, 2, 1, 4, 25))}
PLACE = {'ogrodek': (-17, 6, 0.15), 'herold': (4, 9, 0.0), 'owoce': (20, 2, -0.35), 'woz': (3, -13, 0.1)}
OWN = {}
for k, root in MODELS.items():
    ob = [lamp(p[:3], p[3]) for p in SPILL[k]] + person(*MAN[k][:2], '#2F4652', MAN[k][2])
    for o in ob:
        o.parent = root
    OWN[k] = ob + list(root.children)

mount, snow = material('mount', '#36415A', 1), material('snow', '#AEBBD0', 0.9)
for x, y, r, h in ((-420, 700, 280, 330), (-150, 820, 320, 430), (230, 760, 280, 370), (540, 560, 260, 300)):
    rad = [R.uniform(0.7, 1.15) for _ in range(11)]
    for m, f, z0 in ((mount, 1.0, 0), (snow, 0.34, 0.66)):
        b = bmesh.new()
        ring = [b.verts.new((x + math.cos(2 * PI * i / 11) * r * f * rad[i], y + math.sin(2 * PI * i / 11) * r * f * rad[i], h * z0 + (4 if z0 else 0))) for i in range(11)]
        tip = b.verts.new((x, y, h + (6 if z0 else 0)))
        for i in range(11):
            b.faces.new((ring[i], ring[(i + 1) % 11], tip))
        bm_obj(b, m)
for e, col, rot, ang in ((1.6, (1.0, 0.70, 0.50), (62, 0, -40), 3), (0.9, (0.55, 0.64, 0.9), (38, 0, 35), 20)):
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
SC.cycles.samples = int(arg('--samples', '16'))
SC.cycles.use_denoising = True
SC.cycles.max_bounces = 3
SC.render.threads_mode, SC.render.threads = 'FIXED', int(arg('--threads', '2'))
SC.view_settings.view_transform = 'Standard'
SC.view_settings.exposure = 0.7
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 960, 540, int(arg('--pct', '100'))
cd = bpy.data.cameras.new('c')
cam = add(bpy.data.objects.new('c', cd))
SC.camera = cam
cd.clip_end = 3000
for s in SHOTS:
    k, i = s.rsplit('_', 1)
    for q, root in MODELS.items():
        on = k in ('razem', q)
        for o in OWN[q]:
            o.hide_render = not on
        x, y, yaw = PLACE[q] if k == 'razem' else (0, 0, 0)
        root.location, root.rotation_euler = (x, y, 0), (0, 0, yaw)
    v = [float(t) for t in os.environ['CAM'].split(',')] if i == 'cam' else CAMS[k][int(i) - 1]
    cam.location, cd.lens = v[:3], v[6]
    cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler()
    SC.render.filepath = os.path.join(os.environ.get('OUT', HERE), 'v2_%s.png' % s)
    bpy.ops.render.render(write_still=True)
