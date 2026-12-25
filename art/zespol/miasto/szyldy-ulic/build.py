"""Szyldy uliczne (miasto.szyldy-ulic): five hanging facade signs of Vaelthorn (piwo, kowadlo, ziola, poroze, chleb).

A forged arm springs from a bolted wall plate, runs out in a low curve and ends in one volute. Two short links go round
the arm and through iron lugs on the board. The carved emblem is one solid passing through the board, so it stands
proud on both faces. 1 unit = 1 stud, Z up; the wall is the plane y = 0, the sign sticks out towards -Y, faces look
along +-X; origin = centre of the wall plate. No textures, no lights.

    python3 art/zespol/miasto/szyldy-ulic/build.py [--render 1,2,3] [--out DIR] [--samples 16] [--no-glb]
"""
import bpy, math, os, sys
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]


def arg(name, default=''):
    return argv[argv.index(name) + 1] if name in argv else default


RENDERS = [s for s in arg('--render').split(',') if s]
OUT = arg('--out', HERE)
BUDGET = 350
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def material(name, hexc, rough=0.85, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(hexc), 1)
        p.inputs['Emission Strength'].default_value = emit
    return m


# part -> (Roblox material, colour, roughness, metallic)
IRON = ('Metal', '#1E1E22', 0.5, 0.6)
PAL = {
    'piwo': {'obwodka': ('Metal', '#6E5530', 0.55, 0.5), 'tarcza': ('WoodPlanks', '#3B2A1F', 0.85, 0),
             'godlo': ('Wood', '#C08A4C', 0.8, 0), 'akcent': ('SmoothPlastic', '#DDD5C2', 0.85, 0)},
    'kowadlo': {'obwodka': ('Metal', '#5C6168', 0.55, 0.5), 'tarcza': ('WoodPlanks', '#54291E', 0.85, 0),
                'godlo': ('SmoothPlastic', '#C6C9CB', 0.6, 0.1), 'akcent': ('Wood', '#D9A45C', 0.8, 0)},
    'ziola': {'obwodka': ('Metal', '#6E5530', 0.55, 0.5), 'tarcza': ('WoodPlanks', '#20352A', 0.85, 0),
              'godlo': ('SmoothPlastic', '#CFC7B6', 0.8, 0), 'akcent': ('SmoothPlastic', '#7F9C62', 0.85, 0)},
    'poroze': {'obwodka': ('Wood', '#6A4C34', 0.85, 0), 'tarcza': ('WoodPlanks', '#2A3F4A', 0.85, 0),
               'godlo': ('SmoothPlastic', '#D8CFBA', 0.8, 0), 'akcent': ('SmoothPlastic', '#A5835A', 0.85, 0)},
    'chleb': {'obwodka': ('Metal', '#6E5530', 0.55, 0.5), 'tarcza': ('WoodPlanks', '#46302A', 0.85, 0),
              'godlo': ('SmoothPlastic', '#C68F4E', 0.75, 0),
              'akcent': ('SmoothPlastic', '#E2D3B0', 0.85, 0)},
}
NAMES = list(PAL)
GEO = {}        # part -> [verts, triangles]


def put(part, verts, faces):
    g = GEO.setdefault(part, [[], []])
    off = len(g[0])
    g[0].extend(Vector(v) for v in verts)
    for f in faces:
        for k in range(1, len(f) - 1):
            g[1].append((f[0] + off, f[k] + off, f[k + 1] + off))


def area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def inset(p, d):
    """Mitred offset towards the material (outline counter-clockwise, holes clockwise)."""
    out = []
    for i, c in enumerate(p):
        c = Vector(c)
        e0, e1 = (c - Vector(p[i - 1])).normalized(), (Vector(p[(i + 1) % len(p)]) - c).normalized()
        n0, n1 = Vector((-e0.y, e0.x)), Vector((-e1.y, e1.x))
        out.append(c + (n0 + n1) * (d / max(0.45, 1 + n0.dot(n1))))
    return out


def solid(part, outline, half, holes=(), bevel=0.0):
    """Outline in (y, z) extruded to x = +-half. With bevel the widest section is at x = 0 and the faces shrink."""
    loops = [list(outline) if area(list(outline)) > 0 else list(outline)[::-1]]
    loops += [list(h) if area(list(h)) < 0 else list(h)[::-1] for h in holes]
    face = [inset(l, bevel) if bevel else [Vector(p) for p in l] for l in loops]
    flat = [p for l in face for p in l]
    tris = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in l] for l in face])
    n = len(flat)
    verts = [(half, p[0], p[1]) for p in flat] + [(-half, p[0], p[1]) for p in flat]
    faces = []
    for a, b, c in tris:
        if (flat[b] - flat[a]).cross(flat[c] - flat[a]) < 0:
            b, c = c, b
        faces += [(a, b, c), (n + a, n + c, n + b)]
    mids = [(0, *p) for l in loops for p in l] if bevel else []
    verts += mids
    s = 0
    for l in loops:
        k = len(l)
        for i in range(k):
            i, j = s + i, s + (i + 1) % k
            if bevel:
                faces += [(i, 2 * n + i, 2 * n + j, j), (2 * n + i, n + i, n + j, 2 * n + j)]
            else:
                faces.append((i, n + i, n + j, j))
        s += k
    put(part, verts, faces)


# ------------------------------------------------------------------------------------------------ forged bracket
CY = -1.78          # hanging axis of the board
HANG = 0.52         # links at CY +- HANG
ARM_Z = 0.46        # centre line of the level part of the arm
TOP = -0.02         # top of every board


def bracket(lug_z):
    # wall plate: chamfered, no back
    a, b, c, d = 0.24, 0.62, 0.16, 0.54
    v = [(-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b), (-c, -0.1, -d), (c, -0.1, -d), (c, -0.1, d), (-c, -0.1, d)]
    put('kute', v, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    for z in (-0.36, 0.38):     # bolt heads
        r = 0.09
        put('kute', [(-r, -0.09, z), (0, -0.09, z - r), (r, -0.09, z), (0, -0.09, z + r), (0, -0.2, z)],
            [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
    # arm + volute: flat bar, one continuous piece
    pts = [(-0.11, -0.04, 0.13, 0.12), (-0.3, 0.27, 0.115, 0.1), (-0.8, ARM_Z, 0.1, 0.075)]
    cy, r0 = CY - HANG - 0.2, 0.47
    steps, turns = 8, 1.15
    for i in range(steps + 1):
        t = i / steps
        th, r = 2 * math.pi * turns * t ** 1.2, r0 * (1 - 0.72 * t)
        pts.append((cy - r * math.sin(th), ARM_Z + r0 - r * math.cos(th), 0.1 - 0.02 * t, 0.075 - 0.02 * t))
    n = len(pts)
    vs, fs = [], []
    for i, (y, z, w, h) in enumerate(pts):
        p, q = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        t = Vector((q[0] - p[0], q[1] - p[1])).normalized()
        o = Vector((-t.y, t.x)) * h
        vs += [(-w, y + o.x, z + o.y), (w, y + o.x, z + o.y), (w, y - o.x, z - o.y), (-w, y - o.x, z - o.y)]
    for i in range(n - 1):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            fs.append((a, b, b + 4, a + 4))
    fs.append(tuple((n - 1) * 4 + k for k in range(4)))
    put('kute', vs, fs)
    # links: a long diamond loop round the arm and through the lug
    for s in (-1, 1):
        y = CY + s * HANG
        zt, zb = ARM_Z + 0.2, 0.08
        zm, hh = (zt + zb) / 2, (zt - zb) / 2
        vs, fs = [], []
        for i, (ux, uz) in enumerate(((0.2, 0), (0, 1), (-0.2, 0), (0, -1))):
            r = 0.05
            ox, oz = (ux / 0.2 if ux else 0), uz
            c = (ux, y, zm + uz * hh)
            vs += [(c[0] + ox * r * 1.3, y, c[2] + oz * r), (c[0] - ox * r, y - r, c[2] - oz * r),
                   (c[0] - ox * r, y + r, c[2] - oz * r)]
        for i in range(4):
            j = (i + 1) % 4
            for k in range(3):
                l = (k + 1) % 3
                fs.append((i * 3 + k, j * 3 + k, j * 3 + l, i * 3 + l))
        put('kute', vs, fs)
        # lug: strap standing on the board, the link passes through it
        w, t, z0, z1 = 0.07, 0.1, lug_z - 0.12, 0.2
        q = [(-t, y - w), (t, y - w), (t, y + w), (-t, y + w)]
        put('kute', [(*p, z0) for p in q] + [(*p, z1) for p in q],
            [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)] + [(4, 5, 6, 7)])


# ------------------------------------------------------------------------------------------------ boards, emblems
def mirror(right):
    """Closed symmetric outline from its right half, listed top to bottom (points on the axis are not doubled)."""
    return right + [(-u, v) for u, v in right[::-1] if u > 1e-6]


def ell(rx, rz, n):
    return [(rx * math.sin(2 * math.pi * (i + 0.5) / n), rz * math.cos(2 * math.pi * (i + 0.5) / n)) for i in range(n)]


BOARDS = {
    'piwo': ell(1.17, 1.17, 12),
    'kowadlo': mirror([(0.72, 1.2), (1.1, 0.82), (1.1, -0.82), (0.72, -1.2)]),
    'ziola': ell(1.02, 1.24, 12),
    'poroze': mirror([(0.72, 1.06), (1.12, 1.2), (1.06, 0.1), (0.7, -0.72), (0, -1.22)]),
    'chleb': mirror([(0, 1.22), (0.62, 1.06), (1.04, 0.56), (1.1, -1.18)]),
}


def place(pts, du=0.0, dv=0.0):
    return [(CY + u + du, TOP + dv + v) for u, v in pts]


def bar(u0, v0, u1, v1, w0, w1):
    d = Vector((u1 - u0, v1 - v0)).normalized()
    n = Vector((-d.y, d.x))
    return [(u0 - n.x * w0, v0 - n.y * w0), (u1 - n.x * w1, v1 - n.y * w1), (u1 + n.x * w1, v1 + n.y * w1),
            (u0 + n.x * w0, v0 + n.y * w0)]


def leaf(u, v, ang, ln, w):
    c, s = math.cos(ang), math.sin(ang)
    return [(u + a * c - b * s, v + a * s + b * c) for a, b in ((0, 0), (ln * 0.5, -w), (ln, 0), (ln * 0.5, w))]


def emblem(key):
    """[(part, outline, half thickness, holes, bevel)] in board coordinates (u, v)."""
    if key == 'piwo':
        return [
            ('godlo', [(-0.62, -0.78), (0.32, -0.78), (0.27, 0.3), (-0.57, 0.3)], 0.25, (), 0),
            ('godlo', [(0.26, 0.16), (0.68, 0.16), (0.84, 0.0), (0.84, -0.4), (0.62, -0.6), (0.26, -0.6),
                       (0.28, -0.4), (0.6, -0.34), (0.6, -0.08), (0.28, -0.04)],
             0.18, (), 0),
            ('akcent', [(-0.72, 0.2), (-0.44, 0.16), (-0.38, -0.14), (-0.14, -0.12), (-0.08, 0.18), (0.4, 0.2),
                        (0.45, 0.48), (0.14, 0.78), (-0.5, 0.76), (-0.76, 0.48)], 0.31, (), 0)]
    if key == 'kowadlo':
        return [
            ('godlo', [(-1.08, 0.12), (-0.5, 0.14), (0.78, 0.14), (0.78, -0.2), (0.24, -0.34), (0.2, -0.56),
                       (0.7, -0.76), (0.7, -1.02), (-0.7, -1.02), (-0.7, -0.76), (-0.2, -0.56), (-0.26, -0.3),
                       (-0.62, -0.16)],
             0.3, (), 0.05),
            # R38: a longer hammer, clear of the anvil's face, so both outlines read from the street
            ('akcent', bar(-0.3, 0.48, 0.86, 0.94, 0.105, 0.125), 0.2, (), 0),
            ('godlo', bar(-0.48, 0.88, -0.2, 0.26, 0.21, 0.21), 0.3, (), 0.04)]
    if key == 'ziola':
        return [
            ('godlo', [(-0.68, 0.06), (0.68, 0.06), (0.62, -0.14), (0.44, -0.56), (0.2, -0.68), (0.42, -0.88),
                       (-0.42, -0.88), (-0.2, -0.68), (-0.44, -0.56), (-0.62, -0.14)], 0.27, (), 0),
            ('godlo', bar(0.2, 0.0, 0.56, 0.72, 0.075, 0.12), 0.17, (), 0),
            ('akcent', leaf(-0.3, 0.02, 2.2, 0.66, 0.17), 0.21, (), 0),
            ('akcent', leaf(-0.1, 0.0, 1.6, 0.94, 0.2), 0.21, (), 0)]
    if key == 'poroze':
        r = [(0.06, -0.46), (0.5, -0.32), (0.82, 0.0), (0.93, 0.42), (0.74, 0.98), (0.74, 0.44), (0.62, 0.22),
             (0.42, 0.84), (0.44, 0.08), (0.32, -0.08), (0.13, 0.42), (0.13, -0.14)]
        return [('godlo', r, 0.21, (), 0), ('godlo', [(-u, v) for u, v in r], 0.21, (), 0),
                ('akcent', mirror([(0.2, -0.16), (0.24, -0.42), (0, -0.84)]), 0.27, (), 0)]
    loaf = [(-0.8, -0.5), (0.8, -0.5), (0.94, -0.3), (0.9, 0.02), (0.68, 0.3), (0.3, 0.46), (-0.3, 0.46), (-0.68, 0.3),
            (-0.9, 0.02), (-0.94, -0.3)]
    return [('godlo', loaf, 0.3, (), 0.09)] + [
        ('akcent', bar(u - 0.09, -0.24, u + 0.13, 0.26, 0.06, 0.075), 0.345, (), 0) for u in (-0.48, -0.02, 0.44)]


def edge_height(pts, u):
    """Top of the board outline above u."""
    best = -9
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if min(a[0], b[0]) <= u <= max(a[0], b[0]) and abs(a[0] - b[0]) > 1e-6:
            best = max(best, a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0]))
    return best


def build(key):
    GEO.clear()
    pts = BOARDS[key]
    if area(pts) < 0:
        pts = pts[::-1]
    dv = -max(v for _, v in pts)
    bracket(TOP + dv + edge_height(pts, HANG))
    solid('obwodka', place(pts, dv=dv), 0.075)
    solid('tarcza', place([tuple(p) for p in inset(pts, 0.1)], dv=dv), 0.115)
    for part, out, half, holes, bevel in emblem(key):
        solid(part, place(out, dv=dv), half, [place(h, dv=dv) for h in holes], bevel)
    root = bpy.data.objects.new(f'city_streetsign_{key}_01', None)
    scene.collection.objects.link(root)
    total, ys, zs, xs = 0, [], [], []
    for part, (verts, tris) in GEO.items():
        rbx, col, rough, metal = IRON if part == 'kute' else PAL[key][part]
        name = f'szu_{key}_{part}'
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], tris)
        me.materials.append(material(name, col, rough, metal))
        me.validate()
        ob = bpy.data.objects.new(f'{name}__{rbx}', me)
        ob.parent = root
        scene.collection.objects.link(ob)
        # signed volume > 0 = faces point outwards
        vol = sum(verts[a].dot(verts[b].cross(verts[c])) for a, b, c in tris) / 6
        print(f'    {part:8} {len(me.polygons):4} tris  vol {vol:+.3f}  {rbx} {col}')
        total += len(me.polygons)
        for v in verts:
            xs.append(v.x), ys.append(v.y), zs.append(v.z)
    print(f'{key}: {total} tris, {len(GEO)} materials, y {min(ys):.2f}..{max(ys):.2f}, z {min(zs):.2f}..{max(zs):.2f}, '
          f'x +-{max(xs):.2f}')
    assert total <= BUDGET and len(GEO) <= 5 and min(ys) >= -3.2 and max(ys) <= 1e-6, key
    if '--no-glb' not in argv:
        bpy.ops.object.select_all(action='DESELECT')
        root.select_set(True)
        for o in root.children:
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'v1_{key}.glb'), export_format='GLB', use_selection=True,
                                  export_yup=True, export_apply=True)
    return root


ROOTS = {k: build(k) for k in NAMES}

# ------------------------------------------------------------------------------------------------ renders
TMP = []


def rbox(loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    o.data.materials.append(m)
    TMP.append(o)


def light(kind, loc, energy, col, target=(0, 0, 0), size=1.0):
    l = bpy.data.lights.new('l', kind)
    l.energy, l.color = energy, srgb(col)
    if kind == 'AREA':
        l.size = size
    elif kind == 'POINT':
        l.shadow_soft_size = size
    o = bpy.data.objects.new('l', l)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(o)
    TMP.append(o)


def shoot(n, loc, target, lens):
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    c.data.lens = lens
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(c)
    scene.camera = c
    scene.render.filepath = os.path.join(OUT, f'v1_{n}.png')
    bpy.ops.render.render(write_still=True)
    for o in TMP + [c]:
        bpy.data.objects.remove(o)
    TMP.clear()


def lantern(x, z):
    rbox((x, -0.25, z + 0.62), (0.16, 0.5, 0.12), M['metal'])
    rbox((x, -0.55, z + 0.5), (0.6, 0.6, 0.14), M['metal'])
    rbox((x, -0.55, z), (0.42, 0.42, 0.85), M['lampa'])
    rbox((x, -0.55, z - 0.5), (0.54, 0.54, 0.12), M['metal'])
    light('POINT', (x, -1.5, z), 260, '#FFC27C', size=0.3)


if RENDERS:
    M = {'tynk': material('r_tynk', '#8F8A80', 0.95), 'belka': material('r_belka', '#3B2A1F'),
         'kamien': material('r_kamien', '#5E5C59', 0.95), 'bruk': material('r_bruk', '#55534F', 0.95),
         'metal': material('r_metal', '#1E1E22'), 'lampa': material('r_lampa', '#FFB35C', emit=5),
         'plaszcz': material('r_plaszcz', '#3F4A5E'), 'skora': material('r_skora', '#B08A6C'),
         'nogi': material('r_nogi', '#2E2A2A'), 'okno': material('r_okno', '#FFB35C', emit=1.6)}
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = int(arg('--samples', '16'))
    try:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception as e:
        print('no denoiser', e)
    scene.render.resolution_x, scene.render.resolution_y = 1120, 630
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = 0.7
    w = bpy.data.worlds.new('w')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*srgb('#46567A'), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.75
    scene.world = w

    def show(keys):
        for k, r in ROOTS.items():
            for o in r.children:
                o.hide_render = k not in keys

    def reset():
        for r in ROOTS.values():
            r.location, r.rotation_euler = (0, 0, 0), (0, 0, 0)

    if '1' in RENDERS:      # carved faces, square on: every sign turned with its own strip of wall
        show(NAMES)
        for i, k in enumerate(NAMES):
            x = (i - 2) * 4.1
            ROOTS[k].rotation_euler = (0, 0, math.pi / 2)     # -Y goes to +X, so the wall strip is on the left
            ROOTS[k].location = (x - 1.6, 0, 0)
            rbox((x - 1.72, 0, -0.8), (0.24, 1.6, 4.4), M['tynk'])
        rbox((0, 40, 0), (200, 0.2, 120), material('r_tlo', '#6A7590', 0.95))
        light('AREA', (-7, -12, 7), 1500, '#FFC98C', size=4)
        light('AREA', (9, -10, 3), 350, '#A9BDE8', size=6)
        shoot(1, (-0.1, -30, -0.6), (-0.1, 0, -0.62), 51)
        reset()

    def facade(x0, x1):
        cx, L = (x0 + x1) / 2, x1 - x0
        rbox((cx, 0.5, 9), (L, 1, 18), M['tynk'])
        rbox((cx, 0.42, 1.1), (L, 1.1, 2.2), M['kamien'])
        for z in (5.9, 11.6):
            rbox((cx, -0.1, z), (L, 0.3, 0.6), M['belka'])
        rbox((cx, -9, -0.1), (L * 3, 30, 0.2), M['bruk'])

    if '2' in RENDERS:      # from the street, eye level, 3/4 along the facade
        show(NAMES)
        facade(-30, 26)
        for i, k in enumerate(NAMES):
            ROOTS[k].location = ((i - 2) * 4.6, 0, 9.6)
        for x in (-11.7, -7, -2.4, 2.2, 6.8):
            lantern(x, 6.9)
        shoot(2, (-20, -13, 5), (-0.4, 0, 8.4), 42)
        reset()
    if '3' in RENDERS:
        show(('piwo', 'poroze', 'chleb'))
        facade(-20, 26)
        for x in (-5.2, 0.2, 5.6, 11):
            rbox((x, -0.08, 8.8), (0.5, 0.26, 5.4), M['belka'])
        for x, k in ((-2.5, 'piwo'), (2.9, 'poroze'), (8.3, 'chleb')):
            ROOTS[k].location = (x, 0, 9.7)
        rbox((-2.4, -0.05, 3), (3.4, 0.3, 6), M['belka'])
        rbox((3.6, -0.02, 3.9), (2.6, 0.2, 2.4), M['okno'])
        rbox((3.6, -0.1, 3.9), (0.16, 0.2, 2.4), M['belka'])
        lantern(-6.6, 5.0)
        lantern(0.3, 5.0)
        lantern(9.0, 5.0)
        # 5-stud person
        px, py = -4.6, -4.0
        for s in (-1, 1):
            rbox((px + s * 0.42, py, 1), (0.7, 0.75, 2), M['nogi'])
            rbox((px + s * 1.15, py, 2.95), (0.5, 0.6, 1.9), M['plaszcz'])
        rbox((px, py, 2.95), (1.7, 0.85, 1.9), M['plaszcz'])
        rbox((px, py, 4.45), (1.0, 1.0, 1.1), M['skora'])
        shoot(3, (-13.5, -21, 5.2), (0.9, -1, 5.3), 36)
        reset()
