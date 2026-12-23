"""Card scenes for miasto.zejscia (never exported): the Healer's Stairs between two terraces and the lower half of the
Royal Ramp, laid as WPISY.md says. Cycles.

    python3 scene.py <v1|v2|v3> [shots 1,2,3] [samples] [pct]     -> <v>_<shot>.png (other shots: /tmp/zej/)

The stones carry a faint grain here, a stand-in for Roblox's Slate / Grass materials; the GLBs hold flat colours.
"""
import bpy, bmesh, math, os, random, subprocess, sys
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build as B          # noqa: E402
kit = B.kit
TMP = '/tmp/zej'
os.makedirs(TMP, exist_ok=True)
FIRE = False               # v3: the flames keep their colour
RX = 200.0                 # the ramp's scene stands here


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c), 1)


def grain(m, scale, lo, hi, bump):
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
    b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = bump, 0.12
    nt.links.new(n.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal'])


def magenta(m):
    """Check: back faces glow magenta (Roblox does not draw them)."""
    nt = m.node_tree
    gm, em, mi = (nt.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'Emission', 'MixShader'))
    em.inputs['Color'].default_value = (1, 0, 1, 1)
    nt.links.new(gm.outputs['Backfacing'], mi.inputs[0])
    nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mi.inputs[1])
    nt.links.new(em.outputs[0], mi.inputs[2])
    nt.links.new(mi.outputs[0], nt.nodes['Material Output'].inputs['Surface'])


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


def dress(o):
    kind = o.name.split('__')[-1].split('.')[0]
    for m in o.data.materials:
        p = m.node_tree.nodes['Principled BSDF']
        if kind == 'Neon':
            p.inputs['Emission Color'].default_value = p.inputs['Base Color'].default_value
            p.inputs['Emission Strength'].default_value = 4.0
            if FIRE and 'ogien' in m.name and '_ogien' in o.name and o.name.startswith('zej'):       # true to #FFB35C at this exposure, not burnt out to cream
                p.inputs['Base Color'].default_value = (0, 0, 0, 1)
                p.inputs['Emission Strength'].default_value = 0.72
                p.inputs['Specular IOR Level'].default_value = 0
        elif not p.inputs['Base Color'].is_linked:
            m.use_backface_culling = False
            if kind in ('Slate', 'Brick', 'Ground', 'Cobblestone'):
                grain(m, 1.7, 0.74, 1.18, 0.35)
            elif kind in ('Wood', 'WoodPlanks'):
                grain(m, 2.2, 0.7, 1.25, 0.25)
            elif kind == 'Grass':
                grain(m, 1.6, 0.62, 1.2, 0.3)
        if os.environ.get('ZEJ_BF'):
            magenta(m)


def glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    bpy.context.view_layer.update()
    for o in obs:
        o['m'] = [x for r in o.matrix_world for x in r]
        dress(o)
        for c in list(o.users_collection):
            c.objects.unlink(o)
    return obs


def put(obs, M):
    for o in obs:
        n = bpy.data.objects.new('i', o.data)
        a = list(o['m'])
        n.matrix_world = M @ Matrix([a[i:i + 4] for i in (0, 4, 8, 12)])
        bpy.context.scene.collection.objects.link(n)


def at(x, y, z, turn=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')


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


def branch(name, path):
    """A file of an unmerged branch, once, into /tmp."""
    out = os.path.join(TMP, os.path.basename(path))
    if not os.path.exists(out):
        with open(out, 'wb') as f:
            f.write(subprocess.check_output(['git', 'show', f'origin/zespol/miasto/{name}:{path}'], cwd=HERE))
    return out


def render(v, shots, samples, pct):
    global FIRE
    FIRE = v == 'v3'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    K_ = B.SLOPE['krolewska']
    M = {n: glb(os.path.join(HERE, f'{v}_{n}.glb')) for n in B.MODELS[v] if n != 'balustrada_zachodnia'}
    B.MODELS[v]['schody']()
    glow = [Vector(p) for p in B.LIGHTS]
    put(M['schody'], Matrix())
    B.MODELS[v]['slup']()
    lamp = Vector(B.LIGHTS[0])
    # the Royal Ramp: paving in 6 pieces (66.61 along the slope / 66 of model), posts every 11, a balustrade between two
    pitch = math.atan(K_)
    ln = math.hypot(66, 9)
    for i in range(6):
        c = 11 * i + 5.5
        put(M['nawierzchnia'], Matrix.Translation((RX, c, c * K_ + 0.1)) @ Matrix.Rotation(pitch, 4, 'X') @ Matrix.Diagonal((1, ln / 66, 1, 1)))
    if v == 'v3':              # four posts a side, two balustrades between them, a threshold at the foot
        posts = [2 + 62 / 3 * i for i in range(4)]
        rails = [2 + 62 / 3 * i + d for i in range(3) for d in (0.5 + B.ROYAL / 2, 0.5 + B.ROYAL * 1.5)]
        put(M['prog'], at(RX, 0, 0))
    else:
        posts, rails = [11 * i for i in range(7)], [11 * i + 5.5 for i in range(6)]
    for c in rails:
        for s in (-1, 1):
            put(M['balustrada_krolewska'], at(RX + s * 9.7, c, c * K_ + 0.1, 90))
    for t in posts:
        for s in (-1, 1):
            p = Vector((RX + s * 9.9, t, t * K_ + 0.1))
            put(M['slup'], Matrix.Translation(p))
            glow.append(p + lamp)
    # the ramp's sides (render only: in the game the retaining walls of the plan, cut to the slope)
    g, rng = kit.Geo('bok'), random.Random(3)
    for s in (-1, 1):
        x = 10.1
        side = lambda k, pts, off=0.0: B.side(g, k, s * x, s, pts, off)
        side('fuga', [(-0.8, -1), (66, -1), (66, 9 - 0.2), (-0.8, 0)])
        f = B.Face(g, rng, s * x, s)
        f.stones([-1, 0.2, 1.6, 3.0, 4.3, 5.6, 7.0, 8.3, 9.6], -0.6, 66, 2.6, [((66, 9 - 0.25), (0, -0.25))], damp=0.3)
        for y, l in ((15, 1.2), (28, 2.3), (39, 3), (55, 4)):
            f.stain(y, y * K_ - 0.4, l, 1.1, 1)
    coll = bpy.data.collections.new('bok')
    sc.collection.children.link(coll)
    for o in g.build(coll):
        dress(o)
        o.location.x = RX

    def ground(x0, x1, y0, y1, z, mats, wob=0.1, step=2.0):
        b = bmesh.new()
        nx, ny = max(1, int((x1 - x0) / step)), max(1, int((y1 - y0) / step))
        gr = [[b.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z + wob * noise.noise(Vector((i * 0.7 + x0, j * 0.7, z))))) for j in range(ny + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for j in range(ny):
                b.faces.new((gr[i][j], gr[i + 1][j], gr[i + 1][j + 1], gr[i][j + 1]))
        return mesh(b, mats, 'ground')
    cob = flat('cob', '#6A6662', 0.95)
    nt = cob.node_tree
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
    # stairs: the ground of Logic/TownTerrain: 0 below, 9 above from y 23
    ground(-60, 60, -50, 23, -0.08, cob, 0.05)
    for s in (-1, 1):
        a, b = sorted((s * 7.5, s * 60))
        ground(a, b, 23.6, 60, 8.9, grass)
    ground(-7.6, 7.6, 29.15, 60, 8.96, cob, 0.03)
    ground(-60, 60, 60, 120, 8.95, grass)
    ground(RX - 70, RX + 70, -50, 64, -0.08, cob, 0.05)
    ground(RX - 70, RX - 10.2, 63.5, 130, 8.9, grass)
    ground(RX + 10.2, RX + 70, 63.5, 130, 8.9, grass)
    ground(RX - 10.3, RX + 10.3, 66, 130, 9.0, cob, 0.03)

    opo = lambda n: glb(branch('mur-oporowy-v1', f'art/zespol/miasto/mur-oporowy/v3_{n}.glb'))
    low22, low9 = opo('niski_22'), opo('niski_9')
    def wall(x0, x1, y, h=9.0):
        n = max(1, round((x1 - x0) / 20))
        L = (x1 - x0) / n
        for i in range(n):
            t, m = (low22, 22) if L > 13 else (low9, 9)
            e = 0.0012 * i
            put(t, Matrix.Translation((x0 + L * (i + 0.5), y + e, e)) @ Matrix.Diagonal(((L + 1.2) / m, h / 8, h / 8, 1)))
    for s in (-1, 1):
        a, b = sorted((s * 7.9, s * 60))
        wall(a, b, 23.4)
        a, b = sorted((RX + s * 10.6, RX + s * 70))
        wall(a, b, 63.4)

    def house(path, prefix, x, y, z, rot):
        obs = [o for o in glb(os.path.join(ART, path)) if prefix is None or o.name.startswith(prefix)]
        ps = [Matrix([list(o['m'])[i:i + 4] for i in (0, 4, 8, 12)]) @ q.co for o in obs for q in o.data.vertices]
        cx = (min(p.x for p in ps) + max(p.x for p in ps)) / 2
        put(obs, at(x, y, z, rot) @ Matrix.Translation((-cx, 0, 0)))
    for p, n, x, y, z, r in (('kamienice/v3.glb', 't2f', -21, 40, 8.9, 0), ('kamienice/v3.glb', 't3f', 22, 42, 8.9, 0), ('domy-rzemieslnikow/v3.glb', 'ws', 0, 66, 8.9, 0), ('kamienice/v3.glb', 'tnw', -40, 42, 8.9, 0),
                             ('domy-rzemieslnikow/v3.glb', 'cot', 44, 40, 8.9, 0), ('domy-rzemieslnikow/v3.glb', 'ws', -33, -20, 0, 70), ('kamienice/v3.glb', 't2f', 33, -22, 0, -70), ('domy-rzemieslnikow/v3.glb', 'cot', 0, -46, 0, 180),
                             ('kamienice/v3.glb', 't3f', RX - 25, 84, 8.9, 0), ('kamienice/v3.glb', 't2f', RX + 24, 82, 8.9, 0), ('dom-patrycjusza/v3.glb', 'pat', RX, 112, 8.9, 0), ('domy-rzemieslnikow/v3.glb', 'ws', RX - 34, 34, 0, 60), ('kamienice/v3.glb', 't2f', RX + 36, 30, 0, -75)):
        house(p, n, x, y, z, r)
    coat, skin = flat('coat', '#2A3A5C'), flat('skin', '#B99A80')
    for x, y, z in ((-3.2, 11.6, 10 * B.R), (RX + 3.5, 27.0, 27 * K_ + 0.1), (-13.0, 6.0, 0)):       # stand-in walkers, 5.05 high
        for m, c, s in ((coat, (0, 0, 1.0), (1.4, 0.8, 2.0)), (coat, (0, 0, 2.95), (1.8, 1.0, 1.9)), (skin, (0, 0, 4.5), (1.0, 1.0, 1.1))):
            b = bmesh.new()
            bmesh.ops.create_cube(b, size=1.0)
            bmesh.ops.scale(b, vec=Vector(s), verts=b.verts)
            bmesh.ops.translate(b, vec=Vector(c) + Vector((x, y, z)), verts=b.verts)
            mesh(b, m, 'npc')
    rr = random.Random(5)
    pines = [flat(f'p{i}', c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for i in range(90):
        x, y = rr.uniform(-90, 90) + (RX if i % 2 else 0), rr.uniform(92, 150)
        if i % 2 and abs(x - RX) < 24:
            continue
        h = rr.uniform(16, 26)
        b = bmesh.new()
        for k in range(3):
            q = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05, depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, 9 + h * (0.25 + k * 0.22))), verts=q['verts'])
        mesh(b, rr.choice(pines), 'pine')
    peak, snow = flat('peak', '#4A5874'), flat('snow', '#C9D3E2', 0.8)
    for k in range(16):
        a = math.radians(-105 + k * 14 + rr.uniform(-5, 5))
        d, h = rr.uniform(430, 560), rr.uniform(230, 350)
        for m, r0, dz, hh in ((peak, h * 0.8, h / 2 - 30, h), (snow, h * 0.25, h - 30 - h * 0.15, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=False, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((d * math.sin(a) + 100, d * math.cos(a), dz)), verts=b.verts)
            mesh(b, m, 'peak')
    light('SUN', (0, 0, 0), 2.1, (1.0, 0.77, 0.6), (math.radians(52), 0, math.radians(-38)))
    light('SUN', (0, 0, 0), 0.7, (0.55, 0.63, 0.9), (math.radians(35), 0, math.radians(60)))
    for p in glow:                 # the bloom of Roblox's Neon, render only
        light('POINT', p + Vector((0, 0, 0.9)), 55, (1.0, 0.68, 0.36), size=0.6)
    w = bpy.data.worlds.new('sky')
    sc.world = w
    w.use_nodes = True
    n = w.node_tree
    tc, sp, r = (n.nodes.new('ShaderNode' + k) for k in ('TexCoord', 'SeparateXYZ', 'ValToRGB'))
    n.links.new(tc.outputs['Generated'], sp.inputs['Vector'])
    r.color_ramp.elements[0].color = srgb('#5A6684')
    r.color_ramp.elements[1].position = 0.5
    r.color_ramp.elements[1].color = srgb('#18203A')
    r.color_ramp.elements.new(0.08).color = srgb('#6E7088')
    n.links.new(sp.outputs['Z'], r.inputs['Fac'])
    n.links.new(r.outputs['Color'], n.nodes['Background'].inputs['Color'])
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 3000
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 4, 2, 1
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, pct
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.55
    SHOTS = {       # eye, target, lens
        '1': ((9.5, -17.5, 6.4), (0.2, 9.0, 5.6), 24),            # the stairs from below
        '2': ((-5.0, 39.5, 21.5), (0.6, 15.0, 4.5), 25),           # from above
        '3': ((RX + 16.5, -14.0, 7.2), (RX - 0.5, 24.0, 4.2), 24),  # the Royal Ramp
        'a': ((2.5, -1.5, 5.0), (6.6, 5.5, 2.6), 26),             # steps and parapet close
        'b': ((15.0, 4.0, 6.0), (7.2, 13.5, 5.2), 22),            # the cheek, a bowl
        'c': ((3.2, -5.0, 4.6), (7.0, -0.4, 3.4), 30),            # post and trough
        'd': ((RX + 4.0, 5.0, 5.0), (RX + 9.6, 11.0, 3.2), 26),   # balustrade meets post
        'e': ((RX, 6.0, 6.5), (RX - 2.5, 14.5, 1.6), 24),         # paving
        'f': ((RX + 19.0, 14.0, 6.0), (RX + 10, 24.0, 4.0), 24),  # balustrade from outside
        'g': ((0.0, 23.0, 14.5), (6.6, 27.5, 11.0), 22),          # head of the stairs
        'h': ((3.6, -5.6, 5.0), (6.6, 1.0, 3.2), 26),             # the right post, sill and first trough
        'p': ((RX + 3.5, -5.5, 3.6), (RX + 8.6, 1.2, 0.3), 26),   # the ramp's foot: gutter, threshold, corner stone
        'm': ((RX + 5.6, 5.0, 3.4), (RX + 9.4, 8.6, 1.9), 34),    # moss at the balusters
        's': ((34.0, 4.0, 14.0), (0.0, 13.0, 5.0), 24),           # silhouette from the side
        'l': ((-15.0, 8.0, 7.0), (-7.4, 15.0, 5.0), 22),          # the other cheek
    }
    for s in shots.split(','):
        eye, tgt, lens = SHOTS[s]
        cam.location = eye
        cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.render.filepath = os.path.join(HERE, f'{v}_{s}.png') if s in '123' else f'{TMP}/{v}_{s}.png'
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


if __name__ == '__main__':
    a = sys.argv[1:]
    render(a[0], a[1] if len(a) > 1 else '1,2,3', int(a[2]) if len(a) > 2 else 24, int(a[3]) if len(a) > 3 else 100)
