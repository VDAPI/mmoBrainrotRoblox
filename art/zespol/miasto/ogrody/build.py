"""Ogrody (miasto.ogrody, R11): courtyard greenery that covers the bare dirt under the town walls.

Six separate models, each its own GLB with its own pivot (centre of the base at ground level, front = Blender -Y),
each <= 2000 triangles and each standing on a flat sod / mulch slab 0.2 thick that hides the bare terrain:
    zywoplot  straight hedge, tiling module 8 studs long, 3 tall (ends planar, noise periodic in x -> seamless rows)
    klomb     flower bed in a stone curb, 6 x 6
    pergola   pergola with a climbing plant and a bench, 8 x 6, 7 tall, a small Neon lantern (no PointLight)
    drzewko   fruit tree ~10 tall, crown of several blobs, fruit
    grzadki   vegetable / herb beds with an enclosure, 10 x 8
    kompost   compost bin / leaf basket

v1 "ogrod przydomowy": wattle (woven willow) fences, timber pergola with a vine and grapes, apple tree with a prop and
    a basket, round flower bed in field stones, slatted compost bin.
v3 "ogrod przydomowy II": v1 materials (dark timber, wattle, no symbols) with the strongest v2 shapes (pergola with
    climbing roses and a Neon lantern, fruit tree with big readable fruit) and the R11 critic fixes: box hedge with
    chamfered top edges and 4-6 clumps, sod / mulch 0.5 beyond every footprint, 1.2-high wattle round the beds,
    flower bed with a low stone planter (no sundial, no white posts), beige-grey stone with a dirty lower course.
v4 "ogrod przydomowy III": v3 with the critic fixes: rough leafy hedge (no balls), duller greens, small apples, real
    wattle round the beds, low dark compost heap, tall flowers in the planter, green sod under hedge / beds / compost.
v2 "ogrod ziolowy w murkach": dry-stone walls instead of fences, hedge on a stone footing, square raised bed with
    lavender and a sundial, pergola on stone piers with climbing roses, pear tree in a stone seat ring, herb beds with
    a herb spiral, three-sided stone compost bay + a wicker leaf basket.

No crosses: nothing vertical ever rises above a horizontal member it meets (posts end under beams, bench uprights end
flush under the top rail, fence stakes are wattle stakes with no cross rails), no religious signs.

1 Blender unit = 1 stud, Z up. GLB exported Y up. Meshes `ogr_<model>_<material>__<RobloxMaterial>`.

    python3 art/zespol/miasto/ogrody/build.py --variant 1|2|3|4|5 [--render 1,2,cells] [--samples 24] [--no-glb]
"""
import bpy, bmesh, sys, os, math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix, Euler, noise

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    if name in argv:
        return argv[argv.index(name) + 1]
    return default


VAR = arg('--variant', '1')
RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '24'))
VERSION = 'v' + VAR
BEAMS_OK = '--beams-ok' in argv     # beams right side out (R26)
OUT = arg('--out', HERE)
EXPORT = '--no-glb' not in argv
LIMIT = 2000
SOD = 0.2            # sod / mulch slab thickness: everything stands on z = SOD
rng = random.Random(1100 + int(VAR))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ------------------------------------------------------------------------------------------------ materials
MATS, RBX = {}, {}


def mat(name, rbx, hexc, rough=0.85, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        p.inputs['Emission Strength'].default_value = strength
    m.diffuse_color = (*srgb(hexc), 1)
    MATS[name], RBX[name] = m, rbx


# STYL C palette (docs/wyglad/STYL.md); only flowers, fruit and the lantern are saturated
mat('belki', 'Wood', '#3B2A1F', 0.82)
mat('drewno', 'Wood', '#5C4433', 0.85)
mat('drewno_stare', 'Wood', '#6B5B4B', 0.9)        # weathered grey-brown (stakes, slats)
mat('deski', 'WoodPlanks', '#5C4433', 0.88)
mat('deski_ciemne', 'WoodPlanks', '#46352A', 0.9)
mat('kora', 'Wood', '#4B3A35', 0.95)
mat('brud', 'Wood', '#2E251D', 0.97)               # dirt band on wood touching the ground
mat('wiklina', 'Fabric', '#7A6448', 0.95)          # woven willow (wattle, baskets)
mat('wiklina_ciemna', 'Fabric', '#5E4C38', 0.95)
mat('kamien', 'Slate', '#8E8C88', 0.88)
mat('kamien_ciemny', 'Slate', '#5E5C59', 0.9)
mat('kamien_jasny', 'Slate', '#A7A49D', 0.86)
mat('mech', 'Grass', '#4A5E34', 0.95)
mat('zwir', 'Pebble', '#86817A', 0.95)
mat('ziemia', 'Ground', '#5F5242', 0.98)
mat('grzadka', 'Mud', '#43372B', 0.98)
mat('sciolka', 'Ground', '#4A3F33', 0.98)
mat('darn', 'Grass', '#4F6E3E', 0.96)
mat('darn_ciemna', 'Grass', '#3E5A31', 0.97)
mat('trawa', 'Grass', '#557A45', 0.95)
mat('lisc', 'Grass', '#3F6136', 0.92)
mat('lisc_jasny', 'Grass', '#557A45', 0.92)
mat('lisc_ciemny', 'Grass', '#2E4A2C', 0.92)
mat('szalwia', 'Grass', '#7E8C70', 0.92)           # silver-green herbs (sage, lavender leaves)
mat('liscie_br', 'Grass', '#6E5434', 0.97)         # fallen leaves
mat('liscie_rd', 'Grass', '#84502F', 0.97)
mat('kwiaty_cz', 'SmoothPlastic', '#B5524A', 0.85)
mat('kwiaty_zl', 'SmoothPlastic', '#D9B44A', 0.85)
mat('kwiaty_bi', 'SmoothPlastic', '#D8D2C4', 0.85)
mat('kwiaty_fi', 'SmoothPlastic', '#7A6A9A', 0.85)
mat('roze', 'SmoothPlastic', '#9E3F3C', 0.85)
mat('jablka', 'SmoothPlastic', '#A8443A', 0.6)
mat('gruszki', 'SmoothPlastic', '#B5A24E', 0.6)
mat('winogrona', 'SmoothPlastic', '#4A3A5A', 0.55)
mat('marchew', 'SmoothPlastic', '#B0703A', 0.85)
mat('kapusta', 'Grass', '#6E8A5A', 0.9)
mat('slomka', 'Fabric', '#8C7848', 0.98)
mat('zelazo', 'Metal', '#2C2D33', 0.5, 0.75)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('miedz', 'Metal', '#8A5A3C', 0.4, 0.9)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 4.0)
# v3: foliage 15 % lighter than v1, two-tone smooth crown, saturated fruit, beige-grey stone in three tones + a dirty
# (not black) lower course
mat('liscv3', 'Grass', '#487040', 0.92)
mat('liscv3_jasny', 'Grass', '#628C4F', 0.92)
mat('liscv3_ciemny', 'Grass', '#355533', 0.93)
mat('korona', 'Grass', '#4E7A3E', 0.9)
mat('korona_jasna', 'Grass', '#6E9A52', 0.9)
mat('owoce_cz', 'SmoothPlastic', '#C8352A', 0.5)
mat('owoce_po', 'SmoothPlastic', '#E2782A', 0.5)
mat('kamien_b1', 'Slate', '#A59C8C', 0.88)
mat('kamien_b2', 'Slate', '#918A7E', 0.88)
mat('kamien_b3', 'Slate', '#B8AF9C', 0.86)
mat('kamien_brud', 'Slate', '#6F685D', 0.92)
SMOOTH = {'korona', 'korona_jasna', 'owoce_cz', 'owoce_po'}

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}            # (model, material) -> [verts, faces]
CTX = [Matrix()]
GRP = ['misc']


@contextmanager
def frame(M):
    CTX.append(CTX[-1] @ M)
    try:
        yield
    finally:
        CTX.pop()


SODF = [False]       # True while a sod / mulch slab is being emitted
FOOT = {}           # model -> [xmin, xmax, ymin, ymax] of non-slab geometry near the ground (z < 0.6)
SODB = {}           # model -> [xmin, xmax, ymin, ymax] of the slabs


REMAP = {}          # v5: material substitutions while reusing an older model function (None drops the geometry)


def put(m, verts, faces):
    m = REMAP.get(m, m)
    if m is None:
        return
    g = GEO.setdefault((GRP[0], m), [[], []])
    off = len(g[0])
    M = CTX[-1]
    vs = [M @ Vector(v) for v in verts]
    g[0].extend(vs)
    used = {i for f in faces for i in f}
    tgt = SODB if SODF[0] else FOOT
    for i in used:
        v = vs[i]
        if SODF[0] or (v.z < 0.6 and m not in ('trawa', 'trawa5', 'liscie_br', 'liscie_rd', 'mech')):
            b = tgt.setdefault(GRP[0], [1e9, -1e9, 1e9, -1e9])
            b[0], b[1], b[2], b[3] = min(b[0], v.x), max(b[1], v.x), min(b[2], v.y), max(b[3], v.y)
    g[1].extend([i + off for i in f] for f in faces)


def put_bm(m, bm, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    put(m, [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()


def xform(loc=(0, 0, 0), rot=(0, 0, 0), scale=None):
    M = Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()
    if scale is not None:
        M = M @ Matrix.Diagonal((*scale, 1))
    return M


def box(m, loc, size, rot=(0, 0, 0), bottom=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm, recalc=bottom)


def bx(m, x0, x1, y0, y1, z0, z1, top=True, bottom=False):
    """Axis-aligned box by extents (no bottom face by default)."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    if top:
        f.append([4, 5, 6, 7])
    if bottom:
        f.append([3, 2, 1, 0])
    put(m, v, f)


def beam(m, p0, p1, w, d=None, up=(0, 0, 1), ends=True):
    """Box from p0 to p1; w across, d along `up`."""
    p0, p1 = Vector(p0), Vector(p1)
    v = p1 - p0
    L = v.length
    if L < 1e-4:
        return
    t = v.normalized()
    u = Vector(up)
    if abs(t.dot(u)) > 0.95:
        u = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
    s = t.cross(u).normalized()
    n = s.cross(t).normalized()
    if BEAMS_OK:       # the frame above is left-handed: these beams came out inside out (black in the game)
        s = -s
    R = Matrix((s, n, t)).transposed().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if not ends:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.9], context='FACES_ONLY')
    bmesh.ops.scale(bm, vec=Vector((w, d if d else w, L)), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ R, verts=bm.verts)
    put_bm(m, bm, recalc=False)


def post(m, p0, p1, w, d=None, dirt=True):
    """Upright timber with a darker dirt band where it enters the ground (GUST: wear at the foot)."""
    beam(m, p0, p1, w, d)
    if dirt:
        p0, p1 = Vector(p0), Vector(p1)
        e = p0 + (p1 - p0).normalized() * 0.35
        beam('brud', p0, e, w + 0.04, (d if d else w) + 0.04, ends=False)


def cyl(m, loc, r1, depth, segs=8, r2=None, rot=(0, 0, 0), caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r1,
                          radius2=r1 if r2 is None else max(r2, 0.0), depth=depth)
    if r2 is not None and r2 <= 1e-4:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def tube(m, p0, p1, r, segs=5, caps=True, r2=None):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    if d.length < 1e-4:
        return
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=d.length)
    R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ R, verts=bm.verts)
    put_bm(m, bm)


def sphere(m, loc, r, sub=1, scale=(1, 1, 1), rot=(0, 0, 0), lumpy=0.0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if lumpy:
        sd = rng.uniform(0, 100)
        for v in bm.verts:
            v.co *= 1.0 + lumpy * noise.noise(v.co * (1.6 / r) + Vector((sd, 0, 0)))
    bmesh.ops.transform(bm, matrix=xform(loc, rot, scale), verts=bm.verts)
    put_bm(m, bm)


def lathe(m, loc, prof, segs=8, cap0=True, cap1=True, a0=0.0, rot=None, closed=False):
    """prof: [(r, z)] bottom to top, revolved around local z at loc."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(a0 + 2 * math.pi * i / segs), r * math.sin(a0 + 2 * math.pi * i / segs),
                                    z)) for i in range(segs)])
    pairs = list(zip(rings, rings[1:]))
    if closed:
        pairs.append((rings[-1], rings[0]))
    for A, B in pairs:
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((A[i], A[j], B[j], B[i]))
    if not closed:
        if cap0 and prof[0][0] > 1e-4:
            bm.faces.new(rings[0][::-1])
        if cap1 and prof[-1][0] > 1e-4:
            bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.transform(bm, matrix=xform(loc, rot or (0, 0, 0)), verts=bm.verts)
    put_bm(m, bm, recalc=not closed)


def prism(m, pts2d, depth, loc, rot=(0, 0, 0), open_bottom=False):
    """2D polygon (x, z) extruded along y by depth, centred, then placed."""
    bm = bmesh.new()
    fr = [bm.verts.new((x, -depth / 2, z)) for x, z in pts2d]
    bk = [bm.verts.new((x, depth / 2, z)) for x, z in pts2d]
    bm.faces.new(fr)
    bm.faces.new(bk[::-1])
    n = len(pts2d)
    for i in range(n):
        if open_bottom and i == 0:
            continue
        j = (i + 1) % n
        bm.faces.new((fr[i], fr[j], bk[j], bk[i]))
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def bud(m, loc, r, sq=1.0):
    """Cheap blossom / berry: octahedron (8 triangles)."""
    x, y, z = loc
    a = rng.uniform(0, 1.5)
    c, s_ = math.cos(a) * r, math.sin(a) * r
    v = [(x + c, y + s_, z), (x - s_, y + c, z), (x - c, y - s_, z), (x + s_, y - c, z), (x, y, z + r * sq),
         (x, y, z - r * sq)]
    put(m, v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]])


def jit(s=0.12):
    return rng.uniform(-s, s)


def stone(m, loc, size, rot_z=None, lumpy=0.12, sub=0):
    """Field stone: squashed lumpy icosphere."""
    sphere(m, loc, 0.5, sub, size, (jit(0.15), jit(0.15), rng.uniform(0, 6.28) if rot_z is None else rot_z),
           lumpy=lumpy)


def tuft(m, x, y, h=0.9, n=4, z=SOD):
    """Grass / leek tuft: n crossed blades (two-sided triangle each)."""
    for k in range(n):
        a = rng.uniform(0, math.pi)
        hh = h * rng.uniform(0.7, 1.2)
        lean = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
        p0 = Vector((x - 0.14 * math.cos(a), y - 0.14 * math.sin(a), z))
        p1 = Vector((x + 0.14 * math.cos(a), y + 0.14 * math.sin(a), z))
        p2 = Vector((x, y, z + hh)) + lean
        put(m, [p0, p1, p2], [[0, 1, 2], [2, 1, 0]])


def flower_clump(x, y, z=SOD, s=1.0, col='kwiaty_cz', leaf='lisc', n=3):
    sphere(leaf, (x, y, z + 0.28 * s), 0.45 * s, 0, (1.0, 1.0, 0.7), lumpy=0.15)
    for k in range(n):
        a = rng.uniform(0, 6.28)
        rr = rng.uniform(0.08, 0.34) * s
        box(col, (x + rr * math.cos(a), y + rr * math.sin(a), z + 0.62 * s), (0.22 * s, 0.22 * s, 0.14 * s),
            (jit(0.4), jit(0.4), a), bottom=False)


def spikes(x, y, z, col, leaf='szalwia', s=1.0, n=5):
    """Lavender-like mound with upright flower spikes (thin boxes, coloured tips)."""
    sphere(leaf, (x, y, z + 0.25 * s), 0.5 * s, 0, (1.0, 1.0, 0.65), lumpy=0.15)
    for k in range(n):
        a = 2 * math.pi * k / n + jit(0.3)
        r = 0.28 * s
        p0 = Vector((x + r * 0.5 * math.cos(a), y + r * 0.5 * math.sin(a), z + 0.35 * s))
        p1 = p0 + Vector((0.25 * s * math.cos(a), 0.25 * s * math.sin(a), 0.75 * s))
        beam(col, p0 + (p1 - p0) * 0.55, p1, 0.12 * s, 0.12 * s)


def slab(fn):
    def w(*a, **k):
        SODF[0] = True
        try:
            return fn(*a, **k)
        finally:
            SODF[0] = False
    return w


@slab
def sod(m, rx, ry, n=14, wob=0.12, cx=0.0, cy=0.0, h=SOD, inset=0.14, rim=None, seed=None, square=0.0):
    """Flat sod / mulch slab h thick, irregular rounded outline (rounded rectangle if square > 0), chamfered edge.
    Bottom face omitted (lies on the terrain). The top lies at z = h."""
    sd = rng.uniform(0, 50) if seed is None else seed
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + jit(0.06)
        c, s_ = math.cos(a), math.sin(a)
        if square > 0:     # superellipse -> rounded rectangle
            e = 2.0 / (2.0 + 6.0 * square)
            c = math.copysign(abs(c) ** e, c)
            s_ = math.copysign(abs(s_) ** e, s_)
        k = 1.0 + wob * noise.noise(Vector((math.cos(a) * 1.3 + sd, math.sin(a) * 1.3, 0.5)))
        k = min(k, 1.0)        # never wider than the nominal footprint
        pts.append(Vector((cx + rx * k * c, cy + ry * k * s_, 0.0)))
    top = []
    for p in pts:
        d = Vector((p.x - cx, p.y - cy, 0))
        L = max(d.length, 1e-3)
        top.append(p - d / L * inset + Vector((0, 0, h)))
    put(m, top, [list(range(n))])
    put(rim or m, pts + top, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])


@slab
def sod_rect(m, x0, x1, y0, y1, h=SOD, inset=0.14, nside=5, wob=0.08, open_ends=True, rim=None):
    """Rectangular slab for tiling modules: straight vertical ends at x0 / x1, wobbly chamfered long sides."""
    front, back = [], []
    for i in range(nside + 1):
        x = x0 + (x1 - x0) * i / nside
        wf = 0 if i in (0, nside) else jit(wob)
        wb = 0 if i in (0, nside) else jit(wob)
        front.append((x, y0 + wf))
        back.append((x, y1 + wb))
    n = nside + 1
    bf = [Vector((x, y, 0)) for x, y in front]
    tf = [Vector((x, y + inset, h)) for x, y in front]
    bb = [Vector((x, y, 0)) for x, y in back]
    tb = [Vector((x, y - inset, h)) for x, y in back]
    put(m, tf + tb, [[i, i + 1, n + i + 1, n + i] for i in range(nside)])
    put(rim or m, bf + tf, [[i + 1, i, n + i, n + i + 1] for i in range(nside)])
    put(rim or m, bb + tb, [[i, i + 1, n + i + 1, n + i] for i in range(nside)])
    if not open_ends:
        for (b0, t0, b1, t1) in ((bf[0], tf[0], bb[0], tb[0]), (bf[-1], tf[-1], bb[-1], tb[-1])):
            put(rim or m, [b0, b1, t1, t0], [[0, 1, 2, 3], [3, 2, 1, 0]])
    return tf, tb


# ------------------------------------------------------------------------------------------------ shared parts
def lumpy_box(mat_fn, x0, x1, y0, y1, z0, z1, nx, ny, nz, amp, period, seed, f=0.9, round_top=0.3, R=1.35,
              x_amp=0.0):
    """Clipped-hedge body: grid box, bottom open, displaced along the box normal by smooth noise that is periodic in
    x with `period` (a row of modules joins without seams). End faces (x0, x1) stay planar in x. mat_fn(z) -> mat."""
    verts, idx = [], {}
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    def vid(i, j, k):
        key = (i, j, k)
        if key in idx:
            return idx[key]
        x = x0 + (x1 - x0) * i / nx
        y = y0 + (y1 - y0) * j / ny
        z = z0 + (z1 - z0) * k / nz
        sx = -1 if i == 0 else (1 if i == nx else 0)
        sy = -1 if j == 0 else (1 if j == ny else 0)
        sz = 1 if k == nz else 0
        th = 2 * math.pi * (x - x0) / period
        n_ = noise.noise(Vector((R * math.cos(th) + seed, R * math.sin(th), (y - cy) * f * 0.6 + (z - z0) * f)))
        d = Vector((sx * x_amp, sy, sz * 0.7))
        if d.length > 0:
            d.normalize()
        p = Vector((x, y, z)) + d * amp * n_
        if k == 0:
            p.z = z0
        # rounded shoulders of the clipped top
        if k == nz and sy != 0:
            p += Vector((0, -sy * round_top, -round_top * 0.55))
        elif k == nz - 1 and sy != 0:
            p += Vector((0, -sy * round_top * 0.2, 0))
        if k == nz and 0 < j < ny and ny > 1:
            p.z += round_top * 0.25
        if sx != 0:
            p.x = x0 if i == 0 else x1
        idx[key] = len(verts)
        verts.append(p)
        return idx[key]

    faces = []
    for i in range(nx):            # front (j=0) and back (j=ny)
        for k in range(nz):
            faces.append([vid(i, 0, k), vid(i + 1, 0, k), vid(i + 1, 0, k + 1), vid(i, 0, k + 1)])
            faces.append([vid(i + 1, ny, k), vid(i, ny, k), vid(i, ny, k + 1), vid(i + 1, ny, k + 1)])
    for i in range(nx):            # top
        for j in range(ny):
            faces.append([vid(i, j, nz), vid(i + 1, j, nz), vid(i + 1, j + 1, nz), vid(i, j + 1, nz)])
    for j in range(ny):            # ends
        for k in range(nz):
            faces.append([vid(0, j + 1, k), vid(0, j, k), vid(0, j, k + 1), vid(0, j + 1, k + 1)])
            faces.append([vid(nx, j, k), vid(nx, j + 1, k), vid(nx, j + 1, k + 1), vid(nx, j, k + 1)])
    by = {}
    for fc in faces:
        zc = sum(verts[i].z for i in fc) / 4
        by.setdefault(mat_fn(zc), []).append(fc)
    for m, fl in by.items():
        put(m, verts, fl)      # unused verts are dropped by remove_doubles / glTF export


def wattle(p0, p1, h=1.4, step=1.5, rods=6, gap=None, z=SOD, first_stake=True, last_stake=True):
    """Woven willow fence: round stakes and thin round withies (triangular rods) weaving in and out between them,
    alternating light / dark. gap=(t0, t1) leaves an opening. Stakes end just above the top rod (never a cross)."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = p1 - p0
    L = d.length
    u = d.normalized()
    side = Vector((-u.y, u.x, 0))
    n = max(1, int(round(L / step)))
    ts = [k / n for k in range(n + 1)]
    for k, t in enumerate(ts):
        if gap and gap[0] < t < gap[1]:
            continue
        if (k == 0 and not first_stake) or (k == n and not last_stake):
            continue
        c = p0 + d * t + Vector((0, 0, z))
        top = c + Vector((jit(0.06), jit(0.06), h + 0.18 + rng.uniform(-0.05, 0.1)))
        tube('kora', c - Vector((0, 0, 0.05)), top, 0.1, 4, r2=0.075)
    bh = (h - 0.12) / rods
    for b in range(rods):
        zc = z + 0.12 + bh * (b + 0.5)
        for k in range(n):
            ta, tb = ts[k], ts[k + 1]
            if gap and (gap[0] - 1e-3 < ta < gap[1] + 1e-3 or gap[0] - 1e-3 < tb < gap[1] + 1e-3):
                continue
            s = 0.11 if (k + b) % 2 == 0 else -0.11
            a = p0 + d * ta + side * s + Vector((0, 0, zc + jit(0.025)))
            c = p0 + d * tb - side * s + Vector((0, 0, zc + jit(0.025)))
            tube('wiklina' if (b + k) % 2 else 'wiklina_ciemna', a, c, bh * 0.62, 3, caps=False)


def drystone(p0, p1, h=0.9, w=0.9, z=SOD, cap=True, cap_len=1.05, end_caps=(True, True)):
    """Dry-stone garden wall: two offset courses of rough stone (slightly battered), flat cap stones on top in
    two tones, moss in the joint at the foot."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = p1 - p0
    L = d.length
    u = d.normalized()
    yaw = math.atan2(u.y, u.x)
    with frame(xform(tuple(p0 + Vector((0, 0, z))), (0, 0, yaw))):
        hc = (h - 0.22) / 2
        e0 = 0.0 if end_caps[0] else 0.0
        bx('kamien_ciemny', -0.02, L + 0.02, -w / 2 - 0.04, w / 2 + 0.04, 0.0, hc, top=False)
        bx('kamien', 0.03, L - 0.03, -w / 2 + 0.03, w / 2 - 0.03, hc, 2 * hc, top=not cap)
        # end faces
        for xe in ([0.0] if end_caps[0] else []) + ([L] if end_caps[1] else []):
            s = -1 if xe == 0.0 else 1
            put('kamien_ciemny', [(xe + s * 0.02, -w / 2 - 0.04, 0), (xe + s * 0.02, w / 2 + 0.04, 0),
                                  (xe + s * 0.02, w / 2 + 0.04, hc), (xe + s * 0.02, -w / 2 - 0.04, hc)],
                [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]])
            put('kamien', [(xe + s * -0.03, -w / 2 + 0.03, hc), (xe + s * -0.03, w / 2 - 0.03, hc),
                           (xe + s * -0.03, w / 2 - 0.03, 2 * hc), (xe + s * -0.03, -w / 2 + 0.03, 2 * hc)],
                [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]])
        # joint lines: a few protruding stones on both faces break the flat course
        for k in range(max(1, int(L / 1.4))):
            x = rng.uniform(0.45, L - 0.45)
            for sy in (-1, 1):
                if rng.random() < 0.4:
                    zz = rng.choice((hc * 0.5, hc * 1.5))
                    box(rng.choice(('kamien', 'kamien_jasny', 'kamien_ciemny')), (x, sy * (w / 2 + 0.02), zz),
                        (rng.uniform(0.5, 0.8), 0.14, hc * 0.7), (0, 0, jit(0.05)), bottom=False)
        if cap:
            nc = max(1, int(round(L / cap_len)))
            cl = L / nc
            for k in range(nc):
                hh = rng.uniform(0.18, 0.24)
                box('kamien_jasny' if k % 2 else 'kamien', (cl * (k + 0.5), jit(0.04), 2 * hc + hh / 2),
                    (cl - 0.06, w + 0.12, hh), (jit(0.02), jit(0.02), jit(0.03)), bottom=False)
        # moss in the foot joint, on the shady side
        for k in range(max(1, int(L / 3.5))):
            x = rng.uniform(0.4, L - 0.4)
            sphere('mech', (x, w / 2 + 0.02, 0.08), 0.4, 0, (1.4, 0.45, 0.5), lumpy=0.2)


def lantern_hanging(p_top, drop=0.7):
    """Small hanging iron lantern with a warm Neon core (no PointLight)."""
    p = Vector(p_top)
    tube('zelazo', p, p - Vector((0, 0, drop)), 0.03, 3, caps=False)
    c = p - Vector((0, 0, drop + 0.4))
    box('okna', tuple(c), (0.34, 0.34, 0.5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam('metal', c + Vector((sx * 0.19, sy * 0.19, -0.3)), c + Vector((sx * 0.19, sy * 0.19, 0.3)), 0.06, 0.06)
    cyl('metal', tuple(c + Vector((0, 0, 0.36))), 0.3, 0.22, 4, r2=0.06, rot=(0, 0, math.pi / 4))
    box('metal', tuple(c - Vector((0, 0, 0.3))), (0.44, 0.44, 0.08))


def bench_wood(x, y, yaw=0.0, L=3.6, back=True, z=SOD):
    """Plank bench; back uprights end flush under the top rail."""
    with frame(xform((x, y, z), (0, 0, yaw))):
        for k in range(2):
            bx('deski', -L / 2, L / 2, -0.45 + k * 0.46, -0.45 + k * 0.46 + 0.4, 1.15, 1.32)
        for sx in (-L / 2 + 0.35, L / 2 - 0.35):
            post('belki', (sx, -0.3, 0), (sx, -0.3, 1.15), 0.22)
            post('belki', (sx, 0.35, 0), (sx, 0.42 if back else 0.35, 2.55 if back else 1.15), 0.22)
            beam('belki', (sx, -0.5, 1.08), (sx, 0.5, 1.08), 0.18, 0.16)
        beam('belki', (-L / 2 + 0.35, 0.0, 0.35), (L / 2 - 0.35, 0.0, 0.35), 0.14, 0.14)
        if back:
            box('deski', (0, 0.43, 1.95), (L - 0.3, 0.1, 0.34), (-0.08, 0, 0))
            box('deski', (0, 0.46, 2.45), (L + 0.1, 0.14, 0.24), (-0.08, 0, 0))   # top rail over the uprights


def basket(x, y, z, r=0.5, h=0.55, fruit=None, nf=5):
    lathe('slomka', (x, y, z), [(r * 0.75, 0), (r, h), (r + 0.05, h + 0.06)], 7, cap0=True, cap1=False)
    lathe('wiklina_ciemna', (x, y, z), [(r + 0.06, h - 0.04), (r + 0.06, h + 0.08)], 7, False, False)
    if fruit:
        sphere('slomka', (x, y, z + h - 0.12), r * 0.9, 0, (1, 1, 0.25))
        for k in range(nf):
            a = 2 * math.pi * k / nf + jit(0.3)
            rr = r * 0.45 if k else 0
            sphere(fruit, (x + rr * math.cos(a), y + rr * math.sin(a), z + h + 0.05 + (0.12 if k == 0 else 0)),
                   0.17, 0, (1, 1, 1.05 if fruit == 'gruszki' else 0.92))


def crown(cx, cy, zc, R, blobs, fruit=None, n_fruit=0, sub=1, squash=0.85, lumpy=0.14):
    """Tree crown: list of (dx, dy, dz, s, mat) blobs (relative to R), fruit hanging on the outer lower surface."""
    centers = []
    for dx, dy, dz, s, m in blobs:
        c = Vector((cx + dx * R, cy + dy * R, zc + dz * R))
        r = R * s
        sphere(m, tuple(c), r, sub, (1.0, 1.0, squash), (jit(0.5), jit(0.5), rng.uniform(0, 6)), lumpy=lumpy)
        centers.append((c, r))
    if fruit:
        placed = 0
        tries = 0
        while placed < n_fruit and tries < 400:
            tries += 1
            c, r = rng.choice(centers)
            a = rng.uniform(0, 2 * math.pi)
            el = rng.uniform(-0.75, 0.25)
            dirv = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el) * squash))
            p = c + dirv * r * 0.93
            # outside every other blob (visible)
            if any((p - c2).length < r2 * 0.88 for c2, r2 in centers if c2 != c):
                continue
            if p.y > cy + R * 0.9 and rng.random() < 0.7:
                continue       # fewer on the back side
            sphere(fruit, tuple(p), 0.23 if fruit == 'jablka' else 0.21, 0,
                   (1, 1, 0.92 if fruit == 'jablka' else 1.3))
            placed += 1


# ================================================================================================ MODELS v1
def v1_zywoplot():
    """Clipped hornbeam hedge, 8 x 1.9 x 3, tiling module. Darker foot, lighter leaf clumps, mulch strip."""
    sod_rect('sciolka', -4.0, 4.0, -1.35, 1.35, rim='brud')
    lumpy_box(lambda z: 'lisc_ciemny' if z < SOD + 0.7 else 'lisc', -4.0, 4.0, -0.95, 0.95, SOD, 2.8,
              16, 3, 6, 0.3, 8.0, 3.7, round_top=0.2, f=1.3, R=2.0)
    # lighter sun-lit clumps on the top shoulders and front, kept 0.7 from the module ends
    for k in range(18):
        x = rng.uniform(-3.3, 3.3)
        side = rng.choice((-1, 1))
        z = rng.uniform(1.5, 2.55)
        y = side * (0.98 - (z - 1.5) * 0.18)
        sphere(rng.choice(('lisc_jasny', 'lisc_jasny', 'lisc')), (x, y, z), rng.uniform(0.32, 0.5), 0,
               (1.3, 0.7, 0.9), (jit(0.4), jit(0.4), rng.uniform(0, 3)), lumpy=0.3)
    for k in range(6):
        x = rng.uniform(-3.2, 3.2)
        sphere('lisc_jasny', (x, jit(0.3), 2.82), rng.uniform(0.4, 0.55), 0, (1.4, 1.0, 0.4), lumpy=0.2)
    # bare woody stems visible at the foot (old hedge), a few fallen leaves on the mulch
    for k in range(6):
        x = -3.4 + k * 1.36 + jit(0.2)
        for sy in (-1, 1):
            tube('kora', (x, sy * 0.95, SOD), (x + jit(0.15), sy * 0.8, SOD + 0.75), 0.07, 4, caps=False)
    for k in range(8):
        x, y = rng.uniform(-3.6, 3.6), rng.choice((-1, 1)) * rng.uniform(1.0, 1.2)
        box(rng.choice(('liscie_br', 'liscie_rd')), (x, y, SOD + 0.02), (0.22, 0.16, 0.03), (0, 0, rng.uniform(0, 3)),
            bottom=False)
    for k in range(4):
        tuft('trawa', rng.uniform(-3.5, 3.5), rng.choice((-1, 1)) * 1.12, 0.6, 3)


def v1_klomb():
    """Round flower bed in a ring of field stones on a sod square 6 x 6; a clipped box ball in the middle."""
    sod('darn', 3.0, 3.0, 16, 0.06, square=0.55, rim='darn_ciemna')
    R = 2.35
    lathe('grzadka', (0, 0, SOD), [(R, 0), (R - 0.1, 0.32), (1.4, 0.58), (0.0, 0.7)], 12, cap0=False)
    nst = 15
    for k in range(nst):
        a = 2 * math.pi * k / nst + jit(0.05)
        s = rng.uniform(0.75, 0.95)
        m = 'kamien_jasny' if k % 3 == 0 else ('kamien_ciemny' if k % 3 == 1 else 'kamien')
        stone(m, (R * math.cos(a), R * math.sin(a), SOD + 0.2), (s, s * 0.8, 0.55), rot_z=a + math.pi / 2)
        if k % 4 == 1:
            sphere('mech', (R * 1.05 * math.cos(a), R * 1.05 * math.sin(a), SOD + 0.33), 0.25, 0, (1.2, 1.0, 0.35))
    # centre: clipped box ball on a short stem
    sphere('lisc_ciemny', (0, 0, SOD + 1.4), 0.8, 1, (1, 1, 0.95), lumpy=0.16)
    # flowers: two rings, warm colours to the front
    cols = ['kwiaty_cz', 'kwiaty_zl', 'kwiaty_bi', 'kwiaty_fi']
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.2
        flower_clump(1.65 * math.cos(a), 1.65 * math.sin(a), SOD + 0.32, 0.95, cols[k % 4],
                     'lisc' if k % 2 else 'lisc_jasny')
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.7
        flower_clump(0.95 * math.cos(a), 0.95 * math.sin(a), SOD + 0.55, 0.8, cols[(k + 2) % 4], 'lisc_jasny')
    for x, y in ((-2.75, -2.7), (2.7, 2.65), (2.75, -2.6), (-2.7, 2.6)):
        tuft('trawa', x, y, 0.7, 3)


def v1_pergola():
    """Timber pergola 8 x 6, 7 tall: 6 posts with knee braces, two beams with cut ends, rafters, a grape vine climbing
    the front corners and spreading over the top, plank bench at the back, hanging lantern, gravel floor."""
    sod('darn', 4.0, 3.0, 16, 0.05, square=0.75, rim='darn_ciemna')
    sod('zwir', 3.35, 2.2, 12, 0.05, square=0.6, h=SOD + 0.04, inset=0.06)
    PX, PY = 3.4, 2.35
    ZB = 5.6        # beam bottom
    for x in (-PX, 0.0, PX):
        for y in (-PY, PY):
            post('belki', (x, y, SOD), (x + jit(0.04), y, ZB), 0.42)
            # knee braces along the beam (not above it)
            for s in ((-1, 1) if x == 0.0 else ((1,) if x < 0 else (-1,))):
                beam('belki', (x + s * 0.2, y, ZB - 1.1), (x + s * 1.0, y, ZB - 0.02), 0.2, 0.2, up=(0, 1, 0))
    # beams along x with cut (sloped) ends, overhang 0.6
    for y in (-PY, PY):
        L = PX + 0.6
        prism('belki', [(-L, 0.25), (-L + 0.25, 0.0), (L - 0.25, 0.0), (L, 0.25), (L, 0.62), (-L, 0.62)], 0.36,
              (0, y, ZB))
    # rafters across, ends cut, sitting on the beams (top 6.6)
    for k in range(7):
        x = -3.6 + k * 1.2
        Ly = PY + 0.65
        prism('drewno', [(-Ly, 0.18), (-Ly + 0.18, 0.0), (Ly - 0.18, 0.0), (Ly, 0.18), (Ly, 0.42), (-Ly, 0.42)], 0.22,
              (x, 0, ZB + 0.62), (0, 0, math.pi / 2))
    ztop = ZB + 1.04
    # vine: two twisted trunks up the front corner posts, then along the top
    for sx in (-1, 1):
        base = Vector((sx * (PX - 0.35), -PY - 0.3, SOD))
        pts = [base, base + Vector((sx * 0.1, 0.05, 1.5)), base + Vector((-sx * 0.12, 0.1, 3.0)),
               base + Vector((sx * 0.08, 0.05, 4.5)), Vector((sx * (PX - 0.6), -PY + 0.2, ztop + 0.05))]
        for a, b in zip(pts, pts[1:]):
            tube('kora', a, b, 0.13, 5, caps=False)
        tube('brud', pts[0], pts[0] + Vector((0, 0, 0.3)), 0.16, 5, caps=False)
        for k, z in enumerate((1.3, 2.2, 2.9, 3.8, 4.6)):
            sd = 1 if k % 2 else -1
            sphere(('lisc', 'lisc_jasny', 'lisc_ciemny')[k % 3],
                   (base.x + sd * 0.3 + jit(0.1), base.y - 0.1 + jit(0.15), z + jit(0.2)), rng.uniform(0.32, 0.48), 0,
                   (1.0, 0.75, 1.0), (jit(0.6), jit(0.6), rng.uniform(0, 3)), lumpy=0.3)
    # leafy canopy over the rafters (lumpy, lighter on top), hanging tails over the front beam
    blobs = [(-2.6, -1.3, 'lisc'), (-0.9, -1.6, 'lisc_jasny'), (0.9, -1.2, 'lisc'), (2.6, -1.5, 'lisc_jasny'),
             (-2.0, 0.6, 'lisc_jasny'), (0.0, 0.3, 'lisc'), (2.1, 0.7, 'lisc_ciemny'), (-0.8, 1.8, 'lisc_ciemny'),
             (1.2, 1.9, 'lisc')]
    for x, y, m in blobs:
        sphere(m, (x + jit(0.2), y + jit(0.2), ztop + 0.05), rng.uniform(1.0, 1.25), 1, (1.2, 1.0, 0.5),
               (jit(0.3), jit(0.3), rng.uniform(0, 3)), lumpy=0.3)
    for k in range(7):
        x = -3.3 + k * 1.1 + jit(0.15)
        sphere('lisc' if k % 2 else 'lisc_ciemny', (x, -PY - 0.25, ZB + 0.05 - (k % 3) * 0.25), 0.5, 0,
               (0.9, 0.6, 1.3), lumpy=0.2)
    # grape bunches hanging under the canopy (inverted cones of berries)
    for x, y in ((-2.4, -PY - 0.3), (-0.6, -PY - 0.35), (1.3, -PY - 0.3), (2.9, -PY - 0.25), (-1.6, 0.1), (1.0, -0.6),
                 (2.4, 1.0)):
        zt = ZB - 0.1 if abs(y) > 2 else ZB + 0.5
        cyl('winogrona', (x, y, zt - 0.35), 0.24, 0.7, 5, r2=0.04, rot=(math.pi, 0, 0))
        bud('winogrona', (x, y, zt - 0.1), 0.2)
    # bench at the back, a pot of herbs and a watering can
    bench_wood(0.0, PY - 0.75, math.pi, 3.8)
    lathe('miedz', (-2.5, 1.2, SOD + 0.04), [(0.32, 0), (0.34, 0.6), (0.18, 0.7)], 7, cap1=True)
    tube('miedz', (-2.2, 1.2, SOD + 0.25), (-1.75, 1.05, SOD + 0.75), 0.06, 4)
    lathe('kamien_ciemny', (2.6, 1.3, SOD + 0.04), [(0.35, 0), (0.45, 0.55), (0.5, 0.62)], 7, cap1=True)
    flower_clump(2.6, 1.3, SOD + 0.5, 0.9, 'kwiaty_zl', 'lisc_jasny')
    lantern_hanging((0.0, -PY, ZB), 0.5)
    for x, y in ((-3.8, -2.7), (3.7, -2.6), (3.8, 2.7), (-3.7, 2.6), (-1.7, -2.75), (1.5, 2.8)):
        tuft('trawa', x, y, 0.75, 3)


def v1_drzewko():
    """Old apple tree ~10 tall: leaning trunk with a prop under the heavy branch, crown of seven blobs, apples,
    windfalls and a basket, mulch ring on a round sod."""
    sod('darn', 3.8, 3.6, 16, 0.08, rim='darn_ciemna')
    sod('sciolka', 1.6, 1.5, 10, 0.1, h=SOD + 0.04, inset=0.08, cx=-0.2, cy=0.2)
    # trunk: lathe base flare + bent segments
    base = Vector((-0.2, 0.2, SOD))
    lathe('kora', tuple(base), [(0.75, 0), (0.5, 0.35), (0.42, 0.9)], 7, cap0=False, cap1=False)
    pts = [base + Vector((0, 0, 0.85)), base + Vector((0.25, -0.05, 2.4)), base + Vector((0.1, 0.1, 4.0))]
    for a, b in zip(pts, pts[1:]):
        tube('kora', a, b, 0.42, 7, caps=False, r2=0.36)
    fork = pts[-1]
    brs = [(Vector((2.2, -0.5, 2.0)), 0.26), (Vector((-2.0, -0.2, 2.2)), 0.26), (Vector((0.3, 1.8, 2.4)), 0.24),
           (Vector((0.2, -1.6, 2.6)), 0.22), (Vector((0.0, 0.0, 2.8)), 0.28)]
    for v, r in brs:
        tube('kora', fork, fork + v, r + 0.06, 6, caps=False, r2=r * 0.6)
    # heavy low branch to the right with a forked prop under it
    lb0, lb1 = base + Vector((0.2, 0, 2.5)), base + Vector((3.3, -0.6, 3.6))
    tube('kora', lb0, lb1, 0.24, 6, caps=False, r2=0.14)
    tube('kora', lb1, lb1 + Vector((0.6, -0.2, 1.1)), 0.14, 5, caps=False, r2=0.08)
    zc = base.z + 6.6
    R = 2.6
    blobs = [(0.0, 0.1, 0.3, 0.8, 'lisc'), (0.9, -0.3, 0.0, 0.58, 'lisc_jasny'),
             (-0.95, 0.05, 0.05, 0.6, 'lisc'), (0.2, 0.9, 0.05, 0.58, 'lisc_ciemny'),
             (-0.2, -0.85, 0.05, 0.56, 'lisc_jasny'), (0.35, -0.1, 0.95, 0.55, 'lisc_jasny'),
             (-0.55, 0.45, 0.8, 0.5, 'lisc'), (1.35, -0.4, -0.45, 0.45, 'lisc'),
             (-0.7, -0.6, -0.4, 0.45, 'lisc_ciemny'), (0.75, 0.55, -0.35, 0.45, 'lisc_ciemny')]
    crown(base.x, base.y, zc, R, blobs, 'jablka', 18, lumpy=0.22)
    # windfalls and a basket of apples at the front
    for k in range(5):
        a = rng.uniform(-2.6, -0.4)
        r = rng.uniform(1.2, 2.6)
        sphere('jablka', (base.x + r * math.cos(a), base.y + r * math.sin(a), SOD + 0.16), 0.2, 0, (1, 1, 0.9))
    basket(-1.9, -1.8, SOD, 0.55, 0.55, 'jablka', 6)
    for x, y in ((-3.3, 0.8), (3.0, 1.8), (1.9, -2.9), (-2.2, 2.8), (3.3, -1.0)):
        tuft('trawa', x, y, 0.8, 3)


def v1_grzadki():
    """Kitchen garden 10 x 8 inside a woven wattle fence with a gate opening at the front: three plank-edged raised
    beds (cabbages, carrots / leeks, beans on pole tripods), straw path, hoe and watering can."""
    sod('sciolka', 5.0, 4.0, 18, 0.04, square=0.85, rim='brud')
    X, Y = 4.55, 3.55
    wattle((-X, -Y), (-1.0, -Y), last_stake=True)
    wattle((1.0, -Y), (X, -Y))
    wattle((X, -Y), (X, Y), first_stake=False)
    wattle((X, Y), (-X, Y), first_stake=False)
    wattle((-X, Y), (-X, -Y), first_stake=False, last_stake=False)
    # gate-post tops: a hanging wicker hurdle leaning by the opening
    with frame(xform((1.5, -Y - 0.35, SOD), (0.12, 0, 0.2))):
        for b in range(3):
            bx('wiklina_ciemna' if b % 2 else 'wiklina', -0.05, 1.6, -0.06, 0.06, 0.15 + b * 0.38, 0.5 + b * 0.38)
    # straw path along the middle (front to back)
    bx('slomka', -0.9, 0.9, -Y + 0.1, Y - 0.3, SOD, SOD + 0.05, top=True)
    beds = [(-2.65, 'kapusta'), (2.65, 'marchew')]
    for xc, kind in beds:
        bx('grzadka', xc - 1.35, xc + 1.35, -2.9, 2.9, SOD, SOD + 0.42)
        for sx in (-1, 1):
            beam('deski_ciemne', (xc + sx * 1.4, -2.95, SOD + 0.22), (xc + sx * 1.4, 2.95, SOD + 0.22), 0.12, 0.44)
        for sy in (-1, 1):
            beam('deski_ciemne', (xc - 1.4, sy * 2.95, SOD + 0.22), (xc + 1.4, sy * 2.95, SOD + 0.22), 0.12, 0.44)
    zt = SOD + 0.42
    # cabbages: two rows of rosettes (pale lumpy ball + darker outer leaves)
    for row, xx in enumerate((-3.25, -2.05)):
        for k in range(4):
            y = -2.2 + k * 1.45 + jit(0.08)
            sphere('kapusta' if (k + row) % 2 else 'lisc', (xx, y, zt + 0.3), 0.52, 0, (1.1, 1.1, 0.7),
                   (0, 0, rng.uniform(0, 3)), lumpy=0.22)
    # carrot / leek rows on the right bed
    for xx in (2.0, 2.65, 3.3):
        for k in range(5):
            y = -2.4 + k * 1.2 + jit(0.08)
            if xx == 2.65:
                tuft('lisc_jasny', xx, y, 1.1, 2, z=zt)
            else:
                tuft('lisc_jasny' if k % 2 else 'lisc', xx, y, 0.75, 2, z=zt)
                if k % 2 == 0:
                    box('marchew', (xx + 0.1, y - 0.1, zt + 0.03), (0.2, 0.2, 0.1), (0.3, 0.2, 0.4))
    # bean tripods at the back corners of both beds (three poles tied at the top, leaves climbing)
    for xc in (-2.65, 2.65):
        top = Vector((xc, 2.25, zt + 3.0))
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            b = Vector((xc + 0.85 * math.cos(a), 2.25 + 0.75 * math.sin(a), zt))
            tube('drewno_stare', b, top + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0.25)), 0.06, 4, caps=False)
        for k, z in enumerate((0.9, 1.8, 2.5)):
            sphere('lisc' if k % 2 else 'lisc_jasny', (xc + jit(0.1), 2.25 + jit(0.1), zt + z), 0.62 - k * 0.12, 0,
                   (1, 1, 1.25), lumpy=0.2)
    # tools: hoe leaning on the back fence, copper watering can by the path
    beam('drewno', (-0.4, Y - 0.25, SOD), (-0.15, Y - 0.15, SOD + 3.0), 0.11, 0.11)
    box('zelazo', (-0.42, Y - 0.38, SOD + 0.12), (0.45, 0.24, 0.06), (0.25, 0, 0))
    lathe('miedz', (0.45, -1.6, SOD + 0.05), [(0.32, 0), (0.34, 0.6), (0.18, 0.7)], 7, cap1=True)
    tube('miedz', (0.75, -1.6, SOD + 0.25), (1.2, -1.75, SOD + 0.75), 0.06, 4)
    for x, y in ((-4.9, -3.9), (4.9, 3.6), (4.9, -3.8), (-4.8, 3.7)):
        tuft('trawa', x, y, 0.7, 3)


def v1_kompost():
    """Slatted compost bin (log-cabin boards on four corner posts, lower front slats), leaf heap with brown and rusty
    leaves, pitchfork stuck in the heap, wicker leaf basket beside it."""
    sod('sciolka', 2.9, 2.6, 14, 0.06, square=0.6, rim='brud')
    W, D, H = 2.0, 1.75, 1.7
    with frame(xform((-0.5, 0.25, SOD))):
        for sx in (-1, 1):
            for sy in (-1, 1):
                post('belki', (sx * W, sy * D, 0), (sx * W, sy * D, H + 0.05), 0.26)
        for k in range(4):
            z = 0.12 + k * 0.42
            bx('drewno_stare', -W + 0.05, W - 0.05, D - 0.08, D + 0.06, z, z + 0.3)        # back
            for sx in (-1, 1):
                bx('drewno_stare', sx * W - 0.07, sx * W + 0.07, -D + 0.05, D - 0.05, z + 0.05, z + 0.33)
            if k < 2:
                bx('deski_ciemne', -W + 0.05, W - 0.05, -D - 0.06, -D + 0.08, z, z + 0.3)   # front slats
        # heap
        sphere('liscie_br', (0, 0.1, 0.8), 1.8, 1, (1.05, 0.95, 0.55), lumpy=0.28)
        for k in range(7):
            a = 2 * math.pi * k / 7 + jit(0.3)
            sphere(('liscie_rd', 'lisc_ciemny', 'liscie_br', 'darn_ciemna')[k % 4],
                   (0.95 * math.cos(a), 0.1 + 0.8 * math.sin(a), 1.25 + jit(0.1)), rng.uniform(0.45, 0.65), 0,
                   (1.2, 1.0, 0.45), (0, 0, rng.uniform(0, 3)), lumpy=0.3)
        sphere('liscie_br', (0.3, -1.6, 0.18), 0.75, 0, (1.4, 0.6, 0.3), lumpy=0.2)     # spill over the slats
        # pitchfork stuck in the heap, handle leaning back-right
        fb = Vector((0.6, -0.2, 1.05))
        ft = fb + Vector((0.55, 0.35, 2.4))
        beam('drewno', fb, ft, 0.11, 0.11)
        for k in range(3):
            beam('zelazo', fb + Vector(((k - 1) * 0.14, 0, 0)), fb + Vector(((k - 1) * 0.16, -0.05, -0.65)), 0.05, 0.05)
    # wicker leaf basket at the front right, a few leaves around
    lathe('wiklina', (1.95, -1.4, SOD), [(0.6, 0), (0.75, 1.0), (0.8, 1.05)], 8, cap0=True, cap1=False)
    for z in (0.3, 0.7):
        lathe('wiklina_ciemna', (1.95, -1.4, SOD), [(0.66 + z * 0.15, z), (0.68 + z * 0.15, z + 0.12)], 8, False, False)
    lathe('wiklina_ciemna', (1.95, -1.4, SOD), [(0.82, 0.98), (0.82, 1.12)], 8, False, False)
    sphere('liscie_rd', (1.95, -1.4, SOD + 1.0), 0.68, 0, (1, 1, 0.4), lumpy=0.2)
    for k in range(9):
        x, y = rng.uniform(-2.5, 2.6), rng.uniform(-2.4, -1.3)
        box(rng.choice(('liscie_br', 'liscie_rd')), (x, y, SOD + 0.02), (0.24, 0.17, 0.03), (0, 0, rng.uniform(0, 3)),
            bottom=False)
    for x, y in ((-2.7, -1.5), (2.6, 1.9), (2.8, 0.3)):
        tuft('trawa', x, y, 0.7, 3)


# ================================================================================================ MODELS v2
def v2_zywoplot():
    """Yew hedge on a dry-stone footing: stone wall 0.9 high, the hedge rises from it to 3.0 with a clipped flat top
    and a slight batter; tiling module 8 (wall caps and noise repeat)."""
    sod_rect('darn', -4.0, 4.0, -1.45, 1.45, rim='darn_ciemna')
    drystone((-4.0, 0, 0), (4.0, 0, 0), h=0.95, w=1.9, cap=False, cap_len=2.0, end_caps=(True, True))
    zc = SOD + 0.95
    # cap course projecting a little: flat slabs
    for k in range(4):
        box('kamien_jasny' if k % 2 else 'kamien', (-3.0 + k * 2.0, 0, zc - 0.05), (1.96, 2.06, 0.14), bottom=False)
    lumpy_box(lambda z: 'lisc_ciemny' if z < zc + 0.4 else 'lisc', -4.0, 4.0, -0.82, 0.82, zc + 0.02, 3.0,
              14, 3, 4, 0.17, 8.0, 7.3, round_top=0.14, f=1.5, R=1.8)
    for k in range(14):
        x = rng.uniform(-3.3, 3.3)
        side = rng.choice((-1, 1))
        sphere('lisc_jasny', (x, side * 0.8, rng.uniform(zc + 0.8, 2.75)), rng.uniform(0.3, 0.42), 0, (1.4, 0.5, 0.9),
               lumpy=0.2)
    for k in range(5):
        tuft('trawa', rng.uniform(-3.6, 3.6), rng.choice((-1, 1)) * 1.15, 0.6, 3)
    for k in range(3):
        flower_clump(rng.uniform(-3.2, 3.2), -1.2, SOD, 0.7, rng.choice(('kwiaty_bi', 'kwiaty_zl')), 'lisc_jasny', 2)


def v2_klomb():
    """Square raised bed 6 x 6 in two courses of cut stone with a moss-stained cap, lavender and sage, a stone
    sundial pillar in the middle."""
    sod('zwir', 3.0, 3.0, 16, 0.03, square=0.85, inset=0.1)
    S = 2.6
    for k, (p0, p1) in enumerate((((-S, -S), (S, -S)), ((S, -S), (S, S)), ((S, S), (-S, S)), ((-S, S), (-S, -S)))):
        a, b = Vector((*p0, 0)), Vector((*p1, 0))
        u = (b - a).normalized()
        a2, b2 = a - u * 0.25, b + u * 0.25
        drystone(a2, b2, h=0.85, w=0.5, cap_len=1.2, end_caps=(False, False))
    bx('grzadka', -S + 0.25, S - 0.25, -S + 0.25, S - 0.25, SOD, SOD + 0.72)
    zt = SOD + 0.72
    # sundial pillar: plinth, octagonal shaft, disc, triangular gnomon (no cross shape)
    bx('kamien', -0.55, 0.55, -0.55, 0.55, zt, zt + 0.3)
    lathe('kamien_jasny', (0, 0, zt + 0.3), [(0.36, 0), (0.3, 0.2), (0.26, 1.3), (0.34, 1.42), (0.62, 1.5),
                                             (0.62, 1.62)], 8, cap0=False, a0=math.pi / 8)
    prism('miedz', [(-0.42, 0.0), (0.42, 0.0), (-0.42, 0.55)], 0.06, (0, 0, zt + 1.92), (0, 0, math.pi / 2))
    # lavender rows around, sage at corners, white flowers at the front
    for k in range(12):
        a = 2 * math.pi * k / 12 + 0.26
        r = 1.55 if k % 2 else 1.75
        spikes(r * math.cos(a) * 1.08, r * math.sin(a) * 1.08, zt, 'kwiaty_fi', 'szalwia', 0.95, 4)
    for x, y in ((-1.9, -1.9), (1.9, 1.9), (1.9, -1.9), (-1.9, 1.9)):
        sphere('szalwia', (x, y, zt + 0.3), 0.5, 0, (1, 1, 0.7), lumpy=0.2)
    for x in (-0.7, 0.0, 0.7):
        flower_clump(x, -1.95, zt, 0.7, 'kwiaty_bi', 'lisc_jasny', 2)
    sphere('mech', (S + 0.02, -S + 0.6, SOD + 0.55), 0.4, 0, (0.4, 1.3, 0.6))


def v2_pergola():
    """Pergola 8 x 6, 7 tall, on four dry-stone piers: heavy oak beams, rafters, climbing roses (red and white) over
    two piers and the top, stone slab bench between the back piers, iron lantern with a Neon glow on a bracket."""
    sod('darn', 4.0, 3.0, 16, 0.05, square=0.75, rim='darn_ciemna')
    # flagstone floor
    for i in range(3):
        for j in range(3):
            x, y = -2.1 + i * 2.1 + jit(0.08), -1.45 + j * 1.45 + jit(0.08)
            bx(rng.choice(('kamien', 'kamien_jasny', 'kamien')), x - 0.98, x + 0.98, y - 0.66, y + 0.66, SOD,
               SOD + 0.06 + jit(0.02))
    PX, PY = 3.1, 2.15
    ZB = 5.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * PX, sy * PY
            # pier of stacked rough blocks, slightly tapering
            z = SOD
            for k in range(6):
                h = rng.uniform(0.8, 0.95)
                if z + h > ZB - 0.25:
                    h = ZB - 0.25 - z
                w = 0.95 - k * 0.03
                box(rng.choice(('kamien', 'kamien_ciemny', 'kamien_jasny')), (x + jit(0.03), y + jit(0.03), z + h / 2),
                    (w, w, h - 0.04), (0, 0, jit(0.05)), bottom=k == 0)
                z += h
                if z >= ZB - 0.26:
                    break
            box('kamien_jasny', (x, y, ZB - 0.13), (1.05, 1.05, 0.26))      # cap stone
            sphere('mech', (x, y - sy * 0.45, SOD + 0.25), 0.4, 0, (1.2, 0.5, 0.6))
    for y in (-PY, PY):
        L = PX + 0.75
        prism('belki', [(-L, 0.3), (-L + 0.3, 0.0), (L - 0.3, 0.0), (L, 0.3), (L, 0.7), (-L, 0.7)], 0.45, (0, y, ZB))
    for k in range(6):
        x = -3.4 + k * 1.36
        Ly = PY + 0.7
        prism('belki', [(-Ly, 0.2), (-Ly + 0.2, 0.0), (Ly - 0.2, 0.0), (Ly, 0.2), (Ly, 0.45), (-Ly, 0.45)], 0.26,
              (x, 0, ZB + 0.7), (0, 0, math.pi / 2))
    ztop = ZB + 1.15
    # climbing roses: on the two front piers, dense, with flowers
    for sx in (-1, 1):
        base = Vector((sx * (PX - 0.1), -PY - 0.5, SOD))
        for k, z in enumerate((0.7, 1.7, 2.7, 3.7, 4.7)):
            c = Vector((base.x - sx * 0.05 * k, base.y - 0.1, z))
            sphere('lisc_ciemny' if k % 2 else 'lisc', tuple(c), 0.62, 0, (0.9, 0.9, 1.15), lumpy=0.25)
            for j in range(2):
                a = rng.uniform(-math.pi, 0.2)
                p = c + Vector((0.6 * math.cos(a), 0.55 * math.sin(a) - 0.05, jit(0.3)))
                bud('roze' if (k + j) % 3 else 'kwiaty_bi', tuple(p), 0.17)
    blobs = [(-2.7, -1.6), (-0.9, -1.9), (1.0, -1.7), (2.8, -1.5), (-2.0, 0.0), (0.2, -0.2), (2.0, 0.4), (-0.6, 1.7),
             (1.6, 1.9)]
    for k, (x, y) in enumerate(blobs):
        c = Vector((x + jit(0.2), y + jit(0.2), ztop + 0.15))
        sphere('lisc' if k % 3 else 'lisc_ciemny', tuple(c), rng.uniform(1.0, 1.25), 1, (1.2, 1.0, 0.4), lumpy=0.22)
        for j in range(2):
            a = rng.uniform(0, 2 * math.pi)
            bud('roze' if j else 'kwiaty_bi', tuple(c + Vector((1.0 * math.cos(a), 0.85 * math.sin(a), 0.12))), 0.2, 0.6)
    for k in range(6):
        x = -3.0 + k * 1.2 + jit(0.15)
        p = Vector((x, -PY - 0.3, ZB + 0.15 - (k % 2) * 0.3))
        sphere('lisc_ciemny', tuple(p), 0.48, 0, (0.9, 0.6, 1.3), lumpy=0.2)
        bud('roze', tuple(p + Vector((jit(0.2), -0.42, -0.2))), 0.17)
    # stone slab bench between the back piers
    for x in (-1.6, 1.6):
        bx('kamien_ciemny', x - 0.3, x + 0.3, PY - 0.95, PY - 0.35, SOD, SOD + 1.05)
    bx('kamien_jasny', -2.2, 2.2, PY - 1.05, PY - 0.25, SOD + 1.05, SOD + 1.3, bottom=True)
    # lantern on an iron bracket from the front-left pier
    br0 = Vector((-PX + 0.5, -PY - 0.1, 3.9))
    beam('zelazo', br0, br0 + Vector((0.9, -0.1, 0)), 0.07, 0.07)
    beam('zelazo', br0 - Vector((0, 0, 0.6)), br0 + Vector((0.6, -0.07, 0)), 0.05, 0.05)
    lantern_hanging(tuple(br0 + Vector((0.85, -0.1, 0))), 0.2)
    # potted roses at the front
    for x in (-1.9, 1.9):
        lathe('kamien', (x, -PY - 0.75, SOD), [(0.32, 0), (0.42, 0.6), (0.5, 0.7)], 8, cap1=True)
        flower_clump(x, -PY - 0.75, SOD + 0.5, 0.9, 'roze', 'lisc_ciemny')


def v2_drzewko():
    """Pear tree ~10 tall in a round dry-stone seat ring (sitting height), narrow tall crown of stacked blobs, pears,
    a crate of pears and a ladder-less pick: only fruit on the ring."""
    sod('darn', 3.8, 3.8, 16, 0.08, rim='darn_ciemna')
    R = 2.0
    nst = 12
    # ring wall: blocks around, flat cap slabs on top (sitting height 1.0)
    for k in range(nst):
        a = 2 * math.pi * k / nst
        c = Vector((R * math.cos(a), R * math.sin(a), SOD))
        box(rng.choice(('kamien', 'kamien_ciemny')), tuple(c + Vector((0, 0, 0.42))), (1.12, 0.6, 0.84),
            (0, 0, a + math.pi / 2 + jit(0.04)), bottom=False)
        box('kamien_jasny' if k % 2 else 'kamien', tuple(c + Vector((0, 0, 0.92))), (1.12, 0.78, 0.18),
            (0, 0, a + math.pi / 2), bottom=False)
        if k % 3 == 0:
            sphere('mech', tuple(c * 1.12 + Vector((0, 0, 0.15))), 0.35, 0, (1.1, 1.1, 0.5))
    lathe('grzadka', (0, 0, SOD), [(R - 0.28, 0.6), (0.6, 0.78), (0.4, 0.8)], 10, cap0=False)
    lathe('kora', (0, 0, SOD + 0.6), [(0.55, 0), (0.4, 0.4), (0.33, 1.0)], 7, cap0=False, cap1=False)
    base = Vector((0, 0, SOD + 1.5))
    pts = [base, base + Vector((0.15, 0, 2.0)), base + Vector((-0.05, 0.05, 3.6))]
    for a, b in zip(pts, pts[1:]):
        tube('kora', a, b, 0.33, 7, caps=False, r2=0.28)
    fork = pts[-1]
    for v, r in ((Vector((1.3, -0.3, 2.2)), 0.2), (Vector((-1.2, 0.2, 2.4)), 0.2), (Vector((0.2, 1.0, 2.8)), 0.18),
                 (Vector((0.0, -0.9, 2.5)), 0.18), (Vector((0, 0, 3.2)), 0.22)):
        tube('kora', fork, fork + v, r + 0.06, 6, caps=False, r2=r * 0.6)
    zc = base.z + 5.0
    Rc = 2.0
    blobs = [(0.0, 0.0, -0.1, 0.95, 'lisc'), (0.85, -0.25, -0.35, 0.68, 'lisc_jasny'),
             (-0.85, 0.15, -0.3, 0.7, 'lisc'), (0.1, 0.8, -0.25, 0.68, 'lisc_ciemny'),
             (0.55, -0.1, 0.75, 0.72, 'lisc_jasny'), (-0.5, 0.2, 0.8, 0.7, 'lisc'),
             (-0.35, -0.7, -0.75, 0.55, 'lisc_jasny'), (0.6, 0.55, -0.9, 0.5, 'lisc_ciemny'),
             (0.05, 0.0, 1.3, 0.55, 'lisc_jasny')]
    crown(0, 0, zc, Rc, blobs, 'gruszki', 16, squash=1.15, lumpy=0.22)
    # crate of pears and a basket on the ring seat
    with frame(xform((2.6, -2.4, SOD), (0, 0, 0.5))):
        bx('deski', -0.65, 0.65, -0.45, 0.45, 0, 0.6)
        for zz in (0.12, 0.5):
            bx('belki', -0.69, 0.69, -0.49, 0.49, zz - 0.07, zz + 0.07, top=False)
        sphere('slomka', (0, 0, 0.55), 0.6, 0, (1, 0.7, 0.15))
        for k in range(5):
            sphere('gruszki', (-0.4 + k * 0.2 + jit(0.04), jit(0.18), 0.72), 0.19, 0, (1, 1, 1.25))
    basket(-1.2, -1.75, SOD + 1.01, 0.4, 0.42, 'gruszki', 4)
    for k in range(3):
        a = rng.uniform(-2.4, -0.6)
        sphere('gruszki', (2.6 * math.cos(a), 2.6 * math.sin(a), SOD + 0.18), 0.19, 0, (1, 1, 1.2), (1.3, 0, 0))
    for x, y in ((-3.3, 0.8), (3.2, 1.6), (-2.6, -2.7), (2.3, 3.0)):
        tuft('trawa', x, y, 0.8, 3)


def v2_grzadki():
    """Herb garden 10 x 8 in low dry-stone walls (opening at the front): two long herb beds along the sides
    (lavender, sage, chives) and a stone herb spiral at the back, gravel paths in a U (no crossing paths)."""
    sod('zwir', 5.0, 4.0, 18, 0.03, square=0.85, inset=0.1)
    X, Y = 4.55, 3.55
    w = 0.7
    drystone((-X, -Y), (-1.1, -Y), h=0.8, w=w, end_caps=(True, True))
    drystone((1.1, -Y), (X, -Y), h=0.8, w=w, end_caps=(True, True))
    drystone((X, -Y - w / 2), (X, Y + w / 2), h=0.8, w=w, end_caps=(False, False))
    drystone((X - w / 2, Y), (-X + w / 2, Y), h=0.8, w=w, end_caps=(False, False))
    drystone((-X, Y + w / 2), (-X, -Y - w / 2), h=0.8, w=w, end_caps=(False, False))
    # gate pillars at the opening: square cut stone with a ball finial... (round cap, no cross)
    for sx in (-1, 1):
        bx('kamien', sx * 1.1 - 0.45, sx * 1.1 + 0.45, -Y - 0.45, -Y + 0.45, SOD, SOD + 1.25)
        sphere('kamien_jasny', (sx * 1.1, -Y, SOD + 1.5), 0.32, 1)
    # side beds: plank-free soil beds with stone edging, herbs in rows
    for sx in (-1, 1):
        xc = sx * 2.65
        bx('grzadka', xc - 1.0, xc + 1.0, -2.85, 1.1, SOD, SOD + 0.3)
        for k in range(7):
            y = -2.6 + k * 0.6
            box('kamien_jasny' if k % 2 else 'kamien', (xc - sx * 1.08, y, SOD + 0.15), (0.24, 0.56, 0.3),
                (0, 0, jit(0.08)), bottom=False)
        zt = SOD + 0.3
        for k in range(4):
            y = -2.35 + k * 1.05
            if sx < 0:
                spikes(xc - 0.35, y, zt, 'kwiaty_fi', 'szalwia', 0.85, 4)
                sphere('szalwia', (xc + 0.45, y + 0.3, zt + 0.25), 0.42, 0, (1, 1, 0.7), lumpy=0.2)
            else:
                tuft('lisc_jasny', xc - 0.4, y, 0.9, 3, z=zt)
                sphere('kwiaty_fi', (xc - 0.4, y, zt + 0.95), 0.1, 0)
                flower_clump(xc + 0.4, y + 0.3, zt, 0.75, 'kwiaty_bi' if k % 2 else 'kwiaty_zl', 'lisc_jasny', 2)
    # herb spiral at the back: rising spiral wall of stones, soil top, herbs
    cx, cy = 0.0, 1.95
    n = 16
    for k in range(n):
        t = k / n
        a = 2 * math.pi * t * 1.25 + 0.4
        r = 1.35 - 0.75 * t
        h = 0.35 + 1.25 * t
        c = Vector((cx + r * math.cos(a), cy + r * math.sin(a) * 0.85, SOD))
        box('kamien' if k % 3 else ('kamien_jasny' if k % 2 else 'kamien_ciemny'), tuple(c + Vector((0, 0, h / 2))),
            (0.6, 0.48, h), (0, 0, a + math.pi / 2 + jit(0.05)), bottom=False)
    lathe('grzadka', (cx, cy, SOD), [(1.25, 0.25), (0.9, 0.85), (0.4, 1.4), (0.0, 1.55)], 9, cap0=False)
    sphere('szalwia', (cx + 0.1, cy, SOD + 1.75), 0.38, 0, (1, 1, 0.9), lumpy=0.2)
    spikes(cx - 0.6, cy - 0.35, SOD + 0.85, 'kwiaty_fi', 'szalwia', 0.7, 3)
    flower_clump(cx + 0.7, cy - 0.5, SOD + 0.5, 0.7, 'kwiaty_zl', 'lisc', 2)
    sphere('lisc_jasny', (cx - 0.9, cy + 0.4, SOD + 0.55), 0.38, 0, (1, 1, 0.7), lumpy=0.2)
    # stone trough with water-dark top + copper can on the path
    bx('kamien_ciemny', 1.0, 2.0, 2.2, 2.85, SOD, SOD + 0.55)
    bx('kamien_ciemny', 1.08, 1.92, 2.28, 2.77, SOD + 0.4, SOD + 0.5, top=True)
    lathe('miedz', (-0.5, -1.7, SOD + 0.02), [(0.3, 0), (0.32, 0.55), (0.16, 0.65)], 7, cap1=True)
    tube('miedz', (-0.22, -1.7, SOD + 0.22), (0.2, -1.85, SOD + 0.7), 0.06, 4)


def v2_kompost():
    """Three-sided dry-stone compost bay (open front with two removable boards), leaf heap, plus a big wicker leaf
    basket and a rake leaning on the wall."""
    sod('sciolka', 2.9, 2.6, 14, 0.06, square=0.6, rim='brud')
    with frame(xform((-0.6, 0.3, 0))):
        W, D = 1.9, 1.6
        drystone((-W, D), (W, D), h=1.4, w=0.6, cap_len=1.3, end_caps=(False, False))
        drystone((-W, D + 0.3), (-W, -D), h=1.25, w=0.6, cap_len=1.1, end_caps=(False, True))
        drystone((W, -D), (W, D + 0.3), h=1.25, w=0.6, cap_len=1.1, end_caps=(True, False))
        # front: two boards in slots
        for k in range(2):
            bx('deski_ciemne', -W + 0.3, W - 0.3, -D - 0.05, -D + 0.08, SOD + 0.05 + k * 0.36, SOD + 0.37 + k * 0.36)
        sphere('liscie_br', (0, 0.1, SOD + 0.55), 1.6, 1, (1.0, 0.95, 0.6), lumpy=0.28)
        for k in range(6):
            a = 2 * math.pi * k / 6 + jit(0.3)
            sphere(('liscie_rd', 'lisc_ciemny', 'liscie_br')[k % 3],
                   (0.85 * math.cos(a), 0.1 + 0.7 * math.sin(a), SOD + 1.15 + jit(0.1)), rng.uniform(0.42, 0.6), 0,
                   (1.2, 1.0, 0.45), (0, 0, rng.uniform(0, 3)), lumpy=0.3)
        # rake leaning on the left wall (head down, tines toward the wall)
        r0 = Vector((-W - 0.45, -0.9, SOD + 0.08))
        r1 = r0 + Vector((0.15, 0.5, 2.9))
        beam('drewno', r0, r1, 0.1, 0.1)
        beam('drewno', r0 + Vector((0, -0.45, 0)), r0 + Vector((0, 0.45, 0)), 0.14, 0.12)
        for k in range(5):
            y = -0.36 + k * 0.18
            beam('drewno', r0 + Vector((0, y, -0.02)), r0 + Vector((0.2, y, -0.08)), 0.05, 0.05)
    # wicker basket full of leaves, front right
    lathe('wiklina', (2.0, -1.5, SOD), [(0.62, 0), (0.78, 1.05), (0.83, 1.1)], 8, cap0=True, cap1=False)
    for z in (0.3, 0.7):
        lathe('wiklina_ciemna', (2.0, -1.5, SOD), [(0.68 + z * 0.15, z), (0.7 + z * 0.15, z + 0.12)], 8, False, False)
    lathe('wiklina_ciemna', (2.0, -1.5, SOD), [(0.85, 1.03), (0.85, 1.17)], 8, False, False)
    for sx in (-1, 1):
        beam('wiklina_ciemna', (2.0 + sx * 0.83, -1.5, SOD + 1.1), (2.0 + sx * 0.55, -1.5, SOD + 1.55), 0.08, 0.08)
    beam('wiklina_ciemna', (1.45, -1.5, SOD + 1.55), (2.55, -1.5, SOD + 1.55), 0.08, 0.08)
    sphere('liscie_rd', (2.0, -1.5, SOD + 1.05), 0.72, 0, (1, 1, 0.42), lumpy=0.2)
    for k in range(9):
        x, y = rng.uniform(-2.4, 2.7), rng.uniform(-2.4, -1.4)
        box(rng.choice(('liscie_br', 'liscie_rd')), (x, y, SOD + 0.02), (0.24, 0.17, 0.03), (0, 0, rng.uniform(0, 3)),
            bottom=False)


# ================================================================================================ MODELS v3
MARGIN = 0.5         # sod / mulch reaches at least this far past the ground footprint of every model


@slab
def sod_box(m, x0, x1, y0, y1, cut=0.35, h=SOD, inset=0.12, rim=None, wob=0.05, nside=3):
    """Rectangular slab with chamfered corners; edge points only wobble outward (the margin never shrinks)."""
    corners = [(x0 + cut, y0), (x1 - cut, y0), (x1, y0 + cut), (x1, y1 - cut), (x1 - cut, y1), (x0 + cut, y1),
               (x0, y1 - cut), (x0, y0 + cut)]
    pts = []
    for i in range(8):
        a, b = Vector(corners[i]), Vector(corners[(i + 1) % 8])
        n = nside if i % 2 == 0 else 1
        out = Vector(((b - a).y, -(b - a).x)).normalized()
        for k in range(n):
            p = a + (b - a) * (k / n)
            if 0 < k:
                p += out * rng.uniform(0, wob)
            pts.append(p)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    base = [Vector((p.x, p.y, 0)) for p in pts]
    top = []
    for p in pts:
        dx = -inset if p.x > cx else inset
        dy = -inset if p.y > cy else inset
        top.append(Vector((p.x + dx, p.y + dy, h)))
    N = len(pts)
    put(m, top, [list(range(N))])
    put(rim or m, base + top, [[i, (i + 1) % N, N + (i + 1) % N, N + i] for i in range(N)])


def uvsphere(m, loc, r, scale=(1, 1, 1), rot=(0, 0, 0), u=12, v=7, lumpy=0.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    if lumpy:
        sd = rng.uniform(0, 100)
        for vv in bm.verts:
            vv.co *= 1.0 + lumpy * noise.noise(vv.co * (1.3 / r) + Vector((sd, 0, 0)))
    bmesh.ops.transform(bm, matrix=xform(loc, rot, scale), verts=bm.verts)
    put_bm(m, bm)


def hedge_box(x0, x1, w, z0, z1, ch, nx, period, seed, amp=0.06):
    """Box hedge: straight sides, flat top, both long top edges chamfered by ch. The side wobble is a noise that is
    periodic in x with `period`, so the end profiles of neighbouring modules are identical (seamless rows)."""
    hw = w / 2
    prof = [(-hw, z0, (-1, 0)), (-hw, z0 + 0.55, (-1, 0)), (-hw, (z0 + z1) / 2 + 0.4, (-1, 0)), (-hw, z1 - ch, (-1, 0)),
            (-hw + ch, z1, (0, 1)), (0.0, z1, (0, 1)), (hw - ch, z1, (0, 1)), (hw, z1 - ch, (1, 0)),
            (hw, (z0 + z1) / 2 + 0.4, (1, 0)), (hw, z0 + 0.55, (1, 0)), (hw, z0, (1, 0))]
    P = len(prof)
    verts = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        th = 2 * math.pi * (x - x0) / period
        for j, (y, z, (ny_, nz_)) in enumerate(prof):
            n_ = noise.noise(Vector((1.6 * math.cos(th) + seed, 1.6 * math.sin(th), y * 1.7 + z * 0.9)))
            a = amp if nz_ == 0 else amp * 0.3          # the clipped top stays flat
            if j in (0, P - 1):
                a *= 0.4
            verts.append(Vector((x, y + ny_ * a * n_, z + nz_ * a * n_)))
    faces = {}
    for i in range(nx):
        for j in range(P - 1):
            f = [i * P + j, (i + 1) * P + j, (i + 1) * P + j + 1, i * P + j + 1]
            zc = (prof[j][1] + prof[j + 1][1]) / 2
            if zc < z0 + 0.5:
                m = 'liscv3_ciemny'
            elif zc > z1 - ch - 0.01 and abs(prof[j][0]) + abs(prof[j + 1][0]) > w * 0.9:
                m = 'liscv3_jasny'       # chamfers catch the light
            else:
                m = 'liscv3'
            faces.setdefault(m, []).append(f)
    end0 = [j for j in range(P)][::-1]
    end1 = [nx * P + j for j in range(P)]
    faces['liscv3'].extend([end0, end1])
    for m, fl in faces.items():
        put(m, verts, fl)


def v3_zywoplot():
    """Clipped box hedge, module 8 x 1.6 x 3: flat top, chamfered top edges 0.3, five leafy clumps, mulch strip
    0.5 wider than the hedge on both sides. Ends planar, side noise periodic in 8 -> seamless rows."""
    sod_rect('sciolka', -4.0, 4.0, -1.45, 1.45, rim='brud', wob=0.04)
    hedge_box(-4.0, 4.0, 1.6, SOD, 3.0, 0.3, 16, 8.0, 5.1)
    # five clumps that break the box (two on the front face, one on the back, two on the top), kept 0.9 from the ends
    for x, y, z, sc in ((-2.3, -0.78, 1.5, (1.5, 0.55, 1.0)), (1.2, -0.8, 2.1, (1.35, 0.55, 0.95)),
                        (2.6, 0.8, 1.6, (1.45, 0.55, 1.0)), (-0.6, -0.15, 3.0, (1.4, 1.0, 0.45)),
                        (2.4, 0.2, 2.98, (1.2, 0.95, 0.42))):
        sphere('liscv3_jasny' if z < 2.9 else 'liscv3', (x + jit(0.1), y * 1.1, z), 0.78, 1, sc,
               (0, 0, jit(0.2)), lumpy=0.1)
    # woody stems at the foot and fallen leaves on the mulch
    for k in range(5):
        x = -3.2 + k * 1.6 + jit(0.2)
        for sy in (-1, 1):
            tube('kora', (x, sy * 0.86, SOD), (x + jit(0.12), sy * 0.78, SOD + 0.5), 0.07, 4, caps=False)
    for k in range(8):
        x, y = rng.uniform(-3.6, 3.6), rng.choice((-1, 1)) * rng.uniform(0.95, 1.15)
        box(rng.choice(('liscie_br', 'liscie_rd')), (x, y, SOD + 0.02), (0.22, 0.16, 0.03), (0, 0, rng.uniform(0, 3)),
            bottom=False)
    for k in range(4):
        tuft('trawa', rng.uniform(-3.4, 3.4), rng.choice((-1, 1)) * 1.08, 0.55, 3)


def v3_klomb():
    """Round flower bed 6 x 6: curb of beige-grey stones (three tones) on a dirty lower course that closes every
    joint, soil mound with two rings of flowers, a low wide stone planter (wider than tall) with flowers in the
    middle. Round sod 0.5 beyond the curb."""
    sod('darn', 3.05, 3.05, 18, 0.02, rim='darn_ciemna')
    R = 2.2
    lathe('kamien_brud', (0, 0, SOD), [(R + 0.32, 0), (R + 0.3, 0.26), (R - 0.3, 0.26)], 14, cap0=False, cap1=False)
    lathe('grzadka', (0, 0, SOD), [(R - 0.25, 0.25), (R - 0.4, 0.5), (1.3, 0.62), (0.0, 0.66)], 12, cap0=False)
    nst = 17
    tones = ('kamien_b1', 'kamien_b2', 'kamien_b3')
    for k in range(nst):
        a = 2 * math.pi * k / nst + jit(0.04)
        s = rng.uniform(0.95, 1.08)
        stone(tones[k % 3], (R * math.cos(a), R * math.sin(a), SOD + 0.36), (s, 0.72, 0.5), rot_z=a + math.pi / 2,
              lumpy=0.08)
    # low stone planter: wide bowl on a dirty foot ring
    zp = SOD + 0.55
    lathe('kamien_brud', (0, 0, zp), [(0.62, 0), (0.78, 0.18)], 10, cap0=False, cap1=False, a0=0.1)
    lathe('kamien_b1', (0, 0, zp), [(0.78, 0.18), (1.05, 0.5), (1.12, 0.62), (0.98, 0.66)], 10, cap0=False,
          cap1=False, a0=0.1)
    lathe('grzadka', (0, 0, zp), [(0.98, 0.6), (0.0, 0.66)], 10, cap0=False, cap1=False, a0=0.1)
    cols = ['kwiaty_cz', 'kwiaty_zl', 'kwiaty_bi', 'kwiaty_fi']
    flower_clump(0.0, 0.0, zp + 0.62, 0.9, 'kwiaty_cz', 'liscv3_jasny', 4)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        flower_clump(0.62 * math.cos(a), 0.62 * math.sin(a), zp + 0.5, 0.6, cols[(k + 1) % 4], 'liscv3', 2)
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.15
        flower_clump(1.55 * math.cos(a), 1.55 * math.sin(a), SOD + 0.4, 0.85, cols[k % 4],
                     'liscv3' if k % 2 else 'liscv3_jasny', 3)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 1.0
        sphere('mech', ((R + 0.28) * math.cos(a), (R + 0.28) * math.sin(a), SOD + 0.12), 0.3, 0, (1.2, 1.0, 0.35))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.5
        tuft('trawa', 2.75 * math.cos(a), 2.75 * math.sin(a), 0.6, 3)


def v3_pergola():
    """Timber pergola 8 x 6, 7 tall (v1 frame: posts end under the beams, knee braces along the beams) dressed with
    v2 climbing roses (red and white) over the front posts and the top, plank bench at the back, hanging Neon
    lantern on the front beam, gravel floor; grass sod 0.5 past the posts."""
    PX, PY = 3.3, 2.3
    sod_box('darn', -PX - 0.21 - MARGIN, PX + 0.21 + MARGIN, -PY - 0.21 - MARGIN - 0.35, PY + 0.21 + MARGIN, 0.4,
            rim='darn_ciemna')
    sod('zwir', 3.0, 2.0, 12, 0.03, square=0.6, h=SOD + 0.04, inset=0.06)
    ZB = 5.6
    for x in (-PX, 0.0, PX):
        for y in (-PY, PY):
            post('belki', (x, y, SOD), (x + jit(0.04), y, ZB), 0.42)
            for s in ((-1, 1) if x == 0.0 else ((1,) if x < 0 else (-1,))):
                beam('belki', (x + s * 0.2, y, ZB - 1.1), (x + s * 1.0, y, ZB - 0.02), 0.2, 0.2, up=(0, 1, 0))
    for y in (-PY, PY):
        L = PX + 0.6
        prism('belki', [(-L, 0.25), (-L + 0.25, 0.0), (L - 0.25, 0.0), (L, 0.25), (L, 0.62), (-L, 0.62)], 0.36,
              (0, y, ZB))
    for k in range(6):
        x = -3.25 + k * 1.3
        Ly = PY + 0.6
        prism('drewno', [(-Ly, 0.18), (-Ly + 0.18, 0.0), (Ly - 0.18, 0.0), (Ly, 0.18), (Ly, 0.42), (-Ly, 0.42)], 0.22,
              (x, 0, ZB + 0.62), (0, 0, math.pi / 2))
    ztop = ZB + 1.04
    # climbing roses up the two front corner posts
    for sx in (-1, 1):
        base = Vector((sx * (PX - 0.3), -PY - 0.32, SOD))
        pts = [base, base + Vector((sx * 0.1, 0.0, 1.8)), base + Vector((-sx * 0.1, 0.05, 3.6)),
               Vector((sx * (PX - 0.5), -PY + 0.1, ZB + 0.3))]
        for a, b in zip(pts, pts[1:]):
            tube('kora', a, b, 0.11, 4, caps=False)
        for k, z in enumerate((0.8, 1.8, 2.8, 3.8, 4.8)):
            c = Vector((base.x + (0.25 if k % 2 else -0.25) * sx + jit(0.08), base.y - 0.08, SOD + z))
            sphere('liscv3_ciemny' if k % 2 else 'liscv3', tuple(c), 0.55, 0, (0.95, 0.8, 1.15),
                   (jit(0.5), jit(0.5), rng.uniform(0, 3)), lumpy=0.25)
            for j in range(2):
                a = rng.uniform(-math.pi, 0.0)
                bud('roze' if (k + j) % 3 else 'kwiaty_bi',
                    tuple(c + Vector((0.5 * math.cos(a), 0.45 * math.sin(a) - 0.05, jit(0.25)))), 0.17)
    # rose canopy over the rafters
    blobs = [(-2.5, -1.5), (-0.7, -1.8), (1.1, -1.6), (2.7, -1.3), (-1.8, 0.4), (0.4, 0.2), (2.1, 0.9), (-0.5, 1.8)]
    for k, (x, y) in enumerate(blobs):
        c = Vector((x + jit(0.2), y + jit(0.2), ztop + 0.1))
        sphere(('liscv3', 'liscv3_ciemny', 'liscv3_jasny')[k % 3], tuple(c), rng.uniform(1.0, 1.2), 1,
               (1.2, 1.0, 0.42), (jit(0.3), jit(0.3), rng.uniform(0, 3)), lumpy=0.22)
        for j in range(3 if y < 0 else 2):
            a = rng.uniform(0, 2 * math.pi)
            bud('roze' if j % 2 == 0 else 'kwiaty_bi', tuple(c + Vector((0.95 * math.cos(a), 0.8 * math.sin(a),
                                                                          0.12 + jit(0.1)))), 0.2, 0.6)
    # tails hanging over the front beam
    for k in range(6):
        x = -2.9 + k * 1.15 + jit(0.15)
        p = Vector((x, -PY - 0.28, ZB + 0.15 - (k % 2) * 0.3))
        sphere('liscv3_ciemny' if k % 2 else 'liscv3', tuple(p), 0.46, 0, (0.9, 0.6, 1.3), lumpy=0.2)
        bud('roze', tuple(p + Vector((jit(0.2), -0.4, -0.22))), 0.17)
    bench_wood(0.0, PY - 0.75, math.pi, 3.8)
    lantern_hanging((0.0, -PY, ZB), 0.5)
    for x in (-2.3, 2.3):
        lathe('drewno', (x, PY - 0.9, SOD + 0.02), [(0.3, 0), (0.36, 0.55), (0.4, 0.6)], 7, cap1=True)
        flower_clump(x, PY - 0.9, SOD + 0.45, 0.85, 'roze', 'liscv3_ciemny')
    for x, y in ((-3.8, -2.9), (3.8, -2.85), (3.8, 2.75), (-3.75, 2.7), (-1.7, -3.0), (1.5, 2.85)):
        tuft('trawa', x, y, 0.7, 3)


def v3_drzewko():
    """Apple tree ~10 tall: v1 trunk, a soft crown of six flattened smooth blobs in two greens, 12 big saturated
    red / orange apples outside the crown, four in the grass, a wicker basket; round sod 0.5 past the footprint."""
    sod('darn', 3.3, 3.3, 16, 0.02, rim='darn_ciemna')
    sod('sciolka', 1.5, 1.45, 10, 0.05, h=SOD + 0.04, inset=0.08)
    base = Vector((0.0, 0.0, SOD))
    lathe('kora', tuple(base), [(0.75, 0), (0.5, 0.35), (0.42, 0.9)], 7, cap0=False, cap1=False)
    lathe('brud', tuple(base), [(0.78, -0.01), (0.7, 0.14)], 7, cap0=False, cap1=False)
    pts = [base + Vector((0, 0, 0.85)), base + Vector((0.25, -0.05, 2.4)), base + Vector((0.1, 0.1, 4.0))]
    for a, b in zip(pts, pts[1:]):
        tube('kora', a, b, 0.42, 7, caps=False, r2=0.36)
    fork = pts[-1]
    for v, r in ((Vector((2.0, -0.4, 1.8)), 0.26), (Vector((-1.9, -0.1, 2.0)), 0.26), (Vector((0.3, 1.7, 2.2)), 0.24),
                 (Vector((0.2, -1.6, 2.3)), 0.22), (Vector((0.0, 0.0, 2.6)), 0.28)):
        tube('kora', fork, fork + v, r + 0.06, 6, caps=False, r2=r * 0.6)
    zc = 7.2
    blobs = [((0.0, 0.1, 0.55), 1.75, 'korona'), ((1.45, -0.35, -0.15), 1.45, 'korona_jasna'),
             ((-1.45, 0.15, -0.1), 1.5, 'korona'), ((0.2, 1.35, -0.05), 1.4, 'korona'),
             ((-0.15, -1.3, -0.1), 1.4, 'korona_jasna'), ((0.4, -0.2, 1.65), 1.2, 'korona_jasna')]
    SQ = 0.72
    centers = []
    for (dx, dy, dz), r, m in blobs:
        c = Vector((dx, dy, zc + dz))
        uvsphere(m, tuple(c), r, (1.0, 1.0, SQ), (0, 0, rng.uniform(0, 3)), 12, 7, lumpy=0.06)
        centers.append((c, r))

    def inside(p, skip):
        for c, r in centers:
            if c is skip:
                continue
            d = p - c
            if (d.x ** 2 + d.y ** 2) / r ** 2 + (d.z / SQ) ** 2 / r ** 2 < 1.0:
                return True
        return False

    fr = 0.3
    placed, tries = [], 0
    while len(placed) < 12 and tries < 2000:
        tries += 1
        c, r = rng.choice(centers)
        a = rng.uniform(0, 2 * math.pi)
        el = rng.uniform(-0.7, 0.35)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        surf = c + Vector((d.x * r, d.y * r, d.z * r * SQ))
        p = surf + d * (fr * 0.35)
        if inside(surf, c) or p.y > 1.2 and rng.random() < 0.7:
            continue
        if any((p - q).length < 1.05 for q in placed):
            continue
        placed.append(p)
    for k, p in enumerate(placed):
        sphere('owoce_cz' if k % 3 else 'owoce_po', tuple(p), fr, 0, (1, 1, 0.92), (jit(0.4), jit(0.4), jit(1)))
    for k, (x, y) in enumerate(((-1.6, -1.9), (1.9, -1.3), (-2.1, 0.6), (0.6, -2.3))):
        sphere('owoce_cz' if k % 2 else 'owoce_po', (x, y, SOD + 0.26), fr, 0, (1, 1, 0.9), (1.2, 0, jit(1)))
    basket(1.55, -2.0, SOD, 0.5, 0.5, 'owoce_cz', 5)
    for x, y in ((-2.8, 0.9), (2.6, 1.6), (1.6, 2.6), (-1.9, 2.6), (2.8, -0.6)):
        tuft('trawa', x, y, 0.75, 3)


def v3_grzadki():
    """Kitchen garden 10 x 8: wattle fence 1.2 high round the beds (opening at the front), two plank-edged beds
    (cabbages; carrots and leeks) with bean tripods, straw path, hoe and watering can; mulch 0.5 past the fence."""
    X, Y = 4.35, 3.35
    sod_box('sciolka', -X - 0.2 - MARGIN, X + 0.2 + MARGIN, -Y - 0.2 - MARGIN, Y + 0.2 + MARGIN, 0.35, rim='brud')
    H = 1.0          # withies to 1.12, stakes to ~1.2 over the mulch
    wattle((-X, -Y), (-1.0, -Y), h=H, rods=5)
    wattle((1.0, -Y), (X, -Y), h=H, rods=5)
    wattle((X, -Y), (X, Y), h=H, rods=5, first_stake=False)
    wattle((X, Y), (-X, Y), h=H, rods=5, first_stake=False)
    wattle((-X, Y), (-X, -Y), h=H, rods=5, first_stake=False, last_stake=False)
    bx('slomka', -0.9, 0.9, -Y + 0.05, Y - 0.25, SOD, SOD + 0.05, top=True)
    for xc in (-2.55, 2.55):
        bx('grzadka', xc - 1.3, xc + 1.3, -2.8, 2.8, SOD, SOD + 0.42)
        for sx in (-1, 1):
            beam('deski_ciemne', (xc + sx * 1.35, -2.85, SOD + 0.22), (xc + sx * 1.35, 2.85, SOD + 0.22), 0.12, 0.44)
        for sy in (-1, 1):
            beam('deski_ciemne', (xc - 1.35, sy * 2.85, SOD + 0.22), (xc + 1.35, sy * 2.85, SOD + 0.22), 0.12, 0.44)
    zt = SOD + 0.42
    for row, xx in enumerate((-3.15, -1.95)):
        for k in range(4):
            y = -2.15 + k * 1.4 + jit(0.08)
            sphere('kapusta' if (k + row) % 2 else 'liscv3', (xx, y, zt + 0.3), 0.5, 0, (1.1, 1.1, 0.7),
                   (0, 0, rng.uniform(0, 3)), lumpy=0.22)
    for xx in (1.9, 2.55, 3.2):
        for k in range(5):
            y = -2.3 + k * 1.15 + jit(0.08)
            if xx == 2.55:
                tuft('liscv3_jasny', xx, y, 1.0, 2, z=zt)
            else:
                tuft('liscv3_jasny' if k % 2 else 'liscv3', xx, y, 0.7, 2, z=zt)
                if k % 2 == 0:
                    box('marchew', (xx + 0.1, y - 0.1, zt + 0.03), (0.2, 0.2, 0.1), (0.3, 0.2, 0.4))
    for xc in (-2.55, 2.55):
        top = Vector((xc, 2.2, zt + 2.8))
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            b = Vector((xc + 0.8 * math.cos(a), 2.2 + 0.55 * math.sin(a), zt))
            tube('drewno_stare', b, top + Vector((0.1 * math.cos(a), 0.1 * math.sin(a), 0.2)), 0.06, 4, caps=False)
        for k, z in enumerate((0.9, 1.7, 2.4)):
            sphere('liscv3' if k % 2 else 'liscv3_jasny', (xc + jit(0.1), 2.2 + jit(0.1), zt + z), 0.6 - k * 0.12, 0,
                   (1, 1, 1.25), lumpy=0.2)
            if k < 2:
                bud('kwiaty_cz', (xc + 0.45, 2.0, zt + z + 0.1), 0.12)
    beam('drewno', (-0.4, Y - 0.25, SOD), (-0.15, Y - 0.15, SOD + 2.6), 0.11, 0.11)
    box('zelazo', (-0.42, Y - 0.38, SOD + 0.12), (0.45, 0.24, 0.06), (0.25, 0, 0))
    lathe('miedz', (0.45, -1.6, SOD + 0.05), [(0.32, 0), (0.34, 0.6), (0.18, 0.7)], 7, cap1=True)
    tube('miedz', (0.75, -1.6, SOD + 0.25), (1.2, -1.75, SOD + 0.75), 0.06, 4)
    for x, y in ((-4.7, -3.7), (4.7, 3.6), (4.7, -3.7), (-4.7, 3.6), (2.6, -3.75)):
        tuft('trawa', x, y, 0.6, 3)


def v3_kompost():
    """v1 slatted compost bin with a leaf heap and pitchfork, wicker leaf basket; mulch 0.5 past everything."""
    sod_box('sciolka', -3.15, 3.3, -2.8, 2.65, 0.4, rim='brud')
    W, D, H = 2.0, 1.75, 1.7
    with frame(xform((-0.5, 0.25, SOD))):
        for sx in (-1, 1):
            for sy in (-1, 1):
                post('belki', (sx * W, sy * D, 0), (sx * W, sy * D, H + 0.05), 0.26)
        for k in range(4):
            z = 0.12 + k * 0.42
            bx('drewno_stare', -W + 0.05, W - 0.05, D - 0.08, D + 0.06, z, z + 0.3)
            for sx in (-1, 1):
                bx('drewno_stare', sx * W - 0.07, sx * W + 0.07, -D + 0.05, D - 0.05, z + 0.05, z + 0.33)
            if k < 2:
                bx('deski_ciemne', -W + 0.05, W - 0.05, -D - 0.06, -D + 0.08, z, z + 0.3)
        sphere('liscie_br', (0, 0.1, 0.8), 1.8, 1, (1.05, 0.95, 0.55), lumpy=0.28)
        for k in range(7):
            a = 2 * math.pi * k / 7 + jit(0.3)
            sphere(('liscie_rd', 'liscv3_ciemny', 'liscie_br', 'darn_ciemna')[k % 4],
                   (0.95 * math.cos(a), 0.1 + 0.8 * math.sin(a), 1.25 + jit(0.1)), rng.uniform(0.45, 0.65), 0,
                   (1.2, 1.0, 0.45), (0, 0, rng.uniform(0, 3)), lumpy=0.3)
        sphere('liscie_br', (0.3, -1.6, 0.18), 0.75, 0, (1.4, 0.6, 0.3), lumpy=0.2)
        fb = Vector((0.6, -0.2, 1.05))
        ft = fb + Vector((0.55, 0.35, 2.4))
        beam('drewno', fb, ft, 0.11, 0.11)
        for k in range(3):
            beam('zelazo', fb + Vector(((k - 1) * 0.14, 0, 0)), fb + Vector(((k - 1) * 0.16, -0.05, -0.65)), 0.05, 0.05)
    lathe('wiklina', (1.95, -1.4, SOD), [(0.6, 0), (0.75, 1.0), (0.8, 1.05)], 8, cap0=True, cap1=False)
    for z in (0.3, 0.7):
        lathe('wiklina_ciemna', (1.95, -1.4, SOD), [(0.66 + z * 0.15, z), (0.68 + z * 0.15, z + 0.12)], 8, False, False)
    lathe('wiklina_ciemna', (1.95, -1.4, SOD), [(0.82, 0.98), (0.82, 1.12)], 8, False, False)
    sphere('liscie_rd', (1.95, -1.4, SOD + 1.0), 0.68, 0, (1, 1, 0.4), lumpy=0.2)
    for k in range(9):
        x, y = rng.uniform(-2.5, 2.6), rng.uniform(-2.3, -1.4)
        box(rng.choice(('liscie_br', 'liscie_rd')), (x, y, SOD + 0.02), (0.24, 0.17, 0.03), (0, 0, rng.uniform(0, 3)),
            bottom=False)
    for x, y in ((-2.8, -2.4), (2.9, 2.2), (2.95, 0.4)):
        tuft('trawa', x, y, 0.65, 3)


# ================================================================================================ MODELS v4
# v4 = v3 with the R11 critic fixes for "serious fantasy, not a cartoon": no stuck-on balls on the hedge (rough
# leafy grid instead), duller and darker greens, small apples, real wattle round the beds, a low dark compost heap,
# tall flowers in the planter, green sod (not dark mulch) under the hedge, the beds and the compost bin.
mat('zyw4', 'Grass', '#435B3E', 0.94)
mat('zyw4_jasny', 'Grass', '#58724D', 0.94)
mat('zyw4_ciemny', 'Grass', '#324530', 0.95)
mat('korona4', 'Grass', '#3F6432', 0.92)
mat('korona4_jasna', 'Grass', '#5A7E43', 0.92)
mat('korona4_spod', 'Grass', '#2E4727', 0.94)
mat('kompost4', 'Ground', '#3A2C20', 0.98)
mat('kompost4_j', 'Ground', '#4E3B2A', 0.98)
mat('ostrozka', 'SmoothPlastic', '#5E5A9A', 0.85)     # tall delphinium-like spikes
SMOOTH |= {'korona4', 'korona4_jasna', 'korona4_spod'}


def hedge4(x0, x1, w, z0, z1, ch, seed):
    """Clipped hedge with a rough leafy skin: profile grid every ~1 stud along x and ~0.65 up the sides, every inner
    grid vertex pushed randomly 0.15-0.25 along the surface normal, each quad split into four triangles round a
    centre vertex pushed out a little (leaf facets). Both ends (x0, x1) keep the same undisplaced planar profile, so
    modules join every 8 without a seam. The chamfered top edge wobbles +-0.2."""
    r = random.Random(seed)
    hw = w / 2
    zs = [z0 + (z1 - ch - z0) * t for t in (0.0, 0.18, 0.37, 0.56, 0.76, 1.0)]
    prof = [(-hw, z, (-1.0, 0.0)) for z in zs]
    prof += [(-hw + ch, z1, (-0.6, 0.8)), (-hw * 0.4, z1, (0.0, 1.0)), (0.0, z1, (0.0, 1.0)),
             (hw * 0.4, z1, (0.0, 1.0)), (hw - ch, z1, (0.6, 0.8))]
    prof += [(hw, z, (1.0, 0.0)) for z in reversed(zs)]
    P = len(prof)
    nx = int(round((x1 - x0) / 0.67))
    grid = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        col = []
        for j, (y, z, (ny_, nz_)) in enumerate(prof):
            p = Vector((x, y, z))
            if 0 < i < nx:
                p.x += r.uniform(-0.2, 0.2)
                if j in (0, P - 1):
                    p.y += ny_ * r.uniform(0.0, 0.12)          # foot: only outward a little
                else:
                    a = r.uniform(0.15, 0.25) * r.choice((-1, 1))
                    p += Vector((0, ny_, nz_)) * a
                    if nz_ != 0 and ny_ != 0:
                        p.z += r.uniform(-0.2, 0.2)             # uneven clipped edge
            col.append(p)
        grid.append(col)
    verts, faces = [], {}
    for col in grid:
        verts.extend(col)
    for i in range(nx):
        for j in range(P - 1):
            a, b, c, d = i * P + j, (i + 1) * P + j, (i + 1) * P + j + 1, i * P + j + 1
            ctr = (verts[a] + verts[b] + verts[c] + verts[d]) / 4
            n_ = Vector((0, prof[j][2][0] + prof[j + 1][2][0], prof[j][2][1] + prof[j + 1][2][1]))
            if n_.length > 0:
                n_.normalize()
            ctr += n_ * r.uniform(0.04, 0.16)
            verts.append(ctr)
            e = len(verts) - 1
            zc = (prof[j][1] + prof[j + 1][1]) / 2
            if zc < z0 + 0.6:
                m = 'zyw4_ciemny'
            elif zc > z1 - ch - 0.05:
                m = r.choice(('zyw4_jasny', 'zyw4_jasny', 'zyw4'))
            else:
                m = r.choice(('zyw4', 'zyw4', 'zyw4_jasny', 'zyw4_ciemny'))
            faces.setdefault(m, []).extend([[a, b, e], [b, c, e], [c, d, e], [d, a, e]])
    faces['zyw4'].extend([list(range(P))[::-1], [nx * P + j for j in range(P)]])
    for m, fl in faces.items():
        put(m, verts, fl)
    return r


def v4_zywoplot():
    """Clipped hedge, module 8 x 1.6 x 3, dull dark green in three tones, rough leafy skin (no balls), chamfered and
    uneven top edge; green sod 0.5 wider across than in v3. Ends planar and identical -> seamless rows."""
    sod_rect('darn', -4.0, 4.0, -1.7, 1.7, rim='darn_ciemna', wob=0.04)
    r = hedge4(-4.0, 4.0, 1.6, SOD, 3.0, 0.32, 4404)
    # leaf sprigs that break the clipped outline (small two-sided cards), kept 0.4 from the ends
    for k in range(98):
        x = r.uniform(-3.6, 3.6)
        side = r.choice((-1, 1))
        if k < 22:
            p = Vector((x, r.uniform(-0.6, 0.6), 3.0 - 0.02))
            dv = Vector((r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), 0.6))
        else:
            p = Vector((x, side * 0.92, r.uniform(0.9, 2.6)))
            dv = Vector((r.uniform(-0.3, 0.3), side * 1.0, r.uniform(0.0, 0.6)))
        dv.normalize()
        s = dv.cross(Vector((0, 0, 1)) if abs(dv.z) < 0.9 else Vector((1, 0, 0))).normalized() * 0.16
        tip = p + dv * r.uniform(0.22, 0.34)
        s2 = dv.cross(s).normalized() * 0.13
        put(r.choice(('zyw4', 'zyw4_jasny', 'zyw4_ciemny')), [p - s, p + s, tip, p - s2, p + s2],
            [[0, 1, 2], [2, 1, 0], [3, 4, 2], [2, 4, 3]])
    # woody stems at the foot, fallen leaves and grass on the sod
    for k in range(5):
        x = -3.2 + k * 1.6 + jit(0.2)
        for sy in (-1, 1):
            tube('kora', (x, sy * 0.88, SOD), (x + jit(0.12), sy * 0.8, SOD + 0.45), 0.07, 4, caps=False)
    for k in range(8):
        x, y = rng.uniform(-3.6, 3.6), rng.choice((-1, 1)) * rng.uniform(1.0, 1.3)
        box(rng.choice(('liscie_br', 'liscie_rd')), (x, y, SOD + 0.02), (0.22, 0.16, 0.03), (0, 0, rng.uniform(0, 3)),
            bottom=False)
    for k in range(6):
        tuft('trawa', rng.uniform(-3.4, 3.4), rng.choice((-1, 1)) * rng.uniform(0.95, 1.25), 0.55, 3)


def tall_flowers(cx, cy, z, n=6, h=1.7, R=0.5):
    """Hollyhock / delphinium clump: leafy base and tall stems ending in long coloured spikes with side blossoms."""
    sphere('liscv3', (cx, cy, z + 0.3), 0.85, 0, (1.0, 1.0, 0.6), lumpy=0.18)
    cols = ('ostrozka', 'kwiaty_cz', 'kwiaty_bi', 'ostrozka', 'roze', 'kwiaty_fi')
    for k in range(n):
        a = 2 * math.pi * k / n + jit(0.3)
        rr = R * rng.uniform(0.55, 1.0) if k else 0.0
        b = Vector((cx + rr * math.cos(a), cy + rr * math.sin(a), z + 0.3))
        hh = h * rng.uniform(0.85, 1.1)
        t = b + Vector((rr * 0.45 * math.cos(a) + jit(0.08), rr * 0.45 * math.sin(a) + jit(0.08), hh))
        beam('liscv3_ciemny', b, t - (t - b).normalized() * 0.55, 0.07, 0.07, ends=False)
        c = cols[k % len(cols)]
        beam(c, t - (t - b).normalized() * 0.7, t, 0.24, 0.24)
        for j in range(2):
            q = t - (t - b).normalized() * (0.25 + 0.3 * j)
            bud(c, tuple(q + Vector((0.14 * math.cos(a + j * 2), 0.14 * math.sin(a + j * 2), 0))), 0.11)
        bud('liscv3', tuple(b + (t - b) * 0.35 + Vector((0.12, 0, 0))), 0.16, 0.5)


def v4_klomb():
    """v3 flower bed; the planter is now planted with tall flowers (1.2-1.8 above its rim), so it reads as a planter,
    not a fountain."""
    sod('darn', 3.13, 3.13, 18, 0.02, rim='darn_ciemna')
    R = 2.2
    lathe('kamien_brud', (0, 0, SOD), [(R + 0.32, 0), (R + 0.3, 0.26), (R - 0.3, 0.26)], 14, cap0=False, cap1=False)
    lathe('grzadka', (0, 0, SOD), [(R - 0.25, 0.25), (R - 0.4, 0.5), (1.3, 0.62), (0.0, 0.66)], 12, cap0=False)
    nst = 17
    tones = ('kamien_b1', 'kamien_b2', 'kamien_b3')
    for k in range(nst):
        a = 2 * math.pi * k / nst + jit(0.04)
        s = rng.uniform(0.95, 1.08)
        stone(tones[k % 3], (R * math.cos(a), R * math.sin(a), SOD + 0.36), (s, 0.72, 0.5), rot_z=a + math.pi / 2,
              lumpy=0.08)
    zp = SOD + 0.55
    lathe('kamien_brud', (0, 0, zp), [(0.62, 0), (0.78, 0.18)], 10, cap0=False, cap1=False, a0=0.1)
    lathe('kamien_b1', (0, 0, zp), [(0.78, 0.18), (1.05, 0.5), (1.12, 0.62), (0.98, 0.66)], 10, cap0=False,
          cap1=False, a0=0.1)
    lathe('grzadka', (0, 0, zp), [(0.98, 0.6), (0.0, 0.66)], 10, cap0=False, cap1=False, a0=0.1)
    tall_flowers(0.0, 0.0, zp + 0.6, 8, 1.6, 0.85)
    for k in range(3):     # trailing greenery over the planter rim
        a = 2 * math.pi * k / 3 + 0.9
        sphere('liscv3_ciemny', (1.0 * math.cos(a), 1.0 * math.sin(a), zp + 0.58), 0.32, 0, (1.2, 1.0, 0.6),
               lumpy=0.2)
    cols = ['kwiaty_cz', 'kwiaty_zl', 'kwiaty_bi', 'kwiaty_fi']
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.15
        flower_clump(1.55 * math.cos(a), 1.55 * math.sin(a), SOD + 0.4, 0.85, cols[k % 4],
                     'liscv3' if k % 2 else 'liscv3_ciemny', 3)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 1.0
        sphere('mech', ((R + 0.28) * math.cos(a), (R + 0.28) * math.sin(a), SOD + 0.12), 0.3, 0, (1.2, 1.0, 0.35))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.5
        tuft('trawa', 2.75 * math.cos(a), 2.75 * math.sin(a), 0.6, 3)


def v4_drzewko():
    """v3 apple tree: trunk flared 40 % wider at the ground, crown two tones darker with a darker underside, 9 small
    apples (half the v3 size) in the crown and 3 in the grass, basket."""
    sod('darn', 3.3, 3.3, 16, 0.02, rim='darn_ciemna')
    sod('sciolka', 1.6, 1.55, 10, 0.05, h=SOD + 0.04, inset=0.08)
    base = Vector((0.0, 0.0, SOD))
    lathe('kora', tuple(base), [(1.05, 0), (0.78, 0.25), (0.56, 0.6), (0.43, 1.0)], 8, cap0=False, cap1=False)
    lathe('brud', tuple(base), [(1.08, -0.01), (0.96, 0.12)], 8, cap0=False, cap1=False)
    for k in range(4):     # root flares
        a = 2 * math.pi * k / 4 + 0.4
        beam('kora', base + Vector((0.4 * math.cos(a), 0.4 * math.sin(a), 0.35)),
             base + Vector((1.25 * math.cos(a), 1.25 * math.sin(a), 0.02)), 0.24, 0.16)
    pts = [base + Vector((0, 0, 0.95)), base + Vector((0.25, -0.05, 2.4)), base + Vector((0.1, 0.1, 4.0))]
    for a, b in zip(pts, pts[1:]):
        tube('kora', a, b, 0.43 if a.z < 2 else 0.4, 7, caps=False, r2=0.36)
    fork = pts[-1]
    for v, r in ((Vector((2.0, -0.4, 1.8)), 0.26), (Vector((-1.9, -0.1, 2.0)), 0.26), (Vector((0.3, 1.7, 2.2)), 0.24),
                 (Vector((0.2, -1.6, 2.3)), 0.22), (Vector((0.0, 0.0, 2.6)), 0.28)):
        tube('kora', fork, fork + v, r + 0.06, 6, caps=False, r2=r * 0.6)
    zc = 7.2
    blobs = [((0.0, 0.1, 0.55), 1.75, 'korona4'), ((1.45, -0.35, -0.15), 1.45, 'korona4_jasna'),
             ((-1.45, 0.15, -0.1), 1.5, 'korona4'), ((0.2, 1.35, -0.05), 1.4, 'korona4'),
             ((-0.15, -1.3, -0.1), 1.4, 'korona4_jasna'), ((0.4, -0.2, 1.65), 1.2, 'korona4_jasna')]
    SQ = 0.72
    centers = []
    for (dx, dy, dz), r, m in blobs:
        c = Vector((dx, dy, zc + dz))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=7, radius=r)
        sd = rng.uniform(0, 100)
        for vv in bm.verts:
            vv.co *= 1.0 + 0.06 * noise.noise(vv.co * (1.3 / r) + Vector((sd, 0, 0)))
        bmesh.ops.transform(bm, matrix=xform(tuple(c), (0, 0, rng.uniform(0, 3)), (1.0, 1.0, SQ)), verts=bm.verts)
        bm.verts.index_update()
        vs = [v.co.copy() for v in bm.verts]
        lo, hi = [], []
        for f in bm.faces:
            (lo if f.calc_center_median().z < c.z - r * SQ * 0.3 else hi).append([v.index for v in f.verts])
        bm.free()
        put('korona4_spod', vs, lo)
        put(m, vs, hi)
        centers.append((c, r))

    def inside(p, skip):
        for c, r in centers:
            if c is skip:
                continue
            d = p - c
            if (d.x ** 2 + d.y ** 2) / r ** 2 + (d.z / SQ) ** 2 / r ** 2 < 1.0:
                return True
        return False

    fr = 0.15
    placed, tries = [], 0
    while len(placed) < 9 and tries < 3000:
        tries += 1
        c, r = rng.choice(centers)
        a = rng.uniform(0, 2 * math.pi)
        el = rng.uniform(-0.6, 0.3)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        surf = c + Vector((d.x * r, d.y * r, d.z * r * SQ))
        p = surf + d * (fr * 0.3)
        if inside(surf, c) or p.y > 1.2 and rng.random() < 0.7:
            continue
        if any((p - q).length < 1.2 for q in placed):
            continue
        placed.append(p)
    for k, p in enumerate(placed):
        sphere('owoce_cz' if k % 3 else 'owoce_po', tuple(p), fr, 0, (1, 1, 0.92), (jit(0.4), jit(0.4), jit(1)))
    for k, (x, y) in enumerate(((-1.7, -1.9), (2.0, -1.2), (-2.2, 0.7))):
        sphere('owoce_cz' if k % 2 else 'owoce_po', (x, y, SOD + 0.14), fr, 0, (1, 1, 0.9), (1.2, 0, jit(1)))
    basket(1.55, -2.1, SOD, 0.5, 0.5, 'owoce_cz', 5)
    for x, y in ((-2.8, 0.9), (2.6, 1.6), (1.6, 2.6), (-1.9, 2.6), (2.8, -0.6)):
        tuft('trawa', x, y, 0.75, 3)


def wattle4(pts, h=1.2, step=1.0, rods=5, z=SOD, r_rod=0.1, skip_first=False):
    """Real woven wattle along a polyline: round stakes every ~step, `rods` withies that pass in front of one stake
    and behind the next (neighbouring withies in opposite phase), gaps between withies so it never reads as boards.
    Stakes rise ~0.08 over the top withy; no rails, nothing crosses a stake top."""
    stakes = []
    for a, b in zip(pts, pts[1:]):
        a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
        n = max(1, int(round((b - a).length / step)))
        for k in range(n + 1):
            p = a + (b - a) * (k / n)
            if stakes and (stakes[-1] - p).length < 1e-3:
                continue
            stakes.append(p)
    for k, c in enumerate(stakes):
        if skip_first and k == 0:
            continue
        cz = c + Vector((0, 0, z))
        tube('kora', cz - Vector((0, 0, 0.02)), cz + Vector((jit(0.04), jit(0.04), h + rng.uniform(-0.03, 0.05))),
             0.075, 4, r2=0.06)
    zs = [z + 0.2 + (h - 0.32) * b / (rods - 1) for b in range(rods)]
    for b, zc in enumerate(zs):
        for k in range(len(stakes) - 1):
            p0, p1 = stakes[k], stakes[k + 1]
            u = (p1 - p0).normalized()
            side = Vector((-u.y, u.x, 0))
            s0 = 0.12 if (k + b) % 2 == 0 else -0.12
            a = p0 - u * 0.06 + side * s0 + Vector((0, 0, zc + jit(0.03)))
            c = p1 + u * 0.06 - side * s0 + Vector((0, 0, zc + jit(0.03)))
            tube('wiklina' if (b + k) % 2 else 'wiklina_ciemna', a, c, r_rod, 3, caps=False)


def v4_grzadki():
    """Kitchen garden 10 x 8 on green sod: real wattle 1.2 high (stakes every 1, five woven withies, opening at the
    front), two beds of dark soil edged with half-buried logs, cabbages, carrots and leeks, bean tripods, straw path,
    hoe and watering can."""
    X, Y = 4.35, 3.35
    sod_box('darn', -X - 0.2 - MARGIN, X + 0.2 + MARGIN, -Y - 0.2 - MARGIN, Y + 0.2 + MARGIN, 0.35, rim='darn_ciemna')
    wattle4([(-1.0, -Y), (-X, -Y), (-X, Y), (X, Y), (X, -Y), (1.0, -Y)], step=1.05)
    bx('slomka', -0.9, 0.9, -Y + 0.05, Y - 0.25, SOD, SOD + 0.05, top=True)
    zt = SOD + 0.36
    for xc in (-2.55, 2.55):
        bx('grzadka', xc - 1.25, xc + 1.25, -2.75, 2.75, SOD, zt)
        for sx in (-1, 1):
            tube('kora', (xc + sx * 1.33, -2.95, SOD + 0.12), (xc + sx * 1.33, 2.95, SOD + 0.12), 0.17, 5, caps=False)
        for sy in (-1, 1):
            tube('kora', (xc - 1.45, sy * 2.83, SOD + 0.12), (xc + 1.45, sy * 2.83, SOD + 0.12), 0.16, 5)
    for row, xx in enumerate((-3.15, -1.95)):
        for k in range(4):
            y = -2.15 + k * 1.4 + jit(0.08)
            sphere('kapusta' if (k + row) % 2 else 'liscv3', (xx, y, zt + 0.28), 0.5, 0, (1.1, 1.1, 0.7),
                   (0, 0, rng.uniform(0, 3)), lumpy=0.22)
    for xx in (1.9, 2.55, 3.2):
        for k in range(5):
            y = -2.3 + k * 1.15 + jit(0.08)
            if xx == 2.55:
                tuft('liscv3', xx, y, 1.0, 2, z=zt)
            else:
                tuft('liscv3_jasny' if k % 2 else 'liscv3', xx, y, 0.7, 2, z=zt)
                if k % 2 == 0:
                    box('marchew', (xx + 0.1, y - 0.1, zt + 0.03), (0.2, 0.2, 0.1), (0.3, 0.2, 0.4))
    for xc in (-2.55, 2.55):
        top = Vector((xc, 2.2, zt + 2.8))
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            b = Vector((xc + 0.8 * math.cos(a), 2.2 + 0.55 * math.sin(a), zt))
            tube('drewno_stare', b, top + Vector((0.1 * math.cos(a), 0.1 * math.sin(a), 0.2)), 0.06, 4, caps=False)
        for k, z in enumerate((0.9, 1.7, 2.4)):
            sphere('liscv3' if k % 2 else 'liscv3_ciemny', (xc + jit(0.1), 2.2 + jit(0.1), zt + z), 0.6 - k * 0.12, 0,
                   (1, 1, 1.25), lumpy=0.2)
            if k < 2:
                bud('kwiaty_cz', (xc + 0.45, 2.0, zt + z + 0.1), 0.12)
    beam('drewno', (-0.4, Y - 0.35, SOD), (-0.15, Y - 0.25, SOD + 2.6), 0.11, 0.11)
    box('zelazo', (-0.42, Y - 0.48, SOD + 0.12), (0.45, 0.24, 0.06), (0.25, 0, 0))
    lathe('miedz', (0.45, -1.6, SOD + 0.05), [(0.32, 0), (0.34, 0.6), (0.18, 0.7)], 7, cap1=True)
    tube('miedz', (0.75, -1.6, SOD + 0.25), (1.2, -1.75, SOD + 0.75), 0.06, 4)
    for x, y in ((-4.7, -3.7), (4.7, 3.6), (4.7, -3.7), (-4.7, 3.6), (2.6, -3.75)):
        tuft('trawa', x, y, 0.6, 3)


def v4_kompost():
    """v3 slatted compost bin on green sod with a low heap in two dark browns and flat rust leaves on top, pitchfork,
    wicker leaf basket."""
    sod_box('darn', -3.15, 3.3, -2.8, 2.65, 0.4, rim='darn_ciemna')
    W, D, H = 2.0, 1.75, 1.7
    with frame(xform((-0.5, 0.25, SOD))):
        for sx in (-1, 1):
            for sy in (-1, 1):
                post('belki', (sx * W, sy * D, 0), (sx * W, sy * D, H + 0.05), 0.26)
        for k in range(4):
            z = 0.12 + k * 0.42
            bx('drewno_stare', -W + 0.05, W - 0.05, D - 0.08, D + 0.06, z, z + 0.3)
            for sx in (-1, 1):
                bx('drewno_stare', sx * W - 0.07, sx * W + 0.07, -D + 0.05, D - 0.05, z + 0.05, z + 0.33)
            if k < 2:
                bx('deski_ciemne', -W + 0.05, W - 0.05, -D - 0.06, -D + 0.08, z, z + 0.3)
        lathe('kompost4', (0, 0.1, 0.0), [(1.62, 0.0), (1.45, 0.42), (1.05, 0.8), (0.5, 1.02), (0.0, 1.08)], 10,
              cap0=False)     # low heap, top ~1.1 (bins sides 1.7)
        for k in range(6):
            a = 2 * math.pi * k / 6 + jit(0.3)
            sphere('kompost4_j' if k % 2 else 'kompost4', (0.9 * math.cos(a), 0.1 + 0.75 * math.sin(a), 0.85 + jit(0.08)),
                   rng.uniform(0.45, 0.6), 0, (1.2, 1.0, 0.35), (0, 0, rng.uniform(0, 3)), lumpy=0.3)
        for k in range(14):     # flat rust leaves on the heap
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0.0, 1.2)
            x, y = rr * math.cos(a), 0.1 + rr * 0.85 * math.sin(a)
            zz = 1.08 * math.sqrt(max(0.0, 1 - (rr / 1.62) ** 2)) + 0.03
            box(rng.choice(('liscie_rd', 'liscie_rd', 'liscie_br')), (x, y, zz), (0.3, 0.2, 0.03),
                (jit(0.25), jit(0.25), rng.uniform(0, 3)), bottom=False)
        sphere('kompost4_j', (0.3, -1.6, 0.14), 0.7, 0, (1.4, 0.6, 0.25), lumpy=0.2)
        fb = Vector((0.6, -0.2, 0.85))
        ft = fb + Vector((0.55, 0.35, 2.4))
        beam('drewno', fb, ft, 0.11, 0.11)
        for k in range(3):
            beam('zelazo', fb + Vector(((k - 1) * 0.14, 0, 0)), fb + Vector(((k - 1) * 0.16, -0.05, -0.6)), 0.05, 0.05)
    lathe('wiklina', (1.95, -1.4, SOD), [(0.6, 0), (0.75, 1.0), (0.8, 1.05)], 8, cap0=True, cap1=False)
    for z in (0.3, 0.7):
        lathe('wiklina_ciemna', (1.95, -1.4, SOD), [(0.66 + z * 0.15, z), (0.68 + z * 0.15, z + 0.12)], 8, False, False)
    lathe('wiklina_ciemna', (1.95, -1.4, SOD), [(0.82, 0.98), (0.82, 1.12)], 8, False, False)
    sphere('liscie_rd', (1.95, -1.4, SOD + 1.0), 0.68, 0, (1, 1, 0.4), lumpy=0.2)
    for k in range(9):
        x, y = rng.uniform(-2.5, 2.6), rng.uniform(-2.3, -1.4)
        box(rng.choice(('liscie_br', 'liscie_rd')), (x, y, SOD + 0.02), (0.24, 0.17, 0.03), (0, 0, rng.uniform(0, 3)),
            bottom=False)
    for x, y in ((-2.8, -2.4), (2.9, 2.2), (2.95, 0.4), (-2.9, 2.3)):
        tuft('trawa', x, y, 0.65, 3)


# ================================================================================================ MODELS v5
# v5 = v4 with the R11 critic fixes of v4: irregular olive sod chamfered to 0 over its outer 0.5 with grass tufts on
# the rim (no flat "token" with a vertical edge), calm clipped hedge (flat top, lighter top, ~700 tris), flower bed with
# real stems and flat flowers in a taller planter, wider-than-tall uneven apple crown on a crooked trunk, a true woven
# willow fence round the beds with the hoe leaning on it, pergola leaves in the new duller greens.
mat('darn5', 'Grass', '#4B5632', 0.97)             # olive, ~15 % darker than v4 'darn'
mat('darn5_brzeg', 'Grass', '#3E4729', 0.98)       # the chamfer
mat('trawa5', 'Grass', '#5A6638', 0.95)
mat('zyw5_d', 'Grass', '#34482F', 0.95)            # hedge / foliage tones, bottom -> top
mat('zyw5_m', 'Grass', '#3F5636', 0.94)
mat('zyw5_l1', 'Grass', '#4A633F', 0.94)
mat('zyw5_l2', 'Grass', '#567148', 0.93)
mat('kamien_c1', 'Slate', '#B3AA99', 0.87)         # curb stones one tone lighter than v4
mat('kamien_c2', 'Slate', '#A0988A', 0.87)
mat('kamien_c3', 'Slate', '#C3BAA8', 0.86)
mat('kwiat_roz', 'SmoothPlastic', '#C27486', 0.85)
mat('kwiat_bordo', 'SmoothPlastic', '#6F2436', 0.85)
mat('wiklina5', 'Fabric', '#8A7352', 0.95)         # peeled willow withies (lighter than the stakes)
mat('wiklina5_c', 'Fabric', '#6E5A40', 0.95)
GREEN5 = {'liscv3': 'zyw5_m', 'liscv3_jasny': 'zyw5_l1', 'liscv3_ciemny': 'zyw5_d', 'lisc': 'zyw5_m', 'trawa': None}


@contextmanager
def remap(d):
    old = dict(REMAP)
    REMAP.update(d)
    try:
        yield
    finally:
        REMAP.clear()
        REMAP.update(old)


@slab
def _sod5_ring(pts, dirs, inset, h):
    n = len(pts)
    base = [Vector((p.x, p.y, 0.0)) for p in pts]
    top = [Vector((p.x - d.x * inset, p.y - d.y * inset, h)) for p, d in zip(pts, dirs)]
    put('darn5', top, [list(range(n))])
    put('darn5_brzeg', base + top, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])


def sod5(rx, ry, cx=0.0, cy=0.0, n=12, square=0.0, dev=(0.3, 0.45), inset=0.5, h=SOD, tufts=8):
    """Irregular olive sod: n outline points, each pushed in or out by 0.3-0.45 from the (rounded) rx x ry outline,
    the edge sloping from z = h down to 0 over the outer `inset` (no vertical rim), grass tufts on the slope."""
    pts, dirs = [], []
    sgn = 1
    for i in range(n):
        a = 2 * math.pi * i / n + jit(0.05)
        c, s_ = math.cos(a), math.sin(a)
        if square > 0:
            e = 2.0 / (2.0 + 6.0 * square)
            c = math.copysign(abs(c) ** e, c)
            s_ = math.copysign(abs(s_) ** e, s_)
        p = Vector((rx * c, ry * s_, 0.0))
        d = Vector((p.x / rx ** 2, p.y / ry ** 2, 0.0)).normalized()       # outline normal (ellipse approx.)
        sgn = -sgn if rng.random() < 0.75 else sgn
        p = p + d * (sgn * rng.uniform(*dev))
        pts.append(p + Vector((cx, cy, 0)))
        dirs.append(d)
    _sod5_ring(pts, dirs, inset, h)
    idx = sorted(rng.sample(range(n), min(tufts, n)))
    for i in idx:
        t = rng.uniform(0.0, 0.6)
        p = pts[i].lerp(pts[(i + 1) % n], t) - dirs[i] * 0.22
        tuft('trawa5', p.x, p.y, rng.uniform(0.45, 0.7), 3, z=h * 0.5)


@slab
def _sod5_strip(front, back, inset, h):
    n = len(front)
    bf = [Vector((x, y, 0)) for x, y in front]
    tf = [Vector((x, y + inset, h)) for x, y in front]
    bb = [Vector((x, y, 0)) for x, y in back]
    tb = [Vector((x, y - inset, h)) for x, y in back]
    put('darn5', tf + tb, [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)])
    put('darn5_brzeg', bf + tf, [[i + 1, i, n + i, n + i + 1] for i in range(n - 1)])
    put('darn5_brzeg', bb + tb, [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)])


def sod5_strip(x0, x1, yb, nside=6, dev=(0.3, 0.45), inset=0.5, h=SOD, tufts=8):
    """Hedge sod: across the module it is the same chamfered irregular edge; the ends x0 / x1 are flat and identical
    (y = +-yb exactly) so modules join every 8 without a step."""
    front, back = [], []
    for i in range(nside + 1):
        x = x0 + (x1 - x0) * i / nside
        end = i in (0, nside)
        df = 0.0 if end else (1 if i % 2 else -1) * rng.uniform(*dev)
        db = 0.0 if end else (-1 if i % 2 else 1) * rng.uniform(*dev)
        front.append((x, -yb - df))
        back.append((x, yb + db))
    _sod5_strip(front, back, inset, h)
    for k in range(tufts):
        side = front if k % 2 else back
        i = 1 + (k // 2) % (nside - 1)
        x = side[i][0] + jit(0.3)
        y = side[i][1] + (0.22 if side is front else -0.22)
        tuft('trawa5', x, y, rng.uniform(0.45, 0.65), 3, z=h * 0.5)


def hedge5(x0, x1, w, z0, z1, ch, seed, nx=12):
    """Clipped hedge: grid every ~0.67 along x, five rows up each side, chamfered top edges and a flat top. Inner
    vertices move at most 0.15 (x and along the normal); the top stays flat. Side cells are split into four
    triangles round a centre pushed out 0.02-0.1 (leaf facets), top cells into two. Tones by height: the top is two
    tones lighter than the foot. Both ends keep the same undisplaced profile -> seamless rows every 8."""
    r = random.Random(seed)
    hw = w / 2
    zs = [z0 + (z1 - ch - z0) * t for t in (0.0, 0.22, 0.46, 0.72, 1.0)]
    prof = [(-hw, z, (-1.0, 0.0)) for z in zs]
    prof += [(-hw + ch, z1, (0.0, 1.0)), (0.0, z1, (0.0, 1.0)), (hw - ch, z1, (0.0, 1.0))]
    prof += [(hw, z, (1.0, 0.0)) for z in reversed(zs)]
    P = len(prof)
    verts = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        for j, (y, z, (ny_, nz_)) in enumerate(prof):
            p = Vector((x, y, z))
            if 0 < i < nx:
                p.x += r.uniform(-0.12, 0.12)
                if nz_ == 0:
                    if j in (0, P - 1):
                        p.y += ny_ * r.uniform(0.0, 0.08)
                    else:
                        p.y += ny_ * r.uniform(-0.15, 0.15)
                else:
                    p.y += r.uniform(-0.06, 0.06)        # top edge line wobbles a little in plan, z stays flat
            verts.append(p)
    faces = {}
    tone = {0: 'zyw5_d', 1: 'zyw5_m', 2: 'zyw5_l1', 3: 'zyw5_l1'}
    for i in range(nx):
        for j in range(P - 1):
            a, b, c, d = i * P + j, (i + 1) * P + j, (i + 1) * P + j + 1, i * P + j + 1
            ys = (prof[j][2][1], prof[j + 1][2][1])
            if ys == (1.0, 1.0):
                m = 'zyw5_l2'
                faces.setdefault(m, []).extend([[a, b, c], [a, c, d]])
                continue
            row = j if j < 5 else P - 2 - j
            if row >= 4:
                m = 'zyw5_l2'                                 # chamfer
            else:
                m = tone[row]
                if r.random() < 0.2 and row in (1, 2):
                    m = tone[row + 1]
            ctr = (verts[a] + verts[b] + verts[c] + verts[d]) / 4
            nn = Vector((0, prof[j][2][0] + prof[j + 1][2][0], prof[j][2][1] + prof[j + 1][2][1])).normalized()
            verts.append(ctr + nn * r.uniform(0.02, 0.1))
            e = len(verts) - 1
            faces.setdefault(m, []).extend([[a, b, e], [b, c, e], [c, d, e], [d, a, e]])
    faces.setdefault('zyw5_m', []).extend([list(range(P))[::-1], [nx * P + j for j in range(P)]])
    for m, fl in faces.items():
        put(m, verts, fl)
    return r


def v5_zywoplot():
    """Clipped hedge, module 8 x 1.6 x 3: flat top, chamfer 0.3, calm leafy skin (<= 0.15), foot dark -> top light;
    olive sod chamfered across, flat ends at +-4."""
    sod5_strip(-4.0, 4.0, 2.05)
    r = hedge5(-4.0, 4.0, 1.6, SOD, 3.0, 0.3, 5505)
    for k in range(5):
        x = -3.2 + k * 1.6 + jit(0.2)
        for sy in (-1, 1):
            tube('kora', (x, sy * 0.86, SOD), (x + jit(0.12), sy * 0.8, SOD + 0.4), 0.07, 4, caps=False)
    for k in range(6):
        x, y = rng.uniform(-3.6, 3.6), rng.choice((-1, 1)) * rng.uniform(0.95, 1.2)
        box(rng.choice(('liscie_br', 'liscie_rd')), (x, y, SOD + 0.02), (0.22, 0.16, 0.03), (0, 0, rng.uniform(0, 3)),
            bottom=False)


def flower5(c, nrm, r, col):
    """Flat five-petal flower facing nrm (star: 5 tips + 5 notches round a slightly raised centre), green calyx on the
    back."""
    nrm = Vector(nrm).normalized()
    u = nrm.cross(Vector((0, 0, 1)) if abs(nrm.z) < 0.95 else Vector((1, 0, 0))).normalized()
    v = nrm.cross(u)
    a0 = rng.uniform(0, 6.28)
    ring = []
    for k in range(10):
        a = a0 + math.pi * k / 5
        rr = r if k % 2 == 0 else r * 0.42
        ring.append(c + (u * math.cos(a) + v * math.sin(a)) * rr)
    put(col, [c + nrm * 0.04] + ring, [[0, 1 + k, 1 + (k + 1) % 10] for k in range(10)])
    back = [c - nrm * 0.1] + [c + (ring[2 * k] - c) * 0.55 - nrm * 0.02 for k in range(5)]
    put('zyw5_d', back, [[0, 1 + (k + 1) % 5, 1 + k] for k in range(5)])


def stem5(b, h, lean, cols, nf):
    """Tall flower stem (hollyhock-like) with nf flat flowers along its upper 45 % and two leaves at the foot."""
    mid = b + Vector((lean.x * 0.4, lean.y * 0.4, h * 0.5))
    t = b + Vector((lean.x, lean.y, h))
    tube('zyw5_d', b, mid, 0.065, 3, caps=False)
    tube('zyw5_d', mid, t, 0.055, 3, caps=False, r2=0.035)
    out = Vector((lean.x, lean.y, 0))
    out = out.normalized() if out.length > 1e-3 else Vector((1, 0, 0))
    for k in range(nf):
        f = 0.55 + 0.45 * k / max(1, nf - 1)
        p = b.lerp(mid, f * 2) if f < 0.5 else mid.lerp(t, (f - 0.5) * 2)
        a = 2.4 * k + rng.uniform(-0.3, 0.3)
        side = Vector((math.cos(a), math.sin(a), 0))
        dirv = (out * 0.6 + side * 0.7 + Vector((0, 0, 0.55))).normalized()
        flower5(p + dirv * 0.12, dirv, 0.34 - 0.03 * k, cols[k % len(cols)])
    for k in range(2):
        a = rng.uniform(0, 6.28)
        q = b + Vector((0, 0, 0.25 + 0.3 * k))
        d = Vector((math.cos(a), math.sin(a), 0.35)).normalized()
        s = d.cross(Vector((0, 0, 1))).normalized() * 0.13
        put('zyw5_l1', [q - s, q + s, q + d * 0.55], [[0, 1, 2], [2, 1, 0]])


def v5_klomb():
    """Flower bed 6 x 6: 19 light curb stones ~0.8, raised soil, a planter 0.5 taller than v4 with six tall stems
    (2-2.5) of flat pink and burgundy flowers, low clumps round it; irregular olive sod."""
    sod5(3.05, 3.05, n=13)
    R = 2.2
    with remap(GREEN5):
        lathe('kamien_brud', (0, 0, SOD), [(R + 0.3, 0), (R + 0.28, 0.24), (R - 0.3, 0.24)], 14, cap0=False,
              cap1=False)
        lathe('grzadka', (0, 0, SOD), [(R - 0.25, 0.23), (R - 0.4, 0.48), (1.2, 0.6), (0.0, 0.64)], 12, cap0=False)
        nst = 19
        tones = ('kamien_c1', 'kamien_c2', 'kamien_c3')
        for k in range(nst):
            a = 2 * math.pi * k / nst + jit(0.04)
            s = rng.uniform(0.92, 1.08)
            stone(tones[k % 3], (R * math.cos(a), R * math.sin(a), SOD + 0.3), (0.8 * s, 0.62, 0.42),
                  rot_z=a + math.pi / 2, lumpy=0.1)
        zp = SOD + 0.5
        lathe('kamien_brud', (0, 0, zp), [(0.62, 0), (0.7, 0.3)], 10, cap0=False, cap1=False, a0=0.1)
        lathe('kamien_c1', (0, 0, zp), [(0.7, 0.3), (0.8, 0.7), (1.02, 1.0), (1.1, 1.12), (0.96, 1.16)], 10,
              cap0=False, cap1=False, a0=0.1)
        lathe('grzadka', (0, 0, zp), [(0.96, 1.1), (0.0, 1.16)], 10, cap0=False, cap1=False, a0=0.1)
        zs = zp + 1.12
        sphere('zyw5_m', (0, 0, zs + 0.15), 0.7, 0, (1.0, 1.0, 0.5), lumpy=0.18)
        cols = (('kwiat_roz', 'kwiat_roz', 'kwiat_bordo'), ('kwiat_bordo', 'kwiat_roz'))
        ns = 6
        for k in range(ns):
            a = 2 * math.pi * k / ns + jit(0.25)
            rr = 0.0 if k == 0 else rng.uniform(0.35, 0.6)
            b = Vector((rr * math.cos(a), rr * math.sin(a), zs))
            lean = Vector((math.cos(a), math.sin(a), 0)) * (0.1 if k == 0 else rng.uniform(0.3, 0.45))
            stem5(b, rng.uniform(2.0, 2.5), lean, cols[k % 2], 4 + k % 3)
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.9
            sphere('zyw5_d', (0.95 * math.cos(a), 0.95 * math.sin(a), zp + 1.08), 0.3, 0, (1.2, 1.0, 0.6), lumpy=0.2)
        ccols = ['kwiat_roz', 'kwiaty_bi', 'kwiat_bordo', 'kwiaty_fi']
        for k in range(8):
            a = 2 * math.pi * k / 8 + 0.2
            flower_clump(1.55 * math.cos(a), 1.55 * math.sin(a), SOD + 0.38, 0.85, ccols[k % 4],
                         'liscv3' if k % 2 else 'liscv3_ciemny', 3)
        for k in range(3):
            a = 2 * math.pi * k / 3 + 1.0
            sphere('mech', ((R + 0.26) * math.cos(a), (R + 0.26) * math.sin(a), SOD + 0.1), 0.3, 0, (1.2, 1.0, 0.35))


def v5_pergola():
    """v3 pergola (timber frame, climbing roses, bench, Neon lantern) with the leaves in the v5 greens and the
    irregular olive sod."""
    sod5(4.35, 3.35, 0.0, -0.17, n=14, square=0.75)
    with remap({'darn': None, 'darn_ciemna': None, **GREEN5}):
        v3_pergola()


def v5_drzewko():
    """Apple tree ~10: crooked trunk (two kinks of 8-10 deg), a crown about 1.3x wider than tall from eight uneven
    blobs (two drooping side lobes, two top lumps off-centre), darker underside, small apples, basket."""
    sod5(3.35, 3.35, n=13)
    with remap(GREEN5):
        sod('sciolka', 1.55, 1.5, 10, 0.05, h=SOD + 0.04, inset=0.08)
    base = Vector((0.0, 0.0, SOD))
    lathe('kora', tuple(base), [(1.0, 0), (0.75, 0.25), (0.54, 0.6), (0.43, 1.0)], 8, cap0=False, cap1=False)
    lathe('brud', tuple(base), [(1.03, -0.01), (0.92, 0.12)], 8, cap0=False, cap1=False)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        beam('kora', base + Vector((0.4 * math.cos(a), 0.4 * math.sin(a), 0.35)),
             base + Vector((1.2 * math.cos(a), 1.2 * math.sin(a), 0.02)), 0.24, 0.16)
    pts = [base + Vector((0, 0, 0.95)), base + Vector((0.22, -0.06, 2.4)), base + Vector((0.0, 0.16, 3.9))]
    for a, b in zip(pts, pts[1:]):
        tube('kora', a, b, 0.43 if a.z < 2 else 0.39, 7, caps=False, r2=0.36)
    fork = pts[-1]
    for v, r in ((Vector((2.4, -0.9, 1.3)), 0.26), (Vector((-2.4, 0.4, 1.0)), 0.26), (Vector((0.5, 2.1, 1.3)), 0.24),
                 (Vector((-0.7, -2.0, 1.4)), 0.22), (Vector((-0.3, 0.1, 2.4)), 0.27)):
        tube('kora', fork, fork + v, r + 0.06, 6, caps=False, r2=r * 0.6)
    zc = 6.5
    blobs = [((0.1, 0.1, 0.6), 1.75, 'korona4'), ((2.05, -0.75, -0.15), 1.45, 'korona4_jasna'),
             ((-2.1, 0.45, -0.4), 1.4, 'korona4'), ((0.5, 1.95, -0.05), 1.4, 'korona4'),
             ((-0.75, -1.85, -0.1), 1.4, 'korona4_jasna'), ((0.85, -0.45, 1.55), 1.1, 'korona4_jasna'),
             ((-1.15, 1.0, 1.0), 1.05, 'korona4'), ((3.1, 0.75, -0.7), 0.9, 'korona4')]
    SQ = 0.93
    centers = []
    lo_z, hi_z, lo_x, hi_x, lo_y, hi_y = 1e9, -1e9, 1e9, -1e9, 1e9, -1e9
    for (dx, dy, dz), r, m in blobs:
        c = Vector((dx, dy, zc + dz))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=11, v_segments=7, radius=r)
        sd = rng.uniform(0, 100)
        for vv in bm.verts:
            vv.co *= 1.0 + 0.1 * noise.noise(vv.co * (1.3 / r) + Vector((sd, 0, 0)))
        bmesh.ops.transform(bm, matrix=xform(tuple(c), (jit(0.15), jit(0.15), rng.uniform(0, 3)),
                                             (1.0, rng.uniform(0.9, 1.05), SQ)), verts=bm.verts)
        bm.verts.index_update()
        vs = [v.co.copy() for v in bm.verts]
        for v in vs:
            lo_z, hi_z, lo_x, hi_x = min(lo_z, v.z), max(hi_z, v.z), min(lo_x, v.x), max(hi_x, v.x)
            lo_y, hi_y = min(lo_y, v.y), max(hi_y, v.y)
        lo, hi = [], []
        for f in bm.faces:
            (lo if f.calc_center_median().z < c.z - r * SQ * 0.3 else hi).append([v.index for v in f.verts])
        bm.free()
        put('korona4_spod', vs, lo)
        put(m, vs, hi)
        centers.append((c, r))
    print('  crown x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f  width/height %.2f' % (
        lo_x, hi_x, lo_y, hi_y, lo_z, hi_z, ((hi_x - lo_x) + (hi_y - lo_y)) / 2 / (hi_z - lo_z)))

    def inside(p, skip):
        for c, r in centers:
            if c is skip:
                continue
            d = p - c
            if (d.x ** 2 + d.y ** 2) / r ** 2 + (d.z / SQ) ** 2 / r ** 2 < 1.0:
                return True
        return False

    fr = 0.15
    placed, tries = [], 0
    while len(placed) < 9 and tries < 3000:
        tries += 1
        c, r = rng.choice(centers)
        a = rng.uniform(0, 2 * math.pi)
        el = rng.uniform(-0.6, 0.3)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        surf = c + Vector((d.x * r, d.y * r, d.z * r * SQ))
        p = surf + d * (fr * 0.3)
        if inside(surf, c) or p.y > 1.2 and rng.random() < 0.7:
            continue
        if any((p - q).length < 1.2 for q in placed):
            continue
        placed.append(p)
    for k, p in enumerate(placed):
        sphere('owoce_cz' if k % 3 else 'owoce_po', tuple(p), fr, 0, (1, 1, 0.92), (jit(0.4), jit(0.4), jit(1)))
    for k, (x, y) in enumerate(((-1.7, -1.9), (2.0, -1.2), (-2.2, 0.7))):
        sphere('owoce_cz' if k % 2 else 'owoce_po', (x, y, SOD + 0.14), fr, 0, (1, 1, 0.9), (1.2, 0, jit(1)))
    basket(1.55, -2.1, SOD, 0.5, 0.5, 'owoce_cz', 5)


def wattle5(pts, h=1.15, step=1.2, rods=9, z=SOD):
    """Woven willow fence: dark round stakes (pointed, rising ~0.25 over the weave) and thin light withies that pass
    in front of one stake and behind the next (neighbouring withies in opposite phase), small gaps between them.
    Each withy is a two-sided band 0.1 high (4 triangles per span), so nine fit the budget and read as a weave."""
    stakes = []
    for a, b in zip(pts, pts[1:]):
        a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
        n = max(1, int(round((b - a).length / step)))
        for k in range(n + 1):
            p = a + (b - a) * (k / n)
            if stakes and (stakes[-1] - p).length < 1e-3:
                continue
            stakes.append(p)
    zt = z + h
    for c in stakes:
        cz = c + Vector((0, 0, z))
        top = cz + Vector((jit(0.04), jit(0.04), h + 0.22 + rng.uniform(-0.04, 0.06)))
        tube('kora', cz - Vector((0, 0, 0.02)), top - Vector((0, 0, 0.12)), 0.075, 4, caps=False, r2=0.068)
        tube('kora', top - Vector((0, 0, 0.12)), top, 0.068, 4, caps=False, r2=0.0)
    zs = [z + 0.16 + (h - 0.22) * b / (rods - 1) for b in range(rods)]
    for b, zc in enumerate(zs):
        for k in range(len(stakes) - 1):
            p0, p1 = stakes[k], stakes[k + 1]
            u = (p1 - p0).normalized()
            side = Vector((-u.y, u.x, 0))
            s0 = 0.085 if (k + b) % 2 == 0 else -0.085
            a = p0 - u * 0.05 + side * s0 + Vector((0, 0, zc + jit(0.025)))
            c = p1 + u * 0.05 - side * s0 + Vector((0, 0, zc + jit(0.025)))
            hh = 0.05
            put('wiklina5' if (b + k) % 3 else 'wiklina5_c',
                [a - Vector((0, 0, hh)), c - Vector((0, 0, hh)), c + Vector((0, 0, hh)), a + Vector((0, 0, hh))],
                [[0, 1, 2, 3], [3, 2, 1, 0]])
    return zt


def v5_grzadki():
    """Kitchen garden 10 x 8: woven willow fence 1.15 high (pointed stakes every 1.2, six thin withies, opening at
    the front), two beds of dark soil edged with half-buried logs, cabbages, carrots and leeks, bean tripods, straw
    path, the hoe leaning diagonally on the back fence, watering can; irregular olive sod."""
    X, Y = 4.35, 3.35
    sod5(5.15, 4.15, n=14, square=0.75, tufts=10)
    zt = wattle5([(-1.0, -Y), (-X, -Y), (-X, Y), (X, Y), (X, -Y), (1.0, -Y)])
    with remap(GREEN5):
        bx('slomka', -0.9, 0.9, -Y + 0.05, Y - 0.25, SOD, SOD + 0.05, top=True)
        zb = SOD + 0.36
        for xc in (-2.55, 2.55):
            bx('grzadka', xc - 1.25, xc + 1.25, -2.75, 2.75, SOD, zb)
            for sx in (-1, 1):
                tube('kora', (xc + sx * 1.33, -2.95, SOD + 0.12), (xc + sx * 1.33, 2.95, SOD + 0.12), 0.17, 5,
                     caps=False)
            for sy in (-1, 1):
                tube('kora', (xc - 1.45, sy * 2.83, SOD + 0.12), (xc + 1.45, sy * 2.83, SOD + 0.12), 0.16, 5)
        for row, xx in enumerate((-3.15, -1.95)):
            for k in range(4):
                y = -2.15 + k * 1.4 + jit(0.08)
                sphere('kapusta' if (k + row) % 2 else 'liscv3', (xx, y, zb + 0.28), 0.5, 0, (1.1, 1.1, 0.7),
                       (0, 0, rng.uniform(0, 3)), lumpy=0.22)
        for xx in (1.9, 2.55, 3.2):
            for k in range(5):
                y = -2.3 + k * 1.15 + jit(0.08)
                if xx == 2.55:
                    tuft('liscv3', xx, y, 1.0, 2, z=zb)
                else:
                    tuft('liscv3_jasny' if k % 2 else 'liscv3', xx, y, 0.7, 2, z=zb)
                    if k % 2 == 0:
                        box('marchew', (xx + 0.1, y - 0.1, zb + 0.03), (0.2, 0.2, 0.1), (0.3, 0.2, 0.4))
        for xc in (-2.55, 2.55):
            top = Vector((xc, 2.2, zb + 2.8))
            for k in range(3):
                a = 2 * math.pi * k / 3 + 0.5
                b = Vector((xc + 0.8 * math.cos(a), 2.2 + 0.55 * math.sin(a), zb))
                tube('drewno_stare', b, top + Vector((0.1 * math.cos(a), 0.1 * math.sin(a), 0.2)), 0.06, 4,
                     caps=False)
            for k, z in enumerate((0.9, 1.7, 2.4)):
                sphere('liscv3' if k % 2 else 'liscv3_ciemny', (xc + jit(0.1), 2.2 + jit(0.1), zb + z),
                       0.6 - k * 0.12, 0, (1, 1, 1.25), lumpy=0.2)
                if k < 2:
                    bud('kwiaty_cz', (xc + 0.45, 2.0, zb + z + 0.1), 0.12)
        # hoe leaning diagonally on the inside of the back fence (blade on the straw path, handle tip on the weave)
        hb = Vector((-0.55, Y - 1.25, SOD + 0.12))
        ht = Vector((0.75, Y - 0.16, zt - 0.05))
        beam('drewno', hb, ht, 0.1, 0.1)
        box('zelazo', tuple(hb + Vector((-0.12, -0.12, -0.04))), (0.42, 0.06, 0.24), (0.0, 0.0, 0.7))
        lathe('miedz', (0.45, -1.6, SOD + 0.05), [(0.32, 0), (0.34, 0.6), (0.18, 0.7)], 7, cap1=True)
        tube('miedz', (0.75, -1.6, SOD + 0.25), (1.2, -1.75, SOD + 0.75), 0.06, 4)


def v5_kompost():
    """v4 compost bin on the irregular olive sod."""
    sod5(3.3, 2.85, 0.07, -0.07, n=13, square=0.5)
    with remap({'darn': None, 'darn_ciemna': None, **GREEN5}):
        v4_kompost()


MODELS = {
    '1': [('zywoplot', 'Żywopłot (moduł 8)', v1_zywoplot), ('klomb', 'Klomb w kamieniach', v1_klomb),
          ('pergola', 'Pergola z winoroślą', v1_pergola), ('drzewko', 'Jabłoń z podpórką', v1_drzewko),
          ('grzadki', 'Grządki w plecionce', v1_grzadki), ('kompost', 'Kompostownik', v1_kompost)],
    '2': [('zywoplot', 'Żywopłot na murku (moduł 8)', v2_zywoplot), ('klomb', 'Klomb z zegarem słonecznym', v2_klomb),
          ('pergola', 'Pergola różana', v2_pergola), ('drzewko', 'Grusza w kamiennym kręgu', v2_drzewko),
          ('grzadki', 'Ogród ziołowy w murkach', v2_grzadki), ('kompost', 'Kompost w murkach i kosz', v2_kompost)],
    '3': [('zywoplot', 'Żywopłot strzyżony (moduł 8)', v3_zywoplot), ('klomb', 'Klomb z kamienną donicą', v3_klomb),
          ('pergola', 'Pergola różana z latarenką', v3_pergola), ('drzewko', 'Jabłoń z owocami', v3_drzewko),
          ('grzadki', 'Grządki w plecionce', v3_grzadki), ('kompost', 'Kompostownik', v3_kompost)],
    '4': [('zywoplot', 'Żywopłot strzyżony (moduł 8)', v4_zywoplot), ('klomb', 'Klomb z donicą i malwami', v4_klomb),
          ('pergola', 'Pergola różana z latarenką', v3_pergola), ('drzewko', 'Jabłoń z owocami', v4_drzewko),
          ('grzadki', 'Grządki w plecionce', v4_grzadki), ('kompost', 'Kompostownik', v4_kompost)],
    '5': [('zywoplot', 'Żywopłot strzyżony (moduł 8)', v5_zywoplot), ('klomb', 'Klomb z donicą i malwami', v5_klomb),
          ('pergola', 'Pergola różana z latarenką', v5_pergola), ('drzewko', 'Jabłoń z owocami', v5_drzewko),
          ('grzadki', 'Grządki w plecionce z wikliny', v5_grzadki), ('kompost', 'Kompostownik', v5_kompost)],
}[VAR]

# courtyard layout for renders and the combined GLB (Blender x, y, yaw)
LAYOUT = {
    'zywoplot': [(-4.0, 12.0, 0.0), (-12.0, 12.0, 0.0), (4.0, 12.0, 0.0)],
    'pergola': (-11.0, 2.0, 0.0),
    'drzewko': (5.5, 4.5, 0.0),
    'klomb': (-2.0, -4.5, 0.0),
    'grzadki': (11.0, -5.5, 0.0),
    'kompost': (13.5, 10.5, 0.0),
}

for name, label, fn in MODELS:
    GRP[0] = name
    fn()

# ------------------------------------------------------------------------------------------------ objects
col_exp = bpy.data.collections.new('export')
scene.collection.children.link(col_exp)
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_ren)


def make_obj(name, m, vf, col):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in vf[0]], [], vf[1])
    me.materials.append(MATS[m])
    me.validate(clean_customdata=False)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = m in SMOOTH
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


PARENTS, OBJS, STATS = {}, {}, {}
for name, label, fn in MODELS:
    par = bpy.data.objects.new('ogr_' + name, None)
    par.empty_display_size = 2
    col_exp.objects.link(par)
    PARENTS[name] = par
    OBJS[name] = []
    for (g, m), vf in GEO.items():
        if g != name:
            continue
        ob = make_obj('ogr_%s_%s__%s' % (name, m, RBX[m]), m, vf, col_exp)
        ob.parent = par
        OBJS[name].append(ob)
    tris = sum(len(p.vertices) - 2 for ob in OBJS[name] for p in ob.data.polygons)
    mins = Vector((1e9, 1e9, 1e9))
    maxs = -mins
    for ob in OBJS[name]:
        for v in ob.data.vertices:
            mins = Vector(map(min, mins, v.co))
            maxs = Vector(map(max, maxs, v.co))
    STATS[name] = (tris, len(OBJS[name]), mins, maxs)
    flag = '' if tris <= LIMIT else '  <-- OVER'
    print('MODEL %-9s tris %5d meshes %2d  x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f%s' % (
        name, tris, len(OBJS[name]), mins.x, maxs.x, mins.y, maxs.y, mins.z, maxs.z, flag))
    if name in FOOT and name in SODB:
        f, b = FOOT[name], SODB[name]
        print('  ground footprint x %.2f..%.2f y %.2f..%.2f | slab x %.2f..%.2f y %.2f..%.2f | margin -x %.2f +x %.2f '
              '-y %.2f +y %.2f' % (*f, *b, f[0] - b[0], b[1] - f[1], f[2] - b[2], b[3] - f[3]))


def place(name, k=0):
    L = LAYOUT[name]
    if isinstance(L, list):
        L = L[k]
    return L


if EXPORT:
    # one GLB per model, pivot at the origin
    for name, label, fn in MODELS:
        par = PARENTS[name]
        par.location = (0, 0, 0)
        par.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            o.select_set(o == par or o.parent == par)
        out = os.path.join(OUT, '%s_%s.glb' % (VERSION, name))
        bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        print('GLB', out, os.path.getsize(out))
    # the whole set in the courtyard layout (one hedge module)
    for name, label, fn in MODELS:
        x, y, yaw = place(name)
        PARENTS[name].location = (x, y, 0)
        PARENTS[name].rotation_euler = (0, 0, yaw)
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        o.select_set(bool(o.users_collection) and o.users_collection[0] == col_exp)
    out = os.path.join(OUT, VERSION + '.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print('GLB', out, os.path.getsize(out))

# ================================================================================================ RENDER
if RENDERS:
    sc = scene
    sc.render.engine = 'CYCLES'          # Eevee needs EGL / a GPU, not available in the cloud container
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '4'))
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = float(arg('--expo', '1.05'))
    WARM = (1.0, 0.73, 0.43)

    # place the set; extra hedge modules are linked duplicates
    for name, label, fn in MODELS:
        x, y, yaw = place(name)
        PARENTS[name].location = (x, y, 0)
        PARENTS[name].rotation_euler = (0, 0, yaw)
    EXTRA = []
    for k in (1, 2):
        x, y, yaw = place('zywoplot', k)
        par = bpy.data.objects.new('ogr_zywoplot_dup%d' % k, None)
        col_ren.objects.link(par)
        par.location = (x, y, 0)
        for ob in OBJS['zywoplot']:
            d = bpy.data.objects.new(ob.name + '_d%d' % k, ob.data)
            col_ren.objects.link(d)
            d.parent = par
            EXTRA.append(d)
    bpy.context.view_layer.update()

    def link_ren(ob):
        col_ren.objects.link(ob)
        return ob

    def flat_mat(name, hexc, rough=0.95, emit=None, es=0.0):
        mm = bpy.data.materials.new(name)
        mm.use_nodes = True
        p = mm.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
        p.inputs['Roughness'].default_value = rough
        if emit:
            p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
            p.inputs['Emission Strength'].default_value = es
        return mm

    def mesh_from_bm(bm, mm, name='r'):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mm)
        return link_ren(bpy.data.objects.new(name, me))

    def smooth(a, b, x):
        t = min(1.0, max(0.0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)

    def terrain_h(x, y):
        far = smooth(60.0, 160.0, math.hypot(x, y * 1.2))
        return -0.03 + far * (16.0 + 12.0 * noise.noise(Vector((x * 0.015, y * 0.015, 3.0))))

    # terrain: bare trampled earth in the yard, grass further out (the slabs must hide the dirt)
    bm = bmesh.new()
    S_, N_ = 4.0, 100
    grid = {}
    for i in range(N_ + 1):
        for j in range(N_ + 1):
            x, y = (i - N_ / 2) * S_, (j - N_ / 2) * S_ + 30
            grid[i, j] = bm.verts.new((x, y, terrain_h(x, y)))
    for i in range(N_):
        for j in range(N_):
            bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    tm = bpy.data.materials.new('terrain')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.97
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    # mask: earth inside the courtyard rectangle
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs['X'], mx.inputs[0])
    my_ = nt.nodes.new('ShaderNodeMath'); my_.operation = 'SUBTRACT'
    nt.links.new(sep.outputs['Y'], my_.inputs[0]); my_.inputs[1].default_value = 4.0
    my = nt.nodes.new('ShaderNodeMath'); my.operation = 'ABSOLUTE'
    nt.links.new(my_.outputs[0], my.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.12
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mxs = nt.nodes.new('ShaderNodeMath'); mxs.operation = 'MULTIPLY'
    nt.links.new(mx.outputs[0], mxs.inputs[0]); mxs.inputs[1].default_value = 0.85
    mm_ = nt.nodes.new('ShaderNodeMath'); mm_.operation = 'MAXIMUM'
    nt.links.new(mxs.outputs[0], mm_.inputs[0]); nt.links.new(my.outputs[0], mm_.inputs[1])
    nadd = nt.nodes.new('ShaderNodeMath'); nadd.operation = 'MULTIPLY_ADD'
    nt.links.new(nz.outputs['Fac'], nadd.inputs[0]); nadd.inputs[1].default_value = 5.0
    nt.links.new(mm_.outputs[0], nadd.inputs[2])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    els = ramp.color_ramp.elements
    els.new(0.5)
    els.new(0.8)
    for e, (pos, col) in zip(els, ((0.0, '#5F5242'), (0.5, '#544838'), (0.8, '#3F6136'), (1.0, '#557A45'))):
        e.position = pos
        e.color = (*srgb(col), 1)
    mapr = nt.nodes.new('ShaderNodeMapRange')
    mapr.inputs['From Min'].default_value = 20.0
    mapr.inputs['From Max'].default_value = 30.0
    nt.links.new(nadd.outputs[0], mapr.inputs['Value'])
    nt.links.new(mapr.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    mesh_from_bm(bm, tm, 'terrain')

    # cobbled lane in front of the yard
    road = flat_mat('road', '#6F6C68', 0.95)
    bm = bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((120, 9.0, 0.1)), verts=r['verts'])
    bmesh.ops.translate(bm, vec=Vector((0, -16.0, 0.0)), verts=r['verts'])
    mesh_from_bm(bm, road, 'nbfront_road')

    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_stone = flat_mat('nb_stone', '#7E7C78')
    nb_roof = flat_mat('nb_roof', '#343B47', 0.85)
    nb_roof2 = flat_mat('nb_roof2', '#6E3B30', 0.85)
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 3.0)

    def neighbour(x, y, w, d, h, rot=0.0, roof2=False, tag='nbback'):
        bms = {k: bmesh.new() for k in ('w', 's', 'r', 'b', 'g')}

        def bxx(k, c, s):
            r = bmesh.ops.create_cube(bms[k], size=1.0)
            bmesh.ops.scale(bms[k], vec=Vector(s), verts=r['verts'])
            bmesh.ops.translate(bms[k], vec=Vector(c), verts=r['verts'])
        bxx('s', (0, 0, 2.5), (w + 0.3, d + 0.3, 5.0))
        bxx('w', (0, 0, (h + 5.0) / 2), (w, d, h - 5.0))
        bm_r = bms['r']
        v = [bm_r.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.4, h - 0.4), (w / 2 + 1, -d / 2 - 1.4, h - 0.4),
                                         (w / 2 + 1, d / 2 + 1.4, h - 0.4), (-w / 2 - 1, d / 2 + 1.4, h - 0.4),
                                         (-w / 2 - 1, 0, h + d * 0.8), (w / 2 + 1, 0, h + d * 0.8))]
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)):
            bm_r.faces.new([v[i] for i in f])
        for (yy, sg) in ((-d / 2, -1), (d / 2, 1)):
            for zz in (5.1, h * 0.6, h - 0.3):
                bxx('b', (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = int(w / 3.2)
            for k in range(n + 1):
                bxx('b', (-w / 2 + 0.2 + k * (w - 0.4) / n, yy + sg * 0.12, (h + 5) / 2), (0.45, 0.3, h - 5))
            for k in range(n):
                xx = -w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n
                for zz in (2.6, h * 0.6 + 2.4):
                    if rng.random() < 0.6:
                        bxx('g', (xx, yy + sg * 0.05, zz), (1.4, 0.2, 2.2))
        for k, mm in (('w', nb_wall), ('s', nb_stone), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam),
                      ('g', nb_win)):
            o_ = mesh_from_bm(bms[k], mm, tag)
            o_.location = (x, y, 0)
            o_.rotation_euler = (0, 0, rot)

    for k in range(6):
        neighbour(-36 + k * 14.5 + rng.uniform(-1, 1), 29 + rng.uniform(-1, 1), 12.5, 12, rng.uniform(13, 16), 0,
                  k % 2 == 0)
    neighbour(-30, -27, 12.5, 12, 17, 0, True, 'nbfront')
    neighbour(-14, -27, 12.5, 12, 15, 0, False, 'nbfront')
    neighbour(24, -27, 12.5, 12, 18, 0, True, 'nbfront')
    neighbour(-24, 2, 10, 14, 16, math.pi / 2, False, 'nbside')
    # town wall at the far right (the yards lie under the wall)
    wm = flat_mat('wall', '#8E8C88', 0.9)
    bm = bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((6, 70, 20)), verts=r['verts'])
    bmesh.ops.translate(bm, vec=Vector((27, 5, 10)), verts=r['verts'])
    for k in range(12):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((6.4, 2.6, 2.4)), verts=r['verts'])
        bmesh.ops.translate(bm, vec=Vector((27, -28 + k * 5.6, 21.2)), verts=r['verts'])
    mesh_from_bm(bm, wm, 'nbwall')

    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(70):
        x, y = rng.uniform(-170, 170), rng.uniform(75, 190)
        bm = bmesh.new()
        h = rng.uniform(12, 22)
        z = terrain_h(x, y) - 0.5
        for k in range(3):
            ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05,
                                        depth=h * 0.42)
            bmesh.ops.translate(bm, vec=Vector((x, y, z + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh_from_bm(bm, rng.choice(pine_m), 'pine')
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(12):
        a = math.radians(-110 + k * 20 + rng.uniform(-6, 6))
        dd = rng.uniform(400, 540)
        x, y = dd * math.sin(a), dd * math.cos(a)
        h = rng.uniform(230, 380)
        for (mm, r0, dz, cap, hh) in ((peak_m, h * 0.85, h / 2 - 30, False, h),
                                      (snow_m, h * 0.26, h - 30 - h * 0.15, True, h * 0.3)):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(bm, vec=Vector((x, y, dz)), verts=bm.verts)
            mesh_from_bm(bm, mm, 'peak')

    def light(kind, loc, energy, color, size=0.5, rot=None, name='L'):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        ld.color = color
        if kind == 'SUN':
            ld.angle = math.radians(3)
        else:
            ld.shadow_soft_size = size
        ob = link_ren(bpy.data.objects.new(name, ld))
        ob.location = loc
        if rot:
            ob.rotation_euler = rot
        return ob

    light('SUN', (0, 0, 60), 2.0, (1.0, 0.667, 0.47), rot=(math.radians(74), 0, math.radians(-55)))
    light('SUN', (0, 0, 60), 1.1, (0.55, 0.62, 0.85), rot=(math.radians(35), 0, math.radians(160)))
    # warm spill from the lit windows of the back row onto the yard (render only, stands in for Roblox bloom)
    for k in range(3):
        light('POINT', (-22 + k * 14.5, 21.0, 3.5), 380, WARM, 1.5, name='nbback_spill')

    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    wn = world.node_tree
    bg = wn.nodes['Background']
    tcw = wn.nodes.new('ShaderNodeTexCoord')
    sepw = wn.nodes.new('ShaderNodeSeparateXYZ')
    wn.links.new(tcw.outputs['Generated'], sepw.inputs['Vector'])
    rampw = wn.nodes.new('ShaderNodeValToRGB')
    rampw.color_ramp.elements[0].position = 0.0
    rampw.color_ramp.elements[0].color = (*srgb('#3A4A6A'), 1)
    rampw.color_ramp.elements[1].position = 0.45
    rampw.color_ramp.elements[1].color = (*srgb('#1A2236'), 1)
    el = rampw.color_ramp.elements.new(0.08)
    el.color = (*srgb('#4A5878'), 1)
    wn.links.new(sepw.outputs['Z'], rampw.inputs['Fac'])
    wn.links.new(rampw.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0

    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    scene.collection.objects.link(cam)
    sc.camera = cam

    def aim(loc, target, lens, ortho=None):
        cam.location = loc
        d = Vector(target) - Vector(loc)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        cam_d.clip_start = 0.1
        cam_d.clip_end = 3000
        if ortho:
            cam_d.type = 'ORTHO'
            cam_d.ortho_scale = ortho
        else:
            cam_d.type = 'PERSP'

    def vis(only=None, hide_tags=()):
        for n, obs in OBJS.items():
            for ob in obs:
                ob.hide_render = only is not None and n != only
        for ob in EXTRA:
            ob.hide_render = only is not None
        for ob in col_ren.objects:
            for t in ('nbfront', 'nbback', 'nbside', 'nbwall'):
                if ob.name.startswith(t):
                    ob.hide_render = t in hide_tags
                    ob.visible_shadow = False      # backdrop only: never darkens the set

    SHOTS = {
        '1': dict(loc=(13.5, -26.5, 9.5), target=(0.0, 2.0, 3.2), lens=22, hide=('nbfront',)),
        '2': dict(loc=(-19.0, 27.0, 13.0), target=(1.0, 1.0, 1.5), lens=24, hide=('nbback', 'nbside', 'nbwall')),
    }
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    for s in RENDERS:
        if s not in SHOTS:
            continue
        sh = SHOTS[s]
        vis(None, sh['hide'])
        sc.render.resolution_x, sc.render.resolution_y = 1280, 800
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
    if 'cells' in RENDERS:
        os.makedirs(os.path.join(HERE, 'cells'), exist_ok=True)
        sc.render.resolution_x, sc.render.resolution_y = 640, 600
        for name, label, fn in MODELS:
            vis(name, ('nbfront', 'nbside', 'nbwall'))
            x, y, yaw = place(name)
            tris, nm, mins, maxs = STATS[name]
            hz = maxs.z
            span = max(maxs.x - mins.x, maxs.y - mins.y)
            tgt = Vector((x, y, min(hz * 0.4, 3.6)))
            dist = 7.5 + span * 0.75 + max(0.0, hz - 5.0) * 0.8
            loc = tgt + Vector((dist * 0.5, -dist * 0.866, 0)) + Vector((0, 0, dist * 0.48))
            aim(tuple(loc), tuple(tgt), 35)
            sc.render.filepath = os.path.join(HERE, 'cells', '%s_%s.png' % (VERSION, name))
            bpy.ops.render.render(write_still=True)
            print('RENDER', sc.render.filepath)
if '--breakdown' in argv:
    for n, obs in OBJS.items():
        print(n, sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name.split('_', 2)[2]) for o in obs),
                        reverse=True)[:7])
