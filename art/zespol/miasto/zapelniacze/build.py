"""Zapelniacze miasta (miasto.zapelniacze): eight small set-pieces that fill empty corners of Vaelthorn.

Owner (2026-12-17): "za duzo pustych miejsc" (lawns between houses, bare square corners, river banks). Each scene is
one parent `city_fill_<name>` (an empty) with its meshes as children; base <= 12 x 12 studs, <= 1500 triangles,
at most one PointLight (only where there is fire or a lantern; position written to WPISY.md, not in the GLB).

v1 (the brief list): ogrodek (vegetable patch, picket fence, scarecrow), studnia (windlass well with bucket), pranie
    (washing lines between two poles), drewno (woodpile, stump, axe), woz (two-wheel hay cart), kram (closed street
    stall with awning and barrels), latarnia (stone lantern pillar with a glowing niche and flowers), lipa (bench
    under a small linden).
v2 (other ideas): pasieka (straw skeps on a roofed stand), golebnik (dovecote on a pole), deszczowka (rain barrels
    under a lean-to gutter), koziol (sawhorse with a bow saw in a log), kwiaty (flower stall), warsztat (open-air
    carpenter's bench under a canvas), ognisko (camp fire with a cauldron), kurnik (chicken coop with a run).

1 Blender unit = 1 stud, Z up, scene front faces -Y; each parent's origin = centre of the base at ground level.
GLB exported Y up (Blender (x, y, z) -> GLB (x, z, -y)). Meshes: `<scene>_<material>__<RobloxMaterial>`.

    python3 art/zespol/miasto/zapelniacze/build.py --variant 1|2|3 [--render 1,2,3,cells] [--samples 24] [--no-glb]
"""
import bpy, bmesh, sys, os, math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree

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
V3 = VAR == '3'     # v3: the best 8 of v1 + v2 with the critic's fixes (irregular ground patches, dirt band, ...)
EXPORT = '--no-glb' not in argv
rng = random.Random(9100 + int(VAR))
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


# STYL C palette (docs/wyglad/STYL.md); only flowers, fire and the lantern are saturated / bright
mat('belki', 'Wood', '#3B2A1F', 0.82)
mat('drewno', 'Wood', '#5C4433', 0.85)
mat('drewno_stare', 'Wood', '#6B5B4B', 0.9)       # weathered grey-brown (fences, posts)
mat('deski', 'WoodPlanks', '#5C4433', 0.88)
mat('deski_ciemne', 'WoodPlanks', '#46352A', 0.9)
mat('drzwi', 'WoodPlanks', '#2E2017', 0.88)
mat('okiennice', 'WoodPlanks', '#2F4652', 0.85)
mat('kora', 'Wood', '#4B3A35', 0.95)
mat('sloje', 'Wood', '#9A7E5E', 0.9)              # log ends, fresh cuts
mat('dach', 'Slate', '#343B47', 0.85)
mat('dachowka', 'Slate', '#6E3B30', 0.86)          # red-brown tile (ordinary houses)
mat('kamien', 'Slate', '#8E8C88', 0.88)
mat('kamien_ciemny', 'Slate', '#5E5C59', 0.9)
mat('kamien_jasny', 'Slate', '#A7A49D', 0.86)
mat('bruk', 'Cobblestone', '#7E7B76', 0.9)
mat('ziemia', 'Ground', '#5F5242', 0.98)
mat('grzadka', 'Mud', '#43372B', 0.98)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zelazo', 'Metal', '#2C2D33', 0.5, 0.75)
mat('miedz', 'Metal', '#8A5A3C', 0.4, 0.9)
mat('plotno', 'Fabric', '#A89A7C', 0.98)
mat('plotno_jasne', 'Fabric', '#CFC7B6', 0.98)
mat('tkanina', 'Fabric', '#1E2A44', 0.98)
mat('tkanina_cz', 'Fabric', '#7A3A30', 0.98)
mat('tkanina_nieb', 'Fabric', '#2F4652', 0.98)
mat('tkanina_br', 'Fabric', '#4B3A35', 0.98)
mat('lina', 'Fabric', '#7A6A52', 0.95)
mat('siano', 'Fabric', '#A08C55', 0.98)
mat('slomka', 'Fabric', '#8C7848', 0.98)
mat('lisc', 'Grass', '#3F6136', 0.92)
mat('lisc_jasny', 'Grass', '#557A45', 0.92)
mat('lisc_ciemny', 'Grass', '#2E4A2C', 0.92)
mat('trawa', 'Grass', '#4A6B3A', 0.95)
mat('mech', 'Grass', '#4A5E34', 0.95)
mat('kwiaty_cz', 'SmoothPlastic', '#B5524A', 0.85)
mat('kwiaty_zl', 'SmoothPlastic', '#D9B44A', 0.85)
mat('kwiaty_bi', 'SmoothPlastic', '#D8D2C4', 0.85)
mat('kwiaty_fi', 'SmoothPlastic', '#7A6A9A', 0.85)
mat('marchew', 'SmoothPlastic', '#B0703A', 0.85)
mat('woda', 'Glass', '#17585F', 0.1)
mat('pioro', 'SmoothPlastic', '#8A8C94', 0.9)
mat('pioro_jasne', 'SmoothPlastic', '#D8D2C4', 0.9)
mat('dziob', 'SmoothPlastic', '#C08A3A', 0.7)
mat('sadza', 'Slate', '#1E1C1B', 1.0)
mat('glina', 'SmoothPlastic', '#8A5440', 0.9)
# v3: darker rims of the ground patches and the dirt band on the bottom 0.3 of wood touching the ground
mat('trawa_ciemna', 'Grass', '#38542D', 0.97)
mat('ziemia_ciemna', 'Ground', '#4A3F33', 0.98)
mat('bruk_ciemny', 'Cobblestone', '#5F5C58', 0.92)
mat('brud', 'Wood', '#2E251D', 0.97)
mat('siano_jasne', 'Fabric', '#B09A62', 0.98)     # hay of the v3 cart, the game's colours (R26 v5)
mat('slomka_jasna', 'Fabric', '#C0AB74', 0.98)
mat('ogien', 'Neon', '#FFC070', 0.4, 0, '#FFB050', 4.0)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 3.2)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}            # (scene, material) -> [verts, faces]
CTX = [Matrix()]
GRP = ['misc']
LIGHTS = {}         # scene -> (local position, note)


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
    if V3 and m in WOOD and _upright() and _world_z((x0, y0, z0)) < 0.08 and z1 - z0 > DIRT_H + 0.05:
        e = 0.025
        bx('brud', x0 - e, x1 + e, y0 - e, y1 + e, z0, z0 + DIRT_H, top=False)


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
    if V3 and m in WOOD:
        a, b = (p0, p1) if _world_z(p0) <= _world_z(p1) else (p1, p0)
        wt = (CTX[-1].to_3x3() @ (b - a)).normalized()
        if _world_z(a) < 0.08 and wt.z > 0.5 and L > 0.5:
            e = a + (b - a).normalized() * min(L, DIRT_H / wt.z)
            beam('brud', a, e, w + 0.04, (d if d else w) + 0.04, up=up, ends=False)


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


def log(m_bark, m_end, p0, p1, r, segs=6):
    """Log: bark sides + light cut ends (separate material)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    R = d.to_track_quat('Z', 'Y').to_matrix()
    a0 = rng.uniform(0, 1)
    ring0 = [p0 + R @ Vector((r * math.cos(a0 + 2 * math.pi * i / segs), r * math.sin(a0 + 2 * math.pi * i / segs), 0))
             for i in range(segs)]
    ring1 = [p + d for p in ring0]
    put(m_bark, ring0 + ring1, [[i, (i + 1) % segs, segs + (i + 1) % segs, segs + i] for i in range(segs)])
    put(m_end, ring0, [list(range(segs))[::-1]])
    put(m_end, ring1, [list(range(segs))])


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
    if V3 and m in WOOD and not closed and rot is None and _upright() and _world_z(loc) < 0.08 \
            and prof[0][1] <= 0.05 and prof[-1][1] > DIRT_H + 0.1:
        def r_at(zz):
            for (ra, za), (rb, zb) in zip(prof, prof[1:]):
                if za <= zz <= zb and zb > za:
                    return ra + (rb - ra) * (zz - za) / (zb - za)
            return prof[0][0]
        lathe('brud', loc, [(r_at(0.0) + 0.03, prof[0][1]), (r_at(DIRT_H) + 0.03, DIRT_H)], segs, False, False, a0=a0)


def prism(m, pts2d, depth, loc, rot=(0, 0, 0), open_bottom=False):
    """2D polygon (x, z) extruded along y by depth, centred, then placed. open_bottom drops the side face of the
    first edge (pts2d[0] -> pts2d[1]), for pieces standing on the ground."""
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


RIM = {'trawa': 'trawa_ciemna', 'ziemia': 'ziemia_ciemna', 'bruk': 'bruk_ciemny'}
LIM = 5.95      # half of the 12 x 12 base


def patch(m, rx, ry, z=0.04, n=11, cx=0.0, cy=0.0, wob=0.18):
    """Flat irregular ground patch (n-gon) lying just above the terrain."""
    if V3:
        return patch3(m, rx, ry, z, n, cx, cy)
    sd = rng.uniform(0, 50)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1.0 + wob * noise.noise(Vector((math.cos(a) * 1.3 + sd, math.sin(a) * 1.3, 0.5)))
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a), z))
    put(m, pts, [list(range(n))])


def patch3(m, rx, ry, z, n, cx, cy):
    """v3 patch: vertex radius +-15-20 % (smooth noise + per-vertex jitter), a 0.4 darker rim on the edge, cobble
    patches 30 % smaller; never wider than the 12 x 12 base (scaled, not clamped, so no straight edges)."""
    if m == 'bruk':
        rx, ry = rx * 0.7, ry * 0.7
    n = max(n, 14)
    sd = rng.uniform(0, 50)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.12, 0.12)
        nz = max(-1.0, min(1.0, 2.2 * noise.noise(Vector((math.cos(a) * 1.1 + sd, math.sin(a) * 1.1, 0.5)))))
        k = 1.0 + 0.19 * (0.6 * nz + 0.4 * rng.uniform(-1, 1))
        pts.append(Vector((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a), z)))
    sx = min(1.0, LIM / max(abs(p.x) for p in pts))
    sy = min(1.0, LIM / max(abs(p.y) for p in pts))
    pts = [Vector((p.x * sx, p.y * sy, z)) for p in pts]
    c = Vector((cx, cy, z))
    inner = [c + (p - c) * max(0.2, 1.0 - 0.4 / max((p - c).length, 0.5)) for p in pts]
    put(m, inner, [list(range(n))])
    ring = [p - Vector((0, 0, 0.004)) for p in pts] + [p - Vector((0, 0, 0.004)) for p in inner]
    put(RIM.get(m, m), ring, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])


WOOD = {'belki', 'drewno', 'drewno_stare', 'deski', 'deski_ciemne', 'kora'}
DIRT_H = 0.3


def _world_z(p):
    return (CTX[-1] @ Vector(p)).z


def _upright():
    return (CTX[-1].to_3x3() @ Vector((0, 0, 1))).z > 0.95


def tuft(m, x, y, h=0.9, n=4, z=0.0):
    """Grass tuft: n crossed blades (1 tri each, both sides via two tris)."""
    for k in range(n):
        a = rng.uniform(0, math.pi)
        hh = h * rng.uniform(0.7, 1.2)
        lean = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
        p0 = Vector((x - 0.14 * math.cos(a), y - 0.14 * math.sin(a), z))
        p1 = Vector((x + 0.14 * math.cos(a), y + 0.14 * math.sin(a), z))
        p2 = Vector((x, y, z + hh)) + lean
        put(m, [p0, p1, p2], [[0, 1, 2], [2, 1, 0]])


def flower_clump(x, y, z=0.0, s=1.0, col='kwiaty_cz', leaf='lisc'):
    sphere(leaf, (x, y, z + 0.28 * s), 0.45 * s, 0, (1.0, 1.0, 0.65), lumpy=0.15)
    for k in range(3):
        a = rng.uniform(0, 6.28)
        rr = rng.uniform(0.1, 0.32) * s
        box(col, (x + rr * math.cos(a), y + rr * math.sin(a), z + 0.6 * s), (0.2 * s, 0.2 * s, 0.14 * s),
            (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), a), bottom=False)


def barrel(x, y, z, h=1.8, r=0.75, m='drewno', lid=True, hoops='zelazo', water=False):
    prof = [(r * 0.84, 0), (r * 0.97, h * 0.3), (r, h * 0.5), (r * 0.97, h * 0.7), (r * 0.84, h)]
    lathe(m, (x, y, z), prof, 8, cap0=False, cap1=False)
    if lid:
        cyl('deski_ciemne', (x, y, z + h - 0.06), r * 0.8, 0.1, 8, caps=True)
    elif water:
        cyl('woda', (x, y, z + h - 0.18), r * 0.82, 0.02, 8)
    for t in (0.16, 0.84):
        rr = r * (0.84 + 0.16 * math.sin(math.pi * t)) + 0.04
        lathe(hoops, (x, y, z), [(rr, h * t - 0.07), (rr, h * t + 0.07)], 8, False, False)


def crate(x, y, z, s=(1.4, 1.4, 1.2), yaw=0.0, m='deski'):
    w, d, h = s
    with frame(xform((x, y, z), (0, 0, yaw))):
        bx(m, -w / 2, w / 2, -d / 2, d / 2, 0, h)
        for zz in (0.1, h - 0.1):
            bx('belki', -w / 2 - 0.04, w / 2 + 0.04, -d / 2 - 0.04, d / 2 + 0.04, zz - 0.09, zz + 0.09, top=zz > 0.5)
        beam('belki', (-w / 2 + 0.12, -d / 2 - 0.03, 0.18), (w / 2 - 0.12, -d / 2 - 0.03, h - 0.18), 0.14, 0.06,
             up=(0, -1, 0))


def sack(x, y, z, s=1.0, m='plotno'):
    sphere(m, (x, y, z + 0.5 * s), 0.6 * s, 1, (1.0, 0.85, 0.9), (0, 0, rng.uniform(0, 6)), lumpy=0.08)
    cyl(m, (x, y, z + 1.1 * s), 0.2 * s, 0.35 * s, 5, r2=0.1 * s)
    cyl('lina', (x, y, z + 1.0 * s), 0.22 * s, 0.08 * s, 5, caps=False)


def bucket(x, y, z, r=0.42, h=0.7, m='drewno', handle=True, tilt=(0, 0, 0)):
    with frame(xform((x, y, z), tilt)):
        lathe(m, (0, 0, 0), [(r * 0.82, 0), (r, h)], 7, cap0=True, cap1=False)
        lathe('zelazo', (0, 0, 0), [(r * 0.92 + 0.03, h * 0.55), (r * 0.94 + 0.03, h * 0.65)], 7, False, False)
        if handle:
            pts = [Vector((r * math.cos(a), 0, h + r * 0.9 * math.sin(a))) for a in (0, 0.8, 1.57, 2.35, 3.14)]
            for a_, b_ in zip(pts, pts[1:]):
                beam('zelazo', a_, b_, 0.05, 0.05, up=(0, 1, 0))


def fence_run(p0, p1, h=2.4, step=1.15, m='drewno_stare', pickets=True, gap=None, skip_first=False, skip_last=False):
    """Old picket fence: leaning posts, two rails, pointed pickets of uneven height. gap=(t0, t1) leaves a hole."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    u = d.normalized()
    side = Vector((-u.y, u.x, 0))
    yaw = math.atan2(u.y, u.x)
    nposts = max(1, int(round(L / (3.3 if V3 and not pickets else 2.6))))
    for k in range(nposts + 1):
        t = k / nposts
        if gap and gap[0] < t < gap[1]:
            continue
        if (skip_first and k == 0) or (skip_last and k == nposts):
            continue        # the corner post already stands (previous run)
        c = p0 + d * t
        tilt = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0))
        beam('belki', c - side * 0.05, c + tilt + Vector((0, 0, h + 0.25)), 0.28, 0.28)
    for zz in (h * 0.32, h * 0.78):
        segs = [(0.0, 1.0)] if not gap else [(0.0, gap[0]), (gap[1], 1.0)]
        for a, b in segs:
            beam(m, p0 + d * a + side * 0.18 + Vector((0, 0, zz)),
                 p0 + d * b + side * 0.18 + Vector((0, 0, zz + rng.uniform(-0.12, 0.12))), 0.16, 0.12, up=(0, 0, 1),
                 ends=not V3)
    if not pickets:
        return
    if V3:      # dirt band along the foot of the pickets
        segs = [(0.0, 1.0)] if not gap else [(0.0, gap[0]), (gap[1], 1.0)]
        for a, b in segs:
            beam('brud', p0 + d * a + side * 0.3 + Vector((0, 0, DIRT_H / 2)),
                 p0 + d * b + side * 0.3 + Vector((0, 0, DIRT_H / 2)), 0.15, DIRT_H, up=(0, 0, 1), ends=False)
    n = int(L / step)
    for k in range(n):
        t = (k + 0.5) / n
        if gap and gap[0] - 0.02 < t < gap[1] + 0.02:
            continue
        if rng.random() < 0.06:
            continue      # a missing picket
        c = p0 + d * t + side * 0.3
        hh = h * rng.uniform(0.88, 1.04)
        w = 0.42
        pts = [(-w / 2, 0), (w / 2, 0), (w / 2, hh - 0.22), (0, hh), (-w / 2, hh - 0.22)]
        prism(m, pts, 0.09, tuple(c), (rng.uniform(-0.05, 0.05), rng.uniform(-0.06, 0.06), yaw), open_bottom=True)


def plank_roof(x0, x1, y0, y1, z_lo, z_hi, m='deski_ciemne', n=None, thick=0.18):
    """Pent roof of planks sloping from y0 (z_hi) to y1 (z_lo), planks along the slope."""
    n = n or max(2, int((x1 - x0) / 0.9))
    w = (x1 - x0) / n
    for k in range(n):
        xa = x0 + k * w
        dz = rng.uniform(-0.05, 0.05)
        beam(m, (xa + w / 2, y0, z_hi + dz), (xa + w / 2, y1, z_lo + dz), w - 0.04, thick, up=(0, 0, 1))


def gable_roof(cx, cy, w, d, z0, rise, m='dach', over=0.5, thick=0.2, along='x'):
    """Two-slope roof: ridge along x (or y), eaves at z0, ridge at z0 + rise. Slabs with thickness + ridge board."""
    if along == 'x':
        for s in (-1, 1):
            a = Vector((cx - w / 2 - over, cy + s * (d / 2 + over), z0))
            b = Vector((cx + w / 2 + over, cy, z0 + rise))
            mid_y = (a.y + b.y) / 2
            L = math.hypot(d / 2 + over, rise)
            ang = math.atan2(rise, d / 2 + over)
            box(m, (cx, mid_y, z0 + rise / 2), (w + 2 * over, L, thick), (-s * ang, 0, 0))
        box('belki', (cx, cy, z0 + rise + 0.06), (w + 2 * over + 0.1, 0.3, 0.25))
    else:
        for s in (-1, 1):
            L = math.hypot(w / 2 + over, rise)
            ang = math.atan2(rise, w / 2 + over)
            box(m, (cx + s * (w / 2 + over) / 2, cy, z0 + rise / 2), (L, d + 2 * over, thick), (0, s * ang, 0))
        box('belki', (cx, cy, z0 + rise + 0.06), (0.3, d + 2 * over + 0.1, 0.25))


# ================================================================================================ SCENES v1
def s_ogrodek():
    """Vegetable patch behind a weathered picket fence, gate ajar, scarecrow in a coat and hat."""
    patch('trawa', 5.8, 5.6, 0.02, 12)
    bx('grzadka', -4.6, 4.6, -3.6, 4.4, 0.0, 0.12)
    # fence: 10 x 9, gate gap in the front
    st = 1.32 if V3 else 1.15
    fence_run((-5.0, -4.2, 0), (5.0, -4.2, 0), gap=(0.38, 0.6), step=st)
    fence_run((5.0, -4.2, 0), (5.0, 4.9, 0), step=st, skip_first=V3)
    fence_run((5.0, 4.9, 0), (-5.0, 4.9, 0), pickets=False, skip_first=V3)
    fence_run((-5.0, 4.9, 0), (-5.0, -4.2, 0), pickets=False, skip_first=V3, skip_last=V3)
    # gate swung inwards
    gx = -5.0 + 10 * 0.38
    with frame(xform((gx, -4.0, 0), (0, 0, 0.9))):
        for xx in (0.3, 1.15, 2.0):
            prism('drewno_stare', [(-0.2, 0.2), (0.2, 0.2), (0.2, 1.9), (0, 2.1), (-0.2, 1.9)], 0.09, (xx, 0, 0))
        beam('belki', (0.0, -0.08, 0.6), (2.3, -0.08, 0.6), 0.14, 0.1)
        beam('belki', (0.0, -0.08, 1.6), (2.3, -0.08, 1.6), 0.14, 0.1)
        beam('belki', (0.1, -0.1, 0.6), (2.2, -0.1, 1.6), 0.12, 0.08, up=(0, -1, 0))
    # raised beds: two long rows of cabbages, one of leeks / carrot tops; path between
    for bxx in (-2.6, 0.5):
        bx('grzadka', bxx - 1.1, bxx + 1.1, -2.8, 3.9, 0.12, 0.5)
        beam('deski_ciemne', (bxx - 1.15, -2.85, 0.3), (bxx - 1.15, 3.95, 0.3), 0.12, 0.42)
        beam('deski_ciemne', (bxx + 1.15, -2.85, 0.3), (bxx + 1.15, 3.95, 0.3), 0.12, 0.42)
    for row, xx in enumerate((-3.15, -2.05)):
        for k in range(4):
            y = -2.1 + k * 1.85 + rng.uniform(-0.1, 0.1)
            r = rng.uniform(0.5, 0.62)
            sphere('lisc_jasny' if (k + row) % 2 else 'lisc', (xx, y, 0.5 + r * 0.55), r, 0, (1.15, 1.15, 0.8),
                   (0, 0, rng.uniform(0, 3)), lumpy=0.12)
    for xx in (-0.05, 1.05):
        for k in range(7):
            y = -2.4 + k * 1.0 + rng.uniform(-0.08, 0.08)
            tuft('lisc_jasny' if k % 2 else 'lisc', xx, y, 0.85, 2 if V3 else 3, z=0.5)
            if (k + int(xx > 0.5)) % 4 == 0:
                box('marchew', (xx + 0.15, y - 0.12, 0.52), (0.22, 0.22, 0.12), (0.3, 0.2, 0.4))
    # side bed with flowers along the back fence (colour accent)
    for k in range(3):
        flower_clump(3.4, -2.0 + k * 2.4, 0.12, 1.0, 'kwiaty_zl' if k % 2 else 'kwiaty_cz')
    # tools: watering can + hoe leaning on the fence
    lathe('miedz', (3.6, 3.6, 0.12), [(0.38, 0), (0.4, 0.75), (0.2, 0.85)], 7, cap1=True)
    tube('miedz', (3.95, 3.6, 0.35), (4.55, 3.4, 0.95), 0.07, 4)
    beam('drewno', (4.6, 1.2, 0.05), (4.7, 1.5, 3.4), 0.12, 0.12)
    box('zelazo', (4.6, 1.15, 0.2), (0.5, 0.06, 0.3), (0.2, 0, 0.1))
    # scarecrow (arms droop and the coat hangs, so the pole never reads as a cross)
    with frame(xform((1.9, 2.4, 0.12), (0, 0, -0.35))):
        beam('drewno_stare', (0, 0, 0), (0.05, 0.02, 5.2), 0.22, 0.22)
        lathe('tkanina_br', (0, 0, 2.2), [(0.75, 0), (0.62, 0.9), (0.6, 1.6), (0.35, 1.95)], 6, cap0=False)
        for k in range(3):     # straw sticking out at the hem
            a = 0.6 + k * 2.0
            beam('siano', (0.6 * math.cos(a), 0.6 * math.sin(a), 2.4), (0.85 * math.cos(a), 0.85 * math.sin(a), 1.85),
                 0.14, 0.05)
        for sx in (-1, 1):
            sh = Vector((sx * 0.5, 0, 3.95))
            el = Vector((sx * 1.25, -0.15, 3.35)) if not V3 else Vector((sx * 0.85, -0.12, 3.15))
            hd = Vector((sx * 1.55, -0.25, 2.55)) if not V3 else Vector((sx * 0.98, -0.2, 2.25))
            beam('tkanina_br', sh, el, 0.42, 0.42)
            beam('tkanina_br', el, hd, 0.36, 0.36)
            for j in range(2):
                beam('siano', hd, hd + Vector((sx * rng.uniform(0.05, 0.3), rng.uniform(-0.2, 0.2), -0.55)), 0.1, 0.05)
        box('tkanina_cz', (0, -0.05, 3.85), (0.9, 0.7, 0.32))    # scarf
        sphere('plotno', (0, 0, 4.55), 0.5, 1, (1.0, 0.95, 1.1), lumpy=0.08)
        box('sadza', (-0.17, -0.47, 4.62), (0.12, 0.06, 0.12))
        box('sadza', (0.17, -0.47, 4.62), (0.12, 0.06, 0.12))
        cyl('slomka', (0, 0, 4.98), 0.95, 0.1, 8, rot=(0.12, 0.08, 0))
        cyl('slomka', (0, 0.02, 5.25), 0.45, 0.55, 7, r2=0.2, rot=(0.12, 0.08, 0))
        box('slomka', (0.0, 0.0, 6.0), (0.12, 0.12, 0.12))


def s_studnia():
    """Courtyard well: stone ring, two posts with a little tiled roof, windlass with a crank, rope and bucket."""
    patch('bruk', 5.2, 5.0, 0.03, 12)
    patch('ziemia', 2.6, 2.4, 0.05, 9, -2.8, -2.6)
    R = 1.9
    lathe('kamien', (0, 0, 0), [(R + 0.15, 0), (R + 0.05, 0.5), (R, 2.2), (R - 0.55, 2.2), (R - 0.55, 1.0)], 10,
          cap0=False, cap1=False)
    lathe('kamien_jasny', (0, 0, 0), [(R - 0.6, 2.16), (R + 0.14, 2.16), (R + 0.14, 2.42), (R - 0.6, 2.42)], 10,
          closed=True)
    lathe('mech', (0, 0, 0), [(R + 0.18, 0.0), (R + 0.12, 0.45)], 10, False, False, a0=0.3)
    cyl('woda', (0, 0, 1.1), R - 0.56, 0.02, 10)
    # posts + roof (ridge along x)
    for sx in (-1, 1):
        beam('belki', (sx * (R + 0.25), 0, 0.0), (sx * (R + 0.2), 0.02, 5.6), 0.36, 0.36)
        beam('belki', (sx * (R + 0.25), 0, 4.4), (sx * (R - 0.4), 0, 5.4), 0.18, 0.18, up=(0, 1, 0))
    gable_roof(0, 0, 2 * R + 0.5, 2.4, 5.35, 1.7, 'dachowka', over=0.55, along='x')
    for sx in (-1, 1):     # gable boards
        prism('deski_ciemne', [(-1.2, 0), (1.2, 0), (0, 1.6)], 0.1, (sx * (R + 0.2), 0, 5.45), (0, 0, math.pi / 2))
    # windlass with rope, crank on +x
    tube('drewno', (-(R + 0.05), 0, 4.2), (R + 0.05, 0, 4.2), 0.24, 7)
    tube('lina', (-0.7, 0, 4.2), (0.5, 0, 4.2), 0.31, 7, caps=False)
    if not V3:
        tube('zelazo', (R, 0, 4.2), (R + 0.7, 0, 4.2), 0.06, 4)
        beam('zelazo', (R + 0.7, 0, 4.2), (R + 0.7, -0.15, 3.35), 0.1, 0.1, up=(1, 0, 0))
        tube('drewno', (R + 0.7, -0.15, 3.35), (R + 1.15, -0.15, 3.35), 0.08, 5)
    else:       # short stub, the arm drops forward-down, handle parallel to the axle
        tube('zelazo', (R, 0, 4.2), (R + 0.5, 0, 4.2), 0.06, 4)
        beam('zelazo', (R + 0.5, 0, 4.2), (R + 0.5, -0.75, 3.6), 0.1, 0.1, up=(1, 0, 0))
        tube('drewno', (R + 0.5, -0.75, 3.6), (R + 0.95, -0.75, 3.6), 0.08, 5)
    tube('lina', (0.1, -0.28, 4.1), (0.1, -0.28, 2.75), 0.04, 4, caps=False)
    bucket(0.1, -0.28, 2.05, 0.38, 0.65)
    # second bucket on the rim + a trough and pail by the well
    bucket(-1.2, -1.1, 2.42, 0.36, 0.6, tilt=(0.08, 0, 0.3))
    with frame(xform((3.4, -2.6, 0), (0, 0, 0.35))):
        bx('deski_ciemne', -1.4, 1.4, -0.5, 0.5, 0.0, 0.9, top=False, bottom=False)
        bx('deski_ciemne', -1.4, 1.4, -0.5, 0.5, 0.0, 0.12)
        quad_ = [(-1.3, -0.42, 0.72), (1.3, -0.42, 0.72), (1.3, 0.42, 0.72), (-1.3, 0.42, 0.72)]
        put('woda', quad_, [[0, 1, 2, 3]])
        for sx in (-1, 1):
            bx('belki', sx * 1.45 - 0.1, sx * 1.45 + 0.1, -0.6, 0.6, 0.0, 0.3)
    bucket(-3.3, -2.2, 0.0, 0.42, 0.7, handle=False, tilt=(0, 1.35, 0.4))
    for x, y in ((-3.9, 1.8), (3.6, 2.4), (-1.6, 3.6)):
        tuft('trawa', x, y, 0.8, 4)


def s_pranie():
    """Two forked poles with two sagging lines of washing; basket and a stool below."""
    patch('trawa', 5.6, 3.6, 0.02, 11)
    patch('ziemia', 1.8, 1.2, 0.04, 8, -0.4, -0.9)
    P = [Vector((-5.0, 0.0, 0)), Vector((5.0, 0.3, 0))]
    tops = []
    for i, p in enumerate(P):
        lean = Vector(((-0.25 if i == 0 else 0.25), rng.uniform(-0.1, 0.1), 0))
        top = p + lean + Vector((0, 0, 6.4))
        beam('drewno_stare', p, top, 0.32, 0.32)
        for s in (-1, 1):       # forked top for two lines
            beam('drewno_stare', top - Vector((0, 0, 0.6)), top + Vector((0, s * 0.7, 0.35)), 0.16, 0.16)
        tops.append(top)
        # small stake + guy rope keeping it upright
        st = p + Vector(((-1.0 if i == 0 else 1.0) * 0.6, 0, 0)) + Vector(((-1 if i == 0 else 1) * 0.0, 0, 0))
        st = Vector((p.x + (-0.6 if i == 0 else 0.6), p.y + 0.4, 0))
        beam('drewno', st, st + Vector((0, 0, 0.5)), 0.12, 0.12)
        beam('lina', top - Vector((0, 0, 1.5)), st + Vector((0, 0, 0.45)), 0.05, 0.05, ends=False)
    items = []
    for li, sy in enumerate((-0.62, 0.62)):
        a = tops[0] + Vector((0, sy, 0.25))
        b = tops[1] + Vector((0, sy, 0.25))
        sag = 0.85 + 0.15 * li

        def at(t, a=a, b=b, sag=sag):
            return a + (b - a) * t - Vector((0, 0, sag * 4 * t * (1 - t)))
        N = 6
        for k in range(N):
            beam('lina', at(k / N), at((k + 1) / N), 0.05, 0.05, ends=False)
        items.append(at)
    # washing: sheets (wavy strips), shirts, small cloths; muted palette
    def sheet(at, t0, t1, drop, m):
        n = 4
        for k in range(n):
            ta, tb = t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n
            pa, pb = at(ta), at(tb)
            wav = 0.22 * math.sin(k * 1.9 + t0 * 9)
            c = (pa + pb) / 2 + Vector((0, wav, -drop / 2))
            yaw = math.atan2(pb.y - pa.y, pb.x - pa.x)
            box(m, c, ((pb - pa).length + 0.06, 0.07, drop), (rng.uniform(-0.03, 0.03), 0.0, yaw + 0.35 * math.cos(k * 1.9 + t0 * 9)))
        for t in (t0 + 0.01, t1 - 0.01):
            box('drewno', at(t) + Vector((0, 0, 0.02)), (0.08, 0.12, 0.32))

    def shirt(at, t, m, s=1.0):
        p = at(t)
        pts = [(-0.55, 0), (0.55, 0), (0.55, -1.0), (1.0, -1.05), (1.15, -0.55), (0.62, -0.05) if False else (0.6, 0.0)]
        pts = [(-0.55 * s, -1.9 * s), (0.55 * s, -1.9 * s), (0.58 * s, -0.55 * s), (1.15 * s, -0.75 * s),
               (1.25 * s, -0.25 * s), (0.45 * s, 0.0), (-0.45 * s, 0.0), (-1.25 * s, -0.25 * s), (-1.15 * s, -0.75 * s),
               (-0.58 * s, -0.55 * s)]
        prism(m, pts, 0.08, tuple(p), (0, 0, rng.uniform(-0.25, 0.25)))
        for sx in (-0.4, 0.4):
            box('drewno', p + Vector((sx * s, 0, 0.02)), (0.08, 0.12, 0.3))

    a0, a1 = items
    sheet(a0, 0.08, 0.36, 2.4, 'plotno_jasne')
    shirt(a0, 0.47, 'tkanina_nieb')
    sheet(a0, 0.58, 0.8, 1.6, 'tkanina_cz')
    shirt(a0, 0.9, 'plotno', 0.8)
    shirt(a1, 0.16, 'plotno', 0.85)
    sheet(a1, 0.3, 0.62, 2.8, 'plotno')
    shirt(a1, 0.74, 'tkanina_br', 0.9)
    sheet(a1, 0.82, 0.93, 1.0, 'plotno_jasne')
    # wicker basket with folded laundry + stool
    lathe('slomka', (-0.6, -1.0, 0), [(0.75, 0), (0.95, 0.65), (1.0, 0.75)], 8, cap0=True, cap1=False)
    lathe('drewno', (-0.6, -1.0, 0), [(1.0, 0.7), (1.06, 0.82)], 8, False, False)
    sphere('plotno_jasne', (-0.7, -1.0, 0.75), 0.6, 1, (1.2, 1.0, 0.45), lumpy=0.1)
    box('tkanina_nieb', (-0.25, -1.1, 0.95), (0.7, 0.6, 0.2), (0, 0.15, 0.4))
    with frame(xform((1.4, -1.3, 0), (0, 0, 0.5))):
        cyl('deski', (0, 0, 1.0), 0.55, 0.14, 7)
        for k in range(3):
            a = k * 2.094
            beam('drewno', (0.3 * math.cos(a), 0.3 * math.sin(a), 0.95), (0.5 * math.cos(a), 0.5 * math.sin(a), 0), 0.12,
                 0.12)
    for x, y in ((-4.0, -1.8), (4.4, 2.0), (2.6, 2.4), (-3.0, 2.2)):
        tuft('trawa', x, y, 0.9, 4)


def s_drewno():
    """Woodpile under a lean-to plank roof, chopping stump with the axe in it, split logs and chips."""
    patch('ziemia', 5.4, 4.8, 0.03, 11)
    # lean-to frame (back posts taller), pile 8 long between posts
    X0, X1, YB, YF = -4.4, 4.4, 3.4, 1.2
    for x in (X0, X1):
        beam('belki', (x, YB, 0), (x + jitter(), YB, 4.6), 0.34, 0.34)
        beam('belki', (x, YF - 0.5, 0), (x + jitter(), YF - 0.5, 3.6), 0.3, 0.3)
        beam('belki', (x, YB, 4.5), (x, YF - 1.2, 3.35), 0.24, 0.24, up=(1, 0, 0))
    plank_roof(X0 - 0.5, X1 + 0.5, YB + 0.5, YF - 1.6, 3.4, 4.85, 'deski_ciemne', n=8)
    beam('mech', (X0 - 0.5, YF - 1.55, 3.42), (X1 + 0.5, YF - 1.55, 3.42), 0.3, 0.12)   # moss on the low edge
    # stacked logs: rows of 7 with staggered offsets
    rows = 4
    for r in range(rows):
        n = 8 - (r % 2)
        rad = 0.36
        z = 0.38 + r * 0.66
        for k in range(n):
            x = X0 + 0.65 + k * ((X1 - X0 - 1.3) / 7.0) + (0.4 if r % 2 else 0) + jitter(0.06)
            if r == rows - 1 and k in (2, 6):
                continue
            log('kora', 'slojes' if False else 'sloje', (x, YB - 0.2 + jitter(0.12), z), (x + jitter(0.08), YF - 0.25 + jitter(0.15), z),
                rad * rng.uniform(0.88, 1.1), 6)
    # base sleeper
    beam('belki', (X0 + 0.3, 2.3, 0.05), (X1 - 0.3, 2.3, 0.05), 0.3, 0.12)
    # chopping stump + axe
    sx, sy = 1.6, -2.4
    lathe('kora', (sx, sy, 0), [(1.0, 0.0), (0.82, 0.3), (0.74, 0.7), (0.76, 1.3)], 8, cap0=False, cap1=False)
    cyl('sloje', (sx, sy, 1.32), 0.74, 0.06, 8)
    with frame(xform((sx + 0.15, sy - 0.05, 1.35), (0.0, -0.55, 0.3))):
        prism('zelazo', [(-0.12, 0.0), (0.12, 0.0), (0.22, 0.55), (0.12, 0.62), (-0.12, 0.62), (-0.18, 0.5)], 0.75,
              (0, 0, 0), (0, 0, math.pi / 2))
        beam('drewno', (0, 0.05, 0.5), (0, 0.15, 2.4), 0.16, 0.16)
    # split pieces and a waiting round
    for k in range(7):
        a = rng.uniform(0, 6.28)
        d = rng.uniform(1.2, 2.2)
        x, y = sx + d * math.cos(a), sy + d * math.sin(a)
        if y > 0.4:
            continue
        prism('sloje', [(0, 0), (0.5, 0), (0.1, 0.42)], 1.1, (x, y, 0.0), (0, rng.uniform(-0.2, 0.2), rng.uniform(0, 6)))
    lathe('kora', (-1.8, -2.6, 0), [(0.62, 0), (0.62, 0.95)], 7, cap0=False, cap1=False)
    cyl('sloje', (-1.8, -2.6, 0.97), 0.62, 0.04, 7)
    log('kora', 'sloje', (-3.8, -1.0, 0.36), (-1.6, -0.2, 0.36), 0.36, 6)
    for k in range(10):
        box('sloje', (sx + rng.uniform(-1.5, 1.5), sy + rng.uniform(-1.2, 1.0), 0.06), (0.22, 0.12, 0.06),
            (0, 0, rng.uniform(0, 3)))
    for x, y in ((-4.6, -2.8), (4.6, -1.0), (-0.2, -4.2)):
        tuft('trawa', x, y, 0.9, 4)


def jitter(s=0.12):
    return rng.uniform(-s, s)


def wheel(c, axis, R=1.9, w=0.32, spokes=8, rim='drewno', segs=12):
    """Spoked wooden wheel; the axle runs along world 'x' or 'y'."""
    with frame(xform(c, (0, math.pi / 2, 0) if axis == 'x' else (math.pi / 2, 0, 0))):
        lathe(rim, (0, 0, 0), [(R - 0.3, -w / 2), (R, -w / 2), (R, w / 2), (R - 0.3, w / 2)], segs, closed=True)
        lathe('zelazo', (0, 0, 0), [(R + 0.03, -w / 2 - 0.02), (R + 0.03, w / 2 + 0.02)], segs, False, False)
        cyl('drewno', (0, 0, 0), 0.34, 0.65, 7)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            beam(rim, (0.3 * math.cos(a), 0.3 * math.sin(a), 0), ((R - 0.25) * math.cos(a), (R - 0.25) * math.sin(a), 0),
                 0.16, 0.12, up=(0, 0, 1), ends=False)


HAY = random.Random(4)      # the v3 cart's hay draws from its own stream
HAY_TOP = 5.3431           # the load's top over the ground: the game fits the cart by its height


def spike(m, p, d, L, w, t, up=(0, 0, 1), droop=0.0, body=0.55, flat=False):
    """One flat straw blade: a thin body and a point, its root (open) buried in the hay. d = direction, up = the normal of
    its flat side, droop = how far the point hangs under the line, flat = it lies on something: no underside."""
    p, d, up = Vector(p), Vector(d).normalized(), Vector(up)
    side = d.cross(up).normalized()
    up = side.cross(d).normalized()
    q = p + d * (L * body)
    tip = p + d * L - Vector((0, 0, droop)) + side * HAY.uniform(-0.3, 0.3) * w
    R = lambda c, k: [c - side * w * k / 2, c + side * w * k / 2, c + up * t * k]
    v = R(p, 0.8) + R(q, 1.0) + [tip]
    f = [[a, (a + 1) % 3, 3 + (a + 1) % 3, 3 + a] for a in range(3)] + [[3 + a, 3 + (a + 1) % 3, 6] for a in range(3)]
    mid = (p + q) / 2 + up * t * 0.3
    if (v[1] - v[0]).cross(v[4] - v[0]).dot((v[0] + v[1] + v[4]) / 3 - mid) < 0:
        f = [g[::-1] for g in f]
    put(m, v, f[1:3] + f[4:] if flat else f)


def heap(rings, n=15):
    """One uneven load of hay: courses (z, x0, x1, y half, y middle), each hanging a little over the one under it, its lower
    edge ragged. Flat faces; whole patches of a course are the lighter straw. Returns r(k, i), a point of ring k."""
    P = []
    lump = [HAY.uniform(0.9, 1.06) for _ in range(n)]
    for k, (z, x0, x1, hy, my) in enumerate(rings):
        rag = [HAY.uniform(-0.14, 0.14) if k else 0 for _ in range(n)]
        ang = [2 * math.pi * (i + 0.37 * (k % 2) + HAY.uniform(-0.2, 0.2)) / n for i in range(n)]
        qr = [lump[i] * HAY.uniform(0.95, 1.05) for i in range(n)]
        for lip in (1.0, 0.94) if k else (1.0,):
            row = []
            for i in range(n):
                c, sn = math.cos(ang[i]), math.sin(ang[i])
                q = (abs(c) ** 3 + abs(sn) ** 3) ** (-1 / 3) * qr[i] * lip
                x = (x0 + x1) / 2 + q * c * (x1 - x0) / 2
                y = my + q * sn * hy
                zz = z + rag[i] + (HAY.uniform(0.07, 0.19) if lip < 1 else 0)
                if abs(x) < 2.15 and zz < 2.15:       # the wheels
                    y = max(-1.74, min(1.74, y))
                row.append((x, y, zz))
            P.append(row)
    # ring order: 0 (bed), then for each course its hanging edge and the tucked-in line over it
    out = {'siano_jasne': [], 'slomka_jasna': []}
    v = [q for row in P for q in row] + [(0.35, 0.1, rings[-1][0] + 0.2)]
    for k in range(len(P) - 1):
        patch_ = [HAY.random() < 0.3 for _ in range(n)]
        for i in range(n):
            j = (i + 1) % n
            a, b, c, d = k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i
            f = [[a, b, d], [b, c, d]] if (k + i) % 2 else [[a, b, c], [a, c, d]]
            out['slomka_jasna' if patch_[i] or patch_[i - 1] and k % 2 else 'siano_jasne'] += f
    o = (len(P) - 1) * n
    out['siano_jasne'] += [[o + i, o + (i + 1) % n, len(v) - 1] for i in range(n)]
    for m, f in out.items():
        used = sorted({i for g in f for i in g})
        put(m, [v[i] for i in used], [[used.index(i) for i in g] for g in f])
    return P


def hay_load():
    """v5: one uneven heap in ragged courses, flat shaded; straw blades lie down its slopes, flat bundles stick out of it by
    0.2-0.4 and uneven bunches come through the rails and over both ends."""
    P = heap(((0.22, -2.75, 2.7, 1.35, 0.0), (0.95, -3.02, 2.85, 1.72, 0.0), (1.55, -3.15, 3.0, 1.88, 0.03),
              (2.05, -2.95, 3.1, 1.95, -0.05), (2.5, -2.05, 2.8, 1.66, 0.1), (2.92, -0.95, 2.3, 1.15, -0.06),
              (3.2, -0.1, 1.5, 0.6, 0.1)))
    pick = lambda: 'slomka_jasna' if HAY.random() < 0.6 else 'siano_jasne'
    # blades lying down the slope, each course over the next one
    for k, cnt in ((3, 6), (5, 9), (7, 9), (9, 8), (11, 5)):
        n = len(P[k])
        for c in range(cnt):
            i = int((c + HAY.uniform(0.1, 0.9)) * n / cnt) % n
            up0, lo0 = Vector(P[min(k + 1, len(P) - 1)][i]), Vector(P[k][i])
            r = Vector((lo0.x * 0.5, lo0.y, 0)).normalized()
            if abs(lo0.x) < 2.3 and lo0.z < 2.2:
                continue
            fall = (lo0 - up0).normalized()
            nrm = (r + Vector((0, 0, 0.9))).normalized()
            nrm = (nrm - fall * nrm.dot(fall)).normalized()
            d = fall + fall.cross(nrm) * HAY.uniform(-0.8, 0.8) + nrm * HAY.uniform(0.12, 0.3)
            spike(pick(), up0 + nrm * 0.03, d, HAY.uniform(0.5, 0.85), HAY.uniform(0.16, 0.28), 0.08, nrm, flat=True)
    # bundles: three or four flat blades out of one root, no two alike
    def bundle(p, d, L, cnt, spread, w, droop=0.0, up=(0, 0, 1)):
        d = Vector(d).normalized()
        side = d.cross(Vector(up)).normalized()
        m = pick()
        for c in range(cnt):
            u = (c - (cnt - 1) / 2) / max(1, cnt - 1) * 2 + HAY.uniform(-0.45, 0.45)
            spike(m if c else 'siano_jasne', Vector(p) + side * u * w * 0.5 - d * 0.3, d + side * u * spread + Vector(up) * HAY.uniform(-0.15, 0.3), (L * HAY.uniform(0.55, 1.1)) + 0.3, w * HAY.uniform(0.55, 1.2),
                  0.06, up, droop * HAY.uniform(0.6, 1.2), HAY.uniform(0.45, 0.7))
    for x, y, z, dx, dy, dz, L in ((-2.35, -1.0, 2.5, -0.8, -0.5, 0.35, 0.4), (-1.2, 0.75, 2.86, -0.6, 0.5, 0.7, 0.35), (0.0, -0.7, 2.98, -0.2, -0.8, 0.45, 0.4),
                                   (1.9, -0.95, 2.75, 0.5, -0.7, 0.4, 0.38), (2.45, 0.8, 2.55, 0.8, 0.5, 0.35, 0.4), (0.8, 1.15, 2.8, 0.2, 0.9, 0.4, 0.35),
                                   (-1.0, -1.6, 2.5, -0.35, -0.9, 0.1, 0.36), (0.9, 1.75, 2.4, 0.3, 0.9, 0.05, 0.36)):
        bundle((x, y, z), (dx, dy, dz), L * 1.55, 2, 0.35, 0.28, 0.1)
    # through the racks and over the ends: own length (0.3-1.0) and own lean
    for x, s, z, L, lean in ((-2.72, -1, 1.7, 0.75, -0.35), (-2.25, -1, 1.28, 0.42, 0.25), (2.35, -1, 1.75, 0.95, 0.2), (2.8, -1, 1.2, 0.35, -0.3),
                             (-2.6, 1, 1.35, 0.5, 0.3), (-2.3, 1, 1.8, 0.9, -0.15), (2.3, 1, 1.3, 0.4, -0.2), (2.75, 1, 1.8, 0.65, 0.4)):
        bundle((x, s * 1.72, z), (lean, s * 0.75, -0.75), L, 3 if L > 0.45 else 2, 0.3, 0.2, 0.12 * L, (0, s * 0.7, 0.7))
    for y, s, z, L, lean in ((-1.15, -1, 1.4, 0.85, -0.2), (-0.2, -1, 1.0, 0.4, 0.35), (0.75, -1, 1.55, 0.65, 0.15), (0.5, 1, 1.7, 0.6, -0.3)):
        bundle((s * 2.85, y, z), (s * 0.75, lean, -0.7), L, 3, 0.3, 0.22, 0.12 * L, (s * 0.7, 0, 0.7))


def hay_spill(x, y, r, yaw, deep=False):
    """A dropped handful: a few flat blades fallen across each other on the ground. One of them roots at the model's lowest
    point (`deep`), as the game fits the model by its whole box."""
    for c in range(4):
        a = yaw + (c - 1.5) * 0.42 + HAY.uniform(-0.15, 0.15) + (math.pi if c == 3 else 0)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        z = -0.2229 if deep and c == 0 else 0.02
        p = Vector((x, y, z)) - d * r * HAY.uniform(0.3, 0.7) + Vector((-math.sin(yaw), math.cos(yaw), 0)) * r * 0.22 * (c - 1.5)
        t = p + d * r * HAY.uniform(0.9, 1.4)
        t.z = 0.035
        spike('slomka_jasna' if c % 2 else 'siano_jasne', p, t - p, (t - p).length, r * HAY.uniform(0.34, 0.5), 0.1 if z > 0 else 0.25, body=0.6, flat=True)


def s_woz():
    """Two-wheeled hay cart resting on its shafts, rack sides, a big lumpy hay load and a pitchfork."""
    patch('ziemia', 5.6, 4.4, 0.03, 11)
    yaw = 0.22
    with frame(xform((0.3, 0.2, 0), (0, 0, yaw))):
        tilt = -0.13      # shafts rest on the ground: the bed tips forward (-x)
        R = 2.0
        with frame(xform((0, 0, R), (0, tilt, 0))):
            # bed 6 x 3 (x along the cart)
            bx('deski', -3.0, 3.0, -1.5, 1.5, -0.05, 0.25, bottom=True)
            beam('belki', (-3.4, -0.9, -0.25), (3.2, -0.9, -0.25), 0.26, 0.26)
            beam('belki', (-3.4, 0.9, -0.25), (3.2, 0.9, -0.25), 0.26, 0.26)
            # shafts reaching to the ground at the front (-x)
            for sy in (-0.85, 0.85):
                if V3:      # v5: bent down, the ends lie on the ground
                    beam('drewno', (-3.0, sy, -0.2), (-4.7, sy * 0.86, -0.52), 0.2, 0.2)
                    beam('drewno', (-4.62, sy * 0.866, -0.5), (-6.045, sy * 0.75, -1.14), 0.2, 0.2)
                else:
                    beam('drewno', (-3.0, sy, -0.2), (-6.0, sy * 0.75, -0.6), 0.2, 0.2)
            # rack sides (ladder): rails + rungs, flaring out
            for sy in (-1, 1):
                for zz, out in ((0.25, 0.0), (1.55, 0.35)):
                    beam('drewno_stare', (-3.0, sy * (1.5 + out), zz), (3.0, sy * (1.5 + out), zz), 0.16, 0.16)
                for k in range(7):
                    x = -2.8 + k * 0.93
                    beam('drewno_stare', (x, sy * 1.5, 0.25), (x, sy * 1.85, 1.6), 0.12, 0.12)
            # back board
            bx('deski_ciemne', 2.9, 3.05, -1.45, 1.45, 0.25, 0.95)
            # hay load
            if not V3:
                for (x, y, z, r, s) in ((-1.6, 0.0, 1.4, 1.7, (1.3, 1.25, 0.85)), (0.6, 0.15, 1.55, 1.9, (1.3, 1.15, 0.9)),
                                        (2.2, -0.1, 1.3, 1.5, (1.0, 1.2, 0.8)), (0.0, 0.0, 2.5, 1.3, (1.5, 1.0, 0.7))):
                    sphere('siano', (x, y, z), r, 1, s, (0, 0, rng.uniform(0, 3)), lumpy=0.12)
                for k in range(8):       # loose wisps
                    x = rng.uniform(-2.6, 2.6)
                    y = rng.choice((-1, 1)) * rng.uniform(1.6, 2.0)
                    beam('slomka', (x, y, 1.4), (x + jitter(0.4), y * 1.08, 0.7), 0.12, 0.04)
            else:
                hay_load()
                hay = [g[0] for (grp, m), g in GEO.items() if grp == 'woz' and m in ('siano_jasne', 'slomka_jasna')]
                hi = max(q.z for vs in hay for q in vs)
                for vs in hay:
                    for q in vs:
                        if q.z > 4.0:
                            q.z = 4.0 + (q.z - 4.0) * (HAY_TOP - 4.0) / (hi - 4.0)
                for _ in range(94):      # the old load's draws: everything built after it stays as it was
                    rng.random()
        # wheels on the axle (axle at bed underside)
        for sy in (-1, 1):
            wheel((0.0, sy * 1.95, R), 'y', R, 0.3, 8)
        tube('belki', (0, -2.1, R), (0, 2.1, R), 0.16, 6)
    # hay dropped on the ground + pitchfork leaning on the wheel
    if V3:
        for k, (x, y, r) in enumerate(((-2.7, -2.6, 0.75), (-1.5, -3.15, 0.5), (1.9, -2.85, 0.7), (-3.3, 1.9, 0.6), (3.1, 2.5, 0.55))):
            hay_spill(x, y, r, 1.3 * k, k == 0)
    else:
        for x, y in ((-2.6, -2.9), (1.8, -3.2)):
            sphere('siano', (x, y, 0.0), 0.7, 1, (1.4, 1.0, 0.5), lumpy=0.15)
    base = Vector((4.9, -1.6, 0.0))
    topp = Vector((3.5, -0.4, 3.9))
    beam('drewno', base, topp, 0.12, 0.12)
    dvec = (base - topp).normalized()
    head = topp + (base - topp) * 0.0
    for k in (-1, 0, 1):
        o = Vector((-0.6 * dvec.y, 0.6 * dvec.x, 0)) * 0.35 * k
        beam('zelazo', base + o * 0.3, base + o - dvec * 1.0 + Vector((0, 0, 0.0)), 0.05, 0.05)
    for x, y in ((-4.8, 2.6), (4.5, 2.8), (-0.6, 4.0)):
        tuft('trawa', x, y, 0.9, 4)


def s_kram():
    """Closed street stall: plank booth, drop shutters bolted, canvas awning on a plank roof, barrels and crates."""
    patch('bruk', 5.6, 5.2, 0.03, 12)
    W, D = 7.0, 3.6
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2 + 0.6, D / 2 + 0.6
    for (x, y, h) in ((x0, y0, 5.2), (x1, y0, 5.2), (x0, y1, 6.0), (x1, y1, 6.0)):
        beam('belki', (x, y, 0), (x + jitter(0.06), y, h), 0.38, 0.38)
    # counter + closed shutters (front), back and side walls of planks
    bx('deski_ciemne', x0, x1, y0 - 0.15, y0 + 0.35, 0.0, 2.6)
    box('belki', (0, y0 - 0.25, 2.65), (W + 0.3, 0.9, 0.2))
    n = 7
    for k in range(n):
        xa = x0 + 0.2 + k * (W - 0.4) / n
        box('okiennice', (xa + (W - 0.4) / n / 2, y0 + 0.05, 3.85), ((W - 0.4) / n - 0.05, 0.14, 2.3),
            (jitter(0.015), 0, 0))
    for zz in (3.0, 4.7):
        box('belki', (0, y0 - 0.06, zz), (W - 0.3, 0.12, 0.18))
    box('zelazo', (0.0, y0 - 0.16, 3.85), (0.9, 0.1, 0.2))            # bolt bar
    box('zelazo', (0.25, y0 - 0.25, 3.68), (0.26, 0.12, 0.32))         # padlock
    bx('deski', x0 + 0.1, x1 - 0.1, y1 - 0.12, y1 + 0.12, 0.0, 5.9)
    for x in (x0, x1):
        bx('deski', x - 0.1, x + 0.1, y0 + 0.2, y1, 0.0, 5.0)
    # pent plank roof + striped canvas awning sloping out over the front
    plank_roof(x0 - 0.4, x1 + 0.4, y1 + 0.5, y0 - 0.3, 5.2, 6.15, 'deski_ciemne', n=8)
    for k in range(7):
        xa = x0 - 0.2 + k * (W + 0.4) / 7
        m = 'tkanina' if k % 2 else 'plotno'
        quad = [(xa, y0 - 0.25, 5.25), (xa + (W + 0.4) / 7, y0 - 0.25, 5.25), (xa + (W + 0.4) / 7, y0 - 2.4, 4.3),
                (xa, y0 - 2.4, 4.3)]
        put(m, quad, [[0, 1, 2, 3], [3, 2, 1, 0]])
        # scalloped valance
        pts = [(0, 0), ((W + 0.4) / 7, 0), ((W + 0.4) / 7, -0.45), ((W + 0.4) / 14, -0.75), (0, -0.45)]
        prism(m, pts, 0.04, (xa, y0 - 2.4, 4.3), (0, 0, 0))
    for x in (x0 - 0.1, x1 + 0.1):   # awning poles
        beam('drewno', (x, y0 - 2.35, 0.0), (x, y0 - 2.35, 4.35), 0.16, 0.16)
    lx, ly = x0 + 0.5, y0 - 2.2       # small lantern (Neon only) on a hook under the awning edge
    beam('metal', (x0 - 0.1, ly, 4.1), (lx, ly, 4.1), 0.08, 0.08)
    beam('metal', (lx, ly, 4.1), (lx, ly, 3.75), 0.05, 0.05)
    cyl('metal', (lx, ly, 3.62), 0.28, 0.26, 4, r2=0.06, rot=(0, 0, math.pi / 4))
    box('okna', (lx, ly, 3.2), (0.34, 0.34, 0.55))
    box('metal', (lx, ly, 2.88), (0.44, 0.44, 0.08))
    # sign board above (blank but with a painted ring of gold)
    box('deski', (0, y0 - 0.1, 5.75), (2.4, 0.12, 0.7))
    cyl('kwiaty_zl', (0, y0 - 0.18, 5.75), 0.24, 0.04, 8, rot=(math.pi / 2, 0, 0))
    # barrels, crates, sacks around the closed stall
    barrel(-4.6, -1.0, 0, 1.8, 0.72)
    barrel(-4.4, 0.6, 0, 1.5, 0.62)
    barrel(-4.5, -1.0, 1.8, 1.0, 0.45, lid=True)
    crate(4.6, -1.6, 0, (1.4, 1.4, 1.2), 0.2)
    crate(4.55, -1.5, 1.2, (1.1, 1.1, 0.9), -0.15)
    sack(4.3, 0.4, 0, 0.9)
    sack(2.6, -3.2, 0, 0.8, 'plotno_jasne')
    barrel(-2.2, -3.3, 0, 1.6, 0.64, lid=True)


def s_latarnia():
    """Stone lantern pillar: stepped plinth, tapering shaft, glowing niche behind an iron grille, stone cap with a
    ball (no cross, no symbols), flower clumps around and a little wooden bench."""
    patch('trawa', 5.0, 5.0, 0.02, 11)
    patch('bruk', 2.6, 2.6, 0.04, 8)
    bx('kamien_ciemny', -1.9, 1.9, -1.9, 1.9, 0.0, 0.55)
    bx('kamien', -1.45, 1.45, -1.45, 1.45, 0.55, 1.1)
    # tapering shaft (frustum) with a chamfered base ring
    lathe('kamien', (0, 0, 1.1), [(1.25, 0), (1.25, 0.35), (0.85, 0.6), (0.78, 4.6)], 4, cap0=False, cap1=False,
          a0=math.pi / 4)
    lathe('kamien_jasny', (0, 0, 1.1), [(0.78, 4.6), (1.2, 4.75), (1.2, 5.05), (0.0, 5.05)], 4, cap0=False, a0=math.pi / 4)
    lathe('mech', (0, 0, 1.1), [(1.28, 0.0), (1.28, 0.3)], 4, False, False, a0=math.pi / 4)
    # niche chamber: 4 corner piers, glowing core, iron grille in each opening
    zc = 6.15
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx('kamien_jasny', sx * 0.78 - 0.24, sx * 0.78 + 0.24, sy * 0.78 - 0.24, sy * 0.78 + 0.24, zc, zc + 2.0)
    bx('kamien_ciemny', -0.6, 0.6, -0.6, 0.6, zc, zc + 0.15)
    box('ogien', (0, 0, zc + 0.95), (0.7, 0.7, 1.4))
    cyl('kamien_ciemny', (0, 0, zc + 0.2), 0.42, 0.12, 6)
    for (nx, ny) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        for k in (-1, 0, 1):
            off = k * 0.32
            p = Vector((nx * 0.82 + abs(ny) * off, ny * 0.82 + abs(nx) * off, 0))
            beam('zelazo', p + Vector((0, 0, zc + 0.15)), p + Vector((0, 0, zc + 1.95)), 0.07, 0.07)
        p0 = Vector((nx * 0.82 - abs(ny) * 0.55, ny * 0.82 - abs(nx) * 0.55, zc + 1.0))
        p1 = Vector((nx * 0.82 + abs(ny) * 0.55, ny * 0.82 + abs(nx) * 0.55, zc + 1.0))
        beam('zelazo', p0, p1, 0.07, 0.07)
    # cap: overhanging slab + four-sided pyramid + ball finial
    bx('kamien', -1.3, 1.3, -1.3, 1.3, zc + 2.0, zc + 2.35, bottom=True)
    lathe('dach', (0, 0, zc + 2.35), [(1.6, 0.0), (0.0, 1.9)], 4, cap0=True, a0=math.pi / 4)
    sphere('kamien_jasny', (0, 0, zc + 4.45), 0.32, 1)
    LIGHTS[GRP[0]] = (Vector((0, 0, zc + 1.0)), 'niche lantern, Range 18, Brightness 2.2')
    # flowers and a pot on the plinth steps
    for (x, y, c) in ((-1.55, -2.2, 'kwiaty_cz'), (0.3, -2.4, 'kwiaty_zl'), (1.9, -1.9, 'kwiaty_bi'),
                      (-2.4, 0.6, 'kwiaty_zl'), (2.4, 1.0, 'kwiaty_cz'), (-1.3, 2.3, 'kwiaty_fi')):
        flower_clump(x, y, 0.0, 1.1, c)
    lathe('glina', (0.7, -1.2, 1.1), [(0.25, 0), (0.38, 0.5)], 6, cap0=True, cap1=True)
    flower_clump(0.7, -1.2, 1.4, 0.7, 'kwiaty_cz')
    lathe('glina', (-0.7, -1.2, 1.1), [(0.22, 0), (0.33, 0.45)], 6)
    cyl('slojes' if False else 'kwiaty_bi', (-0.7, -1.2, 1.62), 0.14, 0.12, 5)
    # little bench facing the lantern
    with frame(xform((3.6, -3.4, 0), (0, 0, 0.75))):
        bx('deski', -1.4, 1.4, -0.35, 0.35, 1.0, 1.18)
        for sx in (-1, 1):
            bx('kamien_ciemny', sx * 1.05 - 0.22, sx * 1.05 + 0.22, -0.3, 0.3, 0.0, 1.0)
    for x, y in ((-3.6, -3.0), (3.6, 3.4), (-3.2, 3.6), (0.0, 4.2)):
        tuft('trawa', x, y, 0.9, 4)


def linden(cx, cy, h=7.2, crown_r=3.6):
    """Small linden: flared trunk, three branches, rounded heart-shaped crown of lumpy blobs (two greens)."""
    lathe('kora', (cx, cy, 0), [(0.75, 0), (0.48, 0.5), (0.38, 1.4), (0.34, h * 0.45), (0.25, h * 0.62)], 7, cap0=False)
    for a, l in ((0.4, 2.0), (2.6, 2.2), (4.4, 1.9)):
        p0 = Vector((cx, cy, h * 0.42))
        beam('kora', p0, p0 + Vector((l * math.cos(a), l * math.sin(a), 1.7)), 0.26, 0.26)
    zc = h * 0.75
    blobs = [((0, 0, 0.6), 1.0, 'lisc'), ((1.6, 0.4, 0.0), 0.72, 'lisc_jasny'), ((-1.5, 0.3, 0.1), 0.75, 'lisc'),
             ((0.2, -1.3, -0.1), 0.7, 'lisc_jasny'), ((-0.3, 1.4, 0.2), 0.7, 'lisc_ciemny'),
             ((0.6, 0.2, 1.9), 0.62, 'lisc_jasny'), ((-0.9, -0.6, -1.0), 0.55, 'lisc_ciemny'),
             ((1.1, -0.7, -0.9), 0.55, 'lisc')]
    for (dx, dy, dz), s, m in blobs:
        r = crown_r * s * 0.72
        sphere(m, (cx + dx * crown_r * 0.62, cy + dy * crown_r * 0.62, zc + dz), r, 1, (1.0, 1.0, 0.82),
               (0, 0, rng.uniform(0, 6)), lumpy=0.13)


def s_lipa():
    """Bench under a small linden: stone curb around the roots, plank bench with backrest, a basket left on it."""
    patch('trawa', 5.2, 5.2, 0.02, 12)
    patch('ziemia', 2.0, 1.6, 0.04, 9, 0.0, -2.0)
    linden(0.4, 1.0, 7.6, 3.4)
    lathe('kamien_ciemny', (0.4, 1.0, 0), [(1.4, 0), (1.4, 0.45), (1.05, 0.45), (1.05, 0.1)], 8, False, False)
    lathe('mech', (0.4, 1.0, 0), [(1.45, 0.0), (1.45, 0.2)], 8, False, False)
    # bench in front, facing -y
    with frame(xform((0.0, -1.4, 0), (0, 0, 0.0))):
        for k in range(3):
            bx('deski', -2.4, 2.4, -0.55 + k * 0.38, -0.55 + k * 0.38 + 0.32, 1.25, 1.42)
        for sx in (-1.9, 1.9):
            beam('belki', (sx, -0.45, 0), (sx, -0.45, 1.25), 0.24, 0.24)
            beam('belki', (sx, 0.45, 0), (sx, 0.55, 2.9), 0.24, 0.24)
            beam('belki', (sx, -0.55, 1.2), (sx, 0.55, 1.2), 0.2, 0.2)
        for zz in (2.05, 2.65):
            box('deski', (0, 0.58, zz), (4.8, 0.12, 0.34), (-0.12, 0, 0))
        beam('belki', (-1.9, 0.0, 0.35), (1.9, 0.0, 0.35), 0.16, 0.16)
        # basket with apples on the bench
        lathe('slomka', (1.3, -0.15, 1.42), [(0.32, 0), (0.45, 0.42)], 7, cap0=True, cap1=False)
        for k in range(3):
            sphere('kwiaty_cz', (1.3 + jitter(0.15), -0.15 + jitter(0.15), 1.86), 0.15, 0)
    for (x, y, c) in ((-3.6, -1.6, 'kwiaty_zl'), (3.8, -0.8, 'kwiaty_bi'), (-3.2, 2.8, 'kwiaty_cz')):
        flower_clump(x, y, 0.0, 1.0, c)
    for x, y in ((-4.2, 0.4), (4.4, 2.6), (2.6, 4.2), (-1.8, 4.4), (3.0, -3.6)):
        tuft('trawa', x, y, 1.0, 4)


# ================================================================================================ SCENES v2
def s_pasieka():
    """Apiary: three straw skeps on a plank shelf under a little pent roof, a box hive, lavender, a bee-keeper's
    hat and smoker on a stump."""
    patch('trawa', 5.6, 5.0, 0.02, 11)
    patch('ziemia', 4.2, 1.6, 0.04, 9, 0.0, -1.8)
    X0, X1, Y = -3.6, 3.6, 1.3
    for x in (X0, 0.0, X1):
        beam('belki', (x, Y - 0.7, 0), (x + jitter(0.05), Y - 0.7, 3.6), 0.3, 0.3)
        beam('belki', (x, Y + 0.9, 0), (x + jitter(0.05), Y + 0.9, 4.2), 0.3, 0.3)
    for zz in (1.1,):
        bx('deski', X0 - 0.3, X1 + 0.3, Y - 1.0, Y + 1.1, zz, zz + 0.18)
        beam('belki', (X0 - 0.3, Y - 0.7, zz - 0.1), (X1 + 0.3, Y - 0.7, zz - 0.1), 0.2, 0.2)
        beam('belki', (X0 - 0.3, Y + 0.9, zz - 0.1), (X1 + 0.3, Y + 0.9, zz - 0.1), 0.2, 0.2)
    plank_roof(X0 - 0.6, X1 + 0.6, Y + 1.5, Y - 1.5, 3.45, 4.35, 'dachowka', n=8)
    beam('mech', (X0 - 0.6, Y - 1.45, 3.47), (X1 + 0.6, Y - 1.45, 3.47), 0.28, 0.1)
    bx('deski_ciemne', X0 - 0.2, X1 + 0.2, Y + 1.0, Y + 1.15, 0.0, 4.1)       # back wall boards
    for x in (-2.4, 0.0 + 1.2, 2.4 - 0.0):
        pass
    for x in (-2.4, -0.2, 2.1):
        prof = [(0.95, 0), (1.0, 0.25), (0.95, 0.7), (0.8, 1.1), (0.52, 1.45), (0.2, 1.65), (0.0, 1.7)]
        lathe('slomka', (x, Y + 0.05, 1.29), prof, 9, cap0=True, a0=rng.uniform(0, 1))
        for zz, rr in ((0.25, 1.03), (0.72, 0.98), (1.12, 0.83)):     # coil bands
            lathe('siano', (x, Y + 0.05, 1.29), [(rr, zz - 0.06), (rr + 0.02, zz + 0.06)], 9, False, False)
        box('sadza', (x, Y - 0.92, 1.42), (0.32, 0.08, 0.2))           # flight entrance
    # box hive on the grass
    with frame(xform((-3.2, -2.4, 0), (0, 0, 0.25))):
        for sx in (-1, 1):
            for sy in (-1, 1):
                bx('belki', sx * 0.65 - 0.1, sx * 0.65 + 0.1, sy * 0.55 - 0.1, sy * 0.55 + 0.1, 0, 0.5)
        bx('deski', -0.8, 0.8, -0.7, 0.7, 0.5, 1.4)
        bx('deski_ciemne', -0.82, 0.82, -0.72, 0.72, 1.4, 2.2)
        gable_roof(0, 0, 1.6, 1.4, 2.2, 0.55, 'dach', over=0.2, thick=0.12, along='x')
        box('sadza', (0, -0.72, 0.62), (0.6, 0.06, 0.1))
    # smoker + hat on a stump
    lathe('kora', (2.8, -2.5, 0), [(0.65, 0), (0.55, 0.3), (0.55, 1.0)], 7, cap0=False, cap1=False)
    cyl('sloje', (2.8, -2.5, 1.02), 0.55, 0.04, 7)
    lathe('miedz', (2.6, -2.45, 1.04), [(0.22, 0), (0.24, 0.55), (0.1, 0.8), (0.04, 0.95)], 6, cap0=False)
    cyl('plotno_jasne', (3.05, -2.6, 1.12), 0.6, 0.08, 8)
    cyl('plotno_jasne', (3.05, -2.6, 1.35), 0.32, 0.4, 7, r2=0.26)
    # lavender + flower clumps (the bees' meadow)
    for k in range(7):
        x = -1.6 + k * 0.7 + jitter(0.1)
        y = -3.8 + jitter(0.3)
        flower_clump(x, y, 0.0, 0.85, 'kwiaty_fi' if k % 3 else 'kwiaty_zl')
    for x, y in ((-4.8, 2.6), (4.8, 2.4), (4.6, -0.4)):
        tuft('trawa', x, y, 0.9, 4)


def s_golebnik():
    """Dovecote: a timber house with a red-brown roof on a tall braced post, ledges, round holes and pigeons."""
    patch('trawa', 4.8, 4.8, 0.02, 11)
    patch('bruk', 1.8, 1.8, 0.04, 8)
    bx('kamien', -0.8, 0.8, -0.8, 0.8, 0.0, 0.6)
    beam('belki', (0, 0, 0.5), (0.05, 0.0, 7.0), 0.5, 0.5)
    for a in (0.0, 2.094, 4.19):    # three angled props (no cross)
        d = Vector((math.cos(a), math.sin(a), 0))
        beam('belki', d * 1.8, Vector((0, 0, 2.6)) + d * 0.25, 0.26, 0.26)
        bx('kamien_ciemny', d.x * 1.8 - 0.3, d.x * 1.8 + 0.3, d.y * 1.8 - 0.3, d.y * 1.8 + 0.3, 0.0, 0.25)
    for a in (0.785, 2.356, 3.93, 5.5):   # brackets under the house
        d = Vector((math.cos(a), math.sin(a), 0))
        beam('belki', Vector((0, 0, 5.6)), d * 1.25 + Vector((0, 0, 6.95)), 0.18, 0.18)
    # house: two storeys of boxes (lower wider), with holes and perch ledges on the front and sides
    Z0 = 7.0
    bx('deski', -1.6, 1.6, -1.3, 1.3, Z0, Z0 + 0.2, bottom=True)          # floor platform
    bx('plotno_jasne', -1.35, 1.35, -1.05, 1.05, Z0 + 0.2, Z0 + 1.8)
    bx('deski_ciemne', -1.45, 1.45, -1.15, 1.15, Z0 + 1.8, Z0 + 1.95, bottom=True)
    bx('plotno_jasne', -1.1, 1.1, -0.85, 0.85, Z0 + 1.95, Z0 + 3.0)
    for (x, z) in ((-0.65, Z0 + 0.75), (0.0, Z0 + 0.75), (0.65, Z0 + 0.75), (-0.4, Z0 + 2.35), (0.4, Z0 + 2.35)):
        yf = -1.06 if z < Z0 + 1.9 else -0.86
        prism('sadza', [(-0.2, 0), (0.2, 0), (0.2, 0.32), (0, 0.48), (-0.2, 0.32)], 0.04, (x, yf, z))
        box('deski_ciemne', (x, yf - 0.22, z - 0.06), (0.5, 0.42, 0.08))
    for sx in (-1, 1):
        prism('sadza', [(-0.2, 0), (0.2, 0), (0.2, 0.32), (0, 0.48), (-0.2, 0.32)], 0.04, (sx * 1.36, 0, Z0 + 0.75),
              (0, 0, math.pi / 2))
        box('deski_ciemne', (sx * 1.58, 0, Z0 + 0.69), (0.42, 0.5, 0.08))
    for sx in (-1, 1):       # corner posts
        for sy in (-1, 1):
            bx('belki', sx * 1.35 - 0.1, sx * 1.35 + 0.1, sy * 1.05 - 0.1, sy * 1.05 + 0.1, Z0 + 0.2, Z0 + 1.8)
    gable_roof(0, 0, 2.2, 1.7, Z0 + 3.0, 1.6, 'dachowka', over=0.45, thick=0.16, along='x')
    for sx in (-1, 1):
        prism('plotno_jasne', [(-0.85, 0), (0.85, 0), (0, 1.55)], 0.05, (sx * 1.1, 0, Z0 + 3.0), (0, 0, math.pi / 2))
    sphere('kamien_jasny', (1.45, 0, Z0 + 4.75), 0.18, 0)                  # roof finial (ball)
    # pigeons: body, head, tail (~40 tris each)

    def pigeon(x, y, z, yaw, m='pioro'):
        with frame(xform((x, y, z), (0, 0, yaw))):
            sphere(m, (0, 0, 0.22), 0.26, 1, (1.35, 0.85, 0.85))
            sphere(m, (0.32, 0, 0.45), 0.14, 0)
            box('dziob', (0.47, 0, 0.43), (0.1, 0.05, 0.05))
            box(m, (-0.42, 0, 0.18), (0.36, 0.22, 0.05), (0, 0.25, 0))
    if not V3:
        pigeon(0.6, -0.35, Z0 + 4.45, 0.4)
        pigeon(-0.8, 0.3, Z0 + 4.35, 2.8, 'pioro_jasne')
        pigeon(0.0, -1.3, Z0 + 0.69, -1.57)
        pigeon(1.4, -2.0, 0.0, 2.2)
        pigeon(-1.6, -2.6, 0.0, 0.8, 'pioro_jasne')
    else:       # only two, x1.5, sitting on the ridge in profile (readable silhouettes against the sky)
        ridge = Z0 + 3.0 + 1.6 + 0.06 + 0.12
        with frame(xform((0.35, 0.0, ridge), (0, 0, 0.15), (1.5, 1.5, 1.5))):
            pigeon(0, 0, 0, 0)
        with frame(xform((-0.75, 0.0, ridge), (0, 0, math.pi - 0.2), (1.5, 1.5, 1.5))):
            pigeon(0, 0, 0, 0, 'pioro_jasne')
    for k in range(5):
        box('slomka', (rng.uniform(-2.6, 2.6), rng.uniform(-3.4, -1.4), 0.05), (0.12, 0.12, 0.05))
    for x, y in ((-3.6, 1.8), (3.4, 2.4), (-2.8, -3.4), (3.8, -2.0)):
        tuft('trawa', x, y, 0.9, 4)


def s_deszczowka():
    """Rain barrels: a narrow lean-to (tool shelter) whose plank gutter feeds two barrels; a ladle and a tub."""
    with frame(xform((-0.35, 0, 0))):     # keeps the big barrel inside the 12 x 12 base
        _deszczowka()


def _deszczowka():
    patch('ziemia', 5.6, 4.4, 0.03, 11)
    X0, X1, YB, YF = -4.4, 4.4, 2.8, 0.6
    bx('deski_ciemne', X0, X1, YB, YB + 0.2, 0.0, 5.2)
    for x in (X0, X1):
        beam('belki', (x, YB + 0.1, 0), (x, YB + 0.1, 5.3), 0.34, 0.34)
        beam('belki', (x, YF, 0), (x + jitter(0.06), YF, 3.6), 0.3, 0.3)
    for k in range(5):        # vertical battens on the back wall
        x = X0 + 0.9 + k * (X1 - X0 - 1.8) / 4
        bx('belki', x - 0.1, x + 0.1, YB - 0.08, YB, 0.0, 5.0)
    plank_roof(X0 - 0.5, X1 + 0.5, YB + 0.6, YF - 0.9, 3.55, 5.5, 'dachowka', n=9)
    # V gutter under the eave, falling to +x, then a spout into the big barrel
    g0, g1 = Vector((X0 - 0.3, YF - 1.1, 3.35)), Vector((X1 + 0.2, YF - 1.1, 3.1))
    for s in (-1, 1):
        beam('deski_ciemne', g0 + Vector((0, s * 0.14, 0)), g1 + Vector((0, s * 0.14, 0)), 0.08, 0.32, up=(0, -s, 1))
    for x in (X0 + 0.5, 0.0, X1 - 0.3):
        beam('zelazo', (x, YF - 1.1, 3.6), (x, YF - 0.9, 3.15), 0.06, 0.06)
    beam('deski_ciemne', (X1 - 0.6, YF - 1.1, 3.1), (X1 - 0.4, YF - 1.6, 2.55), 0.3, 0.12)
    barrel(X1 - 0.5, YF - 1.9, 0.35, 2.1, 0.95, lid=False, water=True)
    bx('belki', X1 - 1.5, X1 + 0.5, YF - 2.9, YF - 0.9, 0.0, 0.35)
    barrel(X1 - 2.6, YF - 1.5, 0.0, 1.9, 0.82, lid=False, water=True)
    barrel(X0 + 1.3, YF + 0.7, 0.0, 1.7, 0.74, lid=True)
    # ladle on the barrel rim, a washing tub, a bucket
    tube('drewno', (X1 - 1.2, YF - 1.9, 2.5), (X1 - 0.2, YF - 2.6, 2.95), 0.05, 4)
    lathe('drewno', (X1 - 1.25, YF - 1.85, 2.3), [(0.05, 0), (0.22, 0.2)], 6, cap0=True, cap1=False)
    lathe('drewno', (-1.4, -2.4, 0), [(0.9, 0), (1.1, 0.6)], 9, cap0=True, cap1=False)
    lathe('zelazo', (-1.4, -2.4, 0), [(1.03, 0.4), (1.06, 0.5)], 9, False, False)
    cyl('woda', (-1.4, -2.4, 0.45), 1.0, 0.02, 9)
    bucket(-3.2, -1.6, 0.0, 0.4, 0.68)
    # tools hanging on the back wall: rake, spade, a coil of rope
    beam('drewno', (-2.6, YB - 0.2, 0.3), (-2.4, YB - 0.2, 4.2), 0.12, 0.12)
    box('zelazo', (-2.4, YB - 0.24, 4.25), (1.0, 0.08, 0.12))
    beam('drewno', (-0.9, YB - 0.2, 1.1), (-0.8, YB - 0.2, 4.4), 0.12, 0.12)
    box('zelazo', (-0.92, YB - 0.24, 0.75), (0.45, 0.06, 0.75))
    lathe('lina', (1.4, YB - 0.25, 3.4), [(0.45, -0.1), (0.6, 0.0), (0.45, 0.1)], 8, closed=True, rot=(math.pi / 2, 0, 0))
    for x, y in ((-4.6, -2.8), (0.8, -3.8), (4.8, -3.6)):
        tuft('trawa', x, y, 0.9, 4)


def s_koziol():
    """Sawhorse with a log half sawn through, a bow saw in the cut, sawdust, stacked rounds and logs waiting."""
    patch('ziemia', 5.4, 4.6, 0.03, 11)
    # A-frame sawhorse (splayed legs, no X)
    with frame(xform((0.0, -0.4, 0), (0, 0, 0.12))):
        L = 4.4
        for sx in (-1, 1):
            x = sx * (L / 2 - 0.4)
            for sy in (-1, 1):
                beam('drewno_stare', (x + sx * 0.25, sy * 0.95, 0), (x, sy * 0.15, 2.3), 0.2, 0.2)
            beam('belki', (x, -0.75, 0.6), (x, 0.75, 0.6), 0.14, 0.14)
        bx('drewno', -L / 2, L / 2, -0.22, 0.22, 2.2, 2.55)
        # the log lying across, with a fresh cut half way
        log('kora', 'sloje', (-3.1, -0.05, 3.15), (3.0, 0.05, 3.15), 0.6, 7)
        box('sadza', (0.9, 0.0, 3.35), (0.08, 1.22, 0.5))      # the kerf
        # bow saw: H-frame with a tensioned cord and a blade in the cut
        with frame(xform((0.9, 0.0, 3.4), (0, 0, math.pi / 2))):
            beam('zelazo', (-1.3, 0, 0.0), (1.3, 0, 0.0), 0.04, 0.16)
            for sx in (-1, 1):
                beam('drewno', (sx * 1.3, 0, -0.15), (sx * 1.2, 0, 1.45), 0.14, 0.14)
            beam('drewno', (-1.25, 0, 0.7), (1.25, 0, 0.7), 0.12, 0.12)
            beam('lina', (-1.22, 0, 1.4), (1.22, 0, 1.4), 0.05, 0.05)
            box('drewno', (0, 0, 1.4), (0.08, 0.5, 0.08))
    # sawdust heap under the cut
    sphere('slomka', (1.0, -0.3, 0.0), 0.7, 1, (1.4, 1.1, 0.35), lumpy=0.2)
    # stacked sawn rounds and waiting logs
    for (x, y, z) in ((-3.3, -2.8, 0.0), (-2.2, -3.0, 0.0), (-2.8, -2.9, 0.9)):
        lathe('kora', (x, y, z), [(0.5, 0), (0.5, 0.88)], 7, cap0=False, cap1=False)
        cyl('sloje', (x, y, z + 0.9), 0.5, 0.04, 7)
    for k, (y, z) in enumerate(((2.2, 0.42), (3.1, 0.42), (2.65, 1.18))):
        log('kora', 'sloje', (-4.2, y, z), (2.8 + jitter(0.4), y + jitter(0.2), z), 0.42, 7)
    for sy in (2.2, 3.1):
        beam('belki', (-3.6, sy - 0.6, 0.0), (-3.6, sy + 0.6, 0.0), 0.25, 0.25)
    # chopping wedge, mallet
    prism('zelazo', [(0, 0), (0.5, 0), (0.25, 0.7)], 0.3, (3.4, -2.6, 0.0), (0, 0, 0.6))
    tube('drewno', (3.6, -1.3, 0.25), (3.6, -0.0, 0.3), 0.32, 7)
    tube('drewno', (3.6, -0.65, 0.3), (4.6, 0.3, 0.12), 0.07, 4)
    for x, y in ((-4.6, -0.5), (4.6, 2.8), (4.4, -3.6)):
        tuft('trawa', x, y, 0.9, 4)


def s_kwiaty():
    """Flower stall: a little hand cart with stepped shelves of buckets full of flowers, canvas sunshade on a pole,
    a stool and loose bunches on the ground."""
    patch('bruk', 5.2, 4.6, 0.03, 11)
    with frame(xform((0.0, 0.6, 0), (0, 0, -0.1))):
        # cart bed with three steps
        bx('deski', -2.8, 2.8, -1.4, 1.4, 1.2, 1.45, bottom=True)
        bx('deski_ciemne', -2.8, 2.8, 0.0, 1.4, 1.45, 2.25)
        bx('deski_ciemne', -2.8, 2.8, 0.8, 1.4, 2.25, 3.0)
        for sx in (-1, 1):
            wheel((sx * 3.05, -0.3, 1.0), 'x', 1.0, 0.18, 6, segs=8)
        tube('belki', (-3.1, -0.3, 1.0), (3.1, -0.3, 1.0), 0.1, 5)
        for sx in (-1, 1):
            beam('belki', (sx * 2.6, 1.3, 0.0), (sx * 2.6, 1.3, 1.25), 0.22, 0.22)
        for sx in (-1.9, 1.9):
            beam('drewno', (sx, 1.3, 1.3), (sx * 0.9, 2.9, 1.55), 0.14, 0.14)
        # buckets of flowers on each step
        cols = ['kwiaty_cz', 'kwiaty_zl', 'kwiaty_bi', 'kwiaty_fi']
        k = 0
        for (yy, zz, n) in ((-0.75, 1.45, 4), (0.4, 2.25, 4), (1.1, 3.0, 3)):
            for i in range(n):
                x = -2.2 + i * (4.4 / max(1, n - 1)) + jitter(0.06)
                lathe('miedz' if (i + n) % 2 else 'drewno', (x, yy, zz), [(0.28, 0), (0.36, 0.5)], 6, cap0=True, cap1=False)
                c = cols[k % 4]
                k += 1
                sphere('lisc', (x, yy, zz + 0.75), 0.42, 0, (1.0, 1.0, 0.8), lumpy=0.12)
                for j in range(3):
                    a = j * 2.09 + rng.uniform(-0.3, 0.3)
                    box(c, (x + 0.24 * math.cos(a), yy + 0.24 * math.sin(a), zz + 1.02 + jitter(0.08)), (0.24, 0.24, 0.16),
                        (jitter(0.4), jitter(0.4), a), bottom=False)
        # canvas sunshade: pole + square tilted sheet
        beam('drewno', (2.5, 1.2, 1.45), (2.45, 1.2, 5.6), 0.14, 0.14)
        with frame(xform((1.0, 0.4, 5.3), (0.18, -0.12, 0))):
            for k2 in range(4):
                m = 'tkanina_cz' if k2 % 2 else 'plotno_jasne'
                xa = -2.4 + k2 * 1.2
                put(m, [(xa, -1.7, 0), (xa + 1.2, -1.7, 0), (xa + 1.2, 1.7, 0), (xa, 1.7, 0)], [[0, 1, 2, 3], [3, 2, 1, 0]])
    # stool, bunches on the ground, a basket
    with frame(xform((-3.6, -2.4, 0), (0, 0, 0.4))):
        cyl('deski', (0, 0, 1.1), 0.5, 0.12, 7)
        for k in range(3):
            a = k * 2.094
            beam('drewno', (0.28 * math.cos(a), 0.28 * math.sin(a), 1.05), (0.45 * math.cos(a), 0.45 * math.sin(a), 0),
                 0.12, 0.12)
    lathe('slomka', (2.8, -2.6, 0), [(0.6, 0), (0.75, 0.55)], 8, cap0=True, cap1=False)
    flower_clump(2.8, -2.6, 0.35, 0.8, 'kwiaty_zl')
    lathe('glina', (-1.2, -3.0, 0), [(0.3, 0), (0.42, 0.55)], 6)
    flower_clump(-1.2, -3.0, 0.45, 0.8, 'kwiaty_cz')
    lathe('glina', (0.4, -3.2, 0), [(0.25, 0), (0.36, 0.48)], 6)
    flower_clump(0.4, -3.2, 0.4, 0.7, 'kwiaty_fi')


def s_warsztat():
    """Open-air carpenter's corner: a canvas sheet stretched on poles, a workbench with a vice and tools, a grindstone,
    a half-made barrel, planks leaning on a post."""
    patch('ziemia', 5.6, 5.0, 0.03, 11)
    # canvas: tied between 4 poles, higher at the back, sagging
    P = [(-4.4, -2.2, 4.4), (4.4, -2.0, 4.6), (4.4, 3.4, 5.6), (-4.4, 3.2, 5.4)]
    for (x, y, h) in P:
        beam('drewno_stare', (x, y, 0), (x + jitter(0.15), y, h), 0.26, 0.26)
    C = [Vector((x, y, h - 0.1)) for x, y, h in P]
    n = 3
    for i in range(n):
        for j in range(n):
            def pt(u, v):
                a = C[0] + (C[1] - C[0]) * u
                b = C[3] + (C[2] - C[3]) * u
                p = a + (b - a) * v
                return p - Vector((0, 0, 0.5 * math.sin(math.pi * u) * math.sin(math.pi * v)))
            q = [pt(i / n, j / n), pt((i + 1) / n, j / n), pt((i + 1) / n, (j + 1) / n), pt(i / n, (j + 1) / n)]
            put('plotno', q, [[0, 1, 2, 3], [3, 2, 1, 0]])
    for (x, y, h), sx, sy in zip(P, (-1, 1, 1, -1), (-1, -1, 1, 1)):    # guy ropes to pegs
        peg = Vector((x + sx * 1.0, y + sy * 0.9, 0.0))
        beam('lina', (x, y, h - 0.2), peg + Vector((0, 0, 0.3)), 0.05, 0.05, ends=False)
        beam('drewno', peg, peg + Vector((0, 0, 0.4)), 0.12, 0.12)
    # workbench along the back
    with frame(xform((0.0, 1.6, 0), (0, 0, 0.0))):
        bx('deski', -2.8, 2.8, -0.75, 0.75, 2.2, 2.55, bottom=True)
        for sx in (-1, 1):
            for sy in (-1, 1):
                beam('belki', (sx * 2.4, sy * 0.55, 0), (sx * 2.45, sy * 0.6, 2.2), 0.28, 0.28)
            beam('belki', (sx * 2.4, -0.6, 0.6), (sx * 2.4, 0.6, 0.6), 0.18, 0.18)
        bx('deski_ciemne', -2.4, 2.4, -0.6, 0.6, 0.55, 0.7)        # lower shelf
        # vice + plank in it, plane, mallet, chisels
        box('drewno', (-2.6, -0.85, 2.1), (0.5, 0.25, 0.8))
        tube('zelazo', (-2.6, -1.2, 2.25), (-2.6, -0.7, 2.25), 0.06, 4)
        box('deski', (-1.4, -0.3, 2.62), (2.0, 0.5, 0.14), (0, 0, 0.08))
        box('drewno', (0.4, -0.1, 2.72), (0.9, 0.3, 0.3))
        box('zelazo', (0.4, -0.1, 2.9), (0.12, 0.2, 0.1))
        tube('drewno', (1.4, -0.3, 2.75), (1.4, 0.2, 2.75), 0.2, 6)
        tube('drewno', (1.4, -0.05, 2.75), (2.0, -0.5, 2.68), 0.05, 4)
        for k in range(3):
            beam('zelazo', (1.9 + k * 0.18, 0.2, 2.58), (1.9 + k * 0.18, 0.6, 2.58), 0.05, 0.03)
        # shavings
        for k in range(8):
            box('slojes' if False else 'slomka', (rng.uniform(-2.5, 2.5), rng.uniform(-1.4, -0.8), 0.05),
                (0.2, 0.14, 0.05), (0, 0, rng.uniform(0, 3)))
        crate(1.4, 0.0, 0.7, (1.2, 1.0, 0.8), 0.1)
    # grindstone on a frame with a treadle
    with frame(xform((-3.0, -1.0, 0), (0, 0, 0.3))):
        for sy in (-1, 1):
            beam('belki', (-0.9, sy * 0.5, 0), (0.0, sy * 0.5, 1.6), 0.18, 0.18)
            beam('belki', (0.9, sy * 0.5, 0), (0.0, sy * 0.5, 1.6), 0.18, 0.18)
        tube('zelazo', (0, -0.65, 1.6), (0, 0.65, 1.6), 0.06, 4)
        cyl('kamien', (0, 0, 1.6), 0.9, 0.3, 10, rot=(math.pi / 2, 0, 0))
        beam('zelazo', (0, 0.65, 1.6), (0, 0.85, 1.6), 0.06, 0.06)
        beam('zelazo', (0, 0.85, 1.6), (0.35, 0.85, 1.25), 0.06, 0.06)
        bx('belki', -0.9, 0.9, -0.55, 0.55, 0.0, 0.12)
    # half-made barrel: staves standing in a hoop, unbound
    for k in range(9):
        a = 2 * math.pi * k / 9
        c = Vector((2.9, -1.9, 0))
        p0 = c + Vector((0.65 * math.cos(a), 0.65 * math.sin(a), 0))
        p1 = c + Vector((0.55 * math.cos(a) * (1.0 if k % 3 else 1.25), 0.55 * math.sin(a) * (1.0 if k % 3 else 1.25), 1.8))
        beam('drewno', p0, p1, 0.4, 0.08, up=(math.cos(a), math.sin(a), 0))
    lathe('zelazo', (2.9, -1.9, 0), [(0.7, 0.3), (0.7, 0.42)], 9, False, False)
    # planks leaning on the front-right pole
    for k in range(3):
        beam('deski', (3.2 - k * 0.5, -3.3 - k * 0.1, 0.0), (4.15, -2.2, 3.8 - k * 0.3), 0.6, 0.1, up=(0, -1, 0))


def s_ognisko():
    """Camp fire on a cobbled corner: stone ring, burning logs (Neon), an iron tripod with a hanging cauldron, two log
    benches and a small stack of firewood."""
    patch('ziemia', 5.0, 5.0, 0.03, 12)
    patch('bruk', 2.4, 2.4, 0.04, 9)
    # stone ring
    for k in range(9):
        a = 2 * math.pi * k / 9 + jitter(0.08)
        sphere('kamien_ciemny' if k % 3 else 'kamien', (1.35 * math.cos(a), 1.35 * math.sin(a), 0.1), 0.42, 0,
               (1.1, 0.9, 0.7), (0, 0, a), lumpy=0.1)
    cyl('sadza', (0, 0, 0.06), 1.05, 0.04, 8)
    # burning logs (tepee) and flames
    for k in range(4):
        a = k * 1.57 + 0.3
        log('kora', 'sadza', (0.85 * math.cos(a), 0.85 * math.sin(a), 0.1), (0.1 * math.cos(a), 0.1 * math.sin(a), 0.9), 0.17,
            5)
    for (x, y, h, s) in ((0, 0, 1.6, 0.6), (0.25, 0.15, 1.1, 0.4), (-0.25, -0.1, 1.2, 0.42), (0.0, -0.3, 0.9, 0.35)):
        cyl('ogien', (x, y, 0.15 + h / 2), s, h, 5, r2=0.0, rot=(jitter(0.15), jitter(0.15), rng.uniform(0, 3)))
    LIGHTS[GRP[0]] = (Vector((0, 0, 1.6)), 'fire, Range 20, Brightness 2.4, flicker in game')
    # tripod + cauldron
    top = Vector((0, 0, 4.0))
    for k in range(3):
        a = k * 2.094 + 0.5
        beam('zelazo', Vector((1.9 * math.cos(a), 1.9 * math.sin(a), 0)), top, 0.12, 0.12)
    tube('zelazo', top, top - Vector((0, 0, 1.2)), 0.04, 4)
    lathe('metal', (0, 0, 1.85), [(0.25, 0), (0.6, 0.15), (0.7, 0.55), (0.62, 0.9), (0.66, 0.98)], 9, cap0=True, cap1=False)
    cyl('lisc_ciemny', (0, 0, 2.75), 0.6, 0.02, 9)          # stew
    for sx in (-1, 1):       # bail of the cauldron
        beam('zelazo', (sx * 0.68, 0, 2.8), (0, 0, 2.8 + 0.0 + 0.02), 0.04, 0.04)
    # log benches and a ladle
    for (cx, cy, yaw) in ((-0.2, -3.4, 0.1), (-3.3, 0.6, 1.4)):
        d = Vector((math.cos(yaw), math.sin(yaw), 0))
        c = Vector((cx, cy, 0.45))
        log('kora', 'sloje', c - d * 1.9, c + d * 1.9, 0.48, 7)
    tube('drewno', (0.7, -0.5, 2.9), (1.6, -1.2, 3.5), 0.05, 4)
    # firewood stack
    for r in range(3):
        for k in range(4 - r):
            x = 2.6 + (k + r * 0.5) * 0.62
            log('kora', 'sloje', (x, 2.0, 0.3 + r * 0.52), (x + jitter(0.06), 3.6, 0.3 + r * 0.52), 0.3, 6)
    for x, y in ((-4.0, -2.8), (4.2, -2.6), (-3.6, 3.6), (0.8, 4.4)):
        tuft('trawa', x, y, 0.9, 4)


HOLE_X = 0.375


def s_kurnik():
    """Chicken coop on short stilts with a ramp and a nest box, a wattle-fenced run and three hens."""
    patch('ziemia', 5.6, 5.4, 0.03, 12)
    # coop body (back half), front faces -y
    with frame(xform((-1.2, 2.1, 0), (0, 0, 0))):
        for sx in (-1, 1):
            for sy in (-1, 1):
                beam('belki', (sx * 1.9, sy * 1.3, 0), (sx * 1.9, sy * 1.3, 4.0), 0.3, 0.3)
        bx('deski', -1.9, 1.9, -1.3, 1.3, 1.2, 1.4, bottom=True)
        bx('deski_ciemne', -1.8, 1.8, -1.2, 1.2, 1.4, 3.9)
        for k in range(5):      # vertical battens on the front
            x = -1.5 + k * 0.75
            bx('belki', x - 0.08, x + 0.08, -1.3, -1.2, 1.4, 3.9)
        if not V3:
            box('sadza', (0.6, -1.24, 2.0), (0.8, 0.06, 1.0))            # pop hole
            box('belki', (0.6, -1.3, 2.55), (1.1, 0.1, 0.12))
            box('sadza', (-0.9, -1.24, 3.2), (0.7, 0.06, 0.45))           # vent
        else:       # hole and vent sit between battens; the lintel tucks behind them (no + anywhere)
            box('sadza', (HOLE_X, -1.23, 2.0), (0.5, 0.06, 1.0))
            box('belki', (HOLE_X, -1.25, 2.56), (0.7, 0.08, 0.12))
            box('sadza', (-1.125, -1.23, 3.2), (0.48, 0.06, 0.4))
        gable_roof(0, 0, 3.8, 2.6, 3.9, 1.6, 'dachowka', over=0.45, thick=0.16, along='x')
        for sx in (-1, 1):
            prism('deski_ciemne', [(-1.3, 0), (1.3, 0), (0, 1.55)], 0.1, (sx * 1.85, 0, 3.9), (0, 0, math.pi / 2))
        # nest box on the side
        bx('deski', 1.9, 2.9, -0.8, 0.8, 1.8, 2.8, bottom=True)
        prism('dach', [(-0.9, 0), (0.9, 0), (0.9, 0.25), (-0.9, 0.55)], 1.2, (2.4, 0.0, 2.8), (0, 0, math.pi / 2))
        # ramp with cleats
        rx_ = HOLE_X if V3 else 0.6
        a, b = Vector((rx_, -1.35, 1.4)), Vector((rx_, -3.4, 0.0))
        beam('deski', a, b, 0.7, 0.08, up=(0, -0.6, 1))
        for k in range(1, 5):
            p = a + (b - a) * (k / 5)
            box('belki', p + Vector((0, 0, 0.06)), (0.7, 0.08, 0.08))
    # run: wattle fence (woven rails) on the front-right part
    def wattle(p0, p1, h=1.6):
        p0, p1 = Vector(p0), Vector(p1)
        n = max(2, int((p1 - p0).length / 1.2))
        for k in range(n + 1):
            c = p0 + (p1 - p0) * (k / n)
            beam('drewno_stare', c, c + Vector((jitter(0.1), jitter(0.1), h + 0.2)), 0.16, 0.16)
        for z in (0.35, 0.75, 1.15, 1.5):
            beam('slomka', p0 + Vector((0, 0, z)), p1 + Vector((0, 0, z + jitter(0.06))), 0.14, 0.32)
    wattle((0.8, 0.9, 0), (5.0, 0.9, 0))
    wattle((5.0, 0.9, 0), (5.0, -4.6, 0))
    wattle((5.0, -4.6, 0), (-2.0, -4.6, 0))
    wattle((-2.0, -4.6, 0), (-3.1, -1.6, 0))
    # hens: body, head, comb, tail, legs (~70 tris)

    def hen(x, y, yaw, m='pioro_jasne'):
        with frame(xform((x, y, 0), (0, 0, yaw), (1.4, 1.4, 1.4) if V3 else None)):
            sphere(m, (0, 0, 0.75), 0.48, 1, (1.25, 0.85, 0.95))
            sphere(m, (0.48, 0, 1.25), 0.24, 0)
            box('kwiaty_cz', (0.5, 0, 1.52), (0.24, 0.06, 0.16))
            box('dziob', (0.72, 0, 1.24), (0.14, 0.08, 0.08))
            prism(m, [(0, 0), (0.45, 0.3), (0.3, 0.75)], 0.18, (-0.45, 0, 0.75), (0, 0, math.pi))
            for sy in (-0.15, 0.15):
                beam('dziob', (0, sy, 0), (0, sy, 0.4), 0.06, 0.06)
    hen(2.4, -1.4, 0.6)
    hen(3.6, -3.2, 2.4, 'tkanina_br')
    hen(1.0, -3.0, -0.9, 'pioro')
    # feeding trough + water bowl
    bx('deski_ciemne', 2.4, 4.2, -0.2, 0.3, 0.0, 0.4)
    lathe('glina', (1.0, -1.0, 0), [(0.35, 0), (0.45, 0.25)], 7, cap0=True, cap1=False)
    cyl('woda', (1.0, -1.0, 0.2), 0.4, 0.02, 7)
    for k in range(8):
        box('slomka', (rng.uniform(0.8, 4.6), rng.uniform(-4.2, 0.4), 0.05), (0.14, 0.1, 0.04), (0, 0, rng.uniform(0, 3)))
    for x, y in ((-4.6, -2.8), (-4.0, 4.6), (4.6, 3.6)):
        tuft('trawa', x, y, 0.9, 4)


SCENES = {
    '1': [('ogrodek', 'Ogródek ze strachem', s_ogrodek), ('studnia', 'Studnia na korbę', s_studnia),
          ('pranie', 'Sznury z praniem', s_pranie), ('drewno', 'Stos drewna z pniakiem', s_drewno),
          ('woz', 'Wóz z sianem', s_woz), ('kram', 'Kram zamknięty', s_kram),
          ('latarnia', 'Kamienna latarnia', s_latarnia), ('lipa', 'Ławka pod lipą', s_lipa)],
    '2': [('pasieka', 'Pasieka', s_pasieka), ('golebnik', 'Gołębnik', s_golebnik),
          ('deszczowka', 'Beczki z deszczówką', s_deszczowka), ('koziol', 'Kozioł z piłą', s_koziol),
          ('kwiaty', 'Stragan z kwiatami', s_kwiaty), ('warsztat', 'Warsztat pod chmurą', s_warsztat),
          ('ognisko', 'Ognisko z kociołkiem', s_ognisko), ('kurnik', 'Kurnik z wybiegiem', s_kurnik)],
    '3': [('studnia', 'Studnia na korbę', s_studnia), ('pranie', 'Sznury z praniem', s_pranie),
          ('drewno', 'Stos drewna z pniakiem', s_drewno), ('ogrodek', 'Ogródek ze strachem', s_ogrodek),
          ('woz', 'Wóz z sianem', s_woz), ('golebnik', 'Gołębnik', s_golebnik),
          ('warsztat', 'Warsztat pod płótnem', s_warsztat), ('kurnik', 'Kurnik z wybiegiem', s_kurnik)],
}[VAR]

SPACING = 18.0


def layout(i):
    return Vector(((i % 4) * SPACING - 1.5 * SPACING, (i // 4) * SPACING - 0.5 * SPACING, 0.0))


for i, (name, label, fn) in enumerate(SCENES):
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
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    col_exp.objects.link(ob)
    return ob


PARENTS, OBJS, STATS = {}, {}, {}
for i, (name, label, fn) in enumerate(SCENES):
    par = bpy.data.objects.new('city_fill_' + name, None)
    par.empty_display_size = 2
    col_exp.objects.link(par)
    par.location = layout(i)
    PARENTS[name] = par
    OBJS[name] = []
    for (g, m), vf in GEO.items():
        if g != name:
            continue
        ob = make_obj('%s_%s__%s' % (name, m, RBX[m]), m, vf)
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
    flag = '' if tris <= 1500 and maxs.x - mins.x <= 12.0 and maxs.y - mins.y <= 12.0 else '  <-- OVER'
    print('SCENE %-11s tris %5d meshes %2d  x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f%s' % (
        name, tris, len(OBJS[name]), mins.x, maxs.x, mins.y, maxs.y, mins.z, maxs.z, flag))
for name, (p, note) in LIGHTS.items():
    print('LIGHT %s local (%.2f, %.2f, %.2f) %s' % (name, p.x, p.y, p.z, note))

if EXPORT:
    for o in bpy.data.objects:
        o.select_set(o.users_collection and o.users_collection[0] == col_exp)
    out = os.path.join(OUT, VERSION + '.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print('GLB', out, os.path.getsize(out))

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

    def terrain_h(x, y):
        far = smooth(70.0, 160.0, math.hypot(x, y * 1.3))
        return -0.02 + far * (14.0 + 10.0 * noise.noise(Vector((x * 0.015, y * 0.015, 3.0))))

    def smooth(a, b, x):
        t = min(1.0, max(0.0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)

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
    tm = bpy.data.materials.new('terrain')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.97
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.08
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (*srgb('#3F6136'), 1)
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (*srgb('#557A45'), 1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    mesh_from_bm(bm, tm, 'terrain')

    # cobbled street in front of the rows (y = -SPACING) and between them
    road = flat_mat('road', '#6F6C68', 0.95)
    for yy in (-0.5 * SPACING - 9.5, 0.0, 0.5 * SPACING + 9.5):
        bm = bmesh.new()
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((90, 3.6 if yy == 0.0 else 7.0, 0.1)), verts=r['verts'])
        bmesh.ops.translate(bm, vec=Vector((0, yy, 0.0)), verts=r['verts'])
        mesh_from_bm(bm, road, 'road')

    # neighbour houses behind (blocky, lit windows) so the set reads in a town
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#343B47', 0.85)
    nb_roof2 = flat_mat('nb_roof2', '#6E3B30', 0.85)
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 3.0)

    def neighbour(x, y, w, d, h, rot=0.0, roof2=False):
        bms = {k: bmesh.new() for k in ('w', 'r', 'b', 'g')}

        def bxx(k, c, s):
            r = bmesh.ops.create_cube(bms[k], size=1.0)
            bmesh.ops.scale(bms[k], vec=Vector(s), verts=r['verts'])
            bmesh.ops.translate(bms[k], vec=Vector(c), verts=r['verts'])
        bxx('w', (0, 0, h / 2), (w, d, h))
        bm_r = bms['r']
        v = [bm_r.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.2, h - 0.4), (w / 2 + 1, -d / 2 - 1.2, h - 0.4),
                                         (w / 2 + 1, d / 2 + 1.2, h - 0.4), (-w / 2 - 1, d / 2 + 1.2, h - 0.4),
                                         (0, -d / 2 - 1.2, h + w * 0.75), (0, d / 2 + 1.2, h + w * 0.75))]
        for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
            bm_r.faces.new([v[i] for i in f])
        for (yy, sg) in ((-d / 2, -1), (d / 2, 1)):
            for zz in (0.5, h * 0.5, h - 0.3):
                bxx('b', (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = int(w / 3.2)
            for k in range(n + 1):
                bxx('b', (-w / 2 + 0.2 + k * (w - 0.4) / n, yy + sg * 0.12, h / 2), (0.45, 0.3, h))
            for k in range(n):
                xx = -w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n
                for zz in (3.2, h * 0.5 + 3.0):
                    if rng.random() < 0.6:
                        bxx('g', (xx, yy + sg * 0.05, zz), (1.4, 0.2, 2.2))
        for k, mm in (('w', nb_wall), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam), ('g', nb_win)):
            o_ = mesh_from_bm(bms[k], mm, 'nbfront' if y < 0 else 'nbback')
            o_.location = (x, y, 0)
            o_.rotation_euler = (0, 0, rot)

    for k in range(7):
        x = -45 + k * 15 + rng.uniform(-1, 1)
        neighbour(x, 0.5 * SPACING + 24 + rng.uniform(-1, 1), 12.5, 14, rng.uniform(14, 20), 0, k % 2 == 0)
    for k in range(7):
        x = -45 + k * 15 + rng.uniform(-1, 1)
        neighbour(x, -0.5 * SPACING - 24, 12.5, 14, rng.uniform(14, 19), 0, k % 2 == 1)

    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(70):
        x, y = rng.uniform(-160, 160), rng.uniform(70, 190)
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

    # street lanterns along the front road (render only)
    lamp_m = flat_mat('lamp', '#FFC070', 0.5, '#FFB050', 6.0)
    for k in range(4):
        x, y = -27 + k * 18 + 9, -0.5 * SPACING - 6.0
        bm = bmesh.new()
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.15, radius2=0.15, depth=7.0)
        bmesh.ops.translate(bm, vec=Vector((x, y, 3.5)), verts=r['verts'])
        mesh_from_bm(bm, MATS['metal'], 'nbfront_post')
        bm = bmesh.new()
        r = bmesh.ops.create_cube(bm, size=0.6)
        bmesh.ops.translate(bm, vec=Vector((x, y, 7.3)), verts=r['verts'])
        mesh_from_bm(bm, lamp_m, 'nbfront_lamp')
        ld = bpy.data.lights.new('sl', 'POINT')
        ld.energy = 260
        ld.color = WARM
        ld.shadow_soft_size = 0.4
        lo = link_ren(bpy.data.objects.new('nbfront_sl', ld))
        lo.location = (x, y, 7.3)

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
    SCENE_LIGHTS = {}
    # the game PointLights of the scenes (Roblox: Range ~18-20, Brightness ~2.2)
    for i, (name, label, fn) in enumerate(SCENES):
        if name in LIGHTS:
            p, note = LIGHTS[name]
            SCENE_LIGHTS[name] = light('POINT', tuple(layout(i) + p), 320, WARM, 0.3)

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

    def show_only(name):
        for n, obs in OBJS.items():
            for ob in obs:
                ob.hide_render = name is not None and n != name
        for n, lo in SCENE_LIGHTS.items():
            lo.hide_render = name is not None and n != name
        for ob in col_ren.objects:
            if ob.name.startswith('nbfront'):
                ob.hide_render = name is not None
            if ob.name.startswith('nbback'):
                ob.hide_render = False

    SHOTS = {
        '1': dict(loc=(26.0, -40.0, 14.0), target=(-3.0, 0.0, 1.5), lens=24),
        '2': dict(loc=(-30.0, 36.0, 17.0), target=(0.0, 0.0, 1.5), lens=24),
        '3': dict(loc=(0.0, -26.0, 75.0), target=(0.0, 0.0, 0.0), lens=30, ortho=82.0),
    }
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    for s in RENDERS:
        if s == 'cells':
            continue
        sh = SHOTS[s]
        show_only(None)
        for ob in col_ren.objects:      # the house row between the camera and the set is left out
            if ob.name.startswith('nbfront_'):
                continue
            if ob.name.startswith('nbfront') and s in ('1', '3'):
                ob.hide_render = True
            if ob.name.startswith('nbback') and s in ('2', '3'):
                ob.hide_render = True
        sc.render.resolution_x, sc.render.resolution_y = 1280, 800
        aim(sh['loc'], sh['target'], sh['lens'], sh.get('ortho'))
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
    if 'cells' in RENDERS:
        os.makedirs(os.path.join(HERE, 'cells'), exist_ok=True)
        sc.render.resolution_x, sc.render.resolution_y = 960, 1000
        only = (arg('--only', '') or '').split(',')
        for i, (name, label, fn) in enumerate(SCENES):
            if only != [''] and name not in only:
                continue
            show_only(name)
            c = layout(i)
            tris, nm, mins, maxs = STATS[name]
            hz = maxs.z
            tgt = c + Vector((0, 0, min(hz * 0.36, 3.4)))
            dist = 15.0 + max(0.0, hz - 7.0) * 0.9
            loc = tgt + Vector((dist * 0.5, -dist * 0.866, 0)) + Vector((0, 0, dist * 0.5))
            aim(tuple(loc), tuple(tgt), 37)
            sc.render.filepath = os.path.join(HERE, 'cells', '%s_%s.png' % (VERSION, name))
            bpy.ops.render.render(write_still=True)
            print('RENDER', sc.render.filepath)
        show_only(None)
if '--breakdown' in argv:
    for n, obs in OBJS.items():
        print(n, sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name) for o in obs), reverse=True)[:6])
