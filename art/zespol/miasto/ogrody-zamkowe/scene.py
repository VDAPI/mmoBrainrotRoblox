"""Renders for ogrody-zamkowe: python3 scene.py <ver 1-3> <shots: 1,2,3,z:<model>> [pct] [samples] [outdir]
1 formal garden (R11 hedges, R10-R12 bench) from the player's eyes, 2 vineyard and herbs by the R10 cottage,
3 everything in a row, z:<model> close-ups (front and the other side)."""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, noise
import build as B

HERE = B.HERE
ver, shots = int(sys.argv[1]), sys.argv[2].split(',')
pct = int(sys.argv[3]) if len(sys.argv) > 3 else 100
spp = int(sys.argv[4]) if len(sys.argv) > 4 else 28
out = sys.argv[5] if len(sys.argv) > 5 else HERE
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection
R = random.Random(5)
res = B.build(ver)
for p, obs, _ in res.values():
    p.hide_render = True
    for o in obs:
        o.hide_render = True
EXTRA = []


def inst(name, x, y, rz=0, sx=1, z=0):
    par = bpy.data.objects.new('i', None)
    col.objects.link(par)
    par.location, par.rotation_euler, par.scale = (x, y, z), (0, 0, math.radians(rz)), (sx, 1, 1)
    EXTRA.append(par)
    for o in res[name][1]:
        d = bpy.data.objects.new('i', o.data)
        d.parent = par
        col.objects.link(d)
        EXTRA.append(d)


LIB = {}


def glb(path, x, y, rz=0, node=None, sx=1, z=0):
    key = (path, node)
    if key not in LIB:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', path))
        new = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        root = next((o for o in new if o.name.startswith(node)), None) if node else None
        inv = root.matrix_world.inverted() if root else None
        keep = [(o.data, (inv @ o.matrix_world) if inv else o.matrix_world.copy()) for o in new if o.type == 'MESH' and
                (not node or o.parent == root)]
        for o in new:
            bpy.data.objects.remove(o)
        LIB[key] = keep
        for me, _ in keep:          # hundreds of lit panes would drown the sun in the light sampling
            for m in me.materials:
                m.cycles.emission_sampling = 'NONE'
    par = bpy.data.objects.new('g', None)
    col.objects.link(par)
    par.location, par.rotation_euler, par.scale = (x, y, z), (0, 0, math.radians(rz)), (sx, 1, 1)
    EXTRA.append(par)
    for me, mw in LIB[key]:
        d = bpy.data.objects.new('g', me)
        d.parent = par
        d.matrix_local = mw
        col.objects.link(d)
        EXTRA.append(d)


def fm(name, hx, ro=.95, emit=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*B.srgb(hx), 1)
    b.inputs['Roughness'].default_value = ro
    if emit:
        b.inputs['Emission Color'].default_value = (*B.srgb(hx), 1)
        b.inputs['Emission Strength'].default_value = emit
    return m


def mesh(bm, m, keep=False):
    me = bpy.data.meshes.new('m')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new('m', me)
    col.objects.link(o)
    if not keep:
        EXTRA.append(o)
    return o


def cube(m, c, s, rz=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    o = mesh(bm, m)
    o.location, o.scale, o.rotation_euler = c, s, (0, 0, rz)


GRASS, PATH, SKIN, CLOTH, HAIR = (fm('grass', '#4B5F3A'), fm('path', '#7C7364'), fm('skin', '#C79A78'),
                                  fm('cloth', '#39496A'), fm('hair', '#3B2A1F'))
WALLM, BEAMM, STONEM, ROOFM, WIN = (fm('wall', '#B8AF9D'), fm('beam', '#3B2A1F'), fm('stone', '#7E7C78'),
                                    fm('roof', '#343B47'), fm('win', '#FFB35C', .5, 3.2))


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def hills():
    bm = bmesh.new()
    n, s = 70, 7
    g = {}
    for a in range(n + 1):
        for b in range(n + 1):
            x, y = (a - n / 2) * s, (b - n / 2) * s + 60
            h = smooth(115, 230, math.hypot(x, y)) * (14 + 14 * noise.noise(Vector((x * .014, y * .014, 3))))
            g[a, b] = bm.verts.new((x, y, h - .02))
    for a in range(n):
        for b in range(n):
            bm.faces.new((g[a, b], g[a + 1, b], g[a + 1, b + 1], g[a, b + 1]))
    m = GRASS
    nt = m.node_tree
    nz, rp = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeValToRGB')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz.inputs['Scale'].default_value = .6
    nz.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], rp.inputs['Fac'])
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .35, .7
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (*B.srgb('#3F4E30'), 1), (*B.srgb('#506640'), 1)
    nt.links.new(rp.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    mesh(bm, m, True)
    pk, sn = fm('peak', '#4A5874'), fm('snow', '#C9D3E2')
    for k in range(9):
        a = math.radians(-80 + k * 20 + R.uniform(-6, 6))
        d, h = R.uniform(420, 540), R.uniform(190, 310)
        for m, r0, hh, dz in ((pk, h * .85, h, h / 2 - 20), (sn, h * .26, h * .3, h * .85 - 20)):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=False, segments=7, radius1=r0, radius2=0, depth=hh)
            o = mesh(bm, m, True)
            o.location = (d * math.sin(a), d * math.cos(a), dz)


def path(x0, x1, y0, y1, z=.015):
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))])
    mesh(bm, PATH)


def disc(x, y, r):
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=28, radius=r)
    mesh(bm, PATH).location = (x, y, .02)


def man(x, y, rz=0):
    """5 studs tall."""
    c, s = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    P = lambda a, b: (x + a * c - b * s, y + a * s + b * c)
    r = math.radians(rz)
    for a, z, d, m in ((-.32, 1.0, (.55, .6, 2.0), HAIR), (.32, 1.0, (.55, .6, 2.0), HAIR), (0, 2.8, (1.3, .7, 1.7), CLOTH),
                       (-.88, 2.75, (.42, .5, 1.75), CLOTH), (.88, 2.75, (.42, .5, 1.75), CLOTH),
                       (0, 4.25, (.95, .9, 1.0), SKIN), (0, 4.75, (1.05, 1.0, .5), HAIR)):
        cube(m, (*P(a, 0), z), d, r)


def castle(y, x0, n):
    """Backdrop: the upper town's stone houses with lit windows."""
    for k in range(n):
        w, h = 13, 15 + 4 * (k % 3)
        x = x0 + k * 14.5
        cube(STONEM, (x, y, 3), (w + .4, 11, 6))
        cube(WALLM, (x, y, 6 + (h - 6) / 2), (w, 10.6, h - 6))
        for q in range(5):
            cube(BEAMM, (x - w / 2 + .3 + q * (w - .6) / 4, y - 5.35, 6 + (h - 6) / 2), (.45, .3, h - 6))
        for z in (6.1, h - .2):
            cube(BEAMM, (x, y - 5.35, z), (w, .34, .5))
        for q in range(4):
            for z in (2.9, 8.6):
                if (q * 3 + k * 5 + int(z)) % 5 < 3:
                    cube(WIN, (x - w / 2 + .3 + (q + .5) * (w - .6) / 4, y - (5.52 if z < 5 else 5.36), z), (1.3, .12, 2.2))
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in ((-w / 2 - .6, -6.6, h), (w / 2 + .6, -6.6, h), (w / 2 + .6, 6.6, h),
                                       (-w / 2 - .6, 6.6, h), (-w / 2 - .6, 0, h + 9), (w / 2 + .6, 0, h + 9))]
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)):
            bm.faces.new([v[i] for i in f])
        mesh(bm, ROOFM).location = (x, y, 0)


def light(kind, loc, e, c, rot=(0, 0, 0), size=.6, keep=False):
    l = bpy.data.lights.new('l', kind)
    l.energy, l.color = e, c
    if kind == 'SUN':
        l.angle = math.radians(4)
    else:
        l.shadow_soft_size = size
    o = bpy.data.objects.new('l', l)
    o.location, o.rotation_euler = loc, [math.radians(a) for a in rot]
    col.objects.link(o)
    if not keep:
        EXTRA.append(o)


def clear():
    for o in EXTRA:
        bpy.data.objects.remove(o)
    EXTRA.clear()


hills()
light('SUN', (0, 0, 60), 2.2, (1, .8, .66), (62, 0, -48), keep=True)
light('SUN', (0, 0, 60), 1.0, (.55, .65, .95), (40, 0, 130), keep=True)
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
nt = w.node_tree
tc, sp, rp = (nt.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeValToRGB'))
nt.links.new(tc.outputs['Generated'], sp.inputs[0])
nt.links.new(sp.outputs['Z'], rp.inputs[0])
e = rp.color_ramp.elements
e[0].color, e[1].color, e[1].position = (*B.srgb('#6B7596'), 1), (*B.srgb('#1D2742'), 1), .5
e.new(.1).color = (*B.srgb('#53618A'), 1)
nt.links.new(rp.outputs[0], nt.nodes['Background'].inputs[0])
nt.nodes['Background'].inputs[1].default_value = 1.15

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = spp
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3
sc.cycles.diffuse_bounces = 2
sc.render.threads_mode = 'FIXED'
sc.render.threads = 2
sc.render.resolution_percentage = pct
sc.view_settings.view_transform = 'Standard'
sc.view_settings.exposure = .88
cd = bpy.data.cameras.new('c')
cam = bpy.data.objects.new('c', cd)
cd.clip_end = 3000
col.objects.link(cam)
sc.camera = cam


def shot(fn, loc, tgt, lens, res_=(1280, 800)):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = res_
    sc.render.filepath = os.path.join(out, fn)
    bpy.ops.render.render(write_still=True)
    print('RENDER', fn)


WARM = (1, .72, .42)
if os.environ.get('BACK'):          # wrong-way faces (culled in Roblox) glow red
    for m in B.MATS.values():
        nt = m.node_tree
        g, mx, em = (nt.nodes.new(k) for k in ('ShaderNodeNewGeometry', 'ShaderNodeMixShader', 'ShaderNodeEmission'))
        em.inputs[0].default_value = (1, 0, 0, 1)
        em.inputs[1].default_value = 1.2
        lp, mu = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeMath')
        mu.operation = 'MULTIPLY'       # seen by the camera only: no red bounce on the neighbours
        nt.links.new(g.outputs['Backfacing'], mu.inputs[0])
        nt.links.new(lp.outputs['Is Camera Ray'], mu.inputs[1])
        nt.links.new(mu.outputs[0], mx.inputs[0])
        nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs[0])
HEDGE, BENCH = 'ogrody/v5_zywoplot.glb', 'meble-ulic/v3_lawka.glb'
for s in shots:
    if s == '1':
        for k in range(4):
            glb(HEDGE, -12 + 8 * k, 13)
        for sx in (-1, 1):
            for k in range(3):
                glb(HEDGE, sx * 16, 9 - 8 * k, 90)
        disc(0, 0, 5.6)
        path(-1.8, 1.8, -30, -4)
        path(-14, 14, -1.5, 1.5)
        inst('posag', 0, 0)
        glb(BENCH, 5.6, 1.2, -90)
        glb(BENCH, -5.6, 1.2, 90)
        for x, y, n in ((-9.5, 6.5, 'krzew_b'), (9.5, 6.5, 'krzew_b'), (-5.9, -6.6, 'krzew_a'), (10.2, -2.2, 'krzew_a'),
                        (-4.6, 8.6, 'krzew_a'), (4.6, 8.6, 'krzew_a')):
            inst(n, x, y, R.uniform(0, 90))
        inst('zegar', 5.8, -6.6, 0)
        man(-3.3, 2.6, 200)
        if ver < 3:
            castle(86, -87, 13)
            for x in (-50, -30, -10, 10, 30, 50):
                light('POINT', (x, 74, 4), 1100, WARM, size=1.5)
        else:                       # the real R10 houses across the street
            path(-70, 70, 38, 48)
            for n, x, a in (('city_townhouse_3f', -22, 5), ('city_townhouse_2f', 1, -2), ('city_townhouse_narrow', 22, -5)):
                glb('kamienice/v3.glb', x, 60 - abs(x) * .05, a, n)
                light('POINT', (x + 3, 42, 6), 480, WARM, size=1.5)
        light('POINT', (-9, -11, 7), 320, WARM, size=1.5)
        shot(f'v{ver}_1.png', (1.0, -19.5, 6.4), (.9, 0, 3.3), 26)
    elif s == '2':
        glb('domy-rzemieslnikow/v3.glb', -8, 9, 12, 'city_cottage_02')
        for r in range(4):
            for k in range(3):
                inst('winorosl', 3 + 6 * k, 1 + 4 * r)
        path(-12, 24, -5.2, -1.6)
        for x, y, a in ((-9.6, -.2, 0), (-3.6, -.4, 0), (-6.6, -7.2, 0), (-.4, -7.2, 0), (5.8, -7.4, 0)):
            inst('rabata', x, y, a)
        man(3.2, -2.9, 200)
        light('POINT', (-8, -.5, 6), 260, WARM, size=1.2)
        light('POINT', (4, -11, 7), 420, WARM, size=1.5)
        shot(f'v{ver}_2.png', (-3.5, -17.5, 8.2), (1.2, 0, 2.6), 25)
    elif s == '3':
        for k in range(4):
            glb(HEDGE, -12 + 8 * k, 7.5)
        path(-40, 40, -60, 5)
        for n, x, y, a in (('krzew_b', -6.4, 1.9, 0), ('posag', -2.6, 1.2, 0), ('winorosl', 4.0, 1.8, 0),
                           ('krzew_a', -8.3, -2.6, 20), ('zegar', -4.1, -4.0, -8), ('rabata', 1.2, -3.6, 6)):
            inst(n, x, y, a)
        man(7.6, -.9, 150)
        light('POINT', (-6, -12, 8), 480, WARM, size=2)
        light('POINT', (7, -11, 8), 420, WARM, size=2)
        shot(f'v{ver}_3.png', (-.6, -17.5, 8.0), (-.8, 0, 2.3), 27)
    elif s[0] == 'z':
        n = s[2:]
        t, lo, hi = res[n][2]
        inst(n, 0, 0)
        light('POINT', (-5, -8, 7), 350, WARM, size=1.5)
        c = Vector((0, 0, (hi.z) / 2))
        d = max(hi.z, (hi.x - lo.x)) * 1.55 + 1
        for tag, v in (('a', (.45, -1, .35)), ('b', (-.75, .8, .5)), ('c', (0, -1, .02)), ('d', (.02, -.25, 1.2))):
            shot(f'v{ver}_z_{n}_{tag}.png', c + Vector(v).normalized() * d * 1.15, c, 40, (480, 480))
    clear()
