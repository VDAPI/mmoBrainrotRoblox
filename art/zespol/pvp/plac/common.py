"""Scene finishing for the square builds: split the bmesh into one mesh per Roblox material (`<part>__<Material>`),
export the GLB, and render style C "cold dusk" shots with Cycles (same light recipe as miasto koszary v04)."""
import bpy, bmesh, os, math, time, random
from mathutils import Vector
import lib
from lib import bm, MATS, make_material, hexlin, look_at, haze_material, FIRES, T, S, R

EXTRA = {
    'marmur': ('#D9D3C7', 0.55, 0.0, 0, 'Marble'),
    'marmur_cien': ('#B8B1A3', 0.6, 0.0, 0, 'Marble'),
    'kamien_bialy': ('#B5AE9F', 0.85, 0.0, 0, 'Limestone'),
    'mz_czerw': ('#6B302D', 0.8, 0.0, 0, 'Slate'),
    'mz_granat': ('#2B3756', 0.8, 0.0, 0, 'Slate'),
    'mz_krem': ('#CFC5AC', 0.8, 0.0, 0, 'Slate'),
    'mz_zloto': ('#A88A45', 0.6, 0.3, 0, 'Slate'),
    'runa': ('#9AD4FF', 0.5, 0.0, 4.0, 'Neon'),
    'braz_jasny': ('#5C4F3B', 0.48, 0.55, 0, 'Metal'),
}
lib.add_mats(EXTRA)
SMOOTH = set()  # material names whose mesh gets one subdivision level (statues: braz/marmur)


def finalize(prefix, out_dir, glb_name=None):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sc = bpy.context.scene
    col = bpy.data.collections.new(prefix)
    sc.collection.children.link(col)
    tris = 0
    objs = []
    for i, name in enumerate(MATS):
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != i], context='FACES')
        if not b2.faces:
            b2.free()
            continue
        for f in b2.faces:
            f.material_index = 0
        hx, ro, mt, em, rbx = MATS[name]
        oname = '%s__%s' % (name, rbx)
        me = bpy.data.meshes.new(oname)
        b2.to_mesh(me)
        b2.free()
        me.materials.append(make_material(prefix + '_' + name, hx, ro, mt, em))
        ob = bpy.data.objects.new(oname, me)
        col.objects.link(ob)
        if name in SMOOTH:
            md = ob.modifiers.new('sub', 'SUBSURF')
            md.levels = 1
            md.render_levels = 1
        objs.append(ob)
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
    print('TRIS', tris, 'MESHES', len(objs))
    if glb_name:
        glb = os.path.join(out_dir, glb_name)
        bpy.ops.object.select_all(action='DESELECT')
        for ob in objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        print('GLB', glb, os.path.getsize(glb))
    return sc, tris


def sky(sc, strength=1.6):
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = hexlin('#2A3550')
    cr.elements[1].position = 0.5
    cr.elements[1].color = hexlin('#1A2236')
    cr.elements.new(0.02).color = hexlin('#4A5A7E')
    cr.elements.new(0.12).color = hexlin('#2E3B5A')
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength


def point(sc, name, loc, energy, color=(1.0, 186 / 255, 110 / 255), soft=0.8):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = soft
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    sc.collection.objects.link(lo)


def spot(sc, name, loc, target, energy, angle=40, color=(1.0, 0.8, 0.6)):
    ld = bpy.data.lights.new(name, 'SPOT')
    ld.energy = energy
    ld.color = color
    ld.spot_size = math.radians(angle)
    ld.spot_blend = 0.6
    ld.shadow_soft_size = 1.0
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    sc.collection.objects.link(lo)
    look_at(lo, target)


def setup(sc, samples, res, sun_energy=1.4, sun_az=-155, sun_el=9, exposure=0.25):
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = exposure
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = sun_energy
    sun_d.angle = math.radians(2.0)
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(sun_el), math.radians(sun_az)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    # cool fill from the sky side so the statues' shadow sides keep their form
    fill = bpy.data.lights.new('fill', 'SUN')
    fill.energy = 0.35
    fill.color = (0.55, 0.65, 0.95)
    fo = bpy.data.objects.new('fill', fill)
    sc.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(50), 0, math.radians(30))
    for k, (x, y, z) in enumerate(FIRES):
        point(sc, 'fire%d' % k, (x, y, z), 2600, (1.0, 0.62, 0.32))
    sky(sc)
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def shoot(sc, cam, shots, which, out_fmt):
    for k in which:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        look_at(cam, tgt)
        sc.render.filepath = out_fmt % k
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's')


def backdrop(sc, center=(0, 0), ground_z=0.0, radius=300, seed=4, skip=None, gfun=None):
    """Render-only surroundings: rolling grass, pines and distant snowy peaks (copied recipe from koszary)."""
    objs = []

    def obj(name, bmx, mat):
        me = bpy.data.meshes.new(name)
        bmx.to_mesh(me)
        bmx.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        objs.append(o)
        return o

    def st(a, b, x):
        t = max(0.0, min(1.0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)

    def far(x, y):
        d = math.hypot(x - center[0], y - center[1])
        z = (gfun(x, y) if gfun else ground_z)
        z += 14.0 * st(90.0, 220.0, d) * (0.55 + 0.45 * math.sin(x * 0.021 + 0.6) * math.cos(y * 0.018))
        return z

    g = bmesh.new()
    N = 120
    xs = [center[0] - radius * 2 + 4 * radius * i / N for i in range(N + 1)]
    ys = [center[1] - radius * 2 + 4 * radius * j / N for j in range(N + 1)]
    vv = [[g.verts.new((x, y, far(x, y) - 0.08)) for x in xs] for y in ys]
    for j in range(N):
        for i in range(N):
            if skip and any(skip(xs[a], ys[b]) for a in (i, i + 1) for b in (j, j + 1)):
                continue
            g.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    obj('terrain', g, haze_material('grass', '#3F5B36', 1.0, dist=900.0, haze='#3A4A6A'))
    r = random.Random(seed)
    pine_mats = [haze_material('pine%d' % k, c, 1.0, dist=900.0, haze='#3A4A6A') for k, c in
                 enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    pines = [bmesh.new() for _ in range(3)]
    for k in range(90):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(95, 300)
        x, y = center[0] + math.cos(a) * d, center[1] + math.sin(a) * d
        if skip and skip(x, y):
            continue
        h = r.uniform(18, 34)
        b = pines[k % 3]
        zg = far(x, y)
        bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * 0.28, radius2=0, depth=h,
                              matrix=T(x, y, zg + h / 2 + 2))
    for k in range(3):
        obj('pines%d' % k, pines[k], pine_mats[k])
    rock_m = haze_material('peak', '#4E545B', 0.95, dist=1400.0, haze='#3A4A6A')
    snow_m = haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0')
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, h, rr) in ((-700, 900, 420, 260), (-260, 1050, 560, 280), (250, 950, 470, 250), (720, 1000, 520, 280),
                          (1100, 700, 380, 240), (-1150, 650, 360, 250), (40, 1500, 640, 360),
                          (-900, -600, 380, 260), (900, -700, 420, 280)):
        rq = random.Random(int(x) + int(y))
        m = T(center[0] + x, center[1] + y, ground_z - 10) @ R(rq.uniform(0, 60), 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h,
                                    matrix=m @ T(0, 0, h / 2))
        for v in res['verts']:
            if v.co.z > ground_z:
                v.co += Vector((rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-0.08, 0.04) * h))
        f = 0.42
        bmesh.ops.create_cone(sn, cap_ends=True, segments=9, radius1=rr * f * 1.03, radius2=0, depth=h * f,
                              matrix=m @ T(0, 0, h * (1 - f) + h * f / 2 + 0.5))
    obj('peaks', pk, rock_m)
    obj('snow', sn, snow_m)
    return objs
