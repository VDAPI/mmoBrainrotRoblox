"""Market-square monument fountain (miasto.pomnik) for Vaelthorn, round R09, two versions A and B.

Owner: the market square is "very spacious and empty, I would fill it". This replaces the plain fountain in the middle
of the Rynek (today at (176, 20), slab radius 21) with a showpiece that reads from across the square.

A "Pomnik Zalozyciela": a tall two-level fountain (~40 studs across, ~26 high). Round lower basin with a stone coping
(walkable rim), steps up to it from the four sides, an upper bowl on a drum, four beast-head spouts on the bowl rim
pouring into the lower basin and four smaller spouts on the plinth pouring into the bowl. On a tall plinth with a
gilded plaque stands the founder of the city, a knight-king with a crown, cloak and kite shield, his sword raised
forward and up (never point-down). Around him, on four pedestals rising from the water at the diagonals, the four
class figures: warrior (round shield, axe on the shoulder), mage (pointed hat, staff with a glowing orb, book),
hunter (hood, bow, quiver), priest (robe, staff with a gilded sun disc, no religious symbols). Ring of stone benches,
four lanterns on the diagonals, two fire bowls flanking the main steps (-Y), compass-rose mosaic in the paving.

B "Plac Zalozyciela": wider (~48 across) and lower (~15 high). A broad shallow basin whose wide coping is seating,
a small bowl and a smaller founder holding his sword level across the body. Behind (+Y) a semicircular colonnade
(9 columns, curved entablature) on a stylobate; the four class figures stand on plinths between columns, stone
benches with backs in the other bays; two long front benches, four lanterns, two lanterns hung in the colonnade.

Every output mesh is named `<name>__<RobloxMaterial>`; water meshes start with `woda_` (no collision,
Transparency 0.35). Point lights are exported as empties `light_N`. Main entrance faces -Y (Blender).
1 Blender unit = 1 stud, Z up (GLB exported Y up). Origin = fountain centre, plaza floor z = 0.

python3 art/zespol/miasto/pomnik/build.py A|A2|B         -> vA.glb / vA2.glb / vB.glb + triangle count
(A2 = A with the R09 review fixes; A stays reproducible as delivered)
python3 art/zespol/miasto/pomnik/build.py 5              -> v5.glb (R25: A2 raised to ~43 studs, two-tier octagonal
plinth with niches and class reliefs, founder 1.5x, four big fire bowls on the plinth's corner piers)
python3 art/zespol/miasto/pomnik/build.py 6              -> v6.glb (v5 after review: bigger relief attributes on pale busts,
darker lower tier, class figures x1.2, shorter shoulder rims, wider stains, thicker sword arm)
python3 art/zespol/miasto/pomnik/build.py A|B render N   -> also renders shot N (1..3) to vA_N.png / vB_N.png
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = (sys.argv[1] if len(sys.argv) > 1 else 'A').upper()
VERSION = 'v' + VAR
V6 = VAR == '6'    # v5 after review
V5 = VAR == '5' or V6    # R25: taller two-tier plinth, bigger founder, fire bowls on the corner piers
IS_A = VAR.startswith('A') or V5
A2 = VAR == 'A2' or V5   # R09 review fixes (sword, chest gilding, class figures, lanterns)
PI = math.pi


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, parts = {}, {}, {}


def mat(name, color, mesh, rough=0.85, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = hexcol(emit)
        b.inputs['Emission Strength'].default_value = strength
    MATS[name] = m
    MESH[name] = mesh
    parts[name] = []
    return m


# palette: docs/wyglad/STYL.md (direction C). Statues in pale weathered stone, gilding only on small accents.
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('StoneDD', '#46474A', 'kamien_niecka__Slate', 0.95)
mat('Pave', '#77756F', 'plyty__Slate', 0.95)
mat('Statue', '#B3AEA2', 'posag__Marble', 0.7)
mat('StatueC', '#9D988C', 'posag_klasy__Marble', 0.75)
mat('StatueD', '#7C786E', 'posag_ciemny__Marble', 0.8)
if A2:
    mat('StatueR', '#87827A', 'posag_szata__Marble', 0.8)           # second robe tone
    mat('StatueB', '#5A564F', 'posag_luk__Marble', 0.85)            # hunter bow, two tones darker
mat('Blade', '#C6C2B8', 'posag_ostrze__Marble', 0.5)
mat('Gold', '#C9A050', 'zloto__SmoothPlastic', 0.35, 0.8)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.55, 0.3)
mat('Iron', '#4A4D52', 'zelazo__SmoothPlastic', 0.5, 0.5)
mat('Glow', '#FFB35C', 'swiatlo__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Flame', '#FF9A40', 'ogien__Neon', 0.5, 0.0, '#FF9A40', 3.2)
mat('Moss', '#3F6136', 'mech__Grass', 1.0)
mat('Soot', '#3A3936', 'sadza__Slate', 0.97)
mat('Water', '#17585F', 'woda_niecka__Glass', 0.06, alpha=0.72)
mat('Stream', '#4F8E93', 'woda_strugi__Glass', 0.06, alpha=0.6)
mat('Foam', '#9CC1C2', 'woda_piana__Glass', 0.2, alpha=0.6)
mat('Wood', '#3B2A1F', 'drewno__Wood', 0.85)

XF = [Matrix.Identity(4)]


class xf:
    """Pushes a local transform: everything built inside goes through it."""

    def __init__(self, loc=(0, 0, 0), yaw=0.0, s=1.0):
        self.m = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(s, 4)

    def __enter__(self):
        XF.append(XF[-1] @ self.m)

    def __exit__(self, *a):
        XF.pop()


def link(bm, m, name='p'):
    bm.transform(XF[-1])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts[m].append(o)
    return o


def _tri_now():
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for v in parts.values() for o in v)


_SEC = [('start', 0)]


def sec(name):
    _SEC.append((name, _tri_now()))


def xform(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*scale, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)


def box(size, c, m, rot=(0, 0, 0), bevel=0.0, drop_bottom=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if drop_bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    elif bevel > 0 and min(size) > bevel * 2.5:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5)
    xform(bm, c, rot)
    return link(bm, m)


def bb(x0, x1, y0, y1, z0, z1, m, bevel=0.0, drop_bottom=False):
    return box((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=bevel,
               drop_bottom=drop_bottom)


def cyl(r, h, loc, m, segs=8, r2=None, rot=(0, 0, 0), bottom=True):
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=max(r2, 0.0001),
                          depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    if not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    xform(bm, loc, rot)
    return link(bm, m)


def ellip(c, r, m, sub=2, rot=(0, 0, 0), jitter=0.0, seed=0, cut=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    rr = random.Random(seed)
    for v in bm.verts:
        if jitter:
            v.co *= 1.0 + rr.uniform(-jitter, jitter)
        if cut is not None:
            v.co.z = max(v.co.z, cut)
    xform(bm, c, rot, r)
    return link(bm, m)


def lathe(prof, m, segs=24, c=(0, 0, 0), a0=0.0, a1=None, phase=0.0):
    """Revolves a closed (r, z) loop around the local Z axis; a0..a1 = open arc with end caps."""
    full = a1 is None
    bm = bmesh.new()
    n = segs if full else segs + 1
    span = 2 * PI if full else (a1 - a0)
    rings = []
    for i in range(n):
        a = a0 + phase + span * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((c[0] + r * ca, c[1] + r * sa, c[2] + z)) for r, z in prof])
    P = len(prof)
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for j in range(P):
            k = (j + 1) % P
            bm.faces.new((r0[j], r1[j], r1[k], r0[k]))
    if not full:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    if V5:                 # the profile's axis segment leaves a loose edge
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def ring(r0, r1, z0, z1, m, segs=32, c=(0, 0, 0), a0=0.0, a1=None, phase=0.0):
    return lathe([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], m, segs, c, a0, a1, phase)


def tube(pts, rad, m, segs=6, side=None, caps=True, phase=0.0):
    """Tube through points; rad[i] is a radius or (r_side, r_up). `side` fixes the first cross axis."""
    bm = bmesh.new()
    P = [Vector(p) for p in pts]
    rings = []
    for i, c in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        ref = Vector(side) if side is not None else (Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)))
        sv = (ref - t * ref.dot(t)).normalized()
        uv = t.cross(sv).normalized()
        a, b = rad[i] if isinstance(rad[i], tuple) else (rad[i], rad[i])
        rg = []
        for k in range(segs):
            ang = 2 * PI * k / segs + phase
            rg.append(bm.verts.new(c + sv * math.cos(ang) * a + uv * math.sin(ang) * b))
        rings.append(rg)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
    if caps:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def prism(pts2d, depth, loc, m, rot=(0, 0, 0)):
    """Extrudes a 2D polygon (x, z) by `depth` along Y, centred on y."""
    bm = bmesh.new()
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in pts2d]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in pts2d]
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    xform(bm, loc, rot)
    return link(bm, m)


def flat_poly(pts, z0, z1, m):
    """Vertical extrusion of a 2D polygon (x, y) between z0 and z1 (mosaic inlays)."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(hi)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    if V5:                 # a closed solid, so the outward side is never a guess
        bm.faces.new(lo[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def bezier(p0, p1, p2, n):
    p0, p1, p2 = Vector(p0), Vector(p1), Vector(p2)
    return [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in (i / (n - 1) for i in range(n))]


def polar(r, a, z=0.0):
    return (r * math.cos(a), r * math.sin(a), z)


def moss(x, y, z, s, seed, sub=0):
    ellip((x, y, z), (s * 1.3, s, s * 0.3), 'Moss', sub=sub, jitter=0.25, seed=seed, cut=-0.2)


# ================================================================ statues (local: feet at z 0, face -Y, height 6)
def sword(hand, d, L=3.3, w=0.17, m_blade='Blade', guard_axis=None, guard=0.55):
    d = Vector(d).normalized()
    h = Vector(hand)
    ga = Vector(guard_axis) if guard_axis else Vector((1, 0, 0))
    ga = (ga - d * ga.dot(d)).normalized()
    tube([h - d * 0.45, h + d * 0.25], [0.07, 0.07], 'StatueD', segs=5)                       # grip
    ellip(tuple(h - d * 0.5), (0.11, 0.11, 0.11), 'Gold', sub=1)                              # pommel
    g0, g1 = h + d * 0.3 - ga * guard, h + d * 0.3 + ga * guard
    tube([g0, h + d * 0.3, g1], [(0.06, 0.09), (0.09, 0.11), (0.06, 0.09)], 'Gold', segs=4, side=d)  # guard
    b0 = h + d * 0.38
    tube([b0, b0 + d * L * 0.82, b0 + d * L], [(w, 0.05), (w * 0.85, 0.045), (0.01, 0.01)], m_blade, segs=4,
         side=ga, phase=0.0)


def sword_slant(hand, d, L, w):
    """V5 sword: broad leaf blade, the guard only two stubs folded down along the grip (never a cross bar)."""
    d, h = Vector(d).normalized(), Vector(hand)
    ga = Vector((0, -1, 0))
    ga = (Vector((0.75, -0.55, 0.0)) - d * Vector((0.75, -0.55, 0.0)).dot(d)).normalized()   # flat of the blade to the front
    tube([h - d * 0.5, h + d * 0.3], [0.085, 0.085], 'StatueD', segs=5)
    ellip(tuple(h - d * 0.56), (0.14, 0.14, 0.14), 'Gold', sub=1)
    g = h + d * 0.42
    for sx in (-1, 1):
        tube([g, g + ga * sx * 0.21 - d * 0.12, g + ga * sx * 0.25 - d * 0.42], [0.1, 0.09, 0.03], 'Gold', segs=4, side=d)
    b0 = h + d * 0.4
    tube([b0, b0 + d * L * 0.12, b0 + d * L * 0.6, b0 + d * L * 0.84, b0 + d * L],
         [(w * 0.72, 0.06), (w * 0.8, 0.07), (w, 0.065), (w * 0.8, 0.05), (0.01, 0.01)], 'Blade', segs=4, side=ga)


def limb(a, b, c, r, m, segs=6):
    tube([a, (Vector(a) * 0.5 + Vector(b) * 0.5), b, c], [r[0], (r[0] + r[1]) / 2, r[1], r[2]], m, segs=segs)


def torso(m, w=0.78, d=0.46, z0=2.9, z1=4.8, waist=0.62):
    pts = [(0, 0, z0), (0, 0.02, z0 + 0.45), (0, 0.0, z0 + 1.0), (0, 0.02, z0 + 1.5), (0, 0.05, z1)]
    rad = [(waist, 0.42), (waist - 0.04, 0.38), (w * 0.92, d), (w, d * 0.98), (w * 0.62, d * 0.72)]
    tube(pts, rad, m, segs=8, side=(1, 0, 0))


def cloak(m, z_top=4.6, z_bot=0.15, r_top=0.8, r_bot=1.6, a0=0.15, a1=PI - 0.15, back=0.25, sway=0.0):
    """Shell over the back (+Y) from the shoulders to the ground, thickness 0.12."""
    bm = bmesh.new()
    segs, rows = 8, 4
    grid = []
    for i in range(rows + 1):
        t = i / rows
        z = z_top + (z_bot - z_top) * t
        r = r_top + (r_bot - r_top) * (t ** 0.8)
        row = []
        for k in range(segs + 1):
            a = a0 + (a1 - a0) * k / segs
            fold = 0.07 * math.sin(k * 2.4) * t
            for inner in (0, 1):
                rr = r + fold - inner * 0.12
                row.append(bm.verts.new((rr * math.cos(a) + sway * t, rr * math.sin(a) * 0.85 + back * t, z)))
        grid.append(row)
    for i in range(rows):
        for k in range(segs):
            for inner in (0, 1):
                a, b = grid[i][2 * k + inner], grid[i][2 * k + 2 + inner]
                c, d = grid[i + 1][2 * k + 2 + inner], grid[i + 1][2 * k + inner]
                bm.faces.new((a, b, c, d) if inner == 0 else (d, c, b, a))
    for i in range(rows):      # side edges
        for k in (0, segs):
            bm.faces.new((grid[i][2 * k], grid[i + 1][2 * k], grid[i + 1][2 * k + 1], grid[i][2 * k + 1]))
    for k in range(segs):      # bottom edge
        bm.faces.new((grid[rows][2 * k], grid[rows][2 * k + 2], grid[rows][2 * k + 3], grid[rows][2 * k + 1]))
    if V5:                     # top edge, so the shell is closed
        for k in range(segs):
            bm.faces.new((grid[0][2 * k], grid[0][2 * k + 1], grid[0][2 * k + 3], grid[0][2 * k + 2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    link(bm, m)


def head(m, z=5.3, tilt=0.0, beard=False, r=(0.33, 0.36, 0.42)):
    tube([(0, 0.02, 4.65), (0, 0.0, z - 0.25)], [0.2, 0.19], m, segs=6)                         # neck
    ellip((0, -0.02, z), r, m, sub=2, rot=(tilt, 0, 0))
    box((0.1, 0.14, 0.18), (0, -0.37, z - 0.02), m, rot=(0.25, 0, 0))                           # nose
    if A2:   # minimal face: brow ridge, shadowed eye sockets, nose shadow
        box((0.5, 0.1, 0.08), (0, -0.34, z + 0.14), m, rot=(-0.2, 0, 0))
        for sx in (-1, 1):
            ellip((sx * 0.13, -0.3, z + 0.06), (0.09, 0.05, 0.06), 'StatueD', sub=0)
        box((0.14, 0.04, 0.05), (0, -0.4, z - 0.13), 'StatueD')
    if beard:
        ellip((0, -0.17, z - 0.36), (0.3, 0.24, 0.3), m, sub=1, cut=-0.4)


def pauldrons(m, z=4.5, x=0.8, s=0.36):
    for sx in (-1, 1):
        ellip((sx * x, 0.0, z), (s, s * 1.05, s * 0.78), m, sub=1, rot=(0, sx * 0.3, 0))


def legs(m, fr=(-0.4, -0.3), fl=(0.42, 0.2), hip=2.95, boots=None):
    for (fx, fy), sx in ((fr, -1), (fl, 1)):
        knee = (fx * 1.02, fy - 0.06, 1.55)
        limb((sx * 0.34, 0.0, hip), knee, (fx, fy + 0.05, 0.32), (0.31, 0.24, 0.2), m)
        box((0.42, 0.82, 0.32), (fx, fy - 0.15, 0.16), boots or m, bevel=0.06)


def figure_founder(sword_pose='raised'):
    S, D = 'Statue', 'StatueD'
    legs(S, fr=(-0.42, -0.38), fl=(0.44, 0.22), boots=D)
    lathe([(0, 1.65), (1.0, 1.65), (0.92, 2.3), (0.74, 3.05), (0, 3.05)], S, segs=10)            # tassets
    ring(0.86, 1.04, 1.62, 1.8, D, segs=10)                                                        # tasset hem
    box((0.66, 0.08, 1.7), (0, -0.92, 2.15), S, rot=(-0.1, 0, 0))                                   # tabard flap
    if A2:   # horizontal hem band at the bottom of the flap (no vertical gold line)
        box((0.74, 0.06, 0.14), (0, -0.88, 1.42), 'Gold', rot=(-0.1, 0, 0))
    else:
        bb(-0.09, 0.09, -1.0, -0.94, 1.4, 2.95, 'Gold')                                             # flap trim
    if V5:   # dark hanging plates between the flap and the hips, gilded shoulder rims: reads from the square
        for sx in (-1, 1):
            box((0.3, 0.07, 1.15), (sx * 0.68, -0.62, 2.25), D, rot=(-0.17, 0, sx * 0.75))
            if V6:
                box((0.45, 0.88, 0.1), (sx * 0.95, 0.0, 4.33), 'Gold', rot=(0, sx * 0.45, 0))
            else:
                box((0.62, 0.8, 0.09), (sx * 0.98, -0.02, 4.3), 'Gold', rot=(0, sx * 0.45, 0))
    torso(S)
    ring(0.6, 0.7, 2.92, 3.14, D, segs=10)                                                         # belt
    if A2:   # dark buckle, chest badge = the shield's crest rhomb
        box((0.24, 0.08, 0.22), (0, -0.7, 3.03), 'StatueD')
        prism([(0, 0.3), (0.2, 0), (0, -0.3), (-0.2, 0)], 0.06, (0, -0.5, 4.05), 'Gold')
    else:
        box((0.24, 0.08, 0.22), (0, -0.7, 3.03), 'Gold')                                           # buckle
        prism([(-0.22, 0), (0.22, 0), (0, -0.5)], 0.06, (0, -0.5, 4.3), 'Gold', rot=(0, 0, 0))    # chest chevron
    pauldrons(S, s=0.42)
    if V5:   # kept over the narrower plinth top, blown a little to the shield side
        cloak(D, z_top=4.7, z_bot=0.1, r_top=0.92, r_bot=1.42, back=0.3, sway=0.3)
        with xf((0.12, 1.1, 3.0)):          # crest on the back of the cloak
            for w_, h_, dy, m_ in ((0.5, 0.8, 0.0, S), (0.32, 0.52, 0.06, 'Gold')):
                prism([(0, h_), (w_, 0), (0, -h_), (-w_, 0)], 0.2, (0, dy, 0), m_, rot=(0.17, 0, 0))
    else:
        cloak(D, z_top=4.65, r_top=0.88, r_bot=1.75, back=0.45, sway=0.18)
    lathe([(0.4, 4.45), (0.78, 4.5), (0.6, 4.82), (0.38, 4.8)], D, segs=10)                       # cloak collar
    head(S, beard=True, r=(0.34, 0.37, 0.43))
    lathe([(0.33, 5.52), (0.4, 5.52), (0.4, 5.72), (0.33, 5.72)], 'Gold', segs=10)               # crown band
    for i in range(5):
        a = -PI / 2 + (i - 2) * 0.62
        cyl(0.075, 0.32, (0.37 * math.cos(a), 0.37 * math.sin(a), 5.7), 'Gold', segs=4, r2=0.0)
    if sword_pose == 'raised':
        # right arm (-X) raised forward and up; blade tilted forward so it never reads as a cross
        k = 1.2 if V6 else 1.0
        limb((-0.82, 0.0, 4.45), (-1.42, -0.28, 5.1), (-1.5, -0.68, 5.8), (0.23 * k, 0.2 * k, 0.15 * k), S)
        ellip((-1.5, -0.72, 5.9), (0.17 * k, 0.17 * k, 0.19 * k), S, sub=1)
        if V5:
            sword_slant((-1.5, -0.74, 5.95), (-0.5, -0.2, 0.9), L=3.45, w=0.25)
        elif A2:   # blade leaned ~35 deg sideways (outwards), short guard: no cross against the sky
            sword((-1.5, -0.74, 5.95), (-0.55, -0.35, 0.75), L=2.9, guard=0.33)
        else:
            sword((-1.5, -0.74, 5.95), (-0.25, -0.55, 0.8), L=2.9)
        # left arm with a kite shield
        limb((0.82, 0.0, 4.45), (1.18, -0.2, 3.6), (1.08, -0.55, 3.05), (0.23, 0.2, 0.15), S)
        sh = [(-0.75, 0.55), (-0.6, 0.85), (0.0, 0.95), (0.6, 0.85), (0.75, 0.55), (0.62, -0.3), (0.0, -1.35),
              (-0.62, -0.3)]
        with xf((1.3, -0.72, 3.1), 0.42):
            prism(sh, 0.16, (0, 0, 0), S)
            prism([(x * 0.86, z * 0.86 + 0.02) for x, z in sh], 0.06, (0, -0.1, 0), D)
            prism([(0, 0.5), (0.32, -0.1), (0, -0.7), (-0.32, -0.1)], 0.06, (0, -0.15, 0), 'Gold')
    else:
        # B: presenting the sword level across the body, both hands
        limb((-0.82, 0.0, 4.45), (-1.05, -0.45, 3.75), (-0.55, -0.8, 3.55), (0.23, 0.2, 0.15), S)
        limb((0.82, 0.0, 4.45), (1.05, -0.45, 3.8), (0.75, -0.85, 3.65), (0.23, 0.2, 0.15), S)
        ellip((-0.5, -0.84, 3.55), (0.17, 0.19, 0.16), S, sub=1)
        ellip((0.78, -0.88, 3.62), (0.17, 0.19, 0.15), S, sub=1)
        sword((-0.5, -0.86, 3.6), (1, -0.05, 0.03), L=3.0, guard_axis=(0, 0, 1))


def figure_warrior():
    S, D = 'StatueC', 'StatueD'
    legs(S, fr=(-0.45, -0.3), fl=(0.5, 0.25), boots=D)
    lathe([(0, 1.75), (0.98, 1.75), (0.75, 3.05), (0, 3.05)], 'StatueR' if A2 else S, segs=8)
    torso(S, w=0.84, d=0.5)
    ring(0.6, 0.72, 2.9, 3.12, D, segs=8)
    pauldrons(D, s=0.44)
    head(S, beard=True)
    ellip((0, 0.0, 5.42), (0.39, 0.42, 0.36), D, sub=2, cut=-0.15)                              # helmet
    box((0.08, 0.1, 0.42), (0, -0.42, 5.2), D)                                                    # nasal
    box((0.08, 0.6, 0.12), (0, 0.0, 5.78), D)                                                    # crest ridge
    # left arm: round shield
    limb((0.85, 0.0, 4.4), (1.15, -0.3, 3.6), (0.95, -0.7, 3.4), (0.24, 0.2, 0.16), S)
    with xf((1.3, -0.65, 3.55), 0.5):
        cyl(1.05, 0.16, (0, 0, 0), S, segs=12, rot=(PI / 2, 0, 0))
        rim = [(1.02 * math.cos(2 * PI * i / 12), -0.02, 1.02 * math.sin(2 * PI * i / 12)) for i in range(13)]
        tube(rim, [0.1] * 13, D, segs=4)
        ellip((0, -0.12, 0), (0.24, 0.12, 0.24), 'Gold', sub=1)
    # right arm: axe resting on the shoulder
    limb((-0.85, 0.0, 4.4), (-1.0, -0.55, 3.75), (-0.55, -0.75, 4.25), (0.24, 0.2, 0.16), S)
    ellip((-0.52, -0.78, 4.28), (0.17, 0.17, 0.17), S, sub=1)
    h0, h1 = Vector((-0.45, -0.95, 3.7)), Vector((-0.95, 0.55, 5.8))
    tube([h0, h1], [0.08, 0.08], 'StatueD', segs=5)
    dd = (h1 - h0).normalized()
    ax = h1 - dd * 0.35
    with xf(tuple(ax), math.atan2(dd.y, dd.x)):
        blade = [(0, 0.28), (0.15, 0.3), (0.85, 0.6), (0.95, 0.0), (0.85, -0.6), (0.15, -0.3), (0, -0.28)]
        prism([(-z, -x) for x, z in blade], 0.1, (0, 0, 0), 'Blade')       # blade hangs down from the haft


def figure_mage():
    S, D = 'StatueC', 'StatueD'
    lathe([(0, 0.05), (1.3, 0.05), (1.15, 0.9), (0.82, 2.6), (0.62, 3.2), (0, 3.2)], S, segs=10)  # robe
    box((0.42, 0.7, 0.22), (-0.35, -0.95, 0.12), D, bevel=0.05)                                    # toe
    if A2:
        lathe([(1.22, 0.05), (1.34, 0.05), (1.22, 0.75), (1.1, 0.75)], 'StatueR', segs=10)          # robe hem
        tube([(0, -0.66, 3.1), (0, -0.98, 1.6), (0, -1.2, 0.3)], [(0.3, 0.05), (0.36, 0.05), (0.42, 0.05)],
             'StatueR', segs=4, side=(1, 0, 0))                                                    # front panel
    torso(S, w=0.72, d=0.44)
    ring(0.58, 0.68, 2.95, 3.15, D, segs=8)
    lathe([(0.5, 4.3), (0.95, 4.35), (0.7, 4.85), (0.45, 4.8)], 'StatueR' if A2 else S, segs=10)  # mantle
    head(S, beard=True)
    ellip((0, -0.19, 4.6), (0.3, 0.22, 0.45), S, sub=1, cut=-0.6)                                  # long beard
    lathe([(0.0, 5.45), (0.78, 5.45), (0.78, 5.55), (0.0, 5.6)], D, segs=12)                     # hat brim
    tube([(0, 0, 5.5), (0, 0.05, 6.2), (0.1, 0.25, 6.85), (0.25, 0.45, 7.15)],
         [0.44, 0.3, 0.14, 0.02], D, segs=8)                                                       # hat
    # right arm: staff with a glowing orb
    limb((-0.8, 0.0, 4.4), (-1.05, -0.4, 3.7), (-1.05, -0.75, 4.1), (0.24, 0.21, 0.16), S)
    ellip((-1.05, -0.78, 4.15), (0.16, 0.16, 0.18), S, sub=1)
    tube([(-1.05, -0.8, 0.05), (-1.05, -0.8, 6.5)], [0.08, 0.07], D, segs=5)
    for i in range(3):
        a = i * 2 * PI / 3
        tube([(-1.05, -0.8, 6.3), (-1.05 + 0.26 * math.cos(a), -0.8 + 0.26 * math.sin(a), 6.75),
              (-1.05 + 0.1 * math.cos(a), -0.8 + 0.1 * math.sin(a), 7.15)], [0.05, 0.05, 0.03], 'Gold', segs=4)
    ellip((-1.05, -0.8, 6.8), (0.2, 0.2, 0.2), 'Glow', sub=1)
    # left arm: open book
    limb((0.8, 0.0, 4.4), (1.0, -0.3, 3.6), (0.55, -0.85, 3.85), (0.24, 0.21, 0.16), S)
    with xf((0.4, -0.98, 3.95), 0.0):
        box((0.62, 0.42, 0.08), (-0.3, 0, 0), D, rot=(0.5, 0.2, 0))
        box((0.62, 0.42, 0.08), (0.3, 0, 0), D, rot=(0.5, -0.2, 0))
        box((0.55, 0.36, 0.04), (-0.3, -0.02, 0.05), 'Blade', rot=(0.5, 0.2, 0))
        box((0.55, 0.36, 0.04), (0.3, -0.02, 0.05), 'Blade', rot=(0.5, -0.2, 0))


def figure_hunter():
    S, D = 'StatueC', 'StatueD'
    legs(S, fr=(-0.36, -0.45), fl=(0.48, 0.3), boots=D)
    lathe([(0, 2.1), (0.86, 2.1), (0.7, 3.05), (0, 3.05)], 'StatueR' if A2 else S, segs=8)
    torso(S, w=0.74, d=0.44)
    ring(0.56, 0.66, 2.9, 3.1, D, segs=8)
    cloak(D, z_top=4.65, z_bot=2.4, r_top=0.8, r_bot=1.2, back=0.2)
    head(S)
    tube([(0, 0.05, 4.85), (0, 0.02, 5.4), (0, 0.18, 5.85), (0, 0.6, 5.85)],
         [(0.42, 0.42), (0.44, 0.46), (0.3, 0.3), (0.04, 0.04)], D, segs=8)                       # hood
    # quiver on the back
    tube([(0.25, 0.55, 3.2), (-0.35, 0.6, 4.9)], [0.2, 0.22], D, segs=6)
    for i in range(3):
        box((0.05, 0.22, 0.4), (-0.35 + i * 0.12, 0.6, 5.1 + i * 0.05), 'Blade', rot=(0, -0.35, 0))
    # left arm out with the bow
    bx = 0.8 if A2 else 0.0      # A2: bow arm reaches 0.8 further out of the outline
    limb((0.8, 0.0, 4.4), (1.35 + bx * 0.5, -0.25, 4.3), (1.85 + bx, -0.55, 4.25), (0.23, 0.2, 0.15), S)
    ellip((1.88 + bx, -0.57, 4.25), (0.16, 0.17, 0.18), S, sub=1)
    bow_c = Vector((1.88 + bx, -0.6, 4.25))
    pts = [bow_c + Vector((0.35 * math.cos(a) - 0.35, 0.0, 1.55 * math.sin(a))) for a in
           (-PI / 2, -PI / 3, -PI / 6, 0, PI / 6, PI / 3, PI / 2)]
    pts = [bow_c + Vector((0.4 * math.cos(t * PI / 2) - 0.05, -0.05, 1.6 * t)) for t in (-1, -0.66, -0.33, 0, 0.33,
                                                                                          0.66, 1)]
    tube(pts, [0.04, 0.07, 0.08, 0.09, 0.08, 0.07, 0.04], 'StatueB' if A2 else D, segs=4)
    tube([pts[0], pts[-1] + Vector((0, 0, 0))], [0.02, 0.02], 'Blade', segs=3)                  # string
    # right hand drawing an arrow back to the cheek
    limb((-0.8, 0.0, 4.4), (-0.95, -0.15, 3.9), (-0.25, -0.5, 4.75), (0.23, 0.2, 0.15), S)
    ellip((-0.22, -0.52, 4.75), (0.15, 0.16, 0.16), S, sub=1)
    tip = Vector((2.25 + bx, -0.62, 4.28 - bx * 0.15))
    tube([(-0.25, -0.55, 4.76), tip], [0.03, 0.03], 'StatueD', segs=3)
    cyl(0.07, 0.25, tuple(tip), 'Blade', segs=4, r2=0.0, rot=(0, PI / 2 + 0.19 - (0.05 if A2 else 0), 0))


def figure_priest():
    S, D = 'StatueC', 'StatueD'
    lathe([(0, 0.05), (1.25, 0.05), (1.1, 0.9), (0.8, 2.6), (0.62, 3.2), (0, 3.2)], S, segs=10)
    if A2:
        lathe([(1.17, 0.05), (1.3, 0.05), (1.16, 0.8), (1.04, 0.8)], 'StatueR', segs=10)           # robe hem
    torso(S, w=0.7, d=0.44)
    ring(0.58, 0.68, 2.95, 3.15, 'Gold', segs=8)
    for sx in (-1, 1):                                                                             # stole
        box((0.24, 0.06, 2.9), (sx * 0.26, -0.75, 2.6), 'StatueR' if A2 else D, rot=(-0.16, 0, 0))
    lathe([(0.5, 4.25), (1.0, 4.3), (0.74, 4.85), (0.45, 4.8)], D, segs=10)                       # shoulder cape
    head(S)
    ellip((0, 0.12, 5.42), (0.38, 0.38, 0.35), S, sub=1, cut=-0.3)                                 # hood back
    lathe([(0.34, 5.5), (0.4, 5.5), (0.4, 5.62), (0.34, 5.62)], 'Gold', segs=8)                   # circlet
    # right arm raises a staff with a sun disc (dawn), no religious symbols
    limb((-0.8, 0.0, 4.4), (-1.2, -0.2, 5.1), (-1.15, -0.45, 5.75), (0.24, 0.21, 0.16), S)
    ellip((-1.15, -0.47, 5.8), (0.16, 0.17, 0.18), S, sub=1)
    tube([(-1.15, -0.45, 3.2), (-1.15, -0.45, 7.3)], [0.07, 0.06], D, segs=5)
    with xf((-1.15, -0.5, 7.7), 1.2 if A2 else 0.0, 0.7 if A2 else 1.0):   # A2: 30% smaller, turned side-on
        cyl(0.42, 0.12, (0, 0.06, 0), 'Gold', segs=12, rot=(PI / 2, 0, 0))
        for i in range(12):
            a = i * 2 * PI / 12
            L = 0.95 if i % 2 == 0 else 0.72
            prism([(-0.09, 0.0), (0.09, 0.0), (0.0, L - 0.4)], 0.08, (0.4 * math.cos(a), 0, 0.4 * math.sin(a)),
                  'Gold', rot=(0, PI / 2 - a, 0))
    # left hand open, palm forward
    limb((0.8, 0.0, 4.4), (1.05, -0.35, 3.75), (0.85, -0.8, 4.2), (0.24, 0.21, 0.16), S)
    box((0.3, 0.1, 0.36), (0.83, -0.86, 4.35), S, rot=(0.2, 0, 0))


FIGS = {'warrior': figure_warrior, 'mage': figure_mage, 'hunter': figure_hunter, 'priest': figure_priest}


# ================================================================ furniture
def lantern_post(x, y, seed, h=7.4):
    bb(x - 0.75, x + 0.75, y - 0.75, y + 0.75, 0.0, 0.8, 'StoneD', bevel=0.08)
    with xf((x, y, 0.8)):
        lathe([(0, 0), (0.42, 0), (0.42, 0.3), (0.3, 0.45), (0.22, h - 0.8), (0.32, h - 0.6), (0.32, h - 0.45),
               (0, h - 0.45)], 'Metal', segs=6)
        zt = h - 0.45
        box((0.95, 0.95, 0.12), (0, 0, zt + 0.06), 'Metal')
        for sx in (-1, 1):
            for sy in (-1, 1):
                box((0.08, 0.08, 1.15), (sx * 0.4, sy * 0.4, zt + 0.7), 'Metal')
        box((0.62, 0.62, 1.0), (0, 0, zt + 0.68), 'Glow')
        cyl(0.82, 0.6, (0, 0, zt + 1.25), 'Metal', segs=4, r2=0.12, rot=(0, 0, PI / 4))
        ellip((0, 0, zt + 1.95), (0.13, 0.13, 0.13), 'Metal', sub=0)
    return (x, y, 0.8 + h + 0.25)


def bench_arc(r0, r1, a0, a1, seed, z_seat=1.55, back=False, moss_on=True):
    segs = max(3, int(abs(a1 - a0) * (r0 + r1) / 2 / 2.2))
    lathe([(r0, z_seat - 0.45), (r1, z_seat - 0.45), (r1 + 0.06, z_seat - 0.2), (r1 - 0.04, z_seat),
           (r0 + 0.04, z_seat), (r0 - 0.06, z_seat - 0.2)], 'StoneL', segs=segs, a0=a0, a1=a1)
    nleg = 2 if abs(a1 - a0) * r0 < 9 else 3
    for i in range(nleg):
        a = a0 + (a1 - a0) * (0.12 + 0.76 * i / (nleg - 1))
        c = polar((r0 + r1) / 2, a, (z_seat - 0.45) / 2)
        box(((r1 - r0) - 0.3, 0.7, z_seat - 0.45), c, 'StoneD', rot=(0, 0, a))
    if back:
        lathe([(r1 - 0.05, z_seat), (r1 + 0.45, z_seat), (r1 + 0.5, z_seat + 1.05), (r1 + 0.05, z_seat + 1.1)],
              'StoneM', segs=segs, a0=a0, a1=a1)
        lathe([(r1 - 0.1, z_seat + 1.05), (r1 + 0.6, z_seat + 1.05), (r1 + 0.6, z_seat + 1.3), (r1 - 0.1, z_seat + 1.3)],
              'StoneL', segs=segs, a0=a0 - 0.01, a1=a1 + 0.01)
    if not moss_on:
        return
    rr = random.Random(seed)
    a = a0 + (a1 - a0) * rr.uniform(0.2, 0.8)
    p = polar(r1 - 0.2, a, 0.05)
    moss(p[0], p[1], 0.05, 0.45, seed)


def beast(loc, yaw, s=1.0, m='StoneM', lo=False):
    """Beast-head spout (rzygacz), mouth towards local -Y, returns the mouth point."""
    with xf(loc, yaw, s):
        ellip((0, 0, 0), (0.55, 0.6, 0.5), m, sub=1)
        box((0.6, 0.75, 0.42), (0, -0.62, -0.05), m, rot=(0.15, 0, 0), bevel=0.06)              # snout
        box((0.5, 0.55, 0.14), (0, -0.62, -0.38), m, rot=(-0.25, 0, 0))                          # lower jaw
        for sx in (-1, 1):
            cyl(0.18, 0.45, (sx * 0.32, 0.12, 0.35), m, segs=4, r2=0.0, rot=(0.4, sx * 0.4, 0))  # ears
            box((0.16, 0.08, 0.1), (sx * 0.24, -0.5, 0.2), 'Soot', rot=(0, 0, -sx * 0.3))        # brows/eyes
        ellip((0, 0.25, -0.15), (0.62, 0.5, 0.55), m, sub=0 if lo else 1, cut=-0.6)            # mane
    M = XF[-1] @ Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(s, 4)
    return M @ Vector((0, -1.0, -0.22)), (M.to_3x3() @ Vector((0, -1, 0))).normalized()


def stream(p0, d, p2, r0=0.17, r1=0.24, arc=0.9, n=8, foam=True):
    p0, p2 = Vector(p0), Vector(p2)
    dist = (p2 - p0).length
    p1 = p0 + Vector(d) * dist * 0.45 + Vector((0, 0, arc))
    pts = bezier(p0, p1, p2, n)
    tube(pts, [r0 + (r1 - r0) * i / (n - 1) for i in range(n)], 'Stream', segs=6)
    if foam:
        lathe([(0, 0), (0.75, 0), (0.6, 0.1), (0, 0.12)], 'Foam', segs=6, c=(p2.x, p2.y, p2.z - 0.04))


def fire_bowl(x, y, z):
    cyl(0.45, 1.1, (x, y, z), 'StoneD', segs=6)
    with xf((x, y, z + 1.1)):
        lathe([(0, 0), (0.35, 0), (0.85, 0.5), (0.9, 0.62), (0.75, 0.6), (0, 0.25)], 'Iron', segs=10)
        for i in range(3):
            a = i * 2 * PI / 3 + 0.3
            cyl(0.32 - 0.07 * i, 0.9 + 0.3 * (i == 0), (0.18 * math.cos(a) * (i > 0), 0.18 * math.sin(a) * (i > 0),
                                                         0.3), 'Flame', segs=5, r2=0.0)
        for i in range(5):
            a = i * 2 * PI / 5
            box((0.5, 0.18, 0.18), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.32), 'Wood', rot=(0, 0.2, a))
    return (x, y, z + 2.2)


def rose(r_in, r_card, r_diag, w_card, w_diag, z=0.05, h=0.05, gold_north=True):
    """Compass rose inlay in the paving: each point split light / dark along its axis."""
    for k in range(8):
        a = k * PI / 4
        card = k % 2 == 0
        r_out, w = (r_card, w_card) if card else (r_diag, w_diag)
        tip = (r_out * math.cos(a), r_out * math.sin(a))
        mid = (r_in * math.cos(a), r_in * math.sin(a))
        n = (-math.sin(a), math.cos(a))
        bl = (mid[0] + n[0] * w, mid[1] + n[1] * w)
        br = (mid[0] - n[0] * w, mid[1] - n[1] * w)
        flat_poly([mid, tip, bl], z, z + h, 'StoneL')
        flat_poly([mid, br, tip], z, z + h, 'StoneDD')
        if card and k == 2 and gold_north:
            t2 = (tip[0] - math.cos(a) * 1.8, tip[1] - math.sin(a) * 1.8)
            flat_poly([t2, (tip[0], tip[1]), (t2[0] + n[0] * 0.5, t2[1] + n[1] * 0.5)], z + h, z + h + 0.02, 'Gold')
            flat_poly([t2, (t2[0] - n[0] * 0.5, t2[1] - n[1] * 0.5), (tip[0], tip[1])], z + h, z + h + 0.02, 'Gold')


def plaque(x, y, z, w, h, yaw=0.0):
    with xf((x, y, z), yaw):
        box((w + 0.3, 0.14, h + 0.3), (0, -0.02, 0), 'Gold')
        box((w, 0.16, h), (0, -0.05, 0), 'StoneDD')
        for i in range(3):     # engraved lines (gilded)
            box((w * (0.75 - 0.15 * i), 0.04, 0.09), (0, -0.14, h * 0.25 - i * h * 0.25), 'Gold')


# ================================================================ V5: bowl, two-tier plinth, founder
def octo(ap, z0, z1, m, ap2=None, chamfer=0.0):
    """Octagonal drum by apothem, faces on the axes and the diagonals."""
    k = 1 / math.cos(PI / 8)
    r0, r1 = ap * k, (ap if ap2 is None else ap2) * k
    prof = [(0, z0), (r0, z0)]
    prof += [(r1, z1 - chamfer), (r1 - chamfer, z1)] if chamfer else [(r1, z1)]
    lathe(prof + [(0, z1)], m, segs=8, phase=PI / 8)


def block(x0, x1, y0, y1, z0, z1, m, c=0.14):
    """Stone block with chamfered upright corners only (28 triangles)."""
    flat_poly([(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c),
               (x0, y0 + c)], z0, z1, m)


def niche(z0, z1, w_out, w_in, z_in, z_spring, y0, y1, m):
    """Arched frame between y0 (front) and y1; opening from z_in up to a round arch springing at z_spring."""
    r = w_in / 2
    arc = [(r * math.cos(t), z_spring + r * math.sin(t)) for t in (PI * i / 6 for i in range(7))]
    out = [(-w_out / 2, z_in), (-w_out / 2, z1), (w_out / 2, z1), (w_out / 2, z_in), (r, z_in)] + arc + [(-r, z_in)]
    prism(out, y1 - y0, (0, (y0 + y1) / 2, 0), m)
    bb(-w_out / 2, w_out / 2, y0, y1, z0, z_in, 'StoneM')
    bb(-w_in / 2 - 0.22, w_in / 2 + 0.22, y0 - 0.22, y0 + 0.1, z_in - 0.3, z_in, 'StoneL')                    # sill
    prism([(-0.26, 0.62), (0.26, 0.62), (0.17, -0.12), (-0.17, -0.12)], 0.22, (0, y0 - 0.06, z_spring + r), 'StoneL')


def relief(name, y):
    """Half-length bas-relief of a class (about 2 wide, 3.7 high) with its attribute gilded; faces local -Y."""
    S, D = 'Statue', 'StatueD'
    bust = [(-0.98, 0), (-0.98, 1.35), (-0.8, 1.75), (-0.3, 2.0), (0.3, 2.0), (0.8, 1.75), (0.98, 1.35), (0.98, 0)]
    prism(bust, 0.4, (0, y - 0.1, 0), S)

    def disc(r, x, z, d, m, n=10, yy=0.0):
        prism([(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n)) for i in range(n)], d, (x, y + yy, z), m)
    face = [(-0.3, 0.5), (0.3, 0.5), (0.36, 0.1), (0.2, -0.38), (-0.2, -0.38), (-0.36, 0.1)]
    if name == 'warrior':
        prism(face, 0.6, (0, y - 0.15, 2.4), S)
        prism([(-0.46, -0.1), (-0.46, 0.35), (-0.2, 0.75), (0.2, 0.75), (0.46, 0.35), (0.46, -0.1), (0.3, 0.12),
               (-0.3, 0.12)], 0.75, (0, y - 0.17, 2.45), D)                                                  # helmet
        disc(0.8, 0.0, 0.95, 0.24, D, 12, -0.38)
        disc(0.62, 0.0, 0.95, 0.12, 'Gold', 12, -0.52)
        disc(0.24, 0.0, 0.95, 0.22, D, 8, -0.58)
    elif name == 'mage':
        prism(face, 0.6, (0, y - 0.15, 2.35), S)
        prism([(-0.85, 0.0), (-0.42, 0.18), (-0.1, 1.15), (0.22, 1.3), (0.42, 0.18), (0.85, 0.0)], 0.7,
              (0, y - 0.17, 2.6), D)                                                                         # hat
        prism([(-0.8, 0.0), (-0.72, 0.8), (0, 0.6), (0.72, 0.8), (0.8, 0.0), (0, -0.2)], 0.2, (0, y - 0.4, 0.5), 'Gold')
        disc(0.3, 0.0, 1.45, 0.3, 'Gold', 8, -0.4)
    elif name == 'hunter':
        prism([(-0.62, -0.5), (-0.5, 0.35), (0.0, 0.95), (0.5, 0.35), (0.62, -0.5)], 0.62, (0, y - 0.15, 2.4), D)   # hood
        prism([(px * 0.85, pz * 0.8) for px, pz in face], 0.3, (0, y - 0.42, 2.35), S)
        bow = [(-0.9 + 0.75 * math.cos(t * PI / 2), 0.2 + 1.05 * (t + 1)) for t in (-1, -0.6, -0.2, 0.2, 0.6, 1)]
        tube([(px + 0.35, y - 0.42, pz) for px, pz in bow], [0.07, 0.11, 0.13, 0.13, 0.11, 0.07], 'Gold', segs=4)
        tube([(bow[0][0] + 0.35, y - 0.4, bow[0][1]), (bow[-1][0] + 0.35, y - 0.4, bow[-1][1])], [0.04, 0.04], 'Blade',
             segs=3)
    else:
        prism(face, 0.6, (0, y - 0.15, 2.4), S)
        prism([(-0.55, -0.6), (-0.52, 0.4), (-0.3, 0.72), (0.3, 0.72), (0.52, 0.4), (0.55, -0.6)], 0.3,
              (0, y - 0.02, 2.4), D)                                                                         # cowl
        star = [((0.82 if i % 2 == 0 else 0.5) * math.cos(PI * i / 8), (0.82 if i % 2 == 0 else 0.5) * math.sin(PI * i / 8))
                for i in range(16)]
        prism(star, 0.16, (0, y - 0.38, 0.95), 'Gold')
        disc(0.32, 0.0, 0.95, 0.16, S, 8, -0.48)


def relief6(name, y):
    """V6 relief: pale bust on the dark niche back, one big gilded attribute per class with its own outline."""
    S, D = 'Blade', 'StatueC'       # headgear one tone under the face, both pale against the niche
    zf = 2.62
    prism([(-1.02, 0), (-1.02, 1.5), (-0.82, 1.95), (-0.3, 2.2), (0.3, 2.2), (0.82, 1.95), (1.02, 1.5), (1.02, 0)], 0.4,
          (0, y - 0.1, 0), S)

    def poly(pts, x, z, d, m, yy):
        prism(pts, d, (x, y + yy, z), m)

    def disc(r, x, z, d, m, n, yy):
        poly([(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n)) for i in range(n)], x, z, d, m, yy)
    face = [(-0.32, 0.5), (0.32, 0.5), (0.38, 0.1), (0.2, -0.4), (-0.2, -0.4), (-0.38, 0.1)]
    if name == 'warrior':            # heater shield with a dark bend, open helmet with a comb
        poly(face, 0, zf, 0.6, S, -0.15)
        poly([(-0.5, -0.3), (-0.5, 0.35), (-0.24, 0.75), (-0.08, 1.05), (0.08, 1.05), (0.24, 0.75), (0.5, 0.35), (0.5, -0.3),
              (0.3, 0.12), (-0.3, 0.12)], 0, zf + 0.05, 0.75, D, -0.17)
        prism([(-0.55, -0.1), (-0.55, 0.25), (0.35, 0.62), (0.55, 0.3), (0.55, -0.1)], 0.16, (0, y - 0.2, zf + 0.78), 'Gold',
              rot=(0, 0, PI / 2))                                                                   # comb
        sh = [(-0.88, 0.95), (0.88, 0.95), (0.88, 0.1), (0.5, -0.65), (0, -1.05), (-0.5, -0.65), (-0.88, 0.1)]
        poly([(a * 1.13, b * 1.08) for a, b in sh], 0, 1.14, 0.2, 'StoneDD', -0.38)
        poly(sh, 0, 1.14, 0.14, 'Gold', -0.52)
        poly([(-0.88, 0.95), (-0.45, 0.95), (0.7, -0.26), (0.5, -0.65)], 0, 1.14, 0.1, 'StoneDD', -0.6)
    elif name == 'mage':             # tall hat, open book, orb of light above it
        poly(face, 0, 2.5, 0.6, S, -0.15)
        poly([(-0.98, 0.0), (-0.45, 0.2), (-0.12, 1.05), (0.26, 1.24), (0.45, 0.2), (0.98, 0.0)], 0, 2.74, 0.7, D, -0.17)
        bk = [(-1.08, 0.0), (-1.0, 1.05), (0, 0.8), (1.0, 1.05), (1.08, 0.0), (0, -0.25)]
        poly(bk, 0, 0.3, 0.24, 'Gold', -0.42)
        for sx in (-1, 1):
            poly([(sx * 0.1, 0.0), (sx * 0.86, 0.17), (sx * 0.8, 0.86), (sx * 0.1, 0.68)], 0, 0.3, 0.1, S, -0.55)
        disc(0.42, 0.0, 1.6, 0.3, 'Glow', 8, -0.42)
    elif name == 'hunter':           # pointed hood, big drawn bow with an arrow, tilted across the chest
        poly([(-0.68, -0.62), (-0.56, 0.35), (0.0, 1.05), (0.56, 0.35), (0.68, -0.62)], 0, zf, 0.62, D, -0.15)
        poly([(a * 0.85, b * 0.8) for a, b in face], 0, zf - 0.02, 0.3, S, -0.42)
        poly([(-1.0, 0.0), (-1.0, 1.4), (-0.7, 1.75), (0, 1.55), (0.7, 1.75), (1.0, 1.4), (1.0, 0.0)], 0, 0.02, 0.12, 'StatueB',
             -0.32)                                                                                 # dark cape behind the bow
        ca, sa = math.cos(0.62), math.sin(0.62)

        def at(u, v, yy=-0.5):       # u along the arrow, v along the bow
            return (0.02 + u * ca - v * sa, y + yy, 1.12 + u * sa + v * ca)
        bow = [(0.12 + 0.55 * math.cos(t * PI / 2), 1.32 * t) for t in (-1, -0.66, -0.25, 0.25, 0.66, 1)]
        tube([at(u, v) for u, v in bow], [0.1, 0.18, 0.23, 0.23, 0.18, 0.1], 'Gold', segs=4)
        tube([at(*bow[0]), at(-0.5, 0), at(*bow[-1])], [0.05] * 3, 'Blade', segs=3)
        tube([at(-0.72, 0, -0.56), at(0.85, 0, -0.56)], [0.1, 0.1], 'Gold', segs=4)
        tube([at(0.8, 0, -0.56), at(1.18, 0, -0.56)], [0.27, 0.01], 'Gold', segs=4)
    else:                            # cowl, sun with eight long rays round a pale core
        poly(face, 0, zf, 0.6, S, -0.15)
        poly([(-0.62, -0.7), (-0.58, 0.4), (-0.34, 0.8), (0.34, 0.8), (0.58, 0.4), (0.62, -0.7)], 0, zf, 0.3, D, -0.02)
        star = [((1.11 if i % 2 == 0 else 0.6) * math.cos(PI * i / 8), (1.11 if i % 2 == 0 else 0.6) * math.sin(PI * i / 8))
                for i in range(16)]
        poly(star, 0, 1.13, 0.2, 'Gold', -0.4)
        disc(0.46, 0.0, 1.13, 0.12, 'StoneDD', 10, -0.52)
        disc(0.34, 0.0, 1.13, 0.2, 'Gold', 8, -0.54)


def drip(x, y, z_top, w, h):
    """Tapering soot / water stain on a wall facing local -Y (y = wall face), hung from z_top."""
    prism([(-w / 2, 0), (w / 2, 0), (w * 0.34, -h * 0.55), (w * 0.08, -h), (-w * 0.2, -h * 0.7)], 0.08,
          (x, y, z_top), 'Soot')


def big_fire(x, y, z, seed):
    """Large corner fire bowl: iron dish r 1.6 on a stone foot, a tongue of flame ~3.6 high. Returns the light point."""
    rr = random.Random(seed)
    lathe([(0, 0), (0.95, 0), (0.55, 0.45), (0.6, 0.7), (0, 0.7)], 'StoneD', segs=6, c=(x, y, z))
    lathe([(0, 0.62), (0.55, 0.62), (1.35, 1.15), (1.62, 1.75), (1.42, 1.75), (1.15, 1.4), (0, 1.35)], 'Iron', segs=8,
          c=(x, y, z))
    zf = z + 1.35
    for i, (rad, h) in enumerate(((0.95, 3.5), (0.6, 2.4), (0.55, 1.8))):
        a = i * PI + rr.uniform(-0.4, 0.4)
        o = 0.0 if i == 0 else 0.7
        cx, cy = x + o * math.cos(a), y + o * math.sin(a)
        tw = rr.uniform(0, 2 * PI)
        tube([(cx, cy, zf), (cx + 0.12 * math.cos(tw), cy + 0.12 * math.sin(tw), zf + h * 0.26),
              (cx - 0.1 * math.cos(tw), cy - 0.1 * math.sin(tw), zf + h * 0.6),
              (cx + 0.2 * math.cos(tw), cy + 0.2 * math.sin(tw), zf + h)],
             [rad * 0.75, rad, rad * 0.5, 0.02], 'Flame', segs=5, side=(1, 0, 0))
    return (x, y, z + 3.6)


FIRES = []


def upper_v5():
    rr = random.Random(29)
    # wider bowl on an octagonal drum (the class figures' pedestals start at r 7.6)
    lathe([(0, 0.4), (4.4, 0.4), (4.4, 0.85), (4.0, 1.05), (4.0, 3.0), (0, 3.0)], 'StoneD', segs=8, phase=PI / 8)
    for k in range(8):
        a = k * PI / 4
        box((0.24, 2.1, 1.5), polar(3.75, a, 2.0), 'StoneM', rot=(0, 0, a))
    lathe([(0, 2.9), (3.8, 2.9), (6.0, 4.05), (6.85, 4.6), (6.95, 5.0), (6.5, 5.12), (6.25, 4.8), (0, 4.6)],
          'StoneL', segs=32)
    lathe([(0, 4.78), (6.55, 4.78), (6.55, 4.86), (0, 4.86)], 'Water', segs=14)
    sec('bowl')
    for k in range(4):
        a = -PI / 2 + k * PI / 2
        p, d = beast(polar(7.1, a, 4.75), a + PI / 2, 1.0)
        stream(p, d, Vector(polar(10.6, a, 1.2)), arc=0.7)
    sec('spouts')
    # ---- lower tier: octagon z 4.6..13.6, arched niches on the axes, piers with fire bowls on the diagonals
    octo(4.35, 4.5, 5.6, 'StoneD', 4.15)
    octo(3.2, 5.6, 12.5, 'StoneDD')                                                                # niche backs
    octo(4.05, 12.3, 12.75, 'StoneD')
    octo(4.45, 12.75, 13.6, 'StoneL', chamfer=0.22)
    for k, name in enumerate(('warrior', 'mage', 'hunter', 'priest')):
        a = -PI / 2 + k * PI / 2
        with xf((0, 0, 0), a + PI / 2):
            niche(5.6, 12.3, 3.3, 2.3, 7.5, 10.45, -3.98, -3.15, 'StoneD' if V6 else 'StoneM')
            with xf((0, 0, 7.5)):
                (relief6 if V6 else relief)(name, -3.3)
            dw, dx = (1.5, 0.08) if V6 else (1.0, 0.0)       # V6: stains half as wide again
            drip(0.0, -3.98, 6.3, 0.7 * dw, 0.75)
            drip(-1.38 + dx, -3.98, 12.3, 0.45 * dw, 3.1 + 0.5 * (k % 2))
            drip(1.36 - dx, -3.98, 12.3, 0.4 * dw, 2.2 + 0.7 * (k % 3))
        p, d = beast(polar(4.15, a, 6.45), a + PI / 2, 0.6, 'StoneL', lo=True)
        stream(p, d, Vector(polar(5.75, a, 4.84)), r0=0.11, r1=0.15, arc=0.3, n=5, foam=False)
        # pier: stacked weathered blocks in three tones, cap, bowl of fire
        b = a + PI / 4
        with xf((0, 0, 0), b + PI / 2):
            block(-1.3, 1.3, -5.5, -3.2, 4.5, 5.9, 'StoneD')
            tones = ('StoneM', 'StoneL', 'StoneM', 'StoneD') if k % 2 else ('StoneL', 'StoneM', 'StoneD', 'StoneM')
            if V6:           # darker piers, so the class figures in the water stand out
                tones = ('StoneD', 'StoneDD', 'StoneD', 'StoneD') if k % 2 else ('StoneDD', 'StoneD', 'StoneDD', 'StoneD')
            zz = 5.9
            for i, h in enumerate((1.9, 1.5, 1.75, 1.45)):
                j = rr.uniform(-0.06, 0.06)
                block(-1.08 + j, 1.08 + j, -5.25 - j, -3.0, zz, zz + h, tones[i])
                zz += h
            bb(-1.35, 1.35, -5.55, -2.9, 12.5, 13.0, 'StoneD')
            block(-1.6, 1.6, -5.8, -2.8, 13.0, 13.75, 'StoneL', 0.3)
            drip(0.55 - 1.0 * (k % 2), -5.27, 12.5, 0.42 * dw, 2.0 + 0.5 * (k % 3))
        fp = polar(4.4, b)
        FIRES.append(big_fire(fp[0], fp[1], 13.75, 500 + k))
    sec('tier1')
    # ---- upper tier: narrower octagon z 13.6..21.6 with corner ribs, plaque and gilded crests
    octo(3.0, 13.6, 14.3, 'StoneD')
    octo(2.75, 14.3, 14.9, 'StoneL', 2.45)
    octo(2.4, 14.9, 17.1, 'StoneM', 2.36)
    octo(2.3, 17.1, 19.9, 'StoneM', 2.26)
    octo(2.46, 17.0, 17.25, 'StoneD')
    octo(2.6, 19.9, 20.3, 'StoneD')
    octo(2.75, 20.3, 21.0, 'StoneL', 3.1)
    octo(3.2, 21.0, 21.6, 'StoneL', chamfer=0.15)
    for k in range(8):
        a = PI / 8 + k * PI / 4
        box((0.42, 0.5, 5.0), polar(2.46, a, 17.4), 'StoneL', rot=(0, 0, a))
    if V6:                   # stains on the diagonal faces, broken by the string course
        for k, (x, w_, h1, h2) in enumerate(((-0.2, 0.8, 2.6, 1.9), (0.22, 0.7, 2.3, 0), (0.15, 0.8, 2.6, 1.5),
                                             (-0.2, 0.75, 2.6, 1.9))):
            with xf((0, 0, 0), k * PI / 2 + PI / 4):
                drip(x, -2.3, 19.9, w_, h1)
                if h2:
                    drip(x + 0.05, -2.4, 17.0, w_ * 0.75, h2)
    plaque(0, -2.42, 18.4, 1.35, 1.7)
    for k in range(1, 4):
        a = -PI / 2 + k * PI / 2
        with xf(polar(2.3, a, 18.4), a + PI / 2):
            prism([(0, 1.05), (0.66, 0), (0, -1.05), (-0.66, 0)], 0.2, (0, -0.02, 0), 'StoneL')
            prism([(0, 0.68), (0.4, 0), (0, -0.68), (-0.4, 0)], 0.12, (0, -0.14, 0), 'Gold')
    sec('tier2')
    # founder, 1.5x the old one
    with xf((0, 0, 21.6), 0.0, 14.25 / 6.0):
        lathe([(0, 0), (1.25, 0), (1.2, 0.14), (0, 0.14)], 'StoneD', segs=10)
        with xf((0, -0.05, 0.1)):
            figure_founder('raised')
    sec('founder')


# ================================================================ bowl, plinth and founder of A / A2
def upper_a():
    # upper bowl on a drum
    lathe([(0, 0.4), (3.4, 0.4), (3.4, 0.8), (3.0, 1.0), (3.0, 3.0), (0, 3.0)], 'StoneD', segs=8, phase=PI / 8)
    for k in range(8):
        a = k * PI / 4
        box((0.9, 0.3, 1.6), polar(3.0, a, 2.0), 'StoneM', rot=(0, 0, a + PI / 2))           # drum panels
    lathe([(0, 2.9), (2.8, 2.9), (5.0, 4.15), (5.95, 4.6), (6.05, 5.0), (5.6, 5.12), (5.35, 4.8), (0, 4.6)],
          'StoneL', segs=32)
    lathe([(0, 4.78), (5.42, 4.78), (5.42, 4.86), (0, 4.86)], 'Water', segs=32)
    for k in range(8):     # corbels under the bowl
        a = PI / 8 + k * PI / 4
        box((1.6, 0.5, 0.9), polar(3.6, a, 3.3), 'StoneM', rot=(0, -0.5, a))
    sec('bowl')
    # four beast spouts on the bowl rim -> lower basin
    for k in range(4):
        a = -PI / 2 + k * PI / 2
        p, d = beast(polar(6.2, a, 4.75), a + PI / 2, 1.0)
        tgt = Vector(polar(10.4, a, 1.2))
        stream(p, d, tgt, arc=0.8)
    sec('spouts')
    # plinth on the bowl
    bb(-2.4, 2.4, -2.4, 2.4, 4.6, 5.45, 'StoneD', bevel=0.12)
    bb(-1.85, 1.85, -1.85, 1.85, 5.45, 11.85, 'StoneM', bevel=0.18)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bb(sx * 1.85 - 0.3, sx * 1.85 + 0.3, sy * 1.85 - 0.3, sy * 1.85 + 0.3, 5.45, 11.85, 'StoneL', bevel=0.06)
    bb(-2.15, 2.15, -2.15, 2.15, 11.85, 12.25, 'StoneD', bevel=0.06)
    bb(-2.4, 2.4, -2.4, 2.4, 12.25, 12.85, 'StoneL', bevel=0.12)
    plaque(0, -1.88, 9.1, 2.2, 1.6)
    for k in range(1, 4):  # rhomb crests on the other three sides
        a = -PI / 2 + k * PI / 2
        with xf(polar(1.9, a, 9.1), a + PI / 2):
            prism([(0, 0.85), (0.6, 0), (0, -0.85), (-0.6, 0)], 0.1, (0, -0.02, 0), 'StoneL')
            prism([(0, 0.45), (0.32, 0), (0, -0.45), (-0.32, 0)], 0.06, (0, -0.1, 0), 'Gold')
    for k in range(4):     # small spouts on the plinth -> bowl
        a = -PI / 2 + k * PI / 2 + (PI / 4 if False else 0)
        p, d = beast(polar(2.15, a, 6.5), a + PI / 2, 0.55, 'StoneL')
        stream(p, d, Vector(polar(4.0, a, 4.84)), r0=0.1, r1=0.14, arc=0.35, n=6)
    for sx in (-1, 1):     # soot / weathering streaks under the cornice
        bb(sx * 1.2 - 0.25, sx * 1.2 + 0.25, -1.9, -1.86, 10.4, 11.85, 'Soot')
    if A2:   # wide stains (>= 0.6): under each plinth spout, under the cornice, under the big spouts on the bowl
        for k in range(4):
            a = -PI / 2 + k * PI / 2
            with xf((0, 0, 0), a + PI / 2):
                bb(-0.38, 0.38, -1.905, -1.86, 5.45, 6.2, 'Soot')
                for x0, w_, z0 in ((-1.55, 0.7, 10.2), (0.6, 0.65, 10.7)):
                    bb(x0, x0 + w_, -1.905, -1.86, z0, 11.85, 'Soot')
                lathe([(5.62, 3.7), (5.99, 4.58), (5.95, 4.62), (5.57, 3.73)], 'Soot', segs=2,
                      a0=-PI / 2 - 0.07, a1=-PI / 2 + 0.07)
                lathe([(3.03, 1.05), (3.03, 2.9), (3.07, 2.9), (3.07, 1.05)], 'Soot', segs=1,
                      a0=-PI / 2 - 0.11, a1=-PI / 2 + 0.11)
    sec('plinth')
    # founder statue (height 9.5)
    with xf((0, 0, 12.85), 0.0, 9.5 / 6.0):
        lathe([(0, 0), (1.6, 0), (1.6, 0.18), (0, 0.18)], 'StoneD', segs=10)
        figure_founder('raised')
    sec('founder')


# ================================================================ VERSION A
def build_A():
    global LIGHTS, CAMS, ARRIVE
    rr = random.Random(11)
    ps = 32 if V5 else 40
    # paving disc and mosaic
    lathe([(0, -0.1), (19.3, -0.1), (19.3, 0.05), (0, 0.05)], 'Pave', segs=ps)
    ring(18.5, 19.35, 0.05, 0.1, 'StoneDD', segs=ps)
    ring(13.4, 13.9, 0.05, 0.1, 'StoneL', segs=ps)
    rose(13.35, 22.0, 18.0, 2.3, 1.3)
    sec('paving')
    # lower basin
    rf, sf = (12.5, 16) if V5 else (12.0, 40)       # floor and water end inside the wall
    lathe([(0, 0), (rf, 0), (rf, 0.4), (0, 0.4)], 'StoneDD', segs=sf)
    ring(12.9, 13.4, 0.0, 0.45, 'StoneD', segs=40)
    ring(11.9, 13.05, 0.0, 1.6, 'StoneM', segs=40)
    lathe([(11.6, 1.6), (13.35, 1.6), (13.5, 1.8), (13.35, 2.0), (11.7, 2.0), (11.5, 1.8)], 'StoneL', segs=40)
    rf = 12.4 if V5 else 11.92
    lathe([(0, 1.12), (rf, 1.12), (rf, 1.22), (0, 1.22)], 'Water', segs=sf)
    for k in range(8):     # pilasters between the steps
        a = PI / 8 + k * PI / 4
        box((0.5, 1.2, 1.5), polar(13.1, a, 0.8), 'StoneD', rot=(0, 0, a))
    for k in range(14):    # moss and dark weathering on the rim
        a = rr.uniform(0, 2 * PI)
        if min(abs((a % (PI / 2)) - 0), abs((a % (PI / 2)) - PI / 2)) < 0.3:
            continue
        p = polar(13.15, a)
        moss(p[0], p[1], 0.35, rr.uniform(0.4, 0.7), 40 + k)
    sec('basin')
    # steps from four sides up to the walkable rim, a submerged ledge inside
    for k in range(4):
        a = -PI / 2 + k * PI / 2
        with xf((0, 0, 0), a + PI / 2):
            bb(-3.2, 3.2, -15.5, -13.2, 0.0, 0.68, 'StoneL', bevel=0.06)
            bb(-3.2, 3.2, -14.45, -13.0, 0.0, 1.34, 'StoneL', bevel=0.06)
            bb(-3.45, -3.2, -15.5, -13.0, 0.0, 0.7, 'StoneD')
            bb(3.2, 3.45, -15.5, -13.0, 0.0, 0.7, 'StoneD')
            bb(-2.6, 2.6, -11.95, -10.5, 0.4, 0.85, 'StoneL')
    sec('steps')
    (upper_v5 if V5 else upper_a)()
    # class pedestals at the diagonals, figures facing outwards
    order = (('warrior', -3 * PI / 4), ('mage', -PI / 4), ('hunter', PI / 4), ('priest', 3 * PI / 4))
    for name, a in order:
        c = polar(9.2, a)
        with xf(c, a + PI / 2):
            bb(-1.6, 1.6, -1.6, 1.6, 0.4, 0.95, 'StoneD', bevel=0.08)
            bb(-1.35, 1.35, -1.35, 1.35, 0.95, 3.6, 'StoneM', bevel=0.12)
            cw = 1.8 if V6 else 1.6
            bb(-cw, cw, -cw, cw, 3.6, 4.0, 'StoneL', bevel=0.08)
            bb(-0.8, 0.8, -1.4, -1.33, 2.0, 2.9, 'Gold')
            moss(1.2, -1.2, 1.15, 0.4, sum(map(ord, name)) % 97 if V5 else hash(name) % 97)
            with xf((0, 0, 4.0), 0.0, (7.8 if V6 else 6.5 if A2 else 5.6) / 6.0):
                FIGS[name]()
        sec('fig_' + name)
    # benches (8) and lanterns (4) on the outer ring, fire bowls at the main steps
    for q in range(4):
        base = q * PI / 2
        for (u0, u1) in ((0.26, 0.66), (0.91, 1.31)):
            bench_arc(15.75, 17.15, base + u0, base + u1, 60 + q * 2 + int(u0 * 10))
    sec('benches')
    LIGHTS = []
    for q in range(4):
        a = PI / 4 + q * PI / 2
        p = polar(18.5 if A2 else 16.45, a)
        LIGHTS.append((lantern_post(p[0], p[1], 70 + q), 600.0, 18, 2.0))
    for sx in (-1, 1):
        LIGHTS.append((fire_bowl(sx * 4.6, -12.45, 2.0), 380.0, 14, 1.6))
    for p in FIRES:        # V5: the plinth's corner bowls
        LIGHTS.append((p, 900.0, 24, 2.2))
    sec('lights')
    ARRIVE = (0.0, -24.0, 0.0)
    CAMS = {
        1: ((-15.0, -37.0, 5.6), (0.0, 0.0, 11.0), 26),
        2: ((-30.0, -46.0, 40.0), (0.0, 0.0, 4.0), 30),
        3: ((12.0, -27.0, 15.0), (-0.5, 0.0, 11.5), 28),
    }
    if V5:
        CAMS = {
            1: ((-22.0, -60.0, 6.0), (0.0, 0.0, 20.5), 25),
            2: ((40.0, -62.0, 50.0), (0.0, 0.0, 19.5), 29),
            3: ((-17.0, -44.0, 20.0), (-0.5, 0.0, 28.6), 31),
        }
    if V6:                   # shot 3 with the whole sword; shot 4 = niche and class figures from ~35 studs
        CAMS[3] = (CAMS[3][0], (-1.0, 0.0, 29.6), 26.5)
        CAMS[4] = ((-11.0, -34.0, 6.0), (0.0, 0.0, 9.5), 36)


# ================================================================ VERSION B
def build_B():
    global LIGHTS, CAMS, ARRIVE
    rr = random.Random(23)
    lathe([(0, -0.1), (23.6, -0.1), (23.6, 0.05), (0, 0.05)], 'Pave', segs=40)
    ring(22.8, 23.65, 0.05, 0.1, 'StoneDD', segs=40)
    ring(11.4, 11.9, 0.05, 0.1, 'StoneL', segs=32)
    rose(11.3, 26.0, 17.5, 2.6, 1.4)
    sec('paving')
    # wide low basin, the coping is a seat
    lathe([(0, 0), (10.0, 0), (10.0, 0.35), (0, 0.35)], 'StoneDD', segs=40)
    ring(10.7, 11.2, 0.0, 0.4, 'StoneD', segs=40)
    ring(9.9, 10.85, 0.0, 1.25, 'StoneM', segs=40)
    lathe([(9.45, 1.25), (11.1, 1.25), (11.25, 1.45), (11.1, 1.65), (9.55, 1.65), (9.35, 1.45)], 'StoneL', segs=40)
    lathe([(0, 0.88), (9.92, 0.88), (9.92, 0.96), (0, 0.96)], 'Water', segs=40)
    for k in range(8):
        a = PI / 8 + k * PI / 4
        box((0.45, 1.0, 1.15), polar(10.85, a, 0.6), 'StoneD', rot=(0, 0, a))
    for k in range(6):
        a = rr.uniform(0, 2 * PI)
        p = polar(10.95, a)
        moss(p[0], p[1], 0.3, rr.uniform(0.4, 0.6), 140 + k)
    for k in range(4):
        a = -PI / 2 + k * PI / 2
        with xf((0, 0, 0), a + PI / 2):
            bb(-3.0, 3.0, -12.9, -11.0, 0.0, 0.55, 'StoneL', bevel=0.06)
            bb(-3.0, 3.0, -12.05, -10.9, 0.0, 1.1, 'StoneL', bevel=0.06)
    sec('basin')
    # small bowl, four beasts on its rim, four fish-like spouts on the coping (diagonals)
    lathe([(0, 0.35), (2.4, 0.35), (2.4, 0.7), (2.0, 0.9), (2.0, 2.2), (0, 2.2)], 'StoneD', segs=8, phase=PI / 8)
    lathe([(0, 2.1), (1.9, 2.1), (3.4, 2.75), (4.2, 3.05), (4.28, 3.35), (3.9, 3.45), (3.7, 3.2), (0, 3.05)],
          'StoneL', segs=28)
    lathe([(0, 3.18), (3.75, 3.18), (3.75, 3.26), (0, 3.26)], 'Water', segs=28)
    for k in range(4):
        a = -PI / 2 + k * PI / 2
        p, d = beast(polar(4.35, a, 3.15), a + PI / 2, 0.8)
        stream(p, d, Vector(polar(7.6, a, 0.92)), arc=0.6, r0=0.14, r1=0.2)
    for k in range(4):
        a = PI / 4 + k * PI / 2
        p, d = beast(polar(9.65, a, 1.75), a - PI / 2, 0.6, 'StoneL', lo=True)
        stream(p, d, Vector(polar(6.6, a, 0.92)), arc=0.5, r0=0.1, r1=0.15, n=6)
    sec('bowl')
    # lower plinth and founder (height 6.4) presenting his sword level
    bb(-1.8, 1.8, -1.8, 1.8, 3.05, 3.65, 'StoneD', bevel=0.1)
    bb(-1.4, 1.4, -1.4, 1.4, 3.65, 7.1, 'StoneM', bevel=0.14)
    bb(-1.75, 1.75, -1.75, 1.75, 7.1, 7.65, 'StoneL', bevel=0.1)
    plaque(0, -1.43, 5.4, 1.7, 1.2)
    with xf((0, 0, 7.65), 0.0, 6.4 / 6.0):
        lathe([(0, 0), (1.5, 0), (1.5, 0.18), (0, 0.18)], 'StoneD', segs=10)
        figure_founder('level')
    sec('founder')
    # semicircular colonnade at the back (+Y)
    a0, a1 = math.radians(14), math.radians(166)
    ring(18.5, 21.5, 0.0, 0.7, 'StoneM', segs=24, a0=a0 - 0.04, a1=a1 + 0.04)
    ring(21.5, 22.2, 0.0, 0.35, 'StoneD', segs=24, a0=a0 - 0.04, a1=a1 + 0.04)
    cols = [a0 + (a1 - a0) * i / 8 for i in range(9)]
    for i, a in enumerate(cols):
        with xf(polar(20.0, a, 0.7)):
            bb(-0.8, 0.8, -0.8, 0.8, 0.0, 0.35, 'StoneD')
            lathe([(0, 0.35), (0.7, 0.35), (0.62, 0.6), (0.52, 0.75), (0.46, 6.7), (0.62, 6.95), (0.78, 7.2),
                   (0, 7.2)], 'StoneL', segs=8, phase=PI / 8)
            bb(-0.9, 0.9, -0.9, 0.9, 7.2, 7.5, 'StoneM')
    ring(19.05, 20.95, 8.2, 9.2, 'StoneL', segs=24, a0=a0 - 0.05, a1=a1 + 0.05)
    ring(18.8, 21.2, 9.2, 9.6, 'StoneD', segs=24, a0=a0 - 0.06, a1=a1 + 0.06)
    ring(19.3, 20.7, 7.5, 8.2, 'StoneM', segs=24, a0=a0 - 0.04, a1=a1 + 0.04)
    for i in range(12):    # dentils under the cornice
        a = a0 + (a1 - a0) * (i + 0.5) / 12
        box((0.35, 0.5, 0.3), polar(18.95, a, 9.0), 'StoneD', rot=(0, 0, a))
    # pediment-like crest over the axis with a gilded rhomb
    with xf(polar(20.0, PI / 2, 9.6), 0.0):
        prism([(-3.2, 0), (3.2, 0), (0, 1.9)], 1.4, (0, 0, 0), 'StoneL')
        prism([(0, 1.25), (0.45, 0.65), (0, 0.15), (-0.45, 0.65)], 0.1, (0, -0.73, 0), 'Gold')
    sec('colonnade')
    bays = [(cols[i] + cols[i + 1]) / 2 for i in range(8)]
    names = {0: ('priest', 0), 2: ('mage', 0), 5: ('hunter', 0), 7: ('warrior', 0)}
    for i, a in enumerate(bays):
        if i in names:
            c = polar(20.0, a, 0.7)
            with xf(c, a + PI / 2):
                bb(-1.05, 1.05, -1.05, 1.05, 0.0, 0.35, 'StoneD', bevel=0.06)
                bb(-0.85, 0.85, -0.85, 0.85, 0.35, 1.55, 'StoneM', bevel=0.08)
                bb(-1.05, 1.05, -1.05, 1.05, 1.55, 1.8, 'StoneL', bevel=0.05)
                bb(-0.5, 0.5, -0.88, -0.84, 0.7, 1.2, 'Gold')
                with xf((0, 0, 1.8), PI, 4.6 / 6.0):
                    FIGS[names[i][0]]()
        else:
            da = 0.055
            bench_arc(18.75, 19.85, a - (cols[1] - cols[0]) / 2 + da, a + (cols[1] - cols[0]) / 2 - da, 210 + i,
                      z_seat=2.2, back=False)
        sec('bay%d' % i)
    # front benches with backs, lanterns
    for (u0, u1) in ((192, 218), (232, 258), (282, 308), (322, 348)):
        bench_arc(14.4, 15.7, math.radians(u0), math.radians(u1), 300 + u0, back=True, moss_on=False)
    sec('benches')
    LIGHTS = []
    for deg in (225, 315):
        p = polar(15.05, math.radians(deg))
        LIGHTS.append((lantern_post(p[0], p[1], deg), 600.0, 18, 2.0))
    for deg in (4, 176):
        p = polar(20.0, math.radians(deg))
        LIGHTS.append((lantern_post(p[0], p[1], deg), 600.0, 18, 2.0))
    for i in (3, 4):       # lanterns hung from the entablature over the middle bays
        a = bays[i]
        p = polar(19.3, a)
        tube([polar(19.3, a, 7.5), polar(19.3, a, 6.4)], [0.04, 0.04], 'Metal', segs=4)
        with xf((p[0], p[1], 5.2), a):
            box((0.7, 0.7, 0.1), (0, 0, 0.0), 'Metal')
            box((0.5, 0.5, 0.85), (0, 0, 0.5), 'Glow')
            cyl(0.6, 0.45, (0, 0, 0.95), 'Metal', segs=4, r2=0.1, rot=(0, 0, PI / 4))
        LIGHTS.append(((p[0], p[1], 5.7), 380.0, 14, 1.6))
    sec('lights')
    ARRIVE = (0.0, -27.0, 0.0)
    CAMS = {
        1: ((-15.0, -40.0, 5.6), (0.0, 2.0, 7.5), 26),
        2: ((-32.0, -50.0, 40.0), (0.0, 2.0, 3.0), 30),
        3: ((-6.5, -13.5, 9.5), (0.0, 0.0, 10.0), 36),
    }


# ================================================================ build, join, export
LIGHTS, CAMS, ARRIVE = [], {}, (0, 0, 0)
(build_A if IS_A else build_B)()
sec('end')

bpy.context.view_layer.update()
finals = []
groups = {}
for m, objs in parts.items():
    if objs:
        groups.setdefault(MESH[m], []).extend(objs)
for name, objs in groups.items():
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    keep = o.data.materials[0]
    o.data.materials.clear()
    o.data.materials.append(keep)
    for p in o.data.polygons:
        p.use_smooth = False
        p.material_index = 0
    finals.append(o)

if V5:       # every loose shell must be closed and face outwards (Roblox culls back faces)
    for o in finals:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        seen, bad_vol, open_e = set(), 0, sum(1 for e in bm.edges if len(e.link_faces) != 2)
        for f0 in bm.faces:
            if f0 in seen:
                continue
            stack, isl = [f0], []
            seen.add(f0)
            while stack:
                f = stack.pop()
                isl.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g not in seen:
                            seen.add(g)
                            stack.append(g)
            c = isl[0].verts[0].co
            vol = sum((f.verts[0].co - c).dot((f.verts[i].co - c).cross(f.verts[i + 1].co - c))
                      for f in isl for i in range(1, len(f.verts) - 1)) / 6
            bad_vol += vol <= 0
        bm.free()
        if bad_vol or open_e:
            print('CHECK %s inverted shells %d, open edges %d' % (o.name, bad_vol, open_e))
tris = 0
for o in sorted(finals, key=lambda o: o.name):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    tris += n
    print('%-30s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
for (a, ta), (b, tb) in zip(_SEC, _SEC[1:]):
    print('SECTION %-24s %6d' % (b, tb - ta))
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 2) for x in lo], [round(x, 2) for x in hi])
empties = []
for i, (loc, w, rng, br) in enumerate(LIGHTS):
    e = bpy.data.objects.new('light_%d' % (i + 1), None)
    e.location = loc
    e['range'] = rng
    e['brightness'] = br
    bpy.context.scene.collection.objects.link(e)
    empties.append(e)
    print('LIGHT light_%d (%.2f, %.2f, %.2f) range %d brightness %.1f' % (i + 1, *loc, rng, br))
print('ARRIVE', ARRIVE)

for o in bpy.data.objects:
    o.select_set(o in finals or o in empties)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True, export_extras=True)


# ---------------------------------------------------------------- render (direction C: cool dusk), render-only extras
def world_gradient(world, zenith, horizon, strength):
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = 0.48
    ramp.color_ramp.elements[0].color = hexcol(horizon)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = hexcol(zenith)
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength


def render_extras():
    rr = random.Random(5)
    mat('RHouse', '#CFC7B6', 'x', 0.95)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    mat('RRoof', '#343B47', 'x', 0.9)
    mat('RCob', '#6E6B66', 'x', 0.95)
    bb(-260, 260, -260, 260, -0.4, -0.1, 'RCob')
    # houses around the square (~80 studs out), town hall with a clock tower to the north (+Y)
    for k in range(26):
        a = 2 * PI * k / 26 + rr.uniform(-0.05, 0.05)
        R = rr.uniform(78, 92)
        x, y = R * math.cos(a), R * math.sin(a)
        w, d, hh = rr.uniform(12, 18), rr.uniform(10, 14), rr.uniform(14, 22)
        with xf((x, y, -0.2), a + PI / 2):
            bb(-w / 2, w / 2, -d / 2, d / 2, 0, hh, 'RHouse')
            for k2 in range(int(w // 4) + 1):
                xx = -w / 2 + k2 * w / (w // 4)
                bb(xx - 0.3, xx + 0.3, -d / 2 - 0.15, d / 2 + 0.15, 0, hh, 'Wood')
            bb(-w / 2 - 0.1, w / 2 + 0.1, -d / 2 - 0.15, d / 2 + 0.15, hh * 0.45, hh * 0.45 + 0.6, 'Wood')
            prism([(-d / 2 - 1.6, 0.0), (d / 2 + 1.6, 0.0), (0.0, d * 0.8)], w + 2.0, (0, 0, hh - 0.2), 'RRoof',
                  rot=(0, 0, PI / 2))
            for xx in (-w / 4, w / 4):
                for zz in (3.0, hh * 0.6):
                    if rr.random() < 0.6:
                        bb(xx - 1.0, xx + 1.0, d / 2 + 0.05, d / 2 + 0.3, zz, zz + 2.4, 'Glow')
    with xf((0, 95, -0.2)):
        th = 59 if V5 else 52      # the town hall tower is 75 high in the game
        bb(-8, 8, -8, 8, 0, th, 'StoneM')
        prism([(-9.5, 0), (9.5, 0), (0, 16)], 18.5, (0, 0, th), 'RRoof')
        cyl(3.2, 0.5, (0, -8.1, 40), 'Gold', segs=16, rot=(PI / 2, 0, 0))
    for i in range(40):
        a = rr.uniform(0, 2 * PI)
        R = rr.uniform(120, 220)
        x, y = R * math.cos(a), R * math.sin(a)
        hh = rr.uniform(16, 26)
        for k in range(3):
            cyl(hh * (0.22 - k * 0.05), hh * 0.38, (x, y, hh * (0.18 + k * 0.24)), 'RPine', segs=7, r2=0.0)

    def peak(x, y, r_, h, seed):
        for m_, f, zf in (('RMount', 1.0, 0.0), ('RSnow', 0.36, 0.64)):
            bm = bmesh.new()
            n_ = 11
            rg = [bm.verts.new((math.cos(2 * PI * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                math.sin(2 * PI * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2), 0.0))
                  for i in range(n_)]
            tip = bm.verts.new((0, 0, h * (1 - zf) + 1.0))
            for i in range(n_):
                bm.faces.new((rg[i], rg[(i + 1) % n_], tip))
            xform(bm, (x, y, h * zf - 10 + (1.5 if zf else 0.0)), (0, 0, 0))
            link(bm, m_)
    for k, (x, y, r_, h) in enumerate(((-420, 700, 260, 430), (-120, 820, 300, 560), (240, 760, 260, 480),
                                       (560, 640, 240, 380), (-720, 560, 230, 340), (820, 480, 220, 320),
                                       (-900, -100, 260, 380), (900, -200, 260, 400), (-600, -700, 260, 420),
                                       (300, -800, 300, 520))):
        if V5:             # the game's skyline round the Rynek is open sky
            h *= 0.3
        peak(x, y, r_, h, 500 + k * 17)


def add_light(loc, e, color=(1.0, 186 / 255, 110 / 255), size=0.6):
    ld = bpy.data.lights.new('pl', 'POINT')
    ld.energy = e
    ld.color = color
    ld.shadow_soft_size = size
    lo_ = bpy.data.objects.new('pl', ld)
    lo_.location = loc
    bpy.context.scene.collection.objects.link(lo_)


def render(shot):
    sc = bpy.context.scene
    if V5:       # keep the orange of the flames instead of burning it out to yellow
        MATS['Flame'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.3
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '24'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720 if V5 else 800
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(os.environ.get('THREADS', '3'))
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    world = bpy.data.worlds.new('w')
    sc.world = world
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_end = 3000
    world_gradient(world, '#1A2236', '#3A4A6A', 1.0)
    render_extras()
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.3
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(72), 0, math.radians(float(os.environ.get('SUNZ', '-40'))))
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.4
    fill_d.color = (0.55, 0.62, 0.85)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(30), 0, math.radians(150))
    vol = bpy.data.materials.new('mist')
    vol.use_nodes = True
    nt = vol.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    vs = nt.nodes.new('ShaderNodeVolumeScatter')
    vs.inputs['Density'].default_value = float(os.environ.get('MIST', '0.0011'))
    vs.inputs['Color'].default_value = hexcol('#8294B9')
    nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    MATS['mist'] = vol
    parts['mist'] = []
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(2200, 2200, 1200), verts=bm.verts)
    if V5:       # no volume: it only slowed the shots down
        bm.free()
    else:
        link(bm, 'mist')
    for loc, w, _, _ in LIGHTS:
        add_light(loc, w * float(os.environ.get('IN', '1.0')), size=0.8)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.5'))
    loc, target, lens = CAMS[shot]
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        loc, target, lens = tuple(v[:3]), tuple(v[3:6]), v[6]
    cam.location = loc
    cam_d.lens = lens
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (VERSION, shot)))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if len(sys.argv) >= 4 and sys.argv[2] == 'render':
    render(int(sys.argv[3]))
