"""Furtka Krolicza (miasto.furtka, R13): the small south-east gate of the town wall, by the hunters' hill. Pedestrians
and riders (passage >= 10 wide x 12 high), slot ~30 along the wall (GATE_HALF 15), wall 16 high and 6 thick.
Built procedurally with bpy (Blender 5.3 module); masonry kit shared with brama-kupiecka (R12), dirty stone (its v3).

v1  "Baszta z gankiem": a squat stone gatehouse (22 x 9) with a round arch 12 x 14, a crenellated front parapet and a
    steep slate gable roof behind it; carved antlers on a wooden trophy plaque over the arch, two sandstone hare
    reliefs, lanterns on stone corbels, iron-strapped plank leaves open flat in the passage; a round corner turret with
    an open timber gallery (plank parapet, roof posts) under a slate cone and a hare weathervane.
v2  "Lowiecka chata nad brama": a low stone arch block carrying a jettied half-timbered lodge with a steep shingled
    front gable (carved bargeboards, a big antler trophy, a frieze of running hares on the bressumer), a square stone
    watch tower with an overhanging timber hoarding all round under a shingled pyramid roof and a hare weathervane,
    lanterns standing on stone posts at the approach.
v3  = v2 + critic's fixes: no rain-streak quads across the arch (stains now drawn on block faces only, under the
    gallery and the window sills), a plinth to z ~3 two tones darker and a little proud, the passage rebated 1 deep
    behind both arch faces with a wider chamber (half-width 7.5, voussoir courses along the vault in 2 neighbouring
    shades) holding two plank leaves open ~100 deg (3 horizontal straps each), the 12 x 14 opening clear; the four
    small frieze hares replaced by two ~2.5 high hare reliefs in stone panels beside the arch; smaller tower
    overhangs so the model stays inside x -16.8..15.1.

Axes: 1 unit = 1 stud, Z up, wall along X, wall centre line y = 0 (faces y = +-3), front (outside) = Blender -Y,
town = +Y. Pivot: x = middle of the passage, y = wall centre line, z = 0 = passage floor (threshold). GLB exported
Y up (Blender (x, y, z) -> GLB (x, z, -y)). Meshes `frt_<material>__<RobloxMaterial>`, 0 PointLight (Neon only), no
textures, no crosses (no X/+ braces, straps horizontal only, antlers as a V, weathervane without compass arms).

    python3 art/zespol/miasto/furtka/build.py --version 1|2|3 [--render 1,2,3] [--samples 24] [--no-glb]
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler, noise

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


VER = int(arg('--version', '1'))
R3 = VER == 3          # v3 = v2 + the owner's/critic's fixes (stained stone, rebated passage with open leaves, 2 hare panels)
V3 = True              # brama-kupiecka v3 stone: dirty, warm, dark plinth, dark slits
RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '24'))
EXPORT = '--no-glb' not in argv
WALK = 16.0            # game wall height
PAL = []               # ashlar palette override (plinth courses)
ROOF = ['dach', 'dach_listwy'] if VER == 1 else ['gont', 'gont_listwy']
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


# STYL C palette (docs/wyglad/STYL.md); stone = the town wall's (mur-brama v1: #8E8C88 / #5E5C59 / #A7A49D), aged:
# low contrast between blocks (R11 critic), a dark plinth, two darker shades for ~20 % of blocks, rain streaks.
mat('kamien', 'Slate', '#8B867D' if V3 else '#8E8C88', 0.9)
mat('kamien_ciemny', 'Slate', '#7C7A76', 0.92)
mat('kamien_ciemny2', 'Slate', '#6F6D69', 0.93)
mat('kamien_jasny', 'Slate', '#9C978D' if V3 else '#A09D97', 0.88)
mat('kamien_cokol', 'Slate', '#5E5C59', 0.94)
mat('fuga', 'Slate', '#45433F', 0.97)
# v3: two warmer, dirtier shades for ~22 % of the blocks, a plinth ~25 % darker than the wall, darker rain streaks.
mat('kamien_brudny', 'Slate', '#7D7366', 0.93)
mat('kamien_zielony', 'Slate', '#6C7262', 0.95)
mat('kamien_cokol3', 'Slate', '#625E56', 0.95)
mat('kamien_cokol_br', 'Slate', '#575148', 0.96)
mat('zaciek', 'Slate', '#3E3A34', 0.97)
mat('zaciek_v3', 'Slate', '#5E574D', 0.97)      # v3 stains: drawn on the block faces only
mat('kamien_cokol_d', 'Slate', '#504C46', 0.96)  # v3 plinth: two tones under the v2 plinth
mat('sadza', 'Slate', '#2A2927', 1.0)
mat('smuga', 'Slate', '#55534F', 0.96)
mat('plyty', 'Cobblestone', '#7E7B76', 0.9)
mat('dach', 'Slate', '#343B47', 0.85)
mat('dach_listwy', 'Slate', '#252A33', 0.88)
mat('tynk', 'Plaster', '#CFC7B6', 0.9)
mat('belki', 'Wood', '#3B2A1F', 0.85)
mat('drewno', 'Wood', '#4A3628', 0.85)
mat('deski', 'WoodPlanks', '#46352A', 0.9)
mat('drzwi', 'WoodPlanks', '#2E2017', 0.88)
mat('okiennice', 'WoodPlanks', '#2F4652', 0.85)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zelazo', 'Metal', '#3A3B40', 0.45, 0.85)
mat('herb', 'SmoothPlastic', '#1E2A44', 0.6)
mat('zloto', 'SmoothPlastic', '#C9A050', 0.35, 0.6)
mat('sztandar', 'Fabric', '#1E2A44', 0.95)
mat('mech', 'Grass', '#3F5B33', 1.0)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 4.0)
mat('ogien', 'Neon', '#FF9A45', 0.6, 0, '#FFA040', 5.0)
mat('zar_ciemny', 'Neon', '#E0662A', 0.6, 0, '#D85A20', 3.4)
mat('kwiaty1', 'SmoothPlastic', '#B5524A', 0.8)
mat('kwiaty2', 'SmoothPlastic', '#D9B44A', 0.8)
mat('gont', 'WoodPlanks', '#4E3B2E', 0.9)
mat('gont_listwy', 'WoodPlanks', '#2C2119', 0.92)
mat('rog', 'SmoothPlastic', '#D8CBB0', 0.7)
mat('rog_ciemny', 'SmoothPlastic', '#7A6650', 0.8)
mat('piaskowiec', 'Sandstone', '#B7A383', 0.9)
mat('rzezba', 'Wood', '#8A6A48', 0.85)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}                  # (model, material) -> [verts, faces]
MODEL = ['frt']
FIRES = []                # (model, point) for the render's warm fill (render only)


def put(m, verts, faces):
    g = GEO.setdefault((MODEL[0], m), [[], []])
    off = len(g[0])
    g[0].extend(Vector(v) for v in verts)
    g[1].extend([i + off for i in f] for f in faces)


def put_bm(m, bm):
    bm.verts.index_update()
    put(m, [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()


def poly(m, pts, out):
    """One polygon, wound so that its normal points along `out`."""
    pts = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for i in range(len(pts)):  # Newell normal (robust for concave outlines)
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if n.dot(Vector(out)) < 0:
        pts = pts[::-1]
    put(m, pts, [list(range(len(pts)))])


def xform(loc=(0, 0, 0), rot=(0, 0, 0), scale=None):
    M = Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()
    if scale is not None:
        M = M @ Matrix.Diagonal((*scale, 1))
    return M


def bx(m, x0, x1, y0, y1, z0, z1, skip=('-z',)):
    """Axis box by extents; `skip` drops faces by direction ('-x', '+y', ...)."""
    if x1 - x0 < 1e-3 or y1 - y0 < 1e-3 or z1 - z0 < 1e-3:
        return
    F = {'-x': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)),
         '+x': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
         '-y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
         '+y': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
         '-z': ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)),
         '+z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))}
    for k, (p, n) in F.items():
        if k not in skip:
            poly(m, p, n)


def box(m, loc, size, rot=(0, 0, 0), bottom=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def beam(m, p0, p1, w, d=None, up=(0, 0, 1)):
    """Box from p0 to p1; w across, d along `up`."""
    p0, p1 = Vector(p0), Vector(p1)
    v = p1 - p0
    if v.length < 1e-4:
        return
    t = v.normalized()
    u = Vector(up)
    if abs(t.dot(u)) > 0.95:
        u = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
    s = t.cross(u).normalized()
    n = s.cross(t).normalized()
    Rm = Matrix((s, n, t)).transposed().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((w, d if d else w, v.length)), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ Rm, verts=bm.verts)
    put_bm(m, bm)


def lathe(m, loc, prof, segs=8, cap0=True, cap1=True, a0=0.0, rot=(0, 0, 0)):
    """prof: [(r, z)] bottom to top, revolved round local z."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r < 1e-4:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(a0 + 2 * math.pi * i / segs),
                                        r * math.sin(a0 + 2 * math.pi * i / segs), z)) for i in range(segs)])
    for A, B in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            if len(A) == 1:
                bm.faces.new((A[0], B[j], B[i])) if False else bm.faces.new((A[0], B[i], B[j]))
            elif len(B) == 1:
                bm.faces.new((A[i], A[j], B[0]))
            else:
                bm.faces.new((A[i], A[j], B[j], B[i]))
    if cap0 and len(rings[0]) > 1:
        bm.faces.new(rings[0][::-1])
    if cap1 and len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if (cap0 and cap1) else None
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def tube(m, p0, p1, r, segs=5, caps=True, r1=None):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    if d.length < 1e-4:
        return
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r1 is None else r1, depth=d.length)
    Rm = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ Rm, verts=bm.verts)
    put_bm(m, bm)


def prism_y(m, pts, y0, y1, front=True, back=True, sides=True, mfront=None, skip_edges=()):
    """XZ outline extruded along Y from y0 (front, -Y face) to y1 (back, +Y face)."""
    if front:
        poly(mfront or m, [(x, y0, z) for x, z in pts], (0, -1, 0))
    if back:
        poly(m, [(x, y1, z) for x, z in pts], (0, 1, 0))
    if sides:
        n = len(pts)
        cx = sum(p[0] for p in pts) / n
        cz = sum(p[1] for p in pts) / n
        for i in range(n):
            if i in skip_edges:
                continue
            a, b = pts[i], pts[(i + 1) % n]
            # outward normal of the outline edge (outline is CCW in XZ seen from -Y)
            ex, ez = b[0] - a[0], b[1] - a[1]
            nrm = Vector((ez, 0, -ex))
            mid = Vector(((a[0] + b[0]) / 2 - cx, 0, (a[1] + b[1]) / 2 - cz))
            if nrm.dot(mid) < 0 and False:
                nrm = -nrm
            poly(m, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], _edge_out(pts, i))


def _edge_out(pts, i):
    """Outward normal (in XZ) of edge i of a simple polygon, by the polygon's winding."""
    area = 0.0
    n = len(pts)
    for k in range(n):
        a, b = pts[k], pts[(k + 1) % n]
        area += a[0] * b[1] - b[0] * a[1]
    a, b = pts[i], pts[(i + 1) % n]
    ex, ez = b[0] - a[0], b[1] - a[1]
    # CCW (area > 0): outward = (ez, -ex)
    return (ez, 0, -ex) if area > 0 else (-ez, 0, ex)


def jit(rng, s=0.06):
    return rng.uniform(-s, s)


# ------------------------------------------------------------------------------------------------ masonry
class Face:
    """A planar face: origin o, along u (horizontal), outward n; local (a, z, d) -> world."""

    def __init__(self, o, u, n):
        self.o, self.u, self.n = Vector(o), Vector(u).normalized(), Vector(n).normalized()

    def pt(self, a, z, d=0.0):
        return self.o + self.u * a + self.n * d + Vector((0, 0, z))

    def blk(self, m, a0, a1, z0, z1, d0, d1, top=True, sides=False, bottom=False):
        P = lambda a, z, d: self.pt(a, z, d)
        poly(m, [P(a0, z0, d1), P(a1, z0, d1), P(a1, z1, d1), P(a0, z1, d1)], self.n)
        if top:
            poly(m, [P(a0, z1, d0), P(a1, z1, d0), P(a1, z1, d1), P(a0, z1, d1)], (0, 0, 1))
        if bottom:
            poly(m, [P(a0, z0, d0), P(a1, z0, d0), P(a1, z0, d1), P(a0, z0, d1)], (0, 0, -1))
        if sides:
            poly(m, [P(a0, z0, d0), P(a0, z0, d1), P(a0, z1, d1), P(a0, z1, d0)], -self.u)
            poly(m, [P(a1, z0, d0), P(a1, z0, d1), P(a1, z1, d1), P(a1, z1, d0)], self.u)


def ashlar(F, extent, z0, z1, rng, holes=(), size=(3.3, 1.75), keep=1.0, moss=0.15, quoins=(False, False),
           dark=0.22, light=0.22, depth=0.2, low_z=2.4, stains=()):
    """Coursed blocks (front + top faces) over a mortar face. extent(za, zb) -> (a0, a1) or None."""
    z = z0
    course = 0
    GAP = 0.18
    while z < z1 - 0.4:
        ch = size[1] * rng.uniform(0.85, 1.15)
        if z1 - (z + ch) < 0.7:
            ch = z1 - z
        za, zb = z, z + ch
        e = extent(za, zb)
        z = zb
        course += 1
        if not e or e[1] - e[0] < 0.9:
            continue
        free = [e]
        for (h0, h1, hz0, hz1) in holes:
            if hz0 < zb - 0.05 and hz1 > za + 0.05:
                nxt = []
                for (s0, s1) in free:
                    if h1 <= s0 or h0 >= s1:
                        nxt.append((s0, s1))
                        continue
                    if h0 - s0 > 0.5:
                        nxt.append((s0, h0))
                    if s1 - h1 > 0.5:
                        nxt.append((h1, s1))
                free = nxt
        low = za < low_z
        for (s0, s1) in free:
            u = s0
            first = True
            while u < s1 - 0.3:
                bl = size[0] * rng.uniform(0.6, 1.3)
                if first and course % 2:
                    bl *= 0.55
                first = False
                e1 = min(u + bl, s1)
                if s1 - e1 < 0.9:
                    e1 = s1
                corner = (quoins[0] and u <= e[0] + 0.01) or (quoins[1] and e1 >= e[1] - 0.01)
                if not corner and rng.random() > keep:
                    u = e1
                    continue
                q = rng.random()
                pd = dark + (0.35 if low else 0.0)
                m = 'kamien_jasny' if corner and course % 2 == 0 else (
                    'kamien_ciemny' if q < pd else ('kamien_jasny' if q < pd + light else 'kamien'))
                if V3:     # plinth up to z ~3 darker by ~25 %; ~22 % of the rest in two warm/dirty shades
                    plinth_v3 = ((za + zb) / 2 < 2.9 if R3 else za < 3.0) and abs(F.o.z) < 0.01
                    m = rng.choice(PAL) if PAL else (rng.choice(
                        ('kamien_cokol_d', 'kamien_cokol_d', 'kamien_cokol_br', 'kamien_cokol') if R3 else
                        ('kamien_cokol3', 'kamien_cokol3', 'kamien_cokol', 'kamien_cokol_br')) if plinth_v3 else (
                        'kamien_jasny' if corner and course % 2 == 0 and q < 0.6 else (
                            'kamien_ciemny' if q < 0.1 else ('kamien_ciemny2' if q < 0.17 else (
                                'kamien_brudny' if q < 0.31 else ('kamien_zielony' if q < 0.41 else (
                                    'kamien_jasny' if q < 0.45 else 'kamien')))))))
                else:      # plinth = two lowest courses; ~20 % of the rest in two darker shades
                    m = rng.choice(PAL) if PAL else ('kamien_cokol' if course <= 2 and z0 < 1.0 else ('kamien_jasny' if corner and course % 2 == 0 else (
                        'kamien_ciemny' if q < 0.1 else ('kamien_ciemny2' if q < 0.2 else (
                            'kamien_jasny' if q < 0.27 else 'kamien')))))
                d = depth * rng.uniform(0.6, 1.3) + (0.1 if corner else 0.0)
                if R3 and V3 and plinth_v3 and not PAL:
                    d = d * 1.4 + 0.06                 # the plinth stands a little proud: a clear line at z ~3
                F.blk(m, u + GAP / 2, e1 - GAP / 2, za + GAP / 2, zb - GAP / 2, 0.0, d, sides=corner)
                for st in stains:                      # rain stains clipped to this block's face (never on joints)
                    q = stain_piece(st, u + GAP / 2, e1 - GAP / 2, za + GAP / 2, zb - GAP / 2)
                    if q:
                        poly('zaciek_v3', [F.pt(a_, z_, d + 0.012) for a_, z_ in q], F.n)
                if low and course == 1 and rng.random() < moss:
                    F.blk('mech', u + 0.3, e1 - rng.uniform(0.3, 1.0), za + GAP / 2, za + 0.5, d, d + 0.09)
                u = e1


def stain_piece(st, u0, u1, z0, z1):
    """Part of a tapered rain stain (ac, ztop, wtop, length, lean) inside the block rectangle, or None."""
    ac, zt, wt, L, lean = st
    lo, hi = max(z0, zt - L), min(z1, zt)
    if hi - lo < 0.05:
        return None
    out = []
    for z in (lo, hi):
        c = ac + lean * (zt - z)
        hw = wt / 2 * (0.22 + 0.78 * (z - (zt - L)) / L)
        a0, a1 = max(u0, c - hw), min(u1, c + hw)
        if a1 - a0 < 0.04:
            return None
        out.append((a0, a1, z))
    (l0, r0, za), (l1, r1, zb) = out
    return [(l0, za), (r0, za), (r1, zb), (l1, zb)]


def coping(p0, p1, y0, y1, rng, seg=3.4, th=0.4, mats=('kamien_jasny', 'kamien')):
    """Coping stones along p0 -> p1 (x, z) across y0..y1, top surface on the line; small gaps between stones."""
    p0, p1 = Vector((p0[0], 0, p0[1])), Vector((p1[0], 0, p1[1]))
    L = (p1 - p0).length
    n = max(1, round(L / seg))
    t = (p1 - p0) / L
    up = Vector((-t.z, 0, t.x))
    if up.z < 0:
        up = -up
    for k in range(n):
        a = p0 + t * (L * k / n + 0.06)
        b = p0 + t * (L * (k + 1) / n - 0.06)
        c = (a + b) / 2 - up * (th / 2) + up * jit(rng, 0.03)
        yy0, yy1 = y0 + jit(rng, 0.04), y1 + jit(rng, 0.04)
        ang = math.atan2(t.z, t.x)
        box(mats[k % len(mats)], (c.x, (yy0 + yy1) / 2, c.z), ((b - a).length, yy1 - yy0, th), (0, -ang, 0))


def arch_outline(cx, w, spring, seg=8):
    """Opening outline (x, z) of a round arch from the ground: left jamb up, arc over, right jamb down."""
    r = w / 2
    pts = [(cx - r, 0.0)]
    pts += [(cx + r * math.cos(math.pi - math.pi * k / seg), spring + r * math.sin(math.pi - math.pi * k / seg))
            for k in range(seg + 1)]
    pts += [(cx + r, 0.0)]
    return pts


def voussoirs(F, cx, w, spring, ring=0.9, n=9, depth=0.35):
    """Wedge stones round an arch on face F (local a, z), keystone bigger."""
    ri = w / 2
    g = 0.04
    for k in range(n):
        a0 = math.pi - math.pi * k / n - g
        a1 = math.pi - math.pi * (k + 1) / n + g
        key = k == n // 2
        ro = ri + ring + (0.4 if key else 0.0)
        dd = depth + (0.15 if key else 0.0)
        P = [(cx + ri * math.cos(a0), spring + ri * math.sin(a0)), (cx + ro * math.cos(a0), spring + ro * math.sin(a0)),
             (cx + ro * math.cos(a1), spring + ro * math.sin(a1)), (cx + ri * math.cos(a1), spring + ri * math.sin(a1))]
        m = 'kamien_jasny' if (key or k % 2 == 0) else 'kamien'
        poly(m, [F.pt(a, z, dd) for a, z in P], F.n)
        for i in range(4):  # rim faces (the stone's edges)
            a, b = P[i], P[(i + 1) % 4]
            q = [F.pt(a[0], a[1], 0), F.pt(b[0], b[1], 0), F.pt(b[0], b[1], dd), F.pt(a[0], a[1], dd)]
            if i == 3:
                continue  # inner edge sits in the soffit
            mid = (q[0] + q[1]) / 2 - F.pt(cx, spring, dd / 2)
            poly(m, q, mid)


def niche(F, cx, w, spring, depth, back_m='fuga', seg=8):
    """Arched niche cut into a face: back wall, jambs, vault (faces point into the niche)."""
    out = arch_outline(cx, w, spring, seg)
    poly(back_m, [F.pt(a, z, -depth) for a, z in out], F.n)
    for i in range(len(out) - 1):
        a, b = out[i], out[i + 1]
        q = [F.pt(a[0], a[1], 0), F.pt(b[0], b[1], 0), F.pt(b[0], b[1], -depth), F.pt(a[0], a[1], -depth)]
        inward = F.pt(cx, spring * 0.6, -depth / 2) - (q[0] + q[1]) / 2
        poly('kamien_ciemny' if i in (0, len(out) - 2) else 'fuga', q, inward)
    return out


# ------------------------------------------------------------------------------------------------ props
def barrel(x, y, z, h=1.9, r=0.8):
    lathe('drewno', (x, y, z), [(r * 0.84, 0), (r, h * 0.5), (r * 0.84, h)], 8, cap0=False)
    for t in (0.16, 0.84):
        rr = r * (0.84 + 0.16 * math.sin(math.pi * t)) + 0.04
        lathe('metal', (x, y, z), [(rr, h * t - 0.08), (rr, h * t + 0.08)], 8, False, False)


def crate(x, y, z, s=(1.7, 1.5, 1.4), yaw=0.0):
    box('deski', (x, y, z + s[2] / 2), s, (0, 0, yaw), bottom=False)
    c, si = math.cos(yaw), math.sin(yaw)
    for k in (-1, 1):  # corner battens along the long sides (no crossing boards)
        dx, dy = k * (s[0] / 2 - 0.12), -(s[1] / 2 + 0.04)
        box('belki', (x + dx * c - dy * si, y + dx * si + dy * c, z + s[2] / 2), (0.2, 0.1, s[2]), (0, 0, yaw),
            bottom=False)


def spear(p_butt, p_top, rng):
    """Shaft, iron socket and a leaf-shaped head (flat diamond), all along p_butt -> p_top.
    v3: the shaft and a bare leaf head only (no socket, no butt spike: nothing reads as a cross-piece)."""
    a, b = Vector(p_butt), Vector(p_top)
    t = (b - a).normalized()
    tube('drewno', a, b, 0.09, 5, caps=False)
    if True:
        s = Vector((1, 0, 0)) - t * t.x
        s.normalize()
        nrm = s.cross(t).normalized()
        L = 1.35
        pts = [b - t * 0.05 + s * 0.06, b + t * L * 0.3 + s * 0.24, b + t * L * 0.68 + s * 0.15, b + t * L,
               b + t * L * 0.68 - s * 0.15, b + t * L * 0.3 - s * 0.24, b - t * 0.05 - s * 0.06]
        for sg in (1, -1):
            poly('zelazo', [p + nrm * 0.03 * sg for p in pts], nrm * sg)
        return
    tube('metal', b - t * 0.1, b + t * 0.35, 0.12, 5, caps=True, r1=0.08)
    s = t.cross(Vector((0, 0, 1)))
    if s.length < 1e-3:
        s = Vector((1, 0, 0))
    s.normalize()
    if abs(s.y) > abs(s.x):
        s = Vector((1, 0, 0)) - t * t.x
        s.normalize()
    nrm = s.cross(t).normalized()
    h0, h1 = b + t * 0.3, b + t * 1.5
    mid = b + t * 0.75
    pts = [h0, mid + s * 0.26, h1, mid - s * 0.26]
    for sg in (1, -1):
        poly('zelazo', [p + nrm * 0.03 * sg for p in pts], nrm * sg)
    tube('metal', a - t * 0.05, a + t * 0.25, 0.1, 5, caps=True)  # butt spike


def round_shield(c, n, r, m):
    """Round shield hung flat on a wall: board, iron rim, a boss. n = outward."""
    n = Vector(n).normalized()
    rot = n.to_track_quat('Z', 'Y').to_euler()
    lathe(m, c, [(r, 0), (r, 0.14), (0, 0.2)], 10, cap0=False, cap1=False, rot=tuple(rot))
    if True:  # one plain boss, no rim ring
        lathe('metal', c + n * 0.15, [(0.34, 0), (0.3, 0.14), (0.16, 0.27), (0.0, 0.31)], 8, cap0=False, cap1=False,
              rot=tuple(rot))
        return
    lathe('metal', c + n * 0.02, [(r + 0.06, 0), (r + 0.06, 0.18), (r - 0.12, 0.2)], 10, cap0=False, cap1=False,
          rot=tuple(rot))
    lathe('metal', c + n * 0.18, [(0.28, 0), (0.22, 0.14), (0.0, 0.22)], 6, cap0=False, cap1=False, rot=tuple(rot))


def flame_drop(c, r, h, m, lean=(0.0, 0.0), u=7, v=5):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for q in bm.verts:
        x, y, z = q.co
        t = (z + 1.0) / 2.0
        k = 1.0 - 0.72 * max(0.0, z) ** 1.3
        q.co = Vector((c[0] + x * r * k + lean[0] * t * t, c[1] + y * r * k + lean[1] * t * t, c[2] + t * h))
    put_bm(m, bm)


def fire_basket(x, y, z0=0.0, h=4.2, rng=None, s=1.0):
    """Iron fire basket on three legs, embers and flames (Neon)."""
    rng = rng or random.Random(int(x * 13 + y * 7))
    FIRES.append((MODEL[0], Vector((x, y, z0 + h + 1.0 * s))))
    lathe('kamien_ciemny', (x, y, z0), [(1.05 * s, 0), (1.05 * s, 0.25), (0.8 * s, 0.4)], 6, cap0=False)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        tube('metal', (x + math.cos(a) * 0.95 * s, y + math.sin(a) * 0.95 * s, z0 + 0.3),
             (x + math.cos(a) * 0.45 * s, y + math.sin(a) * 0.45 * s, z0 + h - 1.2 * s), 0.1, 4)
    lathe('metal', (x, y, z0 + h - 1.35 * s), [(0.45 * s, 0), (1.35 * s, 1.0 * s), (1.55 * s, 1.35 * s)], 8,
          cap0=True, cap1=False)
    for k in range(8):  # basket staves (vertical only)
        a = 2 * math.pi * (k + 0.5) / 8
        tube('metal', (x + math.cos(a) * 1.4 * s, y + math.sin(a) * 1.4 * s, z0 + h - 0.4 * s),
             (x + math.cos(a) * 1.62 * s, y + math.sin(a) * 1.62 * s, z0 + h + 0.25 * s), 0.06, 3, caps=False)
    if True:  # low fire: dark embers and 4 short tongues (about half the v1/v2 flame)
        FIRES[-1] = (MODEL[0], Vector((x, y, z0 + h + 0.5 * s)))
        lathe('zar_ciemny', (x, y, z0 + h - 0.15 * s), [(1.35 * s, 0), (1.15 * s, 0.22 * s), (0.5 * s, 0.38 * s),
                                                        (0.0, 0.42 * s)], 8, cap0=True, cap1=False)
        for k, (d, hh, rr_) in enumerate(((0.0, 1.15, 0.5), (0.62, 0.8, 0.36), (0.6, 0.7, 0.34), (0.66, 0.6, 0.3))):
            a = 2 * math.pi * k / 3 + 0.5 + rng.uniform(-0.3, 0.3)
            flame_drop((x + math.cos(a) * d * s, y + math.sin(a) * d * s, z0 + h + 0.05 * s), rr_ * s, hh * s,
                       'ogien', (math.cos(a) * 0.12 + jit(rng, 0.08), math.sin(a) * 0.12 + jit(rng, 0.08)), 6, 4)
        return
    lathe('zar', (x, y, z0 + h - 0.15 * s), [(1.35 * s, 0), (1.1 * s, 0.25 * s), (0.0, 0.45 * s)], 8, cap0=True,
          cap1=False)
    flame_drop((x, y, z0 + h - 0.05 * s), 0.7 * s, 2.3 * s, 'ogien', (jit(rng, 0.2), jit(rng, 0.2)), 6, 4)
    for k in range(3):
        a = 2 * math.pi * k / 3 + rng.uniform(-0.4, 0.4)
        d = rng.uniform(0.55, 0.85) * s
        flame_drop((x + math.cos(a) * d, y + math.sin(a) * d, z0 + h - 0.1 * s), 0.4 * s,
                   rng.uniform(1.0, 1.5) * s, 'ogien', (math.cos(a) * 0.15, math.sin(a) * 0.15), 5, 3)


def lantern_box(c, s=1.0):
    """Iron lantern body with a Neon core and a pyramid cap, centred at c."""
    x, y, z = c
    box('okna', (x, y, z), (0.5 * s, 0.5 * s, 0.7 * s))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        tube('metal', (x + 0.33 * s * math.cos(a), y + 0.33 * s * math.sin(a), z - 0.42 * s),
             (x + 0.33 * s * math.cos(a), y + 0.33 * s * math.sin(a), z + 0.42 * s), 0.045, 3, caps=False)
    box('metal', (x, y, z - 0.45 * s), (0.7 * s, 0.7 * s, 0.1 * s))
    lathe('metal', (x, y, z + 0.4 * s), [(0.5 * s, 0), (0.0, 0.42 * s)], 4, cap0=True, cap1=False, a0=math.pi / 4)
    FIRES.append((MODEL[0], Vector((x, y, z))))


def wall_lantern(F, a, z):
    """Lantern hung from an iron arm out of face F."""
    p0, p1 = F.pt(a, z + 0.9, 0.15), F.pt(a, z + 0.9, 1.25)
    beam('metal', p0, p1, 0.13, 0.13)
    beam('metal', F.pt(a, z - 0.2, 0.15), F.pt(a, z + 0.9, 0.95), 0.09, 0.09, up=tuple(F.u))
    tube('metal', p1, p1 - Vector((0, 0, 0.25)), 0.04, 3, caps=False)
    lantern_box(p1 - Vector((0, 0, 0.75)))


def door(F, a, w=3.0, h=5.2, z=0.0):
    """Closed plank door in an arched stone frame on face F (straps horizontal, no crossing boards)."""
    spring = z + h - w / 2
    out = [(a + aa - 0.0, zz) for aa, zz in arch_outline(0, w, spring - z, 6)]
    poly('drzwi', [F.pt(x, zz + z, 0.05) for x, zz in out], F.n)
    for zz in (z + h * 0.22, z + h * 0.62):
        F.blk('metal', a - w * 0.44, a + w * 0.44, zz - 0.1, zz + 0.1, 0.05, 0.16, top=True)
    F.blk('metal', a + w * 0.28, a + w * 0.36, z + h * 0.4, z + h * 0.48, 0.05, 0.22, top=True)  # latch
    k = 0
    zz = z
    for s in (-1, 1):  # jamb stones
        zz, k = z, 0
        while zz < spring - 0.2:
            hh = min(1.2, spring - zz)
            wide = 0.95 if k % 2 == 0 else 0.6
            a0 = a + s * w / 2
            F.blk('kamien_jasny' if k % 2 == 0 else 'kamien', min(a0, a0 + s * wide), max(a0, a0 + s * wide),
                  zz + 0.04, zz + hh - 0.04, 0.0, 0.35, sides=True)
            zz += hh
            k += 1
    voussoirs(F, a, w, spring, ring=0.8, n=7, depth=0.35)
    F.blk('kamien_jasny', a - w / 2 - 0.5, a + w / 2 + 0.5, z - 0.2, z + 0.2, 0.0, 0.8, sides=True)




# ================================================================================================ gate kit
def fa(F, x, y):
    """Face coordinate `a` of the world point (x, y)."""
    return (Vector((x, y, 0)) - Vector((F.o.x, F.o.y, 0))).dot(F.u)


def arc_pts(cx, hw, spring, r, n=6):
    """Inner outline of a two-centred (pointed, r > hw) or round (r == hw) arch, left spring -> apex -> right
    spring, as [(x, z, (nx, nz))] with the outward (into the masonry) unit normal of every point."""
    cl = cx - hw + r                    # centre of the left arc (right of the opening's left edge)
    t_apex = math.acos(max(-1.0, min(1.0, (cx - cl) / r)))
    out = []
    for k in range(n + 1):
        t = math.pi - (math.pi - t_apex) * k / n
        out.append((cl + r * math.cos(t), spring + r * math.sin(t), (math.cos(t), math.sin(t))))
    right = []
    for x, z, (nx, nz) in out[:-1]:
        right.append((2 * cx - x, z, (-nx, nz)))
    if abs(r - hw) < 1e-6:              # round arch: the apex is shared, normals are continuous
        return out + right[::-1]
    ax, az, _ = out[-1]
    return out[:-1] + [(ax, az, (0.0, 1.0))] + right[::-1]


def arch_z(x, cx, hw, spring, r):
    """Height of the arch soffit over x (inside the opening)."""
    dx = abs(x - cx)
    c = r - hw                          # centre offset to the other side
    return spring + math.sqrt(max(0.0, r * r - (dx + c) ** 2))


def arch_holes(cx, hw, spring, r, ring, step=0.6):
    """Stepped rectangles covering the opening and its voussoir ring (for ashlar)."""
    out = [(cx - hw - ring, cx + hw + ring, -1.0, spring)]
    apex = arch_z(cx, cx, hw, spring, r)
    z = spring
    while z < apex + ring + 0.6:
        # half-width of the ring's outer outline at height z
        R = r + ring
        c = r - hw
        h = z - spring
        w = math.sqrt(max(0.0, R * R - h * h)) - c if h < R else 0.0
        if w > 0.05:
            out.append((cx - w - 0.1, cx + w + 0.1, z, z + step))
        z += step
    return out


def arch_core(F, a0, a1, z0, z1, cx, hw, spring, r, m='fuga', d=0.0):
    """Mortar core face with an arched notch from the ground."""
    pts = [(a0, z0), (cx - hw, z0)] + [(x, z) for x, z, _ in arc_pts(cx, hw, spring, r, 8)] + \
          [(cx + hw, z0), (a1, z0), (a1, z1), (a0, z1)]
    poly(m, [F.pt(a, z, d) for a, z in pts], F.n)


def arch_ring(F, cx, hw, spring, r, ring=1.0, depth=0.4, n=5):
    """Voussoirs round the opening, the keystone bigger and proud; jamb stones down to the ground."""
    P = arc_pts(cx, hw, spring, r, n)
    m_ = len(P) - 1
    for i in range(m_):
        (x0, z0, n0), (x1, z1, n1) = P[i], P[i + 1]
        key = i in (m_ // 2 - 1, m_ // 2) if m_ % 2 == 0 else i == m_ // 2
        rr = ring + (0.45 if key else 0.0)
        dd = depth + (0.15 if key else 0.0) + (0.04 if i % 2 else 0.0)
        g = 0.05
        q = [(x0, z0), (x0 + n0[0] * rr, z0 + n0[1] * rr), (x1 + n1[0] * rr, z1 + n1[1] * rr), (x1, z1)]
        # small gaps between stones: shrink along the arc
        cxq = sum(p[0] for p in q) / 4
        czq = sum(p[1] for p in q) / 4
        q = [(p[0] + (cxq - p[0]) * g, p[1] + (czq - p[1]) * g) for p in q]
        mm = 'kamien_jasny' if key or i % 2 == 0 else 'kamien'
        poly(mm, [F.pt(a, z, dd) for a, z in q], F.n)
        for j in range(4):
            if j == 3:
                continue
            a, b = q[j], q[(j + 1) % 4]
            quad = [F.pt(a[0], a[1], 0), F.pt(b[0], b[1], 0), F.pt(b[0], b[1], dd), F.pt(a[0], a[1], dd)]
            mid = (Vector(a) + Vector(b)) / 2 - Vector((cxq, czq))
            poly(mm, quad, F.u * mid.x + Vector((0, 0, mid.y)))
    for s in (-1, 1):                       # jamb stones (alternating long / short)
        z, k = 0.0, 0
        while z < spring - 0.15:
            hh = min(1.5, spring - z)
            wide = ring + 0.2 if k % 2 == 0 else ring * 0.6
            a0 = cx + s * hw
            mm = 'kamien_cokol' if z < 1.0 else ('kamien_jasny' if k % 2 == 0 else 'kamien')
            F.blk(mm, min(a0, a0 + s * wide), max(a0, a0 + s * wide), z + 0.05, z + hh - 0.05, 0.0, depth,
                  sides=True)
            z += hh
            k += 1


def tunnel(cx, hw, spring, r, y0, y1, rng, n=8):
    """Passage between y0 (front) and y1 (back): ashlar side walls up to the spring and a vault of stone ribs."""
    L = y1 - y0
    for s in (-1, 1):
        x = cx + s * hw
        F = Face((x, y0 if s > 0 else y1, 0), (0, 1, 0) if s > 0 else (0, -1, 0), (-s, 0, 0))
        poly('fuga', [F.pt(0, 0), F.pt(L, 0), F.pt(L, spring), F.pt(0, spring)], F.n)
        ashlar(F, lambda za, zb: (0.0, L), 0.0, spring, rng, size=(2.8, 1.5), depth=0.12)
    P = arc_pts(cx, hw, spring, r, n)
    nr = max(2, int(L / 2.0))
    for i in range(len(P) - 1):
        (x0, z0, _), (x1, z1, _) = P[i], P[i + 1]
        for k in range(nr):
            ya, yb = y0 + L * k / nr, y0 + L * (k + 1) / nr
            m = ('kamien_ciemny', 'kamien_ciemny2', 'fuga')[(i + k) % 3] if (i + k) % 3 else 'kamien_ciemny'
            mid = Vector(((x0 + x1) / 2, 0, (z0 + z1) / 2))
            poly(m, [(x0, ya, z0), (x1, ya, z1), (x1, yb, z1), (x0, yb, z0)],
                 Vector((cx, 0, spring)) - mid)


def resample(pts, n):
    """n + 1 points evenly spaced by length along the polyline pts [(x, z)]."""
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    tot = sum(seg)
    out, i, acc = [], 0, 0.0
    for k in range(n + 1):
        t = tot * k / n
        while i < len(seg) - 1 and acc + seg[i] < t:
            acc += seg[i]
            i += 1
        f = 0.0 if seg[i] < 1e-9 else min(1.0, (t - acc) / seg[i])
        out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
    return out


def tunnel3(cx, hw, spring, r, y0, y1, rng, reb=1.0, cw=7.5, czw=8.6, apex=15.4, n=12):
    """v3 passage: a rebate as deep as `reb` behind each arch face (the arch's own soffit, voussoirs along the arc
    in two neighbouring shades), and between them a wider chamber (half-width cw, walls to czw, near-round vault to
    apex) that takes the open leaves, so the 12 x 14 opening stays clear. Returns (ya, yb, chamber outline)."""
    ya, yb = y0 + reb, y1 - reb
    P = arc_pts(cx, hw, spring, r, 6)
    shades = ('kamien_ciemny', 'kamien_ciemny2')
    for (q0, q1) in ((y0, ya), (yb, y1)):
        for s in (-1, 1):                     # jambs of the rebate
            x = cx + s * hw
            poly('fuga', [(x, q0, 0), (x, q1, 0), (x, q1, spring), (x, q0, spring)], (-s, 0, 0))
            z, k = 0.0, 0
            while z < spring - 0.2:
                hh = min(1.5 * rng.uniform(0.85, 1.1), spring - z)
                bx(shades[k % 2] if z > 0.5 else 'kamien_cokol_d', min(x, x - s * 0.1), max(x, x - s * 0.1),
                   q0 + 0.05, q1 - 0.05, z + 0.06, z + hh - 0.06, skip=('-z', '+x' if s > 0 else '-x'))
                z += hh
                k += 1
        for i in range(len(P) - 1):           # soffit voussoirs: one stone per arc step, alternating 2 shades
            (xa, za, _), (xb, zb, _) = P[i], P[i + 1]
            mid = Vector(((xa + xb) / 2, 0, (za + zb) / 2))
            inward = Vector((cx, 0, spring)) - mid
            poly('fuga', [(xa, q0, za), (xb, q0, zb), (xb, q1, zb), (xa, q1, za)], inward)
            g = 0.06
            A = Vector((xa, 0, za)).lerp(Vector((xb, 0, zb)), g)
            B = Vector((xa, 0, za)).lerp(Vector((xb, 0, zb)), 1 - g)
            off = inward.normalized() * 0.06
            poly(shades[i % 2], [(A.x + off.x, q0 + 0.05, A.z + off.z), (B.x + off.x, q0 + 0.05, B.z + off.z),
                                 (B.x + off.x, q1 - 0.05, B.z + off.z), (A.x + off.x, q1 - 0.05, A.z + off.z)], inward)
    # chamber outline: walls to czw, then a near-round vault through apex
    zc = (apex ** 2 - cw ** 2 - czw ** 2) / (2 * (apex - czw))
    R = apex - zc
    t0 = math.atan2(czw - zc, -cw)
    t1 = math.atan2(czw - zc, cw)
    vault = [(cx + R * math.cos(t0 + (t1 - t0) * k / n), zc + R * math.sin(t0 + (t1 - t0) * k / n)) for k in range(n + 1)]
    L = yb - ya
    for s in (-1, 1):                         # chamber walls
        x = cx + s * cw
        F = Face((x, ya if s > 0 else yb, 0), (0, 1, 0) if s > 0 else (0, -1, 0), (-s, 0, 0))
        poly('fuga', [F.pt(0, 0), F.pt(L, 0), F.pt(L, czw), F.pt(0, czw)], F.n)
        ashlar(F, lambda za, zb: (0.0, L), 0.0, czw, rng, size=(2.6, 1.5), depth=0.12)
    # vault: courses along the arc, staggered blocks along Y, two neighbouring shades
    for i in range(n):
        (xa, za), (xb, zb) = vault[i], vault[i + 1]
        mid = Vector(((xa + xb) / 2, 0, (za + zb) / 2))
        inward = Vector((cx, 0, zc)) - mid
        poly('fuga', [(xa, ya, za), (xb, ya, zb), (xb, yb, zb), (xa, yb, za)], inward)
        off = inward.normalized() * 0.05
        g = 0.07
        A = Vector((xa, 0, za)).lerp(Vector((xb, 0, zb)), g) + off
        B = Vector((xa, 0, za)).lerp(Vector((xb, 0, zb)), 1 - g) + off
        y = ya + (0.0 if i % 2 else -1.0)
        while y < yb - 0.05:
            yl = y + rng.uniform(1.6, 2.3)
            q0, q1 = max(y, ya) + 0.05, min(yl, yb) - 0.05
            if q1 - q0 > 0.3:
                poly(shades[0] if rng.random() < 0.62 else shades[1],
                     [(A.x, q0, A.z), (B.x, q0, B.z), (B.x, q1, B.z), (A.x, q1, A.z)], inward)
            y = yl
    # step faces between the arch outline and the chamber outline (inside faces of the front / back walls)
    arch = [(cx - hw, 0.0)] + [(x, z) for x, z, _ in P] + [(cx + hw, 0.0)]
    cham = [(cx - cw, 0.0)] + vault + [(cx + cw, 0.0)]
    A, B = resample(arch, 40), resample(cham, 40)
    for (yy, ny) in ((ya, 1), (yb, -1)):
        for k in range(40):
            poly('kamien_ciemny', [(A[k][0], yy, A[k][1]), (B[k][0], yy, B[k][1]), (B[k + 1][0], yy, B[k + 1][1]),
                                   (A[k + 1][0], yy, A[k + 1][1])], (0, ny, 0))
    return ya, yb


def leaf3(s, hx, yh, L, h, rng, ang=100.0, th=0.34):
    """v3 leaf: hinged behind the arch jamb at (s * hx, yh), swung open by `ang` degrees into the chamber so it
    rests against the chamber wall, outside the 12-wide opening. Five dark planks, three horizontal iron straps
    with pointed ends and nail heads, a ring pull; no diagonal, no cross piece."""
    t = math.radians(ang - 90.0)
    u = Vector((s * math.sin(t), math.cos(t), 0))
    n = Vector((-s * math.cos(t), math.sin(t), 0))     # passage-facing side
    F = Face((s * hx, yh, 0), u, n)
    k_ = 5
    for k in range(k_):
        a0, a1 = L * k / k_ + 0.03, L * (k + 1) / k_ - 0.03
        zt = h + rng.uniform(-0.12, 0.05)
        F.blk('drzwi' if k % 2 else 'deski', a0, a1, 0.05, zt, -th, 0.0, sides=True)
    for zz in (1.1, h * 0.5, h - 1.1):
        F.blk('zelazo', 0.05, L - 0.65, zz - 0.18, zz + 0.18, 0.0, 0.07, sides=True, bottom=True)
        tip = [(L - 0.65, zz - 0.18), (L - 0.1, zz), (L - 0.65, zz + 0.18)]
        poly('zelazo', [F.pt(a_, z_, 0.07) for a_, z_ in tip], F.n)
        for j in range(5):
            aa = 0.4 + j * (L - 1.3) / 4
            F.blk('metal', aa - 0.08, aa + 0.08, zz - 0.08, zz + 0.08, 0.07, 0.15, sides=True)
        # hinge knuckle on the jamb side
        F.blk('metal', -0.28, 0.1, zz - 0.22, zz + 0.22, -th - 0.05, 0.1, sides=True, bottom=True)
    c = F.pt(L - 0.9, h * 0.42, 0.12)
    for k in range(6):
        t0, t1 = 2 * math.pi * k / 6, 2 * math.pi * (k + 1) / 6
        beam('zelazo', c + u * (0.32 * math.sin(t0)) + Vector((0, 0, -0.32 + 0.32 * math.cos(t0))),
             c + u * (0.32 * math.sin(t1)) + Vector((0, 0, -0.32 + 0.32 * math.cos(t1))), 0.08, 0.08, up=tuple(n))


def corbel(F, a, z, w=0.8, out=0.9, steps=3, m=('kamien', 'kamien_jasny')):
    """Stepped stone corbel under z (top), standing out from face F."""
    hh = 0.55
    for k in range(steps):
        d = out * (k + 1) / steps
        zt = z - (steps - 1 - k) * hh
        F.blk(m[k % 2], a - w / 2, a + w / 2, zt - hh, zt, 0.0, d, sides=True, bottom=(k == 0), top=(k == steps - 1))


def machicolation(F, a0, a1, z, out=0.9, par_h=1.6, step=1.9, rng=None, merl=(1.4, 1.0, 1.6), back=True):
    """Corbels under a parapet that stands proud of the face (the gaps between corbels read as drop holes),
    then merlons on top. Returns the top of the merlons."""
    n = max(2, int(round((a1 - a0) / step)))
    for k in range(n + 1):
        a = a0 + 0.45 + (a1 - a0 - 0.9) * k / n
        corbel(F, a, z, 0.62, out, 2)
    zc = z
    # parapet: core + one course of blocks, a dark soffit over the drop holes
    poly('sadza', [F.pt(a0, zc, 0), F.pt(a1, zc, 0), F.pt(a1, zc, out), F.pt(a0, zc, out)], (0, 0, -1))
    F.blk('fuga', a0, a1, zc, zc + par_h, -0.2, out - 0.12, top=False, sides=True)
    if back:
        poly('kamien_ciemny', [F.pt(a0, zc + 0.05, -0.2), F.pt(a1, zc + 0.05, -0.2), F.pt(a1, zc + par_h, -0.2),
                               F.pt(a0, zc + par_h, -0.2)], -F.n)
    u = a0
    i = 0
    while u < a1 - 0.2:
        e = min(a1, u + rng.uniform(1.6, 2.6))
        if a1 - e < 0.8:
            e = a1
        mm = ('kamien', 'kamien_jasny', 'kamien_ciemny', 'kamien')[i % 4]
        F.blk(mm, u + 0.06, e - 0.06, zc + 0.06, zc + par_h - 0.06, out - 0.12, out + rng.uniform(0.0, 0.06))
        u = e
        i += 1
    # coping + merlons
    F.blk('kamien_jasny', a0 - 0.05, a1 + 0.05, zc + par_h, zc + par_h + 0.22, -0.3, out + 0.1, sides=True,
          bottom=False)
    zt = zc + par_h + 0.22
    mw, gap, mh = merl
    L = a1 - a0
    nm = max(1, int((L + gap) / (mw + gap)))
    pad = (L - (nm * mw + (nm - 1) * gap)) / 2
    for k in range(nm):
        u0 = a0 + pad + k * (mw + gap)
        mm = 'kamien' if k % 2 else 'kamien_jasny'
        h = mh * rng.uniform(0.94, 1.04)
        F.blk(mm, u0, u0 + mw, zt, zt + h, -0.15, out - 0.02, sides=True)
        poly(mm, [F.pt(u0, zt, -0.15), F.pt(u0 + mw, zt, -0.15), F.pt(u0 + mw, zt + h, -0.15),
                  F.pt(u0, zt + h, -0.15)], -F.n)
    return zt + mh


def roof_planes(E, T, bands=7, lip=0.16, soffit=None):
    """Roof from the eave ring E (4 corners, CCW from above) to the top ring T (same order, may be degenerate:
    a point = pyramid, a line = hip). Each band ends in a dark shingle lip (the course edge)."""
    c = sum((Vector(p) for p in E), Vector()) / 4
    offs = []
    for i in range(4):
        j = (i + 1) % 4
        lo0, lo1, hi0, hi1 = Vector(E[i]), Vector(E[j]), Vector(T[i]), Vector(T[j])
        a = lo1 - lo0
        b = (hi0 + hi1) / 2 - (lo0 + lo1) / 2
        nrm = a.cross(b).normalized()
        if nrm.dot(((lo0 + lo1) / 2 - c)) < 0 and nrm.z < 0:
            nrm = -nrm
        if nrm.z < 0:
            nrm = -nrm
        off = nrm * lip
        offs.append(off)
        for k in range(bands):
            t0, t1 = k / bands, (k + 1) / bands
            A0, A1 = lo0.lerp(hi0, t0), lo1.lerp(hi1, t0)
            B0, B1 = lo0.lerp(hi0, t1), lo1.lerp(hi1, t1)
            if (B1 - B0).length < 1e-3 and (A1 - A0).length < 1e-3:
                continue
            if (B1 - B0).length < 1e-3:
                poly(ROOF[0], [A0 + off, A1 + off, B0], nrm)
            else:
                poly(ROOF[0], [A0 + off, A1 + off, B1, B0], nrm)
            poly(ROOF[1], [A0, A1, A1 + off, A0 + off], (lo0 + lo1) / 2 - c + Vector((0, 0, -0.5)))
    for i in range(4):      # R38: the hips, open between two raised courses (the sky showed through)
        lo, hi, o0, o1 = Vector(E[i]), Vector(T[i]), offs[i - 1], offs[i]
        for k in range(bands):
            A, B = lo.lerp(hi, k / bands), lo.lerp(hi, (k + 1) / bands)
            poly(ROOF[0], [A + o0, A + o1, B], o0 + o1)
    if soffit:   # underside from the eave ring in to the wall ring
        W = [Vector(p) for p in soffit]
        for i in range(4):
            j = (i + 1) % 4
            poly('deski', [Vector(E[i]), Vector(E[j]), W[j], W[i]], (0, 0, -1))


def roof_strip(lo0, lo1, hi0, hi1, bands=5, lip=0.16, up_hint=(0, 0, 1)):
    """One roof plane between an eave line and a ridge line."""
    lo0, lo1, hi0, hi1 = Vector(lo0), Vector(lo1), Vector(hi0), Vector(hi1)
    nrm = (lo1 - lo0).cross(hi0 - lo0).normalized()
    if nrm.dot(Vector(up_hint)) < 0:
        nrm = -nrm
    off = nrm * lip
    down = (lo0 - hi0).normalized()
    poly('deski', [lo0, lo1, hi1, hi0], -nrm)      # R38: the underside, seen from the street below the eaves
    for k in range(bands):
        t0, t1 = k / bands, (k + 1) / bands
        A0, A1 = lo0.lerp(hi0, t0), lo1.lerp(hi1, t0)
        B0, B1 = lo0.lerp(hi0, t1), lo1.lerp(hi1, t1)
        poly(ROOF[0], [A0 + off, A1 + off, B1, B0], nrm)
        poly(ROOF[1], [A0, A1, A1 + off, A0 + off], down - nrm * 0.2)


def lancet(F, a, z, w=1.5, h=3.0, lit=True, pointed=True):
    """Stone-framed window: two slim vertical mullions (never one cross bar), Neon glass or closed shutters.
    Returns the ashlar hole."""
    zs = z + h - (w * 0.55 if pointed else 0.0)
    out = [(a - w / 2, z), (a + w / 2, z), (a + w / 2, zs)]
    if pointed:
        out += [(a + w * 0.3, zs + w * 0.33), (a, zs + w * 0.55), (a - w * 0.3, zs + w * 0.33)]
    else:
        out += [(a + w / 2, z + h)]
        out += [(a - w / 2, z + h)]
    out += [(a - w / 2, zs)]
    poly('okna' if lit else 'okiennice', [F.pt(x, zz, 0.03) for x, zz in out], F.n)
    if lit:
        for s in (-1, 1):
            F.blk('kamien_jasny', a + s * w / 6 - 0.07, a + s * w / 6 + 0.07, z, zs, 0.03, 0.16, sides=True)
    else:
        F.blk('belki', a - 0.04, a + 0.04, z, zs + (w * 0.5 if pointed else 0), 0.03, 0.09)   # shutter split
        for zz in (z + h * 0.25, z + h * 0.62):
            F.blk('metal', a - w * 0.42, a + w * 0.42, zz, zz + 0.12, 0.03, 0.1)
    # frame: jambs, sill, head
    for s in (-1, 1):
        zz, k = z, 0
        while zz < zs - 0.1:
            hh = min(1.0, zs - zz)
            ww = 0.55 if k % 2 == 0 else 0.4
            a0 = a + s * w / 2
            F.blk('kamien_jasny' if k % 2 == 0 else 'kamien', min(a0, a0 + s * ww), max(a0, a0 + s * ww), zz + 0.03,
                  zz + hh - 0.03, 0.0, 0.34, sides=True)
            zz += hh
            k += 1
    F.blk('kamien_jasny', a - w / 2 - 0.45, a + w / 2 + 0.45, z - 0.38, z, 0.0, 0.5, sides=True, bottom=True)
    top = zs + (w * 0.55 if pointed else 0.0)
    if pointed:
        hd = [(a - w / 2 - 0.5, zs - 0.05), (a - w / 2, zs - 0.05), (a - w * 0.3, zs + w * 0.33), (a, zs + w * 0.55),
              (a + w * 0.3, zs + w * 0.33), (a + w / 2, zs - 0.05), (a + w / 2 + 0.5, zs - 0.05),
              (a + w / 2 + 0.5, top + 0.45), (a - w / 2 - 0.5, top + 0.45)]
        prism_face(F, hd, 0.0, 0.32, 'kamien_jasny')
    else:
        F.blk('kamien_jasny', a - w / 2 - 0.5, a + w / 2 + 0.5, top, top + 0.55, 0.0, 0.34, sides=True, bottom=True)
    return (a - w / 2 - 0.7, a + w / 2 + 0.7, z - 0.5, top + 0.6)


def prism_face(F, pts, d0, d1, m):
    """Outline (a, z) on face F extruded from d0 to d1 (front + rim faces)."""
    poly(m, [F.pt(a, z, d1) for a, z in pts], F.n)
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        q = [F.pt(a[0], a[1], d0), F.pt(b[0], b[1], d0), F.pt(b[0], b[1], d1), F.pt(a[0], a[1], d1)]
        ex, ez = b[0] - a[0], b[1] - a[1]
        nn = Vector((ez, -ex))
        if nn.dot(Vector(((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cz))) < 0:
            nn = -nn
        poly(m, q, F.u * nn.x + Vector((0, 0, nn.y)))


def slit(F, a, z, h=2.4, glow=False):
    """Plain arrow slit (vertical only, no cross-piece). v3: never lit, frame two shades darker."""
    if V3:
        glow = False
    jamb, head = ('kamien', 'kamien_ciemny') if V3 else ('kamien_jasny', 'kamien_jasny')
    F.blk('okna' if glow else 'sadza', a - 0.17, a + 0.17, z, z + h, 0.0, 0.03)
    for s in (-1, 1):
        F.blk(jamb, a + s * 0.17 - (0.4 if s < 0 else 0), a + s * 0.17 + (0.4 if s > 0 else 0), z - 0.2,
              z + h + 0.2, 0.0, 0.3, sides=True)
    F.blk(head, a - 0.6, a + 0.6, z + h + 0.2, z + h + 0.65, 0.0, 0.3, sides=True, bottom=True)
    F.blk(head, a - 0.6, a + 0.6, z - 0.6, z - 0.2, 0.0, 0.36, sides=True)
    return (a - 0.8, a + 0.8, z - 0.8, z + h + 0.8)


def lantern_on_corbel(F, a, z):
    """Iron lantern standing on a stepped stone corbel (no hanging arm); a soot mark over it."""
    corbel(F, a, z, 0.9, 1.05, 3)
    lantern_box(F.pt(a, z + 0.42, 0.62) + Vector((0, 0, 0.0)), 1.15)
    poly('sadza', [F.pt(a - 0.45, z + 1.3, 0.25), F.pt(a + 0.45, z + 1.3, 0.25), F.pt(a + 0.25, z + 3.4, 0.25),
                   F.pt(a - 0.25, z + 3.4, 0.25)], F.n)


def banner(F, a, ztop, w=4.0, h=10.0, d=0.45):
    """Town banner hung flat on a face from an iron rod (two short wall brackets): folds, swallowtail, gold
    bands and a gold lozenge."""
    beam('metal', F.pt(a - w / 2 - 0.35, ztop + 0.15, d), F.pt(a + w / 2 + 0.35, ztop + 0.15, d), 0.13, 0.13)
    for s in (-1, 1):
        beam('metal', F.pt(a + s * (w / 2 + 0.15), ztop + 0.15, 0.0), F.pt(a + s * (w / 2 + 0.15), ztop + 0.15, d),
             0.12, 0.12)
        lathe('zloto', F.pt(a + s * (w / 2 + 0.45), ztop + 0.15, d) - Vector((0, 0, 0.18)),
              [(0.0, 0.0), (0.18, 0.08), (0.18, 0.28), (0.0, 0.36)], 6, False, False, rot=tuple(
                  F.u.to_track_quat('Z', 'Y').to_euler()))
    nf = 4
    tail = 1.6
    for k in range(nf):
        t0, t1 = k / nf, (k + 1) / nf
        a0, a1 = a - w / 2 + w * t0, a - w / 2 + w * t1
        zb0 = ztop - h + tail * (1 - abs(2 * t0 - 1))
        zb1 = ztop - h + tail * (1 - abs(2 * t1 - 1))
        dd0 = d + (0.12 if k % 2 else -0.08)
        dd1 = d + (0.12 if (k + 1) % 2 else -0.08)
        poly('sztandar', [F.pt(a0, zb0, dd0 - 0.05), F.pt(a1, zb1, dd1 - 0.05), F.pt(a1, ztop, dd1 - 0.05),
                          F.pt(a0, ztop, dd0 - 0.05)], F.n)
        for (zz0, zz1) in ((ztop - 1.0, ztop - 1.45), (zb0 + 1.0, zb0 + 1.4)):
            z0b, z1b = (zz0, zz1) if k < nf / 2 else (zz0 + (zb1 - zb0) * 0, zz1)
            poly('zloto', [F.pt(a0, min(zz0, zz1), dd0 + 0.0), F.pt(a1, min(zz0, zz1) + (zb1 - zb0) * (
                1 if zz0 < ztop - 2 else 0), dd1), F.pt(a1, max(zz0, zz1) + (zb1 - zb0) * (1 if zz0 < ztop - 2 else 0),
                                                       dd1), F.pt(a0, max(zz0, zz1), dd0)], F.n)
    zc = ztop - h * 0.45
    r = w * 0.2
    poly('zloto', [F.pt(a, zc - r * 1.3, d + 0.14), F.pt(a + r, zc, d + 0.14), F.pt(a, zc + r * 1.3, d + 0.14),
                   F.pt(a - r, zc, d + 0.14)], F.n)
    poly('sztandar', [F.pt(a, zc - r * 0.6, d + 0.17), F.pt(a + r * 0.45, zc, d + 0.17),
                      F.pt(a, zc + r * 0.6, d + 0.17), F.pt(a - r * 0.45, zc, d + 0.17)], F.n)


def shield_outline(a, z0, w, h, k=6):
    """Heater shield (a, z): flat top at z0 + h, straight sides, curving to a point at z0."""
    zc = z0 + h * 0.55
    right = [(a + w / 2 * math.cos(math.pi / 2 * i / k), zc - (zc - z0) * math.sin(math.pi / 2 * i / k))
             for i in range(k + 1)]
    left = [(2 * a - x, z) for x, z in right[:-1]][::-1]
    return [(a - w / 2, z0 + h), (a + w / 2, z0 + h)] + right[:-1] + [(a, z0)] + left


def town_shield(F, a, z0, w=3.6, h=4.4):
    """Carved stone plaque with the town shield: blue field, gold border, an upright gold key (bow at the top,
    bit to one side: no cross)."""
    pl = 0.5
    F.blk('kamien_jasny', a - w / 2 - pl, a + w / 2 + pl, z0 - pl, z0 + h + pl, 0.0, 0.35, sides=True, bottom=True)
    F.blk('kamien', a - w / 2 - pl - 0.25, a + w / 2 + pl + 0.25, z0 + h + pl, z0 + h + pl + 0.4, 0.0, 0.55,
          sides=True, bottom=True)   # hood moulding
    prism_face(F, shield_outline(a, z0, w, h), 0.35, 0.55, 'zloto')
    prism_face(F, shield_outline(a, z0 + 0.3, w - 0.5, h - 0.45), 0.55, 0.62, 'herb')
    # key: bow ring
    zb = z0 + h - 1.15
    rr, k = 0.5, 8
    for i in range(k):
        t0, t1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
        p0 = (a + rr * math.cos(t0), zb + rr * math.sin(t0))
        p1 = (a + rr * math.cos(t1), zb + rr * math.sin(t1))
        beam('zloto', F.pt(p0[0], p0[1], 0.7), F.pt(p1[0], p1[1], 0.7), 0.2, 0.14, up=tuple(F.n))
    zs1 = zb - rr
    zs0 = z0 + 1.05
    F.blk('zloto', a - 0.1, a + 0.1, zs0, zs1, 0.62, 0.78, sides=True, bottom=True)       # shaft
    F.blk('zloto', a + 0.1, a + 0.62, zs0, zs0 + 0.26, 0.62, 0.78, sides=True, bottom=True)   # bit, lower tooth
    F.blk('zloto', a + 0.1, a + 0.48, zs0 + 0.42, zs0 + 0.66, 0.62, 0.78, sides=True, bottom=True)   # upper tooth
    return (a - w / 2 - pl - 0.4, a + w / 2 + pl + 0.4, z0 - pl - 0.2, z0 + h + pl + 0.6)


def finial(x, y, z, h=3.4, pennant=None):
    """Iron spike with a gilt ball; an optional pennant (direction (dx, dy)) near the top.
    v3: the ball sits on top of the spike under a short iron point (no mid-shaft knob that reads as a cross-bar)."""
    tube('metal', (x, y, z - 0.6), (x, y, z + h), 0.13, 5)
    if V3:
        lathe('zloto', (x, y, z + h + 0.3), [(0.0, -0.36), (0.3, -0.22), (0.38, 0.0), (0.3, 0.22), (0.0, 0.36)], 6,
              False, False)
        tube('metal', (x, y, z + h + 0.6), (x, y, z + h + 1.5), 0.16, 4, r1=0.0)
    else:
        lathe('zloto', (x, y, z + h * 0.42), [(0.0, -0.32), (0.3, -0.18), (0.32, 0.0), (0.3, 0.18), (0.0, 0.32)], 6,
              False, False)
        tube('metal', (x, y, z + h), (x, y, z + h + 0.9), 0.14, 4, r1=0.0)
    if pennant:
        dx, dy = pennant
        p0 = Vector((x, y, z + h - 0.2))
        p1 = Vector((x, y, z + h - 1.5))
        tip = Vector((x + dx * 3.2, y + dy * 3.2, z + h - 0.95))
        mid = Vector((x + dx * 1.6, y + dy * 1.6, z + h - 0.75))
        nrm = Vector((-dy, dx, 0))
        for s in (1, -1):
            poly('sztandar', [p1, mid + nrm * 0.12 - Vector((0, 0, 0.45)), tip, mid + nrm * 0.12 + Vector((0, 0, 0.5)),
                              p0], nrm * s)


def half_timber(F, a0, a1, z0, z1, bays, rng, win_z=1.9, win_h=2.5, win_w=1.9):
    """Plastered timber-frame wall on face F (posts, sill, head). bays: list of 'brace_l', 'brace_r', 'lit',
    'shut', 'rail'. Rails sit at different heights in neighbouring bays and braces only in the end bays, so no beam
    ever makes a cross."""
    poly('tynk', [F.pt(a0, z0, 0), F.pt(a1, z0, 0), F.pt(a1, z1, 0), F.pt(a0, z1, 0)], F.n)
    bw = (a1 - a0) / len(bays)
    B, D = 0.38, 0.24
    F.blk('belki', a0 - 0.1, a1 + 0.1, z0, z0 + 0.5, 0.0, D + 0.04, sides=True, bottom=True)
    F.blk('belki', a0 - 0.1, a1 + 0.1, z1 - 0.45, z1, 0.0, D + 0.04, sides=True, bottom=True)
    for k in range(len(bays) + 1):
        a = a0 + bw * k
        aa0 = max(a0, a - B / 2) if k else a0
        aa1 = min(a1, a + B / 2) if k < len(bays) else a1
        F.blk('belki', aa0 + jit(rng, 0.03), aa1 + jit(rng, 0.03), z0 + 0.5, z1 - 0.45, 0.0, D, sides=True)
    for k, kind in enumerate(bays):
        b0, b1 = a0 + bw * k + B / 2, a0 + bw * (k + 1) - B / 2
        am = (b0 + b1) / 2
        if kind in ('lit', 'shut'):
            zw0, zw1 = z0 + win_z, z0 + win_z + win_h
            F.blk('belki', b0, b1, zw0 - 0.32, zw0, 0.0, D, sides=False)
            F.blk('belki', b0, b1, zw1, zw1 + 0.32, 0.0, D, sides=False)
            ww = min(win_w, b1 - b0 - 0.5)
            if kind == 'lit':
                F.blk('okna', am - ww / 2, am + ww / 2, zw0, zw1, 0.0, 0.03)
                for s in (-1, 1):
                    F.blk('belki', am + s * ww / 6 - 0.07, am + s * ww / 6 + 0.07, zw0, zw1, 0.03, 0.14)
                F.blk('belki', am - ww / 2 - 0.15, am + ww / 2 + 0.15, zw0 - 0.2, zw0 + 0.05, 0.0, 0.42, sides=True)
                # flower box under some lit windows (red and yellow, a warm accent)
                if rng.random() < 0.6:
                    F.blk('deski', am - ww / 2, am + ww / 2, zw0 - 0.75, zw0 - 0.2, 0.0, 0.6, sides=True, bottom=True)
                    for i in range(4):
                        F.blk('kwiaty1' if i % 2 else 'kwiaty2', am - ww / 2 + 0.1 + i * (ww - 0.2) / 4,
                              am - ww / 2 + 0.1 + (i + 1) * (ww - 0.2) / 4 - 0.05, zw0 - 0.2, zw0 + 0.12, 0.1, 0.55)
            else:
                for s in (-1, 1):   # closed shutters, slate blue
                    F.blk('okiennice', am + (0.02 if s > 0 else -ww / 2), am + (ww / 2 if s > 0 else -0.02), zw0, zw1,
                          0.0, 0.12)
                    F.blk('metal', am + (0.1 if s > 0 else -ww / 2 + 0.1), am + (ww / 2 - 0.1 if s > 0 else -0.1),
                          zw0 + 0.5, zw0 + 0.62, 0.12, 0.17)
                    F.blk('metal', am + (0.1 if s > 0 else -ww / 2 + 0.1), am + (ww / 2 - 0.1 if s > 0 else -0.1),
                          zw1 - 0.62, zw1 - 0.5, 0.12, 0.17)
        elif kind in ('brace_l', 'brace_r'):
            lo = (b0 + 0.1, z0 + 0.55) if kind == 'brace_l' else (b1 - 0.1, z0 + 0.55)
            hi = (b1 - 0.1, z1 - 0.5) if kind == 'brace_l' else (b0 + 0.1, z1 - 0.5)
            beam('belki', F.pt(lo[0], lo[1], D / 2), F.pt(hi[0], hi[1], D / 2), B * 0.9, D, up=tuple(F.n))
        elif kind == 'rail':
            zr = (z0 + z1) / 2 + 0.3
            F.blk('belki', b0, b1, zr - 0.18, zr + 0.18, 0.0, D * 0.9)


def rect_core(x0, x1, y0, y1, z0, z1, skip=('-z',)):
    bx('fuga', x0, x1, y0, y1, z0, z1, skip=skip)


def plinth(faces, rng, z1=3.4):
    """Battered plinth: two set-back courses of dark stone in front of each (Face, a0, a1) entry."""
    global PAL
    for (F, a0, a1, ext0, ext1) in faces:
        for (za, zb, d) in ((0.0, z1 / 2, 0.9), (z1 / 2, z1, 0.45)):
            F2 = Face(F.pt(0, 0, d), F.u, F.n)
            e0 = a0 - (d if ext0 else 0.0)
            e1 = a1 + (d if ext1 else 0.0)
            poly('fuga', [F2.pt(e0, za, 0), F2.pt(e1, za, 0), F2.pt(e1, zb, 0), F2.pt(e0, zb, 0)], F.n)
            poly('kamien_cokol', [F2.pt(e0, zb, 0), F2.pt(e1, zb, 0), F2.pt(e1, zb, -d), F2.pt(e0, zb, -d)],
                 (0, 0, 1))
            PAL = (['kamien_cokol3', 'kamien_cokol', 'kamien_cokol', 'kamien_cokol_br'] if V3 else
                   ['kamien_cokol', 'kamien_cokol', 'kamien_ciemny2'])
            ashlar(F2, lambda q, w: (e0, e1), za, zb, rng, size=(3.0, 1.7), depth=0.18, quoins=(ext0, ext1))
            PAL = []
            for s, ext in ((-1, ext0), (1, ext1)):
                if not ext:
                    continue
                ae = e0 if s < 0 else e1
                poly('kamien_cokol', [F2.pt(ae, za, 0), F2.pt(ae, za, -d), F2.pt(ae, zb, -d), F2.pt(ae, zb, 0)],
                     F.u * s)
        # moss at the foot
        for _ in range(int((a1 - a0) / 3)):
            u = rng.uniform(a0, a1 - 1.5)
            F2 = Face(F.pt(0, 0, 0.9), F.u, F.n)
            F2.blk('mech', u, u + rng.uniform(0.8, 2.2), 0.0, rng.uniform(0.35, 0.7), 0.15, 0.27, sides=True)


def streaks(F, rng, a0, a1, ztop, n=3, d=0.4, L=(3.0, 7.0), wr=(0.35, 0.7)):
    """Rain streaks running down from a ledge: tapered dark quads (v3: darker, wider at the top)."""
    for _ in range(n):
        u = rng.uniform(a0 + 0.5, a1 - 1.0)
        ln = rng.uniform(*L)
        w = rng.uniform(*wr)
        if V3:
            poly('zaciek', [F.pt(u + w * 0.3, ztop - ln, d), F.pt(u + w * 0.55, ztop - ln, d),
                            F.pt(u + w, ztop, d), F.pt(u, ztop, d)], F.n)
        else:
            poly('smuga', [F.pt(u, ztop - ln, d), F.pt(u + w * 0.6, ztop - ln, d), F.pt(u + w, ztop, d),
                           F.pt(u, ztop, d)], F.n)


def portcullis(cx, hw, spring, r, y, zbot, pitch=1.0):
    """Raised portcullis: vertical bars off the centre line (none at x = cx), three cross rails, spikes."""
    k = 0
    xs = []
    x = cx + pitch / 2
    while x < cx + hw - 0.2:
        xs += [x, 2 * cx - x]
        x += pitch
    for x in xs:
        zt = arch_z(x, cx, hw, spring, r) + 0.3
        if zt <= zbot + 0.3:
            continue
        box('zelazo', (x, y, (zbot + zt) / 2), (0.22, 0.22, zt - zbot))
        lathe('zelazo', (x, y, zbot - 0.55), [(0.0, 0.0), (0.16, 0.55)], 4, False, True, a0=math.pi / 4)
    for z in (zbot + 0.5, zbot + 1.6, zbot + 2.7):
        x0 = min(xs) if xs else cx
        hwz = math.sqrt(max(0.0, (r) ** 2 - (z - spring) ** 2)) - (r - hw) - 0.15
        if hwz <= 0.5:
            continue
        box('zelazo', (cx, y + 0.18, z + 0.1), (2 * hwz, 0.14, 0.24))


def gate_leaves(cx, hw, y0, y1, h=8.0, th=0.36, inset=0.38):
    """Both leaves swung open flat against the passage walls (planks + horizontal iron straps)."""
    for s in (-1, 1):
        x = cx + s * (hw - inset - th / 2)
        box('drzwi', (x, (y0 + y1) / 2, h / 2), (th, y1 - y0, h))
        for z in (1.0, h * 0.5, h - 1.0):
            box('metal', (x - s * 0.04, (y0 + y1) / 2, z), (th + 0.08, y1 - y0 - 0.3, 0.26))
        for yy in (y0 + 0.4, y1 - 0.4):
            box('metal', (x - s * 0.24, yy, h * 0.5), (0.1, 0.12, 0.6))   # hinge pins on the passage side


def paving(x0, x1, y0, y1, rng, z=0.0, s=(2.2, 1.8)):
    y = y0
    row = 0
    while y < y1 - 0.2:
        h = min(s[1] * rng.uniform(0.85, 1.15), y1 - y)
        x = x0 - (s[0] * 0.5 if row % 2 else 0)
        while x < x1 - 0.2:
            w = s[0] * rng.uniform(0.8, 1.2)
            xa, xb = max(x, x0), min(x + w, x1)
            if xb - xa > 0.3:
                zz = z + 0.05 + rng.uniform(-0.02, 0.02)
                poly('plyty', [(xa + 0.07, y + 0.07, zz), (xb - 0.07, y + 0.07, zz), (xb - 0.07, y + h - 0.07, zz),
                               (xa + 0.07, y + h - 0.07, zz)], (0, 0, 1))
            x += w
        y += h
        row += 1
    poly('fuga', [(x0, y0, z + 0.01), (x1, y0, z + 0.01), (x1, y1, z + 0.01), (x0, y1, z + 0.01)], (0, 0, 1))


def wheel_guard(x, y):
    lathe('kamien_ciemny', (x, y, 0), [(0.55, 0), (0.55, 0.7), (0.4, 1.1), (0.0, 1.25)], 6, False, False)


def stone_face(F, a0, a1, z0, z1, rng, holes=(), quoins=(True, True), core=True, extent=None, size=(3.3, 1.75),
               stains=()):
    if core:
        poly('fuga', [F.pt(a0, z0), F.pt(a1, z0), F.pt(a1, z1), F.pt(a0, z1)], F.n)
    ashlar(F, extent or (lambda za, zb: (a0, a1)), z0, z1, rng, holes=holes, quoins=quoins, size=size, stains=stains)

def octa_face(c, r, i, n=8, a0=math.pi / 8):
    t0, t1 = a0 + 2 * math.pi * i / n, a0 + 2 * math.pi * (i + 1) / n
    p0 = Vector((c[0] + r * math.cos(t0), c[1] + r * math.sin(t0), 0))
    p1 = Vector((c[0] + r * math.cos(t1), c[1] + r * math.sin(t1), 0))
    u = (p1 - p0)
    L = u.length
    u.normalize()
    nrm = Vector((u.y, -u.x, 0))
    return Face(p0, u, nrm), L



# ================================================================================================ furtka kit
# sitting hare in profile, facing +a, base at z 0, about 1.34 high (outline order is consistent, no self-crossing)
HARE = [(-0.55, 0.0), (0.30, 0.0), (0.56, 0.02), (0.56, 0.10), (0.36, 0.14), (0.38, 0.40), (0.50, 0.54),
        (0.66, 0.58), (0.64, 0.68), (0.50, 0.80), (0.44, 0.84), (0.32, 1.32), (0.24, 1.32), (0.34, 0.86),
        (0.28, 0.86), (0.10, 1.28), (0.03, 1.26), (0.18, 0.80), (0.12, 0.70), (-0.20, 0.64), (-0.48, 0.50),
        (-0.60, 0.32), (-0.72, 0.36), (-0.74, 0.22), (-0.62, 0.16), (-0.60, 0.06)]


def prism2(F, pts, d0, d1, m, back=False, rim=True):
    """Outline (a, z) on face F extruded from d0 to d1; rim normals from the outline's winding (concave-safe)."""
    poly(m, [F.pt(a, z, d1) for a, z in pts], F.n)
    if back:
        poly(m, [F.pt(a, z, d0) for a, z in pts], -F.n)
    if not rim:
        return
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        ex, ez = b[0] - a[0], b[1] - a[1]
        o = (ez, -ex) if area > 0 else (-ez, ex)
        poly(m, [F.pt(a[0], a[1], d0), F.pt(b[0], b[1], d0), F.pt(b[0], b[1], d1), F.pt(a[0], a[1], d1)],
             F.u * o[0] + Vector((0, 0, o[1])))


def hare(F, a, z, h, facing, d0, d1, m, back=False, eye=True):
    pts = [(a + facing * x * h, z + y * h) for x, y in HARE]
    prism2(F, pts, d0, d1, m, back)
    if eye:
        ea, ez = a + facing * 0.47 * h, z + 0.68 * h
        F.blk('sadza', ea - 0.05 * h, ea + 0.05 * h, ez - 0.04 * h, ez + 0.05 * h, d1, d1 + 0.03, top=False)
        if back:
            poly('sadza', [F.pt(ea - 0.05 * h, ez - 0.04 * h, d0 - 0.02), F.pt(ea + 0.05 * h, ez - 0.04 * h, d0 - 0.02),
                           F.pt(ea + 0.05 * h, ez + 0.05 * h, d0 - 0.02), F.pt(ea - 0.05 * h, ez + 0.05 * h, d0 - 0.02)],
                 -F.n)


def hare_plaque(F, a, z0, w=2.4, h=2.1, facing=1, fr=0.32, hood=True):
    """Carved sandstone hare on a dark stone panel with a light frame and a hood moulding. Returns the ashlar hole."""
    F.blk('kamien_jasny', a - w / 2 - fr, a + w / 2 + fr, z0 - fr, z0 + h + fr, 0.0, 0.3, sides=True,
          bottom=True)
    if not hood:
        F.blk('kamien_ciemny2', a - w / 2, a + w / 2, z0, z0 + h, 0.3, 0.33, top=False)
        hh = min((h - 0.24) / 1.32, w / 1.5)
        hare(F, a + facing * 0.08 * hh, z0 + 0.18, hh, facing, 0.33, 0.55, 'piaskowiec')
        F.blk('piaskowiec', a - w / 2 + 0.12, a + w / 2 - 0.12, z0 + 0.04, z0 + 0.18, 0.33, 0.5)   # ground line
        return (a - w / 2 - fr - 0.12, a + w / 2 + fr + 0.12, z0 - fr - 0.15, z0 + h + fr + 0.15)
    F.blk('kamien', a - w / 2 - 0.5, a + w / 2 + 0.5, z0 + h + 0.32, z0 + h + 0.7, 0.0, 0.48, sides=True, bottom=True)
    F.blk('kamien_ciemny2', a - w / 2, a + w / 2, z0, z0 + h, 0.3, 0.33, top=False)
    hh = min(h * 0.78, w / 1.5)
    hare(F, a + facing * 0.08 * hh, z0 + 0.18, hh, facing, 0.33, 0.52, 'piaskowiec')
    F.blk('piaskowiec', a - w / 2 + 0.15, a + w / 2 - 0.15, z0 + 0.04, z0 + 0.18, 0.33, 0.5)   # ground line
    return (a - w / 2 - 0.65, a + w / 2 + 0.65, z0 - 0.5, z0 + h + 0.9)


def antler_trophy(F, a, z0, s=1.0, d=0.0):
    """Wooden heater plaque (point down) with a carved stag skull and a pair of antlers rising in a V/lyre (tines
    point up/forward; nothing horizontal through the middle: no cross). Returns the ashlar hole."""
    w, h = 2.8 * s, 3.3 * s
    prism_face(F, shield_outline(a, z0 - 0.15 * s, w + 0.35 * s, h + 0.3 * s), d, d + 0.22, 'rzezba')
    prism_face(F, shield_outline(a, z0, w, h), d + 0.22, d + 0.36, 'drzwi')
    zt = z0 + h - 0.35 * s                 # skull top
    sk = [(-0.42, 0.10), (0.42, 0.10), (0.50, -0.22), (0.30, -0.70), (0.17, -1.45), (-0.17, -1.45), (-0.30, -0.70),
          (-0.50, -0.22)]
    prism2(F, [(a + x * s, zt + y * s) for x, y in sk], d + 0.36, d + 0.7, 'rog')
    for sg in (-1, 1):                       # eye sockets, nostrils
        F.blk('sadza', a + sg * 0.2 * s - 0.09 * s, a + sg * 0.2 * s + 0.09 * s, zt - 0.52 * s, zt - 0.36 * s,
              d + 0.7, d + 0.72, top=False)
        F.blk('sadza', a + sg * 0.07 * s - 0.04 * s, a + sg * 0.07 * s + 0.04 * s, zt - 1.38 * s, zt - 1.28 * s,
              d + 0.7, d + 0.72, top=False)
    main = [(0.30, 0.0, 0.15), (0.90, 0.55, 0.35), (1.65, 1.25, 0.55), (2.15, 2.20, 0.65), (2.25, 3.25, 0.60),
            (1.85, 4.20, 0.45)]
    tines = [[(0.90, 0.55, 0.35), (0.75, 1.35, 0.85), (0.55, 1.95, 0.95)],
             [(1.65, 1.25, 0.55), (1.38, 2.10, 0.85), (1.28, 2.75, 0.85)],
             [(2.22, 2.85, 0.63), (2.85, 3.60, 0.70), (3.00, 4.20, 0.60)]]
    for sg in (-1, 1):
        P = lambda q: F.pt(a + sg * q[0] * s, zt + q[1] * s, d + 0.45 + q[2] * s)
        lathe('rog_ciemny', P(main[0]), [(0.0, -0.12 * s), (0.27 * s, 0.0), (0.0, 0.14 * s)], 6, False, False)  # burr
        n = len(main) - 1
        for i in range(n):
            tube('rog', P(main[i]), P(main[i + 1]), 0.2 * s - 0.11 * s * i / n, 5, True, 0.2 * s - 0.11 * s * (i + 1) / n)
        for tn in tines:
            for i in range(len(tn) - 1):
                r0 = 0.13 * s if i == 0 else 0.09 * s
                tube('rog', P(tn[i]), P(tn[i + 1]), r0, 4, True, 0.09 * s if i == 0 else 0.035 * s)
    return (a - 3.4 * s, a + 3.4 * s, z0 - 0.4, zt + 4.4 * s)


def weathervane(x, y, z, h=1.5):
    """Iron rod with a gilt ball and a flat gilt hare sitting on its top (no compass arms, no arrow)."""
    tube('metal', (x, y, z - 0.5), (x, y, z + 2.35), 0.1, 5)
    lathe('zloto', (x, y, z + 0.75), [(0.0, -0.3), (0.26, -0.18), (0.32, 0.0), (0.26, 0.18), (0.0, 0.3)], 6, False,
          False)
    F = Face((x, y, 0), (1, 0, 0), (0, -1, 0))
    hare(F, 0.1 * h, z + 2.1, h, 1, -0.05, 0.05, 'zloto', back=True)


def leaf(s, hw, y0, L, h, rng):
    """Plank leaf swung open flat against the passage wall on side s (hinge at y0): five planks of two tones,
    three horizontal iron straps with pointed ends and nail heads, a ring pull. No diagonal brace (no Z, no X)."""
    xw = s * (hw - 0.18)
    th = 0.36
    xi = xw - s * th                         # passage-facing side
    n = 5
    for k in range(n):
        ya, yb = y0 + L * k / n + 0.03, y0 + L * (k + 1) / n - 0.03
        zt = h + rng.uniform(-0.1, 0.06)
        bx('drzwi' if k % 2 else 'deski', min(xw, xi), max(xw, xi), ya, yb, 0.05, zt,
           skip=('-z', '+x' if s > 0 else '-x'))
    for zz in (1.1, h * 0.5, h - 1.1):
        ya, yb = y0 + 0.05, y0 + L - 0.7
        xs = xi - s * 0.07
        bx('zelazo', min(xi, xs), max(xi, xs), ya, yb, zz - 0.17, zz + 0.17, skip=('-z', '+x' if s > 0 else '-x'))
        F = Face((xs, y0, 0), (0, 1, 0), (-s, 0, 0))
        tip = [(yb - y0, zz - 0.17), (yb - y0 + 0.55, zz), (yb - y0, zz + 0.17)]
        poly('zelazo', [F.pt(p[0], p[1], 0.0) for p in tip], (-s, 0, 0))
        for k in range(4):
            yy = ya + 0.4 + k * (yb - ya - 0.8) / 3
            bx('metal', min(xs, xs - s * 0.08), max(xs, xs - s * 0.08), yy - 0.08, yy + 0.08, zz - 0.08, zz + 0.08,
               skip=('-z', '+x' if s > 0 else '-x'))
        bx('metal', min(xw, xw + s * 0.25), max(xw, xw + s * 0.25), y0 - 0.25, y0 + 0.05, zz - 0.22, zz + 0.22,
           skip=())                          # hinge pintle in the wall
    # ring pull near the free edge
    c = Vector((xi - s * 0.12, y0 + L - 0.9, h * 0.42))
    for k in range(6):
        t0, t1 = 2 * math.pi * k / 6, 2 * math.pi * (k + 1) / 6
        beam('zelazo', c + Vector((0, 0.32 * math.sin(t0), -0.32 + 0.32 * math.cos(t0))),
             c + Vector((0, 0.32 * math.sin(t1), -0.32 + 0.32 * math.cos(t1))), 0.08, 0.08, up=(s, 0, 0))


def parapet(F, a0, a1, z, rng, nm=None, back_d=0.9, tops=(1.3, 1.55, 3.1)):
    """Crenellated parapet standing on face F at height z (front at d 0.15, back at d -back_d)."""
    zb, zc, zm = z + tops[0], z + tops[1], z + tops[2]
    F.blk('kamien', a0, a1, z, zb, -back_d, 0.15, sides=True)
    F.blk('kamien_jasny', a0 - 0.05, a1 + 0.05, zb, zc, -back_d - 0.1, 0.28, sides=True, bottom=True)
    poly('kamien_ciemny', [F.pt(a0, z, -back_d), F.pt(a1, z, -back_d), F.pt(a1, zb, -back_d), F.pt(a0, zb, -back_d)],
         -F.n)
    W = a1 - a0
    nm = nm or max(1, int(W / 2.4))
    step = (W - 0.5) / nm
    for k in range(nm):
        u0 = a0 + 0.25 + k * step + 0.35
        u1 = u0 + step - 0.7
        hz = zm + rng.uniform(-0.12, 0.05)
        F.blk('kamien' if k % 2 else 'kamien_jasny', u0, u1, zc, hz, -back_d + 0.05, 0.12, sides=True)
        poly('kamien', [F.pt(u0, zc, -back_d + 0.05), F.pt(u1, zc, -back_d + 0.05), F.pt(u1, hz, -back_d + 0.05),
                        F.pt(u0, hz, -back_d + 0.05)], -F.n)
    return zm


def wall_piece(s, x0, x1, rng, merl=True):
    """Stub of the town wall (6 thick, 16 high) from the gatehouse (x0) to the slot end (x1), side s."""
    xa, xb = (x0, x1) if s > 0 else (-x1, -x0)
    W = xb - xa
    Ff = Face((xa, -3.0, 0), (1, 0, 0), (0, -1, 0))
    st = [(rng.uniform(0.9, W - 1.0), WALK, 1.1, rng.uniform(2.5, 4.0), 0.02) for _ in range(2)] if R3 else ()
    stone_face(Ff, 0.0, W, 0.0, WALK, rng, quoins=(False, False), size=(3.0, 1.7), stains=st)
    Fb = Face((xb, 3.0, 0), (-1, 0, 0), (0, 1, 0))
    stone_face(Fb, 0.0, W, 0.0, WALK, rng, quoins=(False, False), size=(3.0, 1.7))
    if not R3:
        streaks(Ff, rng, 0.3, W - 0.3, WALK - 0.2, 2)
    poly('plyty', [(xa, -2.1, WALK + 0.02), (xb, -2.1, WALK + 0.02), (xb, 2.3, WALK + 0.02), (xa, 2.3, WALK + 0.02)],
         (0, 0, 1))
    if merl:
        parapet(Ff, 0.0, W, WALK, rng, nm=max(1, int(W / 2.5)), back_d=0.9, tops=(1.2, 1.42, 2.9))
    Fb.blk('kamien', 0.0, W, WALK, WALK + 0.9, -0.7, 0.1, sides=True)
    Fb.blk('kamien_jasny', -0.05, W + 0.05, WALK + 0.9, WALK + 1.1, -0.8, 0.2, sides=True, bottom=True)


def woodpile(x0, x1, y, z=0.0, rows=3, rng=None):
    """Stacked firewood against a wall (logs along x, end grain to the side)."""
    r = 0.32
    for k in range(rows):
        n = int((x1 - x0) / 1.5)
        for i in range(2):
            yy = y + r + i * 2 * r * 0.95
            zz = z + r + k * 2 * r * 0.9
            for j in range(n):
                xa = x0 + j * 1.5 + rng.uniform(-0.1, 0.1)
                tube('drewno' if (i + j + k) % 3 else 'belki', (xa, yy, zz), (xa + 1.45, yy, zz), r * rng.uniform(0.85, 1.05),
                     5, True)


def lantern_post(x, y, h=4.0):
    """Stone post with a lantern standing on its cap (no arm)."""
    lathe('kamien_cokol3', (x, y, 0), [(0.75, 0.0), (0.75, 0.6), (0.55, 0.8)], 4, False, False, a0=math.pi / 4)
    bx('kamien', x - 0.42, x + 0.42, y - 0.42, y + 0.42, 0.8, h - 0.3, skip=('-z', '+z'))
    bx('kamien_jasny', x - 0.6, x + 0.6, y - 0.6, y + 0.6, h - 0.3, h, skip=())
    lantern_box(Vector((x, y, h + 0.45)), 1.15)


def turret_round(c, r, zg, ze, apex, rng, n=8, front=5):
    """Round (octagonal) stone turret up to the gallery floor zg; a timber gallery round it (struts, plank floor,
    plank parapet with battens, roof posts), the stone core up to the eave ze with a lit door, a slate cone, vane."""
    R = r + 1.0
    for i in range(n):
        F, L = octa_face(c, r, i, n)
        mid = F.pt(L / 2, 0)
        z0 = WALK if mid.y > -2.9 else 0.0
        poly('fuga', [F.pt(0, z0), F.pt(L, z0), F.pt(L, ze), F.pt(0, ze)], F.n)
        holes, holes2 = [], []
        if i == front:
            holes.append(lancet(F, L / 2, 9.5, 1.2, 2.6, lit=True))
            holes2.append(lancet(F, L / 2, zg + 0.45, 1.25, 1.9, lit=True, pointed=False))
        if i in (front - 1, front + 1):
            holes.append(slit(F, L / 2, 5.0 if i < front else 13.5, 2.2))
        if i == front + 2:
            holes.append(slit(F, L / 2, 9.0, 2.2))
        ashlar(F, lambda za, zb: (0.0, L), z0, zg, rng, holes=holes, size=(2.2, 1.55))
        ashlar(F, lambda za, zb: (0.0, L), zg, ze, rng, holes=holes2, size=(2.0, 1.4), keep=0.9)
        if i in (front - 1, front, front + 1):
            streaks(F, rng, 0.0, L, zg - 2.3, 1, 0.4, (2.0, 5.0), (0.3, 0.55))
    # gallery: struts from the stone to the floor edge at every corner
    for i in range(n):
        t = math.pi / 8 + 2 * math.pi * i / n
        d = Vector((math.cos(t), math.sin(t), 0))
        beam('belki', Vector((c[0], c[1], zg - 2.4)) + d * (r - 0.1), Vector((c[0], c[1], zg - 0.4)) + d * (R - 0.35),
             0.26, 0.26)
    lathe('deski', (c[0], c[1], 0), [(r - 0.05, zg - 0.4), (R, zg - 0.4), (R, zg), (r, zg)], n, False, False,
          a0=math.pi / 8)
    lathe('deski', (c[0], c[1], 0), [(R - 0.08, zg), (R - 0.08, zg + 1.25)], n, False, False, a0=math.pi / 8)
    lathe('drzwi', (c[0], c[1], 0), [(R - 0.26, zg + 1.25), (R - 0.26, zg)], n, False, False, a0=math.pi / 8)
    lathe('belki', (c[0], c[1], 0), [(R + 0.06, zg + 1.2), (R + 0.06, zg + 1.48), (R - 0.36, zg + 1.48)], n, False,
          False, a0=math.pi / 8)
    for k in range(2 * n):                   # battens on the plank parapet (vertical only)
        t = 2 * math.pi * (k + 0.5) / (2 * n) + math.pi / 8
        rr = (R - 0.02) * math.cos(math.pi / n) / math.cos(((t - math.pi / 8) % (2 * math.pi / n)) - math.pi / n)
        p = Vector((c[0] + rr * math.cos(t), c[1] + rr * math.sin(t), 0))
        box('belki', (p.x, p.y, zg + 0.6), (0.16, 0.16, 1.15), (0, 0, t))
    for i in range(n):                       # roof posts on the corners
        t = math.pi / 8 + 2 * math.pi * i / n
        p = Vector((c[0] + (R - 0.18) * math.cos(t), c[1] + (R - 0.18) * math.sin(t), 0))
        box('belki', (p.x, p.y, (zg + 1.48 + ze) / 2), (0.3, 0.3, ze - zg - 1.48), (0, 0, t))
    # slate cone with shingle lips, soffit, vane
    bands = 6
    R0 = R + 0.55
    for k in range(bands):
        t0, t1 = k / bands, (k + 1) / bands
        ra, za = R0 * (1 - t0), ze + (apex - ze) * t0
        rb, zb = R0 * (1 - t1), ze + (apex - ze) * t1
        lathe(ROOF[1], (c[0], c[1], 0), [(ra + 0.16, za - 0.16), (ra + 0.16, za)], n, False, False, a0=math.pi / 8)
        lathe(ROOF[0], (c[0], c[1], 0), [(ra + 0.16, za), (rb, zb)], n, False, False, a0=math.pi / 8)
    lathe('deski', (c[0], c[1], 0), [(R0 + 0.16, ze - 0.16), (r - 0.3, ze + 0.1)], n, False, False, a0=math.pi / 8)
    weathervane(c[0], c[1], apex - 0.2, 1.8)


def paving_all(rng, x0, x1, y0, y1):
    paving(x0, x1, y0, y1, rng)


# ================================================================================================ v1
P1 = dict(hw=6.0, spring=8.0, gx=10.0, gf=-5.0, gb=4.0, zt=21.0, ridge=28.6, fe=(-4.2, 21.1))


def gatehouse_v1(rng):
    hw, sp, gx, gf, gb, zt = P1['hw'], P1['spring'], P1['gx'], P1['gf'], P1['gb'], P1['zt']
    r = hw
    W = 2 * gx
    rz = P1['ridge']
    fy, fz = P1['fe']
    k = (rz - fz) / (0.0 - fy)               # roof slope (rise per run)
    bz_wall = rz - k * gb                    # roof height over the back wall line
    # ---------------- front (outside)
    Ff = Face((-gx, gf, 0), (1, 0, 0), (0, -1, 0))
    arch_core(Ff, 0.0, W, 0.0, zt, gx, hw, sp, r)
    holes = arch_holes(gx, hw, sp, r, 1.1)
    holes.append(antler_trophy(Ff, gx, 15.95, 0.92))
    for s in (-1, 1):
        holes.append(hare_plaque(Ff, gx + s * 5.75, 14.0, 2.3, 2.0, facing=-s))
        al = gx + s * 8.3
        holes.append((al - 0.85, al + 0.85, 4.4, 9.8))
        lantern_on_corbel(Ff, al, 6.2)
    ashlar(Ff, lambda za, zb: (0.0, W), 0.0, zt, rng, holes=holes, quoins=(True, True))
    arch_ring(Ff, gx, hw, sp, r, ring=1.1, depth=0.42, n=5)
    streaks(Ff, rng, 0.6, 3.2, zt - 0.2, 2)
    streaks(Ff, rng, 16.8, 19.4, zt - 0.2, 2)
    parapet(Ff, 0.0, W, zt, rng, nm=8)
    for s in (-1, 1):
        wheel_guard(s * (hw + 0.7), gf - 0.6)
    # ---------------- back (town)
    zbk = bz_wall - 0.2
    Fb = Face((gx, gb, 0), (-1, 0, 0), (0, 1, 0))
    arch_core(Fb, 0.0, W, 0.0, zbk, gx, hw, sp, r)
    hb = arch_holes(gx, hw, sp, r, 1.1)
    aL, aR = fa(Fb, -8.4, gb), fa(Fb, 8.3, gb)
    hb.append(lancet(Fb, aL, 11.6, 1.4, 2.8, lit=True))
    hb.append((aL - 0.85, aL + 0.85, 4.4, 9.8))
    lantern_on_corbel(Fb, aL, 6.2)
    hb.append((aR - 1.9, aR + 1.9, -1.0, 5.9))
    hb.append(lancet(Fb, aR, 12.2, 1.4, 2.8, lit=False))
    hb.append(lancet(Fb, gx, 16.9, 1.3, 2.4, lit=True))
    ashlar(Fb, lambda za, zb: (0.0, W), 0.0, zbk, rng, holes=hb, quoins=(True, True))
    door(Fb, aR, 2.6, 4.9, 0.0)
    arch_ring(Fb, gx, hw, sp, r, ring=1.1, depth=0.42, n=5)
    streaks(Fb, rng, 0.6, W - 0.6, zbk - 0.2, 3)
    bx('belki', -gx - 0.1, gx + 0.1, gb - 0.4, gb + 0.25, zbk, bz_wall + 0.1, skip=('-z',))   # wall plate
    for s in (-1, 1):
        wheel_guard(s * (hw + 0.7), gb + 0.6)
    # ---------------- sides with gables (x = +-gx)
    D = gb - gf
    for s in (-1, 1):
        if s > 0:
            Fs = Face((gx, gf, 0), (0, 1, 0), (1, 0, 0))
        else:
            Fs = Face((-gx, gb, 0), (0, -1, 0), (-1, 0, 0))
        af, ab_ = fa(Fs, s * gx, fy), fa(Fs, s * gx, gb)       # a of the front roof foot, of the back wall
        ar = fa(Fs, s * gx, 0.0)
        a_front0 = fa(Fs, s * gx, gf)

        def roof_z(a, af=af, ar=ar, ab_=ab_):
            # z of the roof underside line over face coordinate a
            y = gf + a if s > 0 else gb - a
            return rz - k * abs(y)

        lo_a, hi_a = min(a_front0, ab_), max(a_front0, ab_)
        out = []
        out.append((lo_a, 0.0))
        out.append((hi_a, 0.0))
        if s > 0:
            out += [(hi_a, bz_wall), (ar, rz), (af, fz), (lo_a, fz)]
        else:
            out += [(hi_a, fz), (af, fz), (ar, rz), (lo_a, bz_wall)]
        poly('fuga', [Fs.pt(a, z) for a, z in out], Fs.n)

        def ext(za, zb, lo_a=lo_a, hi_a=hi_a, af=af, ar=ar):
            if zb <= min(fz, bz_wall):
                return (lo_a, hi_a)
            if zb >= rz - 0.3:
                return None
            # bounds: walk from the ridge down both slopes
            dz = (rz - zb) / k
            yl, yr = -dz, dz
            al, a2 = fa(Fs, s * gx, yl), fa(Fs, s * gx, yr)
            e0, e1 = max(lo_a, min(al, a2)), min(hi_a, max(al, a2))
            return (e0, e1) if e1 - e0 > 0.9 else None

        a_w0, a_w1 = sorted((fa(Fs, s * gx, -3.0), fa(Fs, s * gx, 3.0)))
        hs = [(a_w0, a_w1, -1.0, WALK + 0.05), lancet(Fs, ar, 21.6, 1.2, 2.4, lit=True)]
        hs.append(slit(Fs, fa(Fs, s * gx, -4.0), 10.5, 2.2))
        ashlar(Fs, ext, 0.0, rz, rng, holes=hs, quoins=(True, True))
        streaks(Fs, rng, lo_a, hi_a, zt - 1.0, 2)
        # barge boards along both slopes
        xb_ = s * (gx + 0.62)
        beam('belki', (xb_, fy - 0.9, fz - 0.9 * k), (xb_, 0.0, rz + 0.25), 0.26, 0.55, up=(0, 0, 1))
        beam('belki', (xb_, gb + 0.9, rz - k * (gb + 0.9)), (xb_, 0.0, rz + 0.25), 0.26, 0.55, up=(0, 0, 1))
    # ---------------- roof (front slope behind the parapet, back slope over the town side)
    xr = gx + 0.6
    ye = gb + 0.9
    roof_strip((xr, fy, fz), (-xr, fy, fz), (xr, 0.0, rz), (-xr, 0.0, rz), 7)
    roof_strip((-xr, ye, rz - k * ye), (xr, ye, rz - k * ye), (-xr, 0.0, rz), (xr, 0.0, rz), 8)
    poly('deski', [(-gx, gb + 0.25, bz_wall), (gx, gb + 0.25, bz_wall), (gx, ye, rz - k * ye), (-gx, ye, rz - k * ye)],
         (0, 0, -1))
    beam(ROOF[1], (-xr - 0.1, 0.0, rz + 0.2), (xr + 0.1, 0.0, rz + 0.2), 0.5, 0.42)
    # lead gutter strip behind the parapet
    poly('sadza', [(-gx, gf + 0.9, zt + 0.02), (gx, gf + 0.9, zt + 0.02), (gx, fy, fz), (-gx, fy, fz)], (0, 0, 1))
    # chimney on the back slope (guard room stove)
    cxm, cym = -5.5, 2.0
    bx('kamien', cxm - 0.75, cxm + 0.75, cym - 0.75, cym + 0.75, rz - k * cym - 0.6, rz + 2.6, skip=('-z',))
    bx('kamien_jasny', cxm - 0.95, cxm + 0.95, cym - 0.95, cym + 0.95, rz + 2.6, rz + 3.0, skip=())
    bx('sadza', cxm - 0.5, cxm + 0.5, cym - 0.5, cym + 0.5, rz + 3.0, rz + 3.02, skip=('-z',))
    # ---------------- passage
    tunnel(0.0, hw, sp, r, gf, gb, rng)
    for s in (-1, 1):
        leaf(s, hw, gf + 1.0, 5.6, sp - 0.2, rng)
    paving(-hw, hw, gf, gb, rng)
    paving(-gx, gx, gf - 3.4, gf, rng)
    paving(-gx, gx, gb, gb + 3.0, rng)


def build_v1(rng):
    gatehouse_v1(rng)
    for s in (-1, 1):
        wall_piece(s, P1['gx'], 15.0, rng)
    turret_round((12.9, -4.9), 2.7, 20.4, 23.7, 33.0, rng)
    woodpile(-14.2, -10.6, 3.05, 0.0, 3, rng)
    barrel(-9.2, 5.0, 0.0)
    crate(10.9, 4.0, 0.0, yaw=0.15)
    return {'passage_w': 2 * P1['hw'] - 2 * 0.54, 'passage_h': P1['spring'] + P1['hw']}


# ================================================================================================ v2
P2 = dict(hw=6.0, r=8.0, spring=6.5, gx=8.5, gf=-4.5, gb=4.0, zs=16.2)


def lodge_v2(rng):
    """Stone arch block (x +-gx, y gf..gb, to zs) and the jettied timber lodge with a front gable over it."""
    hw, r, sp, gx, gf, gb, zs = P2['hw'], P2['r'], P2['spring'], P2['gx'], P2['gf'], P2['gb'], P2['zs']
    W = 2 * gx
    # ---------------- stone block, front and back
    for side in (-1, 1):
        if side < 0:
            F = Face((-gx, gf, 0), (1, 0, 0), (0, -1, 0))
        else:
            F = Face((gx, gb, 0), (-1, 0, 0), (0, 1, 0))
        arch_core(F, 0.0, W, 0.0, zs, gx, hw, sp, r)
        holes = arch_holes(gx, hw, sp, r, 1.0)
        st = []
        if side > 0:
            for s in (-1, 1):
                al = gx + s * 7.75
                holes.append((al - 0.8, al + 0.8, 4.4, 9.8))
                if s < 0:
                    lantern_on_corbel(F, al, 6.2)
            st = [(2.1, zs - 0.45, 1.1, 3.2, 0.04), (W - 1.6, zs - 0.45, 1.3, 3.8, -0.03)]
        elif R3:   # two hare reliefs in stone panels in the spandrels, facing the arch (hare ~2.5 high)
            for (aa, fc) in ((gx - 6.8, 1), (gx + 6.8, -1)):
                holes.append(hare_plaque(F, aa, 12.4, 2.85, 2.7, fc, fr=0.24, hood=False))
                st.append((aa + rng.uniform(-0.3, 0.3), 12.4 - 0.24, 1.3, 2.4, 0.03))
        ashlar(F, lambda za, zb: (0.0, W), 0.0, zs, rng, holes=holes, quoins=(True, True), size=(2.8, 1.6),
               stains=st if R3 else ())
        arch_ring(F, gx, hw, sp, r, ring=1.0, depth=0.42, n=6)
        if not R3:
            streaks(F, rng, 0.4, W - 0.4, zs - 0.1, 4)
        F.blk('kamien_jasny', -0.1, W + 0.1, zs - 0.45, zs, 0.0, 0.4, sides=True, bottom=True)   # string course
        for s in (-1, 1):
            wheel_guard(s * (hw + 0.7), gf - 0.6 if side < 0 else gb + 0.6)
    for s in (-1, 1):                         # block sides in front of / behind the wall
        if s > 0:
            Fs = Face((gx, gf, 0), (0, 1, 0), (1, 0, 0))
        else:
            Fs = Face((-gx, gb, 0), (0, -1, 0), (-1, 0, 0))
        a0, a1 = sorted((fa(Fs, s * gx, gf), fa(Fs, s * gx, gb)))
        w0, w1 = sorted((fa(Fs, s * gx, -3.0), fa(Fs, s * gx, 3.0)))
        poly('fuga', [Fs.pt(a0, 0), Fs.pt(a1, 0), Fs.pt(a1, zs), Fs.pt(a0, zs)], Fs.n)
        ashlar(Fs, lambda za, zb: (a0, a1), 0.0, zs, rng, holes=[(w0, w1, -1.0, WALK + 0.05)], quoins=(True, True),
               size=(2.4, 1.6))
    # ---------------- jetty: joists, corbels, carved hare frieze on the front fascia
    o = 1.0
    X, Y0, Y1 = gx + o, gf - o, gb + o
    z0, z1 = zs + 0.9, zs + 7.2
    for k in range(10):
        x = -gx + 0.5 + k * (W - 1.0) / 9
        bx('belki', x - 0.22, x + 0.22, Y0 - 0.15, gf + 0.2, zs, zs + 0.5, skip=())
        bx('belki', x - 0.22, x + 0.22, gb - 0.2, Y1 + 0.15, zs, zs + 0.5, skip=())
    for (yy0, yy1) in ((Y0, gf), (gb, Y1)):
        poly('deski', [(-X, yy0, zs + 0.02), (X, yy0, zs + 0.02), (X, yy1, zs + 0.02), (-X, yy1, zs + 0.02)],
             (0, 0, -1))
    for s in (-1, 1):
        poly('deski', [(s * gx, gf, zs + 0.02), (s * X, gf, zs + 0.02), (s * X, gb, zs + 0.02),
                       (s * gx, gb, zs + 0.02)], (0, 0, -1))
        for yy in (gf + 1.5, gb - 1.5):
            bx('belki', min(s * gx, s * (X + 0.15)), max(s * gx, s * (X + 0.15)), yy - 0.22, yy + 0.22, zs, zs + 0.5,
               skip=())
        Fc = Face((0, gf, 0), (1, 0, 0), (0, -1, 0))
        corbel(Fc, s * (gx - 0.5), zs, 0.9, 1.0, 3)
    Ffr = Face((-X, Y0, 0), (1, 0, 0), (0, -1, 0))
    Ffr.blk('rzezba', -0.15, 2 * X + 0.15, zs + 0.45, z0, 0.0, 0.3, sides=True, bottom=True)
    for k, (ax, fc) in enumerate(((X - 6.6, 1), (X - 3.4, 1), (X + 3.4, -1), (X + 6.6, -1))):
        if not R3:  # v3: the hares moved down into the two stone panels by the arch
            hare(Ffr, ax, zs + 0.5, 1.12 if k in (1, 2) else 1.0, fc, 0.3, 0.42, 'rog', eye=False)
    # ---------------- timber storey on four sides
    Ff = Face((-X, Y0 - 0.0, 0), (1, 0, 0), (0, -1, 0))
    half_timber(Ff, 0.0, 2 * X, z0, z1, ['brace_r', 'lit', 'shut', 'lit', 'brace_l'], rng, win_z=1.7, win_h=2.6)
    Fb = Face((X, Y1, 0), (-1, 0, 0), (0, 1, 0))
    half_timber(Fb, 0.0, 2 * X, z0, z1, ['brace_r', 'shut', 'lit', 'shut', 'brace_l'], rng, win_z=1.7, win_h=2.6)
    for s in (-1, 1):
        Fs = Face((s * X, Y0 if s > 0 else Y1, 0), (0, 1, 0) if s > 0 else (0, -1, 0), (s, 0, 0))
        half_timber(Fs, 0.0, Y1 - Y0, z0, z1, ['brace_r', 'lit' if s > 0 else 'shut', 'brace_l'], rng, win_z=1.7,
                    win_h=2.6)
    # ---------------- steep gable roof, ridge along Y, front gable with antlers
    E = X + 1.3
    ez = z1 - 0.3
    rz = 35.0
    yf, yb = Y0 - 1.2, Y1 + 1.2
    roof_strip((E, yb, ez), (E, yf, ez), (0.0, yb, rz), (0.0, yf, rz), 9)
    roof_strip((-E, yf, ez), (-E, yb, ez), (0.0, yf, rz), (0.0, yb, rz), 9)
    for s in (-1, 1):
        poly('deski', [(s * X, Y0, z1), (s * X, Y1, z1), (s * E, Y1, ez), (s * E, Y0, ez)], (0, 0, -1))
    beam(ROOF[1], (0.0, yf - 0.1, rz + 0.18), (0.0, yb + 0.1, rz + 0.18), 0.5, 0.45)
    kz = (rz - ez) / E
    for (yy, n_, Fg) in ((Y0, -1, Face((-X, Y0, 0), (1, 0, 0), (0, -1, 0))),
                         (Y1, 1, Face((X, Y1, 0), (-1, 0, 0), (0, 1, 0)))):
        zX = ez + kz * (E - X)
        gab = [(-X, z1), (X, z1), (X, zX), (0.0, rz), (-X, zX)]
        poly('deski', [(x, yy, z) for x, z in gab], (0, n_, 0))
        Fg.blk('belki', -0.1, 2 * X + 0.1, z1 - 0.05, z1 + 0.4, 0.0, 0.3, sides=True, bottom=True)   # tie beam
        k = 0
        x = -X + 0.7
        while x < X - 0.3:                    # vertical battens only
            if abs(x) > 0.5:
                zt = ez + kz * (E - abs(x)) - 0.35
                beam('belki', (x, yy + n_ * 0.1, z1 + 0.4), (x, yy + n_ * 0.1, zt), 0.2, 0.18, up=(0, n_, 0))
            x += 1.35
            k += 1
        # bargeboards along both slopes (meet at the apex, no crossing tips), carved drops at the feet
        for s in (-1, 1):
            beam('rzezba', (s * (E + 0.1), yy + n_ * 1.25, ez - 0.2), (0.0, yy + n_ * 1.25, rz + 0.3), 0.32, 0.7,
                 up=(0, 0, 1))
            box('rzezba', (s * (E - 0.15), yy + n_ * 1.25, ez - 0.75), (0.35, 0.35, 0.9))
        if n_ > 0:      # town gable: a small lit window
            Fgg = Face((X, Y1 + 0.02, 0), (-1, 0, 0), (0, 1, 0))
            Fgg.blk('okna', X - 0.8, X + 0.8, z1 + 3.0, z1 + 4.9, 0.0, 0.05)
            for s in (-1, 1):
                Fgg.blk('belki', X + s * 0.27 - 0.07, X + s * 0.27 + 0.07, z1 + 3.0, z1 + 4.9, 0.05, 0.16)
            Fgg.blk('belki', X - 1.05, X + 1.05, z1 + 2.75, z1 + 3.0, 0.0, 0.3, sides=True, bottom=True)
            Fgg.blk('belki', X - 1.05, X + 1.05, z1 + 4.9, z1 + 5.15, 0.0, 0.3, sides=True, bottom=True)
    tube('rzezba', (0.0, yf + 0.0, rz + 0.3), (0.0, yf + 0.0, rz + 1.8), 0.2, 6, True, 0.12)   # gable finial
    lathe('rzezba', (0.0, yf, rz + 1.95), [(0.0, -0.3), (0.3, 0.0), (0.0, 0.32)], 6, False, False)
    antler_trophy(Face((-X, Y0, 0), (1, 0, 0), (0, -1, 0)), X, z1 + 0.6, 1.2, d=0.05)
    # chimney
    cxm, cym = 4.2, 2.5
    zr = ez + kz * (E - cxm)
    bx('kamien', cxm - 0.75, cxm + 0.75, cym - 0.75, cym + 0.75, zr - 0.8, rz + 1.2, skip=('-z',))
    bx('kamien_jasny', cxm - 0.95, cxm + 0.95, cym - 0.95, cym + 0.95, rz + 1.2, rz + 1.6, skip=())
    bx('sadza', cxm - 0.5, cxm + 0.5, cym - 0.5, cym + 0.5, rz + 1.6, rz + 1.62, skip=('-z',))
    # ---------------- passage
    if R3:
        ya, yb = tunnel3(0.0, hw, sp, r, gf, gb, rng)
        for s in (-1, 1):
            leaf3(s, hw + 0.05, ya + 0.15, 5.9, 8.3, rng)
        paving(-hw, hw, gf, ya, rng)
        paving(-7.5, 7.5, ya, yb, rng)
        paving(-hw, hw, yb, gb, rng)
    else:
        tunnel(0.0, hw, sp, r, gf, gb, rng)
        for s in (-1, 1):
            leaf(s, hw, gf + 0.8, 5.6, sp + 0.6, rng)
        paving(-hw, hw, gf, gb, rng)
    paving(-gx, gx, gf - 3.8, gf, rng)
    paving(-gx, gx, gb, gb + 3.0, rng)


def tower_v2(rng):
    """Square watch tower at the front left with an overhanging timber hoarding (open gallery under the roof),
    a shingled pyramid roof and the hare weathervane."""
    x0, x1, y0, y1 = -15.4, -10.0, -6.6, -1.2
    zt, zg, ze, apex = 19.6, 20.2, 24.0, 32.6
    for (F, L, hide) in ((Face((x0, y0, 0), (1, 0, 0), (0, -1, 0)), x1 - x0, None),
                         (Face((x0, y1, 0), (0, -1, 0), (-1, 0, 0)), y1 - y0, (0.0, 1.8)),
                         (Face((x1, y0, 0), (0, 1, 0), (1, 0, 0)), y1 - y0, (3.6, 5.4)),
                         (Face((x1, y1, 0), (-1, 0, 0), (0, 1, 0)), x1 - x0, (0.0, 5.4))):
        holes = []
        if hide:
            holes.append((hide[0] - 0.1, hide[1] + 0.1, -1.0, WALK + 0.05))
        # v3 stains: under the gallery struts (drip line) and under the window sills
        st = [(a_, zt, rng.uniform(1.0, 1.4), rng.uniform(2.4, 3.6), rng.uniform(-0.04, 0.04))
              for a_ in (L * 0.27, L * 0.71)] if not hide or hide[0] > 0.5 or hide[1] < L - 0.5 else []
        if F.n.y < -0.5:
            holes += [lancet(F, L / 2, 10.5, 1.4, 2.8, lit=True), slit(F, L / 2, 4.2, 2.2), slit(F, L / 2, 15.6, 2.0)]
            st += [(L / 2, 10.5 - 0.38, 1.9, 2.8, 0.02), (L / 2, 15.0, 1.0, 1.9, -0.02), (L / 2, 3.6, 0.9, 0.9, 0.0)]
        elif F.n.x < -0.5:
            holes += [slit(F, 2.2, 8.0, 2.2)]
            st += [(2.2, 7.4, 1.0, 1.8, 0.02)]
        poly('fuga', [F.pt(0, 0), F.pt(L, 0), F.pt(L, ze), F.pt(0, ze)], F.n)
        ashlar(F, lambda za, zb: (0.0, L), 0.0, zt, rng, holes=holes, quoins=(True, True), size=(2.6, 1.6),
               stains=st if R3 else ())
        h2 = [lancet(F, L / 2, zg + 1.6, 1.3, 1.9, lit=True, pointed=False)] if F.n.y < -0.5 else []
        ashlar(F, lambda za, zb: (0.4, L - 0.4), zt, ze, rng, holes=h2, size=(2.2, 1.4), keep=0.92)
        if not R3:   # v2's long dark strips; v3 draws stains on the blocks instead
            streaks(F, rng, 0.2, L - 0.2, zt - 1.6, 2)
    # hoarding: struts, plank floor, closed plank apron with battens, corner + middle posts, pyramid roof
    o = 0.8 if R3 else 1.0      # v3: smaller overhangs keep the whole model inside x >= -17
    X0, X1, Y0, Y1 = x0 - o, x1 + o, y0 - o, y1 + o
    for (px, py, dx, dy) in ((x0, y0, -1, -1), (x1, y0, 1, -1), (x0, y1, -1, 1), (x1, y1, 1, 1),
                             ((x0 + x1) / 2, y0, 0, -1), ((x0 + x1) / 2, y1, 0, 1), (x0, (y0 + y1) / 2, -1, 0),
                             (x1, (y0 + y1) / 2, 1, 0)):
        beam('belki', (px, py, zg - 2.6), (px + dx * (o - 0.25), py + dy * (o - 0.25), zg - 0.4), 0.28, 0.28)
    bx('deski', X0, X1, Y0, Y1, zg - 0.4, zg, skip=('+z',))
    apron = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    for i in range(4):
        (ax, ay), (bx_, by) = apron[i], apron[(i + 1) % 4]
        u = Vector((bx_ - ax, by - ay, 0)).normalized()
        n_ = Vector((u.y, -u.x, 0))
        F = Face((ax, ay, 0), u, n_)
        L = Vector((bx_ - ax, by - ay, 0)).length
        F.blk('deski', 0.0, L, zg, zg + 1.3, -0.15, 0.0, top=False, sides=False)
        poly('drzwi', [F.pt(0, zg, -0.15), F.pt(L, zg, -0.15), F.pt(L, zg + 1.3, -0.15), F.pt(0, zg + 1.3, -0.15)], -n_)
        F.blk('belki', -0.05, L + 0.05, zg + 1.3, zg + 1.55, -0.3, 0.08, sides=True, bottom=True)
        k = int(L / 0.75)
        for j in range(1, k):
            F.blk('belki', j * L / k - 0.07, j * L / k + 0.07, zg + 0.05, zg + 1.3, 0.0, 0.07, top=False)
        for j in (0, 1, 2):
            a = 0.15 + j * (L - 0.3) / 2
            F.blk('belki', a - 0.17, a + 0.17, zg + 1.55, ze, -0.32, 0.0, sides=True, top=False)
    E = 0.45 if R3 else 0.8
    ER = [(X0 - E, Y0 - E, ze), (X1 + E, Y0 - E, ze), (X1 + E, Y1 + E, ze), (X0 - E, Y1 + E, ze)]
    cxr, cyr = (x0 + x1) / 2, (y0 + y1) / 2
    roof_planes(ER, [(cxr, cyr, apex)] * 4, bands=7, lip=0.18,
                soffit=[(X0 - 0.1, Y0 - 0.1, ze + 0.25), (X1 + 0.1, Y0 - 0.1, ze + 0.25), (X1 + 0.1, Y1 + 0.1, ze + 0.25),
                        (X0 - 0.1, Y1 + 0.1, ze + 0.25)])
    weathervane(cxr, cyr, apex - 0.3, 1.7)


def build_v2(rng):
    lodge_v2(rng)
    wall_piece(1, P2['gx'], 15.0, rng)
    wall_piece(-1, P2['gx'], 15.0, rng)
    tower_v2(rng)
    for s in (-1, 1):
        lantern_post(s * 8.0, P2['gf'] - 4.4, 4.2)
    woodpile(9.4, 14.0, 3.05, 0.0, 3, rng)
    barrel(-10.2, 4.6, 0.0)
    barrel(-11.6, 4.9, 0.0)
    crate(-13.6, 4.6, 0.0, yaw=-0.2)
    sp, r, hw = P2['spring'], P2['r'], P2['hw']
    return {'passage_w': 2 * hw if R3 else 2 * hw - 2 * 0.54, 'passage_h': arch_z(0, 0, hw, sp, r)}
# ================================================================================================ build + export
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)
rng = random.Random(1200 + min(VER, 2))
INFO = build_v1(rng) if VER == 1 else build_v2(rng)


def make_obj(name, m, vf, col):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in vf[0]], [], vf[1])
    me.materials.append(MATS[m])
    me.validate(clean_customdata=False)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


objs = []
for (md, m), vf in sorted(GEO.items()):
    objs.append(make_obj('frt_%s__%s' % (m, RBX[m]), m, vf, col_exp))
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
size = hi - lo
line = ('v%d: tris %d, meshes %d, size x %.1f y %.1f z %.1f (x %.1f..%.1f, y %.1f..%.1f, z %.1f..%.1f), '
        'passage %.1f wide x %.1f high' % (VER, tris, len(objs), size.x, size.y, size.z, lo.x, hi.x, lo.y, hi.y, lo.z,
                                           hi.z, INFO['passage_w'], INFO['passage_h']))
per = sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name) for o in objs), reverse=True)
if EXPORT:
    for o in bpy.data.objects:
        o.select_set(o in objs)
    out = os.path.join(HERE, 'v%d.glb' % VER)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    line += ', %s %d B' % (os.path.basename(out), os.path.getsize(out))
print('MODEL', line)
print('MESHES', ', '.join('%s %d' % (n, t) for t, n in per))

# ================================================================================================ render
if RENDERS:
    sc = scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '4'))
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = float(arg('--expo', '0.35'))
    rr = random.Random(5)

    def flat_mat(name, hexc, rough=0.95, emit=None, es=0.0, noise_scale=None, hex2=None):
        mm = bpy.data.materials.new(name)
        mm.use_nodes = True
        nt = mm.node_tree
        p = nt.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
        p.inputs['Roughness'].default_value = rough
        if emit:
            p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
            p.inputs['Emission Strength'].default_value = es
        if noise_scale:
            tc = nt.nodes.new('ShaderNodeTexCoord')
            nz = nt.nodes.new('ShaderNodeTexNoise')
            nz.inputs['Scale'].default_value = noise_scale
            ramp = nt.nodes.new('ShaderNodeValToRGB')
            ramp.color_ramp.elements[0].position = 0.35
            ramp.color_ramp.elements[0].color = (*srgb(hex2 or hexc), 1)
            ramp.color_ramp.elements[1].position = 0.7
            ramp.color_ramp.elements[1].color = (*srgb(hexc), 1)
            nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
            nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
            nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
        return mm

    def mesh_from_bm(bm, mm, name='r'):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mm)
        ob = bpy.data.objects.new(name, me)
        col_ren.objects.link(ob)
        return ob

    def rbox(bm, c, s):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(s), verts=r['verts'])
        bmesh.ops.translate(bm, vec=Vector(c), verts=r['verts'])

    # the town wall either side (render only): 6 thick, walkway 16.5, merlons on the outer (-Y) edge
    wall_m = flat_mat('wall', '#86847F', 0.92, noise_scale=0.35, hex2='#7A7873')
    cap_m = flat_mat('wallcap', '#96938D', 0.9)
    for s in (-1, 1):
        x0, x1 = (15.0, 120.0) if s > 0 else (-120.0, -15.0)  # game wall beyond the slot
        bmw = bmesh.new()
        rbox(bmw, ((x0 + x1) / 2, 0.0, WALK / 2), (x1 - x0, 6.0, WALK))
        mesh_from_bm(bmw, wall_m, 'wall')
        bmc = bmesh.new()
        rbox(bmc, ((x0 + x1) / 2, 0.0, WALK + 0.15), (x1 - x0, 6.3, 0.3))
        rbox(bmc, ((x0 + x1) / 2, -2.4, WALK + 0.8), (x1 - x0, 1.2, 1.6))
        x = x0 + 1.0
        while x < x1:
            rbox(bmc, (x + 0.8, -2.4, WALK + 2.6), (1.7, 1.2, 2.0))
            x += 3.0
        rbox(bmc, ((x0 + x1) / 2, -3.05, 0.5), (x1 - x0, 0.5, 1.0))
        mesh_from_bm(bmc, cap_m, 'wallcap')
        for tx in (s * 62.0,):
            bmt = bmesh.new()
            bmesh.ops.create_cone(bmt, cap_ends=True, segments=16, radius1=7.5, radius2=7.5, depth=24)
            bmesh.ops.translate(bmt, vec=Vector((tx, -1.0, 12)), verts=bmt.verts)
            mesh_from_bm(bmt, wall_m, 'tower')
            bmr = bmesh.new()
            bmesh.ops.create_cone(bmr, cap_ends=True, segments=16, radius1=9.0, radius2=0.0, depth=13)
            bmesh.ops.translate(bmr, vec=Vector((tx, -1.0, 30.5)), verts=bmr.verts)
            mesh_from_bm(bmr, flat_mat('troof', '#343B47', 0.85), 'troof')

    # ground: meadow outside (-Y) rising gently away, the road of cobbles through the gate, a town street inside
    def gh(x, y):
        h = 0.0
        if y < -30:
            h += (-30 - y) * 0.05
        if abs(x) < 9:
            h *= 0.3
        h += 26.0 * math.exp(-((x - 70.0) ** 2 + (y + 75.0) ** 2) / (2 * 30.0 ** 2))
        return h + 0.2 * noise.noise(Vector((x * 0.08, y * 0.08, 2.0))) - 0.08

    bmg = bmesh.new()
    S_, NX_, NY_ = 2.0, 120, 110
    grid = {}
    for i in range(NX_ + 1):
        for j in range(NY_ + 1):
            xx, yy = -120 + i * S_, -140 + j * S_
            grid[i, j] = bmg.verts.new((xx, yy, gh(xx, yy)))
    for i in range(NX_):
        for j in range(NY_):
            bmg.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    tm = bpy.data.materials.new('terrain')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.97
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.12
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.4
    ramp.color_ramp.elements[0].color = (*srgb('#3F6136'), 1)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (*srgb('#557A45'), 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    ramp2 = nt.nodes.new('ShaderNodeValToRGB')
    ramp2.color_ramp.elements[0].position = 0.35
    ramp2.color_ramp.elements[0].color = (*srgb('#6A665F'), 1)
    ramp2.color_ramp.elements[1].position = 0.7
    ramp2.color_ramp.elements[1].color = (*srgb('#7E7B76'), 1)
    nt.links.new(nz.outputs['Fac'], ramp2.inputs['Fac'])
    # road mask: |x| < 8 everywhere, plus the town (y > 4)
    ab = nt.nodes.new('ShaderNodeMath')
    ab.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs['X'], ab.inputs[0])
    m1 = nt.nodes.new('ShaderNodeMapRange')
    m1.inputs['From Min'].default_value = 7.5
    m1.inputs['From Max'].default_value = 9.5
    m1.inputs['To Min'].default_value = 1.0
    m1.inputs['To Max'].default_value = 0.0
    nt.links.new(ab.outputs[0], m1.inputs['Value'])
    m2 = nt.nodes.new('ShaderNodeMapRange')
    m2.inputs['From Min'].default_value = 3.0
    m2.inputs['From Max'].default_value = 6.0
    nt.links.new(sep.outputs['Y'], m2.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMath')
    mx.operation = 'MAXIMUM'
    nt.links.new(m1.outputs['Result'], mx.inputs[0])
    nt.links.new(m2.outputs['Result'], mx.inputs[1])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(mx.outputs[0], mix.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], mix.inputs[6])
    nt.links.new(ramp2.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    mesh_from_bm(bmg, tm, 'terrain')

    # houses along the street inside (render only), lit windows; pines on the meadow; peaks all round
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#5A3A30', 0.85)
    nb_roof2 = flat_mat('nb_roof2', '#343B47', 0.85)
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 4.0)
    nb_stone = flat_mat('nb_stone', '#7A7874', 0.9)

    def house(x, y, w, d, h, rot=0.0, roof2=False):
        z = gh(x, y) - 0.6
        bms = {k: bmesh.new() for k in 'wrbgs'}
        rbox(bms['w'], (0, 0, h / 2), (w, d, h))
        rbox(bms['s'], (0, 0, 1.2), (w + 0.4, d + 0.4, 2.4))
        b = bms['r']
        v = [b.verts.new(p) for p in ((-w / 2 - 1.3, -d / 2 - 1, h - 0.4), (w / 2 + 1.3, -d / 2 - 1, h - 0.4),
                                      (w / 2 + 1.3, d / 2 + 1, h - 0.4), (-w / 2 - 1.3, d / 2 + 1, h - 0.4),
                                      (-w / 2 - 1.3, 0, h + d * 0.8), (w / 2 + 1.3, 0, h + d * 0.8))]
        for f in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)):
            b.faces.new([v[i] for i in f])
        for (xx, sg) in ((-w / 2, -1), (w / 2, 1)):
            for zz in (2.5, h * 0.5, h - 0.3):
                rbox(bms['b'], (xx + sg * 0.12, 0, zz), (0.3, d + 0.1, 0.45))
            n = int(d / 3.2)
            for k in range(n + 1):
                rbox(bms['b'], (xx + sg * 0.12, -d / 2 + 0.2 + k * (d - 0.4) / n, h / 2 + 1), (0.3, 0.45, h - 2))
            for k in range(n):
                yy = -d / 2 + 0.2 + (k + 0.5) * (d - 0.4) / n
                for zz in (4.8, h * 0.5 + 3.0):
                    if rr.random() < 0.6:
                        rbox(bms['g'], (xx + sg * 0.05, yy, zz), (0.2, 1.4, 2.2))
        for k, mm in (('w', nb_wall), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam), ('g', nb_win),
                      ('s', nb_stone)):
            o_ = mesh_from_bm(bms[k], mm, 'nb')
            o_.location = (x, y, z)
            o_.rotation_euler = (0, 0, rot)

    for s in (-1, 1):
        y = 24.0
        k = 0
        while y < 120:
            d = rr.uniform(11, 15)
            house(s * (21 + rr.uniform(0, 3)), y + d / 2, rr.uniform(13, 16), d, rr.uniform(14, 19), 0.0, k % 3 == 1)
            y += d + rr.uniform(0.5, 2.0)
            k += 1
    for (x, y) in ((40, 34), (-42, 38), (46, 60), (-48, 66), (60, 30), (-60, 30)):
        house(x, y, 14, 12, rr.uniform(14, 18), rr.uniform(-0.2, 0.2), rr.random() < 0.4)
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(220):
        x, y = rr.uniform(-140, 140), rr.uniform(-140, -40)
        if abs(x) < 16 or (y > -95 and -75 < x < 20) or (y > -24 and x < 30):
            continue
        b = bmesh.new()
        h = rr.uniform(14, 24)
        z = gh(x, y)
        for k in range(3):
            ret = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05,
                                        depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, z + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh_from_bm(b, rr.choice(pine_m), 'pine')
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(24):
        a = math.radians(k * 15 + rr.uniform(-5, 5))
        dd = rr.uniform(420, 560)
        x, y = dd * math.sin(a), dd * math.cos(a)
        h = rr.uniform(230, 380)
        for (mm, r0, dz, cap, hh) in ((peak_m, h * 0.8, h / 2 - 30, False, h),
                                      (snow_m, h * 0.25, h - 30 - h * 0.15, True, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((x, y, dz)), verts=b.verts)
            mesh_from_bm(b, mm, 'peak')
    gm = [flat_mat('gr%d' % i, c, 0.9) for i, c in enumerate(('#557A45', '#6A8F52', '#3F6136'))]
    gb = [bmesh.new() for _ in gm]
    placed = 0
    while placed < 2600:
        x, y = rr.uniform(-80, 80), rr.uniform(-75, -12)
        if abs(x) < 10 or (abs(x) < 22 and y > -15):
            continue
        placed += 1
        z = gh(x, y) - 0.1
        b = gb[rr.randrange(3)]
        hh = rr.uniform(0.9, 2.0)
        for k in range(3):
            a = rr.uniform(0, 6.28)
            v0 = b.verts.new((x - 0.12 * math.cos(a), y - 0.12 * math.sin(a), z))
            v1 = b.verts.new((x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), z))
            v2 = b.verts.new((x + 0.4 * math.sin(a), y - 0.4 * math.cos(a), z + hh))
            b.faces.new((v0, v1, v2))
    for b, mm in zip(gb, gm):
        mesh_from_bm(b, mm, 'grass')
    # stand-ins for scale: a guard on foot (5.5) and a rider (mount ~ 9 high)
    skin = flat_mat('skin', '#B99A80')
    coat = flat_mat('coat', '#1E2A44')
    belt = flat_mat('belt', '#3B2A1F')
    horse = flat_mat('horse', '#4A3A30')

    def guard(px, py, pz, yaw=0.0):
        b = bmesh.new()
        for (c, s) in (((0, 0, 1.0), (1.5, 0.8, 2.0)), ((0, 0, 2.95), (1.8, 1.0, 1.9)),
                       ((-1.15, 0, 3.0), (0.5, 0.6, 1.8)), ((1.15, 0, 3.0), (0.5, 0.6, 1.8))):
            rbox(b, c, s)
        o_ = mesh_from_bm(b, coat, 'npc')
        o_.location, o_.rotation_euler = (px, py, pz), (0, 0, yaw)
        b = bmesh.new()
        rbox(b, (0, 0, 4.4), (1.0, 1.0, 1.0))
        o_ = mesh_from_bm(b, skin, 'npc')
        o_.location, o_.rotation_euler = (px, py, pz), (0, 0, yaw)
        b = bmesh.new()
        rbox(b, (0, 0, 2.05), (1.85, 1.05, 0.3))
        rbox(b, (0, 0, 5.05), (1.15, 1.15, 0.45))
        o_ = mesh_from_bm(b, belt, 'npc')
        o_.location, o_.rotation_euler = (px, py, pz), (0, 0, yaw)

    def rider(px, py, yaw=0.0):
        b = bmesh.new()
        rbox(b, (0, 0, 3.6), (1.8, 5.2, 2.2))
        rbox(b, (0, 2.9, 5.0), (1.0, 1.6, 2.4))
        rbox(b, (0, 3.7, 5.6), (0.9, 1.8, 0.9))
        for dx in (-0.6, 0.6):
            for dy in (-1.9, 1.9):
                rbox(b, (dx, dy, 1.25), (0.45, 0.45, 2.5))
        o_ = mesh_from_bm(b, horse, 'npc')
        o_.location, o_.rotation_euler = (px, py, 0), (0, 0, yaw)
        guard(px, py, 3.6, yaw)

    guard(-3.0, -12.5, 0.0, 0.3)
    guard(7.6, -9.8, 0.0, -0.4)
    rider(1.8, -1.0, 0.05)

    def light(kind, loc, energy, color, size=0.5, rot=None):
        ld = bpy.data.lights.new('L', kind)
        ld.energy = energy
        ld.color = color
        if kind == 'SUN':
            ld.angle = math.radians(3)
        else:
            ld.shadow_soft_size = size
        ob = bpy.data.objects.new('L', ld)
        col_ren.objects.link(ob)
        ob.location = loc
        if rot:
            ob.rotation_euler = rot
        return ob

    # dusk: low warm sun from the town side (behind the gate seen from the road), cool sky fill; Neon glow fills
    light('SUN', (0, 0, 60), 1.2, (1.0, 0.66, 0.45), rot=(math.radians(78), 0, math.radians(200)))
    light('SUN', (0, 0, 60), 0.8, (0.55, 0.62, 0.88), rot=(math.radians(40), 0, math.radians(-20)))
    for md, p in FIRES:
        light('POINT', tuple(p), 160, (1.0, 0.68, 0.38), 0.6)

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
    rampw.color_ramp.elements[1].color = (*srgb('#18203A'), 1)
    el = rampw.color_ramp.elements.new(0.06)
    el.color = (*srgb('#6A6E86'), 1)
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
        '1': dict(loc=(-17.0, -31.0, 5.5), target=(0.5, -4.0, 15.0), lens=17),
        '2': dict(loc=(9.0, 27.0, 6.0), target=(-0.5, 2.0, 14.0), lens=17),
        '3': dict(loc=(-3.5, -17.5, 7.0), target=(0.0, -5.0, 15.5), lens=24) if VER == 1 else
             (dict(loc=(-3.0, -21.0, 6.5), target=(0.0, -5.5, 17.5), lens=22) if R3 else
              dict(loc=(-4.0, -20.0, 9.0), target=(0.0, -5.5, 22.0), lens=24)),
    }
    if arg('--cam'):                      # ad-hoc check shot: --cam x,y,z,tx,ty,tz,lens  (rendered as shot 'c')
        q = [float(t) for t in arg('--cam').split(',')]
        SHOTS['c'] = dict(loc=tuple(q[0:3]), target=tuple(q[3:6]), lens=q[6])
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, 'v%d_%s.png' % (VER, s))
        bpy.ops.render.render(write_still=True)
