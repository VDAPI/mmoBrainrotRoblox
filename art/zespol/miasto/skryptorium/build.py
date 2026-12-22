"""Skryptorium Klepsydry (miasto.skryptorium, R14): Master Eldwin's scriptorium (forgetting class paths).

Prefab city_scriptorium_01. Plot about 12 x 14 studs centred on (0, 0), front (street) = Blender -Y. Eldwin stands
on a free 4 x 4 spot in front of the entrance, the lectern with the open book stands to his right.
The landmark: a GREAT HOURGLASS on top whose golden sand runs UPWARD (a small cratered pile left below, a glowing
stream rising through the neck, a big inverted mound gathered under the top: more sand above than below).

v1 "Wieza z klepsydra na koronie": a narrow square stone tower (8.6 x 8.6, walls to 17) with a round stair turret
    at the back-left corner (conical slate roof); in the front an open arched arcade into a vaulted room with scroll
    racks and a lantern; above it a half-timbered oriel (wykusz) on stepped stone corbels; a corbelled crown with
    merlons carrying a stone drum and the hourglass in a four-post wooden frame (total about 29.5).
v2 "Osmiokatna wieza z latarnia": an octagonal stone tower with a jettied half-timbered gallery ring, an octagonal
    slate roof that opens into a lantern of eight posts in which the hourglass stands, a small spire on top; in
    front a timber loggia (posts with knee braces, brown lean-to roof) with two scroll racks either side of the door.
v3 = v2 after the critic: hourglass + lantern 25 % bigger, sand clearly rising (funnel below, thick stream, flat-
    bottomed sand with a tip-down mound above), loggia on two corner posts, a deep lit window with a scroll rack
    right of the door, a dormer and a chimney on the roof, darker plinth and more streaks.

Rules (BRIEF R14): no crosses (no X / + battens, windows with two mullions, braces only in corner bays, shelves
without middle uprights, finials are balls), no gallows shapes (lanterns stand on posts, stone shelves or ledges,
nothing hangs from a single arm), 0 lights in the GLB (Neon only), <= 6000 triangles.

Axes: 1 unit = 1 stud, Z up, front = -Y, pivot = middle of the plot at the threshold (z 0). GLB exported Y up.
Meshes `skr_<material>__<RobloxMaterial>` (one mesh per material).

    python3 art/zespol/miasto/skryptorium/build.py --version 1|2|3 [--render 1,2,3] [--samples 24] [--no-glb]
    python3 art/zespol/miasto/skryptorium/build.py --version 1|2|3 --karta     (montage vN_karta.jpg from the renders)

Helpers (Face / ashlar / timber_wall / lathe / lantern ...) copied from art/zespol/miasto/wartownia/build.py.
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


def mat(name, rbx, hexc, rough=0.85, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        p.inputs['Emission Strength'].default_value = strength
    if alpha < 1.0:
        p.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    m.diffuse_color = (*srgb(hexc), 1)
    MATS[name], RBX[name] = m, rbx


# STYL C palette (docs/wyglad/STYL.md); stone old and dirty (warm grey, 3 shades, a darker plinth, streaks)
mat('kamien', 'Slate', '#7E776C', 0.9)
mat('kamien_ciemny', 'Slate', '#6A6359', 0.92)
mat('kamien_ciemny2', 'Slate', '#5F584F', 0.93)
mat('kamien_jasny', 'Slate', '#8C857A', 0.9)       # quoins, window frames, string course
mat('kamien_cokol', 'Slate', '#4A4540' if VER < 3 else '#38342F', 0.95)   # plinth (two lowest courses)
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
# the hourglass: pale blue glass (Glass, semi-transparent), glowing golden sand (Neon), a faint blue magic rim (Neon)
mat('szklo', 'Glass', '#BFE2F0', 0.08, 0, None, 0.0, 0.32)
mat('piasek', 'Neon', '#FFC45A', 0.5, 0, '#FFB43C', 5.5)
mat('szklo_neon', 'Neon', '#9AD6F2', 0.4, 0, '#8CCFF0', 2.2)
mat('skora', 'Leather', '#4A2A22', 0.8)            # book covers (dark leather)
mat('skora2', 'Leather', '#2A3446', 0.8)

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
                pc, p2, pj = (0.2, 0.36, 0.48)
                m = 'kamien_cokol' if course <= 2 else ('kamien_jasny' if corner and course % 2 == 0 else (
                    'kamien_ciemny' if q < pc else ('kamien_ciemny2' if q < p2 else (
                        'kamien_jasny' if q < pj else 'kamien'))))
                d = depth * rng.uniform(0.6, 1.3) + (0.1 if corner else 0.0)
                if course <= 2:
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
                dirty=True, shutters=True):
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
            timber_window(F, b0 + 0.12, b1 - 0.12, sill + 0.18, head - 0.18, i in lit, rng, shutters)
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


# ================================================================================================ scriptorium parts
def arch_core(F, a0, a1, z0, z1, cx, w, spring, seg=8, m='fuga'):
    """Wall core plane on face F (d = 0) from a0..a1, z0..z1 with an arch-shaped opening (cx, width w, springing
    height spring, opening from z 0): left / right / top rectangles, two spandrels, a strip under the threshold."""
    r = w / 2
    P = lambda a, z: F.pt(a, z, 0.0)
    poly(m, [P(a0, z0), P(cx - r, z0), P(cx - r, z1), P(a0, z1)], F.n)
    poly(m, [P(cx + r, z0), P(a1, z0), P(a1, z1), P(cx + r, z1)], F.n)
    poly(m, [P(cx - r, spring + r), P(cx + r, spring + r), P(cx + r, z1), P(cx - r, z1)], F.n)
    if z0 < 0:
        poly(m, [P(cx - r, z0), P(cx + r, z0), P(cx + r, 0.0), P(cx - r, 0.0)], F.n)
    half = seg // 2
    arc = [(cx + r * math.cos(math.pi - math.pi * k / seg), spring + r * math.sin(math.pi - math.pi * k / seg))
           for k in range(seg + 1)]
    poly(m, [P(a, z) for a, z in arc[:half + 1]] + [P(cx - r, spring + r)], F.n)
    poly(m, [P(a, z) for a, z in arc[half:]] + [P(cx + r, spring + r)], F.n)
    return arc


def niche(F, cx, w, spring, D, seg=8):
    """An open arched room D deep behind face F: plank floor, stone side walls, a barrel vault, a dark back wall."""
    r = w / 2
    arc = [(cx + r * math.cos(math.pi - math.pi * k / seg), spring + r * math.sin(math.pi - math.pi * k / seg))
           for k in range(seg + 1)]
    poly('deski_ciemne', [F.pt(cx - r, 0.02, 0.0), F.pt(cx + r, 0.02, 0.0), F.pt(cx + r, 0.02, -D),
                          F.pt(cx - r, 0.02, -D)], (0, 0, 1))
    poly('kamien_ciemny2', [F.pt(cx - r, 0, 0), F.pt(cx - r, 0, -D), F.pt(cx - r, spring, -D),
                            F.pt(cx - r, spring, 0)], F.u)
    poly('kamien_ciemny2', [F.pt(cx + r, 0, 0), F.pt(cx + r, 0, -D), F.pt(cx + r, spring, -D),
                            F.pt(cx + r, spring, 0)], -F.u)
    for i in range(seg):
        p, q = arc[i], arc[i + 1]
        quad = [F.pt(p[0], p[1], 0), F.pt(q[0], q[1], 0), F.pt(q[0], q[1], -D), F.pt(p[0], p[1], -D)]
        poly('kamien_ciemny2', quad, F.pt(cx, spring, -D / 2) - (quad[0] + quad[1]) / 2)
    poly('fuga', [F.pt(cx - r, 0, -D)] + [F.pt(a, z, -D) for a, z in arc] + [F.pt(cx + r, 0, -D)], F.n)


def arch_frame(F, cx, w, spring, ring=0.85, n=9):
    """Jamb stones, voussoirs, threshold step and a second lower step round an open arch."""
    for s in (-1, 1):
        zz, k = 0.0, 0
        while zz < spring - 0.2:
            hh = min(1.2, spring - zz)
            wide = 0.95 if k % 2 == 0 else 0.6
            a0 = cx + s * w / 2
            F.blk('kamien_jasny' if k % 2 == 0 else 'kamien', min(a0, a0 + s * wide), max(a0, a0 + s * wide),
                  zz + 0.04, zz + hh - 0.04, -0.1, 0.38, sides=True)
            zz += hh
            k += 1
    voussoirs(F, cx, w, spring, ring=ring, n=n, depth=0.4)
    F.blk('kamien_jasny', cx - w / 2 - 0.4, cx + w / 2 + 0.4, -0.4, 0.08, -0.6, 0.6, sides=True)
    F.blk('kamien_cokol', cx - w / 2 - 0.9, cx + w / 2 + 0.9, -0.4, -0.18, 0.6, 1.3, sides=True)


def scroll(m_end, p0, p1, r, rng):
    """Rolled scroll: open 5-sided tube, only the end towards the viewer (p1) capped (the back one is hidden)."""
    tube(m_end, p0, p1, r, 5, caps=False)
    p0, p1 = Vector(p0), Vector(p1)
    t = (p1 - p0).normalized()
    Rm = t.to_track_quat('Z', 'Y').to_matrix()
    poly(m_end, [p1 + Rm @ Vector((r * math.cos(2 * math.pi * k / 5), r * math.sin(2 * math.pi * k / 5), 0))
                 for k in range(5)], t)


def rack(F, a0, a1, d0, depth, z0, z1, levels, rng, tall_top=True):
    """Free shelf rack against a wall on face F: two uprights, shelf boards, a plank back, scroll stacks (ends to
    the viewer, a few red / gold seal bands) and rows of upright books. No middle uprights (no grid of crosses)."""
    df = d0 + depth
    poly('deski_ciemne', [F.pt(a0, z0, d0 + 0.03), F.pt(a1, z0, d0 + 0.03), F.pt(a1, z1, d0 + 0.03),
                          F.pt(a0, z1, d0 + 0.03)], F.n)
    for a in (a0, a1):
        F.blk('belki', a - 0.13, a + 0.13, z0, z1 + 0.15, d0, df + 0.05, sides=True)
    zs = [z0 + (z1 - z0) * k / levels for k in range(levels + 1)]
    for k, zz in enumerate(zs):
        F.blk('drewno', a0 + 0.1, a1 - 0.1, zz - 0.08 if k else zz, zz + 0.06, d0, df, sides=False,
              bottom=k > 0)
    for k in range(levels):
        zb, zt = zs[k] + 0.06, zs[k + 1] - 0.08
        a = a0 + 0.22
        kind = k % 2
        while a < a1 - 0.45:
            room = a1 - 0.2 - a
            if kind == 0 and room > 0.95:
                rr_ = 0.16 + jit(rng, 0.015)
                rows = [3, 2] if zt - zb > 0.65 else [3]
                for ri, cnt in enumerate(rows):
                    for j in range(cnt):
                        x = a + rr_ * (1 + 2 * j + ri) * 1.02
                        z = zb + rr_ + ri * rr_ * 1.75
                        stick = rng.uniform(0.05, 0.25)
                        scroll('papier', F.pt(x, z, d0 + 0.15), F.pt(x, z, df + stick), rr_, rng)
                        if rng.random() < 0.22:
                            tube('tarcza_cz' if rng.random() < 0.6 else 'zloto', F.pt(x, z, df + stick - 0.35),
                                 F.pt(x, z, df + stick - 0.22), rr_ + 0.025, 5, caps=False)
                a += rr_ * 6.3 + 0.12
            elif room > 0.5:
                n = min(int(room / 0.26), rng.randint(3, 5))
                for j in range(n):
                    bw = rng.uniform(0.18, 0.26)
                    bh = min(zt - zb - 0.05, rng.uniform(0.55, 0.85))
                    m = rng.choice(('skora', 'skora2', 'drewno', 'tarcza_cz', 'okiennice'))
                    lean = 0.0 if j < n - 1 else 0.12
                    F.blk(m, a, a + bw, zb, zb + bh, d0 + 0.15, df - rng.uniform(0.0, 0.12), sides=True)
                    a += bw + 0.02 + lean
                a += 0.18
            else:
                break
            kind = 1 - kind


def stone_corbel_steps(F, a, z_top, proj, w=0.8):
    """Three stepped stone corbels carrying something that projects `proj` from face F at z_top."""
    F.blk('kamien_jasny', a - w / 2, a + w / 2, z_top - 2.4, z_top - 1.6, 0.0, proj * 0.35, sides=True, bottom=True)
    F.blk('kamien', a - w / 2 - 0.05, a + w / 2 + 0.05, z_top - 1.6, z_top - 0.8, 0.0, proj * 0.68, sides=True,
          bottom=True)
    F.blk('kamien_jasny', a - w / 2 - 0.1, a + w / 2 + 0.1, z_top - 0.8, z_top, 0.0, proj + 0.05, sides=True,
          bottom=True)


def oriel(F, a0, a1, proj, z0, z1, rng, lit=True):
    """Half-timbered oriel (wykusz) on face F: floor on joists, front wall with a window (two mullions, braces only
    in the corner bays), side walls with a narrow window, a lean-to slate roof against the wall. Returns z of the
    roof's top edge."""
    Of = Face(F.pt(a0, 0, proj), F.u, F.n)
    W = a1 - a0
    timber_wall(Of, 0.0, W, z0, z1, [0.0, 1.0, W - 1.0, W], {1}, {0: '/', 2: '\\'}, rng,
                sill=z0 + 1.6, head=z1 - 0.75, lit={1} if lit else set(), shutters=False)
    Ls = Face(F.pt(a0, 0, 0.0), F.n, -F.u)
    Rs = Face(F.pt(a1, 0, proj), -F.n, F.u)
    for S in (Ls, Rs):
        timber_wall(S, 0.0, proj, z0, z1, [0.0, proj], {0}, {}, rng, sill=z0 + 1.6, head=z1 - 0.75,
                    lit={0} if lit else set(), shutters=False)
    # floor slab, joist ends under it
    poly('deski_ciemne', [F.pt(a0 - 0.2, z0, 0), F.pt(a1 + 0.2, z0, 0), F.pt(a1 + 0.2, z0, proj + 0.2),
                          F.pt(a0 - 0.2, z0, proj + 0.2)], (0, 0, -1))
    F.blk('belki', a0 - 0.3, a1 + 0.3, z0 - 0.45, z0 + 0.05, proj - 0.2, proj + 0.3, sides=True, bottom=True)
    a = a0 + 0.6
    while a < a1 - 0.4:
        F.blk('belki', a - 0.18, a + 0.18, z0 - 0.4, z0, 0.0, proj - 0.2, sides=True, bottom=True)
        a += 1.2
    for a in (a0 + 0.55, a1 - 0.55):
        stone_corbel_steps(F, a, z0 - 0.4, proj - 0.1)
    # roof (lean-to against the wall) with plank side triangles
    ov = 0.65
    z_e = z1 - 0.15
    z_w = z1 + (proj + ov) * 0.9
    th = 0.32
    P = lambda a, z, d: F.pt(a, z, d)
    top = [P(a0 - ov, z_w, 0.0), P(a1 + ov, z_w, 0.0), P(a1 + ov, z_e, proj + ov), P(a0 - ov, z_e, proj + ov)]
    up = F.n * 0.75 + Vector((0, 0, 1))
    poly('dach', top, up)
    poly('dach', [v - Vector((0, 0, th)) for v in top], -up)
    poly('dach', [P(a0 - ov, z_e - th, proj + ov), P(a1 + ov, z_e - th, proj + ov), P(a1 + ov, z_e, proj + ov),
                  P(a0 - ov, z_e, proj + ov)], F.n)
    for a, sg in ((a0 - ov, -1), (a1 + ov, 1)):
        poly('dach', [P(a, z_w - th, 0), P(a, z_w, 0), P(a, z_e, proj + ov), P(a, z_e - th, proj + ov)], F.u * sg)
    for j in range(4):
        t0 = (j + 0.3) / 4
        t1 = t0 + 0.3 / 4
        Q = lambda a, t, dz: P(a, z_e + (z_w - z_e) * t + dz, (proj + ov) * (1 - t))
        poly('dach_listwy', [Q(a0 - ov, t0, 0.07), Q(a1 + ov, t0, 0.07), Q(a1 + ov, t1, 0.07), Q(a0 - ov, t1, 0.07)], up)
        poly('dach_listwy', [Q(a0 - ov, t0, 0.0), Q(a1 + ov, t0, 0.0), Q(a1 + ov, t0, 0.07), Q(a0 - ov, t0, 0.07)],
             F.n)
    zs_front = z_e - th + (z_w - z_e) * (ov / (proj + ov))
    for a, sg in ((a0, -1), (a1, 1)):
        poly('deski', [P(a, z1, 0), P(a, z1, proj), P(a, zs_front, proj), P(a, z_w - th, 0)], F.u * sg)
    poly('deski', [P(a0, z1, proj), P(a1, z1, proj), P(a1, zs_front, proj), P(a0, zs_front, proj)], F.n)
    return z_w


def hourglass(cx, cy, z0, s=1.0, discs=True, posts=4, post_r=2.85, seg=10):
    """The great hourglass: glass bulbs (Glass, semi-transparent) between two wooden discs with gold rims, a faint
    blue Neon ring at each end; the sand (golden Neon) runs UPWARD: a small cratered pile left in the lower bulb,
    a thin glowing stream rising through the neck with grains lifting off round it, and a big inverted mound
    gathered against the top of the upper bulb (more sand above than below). Returns the top z."""
    S = lambda v: v * s
    zd = z0
    if discs:
        lathe('belki', (cx, cy, zd), [(S(3.15), 0), (S(3.15), S(0.42)), (S(2.85), S(0.62))], 10, cap0=True,
              cap1=True)
        lathe('zloto', (cx, cy, zd), [(S(3.22), S(0.12)), (S(3.22), S(0.3))], 10, cap0=False, cap1=False)
        zd += S(0.62)
    zg = zd
    prof = [(1.75, 0.0), (2.3, 0.35), (2.5, 0.9), (2.35, 1.6), (1.7, 2.3), (0.95, 2.8), (0.4, 3.2)]
    top = [(r, 6.4 - z) for r, z in reversed(prof[:-1])]
    glass = [(S(r), zg + S(z)) for r, z in prof + top]
    lathe('szklo', (cx, cy, 0), glass, seg, cap0=False, cap1=False)
    lathe('szklo_neon', (cx, cy, 0), [(S(1.85), zg), (S(1.85), zg + S(0.14))], seg, cap0=False, cap1=False)
    lathe('szklo_neon', (cx, cy, 0), [(S(1.85), zg + S(6.26)), (S(1.85), zg + S(6.4))], seg, cap0=False, cap1=False)
    lathe('zloto', (cx, cy, 0), [(S(0.5), zg + S(3.05)), (S(0.55), zg + S(3.2)), (S(0.5), zg + S(3.35))], 8,
          cap0=False, cap1=False)
    # sand: lower pile with a crater (the stream lifts off its middle)
    low = [(1.6, 0.02), (2.2, 0.35), (2.36, 0.85), (2.3, 1.12), (1.3, 0.98), (0.45, 0.78), (0.0, 0.72)]
    lathe('piasek', (cx, cy, 0), [(S(r), zg + S(z)) for r, z in low], seg, cap0=True, cap1=False)
    # sand: upper mound hanging from the top (tip down, towards the neck)
    upm = [(0.0, 3.95), (0.55, 4.12), (1.35, 4.42), (2.12, 4.85), (2.36, 5.45), (2.18, 6.02), (1.62, 6.36)]
    lathe('piasek', (cx, cy, 0), [(S(r), zg + S(z)) for r, z in upm], seg, cap0=False, cap1=True)
    tube('piasek', (cx, cy, zg + S(0.75)), (cx, cy, zg + S(4.0)), S(0.1), 5, caps=False, r1=S(0.07))
    for k in range(9):   # grains lifting off round the stream (lower bulb and neck)
        t = k / 8
        a = k * 2.2
        rr_ = S(0.18 + 0.35 * (1 - t) * (k % 3 != 0))
        c = Vector((cx + rr_ * math.cos(a), cy + rr_ * math.sin(a), zg + S(1.05 + 2.4 * t)))
        g = S(0.09 if k % 2 else 0.12)
        box('piasek', tuple(c), (g, g, g * 1.6), (0.3 * k, 0.5 * k, 0.0))
    zt = zg + S(6.4)
    if discs:
        lathe('belki', (cx, cy, zt), [(S(2.85), 0), (S(3.15), S(0.2)), (S(3.15), S(0.62))], 10, cap0=True,
              cap1=True)
        lathe('zloto', (cx, cy, zt), [(S(3.22), S(0.3)), (S(3.22), S(0.48))], 10, cap0=False, cap1=False)
        zt += S(0.62)
    if posts:
        for k in range(posts):
            a = math.pi / 4 + 2 * math.pi * k / posts
            px, py = cx + S(post_r) * math.cos(a), cy + S(post_r) * math.sin(a)
            L = zt - S(0.62) - (z0 + S(0.62))
            pz = z0 + S(0.62)
            lathe('belki', (px, py, pz), [(S(0.26), 0), (S(0.15), L * 0.2), (S(0.25), L * 0.5),
                                          (S(0.15), L * 0.8), (S(0.26), L)], 6,
                  cap0=False, cap1=False)
            lathe('zloto', (px, py, pz + L * 0.5), [(S(0.27), -S(0.12)), (S(0.27), S(0.12))], 6, cap0=False,
                  cap1=False)
    return zt


def finial(cx, cy, z, s=1.0):
    """Gold knob on a short spike (a ball, never a cross)."""
    lathe('zloto', (cx, cy, z), [(0.35 * s, 0), (0.22 * s, 0.25 * s), (0.42 * s, 0.6 * s), (0.42 * s, 0.75 * s),
                                 (0.2 * s, 1.0 * s), (0.0, 1.55 * s)], 8, cap0=True, cap1=False)


def hourglass_up(cx, cy, z0, s=1.0, seg=10):
    """v3 hourglass, built so that the UPWARD flow reads from far away: the lower bulb is nearly empty, its sand
    a thin funnel (a concave cone, deepest in the middle, at most ~10 % of the sand, a thin skin up the walls); a
    THICK glowing stream (about 0.4 across) rises from the funnel's mouth through the neck; in the upper bulb the
    sand clings to the top with a FLAT underside and a small mound hanging tip-down where the stream hits it.
    No ring round the neck (a vertical stream with a horizontal ring read as a '+'). Returns the top z."""
    S = lambda v: v * s
    zd = z0
    lathe('belki', (cx, cy, zd), [(S(3.15), 0), (S(3.15), S(0.42)), (S(2.85), S(0.62))], 10, cap0=True, cap1=True)
    lathe('zloto', (cx, cy, zd), [(S(3.22), S(0.12)), (S(3.22), S(0.3))], 10, cap0=False, cap1=False)
    zg = zd + S(0.62)
    prof = [(1.75, 0.0), (2.3, 0.35), (2.5, 0.9), (2.35, 1.6), (1.7, 2.3), (0.95, 2.8), (0.42, 3.2)]
    top = [(r, 6.4 - z) for r, z in reversed(prof[:-1])]
    lathe('szklo', (cx, cy, 0), [(S(r), zg + S(z)) for r, z in prof + top], seg, cap0=False, cap1=False)
    lathe('szklo_neon', (cx, cy, 0), [(S(1.85), zg), (S(1.85), zg + S(0.14))], seg, cap0=False, cap1=False)
    lathe('szklo_neon', (cx, cy, 0), [(S(1.85), zg + S(6.26)), (S(1.85), zg + S(6.4))], seg, cap0=False, cap1=False)
    # lower bulb: a thin funnel, the sand drains from its middle into the stream
    low = [(1.68, 0.03), (2.18, 0.33), (2.36, 0.66), (1.75, 0.46), (1.05, 0.26), (0.42, 0.1), (0.0, 0.06)]
    lathe('piasek', (cx, cy, 0), [(S(r), zg + S(z)) for r, z in low], seg, cap0=True, cap1=False)
    # the stream: a flared foot sucked out of the funnel, a thick column through the neck, merging into the mound tip
    lathe('piasek', (cx, cy, 0), [(S(0.5), zg + S(0.1)), (S(0.3), zg + S(0.4)), (S(0.22), zg + S(0.9)),
                                  (S(0.19), zg + S(2.6)), (S(0.2), zg + S(3.6)), (S(0.24), zg + S(3.95))], 6,
          cap0=False, cap1=False)
    # upper bulb: flat underside, mound tip-down in the middle, filling up to the top disc (glass r x 0.95)
    upm = [(0.0, 3.82), (0.3, 3.98), (0.62, 4.28), (0.98, 4.46), (1.93, 4.46), (2.23, 4.8), (2.38, 5.5),
           (2.2, 6.05), (1.66, 6.38)]
    lathe('piasek', (cx, cy, 0), [(S(r), zg + S(z)) for r, z in upm], seg, cap0=False, cap1=True)
    for k in range(6):   # grains lifting off the funnel round the stream, stretched upward
        t = k / 5
        a = k * 2.4 + 0.4
        rr_ = S(0.45 + 0.5 * (1 - t))
        c = Vector((cx + rr_ * math.cos(a), cy + rr_ * math.sin(a), zg + S(0.7 + 1.5 * t)))
        g = S(0.1)
        box('piasek', tuple(c), (g, g, g * 2.6))
    zt = zg + S(6.4)
    lathe('belki', (cx, cy, zt), [(S(2.85), 0), (S(3.15), S(0.2)), (S(3.15), S(0.62))], 10, cap0=True, cap1=True)
    lathe('zloto', (cx, cy, zt), [(S(3.22), S(0.3)), (S(3.22), S(0.48))], 10, cap0=False, cap1=False)
    return zt + S(0.62)


def scroll_window(F, a, z0, w, h, rng):
    """v3 ground-floor window (front-right): a deep stone surround built out of the wall (jambs, sill, lintel with
    a keystone), warm light (Neon) at the back, a low scroll rack in front of it seen as a silhouette (scroll
    pyramids either side, books in the middle; no middle shelf, so nothing crosses the mullions), TWO vertical
    oak mullions in front. Returns the hole for ashlar()."""
    D = 0.95
    poly('okna', [F.pt(a - w / 2, z0, 0.02), F.pt(a + w / 2, z0, 0.02), F.pt(a + w / 2, z0 + h, 0.02),
                  F.pt(a - w / 2, z0 + h, 0.02)], F.n)
    for sg in (-1, 1):   # jambs (two stones each)
        x0 = a + sg * w / 2
        xa, xb = sorted((x0, x0 + sg * 0.42))
        F.blk('kamien_jasny', xa, xb, z0, z0 + h * 0.5, 0.0, D, top=False, sides=True)
        F.blk('kamien', xa - 0.03, xb + 0.03, z0 + h * 0.5, z0 + h, 0.0, D - 0.05, top=False, sides=True)
    F.blk('kamien_jasny', a - w / 2 - 0.55, a + w / 2 + 0.55, z0 - 0.45, z0, 0.0, D + 0.2, sides=True, bottom=True)
    F.blk('kamien', a - w / 2 - 0.5, a + w / 2 + 0.5, z0 + h, z0 + h + 0.6, 0.0, D, sides=True, bottom=True)
    F.blk('kamien_jasny', a - 0.32, a + 0.32, z0 + h - 0.1, z0 + h + 0.75, D, D + 0.12, sides=True, bottom=True)
    # the rack inside: bottom board, scroll pyramids, books
    F.blk('drewno', a - w / 2, a + w / 2, z0, z0 + 0.14, 0.02, 0.62)
    r = 0.17
    for (c0, rows) in ((a - w / 2 + 0.12, (3, 2, 1)), (a + w / 6 + 0.08, (3, 2, 1))):
        for ri, cnt in enumerate(rows):
            for j in range(cnt):
                x = c0 + r * (1 + 2 * j + ri) * 1.02
                z = z0 + 0.14 + r + ri * r * 1.72
                stick = rng.uniform(0.0, 0.18)
                scroll('papier', F.pt(x, z, 0.05), F.pt(x, z, 0.6 + stick), r, rng)
                if (ri + j) % 3 == 1:
                    tube('tarcza_cz', F.pt(x, z, 0.4 + stick), F.pt(x, z, 0.52 + stick), r + 0.025, 5, caps=False)
    x = a - w / 6 + 0.05
    for k, (bw, bh, m) in enumerate(((0.2, 1.05, 'skora'), (0.24, 0.9, 'tarcza_cz'), (0.18, 1.2, 'skora2'),
                                     (0.22, 0.8, 'okiennice'))):
        F.blk(m, x, x + bw, z0 + 0.14, z0 + 0.14 + bh, 0.08, 0.55, sides=True)
        x += bw + 0.03
    for k in (1, 2):   # two vertical mullions (no transom)
        xm = a - w / 2 + w * k / 3
        F.blk('belki', xm - 0.1, xm + 0.1, z0, z0 + h, D - 0.3, D - 0.08, top=False, sides=True)
    FIRES.append(F.pt(a, z0 + h * 0.6, -0.6))
    return (a - w / 2 - 0.6, a + w / 2 + 0.6, z0 - 0.6, z0 + h + 0.8)


def pulpit(x, y, yaw, rng):
    """Stone lectern (octagonal shaft) with a sloping oak desk, an open book (two pages, leather cover, a red
    ribbon), a small lantern on a side ledge. Faces -Y before yaw (the reader stands behind it, at +Y)."""
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z')

    def build():
        lathe('kamien_ciemny', (0, 0, 0), [(0.85, -0.2), (0.85, 0.3), (0.55, 0.5)], 8, cap0=False, cap1=True)
        lathe('kamien', (0, 0, 0.5), [(0.4, 0), (0.33, 1.4), (0.42, 2.1), (0.62, 2.35)], 8, cap0=False, cap1=True)
        tilt = math.radians(28)
        R = Matrix.Translation((0, 0, 2.85)) @ Matrix.Rotation(tilt, 4, 'X')
        before = {m: len(g[0]) for m, g in GEO.items()}
        bx('drewno', -1.05, 1.05, -0.7, 0.7, -0.22, 0.0, skip=())
        bx('belki', -1.05, 1.05, -0.82, -0.7, -0.22, 0.12, skip=('-z',))      # book stop lip
        # book: leather cover, two page blocks rising to the spine (a shallow V), ribbon
        bx('skora', -0.95, 0.95, -0.62, 0.62, 0.0, 0.06, skip=('-z',))
        for sg in (-1, 1):
            xa, xb = (0.04, 0.9) if sg > 0 else (-0.9, -0.04)
            zin, zout = 0.24, 0.12
            zi = lambda xx: zin + (zout - zin) * (abs(xx) - 0.04) / 0.86
            poly('papier', [(xa, -0.56, zi(xa)), (xb, -0.56, zi(xb)), (xb, 0.56, zi(xb)), (xa, 0.56, zi(xa))],
                 (0, 0, 1))
            xo = 0.9 * sg
            poly('papier', [(xo, -0.56, 0.06), (xo, 0.56, 0.06), (xo, 0.56, zout), (xo, -0.56, zout)], (sg, 0, 0))
            poly('papier', [(xa, -0.56, 0.06), (xb, -0.56, 0.06), (xb, -0.56, zi(xb)), (xa, -0.56, zi(xa))],
                 (0, -1, 0))
            for k in range(4):   # dark text lines
                yy = 0.3 - k * 0.17
                xs0, xs1 = (0.18, 0.8) if sg > 0 else (-0.8, -0.18)
                poly('belki', [(xs0, yy, zi(xs0) + 0.01), (xs1, yy, zi(xs1) + 0.01), (xs1, yy + 0.05, zi(xs1) + 0.01),
                               (xs0, yy + 0.05, zi(xs0) + 0.01)], (0, 0, 1))
        poly2('tarcza_cz', [(0.02, -0.56, 0.25), (0.08, -0.56, 0.25), (0.1, -0.95, 0.05), (0.04, -0.95, 0.05)],
              (1, 0, 0), 0.01)
        for m, g in GEO.items():
            for i in range(before.get(m, 0), len(g[0])):
                g[0][i] = R @ g[0][i]
        # a small lantern standing on a short stone pillar beside the lectern (warm light on the book)
        bx('kamien_ciemny', 1.15, 1.75, -0.3, 0.3, -0.2, 2.3, skip=('-z',))
        bx('kamien_jasny', 1.05, 1.85, -0.4, 0.4, 2.3, 2.5, skip=())
        lantern_box((1.45, 0.0, 2.85), 0.62)

    transformed(M, build)
    # the lantern point was recorded before the transform: move it
    FIRES[-1] = M @ FIRES[-1]


def scroll_barrel(x, y, rng):
    barrel(x, y, 0.0, 1.8, 0.75)
    poly('deski_ciemne', [(x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), 1.62) for a in
                          [2 * math.pi * k / 8 for k in range(8)]], (0, 0, 1))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        r = 0.32 if k else 0.0
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        h = rng.uniform(2.3, 3.1)
        scroll('papier', (px, py, 1.0), (px + jit(rng, 0.12), py + jit(rng, 0.12), h), 0.13, rng)
        tube('tarcza_cz' if k % 2 else 'zloto', (px, py, h - 0.7), (px, py, h - 0.55), 0.15, 5, caps=False)


def round_turret(cx, cy, R, z0, z1, rng, skip_fn, slits=(), seg=10, course_h=1.6):
    """Round stair turret: mortar core + coursed curved blocks (old, dirty, plinth), segments for which
    skip_fn(angle) is True are hidden in the tower and left out. slits: [(course, angle, lit)]."""
    lathe('fuga', (cx, cy, z0), [(R, 0), (R, z1 - z0)], seg, cap0=False, cap1=False)
    z, course = z0, 0
    while z < z1 - 0.3:
        ch = min(course_h * rng.uniform(0.85, 1.12), z1 - z)
        za, zb = z + 0.08, z + ch - 0.08
        off = (course % 2) * math.pi / seg
        for i in range(seg):
            a0 = off + 2 * math.pi * i / seg + 0.03
            a1 = off + 2 * math.pi * (i + 1) / seg - 0.03
            am = (a0 + a1) / 2
            if skip_fn(am):
                continue
            q = rng.random()
            m = 'kamien_cokol' if course < 2 else ('kamien_ciemny' if q < 0.2 else (
                'kamien_ciemny2' if q < 0.36 else ('kamien_jasny' if q < 0.5 else 'kamien')))
            d = 0.22 * rng.uniform(0.6, 1.3) + (0.15 if course < 2 else 0.0)
            ro = R + d
            C = lambda a, r, zz: (cx + r * math.cos(a), cy + r * math.sin(a), zz)
            sl = [s for s in slits if s[0] == course and abs(math.atan2(math.sin(am - s[1]),
                                                                        math.cos(am - s[1]))) < math.pi / seg]
            if sl:
                lit = sl[0][2]
                w = 0.16 / R
                poly('okna' if lit else 'szyba_ciemna', [C(am - w, R + 0.02, za), C(am + w, R + 0.02, za),
                                                         C(am + w, R + 0.02, zb), C(am - w, R + 0.02, zb)],
                     Vector((math.cos(am), math.sin(am), 0)))
                for (b0, b1) in ((a0, am - w), (am + w, a1)):
                    poly('kamien_jasny', [C(b0, ro, za), C(b1, ro, za), C(b1, ro, zb), C(b0, ro, zb)],
                         Vector((math.cos((b0 + b1) / 2), math.sin((b0 + b1) / 2), 0)))
                    poly('kamien_jasny', [C(b0, R, zb), C(b1, R, zb), C(b1, ro, zb), C(b0, ro, zb)], (0, 0, 1))
                for b in (am - w, am + w):
                    poly('kamien_ciemny', [C(b, R, za), C(b, ro, za), C(b, ro, zb), C(b, R, zb)],
                         Vector((-math.sin(b), math.cos(b), 0)) * (1 if b > am else -1))
                continue
            poly(m, [C(a0, ro, za), C(a1, ro, za), C(a1, ro, zb), C(a0, ro, zb)],
                 Vector((math.cos(am), math.sin(am), 0)))
            poly(m, [C(a0, R, zb), C(a1, R, zb), C(a1, ro, zb), C(a0, ro, zb)], (0, 0, 1))
            if course == 0 and rng.random() < 0.3:
                poly('mech', [C(a0 + 0.05, ro + 0.05, za), C(a1 - 0.08, ro + 0.05, za), C(a1 - 0.08, ro + 0.05, za + 0.5),
                              C(a0 + 0.05, ro + 0.05, za + 0.5)], Vector((math.cos(am), math.sin(am), 0)))
        z += ch
        course += 1


def oct_faces(cx, cy, ap):
    """8 faces of an octagon with apothem ap, the first facing -Y, then counter-clockwise (seen from above)."""
    s = 2 * ap * math.tan(math.pi / 8)
    out = []
    for k in range(8):
        th = -math.pi / 2 + k * math.pi / 4
        n = Vector((math.cos(th), math.sin(th), 0))
        u = Vector((-n.y, n.x, 0))
        o = Vector((cx, cy, 0)) + n * ap - u * s / 2
        out.append((Face(o, u, n), s))
    return out


def oct_ring(m, cx, cy, ap, z0, z1, top=True, bottom=False, ap1=None):
    """Octagonal prism / frustum aligned with oct_faces (apothem ap at z0, ap1 at z1)."""
    R0 = ap / math.cos(math.pi / 8)
    R1 = (ap1 if ap1 is not None else ap) / math.cos(math.pi / 8)
    lathe(m, (cx, cy, z0), [(R0, 0), (R1, z1 - z0)], 8, cap0=bottom, cap1=top, a0=-math.pi / 2 - math.pi / 8)


def oct_roof(cx, cy, ap_e, z_e, ap_b, z_b, ap_t, z_t, m='dach', ml='dach_listwy', th=0.35, strips=5, soffit=True):
    """Octagonal roof: eave (ap_e, z_e) -> kick break (ap_b, z_b) -> top ring or apex (ap_t, z_t); shingle bands
    on the steep part, eave edges, soffit."""
    k_ = 1 / math.cos(math.pi / 8)
    ang = [-math.pi / 2 - math.pi / 8 + k * math.pi / 4 for k in range(9)]
    V = lambda ap, a, z: (cx + ap * k_ * math.cos(a), cy + ap * k_ * math.sin(a), z)
    for k in range(8):
        a0, a1 = ang[k], ang[k + 1]
        am = (a0 + a1) / 2
        out = Vector((math.cos(am), math.sin(am), 0.6))
        poly(m, [V(ap_e, a0, z_e), V(ap_e, a1, z_e), V(ap_b, a1, z_b), V(ap_b, a0, z_b)], out)
        if ap_t > 1e-3:
            poly(m, [V(ap_b, a0, z_b), V(ap_b, a1, z_b), V(ap_t, a1, z_t), V(ap_t, a0, z_t)], out)
        else:
            poly(m, [V(ap_b, a0, z_b), V(ap_b, a1, z_b), (cx, cy, z_t)], out)
        poly(m, [V(ap_e, a0, z_e - th), V(ap_e, a1, z_e - th), V(ap_e, a1, z_e), V(ap_e, a0, z_e)],
             Vector((out.x, out.y, 0)))
        for j in range(strips):
            t0 = (j + 0.25) / (strips + 0.6)
            t1 = t0 + 0.3 / (strips + 0.6)
            P = lambda a, t, dz: V(ap_b + (ap_t - ap_b) * t, a, z_b + (z_t - z_b) * t + dz)
            poly(ml, [P(a0, t0, 0.07), P(a1, t0, 0.07), P(a1, t1, 0.07), P(a0, t1, 0.07)], out)
            poly(ml, [P(a0, t0, 0.0), P(a1, t0, 0.0), P(a1, t0, 0.07), P(a0, t0, 0.07)], Vector((out.x, out.y, 0)))
    if soffit:
        poly(m, [V(ap_e, a, z_e - th) for a in ang[:8]], (0, 0, -1))


# ================================================================================================ v1
def build_v1(rng):
    """Square stone tower 8.6 x 8.6 with a round stair turret at the back-left corner, an open arcade (scriptorium
    room with scroll racks) in the front, a half-timbered oriel above it, a corbelled crown with merlons and the
    great hourglass on top."""
    X0, X1, Y0, Y1 = -4.3, 4.3, -4.3, 4.3
    W = X1 - X0
    TZ = 17.0                    # top of the tower walls (crown corbels from here)
    AW, AS, AD = 4.4, 4.0, 3.0   # arcade width, springing, niche depth
    OA0, OA1, OP, OZ0, OZ1 = 1.5, 7.1, 1.5, 9.4, 14.9   # oriel along the front face (a), projection, z
    # ---------------- walls
    Ff = Face((X0, Y0, 0), (1, 0, 0), (0, -1, 0))
    arch_core(Ff, 0.0, W, -0.5, TZ, W / 2, AW, AS)
    bx('fuga', X0, X1, Y0 + 0.01, Y1, -0.5, TZ, skip=('-z', '+z', '-y'))
    niche(Ff, W / 2, AW, AS, AD)
    arch_frame(Ff, W / 2, AW, AS)
    holes = [(W / 2 - AW / 2 - 1.1, W / 2 + AW / 2 + 1.1, -1.0, AS + AW / 2 + 1.3), (OA0 - 0.1, OA1 + 0.1, OZ0 - 0.2,
                                                                                    TZ + 1.0)]
    ashlar(Ff, lambda za, zb: (0.0, W), -0.5, TZ, rng, holes, quoins=(True, True))
    streaks(Ff, 0.4, 1.4, 8.6, rng, 2)
    streaks(Ff, 7.2, 8.2, 8.4, rng, 2)
    oz_top = oriel(Ff, OA0, OA1, OP, OZ0, OZ1, rng, lit=True)
    shelf_lantern(Ff, 0.6, 5.6)
    rack(Ff, W / 2 - 1.95, W / 2 + 1.95, -AD, 0.85, 0.05, 4.9, 4, rng)
    lantern_box(Ff.pt(W / 2, 5.4, -AD + 0.45), 0.75)
    # right face (x+): a lit barred window below, slits above
    Fr = Face((X1, Y0, 0), (0, 1, 0), (1, 0, 0))
    holes = [stone_window(Fr, 3.2, 2.6, 1.8, 2.8, True), slit(Fr, 4.3, 10.8, 2.2, True), slit(Fr, 4.3, 14.2, 1.6, False)]
    ashlar(Fr, lambda za, zb: (0.0, W), -0.5, TZ, rng, holes, quoins=(True, True))
    streaks(Fr, 2.6, 4.0, 16.4, rng, 3)
    # back face (y+): the turret covers its left end
    Fb = Face((X1, Y1, 0), (-1, 0, 0), (0, 1, 0))
    holes = [slit(Fb, 3.2, 3.4, 2.2, False), slit(Fb, 3.2, 11.0, 2.2, True)]
    ashlar(Fb, lambda za, zb: (0.0, W - 1.6), -0.5, TZ, rng, holes, quoins=(True, False), size=(3.8, 1.9))
    # left face (x-): the turret covers its back end
    Fl = Face((X0, Y1, 0), (0, -1, 0), (-1, 0, 0))
    holes = [stone_window(Fl, 5.6, 2.6, 1.8, 2.8, False), slit(Fl, 5.4, 11.0, 2.2, True)]
    ashlar(Fl, lambda za, zb: (1.6, W), -0.5, TZ, rng, holes, quoins=(False, True))
    streaks(Fl, 4.6, 6.4, 16.4, rng, 2)
    # ---------------- crown: corbels, a parapet slab with coursed faces, merlons
    CP = 1.0
    for F_ in (Ff, Fr, Fb, Fl):
        corbels(F_, 0.0, W, TZ + 1.0, rng, step=1.45)
    PZ0, PZ1 = TZ + 1.0, TZ + 2.4
    bx('fuga', X0 - CP, X1 + CP, Y0 - CP, Y1 + CP, PZ0, PZ1, skip=('+z',))
    bx('kamien_jasny', X0 - CP - 0.05, X1 + CP + 0.05, Y0 - CP - 0.05, Y1 + CP + 0.05, PZ1, PZ1 + 0.2, skip=('-z',))
    for (o, u, n) in (((X0 - CP, Y0 - CP, 0), (1, 0, 0), (0, -1, 0)), ((X1 + CP, Y0 - CP, 0), (0, 1, 0), (1, 0, 0)),
                      ((X1 + CP, Y1 + CP, 0), (-1, 0, 0), (0, 1, 0)), ((X0 - CP, Y1 + CP, 0), (0, -1, 0), (-1, 0, 0))):
        Fp = Face(o, u, n)
        ashlar(Fp, lambda za, zb: (0.0, W + 2 * CP), PZ0, PZ1, rng, (), size=(2.6, 0.7), depth=0.12)
    MZ0, MZ1 = PZ1 + 0.2, PZ1 + 1.45
    Lm = W + 2 * CP
    for (o, u, n) in (((X0 - CP, Y0 - CP, 0), (1, 0, 0), (0, -1, 0)), ((X1 + CP, Y0 - CP, 0), (0, 1, 0), (1, 0, 0)),
                      ((X1 + CP, Y1 + CP, 0), (-1, 0, 0), (0, 1, 0)), ((X0 - CP, Y1 + CP, 0), (0, -1, 0), (-1, 0, 0))):
        Fm = Face(o, u, n)
        for a0, a1 in ((0.0, 1.45), (3.15, 4.6), (Lm - 4.6, Lm - 3.15)):
            hh = MZ1 + jit(rng, 0.1)
            Fm.blk('kamien_jasny' if a0 == 0.0 else 'kamien', a0, a1, MZ0, hh, -0.75, 0.0, sides=True)
            Fm.blk('kamien', a0 - 0.05, a1 + 0.05, hh, hh + 0.18, -0.8, 0.05, sides=True, bottom=True)
    # drum and the hourglass
    lathe('kamien', (0, 0, PZ1 + 0.2), [(3.45, 0), (3.45, 0.5), (3.2, 0.7)], 10, cap0=False, cap1=True)
    hz = hourglass(0.0, 0.0, PZ1 + 0.9, 1.0)
    finial(0.0, 0.0, hz)
    # ---------------- stair turret (back-left), conical slate roof
    TR = 2.1
    round_turret(X0, Y1, TR, -0.5, TZ + 3.2, rng, lambda a: math.cos(a) > 0.02 and math.sin(a) < -0.02,
                 slits=((3, math.radians(200), False), (6, math.radians(150), True), (9, math.radians(215), True)))
    tz = TZ + 3.2
    lathe('kamien_jasny', (X0, Y1, tz - 0.9), [(TR + 0.1, 0), (TR + 0.55, 0.6), (TR + 0.6, 0.9)], 10, cap0=True,
          cap1=False)
    lathe('dach', (X0, Y1, tz), [(TR + 1.0, -0.3), (TR + 1.0, 0.0), (TR + 0.55, 0.6), (0.0, 6.2)], 10, cap0=True,
          cap1=False)
    for k, t in enumerate((0.18, 0.38, 0.58)):
        r_ = (TR + 0.55) * (1 - t) + 0.06
        lathe('dach_listwy', (X0, Y1, tz + 0.6 + 5.6 * t), [(r_ + 0.06, 0), (r_ - 0.04, 0.32)], 10, cap0=False,
              cap1=False)
    finial(X0, Y1, tz + 6.1, 0.6)
    # ---------------- front: lectern, lamp post, scroll barrel, crates
    pulpit(3.6, -7.2, 0.0, rng)
    lamp_post(-4.6, -6.6, 6.0)
    scroll_barrel(-3.3, -5.4, rng)
    crate(5.6, -3.0, 0.0, (1.6, 1.4, 1.3), 0.2)
    crate(5.7, -3.1, 1.3, (1.2, 1.1, 1.0), -0.15)
    barrel(5.6, 0.2, 0.0, 1.8, 0.75)
    GUARDS.append((-0.2, -7.4, 0.0, 0.0))
    return dict(top=hz + 1.55, npc=(-0.2, -7.6))


# ================================================================================================ v2
def build_v2(rng):
    """Octagonal stone tower with a jettied half-timbered gallery ring, an octagonal slate roof that breaks open
    for a lantern in which the hourglass sits (posts all round, a small spire above); in front a timber loggia
    under a brown lean-to roof with two scroll racks either side of the door."""
    CX, CY, A = 0.0, 1.6, 4.6
    SZ, GZ1 = 10.5, 15.0          # stone top / gallery top
    HP = 1.0                      # gallery projection
    faces = oct_faces(CX, CY, A)
    oct_ring('fuga', CX, CY, A, -0.5, SZ, top=False)
    lit_win = {2: True, 6: False}
    for k, (F, s) in enumerate(faces):
        holes = []
        if k == 0:
            holes.append(door(F, s / 2, 2.2, 5.0, studs=False))
        elif k in lit_win:
            holes.append(stone_window(F, s / 2, 2.4, 1.5, 2.6, lit_win[k]))
            holes.append(slit(F, s / 2, 6.6, 1.8, k == 6))
        elif k in (1, 7):
            holes.append(slit(F, s / 2, 7.0, 1.6, k == 1))
        else:
            holes.append(slit(F, s / 2, 4.0 if k == 4 else 6.0, 2.0, k == 3))
        ashlar(F, lambda za, zb, s=s: (0.0, s), -0.5, SZ - 0.1, rng, holes, quoins=(True, True), size=(2.4, 1.7))
        corbels(F, 0.0, s, SZ, rng, step=1.6)
        if k in (2, 3, 5, 6):
            streaks(F, 0.4, s - 0.4, SZ - 1.0, rng, 2)
    # gallery ring
    gfaces = oct_faces(CX, CY, A + HP)
    poly('deski_ciemne', [tuple(F.pt(0, SZ, 0)) for F, s in gfaces], (0, 0, -1))
    for k, (F, s) in enumerate(gfaces):
        if k % 2 == 0:
            timber_wall(F, 0.0, s, SZ, GZ1, [0.0, 0.9, s - 0.9, s], {1}, {0: '/', 2: '\\'}, rng, sill=SZ + 1.35,
                        head=GZ1 - 0.85, lit={1} if k in (0, 2, 6) else set(), shutters=False)
        else:
            timber_wall(F, 0.0, s, SZ, GZ1, [0.0, 1.4, s - 1.4, s], set(), {0: '/', 2: '\\'}, rng, sill=SZ + 1.35,
                        head=GZ1 - 0.85)
        a = 0.5
        while a < s - 0.3:
            F.blk('belki', a - 0.17, a + 0.17, SZ - 0.38, SZ, -0.1, 0.22, sides=True, bottom=True)
            a += 1.8
    # gallery roof, open at the top for the lantern
    RZ0 = GZ1 - 0.2
    RT = RZ0 + 4.6
    oct_roof(CX, CY, A + HP + 1.1, RZ0, A + HP + 0.25, RZ0 + 0.6, 2.75, RT, strips=5)
    oct_ring('belki', CX, CY, 2.9, RT - 0.1, RT + 0.45, top=True)
    oct_ring('zloto', CX, CY, 2.98, RT + 0.12, RT + 0.28, top=False)
    # lantern: 8 posts, the hourglass inside (own discs, no posts), upper ring, spire
    L0 = RT + 0.45
    hz = hourglass(CX, CY, L0, 0.85, discs=True, posts=0)
    Rv = 2.72 / math.cos(math.pi / 8)
    for k in range(8):
        a = -math.pi / 2 - math.pi / 8 + k * math.pi / 4
        px, py = CX + Rv * math.cos(a), CY + Rv * math.sin(a)
        beam('belki', (px, py, L0), (px, py, hz + 0.2), 0.36, 0.36)
    oct_ring('belki', CX, CY, 2.9, hz + 0.2, hz + 0.7, top=False, bottom=True)
    oct_ring('zloto', CX, CY, 2.98, hz + 0.35, hz + 0.5, top=False)
    oct_roof(CX, CY, 3.6, hz + 0.8, 3.1, hz + 1.15, 0.0, hz + 3.0, strips=3)
    finial(CX, CY, hz + 2.85, 0.7)
    # ---------------- loggia in front of the door: posts with knee braces, lean-to roof, two scroll racks
    LX, LY0, LY1 = 4.0, -6.6, CY - A          # half width, front line, tower front face
    PZ = 6.4                                   # plate (beam) height
    for x in (-LX, -1.6, 1.6, LX):
        beam('kamien_ciemny', (x, LY0, -0.3), (x, LY0, 0.45), 0.75, 0.75)
        beam('belki', (x + jit(rng, 0.04), LY0, 0.45), (x + jit(rng, 0.05), LY0, PZ), 0.5, 0.5)
    for x in (-LX, LX):
        yb = LY1 + 1.9
        beam('kamien_ciemny', (x, yb, -0.3), (x, yb, 0.45), 0.7, 0.7)
        beam('belki', (x, yb, 0.45), (x, yb, PZ + 1.0), 0.46, 0.46)
        beam('belki', (x, LY0 - 0.3, PZ + 0.25), (x, yb + 0.2, PZ + 0.25), 0.42, 0.5)
        beam('belki', (x, LY0, PZ - 1.4), (x, LY0 + 1.2, PZ + 0.05), 0.3, 0.3, up=(1, 0, 0))   # side knee brace
    beam('belki', (-LX - 0.4, LY0, PZ + 0.25), (LX + 0.4, LY0, PZ + 0.25), 0.55, 0.62)
    # front knee braces: two framing the entrance bay (arch-like), one inward from each corner post; braces from
    # neighbouring posts never meet or cross
    for x, sg in ((-1.6, 1), (1.6, -1), (-LX, 1), (LX, -1)):
        beam('belki', (x + sg * 0.2, LY0, PZ - 1.5), (x + sg * 1.15, LY0, PZ - 0.02), 0.3, 0.3, up=(0, 1, 0))
    ZE, ZW, YE, YW = PZ + 0.7, PZ + 0.7 + (LY1 + 2.6 - (LY0 - 0.9)) * 0.5, LY0 - 0.9, LY1 + 2.6
    lean_to(-LX - 0.5, LX + 0.5, YW, YE, ZW, ZE, m='dach_drugi', ml='dach_drugi_listwy', strips=5)
    for (xa, xb) in ((-LX + 0.35, -1.85), (1.85, LX - 0.35)):
        Fr_ = Face((xa, LY1 + 0.2, 0), (1, 0, 0), (0, -1, 0))
        rack(Fr_, 0.0, xb - xa, 0.0, 0.85, 0.05, 5.0, 4, rng)
    for x in (-1.15, 1.15):   # lanterns standing on short iron posts by the door (under the loggia)
        tube('metal', (x * 1.0, LY0 + 0.5, 0.0), (x, LY0 + 0.5, 3.2), 0.09, 5, caps=False)
        lathe('metal', (x, LY0 + 0.5, 3.1), [(0.08, 0), (0.36, 0.2), (0.36, 0.28)], 6, cap0=False, cap1=True)
        lantern_box((x, LY0 + 0.5, 3.75), 0.8)
    # ---------------- front props
    pulpit(3.4, -8.9, 0.0, rng)
    scroll_barrel(-4.9, -7.6, rng)
    crate(-5.6, -2.6, 0.0, (1.6, 1.4, 1.3), -0.4)
    barrel(5.6, -3.4, 0.0, 1.8, 0.75)
    lamp_post(-5.4, -9.6, 6.0)
    GUARDS.append((-0.2, -9.0, 0.0, 0.0))
    return dict(top=hz + 3.95, npc=(-0.2, -9.0))
# ================================================================================================ v3
def build_v3(rng):
    """v2 reworked after the critic (R14): the hourglass and its lantern 25 % bigger and the sand reading UPWARD
    (funnel below, thick stream, flat-bottomed sand with a tip-down mound above), lantern posts only at the
    octagon's corners; the loggia carried on two corner posts with knee braces and one beam across the whole
    front (no post before the door); right of the door a deep stone window (two mullions) with a scroll rack
    against warm light; a dormer and a chimney on the gallery roof; darker plinth, more rain streaks."""
    CX, CY, A = 0.0, 1.6, 4.6
    SZ, GZ1 = 10.5, 15.0
    HP = 1.0
    faces = oct_faces(CX, CY, A)
    oct_ring('fuga', CX, CY, A, -0.5, SZ, top=False)
    for k, (F, s) in enumerate(faces):
        holes = []
        if k == 0:
            holes.append(door(F, s / 2, 2.2, 5.0, studs=False))
        elif k == 1:
            holes.append(scroll_window(F, s / 2, 1.3, 2.75, 3.2, rng))
            holes.append(slit(F, s / 2, 7.0, 1.6, True))
        elif k == 6:
            holes.append(stone_window(F, s / 2, 2.4, 1.5, 2.6, False))
            holes.append(slit(F, s / 2, 6.6, 1.8, True))
        elif k == 2:
            holes.append(slit(F, s / 2, 6.0, 2.0, True))
        elif k == 7:
            holes.append(slit(F, s / 2, 7.0, 1.6, False))
        else:
            holes.append(slit(F, s / 2, 4.0 if k == 4 else 6.0, 2.0, k == 3))
        ashlar(F, lambda za, zb, s=s: (0.0, s), -0.5, SZ - 0.1, rng, holes, quoins=(True, True), size=(2.4, 1.7))
        corbels(F, 0.0, s, SZ, rng, step=1.6)
        if k != 0:
            streaks(F, 0.4, s - 0.4, SZ - 1.0, rng, 2 if k in (1, 7) else 3)
        streaks(F, 0.3, s - 0.3, 3.4, rng, 1, d=0.5)     # splash soot over the plinth
    # gallery ring
    gfaces = oct_faces(CX, CY, A + HP)
    poly('deski_ciemne', [tuple(F.pt(0, SZ, 0)) for F, s in gfaces], (0, 0, -1))
    for k, (F, s) in enumerate(gfaces):
        if k % 2 == 0:
            timber_wall(F, 0.0, s, SZ, GZ1, [0.0, 0.9, s - 0.9, s], {1}, {0: '/', 2: '\\'}, rng, sill=SZ + 1.35,
                        head=GZ1 - 0.85, lit={1} if k in (0, 2, 6) else set(), shutters=False)
        else:
            timber_wall(F, 0.0, s, SZ, GZ1, [0.0, 1.4, s - 1.4, s], set(), {0: '/', 2: '\\'}, rng, sill=SZ + 1.35,
                        head=GZ1 - 0.85)
        for a in (0.6, s - 0.6):   # joist ends (two per face)
            F.blk('belki', a - 0.17, a + 0.17, SZ - 0.38, SZ, -0.1, 0.22, sides=True, bottom=True)
    # gallery roof (lower than v2) open at the top for the bigger lantern
    RZ0 = GZ1 - 0.2
    RT = RZ0 + 3.9
    AP_E, AP_B, AP_T = A + HP + 1.1, A + HP + 0.25, 3.45
    oct_roof(CX, CY, AP_E, RZ0, AP_B, RZ0 + 0.6, AP_T, RT, strips=4)
    oct_ring('belki', CX, CY, AP_T + 0.15, RT - 0.1, RT + 0.45, top=True)
    oct_ring('zloto', CX, CY, AP_T + 0.23, RT + 0.12, RT + 0.28, top=False)
    rz = lambda ap: RZ0 + 0.6 + (AP_B - ap) / (AP_B - AP_T) * (RT - RZ0 - 0.6)   # roof height at apothem ap
    # dormer on the front slope: lit window with two mullions, little gable roof, barge boards
    yF, xw = CY - (AP_B - 0.25), 1.05
    e, rdg = RZ0 + 2.5, RZ0 + 3.35
    Fd = Face((-xw, yF, 0), (1, 0, 0), (0, -1, 0))
    z_bot = rz(AP_B - 0.25)
    poly('tynk', [Fd.pt(0, z_bot - 0.1, 0), Fd.pt(2 * xw, z_bot - 0.1, 0), Fd.pt(2 * xw, e, 0), Fd.pt(0, e, 0)], Fd.n)
    poly('tynk', [Fd.pt(0, e, 0), Fd.pt(2 * xw, e, 0), Fd.pt(xw, rdg, 0)], Fd.n)
    for p in (0.15, 2 * xw - 0.15):
        Fd.wood('belki', p, z_bot, p, e, 0.34, 0.26, rng, ends=False)
    Fd.wood('belki', -0.1, e, 2 * xw + 0.1, e, 0.34, 0.26, rng)
    timber_window(Fd, 0.45, 2 * xw - 0.45, z_bot + 0.35, e - 0.3, True, rng, shutters=False)
    y_back = CY - (AP_B - (e - RZ0 - 0.6) / (RT - RZ0 - 0.6) * (AP_B - AP_T))
    for sg in (-1, 1):
        poly('deski', [(sg * xw, yF, z_bot - 0.1), (sg * xw, yF, e), (sg * xw, y_back, e)], (sg, 0, 0))
    y_r = CY - (AP_B - (rdg - RZ0 - 0.6) / (RT - RZ0 - 0.6) * (AP_B - AP_T))
    for sg in (-1, 1):
        ex = sg * (xw + 0.45)
        ez = e - 0.45 * (rdg - e) / xw
        pts = [(ex, yF - 0.45, ez), (0, yF - 0.45, rdg), (0, y_r + 0.3, rdg), (ex, y_r + 0.3, ez)]
        poly('dach', pts, (sg * 0.8, 0, 1))
        poly('dach', [(x, y, z - 0.25) for x, y, z in pts], (-sg * 0.8, 0, -1))
        poly('dach', [pts[0], (pts[0][0], pts[0][1], ez - 0.25), (0, yF - 0.45, rdg - 0.25), pts[1]], (0, -1, 0))
        beam('belki', (ex * 1.02, yF - 0.5, ez - 0.08), (0, yF - 0.5, rdg - 0.02), 0.26, 0.3, up=(0, -1, 0))
    # chimney on the front-right slope (seen against the sky from the street; dark stone, a cap, soot)
    chx, chy = CX + 3.9, CY - 2.6
    q = -math.pi / 4   # turned square to the slope
    zc0, zc1 = RZ0 + 0.8, RT + 1.3
    box('kamien_ciemny', (chx, chy, (zc0 + zc1) / 2), (1.3, 1.3, zc1 - zc0), (0, 0, q), bottom=False)
    box('kamien_jasny', (chx, chy, zc1 + 0.18), (1.7, 1.7, 0.36), (0, 0, q))
    box('kamien_ciemny2', (chx, chy, zc1 + 0.53), (1.0, 1.0, 0.34), (0, 0, q), bottom=False)
    n_ = Vector((math.cos(q), math.sin(q), 0))
    u_ = Vector((-n_.y, n_.x, 0))
    c_ = Vector((chx, chy, 0))
    poly('smuga', [c_ - u_ * 0.35 - n_ * 0.35 + Vector((0, 0, zc1 + 0.71)), c_ + u_ * 0.35 - n_ * 0.35 + Vector((0, 0, zc1 + 0.71)),
                   c_ + u_ * 0.35 + n_ * 0.35 + Vector((0, 0, zc1 + 0.71)), c_ - u_ * 0.35 + n_ * 0.35 + Vector((0, 0, zc1 + 0.71))],
         (0, 0, 1))
    for (a0, a1, L) in ((-0.5, -0.1, 1.6), (0.15, 0.4, 0.9)):   # soot streaks under the cap, on the street side
        poly('smuga', [c_ + n_ * 0.66 + u_ * a0 + Vector((0, 0, zc1 - L)), c_ + n_ * 0.66 + u_ * a1 + Vector((0, 0, zc1 - L)),
                       c_ + n_ * 0.66 + u_ * a1 + Vector((0, 0, zc1)), c_ + n_ * 0.66 + u_ * a0 + Vector((0, 0, zc1))], n_)
    # lantern (25 % bigger than v2): 8 posts on the octagon's corners only, the hourglass inside
    L0 = RT + 0.45
    hz = hourglass_up(CX, CY, L0, 1.06)
    AL = 3.4
    Rv = AL / math.cos(math.pi / 8)
    for k in range(8):
        a = -math.pi / 2 - math.pi / 8 + k * math.pi / 4
        px, py = CX + Rv * math.cos(a), CY + Rv * math.sin(a)
        beam('belki', (px, py, L0), (px, py, hz + 0.2), 0.42, 0.42, up=(math.cos(a), math.sin(a), 0))
    oct_ring('belki', CX, CY, AL + 0.2, hz + 0.2, hz + 0.8, top=False, bottom=True)
    oct_ring('zloto', CX, CY, AL + 0.28, hz + 0.38, hz + 0.56, top=False)
    oct_roof(CX, CY, AL + 0.95, hz + 0.9, AL + 0.35, hz + 1.3, 0.0, hz + 3.0, strips=3)
    finial(CX, CY, hz + 2.85, 0.85)
    # ---------------- loggia: two corner posts with knee braces, one beam across the whole front, side beams into
    # the tower wall on stone corbels, lean-to roof; a scroll rack left of the door
    LX, LY0, LY1 = 4.0, -6.6, CY - A
    PZ = 6.4
    yw = -4.905 + LX   # the tower's diagonal faces at x = +-LX
    for x in (-LX, LX):
        beam('kamien_ciemny', (x, LY0, -0.3), (x, LY0, 0.45), 0.8, 0.8)
        beam('belki', (x + jit(rng, 0.04), LY0, 0.45), (x + jit(rng, 0.05), LY0, PZ), 0.56, 0.56)
        beam('belki', (x, LY0 - 0.3, PZ + 0.25), (x, yw + 0.2, PZ + 0.25), 0.42, 0.5)          # side beam
        bx('kamien_jasny', x - 0.4, x + 0.4, yw - 0.9, yw + 0.3, PZ - 0.45, PZ, skip=())       # its corbel
        beam('belki', (x, LY0, PZ - 1.6), (x, LY0 + 1.5, PZ + 0.05), 0.3, 0.3, up=(1, 0, 0))   # side knee brace
    beam('belki', (-LX - 0.45, LY0, PZ + 0.25), (LX + 0.45, LY0, PZ + 0.25), 0.6, 0.68)        # front beam
    for x, sg in ((-LX, 1), (LX, -1)):   # front knee braces, one inward from each corner post
        beam('belki', (x + sg * 0.25, LY0, PZ - 2.0), (x + sg * 1.85, LY0, PZ - 0.06), 0.32, 0.32, up=(0, 1, 0))
    ZE, ZW, YE, YW = PZ + 0.7, PZ + 0.7 + (LY1 + 2.6 - (LY0 - 0.9)) * 0.5, LY0 - 0.9, LY1 + 2.6
    lean_to(-LX - 0.5, LX + 0.5, YW, YE, ZW, ZE, m='dach_drugi', ml='dach_drugi_listwy', strips=4)
    Fr_ = Face((-LX + 0.35, LY1 + 0.2, 0), (1, 0, 0), (0, -1, 0))
    rack(Fr_, 0.0, -1.85 - (-LX + 0.35), 0.0, 0.85, 0.05, 5.0, 4, rng)
    tube('metal', (-1.15, LY0 + 0.5, 0.0), (-1.15, LY0 + 0.5, 3.2), 0.09, 5, caps=False)   # lantern by the door
    lathe('metal', (-1.15, LY0 + 0.5, 3.1), [(0.08, 0), (0.36, 0.2), (0.36, 0.28)], 6, cap0=False, cap1=True)
    lantern_box((-1.15, LY0 + 0.5, 3.75), 0.8)
    # ---------------- front props
    pulpit(3.4, -8.9, 0.0, rng)
    scroll_barrel(-4.9, -7.6, rng)
    crate(-5.6, -2.6, 0.0, (1.6, 1.4, 1.3), -0.4)
    barrel(5.6, -3.4, 0.0, 1.8, 0.75)
    lamp_post(-5.4, -9.6, 6.0)
    GUARDS.append((-0.2, -9.0, 0.0, 0.0))
    return dict(top=hz + 4.8, npc=(-0.2, -9.0))


# ================================================================================================ build + export
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)
rng = random.Random(1400 + VER)
INFO = {1: build_v1, 2: build_v2, 3: build_v3}[VER](rng)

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


objs = [make_obj('skr_%s__%s' % (m, RBX[m]), m, vf, col_exp) for m, vf in GEO.items()]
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
    # stand-in for Master Eldwin (5.5 studs, render only) on the NPC spot
    skin = flat_mat('skin', '#B99A80')
    coat = flat_mat('coat', '#3A3550')
    belt = flat_mat('belt', '#C9A050')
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
    if VER >= 3:   # Neon does not light other parts in Roblox: the sand must not flood the glass with light
        for o in objs:
            if 'piasek' in o.name or 'szklo_neon' in o.name:
                o.visible_diffuse = False
                o.visible_glossy = False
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
            '1': dict(loc=(-15.0, -27.0, 6.0), target=(0.5, 0.0, 14.0), lens=18),
            '2': dict(loc=(24.0, 22.0, 13.0), target=(0.0, 0.0, 13.5), lens=19),
            '3': dict(loc=(7.5, -17.5, 5.0), target=(1.0, -4.0, 5.4), lens=20),
            'c1': dict(loc=(-6.0, -15.0, 26.0), target=(0.0, 0.0, 23.5), lens=30),
            'c2': dict(loc=(5.0, -14.0, 11.0), target=(0.0, -4.5, 10.0), lens=24),
            'c3': dict(loc=(-18.0, 12.0, 10.0), target=(-3.0, 2.0, 12.0), lens=22),
        }
    elif VER == 3:
        SHOTS = {
            '1': dict(loc=(-6.0, -32.0, 6.0), target=(0.5, 0.0, 14.5), lens=18),
            '2': dict(loc=(24.0, 24.0, 13.0), target=(0.0, 1.5, 15.0), lens=18),
            '3': dict(loc=(9.5, -18.5, 5.0), target=(1.5, -3.5, 5.0), lens=21),
            'c1': dict(loc=(-3.5, -17.0, 22.0), target=(0.0, 1.6, 25.0), lens=30),
            'c2': dict(loc=(6.0, -16.0, 8.0), target=(1.5, -3.0, 6.0), lens=24),
            'c3': dict(loc=(-18.0, 14.0, 10.0), target=(-2.0, 2.0, 12.0), lens=22),
            'c4': dict(loc=(2.0, -20.0, 22.0), target=(0.0, 0.0, 18.0), lens=28),
            'c5': dict(loc=(16.0, -12.0, 21.0), target=(3.0, 0.0, 18.0), lens=30),
        }
    else:
        SHOTS = {
            '1': dict(loc=(-15.0, -29.0, 6.0), target=(0.5, 0.0, 13.5), lens=18),
            '2': dict(loc=(24.0, 24.0, 13.0), target=(0.0, 1.5, 13.5), lens=19),
            '3': dict(loc=(7.5, -19.5, 5.0), target=(0.5, -5.0, 5.2), lens=21),
            'c1': dict(loc=(-6.0, -14.0, 27.0), target=(0.0, 1.6, 24.0), lens=30),
            'c2': dict(loc=(5.0, -15.0, 10.0), target=(0.0, -4.0, 9.0), lens=24),
            'c3': dict(loc=(-18.0, 14.0, 10.0), target=(-2.0, 2.0, 12.0), lens=22),
        }
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, 'v%d_%s.png' % (VER, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
