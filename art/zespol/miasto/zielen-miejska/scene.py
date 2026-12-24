"""Test renders of miasto.zielen-miejska (never exported), Cycles, the game's dusk.
    python3 scene.py <1,2,3,4> [samples] [percent] [out dir]      BF=1: back faces in magenta
1 four hedge modules end to end from a player's eyes; 2 the tufts where the cobbles end; 3 every model with today's hedge;
4 the hedge row from the game's camera."""
import bpy, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import srgb, VER

shots = sys.argv[1].split(',') if len(sys.argv) > 1 else ['1', '2', '3']
samples = int(sys.argv[2]) if len(sys.argv) > 2 else 32
pct = int(sys.argv[3]) if len(sys.argv) > 3 else 100
OUT = sys.argv[4] if len(sys.argv) > 4 else HERE
BF = os.environ.get('BF')


def flat(name, hx, emit=0):
    m = bpy.data.materials.new(name)
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*srgb(hx), 1)
    p.inputs['Roughness'].default_value = 0.95
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(hx), 1)
        p.inputs['Emission Strength'].default_value = emit
    return m


def ground_mat():
    """grass and cobbles meeting in a soft line at y = 0, like the terrain's own blend"""
    m = bpy.data.materials.new('ground')
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    p = N['Principled BSDF']
    p.inputs['Roughness'].default_value = 0.95
    tc, vo, ve, no, mx, sx, add, ramp, joint, tone = (N.new('ShaderNode' + k) for k in (
        'TexCoord', 'TexVoronoi', 'TexVoronoi', 'TexNoise', 'Mix', 'SeparateXYZ', 'Math', 'ValToRGB', 'ValToRGB', 'Mix'))
    bw = N.new('ShaderNodeRGBToBW')
    ve.feature = 'DISTANCE_TO_EDGE'
    for v in (vo, ve):
        v.inputs['Scale'].default_value = 0.8
        L.new(tc.outputs['Object'], v.inputs['Vector'])
    no.inputs['Scale'].default_value = 0.35
    L.new(tc.outputs['Object'], no.inputs['Vector'])
    e = joint.color_ramp.elements
    e[0].position, e[0].color = 0.02, (*srgb('#4C4A47'), 1)
    e[1].position, e[1].color = 0.07, (*srgb('#6F6C68'), 1)
    L.new(ve.outputs['Distance'], joint.inputs['Fac'])
    tone.data_type = mx.data_type = 'RGBA'
    tone.blend_type = 'MULTIPLY'
    tone.inputs['Factor'].default_value = 0.4
    L.new(joint.outputs['Color'], tone.inputs[6])
    L.new(vo.outputs['Color'], bw.inputs[0])
    L.new(bw.outputs[0], tone.inputs[7])
    L.new(tc.outputs['Object'], sx.inputs[0])
    add.operation = 'MULTIPLY_ADD'
    add.inputs[1].default_value = 2.2
    L.new(no.outputs['Fac'], add.inputs[0])
    L.new(sx.outputs['Y'], add.inputs[2])
    r = ramp.color_ramp.elements
    r[0].position, r[0].color = 0.55, (0, 0, 0, 1)
    r[1].position, r[1].color = 1.0, (1, 1, 1, 1)
    L.new(add.outputs[0], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], mx.inputs['Factor'])
    L.new(tone.outputs[2], mx.inputs[6])
    mx.inputs[7].default_value = (*srgb('#456A37'), 1)
    L.new(mx.outputs[2], p.inputs['Base Color'])
    return m


def grain(m):
    """a stand-in for Roblox's Grass / Slate grain"""
    if m.get('g') or BF:
        return
    m['g'] = 1
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    c = p.inputs['Base Color'].default_value[:3]
    tc, n, r = (nt.nodes.new('ShaderNode' + k) for k in ('TexCoord', 'TexNoise', 'ValToRGB'))
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = 5, 5
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.3, (*(x * 0.85 for x in c), 1)
    e[1].position, e[1].color = 0.7, (*(x * 1.12 for x in c), 1)
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], p.inputs['Base Color'])


def back(m):
    nt = m.node_tree
    g, e, x = nt.nodes.new('ShaderNodeNewGeometry'), nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeMixShader')
    e.inputs['Color'].default_value = (1, 0, 1, 1)
    nt.links.new(g.outputs['Backfacing'], x.inputs[0])
    nt.links.new(nt.nodes['Principled BSDF'].outputs[0], x.inputs[1])
    nt.links.new(e.outputs[0], x.inputs[2])
    nt.links.new(x.outputs[0], nt.nodes['Material Output'].inputs[0])


LIB = {}


def put(name, x, y, turn=0, sx=1, s=1, z=0):
    if name not in LIB:
        path = name if name.endswith('.glb') else os.path.join(HERE, f'{VER}_{name}.glb')
        old = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in old]
        LIB[name] = [(o.data, o.matrix_world.copy()) for o in new if o.type == 'MESH']
        for me, _ in LIB[name]:
            for m in me.materials:
                grain(m)
                if BF:
                    back(m)
        for o in new:
            bpy.data.objects.remove(o)
    root = bpy.data.objects.new('i', None)
    bpy.context.collection.objects.link(root)
    root.location, root.rotation_euler, root.scale = (x, y, z), (0, 0, math.radians(turn)), (sx * s, s, s)
    for me, mw in LIB[name]:
        o = bpy.data.objects.new('p', me)
        o.parent, o.matrix_local = root, mw
        bpy.context.collection.objects.link(o)


def box(m, c, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = bpy.context.object
    o.scale = size
    o.data.materials.append(m)


def player(x, y):
    box(flat('pants', '#2B2A33'), (x, y, 1), (1.6, 0.9, 2))
    box(flat('shirt', '#2F4652'), (x, y, 3), (2, 1, 2))
    box(flat('skin', '#B08A6A'), (x, y, 4.6), (1.1, 1.1, 1.2))


def setup(eye, at, lens, w=1280, h=720):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    LIB.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, pct
    sc.view_settings.view_transform = 'Standard'
    wo = bpy.data.worlds.new('w')
    sc.world = wo
    b = wo.node_tree.nodes['Background']
    b.inputs[0].default_value, b.inputs[1].default_value = (*srgb('#6F84AE'), 1), 1.0
    su = bpy.data.lights.new('s', 'SUN')
    su.energy, su.color, su.angle = 3.1, (1, 0.85, 0.7), 0.05
    o = bpy.data.objects.new('s', su)
    o.rotation_euler = (math.radians(52), 0, math.radians(-38))
    bpy.context.collection.objects.link(o)
    cam = bpy.data.cameras.new('c')
    cam.lens = lens
    c = bpy.data.objects.new('c', cam)
    c.location = eye
    c.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.collection.objects.link(c)
    sc.camera = c
    bpy.ops.mesh.primitive_plane_add(size=240)
    bpy.context.object.data.materials.append(ground_mat())


OLD = os.path.join(os.path.dirname(HERE), 'lzejsze', 'zywoplot.glb')
ROW = ('city_hedge_garden_02', 'city_hedge_garden_03', 'city_hedge_garden_02', 'city_hedge_garden_03')


def row(y):
    for i, n in enumerate(ROW):
        put(n, -12 + 8 * i, y, 180 if i == 2 else 0)


for sh in shots:
    if sh == '1':
        setup((-9, -9.5, 6), (-1.5, 4, 1.2), 24)
        row(4)
        player(9, 1)
    elif sh == '2':
        setup((-6.5, -9, 6), (0.5, 0.2, 0.2), 28)
        rr = random.Random(4)
        x = -12
        for i in range(9):
            put('city_edge_tuft_0%d' % (1, 3, 2, 1, 2, 3, 2, 1, 3)[i], x, rr.uniform(-0.3, 0.3), rr.uniform(-8, 8), 1, rr.uniform(0.9, 1.1))
            x += rr.uniform(3.6, 5.2)
        player(7.5, -4)
    elif sh == '3':
        setup((0, -13, 6), (0, 2, 1), 27)
        put('city_hedge_garden_02', -8.6, 4)
        put('city_hedge_garden_03', 0, 4)
        put(OLD, 8.6, 4)
        for i in (1, 2, 3):
            put('city_edge_tuft_0%d' % i, -10 + 5 * i, -2)
    elif sh == '4':
        setup((-14, -22, 17), (0, 3, 1), 32)
        row(4)
        put('city_hedge_garden_02', 21, 4, 0, 12.5 / 8)
        player(4, -3)
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 88
    sc.render.filepath = os.path.join(OUT, f'{VER}_{sh}.jpg')
    bpy.ops.render.render(write_still=True)
