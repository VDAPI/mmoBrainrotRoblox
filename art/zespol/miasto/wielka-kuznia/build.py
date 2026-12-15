"""Wielka Kuznia v2 (miasto.wielka-kuznia): "the Forge under the Mountain".

A dark basalt / slate mountain (summit ~47 studs) with a monumental carved portal: a 10-stud voussoir arch, glowing
rune lintel, open iron-banded doors and a giant iron hammer sign on chains. Above the door an anvil-shaped crag pours
a lavafall down the cliff into a basin beside the entrance; a stone stack and two vent shafts glow on the slopes.
A short vaulted tunnel leads into a cave hall (~40 x 30, vault ~18): a 4-stud lava river with two hump bridges
crosses it, widening into a central lava pool under a hanging crucible; four master stations stand in one circle
around the pool (rune anvil + free 3x3 for the smith, grindstone and weapon racks, armoured mannequins and shields,
jeweller's table and a glowing gem case), basalt pillars hold the vault, chains, ember cages, ore and coal.

1 stud = 1 Blender unit, Z up, front faces -Y, ground z = 0, hall and terrace floor z = FLOOR (3).
Export: one mesh per material, named `kuznia_<part>__<RobloxMaterial>` (Y up GLB). Render-only helpers (terrain,
sky, pines, distant peaks, smoke, steam, lights) are not exported.

    python3 art/zespol/miasto/wielka-kuznia/build.py [--render 1,2,3,4] (4 = second interior view, 9 = debug plan) [--samples 32] [--pct 100] [--no-glb]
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
VERSION = arg('--version', 'v02')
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
mat('runy', 'Neon', '#FFB35C', 0.4, 0, '#FFA040', 6.0)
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


def front_y(z):
    return YF if z <= ZC else YF + (z - ZC) * 2.0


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
EXT_Z = [-1.5, 1.0, 3.0, 6.0, 9.0, 12.0, 15.0, 18.0, 21.0, 24.0, 27.0, 30.0, 33.0, 35.5, 38.0, 40.5, 43.0, 45.2, 47.0]
EXT_N = 96


def ext_ab(z, front=False):
    k = 1 - (max(z, 0) / 50.0) ** 1.4
    return 44.0 * k + 3.0, (40.0 if front else 26.0) * k + (13.0 if front else 3.0), 14.0


def quiet(x, z):
    """0 near the portal panel and the lavafall (flat cliff), 1 elsewhere."""
    q = 1.0
    if z < FLOOR + 17.5:
        q = min(q, max(0.0, (abs(x) - 9.0) / 3.0))
    if 10.0 < x < 17.0 and z < ZC + 3:
        q = min(q, 0.25)
    return max(0.0, min(1.0, q))


EXT = []
for z in EXT_Z:
    a, b, cy = ext_ab(z)
    bf = ext_ab(z, True)[1]
    row = []
    for i in range(EXT_N):
        th = 2 * math.pi * i / EXT_N
        c, s = math.cos(th), math.sin(th)
        ridge = 1 - abs(noise.noise(Vector((c * 2.6, s * 2.6, z * 0.03 + 1.0))))
        lowf = 1 + 0.10 * noise.noise(Vector((c * 1.3, s * 1.3, z * 0.04 + 5.0))) + 0.16 * ridge * min(1, z / 20) \
            + (0.035 if EXT_Z.index(z) % 2 else -0.02)
        x, y = a * c * lowf, cy + (bf if s < 0 else b) * s * lowf
        p = Vector((x, y, z))
        nz = fbm(p * 0.16 + Vector((3.1, 0, 0)), 2)
        rr = 1 + 0.09 * nz + 0.03 * noise.noise(p * 0.5)
        x, y = x * rr, cy + (y - cy) * rr
        yf = front_y(z)
        if y < yf + 0.6:
            q = quiet(x, z)
            y = yf + 0.25 * noise.noise(Vector((x * 0.4, z * 0.4, 1.0))) * (0.4 + q) - 1.1 * q * max(0, nz)
        zz = z + (0.6 * noise.noise(Vector((x * 0.2, y * 0.2, 9.0))) if 1.0 < z < 43 else 0.0)
        row.append((x, y, zz))
    EXT.append(row)


def ext_mat(cen, k):
    x, y, z = cen
    band = noise.noise(Vector((x * 0.05, y * 0.05, z * 0.22 + 0.5))) + 0.35 * math.sin(z * 0.9)
    if (10 < x < 17 and y < 0 and z < ZC + 4) or (z > 44.5):            # soot under the lavafall, at the stack
        return 'skala_ciemna'
    if band > 0.35:
        return 'lupek'
    if band > 0.0:
        return 'lupek_ciemny'
    if band < -0.75:
        return 'skala_ciemna'
    return 'skala'


def ext_skip(cen):
    x, y, z = cen
    return abs(x) < 7.8 and z < FLOOR + 15.0 and y < 0


loft(EXT, ext_mat, ext_skip, outward=True)


def mountain_z(x, y):
    top = -1.5
    for z in EXT_Z:
        a, b, cy = ext_ab(z, y < 14.0)
        if (x / a) ** 2 + ((y - cy) / b) ** 2 <= 1 and y >= front_y(z) - 0.3:
            top = z
    return top


# secondary spires on the shoulders (jagged skyline) and ledges on the cliff
for (x, y, z, sc, m) in ((-24, 20, 26, (7.5, 7, 13), 'skala'), (25, 26, 24, (6.5, 6, 11), 'lupek_ciemny'),
                         (-12, 30, 34, (6, 6, 9), 'skala'), (15, 5, 33, (5, 4.5, 6.5), 'skala_ciemna'),
                         (-30, 2, 10, (6, 5.5, 9), 'lupek'), (31, 6, 9, (5.5, 6, 8), 'skala')):
    rock(m, (x, y, z), sc, sub=1, amp=0.35)
# angular shards half-buried all over the slopes (craggy look), placed on the surface
for k in range(34):
    th = rng.uniform(0, 2 * math.pi)
    zt = rng.uniform(4, 40)
    a, b, cy = ext_ab(zt, math.sin(th) < 0)
    x, y = a * math.cos(th) * 0.97, cy + b * math.sin(th) * 0.97
    if y < front_y(zt) + 1.5 and (abs(x) < 12 or 11 < x < 21):
        continue
    if y < front_y(zt):
        y = front_y(zt) + 0.3
    s = rng.uniform(2.2, 4.5) * (1.2 - zt / 60)
    rock(rng.choice(('skala', 'lupek', 'lupek_ciemny', 'skala_ciemna')), (x, y, zt),
         (s * rng.uniform(0.8, 1.2), s * rng.uniform(0.8, 1.2), s * rng.uniform(1.1, 1.8)), sub=1, amp=0.35)
for (x, z, s) in ((-22, 3, 3.6), (-17, 1.5, 2.6), (21, 2, 3.2), (26, 4, 3.8), (-14, 4, 2.0)):
    rock(rng.choice(('skala', 'lupek_ciemny', 'skala_ciemna')), (x, YF + 0.6, z), (s * 1.3, s * 0.8, s * 0.9),
         sub=1, amp=0.3)

# ---------------------------------------------------------------- interior cave shell
INT_ZR = [-0.8, 1.0, 3.5, 6.0, 8.0, 10.0, 12.0, 13.8, 15.4, 16.7, 17.7, 18.4]
INT_N = 72
SHAFT_R = 2.6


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
    x, y, z = cen
    band = noise.noise(Vector((x * 0.07, y * 0.07, z * 0.3 + 2.0))) + 0.3 * math.sin(z * 1.1)
    if z > FLOOR + 16.5:
        return 'sadza'
    if k == 0:
        return 'skala_ciemna'
    if band > 0.5:
        return 'lupek_ciemny'
    if band < -0.6:
        return 'skala_ciemna'
    return 'skala'


def int_skip(cen):
    x, y, z = cen
    return abs(x) < 6.6 and z < FLOOR + 12.8 and y < C.y - 10


loft(INT, int_mat, int_skip, outward=False)


def ceil_z(x, y):
    nx, ny = abs(x) / HA, abs(y - C.y) / HB
    n = (nx ** 4 + ny ** 4) ** 0.25
    if n >= 1:
        return FLOOR + 6.0
    return FLOOR + 6.0 + math.sqrt(1 - n * n) * (INT_ZR[-1] - 6.0)


# ================================================================================================ TERRACE + STAIRS
TY0 = -24.0                      # terrace front edge
TX = 24.0                        # terrace half width
box('kamien_ciemny', (0, (TY0 + YF) / 2 + 0.3, (FLOOR - 1.5) / 2), (2 * TX, YF - TY0 + 0.6, FLOOR + 1.5))
# paving: flags with joints (grout below)
for ix in range(-12, 12):
    for iy in range(0, 7):
        x0, y0 = ix * 2.0, TY0 + iy * 2.0
        if y0 + 2 > YF + 0.4:
            continue
        m = rng.choices(('posadzka', 'posadzka_ciemna', 'kamien'), (5, 3, 1))[0]
        z = FLOOR + 0.04 + rng.uniform(-0.02, 0.03)
        put(m, [(x0 + 0.07, y0 + 0.07, z), (x0 + 1.93, y0 + 0.07, z), (x0 + 1.93, y0 + 1.93, z),
                (x0 + 0.07, y0 + 1.93, z)], [[0, 1, 2, 3]])
put('fuga', [(-TX, TY0, FLOOR + 0.005), (TX, TY0, FLOOR + 0.005), (TX, YF + 0.4, FLOOR + 0.005),
             (-TX, YF + 0.4, FLOOR + 0.005)], [[0, 1, 2, 3]])
# retaining wall: coursed masonry, darker base, coping, buttresses
STW = 6.5                        # stair half width
for sx in (-1, 1):
    xa, xb = sx * STW, sx * TX
    cx, L = (xa + xb) / 2, abs(xb - xa)
    for k, z in enumerate((-0.6, 0.6, 1.8)):
        m = ('kamien_ciemny', 'kamien', 'kamien')[k]
        off = 0.6 if k % 2 else 0.0
        n = int(L / 2.4)
        for i in range(n):
            x0 = min(xa, xb) + i * L / n + off * 0.5
            box(rng.choice((m, m, 'kamien_ciemny', 'kamien_jasny' if k else m)),
                (x0 + L / n / 2, TY0 - 0.35, z + 0.6), (L / n - 0.12, 0.8, 1.12))
    box('kamien_jasny', (cx, TY0 - 0.3, FLOOR + 0.2), (L + 0.6, 1.4, 0.4), bevel=0.08)       # coping
    for bx in (sx * 13.0, sx * 21.0):
        box('kamien', (bx, TY0 - 1.0, 1.0), (1.8, 1.6, 3.4), bevel=0.12)
        box('kamien_jasny', (bx, TY0 - 1.0, 2.9), (2.1, 1.9, 0.4), bevel=0.06)
    # side walls of the terrace (towards the mountain)
    box('kamien', (sx * (TX + 0.4), (TY0 + YF) / 2, (FLOOR - 1.0) / 2 + 0.2), (0.8, YF - TY0, FLOOR + 1.4))
    box('kamien_jasny', (sx * (TX + 0.4), (TY0 + YF) / 2, FLOOR + 0.2), (1.4, YF - TY0 + 0.6, 0.4), bevel=0.08)
    # parapet posts with ember bowls at the stair head
    box('kamien', (sx * (STW + 0.9), TY0 + 0.6, FLOOR + 1.6), (1.6, 1.6, 3.2), bevel=0.15)
    cyl('zelazo', (sx * (STW + 0.9), TY0 + 0.6, FLOOR + 3.6), 0.6, 0.8, segs=10, r2=1.25)
    rock('zar', (sx * (STW + 0.9), TY0 + 0.6, FLOOR + 4.0), (0.95, 0.95, 0.35), sub=1, amp=0.3)
NSTEP = 8
for i in range(NSTEP):
    z = FLOOR - (i + 1) * FLOOR / NSTEP
    y = TY0 - 0.5 - i * 1.0
    box(rng.choice(('kamien', 'kamien', 'kamien_jasny')), (0, y - 0.5, z + FLOOR / NSTEP / 2 - 0.5),
        (2 * STW, 1.05 + 0.0, FLOOR / NSTEP + 1.0), bevel=0.05)
for sx in (-1, 1):                                                       # stair cheek walls
    prism('kamien', [(-0.7, -1.0), (0.7, -1.0), (0.7, FLOOR + 0.6), (-0.7, FLOOR + 0.6)][::1], TY0 - NSTEP - 0.6,
          TY0, M=xform((sx * (STW + 0.7), 0, 0)))
    box('kamien_jasny', (sx * (STW + 0.7), TY0 - NSTEP / 2 - 0.3, FLOOR * 0.45 + 0.6), (1.6, NSTEP + 0.9, 0.35),
        rot=(math.atan2(FLOOR, NSTEP), 0, 0))
# rocks at the terrace corners (natural transition to the mountain)
for (x, y, s) in ((-26.5, -20, 3.2), (-27, -13, 3.8), (26.5, -19, 3.0), (27.5, -12.5, 4.0), (-24, -25.5, 1.8),
                  (25, -25, 2.0), (-30, -8, 4.5), (30.5, -7, 4.2)):
    rock(rng.choice(('skala', 'lupek', 'skala_ciemna')), (x, y, s * 0.4), (s, s * 0.9, s * 0.8), sub=1, amp=0.3)

# ================================================================================================ PORTAL
PX = 8.6                          # portal panel half width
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
    # flanking carved buttresses with ember bowls
    box('kamien', (sx * (PX + 0.9), PY0 + 0.2, (FLOOR + PT) / 2), (2.0, 2.6, PT - FLOOR), bevel=0.15)
    box('kamien_jasny', (sx * (PX + 0.9), PY0 + 0.1, FLOOR + 6.0), (2.3, 2.9, 0.5), bevel=0.06)
    box('kamien_jasny', (sx * (PX + 0.9), PY0 + 0.1, PT + 0.2), (2.5, 3.1, 0.6), bevel=0.06)
    box('sadza', (sx * (PX + 0.9), PY0 - 1.12, FLOOR + 10.5), (1.6, 0.06, 4.0))
    cyl('zelazo', (sx * (PX + 0.9), PY0 - 1.9, FLOOR + 6.6), 0.5, 0.7, segs=10, r2=1.0)
    box('zelazo', (sx * (PX + 0.9), PY0 - 1.3, FLOOR + 6.2), (0.3, 1.4, 0.3))
    rock('zar', (sx * (PX + 0.9), PY0 - 1.9, FLOOR + 7.0), (0.75, 0.75, 0.3), sub=1, amp=0.3)
# cornice with corbels and a rune frieze
box('kamien_jasny', (0, PY0 - 0.35, PT - 0.3), (2 * PX + 4.6, 1.8, 0.7), bevel=0.1)
for i in range(9):
    x = -8.0 + i * 2.0
    box('kamien', (x, PY0 - 0.55, PT - 1.05), (0.7, 1.0, 0.8), bevel=0.06)
box('kamien_ciemny', (0, PY0 - 0.1, ARCH_SPRING + ARCH_R + 2.75), (2 * PX - 1.0, 0.4, 1.1))
for i in range(13):
    x = -6.6 + i * 1.1
    if abs(x) < 1.6:
        continue
    h = 0.7 if i % 3 else 0.5
    box('runy', (x, PY0 - 0.33, ARCH_SPRING + ARCH_R + 2.75), (0.16, 0.06, h), rot=(0, 0.35 * (-1) ** i, 0))
    if i % 2:
        box('runy', (x + 0.25, PY0 - 0.33, ARCH_SPRING + ARCH_R + 2.75 + 0.15), (0.4, 0.06, 0.12))
# soot breath above the arch
box('sadza', (0, PY0 - 0.62, ARCH_SPRING + 1.0), (2 * ARCH_R - 1.0, 0.04, 1.6))
# ---- tunnel (outer panel back -> hall)
TL0, TL1 = PY1 - 0.2, YI + 0.6
for sx in (-1, 1):
    box('kamien', (sx * (ARCH_R + 0.8), (TL0 + TL1) / 2, (FLOOR + ARCH_SPRING) / 2), (1.6, TL1 - TL0, ARCH_SPRING - FLOOR))
    box('kamien_ciemny', (sx * (ARCH_R + 0.2), (TL0 + TL1) / 2, FLOOR + 0.4), (0.4, TL1 - TL0, 0.8))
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
        for k in range(4):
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

# ================================================================================================ HAMMER SIGN
# giant iron hammer (2x v1) hanging upright over the cornice: head down, handle up, on two chains from the cliff
HY = PY0 - 2.6
HZ = PT + 4.4                     # head centre
box('zelazo', (0, HY, HZ), (18.0, 5.0, 5.0), bevel=0.4)                  # head
for sx in (-1, 1):
    box('zelazo', (sx * 9.4, HY, HZ), (1.4, 5.8, 5.8), bevel=0.28)     # flared faces
    box('stal', (sx * 10.2, HY, HZ), (0.3, 5.0, 5.0))
    box('zelazo', (sx * 7.4, HY, HZ + 2.75), (1.0, 1.0, 0.9))          # chain eyes
    box('zelazo', (sx * 9.2, YF - 0.5, HZ + 9.0), (1.6, 1.6, 1.6), bevel=0.2)   # anchors in the cliff
    box('zelazo', (sx * 9.2, (YF + HY) / 2 - 0.3, HZ + 9.0), (0.7, abs(HY - YF) + 0.4, 0.7))
    chain((sx * 9.2, HY, HZ + 8.6), (sx * 7.4, HY, HZ + 3.2), link=0.9, w=0.5)
box('zar', (10.38, HY, HZ), (0.08, 4.0, 3.8))                           # freshly struck, still glowing face
box('zloto', (0, HY, HZ), (2.4, 5.3, 5.3), bevel=0.12)                   # gold collar
for sx in (-1, 1):
    box('sadza', (sx * 4.6, HY - 2.52, HZ), (4.2, 0.05, 0.22))
box('drewno', (0, HY, HZ + 7.4), (1.7, 1.7, 9.8), bevel=0.22)            # handle (up)
for z in (HZ + 3.4, HZ + 9.6):
    box('zelazo', (0, HY, z), (1.9, 1.9, 0.45))
box('skora', (0, HY, HZ + 10.6), (1.9, 1.9, 1.6))
box('zelazo', (0, HY, HZ + 11.8), (2.3, 2.3, 0.8), bevel=0.15)
box('zelazo', (0, (YF + HY) / 2 - 0.3, HZ + 11.0), (0.6, abs(HY - YF) + 0.4, 0.6))   # stay to the cliff

# ================================================================================================ ANVIL CRAG + LAVAFALL
CRAG = Vector((-2.0, -4.0, ZC + 2.4))
CS = 1.15
ANVIL = [(-6, -2), (6, -2), (5.2, 2.4), (2.8, 3.6), (2.8, 6.2), (10, 6.8), (14, 8.4), (10.6, 9.8), (-6.6, 10.0),
         (-7.8, 8.4), (-7.4, 6.4), (-2.8, 6.2), (-2.8, 3.6), (-5.2, 2.4)]
prism('skala', ANVIL, -3.2, 3.2, M=xform(CRAG, scale=(CS, CS, CS)), cuts=1, amp=0.55, seed=4.2, flat_top=8.0)
prism('lupek_ciemny', [(-6.6, 9.4), (10.6, 9.2), (13.2, 8.6), (10.0, 10.2), (-6.4, 10.4)], -2.9, 2.8,
      M=xform(CRAG, scale=(CS, CS, CS)))                                                   # slate anvil face
for (x, z, s) in ((-6, -1, 3.0), (5, -1.5, 3.2), (-1, -2, 3.6), (8, -0.5, 2.0), (-8, 0, 2.4)):
    rock(rng.choice(('skala', 'skala_ciemna', 'lupek_ciemny')), CRAG + Vector((x, rng.uniform(-3, 2), z)),
         (s, s * 0.9, s * 0.7), sub=1, amp=0.3)
# lava groove on the anvil face, over the horn tip, down the cliff into the basin
TOP = CRAG.z + 10.45 * CS
ribbon('lawa', [(CRAG.x - 3.0, CRAG.y - 0.4, TOP), (CRAG.x + 4.0, CRAG.y - 0.6, TOP - 0.05),
                (CRAG.x + 9.8 * CS, CRAG.y - 0.8, TOP - 0.5), (CRAG.x + 12.4 * CS, CRAG.y - 0.8, TOP - 1.4)],
       [1.4, 1.8, 2.0, 2.2], up=(0, 0, 1), thick=0.3)
FX = CRAG.x + 13.0 * CS
NICHE = Vector((FX + 0.5, YF - 4.6, FLOOR))
fall = [(CRAG.x + 12.4 * CS, CRAG.y - 0.8, TOP - 1.4), (FX + 0.3, CRAG.y - 1.8, TOP - 3.0), (FX + 0.2, YF - 0.6, ZC + 2.5),
        (FX + 0.1, YF - 1.1, ZC - 1.0), (FX + 0.2, YF - 1.2, ZC - 9.0), (FX + 0.3, YF - 1.3, FLOOR + 12.0),
        (FX + 0.4, YF - 1.5, FLOOR + 4.0), (FX + 0.5, YF - 2.6, FLOOR + 1.2), (NICHE.x, NICHE.y + 1.4, FLOOR + 0.6)]
wid = [2.2, 2.4, 2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.4]
ups = [(0, 0, 1), (0, -0.4, 1), (0, -1, 0.3), (0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, 0.6),
       (0, 0, 1)]
ribbon('lawa', fall, wid, up=ups, thick=0.4)
for off, w in ((-0.7, 0.35), (0.25, 0.5), (0.95, 0.3)):                 # hot streaks on the fall
    pts = [(p[0] + off, p[1] - 0.25, p[2]) for p in fall[2:8]]
    ribbon('lawa_jasna', pts, w, up=ups[2:8], thick=0.2)
# the basin (niecka) beside the entrance + overflow into a crack at the cliff foot
ring('kamien_ciemny', (NICHE.x, NICHE.y, FLOOR - 0.6), 3.3, 4.4, 1.5, segs=20)
for k in range(10):
    a = 2 * math.pi * k / 10 + 0.2
    box('kamien', (NICHE.x + 3.85 * math.cos(a), NICHE.y + 3.85 * math.sin(a), FLOOR + 0.95), (1.3, 1.5, 0.35),
        rot=(0, 0, a), bevel=0.08)
cyl('lawa', (NICHE.x, NICHE.y, FLOOR + 0.35), 3.35, 0.2, segs=20)
cyl('lawa_jasna', (NICHE.x - 0.4, NICHE.y + 0.8, FLOOR + 0.47), 1.6, 0.06, segs=12)
for k in range(5):
    a = rng.uniform(0, 6.28)
    r = rng.uniform(1.6, 2.7)
    prism('skorupa', [(-0.5, -0.35), (0.6, -0.4), (0.7, 0.3), (-0.3, 0.45)], -0.05, 0.05,
          M=xform((NICHE.x + r * math.cos(a), NICHE.y + r * math.sin(a), FLOOR + 0.48), (math.pi / 2, 0, a)))
ribbon('lawa', [(NICHE.x + 3.6, NICHE.y + 1.6, FLOOR + 0.12), (NICHE.x + 5.0, NICHE.y + 2.8, FLOOR + 0.1),
                (21.0, YF - 0.8, FLOOR + 0.1)], 0.9, up=(0, 0, 1), thick=0.12)
rock('skala_ciemna', (21.6, YF + 0.2, FLOOR + 0.6), (2.0, 1.2, 1.6), sub=1, amp=0.25)
box('lawa_jasna', (21.0, YF - 0.3, FLOOR + 0.5), (1.0, 0.1, 0.9))       # glowing crack

# ================================================================================================ CHIMNEYS / VENTS
SMOKE_AT, GLOW_AT = [], []
# central stack over the hall shaft
SZ0, SZ1 = FLOOR + 17.6, 53.0
ring('kamien_ciemny', (0, C.y, SZ0), SHAFT_R - 0.1, 3.2, SZ1 - SZ0, segs=16)
cyl('skala', (0, C.y, 47.3), 8.6, 4.6, segs=12, r2=3.7)                 # collar on the summit
for z in (49.8, 51.5):
    ring('zelazo', (0, C.y, z), 3.15, 3.5, 0.45, segs=16)
ring('kamien', (0, C.y, SZ1 - 0.2), 2.6, 3.9, 0.9, segs=16)             # crown
ring('zar', (0, C.y, SZ1 - 2.0), SHAFT_R - 0.15, SHAFT_R - 0.02, 1.8, segs=16)
for a in (0, math.pi / 2):                                              # grate bars
    box('zelazo', (0, C.y, SZ1 - 0.6), (5.2, 0.3, 0.3), rot=(0, 0, a))
SMOKE_AT.append((0, C.y, SZ1 + 0.8))
GLOW_AT.append((0, C.y, SZ1 - 1.0))
for (vx, vy, h, r) in ((-17.0, 21.0, 4.5, 1.7), (17.5, 23.0, 3.6, 1.5), (-25.0, 6.0, 3.0, 1.3)):
    z0 = mountain_z(vx, vy) - 1.6
    ring('kamien_ciemny', (vx, vy, z0), r - 0.45, r, h + 1.6, segs=10)
    ring('zelazo', (vx, vy, z0 + h + 1.0), r - 0.05, r + 0.25, 0.35, segs=10)
    cyl('zar', (vx, vy, z0 + h + 0.9), r - 0.45, 0.2, segs=10)
    ring('zar', (vx, vy, z0 + h + 0.6), r - 0.55, r - 0.44, 0.9, segs=10)
    rock('skala', (vx, vy, z0 + 0.4), (r * 2.0, r * 1.8, 1.2), sub=1, amp=0.3)
    SMOKE_AT.append((vx, vy, z0 + h + 2.2))
    GLOW_AT.append((vx, vy, z0 + h + 1.4))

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
for k in range(30):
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
    box('kamien_ciemny', (px, py, FLOOR + 0.5), (3.6, 3.6, 1.0), rot=(0, 0, rng.uniform(0, 1)), bevel=0.15)
    for k in range(5):
        a = 2 * math.pi * k / 5 + rng.uniform(-0.3, 0.3)
        d = 0.0 if k == 0 else 0.95
        a2 = rng.uniform(0, 1)
        r = rng.uniform(0.6, 0.85) if k else 1.0
        x, y = px + d * math.cos(a) * (1 if k else 0), py + d * math.sin(a) * (1 if k else 0)
        zt = top if k == 0 else rng.uniform(top - 3.5, top)
        cyl(rng.choice(('skala', 'skala', 'lupek_ciemny')), (x, y, (FLOOR + 0.8 + zt) / 2), r, zt - FLOOR - 0.8, segs=6,
            rot=(0, 0, a2))
        if k and zt < top - 0.3:
            cyl('skala_ciemna', (x, y, zt + 0.12), r * 0.9, 0.25, segs=6, rot=(0, 0, a2))
    rock('skala', (px, py, top - 1.6), (3.0, 3.0, 2.2), sub=1, amp=0.25)   # capital merging into the vault
    box('zelazo', (px, py, FLOOR + 6.0), (2.9, 2.9, 0.3), rot=(0, 0, 0.3))  # iron band
# ember cages on chains
CAGES = [(-6.0, 2.5), (6.0, 2.5), (-6.5, 22.5), (6.5, 22.5), (-17.0, 13.0), (17.0, 13.0)]
for (x, y) in CAGES:
    z = FLOOR + 7.6
    chain((x, y, z + 1.2), (x, y, ceil_z(x, y) + 0.5), link=0.85, w=0.34)
    cyl('zelazo', (x, y, z), 0.5, 0.3, segs=8, r2=0.9)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        box('zelazo', (x + 0.75 * math.cos(a), y + 0.75 * math.sin(a), z + 0.65), (0.12, 0.12, 1.1))
    ring('zelazo', (x, y, z + 1.1), 0.7, 0.85, 0.15, segs=8)
    rock('zar', (x, y, z + 0.4), (0.62, 0.62, 0.45), sub=1, amp=0.25)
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
        rock('zar', (x, by, FLOOR + 2.55), (0.7, 0.7, 0.35), sub=1, amp=0.3)
# lava veins on the walls (heat everywhere)
for (x, y, z, L, rx, rz) in ((-18.6, 4.0, 9.5, 4.0, 0.3, 0.0), (-17.8, 22.5, 10.0, 3.4, -0.4, 0.0),
                            (18.7, 6.0, 10.5, 3.6, -0.2, 0.0), (18.0, 20.0, 8.6, 4.4, 0.5, 0.0),
                            (-9.0, 27.6, 9.5, 3.0, 0, 0.4), (10.0, 27.4, 11.0, 3.2, 0, -0.5)):
    rot = (rx, 0, 0) if abs(x) > 15 else (0, rz, 0)
    sz = (0.25, 0.26, L) if abs(x) > 15 else (0.26, 0.25, L)
    box('lawa', (x, y, FLOOR + z), sz, rot=rot)
    box('lawa', (x, y + (0.6 if abs(x) > 15 else 0), FLOOR + z - L * 0.4), sz[:2] + (L * 0.4,),
        rot=(rot[0] + 0.7, 0, rot[2] - 0.6))

# ================================================================================================ STATIONS
NPC = {}


def station_frame(npc):
    p = Vector(npc)
    f = (C - p).normalized()
    ang = math.atan2(f.y, f.x) - math.pi / 2       # local +Y -> towards the pool
    return xform((p.x, p.y, FLOOR), (0, 0, ang)), ang


def dais(r=4.0):
    cyl('kamien_ciemny', (0, 1.6, 0.15), r, 0.3, segs=8)
    ring('kamien', (0, 1.6, 0.0), r - 0.1, r + 0.35, 0.42, segs=8)


ST = {'ulepszacz': (-10.5, 3.6), 'mistrz_oreza': (10.5, 3.6), 'zbrojmistrzyni': (-10.5, 22.4), 'jubiler': (10.5, 22.4)}
ST_ANG = {}

# ---- (1) upgrader / smith: rune anvil, free 3x3 at the NPC spot, furnace, bellows, quench vat
M, ang = station_frame(ST['ulepszacz'])
ST_ANG['ulepszacz'] = ang
with frame(M):
    dais()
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
    dais()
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
    dais()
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
            rock(color, (sx * 1.3, 0, 4.85), (0.85, 0.7, 0.55), sub=1, amp=0.0, rot=(0, 0, 0))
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
    dais()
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
# banners of the four masters (blue cloth, gold emblem), hung from the vault behind each station
EMB = {'ulepszacz': 'hammer', 'mistrz_oreza': 'sword', 'zbrojmistrzyni': 'shield', 'jubiler': 'gem'}
for key, (x, y) in ST.items():
    d = (Vector((x, y)) - C).normalized()
    bxy = Vector((x, y)) + d * 4.4
    a = math.atan2(-d.y, -d.x) - math.pi / 2
    zt = min(ceil_z(bxy.x, bxy.y) - 0.2, FLOOR + 15.0)
    with frame(xform((bxy.x, bxy.y, 0), (0, 0, a))):
        box('zelazo', (0, 0, zt - 0.2), (3.8, 0.25, 0.25))
        prism('tkanina', [(-1.6, zt - 0.3), (1.6, zt - 0.3), (1.6, zt - 7.0), (0, zt - 8.0), (-1.6, zt - 7.0)][::-1],
              -0.06, 0.06)
        box('zloto', (0, 0.1, zt - 0.8), (3.2, 0.05, 0.2))
        e = zt - 4.0
        if EMB[key] == 'hammer':
            box('zloto', (0, 0.1, e + 0.8), (1.6, 0.06, 0.7))
            box('zloto', (0, 0.1, e - 0.4), (0.3, 0.06, 2.0))
        elif EMB[key] == 'sword':
            box('zloto', (0, 0.1, e + 0.3), (0.3, 0.06, 2.6))
            box('zloto', (0, 0.1, e - 0.9), (1.2, 0.06, 0.2))
        elif EMB[key] == 'shield':
            prism('zloto', [(-0.8, e + 0.9), (0.8, e + 0.9), (0.8, e - 0.1), (0, e - 1.0), (-0.8, e - 0.1)][::-1], 0.07, 0.13)
        else:
            cyl('zloto', (0, 0.1, e), 0.9, 0.06, segs=12, rot=(math.pi / 2, 0, 0))
            cyl('tkanina', (0, 0.14, e), 0.55, 0.06, segs=12, rot=(math.pi / 2, 0, 0))
        for sx in (-1, 1):
            chain((sx * 1.7, 0, zt - 0.1), (sx * 1.7, 0, ceil_z(bxy.x, bxy.y) + 0.6), link=0.8, w=0.3)
# outside props: ore cart load, coal, crates and the ingot pile by the terrace
for (x, y, r) in ((-15.5, -14.0, 0.2), (-18.4, -16.2, -0.3)):
    with frame(xform((x, y, FLOOR), (0, 0, r))):
        box('deski', (0, 0, 0.75), (2.2, 1.6, 1.5), bevel=0.05)
        for sx in (-1, 1):
            box('zelazo', (sx * 1.0, 0, 0.75), (0.12, 1.65, 1.55))
        for k in range(3):
            rock('ruda', (rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4), 1.55), (0.45, 0.4, 0.35), sub=0, amp=0.2)
rock('wegiel', (-20.5, -12.5, FLOOR + 0.4), (2.4, 2.0, 1.2), sub=1, amp=0.35)
for k in range(4):
    for j in range(3 - k // 2):
        box('stal' if (k + j) % 2 else 'zelazo', (-12.2 + j * 0.7, -17.5, FLOOR + 0.2 + k * 0.28), (0.55, 1.6, 0.26),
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
for k, v in sorted(tris.items(), key=lambda kv: -kv[1]):
    print('  %-34s %6d' % (k, v))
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
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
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

    # ---- terrain: hills around, road to the stairs (render only)
    N, S = 90, 4.0
    bm = bmesh.new()
    grid = {}
    for i in range(N + 1):
        for j in range(N + 1):
            x, y = (i - N / 2) * S, (j - N / 2) * S - 20
            h = 0.0
            dist_road = abs(x) if y < TY0 - NSTEP else 99
            hill = fbm(Vector((x * 0.012, y * 0.012, 2.0)), 3) * 14 + 6
            fall = min(1.0, max(0.0, (math.hypot(x / 1.3, y + 30) - 30) / 60))
            h = max(-0.4, hill * fall)
            if dist_road < 9:
                h *= dist_road / 9
            if y > -6 and abs(x) < 34:
                h = -1.0
            grid[i, j] = bm.verts.new((x, y, h - 0.15))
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
    front.inputs[1].default_value = TY0 - NSTEP + 0.5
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
        if abs(x) < 12 and y < -30:
            continue
        hill = fbm(Vector((x * 0.012, y * 0.012, 2.0)), 3) * 14 + 6
        fall = min(1.0, max(0.0, (math.hypot(x / 1.3, y + 30) - 30) / 60))
        pine(x, y, max(-0.4, hill * fall) - 0.5, rng.uniform(9, 16))
    for (x, y) in ((-33, -20), (-38, -12), (35, -21), (39, -14), (-36, 4), (37, 2), (-30, 20), (31, 24)):
        pine(x, y, mountain_z(x, y) * 0.0 - 0.3, rng.uniform(9, 13))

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

    for i, (sx, sy, sz) in enumerate(SMOKE_AT):
        big = i == 0
        puff((sx, sy, sz + 0.6), 2.4 if big else 1.5, glow_m)
        for k in range(5 if big else 4):
            t = k + 1
            puff((sx + 2.0 * t ** 1.2, sy + 1.0 * t, sz + 2.0 + 3.0 * t), (2.4 if big else 1.6) + 0.9 * t, smoke_m)
    for k in range(3):
        puff((QV.x + 0.3 * k, QV.y, FLOOR + 3.0 + 1.3 * k), 0.9 + 0.4 * k, steam_m)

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
    # interior: pool, river, stations, furnace (the game uses <= 6 PointLights, see WPISY.md)
    light('POINT', (C.x, C.y, FLOOR + 3.5), 1000, LAVA_C, 2.0)
    light('POINT', (C.x, C.y, CZ + 4.0), 300, WARM, 1.0)
    for x in (-16, -8, 8, 16):
        light('POINT', (x, C.y, FLOOR + 1.5), 350, LAVA_C, 1.5)
    for key, (x, y) in ST.items():
        light('POINT', (x + (C.x - x) * 0.25, y + (C.y - y) * 0.25, FLOOR + 6.0), 220, WARM, 1.0)
    light('POINT', (FU.x + 1.2, FU.y + 1.6, FLOOR + 2.0), 800, LAVA_C, 0.8)
    light('POINT', (WX + 2.0, 13.0, FLOOR + 6.0), 500, LAVA_C, 1.0)
    for (x, y) in CAGES:
        light('POINT', (x, y, FLOOR + 8.3), 120, WARM, 0.4)
    # exterior: lavafall, basin, door braziers, stair bowls, stack glows
    light('POINT', (FX - 1.0, YF - 4.0, FLOOR + 12.0), 5000, LAVA_C, 2.0)
    light('POINT', (NICHE.x, NICHE.y, FLOOR + 3.0), 2500, LAVA_C, 1.5)
    light('POINT', (CRAG.x + 6.0, CRAG.y - 3.0, TOP + 2.0), 1500, LAVA_C, 1.0)
    for sx in (-1, 1):
        light('POINT', (sx * (PX + 0.9), PY0 - 2.6, FLOOR + 7.8), 700, WARM, 0.6)
        light('POINT', (sx * (STW + 0.9), TY0 - 0.2, FLOOR + 5.0), 500, WARM, 0.6)
    light('POINT', (0, YI - 1.0, FLOOR + 4.0), 900, LAVA_C, 2.0)   # glow spilling out of the tunnel
    for g in GLOW_AT:
        light('POINT', g, 500, LAVA_C, 0.8)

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
        '1': dict(loc=(-16.0, -50.0, 5.6), target=(3.0, -6.0, 21.0), lens=16),      # eye height before the portal
        '2': dict(loc=(-72.0, -118.0, 104.0), target=(0.0, 4.0, 18.0), lens=30),    # game camera, ~35 deg
        '3': dict(loc=(9.0, -0.5, FLOOR + 5.5), target=(-6.0, 14.0, FLOOR + 3.8), lens=15),   # interior: smith
        '4': dict(loc=(-2.5, -0.8, FLOOR + 5.5), target=(1.5, 20.0, FLOOR + 5.3), lens=15),   # interior: pool
        '9': dict(loc=(0.0, 12.0, FLOOR + 9.0), target=(0.0, 12.01, 0.0), lens=50, ortho=50),  # debug plan
    }
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'], sh.get('ortho'))
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
