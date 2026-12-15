# Vaelthorn: miasto.latarnia v01. Three city lanterns (style C), built with bpy 5.x as a module.
#   a) iron street lantern on a post (about 9.9 studs), scroll arm to +X, hanging 4-pane lantern, stone foot
#   b) low stone bollard lantern (about 3.5 studs) for paths, stairs and squares
#   c) wall lantern on a bracket (wall plane = X 0, bracket to +X) for house doors
# Units = studs, Blender Z up (glTF export turns it into Y up). Every mesh is `<part>__<RobloxMaterial>`.
# Usage:  python3 build.py            -> v01_a/b/c.glb + v01.glb (all three side by side)
#         python3 build.py render N   -> v01_N.png (1 trio at eye level, 2 street from game camera, 3 silhouettes)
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


# Palette (docs/wyglad/STYL.md)
COLORS = {
    'metal__SmoothPlastic': ('#1E1E22', 0.45),
    'szklo__Neon': ('#FFB35C', 0.3),
    'kamien__Slate': ('#8E8C88', 0.9),
    'kamien_ciemny__Slate': ('#5E5C59', 0.92),
    'kamien_jasny__Slate': ('#A7A49D', 0.88),
}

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


# ------------------------------------------------------------------------------------------ geometry helpers
class Kit:
    """One bmesh per Roblox material; finish() turns them into objects."""

    def __init__(self):
        self.bms = {}

    def bm(self, key):
        if key not in self.bms:
            self.bms[key] = bmesh.new()
        return self.bms[key]

    def finish(self, prefix='', emit=8.0):
        objs = []
        for key, bm in self.bms.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            me = bpy.data.meshes.new(prefix + key)
            bm.to_mesh(me)
            bm.free()
            for p in me.polygons:
                p.use_smooth = False
            o = bpy.data.objects.new(prefix + key, me)
            bpy.context.scene.collection.objects.link(o)
            col, rough = COLORS[key]
            me.materials.append(material(key, col, rough, emit if key.endswith('__Neon') else 0.0))
            if key.endswith('__Neon'):
                o.visible_shadow = False  # renders only: let the lamp inside shine through the panes
            objs.append(o)
        self.bms = {}
        return objs


def lathe(bm, prof, n=8, c=(0, 0), rot=None, cap0=True, cap1=True, mat=None):
    """Revolve a profile [(r, z), ...]; r == 0 -> pole. n = 4 with rot 45 deg gives square sections,
    then r is the half width (converted to the corner radius)."""
    if rot is None:
        rot = math.pi / n
    k = 1 / math.cos(math.pi / n) if n == 4 else 1.0
    rings = []
    for r, z in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((c[0], c[1], z))])
        else:
            ring = []
            for i in range(n):
                a = rot + 2 * math.pi * i / n
                ring.append(bm.verts.new((c[0] + r * k * math.cos(a), c[1] + r * k * math.sin(a), z)))
            rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        if len(r0) == 1 and len(r1) == 1:
            continue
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
    if mat is not None:
        for v in [v for r in rings for v in r]:
            v.co = mat @ v.co


def chamfer_box(bm, center, size, ch=0.0, rotz=0.0, drop_bottom=False):
    """Box with 45-degree chamfered vertical and top edges (cheap: built as a square lathe)."""
    sx, sy, sz = size
    x0, y0, z0 = center[0], center[1], center[2] - sz / 2
    hx, hy = sx / 2, sy / 2
    pts = []
    # bottom ring, top-chamfer ring, top inset ring
    def ring(dx, dy, z, c):
        # octagon-ish rectangle with corner cut c
        return [(dx - c, -dy, z), (dx, -dy + c, z), (dx, dy - c, z), (dx - c, dy, z),
                (-dx + c, dy, z), (-dx, dy - c, z), (-dx, -dy + c, z), (-dx + c, -dy, z)]
    rs = [ring(hx, hy, z0, ch), ring(hx, hy, z0 + sz - ch, ch), ring(hx - ch, hy - ch, z0 + sz, ch * 0.6)]
    rm = Matrix.Rotation(rotz, 3, 'Z')
    vrings = [[bm.verts.new(Vector((x0, y0, 0)) + rm @ Vector(p)) for p in r] for r in rs]
    for r0, r1 in zip(vrings, vrings[1:]):
        for i in range(8):
            j = (i + 1) % 8
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(vrings[-1])
    if not drop_bottom:
        bm.faces.new(vrings[0][::-1])


def cuboid(bm, center, size, rotz=0.0, rot=None, skip=()):
    """Plain box; skip = face names to omit ('top', 'bottom')."""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    m = rot if rot is not None else Matrix.Rotation(rotz, 3, 'Z')
    c = Vector(center)
    p = [c + m @ Vector((sx * hx, sy * hy, sz * hz)) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    v = [bm.verts.new(q) for q in p]
    F = {'bottom': (0, 2, 3, 1), 'top': (4, 5, 7, 6), 'front': (0, 1, 5, 4), 'back': (2, 6, 7, 3),
         'left': (0, 4, 6, 2), 'right': (1, 3, 7, 5)}
    for k, idx in F.items():
        if k not in skip:
            bm.faces.new([v[i] for i in idx])


def tube(bm, pts, r, sides=4, normal=Vector((0, 1, 0)), cap0=True, cap1=True, taper=None):
    """Square/n-gon tube along a planar polyline (plane normal = `normal`)."""
    rings = []
    N = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            t = Vector(pts[1]) - p
        elif i == N - 1:
            t = p - Vector(pts[-2])
        else:
            t = Vector(pts[i + 1]) - Vector(pts[i - 1])
        t.normalize()
        b = t.cross(normal).normalized()
        rr = r * (taper(i / (N - 1)) if taper else 1.0)
        ring = []
        for s in range(sides):
            a = math.pi / sides + 2 * math.pi * s / sides
            ring.append(bm.verts.new(p + (b * math.cos(a) + normal * math.sin(a)) * rr))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for s in range(sides):
            q = (s + 1) % sides
            bm.faces.new((r0[s], r0[q], r1[q], r1[s]))
    if cap0:
        bm.faces.new(rings[0][::-1])
    if cap1:
        bm.faces.new(rings[-1])


def spiral(center, r0, a0, sweep, r1, steps, cw=True):
    """Log spiral in XZ plane: start radius r0 at angle a0 (rad), sweep (rad) down to radius r1."""
    k = math.log(r0 / r1) / sweep
    out = []
    for i in range(steps + 1):
        s = sweep * i / steps
        a = a0 - s if cw else a0 + s
        r = r0 * math.exp(-k * s)
        out.append((center[0] + r * math.cos(a), 0.0, center[1] + r * math.sin(a)))
    return out


def ring_link(bm, center, R, r, axis='X', vertical=True, seg=6, sides=3):
    """Small torus (chain link / hook) standing vertical; plane XZ (axis='Y' normal) or YZ."""
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(sides):
            b = 2 * math.pi * j / sides
            d = R + r * math.cos(b)
            # link is elongated vertically (1.5x)
            x, z, y = d * math.cos(a), d * math.sin(a) * 1.5, r * math.sin(b)
            if axis == 'X':
                x, y = y, x
            ring.append(bm.verts.new((center[0] + x, center[1] + y, center[2] + z)))
        verts.append(ring)
    for i in range(seg):
        n = (i + 1) % seg
        for j in range(sides):
            m = (j + 1) % sides
            bm.faces.new((verts[i][j], verts[n][j], verts[n][m], verts[i][m]))


# ------------------------------------------------------------------------------------------ lantern head
def lantern_head(kit, cx, cy, zb, hw, h, hanging=True):
    """4-pane lantern: bottom cap, corner posts, glass, flared pyramid roof with ball and spikes.
    Returns (light point, top z)."""
    M = kit.bm('metal__SmoothPlastic')
    G = kit.bm('szklo__Neon')
    hb = hw * 0.8  # body tapers: narrower at the bottom (classic street lantern)
    e = hb + 0.08  # bottom plate half width
    z1 = zb + 0.06
    zt = z1 + h
    if hanging:
        bottom = [(0, zb - 0.36), (0.05, zb - 0.3), (hb * 0.5, zb - 0.17), (e, zb - 0.03), (e, z1)]
    else:
        bottom = [(e + 0.04, zb - 0.1), (e + 0.04, zb - 0.02), (e, z1)]
    lathe(M, bottom, n=4, c=(cx, cy), cap1=True, cap0=not hanging)
    # corner posts follow the taper
    pw = max(0.035, hw * 0.09)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(M, [(cx + sx * hb, cy + sy * hb, z1), (cx + sx * hw, cy + sy * hw, zt)], pw,
                 normal=Vector((sx, -sy, 0)).normalized(), cap0=False, cap1=False)
    # glass: 4 tapered panes (top/bottom hidden by plates)
    lathe(G, [(hb - 0.01, z1), (hw - 0.01, zt)], n=4, c=(cx, cy), cap0=False, cap1=False)
    # top band, steep pyramid roof with a short eave, neck
    rh = 0.55 * h + 0.18
    ee = hw + 0.17
    roof = [(hw + 0.05, zt - 0.06), (hw + 0.08, zt), (ee, zt + 0.06), (ee, zt + 0.12),
            (hw * 0.55, zt + rh * 0.55), (0.08, zt + rh), (0.06, zt + rh + 0.05)]
    lathe(M, roof, n=4, c=(cx, cy), cap0=True, cap1=False)
    # small upright spikes on the eave corners
    k = ee - 0.04
    for sx in (-1, 1):
        for sy in (-1, 1):
            base = Vector((cx + sx * k, cy + sy * k, zt + 0.1))
            tip = base + Vector((sx * 0.03, sy * 0.03, 0.13 + hw * 0.18))
            s = 0.035 + hw * 0.03
            v = [M.verts.new(base + Vector(d)) for d in ((s, 0, 0), (0, s, 0), (-s, 0, 0), (0, -s, 0))]
            t = M.verts.new(tip)
            for i in range(4):
                M.faces.new((v[i], v[(i + 1) % 4], t))
    # ball on the neck
    zball = zt + rh + 0.09 + hw * 0.08
    rb = 0.1 + hw * 0.08
    lathe(M, [(0, zball - rb), (rb * 0.75, zball - rb * 0.6), (rb, zball), (rb * 0.75, zball + rb * 0.6),
              (0, zball + rb)], n=6, c=(cx, cy))
    light = Vector((cx, cy, z1 + h * 0.5))
    return light, zball + rb


def chain(kit, x, z_top, z_bot, link_h=0.26):
    M = kit.bm('metal__SmoothPlastic')
    n = max(1, round((z_top - z_bot) / (link_h * 0.8)))
    step = (z_top - z_bot) / n
    for i in range(n):
        zc = z_top - step * (i + 0.5)
        ring_link(M, (x, 0, zc), R=0.07, r=0.022, axis='Y' if i % 2 == 0 else 'X')


# ------------------------------------------------------------------------------------------ variants
def build_a(kit):
    """Street lantern on a wrought-iron post. Post at origin, arm to +X."""
    S, SD, SL = kit.bm('kamien__Slate'), kit.bm('kamien_ciemny__Slate'), kit.bm('kamien_jasny__Slate')
    M = kit.bm('metal__SmoothPlastic')
    # stone foot: dark plinth, mid block, light chamfered cap
    chamfer_box(SD, (0, 0, 0.21), (1.9, 1.9, 0.42), ch=0.1)
    chamfer_box(S, (0, 0, 0.42 + 0.42), (1.42, 1.42, 0.84), ch=0.08, drop_bottom=True)
    lathe(SL, [(0.8, 1.26), (0.8, 1.36), (0.48, 1.56)], n=4, c=(0, 0), cap0=False)
    # iron post (8 sides): base collar, shaft, rings, spear finial
    lathe(M, [(0.38, 1.5), (0.38, 1.8), (0.27, 2.0), (0.21, 2.2), (0.16, 2.32),
              (0.15, 5.0), (0.23, 5.08), (0.23, 5.28), (0.15, 5.36),
              (0.13, 8.25), (0.21, 8.33), (0.21, 8.8), (0.11, 8.9), (0.17, 9.3), (0.0, 9.9)],
          n=8, c=(0, 0), cap0=False)
    # arm (square bar) with downward hook at the tip and a small spike past it
    ax = 1.95
    za = 8.62
    tube(M, [(0.1, 0, za), (ax - 0.35, 0, za), (ax - 0.1, 0, za + 0.04), (ax + 0.06, 0, za + 0.15)],
         0.085, cap0=False)
    # top scroll above the arm, near the post
    tube(M, spiral((0.45, za + 0.3), 0.33, math.radians(-150), math.radians(330), 0.07, 8, cw=True),
         0.05, taper=lambda t: 1 - 0.4 * t)
    # big scroll brace under the arm: starts under the arm, sweeps down, touches the post, curls in
    pts = spiral((0.46, za - 0.45), 0.75, math.radians(29.6), math.radians(520), 0.08, 18, cw=True)
    tube(M, pts, 0.065, taper=lambda t: 1 - 0.45 * t)
    # chain + hanging lantern at the arm end
    hx = ax - 0.22
    lx = hx
    light, top = lantern_head(kit, lx, 0, 6.38, 0.4, 1.0, hanging=True)
    chain(kit, hx, za - 0.06, top - 0.02)
    return light


def build_b(kit):
    """Low stone bollard with a lantern on top (paths, stairs, squares)."""
    S, SD, SL = kit.bm('kamien__Slate'), kit.bm('kamien_ciemny__Slate'), kit.bm('kamien_jasny__Slate')
    M = kit.bm('metal__SmoothPlastic')
    chamfer_box(SD, (0, 0, 0.15), (1.42, 1.42, 0.3), ch=0.09)
    chamfer_box(S, (0, 0, 0.3 + 0.55), (1.04, 1.04, 1.1), ch=0.09, drop_bottom=True)
    chamfer_box(SL, (0, 0, 1.4 + 0.27), (0.96, 0.96, 0.54), ch=0.08, drop_bottom=True)
    # iron band at the joint
    cuboid(M, (0, 0, 1.42), (1.1, 1.1, 0.12))
    # cap slab with a sloped top
    lathe(SD, [(0.68, 1.94), (0.68, 2.08), (0.5, 2.2)], n=4, c=(0, 0), cap0=True)
    light, top = lantern_head(kit, 0, 0, 2.3, 0.32, 0.5, hanging=False)
    return light


def build_c(kit):
    """Wall lantern: wall plane X = 0, bracket to +X, lowest point at Z 0."""
    M = kit.bm('metal__SmoothPlastic')
    z0 = 0.34  # lantern bottom tip lifted so that min Z = 0
    # back plate (pointed top and bottom) on the wall
    zc = 1.95
    plate = [(0.0, zc - 0.78), (0.0, zc - 0.55), (0.0, zc + 0.5), (0.0, zc + 0.74)]
    pw = [0.0, 0.26, 0.26, 0.0]
    v = []
    for (x, z), w in zip(plate, pw):
        for y in (-w, w) if w > 0 else (0.0,):
            v.append((y, z))
    # build as an extruded hexagon (front + back + sides)
    outline = [(0.0, zc - 0.8), (0.26, zc - 0.52), (0.26, zc + 0.48), (0.0, zc + 0.76),
               (-0.26, zc + 0.48), (-0.26, zc - 0.52)]
    back = [M.verts.new((0.0, y, z)) for y, z in outline]
    front = [M.verts.new((0.09, y, z)) for y, z in outline]
    M.faces.new(front)
    for i in range(6):
        j = (i + 1) % 6
        M.faces.new((back[i], back[j], front[j], front[i]))
    # boss on the plate where the arm enters
    za = zc + 0.22
    lathe(M, [(0.13, 0.09), (0.13, 0.17), (0.07, 0.22)], n=6, mat=Matrix.Translation((0, 0, za)) @
          Matrix.Rotation(math.radians(90), 4, 'Y'), cap0=False)
    # arm to +X with tip spike
    ax = 1.18
    tube(M, [(0.18, 0, za), (ax, 0, za), (ax + 0.18, 0, za + 0.1)], 0.07, cap0=False)
    # scroll brace under the arm, touching the plate
    tube(M, spiral((0.38, za - 0.3), 0.5, math.radians(37), math.radians(470), 0.06, 14, cw=True),
         0.05, taper=lambda t: 1 - 0.45 * t)
    hx = ax - 0.16
    light, top = lantern_head(kit, hx, 0, z0, 0.3, 0.7, hanging=True)
    chain(kit, hx, za - 0.05, top - 0.02, link_h=0.22)
    return light


VARIANTS = {'a': build_a, 'b': build_b, 'c': build_c}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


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


def place(objs, loc, rotz=0.0):
    m = Matrix.Translation(loc) @ Matrix.Rotation(rotz, 4, 'Z')
    for o in objs:
        o.matrix_world = m @ o.matrix_world


def build_variant(key, prefix='', emit=1.3):
    kit = Kit()
    light = VARIANTS[key](kit)
    return kit.finish(prefix, emit), light


def export_glb(objs, path):
    for o in bpy.context.scene.objects:
        o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_yup=True)


def do_export():
    summary = []
    for key in VARIANTS:
        reset()
        objs, light = build_variant(key)
        lo, hi = bbox(objs)
        export_glb(objs, os.path.join(OUT, f'{VERSION}_{key}.glb'))
        summary.append((key, tris(objs), [round(x, 2) for x in hi - lo], [round(x, 2) for x in lo],
                        [round(x, 2) for x in light], {o.name: tris([o]) for o in objs}))
    reset()
    allobjs = []
    for i, key in enumerate(VARIANTS):
        objs, _ = build_variant(key, prefix=f'{key}_')
        place(objs, Vector(((i - 1) * 5.0, 0, 0)))
        allobjs += objs
    export_glb(allobjs, os.path.join(OUT, f'{VERSION}.glb'))
    for s in summary:
        print('VARIANT', s[0], 'tris', s[1], 'size', s[2], 'min', s[3], 'light', s[4])
        print('   ', s[5])


# ------------------------------------------------------------------------------------------ render scenes
def mat_simple(name, color, rough=0.9, emit=0.0):
    return material(name, color, rough, emit)


def add_mesh(name, bm, m):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    return o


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
    cr.elements[1].position = 0.28
    cr.elements[1].color = hexrgb('#1A2236')
    e = cr.elements.new(0.06)
    e.color = hexrgb('#3A4A6A')
    links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength


def sun_c(energy=1.2, elev=8, az=200):
    d = bpy.data.lights.new('sun', 'SUN')
    d.energy = energy
    d.color = (1.0, 170 / 255, 120 / 255)
    d.angle = math.radians(3)
    o = bpy.data.objects.new('sun', d)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - elev), 0, math.radians(az))
    # cool fill from the sky side
    f = bpy.data.lights.new('fill', 'SUN')
    f.energy = 0.25
    f.color = (0.62, 0.7, 0.9)
    fo = bpy.data.objects.new('fill', f)
    bpy.context.scene.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(35), 0, math.radians(az + 160))


def point(loc, energy=90, radius=0.25):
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
    c.clip_end = 3000
    bpy.context.scene.camera = o
    return o


def mountains(rng, center, dist, count=9):
    bm_r, bm_s = bmesh.new(), bmesh.new()
    for i in range(count):
        a = math.radians(-60 + 120 * i / (count - 1) + rng.uniform(-6, 6))
        d = dist * rng.uniform(0.85, 1.25)
        x, y = center[0] + d * math.sin(a), center[1] + d * math.cos(a)
        h = rng.uniform(0.22, 0.42) * dist
        r = h * rng.uniform(0.75, 1.05)
        lathe(bm_r, [(r, -5), (r * 0.42, h * 0.62), (0, h)], n=7, c=(x, y), rot=rng.uniform(0, 1), cap0=False)
        lathe(bm_s, [(r * 0.44, h * 0.6), (r * 0.25, h * 0.79), (0, h * 1.004)], n=7, c=(x, y),
              rot=rng.uniform(0, 1), cap0=False)
    add_mesh('gory', bm_r, mat_simple('gory', '#3E4A62', 1.0))
    add_mesh('snieg', bm_s, mat_simple('snieg', '#9AA8C2', 0.9))


def pine(bm_t, bm_n, x, y, z, h, rng):
    lathe(bm_t, [(0.35, z - 0.5), (0.25, z + h * 0.3)], n=5, c=(x, y), cap0=False)
    tiers = 3
    for t in range(tiers):
        zb = z + h * (0.18 + 0.25 * t)
        r = h * (0.3 - 0.07 * t)
        lathe(bm_n, [(r, zb), (0, zb + h * 0.42)], n=7, c=(x, y), rot=rng.uniform(0, 1))


def cobbles(bm, x0, x1, y0, y1, zf, rng, sx=1.15, sy=0.75, gap=0.12):
    """Rows of slightly uneven cobbles; zf(x, y) = ground height."""
    y = y0
    row = 0
    while y < y1:
        x = x0 + (sx * 0.5 if row % 2 else 0)
        while x < x1:
            w = sx * rng.uniform(0.8, 1.15)
            cx = min(x + w / 2, x1 - w / 2) if x + w > x1 else x + w / 2
            h = rng.uniform(0.18, 0.3)
            z = zf(cx, y + sy / 2)
            chamfer_box(bm, (cx, y + sy / 2, z + h / 2 - 0.12), (w - gap, sy - gap, h), ch=0.06, drop_bottom=True)
            x += w
        y += sy
        row += 1


def setup_render(path, samples=32, w=1280, h=800, glare=False):  # compositor needs a GPU (EGL) here
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.filepath = path
    sc.view_settings.view_transform = 'Standard'  # keeps the glass at the palette #FFB35C
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    if glare:
        try:
            add_glare(sc)
        except Exception as ex:  # compositor API differs between versions; bloom is a bonus
            print('glare skipped:', ex)


def add_glare(sc):
    ng = bpy.data.node_groups.new('comp', 'CompositorNodeTree')
    sc.compositing_node_group = ng
    rl = ng.nodes.new('CompositorNodeRLayers')
    gl = ng.nodes.new('CompositorNodeGlare')
    out = ng.nodes.new('NodeGroupOutput')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    for k, v in (('Type', 'Bloom'), ('Quality', 'High')):
        if k in gl.inputs:
            gl.inputs[k].default_value = v
    if 'Threshold' in gl.inputs:
        gl.inputs['Threshold'].default_value = 1.2
    if 'Strength' in gl.inputs:
        gl.inputs['Strength'].default_value = 0.6
    if 'Size' in gl.inputs:
        gl.inputs['Size'].default_value = 0.6
    ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
    ng.links.new(gl.outputs['Image'], out.inputs[0])


def wall_piece(x, y0, y1, z0, height):
    """Small half-timbered wall (face toward +X) with stone plinth, for the wall lantern."""
    bp, bb, bs = bmesh.new(), bmesh.new(), bmesh.new()
    t = 0.8
    cuboid(bs, (x - t / 2, (y0 + y1) / 2, z0 + 0.6), (t + 0.2, y1 - y0, 1.6))
    cuboid(bp, (x - t / 2, (y0 + y1) / 2, z0 + 1.4 + height / 2), (t, y1 - y0, height))
    # beams on the face
    for yy in (y0 + 0.25, y1 - 0.25, (y0 + y1) / 2 + 2.2):
        cuboid(bb, (x + 0.05, yy, z0 + 1.4 + height / 2), (0.25, 0.5, height))
    for zz in (z0 + 1.55, z0 + 1.4 + height - 0.2, z0 + 1.4 + height * 0.55):
        cuboid(bb, (x + 0.05, (y0 + y1) / 2, zz), (0.25, y1 - y0, 0.4))
    # door frame + door
    dy = (y0 + y1) / 2 + 0.2
    cuboid(bb, (x + 0.1, dy, z0 + 6.3), (0.32, 4.5, 0.5))
    for s in (-1, 1):
        cuboid(bb, (x + 0.1, dy + s * 2.0, z0 + 3.1), (0.32, 0.5, 6.4))
    bd = bmesh.new()
    cuboid(bd, (x + 0.02, dy, z0 + 3.0), (0.2, 3.6, 6.0))
    add_mesh('mur_kamien', bs, mat_simple('mur_kamien', '#5E5C59'))
    add_mesh('tynk', bp, mat_simple('tynk', '#CFC7B6', 0.95))
    add_mesh('belki', bb, mat_simple('belki', '#3B2A1F', 0.8))
    add_mesh('drzwi', bd, mat_simple('drzwi', '#2E2017', 0.85))


def render1():
    """Three variants side by side at eye level, dusk C, on a stepped cobble terrace."""
    reset()
    rng = random.Random(3)
    world_c(1.1)
    sun_c(1.4, elev=7, az=235)
    # ground: lower cobble yard (z 0) and raised terrace (z 0.9) with steps for the bollard
    bmc = bmesh.new()
    cobbles(bmc, -12, 12, -9, 0.6, lambda x, y: 0.0, rng)
    cobbles(bmc, -12, 12, 3.0, 9.5, lambda x, y: 1.0, rng)
    add_mesh('bruk', bmc, mat_simple('bruk', '#7E7B76', 0.95))
    bmg = bmesh.new()
    cuboid(bmg, (0, -2, -0.3), (40, 30, 0.6))
    cuboid(bmg, (0, 9.5, 0.5), (40, 13, 1.0))
    cuboid(bmg, (0, 17.5, 0.9), (60, 16, 1.0))
    add_mesh('fuga', bmg, mat_simple('fuga', '#3F3D3A', 1.0))
    bms = bmesh.new()
    for i, (yy, zz) in enumerate(((1.2, 0.33), (2.2, 0.66))):
        cuboid(bms, (0, yy, zz / 2), (24, 1.0, zz))
    for xx in (-12.5, 12.5):
        chamfer_box(bms, (xx, 2.0, 0.6), (1.0, 3.2, 1.2), ch=0.1)
    add_mesh('schody', bms, mat_simple('schody', '#8E8C88', 0.9))
    # grass bank behind, pines
    bmgr = bmesh.new()
    lathe(bmgr, [(40, 0.9), (26, 3.0), (0, 5)], n=12, c=(0, 42), cap0=False)
    cuboid(bmgr, (0, 14.5, 0.95), (60, 10, 0.1))
    add_mesh('trawa', bmgr, mat_simple('trawa', '#3F6136', 1.0))
    bt, bn = bmesh.new(), bmesh.new()
    for i in range(14):
        pine(bt, bn, rng.uniform(-34, 34), rng.uniform(24, 48), 2.5, rng.uniform(9, 15), rng)
    add_mesh('pnie', bt, mat_simple('pnie', '#3B2A1F'))
    add_mesh('sosny', bn, mat_simple('sosny', '#203C2A', 1.0))
    mountains(rng, (0, 0), 900, 13)
    # lanterns
    oa, la = build_variant('a')
    pa = Vector((-1.6, -1.2, 0))
    place(oa, pa)
    point(pa + la, 1300)
    ob, lb = build_variant('b')
    pb = Vector((5.6, 4.6, 1.0))
    place(ob, pb)
    point(pb + lb, 300)
    wall_piece(-7.6, -4.0, 9.0, -0.2, 9.0)
    oc, lc = build_variant('c')
    cpos = Vector((-7.6 + 0.18, -1.9, 4.0))
    place(oc, cpos)
    point(cpos + lc, 160)
    camera((1.8, -17.5, 5.5), (-0.4, 1.0, 4.4), lens=28)
    setup_render(os.path.join(OUT, f'{VERSION}_1.png'))
    bpy.ops.render.render(write_still=True)


def render2():
    """A row of 4 street lanterns (a) along a rising cobbled street, from the game camera."""
    reset()
    rng = random.Random(7)
    world_c(1.1)
    sun_c(1.4, elev=8, az=215)

    def zf(x, y):
        return 0.07 * y + 1.2 * math.sin(y / 30.0)

    W = 9.0
    bmc = bmesh.new()
    cobbles(bmc, -W, W, -24, 130, zf, rng, sx=1.3, sy=0.85)
    add_mesh('bruk', bmc, mat_simple('bruk', '#7E7B76', 0.95))
    # gap bed, curbs, left retaining wall + grass bank, right slope down
    bg_, bk, bw, bgr = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    y = -24.0
    st = 2.0
    while y < 130:
        z = zf(0, y + st / 2)
        cuboid(bg_, (0, y + st / 2, z - 0.35), (2 * W + 0.2, st + 0.02, 0.7))
        for s in (-1, 1):
            cuboid(bk, (s * (W + 0.45), y + st / 2, z + 0.12), (0.9, st - 0.06, 0.5))
        # left wall (stepped blocks)
        cuboid(bw, (-W - 1.6, y + st / 2, z + 1.2 + 0.4 * math.sin(y)), (1.4, st - 0.08, 3.2))
        cuboid(bgr, (-W - 9, y + st / 2, z + 2.2), (14, st + 0.02, 1.2))
        cuboid(bgr, (W + 10, y + st / 2, z - 1.6), (19, st + 0.02, 1.4))
        y += st
    add_mesh('fuga', bg_, mat_simple('fuga', '#3F3D3A', 1.0))
    add_mesh('kraweznik', bk, mat_simple('kraweznik', '#A7A49D', 0.9))
    add_mesh('murek', bw, mat_simple('murek', '#5E5C59', 0.9))
    lathe(bgr, [(700, -4), (0, -3.5)], n=12, c=(0, 200), cap0=False)
    add_mesh('trawa', bgr, mat_simple('trawa', '#3F6136', 1.0))
    bt, bn = bmesh.new(), bmesh.new()
    for i in range(60):
        side = rng.choice((-1, 1))
        yy = rng.uniform(-20, 200)
        xx = side * rng.uniform(W + (14 if yy < 50 else 6), W + 45)
        pine(bt, bn, xx, yy, zf(0, yy) + (2.6 if side < 0 else -1.0), rng.uniform(10, 18), rng)
    add_mesh('pnie', bt, mat_simple('pnie', '#3B2A1F'))
    add_mesh('sosny', bn, mat_simple('sosny', '#203C2A', 1.0))
    mountains(rng, (0, 30), 900, 13)
    for i in range(4):
        yy = 18 + 24 * i
        side = -1 if i % 2 == 0 else 1
        objs, light = build_variant('a', prefix=f'{i}_')
        loc = Vector((side * (W + 0.5), yy, zf(0, yy)))
        rot = 0.0 if side < 0 else math.pi
        place(objs, loc, rot)
        point(loc + Matrix.Rotation(rot, 3, 'Z') @ light, 2500, 0.3)
    target = Vector((0, 34, zf(0, 34) + 3))
    camera(target + Vector((-12, -30, 16)), target, lens=17)
    setup_render(os.path.join(OUT, f'{VERSION}_2.png'))
    bpy.ops.render.render(write_still=True)


def render3():
    """Silhouettes of a, b, c on a light background (orthographic, front view from -Y)."""
    reset()
    w = bpy.data.worlds.new('white')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.85, 0.86, 0.88, 1)
    bg.inputs['Strength'].default_value = 1.0
    xs = {'a': -4.6, 'b': 0.9, 'c': 4.4}
    for k, x in xs.items():
        objs, _ = build_variant(k)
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
    camera((0, -40, 5.0), (0, 0, 5.0), ortho=17.5)
    setup_render(os.path.join(OUT, f'{VERSION}_3.png'), samples=8, glare=False)
    bpy.context.scene.view_settings.view_transform = 'Standard'
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == 'render':
        {'1': render1, '2': render2, '3': render3}[args[1]]()
    else:
        do_export()
