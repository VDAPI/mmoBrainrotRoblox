"""Swiatynia miasta (miasto.swiatynia): "Katedra Switu" (variant A) / "Rotunda Pierwszego Swiatla" (variant B).

The city temple, rebuilt from scratch as the second landmark of the skyline (next to the keep). No real religious
symbols: every ornament is the rising sun, rays, stars and golden rings; stained glass is an abstract dawn pattern in
warm gold (#FFB35C) and cool blue (Neon).

A (Katedra Switu): gothic basilica in pale limestone on a steep escarpment. Two west towers with copper-patina
    octagonal spires (+ a ridge fleche), a dawn rose window, a gabled portal with a gold sun, six bays of flying
    buttresses with pinnacles, a polygonal apse. Inside: nave with columns, pews, altar with a great gold sun disc,
    candles, chandeliers and shafts of light from the windows.
B (Rotunda Pierwszego Swiatla): a centred octagonal rotunda with a ribbed copper dome crowned by a gold sun ring,
    eight flying buttresses around the drum, one slender bell tower and a tall gabled porch. Inside: a round hall
    with a ring of columns, pews facing the altar, the sun disc lit by a shaft from the oculus.

Shared: escarpment terrace with coursed retaining walls, a two-flight stair (street z 0 -> courtyard z 9),
courtyard with two great stone guardians holding swords and gold sun halos, braziers and lanterns.

1 stud = 1 Blender unit, Z up, front (stairs, street) faces -Y. Church floor z = FLOOR (10), courtyard z = COURT (9).
v04 (R26): windows without crossbars: two upright mullions running up into the arch, a hexagonal eye between them; no dark drip under
the sills (it read as the mullion sticking out below).

Export: one mesh per material, `swiatynia_<part>__<RobloxMaterial>`; roof meshes that hide when the player is inside
are `dach_<part>__<RobloxMaterial>`. Render-only helpers (far terrain, pines, grass, peaks, sky, lights) not exported.

    python3 art/zespol/miasto/swiatynia/build.py --variant A|B [--version v01A] [--render 1,2,3,4,9] [--samples 32]
        [--pct 100] [--no-glb]
"""
import bpy, bmesh, sys, os, math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix, Euler, noise
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    if name in argv:
        return argv[argv.index(name) + 1]
    return default


VARIANT = arg('--variant', 'A')
RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '32'))
VERSION = arg('--version', 'v01' + VARIANT)
EXPORT = '--no-glb' not in argv

rng = random.Random(1717)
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

# pale limestone church, darker plinth, slate roofs, copper patina spires, gold sun ornaments (STYL C palette)
mat('mur', 'Limestone', '#A7A49D', 0.86)
mat('mur_jasny', 'Limestone', '#BEB9AD', 0.84)
mat('mur_ciemny', 'Limestone', '#86837C', 0.88)
mat('mur_ochra', 'Limestone', '#9E9484', 0.87)
mat('cokol', 'Slate', '#5E5C59', 0.9)
mat('kamien', 'Slate', '#8E8C88', 0.88)
mat('kamien_jasny', 'Slate', '#A7A49D', 0.86)
mat('kamien_ciemny', 'Slate', '#5E5C59', 0.92)
mat('sadza', 'Slate', '#524F4B', 1.0)
mat('sadza_ciemna', 'Slate', '#45423F', 1.0)
mat('maswerk', 'Slate', '#34353A', 0.8)
mat('mech', 'Grass', '#4C6140', 0.95)
mat('fuga', 'SmoothPlastic', '#1C1B1A', 1.0)
mat('wneka', 'Slate', '#262B36', 0.95)
mat('dach_lupek', 'Slate', '#343B47', 0.82)
mat('dach_listwa', 'Slate', '#262B34', 0.85)
mat('dach_miedz', 'Metal', '#5F8F80', 0.6, 0.35)
mat('dach_miedz_ciemna', 'Metal', '#4A7568', 0.65, 0.35)
mat('miedz', 'Metal', '#5F8F80', 0.6, 0.35)
mat('miedz_ciemna', 'Metal', '#4A7568', 0.65, 0.35)
mat('zloto', 'Metal', '#C9A050', 0.32, 1.0)
mat('dach_zloto', 'Metal', '#C9A050', 0.32, 1.0)
mat('dach_mur', 'Limestone', '#BEB9AD', 0.84)
mat('dach_szklo', 'Neon', '#FFB35C', 0.3, 0, '#FFA846', 4.0)
mat('zloto_swiatlo', 'Neon', '#FFC46A', 0.3, 0, '#FFB44E', 5.0)
mat('szklo_zloto', 'Neon', '#B37D40', 0.3, 0, '#B37631', 1.8)
mat('szklo_blekit', 'Neon', '#26385A', 0.3, 0, '#21345B', 1.55)     # R26 v3: 40 % darker
mat('zelazo', 'Metal', '#1E1E22', 0.45, 0.85)
mat('drewno', 'Wood', '#3B2A1F', 0.82)
mat('deski', 'WoodPlanks', '#2E2017', 0.88)
mat('tkanina', 'Fabric', '#1E2A44', 1.0)
mat('tkanina_zlota', 'Fabric', '#B8924A', 0.9)
mat('posadzka', 'Slate', '#7E7A73', 0.86)
mat('posadzka_jasna', 'Marble', '#B9B2A3', 0.55)
mat('posadzka_ciemna', 'Slate', '#4A4743', 0.88)
mat('wosk', 'SmoothPlastic', '#E2D6BC', 0.7)
mat('plomien', 'Neon', '#FFB35C', 0.4, 0, '#FF9A3A', 6.0)
mat('zar', 'Neon', '#FF7A30', 0.5, 0, '#FF6A20', 5.0)
mat('rdzen', 'Neon', '#FFD08A', 0.4, 0, '#FFC070', 8.0)
mat('teren_trawa', 'Grass', '#557A45', 0.95)
mat('teren_trawa_ciemna', 'Grass', '#3F6136', 0.95)
mat('teren_bruk', 'Cobblestone', '#7E7B76', 0.9)
mat('teren_skala', 'Slate', '#5C6168', 0.9)
mat('teren_skala_ciemna', 'Slate', '#4E545B', 0.92)
mat('bruk', 'Cobblestone', '#7E7B76', 0.9)
mat('smuga', 'Neon', '#FFD9A0', 1.0, 0, '#FFC880', 0.12, 0.06)
mat('smuga_blekit', 'Neon', '#9DB8F0', 1.0, 0, '#88A8F0', 0.12, 0.06)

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
    if bevel > 0 and min(size) >= 0.8:     # v03 budget: no bevel on small parts
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel, segments=1, affect='EDGES',
                        profile=0.5)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def cyl(m, loc, r1, depth, segs=12, r2=None, rot=(0, 0, 0)):
    if segs >= 8:
        segs = max(6, segs // 2)     # v03 budget: half the segments of every column / drum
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
    segs = segs if segs <= 6 else max(8, segs // 2)     # v03 budget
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


def ribbon(m, pts, width, up=(0, 0, 1), thick=0.15, back=False):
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
            if back and k == 0:
                continue                 # face on the -up side lies against the wall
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




# ================================================================================================ GENERIC SHAPES
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def _prism(m, poly, P, d0, d1):
    """Concave-safe extrusion of a 2D polygon: caps via tessellate_polygon, side quads per edge."""
    clean = []
    for p in poly:
        if not clean or (abs(p[0] - clean[-1][0]) > 1e-4 or abs(p[1] - clean[-1][1]) > 1e-4):
            clean.append(p)
    if abs(clean[0][0] - clean[-1][0]) < 1e-4 and abs(clean[0][1] - clean[-1][1]) < 1e-4:
        clean.pop()
    n = len(clean)
    tris = tessellate_polygon([[Vector((u, v, 0)) for u, v in clean]])
    area = sum((clean[i][0] * clean[(i + 1) % n][1] - clean[(i + 1) % n][0] * clean[i][1]) for i in range(n)) / 2
    flip = (area < 0) != (d1 < d0)
    verts = [P(u, v, d0) for u, v in clean] + [P(u, v, d1) for u, v in clean]
    faces = []
    for t in tris:
        a, b, c = t
        faces.append([a, c, b] if not flip else [a, b, c])
        faces.append([a + n, b + n, c + n] if not flip else [a + n, c + n, b + n])
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, j + n, i + n] if not flip else [i, i + n, j + n, j])
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass
    put_bm(m, bm)


def slab(m, poly, plane, d0, d1):
    """2D polygon (u, v) extruded: plane 'xz' -> (x=u, z=v) along y d0..d1; 'yz' -> (y=u, z=v) along x."""
    if plane == 'xz':
        _prism(m, poly, lambda u, v, d: (u, d, v), d0, d1)
    else:
        _prism(m, poly, lambda u, v, d: (d, u, v), d0, d1)


def floor_xy(m, poly, z0, z1):
    _prism(m, poly, lambda u, v, d: (u, v, d), z0, z1)


def arch_pts(cx, zs, hw, c=0.55, n=6):
    n = max(2, (n + 1) // 2)         # v03 budget: half the arch segments
    """Pointed arch outline from the left springing (cx - hw, zs) over the apex to the right springing."""
    R = hw * (1 + c)
    ccx = cx + c * hw
    a_apex = math.acos(-c / (1 + c))
    left = [(ccx + R * math.cos(math.pi + (a_apex - math.pi) * i / n), zs + R * math.sin(math.pi + (a_apex - math.pi) * i / n))
            for i in range(n + 1)]
    right = [(2 * cx - x, z) for x, z in left[:-1]][::-1]
    return left + right


def arch_apex(zs, hw, c=0.55):
    R = hw * (1 + c)
    return zs + math.sqrt(R * R - (c * hw) ** 2)


def lancet_poly(cx, z0, hw, zs, c=0.55, n=6):
    return [(cx - hw, z0)] + arch_pts(cx, zs, hw, c, n) + [(cx + hw, z0)]


def wall_M(px, py, nx, ny, z=0.0):
    """Local frame on a wall face: local x along the wall, local z up, local -Y = outward normal (nx, ny)."""
    return xform((px, py, z), (0, 0, math.atan2(nx, -ny)))


def lancet(cx, z0, hw, zs, glass2=True, frame_w=0.5, frame_t=0.45, mull=True, sill=True, n=6, c=0.55, inner=False,
           glass='szklo_zloto', head='szklo_blekit', stone='mur_jasny'):
    """Window in the current local frame: wall face is local y = 0, outward = -y."""
    za = arch_apex(zs, hw, c)
    # glass: lower part warm, pointed head cool (abstract dawn: warm earth light, cool sky)
    if glass2:
        slab(glass, [(cx - hw, z0), (cx - hw, zs), (cx + hw, zs), (cx + hw, z0)], 'xz', -0.14, 0.05)
        slab(head, arch_pts(cx, zs, hw, c, n), 'xz', -0.14, 0.05)
    else:
        slab(glass, lancet_poly(cx, z0, hw, zs, c, n), 'xz', -0.14, 0.05)
    if mull:
        # tracery (v04, R26 v3): two mullions, a pointed arch from each to the jamb, and on them a hexagonal eye whose
        # shoulders and tip rest on the window's own arch; the warm glass follows the arches. No transoms
        um, r = hw * 0.4, hw * 0.62
        P = lambda u, v: (cx + u, zs + v)
        hc = hw * 0.795                                      # the eye's middle over the springing (c = 0.55)
        ze = hc - r + um * math.tan(math.pi / 6)             # where a mullion meets the eye's lower edge
        eye = [(r * math.sin(math.pi * k / 3), hc - r * math.cos(math.pi * k / 3)) for k in range(6)]
        half = [(um, ze * 0.35), (um + 0.11 * hw, hw * 0.38), (hw * 0.7, hw * 0.62), (hw - 0.11 * hw, hw * 0.38), (hw, 0.0)]
        warm = [P(hw, 0)] + [P(u, v) for u, v in half[::-1][1:]] + [P(um, ze), P(0, hc - r), P(-um, ze)] + \
               [P(-u, v) for u, v in half]
        t = [f for f in tessellate_polygon([[Vector((u, v, 0)) for u, v in warm]])]
        up = lambda f: (Vector(warm[f[1]]) - Vector(warm[f[0]])).cross(Vector(warm[f[2]]) - Vector(warm[f[0]])) > 0
        if not inner:
            put(glass, [(u, -0.15, v) for u, v in warm], [list(f) if up(f) else list(f)[::-1] for f in t])

        def bar(a, b, w, y0=-0.36, y1=-0.12):                # a stone bar on the glass: front and two sides
            a, b = Vector(a), Vector(b)
            s = (b - a).normalized().orthogonal() * w / 2
            if (b - a).cross(s) < 0:
                s = -s
            q = [a - s, a + s, b + s, b - s]
            put('maswerk', [(p.x, y, p.y) for y in (y0, y1) for p in q], [[0, 3, 2, 1], [1, 2, 6, 5], [3, 0, 4, 7]])
        for k in (-1, 1):
            bar((cx + k * um, z0), (cx + k * um, zs) if inner else P(k * um, ze + 0.05), 0.22)
            if inner:                                        # indoors: the two mullions alone (the budget)
                continue
            for a, b in zip(half, half[1:]):
                bar(P(k * a[0], a[1]), P(k * b[0], b[1]), 0.17, y0=-0.33)
        if not inner:
            ro, ri = [[(cx + u * f, zs + hc + (v - hc) * f) for u, v in eye] for f in (1.04, 0.74)]
            put('maswerk', [(u, y, v) for y, g in ((-0.4, ro), (-0.4, ri), (-0.12, ro), (-0.12, ri)) for u, v in g],
                [f for i in range(6) for j in [(i + 1) % 6] for f in
                 ([i, j, 6 + j, 6 + i], [12 + i, 12 + j, j, i], [6 + i, 6 + j, 18 + j, 18 + i])])
    if inner:
        return
    pts = [(cx - hw - frame_w * 0.4, z0)] + arch_pts(cx, zs, hw + frame_w * 0.4, c, n) + [(cx + hw + frame_w * 0.4, z0)]
    ribbon(stone, [(x, -frame_t / 2, z) for x, z in pts], frame_w, up=(0, -1, 0), thick=frame_t, back=True)
    if sill:
        box(stone, (cx, -0.35, z0 - 0.2), (2 * hw + 1.0, 0.8, 0.4), bevel=0.06)
        if STREAKS:
            for k in range(1):
                u = cx + rng.uniform(-hw * 0.8, hw * 0.8)
                L = rng.uniform(1.6, 3.4)
                rng.uniform(0.3, 0.6)     # v04: no drip here; the draws stay so the stones keep their places


STREAKS = (VARIANT == 'A')


def masonry(u0, u1, z0, z1, n, excl=(), mats=('mur_jasny', 'mur_ciemny', 'mur_ochra', 'mur_jasny'), bands=0.0):
    """Proud stone blocks (2 tones) scattered on a wall face in the current local frame (face y = 0, out -y),
    snapped to 1.2-stud courses; optional dark course lines every `bands` studs."""
    def free(u, z, w):
        for (a0, a1, b0, b1) in excl:
            if a0 - w / 2 < u < a1 + w / 2 and b0 - 0.7 < z < b1 + 0.7:
                return False
        return True
    n = int(n * 0.28 + 0.5)          # v03 budget
    placed = 0
    tries = 0
    while placed < n and tries < n * 6:
        tries += 1
        w = rng.uniform(1.4, 2.8)
        u = rng.uniform(u0 + w / 2, u1 - w / 2)
        z = z0 + 0.6 + 1.2 * rng.randrange(max(1, int((z1 - z0) / 1.2)))
        if z > z1 - 0.5 or not free(u, z, w):
            continue
        placed += 1
        box(rng.choice(mats), (u, -0.05, z), (w, 0.12, 1.08))
    if bands:
        bands *= 3                       # v03 budget
        z = z0 + bands
        while z < z1 - 0.3:
            segs = [(u0, u1)]
            for (a0, a1, b0, b1) in excl:
                if b0 - 0.2 < z < b1 + 0.2:
                    out = []
                    for (s0, s1) in segs:
                        if a1 <= s0 or a0 >= s1:
                            out.append((s0, s1))
                        else:
                            if a0 > s0:
                                out.append((s0, a0))
                            if a1 < s1:
                                out.append((a1, s1))
                    segs = out
            for (s0, s1) in segs:
                if s1 - s0 > 0.4:
                    box('mur_ciemny', ((s0 + s1) / 2, -0.03, z), (s1 - s0, 0.08, 0.14))
            z += bands


def sun(m_disc, m_ray, loc, rot, r=1.6, rays=12, ray_len=1.2, t=0.3, core=None, segs=16, ray_w=None):
    """Sun emblem in a local frame (disc axis = local z), rays alternate long/short."""
    with frame(xform(loc, rot)):
        cyl(m_disc, (0, 0, 0), r, t, segs=segs)
        if core:
            cyl(core, (0, 0, t * 0.6), r * 0.55, t * 0.4, segs=segs)
        for k in range(rays):
            a = 2 * math.pi * k / rays
            L = ray_len * (1.0 if k % 2 == 0 else 0.6)
            w = (ray_w or r * 0.38) * (1.0 if k % 2 == 0 else 0.75)
            c, s = math.cos(a), math.sin(a)
            p0 = (c * (r - 0.1), s * (r - 0.1))
            tip = (c * (r + L), s * (r + L))
            pl = (p0[0] - s * w / 2, p0[1] + c * w / 2)
            pr = (p0[0] + s * w / 2, p0[1] - c * w / 2)
            bm = bmesh.new()
            vs = [bm.verts.new((x, y, z)) for (x, y) in (pl, tip, pr) for z in (-t * 0.35, t * 0.35)]
            for f in ((0, 2, 4), (1, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4)):     # base face sits inside the disc
                bm.faces.new([vs[i] for i in f])
            put_bm(m_ray, bm, recalc=False)


def pyramid(m, loc, r, h, segs=4, rot=0.0):
    cyl(m, (loc[0], loc[1], loc[2] + h / 2), r, h, segs=segs, r2=0.02, rot=(0, 0, rot + math.pi / segs))


def pinnacle(x, y, z, w=1.2, h_shaft=2.4, h_spire=4.0, stone='mur_jasny', gold=True):
    box(stone, (x, y, z + h_shaft / 2), (w, w, h_shaft))
    box('mur_ciemny', (x, y, z + h_shaft + 0.15), (w + 0.3, w + 0.3, 0.3))
    pyramid(stone, (x, y, z + h_shaft + 0.3), w * 0.62, h_spire, segs=4)
    # crockets: little knobs up the spire edges (one tier, v03 budget)
    for k in ():
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            rr = w * 0.62 * (1 - k) * 0.7
            box(stone, (x + sx * rr, y + sy * rr, z + h_shaft + 0.3 + h_spire * k), (0.28, 0.28, 0.28),
                rot=(0, 0, math.pi / 4))
    if gold:
        box('zloto', (x, y, z + h_shaft + 0.3 + h_spire + 0.3), (0.3, 0.3, 0.6), rot=(0, 0, math.pi / 4))


def flame(x, y, z, s=1.0):
    cyl('zar', (x, y, z + 0.35 * s), 0.32 * s, 0.7 * s, segs=6, r2=0.08 * s)
    cyl('plomien', (x, y, z + 0.55 * s), 0.2 * s, 0.75 * s, segs=6, r2=0.03 * s)
    cyl('rdzen', (x, y, z + 0.35 * s), 0.09 * s, 0.35 * s, segs=5, r2=0.03 * s)


def candle(x, y, z, h=0.9, r=0.13):
    cyl('wosk', (x, y, z + h / 2), r, h, segs=4)
    cyl('plomien', (x, y, z + h + 0.17), 0.08, 0.34, segs=4, r2=0.01)


LIGHTS_IN, LIGHTS_OUT = [], []     # game light spec: (pos, rgb, range, brightness, note)
BEAMS = []                          # render + export: light shafts (window centre, direction, width, length)

# ================================================================================================ SITE (shared)
FLOOR = 10.0
COURT = 9.0
YW = -24.0          # retaining wall / courtyard front edge
STW = 8.0           # stair half width
TREAD, RISE = 1.3, 0.5
NSTEP = 9
FL1_Y0 = YW - (2 * NSTEP * TREAD + 4.0)   # stair foot
LAND_Y0 = FL1_Y0 + NSTEP * TREAD
LAND_Y1 = LAND_Y0 + 4.0
LAND_Z = NSTEP * RISE
PX0, PX1, PY0, PY1 = -36.0, 36.0, -62.0, 54.0     # plot extents
FOOT = (0.0, 0.0)   # building footprint mask (set per variant): list of (x0, x1, y0, y1)
BUILD_RECTS = []


def in_build(x, y, m=1.5):
    for x0, x1, y0, y1 in BUILD_RECTS:
        if x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m:
            return True
    return False


def ground_z(x, y):
    if y >= YW:
        z = COURT - 0.12
        z += smooth((y - 34) / 18) * 3.2
        z += smooth((abs(x) - 24) / 10) * (1.2 + 1.0 * fbm(Vector((x * 0.06, y * 0.06, 1.7))))
        z -= smooth((abs(x) - 31) / 6) * 4.0
        if in_build(x, y, 3.0):
            z = min(z, COURT - 0.12)
        return z
    d = YW - y
    z = max(0.0, 3.4 - d * 0.17)
    side = smooth((abs(x) - (STW + 4)) / 9)
    z += side * 3.0 * smooth(1 - d / 16) + side * 1.0 * fbm(Vector((x * 0.08, y * 0.08, 4.2)))
    z *= smooth((abs(x) - STW - 1.0) / 4.0)
    return max(0.0, z)


def course_wall(p0, p1, nrm, top, ch=1.25, blk=3.6, thick=1.0, bottom=-1.0):
    """Coursed masonry along p0->p1, extending to the outward normal side, from ground up to `top`."""
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    t = (p1 - p0).normalized()
    nv = Vector(nrm)
    ang = math.atan2(t.y, t.x)
    c = 0
    while True:
        z0 = top - (c + 1) * ch
        if z0 < bottom - ch:
            break
        off = blk / 2 if c % 2 else 0.0
        u = -off
        anyb = False
        while u < L:
            ua, ub = max(0.0, u), min(L, u + blk)
            if ub - ua > 0.4:
                gmin = min(ground_z(*(p0 + t * (ua + (ub - ua) * f) + nv * 1.2)) for f in (0.0, 0.5, 1.0))
                if gmin < z0 + ch + 0.2:
                    anyb = True
                    mid = p0 + t * ((ua + ub) / 2) + nv * (thick / 2)
                    shade = rng.choices(('kamien', 'kamien_jasny', 'kamien_ciemny'), (5, 2, 2 if c > 1 else 0.4))[0]
                    box(shade, (mid.x, mid.y, z0 + ch / 2), (ub - ua - 0.14, thick, ch - 0.12), rot=(0, 0, ang))
            u += blk
        # dark mortar backing (thin, behind the blocks) so joints read dark
        if anyb:
            mid = p0 + t * (L / 2) + nv * 0.12
            box('fuga', (mid.x, mid.y, z0 + ch / 2), (L, 0.2, ch), rot=(0, 0, ang))
        if not anyb:
            break
        c += 1
    # coping
    mid = p0 + t * (L / 2) + nv * (thick / 2)
    box('kamien_jasny', (mid.x, mid.y, top + 0.25), (L + 0.4, thick + 0.5, 0.5), rot=(0, 0, ang), bevel=0.08)


def lantern(x, y, z, post=True):
    if post:
        box('kamien_ciemny', (x, y, z + 0.4), (1.0, 1.0, 0.8))
    zz = z + (0.8 if post else 0)
    box('zelazo', (x, y, zz + 0.1), (0.9, 0.9, 0.2))
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        box('zelazo', (x + sx * 0.38, y + sy * 0.38, zz + 0.9), (0.12, 0.12, 1.6))
    box('szklo_zloto', (x, y, zz + 0.9), (0.62, 0.62, 1.3))
    pyramid('zelazo', (x, y, zz + 1.7), 0.72, 0.7)
    cyl('zelazo', (x, y, zz + 2.55), 0.12, 0.3, segs=6)


def brazier(x, y, z):
    cyl('kamien_ciemny', (x, y, z + 0.6), 0.9, 1.2, segs=8, r2=0.7)
    cyl('zelazo', (x, y, z + 1.55), 0.75, 0.7, segs=8, r2=1.15)
    cyl('zar', (x, y, z + 1.95), 0.95, 0.18, segs=8)
    for k in range(3):
        a = k * 2.1
        flame(x + 0.35 * math.cos(a), y + 0.35 * math.sin(a), z + 1.95, 1.3)
    flame(x, y, z + 1.95, 1.8)


def guardian(x, y, rot, s=1.0, side=1):
    """Stone guardian: hooded, robed figure with a sun staff in one hand, the other on the chest."""
    with frame(xform((x, y, COURT), (0, 0, rot), (s, s, s))):
        # plinth (stepped)
        box('kamien_ciemny', (0, 0, 0.5), (5.2, 5.2, 1.0), bevel=0.1)
        box('kamien', (0, 0, 1.6), (4.4, 4.4, 1.2), bevel=0.1)
        box('kamien_jasny', (0, 0, 2.4), (4.8, 4.8, 0.4), bevel=0.06)
        # sun plaque on plinth front
        sun('zloto', 'zloto', (0, -2.22, 1.6), (math.pi / 2, 0, 0), r=0.45, rays=8, ray_len=0.35, t=0.12, segs=10)
        z0 = 2.6
        # robe (wide hem, folds as a 10-gon), cloak behind
        cyl('mur', (0, 0, z0 + 3.4), 1.75, 6.8, segs=10, r2=1.05)
        cyl('mur_ciemny', (0, 0.35, z0 + 3.6), 1.9, 7.0, segs=10, r2=1.15)
        for k in range(5):
            a = -math.pi / 2 + (k - 2) * 0.42
            box('mur_jasny', (1.55 * math.cos(a), 1.55 * math.sin(a), z0 + 1.5), (0.35, 0.3, 3.0),
                rot=(0.12 * math.sin(a), -0.12 * math.cos(a), a + math.pi / 2))
        # chest, shoulders, pauldrons
        box('mur', (0, 0, z0 + 7.4), (2.6, 1.5, 1.6), bevel=0.15)
        # hood + carved face (R38: the dark box read as a black hole with a lump in it): a mantle on the shoulders, a
        # peaked hood whose rim stands in front of the face
        cyl('mur_ciemny', (0, 0.05, z0 + 7.85), 1.95, 1.5, segs=20, r2=0.8)
        rock('mur_ciemny', (0, 0.4, z0 + 9.0), (0.95, 0.75, 1.15), sub=2, amp=0.03, rot=(0, 0, 0))
        cyl('mur_ciemny', (0, 0.55, z0 + 10.0), 0.72, 1.3, segs=12, r2=0.06, rot=(-0.35, 0, 0))
        rock('mur_jasny', (0, -0.28, z0 + 8.8), (0.6, 0.6, 0.8), sub=2, amp=0.0, rot=(0, 0, 0), seed=3)
        for sx in (-1, 1):
            for (xa, za, xb, zb) in ((0.72, 8.0, 0.86, 8.95), (0.86, 8.9, 0.6, 9.65), (0.64, 9.55, 0.0, 10.35)):
                L = math.hypot(xb - xa, zb - za)
                box('mur', (sx * (xa + xb) / 2, -0.45, z0 + (za + zb) / 2), (0.26, 1.1, L + 0.12),
                    rot=(0, sx * math.atan2(xb - xa, zb - za), 0))
            box('mur_ciemny', (sx * 0.24, -0.82, z0 + 8.92), (0.24, 0.1, 0.09))            # closed eyes
            box('mur_jasny', (sx * 0.25, -0.84, z0 + 9.07), (0.34, 0.14, 0.09), rot=(0, sx * 0.2, 0))      # brows
        box('mur_jasny', (0, -0.87, z0 + 8.78), (0.15, 0.16, 0.42), rot=(-0.15, 0, 0))     # nose
        rock('mur_jasny', (0, -0.62, z0 + 8.2), (0.3, 0.26, 0.2), sub=1, amp=0.0, rot=(0, 0, 0), seed=3)   # chin
        box('mur_ciemny', (0, -0.82, z0 + 8.42), (0.3, 0.1, 0.07))                         # mouth
        # both arms in wide sleeves out of the mantle: one fist closed round the shaft, one hand on the chest
        fist, palm = Vector((side * 2.0, -1.0, z0 + 6.6)), Vector((-side * 0.35, -1.3, z0 + 6.75))
        for sh, elbow, hand in ((side, Vector((side * 1.95, 0.0, z0 + 5.9)), fist),
                                (-side, Vector((-side * 1.75, -0.35, z0 + 5.75)), palm)):
            for a, b, r0, r1 in ((Vector((sh * 1.25, 0.0, z0 + 7.7)), elbow, 0.55, 0.66), (elbow, hand, 0.5, 0.62)):
                q = (b - a).to_track_quat('Z', 'Y').to_euler()
                cyl('mur', (a + b) / 2, r0, (b - a).length + 0.2, segs=14, r2=r1, rot=tuple(q))
        for k in range(4):
            z = z0 + 6.32 + k * 0.19
            box('mur_jasny', (fist.x, fist.y - 0.24, z), (0.66, 0.24, 0.16))                      # fingers on the shaft
            box('mur_jasny', (palm.x + side * 0.42, palm.y - 0.05 + 0.02 * k, z + 0.12), (0.62, 0.2, 0.16))
        for sx in (-1, 1):
            box('mur_jasny', (fist.x + sx * 0.3, fist.y + 0.05, z0 + 6.6), (0.16, 0.5, 0.74))
        # staff (v03, replaces the sword: no cross silhouette): stone shaft held in both hands, gold bands,
        # a gold sun disc with rays on top, above the head and in front of the halo
        SX, SY = side * 2.0, -1.0              # staff stands at the right side, clear of the head and the halo
        cyl('kamien_ciemny', (SX, SY, z0 + 0.3), 0.45, 0.6, segs=6, r2=0.3)
        cyl('kamien_jasny', (SX, SY, z0 + 6.0), 0.26, 11.4, segs=6)
        for zb in (z0 + 6.0, z0 + 10.6):
            cyl('zloto', (SX, SY, zb), 0.36, 0.3, segs=6)
        cyl('zloto', (SX, SY, z0 + 11.9), 0.2, 0.6, segs=6, r2=0.4)
        sun('zloto', 'zloto', (SX, SY, z0 + 13.0), (math.pi / 2, 0, 0), r=0.75, rays=12, ray_len=0.7, t=0.22,
            core='zloto_swiatlo', segs=12)
        # moss on the plinth
        for k in range(1):
            a = rng.uniform(0, 6.28)
            rock('mech', (2.0 * math.cos(a), 2.0 * math.sin(a), 2.65), (0.9, 0.6, 0.12), sub=1, amp=0.2)


def build_site():
    section('teren')
    # ground: back (courtyard level) and front (escarpment foot) as separate grids joined at the wall line
    def grid(x0, x1, y0, y1, nx, ny, mat_fn, front=False):
        pts = {}
        for i in range(nx + 1):
            for j in range(ny + 1):
                x = x0 + (x1 - x0) * i / nx
                y = y0 + (y1 - y0) * j / ny
                pts[i, j] = (x, y, ground_z(x, y - 0.001 if front and j == ny else y))
        for i in range(nx):
            for j in range(ny):
                cx = x0 + (x1 - x0) * (i + 0.5) / nx
                cy = y0 + (y1 - y0) * (j + 0.5) / ny
                if mat_fn(cx, cy) is None:
                    continue
                q = [pts[i, j], pts[i + 1, j], pts[i + 1, j + 1], pts[i, j + 1]]
                put(mat_fn(cx, cy), q, [[0, 1, 2], [0, 2, 3]])

    def back_mat(x, y):
        if abs(x) < 30.5 and y < PAVE_Y1:
            return None
        return 'teren_trawa' if noise.noise(Vector((x * 0.07, y * 0.07, 9.0))) > -0.2 else 'teren_trawa_ciemna'

    def front_mat(x, y):
        if abs(x) < STW + 3.5 and y < FL1_Y0 + 1.5:
            return 'teren_bruk'
        return 'teren_trawa' if noise.noise(Vector((x * 0.07, y * 0.07, 3.0))) > -0.25 else 'teren_trawa_ciemna'

    grid(PX0, PX1, YW, PY1, 24, 26, back_mat)
    grid(PX0, PX1, PY0, YW, 24, 13, front_mat, front=True)
    # skirt closing the step between the two terrain grids beyond the retaining wall corners (render-only terrain)
    for sx in (-1, 1):
        for i in range(4):
            xa, xb = sx * (30.0 + 1.5 * i), sx * (30.0 + 1.5 * (i + 1))
            za, zb = ground_z(xa, YW), ground_z(xb, YW)
            fa, fb = ground_z(xa, YW - 0.001), ground_z(xb, YW - 0.001)
            put('teren_trawa_ciemna', [(xa, YW, min(za, fa) - 0.3), (xb, YW, min(zb, fb) - 0.3), (xb, YW, max(zb, fb)),
                                       (xa, YW, max(za, fa))], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])
    # courtyard pavement (flagstones in 3 tones) + sun-ray inlay radiating from the portal
    section('dziedziniec')
    box('posadzka', (0, (YW + PAVE_Y1) / 2, COURT - 0.3), (61.0, PAVE_Y1 - YW, 0.6))
    for i in range(-7, 8):
        for j in range(int((PAVE_Y1 - YW) / 4)):
            if rng.random() < 0.28:
                x = i * 4.0 + rng.uniform(-0.3, 0.3)
                y = YW + 2 + j * 4.0
                if in_build(x, y, 0.2):
                    continue
                # R38: no odd slabs: the dark ones read as holes, the pale ones made a cross with the inlay's rays
                rng.choice((0, 1, 0)), rng.uniform(2.6, 3.6), rng.uniform(2.6, 3.6)     # (keeps the draws below)
    # stone apron around the whole building at courtyard level (closes the seam between walls and terrain)
    for x0, x1, y0, y1 in BUILD_RECTS:
        box('posadzka_ciemna', ((x0 + x1) / 2, (y0 + y1) / 2, COURT - 0.75), (x1 - x0 + 5.0, y1 - y0 + 5.0, 1.5))
    for k in range(9):
        a = math.radians(-90 + (k - 4) * 16)
        L = 14 if k % 2 == 0 else 9
        cx, cy = 0.0, PORTAL_Y
        box('posadzka_jasna', (cx + math.cos(a) * L / 2, cy + math.sin(a) * L / 2, COURT + 0.05), (L, 0.8, 0.12),
            rot=(0, 0, a))
    # retaining wall along the escarpment, both sides of the stair
    section('mury_oporowe')
    for sx in (-1, 1):
        course_wall((sx * (STW + 1.0), YW), (sx * 31.0, YW), (0, -1), COURT + 0.6)
        course_wall((sx * 31.0, YW), (sx * 31.0, PAVE_Y1 + 2), (sx, 0), COURT + 0.6, bottom=COURT - 4)
        # buttresses on the retaining wall
        for xb in (14.5, 22.0, 29.5):
            gz = ground_z(sx * xb, YW - 2.0)
            h = COURT + 0.3 - gz + 0.5
            slab('kamien_ciemny', [(YW - 0.05, gz - 0.5), (YW - 2.2, gz - 0.5), (YW - 0.05, gz - 0.5 + h)], 'yz',
                 sx * xb - 0.8, sx * xb + 0.8)
    # rocky outcrops on the escarpment
    for sx in (-1, 1):
        for k in range(5):
            x = sx * rng.uniform(STW + 4.5, 33)
            y = rng.uniform(YW - 12, YW - 1.5)
            gz = ground_z(x, y)
            sc = rng.uniform(1.4, 2.8)
            rock(rng.choice(('teren_skala', 'teren_skala_ciemna')), (x, y, gz + sc * 0.3), (sc * 1.3, sc, sc * 0.8), sub=1, amp=0.3)
        for k in range(4):
            rock('mech', (sx * rng.uniform(12, 30), YW - rng.uniform(0.4, 1.0), COURT + 0.9),
                 (rng.uniform(0.8, 1.5), 0.3, 0.15), sub=1, amp=0.2)
    # stairs: two flights with a landing, side walls following the slope, newel posts
    section('schody')
    for k in range(2 * NSTEP):
        flight = k // NSTEP
        i = k % NSTEP
        y0 = FL1_Y0 + i * TREAD + flight * (NSTEP * TREAD + 4.0)
        top = (k + 1) * RISE
        box(rng.choice(('kamien', 'kamien', 'kamien_jasny')), (0, y0 + TREAD / 2, top - 0.45), (2 * STW, TREAD + 0.08, 0.9))
        box('kamien_jasny', (0, y0 + 0.12, top - 0.07), (2 * STW, 0.3, 0.16))
    box('kamien', (0, (LAND_Y0 + LAND_Y1) / 2, LAND_Z - 0.45 + RISE * 0), (2 * STW, 4.0, 0.9))
    # paved apron at the stair foot, wider than the stair and its walls (no seam to the street)
    box('bruk', (0, FL1_Y0 - 2.2, -0.35), (2 * STW + 7.0, 5.2, 0.8))
    box('kamien_ciemny', (0, FL1_Y0 - 0.2, -0.05), (2 * STW + 3.4, 1.0, 0.3))
    sun('posadzka_jasna', 'posadzka_jasna', (0, (LAND_Y0 + LAND_Y1) / 2, LAND_Z + 0.02), (0, 0, 0), r=1.0, rays=12,
        ray_len=0.9, t=0.06, segs=12)
    # fill under the flights (one sloped wedge per flight, hidden by the side walls)
    for (ya, yb, za, zb) in ((FL1_Y0, LAND_Y0, 0, LAND_Z), (LAND_Y1, YW, LAND_Z, COURT)):
        slab('kamien_ciemny', [(ya, -0.5), (yb, -0.5), (yb, zb - 0.9), (ya, za - 0.4 if za > 0 else -0.4)], 'yz', -STW, STW)
    for sx in (-1, 1):
        x0, x1 = sx * STW, sx * (STW + 1.4)
        prof = [(FL1_Y0 - 0.6, 1.4), (FL1_Y0 + 0.3, 1.4), (LAND_Y0, LAND_Z + 1.4), (LAND_Y1, LAND_Z + 1.4),
                (YW, COURT + 1.4)]
        poly = [(FL1_Y0 - 0.6, -0.8)] + prof + [(YW + 0.0, -0.8)]
        slab('kamien', poly, 'yz', min(x0, x1), max(x0, x1))
        for a, b in zip(prof[:-1], prof[1:]):
            d = Vector((0, b[0] - a[0], b[1] - a[1]))
            box('kamien_jasny', (sx * (STW + 0.7), (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.2), (1.8, d.length + 0.3, 0.4),
                rot=(math.atan2(d.z, d.y), 0, 0))
        # newels: foot (lantern), landing (lantern), top (brazier on a tall pier)
        for (yy, zz, kind) in ((FL1_Y0 - 0.3, 1.4, 'l'), (LAND_Y1 - 0.3, LAND_Z + 1.4, 'l'), (YW - 0.6, COURT + 1.4, 'b')):
            xx = sx * (STW + 0.7)
            gz = 0.0 if kind == 'l' and yy < LAND_Y0 else zz - 1.4
            box('kamien_ciemny', (xx, yy, (gz + zz + 0.6) / 2 - 0.2), (2.2, 2.2, zz + 0.6 - gz + 0.4), bevel=0.08)
            box('kamien_jasny', (xx, yy, zz + 0.55), (2.6, 2.6, 0.4), bevel=0.06)
            if kind == 'l':
                lantern(xx, yy, zz + 0.75)
            else:
                brazier(xx, yy, zz + 0.75)
    LIGHTS_OUT.append(((0.0, LAND_Y1 - 0.3, LAND_Z + 4.5), (255, 186, 110), 22, 1.8, 'stair (landing lanterns + braziers)'))
    # stone guardians at the top of the stair
    section('straznicy')
    for sx in (-1, 1):
        guardian(sx * 14.0, YW + 4.5, 0.0, 1.05, side=-sx)     # staffs on the stair side
    # lanterns along the courtyard
    section('dziedziniec')
    for sx in (-1, 1):
        lantern(sx * 24.0, YW + 3.0, COURT)
        lantern(sx * 7.5, PAVE_Y1 - 3.0, COURT)


# ================================================================================================ INTERIOR (shared)
def pews(x_in, x_out, y_from, rows, step=2.3):
    section('in_lawy')
    for r in range(rows):
        y = y_from + r * step
        for sx in (-1, 1):
            xa, xb = sorted((sx * x_in, sx * x_out))
            L = xb - xa
            xc = (xa + xb) / 2
            box('drewno', (xc, y, FLOOR + 1.05), (L, 1.0, 0.16))
            box('deski', (xc, y + 0.55, FLOOR + 1.75), (L, 0.16, 1.5))
            xe = xb - 0.1 if sx < 0 else xa + 0.1      # aisle-side end only (the wall side is hidden)
            box('drewno', (xe, y + 0.06, FLOOR + 1.35), (0.2, 1.24, 2.7))


def candelabrum(x, y, z, h=5.0, arms=5, r=0.9):
    section('in_swiece')
    cyl('zelazo', (x, y, z + 0.25), 0.7, 0.5, segs=6)
    cyl('zelazo', (x, y, z + h / 2), 0.12, h, segs=6)
    box('zelazo', (x, y, z + h - 0.2), (2 * r + 0.3, 0.14, 0.14))
    for k in range(arms):
        xo = -r + 2 * r * k / (arms - 1)
        zz = z + h - 0.1 + (0.0 if k in (0, arms - 1) else 0.25 * (1 - abs(k - (arms - 1) / 2) / ((arms - 1) / 2)))
        cyl('zloto', (x + xo, y, zz + 0.05), 0.2, 0.15, segs=6)
        candle(x + xo, y, zz + 0.12, 0.6, 0.1)


def chandelier(x, y, z, r=2.2, n=6, top=None):
    section('in_swiece')
    ring('zelazo', (x, y, z), r - 0.18, r + 0.18, 0.28, segs=16)
    ring('zloto', (x, y, z + 0.28), r * 0.45 - 0.12, r * 0.45 + 0.12, 0.2, segs=10)
    for k in range(n):
        a = 2 * math.pi * k / n
        candle(x + r * math.cos(a), y + r * math.sin(a), z + 0.28, 0.5, 0.1)
    for k in range(3):
        a = 2 * math.pi * k / 3
        chain((x + r * math.cos(a), y + r * math.sin(a), z + 0.3), (x, y, z + 3.2), link=1.0, w=0.2)
    if top:
        chain((x, y, z + 3.2), (x, y, top), link=1.4, w=0.24)


def altar(cx, cy, disc_y, disc_z, disc_r=5.0, back=True):
    """Altar platform (3 steps), table with gold front, the great sun disc behind it, candles."""
    section('in_oltarz')
    for k, (w, d) in enumerate(((13.0, 9.0), (10.6, 7.2), (8.2, 5.4))):
        box(('posadzka_jasna', 'posadzka', 'posadzka_jasna')[k], (cx, cy + 0.6 * k, FLOOR + 0.25 + 0.5 * k), (w, d, 0.5),
            bevel=0.05)
    zt = FLOOR + 1.5
    box('mur_jasny', (cx, cy + 0.9, zt + 1.6), (5.6, 2.4, 3.2), bevel=0.1)
    box('mur_ciemny', (cx, cy + 0.9, zt + 3.3), (6.2, 2.9, 0.3), bevel=0.06)
    box('zloto', (cx, cy - 0.33, zt + 1.6), (4.6, 0.12, 2.2))
    sun('zloto_swiatlo', 'zloto', (cx, cy - 0.45, zt + 1.6), (math.pi / 2, 0, 0), r=0.55, rays=12, ray_len=0.45, t=0.12,
        segs=12)
    box('tkanina', (cx, cy + 0.9, zt + 3.47), (2.0, 3.0, 0.06))
    for k in range(7):
        candle(cx - 2.4 + 0.8 * k, cy + 1.8, zt + 3.45, 0.5 + 0.35 * (1 - abs(k - 3) / 3), 0.12)
    # disc on a stone stand
    if back:
        box('mur_ciemny', (cx, disc_y + 0.6, (FLOOR + disc_z) / 2), (1.6, 1.0, disc_z - FLOOR))
    with frame(xform((cx, disc_y, disc_z), (math.pi / 2, 0, 0))):
        cyl('zloto', (0, 0, 0), disc_r, 0.5, segs=28)
        ring('mur_ciemny', (0, 0, -0.3), disc_r - 0.05, disc_r + 0.45, 0.7, segs=28)
        ring('zloto_swiatlo', (0, 0, 0.25), disc_r * 0.52, disc_r * 0.6, 0.12, segs=24)
        cyl('zloto_swiatlo', (0, 0, 0.3), disc_r * 0.3, 0.1, segs=20)
        for k in range(24):
            a = 2 * math.pi * k / 24
            L = (2.6 if k % 2 == 0 else 1.5) * disc_r / 5
            w = 0.7 if k % 2 == 0 else 0.45
            c, s = math.cos(a), math.sin(a)
            bm = bmesh.new()
            base = disc_r + 0.35
            pl = (c * base - s * w, s * base + c * w)
            pr = (c * base + s * w, s * base - c * w)
            tip = (c * (base + L), s * (base + L))
            vs = [bm.verts.new((x, y, z)) for (x, y) in (pl, tip, pr) for z in (-0.18, 0.18)]
            for f in ((0, 2, 4), (1, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 1, 0)):
                bm.faces.new([vs[i] for i in f])
            put_bm('zloto', bm)
        # stars between the long rays
        for k in range(12):
            a = 2 * math.pi * (k + 0.5) / 12
            rr = disc_r + 2.2 * disc_r / 5
            box('zloto_swiatlo', (rr * math.cos(a), rr * math.sin(a), 0), (0.32, 0.32, 0.2), rot=(0, 0, a + math.pi / 4))
    for sx in (-1, 1):
        candelabrum(cx + sx * 5.2, cy - 1.2, FLOOR + 1.5, h=4.4)


def beam(p, d, w, L, cool=False):
    BEAMS.append((Vector(p), Vector(d).normalized(), w, L, cool))


def roof_strips(m, x_eave, z_eave, x_ridge, z_ridge, y0, y1, n, side=1):
    """Batten lines on a roof slope (plane from eave to ridge), along y."""
    d = Vector((x_ridge - x_eave, 0, z_ridge - z_eave))
    L = d.length
    ang = math.atan2(d.z, d.x)
    nrm = Vector((-d.z, 0, d.x)).normalized()
    if nrm.z < 0:
        nrm = -nrm
    for k in range(1, n + 1):
        f = k / (n + 1)
        p = Vector((x_eave, 0, z_eave)) + d * f + nrm * 0.12
        box(m, (p.x, (y0 + y1) / 2, p.z), (0.35, y1 - y0, 0.22), rot=(0, -ang, 0))


def tilted_box(m, a, b, w, t):
    """Box from point a to point b in the XZ plane (w across in y, t thickness)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    c = (a + b) / 2
    ang = math.atan2(d.z, d.x)
    box(m, (c.x, c.y, c.z), (d.length, w, t), rot=(0, -ang, 0))


def spire_oct(cx, cy, z0, r0, h, mats=('miedz', 'miedz_ciemna'), segs=8):
    bm = bmesh.new()
    top = bm.verts.new((cx, cy, z0 + h))
    ring_v = [bm.verts.new((cx + r0 * math.cos(2 * math.pi * k / segs + math.pi / segs),
                            cy + r0 * math.sin(2 * math.pi * k / segs + math.pi / segs), z0)) for k in range(segs)]
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    bm.free()
    for k in range(segs):
        a, b = ring_v[k], ring_v[(k + 1) % segs]
        put(mats[k % 2], [verts[1 + k], verts[1 + (k + 1) % segs], verts[0]], [[0, 1, 2]])
    put(mats[0], [verts[1 + k] for k in range(segs)][::-1], [list(range(segs))])


def spire_frustum(cx, cy, z0, r0, r1, h, mats=('miedz', 'miedz_ciemna'), segs=8):
    """Octagonal helm cut flat at the top (the crown-lantern sits on it)."""
    off = math.pi / segs
    lo = [(cx + r0 * math.cos(2 * math.pi * k / segs + off), cy + r0 * math.sin(2 * math.pi * k / segs + off), z0)
          for k in range(segs)]
    hi = [(cx + r1 * math.cos(2 * math.pi * k / segs + off), cy + r1 * math.sin(2 * math.pi * k / segs + off), z0 + h)
          for k in range(segs)]
    for k in range(segs):
        j = (k + 1) % segs
        put(mats[k % 2], [lo[k], lo[j], hi[j], hi[k]], [[0, 1, 2, 3]])
    put(mats[0], hi, [list(range(segs))])
    put(mats[0], lo[::-1], [list(range(segs))])


def crown_lantern(cx, cy, z):
    """Open gold crown-lantern on a helm (v03): collar, 8 posts round a glowing core, a crown of 8 points
    leaning outward, gold needle with a small sun. Fantasy accent, kills the 'real cathedral' read."""
    ring('zloto', (cx, cy, z - 0.1), 0.9, 1.75, 0.5, segs=16)
    cyl('zloto_swiatlo', (cx, cy, z + 1.9), 0.62, 3.2, segs=12)
    for k in range(8):
        a = 2 * math.pi * k / 8
        box('zloto', (cx + 1.35 * math.cos(a), cy + 1.35 * math.sin(a), z + 1.9), (0.28, 0.28, 3.4),
            rot=(0, 0, a))
    ring('zloto', (cx, cy, z + 3.5), 1.1, 1.85, 0.45, segs=16)
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        L = 2.3 if k % 2 == 0 else 1.5
        with frame(xform((cx + 1.55 * math.cos(a), cy + 1.55 * math.sin(a), z + 3.9), (0, 0, a))):
            with frame(xform((0, 0, 0), (0, -0.3, 0))):
                bm = bmesh.new()
                vs = [bm.verts.new((x, y, zz)) for (x, zz) in ((-0.42, 0), (0.0, L), (0.42, 0)) for y in (-0.12, 0.12)]
                for f in ((0, 2, 4), (1, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 1, 0)):
                    bm.faces.new([vs[i] for i in f])
                put_bm('zloto', bm)
    cyl('zloto', (cx, cy, z + 5.2), 0.5, 2.6, segs=6, r2=0.1)
    sun('zloto', 'zloto', (cx, cy, z + 7.0), (math.pi / 2, 0, 0), r=0.55, rays=8, ray_len=0.8, t=0.22,
        core='zloto_swiatlo', segs=12)


# ================================================================================================ VARIANT A
def build_A():
    global PAVE_Y1, PORTAL_Y
    F = FLOOR
    ARC_X, AX_IN, AX_OUT = 6.1, 11.0, 12.2
    Y0, YF = -6.0, -7.6
    Y1 = 30.0
    NAVE_TOP, AISLE_TOP = F + 26.0, F + 11.0
    RIDGE = F + 38.6
    BAYS = [-6.0, 0.0, 6.0, 12.0, 18.0, 24.0, 30.0]
    RA = 12.2
    APSE = [(RA * math.cos(math.radians(36 * k)), Y1 + RA * math.sin(math.radians(36 * k))) for k in range(6)]
    PORTAL_Y = YF - 1.8
    PAVE_Y1 = -2.0
    BUILD_RECTS[:] = [(-19.5, 19.5, -14.5, -6.0), (-15.5, 15.5, -6.0, 30.0), (-13.5, 13.5, 30.0, 43.0)]
    build_site()

    # ---------------------------------------------------------------- podium, entry steps, floor
    section('nawa')
    for sx in (-1, 1):
        box('cokol', (sx * (AX_OUT - 0.4), (Y0 + Y1) / 2, (COURT - 0.6 + F + 1.0) / 2), (1.6, Y1 - Y0, F + 1.6 - COURT))
    box('kamien', (0, YF - 1.9, COURT + 0.25), (12.0, 3.8, 0.5))
    box('kamien_jasny', (0, YF - 1.25, F - 0.25), (10.4, 2.5, 0.5))
    section('in_posadzka')
    apse_in = [(11.0 * math.cos(math.radians(36 * k)), Y1 + 11.0 * math.sin(math.radians(36 * k))) for k in range(6)]
    bm_poly = [(-11.0, YF), (11.0, YF)] + apse_in
    floor_xy('posadzka', bm_poly, F - 1.0, F)
    for j in range(23):
        y = -5.0 + j * 1.45
        box('posadzka_jasna' if j % 2 == 0 else 'posadzka_ciemna', (0, y, F + 0.03), (1.0, 1.0, 0.08), rot=(0, 0, math.pi / 4))
    for sx in (-1, 1):
        box('posadzka_ciemna', (sx * 1.0, 10.0, F + 0.02), (0.22, 32.0, 0.06))
        for j in range(8):
            y = -3.0 + j * 4.2
            box(rng.choice(('posadzka_ciemna', 'posadzka_jasna')), (sx * 8.6, y, F + 0.02), (3.4, 3.6, 0.06))
    sun('posadzka_jasna', 'posadzka_jasna', (0, 26.2, F + 0.03), (0, 0, 0), r=1.6, rays=16, ray_len=1.6, t=0.07,
        core='zloto', segs=16)

    # ---------------------------------------------------------------- arcade + clerestory walls (per bay)
    section('nawa')
    for sx in (-1, 1):
        xa, xb = sx * (ARC_X - 0.5), sx * (ARC_X + 0.5)
        for y0, y1 in zip(BAYS[:-1], BAYS[1:]):
            hw = (y1 - y0) / 2
            poly = [(y0, NAVE_TOP)] + arch_pts((y0 + y1) / 2, F + 8.0, hw, 0.5, 6) + [(y1, NAVE_TOP)]
            slab('mur', poly, 'yz', min(xa, xb), max(xa, xb))
            # arch moulding on both faces
            for face in (xa,):
                pts = arch_pts((y0 + y1) / 2, F + 8.0, hw - 0.5, 0.5, 6)
                ribbon('mur_jasny', [(face + sx * (0.12 if face == xb else -0.12), y, z) for y, z in pts], 0.6,
                       up=(1, 0, 0), thick=0.3)
            yc = (y0 + y1) / 2
            # clerestory windows: outside and inside
            with frame(wall_M(xb, yc, sx, 0)):
                lancet(0, F + 16.0, 1.25, F + 21.0)
                masonry(-hw + 0.3, hw - 0.3, F + 15.0, NAVE_TOP - 1.2, 7, excl=[(-1.9, 1.9, F + 15.3, F + 23.4)])
            with frame(wall_M(xa, yc, -sx, 0)):
                lancet(0, F + 16.0, 1.25, F + 21.0, inner=True)
            if (sx < 0 and y0 in (0.0, 12.0)) or (sx > 0 and y0 in (6.0, 18.0)):
                beam((sx * (ARC_X - 0.8), yc, F + 20.0), (-sx * 1.0, 0.3, -0.3), 2.0, 11)
        # string course + cornice of the clerestory, corbels
        box('mur_jasny', (sx * ARC_X, (Y0 + Y1) / 2, NAVE_TOP - 0.2), (1.6, Y1 - Y0, 0.5))
        box('mur_jasny', (sx * (ARC_X + 0.55), (Y0 + Y1) / 2, F + 15.2), (0.3, Y1 - Y0, 0.35))
        for k in range(12):
            box('mur_ciemny', (sx * (ARC_X + 0.65), Y0 + 1.5 + k * 3.0, NAVE_TOP - 0.75), (0.4, 0.6, 0.6))
    # columns with bases and capitals, half-columns at the ends
    section('in_kolumny')
    for sx in (-1, 1):
        for y in BAYS:
            cyl('mur_ciemny', (sx * ARC_X, y, F + 0.35), 1.2, 0.7, segs=8)
            cyl('mur', (sx * ARC_X, y, F + 3.9), 0.82, 6.6, segs=8)
            cyl('mur_jasny', (sx * ARC_X, y, F + 7.55), 0.85, 0.9, segs=8, r2=1.2)
            box('mur_jasny', (sx * ARC_X, y, F + 8.1), (2.0, 2.0, 0.3))
            # shaft running up the nave wall to the cornice (vault respond)
            if y not in (BAYS[0], BAYS[-1]):
                box('mur_jasny', (sx * (ARC_X - 0.6), y, F + 17.0), (0.4, 0.7, 17.6))

    # ---------------------------------------------------------------- aisle walls, windows, roofs
    section('nawa')
    for sx in (-1, 1):
        xc = sx * (AX_IN + AX_OUT) / 2
        box('mur', (xc, (Y0 + Y1) / 2, (F - 0.6 + AISLE_TOP) / 2), (AX_OUT - AX_IN, Y1 - Y0, AISLE_TOP - F + 0.6))
        box('mur_jasny', (sx * (AX_OUT - 0.1), (Y0 + Y1) / 2, AISLE_TOP), (1.8, Y1 - Y0, 0.5))
        box('sadza', (sx * (AX_OUT + 0.02), (Y0 + Y1) / 2, F + 1.4), (0.1, Y1 - Y0, 0.9))
        box('mur_ciemny', (sx * (AX_IN - 0.08), (Y0 + Y1) / 2, F + 1.2), (0.2, Y1 - Y0, 2.4))
        box('mur_jasny', (sx * (AX_IN - 0.12), (Y0 + Y1) / 2, F + 2.45), (0.3, Y1 - Y0, 0.25))
        for y0, y1 in zip(BAYS[:-1], BAYS[1:]):
            yc = (y0 + y1) / 2
            with frame(wall_M(sx * AX_OUT, yc, sx, 0)):
                lancet(0, F + 2.6, 1.5, F + 6.8)
                masonry(-2.2, 2.2, F + 1.0, AISLE_TOP - 0.6, 5, excl=[(-2.2, 2.2, F + 1.8, F + 9.6)], bands=2.4)
            with frame(wall_M(sx * AX_IN, yc, -sx, 0)):
                lancet(0, F + 2.6, 1.5, F + 6.8, inner=True)
        # lean-to aisle roof (hides inside)
        xr0, xr1 = sx * (ARC_X + 0.5), sx * (AX_OUT + 0.9)
        poly = [(xr0, F + 14.9), (xr1, F + 10.5), (xr1, F + 10.0), (xr0, F + 14.3)]
        if sx < 0:
            poly = poly[::-1]
        slab('dach_lupek', poly, 'xz', Y0, Y1)
        roof_strips('dach_listwa', xr1, F + 10.5, xr0, F + 14.9, Y0, Y1, 3)
        # stone gable piece between aisle roof and apse roof
        gpoly = [(sx * (ARC_X + 0.5), F + 14.3), (sx * 13.0, F + 10.2), (sx * 13.0, F + 19.6), (sx * (ARC_X + 0.5), F + 27.6)]
        if sx < 0:
            gpoly = gpoly[::-1]
        slab('mur', gpoly, 'xz', Y1 - 0.6, Y1 + 0.6)

    # ---------------------------------------------------------------- buttresses + flying arches + pinnacles
    section('przypory')
    for sx in (-1, 1):
        for y in BAYS[1:-1]:
            xi = sx * AX_OUT
            box('mur', (sx * (AX_OUT + 1.3), y, (COURT - 0.5 + F + 9.0) / 2), (2.6, 1.8, F + 9.5 - COURT))
            box('mur_jasny', (sx * (AX_OUT + 1.3), y, F + 9.1), (2.9, 2.1, 0.4))
            box('mur', (sx * (AX_OUT + 0.95), y, F + 14.2), (1.9, 1.5, 10.0))
            slab('mur_jasny', [(sx * AX_OUT, F + 19.2), (sx * (AX_OUT + 1.9), F + 19.2), (sx * AX_OUT, F + 20.6)]
                 if sx > 0 else [(sx * AX_OUT, F + 19.2), (sx * AX_OUT, F + 20.6), (sx * (AX_OUT + 1.9), F + 19.2)],
                 'xz', y - 0.75, y + 0.75)
            pinnacle(sx * (AX_OUT + 1.0), y, F + 19.2, w=1.1, h_shaft=2.2, h_spire=4.4)
            # flying arch: quarter-arch underside from the pier to the clerestory wall
            xw, xp = ARC_X + 0.5, AX_OUT + 0.4
            pts = [(xw, F + 24.6), (xp, F + 19.4), (xp, F + 15.4)]
            for k in range(1, 4):
                t = math.pi / 2 * (1 - k / 4)
                pts.append((xw + (xp - xw) * math.sin(t), F + 15.4 + 5.6 * math.cos(t)))
            pts.append((xw, F + 21.0))
            if sx < 0:
                pts = [(-x, z) for x, z in pts][::-1]
            slab('mur', pts, 'xz', y - 0.55, y + 0.55)
            tilted_box('mur_jasny', (sx * xw, y, F + 24.85), (sx * xp, y, F + 19.65), 1.4, 0.4)
            # moss on the pier setback
            rock('mech', (sx * (AX_OUT + 1.9), y, F + 9.35), (0.6, 0.8, 0.12), sub=1, amp=0.2)

    # ---------------------------------------------------------------- nave roof + ridge crest + fleche
    section('dach')
    slab('dach_lupek', [(-7.7, F + 25.3), (7.7, F + 25.3), (0, RIDGE)], 'xz', YF - 0.4, Y1 + 0.6)
    for sx in (-1, 1):
        roof_strips('dach_listwa', sx * 7.7, F + 25.3, 0.0, RIDGE, YF - 0.4, Y1 + 0.6, 6)
    box('dach_listwa', (0, (YF + Y1) / 2, RIDGE + 0.1), (0.8, Y1 - YF + 1.0, 0.5), rot=(0, 0, 0))
    for k in range(13):
        y = YF + 1.5 + k * 3.0
        pyramid('dach_zloto', (0, y, RIDGE + 0.3), 0.32, 1.0, segs=4)
    # fleche on the ridge near the apse
    fy = 23.5
    box('dach_miedz', (0, fy, RIDGE + 1.6), (2.6, 2.6, 4.0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('dach_miedz_ciemna', (sx * 1.1, fy + sy * 1.1, RIDGE + 2.0), (0.4, 0.4, 4.8))
    box('dach_zloto', (0, fy, RIDGE + 3.8), (3.0, 3.0, 0.3))
    spire_m = ('dach_miedz', 'dach_miedz_ciemna')
    spire_oct(0, fy, RIDGE + 3.9, 1.7, 13.0, spire_m)
    cyl('dach_zloto', (0, fy, RIDGE + 17.3), 0.12, 0.8, segs=6)
    sun('dach_zloto', 'dach_zloto', (0, fy, RIDGE + 18.0), (math.pi / 2, 0, 0), r=0.35, rays=8, ray_len=0.6, t=0.15, segs=8)

    # ---------------------------------------------------------------- apse
    section('apsyda')
    for k in range(5):
        a, b = Vector(APSE[k]), Vector(APSE[k + 1])
        mid = (a + b) / 2
        t = (b - a).normalized()
        n = Vector((t.y, -t.x))
        if n.dot(mid - Vector((0, Y1))) < 0:
            n = -n
        L = (b - a).length
        ang = math.atan2(t.y, t.x)
        c = mid - n * 0.6
        box('mur', (c.x, c.y, (F - 0.6 + F + 20.0) / 2), (L + 0.5, 1.2, F + 20.6 - F), rot=(0, 0, ang))
        box('mur_jasny', (mid.x - n.x * 0.4, mid.y - n.y * 0.4, F + 20.0), (L + 1.0, 2.0, 0.5), rot=(0, 0, ang))
        cc = mid + n * 0.25
        box('cokol', (cc.x, cc.y, (COURT - 0.6 + F + 1.0) / 2), (L + 0.6, 0.6, F + 1.6 - COURT), rot=(0, 0, ang))
        with frame(wall_M(mid.x, mid.y, n.x, n.y)):
            lancet(0, F + 3.0, 1.55, F + 13.0)
            masonry(-L / 2 + 0.4, L / 2 - 0.4, F + 1.0, F + 19.4, 12, excl=[(-2.3, 2.3, F + 2.2, F + 16.4)], bands=2.4)
        ci = mid - n * 1.2
        with frame(wall_M(ci.x, ci.y, -n.x, -n.y)):
            lancet(0, F + 3.0, 1.55, F + 13.0, inner=True)
    for k in range(6):
        p = Vector(APSE[k])
        n = (p - Vector((0, Y1))).normalized()
        ang = math.atan2(n.y, n.x)
        c = p + n * 1.2
        box('mur', (c.x, c.y, (COURT - 0.5 + F + 16.0) / 2), (2.6, 1.6, F + 16.5 - COURT), rot=(0, 0, ang))
        cc = p + n * 1.0
        pinnacle(cc.x, cc.y, F + 16.0, w=1.1, h_shaft=2.0, h_spire=4.2)
        if k in (1, 4):
            rock('mech', (c.x, c.y, COURT + 0.2), (1.2, 1.0, 0.4), sub=1, amp=0.25)
    # half-cone roof
    section('dach')
    apex = Vector((0, Y1, F + 37.0))
    ringp = [Vector((13.0 * math.cos(math.radians(36 * k)), Y1 + 13.0 * math.sin(math.radians(36 * k)), F + 19.8))
             for k in range(6)]
    for k in range(5):
        put('dach_lupek', [ringp[k], ringp[k + 1], apex], [[0, 1, 2]])
    put('dach_lupek', [ringp[0], apex, ringp[5]], [[0, 1, 2]])
    for k in range(6):
        a, b = ringp[k], apex
        d = b - a
        c = (a + b) / 2
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((0.4, 0.4, d.length)), verts=bm.verts)
        R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(c + Vector((0, 0, 0.18))) @ R, verts=bm.verts)
        put_bm('dach_listwa', bm)

    # ---------------------------------------------------------------- west facade, portal, rose
    section('fasada')
    door_hw, door_s = 3.0, F + 7.5
    poly = [(-11.0, F - 0.6), (-door_hw, F - 0.6), (-door_hw, F)] + arch_pts(0, door_s, door_hw, 0.55, 8) + \
           [(door_hw, F), (door_hw, F - 0.6), (11.0, F - 0.6), (11.0, NAVE_TOP), (7.4, NAVE_TOP), (0, RIDGE + 0.6),
            (-7.4, NAVE_TOP), (-11.0, NAVE_TOP)]
    slab('mur', poly, 'xz', YF, Y0)
    for sx in (-1, 1):
        box('cokol', (sx * 7.0, YF - 0.2, (COURT + F + 1.0) / 2 - 0.3), (8.0, 0.5, F + 1.6 - COURT))
    with frame(wall_M(0, YF, 0, -1)):
        masonry(-11.0, 11.0, F + 0.4, RIDGE - 4.0, 70,
                excl=[(-6.9, 6.9, F - 1, F + 20.2), (-6.2, 6.2, F + 15.5, F + 27.6), (-9.9, -6.9, F + 2.2, F + 13.4),
                      (6.9, 9.9, F + 2.2, F + 13.4), (-4.0, 4.0, F + 27.6, F + 32.0), (-11, -7.4, NAVE_TOP - 0.6, RIDGE),
                      (7.4, 11, NAVE_TOP - 0.6, RIDGE), (-7.4, -3.2, NAVE_TOP + 4.0, RIDGE), (3.2, 7.4, NAVE_TOP + 4.0, RIDGE)],
                bands=2.4)
    # gable coping with crockets, shoulder balustrades
    for sx in (-1, 1):
        tilted_box('mur_jasny', (sx * 7.9, YF + 0.8, NAVE_TOP + 0.1), (0, YF + 0.8, RIDGE + 1.1), 2.0, 0.6)
        for k in range(1, 6):
            f = k / 6
            x = sx * 7.9 * (1 - f)
            z = NAVE_TOP + 0.4 + (RIDGE + 1.1 - NAVE_TOP) * f
            box('mur_jasny', (x, YF - 0.2, z + 0.35), (0.45, 0.45, 0.6), rot=(0, 0, math.pi / 4))
        box('mur_jasny', (sx * 9.2, YF + 0.8, NAVE_TOP + 0.15), (3.8, 1.8, 0.4))
        for k in range(4):
            box('mur_jasny', (sx * (7.8 + k * 0.95), YF - 0.05, NAVE_TOP + 0.8), (0.3, 0.3, 1.0))
        box('mur_jasny', (sx * 9.2, YF - 0.05, NAVE_TOP + 1.4), (3.8, 0.4, 0.25))
    # portal: three receding arch orders on jamb columns
    for i, hw in enumerate((3.45, 4.05, 4.65)):
        t = 0.45 + 0.45 * i
        pts = arch_pts(0, door_s, hw, 0.55, 8)
        ribbon('mur_jasny' if i != 1 else 'mur_ciemny', [(x, YF - t / 2, z) for x, z in pts], 0.6, up=(0, -1, 0), thick=t)
        for sx in (-1, 1):
            cyl('mur_jasny' if i != 1 else 'mur', (sx * hw, YF - t + 0.32, (F + door_s) / 2), 0.3, door_s - F, segs=8)
            box('mur_ciemny', (sx * hw, YF - t + 0.32, door_s + 0.15), (0.8, 0.8, 0.3))
            box('mur_ciemny', (sx * hw, YF - t + 0.32, F + 0.3), (0.8, 0.8, 0.6))
    # wimperga (gable over the portal) with its own pinnacles and a gold sun
    wp = [(-6.2, door_s), (-6.2, F + 12.0), (0, F + 19.5), (6.2, F + 12.0), (6.2, door_s)] + \
        arch_pts(0, door_s, 5.0, 0.55, 8)[::-1]
    slab('mur', wp, 'xz', YF - 1.8, YF)
    for sx in (-1, 1):
        tilted_box('mur_jasny', (sx * 6.6, YF - 1.0, F + 11.8), (0, YF - 1.0, F + 19.9), 2.0, 0.5)
        for k in range(1, 5):
            f = k / 5
            box('mur_jasny', (sx * 6.6 * (1 - f), YF - 1.9, F + 12.2 + 7.7 * f + 0.3), (0.4, 0.4, 0.5),
                rot=(0, 0, math.pi / 4))
        box('mur', (sx * 6.7, YF - 1.0, (F + F + 14.0) / 2), (1.3, 1.8, 14.0))
        pinnacle(sx * 6.7, YF - 1.0, F + 14.0, w=1.2, h_shaft=2.4, h_spire=4.6)
    sun('zloto', 'zloto', (0, YF - 1.85, F + 16.1), (math.pi / 2, 0, 0), r=0.95, rays=12, ray_len=0.85, t=0.2,
        core='zloto_swiatlo', segs=14)
    box('zloto', (0, YF - 1.85, F + 19.9), (0.3, 0.3, 0.9))
    # open door leaves (inward), planks + iron straps + sun boss
    for sx in (-1, 1):
        xl = sx * (door_hw - 0.2)
        leaf = [(Y0, F), (Y0 + 2.8, F), (Y0 + 2.8, door_s + 0.6), (Y0 + 2.0, door_s + 2.6), (Y0 + 0.9, door_s + 3.8),
                (Y0, door_s + 4.2)]
        slab('deski', leaf, 'yz', min(xl, xl + sx * 0.3), max(xl, xl + sx * 0.3))
        for z in (F + 1.5, F + 4.5, F + 7.5):
            box('zelazo', (xl - sx * 0.05, Y0 + 1.4, z), (0.12, 2.6, 0.25))
        sun('zloto', 'zloto', (xl - sx * 0.1, Y0 + 1.6, F + 6.0), (0, math.pi / 2, 0), r=0.3, rays=8, ray_len=0.25, t=0.1,
            segs=8)
    # tall windows into the aisles, either side of the portal
    for sx in (-1, 1):
        with frame(wall_M(sx * 8.4, YF, 0, -1)):
            lancet(0, F + 3.0, 1.3, F + 10.5)
        with frame(wall_M(sx * 8.4, Y0, 0, 1)):
            lancet(0, F + 3.0, 1.3, F + 10.5, inner=True)
    # rose window (outside: stone tracery over gold rays on blue; inside: glass only)
    RZ = F + 21.6
    with frame(xform((0, YF, RZ), (math.pi / 2, 0, 0))):
        cyl('szklo_blekit', (0, 0, 0.05), 4.45, 0.2, segs=32)
        for k in range(16):
            a = 2 * math.pi * k / 16
            L = 4.3 if k % 2 == 0 else 3.2
            w = 0.62 if k % 2 == 0 else 0.45
            c, s = math.cos(a), math.sin(a)
            p0 = (c * 1.2, s * 1.2)
            bm = bmesh.new()
            pts2 = [(p0[0] - s * w, p0[1] + c * w), (c * L, s * L), (p0[0] + s * w, p0[1] - c * w)]
            vs = [bm.verts.new((x, y, z)) for (x, y) in pts2 for z in (0.12, 0.25)]
            for f in ((0, 2, 4), (1, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 1, 0)):
                bm.faces.new([vs[i] for i in f])
            put_bm('szklo_zloto', bm)
        for k in range(16):
            a = 2 * math.pi * (k + 0.5) / 16
            box('mur_jasny', (2.85 * math.cos(a), 2.85 * math.sin(a), 0.35), (3.2, 0.26, 0.4), rot=(0, 0, a))
        ring('mur_jasny', (0, 0, 0.0), 4.4, 5.3, 0.75, segs=32)
        ring('mur', (0, 0, 0.0), 5.3, 5.8, 0.45, segs=32)
        ring('mur_jasny', (0, 0, 0.0), 2.6, 2.85, 0.5, segs=20)
        ring('mur_jasny', (0, 0, 0.0), 1.05, 1.35, 0.55, segs=14)
        cyl('zloto_swiatlo', (0, 0, 0.2), 1.05, 0.3, segs=14)
        for k in range(8):
            a = 2 * math.pi * k / 8
            cyl('mur_jasny', (5.55 * math.cos(a), 5.55 * math.sin(a), 0.35), 0.38, 0.4, segs=6)
        cyl('szklo_blekit', (0, 0, -1.6 - 0.1), 4.6, 0.12, segs=32)
        for k in range(16):
            a = 2 * math.pi * k / 16
            L = 4.3 if k % 2 == 0 else 3.2
            box('szklo_zloto', (math.cos(a) * L / 2, math.sin(a) * L / 2, -1.6 - 0.2), (L, 0.5, 0.08), rot=(0, 0, a))
        cyl('zloto_swiatlo', (0, 0, -1.6 - 0.22), 1.1, 0.1, segs=14)
    beam((0, Y0 + 0.5, RZ - 0.3), (0, 1.0, -0.17), 5.0, 26)
    # row of small lancets under the gable, sun finial on the apex
    with frame(wall_M(0, YF, 0, -1)):
        for k in range(5):
            lancet(-3.2 + 1.6 * k, F + 28.3, 0.45, F + 30.6 + (0.6 if k == 2 else 0), mull=False, sill=False,
                   frame_w=0.35, frame_t=0.35, glass2=False)
        box('mur_jasny', (0, -0.3, F + 27.9), (8.6, 0.6, 0.4))
    box('mur_jasny', (0, YF + 0.6, RIDGE + 1.6), (1.4, 1.4, 1.2))
    sun('zloto', 'zloto', (0, YF + 0.4, RIDGE + 4.0), (math.pi / 2, 0, 0), r=1.25, rays=16, ray_len=1.4, t=0.35,
        core='zloto_swiatlo', segs=16)
    LIGHTS_OUT.append(((0.0, YF - 3.0, F + 6.0), (255, 186, 110), 18, 1.8, 'portal'))

    # ---------------------------------------------------------------- west towers
    section('wieze')
    for sx in (-1, 1):
        cx, cy, hw = sx * 15.0, -10.0, 4.0
        box('cokol', (cx, cy, (COURT - 0.6 + F + 1.2) / 2), (2 * hw + 0.8, 2 * hw + 0.8, F + 1.8 - COURT), bevel=0.1)
        box('mur', (cx, cy, (F + F + 42.0) / 2 + 0.6), (2 * hw, 2 * hw, 42.0))
        # soot at the tower foot (v03): deep band, softer band, streaks up to ~COURT + 8
        box('sadza_ciemna', (cx, cy, COURT + 1.6), (2 * hw + 0.08, 2 * hw + 0.08, 1.6))
        box('sadza', (cx, cy, COURT + 3.2), (2 * hw + 0.05, 2 * hw + 0.05, 1.6))
        for ex in (-1, 1):
            for ey in (-1, 1):
                box('sadza_ciemna', (cx + ex * hw, cy + ey * hw, COURT + 1.6), (2.48, 2.48, 1.6))
                box('sadza', (cx + ex * hw, cy + ey * hw, COURT + 3.2), (2.45, 2.45, 1.6))
        for (nx, ny) in ((0, -1), (sx, 0), (0, 1), (-sx, 0)):
            for k in range(2):
                u = rng.uniform(-2.4, 2.4)
                L = rng.uniform(2.0, 4.0)
                w = rng.uniform(0.4, 0.9)
                px = cx + (nx * (hw + 0.04) if nx else u)
                py = cy + (ny * (hw + 0.04) if ny else u)
                box('sadza', (px, py, COURT + 4.0 + L / 2), (w if not nx else 0.08, w if not ny else 0.08, L))
        for zc in (F + 14.0, F + 30.0):
            box('mur_jasny', (cx, cy, zc), (2 * hw + 0.6, 2 * hw + 0.6, 0.6), bevel=0.08)
        # corner buttresses stepping in, light quoins on their outer edges
        for ex in (-1, 1):
            for ey in (-1, 1):
                px, py = cx + ex * hw, cy + ey * hw
                for (z0, z1, w) in ((COURT - 0.5, F + 14.0, 2.4), (F + 14.0, F + 30.0, 1.9), (F + 30.0, F + 42.0, 1.4)):
                    box('mur', (px, py, (z0 + z1) / 2), (w, w, z1 - z0))
                    slab('mur_jasny', [(px - w / 2 - 0.1, z1 - 0.1), (px + w / 2 + 0.1, z1 - 0.1), (px, z1 + 0.6)],
                         'xz', py - w / 2 - 0.1, py + w / 2 + 0.1)
                zq = F + 1.6
                k = 0
                while zq < F + 41.0:
                    w = 2.4 if zq < F + 14 else (1.9 if zq < F + 30 else 1.4)
                    box('mur_jasny', (px + ex * 0.08, py + ey * 0.08, zq + 0.55), (w + 0.04, w + 0.04, 1.1))
                    zq += 4.8
        for (nx, ny) in ((0, -1), (sx, 0), (0, 1), (-sx, 0)):
            fx, fy = cx + nx * hw, cy + ny * hw
            ex = [(-4, -2.6, F, F + 14.2), (2.6, 4, F, F + 14.2), (-4, -2.2, F + 14, F + 30.3), (2.2, 4, F + 14, F + 30.3),
                  (-4, -1.9, F + 30, F + 43), (1.9, 4, F + 30, F + 43), (-2.9, 2.9, F + 30.8, F + 41.0),
                  (-0.5, 0.5, F + 13.6, F + 14.4), (-0.5, 0.5, F + 29.6, F + 30.4)]
            if (nx, ny) == (0, -1):
                ex.append((-1.9, 1.9, F + 2.0, F + 13.0))
            if (nx, ny) in ((0, -1), (sx, 0)):
                ex.append((-1.9, 1.9, F + 15.4, F + 27.4))
            elif (nx, ny) == (0, 1):
                ex.append((-4, 4, F, F + 14.5))
            else:
                ex.append((-4, 4, F, F + 26.5))
            with frame(wall_M(fx, fy, nx, ny)):
                masonry(-2.8, 2.8, F + 1.0, F + 42.0, 26, excl=ex, bands=2.4)
        # stage 2: tall dawn windows on front and outer side
        for (nx, ny) in ((0, -1), (sx, 0)):
            fx, fy = cx + nx * hw, cy + ny * hw
            with frame(wall_M(fx, fy, nx, ny)):
                lancet(0, F + 16.2, 1.25, F + 24.0)
            # belfry: paired dark openings with louvres
            with frame(wall_M(fx, fy, nx, ny)):
                for u in (-1.45, 1.45):
                    slab('wneka', lancet_poly(u, F + 31.5, 0.95, F + 37.6), 'xz', -0.06, 0.3)
                    ribbon('mur_jasny', [(x, -0.2, z) for x, z in [(u - 1.15, F + 31.5)] +
                                         arch_pts(u, F + 37.6, 1.15) + [(u + 1.15, F + 31.5)]], 0.4, up=(0, -1, 0),
                           thick=0.4)
                    for kz in range(3):
                        box('drewno', (u, -0.12, F + 32.6 + kz * 1.7), (1.8, 0.14, 0.4), rot=(0.5, 0, 0))
                box('mur_jasny', (0, -0.3, F + 31.3), (6.8, 0.7, 0.4))
        # inner and back faces: same belfry openings (seen from the city)
        for (nx, ny) in ((0, 1), (-sx, 0)):
            fx, fy = cx + nx * hw, cy + ny * hw
            with frame(wall_M(fx, fy, nx, ny)):
                for u in (-1.45, 1.45):
                    slab('wneka', lancet_poly(u, F + 31.5, 0.95, F + 37.6), 'xz', -0.06, 0.3)
        # banner on the tower front: dark blue with a gold sun
        bx, by = cx, cy - hw - 0.15
        box('zelazo', (bx, by - 0.3, F + 12.6), (4.0, 0.2, 0.2))
        slab('tkanina', [(bx - 1.6, F + 12.5), (bx + 1.6, F + 12.5), (bx + 1.6, F + 3.6), (bx, F + 2.4), (bx - 1.6, F + 3.6)],
             'xz', by - 0.35, by - 0.25)
        box('tkanina_zlota', (bx, by - 0.38, F + 12.2), (3.2, 0.06, 0.25))
        sun('zloto', 'zloto', (bx, by - 0.42, F + 8.4), (math.pi / 2, 0, 0), r=0.75, rays=12, ray_len=0.6, t=0.08,
            segs=12)
        # cornice, balustrade, corner pinnacles
        box('mur_jasny', (cx, cy, F + 43.0), (2 * hw + 1.6, 2 * hw + 1.6, 0.8), bevel=0.1)
        box('mur_ciemny', (cx, cy, F + 42.45), (2 * hw + 1.0, 2 * hw + 1.0, 0.3))
        for (nx, ny) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            for k in range(3):
                u = -2.9 + k * 2.9
                px = cx + (nx * (hw + 0.5) if nx else u)
                py = cy + (ny * (hw + 0.5) if ny else u)
                box('mur_jasny', (px, py, F + 44.0), (0.32, 0.32, 1.2))
            box('mur_jasny', (cx + nx * (hw + 0.5), cy + ny * (hw + 0.5), F + 44.75),
                (0.45 if nx else 2 * hw + 1.2, 0.45 if ny else 2 * hw + 1.2, 0.3))
        for ex in (-1, 1):
            for ey in (-1, 1):
                pinnacle(cx + ex * (hw + 0.3), cy + ey * (hw + 0.3), F + 43.4, w=1.3, h_shaft=2.6, h_spire=5.0)
        # copper spire with lucarnes, bands and a gold sun-star finial
        z0 = F + 43.4
        HZ = 19.5
        spire_frustum(cx, cy, z0, 3.7, 1.15, HZ)
        for zb, rb in ((z0 + 9.0, 2.5), (z0 + 16.0, 1.6)):
            cyl('zloto', (cx, cy, zb), rb, 0.35, segs=8, r2=rb * 0.97, rot=(0, 0, math.pi / 8))
        for (nx, ny) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            lx, ly = cx + nx * 2.55, cy + ny * 2.55
            ang = math.atan2(nx, -ny)
            with frame(xform((lx, ly, z0 + 3.2), (0, 0, ang))):
                box('miedz', (0, 0, 0), (1.5, 1.6, 2.4))
                slab('miedz_ciemna', [(-1.0, 1.1), (1.0, 1.1), (0, 2.4)], 'xz', -0.9, 0.9)
                slab('szklo_zloto', lancet_poly(0, -0.8, 0.35, 0.3), 'xz', -0.86, -0.7)
        crown_lantern(cx, cy, z0 + HZ)
        for k in range(3):
            rock('mech', (cx + sx * hw * rng.uniform(-1, 1), cy - hw - 0.3, COURT + 0.1), (1.0, 0.5, 0.35), sub=1, amp=0.3)

    # ---------------------------------------------------------------- interior
    pews(1.1, 5.1, -1.0, 10)
    altar(0, 31.6, 37.4, F + 10.4, disc_r=4.0)
    chandelier(0, 6.0, F + 15.0, top=F + 25.3)
    chandelier(0, 17.5, F + 15.0, top=F + 25.3)
    section('in_swiece')
    for sx in (-1, 1):
        for y in (12.0,):
            # candle rack against the aisle wall
            box('zelazo', (sx * 10.2, y, F + 1.6), (1.0, 3.2, 0.2))
            for leg in (-1.4, 1.4):
                box('zelazo', (sx * 10.2, y + leg, F + 0.8), (0.15, 0.15, 1.6))
            box('zelazo', (sx * 10.55, y, F + 2.3), (0.3, 3.2, 0.2))
            for k in range(4):
                candle(sx * (10.0 + 0.3 * (k % 2)), y - 1.2 + 0.8 * k, F + 1.7 + (0.7 if k % 2 else 0), 0.3 + 0.2 * (k % 3), 0.1)
    section('in_choragwie')
    for sx in (-1, 1):
        for y in (0.0, 12.0, 24.0):
            x = sx * (ARC_X - 0.85)
            box('zelazo', (x, y, F + 20.1), (0.25, 2.0, 0.2))
            slab('tkanina', [(y - 0.8, F + 20.0), (y + 0.8, F + 20.0), (y + 0.8, F + 14.3), (y, F + 13.4), (y - 0.8, F + 14.3)],
                 'yz', x - 0.05, x + 0.05)
            sun('zloto', 'zloto', (x - sx * 0.08, y, F + 17.2), (0, math.pi / 2, 0), r=0.42, rays=8, ray_len=0.35, t=0.06,
                segs=10)
    LIGHTS_IN.extend([
        ((0.0, 35.6, F + 9.0), (255, 190, 110), 24, 2.2, 'altar sun disc'),
        ((0.0, 32.2, F + 6.2), (255, 170, 90), 14, 1.5, 'altar candles'),
        ((0.0, 6.0, F + 14.2), (255, 180, 100), 22, 1.6, 'chandelier 1'),
        ((0.0, 17.5, F + 14.2), (255, 180, 100), 22, 1.6, 'chandelier 2'),
        ((-9.4, 12.0, F + 3.0), (255, 170, 90), 16, 1.4, 'candle racks, left aisle'),
        ((9.4, 12.0, F + 3.0), (255, 170, 90), 16, 1.4, 'candle racks, right aisle'),
        ((0.0, -3.5, F + 6.0), (255, 186, 110), 16, 1.2, 'entrance'),
        ((0.0, -3.0, F + 20.0), (150, 175, 230), 26, 0.8, 'rose window, cool fill'),
    ])
    return dict(
        shots={
            '1': dict(loc=(-21.0, -79.0, 5.7), target=(0.0, -4.0, 31.0), lens=17),
            '2': dict(loc=(-108.0, -118.0, 92.0), target=(0.0, 8.0, 27.0), lens=29),
            '3': dict(loc=(0.0, 2.0, F + 5.4), target=(0.0, 34.0, F + 9.4), lens=15),
            '4': dict(loc=(-9.0, -21.0, COURT + 5.6), target=(2.0, -7.0, F + 11.0), lens=16),
            '9': dict(loc=(0.0, 0.0, 200.0), target=(0.0, 0.01, 0.0), lens=50, ortho=130),
        },
        interior_box=(-12.5, 12.5, YF, 42.0),
    )


# ================================================================================================ VARIANT B
def oct_pts(cx, cy, apothem, z=None, off=0.0):
    """Octagon with faces centred on the axes (front face at -Y); vertices at 22.5 + 45k degrees."""
    R = apothem / math.cos(math.pi / 8)
    pts = []
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4 + off
        pts.append((cx + R * math.cos(a), cy + R * math.sin(a)) if z is None else Vector((cx + R * math.cos(a), cy + R * math.sin(a), z)))
    return pts


def oct_lathe(cx, cy, profile, mats, ribs=None, rib_w=0.45):
    """Octagonal lathe: profile [(apothem, z)...] bottom->top, panels alternate mats per face; ribs on the hips."""
    rings = [oct_pts(cx, cy, a, z) for a, z in profile]
    for k in range(8):
        m = mats[k % len(mats)]
        for i in range(len(rings) - 1):
            a0, b0 = rings[i][k], rings[i][(k + 1) % 8]
            a1, b1 = rings[i + 1][k], rings[i + 1][(k + 1) % 8]
            put(m, [a0, b0, b1, a1], [[0, 1, 2], [0, 2, 3]])
    if ribs:
        for k in range(8):
            for i in range(len(rings) - 1):
                p, q = rings[i][k], rings[i + 1][k]
                d = q - p
                c = (p + q) / 2
                outw = Vector((c.x - cx, c.y - cy, 0)).normalized() * 0.15
                bm = bmesh.new()
                bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.scale(bm, vec=Vector((rib_w, rib_w, d.length + 0.1)), verts=bm.verts)
                R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
                bmesh.ops.transform(bm, matrix=Matrix.Translation(c + outw) @ R, verts=bm.verts)
                put_bm(ribs, bm)


def build_B():
    global PAVE_Y1, PORTAL_Y
    F = FLOOR
    C = Vector((0.0, 14.0))
    A_OUT, A_IN = 15.0, 13.4            # drum apothems (outer, inner)
    T_OUT, T_IN = 11.1, 9.9             # arcade + tambour apothems
    DRUM_TOP, TAMB_TOP = F + 24.0, F + 38.0
    NX0, NX1, NY0, NY1 = -7.0, 7.0, -11.5, -0.6     # narthex outer box
    NAR_TOP, NAR_RIDGE = F + 15.0, F + 23.0
    PORTAL_Y = NY0
    PAVE_Y1 = 2.0
    BUILD_RECTS[:] = [(-8.0, 8.0, -12.5, -0.5), (-20.0, 20.0, -6.0, 34.5), (10.2, 18.8, -10.4, -1.6)]
    build_site()

    def face_frame(k, apothem):
        """Frame on the octagon face k (centred at angle 45k deg from +X) at the given apothem; local -Y outward."""
        a = k * math.pi / 4
        n = Vector((math.cos(a), math.sin(a)))
        p = C + n * apothem
        return wall_M(p.x, p.y, n.x, n.y), n

    hs_out = A_OUT * math.tan(math.pi / 8)
    hs_t = T_OUT * math.tan(math.pi / 8)
    FRONT = 6       # face k=6 -> angle 270 deg -> -Y

    # ---------------------------------------------------------------- floor (octagon + narthex)
    section('in_posadzka')
    floor_xy('posadzka', oct_pts(C.x, C.y, A_IN + 0.2), F - 1.0, F)
    box('posadzka', (0, (NY0 + NY1) / 2 + 0.3, F - 0.5), (2 * (NX1 - 1.2), NY1 - NY0 + 1.0, 1.0))
    # concentric sun rosette in the floor around the altar
    sun('posadzka_jasna', 'posadzka_ciemna', (C.x, C.y, F + 0.02), (0, 0, 0), r=4.2, rays=16, ray_len=3.6, t=0.06,
        core='zloto', segs=24, ray_w=1.4)
    ring('posadzka_ciemna', (C.x, C.y, F), 8.6, 9.2, 0.06, segs=24)
    for j in range(10):
        y = NY0 + 1.5 + j * 1.45
        box('posadzka_jasna' if j % 2 == 0 else 'posadzka_ciemna', (0, y, F + 0.03), (1.0, 1.0, 0.08), rot=(0, 0, math.pi / 4))

    # ---------------------------------------------------------------- drum walls (8 faces), windows, front door
    section('beben')
    for k in range(8):
        M, n = face_frame(k, A_OUT)
        with frame(M):
            if k == FRONT:
                poly = [(-hs_out - 0.6, F - 0.6), (-3.4, F - 0.6)] + arch_pts(0, F + 8.0, 3.4, 0.55, 8) + \
                       [(3.4, F - 0.6), (hs_out + 0.6, F - 0.6), (hs_out + 0.6, DRUM_TOP), (-hs_out - 0.6, DRUM_TOP)]
                slab('mur', poly, 'xz', 0, A_OUT - A_IN)
            else:
                slab('mur', [(-hs_out - 0.6, F - 0.6), (hs_out + 0.6, F - 0.6), (hs_out + 0.6, DRUM_TOP),
                             (-hs_out - 0.6, DRUM_TOP)], 'xz', 0, A_OUT - A_IN)
                lancet(0, F + 4.0, 2.1, F + 14.0, n=7)
                # tall mullions: two lights + an eye
                box('mur_jasny', (-1.05, -0.2, F + 9.0), (0.2, 0.3, 10.0))
                box('mur_jasny', (1.05, -0.2, F + 9.0), (0.2, 0.3, 10.0))
            # plinth, string course, cornice, corbel table, grime
            for (u0, u1) in (((-hs_out - 0.7, -3.4), (3.4, hs_out + 0.7)) if k == FRONT else ((-hs_out - 0.7, hs_out + 0.7),)):
                uc, ul = (u0 + u1) / 2, u1 - u0
                box('cokol', (uc, -0.3, (COURT - 0.6 + F + 1.0) / 2), (ul, 0.6, F + 1.6 - COURT))
                box('sadza', (uc, -0.03, F + 1.5), (ul - 0.2, 0.1, 0.9))
                box('mur_jasny', (uc, -0.25, F + 2.4), (ul, 0.5, 0.4))
            box('mur_jasny', (0, -0.4, DRUM_TOP - 0.1), (2 * hs_out + 2.0, 1.2, 0.6))
            for j in range(9):
                box('mur_ciemny', (-hs_out + 0.7 + j * (2 * hs_out - 1.4) / 8, -0.25, DRUM_TOP - 0.85), (0.5, 0.5, 0.7))
        if k != FRONT:
            Mi, _ = face_frame(k, A_IN)
            with frame(Mi @ Matrix.Rotation(math.pi, 4, 'Z')):
                lancet(0, F + 4.0, 2.1, F + 14.0, inner=True, n=7)
            p = C + n * (A_IN - 0.4)
            beam((p.x, p.y, F + 11.0), (-n.x * 0.8, -n.y * 0.8, -0.65), 3.0, 11)

    # ---------------------------------------------------------------- arcade + tambour (inner octagon on 8 columns)
    section('beben')
    for k in range(8):
        M, n = face_frame(k, T_OUT)
        with frame(M):
            # reorder: start at left top, go down the left side, along the arch, up the right side
            poly = [(-hs_t - 0.5, TAMB_TOP), (-hs_t - 0.5, F + 11.0)] + arch_pts(0, F + 11.0, hs_t - 0.2, 0.55, 7)[1:-1] + \
                   [(hs_t + 0.5, F + 11.0), (hs_t + 0.5, TAMB_TOP)]
            slab('mur', poly, 'xz', 0, T_OUT - T_IN)
            lancet(0, F + 29.5, 1.4, F + 33.8, mull=False)
            box('mur_jasny', (0, -0.4, TAMB_TOP - 0.1), (2 * hs_t + 1.8, 1.2, 0.6))
            box('mur_jasny', (0, -0.2, F + 28.6), (2 * hs_t + 1.2, 0.4, 0.35))
        Mi, _ = face_frame(k, T_IN)
        with frame(Mi @ Matrix.Rotation(math.pi, 4, 'Z')):
            lancet(0, F + 29.5, 1.4, F + 33.8, inner=True)
            pts = arch_pts(0, F + 11.0, hs_t - 0.8, 0.55, 7)
            ribbon('mur_jasny', [(x, -0.15, z) for x, z in pts], 0.6, up=(0, -1, 0), thick=0.3)
        p = C + n * (T_IN - 0.5)
        beam((p.x, p.y, F + 31.5), (-n.x * 0.55, -n.y * 0.55, -1.0), 1.8, 19)
    section('in_kolumny')
    for (x, y) in oct_pts(C.x, C.y, (T_OUT + T_IN) / 2):
        cyl('mur_ciemny', (x, y, F + 0.35), 1.35, 0.7, segs=8)
        cyl('mur', (x, y, F + 5.4), 0.95, 9.6, segs=8)
        cyl('mur_jasny', (x, y, F + 10.55), 0.95, 0.9, segs=8, r2=1.35)
        box('mur_jasny', (x, y, F + 11.1), (2.3, 2.3, 0.3), rot=(0, 0, math.atan2(y - C.y, x - C.x)))

    # ---------------------------------------------------------------- ambulatory roof, flying buttresses, piers
    section('dach')
    oct_lathe(C.x, C.y, [(A_OUT + 0.9, DRUM_TOP - 0.3), (T_OUT + 0.1, F + 28.8)], ['dach_lupek'])
    oct_lathe(C.x, C.y, [(A_OUT + 0.9, DRUM_TOP - 0.75), (A_OUT + 0.9, DRUM_TOP - 0.3)], ['dach_listwa'])
    for f in (0.3, 0.55, 0.8):
        ap = A_OUT + 0.9 + (T_OUT + 0.1 - A_OUT - 0.9) * f
        z = DRUM_TOP - 0.3 + (F + 28.8 - DRUM_TOP + 0.3) * f
        oct_lathe(C.x, C.y, [(ap + 0.05, z + 0.02), (ap - 0.25, z + 0.3)], ['dach_listwa'])
    section('przypory')
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4
        with frame(xform((C.x, C.y, 0), (0, 0, a))):
            # local +X = radial outward through the octagon vertex
            r_v = A_OUT / math.cos(math.pi / 8)
            box('mur', (r_v + 1.4, 0, (COURT - 0.5 + F + 26.0) / 2), (3.6, 1.9, F + 26.5 - COURT))
            box('mur_jasny', (r_v + 1.4, 0, F + 12.0), (3.9, 2.2, 0.4))
            box('mur', (r_v + 1.0, 0, F + 28.3), (2.6, 1.5, 4.6))
            slab('mur_jasny', [(r_v - 0.3, F + 30.5), (r_v + 2.3, F + 30.5), (r_v - 0.3, F + 31.6)], 'xz', -0.75, 0.75)
            pinnacle(r_v + 1.2, 0, F + 30.6, w=1.15, h_shaft=2.2, h_spire=4.6)
            rock('mech', (r_v + 2.9, 0, F + 12.25), (0.7, 0.9, 0.12), sub=1, amp=0.2)
            r_t = T_OUT / math.cos(math.pi / 8)
            xw, xp = r_t + 0.1, r_v + 0.4
            pts = [(xw, TAMB_TOP), (xp, F + 30.6), (xp, F + 26.2)]
            for j in range(1, 8):
                t = math.pi / 2 * (1 - j / 8)
                pts.append((xw + (xp - xw) * math.sin(t), F + 26.2 + 7.6 * math.cos(t)))
            pts.append((xw, F + 33.8))
            slab('mur', pts, 'xz', -0.55, 0.55)
            tilted_box('mur_jasny', (xw, 0, TAMB_TOP + 0.25), (xp, 0, F + 30.85), 1.4, 0.4)
        if k in (1, 2, 5, 6):
            p = Vector((C.x, C.y)) + Vector((math.cos(a), math.sin(a))) * (A_OUT / math.cos(math.pi / 8) + 2.8)
            rock('mech', (p.x, p.y, COURT + 0.2), (1.2, 1.0, 0.4), sub=1, amp=0.25)

    # ---------------------------------------------------------------- dome, lantern, sun crown
    section('kopula')
    prof = []
    rb, rt, H, z0 = T_OUT + 1.0, 2.8, 19.0, TAMB_TOP + 0.4
    for i in range(8):
        t = (math.pi / 2) * i / 7
        prof.append((rb - (rb - rt) * (1 - math.cos(t)) ** 1.15, z0 + H * math.sin(t)))
    oct_lathe(C.x, C.y, [(rb + 0.4, z0 - 0.4), (rb + 0.4, z0)], ['dach_listwa'])
    oct_lathe(C.x, C.y, prof, ['dach_miedz', 'dach_miedz_ciemna'], ribs='dach_zloto', rib_w=0.55)
    ztop = z0 + H
    # lantern: 8 stone posts, gold glass between, cornice, small copper cap
    oct_lathe(C.x, C.y, [(rt - 0.05, ztop), (rt - 0.05, ztop + 0.4)], ['dach_mur'])
    for (x, y) in oct_pts(C.x, C.y, rt - 0.3):
        box('dach_mur', (x, y, ztop + 2.9), (0.55, 0.55, 5.0))
    oct_lathe(C.x, C.y, [(rt - 0.55, ztop + 0.4), (rt - 0.55, ztop + 5.4)], ['dach_szklo'])
    oct_lathe(C.x, C.y, [(rt + 0.3, ztop + 5.4), (rt + 0.3, ztop + 6.0)], ['dach_mur'])
    oct_lathe(C.x, C.y, [(rt + 0.1, ztop + 6.0), (0.25, ztop + 9.0)], ['dach_miedz', 'dach_miedz_ciemna'])
    # sun crown: 16 rays tilted up around the lantern base (reads as a sunburst from every side)
    for k in range(16):
        a = 2 * math.pi * k / 16
        L = 4.6 if k % 2 == 0 else 3.0
        with frame(xform((C.x + math.cos(a) * (rt + 0.3), C.y + math.sin(a) * (rt + 0.3), ztop + 0.6), (0, 0, a))):
            with frame(xform((0, 0, 0), (0, -0.62, 0))):
                bm = bmesh.new()
                w = 0.75 if k % 2 == 0 else 0.5
                vs = [bm.verts.new((x, y, z)) for (x, z) in ((0, -w), (L, 0), (0, w)) for y in (-0.14, 0.14)]
                for f in ((0, 2, 4), (1, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 1, 0)):
                    bm.faces.new([vs[i] for i in f])
                put_bm('dach_zloto', bm)
    ring('dach_zloto', (C.x, C.y, ztop + 0.2), rt + 0.1, rt + 0.7, 0.5, segs=16)
    cyl('dach_zloto', (C.x, C.y, ztop + 9.4), 0.15, 1.2, segs=6)
    rock('dach_zloto', (C.x, C.y, ztop + 10.0), (0.55, 0.55, 0.55), sub=1, amp=0.0, rot=(0, 0, 0))
    sun('dach_zloto', 'dach_zloto', (C.x, C.y, ztop + 11.6), (math.pi / 2, 0, 0), r=0.75, rays=8, ray_len=1.4, t=0.25,
        core='dach_szklo', segs=10)
    beam((C.x, C.y + 1.0, ztop - 1.0), (0, 0.08, -1.0), 3.4, ztop - F - 2.0, cool=True)

    # ---------------------------------------------------------------- narthex (gabled porch) + portal + sun oculus
    section('kruchta')
    W = 1.2
    for sx in (-1, 1):
        xa, xb = sorted((sx * (NX1 - W), sx * NX1))
        box('mur', ((xa + xb) / 2, (NY0 + NY1) / 2, (F - 0.6 + NAR_TOP) / 2), (W, NY1 - NY0, NAR_TOP - F + 0.6))
        box('cokol', (sx * (NX1 + 0.25), (NY0 + NY1) / 2, (COURT - 0.6 + F + 1.0) / 2), (0.6, NY1 - NY0, F + 1.6 - COURT))
        box('mur_jasny', (sx * (NX1 - 0.3), (NY0 + NY1) / 2, NAR_TOP), (1.8, NY1 - NY0, 0.5))
        with frame(wall_M(sx * NX1, (NY0 + NY1) / 2, sx, 0)):
            lancet(0, F + 3.0, 1.3, F + 9.0)
        with frame(wall_M(sx * (NX1 - W), (NY0 + NY1) / 2, -sx, 0)):
            lancet(0, F + 3.0, 1.3, F + 9.0, inner=True)
        # corner buttresses with pinnacles
        box('mur', (sx * (NX1 + 0.5), NY0 + 0.6, (COURT - 0.5 + F + 17.0) / 2), (2.0, 2.0, F + 17.5 - COURT))
        pinnacle(sx * (NX1 + 0.5), NY0 + 0.6, F + 17.0, w=1.3, h_shaft=2.4, h_spire=5.0)
    door_hw, door_s = 2.8, F + 7.2
    poly = [(NX0, F - 0.6), (-door_hw, F - 0.6), (-door_hw, F)] + arch_pts(0, door_s, door_hw, 0.55, 8) + \
           [(door_hw, F), (door_hw, F - 0.6), (NX1, F - 0.6), (NX1, NAR_TOP), (0, NAR_RIDGE + 0.5), (NX0, NAR_TOP)]
    slab('mur', poly, 'xz', NY0, NY0 + W)
    box('kamien', (0, NY0 - 1.6, COURT + 0.25), (10.0, 3.2, 0.5))
    box('kamien_jasny', (0, NY0 - 0.9, F - 0.25), (8.4, 1.8, 0.5))
    for i, hw in enumerate((3.2, 3.75, 4.3)):
        t = 0.45 + 0.4 * i
        pts = arch_pts(0, door_s, hw, 0.55, 8)
        ribbon('mur_jasny' if i != 1 else 'mur_ciemny', [(x, NY0 - t / 2, z) for x, z in pts], 0.55, up=(0, -1, 0), thick=t)
        for sx in (-1, 1):
            cyl('mur_jasny' if i != 1 else 'mur', (sx * hw, NY0 - t + 0.3, (F + door_s) / 2), 0.28, door_s - F, segs=8)
            box('mur_ciemny', (sx * hw, NY0 - t + 0.3, door_s + 0.15), (0.7, 0.7, 0.3))
    for sx in (-1, 1):
        tilted_box('mur_jasny', (sx * (NX1 + 0.4), NY0 + 0.6, NAR_TOP + 0.1), (0, NY0 + 0.6, NAR_RIDGE + 0.9), 2.0, 0.6)
        for k in range(1, 5):
            f = k / 5
            box('mur_jasny', (sx * (NX1 + 0.4) * (1 - f), NY0 - 0.3, NAR_TOP + 0.5 + (NAR_RIDGE - NAR_TOP + 0.8) * f),
                (0.45, 0.45, 0.6), rot=(0, 0, math.pi / 4))
    OZ = F + 15.6
    with frame(xform((0, NY0, OZ), (math.pi / 2, 0, 0))):
        cyl('szklo_blekit', (0, 0, 0.05), 2.6, 0.2, segs=20)
        for k in range(12):
            a = 2 * math.pi * k / 12
            L = 2.5 if k % 2 == 0 else 1.8
            box('szklo_zloto', (math.cos(a) * L / 2, math.sin(a) * L / 2, 0.18), (L, 0.5, 0.1), rot=(0, 0, a))
        for k in range(12):
            a = 2 * math.pi * (k + 0.5) / 12
            box('mur_jasny', (1.7 * math.cos(a), 1.7 * math.sin(a), 0.3), (1.9, 0.22, 0.35), rot=(0, 0, a))
        ring('mur_jasny', (0, 0, 0), 2.55, 3.3, 0.7, segs=20)
        ring('mur_jasny', (0, 0, 0), 0.7, 0.95, 0.5, segs=12)
        cyl('zloto_swiatlo', (0, 0, 0.2), 0.7, 0.3, segs=12)
        for k in range(16):
            a = 2 * math.pi * k / 16
            pts2 = [(math.cos(a - 0.09) * 3.3, math.sin(a - 0.09) * 3.3), (math.cos(a) * (4.4 if k % 2 == 0 else 3.9),
                    math.sin(a) * (4.4 if k % 2 == 0 else 3.9)), (math.cos(a + 0.09) * 3.3, math.sin(a + 0.09) * 3.3)]
            bm = bmesh.new()
            vs = [bm.verts.new((x, y, z)) for (x, y) in pts2 for z in (0.0, 0.35)]
            for f in ((0, 2, 4), (1, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 1, 0)):
                bm.faces.new([vs[i] for i in f])
            put_bm('zloto', bm)
        cyl('szklo_blekit', (0, 0, -W - 0.1), 2.7, 0.12, segs=20)
    sun('zloto', 'zloto', (0, NY0 + 0.3, NAR_RIDGE + 2.9), (math.pi / 2, 0, 0), r=1.0, rays=16, ray_len=1.1, t=0.3,
        core='zloto_swiatlo', segs=14)
    box('mur_jasny', (0, NY0 + 0.6, NAR_RIDGE + 1.2), (1.2, 1.2, 1.2))
    slab('dach_lupek', [(NX0 - 0.9, NAR_TOP - 0.6), (NX1 + 0.9, NAR_TOP - 0.6), (0, NAR_RIDGE + 0.2)], 'xz', NY0 + 0.4, NY1 + 1.2)
    for sx in (-1, 1):
        roof_strips('dach_listwa', sx * (NX1 + 0.9), NAR_TOP - 0.6, 0, NAR_RIDGE + 0.2, NY0 + 0.4, NY1 + 1.2, 4)
    box('dach_listwa', (0, (NY0 + NY1) / 2 + 0.8, NAR_RIDGE + 0.3), (0.7, NY1 - NY0 + 0.8, 0.45))
    for sx in (-1, 1):
        xl = sx * (door_hw - 0.2)
        leaf = [(NY0 + W, F), (NY0 + W + 2.6, F), (NY0 + W + 2.6, door_s + 0.6), (NY0 + W + 1.8, door_s + 2.5),
                (NY0 + W + 0.8, door_s + 3.5), (NY0 + W, door_s + 3.9)]
        slab('deski', leaf, 'yz', min(xl, xl + sx * 0.3), max(xl, xl + sx * 0.3))
        for z in (F + 1.5, F + 4.5, F + 7.0):
            box('zelazo', (xl - sx * 0.05, NY0 + W + 1.3, z), (0.12, 2.4, 0.25))
    for sx in (-1, 1):
        box('zelazo', (sx * 3.5, NY0 - 0.35, F + 13.0), (2.4, 0.2, 0.2))
    LIGHTS_OUT.append(((0.0, NY0 - 3.0, F + 6.0), (255, 186, 110), 18, 1.8, 'portal'))
    LIGHTS_OUT.append(((0.0, NY0 - 3.5, OZ), (255, 190, 120), 16, 1.0, 'sun oculus glow (outside)'))

    # ---------------------------------------------------------------- bell tower (front-left), sun clock, spire
    section('dzwonnica')
    cx, cy, hw = 14.5, -6.0, 3.6
    TT = F + 40.0
    box('cokol', (cx, cy, (COURT - 0.6 + F + 1.2) / 2), (2 * hw + 0.8, 2 * hw + 0.8, F + 1.8 - COURT), bevel=0.1)
    box('mur', (cx, cy, (F + TT) / 2 + 0.3), (2 * hw, 2 * hw, TT - F + 0.6))
    box('sadza', (cx, cy, F + 1.9), (2 * hw + 0.06, 2 * hw + 0.06, 1.2))
    for zc in (F + 12.0, F + 29.0):
        box('mur_jasny', (cx, cy, zc), (2 * hw + 0.6, 2 * hw + 0.6, 0.6), bevel=0.08)
    for ex in (-1, 1):
        for ey in (-1, 1):
            px, py = cx + ex * hw, cy + ey * hw
            for (za, zb, w) in ((COURT - 0.5, F + 12.0, 1.9), (F + 12.0, F + 29.0, 1.5), (F + 29.0, TT, 1.15)):
                box('mur', (px, py, (za + zb) / 2), (w, w, zb - za))
                slab('mur_jasny', [(px - w / 2 - 0.1, zb - 0.1), (px + w / 2 + 0.1, zb - 0.1), (px, zb + 0.5)], 'xz',
                     py - w / 2 - 0.1, py + w / 2 + 0.1)
            zq = F + 1.6
            while zq < TT - 1.0:
                w = 1.9 if zq < F + 12 else (1.5 if zq < F + 29 else 1.15)
                box('mur_jasny', (px + ex * 0.08, py + ey * 0.08, zq + 0.55), (w + 0.04, w + 0.04, 1.1))
                zq += 2.4
    for (nx, ny) in ((0, -1), (-1, 0), (0, 1), (1, 0)):
        fx, fy = cx + nx * hw, cy + ny * hw
        with frame(wall_M(fx, fy, nx, ny)):
            if (nx, ny) in ((0, -1), (1, 0)):
                lancet(0, F + 14.0, 0.9, F + 20.0, mull=False)
            slab('wneka', lancet_poly(0, F + 30.5, 1.3, F + 36.0), 'xz', -0.06, 0.3)
            ribbon('mur_jasny', [(x, -0.2, z) for x, z in [(-1.5, F + 30.5)] + arch_pts(0, F + 36.0, 1.5) + [(1.5, F + 30.5)]],
                   0.4, up=(0, -1, 0), thick=0.4)
            for kz in range(5):
                box('drewno', (0, -0.12, F + 31.3 + kz * 1.15), (2.4, 0.14, 0.3), rot=(0.5, 0, 0))
            # sun clock face (front and left)
            if (nx, ny) in ((0, -1), (1, 0)):
                with frame(xform((0, -0.1, F + 25.0), (math.pi / 2, 0, 0))):
                    cyl('wneka', (0, 0, 0.0), 2.0, 0.2, segs=20)
                    ring('zloto', (0, 0, 0.0), 2.0, 2.35, 0.35, segs=20)
                    for j in range(12):
                        a = 2 * math.pi * j / 12
                        box('zloto', (1.6 * math.cos(a), 1.6 * math.sin(a), 0.15), (0.5 if j % 3 == 0 else 0.3, 0.12, 0.12),
                            rot=(0, 0, a))
                    cyl('zloto_swiatlo', (0, 0, 0.15), 0.5, 0.2, segs=12)
                    box('zloto', (0.0, 0.7, 0.25), (0.14, 1.4, 0.1))
                    box('zloto', (0.45, 0.0, 0.25), (0.9, 0.14, 0.1))
    box('mur_jasny', (cx, cy, TT + 0.4), (2 * hw + 1.4, 2 * hw + 1.4, 0.8), bevel=0.1)
    for (nx, ny) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        for k in range(5):
            u = -2.4 + k * 1.2
            box('mur_jasny', (cx + (nx * (hw + 0.45) if nx else u), cy + (ny * (hw + 0.45) if ny else u), TT + 1.4), (0.3, 0.3, 1.2))
        box('mur_jasny', (cx + nx * (hw + 0.45), cy + ny * (hw + 0.45), TT + 2.15),
            (0.4 if nx else 2 * hw + 1.1, 0.4 if ny else 2 * hw + 1.1, 0.3))
    for ex in (-1, 1):
        for ey in (-1, 1):
            pinnacle(cx + ex * (hw + 0.25), cy + ey * (hw + 0.25), TT + 0.8, w=1.1, h_shaft=2.4, h_spire=4.4)
    spire_oct(cx, cy, TT + 0.8, 3.2, 25.0)
    cyl('zloto', (cx, cy, TT + 9.0), 2.15, 0.35, segs=8, r2=2.1, rot=(0, 0, math.pi / 8))
    for (nx, ny) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        with frame(xform((cx + nx * 2.2, cy + ny * 2.2, TT + 3.6), (0, 0, math.atan2(nx, -ny)))):
            box('miedz', (0, 0, 0), (1.3, 1.4, 2.0))
            slab('miedz_ciemna', [(-0.9, 0.9), (0.9, 0.9), (0, 2.1)], 'xz', -0.8, 0.8)
            slab('szklo_zloto', lancet_poly(0, -0.7, 0.3, 0.25), 'xz', -0.76, -0.6)
    cyl('zloto', (cx, cy, TT + 26.2), 0.13, 1.5, segs=6)
    rock('zloto', (cx, cy, TT + 26.6), (0.38, 0.38, 0.38), sub=1, amp=0.0, rot=(0, 0, 0))
    sun('zloto', 'zloto', (cx, cy, TT + 27.9), (math.pi / 2, 0, 0), r=0.5, rays=8, ray_len=0.95, t=0.22,
        core='zloto_swiatlo', segs=8)
    # low link wall with an arch between the tower and the porch
    slab('mur', [(7.0, F - 0.6), (10.9, F - 0.6), (10.9, F + 8.0), (7.0, F + 8.0)], 'xz', -4.6, -3.6)
    box('mur_jasny', (8.95, -4.1, F + 8.2), (4.4, 1.4, 0.4))

    # ---------------------------------------------------------------- interior: altar at the centre, pews, candles
    section('in_lawy')
    for r in range(4):
        y = 3.2 + r * 2.2
        for sx in (-1, 1):
            xo = 6.6 if r > 0 else 3.4
            xa, xb = sorted((sx * 1.0, sx * xo))
            box('drewno', ((xa + xb) / 2, y, F + 1.05), (xb - xa, 1.0, 0.16))
            box('deski', ((xa + xb) / 2, y + 0.55, F + 1.75), (xb - xa, 0.16, 1.5))
            for xe in (xa + 0.1, xb - 0.1):
                slab('drewno', [(y - 0.55, F), (y + 0.68, F), (y + 0.68, F + 2.7), (y + 0.3, F + 2.85), (y - 0.55, F + 1.3)],
                     'yz', xe - 0.1, xe + 0.1)
    altar(0, 14.6, 18.6, F + 9.6, disc_r=3.6)
    chandelier(C.x - 0.0, C.y - 7.5, F + 13.0, r=1.8, n=6, top=F + 37.0)
    section('in_swiece')
    for k in (1, 3, 5, 7):
        a = k * math.pi / 4
        p = C + Vector((math.cos(a), math.sin(a))) * 12.0
        candelabrum(p.x, p.y, F, h=3.6, arms=5, r=0.8)
    section('in_choragwie')
    for k in (0, 2, 4):
        a = k * math.pi / 4
        n = Vector((math.cos(a), math.sin(a)))
        p = C + n * (T_IN - 0.15)
        ang = math.atan2(n.y, n.x)
        with frame(xform((p.x, p.y, 0), (0, 0, ang))):
            box('zelazo', (0, 0, F + 23.6), (0.25, 3.0, 0.2))
            slab('tkanina', [(-1.3, F + 23.5), (1.3, F + 23.5), (1.3, F + 17.0), (0, F + 15.8), (-1.3, F + 17.0)], 'yz', -0.05, 0.05)
            sun('zloto', 'zloto', (-0.08, 0, F + 20.2), (0, math.pi / 2, 0), r=0.6, rays=8, ray_len=0.5, t=0.06, segs=10)
    LIGHTS_IN.extend([
        ((0.0, 16.0, F + 8.5), (255, 190, 110), 24, 2.2, 'sun disc at the centre'),
        ((0.0, 15.5, F + 6.0), (255, 170, 90), 14, 1.5, 'altar candles'),
        ((0.0, 14.0, F + 30.0), (150, 175, 230), 30, 1.0, 'oculus / lantern shaft, cool'),
        ((0.0, 6.5, F + 12.2), (255, 180, 100), 20, 1.4, 'chandelier over the pews'),
        ((8.5, 22.5, F + 3.5), (255, 170, 90), 14, 1.2, 'candelabrum NE'),
        ((-8.5, 22.5, F + 3.5), (255, 170, 90), 14, 1.2, 'candelabrum NW'),
        ((0.0, -6.0, F + 6.0), (255, 186, 110), 16, 1.2, 'narthex'),
        ((0.0, 3.0, F + 26.0), (150, 175, 230), 24, 0.6, 'tambour windows, cool fill'),
    ])
    return dict(
        shots={
            '1': dict(loc=(-23.0, -79.0, 5.7), target=(0.0, 0.0, 29.0), lens=17),
            '2': dict(loc=(-108.0, -118.0, 92.0), target=(0.0, 8.0, 27.0), lens=29),
            '3': dict(loc=(0.0, -6.0, F + 5.4), target=(0.0, 18.0, F + 9.0), lens=15),
            '4': dict(loc=(-9.0, -24.0, COURT + 5.6), target=(2.0, -9.0, F + 10.0), lens=16),
            '9': dict(loc=(0.0, 0.0, 200.0), target=(0.0, 0.01, 0.0), lens=50, ortho=130),
        },
    )


# ================================================================================================ BUILD
INFO = build_A() if VARIANT == 'A' else build_B()

section('in_smugi')
for (p, d, w, L, cool) in BEAMS:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        # taper: narrow at the window, wider at the floor
        f = v.co.z + 0.5
        v.co.x *= w * (0.8 + 0.5 * f)
        v.co.y *= w * 0.45 * (0.8 + 0.5 * f)
        v.co.z *= L
    R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p + d * (L / 2)) @ R, verts=bm.verts)
    put_bm('smuga_blekit' if cool else 'smuga', bm)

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
TERRAIN = []
for m, vf in GEO.items():
    if m.startswith('teren_'):
        ob = make_obj('teren_' + m, m, vf)
        col_exp.objects.unlink(ob)
        col_ren.objects.link(ob)
        TERRAIN.append(ob)
        continue
    nm = ('%s__%s' % (m, RBX[m])) if m.startswith('dach_') else ('swiatynia_%s__%s' % (m, RBX[m]))
    ob = make_obj(nm, m, vf)
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris[ob.name] = n
    total += n
ALL = list(col_exp.objects)
inner = sum(v for k, v in SEC_TRIS.items() if k.startswith('in_'))
beam_z = [v.z for v in GEO.get('smuga', [[]])[0]]
if beam_z:
    print('BEAM min z', round(min(beam_z), 2), 'floor+14 =', FLOOR + 14)
print('TRIS total', total, 'interior(in_*)', inner)
print('SECTIONS', {k: v for k, v in sorted(SEC_TRIS.items(), key=lambda kv: -kv[1])})
for k, v in sorted(tris.items(), key=lambda kv: -kv[1]):
    print('  %-40s %6d' % (k, v))
print('SECMAT', sorted(SEC_MAT.items(), key=lambda kv: -kv[1])[:40])
print('OBJECTS', len(ALL))
print('LIGHTS_IN', len(LIGHTS_IN), 'LIGHTS_OUT', len(LIGHTS_OUT))
for L in LIGHTS_IN + LIGHTS_OUT:
    print('  LIGHT', tuple(round(c, 1) for c in L[0]), L[1:])
zs = [v.z for vf in GEO.values() for v in vf[0]]
print('Z range', round(min(zs), 1), round(max(zs), 1))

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
    sc.cycles.transparent_max_bounces = 6
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '2'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'Standard'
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

    def mesh_obj(name, bm, m):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        return link_ren(bpy.data.objects.new(name, me))

    # ---- far terrain around the plot: the city's lower streets in front, hills behind (render only)
    def far_z(x, y):
        cx, cy = clamp(x, PX0, PX1), clamp(y, PY0, PY1)
        base = ground_z(cx, cy)
        out = math.hypot(x - cx, y - cy)
        fall = smooth(out / 50.0)
        hill = max(0.0, fbm(Vector((x * 0.01, y * 0.01, 3.0)), 3)) * 22 + 4
        if y < PY0:
            base = 0.0
            hill *= smooth((abs(x) - 40) / 60)
        return base + hill * fall

    N, S = 70, 8.0
    bm = bmesh.new()
    gv = {}
    for i in range(N + 1):
        for j in range(N + 1):
            x, y = (i - N / 2) * S, (j - N / 2) * S - 10
            gv[i, j] = bm.verts.new((x, y, far_z(x, y) - 0.25))
    for i in range(N):
        for j in range(N):
            x, y = (i + 0.5 - N / 2) * S - 0, (j + 0.5 - N / 2) * S - 10
            if PX0 + 4 < x < PX1 - 4 and PY0 + 4 < y < PY1 - 4:
                continue
            bm.faces.new((gv[i, j], gv[i + 1, j], gv[i + 1, j + 1], gv[i, j + 1]))
    mesh_obj('far', bm, flat_mat('far', '#4A6B3F', 0.97))

    # ---- city context: simple houses on the lower streets (render only)
    wall_m = flat_mat('h_wall', '#CFC7B6', 0.9)
    beam_m = flat_mat('h_beam', '#3B2A1F', 0.9)
    roof_ms = [flat_mat('h_roof%d' % i, c, 0.85) for i, c in enumerate(('#343B47', '#4B3A35'))]
    win_m = flat_mat('h_win', '#FFB35C', 0.5, '#FFA846', 5.0)
    hrng = random.Random(5)

    def house(x, y, w, d, h, rot):
        z = far_z(x, y)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((w, d, h)), verts=bm.verts)
        bmesh.ops.transform(bm, matrix=xform((x, y, z + h / 2 - 1), (0, 0, rot)), verts=bm.verts)
        mesh_obj('hw', bm, wall_m)
        bm = bmesh.new()
        rh = w * 0.75
        vs = [bm.verts.new(v) for v in ((-w / 2 - 0.8, -d / 2 - 0.6, 0), (w / 2 + 0.8, -d / 2 - 0.6, 0), (0, -d / 2 - 0.6, rh),
                                        (-w / 2 - 0.8, d / 2 + 0.6, 0), (w / 2 + 0.8, d / 2 + 0.6, 0), (0, d / 2 + 0.6, rh))]
        for f in ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)):
            bm.faces.new([vs[i] for i in f])
        bmesh.ops.transform(bm, matrix=xform((x, y, z + h - 1), (0, 0, rot)), verts=bm.verts)
        mesh_obj('hr', bm, hrng.choice(roof_ms))
        for k in range(hrng.randint(1, 3)):
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=Vector((1.6, 0.2, 2.2)), verts=bm.verts)
            u = hrng.uniform(-w / 2 + 1.5, w / 2 - 1.5)
            bmesh.ops.transform(bm, matrix=xform((x, y, z), (0, 0, rot)) @ xform((u, -d / 2 - 0.05, hrng.choice((3.5, 9.0)))),
                                verts=bm.verts)
            mesh_obj('hwin', bm, win_m)

    for k in range(46):
        x = hrng.uniform(-150, 150)
        y = hrng.uniform(-170, 80)
        if PX0 - 8 < x < PX1 + 8 and y > PY0 - 6:
            continue
        if abs(x) < 16 and y < PY0:
            continue
        house(x, y, hrng.uniform(10, 16), hrng.uniform(9, 13), hrng.uniform(10, 17),
              hrng.choice((0, math.pi / 2, 0.15, -0.1)))

    # ---- pines and grass tufts (render only)
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]

    def pine(x, y, z, h):
        bm = bmesh.new()
        for k in range(3):
            r = h * (0.32 - k * 0.07)
            cz = z + h * (0.25 + k * 0.22)
            ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=r, radius2=0.05, depth=h * 0.4)
            bmesh.ops.translate(bm, vec=Vector((x, y, cz)), verts=ret['verts'])
        mesh_obj('pine', bm, rng.choice(pine_m))

    for _ in range(80):
        x, y = rng.uniform(-160, 160), rng.uniform(-40, 170)
        if PX0 - 4 < x < PX1 + 4 and y < PY1 + 4:
            continue
        pine(x, y, far_z(x, y) - 0.5, rng.uniform(10, 18))
    for (x, y) in ((-33, 30), (-30, 42), (33, 34), (29, 46), (-34, 6), (34, 10), (-22, 50), (20, 52)):
        pine(x, y, ground_z(x, y) - 0.3, rng.uniform(10, 14))
    grass_ms = [flat_mat('grass%d' % i, c, 0.9) for i, c in enumerate(('#557A45', '#6A8F52', '#3F6136'))]
    gbm = [bmesh.new() for _ in grass_ms]
    placed = 0
    tries = 0
    while placed < 1100 and tries < 20000:
        tries += 1
        x, y = rng.uniform(PX0, PX1), rng.uniform(PY0, PY1)
        if abs(x) < 31 and YW - 0.5 < y < PAVE_Y1 + 0.5:
            continue
        if in_build(x, y, 1.0):
            continue
        if abs(x) < STW + 2.0 and y > FL1_Y0 - 1:
            continue
        if abs(x) < STW + 3.5 and y < FL1_Y0:
            continue
        if noise.noise(Vector((x * 0.08, y * 0.08, 5.0))) < -0.3:
            continue
        placed += 1
        z = ground_z(x, y) - 0.1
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
        mesh_obj('grass', b, gm)

    # ---- distant snowy peaks (hazy blue)
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(11):
        a = math.radians(-75 + k * 15 + rng.uniform(-5, 5))
        d = rng.uniform(420, 560)
        x, y = d * math.sin(a), d * math.cos(a)
        h = rng.uniform(240, 400)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=7, radius1=h * 0.85, radius2=0.0, depth=h)
        for v in bm.verts:
            v.co += Vector((rng.uniform(-8, 8), rng.uniform(-8, 8), 0)) if v.co.z < 0 else Vector()
        bmesh.ops.translate(bm, vec=Vector((x, y, h / 2 - 30)), verts=bm.verts)
        mesh_obj('peak', bm, peak_m)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=h * 0.85 * 0.3 + 1, radius2=0.0, depth=h * 0.3)
        bmesh.ops.translate(bm, vec=Vector((x, y, h - 30 - h * 0.15 + 0.5)), verts=bm.verts)
        mesh_obj('snow', bm, snow_m)

    # ---- lights: the game lights (WPISY.md) + low weak dusk sun and sky fill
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

    # light shafts render as additive glow (Neon + transparency in game), not as grey glass
    for nm, col, st in (('smuga', '#FFC880', 0.035), ('smuga_blekit', '#88A8F0', 0.03)):
        mm = MATS[nm]
        nt = mm.node_tree
        for nd in list(nt.nodes):
            if nd.type != 'OUTPUT_MATERIAL':
                nt.nodes.remove(nd)
        outn = [nd for nd in nt.nodes if nd.type == 'OUTPUT_MATERIAL'][0]
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (*srgb(col), 1)
        em.inputs['Strength'].default_value = st
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        add = nt.nodes.new('ShaderNodeAddShader')
        nt.links.new(em.outputs[0], add.inputs[0])
        nt.links.new(tr.outputs[0], add.inputs[1])
        nt.links.new(add.outputs[0], outn.inputs['Surface'])
        try:
            mm.surface_render_method = 'BLENDED'
        except Exception:
            pass
    light('SUN', (0, 0, 60), 1.5, (1.0, 0.667, 0.47), rot=(math.radians(78), 0, math.radians(-52)))
    light('SUN', (0, 0, 60), 0.8, (0.55, 0.62, 0.85), rot=(math.radians(30), 0, math.radians(150)))
    gain = float(arg('--gain', '22'))
    gain_in = float(arg('--gain-in', '1.6'))
    for (p, rgb, rng_, br, note) in LIGHTS_OUT:
        light('POINT', p, br * rng_ * gain, tuple(c / 255 for c in rgb), 0.8)
    for (p, rgb, rng_, br, note) in LIGHTS_IN:
        light('POINT', p, br * rng_ * gain_in, tuple(c / 255 for c in rgb), 0.8)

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
        if ortho:
            cam_d.type = 'ORTHO'
            cam_d.ortho_scale = ortho
        else:
            cam_d.type = 'PERSP'
            cam_d.lens = lens
        cam_d.clip_end = 2000

    roofs = [o for o in ALL if o.name.startswith('dach_')]
    for s in RENDERS:
        sh = INFO['shots'][s]
        for o in roofs:
            o.hide_render = (s in INFO.get('inside_shots', ('3',)))
        aim(sh['loc'], sh['target'], sh['lens'], sh.get('ortho'))
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
