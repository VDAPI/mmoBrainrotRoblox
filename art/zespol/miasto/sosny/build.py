# Vaelthorn: miasto.sosny v01. A family of tall, dark spruces/pines for the forests around the city (style C).
#   a) slim tall spruce (34 studs), b) wider old spruce (30), c) young low spruce (11), d) dead dry pine (22, accent),
#   e) clump of 3 spruces as one model (32 / 25 / 17) for cheaper forests.
# Every tier is a drooping, jagged skirt: ridges run along the branches, the tips hang below the notches, and each skirt
# has an underside (Roblox meshes are one-sided), which the light leaves darker. Flat shading = faceted look.
# Units = studs, Blender Z up (glTF export turns it into Y up); origin = trunk foot (trunk goes 1.5 below it).
# Meshes: `igly__SmoothPlastic` (needles) and `pien__Wood` (trunk, branches of d).
# Usage:  python3 build.py            -> v01_a..e.glb + v01.glb (all five in a row)
#         python3 build.py render N   -> v01_N.png (1 row at eye level, 2 forest from the game camera, 3 silhouettes)
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

OUT = os.path.dirname(os.path.abspath(__file__))
VERSION = 'v01'


def hexrgb(h, a=1.0):
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)


# Palette (docs/wyglad/STYL.md: pines #24442F, #203C2A, #2B4C35); trunks darker than the beams #3B2A1F
NEEDLES = {'a': '#24442F', 'b': '#203C2A', 'c': '#2B4C35', 'd': '#47432F', 'e': '#24442F'}
TRUNK = {'a': '#29231E', 'b': '#29231E', 'c': '#2E2219', 'd': '#55504A', 'e': '#29231E'}

MATS = {}


def material(name, color, rough, emit=0.0):
    key = (name, color, emit)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexrgb(color)
    b.inputs['Roughness'].default_value = rough
    if emit > 0:
        b.inputs['Emission Color'].default_value = hexrgb(color)
        b.inputs['Emission Strength'].default_value = emit
    MATS[key] = m
    return m


def lathe(bm, prof, n=8, c=(0, 0), rot=None, cap0=True, cap1=True):
    """Revolve a profile [(r, z), ...]; r == 0 -> pole."""
    if rot is None:
        rot = math.pi / n
    rings = []
    for r, z in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((c[0], c[1], z))])
        else:
            rings.append([bm.verts.new((c[0] + r * math.cos(rot + 2 * math.pi * i / n),
                                        c[1] + r * math.sin(rot + 2 * math.pi * i / n), z)) for i in range(n)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            if len(r0) == 1:
                bm.faces.new((r0[0], r1[i], r1[j])[::-1])
            elif len(r1) == 1:
                bm.faces.new((r0[i], r0[j], r1[0]))
            else:
                bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if cap0 and len(rings[0]) > 1:
        bm.faces.new(rings[0][::-1])
    if cap1 and len(rings[-1]) > 1:
        bm.faces.new(rings[-1])


def tube(bm, pts, radii, sides=4, cap0=False, cap1=True, rot=0.0):
    """n-gon tube along a 3D polyline with a radius per point."""
    rings = []
    N = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p)
        t = (Vector(pts[min(i + 1, N - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        b1 = t.cross(up).normalized()
        b2 = t.cross(b1).normalized()
        ring = []
        for s in range(sides):
            a = rot + 2 * math.pi * s / sides
            ring.append(bm.verts.new(p + (b1 * math.cos(a) + b2 * math.sin(a)) * radii[i]))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for s in range(sides):
            q = (s + 1) % sides
            bm.faces.new((r0[s], r0[q], r1[q], r1[s]))
    if cap0:
        bm.faces.new(rings[0][::-1])
    if cap1:
        bm.faces.new(rings[-1])


# ------------------------------------------------------------------------------------------ tree pieces
def skirt(bm, cx, cy, ztop, zbot, R, n, rng, rot, spike=(0.86, 1.14), notch=0.6, droop=0.22):
    """One drooping tier: apex -> ridge ring (n) -> jagged rim (n tips + n notches) -> underside up to the trunk.
    6n triangles."""
    h = ztop - zbot
    apex = bm.verts.new((cx, cy, ztop))
    mid, rim = [], []
    for i in range(n):
        a = rot + 2 * math.pi * (i + rng.uniform(-0.12, 0.12)) / n
        rm = R * rng.uniform(0.44, 0.52)
        mid.append(bm.verts.new((cx + rm * math.cos(a), cy + rm * math.sin(a), ztop - h * rng.uniform(0.36, 0.44))))
        rt = R * rng.uniform(*spike)
        zt = zbot - h * rng.uniform(0.0, droop)
        rim.append(bm.verts.new((cx + rt * math.cos(a), cy + rt * math.sin(a), zt)))
        an = rot + 2 * math.pi * (i + 0.5 + rng.uniform(-0.08, 0.08)) / n
        rn = R * notch * rng.uniform(0.9, 1.08)
        rim.append(bm.verts.new((cx + rn * math.cos(an), cy + rn * math.sin(an), zbot + h * rng.uniform(0.2, 0.3))))
    under = bm.verts.new((cx, cy, zbot + h * 0.42))
    for i in range(n):
        j = (i + 1) % n
        tip, nch, tip2 = rim[2 * i], rim[2 * i + 1], rim[2 * j]
        bm.faces.new((apex, mid[i], mid[j]))
        bm.faces.new((mid[i], tip, nch))
        bm.faces.new((mid[i], nch, mid[j]))
        bm.faces.new((mid[j], nch, tip2))
        bm.faces.new((under, nch, tip))
        bm.faces.new((under, tip2, nch))


def trunk(bm, cx, cy, r, ztop, sides=6, rng=None):
    rot = rng.uniform(0, 1) if rng else 0.0
    lathe(bm, [(r * 1.4, -1.5), (r * 1.25, 0.2), (r, 1.1), (r * 0.3, ztop)], n=sides, c=(cx, cy), rot=rot,
          cap0=False, cap1=False)


def spruce(bmN, bmT, cx, cy, H, z0, ns, Rb, rng, r_trunk=None, curve=0.95, spike=(0.86, 1.14), droop=0.22,
           lean=0.0, gaps=()):
    """Tall spruce: len(ns) tiers from z0 (lowest rim) up to a sharp spire at H. ns = sides per tier (bottom up)."""
    T = len(ns)
    zt_top = H * 0.86  # bottom of the spire
    step = (zt_top - z0) / (T - 0.4 + len(gaps) * 0.35)
    zb = z0
    la = rng.uniform(0, 2 * math.pi)
    for i, n in enumerate(ns):
        f = i / T
        R = max(0.55, Rb * (1 - f) ** curve * rng.uniform(0.92, 1.06))
        h = step * rng.uniform(1.75, 2.0)
        ox, oy = lean * f * f * math.cos(la), lean * f * f * math.sin(la)
        skirt(bmN, cx + ox, cy + oy, zb + h, zb, R, n, rng, rng.uniform(0, 2 * math.pi), spike=spike, droop=droop)
        zb += step * (1.35 if i in gaps else 1.0)
    # spire: thin 4-sided spike above the last tier
    ox, oy = lean * math.cos(la), lean * math.sin(la)
    lathe(bmN, [(max(0.45, Rb * 0.09), zb - step * 0.2), (0, H)], n=4, c=(cx + ox, cy + oy),
          rot=rng.uniform(0, 1), cap0=True)
    trunk(bmT, cx, cy, r_trunk or max(0.32, H * 0.021), H * 0.72, rng=rng)


# ------------------------------------------------------------------------------------------ variants
def build_a(bmN, bmT, rng, cx=0.0, cy=0.0):
    spruce(bmN, bmT, cx, cy, 34.0, 4.6, [7, 7, 7, 7, 6, 6, 6, 5, 5, 5, 4], 6.4, rng, curve=0.92, lean=0.5)


def build_b(bmN, bmT, rng, cx=0.0, cy=0.0):
    spruce(bmN, bmT, cx, cy, 30.0, 3.4, [8, 8, 8, 7, 7, 6, 6, 5, 5, 4], 8.6, rng, r_trunk=0.8, curve=0.85,
           spike=(0.78, 1.2), droop=0.34, lean=0.6, gaps=(3,))


def build_c(bmN, bmT, rng, cx=0.0, cy=0.0):
    spruce(bmN, bmT, cx, cy, 11.0, 1.1, [6, 6, 5, 5, 4], 3.3, rng, r_trunk=0.24, curve=0.95, droop=0.18)


def build_d(bmN, bmT, rng, cx=0.0, cy=0.0):
    """Dead pine: bent, bleached trunk broken at the top, bare branches (longer and drooping low, short high),
    three dry needle tufts."""
    H = 22.0
    lean = Vector((0.9, 0.35, 0))
    pts = [Vector((cx, cy, -1.5)), Vector((cx, cy, 0.4)), Vector((cx, cy, 6.0)) + lean * 0.25,
           Vector((cx, cy, 12.5)) + lean * 0.7, Vector((cx, cy, 18.0)) + lean * 0.8, Vector((cx, cy, H)) + lean * 0.6]
    tube(bmT, pts, [0.95, 0.78, 0.6, 0.45, 0.32, 0.22], sides=5, cap1=False, rot=0.3)
    # broken top: jagged splinters
    top = pts[-1]
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        base = top + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), -0.3))
        tube(bmT, [base, base + Vector((0.1 * math.cos(a), 0.1 * math.sin(a), rng.uniform(0.9, 1.8)))],
             [0.14, 0.02], sides=3, cap1=False)

    def on_trunk(z):
        for p0, p1 in zip(pts, pts[1:]):
            if p0.z <= z <= p1.z:
                t = (z - p0.z) / (p1.z - p0.z)
                return p0.lerp(p1, t)
        return pts[-1]

    tufts = []
    levels = [5.5, 7.4, 9.0, 10.8, 12.6, 14.2, 15.9, 17.5, 19.2]
    for i, z in enumerate(levels):
        a = i * 2.35 + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(a), math.sin(a), 0))
        L = 6.5 * (1 - (z - 5) / 18) + rng.uniform(0.6, 1.6)
        p0 = on_trunk(z)
        dz = (-0.35 if z < 11 else 0.25) * L
        p1 = p0 + d * L * 0.55 + Vector((0, 0, dz * 0.4 + 0.4))
        p2 = p0 + d * L + Vector((0, 0, dz))
        tube(bmT, [p0, p1, p2], [0.2 - 0.008 * i, 0.12, 0.03], sides=3, cap1=False, rot=a)
        if i in (2, 5):  # a twig off the branch
            d2 = Matrix.Rotation(0.9, 3, 'Z') @ d
            tube(bmT, [p1, p1 + d2 * L * 0.35 + Vector((0, 0, 0.6))], [0.08, 0.02], sides=3, cap1=False)
        if i in (3, 6, 7):
            tufts.append((p2, L))
    for p, L in tufts:
        skirt(bmN, p.x, p.y, p.z + 0.9, p.z - 0.4, 0.85 + 0.06 * L, 6, rng, rng.uniform(0, 6.3), droop=0.5)


def build_e(bmN, bmT, rng, cx=0.0, cy=0.0):
    spruce(bmN, bmT, cx - 1.5, cy + 1.2, 32.0, 4.2, [7, 7, 7, 6, 6, 6, 5, 5, 4, 4], 6.2, rng, curve=0.92, lean=0.4)
    spruce(bmN, bmT, cx + 6.2, cy - 2.6, 25.0, 3.4, [7, 7, 6, 6, 5, 5, 4, 4], 5.2, rng, curve=0.92, lean=0.8)
    spruce(bmN, bmT, cx - 4.6, cy - 5.4, 17.0, 2.0, [6, 6, 5, 5, 4, 4], 4.0, rng, curve=0.95, lean=0.6)


VARIANTS = {'a': build_a, 'b': build_b, 'c': build_c, 'd': build_d, 'e': build_e}
SEEDS = {'a': 11, 'b': 29, 'c': 5, 'd': 41, 'e': 17}
LIMITS = {'a': 600, 'b': 600, 'c': 300, 'd': 300, 'e': 1500}


# ------------------------------------------------------------------------------------------ scene helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


def add_mesh(name, bm, m, smooth=False):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    return o


def build_variant(key, prefix=''):
    bmN, bmT = bmesh.new(), bmesh.new()
    VARIANTS[key](bmN, bmT, random.Random(SEEDS[key]))
    oN = add_mesh(prefix + 'igly__SmoothPlastic', bmN, material('igly__SmoothPlastic_' + key, NEEDLES[key], 0.82))
    oT = add_mesh(prefix + 'pien__Wood', bmT, material('pien__Wood_' + key, TRUNK[key], 0.9))
    return [oN, oT]


def tris(objs):
    n = 0
    for o in objs:
        o.data.calc_loop_triangles()
        n += len(o.data.loop_triangles)
    return n


def bbox(objs):
    vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return lo, hi


def place(objs, loc, rotz=0.0, scale=1.0):
    m = Matrix.Translation(loc) @ Matrix.Rotation(rotz, 4, 'Z') @ Matrix.Scale(scale, 4)
    for o in objs:
        o.matrix_world = m @ o.matrix_world


def export_glb(objs, path):
    for o in bpy.context.scene.objects:
        o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_yup=True)


def do_export():
    summary = []
    for key in VARIANTS:
        reset()
        objs = build_variant(key)
        lo, hi = bbox(objs)
        export_glb(objs, os.path.join(OUT, f'{VERSION}_{key}.glb'))
        summary.append((key, tris(objs), [round(x, 2) for x in hi - lo], round(lo.z, 2),
                        {o.name: tris([o]) for o in objs}))
    reset()
    allobjs = []
    x = 0.0
    for key in VARIANTS:
        objs = build_variant(key, prefix=f'{key}_')
        place(objs, Vector((x, 0, 0)))
        allobjs += objs
        x += 22.0
    export_glb(allobjs, os.path.join(OUT, f'{VERSION}.glb'))
    for k, t, size, zmin, parts in summary:
        ok = 'OK' if t <= LIMITS[k] else 'OVER'
        print('VARIANT', k, 'tris', t, '/', LIMITS[k], ok, 'size', size, 'zmin', zmin, parts)


# ------------------------------------------------------------------------------------------ render scenes
FOG = '#46536F'


def fogify(dist=420.0, maxf=0.82, color=FOG):
    """Cheap aerial perspective: every material fades to the haze colour with camera distance."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.get('nofog'):
            continue
        nt = m.node_tree
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if out is None or not out.inputs['Surface'].links:
            continue
        src = out.inputs['Surface'].links[0].from_socket
        cam = nt.nodes.new('ShaderNodeCameraData')
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = -1.0 / dist
        ex = nt.nodes.new('ShaderNodeMath')
        ex.operation = 'EXPONENT'
        inv = nt.nodes.new('ShaderNodeMath')
        inv.operation = 'MULTIPLY_ADD'
        inv.inputs[1].default_value = -maxf
        inv.inputs[2].default_value = maxf
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = hexrgb(color)
        em.inputs['Strength'].default_value = 1.0
        mix = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(cam.outputs['View Distance'], mul.inputs[0])
        nt.links.new(mul.outputs[0], ex.inputs[0])
        nt.links.new(ex.outputs[0], inv.inputs[0])
        nt.links.new(inv.outputs[0], mix.inputs['Fac'])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])


def world_c(strength=1.0):
    w = bpy.data.worlds.new('C')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nodes, links = nt.nodes, nt.links
    bg = next(n for n in nodes if n.type == 'BACKGROUND')
    tc = nodes.new('ShaderNodeTexCoord')
    sep = nodes.new('ShaderNodeSeparateXYZ')
    ramp = nodes.new('ShaderNodeValToRGB')
    links.new(tc.outputs['Generated'], sep.inputs[0])
    links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = hexrgb('#2A3550')
    cr.elements[1].position = 0.3
    cr.elements[1].color = hexrgb('#1A2236')
    e = cr.elements.new(0.06)
    e.color = hexrgb('#3A4A6A')
    links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength


def sun_c(energy=1.4, elev=8, az=200):
    d = bpy.data.lights.new('sun', 'SUN')
    d.energy = energy
    d.color = (1.0, 170 / 255, 120 / 255)
    d.angle = math.radians(3)
    o = bpy.data.objects.new('sun', d)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - elev), 0, math.radians(az))
    f = bpy.data.lights.new('fill', 'SUN')
    f.energy = 0.3
    f.color = (0.62, 0.7, 0.9)
    fo = bpy.data.objects.new('fill', f)
    bpy.context.scene.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(35), 0, math.radians(az + 160))


def point(loc, energy=900, radius=0.3):
    d = bpy.data.lights.new('lamp', 'POINT')
    d.energy = energy
    d.color = (1.0, 186 / 255, 110 / 255)
    d.shadow_soft_size = radius
    o = bpy.data.objects.new('lamp', d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc


def camera(loc, target, lens=40, ortho=None):
    c = bpy.data.cameras.new('cam')
    o = bpy.data.objects.new('cam', c)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if ortho:
        c.type = 'ORTHO'
        c.ortho_scale = ortho
    else:
        c.lens = lens
    c.clip_end = 5000
    bpy.context.scene.camera = o
    return o


def mountains(rng, center, dist, count=11, spread=150):
    """Separate sharp snowy peaks closing the horizon (STYL.md: 300-600 studs, snow from ~235)."""
    bm_r, bm_s = bmesh.new(), bmesh.new()
    for i in range(count):
        a = math.radians(-spread / 2 + spread * i / (count - 1) + rng.uniform(-5, 5))
        d = dist * rng.uniform(0.85, 1.3)
        x, y = center[0] + d * math.sin(a), center[1] + d * math.cos(a)
        h = rng.uniform(300, 560)
        r = h * rng.uniform(0.65, 0.95)
        k = rng.uniform(0, 1)
        lathe(bm_r, [(r, -20), (r * 0.5, h * 0.5), (r * 0.2, h * 0.82), (0, h)], n=6, c=(x, y), rot=k, cap0=False)
        lathe(bm_s, [(r * 0.405, h * 0.6), (r * 0.215, h * 0.82), (0, h + 2.0)], n=6,
              c=(x, y), rot=k, cap0=False)
    add_mesh('gory', bm_r, material('gory', '#4E545B', 1.0))
    add_mesh('snieg', bm_s, material('snieg', '#C4CEDC', 0.9))


def setup_render(path, samples=32, w=1280, h=800):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.filepath = path
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2


class Ground:
    """Height-field terrain for the render scenes: faces split into grass / dark grass / dirt road / rock."""

    def __init__(self, hf, x0, x1, y0, y1, step, road=None, road_w=9.0):
        self.hf, self.road, self.road_w = hf, road, road_w
        bm = bmesh.new()
        nx, ny = int((x1 - x0) / step), int((y1 - y0) / step)
        vs = [[bm.verts.new((x0 + i * step, y0 + j * step, self.z(x0 + i * step, y0 + j * step)))
               for i in range(nx + 1)] for j in range(ny + 1)]
        mats = [material('trawa', '#557A45', 1.0), material('trawa_ciemna', '#3F6136', 1.0),
                material('ziemia', '#5F5242', 1.0), material('skala', '#5C6168', 0.95)]
        for j in range(ny):
            for i in range(nx):
                f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
                f.normal_update()
                c = f.calc_center_median()
                n = f.normal
                if self.road_dist(c.x, c.y) < road_w * 0.5:
                    f.material_index = 2
                elif n.z < 0.72:
                    f.material_index = 3
                else:
                    f.material_index = 0 if math.sin(c.x * 0.05 + 1.3 * math.cos(c.y * 0.043)) > -0.2 else 1
        me = bpy.data.meshes.new('teren')
        bm.to_mesh(me)
        bm.free()
        for m in mats:
            me.materials.append(m)
        o = bpy.data.objects.new('teren', me)
        bpy.context.scene.collection.objects.link(o)

    def road_dist(self, x, y):
        if self.road is None:
            return 1e9
        return abs(x - self.road(y))

    def z(self, x, y):
        h = self.hf(x, y)
        d = self.road_dist(x, y)
        if d < self.road_w * 1.6:
            hr = self.hf(self.road(y), y) - 0.4
            t = max(0.0, (d - self.road_w * 0.5) / (self.road_w * 1.1))
            t = t * t * (3 - 2 * t)
            return hr + (h - hr) * t
        return h


def road_ribbon(g, y0, y1, step=2.0):
    """Dirt road ribbon a little above the terrain, with darker wheel ruts."""
    bm, br = bmesh.new(), bmesh.new()
    prev = None
    y = y0
    while y <= y1:
        c = g.road(y)
        row = [bm.verts.new((c + o, y, g.z(c + o, y) + 0.12)) for o in (-g.road_w / 2, 0, g.road_w / 2)]
        if prev:
            for k in range(2):
                bm.faces.new((prev[k], prev[k + 1], row[k + 1], row[k]))
        prev = row
        for o in (-1.6, 1.6):
            v = [br.verts.new((c + o + d, y + e, g.z(c + o, y) + 0.16)) for d, e in ((-0.4, 0), (0.4, 0), (0.4, step), (-0.4, step))]
            br.faces.new(v)
        y += step
    add_mesh('droga', bm, material('droga', '#5F5242', 1.0))
    add_mesh('koleiny', br, material('koleiny', '#4A4034', 1.0))


def grass(ground, rng, count, area, keep, height=(1.6, 3.2)):
    """Tall grass tufts (3 blades each) on the grass faces only."""
    bm = bmesh.new()
    x0, x1, y0, y1 = area
    placed = 0
    tries = 0
    while placed < count and tries < count * 4:
        tries += 1
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if ground.road_dist(x, y) < ground.road_w * 0.55 or not keep(x, y):
            continue
        z = ground.z(x, y) - 0.2
        hh = rng.uniform(*height)
        for b in range(3):
            a = rng.uniform(0, 2 * math.pi)
            w = 0.22
            lx, ly = math.cos(a) * w, math.sin(a) * w
            tx, ty = x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.6, 0.6)
            v0 = bm.verts.new((x - lx, y - ly, z))
            v1 = bm.verts.new((x + lx, y + ly, z))
            v2 = bm.verts.new((tx, ty, z + hh * rng.uniform(0.7, 1.0)))
            bm.faces.new((v0, v1, v2))
        placed += 1
    o = add_mesh('trawa_wysoka', bm, material('trawa_wysoka', '#46663A', 1.0))
    return o


def instance(src_objs, loc, rotz, scale, tag):
    out = []
    for o in src_objs:
        n = bpy.data.objects.new(f'{tag}_{o.name}', o.data)
        bpy.context.scene.collection.objects.link(n)
        n.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(rotz, 4, 'Z') @ Matrix.Scale(scale, 4)
        out.append(n)
    return out


def lantern(loc, rotz=0.0):
    """Simple street lantern for the warm accent of the forest road (STYL.md: Neon #FFB35C)."""
    bm, bg = bmesh.new(), bmesh.new()
    m = Matrix.Translation(loc) @ Matrix.Rotation(rotz, 4, 'Z')
    lathe(bm, [(0.22, -0.5), (0.18, 7.2)], n=4, cap0=False)
    tube(bm, [(0, 0, 7.0), (0.9, 0, 7.4), (1.5, 0, 7.2)], [0.1, 0.1, 0.1], sides=4)
    lathe(bm, [(0.55, 6.1), (0.0, 6.8)], n=4, rot=math.pi / 4)
    for v in bm.verts:
        v.co = m @ v.co
    lathe(bg, [(0.38, 5.2), (0.42, 6.1)], n=4, rot=math.pi / 4)
    for v in bg.verts:
        v.co = m @ (v.co + Vector((1.5, 0, 0)))
    add_mesh('latarnia', bm, material('metal', '#1E1E22', 0.5))
    g = add_mesh('szklo', bg, material('szklo', '#FFB35C', 0.3, emit=6.0))
    g.data.materials[0]['nofog'] = 1
    point(m @ Vector((1.5, 0, 5.6)), 1600)


# ------------------------------------------------------------------------------------------ renders
def render1():
    """Five variants in a row on a rising meadow at eye level, dusk C, forest and peaks behind."""
    reset()
    rng = random.Random(3)
    world_c(1.2)
    sun_c(2.0, elev=15, az=-35)

    def hf(x, y):
        return 0.08 * y + 3.0 * math.sin(x / 23.0) * math.cos(y / 31.0) + (0.0009 * (y - 40) ** 2 if y > 40 else 0)

    g = Ground(hf, -220, 220, -70, 320, 4.0)
    row = [('d', -36), ('c', -21), ('a', -6), ('b', 12), ('e', 36)]
    for key, x in row:
        y = 6.0 if key != 'e' else 10.0
        objs = build_variant(key, prefix=key + '_')
        place(objs, Vector((x, y, hf(x, y) - 0.3)), rotz=rng.uniform(0, 6.28))
    # background forest (instances), kept away from the row
    src = {k: build_variant(k, prefix='src_' + k + '_') for k in 'abce'}
    for o in [o for v in src.values() for o in v]:
        o.location.z -= 5000
    n = 0
    while n < 70:
        x, y = rng.uniform(-200, 200), rng.uniform(55, 260)
        if abs(x) < 70 and y < 95:
            continue
        k = rng.choice('aaabbcee')
        instance(src[k], Vector((x, y, hf(x, y) - 0.5)), rng.uniform(0, 6.28), rng.uniform(0.85, 1.2), f'f{n}')
        n += 1
    grass(g, rng, 11000, (-90, 90, -45, 70), lambda x, y: True, height=(0.8, 1.8))
    lantern(Vector((-12.5, -8.0, hf(-12.5, -8.0) - 0.2)), rotz=0.3)
    mountains(rng, (0, 0), 1100, 11)
    fogify(700, 0.62)
    camera((2.0, -62.0, hf(2, -62) + 5.5), (2.0, 10.0, hf(2, 10) + 17.0), lens=26)
    setup_render(os.path.join(OUT, f'{VERSION}_1.png'))
    bpy.ops.render.render(write_still=True)


def render2():
    """A dense forest (about 90 instances) on hills around a winding dirt road, from the game camera."""
    reset()
    rng = random.Random(7)
    world_c(1.2)
    sun_c(2.0, elev=15, az=-30)

    def road(y):
        return 28 * math.sin(y / 70.0) - 10 * math.cos(y / 37.0)

    def hf(x, y):
        h = 7 * math.sin(x / 41.0 + 0.6) * math.cos(y / 53.0) + 5 * math.sin(y / 29.0 + x / 61.0)
        h += min(0.0016 * (x - road(y)) ** 2, 26.0)  # valley along the road, hills on both sides
        h += 14 * math.exp(-((x + 95) ** 2 + (y - 170) ** 2) / 2500.0)  # a knoll left of the road
        return h + 0.05 * y

    g = Ground(hf, -320, 320, -120, 520, 4.0, road=road, road_w=10.0)
    road_ribbon(g, -120, 520)
    src = {k: build_variant(k, prefix='src_' + k + '_') for k in VARIANTS}
    for o in [o for v in src.values() for o in v]:
        o.location.z -= 5000
    clearings = [(-50, 95, 20), (55, 150, 24), (-35, 215, 18)]

    def free(x, y):
        if g.road_dist(x, y) < 14:
            return False
        return all((x - cx) ** 2 + (y - cy) ** 2 > r * r for cx, cy, r in clearings)

    clumps = []
    while len(clumps) < 11:
        cy = rng.uniform(40, 250)
        cx = road(cy) + (1 if len(clumps) % 2 else -1) * rng.uniform(24, 90)
        if free(cx, cy):
            clumps.append((cx, cy))
    pts = []
    count = 0
    tries = 0
    while count < 92 and tries < 20000:
        tries += 1
        cx, cy = rng.choice(clumps)
        r = abs(rng.gauss(0, 18))
        a = rng.uniform(0, 2 * math.pi)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a) * 1.3
        if not free(x, y) or any((x - px) ** 2 + (y - py) ** 2 < 7.5 ** 2 for px, py in pts):
            continue
        pts.append((x, y))
        k = rng.choice('aaaaabbbccceee') if count % 30 != 7 else 'd'
        instance(src[k], Vector((x, y, hf(x, y) - 0.6)), rng.uniform(0, 6.28), rng.uniform(0.85, 1.2), f't{count}')
        count += 1
    # a few young trees at the edges of the clearings
    for cx, cy, r in clearings:
        for i in range(3):
            a = rng.uniform(0, 6.28)
            x, y = cx + r * 0.85 * math.cos(a), cy + r * 0.85 * math.sin(a)
            if g.road_dist(x, y) > 12:
                instance(src['c'], Vector((x, y, hf(x, y) - 0.3)), a, rng.uniform(0.8, 1.1), f'y{cx}{i}')
                count += 1
    print('forest instances:', count)
    for i, yy in enumerate((8, 34, 60, 86)):
        side = 1 if i % 2 else -1
        x = road(yy) + side * 6.5
        lantern(Vector((x, yy, g.z(x, yy) - 0.2)), rotz=0 if side < 0 else math.pi)
    grass(g, rng, 30000, (-170, 170, -40, 200), lambda x, y: True, height=(1.0, 2.2))
    mountains(rng, (0, 0), 1900, 15, spread=100)
    fogify(650, 0.62)
    target = Vector((road(110), 110, g.z(road(110), 110)))
    camera(target + Vector((-16, -150, 44)), target + Vector((0, 0, 10)), lens=20)
    setup_render(os.path.join(OUT, f'{VERSION}_2.png'))
    bpy.ops.render.render(write_still=True)


def render3():
    """Silhouettes of a..e on a light background (orthographic, front view from -Y)."""
    reset()
    w = bpy.data.worlds.new('white')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.85, 0.86, 0.88, 1)
    bg.inputs['Strength'].default_value = 1.0
    xs = {'a': -34, 'b': -16, 'c': -1, 'd': 12, 'e': 32}
    for k, x in xs.items():
        objs = build_variant(k)
        place(objs, Vector((x, 0, 0)))
    black = bpy.data.materials.new('black')
    black.use_nodes = True
    nt = black.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0, 0, 0, 1)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs[0])
    bpy.context.view_layer.material_override = black
    camera((0, -200, 16.5), (0, 0, 16.5), ortho=96)
    setup_render(os.path.join(OUT, f'{VERSION}_3.png'), samples=8)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == 'render':
        {'1': render1, '2': render2, '3': render3}[args[1]]()
    else:
        do_export()
