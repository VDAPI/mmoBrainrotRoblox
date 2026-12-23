"""Card scenes for miasto.mur-oporowy (never exported): a street under a terrace, the wall in pieces laid as the kit
does (scaled to their height, stretched to L + 1.2), one corner, houses from the repo above. Cycles.

    python3 scene.py <v1|v2|v3> [shots 1,2,3; v3 also 4: the corner posts] [samples] [pct]     -> <v>_<shot>.png

The stones carry a faint grain here, a stand-in for Roblox's Slate / Brick / Wood materials; the GLBs hold flat colours.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c), 1)


def grain(m, scale, lo, hi, bump):
    """Tone noise and a bump over the material's flat colour."""
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    col = tuple(p.inputs['Base Color'].default_value)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = 5
    nt.links.new(geo.outputs['Position'], n.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB')
    e = r.color_ramp.elements
    e[0].position, e[1].position = 0.3, 0.72
    e[0].color = (*(c * lo for c in col[:3]), 1)
    e[1].color = (*(min(1, c * hi) for c in col[:3]), 1)
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = bump
    b.inputs['Distance'].default_value = 0.12
    nt.links.new(n.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal'])


def flat(name, hexc, rough=0.95, emit=0.0, g=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = srgb(hexc)
    p.inputs['Roughness'].default_value = rough
    if emit:
        p.inputs['Emission Color'].default_value = srgb(hexc)
        p.inputs['Emission Strength'].default_value = emit
    if g:
        grain(m, *g)
    return m


def glb(path):
    """Imports a GLB; returns its mesh objects as unlinked templates."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    bpy.context.view_layer.update()
    for o in obs:
        o['m'] = [x for r in o.matrix_world for x in r]
        kind = o.name.split('__')[-1].split('.')[0]
        for m in o.data.materials:
            p = m.node_tree.nodes['Principled BSDF']
            if kind == 'Neon':
                p.inputs['Emission Color'].default_value = p.inputs['Base Color'].default_value
                p.inputs['Emission Strength'].default_value = 4.0
            elif not p.inputs['Base Color'].is_linked:
                m.use_backface_culling = False
                if kind in ('Slate', 'Brick'):
                    grain(m, 1.7, 0.74, 1.18, 0.35)
                elif kind in ('Wood', 'WoodPlanks'):
                    grain(m, 2.2, 0.7, 1.25, 0.25)
                elif kind == 'Grass':
                    grain(m, 1.6, 0.62, 1.2, 0.3)
        for c in list(o.users_collection):
            c.objects.unlink(o)
    return obs


def put(obs, M):
    for o in obs:
        n = bpy.data.objects.new('i', o.data)
        a = list(o['m'])
        n.matrix_world = M @ Matrix([a[i:i + 4] for i in (0, 4, 8, 12)])
        bpy.context.scene.collection.objects.link(n)


def mesh(bm, m, name='r'):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def light(kind, loc, energy, color, rot=None, size=0.5):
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
    return ob


def world(low, high, mid=None):
    w = bpy.data.worlds.new('sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    n = w.node_tree
    tc, sp, r = (n.nodes.new('ShaderNode' + k) for k in ('TexCoord', 'SeparateXYZ', 'ValToRGB'))
    n.links.new(tc.outputs['Generated'], sp.inputs['Vector'])
    r.color_ramp.elements[0].color = srgb(low)
    r.color_ramp.elements[1].position = 0.5
    r.color_ramp.elements[1].color = srgb(high)
    if mid:
        r.color_ramp.elements.new(0.08).color = srgb(mid)
    n.links.new(sp.outputs['Z'], r.inputs['Fac'])
    n.links.new(r.outputs['Color'], n.nodes['Background'].inputs['Color'])


def camera():
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.data.clip_end = 3000
    return cam


def cycles(samples, w, h, pct):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 4, 2, 1
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, pct
    sc.view_settings.view_transform = 'Standard'


# ---------------------------------------------------------------- the terraces
HM = {'niski': 8.0, 'sredni': 12.0, 'wysoki': 18.0}
# size, L model, (x, y) of the piece's middle, turn (deg; the seen face looks to -Y turned by it), length, foot, height
PIECES = [
    ('sredni', 22, (9.0, 0.0), 0, 22, 0.0, 13.5), ('sredni', 22, (-13.0, 0.0), 0, 22, 0.0, 13.5),
    ('sredni', 9, (-28.0, 0.0), 0, 8, 0.0, 13.5), ('sredni', 22, (-43.0, 0.0), 0, 22, 0.0, 13.5),
    ('sredni', 22, (20.0, 11.0), 90, 22, 0.0, 13.5), ('sredni', 9, (20.0, 27.0), 90, 10, 0.0, 13.5),
    ('niski', 9, (42.0, 0.0), 0, 8, 0.0, 7.0), ('niski', 22, (57.0, 0.0), 0, 22, 0.0, 7.0), ('niski', 22, (79.0, 0.0), 0, 22, 0.0, 7.0),
    ('niski', 22, (38.0, 11.0), -90, 22, 0.0, 7.0), ('niski', 9, (38.0, 27.0), -90, 10, 0.0, 7.0),
    ('wysoki', 9, (16.0, 32.0), 0, 8, 0.0, 18.0), ('wysoki', 22, (31.0, 32.0), 0, 22, 0.0, 18.0),
    ('wysoki', 9, (46.0, 32.0), 0, 8, 0.0, 18.0), ('wysoki', 22, (61.0, 32.0), 0, 22, 0.0, 18.0), ('wysoki', 22, (83.0, 32.0), 0, 22, 0.0, 18.0),
]
# v3's corner posts: size, (x, y), turn, height (turn 0 = a corner of faces -Y and +X, -90 = of -Y and -X)
POSTS = [('sredni', (20.0, 0.0), 0, 13.5), ('niski', (38.0, 0.0), -90, 7.0)]
SHOW = [('niski', -14.0, 8.0), ('sredni', 0.0, 12.0), ('wysoki', 15.0, 18.0)]     # shot 4: size, x of the corner, height
YS = -300.0
OVER = 0.6                 # Structures.retaining: a piece is drawn 1.2 longer than its line


def group(path, prefix=None, big=False):
    obs = [o for o in glb(path) if prefix is None or o.name.startswith(prefix)]
    ps = [Matrix([list(o['m'])[i:i + 4] for i in (0, 4, 8, 12)]) @ v.co for o in obs for v in o.data.vertices]
    cx = (min(p.x for p in ps) + max(p.x for p in ps)) / 2
    return obs, cx


def render(v, shots, samples, pct):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    kit = {}
    pieces, posts = list(PIECES), []
    if v == 'v3':
        posts = POSTS + [(size, (x, YS), 0, h) for size, x, h in SHOW]
        for size, x, h in SHOW:
            pieces += [(size, 9, (x - 5, YS), 0, 10, 0.0, h), (size, 9, (x, YS + 5), 90, 10, 0.0, h)]
        for size, at, turn, h in posts:
            s = h / HM[size]
            put(glb(os.path.join(HERE, f'v3_naroznik_{size}.glb')), Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(s, 4))
    for i, (size, L, at, turn, ln, z, h) in enumerate(pieces):
        if (size, L) not in kit:
            kit[size, L] = glb(os.path.join(HERE, f'{v}_{size}_{L}.glb'))
        s = h / HM[size]
        sx = (ln + 2 * OVER) / L
        e = 0.0012 * (i % 3)       # Cycles darkens exactly coincident faces in the overlaps
        put(kit[size, L], Matrix.Translation((at[0], at[1], z + e)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Translation((0, e, 0)) @ Matrix.Diagonal((sx, s, s, 1)))

    def ground(x0, x1, y0, y1, z, mats, wob=0.12, step=2.0):
        b = bmesh.new()
        nx, ny = max(1, int((x1 - x0) / step)), max(1, int((y1 - y0) / step))
        g = [[b.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z + wob * noise.noise(Vector((i * 0.7 + x0, j * 0.7, z))))) for j in range(ny + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for j in range(ny):
                b.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
        return mesh(b, mats, 'ground')
    cob = flat('cob', '#6A6662', 0.95)
    nt = cob.node_tree                      # cobbles: Voronoi, render only
    geo, vo, ra, bu = (nt.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'TexVoronoi', 'ValToRGB', 'Bump'))
    vo.inputs['Scale'].default_value = 0.75
    vo.feature = 'DISTANCE_TO_EDGE'
    nt.links.new(geo.outputs['Position'], vo.inputs['Vector'])
    ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = srgb('#3C3834'), srgb('#6E6963')
    ra.color_ramp.elements[1].position = 0.12
    nt.links.new(vo.outputs['Distance'], ra.inputs['Fac'])
    nt.links.new(ra.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    bu.inputs['Strength'].default_value, bu.inputs['Distance'].default_value = 0.5, 0.15
    nt.links.new(ra.outputs['Color'], bu.inputs['Height'])
    nt.links.new(bu.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
    grass = flat('grass', '#46603A', 1.0, g=(0.8, 0.65, 1.2, 0.4))
    ground(-70, 110, -60, 33, 0.02, cob)
    ground(-60, 19.4, 0.6, 90, 13.35, grass)
    ground(38.6, 100, 0.6, 32, 6.85, grass)
    ground(12, 110, 32.6, 100, 17.85, grass)
    if v == 'v3':
        ground(-90, 90, YS - 50, YS + 60, 0.02, cob)
        for size, x, h in SHOW:
            ground(x - 10, x - 0.6, YS + 0.6, YS + 10, h - 0.15, grass)

    def house(path, prefix, x, y, z, rot):
        obs, cx = group(os.path.join(ART, path), prefix)
        put(obs, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Translation((-cx, 0, 0)))
    house('kamienice/v3.glb', 't2f', -4, 20, 13.4, 0)
    house('kamienice/v3.glb', 't3f', -20, 20, 13.4, 0)
    house('domy-rzemieslnikow/v3.glb', 'ws', -42, 18, 13.4, 0)
    house('domy-rzemieslnikow/v3.glb', 'cot', 53, 15, 6.9, -8)
    house('domy-rzemieslnikow/v3.glb', 'ws', 74, 15, 6.9, 0)
    house('kamienice/v3.glb', 'tnw', 30, 47, 17.9, 0)
    house('dom-patrycjusza/v3.glb', 'pat', 56, 52, 17.9, 0)
    for p, x, y, r in (('v3_beczki', 73, -3.6, 0), ('v3_lawka', -3, -4.0, 0), ('v3_wozek', -20, -7, 60)):
        obs, cx = group(os.path.join(ART, 'meble-ulic', p + '.glb'))
        put(obs, Matrix.Translation((x, y, 0.05)) @ Matrix.Rotation(math.radians(r), 4, 'Z'))
    coat, skin = flat('coat', '#2A3A5C'), flat('skin', '#B99A80')
    for x, y, z in ((13.5, -7.0, 0), (24.5, 21.0, 0), (5.0, 3.5, 13.4)):
        for m, c, s in ((coat, (0, 0, 1.0), (1.4, 0.8, 2.0)), (coat, (0, 0, 2.95), (1.8, 1.0, 1.9)), (skin, (0, 0, 4.5), (1.0, 1.0, 1.1))):
            b = bmesh.new()
            bmesh.ops.create_cube(b, size=1.0)
            bmesh.ops.scale(b, vec=Vector(s), verts=b.verts)
            bmesh.ops.translate(b, vec=Vector(c) + Vector((x, y, z)), verts=b.verts)
            mesh(b, m, 'npc')
    rr = random.Random(5)
    pines = [flat(f'p{i}', c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(60):
        x, y = rr.uniform(-110, 170), rr.uniform(85, 150)
        h = rr.uniform(16, 26)
        b = bmesh.new()
        for k in range(3):
            q = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05, depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, 14 + h * (0.25 + k * 0.22))), verts=q['verts'])
        mesh(b, rr.choice(pines), 'pine')
    peak, snow = flat('peak', '#4A5874'), flat('snow', '#C9D3E2', 0.8)
    for k in range(14):
        a = math.radians(-95 + k * 14 + rr.uniform(-5, 5))
        d, h = rr.uniform(400, 540), rr.uniform(230, 350)
        for m, r0, dz, hh in ((peak, h * 0.8, h / 2 - 30, h), (snow, h * 0.25, h - 30 - h * 0.15, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=False, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((d * math.sin(a) + 20, d * math.cos(a), dz)), verts=b.verts)
            mesh(b, m, 'peak')
    # dusk: low warm light raking the walls from the left, cool sky; lamps of the street are render only
    light('SUN', (0, 0, 0), 2.6, (1.0, 0.77, 0.6), (math.radians(50), 0, math.radians(-30)))
    light('SUN', (0, 0, 0), 0.8, (0.55, 0.63, 0.9), (math.radians(35), 0, math.radians(60)))
    world('#5A6684', '#18203A', '#6E7088')
    cam = camera()
    cycles(samples, 1280, 800, pct)
    SHOTS = {       # eye, target, lens
        '1': ((36.0, -34.0, 6.2), (20.0, 4.0, 9.6), 21),       # the corner, the terraces behind it
        '2': ((-28.0, -21.0, 5.5), (-6.0, 1.0, 6.6), 24),      # along the middle wall
        '3': ((31.0, 9.0, 6.0), (32.5, 32.0, 10.2), 18),       # the tall wall at the lane's end
        '4': ((24.0, YS - 43.0, 8.0), (-0.5, YS, 8.5), 25),     # the corner posts
        'q': ((25.0, -6.5, 6.0), (20.0, 0.0, 6.5), 26),        # corner post close
        'w': ((10.5, -8.5, 4.5), (9.6, 0.0, 4.0), 24),         # hole, stain and moss close
        'v': ((3.0, -13.0, 6.0), (4.0, 0.0, 7.5), 22),         # the long middle piece
        's': ((-26.0, -9.0, 5.5), (-28.5, 0.0, 5.0), 24),      # the short middle piece
        'n': ((49.0, -17.0, 5.0), (60.0, 0.0, 3.6), 24),       # low wall
        'c': ((29.0, -11.0, 7.0), (20.0, 0.5, 7.0), 26),       # corner close
        'j': ((-24.0, -11.0, 6.0), (-24.0, 0.0, 6.5), 22),     # joints of three pieces
        'k': ((44.0, 14.0, 17.0), (44.0, 32.0, 12.5), 20),     # joints of the tall wall
        'o': ((52.0, -52.0, 52.0), (24.0, 14.0, 6.0), 26),     # from above
    }
    for s in shots.split(','):
        eye, tgt, lens = SHOTS[s]
        cam.location = eye
        cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.view_settings.exposure = 0.55
        sc.render.filepath = os.path.join(HERE, f'{v}_{s}.png') if s in '1234' else f'/tmp/opo_{v}_{s}.png'
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


if __name__ == '__main__':
    a = sys.argv[1:]
    render(a[0], a[1] if len(a) > 1 else '1,2,3', int(a[2]) if len(a) > 2 else 24, int(a[3]) if len(a) > 3 else 100)
