"""Meble ulic (miasto.meble-ulic, R13): street furniture of Vaelthorn, seven separate models per version.

Brief R13 point 2: signpost for a crossroads (3-4 arrow boards in different directions, on different heights and at
different angles, never two boards on one height on opposite sides = a cross; a roof or a lantern on top), town well
with a stone curb and a roof, horse trough, stone bench, round poster column, rain-barrel stand, peddler's cart.
Each <= 1500 triangles (signpost <= 800). Prefix `mbl`.

v1 "rzemieslniczy": dark old timber, red-brown tile, rough stone blocks (the ordinary streets).
v2 "patrycjuszowski": dressed grey stone, wrought iron, slate and dark blue paint (the market and the rich quarter).

1 Blender unit = 1 stud, Z up, front = -Y; each model's origin = centre of the base at ground (threshold) level.
GLB exported Y up (Blender (x, y, z) -> GLB (x, z, -y)), one GLB per model: `vN_<model>.glb`, root empty
`city_street_<model>_0N`, child meshes `mbl_<model>_<material>__<RobloxMaterial>` (one mesh per material).

    python3 art/zespol/miasto/meble-ulic/build.py --variant 1|2 [--render 1,2,3,cells] [--samples 24] [--no-glb]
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
V2 = VAR == '2'
FIX = VAR == '3'          # v3 = v1 + the critic's small fixes (same idea, same element names as v1)
BASE = '1' if FIX else VAR
RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '24'))
VERSION = 'v' + VAR
BEAMS_OK = '--beams-ok' in argv     # beams right side out (R26)
OUT = arg('--out', HERE)
EXPORT = '--no-glb' not in argv
rng = random.Random(1300 + int(BASE))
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


# STYL C palette (docs/wyglad/STYL.md); warm accents only in the lanterns, flowers and a few poster / fruit spots
mat('belki', 'Wood', '#3B2A1F', 0.82)
mat('drewno', 'Wood', '#56402F', 0.86)
mat('drewno_stare', 'Wood', '#615346', 0.9)        # weathered grey-brown
mat('deski', 'WoodPlanks', '#5C4433', 0.88)
mat('deski_ciemne', 'WoodPlanks', '#43332A', 0.9)
mat('farba', 'WoodPlanks', '#2F4652', 0.85)        # dark blue paint (shutters colour)
mat('farba_jasna', 'SmoothPlastic', '#C9BFA6', 0.9)  # pale painted field of the arrow boards
mat('dachowka', 'Slate', '#6E3B30', 0.86)          # red-brown tile (ordinary houses)
mat('dachowka_listwy', 'Slate', '#4F2B23', 0.88)    # tile strips = roof x0.72
mat('dach', 'Slate', '#343B47', 0.85)              # slate (patricians)
mat('dach_listwy', 'Slate', '#252A33', 0.88)
if FIX:   # v3: three worn shades (grey, brown-grey, greenish-grey), plinth = main shade x0.7
    mat('kamien', 'Slate', '#7E7A72', 0.9)
    mat('kamien_ciemny', 'Slate', '#58554F', 0.92)
    mat('kamien_jasny', 'Slate', '#8F8A7E', 0.88)
    mat('kamien_brudny', 'Slate', '#6B6459', 0.93)
    mat('zaciek', 'Slate', '#3A3631', 0.96)
else:
    mat('kamien', 'Slate', '#8E8C88', 0.88)
    mat('kamien_ciemny', 'Slate', '#5E5C59', 0.9)
    mat('kamien_jasny', 'Slate', '#A7A49D', 0.86)
    mat('kamien_brudny', 'Slate', '#75716B', 0.92)     # brown-grey stained stone
    mat('zaciek', 'Slate', '#46433F', 0.95)            # streaks and dark plinth bands
mat('tynk', 'Plaster', '#CFC7B6', 0.95)
mat('tynk_brudny', 'Plaster', '#9C937F', 0.96)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zelazo', 'Metal', '#2C2D33', 0.5, 0.75)
mat('plotno', 'Fabric', '#A89A7C', 0.98)
mat('plotno_pasy', 'Fabric', '#7A3A30', 0.98)
mat('papier', 'SmoothPlastic', '#E2D8BE', 0.95)
mat('papier_stary', 'SmoothPlastic', '#B3A486', 0.95)
mat('afisz_cz', 'SmoothPlastic', '#8A4A3C', 0.95)
mat('afisz_nieb', 'SmoothPlastic', '#3E5566', 0.95)
mat('afisz_zl', 'SmoothPlastic', '#B89A5A', 0.9)
mat('druk', 'SmoothPlastic', '#2A2622', 0.95)      # letters / ink
mat('lina', 'Fabric', '#7A6A52', 0.95)
mat('siano', 'Fabric', '#A08C55', 0.98)
mat('mech', 'Grass', '#4A5E34', 0.95)
mat('lisc', 'Grass', '#3F6136', 0.92)
mat('lisc_ciemny', 'Grass', '#2E4A2C', 0.92)
mat('kwiaty_cz', 'SmoothPlastic', '#B5524A', 0.85)
mat('kwiaty_zl', 'SmoothPlastic', '#D9B44A', 0.85)
mat('jablka', 'SmoothPlastic', '#9C4636', 0.7)
mat('kapusta', 'SmoothPlastic', '#6F8A4E', 0.85)
mat('glina', 'SmoothPlastic', '#8A5440', 0.9)
mat('szklo', 'Glass', '#3F5A4A', 0.15)
mat('woda', 'Glass', '#17585F', 0.1)
mat('brud', 'Wood', '#2E251D', 0.97)
mat('blotko', 'Mud', '#3E352B', 0.98)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 3.2)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}            # (model, material) -> [verts, faces]
CTX = [Matrix()]
GRP = ['misc']
LIGHTS = {}         # model -> local position of the optional PointLight (game adds it)
WOOD = {'belki', 'drewno', 'drewno_stare', 'deski', 'deski_ciemne'}
DIRT_H = 0.3


@contextmanager
def frame(M):
    CTX.append(CTX[-1] @ M)
    try:
        yield
    finally:
        CTX.pop()


def put(m, verts, faces):
    g = GEO.setdefault((GRP[0], m), [[], []])
    off = len(g[0])
    M = CTX[-1]
    g[0].extend(M @ Vector(v) for v in verts)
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


def _world_z(p):
    return (CTX[-1] @ Vector(p)).z


def _upright():
    return (CTX[-1].to_3x3() @ Vector((0, 0, 1))).z > 0.95


def box(m, loc, size, rot=(0, 0, 0), bottom=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm, recalc=bottom)


def bx(m, x0, x1, y0, y1, z0, z1, top=True, bottom=False, dirt=True):
    """Axis-aligned box by extents (no bottom face by default); wood touching the ground gets a dirt band."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    if top:
        f.append([4, 5, 6, 7])
    if bottom:
        f.append([3, 2, 1, 0])
    put(m, v, f)
    if dirt and m in WOOD and _upright() and _world_z((x0, y0, z0)) < 0.08 and z1 - z0 > DIRT_H + 0.05:
        e = 0.025
        bx('brud', x0 - e, x1 + e, y0 - e, y1 + e, z0, z0 + DIRT_H, top=False, dirt=False)


def quad8(m, pts, bottom=False):
    """Box from 8 corner points: bottom ring 0..3 CCW from above, top ring 4..7."""
    f = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]]
    if bottom:
        f.append([3, 2, 1, 0])
    put(m, pts, f)


def beam(m, p0, p1, w, d=None, up=(0, 0, 1), ends=True, dirt=True):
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
    if dirt and m in WOOD:
        a, b = (p0, p1) if _world_z(p0) <= _world_z(p1) else (p1, p0)
        wt = (CTX[-1].to_3x3() @ (b - a)).normalized()
        if _world_z(a) < 0.08 and wt.z > 0.5 and L > 0.5:
            e = a + (b - a).normalized() * min(L, DIRT_H / wt.z)
            beam('brud', a, e, w + 0.04, (d if d else w) + 0.04, up=up, ends=False, dirt=False)


def cyl(m, loc, r1, depth, segs=8, r2=None, rot=(0, 0, 0), caps=True, a0=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r1,
                          radius2=r1 if r2 is None else max(r2, 0.0), depth=depth)
    if r2 is not None and r2 <= 1e-4:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    if a0:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(a0, 3, 'Z'), verts=bm.verts)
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


def prism(m, pts2d, depth, loc, rot=(0, 0, 0), open_bottom=False, front=None, back=True):
    """2D polygon (x, z) extruded along y by depth, centred, then placed. open_bottom drops the side face of the
    first edge; front=<material> paints the -y face in another material."""
    bm = bmesh.new()
    fr = [bm.verts.new((x, -depth / 2, z)) for x, z in pts2d]
    bk = [bm.verts.new((x, depth / 2, z)) for x, z in pts2d]
    if front is None:
        bm.faces.new(fr)
    if back:
        bm.faces.new(bk[::-1])
    n = len(pts2d)
    for i in range(n):
        if open_bottom and i == 0:
            continue
        j = (i + 1) % n
        bm.faces.new((fr[i], fr[j], bk[j], bk[i]))
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)
    if front is not None:
        with frame(xform(loc, rot)):
            put(front, [(x, -depth / 2, z) for x, z in pts2d][::-1], [list(range(n))])


def jit(s=0.05):
    return rng.uniform(-s, s)


def stone(x, y, z, sx, sy, sz, yaw=0.0, m=None, top=True, jt=0.05):
    """Hand-cut stone block (full core, no bottom), top corners jittered so no edge is perfectly straight."""
    m = m or rng.choice(('kamien', 'kamien', 'kamien_brudny', 'kamien_jasny'))
    c, s_ = math.cos(yaw), math.sin(yaw)
    base = [(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)]
    pts = []
    for zz, j in ((z, 0.0), (z + sz, jt)):
        for (px, py) in base:
            px, py = px + jit(j), py + jit(j)
            pts.append((x + px * c - py * s_, y + px * s_ + py * c, zz + jit(j)))
    quad8(m, pts)


def ring_block(m, r0, r1, a0, a1, z0, z1, jt=0.03, bottom=False):
    """Curved stone block of a round curb, inner face included (full core)."""
    pts = []
    for zz, j in ((z0, 0.0), (z1, jt)):
        for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1)):
            rr = r + jit(j)
            pts.append((rr * math.cos(a), rr * math.sin(a), zz + jit(j)))
    quad8(m, pts, bottom)


def moss(x, y, z, s=0.4, flat=0.35):
    sphere('mech', (x, y, z), s, 0, (1.0, 1.0, flat), (0, 0, rng.uniform(0, 6)), lumpy=0.2)


def streak(p, n, w, h):
    """Dark rain streak: a thin quad on a stone face at p, facing n (horizontal), w wide, h long downwards."""
    p, n = Vector(p), Vector(n).normalized()
    t = Vector((-n.y, n.x, 0))
    o = p + n * 0.015
    put('zaciek', [o - t * w / 2, o + t * w / 2, o + t * w * 0.3 - Vector((0, 0, h)), o - t * w * 0.3 - Vector((0, 0, h))],
        [[0, 3, 2, 1]])


def tuft(m, x, y, h=0.7, n=3, z=0.0):
    for k in range(n):
        a = rng.uniform(0, math.pi)
        hh = h * rng.uniform(0.7, 1.2)
        lean = Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0))
        p0 = Vector((x - 0.12 * math.cos(a), y - 0.12 * math.sin(a), z))
        p1 = Vector((x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), z))
        p2 = Vector((x, y, z + hh)) + lean
        put(m, [p0, p1, p2], [[0, 1, 2], [2, 1, 0]])


def barrel(x, y, z, h=1.8, r=0.75, m='drewno', lid=True, hoops='zelazo', water=False, segs=9):
    prof = [(r * 0.84, 0), (r * 0.97, h * 0.3), (r, h * 0.5), (r * 0.97, h * 0.7), (r * 0.84, h)]
    lathe(m, (x, y, z), prof, segs, cap0=False, cap1=False)
    if lid:
        cyl('deski_ciemne', (x, y, z + h - 0.06), r * 0.8, 0.1, segs, caps=True)
    else:
        cyl('deski_ciemne', (x, y, z + h * 0.25), r * 0.9, 0.04, segs)      # inner bottom, no see-through
        if water:
            cyl('woda', (x, y, z + h - 0.2), r * 0.82, 0.02, segs)
    for t in (0.14, 0.86):
        rr = r * (0.84 + 0.16 * math.sin(math.pi * t)) + 0.04
        lathe(hoops, (x, y, z), [(rr, h * t - 0.07), (rr, h * t + 0.07)], segs, False, False)


def bucket(x, y, z, r=0.42, h=0.7, m='drewno', handle=True, tilt=(0, 0, 0), water=False):
    with frame(xform((x, y, z), tilt)):
        lathe(m, (0, 0, 0), [(r * 0.82, 0), (r, h)], 7, cap0=True, cap1=False)
        lathe('zelazo', (0, 0, 0), [(r * 0.92 + 0.03, h * 0.55), (r * 0.94 + 0.03, h * 0.65)], 7, False, False)
        if water:
            cyl('woda', (0, 0, h * 0.8), r * 0.92, 0.02, 7, caps=True)
        if handle:
            pts = [Vector((r * math.cos(a), 0, h + r * 0.9 * math.sin(a))) for a in (0, 0.8, 1.57, 2.35, 3.14)]
            for a_, b_ in zip(pts, pts[1:]):
                beam('zelazo', a_, b_, 0.05, 0.05, up=(0, 1, 0), dirt=False)


def crate(x, y, z, s=(1.4, 1.4, 1.0), yaw=0.0, m='deski', fill=None):
    """Open crate with two frame bands (no diagonal = no X)."""
    w, d, h = s
    with frame(xform((x, y, z), (0, 0, yaw))):
        bx(m, -w / 2, w / 2, -d / 2, d / 2, 0, h, top=fill is None)
        for zz in (0.12, h - 0.1):
            bx('belki', -w / 2 - 0.04, w / 2 + 0.04, -d / 2 - 0.04, d / 2 + 0.04, zz - 0.08, zz + 0.08, top=False,
               dirt=False)
        if fill:
            sphere(fill, (0, 0, h - 0.05), max(w, d) * 0.48, 1, (1.0, d / max(w, d), 0.38), lumpy=0.12)


def sack(x, y, z, s=1.0, m='plotno'):
    sphere(m, (x, y, z + 0.5 * s), 0.6 * s, 1, (1.0, 0.85, 0.9), (0, 0, rng.uniform(0, 6)), lumpy=0.08)
    cyl(m, (x, y, z + 1.1 * s), 0.2 * s, 0.35 * s, 5, r2=0.1 * s)
    cyl('lina', (x, y, z + 1.0 * s), 0.22 * s, 0.08 * s, 5, caps=False)


def wheel(c, axis, R=1.3, w=0.26, spokes=10, rim='drewno', segs=12):
    """Spoked wheel (10 spokes: no plus / X figure), axle along world x or y."""
    with frame(xform(c, (0, math.pi / 2, 0) if axis == 'x' else (math.pi / 2, 0, 0))):
        lathe(rim, (0, 0, 0), [(R - 0.22, -w / 2), (R, -w / 2), (R, w / 2), (R - 0.22, w / 2)], segs, closed=True)
        lathe('zelazo', (0, 0, 0), [(R + 0.03, -w / 2 - 0.02), (R + 0.03, w / 2 + 0.02)], segs, False, False)
        cyl('belki', (0, 0, 0), 0.26, 0.5, 7)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            beam(rim, (0.22 * math.cos(a), 0.22 * math.sin(a), 0), ((R - 0.18) * math.cos(a), (R - 0.18) * math.sin(a), 0),
                 0.11, 0.09, up=(0, 0, 1), ends=False, dirt=False)


def roof_gable(cx, cy, w, d, z0, rise, m='dachowka', ms='dachowka_listwy', over=0.4, thick=0.16, strips=3,
               along='x', ridge='belki'):
    """Two-slope roof with tile strips; ridge along x (or y); eaves at z0 (at the wall line), ridge at z0 + rise."""
    half = d / 2 if along == 'x' else w / 2
    span = (w if along == 'x' else d) + 2 * over
    L = math.hypot(half + over, rise * (half + over) / half)
    ang = math.atan2(rise, half)
    for s in (-1, 1):
        e_out = half + over        # slab centre: halfway from the ridge to the overhung eave
        if along == 'x':
            M = xform((cx, cy + s * (e_out / 2), z0 + rise - rise * (e_out / 2) / half), (-s * ang, 0, 0))
        else:
            M = xform((cx + s * (e_out / 2), cy, z0 + rise - rise * (e_out / 2) / half), (0, s * ang, 0))
        with frame(M):
            sz = (span, L, thick) if along == 'x' else (L, span, thick)
            box(m, (0, 0, 0), sz)
            for k in range(strips):
                t = -L / 2 + (k + 0.75) * L / (strips + 0.5)
                if along == 'x':
                    box(ms, (0, s * t, thick / 2 + 0.03), (span + 0.02, 0.12, 0.08), bottom=False)
                else:
                    box(ms, (-s * t, 0, thick / 2 + 0.03), (0.12, span + 0.02, 0.08), bottom=False)
    if ridge:
        if along == 'x':
            box(ridge, (cx, cy, z0 + rise + 0.08), (span + 0.06, 0.32, 0.24))
        else:
            box(ridge, (cx, cy, z0 + rise + 0.08), (0.32, span + 0.06, 0.24))


def lantern(x, y, z, s=1.0, cap='dachowka', finial=True):
    """Small lantern standing on a post top: iron base, 4 corner bars, warm Neon core, iron top, pyramid cap."""
    with frame(xform((x, y, z), (0, 0, 0), (s, s, s))):
        box('zelazo', (0, 0, 0.05), (0.78, 0.78, 0.1))
        box('okna', (0, 0, 0.5), (0.5, 0.5, 0.78), bottom=False)
        for i in (-1, 1):
            for j in (-1, 1):
                box('zelazo', (i * 0.3, j * 0.3, 0.5), (0.08, 0.08, 0.82), bottom=False)
        box('zelazo', (0, 0, 0.95), (0.8, 0.8, 0.1))
        cyl(cap, (0, 0, 1.25), 0.66, 0.5, 4, r2=0.0, a0=math.pi / 4)
        if finial:
            sphere('zelazo', (0, 0, 1.56), 0.11, 0)


# ================================================================================================ v1 MODELS


def v1_drogowskaz():
    """Leaning timber post on a rough stone foot, 4 arrow boards at 4 heights (never two on one height, never
    opposite), a lantern with a small tiled pyramid roof on top."""
    stone(0, 0, 0, 1.5, 1.5, 0.55, 0.2, 'kamien_ciemny', jt=0.07)
    stone(0.85, -0.55, 0, 0.7, 0.6, 0.35, 0.9, jt=0.06)
    stone(-0.7, 0.7, 0, 0.6, 0.55, 0.3, 0.4, 'kamien_brudny', jt=0.06)
    moss(-0.55, -0.6, 0.5, 0.32)
    # v3: the top right board is 1.05 higher, so its gap to the top left board is >= 2 board heights (no cross
    # reading from any side); the post grows by 1 stud to keep the lantern above it
    TOPZ = 8.0 if FIX else 7.0
    top = Vector((0.06 * TOPZ / 7, 0.04 * TOPZ / 7, TOPZ))
    beam('belki', (0, 0, 0.4), top, 0.5, 0.5)
    box('zelazo', (0.0, 0.0, 0.95), (0.56, 0.56, 0.16), bottom=False)
    box('zelazo', (0.05, 0.03, TOPZ - 0.4), (0.56, 0.56, 0.14), bottom=False)
    # boards: (height, yaw deg, length, pitch deg); adjacent heights differ by >= 100 deg, none opposite on a height
    BOARDS = [(7.15 if FIX else 6.1, 28, 3.1, 6), (5.15, 147, 2.8, -4), (4.2, 268, 2.5, 3), (3.25, 205, 2.2, -7)]
    for (zz, yaw, L, pitch) in BOARDS:
        with frame(xform((0.06 * zz / 7, 0.04 * zz / 7, zz), (0, -math.radians(pitch), math.radians(yaw)))):
            h, t = 0.66, 0.14
            pts = [(0.22, -h / 2), (L - 0.42, -h / 2), (L, 0.0), (L - 0.42, h / 2), (0.22, h / 2)]
            prism('deski_ciemne', pts, t, (0, 0, 0), (0, 0, 0))
            # pale painted field + ink letters on both faces
            inner = [(0.4, -h / 2 + 0.08), (L - 0.47, -h / 2 + 0.08), (L - 0.13, 0.0), (L - 0.47, h / 2 - 0.08),
                     (0.4, h / 2 - 0.08)]
            for sgn in (-1, 1):     # the painted fields faced into the boards before (unseen in the game)
                yy = sgn * (t / 2 + 0.006)
                pp = [(x_, yy, z_) for x_, z_ in inner]
                put('farba_jasna', pp if (sgn > 0) != BEAMS_OK else pp[::-1], [[0, 1, 2, 3, 4]])
                n = 3 if L > 2.2 else 2
                for k in range(n):
                    x0 = 0.55 + k * (L - 1.25) / n
                    wl = (L - 1.25) / n * rng.uniform(0.55, 0.8)
                    q = [(x0, yy + sgn * 0.004, -0.07), (x0 + wl, yy + sgn * 0.004, -0.07),
                         (x0 + wl, yy + sgn * 0.004, 0.07), (x0, yy + sgn * 0.004, 0.07)]
                    put('druk', q if (sgn > 0) != BEAMS_OK else q[::-1], [[0, 1, 2, 3]])
            # iron strap holding the board to the post
            box('zelazo', (0.34, 0, 0), (0.12, t + 0.06, h + 0.08), bottom=True)
    # small brace blocks under the lantern so the top reads heavy (roof + light), not a thin stick
    ba = 1.25 if FIX else 0.3       # v3: braces turned away from the raised top board
    for a in (ba, ba + math.pi):
        beam('belki', top + Vector((0.2 * math.cos(a), 0.2 * math.sin(a), -0.75)),
             top + Vector((0.52 * math.cos(a), 0.52 * math.sin(a), -0.05)), 0.16, 0.16)
    box('belki', tuple(top + Vector((0, 0, 0.04))), (1.4, 1.4, 0.18))
    lantern(top.x, top.y, top.z + 0.12, 1.4)
    LIGHTS[GRP[0]] = Vector((top.x, top.y, top.z + 0.85))
    tuft('lisc', 0.9, 0.5, 0.6)
    tuft('lisc', -0.8, -0.3, 0.5)


def v1_studnia():
    """Round well: three courses of rough blocks (darker bottom course), light coping, two posts with braces,
    red-tile gable roof, windlass with crank, bucket standing on the rim, a second bucket on the ground."""
    R0, R1 = 1.95, 2.55
    z = 0.0
    for c, hh in enumerate((0.75, 0.7, 0.65)):
        n = 11
        off = rng.uniform(0, 1) + c * 0.5
        for k in range(n):
            a0 = 2 * math.pi * (k + off) / n
            a1 = 2 * math.pi * (k + 1 + off) / n - 0.004
            m = 'kamien_ciemny' if c == 0 else rng.choice(('kamien', 'kamien', 'kamien_brudny', 'kamien_jasny'))
            ring_block(m, R0, R1 + (0.04 if c == 0 else 0), a0, a1, z, z + hh)
        z += hh
    zc = z
    for k in range(10):
        a0 = 2 * math.pi * k / 10 + 0.1
        ring_block('kamien_jasny' if k % 3 else 'kamien', R0 - 0.08, R1 + 0.14, a0, a0 + 2 * math.pi / 10 - 0.004,
                   zc, zc + 0.3, jt=0.02, bottom=True)
    zc += 0.3
    cyl('woda', (0, 0, 1.1), R0, 0.02, 11)
    cyl('zaciek', (0, 0, 1.05), R0 + 0.01, 0.06, 11, caps=False)   # dark shaft band just above the water
    # streaks and moss
    for a in (0.6, 1.9, 3.4, 4.4, 5.5):
        streak((R1 * math.cos(a), R1 * math.sin(a), zc - 0.35), (math.cos(a), math.sin(a), 0), 0.22,
               rng.uniform(0.6, 1.2))
    for a in (-1.3, 2.4, 3.9):
        moss((R1 + 0.02) * math.cos(a), (R1 + 0.02) * math.sin(a), 0.15, 0.38)
    if FIX:     # v3: drip stains under the coping all round (thin dark wedges with a hidden core, no floating quads)
        for k in range(12):
            a = 2 * math.pi * (k + rng.uniform(-0.25, 0.25)) / 12
            w, h = rng.uniform(0.22, 0.42), rng.uniform(0.7, 1.6)
            da = w / 2 / R1
            ring_block('zaciek', R1 - 0.14, R1 + 0.06, a - da, a + da, zc - 0.3 - h, zc - 0.3, jt=0.0)
    # posts on the coping at x = +-2.25
    PX, ZT = 2.25, 7.0
    for s in (-1, 1):
        beam('belki', (s * PX, 0, zc - 0.25), (s * PX + s * 0.04, 0.02, ZT), 0.42, 0.42)
        box('belki', (s * PX, 0, zc - 0.1), (0.7, 0.9, 0.2))
        beam('belki', (s * (PX - 0.1), 0, ZT - 1.2), (s * 1.0, 0, ZT - 0.12), 0.2, 0.22)   # brace to the ridge
    box('belki', (0, 0, ZT), (2 * PX + 0.6, 0.36, 0.3))                                    # ridge beam
    for s in (-1, 1):       # eave plates resting on short tie beams, the roof is not floating
        box('belki', (0, s * 1.85, ZT - 1.45), (2 * PX + 1.2, 0.22, 0.22))
        beam('belki', (s * PX, -1.85, ZT - 1.45), (s * PX, 1.85, ZT - 1.45), 0.22, 0.22)
    roof_gable(0, 0, 2 * PX + 0.4, 3.7, ZT - 1.55, 1.75, over=0.55, strips=3)
    # windlass
    W = 4.1
    log_z = zc + 1.75
    cyl('drewno', (0, 0, log_z), 0.24, W, 8, rot=(0, math.pi / 2, 0))
    cyl('lina', (-0.4, 0, log_z), 0.3, 1.3, 8, rot=(0, math.pi / 2, 0), caps=False)
    cx = PX + 0.35
    cyl('zelazo', (cx - 0.12, 0, log_z), 0.06, 0.5, 5, rot=(0, math.pi / 2, 0))
    beam('zelazo', (cx, 0, log_z), (cx, -0.15, log_z - 0.75), 0.09, 0.09, dirt=False)
    beam('drewno', (cx, -0.15, log_z - 0.75), (cx + 0.5, -0.15, log_z - 0.75), 0.13, 0.13, dirt=False)
    # rope from the roll down to the bucket on the rim (diagonal, no hanging weight)
    bx_, by_ = -0.9, -(R0 + 0.25)
    beam('lina', (-0.4, -0.2, log_z - 0.15), (bx_, by_, zc + 0.8), 0.06, 0.06, dirt=False)
    bucket(bx_, by_, zc, 0.36, 0.62, water=True)
    bucket(2.4, -2.5, 0.0, 0.42, 0.7, handle=True, tilt=(0.0, 0.0, 0.5))
    tuft('lisc', -2.7, 0.9, 0.6)
    tuft('lisc', 1.2, 2.7, 0.55)


def v1_koryto():
    """Plank trough with iron bands on two stone blocks, hand pump at one end, tie rings on its front (R26: the
    hitching rail with its hanging rings read as a gallows)."""
    L, Wd, H = 6.2, 1.5, 1.15
    z0 = 0.45
    for x in (-2.2, 2.2):
        stone(x, 0, 0, 1.1, 1.8, z0 + 0.02, jit(0.1), 'kamien_ciemny', jt=0.04)
    T = 0.16
    bx('deski', -L / 2, L / 2, -Wd / 2, Wd / 2, z0, z0 + 0.14, top=True, bottom=True)          # floor
    for s in (-1, 1):
        beam('deski', (-L / 2, s * (Wd / 2 - T / 2), z0 + 0.14 + (H - 0.14) / 2),
             (L / 2, s * (Wd / 2 - T / 2) + jit(0.03), z0 + 0.14 + (H - 0.14) / 2 + jit(0.03)), H - 0.14, T,
             up=(0, s, 0))
        beam('deski_ciemne', (s * (L / 2 - T / 2), -Wd / 2, z0 + H / 2), (s * (L / 2 - T / 2), Wd / 2, z0 + H / 2),
             H, T, up=(s, 0, 0))
    for x in (-2.3, 2.3):
        bx('zelazo', x - 0.08, x + 0.08, -Wd / 2 - 0.04, Wd / 2 + 0.04, z0 - 0.02, z0 + H + 0.03, top=True)
    put('woda', [(-L / 2 + T, -Wd / 2 + T, z0 + H - 0.22), (L / 2 - T, -Wd / 2 + T, z0 + H - 0.22),
                 (L / 2 - T, Wd / 2 - T, z0 + H - 0.22), (-L / 2 + T, Wd / 2 - T, z0 + H - 0.22)], [[0, 1, 2, 3]])
    # hand pump at +x end, behind the trough
    px, py = L / 2 - 0.55, Wd / 2 + 0.45
    bx('belki', px - 0.3, px + 0.3, py - 0.3, py + 0.3, 0, 3.1)
    box('belki', (px, py, 3.18), (0.75, 0.75, 0.18))
    beam('zelazo', (px, py - 0.3, 2.4), (px, -0.1, 2.15), 0.16, 0.16, dirt=False)        # spout over the water
    beam('zelazo', (px, -0.1, 2.15), (px, -0.05, 1.9), 0.16, 0.16, dirt=False)
    beam('zelazo', (px + 0.3, py, 2.9), (px + 0.55, py + 0.1, 3.4), 0.1, 0.1, dirt=False)  # pivot bracket
    beam('zelazo', (px + 0.55, py + 0.1, 3.4), (px + 0.9, py - 1.2, 3.95), 0.1, 0.1, dirt=False)   # handle up
    beam('drewno', (px + 0.9, py - 1.2, 3.95), (px + 1.0, py - 1.6, 4.1), 0.16, 0.16, dirt=False)
    for _ in range(5):
        jit(0.05)        # the rail's draws stay: everything after keeps its place
    # tie rings lying on the front board, each on an iron staple; an old board across the end for buckets
    for x in (-1.15, 1.15):
        lathe('zelazo', (x, -Wd / 2 - 0.05, z0 + 0.62), [(0.17, -0.035), (0.22, 0.0), (0.17, 0.035)], 6, closed=True,
              rot=(math.pi / 2, 0, 0))
        beam('zelazo', (x, -Wd / 2 + 0.02, z0 + 0.84), (x, -Wd / 2 - 0.12, z0 + 0.84), 0.16, 0.1, dirt=False)
    beam('drewno_stare', (1.45, -Wd / 2 - 0.1, z0 + H + 0.05), (1.5, Wd / 2 + 0.08, z0 + H + 0.05), 0.55, 0.1)
    # trodden wet earth all round the trough, its edge run down into the ground
    rim = [(-3.6, -0.3), (-2.9, -1.55), (-0.6, -1.9), (2.0, -1.65), (3.4, -0.75), (3.25, 0.9), (2.5, 1.95), (0.4, 2.113),
           (-1.9, 1.7), (-3.2, 0.95)]
    put('blotko', [(x, y, -0.006) for x, y in rim] + [(x * 0.86, y * 0.86, 0.03) for x, y in rim],
        [list(range(10, 20))] + [[i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i] for i in range(10)])
    for (x, y) in ((-1.4, -1.2), (0.6, -1.3), (2.0, -1.1)):
        tuft('siano', x, y, 0.35, 2, 0.03)
    moss(-2.6, -0.85, 0.35, 0.3)
    tuft('lisc', -3.2, 1.0, 0.6)


def v1_lawka():
    """Rough stone bench against a low wall of old blocks (ends stepped down), two slabs of different shades on
    tapered legs, moss in the joints, clay pot with flowers on the wall end."""
    LEGZ = 1.35
    for x in (-1.9, 1.9):
        pts = []
        for zz, sc_ in ((0.0, 1.0), (LEGZ, 0.84)):
            for px, py in ((-0.38, -0.62), (0.38, -0.62), (0.38, 0.62), (-0.38, 0.62)):
                pts.append((x + px * sc_ + jit(0.03), -0.1 + py * sc_ + jit(0.03), zz + (jit(0.03) if zz else 0)))
        quad8('kamien_ciemny', pts)
        streak((x, -0.65, LEGZ - 0.05), (0, -1, 0), 0.25, 0.8)
    for i, (xa, xb, m) in enumerate(((-2.7, 0.04, 'kamien'), (0.04, 2.65, 'kamien_brudny'))):
        dz = 0.0 if i == 0 else 0.05
        prof = [(-0.95, LEGZ + dz), (0.7, LEGZ + dz), (0.75, LEGZ + 0.3 + dz), (-0.82, LEGZ + 0.36 + dz),
                (-0.98, LEGZ + 0.24 + dz)]
        with frame(xform(((xa + xb) / 2, 0, 0), (0, 0, math.pi / 2))):
            prism(m, [(-p[0], p[1]) for p in prof][::-1], xb - xa, (0, 0, 0))
    streak((-1.2, -0.96, LEGZ + 0.25), (0, -1, 0), 0.3, 0.3)
    # backrest wall: two courses of blocks, the ends one course lower (stepped)
    WY0, WY1 = 0.75, 1.45
    x = -3.3
    for c, (z0, z1) in enumerate(((0.0, 1.25), (1.25, 2.45), (2.45, 3.05))):
        x = -3.3 + (0.45 if c == 1 else 0) + (1.2 if c == 2 else 0)
        xe = 3.3 - (0.3 if c == 1 else 0) - (1.3 if c == 2 else 0)
        while x < xe - 0.3:
            w = min(rng.uniform(1.0, 1.7), xe - x)
            if xe - x - w < 0.6:
                w = xe - x
            m = 'kamien_ciemny' if c == 0 else ('kamien_jasny' if c == 2 else None)
            stone(x + w / 2, (WY0 + WY1) / 2, z0, w - 0.02, WY1 - WY0 - (0.08 * c), z1 - z0 - 0.02, 0.0, m, jt=0.05)
            x += w
    for (px, pz) in ((-2.9, 1.2), (0.9, 2.4), (2.6, 1.25), (-1.2, 3.0)):
        moss(px, (WY0 + WY1) / 2 - 0.2, pz, 0.3, 0.45)
    for px in (-2.0, -0.3, 1.6):
        streak((px, WY0 - 0.01, 2.4), (0, -1, 0), 0.22, rng.uniform(0.6, 1.1))
    if FIX:     # v3: more drips under the wall top and the seat edge, plus the ends of the wall
        for px in (-2.6, -1.1, 0.6, 2.3):
            streak((px, WY0 - 0.01, 3.0 if -2.1 < px < 2.0 else 2.4), (0, -1, 0), rng.uniform(0.2, 0.32),
                   rng.uniform(0.8, 1.4))
        for px in (-2.3, 0.5, 1.4):
            streak((px, -0.995, LEGZ + 0.22), (0, -1, 0), 0.3, 0.32)
        for x in (-1.9, 1.9):
            streak((x + 0.2, -0.64, LEGZ - 0.1), (0, -1, 0), 0.18, 1.1)
    # clay pot with flowers on the low right end of the wall
    PX, PZ = 2.6, 2.45
    lathe('glina', (PX, 1.1, PZ), [(0.3, 0), (0.42, 0.55), (0.46, 0.6), (0.4, 0.64)], 8, cap0=False, cap1=True)
    sphere('lisc', (PX, 1.1, PZ + 0.85), 0.42, 1, (1, 1, 0.7), lumpy=0.18)
    for k in range(4):
        a = k * 1.7
        box('kwiaty_cz' if k % 2 else 'kwiaty_zl', (PX + 0.25 * math.cos(a), 1.1 + 0.25 * math.sin(a), PZ + 1.1),
            (0.18, 0.18, 0.12), (0.3, 0.2, a), bottom=False)
    tuft('lisc', -3.1, -0.4, 0.6)
    tuft('lisc', 3.2, 0.3, 0.55)
    tuft('lisc', 0.2, 0.6, 0.45)


def poster_arc(R, a_mid, width, z0, z1, m, lines=0, seg=3, tilt=0.0):
    """Paper poster on a cylinder of radius R (arc centred at a_mid, width in studs), optional ink lines."""
    da = width / R
    pts = []
    for zz in (z0, z1):
        for k in range(seg + 1):
            a = a_mid - da / 2 + da * k / seg + tilt * (zz - z0)
            pts.append((R * math.cos(a), R * math.sin(a), zz))
    f = [[k, k + 1, seg + 2 + k, seg + 1 + k] for k in range(seg)]
    put(m, pts, f)
    for i in range(lines):
        zz = z1 - 0.25 - i * (z1 - z0 - 0.3) / max(lines, 1)
        w = rng.uniform(0.5, 0.85) * da
        a0 = a_mid - w / 2
        r = R + 0.01
        put('druk', [(r * math.cos(a0), r * math.sin(a0), zz - 0.05), (r * math.cos(a0 + w), r * math.sin(a0 + w), zz - 0.05),
                     (r * math.cos(a0 + w), r * math.sin(a0 + w), zz + 0.05), (r * math.cos(a0), r * math.sin(a0), zz + 0.05)],
            [[0, 1, 2, 3]])


def v1_slup():
    """Round poster column: octagonal stone foot, plastered column with wooden rings, layered posters, red-tile cone
    roof with tile rings and an iron ball finial."""
    lathe('kamien_ciemny', (0, 0, 0), [(1.45, 0), (1.42, 0.45), (1.25, 0.6)], 8, cap0=False, a0=0.2)
    lathe('zaciek', (0, 0, 0), [(1.46, 0.0), (1.455, 0.22)], 8, False, False, a0=0.2)
    R = 1.08
    lathe('tynk_brudny', (0, 0, 0), [(R, 0.55), (R * 0.97, 6.4)], 14, cap0=False, cap1=False)
    lathe('belki', (0, 0, 0), [(R + 0.1, 0.55), (R + 0.1, 0.9), (R + 0.02, 0.98)], 14, False, False)
    lathe('belki', (0, 0, 0), [(R + 0.02, 6.05), (R + 0.14, 6.15), (R + 0.14, 6.45)], 14, False, True)
    # posters (layered: big old ones under small new ones)
    POST = [(0.2, 2.0, 1.4, 4.6, 'papier_stary', 4, 0.0), (1.4, 1.5, 2.2, 4.0, 'papier', 3, 0.02),
            (-0.9, 1.6, 1.3, 3.6, 'afisz_nieb', 0, 0.0), (-0.75, 1.1, 2.2, 3.3, 'papier', 3, -0.03),
            (2.6, 1.5, 1.2, 5.6, 'papier_stary', 5, 0.0), (3.6, 1.4, 3.6, 5.5, 'afisz_cz', 0, 0.0),
            (3.65, 1.0, 3.9, 5.1, 'papier', 2, 0.0), (4.7, 1.6, 1.5, 4.2, 'papier', 4, 0.03),
            (-0.2, 1.3, 4.3, 5.7, 'afisz_zl', 0, 0.0), (-0.3, 0.9, 4.5, 5.45, 'papier', 2, 0.0),
            (-1.75, 1.2, 1.8, 3.0, 'papier_stary', 2, -0.02)]
    for k, (a, w, z0, z1, m, lines, tilt) in enumerate(POST):
        poster_arc(R + 0.02 + 0.012 * k, a - math.pi / 2, w, z0, z1, m, lines, tilt=tilt)
    # gold diamond (town herb) on the blue notice, red one gets a dark band
    a = -0.9 - math.pi / 2
    r = R + 0.17
    c = Vector((r * math.cos(a), r * math.sin(a), 2.45))
    t = Vector((-math.sin(a), math.cos(a), 0))
    put('afisz_zl', [c - Vector((0, 0, 0.5)), c + t * 0.38, c + Vector((0, 0, 0.5)), c - t * 0.38], [[0, 1, 2, 3]])
    # roof
    lathe('dachowka', (0, 0, 6.4), [(1.95, -0.05), (1.9, 0.15), (0.12, 2.0)], 12, cap0=True, cap1=True)
    for z, rr in ((0.6, 1.4), (1.15, 0.85)):
        lathe('dachowka_listwy', (0, 0, 6.4), [(rr + 0.08, z - 0.06), (rr + 0.08, z + 0.06)], 12, False, False)
    lathe('zelazo', (0, 0, 8.3), [(0.06, 0), (0.06, 0.4)], 5, False, False)
    sphere('zelazo', (0, 0, 8.8), 0.18, 1)
    streak((1.43 * math.cos(-1.4), 1.43 * math.sin(-1.4), 0.5), (math.cos(-1.4), math.sin(-1.4), 0), 0.3, 0.4)
    moss(1.0, 1.0, 0.45, 0.3, 0.3)
    tuft('lisc', -1.4, 0.6, 0.6)


def v1_beczki():
    """Rain-barrel stand: low timber platform with two barrels (one open with water and a tap), a tub on the ground,
    a small tiled lean-to with a hollow-log gutter feeding the open barrel."""
    PW, PD, PZ = 4.4, 1.9, 0.7
    for x in (-PW / 2 + 0.2, PW / 2 - 0.2):
        for y in (-PD / 2 + 0.2, PD / 2 - 0.2):
            bx('belki', x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0, PZ)
    n = 5
    for k in range(n):
        y0 = -PD / 2 + k * PD / n
        bx('deski', -PW / 2, PW / 2, y0 + 0.02, y0 + PD / n - 0.02, PZ, PZ + 0.14 + jit(0.02), dirt=False)
    for y in (-PD / 2 + 0.2, PD / 2 - 0.2):
        bx('belki', -PW / 2, PW / 2, y - 0.12, y + 0.12, PZ - 0.25, PZ, top=False, dirt=False)
    zb = PZ + 0.14
    barrel(-1.05, 0.0, zb, 2.0, 0.82, water=True, lid=False)
    barrel(1.1, 0.05, zb, 1.9, 0.8, lid=True)
    # tap + bucket under the open barrel
    beam('zelazo', (-1.05, -0.8, zb + 0.35), (-1.05, -1.15, zb + 0.3), 0.1, 0.1, dirt=False)
    bucket(-1.05, -1.25, 0, 0.38, 0.62, water=True)
    lathe('drewno', (2.7, -1.0, 0), [(0.7, 0), (0.78, 0.55)], 9, cap0=True, cap1=False)       # wash tub
    lathe('zelazo', (2.7, -1.0, 0), [(0.76, 0.3), (0.77, 0.4)], 9, False, False)
    cyl('woda', (2.7, -1.0, 0.42), 0.72, 0.02, 9)
    if FIX:
        _v3_beczki_roof(PW, PD, PZ, zb)
        moss(-PW / 2 + 0.2, -PD / 2 + 0.2, 0.05, 0.3)
        tuft('lisc', 2.4, 0.9, 0.6)
        tuft('lisc', -2.6, -0.3, 0.55)
        return
    # lean-to: two back posts, two short front posts on the platform
    BZ, FZ = 4.6, 3.6
    for x in (-PW / 2 + 0.2, PW / 2 - 0.2):
        beam('belki', (x, PD / 2 - 0.2, 0), (x + jit(0.04), PD / 2 - 0.2, BZ), 0.32, 0.32)
        beam('belki', (x, -PD / 2 + 0.2, PZ + 0.14), (x, -PD / 2 + 0.2, FZ), 0.26, 0.26)
        beam('belki', (x, -PD / 2 + 0.2, FZ), (x, PD / 2 - 0.2, BZ - 0.1), 0.24, 0.24)
    box('belki', (0, -PD / 2 + 0.2, FZ), (PW + 0.3, 0.26, 0.26))
    ang = math.atan2(BZ - FZ, PD - 0.4)
    Lr = math.hypot(PD + 1.2, (BZ - FZ) * (PD + 1.2) / (PD - 0.4))
    with frame(xform((0, 0.0, (BZ + FZ) / 2 + 0.22), (ang, 0, 0))):
        box('dachowka', (0, 0, 0), (PW + 1.0, Lr, 0.16))
        for k in range(3):
            box('dachowka_listwy', (0, -Lr / 2 + (k + 0.6) * Lr / 3.3, 0.11), (PW + 1.02, 0.12, 0.08), bottom=False)
    # hollow-log gutter under the front eave, sloping to the open barrel, short spout down into it
    gy = -PD / 2 - 0.45
    gz = FZ - 0.25
    beam('drewno', (PW / 2 + 0.3, gy, gz + 0.25), (-1.05, gy, gz), 0.36, 0.22, dirt=False)
    beam('drewno', (-1.05, gy + 0.05, gz - 0.05), (-1.05, -0.45, zb + 2.15), 0.22, 0.16, dirt=False)
    for x in (-PW / 2 + 0.2, PW / 2 - 0.2):
        beam('zelazo', (x, -PD / 2 + 0.05, FZ - 0.1), (x, gy, gz + 0.05), 0.08, 0.08, dirt=False)
    moss(-PW / 2 + 0.2, -PD / 2 + 0.2, 0.05, 0.3)
    tuft('lisc', 2.4, 0.9, 0.6)
    tuft('lisc', -2.6, -0.3, 0.55)


def _v3_beczki_roof(PW, PD, PZ, zb):
    """v3: gable roof on four posts with eave plates, tie beams, king posts and exposed rafters (like the well);
    the log gutter sits on two bracketed arms from the front posts, right under the front eave."""
    EZ, RISE, OVER = 3.95, 1.3, 0.4
    PY = PD / 2 - 0.2
    XS = (-PW / 2 + 0.2, PW / 2 - 0.2)
    for x in XS:
        beam('belki', (x, PY, 0), (x + jit(0.04), PY, EZ), 0.32, 0.32)               # back posts from the ground
        beam('belki', (x, -PY, PZ + 0.14), (x, -PY, EZ), 0.28, 0.28)                  # front posts on the platform
        beam('belki', (x, -PY - 0.12, EZ + 0.02), (x, PY + 0.12, EZ + 0.02), 0.24, 0.24)  # tie beam
        beam('belki', (x, 0, EZ + 0.14), (x, 0, EZ + RISE - 0.05), 0.2, 0.2)          # king post to the ridge
    for s_ in (-1, 1):
        box('belki', (0, s_ * PY, EZ + 0.16), (PW + 0.5, 0.24, 0.22))                 # eave plates
    roof_gable(0, 0, PW + 0.2, 2 * PY, EZ + 0.27, RISE, over=OVER, strips=2)
    # exposed rafters under both slopes (ends stick out past the eave plates)
    for x in (-PW / 2 - 0.2, -0.7, 0.7, PW / 2 + 0.2):
        for s_ in (-1, 1):
            beam('belki', (x, 0, EZ + RISE + 0.05), (x, s_ * (PY + OVER - 0.05), EZ + 0.27 - RISE * (OVER - 0.05) / PY),
                 0.14, 0.16, up=(0, 0, 1), dirt=False)
    # gutter: hollow log under the front eave, falling to the open barrel, on two arms with braces
    gy = -(PY + OVER) + 0.02
    gz0, gz1 = EZ - 0.72, EZ - 0.86        # +x end higher, -x end lower
    gx0, gx1 = PW / 2 + 0.3, -PW / 2 - 0.15
    beam('drewno', (gx0, gy, gz0), (gx1, gy, gz1), 0.34, 0.22, dirt=False)
    for x in XS:
        gz = gz0 + (gz1 - gz0) * (x - gx0) / (gx1 - gx0)
        beam('belki', (x, -PY + 0.1, gz - 0.17), (x, gy - 0.12, gz - 0.17), 0.16, 0.14, dirt=False)   # arm
        beam('belki', (x, -PY - 0.1, gz - 0.75), (x, gy + 0.12, gz - 0.2), 0.12, 0.12, dirt=False)    # brace
    xs = -1.05
    gz = gz0 + (gz1 - gz0) * (xs - gx0) / (gx1 - gx0)
    beam('drewno', (xs, gy + 0.05, gz - 0.05), (xs, -0.45, zb + 2.12), 0.2, 0.15, dirt=False)       # spout


def v1_wozek():
    """Two-wheeled peddler's handcart: plank bed with low sides, crates of apples and cabbages, sacks, jugs, striped
    canvas on four poles, lantern on the front-right pole, shafts resting on a prop leg."""
    BW, BD, BZ = 3.0, 2.2, 1.55
    bx('deski', -BW / 2, BW / 2, -BD / 2, BD / 2, BZ, BZ + 0.16, bottom=True, dirt=False)
    for s in (-1, 1):
        bx('deski_ciemne', -BW / 2, BW / 2, s * BD / 2 - 0.08, s * BD / 2 + 0.08, BZ + 0.16, BZ + 0.7, dirt=False)
        bx('deski_ciemne', s * BW / 2 - 0.08, s * BW / 2 + 0.08, -BD / 2, BD / 2, BZ + 0.16, BZ + 0.6, dirt=False)
    # axle under the middle, wheels at the sides (x)
    beam('belki', (-BW / 2 - 0.25, 0.2, 1.25), (BW / 2 + 0.25, 0.2, 1.25), 0.22, 0.22, dirt=False)
    for s in (-1, 1):
        wheel((s * (BW / 2 + 0.3), 0.2, 1.25), 'x', 1.25, 0.24, 10, 'drewno', 12)
    # shafts forward (-y) to a prop leg, and a back leg pair
    for s in (-1, 1):
        beam('belki', (s * 0.85, BD / 2, BZ - 0.05), (s * 0.95, -BD / 2 - 2.0, 0.95), 0.16, 0.16)
    beam('belki', (0, -BD / 2 - 1.4, 1.1), (0, -BD / 2 - 1.3, 0.0), 0.16, 0.16)
    beam('belki', (-0.95, -BD / 2 - 1.4, 1.12), (0.95, -BD / 2 - 1.4, 1.12), 0.14, 0.14, dirt=False)
    for x in (-1.0, 1.0):
        beam('belki', (x, BD / 2 - 0.15, BZ), (x, BD / 2 - 0.05, 0.0), 0.16, 0.16)
    # canvas poles and roof
    PZ = 4.7
    for x in (-BW / 2 + 0.05, BW / 2 - 0.05):
        for y in (-BD / 2 + 0.05, BD / 2 - 0.05):
            beam('belki', (x, y, BZ + 0.16), (x, y, PZ - 0.1), 0.13, 0.13, dirt=False)
    if FIX:     # v3: red canvas with pale stripes (darker than v1's pale canvas, reads with the planks)
        roof_gable(0, 0, BW, BD, PZ - 0.35, 0.75, m='plotno_pasy', ms='plotno', over=0.35, thick=0.06, strips=2,
                   ridge='belki')
    else:
        roof_gable(0, 0, BW, BD, PZ - 0.35, 0.75, m='plotno', ms='plotno_pasy', over=0.35, thick=0.06, strips=2,
                   ridge='belki')
    # goods
    z = BZ + 0.16
    crate(-0.75, -0.4, z, (1.1, 0.9, 0.62), 0.05, fill='jablka')
    crate(0.55, -0.45, z, (1.0, 0.85, 0.55), -0.08, fill='kapusta')
    sack(-0.7, 0.55, z, 0.75)
    sack(0.0, 0.6, z, 0.65, 'siano')
    for k, (x, y) in enumerate(((0.95, 0.5), (1.15, 0.05))):
        lathe('glina', (x, y, z), [(0.18, 0), (0.26, 0.25), (0.2, 0.5), (0.08, 0.62), (0.09, 0.75)], 7,
              cap0=False, cap1=True)
    crate(0.0, -2.0, 0.0, (1.0, 0.8, 0.55), 0.4, fill='jablka')      # one crate set down in front
    if FIX:     # v3: lantern on a short post bolted to the back-right corner of the bed (under the eave)
        lx, ly = BW / 2 - 0.3, BD / 2 + 0.17
        bx('belki', lx - 0.1, lx + 0.1, ly - 0.09, ly + 0.09, BZ - 0.45, BZ + 1.05, dirt=False)
        for zz in (BZ + 0.05, BZ + 0.5):
            box('zelazo', (lx, ly - 0.04, zz), (0.28, 0.24, 0.1), bottom=True)
        box('belki', (lx, ly, BZ + 1.1), (0.42, 0.42, 0.1))
        lantern(lx, ly, BZ + 1.15, 0.62, cap='zelazo', finial=False)
        LIGHTS[GRP[0]] = Vector((lx, ly, BZ + 1.15 + 0.32))
    else:
        lantern(BW / 2 - 0.05, -BD / 2 + 0.05, PZ - 0.1 + 0.62, 0.7, cap='zelazo', finial=False)
        LIGHTS[GRP[0]] = Vector((BW / 2 - 0.05, -BD / 2 + 0.05, PZ + 0.85))
    tuft('lisc', -1.8, -1.0, 0.5)


# ================================================================================================ v2 MODELS
# "patrycjuszowski": dressed stone, wrought iron, slate, dark blue paint.


def dressed_plinth(r_out, h1, h2, segs=8, a0=math.pi / 8):
    """Two-step octagonal dressed-stone plinth with a dark dirty base band."""
    lathe('kamien_ciemny', (0, 0, 0), [(r_out, 0), (r_out, h1)], segs, cap0=False, cap1=True, a0=a0)
    lathe('zaciek', (0, 0, 0), [(r_out + 0.012, 0), (r_out + 0.012, 0.25)], segs, False, False, a0=a0)
    lathe('kamien', (0, 0, h1), [(r_out * 0.78, 0), (r_out * 0.78, h2)], segs, cap0=False, cap1=True, a0=a0)


def v2_drogowskaz():
    """Octagonal stone shaft on a stepped plinth, iron collar, painted dark blue boards with fish-tail backs on
    iron brackets (3 heights, 3 directions), iron lantern cage with slate cap on top."""
    dressed_plinth(1.05, 0.35, 0.3)
    lathe('kamien_brudny', (0, 0, 0.65), [(0.5, 0), (0.42, 3.1)], 8, cap0=False, cap1=False, a0=math.pi / 8)
    lathe('kamien', (0, 0, 3.75), [(0.52, 0), (0.55, 0.25), (0.4, 0.35)], 8, False, True, a0=math.pi / 8)
    for a in (0.4, 1.6, 2.6, 4.2, 5.3):
        streak((0.45 * math.cos(a), 0.45 * math.sin(a), 3.7), (math.cos(a), math.sin(a), 0), 0.16, rng.uniform(0.9, 2.2))
    moss(0.6, -0.5, 0.35, 0.25, 0.3)
    # timber mast above the stone (iron collar)
    beam('belki', (0, 0, 3.9), (0, 0, 7.15), 0.36, 0.36, dirt=False)
    lathe('zelazo', (0, 0, 3.95), [(0.3, 0), (0.3, 0.3)], 8, False, True, a0=math.pi / 8)
    BOARDS = [(6.35, 52, 2.5, 5), (5.4, 186, 2.2, -5), (4.45, 300, 2.0, 2)]
    for (zz, yaw, L, pitch) in BOARDS:
        with frame(xform((0, 0, zz), (0, -math.radians(pitch), math.radians(yaw)))):
            h, t = 0.62, 0.12
            pts = [(0.16, -h / 2), (0.42, 0.0), (0.16, h / 2), (L - 0.4, h / 2), (L, 0.0), (L - 0.4, -h / 2)]
            prism('farba', pts[::-1], t, (0, 0, 0))
            for sgn in (-1, 1):       # pale field inside the blue border, ink letters on it
                yy = sgn * (t / 2 + 0.006)
                f = [(0.55, yy, -h / 2 + 0.1), (L - 0.45, yy, -h / 2 + 0.1), (L - 0.45, yy, h / 2 - 0.1),
                     (0.55, yy, h / 2 - 0.1)]
                put('farba_jasna', f if sgn > 0 else f[::-1], [[0, 1, 2, 3]])
                for k in range(2):
                    x0 = 0.7 + k * (L - 1.25) / 2
                    wl = (L - 1.25) / 2 * rng.uniform(0.6, 0.85)
                    q = [(x0, yy + sgn * 0.004, -0.07), (x0 + wl, yy + sgn * 0.004, -0.07),
                         (x0 + wl, yy + sgn * 0.004, 0.07), (x0, yy + sgn * 0.004, 0.07)]
                    put('druk', q if sgn > 0 else q[::-1], [[0, 1, 2, 3]])
            # iron point cap + two brackets (top and bottom edge) to the mast
            prism('zelazo', [(L - 0.28, -h / 2 - 0.03), (L + 0.05, 0.0), (L - 0.28, h / 2 + 0.03)], t + 0.04, (0, 0, 0))
            for zz2 in (-h / 2 - 0.05, h / 2 + 0.05):
                box('zelazo', (0.45, 0, zz2), (0.9, 0.08, 0.07), bottom=True)
    # lantern cage on top (slate cap, ball finial)
    box('zelazo', (0, 0, 7.18), (0.8, 0.8, 0.1))
    lantern(0, 0, 7.2, 1.1, cap='dach')
    for a in (math.pi / 4, 5 * math.pi / 4):      # two curled iron stays under the lantern (paired, symmetric)
        beam('zelazo', (0.15 * math.cos(a), 0.15 * math.sin(a), 6.75), (0.5 * math.cos(a), 0.5 * math.sin(a), 7.18),
             0.07, 0.07, dirt=False)
    LIGHTS[GRP[0]] = Vector((0, 0, 7.85))


def v2_studnia():
    """Octagonal dressed-stone well with a moulded coping, four iron posts, slate bell roof, pulley and chain,
    iron-hooped bucket on the coping, stone step in front."""
    R = 2.4
    a0 = math.pi / 8
    lathe('kamien_ciemny', (0, 0, 0), [(R + 0.12, 0), (R + 0.12, 0.35), (R, 0.45)], 8, cap0=False, cap1=False, a0=a0)
    lathe('zaciek', (0, 0, 0), [(R + 0.135, 0), (R + 0.135, 0.22)], 8, False, False, a0=a0)
    # panels: each side a block, alternating shades; sides recessed frames via thin raised edges
    for k in range(8):
        aa = a0 + 2 * math.pi * k / 8
        ab = aa + 2 * math.pi / 8
        m = ('kamien', 'kamien_brudny', 'kamien_brudny', 'kamien')[k % 4]
        pts = []
        for zz in (0.45, 1.9):
            for r, a in ((R - 0.5, aa), (R, aa), (R, ab), (R - 0.5, ab)):
                pts.append((r * math.cos(a) / math.cos(math.pi / 8) * math.cos(math.pi / 8),
                            r * math.sin(a), zz))
        quad8(m, pts)
    lathe('kamien_jasny', (0, 0, 1.9), [(R - 0.6, 0.0), (R + 0.18, 0.0), (R + 0.22, 0.18), (R + 0.1, 0.32),
                                       (R - 0.6, 0.32)], 8, cap0=False, cap1=False, a0=a0, closed=True)
    cyl('woda', (0, 0, 1.0), R - 0.5, 0.02, 8, a0=a0)
    for a in (0.3, 1.7, 3.0, 4.5, 5.6):
        streak(((R + 0.05) * math.cos(a), (R + 0.05) * math.sin(a), 1.9), (math.cos(a), math.sin(a), 0), 0.25,
               rng.uniform(0.6, 1.1))
    moss(-1.6, -1.6, 0.4, 0.34, 0.3)
    moss(1.9, 1.2, 0.35, 0.3, 0.3)
    # four iron posts on the coping, top ring, roof
    TZ = 5.6
    posts = [(math.cos(math.pi / 4 + k * math.pi / 2) * (R - 0.15), math.sin(math.pi / 4 + k * math.pi / 2) * (R - 0.15))
             for k in range(4)]
    for (x, y) in posts:
        box('zelazo', (x, y, 2.26), (0.4, 0.4, 0.12))
        beam('zelazo', (x, y, 2.3), (x * 0.92, y * 0.92, TZ), 0.16, 0.16, dirt=False)
        beam('zelazo', (x * 0.98, y * 0.98, TZ - 1.0), (x * 0.55, y * 0.55, TZ), 0.08, 0.08, dirt=False)
    lathe('zelazo', (0, 0, TZ), [(R - 0.25, -0.08), (R - 0.25, 0.08)], 8, False, False, a0=a0)
    lathe('dach', (0, 0, TZ), [(R + 0.6, -0.05), (R + 0.45, 0.25), (R - 0.2, 0.85), (1.0, 1.75), (0.25, 2.45),
                              (0.05, 2.6)], 8, cap0=True, cap1=True, a0=a0)
    for z, rr in ((0.5, R + 0.2), (1.25, 1.65)):
        lathe('dach_listwy', (0, 0, TZ), [(rr + 0.04, z - 0.06), (rr + 0.06, z + 0.06)], 8, False, False, a0=a0)
    lathe('zelazo', (0, 0, TZ + 2.55), [(0.07, 0), (0.07, 0.35)], 5, False, False)
    sphere('zelazo', (0, 0, TZ + 3.05), 0.17, 1)
    # pulley under the roof on an iron bar between two posts, chain to the bucket on the coping
    p0, p2 = Vector(posts[0]), Vector(posts[2])
    beam('zelazo', (p0.x * 0.9, p0.y * 0.9, TZ - 0.15), (p2.x * 0.9, p2.y * 0.9, TZ - 0.15), 0.1, 0.1, dirt=False)
    lathe('zelazo', (0, 0, TZ - 0.6), [(0.36, -0.06), (0.42, 0.0), (0.36, 0.06)], 10, closed=True,
          rot=(math.pi / 2, 0, math.pi / 4 + math.pi / 2))
    bx_, by_ = 0.9, -(R - 0.2)
    beam('zelazo', (0.25, -0.25, TZ - 0.55), (bx_, by_, 2.95), 0.05, 0.05, dirt=False)
    bucket(bx_, by_, 2.22, 0.38, 0.62)
    # stone step in front
    stone(0, -R - 0.65, 0, 2.6, 1.0, 0.28, 0.0, 'kamien_brudny', jt=0.03)
    tuft('lisc', -2.6, -0.8, 0.55)


def v2_koryto():
    """Carved stone trough on two feet, a stepped stone back slab with an iron spout and a thin stream, tie rings,
    a wet stain on the cobbles."""
    L, Wd, H, z0 = 6.0, 1.7, 1.0, 0.35
    for x in (-2.1, 2.1):
        stone(x, 0, 0, 0.9, 1.5, z0 + 0.02, 0.0, 'kamien_ciemny', jt=0.02)
    # trough as one carved block: outer walls + inner floor + rim
    T = 0.3
    bx('kamien', -L / 2 + T, L / 2 - T, -Wd / 2 + T, Wd / 2 - T, z0, z0 + 0.3, top=True, bottom=True)
    for s in (-1, 1):
        bx(('kamien', 'kamien_brudny')[s > 0], -L / 2, L / 2, s * Wd / 2 - (T if s > 0 else 0),
           s * Wd / 2 + (0 if s > 0 else T), z0, z0 + H)
        bx('kamien', s * L / 2 - (T if s > 0 else 0), s * L / 2 + (0 if s > 0 else T), -Wd / 2 + T, Wd / 2 - T, z0, z0 + H)
    for s in (-1, 1):     # light rim band
        bx('kamien_jasny', -L / 2 - 0.06, L / 2 + 0.06, s * Wd / 2 - 0.36 * (s > 0) - 0.06 * (s < 0),
           s * Wd / 2 + 0.06 * (s > 0) + 0.36 * (s < 0), z0 + H, z0 + H + 0.12, bottom=True)
    for s in (-1, 1):
        bx('kamien_jasny', s * L / 2 - (0.36 if s > 0 else 0.06), s * L / 2 + (0.06 if s > 0 else 0.36),
           -Wd / 2 + 0.3, Wd / 2 - 0.3, z0 + H, z0 + H + 0.12, bottom=True)
    # recessed front panels (darker insets)
    for x in (-1.5, 1.5):
        put('kamien_brudny', [(x - 1.2, -Wd / 2 - 0.02, z0 + 0.2), (x + 1.2, -Wd / 2 - 0.02, z0 + 0.2),
                              (x + 1.2, -Wd / 2 - 0.02, z0 + H - 0.2), (x - 1.2, -Wd / 2 - 0.02, z0 + H - 0.2)],
            [[0, 1, 2, 3]])
    put('woda', [(-L / 2 + T, -Wd / 2 + T, z0 + H - 0.18), (L / 2 - T, -Wd / 2 + T, z0 + H - 0.18),
                 (L / 2 - T, Wd / 2 - T, z0 + H - 0.18), (-L / 2 + T, Wd / 2 - T, z0 + H - 0.18)], [[0, 1, 2, 3]])
    for x in (-2.4, -0.6, 1.9):
        streak((x, -Wd / 2 - 0.03, z0 + H - 0.05), (0, -1, 0), 0.25, rng.uniform(0.5, 0.8))
    # back slab with stepped top and spout
    by = Wd / 2 + 0.35
    bx('kamien_brudny', -1.6, 1.6, by - 0.35, by + 0.35, 0, 2.4)
    bx('kamien', -1.3, 1.3, by - 0.3, by + 0.3, 2.4, 3.0)
    bx('kamien_jasny', -0.75, 0.75, by - 0.25, by + 0.25, 3.0, 3.45)
    bx('zaciek', -1.62, 1.62, by - 0.37, by + 0.37, 0, 0.3, top=False)
    streak((0.0, by - 0.36, 1.55), (0, -1, 0), 0.4, 1.0)
    cyl('kamien_jasny', (0, by - 0.4, 2.05), 0.35, 0.12, 8, rot=(math.pi / 2, 0, 0))     # spout boss
    beam('zelazo', (0, by - 0.42, 2.05), (0, by - 1.0, 1.95), 0.14, 0.14, dirt=False)
    beam('woda', (0, by - 1.0, 1.9), (0, by - 1.05, z0 + H - 0.18), 0.08, 0.05, dirt=False)
    for x in (-1.25, 1.25):
        lathe('zelazo', (x, by - 0.4, 1.6), [(0.15, -0.03), (0.19, 0.0), (0.15, 0.03)], 6, closed=True,
              rot=(math.pi / 2, 0, 0))
    put('blotko', [(-3.4, -1.5, 0.03), (0.0, -1.8, 0.03), (3.2, -1.4, 0.03), (3.1, -0.9, 0.03), (-3.2, -0.9, 0.03)],
        [[0, 1, 2, 3, 4]])
    moss(-2.9, -0.7, 0.3, 0.3, 0.4)
    moss(1.5, by + 0.3, 2.45, 0.3, 0.3)
    tuft('lisc', 2.6, 1.0, 0.55)


def v2_lawka():
    """Dressed stone bench with a low backrest and scroll arms, stone planters with clipped box bushes at both ends."""
    # legs = two thick scroll blocks (cylinder rolls along y on top of a block)
    for x in (-1.9, 1.9):
        bx('kamien_ciemny', x - 0.32, x + 0.32, -0.7, 0.55, 0, 0.8)
        cyl('kamien', (x, -0.05, 0.85), 0.38, 1.4, 8, rot=(math.pi / 2, 0, 0))
        streak((x, -0.71, 0.75), (0, -1, 0), 0.25, 0.5)
    bx('kamien', -2.5, 2.5, -0.85, 0.65, 1.05, 1.35, bottom=True)
    bx('kamien_jasny', -2.55, 2.55, -0.9, -0.62, 1.3, 1.42, bottom=True)     # worn front edge, lighter
    # backrest: tilted slab on two posts
    for x in (-1.9, 1.9):
        bx('kamien_brudny', x - 0.25, x + 0.25, 0.4, 0.75, 1.35, 2.5)
    with frame(xform((0, 0.62, 2.35), (-0.12, 0, 0))):
        bx('kamien', -2.45, 2.45, -0.15, 0.15, -0.5, 0.45, bottom=True)
        bx('kamien_jasny', -2.5, 2.5, -0.2, 0.2, 0.45, 0.6, bottom=True)
    # arms: scrolls
    for x in (-2.35, 2.35):
        bx('kamien_brudny', x - 0.18, x + 0.18, -0.6, 0.5, 1.4, 1.95)
        cyl('kamien_jasny', (x, -0.62, 1.95), 0.26, 0.42, 8, rot=(0, math.pi / 2, 0))
    moss(-2.0, 0.6, 0.1, 0.35, 0.35)
    # planters
    for x in (-3.45, 3.45):
        bx('kamien_brudny', x - 0.6, x + 0.6, -0.6, 0.6, 0, 1.0)
        bx('kamien_jasny', x - 0.68, x + 0.68, -0.68, 0.68, 1.0, 1.15, bottom=True)
        bx('zaciek', x - 0.62, x + 0.62, -0.62, 0.62, 0, 0.22, top=False)
        sphere('lisc_ciemny', (x, 0, 1.6), 0.62, 1, (1, 1, 0.95), lumpy=0.1)
        for k in range(3):
            a = k * 2.1 + 0.4
            box('kwiaty_zl' if k else 'kwiaty_cz', (x + 0.5 * math.cos(a), 0.5 * math.sin(a), 1.25),
                (0.18, 0.18, 0.12), (0.2, 0.3, a), bottom=False)
    tuft('lisc', -2.8, 0.9, 0.5)


def v2_slup():
    """Octagonal plank column on a stepped stone plinth, iron bands, notices, wide flared slate roof with a small
    lantern cage as the finial."""
    dressed_plinth(1.4, 0.3, 0.35)
    R = 0.95
    lathe('deski_ciemne', (0, 0, 0.65), [(R, 0), (R, 5.6)], 8, cap0=False, cap1=False, a0=math.pi / 8)
    for z in (0.9, 3.25, 5.95):
        lathe('zelazo', (0, 0, z), [(R + 0.05, -0.08), (R + 0.05, 0.08)], 8, False, False, a0=math.pi / 8)
    # posters on flat faces (each face width = 2 R tan(22.5))
    fw = 2 * R * math.tan(math.pi / 8)
    k_ = 0
    for face in range(8):
        a = face * math.pi / 4
        n = Vector((math.cos(a), math.sin(a), 0))
        t = Vector((-n.y, n.x, 0))
        c0 = n * (R + 0.02)
        for (z0, z1, m, lines, wf) in ((1.2, 3.0, rng.choice(('papier', 'papier_stary')), 3, 0.85),
                                       (3.5, 5.6, rng.choice(('papier', 'afisz_nieb', 'papier_stary', 'afisz_cz')),
                                        2, 0.8)):
            if rng.random() < 0.35:
                continue
            k_ += 1
            w = fw * wf * rng.uniform(0.85, 1.0)
            o = c0 + n * 0.004 * k_ + t * jit(0.06)
            dz = jit(0.35)
            if rng.random() < 0.5:
                z1 = z0 + (z1 - z0) * rng.uniform(0.55, 0.8)
            put(m, [o - t * w / 2 + Vector((0, 0, z0 + dz)), o + t * w / 2 + Vector((0, 0, z0 + dz)),
                    o + t * w / 2 + Vector((0, 0, z1 + dz)), o - t * w / 2 + Vector((0, 0, z1 + dz))], [[0, 1, 2, 3]])
            if m in ('papier', 'papier_stary'):
                for i in range(lines):
                    zz = z1 + dz - 0.3 - i * (z1 - z0 - 0.4) / lines
                    ww = w * rng.uniform(0.45, 0.75)
                    oo = o + n * 0.01
                    put('druk', [oo - t * ww / 2 + Vector((0, 0, zz - 0.05)), oo + t * ww / 2 + Vector((0, 0, zz - 0.05)),
                                 oo + t * ww / 2 + Vector((0, 0, zz + 0.05)), oo - t * ww / 2 + Vector((0, 0, zz + 0.05))],
                        [[0, 1, 2, 3]])
    lathe('belki', (0, 0, 6.25), [(R + 0.05, 0), (R + 0.25, 0.15), (R + 0.25, 0.3)], 8, False, True, a0=math.pi / 8)
    # wide flared slate roof
    lathe('dach', (0, 0, 6.55), [(2.3, -0.1), (2.25, 0.1), (1.5, 0.55), (0.6, 1.25), (0.3, 1.5)], 8, cap0=True,
          cap1=True, a0=math.pi / 8)
    lathe('dach_listwy', (0, 0, 6.55), [(1.8, 0.33), (1.8, 0.43)], 8, False, False, a0=math.pi / 8)
    lantern(0, 0, 8.05, 0.85, cap='dach')
    LIGHTS[GRP[0]] = Vector((0, 0, 8.5))
    tuft('lisc', 1.3, -0.9, 0.55)


def v2_beczki():
    """Three iron-hooped barrels on a two-tier dressed-stone plinth (stand it against a wall, back = +Y), linked by
    short iron overflow pipes; an iron downpipe with a funnel feeds the top barrel; brass-coloured tap and pail."""
    # plinth
    bx('kamien_brudny', -2.3, 2.3, -1.0, 1.0, 0, 0.55, bottom=False)
    bx('zaciek', -2.32, 2.32, -1.02, 1.02, 0, 0.2, top=False)
    bx('kamien', -1.1, 1.1, -0.2, 1.0, 0.55, 1.4)
    bx('kamien_jasny', -2.35, 2.35, -1.05, 1.05, 0.5, 0.62, top=False)
    barrel(0, 0.35, 1.4, 1.8, 0.75, water=True, lid=False)
    barrel(-1.55, -0.1, 0.55, 1.9, 0.78, lid=True)
    barrel(1.55, -0.1, 0.55, 1.9, 0.78, lid=False, water=True)
    for s in (-1, 1):
        beam('zelazo', (s * 0.6, 0.15, 1.75), (s * 1.0, 0.0, 2.15), 0.1, 0.1, dirt=False)
    bx('kamien_brudny', -0.45, 0.85, 1.0, 1.75, 0, 6.0)          # wall pier the pipe is clamped to
    bx('kamien', -0.55, 0.95, 0.95, 1.8, 6.0, 6.25, bottom=True)
    bx('zaciek', -0.47, 0.87, 0.98, 1.77, 0, 0.3, top=False)
    streak((0.0, 0.99, 5.9), (0, -1, 0), 0.3, 2.0)
    # downpipe from 6.4 down the back into the top barrel
    tube('zelazo', (0.2, 0.8, 7.0), (0.2, 0.8, 3.9), 0.14, 6)
    tube('zelazo', (0.2, 0.8, 3.9), (0.05, 0.45, 3.35), 0.14, 6)
    lathe('zelazo', (0.2, 0.8, 6.9), [(0.14, 0), (0.42, 0.5), (0.45, 0.55)], 6, cap0=False, cap1=False)
    for z in (4.5, 5.7):
        beam('zelazo', (0.2, 0.62, z), (0.2, 1.02, z), 0.08, 0.08, dirt=False)       # pier clamps
    # taps and a pail
    for x in (-1.55, 1.55):
        beam('afisz_zl', (x, -0.85, 0.95), (x, -1.1, 0.9), 0.08, 0.08, dirt=False)
    bucket(1.55, -1.45, 0, 0.36, 0.6, water=True)
    lathe('zelazo', (-1.0, -1.65, 0), [(0.28, 0), (0.33, 0.5)], 7, cap0=True, cap1=False)
    moss(-2.1, -0.85, 0.5, 0.25, 0.3)
    moss(1.9, 0.9, 0.55, 0.25, 0.3)
    tuft('lisc', -2.5, 0.2, 0.55)


def v2_wozek():
    """Peddler's booth on two wheels: plank box with a shingled slate gable, front counter flap folded down on chains,
    upper dark-blue shutter propped up as an awning, shelves of jars and bottles, lantern on the corner post."""
    BW, BD, BZ, BH = 3.6, 2.0, 1.4, 2.3
    beam('belki', (-BW / 2 - 0.3, 0.1, 1.15), (BW / 2 + 0.3, 0.1, 1.15), 0.22, 0.22, dirt=False)
    for s in (-1, 1):
        wheel((s * (BW / 2 + 0.32), 0.1, 1.15), 'x', 1.15, 0.24, 10, 'deski_ciemne', 12)
    bx('deski_ciemne', -BW / 2, BW / 2, -BD / 2, BD / 2, BZ, BZ + 0.15, bottom=True, dirt=False)
    bx('deski', -BW / 2, BW / 2, BD / 2 - 0.12, BD / 2, BZ + 0.15, BZ + BH, dirt=False)          # back wall
    for s in (-1, 1):
        bx('deski', s * BW / 2 - 0.12 * (s > 0), s * BW / 2 + 0.12 * (s < 0), -BD / 2, BD / 2, BZ + 0.15, BZ + BH,
           dirt=False)
    bx('deski', -BW / 2, BW / 2, -BD / 2, -BD / 2 + 0.12, BZ + 0.15, BZ + 0.75, dirt=False)       # front low wall
    for x in (-BW / 2 + 0.08, BW / 2 - 0.08):
        bx('belki', x - 0.12, x + 0.12, -BD / 2 - 0.05, -BD / 2 + 0.19, BZ, BZ + BH + 0.1, dirt=False)
    bx('belki', -BW / 2, BW / 2, -BD / 2 - 0.05, -BD / 2 + 0.19, BZ + BH - 0.12, BZ + BH + 0.1, dirt=False)
    # shelves with jars and bottles
    for z in (BZ + 0.75, BZ + 1.45):
        bx('deski_ciemne', -BW / 2 + 0.12, BW / 2 - 0.12, -0.1, BD / 2 - 0.12, z, z + 0.08, dirt=False)
        for k in range(5):
            x = -1.3 + k * 0.65 + jit(0.08)
            if (k + int(z * 10)) % 2:
                lathe('glina', (x, 0.35, z + 0.08), [(0.16, 0), (0.22, 0.2), (0.16, 0.4), (0.1, 0.45)], 6, False, True)
            else:
                lathe('szklo', (x, 0.35, z + 0.08), [(0.13, 0), (0.13, 0.32), (0.05, 0.45), (0.05, 0.58)], 6, False,
                      True)
    # counter flap folded down to the front, chains
    with frame(xform((0, -BD / 2, BZ + 0.75), (0, 0, 0))):
        bx('farba', -BW / 2 + 0.2, BW / 2 - 0.2, -0.85, 0.0, -0.08, 0.04, bottom=True, dirt=False)
        for x in (-BW / 2 + 0.3, BW / 2 - 0.3):
            beam('zelazo', (x, -0.8, 0.04), (x, 0.0, 0.8), 0.04, 0.04, dirt=False)
    crate(-0.9, -BD / 2 - 0.45, BZ + 0.79, (0.8, 0.6, 0.35), 0.0, fill='jablka')
    crate(0.45, -BD / 2 - 0.45, BZ + 0.79, (0.7, 0.55, 0.3), 0.1, fill='kwiaty_zl')
    lathe('glina', (1.35, -BD / 2 - 0.4, BZ + 0.79), [(0.14, 0), (0.2, 0.18), (0.08, 0.38), (0.08, 0.48)], 6, False,
          True)
    # awning shutter propped up on two sticks
    with frame(xform((0, -BD / 2 - 0.05, BZ + BH), (-1.15, 0, 0))):
        bx('farba', -BW / 2 + 0.05, BW / 2 - 0.05, -0.08, 0.04, -1.35, 0.0, bottom=True, dirt=False)
        for x in (-1.0, 0.0, 1.0):
            bx('deski_ciemne', x - 0.05, x + 0.05, -0.12, -0.08, -1.3, -0.05, dirt=False)
    for x in (-BW / 2 + 0.3, BW / 2 - 0.3):
        beam('belki', (x, -BD / 2 - 0.05, BZ + 0.75), (x, -BD / 2 - 1.18, BZ + BH + 0.55), 0.08, 0.08, dirt=False)
    # gable roof (ridge along x)
    roof_gable(0, 0, BW, BD, BZ + BH + 0.05, 1.2, m='dach', ms='dach_listwy', over=0.3, strips=3)
    for s in (-1, 1):
        prism('deski_ciemne', [(-BD / 2, 0), (BD / 2, 0), (0, 1.15)], 0.1,
              (s * (BW / 2 - 0.06), 0, BZ + BH + 0.05), (0, 0, math.pi / 2))
    # shafts and a prop leg (front -y)
    for s in (-1, 1):
        beam('belki', (s * 0.8, BD / 2 - 0.2, BZ - 0.05), (s * 0.9, -BD / 2 - 2.0, 0.9), 0.16, 0.16)
    beam('belki', (0, -BD / 2 - 1.5, 1.05), (0, -BD / 2 - 1.45, 0.0), 0.16, 0.16)
    beam('belki', (-0.88, -BD / 2 - 1.5, 1.07), (0.88, -BD / 2 - 1.5, 1.07), 0.14, 0.14, dirt=False)
    for x in (-1.2, 1.2):
        beam('belki', (x, BD / 2 - 0.15, BZ), (x, BD / 2 - 0.05, 0.0), 0.16, 0.16)
    # lantern on the front-left corner post
    lantern(-BW / 2 + 0.08, -BD / 2 + 0.07, BZ + BH + 0.1, 0.65, cap='dach', finial=False)
    LIGHTS[GRP[0]] = Vector((-BW / 2 + 0.08, -BD / 2 + 0.07, BZ + BH + 0.45))
    tuft('lisc', 2.4, 1.0, 0.5)


MODELS = {
    '1': [('drogowskaz', 'signpost', 'Drogowskaz z latarnią', v1_drogowskaz, 800),
          ('studnia', 'well', 'Studnia z daszkiem', v1_studnia, 1500),
          ('koryto', 'trough', 'Poidło z pompą', v1_koryto, 1500),
          ('lawka', 'bench', 'Ławka kamienna', v1_lawka, 1500),
          ('slup', 'postercolumn', 'Słup ogłoszeniowy', v1_slup, 1500),
          ('beczki', 'rainbarrels', 'Beczki na deszczówkę', v1_beczki, 1500),
          ('wozek', 'peddlercart', 'Wózek handlarza', v1_wozek, 1500)],
    '2': [('drogowskaz', 'signpost', 'Drogowskaz kamienny', v2_drogowskaz, 800),
          ('studnia', 'well', 'Studnia ośmioboczna', v2_studnia, 1500),
          ('koryto', 'trough', 'Kamienne poidło', v2_koryto, 1500),
          ('lawka', 'bench', 'Ławka z oparciem', v2_lawka, 1500),
          ('slup', 'postercolumn', 'Słup pod łupkiem', v2_slup, 1500),
          ('beczki', 'rainbarrels', 'Beczki na cokole', v2_beczki, 1500),
          ('wozek', 'peddlercart', 'Kram na kołach', v2_wozek, 1500)],
}[BASE]

# street layout for the renders (Blender coords; yaw so the front faces the street centre line y = 0)
PLACE = {
    'drogowskaz': ((-3.4, 9.2), 0.3),
    'studnia': ((-8.5, 0.5), 0.15),
    'koryto': ((-13.0, 9.6), 0.0),
    'lawka': ((8.5, 9.6), 0.0),
    'slup': ((-3.5, -7.0), math.pi),
    'beczki': ((-13.5, -9.8), math.pi),
    'wozek': ((6.0, -4.5), math.pi + 0.35),
}

if V2:
    PLACE['wozek'] = ((6.0, -4.5), 1.05)     # booth counter turned towards the street
for (name, en, label, fn, lim) in MODELS:
    GRP[0] = name
    fn()

# ------------------------------------------------------------------------------------------------ objects
col_exp = bpy.data.collections.new('export')
scene.collection.children.link(col_exp)
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_ren)


def make_obj(name, m, vf):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in vf[0]], [], vf[1])
    me.materials.append(MATS[m])
    me.validate(clean_customdata=False)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    col_exp.objects.link(ob)
    return ob


PARENTS, OBJS, STATS = {}, {}, {}
for (name, en, label, fn, lim) in MODELS:
    par = bpy.data.objects.new('city_street_%s_0%s' % (en, BASE), None)
    par.empty_display_size = 2
    col_exp.objects.link(par)
    PARENTS[name] = par
    OBJS[name] = []
    for (g, m), vf in GEO.items():
        if g != name or not vf[1]:
            continue
        ob = make_obj('mbl_%s_%s__%s' % (name, m, RBX[m]), m, vf)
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
    flag = '' if tris <= lim else '  <-- OVER %d' % lim
    print('MODEL %-10s tris %5d meshes %2d  x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f%s' % (
        name, tris, len(OBJS[name]), mins.x, maxs.x, mins.y, maxs.y, mins.z, maxs.z, flag))
for name, p in LIGHTS.items():
    print('LIGHT %s local Blender (%.2f, %.2f, %.2f) -> Roblox (%.2f, %.2f, %.2f)' % (name, p.x, p.y, p.z, p.x, p.z, -p.y))

if EXPORT:
    for (name, en, label, fn, lim) in MODELS:
        bpy.ops.object.select_all(action='DESELECT') if bpy.context.view_layer.objects.active else None
        for o in bpy.data.objects:
            o.select_set(False)
        PARENTS[name].select_set(True)
        for o in OBJS[name]:
            o.select_set(True)
        out = os.path.join(OUT, '%s_%s.glb' % (VERSION, name))
        bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        print('GLB', out, os.path.getsize(out))

# place on the street for renders
for (name, en, label, fn, lim) in MODELS:
    (x, y), yaw = PLACE[name]
    PARENTS[name].location = (x, y, 0)
    PARENTS[name].rotation_euler = (0, 0, yaw)

# ================================================================================================ RENDER
if RENDERS:
    sc = scene
    sc.render.engine = 'CYCLES'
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
    sc.view_settings.exposure = float(arg('--expo', '0.85'))
    WARM = (1.0, 0.73, 0.43)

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
        far = smooth(60.0, 150.0, math.hypot(x, y * 1.3))
        return -0.05 + far * (14.0 + 10.0 * noise.noise(Vector((x * 0.015, y * 0.015, 3.0))))

    bm = bmesh.new()
    S_, N_ = 5.0, 90
    grid = {}
    for i in range(N_ + 1):
        for j in range(N_ + 1):
            x, y = (i - N_ / 2) * S_, (j - N_ / 2) * S_ + 30
            grid[i, j] = bm.verts.new((x, y, terrain_h(x, y)))
    for i in range(N_):
        for j in range(N_):
            bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    tm = flat_mat('terrain', '#4A6B3A', 0.97)
    mesh_from_bm(bm, tm, 'terrain')

    # cobbled street: individual worn cobble tiles (render only) on a dark joint layer
    joint = flat_mat('joint', '#4E4B47', 0.98)
    cob = [flat_mat('cob%d' % i, c, 0.9) for i, c in enumerate(('#7E7B76', '#6F6C68', '#86827B', '#75716B'))]
    bm = bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((110, 34, 0.1)), verts=r['verts'])
    bmesh.ops.translate(bm, vec=Vector((0, 0, -0.04)), verts=r['verts'])
    mesh_from_bm(bm, joint, 'road')
    bms = [bmesh.new() for _ in cob]
    for i in range(-55, 55):
        for j in range(-17, 17):
            x = i * 1.0 + (0.5 if j % 2 else 0.0)
            b = bms[(i * 7 + j * 13 + (i * j) % 5) % 4]
            r = bmesh.ops.create_cube(b, size=1.0)
            bmesh.ops.scale(b, vec=Vector((0.9, 0.9, 0.12)), verts=r['verts'])
            bmesh.ops.translate(b, vec=Vector((x, j * 1.0 + 0.5, 0.0 + 0.02 * math.sin(i * 1.7 + j))),
                                verts=r['verts'])
    for b, mm in zip(bms, cob):
        mesh_from_bm(b, mm, 'road')

    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_stone = flat_mat('nb_stone', '#6E6B66')
    nb_roof = flat_mat('nb_roof', '#343B47', 0.85)
    nb_roof2 = flat_mat('nb_roof2', '#6E3B30', 0.85)
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 3.0)

    def neighbour(x, y, w, d, h, rot=0.0, roof2=False, tag='nbback'):
        bms = {k: bmesh.new() for k in ('w', 'r', 'b', 'g', 's')}

        def bxx(k, c, s):
            r = bmesh.ops.create_cube(bms[k], size=1.0)
            bmesh.ops.scale(bms[k], vec=Vector(s), verts=r['verts'])
            bmesh.ops.translate(bms[k], vec=Vector(c), verts=r['verts'])
        bxx('s', (0, 0, 2.0), (w + 0.2, d + 0.2, 4.0))
        bxx('w', (0, 0, h / 2 + 2.0), (w, d, h - 4.0))
        bm_r = bms['r']
        v = [bm_r.verts.new(p) for p in ((-w / 2 - 1.2, -d / 2 - 1.0, h - 0.4), (w / 2 + 1.2, -d / 2 - 1.0, h - 0.4),
                                         (w / 2 + 1.2, d / 2 + 1.0, h - 0.4), (-w / 2 - 1.2, d / 2 + 1.0, h - 0.4),
                                         (-w / 2 - 1.2, 0, h + d * 0.85), (w / 2 + 1.2, 0, h + d * 0.85))]
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)):
            bm_r.faces.new([v[i] for i in f])
        for (yy, sg) in ((-d / 2, -1), (d / 2, 1)):
            for zz in (4.1, h * 0.55 + 1.5, h - 0.3):
                bxx('b', (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = int(w / 3.2)
            for k in range(n + 1):
                bxx('b', (-w / 2 + 0.2 + k * (w - 0.4) / n, yy + sg * 0.12, (h + 4.0) / 2), (0.45, 0.3, h - 4.0))
            for k in range(n):
                xx = -w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n
                for zz in (2.2, h * 0.55 + 3.6):
                    if rng.random() < 0.6:
                        bxx('g', (xx, yy + sg * 0.05, zz), (1.3, 0.2, 2.0))
        for k, mm in (('w', nb_wall), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam), ('g', nb_win),
                      ('s', nb_stone)):
            o_ = mesh_from_bm(bms[k], mm, tag)
            o_.location = (x, y, 0)
            o_.rotation_euler = (0, 0, rot)

    # back row (y > 0) with a side lane gap at x ~ -2 (the signpost's crossroads), front row (y < 0)
    for k, x in enumerate((-47, -34.5, -21, -8.5, 11.5, 24, 36.5)):
        neighbour(x + rng.uniform(-0.6, 0.6), 18.0, 12.0, 13, rng.uniform(15, 20), 0, k % 2 == 0, 'nbback')
    bm = bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((8.0, 30.0, 0.1)), verts=r['verts'])
    bmesh.ops.translate(bm, vec=Vector((1.5, 30.0, 0.0)), verts=r['verts'])
    mesh_from_bm(bm, cob[1], 'road')        # side lane behind the signpost (the crossroads)
    for k, x in enumerate((-46, -33, -20.5, -8, 4.5, 17, 30, 43)):
        neighbour(x + rng.uniform(-0.6, 0.6), -18.5, 12.0, 13, rng.uniform(15, 19), 0, k % 2 == 1, 'nbfront')

    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(70):
        x, y = rng.uniform(-160, 160), rng.uniform(60, 190)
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
    for k in range(14):
        a = math.radians(-130 + k * 20 + rng.uniform(-6, 6))
        dd = rng.uniform(400, 540)
        x, y = dd * math.sin(a), dd * math.cos(a)
        h = rng.uniform(230, 380)
        for (mm, r0, dz, cap, hh) in ((peak_m, h * 0.85, h / 2 - 30, False, h),
                                      (snow_m, h * 0.26, h - 30 - h * 0.15, True, h * 0.3)):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(bm, vec=Vector((x, y, dz)), verts=bm.verts)
            mesh_from_bm(bm, mm, 'peak')

    def light(kind, loc, energy, color, size=0.5, rot=None):
        ld = bpy.data.lights.new('L', kind)
        ld.energy = energy
        ld.color = color
        if kind == 'SUN':
            ld.angle = math.radians(3)
        else:
            ld.shadow_soft_size = size
        ob = link_ren(bpy.data.objects.new('L', ld))
        ob.location = loc
        if rot:
            ob.rotation_euler = rot
        return ob

    light('SUN', (0, 0, 60), 2.0, (1.0, 0.667, 0.47), rot=(math.radians(74), 0, math.radians(-55)))
    light('SUN', (0, 0, 60), 1.1, (0.55, 0.62, 0.85), rot=(math.radians(35), 0, math.radians(160)))
    for (name, en, label, fn, lim) in MODELS:
        if name in LIGHTS:
            p = PARENTS[name].matrix_world @ LIGHTS[name]
            light('POINT', tuple(p), 260, WARM, 0.3)
    for x in (-38, 36):       # two street lamps at the ends (render only)
        light('POINT', (x, -9.0, 7.0), 200, WARM, 0.3)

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

    def hide(prefix, flag):
        for ob in col_ren.objects:
            if ob.name.startswith(prefix):
                ob.hide_render = flag

    SHOTS = {
        # 1: 3/4 from the street, evening, player eye-ish height
        '1': dict(loc=(19.0, -10.0, 9.0), target=(-6.0, 1.5, 2.4), lens=21, front=True, back=True),
        # 2: from the other side of the street (backs), game camera
        '2': dict(loc=(-31.0, 18.0, 12.0), target=(0.0, -1.0, 2.2), lens=21, front=True, back=False),
        # 3: detail of the hero pieces (signpost + well) close up
        '3': dict(loc=(3.0, -7.5, 4.6), target=(-7.0, 5.0, 3.9), lens=24, front=True, back=True),
    }
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    for s in RENDERS:
        if s == 'cells':
            continue
        sh = SHOTS[s]
        hide('nbfront', not sh['front'])
        hide('nbback', not sh['back'])
        sc.render.resolution_x, sc.render.resolution_y = 1280, 800
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
    if 'cells' in RENDERS:
        os.makedirs(os.path.join(HERE, 'cells'), exist_ok=True)
        sc.render.resolution_x, sc.render.resolution_y = 800, 800
        only = (arg('--only', '') or '').split(',')
        hide('nbfront', True)
        hide('nbback', False)
        for (name, en, label, fn, lim) in MODELS:
            if only != [''] and name not in only:
                continue
            for n2, obs in OBJS.items():
                for ob in obs:
                    ob.hide_render = n2 != name
            par = PARENTS[name]
            tris, nm, mins, maxs = STATS[name]
            hz = maxs.z
            Mw = par.matrix_world
            tgt = Mw @ Vector((0, 0, hz * 0.45))
            dist = 9.0 + hz * 0.9
            fwd = (Mw.to_3x3() @ Vector((0, -1, 0))).normalized()
            side = (Mw.to_3x3() @ Vector((1, 0, 0))).normalized()
            loc = tgt + fwd * dist * 0.85 + side * dist * 0.5 + Vector((0, 0, dist * 0.32))
            aim(tuple(loc), tuple(tgt), 50)
            sc.render.filepath = os.path.join(HERE, 'cells', '%s_%s.png' % (VERSION, name))
            bpy.ops.render.render(write_still=True)
            print('RENDER', sc.render.filepath)
