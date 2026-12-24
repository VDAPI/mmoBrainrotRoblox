"""Street flags of the four classes (miasto.choragwie-uliczne, R29) for Vaelthorn: city_flag_<class>_01.

A stone plinth, a wooden mast with a metal leaf point, a cloth clamped straight to the mast by three clasps (no crossbar),
a dark hem, a gold trim, a fringed swallowtail and a raised class charge on both sides.
Front = Blender -Y (GLB +Z), mast at (0, 0), ground z = 0 (the plinth goes down to -0.4), 1 unit = 1 stud.
Meshes: flag_<class>_<part>__<Roblox material>, 7 per flag, parented to an empty with the prefab's name.

python3 build.py v2                         -> vN_<class>.glb ×4, counts and checks
python3 build.py v2 render 1 2 3 [pct=50] [spp=32]  -> also vN_1..3.jpg (Cycles)
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v2'
OPT = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
SHOTS = [a for a in sys.argv[2:] if a.isdigit()]
OUT = OPT.get('out', HERE)

for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def material(name, hexc, rough, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*srgb(hexc), 1)
        b.inputs['Emission Strength'].default_value = emit
    return m


# class -> cloth, dark (hem + cartouche), trim (paler on the gold cloth)
CLASSES = {
    'warrior': ('#9A3A2C', '#451915', '#C9A050'),
    'hunter': ('#3E7A45', '#1B3A22', '#C9A050'),
    'mage': ('#35609E', '#182B4C', '#C9A050'),
    'cleric': ('#B8963E', '#4E3A17', '#EBD79C'),
}
PARTS = {   # part -> (Roblox material, colour, roughness, metallic)
    'cokol': ('Slate', '#8E8C88', 0.92, 0.0),
    'maszt': ('Wood', '#4A3526', 0.85, 0.0),
    'metal': ('Metal', '#B08D55', 0.45, 0.6),
    'plachta': ('Fabric', None, 0.95, 0.0),
    'rabek': ('Fabric', None, 0.95, 0.0),
    'zloto': ('Fabric', None, 0.8, 0.0),
    'godlo': ('SmoothPlastic', '#EFE4C8', 0.75, 0.0),
}

# ------------------------------------------------------------------------------------------------- cloth surface
X0, W, ZT, ZB, NOTCH = 0.12, 3.2, 15.4, 5.9, 1.55       # hoist edge, width, top, tail tips, notch height
HT = 0.06                                               # half thickness
XS = [0.0, 0.55, 1.1, 1.62, 2.15, 2.7, 3.2]             # six folds
H_TOP = [0.0, 0.2, 0.05, -0.23, -0.1, 0.24, 0.14]
H_LOW = [0.0, 0.32, 0.36, -0.16, -0.52, -0.05, 0.56]
ZROW = 9.2                                              # above: straight folds (the charge lies on planes); below: flare


def lerp_tab(tab, u):
    u = max(0.0, min(W, u))
    for i in range(6):
        if u <= XS[i + 1] + 1e-9:
            t = (u - XS[i]) / (XS[i + 1] - XS[i])
            return tab[i] + t * (tab[i + 1] - tab[i])
    return tab[-1]


def height(u, z):
    a = lerp_tab(H_TOP, u)
    if z >= ZROW:
        return a
    t = (ZROW - z) / (ZROW - ZB)
    return a + t * (lerp_tab(H_LOW, u) - a)


def cloth_normal(u, z, side):
    """Smooth normal of the wavy sheet; side -1 = front (-Y), +1 = back."""
    e = 0.27
    du = (height(min(W, u + e), z) - height(max(0, u - e), z)) / (min(W, u + e) - max(0, u - e))
    dz = (height(u, z + 0.4) - height(u, z - 0.4)) / 0.8
    n = Vector((-du, 1.0, -dz)).normalized()
    return n * side


# ------------------------------------------------------------------------------------------------- geometry store
class Geo:
    def __init__(self):
        self.v, self.ix, self.f, self.n = [], {}, [], []

    def vert(self, p):
        k = tuple(round(c, 4) for c in p)
        if k not in self.ix:
            self.ix[k] = len(self.v)
            self.v.append(k)
        return self.ix[k]

    def face(self, pts, normals=None, out=None):
        """out: the wanted outside direction (fixes the winding)."""
        pts = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i in range(len(pts)):
            n += pts[i - 1].cross(pts[i])
        if n.length < 1e-7:
            return
        if out is not None and n.dot(Vector(out)) < 0:
            pts.reverse()
            normals = normals[::-1] if normals else None
            n = -n
        ids = [self.vert(p) for p in pts]
        if len(set(ids)) < 3:
            return
        self.f.append(ids)
        self.n.append(normals or [n.normalized()] * len(ids))


def flat(poly):
    """2D polygon (u, z) cut along the folds, triangulated: (tris, boundary edges)."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((p[0], 0, p[1])) for p in poly])
    for co, no in [((x, 0, 0), (1, 0, 0)) for x in XS[1:-1]] + [((0, 0, ZROW), (0, 0, 1))]:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-4, plane_co=co, plane_no=no)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], ngon_method='BEAUTY')
    bound = []
    for e in bm.edges:
        if len(e.link_faces) == 1:
            a, b = e.verts
            c = e.link_faces[0].calc_center_median()
            bound.append(((a.co.x, a.co.z), (b.co.x, b.co.z), (c.x, c.z)))
    tris = [[(v.co.x, v.co.z) for v in f.verts] for f in bm.faces]
    bm.free()
    return tris, bound


def sheet(g, poly, off, skirt=None):
    """A polygon lying on both faces of the cloth, `off` above its middle surface; skirt = the walls' lower offset."""
    tris, bound = flat(poly)
    for s in (-1, 1):
        def P(p, o):
            return (X0 + p[0], height(*p) + s * o, p[1])
        for t in tris:
            g.face([P(p, off) for p in t], [cloth_normal(p[0], p[1], s) for p in t], out=(0, s, 0))
        if skirt is not None:
            for a, b, c in bound:
                d = Vector((b[1] - a[1], 0, a[0] - b[0]))
                if d.dot(Vector((a[0] - c[0], 0, a[1] - c[1]))) < 0:
                    d = -d
                g.face([P(a, off), P(b, off), P(b, skirt), P(a, skirt)], out=d)


def inset(P, d):
    """Inward offset of a counter-clockwise polygon."""
    out = []
    for i in range(len(P)):
        a, b, c = (Vector(P[i - 1]), Vector(P[i]), Vector(P[(i + 1) % len(P)]))
        n1 = Vector((-(b - a).y, (b - a).x)).normalized()
        n2 = Vector((-(c - b).y, (c - b).x)).normalized()
        m = n1 + n2
        out.append(tuple(b + m * (d / (0.5 * m.length_squared))))
    return out


def cloth(G):
    o = [(0, ZB + 0.25), (W / 2, ZB + NOTCH), (W, ZB), (W, ZT - 0.22), (0, ZT)]
    a = inset(o, 0.2)
    b = inset(o, 0.35)
    n = len(o)
    for i in range(n):
        j = (i + 1) % n
        for key, p, q in (('rabek', o, a), ('zloto', a, b)):
            sheet(G[key], [p[i], p[j], q[j], q[i]], HT)
    c1, c0 = b[1], ((b[3][0] - b[1][0]) / (b[3][0] - b[4][0]), 0)
    zt = b[3][1] + (b[4][1] - b[3][1]) * c0[0]
    top = (c1[0], zt)
    sheet(G['plachta'], [b[0], c1, top, b[4]], HT)
    sheet(G['plachta'], [c1, b[2], b[3], top], HT)
    # the sheet's rim
    for i in range(n):
        p, q = Vector(o[i]), Vector(o[(i + 1) % n])
        ts = {0.0, 1.0}
        for x in XS[1:-1]:
            if abs(q.x - p.x) > 1e-6 and 0 < (x - p.x) / (q.x - p.x) < 1:
                ts.add((x - p.x) / (q.x - p.x))
        if abs(q.y - p.y) > 1e-6 and 0 < (ZROW - p.y) / (q.y - p.y) < 1:
            ts.add((ZROW - p.y) / (q.y - p.y))
        ts = sorted(ts)
        d = (q.y - p.y, 0, p.x - q.x)
        for t0, t1 in zip(ts, ts[1:]):
            r, s = p.lerp(q, t0), p.lerp(q, t1)
            f = [(X0 + k.x, height(k.x, k.y) + sg * HT, k.y) for k, sg in ((r, -1), (s, -1), (s, 1), (r, 1))]
            G['rabek'].face(f, out=d)
    # fringe: flat tassels under the tails, wider at the bottom, hanging straight down
    for p, q in ((Vector(o[0]), Vector(o[1])), (Vector(o[1]), Vector(o[2]))):
        sl = (q.y - p.y) / (q.x - p.x)
        for k in range(5):
            c = p.lerp(q, (k + 0.5) / 5)
            y = height(c.x, c.y)
            zb = c.y - 0.5
            f = [(c.x + dx, z) for dx, z in ((-0.1, c.y - sl * 0.1 + 0.04), (0.1, c.y + sl * 0.1 + 0.04),
                                             (0.14, zb), (-0.14, zb))]
            for sd in (-1, 1):
                G['zloto'].face([(X0 + x, y + sd * 0.004, z) for x, z in f], out=(0, sd, 0))


# ------------------------------------------------------------------------------------------------- charges
CX, CZ = 1.6, 11.75
RAISE = HT + 0.06


def at(P, sx=1.0, sz=1.0):
    return [(CX + x * sx, CZ + z * sz) for x, z in P]


def cartouche(G):
    w, h = 1.24, 2.35
    sheet(G['rabek'], at([(-w, -h + 1.15), (0, -h), (w, -h + 1.15), (w, h - 0.62), (w - 0.62, h), (-w + 0.62, h), (-w, h - 0.62)]),
          HT + 0.02)


def mirror(P):
    return P + [(-x, z) for x, z in P[::-1]]


def warrior(G):
    R = [(0.15, -1.9), (0.15, -0.2), (0.42, -0.06), (0.8, -0.8), (1.09, -0.3), (1.17, 0.4), (1.09, 1.1),
         (0.8, 1.6), (0.42, 0.86), (0.15, 1.0), (0.15, 1.5)]
    sheet(G['godlo'], at(mirror(R)), RAISE, HT - 0.01)
    for s in (-1, 1):     # the slots between haft and blades
        sheet(G['rabek'], at([(s * 0.2, -0.17), (s * 0.29, -0.12), (s * 0.29, 0.92), (s * 0.2, 0.97)][::s]), RAISE + 0.025)
    for z in (-1.05, -1.45):
        sheet(G['rabek'], at([(-0.15, z - 0.1), (0.15, z), (0.15, z + 0.13), (-0.15, z + 0.03)]), RAISE + 0.025)


def hunter(G):
    P = [(-0.4, 1.58), (0.2, 1.6), (0.68, 1.16), (1.0, 1.02), (1.18, 0.66), (1.14, 0.02), (0.88, 0.42),
         (0.5, 0.3), (0.36, -0.4), (0.62, -1.15), (0.2, -0.95), (-0.02, -1.75), (-0.36, -1.0),
         (-0.8, -1.5), (-0.78, -0.6), (-1.2, -0.55), (-0.92, 0.2), (-1.2, 0.62), (-0.84, 0.95)]
    sheet(G['godlo'], at(P[::-1]), RAISE, HT - 0.01)
    sheet(G['rabek'], at([(0.02, 0.78), (0.36, 0.72), (0.5, 0.98), (-0.1, 1.14)]), RAISE + 0.025)       # eye, a brow over it
    sheet(G['rabek'], at([(0.58, 0.34), (0.67, 0.37), (0.74, 1.05), (0.65, 1.1)]), RAISE + 0.025)        # beak's root


def mage(G):
    P = []
    for i in range(16):
        a = math.pi * (i + 1) / 8
        r = 1.29 if i % 2 == 0 else 0.76
        P.append((r * math.cos(a), 1.32 * r * math.sin(a)))
    sheet(G['godlo'], at(P), RAISE, HT - 0.01)
    sheet(G['rabek'], at([(-0.64, 0), (-0.28, -0.42), (0.28, -0.42), (0.64, 0), (0.28, 0.42), (-0.28, 0.42)]), RAISE + 0.02)
    sheet(G['godlo'], at([(0.23, 0), (0.12, 0.26), (-0.12, 0.26), (-0.23, 0), (-0.12, -0.26), (0.12, -0.26)]), RAISE + 0.04)


def cleric(G):
    z0 = -0.8
    P = []
    for i in range(13):     # six rays, an even number: no upright one; the end ones lie low over the horizon
        a = math.pi * i / 12
        r = 0.86 if i % 2 == 0 else (1.4, 1.55, 1.75)[min(i // 2, 5 - i // 2)]
        P.append((r * math.cos(a), z0 + r * math.sin(a) * (1.1 if i % 2 == 0 else 1.0)))
    sheet(G['godlo'], at(P), RAISE, HT - 0.01)
    arc = [[(r * math.cos(math.pi * i / 6), z0 + 0.06 + r * math.sin(math.pi * i / 6) * 1.1) for i in range(7)]
           for r in (0.86, 0.72)]
    sheet(G['rabek'], at(arc[0] + arc[1][::-1]), RAISE + 0.025)     # the disc's edge
    z = z0 - 0.3
    sheet(G['godlo'], at([(-0.86, z - 0.15), (0.86, z - 0.15), (1.16, z + 0.13), (-1.16, z + 0.13)]),
          HT + 0.045)     # the horizon, sewn flat


CHARGE = dict(warrior=warrior, hunter=hunter, mage=mage, cleric=cleric)


# ------------------------------------------------------------------------------------------------- stand
def loft(g, rings, cap0=False, cap1=True):
    for A, B in zip(rings, rings[1:]):
        c = sum((Vector(p) for p in A + B), Vector()) / (len(A) * 2)
        for i in range(len(A)):
            f = [A[i - 1], A[i], B[i], B[i - 1]]
            m = sum((Vector(p) for p in f), Vector()) / 4
            n = (Vector(A[i]) - Vector(A[i - 1])).cross(Vector(B[i]) - Vector(A[i]))
            if n.length < 1e-6:
                n = (Vector(B[i]) - Vector(B[i - 1])).cross(Vector(B[i - 1]) - Vector(A[i - 1]))
            o = n if n.dot(m - c) > 0 else -n
            if len({tuple(p) for p in f}) == 3:
                f = list(dict.fromkeys(tuple(p) for p in f))
            g.face(f, out=o)
    if cap0:
        g.face(rings[0], out=(0, 0, -1))
    if cap1:
        g.face(rings[-1], out=(0, 0, 1))


def circ(r, z, n, a0=0.0, x=0.0, y=0.0):
    return [(x + r * math.cos(a0 + 2 * math.pi * i / n), y + r * math.sin(a0 + 2 * math.pi * i / n), z) for i in range(n)]


def stand(G, rng):
    q = math.sqrt(2)
    prof = [(1.0, -0.4), (1.0, 0.3), (0.84, 0.44), (0.78, 0.92), (0.94, 1.06), (0.84, 1.3)]
    rings = []
    for r, z in prof:
        j = 0.0 if z < 0 or z > 1.25 else 0.025
        rings.append([(x + rng.uniform(-j, 0) * (1 if x > 0 else -1), y + rng.uniform(-j, 0) * (1 if y > 0 else -1),
                       zz + rng.uniform(-j, j)) for x, y, zz in circ(r * q, z, 4, math.pi / 4)])
    loft(G['cokol'], rings)
    loft(G['maszt'], [circ(0.27, 1.25, 7), circ(0.2, 16.0, 7)], cap1=False)
    m = G['metal']
    loft(m, [circ(0.42, 1.28, 6), circ(0.3, 1.66, 6)], cap1=False)
    # the leaf point: a collar and a flat blade, tip up
    loft(m, [circ(0.2, 15.85, 5), circ(0.32, 16.02, 5), circ(0.13, 16.3, 5)], cap0=True)
    zs = [(0.13, 0.1, 16.25), (0.4, 0.13, 16.75), (0.0, 0.0, 17.75)]
    A = [[(x, 0, z), (0, -y, z), (-x, 0, z), (0, y, z)] for x, y, z in zs[:2]]
    loft(m, A, cap1=False)
    for i in range(4):
        p, r = A[1][i - 1], A[1][i]
        m.face([p, r, (0, 0, 17.75)], out=(p[0] + r[0], p[1] + r[1], 0.1))
    # clasps: round the mast and over the hoist edge of the cloth
    for z in (14.75, 11.7, 8.65):
        def ring(zz):
            y = height(0.62, zz)
            return [(-0.42, 0.0, zz), (0.0, -0.36, zz), (0.72, y - 0.13, zz), (0.72, y + 0.13, zz), (0.0, 0.36, zz)]
        loft(m, [ring(z - 0.18), ring(z + 0.18)], cap0=True)


# ------------------------------------------------------------------------------------------------- build
def build(cls, ox=0.0):
    G = {k: Geo() for k in PARTS}
    stand(G, random.Random(11 + list(CLASSES).index(cls)))
    cloth(G)
    cartouche(G)
    CHARGE[cls](G)
    e = bpy.data.objects.new('city_flag_%s_01' % cls, None)
    bpy.context.scene.collection.objects.link(e)
    objs, tris = [], 0
    for part, g in G.items():
        rbx, hexc, rough, metal = PARTS[part]
        hexc = hexc or CLASSES[cls][('plachta', 'rabek', 'zloto').index(part)]
        name = 'flag_%s_%s__%s' % (cls, part, rbx)
        me = bpy.data.meshes.new(name)
        me.from_pydata(g.v, [], g.f)
        me.materials.append(material('%s_%s' % (cls, part), hexc, rough, metal))
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        ln = [tuple(n) for f in g.n for n in f]
        assert len(ln) == len(me.loops)
        me.normals_split_custom_set(ln)
        o = bpy.data.objects.new(name, me)
        o.parent = e
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
    v = [Vector(p) for g in G.values() for p in g.v]
    lo = [min(p[i] for p in v) for i in range(3)]
    hi = [max(p[i] for p in v) for i in range(3)]
    print('MODEL %s: %d tris, %d meshes, min %s max %s' % (
        e.name, tris, len(objs), [round(c, 2) for c in lo], [round(c, 2) for c in hi]))
    print('   ', {k: sum(len(f) - 2 for f in g.f) for k, g in G.items()})
    if tris > 700 or len(objs) > 7:
        print('OVER BUDGET')
    for o in bpy.data.objects:
        o.select_set(o is e or o in objs)
    fn = os.path.join(OUT, '%s_%s.glb' % (VER, cls))
    bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_yup=True,
                              export_materials='EXPORT', export_lights=False)
    e.location.x = ox
    return e


for i, c in enumerate(CLASSES):
    build(c, -11.5 + 7.0 * i)
bpy.context.view_layer.update()
# check: from front and back the first face hit on the cloth and the charge looks at the viewer
dg = bpy.context.evaluated_depsgraph_get()
bad = hit = 0
for sgn in (-1, 1):
    for i in range(4):
        for a in range(1, 32):
            for b in range(60):
                org = Vector((-11.5 + 7 * i + X0 + a * 0.1, sgn * 20, 6 + b * 0.16))
                ok, _, n, _, o, _ = bpy.context.scene.ray_cast(dg, org, Vector((0, -sgn, 0)))
                hit += ok
                bad += bool(ok and n.y * sgn <= 0)
for i in range(4):      # the stand from above and around
    for k in range(400):
        a = k * 2.399
        org = Vector((-11.5 + 7 * i + 4 * math.cos(a), 4 * math.sin(a), 0.05 + k * 0.03))
        d = Vector((-math.cos(a), -math.sin(a), -0.1))
        ok, _, n, _, o, _ = bpy.context.scene.ray_cast(dg, org, d)
        hit += ok
        bad += bool(ok and n.dot(d) >= 0 and 'zloto' not in o.name)     # (tassels seen edge-on)
print('NORMALS: %d hits, %d turned away' % (hit, bad))

# ------------------------------------------------------------------------------------------------- render
if SHOTS:
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = int(OPT.get('spp', 32))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode, sc.render.threads = 'FIXED', 3
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(OPT.get('pct', 100))
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 88
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.45
    rr = random.Random(4)

    def add(verts, faces, m, name='r'):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        return o

    def boxes(lst, m):
        V, F = [], []
        for (x, y, z), (sx, sy, sz) in lst:
            k = len(V)
            V += [(x + a * sx / 2, y + b * sy / 2, z + c * sz / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
            F += [[k + i for i in f] for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4),
                                               (1, 5, 7, 3))]
        return add(V, F, m)

    def tone(a):
        return [material('st%d' % i, c, 0.95) for i, c in enumerate(a)]
    paving = tone(('#7E7B76', '#72706B', '#878480'))
    P = [[], [], []]
    y = -60.0
    while y < 16:
        x = -40 + rr.uniform(0, 2)
        while x < 40:
            w = rr.uniform(1.6, 3.0)
            P[rr.randrange(3)].append(((x + w / 2, y + 0.9, -0.1 + rr.uniform(-0.03, 0.03)), (w - 0.12, 1.7, 0.2)))
            x += w
        y += 1.8
    for l, m in zip(P, paving):
        boxes(l, m)
    boxes([((0, -20, -0.3), (300, 160, 0.3))], material('joint', '#3F3D3A', 1))
    wall = tone(('#7E7C79', '#74726F', '#878581'))
    P = [[], [], []]
    for r in range(8):
        x = -46 - (r % 2) * 1.6
        while x < 46:
            w = rr.uniform(2.6, 4.2)
            P[rr.randrange(3)].append(((x + w / 2, 18 + rr.uniform(-0.1, 0.1), r * 1.6 + 0.8), (w - 0.1, 2, 1.52)))
            x += w
    for k in range(20):
        P[k % 3].append(((-45 + k * 4.7, 18, 13.7), (2.4, 2, 1.9)))
    for l, m in zip(P, wall):
        boxes(l, m)
    boxes([((0, 18.3, 6.2), (92, 1.8, 12.4))], material('wj', '#4A4845', 1))
    glow = material('glow', '#FFB35C', 0.5, 0, 6)
    iron = material('iron', '#1E1E22', 0.6)
    for x in (-21, -4.5, 9.5, 24):
        boxes([((x, 16.6, 7.2), (0.7, 0.7, 1.1))], glow)
        boxes([((x, 16.6, 7.9), (1.0, 1.0, 0.25)), ((x, 16.6, 6.5), (0.9, 0.9, 0.2))], iron)
    rock, snow = material('rock', '#4B5670', 1), material('snow', '#C9D3E2', 1)
    for k in range(13):
        x, yy, h = -620 + k * 105 + rr.uniform(-30, 30), rr.uniform(560, 700), rr.uniform(150, 300)
        for m, r, z0 in ((rock, h * 0.85, -20), (snow, h * 0.36, h * 0.58)):
            n = 7
            ring = [(x + r * rr.uniform(0.8, 1.1) * math.cos(6.283 * i / n), yy + r * math.sin(6.283 * i / n), z0)
                    for i in range(n)]
            add(ring + [(x + h * 0.1, yy, h + (2 if m is snow else 0))], [(i, (i + 1) % n, n) for i in range(n)], m)
    coat, skin = material('coat', '#2A3346', 0.9), material('skin', '#B99A80', 0.9)
    for x, yy in ((-5.2, -1.5), (12.8, -3)):
        boxes([((x, yy, 1), (1.4, 0.8, 2)), ((x, yy, 3), (1.7, 0.95, 2)), ((x - 1.1, yy, 3), (0.5, 0.6, 1.9)),
               ((x + 1.1, yy, 3), (0.5, 0.6, 1.9))], coat)
        boxes([((x, yy, 4.6), (1, 1, 1.1))], skin)

    def light(kind, e, col, loc=(0, 0, 50), rot=(0, 0, 0), size=0.6):
        l = bpy.data.lights.new('l', kind)
        l.energy, l.color = e, col
        if kind != 'SUN':
            l.shadow_soft_size = size
        o = bpy.data.objects.new('l', l)
        o.location, o.rotation_euler = loc, [math.radians(a) for a in rot]
        sc.collection.objects.link(o)
    light('SUN', 1.6, (1.0, 0.76, 0.56), rot=(58, 0, -48))
    light('SUN', 0.7, (0.55, 0.65, 0.95), rot=(50, 0, 60))
    light('SUN', 0.9, (0.75, 0.72, 0.85), rot=(55, 0, 160))
    for x in (-21, -4.5, 9.5, 24):
        light('POINT', 260, (1.0, 0.68, 0.38), (x, 15.4, 7.2))
    w = bpy.data.worlds.new('sky')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    tc, sp, rp = (nt.nodes.new('ShaderNode' + t) for t in ('TexCoord', 'SeparateXYZ', 'ValToRGB'))
    nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    nt.links.new(sp.outputs['Z'], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes['Background'].inputs[0])
    rp.color_ramp.elements[0].color = (*srgb('#7A7C94'), 1)
    rp.color_ramp.elements[1].position = 0.5
    rp.color_ramp.elements[1].color = (*srgb('#1C2542'), 1)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 3000
    sc.collection.objects.link(cam)
    sc.camera = cam
    for s, (loc, tgt, lens) in {
        '1': ((-5, -23, 5.6), (0.6, 0, 8.2), 26),           # the player's eyes
        '2': ((0.6, -21.5, 11.2), (0.6, 0, 11.4), 27),      # the charges
        '3': ((6, 50, 14), (0.6, 0, 8.6), 48),              # 50 studs, the back side
        '4': ((-8, -7, 3), (-10.6, 0, 5.5), 24),            # self-check: the stand, the tails
        '5': ((11.5, -9, 9), (6.5, 0, 11), 26),            # self-check: the clasps, the point
    }.items():
        if s in SHOTS:
            if s == '3':        # the wall would hide them
                for o in bpy.data.objects:
                    if o.type == 'MESH' and o.parent is None and o.data.vertices and 14 < o.data.vertices[0].co.y < 20 \
                            and o.name.startswith('r'):
                        o.hide_render = True
            cam.location = loc
            cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            cam.data.lens = lens
            sc.render.filepath = os.path.join(OUT if s in '123' else '/tmp', '%s_%s.jpg' % (VER, s))
            bpy.ops.render.render(write_still=True)
            print('RENDER', sc.render.filepath)
