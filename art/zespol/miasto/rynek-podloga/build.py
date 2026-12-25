"""Stone inlays for the paving of the great square (miasto.rynek-podloga, R37).

    python3 build.py [--render top,eye,ring] [--out <dir>] [--samples 14] [--no-glb]

1 Blender unit = 1 stud, Z up, ground = 0, pivot = the middle of the layout (ring: the monument). GLB is Y up.
One mesh per colour, `ryp_<part>__Slate`, no textures; plus the 1-stud marker cube `<name>__ref`.
A slab is a top and one ring of slopes: 45 degrees at the ground, running on to -0.4, so no gap opens on uneven
terrain; the slopes of neighbours cross under the ground. No undersides."""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VER, PI, DEEP = 'v5', math.pi, 0.4
arg = lambda n, d=None: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
rng = random.Random(37)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene

COL = {'plyty': '#9A978F', 'plyty_ciemne': '#7F7C76', 'ornament': '#5F5E5F'}  # v3: STYL's warm grey, no road markings on the cobbles
LIMIT = {'ring': 700, 'kerb': 120, 'end': 40}
MID = Vector((184, -45, 0))  # the floor's pivot: map x, -z
FOUNT = (196, 56)           # map x, z: the Founder's Monument, the middle of the roundabout (v4, 2026-12-25)
R_OUT = 30.0                # the round's outer edge; the kerb lies on it
# the ways from the round (docs/miasto/tools/plan.py RONDO_PAVING): width, points from the monument outwards
ARMS = [(12, [FOUNT, (274, 56)]), (8, [FOUNT, (246, 106), (262, 130)]), (10, [FOUNT, (196, 130)]), (8, [FOUNT, (160, 92), (160, 130)]),
        (12, [FOUNT, (106, 56)]), (8, [FOUNT, (132, -8)]), (10, [FOUNT, (196, -40)]), (8, [FOUNT, (223, 29)])]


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
for k_, fn in (('ring', ring), ('kerb', kerb), ('end', end)):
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

    def put(k, x, z, yaw=0.0, sx=1.0):
        for c in MODELS[k].children:
            o = bpy.data.objects.new(c.name, c.data)
            o.matrix_world = Matrix.Translation((x, -z, 0)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((sx, 1, 1, 1))
            SC.collection.objects.link(o)
            PLACED.append(o)

    for i in range(4):
        put('ring', *FOUNT, i * PI / 2)
    V2 = lambda x, z: Vector((x, -z))
    O = V2(*FOUNT)
    RK, HALF = R_OUT + 0.8, 0.95     # the middle line of the round's kerb; half an end stone
    count, mouths = [], []

    def line(a, b, side):
        """Kerbs from a to b (between the end stones), stretched a little to fill the line; the dark edge to the way."""
        d = b - a
        ln = d.length - 2 * HALF
        if ln < 1.5:
            return
        d.normalize()
        n = max(1, round(ln / 12))
        for k in range(n):
            p = a + d * (HALF + ln * (k + 0.5) / n)
            put('kerb', p.x, -p.y, math.atan2(d.y, d.x) + (0 if side > 0 else PI), ln / n / 12)
            count.append(p)

    def stone(p, d):
        put('end', p.x, -p.y, math.atan2(d.y, d.x))
    for w, pts in ARMS:
        P = [V2(*q) for q in pts]
        for s in (1, -1):
            off, L = w / 2 + 0.8, []
            D = [(q - p).normalized() for p, q in zip(P, P[1:])]
            N = [Vector((-d.y, d.x)) * s for d in D]
            L.append(O + D[0] * math.sqrt(RK * RK - off * off) + N[0] * off)      # on the round's kerb
            for k in range(1, len(P) - 1):
                L.append(P[k] + (N[k - 1] + N[k]) * (off / (1 + N[k - 1].dot(N[k]))))
            L.append(P[-1] + N[-1] * off - D[-1] * HALF)
            for k, p in enumerate(L):
                stone(p, D[min(k, len(D) - 1)])
            for p, q in zip(L, L[1:]):
                line(p, q, s)
            mouths.append(math.atan2(L[0].y - O.y, L[0].x - O.x) % (2 * PI))
    # the round's kerb between the mouths of its ways: a row of long light stones, the dark edge is the ring's own
    mouths.sort()
    gaps = [(a, b) for a, b in zip(mouths, mouths[1:] + [mouths[0] + 2 * PI])]
    mid = lambda t: any(abs((t - math.atan2(-(q[1][1][1] - FOUNT[1]), q[1][1][0] - FOUNT[0]) + PI) % (2 * PI) - PI) < 0.1 for q in ARMS)
    rng.seed(41)
    for a, b in gaps:
        if mid((a + b) / 2):
            continue                # a way's mouth stays open
        a, b = a + (HALF + G) / RK, b - (HALF + G) / RK
        n = max(1, round((b - a) * RK / 2.4))
        S = cuts(a, b, n, 0.12)
        r0, r1 = R_OUT + G, R_OUT + 1.55
        for u, v in zip(S, S[1:]):
            m, g0, g1 = 'plyty' if rng.random() > 0.2 else 'plyty_ciemne', G / r0, G / r1
            slab(m, [O + Vector(pol(*q)) for q in ((r0, u + g0), (r1, u + g1), (r1, (u + v) / 2), (r1, v - g1), (r0, v - g0), (r0, (u + v) / 2))])
    for m, (vv, ff) in GEO.items():
        me = bpy.data.meshes.new('arc_ryp_%s__Slate' % m)
        me.from_pydata(vv, [], ff)
        o = bpy.data.objects.new('arc_ryp_%s__Slate' % m, me)
        SC.collection.objects.link(o)
        PLACED.append(o)
    GEO.clear()
    print('KERBS', len(count))
    # the whole floor as one model: one mesh per colour (42 kerbs and 4 quarters apart were 141 meshes in the game)
    root = bpy.data.objects.new('city_rynek_floor_03', None)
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
    ref.name = ref.data.name = 'city_rynek_floor_03__ref'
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
    prim(st, 48, 196, 56, 22, 0.25)
    prim(dk, 32, 196, 56, 13, 2)
    prim(st, 8, 196, 56, 4, 16)
    prim(dk, 8, 196, 56, 2, 16, 16)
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
    CAMS = {'top': ((184, -200, 150), (186, -52, 0), 30), 'eye': ((122, -56, 7), (196, -56, 3), 17),
            'ring': ((150, -92, 14), (180, -66, 0), 24)}
    for s in SHOTS:
        p, t, f = CAMS[s]
        cam.location, cam.data.lens = p, f
        cam.data.clip_end = 2000
        cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        SC.render.filepath = os.path.join(OUT, '%s_%s.jpg' % (VER, s))
        bpy.ops.render.render(write_still=True)
