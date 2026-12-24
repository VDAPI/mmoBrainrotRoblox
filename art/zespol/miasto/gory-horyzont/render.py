"""Renders of the four massifs behind a stand-in town (plain roofs), with the haze of docs/wyglad/STYL.md."""
import bpy, math, os, random
from mathutils import Vector
import build

HAZE = {}


def srgb(h):
    return build.rgb(h)


def haze(mt, col, k):
    """Mixes the surface towards the haze colour by distance from the camera."""
    nt = mt.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    src = out.inputs[0].links[0].from_socket
    if mt.name in HAZE:
        em, mu = HAZE[mt.name]
    else:
        cam, mu, ex, sub = (nt.nodes.new(t) for t in ('ShaderNodeCameraData', 'ShaderNodeMath', 'ShaderNodeMath',
                                                    'ShaderNodeMath'))
        em, mix = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeMixShader')
        mu.operation, ex.operation, sub.operation = 'MULTIPLY', 'EXPONENT', 'SUBTRACT'
        nt.links.new(cam.outputs['View Distance'], mu.inputs[0])
        nt.links.new(mu.outputs[0], ex.inputs[0])
        sub.inputs[0].default_value = 1
        nt.links.new(ex.outputs[0], sub.inputs[1])
        nt.links.new(sub.outputs[0], mix.inputs[0])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        HAZE[mt.name] = (em, mu)
    em.inputs[0].default_value = col
    mu.inputs[1].default_value = -k


def mat(name, col, glow=0.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    b = mt.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(col)
    b.inputs['Roughness'].default_value = 0.9
    if glow:
        b.inputs['Emission Color'].default_value = srgb(col)
        b.inputs['Emission Strength'].default_value = glow
    return mt


def solid(name, vs, fs, mt):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(mt)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(x, y, z, w, d, h, mt):
    vs = [(x + a * w / 2, y + b * d / 2, z + c * h) for c in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return solid('b', vs, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], mt)


def town():
    r = random.Random(4)
    wall, stone, win = mat('tynk', 'CFC7B6'), mat('kamien', '8E8C88'), mat('okno', 'FFB35C', 3)
    roofs = [mat('dach', '343B47'), mat('dach2', '4B3A35')]
    green, pine = mat('trawa', '557A45'), mat('sosna', '24442F')
    solid('ziemia', [(-6000, -900, 0), (6000, -900, 0), (6000, 6000, 0), (-6000, 6000, 0)], [(0, 1, 2, 3)], green)
    for row in range(6):
        y = 60 + row * 48
        x = -330 + r.uniform(0, 20)
        while x < 330:
            w, d, h = r.uniform(20, 30), r.uniform(20, 26), r.uniform(15, 24)
            if abs(x + 9 * row) > 13 + 13 * row:      # the street opens into a square
                box(x, y, 0, w, d, h, wall)
                rh, o = r.uniform(12, 18), 2
                mt = r.choice(roofs)
                a, b = w / 2 + o, d / 2 + o
                turn = r.random() < 0.5
                top = [(x, y - b, h + rh), (x, y + b, h + rh)] if turn else [(x - a, y, h + rh), (x + a, y, h + rh)]
                vs = [(x - a, y - b, h), (x + a, y - b, h), (x + a, y + b, h), (x - a, y + b, h)] + top
                solid('dach', vs, [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)] if turn else
                      [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], mt)
                for k in (-0.25, 0.25):
                    if r.random() < 0.6:
                        box(x + k * w, y - d / 2 - 0.1, h * r.choice((0.2, 0.62)), 2.6, 0.3, 4, win)
            x += w + r.uniform(6, 14)
    box(-150, 330, 0, 22, 22, 66, stone)                    # the town hall's tower
    solid('helm', [(-163, 317, 66), (-137, 317, 66), (-137, 343, 66), (-163, 343, 66), (-150, 330, 96)],
          [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], roofs[0])
    box(0, 372, 0, 760, 8, 26, stone)
    for i in range(420):                                   # wooded foothills in front of the rock
        x, y, h = r.uniform(-1500, 1500), r.uniform(430, 1020), r.uniform(24, 44)
        n = 5
        solid('s', [(x + h * .3 * math.cos(6.283 * k / n), y + h * .3 * math.sin(6.283 * k / n), 0) for k in range(n)]
              + [(x, y, h)], [(k, (k + 1) % n, n) for k in range(n)], pine)


def sky(top, low, strength):
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    g, s, ramp = (nt.nodes.new(t) for t in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeValToRGB'))
    nt.links.new(g.outputs['Incoming'], s.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'MULTIPLY'
    inv.inputs[1].default_value = -1
    nt.links.new(s.outputs[2], inv.inputs[0])
    nt.links.new(inv.outputs[0], ramp.inputs[0])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = srgb(low), srgb(top)
    ramp.color_ramp.elements[1].position = 0.6
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength


def shot(path, cam, look, fov, px, spp):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('c')
    c.clip_end = 9000
    if fov:
        c.angle = math.radians(fov)
    else:
        c.type, c.ortho_scale = 'ORTHO', 2100
    ob = bpy.data.objects.new('c', c)
    sc.collection.objects.link(ob)
    ob.location = cam
    ob.rotation_euler = (Vector(look) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = ob
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising = int(spp), True
    sc.cycles.max_bounces = 3
    sc.render.resolution_x, sc.render.resolution_y = int(px), int(int(px) * 9 / 16)
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def sun(col, power, az, el):
    """The light comes from the azimuth `az` (0 = behind the camera, + = from the right) at the height `el`."""
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(o)
    d = bpy.data.lights.new('s', 'SUN')
    d.color, d.energy, d.angle = srgb(col)[:3], power, 0.02
    ob = bpy.data.objects.new('s', d)
    bpy.context.scene.collection.objects.link(ob)
    a, e = math.radians(az), math.radians(el)
    ob.rotation_euler = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) \
        .to_track_quat('Z', 'Y').to_euler()


def place(obs, x, y, turn=0.0, z=0.0):
    for o in obs:
        o.location, o.rotation_euler = (x, y, z), (0, 0, turn)


def fog(col, k):
    for mt in bpy.data.materials:
        if mt.use_nodes:
            haze(mt, srgb(col), k)


def run(all_, px=1280, spp=96, out=None):
    out = out or build.HERE
    # a sheet of the four seen square from the front (a and d above, b and c below), no haze
    for n, x, z in (('a', -520, 590), ('d', 500, 590), ('b', -440, 0), ('c', 580, 0)):
        place(all_[n], x, 2.5 * z, z=z)                      # the upper pair stands back: no shadow on the lower
    sky('5B7CA6', 'C2CEDC', 0.75), sun('FFF1DC', 3.2, 60, 38)
    shot(os.path.join(out, 'v2_3.png'), (0, -3000, 570), (0, 0, 570), 0, px, spp)
    grey = mat('tlo', '6F7B68')
    floor = solid('tlo', [(-9e3, -4e3, 0), (9e3, -4e3, 0), (9e3, 9e3, 0), (-9e3, 9e3, 0)], [(0, 1, 2, 3)], grey)
    for n, x, y in (('d', -1330, 60), ('a', -520, 160), ('b', 420, 0), ('c', 1290, 120)):
        place(all_[n], x, y)
    shot(os.path.join(out, 'v2_4.png'), (-1150, -950, 330), (-500, 160, 235), 56, px, spp)
    bpy.data.objects.remove(floor)
    town()
    for n, deg, dist in (('d', -38, 1500), ('a', -14, 1300), ('b', 11, 1650), ('c', 31, 1300)):
        a = math.radians(deg)
        place(all_[n], dist * math.sin(a), dist * math.cos(a), -a)
    eye, look = (0, -40, 40), (0, 1000, 190)
    sky('16203A', '7C8CB0', 0.8), sun('FFAA78', 1.5, -75, 16), fog('6D7FA6', 0.00050)
    shot(os.path.join(out, 'v2_1.png'), eye, look, 92, px, spp)
    sky('4C7DB8', 'C4D4E4', 0.9), sun('FFF4E1', 3.0, 55, 42), fog('AFC3DA', 0.00050)
    shot(os.path.join(out, 'v2_2.png'), eye, look, 92, px, spp)
    shot(os.path.join(out, 'v2_5.png'), (4, 62, 6), (-90, 1000, 250), 80, px, spp)
