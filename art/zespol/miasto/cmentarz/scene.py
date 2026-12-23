"""Render scene for miasto.cmentarz (never exported): the exported GLBs in the layout of uklad.py on the 72 x 40 lot,
gravel paths, yews, houses and peaks behind, a dusk sky. Cycles (no Eevee in the cloud). Helpers from miasto.mur."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, noise
import uklad

HERE = os.path.dirname(os.path.abspath(__file__))


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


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
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nn = nt.nodes.new('ShaderNodeTexNoise')
        nn.inputs['Scale'].default_value = nz
        nn.inputs['Detail'].default_value = 5
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.38
        ramp.color_ramp.elements[0].color = (*srgb(hex2), 1)
        ramp.color_ramp.elements[1].position = 0.66
        ramp.color_ramp.elements[1].color = (*srgb(hexc), 1)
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
    ob.location = loc
    ob.rotation_euler = (0, 0, rot)
    return ob


def rbox(bm, c, s):
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(s), verts=r['verts'])
    bmesh.ops.translate(bm, vec=Vector(c), verts=r['verts'])


def lamp(kind, loc, energy, color, rot=None, size=0.5):
    ld = bpy.data.lights.new('L', kind)
    ld.energy = energy
    ld.color = color
    if kind == 'SUN':
        ld.angle = math.radians(3)
    else:
        ld.shadow_soft_size = size
    ob = bpy.data.objects.new('L', ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    if rot:
        ob.rotation_euler = rot
    return ob


def glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    for o in obs:
        for m in o.data.materials:
            nt = m.node_tree
            if 'ogien' in m.name:
                nt.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 7.0
            if os.environ.get('BF') and not m.get('bf'):    # check: back faces in magenta (Roblox does not draw them)
                m['bf'] = 1
                gm, em, mi = (nt.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'Emission', 'MixShader'))
                em.inputs['Color'].default_value = (1, 0, 1, 1)
                nt.links.new(gm.outputs['Backfacing'], mi.inputs[0])
                nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mi.inputs[1])
                nt.links.new(em.outputs[0], mi.inputs[2])
                nt.links.new(mi.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
        for c in list(o.users_collection):
            c.objects.unlink(o)
    return obs


def put(obs, M):
    for o in obs:
        n = bpy.data.objects.new('i', o.data)
        n.matrix_world = M @ o.matrix_world
        bpy.context.scene.collection.objects.link(n)


def yew(mats, x, y, s, rr):
    """Stand-in for the kit's yew (grass_tree_12): the game keeps its own trees."""
    b = bmesh.new()
    for k in range(6):
        r, z, h = (3.3 - k * 0.5) * s, (2.2 + k * 1.9) * s, 3.3 * s
        ret = bmesh.ops.create_cone(b, cap_ends=True, segments=9, radius1=r, radius2=r * 0.25, depth=h, matrix=Matrix.Rotation(rr.uniform(0, 6), 4, 'Z'))
        for v in ret['verts']:
            v.co += Vector((rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3)))
        bmesh.ops.translate(b, vec=Vector((x, y, z + h / 2 - 1)), verts=ret['verts'])
    mesh(b, rr.choice(mats[:2]), 'yew')
    b = bmesh.new()
    bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=0.7 * s, radius2=0.5 * s, depth=4, matrix=Matrix.Translation((x, y, 1.5)))
    mesh(b, mats[-1], 'trunk')


def path_mesh(pts, w, rr, z, blob=None):
    b = bmesh.new()
    if blob:
        vs = [b.verts.new((blob[0] + (blob[2] + rr.uniform(-0.25, 0.25)) * math.cos(a), blob[1] + (blob[2] + rr.uniform(-0.25, 0.25)) * math.sin(a), z)) for a in (2 * math.pi * k / 36 for k in range(36))]
        b.faces.new(vs)
        return b
    fine = []
    for a, c in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, c) / 1.2))
        fine += [(a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n) for k in range(n)]
    fine.append(pts[-1])
    for _ in range(3):
        fine = [fine[0]] + [((p[0] + 2 * q[0] + r[0]) / 4, (p[1] + 2 * q[1] + r[1]) / 4) for p, q, r in zip(fine, fine[1:], fine[2:])] + [fine[-1]]
    prev = None
    for i, p in enumerate(fine):
        q, r = fine[max(i - 1, 0)], fine[min(i + 1, len(fine) - 1)]
        d = Vector((r[0] - q[0], r[1] - q[1])).normalized()
        n = Vector((-d.y, d.x))
        l, m = Vector(p) + n * (w + rr.uniform(-0.25, 0.25)), Vector(p) - n * (w + rr.uniform(-0.25, 0.25))
        cur = (b.verts.new((l.x, l.y, z)), b.verts.new((m.x, m.y, z)))
        if prev:
            b.faces.new((prev[0], prev[1], cur[1], cur[0]))
        prev = cur
    return b


def backdrop(rr):
    m_wall, m_roof, m_roof2 = flat('hw', '#B9B09E'), flat('hr', '#7E3F2E', 0.85), flat('hr2', '#343B47', 0.85)
    m_beam, m_win, m_st = flat('hb', '#3B2A1F'), flat('hg', '#FFB35C', 0.5, '#FFA94A', 4.0), flat('hs', '#6E6B66')

    def house(x, y, w, d, h, rot, slate):
        bms = {k: bmesh.new() for k in 'wrbgs'}
        rbox(bms['w'], (0, 0, h / 2), (w, d, h))
        rbox(bms['s'], (0, 0, 1.6), (w + 0.4, d + 0.4, 3.2))
        b = bms['r']
        v = [b.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.2, h - 0.3), (w / 2 + 1, -d / 2 - 1.2, h - 0.3), (w / 2 + 1, d / 2 + 1.2, h - 0.3), (-w / 2 - 1, d / 2 + 1.2, h - 0.3),
                                      (0, -d / 2 - 1.2, h + w * 0.75), (0, d / 2 + 1.2, h + w * 0.75))]
        for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
            b.faces.new([v[i] for i in f])
        for yy, sg in ((-d / 2, -1), (d / 2, 1)):
            for zz in (3.4, h - 0.3):
                rbox(bms['b'], (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = int(w / 3.2)
            for k in range(n + 1):
                rbox(bms['b'], (-w / 2 + 0.2 + k * (w - 0.4) / n, yy + sg * 0.12, h / 2 + 1.6), (0.45, 0.3, h - 3.4))
            for k in range(n):
                if rr.random() < 0.5:
                    rbox(bms['g'], (-w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n, yy + sg * 0.05, h * 0.62), (1.2, 0.2, 2.0))
        for k, m in (('w', m_wall), ('r', m_roof2 if slate else m_roof), ('b', m_beam), ('g', m_win), ('s', m_st)):
            mesh(bms[k], m, 'house', (x, y, -0.3), rot)
    for h in ((-52, 42, 14, 12, 15, 0.1, False), (-33, 45, 13, 12, 17, -0.05, True), (-15, 41, 13, 11, 14, 0.04, False), (4, 46, 15, 12, 17, 0.0, True), (23, 42, 13, 11, 15, -0.06, False),
              (42, 45, 14, 12, 16, 0.08, True), (61, 38, 13, 12, 15, 0.3, False), (-68, 26, 13, 12, 15, 1.2, True), (62, 14, 13, 12, 16, 1.5, True), (-64, 2, 13, 12, 14, 1.55, False), (66, -12, 13, 12, 14, 1.6, False)):
        house(*h)
    peak, snow = flat('peak', '#46536E'), flat('snow', '#C2CCDB', 0.8)
    for k in range(13):
        a = math.radians(-90 + k * 15 + rr.uniform(-5, 5))
        dd = rr.uniform(380, 520)
        x, y = dd * math.sin(a), dd * math.cos(a)
        h = rr.uniform(130, 215)
        for (m, r0, dz, cap, hh) in ((peak, h * 0.8, h / 2 - 30, False, h), (snow, h * 0.25, h - 30 - h * 0.15, True, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((x, y, dz)), verts=b.verts)
            mesh(b, m, 'peak')


def setup(samples, pct, sun_rot, exposure):
    sc = bpy.context.scene
    lamp('SUN', (0, 0, 60), 1.9, (1.0, 0.76, 0.6), rot=sun_rot)
    lamp('SUN', (0, 0, 60), 0.75, (0.55, 0.64, 0.92), rot=(math.radians(38), 0, math.radians(25)))
    w = bpy.data.worlds.new('sky')
    sc.world = w
    w.use_nodes = True
    wn = w.node_tree
    bgn = wn.nodes['Background']
    tcw, sw, rw = wn.nodes.new('ShaderNodeTexCoord'), wn.nodes.new('ShaderNodeSeparateXYZ'), wn.nodes.new('ShaderNodeValToRGB')
    wn.links.new(tcw.outputs['Generated'], sw.inputs['Vector'])
    e = rw.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*srgb('#3A4A6A'), 1)
    e[1].position, e[1].color = 0.45, (*srgb('#1A2340'), 1)
    e.new(0.06).color = (*srgb('#7A728A'), 1)
    wn.links.new(sw.outputs['Z'], rw.inputs['Fac'])
    wn.links.new(rw.outputs['Color'], bgn.inputs['Color'])
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = pct
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = exposure
    cd = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.clip_end = 3000
    return sc, cam, cd


def shoot(sc, cam, cd, loc, tgt, lens, path):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RENDER', path)


SHOTS = {
    'v1': {'1': ((-27, -50, 31), (-1.5, -3.5, 0), 27), '2': ((-7.5, -37, 6.2), (0.6, -18, 5.9), 25), '3': ((-2.6, -15.2, 5.6), (-8.6, 3, 3.1), 20),
           '4': ((30, 27, 20), (-3, -2, 0), 22), '5': ((-19, -4.5, 5.5), (-28.5, 11, 5.8), 24)},
    'v2': {'1': ((-27, -50, 31), (-1.5, -3.5, 0), 27), '2': ((-8, -37, 6.2), (0.4, -18, 5.7), 25), '3': ((3.4, -15.6, 5.6), (-7.2, 3.5, 2.6), 20),
           '4': ((30, 27, 20), (-3, -2, 0), 22), '5': ((-20, -5, 6), (-28.5, 11, 5), 24)},
}


SHOTS['v3'] = {**SHOTS['v1'], '6': ((-9.5, 9.0, 4.4), (3.5, 20, 0.6), 24)}


def render(B, ver, shots, samples, pct):
    B.reset()
    rr = random.Random(7)
    if shots[0] == 'kit':
        return kit_shots(B, ver, shots[1:], samples, pct)
    kits, lights = {}, {}
    for name, fn, _ in B.PIECES[ver]:
        kits[name] = glb(os.path.join(HERE, f'{ver}_{name}.glb'))
        B.LIGHTS.clear()
        fn()
        lights[name] = list(B.LIGHTS)
    grass = flat('grass', '#4E6B3E', nz=0.35, hex2='#35502F')
    gravel = flat('gravel', '#75706A', nz=1.6, hex2='#575048')
    street = flat('street', '#6E6A66', nz=0.8, hex2='#54504C')
    b = bmesh.new()
    S = 2.0
    grid = {}
    for i in range(121):
        for j in range(96):
            x, y = -120 + i * S, -80 + j * S
            d = max(0, abs(x) - 40, abs(y) - 24)
            grid[i, j] = b.verts.new((x, y, -0.02 + min(1, d / 10) * 0.6 * noise.noise(Vector((x * 0.06, y * 0.06, 1.0))) - 0.25 * min(1, d / 4)))
    for i in range(120):
        for j in range(95):
            b.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    mesh(b, grass, 'terrain')
    for pts, w in uklad.PATHS[ver]:
        mesh(path_mesh(pts, w, rr, 0.03), gravel, 'path')
    mesh(path_mesh(None, 0, rr, 0.04, uklad.PLAZA[ver]), gravel, 'plaza')
    b = bmesh.new()
    vs = [b.verts.new(p) for p in ((-100, -40, 0.05), (100, -40, 0.05), (100, -24, 0.05), (-100, -24, 0.05))]
    b.faces.new(vs)
    mesh(b, street, 'street')
    mesh(path_mesh([(0, -25), (0, -20)], 3.2, rr, 0.06), street, 'fore')
    ym = [flat('y%d' % i, c) for i, c in enumerate(('#24422F', '#1F3A2A', '#33291F'))]
    tuft = bmesh.new()
    for _ in range(900):
        x, y = rr.uniform(-35, 35), rr.uniform(-19, 19)
        if any(uklad.seg((x, y), a, c) < w + 0.3 for pts, w in uklad.PATHS[ver] for a, c in zip(pts, pts[1:])) or math.dist((x, y), uklad.PLAZA[ver][:2]) < uklad.PLAZA[ver][2] + 0.4:
            continue
        for k in range(3):
            a, h = rr.uniform(0, 6.28), rr.uniform(0.3, 0.75)
            p = Vector((x + rr.uniform(-0.2, 0.2), y + rr.uniform(-0.2, 0.2), -0.02))
            s = Vector((math.cos(a), math.sin(a), 0)) * 0.09
            tuft.faces.new([tuft.verts.new(v) for v in (p - s, p + s, p + Vector((rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), h)))])
    mesh(tuft, flat('tuft', '#55753F'), 'tufts')
    for it in uklad.layout(ver):
        name, x, y, r, s = it
        if name == 'cis':
            yew(ym, x, y, s, rr)
            continue
        i = 1 if name == 'mur' else 0
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(r), 4, 'Z') @ Matrix.Diagonal((s if i else 1, 1, 1, 1))
        put(kits[name], M)
        for p, e in lights[name]:       # Roblox bloom stand-in, render only
            lamp('POINT', M @ Vector(p), 130 * e, (1.0, 0.66, 0.36), size=0.3)
    coat, skin = flat('coat', '#1E2A44'), flat('skin', '#B99A80')
    for (x, y, yaw) in ((1.6, -25.5, 0.3), (*((-14.5, 1.2) if ver != 'v2' else (-21.5, 3.4)), 1.2)):
        b = bmesh.new()
        rbox(b, (0, 0, 1.0), (1.5, 0.8, 2.0))
        rbox(b, (0, 0, 2.95), (1.8, 1.0, 1.9))
        mesh(b, coat, 'npc', (x, y, 0), yaw)
        b = bmesh.new()
        rbox(b, (0, 0, 4.4), (1.0, 1.0, 1.0))
        mesh(b, skin, 'npc', (x, y, 0), yaw)
    backdrop(rr)
    sc, cam, cd = setup(samples, pct, (math.radians(58), 0, math.radians(-38)), 0.55)
    for s in shots:
        sc.view_settings.exposure = 0.8 if s in '14' else 0.55
        out = os.path.join(HERE, f'{ver}_{s}.png') if pct == 100 else f'/tmp/cmentarz/cme_{ver}_{s}.png'
        shoot(sc, cam, cd, *SHOTS[ver][s], out)


def kit_shots(B, ver, names, samples, pct):
    """Check renders of single pieces: /tmp/cmentarz/cme_<ver>_<piece>_<side>.png; side f, b, s."""
    b = bmesh.new()
    rbox(b, (300, 0, -0.05), (3000, 800, 0.1))
    mesh(b, flat('g', '#4A5F40'), 'g')
    sc, cam, cd = setup(samples, pct, (math.radians(50), 0, math.radians(-38)), 0.6)
    x = 0
    todo = []
    for nm in names:
        nm, _, side = nm.partition(':')
        group = nm.split('+')
        w = 0
        for p in group:
            obs = glb(os.path.join(HERE, f'{ver}_{p}.glb'))
            put(obs, Matrix.Translation((x + w, 0, 0)))
            zs = [(o.matrix_world @ v.co) for o in obs for v in o.data.vertices]
            hz, wx = max(v.z for v in zs), max(v.x for v in zs) - min(v.x for v in zs)
            w += wx + 0.6 if len(group) > 1 else 0
        W = max(w, wx, hz * 1.5)
        cx = x + (w - wx - 0.6) / 2 if len(group) > 1 else x
        for sd in (side or 'f'):
            d = W * 1.05
            loc = {'f': (cx - d * 0.45, -d, hz * 0.75 + 0.8), 'b': (cx + d * 0.6, d, hz * 0.9 + 1), 's': (cx, -d * 1.05, hz * 0.55), 't': (cx - d * 0.2, -d * 0.7, hz + d * 0.7),
                   'r': (cx, d * 1.05, hz * 0.55), 'x': (cx + d, 0.1, hz * 0.6), 'c': (cx - d * .1, -d * 0.55, hz * 0.6)}[sd]
            todo.append((loc, (cx, 0, hz * 0.48), 33, f'/tmp/cmentarz/cme_{ver}_{nm}_{sd}.png'))
        x += 100
    for t in todo:
        shoot(sc, cam, cd, *t)
