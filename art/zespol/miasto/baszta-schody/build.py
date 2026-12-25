"""Baszta-schody (miasto.baszta-schody, R11): stone stairs up onto the town wall's walkway, from the city side.

The town wall itself is NOT part of any model (TownGen + kit `wall:segment`); the renders show it as a grey block.
Game wall (Logic/TownGen/Structures): WALL_HEIGHT 16 + coping 0.6, thickness 6; the kit wall's walkway meets the
generator's at 16.5 over the foot (Data/Kit `wall:segment`). So every stair here climbs RISE = 16.5 (`--rise` to
change: steps stay <= 1 high and 1.6 deep).

v1 (two models):
  v1_schody     straight flight along the wall: 18 risers of 0.917 x 1.6, width 5, a 5 x 5 top landing level with
                the walkway (open towards the wall, +Y). City side: one stone cheek wall rising with the flight
                (railing 2.8 over the nosings) in coursed ashlar, an arched niche with barrels under the high end,
                a newel with a lantern at the foot, a wall lantern by the niche.
  v1_wartownia  timber lean-to guard porch against the wall: plank deck, 3 posts with knee braces, a shingled
                lean-to roof on a ledger resting on stone corbels, spears leaning in a trough against the wall,
                round shields, a bench with a helmet, barrels, crates, a hanging lantern and a fire basket (Neon).
v2 (one model):
  v2_schody     switchback: flight 1 (outer lane) climbs +X to a wide mid landing (8.25), flight 2 (lane by the
                wall) climbs back -X to the top landing (16.5) with a beacon fire basket. On the landing's outer
                corner a round stone watch turret with a timber watch room (lit windows) under a tall slate cone;
                a store door under the top landing, spears against the wall on the landing.
v3 (two models, R11 critic notes):
  v3_schody     the v2 switchback: turret blocks with an even face (+-0.05), one ring of 8 equal corbels under the
                watch room, the lower drum's cladding merged (2-segment blocks, front faces only); flight 2 and the
                top landing get the same post-and-coping railing as flight 1; a Neon lantern by the turret door on
                the mid landing; stone contrast -30 %, 3 dark rain streaks, moss along the whole plinth, risers and
                nosings one tone lighter than the treads; leaf-only spear heads, plain shields with one boss.
  v3_wartownia  the v1 porch: a low fire (4 short tongues over darker embers), a free-standing rack of 5 upright
                spears in front (tips at ~6), the wall behind boarded with dark planks, an old uneven plank roof.
v4 (two models, R11 critic notes on v3):
  v4_schody     v3 with one straight handrail per flight parallel to the nosing line, plumb posts every 3.2
                (2 treads), a capped corner post where it turns level on the landing (8.25 / 16.5), stopped 0.2
                clear of the turret's string course; stone ~15 % darker and warmer than the grey wall, a 25 %
                darker plinth (two lowest courses), ~20 % of blocks in two darker shades, rain streaks on the drum
                under the watch room's overhang.
  v4_wartownia  back boards out to the right-hand post and up under the ledger, deck planks trimmed to the stone
                footing, a second Neon lantern on the back boards behind the spear rack, brighter embers.

Axes: 1 unit = 1 stud, Z up, front (city side) = Blender -Y, the wall's inner face is the plane y = WALL_Y of each
model (printed, WPISY.md). Pivot: middle of the model's footprint at ground level (z = 0 = threshold of the first
step). GLB exported Y up (Blender (x, y, z) -> GLB (x, z, -y)). Meshes `basz_<material>__<RobloxMaterial>`.

    python3 art/zespol/miasto/baszta-schody/build.py --version 1|2 [--render 1,2,3] [--samples 24] [--no-glb]
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler, noise

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


VER = int(arg('--version', '1'))
RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '24'))
EXPORT = '--no-glb' not in argv
RISE = float(arg('--rise', '16.5'))
NR = int(math.ceil(RISE / 0.95))          # risers
if NR % 2:
    NR += 1                               # v2 splits the climb in two equal flights
R_ = RISE / NR                            # riser height (<= 1)
G_ = 1.6                                  # tread depth (>= 1.5)
RAIL = 2.8                                # railing height over the nosing line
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


# STYL C palette (docs/wyglad/STYL.md); the stone tones are the town wall's (mur-brama v1)
mat('kamien', 'Slate', '#8E8C88', 0.9)
if VER >= 3:   # block contrast -30 % (R11 critic: no chequerboard)
    mat('kamien_ciemny', 'Slate', '#6C6A67', 0.92)
    mat('kamien_jasny', 'Slate', '#A09D97', 0.88)
else:
    mat('kamien_ciemny', 'Slate', '#5E5C59', 0.92)
    mat('kamien_jasny', 'Slate', '#A7A49D', 0.88)
mat('lico', 'Slate', '#A6A39D', 0.88)          # v3 riser + nosing (one tone over the treads)
mat('smuga', 'Slate', '#4F4D4A', 0.95)         # v3 rain streaks
mat('zar_ciemny', 'Neon', '#C8501C', 0.6, 0, '#B84616', 2.2)   # v3 embers
if VER >= 4:   # R11 critic v3: the stair stone ~15 % darker and warmer than the grey wall (#86847F)
    mat('kamien', 'Slate', '#7A7266', 0.9)
    mat('kamien_ciemny', 'Slate', '#6A6359', 0.92)       # darker shade 1 (~10 % of blocks)
    mat('kamien_ciemny2', 'Slate', '#5F584F', 0.93)      # darker shade 2 (~10 % of blocks)
    mat('kamien_jasny', 'Slate', '#857D71', 0.9)         # quoins, handrail, a few blocks
    mat('kamien_cokol', 'Slate', '#5C564D', 0.94)        # plinth: the two lowest courses, 25 % darker
    mat('lico', 'Slate', '#8C8478', 0.9)
    mat('smuga', 'Slate', '#4C463F', 0.96)
    mat('zar_ciemny', 'Neon', '#E0662A', 0.6, 0, '#D85A20', 3.4)  # brighter embers (the porch read as a dark blot)
mat('deski_stare', 'WoodPlanks', '#4D4136', 0.92)
mat('deski_szare', 'WoodPlanks', '#5B5045', 0.94)
mat('tlo_deski', 'WoodPlanks', '#2C221B', 0.92)
mat('fuga', 'Slate', '#45433F', 0.97)
mat('sadza', 'Slate', '#2E2D2B', 1.0)
mat('plyty', 'Cobblestone', '#7E7B76', 0.9)
mat('dach', 'Slate', '#343B47', 0.85)
mat('dach_drugi', 'Slate', '#4B3A35', 0.88)
mat('dach_listwy', 'Slate', '#252A33', 0.88)
mat('belki', 'Wood', '#3B2A1F', 0.85)
mat('drewno', 'Wood', '#5C4433', 0.85)
mat('deski', 'WoodPlanks', '#5C4433', 0.88)
mat('deski_ciemne', 'WoodPlanks', '#46352A', 0.9)
mat('drzwi', 'WoodPlanks', '#2E2017', 0.88)
mat('okiennice', 'WoodPlanks', '#2F4652', 0.85)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zelazo', 'Metal', '#3A3B40', 0.45, 0.85)
mat('tarcza_nieb', 'WoodPlanks', '#2F4652', 0.85)
mat('tarcza_cz', 'WoodPlanks', '#55282A', 0.85)
mat('sztandar', 'Fabric', '#1E2A44', 0.95)
mat('plotno', 'Fabric', '#8F8672', 0.98)
mat('mech', 'Grass', '#3F5B33', 1.0)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 4.0)
mat('zar', 'Neon', '#FF7A30', 0.6, 0, '#FF6A20', 3.0)
mat('ogien', 'Neon', '#FF9A45', 0.6, 0, '#FFA040', 5.0)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}                  # (model, material) -> [verts, faces]
MODEL = ['schody']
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
           dark=0.22, light=0.22, depth=0.2, low_z=2.4):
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
                if VER >= 4:   # plinth = two lowest courses; ~20 % of the rest in two darker shades
                    m = 'kamien_cokol' if course <= 2 else ('kamien_jasny' if corner and course % 2 == 0 else (
                        'kamien_ciemny' if q < 0.1 else ('kamien_ciemny2' if q < 0.2 else (
                            'kamien_jasny' if q < 0.27 else 'kamien'))))
                d = depth * rng.uniform(0.6, 1.3) + (0.1 if corner else 0.0)
                F.blk(m, u + GAP / 2, e1 - GAP / 2, za + GAP / 2, zb - GAP / 2, 0.0, d, sides=corner)
                if low and course == 1 and rng.random() < moss:
                    F.blk('mech', u + 0.3, e1 - rng.uniform(0.3, 1.0), za + GAP / 2, za + 0.5, d, d + 0.09)
                u = e1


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
    if VER >= 3:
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
    if VER >= 3:  # one plain boss, no rim ring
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
    if VER >= 3:  # low fire: dark embers and 4 short tongues (about half the v1/v2 flame)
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


# ================================================================================================ v1: stairs
def stair_treads(x_of, y0, y1, k0, k1, rng, direction=1):
    """Tread slabs + risers for steps k0..k1 (top z = k*R_). x_of(k) -> (x_lo, x_hi) of step k's tread;
    direction +1 climbs towards +X (riser on x_lo), -1 towards -X (riser on x_hi)."""
    for k in range(k0, k1 + 1):
        xa, xb = x_of(k)
        zt = k * R_
        th = 0.24
        ys = sorted([y0, y0 + (y1 - y0) * rng.uniform(0.35, 0.65), y1])
        for i in range(2):
            m = rng.choice(('kamien_jasny', 'kamien', 'kamien_jasny', 'kamien_ciemny'))
            if VER >= 3:
                m = rng.choice(('kamien', 'kamien', 'kamien_ciemny'))
            if VER >= 4:
                q = rng.random()
                m = 'kamien_ciemny' if q < 0.12 else ('kamien_ciemny2' if q < 0.22 else 'kamien')
            if direction > 0:
                xa2, xb2 = xa - 0.12, xb
                skip = ('-z', '+x', '-y', '+y')
            else:
                xa2, xb2 = xa, xb + 0.12
                skip = ('-z', '-x', '-y', '+y')
            if VER >= 3:   # the nosing face in the lighter riser stone (steps read from the town)
                skip = ('-z', '+x', '-x', '-y', '+y')
                xn = xa2 + 0.03 if direction > 0 else xb2 - 0.03
                poly('lico', [(xn, ys[i] + 0.05, zt - th), (xn, ys[i + 1] - 0.05, zt - th), (xn, ys[i + 1] - 0.05, zt),
                              (xn, ys[i] + 0.05, zt)], (-direction, 0, 0))
            bx(m, xa2 + 0.03, xb2 - 0.03, ys[i] + 0.05, ys[i + 1] - 0.05, zt - th, zt, skip=skip)
        # riser under the slab (the joint line between the two stones shows the mortar)
        xr = xa if direction > 0 else xb
        poly('lico' if VER >= 3 else 'fuga',
             [(xr, y0, (k - 1) * R_), (xr, y1, (k - 1) * R_), (xr, y1, zt - th), (xr, y0, zt - th)],
             (-direction, 0, 0))
        tread_gap = [(xa, y0, zt - th), (xb, y0, zt - th), (xb, y1, zt - th), (xa, y1, zt - th)]
        poly('fuga', tread_gap, (0, 0, 1))


def paving(x0, x1, y0, y1, z, rng, n=(3, 2)):
    """Landing paving: slabs (top faces + slight lift) over a mortar base."""
    poly('fuga', [(x0, y0, z - 0.02), (x1, y0, z - 0.02), (x1, y1, z - 0.02), (x0, y1, z - 0.02)], (0, 0, 1))
    nx, ny = n
    for i in range(nx):
        for j in range(ny):
            a0 = x0 + (x1 - x0) * i / nx + 0.06
            a1 = x0 + (x1 - x0) * (i + 1) / nx - 0.06
            b0 = y0 + (y1 - y0) * j / ny + 0.06
            b1 = y0 + (y1 - y0) * (j + 1) / ny - 0.06
            m = rng.choice(('kamien_jasny', 'kamien', 'kamien_ciemny', 'kamien'))
            bx(m, a0, a1, b0, b1, z - 0.02, z + 0.0, skip=('-z', '-x', '+x', '-y', '+y'))


def balusters(x0, x1, string, rail, y0, y1, rng, step=2.1):
    """Stone posts between the cheek's string course and the railing's coping (gaps show the steps)."""
    n = max(1, int(round(abs(x1 - x0) / step)))  # abs: v2's flight-2 runs -X (it got 2 posts only)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        w = 0.75 if i in (0, n) else 0.55
        za, zb = string(x) + 0.1, rail(x) - 0.02
        bx('kamien' if i % 2 else 'kamien_jasny', x - w / 2, x + w / 2, y0 + 0.08, y1 - 0.08, za, zb,
           skip=('-z', '+z'))


def straight_piece(m, p0, p1, y0, y1, th):
    """v4: one straight stone piece (no joints, no jitter) whose top surface runs on p0 -> p1 (x, z)."""
    a, b = Vector((p0[0], 0, p0[1])), Vector((p1[0], 0, p1[1]))
    t = (b - a).normalized()
    up = Vector((-t.z, 0, t.x))
    if up.z < 0:
        up = -up
    yc = (y0 + y1) / 2
    beam(m, a - up * (th / 2) + Vector((0, yc, 0)), b - up * (th / 2) + Vector((0, yc, 0)), y1 - y0, th, up=(0, 0, 1))


def rail_run(xs, string, rail, y0, y1, x_knee, x_end, z_flat, posts, rng, end_post=True):
    """v4 balustrade: a straight string over the nosings and one straight handrail parallel to the nosing line
    (top at rail(x) + 0.35), plumb posts at `posts` (every 2 treads), a corner post at the knee x_knee where both
    turn level (handrail top z_flat + 0.35) and run on to x_end."""
    x0 = xs
    yr0, yr1 = y0 - 0.35, y1 + 0.15
    z0 = rail(x_knee) - abs(x_knee - x0) * R_ / G_      # on the nosing line's slope (rail() clamps at the ends)
    straight_piece('kamien_jasny', (x0, z0 + 0.35), (x_knee, rail(x_knee) + 0.35), yr0, yr1, 0.4)
    straight_piece('kamien_jasny', (x_knee, z_flat + 0.35), (x_end, z_flat + 0.35), yr0, yr1, 0.4)
    ys0, ys1 = y0 + 0.08, y1 - 0.08
    for x in posts:
        w = 0.55
        lo, hi = sorted((x - w / 2, x + w / 2))
        za = min(string(lo), string(hi)) + 0.05
        zb = max(rail(lo), rail(hi)) - 0.05
        bx('kamien', lo, hi, ys0, ys1, za, zb, skip=('-z', '+z'))
    # corner post at the knee: square, stands proud of the handrail with a cap
    w = 0.9
    zc = z_flat + 0.35 + 0.45
    bx('kamien', x_knee - w / 2, x_knee + w / 2, y0 - 0.05, y1 + 0.05, string(x_knee) - 0.2, zc, skip=('-z',))
    bx('kamien_jasny', x_knee - w / 2 - 0.12, x_knee + w / 2 + 0.12, y0 - 0.17, y1 + 0.17, zc, zc + 0.22)
    if end_post:   # where the level rail stops
        xe = x_end - 0.35 if x_end > x_knee else x_end + 0.35
        bx('kamien', xe - 0.32, xe + 0.32, ys0, ys1, z_flat - (rail(x_knee) - string(x_knee)) - 0.05, z_flat - 0.05,
           skip=('-z', '+z'))


def newel(x, y, rng, h=4.6):
    """Square stone newel with a chamfered cap and an iron lantern on top."""
    bx('kamien_ciemny', x - 0.95, x + 0.95, y - 0.95, y + 0.95, -0.4, 0.7, skip=('-z',))
    bx('kamien', x - 0.75, x + 0.75, y - 0.75, y + 0.75, 0.7, h - 0.5, skip=('-z',))
    for k, zz in enumerate((1.8, 3.0)):
        bx('fuga', x - 0.78, x + 0.78, y - 0.78, y + 0.78, zz - 0.06, zz + 0.06, skip=('-z', '+z'))
    lathe('kamien_jasny', (x, y, h - 0.5), [(0.95 * 1.414, 0), (0.95 * 1.414, 0.3), (0.55 * 1.414, 0.55), (0.0, 0.62)], 4,
          cap0=True, cap1=False, a0=math.pi / 4)
    tube('metal', (x, y, h), (x, y, h + 1.1), 0.08, 4)
    lantern_box((x, y, h + 1.55), 1.1)


def build_v1_stairs(rng):
    MODEL[0] = 'schody'
    W = 5.0                      # walking width
    Y0, Y1 = -W, 0.0             # lane (wall face at y = 0)
    CH0, CH1 = -W - 0.8, -W      # cheek wall (railing) on the city side
    Lf = (NR - 1) * G_           # landing starts
    LL = 5.0
    Le = Lf + LL                 # landing ends
    E1 = Le + 0.8                # end parapet's outer face
    top_rail = lambda x: R_ + RAIL + max(0.0, min(x, Lf)) * R_ / G_
    HT = RISE + RAIL

    # treads and risers (step k top = k * R_, k = 1 .. NR-1), landing paving
    stair_treads(lambda k: ((k - 1) * G_, k * G_), Y0, Y1 - 0.02, 1, NR - 1, rng, 1)
    poly('fuga', [(Lf, Y0, RISE - R_), (Lf, Y1, RISE - R_), (Lf, Y1, RISE - 0.02), (Lf, Y0, RISE - 0.02)], (-1, 0, 0))
    paving(Lf, Le, Y0, Y1, RISE, rng, (3, 2))

    # cheek wall: a solid stone string up to just over the nosings, then posts under a sloped coping (the
    # railing); front (city) face = mortar under the ashlar, inner face = plain stone above the treads
    string = lambda x: R_ + 0.3 + max(0.0, min(x, Lf)) * R_ / G_
    SH = RISE + 0.3
    NX, NW, NS, ND = 19.0, 4.6, 3.3, 3.0
    poly('fuga', [(x, CH0, z) for x, z in [(0.0, -0.3), (NX - NW / 2, -0.3), (NX - NW / 2, string(NX - NW / 2)),
                                          (0.0, string(0.0))]], (0, -1, 0))
    arc = arch_outline(NX, NW, NS, 8)
    mid = [(NX - NW / 2, NS)] + arc[2:-1] + [(NX + NW / 2, string(NX + NW / 2)), (NX - NW / 2, string(NX - NW / 2))]
    poly('fuga', [(x, CH0, z) for x, z in mid], (0, -1, 0))
    poly('fuga', [(x, CH0, z) for x, z in [(NX + NW / 2, -0.3), (E1, -0.3), (E1, HT), (Le, HT), (Le, SH), (Lf, SH),
                                          (NX + NW / 2, string(NX + NW / 2))]], (0, -1, 0))
    poly('kamien', [(0.0, CH1, 0.0), (Lf, CH1, RISE), (Le, CH1, RISE), (Le, CH1, SH), (Lf, CH1, SH),
                    (0.0, CH1, string(0.0))], (0, 1, 0))
    poly('kamien', [(0.0, CH0, -0.3), (0.0, CH1, -0.3), (0.0, CH1, string(0)), (0.0, CH0, string(0))], (-1, 0, 0))
    coping((-0.1, string(0.0) + 0.12), (Lf, SH + 0.12), CH0 - 0.15, CH1 + 0.08, rng, 4.6, 0.3,
           ('kamien_ciemny', 'kamien'))
    coping((Lf, SH + 0.12), (Le, SH + 0.12), CH0 - 0.15, CH1 + 0.08, rng, 5.0, 0.3, ('kamien_ciemny',))
    balusters(0.9, Lf - 0.4, string, top_rail, CH0, CH1, rng)
    balusters(Lf + 0.9, Le - 0.4, lambda x: SH, lambda x: HT, CH0, CH1, rng)
    # end parapet across the landing's far end and down to the ground (its +X face carries ashlar)
    poly('fuga', [(E1, CH0, -0.3), (E1, Y1, -0.3), (E1, Y1, HT), (E1, CH0, HT)], (1, 0, 0))
    poly('kamien', [(Le, CH0, SH), (Le, Y1, RISE), (Le, Y1, HT), (Le, CH0, HT)], (-1, 0, 0))
    poly('kamien', [(Le, CH0, HT), (E1, CH0, HT), (E1, Y1, HT), (Le, Y1, HT)], (0, 0, 1))
    # the niche itself
    Fc = Face((0, CH0, 0), (1, 0, 0), (0, -1, 0))
    niche(Fc, NX, NW, NS, ND + 0.8)
    voussoirs(Fc, NX, NW, NS, ring=0.95, n=9, depth=0.32)
    for s in (-1, 1):  # impost stones
        Fc.blk('kamien_jasny', NX + s * NW / 2 - 0.55, NX + s * NW / 2 + 0.55, NS - 0.35, NS + 0.05, 0, 0.42, sides=True)
    barrel(NX - 1.0, CH0 + ND * 0.7 + 0.8, 0.0, 1.9, 0.8)
    barrel(NX + 1.05, CH0 + ND * 0.55 + 0.8, 0.0, 1.7, 0.72)
    crate(NX + 0.2, CH0 + ND * 0.5 + 0.6, 1.9, (1.3, 1.1, 0.9), 0.3)

    # ashlar on the city face (blocks stand 0..0.25 out), on the end face
    def ext_front(za, zb):
        zr = zb + 0.15
        if zb > SH - 0.2:
            return (Le + 0.1, E1 - 0.1) if zb <= HT - 0.4 else None
        a0 = 0.1 if zr <= string(0.0) else (zr - (R_ + 0.3)) * G_ / R_
        return (a0, E1 - 0.1)

    holes = [(NX - NW / 2 - 1.1, NX + NW / 2 + 1.1, -1.0, NS + NW / 2 + 1.3)]
    ashlar(Fc, ext_front, 0.6, HT - 0.45, rng, holes=holes, quoins=(True, True), size=(3.4, 1.8), keep=0.93)
    Fe = Face((E1, Y1, 0), (0, -1, 0), (1, 0, 0))
    ashlar(Fe, lambda za, zb: (0.1, W + 0.7), 0.6, HT - 0.45, rng, quoins=(False, True), size=(3.0, 1.8), keep=0.9)
    # plinth: a chamfered footing course along the city face and the end
    for F, L in ((Fc, E1), (Fe, W + 0.8)):
        F.blk('kamien_ciemny', -0.05 if F is Fc else 0.0, L + (0.3 if F is Fc else 0.0), -0.4, 0.6, 0.0, 0.5,
              sides=True)
    # copings: sloped along the flight, level on the landing and the end
    coping((-0.15, top_rail(0.0) + 0.35), (Lf, HT + 0.35), CH0 - 0.35, CH1 + 0.15, rng, 3.3)
    coping((Lf, HT + 0.35), (E1 + 0.3, HT + 0.35), CH0 - 0.35, CH1 + 0.15, rng, 3.3)
    box('kamien_jasny', (Le + 0.4, (CH1 + Y1) / 2, HT + 0.18), (1.4, Y1 - CH1 + 0.2, 0.36))

    # newel with the lantern at the foot; a wall lantern beside the niche; soot over it
    newel(-0.85, (CH0 + CH1) / 2 - 0.1, rng)
    wall_lantern(Fc, NX + NW / 2 + 2.6, 6.2)
    Fc.blk('sadza', NX + NW / 2 + 1.9, NX + NW / 2 + 3.3, 7.4, 9.2, 0.0, 0.33, top=False)
    # iron mooring ring for a torch on the railing's inner face near the top (no cross: a ring and a pin)
    lathe('metal', (Lf - 3.0, CH1 + 0.15, top_rail(Lf - 3.0) - 1.2), [(0.35, 0), (0.35, 0.08)], 8, False, False,
          rot=(math.pi / 2, 0, 0))
    # moss and dark weathering tongues down the face (water off the coping)
    for k in range(5):
        a = rng.uniform(3, E1 - 3)
        zt = top_rail(a) if a < Lf else HT
        Fc.blk('kamien_ciemny', a, a + rng.uniform(0.5, 0.9), zt - rng.uniform(2.5, 4.5), zt - 0.3, 0.22, 0.27,
               top=False)
    for k in range(4):
        a = rng.uniform(0.5, E1 - 1)
        Fc.blk('mech', a, a + rng.uniform(1.0, 2.4), -0.3, rng.uniform(0.7, 1.1), 0.5, 0.6, top=True)
    return dict(W=W, Lf=Lf, Le=Le, E1=E1, top_rail=top_rail)


# ================================================================================================ v1: guard porch
def build_v1_porch(rng):
    MODEL[0] = 'wartownia'
    X0, X1 = -6.5, 6.5
    YF = -7.0                    # posts' line
    ZB, ZL = 7.6, 11.6           # front beam top, ledger top at the wall
    DECK = 0.4
    # stone footing + plank deck (planks run out from the wall)
    bx('kamien_ciemny', X0 + 0.1, X1 - 0.1, YF - 0.6, -0.05, -0.4, DECK - 0.15, skip=('-z', '+y'))
    n = 15
    for i in range(n):
        x0 = X0 + 0.2 + (X1 - X0 - 0.4) * i / n + 0.04
        x1 = X0 + 0.2 + (X1 - X0 - 0.4) * (i + 1) / n - 0.04
        ya = YF - 0.5 + jit(rng, 0.12)
        if VER >= 4:   # trimmed to the stone footing (nothing hangs over its front edge)
            x0, x1 = max(x0, X0 + 0.12), min(x1, X1 - 0.12)
            ya = YF - 0.58 + rng.uniform(0.0, 0.06)
        bx(rng.choice(('deski', 'deski', 'deski_ciemne')), x0, x1, ya, -0.05, DECK - 0.15, DECK + jit(rng, 0.03),
           skip=('-z', '+y', '-x', '+x'))
    # posts on pads, front beam (two lengths, a little sag), knee braces
    posts = [X0 + 0.55, 0.0, X1 - 0.55]
    for px in posts:
        bx('kamien', px - 0.6, px + 0.6, YF - 0.6, YF + 0.6, DECK - 0.15, DECK + 0.45, skip=('-z',))
        bx('belki', px - 0.36, px + 0.36, YF - 0.36, YF + 0.36, DECK + 0.45, ZB - 0.75, skip=('-z', '+z'))
    for (a, b) in ((X0 - 0.2, 0.0), (0.0, X1 + 0.2)):
        sag = -0.12 if VER < 3 else -0.26
        beam('belki', (a, YF, ZB - 0.4 + (0 if a < 0 else sag)), (b, YF, ZB - 0.4 + (sag if a < 0 else 0)), 0.75, 0.8)
    for px, dirs in ((posts[0], (1,)), (posts[1], (-1, 1)), (posts[2], (-1,))):
        for d in dirs:
            beam('belki', (px + d * 0.3, YF, ZB - 2.6), (px + d * 1.8, YF, ZB - 0.85), 0.32, 0.32, up=(0, 1, 0))
    # ledger on three stepped stone corbels against the wall
    beam('belki', (X0 - 0.2, -0.38, ZL - 0.4), (X1 + 0.2, -0.38, ZL - 0.4), 0.75, 0.8)
    for cx in (X0 + 1.2, 0.0, X1 - 1.2):
        bx('kamien', cx - 0.55, cx + 0.55, -0.75, 0.0, ZL - 1.4, ZL - 0.8, skip=('+y',))
        bx('kamien_jasny', cx - 0.45, cx + 0.45, -0.5, 0.0, ZL - 2.1, ZL - 1.4, skip=('+y',))
    # rafters (6), from the ledger over the front beam to the eave
    YE = YF - 1.5
    slope = (ZL - ZB) / (0.0 - YF)
    zr = lambda y: ZB + (y - YF) * slope + 0.35
    for i in range(6):
        x = X0 + 0.25 + (X1 - X0 - 0.5) * i / 5
        beam('belki', (x, -0.2, zr(-0.2)), (x, YE, zr(YE)), 0.4, 0.45, up=(0, 0, 1))
    # roof: board deck + 5 overlapping shingle courses, fascia, ridge flashing at the wall
    t = Vector((0, YE - 0.0, zr(YE) - zr(0.0))).normalized()
    up = Vector((0, -t.z, t.y))
    if up.z < 0:
        up = -up
    L = (Vector((0, YE, zr(YE))) - Vector((0, 0, zr(0.0)))).length
    base = Vector((0, 0, zr(0.0))) + up * 0.28
    deck = [base + Vector((X0 - 0.6, 0, 0)), base + Vector((X1 + 0.6, 0, 0)),
            base + Vector((X1 + 0.6, 0, 0)) + t * L, base + Vector((X0 - 0.6, 0, 0)) + t * L]
    poly('deski_ciemne', deck, (0, 0, -1))
    rows = 5
    for r in range(rows if VER >= 3 else 0):  # v3: old shingle boards, uneven, weathered, a few slipped
        s0 = L * r / rows - 0.1
        s1 = L * (r + 1) / rows + 0.45
        k = 0.06 + (rows - 1 - r) * 0.13
        ang = math.atan2(-t.z, -t.y)
        xs = [X0 - 0.7]
        while xs[-1] < X1 + 0.7 - 1.2:
            xs.append(min(xs[-1] + rng.uniform(1.6, 2.6), X1 + 0.7))
        if xs[-1] < X1 + 0.7:
            xs.append(X1 + 0.7)
        for xa, xb in zip(xs, xs[1:]):
            slip = rng.uniform(-0.05, 0.35) if rng.random() < 0.25 else rng.uniform(-0.08, 0.08)
            c = base + t * ((s0 + s1) / 2 + slip) + up * (0.18 + k + jit(rng, 0.05))
            m = rng.choice(('deski_stare', 'deski_stare', 'deski_szare', 'dach_drugi'))
            box(m, ((xa + xb) / 2, c.y, c.z), (xb - xa - 0.06, s1 - s0 + jit(rng, 0.12), 0.3),
                (ang + jit(rng, 0.035), jit(rng, 0.04), jit(rng, 0.02)), bottom=False)
            if r == 0 and rng.random() < 0.5:   # moss creeping on the top course by the wall
                mc = base + t * (s0 + 0.4) + up * (0.36 + k)
                box('mech', ((xa + xb) / 2, mc.y, mc.z), ((xb - xa) * 0.45, 0.55, 0.06), (ang, 0, jit(rng, 0.0) + 0.25), bottom=False)
    for r in range(rows if VER < 3 else 0):
        s0 = L * r / rows - 0.1
        s1 = L * (r + 1) / rows + 0.45
        k = 0.06 + (rows - 1 - r) * 0.13
        for half, (xa, xb) in enumerate(((X0 - 0.7, -0.05), (0.05, X1 + 0.7))):
            c = base + t * ((s0 + s1) / 2) + up * (0.18 + k)
            ang = math.atan2(-t.z, -t.y)
            box('dach_drugi' if (r + half) % 2 == 0 else 'dach_drugi', ((xa + xb) / 2 + jit(rng, 0.05), c.y, c.z),
                (xb - xa, s1 - s0, 0.32), (ang, 0, 0), bottom=True)
            # course line (darker strip at the lower edge of each course)
            e = base + t * (s1 - 0.12) + up * (0.18 + k)
            box('dach_listwy', ((xa + xb) / 2, e.y, e.z), (xb - xa + 0.1, 0.24, 0.42), (ang, 0, 0))
    ef = base + t * L
    for xv in (X0 - 0.78, X1 + 0.78):  # verge boards hide the courses' stepped ends
        a = Vector((xv, 0.0, 0.0)) + base + up * 0.25
        beam('belki', a, a + t * (L + 0.1), 0.22, 1.0, up=tuple(up))
    beam('belki', (X0 - 0.75, ef.y - 0.05, ef.z + 0.1), (X1 + 0.75, ef.y - 0.05, ef.z + 0.1), 0.3, 0.7)
    beam('metal', (X0 - 0.7, -0.15, zr(0.0) + 0.7), (X1 + 0.7, -0.15, zr(0.0) + 0.7), 0.35, 0.25)
    # half wall of upright boards on the -X side (top rail only at its top end: no crossing)
    for i in range(7):
        y0 = YF + 0.45 + (0.0 - YF - 0.6) * i / 7 + 0.03
        y1 = YF + 0.45 + (0.0 - YF - 0.6) * (i + 1) / 7 - 0.03
        bx(rng.choice(('deski', 'deski_ciemne')), X0 + 0.2, X0 + 0.45, y0, y1, DECK, 3.6 + jit(rng, 0.12),
           skip=('-z', '-y', '+y'))
    bx('belki', X0 + 0.1, X0 + 0.55, YF + 0.4, -0.05, 3.7, 4.0, skip=('-z', '+y'))
    # bench along the half wall, a helmet on it
    bx('drewno', X0 + 0.7, X0 + 1.9, YF + 1.2, -1.4, DECK + 1.5, DECK + 1.75, skip=('-z',))
    for yy in (YF + 1.7, -1.9):
        bx('belki', X0 + 0.95, X0 + 1.65, yy - 0.3, yy + 0.3, DECK, DECK + 1.5, skip=('-z', '+z'))
    lathe('zelazo', (X0 + 1.3, YF + 2.6, DECK + 1.75), [(0.5, 0), (0.52, 0.3), (0.42, 0.6), (0.2, 0.82), (0.0, 0.88)],
          7, cap0=False, cap1=False)
    lathe('metal', (X0 + 1.3, YF + 2.6, DECK + 1.75), [(0.56, 0.0), (0.56, 0.12)], 7, False, False)
    SHY = -0.05
    if VER < 3:
        # spears leaning against the wall in a trough (shafts slanted, nothing crosses them)
        bx('deski', -4.4, 1.4, -2.0, -0.05, DECK, DECK + 0.9, skip=('-z', '+y'))
        bx('belki', -4.55, 1.55, -2.1, -0.05, DECK + 0.9, DECK + 1.05, skip=('-z', '+y'))
        for i in range(7):
            x = -3.9 + i * 0.85 + jit(rng, 0.1)
            spear((x + jit(rng, 0.15), -1.35, DECK + 0.5), (x + jit(rng, 0.35), -0.42, DECK + 7.2 + jit(rng, 0.4)),
                  rng)
    else:
        # the wall behind the porch boarded with dark upright planks (no bright 'curtain' behind the arms)
        SHY = -0.3
        nb = 16
        BX0, BX1, BZ = X0 + 0.6, X1 - 0.6, ZL - 1.0
        if VER >= 4:   # boards run out to the right-hand post and up under the ledger: no bright gap of wall
            nb, BX0, BX1, BZ = 18, X0 + 0.45, X1 + 0.4, ZL - 0.8
        for i in range(nb):
            xa = BX0 + (BX1 - BX0) * i / nb + 0.03
            xb = BX0 + (BX1 - BX0) * (i + 1) / nb - 0.03
            poly(rng.choice(('tlo_deski', 'tlo_deski', 'drzwi')),
                 [(xa, -0.25, DECK), (xb, -0.25, DECK), (xb, -0.25, BZ + jit(rng, 0.15)),
                  (xa, -0.25, BZ + jit(rng, 0.15))], (0, -1, 0))
        if VER >= 4:   # a second Neon lantern on the back boards, behind the rack: the spears read against it
            wall_lantern(Face((0, -0.25, 0), (1, 0, 0), (0, -1, 0)), -0.3, 4.2)
        # free-standing spear rack in front: a heavy slotted block, 5 upright spears, tips at ~6
        RX0, RX1, RY = -4.2, -1.0, -3.4
        bx('belki', RX0, RX1, RY - 0.45, RY + 0.45, DECK, DECK + 0.75, skip=('-z',))
        bx('drewno', RX0 + 0.1, RX1 - 0.1, RY - 0.35, RY + 0.35, DECK + 0.75, DECK + 0.95, skip=('-z',))
        for fx in (RX0 - 0.05, RX1 + 0.05):  # feet
            bx('belki', fx - 0.25, fx + 0.25, RY - 0.8, RY + 0.8, DECK, DECK + 0.35, skip=('-z',))
        for i in range(5):
            x = RX0 + 0.45 + i * (RX1 - RX0 - 0.9) / 4
            lean = (i - 2) * 0.09
            spear((x, RY + jit(rng, 0.05), DECK + 0.6), (x + lean, RY + 0.12, 6.0 - 1.35 + jit(rng, 0.12)), rng)
    # round shields hung on the wall over the barrels
    round_shield(Vector((2.9, SHY, 5.6)), (0, -1, 0), 1.05, 'tarcza_nieb')
    round_shield(Vector((5.0, SHY, 5.0)), (0, -1, 0), 0.95, 'tarcza_cz')
    for (sx, sz) in ((2.9, 6.75), (5.0, 6.05)):  # pegs
        bx('metal', sx - 0.08, sx + 0.08, SHY - 0.3, SHY + 0.05, sz - 0.08, sz + 0.08, skip=('+y',))
    # barrels and crates in the +X corner
    barrel(3.1, -1.25, DECK, 2.0, 0.85)
    barrel(5.2, -1.4, DECK, 1.8, 0.8)
    crate(4.6, -3.6, DECK, (1.9, 1.6, 1.5), 0.12)
    crate(4.7, -3.55, DECK + 1.5, (1.4, 1.2, 1.1), -0.2)
    crate(2.4, -3.3, DECK, (1.4, 1.3, 1.2), 0.35)
    # a coil of rope and a sack by the crates
    lathe('plotno', (5.6, -5.4, DECK), [(0.5, 0), (0.62, 0.5), (0.45, 1.05), (0.12, 1.3)], 6, cap0=False, cap1=True)
    # hanging lantern from the front beam; fire basket in front, a log pile beside it
    tube('metal', (-2.9, YF, ZB - 0.8), (-2.9, YF, ZB - 1.5), 0.05, 3, caps=False)
    lantern_box((-2.9, YF, ZB - 2.0), 1.0)
    fire_basket(2.6, YF - 2.7, 0.0, 3.9, rng, 0.9)
    for k in range(4):
        z = 0.35 + (k // 2) * 0.55
        yy = YF - 3.0 + (k % 2) * 0.6 + (k // 2) * 0.3
        tube('drewno', (5.0, yy, z), (6.6, yy + jit(rng, 0.2), z), 0.3, 6)
    return dict(X0=X0, X1=X1, YF=YF)


# ================================================================================================ v2: switchback + turret
def turret_v3_blocks(cx, cy, rng, z_room, r, seg):
    """v3 cladding: even courses, an even face (block faces at r + 0.18 +- 0.05). Below the string course the
    blocks are merged in pairs and drawn as front faces only (a cheaper, quieter base); above it single blocks with
    top faces; one ring of 8 equal corbels under the watch room."""
    ZS0, ZS1 = 8.45, 9.05                 # string course (landing level)

    def ring(z0, z1, n_crs, span, tops, keep, dark):
        hh = (z1 - z0) / n_crs
        for c in range(n_crs):
            za, zb = z0 + c * hh, z0 + (c + 1) * hh
            off = (c % 2) * 0.5 * span
            for k in range(0, seg, span):
                if rng.random() > keep:
                    continue
                d = r + 0.18 + rng.uniform(-0.05, 0.05)
                q = rng.random()
                m = 'kamien_ciemny' if q < dark else ('kamien_jasny' if q < dark + 0.2 else 'kamien')
                if VER >= 4:
                    m = 'kamien_cokol' if (z0 < 2 and c < 2) else (
                        'kamien_ciemny' if q < 0.1 else ('kamien_ciemny2' if q < 0.2 else (
                            'kamien_jasny' if q < 0.27 else 'kamien')))
                angs = [2 * math.pi * (k + off + i) / seg for i in range(span + 1)]
                angs[0] += 0.03
                angs[-1] -= 0.03
                for a0, a1 in zip(angs, angs[1:]):
                    P0 = (cx + d * math.cos(a0), cy + d * math.sin(a0))
                    P1 = (cx + d * math.cos(a1), cy + d * math.sin(a1))
                    nrm = Vector((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0))
                    poly(m, [(P0[0], P0[1], za + 0.09), (P1[0], P1[1], za + 0.09), (P1[0], P1[1], zb - 0.09),
                             (P0[0], P0[1], zb - 0.09)], nrm)
                    if tops:
                        poly(m, [(P0[0], P0[1], zb - 0.09), (P1[0], P1[1], zb - 0.09),
                                 (cx + r * math.cos(a1), cy + r * math.sin(a1), zb - 0.09),
                                 (cx + r * math.cos(a0), cy + r * math.sin(a0), zb - 0.09)], (0, 0, 1))

    ring(1.5, ZS0, 4, 2, False, 1.0, 0.3)
    ring(ZS1, z_room - 1.25, 4, 1, True, 0.85, 0.2)
    # one continuous band of 8 equal corbels (under the watch room's 8 faces) on a plain stone collar
    lathe('kamien', (cx, cy, z_room - 1.25), [(r + 0.2, 0), (r + 0.2, 0.35)], seg, cap0=False, cap1=False)
    for k in range(8):
        a = 2 * math.pi * k / 8
        c = Vector((cx + (r + 0.45) * math.cos(a), cy + (r + 0.45) * math.sin(a), z_room - 0.72))
        box('kamien_jasny', c, (0.95, 0.75, 0.75), (0, 0, a + math.pi / 2))
    if VER >= 4:   # dark rain streaks running down the drum from under the watch room's overhang (city side)
        for a_deg, w_, ln in ((150, 0.14, 3.8), (196, 0.18, 5.0), (232, 0.12, 3.2), (262, 0.17, 4.4), (298, 0.12, 3.6)):
            a = math.radians(a_deg)
            d = r + 0.27
            zt = z_room - 1.3
            zl = zt - ln
            pa = lambda aa: (cx + d * math.cos(aa), cy + d * math.sin(aa))
            P0, P1, Pm = pa(a - w_ / 2), pa(a + w_ / 2), pa(a + w_ * 0.1)
            poly('smuga', [(P0[0], P0[1], zt), (P0[0], P0[1], zl + 0.7), (Pm[0], Pm[1], zl), (P1[0], P1[1], zl + 1.1),
                           (P1[0], P1[1], zt)], (math.cos(a), math.sin(a), 0))


def turret(cx, cy, rng, z_room=17.2, r=3.4):
    """Round stone watch turret with a timber watch room and a tall slate cone."""
    seg = 12
    # plinth flare, body as rings of blocks over a mortar drum
    lathe('kamien_cokol' if VER >= 4 else 'kamien_ciemny', (cx, cy, -0.4),
          [(r + 0.55, 0), (r + 0.55, 0.9), (r + 0.1, 1.5)], seg, cap0=False, cap1=False)
    lathe('fuga', (cx, cy, 1.5), [(r, 0), (r, z_room - 1.5)], seg, cap0=False, cap1=False)
    z = 1.5
    course = 0
    if VER >= 3:
        turret_v3_blocks(cx, cy, rng, z_room, r, seg)
        z = z_room
    while z < z_room - 0.6:
        h = rng.uniform(1.5, 1.9)
        zb = min(z + h, z_room - 0.5)
        off = (course % 2) * 0.5
        for k in range(seg):
            if rng.random() > 0.72 and z > 3:
                continue
            a0 = 2 * math.pi * (k + off) / seg + 0.03
            a1 = 2 * math.pi * (k + 1 + off) / seg - 0.03
            q = rng.random()
            m = 'kamien_ciemny' if q < (0.45 if z < 4 else 0.22) else ('kamien_jasny' if q < 0.5 else 'kamien')
            d = r + rng.uniform(0.12, 0.24)
            P = [(cx + d * math.cos(a0), cy + d * math.sin(a0)), (cx + d * math.cos(a1), cy + d * math.sin(a1))]
            nrm = Vector((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0))
            poly(m, [(P[0][0], P[0][1], z + 0.09), (P[1][0], P[1][1], z + 0.09), (P[1][0], P[1][1], zb - 0.09),
                     (P[0][0], P[0][1], zb - 0.09)], nrm)
            ri = r
            poly(m, [(P[0][0], P[0][1], zb - 0.09), (P[1][0], P[1][1], zb - 0.09),
                     (cx + ri * math.cos(a1), cy + ri * math.sin(a1), zb - 0.09),
                     (cx + ri * math.cos(a0), cy + ri * math.sin(a0), zb - 0.09)], (0, 0, 1))
        z = zb
        course += 1
    # string course at the landing level
    lathe('kamien_jasny', (cx, cy, 8.25 + 0.2), [(r + 0.42, 0), (r + 0.42, 0.35), (r, 0.6)], seg, cap0=True, cap1=False)
    # corbels and the timber watch room
    for k in range(10 if VER < 3 else 0):
        a = 2 * math.pi * k / 10
        c = Vector((cx + (r + 0.35) * math.cos(a), cy + (r + 0.35) * math.sin(a), z_room - 0.55))
        box('kamien_jasny', c, (0.9, 0.55, 0.5), (0, 0, a + math.pi / 2))
        c2 = Vector((cx + (r + 0.15) * math.cos(a), cy + (r + 0.15) * math.sin(a), z_room - 1.1))
        box('kamien', c2, (0.55, 0.45, 0.6), (0, 0, a + math.pi / 2))
    RR = r + 0.75
    zt = z_room + 3.6
    lathe('belki', (cx, cy, z_room - 0.3), [(RR + 0.2, 0), (RR + 0.2, 0.45)], 8, cap0=True, cap1=False,
          a0=math.pi / 8)
    lathe('deski', (cx, cy, z_room + 0.15), [(RR, 0), (RR, zt - z_room - 0.15)], 8, cap0=False, cap1=False,
          a0=math.pi / 8)
    for k in range(8):  # corner posts (upright only)
        a = math.pi / 8 + 2 * math.pi * k / 8
        p = Vector((cx + (RR + 0.05) * math.cos(a), cy + (RR + 0.05) * math.sin(a), 0))
        beam('belki', (p.x, p.y, z_room + 0.1), (p.x, p.y, zt), 0.38, 0.38)
    # lit windows on three sides of the watch room, with plank shutters
    for a in (-math.pi / 2, math.pi, -math.pi * 0.05):
        cxw, cyw = cx + (RR * math.cos(math.pi / 8) + 0.06) * math.cos(a), cy + (RR * math.cos(math.pi / 8) + 0.06) * math.sin(a)
        n = Vector((math.cos(a), math.sin(a), 0))
        u = Vector((-math.sin(a), math.cos(a), 0))
        Fw = Face((cxw, cyw, 0), u, n)
        Fw.blk('belki', -0.85, 0.85, z_room + 1.0, z_room + 2.75, -0.02, 0.1, top=False)
        poly('okna', [Fw.pt(-0.65, z_room + 1.15, 0.12), Fw.pt(0.65, z_room + 1.15, 0.12),
                      Fw.pt(0.65, z_room + 2.6, 0.12), Fw.pt(-0.65, z_room + 2.6, 0.12)], n)
        Fw.blk('belki', -0.95, 0.95, z_room + 0.85, z_room + 1.05, 0.0, 0.35)
        for s in (-1, 1):
            Fw.blk('okiennice', s * 0.9 if s > 0 else -1.75, 1.75 if s > 0 else -0.9, z_room + 1.05, z_room + 2.75,
                   0.12, 0.26, top=False, sides=True)
        FIRES.append((MODEL[0], Fw.pt(0, z_room + 1.9, -1.0)))
    lathe('belki', (cx, cy, zt - 0.05), [(RR + 0.25, 0), (RR + 0.25, 0.4)], 8, cap0=False, cap1=False, a0=math.pi / 8)
    # tall cone roof: flared eave + three shingle bands + ridge cap, iron finial with a pennant
    RE = RR + 1.4
    apex = zt + 8.6
    prof = [(RE, 0.0), (RE - 0.55, 0.55)]
    bands = 4
    for b in range(1, bands + 1):
        f = b / bands
        rr = (RE - 0.55) * (1 - f) ** 1.05
        zz = 0.55 + (apex - zt - 0.55) * f ** 0.92
        prof.append((max(rr, 0.0), zz))
    lathe('dach', (cx, cy, zt + 0.35), [(RR, -0.1)] + prof, 10, cap0=True, cap1=False)
    for b in range(1, bands):
        f = b / bands
        rr = (RE - 0.55) * (1 - f) ** 1.05 + 0.12
        zz = zt + 0.35 + 0.55 + (apex - zt - 0.55) * f ** 0.92
        lathe('dach_listwy', (cx, cy, zz - 0.35), [(rr + 0.05, 0), (rr - 0.1, 0.35)], 10, cap0=False, cap1=False)
    tube('metal', (cx, cy, apex - 0.6), (cx, cy, apex + 2.8), 0.1, 5)
    lathe('zelazo', (cx, cy, apex + 0.3), [(0.0, -0.2), (0.32, 0.1), (0.0, 0.45)], 6, cap0=False, cap1=False)
    # pennant: a short swallow-tailed flag off the spike (sideways only, no crossbar)
    top = Vector((cx, cy, apex + 2.7))
    pts = [top, top + Vector((2.2, -0.35, -0.25)), top + Vector((1.6, -0.25, -0.55)), top + Vector((2.0, -0.3, -0.95)),
           top + Vector((0.0, 0.0, -1.0))]
    poly('sztandar', pts, (0, -1, 0))
    poly('sztandar', pts, (0, 1, 0))
    return RR


def build_v2(rng):
    MODEL[0] = 'schody'
    half = NR // 2
    LA0, LA1 = -10.6, -5.6       # lane A (flight 1, outer)
    SP0, SP1 = -5.6, -5.0        # separating parapet
    LB0, LB1 = -5.0, 0.0         # lane B (flight 2 and the top landing, by the wall)
    CH0, CH1 = -11.4, -10.6      # outer cheek
    X1L = (half - 1) * G_        # mid landing starts (12.8)
    XLE = X1L + 6.5              # mid landing ends
    XE = XLE + 0.8               # end wall outer face
    XT0 = -4.5                   # top landing's far end
    XT1 = XT0 - 0.8              # its end parapet's outer face
    ZM = half * R_               # mid landing level
    HT = RISE + RAIL
    rail1 = lambda x: R_ + RAIL + max(0.0, min(x, X1L)) * R_ / G_
    rail2 = lambda x: RAIL + (half + 1) * R_ + (X1L - min(max(x, 0.0), X1L)) * R_ / G_

    # flight 1 (+X) in lane A, flight 2 (-X) in lane B, landings
    stair_treads(lambda k: ((k - 1) * G_, k * G_), LA0, LA1, 1, half - 1, rng, 1)
    poly('fuga', [(X1L, LA0, ZM - R_), (X1L, LA1, ZM - R_), (X1L, LA1, ZM - 0.02), (X1L, LA0, ZM - 0.02)], (-1, 0, 0))
    paving(X1L, XLE, LA0, LB1, ZM, rng, (3, 4))
    stair_treads(lambda k: (X1L - (k - half) * G_, X1L - (k - half - 1) * G_), LB0, LB1 - 0.02, half + 1, NR - 1, rng,
                 -1)
    poly('fuga', [(0.0, LB0, RISE - R_), (0.0, LB1, RISE - R_), (0.0, LB1, RISE - 0.02), (0.0, LB0, RISE - 0.02)],
         (1, 0, 0))
    paving(XT0, 0.0, LB0, LB1, RISE, rng, (2, 2))

    # outer cheek (city face): a solid string just over the nosings, posts under the sloped coping above
    s1 = lambda x: R_ + 0.3 + max(0.0, min(x, X1L)) * R_ / G_
    s2 = lambda x: 0.3 + (half + 1) * R_ + (X1L - min(max(x, 0.0), X1L)) * R_ / G_
    SM, SH = ZM + 0.3, RISE + 0.3
    Fc = Face((0, CH0, 0), (1, 0, 0), (0, -1, 0))
    poly('fuga', [(x, CH0, z) for x, z in [(0.0, -0.3), (XLE, -0.3), (XLE, SM), (X1L, SM), (0.0, s1(0.0))]],
         (0, -1, 0))
    poly('kamien', [(0.0, CH1, 0.0), (X1L, CH1, ZM), (XLE, CH1, ZM), (XLE, CH1, SM), (X1L, CH1, SM),
                    (0.0, CH1, s1(0.0))], (0, 1, 0))
    poly('kamien', [(0.0, CH0, -0.3), (0.0, CH1, -0.3), (0.0, CH1, s1(0)), (0.0, CH0, s1(0))], (-1, 0, 0))
    TX, TY = XE - 0.6, CH0 + 0.4          # turret centre (built below)
    if VER >= 4:   # one straight string, one straight handrail, plumb posts every 2 treads, a corner post
        straight_piece('kamien_ciemny', (-0.1, SM + 0.12 - (X1L + 0.1) * R_ / G_), (X1L, SM + 0.12), CH0 - 0.15,
                       CH1 + 0.08, 0.3)
        straight_piece('kamien_ciemny', (X1L, SM + 0.12), (XLE, SM + 0.12), CH0 - 0.15, CH1 + 0.08, 0.3)
        x_stop = TX - (3.4 + 0.42) - 0.2          # 0.2 clear of the turret's string course (its widest ring)
        rail_run(-0.3, lambda x: s1(x) + 0.12, rail1, CH0, CH1, X1L, x_stop, ZM + RAIL,
                 [G_ * (2 * j + 1) for j in range(4)], rng)
    else:
        coping((-0.1, s1(0.0) + 0.12), (X1L, SM + 0.12), CH0 - 0.15, CH1 + 0.08, rng, 4.6, 0.3,
               ('kamien_ciemny', 'kamien'))
        coping((X1L, SM + 0.12), (XLE, SM + 0.12), CH0 - 0.15, CH1 + 0.08, rng, 5.0, 0.3, ('kamien_ciemny',))
        balusters(0.9, X1L - 0.4, s1, rail1, CH0, CH1, rng)
        balusters(X1L + 0.9, XLE - 3.6, lambda x: SM, lambda x: ZM + RAIL, CH0, CH1, rng)
    # end wall of the mid landing (solid)
    poly('fuga', [(XE, CH0, -0.3), (XE, LB1, -0.3), (XE, LB1, ZM + RAIL), (XE, CH0, ZM + RAIL)], (1, 0, 0))
    poly('fuga', [(XLE, CH0, -0.3), (XE, CH0, -0.3), (XE, CH0, ZM + RAIL), (XLE, CH0, ZM + RAIL)], (0, -1, 0))
    poly('kamien', [(XLE, CH0, SM), (XLE, LB1, ZM), (XLE, LB1, ZM + RAIL), (XLE, CH0, ZM + RAIL)], (-1, 0, 0))
    # separating wall: lane B's mass face over lane A (solid up to flight 2's string), posts above, the store door
    Fs = Face((0, SP0, 0), (1, 0, 0), (0, -1, 0))
    sep = [(XT1, -0.3), (X1L, -0.3), (X1L, s2(X1L)), (0.0, SH), (XT0, SH), (XT0, HT), (XT1, HT)]
    poly('fuga', [(x, SP0, z) for x, z in sep], (0, -1, 0))
    poly('kamien', [(X1L, SP1, ZM), (X1L, SP1, s2(X1L)), (0.0, SP1, SH), (XT0, SP1, SH), (XT0, SP1, RISE),
                    (0.0, SP1, RISE)], (0, 1, 0))
    poly('kamien', [(X1L, SP0, ZM), (X1L, SP1, ZM), (X1L, SP1, s2(X1L)), (X1L, SP0, s2(X1L))], (1, 0, 0))
    if VER >= 4:
        straight_piece('kamien_ciemny', (X1L + 0.1, SH + 0.12 - (X1L + 0.1) * R_ / G_), (0.0, SH + 0.12), SP0 - 0.15,
                       SP1 + 0.08, 0.3)
        straight_piece('kamien_ciemny', (0.0, SH + 0.12), (XT0, SH + 0.12), SP0 - 0.15, SP1 + 0.08, 0.3)
        rail_run(X1L + 0.3, lambda x: s2(x) + 0.12, rail2, SP0, SP1, 0.0, XT1 - 0.3, HT,
                 [G_ * (2 * j + 1) for j in range(4)] + [XT0 / 2], rng, end_post=False)
    else:
        coping((X1L + 0.1, s2(X1L) + 0.12), (0.0, SH + 0.12), SP0 - 0.15, SP1 + 0.08, rng, 4.6, 0.3,
               ('kamien_ciemny', 'kamien'))
        coping((0.0, SH + 0.12), (XT0, SH + 0.12), SP0 - 0.15, SP1 + 0.08, rng, 5.0, 0.3, ('kamien_ciemny',))
        balusters(X1L - 0.4, 0.9, s2, rail2, SP0, SP1, rng)
        balusters(-0.4, XT0 + 0.5, lambda x: SH, lambda x: HT, SP0, SP1, rng, 2.0)
    # lane B's end face at the landing below flight 2's first riser
    poly('fuga', [(X1L, SP1, ZM), (X1L, LB1, ZM), (X1L, LB1, ZM + R_), (X1L, SP1, ZM + R_)], (1, 0, 0))
    # top landing end parapet (full height)
    poly('fuga', [(XT1, SP0, -0.3), (XT1, LB1, -0.3), (XT1, LB1, HT), (XT1, SP0, HT)], (-1, 0, 0))
    poly('kamien', [(XT0, SP1, RISE), (XT0, LB1, RISE), (XT0, LB1, HT), (XT0, SP1, HT)], (1, 0, 0))
    poly('kamien', [(XT1, SP0, HT), (XT0, SP0, HT), (XT0, LB1, HT), (XT1, LB1, HT)], (0, 0, 1))
    # lane A's riser at x = 0 is the start; lane A side under the top landing faces -X (the entrance) -> the
    # separating wall covers it; the outer cheek's -X end is drawn above.

    # ashlar
    def ext_c(za, zb):
        zr = zb + 0.15
        if zb > SM - 0.2:
            return (XLE + 0.1, XE - 0.1) if zb <= ZM + RAIL - 0.35 else None
        a0 = 0.1 if zr <= s1(0.0) else (zr - (R_ + 0.3)) * G_ / R_
        return (a0, XE - 0.1)
    ashlar(Fc, ext_c, 0.6, ZM + RAIL - 0.4, rng, quoins=(True, True), size=(3.4, 1.8), keep=0.93)
    DOORX = -2.4

    def ext_s(za, zb):
        # visible over flight 1 (x < where flight 1 reaches za) and under flight 2's railing top
        x_hi = min(X1L, (za - R_ * 0.5) * G_ / R_ if za > 0.6 else -0.2,
                   X1L - (zb + 0.15 - 0.3 - (half + 1) * R_) * G_ / R_)
        if zb > SH - 0.2:
            return (XT1 + 0.1, XT0 - 0.1) if zb <= HT - 0.4 else None
        return (XT1 + 0.1, x_hi) if x_hi - XT1 > 1.0 else None
    ashlar(Fs, ext_s, 0.6, HT - 0.4, rng, holes=[(DOORX - 2.4, DOORX + 2.4, -1, 6.6)], quoins=(True, False),
           size=(3.4, 1.8), keep=0.92)
    Ft = Face((XT1, LB1, 0), (0, -1, 0), (-1, 0, 0))
    ashlar(Ft, lambda za, zb: (0.1, LB1 - SP0 - 0.1), 0.6, HT - 0.4, rng, quoins=(False, True), size=(3.0, 1.8),
           keep=0.9)
    Fe = Face((XE, LB1, 0), (0, -1, 0), (1, 0, 0))
    ashlar(Fe, lambda za, zb: (0.1, 6.5), 0.6, ZM + RAIL - 0.4, rng, size=(3.0, 1.8), keep=0.9)
    for F, a0, L in ((Fc, -0.05, XE + 0.3), (Fs, XT1 - 0.3, 0.2), (Ft, 0.0, LB1 - SP0 + 0.3), (Fe, 0.0, 7.0)):
        F.blk('kamien_cokol' if VER >= 4 else 'kamien_ciemny', a0, L, -0.4, 0.6, 0.0, 0.5, sides=True)
    # copings (v4: the handrails are drawn by rail_run above)
    if VER < 4:
        coping((-0.15, rail1(0.0) + 0.35), (X1L, ZM + RAIL + 0.35), CH0 - 0.35, CH1 + 0.15, rng, 3.3)
        coping((X1L, ZM + RAIL + 0.35), (XE + 0.3, ZM + RAIL + 0.35), CH0 - 0.35, CH1 + 0.15, rng, 3.3)
    box('kamien_jasny', ((XLE + XE) / 2, (CH1 + LB1) / 2, ZM + RAIL + 0.18), (1.4, LB1 - CH1 + 0.2, 0.36))
    if VER < 4:
        coping((X1L + 0.3, rail2(X1L) + 0.35), (0.0, HT + 0.35), SP0 - 0.35, SP1 + 0.15, rng, 3.3)
        coping((0.0, HT + 0.35), (XT1 - 0.3, HT + 0.35), SP0 - 0.35, SP1 + 0.15, rng, 3.3)
    box('kamien_jasny', ((XT0 + XT1) / 2, (SP1 + LB1) / 2, HT + 0.18), (1.4, LB1 - SP1 + 0.2, 0.36))
    # store door under the top landing (closed) with a lantern
    door(Fs, DOORX, 3.0, 5.4)
    wall_lantern(Fs, DOORX + 2.6, 5.2)
    # newel at the foot of flight 1
    newel(-0.85, (CH0 + CH1) / 2 - 0.1, rng)
    # turret on the landing's outer corner
    TX, TY = XE - 0.6, CH0 + 0.4
    RR = turret(TX, TY, rng)
    # its door onto the landing (facing the arriving player, -X / +Y)
    a = math.radians(140)
    n = Vector((math.cos(a), math.sin(a), 0))
    u = Vector((-math.sin(a), math.cos(a), 0))
    Fd = Face((TX + 3.5 * math.cos(a), TY + 3.5 * math.sin(a), 0), u, n)
    door(Fd, 0.0, 2.4, 4.4, ZM)
    # beacon on the top landing's outer corner; spears against the wall on the mid landing
    fire_basket(XT0 + 1.0, LB0 + 1.1, RISE, 2.8, rng, 0.75)
    bx('deski', X1L + 1.0, X1L + 4.6, -1.6, -0.05, ZM, ZM + 0.8, skip=('-z', '+y'))
    for i in range(4):
        x = X1L + 1.5 + i * 0.85 + jit(rng, 0.1)
        spear((x, -1.0, ZM + 0.45), (x + jit(rng, 0.3), -0.42, ZM + 7.0 + jit(rng, 0.4)), rng)
    round_shield(Vector((X1L + 5.6, -0.05, ZM + 4.4)), (0, -1, 0), 1.0, 'tarcza_nieb')
    barrel(-3.2, LA0 + 1.4, 0.0, 1.9, 0.8)
    barrel(-4.6, LA0 + 2.9, 0.0, 1.7, 0.72)
    crate(-3.9, LA0 - 0.6, 0.0, (1.6, 1.4, 1.3), 0.25)
    if VER >= 3:
        # Neon lantern by the turret door so the mid landing is not a dark hole
        al = math.radians(104)
        Fl = Face((TX + 3.58 * math.cos(al), TY + 3.58 * math.sin(al), 0),
                  (-math.sin(al), math.cos(al), 0), (math.cos(al), math.sin(al), 0))
        wall_lantern(Fl, 0.0, ZM + 2.5)
        Fl.blk('sadza', -0.45, 0.45, ZM + 4.0, ZM + 5.6, -0.02, 0.03, top=False)
        # weathering: 3 broad dark rain streaks off the copings, moss along the whole plinth
        for a_, w_, ln in ((4.2, 1.1, 4.2), (10.9, 0.9, 5.0), (17.2, 1.2, 4.6)):
            zt = s1(a_) if a_ < X1L else ZM + RAIL
            zl = max(zt - ln, 1.6)
            poly('smuga', [Fc.pt(a_, zl, 0.3), Fc.pt(a_ + w_ * 0.55, zl - 0.6, 0.3),
                           Fc.pt(a_ + w_, zl + 0.4, 0.3), Fc.pt(a_ + w_, zt - 0.2, 0.3), Fc.pt(a_, zt - 0.2, 0.3)],
                 Fc.n)
        Fs.blk('smuga', -3.9, -3.1, 9.0, HT - 0.6, 0.27, 0.3, top=False)

        def moss_strip(F, a0, a1, d):
            pts = [(a1, -0.2), (a0, -0.2)]
            a = a0
            while a < a1:
                pts.append((a, rng.uniform(0.2, 0.58)))
                a += rng.uniform(0.9, 1.6)
            pts.append((a1, rng.uniform(0.2, 0.58)))
            poly('mech', [F.pt(aa, zz, d) for aa, zz in pts], F.n)
            poly('mech', [F.pt(a0, 0.61, 0.15), F.pt(a1, 0.61, 0.15), F.pt(a1, 0.61, d), F.pt(a0, 0.61, d)], (0, 0, 1))

        moss_strip(Fc, -0.05, XE + 0.3, 0.53)
        moss_strip(Fs, XT1 - 0.3, 0.2, 0.53)
        moss_strip(Fe, 0.0, 7.0, 0.53)
        for k in range(12):  # ragged moss round the turret's plinth
            a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            if k in (3, 4, 5):
                continue  # hidden in the landing's corner
            h0 = rng.uniform(0.15, 0.45)
            P = [(TX + 3.98 * math.cos(a), TY + 3.98 * math.sin(a)) for a in (a0, a1)]
            poly('mech', [(P[0][0], P[0][1], -0.1), (P[1][0], P[1][1], -0.1), (P[1][0], P[1][1], h0),
                          (P[0][0], P[0][1], h0 + rng.uniform(-0.1, 0.1))],
                 (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0))
        return dict(TX=TX, TY=TY, XE=XE, XT1=XT1)
    # weathering
    for k in range(4):
        a_ = rng.uniform(2, XE - 2)
        zt = s1(a_) if a_ < X1L else SM
        Fc.blk('kamien_ciemny', a_, a_ + rng.uniform(0.5, 0.9), zt - rng.uniform(2.0, 3.5), zt - 0.3, 0.22, 0.27,
               top=False)
    for k in range(4):
        a_ = rng.uniform(0.5, XE - 1)
        Fc.blk('mech', a_, a_ + rng.uniform(1.0, 2.4), -0.3, rng.uniform(0.7, 1.1), 0.5, 0.6)
    return dict(TX=TX, TY=TY, XE=XE, XT1=XT1)


# ================================================================================================ build + export
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)
rng = random.Random(1100 + VER)
if VER == 1:
    INFO = {'schody': build_v1_stairs(rng), 'wartownia': build_v1_porch(rng)}
elif VER == 2:
    INFO = {'schody': build_v2(rng)}
else:
    INFO = {'schody': build_v2(rng), 'wartownia': build_v1_porch(rng)}
MODELS = sorted({k[0] for k in GEO})

# per model: footprint middle -> pivot (x, y), z stays (ground / first step = 0)
OFFS = {}
for md in MODELS:
    vs = [v for (mm, _), (V, F) in GEO.items() if mm == md for v in V]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    OFFS[md] = (Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0.0)), lo, hi)


def make_obj(name, m, vf, col, off):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v - off) for v in vf[0]], [], vf[1])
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


PLACE = {}    # model -> render placement (wall frame: wall face y = 0)
if VER == 1:
    PLACE = {'schody': Vector((0, 0, 0)), 'wartownia': Vector((-12.5, 0, 0))}
elif VER == 2:
    PLACE = {'schody': Vector((0, 0, 0))}
else:
    PLACE = {'schody': Vector((0, 0, 0)), 'wartownia': Vector((-19.0, 0, 0))}
OBJS = {}
REPORT = []
for md in MODELS:
    off, lo, hi = OFFS[md]
    objs = []
    for (mm, m), vf in GEO.items():
        if mm != md:
            continue
        ob = make_obj('basz_%s__%s' % (m, RBX[m]), m, vf, col_exp, off)
        ob['model'] = md
        objs.append(ob)
    OBJS[md] = objs
    # triangulated count (what the GLB holds)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    size = hi - lo
    REPORT.append('v%d_%s: tris %d, meshes %d, size x %.1f y %.1f z %.1f (z %.1f..%.1f), wall face y = %.2f'
                  % (VER, md, tris, len(objs), size.x, size.y, size.z, lo.z, hi.z, -off.y))
    REPORT[-1] += ', wall-frame origin (x 0 = first riser / porch middle) at pivot x %.2f' % (-off.x)
    if EXPORT:
        for o in bpy.data.objects:
            o.select_set(o in objs)
        out = os.path.join(HERE, 'v%d_%s.glb' % (VER, md))
        bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        REPORT[-1] += ', %s %d B' % (os.path.basename(out), os.path.getsize(out))
    for o in objs:  # free the names for the next model (else its meshes export as `...__Wood.001`)
        o.name = o.data.name = o.name + '~' + md
    for o in objs:
        o.location = PLACE[md] + off
for line in REPORT:
    print('MODEL', line)
print('RISE', RISE, 'risers', NR, 'riser %.3f' % R_, 'tread', G_)
print('INFO', {k: {kk: (round(vv, 2) if isinstance(vv, float) else '') for kk, vv in v.items()} for k, v in INFO.items()})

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

    # the town wall as a grey block (render only): 6 thick, walkway 16.5, merlons on the outer (+Y) edge
    WX0, WX1 = -60.0, 90.0
    bmw = bmesh.new()
    rbox(bmw, ((WX0 + WX1) / 2, 3.0, (RISE - 1.0) / 2), (WX1 - WX0, 6.0, RISE + 1.0))
    bmc = bmesh.new()
    rbox(bmc, ((WX0 + WX1) / 2, 3.0, RISE + 0.0), (WX1 - WX0, 6.3, 0.3))
    rbox(bmc, ((WX0 + WX1) / 2, 5.4, RISE + 0.8), (WX1 - WX0, 1.2, 1.6))
    x = WX0
    while x < WX1:
        rbox(bmc, (x + 0.8, 5.4, RISE + 2.6), (1.7, 1.2, 2.0))
        x += 3.0
    rbox(bmc, ((WX0 + WX1) / 2, -0.05, 0.5), (WX1 - WX0, 0.5, 1.0))
    mesh_from_bm(bmw, flat_mat('wall', '#86847F', 0.92, noise_scale=0.35, hex2='#7A7873'), 'wall')
    mesh_from_bm(bmc, flat_mat('wallcap', '#96938D', 0.9), 'wallcap')
    # a round tower (render only) beyond the stairs
    for (tx, h) in ((70.0, 24.0), (-48.0, 24.0)):
        bmt = bmesh.new()
        bmesh.ops.create_cone(bmt, cap_ends=True, segments=16, radius1=7.5, radius2=7.5, depth=h)
        bmesh.ops.translate(bmt, vec=Vector((tx, 3.0, h / 2)), verts=bmt.verts)
        mesh_from_bm(bmt, flat_mat('tower', '#86847F', 0.92, noise_scale=0.35, hex2='#7A7873'), 'tower')
        bmr = bmesh.new()
        bmesh.ops.create_cone(bmr, cap_ends=True, segments=16, radius1=9.0, radius2=0.0, depth=13)
        bmesh.ops.translate(bmr, vec=Vector((tx, 3.0, h + 6.5)), verts=bmr.verts)
        mesh_from_bm(bmr, flat_mat('troof', '#343B47', 0.85), 'troof')

    # ground: packed earth and cobbles in front of the wall, grass further, rising gently away from the wall
    def gh(x, y):
        h = 0.0
        if y < -26:
            h += (-26 - y) * 0.08
        return h + 0.25 * noise.noise(Vector((x * 0.08, y * 0.08, 2.0))) - 0.05

    bmg = bmesh.new()
    S_, NX_, NY_ = 2.0, 110, 50
    grid = {}
    for i in range(NX_ + 1):
        for j in range(NY_ + 1):
            xx, yy = -80 + i * S_, -98 + j * S_
            grid[i, j] = bmg.verts.new((xx, yy, gh(xx, yy) if yy < 0 else -0.05))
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
    ramp2.color_ramp.elements[0].color = (*srgb('#5F5242'), 1)
    ramp2.color_ramp.elements[1].position = 0.7
    ramp2.color_ramp.elements[1].color = (*srgb('#7E7B76'), 1)
    nt.links.new(nz.outputs['Fac'], ramp2.inputs['Fac'])
    m1 = nt.nodes.new('ShaderNodeMapRange')
    m1.inputs['From Min'].default_value = -24.0
    m1.inputs['From Max'].default_value = -18.0
    m1.inputs['To Min'].default_value = 1.0
    m1.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs['Y'], m1.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(m1.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(ramp2.outputs['Color'], mix.inputs[6])
    nt.links.new(ramp.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    mesh_from_bm(bmg, tm, 'terrain')

    # houses across the yard (render only), lit windows; pines beyond the wall; peaks
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#4B3A35', 0.85)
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
        v = [b.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.3, h - 0.4), (w / 2 + 1, -d / 2 - 1.3, h - 0.4),
                                      (w / 2 + 1, d / 2 + 1.3, h - 0.4), (-w / 2 - 1, d / 2 + 1.3, h - 0.4),
                                      (0, -d / 2 - 1.3, h + w * 0.8), (0, d / 2 + 1.3, h + w * 0.8))]
        for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
            b.faces.new([v[i] for i in f])
        for (yy, sg) in ((-d / 2, -1), (d / 2, 1)):
            for zz in (2.5, h * 0.5, h - 0.3):
                rbox(bms['b'], (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = int(w / 3.2)
            for k in range(n + 1):
                rbox(bms['b'], (-w / 2 + 0.2 + k * (w - 0.4) / n, yy + sg * 0.12, h / 2 + 1), (0.45, 0.3, h - 2))
            for k in range(n):
                xx = -w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n
                for zz in (4.8, h * 0.5 + 3.0):
                    if rr.random() < 0.6:
                        rbox(bms['g'], (xx, yy + sg * 0.05, zz), (1.4, 0.2, 2.2))
        for k, mm in (('w', nb_wall), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam), ('g', nb_win),
                      ('s', nb_stone)):
            o_ = mesh_from_bm(bms[k], mm, 'nb')
            o_.location = (x, y, z)
            o_.rotation_euler = (0, 0, rot)

    for (x, y, w, d, h, r2) in ((-40, -50, 14, 12, 16, False), (-22, -52, 13, 12, 18, True),
                                (-4, -54, 15, 12, 15, False), (14, -52, 13, 12, 17, True), (32, -55, 14, 12, 16, False),
                                (50, -50, 14, 12, 18, True), (-58, -28, 12, 14, 15, True),
                                (66, -30, 12, 14, 16, False), (-30, -80, 14, 12, 17, True), (20, -82, 14, 12, 15, False)):
        house(x, y, w, d, h, 0.0, r2)
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(70):
        x, y = rr.uniform(-120, 160), rr.uniform(20, 140)
        b = bmesh.new()
        h = rr.uniform(14, 24)
        z = (y - 10) * 0.25
        for k in range(3):
            ret = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05,
                                        depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, z + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh_from_bm(b, rr.choice(pine_m), 'pine')
    hill = bmesh.new()
    for i in range(40):
        for j in range(12):
            pass
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(12):
        a = math.radians(-80 + k * 15 + rr.uniform(-5, 5))
        dd = rr.uniform(380, 520)
        x, y = dd * math.sin(a) + 10, dd * math.cos(a)
        h = rr.uniform(230, 380)
        for (mm, r0, dz, cap, hh) in ((peak_m, h * 0.8, h / 2 - 30, False, h),
                                      (snow_m, h * 0.25, h - 30 - h * 0.15, True, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((x, y, dz)), verts=b.verts)
            mesh_from_bm(b, mm, 'peak')
    # tall grass tufts (away from the paved strip and the models)
    gm = [flat_mat('gr%d' % i, c, 0.9) for i, c in enumerate(('#557A45', '#6A8F52', '#3F6136'))]
    gb = [bmesh.new() for _ in gm]
    placed = 0
    while placed < 1600:
        x, y = rr.uniform(-60, 80), rr.uniform(-46, -20)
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
    # stand-in guard (5.5 studs) for scale
    skin = flat_mat('skin', '#B99A80')
    coat = flat_mat('coat', '#1E2A44')
    belt = flat_mat('belt', '#3B2A1F')

    def guard(px, py, pz, yaw=0.0):
        b = bmesh.new()
        for (c, s) in (((0, 0, 1.0), (1.5, 0.8, 2.0)), ((0, 0, 2.95), (1.8, 1.0, 1.9)), ((-1.15, 0, 3.0), (0.5, 0.6, 1.8)),
                       ((1.15, 0, 3.0), (0.5, 0.6, 1.8))):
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

    if VER == 1:
        guard(-20.5, -9.0, 0.0, 0.5)
        guard(14.0, -2.6, 8 * R_, 0.0)
    elif VER == 2:
        guard(3.0, -15.5, 0.0, 0.3)
        guard(15.0, -3.0, (NR // 2) * R_, 0.0)
    else:
        guard(3.0, -15.5, 0.0, 0.3)
        guard(15.5, -6.0, (NR // 2) * R_, 0.6)
        guard(-9.5, -10.5, 0.0, -0.9)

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

    # dusk: low warm sun from behind-left, cool sky fill; the Neon's glow (Roblox bloom) as small warm fills
    light('SUN', (0, 0, 60), 1.3, (1.0, 0.66, 0.45), rot=(math.radians(78), 0, math.radians(-130)))
    light('SUN', (0, 0, 60), 0.75, (0.55, 0.62, 0.88), rot=(math.radians(40), 0, math.radians(20)))
    for md, p in FIRES:
        q = PLACE[md] + p
        light('POINT', tuple(q), 160, (1.0, 0.68, 0.38), 0.6)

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

    if VER == 1:
        SHOTS = {
            '1': dict(loc=(-10.0, -30.0, 6.5), target=(8.0, -2.0, 8.0), lens=17),
            '2': dict(loc=(46.0, -26.0, 27.0), target=(14.0, -2.0, 11.0), lens=22),
            '3': dict(loc=(-4.5, -19.0, 6.0), target=(-11.5, -3.0, 4.2), lens=22),
        }
    elif VER >= 3:
        SHOTS = {
            '1': dict(loc=(-30.0, -42.0, 6.5), target=(0.0, -5.0, 10.5), lens=17),
            '2': dict(loc=(44.0, -34.0, 29.0), target=(-4.0, -5.0, 7.0), lens=17),
            '3': dict(loc=(-25.5, -20.5, 6.2), target=(-17.5, -3.5, 3.4), lens=20),
            '4': dict(loc=(3.0, -17.0, 18.5), target=(16.0, -5.0, 10.5), lens=20),
        }
    else:
        SHOTS = {
            '1': dict(loc=(-16.0, -36.0, 6.5), target=(8.0, -5.0, 11.5), lens=18),
            '2': dict(loc=(44.0, -34.0, 26.0), target=(8.0, -5.0, 10.0), lens=20),
            "3": dict(loc=(3.0, -17.0, 18.5), target=(16.0, -5.0, 10.5), lens=20),
        }
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, 'v%d_%s.png' % (VER, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
