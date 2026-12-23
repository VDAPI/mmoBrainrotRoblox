"""Render scene of miasto.brama-wodna (never exported): the model over a river 40 wide, two pieces of ../mur v2 on each
side laid as the generator does (stretched to their length + 2 x OVERLAP), banks, houses in the town, pines outside, the
quay's boat (../nabrzeze v7). Cycles only.   python3 scene.py v1 1,2,3 28 [percent]"""
import bpy, bmesh, importlib.util, math, os, random, sys
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('murs', os.path.join(HERE, '..', 'mur', 'scene.py'))
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
srgb, flat, mesh, rbox, light, glb, put = S.srgb, S.flat, S.mesh, S.rbox, S.light, S.glb, S.put

SHOTS = {
    '1': ((-12.5, -41.0, 5.6), (0.8, 0.0, 10.9), 21),      # town side, from the water behind a boat
    '2': ((19.0, 38.0, 4.5), (-1.0, 0.0, 12.5), 23),       # outside
    '3': ((-9.6, -2.0, 19.0), (0.8, 2.9, 17.2), 18),      # on the walk
    'a': ((-3.0, -13.0, 4.0), (1.0, 0.0, 6.0), 20),        # close, under the arches from the town
    'b': ((5.0, 17.0, 5.0), (1.0, 3.0, 9.0), 19),          # close, outside
    'c': ((22.0, 15.0, 13.0), (15.0, 2.0, 11.0), 24),      # joint with the wall, outside
    'd': ((-22.0, -14.0, 12.0), (-15.5, -2.0, 11.0), 24),  # joint, town
    'e': ((26.0, -30.0, 40.0), (0.0, 0.0, 14.0), 26),      # from above
    'f': ((-3.6, -2.2, 18.9), (0.6, 4.6, 17.3), 17),       # windlass
    'w': ((14.5, -0.9, 18.6), (-3.0, 0.8, 17.5), 18),       # the walk from the other end
    'r': ((-9.4, -1.6, 17.6), (-3.5, -0.9, 19.3), 18),     # the walk's roof from below
    'g': ((-14.0, -15.0, 9.0), (-8.0, -3.0, 12.0), 22),    # damp under the struts, town
    'h': ((10.0, -14.0, 24.0), (0.0, 2.0, 24.5), 28),      # the house's roof, town
    's': ((0.0, 46.0, 11.0), (0.0, 0.0, 12.5), 24),        # square on, outside
    't': ((0.0, -46.0, 11.0), (0.0, 0.0, 12.5), 24),       # square on, town
}


def gh(x, y):
    """Ground: level about 1.4 by the wall, the banks fall to the bed under the river."""
    n = 0.4 * noise.noise(Vector((x * 0.07, y * 0.07, 2.0)))
    land = 1.2 + n + max(0.0, y - 12) * 0.05 + max(0.0, -y - 30) * 0.03
    d = abs(x - 0.03 * y) / (20.5 + 0.8 * noise.noise(Vector((y * 0.08, x > 0, 5.0))))
    if d >= 1.12:
        return land
    if d > 0.98:
        t = (d - 0.98) / 0.14
        return 0.1 + (land - 0.1) * t * t * (3 - 2 * t)
    return -6 + 6.1 * (d / 0.98) ** 4


def world(sc, outside):
    w = bpy.data.worlds.new('sky')
    sc.world = w
    w.use_nodes = True
    n = w.node_tree
    tc, sp, rw = (n.nodes.new('ShaderNode' + k) for k in ('TexCoord', 'SeparateXYZ', 'ValToRGB'))
    n.links.new(tc.outputs['Generated'], sp.inputs['Vector'])
    e = rw.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*srgb('#4A5672'), 1)
    e[1].position, e[1].color = 0.45, (*srgb('#18203A'), 1)
    e.new(0.07).color = (*srgb('#6E6E86'), 1)
    n.links.new(sp.outputs['Z'], rw.inputs['Fac'])
    n.links.new(rw.outputs['Color'], n.nodes['Background'].inputs['Color'])


def ground():
    b = bmesh.new()
    xs = [x * 0.01 * abs(x) ** 0.0 for x in ()] or [-150 + 5 * i for i in range(24)] + [-30 + 1.25 * i for i in range(49)] + [35 + 5 * i for i in range(24)]
    ys = [-110 + 2.5 * j for j in range(93)]
    v = [[b.verts.new((x, y, gh(x, y))) for y in ys] for x in xs]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            b.faces.new((v[i][j], v[i + 1][j], v[i + 1][j + 1], v[i][j + 1])).smooth = True
    grass, town, mud = flat('grass', '#4E7040', nz=0.12, hex2='#3F6136'), flat('town', '#6E675D', nz=0.25, hex2='#57503F'), flat('mud', '#4A4236')
    ob = mesh(b, grass, 'ground')
    ob.data.materials.append(town)
    ob.data.materials.append(mud)
    for p in ob.data.polygons:
        c = p.center
        p.material_index = 2 if c.z < 0.75 else (1 if c.y < 0 and noise.noise(Vector((c.x * 0.1, c.y * 0.1, 9))) > -0.1 else 0)
    m = bpy.data.materials.new('water')
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*srgb('#17585F'), 1)
    bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['Alpha'].default_value = 0.78
    nz, bp = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeBump')
    tc, mp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.9, 0.35, 1)
    nz.inputs['Scale'].default_value = 1.0
    bp.inputs['Strength'].default_value = 0.35
    bp.inputs['Distance'].default_value = 0.25
    for a, c in ((tc.outputs['Object'], mp.inputs[0]), (mp.outputs[0], nz.inputs['Vector']), (nz.outputs['Fac'], bp.inputs['Height']), (bp.outputs[0], bs.inputs['Normal'])):
        nt.links.new(a, c)
    b = bmesh.new()
    b.faces.new([b.verts.new(p) for p in ((-40, -110, 0), (40, -110, 0), (40, 122, 0), (-40, 122, 0))])
    mesh(b, m, 'water')


def house(rr, mats, x, y, w, d, h, rot, slate):
    bms = {k: bmesh.new() for k in 'wrbgs'}
    rbox(bms['w'], (0, 0, h / 2), (w, d, h))
    rbox(bms['s'], (0, 0, 1.4), (w + 0.4, d + 0.4, 2.8))
    b = bms['r']
    v = [b.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.2, h - 0.3), (w / 2 + 1, -d / 2 - 1.2, h - 0.3), (w / 2 + 1, d / 2 + 1.2, h - 0.3),
                                  (-w / 2 - 1, d / 2 + 1.2, h - 0.3), (0, -d / 2 - 1.2, h + w * 0.75), (0, d / 2 + 1.2, h + w * 0.75))]
    for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
        b.faces.new([v[i] for i in f])
    for yy in (-d / 2 - 0.12, d / 2 + 0.12):
        for zz in (3.0, h - 0.3):
            rbox(bms['b'], (0, yy, zz), (w + 0.1, 0.3, 0.45))
        n = int(w / 3.2)
        for k in range(n + 1):
            rbox(bms['b'], (-w / 2 + 0.2 + k * (w - 0.4) / n, yy, h / 2 + 1.5), (0.45, 0.3, h - 3))
        for k in range(n):
            if rr.random() < 0.55:
                rbox(bms['g'], (-w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n, yy * 0.99, h * 0.62), (1.3, 0.2, 2.0))
    for k, m in zip('wrbgs', (mats[0], mats[2 if slate else 1], mats[3], mats[4], mats[5])):
        mesh(bms[k], m, 'house', (x, y, gh(x, y) - 0.5), rot)


def render(vn, shots, samples, pct):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sys.path.insert(0, HERE)
    import build as BW
    BW.VARIANTS[vn]()                     # for the lanterns' places
    lights = list(BW.LIGHTS)
    model = glb(os.path.join(HERE, f'{vn}.glb'))
    put(model, Matrix.Identity(4))
    kit = {v: glb(os.path.join(HERE, '..', 'mur', f'v2_{v}.glb')) for v in 'ab'}
    torches = []
    for s in (-1, 1):
        for i, v in enumerate('aba'):
            c, ln = s * (16 + 16 * (i + 0.5)), 16
            sx = (ln + 1.2) / 16
            put(kit[v], Matrix.Translation((c, 0.002 * (i % 2 + 1), 0.002 * (i % 2 + 1))) @ Matrix.Diagonal((sx, 1, 1, 1)))
            if v == 'b':
                torches.append((c + 3.1 * sx, -4.65, 8.7))
    ground()
    rr = random.Random(5)
    boat = glb(os.path.join(HERE, '..', 'nabrzeze', 'v7_lodz.glb'))
    put(boat, Matrix.Translation((-7.0, -24.0, 0.0)) @ Matrix.Rotation(math.radians(16), 4, 'Z'))
    hm = (flat('hw', '#C9C0AE'), flat('hr', '#7E3F2E', 0.85), flat('hr2', '#343B47', 0.85), flat('hb', '#3B2A1F'), flat('hg', '#FFB35C', 0.5, '#FFA94A', 5.0), flat('hs', '#7A7874'))
    for a in ((-38, -34, 13, 11, 15, 1.4, False), (40, -30, 12, 12, 16, -1.5, True), (-40, -58, 13, 11, 16, 1.5, True), (41, -54, 13, 11, 15, 1.6, False), (-62, -30, 12, 12, 16, 0.1, False), (64, -34, 13, 12, 17, 0, False)):
        house(rr, hm, *a)
    pines = [flat('p%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(90):
        x, y = rr.uniform(-130, 130), rr.uniform(34, 115)
        if abs(x) < 58:
            continue
        h = rr.uniform(14, 24)
        b = bmesh.new()
        for k in range(3):
            r = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05, depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, gh(x, y) + h * (0.25 + k * 0.22))), verts=r['verts'])
        mesh(b, rr.choice(pines), 'pine')
    peak, snow = flat('peak', '#4A5874'), flat('snow', '#C9D3E2', 0.8)
    for k in range(24):
        a = math.radians(k * 15 + rr.uniform(-5, 5))
        dd, h = rr.uniform(380, 520), rr.uniform(150, 260)
        for m, r0, dz, hh in ((peak, h * 0.8, h / 2 - 30, h), (snow, h * 0.25, h - 30 - h * 0.15, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((dd * math.sin(a), dd * math.cos(a), dz)), verts=b.verts)
            mesh(b, m, 'peak')
    coat, skin = flat('coat', '#1E2A44'), flat('skin', '#B99A80')
    for x, y, z in ((6.2 if vn == 'v2' else 9.6, -0.4, 16.0), (-26.0, -9.0, gh(-26, -9)), (27.0, 9.0, gh(27, 9))):
        b = bmesh.new()
        rbox(b, (0, 0, 1.0), (1.5, 0.8, 2.0))
        rbox(b, (0, 0, 2.95), (1.8, 1.0, 1.9))
        mesh(b, coat, 'npc', (x, y, z), 0.4)
        b = bmesh.new()
        rbox(b, (0, 0, 4.4), (1.0, 1.0, 1.0))
        mesh(b, skin, 'npc', (x, y, z), 0.4)
    outside = shots[0] in '2bcs'
    light('SUN', (0, 0, 60), 2.6 if outside else 2.0, (0.95, 0.78, 0.66) if outside else (1.0, 0.70, 0.50), rot=(math.radians(50 if outside else 58), 0, math.radians(140 if outside else -38)))
    light('SUN', (0, 0, 60), 0.8, (0.55, 0.62, 0.88), rot=(math.radians(40), 0, math.radians(25 if outside else 200)))
    for p in lights:
        light('POINT', p, 220, (1.0, 0.7, 0.4), size=0.6)
    for p in torches:
        light('POINT', p, 160, (1.0, 0.7, 0.4))
    if vn != 'v2':
        light('POINT', (0, 5.6, 19.3), 60, (1.0, 0.7, 0.4))
    else:
        light('POINT', (-10.85, 5.0, 19.0), 40, (1.0, 0.7, 0.4))
        light('POINT', (10.85, 5.0, 19.0), 40, (1.0, 0.7, 0.4))
    if shots[0] in '3wfr':                 # Roblox ambient under the walk's roof (render only)
        for x in (-11, -5, 1, 7, 13):
            light('POINT', (x, -0.4, 18.9), 26, (0.72, 0.76, 1.0), size=1.2)
    world(sc, outside)
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces, sc.cycles.transparent_max_bounces = 4, 2, 2, 6
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, pct
    sc.view_settings.view_transform = 'Standard'
    cd = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.clip_end = 3000
    for s in shots.split(','):
        loc, tgt, lens = SHOTS[s]
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cd.lens = lens
        sc.view_settings.exposure = 1.2 if s in '3wfr' else 0.75 if s in '2sbc' else 0.6
        if vn != 'v1' and vn != 'v2':     # Neon shows its own colour (#FFB35C) instead of burning out to white
            for m in bpy.data.materials:
                bs = m.node_tree.nodes['Principled BSDF'].inputs if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes else None
                if bs and bs['Emission Strength'].default_value > 0 and max(bs['Emission Color'].default_value[:3]) > 0:
                    bs['Emission Color'].default_value = (*srgb('#FFB35C'), 1)
                    bs['Emission Strength'].default_value = 2 ** -sc.view_settings.exposure
                    bs['Base Color'].default_value = (0, 0, 0, 1)
                    bs['Specular IOR Level'].default_value = 0
        sc.render.filepath = os.path.join(HERE, f'{vn}_{s}.png') if s in '123' else f'/tmp/wod_{vn}_{s}.png'
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


if __name__ == '__main__':
    render(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 100)
