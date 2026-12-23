"""Render scene for miasto.mur (never exported): five pieces, a and b drawn 2:1 as KitPick does, between the towers baszty v3_a and v3_b (read
from origin/zespol/miasto/baszty-v1), stretched and overlapped as the generator lays them, ground, a few houses on the
town side, pines outside, a dusk sky. Cycles (Eevee needs libEGL, missing in the cloud)."""
import bpy, bmesh, math, os, random, subprocess, tempfile
from mathutils import Vector, Matrix, noise

TA = Vector((0.0, 0.0))        # variant a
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


def glb(path):
    """Imports a GLB once; returns its mesh objects (unlinked templates)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    for o in obs:
        for m in o.data.materials:
            if 'ogien' in m.name:       # Roblox Neon
                m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 9.0
            if os.environ.get('MUR_BF'):    # check: back faces in magenta
                nt = m.node_tree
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


OVER = 0.6          # Structures.OVERLAP
FIT = 1.22 * 19.7 / 23.2208     # the kit's uniform scale on level ground (Kit "wall:segment")


def wall_line(kit, p0, p1, n, first, torches):
    """n pieces from p0 to p1 as the generator lays them: each stretched along X to its length + 2 x OVERLAP."""
    d = (p1 - p0) / n
    ln = d.length
    ang = math.atan2(d.y, d.x)
    for i in range(n):
        c = p0 + d * (i + 0.5)
        sx = (ln + 2 * OVER) / 16
        # 0.002 across: Cycles darkens exactly coincident faces in the overlaps (Roblox draws them as one)
        M = Matrix.Translation((c.x, c.y + 0.002 * (i % 2), 0.002 * (i % 2))) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Diagonal((sx, FIT, FIT, 1))
        v = first[i]
        put(kit[v], M)
        if v == 'b':
            torches += [M @ Vector(p) for p in B_LIGHTS]


B_LIGHTS = []
TB = Vector((118.0, 0.0))      # five pieces of 21.6 (median on the real terrain: 21) between the towers (they stop 5 from a tower's middle)


def render(B, shots, samples, pct):
    B.reset()
    B.var_b()
    B_LIGHTS[:] = B.LIGHTS
    sc = bpy.context.scene
    here = os.path.dirname(os.path.abspath(__file__))
    kit = {v: glb(os.path.join(here, f'v2_{v}.glb')) for v in 'ab'}
    if os.environ.get('MUR_OLD'):
        kit = {v: glb(os.environ['MUR_OLD']) for v in 'ab'}
    tw = os.environ.get('BASZTY')          # folder with bz_v3_a.glb / bz_v3_b.glb, else from the towers' branch
    if not tw:
        tw = tempfile.mkdtemp()
        for v in 'ab':
            with open(os.path.join(tw, f'bz_v3_{v}.glb'), 'wb') as f:
                f.write(subprocess.check_output(['git', 'show', f'origin/zespol/miasto/baszty-v1:art/zespol/miasto/baszty/v3_{v}.glb'], cwd=here))
    for v, at in (('a', TA), ('b', TB)):
        put(glb(os.path.join(tw, f'bz_v3_{v}.glb')), Matrix.Translation((at.x, at.y, 0)))
    torches = []
    wall_line(kit, TA + Vector((5, 0)), TB - Vector((5, 0)), 5, 'abaab', torches)
    da, db = Vector((-math.cos(TURN), -math.sin(TURN))), Vector((math.cos(TURN), -math.sin(TURN)))
    wall_line(kit, TA + da * 48.2, TA + da * 5, 2, 'aa', torches)
    wall_line(kit, TB + db * 5, TB + db * 48.2, 2, 'ba', torches)
    outside = shots[0] in '13sego'

    # ground
    def gh(x, y):
        return 0.3 * noise.noise(Vector((x * 0.06, y * 0.06, 1.0))) - 0.15 + (max(0.0, y - 14) * 0.05)
    bg = bmesh.new()
    S, NX, NY = 2.5, 128, 64
    grid = {}
    for i in range(NX + 1):
        for j in range(NY + 1):
            x, y = -100 + i * S, -90 + j * S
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
    for _ in range(70):
        x, y = rr.uniform(-90, 200), rr.uniform(50, 130)
        if abs(x - 50) < 45 and y < 95:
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
    for (x, y, yaw) in ((41.0, -9.0, 0.5), (78.0, 11.0, -0.4)):
        b = bmesh.new()
        rbox(b, (0, 0, 1.0), (1.5, 0.8, 2.0))
        rbox(b, (0, 0, 2.95), (1.8, 1.0, 1.9))
        mesh(b, coat, 'npc', (x, y, gh(x, y)), yaw)
        b = bmesh.new()
        rbox(b, (0, 0, 4.4), (1.0, 1.0, 1.0))
        mesh(b, skin, 'npc', (x, y, gh(x, y)), yaw)

    # light: low warm sun from behind-left, cool sky fill, warm fills at the Neon (Roblox bloom)
    light('SUN', (0, 0, 60), 2.8 if outside else 1.7, (0.95, 0.78, 0.66) if outside else (1.0, 0.66, 0.45), rot=(math.radians(48 if outside else 66), 0, math.radians(140 if outside else -40)))
    light('SUN', (0, 0, 60), 0.7, (0.55, 0.62, 0.88), rot=(math.radians(40), 0, math.radians(25)))
    for p in torches:
        light('POINT', p, 160, (1.0, 0.7, 0.4), size=0.5)       # Roblox bloom stand-in, render only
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
        '1': ((44.0, 73.0, 9.0), (56.0, 0.0, 17.0), 20),      # outside, eye level, tower to tower
        '2': ((28.0, -42.0, 8.0), (66.0, 0.0, 12.5), 22),     # town side
        '3': ((50.0, 21.0, 16.5), (58.0, 2.0, 16.5), 26),     # merlon loops and slits
        's': ((59.0, 26.0, 9.0), (59.0, 0.0, 10.0), 24),      # a and b square on, outside
        't': ((59.0, -26.0, 9.0), (59.0, 0.0, 10.5), 24),     # the same from the town
        'e': ((37.0, 15.0, 6.0), (39.0, 3.0, 6.5), 22),       # buttress, ivy
        'f': ((38.0, -14.0, 7.0), (42.0, -3.0, 9.5), 22),     # torch, joists
        'w': ((41.0, -2.0, 19.8), (60.0, 0.5, 18.5), 20),     # on the walkway
        'o': ((20.0, 60.0, 45.0), (59.0, 0.0, 10.0), 24),     # from above
        'g': ((59.0, 13.0, 3.0), (59.0, 0.0, 17.0), 30),      # up at the corbels
    }
    out = os.path.dirname(os.path.abspath(__file__))
    for s in shots.split(','):
        loc, tgt, lens = SHOTS[s]
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cd.lens = lens
        sc.view_settings.exposure = 0.8 if s == '1' else 0.5 if s in '23' else 0.35
        cd.clip_end = 3000
        sc.render.filepath = os.path.join(out, f'v2_{s}.png' if s in '123' else f'/tmp/mur_{s}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
