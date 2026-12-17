"""Wulkan v02a "Zywy wulkan" – landmark of Spalone Pustkowia (swiat.wulkan, variant A). Procedural, fixed seed.

    /tmp/bpyenv/bin/python art/zespol/swiat/wulkan/build.py [--ver v02a] [--no-render] [--only 1,2,3] [--preview]

Writes <ver>.glb next to this file (Y up, 1 unit = 1 stud, origin = centre of the massif footprint at plain level;
the collapsed side with the lava falls faces -Y in Blender = +Z in Roblox = towards the city in the south) and, unless
--no-render, raw renders <ver>_raw_{1,2,3}.png which post.py (system python3 + PIL) turns into <ver>_montaz.png.

The massif is a height field (analytic, see height()) sampled on a 4-stud grid, collapse-decimated to a low-poly
faceted look and painted per face. Shape: main cone with a caldera whose south rim has collapsed into a stepped lava
delta; the lava leaves the caldera lake and cascades over four basalt cliff steps (four wide falls) into a pool on the
plain. Secondary cones W (glowing crater), E (eroded), SE (small parasitic, glowing). Obsidian path with lanterns climbs
the west side of the delta to a lookout ledge above the main fall.

Exported objects (one MeshPart each in Roblox):
  Wulkan_Skala        cliff / steep faces of the massif           (vertex colour, flat fallback #34343A Basalt)
  Wulkan_Popiol       gentle ash slopes, ledges and base apron    (vertex colour, fallback #6E6862 Slate)
  Wulkan_Kolumny      basalt column clusters, boulders, crust     (vertex colour, fallback #2E2D33 Basalt)
  Wulkan_Sciezka      obsidian path, lookout ledge, lantern posts (vertex colour, fallback #221F28 Glass/Basalt)
  Wulkan_Pioropusz_Dol / _Gora  plume puffs (lower dense, upper sparse; upper meant with Transparency ~0.3)
  Wulkan_Lawa         lava: caldera lake, falls, channel, pools, ember cracks  (emissive 1 -> Neon)
  Wulkan_Latarnie     lantern glass                                            (emissive 2 -> Neon)
"""
import bpy, bmesh, sys, os, math, random, subprocess
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]
VER = argv[argv.index('--ver') + 1] if '--ver' in argv else 'v02a'
RENDER = '--no-render' not in argv
ONLY = set(argv[argv.index('--only') + 1].split(',')) if '--only' in argv else {'1', '2', '3'}
PREVIEW = '--preview' in argv
SAMPLES = 12 if PREVIEW else 32
TAU = math.tau
random.seed(4512)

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
    'cliff_a': '#2E2E34', 'cliff_b': '#3E3C42', 'cliff_ox': '#6A4434', 'cliff_hi': '#4A4850',
    'ash': '#8E867B', 'ash_hi': '#B0A89C', 'ash_dk': '#6A625A', 'sulphur': '#9A8C58', 'scorch': '#4A2C24',
    'plain': '#4F4A46', 'col_a': '#2C2B31', 'col_b': '#3A3840', 'col_top': '#55535A',
    'obs': '#221E2A', 'obs_hi': '#4A3D62', 'obs_curb': '#77736E', 'iron': '#2A2A2E', 'stone': '#8E8C88',
    'lava_core': '#FFE27A', 'lava_hot': '#FFB02E', 'lava_mid': '#FF6A12', 'lava_edge': '#C2360E', 'crust': '#3A1A12',
    'ember': '#E2541A', 'lantern': '#FFB35C',
    'smoke_lo': '#7A6C62', 'smoke_glow': '#B0643E', 'smoke_mid': '#A39A92', 'smoke_hi': '#CAC3BB',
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

def ridged(x, y, seed=0, oct=3):
    v, a, f = 0.0, 1.0, 1.0
    for o in range(oct):
        v += a * (1 - abs(2 * vnoise(x * f, y * f, seed + o * 13))) ** 2
        a *= 0.5
        f *= 2.1
    return v / 1.75

def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)

def sstep(a, b, v):
    t = clamp((v - a) / (b - a))
    return t * t * (3 - 2 * t)

def smax(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * 0.25

def ang_dist(a, b):
    return abs((a - b + math.pi) % TAU - math.pi)

# ------------------------------------------------------------------------------------------------ layout
C0 = Vector((30.0, 70.0))            # caldera centre
RIM_R = 108.0                         # caldera rim radius
H_RIM = 432.0                         # intact rim height
LAKE_Z = 364.0                        # caldera lava lake
TH_B = math.radians(-80)              # collapse / lava direction (south, slightly east) -> city
AX = Vector((math.cos(TH_B), math.sin(TH_B)))
PX = Vector((-AX.y, AX.x))            # lateral (east-ish)
# stepped floor of the lava delta along the axis: (s, z); pairs of keys 0.5..14 apart are the falls
FLOOR = [(30, 362), (98, 363.5), (104, 362), (112, 306), (200, 282), (204, 279), (216, 200), (300, 176), (304, 173),
         (315, 112), (382, 90), (386, 87), (398, 30), (470, 6), (520, 1), (600, -3)]
FALLS = [(104, 112), (204, 216), (304, 315), (386, 398)]   # (lip s, foot s)
CONES = {   # name: (centre, height, radius, crater radius, crater depth)
    'W': (Vector((-330.0, 30.0)), 262.0, 215.0, 30.0, 26.0),
    'E': (Vector((430.0, 105.0)), 245.0, 205.0, 0.0, 0.0),
    'SE': (Vector((215.0, -235.0)), 58.0, 78.0, 17.0, 13.0),
}

def floor_z(s):
    if s <= FLOOR[0][0]:
        return FLOOR[0][1]
    for (s0, z0), (s1, z1) in zip(FLOOR, FLOOR[1:]):
        if s <= s1:
            u = (s - s0) / (s1 - s0)
            return z0 + (z1 - z0) * u
    return FLOOR[-1][1]

def meander(s):
    return 16 * math.sin(s / 52 + 0.4) * sstep(110, 200, s) + 6 * math.sin(s / 23)

def chan_w(s):
    return 30 + 0.07 * max(0.0, s - 100) + 7 * math.sin(s / 41 + 1.0) * sstep(100, 140, s)

def lobe_w(s):
    return chan_w(s) + 58 + 0.16 * s

def scar_coords(x, y):
    d = Vector((x, y)) - C0
    return d.dot(AX), d.dot(PX)

def collapse(th):
    return sstep(math.radians(62), math.radians(30), ang_dist(th, TH_B))

def rim_jag(th):
    x, y = math.cos(th), math.sin(th)
    j = fbm(x * 3.5, y * 3.5, 31) * 46 + vnoise(th * 7, 0.5, 41) * 26
    j += 22 * max(0.0, math.sin(th * 5 + 1.3)) ** 8
    return j

def cone_h(p, cen, hh, rr, cr, cd, seed):
    d = p - cen
    r = d.length
    th = math.atan2(d.y, d.x)
    rm = r * (1 + 0.16 * fbm(math.cos(th) * 1.6 + seed, math.sin(th) * 1.6, seed))
    if rm >= rr:
        return -50.0
    t = rm / rr
    z = hh * (1 - t) ** 1.45
    if cr > 0 and r < cr * 1.6:
        u = r / (cr * 1.6)
        z -= cd * (1 - u * u)
    return z

def main_h(x, y):
    d = Vector((x, y)) - C0
    r = math.hypot(d.x / 1.10, d.y / 0.97)
    th = math.atan2(d.y, d.x)
    c = collapse(th)
    jag = rim_jag(th)
    rim = H_RIM + jag
    rim = rim + (LAKE_Z + 12 + 0.3 * jag - rim) * c
    rm = r * (1 + 0.13 * fbm(math.cos(th) * 1.4 + 7, math.sin(th) * 1.4, 3)) + 10 * fbm(x / 60, y / 60, 21)
    if rm < RIM_R:
        u = rm / RIM_R
        bowl = LAKE_Z - 8 + (rim - LAKE_Z + 8) * sstep(0.72, 1.0, u) ** 1.3
        return bowl
    R0 = 420.0
    if rm > R0:
        return -50.0
    t = (rm - RIM_R) / (R0 - RIM_R)
    z = rim * (1 - t) ** 1.5
    # radial spurs (craggy ridges) and gullies
    sp = abs(math.cos(4.5 * th + 0.9)) * 0.6 + abs(math.cos(7 * th + 2.0)) * 0.4
    z += (sp - 0.45) * 46 * (4 * t * (1 - t)) ** 1.1 * (1 - 0.7 * c)
    return z

def terrace(z, step, sharp):
    b = math.floor(z / step)
    f = z / step - b
    g = f ** (1 + 5 * sharp) if f < 0.85 else f
    return (b + g) * step * 0.6 + z * 0.4 if sharp > 0 else z

def height(x, y, with_path=True):
    p = Vector((x, y))
    z = main_h(x, y)
    for k, (cen, hh, rr, cr, cd) in CONES.items():
        z = smax(z, cone_h(p, cen, hh, rr, cr, cd, len(k) * 7 + int(hh)), 26)
    # east cone opened to the north-east
    de = p - CONES['E'][0]
    if de.length < 120 and de.dot(Vector((0.6, 0.8))) > -10:
        z -= 38 * (1 - de.length / 120) * sstep(-10, 60, de.dot(Vector((0.6, 0.8))))
    # strata: patchy terracing -> layered basalt cliff bands
    msk = clamp(0.55 + 2.2 * fbm(x / 170 + 3, y / 170, 88))
    if z > 8:
        b = math.floor(z / 21.0)
        f = z / 21.0 - b
        tz = (b + (f ** 4 if f < 0.8 else 0.4096 + (f - 0.8) / 0.2 * (1 - 0.4096))) * 21.0
        z = z * (1 - 0.75 * msk) + tz * 0.75 * msk
    # crags
    z += 22 * (ridged(x / 62, y / 62, 5) - 0.45) * sstep(5, 90, z) * (1 - sstep(330, 420, z) * 0.5)
    z += 5 * fbm(x / 23, y / 23, 9)
    # lava delta (stepped lobe) and its channel
    s, l = scar_coords(x, y)
    if s > 60:
        l2 = l - meander(s)
        fz = floor_z(s)
        wl = lobe_w(s) + 22 * fbm(s / 60, 3.3, 71)
        top = fz + 30 + 10 * fbm(x / 40, y / 40, 72)
        al = abs(l2)
        if al < wl:
            lobe = top
        else:
            q = al - wl
            lobe = top - q * 1.9 - 8 * (q > 10)
        fade = sstep(600, 520, s) * sstep(RIM_R - 5, RIM_R + 30, s)
        lobe = lobe * fade + (-50) * (1 - fade)
        z = smax(z, lobe, 14)
        wc = chan_w(s)
        if al < wc + 12:
            fl = fz - 2.5 + 0.006 * l2 * l2
            if al < wc:
                z = min(z, fl)
            else:
                z = min(z, fl + (al - wc) / 12 * (z - fl))
    # side-branch trough
    if 100 < x < 420 and -480 < y < -60:
        db, ub = seg_dist(p, BRANCH)
        if db < 22:
            if ub < BR_U:
                zt = branch_z(ub) - 2.0 + 0.02 * db * db
                z = min(z, zt + max(0.0, db - 13) * 3.0)
            elif db < 16:
                z -= 4.0 * (1 - (db / 16) ** 2)
    # base pool basin
    dp = (p - POOL_C).length
    if dp < POOL_R + 30:
        z = min(z, -2.5 + max(0.0, dp - POOL_R) * 0.5) if dp > POOL_R else min(z, -2.5)
    # apron / plain
    if z < 0:
        z = max(z, -3.0 + 1.5 * fbm(x / 50, y / 50, 3))
    if with_path:
        z = carve_path(x, y, z)
    return z

POOL_C = C0 + AX * 520 + PX * 6
POOL_R = 62.0
# east side-branch: spills out of the main channel on the third terrace and falls down the east flank of the delta
BRANCH_SL = [(226, 12), (231, 50), (238, 92), (252, 128), (272, 156), (300, 180), (334, 200), (372, 214), (410, 222)]
BR_Z0, BR_Z1, BR_U = 197.0, 176.0, 0.42

def branch_z(u):
    return BR_Z0 + (BR_Z1 - BR_Z0) * u / BR_U

def _branch_pts():
    out = []
    keys = [C0 + AX * s_ + PX * l_ for s_, l_ in BRANCH_SL]
    for a, b in zip(keys, keys[1:]):
        n = max(2, int((a - b).length / 6.0))
        for i in range(n):
            out.append(a.lerp(b, i / n))
    out.append(keys[-1])
    return out

BRANCH = _branch_pts()

def seg_dist(p, pts):
    best, bu = 1e9, 0.0
    tot = len(pts) - 1
    for i in range(tot):
        a, b = pts[i], pts[i + 1]
        ab = b - a
        u = clamp((p - a).dot(ab) / max(ab.length_squared, 1e-6))
        d = (p - (a + ab * u)).length
        if d < best:
            best, bu = d, (i + u) / tot
    return best, bu

# ------------------------------------------------------------------------------------------------ obsidian path
# waypoints in (s, l) of the lava delta frame with explicit path height; ledge at the end
PATH_KEYS = [(650, -215, 0.5), (560, -160, 1.5), (500, -118, 22), (462, -100, 40), (430, -80, 50), (418, -66, 54),
             (406, -58, 56), (381, -163, 120), (370, -168, 122), (360, -156, 125), (338, -96, 134), (328, -62, 138),
             (322, -52, 140), (296, -148, 208), (288, -152, 210), (276, -140, 213), (254, -108, 219), (242, -88, 223)]
LEDGE = (233, -64, 224.0)   # lookout ledge centre (s, l, z), overhangs the channel west wall just below the main fall
STAIR_GRADE = 0.3           # steeper path sections are built as steps cut into the basalt
PATH_W = 5.0

def sl_to_xy(s, l):
    return C0 + AX * s + PX * l

def _path_pts():
    keys = [(sl_to_xy(s, l), z) for s, l, z in PATH_KEYS]
    pts = []
    for (p0, z0), (p1, z1) in zip(keys, keys[1:]):
        n = max(2, int((p1 - p0).length / 5.5))
        for i in range(n):
            u = i / n
            pts.append((p0.lerp(p1, u), z0 + (z1 - z0) * u))
    pts.append(keys[-1])
    # smooth corners
    for it in range(3):
        sm = [pts[0]]
        for i in range(1, len(pts) - 1):
            sm.append(((pts[i - 1][0] + pts[i][0] * 2 + pts[i + 1][0]) / 4, pts[i][1]))
        sm.append(pts[-1])
        pts = sm
    for it in range(6):   # spread the grade at the turns into the stairs
        pts = [pts[0]] + [(pts[i][0], (pts[i - 1][1] + 2 * pts[i][1] + pts[i + 1][1]) / 4) for i in range(1, len(pts) - 1)] + [pts[-1]]
    return pts

PATH = _path_pts()
LEDGE_XY = sl_to_xy(LEDGE[0], LEDGE[1])

def carve_path(x, y, z):
    p = Vector((x, y))
    best, bz = 1e9, 0.0
    if not (-480 < x < 200 and -560 < y < 100):
        return z
    for i in range(0, len(PATH) - 1):
        a, za = PATH[i]
        b, zb = PATH[i + 1]
        ab = b - a
        L2 = ab.length_squared
        u = clamp((p - a).dot(ab) / L2) if L2 > 0 else 0.0
        d = (p - (a + ab * u)).length
        if d < best:
            best, bz = d, za + (zb - za) * u
    dl = (p - LEDGE_XY).length
    s_, l_ = scar_coords(x, y)
    if dl < 26 and dl < best and l_ - meander(s_) < -(chan_w(s_) + 1):
        best, bz = dl * 0.55, LEDGE[2]
    W0, W1 = PATH_W + 3, PATH_W + 15
    if best < W0:
        return bz - 0.4
    if best < W1:
        k = sstep(W0, W1, best)
        return (bz - 0.4) * (1 - k) + z * k
    return z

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

def add_box(bm, c, size, col, rz=0.0, rx=0.0, ry=0.0, shade=True, taper=1.0, bottom=True):
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
    co = []
    for z in (-sz, sz):
        k = 1.0 if z < 0 else taper
        for x, y in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
            co.append(M @ Vector((x * k, y * k, z)))
    v = [bm.verts.new(p) for p in co]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for i, fi in enumerate(faces):
        if i == 0 and not bottom:
            continue
        f = bm.faces.new([v[j] for j in fi])
        k = 1.0 if not shade else (1.1 if i == 1 else (0.78 if i == 0 else 0.9 + 0.06 * (i % 2)))
        paint(bm, f, mul(col, k))

def add_prism(bm, c, rad, n, h, col, rz=0.0, top_col=None, tilt=(0.0, 0.0)):
    cx, cy, cz = c
    bot, top = [], []
    for i in range(n):
        a = rz + TAU * i / n
        x, y = math.cos(a) * rad, math.sin(a) * rad
        bot.append(bm.verts.new((cx + x, cy + y, cz)))
        top.append(bm.verts.new((cx + x, cy + y, cz + h + x * tilt[0] + y * tilt[1])))
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        paint(bm, f, mul(col, 0.8 + 0.25 * max(0.0, math.cos(rz + TAU * (i + 0.5) / n - 2.6))))
    f = bm.faces.new(top)
    paint(bm, f, top_col or mul(col, 1.3))

def add_blob(bm, c, rad, col_fn, subdiv=1, squash=(1, 1, 1), jitter=0.2, seed=0, per_vertex=False):
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=subdiv, radius=1.0)
    rnd = random.Random(seed)
    vmap = {}
    for v in tmp.verts:
        d = v.co.normalized()
        k = 1 + jitter * (fbm(d.x * 2.2 + seed * 0.37, d.y * 2.2 + d.z * 1.7, seed) * 2)
        vmap[v] = bm.verts.new(Vector((d.x * rad * squash[0] * k, d.y * rad * squash[1] * k, d.z * rad * squash[2] * k)) + Vector(c))
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.normal_update()
        if per_vertex:
            lay = bm.loops.layers.color['Col']
            for lp, v0 in zip(nf.loops, f.verts):
                cc = col_fn(lp.vert.co, v0.co.normalized(), rnd)
                lp[lay] = (cc[0], cc[1], cc[2], 1.0)
        else:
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

def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)

# ------------------------------------------------------------------------------------------------ materials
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

# ------------------------------------------------------------------------------------------------ build: massif
GX0, GX1, GY0, GY1, GS = -560, 560, -600, 520, 4.0

def build_massif():
    nx = int((GX1 - GX0) / GS) + 1
    ny = int((GY1 - GY0) / GS) + 1
    bm = bmesh.new()
    vs = []
    for j in range(ny):
        y = GY0 + j * GS
        row = []
        for i in range(nx):
            x = GX0 + i * GS
            z = height(x, y)
            if i == 0 or j == 0 or i == nx - 1 or j == ny - 1:
                z = -7.0
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new('massif_hi')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('massif_hi', me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new('dec', 'DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = DEC_RATIO
    mod.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    low = bmesh.new()
    low.from_mesh(ev.to_mesh())
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bmesh.ops.triangulate(low, faces=low.faces[:])
    low.normal_update()
    return low

DEC_RATIO = 0.036

def face_colour(cen, nz):
    x, y, z = cen.x, cen.y, cen.z
    rnd = 0.9 + 0.2 * _h(int(x * 2.7), int(y * 2.7), 77)
    s, l = scar_coords(x, y)
    if nz < 0.62:   # cliff: strata bands
        band = int(math.floor((z + 3 * fbm(x / 30, y / 30, 4)) / 7.0))
        base = (C['cliff_a'], C['cliff_b'], C['cliff_a'], C['cliff_ox'], C['cliff_b'], C['cliff_hi'])[band % 6]
        col = mul(base, rnd)
        cliff = True
    else:
        cliff = False
        hz = clamp(z / 380)
        col = mix(C['ash_dk'], C['ash'], 0.5 + 1.6 * fbm(x / 70, y / 70, 12))
        col = mix(col, C['ash_hi'], hz * 0.8)
        if z < 3:
            col = mix(C['plain'], C['ash_dk'], 0.5 + fbm(x / 40, y / 40, 13))
        dc = (Vector((x, y)) - C0).length
        if RIM_R - 30 < dc < RIM_R + 40 and z > 330:
            col = mix(col, C['sulphur'], 0.55 * (0.5 + 1.5 * fbm(x / 25, y / 25, 14)))
        col = mul(col, rnd)
    # scorch near lava
    if s > 60:
        al = abs(l - meander(s))
        wc = chan_w(s)
        if al < wc + 26:
            col = mix(col, C['scorch'], 0.75 * (1 - clamp((al - wc + 4) / 30)))
    if 100 < x < 420 and -480 < y < -60:
        db, ub = seg_dist(Vector((x, y)), BRANCH)
        if db < 26:
            col = mix(col, C['scorch'], 0.75 * (1 - db / 26))
    dp = (Vector((x, y)) - POOL_C).length
    if dp < POOL_R + 50:
        col = mix(col, C['scorch'], 0.6 * (1 - clamp((dp - POOL_R) / 50)))
    if (Vector((x, y)) - C0).length < RIM_R * 0.8 and z < LAKE_Z + 30:
        col = mix(C['cliff_a'], C['scorch'], 0.7)
    return col, cliff

def paint_massif(bm):
    lay = bm.loops.layers.color.new('Col')
    cliff_faces = []
    for f in bm.faces:
        cen = f.calc_center_median()
        col, cliff = face_colour(cen, f.normal.z)
        for lp in f.loops:
            lp[lay] = (col[0], col[1], col[2], 1.0)
        if cliff:
            cliff_faces.append(f)
    return cliff_faces

def split_massif(bm, cliff_faces):
    """Two meshes: cliffs and gentle slopes (so a flat fallback colour per MeshPart still reads two-tone)."""
    cs = set(cliff_faces)
    a = bm.copy()
    b = bm
    del_a = [f for i, f in enumerate(a.faces) if not _is_cliff(f)]
    bmesh.ops.delete(a, geom=del_a, context='FACES')
    del_b = [f for f in b.faces if _is_cliff(f)]
    bmesh.ops.delete(b, geom=del_b, context='FACES')
    return a, b

def _is_cliff(f):
    return f.normal.z < 0.62

# ------------------------------------------------------------------------------------------------ build: lava
def lava_rows(bm, rows, cols_fn):
    """rows: list of lists of points (same length). cols_fn(i, j) -> colour of vertex (painted per loop)."""
    lay = bm.loops.layers.color['Col']
    V = [[bm.verts.new(p) for p in r] for r in rows]
    for i in range(len(V) - 1):
        for j in range(len(V[i]) - 1):
            f = bm.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j]))
            for lp in f.loops:
                ii = i if lp.vert in (V[i][j], V[i][j + 1]) else i + 1
                jj = j if lp.vert in (V[i][j], V[i + 1][j]) else j + 1
                c = cols_fn(ii, jj)
                lp[lay] = (c[0], c[1], c[2], 1.0)
    return V

LAT = [-1.0, -0.88, -0.62, -0.34, -0.08, 0.2, 0.46, 0.7, 0.9, 1.0]   # cross-section of a lava ribbon

def lat_col(i, j, hot):
    a = abs(LAT[j])
    if a > 0.95:
        return C['crust']
    if a > 0.85:
        return C['lava_edge']
    if hot > 0.8:      # falls: vertical streaks of white-yellow and orange
        v = 0.5 + 0.5 * math.sin(j * 2.6 + 0.7)
        return mix(C['lava_edge'], C['lava_core'], (0.25 + 0.75 * v) * (1.2 - a))
    if _h(i // 2, j, 5) < 0.3 + 0.25 * (1 - hot):   # runs: cooled crust skin in patches
        return mix(C['crust'], C['lava_edge'], 0.35)
    return mix(C['lava_mid'], C['lava_hot'], hot * (1.2 - a))

def build_lava(rocks, ground):
    bm = new_bm()
    rr = random.Random(77)
    # caldera lake: polar disc
    rings = [0, 20, 42, 62, 78, 88]
    ring_v = []
    nseg = 28
    for ri, r in enumerate(rings):
        row = []
        for k in range(1 if r == 0 else nseg):
            th = TAU * k / nseg
            rj = r * (1 + 0.08 * math.sin(th * 3 + 1))
            row.append(bm.verts.new((C0.x + math.cos(th) * rj * 1.08, C0.y + math.sin(th) * rj, LAKE_Z)))
        ring_v.append(row)
    lay = bm.loops.layers.color['Col']
    def lake_col(ri, th):
        if ri == len(rings) - 1:
            return C['lava_edge']
        return mix(C['lava_core'], C['lava_mid'], ri / (len(rings) - 1) + 0.25 * math.sin(th * 5))
    for ri in range(len(rings) - 1):
        a, b = ring_v[ri], ring_v[ri + 1]
        for k in range(nseg):
            k1 = (k + 1) % nseg
            if len(a) == 1:
                f = bm.faces.new((a[0], b[k], b[k1]))
            else:
                f = bm.faces.new((a[k], b[k], b[k1], a[k1]))
            for lp in f.loops:
                c = lake_col(ri if lp.vert in a else ri + 1, TAU * k / nseg)
                lp[lay] = (c[0], c[1], c[2], 1.0)
    # crust plates on the lake (in rocks mesh)
    for i in range(9):
        a = rr.uniform(0, TAU)
        r = rr.uniform(25, 70)
        add_prism(rocks, (C0.x + math.cos(a) * r, C0.y + math.sin(a) * r, LAKE_Z - 0.6), rr.uniform(4, 9), 5, 1.6,
                  C['crust'], rz=rr.uniform(0, 6), top_col=mul(C['crust'], 1.1))
    # main channel + falls: rows along s
    ss = []
    s = 92.0
    while s < 520:
        ss.append(s)
        nxt = 7.0
        for (s0, s1) in FALLS:
            if s0 - 6 <= s < s1 + 4:
                nxt = 2.2
        s += nxt
    ss.append(520)
    rows, hots = [], []
    for s in ss:
        wc = chan_w(s) - 4
        if s > 470:
            wc = wc + (s - 470) * 0.7
        fz = floor_z(s)
        # inside a fall: lava leaves the lip in a convex arc, landing at the foot
        lift = 1.6
        hot = 0.35
        for (s0, s1) in FALLS:
            if s0 <= s <= s1:
                u = (s - s0) / (s1 - s0)
                z0, z1 = floor_z(s0), floor_z(s1)
                fz = z0 - (z0 - z1) * u * u
                lift = 3.0 + 4 * math.sin(math.pi * u)
                hot = 1.0
            elif s1 < s < s1 + 18:
                hot = max(hot, 1.0 - (s - s1) / 18 * 0.45)
            elif s0 - 14 < s < s0:
                hot = max(hot, 0.85)
        m = meander(s)
        row = []
        for k, a in enumerate(LAT):
            l = m + a * wc
            p = C0 + AX * s + PX * l
            z = fz - 2.5 + 0.006 * (a * wc) ** 2 + lift + (1.2 if abs(a) > 0.95 else 0)
            if s > 470:
                z = max(z, 0.6)
            row.append(Vector((p.x, p.y, z)))
        rows.append(row)
        hots.append(hot)
    lava_rows(bm, rows, lambda i, j: lat_col(i, j, hots[i]))
    # east side-branch ribbon, draped on the terrain (steep part = a narrower second fall)
    brows, bhot = [], []
    for i, p in enumerate(BRANCH):
        a = BRANCH[max(i - 1, 0)]
        b = BRANCH[min(i + 1, len(BRANCH) - 1)]
        d = (b - a).normalized()
        n = Vector((-d.y, d.x))
        u = i / (len(BRANCH) - 1)
        w = 9 + 4 * u
        g0 = ground(p.x, p.y)
        g1 = ground(b.x, b.y)
        steep = (g0 - g1) / max(0.1, (b - p).length) if b != p else 0
        row = []
        for k, aa in enumerate(LAT):
            q = p + n * (aa * w)
            if u < BR_U:
                zq = branch_z(u) - 2.0 + 0.02 * (aa * w) ** 2 + 1.5
            else:
                zq = ground(q.x, q.y) * 0.3 + g0 * 0.7 + 1.4 + (2.0 if steep > 0.8 else 0)
            zq = max(zq, ground(q.x, q.y) + 1.0)
            row.append(Vector((q.x, q.y, zq + (1.0 if abs(aa) > 0.95 else 0))))
        brows.append(row)
        bhot.append(1.0 if steep > 0.8 else 0.4)
    lava_rows(bm, brows, lambda i, j: lat_col(i, j, bhot[i]))
    # crust boulders along the channel banks (break the clean edge)
    for i in range(30):
        s_ = rr.uniform(120, 500)
        side = rr.choice((-1, 1))
        l_ = meander(s_) + side * (chan_w(s_) - 4 + rr.uniform(-2, 3))
        q = sl_to_xy(s_, l_)
        add_prism(rocks, (q.x, q.y, floor_z(s_) - 4), rr.uniform(2.5, 5.5), 5, rr.uniform(6, 10), C['crust'],
                  rz=rr.uniform(0, 6), top_col=mix(C['crust'], C['col_top'], 0.4), tilt=(rr.uniform(-.3, .3), rr.uniform(-.3, .3)))
    # base pool (irregular disc), crust islands
    nseg = 30
    pr = [0, 25, 45, POOL_R - 4, POOL_R + 3]
    prev = None
    for ri, r in enumerate(pr):
        row = []
        for k in range(1 if r == 0 else nseg):
            th = TAU * k / nseg
            rj = r * (1 + 0.12 * math.sin(th * 3 + 0.5) + 0.06 * math.sin(th * 7))
            row.append(bm.verts.new((POOL_C.x + math.cos(th) * rj * 1.25, POOL_C.y + math.sin(th) * rj, 0.4 if ri < 4 else 0.9)))
        if prev is not None:
            for k in range(nseg):
                k1 = (k + 1) % nseg
                f = bm.faces.new((prev[0], row[k], row[k1])) if len(prev) == 1 else bm.faces.new((prev[k], row[k], row[k1], prev[k1]))
                for lp in f.loops:
                    rii = ri if lp.vert in row else ri - 1
                    c = (C['lava_core'], C['lava_hot'], C['lava_mid'], C['lava_edge'], C['crust'])[rii]
                    lp[lay] = (c[0], c[1], c[2], 1.0)
        prev = row
    for i in range(7):
        a = rr.uniform(0, TAU)
        r = rr.uniform(20, 52)
        add_prism(rocks, (POOL_C.x + math.cos(a) * r * 1.2, POOL_C.y + math.sin(a) * r, -0.5), rr.uniform(3, 7), 5, 1.8,
                  C['crust'], rz=rr.uniform(0, 6))
    # crater glows of the W and SE cones
    for key in ('W', 'SE'):
        cen, hh, rr_, cr, cd = CONES[key]
        zc = ground(cen.x, cen.y) + 2.5
        n = 12
        ctr = bm.verts.new((cen.x, cen.y, zc))
        ring = [bm.verts.new((cen.x + math.cos(TAU * k / n) * cr * 0.8, cen.y + math.sin(TAU * k / n) * cr * 0.8, zc))
                for k in range(n)]
        for k in range(n):
            f = bm.faces.new((ctr, ring[k], ring[(k + 1) % n]))
            for lp in f.loops:
                c = C['lava_hot'] if lp.vert is ctr else C['lava_edge']
                lp[lay] = (c[0], c[1], c[2], 1.0)
    # ember / ash fields: glowing cracks around the base (thin jagged polys lying on the ground)
    cracks = 0
    tries = 0
    while cracks < 52 and tries < 4000:
        tries += 1
        a = rr.uniform(0, TAU)
        d = rr.uniform(250, 560)
        p = C0 + Vector((math.cos(a), math.sin(a))) * d
        if (p - LEDGE_XY).length < 30:
            continue
        g = ground(p.x, p.y)
        if g > 140 or g < -4 or min((pp[0] - p).length for pp in PATH[::3]) < 14:
            continue
        L = rr.uniform(10, 26)
        ang = rr.uniform(0, TAU)
        pts = []
        q = p.copy()
        for k in range(5):
            ang += rr.uniform(-0.7, 0.7)
            q = q + Vector((math.cos(ang), math.sin(ang))) * L / 4
            pts.append(q.copy())
        w = rr.uniform(0.7, 1.4)
        rowsl, rowsr = [], []
        for k, q in enumerate(pts):
            dirv = (pts[min(k + 1, 4)] - pts[max(k - 1, 0)]).normalized()
            nrm = Vector((-dirv.y, dirv.x)) * w * (1.0 - abs(k - 2) / 3)
            zq = ground(q.x, q.y) + 0.35
            rowsl.append(Vector((q.x + nrm.x, q.y + nrm.y, zq)))
            rowsr.append(Vector((q.x - nrm.x, q.y - nrm.y, zq)))
        lava_rows(bm, [rowsl, rowsr], lambda i, j: C['lava_mid'] if 0 < j < 4 else C['lava_edge'])
        cracks += 1
    return bm

# ------------------------------------------------------------------------------------------------ build: columns, rocks
def build_columns(rocks, ground):
    rr = random.Random(301)
    n = 0
    def cluster(cx, cy, count, rad, hmin, hmax, top_z=None, stepped=False):
        nonlocal n
        for k in range(count):
            a = rr.uniform(0, TAU)
            d = rad * math.sqrt(rr.random())
            x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
            g = ground(x, y)
            h = rr.uniform(hmin, hmax)
            if stepped:
                h = hmax * (1 - d / rad * 0.7) * rr.uniform(0.8, 1.05)
            r = rr.uniform(2.6, 4.4)
            col = mix(C['col_a'], C['col_b'], rr.random())
            add_prism(rocks, (x, y, g - 6), r, 6, h + 6, col, rz=rr.uniform(0, 1), top_col=mix(C['col_top'], col, rr.random() * 0.5),
                      tilt=(rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15)))
            n += 1
    # organ-pipe walls beside each fall (both sides of the channel, just below the lip)
    for (s0, s1) in FALLS:
        for side in (-1, 1):
            s = s1 + 4
            l = meander(s) + side * (chan_w(s) + 9)
            p = sl_to_xy(s, l)
            top = floor_z(s0) + 18
            g = ground(p.x, p.y)
            cluster(p.x, p.y, 6 if s0 != 386 else 9, 13, 0, max(10.0, top - g), stepped=True)
    # columns along the lobe front cliffs and around the base
    for i in range(12):
        s = rr.uniform(130, 470)
        side = rr.choice((-1, 1))
        l = meander(s) + side * (lobe_w(s) + rr.uniform(2, 16))
        p = sl_to_xy(s, l)
        if (p - LEDGE_XY).length < 40:
            continue
        cluster(p.x, p.y, rr.randint(3, 6), 10, 8, 26)
    # basalt spires on the caldera rim and along the ridges: break the silhouette
    for i in range(30):
        th = rr.uniform(0, TAU)
        if ang_dist(th, TH_B) < math.radians(40):
            continue
        rr_ = RIM_R * rr.uniform(1.0, 1.25) if i < 18 else rr.uniform(160, 300)
        q = C0 + Vector((math.cos(th) * rr_ * 1.1, math.sin(th) * rr_ * 0.97))
        g = ground(q.x, q.y)
        h = rr.uniform(14, 34) if i < 18 else rr.uniform(12, 26)
        r = rr.uniform(4.5, 8.5)
        lean = (math.cos(th) * 0.25, math.sin(th) * 0.25)
        add_prism(rocks, (q.x, q.y, g - 8), r, 5, h + 8, mix(C['col_a'], C['cliff_ox'], rr.random() * 0.5), rz=rr.uniform(0, 6),
                  top_col=C['col_top'], tilt=lean)
        add_prism(rocks, (q.x + r * 0.9, q.y - r * 0.4, g - 6), r * 0.55, 5, h * 0.6 + 6, C['col_b'], rz=rr.uniform(0, 6))
        n += 2
    # boulders on the plain and slopes (low-poly blobs)
    def bcol(c, f, rnd):
        return mul(mix(C['col_a'], C['cliff_ox'], rnd.random() * 0.4), 0.9 + 0.3 * max(0.0, f.normal.z))
    for i in range(26):
        a = rr.uniform(0, TAU)
        d = rr.uniform(300, 560)
        p = C0 + Vector((math.cos(a), math.sin(a))) * d
        g = ground(p.x, p.y)
        if g > 40:
            continue
        rad = rr.uniform(3, 9)
        add_blob(rocks, (p.x, p.y, g + rad * 0.2), rad, bcol, subdiv=1, squash=(1.2, 1.0, 0.7), jitter=0.35, seed=900 + i)
    return n

# ------------------------------------------------------------------------------------------------ build: path, ledge, lanterns
def lantern(stone, glass, base, h=6.5, rz=0.0):
    x, y, z = base
    add_box(stone, (x, y, z + h / 2 - 0.5), (0.8, 0.8, h + 1), C['iron'], rz=rz, bottom=False, taper=0.7)
    add_box(glass, (x, y, z + h + 1.0), (1.9, 1.9, 2.1), C['lantern'], rz=rz, shade=False)
    add_box(stone, (x, y, z + h + 2.45), (2.6, 2.6, 0.8), C['iron'], rz=rz, taper=0.35, bottom=False)

LANTERNS = []

def build_path(ground):
    st, gl = new_bm(), new_bm()
    lay = st.loops.layers.color['Col']
    # ribbon rows (point, z, direction); steep sections become steps (tread + riser rows)
    rows = []
    i = 0
    while i < len(PATH) - 1:
        p0, z0 = PATH[i]
        p1, z1 = PATH[i + 1]
        d = (p1 - p0).normalized()
        g = (z1 - z0) / max(0.01, (p1 - p0).length)
        if abs(g) <= STAIR_GRADE:
            rows.append((p0, z0, d, False))
        else:
            rise = 1.6
            nst = max(1, int(round(abs(z1 - z0) / rise)))
            for k in range(nst):
                pa = p0.lerp(p1, k / nst)
                pb = p0.lerp(p1, (k + 1) / nst)
                zk = z0 + (z1 - z0) * (k + 0.5) / nst
                rows.append((pa, zk, d, True))
                rows.append((pb, zk, d, True))
        i += 1
    rows.append((PATH[-1][0], PATH[-1][1], d, False))
    R = []
    for p, z, d, _st in rows:
        n = Vector((-d.y, d.x))
        row = []
        for off, dz in ((-PATH_W - 1.6, 1.0), (-PATH_W, 0.35), (PATH_W, 0.35), (PATH_W + 1.6, 1.0)):
            q = p + n * off
            if dz is None:
                row.append(Vector((q.x, q.y, min(z - 2.0, ground(q.x, q.y) - 1.0))))
            else:
                row.append(Vector((q.x, q.y, z + dz)))
        R.append(row)
    V = [[st.verts.new(q) for q in r] for r in R]
    # side skirts under the steps (hide the gap between stepped treads and the carved ramp)
    B = [[st.verts.new(R[i][0] - Vector((0, 0, 2.6))), st.verts.new(R[i][3] - Vector((0, 0, 2.6)))] if rows[i][3] else None
         for i in range(len(R))]
    for i in range(len(R) - 1):
        if B[i] and B[i + 1]:
            for jv, jb in ((0, 0), (3, 1)):
                f = st.faces.new((V[i][jv], V[i + 1][jv], B[i + 1][jb], B[i][jb]))
                paint(st, f, mul(C['obs_curb'], 0.7))
    for i in range(len(V) - 1):
        for j in range(3):
            f = st.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j]))
            if j == 1:
                col = C['obs'] if i % 2 else mix(C['obs'], C['obs_hi'], 0.7)
            else:
                col = C['obs_curb']
            paint(st, f, col)
    # lanterns every ~22 studs, alternating sides
    acc, side = 0.0, 1
    for i in range(1, len(PATH)):
        acc += (PATH[i][0] - PATH[i - 1][0]).length
        if acc > 22:
            acc = 0.0
            p, z = PATH[i]
            d = (PATH[min(i + 1, len(PATH) - 1)][0] - PATH[i - 1][0]).normalized()
            n = Vector((-d.y, d.x)) * side
            q = p + n * (PATH_W + 2.4)
            gz = max(z - 0.4, ground(q.x, q.y))
            lantern(st, gl, (q.x, q.y, gz), rz=math.atan2(d.y, d.x))
            LANTERNS.append((q.x, q.y, gz + 7.5))
            side = -side
    # lookout ledge: obsidian slab platform with parapet, two lanterns, broken obelisk
    c = LEDGE_XY
    z = LEDGE[2]
    ang = math.atan2(PX.y, PX.x)
    add_box(st, (c.x, c.y, z - 3.0), (30, 24, 6.4), mix(C['obs'], C['obs_hi'], 0.3), rz=ang, bottom=False)
    for k in range(-3, 4):  # parapet blocks on the channel side (+PX) and the downstream side
        q = c + PX * 14.5 + AX * (k * 3.6)
        add_box(st, (q.x, q.y, z + 1.4 + (0.6 if k % 2 else 0)), (1.6, 2.8, 2.8 + (1.2 if k % 2 else 0)), C['obs_curb'], rz=ang, bottom=False)
    for k in range(-2, 4):
        q = c + AX * 11.5 + PX * (k * 3.6)
        add_box(st, (q.x, q.y, z + 1.4), (2.8, 1.6, 2.8), C['obs_curb'], rz=ang, bottom=False)
    for off in (Vector((0, 0)) + PX * 12 - AX * 10, PX * 12 + AX * 10):
        q = c + off
        lantern(st, gl, (q.x, q.y, z), h=7.5, rz=ang)
        LANTERNS.append((q.x, q.y, z + 8.5))
    q = c - PX * 8 - AX * 6   # broken obsidian obelisk with a glowing rune slit (lantern glass)
    add_box(st, (q.x, q.y, z + 5), (3.2, 3.2, 10), C['obs'], rz=ang + 0.3, taper=0.8, bottom=False)
    add_box(st, (q.x + 1.5, q.y + 0.5, z + 11.5), (2.4, 2.4, 3.5), C['obs'], rz=ang + 0.9, rx=0.35, bottom=False)
    add_box(gl, (q.x, q.y, z + 6), (3.35, 0.5, 3.0), C['lantern'], rz=ang + 0.3, shade=False)
    return st, gl

# ------------------------------------------------------------------------------------------------ build: plume
def build_plume():
    """Billowing column: many separate puffs rising from the lake, growing and leaning east-north-east with the wind;
    dense and warm-lit at the bottom, then fewer, smaller, lighter puffs with gaps (upper mesh, Transparency ~0.3)."""
    lo, hi = new_bm(), new_bm()
    rr = random.Random(653)
    z0 = LAKE_Z + 10
    puffs = []

    def centre(t):
        return Vector((C0.x + 470 * t ** 1.9 + 12 * math.sin(t * 9), C0.y + 120 * t ** 1.5, z0 + 520 * t ** 0.8))
    # lower column: rings of puffs around the bending centreline, widening upward
    nl = 9
    for li in range(nl):
        t = 0.62 * li / (nl - 1)
        c = centre(t)
        R0 = 58 + 260 * t * (1 - 0.6 * t)
        k = 2 if li < 1 else (3 if li < 3 else 4)
        for j in range(k):
            a = TAU * j / k + li * 1.1 + rr.uniform(-0.35, 0.35)
            off = R0 * (0.62 if li else 0.4) * rr.uniform(0.75, 1.2)
            r = R0 * rr.uniform(0.45, 0.66)
            puffs.append((t, c + Vector((math.cos(a) * off, math.sin(a) * off * 0.75, rr.uniform(-0.25, 0.25) * r)), r))
    # upper: separate puffs drifting downwind, getting smaller, with gaps between them
    for i in range(12):
        t = 0.66 + 0.34 * i / 11
        c = centre(t)
        a = rr.uniform(0, TAU)
        off = (90 + 110 * t) * rr.uniform(0.35, 1.0)
        r = (70 - 42 * (t - 0.66) / 0.34) * rr.uniform(0.75, 1.05)
        puffs.append((t, c + Vector((math.cos(a) * off, math.sin(a) * off * 0.6, rr.uniform(-30, 30))), r))
    for i in range(6):   # last wisps
        t = 1.0 + 0.05 * i
        c = centre(1.0) + Vector((rr.uniform(60, 260), rr.uniform(-40, 90), rr.uniform(-50, 50)))
        puffs.append((t, c, rr.uniform(12, 24)))
    zmin, zmax = z0, z0 + 600

    def colf(p, n, rnd):
        hgt = clamp((p.z - zmin) / (zmax - zmin))
        col = mix(C['smoke_lo'], C['smoke_mid'], hgt * 3.0)
        col = mix(col, C['smoke_hi'], (hgt - 0.3) * 1.5)
        col = mul(col, 0.88 + 0.24 * clamp(n.z * 0.5 + 0.5))
        under = clamp(-n.z + 0.1) * clamp(1.0 - hgt * 5.0)
        return mix(col, C['smoke_glow'], under * 1.05)
    for i, (t, c, r) in enumerate(puffs):
        tgt = lo if t < 0.6 else hi
        add_blob(tgt, c, r, colf, subdiv=2, squash=(1.08, 1.0, 0.86), jitter=0.16, seed=600 + i,
                 per_vertex=True)
    return lo, hi

# ------------------------------------------------------------------------------------------------ main build
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def build():
    reset_scene()
    m_rock = mat_vc('M_Skala', 0.92)
    m_lava = mat_vc('M_Lawa', 0.5, emit=True, strength=3.0)
    m_lamp = mat_vc('M_Latarnia', 0.4, emit=True, strength=9.0)
    m_smoke = mat_vc('M_Dym', 1.0)
    m_obs = mat_vc('M_Obsydian', 0.28)
    low = build_massif()
    bvh = BVHTree.FromBMesh(low)

    def ground(x, y):
        hit = bvh.ray_cast(Vector((x, y, 2000)), Vector((0, 0, -1)))
        return hit[0].z if hit[0] else height(x, y)
    cliffs = paint_massif(low)
    cliff_bm, ash_bm = split_massif(low, cliffs)
    rocks = new_bm()
    lava = build_lava(rocks, ground)
    ncol = build_columns(rocks, ground)
    path, glass = build_path(ground)
    p_lo, p_hi = build_plume()
    objs = [
        to_obj(cliff_bm, 'Wulkan_Skala', [m_rock]),
        to_obj(ash_bm, 'Wulkan_Popiol', [m_rock]),
        to_obj(rocks, 'Wulkan_Kolumny', [m_rock]),
        to_obj(path, 'Wulkan_Sciezka', [m_obs]),
        smooth(to_obj(p_lo, 'Wulkan_Pioropusz_Dol', [m_smoke])),
        smooth(to_obj(p_hi, 'Wulkan_Pioropusz_Gora', [m_smoke])),
        to_obj(lava, 'Wulkan_Lawa', [m_lava]),
        to_obj(glass, 'Wulkan_Latarnie', [m_lamp]),
    ]
    total = 0
    for o in objs:
        total += tris(o)
        print(f'TRIS {o.name}: {tris(o)}')
    print(f'TRIS TOTAL: {total}   columns: {ncol}   lanterns: {len(LANTERNS)}')
    xs = [v.co for o in objs[:4] for v in o.data.vertices if v.co.z > -1]
    print('BOUNDS massif x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f' % (min(v.x for v in xs), max(v.x for v in xs),
          min(v.y for v in xs), max(v.y for v in xs), min(v.z for v in xs), max(v.z for v in xs)))
    print('LEDGE', tuple(round(v, 1) for v in (LEDGE_XY.x, LEDGE_XY.y, LEDGE[2])))
    print('PATH start', tuple(round(v, 1) for v in (PATH[0][0].x, PATH[0][0].y, PATH[0][1])))
    for (p, z) in PATH[1:]:
        pass
    steep = max(abs(PATH[i + 1][1] - PATH[i][1]) / max(0.01, (PATH[i + 1][0] - PATH[i][0]).length) for i in range(len(PATH) - 1))
    print('PATH max grade %.2f (%.0f deg)' % (steep, math.degrees(math.atan(steep))))
    return objs, ground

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

def add_fog(mat, k=0.00011, amt=0.85):
    nt = mat.node_tree
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    src = out.inputs['Surface'].links[0].from_socket
    cam = nt.nodes.new('ShaderNodeCameraData')
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = -k
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'EXPONENT'
    m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'SUBTRACT'; m3.inputs[0].default_value = 1.0
    m4 = nt.nodes.new('ShaderNodeMath'); m4.operation = 'MULTIPLY'; m4.inputs[1].default_value = amt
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

def setup_render():
    import addon_utils
    addon_utils.enable('cycles', default_set=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = (640, 400) if PREVIEW else (1280, 800)
    sc.render.resolution_percentage = 100
    try:
        sc.view_settings.view_transform = 'Standard'
        sc.view_settings.look = 'Medium High Contrast'
    except Exception:
        pass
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
    els[0].position, els[0].color = 0.0, (*srgb('#A39AAE'), 1)
    els[1].position, els[1].color = 0.65, (*srgb('#1A2038'), 1)
    e = els.new(0.07); e.color = (*srgb('#7A82A4'), 1)
    e = els.new(0.28); e.color = (*srgb('#323C60'), 1)
    sx = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sx.inputs[0])
    warm = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(sx.outputs['X'], warm.inputs[0])
    warm.inputs[1].default_value, warm.inputs[2].default_value = 0.0, -1.0
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
    nt.links.new(ramp.outputs['Color'], mixc.inputs[6])
    mixc.inputs[7].default_value = (*srgb('#D0906C'), 1)
    band = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(sep.outputs['Z'], band.inputs[0])
    band.inputs[1].default_value, band.inputs[2].default_value = 0.18, 0.0
    fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'
    nt.links.new(warm.outputs[0], fac.inputs[0]); nt.links.new(band.outputs[0], fac.inputs[1])
    f2 = nt.nodes.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; f2.inputs[1].default_value = 0.6
    nt.links.new(fac.outputs[0], f2.inputs[0])
    nt.links.new(f2.outputs[0], mixc.inputs[0])
    nt.links.new(mixc.outputs[2], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy = 5.0
    sun.data.color = srgb('#FFAE80')
    sun.data.angle = math.radians(2)
    sun.rotation_euler = Vector((-0.88, -0.42, 0.30)).normalized().to_track_quat('Z', 'Y').to_euler()
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'SUN'))
    fill.data.energy = 1.0
    fill.data.color = srgb('#8EA0D0')
    fill.rotation_euler = Vector((0.5, -0.7, 0.6)).normalized().to_track_quat('Z', 'Y').to_euler()
    sc.collection.objects.link(fill)
    pb = new_bm()
    add_poly(pb, [(-16000, -16000, -5.0), (16000, -16000, -5.0), (16000, 16000, -5.0), (-16000, 16000, -5.0)], C['plain'])
    to_obj(pb, 'Plain', [bpy.data.materials['M_Skala']])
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
    to_obj(pk, 'Peaks', [bpy.data.materials['M_Skala']])
    # render-only lights standing in for Roblox PointLights (listed in WPISY)
    def plight(name, loc, energy, col, size=20):
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'POINT'))
        o.data.energy = energy
        o.data.color = srgb(col)
        o.data.shadow_soft_size = size
        o.location = loc
        sc.collection.objects.link(o)
    plight('L_Lake', (C0.x, C0.y, LAKE_Z + 12), 5e6, '#FF7A30', 40)
    for (s0, s1) in FALLS:
        p = sl_to_xy(s1 + 14, meander(s1))
        plight(f'L_Fall{s0}', (p.x, p.y, floor_z(s1) + 18), 2.2e5, '#FF8A3A', 16)
    plight('L_Pool', (POOL_C.x, POOL_C.y, 20), 1.2e6, '#FF8A3A', 25)
    for (x, y, z) in LANTERNS:
        plight('L_Lan', (x, y, z), 6000, '#FFB35C', 1)
    for m in bpy.data.materials:
        if m.name != 'M_Latarnia':
            add_fog(m)
    # upper plume part rendered with Transparency ~0.3 as intended in Roblox
    hi = bpy.data.objects['Wulkan_Pioropusz_Gora']
    mt = bpy.data.materials.new('M_Dym_Gora')
    mt.use_nodes = True
    nt2 = mt.node_tree
    bsdf = nt2.nodes.get('Principled BSDF')
    ca = nt2.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
    nt2.links.new(ca.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 1.0
    bsdf.inputs['Alpha'].default_value = 0.72
    add_fog(mt)
    hi.data.materials[0] = mt
    for o in (bpy.data.objects['Wulkan_Pioropusz_Dol'], hi):
        o.visible_shadow = False
    return sc

def traveller(ground, x, y, face=0.0):
    fig = new_bm()
    z = ground(x, y)
    dark = srgb('#2A2830')
    rz = face
    def P(dx, dy, dz):
        return (x + dx * math.cos(rz) - dy * math.sin(rz), y + dx * math.sin(rz) + dy * math.cos(rz), z + dz)
    add_box(fig, P(-0.4, 0, 1.1), (0.6, 0.6, 2.2), dark, rz=rz)
    add_box(fig, P(0.4, 0, 1.1), (0.6, 0.6, 2.2), dark, rz=rz)
    add_box(fig, P(0, 0, 2.95), (1.7, 0.9, 1.6), srgb('#3A3442'), rz=rz, taper=0.9)
    add_box(fig, P(0, 0.3, 2.6), (2.0, 0.35, 2.9), srgb('#5A2E2A'), rz=rz, taper=0.75)
    add_box(fig, P(0, 0, 4.3), (0.95, 0.95, 1.0), srgb('#4A3E3A'), rz=rz)
    add_box(fig, P(1.15, 0, 2.6), (0.25, 0.25, 5.0), srgb('#4A3A2A'), rz=rz)
    return to_obj(fig, 'Traveller', [bpy.data.materials['M_Skala']])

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

def render_all(ground):
    sc = setup_render()
    # close-up: on the path by the plunge pool of the lowest fall, looking up at it
    def near_path(q):
        return min(range(len(PATH)), key=lambda i: (PATH[i][0] - q).length)
    ic = near_path(sl_to_xy(492, -122))
    fall_p = sl_to_xy(390, meander(390) - 4)
    cam_p = PATH[ic][0]
    fig_p = PATH[near_path(sl_to_xy(474, -110))][0] + PX * 1.8
    traveller(ground, fig_p.x, fig_p.y, face=math.atan2(fall_p.y - fig_p.y, fall_p.x - fig_p.x) - math.pi / 2)
    gz = ground(cam_p.x, cam_p.y)
    shots = {
        '1': cam('C_far', (-150, -3000, 80), (90, 0, 360), 60),
        '2': cam('C_34', (-760, -1020, 520), (0, -60, 170), 33),
        '3': cam('C_near', (cam_p.x, cam_p.y, PATH[ic][1] + 6.5), (fall_p.x, fall_p.y, PATH[ic][1] + 34), 24),
    }
    top = cam('C_top', (0, -40, 3000), (0, -40, 0), 50)
    top.data.type = 'ORTHO'; top.data.ortho_scale = 1250
    shots['4'] = top
    for k, c in shots.items():
        if k not in ONLY:
            continue
        sc.camera = c
        sc.render.filepath = os.path.join(HERE, f'{VER}_raw_{k}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
    if not PREVIEW:
        subprocess.run(['python3', os.path.join(HERE, 'post.py'), HERE, VER], check=False)

if __name__ == '__main__':
    objs, ground = build()
    export(objs)
    if RENDER:
        render_all(ground)
