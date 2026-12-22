"""Render scene for miasto.baszty (never exported): the two variants on two corners of the town wall (the wall kit's
city_wall_02 = mur-brama v01_a_odcinek.glb, read from origin/zespol/miasto/mur-brama-v1), ground, a few houses on the
town side, pines outside, a dusk sky. Cycles (Eevee needs libEGL, missing in the cloud)."""
import bpy, bmesh, math, os, random, subprocess, tempfile
from mathutils import Vector, Matrix, noise

TA = Vector((0.0, 0.0))        # variant a
TB = Vector((40.0, 0.0))       # variant b
TURN = math.radians(24)        # the wall bends toward the town at each tower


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
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (*srgb(hex2), 1)
        ramp.color_ramp.elements[1].position = 0.7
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


def light(kind, loc, energy, color, rot=None, size=0.5):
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


def wall_run(B, coll, p0, p1, seed):
    """Render-only stand-in for the wall kit run (16 walkway, 6 thick, outside +Y): the kit's tones and ashlar, but
    merlons with plain upright loops (city_wall_02 has cross loops, see WPISY)."""
    d = p1 - p0
    L = d.length
    ang = math.atan2(d.y, d.x)
    rng = random.Random(seed)
    g = B.Geo('wall')
    g.push(Matrix.Translation((p0.x, p0.y, 0)) @ Matrix.Rotation(ang, 4, 'Z'))
    T, H = 6.0, 16.0
    B.box(g, 'fuga', 0, L, -T / 2, T / 2, -0.6, H, skip=('-z', '-x', '+x'))
    for y, u, o in ((-T / 2, (1, 0), (0, -T / 2)), (T / 2, (-1, 0), (L, T / 2))):
        B.box(g, 'k_cokol', 0, L, y - 0.6 if y < 0 else y, y if y < 0 else y + 0.6, -0.6, 2.4, skip=('-z', '-x', '+x'))
        B.ashlar_face(g, o, u, L, B.make_courses(2.4, H, rng), rng, zrange=(2.4, H))
    B.box(g, 'k_light', 0, L, -T / 2 - 0.2, T / 2 + 0.5, H, H + 0.4, skip=('-z', '-x', '+x'))
    B.box(g, 'k_mid', 0, L, T / 2 - 0.9, T / 2 + 0.5, H + 0.4, H + 1.8, skip=('-z', '-x', '+x'))
    x = 0.9
    while x < L - 1.0:
        k = B.shade(rng)
        B.box(g, k, x, x + 1.8, T / 2 - 0.9, T / 2 + 0.5, H + 1.8, H + 3.8, skip=('-z',))
        B.box(g, 'k_light', x - 0.1, x + 1.9, T / 2 - 1.0, T / 2 + 0.6, H + 3.8, H + 4.1)
        B.box(g, 'otwor', x + 0.78, x + 1.02, T / 2 + 0.5, T / 2 + 0.53, H + 2.2, H + 3.4, skip=('-z',))
        x += 3.0
    g.pop()
    g.build(coll)


def render(B, ver, shots, samples, pct):
    B.reset()
    sc = bpy.context.scene
    coll = bpy.data.collections.new('towers')
    sc.collection.children.link(coll)
    for vn, at in (('a', TA), ('b', TB)):
        B.CUR[0] = vn
        g = B.VARIANTS[ver][vn]()
        for o in g.build(coll):
            o.location = (at.x, at.y, 0)
    # wall runs: between the towers, and leaving each tower bent toward the town
    inset = 5.5
    wall_run(B, coll, TA + Vector((inset, 0)), TB - Vector((inset, 0)), 1)
    da = Vector((-math.cos(TURN), -math.sin(TURN)))
    db = Vector((math.cos(TURN), -math.sin(TURN)))
    wall_run(B, coll, TA + da * 52, TA + da * inset, 2)
    wall_run(B, coll, TB + db * inset, TB + db * 52, 3)

    # ground
    def gh(x, y):
        return 0.3 * noise.noise(Vector((x * 0.06, y * 0.06, 1.0))) - 0.15 + (max(0.0, y - 14) * 0.05)
    bg = bmesh.new()
    S, NX, NY = 2.5, 80, 64
    grid = {}
    for i in range(NX + 1):
        for j in range(NY + 1):
            x, y = -80 + i * S, -90 + j * S
            grid[i, j] = bg.verts.new((x, y, gh(x, y)))
    for i in range(NX):
        for j in range(NY):
            bg.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    tm = bpy.data.materials.new('terrain')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.97
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.1
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r1 = nt.nodes.new('ShaderNodeValToRGB')
    r1.color_ramp.elements[0].color = (*srgb('#3F6136'), 1)
    r1.color_ramp.elements[0].position = 0.4
    r1.color_ramp.elements[1].color = (*srgb('#557A45'), 1)
    r1.color_ramp.elements[1].position = 0.65
    nt.links.new(nz.outputs['Fac'], r1.inputs['Fac'])
    r2 = nt.nodes.new('ShaderNodeValToRGB')
    r2.color_ramp.elements[0].color = (*srgb('#5F5242'), 1)
    r2.color_ramp.elements[0].position = 0.35
    r2.color_ramp.elements[1].color = (*srgb('#7E7B76'), 1)
    r2.color_ramp.elements[1].position = 0.7
    nt.links.new(nz.outputs['Fac'], r2.inputs['Fac'])
    mr = nt.nodes.new('ShaderNodeMapRange')       # town side (y < -2) packed earth / cobbles, outside grass
    mr.inputs['From Min'].default_value = -14.0
    mr.inputs['From Max'].default_value = -6.0
    mr.inputs['To Min'].default_value = 1.0
    mr.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs['Y'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    nt.links.new(mr.outputs['Result'], mx.inputs['Factor'])
    nt.links.new(r1.outputs['Color'], mx.inputs[6])
    nt.links.new(r2.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], bsdf.inputs['Base Color'])
    mesh(bg, tm, 'terrain')

    # houses on the town side (render only)
    rr = random.Random(7)
    m_wall, m_roof, m_roof2 = flat('hw', '#C9C0AE'), flat('hr', '#7E3F2E', 0.85), flat('hr2', '#343B47', 0.85)
    m_beam, m_win, m_st = flat('hb', '#3B2A1F'), flat('hg', '#FFB35C', 0.5, '#FFA94A', 5.0), flat('hs', '#7A7874')

    def house(x, y, w, d, h, rot, slate):
        bms = {k: bmesh.new() for k in 'wrbgs'}
        rbox(bms['w'], (0, 0, h / 2), (w, d, h))
        rbox(bms['s'], (0, 0, 1.4), (w + 0.4, d + 0.4, 2.8))
        b = bms['r']
        v = [b.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.2, h - 0.3), (w / 2 + 1, -d / 2 - 1.2, h - 0.3),
                                      (w / 2 + 1, d / 2 + 1.2, h - 0.3), (-w / 2 - 1, d / 2 + 1.2, h - 0.3),
                                      (0, -d / 2 - 1.2, h + w * 0.75), (0, d / 2 + 1.2, h + w * 0.75))]
        for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
            b.faces.new([v[i] for i in f])
        for yy, sg in ((-d / 2, -1), (d / 2, 1)):
            for zz in (3.0, h - 0.3):
                rbox(bms['b'], (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = int(w / 3.2)
            for k in range(n + 1):
                rbox(bms['b'], (-w / 2 + 0.2 + k * (w - 0.4) / n, yy + sg * 0.12, h / 2 + 1.5), (0.45, 0.3, h - 3))
            for k in range(n):
                if rr.random() < 0.55:
                    rbox(bms['g'], (-w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n, yy + sg * 0.05, h * 0.62), (1.3, 0.2, 2.0))
        for k, m in (('w', m_wall), ('r', m_roof2 if slate else m_roof), ('b', m_beam), ('g', m_win), ('s', m_st)):
            mesh(bms[k], m, 'house', (x, y, gh(x, y) - 0.5), rot)

    for (x, y, w, d, h, r, sl) in ((-58, -44, 13, 11, 15, 0.42, False), (88, -40, 12, 12, 17, -0.4, True),
                                   (-30, -66, 14, 11, 15, 0.2, False), (2, -72, 12, 12, 16, 0.05, True),
                                   (40, -70, 13, 11, 15, -0.1, False), (72, -66, 14, 12, 16, -0.3, True)):
        house(x, y, w, d, h, r, sl)
    pines = [flat('p%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(60):
        x, y = rr.uniform(-80, 120), rr.uniform(22, 120)
        if math.hypot(x - 60, y - 36) < 16:
            continue
        h = rr.uniform(14, 24)
        b = bmesh.new()
        for k in range(3):
            ret = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05, depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, gh(x, y) + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh(b, rr.choice(pines), 'pine')
    peak, snow = flat('peak', '#4A5874'), flat('snow', '#C9D3E2', 0.8)
    for k in range(12):
        a = math.radians(-80 + k * 15 + rr.uniform(-5, 5))
        dd = rr.uniform(380, 520)
        x, y = dd * math.sin(a) + 20, dd * math.cos(a)
        h = rr.uniform(230, 360)
        for (m, r0, dz, cap, hh) in ((peak, h * 0.8, h / 2 - 30, False, h), (snow, h * 0.25, h - 30 - h * 0.15, True, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((x, y, dz)), verts=b.verts)
            mesh(b, m, 'peak')
    # two stand-in guards (5.5 studs) for scale
    coat, skin = flat('coat', '#1E2A44'), flat('skin', '#B99A80')
    for (x, y, yaw) in ((-9.5, -13.0, 0.5), (47.0, -12.0, -0.4)):
        b = bmesh.new()
        rbox(b, (0, 0, 1.0), (1.5, 0.8, 2.0))
        rbox(b, (0, 0, 2.95), (1.8, 1.0, 1.9))
        mesh(b, coat, 'npc', (x, y, gh(x, y)), yaw)
        b = bmesh.new()
        rbox(b, (0, 0, 4.4), (1.0, 1.0, 1.0))
        mesh(b, skin, 'npc', (x, y, gh(x, y)), yaw)

    # light: low warm sun from behind-left, cool sky fill, warm fills at the Neon (Roblox bloom)
    light('SUN', (0, 0, 60), 1.2, (1.0, 0.66, 0.45), rot=(math.radians(78), 0, math.radians(-140)))
    light('SUN', (0, 0, 60), 0.7, (0.55, 0.62, 0.88), rot=(math.radians(40), 0, math.radians(25)))
    for vn, p, e in B.LIGHTS:
        at = TA if vn == 'a' else TB
        light('POINT', (p[0] + at.x, p[1] + at.y, p[2]), e, (1.0, 0.7, 0.4), size=0.6)
    w = bpy.data.worlds.new('sky')
    sc.world = w
    w.use_nodes = True
    wn = w.node_tree
    bgn = wn.nodes['Background']
    tcw = wn.nodes.new('ShaderNodeTexCoord')
    sw = wn.nodes.new('ShaderNodeSeparateXYZ')
    wn.links.new(tcw.outputs['Generated'], sw.inputs['Vector'])
    rw = wn.nodes.new('ShaderNodeValToRGB')
    rw.color_ramp.elements[0].position = 0.0
    rw.color_ramp.elements[0].color = (*srgb('#3A4A6A'), 1)
    rw.color_ramp.elements[1].position = 0.45
    rw.color_ramp.elements[1].color = (*srgb('#18203A'), 1)
    rw.color_ramp.elements.new(0.06).color = (*srgb('#6E6E86'), 1)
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
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = pct
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.35
    cd = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    SHOTS = {
        '1': ((2.0, -46.0, 7.5), (20.0, 0.0, 19.5), 20),     # town side 3/4 at eye level, evening
        '2': ((60.0, 36.0, 15.0), (18.0, 0.0, 17.0), 22),      # outside (back)
        '3': ((20.0, -40.0, 52.0), (20.0, 0.0, 19.0), 24),     # from above (game camera, high)
        'a': ((-8.0, -24.0, 20.0), (0.0, 0.0, 22.0), 24),      # detail a
        'b': ((32.0, -24.0, 20.0), (40.0, 0.0, 20.0), 24),     # detail b
        'c': ((6.0, 26.0, 14.0), (0.0, 0.0, 15.0), 26),        # detail a, outside (+Y)
        'd': ((46.0, 26.0, 12.0), (40.0, 0.0, 12.0), 26),      # detail b, outside (+Y)
    }
    out = os.path.dirname(os.path.abspath(__file__))
    for s in shots.split(','):
        loc, tgt, lens = SHOTS[s]
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cd.lens = lens
        cd.clip_end = 3000
        sc.render.filepath = os.path.join(out, f'v{ver}_{s}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
