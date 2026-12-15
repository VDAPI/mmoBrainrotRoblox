"""Wielka Kuznia v4 (miasto.wielka-kuznia): "the Forge under the Mountain".

v4: dark basalt-grey crag (#4E545B / #5C6168, darker ledges #30343A) with a taller broken summit of slate spires;
three Neon lava cracks (#FF7A30) run down the cliff from under the chimneys to the terrace; the iron hammer sign is
replaced by a carved rune attic and gable with a forge emblem; lava runnels in the tunnel make the portal glow;
cooler dark vault inside (#222938); no smoke anywhere. The v3 text below describes the older parts that remain.

A stepped crag of grey slate cliffs (#5C6168 / #4E545B, basalt streaks) with two ledges and a broken crest of
slate shards; three masonry chimneys with stone caps and glowing mouths rise out of it. In front: a coursed stone
facade with a voussoir arch, stepped buttresses, two iron fire baskets and the giant iron hammer sign on chains;
a narrow stone ember gutter runs from a slag tap down the cliff into a basin. The terrace is cut into a real slope
(ground falls ~7 studs to the street) with stepped retaining walls and a two-flight stair. Inside: a cave hall
(~40 x 30, grey stone walls #5E5C59) with a lava river, central pool and hanging crucible, two slanted skylight
wells with cool moonlight, and four separated master stations (podium, standing banner with emblem, own lantern).

1 stud = 1 Blender unit, Z up, front faces -Y, cliff foot z = 0, hall and terrace floor z = FLOOR (3).
Export: one mesh per material, named `kuznia_<part>__<RobloxMaterial>` (Y up GLB). Render-only helpers (terrain,
sky, pines, grass tufts, distant peaks, smoke, steam, light beams, lights) are not exported.

    python3 art/zespol/miasto/wielka-kuznia/build.py [--render 1,2,3,4] (3, 4 = interior, 9 = debug plan) [--samples 32] [--pct 100] [--no-glb]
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


RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '32'))
VERSION = arg('--version', 'v04')
EXPORT = '--no-glb' not in argv

rng = random.Random(2207)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ------------------------------------------------------------------------------------------------ materials
MATS, RBX = {}, {}


def mat(name, rbx, hexc, rough=0.85, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        p.inputs['Emission Strength'].default_value = strength
    if alpha < 1:
        p.inputs['Alpha'].default_value = alpha
        for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    m.diffuse_color = (*srgb(hexc), alpha)
    MATS[name], RBX[name] = m, rbx


# rock (STYL C: basalt #3A302A, slate #4E545B), carved stone from the palette (#5E5C59 / #8E8C88), iron #1E1E22
mat('skala', 'Basalt', '#3A302A', 0.92)
mat('skala_ciemna', 'Basalt', '#2A2421', 0.95)
mat('lupek', 'Slate', '#4E545B', 0.85)
mat('lupek_ciemny', 'Slate', '#3B4047', 0.88)
mat('skala_szara', 'Slate', '#5C6168', 0.86)
mat('polka', 'Slate', '#30343A', 0.9)
mat('sklepienie', 'Slate', '#222938', 0.92)
mat('trawa', 'Grass', '#557A45', 0.95)
mat('trawa_ciemna', 'Grass', '#3F6136', 0.95)
mat('ziemia', 'Ground', '#5F5242', 0.95)
mat('kamien', 'Slate', '#5E5C59', 0.88)
mat('kamien_jasny', 'Slate', '#8E8C88', 0.85)
mat('kamien_ciemny', 'Slate', '#454340', 0.92)
mat('posadzka', 'Slate', '#4A4744', 0.9)
mat('posadzka_ciemna', 'Slate', '#383532', 0.92)
mat('fuga', 'SmoothPlastic', '#141211', 1.0)
mat('sadza', 'Slate', '#1C1A19', 1.0)
mat('cegla', 'Brick', '#4B3A35', 0.9)
mat('zelazo', 'Metal', '#1E1E22', 0.45, 0.85)
mat('stal', 'Metal', '#9EA3AA', 0.3, 1.0)
mat('zloto', 'SmoothPlastic', '#C9A050', 0.32, 1.0)
mat('drewno', 'Wood', '#3B2A1F', 0.82)
mat('deski', 'WoodPlanks', '#2E2017', 0.88)
mat('skora', 'Fabric', '#5A3A24', 0.8)
mat('tkanina', 'Fabric', '#1E2A44', 1.0)
mat('lawa', 'Neon', '#FF7A30', 0.4, 0, '#FF6A20', 4.5)
mat('lawa_jasna', 'Neon', '#FFB347', 0.3, 0, '#FFA238', 9.0)
mat('zar', 'Neon', '#FF5A16', 0.6, 0, '#FF4A0E', 4.0)
mat('skorupa', 'CrackedLava', '#2E1A14', 0.9, 0, '#FF4A0E', 0.25)
mat('runy', 'Neon', '#FFB35C', 0.4, 0, '#FF9A3A', 3.0)
mat('woda', 'SmoothPlastic', '#17585F', 0.08)
mat('szklo', 'Glass', '#D6ECF4', 0.05, 0, None, 0, 0.25)
mat('klejnot_czerwony', 'Neon', '#D8384A', 0.15, 0, '#E0304A', 5.0)
mat('klejnot_niebieski', 'Neon', '#3F8CE0', 0.15, 0, '#3F8CE0', 5.0)
mat('klejnot_bursztyn', 'Neon', '#FFB35C', 0.15, 0, '#FFB35C', 5.0)
mat('wegiel', 'Basalt', '#141312', 0.95)
mat('ruda', 'Rock', '#6A4532', 0.9, 0.2)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}            # GEO[mat] = [verts, faces]
CTX = [Matrix()]     # transform stack (station-local frames)
SEC = ['misc']       # current section (triangle budget report)
SEC_TRIS = {}
SEC_MAT = {}


def section(name):
    SEC[0] = name


@contextmanager
def frame(M):
    CTX.append(CTX[-1] @ M)
    try:
        yield
    finally:
        CTX.pop()


def put(m, verts, faces):
    g = GEO.setdefault(m, [[], []])
    off = len(g[0])
    M = CTX[-1]
    g[0].extend(M @ Vector(v) for v in verts)
    g[1].extend([i + off for i in f] for f in faces)
    SEC_TRIS[SEC[0]] = SEC_TRIS.get(SEC[0], 0) + sum(len(f) - 2 for f in faces)
    SEC_MAT[(SEC[0], m)] = SEC_MAT.get((SEC[0], m), 0) + sum(len(f) - 2 for f in faces)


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


def box(m, loc, size, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel, segments=1, affect='EDGES',
                        profile=0.5)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def cyl(m, loc, r1, depth, segs=12, r2=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1,
                          radius2=r1 if r2 is None else r2, depth=depth)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def rock(m, loc, scale, sub=1, amp=0.22, rot=None, seed=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    s = rng.random() * 100 if seed is None else seed
    for v in bm.verts:
        v.co *= 1 + amp * noise.noise(v.co * 1.6 + Vector((s, s * 0.7, s * 0.3)))
    if rot is None:
        rot = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, 6.28))
    bmesh.ops.transform(bm, matrix=xform(loc, rot, scale), verts=bm.verts)
    put_bm(m, bm)


def prism(m, poly, y0, y1, M=None, cuts=0, amp=0.0, seed=0.0, flat_top=None):
    """Polygon in the XZ plane extruded along Y (y0..y1). Optional subdivision + noise for rock."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y0, z)) for x, z in poly]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y = y1
    if cuts:
        bmesh.ops.triangulate(bm, faces=[fc for fc in bm.faces if len(fc.verts) > 4])
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, use_grid_fill=True)
    if amp:
        for v in bm.verts:
            d = Vector((noise.noise(v.co * 0.35 + Vector((seed, 0, 0))), noise.noise(v.co * 0.35 + Vector((0, seed, 3))),
                        noise.noise(v.co * 0.35 + Vector((7, 0, seed)))))
            if flat_top is not None and v.co.z > flat_top:
                d.z *= 0.15
            v.co += d * amp
    if M is not None:
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    put_bm(m, bm)


def ring(m, loc, r_in, r_out, h, segs=20, a0=0.0, a1=2 * math.pi):
    """Annulus (or arc of one) with walls, z from loc.z to loc.z + h."""
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    n = segs if full else segs + 1
    bm = bmesh.new()
    x0, y0, z0 = loc
    rows = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / segs
        c, s = math.cos(a), math.sin(a)
        rows.append([bm.verts.new((x0 + r * c, y0 + r * s, z)) for r, z in
                     ((r_out, z0), (r_out, z0 + h), (r_in, z0 + h), (r_in, z0))])
    for i in range(segs):
        A, B = rows[i], rows[(i + 1) % n]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((A[k], B[k], B[k2], A[k2]))
    if not full:
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1][::-1])
    put_bm(m, bm)


def ribbon(m, pts, width, up=(0, 0, 1), thick=0.15):
    """Closed strip (lava streams): width across, thickness along `up` (vector or list per point)."""
    bm = bmesh.new()
    rows = []
    n = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p)
        u = Vector(up[i] if isinstance(up, list) else up)
        t = (Vector(pts[min(i + 1, n - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        side = t.cross(u).normalized() * (width[i] if isinstance(width, list) else width) / 2
        un = side.cross(t).normalized() * thick / 2
        rows.append([bm.verts.new(p - side - un), bm.verts.new(p + side - un), bm.verts.new(p + side + un),
                     bm.verts.new(p - side + un)])
    for i in range(n - 1):
        A, B = rows[i], rows[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((A[k], A[k2], B[k2], B[k]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    put_bm(m, bm)


def chain(p0, p1, link=0.7, w=0.34):
    link *= 1.3
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    n = max(2, int(d.length / link))
    rot = d.to_track_quat('Z', 'Y').to_euler()
    for i in range(n):
        c = p0 + d * ((i + 0.5) / n)
        R = rot.to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 2 * (i % 2), 4, 'Z')
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((w, w * 0.25, link * 1.3)), verts=bm.verts)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ R, verts=bm.verts)
        put_bm('zelazo', bm)


def fbm(p, oct=2):
    v, a, f = 0.0, 1.0, 1.0
    for _ in range(oct):
        v += a * noise.noise(p * f)
        a *= 0.5
        f *= 2.1
    return v


# ================================================================================================ LAYOUT
FLOOR = 3.0
C = Vector((0.0, 13.0))          # hall centre (lava pool, crucible)
HA, HB = 20.0, 15.0              # hall half-sizes (superellipse n=4)
YF = -9.2                        # outer cliff plane (portal face)
YI = C.y - HB                    # inner hall front wall (-2)
ZC = 33.0                        # cliff height before the slope recedes
ARCH_R, ARCH_SPRING = 5.0, FLOOR + 7.0
RIV0, RIV1 = 11.0, 15.0          # lava river band (y)
LAVA_Z = FLOOR - 1.0
POOL_R = 4.6
INT_ZR = [-0.8, 1.0, 3.5, 6.0, 8.0, 10.0, 12.0, 13.8, 15.4, 16.7, 17.7, 18.4]   # hall vault rings (z - FLOOR)


def front_y(z):
    return YF if z <= ZC else YF + (z - ZC) * 2.0


def ground_z(x, y):
    """Natural ground (z) around the forge: 0 at the cliff foot, falls ~0.22/stud towards the street (-Y) and a
    little to the east, with soft bumps; rises behind the mountain. Used by the exported base and the render terrain."""
    h = 0.0
    if y < YF:
        h -= (YF - y) * 0.22
    else:
        h += max(0.0, y - 30.0) * 0.12
    h -= 0.035 * x
    h += 1.0 * noise.noise(Vector((x * 0.07, y * 0.07, 3.3)))
    return h


# ---------------------------------------------------------------- loft helper (open shells with known orientation)
def loft(rings, matfn, skip=None, outward=True):
    """rings: list of point lists (same length, CCW seen from above). Quads between rings; material per face."""
    n = len(rings[0])
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for i in range(n):
            j = (i + 1) % n
            q = [A[i], A[j], B[j], B[i]]
            cen = sum((Vector(p) for p in q), Vector()) / 4
            if skip and skip(cen):
                continue
            if not outward:
                q = q[::-1]
            put(matfn(cen, k), q, [[0, 1, 2, 3]])


# ---------------------------------------------------------------- exterior mountain
# v3: a stepped crag of grey slate cliffs (#5C6168 / #4E545B, basalt #3A302A in vertical streaks), near-vertical
# walls broken by two ledges, vertical column grooves, a jagged crest of slate shards. Low ring count so the
# faces stay large and angular (no smooth mound, no horizontal colour bands).
section('gora')
SKY = [(-9.0, 7.0, -1), (9.0, 19.0, 1)]  # two slanted skylight wells (hall end, leaning outwards to the ledges)
SKY_AX = []                              # (p0 in the vault, p1 above the outer surface), filled after the vault exists
EXT_Z = [-5.0, 4.0, 11.0, 18.0, 24.0, 26.6, 27.4, 33.0, 37.0, 37.8, 43.0, 47.5]
LEDGE = {5, 8}                    # ring bands that form the ledges (26.6->27.4, 37.0->37.8)
EXT_N = 56
EXT_CY = 14.0


def ext_k(z):
    k = 1.0 - 0.0065 * (z + 5.0)
    if z > 27.0:
        k -= 0.085
    if z > 37.4:
        k -= 0.085
    if z > 43.5:
        k -= 0.13
    return k


def ext_ab(z, front=False):
    k = ext_k(z)
    return 44.0 * k, (EXT_CY - YF + 6.0) * k if front else 31.0 * k, EXT_CY


def quiet(x, z):
    """0 near the portal facade and the ember gutter (flat cliff), 1 elsewhere."""
    q = 1.0
    if z < FLOOR + 19.0:
        q = min(q, max(0.0, (abs(x) - 11.0) / 4.0))
    if 15.5 < x < 21.0 and z < ZC + 3:
        q = min(q, 0.2)
    return max(0.0, min(1.0, q))


def ext_zoff(c, s, z):
    """Skyline asymmetry: the west shoulder drops, the east-back rises (a broken massif, not a crown)."""
    return max(0.0, z - 20.0) * (0.20 * c - 0.10 * max(0.0, -c) + 0.08 * s)


def ang_cs(x, y):
    th = math.atan2(y - EXT_CY, x * 0.75)
    return math.cos(th), math.sin(th)


EXT = []
for zi, z in enumerate(EXT_Z):
    a, b, cy = ext_ab(z)
    bf = ext_ab(z, True)[1]
    row = []
    for i in range(EXT_N):
        th = 2 * math.pi * (i + 0.5) / EXT_N
        c, s = math.cos(th), math.sin(th)
        x, y = a * c, cy + (bf if s < 0 else b) * s
        p = Vector((c * 2.0, s * 2.0, z * 0.02))
        lobe = noise.noise(Vector((c * 1.1, s * 1.1, 4.4)))              # 3-4 big rock spurs
        rr = 1 + 0.17 * lobe + 0.08 * fbm(p * 1.6 + Vector((3.1, 0, 0)), 2) - (0.045 if i % 2 else 0.0)
        if zi >= 10:
            rr *= 1 + 0.12 * noise.noise(p * 3.0 + Vector((0, 0, 9.0)))
        x, y = x * rr, cy + (y - cy) * rr
        yf = front_y(z)
        if y < yf + 0.6:
            q = quiet(x, z)
            y = yf + q * (0.9 * noise.noise(Vector((x * 0.35, z * 0.11, 1.0))) + (0.7 if i % 2 else -0.3))
        zz = z
        zz += ext_zoff(c, s, z)                                           # asymmetric massif
        if zi not in (0, 5, 6, 8, 9) and zi < 11:
            zz += 0.9 * noise.noise(Vector((x * 0.21, y * 0.21, 9.0)))
        row.append((x, y, zz))
    EXT.append(row)


def ext_mat(cen, k):
    """v4: dark basalt-grey crag (#4E545B body, #5C6168 streaks), ledge bands darker, soot around the lava cracks."""
    x, y, z = cen
    if k in LEDGE:
        return 'polka'                                                    # darker ledge bands
    for path in FISSURE_PTS:                                              # scorched rock beside the lava cracks
        if min((Vector(cen) - q).length for q in path) < 3.2:
            return 'sadza'
    n = noise.noise(Vector((x * 0.11 + y * 0.07, y * 0.11 - x * 0.05, z * 0.012 + 0.5)))
    if n > 0.30:
        return 'skala_szara'
    if n < -0.30 or -0.10 < n < -0.03:
        return 'lupek_ciemny'
    return 'lupek'


def ext_skip(cen):
    x, y, z = cen
    if abs(x) < 8.5 and z < FLOOR + 15.0 and y < 0:                       # portal opening (facade covers it)
        return True
    for p0, p1 in SKY_AX:                                                 # skylight wells
        if z > 28 and seg_dist(cen, p0, p1) < 3.3:
            return True
    return False


def mountain_z(x, y):
    top = -5.0
    for z in EXT_Z:
        a, b, cy = ext_ab(z, y < EXT_CY)
        if (x / a) ** 2 + ((y - cy) / b) ** 2 <= 0.92 and y >= front_y(z) - 0.3:
            top = z + ext_zoff(*ang_cs(x, y), z)
    return top


def ceil_z(x, y):
    nx, ny = abs(x) / HA, abs(y - C.y) / HB
    n = (nx ** 4 + ny ** 4) ** 0.25
    if n >= 1:
        return FLOOR + 6.0
    return FLOOR + 6.0 + math.sqrt(1 - n * n) * (INT_ZR[-1] - 6.0)


def seg_dist(p, a, b):
    p, a, b = Vector(p), Vector(a), Vector(b)
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (a + ab * t - p).length


for (sx, sy, sd) in SKY:
    p0 = Vector((sx, sy, ceil_z(sx, sy) - 0.9))
    d = Vector((sd * 9.0, 0.0, 25.0)).normalized()
    p1 = p0.copy()
    while p1.z < mountain_z(p1.x, p1.y) + 1.4:
        p1 += d * 0.5
    SKY_AX.append((p0, p1))


# ---------------------------------------------------------------- v4: lava cracks down the crag (visible from the street)
# Each crack follows the cliff surface (bilinear on the EXT rings) from under a chimney down to the terrace.
# Spec: list of (ring index as float, ('x', front x) | ('u', column)); the front x is solved on the front half.
def col_at_x(k, xt):
    row = EXT[k]
    best = None
    for i in range(EXT_N // 2, EXT_N - 1):                                # front half (sin < 0)
        a, b = Vector(row[i]), Vector(row[i + 1])
        if (a.x - xt) * (b.x - xt) <= 0 and a.x != b.x:
            u = i + (xt - a.x) / (b.x - a.x)
            if best is None or min(a.y, b.y) < best[1]:
                best = (u, min(a.y, b.y))
    if best is None:
        raise RuntimeError("col_at_x %d %.1f: front x range %s" % (k, xt, sorted(round(p[0], 1) for p in row if p[1] < EXT_CY)[::6]))
    return best[0]


def ext_at(kf, u):
    k0 = max(0, min(len(EXT) - 2, int(math.floor(kf))))
    t = kf - k0
    i0 = int(math.floor(u)) % EXT_N
    i1 = (i0 + 1) % EXT_N
    f = u - math.floor(u)
    lo = Vector(EXT[k0][i0]).lerp(Vector(EXT[k0][i1]), f)
    hi = Vector(EXT[k0 + 1][i0]).lerp(Vector(EXT[k0 + 1][i1]), f)
    return lo.lerp(hi, t)


FISSURES = [
    # west crack: from under the west chimney, down the front-left cliff, into a slot at the cliff foot
    dict(spec=[(10.6, ('x', -12.0)), (10, ('x', -13.5)), (9, ('x', -15.0)), (8, ('x', -16.8)), (7, ('x', -15.6)),
               (6, ('x', -17.6)), (5, ('x', -18.4)), (4, ('x', -17.2)), (3, ('x', -18.6)), (2, ('x', -17.4)),
               (1, ('x', -17.8))], w=2.2, end=(-17.6, YF - 1.0, FLOOR + 0.2)),
    # east crack: from the summit chimney down the front-right cliff into the basin beside the entrance
    dict(spec=[(11.0, ('x', 5.0)), (10, ('x', 8.5)), (9, ('x', 12.0)), (8, ('x', 14.5)), (7, ('x', 16.5)),
               (6, ('x', 17.0)), (5, ('x', 18.6)), (4, ('x', 17.8)), (3, ('x', 18.8)), (2, ('x', 18.0)),
               (1, ('x', 18.4))], w=2.6, end=(18.5, YF - 1.6, FLOOR + 0.6)),
    # west flank crack: long thin vein down the shoulder to the meadow
    dict(spec=[(10.2, ('u', 33.2)), (9, ('u', 32.6)), (8, ('u', 32.9)), (7, ('u', 32.2)), (6, ('u', 31.6)),
               (5, ('u', 31.9)), (4, ('u', 31.2)), (3, ('u', 31.5)), (2, ('u', 30.9)), (1, ('u', 31.2)),
               (0.7, ('u', 31.0))], w=1.7, end=None),
]
FISSURE_PTS, FISSURE_GEO = [], []
for fs in FISSURES:
    ku = []
    for kf, (kind, val) in fs['spec']:
        u = val if kind == 'u' else col_at_x(min(len(EXT) - 1, int(round(kf))), val)
        ku.append((kf, u))
    pts, tans, wid = [], [], []
    for j in range(len(ku) - 1):
        (k0, u0), (k1, u1) = ku[j], ku[j + 1]
        for s3 in range(3):
            t = s3 / 3
            kf, u = k0 + (k1 - k0) * t, u0 + (u1 - u0) * t
            if 0 < s3:
                u += 0.18 * (1 if (j + s3) % 2 else -1)                            # kinked, not straight
            p = ext_at(kf, u)
            du = ext_at(kf, u + 0.05) - ext_at(kf, u - 0.05)
            pts.append(p)
            tans.append(du.normalized())
            wid.append(fs['w'] * (0.7 + 0.45 * abs(noise.noise(p * 0.3))) * (0.6 if j == 0 and s3 == 0 else 1.0))
    p = ext_at(*ku[-1])
    pts.append(p)
    tans.append((ext_at(ku[-1][0], ku[-1][1] + 0.05) - ext_at(ku[-1][0], ku[-1][1] - 0.05)).normalized())
    wid.append(fs['w'] * 0.8)
    FISSURE_PTS.append(pts)
    FISSURE_GEO.append((pts, tans, wid, fs['end']))
loft(EXT, ext_mat, ext_skip, outward=True)
section('lava_zewn')


def crack_strip(m, pts, tans, wid, scale, off):
    """Strip on the rock surface (one-sided, facing out of the mountain)."""
    n = len(pts)
    for i in range(n - 1):
        q = []
        for j in (i, i + 1):
            p, L = pts[j], tans[j]
            along = (pts[min(j + 1, n - 1)] - pts[max(j - 1, 0)]).normalized()
            N = L.cross(along).normalized()
            rad = Vector((p.x, p.y - EXT_CY, 0.0))
            if N.dot(rad) < 0:
                N = -N
            w = wid[j] * scale / 2
            q.append((p - L * w + N * off, p + L * w + N * off))
        quad = [q[0][0], q[0][1], q[1][1], q[1][0]]
        a, b, c = Vector(quad[0]), Vector(quad[1]), Vector(quad[2])
        fn = (b - a).cross(c - a)
        if fn.dot(Vector((quad[0].x, quad[0].y - EXT_CY, 0.0))) < 0:
            quad = quad[::-1]
        put(m, quad, [[0, 1, 2, 3]])


for pts, tans, wid, end in FISSURE_GEO:
    crack_strip('skorupa', pts, tans, wid, 1.9, 0.10)          # cooled crust lips
    crack_strip('lawa', pts, tans, wid, 1.0, 0.24)             # molten stream
    crack_strip('lawa_jasna', pts, tans, wid, 0.32, 0.34)      # hot core
    if end:                                                    # the stream pours down onto the terrace
        a = pts[-1]
        ribbon('lawa', [a + Vector((0, -0.3, 0)), Vector(end)], 1.3, up=(0, 1, 0) if a.z - end[2] > 1.0 else (0, 0, 1),
               thick=0.2)
# west crack ends in a slot at the cliff foot (glowing seam with a stone kerb, under an iron grate)
box('kamien_ciemny', (-17.6, YF - 1.0, FLOOR + 0.12), (6.4, 2.2, 0.24))
box('lawa', (-17.6, YF - 1.0, FLOOR + 0.2), (5.2, 1.1, 0.1))
box('lawa_jasna', (-17.4, YF - 1.0, FLOOR + 0.24), (3.6, 0.35, 0.06))
for k in range(5):
    box('zelazo', (-19.8 + k * 1.1, YF - 1.0, FLOOR + 0.32), (0.18, 1.6, 0.14))
# flank crack ends in a small steaming pool in the meadow
fp = FISSURE_GEO[2][0][-1]
cyl('lawa', (fp.x - 0.8, fp.y - 0.8, ground_z(fp.x - 0.8, fp.y - 0.8) + 0.05), 1.8, 0.3, segs=8)
ring('polka', (fp.x - 0.8, fp.y - 0.8, ground_z(fp.x - 0.8, fp.y - 0.8) - 0.3), 1.7, 2.5, 0.8, segs=8)
section('gora')
# crest cap (fan) under the summit chimney
top = EXT[-1]
cz_top = EXT_Z[-1] + 2.2
for i in range(EXT_N):
    j = (i + 1) % EXT_N
    put('lupek_ciemny', [top[i], top[j], (0.0, EXT_CY, cz_top)], [[0, 1, 2]])


def shard(m, base, r, h, n=5, lean=(0.0, 0.0), taper=0.35, rot=None):
    """Angular slate shard: n-gon foot, smaller twisted top (sharp crag, 4n-4 tris)."""
    rot = rng.uniform(0, 6.28) if rot is None else rot
    bm = bmesh.new()
    bx, by, bz = base
    lo, hi = [], []
    for k in range(n):
        a = rot + 2 * math.pi * k / n + rng.uniform(-0.25, 0.25)
        rk = r * rng.uniform(0.75, 1.15)
        lo.append(bm.verts.new((bx + rk * math.cos(a), by + rk * math.sin(a), bz)))
        a2 = a + rng.uniform(-0.2, 0.4)
        hi.append(bm.verts.new((bx + lean[0] * h + rk * taper * math.cos(a2), by + lean[1] * h + rk * taper * math.sin(a2),
                                bz + h * rng.uniform(0.85, 1.1))))
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((lo[k], lo[j], hi[j], hi[k]))
    put_bm(m, bm)


# crest shards: a broken skyline around the summit and on the two ledges (never in front of the facade)
for k in range(16):
    th = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / 16
    zt = EXT_Z[-2]
    a, b, cy = ext_ab(zt, math.sin(th) < 0)
    x, y = a * 0.88 * math.cos(th), cy + b * 0.88 * math.sin(th)
    y = max(y, front_y(zt) + 2.0)
    out = Vector((math.cos(th), math.sin(th) * 0.6, 0))
    if k % 3 == 1:
        continue
    shard(rng.choice(('lupek', 'skala_szara', 'lupek', 'lupek_ciemny')), (x, y, zt - 2.5 + ext_zoff(math.cos(th), math.sin(th), zt)),
          rng.uniform(2.6, 5.0), rng.uniform(7, 17), n=5, lean=(out.x * rng.uniform(0.0, 0.3), out.y * 0.2))
# v4: a taller, broken summit (three slate spires behind the summit chimney) so the crag reads as a peak
for (x, y, r, h, lx, ly, m) in ((-4.5, 21.0, 4.6, 21.0, 0.10, 0.05, 'lupek'), (5.5, 23.0, 4.0, 25.0, -0.08, 0.02, 'lupek_ciemny'),
                                (-0.5, 27.0, 5.2, 17.0, 0.0, -0.06, 'skala_szara'), (11.0, 18.0, 3.0, 12.0, -0.15, 0.0, 'lupek'),
                                (-12.0, 25.0, 3.2, 11.0, 0.2, 0.0, 'lupek_ciemny')):
    shard(m, (x, y, mountain_z(x, y) - 3.0), r, h, n=5, lean=(lx, ly), taper=0.18)
for ledge_z, kk in ((27.4, 0.80), (37.8, 0.70)):
    for k in range(18):
        th = 2 * math.pi * (k + rng.uniform(-0.35, 0.35)) / 18
        a, b, cy = ext_ab(ledge_z, math.sin(th) < 0)
        x, y = a * kk * math.cos(th) * 1.08, cy + b * kk * math.sin(th) * 1.08
        if y < front_y(ledge_z) + 2.0:
            if abs(x) < 16:
                continue
            y = front_y(ledge_z) + 2.0
        if rng.random() < 0.3:
            continue
        shard(rng.choice(('lupek', 'skala_szara', 'polka', 'lupek_ciemny')), (x, y, ledge_z - 1.2 + ext_zoff(math.cos(th), math.sin(th), ledge_z)),
              rng.uniform(2.0, 3.4), rng.uniform(4.0, 8.5), n=4 + k % 2)
# fallen blocks and talus at the cliff foot (sides of the terrace)
for (x, y, r, h) in ((-27, -11, 3.4, 5.0), (-31, -7, 2.6, 3.4), (-36, -4, 3.8, 6.5), (27.5, -11.5, 3.2, 4.4),
                     (32, -7, 3.6, 6.0), (38, -2, 2.8, 3.8), (-40, 4, 3.0, 5.0), (41, 6, 3.2, 4.6)):
    shard(rng.choice(('lupek', 'skala_szara', 'lupek_ciemny')), (x, y, ground_z(x, y) - 1.0), r, h, n=5, taper=0.5)
section('misc')

# ---------------------------------------------------------------- interior cave shell
INT_N = 72
SHAFT_R = 2.6
section('wnetrze')


def se(th):
    c, s = math.cos(th), math.sin(th)
    return (HA * math.copysign(abs(c) ** 0.5, c), HB * math.copysign(abs(s) ** 0.5, s))


INT = []
for zr in INT_ZR:
    t = max(0.0, (zr - 6.0) / (INT_ZR[-1] - 6.0))
    w = t ** 4
    sh = math.sqrt(max(0.0, 1 - t * t))
    row = []
    for i in range(INT_N):
        th = 2 * math.pi * i / INT_N
        ex, ey = se(th)
        x = (1 - w) * ex * sh + w * SHAFT_R * math.cos(th)
        y = (1 - w) * ey * sh + w * SHAFT_R * math.sin(th)
        z = FLOOR + zr
        p = Vector((x, C.y + y, z))
        amp = 0.9 * (1 - w)
        if y < 0 and abs(x) < 10.5 and zr < 16.0:
            amp *= max(0.0, (abs(x) - 8.6) / 2.0)
        d = fbm(p * 0.22 + Vector((0, 7.7, 0)), 2) * amp
        L = math.hypot(x, y) or 1
        x, y = x + x / L * d, y + y / L * d
        if amp == 0 and y < 0:
            y = -HB
        row.append((x, C.y + y, z + (0.35 * noise.noise(p * 0.3) if 0 < zr < 18 else 0)))
    INT.append(row)


def int_mat(cen, k):
    """v4: cool dark stone so the lava stays the brightest thing in the hall: blue-grey slate walls,
    a darker cold vault, soot around the flue."""
    x, y, z = cen
    n = noise.noise(Vector((x * 0.12 + 3.0, y * 0.12, z * 0.03 + 2.0)))
    if z > FLOOR + 16.8:
        return 'sadza'
    if k == 0:
        return 'kamien_ciemny'
    if z > FLOOR + 7.0:
        return 'lupek_ciemny' if n > 0.3 else 'sklepienie'
    if n > 0.35:
        return 'skala_szara'
    if n < -0.3:
        return 'lupek_ciemny'
    return 'lupek'


def int_skip(cen):
    x, y, z = cen
    if abs(x) < 6.6 and z < FLOOR + 12.8 and y < C.y - 10:
        return True
    for p0, p1 in SKY_AX:
        if z > FLOOR + 12 and seg_dist(cen, p0, p1) < 2.55:
            return True
    return False


loft(INT, int_mat, int_skip, outward=False)


# ---------------------------------------------------------------- skylights: two slanted light wells (cool moonlight)

def tube(m, p0, p1, r_in, r_out, segs=10):
    d = Vector(p1) - Vector(p0)
    R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    with frame(Matrix.Translation(Vector(p0)) @ R):
        ring(m, (0, 0, 0), r_in, r_out, d.length, segs=segs)


section('swietliki')
for p0, p1 in SKY_AX:
    tube('kamien_ciemny', p0, p1, 2.3, 2.75, segs=10)
    d = (Vector(p1) - Vector(p0)).normalized()
    tube('kamien', Vector(p0) - d * 0.4, Vector(p0) + d * 0.5, 2.25, 3.4, segs=10)            # carved collar (hall)
    tube('kamien', Vector(p1) - d * 1.6, Vector(p1) + d * 0.3, 2.3, 3.6, segs=10)             # rim on the ledge
    for k in (-1, 1):                                                                         # iron grate bars
        side = d.cross(Vector((0, 0, 1))).normalized()
        a = Vector(p1) + side * 0.9 * k - d * 0.2
        box('zelazo', a, (0.25, 0.25, 4.4), rot=d.to_track_quat('X', 'Z').to_euler())
section('misc')


# ================================================================================================ TERRACE + STAIRS
# v3: the terrace is cut into a real slope: the ground falls ~6-8 studs from the cliff foot to the street, so the
# front retaining wall grows from ~3 to ~9 studs and its courses step down with the ground; the stair runs down the
# slope in two flights with a landing; the side walls step back up towards the mountain.
section('taras')
TY0 = -24.0                      # terrace front edge
TX = 24.0                        # terrace half width
STW = 6.5                        # stair half width


def prism_yz(m, pts, x0, x1):
    """Polygon in the YZ plane extruded along X (x0..x1)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x0, y, z)) for y, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.x = x1
    put_bm(m, bm)


def course_wall(p0, p1, face_off, top=FLOOR - 0.25, ch=1.3, blk=4.2, thick=0.9):
    """Coursed masonry along p0->p1 (horizontal, xy), courses stepping down only where the ground is lower."""
    p0, p1 = Vector(p0[:2]), Vector(p1[:2])
    L = (p1 - p0).length
    t = (p1 - p0).normalized()
    nrm = Vector(face_off[:2])
    ang = math.atan2(t.y, t.x)
    c = 0
    while True:
        z0 = top - (c + 1) * ch
        if z0 < -12:
            break
        off = blk / 2 if c % 2 else 0.0
        u = -off
        any_blk = False
        while u < L:
            ua, ub = max(0.0, u), min(L, u + blk)
            if ub - ua > 0.4:
                gmin = min(ground_z(*(p0 + t * (ua + (ub - ua) * f) + nrm * 0.6)) for f in (0.0, 0.5, 1.0))
                if gmin < z0 + ch + 0.3:
                    any_blk = True
                    mid = p0 + t * ((ua + ub) / 2) + nrm * (thick / 2 - 0.05)
                    shade = rng.choices(('kamien', 'kamien_jasny', 'kamien_ciemny'), (5, 2, 2 if c > 1 else 0.2))[0]
                    box(shade, (mid.x, mid.y, z0 + ch / 2), (ub - ua - 0.14, thick, ch - 0.12), rot=(0, 0, ang))
            u += blk
        if not any_blk:
            break
        c += 1


# terrace core (hidden by the walls) + paving with grout below
box('kamien_ciemny', (0, (TY0 + YF) / 2 + 0.3, (FLOOR - 7.0) / 2), (2 * TX, YF - TY0 + 0.6, FLOOR + 7.0))
for ix in range(-12, 12):
    for iy in range(0, 8):
        x0, y0 = ix * 2.0, TY0 + iy * 2.0
        if y0 + 2 > YF + 0.4:
            continue
        m = rng.choices(('posadzka', 'posadzka_ciemna', 'kamien'), (5, 3, 1))[0]
        z = FLOOR + 0.04 + rng.uniform(-0.02, 0.03)
        put(m, [(x0 + 0.07, y0 + 0.07, z), (x0 + 1.93, y0 + 0.07, z), (x0 + 1.93, y0 + 1.93, z),
                (x0 + 0.07, y0 + 1.93, z)], [[0, 1, 2, 3]])
put('fuga', [(-TX, TY0, FLOOR + 0.005), (TX, TY0, FLOOR + 0.005), (TX, YF + 0.4, FLOOR + 0.005),
             (-TX, YF + 0.4, FLOOR + 0.005)], [[0, 1, 2, 3]])
# front retaining walls (both sides of the stair) and side walls back to the cliff, coping, buttresses
for sx in (-1, 1):
    course_wall((sx * (STW + 1.4), TY0, 0), (sx * (TX + 0.9), TY0, 0), (0, -1, 0))
    course_wall((sx * (TX + 0.9), TY0, 0), (sx * (TX + 0.9), YF + 0.5, 0), (sx, 0, 0))
    box('kamien_jasny', (sx * (STW + 1.4 + TX + 0.9) / 2, TY0 - 0.4, FLOOR + 0.15),
        (TX + 0.9 - STW - 1.4 + 0.4, 1.5, 0.45), bevel=0.08)
    box('kamien_jasny', (sx * (TX + 1.3), (TY0 + YF) / 2, FLOOR + 0.15), (1.5, YF - TY0 + 0.4, 0.45), bevel=0.08)
    for bx in (sx * 13.5, sx * 20.5, sx * (TX + 1.0)):
        g = ground_z(bx, TY0 - 1.8) - 1.0
        box('kamien', (bx, TY0 - 1.15, (g + FLOOR - 0.6) / 2), (2.0, 1.6, FLOOR - 0.6 - g))
        prism_yz('kamien_jasny', [(TY0 - 2.05, FLOOR - 0.6), (TY0 - 0.3, FLOOR - 0.6), (TY0 - 0.3, FLOOR + 0.7)],
                 bx - 1.1, bx + 1.1)                                               # sloped cap
    # parapet posts with ember bowls at the stair head
    box('kamien', (sx * (STW + 0.9), TY0 + 0.6, FLOOR + 1.6), (1.6, 1.6, 3.2), bevel=0.15)
    cyl('zelazo', (sx * (STW + 0.9), TY0 + 0.6, FLOOR + 3.6), 0.6, 0.8, segs=8, r2=1.25)
    shard('zar', (sx * (STW + 0.9), TY0 + 0.6, FLOOR + 3.8), 0.8, 1.1, n=5, taper=0.2)
# stair: two flights down the slope with a landing; each step is a solid block to the ground (stepped sides)
RISE, RUN = 0.75, 1.1
STAIR = []                       # (y_front, y_back, z_top)
y, z = TY0, FLOOR
for k in range(6):
    z -= RISE
    STAIR.append((y - RUN, y, z))
    y -= RUN
LANDING = (y - 3.4, y, z)
STAIR.append(LANDING)
y -= 3.4
while z > ground_z(0, y - RUN) + 0.35:
    z -= RISE
    STAIR.append((y - RUN, y, z))
    y -= RUN
STAIR_END = y
for (ya, yb, zt) in STAIR:
    g = min(ground_z(x, ya) for x in (-STW, 0, STW)) - 1.0
    box(rng.choice(('kamien', 'kamien', 'kamien_jasny')), (0, (ya + yb) / 2, (g + zt) / 2), (2 * STW, yb - ya + 0.02, zt - g))
    box('kamien_ciemny', (0, ya + 0.12, zt - 0.06), (2 * STW - 0.1, 0.26, 0.14))           # worn nosing shadow
for sx in (-1, 1):                                                                         # cheek walls
    x = sx * (STW + 0.7)
    top = [(TY0 + 0.4, FLOOR + 0.6)]
    for (ya, yb, zt) in STAIR:
        top.append((ya, zt + 0.6 + (RISE if (ya, yb, zt) != LANDING else 0.0)))
    top.append((STAIR_END, STAIR[-1][2] + 0.6))
    bot = [(yy, ground_z(x, yy) - 1.2) for yy, _ in top[::-1]]
    prism_yz('kamien', (top + bot)[::-1] if sx > 0 else (top + bot), x - 0.7, x + 0.7)
    for (yy, zz) in top[1:-1:3]:
        box('kamien_jasny', (x, yy, zz + 0.15), (1.7, 0.6, 0.3))
    # landing posts with ember bowls
    box('kamien', (x, LANDING[0] + 0.6, LANDING[2] + 1.6), (1.6, 1.6, 3.2), bevel=0.12)
    cyl('zelazo', (x, LANDING[0] + 0.6, LANDING[2] + 3.55), 0.55, 0.7, segs=8, r2=1.1)
    shard('zar', (x, LANDING[0] + 0.6, LANDING[2] + 3.7), 0.7, 1.0, n=5, taper=0.2)

# ground base (exported): the natural slope around the terrace and stair, grass with dirt by the path
section('teren')
GS = 4.0
for ix in range(-12, 12):
    for iy in range(-14, 0):
        x0, y0 = ix * GS, -8.0 + iy * GS
        x1, y1 = x0 + GS, y0 + GS
        if abs(x0 + GS / 2) < TX + 0.9 - GS / 2 + 0.01 and y0 >= TY0 - 0.6:
            continue
        if x1 <= STW + 1.4 and x0 >= -STW - 1.4 and y0 >= STAIR_END - 0.5:
            continue
        cx, cy = x0 + GS / 2, y0 + GS / 2
        if abs(cx) < 5 and cy < STAIR_END:
            m = 'ziemia'
        else:
            m = 'trawa_ciemna' if noise.noise(Vector((cx * 0.06, cy * 0.06, 7.0))) > 0.12 else 'trawa'
        put(m, [(x0, y0, ground_z(x0, y0) - 0.05), (x1, y0, ground_z(x1, y0) - 0.05),
                (x1, y1, ground_z(x1, y1) - 0.05), (x0, y1, ground_z(x0, y1) - 0.05)], [[0, 1, 2, 3]])
for (x, y, r, h) in ((-31, -27, 2.2, 2.6), (34, -33, 2.6, 3.0), (-15, -42, 1.6, 1.8), (17, -46, 2.0, 2.2),
                     (-38, -40, 3.0, 3.4), (12, -30, 1.4, 1.5), (-11, -31, 1.3, 1.4), (40, -20, 2.4, 3.2)):
    shard(rng.choice(('lupek', 'skala_szara', 'lupek_ciemny')), (x, y, ground_z(x, y) - 0.6), r, h, n=5, taper=0.45)
section('misc')

# ================================================================================================ PORTAL
section('fasada')
PX = 11.0                         # facade half width (v3: wider masonry front)
PT = FLOOR + 15.6                 # panel top
PY0, PY1 = YF - 1.0, YF + 0.9      # panel depth
# piers
for sx in (-1, 1):
    box('kamien', (sx * (PX + ARCH_R) / 2, (PY0 + PY1) / 2, (FLOOR + ARCH_SPRING) / 2),
        (PX - ARCH_R, PY1 - PY0, ARCH_SPRING - FLOOR))
# spandrel with arched bottom
SEG = 12
poly = [(-PX, ARCH_SPRING), (-ARCH_R, ARCH_SPRING)]
poly += [(-ARCH_R * math.cos(math.pi * k / SEG), ARCH_SPRING + ARCH_R * math.sin(math.pi * k / SEG))
         for k in range(1, SEG)]
poly += [(ARCH_R, ARCH_SPRING), (PX, ARCH_SPRING), (PX, PT), (-PX, PT)]
prism('kamien', poly[::-1], PY0, PY1)
# voussoirs (klince), bigger keystone
NV = 11
for k in range(NV):
    a0, a1 = math.pi * k / NV, math.pi * (k + 1) / NV
    key = k == NV // 2
    ro = ARCH_R + (2.4 if key else 1.6)
    pts = [(-ARCH_R * math.cos(a), ARCH_SPRING + ARCH_R * math.sin(a)) for a in (a0, a1)]
    pts += [(-ro * math.cos(a), ARCH_SPRING + ro * math.sin(a)) for a in (a1, a0)]
    gap = 0.05
    m = 'kamien_jasny' if (k % 2 == 0 or key) else 'kamien'
    prism(m, pts[::-1] if pts[0][0] > pts[1][0] else pts, PY0 - 0.6, PY0 + 0.3 - gap)
# jamb pilasters + impost blocks + plinths
for sx in (-1, 1):
    box('kamien_jasny', (sx * (ARCH_R + 0.8), PY0 - 0.35, (FLOOR + ARCH_SPRING) / 2), (1.6, 0.9, ARCH_SPRING - FLOOR))
    box('kamien_jasny', (sx * (ARCH_R + 0.9), PY0 - 0.45, ARCH_SPRING - 0.3), (2.2, 1.3, 0.6), bevel=0.08)
    box('kamien_ciemny', (sx * (ARCH_R + 0.9), PY0 - 0.5, FLOOR + 0.5), (2.4, 1.4, 1.0), bevel=0.1)
# cornice with corbels and a rune frieze
box('kamien_jasny', (0, PY0 - 0.35, PT - 0.3), (2 * PX + 4.6, 1.8, 0.7), bevel=0.1)
for i in range(11):
    x = -10.0 + i * 2.0
    box('kamien', (x, PY0 - 0.55, PT - 1.05), (0.7, 1.0, 0.8))
box('kamien_ciemny', (0, PY0 - 0.1, ARCH_SPRING + ARCH_R + 2.75), (2 * PX - 1.0, 0.4, 1.1))
for i in range(13):
    x = -6.6 + i * 1.1
    if abs(x) < 1.6:
        continue
    h = 0.7 if i % 3 else 0.5
    box('runy', (x, PY0 - 0.33, ARCH_SPRING + ARCH_R + 2.75), (0.16, 0.06, h), rot=(0, 0.35 * (-1) ** i, 0))
    if i % 2:
        box('runy', (x + 0.25, PY0 - 0.33, ARCH_SPRING + ARCH_R + 2.75 + 0.15), (0.4, 0.06, 0.12))
# ashlar joints on the facade (course lines + staggered head joints, flat dark strips)
zc, c = FLOOR + 1.5, 0
while zc < PT - 1.2:
    dz = zc - ARCH_SPRING
    w = ARCH_R + 1.7 if dz < 0 else (math.sqrt(max(0.0, (ARCH_R + 1.7) ** 2 - dz * dz)) if dz < ARCH_R + 1.7 else 0.0)
    for sx in (-1, 1):
        xa, xb = (w, PX) if sx > 0 else (-PX, -w)
        if xb - xa > 0.3:
            put('fuga', [(xa, PY0 - 0.02, zc), (xb, PY0 - 0.02, zc), (xb, PY0 - 0.02, zc + 0.1), (xa, PY0 - 0.02, zc + 0.1)],
                [[0, 1, 2, 3]])
    for k in range(-5, 6):
        x = k * 2.2 + (1.1 if c % 2 else 0.0)
        if w + 0.2 < abs(x) < PX - 0.2:
            put('fuga', [(x, PY0 - 0.02, zc + 0.1), (x + 0.1, PY0 - 0.02, zc + 0.1), (x + 0.1, PY0 - 0.02, zc + 1.4),
                         (x, PY0 - 0.02, zc + 1.4)], [[0, 1, 2, 3]])
    zc += 1.5
    c += 1
# stepped buttresses with sloped set-offs, and two iron fire baskets on stands in front of them
for sx in (-1, 1):
    bx = sx * (PX + 1.5)
    box('kamien_ciemny', (bx, PY0 - 1.3, FLOOR + 0.5), (3.8, 4.8, 1.0))                           # plinth
    box('kamien', (bx, PY0 - 1.0, FLOOR + 4.6), (3.3, 4.0, 7.6))                                  # lower stage
    prism_yz('kamien_jasny', [(PY0 - 3.05, FLOOR + 8.4), (PY0 + 1.0, FLOOR + 8.4), (PY0 + 1.0, FLOOR + 10.4),
                              (PY0 - 1.6, FLOOR + 9.0)], bx - 1.75, bx + 1.75)                     # set-off
    box('kamien', (bx, PY0 - 0.2, (FLOOR + 8.4 + PT + 1.6) / 2), (2.7, 2.6, PT + 1.6 - FLOOR - 8.4))   # upper stage
    prism_yz('kamien_jasny', [(PY0 - 1.65, PT + 1.6), (PY0 + 1.2, PT + 1.6), (PY0 + 1.2, PT + 3.4)],
             bx - 1.45, bx + 1.45)                                                                  # sloped cap
    box('sadza', (bx, PY0 - 3.02, FLOOR + 6.2), (2.2, 0.06, 3.2))                                  # soot over the fire
    for zz in (FLOOR + 2.6, FLOOR + 5.4):
        put('fuga', [(bx - 1.65, PY0 - 3.03, zz), (bx + 1.65, PY0 - 3.03, zz), (bx + 1.65, PY0 - 3.03, zz + 0.1),
                     (bx - 1.65, PY0 - 3.03, zz + 0.1)], [[0, 1, 2, 3]])
    fb = Vector((bx, PY0 - 4.7))                                                                   # fire basket
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.5
        box('zelazo', (fb.x + 0.7 * math.cos(a), fb.y + 0.7 * math.sin(a), FLOOR + 1.7), (0.22, 0.22, 3.6),
            rot=(0.18 * math.sin(a), -0.18 * math.cos(a), 0))
    cyl('zelazo', (fb.x, fb.y, FLOOR + 3.9), 0.7, 0.5, segs=8, r2=1.0)
    ring('zelazo', (fb.x, fb.y, FLOOR + 4.1), 1.35, 1.55, 1.3, segs=8)
    for k in range(8):
        a = 2 * math.pi * k / 8
        box('zelazo', (fb.x + 1.5 * math.cos(a), fb.y + 1.5 * math.sin(a), FLOOR + 5.0), (0.16, 0.16, 0.9))
    shard('zar', (fb.x, fb.y, FLOOR + 4.3), 1.25, 1.0, n=6, taper=0.6)
    shard('lawa', (fb.x - 0.2, fb.y + 0.1, FLOOR + 4.8), 0.8, 2.6, n=4, taper=0.1)
    shard('lawa_jasna', (fb.x + 0.35, fb.y - 0.2, FLOOR + 4.9), 0.5, 1.8, n=4, taper=0.1)
# soot breath above the arch
box('sadza', (0, PY0 - 0.62, ARCH_SPRING + 1.0), (2 * ARCH_R - 1.0, 0.04, 1.6))
# ---- tunnel (outer panel back -> hall)
TL0, TL1 = PY1 - 0.2, YI + 0.6
for sx in (-1, 1):
    box('kamien', (sx * (ARCH_R + 0.8), (TL0 + TL1) / 2, (FLOOR + ARCH_SPRING) / 2), (1.6, TL1 - TL0, ARCH_SPRING - FLOOR))
    box('kamien_ciemny', (sx * (ARCH_R + 0.2), (TL0 + TL1) / 2, FLOOR + 0.4), (0.4, TL1 - TL0, 0.8))
    # v4: lava runnels along the tunnel floor: the portal glows orange from inside
    box('kamien_ciemny', (sx * 3.4, (TL0 - 1.0 + YI + 0.5) / 2, FLOOR + 0.1), (1.2, YI + 1.5 - TL0, 0.2))
    box('lawa', (sx * 3.4, (TL0 - 1.0 + YI + 0.5) / 2, FLOOR + 0.18), (0.7, YI + 1.4 - TL0, 0.1))
    box('lawa_jasna', (sx * 3.4, (TL0 - 1.0 + YI + 0.5) / 2, FLOOR + 0.22), (0.22, YI + 1.3 - TL0, 0.06))
    box('runy', (sx * (ARCH_R - 0.02), (TL0 + TL1) / 2, ARCH_SPRING - 0.4), (0.06, TL1 - TL0 - 1.0, 0.18))  # glowing rune band
vault = [(-ARCH_R * math.cos(math.pi * k / SEG), ARCH_SPRING + ARCH_R * math.sin(math.pi * k / SEG)) for k in range(SEG + 1)]
vault += [(-(ARCH_R + 1.4) * math.cos(math.pi * k / SEG), ARCH_SPRING + (ARCH_R + 1.4) * math.sin(math.pi * k / SEG))
          for k in range(SEG, -1, -1)]
prism('kamien_ciemny', vault[::-1], TL0, TL1)
for yy in (TL0 + 2.2, TL1 - 2.2):                                        # transverse ribs
    rib = [(-(ARCH_R - 0.4) * math.cos(math.pi * k / SEG), ARCH_SPRING + (ARCH_R - 0.4) * math.sin(math.pi * k / SEG))
           for k in range(SEG + 1)]
    rib += [(-ARCH_R * math.cos(math.pi * k / SEG), ARCH_SPRING + ARCH_R * math.sin(math.pi * k / SEG))
            for k in range(SEG, -1, -1)]
    prism('kamien', rib[::-1], yy - 0.5, yy + 0.5)
    for sx in (-1, 1):
        box('kamien', (sx * (ARCH_R - 0.2), yy, (FLOOR + ARCH_SPRING) / 2), (0.4, 1.0, ARCH_SPRING - FLOOR))
# tunnel floor flags
for ix in range(-2, 3):
    for k in range(4):
        y0 = TL0 - 1.0 + k * 2.0
        x0 = ix * 2.0 - 1.0
        if x0 < -ARCH_R or x0 + 2 > ARCH_R + 0.01:
            continue
        z = FLOOR + 0.04 + rng.uniform(-0.02, 0.03)
        put(rng.choice(('posadzka', 'posadzka_ciemna')), [(x0 + 0.07, y0 + 0.07, z), (x0 + 1.93, y0 + 0.07, z),
                                                          (x0 + 1.93, y0 + 1.93, z), (x0 + 0.07, y0 + 1.93, z)],
            [[0, 1, 2, 3]])
put('fuga', [(-ARCH_R, TL0 - 1.0, FLOOR + 0.005), (ARCH_R, TL0 - 1.0, FLOOR + 0.005), (ARCH_R, YI + 0.5, FLOOR + 0.005),
             (-ARCH_R, YI + 0.5, FLOOR + 0.005)], [[0, 1, 2, 3]])
# open doors (iron-banded planks) against the tunnel walls
for sx in (-1, 1):
    x = sx * (ARCH_R - 0.75)
    for k in range(5):
        box('deski', (x, TL0 + 0.6 + k * 0.9, FLOOR + 3.6), (0.3, 0.86, 7.0))
    for z in (FLOOR + 1.2, FLOOR + 3.8, FLOOR + 6.4):
        box('zelazo', (x - sx * 0.2, TL0 + 2.4, z), (0.08, 4.6, 0.35))
        for k in (0, 3):
            box('zelazo', (x - sx * 0.25, TL0 + 0.7 + k * 1.15, z), (0.12, 0.22, 0.22))
    box('zelazo', (x - sx * 0.3, TL0 + 4.2, FLOOR + 3.6), (0.15, 0.6, 0.6))            # ring pull
# ---- inner portal frame (hall side)
IP0 = YI - 0.3
for sx in (-1, 1):
    box('kamien', (sx * (PX + ARCH_R) / 2, IP0 + 0.4, (FLOOR + ARCH_SPRING) / 2), (PX - ARCH_R, 1.4, ARCH_SPRING - FLOOR))
prism('kamien', [(x, z) for x, z in poly][::-1], IP0 - 0.3, IP0 + 1.1)
for k in range(NV):
    a0, a1 = math.pi * k / NV, math.pi * (k + 1) / NV
    key = k == NV // 2
    ro = ARCH_R + (2.0 if key else 1.3)
    pts = [(-ARCH_R * math.cos(a), ARCH_SPRING + ARCH_R * math.sin(a)) for a in (a0, a1)]
    pts += [(-ro * math.cos(a), ARCH_SPRING + ro * math.sin(a)) for a in (a1, a0)]
    prism('kamien_jasny' if k % 2 == 0 or key else 'kamien_ciemny', pts, IP0 + 1.0, IP0 + 1.6)

section('mlot')
# ================================================================================================ RUNE LINTEL (v4)
# v4: the hanging iron hammer read as a black crate. Now a massive carved stone attic + gable over the cornice:
# a dark panel with a row of glowing runes, a raking cornice, and in the tympanum a round forge emblem
# (two crossed hammers over an anvil, glowing ring) - stone reads as part of the masonry, the glow as the forge.
AT0, AT1 = PT + 0.05, PT + 3.2                    # attic
GT = AT1 + 6.4                                    # gable apex
AW = PX + 1.2
AY = PY0 - 0.65                                   # attic front face
box('kamien', (0, AY + 1.0, (AT0 + AT1) / 2), (2 * AW, 2.0, AT1 - AT0))
box('kamien_ciemny', (0, AY - 0.03, (AT0 + AT1) / 2), (2 * AW - 2.6, 0.08, 1.9))           # rune panel
for i in range(19):
    x = -9.0 + i * 1.0
    if abs(x) < 0.6:
        continue
    h = 1.15 if i % 3 else 0.8
    box('runy', (x, AY - 0.1, (AT0 + AT1) / 2), (0.2, 0.06, h), rot=(0, 0.4 * (-1) ** i, 0))
    if i % 3 == 1:
        box('runy', (x + 0.22, AY - 0.1, (AT0 + AT1) / 2 + 0.3 * (-1) ** (i // 2)), (0.5, 0.06, 0.16))
for sx in (-1, 1):                                                                          # attic end blocks
    box('kamien_jasny', (sx * (AW - 0.6), AY + 0.9, (AT0 + AT1) / 2), (1.6, 2.4, AT1 - AT0 + 0.3))
box('kamien_jasny', (0, AY + 0.9, AT1 + 0.2), (2 * AW + 0.6, 2.4, 0.4))        # attic cornice
prism('kamien', [(-AW + 0.4, AT1 + 0.4), (AW - 0.4, AT1 + 0.4), (0.0, GT)][::-1], AY + 0.2, AY + 2.2)   # gable
ang = math.atan2(GT - AT1, AW)
L = math.hypot(GT - AT1, AW) + 0.8
for sx in (-1, 1):                                                                          # raking cornice
    box('kamien_jasny', (sx * AW / 2, AY + 0.6, (AT1 + GT) / 2 + 0.55), (L, 1.4, 0.7), rot=(0, sx * ang, 0))
box('kamien_jasny', (0, AY + 0.6, GT + 0.9), (1.6, 1.6, 1.4))                   # apex block
box('sadza', (0, AY + 0.18, GT - 1.6), (3.2, 0.05, 2.0))                                    # soot from the forge
EM = Vector((0, AY + 0.15, AT1 + 2.6))                                                      # forge emblem
with frame(xform(EM, (math.pi / 2, 0, 0))):
    cyl('kamien_ciemny', (0, 0, 0), 2.3, 0.3, segs=14)
    ring('runy', (0, 0, -0.05), 2.3, 2.6, 0.3, segs=14)
for sx in (-1, 1):
    with frame(xform((EM.x, EM.y - 0.25, EM.z + 0.2), (0, sx * 0.75, 0))):
        box('drewno', (0, 0, -0.3), (0.32, 0.22, 3.2))
        box('zelazo', (0, 0, 1.45), (1.5, 0.34, 0.75))
box('zelazo', (EM.x, EM.y - 0.3, EM.z - 1.15), (2.0, 0.3, 0.5))                             # anvil top
box('zelazo', (EM.x, EM.y - 0.3, EM.z - 1.6), (0.8, 0.3, 0.5))
box('lawa', (EM.x, EM.y - 0.47, EM.z - 0.9), (1.4, 0.04, 0.12))                             # hot bar on the anvil

# ================================================================================================ BASIN (v4)
# v4: the masonry slag tap and stone chute are gone (they read as a lamp post); the east lava crack in the cliff
# now pours straight into the basin beside the entrance.
section('rynna')
GX = 18.0
NICHE = Vector((18.5, YF - 4.6, FLOOR))
# the basin (niecka) beside the entrance + overflow into a crack at the cliff foot
ring('kamien_ciemny', (NICHE.x, NICHE.y, FLOOR - 0.6), 3.0, 4.0, 1.5, segs=16)
for k in range(8):
    a = 2 * math.pi * k / 8 + 0.2
    box('kamien', (NICHE.x + 3.5 * math.cos(a), NICHE.y + 3.5 * math.sin(a), FLOOR + 0.95), (1.2, 1.6, 0.35),
        rot=(0, 0, a))
cyl('lawa', (NICHE.x, NICHE.y, FLOOR + 0.35), 3.05, 0.2, segs=16)
cyl('lawa_jasna', (NICHE.x - 0.4, NICHE.y + 0.8, FLOOR + 0.47), 1.4, 0.06, segs=10)
for k in range(4):
    a = rng.uniform(0, 6.28)
    r = rng.uniform(1.5, 2.4)
    prism('skorupa', [(-0.5, -0.35), (0.6, -0.4), (0.7, 0.3), (-0.3, 0.45)], -0.05, 0.05,
          M=xform((NICHE.x + r * math.cos(a), NICHE.y + r * math.sin(a), FLOOR + 0.48), (math.pi / 2, 0, a)))
ribbon('lawa', [(NICHE.x + 3.4, NICHE.y + 1.4, FLOOR + 0.12), (NICHE.x + 4.2, NICHE.y + 2.8, FLOOR + 0.1),
                (22.6, YF - 0.8, FLOOR + 0.1)], 0.8, up=(0, 0, 1), thick=0.12)
shard('polka', (23.2, YF + 0.2, FLOOR - 0.4), 1.8, 2.4, n=5, taper=0.5)
box('lawa_jasna', (22.6, YF - 0.3, FLOOR + 0.5), (1.0, 0.1, 0.9))                # glowing crack

# ================================================================================================ CHIMNEYS (v3)
# three masonry chimneys with stone caps rising out of the crest, embers glowing in their mouths
section('kominy')
SMOKE_AT, GLOW_AT = [], []
SZ0 = FLOOR + 17.6
CHIMNEYS = [(0.0, C.y, 5.6, 14.0, 0.0), (-15.5, 20.0, 4.2, 10.5, 0.25), (15.0, 24.5, 4.0, 9.5, -0.3)]
for ci, (cx, cy, w, H, rz) in enumerate(CHIMNEYS):
    zb = (EXT_Z[-1] + 1.2) if ci == 0 else mountain_z(cx, cy) - 0.5
    if ci == 0:
        ring('kamien_ciemny', (cx, cy, SZ0), SHAFT_R - 0.1, 3.2, zb - SZ0 + 1.0, segs=12)    # flue from the hall vault
        ring('zar', (cx, cy, SZ0 + 6.0), SHAFT_R - 0.25, SHAFT_R - 0.12, 2.0, segs=12)
    with frame(xform((cx, cy, zb), (0, 0, rz))):
        box('kamien_ciemny', (0, 0, -1.0), (w + 1.6, w + 1.6, 4.0))                         # footing in the rock
        h1 = H * 0.55
        box('kamien', (0, 0, h1 / 2 + 1.0), (w, w, h1))
        box('kamien_jasny', (0, 0, h1 + 1.2), (w + 0.5, w + 0.5, 0.5))                      # string course
        h2 = H - h1 - 1.6
        box('cegla', (0, 0, h1 + 1.45 + h2 / 2), (w - 0.5, w - 0.5, h2))
        for zz in (h1 + 1.45 + h2 * 0.33, h1 + 1.45 + h2 * 0.72):
            box('zelazo', (0, 0, zz), (w - 0.3, w - 0.3, 0.3))                               # iron bands
        zc = 1.0 + 1.5
        while zc < h1 + 0.6:                                                                # course lines
            for k in range(4):
                R = Matrix.Rotation(k * math.pi / 2, 4, 'Z')
                with frame(R):
                    put('fuga', [(-w / 2, -w / 2 - 0.02, zc), (w / 2, -w / 2 - 0.02, zc), (w / 2, -w / 2 - 0.02, zc + 0.09),
                                 (-w / 2, -w / 2 - 0.02, zc + 0.09)], [[0, 1, 2, 3]])
            zc += 1.5
        zt = H + 0.0
        box('kamien_jasny', (0, 0, zt), (w + 1.0, w + 1.0, 0.5))                            # cap slab
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('kamien', (sx * (w / 2 - 0.1), sy * (w / 2 - 0.1), zt + 1.0), (0.8, 0.8, 1.6))   # cap piers
        box('zar', (0, 0, zt + 0.75), (w - 1.3, w - 1.3, 1.1))                               # embers in the mouth
        box('lawa_jasna', (0, 0, zt + 1.35), (w - 1.9, w - 1.9, 0.08))
        prism('kamien_jasny', [(-(w / 2 + 0.6), 0), (w / 2 + 0.6, 0), (0.0, 1.3)], -(w / 2 + 0.6), w / 2 + 0.6,
              M=xform((0, 0, zt + 1.8)))                                                    # gabled stone hood
        box('sadza', (0, 0, zt + 1.86), (w + 1.25, w + 1.25, 0.12))
    SMOKE_AT.append((cx, cy, zb + H + 3.6))
    GLOW_AT.append((cx, cy, zb + H + 0.8))
section('misc')

section('hala')
# ================================================================================================ HALL FLOOR + LAVA
APRON = 7.6


def floor_cell(x0, y0, s=2.0):
    corners = [(x0, y0), (x0 + s, y0), (x0, y0 + s), (x0 + s, y0 + s)]
    cy = y0 + s / 2
    if RIV0 - 0.01 < cy < RIV1 + 0.01:
        return False
    if min(math.hypot(x - C.x, y - C.y) for x, y in corners) < POOL_R + 0.1:
        return False
    return True


for ix in range(-11, 11):
    for iy in range(0, 16):
        x0, y0 = ix * 2.0 - 1.0 + 1.0, -3.0 + iy * 2.0
        x0 = ix * 2.0
        if not floor_cell(x0, y0):
            continue
        cx, cy = x0 + 1, y0 + 1
        sooty = noise.noise(Vector((cx * 0.15, cy * 0.15, 4.0)))
        m = 'sadza' if sooty > 0.45 else rng.choices(('posadzka', 'posadzka_ciemna'), (3, 2))[0]
        z = FLOOR + 0.04 + rng.uniform(-0.03, 0.03)
        put(m, [(x0 + 0.08, y0 + 0.08, z), (x0 + 1.92, y0 + 0.08, z), (x0 + 1.92, y0 + 1.92, z),
                (x0 + 0.08, y0 + 1.92, z)], [[0, 1, 2, 3]])
        if math.hypot(cx - C.x, cy - C.y) < 9.5:
            put('fuga', [(x0, y0, FLOOR), (x0 + 2, y0, FLOOR), (x0 + 2, y0 + 2, FLOOR), (x0, y0 + 2, FLOOR)],
                [[0, 1, 2, 3]])
for (ya, yb) in ((-3.0, 3.0), (23.0, 29.0)):
    put('fuga', [(-22, ya, FLOOR), (22, ya, FLOOR), (22, yb, FLOOR), (-22, yb, FLOOR)], [[0, 1, 2, 3]])
for (ya, yb) in ((3.0, RIV0), (RIV1, 23.0)):
    for (xa, xb) in ((-22.0, -10.0), (10.0, 22.0)):
        put('fuga', [(xa, ya, FLOOR), (xb, ya, FLOOR), (xb, yb, FLOOR), (xa, yb, FLOOR)], [[0, 1, 2, 3]])
# river: lava surface, banks, curbs, crust plates, hot streaks
put('lawa', [(-22, RIV0, LAVA_Z), (22, RIV0, LAVA_Z), (22, RIV1, LAVA_Z), (-22, RIV1, LAVA_Z)], [[0, 1, 2, 3]])
for (y, sgn) in ((RIV0, 1), (RIV1, -1)):
    for xs in (-1, 1):
        xa, xb = xs * 21.5, xs * math.sqrt(POOL_R ** 2 - 4.0)
        put('kamien_ciemny', [(min(xa, xb), y, LAVA_Z - 0.2), (max(xa, xb), y, LAVA_Z - 0.2), (max(xa, xb), y, FLOOR),
                              (min(xa, xb), y, FLOOR)][::sgn if sgn > 0 else -1] if sgn > 0 else
            [(min(xa, xb), y, FLOOR), (max(xa, xb), y, FLOOR), (max(xa, xb), y, LAVA_Z - 0.2),
             (min(xa, xb), y, LAVA_Z - 0.2)], [[0, 1, 2, 3]])
        n = 7
        L = abs(xb - xa) - APRON + POOL_R
        for i in range(n):
            x = xs * (APRON + 0.2 + (i + 0.5) * (21.0 - APRON) / n)
            box(rng.choice(('kamien', 'kamien_jasny', 'kamien')), (x, y - sgn * 0.45, FLOOR + 0.2),
                ((21.0 - APRON) / n - 0.12, 0.9, 0.42))
for k in range(16):
    x = rng.uniform(-19.5, 19.5)
    if abs(x) < POOL_R + 0.6:
        continue
    y = rng.uniform(RIV0 + 0.6, RIV1 - 0.6)
    s = rng.uniform(0.5, 1.1)
    poly = [(s * math.cos(a) * rng.uniform(0.7, 1.2), s * 0.7 * math.sin(a) * rng.uniform(0.7, 1.2))
            for a in [i * 2 * math.pi / 6 for i in range(6)]]
    prism('skorupa', poly, -0.06, 0.06, M=xform((x, y, LAVA_Z + 0.07), (math.pi / 2, 0, rng.uniform(-0.4, 0.4))))
for k in range(9):
    x = rng.uniform(-19, 19)
    if abs(x) < POOL_R + 1:
        continue
    box('lawa_jasna', (x, rng.uniform(RIV0 + 0.8, RIV1 - 0.8), LAVA_Z + 0.04), (rng.uniform(2.0, 4.0), 0.22, 0.04),
        rot=(0, 0, rng.uniform(-0.12, 0.12)))
# west lavafall: fissure in the wall feeding the river; east: river sinks into a glowing crack
WX = -19.6
ribbon('lawa', [(WX - 1.0, 13.0, FLOOR + 10.5), (WX + 0.1, 13.0, FLOOR + 9.6), (WX + 0.4, 13.0, FLOOR + 6.0),
                (WX + 0.6, 13.0, FLOOR + 1.5), (WX + 1.8, 13.0, LAVA_Z + 0.1)], [1.2, 1.8, 2.4, 3.0, 3.6],
       up=[(1, 0, 0.2), (1, 0, 0), (1, 0, 0), (1, 0, 0.3), (0, 0, 1)], thick=0.3)
ribbon('lawa_jasna', [(WX + 0.35, 12.7, FLOOR + 9.0), (WX + 0.65, 12.7, FLOOR + 5.0), (WX + 0.85, 12.7, FLOOR + 1.6)],
       0.45, up=(1, 0, 0), thick=0.15)
for (dz, dy, L, rot) in ((10.5, -1.2, 3.0, 0.5), (11.0, 1.4, 2.6, -0.6), (12.6, 0.2, 2.2, 0.1)):   # glowing cracks
    box('lawa', (WX - 0.4, 13.0 + dy, FLOOR + dz), (0.3, 0.22, L), rot=(rot, 0, 0))
for (x, y, z, s) in ((WX - 0.2, 10.8, FLOOR + 1.2, 1.8), (WX - 0.2, 15.4, FLOOR + 1.0, 1.6), (WX + 0.2, 13, FLOOR + 11.6, 1.6)):
    rock('skala_ciemna', (x, y, z), (s, s, s * 0.8), sub=1, amp=0.3)
EX = 19.6
prism('skala_ciemna', [(-3.2, -1.2), (3.2, -1.2), (2.8, 1.6), (1.4, 2.8), (-1.6, 2.6), (-2.9, 1.4)], -1.6, 1.6,
      M=xform((EX, C.y, FLOOR), (0, 0, math.pi / 2)), cuts=1, amp=0.25, seed=1.3)
box('lawa_jasna', (EX - 1.75, C.y, LAVA_Z + 0.9), (0.1, 3.4, 1.8))      # hot glow inside the crack
# central pool, rim with river gaps, apron
cyl('lawa', (C.x, C.y, LAVA_Z + 0.02), POOL_R, 0.06, segs=24)
cyl('lawa_jasna', (C.x, C.y, LAVA_Z + 0.08), 2.6, 0.04, segs=16)
for side in (0, 1):
    base = 0 if side == 0 else math.pi
    gin, gout = math.asin(2.0 / POOL_R), math.asin(2.0 / 5.8)
    a0, a1 = base + gin, base + math.pi - gin
    ring('kamien_ciemny', (C.x, C.y, LAVA_Z - 0.2), POOL_R, 5.8, FLOOR + 0.9 - LAVA_Z + 0.2, segs=10, a0=a0, a1=a1)
    ring('kamien', (C.x, C.y, FLOOR + 0.9), POOL_R - 0.15, 6.0, 0.3, segs=10, a0=a0 + 0.04, a1=a1 - 0.04)
    ga = math.asin(2.0 / APRON)
    ring('kamien_ciemny', (C.x, C.y, FLOOR - 0.1), 5.7, APRON, 0.18, segs=10, a0=base + gout, a1=base + math.pi - gout)
# glowing rune ring set in the apron
for k in range(16):
    a = 2 * math.pi * (k + 0.5) / 16
    if abs(math.sin(a)) * 6.7 < 2.3:
        continue
    box('runy', (C.x + 6.7 * math.cos(a), C.y + 6.7 * math.sin(a), FLOOR + 0.09), (0.18, 0.7, 0.04), rot=(0, 0, a))

# ---------------------------------------------------------------- hanging crucible (central kadz)
CZ = FLOOR + 5.2
cyl('zelazo', (C.x, C.y, CZ + 1.3), 1.5, 2.6, segs=16, r2=2.4)
ring('zelazo', (C.x, C.y, CZ + 2.45), 2.3, 2.7, 0.4, segs=16)
cyl('lawa_jasna', (C.x, C.y, CZ + 2.5), 2.25, 0.08, segs=16)
prism('zelazo', [(0, 0), (1.6, 0.3), (1.6, 0.7), (0, 0.9)], -0.45, 0.45, M=xform((C.x + 2.3, C.y, CZ + 1.9)))   # spout
ribbon('lawa_jasna', [(C.x + 3.85, C.y, CZ + 2.15), (C.x + 4.0, C.y, CZ + 1.4), (C.x + 4.0, C.y, LAVA_Z + 0.1)],
       [0.4, 0.3, 0.45], up=(1, 0, 0), thick=0.25)
ring('zelazo', (C.x, C.y, CZ + 1.15), 2.85, 3.1, 0.35, segs=16)         # gimbal ring
for a in (math.pi / 2, -math.pi / 2):
    box('zelazo', (C.x + 2.6 * math.cos(a), C.y + 2.6 * math.sin(a), CZ + 1.3), (0.5, 0.9, 0.5))
HOOK = Vector((C.x, C.y, FLOOR + 14.5))
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    chain((C.x + 2.95 * math.cos(a), C.y + 2.95 * math.sin(a), CZ + 1.4), HOOK, link=0.8, w=0.36)
cyl('zelazo', HOOK, 0.55, 0.6, segs=8)
chain(HOOK + Vector((0, 0, 0.3)), (C.x, C.y, FLOOR + 17.2), link=0.8, w=0.42)
box('zelazo', (C.x, C.y, FLOOR + 17.4), (7.0, 0.8, 0.8))                # beam across the shaft

# ---------------------------------------------------------------- bridges (two stone humps)
BR = []
for bx in (-12.8, 12.8):
    BR.append(bx)
    n = 8
    ys = [RIV0 - 1.6 + i * (RIV1 - RIV0 + 3.2) / n for i in range(n + 1)]
    for i in range(n):
        ya, yb = ys[i], ys[i + 1]
        t = ((ya + yb) / 2 - C.y) / ((RIV1 - RIV0 + 3.2) / 2)
        z = FLOOR + 0.9 * (1 - t * t)
        box(rng.choice(('kamien', 'kamien_jasny')), (bx, (ya + yb) / 2, z - 0.3), (3.2, yb - ya + 0.05, 0.6))
        for sx in (-1, 1):
            box('kamien_ciemny', (bx + sx * 1.75, (ya + yb) / 2, z + 0.25), (0.45, yb - ya - 0.04, 0.9))
    arch = [(RIV0 - 0.6, LAVA_Z), (RIV1 + 0.6, LAVA_Z)]
    arc = [(C.y + 2.6 * math.cos(math.pi * k / 8), LAVA_Z + 0.2 + 1.3 * math.sin(math.pi * k / 8)) for k in range(9)]
    side = [(RIV1 + 0.6, LAVA_Z), (RIV1 + 0.6, FLOOR + 0.5)] + [(y, FLOOR + 0.5) for y in ()] + \
           [(RIV0 - 0.6, FLOOR + 0.5), (RIV0 - 0.6, LAVA_Z)] + arc[::-1][::-1]
    # arched spandrel under the deck (y,z) -> extruded across x
    pts = [(RIV0 - 0.6, LAVA_Z - 0.1)] + [(C.y - 2.6 * math.cos(math.pi * k / 8), LAVA_Z + 0.4 + 1.2 * math.sin(math.pi * k / 8))
                                          for k in range(9)] + [(RIV1 + 0.6, LAVA_Z - 0.1), (RIV1 + 0.6, FLOOR + 0.1),
                                                                (C.y, FLOOR + 0.6), (RIV0 - 0.6, FLOOR + 0.1)]
    bm = bmesh.new()
    vs = [bm.verts.new((bx - 1.5, y, z)) for y, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.x = bx + 1.5
    put_bm('kamien_ciemny', bm)

# ================================================================================================ PILLARS
PILLARS = [(-15.6, 5.2), (15.6, 5.2), (-15.4, 21.2), (15.4, 21.2), (-6.5, 26.0), (6.5, 26.0)]
for (px, py) in PILLARS:
    top = ceil_z(px, py) + 1.2
    box('kamien_ciemny', (px, py, FLOOR + 0.5), (3.6, 3.6, 1.0), rot=(0, 0, rng.uniform(0, 1)))
    for k in range(5):
        a = 2 * math.pi * k / 5 + rng.uniform(-0.3, 0.3)
        d = 0.0 if k == 0 else 0.95
        a2 = rng.uniform(0, 1)
        r = rng.uniform(0.6, 0.85) if k else 1.0
        x, y = px + d * math.cos(a) * (1 if k else 0), py + d * math.sin(a) * (1 if k else 0)
        zt = top if k == 0 else rng.uniform(top - 3.5, top)
        cyl(rng.choice(('polka', 'polka', 'lupek_ciemny')), (x, y, (FLOOR + 0.8 + zt) / 2), r, zt - FLOOR - 0.8, segs=6,
            rot=(0, 0, a2))
        if k and zt < top - 0.3:
            cyl('skala_ciemna', (x, y, zt + 0.12), r * 0.9, 0.25, segs=6, rot=(0, 0, a2))
    rock('sklepienie', (px, py, top - 1.6), (3.0, 3.0, 2.2), sub=1, amp=0.25)   # capital merging into the vault
    box('zelazo', (px, py, FLOOR + 6.0), (2.9, 2.9, 0.3), rot=(0, 0, 0.3))  # iron band
# ember cages on chains
CAGES = [(-6.0, 2.5), (6.0, 2.5), (-6.5, 22.5), (6.5, 22.5)]
for (x, y) in CAGES:
    z = FLOOR + 7.6
    chain((x, y, z + 1.2), (x, y, ceil_z(x, y) + 0.5), link=1.5, w=0.34)
    cyl('zelazo', (x, y, z), 0.5, 0.3, segs=8, r2=0.9)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        box('zelazo', (x + 0.75 * math.cos(a), y + 0.75 * math.sin(a), z + 0.65), (0.12, 0.12, 1.1))
    shard('zar', (x, y, z + 0.15), 0.6, 0.8, n=5, taper=0.3)
# braziers at the bridge heads
BRAZ = []
for bx in BR:
    for by in (RIV0 - 2.6, RIV1 + 2.6):
        x = bx + math.copysign(2.4, bx)
        BRAZ.append((x, by))
        for k in range(3):
            a = k * 2 * math.pi / 3
            box('zelazo', (x + 0.45 * math.cos(a), by + 0.45 * math.sin(a), FLOOR + 1.0), (0.14, 0.14, 2.1),
                rot=(0.25 * math.sin(a), -0.25 * math.cos(a), 0))
        cyl('zelazo', (x, by, FLOOR + 2.2), 0.45, 0.5, segs=10, r2=0.85)
        shard('zar', (x, by, FLOOR + 2.4), 0.75, 0.7, n=5, taper=0.3)
# lava veins on the walls (heat everywhere)
for (x, y, z, L, rx, rz) in ((-18.6, 4.0, 9.5, 4.0, 0.3, 0.0), (-17.8, 22.5, 10.0, 3.4, -0.4, 0.0),
                            (18.7, 6.0, 10.5, 3.6, -0.2, 0.0), (18.0, 20.0, 8.6, 4.4, 0.5, 0.0),
                            (-9.0, 27.6, 9.5, 3.0, 0, 0.4), (10.0, 27.4, 11.0, 3.2, 0, -0.5)):
    rot = (rx, 0, 0) if abs(x) > 15 else (0, rz, 0)
    sz = (0.25, 0.26, L) if abs(x) > 15 else (0.26, 0.25, L)
    box('lawa', (x, y, FLOOR + z), sz, rot=rot)
    box('lawa', (x, y + (0.6 if abs(x) > 15 else 0), FLOOR + z - L * 0.4), sz[:2] + (L * 0.4,),
        rot=(rot[0] + 0.7, 0, rot[2] - 0.6))

section('stanowiska')
# ================================================================================================ STATIONS
NPC = {}


def station_frame(npc):
    p = Vector(npc)
    f = (C - p).normalized()
    ang = math.atan2(f.y, f.x) - math.pi / 2       # local +Y -> towards the pool
    return xform((p.x, p.y, FLOOR + DAIS_H), (0, 0, ang)), ang


DAIS_H = 0.5                     # station podium height: NPC feet at FLOOR + DAIS_H


def dais(r=4.0, emblem='hammer'):
    """v3: a clearly separate station: two-step octagonal podium, a standing banner with the master's emblem
    behind the NPC and an own lantern on an iron post."""
    cyl('kamien_ciemny', (0, 1.4, -DAIS_H - 0.05), r + 0.6, 0.32, segs=8, rot=(0, 0, math.pi / 8))
    cyl('kamien', (0, 1.4, -DAIS_H / 2 + 0.02), r, DAIS_H - 0.04, segs=8, rot=(0, 0, math.pi / 8))
    ring('kamien_jasny', (0, 1.4, -0.06), r - 0.35, r + 0.05, 0.1, segs=8, a0=math.pi / 8, a1=math.pi / 8 + 2 * math.pi)
    # banner on two iron poles behind the NPC (faces the pool, +Y)
    by = -2.5
    for sx in (-1, 1):
        box('zelazo', (sx * 1.85, by, 3.6), (0.24, 0.24, 7.2))
        box('zelazo', (sx * 1.85, by, 7.35), (0.4, 0.4, 0.4))
    box('zelazo', (0, by, 6.9), (4.2, 0.2, 0.2))
    prism('tkanina', [(-1.55, 6.75), (1.55, 6.75), (1.55, 1.9), (0, 1.1), (-1.55, 1.9)][::-1], by - 0.05, by + 0.05)
    box('zloto', (0, by + 0.08, 6.35), (3.1, 0.04, 0.18))
    e, y = 4.2, by + 0.09
    if emblem == 'hammer':
        box('zloto', (0, y, e + 0.8), (1.6, 0.05, 0.7))
        box('zloto', (0, y, e - 0.4), (0.3, 0.05, 2.0))
    elif emblem == 'sword':
        box('zloto', (0, y, e + 0.3), (0.3, 0.05, 2.6))
        box('zloto', (0, y, e - 0.9), (1.2, 0.05, 0.2))
    elif emblem == 'shield':
        prism('zloto', [(-0.8, e + 0.9), (0.8, e + 0.9), (0.8, e - 0.1), (0, e - 1.0), (-0.8, e - 0.1)][::-1], y - 0.02, y + 0.02)
    else:
        cyl('zloto', (0, y, e), 0.9, 0.04, segs=8, rot=(math.pi / 2, 0, 0))
        cyl('tkanina', (0, y + 0.03, e), 0.55, 0.04, segs=8, rot=(math.pi / 2, 0, 0))
    # own lantern on a bent iron post at the podium edge
    lx, ly = 3.0, -0.6
    box('zelazo', (lx, ly, 2.6), (0.26, 0.26, 5.2))
    box('zelazo', (lx - 0.55, ly, 5.15), (1.3, 0.2, 0.2))
    box('zelazo', (lx - 1.1, ly, 4.75), (0.1, 0.1, 0.6))
    box('zelazo', (lx - 1.1, ly, 4.4), (0.75, 0.75, 0.12))
    box('runy', (lx - 1.1, ly, 3.95), (0.52, 0.52, 0.8))
    box('zelazo', (lx - 1.1, ly, 3.5), (0.75, 0.75, 0.12))
    LAMPS.append(CTX[-1] @ Vector((lx - 1.1, ly, 3.95)))


LAMPS = []


ST = {'ulepszacz': (-10.5, 3.6), 'mistrz_oreza': (10.5, 3.6), 'zbrojmistrzyni': (-10.5, 22.4), 'jubiler': (10.5, 22.4)}
ST_ANG = {}

# ---- (1) upgrader / smith: rune anvil, free 3x3 at the NPC spot, furnace, bellows, quench vat
M, ang = station_frame(ST['ulepszacz'])
ST_ANG['ulepszacz'] = ang
with frame(M):
    dais(emblem='hammer')
    ring('runy', (0, 2.6, 0.31), 2.9, 3.1, 0.03, segs=24)
    ax, ay = 0.0, 3.0
    box('kamien_ciemny', (ax, ay, 0.95), (3.6, 2.6, 1.3), bevel=0.15)                   # stone block
    box('zelazo', (ax, ay, 2.05), (2.4, 1.5, 0.9), bevel=0.08)
    box('zelazo', (ax, ay, 2.85), (1.3, 1.0, 0.8))
    box('zelazo', (ax, ay, 3.55), (3.8, 1.6, 0.65), bevel=0.1)
    box('stal', (ax, ay, 3.89), (3.6, 1.4, 0.04))
    cyl('zelazo', (ax + 2.5, ay, 3.62), 0.7, 2.0, segs=8, r2=0.05, rot=(0, math.pi / 2, 0))
    box('zelazo', (ax - 2.3, ay, 3.55), (0.9, 1.3, 0.5))
    for k in range(5):
        box('runy', (ax - 1.4 + k * 0.7, ay + 0.82, 3.55), (0.14, 0.05, 0.42), rot=(0, 0.35 * (-1) ** k, 0))
        box('runy', (ax - 1.4 + k * 0.7, ay + 1.32, 0.95 + 0.15 * (-1) ** k), (0.14, 0.05, 0.6),
            rot=(0, 0.3 * (-1) ** k, 0))
    box('stal', (ax + 0.4, ay + 0.1, 4.0), (2.6, 0.32, 0.08))                           # blade being forged
    box('zar', (ax + 1.2, ay + 0.1, 4.02), (1.0, 0.3, 0.09))                            # glowing part
    box('zelazo', (ax - 1.6, ay - 0.5, 4.0), (1.1, 0.12, 0.12), rot=(0, 0, 0.3))         # tongs
    # tool rack behind-left, hammers
    for k in range(3):
        box('drewno', (-3.4, -0.4 + k * 0.5, 1.4), (0.2, 0.2, 2.6), rot=(0.2, 0, 0))
        box('zelazo', (-3.4, -0.15 + k * 0.5, 2.6), (0.6, 0.4, 0.4), rot=(0.2, 0, 0))
NPC['ulepszacz'] = ST['ulepszacz']
# furnace against the front-left wall, bellows, quench vat with steam
FU = Vector((-16.2, 0.4))
box('cegla', (FU.x, FU.y, FLOOR + 2.0), (4.4, 3.4, 4.0), rot=(0, 0, -0.55), bevel=0.15)
box('kamien_ciemny', (FU.x, FU.y, FLOOR + 4.3), (4.9, 3.9, 0.6), rot=(0, 0, -0.55), bevel=0.1)
cyl('cegla', (FU.x, FU.y, FLOOR + 5.9), 1.7, 2.6, segs=8, r2=1.0, rot=(0, 0, 0.3))
cyl('kamien_ciemny', (FU.x - 0.6, FU.y - 0.6, FLOOR + 10.0), 0.8, 6.0, segs=8, r2=0.75)   # flue into the rock
mouth = Matrix.Translation((FU.x, FU.y, FLOOR)) @ Matrix.Rotation(-0.55, 4, 'Z')
with frame(mouth):
    box('lawa_jasna', (0.3, 1.72, 1.9), (2.0, 0.06, 1.3))
    box('zar', (0.3, 1.6, 1.15), (2.4, 0.4, 0.2))
    prism('kamien_jasny', [(-0.9, 2.5), (1.5, 2.5), (1.3, 2.9), (0.3, 3.2), (-0.7, 2.9)], 1.66, 1.82)
    for k in range(3):
        box('deski', (2.9, 0.4 + k * 0.05, 0.9 + k * 0.05), (1.4, 2.2 - k * 0.4, 0.12))  # bellows
    box('skora', (2.9, 0.4, 1.3), (1.2, 1.9, 0.7))
QV = Vector((-13.4, -0.4))
cyl('drewno', (QV.x, QV.y, FLOOR + 1.1), 1.4, 2.2, segs=12, r2=1.55)
for z in (0.4, 1.8):
    ring('zelazo', (QV.x, QV.y, FLOOR + z), 1.45 + z * 0.07, 1.6 + z * 0.07, 0.22, segs=12)
cyl('woda', (QV.x, QV.y, FLOOR + 2.15), 1.45, 0.08, segs=12)
# coal heap and bucket near the furnace
rock('wegiel', (-18.0, 4.8, FLOOR + 0.3), (2.2, 1.8, 1.0), sub=1, amp=0.35)
rock('wegiel', (-17.2, 6.4, FLOOR + 0.2), (1.4, 1.2, 0.7), sub=1, amp=0.35)
cyl('zelazo', (-15.6, 7.0, FLOOR + 0.5), 0.55, 1.0, segs=8, r2=0.65)
rock('wegiel', (-15.6, 7.0, FLOOR + 1.0), (0.55, 0.55, 0.25), sub=1, amp=0.3)

# ---- (2) weaponmaster: grindstone, weapon racks against the front-right wall
M, ang = station_frame(ST['mistrz_oreza'])
ST_ANG['mistrz_oreza'] = ang
with frame(M):
    dais(emblem='sword')
    gx, gy = 0.6, 3.0
    for sx in (-1, 1):
        box('drewno', (gx + sx * 0.75, gy, 1.2), (0.3, 1.8, 2.0))
    box('drewno', (gx, gy, 0.35), (1.9, 2.2, 0.4))
    cyl('kamien_jasny', (gx, gy, 2.3), 1.3, 0.55, segs=16, rot=(0, math.pi / 2, 0))
    cyl('zelazo', (gx, gy, 2.3), 0.15, 2.2, segs=6, rot=(0, math.pi / 2, 0))
    box('zelazo', (gx + 1.3, gy, 2.3), (0.15, 0.15, 0.9))                         # crank
    box('zar', (gx, gy + 1.15, 1.6), (0.5, 0.1, 0.1), rot=(0.6, 0, 0))            # sparks streak
    cyl('drewno', (gx - 2.2, gy - 0.6, 0.6), 0.6, 1.2, segs=8)                    # water trough bucket
    cyl('woda', (gx - 2.2, gy - 0.6, 1.22), 0.52, 0.05, segs=8)
NPC['mistrz_oreza'] = ST['mistrz_oreza']


def sword(x, y, z, rot=0.0, L=3.6):
    box('stal', (x, y, z + L * 0.32), (0.36, 0.08, L * 0.62), rot=(0, rot, 0))
    box('zloto', (x, y, z - 0.05), (1.1, 0.2, 0.18), rot=(0, rot, 0))
    box('skora', (x, y, z - 0.6), (0.2, 0.2, 0.9), rot=(0, rot, 0))
    box('zloto', (x, y, z - 1.1), (0.3, 0.3, 0.25), rot=(0, rot, 0))


def axe(x, y, z):
    box('drewno', (x, y, z), (0.22, 0.22, 3.6))
    prism('stal', [(-0.2, 0.0), (1.4, -0.6), (1.4, 0.8), (-0.2, 0.5)], -0.07, 0.07, M=xform((x, y, z + 1.1)))


RK = Vector((14.2, -0.6))
with frame(xform((RK.x, RK.y, FLOOR), (0, 0, -0.1))):
    box('deski', (0, 0, 0.3), (7.6, 1.4, 0.6))
    box('deski', (0, 0.3, 4.4), (7.6, 0.4, 0.35))
    for k in range(4):
        box('drewno', (-3.6 + k * 2.4, 0.3, 2.4), (0.35, 0.4, 4.2))
    for k in range(4):
        sword(-3.0 + k * 0.9, 0.0, 2.2, rot=0.05 * (-1) ** k)
    axe(1.0, 0.0, 2.2)
    axe(2.1, 0.0, 2.2)
    for k in range(3):
        box('drewno', (3.2 + k * 0.3, -0.1, 3.0), (0.14, 0.14, 5.6), rot=(0.06, 0.03 * k, 0))
        prism('stal', [(-0.2, 0), (0.2, 0), (0, 0.9)], -0.04, 0.04, M=xform((3.2 + k * 0.3 + 0.08 * k, 0.07, 5.75)))
# sword display: blades stuck in a whetstone block by the pool side
for k in range(3):
    sword(16.5 + k * 0.5, 7.6 + k * 0.15, FLOOR + 1.9, rot=0.15 * (k - 1))
box('kamien_ciemny', (17.0, 7.75, FLOOR + 0.5), (2.4, 1.4, 1.0), bevel=0.1)

# ---- (3) armouress: work bench with a breastplate, mannequins in armour, shield rack
M, ang = station_frame(ST['zbrojmistrzyni'])
ST_ANG['zbrojmistrzyni'] = ang
with frame(M):
    dais(emblem='shield')
    box('drewno', (0, 3.0, 1.6), (3.6, 1.6, 0.25), bevel=0.05)
    for sx in (-1, 1):
        box('deski', (sx * 1.5, 3.0, 0.75), (0.3, 1.4, 1.5))
    cyl('stal', (-0.4, 3.0, 2.0), 0.8, 0.6, segs=10, r2=0.6, rot=(math.pi / 2, 0, 0))   # breastplate
    cyl('stal', (1.1, 3.1, 2.05), 0.45, 0.7, segs=10, r2=0.38)                          # helm
    box('zelazo', (0.6, 2.5, 1.8), (0.9, 0.12, 0.12))                                   # hammer
NPC['zbrojmistrzyni'] = ST['zbrojmistrzyni']


def mannequin(x, y, rot, color='stal', crest=None):
    with frame(xform((x, y, FLOOR), (0, 0, rot))):
        box('deski', (0, 0, 0.15), (1.5, 1.5, 0.3))
        box('drewno', (0, 0, 1.5), (0.22, 0.22, 2.6))
        cyl(color, (0, 0, 3.8), 0.95, 2.4, segs=10, r2=1.2)
        cyl(color, (0, 0, 2.4), 1.1, 0.8, segs=10, r2=0.9)
        for sx in (-1, 1):
            rock(color, (sx * 1.3, 0, 4.85), (0.85, 0.7, 0.55), sub=0, amp=0.0, rot=(0, 0, 0))
        cyl(color, (0, 0, 5.75), 0.6, 1.1, segs=10, r2=0.52)
        box('sadza', (0, 0.58, 5.85), (0.75, 0.06, 0.14))
        box('tkanina', (0, -0.9, 3.3), (1.8, 0.1, 3.2))                     # cape
        if crest:
            box(crest, (0, 0, 6.5), (0.16, 1.1, 0.45))


for (x, y, c, cr) in ((-14.2, 25.3, 'stal', None), (-10.5, 26.6, 'zelazo', 'zloto'), (-17.2, 22.6, 'stal', 'tkanina')):
    a = math.atan2(C.y - y, C.x - x) - math.pi / 2
    mannequin(x, y, a, c, cr)
with frame(xform((-17.6, 17.6, FLOOR), (0, 0, -1.25))):                 # shield rack
    box('deski', (0, 0, 0.25), (5.2, 1.2, 0.5))
    for sx in (-1, 1):
        box('drewno', (sx * 2.4, 0.2, 2.2), (0.35, 0.35, 4.0))
    box('drewno', (0, 0.2, 4.0), (5.2, 0.3, 0.3))
    for k, face in enumerate(('tkanina', 'zelazo', 'stal')):
        x = -1.6 + k * 1.6
        cyl(face, (x, -0.05, 2.6), 0.8 if k != 1 else 0.7, 0.18, segs=12, rot=(math.pi / 2, 0, 0))
        ring('zelazo', (0, 0, 0), 0.0, 0.0, 0.0, segs=3) if False else None
        cyl('zloto', (x, -0.2, 2.6), 0.22, 0.14, segs=8, rot=(math.pi / 2, 0, 0))
        if face == 'tkanina':
            box('zloto', (x, -0.17, 2.6), (0.12, 0.05, 1.3))

# ---- (4) jeweller: table with loupe and caskets, glass gem case
M, ang = station_frame(ST['jubiler'])
ST_ANG['jubiler'] = ang
with frame(M):
    dais(emblem='gem')
    box('drewno', (0, 3.0, 2.3), (3.6, 1.8, 0.2), bevel=0.05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('deski', (sx * 1.55, 3.0 + sy * 0.7, 1.1), (0.22, 0.22, 2.2))
    box('skora', (0, 3.0, 2.42), (2.0, 1.1, 0.04))
    box('zloto', (-1.3, 3.4, 2.9), (0.1, 0.1, 1.0))
    box('zloto', (-1.0, 3.4, 3.4), (0.7, 0.08, 0.08))
    ring('zloto', (-0.6, 3.4, 3.3), 0.25, 0.33, 0.05, segs=10)
    for k, (gm, x) in enumerate((('klejnot_czerwony', -0.3), ('klejnot_bursztyn', 0.2), ('klejnot_niebieski', 0.6))):
        rock(gm, (x, 2.9 + 0.1 * k, 2.55), (0.16, 0.16, 0.13), sub=0, amp=0.0)
    box('deski', (1.2, 2.8, 2.6), (0.8, 0.6, 0.45))                              # casket
    box('zloto', (1.2, 2.8, 2.85), (0.84, 0.64, 0.06))
    cyl('zelazo', (-0.9, 2.6, 2.6), 0.28, 0.45, segs=8)                          # tiny crucible
    cyl('lawa_jasna', (-0.9, 2.6, 2.84), 0.22, 0.03, segs=8)
NPC['jubiler'] = ST['jubiler']
GC = Vector((15.6, 24.0))
with frame(xform((GC.x, GC.y, FLOOR), (0, 0, math.atan2(C.y - GC.y, C.x - GC.x) - math.pi / 2))):
    box('deski', (0, 0, 1.2), (4.0, 1.6, 2.4), bevel=0.06)
    box('zloto', (0, 0, 2.45), (4.1, 1.7, 0.1))
    box('szklo', (0, 0, 3.6), (3.8, 1.4, 2.2))
    for sx in (-1, 1):
        box('zloto', (sx * 1.95, 0, 3.6), (0.12, 1.5, 2.3))
    box('deski', (0, 0, 4.8), (4.1, 1.7, 0.2))
    box('deski', (0, 0, 3.4), (3.7, 1.3, 0.08))
    gems = ('klejnot_czerwony', 'klejnot_niebieski', 'klejnot_bursztyn')
    for k in range(9):
        z = 2.75 if k < 5 else 3.6
        x = -1.5 + (k % 5) * 0.75 if k < 5 else -1.2 + (k - 5) * 0.8
        rock('deski', (x, 0, z - 0.1), (0.22, 0.22, 0.12), sub=0, amp=0.0)
        rock(gems[k % 3], (x, 0, z + 0.12), (0.2, 0.2, 0.24), sub=0, amp=0.1)
# ore crates and ingot stacks
for (x, y, r, ore) in ((-17.5, 9.0, 0.3, True), (17.6, 9.6, -0.2, True), (18.0, 17.0, 0.5, False),
                       (-6.0, 27.2, 0.1, True)):
    with frame(xform((x, y, FLOOR), (0, 0, r))):
        box('deski', (0, 0, 0.75), (2.2, 1.6, 1.5), bevel=0.05)
        for sx in (-1, 1):
            box('zelazo', (sx * 1.0, 0, 0.75), (0.12, 1.65, 1.55))
        if ore:
            for k in range(4):
                rock('ruda', (rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4), 1.55), (0.45, 0.4, 0.35), sub=0, amp=0.2)
        else:
            for k in range(3):
                for j in range(2):
                    box('zloto' if (k + j) % 3 == 0 else 'stal', (-0.6 + k * 0.6, -0.3 + j * 0.6, 1.62),
                        (0.45, 0.25, 0.22))
# outside props: ore cart load, coal, crates and the ingot pile by the terrace
for (x, y, r) in ((-18.8, -17.0, 0.2), (-21.0, -19.6, -0.3)):
    with frame(xform((x, y, FLOOR), (0, 0, r))):
        box('deski', (0, 0, 0.75), (2.2, 1.6, 1.5), bevel=0.05)
        for sx in (-1, 1):
            box('zelazo', (sx * 1.0, 0, 0.75), (0.12, 1.65, 1.55))
        for k in range(3):
            rock('ruda', (rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4), 1.55), (0.45, 0.4, 0.35), sub=0, amp=0.2)
rock('wegiel', (-20.5, -12.8, FLOOR + 0.4), (2.4, 2.0, 1.2), sub=1, amp=0.35)
for k in range(4):
    for j in range(3 - k // 2):
        box('stal' if (k + j) % 2 else 'zelazo', (-16.2 + j * 0.7, -21.0, FLOOR + 0.2 + k * 0.28), (0.55, 1.6, 0.26),
            rot=(0, 0, (k % 2) * math.pi / 2))

# ================================================================================================ BUILD OBJECTS
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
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


tris, total = {}, 0
for m, vf in GEO.items():
    ob = make_obj('kuznia_%s__%s' % (m, RBX[m]), m, vf)
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris[ob.name] = n
    total += n
ALL = list(col_exp.objects)
print('TRIS total', total)
print('SECTIONS', {k: v for k, v in sorted(SEC_TRIS.items(), key=lambda kv: -kv[1])})
print('EXTERIOR (gora+lava_zewn+kominy+fasada+mlot+rynna)', sum(SEC_TRIS.get(k, 0) for k in ('gora', 'lava_zewn', 'kominy', 'fasada', 'mlot', 'rynna')))
for k, v in sorted(tris.items(), key=lambda kv: -kv[1]):
    print('  %-34s %6d' % (k, v))
print("FISSURES top->mid->bottom", [(tuple(round(c, 1) for c in f[len(f) // 2])) for f in FISSURE_PTS], [(tuple(round(c, 1) for c in f[0]), tuple(round(c, 1) for c in f[-1])) for f in FISSURE_PTS])
print('NPC', {k: (round(v[0], 2), round(v[1], 2), FLOOR, round(math.degrees(ST_ANG[k]), 1)) for k, v in NPC.items()})
print('SMOKE', SMOKE_AT)
print('OBJECTS', len(ALL))

if EXPORT:
    for o in bpy.data.objects:
        o.select_set(o in ALL)
    out = os.path.join(HERE, VERSION + '.glb')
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
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.volume_bounces = 0
    sc.cycles.transparent_max_bounces = 4
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '2'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX' if '--agx' in argv else 'Standard'
    try:
        sc.view_settings.look = 'Medium High Contrast'
    except Exception:
        pass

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

    # ---- terrain: the exported slope continued into hills, road from the stair foot (render only)
    def terrain_h(x, y):
        hill = fbm(Vector((x * 0.012, y * 0.012, 2.0)), 3) * 14 + 6
        fall = min(1.0, max(0.0, (math.hypot(x / 1.3, y + 25) - 42) / 60))
        dist_road = abs(x) if y < STAIR_END else 99
        if dist_road < 10:
            fall *= dist_road / 10
        return ground_z(x, y) + max(0.0, hill) * fall

    N, S = 90, 4.0
    bm = bmesh.new()
    grid = {}
    for i in range(N + 1):
        for j in range(N + 1):
            x, y = (i - N / 2) * S, (j - N / 2) * S - 20
            h = 0.0
            grid[i, j] = bm.verts.new((x, y, terrain_h(x, y) - 0.15))
    for i in range(N):
        for j in range(N):
            bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    me = bpy.data.meshes.new('terrain')
    bm.to_mesh(me)
    bm.free()
    tm = bpy.data.materials.new('terrain')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.97
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.04
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (*srgb('#3F6136'), 1)
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (*srgb('#5C6168'), 1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    # road (abs(x) < 7 in front of the stairs) -> cobble colour
    absx = nt.nodes.new('ShaderNodeMath')
    absx.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs['X'], absx.inputs[0])
    road = nt.nodes.new('ShaderNodeMath')
    road.operation = 'LESS_THAN'
    road.inputs[1].default_value = 7.0
    nt.links.new(absx.outputs[0], road.inputs[0])
    front = nt.nodes.new('ShaderNodeMath')
    front.operation = 'LESS_THAN'
    front.inputs[1].default_value = STAIR_END + 0.5
    nt.links.new(sep.outputs['Y'], front.inputs[0])
    both = nt.nodes.new('ShaderNodeMath')
    both.operation = 'MULTIPLY'
    nt.links.new(road.outputs[0], both.inputs[0])
    nt.links.new(front.outputs[0], both.inputs[1])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(both.outputs[0], mix.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], mix.inputs[6])
    mix.inputs[7].default_value = (*srgb('#7E7B76'), 1)
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    me.materials.append(tm)
    link_ren(bpy.data.objects.new('terrain', me))

    # ---- pines on the lower slopes and around (render only)
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    trunk_m = flat_mat('trunk', '#3B2A1F')

    def pine(x, y, z, h):
        bm = bmesh.new()
        for k in range(3):
            r = h * (0.32 - k * 0.07)
            cz = z + h * (0.25 + k * 0.22)
            ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=r, radius2=0.05, depth=h * 0.4)
            bmesh.ops.translate(bm, vec=Vector((x, y, cz)), verts=ret['verts'])
        me = bpy.data.meshes.new('pine')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(rng.choice(pine_m))
        link_ren(bpy.data.objects.new('pine', me))

    for _ in range(70):
        x, y = rng.uniform(-110, 110), rng.uniform(-100, 90)
        if abs(x) < 40 and y > -45:
            continue
        if abs(x) < 34 and y < -30:
            continue
        pine(x, y, terrain_h(x, y) - 0.5, rng.uniform(9, 16))
    for (x, y) in ((-33, -20), (-38, -12), (35, -21), (39, -14), (-36, 4), (37, 2), (-30, 20), (31, 24)):
        pine(x, y, ground_z(x, y) - 0.3, rng.uniform(9, 13))

    # ---- tall grass tufts on the slopes (render only; in game Terrain.Decoration / tuft props)
    grass_ms = [flat_mat('grass%d' % i, c, 0.9) for i, c in enumerate(('#557A45', '#6A8F52', '#3F6136'))]
    gbm = [bmesh.new() for _ in grass_ms]
    placed = 0
    while placed < 900:
        x, y = rng.uniform(-60, 60), rng.uniform(-75, -6)
        if abs(x) < TX + 2.0 and y > TY0 - 2.5:
            continue
        if abs(x) < STW + 2.5 and y > STAIR_END - 1.0:
            continue
        if abs(x) < 7.5 and y < STAIR_END:
            continue
        if y > -10 and abs(x) < 44:
            continue
        if noise.noise(Vector((x * 0.08, y * 0.08, 5.0))) < -0.25:
            continue
        placed += 1
        z = terrain_h(x, y) - 0.2
        b = gbm[rng.randrange(3)]
        hgt = rng.uniform(1.0, 2.2)
        for k in range(5):
            a = rng.uniform(0, 6.28)
            ox, oy = rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35)
            lean = rng.uniform(0.2, 0.6)
            v0 = b.verts.new((x + ox - 0.12 * math.cos(a), y + oy - 0.12 * math.sin(a), z))
            v1 = b.verts.new((x + ox + 0.12 * math.cos(a), y + oy + 0.12 * math.sin(a), z))
            v2 = b.verts.new((x + ox + lean * math.sin(a), y + oy - lean * math.cos(a), z + hgt * rng.uniform(0.7, 1.1)))
            b.faces.new((v0, v1, v2))
    for b, gm in zip(gbm, grass_ms):
        me = bpy.data.meshes.new('grass')
        b.to_mesh(me)
        b.free()
        me.materials.append(gm)
        link_ren(bpy.data.objects.new('grass', me))

    # ---- distant snowy peaks (render only, hazy blue)
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(9):
        a = math.radians(-60 + k * 25 + rng.uniform(-6, 6))
        d = rng.uniform(380, 520)
        x, y = d * math.sin(a), d * math.cos(a)
        h = rng.uniform(230, 380)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=7, radius1=h * 0.85, radius2=0.0, depth=h)
        for v in bm.verts:
            v.co += Vector((rng.uniform(-8, 8), rng.uniform(-8, 8), 0)) if v.co.z < 0 else Vector()
        bmesh.ops.translate(bm, vec=Vector((x, y, h / 2 - 30)), verts=bm.verts)
        me = bpy.data.meshes.new('peak')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(peak_m)
        link_ren(bpy.data.objects.new('peak', me))
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=h * 0.85 * 0.3 + 1, radius2=0.0, depth=h * 0.3)
        bmesh.ops.translate(bm, vec=Vector((x, y, h - 30 - h * 0.15 + 0.5)), verts=bm.verts)
        me = bpy.data.meshes.new('snow')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(snow_m)
        link_ren(bpy.data.objects.new('snow', me))

    # ---- smoke and steam puffs (render only; the game makes them with particles)
    def smoke_mat(name, color, alpha, emit=None, es=0.0):
        sm = flat_mat(name, color, 1.0, emit, es)
        sm.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = alpha
        return sm

    smoke_m = smoke_mat('smoke', '#2E2C2E', 0.45)
    glow_m = smoke_mat('smoke_glow', '#4A2C20', 0.5, '#FF5A18', 0.8)
    steam_m = smoke_mat('steam', '#C8C8C8', 0.22)

    def puff(loc, r, m):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        sd = rng.random() * 50
        for v in bm.verts:
            v.co *= 1 + 0.25 * noise.noise(v.co * (1.1 / r) + Vector((sd, 0, 0)))
            v.co.z *= 0.75
        me = bpy.data.meshes.new('puff')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        for pf in me.polygons:
            pf.use_smooth = True
        ob = link_ren(bpy.data.objects.new('puff', me))
        ob.location = loc
        return ob

    # v4: no smoke or steam in the renders either (the game makes them with particles)

    # ---- cool moonlight beams in the skylight wells (render only; in game a Beam or SpotLight)
    beam_m = smoke_mat('beam', '#8FA8E0', 0.05, '#6E8CD8', 0.12)
    for p0, p1 in SKY_AX:
        d = (Vector(p1) - Vector(p0)).normalized()
        a = Vector(p0) + d * 1.0
        b = Vector(p0) - d * ((p0.z - FLOOR) / max(0.2, d.z))
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=16, radius1=2.1, radius2=1.9, depth=(a - b).length)
        R = (a - b).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ R, verts=bm.verts)
        me = bpy.data.meshes.new('beam')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(beam_m)
        for pf in me.polygons:
            pf.use_smooth = True
        link_ren(bpy.data.objects.new('beam', me))

    # ---- lights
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

    # low, weak dusk sun (255,170,120) from the left-front
    light('SUN', (0, 0, 60), 1.6, (1.0, 0.667, 0.47), rot=(math.radians(80), 0, math.radians(-50)))
    light('SUN', (0, 0, 60), 0.9, (0.55, 0.62, 0.85), rot=(math.radians(30), 0, math.radians(150)))  # sky fill
    LAVA_C = (1.0, 0.42, 0.13)
    WARM = (1.0, 0.62, 0.3)
    MOON = (0.42, 0.56, 1.0)
    # interior: pool, river, furnace, station lanterns (the game uses <= 6 PointLights, see WPISY.md)
    light('POINT', (C.x, C.y, FLOOR + 3.5), 650, LAVA_C, 2.0)
    light('POINT', (C.x, C.y, CZ + 4.0), 60, WARM, 1.0)
    for x in (-16, -8, 8, 16):
        light('POINT', (x, C.y, FLOOR + 1.5), 200, LAVA_C, 1.5)
    for lp in LAMPS:
        light('POINT', lp, 150, WARM, 0.4)
    light('POINT', (FU.x + 1.2, FU.y + 1.6, FLOOR + 2.0), 600, LAVA_C, 0.8)
    light('POINT', (WX + 2.0, 13.0, FLOOR + 6.0), 350, LAVA_C, 1.0)
    for (x, y) in CAGES:
        light('POINT', (x, y, FLOOR + 8.3), 50, WARM, 0.4)
    # skylights: cool moonlight down each well + a soft cool fill under it
    for p0, p1 in SKY_AX:
        d = (Vector(p1) - Vector(p0)).normalized()
        sp = light('SPOT', Vector(p1) + d * 2.0, 30000, MOON, 1.2)
        sp.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sp.data.spot_size = math.radians(16)
        sp.data.spot_blend = 0.4
        light('POINT', Vector(p0) - d * 8.0, 1200, MOON, 4.0)
    # exterior: lava cracks, basin, fire baskets, stair bowls, chimney mouths, portal glow
    for pts in FISSURE_PTS:
        for q in (pts[len(pts) // 4], pts[len(pts) // 2], pts[(3 * len(pts)) // 4]):
            rad = Vector((q.x, q.y - EXT_CY, 0.0)).normalized()
            light('POINT', q + rad * 3.0, 700, LAVA_C, 1.5)
    light('POINT', (NICHE.x, NICHE.y, FLOOR + 3.0), 1800, LAVA_C, 1.5)
    for sx in (-1, 1):
        light('POINT', (sx * (PX + 1.5), PY0 - 4.7, FLOOR + 7.0), 1500, WARM, 0.8)
        light('POINT', (sx * (STW + 0.9), TY0 - 0.2, FLOOR + 5.0), 450, WARM, 0.6)
        light('POINT', (sx * (STW + 0.7), LANDING[0] - 0.6, LANDING[2] + 5.0), 350, WARM, 0.6)
    light('POINT', (0, YI - 1.0, FLOOR + 4.0), 2600, LAVA_C, 2.0)   # glow spilling out of the tunnel
    light('POINT', (0, YI - 6.0, FLOOR + 2.0), 900, LAVA_C, 1.5)    # tunnel runnels
    light('POINT', (0, AY - 7.0, AT1 + 1.0), 900, WARM, 1.5)        # rune lintel lit from the fire baskets
    for g in GLOW_AT:
        light('POINT', g, 900, LAVA_C, 1.0)

    # ---- world: dusk gradient #1A2236 (zenith) -> #3A4A6A (horizon)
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
    # light atmospheric haze for depth
    if float(arg('--haze', '0.0')) > 0:
        vol = wn.nodes.new('ShaderNodeVolumeScatter')
        vol.inputs['Density'].default_value = float(arg('--haze', '0.0'))
        vol.inputs['Color'].default_value = (*srgb('#8294B9'), 1)
        wn.links.new(vol.outputs['Volume'], wn.nodes['World Output'].inputs['Volume'])

    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    scene.collection.objects.link(cam)
    sc.camera = cam

    def aim(loc, target, lens, ortho=None):
        cam.location = loc
        d = Vector(target) - Vector(loc)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        if ortho:
            cam_d.type = 'ORTHO'
            cam_d.ortho_scale = ortho
        else:
            cam_d.type = 'PERSP'
            cam_d.lens = lens
        cam_d.clip_end = 2000

    SHOTS = {
        '1': dict(loc=(-24.0, -68.0, ground_z(-24.0, -68.0) + 5.6), target=(1.0, -6.0, 25.0), lens=17),   # eye height, street
        '2': dict(loc=(-74.0, -122.0, 104.0), target=(0.0, 2.0, 22.0), lens=30),    # game camera, ~35 deg
        '3': dict(loc=(-12.6, 16.2, FLOOR + 6.4), target=(-11.0, 1.5, FLOOR + 4.0), lens=16),  # interior: smith from the bridge
        '4': dict(loc=(0.0, 0.4, FLOOR + 5.6), target=(0.0, 20.0, FLOOR + 9.0), lens=15),     # interior: hall
        '9': dict(loc=(0.0, 12.0, FLOOR + 9.0), target=(0.0, 12.01, 0.0), lens=50, ortho=50),  # debug plan
    }
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'], sh.get('ortho'))
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
