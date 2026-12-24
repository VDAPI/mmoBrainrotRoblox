"""Szyldy straganow (miasto.szyldy): four big carved signs over the market stalls of Vaelthorn.

Brief R14 #3: a purse of gold (Bogdan), a huge backpack (Hilda), scissors and a mirror (barber Bazyli), a silver fish
on a hook (Jagna). 4-6 studs, painted wood and gilding, readable from 30 studs, <= 1200 triangles per sign, NO gallows
(no single arm with a hanging thing): every sign stands on the ridge of the stall's canvas roof.

v1 "carved figures on a trestle": a low timber trestle (sill with saddle feet hugging the ridge, two posts, outward
    braces, a platform with a painted fascia, two little Neon lanterns standing on the platform ends) and on top a
    full 3D carved, painted figure held down by iron straps.
v2 "painted cut-out boards in a forged frame": a flat board sawn to the object's silhouette (gilt rim plate behind,
    painted plates in front) inside a round-topped wrought-iron frame with scrolls, held by two splayed iron legs
    with S-scroll brackets on a timber saddle.

1 Blender unit = 1 stud, Z up, sign front faces -Y. Pivot = bottom of the mount on the ridge apex (0, 0, 0): the
saddle feet follow the roof slope down to z = -0.46 at y = +-0.8 (roof pitch 1.6 / 2.8). Each sign is one parent
`city_stallsign_<key>_01` with meshes `szy_<key>_<material>__<RobloxMaterial>`, exported as its own GLB
`v<N>_<key>.glb` (Y up).

    python3 art/zespol/miasto/szyldy/build.py --variant 1|2 [--render 1,2,3,cells] [--samples 24] [--no-glb]
"""
import bpy, bmesh, sys, os, math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix, Euler, noise
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union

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
rng = random.Random(1400 + int(VAR))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
BUDGET = 1200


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


# STYL C palette (docs/wyglad/STYL.md); saturated only: gilding, the lantern glow, small red accents
mat('belki', 'Wood', '#3B2A1F', 0.82)            # dark timber of the mounts
mat('drewno', 'Wood', '#5C4433', 0.85)
mat('brud', 'Wood', '#2A211A', 0.95)             # soot / dirt band at the feet and under the platform
mat('farba_nieb', 'WoodPlanks', '#2F4652', 0.8)  # painted fascia / board ground (shutter blue)
mat('farba_gran', 'WoodPlanks', '#1E2A44', 0.8)  # navy (banner colour)
GOLD_RBX = 'Metal' if VAR == '3' else 'SmoothPlastic'    # v3: critic asked for Metal (reads as metal in Roblox)
mat('zloto', GOLD_RBX, '#C9A050', 0.35, 0.85)     # gilding
mat('zloto_ciemne', GOLD_RBX, '#8E6E34', 0.45, 0.8)
mat('zelazo', 'Metal', '#2C2D33', 0.5, 0.75)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('skora', 'SmoothPlastic', '#6E3B30', 0.75)   # painted red-brown leather (purse)
mat('skora_br', 'SmoothPlastic', '#5C4433', 0.78)  # brown leather (backpack)
mat('skora_ciemna', 'SmoothPlastic', '#3E2C22', 0.8)
mat('plotno', 'Fabric', '#A89A7C', 0.98)
mat('koc', 'Fabric', '#7A3A30', 0.95)            # bedroll (red-brown wool)
mat('koc_pas', 'Fabric', '#CFC7B6', 0.95)
mat('miedz', 'Metal', '#8A5A3C', 0.4, 0.9)
mat('srebro', 'SmoothPlastic', '#B4BCC4', 0.3, 0.75)
mat('srebro_ciemne', 'SmoothPlastic', '#7F8A94', 0.4, 0.7)
mat('grzbiet', 'SmoothPlastic', '#4E5E6A', 0.5, 0.4)
mat('lustro', 'SmoothPlastic', '#B9CAD8', 0.15, 0.35)
mat('stal', 'SmoothPlastic', '#4C535B', 0.35, 0.8)
mat('oko', 'SmoothPlastic', '#141414', 0.4)
mat('lina', 'Fabric', '#7A6A52', 0.95)
mat('kremowy', 'SmoothPlastic', '#CFC7B6', 0.8)  # painted highlights on boards
mat('farba_ciemna', 'WoodPlanks', '#1E2C34', 0.85)  # v3 fascia: shutter blue two tones darker, weathered
mat('zaciek', 'WoodPlanks', '#46545A', 0.95)        # v3 washed-out rain streaks running down the fascia
mat('grzbiet_jasny', 'SmoothPlastic', '#8794A0', 0.4, 0.55)  # v3 fish back: silver, two tones lighter than v1
mat('brzuch', 'SmoothPlastic', '#D9DEE2', 0.35, 0.4)        # v3 fish belly: pale
mat('lampa', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 4.0)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}            # (sign, material) -> [verts, faces]
CTX = [Matrix()]
GRP = ['misc']
LAMPS = {}          # sign -> [local positions of Neon lanterns] (render-only lights)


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


def box(m, loc, size, rot=(0, 0, 0), bottom=True, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=1, affect='EDGES', profile=0.5)
    if not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm, recalc=bottom and not bevel)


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


def cyl(m, loc, r1, depth, segs=8, r2=None, rot=(0, 0, 0), caps=True, scale=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r1,
                          radius2=r1 if r2 is None else max(r2, 0.0), depth=depth)
    if r2 is not None and r2 <= 1e-4:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    if scale:
        bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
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


def lathe(m, loc, prof, segs=8, cap0=True, cap1=True, a0=0.0, rot=(0, 0, 0), scale=None, lumpy=0.0):
    """prof: [(r, z)] bottom to top, revolved around local z at loc."""
    bm = bmesh.new()
    rings = []
    sd = rng.uniform(0, 100)
    for r, z in prof:
        ring = []
        for i in range(segs):
            a = a0 + 2 * math.pi * i / segs
            rr = r
            if lumpy and r > 1e-4:
                rr *= 1.0 + lumpy * noise.noise(Vector((math.cos(a) * 1.7 + sd, math.sin(a) * 1.7, z * 1.3)))
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((A[i], A[j], B[j], B[i]))
    if cap0 and prof[0][0] > 1e-4:
        bm.faces.new(rings[0][::-1])
    if cap1 and prof[-1][0] > 1e-4:
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    if scale:
        bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm, recalc=False)


def torus(m, loc, R, r, segs=12, rsegs=5, rot=(0, 0, 0), scale=(1, 1, 1)):
    """Ring in the local XY plane (R major, r minor); `scale` squashes the major circle (oval)."""
    verts, faces = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        c = Vector((R * math.cos(a) * scale[0], R * math.sin(a) * scale[1], 0))
        n = Vector((math.cos(a) * scale[1], math.sin(a) * scale[0], 0)).normalized()
        for k in range(rsegs):
            b = 2 * math.pi * k / rsegs
            verts.append(c + n * (r * math.cos(b)) + Vector((0, 0, r * math.sin(b))))
    for i in range(segs):
        for k in range(rsegs):
            i2, k2 = (i + 1) % segs, (k + 1) % rsegs
            faces.append([i * rsegs + k, i2 * rsegs + k, i2 * rsegs + k2, i * rsegs + k2])
    with frame(xform(loc, rot)):
        put(m, verts, faces)


def sweep(m, pts, r, segs=5, closed=False, caps=True, r_end=None):
    """Tube along a polyline (parallel-transport frames). r_end tapers the radius linearly."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tangents = []
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[i - 1]
        else:
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tangents.append(t.normalized())
    ref = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tangents[0].cross(ref).normalized()
    verts, faces = [], []
    for i in range(n):
        t = tangents[i]
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        rr = r if r_end is None else r + (r_end - r) * i / max(1, n - 1)
        for k in range(segs):
            a = 2 * math.pi * k / segs
            verts.append(pts[i] + nrm * (rr * math.cos(a)) + bi * (rr * math.sin(a)))
    rng_n = n if closed else n - 1
    for i in range(rng_n):
        i2 = (i + 1) % n
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append([i * segs + k, i * segs + k2, i2 * segs + k2, i2 * segs + k])
    if caps and not closed:
        faces.append(list(range(segs))[::-1])
        faces.append([(n - 1) * segs + k for k in range(segs)])
    put(m, verts, faces)


def plate(m, pts2d, thick, origin=(0, 0, 0), u=(1, 0, 0), v=(0, 0, 1), back=True):
    """Flat 2D outline (x, y) in the plane spanned by u, v at origin, extruded along u x v (both ways thick/2).
    Faces are triangulated with ear clipping so concave silhouettes stay correct. back=False drops the back face."""
    o, U, Vv = Vector(origin), Vector(u), Vector(v)
    Nn = U.cross(Vv).normalized()   # for u=X, v=Z this is -Y (towards the viewer)
    pg = Polygon(pts2d)
    if not pg.exterior.is_ccw:
        pts2d = pts2d[::-1]
    bm = bmesh.new()
    fr = [bm.verts.new(o + U * x + Vv * y + Nn * thick / 2) for x, y in pts2d]
    bk = [bm.verts.new(o + U * x + Vv * y - Nn * thick / 2) for x, y in pts2d]
    f1 = bm.faces.new(fr)
    faces = [f1]
    if back:
        faces.append(bm.faces.new(bk[::-1]))
    k = len(pts2d)
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new((fr[j], fr[i], bk[i], bk[j]))
    bm.normal_update()      # without face normals ear clipping cuts concave outlines wrong
    bmesh.ops.triangulate(bm, faces=faces, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    put_bm(m, bm, recalc=False)


def poly_pts(g, simplify=0.035):
    """Exterior coordinates of a shapely polygon (largest part), without the closing duplicate."""
    if g.geom_type == 'MultiPolygon':
        g = max(g.geoms, key=lambda p: p.area)
    g = g.simplify(simplify)
    return list(g.exterior.coords)[:-1]


def ellipse(cx, cy, rx, ry, n=16, a0=0.0):
    return [(cx + rx * math.cos(a0 + 2 * math.pi * i / n), cy + ry * math.sin(a0 + 2 * math.pi * i / n))
            for i in range(n)]


def jit(s=0.05):
    return Vector((rng.uniform(-s, s), rng.uniform(-s, s), rng.uniform(-s, s)))


# ------------------------------------------------------------------------------------------------ shared parts
SLOPE = 1.6 / 2.8      # pitch of the stall's canvas roof (rise / run)


def saddle(x, depth=1.6, w=0.36, top=0.3):
    """Timber saddle foot across the ridge (along Y) at x; its underside follows both roof slopes."""
    h = depth / 2
    zb = -h * SLOPE
    prof = [(-h, zb), (0.0, 0.0), (h, zb), (h, zb + 0.24), (0.0, top), (-h, zb + 0.24)]
    # profile in (y, z), extruded along x
    plate('belki', prof, w, origin=(x, 0, 0), u=(0, 1, 0), v=(0, 0, 1))
    plate('brud', [(p[0] * 1.02, p[1] - 0.02) for p in prof[:3]] + [(h * 1.02, zb + 0.08), (0, 0.06),
                                                                       (-h * 1.02, zb + 0.08)],
          w + 0.04, origin=(x, 0, 0), u=(0, 1, 0), v=(0, 0, 1))


def lantern(x, y, z, s=1.0):
    """Little standing lantern: plinth, 4 corner posts, Neon core, pyramid cap with a gilt knob (no hanging)."""
    box('metal', (x, y, z + 0.05 * s), (0.42 * s, 0.42 * s, 0.1 * s), bottom=False)
    box('lampa', (x, y, z + 0.32 * s), (0.28 * s, 0.28 * s, 0.44 * s), bottom=False)
    cyl('metal', (x, y, z + 0.66 * s), 0.3 * s, 0.24 * s, 4, r2=0.02, rot=(0, 0, math.pi / 4))
    box('zloto', (x, y, z + 0.8 * s), (0.1 * s, 0.1 * s, 0.1 * s), (0, 0, math.pi / 4), bottom=False)
    LAMPS.setdefault(GRP[0], []).append(Vector((x, y, z + 0.32 * s)))


# ================================================================================================ v1 trestle
PLAT_Z = 1.75          # top of the trestle platform (figures stand here)
PLAT_X = 2.15


def trestle(fascia_motif):
    """Sill on two saddle feet, two posts, outward braces, a platform plank with a painted fascia board in front."""
    for sx in (-1, 1):
        saddle(sx * 1.35)
    sill_z = 0.3
    beam('belki', (-1.9, 0, sill_z + 0.16), (1.9, 0, sill_z + 0.2), 0.34, 0.32)
    for sx in (-1, 1):
        x = sx * 1.35
        lean = Vector((sx * 0.03, rng.uniform(-0.03, 0.03), 0))
        beam('belki', (x, 0, sill_z + 0.3), Vector((x, 0, PLAT_Z - 0.28)) + lean, 0.34, 0.34)
        # outward brace (zastrzal) from the sill end to the platform underside: a firm triangle, nothing hangs
        beam('belki', (sx * 1.75, 0, sill_z + 0.34), (sx * (PLAT_X - 0.15), 0, PLAT_Z - 0.3), 0.2, 0.22,
             up=(0, -1, 0))
    # platform: two planks, slightly uneven
    for k, yy in enumerate((-0.33, 0.33)):
        dz = rng.uniform(-0.02, 0.02)
        box('drewno', (rng.uniform(-0.04, 0.04), yy, PLAT_Z - 0.12 + dz), (2 * PLAT_X, 0.64, 0.22),
            (0, rng.uniform(-0.01, 0.01), 0))
    box('brud', (0, 0, PLAT_Z - 0.25), (2 * PLAT_X - 0.1, 1.24, 0.04), bottom=True)   # soot under the plank
    # painted fascia under the front of the platform, gilt rim and a painted motif
    fy = -0.72
    box('farba_nieb', (0, fy, PLAT_Z - 0.48), (2 * PLAT_X - 0.3, 0.1, 0.62))
    for zz in (PLAT_Z - 0.2, PLAT_Z - 0.76):
        box('zloto', (0, fy - 0.06, zz), (2 * PLAT_X - 0.2, 0.06, 0.07), bottom=True)
    for sx in (-1, 1):
        box('zloto', (sx * (PLAT_X - 0.12), fy - 0.06, PLAT_Z - 0.48), (0.07, 0.06, 0.62), bottom=True)
    fascia_motif(fy - 0.09, PLAT_Z - 0.48)
    for sx in (-1, 1):
        lantern(sx * (PLAT_X - 0.32), -0.1, PLAT_Z)


def coin_row(fy, zc):
    """Fascia motif: a row of gilt coins."""
    for k in range(5):
        cyl('zloto', ((k - 2) * 0.62, fy, zc), 0.17, 0.05, 6, rot=(math.pi / 2, 0, 0))


def dots_row(fy, zc, m='kremowy'):
    for k in range(5):      # painted diamonds (lozenges)
        box(m, ((k - 2) * 0.66, fy + 0.02, zc), (0.17, 0.03, 0.17), (0, math.pi / 4, 0), bottom=True)


def wave_row(fy, zc):
    """Fascia motif for the fish stall: a gilt wave line."""
    pts = [((t - 5) * 0.36, fy, zc + 0.12 * math.sin(t * 2.0)) for t in range(11)]
    sweep('zloto', pts, 0.035, 3)


def strap(p0, p1, w=0.14):
    beam('zelazo', p0, p1, w, 0.04, up=(0, -1, 0))
    box('zloto', p0, (0.1, 0.1, 0.1), bottom=False)


def v1_purse():
    trestle(coin_row)
    z0 = PLAT_Z
    # bag body: lathe, flattened front-back, lumpy leather; cinched neck and a ruffled open top
    prof = [(0.25, 0.0), (1.0, 0.18), (1.42, 0.7), (1.52, 1.25), (1.36, 1.85), (0.92, 2.35), (0.56, 2.62),
            (0.52, 2.74), (0.8, 2.98), (1.02, 3.22), (0.95, 3.3)]
    lathe('skora', (0, 0.05, z0), prof, 10, cap0=True, cap1=False, scale=(1.0, 0.78, 1.0), lumpy=0.06)
    # inner rim (dark) so the opening reads
    lathe('skora_ciemna', (0, 0.05, z0), [(0.98, 3.28), (0.7, 3.05)], 10, cap0=False, cap1=True,
          scale=(1.0, 0.78, 1.0))
    # gilt drawstring around the neck and two tassels falling over the front
    torus('zloto', (0, 0.05, z0 + 2.66), 0.57, 0.08, 10, 3, scale=(1.0, 0.8, 1.0))
    for sx in (-1, 1):
        p0 = Vector((sx * 0.22, -0.42, z0 + 2.62))
        p1 = p0 + Vector((sx * 0.25, -0.22, -0.55))
        sweep('zloto', [p0, (p0 + p1) / 2 + Vector((0, -0.08, 0)), p1], 0.05, 3)
        cyl('zloto', tuple(p1 + Vector((0, 0, -0.14))), 0.11, 0.3, 6, r2=0.04)
    # coins heaped in the mouth of the bag, spilling over the rim
    for k in range(6):
        a = k * 1.05 + rng.uniform(-0.3, 0.3)
        rr = 0.12 + 0.4 * (k % 2)
        cyl('zloto', (rr * math.cos(a), 0.05 + rr * math.sin(a) * 0.7, z0 + 3.12 + rng.uniform(0, 0.28)), 0.26, 0.08,
            6, rot=(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0))
    cyl('zloto', (0.75, -0.55, z0 + 3.05), 0.24, 0.07, 6, rot=(1.1, 0.3, 0))       # spilling coin on the rim
    # big embossed coin badge on the front of the bag
    cyl('zloto', (0, -1.16, z0 + 1.25), 0.5, 0.12, 10, rot=(math.pi / 2, 0, 0))
    torus('zloto_ciemne', (0, -1.23, z0 + 1.25), 0.36, 0.05, 10, 3, rot=(math.pi / 2, 0, 0))
    box('zloto_ciemne', (0, -1.24, z0 + 1.25), (0.12, 0.04, 0.42), bottom=True)   # mint mark: a single bar
    cyl('zloto', (0, 1.24, z0 + 1.25), 0.5, 0.12, 10, rot=(math.pi / 2, 0, 0))     # same badge on the back
    # seams (darker) at the sides
    for sx in (-1, 1):
        sweep('skora_ciemna', [(sx * 1.43, 0.05, z0 + 0.6), (sx * 1.53, 0.05, z0 + 1.25),
                               (sx * 1.37, 0.05, z0 + 1.9)], 0.05, 4)
    # coins fallen onto the platform
    for x, y in ((-1.2, -0.4), (1.15, -0.45)):
        cyl('zloto', (x, y, z0 + 0.04), 0.24, 0.07, 6, rot=(0, 0, 0))
    # iron straps holding the figure down to the platform (left + right)
    for sx in (-1, 1):
        strap((sx * 1.62, -0.05, z0 + 0.06), (sx * 1.44, -0.05, z0 + 0.62))


def v1_backpack():
    trestle(dots_row)
    backpack_figure(PLAT_Z)


def backpack_figure(z0):
    # main bag: rounded block
    box('skora_br', (0, 0.1, z0 + 1.3), (2.7, 1.5, 2.6), bevel=0.28)
    # top flap over the front, darker, with two vertical straps and gilt buckles
    box('skora_ciemna', (0, -0.15, z0 + 2.45), (2.85, 1.25, 0.45), (0.12, 0, 0), bevel=0.15)
    box('skora_ciemna', (0, -0.68, z0 + 2.0), (2.8, 0.14, 1.0), (0.05, 0, 0), bevel=0.05)
    box('skora_ciemna', (0, -0.74, z0 + 1.75), (0.3, 0.08, 1.2), bottom=True)
    box('zloto', (0, -0.82, z0 + 1.5), (0.44, 0.06, 0.36), bottom=True)
    box('skora_br', (0, -0.86, z0 + 1.5), (0.22, 0.04, 0.18), bottom=True)
    # front pocket
    box('skora_br', (0, -0.78, z0 + 0.62), (1.5, 0.5, 0.95), bevel=0.12)
    box('skora_ciemna', (0, -1.0, z0 + 0.98), (1.56, 0.12, 0.34), bevel=0.04)
    for sx in (-1, 1):      # pocket closed by two side tabs (low, wide apart: no "face")
        box('skora_ciemna', (sx * 0.6, -1.06, z0 + 0.72), (0.16, 0.06, 0.5), bottom=True)
    # bedroll on top, with two leather bands
    cyl('koc', (0, 0.1, z0 + 2.95), 0.55, 3.1, 10, rot=(0, math.pi / 2, 0))
    for sx in (-1, 1):
        cyl('koc_pas', (sx * 1.56, 0.1, z0 + 2.95), 0.4, 0.04, 10, rot=(0, math.pi / 2, 0), caps=True)
        torus('skora_ciemna', (sx * 0.95, 0.1, z0 + 2.95), 0.57, 0.06, 10, 4, rot=(0, math.pi / 2, 0))
    # side pockets / rolled cloth and a copper mug tied on the right
    box('skora_br', (-1.45, 0.1, z0 + 1.0), (0.4, 1.0, 1.2), bevel=0.1)
    lathe('miedz', (1.6, -0.05, z0 + 0.9), [(0.26, 0), (0.3, 0.55), (0.32, 0.6)], 8, cap0=True, cap1=False)
    torus('miedz', (1.92, -0.05, z0 + 1.2), 0.14, 0.04, 8, 4, rot=(math.pi / 2, 0, 0))
    # bottom straps to the platform
    for sx in (-1, 1):
        strap((sx * 1.75, 0.6, z0 + 0.06), (sx * 1.42, 0.6, z0 + 0.5))


def v1_barber():
    trestle(dots_row)
    z0 = PLAT_Z
    MX = -0.72                      # mirror on the left, scissors standing on the right (no overlap)
    mz = z0 + 2.3
    sz = 0.88                       # mirror scale
    # hand mirror standing on its handle in a gilt socket
    lathe('zloto_ciemne', (MX, 0.2, z0), [(0.4, 0.0), (0.32, 0.2), (0.16, 0.3)], 8, cap0=False, cap1=True)
    lathe('drewno', (MX, 0.2, z0 + 0.25), [(0.13, 0.0), (0.16, 0.3), (0.12, 0.5), (0.15, 0.58), (0.18, 0.72)], 8)
    torus('zloto', (MX, 0.2, mz), 1.18 * sz, 0.15, 16, 4, rot=(math.pi / 2, 0, 0), scale=(1.0, 1.28, 1.0))
    cyl('lustro', (MX, 0.2, mz), 1.12 * sz, 0.08, 16, rot=(math.pi / 2, 0, 0), scale=(1.0, 1.28, 1.0))
    cyl('farba_gran', (MX, 0.28, mz), 1.14 * sz, 0.06, 16, rot=(math.pi / 2, 0, 0), scale=(1.0, 1.28, 1.0))
    # gilt crest on top of the mirror: three knobs
    for dx, r in ((-0.38, 0.1), (0.0, 0.17), (0.38, 0.1)):
        sphere('zloto', (MX + dx, 0.2, mz + 1.5 * sz - abs(dx) * 0.3 + r * 0.5), r, 0)
    # a pale highlight streak on the glass (two parallel strokes, not crossing)
    for dx in (-0.5, -0.27):
        beam('kremowy', (MX + dx, 0.14, mz + 0.2 + dx), (MX + dx + 0.28, 0.14, mz + 0.82 + dx), 0.07, 0.02,
             up=(0, -1, 0))
    # big scissors standing upright on the right: blades only slightly open (about 22 deg), finger rings below,
    # resting in a carved wooden block
    sc_c = Vector((1.2, -0.15, z0 + 1.65))
    ang = math.radians(84)          # axis of the closed scissors from horizontal
    opn = math.radians(11)
    for sgn in (-1, 1):
        a = ang + sgn * opn
        d = Vector((math.cos(a), 0, math.sin(a)))
        n = Vector((-math.sin(a), 0, math.cos(a)))
        L = 2.0
        bl = [(0.0, -0.15 * sgn), (L * 0.5, -0.22 * sgn), (L, 0.0), (L * 0.6, 0.07 * sgn), (0.0, 0.1 * sgn)]
        yoff = -0.05 * sgn
        plate('stal', bl, 0.08, origin=sc_c + Vector((0, yoff, 0)), u=d, v=n)
        p_ring = sc_c - d * 0.85 - n * (0.26 * sgn)
        beam('stal', sc_c + Vector((0, yoff, 0)), p_ring + d * 0.28 + Vector((0, yoff, 0)), 0.13, 0.08, up=(0, -1, 0))
        torus('zloto', tuple(p_ring + Vector((0, yoff, 0))), 0.3, 0.09, 8, 3, rot=(math.pi / 2, 0, 0))
    cyl('zloto', tuple(sc_c + Vector((0, -0.12, 0))), 0.11, 0.08, 8, rot=(math.pi / 2, 0, 0))
    box('drewno', (1.2, -0.15, z0 + 0.25), (1.1, 0.5, 0.5), bevel=0.06)
    box('farba_nieb', (1.2, -0.41, z0 + 0.25), (0.8, 0.04, 0.26), bottom=True)
    # straps for the mirror socket and the block
    for sx in (-1, 1):
        strap((MX + sx * 0.6, 0.2, z0 + 0.06), (MX + sx * 0.36, 0.2, z0 + 0.12))
    strap((1.2, 0.3, z0 + 0.06), (1.2, 0.12, z0 + 0.45))


def fish_body(m_belly, m_back, ctrl, length_pts=13, segs=10, thick=0.44):
    """Fish body lofted along a quadratic bezier in the XZ plane (tail -> mouth), flattened along Y.
    Returns centreline points, tangents and outward normals (the back side)."""
    P0, P1, P2 = [Vector(p) for p in ctrl]
    prof = [0.13, 0.2, 0.32, 0.45, 0.56, 0.62, 0.64, 0.62, 0.57, 0.48, 0.37, 0.24, 0.08]
    C, T, N = [], [], []
    for i in range(length_pts):
        t = i / (length_pts - 1)
        c = (1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2
        d = (2 * (1 - t) * (P1 - P0) + 2 * t * (P2 - P1)).normalized()
        n = Vector((-d.z, 0, d.x))            # left of the travel direction in XZ = upward side
        C.append(c), T.append(d), N.append(n)
    verts = []
    for i in range(length_pts):
        r = prof[i]
        for k in range(segs):
            a = 2 * math.pi * k / segs
            # belly slightly fuller than the back
            rz = r * (1.0 if math.cos(a) > 0 else 1.08)
            verts.append(C[i] + N[i] * (rz * math.cos(a)) + Vector((0, 1, 0)) * (r * thick * math.sin(a)))
    back, belly = [], []
    for i in range(length_pts - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            f = [i * segs + k, (i + 1) * segs + k, (i + 1) * segs + k2, i * segs + k2]
            ca = math.cos(2 * math.pi * (k + 0.5) / segs)
            (back if ca > 0.45 else belly).append(f)
    tail_cap = [list(range(segs))]
    head_cap = [[(length_pts - 1) * segs + k for k in range(segs)][::-1]]
    put(m_back, verts, back)
    put(m_belly, verts, belly + tail_cap + head_cap)
    return C, T, N, prof


def v1_fish():
    trestle(wave_row)
    z0 = PLAT_Z
    # carved painted waves on the platform: the fish leaps out of them (no post, no arm)
    wave = [(-2.05, 0.0), (0.75, 0.0), (0.6, 0.3), (0.2, 0.55), (-0.25, 0.92), (-0.7, 1.18), (-1.12, 1.12),
            (-1.25, 0.9), (-1.0, 0.78), (-0.82, 0.86), (-0.78, 0.66), (-1.2, 0.55), (-1.75, 0.42)]
    plate('farba_nieb', wave, 0.5, origin=(0.05, 0.2, z0), u=(1, 0, 0), v=(0, 0, 1))
    crest = [(-1.12, 1.12), (-0.7, 1.18), (-0.25, 0.92), (0.2, 0.55), (0.6, 0.3), (0.5, 0.25), (0.12, 0.47),
             (-0.3, 0.8), (-0.72, 1.04), (-1.02, 1.0)]
    plate('kremowy', crest, 0.56, origin=(0.05, 0.2, z0), u=(1, 0, 0), v=(0, 0, 1))
    wave2 = [(-0.6, 0.0), (1.95, 0.0), (1.6, 0.3), (1.15, 0.52), (0.7, 0.62), (0.45, 0.5), (0.62, 0.38), (0.25, 0.3)]
    plate('farba_gran', wave2, 0.4, origin=(0.0, -0.3, z0), u=(1, 0, 0), v=(0, 0, 1))
    ctrl = [(-1.6, 0.0, z0 + 1.05), (-0.45, 0.0, z0 + 3.4), (1.55, 0.0, z0 + 2.55)]
    C, T, N, prof = fish_body('srebro', 'grzbiet', ctrl)
    # forked tail fin at the tail end (dipping into the wave)
    c0, t0, n0 = C[0], T[0], N[0]
    tail = [(0.1, 0.0), (-0.7, 0.72), (-0.95, 0.68), (-0.55, 0.05), (-0.95, -0.62), (-0.7, -0.68)]
    plate('srebro_ciemne', [(x + 0.05, y) for x, y in tail], 0.08, origin=c0, u=t0, v=n0)
    # dorsal fin on the back, anal fin under the belly, pectoral fin on the side
    i = 6
    dors = [(-0.75, 0.0), (0.55, 0.0), (0.05, 0.62), (-0.55, 0.5)]
    plate('srebro_ciemne', dors, 0.07, origin=C[i] + N[i] * 0.55, u=T[i], v=N[i])
    i = 4
    anal = [(-0.4, 0.0), (0.35, 0.0), (-0.3, -0.42)]
    plate('srebro_ciemne', anal, 0.07, origin=C[i] - N[i] * 0.6, u=T[i], v=N[i])
    i = 9
    pect = [(0.0, 0.0), (-0.65, 0.12), (-0.55, -0.22)]
    plate('srebro_ciemne', pect, 0.05, origin=C[i] - N[i] * 0.12 + Vector((0, -0.3, 0)), u=T[i], v=N[i])
    # gill line, eye (gilt ring + dark pupil) on the front side
    i = 10
    gill = [C[i] + N[i] * (0.4 * math.cos(a)) + T[i] * (0.12 * math.sin(a) - 0.05) + Vector((0, -0.21, 0))
            for a in (-1.2, -0.6, 0.0, 0.6, 1.2)]
    sweep('srebro_ciemne', gill, 0.035, 4)
    eye = C[11] + N[11] * 0.1 + T[11] * 0.05 + Vector((0, -0.15, 0))
    torus('zloto', tuple(eye), 0.12, 0.04, 8, 3, rot=(math.pi / 2, 0, 0))
    sphere('oko', tuple(eye + Vector((0, -0.02, 0))), 0.1, 1)
    # scale rows: two gilt stripes along the flank, parallel to the body (no crossings)
    for off in (0.1, -0.22):
        pts = [C[i] + N[i] * off + Vector((0, -0.62 * prof[i] * 0.44 - 0.02, 0)) for i in range(3, 10)]
        sweep('zloto_ciemne', pts, 0.03, 4)
    # gilt hook caught in the jaw: the bend sits under the chin, the short shank and its eye point forward; the line
    # runs from the eye DOWN to an iron ring on the platform (the fish is being pulled in, nothing hangs)
    mouth = C[-1] + T[-1] * 0.02
    hook = [mouth + Vector((-0.08, -0.05, 0.02)), mouth + Vector((-0.02, -0.05, -0.32)),
            mouth + Vector((0.22, -0.05, -0.36)), mouth + Vector((0.34, -0.05, -0.12)),
            mouth + Vector((0.4, -0.05, 0.12))]
    sweep('zloto', hook, 0.065, 5)
    cyl('zloto', tuple(hook[0] + Vector((0.0, 0, 0.08))), 0.08, 0.2, 5, r2=0.0)
    eye_h = hook[-1] + Vector((0.04, 0, 0.1))
    torus('zloto', tuple(eye_h), 0.1, 0.04, 6, 3, rot=(math.pi / 2, 0, 0))
    ring = Vector((1.75, -0.35, z0 + 0.12))
    torus('zelazo', tuple(ring), 0.12, 0.045, 6, 3, rot=(0, math.pi / 2, 0))
    line = [eye_h + Vector((0.08, 0, 0.0)), eye_h + Vector((0.2, -0.15, -0.8)), ring + Vector((0, 0, 0.12))]
    sweep('lina', line, 0.03, 4)
    # iron straps hold the wave to the platform
    for sx in (-1, 1):
        strap((sx * 1.95, 0.25, z0 + 0.05), (sx * 1.6, 0.25, z0 + 0.3))


# ================================================================================================ v3 (v1 reworked)
# Critic notes on v1: the purse read as a jug, the fish leaping from a wave + gilt wire looked like a gallows, the
# scissors were too small and the set was unevenly scaled. v3: lower trestle (budget goes to the figures), every
# figure 4.5-5 studs tall above the platform, darker weathered fascia with rain streaks, gilding as Metal.
P3_Z = 1.3             # platform top (lower trestle than v1)
P3_D = 0.8             # half depth of the platform


def trestle3(fascia_motif, px):
    """v1 trestle, lower and wider per sign: saddle feet, two posts, outward braces, platform, dark fascia."""
    sx_feet = px - 0.85
    for sx in (-1, 1):
        saddle(sx * sx_feet, depth=1.7)
    sill_z = 0.3
    beam('belki', (-(sx_feet + 0.45), 0, sill_z + 0.14), (sx_feet + 0.45, 0, sill_z + 0.18), 0.34, 0.3)
    for sx in (-1, 1):
        x = sx * sx_feet
        lean = Vector((sx * 0.03, rng.uniform(-0.03, 0.03), 0))
        beam('belki', (x, 0, sill_z + 0.28), Vector((x, 0, P3_Z - 0.26)) + lean, 0.34, 0.34)
        beam('belki', (sx * (sx_feet + 0.38), 0, sill_z + 0.3), (sx * (px - 0.12), 0, P3_Z - 0.28), 0.2, 0.22,
             up=(0, -1, 0))
    for yy in (-P3_D / 2, P3_D / 2):
        dz = rng.uniform(-0.02, 0.02)
        box('drewno', (rng.uniform(-0.04, 0.04), yy, P3_Z - 0.11 + dz), (2 * px, P3_D - 0.02, 0.2),
            (0, rng.uniform(-0.01, 0.01), 0))
    box('brud', (0, 0, P3_Z - 0.23), (2 * px - 0.1, 2 * P3_D - 0.06, 0.04), bottom=True)
    # dark painted fascia with gilt rim, motif, rain streaks dripping from the top rim and a sooty bottom band
    fy = -P3_D - 0.06
    fz, fh = P3_Z - 0.42, 0.56
    box('farba_ciemna', (0, fy, fz), (2 * px - 0.3, 0.1, fh))
    for zz in (fz + fh / 2 + 0.03, fz - fh / 2 + 0.01):
        box('zloto', (0, fy - 0.06, zz), (2 * px - 0.2, 0.06, 0.07), bottom=True)
    for sx in (-1, 1):
        box('zloto', (sx * (px - 0.12), fy - 0.06, fz), (0.07, 0.06, fh), bottom=True)
    fascia_motif(fy - 0.09, fz)
    yd = fy - 0.056        # single-sided quads just in front of the paint (2 tris each)
    x = -px + 0.3
    while x < px - 0.3:
        L, w = rng.uniform(0.14, 0.4), rng.uniform(0.05, 0.09)
        zt = fz + fh / 2 - 0.02
        put('zaciek', [(x - w / 2, yd, zt), (x + w / 2, yd, zt), (x + w * 0.2, yd, zt - L), (x - w * 0.2, yd, zt - L)],
            [[0, 3, 2, 1]])
        x += rng.uniform(0.3, 0.55)
    zb = fz - fh / 2 + 0.03
    put('zaciek', [(-px + 0.2, yd, zb), (px - 0.2, yd, zb), (px - 0.2, yd, zb + 0.12), (-px + 0.2, yd, zb + 0.12)],
        [[0, 3, 2, 1]])
    for sx in (-1, 1):
        lantern(sx * (px - 0.32), 0.05, P3_Z, 0.95)


def loft(m, loc, rings, segs, cap0=True, cap1=False, m_inner=None):
    """Rings (z, rx, ry, pleat_amp, pleat_n, dx) around local z; pleats ripple the radius like gathered cloth."""
    verts, faces = [], []
    sd = rng.uniform(0, 100)
    for ring in rings:
        z, rx, ry, amp, pn, dx = ring[:6]
        zamp = ring[6] if len(ring) > 6 else 0.0     # wavy rim (frill edge)
        for i in range(segs):
            a = 2 * math.pi * i / segs
            k = 1.0 + amp * math.cos(pn * a) + 0.06 * noise.noise(Vector((math.cos(a) * 2 + sd, math.sin(a) * 2, z)))
            verts.append((dx + rx * k * math.cos(a), ry * k * math.sin(a), z + zamp * math.cos(pn * a)))
    n = len(rings)
    for r in range(n - 1):
        for i in range(segs):
            j = (i + 1) % segs
            faces.append([r * segs + i, r * segs + j, (r + 1) * segs + j, (r + 1) * segs + i])
    if cap0:
        faces.append(list(range(segs))[::-1])
    with frame(xform(loc)):
        put(m, verts, faces)
        if cap1:
            put(m_inner or m, verts, [[(n - 1) * segs + i for i in range(segs)]])


def coin(c, r=0.3, rot=(0, 0, 0), t=0.09):
    cyl('zloto', tuple(c), r, t, 7, rot=rot)


def v3_purse():
    px = 2.55
    trestle3(coin_row, px)
    z0 = P3_Z
    FY = 0.74               # front-back flattening
    # sack: flat sagging bottom (widest low down), shoulders, neck ~40% narrower than the body, gathered frill above
    # the tie; pleats grow towards the neck
    rings = [(0.0, 1.4, 1.4 * FY, 0.0, 6, 0.0), (0.1, 1.8, 1.8 * FY, 0.0, 6, 0.0),
             (0.36, 1.92, 1.92 * FY, 0.03, 7, 0.02), (0.9, 1.8, 1.8 * FY, 0.03, 7, 0.04),
             (1.5, 1.56, 1.56 * 0.76, 0.05, 7, 0.06), (2.05, 1.28, 1.28 * 0.8, 0.08, 7, 0.08),
             (2.55, 1.1, 1.1 * 0.86, 0.1, 7, 0.1), (2.92, 1.03, 1.03 * 0.9, 0.08, 7, 0.1),   # neck (tie here)
             (3.18, 1.14, 1.14 * 0.9, 0.16, 7, 0.1), (3.5, 1.34, 1.34 * 0.88, 0.22, 7, 0.12, 0.06),
             (3.72, 1.4, 1.4 * 0.88, 0.26, 7, 0.14, 0.12)]
    with frame(xform((0, 0.05, z0), (0, 0.07, 0)) @ Matrix.Diagonal((1, 1, 1.16, 1))):
        loft('skora', (0, 0, 0), rings, 12, cap0=True)
        # inside of the frill (dark) and a heap of gold in the mouth
        loft('skora_ciemna', (0, 0, 0), [(3.7, 1.32, 1.32 * 0.86, 0.26, 7, 0.14, 0.12),
                                         (3.45, 0.98, 0.84, 0.12, 7, 0.12)], 12, cap0=False, cap1=True)
        sphere('zloto', (0.12, 0, 3.66), 1.0, 1, scale=(1.05, 0.74, 0.52))
        # gilt cord tied round the neck, a knot in front and two tassels hanging over the belly
        torus('zloto', (0.1, 0, 2.92), 1.07, 0.08, 12, 3, scale=(1.0, 0.9, 1.0))
        kn = Vector((-0.1, -0.98, 2.9))
        sphere('zloto', tuple(kn), 0.13, 0)
        for sx in (-1, 1):
            p1 = kn + Vector((sx * 0.38, -0.2, -0.75))
            sweep('zloto', [kn, kn + Vector((sx * 0.18, -0.14, -0.35)), p1], 0.05, 3)
            cyl('zloto', tuple(p1 + Vector((0, 0, -0.18))), 0.12, 0.36, 6, r2=0.04)
            box('zloto_ciemne', tuple(p1 + Vector((0, 0, -0.03))), (0.16, 0.16, 0.06), bottom=False)
        # coins pouring out over the right lip, down the flank, onto the plank (7 coins)
        coin((1.42, -0.35, 3.85), rot=(0.4, -1.0, 0.2))              # tipping over the lip
        coin((1.3, -0.5, 3.15), rot=(0.9, -1.2, 0.0))                # sliding down the frill
        coin((1.05, -0.8, 2.3), rot=(1.2, -0.6, 0.3))                # on the shoulder, front
    # on the plank (world frame of the sign): flat, one standing on edge, one leaning
    coin((2.12, -0.3, z0 + 0.05))
    coin((2.2, 0.28, z0 + 0.05), rot=(0, 0, 0.5))
    coin((2.05, 0.0, z0 + 0.16), rot=(0.0, 0.35, 0.0))
    coin((1.85, -0.62, z0 + 0.3), rot=(math.pi / 2, 0, 0.5))
    # side seams and iron straps holding the sack down
    for sx in (-1, 1):
        strap((sx * 1.98, -0.05, z0 + 0.06), (sx * 1.8, -0.05, z0 + 0.5))


def v3_backpack():
    px = 2.5
    trestle3(dots_row, px)
    z0 = P3_Z
    with frame(xform((0, 0, z0)) @ Matrix.Scale(1.27, 4) @ xform((0, 0, -z0))):
        backpack_figure(z0)


def v3_barber():
    px = 2.55
    trestle3(dots_row, px)
    z0 = P3_Z
    MX, MY = -1.0, 0.1              # mirror on the left
    sz = 1.1
    mz = z0 + 2.72
    lathe('zloto_ciemne', (MX, MY, z0), [(0.42, 0.0), (0.34, 0.2), (0.17, 0.32)], 8, cap0=False, cap1=True)
    lathe('drewno', (MX, MY, z0 + 0.27), [(0.14, 0.0), (0.17, 0.32), (0.13, 0.55), (0.16, 0.64), (0.2, 0.9)], 8)
    torus('zloto', (MX, MY, mz), 1.18 * sz, 0.16, 16, 4, rot=(math.pi / 2, 0, 0), scale=(1.0, 1.28, 1.0))
    cyl('lustro', (MX, MY, mz), 1.12 * sz, 0.08, 16, rot=(math.pi / 2, 0, 0), scale=(1.0, 1.28, 1.0))
    cyl('farba_gran', (MX, MY + 0.08, mz), 1.14 * sz, 0.06, 16, rot=(math.pi / 2, 0, 0), scale=(1.0, 1.28, 1.0))
    for dx, r in ((-0.42, 0.11), (0.0, 0.19), (0.42, 0.11)):
        sphere('zloto', (MX + dx, MY, mz + 1.5 * sz - abs(dx) * 0.3 + r * 0.5), r, 0)
    for dx in (-0.55, -0.3):        # two parallel highlight strokes on the glass (never crossing)
        beam('kremowy', (MX + dx, MY - 0.06, mz + 0.2 + dx), (MX + dx + 0.3, MY - 0.06, mz + 0.9 + dx), 0.08, 0.02,
             up=(0, -1, 0))
    mirror_top = mz + 1.5 * sz + 0.19 * 1.5
    # scissors standing upright beside the mirror (same plane, not behind it), as tall as the mirror, blades closed
    # (6 deg total): the two blades lie on each other as one spike, the shanks fan out below the rivet to the rings
    SX = 1.45
    piv = Vector((SX, -0.05, z0 + 2.05))
    L = mirror_top - piv.z - 0.05
    opn = math.radians(3)
    for sgn in (-1, 1):
        a = math.pi / 2 + sgn * opn
        d = Vector((math.cos(a), 0, math.sin(a)))
        n = Vector((-math.sin(a), 0, math.cos(a)))
        bl = [(-0.12, -0.24 * sgn), (L * 0.42, -0.32 * sgn), (L, -0.02 * sgn), (L * 0.6, 0.08 * sgn),
              (-0.12, 0.12 * sgn)]
        yoff = -0.05 * sgn
        plate('srebro', bl, 0.08, origin=piv + Vector((0, yoff, 0)), u=d, v=n)
        # cutting edge highlight along the blade back (thin bright line, parallel, no crossing)
        p_ring = piv + Vector((sgn * 0.46, 0, -1.25))
        beam('stal', piv + Vector((0, yoff, 0)), p_ring + Vector((-sgn * 0.08, yoff, 0.32)), 0.16, 0.08,
             up=(0, -1, 0))
        torus('zloto', tuple(p_ring + Vector((0, yoff, 0))), 0.38, 0.11, 10, 3, rot=(math.pi / 2, 0, 0),
              scale=(0.9, 1.1, 1.0))
    cyl('zloto', tuple(piv + Vector((0, -0.13, 0))), 0.14, 0.08, 8, rot=(math.pi / 2, 0, 0))
    # carved block holding the scissors' rings
    box('drewno', (SX, -0.05, z0 + 0.22), (1.5, 0.6, 0.44), bevel=0.06)
    box('farba_nieb', (SX, -0.36, z0 + 0.22), (1.1, 0.04, 0.22), bottom=True)
    for sx in (-1, 1):
        strap((MX + sx * 0.62, MY, z0 + 0.06), (MX + sx * 0.38, MY, z0 + 0.14))
    strap((SX, 0.4, z0 + 0.06), (SX, 0.25, z0 + 0.4))


def v3_fish():
    px = 3.05
    trestle3(dots_row, px)
    z0 = P3_Z
    # rigid frame on the platform: two posts, a crossbar on top, knee braces in the upper corners, gilt finials
    PX, TOP = 2.75, z0 + 4.55
    for sx in (-1, 1):
        x = sx * PX
        box('belki', (x, 0, z0 + 0.06), (0.6, 0.6, 0.12), bottom=False)
        beam('belki', (x, 0, z0 + 0.1), (x + sx * 0.02, 0, TOP + 0.1), 0.26, 0.26)
        beam('belki', (x - sx * 0.1, 0, TOP - 0.95), (x - sx * 0.85, 0, TOP - 0.15), 0.16, 0.18, up=(0, -1, 0))
        sphere('zloto', (x + sx * 0.02, 0, TOP + 0.26), 0.17, 1)
    beam('belki', (-PX - 0.28, 0, TOP - 0.02), (PX + 0.28, 0, TOP + 0.04), 0.26, 0.3)
    beam('belki', (-PX, 0, z0 + 0.95), (PX, 0, z0 + 0.92), 0.2, 0.2)     # low rail: a closed rectangle frame
    # horizontal fish ~5 studs, head right, slight life in the tail
    zc = z0 + 2.8
    ctrl = [(-1.5, 0.0, zc + 0.22), (0.1, 0.0, zc - 0.1), (2.15, 0.0, zc + 0.02)]
    P0, P1, P2 = [Vector(p) for p in ctrl]
    prof = [0.14, 0.24, 0.38, 0.52, 0.64, 0.71, 0.73, 0.71, 0.66, 0.57, 0.45, 0.3, 0.1]
    C, T, N = [], [], []
    npts, segs, thick = len(prof), 10, 0.42
    for i in range(npts):
        t = i / (npts - 1)
        c = (1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2
        d = (2 * (1 - t) * (P1 - P0) + 2 * t * (P2 - P1)).normalized()
        C.append(c), T.append(d), N.append(Vector((-d.z, 0, d.x)))
    verts = []
    for i in range(npts):
        r = prof[i]
        for k in range(segs):
            a = 2 * math.pi * k / segs
            rz = r * (1.0 if math.cos(a) > 0 else 1.1)
            verts.append(C[i] + N[i] * (rz * math.cos(a)) + Vector((0, 1, 0)) * (r * thick * math.sin(a)))
    back, belly = [], []
    for i in range(npts - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            f = [i * segs + k, (i + 1) * segs + k, (i + 1) * segs + k2, i * segs + k2]
            (back if math.cos(2 * math.pi * (k + 0.5) / segs) > 0.1 else belly).append(f)
    put('grzbiet_jasny', verts, back)
    put('brzuch', verts, belly + [list(range(segs))] + [[(npts - 1) * segs + k for k in range(segs)][::-1]])
    # forked tail, dorsal fin, anal fin, pectoral fin (darker silver)
    c0, t0, n0 = C[0], T[0], N[0]
    tail = [(0.15, 0.0), (-0.75, 0.82), (-1.0, 0.74), (-0.55, 0.04), (-1.0, -0.7), (-0.75, -0.78)]
    plate('srebro_ciemne', tail, 0.08, origin=c0, u=t0, v=n0)
    i = 6
    plate('srebro_ciemne', [(-0.85, 0.0), (0.6, 0.0), (0.0, 0.62), (-0.6, 0.5)], 0.07, origin=C[i] + N[i] * 0.62,
          u=T[i], v=N[i])
    i = 3
    plate('srebro_ciemne', [(-0.4, 0.0), (0.4, 0.0), (-0.3, -0.42)], 0.07, origin=C[i] - N[i] * 0.5, u=T[i],
          v=N[i])
    i = 9
    plate('srebro_ciemne', [(0.0, 0.0), (-0.7, 0.12), (-0.6, -0.24)], 0.05,
          origin=C[i] - N[i] * 0.15 + Vector((0, -0.29, 0)), u=T[i], v=N[i])
    # gill arc, eye, one gilt lateral line
    i = 10
    gill = [C[i] + N[i] * (0.42 * math.cos(a)) + T[i] * (0.12 * math.sin(a) - 0.05) + Vector((0, -0.2, 0))
            for a in (-1.2, -0.6, 0.0, 0.6, 1.2)]
    sweep('srebro_ciemne', gill, 0.035, 4)
    eye = C[11] + N[11] * 0.1 + T[11] * 0.02 + Vector((0, -0.13, 0))
    torus('zloto', tuple(eye), 0.12, 0.04, 8, 3, rot=(math.pi / 2, 0, 0))
    sphere('oko', tuple(eye + Vector((0, -0.02, 0))), 0.1, 1)
    pts = [C[j] + N[j] * 0.08 + Vector((0, -prof[j] * thick - 0.02, 0)) for j in range(2, 10)]
    sweep('zloto_ciemne', pts, 0.03, 4)
    # iron hook from the crossbar: ring round the bar, a short shank, the J bend under the chin, point through the jaw
    mouth = C[-1]
    hx = mouth.x - 0.05
    torus('zloto', (hx, 0, TOP), 0.21, 0.06, 8, 3, rot=(0, math.pi / 2, 0))
    hook = [Vector((hx, 0, TOP - 0.2)), Vector((hx + 0.1, 0, mouth.z + 0.55)), Vector((hx + 0.3, 0, mouth.z + 0.1)),
            Vector((hx + 0.28, 0, mouth.z - 0.25)), Vector((hx + 0.02, 0, mouth.z - 0.38)),
            Vector((hx - 0.22, 0, mouth.z - 0.22)), Vector((hx - 0.25, 0, mouth.z - 0.02))]
    sweep('zelazo', hook, 0.09, 5)
    cyl('zelazo', tuple(hook[-1] + Vector((0, 0, 0.08))), 0.09, 0.2, 5, r2=0.0)
    for sx in (-1, 1):
        strap((sx * (PX + 0.3), 0.3, z0 + 0.06), (sx * (PX + 0.12), 0.3, z0 + 0.5))


# ================================================================================================ v2 cut-out boards
V2_SCALE = 0.78
FR_W, FR_Z0, FR_H = 4.6, 1.15, 4.4       # iron frame: width, bottom, height of the straight sides (arch on top)


def frame_outline(w, z0, h, n_arc=9):
    """Round-topped rectangle (open bottom is closed by a bar) as a closed polyline in XZ."""
    r = w / 2
    pts = [(-r, z0), (-r, z0 + h)]
    for k in range(1, n_arc):
        a = math.pi - math.pi * k / n_arc
        pts.append((r * math.cos(a), z0 + h + r * 0.62 * math.sin(a)))
    pts += [(r, z0 + h), (r, z0)]
    return pts


def scroll(m, c, r0, turns=1.25, n=8, sgn=1, plane_y=0.0, rot=0.0, r_tube=0.055):
    """Flat spiral curl (forged C/S-scroll) in the XZ plane around c."""
    pts = []
    for k in range(n + 1):
        t = k / n
        a = rot + sgn * 2 * math.pi * turns * t
        rr = r0 * (1 - 0.75 * t)
        pts.append(Vector((c[0] + rr * math.cos(a), plane_y, c[1] + rr * math.sin(a))))
    sweep(m, pts, r_tube, 3, caps=True)


def v2_mount():
    """Timber saddle + two splayed forged legs with S-scroll brackets + the round-topped iron frame."""
    for sx in (-1, 1):
        saddle(sx * 1.2, depth=1.5, w=0.32, top=0.28)
    beam('belki', (-1.75, 0, 0.42), (1.75, 0, 0.45), 0.3, 0.3)
    box('brud', (0, 0, 0.3), (3.5, 0.34, 0.06), bottom=True)
    # iron foot plates bolted to the timber
    for sx in (-1, 1):
        box('zelazo', (sx * 1.2, -0.16, 0.45), (0.5, 0.04, 0.36), bottom=True)
        for dz in (-0.1, 0.1):
            box('zloto', (sx * 1.2, -0.19, 0.45 + dz), (0.08, 0.04, 0.08), bottom=True)
    # frame
    out = frame_outline(FR_W, FR_Z0, FR_H)
    sweep('metal', [(x, 0, z) for x, z in out], 0.09, 4, closed=True)
    # legs: from the foot plates up and slightly out to the frame's bottom corners, then a short brace (scroll)
    for sx in (-1, 1):
        sweep('metal', [(sx * 1.2, 0, 0.3), (sx * 1.6, 0, 0.75), (sx * FR_W / 2, 0, FR_Z0 + 0.02)], 0.08, 4)
        # S-scroll bracket between leg and frame bottom: two curls, filling the corner
        scroll('metal', (sx * 1.55, FR_Z0 - 0.05), 0.32, 1.1, 8, sgn=-sx, rot=math.pi / 2 if sx > 0 else math.pi / 2)
        scroll('metal', (sx * (FR_W / 2 + 0.38), FR_Z0 + 0.55), 0.3, 1.0, 8, sgn=sx, rot=-math.pi / 2)
    # crest: gilt ball on a short spike on top of the arch
    top = FR_Z0 + FR_H + FR_W / 2 * 0.62
    tube('metal', (0, 0, top), (0, 0, top + 0.35), 0.05, 5)
    sphere('zloto', (0, 0, top + 0.45), 0.17, 0)
    # board tabs: short iron clips from the frame to the board (left, right, top, bottom)
    return top


def clip(p_frame, p_board):
    beam('metal', p_frame, p_board, 0.12, 0.05, up=(0, -1, 0))
    box('zloto', p_board + Vector((0, -0.07, 0)), (0.09, 0.04, 0.09), bottom=True)


def cutout(outline, ground, layers, y=0.0, rim=0.11, thick=0.2):
    """Painted cut-out: gilt rim plate (outline grown by `rim`), ground board on top, then painted layers.
    layers: [(material, polygon pts, depth offset)] placed in front of the board."""
    shape = outline if hasattr(outline, 'geom_type') else Polygon(outline)
    parts = list(shape.geoms) if shape.geom_type == 'MultiPolygon' else [shape]
    for part in parts:      # a sign can be two separate boards (mirror + scissors), each with its own rim
        g = part.buffer(rim, join_style=2, mitre_limit=1.6)
        plate('zloto', poly_pts(g, 0.05), thick, origin=(0, y + 0.02, 0), u=(1, 0, 0), v=(0, 0, 1))
        plate(ground, poly_pts(part), thick * 0.5, origin=(0, y - thick * 0.5 - 0.0, 0), u=(1, 0, 0),
              v=(0, 0, 1), back=False)
    fy = y - thick * 0.75
    for k, (m, pts, dy) in enumerate(layers):
        plate(m, pts, 0.04, origin=(0, fy - 0.02 - dy, 0), u=(1, 0, 0), v=(0, 0, 1), back=False)


def lathe_outline(prof, cx, z0, sx=1.0):
    """Mirror a (r, z) profile into a closed 2D silhouette."""
    right = [(cx + r * sx, z0 + z) for r, z in prof]
    left = [(cx - r * sx, z0 + z) for r, z in reversed(prof)]
    return right + left


def v2_purse():
    top = v2_mount()
    z0 = FR_Z0 + 0.35
    prof = [(0.35, 0.0), (1.1, 0.15), (1.5, 0.7), (1.58, 1.3), (1.38, 1.95), (0.88, 2.45), (0.55, 2.68),
            (0.62, 2.82), (0.95, 3.1), (1.12, 3.38), (0.0, 3.38)]
    sil = lathe_outline(prof[:-1], 0.0, z0)
    bag = Polygon(sil)
    coins = unary_union([Point(x, z0 + 3.35 + dz).buffer(0.32, 8) for x, dz in ((-0.55, 0.05), (0.0, 0.32),
                                                                                  (0.55, 0.08), (0.28, 0.5),
                                                                                  (-0.3, 0.42))])
    outline = poly_pts(unary_union([bag, coins]))
    lay = []
    lay.append(('skora', poly_pts(bag.buffer(-0.08)), 0.0))
    lay.append(('skora_ciemna', poly_pts(Polygon(lathe_outline([(1.15, 0.2), (1.5, 0.75), (1.55, 1.3), (1.35, 1.9),
                                                                 (1.1, 2.1)], 0.0, z0)).difference(
        Polygon(lathe_outline([(0.95, 0.3), (1.3, 0.8), (1.35, 1.3), (1.2, 1.85), (0.9, 2.15)], 0.0, z0 + 0.05))
        .buffer(0.0)).buffer(0.0)), 0.01))
    for x, dz in ((-0.55, 0.05), (0.0, 0.32), (0.55, 0.08), (0.28, 0.5), (-0.3, 0.42)):
        lay.append(('zloto', ellipse(x, z0 + 3.35 + dz, 0.27, 0.27, 7), 0.02 + 0.005 * dz))
    lay.append(('zloto', poly_pts(LineString([(-0.62, z0 + 2.72), (0.62, z0 + 2.72)]).buffer(0.09, 4)), 0.02))
    lay.append(('zloto', ellipse(0.0, z0 + 1.3, 0.55, 0.55, 10), 0.02))
    lay.append(('zloto_ciemne', ellipse(0.0, z0 + 1.3, 0.38, 0.38, 8), 0.03))
    lay.append(('zloto', [(-0.07, z0 + 1.08), (0.07, z0 + 1.08), (0.07, z0 + 1.52), (-0.07, z0 + 1.52)], 0.04))
    for sx in (-1, 1):
        tas = LineString([(sx * 0.3, z0 + 2.7), (sx * 0.55, z0 + 2.15)]).buffer(0.06, 3)
        lay.append(('zloto', poly_pts(unary_union([tas, Point(sx * 0.58, z0 + 2.0).buffer(0.14, 2)])), 0.02))
    cutout(outline, 'farba_gran', lay)
    clip(Vector((-FR_W / 2, 0, z0 + 1.3)), Vector((-1.62, -0.05, z0 + 1.3)))
    clip(Vector((FR_W / 2, 0, z0 + 1.3)), Vector((1.62, -0.05, z0 + 1.3)))
    clip(Vector((0, 0, FR_Z0)), Vector((0, -0.05, z0 + 0.02)))


def v2_backpack():
    v2_mount()
    z0 = FR_Z0 + 0.35
    # tall pack with a rounded top, seen a bit from the side: side pocket left, mug and strap right (asymmetric)
    body = Polygon([(-1.25, z0 + 0.0), (1.25, z0 + 0.0), (1.38, z0 + 2.2), (1.05, z0 + 2.75), (-1.05, z0 + 2.75),
                    (-1.38, z0 + 2.2)]).buffer(0.18, 3).buffer(-0.12, 3)
    pocket_l = Polygon([(-1.25, z0 + 0.25), (-1.72, z0 + 0.4), (-1.78, z0 + 1.45), (-1.25, z0 + 1.6)]).buffer(
        0.1, 3)
    roll = unary_union([Polygon([(-1.05, z0 + 2.7), (1.05, z0 + 2.95), (1.05, z0 + 3.75), (-1.05, z0 + 3.5)]),
                        Point(-1.05, z0 + 3.1).buffer(0.4, 4), Point(1.05, z0 + 3.35).buffer(0.4, 4)])
    shoulder = LineString([(1.2, z0 + 2.45), (1.72, z0 + 2.0), (1.78, z0 + 0.9), (1.3, z0 + 0.45)]).buffer(0.13, 2)
    mug = Polygon([(1.45, z0 + 0.95), (2.0, z0 + 0.95), (1.95, z0 + 1.55), (1.5, z0 + 1.55)])
    outline = poly_pts(unary_union([body, pocket_l, roll, shoulder, mug]).buffer(0.02))
    lay = [('skora_br', poly_pts(body.buffer(-0.08)), 0.0),
           ('skora_br', poly_pts(pocket_l.buffer(-0.08)), 0.0),
           ('skora_ciemna', poly_pts(shoulder.buffer(-0.03)), 0.0),
           ('miedz', poly_pts(mug.buffer(-0.05)), 0.0),
           ('koc', poly_pts(roll.buffer(-0.08)), 0.0),
           # top flap with one central strap and buckle
           ('skora_ciemna', poly_pts(Polygon([(-1.2, z0 + 1.55), (1.25, z0 + 1.55), (1.3, z0 + 2.2), (1.0, z0 + 2.62),
                                              (-1.0, z0 + 2.62), (-1.28, z0 + 2.2)]).buffer(-0.05)), 0.01),
           ('skora_ciemna', [(-0.13, z0 + 0.95), (0.13, z0 + 0.95), (0.13, z0 + 1.6), (-0.13, z0 + 1.6)], 0.01),
           ('zloto', [(-0.22, z0 + 1.02), (0.22, z0 + 1.02), (0.22, z0 + 1.34), (-0.22, z0 + 1.34)], 0.02),
           # front pocket low, off-centre
           ('skora_ciemna', poly_pts(Polygon([(-0.95, z0 + 0.2), (-0.25, z0 + 0.2), (-0.25, z0 + 0.85),
                                              (-0.95, z0 + 0.85)]).buffer(0.08, 2)), 0.01),
           ('kremowy', poly_pts(LineString([(-1.7, z0 + 0.9), (-1.3, z0 + 0.9)]).buffer(0.04, 1)), 0.01)]
    for x0, dz in ((-0.45, 0.0), (0.45, 0.07)):     # leather bands round the bedroll (parallel)
        lay.append(('skora_ciemna', [(x0 - 0.1, z0 + 2.75 + dz), (x0 + 0.1, z0 + 2.77 + dz),
                                     (x0 + 0.1, z0 + 3.62 + dz), (x0 - 0.1, z0 + 3.6 + dz)], 0.01))
    lay.append(('koc_pas', ellipse(1.05, z0 + 3.35, 0.24, 0.3, 8), 0.01))
    cutout(outline, 'farba_gran', lay)
    clip(Vector((-FR_W / 2, 0, z0 + 0.9)), Vector((-1.85, -0.05, z0 + 0.9)))
    clip(Vector((FR_W / 2, 0, z0 + 2.2)), Vector((1.6, -0.05, z0 + 2.2)))
    clip(Vector((0, 0, FR_Z0)), Vector((0, -0.05, z0 + 0.03)))


def v2_barber():
    v2_mount()
    z0 = FR_Z0 + 0.3
    mz = z0 + 2.5
    MX = -0.65
    mirror = Polygon(ellipse(MX, mz, 1.05, 1.32, 16))
    handle = Polygon([(MX - 0.17, z0 + 0.1), (MX + 0.17, z0 + 0.1), (MX + 0.09, mz - 1.2), (MX - 0.09, mz - 1.2)]
                     ).buffer(0.08, 3)
    knob = Point(MX, z0 + 0.1).buffer(0.25, 3)
    # scissors silhouette (closed-ish, ~18 deg open), diagonal up-right in front of the mirror's lower right
    pc = Vector((1.05, 0, z0 + 1.55))
    ang = math.radians(78)
    parts = []
    lay_s = []
    for sgn in (-1, 1):
        a = ang + sgn * math.radians(11)
        d = (math.cos(a), math.sin(a))
        n = (-math.sin(a), math.cos(a))

        def P(s, t):
            return (pc.x + d[0] * s + n[0] * t, pc.z + d[1] * s + n[1] * t)
        blade = Polygon([P(0.0, -0.14 * sgn), P(1.0, -0.2 * sgn), P(2.05, 0.0), P(1.0, 0.07 * sgn),
                         P(0.0, 0.1 * sgn)])
        shank = LineString([P(0.0, 0.0), P(-0.62, -0.14 * sgn)]).buffer(0.09, 3)
        ring = Point(*P(-0.9, -0.25 * sgn)).buffer(0.27, 6)
        hole = Point(*P(-0.9, -0.25 * sgn)).buffer(0.14, 4)
        parts += [blade, shank, ring.difference(hole)]
        lay_s.append(('stal', poly_pts(blade.buffer(-0.04)), 0.03 + 0.01 * (sgn > 0)))
        lay_s.append(('zloto', poly_pts(ring.difference(hole).buffer(-0.03)), 0.03))
    sc = unary_union(parts)
    outline = unary_union([mirror, handle, knob]).union(sc.buffer(0.04)).simplify(0.035)
    lay = [('zloto', poly_pts(mirror.buffer(-0.04)), 0.0),
           ('lustro', ellipse(MX, mz, 0.84, 1.1, 14), 0.01),
           ('kremowy', poly_pts(LineString([(MX - 0.5, mz + 0.0), (MX - 0.15, mz + 0.65)]).buffer(0.06, 2)), 0.02),
           ('kremowy', poly_pts(LineString([(MX - 0.4, mz - 0.3), (MX + 0.0, mz + 0.45)]).buffer(0.04, 2)), 0.02),
           ('drewno', poly_pts(handle.buffer(-0.04)), 0.0),
           ('zloto', poly_pts(knob.buffer(-0.04)), 0.01)]
    lay += lay_s
    lay.append(('zloto', ellipse(pc.x, pc.z, 0.1, 0.1, 8), 0.05))
    cutout(outline, 'farba_gran', lay)
    clip(Vector((-FR_W / 2, 0, mz)), Vector((MX - 1.1, -0.05, mz)))
    clip(Vector((MX, 0, FR_Z0)), Vector((MX, -0.05, z0 - 0.1)))
    clip(Vector((1.05, 0, FR_Z0)), Vector((1.05, -0.05, z0 + 0.3)))


def v2_fish():
    v2_mount()
    z0 = FR_Z0 + 0.35
    zc = z0 + 1.95
    # side-view fish silhouette, slightly arched, head right, forked tail left
    top, bot = [], []
    n = 16
    for i in range(n + 1):
        t = i / n
        x = -1.25 + 2.85 * t
        arch = 0.25 * math.sin(math.pi * t)
        h = 0.95 * math.sin(math.pi * min(1.0, 0.12 + t * 0.92)) ** 0.75 + 0.1
        top.append((x, zc + arch + h * 0.95))
        bot.append((x, zc + arch - h * 0.8))
    head = (1.75, zc + 0.12)
    body = Polygon(top + [head] + bot[::-1])
    tail = Polygon([(-1.15, zc + 0.12), (-2.05, zc + 0.95), (-1.85, zc + 0.1), (-2.05, zc - 0.75),
                    (-1.15, zc - 0.02)])
    dors = Polygon([(-0.55, zc + 1.05), (0.55, zc + 1.15), (-0.2, zc + 1.6)])
    anal = Polygon([(-0.45, zc - 0.55), (0.1, zc - 0.6), (-0.35, zc - 0.95)])
    fish = unary_union([body, tail, dors, anal])
    # hook: from the mouth down and around, shank up to an eye; line runs DOWN to the frame bottom
    hook = LineString([(1.65, zc + 0.12), (1.85, zc - 0.25), (2.0, zc - 0.05), (1.98, zc + 0.6), (2.02, zc + 1.0)]
                      ).buffer(0.07, 3)
    outline = poly_pts(unary_union([fish, hook.buffer(0.02)]))
    lay = [('srebro', poly_pts(body.buffer(-0.06)), 0.0),
           ('grzbiet', poly_pts(body.buffer(-0.06).intersection(Polygon(
               [(-1.4, zc + 0.35 + 0.0), (1.8, zc + 0.3), (1.8, zc + 2), (-1.4, zc + 2)]))), 0.01),
           ('srebro_ciemne', poly_pts(tail.buffer(-0.05)), 0.0),
           ('srebro_ciemne', poly_pts(dors.buffer(-0.04)), 0.0),
           ('srebro_ciemne', poly_pts(anal.buffer(-0.04)), 0.0),
           ('srebro_ciemne', [(0.85, zc - 0.05), (0.3, zc + 0.05), (0.4, zc - 0.25)], 0.02),
           ('zloto', ellipse(1.25, zc + 0.42, 0.15, 0.15, 10), 0.02),
           ('oko', ellipse(1.25, zc + 0.42, 0.09, 0.09, 8), 0.03),
           ('srebro_ciemne', poly_pts(LineString([(0.95, zc + 0.75), (1.05, zc + 0.3), (0.95, zc - 0.25)])
                                      .buffer(0.035, 2)), 0.02),
           ('zloto', poly_pts(hook.buffer(-0.01)), 0.02)]
    for k in range(4):          # scale rows: parallel gilt arcs along the flank
        x = -0.75 + k * 0.42
        lay.append(('zloto_ciemne', poly_pts(LineString([(x, zc + 0.55), (x + 0.12, zc + 0.15), (x, zc - 0.25)])
                                             .buffer(0.03, 2)), 0.02))
    cutout(outline, 'farba_gran', lay)
    # the line: from the hook eye to the bottom bar of the frame (taut, pointing down)
    sweep('lina', [(2.02, -0.12, zc + 1.0), (2.1, -0.12, zc + 0.6), (2.15, -0.12, FR_Z0 + 0.05)], 0.03, 4)
    # held only from the frame's sides (tail and head): no vertical rod under the fish
    clip(Vector((-FR_W / 2, 0, zc)), Vector((-1.95, -0.05, zc + 0.1)))
    clip(Vector((FR_W / 2, 0, zc + 0.15)), Vector((1.7, -0.05, zc + 0.15)))


# ------------------------------------------------------------------------------------------------ build
SIGNS = [
    ('purse', 'Sakiewka ze złotem (Bogdan)', v1_purse, v2_purse, v3_purse),
    ('backpack', 'Ogromny plecak (Hilda)', v1_backpack, v2_backpack, v3_backpack),
    ('barber', 'Nożyce i lustro (Bazyli)', v1_barber, v2_barber, v3_barber),
    ('fish', 'Srebrna ryba na haku (Jagna)', v1_fish, v2_fish, v3_fish),
]
for key, label, f1, f2, f3 in SIGNS:
    GRP[0] = key
    if VAR == '1':
        f1()
    elif VAR == '3':
        f3()
    else:
        with frame(Matrix.Scale(V2_SCALE, 4)):     # v2 is drawn at 1/0.78 size, scaled to ~6 studs tall
            f2()

col_exp = bpy.data.collections.new('export')
scene.collection.children.link(col_exp)
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_ren)

SPACING = 10.0
RIDGE = 6.6


def layout(i):
    return Vector(((i - 1.5) * SPACING, 0.0, RIDGE))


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
for i, (key, label, *_) in enumerate(SIGNS):
    par = bpy.data.objects.new('city_stallsign_%s_01' % key, None)
    par.empty_display_size = 1
    col_exp.objects.link(par)
    par.location = layout(i)
    PARENTS[key] = par
    OBJS[key] = []
    for (g, m), vf in GEO.items():
        if g != key:
            continue
        ob = make_obj('szy_%s_%s__%s' % (key, m, RBX[m]), m, vf)
        ob.parent = par
        OBJS[key].append(ob)
    tris = sum(len(p.vertices) - 2 for ob in OBJS[key] for p in ob.data.polygons)
    mins = Vector((1e9, 1e9, 1e9))
    maxs = -mins
    for ob in OBJS[key]:
        for v in ob.data.vertices:
            mins = Vector(map(min, mins, v.co))
            maxs = Vector(map(max, maxs, v.co))
    STATS[key] = (tris, len(OBJS[key]), mins, maxs)
    flag = '' if tris <= BUDGET else '  <-- OVER'
    print('SIGN %-9s tris %5d meshes %2d  x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f  (%.1f x %.1f x %.1f)%s' % (
        key, tris, len(OBJS[key]), mins.x, maxs.x, mins.y, maxs.y, mins.z, maxs.z, maxs.x - mins.x,
        maxs.y - mins.y, maxs.z - mins.z, flag))
for key, ps in LAMPS.items():
    print('NEON %s %s' % (key, ', '.join('(%.2f, %.2f, %.2f)' % tuple(p) for p in ps)))

if EXPORT:
    for key, label, *_ in SIGNS:
        par = PARENTS[key]
        saved = par.location.copy()
        par.location = (0, 0, 0)
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            o.select_set(o == par or o.parent == par)
        out = os.path.join(OUT, '%s_%s.glb' % (VERSION, key))
        bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        print('GLB', out, os.path.getsize(out))
        par.location = saved
    bpy.context.view_layer.update()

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

    RM = {}

    def rbox(mm, c, s, rot=(0, 0, 0), name='r'):
        bm = bmesh.new()
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(s), verts=r['verts'])
        bmesh.ops.transform(bm, matrix=xform(c, rot), verts=r['verts'])
        return mesh_from_bm(bm, mm, name)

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
        far = smooth(70.0, 160.0, math.hypot(x, y * 1.3))
        return -0.02 + far * (14.0 + 10.0 * noise.noise(Vector((x * 0.015, y * 0.015, 3.0))))

    bm = bmesh.new()
    S_, N_ = 6.0, 80
    grid = {}
    for i in range(N_ + 1):
        for j in range(N_ + 1):
            x, y = (i - N_ / 2) * S_, (j - N_ / 2) * S_ + 30
            grid[i, j] = bm.verts.new((x, y, terrain_h(x, y)))
    for i in range(N_):
        for j in range(N_):
            bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    mesh_from_bm(bm, flat_mat('terrain', '#4A6B3A', 0.97), 'terrain')
    # market cobbles
    tm = bpy.data.materials.new('cobble')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.95
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 1.4
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*srgb('#4E4C49'), 1)
    ramp.color_ramp.elements[1].position = 0.12
    ramp.color_ramp.elements[1].color = (*srgb('#7E7B76'), 1)
    nt.links.new(vor.outputs['Distance'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    rbox(tm, (0, 8, -0.05), (70, 50, 0.1), name='cobble')

    # stalls: 4 posts, counter, gable canvas roof with stripes (ridge along X at RIDGE), goods
    wood = flat_mat('st_wood', '#4A3628', 0.9)
    wood2 = flat_mat('st_wood2', '#5C4433', 0.9)
    canv = [flat_mat('canv_a', '#CFC7B6'), flat_mat('canv_b', '#7A3A30'), flat_mat('canv_c', '#2F4652'),
            flat_mat('canv_d', '#A89A7C')]
    goods = [flat_mat('g%d' % k, c, 0.9) for k, c in enumerate(('#A08C55', '#6E3B30', '#557A45', '#8A5A3C',
                                                                '#CFC7B6', '#B5524A'))]
    lampm = flat_mat('st_lamp', '#FFC070', 0.5, '#FFB050', 6.0)

    def stall(cx, stripe):
        w, d = 7.4, 5.6
        for sx in (-1, 1):
            for sy in (-1, 1):
                rbox(wood, (cx + sx * (w / 2 - 0.3), sy * (d / 2 - 0.4), 2.6), (0.32, 0.32, 5.2), name='st')
        rbox(wood2, (cx, -d / 2 + 0.6, 1.1), (w - 0.4, 1.3, 0.2), name='st')
        rbox(wood, (cx, -d / 2 + 0.6, 0.5), (w - 0.6, 1.2, 1.0), name='st')
        rbox(wood, (cx, d / 2 - 0.6, 1.6), (w - 0.6, 0.3, 3.2), name='st')
        for k in range(6):
            rbox(goods[(k + stripe) % len(goods)], (cx - 2.8 + k * 1.1, -d / 2 + 0.6, 1.45 + 0.1 * (k % 2)),
                 (0.8, 0.8, 0.5 + 0.2 * (k % 3)), (0, 0, 0.2 * k), name='st')
        # canvas roof: stripes along the slope
        run, rise = 2.8 + 0.6, (2.8 + 0.6) * SLOPE
        nst = 8
        for s in (-1, 1):
            L = math.hypot(run, rise)
            ang = math.atan2(rise, run)
            for k in range(nst):
                xw = (w + 0.8) / nst
                x = cx - (w + 0.8) / 2 + (k + 0.5) * xw
                rbox(canv[0] if k % 2 == 0 else canv[stripe % 3 + 1], (x, s * run / 2, RIDGE - rise / 2),
                     (xw + 0.01, L, 0.08), (-s * ang, 0, 0), name='st')
            # scalloped valance at the eave
            for k in range(nst * 2):
                x = cx - (w + 0.8) / 2 + (k + 0.5) * (w + 0.8) / (nst * 2)
                rbox(canv[stripe % 3 + 1] if k % 2 else canv[0], (x, s * run, RIDGE - rise - 0.3),
                     (0.43, 0.05, 0.6), name='st')
        # lantern standing on the counter (render-only light)
        rbox(lampm, (cx + 2.9, -d / 2 + 0.6, 1.55), (0.3, 0.3, 0.45), name='st')
        ld = bpy.data.lights.new('stl', 'POINT')
        ld.energy = 90
        ld.color = WARM
        lo = link_ren(bpy.data.objects.new('stl', ld))
        lo.location = (cx + 2.9, -d / 2 + 0.3, 1.6)

    for i in range(4):
        stall(layout(i).x, i)

    # houses behind the market (blocky, lit windows)
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#343B47', 0.85)
    nb_roof2 = flat_mat('nb_roof2', '#6E3B30', 0.85)
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 3.0)

    def neighbour(x, y, w, d, h, roof2=False):
        bms = {k: bmesh.new() for k in ('w', 'r', 'b', 'g')}

        def bxx(k, c, s):
            r = bmesh.ops.create_cube(bms[k], size=1.0)
            bmesh.ops.scale(bms[k], vec=Vector(s), verts=r['verts'])
            bmesh.ops.translate(bms[k], vec=Vector(c), verts=r['verts'])
        bxx('w', (0, 0, h / 2), (w, d, h))
        bm_r = bms['r']
        v = [bm_r.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.2, h - 0.4), (w / 2 + 1, -d / 2 - 1.2, h - 0.4),
                                         (w / 2 + 1, d / 2 + 1.2, h - 0.4), (-w / 2 - 1, d / 2 + 1.2, h - 0.4),
                                         (-w / 2 - 1, 0, h + d * 0.7), (w / 2 + 1, 0, h + d * 0.7))]
        for f in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)):
            bm_r.faces.new([v[i] for i in f])
        yy = -d / 2
        for zz in (0.5, h * 0.5, h - 0.3):
            bxx('b', (0, yy - 0.12, zz), (w + 0.1, 0.3, 0.45))
        n = int(w / 3.2)
        for k in range(n + 1):
            bxx('b', (-w / 2 + 0.2 + k * (w - 0.4) / n, yy - 0.12, h / 2), (0.45, 0.3, h))
        for k in range(n):
            xx = -w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n
            for zz in (3.2, h * 0.5 + 3.0):
                if rng.random() < 0.6:
                    bxx('g', (xx, yy - 0.05, zz), (1.4, 0.2, 2.2))
        for k, mm in (('w', nb_wall), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam), ('g', nb_win)):
            o_ = mesh_from_bm(bms[k], mm, 'nb')
            o_.location = (x, y, 0)

    for k in range(6):
        neighbour(-45 + k * 18 + rng.uniform(-1, 1), 46 + rng.uniform(-2, 2), 15, 12, rng.uniform(13, 17), k % 2 == 0)

    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(60):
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

    light('SUN', (0, 0, 60), 2.0, (1.0, 0.667, 0.47), rot=(math.radians(74), 0, math.radians(-40)))
    light('SUN', (0, 0, 60), 1.1, (0.55, 0.62, 0.85), rot=(math.radians(35), 0, math.radians(160)))
    for i, (key, label, *_) in enumerate(SIGNS):
        for p in LAMPS.get(key, []):
            light('POINT', tuple(layout(i) + p + Vector((0, -0.25, 0))), 25, WARM, 0.15)
        if VAR == '2':      # v2 has no lanterns: the stall lantern lights the board from below in game anyway
            light('POINT', tuple(layout(i) + Vector((0, -2.2, 1.0))), 60, WARM, 0.3)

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
        # 1: 3/4 from the front at player eye height, ~30 studs from the middle of the row
        '1': dict(loc=(11.0, -32.0, 5.5), target=(0.5, 0.0, 8.6), lens=25),
        # 2: from the side and behind (silhouettes against the sky)
        '2': dict(loc=(-27.0, 19.0, 9.0), target=(0.0, 0.0, 8.5), lens=26),
        # 3: close-up of the two right signs (detail, mounts, check for crosses/gallows)
        '3': dict(loc=(14.0, -13.0, 10.5), target=(9.0, 0.0, 9.4), lens=30),
    }
    if VAR == '3':      # v3 fish frame is wider and taller: pull back a little so it is not cut
        SHOTS['3'] = dict(loc=(15.5, -15.5, 10.8), target=(9.6, 0.0, 9.8), lens=30)
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    for s in RENDERS:
        if s == 'cells':
            continue
        sh = SHOTS[s]
        sc.render.resolution_x, sc.render.resolution_y = 1280, 800
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
    if 'cells' in RENDERS:
        os.makedirs(os.path.join(HERE, 'cells'), exist_ok=True)
        sc.render.resolution_x, sc.render.resolution_y = 800, 800
        for i, (key, label, *_) in enumerate(SIGNS):
            c = layout(i) + Vector((0, 0, 3.0))
            for tag, off in (('front', Vector((0.0, -11.0, 0.5))), ('q', Vector((6.5, -8.5, 2.5)))):
                aim(tuple(c + off), tuple(c), 40)
                sc.render.filepath = os.path.join(HERE, 'cells', '%s_%s_%s.png' % (VERSION, key, tag))
                bpy.ops.render.render(write_still=True)
                print('RENDER', sc.render.filepath)
if '--breakdown' in argv:
    for n, obs in OBJS.items():
        print(n, sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name.split('_', 2)[2]) for o in obs), reverse=True))
