"""Wartownia straży miejskiej (miasto.wartownia, R12): the town guard's watch house by the Merchant (east) gate.

Plot 20 x 16 studs (x -10..10, y -8..8), front (street) = Blender -Y. Not enterable (closed doors).
Sergeant Dobroslaw stands in front of it in the game.

v1 "Dom z dzwonnica" (house + bell tower):
    a two-storey house with its eaves to the street: old coursed stone ground floor with barred windows, a jettied
    half-timbered upper floor (plaster + dark uneven beams, braces only in the corner bays, windows with two
    mullions), a steep slate roof with a sagging ridge and a chimney; on the right a tall square stone tower
    (door to the street, city arms with a key) carrying an open timber belfry with the alarm bell and a slate
    spire with a pennant. In front: a halberd rack, a round shield on the wall, a bench with a helmet, a free-standing
    notice board with wanted posters, a lantern on an iron post, a fire basket; firewood and barrels behind the tower.
v2 "Wieza strazy z krużgankiem" (tower house + guard room under a porch):
    a squat stone tower house (9 x 9) topped with a projecting timber watch gallery (hoarding on stone corbels)
    whose front bay is open and holds the alarm bell, under a steep pyramid slate roof; next to it a lower stone
    guard room with its gable to the street (half-timbered gable, darker brown roof) and a timber porch in front
    (posts with knee braces, lean-to shingle roof) sheltering the bench, the shields and the wanted board.
v3 = v2 with the R12 critic's fixes: halberd rack under the (taller) porch by the left post, a tower window with
    vertical bars only and a shelf lantern by the tower door, a stronger 3-shade stone mix with a darker projecting
    plinth and streaks under the porch, a deeper and taller guard room, a bracket lantern over the wanted board.

Rules (BRIEF R12): no crosses anywhere (no X / + battens, no single-transom windows, no central cross in the
half-timbering, the bell and the finials without crosses), no gallows shapes (lanterns stand on posts or on
two-armed wall brackets, nothing hangs from a single arm), 0 lights in the GLB (Neon only), <= 6000 triangles.

Axes: 1 unit = 1 stud, Z up, front = -Y, pivot = middle of the footprint at the threshold (z 0). GLB exported Y up.
Meshes `wrt_<material>__<RobloxMaterial>` (one mesh per material).

    python3 art/zespol/miasto/wartownia/build.py --version 1|2|3 [--render 1,2,3] [--samples 24] [--no-glb]
    python3 art/zespol/miasto/wartownia/build.py --version 1|2|3 --karta     (montage vN_karta.jpg from the renders)

Helpers (Face / ashlar / lathe / fire basket ...) adapted from art/zespol/miasto/baszta-schody/build.py.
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

if '--karta' in argv:
    from PIL import Image
    W, H = 1280, 1080
    card = Image.new('RGB', (W, H), (18, 22, 34))
    big = Image.open(os.path.join(HERE, 'v%d_1.png' % VER)).convert('RGB').resize((1280, 800)).crop((0, 40, 1280, 760))
    card.paste(big, (0, 0))
    for k, n in enumerate((2, 3)):
        im = Image.open(os.path.join(HERE, 'v%d_%d.png' % (VER, n))).convert('RGB').resize((636, 397))
        im = im.crop((0, 18, 636, 374))
        card.paste(im, (k * 644, 724))
    out = os.path.join(HERE, 'v%d_karta.jpg' % VER)
    card.save(out, quality=92)
    print('KARTA', out)
    sys.exit(0)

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


# STYL C palette (docs/wyglad/STYL.md); stone old and dirty (warm grey, 3 shades, a darker plinth, streaks)
mat('kamien', 'Slate', '#7E776C', 0.9)
mat('kamien_ciemny', 'Slate', '#6A6359', 0.92)
mat('kamien_ciemny2', 'Slate', '#5F584F', 0.93)
mat('kamien_jasny', 'Slate', '#8C857A', 0.9)       # quoins, window frames, string course
mat('kamien_cokol', 'Slate', '#55504A' if VER < 3 else '#4A4540', 0.95)   # plinth (two lowest courses)
mat('fuga', 'Slate', '#3E3A36', 0.97)              # mortar / wall core behind the blocks
mat('smuga', 'Slate', '#46413B', 0.96)             # rain streaks, soot
mat('mech', 'Grass', '#3F5B33', 1.0)
mat('tynk', 'Plaster', '#CFC7B6', 0.95)
mat('tynk_brudny', 'Plaster', '#B3AA98', 0.96)     # weathered plaster low on the panels
mat('belki', 'Wood', '#3B2A1F', 0.88)
mat('drewno', 'Wood', '#4E3A2B', 0.88)
mat('deski', 'WoodPlanks', '#4D4136', 0.92)
mat('deski_ciemne', 'WoodPlanks', '#33271E', 0.92)
mat('drzwi', 'WoodPlanks', '#2E2017', 0.88)
mat('okiennice', 'WoodPlanks', '#2F4652', 0.88)
mat('dach', 'Slate', '#343B47', 0.85)
mat('dach_listwy', 'Slate', '#252A33', 0.88)       # shingle strips (dach x 0.72)
mat('dach_drugi', 'Slate', '#4B3A35', 0.88)
mat('dach_drugi_listwy', 'Slate', '#362A26', 0.9)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zelazo', 'Metal', '#3A3B40', 0.45, 0.85)
mat('stal', 'Metal', '#A9ADB4', 0.45, 0.25)        # light steel (spare; v3 blades stay dark iron to read against the lit window)
mat('braz', 'Metal', '#7A5E36', 0.4, 0.8)          # bell bronze
mat('zloto', 'SmoothPlastic', '#C9A050', 0.35, 0.6)
mat('sztandar', 'Fabric', '#1E2A44', 0.95)
mat('tarcza_nieb', 'WoodPlanks', '#2F4652', 0.85)
mat('tarcza_cz', 'WoodPlanks', '#55282A', 0.85)
mat('papier', 'SmoothPlastic', '#CFC2A2', 0.95)
mat('szyba_ciemna', 'Glass', '#1E2433', 0.3)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 4.0)
mat('zar_ciemny', 'Neon', '#E0662A', 0.6, 0, '#D85A20', 3.4)
mat('ogien', 'Neon', '#FF9A45', 0.6, 0, '#FFA040', 5.0)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}        # material -> [verts, faces]
FIRES = []      # warm points for the render's fill lights (render only, the GLB has no lights)
GUARDS = []     # stand-in figures for the render (x, y, z, yaw)


def put(m, verts, faces):
    g = GEO.setdefault(m, [[], []])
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
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if n.dot(Vector(out)) < 0:
        pts = pts[::-1]
    put(m, pts, [list(range(len(pts)))])


def poly2(m, pts, nrm, t=0.03):
    """Thin two-sided plate (blades, flags, papers): the outline offset +-t along nrm."""
    nrm = Vector(nrm).normalized()
    for sg in (1, -1):
        poly(m, [Vector(p) + nrm * t * sg for p in pts], nrm * sg)


def xform(loc=(0, 0, 0), rot=(0, 0, 0)):
    return Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()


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


def beam(m, p0, p1, w, d=None, up=(0, 0, 1), ends=True):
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
    if not ends:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.9], context='FACES_ONLY')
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
                bm.faces.new((A[0], B[i], B[j]))
            elif len(B) == 1:
                bm.faces.new((A[i], A[j], B[0]))
            else:
                bm.faces.new((A[i], A[j], B[j], B[i]))
    if cap0 and len(rings[0]) > 1:
        bm.faces.new(rings[0][::-1])
    if cap1 and len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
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


def jit(rng, s=0.06):
    return rng.uniform(-s, s)


# ------------------------------------------------------------------------------------------------ walls
class Face:
    """A planar wall face: origin o (left end, z 0), along u (horizontal), outward n; local (a, z, d) -> world."""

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

    def wood(self, m, a0, z0, a1, z1, w=0.42, d=0.26, rng=None, ends=True):
        """A dark beam on the face from (a0, z0) to (a1, z1), slightly out of true (old timber)."""
        j = (lambda: jit(rng, 0.05)) if rng else (lambda: 0.0)
        dd = d + (jit(rng, 0.04) if rng else 0.0)
        beam(m, self.pt(a0 + j(), z0 + j(), dd / 2), self.pt(a1 + j(), z1 + j(), dd / 2), w, dd, up=tuple(self.n),
             ends=ends)


def ashlar(F, extent, z0, z1, rng, holes=(), size=(3.3, 1.75), quoins=(False, False), depth=0.2):
    """Coursed blocks (front + top faces) over a wall core. extent(za, zb) -> (a0, a1) or None.
    Old and dirty: plinth = two lowest courses, ~20 % of the blocks in two darker shades, moss on the plinth."""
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
                q = rng.random()
                pc, p2, pj = (0.12, 0.22, 0.28) if VER < 3 else (0.2, 0.36, 0.48)
                m = 'kamien_cokol' if course <= 2 else ('kamien_jasny' if corner and course % 2 == 0 else (
                    'kamien_ciemny' if q < pc else ('kamien_ciemny2' if q < p2 else (
                        'kamien_jasny' if q < pj else 'kamien'))))
                d = depth * rng.uniform(0.6, 1.3) + (0.1 if corner else 0.0)
                if VER >= 3 and course <= 2:
                    d += 0.18   # a projecting dark plinth
                F.blk(m, u + GAP / 2, e1 - GAP / 2, za + GAP / 2, zb - GAP / 2, 0.0, d, sides=corner)
                if course == 1 and rng.random() < 0.3:
                    F.blk('mech', u + 0.3, e1 - rng.uniform(0.3, 1.0), za + GAP / 2, za + 0.55, d, d + 0.09)
                u = e1


def streaks(F, a0, a1, z_top, rng, n=3, d=0.33):
    """Dark rain streaks running down a stone face from z_top."""
    for _ in range(n):
        a = rng.uniform(a0, a1)
        w = rng.uniform(0.35, 0.7)
        L = rng.uniform(1.6, 3.2)
        poly('smuga', [F.pt(a, z_top - L, d), F.pt(a + w * 0.6, z_top - L, d), F.pt(a + w, z_top, d),
                       F.pt(a, z_top, d)], F.n)


def arch_outline(cx, w, spring, seg=8):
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
        for i in range(3):
            a, b = P[i], P[(i + 1) % 4]
            q = [F.pt(a[0], a[1], 0), F.pt(b[0], b[1], 0), F.pt(b[0], b[1], dd), F.pt(a[0], a[1], dd)]
            mid = (q[0] + q[1]) / 2 - F.pt(cx, spring, dd / 2)
            poly(m, q, mid)


def door(F, a, w=3.4, h=6.4, studs=False):
    """Closed plank door in an arched stone frame on face F: vertical planks, two horizontal iron straps,
    a ring pull (no crossing boards). Returns the hole for ashlar()."""
    spring = h - w / 2
    out = arch_outline(a, w, spring, 6)
    poly('drzwi', [F.pt(x, zz, -0.15) for x, zz in out], F.n)
    for k in range(1, 4):   # plank joints
        x = a - w / 2 + w * k / 4
        top = spring + math.sqrt(max(0.0, (w / 2) ** 2 - (x - a) ** 2))
        F.blk('deski_ciemne', x - 0.05, x + 0.05, 0.0, top - 0.1, -0.15, -0.1, top=False)
    for zz in (h * 0.2, h * 0.62):
        F.blk('metal', a - w * 0.46, a + w * 0.46, zz - 0.12, zz + 0.12, -0.15, -0.04, top=True, bottom=True)
        if studs:
            for k in range(5):
                x = a - w * 0.38 + w * 0.76 * k / 4
                F.blk('zelazo', x - 0.09, x + 0.09, zz - 0.09, zz + 0.09, -0.04, 0.04, top=True)
    lathe('metal', F.pt(a + w * 0.3, h * 0.42, -0.1), [(0.32, 0), (0.32, 0.08), (0.22, 0.08), (0.22, 0.0)], 6,
          cap0=False, cap1=False, rot=tuple(F.n.to_track_quat('Z', 'Y').to_euler()))
    # jamb stones and reveal
    for s in (-1, 1):
        zz, k = 0.0, 0
        while zz < spring - 0.2:
            hh = min(1.25, spring - zz)
            wide = 0.95 if k % 2 == 0 else 0.6
            a0 = a + s * w / 2
            F.blk('kamien_jasny' if k % 2 == 0 else 'kamien', min(a0, a0 + s * wide), max(a0, a0 + s * wide),
                  zz + 0.04, zz + hh - 0.04, -0.15, 0.36, sides=True)
            zz += hh
            k += 1
    # soffit of the arch (reveal), facing down/in
    for i in range(1, len(out) - 2):
        p, q = out[i], out[i + 1]
        quad = [F.pt(p[0], p[1], -0.15), F.pt(q[0], q[1], -0.15), F.pt(q[0], q[1], 0.0), F.pt(p[0], p[1], 0.0)]
        poly('kamien_ciemny', quad, F.pt(a, spring, 0) - (quad[0] + quad[1]) / 2)
    voussoirs(F, a, w, spring, ring=0.85, n=7, depth=0.36)
    F.blk('kamien_jasny', a - w / 2 - 0.6, a + w / 2 + 0.6, -0.4, 0.05, -0.1, 0.9, sides=True)   # threshold step
    return (a - w / 2 - 1.0, a + w / 2 + 1.0, -1.0, h + 1.3)


def stone_window(F, a, z0, w, h, lit, bars=True):
    """Window in a stone wall: light frame stones, pane (Neon or dark glass) set back, vertical iron bars only.
    Returns the hole for ashlar()."""
    poly('okna' if lit else 'szyba_ciemna', [F.pt(a - w / 2, z0, 0.02), F.pt(a + w / 2, z0, 0.02),
                                            F.pt(a + w / 2, z0 + h, 0.02), F.pt(a - w / 2, z0 + h, 0.02)], F.n)
    F.blk('kamien_jasny', a - w / 2 - 0.45, a + w / 2 + 0.45, z0 - 0.4, z0, 0.0, 0.5, sides=True, bottom=True)
    F.blk('kamien_jasny', a - w / 2 - 0.4, a + w / 2 + 0.4, z0 + h, z0 + h + 0.6, 0.0, 0.38, sides=True, bottom=True)
    for s in (-1, 1):
        x0 = a + s * w / 2
        F.blk('kamien', min(x0, x0 + s * 0.42), max(x0, x0 + s * 0.42), z0, z0 + h, 0.0, 0.34, top=False, sides=True)
    if bars:
        n = max(2, int(round(w / 0.5)))
        for k in range(1, n):
            x = a - w / 2 + w * k / n
            beam('metal', F.pt(x, z0 - 0.05, 0.2), F.pt(x, z0 + h + 0.05, 0.2), 0.09, 0.09, up=tuple(F.n), ends=False)
    return (a - w / 2 - 0.9, a + w / 2 + 0.9, z0 - 0.7, z0 + h + 0.9)


def slit(F, a, z0, h=2.2, lit=False):
    """Arrow slit: narrow opening with a light stone surround."""
    poly('okna' if lit else 'szyba_ciemna', [F.pt(a - 0.22, z0, 0.03), F.pt(a + 0.22, z0, 0.03),
                                            F.pt(a + 0.22, z0 + h, 0.03), F.pt(a - 0.22, z0 + h, 0.03)], F.n)
    for s in (-1, 1):
        F.blk('kamien_jasny', min(a + s * 0.22, a + s * 0.85), max(a + s * 0.22, a + s * 0.85), z0 - 0.3,
              z0 + h + 0.3, 0.0, 0.3, sides=True)
    F.blk('kamien_jasny', a - 0.85, a + 0.85, z0 + h + 0.3, z0 + h + 0.75, 0.0, 0.3, sides=True, bottom=True)
    F.blk('kamien_jasny', a - 0.85, a + 0.85, z0 - 0.7, z0 - 0.3, 0.0, 0.36, sides=True)
    return (a - 1.2, a + 1.2, z0 - 1.0, z0 + h + 1.0)


def timber_window(F, a0, a1, z0, z1, lit, rng, shutters=True):
    """Window in a half-timbered panel between posts a0..a1 and rails z0..z1: pane, frame, TWO vertical
    mullions (three lights, no transom), open shutters on both sides."""
    poly('okna' if lit else 'szyba_ciemna', [F.pt(a0, z0, 0.06), F.pt(a1, z0, 0.06), F.pt(a1, z1, 0.06),
                                            F.pt(a0, z1, 0.06)], F.n)
    for k in (1, 2):
        x = a0 + (a1 - a0) * k / 3
        F.blk('belki', x - 0.09, x + 0.09, z0, z1, 0.06, 0.2, top=False, sides=True)
    F.blk('belki', a0 - 0.2, a1 + 0.2, z0 - 0.28, z0, 0.0, 0.42, sides=True)   # sill board
    if shutters:
        sw = (a1 - a0) * 0.46
        for s, ax in ((-1, a0), (1, a1)):
            xa, xb = sorted((ax + s * 0.32, ax + s * (0.32 + sw)))
            F.blk('okiennice', xa, xb, z0 + 0.05, z1 - 0.05, 0.3, 0.42, top=True, sides=True)
            for zz in (z0 + 0.5, z1 - 0.5):   # horizontal battens on the shutter (no diagonals)
                F.blk('deski_ciemne', xa + 0.1, xb - 0.1, zz - 0.1, zz + 0.1, 0.42, 0.48, top=True)


def timber_wall(F, a0, a1, z0, z1, posts, wins, braces, rng, sill=None, head=None, lit=(), plaster=True,
                dirty=True):
    """Half-timbered wall on face F from a0 to a1, z0 to z1 (plaster panel at d = 0, beams on top).
    posts: list of a positions (ends included); wins: indices of the bays with a window; braces: {bay: '/' or '\\'}
    (corner bays only: no cross ever forms); sill/head: window rail heights. Rails run through every bay at sill
    and head height (a regular grid; no lone central cross)."""
    sill = sill if sill is not None else z0 + (z1 - z0) * 0.3
    head = head if head is not None else z1 - (z1 - z0) * 0.18
    if plaster:
        poly('tynk', [F.pt(a0, z0, 0), F.pt(a1, z0, 0), F.pt(a1, z1, 0), F.pt(a0, z1, 0)], F.n)
    if dirty:   # weathered plaster strip above the sill beam
        poly('tynk_brudny', [F.pt(a0, z0, 0.01), F.pt(a1, z0, 0.01), F.pt(a1, z0 + 1.1, 0.01),
                             F.pt(a0, z0 + 1.1, 0.01)], F.n)
    F.wood('belki', a0 - 0.3, z0 + 0.25, a1 + 0.3, z0 + 0.25, 0.55, 0.36, rng)          # sole plate
    F.wood('belki', a0 - 0.3, z1 - 0.22, a1 + 0.3, z1 - 0.22, 0.5, 0.36, rng)           # wall plate
    for p in posts:
        F.wood('belki', p, z0 + 0.5, p, z1 - 0.45, 0.48, 0.28, rng, ends=False)
    for i in range(len(posts) - 1):
        b0, b1 = posts[i] + 0.24, posts[i + 1] - 0.24
        if i in wins:
            F.wood('belki', b0, sill, b1, sill, 0.34, 0.24, rng, ends=False)
            F.wood('belki', b0, head, b1, head, 0.34, 0.24, rng, ends=False)
            timber_window(F, b0 + 0.12, b1 - 0.12, sill + 0.18, head - 0.18, i in lit, rng)
        else:
            F.wood('belki', b0, sill, b1, sill, 0.34, 0.24, rng, ends=False)
            if i in braces:   # one diagonal in a corner bay, from the sill rail up to the wall plate
                if braces[i] == '/':
                    F.wood('belki', b0 + 0.05, sill + 0.15, b1 - 0.05, z1 - 0.5, 0.38, 0.25, rng, ends=False)
                else:
                    F.wood('belki', b1 - 0.05, sill + 0.15, b0 + 0.05, z1 - 0.5, 0.38, 0.25, rng, ends=False)
            else:
                F.wood('belki', b0, head, b1, head, 0.34, 0.24, rng, ends=False)


# ------------------------------------------------------------------------------------------------ roofs
def gable_roof(x0, x1, yF, yB, z_e, z_r, rng, sag=0.35, th=0.4, m='dach', ml='dach_listwy', strips=6, segs=3,
               gable_ends=(True, True), ridge_cap=True):
    """Roof with the ridge along X: slopes from the eaves (yF / yB, z_e) to the ridge (y mid, z_r), ridge sagging
    by `sag` in the middle; slab thickness th (top, soffit, eave and verge edges), shingle strips."""
    ym = (yF + yB) / 2

    def rz(x):   # ridge height (sags in the middle)
        t = (x - x0) / (x1 - x0)
        return z_r - sag * math.sin(math.pi * t)

    xs = [x0 + (x1 - x0) * k / segs for k in range(segs + 1)]
    for (ye, sg) in ((yF, -1), (yB, 1)):
        for k in range(segs):
            xa, xb = xs[k], xs[k + 1]
            top = [(xa, ye, z_e), (xb, ye, z_e), (xb, ym, rz(xb)), (xa, ym, rz(xa))]
            poly(m, top, (0, sg, 1))
            poly(m, [(x, y, z - th) for x, y, z in top], (0, -sg, -1))   # soffit
            # shingle strips
            for j in range(strips):
                t0 = (j + 0.15) / strips
                t1 = t0 + 0.32 / strips

                def P(x, t, dz=0.0):
                    return (x, ye + (ym - ye) * t, z_e + (rz(x) - z_e) * t + dz)
                poly(ml, [P(xa, t0, 0.07), P(xb, t0, 0.07), P(xb, t1, 0.07), P(xa, t1, 0.07)], (0, sg, 1))
                poly(ml, [P(xa, t0, 0.0), P(xb, t0, 0.0), P(xb, t0, 0.07), P(xa, t0, 0.07)], (0, sg, 0))
        # eave edge
        poly(m, [(x0, ye, z_e - th), (x1, ye, z_e - th), (x1, ye, z_e), (x0, ye, z_e)], (0, sg, 0))
    # verges (gable-end edges of the slabs)
    for x, sg in ((x0, -1), (x1, 1)):
        for ye in (yF, yB):
            poly(m, [(x, ye, z_e - th), (x, ye, z_e), (x, ym, rz(x)), (x, ym, rz(x) - th)], (sg, 0, 0))
    if ridge_cap:
        for k in range(segs):
            xa, xb = xs[k], xs[k + 1]
            beam(ml, (xa - (0.2 if k == 0 else 0), ym, rz(xa) + 0.05), (xb + (0.2 if k == segs - 1 else 0), ym,
                                                                       rz(xb) + 0.05), 0.65, 0.4, up=(0, 0, 1))
    return rz


def pyramid_roof(cx, cy, hx, hy, z_e, z_apex, flare=0.25, th=0.35, m='dach', ml='dach_listwy', strips=6,
                 soffit=True):
    """Square / hipped pyramid with a kick at the eaves: eave square (cx +- hx, cy +- hy) at z_e, break line
    inset by `flare` of the size at z_e + (z_apex - z_e) * 0.12, apex point."""
    E = [(cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)]
    zb = z_e + (z_apex - z_e) * 0.13
    f = 1.0 - flare
    B = [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in E]
    A = (cx, cy, z_apex)
    for i in range(4):
        e0, e1 = E[i], E[(i + 1) % 4]
        b0, b1 = B[i], B[(i + 1) % 4]
        out = Vector(((e0[0] + e1[0]) / 2 - cx, (e0[1] + e1[1]) / 2 - cy, 0.6))
        poly(m, [(e0[0], e0[1], z_e), (e1[0], e1[1], z_e), (b1[0], b1[1], zb), (b0[0], b0[1], zb)], out)
        poly(m, [(b0[0], b0[1], zb), (b1[0], b1[1], zb), A], out)
        poly(m, [(e0[0], e0[1], z_e - th), (e1[0], e1[1], z_e - th), (e1[0], e1[1], z_e), (e0[0], e0[1], z_e)],
             Vector((out.x, out.y, 0)))
        for j in range(strips):   # shingle bands on the steep part
            t0 = (j + 0.2) / (strips + 1)
            t1 = t0 + 0.3 / (strips + 1)

            def P(b, t, dz):
                return (b[0] + (cx - b[0]) * t, b[1] + (cy - b[1]) * t, zb + (z_apex - zb) * t + dz)
            poly(ml, [P(b0, t0, 0.07), P(b1, t0, 0.07), P(b1, t1, 0.07), P(b0, t1, 0.07)], out)
            poly(ml, [P(b0, t0, 0.0), P(b1, t0, 0.0), P(b1, t0, 0.07), P(b0, t0, 0.07)], Vector((out.x, out.y, 0)))
    if soffit:
        poly(m, [(x, y, z_e - th) for x, y in E], (0, 0, -1))


# ------------------------------------------------------------------------------------------------ props
def barrel(x, y, z, h=1.9, r=0.8):
    lathe('drewno', (x, y, z), [(r * 0.84, 0), (r, h * 0.5), (r * 0.84, h)], 8, cap0=False)
    for t in (0.16, 0.84):
        rr = r * (0.84 + 0.16 * math.sin(math.pi * t)) + 0.04
        lathe('metal', (x, y, z), [(rr, h * t - 0.08), (rr, h * t + 0.08)], 8, False, False)


def crate(x, y, z, s=(1.7, 1.5, 1.4), yaw=0.0):
    box('deski', (x, y, z + s[2] / 2), s, (0, 0, yaw), bottom=False)
    c, si = math.cos(yaw), math.sin(yaw)
    for k in (-1, 1):   # corner battens (vertical only, no crossing boards)
        dx, dy = k * (s[0] / 2 - 0.12), -(s[1] / 2 + 0.04)
        box('belki', (x + dx * c - dy * si, y + dx * si + dy * c, z + s[2] / 2), (0.2, 0.1, s[2]), (0, 0, yaw),
            bottom=False)


def flame_drop(c, r, h, m, lean=(0.0, 0.0), u=6, v=4):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for q in bm.verts:
        x, y, z = q.co
        t = (z + 1.0) / 2.0
        k = 1.0 - 0.72 * max(0.0, z) ** 1.3
        q.co = Vector((c[0] + x * r * k + lean[0] * t * t, c[1] + y * r * k + lean[1] * t * t, c[2] + t * h))
    put_bm(m, bm)


def fire_basket(x, y, z0=0.0, h=4.0, rng=None, s=1.0):
    """Iron fire basket on three legs over a stone base, low fire (embers + 4 tongues, Neon)."""
    rng = rng or random.Random(int(x * 13 + y * 7))
    FIRES.append(Vector((x, y, z0 + h + 0.6 * s)))
    lathe('kamien_ciemny', (x, y, z0), [(1.05 * s, -0.3), (1.05 * s, 0.25), (0.8 * s, 0.4)], 6, cap0=False)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        tube('metal', (x + math.cos(a) * 0.95 * s, y + math.sin(a) * 0.95 * s, z0 + 0.3),
             (x + math.cos(a) * 0.45 * s, y + math.sin(a) * 0.45 * s, z0 + h - 1.2 * s), 0.1, 4)
    lathe('metal', (x, y, z0 + h - 1.35 * s), [(0.45 * s, 0), (1.35 * s, 1.0 * s), (1.55 * s, 1.35 * s)], 8,
          cap0=True, cap1=False)
    for k in range(8):   # basket staves (vertical only)
        a = 2 * math.pi * (k + 0.5) / 8
        tube('metal', (x + math.cos(a) * 1.4 * s, y + math.sin(a) * 1.4 * s, z0 + h - 0.4 * s),
             (x + math.cos(a) * 1.62 * s, y + math.sin(a) * 1.62 * s, z0 + h + 0.25 * s), 0.06, 3, caps=False)
    lathe('zar_ciemny', (x, y, z0 + h - 0.15 * s), [(1.35 * s, 0), (1.15 * s, 0.22 * s), (0.5 * s, 0.38 * s),
                                                    (0.0, 0.42 * s)], 8, cap0=True, cap1=False)
    for k, (d, hh, rr_) in enumerate(((0.0, 1.3, 0.55), (0.62, 0.85, 0.38), (0.6, 0.75, 0.36), (0.66, 0.65, 0.3))):
        a = 2 * math.pi * k / 3 + 0.5 + rng.uniform(-0.3, 0.3)
        flame_drop((x + math.cos(a) * d * s, y + math.sin(a) * d * s, z0 + h + 0.05 * s), rr_ * s, hh * s,
                   'ogien', (math.cos(a) * 0.12 + jit(rng, 0.08), math.sin(a) * 0.12 + jit(rng, 0.08)))


def lantern_box(c, s=1.0):
    """Iron lantern with a Neon core and a pyramid cap, standing (its foot plate at c - 0.45 s)."""
    x, y, z = c
    box('okna', (x, y, z), (0.5 * s, 0.5 * s, 0.7 * s))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        tube('metal', (x + 0.33 * s * math.cos(a), y + 0.33 * s * math.sin(a), z - 0.42 * s),
             (x + 0.33 * s * math.cos(a), y + 0.33 * s * math.sin(a), z + 0.42 * s), 0.045, 3, caps=False)
    box('metal', (x, y, z - 0.45 * s), (0.7 * s, 0.7 * s, 0.1 * s))
    lathe('metal', (x, y, z + 0.4 * s), [(0.5 * s, 0), (0.0, 0.42 * s)], 4, cap0=True, cap1=False, a0=math.pi / 4)
    FIRES.append(Vector((x, y, z)))


def bracket_lantern(F, a, z, reach=1.1):
    """Lantern STANDING on a two-armed iron wall bracket (horizontal arm + diagonal strut under it)."""
    p_end = F.pt(a, z, reach)
    beam('metal', F.pt(a, z, 0.15), p_end, 0.13, 0.13, up=(0, 0, 1))
    beam('metal', F.pt(a, z - 1.0, 0.15), F.pt(a, z, reach - 0.2), 0.1, 0.1, up=tuple(F.u))
    box('metal', tuple(F.pt(a, z - 0.3, 0.12)), (0.3, 0.3, 1.5) if abs(F.n.y) > 0.5 else (0.3, 0.3, 1.5))
    lantern_box(p_end + Vector((0, 0, 0.55)))


def shelf_lantern(F, a, z):
    """Lantern standing on a stepped stone shelf (two corbel courses) built out of the wall face."""
    F.blk('kamien_jasny', a - 0.45, a + 0.45, z - 1.1, z - 0.55, 0.0, 0.55, sides=True, bottom=True)
    F.blk('kamien_jasny', a - 0.65, a + 0.65, z - 0.55, z, 0.0, 1.15, sides=True, bottom=True)
    lantern_box(F.pt(a, z + 0.5, 0.65), 0.95)


def lamp_post(x, y, h=6.2):
    """Lantern on an iron post over a stone foot (nothing hangs)."""
    bx('kamien_ciemny', x - 0.6, x + 0.6, y - 0.6, y + 0.6, -0.3, 0.7)
    tube('metal', (x, y, 0.7), (x, y, h), 0.14, 6, caps=False, r1=0.1)
    lathe('metal', (x, y, 0.7), [(0.3, 0), (0.24, 0.4), (0.14, 0.7)], 6, cap0=False, cap1=False)
    lathe('metal', (x, y, h - 0.1), [(0.1, 0), (0.45, 0.25), (0.45, 0.35)], 6, cap0=False, cap1=True)
    lantern_box((x, y, h + 0.7), 1.1)


def halberd(p_butt, p_top, side, rng, blade='zelazo'):
    """Shaft + an upward spike + an axe blade on ONE side only (no back hook: nothing reads as a cross).
    side: unit vector of the blade's direction (horizontal), perpendicular to the shaft."""
    a, b = Vector(p_butt), Vector(p_top)
    t = (b - a).normalized()
    tube('drewno', a, b, 0.09, 5, caps=False)
    s = Vector(side) - t * Vector(side).dot(t)
    s.normalize()
    nrm = s.cross(t).normalized()
    spike = [b - t * 0.05 + s * 0.07, b + t * 0.6 + s * 0.1, b + t * 1.3, b + t * 0.6 - s * 0.1, b - t * 0.05 - s * 0.07]
    poly2(blade, spike, nrm, 0.035)
    blade_m = blade
    blade_pts = [b - t * 1.05 + s * 0.08, b - t * 1.25 + s * 0.55, b - t * 0.95 + s * 1.0, b - t * 0.45 + s * 1.08,
             b - t * 0.05 + s * 0.85, b - t * 0.12 + s * 0.08]
    poly2(blade_m, blade_pts, nrm, 0.04)
    tube('metal', b - t * 1.2, b + t * 0.05, 0.12, 5, caps=True)   # socket / langets


def round_shield(c, n, r, m):
    n = Vector(n).normalized()
    rot = n.to_track_quat('Z', 'Y').to_euler()
    lathe(m, c, [(r, 0), (r, 0.14), (0, 0.2)], 10, cap0=False, cap1=False, rot=tuple(rot))
    lathe('metal', Vector(c) + n * 0.02, [(r + 0.06, 0), (r + 0.06, 0.18), (r - 0.14, 0.21)], 10, cap0=False,
          cap1=False, rot=tuple(rot))
    lathe('metal', Vector(c) + n * 0.15, [(0.34, 0), (0.3, 0.14), (0.16, 0.27), (0.0, 0.31)], 8, cap0=False,
          cap1=False, rot=tuple(rot))


def arms_shield(F, a, z, s=1.0):
    """The town arms on face F: a heater shield (navy) with a golden key (ring head, shaft, bit on one side),
    a gold rim. No cross."""
    o = [(-1.1, 1.2), (1.1, 1.2), (1.1, 0.1), (0.75, -0.75), (0.0, -1.35), (-0.75, -0.75), (-1.1, 0.1)]
    P = lambda x, zz, d: F.pt(a + x * s, z + zz * s, d)
    poly('sztandar', [P(x, zz, 0.22) for x, zz in o], F.n)
    for i in range(len(o)):
        p, q = o[i], o[(i + 1) % len(o)]
        poly('zloto', [P(p[0], p[1], 0.0), P(q[0], q[1], 0.0), P(q[0] * 1.0, q[1], 0.26), P(p[0], p[1], 0.26)],
             P((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0.1) - P(0, 0, 0.1))
    # key: ring (8 quads), shaft, a bit with two teeth on the right
    cx, cz, r0, r1 = 0.0, 0.62, 0.22, 0.38
    for k in range(8):
        a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
        poly('zloto', [P(cx + r0 * math.cos(a0), cz + r0 * math.sin(a0), 0.3), P(cx + r1 * math.cos(a0),
                       cz + r1 * math.sin(a0), 0.3), P(cx + r1 * math.cos(a1), cz + r1 * math.sin(a1), 0.3),
                       P(cx + r0 * math.cos(a1), cz + r0 * math.sin(a1), 0.3)], F.n)
    poly('zloto', [P(-0.08, 0.26, 0.3), P(0.08, 0.26, 0.3), P(0.08, -0.95, 0.3), P(-0.08, -0.95, 0.3)], F.n)
    poly('zloto', [P(0.08, -0.95, 0.3), P(0.5, -0.95, 0.3), P(0.5, -0.78, 0.3), P(0.08, -0.78, 0.3)], F.n)
    poly('zloto', [P(0.08, -0.65, 0.3), P(0.38, -0.65, 0.3), P(0.38, -0.5, 0.3), P(0.08, -0.5, 0.3)], F.n)


def bell(c, r=1.15, h=1.9):
    """Alarm bell (bronze, no cross on the crown), a clapper and a plain loop crown; c = mouth centre."""
    x, y, z = c
    lathe('braz', (x, y, z), [(r, 0), (r * 0.95, 0.18), (r * 0.72, 0.5), (r * 0.62, h * 0.75), (r * 0.5, h * 0.95),
                              (0.0, h)], 10, cap0=True, cap1=False)
    lathe('braz', (x, y, z + 0.06), [(r * 1.04, 0), (r * 1.04, 0.16)], 10, cap0=False, cap1=False)
    lathe('metal', (x, y, z - 0.55), [(0.0, 0), (0.24, 0.12), (0.2, 0.42), (0.0, 0.5)], 6, cap0=False, cap1=False)
    tube('metal', (x, y, z - 0.1), (x, y, z + h * 0.6), 0.05, 3, caps=False)
    lathe('metal', (x, y, z + h - 0.02), [(0.22, 0), (0.22, 0.45), (0.0, 0.55)], 6, cap0=False, cap1=False)


def bench(x0, x1, y, rng, helmet=True, yaw_face=-1):
    """Plank bench on two stone blocks; a kettle helmet and a mug on it."""
    for xx in (x0 + 0.5, x1 - 0.5):
        bx('kamien_ciemny', xx - 0.35, xx + 0.35, y - 0.45, y + 0.45, -0.2, 1.4)
    bx('drewno', x0, x1, y - 0.65, y + 0.6, 1.4, 1.72, skip=())
    if helmet:
        hx = x0 + (x1 - x0) * 0.32
        lathe('zelazo', (hx, y, 1.72), [(0.95, 0.0), (0.95, 0.06), (0.55, 0.12), (0.52, 0.45), (0.36, 0.75),
                                        (0.0, 0.85)], 8, cap0=True, cap1=False)
        mx = x0 + (x1 - x0) * 0.72
        lathe('deski_ciemne', (mx, y + 0.1, 1.72), [(0.22, 0), (0.24, 0.55), (0.0, 0.55)], 6, cap0=False,
              cap1=False)


def notice_board(cx, cy, yaw, rng, w=3.6, posts=True, z0=2.6):
    """Wanted board: plank board (on two posts with a small gable roof when free-standing), pinned posters,
    two with a dark sketch, a red seal. yaw rotates round Z; the board faces -Y before rotation."""
    R = Matrix.Rotation(yaw, 4, 'Z')
    T = lambda x, y, z: Matrix.Translation((cx, cy, 0)) @ R @ Vector((x, y, z))
    nrm = (R @ Vector((0, -1, 0, 0))).to_3d()
    h = 2.6
    if posts:
        for s in (-1, 1):
            beam('drewno', T(s * (w / 2 + 0.2), 0, -0.4), T(s * (w / 2 + 0.2), 0, z0 + h + 0.9), 0.36, 0.36)
        for s in (-1, 1):   # little gable roof over the board
            beam('deski_ciemne', T(-w / 2 - 0.7, s * 0.45 - (0.0), z0 + h + 0.75), T(w / 2 + 0.7, s * 0.45, z0 + h + 0.75),
                 1.0, 0.12, up=tuple((R @ Vector((0, -s * 0.5, 1, 0))).to_3d()))
        beam('belki', T(-w / 2 - 0.75, 0, z0 + h + 1.0), T(w / 2 + 0.75, 0, z0 + h + 1.0), 0.22, 0.22)
    beam('deski', T(0, 0.05, z0), T(0, 0.05, z0 + h), w, 0.22, up=tuple(nrm))
    beam('belki', T(-w / 2, -0.02, z0 + h + 0.05), T(w / 2, -0.02, z0 + h + 0.05), 0.2, 0.3, up=tuple(nrm))
    beam('belki', T(-w / 2, -0.02, z0 - 0.05), T(w / 2, -0.02, z0 - 0.05), 0.2, 0.3, up=tuple(nrm))
    sheets = [(-1.15, 1.55, 0.85, 1.1, 0.06, True), (0.0, 1.75, 0.8, 1.05, -0.05, True),
              (1.1, 1.45, 0.85, 1.0, 0.08, False), (-0.6, 0.45, 0.9, 0.7, -0.04, False),
              (0.75, 0.4, 0.75, 0.6, 0.03, False)]
    k_ = w / 3.6
    for (sx, sz, sw, sh, ang, face) in sheets:
        sx, sw = sx * k_, sw * k_
        c, s_ = math.cos(ang), math.sin(ang)
        pts = [(sx + (-sw / 2) * c - (-sh / 2) * s_, sz + (-sw / 2) * s_ + (-sh / 2) * c),
               (sx + (sw / 2) * c - (-sh / 2) * s_, sz + (sw / 2) * s_ + (-sh / 2) * c),
               (sx + (sw / 2) * c - (sh / 2) * s_, sz + (sw / 2) * s_ + (sh / 2) * c),
               (sx + (-sw / 2) * c - (sh / 2) * s_, sz + (-sw / 2) * s_ + (sh / 2) * c)]
        poly('papier', [T(px, -0.1, z0 + pz) for px, pz in pts], nrm)
        if face:   # a dark sketch of a face on the upper half
            fw, fh = sw * 0.5, sh * 0.42
            poly('belki', [T(sx - fw / 2, -0.12, z0 + sz + 0.02), T(sx + fw / 2, -0.12, z0 + sz + 0.02),
                           T(sx + fw / 2, -0.12, z0 + sz + 0.02 + fh), T(sx - fw / 2, -0.12, z0 + sz + 0.02 + fh)],
                 nrm)
            poly('belki', [T(sx - sw * 0.35, -0.12, z0 + sz - 0.3), T(sx + sw * 0.35, -0.12, z0 + sz - 0.3),
                           T(sx + sw * 0.35, -0.12, z0 + sz - 0.22), T(sx - sw * 0.35, -0.12, z0 + sz - 0.22)], nrm)
    poly('tarcza_cz', [T(1.25 * k_, -0.12, z0 + 1.1), T(1.25 * k_ + 0.2, -0.12, z0 + 1.1),
                       T(1.25 * k_ + 0.2, -0.12, z0 + 1.3), T(1.25 * k_, -0.12, z0 + 1.3)], nrm)


def halberd_rack(x0, x1, y, rng, n=4, side=(1, 0, 0), h=8.5, blade='zelazo'):
    """Free-standing rack: two posts, a low slotted rail and a top rail; n halberds (tips at about h) in it."""
    k_ = h / 8.5
    for xx in (x0, x1):
        beam('drewno', (xx, y, -0.2), (xx, y, 5.4 * k_), 0.42, 0.42)
    for zz, ww in ((0.9, 0.5), (5.0 * k_, 0.38)):
        beam('belki', (x0 - 0.3, y, zz), (x1 + 0.3, y, zz), ww, 0.5)
    for k in range(n):
        x = x0 + (x1 - x0) * (k + 0.5) / n + jit(rng, 0.1)
        lean = jit(rng, 0.25)
        halberd((x, y + 0.05, 0.1), (x + lean, y + 0.32, h - 1.3 + jit(rng, 0.2)), side, rng, blade)


def firewood(x, y, n_rows=3, length=2.6, r=0.32):
    """Stacked logs along X (pyramid stack)."""
    for row in range(n_rows):
        cnt = n_rows + 1 - row
        for k in range(cnt):
            yy = y + (k - (cnt - 1) / 2) * 2 * r * 1.02
            zz = r + row * r * 1.75
            tube('drewno', (x - length / 2, yy, zz), (x + length / 2, yy, zz), r, 6, caps=True)


def pennant(p, h=3.2, dirx=1.0):
    """Pole with a navy swallow-tail pennant flying along +X (dirx)."""
    p = Vector(p)
    tube('metal', p, p + Vector((0, 0, h)), 0.07, 4, caps=False)
    lathe('zloto', tuple(p + Vector((0, 0, h))), [(0.0, 0), (0.18, 0.12), (0.0, 0.3)], 6, cap0=False, cap1=False)
    z1, z0 = p.z + h - 0.15, p.z + h - 1.25
    L = 3.0 * dirx
    pts = [(p.x, p.y, z0), (p.x + L * 0.5, p.y + 0.25, z0 + 0.12), (p.x + L, p.y + 0.1, z0 + 0.25),
           (p.x + L * 0.72, p.y + 0.12, (z0 + z1) / 2), (p.x + L, p.y + 0.1, z1 - 0.1), (p.x + L * 0.5, p.y + 0.25, z1),
           (p.x, p.y, z1)]
    poly2('sztandar', pts, (0, 1, 0), 0.025)


def transformed(M, fn, *a, **k):
    """Run a builder, then move everything it added by matrix M (rotation / translation)."""
    before = {m: len(g[0]) for m, g in GEO.items()}
    out = fn(*a, **k)
    for m, g in GEO.items():
        for i in range(before.get(m, 0), len(g[0])):
            g[0][i] = M @ g[0][i]
    return out


def lean_to(x0, x1, y_w, y_e, z_w, z_e, th=0.35, m='dach', ml='dach_listwy', strips=4):
    """Single-slope roof from the wall line (y_w, z_w) down to the eave (y_e, z_e)."""
    sg = 1 if y_e > y_w else -1
    top = [(x0, y_w, z_w), (x1, y_w, z_w), (x1, y_e, z_e), (x0, y_e, z_e)]
    poly(m, top, (0, sg * 0.6, 1))
    poly(m, [(x, y, z - th) for x, y, z in top], (0, -sg * 0.6, -1))
    poly(m, [(x0, y_e, z_e - th), (x1, y_e, z_e - th), (x1, y_e, z_e), (x0, y_e, z_e)], (0, sg, 0))
    for x, s in ((x0, -1), (x1, 1)):
        poly(m, [(x, y_w, z_w - th), (x, y_w, z_w), (x, y_e, z_e), (x, y_e, z_e - th)], (s, 0, 0))
    for j in range(strips):
        t0 = (j + 0.3) / strips
        t1 = t0 + 0.3 / strips
        P = lambda x, t, dz: (x, y_e + (y_w - y_e) * t, z_e + (z_w - z_e) * t + dz)
        poly(ml, [P(x0, t0, 0.07), P(x1, t0, 0.07), P(x1, t1, 0.07), P(x0, t1, 0.07)], (0, sg * 0.6, 1))
        poly(ml, [P(x0, t0, 0.0), P(x1, t0, 0.0), P(x1, t0, 0.07), P(x0, t0, 0.07)], (0, sg, 0))


def plank_wall(F, a0, a1, z0, z1, openings, rng, joints=0.85):
    """Plank-clad wall on face F with rectangular openings [(oa0, oa1, oz0, oz1)] (no overlap in a): plank
    panels around the openings, plank joints (vertical only), posts at the ends and beside every opening,
    sole and top plates."""
    ops = sorted(openings)
    pieces = []
    a = a0
    for (oa0, oa1, oz0, oz1) in ops:
        if oa0 > a:
            pieces.append((a, oa0, z0, z1))
        pieces.append((oa0, oa1, z0, oz0))
        pieces.append((oa0, oa1, oz1, z1))
        a = oa1
    if a < a1:
        pieces.append((a, a1, z0, z1))
    for (pa0, pa1, pz0, pz1) in pieces:
        if pa1 - pa0 < 0.01 or pz1 - pz0 < 0.01:
            continue
        poly('deski', [F.pt(pa0, pz0, 0), F.pt(pa1, pz0, 0), F.pt(pa1, pz1, 0), F.pt(pa0, pz1, 0)], F.n)
        x = pa0 + joints * rng.uniform(0.6, 1.0)
        while x < pa1 - 0.3:
            poly('deski_ciemne', [F.pt(x - 0.05, pz0, 0.02), F.pt(x + 0.05, pz0, 0.02), F.pt(x + 0.05, pz1, 0.02),
                                  F.pt(x - 0.05, pz1, 0.02)], F.n)
            x += joints * rng.uniform(0.8, 1.2)
    F.wood('belki', a0 - 0.25, z0 + 0.25, a1 + 0.25, z0 + 0.25, 0.5, 0.32, rng)
    F.wood('belki', a0 - 0.25, z1 - 0.22, a1 + 0.25, z1 - 0.22, 0.45, 0.32, rng)
    posts = {a0 + 0.2, a1 - 0.2}
    for (oa0, oa1, oz0, oz1) in ops:
        posts |= {oa0 - 0.2, oa1 + 0.2}
    for p in sorted(posts):
        F.wood('belki', p, z0 + 0.5, p, z1 - 0.45, 0.42, 0.26, rng, ends=False)


def corbels(F, a0, a1, z_top, rng, step=1.8):
    """Two-step stone corbels under a projecting gallery."""
    n = max(2, int(round((a1 - a0) / step)))
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        a = min(max(a, a0 + 0.4), a1 - 0.4)
        F.blk('kamien_jasny', a - 0.38, a + 0.38, z_top - 1.0, z_top - 0.45, 0.0, 0.55, top=True, sides=True,
              bottom=True)
        F.blk('kamien', a - 0.42, a + 0.42, z_top - 0.45, z_top, 0.0, 1.05, top=False, sides=True, bottom=True)


def gable_tri(F, a0, a1, z0, apex_a, apex_z, posts, win, lit, rng):
    """Half-timbered gable triangle on face F (base a0..a1 at z0, apex): plaster, two posts (never one in the
    middle), a window between them with two mullions; no collar beam crossing the posts."""
    poly('tynk', [F.pt(a0, z0, 0), F.pt(a1, z0, 0), F.pt(apex_a, apex_z, 0)], F.n)
    F.wood('belki', a0 - 0.2, z0 + 0.22, a1 + 0.2, z0 + 0.22, 0.45, 0.34, rng)

    def roof_z(a):
        if a <= apex_a:
            return z0 + (apex_z - z0) * (a - a0) / (apex_a - a0)
        return z0 + (apex_z - z0) * (a1 - a) / (a1 - apex_a)
    for p in posts:
        F.wood('belki', p, z0 + 0.45, p, roof_z(p) - 0.2, 0.42, 0.28, rng, ends=False)
    # barge boards along the rafters
    F.wood('belki', a0 - 0.1, z0 + 0.1, apex_a, apex_z - 0.1, 0.42, 0.3, rng, ends=True)
    F.wood('belki', apex_a, apex_z - 0.1, a1 + 0.1, z0 + 0.1, 0.42, 0.3, rng, ends=True)
    if win:
        wa0, wa1, wz0, wz1 = win
        F.wood('belki', wa0 - 0.2, wz0 - 0.15, wa1 + 0.2, wz0 - 0.15, 0.3, 0.24, rng, ends=False)
        F.wood('belki', wa0 - 0.2, wz1 + 0.15, wa1 + 0.2, wz1 + 0.15, 0.3, 0.24, rng, ends=False)
        timber_window(F, wa0, wa1, wz0, wz1, lit, rng, shutters=False)


# ================================================================================================ v1
def build_v1(rng):
    XA, XB, YF, YB = -8.6, 3.0, -1.5, 6.7        # stone ground floor
    UXA, UYF = -9.4, -2.3                         # jettied upper floor (front and left)
    GZ, UZ = 9.4, 16.4                            # ground-floor top, upper-floor top
    TX0, TX1, TY0, TY1, TZ = 3.0, 9.2, -3.2, 3.0, 23.0   # tower
    RZ, RYF, RYB = 24.0, -3.6, 8.0                # roof ridge, eaves
    ZE = 14.85
    # ---------------- ground floor (stone)
    bx('fuga', XA, XB, YF, YB, -0.5, GZ, skip=('-z', '+z'))
    Ff = Face((XA, YF, 0), (1, 0, 0), (0, -1, 0))
    holes = [stone_window(Ff, 2.2, 3.0, 2.4, 3.2, False), stone_window(Ff, 9.0, 3.0, 2.4, 3.2, True)]
    ashlar(Ff, lambda za, zb: (0.0, XB - XA), -0.5, GZ - 0.3, rng, holes, quoins=(True, False))
    streaks(Ff, 1.4, 3.0, 2.6, rng, 2)
    streaks(Ff, 8.2, 9.8, 2.6, rng, 2)
    round_shield(Ff.pt(5.5, 7.6, 0.25), (0, -1, 0), 0.85, 'tarcza_nieb')
    round_shield(Ff.pt(7.4, 7.45, 0.25), (0, -1, 0), 0.85, 'tarcza_cz')
    Fl = Face((XA, YB, 0), (0, -1, 0), (-1, 0, 0))
    holes = [stone_window(Fl, 2.0, 3.0, 2.2, 3.2, True)]
    ashlar(Fl, lambda za, zb: (0.0, YB - YF), -0.5, GZ - 0.3, rng, holes, quoins=(True, True))
    streaks(Fl, 1.2, 2.8, 2.6, rng, 2)
    Fb = Face((XB, YB, 0), (-1, 0, 0), (0, 1, 0))
    holes = [stone_window(Fb, 7.0, 3.0, 2.2, 3.0, False)]
    ashlar(Fb, lambda za, zb: (0.0, XB - XA), -0.5, GZ - 0.3, rng, holes, quoins=(False, True), size=(3.8, 1.9))
    Fr = Face((XB, TY1, 0), (0, 1, 0), (1, 0, 0))
    ashlar(Fr, lambda za, zb: (0.0, YB - TY1), -0.5, GZ - 0.3, rng, (), quoins=(False, True))
    # jetty: soffit, joist ends, corner braces
    poly('deski_ciemne', [(UXA, UYF, GZ), (XB, UYF, GZ), (XB, YF, GZ), (UXA, YF, GZ)], (0, 0, -1))
    poly('deski_ciemne', [(UXA, YF, GZ), (XA, YF, GZ), (XA, YB, GZ), (UXA, YB, GZ)], (0, 0, -1))
    x = UXA + 0.5
    while x < XB - 0.3:
        bx('belki', x - 0.22, x + 0.22, UYF - 0.12, YF, GZ - 0.55, GZ, skip=('+z', '+y'))
        x += 1.25
    y = YB - 0.5
    while y > YF + 0.3:
        bx('belki', UXA - 0.12, XA, y - 0.22, y + 0.22, GZ - 0.55, GZ, skip=('+z', '+x'))
        y -= 1.3
    for xx in (XA + 0.5, XB - 0.5):
        beam('belki', (xx, YF - 0.05, GZ - 2.2), (xx, UYF + 0.1, GZ - 0.3), 0.36, 0.36, up=(1, 0, 0))
    for yy in (YF + 0.5, YB - 0.5):
        beam('belki', (XA - 0.05, yy, GZ - 2.2), (UXA + 0.1, yy, GZ - 0.3), 0.36, 0.36, up=(0, 1, 0))
    # ---------------- upper floor (half-timbered)
    Uf = Face((UXA, UYF, 0), (1, 0, 0), (0, -1, 0))
    timber_wall(Uf, 0.0, XB - UXA, GZ, UZ, [0.0, 1.5, 3.7, 5.1, 7.3, 8.7, 10.9, 12.4], {1, 3, 5},
                {0: '/', 6: '\\'}, rng, sill=11.0, head=14.6, lit={1, 3})
    Ul = Face((UXA, YB, 0), (0, -1, 0), (-1, 0, 0))
    timber_wall(Ul, 0.0, YB - UYF, GZ, UZ, [0.0, 1.6, 3.6, 5.4, 7.4, 9.0], {2}, {0: '/', 4: '\\'}, rng,
                sill=11.0, head=14.6, lit={2})
    Ub = Face((XB, YB, 0), (-1, 0, 0), (0, 1, 0))
    timber_wall(Ub, 0.0, XB - UXA, GZ, UZ, [0.0, 1.6, 3.8, 5.4, 7.0, 8.6, 10.8, 12.4], {1, 5}, {0: '/', 6: '\\'},
                rng, sill=11.0, head=14.6, lit={5})
    Ur = Face((XB, TY1, 0), (0, 1, 0), (1, 0, 0))
    timber_wall(Ur, 0.0, YB - TY1, GZ, UZ, [0.0, YB - TY1], set(), {0: '/'}, rng, sill=11.0, head=14.6)
    # gables (x = UXA left, x = XB right above the tower's reach)
    ym = (RYF + RYB) / 2
    apex = RZ - 0.45
    Gl = Face((UXA, YB, 0), (0, -1, 0), (-1, 0, 0))
    gable_tri(Gl, 0.0, YB - UYF, UZ, YB - ym, apex, [YB - ym - 1.3, YB - ym + 1.3],
              (YB - ym - 0.85, YB - ym + 0.85, 18.0, 20.0), True, rng)
    zc = UZ + (apex - UZ) * (YB - TY1) / (YB - ym)
    poly('tynk', [(XB, TY1, UZ), (XB, YB, UZ), (XB, TY1, zc)], (1, 0, 0))
    # roof
    rz = gable_roof(UXA - 0.6, XB, RYF, RYB, ZE, RZ, rng, sag=0.4, strips=7, segs=3)
    bx('kamien', -7.3, -5.7, 3.9, 5.3, 18.0, 26.4)
    for zz in (21.5, 24.0):
        bx('fuga', -7.34, -5.66, 3.86, 5.34, zz - 0.07, zz + 0.07, skip=('-z', '+z'))
    bx('kamien_jasny', -7.55, -5.45, 3.65, 5.55, 26.4, 26.85, skip=())
    bx('smuga', -7.1, -5.9, 4.1, 5.1, 26.86, 26.9, skip=('-z', '-x', '+x', '-y', '+y'))
    # ---------------- tower
    bx('fuga', TX0, TX1, TY0, TY1, -0.5, TZ, skip=('-z', '+z'))
    W = TX1 - TX0
    Tf = Face((TX0, TY0, 0), (1, 0, 0), (0, -1, 0))
    holes = [door(Tf, W / 2, 3.2, 6.0, studs=True), (W / 2 - 1.4, W / 2 + 1.4, 9.0, 12.0),
             slit(Tf, W / 2, 13.4, 2.2, True), slit(Tf, W / 2, 18.4, 2.0, False)]
    ashlar(Tf, lambda za, zb: (0.0, W), -0.5, TZ - 0.4, rng, holes, quoins=(True, True))
    arms_shield(Tf, W / 2, 10.4, 1.05)
    Tr = Face((TX1, TY0, 0), (0, 1, 0), (1, 0, 0))
    holes = [slit(Tr, W / 2, 4.6, 2.0, False), slit(Tr, W / 2, 11.6, 2.2, True), slit(Tr, W / 2, 18.0, 2.0, False)]
    ashlar(Tr, lambda za, zb: (0.0, TY1 - TY0), -0.5, TZ - 0.4, rng, holes, quoins=(True, True))
    streaks(Tr, 1.0, 5.0, 22.4, rng, 3)
    Tb = Face((TX1, TY1, 0), (-1, 0, 0), (0, 1, 0))
    holes = [slit(Tb, W / 2, 12.4, 2.2, False)]
    ashlar(Tb, lambda za, zb: (0.0, W), -0.5, TZ - 0.4, rng, holes, quoins=(True, True), size=(3.8, 1.9))
    Tl = Face((TX0, TY1, 0), (0, -1, 0), (-1, 0, 0))

    def tl_ext(za, zb):
        if zb < GZ + 0.2:
            return (TY1 - YF + 0.1, TY1 - TY0)
        if za < UZ + 0.3:
            return (TY1 - UYF + 0.1, TY1 - TY0)
        y_r = RYF + (za - ZE) * (ym - RYF) / (RZ - ZE)
        return (max(0.0, TY1 - y_r - 0.3), TY1 - TY0)
    ashlar(Tl, tl_ext, -0.5, TZ - 0.4, rng, (), quoins=(True, False))
    bx('kamien_jasny', TX0 - 0.3, TX1 + 0.3, TY0 - 0.3, TY1 + 0.3, TZ - 0.4, TZ + 0.15)
    # belfry
    BZ, PZ = TZ + 0.15, TZ + 6.2
    poly('deski', [(TX0 + 0.2, TY0 + 0.2, BZ + 0.05), (TX1 - 0.2, TY0 + 0.2, BZ + 0.05),
                   (TX1 - 0.2, TY1 - 0.2, BZ + 0.05), (TX0 + 0.2, TY1 - 0.2, BZ + 0.05)], (0, 0, 1))
    P = [(TX0 + 0.4, TY0 + 0.4), (TX1 - 0.4, TY0 + 0.4), (TX1 - 0.4, TY1 - 0.4), (TX0 + 0.4, TY1 - 0.4)]
    for (px, py) in P:
        beam('belki', (px + jit(rng, 0.04), py, BZ), (px + jit(rng, 0.06), py + jit(rng, 0.06), PZ), 0.62, 0.62)
    for i in range(4):
        (ax, ay), (bx_, by) = P[i], P[(i + 1) % 4]
        beam('belki', (ax, ay, PZ - 0.2), (bx_, by, PZ - 0.2), 0.55, 0.6, up=(0, 0, 1))
        # breastwork: a plank board between the posts and a cap rail
        d = Vector((bx_ - ax, by - ay, 0)).normalized()
        out = Vector((d.y, -d.x, 0))
        a0 = Vector((ax, ay, 0)) + d * 0.3 + out * 0.12
        b0 = Vector((bx_, by, 0)) - d * 0.3 + out * 0.12
        beam('deski', a0 + Vector((0, 0, BZ + 0.85)), b0 + Vector((0, 0, BZ + 0.85)), 0.18, 1.7, up=(0, 0, 1))
        beam('belki', a0 + Vector((0, 0, BZ + 1.8)), b0 + Vector((0, 0, BZ + 1.8)), 0.4, 0.25, up=(0, 0, 1))
        for k in range(1, 5):   # plank joints, outside
            q = a0 + (b0 - a0) * k / 5 + out * 0.1
            beam('deski_ciemne', q + Vector((0, 0, BZ + 0.05)), q + Vector((0, 0, BZ + 1.65)), 0.08, 0.04,
                 up=tuple(out), ends=False)
        # knee braces under the plate (one from each post: an arch-like opening, no X)
        L = (Vector((bx_, by, 0)) - Vector((ax, ay, 0))).length
        for s, base in ((1, Vector((ax, ay, 0))), (-1, Vector((bx_, by, 0)))):
            beam('belki', base + d * s * 0.3 + Vector((0, 0, PZ - 1.9)), base + d * s * 1.45 + Vector((0, 0, PZ - 0.45)),
                 0.34, 0.4, up=tuple(out))
    # bell on a headstock spanning left to right
    hy = (TY0 + TY1) / 2
    beam('belki', (TX0 + 0.4, hy, PZ - 0.85), (TX1 - 0.4, hy, PZ - 0.85), 0.55, 0.6)
    bell(((TX0 + TX1) / 2, hy, PZ - 1.15 - 2.0 - 0.55 + 0.02), 1.15, 2.0)
    lantern_box((TX0 + 0.95, TY0 + 0.75, BZ + 2.5), 0.9)
    pyramid_roof((TX0 + TX1) / 2, hy, W / 2 + 0.85, (TY1 - TY0) / 2 + 0.85, PZ + 0.15, PZ + 8.8, flare=0.18,
                 strips=6)
    pennant(((TX0 + TX1) / 2, hy, PZ + 8.6), 3.0, 1.0)
    # ---------------- props
    lamp_post(1.9, -4.7)
    bench(-0.9, 2.1, YF - 0.75, rng)
    notice_board(-7.7, -6.4, -0.35, rng, 3.0)
    fire_basket(8.4, -6.4, 0.0, 3.8, rng, 0.9)
    halberd_rack(-5.6, -3.4, YF - 2.0, rng, 3, (-1, 0, 0))
    firewood(5.6, 5.4, 3, 3.0)
    barrel(8.3, 4.2, 0.0)
    barrel(8.4, 6.1, 0.0, 1.7, 0.7)
    crate(6.0, 7.3, 0.0, (1.8, 1.3, 1.3), 0.15)
    GUARDS.extend([(5.2, -5.3, 0.0, 0.2), (-0.6, -4.9, 0.0, -0.3)])
    return dict(tower_top=PZ + 8.8 + 3.0)


# ================================================================================================ v2
def build_v2(rng):
    TX0, TX1, TY0, TY1, TZ = -8.4, 0.2, -2.6, 6.0, 19.0     # tower house
    HP = 1.0                                                # gallery projection
    GX0, GX1, GY0, GY1, GZ1 = TX0 - HP, TX1 + HP, TY0 - HP, TY1 + HP, TZ + 6.0
    V3 = VER >= 3
    AX0, AX1, AY0, AY1, AZ = TX1, 9.3, -1.0, 6.4, 8.0       # guard room
    if V3:   # v3: the guard room comes 1.6 closer to the street and is 1.5 taller (no longer a booth)
        AY0, AZ = -2.6, 9.5
    W, D = TX1 - TX0, TY1 - TY0
    # ---------------- tower house (stone)
    bx('fuga', TX0, TX1, TY0, TY1, -0.5, TZ, skip=('-z', '+z'))
    Tf = Face((TX0, TY0, 0), (1, 0, 0), (0, -1, 0))
    dc = W / 2
    holes = [door(Tf, dc, 3.4, 6.4, studs=True), (dc - 1.5, dc + 1.5, 9.0, 11.6),
             stone_window(Tf, dc, 12.6, 2.0, 2.6, True), slit(Tf, 1.6, 12.6, 2.0, False), slit(Tf, W - 1.6, 12.6, 2.0, True)]
    ashlar(Tf, lambda za, zb: (0.0, W), -0.5, TZ, rng, holes, quoins=(True, True))
    arms_shield(Tf, dc, 10.3, 1.0)
    round_shield(Tf.pt(1.5, 4.9, 0.25), (0, -1, 0), 0.9, 'tarcza_nieb')
    round_shield(Tf.pt(W - 1.2, 4.4, 0.25), (0, -1, 0), 0.85, 'tarcza_cz')
    if V3:
        shelf_lantern(Tf, W - 2.3, 6.6)
        streaks(Tf, 0.4, dc - 2.6, 16.8, rng, 2)      # streaks keep off the arms window
        streaks(Tf, dc + 2.0, W - 0.6, 16.8, rng, 2)
        streaks(Tf, 0.4, 2.4, 8.6, rng, 2)
    else:
        bracket_lantern(Tf, W - 2.4, 7.0, 1.0)
        streaks(Tf, 0.6, W - 0.6, 16.8, rng, 4)
    Tl = Face((TX0, TY1, 0), (0, -1, 0), (-1, 0, 0))
    holes = [slit(Tl, D * 0.35, 5.0, 2.0, False), stone_window(Tl, D * 0.55, 12.4, 1.8, 2.6, False)]
    ashlar(Tl, lambda za, zb: (0.0, D), -0.5, TZ, rng, holes, quoins=(True, True))
    streaks(Tl, 0.6, D - 0.6, 16.8, rng, 3)
    Tb = Face((TX1, TY1, 0), (-1, 0, 0), (0, 1, 0))
    holes = [slit(Tb, W * 0.5, 11.0, 2.2, True)]
    ashlar(Tb, lambda za, zb: (0.0, W), -0.5, TZ, rng, holes, quoins=(True, True), size=(3.8, 1.9))
    Tr = Face((TX1, TY0, 0), (0, 1, 0), (1, 0, 0))
    holes = [slit(Tr, D * 0.55, 12.0, 2.2, True)]
    ashlar(Tr, lambda za, zb: (0.0, D) if za > AZ + 0.4 else (0.0, AY0 - TY0 + 0.1), -0.5, TZ, rng, holes,
           quoins=(True, True))
    # corbels and the watch gallery (hoarding)
    corbels(Tf, 0.0, W, TZ, rng)
    corbels(Tl, 0.0, D, TZ, rng)
    corbels(Tb, 0.0, W, TZ, rng)
    corbels(Tr, 0.0, D, TZ, rng)
    bx('deski_ciemne', GX0, GX1, GY0, GY1, TZ - 0.05, TZ + 0.4, skip=('+z',))
    Gf = Face((GX0, GY0, 0), (1, 0, 0), (0, -1, 0))
    GW, GD = GX1 - GX0, GY1 - GY0
    bay = (GW / 2 - 2.2, GW / 2 + 2.2, TZ + 1.5, GZ1 - 0.7)
    w1 = (0.9, 2.2, TZ + 2.2, TZ + 4.2)
    w2 = (GW - 2.2, GW - 0.9, TZ + 2.2, TZ + 4.2)
    plank_wall(Gf, 0.0, GW, TZ + 0.4, GZ1, [bay, w1, w2], rng)
    timber_window(Gf, *w1, True, rng, shutters=False)
    timber_window(Gf, *w2, False, rng, shutters=False)
    # the open bell bay: an alcove with plank sides, back, ceiling
    ya, yb = GY0, GY0 + 2.8
    xa, xb = GX0 + bay[0], GX0 + bay[1]
    poly('deski_ciemne', [(xa, yb, TZ + 0.4), (xb, yb, TZ + 0.4), (xb, yb, GZ1 - 0.7), (xa, yb, GZ1 - 0.7)], (0, -1, 0))
    poly('deski_ciemne', [(xa, ya, TZ + 0.4), (xa, yb, TZ + 0.4), (xa, yb, GZ1 - 0.7), (xa, ya, GZ1 - 0.7)], (1, 0, 0))
    poly('deski_ciemne', [(xb, ya, TZ + 0.4), (xb, yb, TZ + 0.4), (xb, yb, GZ1 - 0.7), (xb, ya, GZ1 - 0.7)], (-1, 0, 0))
    poly('deski_ciemne', [(xa, ya, GZ1 - 0.7), (xb, ya, GZ1 - 0.7), (xb, yb, GZ1 - 0.7), (xa, yb, GZ1 - 0.7)], (0, 0, -1))
    poly('deski', [(xa, ya, bay[2]), (xb, ya, bay[2]), (xb, yb, bay[2]), (xa, yb, bay[2])], (0, 0, 1))
    beam('belki', (xa - 0.2, ya + 0.05, bay[2]), (xb + 0.2, ya + 0.05, bay[2]), 0.45, 0.3, up=(0, 0, 1))
    for s, xx in ((1, xa), (-1, xb)):   # knee braces in the bay's top corners
        beam('belki', (xx + s * 0.1, ya + 0.15, GZ1 - 2.2), (xx + s * 1.2, ya + 0.15, GZ1 - 0.75), 0.34, 0.35,
             up=(0, -1, 0))
    bcx, bcy = (xa + xb) / 2, (ya + yb) / 2 + 0.2
    beam('belki', (xa, bcy, GZ1 - 1.05), (xb, bcy, GZ1 - 1.05), 0.55, 0.6)
    bell((bcx, bcy, GZ1 - 1.35 - 2.0 - 0.55 + 0.02), 1.1, 2.0)
    lantern_box((xa + 0.6, ya + 0.9, bay[2] + 0.5), 0.85)
    Gl = Face((GX0, GY1, 0), (0, -1, 0), (-1, 0, 0))
    o1 = (2.2, 3.6, TZ + 2.2, TZ + 4.2)
    o2 = (GD - 3.8, GD - 2.4, TZ + 2.2, TZ + 4.2)
    plank_wall(Gl, 0.0, GD, TZ + 0.4, GZ1, [o1, o2], rng)
    timber_window(Gl, *o1, False, rng, shutters=False)
    timber_window(Gl, *o2, True, rng, shutters=False)
    Gb = Face((GX1, GY1, 0), (-1, 0, 0), (0, 1, 0))
    o1 = (2.4, 3.8, TZ + 2.2, TZ + 4.2)
    o2 = (GW - 3.8, GW - 2.4, TZ + 2.2, TZ + 4.2)
    plank_wall(Gb, 0.0, GW, TZ + 0.4, GZ1, [o1, o2], rng)
    timber_window(Gb, *o1, True, rng, shutters=False)
    timber_window(Gb, *o2, False, rng, shutters=False)
    Gr = Face((GX1, GY0, 0), (0, 1, 0), (1, 0, 0))
    o1 = (GD / 2 - 0.7, GD / 2 + 0.7, TZ + 2.2, TZ + 4.2)
    plank_wall(Gr, 0.0, GD, TZ + 0.4, GZ1, [o1], rng)
    timber_window(Gr, *o1, True, rng, shutters=False)
    pyramid_roof((GX0 + GX1) / 2, (GY0 + GY1) / 2, GW / 2 + 0.6, GD / 2 + 0.6, GZ1 - 0.1, GZ1 + 11.0, flare=0.2,
                 strips=7)
    pennant(((GX0 + GX1) / 2, (GY0 + GY1) / 2, GZ1 + 10.8), 3.0, 1.0)
    # ---------------- guard room (stone, gable to the street)
    bx('fuga', AX0, AX1, AY0, AY1, -0.5, AZ, skip=('-z', '+z', '-x'))
    AW, AD = AX1 - AX0, AY1 - AY0
    Af = Face((AX0, AY0, 0), (1, 0, 0), (0, -1, 0))
    holes = [stone_window(Af, 1.7, 3.0, 2.0, 3.0, True), stone_window(Af, AW - 1.7, 3.0, 2.0, 3.0, True)]
    ashlar(Af, lambda za, zb: (0.0, AW), -0.5, AZ, rng, holes, quoins=(False, True))
    if V3:   # damp streaks down from the porch's wall plate
        streaks(Af, 0.3, AW - 0.3, AZ - 0.3, rng, 5, d=0.36)
        streaks(Af, 0.3, 1.0, 7.4, rng, 1, d=0.36)
        streaks(Af, AW - 1.2, AW - 0.4, 7.4, rng, 1, d=0.36)
    Ar = Face((AX1, AY0, 0), (0, 1, 0), (1, 0, 0))
    holes = [stone_window(Ar, AD / 2, 3.0, 2.0, 3.0, True)]
    ashlar(Ar, lambda za, zb: (0.0, AD), -0.5, AZ, rng, holes, quoins=(True, True))
    streaks(Ar, 1.0, AD - 1.0, 7.6, rng, 3)
    Ab = Face((AX1, AY1, 0), (-1, 0, 0), (0, 1, 0))
    holes = [stone_window(Ab, AW / 2, 3.0, 2.0, 3.0, False)]
    ashlar(Ab, lambda za, zb: (0.0, AW), -0.5, AZ, rng, holes, quoins=(True, False), size=(3.8, 1.9))
    # gables (front lit window, back plain) and the roof, ridge along Y
    ridge_x = (AX0 + AX1) / 2
    RZ2 = 14.6 + (AZ - 8.0)
    apex = RZ2 - 0.5
    gable_tri(Af, 0.0, AW, AZ, AW / 2, apex, [AW / 2 - 1.55, AW / 2 + 1.55], (AW / 2 - 1.1, AW / 2 + 1.1, 9.0 + AZ - 8.0,
              11.4 + AZ - 8.0), True, rng)
    gable_tri(Ab, 0.0, AW, AZ, AW / 2, apex, [AW / 2 - 1.55, AW / 2 + 1.55], (AW / 2 - 1.1, AW / 2 + 1.1, 9.0 + AZ - 8.0,
              11.4 + AZ - 8.0), False, rng)
    # local roof along X, rotated +90 deg: world (x, y) = (-y_l, x_l)
    half = AW / 2 + 0.7
    s_ = (RZ2 - AZ) / (AW / 2)
    ze = AZ + 0.4 - 0.7 * s_
    transformed(Matrix.Rotation(math.pi / 2, 4, 'Z'), gable_roof, AY0 - 0.7, AY1 + 0.5, -(ridge_x + half),
                -(ridge_x - half), ze, RZ2, rng, sag=0.3, m='dach_drugi', ml='dach_drugi_listwy', strips=5, segs=2)
    dz = AZ - 8.0
    bx('kamien', 7.2, 8.4, 3.8, 5.0, 9.5 + dz, 16.0 + dz)
    bx('kamien_jasny', 7.0, 8.6, 3.6, 5.2, 16.0 + dz, 16.4 + dz, skip=())
    bx('smuga', 7.4, 8.2, 4.0, 4.8, 16.41 + dz, 16.45 + dz, skip=('-z', '-x', '+x', '-y', '+y'))
    # ---------------- porch: posts with knee braces, lean-to roof
    PY = AY0 - (3.8 if V3 else 4.2)
    PZ = AZ if not V3 else 9.2   # where the porch roof meets the wall
    PH = 0.9 if V3 else 0.0       # v3: a taller porch so the halberds under it read from the street
    posts = [AX0 + 0.7, (AX0 + AX1) / 2, AX1 - 0.4]
    for px in posts:
        bx('kamien_ciemny', px - 0.45, px + 0.45, PY - 0.45, PY + 0.45, -0.3, 0.45)
        beam('belki', (px, PY, 0.45), (px + jit(rng, 0.06), PY + jit(rng, 0.05), 6.5 + PH), 0.55, 0.55)
        for s in (-1, 1):
            if (px == posts[0] and (s < 0 or V3)) or (px == posts[-1] and s > 0):
                continue   # v3: no brace in the left bay, it would hide the halberd blades
            beam('belki', (px + s * 0.2, PY, 5.0 + PH), (px + s * 1.3, PY, 6.35 + PH), 0.32, 0.38, up=(0, -1, 0))
        beam('belki', (px, PY + 0.2, 6.6 + PH), (px, AY0 - 0.05, PZ - 0.45), 0.36, 0.4, up=(1, 0, 0))   # tie to the wall
    beam('belki', (AX0 + 0.2, PY, 6.75 + PH), (AX1 + 0.1, PY, 6.75 + PH), 0.55, 0.6)
    lean_to(AX0 + 0.05, AX1 + 0.5, AY0, PY - 0.8, PZ, 6.75 + PH, strips=4)
    beam('belki', (AX0 + 0.1, AY0 - 0.2, PZ - 0.4), (AX1 + 0.1, AY0 - 0.2, PZ - 0.4), 0.4, 0.4)   # wall plate
    # ---------------- props
    bench(AX1 - 3.6, AX1 - 0.6, AY0 - 0.75, rng)
    transformed(Matrix.Translation((AX0 + AW / 2, AY0 - 0.2, 0)), notice_board, 0.0, 0.0, 0.0, rng, 2.5, False, 2.6)
    if V3:   # the rack stands under the porch roof by the left post, three 7.5-stud halberds blades up
        halberd_rack(AX0 + 1.1, AX0 + 3.0, PY + 1.0, rng, 3, (0.8, 0.6, 0), h=7.2, blade='zelazo')
        bracket_lantern(Af, AW / 2, 6.9, 0.85)   # lantern over the wanted board
        fire_basket(-6.4, -6.4, 0.0, 3.8, rng, 0.9)
        lamp_post(AX1 + 0.4, -7.3)
    else:
        halberd_rack(AX0 + 1.0, AX0 + 3.4, PY + 1.6, rng, 3, (1, 0, 0), h=6.6)
        fire_basket(-6.4, -6.4, 0.0, 3.8, rng, 0.9)
        lamp_post(AX1 + 0.2, -6.9)
    firewood(-4.2, 7.05, 2, 3.4)
    barrel(8.0, 7.3, 0.0, 1.8, 0.75)
    crate(5.4, 7.4, 0.0, (1.8, 1.2, 1.3), -0.1)
    GUARDS.extend([(-1.8, -5.2, 0.0, 0.25), (-9.0 if V3 else 3.0, -7.4 if V3 else -7.0, 0.0, 0.5 if V3 else -0.5)])
    return dict(tower_top=GZ1 + 11.0 + 3.0)


# ================================================================================================ build + export
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)
rng = random.Random(1200 + VER)
INFO = build_v1(rng) if VER == 1 else build_v2(rng)   # v3 = v2 with the R12 critic's fixes (flags in build_v2)

allv = [v for (V, F) in GEO.values() for v in V]
lo = Vector((min(v.x for v in allv), min(v.y for v in allv), min(v.z for v in allv)))
hi = Vector((max(v.x for v in allv), max(v.y for v in allv), max(v.z for v in allv)))
OFF = Vector((0.0, 0.0, 0.0))   # the plot is built centred on (0, 0): pivot = plot middle at the threshold


def make_obj(name, m, vf, col):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v - OFF) for v in vf[0]], [], vf[1])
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


objs = [make_obj('wrt_%s__%s' % (m, RBX[m]), m, vf, col_exp) for m, vf in GEO.items()]
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
size = hi - lo
print('MODEL v%d: tris %d, meshes %d, size x %.1f y %.1f z %.1f (x %.1f..%.1f, y %.1f..%.1f, z %.1f..%.1f)'
      % (VER, tris, len(objs), size.x, size.y, size.z, lo.x, hi.x, lo.y, hi.y, lo.z, hi.z))
for o in sorted(objs, key=lambda o: -len(o.data.polygons)):
    print('  ', o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
if EXPORT:
    for o in bpy.data.objects:
        o.select_set(o in objs)
    out = os.path.join(HERE, 'v%d.glb' % VER)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT', export_lights=False)
    print('GLB', out, os.path.getsize(out))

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
    sc.view_settings.exposure = float(arg('--expo', '0.5'))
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

    # ground: a cobbled street in front (y < -9), packed earth on the plot, grass beyond; gentle rise to the back
    def gh(x, y):
        h = 0.0
        if y > 14:
            h += (y - 14) * 0.12
        if abs(x) > 34:
            h += (abs(x) - 34) * 0.1
        return h + 0.2 * noise.noise(Vector((x * 0.08, y * 0.08, 2.0))) - 0.1

    bmg = bmesh.new()
    S_, NX_, NY_ = 2.0, 100, 70
    grid = {}
    for i in range(NX_ + 1):
        for j in range(NY_ + 1):
            xx, yy = -100 + i * S_, -70 + j * S_
            inside = abs(xx) < 12 and -10 < yy < 10
            grid[i, j] = bmg.verts.new((xx, yy, -0.05 if inside else gh(xx, yy)))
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
    nz.inputs['Scale'].default_value = 0.35
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 0.9
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    ramp_c = nt.nodes.new('ShaderNodeValToRGB')   # cobbles
    ramp_c.color_ramp.elements[0].position = 0.0
    ramp_c.color_ramp.elements[0].color = (*srgb('#4E4B47'), 1)
    ramp_c.color_ramp.elements[1].position = 0.25
    ramp_c.color_ramp.elements[1].color = (*srgb('#7E7B76'), 1)
    nt.links.new(vor.outputs['Distance'], ramp_c.inputs['Fac'])
    ramp_g = nt.nodes.new('ShaderNodeValToRGB')   # grass / earth
    ramp_g.color_ramp.elements[0].position = 0.4
    ramp_g.color_ramp.elements[0].color = (*srgb('#5F5242'), 1)
    ramp_g.color_ramp.elements[1].position = 0.62
    ramp_g.color_ramp.elements[1].color = (*srgb('#557A45'), 1)
    nt.links.new(nz.outputs['Fac'], ramp_g.inputs['Fac'])
    m1 = nt.nodes.new('ShaderNodeMapRange')       # street band y in (-24, -9)
    nt.links.new(sep.outputs['Y'], m1.inputs['Value'])
    m1.inputs['From Min'].default_value = -9.5
    m1.inputs['From Max'].default_value = -8.5
    m1.inputs['To Min'].default_value = 1.0
    m1.inputs['To Max'].default_value = 0.0
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(m1.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(ramp_g.outputs['Color'], mix.inputs[6])
    nt.links.new(ramp_c.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    mesh_from_bm(bmg, tm, 'terrain')

    # neighbour houses (render only) with lit windows, the town wall with the gate tower far behind, pines, peaks
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#6E3B2E', 0.85)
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
        for (xx_, sg) in ((-w / 2, -1), (w / 2, 1)):
            pass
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

    for (x, y, w, d, h, rot, r2) in ((-34, 2, 12, 13, 16, math.pi / 2, False), (34, 3, 12, 14, 17, math.pi / 2, True),
                                     (-36, 24, 13, 12, 15, math.pi / 2, True), (38, 26, 12, 12, 18, math.pi / 2, False),
                                     (-22, -50, 14, 12, 17, 0.0, True), (0, -52, 14, 12, 15, 0.0, False),
                                     (22, -51, 14, 12, 18, 0.0, True), (-44, -50, 13, 12, 16, 0.0, False),
                                     (44, -50, 13, 12, 16, 0.0, False)):
        house(x, y, w, d, h, rot, r2)
    # the town wall far behind (render only), with a gate tower
    wall_m = flat_mat('wall', '#86847F', 0.92, noise_scale=0.35, hex2='#7A7873')
    bmw = bmesh.new()
    rbox(bmw, (0, 48, 8.25), (220, 6, 16.5))
    x = -110
    while x < 110:
        rbox(bmw, (x, 50, 17.5), (1.8, 1.2, 2.2))
        x += 3.0
    rbox(bmw, (30, 48, 15), (16, 12, 30))
    mesh_from_bm(bmw, wall_m, 'wall')
    bmr = bmesh.new()
    bmesh.ops.create_cone(bmr, cap_ends=True, segments=4, radius1=12.5, radius2=0.0, depth=14)
    bmesh.ops.rotate(bmr, verts=bmr.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 4, 3, 'Z'))
    bmesh.ops.translate(bmr, vec=Vector((30, 48, 37)), verts=bmr.verts)
    mesh_from_bm(bmr, flat_mat('troof', '#343B47', 0.85), 'troof')
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(80):
        x, y = rr.uniform(-160, 160), rr.uniform(60, 200)
        b = bmesh.new()
        h = rr.uniform(14, 24)
        z = (y - 50) * 0.22
        for k in range(3):
            ret = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05,
                                        depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, z + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh_from_bm(b, rr.choice(pine_m), 'pine')
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(16):
        a = math.radians(-150 + k * 20 + rr.uniform(-6, 6))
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
    while placed < 1400:
        x, y = rr.uniform(-60, 60), rr.uniform(10, 44)
        if abs(x) < 12 and y < 10.5:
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
    # stand-in guards (5.5 studs) for scale
    skin = flat_mat('skin', '#B99A80')
    coat = flat_mat('coat', '#1E2A44')
    belt = flat_mat('belt', '#3B2A1F')
    for (px, py, pz, yaw) in GUARDS:
        for parts, mm in ((((0, 0, 1.0), (1.5, 0.8, 2.0)), ((0, 0, 2.95), (1.8, 1.0, 1.9)),
                           ((-1.15, 0, 3.0), (0.5, 0.6, 1.8)), ((1.15, 0, 3.0), (0.5, 0.6, 1.8))), coat), \
                         ((((0, 0, 4.4), (1.0, 1.0, 1.0)),), skin), \
                         ((((0, 0, 2.05), (1.85, 1.05, 0.3)), ((0, 0, 5.05), (1.15, 1.15, 0.45))), belt):
            b = bmesh.new()
            for c, s in parts:
                rbox(b, c, s)
            o_ = mesh_from_bm(b, mm, 'npc')
            o_.location, o_.rotation_euler = (px, py, pz), (0, 0, yaw)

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

    # dusk: low warm sun from behind-left, cool sky fill; warm fills at the Neon lights (Roblox bloom stand-in)
    light('SUN', (0, 0, 60), 1.2, (1.0, 0.66, 0.45), rot=(math.radians(78), 0, math.radians(-130)))
    light('SUN', (0, 0, 60), 0.75, (0.55, 0.62, 0.88), rot=(math.radians(40), 0, math.radians(20)))
    for p in FIRES:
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

    if VER == 1:
        SHOTS = {
            '1': dict(loc=(-11.0, -30.0, 6.5), target=(0.0, 0.0, 15.5), lens=17),
            '2': dict(loc=(26.0, 26.0, 15.0), target=(1.0, 2.0, 15.0), lens=17),
            '3': dict(loc=(-2.0, -20.0, 5.0), target=(-1.5, -3.0, 5.0), lens=18),
        }
    elif VER == 3 and '--debug' in argv:
        SHOTS = {
            '1': dict(loc=(-2.0, -16.0, 13.0), target=(-4.0, -2.6, 13.0), lens=35),
            '2': dict(loc=(2.0, -12.0, 5.0), target=(2.0, -5.0, 5.0), lens=24),
        }
    else:
        SHOTS = {
            '1': dict(loc=(17.0, -28.0, 6.5) if VER == 2 else (10.0, -30.0, 6.5), target=(-0.5, 0.0, 15.0), lens=17),
            '2': dict(loc=(27.0, 27.0, 14.0), target=(0.0, 2.0, 14.0), lens=17),
            '3': dict(loc=(10.0, -18.0, 5.5), target=(3.5, -2.0, 4.6), lens=21),
        }
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, 'v%d_%s.png' % (VER, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
