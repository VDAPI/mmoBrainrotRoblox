"""Wulkan v02b "Kuznia w wulkanie" (swiat.wulkan, variant B): a jagged volcanic massif whose crater rim was walled
into an ancient forge fortress of the giants. Procedural, fixed seed: every run gives the same model.

    /tmp/bpyenv/bin/python art/zespol/swiat/wulkan/build_b.py [--ver v02b] [--no-render] [--only 1,2,3] [--quick]

Writes <ver>.glb next to this file (Y up, 1 unit = 1 stud, massif base centre near origin; the carved face, gate and
lava falls look to -Y in Blender = +Z in Roblox, the side that must face the city) and, unless --no-render, raw
renders <ver>_raw_{1,2,3}.png that post_b.py (system python3 + PIL) turns into <ver>_{1,2,3}.png and <ver>_montaz.png.

Story read from the city: a black jagged massif with a walled crown, three forge stacks puffing smoke, and on the
south flank a giant carved stone face whose open mouth is the gate: lava drools from both corners of the mouth into a
moat, a stone bridge with a chained drawbridge leads in, a lantern-lit switchback road climbs up to it.

Exported objects (one MeshPart each; colours are vertex colours AND one uniform colour per part, see WPISY.md):
  Wulkan_Masyw     the massif heightfield (basalt, ash ledges, oxidised bands)
  Wulkan_Skaly     crags, the east horn, boulders, crust plates
  Wulkan_Mury      fortress: rim walls, towers, descending walls, forge hall, chimney stacks, plaza, road, bridge
  Wulkan_Oblicze   the carved face (helmet, brow, eyes, nose, moustache, mouth-gate, chin)
  Wulkan_Zelazo    iron and bronze: gate doors, drawbridge, chains, cog wheel, lantern posts, bands
  Wulkan_Dym       smoke puffs over the stacks (separate billows)
  Wulkan_Lawa      lava: mouth trough, falls, moat, channels, pools, crater lake (emissive 1)
  Wulkan_Ogien     forge glow: windows, eye embers, lanterns, stack mouths, gate slit (emissive 2)
"""
import bpy, bmesh, sys, os, math, random, subprocess
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]
VER = argv[argv.index('--ver') + 1] if '--ver' in argv else 'v02b'
RENDER = '--no-render' not in argv
QUICK = '--quick' in argv
ONLY = set(argv[argv.index('--only') + 1].split(',')) if '--only' in argv else {'1', '2', '3'}
SAMPLES = 12 if QUICK else 32
TAU = math.tau
random.seed(9021)

# ------------------------------------------------------------------------------------------------ layout (studs)
MC = Vector((0.0, 40.0))       # massif centre
RIM_C = Vector((10.0, 52.0))   # crater / fortress ring centre
RIM_R = 104.0                  # wall ring radius
RIM_Z = 300.0                  # rim top where the walls stand
CRATER_Z = 262.0               # crater floor
LAKE_Z = 266.0
PLAZA = (-125.0, 125.0, -292.0, -214.0, 70.0)   # x0, x1, y0, y1, z  (built bastion in front of the face)
MOAT_Y0, MOAT_Y1, MOAT_Z = -213.0, -196.0, 63.5
FACE_Y = -192.0                # front plane of the face slab
FACE_W = 92.0                  # half width
MOUTH_Z0, MOUTH_Z1, MOUTH_W = 88.0, 132.0, 40.0
BRIDGE_Y0 = -262.0             # bridge foot on the plaza
HORN = Vector((215.0, 70.0))   # east horn peak
SHOULDER = Vector((-250.0, 70.0))

# ------------------------------------------------------------------------------------------------ colours
def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))

def mul(a, k):
    return tuple(x * k for x in a)

C = {k: srgb(v) for k, v in {
    'bas_a': '#24272E', 'bas_b': '#363A44', 'bas_ox': '#4E3A36', 'ash': '#827F7C', 'ash_hi': '#A19D98',
    'sulphur': '#8A7E52', 'ember': '#6E2C18', 'plain': '#4A4643',
    'wall': '#5A5A62', 'wall_hi': '#837F7C', 'wall_dk': '#383940', 'wall_warm': '#6A5E55',
    'face': '#77716B', 'face_hi': '#9C948A', 'face_dk': '#3A3536',
    'pave': '#7A7570', 'pave_dk': '#5E5A56',
    'iron': '#26262B', 'bronze': '#8A6838', 'wood': '#4A3426',
    'lava_core': '#FFC23A', 'lava_mid': '#FF6A12', 'lava_edge': '#B8240C', 'crust': '#231E1D',
    'glow': '#FFB35C', 'glow_hot': '#FFD58A',
    'smoke_lo': '#8E8D98', 'smoke_hi': '#DCDAE2', 'smoke_warm': '#C58A6A',
}.items()}

# ------------------------------------------------------------------------------------------------ noise
def _h(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0

def vnoise(x, y, seed=0):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _h(ix, iy, seed), _h(ix + 1, iy, seed)
    c, d = _h(ix, iy + 1, seed), _h(ix + 1, iy + 1, seed)
    return (a + (b - a) * sx) * (1 - sy) + (c + (d - c) * sx) * sy - 0.5

def fbm(x, y, seed=0, oct=3):
    v, a, f = 0.0, 1.0, 1.0
    for o in range(oct):
        v += a * vnoise(x * f, y * f, seed + o * 17)
        a *= 0.5
        f *= 2.03
    return v

def ang_dist(a, b):
    return abs((a - b + math.pi) % TAU - math.pi)

def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)

def interp(pts, t):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            return v0 + (v1 - v0) * u
    return pts[-1][1]

# ------------------------------------------------------------------------------------------------ paths
def polyline(keys, n_per):
    out = []
    for a, b in zip(keys, keys[1:]):
        for i in range(n_per):
            out.append(a.lerp(b, i / n_per))
    out.append(keys[-1])
    return out

def seg_dist(p, pts):
    best, bt = 1e9, 0.0
    n = len(pts) - 1
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        ab = b - a
        L2 = ab.length_squared
        u = 0.0 if L2 == 0 else max(0.0, min(1.0, (p - a).dot(ab) / L2))
        d = (a + ab * u - p).length
        if d < best:
            best, bt = d, (i + u) / n
    return best, bt

V3 = lambda x, y, z: Vector((x, y, z))
# switchback road: (x, y, z) keys; plain in the south -> plaza front at z 70
ROAD_KEYS = [V3(70, -560, 0), V3(10, -505, 4), V3(-175, -455, 18), V3(-190, -432, 22), V3(140, -385, 44),
             V3(160, -362, 48), V3(20, -318, 64), V3(0, -300, 68), V3(0, -292, 70)]
ROAD_W = 7.5   # half width

def road_pts():
    out = []
    for a, b in zip(ROAD_KEYS, ROAD_KEYS[1:]):
        L = (b - a).length
        n = max(1, int(L / 15))
        for i in range(n):
            out.append(a.lerp(b, i / n))
    out.append(ROAD_KEYS[-1])
    return out

ROAD = road_pts()
ROAD2 = [Vector((p.x, p.y)) for p in ROAD]

# lava channels leave the moat at both ends and run down to pools on the plain
CH_E = polyline([Vector((118, -205)), Vector((175, -222)), Vector((240, -262)), Vector((290, -330)),
                 Vector((318, -410)), Vector((330, -470))], 8)
CH_W = polyline([Vector((-118, -205)), Vector((-180, -228)), Vector((-250, -275)), Vector((-300, -350)),
                 Vector((-330, -430)), Vector((-345, -480))], 8)
CHANNELS = [CH_E, CH_W]

# ------------------------------------------------------------------------------------------------ massif heightfield
SPURS = [(-2.35, 34, 0.11), (-0.80, 30, 0.10), (math.pi, 26, 0.14), (2.25, 22, 0.12), (0.95, 20, 0.12),
         (-1.30, 14, 0.08), (-1.85, 14, 0.08)]

def massif_R(th):
    r = 400 + 48 * max(0.0, math.cos(th - math.pi)) ** 2 + 30 * max(0.0, math.cos(th)) ** 2
    r += 70 * max(0.0, math.cos(th + math.pi / 2)) ** 3          # southern apron the road climbs
    r -= 40 * max(0.0, math.cos(th - math.pi / 2)) ** 2          # north is steeper
    r += 26 * fbm(math.cos(th) * 2.2, math.sin(th) * 2.2, 5)
    return r

PROF = [(0.0, 1.0), (0.18, 1.0), (0.30, 0.90), (0.44, 0.70), (0.58, 0.44), (0.70, 0.25), (0.80, 0.13),
        (0.90, 0.05), (1.0, 0.0)]

def terrace(z, step=24.0, k=0.7):
    b = math.floor(z / step)
    f = z / step - b
    if f < 0.15:
        m = f / 0.15 * 0.5
    elif f > 0.85:
        m = 1 - (1 - f) / 0.15 * 0.5
    else:
        m = 0.5 + (f - 0.15) / 0.7 * 0.0
    return z * (1 - k) + (b + m) * step * k

def raw_h(x, y):
    p = Vector((x, y))
    d = (p - MC).length
    th = math.atan2(y - MC.y, x - MC.x)
    R = massif_R(th)
    t = d / R
    z = RIM_Z * interp(PROF, t)
    if t < 1.0:
        hump = math.sin(math.pi * min(1.0, t * 1.15))
        for a, amp, wdt in SPURS:
            g = ang_dist(th, a)
            if g < wdt * 3:
                z += amp * math.exp(-(g / wdt) ** 2) * hump
        z += 14 * fbm(x / 55, y / 55, 7) * hump + 7 * fbm(x / 20, y / 20, 9) * hump
        z = terrace(z, 22.0, 0.8 * hump) if z > 6 else z
    # east horn
    dh = (p - HORN).length
    if dh < 150:
        zh = 330 * (1 - dh / 150) ** 1.25 + 30
        z = max(z, zh + 10 * fbm(x / 30, y / 30, 13))
    # west shoulder: a lower second summit breaks the cone line
    ds = (p - SHOULDER).length
    if ds < 170:
        zs = 215 * (1 - ds / 170) ** 1.4 + 20
        z = max(z, zs + 8 * fbm(x / 30, y / 30, 19))
    # southern apron under the road (gentle foothill)
    if y < -230 and abs(x) < 280:
        ap = interp([(-600, -6), (-540, 0), (-470, 16), (-400, 36), (-330, 58), (-290, 66), (-240, 70)], y)
        ap -= 30 * smoothstep(170, 280, abs(x))
        ap += 4 * fbm(x / 40, y / 40, 17)
        z = max(z, ap)
    # crater + flat rim for the walls
    dr = (p - RIM_C).length
    if dr < RIM_R + 22:
        if dr < RIM_R - 14:
            z = CRATER_Z + 6 * fbm(x / 25, y / 25, 3) + 14 * smoothstep(RIM_R - 50, RIM_R - 14, dr)
        else:
            k = smoothstep(RIM_R + 22, RIM_R + 6, dr)
            z = z * (1 - k) + RIM_Z * k
    if d > R:
        z = min(z, -1.0) if not (y < -230 and abs(x) < 280) else z
        z = max(z, -5.5) if z < 0 else z
    return z

def build_h(x, y):
    z = raw_h(x, y)
    x0, x1, y0, y1, pz = PLAZA
    # plaza shelf cut into the slope, cliff behind it (covered by the face slab)
    if x0 - 8 < x < x1 + 8 and y0 - 8 < y < FACE_Y + 40:
        z = min(z, pz - 3) if y < FACE_Y - 2 else z
    # lava channels dug into the slope
    p = Vector((x, y))
    for ch in CHANNELS:
        d, u = seg_dist(p, ch)
        if d < 22:
            z -= 6 * (1 - (d / 22) ** 2)
    # road bed: terrain never above the road surface near it
    d, u = seg_dist(p, ROAD2)
    if d < 18:
        i = min(len(ROAD) - 1, int(round(u * (len(ROAD) - 1))))
        rz = ROAD[i].z
        lim = rz - 0.6 + max(0.0, d - ROAD_W - 1) * 0.9
        z = min(z, lim)
    return z

def build_massif():
    rings = [0, 14, 30, 50, 70, 86, 96, 104, 112, 122, 136, 152, 168, 186, 204, 222, 240, 258, 276, 294, 312, 328,
             344, 360, 376, 392, 408, 424, 440, 458, 478, 500, 525, 555, 600, 680]
    NSEG = 96
    bm = new_bm()
    grid = []
    for ri, r in enumerate(rings):
        row = []
        if r == 0:
            row = [bm.verts.new((RIM_C.x, RIM_C.y, build_h(RIM_C.x, RIM_C.y)))]
        else:
            for s in range(NSEG):
                th = TAU * s / NSEG + (0.5 * TAU / NSEG if ri % 2 else 0)
                # rings follow the crater centre near the top and the massif centre lower down
                k = smoothstep(120, 300, r)
                c = RIM_C.lerp(MC, k)
                x, y = c.x + r * math.cos(th), c.y + r * math.sin(th)
                row.append(bm.verts.new((x, y, build_h(x, y))))
        grid.append(row)
    for ri in range(len(grid) - 1):
        a, b2 = grid[ri], grid[ri + 1]
        if len(a) == 1:
            for s in range(NSEG):
                bm.faces.new((a[0], b2[s], b2[(s + 1) % NSEG]))
            continue
        odd = (ri + 1) % 2
        for s in range(NSEG):
            s1 = (s + 1) % NSEG
            if odd:
                bm.faces.new((a[s], b2[s], a[s1]))
                bm.faces.new((a[s1], b2[s], b2[s1]))
            else:
                bm.faces.new((a[s], b2[s], b2[s1]))
                bm.faces.new((a[s], b2[s1], a[s1]))
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        nz = f.normal.z
        z = c.z
        p = Vector((c.x, c.y))
        rnd = 0.9 + 0.2 * _h(int(c.x * 2), int(c.y * 2), 77)
        layer = int(math.floor((z + 3) / 24))
        base = C['bas_a'] if layer % 2 else C['bas_b']
        if layer % 3 == 1:
            base = mix(base, C['bas_ox'], 0.4)
        flat = smoothstep(0.72, 0.9, nz)
        col = mix(base, mix(C['ash'], C['ash_hi'], z / 400), flat * 0.9)
        col = mul(col, 0.8 + 0.25 * smoothstep(0.2, 0.6, nz))
        if z < 2:
            col = mix(C['plain'], col, 0.3)
        if (p - RIM_C).length < RIM_R - 10:
            col = mix(C['bas_a'], C['ember'], 0.6)
        for ch in CHANNELS:
            d, u = seg_dist(p, ch)
            if d < 30:
                col = mix(col, C['ember'], 0.55 * (1 - d / 30))
        col = mul(col, rnd)
        paint(bm, f, col)
    return bm

# ------------------------------------------------------------------------------------------------ bmesh helpers
def new_bm():
    bm = bmesh.new()
    bm.loops.layers.color.new('Col')
    return bm

def paint(bm, face, col):
    lay = bm.loops.layers.color['Col']
    for l in face.loops:
        l[lay] = (col[0], col[1], col[2], 1.0)

def add_quad(bm, pts, col):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    paint(bm, f, col)
    return f

def add_box(bm, c, size, col, rz=0.0, rx=0.0, ry=0.0, shade=True, taper=1.0, bottom=True, taper_y=None):
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
    ty = taper if taper_y is None else taper_y
    co = []
    for z in (-sz, sz):
        kx = 1.0 if z < 0 else taper
        ky = 1.0 if z < 0 else ty
        for x, y in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
            co.append(M @ Vector((x * kx, y * ky, z)))
    v = [bm.verts.new(p) for p in co]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for i, fi in enumerate(faces):
        if i == 0 and not bottom:
            continue
        f = bm.faces.new([v[j] for j in fi])
        k = 1.0 if not shade else (1.1 if i == 1 else (0.75 if i == 0 else (0.92, 0.98, 0.86, 1.0, 0.9, 0.95)[i]))
        paint(bm, f, mul(col, k))
    return v

def add_prism(bm, c, rad, n, h, col, rz=0.0, top_tilt=(0.0, 0.0), top_col=None, taper=1.0, cap=True):
    cx, cy, cz = c
    bot, top = [], []
    for i in range(n):
        a = rz + TAU * i / n
        x, y = math.cos(a) * rad, math.sin(a) * rad
        bot.append(bm.verts.new((cx + x, cy + y, cz)))
        top.append(bm.verts.new((cx + x * taper, cy + y * taper, cz + h + x * top_tilt[0] + y * top_tilt[1])))
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        paint(bm, f, mul(col, 0.82 + 0.18 * math.cos(rz + TAU * (i + 0.5) / n - 2.4)))
    if cap:
        f = bm.faces.new(top)
        paint(bm, f, top_col or mul(col, 1.15))
    return top

def add_blob(bm, c, rad, col_fn, subdiv=2, squash=(1, 1, 1), jitter=0.18, seed=0):
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=subdiv, radius=1.0)
    rnd = random.Random(seed)
    vmap = {}
    for v in tmp.verts:
        d = v.co.normalized()
        k = 1 + jitter * (fbm(d.x * 2.2 + seed, d.y * 2.2 + d.z * 1.7, seed) * 2)
        p = Vector((d.x * rad * squash[0] * k, d.y * rad * squash[1] * k, d.z * rad * squash[2] * k)) + Vector(c)
        vmap[v] = bm.verts.new(p)
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.normal_update()
        cen = sum((vmap[v].co for v in f.verts), Vector()) / len(f.verts)
        paint(bm, nf, col_fn(cen, nf, rnd))
    tmp.free()

def to_obj(bm, name, mats):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def mat_vc(name, rough=0.9, emit=False, strength=0.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    ca = nt.nodes.new('ShaderNodeVertexColor')
    ca.layer_name = 'Col'
    nt.links.new(ca.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    if emit:
        nt.links.new(ca.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = strength
    return m

# ------------------------------------------------------------------------------------------------ geometry context
class G:
    bvh = None

def ground(x, y):
    hit = G.bvh.ray_cast(Vector((x, y, 2000)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] else 0.0

def battlement(bm, a, b, ztop, thick, col, every=7.0, mh=3.6):
    """merlons along a->b (2D) on a wall top at ztop"""
    d = b - a
    L = d.length
    rz = math.atan2(d.y, d.x)
    n = max(1, int(L / every))
    for i in range(n):
        q = a.lerp(b, (i + 0.5) / n)
        add_box(bm, (q.x, q.y, ztop + mh / 2), (every * 0.55, thick, mh), col, rz=rz, bottom=False)

def window(glow, c, rz, w, h, col=None):
    """flat glowing slit facing direction rz (outward normal), slightly proud of the wall"""
    nx, ny = math.cos(rz), math.sin(rz)
    tx, ty = -ny, nx
    x, y, z = c
    pts = [(x - tx * w / 2, y - ty * w / 2, z - h / 2), (x + tx * w / 2, y + ty * w / 2, z - h / 2),
           (x + tx * w / 2, y + ty * w / 2, z + h / 2), (x - tx * w / 2, y - ty * w / 2, z + h / 2)]
    f = add_quad(glow, pts, col or C['glow'])
    f.normal_update()
    if f.normal.x * nx + f.normal.y * ny < 0:
        f.normal_flip()

def tower(bm, glow, iron, x, y, zb, h, rad, col, n=6, rz=0.0, windows=2, face_dir=None, roof=False, broken=False):
    add_prism(bm, (x, y, zb), rad * 1.12, n, 10, mul(col, 0.85), rz=rz, taper=0.92, cap=False)   # batter
    add_prism(bm, (x, y, zb + 10), rad, n, h - 10, col, rz=rz, taper=0.96, cap=not broken,
              top_col=mul(col, 1.2))
    top = zb + h
    if not broken:
        add_prism(bm, (x, y, top), rad * 1.22, n, 4.5, C['wall_hi'], rz=rz, cap=True, top_col=mul(C['wall_hi'], 1.1))
        for i in range(n):
            a = rz + TAU * (i + 0.5) / n
            r2 = rad * 1.1
            add_box(bm, (x + math.cos(a) * r2, y + math.sin(a) * r2, top + 4.5 + 2.4), (rad * 0.55, 2.6, 4.8),
                    C['wall_hi'], rz=a + math.pi / 2, bottom=False)
        if roof:
            add_prism(bm, (x, y, top + 4.5), rad * 0.95, n, rad * 1.6, C['iron'], rz=rz, taper=0.08)
    fd = face_dir if face_dir is not None else math.atan2(y - RIM_C.y, x - RIM_C.x)
    for k in range(windows):
        z = zb + 18 + k * 14
        if z > top - 6:
            break
        for da in ((0.0,) if windows < 3 else (-0.45, 0.45)):
            a = fd + da
            r2 = rad * math.cos(math.pi / n) * 0.97 + 0.25
            window(glow, (x + math.cos(a) * r2, y + math.sin(a) * r2, z), a, 2.4, 5.0)

# ------------------------------------------------------------------------------------------------ fortress
def build_fortress(walls, glow, iron, lava, smoke):
    rr = random.Random(500)
    N = 12
    rot = 0.13
    heights = [58, 44, 66, 40, 50, 82, 46, 60, 42, 72, 48, 54]
    pts = []
    for i in range(N):
        a = rot + TAU * i / N
        pts.append(Vector((RIM_C.x + math.cos(a) * RIM_R, RIM_C.y + math.sin(a) * RIM_R)))
    WH = 30.0
    for i in range(N):
        a, b = pts[i], pts[(i + 1) % N]
        mid = (a + b) / 2
        d = b - a
        rz = math.atan2(d.y, d.x)
        zb = min(ground(a.x, a.y), ground(b.x, b.y), ground(mid.x, mid.y)) - 6
        add_box(walls, (mid.x, mid.y, zb + 8), (d.length + 2, 13, 16), mul(C['wall_dk'], 1.05), rz=rz, bottom=False,
                taper=1.0, taper_y=0.8)
        add_box(walls, (mid.x, mid.y, RIM_Z + WH / 2 - 4), (d.length, 9, WH + 8), C['wall'], rz=rz, bottom=False)
        add_box(walls, (mid.x, mid.y, RIM_Z + WH + 4.8), (d.length, 10.4, 1.6), C['wall_hi'], rz=rz, bottom=False)
        battlement(walls, a, b, RIM_Z + WH + 5.6, 2.2, C['wall_hi'], every=8.0)
        # glowing slits on the outside of each wall
        out = mid - RIM_C
        oa = math.atan2(out.y, out.x)
        on = Vector((math.cos(oa), math.sin(oa)))
        for k in (-0.3, 0.0, 0.3):
            q = mid + (b - a) * k + on * 4.75
            window(glow, (q.x, q.y, RIM_Z + 14), oa, 2.0, 6.5)
    for i, p in enumerate(pts):
        h = heights[i]
        tower(walls, glow, iron, p.x, p.y, ground(p.x, p.y) - 4, (RIM_Z - ground(p.x, p.y) + 4) + h, 14 + (h > 60) * 3,
              C['wall'], n=6 if i % 2 else 8, rz=rr.uniform(0, 1), windows=3, roof=(i in (2, 9)),
              broken=(i == 7))
    # forge hall in the crater + three stacks
    hx, hy = RIM_C.x - 4, RIM_C.y + 34
    hz = CRATER_Z - 2
    add_box(walls, (hx, hy, hz + 14), (92, 44, 28), C['wall'], rz=0.1, bottom=False)
    add_box(walls, (hx, hy, hz + 32), (96, 48, 8), C['wall_hi'], rz=0.1, bottom=False, taper=0.98)
    add_box(walls, (hx, hy, hz + 44), (84, 40, 16), C['iron'], rz=0.1, bottom=False, taper=0.15, taper_y=0.15)
    for k in range(5):
        q = Vector((hx - 36 + k * 18, hy - 22))
        window(glow, (q.x + math.sin(0.1) * 0.0, q.y - 0.3, hz + 14), -math.pi / 2 + 0.1, 5, 12, C['glow_hot'])
    STACKS.clear()
    for (sx, sy, top, w) in ((-38, 56, 420, 30), (32, 20, 438, 34), (48, 98, 398, 26)):
        zb = CRATER_Z - 4
        H = top - zb
        add_box(walls, (sx, sy, zb + H * 0.5), (w, w, H), C['wall_dk'], rz=0.2, bottom=False, taper=0.72)
        for f in (0.35, 0.7):
            ww = w * (1 - 0.28 * f) + 2.4
            add_box(iron, (sx, sy, zb + H * f), (ww, ww, 4), C['bronze'], rz=0.2, bottom=False)
        tw = w * 0.72
        add_box(walls, (sx, sy, top + 3), (tw + 6, tw + 6, 6), C['wall_hi'], rz=0.2, bottom=False)
        for i in range(4):
            a = 0.2 + TAU * i / 4 + math.pi / 4
            r2 = (tw + 6) * 0.62
            add_box(walls, (sx + math.cos(a) * r2, sy + math.sin(a) * r2, top + 9), (4.5, 4.5, 6), C['wall_hi'], rz=0.2,
                    bottom=False)
        # glowing throat
        add_box(glow, (sx, sy, top + 5.2), (tw, tw, 2.0), C['glow_hot'], rz=0.2, bottom=False, shade=False)
        STACKS.append(Vector((sx, sy, top + 8)))
    # crater lava lake around the hall
    n = 28
    zl = LAKE_Z
    cen = lava.verts.new((RIM_C.x, RIM_C.y, zl))
    ring = []
    for i in range(n):
        a = TAU * i / n
        r = RIM_R - 18
        ring.append(lava.verts.new((RIM_C.x + math.cos(a) * r, RIM_C.y + math.sin(a) * r, zl)))
    lay = lava.loops.layers.color['Col']
    for i in range(n):
        f = lava.faces.new((cen, ring[i], ring[(i + 1) % n]))
        for l in f.loops:
            l[lay] = (*(C['lava_core'] if l.vert is cen else C['lava_mid']), 1.0)
    # walls descending the spurs from the rim to the face helmet (follow the terrain)
    for sgn, ti in ((-1, 7), (1, 10)):
        a0 = pts[ti]
        end = Vector((sgn * (FACE_W + 6), FACE_Y + 14))
        n = 7
        prev = None
        for k in range(n + 1):
            q = a0.lerp(end, k / n)
            q += Vector((sgn * 22 * math.sin(math.pi * k / n), 0))
            zq = ground(q.x, q.y)
            if prev is not None:
                pq, pz = prev
                mid = (pq + q) / 2
                d = q - pq
                rz = math.atan2(d.y, d.x)
                zt = max(pz, zq) + 16
                zb = min(pz, zq) - 8
                add_box(walls, (mid.x, mid.y, (zt + zb) / 2), (d.length + 3, 8, zt - zb), C['wall'], rz=rz,
                        bottom=False)
                battlement(walls, pq, q, zt, 2.0, C['wall_hi'], every=8.0, mh=3.2)
                ond = math.atan2(d.x * sgn * -1, -d.y * sgn * -1)
            if 0 < k < n and k % 3 == 0:
                tower(walls, glow, iron, q.x, q.y, zq - 6, 40, 10, C['wall'], n=6, rz=0.3, windows=2,
                      face_dir=-math.pi / 2)
            prev = (q, zq)

STACKS = []

# ------------------------------------------------------------------------------------------------ the face
def build_face(face, glow, iron, lava):
    y0 = FACE_Y
    x0, x1, py0, py1, pz = PLAZA
    zb = MOAT_Z - 10
    D = 46.0          # slab depth, back buried in the massif

    def blk(cx, cz, w, h, jut, col, y=None, rz=0.0, taper=1.0, rx=0.0, ty=None):
        yy = (y0 if y is None else y) - jut / 2
        add_box(face, (cx, yy + D / 2 - (D - jut) / 2 * 0, cz), (w, jut, h), col, rz=rz, rx=rx, taper=taper,
                bottom=False, taper_y=ty)

    # main slab: stepped, wider at the base
    for (z0, z1, w, dd) in ((zb, 104, 2 * FACE_W + 26, D + 6), (104, 196, 2 * FACE_W, D), (196, 262, 2 * FACE_W - 18, D)):
        add_box(face, (0, y0 + dd / 2, (z0 + z1) / 2), (w, dd, z1 - z0), C['face'], bottom=False)
    # cheeks (rounded with two steps)
    for s in (-1, 1):
        add_box(face, (s * 56, y0 - 4, 120), (50, 8, 70), C['face'], bottom=False, rz=s * 0.06)
        add_box(face, (s * 52, y0 - 9, 128), (34, 6, 44), C['face_hi'], bottom=False, rz=s * 0.06)
    # chin / beard braids under the mouth with bronze rings
    for i, bx in enumerate((-30, -15, 15, 30)):
        h = 30 + (6 if abs(bx) < 20 else 0)
        add_box(face, (bx, y0 - 5, MOUTH_Z0 - h / 2), (12, 10, h), mul(C['face'], 0.95), bottom=False, taper=0.7)
        add_box(iron, (bx, y0 - 5, MOUTH_Z0 - h * 0.55), (11, 11.6, 3.2), C['bronze'], bottom=False)
    # mouth: dark recess, lips
    mz = (MOUTH_Z0 + MOUTH_Z1) / 2
    add_box(face, (0, y0 + 12, mz), (2 * MOUTH_W, 4, MOUTH_Z1 - MOUTH_Z0), C['face_dk'], bottom=False)   # back wall
    for s in (-1, 1):   # inner side walls
        add_box(face, (s * (MOUTH_W + 1), y0 + 2, mz), (2, 22, MOUTH_Z1 - MOUTH_Z0), C['face_dk'], bottom=False)
    add_box(face, (0, y0 - 6, MOUTH_Z1 + 4), (2 * MOUTH_W + 22, 14, 9), C['face_hi'], bottom=False)     # upper lip
    add_box(face, (0, y0 - 3, MOUTH_Z0 - 3), (2 * MOUTH_W + 14, 8, 6), C['face_hi'], bottom=False)      # lower lip
    # teeth: square stone teeth hanging from the upper lip (gate portcullis look)
    for i in range(6):
        tx = -MOUTH_W + 7 + i * (2 * MOUTH_W - 14) / 5
        add_box(face, (tx, y0 - 1, MOUTH_Z1 - 4), (7, 6, 8), C['face_hi'], bottom=False, taper=0.6)
    # moustache: two heavy swept slabs
    for s in (-1, 1):
        add_box(face, (s * 30, y0 - 10, MOUTH_Z1 + 14), (54, 16, 14), C['face_hi'], rz=0, ry=s * 0.22, bottom=False)
        add_box(face, (s * 60, y0 - 8, MOUTH_Z1 + 2), (20, 12, 20), C['face_hi'], ry=s * -0.5, bottom=False)
    # nose: big wedge
    add_box(face, (0, y0 - 12, 168), (26, 24, 44), C['face'], bottom=False, taper=0.55, taper_y=0.4)
    add_box(face, (0, y0 - 14, 149), (34, 22, 10), C['face_hi'], bottom=False)
    # eyes: deep sockets with ember glow
    for s in (-1, 1):
        ex = s * 34
        add_box(face, (ex, y0 - 2, 186), (30, 4, 16), C['face_dk'], bottom=False)
        window(glow, (ex, y0 - 4.3, 186), -math.pi / 2, 22, 11, C['glow_hot'])
        add_box(face, (ex, y0 - 5, 178), (32, 10, 4), C['face_hi'], bottom=False)   # lower lid
    # brow: one heavy ridge, slanted inward (stern)
    for s in (-1, 1):
        add_box(face, (s * 34, y0 - 12, 200), (44, 24, 11), C['face_hi'], ry=s * 0.16, bottom=False)
    add_box(face, (0, y0 - 9, 206), (2 * FACE_W - 10, 16, 8), C['face'], bottom=False)
    # helmet: banded dome of steps + crest + cheek guards
    for k, (z, w, jut) in enumerate(((216, 2 * FACE_W - 6, 18), (228, 2 * FACE_W - 26, 14), (240, 2 * FACE_W - 52, 11),
                                       (252, 2 * FACE_W - 84, 9), (262, 64, 7))):
        add_box(face, (0, y0 - jut / 2 + 4, z), (w, jut + 8 + D * 0.6, 12), C['face'] if k % 2 else C['face_hi'],
                bottom=False)
    add_box(iron, (0, y0 - 9, 214.5), (2 * FACE_W - 2, 6, 4), C['bronze'], bottom=False)       # helmet band
    for i in range(9):   # rivets
        add_box(iron, (-72 + i * 18, y0 - 12.5, 214.5), (3, 2, 3), C['bronze'], bottom=False)
    for k in range(5):   # crest fin
        add_box(face, (0, y0 + 2 + k * 10, 272 + k * 4 - (k * k) * 1.2), (12, 12, 18), C['face_hi'], bottom=False,
                taper=0.6)
    for s in (-1, 1):    # cheek guards / helmet wings
        add_box(face, (s * (FACE_W + 4), y0 + 2, 200), (20, 30, 52), C['face'], ry=s * 0.12, bottom=False, taper=0.8)
        add_box(face, (s * (FACE_W + 14), y0 + 4, 232), (18, 24, 30), C['face_hi'], ry=s * -0.5, bottom=False,
                taper=0.5)
    # glowing ember sigil on the helmet: invented "anvil-and-ring" (bronze ring + glowing core)
    add_box(iron, (0, y0 - 22.5, 236), (14, 3, 14), C['bronze'], bottom=False, ry=math.pi / 4)
    window(glow, (0, y0 - 24.2, 236), -math.pi / 2, 6, 6, C['glow_hot'])

    # gate doors deep in the mouth with a glowing slit, and the walkway inside the mouth
    add_box(iron, (-10.5, y0 + 9.5, MOUTH_Z0 + 16), (20, 2.4, 32), C['wood'], bottom=False)
    add_box(iron, (10.5, y0 + 9.5, MOUTH_Z0 + 16), (20, 2.4, 32), C['wood'], bottom=False)
    for zz in (MOUTH_Z0 + 6, MOUTH_Z0 + 16, MOUTH_Z0 + 26):
        add_box(iron, (0, y0 + 8.0, zz), (42, 1.2, 2.2), C['iron'], bottom=False)
    window(glow, (0, y0 + 8.2, MOUTH_Z0 + 16), -math.pi / 2, 1.6, 30, C['glow_hot'])
    add_box(face, (0, y0 + 1, MOUTH_Z0 - 1.5), (22, 22, 3), C['pave'], bottom=False)

    # lava trough in the mouth on both sides of the walkway, spilling over the lip as two falls into the moat
    lay = lava.loops.layers.color['Col']
    for s in (-1, 1):
        xa, xb = s * 12, s * (MOUTH_W - 2)
        add_quad(lava, [(xa, y0 + 10, MOUTH_Z0 - 0.5), (xa, y0 - 7, MOUTH_Z0 - 0.5), (xb, y0 - 7, MOUTH_Z0 - 0.5),
                        (xb, y0 + 10, MOUTH_Z0 - 0.5)], C['lava_mid']).normal_update()
        # the fall: a curved ribbon, widening, hugging the chin
        rows = []
        for k in range(13):
            u = k / 12
            yy = y0 - 7 - 14 * math.sin(u * math.pi * 0.5) - 3 * u
            zz = MOUTH_Z0 - 0.5 - (MOUTH_Z0 - MOAT_Z) * u ** 1.3
            hw = 8 + 7 * u
            cx = s * (26 + 6 * u)
            rows.append(((cx - hw, yy, zz), (cx, yy - 1.2, zz), (cx + hw, yy, zz)))
        for k in range(12):
            for j in range(2):
                vs = [lava.verts.new(rows[k][j]), lava.verts.new(rows[k][j + 1]), lava.verts.new(rows[k + 1][j + 1]),
                      lava.verts.new(rows[k + 1][j])]
                f = lava.faces.new(vs)
                for l in f.loops:
                    edge = abs(l.vert.co.x - s * (26 + 6 * k / 12)) / 15
                    band = 0.45 * (0.5 + 0.5 * math.sin(l.vert.co.z * 0.55 + l.vert.co.x * 0.3))
                    l[lay] = (*mix(C['lava_core'], C['lava_edge'], min(1.0, edge ** 1.5 * 1.2 + band)), 1.0)
                f.normal_update()
                if f.normal.y > 0:
                    f.normal_flip()

    # cog wheel on the right cheek (gate mechanism) and the drawbridge chains
    cx, cz = 74, 118
    rr = 21
    nteeth = 12
    for i in range(nteeth):
        a = TAU * i / nteeth
        add_box(iron, (cx + math.cos(a) * rr, y0 - 15, cz + math.sin(a) * rr), (6, 5, 7), C['iron'], ry=-a,
                bottom=False)
    ring = []
    n = 16
    for i in range(n):
        a = TAU * i / n
        ring.append((math.cos(a), math.sin(a)))
    for i in range(n):
        a1, a2 = ring[i], ring[(i + 1) % n]
        for (r0, r1, yy) in ((rr - 4, rr + 0.5, y0 - 17.5),):
            add_quad(iron, [(cx + a1[0] * r0, yy, cz + a1[1] * r0), (cx + a2[0] * r0, yy, cz + a2[1] * r0),
                            (cx + a2[0] * r1, yy, cz + a2[1] * r1), (cx + a1[0] * r1, yy, cz + a1[1] * r1)],
                     mul(C['iron'], 1.2)).normal_update()
    for i in range(4):   # spokes
        a = TAU * i / 4 + 0.3
        add_box(iron, (cx + math.cos(a) * rr * 0.45, y0 - 16, cz + math.sin(a) * rr * 0.45), (rr * 0.9, 2.5, 3.2),
                C['iron'], ry=-a, bottom=False)
    add_box(iron, (cx, y0 - 17, cz), (8, 6, 8), C['bronze'], bottom=False)
    add_box(face, (cx, y0 - 8, cz), (rr * 2 + 14, 12, rr * 2 + 14), C['face_dk'], bottom=False, ry=0.785)  # socket
    # drawbridge chains: from the bridge's outer end up into the moustache
    for s in (-1, 1):
        a = Vector((s * 9, BRIDGE_END_Y - 2, BRIDGE_TOP + 1))
        b = Vector((s * 16, y0 - 14, MOUTH_Z1 + 10))
        chain(iron, a, b, 2.8)

def chain(iron, a, b, link):
    d = b - a
    L = d.length
    n = int(L / link)
    rz = math.atan2(d.y, d.x)
    pitch = math.atan2(d.z, math.hypot(d.x, d.y))
    for i in range(n):
        q = a.lerp(b, (i + 0.5) / n)
        sag = math.sin(math.pi * (i + 0.5) / n) * L * 0.03
        q.z -= sag
        flat = (i % 2) == 0
        add_box(iron, q, (link * 1.25, 0.7 if flat else 1.5, 1.5 if flat else 0.7), C['iron'], rz=rz, ry=-pitch,
                bottom=True, shade=True)

BRIDGE_END_Y = MOAT_Y1 + 1.0
BRIDGE_TOP = MOUTH_Z0 - 1.5

# ------------------------------------------------------------------------------------------------ plaza, bridge, moat, road
def build_approach(walls, glow, iron, lava, rocks):
    x0, x1, y0, y1, pz = PLAZA
    lay = lava.loops.layers.color['Col']
    # plaza: paved top + battered retaining wall down to the terrain
    zlow = min(ground(x0, y0), ground(x1, y0), ground(0, y0)) - 8
    add_box(walls, ((x0 + x1) / 2, (y0 + y1) / 2, (pz + zlow) / 2), (x1 - x0, y1 - y0, pz - zlow), C['wall'],
            bottom=False, taper=1.0)
    add_box(walls, ((x0 + x1) / 2, (y0 + y1) / 2, pz + 0.3), (x1 - x0 - 2, y1 - y0 - 2, 0.6), C['pave'],
            bottom=False)
    # paving pattern: darker squares
    for i in range(-5, 6):
        for j in range(3):
            if (i + j) % 2:
                add_box(walls, (i * 20, y0 + 16 + j * 22, pz + 0.75), (17, 17, 0.4), C['pave_dk'], bottom=False)
    # buttresses on the front wall
    for bx in (-110, -70, 70, 110):
        zg = ground(bx, y0 - 6) - 6
        add_box(walls, (bx, y0 - 3, (pz + zg) / 2), (9, 8, pz - zg), C['wall_dk'], bottom=False, taper=0.85)
    # parapet along the plaza front & sides (gap at the road)
    for (a, b) in (((x0, y0), (-12, y0)), ((12, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):
        a, b = Vector(a), Vector(b)
        d = b - a
        mid = (a + b) / 2
        add_box(walls, (mid.x, mid.y, pz + 2.2), (d.length + 2, 2.4, 4.4), C['wall_hi'], rz=math.atan2(d.y, d.x),
                bottom=False)
    # gate posts at the road entrance with braziers
    for s in (-1, 1):
        add_box(walls, (s * 14, y0, pz + 7), (6, 6, 14), C['wall_hi'], bottom=False)
        add_box(iron, (s * 14, y0, pz + 15), (6, 6, 2.5), C['iron'], bottom=False, taper=1.4)
        add_box(glow, (s * 14, y0, pz + 17.2), (4.2, 4.2, 2.4), C['glow_hot'], bottom=False, taper=0.4, shade=False)
    # moat: lava strip between the plaza and the face, stone kerbs; ends open into the channels
    mz = MOAT_Z
    wall_y = (MOAT_Y0 + MOAT_Y1) / 2
    add_quad(lava, [(-FACE_W - 30, MOAT_Y0, mz), (FACE_W + 30, MOAT_Y0, mz), (FACE_W + 30, MOAT_Y1, mz),
                    (-FACE_W - 30, MOAT_Y1, mz)], C['lava_mid']).normal_update()
    # bright core band along the moat
    add_quad(lava, [(-FACE_W - 30, wall_y - 3, mz + 0.15), (FACE_W + 30, wall_y - 3, mz + 0.15),
                    (FACE_W + 30, wall_y + 3, mz + 0.15), (-FACE_W - 30, wall_y + 3, mz + 0.15)],
             C['lava_core']).normal_update()
    add_box(walls, (0, MOAT_Y0 - 0.5, (pz + mz - 8) / 2), (2 * FACE_W + 60, 1.6, pz - mz + 8), C['wall_dk'],
            bottom=False)
    # crust plates on the moat
    rr = random.Random(77)
    for k in range(12):
        x = rr.uniform(-FACE_W - 20, FACE_W + 20)
        if abs(x) < 14:
            continue
        add_prism(rocks, (x, rr.uniform(MOAT_Y0 + 3, MOAT_Y1 - 3), mz - 0.4), rr.uniform(1.8, 3.6), 5, 1.2,
                  C['crust'], rz=rr.uniform(0, 6), top_col=mul(C['crust'], 1.5))
    # bridge: stair-ramp from the plaza up over the moat, arch below, drawbridge to the mouth
    by0, by1 = BRIDGE_Y0, MOAT_Y0 - 1
    steps = 14
    for k in range(steps):
        u0 = k / steps
        yy = by0 + (by1 - by0) * (k + 0.5) / steps
        zt = pz + (BRIDGE_TOP - 1.5 - pz) * ((k + 1) / steps)
        add_box(walls, (0, yy, (zt + pz) / 2), (18, (by1 - by0) / steps + 0.2, zt - pz), C['pave'] if k % 2 else
                mul(C['pave'], 0.9), bottom=False)
    # span over the moat
    add_box(walls, (0, (MOAT_Y0 + MOAT_Y1) / 2 - 0.5, BRIDGE_TOP - 4), (18, MOAT_Y1 - MOAT_Y0 + 2, 6), C['wall_hi'],
            bottom=False)
    for s in (-1, 1):   # arch piers and parapets
        add_box(walls, (s * 8, MOAT_Y0 - 1, (BRIDGE_TOP + mz - 6) / 2), (4, 4, BRIDGE_TOP - mz + 6), C['wall_dk'],
                bottom=False)
        for k in range(0, steps, 2):
            yy = by0 + (by1 - by0) * (k + 1) / steps
            zt = pz + (BRIDGE_TOP - 1.5 - pz) * ((k + 1) / steps)
            add_box(walls, (s * 9.6, yy, zt + 2), (1.8, (by1 - by0) / steps * 2 + 0.2, 4), C['wall_hi'],
                    bottom=False)
        # lantern posts at the bridge foot and top
        for (yy, zz) in ((by0 + 1, pz), (by1 - 2, BRIDGE_TOP - 1.5)):
            lantern(iron, glow, (s * 11.5, yy, zz), h=9)
    # drawbridge (wood, iron bands), lowered
    add_box(iron, (0, (MOAT_Y1 + FACE_Y) / 2 - 1.5, BRIDGE_TOP - 0.5), (16, MOAT_Y1 - FACE_Y + 11, 1.4), C['wood'],
            bottom=True)
    for k in range(3):
        add_box(iron, (0, MOAT_Y0 + 2 + k * 6, BRIDGE_TOP + 0.3), (16.4, 1.0, 0.4), C['iron'], bottom=False)

    # switchback road: paved ramps on a stone bed with a downhill kerb and lanterns
    for i in range(len(ROAD) - 1):
        a, b = ROAD[i], ROAD[i + 1]
        mid = (a + b) / 2
        d = b - a
        L2 = math.hypot(d.x, d.y)
        rz = math.atan2(d.y, d.x)
        side = Vector((-d.y, d.x, 0)).normalized()
        g = min(ground(mid.x + side.x * s * ROAD_W, mid.y + side.y * s * ROAD_W) for s in (-1, 0, 1))
        zb = min(g, mid.z) - 4
        pitch = math.atan2(d.z, L2)
        add_box(walls, (mid.x, mid.y, (mid.z + 0.6 + zb) / 2), (L2 + 1.5, 2 * ROAD_W + 2, mid.z + 0.6 - zb),
                C['pave'] if i % 2 else mul(C['pave'], 0.92), rz=rz, bottom=False)
        # kerb on the downhill side
        zl, zr = ground(mid.x + side.x * 14, mid.y + side.y * 14), ground(mid.x - side.x * 14, mid.y - side.y * 14)
        s = -1 if zl > zr else 1
        k = mid + side * (ROAD_W + 0.3) * s
        add_box(walls, (k.x, k.y, mid.z + 1.6), (L2 + 1.2, 1.6, 3.2), C['wall_hi'], rz=rz, ry=-pitch, bottom=False)
        if i % 4 == 2:
            lq = mid + side * (ROAD_W + 2.5) * s
            lantern(iron, glow, (lq.x, lq.y, mid.z), h=8)

def lantern(iron, glow, base, h=8.0):
    x, y, z = base
    add_box(iron, (x, y, z + 0.6), (2.4, 2.4, 1.2), C['iron'], bottom=False)
    add_box(iron, (x, y, z + h / 2), (0.9, 0.9, h), C['iron'], bottom=False)
    add_box(glow, (x, y, z + h + 1.3), (2.2, 2.2, 2.6), C['glow'], shade=False)
    add_box(iron, (x, y, z + h + 3.0), (3.0, 3.0, 0.9), C['iron'], taper=0.4, bottom=False)
    LIGHTS.append((x, y, z + h + 1.3))

LIGHTS = []

# ------------------------------------------------------------------------------------------------ lava channels + pools
def build_channels(lava, rocks):
    lay = lava.loops.layers.color['Col']
    for ci, pts in enumerate(CHANNELS):
        rows = []
        n = len(pts)
        for i, p in enumerate(pts):
            u = i / (n - 1)
            a = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
            tng = a.normalized()
            nrm = Vector((-tng.y, tng.x))
            w = 6 + 4 * u + 1.5 * math.sin(i * 0.9 + ci)
            row = []
            for k, e in ((-1.0, 1.0), (0.0, 0.0), (1.0, 1.0)):
                q = p + nrm * (w * k)
                z = MOAT_Z if i == 0 else ground(q.x, q.y) + 1.2 - 0.6 * abs(k)
                row.append((lava.verts.new((q.x, q.y, z)), e))
            rows.append(row)
        for i in range(n - 1):
            for k in range(2):
                vs = (rows[i][k][0], rows[i][k + 1][0], rows[i + 1][k + 1][0], rows[i + 1][k][0])
                f = lava.faces.new(vs)
                for l in f.loops:
                    e = [r[1] for r in rows[i] + rows[i + 1] if r[0] is l.vert][0]
                    l[lay] = (*mix(mix(C['lava_core'], C['lava_mid'], 0.55), C['lava_edge'], e), 1.0)
                f.normal_update()
                if f.normal.z < 0:
                    f.normal_flip()
        # basalt kerbs along the channel (chunky stones)
        rr = random.Random(30 + ci)
        for i in range(1, n - 1, 2):
            p = pts[i]
            tng = (pts[i + 1] - pts[i - 1]).normalized()
            nrm = Vector((-tng.y, tng.x))
            for s in (-1, 1):
                q = p + nrm * s * (15 + rr.uniform(0, 4))
                add_prism(rocks, (q.x, q.y, ground(q.x, q.y) - 2), rr.uniform(3, 6), 5, rr.uniform(4, 9),
                          mul(C['bas_b'], rr.uniform(0.9, 1.15)), rz=rr.uniform(0, 6),
                          top_col=mix(C['bas_b'], C['ash'], 0.4), taper=0.7)
        # pool at the foot
        pc = pts[-1]
        cz = ground(pc.x, pc.y) + 1.0
        nn = 14
        cen = lava.verts.new((pc.x, pc.y, cz))
        ring = []
        for i in range(nn):
            a = TAU * i / nn
            r = 34 * (0.85 + 0.3 * vnoise(math.cos(a) * 2 + ci * 4, math.sin(a) * 2, 51))
            ring.append(lava.verts.new((pc.x + math.cos(a) * r * 1.2, pc.y + math.sin(a) * r, cz)))
        for i in range(nn):
            f = lava.faces.new((cen, ring[i], ring[(i + 1) % nn]))
            for l in f.loops:
                l[lay] = (*(C['lava_core'] if l.vert is cen else C['lava_edge']), 1.0)
        for k in range(4):
            a = rr.uniform(0, TAU)
            add_prism(rocks, (pc.x + math.cos(a) * 16, pc.y + math.sin(a) * 12, cz - 0.6), rr.uniform(4, 8), 6, 1.8,
                      C['crust'], rz=rr.uniform(0, 6), top_col=mul(C['crust'], 1.4))

# ------------------------------------------------------------------------------------------------ crags, horn, boulders
def build_crags(rocks):
    rr = random.Random(800)

    def rcol(c, f, rnd):
        col = C['bas_b'] if rnd.random() > 0.4 else C['bas_a']
        if f.normal.z > 0.6:
            col = mix(col, C['ash'], 0.55)
        return mul(col, 0.9 + 0.2 * rnd.random())

    # east horn: a cluster of tall leaning basalt fangs
    for k, (dx, dy, h, r, lean) in enumerate(((0, 0, 92, 26, 0.10), (-22, 14, 64, 20, -0.15), (20, -16, 58, 18, 0.22),
                                              (-8, -26, 40, 16, -0.05), (30, 18, 46, 15, 0.30), (-36, -6, 34, 14, -0.3))):
        x, y = HORN.x + dx, HORN.y + dy
        z = ground(x, y) - 8
        add_prism(rocks, (x, y, z), r, 5, h + 8, mul(C['bas_b'], 0.95 + 0.04 * k), rz=k * 1.3,
                  top_tilt=(lean, -lean * 0.5), taper=0.25, cap=True, top_col=C['ash'])
    # jagged crags along the spur crests and the rim outside the walls
    for a, amp, w in SPURS:
        for j in range(3):
            t = 0.35 + j * 0.16 + rr.uniform(-0.04, 0.04)
            th = a + rr.uniform(-0.04, 0.04)
            R = massif_R(th)
            d = R * t
            x, y = MC.x + math.cos(th) * d, MC.y + math.sin(th) * d
            if -150 < x < 150 and y < -150:
                continue
            g = ground(x, y)
            h = rr.uniform(18, 40) * (1.3 - t)
            add_prism(rocks, (x, y, g - 6), rr.uniform(9, 16), rr.choice((4, 5)), h + 6, mul(C['bas_b'], rr.uniform(0.85, 1.1)),
                      rz=rr.uniform(0, 6), top_tilt=(rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4)), taper=0.35,
                      top_col=mix(C['bas_b'], C['ash'], 0.5))
    # big fangs on the flanks and the west shoulder: they make the silhouette jagged from the city
    for k, (x, y, h, r, lean) in enumerate(((-250, 70, 70, 20, -0.2), (-232, 44, 46, 15, 0.25), (-272, 92, 40, 14, -0.4),
                                            (-160, 120, 52, 16, 0.15), (-330, 10, 30, 14, -0.3), (140, -40, 44, 15, 0.2),
                                            (300, 20, 36, 15, 0.35), (-120, -110, 40, 14, -0.2), (110, 170, 48, 16, 0.1),
                                            (-60, 170, 42, 15, -0.15), (250, 150, 40, 14, 0.25))):
        g = ground(x, y)
        add_prism(rocks, (x, y, g - 8), r, 5, h + 8, mul(C['bas_b'], 0.9 + 0.03 * (k % 4)), rz=k * 1.7,
                  top_tilt=(lean, lean * 0.3), taper=0.22, top_col=C['ash'])
    # rocky buttresses flanking the face slab (blend it into the mountain)
    for s in (-1, 1):
        for k in range(4):
            x = s * (FACE_W + 18 + k * 12)
            y = FACE_Y + 10 + k * 14
            g = ground(x, y)
            add_prism(rocks, (x, y, min(g, MOAT_Z) - 10), 16 - k * 1.5, 5, 150 - k * 22 + (g - 70) * 0.3,
                      mul(C['bas_b'], 0.9 + 0.05 * k), rz=k + s, taper=0.45, top_tilt=(s * 0.2, 0.1),
                      top_col=mix(C['bas_b'], C['ash'], 0.5))
    # boulders around the base and along the road
    for i in range(18):
        a = rr.uniform(-math.pi, math.pi)
        th = a
        d = massif_R(th) * rr.uniform(0.75, 1.08)
        x, y = MC.x + math.cos(th) * d, MC.y + math.sin(th) * d
        p = Vector((x, y))
        if seg_dist(p, ROAD2)[0] < 18 or any(seg_dist(p, ch)[0] < 22 for ch in CHANNELS):
            continue
        rad = rr.uniform(5, 14)
        add_blob(rocks, (x, y, ground(x, y) + rad * 0.1), rad, rcol, subdiv=1,
                 squash=(1.0, rr.uniform(0.7, 1.0), rr.uniform(0.5, 0.8)), jitter=0.3, seed=900 + i)
    # basalt columns beside the road (near detail)
    for k, t in enumerate((0.15, 0.42, 0.66)):
        i = int(t * (len(ROAD) - 1))
        p = ROAD[i]
        d = ROAD[i + 1] - p
        side = Vector((-d.y, d.x)).normalized()
        for c in range(6):
            q = Vector((p.x, p.y)) + side * (18 + c * 2.5) * (1 if k % 2 else -1) + Vector((rr.uniform(-6, 6), rr.uniform(-6, 6)))
            add_prism(rocks, (q.x, q.y, ground(q.x, q.y) - 3), rr.uniform(2.4, 3.4), 6, rr.uniform(8, 22),
                      mul(C['bas_b'], rr.uniform(0.9, 1.15)), rz=rr.uniform(0, 1),
                      top_tilt=(rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2)), top_col=mix(C['bas_b'], C['ash'], 0.45))

# ------------------------------------------------------------------------------------------------ smoke
def build_smoke(smoke):
    """Each stack vents a column of separate billows: a puff = 3 overlapping lumps, puffs grow, drift east and
    leave visible gaps, so the column reads as puffing smoke, not as one solid sausage."""
    rr = random.Random(650)
    zmin, zmax = 420, 720

    def colf(c, f, rnd):
        hgt = max(0.0, min(1.0, (c.z - zmin) / (zmax - zmin)))
        col = mix(C['smoke_lo'], C['smoke_hi'], 0.45 + 0.55 * hgt ** 0.5)
        if f.normal.z < -0.2:
            col = mix(col, C['smoke_warm'], max(0.0, -f.normal.z - 0.35) * (1.0 - hgt) ** 3 * 1.4)
        elif f.normal.z > 0.5:
            col = mix(col, C['smoke_hi'], 0.35)
        return mul(col, 0.96 + 0.08 * rnd.random())
    for si, top in enumerate(STACKS):
        n = (5, 6, 4)[si]
        x, y, z = top.x, top.y, top.z
        prev_r = 6.0
        for k in range(n):
            rad = 11 + k * 7.5
            z += prev_r * 0.55 + rad * 0.6 + 3
            x += 4 + k * 6
            y += 1.5
            prev_r = rad
            add_blob(smoke, (x, y, z), rad, colf, subdiv=2 if rad > 26 else 1, squash=(1.15, 1.0, 0.8), jitter=0.16,
                     seed=600 + si * 10 + k)
            for j in range(2):
                a = rr.uniform(0, TAU) if j == 0 else a + math.pi * 0.9
                add_blob(smoke, (x + math.cos(a) * rad * 0.62, y + math.sin(a) * rad * 0.62, z + rad * rr.uniform(-0.1, 0.35)),
                         rad * rr.uniform(0.55, 0.7), colf, subdiv=1, squash=(1, 1, 0.85), jitter=0.15,
                         seed=700 + si * 10 + k * 3 + j)

# ------------------------------------------------------------------------------------------------ main build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = {
        'masyw': mat_vc('M_Bazalt', 0.92), 'skaly': mat_vc('M_Skala', 0.9), 'mury': mat_vc('M_Mur', 0.85),
        'oblicze': mat_vc('M_Oblicze', 0.85), 'zelazo': mat_vc('M_Zelazo', 0.55), 'dym': mat_vc('M_Dym', 1.0),
        'lawa': mat_vc('M_Lawa', 0.5, emit=True, strength=3.5), 'ogien': mat_vc('M_Ogien', 0.4, emit=True, strength=8.0),
    }
    massif = build_massif()
    G.bvh = BVHTree.FromBMesh(massif)
    rocks, walls, face, iron, glow, lava, smoke = (new_bm() for _ in range(7))
    build_fortress(walls, glow, iron, lava, smoke)
    build_approach(walls, glow, iron, lava, rocks)
    build_face(face, glow, iron, lava)
    build_channels(lava, rocks)
    build_crags(rocks)
    build_smoke(smoke)
    objs = [
        to_obj(massif, 'Wulkan_Masyw', [M['masyw']]),
        to_obj(rocks, 'Wulkan_Skaly', [M['skaly']]),
        to_obj(walls, 'Wulkan_Mury', [M['mury']]),
        to_obj(face, 'Wulkan_Oblicze', [M['oblicze']]),
        to_obj(iron, 'Wulkan_Zelazo', [M['zelazo']]),
        to_obj(smoke, 'Wulkan_Dym', [M['dym']]),
        to_obj(lava, 'Wulkan_Lawa', [M['lawa']]),
        to_obj(glow, 'Wulkan_Ogien', [M['ogien']]),
    ]
    for p in bpy.data.objects['Wulkan_Dym'].data.polygons:
        p.use_smooth = True
    total = 0
    for o in objs:
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        total += n
        print(f'TRIS {o.name}: {n}')
    print(f'TRIS TOTAL: {total}')
    xs = [v.co for o in objs for v in o.data.vertices]
    print('BOUNDS x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f' % (min(v.x for v in xs), max(v.x for v in xs),
          min(v.y for v in xs), max(v.y for v in xs), min(v.z for v in xs), max(v.z for v in xs)))
    xs = [v.co for o in objs if o.name != 'Wulkan_Dym' for v in o.data.vertices if v.co.z > 1]
    print('SOLID x %.0f..%.0f y %.0f..%.0f z max %.0f' % (min(v.x for v in xs), max(v.x for v in xs),
          min(v.y for v in xs), max(v.y for v in xs), max(v.z for v in xs)))
    return objs

def export(objs):
    for o in bpy.context.scene.objects:
        o.select_set(o in objs)
    path = os.path.join(HERE, f'{VER}.glb')
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True)
    try:
        bpy.ops.export_scene.gltf(**kw, export_vertex_color='ACTIVE')
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    print('GLB', path, os.path.getsize(path))

# ------------------------------------------------------------------------------------------------ render setup (not exported)
HAZE = srgb('#8A9AC0')

def add_fog(mat, k=0.00012):
    nt = mat.node_tree
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    src = out.inputs['Surface'].links[0].from_socket
    cam = nt.nodes.new('ShaderNodeCameraData')
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = -k
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'EXPONENT'
    m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'SUBTRACT'; m3.inputs[0].default_value = 1.0
    m4 = nt.nodes.new('ShaderNodeMath'); m4.operation = 'MULTIPLY'; m4.inputs[1].default_value = 0.8
    nt.links.new(cam.outputs['View Distance'], m1.inputs[0])
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(m2.outputs[0], m3.inputs[1])
    nt.links.new(m3.outputs[0], m4.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*HAZE, 1); em.inputs['Strength'].default_value = 0.6
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(m4.outputs[0], mx.inputs[0])
    nt.links.new(src, mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])

def setup_render():
    import addon_utils
    addon_utils.enable('cycles', default_set=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 3
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = 50 if QUICK else 100
    try:
        sc.view_settings.view_transform = 'Standard'
        sc.view_settings.look = 'Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.3
    w = bpy.data.worlds.new('Dusk')
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    bg = nt.nodes.get('Background')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (*srgb('#A79AA8'), 1)
    els[1].position, els[1].color = 0.65, (*srgb('#1A2240'), 1)
    e = els.new(0.08); e.color = (*srgb('#7A80A6'), 1)
    e = els.new(0.30); e.color = (*srgb('#34406A'), 1)
    sx = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sx.inputs[0])
    warm = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(sx.outputs['X'], warm.inputs[0])
    warm.inputs[1].default_value, warm.inputs[2].default_value = 0.0, -1.0
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
    nt.links.new(ramp.outputs['Color'], mixc.inputs[6])
    mixc.inputs[7].default_value = (*srgb('#D9946C'), 1)
    band = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(sep.outputs['Z'], band.inputs[0])
    band.inputs[1].default_value, band.inputs[2].default_value = 0.2, 0.0
    fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'
    nt.links.new(warm.outputs[0], fac.inputs[0]); nt.links.new(band.outputs[0], fac.inputs[1])
    f2 = nt.nodes.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; f2.inputs[1].default_value = 0.6
    nt.links.new(fac.outputs[0], f2.inputs[0])
    nt.links.new(f2.outputs[0], mixc.inputs[0])
    nt.links.new(mixc.outputs[2], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.15
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy = 5.5
    sun.data.color = srgb('#FFC9A6')
    sun.data.angle = math.radians(2)
    sun.rotation_euler = Vector((-0.85, -0.45, 0.32)).normalized().to_track_quat('Z', 'Y').to_euler()
    sc.collection.objects.link(sun)
    pb = new_bm()
    add_quad(pb, [(-14000, -14000, -5.5), (14000, -14000, -5.5), (14000, 14000, -5.5), (-14000, 14000, -5.5)], C['plain'])
    to_obj(pb, 'Plain', [bpy.data.materials['M_Bazalt']])
    pk = new_bm()
    for i, (x, y, h, rad) in enumerate(((-3600, 8200, 900, 1500), (-1500, 9400, 1250, 1700), (1600, 8800, 1050, 1500),
                                         (4100, 8000, 800, 1400), (-6200, 7600, 750, 1500), (6400, 9200, 1000, 1600))):
        n = 7
        top = pk.verts.new((x + 40, y, h))
        ring = [pk.verts.new((x + math.cos(TAU * j / n + i) * rad, y + math.sin(TAU * j / n + i) * rad * 0.7, -20)) for j in range(n)]
        mids = [pk.verts.new((x + (0.42 + 0.18 * math.sin(j * 2.3 + i)) * (r.co.x - x), y + 0.5 * (r.co.y - y),
                              h * (0.5 + 0.12 * math.cos(j * 1.7 + i)))) for j, r in enumerate(ring)]
        for j in range(n):
            k = (j + 1) % n
            f = pk.faces.new((top, mids[j], mids[k])); f.normal_update()
            paint(pk, f, srgb('#DCE5F0') if f.normal.x < 0.3 else srgb('#9DA9BC'))
            f = pk.faces.new((mids[j], ring[j], ring[k], mids[k])); f.normal_update()
            paint(pk, f, srgb('#5C6168') if f.normal.x < 0.2 else srgb('#4E545B'))
    to_obj(pk, 'Peaks', [bpy.data.materials['M_Bazalt']])
    hills = new_bm()
    rr = random.Random(1000)
    def hcol(c, f, rnd):
        return mul(mix(C['bas_b'], C['plain'], 0.4), 0.85 + 0.2 * rnd.random())
    for i in range(16):
        a = rr.uniform(0, TAU)
        d = rr.uniform(950, 1700)
        if ang_dist(a, -math.pi / 2) < 0.9:
            continue
        add_blob(hills, (math.cos(a) * d, math.sin(a) * d, -10), rr.uniform(80, 170), hcol, subdiv=1,
                 squash=(1.4, 1.0, rr.uniform(0.35, 0.6)), jitter=0.3, seed=1100 + i)
    to_obj(hills, 'Hills', [mat_vc('M_Hills', 0.95)])
    for m in bpy.data.materials:
        add_fog(m)
    # render-only lights (the same lights are listed for Roblox in WPISY)
    def pl(name, loc, e, col, size=4):
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'POINT'))
        o.data.energy = e
        o.data.color = srgb(col)
        o.data.shadow_soft_size = size
        o.location = loc
        sc.collection.objects.link(o)
    pl('L_crater', (RIM_C.x, RIM_C.y, LAKE_Z + 25), 6.0e6, '#FF7A30', 30)
    for mx in (-70, -30, 30, 70):
        pl(f'L_moat{mx}', (mx, (MOAT_Y0 + MOAT_Y1) / 2, MOAT_Z + 10), 2.5e5, '#FF7A30', 10)
    pl('L_fill', (-40, -420, 160), 1.2e6, '#8FA2D8', 40)
    pl('L_mouth', (0, FACE_Y - 6, MOUTH_Z0 + 10), 2.5e5, '#FF8A40', 6)
    for i, s in enumerate(STACKS):
        pl(f'L_stack{i}', (s.x, s.y, s.z - 2), 2.0e5, '#FF8A40', 6)
    for i, (x, y, z) in enumerate(LIGHTS):
        pl(f'L_lamp{i}', (x, y, z), 9000, '#FFB35C', 1)
    return sc

def traveller(x, y, z, face_dir=0.0):
    fig = new_bm()
    dark = srgb('#2A2830')
    cloak = srgb('#6B2A24')
    M = lambda dx, dy: (x + dx * math.cos(face_dir) - dy * math.sin(face_dir), y + dx * math.sin(face_dir) + dy * math.cos(face_dir))
    for s in (-0.35, 0.35):
        add_box(fig, (*M(s, 0), z + 1.1), (0.55, 0.6, 2.2), dark, rz=face_dir)
    add_box(fig, (*M(0, 0), z + 2.9), (1.6, 0.9, 1.9), srgb('#3A3540'), taper=0.85, rz=face_dir)
    add_box(fig, (*M(0, -0.45), z + 2.4), (1.9, 0.35, 2.9), cloak, taper=0.7, rz=face_dir)
    add_box(fig, (*M(0, 0), z + 4.3), (0.9, 0.9, 0.9), srgb('#C9A88A'), rz=face_dir)
    add_box(fig, (*M(1.1, 0.2), z + 2.6), (0.25, 0.25, 4.8), srgb('#3A2E25'), rz=face_dir)
    o = to_obj(fig, 'Traveller', [bpy.data.materials['M_Mur']])
    return o

def cam(name, loc, target, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    c.location = loc
    d = Vector(target) - Vector(loc)
    c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens
    c.data.clip_start = 0.5
    c.data.clip_end = 30000
    bpy.context.scene.collection.objects.link(c)
    return c

def render_all():
    sc = setup_render()
    ky = 4
    fz = PLAZA[4] + (BRIDGE_TOP - 1.5 - PLAZA[4]) * ((ky + 1) / 14)
    fy = BRIDGE_Y0 + (MOAT_Y0 - 1 - BRIDGE_Y0) * (ky + 0.5) / 14
    traveller(-2.5, fy, fz, face_dir=0.0)
    shots = {
        '1': cam('C_far', (-180, -2900, 80), (30, 0, 290), 58),
        '2': cam('C_34', (-500, -820, 470), (5, -70, 190), 31),
        '3': cam('C_near', (-9, PLAZA[2] + 3, PLAZA[4] + 6.5), (3, FACE_Y, 132), 18),
    }
    if '4' in ONLY:   # debug views, not in the montage
        shots['4'] = cam('C_ne', (900, 700, 520), (0, 40, 200), 30)
        shots['5'] = cam('C_top', (-150, -700, 900), (0, -60, 200), 30)
    for k, c in shots.items():
        if k not in ONLY:
            continue
        sc.camera = c
        sc.render.filepath = os.path.join(HERE, f'{VER}_raw_{k}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
    subprocess.run(['python3', os.path.join(HERE, 'post_b.py'), HERE, VER], check=False)

if __name__ == '__main__':
    objs = build()
    export(objs)
    if RENDER:
        render_all()
