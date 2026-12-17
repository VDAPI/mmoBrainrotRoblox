"""Wulkan – landmark of Spalone Pustkowia (swiat.wulkan). Procedural, fixed seed: every run gives the same model.

    /tmp/bpyenv/bin/python art/zespol/swiat/wulkan/build.py [--ver v01] [--no-render] [--only 1,2,3]

Writes <ver>.glb next to this file (Y up, 1 unit = 1 stud, base centre at origin; the lava flank faces -Y in Blender,
which is the side that must face the city in the south) and, unless --no-render, raw renders <ver>_raw_{1,2,3}.png that
post.py (system python3 + PIL) turns into <ver>_{1,2,3}.png (bloom) and <ver>_montaz.png (1280x1080).

Exported objects (one MeshPart each in Roblox):
  Wulkan_Stozek     basalt cone, terraced layers, crater, lava channels carved in   (vertex colour, M_Bazalt)
  Wulkan_Lawa       lava rivers, crater lake, base pools, glowing fissures, forge slot  (M_Lawa, emissive -> Neon)
  Wulkan_Pioropusz  stylised ash plume blobs                                        (vertex colour, M_Popiol)
  Wulkan_Ruiny      carved stair, ruined forge platform, waystones                  (vertex colour, M_Kamien)
  Wulkan_Skaly      basalt column clusters, boulders, lava crust plates             (vertex colour, M_Bazalt)
  Wulkan_Latarnie   lantern glass on stair / platform / waystones                   (M_Latarnia, emissive)
"""
import bpy, bmesh, sys, os, math, random, subprocess
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]
VER = argv[argv.index('--ver') + 1] if '--ver' in argv else 'v01'
RENDER = '--no-render' not in argv
ONLY = set(argv[argv.index('--only') + 1].split(',')) if '--only' in argv else {'1', '2', '3'}
SAMPLES = 32

random.seed(4507)
TAU = math.tau

# ------------------------------------------------------------------------------------------------ shape parameters
R = 410.0          # base radius where the cone meets the plain (base ~ 820 wide, skirt to ~1000)
H = 400.0          # crater rim height
RC = 78.0          # crater rim radius
PEXP = 1.32        # cone profile exponent (concave flare)
STEP = 30.0        # basalt layer height
NSEG = 80          # angular segments of the cone
LAVA_TH = -math.pi / 2          # breach / lava flank: south (-Y), towards the city
STAIR_TH = math.radians(-140)   # forge platform: south-west

# ------------------------------------------------------------------------------------------------ colours (sRGB hex)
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
    'basalt_a': '#25272C', 'basalt_b': '#3D3F46', 'basalt_ox': '#5E4238', 'ash': '#78736D', 'ash_hi': '#8F8982',
    'sulphur': '#7C7350', 'ember': '#6A2A18', 'plain': '#4B4744',
    'stone': '#8E8C88', 'stone_hi': '#A7A49D', 'stone_dk': '#6B6863', 'stone_warm': '#9A8F80',
    'lava_core': '#FFC23A', 'lava_mid': '#FF6A12', 'lava_edge': '#B8240C', 'crust': '#231E1D',
    'plume_core': '#47454C', 'plume_top': '#8C8994', 'plume_glow': '#B0603A',
    'lantern': '#FFB35C', 'iron': '#2A2A2E',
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
    return (a + (b - a) * sx) * (1 - sy) + (c + (d - c) * sx) * sy - 0.5   # -0.5..0.5

def fbm(x, y, seed=0, oct=3):
    v, a, f = 0.0, 1.0, 1.0
    for o in range(oct):
        v += a * vnoise(x * f, y * f, seed + o * 17)
        a *= 0.5
        f *= 2.03
    return v

# ------------------------------------------------------------------------------------------------ cone height function
def hs(r):
    if r <= RC:
        return H
    if r >= R:
        return 0.0
    t = (r - RC) / (R - RC)
    return H * (1 - t) ** PEXP

def hs_inv(z):
    z = max(0.0, min(H, z))
    return RC + (R - RC) * (1 - (z / H) ** (1 / PEXP))

def terrace(z):
    b = math.floor(z / STEP)
    f = z / STEP - b
    if f < 0.12:
        m = f / 0.12 * 0.45
    elif f > 0.88:
        m = 1 - (1 - f) / 0.12 * 0.45
    else:
        m = 0.45 + (f - 0.12) / 0.76 * 0.10
    return (b + m) * STEP

def ang_dist(a, b):
    return abs((a - b + math.pi) % TAU - math.pi)

def cone_z(r, th):
    """Height of the cone surface before lava/stair carving."""
    x, y = math.cos(th), math.sin(th)
    if r < RC:   # crater bowl
        rim = H + rim_jag(th)
        u = r / RC
        if u > 0.9:
            return rim - (1 - u) / 0.1 * 22
        if u > 0.62:
            return rim - 22 - (0.9 - u) / 0.28 * 34
        return H - 62 + fbm(x * 2 + 9, y * 2, 5) * 6
    if r > R:   # skirt fading into the plain
        k = min(1.0, (r - R) / 110.0)
        return -1.5 - 4.0 * k + fbm(x * r / 60, y * r / 60, 3) * 3 * (1 - k)
    rj = r * (1 + 0.018 * fbm(x * 3.1, y * 3.1, 11)) + 9 * fbm(x * 6 + r / 90, y * 6, 21)
    t = (r - RC) / (R - RC)
    z = hs(rj)
    tilt = 9 * math.cos(th - 0.6) * (1 - t) * t * 4
    a = 0.88 - 0.5 * t
    z = z * (1 - a) + terrace(z + tilt) * a
    # radial spurs and gullies, strongest mid slope
    sp = (math.cos(7 * th + 0.4) * 0.5 + math.cos(12 * th + 2.1) * 0.35 + math.cos(19 * th + 4.0) * 0.2)
    z += sp * 15 * (4 * t * (1 - t)) ** 1.2
    z += fbm(x * r / 45, y * r / 45, 7) * (4 + 6 * t)
    z += 34 * fbm(x * 1.3 + 4, y * 1.3, 61) * math.sin(math.pi * t)
    for vth, vr, vh, vw in ((math.radians(15), 270, 58, 60), (math.radians(160), 215, 34, 45)):
        dv = math.hypot(r * math.cos(th) - vr * math.cos(vth), r * math.sin(th) - vr * math.sin(vth))
        if dv < vw:
            q = dv / vw
            z += vh * (1 - q * q) * (0.7 if q < 0.25 else 1.0)
    if r < RC + 14:   # outer lip of the rim follows the jagged rim
        z = max(z, H + rim_jag(th) * (1 - (r - RC) / 14) - 6 * (r - RC) / 14)
    return z

def rim_jag(th):
    x, y = math.cos(th), math.sin(th)
    j = fbm(x * 4, y * 4, 31) * 34 + (vnoise(th * 9, 0.5, 41)) * 22 + 6
    j += 16 * max(0.0, math.sin(th * 11 + 1.3)) ** 6
    d = ang_dist(th, LAVA_TH)
    if d < math.radians(16):   # breach where lava spills out
        j -= 44 * (1 - (d / math.radians(16)) ** 2)
    for nt, depth in ((math.radians(35), 16), (math.radians(150), 20), (math.radians(-20), 12)):
        dd = ang_dist(th, nt)
        if dd < 0.12:
            j -= depth * (1 - dd / 0.12)
    return j

# ------------------------------------------------------------------------------------------------ paths (lava, stair)
def polar(r, th):
    return Vector((r * math.cos(th), r * math.sin(th)))

def river_path(t0, t1, th_fn, n=90):
    pts = []
    r0, r1 = RC - 6, R + 70
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        pts.append(polar(r0 + (r1 - r0) * t, th_fn(t)))
    return pts

def th_main(t):
    return LAVA_TH + 0.10 * math.sin(t * 5.0 + 0.3) * t + 0.03 * math.sin(t * 13)

def th_a(t):     # splits east at t=0.30
    s = max(0.0, t - 0.30)
    return th_main(t) + 0.55 * (s / 0.7) ** 0.8 + 0.04 * math.sin(t * 11)

def th_b(t):     # splits west at t=0.48
    s = max(0.0, t - 0.48)
    return th_main(t) - 0.42 * (s / 0.52) ** 0.7 - 0.03 * math.sin(t * 9)

RIVERS = []   # (points, half-width at start, half-width at end)
RIVERS.append((river_path(0.0, 1.0, th_main, 84), 7.0, 15.0))
RIVERS.append((river_path(0.30, 0.97, th_a, 60), 5.0, 11.0))
RIVERS.append((river_path(0.48, 0.95, th_b, 44), 4.5, 10.0))
POOLS = [(RIVERS[0][0][-1], 42.0), (RIVERS[1][0][-1], 24.0), (RIVERS[2][0][-1], 20.0)]
# near-detail spot on the lower slope where the trail passes the lava (close-up render)
CAM3 = polar(R + 46, LAVA_TH - 0.19)
LAVA_PT = polar(R - 40, th_main((R - 40 - RC + 6) / (R + 76 - RC)))
_VD = (LAVA_PT - CAM3).normalized()
HERO_FIG = CAM3 + _VD * 23 + Vector((_VD.y, -_VD.x)) * 3.0
HERO_STONE = CAM3 + _VD * 34 - Vector((_VD.y, -_VD.x)) * 15
HERO_COLS = polar(R - 18, LAVA_TH - 0.235)

def stair_path():
    """Switchback from the mid slope (z~200) up to the forge platform (z~350) on the SW flank."""
    keys = [(205, -158), (240, -126), (275, -154), (305, -128), (332, -150), (350, STAIR_TH * 180 / math.pi)]
    pts = []
    for (z0, a0), (z1, a1) in zip(keys, keys[1:]):
        for i in range(24):
            u = i / 24
            z = z0 + (z1 - z0) * u
            a = math.radians(a0 + (a1 - a0) * u)
            pts.append(polar(hs_inv(z) + 4, a))
    z, a = keys[-1]
    pts.append(polar(hs_inv(z) + 4, math.radians(a)))
    return pts

STAIR = stair_path()
PLAT_C = STAIR[-1] + (STAIR[-1].normalized() * 18)
PLAT_Z = 352.0
STAIR_Z0 = 196.0

def seg_dist(p, pts):
    """distance from 2D point p to polyline, returns (dist, param 0..1)."""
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

def stair_len():
    return sum((STAIR[i + 1] - STAIR[i]).length for i in range(len(STAIR) - 1))

STEP_RUN = 3.6

def compute_steps():
    """Step positions along the switchbacks; heights follow the uncarved slope (rise clamped 0.25..2.2 per step),
    then are bent so the last step meets the platform. Terrain is carved down to these heights."""
    lens = [(STAIR[i + 1] - STAIR[i]).length for i in range(len(STAIR) - 1)]
    n = int(sum(lens) / STEP_RUN)
    out, seg, segpos = [], 0, 0.0
    for k in range(n):
        target = k * STEP_RUN
        while seg < len(lens) - 1 and segpos + lens[seg] < target:
            segpos += lens[seg]
            seg += 1
        u = min(1.0, (target - segpos) / lens[seg])
        p = STAIR[seg].lerp(STAIR[seg + 1], u)
        d = (STAIR[seg + 1] - STAIR[seg]).normalized()
        g = cone_z(p.length, math.atan2(p.y, p.x))
        out.append([p, math.atan2(d.y, d.x), g])
    z = out[0][2] - 1.0
    zs = []
    for p, rz, g in out:
        z = max(z + 0.25, min(g - 1.5, z + 2.2))
        zs.append(z)
    err = PLAT_Z - zs[-1]
    for k in range(n):
        out[k][2] = zs[k] + err * (k + 1) / n
    return out

STEPS = compute_steps()

def stair_z_near(p):
    best, bz = 1e9, 0.0
    for q, rz, z in STEPS:
        d = (q - p).length_squared
        if d < best:
            best, bz = d, z
    return math.sqrt(best), bz

# ------------------------------------------------------------------------------------------------ bmesh helpers
def new_bm():
    bm = bmesh.new()
    bm.loops.layers.color.new('Col')
    return bm

def paint(bm, face, col):
    lay = bm.loops.layers.color['Col']
    for l in face.loops:
        l[lay] = (col[0], col[1], col[2], 1.0)

def add_poly(bm, verts, col):
    vs = [bm.verts.new(v) for v in verts]
    f = bm.faces.new(vs)
    paint(bm, f, col)
    return f

def add_box(bm, c, size, col, rz=0.0, rx=0.0, ry=0.0, shade=True, taper=1.0):
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
    co = []
    for z in (-sz, sz):
        k = 1.0 if z < 0 else taper
        for x, y in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
            co.append(M @ Vector((x * k, y * k, z)))
    v = [bm.verts.new(p) for p in co]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    out = []
    for i, fi in enumerate(faces):
        f = bm.faces.new([v[j] for j in fi])
        k = 1.0 if not shade else (1.08 if i == 1 else (0.78 if i == 0 else 0.92 + 0.04 * (i % 2)))
        paint(bm, f, mul(col, k))
        out.append(f)
    return out

def add_prism(bm, c, rad, n, h, col, rz=0.0, top_tilt=(0.0, 0.0), top_col=None, taper=1.0):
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
        paint(bm, f, mul(col, 0.85 + 0.15 * math.cos(rz + TAU * i / n - 2.4)))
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

def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob

# ------------------------------------------------------------------------------------------------ materials
def mat_vc(name, rough=0.9, emit=None, strength=0.0):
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
    if emit is not None:
        nt.links.new(ca.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = strength
    return m

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

# ------------------------------------------------------------------------------------------------ build: cone
def build_cone():
    rings = [0.0, 0.30 * RC, 0.55 * RC, 0.70 * RC, 0.84 * RC, 0.93 * RC, RC, RC + 7, RC + 16]
    b = int(H // STEP)
    while b >= 0:
        zb = b * STEP
        for f in (0.12, -0.12):
            z = zb + f * STEP
            if 0 < z < H - 10:
                rings.append(hs_inv(z))
        if zb < 160 and zb + 0.5 * STEP < H:
            rings.append(hs_inv(zb + 0.5 * STEP))
        b -= 1
    rings += [R, R + 45, R + 110]
    rings = sorted(rings)
    clean = [rings[0]]
    for r in rings[1:]:
        if r - clean[-1] > 2.5:
            clean.append(r)
    rings = []
    for r in clean:          # subdivide long ledges (lower slopes get finer detail)
        if rings and r - rings[-1] > 26:
            prev = rings[-1]
            n = int((r - prev) // 22)
            for k in range(1, n + 1):
                rings.append(prev + (r - prev) * k / (n + 1))
        rings.append(r)

    bm = new_bm()
    grid = []
    for ri, r in enumerate(rings):
        row = []
        if r == 0:
            row = [bm.verts.new((0, 0, cone_z(0, 0)))]
        else:
            for s in range(NSEG):
                th = TAU * s / NSEG + (0.5 * TAU / NSEG if ri % 2 else 0)
                row.append(bm.verts.new((r * math.cos(th), r * math.sin(th), cone_z(r, th))))
        grid.append(row)
    # carve lava channels and stair cut
    L = stair_len()
    for row in grid:
        for v in row:
            p = Vector((v.co.x, v.co.y))
            for pts, w0, w1 in RIVERS:
                d, u = seg_dist(p, pts)
                w = (w0 + (w1 - w0) * u) * 2.2
                if d < w:
                    v.co.z -= 7.0 * (1 - (d / w) ** 2)
            d, zr = stair_z_near(p)
            if d < 12:
                if v.co.z > zr - 1:
                    v.co.z = zr - 1 + (v.co.z - zr + 1) * (d / 12) ** 2
            dp = (p - PLAT_C).length
            if dp < 40 and v.co.z > PLAT_Z - 2:
                v.co.z = PLAT_Z - 2 + (v.co.z - PLAT_Z + 2) * (dp / 40) ** 2
    for ri in range(len(grid) - 1):
        a, b2 = grid[ri], grid[ri + 1]
        if len(a) == 1:
            for s in range(NSEG):
                bm.faces.new((a[0], b2[s], b2[(s + 1) % NSEG]))
            continue
        odd = (ri + 1) % 2
        for s in range(NSEG):
            s1 = (s + 1) % NSEG
            if odd:   # outer row shifted by +half segment
                bm.faces.new((a[s], b2[s], a[s1]))
                bm.faces.new((a[s1], b2[s], b2[s1]))
            else:
                bm.faces.new((a[s], b2[s], b2[s1]))
                bm.faces.new((a[s], b2[s1], a[s1]))
    bm.normal_update()
    # colours per face
    for f in bm.faces:
        cen = f.calc_center_median()
        r = math.hypot(cen.x, cen.y)
        th = math.atan2(cen.y, cen.x)
        nz = f.normal.z
        z = cen.z
        layer = int(math.floor((z + 4) / STEP))
        rnd = 0.92 + 0.16 * _h(int(cen.x * 3), int(cen.y * 3), 77)
        if r > R + 5:
            col = mul(C['plain'], rnd)
        else:
            base = C['basalt_a'] if layer % 2 else C['basalt_b']
            if layer % 4 == 1:
                base = mix(base, C['basalt_ox'], 0.45)
            flat = max(0.0, min(1.0, (nz - 0.45) / 0.35))
            ashc = mix(C['ash'], C['ash_hi'], z / H)
            col = mix(base, ashc, flat * (0.55 + 0.35 * (1 - z / H) + 0.25 * (z / H)))
            if r < RC + 20 and z > H - 40:
                col = mix(col, C['sulphur'], 0.35 * (1 - abs(r - RC) / 30))
            if r < RC * 0.9:
                col = mix(C['basalt_a'], C['ember'], max(0.0, (H - 30 - z) / 40))
            col = mul(col, rnd)
        p = Vector((cen.x, cen.y))
        for pts, w0, w1 in RIVERS:
            d, u = seg_dist(p, pts)
            w = (w0 + (w1 - w0) * u) * 3.2
            if d < w:
                col = mix(col, C['ember'], 0.5 * (1 - d / w))
        for pc, pr in POOLS:
            d = (p - pc).length
            if d < pr * 1.8:
                col = mix(col, C['ember'], 0.45 * (1 - d / (pr * 1.8)))
        paint(bm, f, col)
    return bm

# ------------------------------------------------------------------------------------------------ build: lava
def lava_col(edge, rnd):
    if edge > 0.8:
        return C['lava_edge']
    if edge > 0.35:
        return mix(C['lava_mid'], C['lava_edge'], (edge - 0.35) / 0.45)
    return mix(C['lava_core'], C['lava_mid'], edge / 0.35 + 0.3 * rnd)

def build_lava(bvh, rocks):
    bm = new_bm()
    lay = bm.loops.layers.color['Col']

    def ground(x, y, up=1.0):
        hit = bvh.ray_cast(Vector((x, y, 1200)), Vector((0, 0, -1)))
        return (hit[0].z if hit[0] else 0.0) + up

    for ri, (pts, w0, w1) in enumerate(RIVERS):
        rows = []
        n = len(pts)
        for i, p in enumerate(pts):
            u = i / (n - 1)
            a = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
            tng = a.normalized()
            nrm = Vector((-tng.y, tng.x))
            w = w0 + (w1 - w0) * u
            w *= 1 + 0.18 * math.sin(i * 0.7 + ri)
            row = []
            for k, e in ((-1.0, 1.0), (-0.45, 0.4), (0.0, 0.0), (0.45, 0.4), (1.0, 1.0)):
                q = p + nrm * (w * k)
                row.append((bm.verts.new((q.x, q.y, ground(q.x, q.y, 1.6 - 0.7 * abs(k)))), e))
            rows.append(row)
        for i in range(n - 1):
            for k in range(4):
                vs = (rows[i][k][0], rows[i][k + 1][0], rows[i + 1][k + 1][0], rows[i + 1][k][0])
                f = bm.faces.new(vs)
                for l in f.loops:
                    e = [r[1] for r in rows[i] + rows[i + 1] if r[0] is l.vert][0]
                    c = lava_col(e, 0.5 + 0.5 * math.sin(i * 1.3 + k))
                    l[lay] = (*c, 1.0)
        # crust plates drifting on the river (go to rocks mesh)
        rr = random.Random(100 + ri)
        for i in range(6, n - 2, 7):
            p = pts[i]
            u = i / (n - 1)
            w = w0 + (w1 - w0) * u
            off = rr.uniform(-0.4, 0.4) * w
            tng = (pts[i + 1] - pts[i - 1]).normalized()
            q = p + Vector((-tng.y, tng.x)) * off
            rad = w * rr.uniform(0.25, 0.42)
            add_prism(rocks, (q.x, q.y, ground(q.x, q.y, 0.8)), rad, rr.choice((5, 6)), 1.4, C['crust'],
                      rz=rr.uniform(0, TAU), top_col=mul(C['crust'], 1.3))
    # base pools
    for pi, (pc, pr) in enumerate(POOLS):
        rr = random.Random(200 + pi)
        n = 18
        ring = []
        cz = ground(pc.x, pc.y, 0.0)
        for i in range(n):
            a = TAU * i / n
            rad = pr * (0.8 + 0.35 * vnoise(math.cos(a) * 2 + pi * 5, math.sin(a) * 2, 51) + 0.12 * math.sin(3 * a + pi))
            x, y = pc.x + math.cos(a) * rad * 1.25, pc.y + math.sin(a) * rad
            ring.append((x, y))
        z = cz + 1.0
        centre = bm.verts.new((pc.x, pc.y, z))
        mid = [bm.verts.new((pc.x + (x - pc.x) * 0.55, pc.y + (y - pc.y) * 0.55, z)) for x, y in ring]
        outer = [bm.verts.new((x, y, z)) for x, y in ring]
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((centre, mid[i], mid[j]))
            for l in f.loops:
                l[lay] = (*(C['lava_core'] if l.vert is centre else C['lava_mid']), 1.0)
            f = bm.faces.new((mid[i], outer[i], outer[j], mid[j]))
            for l in f.loops:
                l[lay] = (*(C['lava_edge'] if l.vert in outer else C['lava_mid']), 1.0)
        # crust islands
        for k in range(3 + pi):
            a = rr.uniform(0, TAU)
            d = rr.uniform(0.3, 0.75) * pr
            q = (pc.x + math.cos(a) * d * 1.2, pc.y + math.sin(a) * d)
            add_prism(rocks, (q[0], q[1], z - 0.6), rr.uniform(3, 7), rr.choice((5, 6, 7)), 1.8, C['crust'],
                      rz=rr.uniform(0, TAU), top_col=mul(C['crust'], 1.35))
    # crater lake
    n = 24
    zl = H - 50
    centre = bm.verts.new((0, 0, zl))
    ring = [bm.verts.new((math.cos(TAU * i / n) * RC * 0.74, math.sin(TAU * i / n) * RC * 0.74, zl)) for i in range(n)]
    mid = [bm.verts.new((v.co.x * 0.55, v.co.y * 0.55, zl)) for v in ring]
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((centre, mid[i], mid[j]))
        for l in f.loops:
            l[lay] = (*C['lava_core'], 1.0)
        f = bm.faces.new((mid[i], ring[i], ring[j], mid[j]))
        for l in f.loops:
            l[lay] = (*(C['lava_mid'] if l.vert in ring else C['lava_core']), 1.0)
    rr = random.Random(300)
    for k in range(7):
        a = rr.uniform(0, TAU)
        d = rr.uniform(0.15, 0.6) * RC
        add_prism(rocks, (math.cos(a) * d, math.sin(a) * d, zl - 0.8), rr.uniform(5, 11), rr.choice((5, 6)), 2.2,
                  C['crust'], rz=rr.uniform(0, TAU), top_col=mul(C['crust'], 1.3))
    # glowing fissures in the cooled ground around the main pool
    rr = random.Random(400)
    pc = POOLS[0][0]
    for k in range(9):
        a = rr.uniform(0, TAU)
        p = Vector((pc.x + math.cos(a) * POOLS[0][1] * 1.3, pc.y + math.sin(a) * POOLS[0][1] * 1.1))
        dirv = Vector((math.cos(a), math.sin(a)))
        prev_l = prev_r = None
        for s in range(8):
            w = 2.0 * (1 - s / 8) + 0.3
            nrm = Vector((-dirv.y, dirv.x))
            l = p + nrm * w
            r_ = p - nrm * w
            vl = bm.verts.new((l.x, l.y, ground(l.x, l.y, 0.35)))
            vr = bm.verts.new((r_.x, r_.y, ground(r_.x, r_.y, 0.35)))
            if prev_l:
                f = bm.faces.new((prev_l, prev_r, vr, vl))
                for lp in f.loops:
                    lp[lay] = (*mix(C['lava_mid'], C['lava_edge'], s / 8), 1.0)
            prev_l, prev_r = vl, vr
            ang = rr.uniform(0.5, 1.0) * (1 if s % 2 else -1)
            dirv = Vector((dirv.x * math.cos(ang) - dirv.y * math.sin(ang), dirv.x * math.sin(ang) + dirv.y * math.cos(ang)))
            p = p + dirv * rr.uniform(3.5, 6.5)
    return bm

# ------------------------------------------------------------------------------------------------ build: plume
def build_plume():
    bm = new_bm()
    rr = random.Random(650)
    blobs = []   # (x, y, z, radius): billows rise from the crater, broaden and lean east with the wind
    n = 9
    for i in range(n):
        t = i / (n - 1)
        cx, cy, cz = 360 * t ** 1.7, 10 + 25 * t, H - 15 + 420 * t ** 0.75
        rad = 62 + 80 * t ** 0.8
        blobs.append((cx, cy, cz, rad))
        for k in range(2 if i < 7 else 1):
            a = rr.uniform(0, TAU)
            off = rad * rr.uniform(0.45, 0.7)
            blobs.append((cx + math.cos(a) * off, cy + math.sin(a) * off * 0.8, cz + rr.uniform(-0.25, 0.35) * rad,
                          rad * rr.uniform(0.55, 0.8)))
    zmin, zmax = H, H + 440

    def colf(c, f, rnd):
        hgt = max(0.0, min(1.0, (c.z - zmin) / (zmax - zmin)))
        col = mix(C['plume_core'], C['plume_top'], hgt ** 0.7 * 1.1)
        if f.normal.z < -0.2:
            col = mix(col, C['plume_glow'], (-f.normal.z - 0.2) * (1.0 - hgt) * 1.3)
        if f.normal.z > 0.3:
            col = mul(col, 1.15)
        return mul(col, 0.92 + 0.16 * rnd.random())
    for i, (x, y, z, r) in enumerate(blobs):
        add_blob(bm, (x, y, z), r, colf, subdiv=3 if i % 3 == 0 else 2, squash=(1.05, 0.9, 0.78), jitter=0.2, seed=600 + i)
    return bm

# ------------------------------------------------------------------------------------------------ build: ruins, stair, lanterns
def lantern(stone, glass, base, h=7.5, rz=0.0):
    x, y, z = base
    add_box(stone, (x, y, z + 0.6), (2.4, 2.4, 1.2), C['stone_dk'], rz=rz)
    add_box(stone, (x, y, z + h / 2), (1.0, 1.0, h), C['iron'], rz=rz)
    add_box(glass, (x, y, z + h + 1.3), (2.3, 2.3, 2.6), C['lantern'], rz=rz, shade=False)
    add_box(stone, (x, y, z + h + 3.0), (3.2, 3.2, 0.9), C['iron'], rz=rz, taper=0.4)

def build_ruins(bvh):
    stone, glass = new_bm(), new_bm()

    def ground(x, y):
        hit = bvh.ray_cast(Vector((x, y, 1200)), Vector((0, 0, -1)))
        return hit[0].z if hit[0] else 0.0

    # carved stair: each step a block from its tread down into the (carved) rock
    run = STEP_RUN
    for k, (p, rz, ztop) in enumerate(STEPS):
        d = Vector((math.cos(rz), math.sin(rz)))
        zb = min(ground(p.x, p.y), ztop) - 3
        col = mix(C['stone_hi'], C['stone_warm'], 0.5 + 0.5 * math.sin(k * 0.9)) if k % 9 else C['stone']
        add_box(stone, (p.x, p.y, (ztop + zb) / 2), (run + 0.3, 12.0, ztop - zb), mul(col, 0.95 + 0.1 * ((k * 7) % 3) / 2), rz=rz)
        if k % 3 == 0:   # low parapet on the downhill side
            side = Vector((-d.y, d.x))
            out = side if (p + side * 3).length > p.length else -side
            q = p + out * 6.6
            add_box(stone, (q.x, q.y, ztop + 0.9), (run * 2.6, 1.4, 2.2), C['stone_dk'], rz=rz)
        if k % 16 == 8:
            side = Vector((-d.y, d.x))
            out = side if (p + side * 3).length > p.length else -side
            q = p + out * 7.6
            lantern(stone, glass, (q.x, q.y, ztop), rz=rz)

    # forge platform
    cx, cy = PLAT_C.x, PLAT_C.y
    face = math.atan2(cy, cx)      # outward direction
    gz = PLAT_Z
    rr = random.Random(700)
    add_prism(stone, (cx, cy, gz - 26), 34, 8, 26, C['stone_dk'], rz=face + math.pi / 8, top_col=C['stone'], taper=0.9)
    add_prism(stone, (cx, cy, gz - 1.6), 32, 8, 1.6, C['stone_hi'], rz=face + math.pi / 8, top_col=C['stone_warm'])
    # inlaid ring of darker stone (invented ember-ring motif on the floor)
    for i in range(16):
        a = TAU * i / 16
        q = (cx + math.cos(a) * 20, cy + math.sin(a) * 20, gz + 0.1)
        add_box(stone, q, (4.0, 1.4, 0.4), C['stone_dk'], rz=a + math.pi / 2)
    heights = [17, 6, 13, 3.5, 19, 9, 4.5, 14]
    for i in range(8):
        a = face + math.pi / 8 + TAU * i / 8
        q = (cx + math.cos(a) * 28.5, cy + math.sin(a) * 28.5)
        h = heights[i]
        add_box(stone, (q[0], q[1], gz + h / 2), (4.2, 4.2, h), mul(C['stone'], 0.9 + 0.04 * (i % 3)), rz=a,
                rx=rr.uniform(-0.05, 0.05), taper=0.86)
        if h > 10:
            add_box(stone, (q[0], q[1], gz + h + 0.7), (5.4, 5.4, 1.4), C['stone_hi'], rz=a)
    # broken pillar drums lying around
    for i in range(4):
        a = rr.uniform(0, TAU)
        q = (cx + math.cos(a) * rr.uniform(10, 24), cy + math.sin(a) * rr.uniform(10, 24))
        add_box(stone, (q[0], q[1], gz + 1.6), (6.5, 3.6, 3.2), C['stone'], rz=rr.uniform(0, TAU), rx=0.1)
    # the great forge: stepped hearth with a glowing mouth facing outward, broken chimney, anvil
    ox, oy = math.cos(face), math.sin(face)
    fx, fy = cx - ox * 9, cy - oy * 9
    add_box(stone, (fx, fy, gz + 2.5), (18, 14, 5), C['stone_dk'], rz=face)
    add_box(stone, (fx, fy, gz + 8.5), (14, 11, 7), C['stone'], rz=face, taper=0.92)
    add_box(stone, (fx, fy, gz + 12.6), (15.5, 12.5, 1.4), C['stone_hi'], rz=face)
    add_box(stone, (fx - ox * 2, fy - oy * 2, gz + 19), (5, 5, 12), C['stone_dk'], rz=face, ry=0.06, taper=0.8)
    mouth = (fx + ox * 7.1, fy + oy * 7.1, gz + 8)
    glass_lava = new_bm()
    add_box(glass_lava, mouth, (0.6, 6.5, 4.2), C['lava_mid'], rz=face, shade=False)
    # invented sigil above the mouth: a diamond of four studs around a ring stud
    for (dx, dz) in ((0, 3.2), (0, -0.2), (-1.7, 1.5), (1.7, 1.5)):
        q = (mouth[0] + ox * 0.3 + math.cos(face + math.pi / 2) * dx, mouth[1] + oy * 0.3 + math.sin(face + math.pi / 2) * dx,
             gz + 11 + dz * 0.45)
        add_box(stone, q, (0.8, 0.9, 0.9), C['stone_hi'], rz=face + math.pi / 4)
    # anvil
    ax, ay = cx + ox * 8 + math.cos(face + math.pi / 2) * 8, cy + oy * 8 + math.sin(face + math.pi / 2) * 8
    add_box(stone, (ax, ay, gz + 2.0), (5, 4, 4), C['iron'], rz=face + 0.5, taper=0.7)
    add_box(stone, (ax, ay, gz + 4.8), (9, 3.4, 1.8), mul(C['iron'], 1.3), rz=face + 0.5)
    # ruined arch on the uphill side
    bx, by = cx - ox * 24, cy - oy * 24
    px, py = math.cos(face + math.pi / 2), math.sin(face + math.pi / 2)
    add_box(stone, (bx + px * 9, by + py * 9, gz + 11), (4.4, 4.4, 22), C['stone'], rz=face, taper=0.9)
    add_box(stone, (bx - px * 9, by - py * 9, gz + 7), (4.4, 4.4, 14), C['stone'], rz=face, taper=0.9)
    add_box(stone, (bx + px * 4, by + py * 4, gz + 23.5), (4.6, 13, 3.4), C['stone_hi'], rz=face, rx=-0.12)
    for s in (1, -1):
        q = (cx + px * 12 * s + ox * 22, cy + py * 12 * s + oy * 22)
        lantern(stone, glass, (q[0], q[1], gz), h=9, rz=face)

    # waystones along the base path near the main lava pool (where players walk)
    pc = POOLS[0][0]
    for i, (x, y) in enumerate(((pc.x - 75, pc.y - 38), (HERO_STONE.x, HERO_STONE.y), (pc.x + 62, pc.y - 60))):
        z = ground(x, y)
        a = math.atan2(-y, -x)
        add_box(stone, (x, y, z + 0.7), (6, 5, 1.6), C['stone_dk'], rz=a)
        add_box(stone, (x, y, z + 6), (3.4, 1.8, 10), C['stone'], rz=a, ry=0.04 * (i - 1), taper=0.8)
        add_box(stone, (x + math.cos(a) * 0.9, y + math.sin(a) * 0.9, z + 8), (0.5, 1.0, 1.0), C['stone_hi'], rz=a)
        q = (x + math.cos(a + math.pi / 2) * 4, y + math.sin(a + math.pi / 2) * 4)
        lantern(stone, glass, (q[0], q[1], ground(*q)), h=6.5, rz=a)
    return stone, glass, glass_lava

# ------------------------------------------------------------------------------------------------ build: rocks
def build_rocks(rocks, bvh):
    def ground(x, y):
        hit = bvh.ray_cast(Vector((x, y, 1200)), Vector((0, 0, -1)))
        return hit[0].z if hit[0] else 0.0

    def near_lava(x, y, m=1.0):
        p = Vector((x, y))
        for pts, w0, w1 in RIVERS:
            if seg_dist(p, pts)[0] < (w1 + 6) * m:
                return True
        for pc, pr in POOLS:
            if (p - pc).length < pr * 1.4:
                return True
        return False

    rr = random.Random(800)
    # basalt column clusters on the lower slopes / plain on the lava side
    placed = 0
    tries = 0
    while placed < 14 and tries < 300:
        tries += 1
        a = LAVA_TH + rr.uniform(-1.1, 1.1)
        d = rr.uniform(300, 520)
        x, y = math.cos(a) * d, math.sin(a) * d
        if near_lava(x, y, 2.0):
            continue
        placed += 1
        nc = rr.randint(5, 9)
        hmax = rr.uniform(10, 26)
        for c in range(nc):
            qx, qy = x + rr.uniform(-9, 9), y + rr.uniform(-9, 9)
            g = ground(qx, qy) - 3
            h = hmax * rr.uniform(0.35, 1.0) + 3
            rad = rr.uniform(2.2, 3.6)
            add_prism(rocks, (qx, qy, g), rad, 6, h, mul(C['basalt_b'], rr.uniform(0.9, 1.15)), rz=rr.uniform(0, 1),
                      top_tilt=(rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25)), top_col=mix(C['basalt_b'], C['ash'], 0.45))

    # hero cluster beside the trail: tall chunky columns + fallen drums
    for c in range(11):
        a = c * 2.4
        dd = 3.2 * math.sqrt(c)
        qx, qy = HERO_COLS.x + math.cos(a) * dd * 1.6, HERO_COLS.y + math.sin(a) * dd
        h = 26 - c * 1.7 + rr.uniform(-2, 2)
        add_prism(rocks, (qx, qy, ground(qx, qy) - 3), 3.1, 6, h, mul(C['basalt_b'], rr.uniform(0.85, 1.1)),
                  rz=rr.uniform(0, 1), top_tilt=(rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2)),
                  top_col=mix(C['basalt_b'], C['ash'], 0.5))
    for c in range(3):
        qx, qy = HERO_COLS.x + 10 + c * 5, HERO_COLS.y - 12 - c * 3
        g = ground(qx, qy)
        add_box(rocks, (qx, qy, g + 1.8), (7.5, 5.2, 4.4), mul(C['basalt_b'], 0.95), rz=0.6 + c, rx=0.15)
    def rcol(c, f, rnd):
        col = C['basalt_b'] if rnd.random() > 0.4 else C['basalt_a']
        if f.normal.z > 0.6:
            col = mix(col, C['ash'], 0.5)
        return mul(col, 0.9 + 0.2 * rnd.random())
    # a few boulders flanking the trail near the traveller
    for i, (fw, side, rad) in enumerate(((8, -9, 2.6), (15, 11, 4.2), (27, 14, 6.0), (4, 7, 1.6), (40, -26, 7.5))):
        q = CAM3 + _VD * fw + Vector((_VD.y, -_VD.x)) * side
        add_blob(rocks, (q.x, q.y, ground(q.x, q.y) + rad * 0.1), rad, rcol, subdiv=1,
                 squash=(1.0, 0.85, 0.65), jitter=0.3, seed=950 + i)
    # boulders: thick near the walking ring at the base, a few up the slope
    for i in range(46):
        a = rr.uniform(-math.pi, math.pi) if i % 3 == 0 else LAVA_TH + rr.uniform(-1.3, 1.3)
        d = rr.uniform(R - 70, R + 120) if i % 4 else rr.uniform(160, R - 70)
        x, y = math.cos(a) * d, math.sin(a) * d
        if near_lava(x, y):
            continue
        rad = rr.uniform(3, 11) if d > R - 70 else rr.uniform(8, 16)
        add_blob(rocks, (x, y, ground(x, y) + rad * 0.15), rad, rcol, subdiv=1,
                 squash=(1.0, rr.uniform(0.7, 1.0), rr.uniform(0.55, 0.8)), jitter=0.3, seed=900 + i)

# ------------------------------------------------------------------------------------------------ main build
def build():
    reset_scene()
    m_basalt = mat_vc('M_Bazalt', 0.92)
    m_lava = mat_vc('M_Lawa', 0.5, emit=True, strength=3.2)
    m_ash = mat_vc('M_Popiol', 1.0)
    m_stone = mat_vc('M_Kamien', 0.85)
    m_lamp = mat_vc('M_Latarnia', 0.4, emit=True, strength=9.0)

    cone_bm = build_cone()
    bvh = BVHTree.FromBMesh(cone_bm)
    rocks = new_bm()
    lava_bm = build_lava(bvh, rocks)
    stone, glass, forge_glow = build_ruins(bvh)
    # merge forge mouth glow into lava mesh
    tmp = bpy.data.meshes.new('tmp')
    forge_glow.to_mesh(tmp)
    lava_bm.from_mesh(tmp)
    bpy.data.meshes.remove(tmp)
    forge_glow.free()
    build_rocks(rocks, bvh)
    objs = [
        to_obj(cone_bm, 'Wulkan_Stozek', [m_basalt]),
        to_obj(lava_bm, 'Wulkan_Lawa', [m_lava]),
        smooth(to_obj(build_plume(), 'Wulkan_Pioropusz', [m_ash])),
        to_obj(stone, 'Wulkan_Ruiny', [m_stone]),
        to_obj(rocks, 'Wulkan_Skaly', [m_basalt]),
        to_obj(glass, 'Wulkan_Latarnie', [m_lamp]),
    ]
    total = 0
    for o in objs:
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        total += n
        print(f'TRIS {o.name}: {n}')
    print(f'TRIS TOTAL: {total}')
    xs = [v.co for o in objs for v in o.data.vertices]
    print('BOUNDS x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f' % (min(v.x for v in xs), max(v.x for v in xs),
          min(v.y for v in xs), max(v.y for v in xs), min(v.z for v in xs), max(v.z for v in xs)))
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
HAZE = srgb('#8294B9')

def add_fog(mat, k=0.00013):
    nt = mat.node_tree
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    src = out.inputs['Surface'].links[0].from_socket
    cam = nt.nodes.new('ShaderNodeCameraData')
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = -k
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'EXPONENT'
    m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'SUBTRACT'; m3.inputs[0].default_value = 1.0
    m4 = nt.nodes.new('ShaderNodeMath'); m4.operation = 'MULTIPLY'; m4.inputs[1].default_value = 0.85
    nt.links.new(cam.outputs['View Distance'], m1.inputs[0])
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(m2.outputs[0], m3.inputs[1])
    nt.links.new(m3.outputs[0], m4.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*HAZE, 1); em.inputs['Strength'].default_value = 0.55
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(m4.outputs[0], mx.inputs[0])
    nt.links.new(src, mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])

def plain_mat(name, col, rough=0.95):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    return m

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
    sc.render.resolution_percentage = 100
    try:
        sc.view_settings.view_transform = 'Standard'
        sc.view_settings.look = 'Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.0
    # sky: navy zenith, cool haze at the horizon, warm band on the sun side (west)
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
    # world 'Generated' = view direction, Z = sin(elevation)
    els[0].position, els[0].color = 0.0, (*srgb('#9590A6'), 1)
    els[1].position, els[1].color = 0.65, (*srgb('#161C30'), 1)
    e = els.new(0.07); e.color = (*srgb('#6C7598'), 1)
    e = els.new(0.28); e.color = (*srgb('#2C3555'), 1)
    sx = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sx.inputs[0])
    warm = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(sx.outputs['X'], warm.inputs[0])
    warm.inputs[1].default_value, warm.inputs[2].default_value = 0.0, -1.0   # west = -X
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
    nt.links.new(ramp.outputs['Color'], mixc.inputs[6])
    mixc.inputs[7].default_value = (*srgb('#C98A6A'), 1)
    band = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(sep.outputs['Z'], band.inputs[0])
    band.inputs[1].default_value, band.inputs[2].default_value = 0.16, 0.0
    fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'
    nt.links.new(warm.outputs[0], fac.inputs[0]); nt.links.new(band.outputs[0], fac.inputs[1])
    f2 = nt.nodes.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; f2.inputs[1].default_value = 0.55
    nt.links.new(fac.outputs[0], f2.inputs[0])
    nt.links.new(f2.outputs[0], mixc.inputs[0])
    nt.links.new(mixc.outputs[2], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    # low warm sun from the west (18:00)
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy = 4.0
    sun.data.color = srgb('#FFAA78')
    sun.data.angle = math.radians(2)
    sun.rotation_euler = Vector((-0.90, -0.36, 0.25)).normalized().to_track_quat('Z', 'Y').to_euler()
    sc.collection.objects.link(sun)
    # ash plain + low foreground ridges + a 5-stud traveller (render only)
    pb = new_bm()
    add_poly(pb, [(-14000, -14000, -5.5), (14000, -14000, -5.5), (14000, 14000, -5.5), (-14000, 14000, -5.5)], C['plain'])
    to_obj(pb, 'Plain', [bpy.data.materials['M_Bazalt']])
    # far snowy peaks of Lodowe Szczyty behind the volcano (north), for depth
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
    glow = bpy.data.objects.new('CraterGlow', bpy.data.lights.new('CraterGlow', 'POINT'))
    glow.data.energy = 9.0e6
    glow.data.color = srgb('#FF7A30')
    glow.data.shadow_soft_size = 30
    glow.location = (0, 0, H + 5)
    sc.collection.objects.link(glow)
    hills = new_bm()
    rr = random.Random(1000)
    def hcol(c, f, rnd):
        return mul(mix(C['basalt_b'], C['plain'], 0.4), 0.85 + 0.2 * rnd.random())
    for i in range(16):   # distant broken hills around the region
        a = rr.uniform(0, TAU)
        d = rr.uniform(900, 1600)
        if ang_dist(a, LAVA_TH) < 1.0:
            continue
        add_blob(hills, (math.cos(a) * d, math.sin(a) * d, -10), rr.uniform(80, 170), hcol, subdiv=1,
                 squash=(1.4, 1.0, rr.uniform(0.35, 0.6)), jitter=0.3, seed=1100 + i)
    mh = mat_vc('M_Hills', 0.95)
    to_obj(hills, 'Hills', [mh])
    for m in bpy.data.materials:
        add_fog(m)
    # traveller silhouette, 5 studs (dark, cloaked)
    fig = new_bm()
    return sc, (HERO_FIG.x, HERO_FIG.y)

def traveller(bvh, x, y):
    fig = new_bm()
    hit = bvh.ray_cast(Vector((x, y, 1200)), Vector((0, 0, -1)))
    z = hit[0].z if hit[0] else 0
    dark = srgb('#1C1B20')
    add_box(fig, (x - 0.35, y, z + 1.1), (0.55, 0.6, 2.2), dark)
    add_box(fig, (x + 0.35, y, z + 1.1), (0.55, 0.6, 2.2), dark)
    add_box(fig, (x, y, z + 2.9), (1.6, 0.9, 1.9), dark, taper=0.85)
    add_box(fig, (x, y + 0.25, z + 2.3), (1.9, 0.4, 2.8), srgb('#2A2530'), taper=0.7)   # cloak
    add_box(fig, (x, y, z + 4.3), (0.9, 0.9, 0.9), srgb('#2A2428'))
    add_box(fig, (x + 1.1, y - 0.2, z + 2.6), (0.25, 0.25, 4.8), srgb('#3A2E25'))   # staff
    o = to_obj(fig, 'Traveller', [bpy.data.materials['M_Kamien']])
    return o, z

def cam(name, loc, target, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    c.location = loc
    d = Vector(target) - Vector(loc)
    c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens
    c.data.clip_start = 1.0
    c.data.clip_end = 30000
    bpy.context.scene.collection.objects.link(c)
    return c

def render_all():
    sc, (tx, ty) = setup_render()
    cone = bpy.data.objects['Wulkan_Stozek']
    bm = bmesh.new(); bm.from_mesh(cone.data)
    bvh = BVHTree.FromBMesh(bm)
    fig, fz = traveller(bvh, tx, ty)
    pc = POOLS[0][0]
    shots = {
        '1': cam('C_far', (-150, -2900, 70), (40, 0, 370), 52),                 # from the city, far south
        '2': cam('C_34', (-820, -1050, 430), (-10, -40, 190), 34),             # 3/4 from SW, stair + lava flank
        '3': cam('C_near', (CAM3.x, CAM3.y, fz + 6.0), (LAVA_PT.x - 10, LAVA_PT.y + 40, fz + 24), 19),
    }
    for k, c in shots.items():
        if k not in ONLY:
            continue
        sc.camera = c
        sc.render.filepath = os.path.join(HERE, f'{VER}_raw_{k}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
    subprocess.run(['python3', os.path.join(HERE, 'post.py'), HERE, VER], check=False)

if __name__ == '__main__':
    objs = build()
    export(objs)
    if RENDER:
        render_all()
