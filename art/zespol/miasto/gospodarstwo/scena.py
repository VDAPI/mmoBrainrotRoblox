# Render scenes (executed by build.py inside its namespace): 1 farmyard, 2 cauldron, 3 water wheel.
ARGS = sys.argv[sys.argv.index('render') + 1:]
MT.update({'gT': ('g', 'x', '#40583A', 1, 0, 0, 1), 'gR': ('r', 'x', '#5F5242', 1, 0, 0, 1), 'gB': ('b', 'x', '#66625C', .95, 0, 0, 1),
           'gM': ('m', 'x', '#2C3448', 1, 0, 0, 1), 'gS': ('s', 'x', '#DCE5F0', .8, 0, 0, 1), 'gP': ('p', 'x', '#203C2A', .9, 0, 0, 1),
           'gW': ('w', 'x', '#17585F', .1, 0, 0, 1), 'gK': ('k', 'x', '#6E6A64', .95, 0, 0, 1), 'gK2': ('k2', 'x', '#57534E', .95, 0, 0, 1),
           'c1': ('c1', 'x', '#C99A7A', .8, 0, 0, 1), 'c2': ('c2', 'x', '#3D4C6E', .9, 0, 0, 1), 'c3': ('c3', 'x', '#2A2430', .9, 0, 0, 1)})


def glb(path, at, rot=0.0, scale=1.0, only=None, skip=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    e = bpy.data.objects.new('imp', None)
    bpy.context.scene.collection.objects.link(e)
    for o in new:
        if o.parent is None and not o.name.startswith('imp'):
            o.parent = e
            if only and o.name.split('.')[0] == only:
                o.location = (0, 0, 0)
    for o in new:
        root = o
        while root.parent and root.parent != e:
            root = root.parent
        if (only and root.name.split('.')[0] != only) or (skip and skip in o.name):
            for c in [o]:
                c.hide_render = True
    e.location, e.rotation_euler, e.scale = at, (0, 0, rot), (scale,) * 3


def person(x, y, z=0.0, rot=0.0):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z')
    for k, c, s in (('c3', (-.5, 0, 1), (.9, .9, 2)), ('c3', (.5, 0, 1), (.9, .9, 2)), ('c2', (0, 0, 3), (1.9, .95, 2)),
                    ('c2', (-1.4, 0, 3.05), (.8, .85, 1.9)), ('c2', (1.4, 0, 3.05), (.8, .85, 1.9)), ('c1', (0, 0, 4.55), (1.1, 1.1, 1.1))):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=s, verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.12, segments=1, affect='EDGES')
        put(k, bm, M @ Matrix.Translation(c))


def fence(pts):
    for a, b in zip(pts, pts[1:]):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        n = max(1, round((b - a).length / 4))
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            beam('bel', p + Vector((0, 0, -1)), p + Vector((R.uniform(-.1, .1), 0, 3.1)), .4, .4, ends=True)
        for z in (1.2, 2.4):
            beam('des', a + Vector((0, 0, z)), b + Vector((0, 0, z + .1)), .16, .4)


def ground(k='gT', y1=900):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=30, y_segments=30, size=300)
    for v in bm.verts:
        d = max(0, v.co.y - 40)
        v.co.z = -.35 + noise.noise(v.co * .02) * min(d * .15, 12) + d * .05
    put(k, bm)


def far(seed=3, pines=()):
    r = random.Random(seed)
    for x, y, rad, h in ((-300, 640, 230, 330), (-30, 760, 260, 430), (260, 680, 240, 360), (520, 560, 220, 300), (-560, 500, 230, 300)):
        lathe('gM', [(rad, -20), (rad * .55, h * .42), (rad * .22, h * .74)], 9, (x, y, 0), a0=r.random(), jit=.12)
        lathe('gS', [(rad * .235, h * .735), (rad * .1, h * .88), (0, h)], 9, (x, y, 0), a0=r.random(), jit=.1)
    for x, y, h in pines:
        rod('bel', (x, y, -1), (x, y, h * .3), h * .03, 5)
        for t, w in ((.15, .24), (.4, .19), (.65, .13)):
            lathe('gP', [(h * w, h * t), (0, h * (t + .38))], 7, (x, y, 0), a0=r.random(), jit=.06)


def scene():
    global T, R
    T, R = Thing('scena'), random.Random(2)
    return T


CARGS = {}


def scene1():
    b = BARN()
    b.finish(at=(-8, 1, 0), rot=math.radians(-34))
    glb(MIA + '/domy-rzemieslnikow/v3.glb', (17.5, 5, 0), rot=math.radians(-20), scale=1.3, only='city_cottage_02')
    s = scene()
    ground()
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in ((-90, -34, -.3), (90, -40, -.3), (90, -22, -.3), (14, -15, -.3), (-6, -12, -.3), (-90, -20, -.3))])
    put('gR', bm)
    fence([(-44, -4), (-34, -9), (-24, -13)])
    fence([(27, -11), (38, -9), (44, 4)])
    person(6.5, -10.5, -.3, -.4)
    far(pines=[(-34, 26, 26), (-26, 36, 30), (-42, 40, 32), (34, 34, 30), (44, 26, 24), (4, 48, 30), (58, 44, 34), (-60, 30, 28), (-8, 56, 34)])
    s.finish()


def scene2():
    POT().finish(at=(0, 0, 0))
    glb('/tmp/g/alch.glb', (14, 54, -.4), skip='AlchemyCauldron')
    s = scene()
    ground()
    bb('gB', -80, 80, -40, 15.5, -1, -.02)
    for i in range(70):       # paving: a few proud setts
        x, y = R.uniform(-18, 18), R.uniform(-13, 14)
        if math.hypot(x, y) > 6:
            box('gK' if i % 2 else 'gK2', (x, y, R.uniform(-.03, .03)), (R.uniform(1, 2), R.uniform(.8, 1.4), .12), rot=(0, 0, R.uniform(-.2, .2)))
    person(*((-6.6, -1.0, 0, -1.3) if VER == 'v1' else (9.0, -4.2, 0, 1.2) if VER == 'v3' else (7.4, -4.6, 0, 1.0)))
    far(pines=[(-52, 80, 34), (-60, 60, 28), (74, 80, 36)])
    s.finish()


def scene3():
    wheel().finish()
    s = scene()
    face('gW', [(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], (0, 0, 1))
    bb('gK2', 4.4, 60, -60, 60, -6, 11.0)          # quay wall, coursed
    r = random.Random(4)
    z = -1
    while z < 10.6:
        y = -40 + r.uniform(0, 2)
        while y < 40:
            w = r.uniform(1.6, 3.2)
            box(r.choice(('gK', 'gK2', 'gK')), (4.4, y + w / 2, z + .55), (.3, w - .12, .98), j=.04)
            y += w
        z += 1.1
    bb('gK', 4.0, 6, -60, 60, 11.0, 11.8)
    # the generator's mill race (city.forgeRace), its end moved over the landing box: see WPISY.md
    beam('mok', (1.2, 2.4, 13.75), (24, 3.6, 18.9), 2.6, .3, ends=True)
    for q in (-1, 1):
        beam('mok', (1.2, 2.4 + q * 1.15, 14.35), (24, 3.6 + q * 1.15, 19.5), .3, 1.2, ends=True)
    beam('wod', (1.0, 2.4, 14.2), (24, 3.6, 19.35), 2.0, .2, ends=True)
    face('wod', [(1.0, 1.5, 14.2), (1.0, 3.3, 14.2), (.7, 3.3, 13.0), (.7, 1.5, 13.0)], (-1, 0, 0))
    for x in (10, 18):
        for q in (-1, 1):
            beam('bel', (x, 2.9 + q * 1.1, 11), (x, 2.9 + q * 1.1, 15.6 + (x - 10) * .2), .5, .5)
    person(9, -7, 11, -1.2)
    bb('gT', -300, -70, -300, 300, -2, 1.5)
    far(pines=[(-100, 70, 30), (-84, 90, 34), (-120, 110, 40), (-90, 130, 34), (40, 70, 40)])
    s.finish()


#         camera, target, lens, sun azimuth, exposure, warm lights
CAMS = {1: ((6, -39, 5.6), (1, 0, 6.6), 27, -8, 1.2),
        2: ((-4.5, -16.5, 6.8), (1.6, 4, 4.9), 28, -42, 1.1),
        3: ((-18, -17.5, 7.0), (1.0, .5, 6.3), 30, -75, 1.3)}
WARM = {1: [((-13.5, -8, 6.5), 60), ((21, -6, 5), 60)], 2: [((0, -2.5, 1.6), 130), ((8, 30, 12), 500), ((-1.5, -.5, 8), 25)], 3: [((9, -8, 17), 160)]}
POTCAM = {'v1': ((-3.5, -15.5, 10.2), (1.7, 3, 4.0), 27), 'v2': ((-7.5, -15.5, 8.8), (1.0, 3, 4.4), 28),
          'v3': ((-3.0, -16.5, 9.6), (1.0, 3, 4.1), 28)}


def shoot(n):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '28'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.render.threads_mode, sc.render.threads = 'FIXED', int(os.environ.get('THREADS', '2'))
    sc.view_settings.view_transform = 'Standard'
    loc, tgt, lens, az, ex = CAMS[n]
    if n == 3 and VER == 'v3':          # more from the front: the water's tongues show
        loc, tgt = (-13.5, -20, 7.0), (.6, 0, 6.3)
    if n == 2 and VER in POTCAM:
        loc, tgt, lens = POTCAM[VER]
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        loc, tgt, lens = v[:3], v[3:6], v[6]
    sc.view_settings.exposure = float(os.environ.get('EXPO', ex))
    w = sc.world = bpy.data.worlds.new('w')
    w.use_nodes = True
    nt = w.node_tree
    tc, sep, ramp = (nt.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeValToRGB'))
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = .02, hexcol('#4A5878'), .55, hexcol('#1A2236')
    nt.links.new(ramp.outputs['Color'], nt.nodes['Background'].inputs['Color'])
    for en, col, ax, zz, ang in ((1.5, (1, .68, .48), 68, az, 3), (.8, (.55, .62, .85), 50, az + 85, 20)):
        d = bpy.data.lights.new('sun', 'SUN')
        d.energy, d.color, d.angle = en, col, math.radians(ang)
        o = bpy.data.objects.new('sun', d)
        sc.collection.objects.link(o)
        o.rotation_euler = (math.radians(ax), 0, math.radians(float(os.environ.get('SUNZ', zz)) if en > 1 else zz))
    for p, en in WARM[n]:
        d = bpy.data.lights.new('p', 'POINT')
        d.energy, d.color, d.shadow_soft_size = en, (1, .62, .32), .5
        o = bpy.data.objects.new('p', d)
        sc.collection.objects.link(o)
        o.location = p
    cd = bpy.data.cameras.new('c')
    cam = bpy.data.objects.new('c', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.lens, cd.clip_end = lens, 3000
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.environ.get('OUT') or os.path.join(HERE, '%s_%d.png' % (VER, n))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


shot = int(ARGS[0])          # one scene a run
(scene1, scene2, scene3)[shot - 1]()
shoot(shot)
