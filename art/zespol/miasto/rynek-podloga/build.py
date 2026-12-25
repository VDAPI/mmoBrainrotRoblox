"""Stone inlays for the paving of the great square (miasto.rynek-podloga, R37).

    python3 build.py [--render top,eye,ring] [--out <dir>] [--samples 14] [--no-glb]

1 Blender unit = 1 stud, Z up, ground = 0, pivot = the middle of the layout (ring: the monument). GLB is Y up.
One mesh per colour, `ryp_<part>__Slate`, no textures; plus the 1-stud marker cube `<name>__ref`.
A slab is a top and one ring of slopes: 45 degrees at the ground, running on to -0.4, so no gap opens on uneven
terrain; the slopes of neighbours cross under the ground. No undersides."""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VER, PI, DEEP = 'v3', math.pi, 0.4
arg = lambda n, d=None: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
rng = random.Random(37)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene

COL = {'plyty': '#9A978F', 'plyty_ciemne': '#7F7C76', 'ornament': '#5F5E5F'}  # v3: STYL's warm grey, no road markings on the cobbles
LIMIT = {'ring': 700, 'kerb': 120, 'cross': 500, 'end': 40}
MID = Vector((184, -45, 0))  # the floor's pivot: map x, -z
# what stands on the square (map x, z, radius): no kerb under it (Data/Town furniture, PLAZA; 2026-12-25)
THINGS = [(212, 84, 1.6), (210, 94, 8.2), (205, 115, 2.4), (206, 128.4, 3.5), (180, 126.6, 2.4), (168, 76, 8.8), (222, 118, 2.6),
          (226, 42, 6.7), (236, 102, 12), (112, 77, 6.8), (109.4, 42, 2.4), (130.4, 3.3, 1), (127.8, 47.5, 1), (108, 47.5, 1)]


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def material(name, hexc, rough=0.9):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    p.inputs['Roughness'].default_value = rough
    return m


MATS = {k: material(k, h) for k, h in COL.items()}
GEO = {}


def raw(m, verts, faces):
    vv, ff = GEO.setdefault(m, ([], []))
    o = len(vv)
    vv += [tuple(v) for v in verts]
    ff += [[i + o for i in f] for f in faces]


def grow(P, d):
    """The counter-clockwise polygon P with every edge moved out by d."""
    R = []
    for i, p in enumerate(P):
        a, b = (p - P[i - 1]).normalized(), (P[(i + 1) % len(P)] - p).normalized()
        n, k = Vector((a.y, -a.x)), Vector((b.y, -b.x))
        R.append(p + (n + k) * (d / (1 + n.dot(k))))
    return R


def slab(m, P, h=None):
    """Footprint P at the ground, counter-clockwise."""
    P = [Vector(p) for p in P]
    if sum(P[i - 1].cross(P[i]) for i in range(len(P))) < 0:
        P.reverse()
    h, n = h or rng.uniform(0.11, 0.15), len(P)
    raw(m, [(*p, h) for p in grow(P, -h)] + [(*p, -DEEP) for p in grow(P, DEEP)],
        [list(range(n))] + [[n + i, n + (i + 1) % n, (i + 1) % n, i] for i in range(n)])
    return h


pol = lambda r, a: (r * math.cos(a), r * math.sin(a))


def cuts(a, b, n, j):
    """n + 1 cuts from a to b, the inner ones a little off."""
    s = (b - a) / n
    return [a + s * i + (rng.uniform(-j, j) * s if 0 < i < n else 0) for i in range(n + 1)]


# ======================================================================================================= models
G = 0.075       # half a joint


def ring():
    MID, RM, C = 27.5, 2.5, Vector(pol(27.5, PI / 4))
    ROWS = ((25.0, 25.7, 'ornament', 5), (25.7, 27.5, 'plyty_ciemne', 7), (27.5, 29.3, 'plyty', 7), (29.3, 30.0, 'ornament', 5))
    for i, (r0, r1, m, n) in enumerate(ROWS):
        r0, r1 = r0 + (G if i else 0), r1 - (G if i < 3 else 0)

        def hit(r):      # where the row's edge meets the medallion, as an angle off the diagonal
            R = RM + 2 * G
            return math.acos(max(-1, min(1, (r * r + MID * MID - R * R) / (2 * r * MID)))) if abs(r - MID) < R else 0
        for side in (0, 1):
            A = (lambda a: a) if side == 0 else (lambda a: PI / 2 - a)
            end = PI / 4 - 0.115
            S = cuts(0, end, n, 0.13)
            for k in range(n):
                a, b = S[k], S[k + 1]
                mm = m
                if m != 'ornament' and rng.random() < 0.12:
                    mm = 'plyty' if m == 'plyty_ciemne' else 'plyty_ciemne'
                g0, g1 = G / r0, G / r1
                P = [pol(r1, A(a + g1)), pol(r0, A(a + g0))]
                if k < n - 1:
                    P += [pol(r0, A(b - g0)), pol(r1, A(b - g1))]
                else:    # the last slab is cut to the medallion
                    p, q = Vector(pol(r0, A(PI / 4 - hit(r0)))), Vector(pol(r1, A(PI / 4 - hit(r1))))
                    N = 1 if m == 'ornament' else 2
                    P += [C + (p.lerp(q, t / N) - C).normalized() * (RM + 2 * G) for t in range(N + 1)]
                slab(mm, P)
    # the medallion: a dark rim, a light disc, an hourglass that stands upright for someone facing the monument
    N, h = 18, 0.12
    Q = lambda r, z: [(C.x + r * math.cos(2 * PI * i / N), C.y + r * math.sin(2 * PI * i / N), z) for i in range(N)]
    q = [[i, (i + 1) % N, N + (i + 1) % N, N + i] for i in range(N)]
    raw('ornament', Q(RM + DEEP, -DEEP) + Q(RM - h, h), q)
    raw('ornament', Q(RM - h, h) + Q(2.0, h), q)
    raw('plyty', Q(2.0, h), [list(range(N))])
    out = C.normalized()
    side = Vector((-out.y, out.x))
    at = lambda u, v: (*(C + side * u - out * v), 0.155)
    for s in (1, -1):
        f = lambda F: [x[::-1] for x in F] if s > 0 else F
        raw('ornament', [at(-1.12, 1.5 * s), at(1.12, 1.5 * s), at(1.12, 1.16 * s), at(-1.12, 1.16 * s)], f([[0, 1, 2, 3]]))
        raw('ornament', [at(-0.84, 1.0 * s), at(0.84, 1.0 * s), at(0.13, 0), at(-0.13, 0)], f([[0, 1, 2, 3]]))


def kerb():
    X = [-6, -3.25, -1.2, 1.75, 3.85, 6]
    for i in range(5):
        a, b, j = X[i] + G, X[i + 1] - G, lambda: rng.uniform(-0.05, 0.05)
        y0, y1 = -0.27 + G, 0.8
        slab('plyty_ciemne' if i == 3 else 'plyty', [(a + j() * (i > 0), y0), (b + j() * (i < 4), y0), (b + j() * (i < 4), y1 - rng.uniform(0, 0.08) * (i < 4)), (a, y1 - rng.uniform(0, 0.08) * (i > 0))])
    X = [-6, -2.3, 0.5, 3.0, 6]
    for i in range(4):
        slab('ornament', [(X[i] + G, -0.8), (X[i + 1] - G, -0.8), (X[i + 1] - G, -0.27 - G), (X[i] + G, -0.27 - G)])


def cross():
    # a framed plate; in it an oval of two rings of wedges round a dark eye with a light rhombus
    N, K = 12, 1.23
    ov = lambda r, a: (r * math.cos(a), r * K * math.sin(a))
    h = slab('ornament', [ov(1.25, 2 * PI * i / N) for i in range(N)], 0.12)
    raw('plyty', [(0.66, 0, h + 0.035), (0, 0.98, h + 0.035), (-0.66, 0, h + 0.035), (0, -0.98, h + 0.035)], [[0, 1, 2, 3]])
    for r0, r1, n, m, off in ((1.25, 2.6, 9, 'plyty_ciemne', 0.2), (2.6, 4.15, 13, 'plyty', 0.0)):
        r0 += 2 * G
        S = cuts(off, off + 2 * PI, n, 0.08)
        for a, b in zip(S, S[1:]):
            g0, g1 = G / r0, G / r1
            slab(m, [ov(r0, a + g0), ov(r1, a + g1), ov(r1, (a + b) / 2), ov(r1, b - g1), ov(r0, b - g0)])
    F, R = 0.65, 4.15 + 2 * G
    X, Y = 5 - F - 2 * G, 6 - F - 2 * G
    for sx in (1, -1):
        for sy in (1, -1):
            f = lambda P: [(sx * p[0], sy * p[1]) for p in P]
            slab('plyty_ciemne', f([(X, 2.25), (X, Y), (1.85, Y)] + [ov(R, a) for a in (1.11, 0.95, 0.79, 0.63, 0.47)]))
    for s in (1, -1):       # the frame: two long stones a side
        c, d = rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8)
        for u, v in ((-6, c - G), (c + G, 6)):
            slab('ornament', [(s * 5, u), (s * 5, v), (s * (5 - F), v), (s * (5 - F), u)])
        for u, v in ((-5 + F + 2 * G, d - G), (d + G, 5 - F - 2 * G)):
            slab('ornament', [(u, s * 6), (v, s * 6), (v, s * (6 - F)), (u, s * (6 - F))])


def end():
    # the stone that closes a kerb's free end
    slab('ornament', [(-0.95, -0.95), (0.95, -0.95), (0.95, 0.95), (-0.95, 0.95)], 0.2)
    raw('plyty', [(0.5, 0, 0.235), (0, 0.5, 0.235), (-0.5, 0, 0.235), (0, -0.5, 0.235)], [[0, 1, 2, 3]])


# ======================================================================================================= objects
def flush(name):
    root = bpy.data.objects.new(name, None)
    SC.collection.objects.link(root)
    for m, (vv, ff) in GEO.items():
        me = bpy.data.meshes.new('ryp_%s__Slate' % m)
        me.from_pydata(vv, [], ff)
        me.materials.append(MATS[m])
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        b.to_mesh(me)
        b.free()
        o = bpy.data.objects.new(me.name, me)
        SC.collection.objects.link(o)
        o.parent = root
    GEO.clear()
    return root


MODELS = {}
for k_, fn in (('ring', ring), ('kerb', kerb), ('cross', cross), ('end', end)):
    rng.seed(37)
    fn()
    name_ = 'city_rynek_%s_01' % k_
    root = MODELS[k_] = flush(name_)
    if '--parts' in sys.argv:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
        ref = bpy.context.active_object
        ref.name = ref.data.name = name_ + '__ref'
        bpy.ops.object.select_all(action='DESELECT')
        for o in (root, *root.children, ref):
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, '%s_%s.glb' % (VER, k_)), use_selection=True, export_format='GLB', export_yup=True, export_apply=True)
        bpy.data.objects.remove(ref)
    vs = [v.co for c in root.children for v in c.data.vertices]
    g = []                      # the footprint where the slopes cross the ground
    for c in root.children:
        for e in c.data.edges:
            p, q = (c.data.vertices[i].co for i in e.vertices)
            if p.z * q.z < 0:
                g.append(p.lerp(q, p.z / (p.z - q.z)))
    tr = {c.name: sum(len(p.vertices) - 2 for p in c.data.polygons) for c in root.children}
    faces_down = sum(p.normal.z <= 0 for c in root.children for p in c.data.polygons)
    print('CARD', k_, sum(tr.values()), '/', LIMIT[k_], tr, 'ground', *('%.2f..%.2f' % (min(v[i] for v in g), max(v[i] for v in g)) for i in (0, 1)),
          'z %.2f..%.3f' % (min(v.z for v in vs), max(v.z for v in vs)), 'down', faces_down)
    if sum(tr.values()) > LIMIT[k_] or faces_down:
        raise SystemExit('over the limit or a face looks down: ' + k_)
    for c in root.children:     # the next model needs the same mesh names
        c.name = c.data.name = k_ + '_' + c.name

# ======================================================================================================= the square
SHOTS = [s for s in (arg('--render') or '').split(',') if s]
if True:
    OUT = arg('--out', HERE)
    PLACED = []
    for r in MODELS.values():
        for c in r.children:
            c.hide_render = True

    def put(k, x, z, yaw=0.0):
        for c in MODELS[k].children:
            o = bpy.data.objects.new(c.name, c.data)
            o.matrix_world = Matrix.Translation((x, -z, 0)) @ Matrix.Rotation(yaw, 4, 'Z')
            SC.collection.objects.link(o)
            PLACED.append(o)

    for i in range(4):
        put('ring', 176, 20, i * PI / 2)
    put('cross', 204, 56)
    count, ENDS = 0, []

    def near_road(p, a, b, w):
        d = b - a
        return (p - (a + d * max(0, min(1, (p - a).dot(d) / d.length_squared)))).length < w
    V2 = lambda x, z: Vector((x, -z))
    X0 = V2(204, 56)
    MAIN, SIDE = [V2(106, 56), V2(262, 56)], [V2(196, -40), V2(204, -26), X0, V2(160, 130)]
    for a, b, w, other, ow in ((X0, V2(106, 56), 12, SIDE, 10.2), (X0, V2(262, 56), 12, SIDE, 10.2), (X0, V2(204, -26), 10, MAIN, 15.6),
                               (X0, V2(160, 130), 10, MAIN, 15.6)):
        d = (b - a).normalized()
        n = Vector((-d.y, d.x))
        for s in (1, -1):       # from the crossing outwards
            t, runs = 6.0, []
            while t <= (b - a).length - 5.9:
                p = a + d * t + n * s * (w / 2 + 0.8)
                E = [p + d * u for u in (-6, -3, 0, 3, 6)]
                if all((e - V2(176, 20)).length > 30.9 for e in E) and not any(near_road(e, u, v, ow / 2) for e in E for u, v in zip(other, other[1:])) and not any(
                        (e - V2(x, z)).length < q + 1 for e in E for x, z, q in THINGS):
                    if runs and abs(runs[-1][-1] + 12 - t) < 0.01:
                        runs[-1].append(t)
                    else:
                        runs.append([t])
                    t += 12
                else:
                    t += 0.25
            at = lambda u: a + d * u + n * s * (w / 2 + 0.8)
            for run in runs:
                if len(run) < 2:
                    continue        # a lone stone line reads as a mistake
                for u in run:
                    put('kerb', at(u).x, -at(u).y, math.atan2(d.y, d.x) + (0 if s > 0 else PI))
                    count += 1
                for u in (run[0] - 6.95, run[-1] + 6.95):
                    if u > 0.5 and all((at(u) - e).length > 2.2 for e in ENDS):     # one stone where two kerbs meet
                        ENDS.append(at(u))
                        put('end', at(u).x, -at(u).y, math.atan2(d.y, d.x))
    print('KERBS', count)
    # the whole floor as one model: one mesh per colour (42 kerbs and 4 quarters apart were 141 meshes in the game)
    root = bpy.data.objects.new('city_rynek_floor_01', None)
    SC.collection.objects.link(root)
    total, box = 0, []
    for m in COL:
        bm = bmesh.new()
        for o in PLACED:
            if o.name.split('.')[0].endswith('_ryp_%s__Slate' % m):
                me = o.data.copy()
                me.transform(Matrix.Translation(-MID) @ o.matrix_world)
                bm.from_mesh(me)
        me = bpy.data.meshes.new('ryp_%s__Slate' % m)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        for p in me.polygons:
            p.material_index = 0
        me.materials.clear()
        me.materials.append(MATS[m])
        o = bpy.data.objects.new(me.name, me)
        SC.collection.objects.link(o)
        o.parent = root
        total += len(me.polygons)
        box += [v.co for v in me.vertices]
    for o in PLACED:
        bpy.data.objects.remove(o)
    lo, hi = ([fn(v[i] for v in box) for i in range(3)] for fn in (min, max))
    print('FLOOR tris %d box %s %s middle %s size %s' % (total, *([round(q, 3) for q in t] for t in (
        lo, hi, [(a + b) / 2 for a, b in zip(lo, hi)], [b - a for a, b in zip(lo, hi)]))))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
    ref = bpy.context.active_object
    ref.name = ref.data.name = 'city_rynek_floor_01__ref'
    bpy.ops.object.select_all(action='DESELECT')
    for o in (root, *root.children, ref):
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, '%s_floor.glb' % VER), use_selection=True, export_format='GLB', export_yup=True, export_apply=True)
    bpy.data.objects.remove(ref)
    root.location = MID
    if not SHOTS:
        raise SystemExit

    def prim(m, kind, x, z, r, h, z0=0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=kind, radius=r, depth=h, location=(x, -z, z0 + h / 2))
        bpy.context.active_object.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=900, location=(184, -45, 0))
    gm = material('ground', '#8A8782', 1.0)      # cobbles, warm and flat, as the game shows them
    nt = gm.node_tree
    tc, vo, mix = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeTexVoronoi'), nt.nodes.new('ShaderNodeMixRGB')
    vo.inputs['Scale'].default_value = 0.9
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    nt.links.new(vo.outputs['Color'], mix.inputs[0])
    mix.inputs[1].default_value, mix.inputs[2].default_value = (*srgb('#827D74'), 1), (*srgb('#938D83'), 1)
    nt.links.new(mix.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    bpy.context.active_object.data.materials.append(gm)
    st, dk = material('stone', '#8E8C88'), material('dark', '#5E5C59')
    prim(st, 48, 176, 20, 22, 0.25)
    prim(dk, 32, 176, 20, 13, 2)
    prim(st, 8, 176, 20, 4, 16)
    prim(dk, 8, 176, 20, 2, 16, 16)
    prim(dk, 8, 152, 59, 0.9, 5.2)               # the player's height
    SC.render.engine = 'CYCLES'
    SC.cycles.samples, SC.cycles.use_denoising = int(arg('--samples', 14)), True
    SC.render.resolution_x, SC.render.resolution_y = 1280, 800
    SC.view_settings.view_transform = 'Standard'
    SC.render.image_settings.file_format = 'JPEG'
    w = SC.world = bpy.data.worlds.new('w')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*srgb('#9DB9D8'), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.angle, sun.data.color = 3.6, 0.02, (1, 0.94, 0.85)
    sun.rotation_euler = (math.radians(48), 0, math.radians(-35))
    SC.collection.objects.link(sun)
    cam = SC.camera = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    SC.collection.objects.link(cam)
    CAMS = {'top': ((150, -150, 95), (182, -38, 0), 28), 'eye': ((130, -56, 7), (176, -20, 3), 17),
            'ring': ((143, -52, 9), (158, -38, 0), 28), 'cross': ((190, -70, 10), (204, -56, 0), 26)}
    for s in SHOTS:
        p, t, f = CAMS[s]
        cam.location, cam.data.lens = p, f
        cam.data.clip_end = 2000
        cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        SC.render.filepath = os.path.join(OUT, '%s_%s.jpg' % (VER, s))
        bpy.ops.render.render(write_still=True)
