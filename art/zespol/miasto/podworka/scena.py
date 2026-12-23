# Render scenes, run by build.py: 1 farmyard with the R10 cottage and the R22 barn, 2 yard behind the tenements, 3 all pieces.
from mathutils import noise
MIA = os.path.dirname(HERE)
N = int(sys.argv[3])
for k, c in (('gT', '#40583A'), ('gR', '#5F5242'), ('gM', '#2C3448'), ('gS', '#DCE5F0'), ('gP', '#203C2A'), ('gK', '#6E6A64'), ('gK2', '#57534E'),
             ('gZ', '#4A3D2E'), ('c1', '#C99A7A'), ('c2', '#3D4C6E'), ('c3', '#2A2430'), ('cap', '#5E7A48'), ('blot', '#544838')):
    MT[k] = (k, 'x', c, .95)
K = kit()
rr = random.Random(5)


def glb(path, at, rot=0.0, scale=1.0, only=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MIA, path))
    new = [o for o in bpy.data.objects if o not in before]
    e = bpy.data.objects.new('imp', None)
    bpy.context.scene.collection.objects.link(e)
    for o in new:
        if o.parent is None:
            o.parent = e
            if only and o.name.split('.')[0] == only:
                o.location = (0, 0, 0)
    for o in new:
        root = o
        while root.parent and root.parent != e:
            root = root.parent
        if only and root.name.split('.')[0] != only:
            o.hide_render = True
    e.location, e.rotation_euler, e.scale = at, (0, 0, rot), (scale,) * 3


def T4(x, y, z=0.0, rot=0.0, s=(1, 1, 1)):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Diagonal((*s, 1))


def fence(kind, pts, gz=lambda x, y: 0):
    """TownGen/Parts.fence: spans of len / floor(len / 4), stretched, the last post alone."""
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, 0)), V((*b, 0))
        L = (b - a).length
        n = max(1, int(L / 4))
        yaw = math.atan2(b.y - a.y, b.x - a.x)
        for i in range(n):
            p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
            m = (p + q) / 2
            f = max(.6, min(1.6, L / n / 5.4))
            K['plot_%s_%s' % (kind, 'ab'[i % 2 if V3 and N > 2 else rr.random() < .45])].place(T4(m.x, m.y, (gz(p.x, p.y) + gz(q.x, q.y)) / 2, yaw, (f, 1, 1)))
        K['slupek'].place(T4(b.x, b.y, gz(b.x, b.y), yaw))


def person(x, y, z=0.0, rot=0.0):
    t = Thing('osoba%d' % len(bpy.data.objects), 1)
    t.M = T4(x, y, z, rot)
    for k, c, s in (('c3', (-.5, 0, 1), (.9, .9, 2)), ('c3', (.5, 0, 1), (.9, .9, 2)), ('c2', (0, 0, 3), (1.9, .95, 2)),
                    ('c2', (-1.4, 0, 3.05), (.8, .85, 1.9)), ('c2', (1.4, 0, 3.05), (.8, .85, 1.9)), ('c1', (0, 0, 4.55), (1.1, 1.1, 1.1))):
        t.box(k, c, s)
    t.M = None
    t.place()


def ground(S, k='gT', rise=40, wild=700):
    n = 44
    h = lambda x, y: -.02 + (noise.noise(V((x, y, 0)) * .02) * min(max(0, y - rise) * .15, 12) + max(0, y - rise) * .06)
    g = [[(x, y, h(x, y)) for x in [-300 + 600 * i / n for i in range(n + 1)]] for y in [-60 + 420 * (j / n) ** 1.6 for j in range(n + 1)]]
    for j in range(n):
        for i in range(n):
            S.poly(k, (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))


def grass(S, n, area, keep=lambda x, y: True, h=.5):
    for _ in range(n):
        x, y = S.u(area[0], area[1]), S.u(area[2], area[3])
        if keep(x, y):
            S.tuft((x, y, 0), 3, h * S.u(.6, 1.3), .12, .13)


def far(S, pines=()):
    for x, y, rad, h in ((-300, 640, 230, 330), (-30, 760, 260, 430), (260, 680, 240, 360), (520, 560, 220, 300), (-560, 500, 230, 300)):
        S.tube('gM', [(x, y, -20), (x, y, h * .42), (x, y, h * .74)], [rad, rad * .55, rad * .22], 9, S.r.random(), wob=.12, side=(1, 0, 0))
        S.tube('gS', [(x, y, h * .735), (x, y, h * .88), (x, y, h)], [rad * .235, rad * .1, 0], 9, S.r.random(), wob=.1, side=(1, 0, 0))
    for x, y, h in pines:
        S.tube('bel', [(x, y, -1), (x, y, h * .3)], [h * .03] * 2, 5)
        for q, w in ((.15, .24), (.4, .19), (.65, .13)):
            S.tube('gP', [(x, y, h * q), (x, y, h * (q + .38))], [h * w, 0], 7, S.r.random(), wob=.06, caps=(1, 0), side=(1, 0, 0))


def patch(S, k, pts, z):
    S.poly_to(k, [(x, y, z) for x, y in pts], (0, 0, 1))


def name(text, M):
    for turn in (0, pi):
        c = bpy.data.curves.new('n', 'FONT')
        c.font = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf')
        c.body, c.size, c.align_x, c.align_y = text, 1.15, 'CENTER', 'CENTER'
        o = bpy.data.objects.new('n', c)
        c.materials.append(material('blot2'))
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = M @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Translation((0, -.16, 6)) @ Matrix.Rotation(pi / 2, 4, 'X')


MT['blot2'] = ('napis', 'x', '#E8DCC0', .9)


def scene1():
    glb('gospodarstwo/v3_stodola.glb', (-13, 13, 0), math.radians(-28))
    glb('domy-rzemieslnikow/v3.glb', (17, 11, 0), math.radians(-22), 1.3, only='city_cottage_02')
    S = Thing('scena', 2)
    ground(S)
    patch(S, 'gR', ((-90, -26), (90, -30), (90, -17), (12, -12.5), (-8, -12), (-90, -14)), 0)
    patch(S, 'gZ', ((-9, -12.2), (1, -12.4), (5, -2), (8, 3), (-7, 5), (-8, -4)), .02)
    fence('zerdzie', [(-30, -4), (-22, -8.5), (-7.5, -10.5)])
    fence('zerdzie', [(1.5, -10.8), (14, -9.5), (27, -7)])
    fence('wiklina', [(8.5, 1.5), (9.5, -9.4)])
    fence('deski', [(-6.5, 21), (8, 21), (9, 14)])
    K['woz'].place(T4(-2.0, -2.8, 0, .95))
    K['stog'].place(T4(4.6, 1.8, 0, .4))
    K['drewno'].place(T4(-13.4, -1.6, 0, -.49))
    M = T4(-10.2, -14.2, 0, .1)
    for i in range(7):      # cabbages behind the wattle
        for j in range(3):
            S.rock('cap', (11.6 + j * 2 + i * .1, -7.6 + i * 1.35, .15), (.42, .42, .4))
    person(-7.6, -6.6, 0, -.6)
    grass(S, 420, (-32, 30, -13, 4), lambda x, y: not (-8.5 < x < 6 and y > -13) and y > -11.8)
    grass(S, 80, (-10, 9, -10, 6))
    far(S, [(-40, 34, 26), (-30, 44, 30), (-50, 48, 32), (36, 40, 30), (46, 32, 24), (6, 52, 30), (60, 50, 34), (-66, 36, 28), (-4, 60, 34)])
    S.place()


def scene2():
    glb('kamienice/v3.glb', (-8.5, 22, 0), pi, only='city_townhouse_2f')
    glb('kamienice/v3.glb', (3.5, 22, 0), pi, only='city_townhouse_3f')
    glb('kamienice/v3.glb', (13.5, 22, 0), pi, only='city_townhouse_narrow')
    S = Thing('scena', 3)
    ground(S)
    patch(S, 'gK2', ((-90, -14), (90, -14), (90, -8.4), (-90, -8.4)), 0)
    for i in range(90):
        S.box('gK' if i % 2 else 'gK2', (S.u(-24, 24), S.u(-13.6, -8.8), S.u(-.02, .02)), (S.u(1, 2), S.u(.8, 1.3), .12), rot=(0, 0, S.u(-.1, .1)), drop='b')
    patch(S, 'gZ', ((-8, -8.4), (4, -8.4), (6, 13), (-9, 13)), .01)
    fence('deski', [(-19, -7.4), (-6, -7.4)])
    fence('deski', [(.5, -7.4), (17.5, -7.4), (18, 13)])
    fence('wiklina', [(6.2, 12.5), (6.2, 1.2), (17, 1.0)])
    fence('zerdzie', [(-14.5, 13), (-15, -6.5)])
    K['drewno'].place(T4(-8.6, 11.9, 0, 0))
    K['woz'].place(T4(-9.5, 1.6, 0, 2.5))
    K['stog'].place(T4(12.6, -3.0, 0, 1.2, (.9,) * 3))
    M = T4(8.6, -9.4, 0, .1)
    K['drogowskaz'].place(M)
    name('Rynek', M)
    for i in range(4):
        for j in range(5):
            S.rock('cap', (8 + j * 1.9, 3.4 + i * 2.1, .15), (.45, .45, .42))
    person(-3.6, 2.4, 0, .7)
    grass(S, 260, (-24, 18, -8, 13), lambda x, y: not (-8 < x < 5.5))
    grass(S, 40, (-8, 6, -8, 13))
    far(S, [(-40, 40, 30), (-30, 50, 34), (34, 44, 32), (44, 36, 26)])
    S.place()


def scene3():
    S = Thing('scena', 4)
    ground(S, rise=30)
    for kind, x in (('zerdzie', -14.6), ('deski', -4.5), ('wiklina', 5.6)):
        fence(kind, [(x, -4.6), (x + 9, -4.6)])
    K['woz'].place(T4(-10.6, 4.2, 0, .95))
    K['drewno'].place(T4(-3.4, 2.6, 0, -.3))
    K['stog'].place(T4(3.0, 3.2, 0, 1.2))
    M = T4(11.0, 3.0, 0, -.2)
    K['drogowskaz'].place(M)
    name('Rynek', M)
    person(6.7, 4.2, 0, .3)
    grass(S, 160, (-24, 24, -9, 12), h=.35)
    far(S, [(-44, 50, 30), (-30, 60, 34), (0, 66, 32), (34, 56, 32), (48, 46, 26)])
    S.place()


def scene4():       # close-ups of the three fences
    S = Thing('scena', 4)
    ground(S, rise=30)
    for kind, y in (('zerdzie', 8), ('deski', 4), ('wiklina', 0)):
        fence(kind, [(-7.4 - y * .3, y), (7.4 + y * .3, y)], None or (lambda q, w: 0))
    S.place()


CAMS = {1: ((1.5, -25.5, 6.0), (.4, 0, 4.2), 27, -25, 1.15), 2: ((-1.5, -28.5, 7.0), (0.2, 0, 4.9), 28, -20, 1.15),
        3: ((0, -25, 9.5), (0, 0, 2.9), 29, -30, 1.45), 4: ((-3, -9, 5.5), (0, 3, 1.2), 26, -30, 1.2)}
WARM = {1: [((-8, 2, 6.5), 70), ((14, 2, 5), 70)], 2: [((-3, 11, 6), 130), ((9, 11, 6), 60)], 3: [], 4: []}


def shoot(n):
    sc = bpy.context.scene
    E = os.environ.get
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = int(E('SAMPLES', '28')), True, 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(E('PCT', '100'))
    sc.render.threads_mode, sc.render.threads = 'FIXED', int(E('THREADS', '2'))
    sc.view_settings.view_transform = 'Standard'
    loc, tgt, lens, az, ex = CAMS[n]
    if E('CAM'):
        v = [float(q) for q in E('CAM').split(',')]
        loc, tgt, lens = v[:3], v[3:6], v[6]
    sc.view_settings.exposure = ex
    w = sc.world = bpy.data.worlds.new('w')
    w.use_nodes = True
    nt = w.node_tree
    tc, sep, ramp = (nt.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeValToRGB'))
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = .02, hexcol('#4A5878'), .55, hexcol('#1A2236')
    nt.links.new(ramp.outputs['Color'], nt.nodes['Background'].inputs['Color'])
    for en, col, ax, zz, ang in ((1.6, (1, .7, .5), 64, az, 3), (.8, (.55, .62, .85), 50, az + 85, 20)):
        d = bpy.data.lights.new('sun', 'SUN')
        d.energy, d.color, d.angle = en, col, math.radians(ang)
        o = bpy.data.objects.new('sun', d)
        sc.collection.objects.link(o)
        o.rotation_euler = (math.radians(ax), 0, math.radians(zz))
    for p, en in WARM[n]:
        d = bpy.data.lights.new('p', 'POINT')
        d.energy, d.color, d.shadow_soft_size = en * 3, (1, .62, .32), .5
        o = bpy.data.objects.new('p', d)
        sc.collection.objects.link(o)
        o.location = p
    cd = bpy.data.cameras.new('c')
    cam = bpy.data.objects.new('c', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.lens, cd.clip_end = lens, 3000
    cam.location = loc
    cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = E('OUT') or os.path.join(HERE, '%s_%d.png' % (VER, n))
    bpy.ops.render.render(write_still=True)


(scene1, scene2, scene3, scene4)[N - 1]()
shoot(N)
