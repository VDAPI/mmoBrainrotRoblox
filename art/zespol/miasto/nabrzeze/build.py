"""Nabrzeze (miasto.nabrzeze, R11): a riverside set for the town of the Two Banks.

Five separate models, each its own GLB with its own pivot (brief R11 point 1, prefix `nabrz`):
    pomost  - pier, ~8 x 16, water level = Z 0, deck top = Z 1.5
    schody  - stone stairs down to the water, width 8, drop 4 (top Z 4 -> landing Z 0.4)
    lodz    - flat-bottomed boat, ~4 x 12, waterline = Z 0
    zuraw   - wooden unloading crane, height ~14, with crates (pivot on the bank, Z 0 = ground)
    slupki  - mooring bollards with rope (pivot on the bank, Z 0 = ground)

v1: timber quay. Pier of old planks on piles, perpendicular stone stairs with cheek walls, pointed punt with cargo,
    post-and-jib crane with a windlass, three timber bollards with rope swags.
v3 (R11 critique): v1 pier rebuilt (8 x 16, eight 0.9 piles Z -2..2.2 standing 0.7 above the deck, diagonal braces),
    v1 stairs in darker warm-grey stone with chamfered treads and a weed band on the lowest steps, v2 barge with a
    lighter hull and a pale rubbing strake, v2 treadwheel crane house with a raking jib on top of an outside post
    (pulley wheel, hanging crate, V struts in the gable, 8-spoke wheel), v1 timber bollards.
v8 (R26): the crane alone, a low treadwheel house with a short double jib and a barrel net (v7's read as a gallows).
v2: stone quay with a low wall (murek). Masonry jetty with a parapet and a lantern pillar, stairs running along the
    quay wall behind a stepped parapet, square-ended barge with a canvas canopy, treadwheel crane house (stone ground
    floor, timber-framed upper floor, red tile roof), cast-iron and stone bollards on a granite kerb.

1 Blender unit = 1 stud, Z up, front = -Y (the water side). GLB exported Y up (Blender (x, y, z) -> GLB (x, z, -y)).
Meshes: `nabrz_<model>_<material>__<RobloxMaterial>`, one mesh per material, colour in the material, no textures.
Water is NOT in the models; the renders add it (and the quay wall, terrain, houses) as render-only geometry.

    python3 art/zespol/miasto/nabrzeze/build.py --variant 1|2|3|4|5|6|7|8 [--render 1,2,3] [--samples 20] [--no-glb]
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
V6P = VAR in ('6', '7', '8')     # v7 keeps v6's crates, scene, lighting and cameras
RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '20'))
VERSION = 'v' + VAR
BEAMS_OK = '--beams-ok' in argv or VAR == '8'     # beams right side out (R26)
OUT = arg('--out', HERE)
EXPORT = '--no-glb' not in argv
LIMIT = 2500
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


# STYL C palette (docs/wyglad/STYL.md); only the lanterns / windows are bright and saturated
mat('belki', 'Wood', '#3B2A1F', 0.82)
mat('drewno', 'Wood', '#5C4433', 0.85)
mat('drewno_stare', 'Wood', '#6B5B4B', 0.9)        # weathered grey-brown (piles, posts)
mat('deski', 'WoodPlanks', '#5C4433', 0.88)
mat('deski_ciemne', 'WoodPlanks', '#46352A', 0.9)
mat('deski_szare', 'WoodPlanks', '#6B5B4B', 0.9)
mat('mokre', 'Wood', '#2A2520', 0.6)               # wet dark wood at the waterline
mat('smola', 'SmoothPlastic', '#1F1C1A', 0.55)     # tarred hull bottom
mat('drzwi', 'WoodPlanks', '#2E2017', 0.88)
mat('okiennice', 'WoodPlanks', '#2F4652', 0.85)
mat('tynk', 'Plaster', '#CFC7B6', 0.92)
mat('dachowka', 'Slate', '#6E3B30', 0.86)          # red-brown tile (ordinary buildings)
mat('dachowka_listwy', 'Slate', '#4F2A22', 0.86)   # tile courses (roof x0.72)
mat('kamien', 'Slate', '#8E8C88', 0.88)
mat('kamien_ciemny', 'Slate', '#5E5C59', 0.9)
mat('kamien_jasny', 'Slate', '#A7A49D', 0.86)
mat('kamien_mokry', 'Slate', '#46443F', 0.55)      # wet stone at the waterline
mat('bruk', 'Cobblestone', '#7E7B76', 0.9)
mat('mech', 'Grass', '#4A5E34', 0.95)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zelazo', 'Metal', '#2C2D33', 0.5, 0.75)
mat('rdza', 'CorrodedMetal', '#4A3328', 0.8, 0.4)
mat('lina', 'Fabric', '#7A6A52', 0.95)
mat('plotno', 'Fabric', '#A89A7C', 0.98)
mat('plotno_ciemne', 'Fabric', '#7E7058', 0.98)
mat('siec', 'Fabric', '#4E4A3E', 0.98)
mat('worek', 'Fabric', '#8C7A5A', 0.98)
mat('sloje', 'Wood', '#9A7E5E', 0.9)
mat('ryba', 'SmoothPlastic', '#8A9098', 0.5)
# v3: stairs stone ~25 % darker, warm grey like the town's ground floors; weed band; lighter barge planks
mat('kamien_s', 'Slate', '#6D6861', 0.9)          # cheek walls, newels
mat('kamien_s_stopien', 'Slate', '#7C766D', 0.88)  # treads (lighter than risers so the steps read)
mat('kamien_s_czolo', 'Slate', '#54504A', 0.9)     # risers / sides
mat('kamien_s_jasny', 'Slate', '#8E877C', 0.86)    # chamfers and copings (catch the light)
mat('glony', 'Grass', '#2E3B2B', 0.7)              # wet weed band on the lowest steps
mat('deski_jasne', 'WoodPlanks', '#76593F', 0.86)  # barge upper strake (v3)
mat('listwa', 'Wood', '#AE8E66', 0.8)             # pale rubbing strake on the barge (v3)
# v4: second stair stone tone ~15 % darker, dark green-brown weed on the two lowest steps
mat('kamien_s_stopien2', 'Slate', '#69645C', 0.9)
mat('kamien_s_czolo2', 'Slate', '#48443F', 0.9)
mat('kamien_s_jasny2', 'Slate', '#79736A', 0.88)
mat('glony_b', 'Grass', '#353A24', 0.7)
# v5: pale crane timber (two tones lighter than the house fronts), pale block / hanging crate, cool quay-grey stairs,
# dark moss (two tones darker than `mech`)
mat('drewno_z', 'Wood', '#977552', 0.84)
mat('drewno_z2', 'Wood', '#836446', 0.86)
mat('blok_z', 'Wood', '#B89A72', 0.8)
mat('deski_z', 'WoodPlanks', '#A6865E', 0.86)
mat('kamien_q', 'Slate', '#6C6D6C', 0.9)
mat('kamien_q2', 'Slate', '#626362', 0.9)
mat('kamien_q_czolo', 'Slate', '#525453', 0.9)
mat('kamien_q_czolo2', 'Slate', '#4A4C4C', 0.9)
mat('kamien_q_nos', 'Slate', '#8E8E8A', 0.82)
mat('kamien_q_bok', 'Slate', '#5C5E5E', 0.9)
mat('kamien_q_bok2', 'Slate', '#6A6C6C', 0.9)
mat('kamien_q_bok3', 'Slate', '#5D5F5F', 0.9)
mat('kamien_q_kap', 'Slate', '#7C7D7B', 0.88)
mat('kamien_q_kap2', 'Slate', '#727371', 0.88)
mat('mech_d', 'Grass', '#33432A', 0.92)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 3.2)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}            # (model, material) -> [verts, faces]
CTX = [Matrix()]
GRP = ['misc']
LIGHTS = {}         # model -> [local positions of Neon lanterns]
ZURAW_ROPE_Y = 0.0  # v4: local Y of the crane rope (set by m_zuraw_v4)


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
    if BEAMS_OK:       # the frame above is left-handed: the beams of v1-v7 came out inside out (black in the game)
        s = -s
    R = Matrix((s, n, t)).transposed().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if not ends:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.9], context='FACES_ONLY')
    bmesh.ops.scale(bm, vec=Vector((w, d if d else w, L)), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ R, verts=bm.verts)
    put_bm(m, bm, recalc=False)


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


def path_tube(m, pts, r, segs=5, side=None):
    """One continuous tube (shared rings) through a list of points; open ends. `side`: a fixed direction across the path
    (no twist where it turns upright)."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = Vector(side) if side else Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        s = d.cross(a).normalized()
        n = s.cross(d).normalized()
        if BEAMS_OK:        # see beam(): inside out before
            s = -s
        rings.append([p + (s * math.cos(2 * math.pi * k / segs) + n * math.sin(2 * math.pi * k / segs)) * r
                      for k in range(segs)])
    verts = [v for ring in rings for v in ring]
    faces = []
    for i in range(len(pts) - 1):
        for k in range(segs):
            j = (k + 1) % segs
            faces.append([i * segs + k, i * segs + j, (i + 1) * segs + j, (i + 1) * segs + k])
    put(m, verts, faces)


def rope(p0, p1, sag=0.6, r=0.09, n=8, m='lina'):
    """Sagging rope (catenary-ish parabola) between two points."""
    p0, p1 = Vector(p0), Vector(p1)
    pts = [p0.lerp(p1, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    path_tube(m, pts, r, 4)


def wrap(c, r, z0, turns=2, h=0.35, m='lina', rr=0.08, segs=8):
    """Rope wound around a post: helix of `turns` around centre c (x, y)."""
    n = int(turns * segs)
    pts = [(c[0] + r * math.cos(2 * math.pi * i / segs), c[1] + r * math.sin(2 * math.pi * i / segs),
            z0 + h * i / n) for i in range(n + 1)]
    path_tube(m, pts, rr, 4)


def coil(x, y, z, R=0.7, n=3, m='lina', rr=0.12):
    """Coiled rope lying flat: n stacked rings shrinking inwards."""
    for k in range(n):
        c = R - k * 0.2 - rr
        lathe(m, (x, y, z), [(c, k * 0.15), (c + rr, k * 0.15 + rr), (c, k * 0.15 + 2 * rr), (c - rr, k * 0.15 + rr)],
              10, closed=True)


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


def sphere(m, loc, r, sub=1, scale=(1, 1, 1), rot=(0, 0, 0), lumpy=0.0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if lumpy:
        sd = rng.uniform(0, 100)
        for v in bm.verts:
            v.co *= 1.0 + lumpy * noise.noise(v.co * (1.6 / r) + Vector((sd, 0, 0)))
    bmesh.ops.transform(bm, matrix=xform(loc, rot, scale), verts=bm.verts)
    put_bm(m, bm)


def barrel(x, y, z, h=1.8, r=0.75, m='drewno', lid=True, hoops='zelazo'):
    prof = [(r * 0.84, 0), (r * 0.97, h * 0.3), (r, h * 0.5), (r * 0.97, h * 0.7), (r * 0.84, h)]
    lathe(m, (x, y, z), prof, 8, cap0=False, cap1=False)
    if lid:
        cyl('deski_ciemne', (x, y, z + h - 0.06), r * 0.8, 0.1, 8, caps=True)
    for t in (0.16, 0.84):
        rr = r * (0.84 + 0.16 * math.sin(math.pi * t)) + 0.04
        lathe(hoops, (x, y, z), [(rr, h * t - 0.07), (rr, h * t + 0.07)], 8, False, False)


def crate(x, y, z, s=(1.4, 1.4, 1.2), yaw=0.0, m='deski'):
    if V6P:
        return crate6(x, y, z, s, yaw, m)
    w, d, h = s
    with frame(xform((x, y, z), (0, 0, yaw))):
        bx(m, -w / 2, w / 2, -d / 2, d / 2, 0, h)
        for zz in (0.1, h - 0.1):
            bx('belki', -w / 2 - 0.04, w / 2 + 0.04, -d / 2 - 0.04, d / 2 + 0.04, zz - 0.09, zz + 0.09, top=zz > 0.5)
        beam('belki', (-w / 2 + 0.12, -d / 2 - 0.03, 0.18), (w / 2 - 0.12, -d / 2 - 0.03, h - 0.18), 0.14, 0.06,
             up=(0, -1, 0))


def sack(x, y, z, s=1.0, m='worek', yaw=None):
    sphere(m, (x, y, z + 0.42 * s), 0.55 * s, 1, (1.25, 0.8, 0.75), (0, 0, rng.uniform(0, 6) if yaw is None else yaw),
           lumpy=0.08)


def bucket(x, y, z, r=0.42, h=0.7, m='drewno'):
    lathe(m, (x, y, z), [(r * 0.82, 0), (r, h)], 7, cap0=True, cap1=False)
    lathe('zelazo', (x, y, z), [(r * 0.92 + 0.03, h * 0.55), (r * 0.94 + 0.03, h * 0.65)], 7, False, False)


def lantern(x, y, z, s=1.0, model=None, roof='metal'):
    """Hanging / standing lantern: Neon core, iron frame and cap. (x, y, z) = bottom of the lantern."""
    w, h = 0.55 * s, 0.75 * s
    bx('okna', x - w / 2 + 0.05, x + w / 2 - 0.05, y - w / 2 + 0.05, y + w / 2 - 0.05, z + 0.08, z + h - 0.05)
    bx('metal', x - w / 2, x + w / 2, y - w / 2, y + w / 2, z, z + 0.1, bottom=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx('metal', x + sx * w / 2 - 0.05, x + sx * w / 2 + 0.05, y + sy * w / 2 - 0.05, y + sy * w / 2 + 0.05,
               z, z + h, top=False)
    cyl(roof, (x, y, z + h + 0.18 * s), w * 0.78, 0.36 * s, 4, r2=0.05, rot=(0, 0, math.pi / 4))
    LIGHTS.setdefault(GRP[0], []).append(Vector((x, y, z + h * 0.5)))


def ring_iron(x, y, z, face='y', r=0.32):
    """Iron mooring ring hanging from a plate on a wall."""
    if face == 'y':
        bx('zelazo', x - 0.18, x + 0.18, y - 0.05, y, z - 0.12, z + 0.12)
        lathe('zelazo', (x, y - 0.12, z - r), [(r, -0.05), (r + 0.06, 0), (r, 0.05), (r - 0.06, 0)], 10,
              closed=True, rot=(math.pi / 2, 0, 0))
    else:
        bx('zelazo', x, x + 0.05, y - 0.18, y + 0.18, z - 0.12, z + 0.12)
        lathe('zelazo', (x + 0.12, y, z - r), [(r, -0.05), (r + 0.06, 0), (r, 0.05), (r - 0.06, 0)], 10,
              closed=True, rot=(0, math.pi / 2, 0))


def pile(x, y, z0, z1, r=0.36, wet_top=0.5, cap=True, lean=0.06, m_top='drewno_stare'):
    """Timber pile: wet dark below wet_top, weed ring, weathered grey above; slight lean, cut top."""
    top = Vector((x + rng.uniform(-lean, lean), y + rng.uniform(-lean, lean), z1))
    bot = Vector((x, y, z0))
    k = (wet_top - z0) / (z1 - z0)
    mid = bot.lerp(top, k)
    tube('mokre', bot, mid, r, 6, caps=False)
    tube('mech', mid - Vector((0, 0, 0.02)), mid + Vector((0, 0, 0.18)), r + 0.03, 6, caps=False)
    tube(m_top, mid, top, r, 6, caps=False)
    if cap:
        cyl('sloje', tuple(top + Vector((0, 0, 0.02))), r * 0.98, 0.04, 6)
    return top


def stone_course(m, p0, p1, z0, z1, out, depth=0.6, lmin=1.1, lmax=2.0, jit=0.05, top=True, face_only=False):
    """A course of dressed stone blocks along p0 -> p1 (2D, z separate), outer face towards `out` (unit 2D).
    Joints read through tiny offsets of each block (+-jit out of plane, 0.06 gaps)."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = p1 - p0
    L = d.length
    u = d.normalized()
    o = Vector((out[0], out[1], 0))
    t = 0.0
    while t < L - 0.05:
        ln = rng.uniform(lmin, lmax)
        if L - (t + ln) < lmin * 0.6:
            ln = L - t
        a, b = p0 + u * (t + 0.03), p0 + u * (t + ln - 0.03)
        e = rng.uniform(-jit, jit)
        dz = rng.uniform(-0.03, 0.03)
        q = [a + o * e, b + o * e, b - o * depth, a - o * depth]
        zz0, zz1 = z0 + 0.03, z1 - 0.03 + dz
        v = [(p.x, p.y, zz0) for p in q] + [(p.x, p.y, zz1) for p in q]
        f = [[0, 1, 5, 4]]
        if not face_only:
            f += [[1, 2, 6, 5], [3, 0, 4, 7]]
        if top:
            f.append([4, 5, 6, 7])
        put(m, v, f)
        t += ln


# ================================================================================================ MODELS v1
def m_pomost_v1():
    """Timber pier 8 x 16 on piles; land end at +Y, water end at -Y; deck top Z 1.5."""
    W, L = 8.0, 16.0
    rows = [-7.5, -3.75, 0.0, 3.75, 7.5]
    tops = {}
    for yy in rows:
        for sx in (-1, 1):
            tall = (yy == rows[0]) or (yy == rows[2] and sx == 1) or (yy == rows[4] and sx == -1)
            z1 = 2.7 if tall else 1.1
            tops[(yy, sx)] = pile(sx * 3.75, yy, -2.6, z1, 0.36 if tall else 0.32)
        pile(0.0, yy, -2.6, 0.95, 0.28, cap=False)
    # caps (cross beams) on each pile row, stringers along Y
    for yy in rows:
        beam('belki', (-4.15, yy, 1.02), (4.15, yy + rng.uniform(-0.05, 0.05), 1.02), 0.42, 0.34)
    for xx in (-3.2, 0.0, 3.2):
        beam('belki', (xx, -8.0, 1.25), (xx, 8.0, 1.25), 0.36, 0.16)
    # single diagonal braces under the deck between pile rows (alternating, never an X)
    for i, (ya, yb) in enumerate(zip(rows, rows[1:])):
        for sx in (-1, 1):
            if i % 2:
                beam('drewno_stare', (sx * 3.95, ya, 0.85), (sx * 3.95, yb, -0.9), 0.22, 0.16, up=(1, 0, 0))
            else:
                beam('drewno_stare', (sx * 3.95, ya, -0.9), (sx * 3.95, yb, 0.85), 0.22, 0.16, up=(1, 0, 0))
    # deck planks across (X): uneven lengths, colours, small tilts, two gaps, one shorter replacement plank
    y = -8.0
    k = 0
    while y < 8.0 - 0.3:
        w = rng.uniform(0.78, 0.95)
        y1 = min(8.0, y + w)
        m = rng.choice(['deski', 'deski', 'deski_ciemne', 'deski_szare'])
        x0 = -W / 2 - rng.uniform(0.0, 0.25)
        x1 = W / 2 + rng.uniform(0.0, 0.25)
        if k == 9:
            x1 = 1.2         # broken plank: the end is gone
        dz = rng.uniform(-0.03, 0.04)
        with frame(xform((0, (y + y1) / 2, 1.42 + dz), (rng.uniform(-0.02, 0.02), rng.uniform(-0.012, 0.012),
                                                       rng.uniform(-0.015, 0.015)))):
            bx(m, x0, x1, -(y1 - y) / 2 + 0.04, (y1 - y) / 2 - 0.04, -0.08, 0.08)
        y = y1 + (0.06 if k not in (4, 12) else 0.16)
        k += 1
    # kerb beams along both edges (wheel guard), with a gap at the ladder
    for sx in (-1, 1):
        beam('belki', (sx * 3.85, -6.6 if sx == 1 else -8.0, 1.62), (sx * 3.85, 8.0, 1.62), 0.3, 0.24)
    # ladder down to the water at the end (+X side)
    for xx in (2.55, 3.45):
        beam('drewno_stare', (xx, -8.25, 1.9), (xx, -8.35, -1.2), 0.16, 0.14)
    for zz in (1.1, 0.45, -0.2, -0.85):
        beam('drewno_stare', (2.5, -8.3, zz), (3.5, -8.3, zz), 0.12, 0.12)
    # rope wraps on the tall piles (mooring posts)
    for (yy, sx), t in tops.items():
        if t.z > 2:
            wrap((t.x, t.y), 0.4, 1.9, 1.5, 0.28)
    # lantern post at the water end (-X corner): post, bracket, hanging lantern
    post = Vector((-3.75, -7.5, 2.7))
    beam('belki', (-3.75, -7.5, 2.6), (-3.75, -7.5, 5.6), 0.34, 0.34)
    beam('belki', (-3.75, -7.5, 5.3), (-2.55, -7.5, 5.3), 0.18, 0.18)
    beam('belki', (-3.75, -7.5, 4.5), (-2.9, -7.5, 5.25), 0.14, 0.14, up=(0, 1, 0))
    tube('metal', (-2.7, -7.5, 5.2), (-2.7, -7.5, 4.85), 0.03, 4)
    lantern(-2.7, -7.5, 4.0, 1.0)
    # cargo near the land end
    barrel(2.4, 5.6, 1.5, 1.6, 0.62)
    barrel(3.1, 4.3, 1.5, 1.4, 0.55, m='deski_ciemne')
    crate(2.6, 6.9, 1.5, (1.3, 1.3, 1.1), 0.25)
    crate(2.6, 6.9, 2.6, (1.0, 1.0, 0.9), -0.2, m='deski_ciemne')
    coil(-2.6, -5.6, 1.5, 0.75, 3)
    bucket(-3.0, -3.9, 1.5)
    # fish basket and a few fish
    lathe('plotno_ciemne', (-2.4, 2.6, 1.5), [(0.55, 0), (0.7, 0.55)], 8, cap0=True, cap1=False)
    for i in range(3):
        sphere('ryba', (-2.4 + rng.uniform(-0.25, 0.25), 2.6 + rng.uniform(-0.25, 0.25), 2.0), 0.25, 0,
               (1.6, 0.45, 0.35), (0, 0, rng.uniform(0, 3)))
    # net drying over the land end kerb (drape: a sagging quad strip)
    pts = []
    for i in range(7):
        t = i / 6
        x = -3.95
        yy = 1.0 + t * 5.0
        pts.append((x, yy))
    verts, faces = [], []
    for i, (x, yy) in enumerate(pts):
        sag = 0.25 * math.sin(math.pi * i / 6)
        verts += [(x + 0.35, yy, 1.62 + 0.14 - sag * 0.3), (x - 0.15, yy, 1.4 - sag), (x - 0.3, yy, 0.6 - sag * 1.6)]
    for i in range(6):
        for j in range(2):
            a = i * 3 + j
            faces.append([a, a + 3, a + 4, a + 1])
            faces.append([a + 1, a + 4, a + 3, a])
    put('siec', verts, faces)
    # moss / weed on the end piles at the waterline is in pile(); oar leaning on the lantern post
    beam('drewno', (-3.45, -7.1, 1.5), (-3.55, -7.2, 4.3), 0.1, 0.1)
    beam('drewno', (-3.43, -7.1, 1.5), (-3.38, -6.9, 2.4), 0.32, 0.06, up=(1, 0, 0))


def stairs_block(x0, x1, y0, y1, z0, z1, m_top='kamien', m_side='kamien_ciemny', wet=0.5):
    """One step slab made of 2-3 stones; top + front, sides; wet colour on parts under `wet`."""
    n = max(1, int(round((x1 - x0) / 2.8)))
    w = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * w + 0.03, x0 + (i + 1) * w - 0.03
        dz = rng.uniform(-0.04, 0.03)
        ms = 'kamien_mokry' if z1 < wet else m_side
        mt = 'kamien_mokry' if z1 < wet - 0.4 else m_top
        bx(ms, a, b, y0 - rng.uniform(0, 0.06), y1, z0, z1 + dz, top=False)
        put(mt, [(a, y0 - 0.03, z1 + dz), (b, y0 - 0.03, z1 + dz), (b, y1, z1 + dz), (a, y1, z1 + dz)], [[0, 1, 2, 3]])


def m_schody_v1():
    """Stone stairs perpendicular to the quay: top slab Z 4 at +Y (on the bank), 6 steps (rise 0.6, tread 1.5),
    bottom landing Z 0.4, one wet step under the water; stepped cheek walls with copings both sides."""
    W = 8.0
    Y_TOP = 7.0
    hw = W / 2
    # top slab on the bank
    stairs_block(-hw, hw, Y_TOP - 1.5, Y_TOP, 3.2, 4.0)
    steps = []
    for i in range(1, 7):
        y1 = Y_TOP - 1.5 - 1.5 * (i - 1)
        y0 = y1 - 1.5
        z = 4.0 - 0.6 * i
        if i == 6:
            y0 = y1 - 3.5          # bottom landing
        steps.append((y0, y1, z))
        stairs_block(-hw, hw, y0, y1, z - 0.6 if i < 6 else -1.0, z)
    yb = steps[-1][0]
    stairs_block(-hw, hw, yb - 1.2, yb, -2.2, -0.35)          # submerged step
    # front face of the landing: wet masonry
    stone_course('kamien_mokry', (hw, yb - 1.2), (-hw, yb - 1.2), -2.2, -0.35, (0, -1), 0.3, top=False, face_only=True)
    # cheek walls (stepped, 0.9 thick) with coping stones; they reach down to the riverbed
    for sx in (-1, 1):
        xa, xb = (hw, hw + 0.9) if sx > 0 else (-hw - 0.9, -hw)
        prev = Y_TOP
        segs = [(Y_TOP - 1.5, Y_TOP, 4.0)] + steps + [(yb - 1.2, yb, -0.35)]
        for (y0, y1, z) in segs:
            ztop = z + 1.0 if z > 0 else 0.9
            if z < 0:
                ztop = 0.9
            bx('kamien', xa, xb, y0, y1, -2.2, ztop - 0.2, top=False)
            bx('kamien_mokry', xa - 0.04, xb + 0.04, y0 + 0.02, y1 - 0.02, -2.2, 0.35, top=False)
            bx('kamien_jasny', xa - 0.12, xb + 0.12, y0 - 0.02, y1 + 0.02, ztop - 0.25, ztop + rng.uniform(-0.03, 0.03))
        # moss tufts on the lower copings
        for (y0, y1, z) in segs[-3:]:
            sphere('mech', ((xa + xb) / 2, (y0 + y1) / 2 + rng.uniform(-0.3, 0.3), max(z + 1.0, 0.9) - 0.05), 0.35, 0,
                   (1.6, 1.2, 0.35), lumpy=0.2)
    # newel posts at the top with a lantern (+X) and a mooring ring at the bottom
    for sx in (-1, 1):
        x = sx * (hw + 0.45)
        bx('kamien', x - 0.6, x + 0.6, Y_TOP - 1.2, Y_TOP, 4.0, 5.6)
        bx('kamien_jasny', x - 0.72, x + 0.72, Y_TOP - 1.32, Y_TOP + 0.12, 5.6, 5.85)
        cyl('kamien_jasny', (x, Y_TOP - 0.6, 6.05), 0.4, 0.4, 8, r2=0.12)
    lantern(hw + 0.45, Y_TOP - 0.6, 6.25, 0.9)
    # iron handrail on the -X side along the stair line (posts in the coping)
    pts = []
    for (y0, y1, z) in [(Y_TOP - 1.5, Y_TOP, 4.0)] + steps[:-1]:
        pts.append(((y0 + y1) / 2, z + 1.0))
    for (yy, z) in pts[1:]:
        tube('metal', (-hw - 0.45, yy, z - 0.25), (-hw - 0.45, yy, z + 1.05), 0.06, 4)
    path_tube('metal', [(-hw - 0.45, yy, z + 1.05) for (yy, z) in pts[1:]], 0.07, 4)
    for sx in (-1, 1):
        ring_iron(sx * (hw + 0.9 + 0.01) if sx > 0 else -hw - 0.9 - 0.01, yb + 1.0, 0.6, face='x' if sx > 0 else 'x')
    # algae / weed clumps on the wet step
    for i in range(4):
        sphere('mech', (rng.uniform(-3.5, 3.5), yb - 0.6, -0.3), 0.3, 0, (1.8, 0.8, 0.3), lumpy=0.3)
    bucket(2.8, steps[-1][0] + 1.0, 0.4)
    coil(-2.6, steps[-1][0] + 1.3, 0.4, 0.65, 2)


def hull(stations, outer_bands, inner_m='deski_ciemne', thick=0.13, cap_bow=False, cap_stern=True):
    """Flat-bottomed hull lofted through stations [(y, half_width, z_bottom, z_gunwale, bottom_frac)].
    outer_bands: materials of the bottom and of the 3 side strakes from the chine up; the strakes are stepped out
    0.03 at each lap (clinker). Inner skin, gunwale capping, end transoms."""
    def sect(st, inset):
        y, hw, zb, zg, bf = st
        hw2 = max(0.02, hw - inset)
        bw = max(0.01, hw2 * bf)
        zb2 = zb + inset
        pts = [(-bw, zb2)]
        for k in range(4):
            t = k / 3
            lap = 0.03 * (k % 3 > 0) if inset == 0 else 0.0
            pts.append((-(bw + (hw2 - bw) * t) - lap, zb2 + (zg - zb2) * t))
        side_l = pts[1:]
        side_r = [(-x, z) for (x, z) in side_l]
        return y, side_l, side_r, bw, zb2
    n = len(stations)
    for inset, sign in ((0.0, 1), (thick, -1)):
        S = [sect(s, inset) for s in stations]
        for i in range(n - 1):
            ya, la, ra, bwa, za = S[i]
            yb, lb, rb, bwb, zb_ = S[i + 1]
            quads = [('bottom', [(-bwa, ya, za), (bwa, ya, za), (bwb, yb, zb_), (-bwb, yb, zb_)])]
            for k in range(3):
                for side, A, B in (('l', la, lb), ('r', ra, rb)):
                    q = [(A[k][0], ya, A[k][1]), (B[k][0], yb, B[k][1]), (B[k + 1][0], yb, B[k + 1][1]),
                         (A[k + 1][0], ya, A[k + 1][1])]
                    if (side == 'r') != BEAMS_OK:     # both skins' sides faced each other (the boat without sides)
                        q = q[::-1]
                    quads.append((k, q))
            for key, q in quads:
                if key == 'bottom':
                    q = q[::-1]
                if sign < 0:
                    q = q[::-1]
                m = inner_m if sign < 0 else outer_bands[0 if key == 'bottom' else key + 1]
                put(m, q, [[0, 1, 2, 3]])
    # gunwale capping between outer and inner top edges
    So = [sect(s, 0.0) for s in stations]
    Si = [sect(s, thick) for s in stations]
    for i in range(n - 1):
        for idx in (1, 2):
            a0, a1 = So[i][idx][-1], Si[i][idx][-1]
            b0, b1 = So[i + 1][idx][-1], Si[i + 1][idx][-1]
            ya, yb = So[i][0], So[i + 1][0]
            q = [(a0[0], ya, a0[1] + 0.06), (b0[0], yb, b0[1] + 0.06), (b1[0], yb, b1[1] + 0.06), (a1[0], ya, a1[1] + 0.06)]
            if (idx == 2) != BEAMS_OK:     # validate() keeps one of the two faces: the upper one
                q = q[::-1]
            put('belki', q, [[0, 1, 2, 3], [3, 2, 1, 0]])
    # transoms
    ends = []
    if cap_stern:
        ends.append((n - 1, 1))
    if cap_bow:
        ends.append((0, -1))
    for i, s in ends:
        y, l, r, bw, zb2 = So[i]
        poly = [(x, y, z) for (x, z) in l[::-1]] + [(x, y, z) for (x, z) in r]
        poly = poly if (s > 0) != BEAMS_OK else poly[::-1]
        put('deski_ciemne', poly, [list(range(len(poly)))])
        put('deski_ciemne', [(x, y - s * 0.12, z) for (x, y, z) in poly], [list(range(len(poly)))[::-1]])
    return So, Si


def m_lodz_v1():
    """Pointed punt 4 x 12: bow at -Y rises and narrows, square stern at +Y. Waterline Z 0."""
    st = []
    N = 13
    for i in range(N):
        t = i / (N - 1)
        y = -6.0 + 12.0 * t
        hw = 1.95 * min(1.0, (t / 0.38)) ** 0.62 if t < 0.38 else 1.95 - 0.35 * max(0.0, (t - 0.7) / 0.3) ** 1.5
        hw = max(hw, 0.06)
        zb = -0.45 + 1.05 * max(0.0, (0.33 - t) / 0.33) ** 1.8 + 0.25 * max(0.0, (t - 0.85) / 0.15) ** 2
        zg = 0.95 + 0.95 * max(0.0, (0.3 - t) / 0.3) ** 1.6 + 0.3 * max(0.0, (t - 0.8) / 0.2) ** 2
        bf = 0.55 + 0.25 * min(1.0, t / 0.4)
        st.append((y, hw, zb, zg, bf))
    So, Si = hull(st, ['smola', 'smola', 'deski', 'deski_ciemne'])
    # stem post at the bow
    beam('belki', (0, -6.05, -0.2), (0, -6.25, 2.15), 0.22, 0.22)
    # ribs inside, floor boards, thwarts
    for i in (3, 5, 7, 9, 11):
        y, l, r, bw, zb2 = Si[i]
        for side in (l, r):
            beam('belki', (side[0][0] * 0.98, y, side[0][1] + 0.05), (side[-1][0] * 0.98, y, side[-1][1] - 0.05),
                 0.14, 0.1, up=(0, 1, 0))
    for x in (-0.55, 0.0, 0.55):
        beam('deski_szare', (x, -2.6, -0.26), (x, 5.6, -0.26), 0.48, 0.06)
    for yy, zz in ((-2.2, 0.55), (1.2, 0.55), (4.6, 0.62)):
        k = min(range(N), key=lambda j: abs(st[j][0] - yy))
        hw = st[k][1] - 0.16
        bx('deski', -hw, hw, yy - 0.35, yy + 0.35, zz - 0.12, zz)
    # rowlocks + oars lying in the boat
    for sx in (-1, 1):
        beam('belki', (sx * 1.86, 1.2, 1.0), (sx * 1.86, 1.2, 1.35), 0.12, 0.12)
    for sx, yy in ((-1, 0.0), (1, 0.5)):
        beam('drewno', (sx * 0.9, -3.8, 0.62 + 0.1), (sx * 1.2, 4.5, 0.75), 0.11, 0.11)
        beam('drewno', (sx * 1.18, 3.4, 0.74), (sx * 1.24, 4.9, 0.76), 0.34, 0.05, up=(1, 0, 0))
    # cargo: two sacks, a small barrel, a crate, a rope coil at the bow
    sack(-0.6, -0.6, -0.2)
    sack(0.55, -0.9, -0.2, 0.95)
    sack(0.0, -0.5, 0.45, 0.85)
    barrel(0.7, 2.6, -0.2, 1.2, 0.48)
    crate(-0.7, 2.7, -0.2, (1.0, 1.0, 0.9), 0.15)
    coil(0.0, -3.9, 0.05, 0.6, 2, rr=0.1)
    # stern: lantern on a short pole; mooring ring at the bow and a rope over the side
    beam('belki', (1.45, 5.55, 0.9), (1.45, 5.55, 2.9), 0.14, 0.14)
    beam('belki', (1.45, 5.55, 2.8), (1.05, 5.55, 2.8), 0.1, 0.1)
    lantern(1.0, 5.55, 2.05, 0.75)
    lathe('zelazo', (0, -6.3, 1.65), [(0.2, -0.04), (0.25, 0), (0.2, 0.04), (0.15, 0)], 8, closed=True,
          rot=(0, math.pi / 2, 0))
    path_tube('lina', [(0, -6.3, 1.45), (0.3, -6.7, 1.1), (0.55, -6.9, 0.4), (0.7, -6.95, 0.0)], 0.08, 4)
    # punt pole along the gunwale
    beam('drewno_stare', (-1.6, -5.0, 1.15), (-1.55, 5.2, 1.28), 0.12, 0.12)


def m_zuraw_v1():
    """Post-and-jib crane (Gamma silhouette, no mast above the jib root): sill frame on stone pads, mast 10,
    jib rising to the -Y (water) side, strut, pulley, hanging crate sling, windlass at the back."""
    # stone pads + sill frame
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx('kamien', sx * 2.6 - 0.55, sx * 2.6 + 0.55, sy * 2.6 - 0.55, sy * 2.6 + 0.55, -0.2, 0.35)
    for sy in (-1, 1):
        beam('belki', (-3.1, sy * 2.6, 0.62), (3.1, sy * 2.6, 0.62), 0.5, 0.5)
    for sx in (-1, 1):
        beam('belki', (sx * 2.6, -3.1, 1.08), (sx * 2.6, 3.1, 1.08), 0.46, 0.42)
    beam('belki', (-2.6, 0, 1.08), (2.6, 0, 1.08), 0.5, 0.42)
    beam('belki', (0, -2.6, 0.62), (0, 2.6, 0.62), 0.5, 0.5)
    # mast and four raking struts (a pyramid from the sills to Z 4.6)
    top = 10.0
    beam('drewno', (0, 0, 0.9), (0, 0, top), 0.9, 0.9)
    bx('belki', -0.55, 0.55, -0.55, 0.55, 3.3, 3.6)
    for (sx, sy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        beam('belki', (sx * 2.5, sy * 2.5, 1.3), (sx * 0.5, sy * 0.5, 4.6), 0.38, 0.32)
    # jib: from the mast head up and out over the water
    root = Vector((0, -0.1, top - 0.2))
    tip = Vector((0, -8.6, 13.3))
    beam('drewno', root, tip, 0.62, 0.62, up=(1, 0, 0))
    beam('belki', (0, 0, 6.0), root.lerp(tip, 0.5), 0.46, 0.4, up=(1, 0, 0))
    # iron straps at the joints, mast head cap
    for p in (root.lerp(tip, 0.5), Vector((0, 0, 6.0))):
        bx('zelazo', p.x - 0.36, p.x + 0.36, p.y - 0.2, p.y + 0.2, p.z - 0.32, p.z + 0.32)
    bx('belki', -0.6, 0.6, -0.6, 0.6, top - 0.05, top + 0.25)
    cyl('deski_ciemne', (0, 0, top + 0.55), 0.95, 0.6, 4, r2=0.08, rot=(0, 0, math.pi / 4))
    # tip: cheek plates + sheave
    for sx in (-1, 1):
        bx('belki', sx * 0.34 - 0.06, sx * 0.34 + 0.06, tip.y - 0.55, tip.y + 0.5, tip.z - 0.75, tip.z + 0.3)
    cyl('zelazo', (0, tip.y, tip.z - 0.35), 0.42, 0.22, 10, rot=(0, math.pi / 2, 0))
    # rope: tip -> hook, and tip back along the jib to the mast and down to the windlass
    hook = Vector((0, tip.y - 0.4, 1.8))
    tube('lina', (0, tip.y - 0.4, tip.z - 0.35), hook, 0.07, 4)
    path_tube('lina', [(0, tip.y + 0.35, tip.z - 0.62), root.lerp(tip, 0.5) + Vector((0, 0.0, -0.45)),
                       (0, -0.55, top - 0.7), (0, -0.55, 3.2), (0, -0.4, 2.1)], 0.07, 4)
    lathe('zelazo', tuple(hook - Vector((0, 0, 0.35))), [(0.22, -0.04), (0.28, 0), (0.22, 0.04), (0.16, 0)], 8,
          closed=True, rot=(0, math.pi / 2, 0))
    # sling with a crate under the hook
    cz = -1.7
    crate(0, hook.y, cz, (1.5, 1.5, 1.4), 0.2, m='deski_ciemne')
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube('lina', (sx * 0.62, hook.y + sy * 0.62, cz + 1.4), (0, hook.y, hook.z - 0.6), 0.05, 4)
    # windlass at the back (+Y): two posts, drum with rope, two crank handles (no cross shapes)
    for sx in (-1, 1):
        beam('belki', (sx * 1.6, 1.6, 0.9), (sx * 1.6, 1.6, 3.0), 0.36, 0.36)
    cyl('drewno', (0, 1.6, 2.5), 0.45, 2.7, 10, rot=(0, math.pi / 2, 0))
    lathe('lina', (0, 1.6, 2.5), [(0.53, -0.7), (0.53, 0.7)], 10, False, False, rot=(0, math.pi / 2, 0))
    for sx in (-1, 1):
        x = sx * 1.95
        beam('zelazo', (x, 1.6, 2.5), (x, 1.6, 1.75), 0.1, 0.1)
        beam('zelazo', (x, 1.6, 1.75), (x + sx * 0.5, 1.6, 1.75), 0.08, 0.08)
        beam('drewno', (x + sx * 0.5, 1.6, 1.75), (x + sx * 0.95, 1.6, 1.75), 0.14, 0.14)
    # lantern on a bracket on the mast (water side)
    beam('belki', (0, -0.45, 5.2), (0, -1.4, 5.2), 0.16, 0.16)
    tube('metal', (0, -1.3, 5.15), (0, -1.3, 4.85), 0.03, 4)
    lantern(0, -1.3, 4.1, 0.9)
    # cargo at the foot: crates, sacks, barrel, coil
    crate(-2.2, -2.3, 1.29, (1.4, 1.4, 1.2), 0.1)
    crate(-2.0, -2.2, 2.49, (1.1, 1.1, 1.0), -0.25, m='deski_ciemne')
    crate(3.9, -1.0, 0.0, (1.4, 1.4, 1.3), 0.4)
    sack(2.3, -2.6, 1.29, 0.95)
    sack(3.9, -1.0, 1.3, 0.8)
    barrel(-3.9, 1.2, 0.0, 1.7, 0.65)
    coil(2.1, 2.3, 1.29, 0.7, 2)


def bollard_wood(x, y, h=2.4, r=0.42):
    """Thick timber bollard: wet-dark foot, iron band, mushroom-cut top."""
    lathe('drewno_stare', (x, y, 0), [(r * 1.05, -0.3), (r, 0.3), (r * 0.94, h * 0.7), (r * 0.9, h - 0.25),
                                      (r * 1.12, h - 0.12), (r * 1.0, h), (0.0, h + 0.08)], 8, cap0=False)
    lathe('mokre', (x, y, 0), [(r * 1.08, -0.3), (r * 1.03, 0.32)], 8, False, False)
    lathe('zelazo', (x, y, 0), [(r * 0.98, h * 0.7 - 0.1), (r * 0.98, h * 0.7 + 0.08)], 8, False, False)
    bx('kamien', x - 0.75, x + 0.75, y - 0.75, y + 0.75, -0.1, 0.08)


def m_slupki_v1():
    """Three timber bollards in a row (X), rope swags between, rope wraps, a coil and a lead off the edge (-Y)."""
    xs = [-4.0, 0.0, 4.0]
    h = [2.4, 2.1, 2.5]
    for x, hh in zip(xs, h):
        bollard_wood(x, 0.0, hh)
    for i in range(2):
        rope((xs[i] + 0.4, 0, h[i] - 0.55), (xs[i + 1] - 0.4, 0, h[i + 1] - 0.55), 0.7, 0.09, 8)
    for x, hh in zip(xs, h):
        wrap((x, 0.0), 0.48, hh - 0.75, 1.5, 0.3)
    # mooring line from the right bollard over the edge towards the water (-Y), ends below ground level
    path_tube('lina', [(4.0, -0.48, 1.4), (4.1, -1.3, 0.75), (4.15, -2.1, 0.1), (4.2, -2.6, -0.9)], 0.1, 4)
    coil(-2.0, 1.4, 0.0, 0.8, 3)
    # wooden kerb (fender beam) along the edge between the bollards
    beam('belki', (-5.4, -1.0, 0.18), (5.4, -1.0, 0.18), 0.4, 0.36, up=(0, 0, 1))
    bucket(1.8, 1.2, 0.0, 0.4, 0.65)


# ================================================================================================ MODELS v2
def masonry_ring(x0, x1, y0, y1, courses, coping_z, coping_m='kamien_jasny', open_side=None):
    """Coursed stone walls around a rectangle (outer faces out), with an overhanging coping."""
    sides = [((x0, y0), (x1, y0), (0, -1), 'S'), ((x1, y0), (x1, y1), (1, 0), 'E'),
             ((x1, y1), (x0, y1), (0, 1), 'N'), ((x0, y1), (x0, y0), (-1, 0), 'W')]
    for (p0, p1, out, name) in sides:
        if name == open_side:
            continue
        for (za, zb, m) in courses:
            stone_course(m, p0, p1, za, zb, out, 0.5, top=False, face_only=True)
        # coping slabs
        stone_course(coping_m, (p0[0] + out[0] * 0.15, p0[1] + out[1] * 0.15),
                     (p1[0] + out[0] * 0.15, p1[1] + out[1] * 0.15), coping_z - 0.38, coping_z, out, 0.8,
                     1.3, 2.2, 0.02)


def m_pomost_v2():
    """Stone jetty 8 x 16 with a parapet (murek) on -X, lantern pillar at the water end, stone bollards and timber
    fenders on +X (the mooring side), iron ladder. Deck top Z 1.5."""
    courses = [(-1.6, -0.6, 'kamien_mokry'), (-0.6, 0.35, 'kamien_mokry'), (0.35, 1.12, 'kamien')]
    masonry_ring(-4.0, 4.0, -8.0, 8.0, courses, 1.5, open_side='N')
    # paving inside the coping
    put('bruk', [(-3.6, -7.6, 1.46), (3.6, -7.6, 1.46), (3.6, 8.0, 1.46), (-3.6, 8.0, 1.46)], [[0, 1, 2, 3]])
    # moss line on the wet stone at the waterline
    for (p0, p1) in (((-4.06, -8.0), (-4.06, 8.0)), ((4.06, -8.0), (4.06, 8.0)), ((-4.0, -8.06), (4.0, -8.06))):
        d = Vector((p1[0] - p0[0], p1[1] - p0[1], 0))
        o = Vector((0, 0, 0))
        put('mech', [(p0[0], p0[1], 0.25), (p1[0], p1[1], 0.25), (p1[0], p1[1], 0.42), (p0[0], p0[1], 0.42)],
            [[0, 1, 2, 3], [3, 2, 1, 0]])
    # parapet (murek) on the -X edge: blocks + rounded coping, a gap at the land end
    for (za, zb, m) in ((1.5, 2.15, 'kamien'), (2.15, 2.75, 'kamien_ciemny')):
        stone_course(m, (-4.0, -6.2), (-4.0, 6.6), za, zb, (-1, 0), 0.7, top=False)
        stone_course(m, (-3.3, 6.6), (-3.3, -6.2), za, zb, (1, 0), 0.0, top=False, face_only=True)
    y = -6.2
    while y < 6.5:
        ln = min(rng.uniform(1.3, 2.0), 6.6 - y)
        prism('kamien_jasny', [(-0.45, 0), (0.45, 0), (0.45, 0.14), (0.25, 0.3), (-0.25, 0.3), (-0.45, 0.14)],
              ln - 0.05, (-3.65, y + ln / 2, 2.75 + rng.uniform(-0.02, 0.02)), (0, 0, 0))
        y += ln
    # lantern pillar at the water end (-X corner), standing on the parapet line
    bx('kamien', -4.0, -2.9, -8.0, -6.9, 1.5, 4.6)
    bx('kamien_jasny', -4.12, -2.78, -8.12, -6.78, 4.6, 4.85)
    bx('kamien_jasny', -4.12, -2.78, -8.12, -6.78, 1.5, 1.75)
    lantern(-3.45, -7.45, 4.85, 1.0, roof='metal')
    # stone bollards on the +X edge, iron rings on the face, timber fenders
    for yy in (-6.6, 0.0, 6.0):
        lathe('kamien_jasny', (3.2, yy, 1.46), [(0.42, 0), (0.36, 0.5), (0.3, 0.75), (0.42, 0.9), (0.36, 1.05),
                                                (0.0, 1.1)], 8, cap0=False)
        wrap((3.2, yy), 0.4, 2.0, 1.0, 0.0) if yy == 0.0 else None
    for yy in (-3.3, 3.0):
        ring_iron(4.05, yy, 0.75, face='x')
    for yy in (-7.0, -4.6, -1.8, 1.4, 4.4, 7.2):
        bx('mokre', 4.05, 4.42, yy - 0.2, yy + 0.2, -1.2, 0.3, top=False)
        bx('drewno_stare', 4.05, 4.42, yy - 0.2, yy + 0.2, 0.3, 1.35)
    # iron ladder at the end (+X half)
    for xx in (1.6, 2.4):
        beam('zelazo', (xx, -8.15, 1.6), (xx, -8.15, -1.2), 0.08, 0.08)
    for zz in (1.1, 0.5, -0.1, -0.7):
        beam('zelazo', (1.6, -8.17, zz), (2.4, -8.17, zz), 0.06, 0.06)
    # mooring line from the middle bollard down to the water
    path_tube('lina', [(3.55, 0.0, 2.1), (4.4, 0.2, 1.5), (5.0, 0.4, 0.6), (5.3, 0.5, -0.4)], 0.1, 4)
    # a little cargo
    barrel(1.8, 5.8, 1.46, 1.6, 0.62)
    barrel(0.5, 6.6, 1.46, 1.5, 0.58, m='deski_ciemne')
    crate(-2.2, 5.2, 1.46, (1.3, 1.3, 1.1), 0.2)
    coil(1.9, -5.4, 1.46, 0.75, 3)
    lathe('plotno_ciemne', (-2.2, -3.0, 1.46), [(0.5, 0), (0.65, 0.5)], 8, cap0=True, cap1=False)


def m_schody_v2():
    """Stairs running ALONG the quay wall (the wall is behind, +Y, render-only), from the top landing Z 4 at -X down
    to a landing Z 0.4 at +X; a stepped parapet on the water side (-Y) opens at the bottom landing to the water."""
    W = 8.0
    y0, y1 = -4.0, 4.0
    XT0, XT1 = -8.5, -6.5            # top landing
    T = 1.5
    steps = [(XT0, XT1, 4.0)]
    for i in range(1, 7):
        xa = XT1 + (i - 1) * T
        steps.append((xa, xa + T, 4.0 - 0.6 * i))
    steps[-1] = (steps[-1][0], 8.5, 0.4)          # bottom landing x 1.0 .. 8.5
    # steps: slabs (2 stones across 8) + risers; mass below them is the masonry face on -Y
    for (xa, xb, z) in steps:
        for (ya, yb) in ((y0, 0.0), (0.0, y1)):
            dz = rng.uniform(-0.04, 0.03)
            m_t = 'kamien' if z > 0.5 else 'kamien_mokry'
            put(m_t, [(xa + 0.03, ya + 0.03, z + dz), (xb - 0.03, ya + 0.03, z + dz), (xb - 0.03, yb - 0.03, z + dz),
                      (xa + 0.03, yb - 0.03, z + dz)], [[0, 1, 2, 3]])
            # riser (front, -X facing is the step up from the previous tread: the face at xa toward -X? no: the
            # stairs descend to +X, so the riser of a tread faces +X at xb)
        bx('kamien', xb - 0.0, xb + 0.02, y0, y1, z - 0.6, z, top=False) if z > 0.5 else None
    # the masonry body facing the water (-Y): profile prism (stepped top) from riverbed -2.2
    prof = [(XT0, -2.2), (8.5, -2.2)]
    for (xa, xb, z) in reversed(steps):
        prof += [(xb, z), (xa, z)]
    prof = prof[:2] + prof[2:]
    # dedupe consecutive points
    clean = []
    for p in prof:
        if not clean or (abs(clean[-1][0] - p[0]) > 1e-4 or abs(clean[-1][1] - p[1]) > 1e-4):
            clean.append(p)
    # wet band lower part + stone upper: two prisms split at z 0.35
    lower = [(XT0, -2.2), (8.5, -2.2), (8.5, 0.35), (XT0, 0.35)]
    prism('kamien_mokry', lower, 0.4, (0, y0 - 0.2 + 0.0, 0))
    upper = [(x, max(z, 0.35)) for (x, z) in clean if z >= 0.35] or []
    up_poly = [(XT0, 0.35), (8.5, 0.35)] + [(x, z) for (x, z) in clean[2:] if z > 0.35]
    up_poly = [(XT0, 0.35)] + [(x, z) for (x, z) in clean[2:] if z > 0.35][::-1]
    pts = [(XT0, 0.35), (1.0, 0.35)]
    for (xa, xb, z) in reversed(steps[:-1]):
        pts += [(xb, z), (xa, z)]
    clean = []
    for p in pts:
        if not clean or (abs(clean[-1][0] - p[0]) > 1e-4 or abs(clean[-1][1] - p[1]) > 1e-4):
            clean.append(p)
    prism('kamien', clean, 0.4, (0, y0 - 0.2, 0))
    # course lines on the face: thin darker bands (joint shadows) every 0.8
    for zz in (-1.4, -0.6, 0.2, 1.0, 1.8, 2.6, 3.4):
        xs = [xa for (xa, xb, z) in steps[:-1] if z > zz + 0.05]
        if zz < 0.4:
            xr = 8.5
        else:
            xr = max([xb for (xa, xb, z) in steps if z > zz + 0.05] + [XT0])
        put('kamien_ciemny', [(XT0, y0 - 0.405, zz), (xr, y0 - 0.405, zz), (xr, y0 - 0.405, zz + 0.06),
                              (XT0, y0 - 0.405, zz + 0.06)], [[0, 1, 2, 3]])
    # end face at +X (riverbed to landing)
    put('kamien_mokry', [(8.5, y0 - 0.4, -2.2), (8.5, y1, -2.2), (8.5, y1, 0.4), (8.5, y0 - 0.4, 0.4)], [[0, 1, 2, 3]])
    put('kamien_mokry', [(XT0, y0 - 0.4, -2.2), (XT0, y0 - 0.4, 0.35), (XT0, y1, 0.35), (XT0, y1, -2.2)], [[0, 1, 2, 3]])
    stone_course('kamien', (XT0, y1), (XT0, y0 - 0.4), 0.35, 1.6, (-1, 0), 0.0, top=False, face_only=True)
    stone_course('kamien', (XT0, y1), (XT0, y0 - 0.4), 1.6, 2.8, (-1, 0), 0.0, top=False, face_only=True)
    stone_course('kamien', (XT0, y1), (XT0, y0 - 0.4), 2.8, 4.0, (-1, 0), 0.0, top=False, face_only=True)
    # parapet (murek) on -Y following the steps, opening at the bottom landing (x 2.5..7.0)
    for (xa, xb, z) in steps[:-1]:
        top = z + 1.05
        bx('kamien', xa, xb, y0 - 0.75, y0 + 0.05, z - 0.6 if z > 0.6 else 0.35, top - 0.22, top=False)
        prism('kamien_jasny', [(-0.5, 0), (0.5, 0), (0.5, 0.12), (0.28, 0.28), (-0.28, 0.28), (-0.5, 0.12)],
              xb - xa, ((xa + xb) / 2, y0 - 0.35, top - 0.22 + rng.uniform(-0.02, 0.02)), (0, 0, math.pi / 2))
    xa = steps[-1][0]
    bx('kamien', xa, xa + 1.5, y0 - 0.75, y0 + 0.05, 0.35, 1.25, top=False)
    prism('kamien_jasny', [(-0.5, 0), (0.5, 0), (0.5, 0.12), (0.28, 0.28), (-0.28, 0.28), (-0.5, 0.12)],
          1.5, (xa + 0.75, y0 - 0.35, 1.25), (0, 0, math.pi / 2))
    # end post at the far side of the opening, with a stone bollard + ring
    bx('kamien', 7.0, 8.5, y0 - 0.75, y0 + 0.05, 0.35, 1.45)
    bx('kamien_jasny', 6.9, 8.6, y0 - 0.85, y0 + 0.15, 1.45, 1.65)
    lathe('kamien_jasny', (4.6, y0 + 0.9, 0.4), [(0.4, 0), (0.33, 0.5), (0.28, 0.72), (0.4, 0.86), (0.0, 0.95)], 8,
          cap0=False)
    ring_iron(7.75, y0 - 0.86, 0.95, face='y')
    # submerged step in the opening
    bx('kamien_mokry', 2.5, 7.0, y0 - 1.6, y0 - 0.4, -2.2, -0.35)
    # newel post with a lantern at the top landing (water side) and a small one at the bottom landing
    bx('kamien', XT0, XT0 + 1.3, y0 - 0.85, y0 + 0.45, 4.0, 6.0)
    bx('kamien_jasny', XT0 - 0.12, XT0 + 1.42, y0 - 0.97, y0 + 0.57, 6.0, 6.25)
    lantern(XT0 + 0.65, y0 - 0.2, 6.25, 1.0)
    # moss on the wet stone, algae on the submerged step
    for i in range(5):
        sphere('mech', (rng.uniform(-7, 8), y0 - 0.45, rng.uniform(0.1, 0.4)), 0.35, 0, (1.8, 0.5, 0.4), lumpy=0.3)
    for i in range(3):
        sphere('mech', (rng.uniform(3, 6.5), y0 - 1.0, -0.33), 0.3, 0, (1.6, 1.0, 0.25), lumpy=0.3)
    # iron handrail along the wall side (+Y) on brackets
    rail = []
    for (xa, xb, z) in steps[1:-1]:
        rail.append(((xa + xb) / 2, z))
    for (x, z) in rail:
        beam('zelazo', (x, y1 - 0.05, z + 1.0), (x, y1 - 0.35, z + 1.0), 0.07, 0.07)
    path_tube('zelazo', [(x, y1 - 0.38, z + 1.0) for (x, z) in rail], 0.07, 4)
    coil(5.5, 2.2, 0.4, 0.7, 3)
    barrel(7.3, 2.6, 0.4, 1.5, 0.6)
    crate(6.0, 3.0, 0.4, (1.2, 1.2, 1.0), 0.3)


def m_lodz_v2(bands=('smola', 'smola', 'deski_ciemne', 'deski'), strake=('belki', 0.09), v4=False):
    """Square-ended barge 4 x 12 with a canvas canopy on hoops over the stern half, cargo up front, steering sweep."""
    st = []
    N = 11
    for i in range(N):
        t = i / (N - 1)
        y = -6.0 + 12.0 * t
        hw = 1.95 - 0.3 * max(0.0, (0.18 - t) / 0.18) ** 1.3 - 0.2 * max(0.0, (t - 0.85) / 0.15) ** 1.3
        zb = -0.45 + 0.75 * max(0.0, (0.22 - t) / 0.22) ** 1.6 + 0.45 * max(0.0, (t - 0.82) / 0.18) ** 1.6
        zg = 0.9 + 0.45 * max(0.0, (0.2 - t) / 0.2) ** 1.5 + 0.25 * max(0.0, (t - 0.85) / 0.15) ** 1.5
        st.append((y, hw, zb, zg, 0.82))
    So, Si = hull(st, list(bands), cap_bow=True, cap_stern=True)
    # rubbing strake along the sheer
    for sx in (-1, 1):
        pts = [(sx * (s[1] + 0.05), s[0], s[3] - 0.18) for s in st]
        path_tube(strake[0], pts, strake[1], 4)
    # floor and two thwarts
    for x in (-0.7, 0.0, 0.7):
        beam('deski_szare', (x, -4.6, -0.27), (x, 4.8, -0.27), 0.6, 0.06)
    for yy in (-4.3, 0.2):
        bx('deski', -1.78, 1.78, yy - 0.3, yy + 0.3, 0.45, 0.58)
    # canopy: 4 hoops + canvas loft over y 0.6 .. 5.0
    hoops = [0.8, 2.2, 3.6, 5.0]
    R = 1.75
    segs = 8
    for yy in hoops:
        k = min(range(N), key=lambda j: abs(st[j][0] - yy))
        z0 = st[k][3]
        pts = [(R * math.cos(math.pi * a / segs), yy, z0 + 0.05 + 1.6 * math.sin(math.pi * a / segs))
               for a in range(segs + 1)]
        path_tube('belki', pts, 0.08, 4)
    verts, faces = [], []
    for i, yy in enumerate(hoops):
        k = min(range(N), key=lambda j: abs(st[j][0] - yy))
        z0 = st[k][3]
        sag = 0.0 if i in (0, len(hoops) - 1) else 0.08
        for a in range(segs + 1):
            ang = math.pi * a / segs
            verts.append(((R + 0.05) * math.cos(ang), yy, z0 + 0.12 + (1.65 - sag) * math.sin(ang)))
    for i in range(len(hoops) - 1):
        for a in range(segs):
            p = i * (segs + 1) + a
            q = p + segs + 1
            faces.append([p, q, q + 1, p + 1])
            faces.append([p + 1, q + 1, q, p])
    put('plotno', verts, faces)
    if v4:
        # v4: lantern standing on a short post at the bow (nothing hangs from the hoops)
        beam('belki', (1.1, -4.9, -0.24), (1.1, -4.9, 1.75), 0.18, 0.18)
        bx('belki', 0.92, 1.28, -5.08, -4.72, 1.75, 1.83, bottom=True)
        lantern(1.1, -4.9, 1.83, 0.7)
    else:
        # canopy front lantern hanging from the first hoop
        tube('metal', (0, 0.6, 2.4), (0, 0.6, 2.15), 0.03, 4)
        lantern(0, 0.6, 1.45, 0.75)
    # cargo up front: barrels and sacks
    barrel(-0.85, -2.6, -0.24, 1.3, 0.55)
    barrel(0.85, -2.5, -0.24, 1.3, 0.55, m='deski_ciemne')
    barrel(0.0, -1.3, -0.24, 1.25, 0.52)
    sack(-0.8, -0.9, -0.24, 0.85)
    sack(0.9, -1.0, -0.24, 0.85)
    crate(0.0, -2.6, 1.05, (1.1, 1.1, 0.9), 0.2, m='deski_ciemne')
    # steering sweep over the stern, on a post
    beam('belki', (0.0, 5.7, 1.0), (0.0, 5.7, 1.3 if v4 else 1.9), 0.2, 0.2)
    if v4:
        # v4: shorter sweep (tip 0.6 past the stern) and a short bow line, so the barge reads 12 long overall
        beam('drewno', (0.25, 3.2, 2.3), (0.0, 6.6, 0.85), 0.14, 0.14)
        beam('drewno', (0.0, 6.1, 1.05), (0.0, 6.9, 0.7), 0.08, 0.42, up=(1, 0, 0))
    else:
        beam('drewno', (0.25, 2.6, 2.4), (0.0, 8.0, 0.2), 0.14, 0.14)
        beam('drewno', (0.0, 7.2, 0.55), (0.0, 8.4, -0.05), 0.08, 0.5, up=(1, 0, 0))
    # bow: mooring cleat + rope over the bow
    bx('belki', -0.3, 0.3, -5.85, -5.5, 1.2, 1.45)
    if v4:
        path_tube('lina', [(0, -5.7, 1.45), (0.1, -6.0, 1.3), (0.2, -6.15, 0.8)], 0.08, 4)
    else:
        path_tube('lina', [(0, -5.7, 1.45), (0.1, -6.1, 1.35), (0.3, -6.5, 0.8), (0.4, -6.8, 0.0)], 0.08, 4)
    coil(0.0, -4.95, 0.45, 0.5, 2, rr=0.09)


def timber_wall(x0, x1, y, z0, z1, posts, rails, braces, side=-1, m_fill='tynk', windows=()):
    """Half-timber wall in the XZ plane at y (outer face toward side): plaster fill, posts, rails, corner braces
    (single diagonals at the corners only, never forming a cross), windows [(xc, zc, w, h, lit)]."""
    o = side * 0.12
    put(m_fill, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [[0, 1, 2, 3]] if side < 0 else [[3, 2, 1, 0]])
    for x in posts:
        bx('belki', x - 0.18, x + 0.18, y + min(0, o) - 0.02, y + max(0, o) + 0.02, z0, z1)
    for z in rails:
        bx('belki', x0 - 0.05, x1 + 0.05, y + min(0, o) - 0.02, y + max(0, o) + 0.02, z - 0.16, z + 0.16)
    for (a, b) in braces:
        beam('belki', (a[0], y + o / 2, a[1]), (b[0], y + o / 2, b[1]), 0.26, abs(o) + 0.04, up=(0, 1, 0))
    for (xc, zc, w, h, lit) in windows:
        bx('okna' if lit else 'drzwi', xc - w / 2, xc + w / 2, y + o * 1.1 - 0.01, y + o * 1.1 + 0.01, zc - h / 2,
           zc + h / 2)
        for sx in (-1, 1):
            bx('okiennice', xc + sx * (w / 2 + 0.1) - (0.45 if sx > 0 else -0.45) * 0 + (0 if sx > 0 else -w * 0.5),
               xc + sx * (w / 2 + 0.1) + (w * 0.5 if sx > 0 else 0), y + o * 1.4 - 0.04, y + o * 1.4 + 0.04,
               zc - h / 2, zc + h / 2)
        bx('belki', xc - w / 2 - 0.15, xc + w / 2 + 0.15, y + o * 1.6 - 0.12, y + o * 1.6 + 0.12, zc - h / 2 - 0.2,
           zc - h / 2)
        if lit:
            LIGHTS.setdefault(GRP[0], []).append(Vector((xc, y + o * 4, zc)))


def m_zuraw_v2():
    """Treadwheel crane house: stone ground floor 7 x 6 x 4, jettied half-timber upper floor (open on +X to show the
    treadwheel), steep red tile gable roof (ridge ~14), jib out of the water gable (-Y) with pulley and a crate."""
    X0, X1, Y0, Y1 = -3.5, 3.5, -3.0, 3.0
    ZS = 4.0
    # stone ground floor: courses + quoins + door + ledge
    for (p0, p1, out) in (((X0, Y0), (X1, Y0), (0, -1)), ((X1, Y0), (X1, Y1), (1, 0)), ((X1, Y1), (X0, Y1), (0, 1)),
                          ((X0, Y1), (X0, Y0), (-1, 0))):
        for (za, zb) in ((0.0, 1.0), (1.0, 2.0), (2.0, 3.0), (3.0, ZS - 0.25)):
            stone_course('kamien' if za > 0 else 'kamien_ciemny', p0, p1, za, zb, out, 0.0, 1.0, 1.9, top=False,
                         face_only=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(4):
                zz = k * 0.95
                big = k % 2 == 0
                x, y = sx * 3.5, sy * 3.0
                bx('kamien_jasny', x - (0.1 if sx > 0 else (0.9 if big else 0.55)) + (0.0 if sx < 0 else -0.8 if big else -0.45) + (0.8 if sx > 0 and big else 0.45 if sx > 0 else 0),
                   x + (0.1 if sx < 0 else 0.1), y - 0.1 if sy < 0 else y - (0.55 if big else 0.9),
                   y + (0.55 if big else 0.9) if sy < 0 else y + 0.1, zz + 0.03, zz + 0.92)
    bx('kamien_jasny', X0 - 0.15, X1 + 0.15, Y0 - 0.15, Y1 + 0.15, ZS - 0.28, ZS)
    # door on the -X side (to the quay), plank door with iron straps, stone lintel
    bx('drzwi', X0 - 0.06, X0 + 0.02, -0.9, 0.9, 0.0, 2.9)
    bx('kamien_jasny', X0 - 0.12, X0, -1.25, 1.25, 2.9, 3.4)
    for zz in (0.6, 2.2):
        bx('zelazo', X0 - 0.1, X0 - 0.04, -0.8, 0.6, zz, zz + 0.12)
    # upper floor: jetty 0.45 out on -Y/+Y/-X, Z 4..9.4
    U0, U1, V0, V1 = X0 - 0.45, X1 + 0.1, Y0 - 0.45, Y1 + 0.45
    ZT = 9.4
    bx('belki', U0, U1, V0, V1, ZS, ZS + 0.4)                     # floor plate / joists ends
    for yy in (V0 + 0.3, 0.0, V1 - 0.3):
        beam('belki', (X0 + 0.05, yy, ZS - 0.6), (U0 + 0.05, yy, ZS + 0.05), 0.24, 0.24, up=(0, 1, 0))
    # -Y gable wall (water) and +Y wall: timber frame + plaster; window lit on -Y
    for y, side in ((V0, -1), (V1, 1)):
        posts = [U0 + 0.18, -1.0, 1.0, U1 - 0.18]
        timber_wall(U0, U1, y, ZS + 0.4, ZT, posts, [ZS + 0.55, 6.9, ZT - 0.15],
                    [((U0 + 0.18, ZS + 0.55), (-1.0, 6.9)), ((U1 - 0.18, ZS + 0.55), (1.0, 6.9))], side,
                    windows=[(-2.25 if side < 0 else 2.25, 8.1, 0.9, 1.1, side < 0)])
    # -X wall: frame + plaster + a lit window
    o = -0.12
    put('tynk', [(U0, V1, ZS + 0.4), (U0, V0, ZS + 0.4), (U0, V0, ZT), (U0, V1, ZT)], [[0, 1, 2, 3]])
    for yy in (V0 + 0.18, -1.2, 1.2, V1 - 0.18):
        bx('belki', U0 - 0.14, U0 + 0.02, yy - 0.18, yy + 0.18, ZS + 0.4, ZT)
    for zz in (ZS + 0.55, 6.9, ZT - 0.15):
        bx('belki', U0 - 0.14, U0 + 0.02, V0, V1, zz - 0.16, zz + 0.16)
    bx('okna', U0 - 0.15, U0 - 0.13, -0.5, 0.5, 7.4, 8.6)
    for sy in (-1, 1):
        bx('okiennice', U0 - 0.2, U0 - 0.16, sy * 0.6 - (0.5 if sy < 0 else 0), sy * 0.6 + (0.5 if sy > 0 else 0),
           7.4, 8.6)
    LIGHTS.setdefault(GRP[0], []).append(Vector((U0 - 0.5, 0, 8.0)))
    # +X side: open framing (posts and rails only) showing the treadwheel
    for yy in (V0 + 0.18, V1 - 0.18):
        bx('belki', U1 - 0.36, U1, yy - 0.18, yy + 0.18, ZS + 0.4, ZT)
    bx('belki', U1 - 0.36, U1, V0, V1, ZT - 0.3, ZT)
    bx('belki', U1 - 0.36, U1, V0, V1, ZS + 0.4, ZS + 0.75)
    put('deski_ciemne', [(U1 - 2.6, V0 + 0.1, ZS + 0.42), (U1 - 2.6, V1 - 0.1, ZS + 0.42), (U0 + 0.2, V1 - 0.1, ZS + 0.42),
                         (U0 + 0.2, V0 + 0.1, ZS + 0.42)], [[0, 1, 2, 3]])
    # treadwheel (plane YZ, axis X) centred under the open side
    C = Vector((1.9, 0.0, 6.75))
    Rw, segs = 2.45, 16
    for xx in (C.x - 0.75, C.x + 0.75):
        pts = [(xx, C.y + Rw * math.cos(2 * math.pi * k / segs), C.z + Rw * math.sin(2 * math.pi * k / segs))
               for k in range(segs + 1)]
        path_tube('drewno', pts, 0.14, 4)
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.26
            beam('belki', (xx, C.y, C.z), (xx, C.y + (Rw - 0.1) * math.cos(a), C.z + (Rw - 0.1) * math.sin(a)), 0.16, 0.16,
                 up=(1, 0, 0))
    for k in range(segs):
        a = 2 * math.pi * (k + 0.5) / segs
        p = (C.y + (Rw - 0.05) * math.cos(a), C.z + (Rw - 0.05) * math.sin(a))
        beam('deski', (C.x - 0.82, p[0], p[1]), (C.x + 0.82, p[0], p[1]), 0.36, 0.08, up=(0, math.cos(a), math.sin(a)))
    cyl('belki', tuple(C), 0.28, 2.2, 8, rot=(0, math.pi / 2, 0))
    cyl('lina', (C.x - 1.35, C.y, C.z), 0.38, 0.5, 8, rot=(0, math.pi / 2, 0))
    # roof: steep gable, ridge along Y, eaves at ZT, ridge 14.1, tiles + courses + barge boards
    over_x, over_y = 0.9, 0.9
    hw = (U1 - U0) / 2 + over_x
    cx = (U0 + U1) / 2
    rise = 4.7
    for s in (-1, 1):
        L = math.hypot(hw, rise)
        ang = math.atan2(rise, hw)
        box('dachowka', (cx + s * hw / 2, (V0 + V1) / 2, ZT + rise / 2 + 0.1), (L, V1 - V0 + 2 * over_y, 0.24),
            (0, s * ang, 0))
        for k in range(1, 6):
            t = k / 6
            xx = cx + s * hw * (1 - t)
            zz = ZT + 0.1 + rise * t
            n_ = Vector((s * math.sin(ang), 0, math.cos(ang)))
            p = Vector((xx, 0, zz)) + n_ * 0.14
            box('dachowka_listwy', (p.x, (V0 + V1) / 2, p.z), (0.5, V1 - V0 + 2 * over_y + 0.04, 0.1), (0, s * ang, 0))
    box('belki', (cx, (V0 + V1) / 2, ZT + rise + 0.22), (0.42, V1 - V0 + 2 * over_y + 0.15, 0.34))
    # gable triangles (plaster + timber king post (stops below the ridge: no cross)), barge boards
    for y, side in ((V0, -1), (V1, 1)):
        tri = [(U0, y, ZT), (U1, y, ZT), (cx, y, ZT + rise - 0.25)]
        put('tynk', tri, [[0, 1, 2]] if side < 0 else [[2, 1, 0]])
        o = side * 0.12
        for (a, b) in (((U0 - over_x * 0.3, ZT - 0.1), (cx, ZT + rise + 0.05)), ((U1 + over_x * 0.3, ZT - 0.1),
                                                                                 (cx, ZT + rise + 0.05))):
            beam('belki', (a[0], y + side * (over_y - 0.05), a[1]), (b[0], y + side * (over_y - 0.05), b[1]), 0.3, 0.14,
                 up=(0, 1, 0))
        for xx in (cx - 1.4, cx + 1.4):
            bx('belki', xx - 0.16, xx + 0.16, y + min(0, o) - 0.02, y + max(0, o) + 0.02, ZT, ZT + rise * 0.55)
    # jib out of the water gable (-Y) through a hatch, braced from the stone wall
    root = Vector((0.0, 1.0, 9.0))
    tip = Vector((0.0, -7.6, 9.9))
    beam('drewno', root, tip, 0.6, 0.6, up=(1, 0, 0))
    bx('drzwi', -0.75, 0.75, V0 - 0.14, V0 - 0.12, 8.3, 9.7)
    beam('belki', (0.0, Y0 - 0.15, ZS + 0.2), (0.0, -5.6, 9.5), 0.42, 0.42, up=(1, 0, 0))
    bx('zelazo', -0.36, 0.36, -5.8, -5.4, 9.25, 9.95)
    for sx in (-1, 1):
        bx('belki', sx * 0.34 - 0.06, sx * 0.34 + 0.06, tip.y - 0.5, tip.y + 0.5, tip.z - 0.75, tip.z + 0.3)
    cyl('zelazo', (0, tip.y, tip.z - 0.35), 0.42, 0.22, 10, rot=(0, math.pi / 2, 0))
    hook = Vector((0, tip.y - 0.4, 0.6))
    tube('lina', (0, tip.y - 0.4, tip.z - 0.35), hook, 0.07, 4)
    path_tube('lina', [(0, tip.y + 0.35, tip.z - 0.62), (0, -2.0, 9.0), (0, -1.0, 8.6), (0.0, C.y, C.z + 0.38)], 0.07, 4)
    lathe('zelazo', tuple(hook - Vector((0, 0, 0.35))), [(0.22, -0.04), (0.28, 0), (0.22, 0.04), (0.16, 0)], 8,
          closed=True, rot=(0, math.pi / 2, 0))
    # hanging barrel in a rope sling
    barrel(0, hook.y, -2.5, 1.5, 0.6)
    for sx in (-1, 1):
        tube('lina', (sx * 0.55, hook.y, -1.1), (0, hook.y, hook.z - 0.6), 0.05, 4)
    # a lantern by the door and goods on the quay side
    beam('belki', (X0 - 0.05, 1.4, 3.2), (X0 - 0.85, 1.4, 3.2), 0.14, 0.14)
    tube('metal', (X0 - 0.75, 1.4, 3.15), (X0 - 0.75, 1.4, 2.85), 0.03, 4)
    lantern(X0 - 0.75, 1.4, 2.15, 0.8)
    crate(-4.6, -2.6, 0.0, (1.4, 1.4, 1.2), 0.15)
    crate(-4.5, -2.5, 1.2, (1.0, 1.0, 0.9), -0.3, m='deski_ciemne')
    sack(-2.4, -4.0, 0.0, 0.95)
    sack(-1.3, -4.2, 0.0, 0.9)
    barrel(1.9, -4.1, 0.0, 1.6, 0.62)


def m_slupki_v2():
    """Granite kerb 10 long with two cast-iron bollards and one heavy stone bollard; figure-eight rope, a swag,
    a line led over the kerb edge to the water side (-Y), and a coil."""
    # kerb slabs (edge stones) with a rounded front
    x = -5.0
    while x < 5.0 - 0.1:
        ln = min(rng.uniform(1.6, 2.4), 5.0 - x)
        dz = rng.uniform(-0.03, 0.03)
        prism('kamien_jasny', [(-0.9, 0), (0.9, 0), (0.9, 0.42), (-0.75, 0.42), (-0.9, 0.3)], ln - 0.06,
              (x + ln / 2, 0, dz), (0, 0, math.pi / 2))
        x += ln
    put('kamien_mokry', [(-5.0, -0.92, -1.4), (5.0, -0.92, -1.4), (5.0, -0.92, 0.0), (-5.0, -0.92, 0.0)], [[0, 1, 2, 3]])
    # cast-iron bollards
    prof = [(0.5, 0.42), (0.4, 0.6), (0.3, 0.95), (0.29, 1.3), (0.44, 1.48), (0.47, 1.62), (0.36, 1.76), (0.0, 1.8)]
    for xx in (-3.2, 3.4):
        lathe('metal', (xx, 0.1, 0), prof, 10, cap0=False)
        lathe('rdza', (xx, 0.1, 0), [(0.52, 0.42), (0.44, 0.58)], 10, False, False)
    # stone bollard (heavy, octagonal) in the middle
    lathe('kamien', (0.0, 0.15, 0), [(0.62, 0.42), (0.55, 1.2), (0.5, 1.55), (0.62, 1.75), (0.55, 1.95), (0.0, 2.05)],
          8, cap0=False, a0=math.pi / 8)
    lathe('zelazo', (0.0, 0.15, 0), [(0.58, 1.05), (0.58, 1.22)], 8, False, False, a0=math.pi / 8)
    # figure-eight on the left iron bollard
    pts = []
    for i in range(25):
        t = 2 * math.pi * i / 24
        pts.append((-3.2 + 0.42 * math.sin(t), 0.1 + 0.42 * math.cos(t), 1.12 + 0.12 * math.sin(2 * t) + 0.004 * i))
    path_tube('lina', pts, 0.1, 4)
    # swag between the stone and the right iron bollard, wrap on the stone one
    wrap((0.0, 0.15), 0.62, 1.25, 1.5, 0.2)
    rope((0.6, 0.15, 1.35), (3.0, 0.1, 1.25), 0.55, 0.09, 8)
    wrap((3.4, 0.1), 0.35, 1.0, 1.5, 0.22)
    # line from the left bollard over the kerb front and down (towards a boat)
    path_tube('lina', [(-3.2, -0.3, 1.12), (-3.0, -0.75, 0.75), (-2.85, -1.05, 0.3), (-2.7, -1.25, -0.6),
                       (-2.6, -1.4, -1.3)], 0.1, 4)
    coil(1.7, 0.35, 0.42, 0.65, 3)
    coil(-1.4, 0.4, 0.42, 0.5, 2, rr=0.1)


# ================================================================================================ MODELS v3
def m_pomost_v3():
    """Timber pier 8 x 16 (land end +Y, water end -Y), deck top Z 1.5. Eight thick piles (0.9) outside the deck
    edges, Z -2 .. 2.2 (0.7 above the deck), cap beams, stringers, diagonal braces between piles (never an X)."""
    W, L = 8.0, 16.0
    rows = [-7.4, -2.5, 2.5, 7.4]
    PX = 4.3
    tops = {}
    for yy in rows:
        for sx in (-1, 1):
            tops[(yy, sx)] = pile(sx * PX, yy, -2.0, 2.2, 0.45, wet_top=0.45, lean=0.05)
    # cap beams across each pile row (through the piles), stringers along Y
    for yy in rows:
        beam('belki', (-PX - 0.3, yy, 1.0), (PX + 0.3, yy + rng.uniform(-0.05, 0.05), 1.0), 0.42, 0.34)
    for xx in (-3.2, 0.0, 3.2):
        beam('belki', (xx, -8.0, 1.25), (xx, 8.0, 1.25), 0.36, 0.16)
    # diagonal braces in the plane of the piles, under the deck (single diagonals, different bays)
    for sx, (ia, ib), down in ((1, (0, 1), True), (1, (2, 3), False), (-1, (1, 2), True)):
        ya, yb = rows[ia] + 0.35, rows[ib] - 0.35
        za, zb = (0.85, -0.55) if down else (-0.55, 0.85)
        beam('drewno_stare', (sx * PX, ya, za), (sx * PX, yb, zb), 0.26, 0.2, up=(1, 0, 0))
    # deck planks across (X): uneven lengths, colours, small tilts, two wider gaps, one broken plank
    y = -8.0
    k = 0
    while y < 8.0 - 0.3:
        w = rng.uniform(0.78, 0.95)
        y1 = min(8.0, y + w)
        m = rng.choice(['deski', 'deski', 'deski_ciemne', 'deski_szare'])
        x0 = -W / 2 - rng.uniform(0.0, 0.2)
        x1 = W / 2 + rng.uniform(0.0, 0.2)
        if k == 9:
            x1 = 1.2
        dz = rng.uniform(-0.03, 0.04)
        with frame(xform((0, (y + y1) / 2, 1.42 + dz), (rng.uniform(-0.02, 0.02), rng.uniform(-0.012, 0.012),
                                                       rng.uniform(-0.015, 0.015)))):
            bx(m, x0, x1, -(y1 - y) / 2 + 0.04, (y1 - y) / 2 - 0.04, -0.08, 0.08)
        y = y1 + (0.06 if k not in (4, 12) else 0.16)
        k += 1
    # kerb beams along both edges (between the piles), gap at the ladder
    for sx in (-1, 1):
        beam('belki', (sx * 3.6, -6.6 if sx == 1 else -8.0, 1.62), (sx * 3.6, 8.0, 1.62), 0.3, 0.24)
    # ladder down to the water at the end (+X half)
    for xx in (2.2, 3.1):
        beam('drewno_stare', (xx, -8.25, 1.9), (xx, -8.35, -1.2), 0.16, 0.14)
    for zz in (1.1, 0.45, -0.2, -0.85):
        beam('drewno_stare', (2.15, -8.3, zz), (3.15, -8.3, zz), 0.12, 0.12)
    # rope wraps on two piles (mooring posts) on the +X side
    for key in ((rows[0], 1), (rows[2], 1), (rows[3], -1)):
        t = tops[key]
        wrap((t.x, t.y), 0.5, 1.6, 1.5, 0.28)
    # lantern post on the water-end -X pile: post on the pile head, bracket over the deck, hanging lantern
    t = tops[(rows[0], -1)]
    beam('belki', (t.x, t.y, 2.1), (t.x, t.y, 5.6), 0.34, 0.34)
    beam('belki', (t.x, t.y, 5.3), (t.x + 1.5, t.y, 5.3), 0.18, 0.18)
    beam('belki', (t.x, t.y, 4.5), (t.x + 0.95, t.y, 5.25), 0.14, 0.14, up=(0, 1, 0))
    tube('metal', (t.x + 1.3, t.y, 5.2), (t.x + 1.3, t.y, 4.85), 0.03, 4)
    lantern(t.x + 1.3, t.y, 4.0, 1.0)
    # cargo near the land end
    barrel(2.3, 5.6, 1.5, 1.6, 0.62)
    barrel(2.6, 4.2, 1.5, 1.4, 0.55, m='deski_ciemne')
    crate(2.2, 6.9, 1.5, (1.3, 1.3, 1.1), 0.25)
    crate(2.2, 6.9, 2.6, (1.0, 1.0, 0.9), -0.2, m='deski_ciemne')
    coil(-2.4, -5.6, 1.5, 0.75, 3)
    bucket(-2.6, -3.9, 1.5)
    lathe('plotno_ciemne', (-2.4, 2.0, 1.5), [(0.55, 0), (0.7, 0.55)], 8, cap0=True, cap1=False)
    for i in range(3):
        sphere('ryba', (-2.4 + rng.uniform(-0.25, 0.25), 2.0 + rng.uniform(-0.25, 0.25), 2.0), 0.25, 0,
               (1.6, 0.45, 0.35), (0, 0, rng.uniform(0, 3)))
    # net drying over the -X kerb (land half)
    verts, faces = [], []
    for i in range(7):
        yy = 3.2 + i / 6 * 3.6
        sag = 0.25 * math.sin(math.pi * i / 6)
        x = -3.6
        verts += [(x + 0.35, yy, 1.76 - sag * 0.3), (x - 0.15, yy, 1.4 - sag), (x - 0.3, yy, 0.6 - sag * 1.6)]
    for i in range(6):
        for j in range(2):
            a = i * 3 + j
            faces.append([a, a + 3, a + 4, a + 1])
            faces.append([a + 1, a + 4, a + 3, a])
    put('siec', verts, faces)
    # oar leaning on the lantern post
    beam('drewno', (t.x + 0.35, t.y + 0.4, 1.5), (t.x + 0.25, t.y + 0.3, 4.3), 0.1, 0.1)
    beam('drewno', (t.x + 0.37, t.y + 0.4, 1.5), (t.x + 0.42, t.y + 0.6, 2.4), 0.32, 0.06, up=(1, 0, 0))


def step_v3(x0, x1, y0, y1, z0, z1, ch=0.15, weed=False, wet=False):
    """Step slab of 2-3 stones with a 0.15 chamfer on the front top edge (front = y0, the water side).
    Tread light, chamfer lighter, riser dark; optional 0.3 weed band at the foot of the riser."""
    n = max(1, int(round((x1 - x0) / 2.8)))
    w = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * w + 0.03, x0 + (i + 1) * w - 0.03
        dz = rng.uniform(-0.03, 0.02)
        zt = z1 + dz
        fy = y0 - rng.uniform(0, 0.05)
        mt = 'kamien_mokry' if wet else 'kamien_s_stopien'
        mc = 'kamien_mokry' if wet else 'kamien_s_jasny'
        mr = 'kamien_mokry' if wet else 'kamien_s_czolo'
        put(mt, [(a, fy + ch, zt), (b, fy + ch, zt), (b, y1, zt), (a, y1, zt)], [[0, 1, 2, 3]])
        put(mc, [(a, fy, zt - ch), (b, fy, zt - ch), (b, fy + ch, zt), (a, fy + ch, zt)], [[0, 1, 2, 3]])
        put(mr, [(a, fy, z0), (b, fy, z0), (b, fy, zt - ch), (a, fy, zt - ch)], [[0, 1, 2, 3]])
        for xx, flip in ((a, True), (b, False)):
            poly = [(xx, fy, z0), (xx, y1, z0), (xx, y1, zt), (xx, fy + ch, zt), (xx, fy, zt - ch)]
            put(mr, poly, [[0, 1, 2, 3, 4][::-1] if not flip else [0, 1, 2, 3, 4]])
        if weed:
            wz = max(z0, -0.05)
            put('glony', [(a - 0.01, fy - 0.02, wz), (b + 0.01, fy - 0.02, wz), (b + 0.01, fy - 0.02, wz + 0.3),
                          (a - 0.01, fy - 0.02, wz + 0.3)], [[0, 1, 2, 3]])


def m_schody_v3():
    """v1 stairs (perpendicular to the quay, top Z 4 at +Y, 6 steps rise 0.6 tread 1.5, landing Z 0.4, one wet
    step under water) in darker warm-grey stone, chamfered treads, weed band on the lowest steps."""
    W = 8.0
    Y_TOP = 7.0
    hw = W / 2
    step_v3(-hw, hw, Y_TOP - 1.5, Y_TOP, 3.2, 4.0)
    steps = []
    for i in range(1, 7):
        y1 = Y_TOP - 1.5 - 1.5 * (i - 1)
        y0 = y1 - 1.5
        z = 4.0 - 0.6 * i
        if i == 6:
            y0 = y1 - 3.5
        steps.append((y0, y1, z))
        step_v3(-hw, hw, y0, y1, z - 0.6 if i < 6 else -1.0, z, weed=i >= 4)
    yb = steps[-1][0]
    step_v3(-hw, hw, yb - 1.2, yb, -2.2, -0.35, wet=True)
    for i in range(4):
        sphere('glony', (rng.uniform(-3.5, 3.5), yb - 0.6, -0.32), 0.3, 0, (1.8, 0.8, 0.3), lumpy=0.3)
    # cheek walls with copings (darker body, lighter coping), wet band at the waterline
    for sx in (-1, 1):
        xa, xb = (hw, hw + 0.9) if sx > 0 else (-hw - 0.9, -hw)
        segs = [(Y_TOP - 1.5, Y_TOP, 4.0)] + steps + [(yb - 1.2, yb, -0.35)]
        for (y0, y1, z) in segs:
            ztop = z + 1.0 if z > 0 else 0.9
            bx('kamien_s', xa, xb, y0, y1, -2.2, ztop - 0.2, top=False)
            bx('kamien_mokry', xa - 0.04, xb + 0.04, y0 + 0.02, y1 - 0.02, -2.2, 0.35, top=False)
            bx('glony', xa - 0.06, xb + 0.06, y0 + 0.04, y1 - 0.04, 0.25, 0.5, top=False)
            bx('kamien_s_jasny', xa - 0.12, xb + 0.12, y0 - 0.02, y1 + 0.02, ztop - 0.25,
               ztop + rng.uniform(-0.03, 0.03))
        for (y0, y1, z) in segs[-3:]:
            sphere('mech', ((xa + xb) / 2, (y0 + y1) / 2 + rng.uniform(-0.3, 0.3), max(z + 1.0, 0.9) - 0.05), 0.35, 0,
                   (1.6, 1.2, 0.35), lumpy=0.2)
    # newel posts at the top, lantern on +X
    for sx in (-1, 1):
        x = sx * (hw + 0.45)
        bx('kamien_s', x - 0.6, x + 0.6, Y_TOP - 1.2, Y_TOP, 4.0, 5.6)
        bx('kamien_s_jasny', x - 0.72, x + 0.72, Y_TOP - 1.32, Y_TOP + 0.12, 5.6, 5.85)
        cyl('kamien_s_jasny', (x, Y_TOP - 0.6, 6.05), 0.4, 0.4, 8, r2=0.12)
    lantern(hw + 0.45, Y_TOP - 0.6, 6.25, 0.9)
    # iron handrail on -X
    pts = [((y0 + y1) / 2, z + 1.0) for (y0, y1, z) in [(Y_TOP - 1.5, Y_TOP, 4.0)] + steps[:-1]]
    for (yy, z) in pts[1:]:
        tube('metal', (-hw - 0.45, yy, z - 0.25), (-hw - 0.45, yy, z + 1.05), 0.06, 4)
    path_tube('metal', [(-hw - 0.45, yy, z + 1.05) for (yy, z) in pts[1:]], 0.07, 4)
    for sx in (-1, 1):
        ring_iron(hw + 0.91 if sx > 0 else -hw - 0.91, yb + 1.0, 0.6, face='x')
    bucket(2.8, steps[-1][0] + 1.0, 0.4)
    coil(-2.6, steps[-1][0] + 1.3, 0.4, 0.65, 2)


def m_lodz_v3():
    """v2 barge with a lighter hull (upper strakes one-two tones up) and a pale 0.2 rubbing strake."""
    m_lodz_v2(bands=('smola', 'deski', 'deski_jasne', 'deski_jasne'), strake=('listwa', 0.11))


def m_zuraw_v3():
    """Treadwheel crane house (v2 body) with the critique fixes: the jib sits ON TOP of an outside post on the water
    gable and rakes up 17 deg (nothing above the joint), 1.5 pulley wheel at the tip, crate hanging on the rope;
    gable with two V struts (no post through the tie beam); walls without mid rails (no post/rail crossings);
    treadwheel with 8 spokes per rim."""
    X0, X1, Y0, Y1 = -3.5, 3.5, -3.0, 3.0
    ZS = 4.0
    for (p0, p1, out) in (((X0, Y0), (X1, Y0), (0, -1)), ((X1, Y0), (X1, Y1), (1, 0)), ((X1, Y1), (X0, Y1), (0, 1)),
                          ((X0, Y1), (X0, Y0), (-1, 0))):
        for (za, zb) in ((0.0, 1.0), (1.0, 2.0), (2.0, 3.0), (3.0, ZS - 0.25)):
            stone_course('kamien' if za > 0 else 'kamien_ciemny', p0, p1, za, zb, out, 0.0, 1.0, 1.9, top=False,
                         face_only=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(4):
                zz = k * 0.95
                big = k % 2 == 0
                lx = 0.9 if big else 0.55
                ly = 0.55 if big else 0.9
                x, y = sx * 3.5, sy * 3.0
                bx('kamien_jasny', min(x, x - sx * lx) - 0.1 * (sx < 0), max(x, x - sx * lx) + 0.1 * (sx > 0),
                   min(y, y - sy * ly) - 0.1 * (sy < 0), max(y, y - sy * ly) + 0.1 * (sy > 0), zz + 0.03, zz + 0.92)
    bx('kamien_jasny', X0 - 0.15, X1 + 0.15, Y0 - 0.15, Y1 + 0.15, ZS - 0.28, ZS)
    # door on the -X side (quay), plank door with straps, stone lintel
    bx('drzwi', X0 - 0.06, X0 + 0.02, -0.9, 0.9, 0.0, 2.9)
    bx('kamien_jasny', X0 - 0.12, X0, -1.25, 1.25, 2.9, 3.4)
    for zz in (0.6, 2.2):
        bx('zelazo', X0 - 0.1, X0 - 0.04, -0.8, 0.6, zz, zz + 0.12)
    # upper floor: jetty 0.45 on -Y/+Y/-X, Z 4..9.4
    U0, U1, V0, V1 = X0 - 0.45, X1 + 0.1, Y0 - 0.45, Y1 + 0.45
    ZT = 9.4
    bx('belki', U0, U1, V0, V1, ZS, ZS + 0.4)
    for yy in (V0 + 0.3, V1 - 0.3):
        beam('belki', (X0 + 0.05, yy, ZS - 0.6), (U0 + 0.05, yy, ZS + 0.05), 0.24, 0.24, up=(0, 1, 0))
    JX = 1.6            # jib post line on the water gable (in front of the wall post at x 1.6)
    # -Y (water) wall: sill + top plate only, posts, single corner braces, lit window in the middle bay
    timber_wall(U0, U1, V0, ZS + 0.4, ZT, [U0 + 0.18, -1.6, JX, U1 - 0.18], [ZS + 0.55, ZT - 0.15],
                [((U0 + 0.18, ZS + 0.55), (-1.6, 7.3)), ((U1 - 0.18, ZS + 0.55), (JX, 7.3))], -1,
                windows=[(-0.1, 7.6, 0.95, 1.15, True)])
    # +Y wall
    timber_wall(U0, U1, V1, ZS + 0.4, ZT, [U0 + 0.18, -1.0, 1.0, U1 - 0.18], [ZS + 0.55, ZT - 0.15],
                [((U0 + 0.18, ZS + 0.55), (-1.0, 7.3)), ((U1 - 0.18, ZS + 0.55), (1.0, 7.3))], 1,
                windows=[(2.25, 8.0, 0.9, 1.1, False)])
    # -X wall: posts, sill + plate, corner braces, lit window between the middle posts
    put('tynk', [(U0, V1, ZS + 0.4), (U0, V0, ZS + 0.4), (U0, V0, ZT), (U0, V1, ZT)], [[0, 1, 2, 3]])
    for yy in (V0 + 0.18, -1.2, 1.2, V1 - 0.18):
        bx('belki', U0 - 0.14, U0 + 0.02, yy - 0.18, yy + 0.18, ZS + 0.4, ZT)
    for zz in (ZS + 0.55, ZT - 0.15):
        bx('belki', U0 - 0.14, U0 + 0.02, V0, V1, zz - 0.16, zz + 0.16)
    for (a, b) in (((V0 + 0.18, ZS + 0.55), (-1.2, 7.3)), ((V1 - 0.18, ZS + 0.55), (1.2, 7.3))):
        beam('belki', (U0 - 0.06, a[0], a[1]), (U0 - 0.06, b[0], b[1]), 0.26, 0.16, up=(1, 0, 0))
    bx('okna', U0 - 0.15, U0 - 0.13, -0.5, 0.5, 7.2, 8.4)
    for sy in (-1, 1):
        bx('okiennice', U0 - 0.2, U0 - 0.16, sy * 0.6 - (0.5 if sy < 0 else 0), sy * 0.6 + (0.5 if sy > 0 else 0),
           7.2, 8.4)
    LIGHTS.setdefault(GRP[0], []).append(Vector((U0 - 0.5, 0, 7.8)))
    # +X side: open framing showing the treadwheel
    for yy in (V0 + 0.18, V1 - 0.18):
        bx('belki', U1 - 0.36, U1, yy - 0.18, yy + 0.18, ZS + 0.4, ZT)
    bx('belki', U1 - 0.36, U1, V0, V1, ZT - 0.3, ZT)
    bx('belki', U1 - 0.36, U1, V0, V1, ZS + 0.4, ZS + 0.75)
    put('deski_ciemne', [(U1 - 2.6, V0 + 0.1, ZS + 0.42), (U1 - 2.6, V1 - 0.1, ZS + 0.42), (U0 + 0.2, V1 - 0.1, ZS + 0.42),
                         (U0 + 0.2, V0 + 0.1, ZS + 0.42)], [[0, 1, 2, 3]])
    # treadwheel (plane YZ, axis X): two rims with 8 spokes each (offset so none is vertical or horizontal)
    C = Vector((1.9, 0.0, 6.75))
    Rw, segs = 2.45, 16
    for xx in (C.x - 0.75, C.x + 0.75):
        pts = [(xx, C.y + Rw * math.cos(2 * math.pi * k / segs), C.z + Rw * math.sin(2 * math.pi * k / segs))
               for k in range(segs + 1)]
        path_tube('drewno', pts, 0.14, 4)
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            beam('belki', (xx, C.y, C.z), (xx, C.y + (Rw - 0.1) * math.cos(a), C.z + (Rw - 0.1) * math.sin(a)), 0.15,
                 0.15, up=(1, 0, 0))
    for k in range(segs):
        a = 2 * math.pi * (k + 0.5) / segs
        p = (C.y + (Rw - 0.05) * math.cos(a), C.z + (Rw - 0.05) * math.sin(a))
        beam('deski', (C.x - 0.82, p[0], p[1]), (C.x + 0.82, p[0], p[1]), 0.36, 0.08, up=(0, math.cos(a), math.sin(a)))
    cyl('belki', tuple(C), 0.28, 2.2, 8, rot=(0, math.pi / 2, 0))
    cyl('lina', (C.x - 1.35, C.y, C.z), 0.38, 0.5, 8, rot=(0, math.pi / 2, 0))
    # roof: steep gable, ridge along Y
    over_x, over_y = 0.9, 0.9
    hw = (U1 - U0) / 2 + over_x
    cx = (U0 + U1) / 2
    rise = 4.7
    for s in (-1, 1):
        L = math.hypot(hw, rise)
        ang = math.atan2(rise, hw)
        box('dachowka', (cx + s * hw / 2, (V0 + V1) / 2, ZT + rise / 2 + 0.1), (L, V1 - V0 + 2 * over_y, 0.24),
            (0, s * ang, 0))
        for k in range(1, 6):
            t = k / 6
            n_ = Vector((s * math.sin(ang), 0, math.cos(ang)))
            p = Vector((cx + s * hw * (1 - t), 0, ZT + 0.1 + rise * t)) + n_ * 0.14
            box('dachowka_listwy', (p.x, (V0 + V1) / 2, p.z), (0.5, V1 - V0 + 2 * over_y + 0.04, 0.1), (0, s * ang, 0))
    box('belki', (cx, (V0 + V1) / 2, ZT + rise + 0.22), (0.42, V1 - V0 + 2 * over_y + 0.15, 0.34))
    # gable triangles: plaster, barge boards, two struts in a V rising from the tie beam (no king post)
    for y, side in ((V0, -1), (V1, 1)):
        tri = [(U0, y, ZT), (U1, y, ZT), (cx, y, ZT + rise - 0.25)]
        put('tynk', tri, [[0, 1, 2]] if side < 0 else [[2, 1, 0]])
        for (a, b) in (((U0 - over_x * 0.3, ZT - 0.1), (cx, ZT + rise + 0.05)),
                       ((U1 + over_x * 0.3, ZT - 0.1), (cx, ZT + rise + 0.05))):
            beam('belki', (a[0], y + side * (over_y - 0.05), a[1]), (b[0], y + side * (over_y - 0.05), b[1]), 0.3, 0.14,
                 up=(0, 1, 0))
        for sx in (-1, 1):
            beam('belki', (cx + sx * 0.2, y + side * 0.07, ZT + 0.05), (cx + sx * 1.55, y + side * 0.07, ZT + 2.5), 0.26,
                 0.14, up=(0, 1, 0))
    # jib post: stone corbel on the ground floor wall, post up to the top plate, jib on its head raking 17 deg up
    PY = V0 - 0.32
    bx('kamien_jasny', JX - 0.45, JX + 0.45, PY - 0.35, Y0, ZS - 0.9, ZS + 0.4, bottom=True)
    PT = ZT + 0.1
    beam('drewno', (JX, PY, ZS + 0.4), (JX, PY, PT), 0.5, 0.5)
    ang = math.radians(17)
    d = Vector((0, -math.cos(ang), math.sin(ang)))
    nrm = Vector((0, math.sin(ang), math.cos(ang)))
    root = Vector((JX, PY + 0.25, PT)) + nrm * 0.25          # beam underside sits on the post head
    JL = 7.2
    tip = root + d * JL
    beam('drewno', root, tip, 0.5, 0.5, up=(1, 0, 0))
    bx('zelazo', JX - 0.3, JX + 0.3, PY - 0.3, PY + 0.3, PT - 0.45, PT - 0.3)    # iron strap at the joint
    # strut from the post to the jib (closes the triangle under the jib)
    beam('belki', (JX, PY, ZS + 2.3), tuple(root + d * 2.6 - nrm * 0.2), 0.34, 0.34, up=(1, 0, 0))
    # pulley at the tip: two cheek plates past the end, wheel D 1.5 between them
    wc = tip + d * 0.15 - nrm * 0.05
    for sx in (-1, 1):
        beam('belki', tuple(tip - d * 0.9 + Vector((sx * 0.25, 0, 0))), tuple(wc + d * 0.45 + Vector((sx * 0.25, 0, 0))),
             0.08, 1.1, up=(1, 0, 0))
    lathe('drewno', tuple(wc), [(0.75, -0.11), (0.75, 0.11)], 12, rot=(0, math.pi / 2, 0))
    lathe('lina', tuple(wc), [(0.78, -0.05), (0.78, 0.05)], 12, False, False, rot=(0, math.pi / 2, 0))
    cyl('zelazo', tuple(wc), 0.16, 0.62, 6, rot=(0, math.pi / 2, 0))
    # rope: over the wheel down to the hook, back along the jib into the wall to the treadwheel drum
    drop = Vector((JX, wc.y - 0.78, wc.z))
    hook = Vector((JX, drop.y, 2.0))
    tube('lina', tuple(drop), tuple(hook), 0.07, 4)
    path_tube('lina', [(JX, wc.y + 0.05, wc.z + 0.78), tuple(root + d * 3.0 + nrm * 0.33),
                       tuple(root + nrm * 0.33 + d * 0.4), (JX - 0.2, V0 + 0.2, 8.9), (C.x - 1.35, C.y - 0.2, C.z + 0.38)],
              0.06, 4)
    bx('drzwi', JX - 0.45, JX + 0.45, V0 - 0.2, V0 - 0.16, 8.55, 9.15)
    lathe('zelazo', tuple(hook - Vector((0, 0, 0.3))), [(0.2, -0.04), (0.26, 0), (0.2, 0.04), (0.14, 0)], 8,
          closed=True, rot=(0, math.pi / 2, 0))
    # hanging crate in a four-leg sling
    cb = 0.9
    crate(JX, hook.y, cb, (1.4, 1.4, 1.2), 0.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube('lina', (JX + sx * 0.6, hook.y + sy * 0.6, cb + 1.22), tuple(hook - Vector((0, 0, 0.55))), 0.045, 4)
    # lantern by the door and goods on the quay side
    beam('belki', (X0 - 0.05, 1.4, 3.2), (X0 - 0.85, 1.4, 3.2), 0.14, 0.14)
    tube('metal', (X0 - 0.75, 1.4, 3.15), (X0 - 0.75, 1.4, 2.85), 0.03, 4)
    lantern(X0 - 0.75, 1.4, 2.15, 0.8)
    crate(-4.6, -2.6, 0.0, (1.4, 1.4, 1.2), 0.15)
    crate(-4.5, -2.5, 1.2, (1.0, 1.0, 0.9), -0.3, m='deski_ciemne')
    sack(-2.4, -4.0, 0.0, 0.95)
    sack(-1.3, -4.2, 0.0, 0.9)
    barrel(-0.2, -4.3, 0.0, 1.6, 0.62)


# ================================================================================================ MODELS v4
def m_pomost_v4():
    """v4: v3 pier with three-tone planks of uneven length and a plain lantern post. Timber pier 8 x 16 (land end +Y, water end -Y), deck top Z 1.5. Eight thick piles (0.9) outside the deck
    edges, Z -2 .. 2.2 (0.7 above the deck), cap beams, stringers, diagonal braces between piles (never an X)."""
    W, L = 8.0, 16.0
    rows = [-7.4, -2.5, 2.5, 7.4]
    PX = 4.3
    tops = {}
    for yy in rows:
        for sx in (-1, 1):
            tops[(yy, sx)] = pile(sx * PX, yy, -2.0, 2.2, 0.45, wet_top=0.45, lean=0.05)
    # cap beams across each pile row (through the piles), stringers along Y
    for yy in rows:
        beam('belki', (-PX - 0.3, yy, 1.0), (PX + 0.3, yy + rng.uniform(-0.05, 0.05), 1.0), 0.42, 0.34)
    for xx in (-3.2, 0.0, 3.2):
        beam('belki', (xx, -8.0, 1.25), (xx, 8.0, 1.25), 0.36, 0.16)
    # diagonal braces in the plane of the piles, under the deck (single diagonals, different bays)
    for sx, (ia, ib), down in ((1, (0, 1), True), (1, (2, 3), False), (-1, (1, 2), True)):
        ya, yb = rows[ia] + 0.35, rows[ib] - 0.35
        za, zb = (0.85, -0.55) if down else (-0.55, 0.85)
        beam('drewno_stare', (sx * PX, ya, za), (sx * PX, yb, zb), 0.26, 0.2, up=(1, 0, 0))
    # deck planks across (X): three wood tones (never the same tone twice in a row), uneven ends, every third
    # plank pieced from two boards of different tones with a staggered butt joint, small tilts, one broken plank
    tones = ['deski', 'deski_ciemne', 'deski_jasne']
    y = -8.0
    k = 0
    last = None
    while y < 8.0 - 0.3:
        w = rng.uniform(0.74, 0.98)
        y1 = min(8.0, y + w)
        m = rng.choice([t for t in tones if t != last])
        last = m
        x0 = -W / 2 - rng.uniform(-0.2, 0.5)
        x1 = W / 2 + rng.uniform(-0.2, 0.5)
        if k == 9:
            x1 = 1.2
        pieces = [(x0, x1, m)]
        if k % 3 == 1 and k != 9:
            xj = rng.uniform(-1.8, 1.8)
            pieces = [(x0, xj - 0.04, m), (xj + 0.04, x1, rng.choice([t for t in tones if t != m]))]
        for (a, b_, mm) in pieces:
            dz = rng.uniform(-0.035, 0.045)
            with frame(xform((0, (y + y1) / 2, 1.42 + dz), (rng.uniform(-0.02, 0.02), rng.uniform(-0.014, 0.014),
                                                           rng.uniform(-0.015, 0.015)))):
                bx(mm, a, b_, -(y1 - y) / 2 + 0.04, (y1 - y) / 2 - 0.04, -0.08, 0.08)
        y = y1 + (0.06 if k not in (4, 12) else 0.16)
        k += 1
    # kerb beams along both edges (between the piles), gap at the ladder
    for sx in (-1, 1):
        beam('belki', (sx * 3.6, -6.6 if sx == 1 else -8.0, 1.62), (sx * 3.6, 8.0, 1.62), 0.3, 0.24)
    # ladder down to the water at the end (+X half)
    for xx in (2.2, 3.1):
        beam('drewno_stare', (xx, -8.25, 1.9), (xx, -8.35, -1.2), 0.16, 0.14)
    for zz in (1.1, 0.45, -0.2, -0.85):
        beam('drewno_stare', (2.15, -8.3, zz), (3.15, -8.3, zz), 0.12, 0.12)
    # rope wraps on two piles (mooring posts) on the +X side
    for key in ((rows[0], 1), (rows[2], 1), (rows[3], -1)):
        t = tops[key]
        wrap((t.x, t.y), 0.5, 1.6, 1.5, 0.28)
    # lantern post on the water-end -X pile: a plain straight post 4 high on the pile head, lantern ON its top
    # (no arm, nothing hanging)
    t = tops[(rows[0], -1)]
    PT = t.z - 0.1 + 4.0
    beam('belki', (t.x, t.y, t.z - 0.1), (t.x, t.y, PT), 0.36, 0.36)
    bx('belki', t.x - 0.3, t.x + 0.3, t.y - 0.3, t.y + 0.3, PT, PT + 0.1, bottom=True)
    lantern(t.x, t.y, PT + 0.1, 0.9)
    # cargo near the land end
    barrel(2.3, 5.6, 1.5, 1.6, 0.62)
    barrel(2.6, 4.2, 1.5, 1.4, 0.55, m='deski_ciemne')
    crate(2.2, 6.9, 1.5, (1.3, 1.3, 1.1), 0.25)
    crate(2.2, 6.9, 2.6, (1.0, 1.0, 0.9), -0.2, m='deski_ciemne')
    coil(-2.4, -5.6, 1.5, 0.75, 3)
    bucket(-2.6, -3.9, 1.5)
    lathe('plotno_ciemne', (-2.4, 2.0, 1.5), [(0.55, 0), (0.7, 0.55)], 8, cap0=True, cap1=False)
    for i in range(3):
        sphere('ryba', (-2.4 + rng.uniform(-0.25, 0.25), 2.0 + rng.uniform(-0.25, 0.25), 2.0), 0.25, 0,
               (1.6, 0.45, 0.35), (0, 0, rng.uniform(0, 3)))
    # net drying over the -X kerb (land half)
    verts, faces = [], []
    for i in range(7):
        yy = 3.2 + i / 6 * 3.6
        sag = 0.25 * math.sin(math.pi * i / 6)
        x = -3.6
        verts += [(x + 0.35, yy, 1.76 - sag * 0.3), (x - 0.15, yy, 1.4 - sag), (x - 0.3, yy, 0.6 - sag * 1.6)]
    for i in range(6):
        for j in range(2):
            a = i * 3 + j
            faces.append([a, a + 3, a + 4, a + 1])
            faces.append([a + 1, a + 4, a + 3, a])
    put('siec', verts, faces)
    # oar leaning on the lantern post
    beam('drewno', (t.x + 0.35, t.y + 0.4, 1.5), (t.x + 0.25, t.y + 0.3, 4.3), 0.1, 0.1)
    beam('drewno', (t.x + 0.37, t.y + 0.4, 1.5), (t.x + 0.42, t.y + 0.6, 2.4), 0.32, 0.06, up=(1, 0, 0))


def step_v4(x0, x1, y0, y1, z0, z1, ch=0.15, weed=False, wet=False, tone0=0):
    """v4 step: 2-3 stones of random width, each front pushed +-0.1..0.15 (alternating, so the joints read as a
    stagger), two stone tones alternating stone to stone; chamfer 0.15 on the front top edge; the tread runs 0.18 back
    under the next step so a pushed-back stone never opens a hole. Optional 0.3 green-brown weed at the riser foot."""
    n = rng.choice((2, 3))
    if n == 3:
        cuts = [x0 + (x1 - x0) * rng.uniform(0.28, 0.38), x0 + (x1 - x0) * rng.uniform(0.62, 0.72)]
    else:
        cuts = [x0 + (x1 - x0) * rng.uniform(0.38, 0.62)]
    edges = [x0] + cuts + [x1]
    sgn = rng.choice((-1, 1))
    for i in range(n):
        a, b = edges[i] + 0.03, edges[i + 1] - 0.03
        dz = rng.uniform(-0.04, 0.03)
        zt = z1 + dz
        fy = y0 + sgn * rng.uniform(0.1, 0.15)
        sgn = -sgn
        dark = (i + tone0) % 2 == 1
        mt = 'kamien_mokry' if wet else ('kamien_s_stopien2' if dark else 'kamien_s_stopien')
        mc = 'kamien_mokry' if wet else ('kamien_s_jasny2' if dark else 'kamien_s_jasny')
        mr = 'kamien_mokry' if wet else ('kamien_s_czolo2' if dark else 'kamien_s_czolo')
        yb = y1 + 0.18
        put(mt, [(a, fy + ch, zt), (b, fy + ch, zt), (b, yb, zt), (a, yb, zt)], [[0, 1, 2, 3]])
        put(mc, [(a, fy, zt - ch), (b, fy, zt - ch), (b, fy + ch, zt), (a, fy + ch, zt)], [[0, 1, 2, 3]])
        put(mr, [(a, fy, z0), (b, fy, z0), (b, fy, zt - ch), (a, fy, zt - ch)], [[0, 1, 2, 3]])
        for xx, flip in ((a, True), (b, False)):
            poly = [(xx, fy, z0), (xx, yb, z0), (xx, yb, zt), (xx, fy + ch, zt), (xx, fy, zt - ch)]
            put(mr, poly, [[0, 1, 2, 3, 4][::-1] if not flip else [0, 1, 2, 3, 4]])
        if weed:
            wz = max(z0, -0.05)
            put('glony_b', [(a - 0.01, fy - 0.02, wz), (b + 0.01, fy - 0.02, wz), (b + 0.01, fy - 0.02, wz + 0.3),
                            (a - 0.01, fy - 0.02, wz + 0.3)], [[0, 1, 2, 3]])
            # weed creeping onto the tread at the front edge, ragged
            put('glony_b', [(a + 0.05, fy + ch + 0.01, zt + 0.012), (b - 0.05, fy + ch + 0.01, zt + 0.012),
                            (b - 0.05 - rng.uniform(0, 0.3), fy + ch + rng.uniform(0.2, 0.45), zt + 0.012),
                            (a + 0.05 + rng.uniform(0, 0.3), fy + ch + rng.uniform(0.2, 0.45), zt + 0.012)],
                [[0, 1, 2, 3]])


def m_schody_v4():
    """v3 stairs with staggered two-tone stones on every step, green-brown weed on the two lowest steps and the
    thin iron handrail replaced by the stone cheek walls alone (parapet 1.1 above the treads with a light coping)."""
    W = 8.0
    Y_TOP = 7.0
    hw = W / 2
    step_v4(-hw, hw, Y_TOP - 1.5, Y_TOP, 3.2, 4.0)
    steps = []
    for i in range(1, 7):
        y1 = Y_TOP - 1.5 - 1.5 * (i - 1)
        y0 = y1 - 1.5
        z = 4.0 - 0.6 * i
        if i == 6:
            y0 = y1 - 3.5
        steps.append((y0, y1, z))
        step_v4(-hw, hw, y0, y1, z - 0.6 if i < 6 else -1.0, z, weed=i >= 5, tone0=i % 2)
    yb = steps[-1][0]
    step_v4(-hw, hw, yb - 1.2, yb, -2.2, -0.35, wet=True)
    for i in range(4):
        sphere('glony_b', (rng.uniform(-3.5, 3.5), yb - 0.6, -0.32), 0.3, 0, (1.8, 0.8, 0.3), lumpy=0.3)
    # cheek walls = stone parapets 1.1 above the treads, coping overhanging 0.12, wet band at the waterline
    for sx in (-1, 1):
        xa, xb = (hw, hw + 0.9) if sx > 0 else (-hw - 0.9, -hw)
        segs = [(Y_TOP - 1.5, Y_TOP, 4.0)] + steps + [(yb - 1.2, yb, -0.35)]
        for n_, (y0, y1, z) in enumerate(segs):
            ztop = z + 1.1 if z > 0 else 0.9
            bx('kamien_s', xa, xb, y0, y1, -2.2, ztop - 0.2, top=False)
            bx('kamien_mokry', xa - 0.04, xb + 0.04, y0 + 0.02, y1 - 0.02, -2.2, 0.35, top=False)
            bx('glony_b', xa - 0.06, xb + 0.06, y0 + 0.04, y1 - 0.04, 0.25, 0.5, top=False)
            bx('kamien_s_jasny' if n_ % 2 == 0 else 'kamien_s_jasny2', xa - 0.12, xb + 0.12, y0 - 0.02, y1 + 0.02,
               ztop - 0.25, ztop + rng.uniform(-0.03, 0.03))
        for (y0, y1, z) in segs[-3:]:
            sphere('mech', ((xa + xb) / 2, (y0 + y1) / 2 + rng.uniform(-0.3, 0.3), max(z + 1.1, 0.9) - 0.05), 0.35, 0,
                   (1.6, 1.2, 0.35), lumpy=0.2)
    # newel posts at the top, lantern standing on the +X one
    for sx in (-1, 1):
        x = sx * (hw + 0.45)
        bx('kamien_s', x - 0.6, x + 0.6, Y_TOP - 1.2, Y_TOP, 4.0, 5.6)
        bx('kamien_s_jasny', x - 0.72, x + 0.72, Y_TOP - 1.32, Y_TOP + 0.12, 5.6, 5.85)
        cyl('kamien_s_jasny', (x, Y_TOP - 0.6, 6.05), 0.4, 0.4, 8, r2=0.12)
    lantern(hw + 0.45, Y_TOP - 0.6, 6.25, 0.9)
    for sx in (-1, 1):
        ring_iron(hw + 0.91 if sx > 0 else -hw - 0.91, yb + 1.0, 0.6, face='x')
    bucket(2.8, steps[-1][0] + 1.0, 0.4)
    coil(-2.6, steps[-1][0] + 1.3, 0.4, 0.65, 2)


def m_lodz_v4():
    """v3 barge (hull 4 x 12) with a lantern standing at the bow and a shorter sweep and bow line."""
    m_lodz_v2(bands=('smola', 'deski', 'deski_jasne', 'deski_jasne'), strake=('listwa', 0.11), v4=True)


def m_zuraw_v4():
    """v4: v3 crane with a 0.8 jib 8.6 long (rope 3.75 past the quay edge when the pivot sits ZURAW_BACK behind it),
    two struts from the post, a visible iron-banded block with a hook, a 10-segment treadwheel (8 spokes) and the
    door lantern standing on a stone corbel. v3 notes: Treadwheel crane house (v2 body) with the critique fixes: the jib sits ON TOP of an outside post on the water
    gable and rakes up 17 deg (nothing above the joint), 1.5 pulley wheel at the tip, crate hanging on the rope;
    gable with two V struts (no post through the tie beam); walls without mid rails (no post/rail crossings);
    treadwheel with 8 spokes per rim."""
    X0, X1, Y0, Y1 = -3.5, 3.5, -3.0, 3.0
    ZS = 4.0
    for (p0, p1, out) in (((X0, Y0), (X1, Y0), (0, -1)), ((X1, Y0), (X1, Y1), (1, 0)), ((X1, Y1), (X0, Y1), (0, 1)),
                          ((X0, Y1), (X0, Y0), (-1, 0))):
        for (za, zb) in ((0.0, 1.0), (1.0, 2.0), (2.0, 3.0), (3.0, ZS - 0.25)):
            stone_course('kamien' if za > 0 else 'kamien_ciemny', p0, p1, za, zb, out, 0.0, 1.0, 1.9, top=False,
                         face_only=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(4):
                zz = k * 0.95
                big = k % 2 == 0
                lx = 0.9 if big else 0.55
                ly = 0.55 if big else 0.9
                x, y = sx * 3.5, sy * 3.0
                bx('kamien_jasny', min(x, x - sx * lx) - 0.1 * (sx < 0), max(x, x - sx * lx) + 0.1 * (sx > 0),
                   min(y, y - sy * ly) - 0.1 * (sy < 0), max(y, y - sy * ly) + 0.1 * (sy > 0), zz + 0.03, zz + 0.92)
    bx('kamien_jasny', X0 - 0.15, X1 + 0.15, Y0 - 0.15, Y1 + 0.15, ZS - 0.28, ZS)
    # door on the -X side (quay), plank door with straps, stone lintel
    bx('drzwi', X0 - 0.06, X0 + 0.02, -0.9, 0.9, 0.0, 2.9)
    bx('kamien_jasny', X0 - 0.12, X0, -1.25, 1.25, 2.9, 3.4)
    for zz in (0.6, 2.2):
        bx('zelazo', X0 - 0.1, X0 - 0.04, -0.8, 0.6, zz, zz + 0.12)
    # upper floor: jetty 0.45 on -Y/+Y/-X, Z 4..9.4
    U0, U1, V0, V1 = X0 - 0.45, X1 + 0.1, Y0 - 0.45, Y1 + 0.45
    ZT = 9.4
    bx('belki', U0, U1, V0, V1, ZS, ZS + 0.4)
    for yy in (V0 + 0.3, V1 - 0.3):
        beam('belki', (X0 + 0.05, yy, ZS - 0.6), (U0 + 0.05, yy, ZS + 0.05), 0.24, 0.24, up=(0, 1, 0))
    JX = 1.6            # jib post line on the water gable (in front of the wall post at x 1.6)
    # -Y (water) wall: sill + top plate only, posts, single corner braces, lit window in the middle bay
    timber_wall(U0, U1, V0, ZS + 0.4, ZT, [U0 + 0.18, -1.6, JX, U1 - 0.18], [ZS + 0.55, ZT - 0.15],
                [((U0 + 0.18, ZS + 0.55), (-1.6, 7.3)), ((U1 - 0.18, ZS + 0.55), (JX, 7.3))], -1,
                windows=[(-0.1, 7.6, 0.95, 1.15, True)])
    # +Y wall
    timber_wall(U0, U1, V1, ZS + 0.4, ZT, [U0 + 0.18, -1.0, 1.0, U1 - 0.18], [ZS + 0.55, ZT - 0.15],
                [((U0 + 0.18, ZS + 0.55), (-1.0, 7.3)), ((U1 - 0.18, ZS + 0.55), (1.0, 7.3))], 1,
                windows=[(2.25, 8.0, 0.9, 1.1, False)])
    # -X wall: posts, sill + plate, corner braces, lit window between the middle posts
    put('tynk', [(U0, V1, ZS + 0.4), (U0, V0, ZS + 0.4), (U0, V0, ZT), (U0, V1, ZT)], [[0, 1, 2, 3]])
    for yy in (V0 + 0.18, -1.2, 1.2, V1 - 0.18):
        bx('belki', U0 - 0.14, U0 + 0.02, yy - 0.18, yy + 0.18, ZS + 0.4, ZT)
    for zz in (ZS + 0.55, ZT - 0.15):
        bx('belki', U0 - 0.14, U0 + 0.02, V0, V1, zz - 0.16, zz + 0.16)
    for (a, b) in (((V0 + 0.18, ZS + 0.55), (-1.2, 7.3)), ((V1 - 0.18, ZS + 0.55), (1.2, 7.3))):
        beam('belki', (U0 - 0.06, a[0], a[1]), (U0 - 0.06, b[0], b[1]), 0.26, 0.16, up=(1, 0, 0))
    bx('okna', U0 - 0.15, U0 - 0.13, -0.5, 0.5, 7.2, 8.4)
    for sy in (-1, 1):
        bx('okiennice', U0 - 0.2, U0 - 0.16, sy * 0.6 - (0.5 if sy < 0 else 0), sy * 0.6 + (0.5 if sy > 0 else 0),
           7.2, 8.4)
    LIGHTS.setdefault(GRP[0], []).append(Vector((U0 - 0.5, 0, 7.8)))
    # +X side: open framing showing the treadwheel
    for yy in (V0 + 0.18, V1 - 0.18):
        bx('belki', U1 - 0.36, U1, yy - 0.18, yy + 0.18, ZS + 0.4, ZT)
    bx('belki', U1 - 0.36, U1, V0, V1, ZT - 0.3, ZT)
    bx('belki', U1 - 0.36, U1, V0, V1, ZS + 0.4, ZS + 0.75)
    put('deski_ciemne', [(U1 - 2.6, V0 + 0.1, ZS + 0.42), (U1 - 2.6, V1 - 0.1, ZS + 0.42), (U0 + 0.2, V1 - 0.1, ZS + 0.42),
                         (U0 + 0.2, V0 + 0.1, ZS + 0.42)], [[0, 1, 2, 3]])
    # treadwheel (plane YZ, axis X): two rims with 8 spokes each (offset so none is vertical or horizontal)
    C = Vector((1.9, 0.0, 6.75))
    Rw, segs = 2.45, 10
    for xx in (C.x - 0.75, C.x + 0.75):
        pts = [(xx, C.y + Rw * math.cos(2 * math.pi * k / segs), C.z + Rw * math.sin(2 * math.pi * k / segs))
               for k in range(segs + 1)]
        path_tube('drewno', pts, 0.14, 4)
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            beam('belki', (xx, C.y, C.z), (xx, C.y + (Rw - 0.1) * math.cos(a), C.z + (Rw - 0.1) * math.sin(a)), 0.15,
                 0.15, up=(1, 0, 0), ends=False)
    for k in range(segs):
        a = 2 * math.pi * (k + 0.5) / segs
        p = (C.y + (Rw - 0.05) * math.cos(a), C.z + (Rw - 0.05) * math.sin(a))
        beam('deski', (C.x - 0.82, p[0], p[1]), (C.x + 0.82, p[0], p[1]), 0.36, 0.08, up=(0, math.cos(a), math.sin(a)), ends=False)
    cyl('belki', tuple(C), 0.28, 2.2, 8, rot=(0, math.pi / 2, 0))
    cyl('lina', (C.x - 1.35, C.y, C.z), 0.38, 0.5, 8, rot=(0, math.pi / 2, 0))
    # roof: steep gable, ridge along Y
    over_x, over_y = 0.9, 0.9
    hw = (U1 - U0) / 2 + over_x
    cx = (U0 + U1) / 2
    rise = 4.7
    for s in (-1, 1):
        L = math.hypot(hw, rise)
        ang = math.atan2(rise, hw)
        box('dachowka', (cx + s * hw / 2, (V0 + V1) / 2, ZT + rise / 2 + 0.1), (L, V1 - V0 + 2 * over_y, 0.24),
            (0, s * ang, 0))
        for k in range(1, 6):
            t = k / 6
            n_ = Vector((s * math.sin(ang), 0, math.cos(ang)))
            p = Vector((cx + s * hw * (1 - t), 0, ZT + 0.1 + rise * t)) + n_ * 0.14
            box('dachowka_listwy', (p.x, (V0 + V1) / 2, p.z), (0.5, V1 - V0 + 2 * over_y + 0.04, 0.1), (0, s * ang, 0))
    box('belki', (cx, (V0 + V1) / 2, ZT + rise + 0.22), (0.42, V1 - V0 + 2 * over_y + 0.15, 0.34))
    # gable triangles: plaster, barge boards, two struts in a V rising from the tie beam (no king post)
    for y, side in ((V0, -1), (V1, 1)):
        tri = [(U0, y, ZT), (U1, y, ZT), (cx, y, ZT + rise - 0.25)]
        put('tynk', tri, [[0, 1, 2]] if side < 0 else [[2, 1, 0]])
        for (a, b) in (((U0 - over_x * 0.3, ZT - 0.1), (cx, ZT + rise + 0.05)),
                       ((U1 + over_x * 0.3, ZT - 0.1), (cx, ZT + rise + 0.05))):
            beam('belki', (a[0], y + side * (over_y - 0.05), a[1]), (b[0], y + side * (over_y - 0.05), b[1]), 0.3, 0.14,
                 up=(0, 1, 0))
        for sx in (-1, 1):
            beam('belki', (cx + sx * 0.2, y + side * 0.07, ZT + 0.05), (cx + sx * 1.55, y + side * 0.07, ZT + 2.5), 0.26,
                 0.14, up=(0, 1, 0))
    # jib post: stone corbel on the ground floor wall, post up to the top plate, jib on its head raking 17 deg up
    PY = V0 - 0.32
    bx('kamien_jasny', JX - 0.45, JX + 0.45, PY - 0.35, Y0, ZS - 0.9, ZS + 0.4, bottom=True)
    PT = ZT + 0.1
    beam('drewno', (JX, PY, ZS + 0.4), (JX, PY, PT), 0.5, 0.5)
    ang = math.radians(17)
    d = Vector((0, -math.cos(ang), math.sin(ang)))
    nrm = Vector((0, math.sin(ang), math.cos(ang)))
    root = Vector((JX, PY + 0.25, PT)) + nrm * 0.25          # beam underside sits on the post head
    JT = 0.8
    root = root + nrm * (JT / 2 - 0.25)
    JL = 8.6
    tip = root + d * JL
    beam('drewno', root, tip, JT, JT, up=(1, 0, 0))
    bx('zelazo', JX - 0.32, JX + 0.32, PY - 0.32, PY + 0.32, PT - 0.5, PT - 0.32)    # iron strap on the post head
    for t_ in (0.35, 3.0):                                                           # iron bands round the jib
        cb_ = root + d * t_
        box('zelazo', tuple(cb_), (JT + 0.08, 0.16, JT + 0.08), (-ang, 0, 0))
    # two struts from the post to the jib (a fan under the jib, never crossing)
    beam('belki', (JX, PY, ZS + 2.6), tuple(root + d * 2.4 - nrm * (JT / 2 - 0.05)), 0.4, 0.4, up=(1, 0, 0))
    beam('belki', (JX, PY, ZS + 0.7), tuple(root + d * 4.9 - nrm * (JT / 2 - 0.05)), 0.38, 0.38, up=(1, 0, 0))
    # pulley at the tip: two cheek plates past the end, wheel D 1.5 between them
    wc = tip + d * 0.15 - nrm * 0.05
    for sx in (-1, 1):
        beam('belki', tuple(tip - d * 0.9 + Vector((sx * 0.46, 0, 0))), tuple(wc + d * 0.45 + Vector((sx * 0.46, 0, 0))),
             0.1, 1.1, up=(1, 0, 0))
    lathe('drewno', tuple(wc), [(0.75, -0.16), (0.75, 0.16)], 12, rot=(0, math.pi / 2, 0))
    lathe('lina', tuple(wc), [(0.78, -0.05), (0.78, 0.05)], 12, False, False, rot=(0, math.pi / 2, 0))
    cyl('zelazo', tuple(wc), 0.16, 1.05, 6, rot=(0, math.pi / 2, 0))
    # rope: over the wheel down to an iron-banded block, hook under the block, back along the jib into the wall
    global ZURAW_ROPE_Y
    drop = Vector((JX, wc.y - 0.78, wc.z))
    ZURAW_ROPE_Y = drop.y
    cb = -1.4                                                     # crate bottom: just above the barge cargo
    BZ = cb + 2.55                                                # block bottom
    tube('lina', tuple(drop), (JX, drop.y, BZ + 0.85), 0.07, 4)
    bx('drewno', JX - 0.26, JX + 0.26, drop.y - 0.3, drop.y + 0.3, BZ, BZ + 0.85, bottom=True)
    for zz in (BZ + 0.12, BZ + 0.62):
        bx('zelazo', JX - 0.29, JX + 0.29, drop.y - 0.33, drop.y + 0.33, zz, zz + 0.1)
    cyl('zelazo', (JX, drop.y, BZ + 0.42), 0.09, 0.62, 6, rot=(0, math.pi / 2, 0))
    tube('zelazo', (JX, drop.y, BZ), (JX, drop.y, BZ - 0.3), 0.08, 5)
    # hook: shank, bend and point (an open J, thick enough to read)
    hc = Vector((JX, drop.y + 0.2, BZ - 0.62))
    hp = [(JX, drop.y, BZ - 0.3)] + [(JX, hc.y - 0.2 * math.cos(a), hc.z - 0.22 * math.sin(a))
                                       for a in (0.0, 0.8, 1.6, 2.4, 3.2)] + [(JX, hc.y + 0.24, hc.z + 0.12)]
    path_tube('zelazo', hp, 0.07, 4)
    hook = Vector((JX, drop.y + 0.1, hc.z - 0.2))
    path_tube('lina', [(JX, wc.y + 0.05, wc.z + 0.78), tuple(root + d * 3.0 + nrm * (JT / 2 + 0.08)),
                       tuple(root + nrm * (JT / 2 + 0.08) + d * 0.4), (JX - 0.2, V0 + 0.2, 8.9),
                       (C.x - 1.35, C.y - 0.2, C.z + 0.38)], 0.06, 4)
    bx('drzwi', JX - 0.45, JX + 0.45, V0 - 0.2, V0 - 0.16, 8.55, 9.15)
    # hanging crate in a four-leg sling
    crate(JX, drop.y, cb, (1.4, 1.4, 1.2), 0.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube('lina', (JX + sx * 0.6, drop.y + sy * 0.6, cb + 1.22), tuple(hook), 0.045, 4)
    # lantern by the door and goods on the quay side
    bx('kamien_jasny', X0 - 0.7, X0, 1.05, 1.75, 2.0, 2.25, bottom=True)          # corbel, lantern stands on it
    bx('kamien_jasny', X0 - 0.35, X0, 1.15, 1.65, 1.7, 2.0, bottom=True)
    lantern(X0 - 0.4, 1.4, 2.25, 0.8)
    crate(-4.6, -2.6, 0.0, (1.4, 1.4, 1.2), 0.15)
    crate(-4.5, -2.5, 1.2, (1.0, 1.0, 0.9), -0.3, m='deski_ciemne')
    sack(-2.4, -4.0, 0.0, 0.95)
    sack(-1.3, -4.2, 0.0, 0.9)
    barrel(-0.2, -4.3, 0.0, 1.6, 0.62)


# ================================================================================================ MODELS v5
def m_pomost_v5():
    """v5: v4 pier with the low kerb beams (read as a loose diagonal on the deck) replaced by a straight railing along
    the -X edge (posts 2.5 above the deck every ~2.5, handrail and mid rail parallel to the edge), a short gangway on a
    stone abutment at the land end (+Y, 2.6 long) and the lantern post on the outer water corner (+X, -Y)."""
    W, L = 8.0, 16.0
    rows = [-7.4, -2.5, 2.5, 7.4]
    PX = 4.3
    tops = {}
    for yy in rows:
        for sx in (-1, 1):
            tops[(yy, sx)] = pile(sx * PX, yy, -2.0, 2.2, 0.45, wet_top=0.45, lean=0.05)
    for yy in rows:
        beam('belki', (-PX - 0.3, yy, 1.0), (PX + 0.3, yy, 1.0), 0.42, 0.34)
    for xx in (-3.2, 0.0, 3.2):
        beam('belki', (xx, -8.0, 1.25), (xx, 8.0, 1.25), 0.36, 0.16)
    for sx, (ia, ib), down in ((1, (0, 1), True), (1, (2, 3), False), (-1, (1, 2), True)):
        ya, yb = rows[ia] + 0.35, rows[ib] - 0.35
        za, zb = (0.85, -0.55) if down else (-0.55, 0.85)
        beam('drewno_stare', (sx * PX, ya, za), (sx * PX, yb, zb), 0.26, 0.2, up=(1, 0, 0))
    # deck planks: three tones, uneven ends (only on the +X side; the -X ends stop flush under the railing)
    tones = ['deski', 'deski_ciemne', 'deski_jasne']
    y = -8.0
    k = 0
    last = None
    while y < 8.0 - 0.3:
        w = rng.uniform(0.74, 0.98)
        y1 = min(8.0, y + w)
        m = rng.choice([t for t in tones if t != last])
        last = m
        x0 = -W / 2 - rng.uniform(0.0, 0.12)
        x1 = W / 2 + rng.uniform(-0.2, 0.5)
        if k == 9:
            x1 = 1.2
        pieces = [(x0, x1, m)]
        if k % 3 == 1 and k != 9:
            xj = rng.uniform(-1.8, 1.8)
            pieces = [(x0, xj - 0.04, m), (xj + 0.04, x1, rng.choice([t for t in tones if t != m]))]
        for (a, b_, mm) in pieces:
            dz = rng.uniform(-0.03, 0.035)
            with frame(xform((0, (y + y1) / 2, 1.42 + dz), (rng.uniform(-0.015, 0.015), 0, 0))):
                bx(mm, a, b_, -(y1 - y) / 2 + 0.04, (y1 - y) / 2 - 0.04, -0.08, 0.08)
        y = y1 + (0.06 if k not in (4, 12) else 0.16)
        k += 1
    # railing along the -X edge: 7 posts 2.5 above the deck, handrail and mid rail parallel to the edge
    RX = -4.12
    posts = [-7.7, -5.2, -2.6, 0.0, 2.6, 5.2, 7.7]
    for yy in posts:
        bx('drewno_stare', RX - 0.15, RX + 0.15, yy - 0.15, yy + 0.15, 0.85, 4.0)
    bx('belki', RX - 0.2, RX + 0.2, -7.9, 7.9, 3.88, 4.12)
    bx('drewno_stare', RX - 0.08, RX + 0.08, -7.85, 7.85, 2.62, 2.84)
    # gangway at the land end: stone abutment (2.4 deep) and a short plank ramp from the deck onto it
    for (za, zb, mm) in ((-1.6, -0.4, 'kamien_ciemny'), (-0.4, 0.8, 'kamien'), (0.8, 1.9, 'kamien')):
        stone_course(mm, (-3.0, 8.5), (3.0, 8.5), za, zb, (0, -1), 0.0, 1.2, 2.0, face_only=True, top=False)
        for sx in (-1, 1):
            stone_course(mm, (sx * 3.0, 8.5), (sx * 3.0, 10.9), za, zb, (sx, 0), 0.0, 1.0, 1.4, face_only=True,
                         top=False)
    bx('kamien_jasny', -3.15, 3.15, 8.35, 10.9, 1.9, 2.15)
    for i in range(5):
        xa = -2.6 + i * 1.04
        with frame(xform((0, 0, 0), (0, 0, 0))):
            beam(['deski_jasne', 'deski', 'deski_ciemne'][i % 3], (xa + 0.47, 7.6, 1.5), (xa + 0.47, 9.6, 2.17), 0.96,
                 0.14, up=(0, 0, 1))
    bx('belki', -2.8, 2.8, 9.4, 9.75, 2.15, 2.35)
    for sx in (-1, 1):
        bx('drewno_stare', sx * 2.85 - 0.15, sx * 2.85 + 0.15, 9.8, 10.1, 2.15, 3.3)
    # ladder down to the water at the -X half of the water end
    for xx in (-3.1, -2.2):
        beam('drewno_stare', (xx, -8.25, 1.9), (xx, -8.35, -1.2), 0.16, 0.14)
    for zz in (1.1, 0.45, -0.2, -0.85):
        beam('drewno_stare', (-3.15, -8.3, zz), (-2.15, -8.3, zz), 0.12, 0.12)
    for key in ((rows[1], 1), (rows[2], 1)):
        t = tops[key]
        wrap((t.x, t.y), 0.5, 1.6, 1.5, 0.28)
    # lantern post on the outer water corner (+X, -Y)
    t = tops[(rows[0], 1)]
    PT = t.z - 0.1 + 4.0
    beam('belki', (t.x, t.y, t.z - 0.1), (t.x, t.y, PT), 0.36, 0.36)
    bx('belki', t.x - 0.3, t.x + 0.3, t.y - 0.3, t.y + 0.3, PT, PT + 0.1, bottom=True)
    lantern(t.x, t.y, PT + 0.1, 0.9)
    beam('drewno', (t.x - 0.35, t.y + 0.4, 1.5), (t.x - 0.25, t.y + 0.3, 4.3), 0.1, 0.1)
    beam('drewno', (t.x - 0.37, t.y + 0.4, 1.5), (t.x - 0.42, t.y + 0.6, 2.4), 0.32, 0.06, up=(1, 0, 0))
    # cargo near the land end
    barrel(2.3, 5.6, 1.5, 1.6, 0.62)
    barrel(2.6, 4.2, 1.5, 1.4, 0.55, m='deski_ciemne')
    crate(2.2, 6.9, 1.5, (1.3, 1.3, 1.1), 0.25)
    crate(2.2, 6.9, 2.6, (1.0, 1.0, 0.9), -0.2, m='deski_ciemne')
    coil(-2.4, -5.6, 1.5, 0.75, 3)
    bucket(-2.6, -3.9, 1.5)
    lathe('plotno_ciemne', (-2.4, 2.0, 1.5), [(0.55, 0), (0.7, 0.55)], 8, cap0=True, cap1=False)
    for i in range(3):
        sphere('ryba', (-2.4 + rng.uniform(-0.25, 0.25), 2.0 + rng.uniform(-0.25, 0.25), 2.0), 0.25, 0,
               (1.6, 0.45, 0.35), (0, 0, rng.uniform(0, 3)))
    # net drying over the handrail, hanging outboard (land half)
    verts, faces = [], []
    for i in range(7):
        yy = 2.9 + i / 6 * 3.6
        sag = 0.25 * math.sin(math.pi * i / 6)
        verts += [(RX + 0.3, yy, 3.6 - sag * 0.4), (RX - 0.1, yy, 4.16 - sag * 0.3), (RX - 0.35, yy, 2.4 - sag * 1.4)]
    for i in range(6):
        for j in range(2):
            a = i * 3 + j
            faces.append([a, a + 3, a + 4, a + 1])
            faces.append([a + 1, a + 4, a + 3, a])
    put('siec', verts, faces)


def moss_patch(x0, x1, yc, zt, out=-1):
    """Thin (0.05) moss patch tucked into the inner corner of a step: a ragged tongue on the tread at the foot of the
    next riser (riser face at y = yc, the tread towards out*Y) and a ragged lip climbing 0.2..0.4 up that riser."""
    n = 5
    xs = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    reach = [rng.uniform(0.25, 0.7) * (0.55 if i in (0, n - 1) else 1.0) for i in range(n)]
    T = 0.05
    top = [(x, yc + out * r, zt + T) for x, r in zip(xs, reach)]
    back = [(x, yc, zt + T) for x in xs]
    verts = back + top
    faces = [[i, i + 1, n + i + 1, n + i] if out < 0 else [n + i, n + i + 1, i + 1, i] for i in range(n - 1)]
    for i in range(n - 1):        # skirt along the ragged edge down to the tread
        a, b = top[i], top[i + 1]
        k = len(verts)
        verts += [a, b, (b[0], b[1], zt - 0.005), (a[0], a[1], zt - 0.005)]
        faces.append([k, k + 1, k + 2, k + 3] if out > 0 else [k + 3, k + 2, k + 1, k])
    put('mech_d', verts, faces)
    lip = [(x, yc + out * T, zt + rng.uniform(0.18, 0.4) * (0.5 if i in (0, n - 1) else 1.0)) for i, x in enumerate(xs)]
    base = [(x, yc + out * T, zt) for x in xs]
    verts = base + lip
    faces = [[i, i + 1, n + i + 1, n + i] if out < 0 else [n + i, n + i + 1, i + 1, i] for i in range(n - 1)]
    put('mech_d', verts, faces)


def step_v5(x0, x1, y0, y1, z0, z1, ch=0.15, wet=False, tone0=0):
    """v5 step: v4 staggered stones in two cool quay greys; only the middle (walked) stones get the light worn nose."""
    n = rng.choice((2, 3))
    if n == 3:
        cuts = [x0 + (x1 - x0) * rng.uniform(0.28, 0.38), x0 + (x1 - x0) * rng.uniform(0.62, 0.72)]
    else:
        cuts = [x0 + (x1 - x0) * rng.uniform(0.38, 0.62)]
    edges = [x0] + cuts + [x1]
    sgn = rng.choice((-1, 1))
    for i in range(n):
        a, b = edges[i] + 0.03, edges[i + 1] - 0.03
        zt = z1 + rng.uniform(-0.04, 0.03)
        fy = y0 + sgn * rng.uniform(0.1, 0.15)
        sgn = -sgn
        dark = (i + tone0) % 2 == 1
        worn = (a < 1.2 and b > -1.2)
        mt = 'kamien_mokry' if wet else ('kamien_q2' if dark else 'kamien_q')
        mc = 'kamien_mokry' if wet else ('kamien_q_nos' if worn else mt)
        mr = 'kamien_mokry' if wet else ('kamien_q_czolo2' if dark else 'kamien_q_czolo')
        yb = y1 + 0.18
        put(mt, [(a, fy + ch, zt), (b, fy + ch, zt), (b, yb, zt), (a, yb, zt)], [[0, 1, 2, 3]])
        put(mc, [(a, fy, zt - ch), (b, fy, zt - ch), (b, fy + ch, zt), (a, fy + ch, zt)], [[0, 1, 2, 3]])
        put(mr, [(a, fy, z0), (b, fy, z0), (b, fy, zt - ch), (a, fy, zt - ch)], [[0, 1, 2, 3]])
        for xx, flip in ((a, True), (b, False)):
            poly = [(xx, fy, z0), (xx, yb, z0), (xx, yb, zt), (xx, fy + ch, zt), (xx, fy, zt - ch)]
            put(mr, poly, [[0, 1, 2, 3, 4][::-1] if not flip else [0, 1, 2, 3, 4]])
    return z1


def m_schody_v5():
    """v4 stairs in cool quay grey (darker), worn light noses only where people walk, 4 thin moss patches tucked into
    the inner corners of steps (no loose blobs), cheek walls dressed in blocks ~2 long on the outer faces."""
    W = 8.0
    Y_TOP = 7.0
    hw = W / 2
    step_v5(-hw, hw, Y_TOP - 1.5, Y_TOP, 3.2, 4.0)
    steps = []
    for i in range(1, 7):
        y1 = Y_TOP - 1.5 - 1.5 * (i - 1)
        y0 = y1 - 1.5
        z = 4.0 - 0.6 * i
        if i == 6:
            y0 = y1 - 3.5
        steps.append((y0, y1, z))
        step_v5(-hw, hw, y0, y1, z - 0.6 if i < 6 else -1.0, z, tone0=i % 2)
    yb = steps[-1][0]
    step_v5(-hw, hw, yb - 1.2, yb, -2.2, -0.35, wet=True)
    # moss: 4 patches in the inner corners (tread of step i at the foot of the riser of step i-1), by the walls
    for (i, xa, xb) in ((3, -hw + 0.05, -hw + 1.9), (4, hw - 1.6, hw - 0.05), (5, -hw + 0.05, -hw + 2.4),
                        (6, 0.6, 2.4)):
        y0, y1, z = steps[i - 1]
        moss_patch(xa, xb, y1 - 0.02, z + 0.03)
    # cheek walls: core, wet band, weed band at the waterline, stepped coping in two tones
    segs = [(Y_TOP - 1.5, Y_TOP, 4.0)] + steps + [(yb - 1.2, yb, -0.35)]
    for sx in (-1, 1):
        xa, xb = (hw, hw + 0.9) if sx > 0 else (-hw - 0.9, -hw)
        xo = xb if sx > 0 else xa
        for n_, (y0, y1, z) in enumerate(segs):
            ztop = z + 1.1 if z > 0 else 0.9
            bx('kamien_q_czolo2', xa, xb, y0, y1, -2.2, ztop - 0.2, top=False)
            bx('kamien_mokry', xa - 0.06, xb + 0.06, y0 + 0.02, y1 - 0.02, -2.2, 0.35, top=False)
            bx('glony_b', xa - 0.08, xb + 0.08, y0 + 0.04, y1 - 0.04, 0.25, 0.5, top=False)
            bx('kamien_q_kap' if n_ % 2 == 0 else 'kamien_q_kap2', xa - 0.12, xb + 0.12, y0 - 0.02, y1 + 0.02,
               ztop - 0.25, ztop + rng.uniform(-0.03, 0.03))
        # outer face in dressed blocks ~2 long (courses 1.0 high, joints staggered by half a block, 0.07 dark joints
        # where the core shows), courses run as far as the stepped wall allows; blocks alternate two greys
        zc = 0.5
        ci = 0
        while zc < 4.6:
            zc1 = zc + 1.0
            ya = segs[-1][0]
            t = Y_TOP - (1.0 if ci % 2 else 0.0)
            bi = ci
            while t > ya + 0.05:
                t0 = max(ya, t - rng.uniform(1.8, 2.2))
                if t0 - ya < 0.7:
                    t0 = ya
                # block top: clipped under the coping of every wall step it spans
                htop = min((s_[2] + 1.1 if s_[2] > 0 else 0.9) - 0.27 for s_ in segs if s_[0] < t and s_[1] > t0)
                zb = min(zc1, htop) - 0.035 + rng.uniform(-0.02, 0.02)
                za = zc + 0.035
                if zb - za > 0.3:
                    m_ = 'kamien_q_bok2' if bi % 2 else 'kamien_q_bok3'
                    xf = xo + sx * rng.uniform(0.03, 0.07)
                    yy0, yy1 = t0 + 0.035, min(Y_TOP, t) - 0.035
                    q = [(xf, yy0, za), (xf, yy1, za), (xf, yy1, zb), (xf, yy0, zb)]
                    put(m_, q, [[0, 1, 2, 3]] if sx > 0 else [[3, 2, 1, 0]])
                t = t0
                bi += 1
            zc = zc1
            ci += 1
    # newel posts at the top, lantern standing on the +X one
    for sx in (-1, 1):
        x = sx * (hw + 0.45)
        bx('kamien_q_bok', x - 0.6, x + 0.6, Y_TOP - 1.2, Y_TOP, 4.0, 5.6)
        bx('kamien_q_kap', x - 0.72, x + 0.72, Y_TOP - 1.32, Y_TOP + 0.12, 5.6, 5.85)
        cyl('kamien_q_kap', (x, Y_TOP - 0.6, 6.05), 0.4, 0.4, 8, r2=0.12)
    lantern(hw + 0.45, Y_TOP - 0.6, 6.25, 0.9)
    for sx in (-1, 1):
        ring_iron(hw + 0.91 if sx > 0 else -hw - 0.91, yb + 1.0, 0.6, face='x')
    bucket(2.8, steps[-1][0] + 1.0, 0.4)
    coil(-2.6, steps[-1][0] + 1.3, 0.4, 0.65, 2)


def m_lodz_v5():
    m_lodz_v2(bands=('smola', 'deski', 'deski_jasne', 'deski_jasne'), strake=('listwa', 0.11), v4=True)


ZURAW5 = {}


def m_zuraw_v5():
    """v5: free-standing post-and-jib crane on the quay edge (pivot = post centre at ground level, quay edge 1.6 in
    front of it at local Y -1.6). Post 1.2 x 1.2 on a stone plinth, jib raking 40 deg out over the water (tip ~5.9
    past the edge), one strut, guy rope from the post head to the jib, pale timber (two tones lighter than the house
    fronts). Pale block, hook and crate always on the rope. Windlass behind the post, small plank shed (ridge 4.1, well
    below the jib root) with a lantern, three crates and two sacks at the foot."""
    # plinth + post
    bx('kamien', -1.1, 1.1, -1.1, 1.1, 0.0, 0.55)
    bx('kamien_jasny', -1.2, 1.2, -1.2, 1.2, 0.55, 0.75)
    bx('drewno_z', -0.6, 0.6, -0.6, 0.6, 0.75, 10.4)
    bx('drewno_z2', -0.74, 0.74, -0.74, 0.74, 10.4, 10.72, bottom=True)
    cyl('drewno_z2', (0, 0, 10.97), 0.62, 0.5, 4, r2=0.08, rot=(0, 0, math.pi / 4))
    for zz in (1.3, 5.1, 9.7):
        bx('zelazo', -0.66, 0.66, -0.66, 0.66, zz, zz + 0.18)
    # foot braces (knees) on the plinth, both sides (X), never crossing
    for sx in (-1, 1):
        beam('drewno_z2', (sx * 1.05, 0.0, 0.75), (sx * 0.55, 0.0, 2.3), 0.34, 0.34, up=(0, 1, 0))
    ang = math.radians(40)
    d = Vector((0, -math.cos(ang), math.sin(ang)))
    nrm = Vector((0, math.sin(ang), math.cos(ang)))
    JT = 0.72
    root = Vector((0, -0.15, 6.0))
    JL = 9.6
    tip = root + d * JL
    beam('drewno_z', root, tip, JT, JT, up=(1, 0, 0))
    for t_ in (0.95, 4.2, JL - 0.9):
        box('zelazo', tuple(root + d * t_), (JT + 0.08, 0.16, JT + 0.08), (-ang, 0, 0))
    # strut post -> jib (one, under the jib)
    beam('drewno_z2', (0, -0.55, 2.5), tuple(root + d * 2.9 - nrm * (JT / 2 - 0.05)), 0.46, 0.46, up=(1, 0, 0))
    # guy rope from the post head rising to the jib head (a sloped truss line, never level)
    tube('lina', (0, -0.55, 10.15), tuple(root + d * (JL - 0.6) + nrm * (JT / 2)), 0.09, 5)
    # pulley: cheek plates past the tip, wheel between them
    wc = tip + d * 0.3
    for sx in (-1, 1):
        beam('drewno_z2', tuple(tip - d * 1.0 + Vector((sx * 0.42, 0, 0))), tuple(wc + d * 0.5 + Vector((sx * 0.42, 0, 0))),
             0.1, 1.15, up=(1, 0, 0))
    lathe('drewno', tuple(wc), [(0.62, -0.15), (0.62, 0.15)], 12, rot=(0, math.pi / 2, 0))
    lathe('lina', tuple(wc), [(0.65, -0.05), (0.65, 0.05)], 12, False, False, rot=(0, math.pi / 2, 0))
    cyl('zelazo', tuple(wc), 0.14, 1.0, 6, rot=(0, math.pi / 2, 0))
    ropey = wc.y - 0.65
    ZURAW5['rope_y'] = ropey
    cb = -1.6
    BZ = cb + 2.55
    tube('lina', (0, ropey, wc.z), (0, ropey, BZ + 0.9), 0.08, 5)
    bx('blok_z', -0.3, 0.3, ropey - 0.34, ropey + 0.34, BZ, BZ + 0.9, bottom=True)
    for zz in (BZ + 0.12, BZ + 0.66):
        bx('zelazo', -0.33, 0.33, ropey - 0.37, ropey + 0.37, zz, zz + 0.1)
    cyl('zelazo', (0, ropey, BZ + 0.45), 0.1, 0.7, 6, rot=(0, math.pi / 2, 0))
    tube('zelazo', (0, ropey, BZ), (0, ropey, BZ - 0.3), 0.08, 5)
    hc = Vector((0, ropey + 0.2, BZ - 0.62))
    hp = [(0, ropey, BZ - 0.3)] + [(0, hc.y - 0.2 * math.cos(a), hc.z - 0.22 * math.sin(a))
                                    for a in (0.0, 0.8, 1.6, 2.4, 3.2)] + [(0, hc.y + 0.24, hc.z + 0.12)]
    path_tube('zelazo', hp, 0.07, 4)
    hook = Vector((0, ropey + 0.1, hc.z - 0.2))
    crate(0, ropey, cb, (1.4, 1.4, 1.2), 0.0, m='deski_z')
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube('lina', (sx * 0.6, ropey + sy * 0.6, cb + 1.22), tuple(hook), 0.05, 4)
    # hauling rope: wheel top, along the jib, down the -X side of the post to the windlass drum
    path_tube('lina', [(0, wc.y + 0.05, wc.z + 0.65), tuple(root + d * 4.0 + nrm * (JT / 2 + 0.08)),
                       tuple(root + d * 1.3 + nrm * (JT / 2 + 0.08)), (-0.72, -0.66, 5.8), (-0.72, -0.1, 2.4),
                       (-0.6, 1.55, 1.72)], 0.07, 4)
    # windlass behind the post: two cheek posts, drum with rope turns, iron cranks
    for sx in (-1, 1):
        bx('drewno_z2', sx * 1.0 - 0.16, sx * 1.0 + 0.16, 1.35, 1.75, 0.0, 1.95)
        beam('drewno_z2', (sx * 1.0, 0.95, 0.0), (sx * 1.0, 1.4, 1.2), 0.2, 0.2, up=(1, 0, 0))
    bx('drewno_z2', -1.2, 1.2, 1.35, 1.75, 0.0, 0.25)
    cyl('drewno_z', (0, 1.55, 1.35), 0.36, 1.7, 8, rot=(0, math.pi / 2, 0))
    for xx in (-0.55, -0.3):
        lathe('lina', (xx, 1.55, 1.35), [(0.4, -0.06), (0.4, 0.06)], 8, False, False, rot=(0, math.pi / 2, 0))
    for sx in (-1, 1):
        beam('zelazo', (sx * 1.25, 1.55, 1.35), (sx * 1.25, 1.55 + 0.45 * sx, 1.35 + 0.45), 0.08, 0.08)
        beam('zelazo', (sx * 1.25, 1.55 + 0.45 * sx, 1.8), (sx * 1.55, 1.55 + 0.45 * sx, 1.8), 0.07, 0.07)
    # small plank shed behind (ridge along X, Z 4.1), door towards the water, lantern on a corbel by the door
    S0, S1, T0, T1, H = -1.9, 1.9, 2.4, 5.0, 2.6
    for (p, q) in (((S0, T0), (S1, T0)), ((S1, T0), (S1, T1)), ((S1, T1), (S0, T1)), ((S0, T1), (S0, T0))):
        put('deski_ciemne', [(p[0], p[1], 0), (q[0], q[1], 0), (q[0], q[1], H), (p[0], p[1], H)], [[0, 1, 2, 3]])
    for (x, y) in ((S0, T0), (S1, T0), (S1, T1), (S0, T1)):
        bx('belki', x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.0, H)
    for x, side in ((S0, -1), (S1, 1)):
        tri = [(x, T0, H), (x, T1, H), (x, (T0 + T1) / 2, H + 1.5)]
        put('deski_ciemne', tri, [[0, 1, 2]] if side > 0 else [[2, 1, 0]])
    rise, half = 1.5, (T1 - T0) / 2 + 0.4
    Lr = math.hypot(half, rise)
    a_ = math.atan2(rise, half)
    for s in (-1, 1):
        box('dachowka', (0, (T0 + T1) / 2 + s * half / 2, H + rise / 2 + 0.08), (S1 - S0 + 0.8, Lr, 0.2), (-s * a_, 0, 0))
    box('belki', (0, (T0 + T1) / 2, H + rise + 0.12), (S1 - S0 + 0.95, 0.3, 0.26))
    bx('drzwi', 0.1, 1.2, T0 - 0.06, T0 - 0.02, 0.0, 2.1)
    bx('belki', 0.0, 1.3, T0 - 0.1, T0 - 0.02, 2.1, 2.3)
    bx('belki', -1.75, -1.15, T0 - 0.5, T0, 1.95, 2.08, bottom=True)
    lantern(-1.45, T0 - 0.25, 2.08, 0.75)
    # goods at the foot: three crates and two sacks
    crate(1.75, -0.8, 0.0, (1.3, 1.3, 1.1), 0.2)
    crate(1.8, -0.75, 1.1, (0.95, 0.95, 0.85), -0.25, m='deski_z')
    crate(-1.9, 0.75, 0.0, (1.2, 1.2, 1.0), -0.15, m='deski_ciemne')
    sack(-1.55, -0.95, 0.0, 0.9)
    sack(-2.35, -0.35, 0.0, 0.8)

# ================================================================================================ MODELS v6
# v6 (R11, critique of v5): no crossed / X battens anywhere (crates get horizontal battens only), crane in mid-tone
# timber with a 2 x 2 x 2 crate on a two-leg sling, squat mushroom bollards, lighter punt with two thwarts, pole, oar
# and a bow coil, stairs in three stone tones with a 0.1 chamfer and a dark wet band 0.5 above the water.
mat('drewno_z6', 'Wood', '#6E5238', 0.85)        # crane timber: between the house beams #3A2A1E and v5's pale wood
mat('drewno_z6b', 'Wood', '#604731', 0.86)       # crane braces / cheeks, one tone darker
mat('deski_z6', 'WoodPlanks', '#8A6B4B', 0.86)   # hanging crate (reads against the water)
mat('deski_l', 'WoodPlanks', '#76593F', 0.86)    # punt strakes, two tones lighter than v5
mat('deski_l2', 'WoodPlanks', '#86684A', 0.85)
mat('deski_l3', 'WoodPlanks', '#6A5039', 0.88)   # punt inner skin
mat('kamien_r1', 'Slate', '#757675', 0.88)       # stair stone: three tones +-8 % around #6C6D6C
mat('kamien_r2', 'Slate', '#6C6D6C', 0.9)
mat('kamien_r3', 'Slate', '#636463', 0.9)
mat('kamien_r1c', 'Slate', '#5A5C5B', 0.9)       # risers in the same three tones around #525453
mat('kamien_r2c', 'Slate', '#525453', 0.9)
mat('kamien_r3c', 'Slate', '#4B4D4C', 0.9)
mat('kamien_wet6', 'Slate', '#383A3A', 0.5)      # wet band, Z 0..0.5
mat('pachol', 'Wood', '#5A4838', 0.88)           # squat bollards (old oak)


def crate6(x, y, z, s=(1.4, 1.4, 1.2), yaw=0.0, m='deski', band='belki'):
    """v6 crate: body, top and bottom frame bands, one horizontal mid batten on every side, two lid battens running
    parallel to each other. No diagonal or crossed members at all."""
    w, d, h = s
    with frame(xform((x, y, z), (0, 0, yaw))):
        bx(m, -w / 2, w / 2, -d / 2, d / 2, 0, h)
        e = 0.04
        for zz in (0.09, h / 2, h - 0.09):
            bx(band, -w / 2 - e, w / 2 + e, -d / 2 - e, d / 2 + e, zz - 0.08, zz + 0.08, top=False)
        for xx in (-w / 4, w / 4):
            bx(band, xx - 0.09, xx + 0.09, -d / 2 + 0.02, d / 2 - 0.02, h, h + 0.05)


def m_pomost_v6():
    m_pomost_v5()      # crates resolve to crate6 through crate() in v6


def step_v6(x0, x1, y0, y1, z0, z1, ch=0.1, wet=False):
    """v6 step: 2-3 staggered stones, each in one of three tones (never the same tone side by side), 0.1 chamfer;
    worn light nose on the middle (walked) stones; wet steps (top <= 0.5) dark."""
    n = rng.choice((2, 3))
    if n == 3:
        cuts = [x0 + (x1 - x0) * rng.uniform(0.28, 0.38), x0 + (x1 - x0) * rng.uniform(0.62, 0.72)]
    else:
        cuts = [x0 + (x1 - x0) * rng.uniform(0.38, 0.62)]
    edges = [x0] + cuts + [x1]
    sgn = rng.choice((-1, 1))
    last = None
    for i in range(n):
        a, b = edges[i] + 0.03, edges[i + 1] - 0.03
        zt = z1 + rng.uniform(-0.04, 0.03)
        fy = y0 + sgn * rng.uniform(0.1, 0.15)
        sgn = -sgn
        tone = rng.choice([t for t in (1, 2, 3) if t != last])
        last = tone
        worn = (a < 1.2 and b > -1.2)
        mt = 'kamien_wet6' if wet else 'kamien_r%d' % tone
        mc = 'kamien_wet6' if wet else ('kamien_q_nos' if worn else mt)
        mr = 'kamien_wet6' if wet else 'kamien_r%dc' % tone
        yb = y1 + 0.18
        put(mt, [(a, fy + ch, zt), (b, fy + ch, zt), (b, yb, zt), (a, yb, zt)], [[0, 1, 2, 3]])
        put(mc, [(a, fy, zt - ch), (b, fy, zt - ch), (b, fy + ch, zt), (a, fy + ch, zt)], [[0, 1, 2, 3]])
        if not wet and z0 < 0.5:      # the riser's foot in the wet band
            put('kamien_wet6', [(a, fy - 0.01, z0), (b, fy - 0.01, z0), (b, fy - 0.01, 0.5), (a, fy - 0.01, 0.5)],
                [[0, 1, 2, 3]])
            put(mr, [(a, fy, 0.5), (b, fy, 0.5), (b, fy, zt - ch), (a, fy, zt - ch)], [[0, 1, 2, 3]])
        else:
            put(mr, [(a, fy, z0), (b, fy, z0), (b, fy, zt - ch), (a, fy, zt - ch)], [[0, 1, 2, 3]])
        for xx, flip in ((a, True), (b, False)):
            poly = [(xx, fy, z0), (xx, yb, z0), (xx, yb, zt), (xx, fy + ch, zt), (xx, fy, zt - ch)]
            put(mr, poly, [[0, 1, 2, 3, 4][::-1] if not flip else [0, 1, 2, 3, 4]])
    return z1


def m_schody_v6():
    """v5 stairs with three stone tones per stone, 0.1 chamfers and a dark wet band from Z 0 to 0.5 (landing,
    bottom step, riser feet, cheek walls)."""
    W = 8.0
    Y_TOP = 7.0
    hw = W / 2
    step_v6(-hw, hw, Y_TOP - 1.5, Y_TOP, 3.2, 4.0)
    steps = []
    for i in range(1, 7):
        y1 = Y_TOP - 1.5 - 1.5 * (i - 1)
        y0 = y1 - 1.5
        z = 4.0 - 0.6 * i
        if i == 6:
            y0 = y1 - 3.5
        steps.append((y0, y1, z))
        step_v6(-hw, hw, y0, y1, z - 0.6 if i < 6 else -1.0, z, wet=z <= 0.5)
    yb = steps[-1][0]
    step_v6(-hw, hw, yb - 1.2, yb, -2.2, -0.35, wet=True)
    for (i, xa, xb) in ((3, -hw + 0.05, -hw + 1.9), (4, hw - 1.6, hw - 0.05), (5, -hw + 0.05, -hw + 2.4)):
        y0, y1, z = steps[i - 1]
        moss_patch(xa, xb, y1 - 0.02, z + 0.03)
    segs = [(Y_TOP - 1.5, Y_TOP, 4.0)] + steps + [(yb - 1.2, yb, -0.35)]
    for sx in (-1, 1):
        xa, xb = (hw, hw + 0.9) if sx > 0 else (-hw - 0.9, -hw)
        xo = xb if sx > 0 else xa
        for n_, (y0, y1, z) in enumerate(segs):
            ztop = z + 1.1 if z > 0 else 0.9
            bx('kamien_q_czolo2', xa, xb, y0, y1, -2.2, ztop - 0.2, top=False)
            bx('kamien_wet6', xa - 0.06, xb + 0.06, y0 + 0.02, y1 - 0.02, -2.2, 0.5, top=False)
            bx('kamien_r1' if n_ % 3 == 0 else ('kamien_r2' if n_ % 3 == 1 else 'kamien_r3'), xa - 0.12, xb + 0.12,
               y0 - 0.02, y1 + 0.02, ztop - 0.25, ztop + rng.uniform(-0.03, 0.03))
        zc = 0.5
        ci = 0
        while zc < 4.6:
            zc1 = zc + 1.0
            ya = segs[-1][0]
            t = Y_TOP - (1.0 if ci % 2 else 0.0)
            bi = ci
            while t > ya + 0.05:
                t0 = max(ya, t - rng.uniform(1.8, 2.2))
                if t0 - ya < 0.7:
                    t0 = ya
                htop = min((s_[2] + 1.1 if s_[2] > 0 else 0.9) - 0.27 for s_ in segs if s_[0] < t and s_[1] > t0)
                zb = min(zc1, htop) - 0.035 + rng.uniform(-0.02, 0.02)
                za = zc + 0.035
                if zb - za > 0.3:
                    m_ = ('kamien_r1c', 'kamien_r2', 'kamien_r3c')[bi % 3]
                    xf = xo + sx * rng.uniform(0.03, 0.07)
                    yy0, yy1 = t0 + 0.035, min(Y_TOP, t) - 0.035
                    q = [(xf, yy0, za), (xf, yy1, za), (xf, yy1, zb), (xf, yy0, zb)]
                    put(m_, q, [[0, 1, 2, 3]] if sx > 0 else [[3, 2, 1, 0]])
                t = t0
                bi += 1
            zc = zc1
            ci += 1
    for sx in (-1, 1):
        x = sx * (hw + 0.45)
        bx('kamien_r3c', x - 0.6, x + 0.6, Y_TOP - 1.2, Y_TOP, 4.0, 5.6)
        bx('kamien_r1', x - 0.72, x + 0.72, Y_TOP - 1.32, Y_TOP + 0.12, 5.6, 5.85)
        cyl('kamien_r1', (x, Y_TOP - 0.6, 6.05), 0.4, 0.4, 8, r2=0.12)
    lantern(hw + 0.45, Y_TOP - 0.6, 6.25, 0.9)
    for sx in (-1, 1):
        ring_iron(hw + 0.91 if sx > 0 else -hw - 0.91, yb + 1.0, 0.9, face='x')
    bucket(2.8, steps[-1][0] + 1.0, 0.4)
    coil(-2.6, steps[-1][0] + 1.3, 0.4, 0.65, 2)


def m_lodz_v6():
    """v5 barge in timber two tones lighter, two clear thwarts, a punt pole along the +X side, an oar on the
    thwarts, a rope coil on a small bow deck, cargo (barrel, sack, crate with horizontal battens) between them."""
    st = []
    N = 11
    for i in range(N):
        t = i / (N - 1)
        y = -6.0 + 12.0 * t
        hw = 1.95 - 0.3 * max(0.0, (0.18 - t) / 0.18) ** 1.3 - 0.2 * max(0.0, (t - 0.85) / 0.15) ** 1.3
        zb = -0.45 + 0.75 * max(0.0, (0.22 - t) / 0.22) ** 1.6 + 0.45 * max(0.0, (t - 0.82) / 0.18) ** 1.6
        zg = 0.9 + 0.45 * max(0.0, (0.2 - t) / 0.2) ** 1.5 + 0.25 * max(0.0, (t - 0.85) / 0.15) ** 1.5
        st.append((y, hw, zb, zg, 0.82))
    hull(st, ['smola', 'deski_l', 'deski_l2', 'deski_l2'], inner_m='deski_l3', cap_bow=True, cap_stern=True)
    for sx in (-1, 1):
        path_tube('listwa', [(sx * (s[1] + 0.05), s[0], s[3] - 0.18) for s in st], 0.11, 4)
    for x in (-0.7, 0.0, 0.7):
        beam('deski_szare', (x, -4.6, -0.27), (x, 4.8, -0.27), 0.6, 0.06)
    # two thwarts (benches) right across, on small knees
    for yy in (-3.9, -0.1):
        bx('deski_l2', -1.8, 1.8, yy - 0.32, yy + 0.32, 0.5, 0.64)
        for sx in (-1, 1):
            bx('deski_l3', sx * 1.2 - 0.1, sx * 1.2 + 0.1, yy - 0.12, yy + 0.12, -0.3, 0.5, top=False)
    # canopy over the stern half
    hoops = [0.8, 2.2, 3.6, 5.0]
    R = 1.75
    segs = 8
    for yy in hoops:
        k = min(range(N), key=lambda j: abs(st[j][0] - yy))
        z0 = st[k][3]
        path_tube('belki', [(R * math.cos(math.pi * a / segs), yy, z0 + 0.05 + 1.6 * math.sin(math.pi * a / segs))
                            for a in range(segs + 1)], 0.08, 4)
    verts, faces = [], []
    for i, yy in enumerate(hoops):
        k = min(range(N), key=lambda j: abs(st[j][0] - yy))
        z0 = st[k][3]
        sag = 0.0 if i in (0, len(hoops) - 1) else 0.08
        for a in range(segs + 1):
            ang = math.pi * a / segs
            verts.append(((R + 0.05) * math.cos(ang), yy, z0 + 0.12 + (1.65 - sag) * math.sin(ang)))
    for i in range(len(hoops) - 1):
        for a in range(segs):
            p = i * (segs + 1) + a
            q = p + segs + 1
            faces.append([p, q, q + 1, p + 1])
            faces.append([p + 1, q + 1, q, p])
    put('plotno', verts, faces)
    # bow lantern on a short post (-X side, the pole runs along +X)
    beam('belki', (-1.0, -4.75, -0.1), (-1.0, -4.75, 1.75), 0.18, 0.18)
    bx('belki', -1.18, -0.82, -4.93, -4.57, 1.75, 1.83, bottom=True)
    lantern(-1.0, -4.75, 1.83, 0.7)
    # cargo between the thwarts
    barrel(-0.85, -2.0, -0.24, 1.3, 0.55)
    crate6(0.75, -2.05, -0.24, (1.1, 1.1, 0.95), 0.15, m='deski_ciemne')
    sack(0.0, -1.15, -0.24, 0.8)
    # punt pole lying along the +X side on both thwarts, oar on the thwarts at -X with its blade over the bow thwart
    tube('drewno_stare', (1.45, -5.4, 0.78), (1.35, 5.3, 0.95), 0.07, 5)
    tube('drewno', (-1.35, 0.6, 0.75), (-1.15, -4.3, 0.72), 0.06, 5)
    beam('drewno', (-1.15, -4.3, 0.72), (-1.07, -5.5, 0.7), 0.34, 0.05, up=(0, 0, 1))
    # small bow deck with a cleat and a coil of rope on it, rope over the bow
    bx('deski_l', -1.3, 1.3, -5.9, -4.5, 0.78, 0.86, bottom=True)
    bx('belki', -0.3, 0.3, -5.85, -5.5, 1.2, 1.45)
    coil(0.15, -5.05, 0.86, 0.55, 3, rr=0.09)
    path_tube('lina', [(0, -5.7, 1.45), (0.1, -6.0, 1.3), (0.2, -6.15, 0.8)], 0.08, 4)
    # steering sweep over the stern
    beam('belki', (0.0, 5.7, 1.0), (0.0, 5.7, 1.3), 0.2, 0.2)
    beam('drewno', (0.25, 3.2, 2.3), (0.0, 6.6, 0.85), 0.14, 0.14)
    beam('drewno', (0.0, 6.1, 1.05), (0.0, 6.9, 0.7), 0.08, 0.42, up=(1, 0, 0))


ZURAW6 = {}


def m_zuraw_v6():
    """v5 free-standing crane in mid-tone timber (#6E5238), two iron hoops on the post, and a 2 x 2 x 2 crate on a
    two-leg sling hanging ~3.5 below the jib head, ~7.3 out from the post. Crate stack (4) and a barrel at the foot."""
    W, W2 = 'drewno_z6', 'drewno_z6b'
    bx('kamien', -1.1, 1.1, -1.1, 1.1, 0.0, 0.55)
    bx('kamien_jasny', -1.2, 1.2, -1.2, 1.2, 0.55, 0.75)
    bx(W, -0.6, 0.6, -0.6, 0.6, 0.75, 10.4)
    bx(W2, -0.74, 0.74, -0.74, 0.74, 10.4, 10.72, bottom=True)
    cyl(W2, (0, 0, 10.97), 0.62, 0.5, 4, r2=0.08, rot=(0, 0, math.pi / 4))
    for zz in (2.9, 8.7):
        bx('zelazo', -0.67, 0.67, -0.67, 0.67, zz, zz + 0.22)
    for sx in (-1, 1):
        beam(W2, (sx * 1.05, 0.0, 0.75), (sx * 0.55, 0.0, 2.3), 0.34, 0.34, up=(0, 1, 0))
    ang = math.radians(40)
    d = Vector((0, -math.cos(ang), math.sin(ang)))
    nrm = Vector((0, math.sin(ang), math.cos(ang)))
    JT = 0.72
    root = Vector((0, -0.15, 6.0))
    JL = 9.6
    tip = root + d * JL
    beam(W, root, tip, JT, JT, up=(1, 0, 0))
    for t_ in (0.95, JL - 0.9):
        box('zelazo', tuple(root + d * t_), (JT + 0.08, 0.16, JT + 0.08), (-ang, 0, 0))
    beam(W2, (0, -0.55, 2.5), tuple(root + d * 2.9 - nrm * (JT / 2 - 0.05)), 0.46, 0.46, up=(1, 0, 0))
    tube('lina', (0, -0.55, 10.15), tuple(root + d * (JL - 0.6) + nrm * (JT / 2)), 0.09, 5)
    wc = tip + d * 0.3
    for sx in (-1, 1):
        beam(W2, tuple(tip - d * 1.0 + Vector((sx * 0.42, 0, 0))), tuple(wc + d * 0.5 + Vector((sx * 0.42, 0, 0))),
             0.1, 1.15, up=(1, 0, 0))
    lathe('drewno', tuple(wc), [(0.62, -0.15), (0.62, 0.15)], 12, rot=(0, math.pi / 2, 0))
    lathe('lina', tuple(wc), [(0.65, -0.05), (0.65, 0.05)], 12, False, False, rot=(0, math.pi / 2, 0))
    cyl('zelazo', tuple(wc), 0.14, 1.0, 6, rot=(0, math.pi / 2, 0))
    ropey = wc.y - 0.65
    ZURAW6['rope_y'] = ropey
    CT = tip.z - 3.5                 # crate top
    CS = 2.0
    hook_z = CT + 1.15
    BZ = hook_z + 0.75               # block bottom
    tube('lina', (0, ropey, wc.z), (0, ropey, BZ + 0.9), 0.08, 5)
    bx('blok_z', -0.3, 0.3, ropey - 0.34, ropey + 0.34, BZ, BZ + 0.9, bottom=True)
    for zz in (BZ + 0.12, BZ + 0.66):
        bx('zelazo', -0.33, 0.33, ropey - 0.37, ropey + 0.37, zz, zz + 0.1)
    cyl('zelazo', (0, ropey, BZ + 0.45), 0.1, 0.7, 6, rot=(0, math.pi / 2, 0))
    tube('zelazo', (0, ropey, BZ), (0, ropey, BZ - 0.3), 0.08, 5)
    hc = Vector((0, ropey + 0.2, BZ - 0.55))
    hp = [(0, ropey, BZ - 0.3)] + [(0, hc.y - 0.2 * math.cos(a), hc.z - 0.2 * math.sin(a))
                                    for a in (0.0, 0.8, 1.6, 2.4, 3.2)] + [(0, hc.y + 0.24, hc.z + 0.12)]
    path_tube('zelazo', hp, 0.07, 4)
    hook = Vector((0, ropey + 0.05, hook_z))
    crate6(0, ropey, CT - CS, (CS, CS, CS), 0.0, m='deski_z6')
    # two-leg sling: one rope from the hook to each side (X) of the lid, then down the side under the crate
    for sx in (-1, 1):
        path_tube('lina', [tuple(hook), (sx * 0.95, ropey, CT + 0.08), (sx * 1.06, ropey, CT - 0.3),
                           (sx * 1.06, ropey, CT - CS - 0.04)], 0.06, 4)
    bx('lina', -1.06, 1.06, ropey - 0.06, ropey + 0.06, CT - CS - 0.1, CT - CS - 0.0, bottom=True)
    path_tube('lina', [(0, wc.y + 0.05, wc.z + 0.65), tuple(root + d * 4.0 + nrm * (JT / 2 + 0.08)),
                       tuple(root + d * 1.3 + nrm * (JT / 2 + 0.08)), (-0.72, -0.66, 5.8), (-0.72, -0.1, 2.4),
                       (-0.6, 1.55, 1.72)], 0.07, 4)
    for sx in (-1, 1):
        bx(W2, sx * 1.0 - 0.16, sx * 1.0 + 0.16, 1.35, 1.75, 0.0, 1.95)
        beam(W2, (sx * 1.0, 0.95, 0.0), (sx * 1.0, 1.4, 1.2), 0.2, 0.2, up=(1, 0, 0))
    bx(W2, -1.2, 1.2, 1.35, 1.75, 0.0, 0.25)
    cyl(W, (0, 1.55, 1.35), 0.36, 1.7, 8, rot=(0, math.pi / 2, 0))
    for xx in (-0.55, -0.3):
        lathe('lina', (xx, 1.55, 1.35), [(0.4, -0.06), (0.4, 0.06)], 8, False, False, rot=(0, math.pi / 2, 0))
    for sx in (-1, 1):
        beam('zelazo', (sx * 1.25, 1.55, 1.35), (sx * 1.25, 1.55 + 0.45 * sx, 1.35 + 0.45), 0.08, 0.08)
        beam('zelazo', (sx * 1.25, 1.55 + 0.45 * sx, 1.8), (sx * 1.55, 1.55 + 0.45 * sx, 1.8), 0.07, 0.07)
    S0, S1, T0, T1, H = -1.9, 1.9, 2.4, 5.0, 2.6
    for (p, q) in (((S0, T0), (S1, T0)), ((S1, T0), (S1, T1)), ((S1, T1), (S0, T1)), ((S0, T1), (S0, T0))):
        put('deski_ciemne', [(p[0], p[1], 0), (q[0], q[1], 0), (q[0], q[1], H), (p[0], p[1], H)], [[0, 1, 2, 3]])
    for (x, y) in ((S0, T0), (S1, T0), (S1, T1), (S0, T1)):
        bx('belki', x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.0, H)
    for x, side in ((S0, -1), (S1, 1)):
        tri = [(x, T0, H), (x, T1, H), (x, (T0 + T1) / 2, H + 1.5)]
        put('deski_ciemne', tri, [[0, 1, 2]] if side > 0 else [[2, 1, 0]])
    rise, half = 1.5, (T1 - T0) / 2 + 0.4
    Lr = math.hypot(half, rise)
    a_ = math.atan2(rise, half)
    for s in (-1, 1):
        box('dachowka', (0, (T0 + T1) / 2 + s * half / 2, H + rise / 2 + 0.08), (S1 - S0 + 0.8, Lr, 0.2), (-s * a_, 0, 0))
    box('belki', (0, (T0 + T1) / 2, H + rise + 0.12), (S1 - S0 + 0.95, 0.3, 0.26))
    bx('drzwi', 0.1, 1.2, T0 - 0.06, T0 - 0.02, 0.0, 2.1)
    bx('belki', 0.0, 1.3, T0 - 0.1, T0 - 0.02, 2.1, 2.3)
    bx('belki', -1.75, -1.15, T0 - 0.5, T0, 1.95, 2.08, bottom=True)
    lantern(-1.45, T0 - 0.25, 2.08, 0.75)
    # goods at the foot: stack of four crates (2 + 1 on the +X side, 1 on -X) and a barrel
    crate6(2.05, -0.85, 0.0, (1.4, 1.4, 1.2), 0.08)
    crate6(2.0, 0.65, 0.0, (1.3, 1.3, 1.1), -0.06, m='deski_ciemne')
    crate6(2.05, -0.15, 1.2, (1.15, 1.15, 1.0), 0.18, m='deski_z6')
    crate6(-2.0, -0.7, 0.0, (1.2, 1.2, 1.05), -0.12, m='deski_ciemne')
    barrel(-2.15, 0.75, 0.0, 1.5, 0.6)


def pachol(x, y, h=1.5, r=0.6):
    """Squat timber bollard 1.2 across, 1.5 tall: a neck under a mushroom collar, domed top; no roof, no holes."""
    lathe('pachol', (x, y, 0), [(r * 1.04, -0.2), (r, 0.1), (r * 0.97, h * 0.62), (r * 0.86, h * 0.72),
                                (r * 0.86, h * 0.8), (r * 1.3, h * 0.86), (r * 1.3, h * 0.93), (r * 1.05, h),
                                (0.0, h + 0.06)], 10, cap0=False)
    lathe('mokre', (x, y, 0), [(r * 1.07, -0.2), (r * 1.04, 0.16)], 10, False, False)
    lathe('zelazo', (x, y, 0), [(r * 1.0, h * 0.3), (r * 1.0, h * 0.4)], 10, False, False)
    bx('kamien', x - 0.95, x + 0.95, y - 0.95, y + 0.95, -0.1, 0.08)


def m_slupki_v6():
    """Three squat mushroom bollards in a row (X), rope turns on each neck, rope swags (sag 0.5) between them, a coil
    on the ground and a lead over the edge towards the water (-Y)."""
    xs = [-3.6, 0.0, 3.6]
    H = 1.5
    for x in xs:
        pachol(x, 0.0, H)
    zn = H * 0.76
    for i in range(2):
        rope((xs[i] + 0.55, 0, zn), (xs[i + 1] - 0.55, 0, zn), 0.5, 0.09, 8)
    for x in xs:
        wrap((x, 0.0), 0.56, zn - 0.17, 2, 0.24)
    path_tube('lina', [(3.6, -0.58, zn - 0.1), (3.7, -1.3, 0.45), (3.75, -2.1, 0.0), (3.8, -2.6, -0.9)], 0.1, 4)
    coil(-1.8, 1.5, 0.0, 0.8, 3)
    beam('belki', (-5.2, -1.15, 0.18), (5.2, -1.15, 0.18), 0.4, 0.36, up=(0, 0, 1))
    bucket(1.8, 1.3, 0.0, 0.4, 0.65)


# ================================================================================================ MODELS v7
# v7 (R11, critique of v6): the glowing cross on the pier abutment was light from the render's street lantern leaking
# through the 0.06 joints of a hollow, face-only stone abutment (vertical joint + course joint = a lit cross). v7 fills
# the abutment with a solid core. Crane: V sling of two legs to two crate corners, 0.6 hook, jib sheave 1.5x. Stairs:
# one continuous sloped cheek per side (0.8), lighter landing at the water. Pier: pale weathered deck, dark piles and
# head beam, cargo in one group at the land end.
mat('deski_p', 'WoodPlanks', '#867D70', 0.9)     # weathered grey deck (2-3 tones above v6's #5C4433)
mat('deski_pj', 'WoodPlanks', '#948B7D', 0.9)    # every 3rd-4th plank one tone lighter ...
mat('deski_pc', 'WoodPlanks', '#776E62', 0.9)    # ... or one tone darker
mat('pal', 'Wood', '#33261C', 0.85)             # dark piles, head beam, joists
mat('kamien_p1', 'Slate', '#8A8B88', 0.86)       # landing at the water: two tones above the treads
mat('kamien_p2', 'Slate', '#82837F', 0.87)
mat('kamien_p3', 'Slate', '#7A7B78', 0.88)
mat('kamien_pol', 'Slate', '#4F5150', 0.9)       # continuous stair cheek
mat('kamien_polk', 'Slate', '#6F706E', 0.88)     # cheek coping


def m_pomost_v7():
    """v5 pier layout: pale weathered deck in one grey tone with every 3rd-4th plank a tone lighter / darker, dark
    piles, cross beams, joists and a dark head beam on the water end, a solid stone abutment (no light through its
    joints), the cargo in one group at the land end (+X)."""
    W, L = 8.0, 16.0
    rows = [-7.4, -2.5, 2.5, 7.4]
    PX = 4.3
    tops = {}
    for yy in rows:
        for sx in (-1, 1):
            tops[(yy, sx)] = pile(sx * PX, yy, -2.0, 2.2, 0.45, wet_top=0.45, lean=0.05, m_top='pal')
    for yy in rows:
        beam('pal', (-PX - 0.3, yy, 1.0), (PX + 0.3, yy, 1.0), 0.42, 0.34)
    for xx in (-3.2, 0.0, 3.2):
        beam('pal', (xx, -8.0, 1.25), (xx, 8.0, 1.25), 0.36, 0.16)
    for sx, (ia, ib), down in ((1, (0, 1), True), (1, (2, 3), False), (-1, (1, 2), True)):
        ya, yb = rows[ia] + 0.35, rows[ib] - 0.35
        za, zb = (0.85, -0.55) if down else (-0.55, 0.85)
        beam('pal', (sx * PX, ya, za), (sx * PX, yb, zb), 0.26, 0.2, up=(1, 0, 0))
    # head beam across the water end, dark, under the deck edge
    bx('pal', -PX - 0.35, PX + 0.35, -8.32, -7.98, 0.78, 1.36, bottom=True)
    # deck: one weathered grey, every 3rd-4th plank a tone lighter or darker (alternating)
    y = -8.0
    k = 0
    nxt = rng.choice((3, 4))
    odd = True
    while y < 8.0 - 0.3:
        w = rng.uniform(0.74, 0.98)
        y1 = min(8.0, y + w)
        m = 'deski_p'
        if k == nxt:
            m = 'deski_pj' if odd else 'deski_pc'
            odd = not odd
            nxt += rng.choice((3, 4))
        x0 = -W / 2 - rng.uniform(0.0, 0.12)
        x1 = W / 2 + rng.uniform(-0.2, 0.5)
        if k == 9:
            x1 = 1.2
        pieces = [(x0, x1, m)]
        if k % 5 == 2 and k != 9:
            xj = rng.uniform(-1.8, 1.8)
            pieces = [(x0, xj - 0.04, m), (xj + 0.04, x1, m)]
        for (a, b_, mm) in pieces:
            dz = rng.uniform(-0.03, 0.035)
            with frame(xform((0, (y + y1) / 2, 1.42 + dz), (rng.uniform(-0.015, 0.015), 0, 0))):
                bx(mm, a, b_, -(y1 - y) / 2 + 0.04, (y1 - y) / 2 - 0.04, -0.08, 0.08)
        y = y1 + (0.06 if k not in (4, 12) else 0.16)
        k += 1
    # railing along the -X edge
    RX = -4.12
    for yy in (-7.7, -5.2, -2.6, 0.0, 2.6, 5.2, 7.7):
        bx('drewno_stare', RX - 0.15, RX + 0.15, yy - 0.15, yy + 0.15, 0.85, 4.0)
    bx('belki', RX - 0.2, RX + 0.2, -7.9, 7.9, 3.88, 4.12)
    bx('drewno_stare', RX - 0.08, RX + 0.08, -7.85, 7.85, 2.62, 2.84)
    # gangway at the land end: SOLID stone abutment (core behind the dressed faces), plank ramp onto it
    bx('kamien_ciemny', -2.96, 2.96, 8.54, 10.9, -1.6, 1.9, top=False)
    for (za, zb, mm) in ((-1.6, -0.4, 'kamien_ciemny'), (-0.4, 0.8, 'kamien'), (0.8, 1.9, 'kamien')):
        stone_course(mm, (-3.0, 8.5), (3.0, 8.5), za, zb, (0, -1), 0.0, 1.2, 2.0, face_only=True, top=False)
        for sx in (-1, 1):
            stone_course(mm, (sx * 3.0, 8.5), (sx * 3.0, 10.9), za, zb, (sx, 0), 0.0, 1.0, 1.4, face_only=True,
                         top=False)
    bx('kamien_jasny', -3.15, 3.15, 8.35, 10.9, 1.9, 2.15)
    for i in range(5):
        xa = -2.6 + i * 1.04
        beam('deski_pc' if i == 2 else 'deski_p', (xa + 0.47, 7.6, 1.5), (xa + 0.47, 9.6, 2.17), 0.96, 0.14,
             up=(0, 0, 1))
    bx('pal', -2.8, 2.8, 9.4, 9.75, 2.15, 2.35)
    for sx in (-1, 1):
        bx('pal', sx * 2.85 - 0.15, sx * 2.85 + 0.15, 9.8, 10.1, 2.15, 3.3)
    # ladder down to the water at the -X half of the water end (in front of the head beam)
    for xx in (-3.1, -2.2):
        beam('pal', (xx, -8.45, 1.9), (xx, -8.55, -1.2), 0.16, 0.14)
    for zz in (1.1, 0.45, -0.2, -0.85):
        beam('pal', (-3.15, -8.5, zz), (-2.15, -8.5, zz), 0.12, 0.12)
    for key in ((rows[1], 1), (rows[2], 1)):
        t = tops[key]
        wrap((t.x, t.y), 0.5, 1.6, 1.5, 0.28)
    # lantern post on the outer water corner (+X, -Y)
    t = tops[(rows[0], 1)]
    PT = t.z - 0.1 + 4.0
    beam('pal', (t.x, t.y, t.z - 0.1), (t.x, t.y, PT), 0.36, 0.36)
    bx('pal', t.x - 0.3, t.x + 0.3, t.y - 0.3, t.y + 0.3, PT, PT + 0.1, bottom=True)
    lantern(t.x, t.y, PT + 0.1, 0.9)
    # the only cargo: one group at the land end (+X): two barrels, a two-crate stack, a coil
    barrel(2.3, 5.5, 1.5, 1.6, 0.62)
    barrel(1.1, 6.3, 1.5, 1.4, 0.55, m='deski_ciemne')
    crate6(2.3, 6.95, 1.5, (1.3, 1.3, 1.1), 0.2)
    crate6(2.3, 6.95, 2.6, (1.0, 1.0, 0.9), -0.15, m='deski_ciemne')
    coil(2.6, 4.1, 1.5, 0.7, 3)
    # net drying over the handrail, hanging outboard (land half)
    verts, faces = [], []
    for i in range(7):
        yy = 2.9 + i / 6 * 3.6
        sag = 0.25 * math.sin(math.pi * i / 6)
        verts += [(RX + 0.3, yy, 3.6 - sag * 0.4), (RX - 0.1, yy, 4.16 - sag * 0.3), (RX - 0.35, yy, 2.4 - sag * 1.4)]
    for i in range(6):
        for j in range(2):
            a = i * 3 + j
            faces.append([a, a + 3, a + 4, a + 1])
            faces.append([a + 1, a + 4, a + 3, a])
    put('siec', verts, faces)


def step_v7(x0, x1, y0, y1, z0, z1, ch=0.1, wet=False, land=False):
    """v6 step (2-3 stones in three tones, 0.1 chamfer); `land` = the landing at the water in three tones two steps
    lighter than the treads, only its riser wet."""
    n = rng.choice((2, 3))
    if n == 3:
        cuts = [x0 + (x1 - x0) * rng.uniform(0.28, 0.38), x0 + (x1 - x0) * rng.uniform(0.62, 0.72)]
    else:
        cuts = [x0 + (x1 - x0) * rng.uniform(0.38, 0.62)]
    edges = [x0] + cuts + [x1]
    sgn = rng.choice((-1, 1))
    last = None
    for i in range(n):
        a, b = edges[i] + 0.03, edges[i + 1] - 0.03
        zt = z1 + rng.uniform(-0.04, 0.03)
        fy = y0 + sgn * rng.uniform(0.1, 0.15)
        sgn = -sgn
        tone = rng.choice([t for t in (1, 2, 3) if t != last])
        last = tone
        worn = (a < 1.2 and b > -1.2)
        if land:
            mt = mc = 'kamien_p%d' % tone
            mr = 'kamien_wet6'
        else:
            mt = 'kamien_wet6' if wet else 'kamien_r%d' % tone
            mc = 'kamien_wet6' if wet else ('kamien_q_nos' if worn else mt)
            mr = 'kamien_wet6' if wet else 'kamien_r%dc' % tone
        yb = y1 + 0.18
        put(mt, [(a, fy + ch, zt), (b, fy + ch, zt), (b, yb, zt), (a, yb, zt)], [[0, 1, 2, 3]])
        put(mc, [(a, fy, zt - ch), (b, fy, zt - ch), (b, fy + ch, zt), (a, fy + ch, zt)], [[0, 1, 2, 3]])
        if not wet and not land and z0 < 0.5:
            put('kamien_wet6', [(a, fy - 0.01, z0), (b, fy - 0.01, z0), (b, fy - 0.01, 0.5), (a, fy - 0.01, 0.5)],
                [[0, 1, 2, 3]])
            put(mr, [(a, fy, 0.5), (b, fy, 0.5), (b, fy, zt - ch), (a, fy, zt - ch)], [[0, 1, 2, 3]])
        else:
            put(mr, [(a, fy, z0), (b, fy, z0), (b, fy, zt - ch), (a, fy, zt - ch)], [[0, 1, 2, 3]])
        for xx, flip in ((a, True), (b, False)):
            poly = [(xx, fy, z0), (xx, yb, z0), (xx, yb, zt), (xx, fy + ch, zt), (xx, fy, zt - ch)]
            put(mr, poly, [[0, 1, 2, 3, 4][::-1] if not flip else [0, 1, 2, 3, 4]])
    return z1


def m_schody_v7():
    """Stairs 8 wide, 4 down (Z 4 -> landing Z 0.4 -> wet step): v6 stones; one continuous cheek per side, 0.8 wide,
    its top running parallel to the flight (0.4 rise per 1, 0.6 above the step noses), flat over the top platform and
    the landing; a lighter landing at the water."""
    W = 8.0
    Y_TOP = 7.0
    hw = W / 2
    CW = 0.8
    step_v7(-hw, hw, Y_TOP - 1.5, Y_TOP, 3.2, 4.0)
    steps = []
    for i in range(1, 7):
        y1 = Y_TOP - 1.5 - 1.5 * (i - 1)
        y0 = y1 - 1.5
        z = 4.0 - 0.6 * i
        if i == 6:
            y0 = y1 - 3.5
        steps.append((y0, y1, z))
        step_v7(-hw, hw, y0, y1, z - 0.6 if i < 6 else -1.0, z, wet=(z <= 0.5 and i < 6), land=(i == 6))
    yb = steps[-1][0]
    step_v7(-hw, hw, yb - 1.2, yb, -2.2, -0.35, wet=True)
    for (i, xa, xb) in ((3, -hw + 0.05, -hw + 1.9), (4, hw - 1.6, hw - 0.05), (5, -hw + 0.05, -hw + 2.4)):
        y0, y1, z = steps[i - 1]
        moss_patch(xa, xb, y1 - 0.02, z + 0.03)
    # continuous cheeks: profile (y, z); slope = flight slope 0.6 / 1.5, 0.6 above the noses (z = 4 + 0.4 (y - 4))
    Y0 = yb - 1.2
    yA = 5.5                     # where the slope meets the flat top (z 4.6)
    yB = -3.5                    # where it meets the flat over the landing (z 1.0)
    prof = [(Y_TOP + 0.2, -2.2), (Y_TOP + 0.2, 4.6), (yA, 4.6), (yB, 1.0), (Y0, 1.0), (Y0, -2.2)]
    cap = [(Y_TOP + 0.26, 4.42), (Y_TOP + 0.26, 4.72), (yA + 0.05, 4.72), (yB + 0.05, 1.12), (Y0 - 0.06, 1.12),
           (Y0 - 0.06, 0.82), (yB - 0.07, 0.82), (yA - 0.07, 4.42)]
    for sx in (-1, 1):
        xc = sx * (hw + CW / 2)
        prism('kamien_pol', [(-p[0], p[1]) for p in prof], CW, (xc, 0, 0), (0, 0, -math.pi / 2))
        prism('kamien_polk', [(-p[0], p[1]) for p in cap], CW + 0.12, (xc, 0, 0), (0, 0, -math.pi / 2))
        # wet band on the cheek's outer face and its water end (Z 0..0.5)
        xo = sx * (hw + CW + 0.012)
        q = [(xo, Y0, 0.0), (xo, Y_TOP + 0.2, 0.0), (xo, Y_TOP + 0.2, 0.5), (xo, Y0, 0.5)]
        put('kamien_wet6', q, [[0, 1, 2, 3]] if sx > 0 else [[3, 2, 1, 0]])
        xi, xe = sx * hw, sx * (hw + CW)
        q = [(xi, Y0 - 0.012, 0.0), (xe, Y0 - 0.012, 0.0), (xe, Y0 - 0.012, 0.5), (xi, Y0 - 0.012, 0.5)]
        put('kamien_wet6', q, [[3, 2, 1, 0]] if sx > 0 else [[0, 1, 2, 3]])
    # newels on the cheeks at the top, lantern on the +X one
    for sx in (-1, 1):
        x = sx * (hw + CW / 2)
        bx('kamien_r3c', x - 0.5, x + 0.5, Y_TOP - 1.2, Y_TOP, 4.7, 5.9)
        bx('kamien_r1', x - 0.62, x + 0.62, Y_TOP - 1.32, Y_TOP + 0.12, 5.9, 6.12)
    cyl('kamien_r1', (-(hw + CW / 2), Y_TOP - 0.6, 6.3), 0.4, 0.36, 8, r2=0.12)
    lantern(hw + CW / 2, Y_TOP - 0.6, 6.12, 0.9)
    for sx in (-1, 1):
        ring_iron(hw + CW + 0.01 if sx > 0 else -hw - CW - 0.01, yb + 1.0, 0.95, face='x')
    bucket(2.8, steps[-1][0] + 1.0, 0.4)
    coil(-2.6, steps[-1][0] + 1.3, 0.4, 0.65, 2)


def m_zuraw_v7():
    """v6 crane with: jib-head sheave 1.5x (r 0.93) in taller cheeks; one hoist line to a block, a 0.6 wide J hook,
    and from the hook a V of two sling legs to two diagonal top corners of the 2 x 2 x 2 crate (no side ropes)."""
    W, W2 = 'drewno_z6', 'drewno_z6b'
    bx('kamien', -1.1, 1.1, -1.1, 1.1, 0.0, 0.55)
    bx('kamien_jasny', -1.2, 1.2, -1.2, 1.2, 0.55, 0.75)
    bx(W, -0.6, 0.6, -0.6, 0.6, 0.75, 10.4)
    bx(W2, -0.74, 0.74, -0.74, 0.74, 10.4, 10.72, bottom=True)
    cyl(W2, (0, 0, 10.97), 0.62, 0.5, 4, r2=0.08, rot=(0, 0, math.pi / 4))
    for zz in (2.9, 8.7):
        bx('zelazo', -0.67, 0.67, -0.67, 0.67, zz, zz + 0.22)
    for sx in (-1, 1):
        beam(W2, (sx * 1.05, 0.0, 0.75), (sx * 0.55, 0.0, 2.3), 0.34, 0.34, up=(0, 1, 0))
    ang = math.radians(40)
    d = Vector((0, -math.cos(ang), math.sin(ang)))
    nrm = Vector((0, math.sin(ang), math.cos(ang)))
    JT = 0.72
    root = Vector((0, -0.15, 6.0))
    JL = 9.6
    tip = root + d * JL
    beam(W, root, tip, JT, JT, up=(1, 0, 0))
    for t_ in (0.95, JL - 1.2):
        box('zelazo', tuple(root + d * t_), (JT + 0.08, 0.16, JT + 0.08), (-ang, 0, 0))
    beam(W2, (0, -0.55, 2.5), tuple(root + d * 2.9 - nrm * (JT / 2 - 0.05)), 0.46, 0.46, up=(1, 0, 0))
    tube('lina', (0, -0.55, 10.15), tuple(root + d * (JL - 0.9) + nrm * (JT / 2)), 0.09, 5)
    SR = 0.93                        # sheave radius (v6 0.62 x 1.5)
    wc = tip + d * 0.45
    for sx in (-1, 1):
        beam(W2, tuple(tip - d * 1.1 + Vector((sx * 0.3, 0, 0))), tuple(wc + d * 0.3 + Vector((sx * 0.3, 0, 0))),
             0.1, 0.8, up=(1, 0, 0))     # narrow cheeks: the 1.86 wheel shows above and below them
    lathe('blok_z', tuple(wc), [(SR, -0.2), (SR, 0.2)], 12, rot=(0, math.pi / 2, 0))
    lathe('lina', tuple(wc), [(SR + 0.03, -0.06), (SR + 0.03, 0.06)], 12, False, False, rot=(0, math.pi / 2, 0))
    cyl('zelazo', tuple(wc), 0.18, 0.78, 6, rot=(0, math.pi / 2, 0))
    ropey = wc.y - SR - 0.03
    ZURAW6['rope_y'] = ropey
    CT = tip.z - 4.4                 # crate top
    CS = 2.0
    HB = CT + 1.55                   # bottom of the hook's bowl (the sling legs meet here)
    HR = 0.3                         # hook: 0.6 across
    zc = HB + HR                     # bowl centre height
    BZ = zc + 0.55                   # block bottom
    tube('lina', (0, ropey, wc.z), (0, ropey, BZ + 0.9), 0.08, 5)
    bx('blok_z', -0.3, 0.3, ropey - 0.34, ropey + 0.34, BZ, BZ + 0.9, bottom=True)
    for zz in (BZ + 0.12, BZ + 0.66):
        bx('zelazo', -0.33, 0.33, ropey - 0.37, ropey + 0.37, zz, zz + 0.1)
    cyl('zelazo', (0, ropey, BZ + 0.45), 0.1, 0.7, 6, rot=(0, math.pi / 2, 0))
    # J hook in the XZ plane (reads from the front): shank at x = -HR, bowl centred on x = 0, tip up at +X
    hp = [(-HR, ropey, BZ), (-HR, ropey, zc)]
    for a_ in (200, 240, 270, 300, 340, 10, 35):
        r_ = math.radians(a_)
        hp.append((HR * math.cos(r_), ropey, zc + HR * math.sin(r_)))
    path_tube('zelazo', hp, 0.08, 5)
    tube('zelazo', (HR * math.cos(math.radians(35)), ropey, zc + HR * math.sin(math.radians(35))),
         (HR * 0.95, ropey, zc + HR * 0.85), 0.06, 4)
    cy = ropey
    crate6(0, cy, CT - CS, (CS, CS, CS), 0.0, m='deski_z6')
    # V sling: two legs from the hook bowl to two diagonal top corners, an iron eye plate at each corner
    hb = Vector((0, ropey, HB + 0.04))
    for (cx, cyy) in ((-0.92, cy + 0.92), (0.92, cy - 0.92)):
        tube('lina', tuple(hb), (cx, cyy, CT + 0.12), 0.065, 5)
        bx('zelazo', cx - 0.14, cx + 0.14, cyy - 0.14, cyy + 0.14, CT + 0.0, CT + 0.12)
    # hauling line from the sheave back along the jib's top and down the post to the winch
    path_tube('lina', [(0, wc.y + 0.05, wc.z + SR + 0.03), tuple(root + d * 4.0 + nrm * (JT / 2 + 0.08)),
                       tuple(root + d * 1.3 + nrm * (JT / 2 + 0.08)), (-0.72, -0.66, 5.8), (-0.72, -0.1, 2.4),
                       (-0.6, 1.55, 1.72)], 0.07, 4)
    for sx in (-1, 1):
        bx(W2, sx * 1.0 - 0.16, sx * 1.0 + 0.16, 1.35, 1.75, 0.0, 1.95)
        beam(W2, (sx * 1.0, 0.95, 0.0), (sx * 1.0, 1.4, 1.2), 0.2, 0.2, up=(1, 0, 0))
    bx(W2, -1.2, 1.2, 1.35, 1.75, 0.0, 0.25)
    cyl(W, (0, 1.55, 1.35), 0.36, 1.7, 8, rot=(0, math.pi / 2, 0))
    for xx in (-0.55, -0.3):
        lathe('lina', (xx, 1.55, 1.35), [(0.4, -0.06), (0.4, 0.06)], 8, False, False, rot=(0, math.pi / 2, 0))
    for sx in (-1, 1):
        beam('zelazo', (sx * 1.25, 1.55, 1.35), (sx * 1.25, 1.55 + 0.45 * sx, 1.35 + 0.45), 0.08, 0.08)
        beam('zelazo', (sx * 1.25, 1.55 + 0.45 * sx, 1.8), (sx * 1.55, 1.55 + 0.45 * sx, 1.8), 0.07, 0.07)
    S0, S1, T0, T1, H = -1.9, 1.9, 2.4, 5.0, 2.6
    for (p, q) in (((S0, T0), (S1, T0)), ((S1, T0), (S1, T1)), ((S1, T1), (S0, T1)), ((S0, T1), (S0, T0))):
        put('deski_ciemne', [(p[0], p[1], 0), (q[0], q[1], 0), (q[0], q[1], H), (p[0], p[1], H)], [[0, 1, 2, 3]])
    for (x, y) in ((S0, T0), (S1, T0), (S1, T1), (S0, T1)):
        bx('belki', x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.0, H)
    for x, side in ((S0, -1), (S1, 1)):
        tri = [(x, T0, H), (x, T1, H), (x, (T0 + T1) / 2, H + 1.5)]
        put('deski_ciemne', tri, [[0, 1, 2]] if side > 0 else [[2, 1, 0]])
    rise, half = 1.5, (T1 - T0) / 2 + 0.4
    Lr = math.hypot(half, rise)
    a_ = math.atan2(rise, half)
    for s in (-1, 1):
        box('dachowka', (0, (T0 + T1) / 2 + s * half / 2, H + rise / 2 + 0.08), (S1 - S0 + 0.8, Lr, 0.2), (-s * a_, 0, 0))
    box('belki', (0, (T0 + T1) / 2, H + rise + 0.12), (S1 - S0 + 0.95, 0.3, 0.26))
    bx('drzwi', 0.1, 1.2, T0 - 0.06, T0 - 0.02, 0.0, 2.1)
    bx('belki', 0.0, 1.3, T0 - 0.1, T0 - 0.02, 2.1, 2.3)
    bx('belki', -1.75, -1.15, T0 - 0.5, T0, 1.95, 2.08, bottom=True)
    lantern(-1.45, T0 - 0.25, 2.08, 0.75)
    crate6(2.05, -0.85, 0.0, (1.4, 1.4, 1.2), 0.08)
    crate6(2.0, 0.65, 0.0, (1.3, 1.3, 1.1), -0.06, m='deski_ciemne')
    crate6(2.05, -0.15, 1.2, (1.15, 1.15, 1.0), 0.18, m='deski_z6')
    crate6(-2.0, -0.7, 0.0, (1.2, 1.2, 1.05), -0.12, m='deski_ciemne')
    barrel(-2.15, 0.75, 0.0, 1.5, 0.6)

def m_zuraw_v8():
    """v8 (R26): the post, single arm and rope of v7 read as a gallows. A low, stout treadwheel house on a stone foot
    (the wheel shows in the open sides) under one big tiled roof that juts over the water; out of its gable a short
    thick jib of two converging beams on two struts, a barrel net on a double line. Same pivot, box, meshes, colours and
    lantern spot as v7."""
    W, W2 = 'drewno_z6', 'drewno_z6b'
    C = 0.0485                                     # middle of the v7 box across
    X0, X1, Y0, Y1 = C - 1.95, C + 1.95, -1.25, 4.75
    ZS, ZE = 2.05, 6.35                            # stone foot, eaves
    HALF, ZR, RF, RB = 2.7985, 10.2, -4.05, 5.466    # roof: half width, ridge, front and back edge
    pitch = (ZR - ZE) / HALF
    zg = lambda x: ZE + (HALF - abs(x - C)) * pitch - 0.12
    # ---- stone foot: full core, a dirty low course, proud blocks, coping
    bx('kamien', X0, X1, Y0, Y1, -0.035, ZS - 0.2)
    bx('kamien', X0 - 0.1, X1 + 0.1, Y0 - 0.1, Y1 + 0.1, -0.035, 0.5)
    bx('kamien', X0 - 0.1, X1 + 0.1, Y0 - 0.1, Y1 + 0.1, ZS - 0.2, ZS, bottom=True)
    for (sx, y0, y1, z0, z1) in ((-1, -1.2, -0.2, 0.55, 1.15), (-1, 0.9, 2.2, 0.6, 1.2), (-1, 3.4, 4.7, 0.55, 1.1),
                                 (-1, 0.1, 1.2, 1.25, 1.8), (-1, 2.5, 3.7, 1.25, 1.8), (1, -1.2, 0.1, 0.55, 1.15),
                                 (1, 1.4, 2.5, 0.6, 1.2), (1, 3.7, 4.7, 0.55, 1.1), (1, -0.4, 0.8, 1.25, 1.8),
                                 (1, 2.8, 4.0, 1.25, 1.8)):
        x = X0 if sx < 0 else X1
        bx('kamien_jasny' if z0 > 1.2 else 'kamien', min(x, x + sx * 0.06), max(x, x + sx * 0.06), y0, y1, z0, z1,
           bottom=True)
    for (x0, x1, z0, z1) in ((X0 + 0.1, C - 0.7, 0.55, 1.15), (C + 0.3, X1 - 0.2, 0.6, 1.2), (C - 1.0, C + 0.4, 1.25, 1.8)):
        bx('kamien_jasny' if z0 > 1.2 else 'kamien', x0, x1, Y0 - 0.06, Y0, z0, z1, bottom=True)
    # ---- frame: corner posts, sills, plates, short knee braces; the long sides stay open on the wheel
    for x in (X0 + 0.2, X1 - 0.2):
        for y in (Y0 + 0.2, Y1 - 0.2):
            bx('belki', x - 0.2, x + 0.2, y - 0.2, y + 0.2, ZS, ZE)
        bx('belki', x - 0.16, x + 0.16, -3.2, Y1, ZE - 0.3, ZE + 0.08, bottom=True)
        for (y, d) in ((Y0 + 0.35, 1), (Y1 - 0.35, -1)):
            beam(W2, (x, y, ZE - 1.35), (x, y + d * 1.1, ZE - 0.2), 0.24, 0.24, up=(1, 0, 0), ends=False)
    # boards from the plate up to the roof on the long sides
    for x, flip in ((X0 + 0.1, 1), (X1 - 0.1, -1)):
        q = [(x, Y1, ZE), (x, -3.2, ZE), (x, -3.2, zg(X0) + 0.12), (x, Y1, zg(X0) + 0.12)]
        put('deski_ciemne', q, [[0, 1, 2, 3][::flip]])
    # end walls: standing boards (uneven tops of the joints) between the posts
    for (y, out) in ((Y0, -1), (Y1, 1)):
        n = 7
        for k in range(n):
            a, b = X0 + 0.4 + k * (X1 - X0 - 0.8) / n, X0 + 0.4 + (k + 1) * (X1 - X0 - 0.8) / n
            e = 0.05 if k % 2 else 0.11
            bx('deski_ciemne' if k % 3 else 'deski', a + 0.01, b - 0.01, y - 0.12 + min(0, out * e), y + 0.12 + max(0, out * e) - 0.1,
               ZS, ZE)
    # back door, lintel, step
    bx('drzwi', C - 0.6, C + 0.6, Y1 + 0.02, Y1 + 0.17, 0.35, 2.75)
    for x in (C - 0.72, C + 0.72):
        bx('belki', x - 0.13, x + 0.13, Y1, Y1 + 0.24, 0.35, 2.75)
    bx('belki', C - 0.95, C + 0.95, Y1, Y1 + 0.28, 2.75, 3.02, bottom=True)
    bx('zelazo', C - 0.55, C + 0.35, Y1 + 0.17, Y1 + 0.21, 1.9, 2.05)
    bx('kamien_jasny', C - 0.9, C + 0.9, Y1 + 0.05, Y1 + 0.62, 0.0, 0.35)
    # ---- treadwheel: two rims with eight spokes (none upright or level), treads, drum with the line
    cy, cz, Rw, segs = 1.75, 4.3, 1.95, 12
    for xx in (C - 0.95, C + 0.95):
        pts = [(cy + Rw * math.cos(2 * math.pi * k / segs), cz + Rw * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
        ins = [(cy + (Rw - 0.3) * math.cos(2 * math.pi * k / segs), cz + (Rw - 0.3) * math.sin(2 * math.pi * k / segs))
               for k in range(segs)]
        for sd in (-1, 1):
            vv = [(xx + sd * 0.09, y, z) for (y, z) in pts + ins]
            put('drewno', vv, [[k, (k + 1) % segs, segs + (k + 1) % segs, segs + k][::sd] for k in range(segs)])
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            beam(W2, (xx, cy, cz), (xx, cy + (Rw - 0.2) * math.cos(a), cz + (Rw - 0.2) * math.sin(a)), 0.13, 0.17,
                 up=(1, 0, 0), ends=False)
    for k in range(segs):
        a = 2 * math.pi * (k + 0.5) / segs
        c, s_ = math.cos(a), math.sin(a)
        beam('deski', (C - 1.04, cy + (Rw - 0.07) * c, cz + (Rw - 0.07) * s_), (C + 1.04, cy + (Rw - 0.07) * c,
             cz + (Rw - 0.07) * s_), 2 * Rw * math.sin(math.pi / segs) * 0.97, 0.09, up=(0, c, s_))
    cyl('belki', (C, cy, cz), 0.24, 3.5, 6, rot=(0, math.pi / 2, 0))
    cyl('lina', (C, cy, cz), 0.42, 0.9, 8, rot=(0, math.pi / 2, 0))
    # ---- upper storey over the water: a boarded jetty under the same roof
    YJ, ZJ = -3.2, 5.15
    bx('deski', X0, X1, YJ, Y0 + 0.1, ZJ, ZE, bottom=True)
    bx('belki', X0 - 0.06, X1 + 0.06, YJ - 0.08, Y0, ZJ - 0.14, ZJ + 0.18, bottom=True)
    for x in (X0 + 0.14, X1 - 0.14):
        bx('belki', x - 0.18, x + 0.18, YJ - 0.09, YJ + 0.2, ZJ, ZE)
    # gables (front over the jetty, back): board triangles with standing battens
    for (y, out) in ((YJ, -1), (Y1, 1)):
        tri = [(X0, y, ZE), (X1, y, ZE), (X1, y, zg(X1)), (C, y, zg(C)), (X0, y, zg(X0))]
        put('deski', tri, [[0, 1, 2, 3, 4] if out < 0 else [4, 3, 2, 1, 0]])
        bx('belki', X0 - 0.02, X1 + 0.02, min(y, y + out * 0.14), max(y, y + out * 0.14), ZE - 0.1, ZE + 0.22, bottom=True)
        for dx in (-1.45, 1.45) if out < 0 else (-1.2, -0.4, 0.4, 1.2):
            bx(W2, C + dx - 0.1, C + dx + 0.1, min(y, y + out * 0.1), max(y, y + out * 0.1), ZE + 0.2, zg(C + dx) + 0.05)
    # dark mouth in the front gable round the jib
    bx('drzwi', C - 1.2, C + 1.2, YJ - 0.05, YJ, ZE + 0.2, 8.05)
    bx('belki', C - 1.35, C + 1.35, YJ - 0.16, YJ, 8.05, 8.3, bottom=True)
    for sx in (-1, 1):       # two small lit hatches in the jetty
        x = C + sx * 1.0
        bx('okna', x - 0.36, x + 0.36, YJ - 0.05, YJ, ZJ + 0.36, ZE - 0.2)
        for (a, b, z0, z1) in ((x - 0.48, x - 0.36, ZJ + 0.24, ZE - 0.08), (x + 0.36, x + 0.48, ZJ + 0.24, ZE - 0.08),
                               (x - 0.48, x + 0.48, ZJ + 0.24, ZJ + 0.36), (x - 0.48, x + 0.48, ZE - 0.2, ZE - 0.08)):
            bx('belki', a, b, YJ - 0.12, YJ, z0, z1, bottom=True)
    # ---- roof: three lapped courses a side with a slight kick at the eaves, ridge, barge boards
    L = math.hypot(HALF, ZR - ZE)
    prof = [(HALF - 0.02, ZE - 0.02), (HALF * 0.64, ZE + (ZR - ZE) * 0.33), (HALF * 0.32, ZE + (ZR - ZE) * 0.67), (0.0, ZR)]
    for s in (-1, 1):
        nr = Vector((s * (ZR - ZE) / L, 0, HALF / L))
        for k in range(3):
            (xa, za), (xb, zb) = prof[k], prof[k + 1]
            pa, pb = Vector((C + s * xa, 0, za)), Vector((C + s * xb, 0, zb))
            y0, y1 = RF + 0.05 * k, RB - 0.05 * k
            top_a, top_b = pa + nr * (0.3 if k else 0.0) + Vector((0, 0, 0.0 if k else 0.24)), pb + nr * 0.16
            vv = [(p.x, y, p.z) for y in (y0, y1) for p in (pa, pb, top_b, top_a)]
            ff = [[0, 1, 2, 3], [7, 6, 5, 4], [3, 2, 6, 7], [1, 0, 4, 5], [0, 3, 7, 4]]
            put('dachowka', vv, ff if s < 0 else [q[::-1] for q in ff])
        for y in (RF + 0.02, RB - 0.14):
            beam('belki', (C + s * (HALF - 0.16), y + 0.06, ZE + 0.03), (C, y + 0.06, ZR - 0.04), 0.12, 0.34, up=(0, 0, 1))
    bx('belki', C - 0.2, C + 0.2, RF, RB, ZR + 0.02, ZR + 0.32, bottom=True)
    # ridge vent with its own cap, finial and a wind pennant (top at v7's height)
    ty = 1.75
    bx('deski_ciemne', C - 0.55, C + 0.55, ty - 0.55, ty + 0.55, ZR - 0.75, ZR + 1.0)
    bx('belki', C - 0.6, C + 0.6, ty - 0.6, ty + 0.6, ZR + 0.62, ZR + 0.75, bottom=True)
    lathe('dachowka', (C, ty, ZR + 1.0), [(1.15, -0.06), (0.5, 0.62), (0.05, 1.45)], 4, a0=math.pi / 4)
    tube('zelazo', (C, ty, ZR + 2.3), (C, ty, 13.471), 0.06, 5)
    fl = [(C, ty + 0.05, 13.35), (C, ty + 1.05, 13.2), (C, ty + 0.75, 13.02), (C, ty + 1.05, 12.84), (C, ty + 0.05, 12.72)]
    put('zelazo', [(x - 0.025, y, z) for x, y, z in fl] + [(x + 0.025, y, z) for x, y, z in fl],
        [[0, 1, 2], [0, 2, 4], [2, 3, 4], [7, 6, 5], [9, 7, 5], [9, 8, 7]])
    # ---- jib: two thick converging beams carried by two struts from the foot
    LY = -9.869 + 1.2 + 0.032                      # the load's middle
    root_y, tip_y, tz = -1.6, -9.35, 8.75
    jz = lambda y: 6.75 + (root_y - y) / (root_y - tip_y) * (tz - 6.75)
    for sx in (-1, 1):
        beam(W, (C + sx * 0.92, root_y, jz(root_y)), (C + sx * 0.46, tip_y, tz), 0.44, 0.66, up=(0, 0, 1))
        jx = lambda y: 0.92 - 0.46 * (root_y - y) / (root_y - tip_y)
        beam(W2, (C + sx * 1.35, Y0 - 0.05, 2.75), (C + sx * jx(-5.9), -5.9, jz(-5.9) - 0.2), 0.36, 0.42, up=(1, 0, 0))
        beam('zelazo', (C + sx * jx(-7.75), -7.75, jz(-7.75)), (C + sx * jx(-7.95), -7.95, jz(-7.95)), 0.52, 0.76, up=(0, 0, 1))
        bx('kamien_jasny', C + sx * 1.35 - 0.3, C + sx * 1.35 + 0.3, Y0 - 0.42, Y0, 2.05, 2.75, bottom=True)
    for y in (-4.4, -5.3, -6.2, -7.1):
        w = 0.92 - 0.46 * (root_y - y) / (root_y - tip_y)
        bx('deski_z6', C - w - 0.12, C + w + 0.12, y - 0.24, y + 0.24, jz(y) + 0.34, jz(y) + 0.45, bottom=True)
    SR, sz = 0.6, jz(LY) + 0.12
    lathe('blok_z', (C, LY, sz), [(SR, -0.17), (SR, 0.17)], 10, rot=(0, math.pi / 2, 0))
    cyl('zelazo', (C, LY, sz), 0.13, 1.5, 6, rot=(0, math.pi / 2, 0))
    path_tube('lina', [(C, LY + 0.05, sz + SR + 0.04), (C, -4.9, sz + SR * 0.72), (C, YJ, 7.75)], 0.07, 4)
    # double line down to a broad block, the net of barrels right under it
    BZ = 6.75
    for d in (-1, 1):
        tube('lina', (C, LY + d * (SR + 0.03), sz), (C, LY + d * 0.3, BZ + 0.6), 0.07, 5)
    bx('blok_z', C - 0.24, C + 0.24, LY - 0.42, LY + 0.42, BZ, BZ + 0.62, bottom=True)
    bx('zelazo', C - 0.28, C + 0.28, LY - 0.46, LY + 0.46, BZ + 0.24, BZ + 0.38, bottom=True)
    tube('zelazo', (C, LY, BZ), (C, LY, BZ - 0.3), 0.1, 5)
    for k in range(3):
        a = math.radians(30 + 120 * k)
        barrel(C + 0.56 * math.cos(a), LY + 0.56 * math.sin(a), 4.35, 1.35, 0.52)
    net = [(0.05, BZ - 0.25), (0.62, 6.15), (1.14, 5.5), (1.2, 4.75), (0.85, 4.22)]
    lathe('lina', (C, LY, 4.12), [(0.85, 0.0), (0.9, 0.14)], 8, cap1=False)      # the sling's sole
    for k in range(8):
        a = math.pi / 4 * k
        path_tube('lina', [(C + r * math.cos(a), LY + r * math.sin(a), z) for r, z in net], 0.065, 3,
                  side=(-math.sin(a), math.cos(a), 0))
    # ---- the lantern where v7's stood (the game's light), goods along the foot
    lantern(-1.45, T0_LAMP, ZS + 0.03, 0.75)
    barrel(-2.343, -0.55, 0.0, 1.3, 0.4)
    crate6(2.437, 0.2, 0.0, (0.74, 1.1, 0.9), 0.0, m='deski_ciemne')
    sack(2.42, 0.15, 0.9, 0.62, m='lina', yaw=1.4)


T0_LAMP = 2.15      # y of the crane's lantern (Logic/TownGen/Quays lamp)


V_MODELS = {
    '1': [('pomost', 'Pomost na palach', m_pomost_v1), ('schody', 'Kamienne schody do wody', m_schody_v1),
          ('lodz', 'Łódź płaskodenna', m_lodz_v1), ('zuraw', 'Żuraw słupowy', m_zuraw_v1),
          ('slupki', 'Słupki cumownicze', m_slupki_v1)],
    '2': [('pomost', 'Kamienne molo z murkiem', m_pomost_v2), ('schody', 'Schody wzdłuż nabrzeża', m_schody_v2),
          ('lodz', 'Barka z daszkiem', m_lodz_v2), ('zuraw', 'Żuraw deptakowy', m_zuraw_v2),
          ('slupki', 'Pachoły na krawężniku', m_slupki_v2)],
    '3': [('pomost', 'Pomost na palach', m_pomost_v3), ('schody', 'Kamienne schody do wody', m_schody_v3),
          ('lodz', 'Barka z daszkiem', m_lodz_v3), ('zuraw', 'Żuraw deptakowy', m_zuraw_v3),
          ('slupki', 'Słupki cumownicze', m_slupki_v1)],
    '4': [('pomost', 'Pomost na palach', m_pomost_v4), ('schody', 'Kamienne schody do wody', m_schody_v4),
          ('lodz', 'Barka z daszkiem', m_lodz_v4), ('zuraw', 'Żuraw deptakowy', m_zuraw_v4),
          ('slupki', 'Słupki cumownicze', m_slupki_v1)],
    '5': [('pomost', 'Pomost z poręczą i kładką', m_pomost_v5), ('schody', 'Kamienne schody do wody', m_schody_v5),
          ('lodz', 'Barka z daszkiem', m_lodz_v5), ('zuraw', 'Żuraw słupowy na krawędzi', m_zuraw_v5),
          ('slupki', 'Słupki cumownicze', m_slupki_v1)],
    '6': [('pomost', 'Pomost z poręczą i kładką', m_pomost_v6), ('schody', 'Kamienne schody do wody', m_schody_v6),
          ('lodz', 'Barka z ławkami', m_lodz_v6), ('zuraw', 'Żuraw słupowy na krawędzi', m_zuraw_v6),
          ('slupki', 'Pachoły cumownicze', m_slupki_v6)],
    '7': [('pomost', 'Pomost z poręczą i kładką', m_pomost_v7), ('schody', 'Kamienne schody do wody', m_schody_v7),
          ('lodz', 'Barka z ławkami', m_lodz_v6), ('zuraw', 'Żuraw z zawiesiem w V', m_zuraw_v7),
          ('slupki', 'Pachoły cumownicze', m_slupki_v6)],
    # v8 (R26): only the crane is new; the other four stay v7
    '8': [('zuraw', 'Żuraw z domkiem deptakowym', m_zuraw_v8)],
}[VAR]

# set layout for the renders and the combined GLB: (x, y, z, yaw); river = Y < 0, quay top Z 4 at Y > 0 (x < 6)
LAYOUT = {
    '1': {'schody': (-4.0, -5.5, 0.0, 0.0), 'pomost': (16.0, -5.0, 0.0, 0.0), 'lodz': (-20.0, -4.3, 0.0, math.pi / 2),
          'zuraw': (-20.0, 4.6, 4.0, 0.0), 'slupki': (-33.0, 1.3, 4.0, 0.0)},
    '2': {'schody': (-4.0, -4.0, 0.0, 0.0), 'pomost': (16.0, -5.0, 0.0, 0.0), 'lodz': (-22.0, -4.6, 0.0, math.pi / 2),
          'zuraw': (-22.0, 4.4, 4.0, 0.0), 'slupki': (-35.0, 1.0, 4.0, 0.0)},
    '3': {'schody': (-4.0, -5.5, 0.0, 0.0), 'pomost': (16.0, -5.0, 0.0, 0.0), 'lodz': (-22.0, -4.8, 0.0, math.pi / 2),
          'zuraw': (-22.0, 4.4, 4.0, 0.0), 'slupki': (-35.0, 1.3, 4.0, 0.0)},
    '4': {'schody': (-4.0, -5.5, 0.0, 0.0), 'pomost': (16.0, -5.0, 0.0, 0.0), 'lodz': (-22.0, -3.75, 0.0, math.pi / 2),
          'zuraw': (-23.6, 8.0, 4.0, 0.0), 'slupki': (-35.0, 1.3, 4.0, 0.0)},
    '5': {'schody': (-4.0, -5.5, 0.0, 0.0), 'pomost': (16.0, -5.0, 0.0, 0.0), 'lodz': (-21.5, -6.4, 0.0, math.pi / 2),
          'zuraw': (-18.0, 1.6, 4.0, 0.0), 'slupki': (-35.0, 1.3, 4.0, 0.0)},
    '6': {'schody': (-2.0, -5.5, 0.0, 0.0), 'pomost': (15.0, -10.0, 0.0, 0.0), 'lodz': (-15.0, -6.6, 0.0, math.pi / 2),
          'zuraw': (-15.0, 1.6, 4.0, 0.0), 'slupki': (-27.0, 1.4, 4.0, 0.0)},
    '7': {'schody': (-2.0, -5.5, 0.0, 0.0), 'pomost': (15.0, -10.0, 0.0, 0.0), 'lodz': (-15.0, -6.6, 0.0, math.pi / 2),
          'zuraw': (-15.0, 1.6, 4.0, 0.0), 'slupki': (-27.0, 1.4, 4.0, 0.0)},
    '8': {'zuraw': (-15.0, 1.6, 4.0, 0.0)},
}[VAR]
if V2:
    pass

for name, label, fn in V_MODELS:
    GRP[0] = name
    fn()
ZURAW_BACK = None
if VAR == '4':
    # crane pivot this far behind the quay edge puts the rope 3.75 out over the water, the crate over the barge
    ZURAW_BACK = -ZURAW_ROPE_Y - 3.75
    zx, zy, zz, zr = LAYOUT['zuraw']
    LAYOUT['zuraw'] = (zx, ZURAW_BACK, zz, zr)
    print('ZURAW rope local y %.2f -> pivot %.2f behind the quay edge' % (ZURAW_ROPE_Y, ZURAW_BACK))
if V6P and VAR != '8':
    print('ZURAW v6 rope local y %.2f -> %.2f past the quay edge' % (ZURAW6['rope_y'], -ZURAW6['rope_y'] - 1.6))
if VAR == '5':
    print('ZURAW v5 rope local y %.2f -> %.2f past the quay edge (pivot 1.6 behind it)' % (ZURAW5['rope_y'],
                                                                                          -ZURAW5['rope_y'] - 1.6))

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
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


PARENTS, OBJS, STATS = {}, {}, {}
for name, label, fn in V_MODELS:
    par = bpy.data.objects.new('nabrz_' + name, None)
    par.empty_display_size = 2
    col_exp.objects.link(par)
    PARENTS[name] = par
    OBJS[name] = []
    for (g, m), vf in GEO.items():
        if g != name:
            continue
        ob = make_obj('nabrz_%s_%s__%s' % (name, m, RBX[m]), m, vf, col_exp)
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
    print('MODEL %-7s tris %5d meshes %2d  x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f  lights %d%s' % (
        name, tris, len(OBJS[name]), mins.x, maxs.x, mins.y, maxs.y, mins.z, maxs.z, len(LIGHTS.get(name, [])), flag))
for name, pts in LIGHTS.items():
    for p in pts:
        print('LIGHT %s local blender (%.2f, %.2f, %.2f)  roblox (%.2f, %.2f, %.2f)' % (name, p.x, p.y, p.z, p.x, p.z, -p.y))


def select_only(objs):
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)


if EXPORT:
    for name, label, fn in V_MODELS:
        PARENTS[name].location = (0, 0, 0)
        PARENTS[name].rotation_euler = (0, 0, 0)
        select_only([PARENTS[name]] + OBJS[name])
        out = os.path.join(OUT, '%s_%s.glb' % (VERSION, name))
        bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        print('GLB', out, os.path.getsize(out))

for name, (x, y, z, yaw) in LAYOUT.items():
    PARENTS[name].location = (x, y, z)
    PARENTS[name].rotation_euler = (0, 0, yaw)

if EXPORT:
    select_only([o for o in col_exp.objects])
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
    sc.view_settings.exposure = float(arg('--expo', '0.8'))
    WARM = (1.0, 0.73, 0.43)
    rr = random.Random(77)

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
        """Quay (x < 6): flat Z 4 behind the wall line y = 0, riverbed below. Beach (x > 9): slope from the water up
        to Z 4 at y ~ 13. Far bank (y < -58) rises; hills beyond both banks."""
        quay = 4.0 if y > 0.0 else -3.0
        beach = max(-3.0, min(4.0, -0.9 + (y + (4.5 if not V6P else -1.3)) * 0.36))
        k = smooth(6.0, 9.5, x)
        h = quay * (1 - k) + beach * k
        far = smooth(-58.0, -70.0, y) * (4.5 + 3.0 * noise.noise(Vector((x * 0.03, y * 0.03, 1.0))))
        far += smooth(-60.0, -54.0, y) * 0.0
        if y < -50:
            h = max(h, -3.0 + smooth(-52.0, -62.0, y) * 7.5) + far * 0.5
        back = smooth(45.0, 120.0, y) * (10.0 + 8.0 * noise.noise(Vector((x * 0.02, y * 0.02, 3.0))))
        return h + back

    bm = bmesh.new()
    xs_ = [x * 1.0 for x in range(-90, 91, 2)]
    ys_ = [y * 1.0 for y in range(-130, 161, 2)]
    grid = {}
    for i, x in enumerate(xs_):
        for j, y in enumerate(ys_):
            grid[i, j] = bm.verts.new((x, y, terrain_h(x, y)))
    for i in range(len(xs_) - 1):
        for j in range(len(ys_) - 1):
            bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    tm = bpy.data.materials.new('terrain')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.97
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Position'], sep.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.09
    nt.links.new(geo.outputs['Position'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')       # grass shades
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (*srgb('#3F6136'), 1)
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (*srgb('#557A45'), 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    hramp = nt.nodes.new('ShaderNodeValToRGB')      # sand (low) -> grass (high)
    hramp.color_ramp.elements[0].position = 0.0
    hramp.color_ramp.elements[1].position = 1.0
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 1.6
    mr.inputs['From Max'].default_value = 3.2
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = (*srgb('#A79E86'), 1)
    nt.links.new(mr.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    mesh_from_bm(bm, tm, 'terrain')

    # water plane (dark teal, glossy, small ripples)
    wm = bpy.data.materials.new('water')
    wm.use_nodes = True
    wn = wm.node_tree
    wb = wn.nodes['Principled BSDF']
    wb.inputs['Base Color'].default_value = (*srgb('#17585F'), 1)
    wb.inputs['Roughness'].default_value = 0.06 if not V6P else 0.2
    wb.inputs['Specular IOR Level'].default_value = 0.6 if not V6P else 0.35
    wnz = wn.nodes.new('ShaderNodeTexNoise')
    wnz.inputs['Scale'].default_value = 1.4
    wtc = wn.nodes.new('ShaderNodeTexCoord')
    wmap = wn.nodes.new('ShaderNodeMapping')
    wmap.inputs['Scale'].default_value = (0.35, 1.0, 1.0)
    wn.links.new(wtc.outputs['Object'], wmap.inputs['Vector'])
    wn.links.new(wmap.outputs['Vector'], wnz.inputs['Vector'])
    bump = wn.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.08
    wn.links.new(wnz.outputs['Fac'], bump.inputs['Height'])
    wn.links.new(bump.outputs['Normal'], wb.inputs['Normal'])
    bm = bmesh.new()
    r = bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=600)
    mesh_from_bm(bm, wm, 'water')

    # quay wall (render only, brick-textured stone) along y = 0 for x < 6
    qm = bpy.data.materials.new('quay')
    qm.use_nodes = True
    qn = qm.node_tree
    qb = qn.nodes['Principled BSDF']
    qb.inputs['Roughness'].default_value = 0.9
    br = qn.nodes.new('ShaderNodeTexBrick')
    br.inputs['Color1'].default_value = (*srgb('#8E8C88'), 1)
    br.inputs['Color2'].default_value = (*srgb('#7A7874'), 1)
    br.inputs['Mortar'].default_value = (*srgb('#4E4C49'), 1)
    br.inputs['Scale'].default_value = 0.55
    br.inputs['Mortar Size'].default_value = 0.025
    qtc = qn.nodes.new('ShaderNodeTexCoord')
    qmp = qn.nodes.new('ShaderNodeMapping')
    qmp.inputs['Rotation'].default_value = (math.pi / 2, 0, 0)
    qn.links.new(qtc.outputs['Object'], qmp.inputs['Vector'])
    qn.links.new(qmp.outputs['Vector'], br.inputs['Vector'])
    wet = qn.nodes.new('ShaderNodeMix')
    wet.data_type = 'RGBA'
    qgeo = qn.nodes.new('ShaderNodeNewGeometry')
    qsep = qn.nodes.new('ShaderNodeSeparateXYZ')
    qn.links.new(qgeo.outputs['Position'], qsep.inputs['Vector'])
    qmr = qn.nodes.new('ShaderNodeMapRange')
    qmr.inputs['From Min'].default_value = 0.4
    qmr.inputs['From Max'].default_value = 0.9
    qn.links.new(qsep.outputs['Z'], qmr.inputs['Value'])
    wet.inputs['A'].default_value = (*srgb('#3E3C38'), 1)
    qn.links.new(qmr.outputs['Result'], wet.inputs['Factor'])
    qn.links.new(br.outputs['Color'], wet.inputs['B'])
    qn.links.new(wet.outputs['Result'], qb.inputs['Base Color'])
    bm = bmesh.new()
    rq = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((96.0, 2.0, 7.4)), verts=rq['verts'])
    bmesh.ops.translate(bm, vec=Vector((-42.0, 1.0, 0.5)), verts=rq['verts'])
    mesh_from_bm(bm, qm, 'quaywall')
    # coping on the quay edge
    cop = flat_mat('coping', '#A7A49D', 0.85)
    bm = bmesh.new()
    rq = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((96.0, 1.2, 0.35)), verts=rq['verts'])
    bmesh.ops.translate(bm, vec=Vector((-42.0, 0.5, 4.1)), verts=rq['verts'])
    mesh_from_bm(bm, cop, 'coping')
    # cobbled quay street
    road = flat_mat('road', '#6F6C68', 0.95)
    bm = bmesh.new()
    rq = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((96.0, 12.0, 0.1)), verts=rq['verts'])
    bmesh.ops.translate(bm, vec=Vector((-42.0, 7.0, 4.0)), verts=rq['verts'])
    mesh_from_bm(bm, road, 'road')

    # houses on the bank (blocky, lit windows, half-timber lines), so the set reads inside the town
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#343B47', 0.85)
    nb_roof2 = flat_mat('nb_roof2', '#6E3B30', 0.85)
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_stone = flat_mat('nb_stone', '#7E7B76', 0.9)
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 3.0)

    def neighbour(x, y, z, w, d, h, rot=0.0, roof2=False):
        bms = {k: bmesh.new() for k in ('w', 'r', 'b', 'g', 's')}

        def bxx(k, c, s):
            r = bmesh.ops.create_cube(bms[k], size=1.0)
            bmesh.ops.scale(bms[k], vec=Vector(s), verts=r['verts'])
            bmesh.ops.translate(bms[k], vec=Vector(c), verts=r['verts'])
        bxx('s', (0, 0, 2.0), (w + 0.2, d + 0.2, 4.0))
        bxx('w', (0, 0, h / 2), (w, d, h))
        bm_r = bms['r']
        v = [bm_r.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.2, h - 0.4), (w / 2 + 1, -d / 2 - 1.2, h - 0.4),
                                         (w / 2 + 1, d / 2 + 1.2, h - 0.4), (-w / 2 - 1, d / 2 + 1.2, h - 0.4),
                                         (0, -d / 2 - 1.2, h + w * 0.8), (0, d / 2 + 1.2, h + w * 0.8))]
        for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
            bm_r.faces.new([v[i] for i in f])
        for (yy, sg) in ((-d / 2, -1), (d / 2, 1)):
            for zz in (4.2, h * 0.55, h - 0.3):
                bxx('b', (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = int(w / 3.2)
            for k in range(n + 1):
                bxx('b', (-w / 2 + 0.2 + k * (w - 0.4) / n, yy + sg * 0.12, (h + 4) / 2), (0.45, 0.3, h - 4))
            for k in range(n):
                xx = -w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n
                for zz in (2.4, h * 0.55 + 2.6):
                    if rr.random() < 0.6:
                        bxx('g', (xx, yy + sg * 0.05, zz), (1.4, 0.2, 2.0))
        cx_ = rr.uniform(-w / 4, w / 4)
        bxx('s', (cx_, 0, h + w * 0.55), (1.4, 1.4, w * 0.6))
        for k, mm in (('w', nb_wall), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam), ('g', nb_win),
                      ('s', nb_stone)):
            o_ = mesh_from_bm(bms[k], mm, 'nb')
            o_.location = (x, y, z)
            o_.rotation_euler = (0, 0, rot)

    for k in range(6):
        x = -60 + k * 13.5 + rr.uniform(-1, 1)
        if V6P and k in (3, 4):  # v6: a gap behind the crane (a lane down to the quay) so it reads on the sky
            continue
        neighbour(x, 20.5 + rr.uniform(-1, 1), 4.0, 12.0, 12.0, rr.uniform(15, 20), 0, k % 2 == 0)
    for k in range(3):
        x = 22 + k * 14 + rr.uniform(-1, 1)
        neighbour(x, 24 + rr.uniform(-1, 1), terrain_h(x, 24) - 0.3, 12.0, 11.0, rr.uniform(14, 18), 0, k % 2 == 1)
    for k in range(7):
        x = -70 + k * 22 + rr.uniform(-2, 2)
        y = -72 + rr.uniform(-2, 2)
        neighbour(x, y, terrain_h(x, y) - 0.5, 12.0, 11.0, rr.uniform(14, 19), math.pi, k % 2 == 0)

    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(110):
        x = rr.uniform(-170, 170)
        y = rr.choice([rr.uniform(45, 150), rr.uniform(-150, -85)])
        bm = bmesh.new()
        h = rr.uniform(12, 22)
        z = terrain_h(max(-89, min(89, x)), max(-129, min(159, y))) - 0.5
        for k in range(3):
            ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05,
                                        depth=h * 0.42)
            bmesh.ops.translate(bm, vec=Vector((x, y, z + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh_from_bm(bm, rr.choice(pine_m), 'pine')
    peak_m = flat_mat('peak', '#56647F')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(18):
        a = math.radians(k * 20 + rr.uniform(-6, 6))
        dd = rr.uniform(420, 560)
        x, y = dd * math.sin(a), dd * math.cos(a)
        h = rr.uniform(230, 380)
        for (mm, r0, dz, cap, hh) in ((peak_m, h * 0.85, h / 2 - 30, False, h),
                                      (snow_m, h * 0.26, h - 30 - h * 0.15, True, h * 0.3)):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(bm, vec=Vector((x, y, dz)), verts=bm.verts)
            mesh_from_bm(bm, mm, 'peak')

    # street lanterns on the quay (render only)
    lamp_m = flat_mat('lamp', '#FFC070', 0.5, '#FFB050', 6.0)

    def light(kind, loc, energy, color, size=0.5, rot=None):
        ld = bpy.data.lights.new('L', kind)
        ld.energy = energy
        ld.color = color
        if kind == 'SUN':
            ld.angle = math.radians(3 if not V6P else 16)
        else:
            ld.shadow_soft_size = size
        ob = link_ren(bpy.data.objects.new('L', ld))
        ob.location = loc
        if rot:
            ob.rotation_euler = rot
        return ob

    for x in ((-50.0, -8.0, 30.0) if VAR not in ('5', '6', '7') else (-50.0, -32.0, 30.0)):
        y = 11.0
        z0 = 4.0 if x < 6 else terrain_h(x, y)
        bm = bmesh.new()
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.15, radius2=0.15, depth=7.0)
        bmesh.ops.translate(bm, vec=Vector((x, y, z0 + 3.5)), verts=r['verts'])
        mesh_from_bm(bm, MATS['metal'], 'post')
        bm = bmesh.new()
        r = bmesh.ops.create_cube(bm, size=0.6)
        bmesh.ops.translate(bm, vec=Vector((x, y, z0 + 7.3)), verts=r['verts'])
        mesh_from_bm(bm, lamp_m, 'lamp')
        light('POINT', (x, y, z0 + 7.3), 260, WARM, 0.4)

    # the mooring line from a bollard to the boat (render only: the boat floats freely in the game)
    rope_m = MATS['lina']
    if VAR == '3':
        a, b = Vector((-31.0, 0.9, 5.9)), Vector((-27.7, -4.8, 1.9))
    elif VAR == '4':
        a, b = Vector((-31.0, 0.9, 5.9)), Vector((-27.7, -3.75, 1.9))
    elif VAR == '5':
        a, b = Vector((-31.0, 0.9, 5.9)), Vector((-27.2, -6.4, 1.9))
    elif V6P:
        a, b = Vector((-23.4, 0.85, 5.05)), Vector((-21.2, -6.6, 1.35))
    elif not V2:
        a, b = Vector((-29.0, 1.0, 5.9)), Vector((-26.3, -4.3, 1.6))
    else:
        a, b = Vector((-38.2, -0.3, 5.1)), Vector((-28.4, -4.6, 1.45))
    pts = [a.lerp(b, i / 10) - Vector((0, 0, 0.9 * 4 * (i / 10) * (1 - i / 10))) for i in range(11)]
    bm = bmesh.new()
    for p0, p1 in zip(pts, pts[1:]):
        d = p1 - p0
        ret = bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=0.09, radius2=0.09, depth=d.length)
        R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ R, verts=ret['verts'])
    mesh_from_bm(bm, rope_m, 'mooring')

    light('SUN', (0, 0, 60), 1.8, (1.0, 0.667, 0.47), rot=(math.radians(76), 0, math.radians(-60)))
    light('SUN', (0, 0, 60), 1.1, (0.55, 0.62, 0.85), rot=(math.radians(35), 0, math.radians(160)))
    # the lanterns' game PointLights (Roblox: Range ~18, Brightness ~2.2)
    for name, pts in LIGHTS.items():
        par = PARENTS[name]
        for p in pts:
            light('POINT', tuple(par.matrix_world @ p), 120 if not V6P else 55, WARM, 0.25 if not V6P else 0.6)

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

    def aim(loc, target, lens):
        cam.location = loc
        d = Vector(target) - Vector(loc)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        cam_d.clip_start = 0.1
        cam_d.clip_end = 3000

    SHOTS = {
        '1': dict(loc=(24.0, -38.0, 12.0), target=(-8.0, -2.0, 2.0), lens=24),
        '2': dict(loc=(-52.0, -19.0, 9.0), target=(-14.0, 0.0, 3.5), lens=26),
        '3': dict(loc=(-4.0, -26.0, 20.0), target=(-20.0, 0.0, 4.0), lens=28),
    }
    if VAR != '1':
        SHOTS['3'] = dict(loc=(-2.0, -24.0, 17.0), target=(-20.0, 2.0, 5.0), lens=28)
    if VAR == '4':
        SHOTS['2'] = dict(loc=(-24.0, -21.0, 13.0), target=(0.0, -3.0, 1.5), lens=27)
        SHOTS['3'] = dict(loc=(-46.0, -17.0, 9.0), target=(-21.0, 0.0, 7.8), lens=26)
    if VAR == '5':
        SHOTS['1'] = dict(loc=(-4.0, -18.0, 2.4), target=(-16.0, 0.0, 9.5), lens=19)
        SHOTS['2'] = dict(loc=(-24.0, -21.0, 13.0), target=(0.0, -3.0, 1.5), lens=27)
        SHOTS['3'] = dict(loc=(2.0, 14.0, 7.5), target=(-16.0, -4.0, 9.0), lens=22)
    if V6P:
        SHOTS['1'] = dict(loc=(-26.0, -33.0, 9.0), target=(-4.0, -2.0, 6.8), lens=22)
        SHOTS['2'] = dict(loc=(-22.0, -26.0, 15.0), target=(0.0, -3.0, 1.5), lens=26)
        SHOTS['3'] = dict(loc=(-6.0, -24.0, 1.6), target=(-15.0, -3.0, 11.0), lens=24)
    if arg('--cam'):          # debug view: --cam x,y,z,tx,ty,tz,lens --render c
        c = [float(v) for v in arg('--cam').split(',')]
        SHOTS['c'] = dict(loc=tuple(c[:3]), target=tuple(c[3:6]), lens=c[6])
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
if '--breakdown' in argv:
    for n, obs in OBJS.items():
        print(n, sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name) for o in obs), reverse=True)[:30])
