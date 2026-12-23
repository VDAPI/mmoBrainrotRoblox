"""Render scenes of miasto.drzewa-miejskie (never exported). python3 scene.py v1 1,2,3 [samples] [percent]
1 street with trees, three R10 houses; 2 willows over the canal; 3 every model in a row. Helpers from miasto.cmentarz."""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix, noise
from build import srgb, NAMES, HERE

ART = os.path.dirname(HERE)
OUT = '/tmp/drz'


def flat(name, hexc, rough=0.95, emit=None, es=0.0, nz=None, hex2=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    p.inputs['Roughness'].default_value = rough
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        p.inputs['Emission Strength'].default_value = es
    if nz:
        tc, nn, ramp = (nt.nodes.new('ShaderNode' + k) for k in ('TexCoord', 'TexNoise', 'ValToRGB'))
        nn.inputs['Scale'].default_value = nz
        nn.inputs['Detail'].default_value = 5
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = 0.38, (*srgb(hex2), 1)
        e[1].position, e[1].color = 0.66, (*srgb(hexc), 1)
        nt.links.new(tc.outputs['Object'], nn.inputs['Vector'])
        nt.links.new(nn.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    return m


def mesh(bm, m, name='r', loc=(0, 0, 0), rot=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, (0, 0, rot)
    return ob


def rbox(bm, c, s):
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(s), verts=r['verts'])
    bmesh.ops.translate(bm, vec=Vector(c), verts=r['verts'])


def lamp(kind, loc, energy, color, rot=None, size=0.5):
    ld = bpy.data.lights.new('L', kind)
    ld.energy, ld.color = energy, color
    if kind == 'SUN':
        ld.angle = math.radians(3)
    else:
        ld.shadow_soft_size = size
    ob = bpy.data.objects.new('L', ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    if rot:
        ob.rotation_euler = rot


def glb(path):
    """{root name: [(mesh, matrix relative to the root)]}"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()
    out = {}
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type != 'MESH':
            continue
        r = o
        while r.parent:
            r = r.parent
        out.setdefault(r.name.split('.')[0], []).append((o.data, r.matrix_world.inverted() @ o.matrix_world))
        for m in o.data.materials:
            nt = m.node_tree
            if '__Neon' in o.name or 'Neon' in m.name:
                p = nt.nodes['Principled BSDF']
                p.inputs['Emission Color'].default_value = (*srgb('#FFB35C'), 1)
                p.inputs['Emission Strength'].default_value = 1.6
            if os.environ.get('BF') and not m.get('bf'):    # check: back faces in magenta (Roblox does not draw them)
                m['bf'] = 1
                m.use_backface_culling = False
                gm, em, mi = (nt.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'Emission', 'MixShader'))
                em.inputs['Color'].default_value = (1, 0, 1, 1)
                nt.links.new(gm.outputs['Backfacing'], mi.inputs[0])
                nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mi.inputs[1])
                nt.links.new(em.outputs[0], mi.inputs[2])
                nt.links.new(mi.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    for o in new:
        bpy.data.objects.remove(o)
    return out


def put(parts, x, y, yaw=0.0, s=1.0, z=0.0):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Scale(s, 4)
    for me, m in parts:
        n = bpy.data.objects.new('i', me)
        n.matrix_world = M @ m
        bpy.context.scene.collection.objects.link(n)


def trees(ver):
    return {n: glb(os.path.join(HERE, f'{ver}_{n}.glb'))['drz_' + n] for n in NAMES}


def person(x, y, yaw=0.0, z=0.0, coat='#1E2A44'):
    for c, parts in ((coat, (((0, 0, 2.9), (1.8, 0.95, 1.8)),)), ('#3B2F28', (((-0.45, 0, 1), (0.8, 0.85, 2)), ((0.45, 0, 1), (0.8, 0.85, 2)))), ('#B99A80', (((0, 0, 4.35), (0.95, 0.95, 1.0)),)), ('#33241B', (((0, 0.08, 4.8), (1.05, 1.0, 0.4)),))):
        b = bmesh.new()
        for p, s in parts:
            rbox(b, p, s)
        mesh(b, flat('p', c), 'npc', (x, y, z), yaw)


def quad(x0, x1, y0, y1, z, m):
    b = bmesh.new()
    b.faces.new([b.verts.new(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))])
    mesh(b, m, 'q')


def tufts(rr, rects, n, z=0.0):
    b = bmesh.new()
    for _ in range(n):
        x0, x1, y0, y1 = rr.choice(rects)
        x, y = rr.uniform(x0, x1), rr.uniform(y0, y1)
        for k in range(3):
            a, h = rr.uniform(0, 6.28), rr.uniform(0.25, 0.65)
            p = Vector((x + rr.uniform(-0.2, 0.2), y + rr.uniform(-0.2, 0.2), z - 0.02))
            s = Vector((math.cos(a), math.sin(a), 0)) * 0.08
            b.faces.new([b.verts.new(v) for v in (p - s, p + s, p + Vector((rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), h)))])
    mesh(b, flat('tuft', '#4F6B3C'), 'tufts')


def stones(rr, x0, x1, y, z, h, m, d=0.9):
    """row of kerb / coping stones along x"""
    b = bmesh.new()
    x = x0
    while x < x1:
        w = rr.uniform(1.6, 2.8)
        rbox(b, (x + w / 2, y + rr.uniform(-0.04, 0.04), z - h / 2 + rr.uniform(-0.03, 0.03)), (w - 0.07, d, h))
        x += w
    mesh(b, m, 'stones')


def peaks(rr):
    peak, snow = flat('peak', '#46536E'), flat('snow', '#C2CCDB', 0.8)
    for k in range(24):
        a, dd, h = math.radians(k * 15 + rr.uniform(-5, 5)), rr.uniform(420, 540), rr.uniform(120, 190)
        for m, r0, dz, hh in ((peak, h * 0.85, h / 2 - 30, h), (snow, h * 0.262, h - 30 - h * 0.15, h * 0.302)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=False, segments=7, radius1=r0, radius2=0.0, depth=hh)
            mesh(b, m, 'peak', (dd * math.sin(a), dd * math.cos(a), dz))


def setup(samples, pct, sun, exposure):
    sc = bpy.context.scene
    lamp('SUN', (0, 0, 60), 2.0, (1.0, 0.76, 0.6), rot=sun)
    lamp('SUN', (0, 0, 60), 0.8, (0.55, 0.64, 0.92), rot=(math.radians(38), 0, math.radians(25)))
    w = bpy.data.worlds.new('sky')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    tc, sx, rw = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sx.inputs['Vector'])
    e = rw.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*srgb('#6A6684'), 1)
    e[1].position, e[1].color = 0.5, (*srgb('#1A2340'), 1)
    e.new(0.1).color = (*srgb('#7A728A'), 1)
    e.new(0.25).color = (*srgb('#3C4668'), 1)
    nt.links.new(sx.outputs['Z'], rw.inputs['Fac'])
    nt.links.new(rw.outputs['Color'], nt.nodes['Background'].inputs['Color'])
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.samples, c.use_adaptive_sampling, c.max_bounces, c.diffuse_bounces, c.glossy_bounces = samples, True, 4, 2, 2
    c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
    sc.render.threads_mode, sc.render.threads = 'FIXED', 2
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, pct
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = exposure
    cd = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cd)
    sc.collection.objects.link(cam)
    sc.camera, cd.clip_end = cam, 3000
    return sc, cam, cd


def shoot(S, loc, tgt, lens, path):
    sc, cam, cd = S
    cam.location, cd.lens = loc, lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RENDER', path)


def grass():
    return flat('grass', '#4E6B3E', nz=0.35, hex2='#38532F')


def warm(x, y, z, e=160):
    lamp('POINT', (x, y, z), e, (1.0, 0.66, 0.36), size=0.4)


def houses():
    return {**glb(os.path.join(ART, 'kamienice', 'v3.glb')), **glb(os.path.join(ART, 'domy-rzemieslnikow', 'v3.glb'))}


def scene1(ver, rr):
    """Street along x; houses behind a green strip, an orchard corner on the right."""
    T, H = trees(ver), houses()
    quad(-300, 300, -300, 300, -0.12, grass())
    quad(-120, 120, -9, 5, 0, flat('street', '#7A756F', nz=2.6, hex2='#5C5752'))
    kerb = flat('kerb', '#8A867F', nz=0.7, hex2='#65625D')
    stones(rr, -90, 90, 5.4, 0.22, 0.5, kerb)
    stones(rr, -90, 90, -9.4, 0.22, 0.5, kerb)
    for n, x, y, r in (('city_townhouse_3f', -15, 23, 2), ('city_townhouse_2f', 3.5, 24, -2), ('city_workshop_02', 23, 24, 0),
                       ('city_townhouse_narrow', -34, 24, 1), ('city_townhouse_2f', 47, 25, 0), ('city_cottage_02', -50, 25, 2)):
        put(H[n], x, y, r)
        warm(x + 1.5, y - 11.5, 7.5, 130)
        quad(x - 2, x + 2, 5.8, y - 9, -0.06, flat('path', '#6E6860', nz=1.4, hex2='#514B45'))
    for n, x, y, r, s in (('dab_a', -24.5, 10.5, 20, 1), ('brzoza', -8, 10.5, 60, 1), ('dab_b', 12.0, 10.5, 200, 0.95), ('jablon_b', 30.5, 11, 0, 1), ('dab_a', 40, 11, 170, 0.95),
                          ('jablon_b', -38, 10.5, 120, 1), ('brzoza', -47, 11, 0, 1), ('dab_b', -60, 11, 80, 1), ('dab_a', -4, -15.5, 75, 1), ('brzoza', -17, -14.5, 10, 0.95), ('dab_b', -31, -15, 0, 1),
                          ('jablon_b', -43, -14.5, 90, 1), ('dab_a', -56, -15.5, 10, 1), ('brzoza', 12, 41, 0, 1.1), ('dab_a', -23.5, 42, 0, 1.2)):
        put(T[n], x, y, r, s, -0.1)
    for n, x, y, r, s in (('krzak_a', -19.0, 12.5, 0, 1), ('krzak_b', -12.4, 8.2, 40, 1), ('krzak_a', -3.4, 12.6, 120, .9), ('krzak_b', 0.2, 10.8, 200, 1), ('krzak_b', 7.6, 11.0, 90, 1), ('krzak_a', 16.4, 11.8, 240, 1),
                          ('krzak_b', 19.5, 9.0, 10, 1), ('krzak_a', 27.5, 9.5, 60, 1.05), ('krzak_a', -32, 10, 60, 1.05), ('krzak_b', -10.8, -12.6, 10, 1), ('krzak_a', -23, -12.8, 10, 1), ('krzak_b', -36.5, -12.8, 10, 1), ('krzak_a', 2.6, -12.4, 100, 1)):
        put(T[n], x, y, r, s, -0.1)
    tufts(rr, [(-60, 60, 6.2, 13), (-60, 60, -20, -10.2)], 700, -0.1)
    person(-6.5, -1.0, 2.0)
    person(-27, 1.5, 0.9, coat='#5A3A30')
    peaks(rr)
    S = setup(SAMPLES, PCT, (math.radians(55), 0, math.radians(-40)), 0.62)
    shoot(S, (24.5, -10.0, 7.0), (-13.5, 5.6, 7.0), 23, f'{DST}/{ver}_1.png')


def scene2(ver, rr):
    """Canal along x between stone quay walls; willows lean over it."""
    T, H = trees(ver), houses()
    B = list(glb(os.path.join(ART, 'nabrzeze', 'v7_lodz.glb')).values())[0]
    g = grass()
    quad(-300, 300, 9, 300, 0, g)
    quad(-300, 300, -300, -13, 0, g)
    wat = flat('water', '#17464E', 0.1)
    nt = wat.node_tree
    nn, bp, tc = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeBump'), nt.nodes.new('ShaderNodeTexCoord')
    nn.inputs['Scale'].default_value, nn.inputs['Detail'].default_value = 0.6, 3
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.25, 0.25
    nt.links.new(tc.outputs['Object'], nn.inputs['Vector'])
    nt.links.new(nn.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
    quad(-300, 300, -13, 9, -3.2, wat)
    st = [flat('st%d' % i, c, nz=0.9, hex2=d) for i, (c, d) in enumerate((('#7E7B76', '#5E5C59'), ('#6C6965', '#4F4D4A'), ('#55544F', '#3F4540')))]
    for y, s in ((9, 1), (-13, -1)):
        b = bmesh.new()
        rbox(b, (0, y + s * 0.6, -1.9), (600, 1.0, 3.6))
        mesh(b, flat('core', '#2E2D2B'), 'core')
        for k, (z, m) in enumerate(((0.12, 0), (-0.9, 1), (-1.9, 0), (-2.8, 2))):
            stones(rr, -70, 70, y + s * (0.3 if k else 0.1), z, 1.05 if k else 1.0, st[m], 0.9)
    quad(-300, 300, 18.5, 26.5, 0.03, flat('street', '#7A756F', nz=2.6, hex2='#5C5752'))
    for n, x, y, r in (('city_cottage_02', -33, 35, 0), ('city_townhouse_3f', -15.5, 38, 2), ('city_townhouse_narrow', -2, 38, -2), ('city_workshop_02', 14, 36.5, 0), ('city_townhouse_2f', 33, 38, 0)):
        put(H[n], x, y, r)
        warm(x + 1.5, y - 11.5, 7.5, 130)
    for x, y, r, s in ((-13.5, 11.2, 0, 1.05), (6.5, 11.0, 35, 0.92), (24, 11.2, -25, 1.08), (-33, 11, 10, 1)):
        put(T['wierzba'], x, y, r, s)
    for n, x, y, r, s in (('krzak_a', -3.8, 11.4, 0, 1), ('krzak_b', -20.5, 11.5, 50, 1), ('krzak_b', 14.6, 12, 20, 1), ('krzak_a', 17.6, 13.2, 80, .9), ('brzoza', -24, 15.5, 0, 1)):
        put(T[n], x, y, r, s)
    put(B, 1.5, 3.4, 82, 1, -3.0)
    tufts(rr, [(-45, 45, 10, 18)], 500)
    person(-1.0, 15.5, 2.6)
    peaks(rr)
    S = setup(SAMPLES, PCT, (math.radians(55), 0, math.radians(-35)), 0.66)
    shoot(S, (11, -21, 5.2), (-3.0, 12, 4.6), 25, f'{DST}/{ver}_2.png')


ROW = (('dab_a', 0, 0), ('dab_b', 12.0, 0), ('wierzba', 24.0, 1), ('brzoza', 33.6, 0), ('jablon_b', 41.0, -1), ('krzak_a', 5.6, -10), ('krzak_b', 17.6, -10))


def scene3(ver, rr):
    T = trees(ver)
    quad(-600, 700, -300, 700, 0, grass())
    for n, x, y in ROW:
        put(T[n], x, y, 12 if n == 'wierzba' else 0)
    person(11.6, -9.5, 0.4)
    peaks(rr)
    S = setup(SAMPLES, PCT, (math.radians(52), 0, math.radians(-38)), 0.62)
    shoot(S, (19, -44, 9.5), (19, 0, 5.6), 27, f'{DST}/{ver}_3.png')


def close(ver, names):
    """check: /tmp/drz/kit_<ver>_<name>_<yaw>.png"""
    T = trees(ver)
    quad(-600, 700, -300, 700, 0, grass())
    S = setup(SAMPLES, PCT, (math.radians(52), 0, math.radians(-38)), 0.62)
    for i, n in enumerate(names):
        for j, r in enumerate((0, 130, 245)):
            put(T[n], j * 12.5 if 'krzak' not in n else 7 + j * 5.5, i * 200, r)
        h = 14 if 'krzak' not in n else 6
        shoot(S, (12.5, i * 200 - 34, 7 if h > 6 else 14), (12.5, i * 200, 6.0 if h > 6 else 1.0), 31 if h > 6 else 74, f'{OUT}/kit_{ver}_{n}.png')


if __name__ == '__main__':
    ver, shots = sys.argv[1], sys.argv[2].split(',')
    SAMPLES, PCT = int(sys.argv[3]) if len(sys.argv) > 3 else 24, int(sys.argv[4]) if len(sys.argv) > 4 else 100
    DST = HERE if PCT == 100 else OUT
    for s in shots:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if s in '123':
            globals()['scene' + s](ver, random.Random(7))
        else:
            close(ver, [s])
