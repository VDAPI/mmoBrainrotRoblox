"""Plac Proby (miasto.plac-proby, R15): the warrior's training yard on the terrace behind the barracks.

Yard ~28 x 36 studs (x -14..14, y -18..18), flat. Front = Blender -Y = the short edge towards the barracks, with an
open entrance (10 studs wide). Prefab `city_trainingyard_01`, mesh prefix `prb`.

v1 "Krag pojedynkow": a sand duelling ring (r 7) with a stone kerb in the middle of the yard, two quintains (a turning
arm on a post: shield on one end, a sack LYING on the other end, nothing hangs), a row of four straw mannequins in old
helmets (straw bundle on a pole over three slanted legs, straw arms hanging down, no cross bar), a balance log over a
shallow plank-lined trench, two racks of wooden swords standing blade UP, a palisade with heraldic shields (no
crosses) on the east side, two fire baskets (Neon) and red + iron banners on the gate pillars.

v2 "Podest i tor": a raised octagonal duelling podium (stone, sand on top, rope on posts) at the back, an obstacle
track along the west side (log hurdles, stumps, balance beam over the trench, a climbing wall), the quintains in a
sand charging lane on the east, the mannequins along the east parapet, the palisade with the shields at the back
with a lean-to weapon shed (sword racks under it).

v5 "Duzy plac" (owner: bigger): v4 on a 48 x 44 yard, a 2.2-high podium ~18 across with a two-tier bench stand,
4 quintains, 8 sheaf mannequins in two rows, archery butts, a long obstacle track, 4 tall banner masts and two wooden
watchtowers by a 10.6-wide gate; <= 11000 triangles.

Rules (BRIEF R15): no crosses (no X / + battens, no cross-bar on mannequins, shields without crosses, swords
blade up with a ring guard), no gallows (nothing hangs from a single arm; banners are fixed along their poles,
the quintain's sack lies on the arm), 0 lights in the GLB (Neon only), <= 7000 triangles.

Axes: 1 unit = 1 stud, Z up, front = -Y, pivot = middle of the yard at the sand level (z 0). GLB exported Y up.
Meshes `prb_<material>__<RobloxMaterial>` (one mesh per material).

    python3 art/zespol/miasto/plac-proby/build.py --version 1|2 [--render 1,2,3] [--samples 24] [--no-glb]
    python3 art/zespol/miasto/plac-proby/build.py --version 1|2 --karta     (montage vN_karta.jpg from the renders)
    extra check shots: --render c1,c2 (close-ups of the quintains / mannequins, not delivered)

Helpers (poly / beam / lathe / tube / fire basket ...) adapted from art/zespol/miasto/wartownia/build.py.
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


# STYL C palette (docs/wyglad/STYL.md); stone old and dirty (3 warm greys, a darker footing), dark uneven wood
mat('kamien', 'Slate', '#7E776C', 0.9)
mat('kamien_ciemny', 'Slate', '#6A6359', 0.92)
mat('kamien_jasny', 'Slate', '#8C857A', 0.9)
mat('kamien_cokol', 'Slate', '#55504A', 0.95)
mat('fuga', 'Slate', '#3E3A36', 0.97)
mat('mech', 'Grass', '#3F5B33', 1.0)
mat('ziemia', 'Ground', '#5F5242', 0.98)           # packed earth of the yard
mat('bloto', 'Mud', '#463C31', 0.98)               # trench bottom
mat('piasek', 'Sand', '#A79E86', 0.98)             # duelling sand
mat('piasek_ciemny', 'Sand', '#8E866F', 0.98)      # trampled sand, rake lines
mat('plyty', 'Slate', '#77736B', 0.95)             # flagstones of the path
mat('belki', 'Wood', '#3B2A1F', 0.88)
mat('drewno', 'Wood', '#4E3A2B', 0.88)
mat('drewno_jasne', 'Wood', '#6E5640', 0.85)       # practice swords, fresh-cut ends
mat('pale', 'Wood', '#4A3828', 0.9)                # palisade logs
mat('deski', 'WoodPlanks', '#4D4136', 0.92)
mat('deski_ciemne', 'WoodPlanks', '#33271E', 0.92)
mat('sloma', 'Grass', '#A8955E', 1.0)              # straw (muted)
mat('sloma_ciemna', 'Grass', '#7D6A42', 1.0)
mat('worek', 'Fabric', '#7E6C52', 0.97)            # sackcloth
mat('sznur', 'Fabric', '#5A4A36', 0.97)
mat('skora', 'Fabric', '#4F3626', 0.9)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zelazo', 'Metal', '#3A3B40', 0.45, 0.85)
mat('stal', 'Metal', '#6E7178', 0.45, 0.6)         # old helmets (dull)
mat('zloto', 'SmoothPlastic', '#C9A050', 0.35, 0.6)
mat('sztandar_cz', 'Fabric', '#7A2B26', 0.95)      # banner red (dark, not saturated)
mat('sztandar_zel', 'Fabric', '#4A4D55', 0.95)     # banner iron grey
mat('tarcza_nieb', 'WoodPlanks', '#2F4652', 0.85)
mat('tarcza_gran', 'WoodPlanks', '#1E2A44', 0.85)
mat('tarcza_cz', 'WoodPlanks', '#6A2A26', 0.85)
mat('tarcza_jasna', 'WoodPlanks', '#B8AE96', 0.88)
mat('zar_ciemny', 'Neon', '#E0662A', 0.6, 0, '#D85A20', 3.4)
mat('ogien', 'Neon', '#FF9A45', 0.6, 0, '#FFA040', 5.0)

if VER >= 3:
    # v3 (critic R15): stone of the kerbs in clearly different shades, darker straw (-25 %), a darker trench bottom,
    # a softer, more orange fire; extra dirt shades for the yard floor and the sand
    for _n, _h in (('kamien', '#78716A'), ('kamien_ciemny', '#5C554C'), ('kamien_jasny', '#968E7F'),
                   ('sloma', '#7E7046'), ('sloma_ciemna', '#5E5032'), ('bloto', '#2F2821'),
                   ('ogien', '#FF8A38'), ('zar_ciemny', '#C4501E')):
        _p = MATS[_n].node_tree.nodes['Principled BSDF']
        _p.inputs['Base Color'].default_value = (*srgb(_h), 1)
        MATS[_n].diffuse_color = (*srgb(_h), 1)
    MATS['ogien'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*srgb('#FF7A2E'), 1)
    MATS['ogien'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.8
    MATS['zar_ciemny'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*srgb('#B8461A'), 1)
    MATS['zar_ciemny'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.4
    mat('ziemia_ciemna', 'Ground', '#4C4135', 0.98)
    mat('ziemia_jasna', 'Ground', '#6C5E4B', 0.98)
    mat('piasek_brudny', 'Sand', '#857B65', 0.98)
    mat('snop', 'Grass', '#7E7046', 1.0)            # mannequin sheaves (straw darkened ~25 %)

if VER >= 4:
    # v4 (critic R15, 2nd note): warm duelling sand, a footing two tones darker, bright straw sheaves with dark ties,
    # light wooden swords on racks lighter than the palisade, stains on the stone
    for _n, _h in (('piasek', '#B39565'), ('piasek_ciemny', '#977A52'), ('piasek_brudny', '#8C7656'),
                   ('kamien_cokol', '#433E38')):
        _p = MATS[_n].node_tree.nodes['Principled BSDF']
        _p.inputs['Base Color'].default_value = (*srgb(_h), 1)
        MATS[_n].diffuse_color = (*srgb(_h), 1)
    mat('snop', 'Grass', '#C8A55A', 1.0)             # straw sheaf (clearly lighter than any wood)
    mat('snop_ciemny', 'Grass', '#A8884A', 1.0)      # flared straw ends
    mat('powroslo', 'Fabric', '#3A2C1C', 0.97)       # dark straw-rope ties
    mat('miecz', 'Wood', '#BE9A68', 0.8)             # practice swords (light ash)
    mat('stojak', 'Wood', '#86684A', 0.85)           # rack timber (lighter than the palisade)
    mat('zaciek', 'Slate', '#3B362F', 0.97)          # water stains down the stone
if VER >= 5:
    mat('dachowka', 'Slate', '#4B3A35', 0.85)        # R38: brown roofs of the watchtowers, red only on the banners

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}        # material -> [verts, faces]
FIRES = []      # warm points for the render's fill lights (render only, the GLB has no lights)
SECTIONS = []


def tri_now():
    return sum(sum(len(f) - 2 for f in g[1]) for g in GEO.values())


def sec(name):
    SECTIONS.append((name, tri_now()))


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
    """Thin two-sided plate (flags): the outline offset +-t along nrm."""
    nrm = Vector(nrm).normalized()
    for sg in (1, -1):
        poly(m, [Vector(p) + nrm * t * sg for p in pts], nrm * sg)


def plate(m, pts, nrm, t):
    """Closed plate: polygon pts (in a plane with normal nrm) extruded by t along nrm (front at +t)."""
    nrm = Vector(nrm).normalized()
    P = [Vector(p) for p in pts]
    poly(m, [p + nrm * t for p in P], nrm)
    poly(m, P, -nrm)
    c = sum(P, Vector()) / len(P)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        mid = (a + b) / 2
        poly(m, [a, b, b + nrm * t, a + nrm * t], mid - c)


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


def lathe(m, loc, prof, segs=8, cap0=True, cap1=True, a0=0.0, rot=(0, 0, 0), sx=1.0, sy=1.0, vj=0.0, vrng=None):
    """prof: [(r, z)] bottom to top, revolved round local z (optionally squashed by sx, sy); vj: per-vertex radial
    jitter (uneven lumps, v3 straw sheaves)."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r < 1e-4:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            q = [r * (1 + (vrng.uniform(-vj, vj) if vj else 0.0)) for i in range(segs)]
            rings.append([bm.verts.new((sx * q[i] * math.cos(a0 + 2 * math.pi * i / segs),
                                        sy * q[i] * math.sin(a0 + 2 * math.pi * i / segs), z)) for i in range(segs)])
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


def blob(m, c, r, u=8, v=5, rot=(0, 0, 0), jitter=0.0, seed=0, zcut=None):
    """Lumpy ellipsoid (straw heads, sacks, hay)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    rr = random.Random(seed)
    for q in bm.verts:
        if jitter:
            q.co *= 1.0 + rr.uniform(-jitter, jitter)
        if zcut is not None:
            q.co.z = max(q.co.z, zcut)
        q.co = Vector((q.co.x * r[0], q.co.y * r[1], q.co.z * r[2]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.transform(bm, matrix=xform(c, rot), verts=bm.verts)
    put_bm(m, bm)


def jit(rng, s=0.06):
    return rng.uniform(-s, s)


def transformed(M, fn, *a, **k):
    """Run a builder at the origin, then move everything it added by matrix M."""
    before = {m: len(g[0]) for m, g in GEO.items()}
    out = fn(*a, **k)
    for m, g in GEO.items():
        for i in range(before.get(m, 0), len(g[0])):
            g[0][i] = M @ g[0][i]
    return out


def place(x, y, yaw, fn, *a, z=0.0, **k):
    return transformed(Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z'), fn, *a, **k)


# ------------------------------------------------------------------------------------------------ ground
def yard_floor(x0, x1, y0, y1, holes, z=-0.04, skirt=-0.9):
    """Packed-earth slab of the yard: top split into rectangles around the rectangular holes (trenches), a skirt
    down the outer edge (the terrace edge)."""
    xs = sorted({x0, x1} | {h[0] for h in holes} | {h[1] for h in holes})
    ys = sorted({y0, y1} | {h[2] for h in holes} | {h[3] for h in holes})
    # merge cells along x for each row band to keep the face count low
    for j in range(len(ys) - 1):
        ya, yb = ys[j], ys[j + 1]
        run = None
        for i in range(len(xs) - 1):
            xa, xb = xs[i], xs[i + 1]
            cx, cy = (xa + xb) / 2, (ya + yb) / 2
            inside = any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes)
            if not inside:
                run = (run[0], xb) if run else (xa, xb)
            if inside or i == len(xs) - 2:
                if run:
                    poly('ziemia', [(run[0], ya, z), (run[1], ya, z), (run[1], yb, z), (run[0], yb, z)], (0, 0, 1))
                run = None
    for (a, b, n) in (((x0, y0), (x1, y0), (0, -1, 0)), ((x1, y0), (x1, y1), (1, 0, 0)),
                      ((x1, y1), (x0, y1), (0, 1, 0)), ((x0, y1), (x0, y0), (-1, 0, 0))):
        poly('kamien_cokol', [(a[0], a[1], skirt), (b[0], b[1], skirt), (b[0], b[1], z), (a[0], a[1], z)], n)


def trench(x0, x1, y0, y1, depth, rng):
    """Shallow trench cut into the yard: plank-lined walls with stakes, muddy bottom with two puddle-dark patches."""
    z0 = -depth
    poly('bloto', [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, 1))
    for (a, b, n) in (((x0, y0), (x1, y0), (0, 1, 0)), ((x1, y0), (x1, y1), (-1, 0, 0)),
                      ((x1, y1), (x0, y1), (0, -1, 0)), ((x0, y1), (x0, y0), (1, 0, 0))):
        zt_ = 0.0 if VER >= 4 else -0.04
        poly('deski_ciemne', [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], zt_), (a[0], a[1], zt_)], n)
    # stakes holding the planks (vertical only), on the long walls
    for x in (x0, x1):
        sg = 1 if x == x0 else -1
        y = y0 + 1.4
        while y < y1 - 0.8:
            bx('belki', x + (0.0 if sg > 0 else -0.22), x + (0.22 if sg > 0 else 0.0), y - 0.13, y + 0.13, z0, 0.28,
               skip=('-z',))
            y += 2.6 + jit(rng, 0.3)
    for k in range(2):
        yy = y0 + (y1 - y0) * (0.3 + 0.4 * k)
        xx = (x0 + x1) / 2 + jit(rng, 0.3)
        pts = [(xx + 0.9 * math.cos(a) * (1 + jit(rng, 0.2)), yy + 1.4 * math.sin(a) * (1 + jit(rng, 0.2)), z0 + 0.02)
               for a in [2 * math.pi * i / 7 for i in range(7)]]
        poly('fuga', pts, (0, 0, 1))


def sand_disc(cx, cy, r, z=0.0, n=28, rng=None, rake=True):
    """Sand of the duelling ring: an n-gon, two trampled patches and rake lines (darker sand, flush)."""
    poly('piasek', [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z)
                    for i in range(n)], (0, 0, 1))
    if rng:
        for (dx, dy, rx, ry, a) in ((-1.8, -1.2, 2.4, 1.5, 0.4), (2.2, 1.6, 1.8, 1.2, -0.6)):
            ca, sa = math.cos(a), math.sin(a)
            pts = []
            for i in range(9):
                t = 2 * math.pi * i / 9
                px, py = rx * math.cos(t) * (1 + jit(rng, 0.15)), ry * math.sin(t) * (1 + jit(rng, 0.15))
                pts.append((cx + dx + px * ca - py * sa, cy + dy + px * sa + py * ca, z + 0.012))
            poly('piasek_ciemny', pts, (0, 0, 1))
    if rake:
        for k in range(3):   # concentric rake arcs near the kerb (thin flat strips)
            rr0 = r - 0.7 - k * 0.55
            a0, a1 = 3.4 + k * 0.3, 5.2 + k * 0.2
            seg = 6
            pts_o = [(cx + (rr0 + 0.07) * math.cos(a0 + (a1 - a0) * i / seg),
                      cy + (rr0 + 0.07) * math.sin(a0 + (a1 - a0) * i / seg), z + 0.01) for i in range(seg + 1)]
            pts_i = [(cx + (rr0 - 0.07) * math.cos(a0 + (a1 - a0) * i / seg),
                      cy + (rr0 - 0.07) * math.sin(a0 + (a1 - a0) * i / seg), z + 0.01) for i in range(seg + 1)]
            for i in range(seg):
                poly('piasek_ciemny', [pts_i[i], pts_o[i], pts_o[i + 1], pts_i[i + 1]], (0, 0, 1))


def kerb_ring(cx, cy, r0, r1, n, z_top, rng, gaps=(), z_base=-0.05):
    """Stone kerb of the ring: n solid blocks (top, both faces, both ends: full core, no lit seams), three stone
    shades, a darker mortar annulus under the joints, a few moss pads. `gaps`: angle ranges left open."""
    poly_r = lambda r, a, z: (cx + r * math.cos(a), cy + r * math.sin(a), z)
    shades = ['kamien', 'kamien_ciemny', 'kamien_jasny', 'kamien', 'kamien_ciemny']
    step = 2 * math.pi / n
    for k in range(n):
        a0 = k * step + 0.012
        a1 = (k + 1) * step - 0.012
        am = (a0 + a1) / 2
        if any(g0 < am < g1 for g0, g1 in gaps):
            continue
        m = shades[rng.randrange(len(shades))]
        zt0 = z_top + jit(rng, 0.07)
        zt1 = z_top + jit(rng, 0.07)
        ri, ro = r0 + jit(rng, 0.05), r1 + jit(rng, 0.06)
        A = [poly_r(ri, a0, z_base), poly_r(ro, a0, z_base), poly_r(ro, a1, z_base), poly_r(ri, a1, z_base)]
        B = [poly_r(ri + 0.06, a0, zt0), poly_r(ro - 0.06, a0, zt0), poly_r(ro - 0.06, a1, zt1),
             poly_r(ri + 0.06, a1, zt1)]
        poly(m, B, (0, 0, 1))
        poly(m, [A[0], A[3], B[3], B[0]], (-math.cos(am), -math.sin(am), 0))
        poly(m, [A[1], A[2], B[2], B[1]], (math.cos(am), math.sin(am), 0))
        poly(m, [A[0], A[1], B[1], B[0]], (math.sin(a0), -math.cos(a0), 0))
        poly(m, [A[3], A[2], B[2], B[3]], (-math.sin(a1), math.cos(a1), 0))
        if VER < 4 and rng.random() < 0.18:
            blob('mech', poly_r((ri + ro) / 2 + 0.25, am + jit(rng, 0.05), z_top - 0.02), (0.45, 0.35, 0.09), 4, 2,
                 rot=(0, 0, am), jitter=0.2, seed=k)
    # mortar annulus seen in the joints
    lathe('fuga', (cx, cy, 0), [(r0 + 0.12, z_top - 0.2), (r1 - 0.12, z_top - 0.2)], n, cap0=False, cap1=False)


def parapet(p0, p1, rng, h=1.25, d=0.95, gap=None):
    """Low terrace parapet: one course of big rough blocks (full boxes, 3 shades), a darker footing course and a
    few moss pads; `gap` = (t0, t1) along the run left open."""
    p0, p1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    L = (p1 - p0).length
    u = (p1 - p0).normalized()
    n = Vector((u.y, -u.x, 0))
    t = 0.0
    shades = ['kamien', 'kamien_ciemny', 'kamien_jasny', 'kamien_ciemny']
    runs = [(0.0, gap[0]), (gap[1], L)] if gap else [(0.0, L)]
    for r0, r1 in runs:   # darker footing course: one continuous strip per run
        a, b = p0 + u * r0, p0 + u * r1
        c = (a + b) / 2
        fz = 0.6 if VER >= 4 else 0.4
        box('kamien_cokol', (c.x, c.y, fz / 2 - 0.05), (r1 - r0, d + 0.18, fz), (0, 0, math.atan2(u.y, u.x)),
            bottom=False)
    while t < L - 0.2:
        ln = min(rng.uniform(2.3, 3.4), L - t)
        if L - t - ln < 0.9:
            ln = L - t
        if gap and gap[0] - 0.05 < t + ln / 2 < gap[1] + 0.05:
            t += ln
            continue
        if gap and t < gap[0] < t + ln:
            ln = gap[0] - t
        a, b = p0 + u * (t + 0.04), p0 + u * (t + ln - 0.04)
        hh = h + jit(rng, 0.12)
        c = (a + b) / 2
        m = shades[rng.randrange(len(shades))]
        zb_ = 0.55 if VER >= 4 else 0.35
        box(m, (c.x, c.y, (hh - zb_) / 2 + zb_), (ln - 0.08, d + jit(rng, 0.06), hh - zb_),
            (0, 0, math.atan2(u.y, u.x)), bottom=False)
        if VER >= 4:
            stains(c, u, n, d, hh, ln, rng)
        elif rng.random() < 0.3:
            blob('mech', (c.x + jit(rng, 0.5), c.y + jit(rng, 0.2), hh + 0.02), (0.55, 0.4, 0.1), 4, 2,
                 rot=(0, 0, math.atan2(u.y, u.x)), jitter=0.2, seed=int(t * 10))
        t += ln


def patch(x, y, rx, ry, m, rng, z=-0.03, yaw=0.0, n=8):
    """Flat worn patch on the yard floor (trampled sand under the quintains, mud by the gate, scuffs)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        px, py = rx * math.cos(t) * (1 + jit(rng, 0.18)), ry * math.sin(t) * (1 + jit(rng, 0.18))
        pts.append((x + px * ca - py * sa, y + px * sa + py * ca, z))
    poly(m, pts, (0, 0, 1))


def flagstones(pts, rng, w=2.2):
    """Irregular flat path stones along a polyline (flush, 0.06 thick)."""
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        L = (b - a).length
        u = (b - a).normalized()
        nn = Vector((-u.y, u.x))
        t = 0.4
        while t < L - 0.4:
            c = a + u * t
            for side in (-0.62, 0.62):
                cc = c + nn * (side * w / 2 + jit(rng, 0.12))
                sx, sy = rng.uniform(0.62, 0.74), rng.uniform(0.5, 0.6)
                yaw = math.atan2(u.y, u.x) + jit(rng, 0.2)
                zs = 0.01 if side < 0 else 0.025
                ca, sa = math.cos(yaw), math.sin(yaw)
                pts_ = []
                for k in range(6):
                    ang = 2 * math.pi * k / 6 + 0.3
                    px, py = sx * math.cos(ang) * (1 + jit(rng, 0.12)), sy * math.sin(ang) * (1 + jit(rng, 0.12))
                    pts_.append((cc.x + px * ca - py * sa, cc.y + px * sa + py * ca, zs))
                poly('plyty', pts_, (0, 0, 1))
            t += 1.75 + jit(rng, 0.1)


# ------------------------------------------------------------------------------------------------ props
def flame_drop(c, r, h, m, lean=(0.0, 0.0), u=5, v=4):
    if VER >= 3:
        u, v = (6, 4) if VER < 5 else (5, 4)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for q in bm.verts:
        x, y, z = q.co
        t = (z + 1.0) / 2.0
        k = 1.0 - (0.45 * max(0.0, z) ** 2.0 if VER >= 3 else 0.72 * max(0.0, z) ** 1.3)
        q.co = Vector((c[0] + x * r * k + lean[0] * t * t, c[1] + y * r * k + lean[1] * t * t, c[2] + t * h))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    put_bm(m, bm)


def fire_basket(x, y, z0=0.0, h=4.0, rng=None, s=1.0):
    """Iron fire basket on three legs over a stone base, a low fire (embers + 4 tongues, Neon)."""
    rng = rng or random.Random(int(x * 13 + y * 7))
    FIRES.append(Vector((x, y, z0 + h + 0.6 * s)))
    lathe('kamien_ciemny', (x, y, z0), [(1.05 * s, -0.3), (1.05 * s, 0.25), (0.8 * s, 0.4)], 6, cap0=False)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        tube('metal', (x + math.cos(a) * 0.95 * s, y + math.sin(a) * 0.95 * s, z0 + 0.3),
             (x + math.cos(a) * 0.45 * s, y + math.sin(a) * 0.45 * s, z0 + h - 1.2 * s), 0.1, 4)
    lathe('metal', (x, y, z0 + h - 1.35 * s), [(0.45 * s, 0), (1.35 * s, 1.0 * s), (1.55 * s, 1.35 * s)], 8,
          cap0=True, cap1=False)
    for k in range(6):   # basket staves (vertical only)
        a = 2 * math.pi * (k + 0.5) / 6
        tube('metal', (x + math.cos(a) * 1.4 * s, y + math.sin(a) * 1.4 * s, z0 + h - 0.4 * s),
             (x + math.cos(a) * 1.62 * s, y + math.sin(a) * 1.62 * s, z0 + h + 0.25 * s), 0.06, 3, caps=False)
    lathe('zar_ciemny', (x, y, z0 + h - 0.15 * s), [(1.35 * s, 0), (1.15 * s, 0.22 * s), (0.5 * s, 0.38 * s),
                                                    (0.0, 0.42 * s)], 8, cap0=True, cap1=False)
    tongues = ((0.0, 1.4, 0.58), (0.62, 0.9, 0.4), (0.6, 0.8, 0.38), (0.66, 0.7, 0.32))
    if VER >= 3:   # softer: one rounded body of flame and three low licks
        tongues = ((0.0, 1.15, 0.78), (0.7, 0.75, 0.45), (0.7, 0.6, 0.42), (0.72, 0.55, 0.4))
    for k, (d, hh, rr_) in enumerate(tongues):
        a = 2 * math.pi * k / 3 + 0.5 + rng.uniform(-0.3, 0.3)
        flame_drop((x + math.cos(a) * d * s, y + math.sin(a) * d * s, z0 + h + 0.05 * s), rr_ * s, hh * s,
                   'ogien', (math.cos(a) * 0.12 + jit(rng, 0.08), math.sin(a) * 0.12 + jit(rng, 0.08)))


def tripod_feet(r_post, z_join, reach, legs=3, a0=0.3, w=0.24, m='belki'):
    """Three slanted legs from the post (at z_join) down to the ground at `reach`: a Y from above, never an X/+."""
    for k in range(legs):
        a = a0 + 2 * math.pi * k / legs
        beam(m, (math.cos(a) * r_post, math.sin(a) * r_post, z_join),
             (math.cos(a) * reach, math.sin(a) * reach, 0.05), w, w, up=(0, 0, 1))


def helmet(kind, c, s=1.0, tilt=(0.0, 0.0)):
    """Old helmets on the mannequins: kettle hat (broad brim), conical helm with a low spike, a skull cap with a mail
    skirt. No nasal bar, no face slits (nothing reads as a cross on a face)."""
    rot = (tilt[0], tilt[1], 0.0)
    G = 6 if VER >= 3 else 7
    if kind == 'kettle':
        lathe('stal', c, [(0.98 * s, -0.02), (0.92 * s, 0.07), (0.52 * s, 0.12), (0.5 * s, 0.42 * s),
                          (0.36 * s, 0.66 * s), (0.0, 0.74 * s)], G, cap0=True, cap1=False, rot=rot)
    elif kind == 'cone':
        lathe('stal', c, [(0.52 * s, -0.02), (0.54 * s, 0.12), (0.47 * s, 0.4 * s), (0.22 * s, 0.75 * s),
                          (0.0, 1.0 * s)], G, cap0=True, cap1=False, rot=rot)
        lathe('zelazo', c, [(0.56 * s, 0.0), (0.56 * s, 0.13)], G, cap0=False, cap1=False, rot=rot)
    else:   # skull cap + mail skirt
        lathe('zelazo', (c[0], c[1], c[2] - 0.45 * s), [(0.6 * s, 0.0), (0.53 * s, 0.45 * s)], G, cap0=False,
              cap1=False, rot=rot)
        lathe('stal', c, [(0.52 * s, 0.0), (0.5 * s, 0.25 * s), (0.32 * s, 0.52 * s), (0.0, 0.6 * s)], G, cap0=True,
              cap1=False, rot=rot)


def mannequin(rng, helm='kettle', tabard=None, lean=0.0):
    """Straw mannequin at the origin, facing -Y: a post on three slanted feet, a straw bundle body tied with two
    ropes, a straw head with an old helmet, straw arms hanging DOWN beside the body (no horizontal bar)."""
    tripod_feet(0.14, 1.1, 1.25, a0=rng.uniform(0, 2))
    tube('belki', (0, 0, 0.0), (0, 0, 2.2), 0.17, 6, caps=False)
    zb = 1.85
    body = [(0.42, zb), (0.66, zb + 0.35), (0.78, zb + 1.2), (0.74, zb + 1.95), (0.55, zb + 2.35), (0.2, zb + 2.5)]
    lathe('sloma', (0, 0, 0), [(r * (1 + jit(rng, 0.04)), z) for r, z in body], 7, cap0=True, cap1=True,
          rot=(lean, 0, 0), sy=0.8)
    # rope ties (thin rings slightly proud of the straw)
    for zz, rr in ((zb + 0.55, 0.74), (zb + 1.6, 0.8)):
        lathe('sznur', (0, 0, 0), [(rr, zz - 0.07), (rr + 0.02, zz + 0.07)], 7, cap0=False, cap1=False,
              rot=(lean, 0, 0), sy=0.8)
    # straw skirt (loose ends below the bottom tie)
    lathe('sloma_ciemna', (0, 0, 0), [(0.62, zb - 0.35), (0.45, zb + 0.15)], 7, cap0=False, cap1=False,
          rot=(lean, 0, 0), sy=0.85)
    top = Matrix.Rotation(lean, 4, 'X') @ Vector((0, 0, zb + 2.5))
    head_c = top + Vector((0, 0, 0.5))
    # head: a stuffed sackcloth bag tied at the neck (reads as a dummy, not a face)
    blob('worek', tuple(head_c), (0.46, 0.42, 0.52), 6, 4, jitter=0.08, seed=rng.randrange(999))
    lathe('sznur', tuple(head_c - Vector((0, 0, 0.5))), [(0.22, -0.02), (0.26, 0.1)], 6, cap0=False, cap1=False)
    helmet(helm, tuple(head_c + Vector((0, 0, 0.12))), 1.0, (jit(rng, 0.12), jit(rng, 0.15)))
    # arms: straw bundles from the shoulders hanging down and a little forward
    for sx in (-1, 1):
        sh = Matrix.Rotation(lean, 4, 'X') @ Vector((sx * 0.74, 0.0, zb + 2.05))
        el = sh + Vector((sx * 0.22, -0.12 + jit(rng, 0.08), -0.9))
        hd = el + Vector((sx * 0.05, -0.2 + jit(rng, 0.1), -0.75))
        tube('sloma', sh, el, 0.24, 5, caps=False, r1=0.2)
        tube('sloma', el, hd, 0.2, 5, caps=False, r1=0.15)
        lathe('sloma_ciemna', tuple(hd), [(0.15, 0.0), (0.24, -0.35)], 5, cap0=False, cap1=False)
    if tabard:   # a torn cloth tabard wrapped round the front of the bundle (4 curved panels, ragged hem)
        f = Matrix.Rotation(lean, 4, 'X')
        angs = [-1.05, -0.5, 0.0, 0.5, 1.05]
        hem = [zb + 0.2, zb + 0.4, zb + 0.12, zb + 0.36, zb + 0.24]
        P = lambda a, z, k=1.0: f @ Vector((0.83 * math.sin(a) * k, -0.67 * math.cos(a) * k, z))
        for i in range(4):
            a0, a1 = angs[i], angs[i + 1]
            poly(tabard, [P(a0, hem[i]), P(a1, hem[i + 1]), P(a1, zb + 2.1, 0.92), P(a0, zb + 2.1, 0.92)],
                 tuple(P((a0 + a1) / 2, 0) - P((a0 + a1) / 2, 0, 0.5)))


def quintain(rng, arm_l=2.7, arm_r=2.3, shield_m='tarcza_cz', shield_m2='tarcza_jasna', H=0.0):
    """Turning quintain at the origin, arm along local X on TOP of the post (two ends, nothing hangs):
    a sturdy post on three slanted feet, iron bands, a pivot drum with a cap; on the -X end a heater shield fixed
    upright to the arm (centre at the arm), on the +X end a sand sack LYING on the arm, tied to it."""
    tripod_feet(0.24, 1.35, 1.55, a0=0.5)
    beam('belki', (0, 0, -0.1), (0, 0, 4.9 + H), 0.55, 0.55)
    for zz in (1.2, 4.4 + H):
        bx('zelazo', -0.31, 0.31, -0.31, 0.31, zz, zz + 0.16, skip=())
    z_arm = 5.45 + H
    lathe('zelazo', (0, 0, 4.9 + H), [(0.45, 0.0), (0.45, 0.32), (0.4, 0.36)], 8, cap0=True, cap1=False)
    lathe('belki', (0, 0, 5.26 + H), [(0.4, 0.0), (0.42, 0.42)], 8, cap0=False, cap1=False)
    lathe('zelazo', (0, 0, 5.68 + H), [(0.46, 0.0), (0.46, 0.1), (0.3, 0.32), (0.0, 0.45)], 8, cap0=True,
          cap1=False)
    beam('drewno', (-arm_l, 0, z_arm), (arm_r, 0, z_arm), 0.36, 0.36)
    for xx in (-arm_l + 0.5, arm_r - 0.4):
        bx('zelazo', xx - 0.08, xx + 0.08, -0.21, 0.21, z_arm - 0.21, z_arm + 0.21, skip=())
    # shield on the -X end: upright heater shield in the XZ plane (faces -Y and +Y), its centre on the arm line
    sx0 = -arm_l + 0.35
    o = [(-0.95, 1.15), (0.95, 1.15), (0.95, 0.2), (0.65, -0.65), (0.0, -1.2), (-0.65, -0.65), (-0.95, 0.2)]
    sc = 0.8
    P = lambda x, z, y: (sx0 + x * sc, y, z_arm + 0.1 + z * sc)
    plate('zelazo', [P(x * 1.06, z * 1.05, 0.12) for x, z in o], (0, -1, 0), 0.24)
    poly(shield_m, [P(x, z, -0.14) for x, z in o], (0, -1, 0))
    poly(shield_m, [P(x, z, 0.14) for x, z in o], (0, 1, 0))
    # per-pale halves (the right half lighter): plain division, no cross
    half = [(0.0, 1.15), (0.95, 1.15), (0.95, 0.2), (0.65, -0.65), (0.0, -1.2)]
    poly(shield_m2, [P(x, z, -0.16) for x, z in half], (0, -1, 0))
    poly(shield_m2, [P(-x, z, 0.16) for x, z in half], (0, 1, 0))
    blob('zelazo', P(0.0, 0.2, -0.18), (0.2, 0.08, 0.2), 6, 3)   # boss
    # sack on the +X end, lying on the arm and tied to it with two ropes
    sx1 = arm_r - 0.8
    blob('worek', (sx1, 0.0, z_arm + 0.42), (0.85, 0.62, 0.55), 8, 5, jitter=0.07, seed=rng.randrange(999),
         zcut=-0.62)
    blob('worek', (sx1 + 0.75, 0.05, z_arm + 0.62), (0.22, 0.24, 0.3), 5, 3, jitter=0.1, seed=3)   # gathered neck
    bx('sznur', sx1 - 0.1, sx1 + 0.1, -0.64, 0.64, z_arm + 0.62, z_arm + 0.9, skip=('-z',))   # strap over the top


def practice_sword(base, lean=(0.0, 0.0), L=2.3):
    """Wooden waster standing blade UP: pommel on the rack's foot board, grip, a ROUND guard (a disc, not a bar),
    a tapered wooden blade with a blunt rounded point."""
    b = Vector(base)
    d = Vector((lean[0], lean[1], 1.0)).normalized()
    if VER < 3:   # v3: the pommel sits hidden in the foot board
        lathe('skora', tuple(b), [(0.13, 0.0), (0.0, 0.17)], 4, cap0=True, cap1=False)
    tube('skora', b + d * 0.12, b + d * 0.72, 0.07, 4, caps=False)
    g = b + d * 0.72
    rot = d.to_track_quat('Z', 'Y').to_euler()
    lathe('drewno', tuple(g), [(0.26, 0.0), (0.26, 0.08)], 6, cap0=False, cap1=True, rot=tuple(rot))
    tip = g + d * L
    beam('drewno_jasne', g + d * 0.08, tip - d * 0.25, 0.26 if VER >= 3 else 0.2, 0.09, up=(0, -1, 0))
    tube('drewno_jasne', tip - d * 0.25, tip, 0.09, 4, caps=False, r1=0.03)


def sword_rack(rng, w=3.4, n=5, L=(2.05, 2.4)):
    """Free-standing rack at the origin (front -Y): two low posts on short feet, a foot board with the pommels and
    a slotted board at guard height that hides the grips and the guards; above it only the blades rise (a comb,
    no rail crossing the blades). All swords blade UP."""
    for xx in (-w / 2, w / 2):
        beam('belki', (xx, 0, -0.05), (xx, 0, 1.55), 0.32, 0.32)
        beam('belki', (xx, -0.55, 0.12), (xx, 0.55, 0.12), 0.28, 0.24)
    bx('deski', -w / 2, w / 2, -0.4, 0.4, 0.2, 0.42, skip=('-z',))
    bx('deski_ciemne', -w / 2 - 0.2, w / 2 + 0.2, -0.3, 0.25, 0.6, 0.94 if VER >= 3 else 1.08, skip=())
    for k in range(n):
        x = -w / 2 + w * (k + 0.5) / n + jit(rng, 0.06)
        practice_sword((x, -0.05 + jit(rng, 0.04), 0.42), (jit(rng, 0.04), 0.03 + jit(rng, 0.02)),
                       L=rng.uniform(*L))


HEATER = [(-1.0, 1.15), (1.0, 1.15), (1.0, 0.2), (0.7, -0.68), (0.0, -1.25), (-0.7, -0.68), (-1.0, 0.2)]


def heater_shield(c, n, s, design, c1, c2):
    """Heraldic heater shield (iron-rimmed wooden plate) at c facing n. Designs: plain divisions only
    (per pale, per fess, chevron, bend, chief with a roundel, bordure) - never a cross or saltire."""
    n = Vector(n).normalized()
    up = Vector((0, 0, 1))
    u = up.cross(n).normalized() * -1   # right as seen from the front
    C = Vector(c)
    P = lambda x, z, d: C + u * (x * s) + up * (z * s) + n * d
    plate('zelazo', [P(x * 1.07, z * 1.06 - 0.02, -0.1) for x, z in HEATER], n, 0.12)
    poly(c1, [P(x, z, 0.04) for x, z in HEATER], n)
    D = 0.06
    if design == 'pale':
        poly(c2, [P(x, z, D) for x, z in [(0.0, 1.15), (1.0, 1.15), (1.0, 0.2), (0.7, -0.68), (0.0, -1.25)]], n)
    elif design == 'fess':
        poly(c2, [P(x, z, D) for x, z in [(-1.0, 0.2), (1.0, 0.2), (0.7, -0.68), (0.0, -1.25), (-0.7, -0.68)]], n)
    elif design == 'chevron':
        poly(c2, [P(x, z, D) for x, z in [(-1.0, -0.15), (0.0, 0.62), (1.0, -0.15), (1.0, 0.32), (0.0, 1.05),
                                          (-1.0, 0.32)]], n)
    elif design == 'bend':
        poly(c2, [P(x, z, D) for x, z in [(-1.0, 0.75), (-0.62, 1.15), (1.0, -0.05), (0.82, -0.45)]], n)
    elif design == 'chief':
        poly(c2, [P(x, z, D) for x, z in [(-1.0, 0.55), (1.0, 0.55), (1.0, 1.15), (-1.0, 1.15)]], n)
        poly('zloto', [P(0.36 * math.cos(a), -0.15 + 0.36 * math.sin(a), D) for a in
                       [2 * math.pi * i / 8 for i in range(8)]], n)
    elif design == 'bordure':
        poly(c2, [P(x * 0.72, z * 0.72 - 0.02, D) for x, z in HEATER], n)
        poly('zloto', [P(0.0, 0.55, D + 0.01), P(0.3, 0.05, D + 0.01), P(0.0, -0.45, D + 0.01),
                       P(-0.3, 0.05, D + 0.01)], n)   # a lozenge (the town's rhomb)


def round_shield(c, n, r, c1, c2):
    """Round shield, per-pale halves, iron rim and boss."""
    n = Vector(n).normalized()
    up = Vector((0, 0, 1))
    u = up.cross(n).normalized() * -1
    C = Vector(c)
    P = lambda a, rr, d: C + u * (rr * math.cos(a)) + up * (rr * math.sin(a)) + n * d
    N = 10
    plate('zelazo', [P(2 * math.pi * i / N, r * 1.07, -0.1) for i in range(N)], n, 0.12)
    poly(c1, [P(2 * math.pi * i / N, r, 0.04) for i in range(N)], n)
    poly(c2, [P(-math.pi / 2 + math.pi * i / 5, r, 0.06) for i in range(6)], n)
    blob('zelazo', tuple(C + n * 0.1), (0.25, 0.25, 0.25), 6, 3, rot=tuple(n.to_track_quat('Z', 'Y').to_euler()),
         zcut=0.0)


def palisade(p0, p1, rng, h=7.0, r=0.42, rails=(1.6, 5.2), inner=(0, 0, 1)):
    """Pointed log palisade from p0 to p1; two horizontal rails on the inner side (only horizontals, logs
    vertical: a fence, no single cross), logs of varying height and slight lean."""
    p0, p1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    L = (p1 - p0).length
    u = (p1 - p0).normalized()
    nin = Vector(inner).normalized()
    k = 0
    t = r
    while t <= L - r + 0.01:
        c = p0 + u * t
        hh = h + jit(rng, 0.45)
        lean = Vector((jit(rng, 0.05), jit(rng, 0.05), 0))
        rr = r * (1 + jit(rng, 0.1))
        lathe('pale', tuple(c), [(rr, -0.3), (rr * 0.95, hh), (0.0, hh + 0.85)], 4 if VER >= 3 else 5, cap0=False,
              cap1=False,
              a0=rng.uniform(0, 1), rot=(lean.y, -lean.x, 0))
        t += 2 * r * 0.98
        k += 1
    for zr in rails:
        sg = 1 if VER < 5 else -1   # v5: rails on the OUTER side (no rail runs across the shields or behind poles)
        a = p0 + nin * (r + 0.18) * sg
        b = p1 + nin * (r + 0.18) * sg
        beam('belki', (a.x, a.y, zr), (b.x, b.y, zr), 0.34, 0.4, up=(0, 0, 1))
    # a few raking props on the outside (diagonal shores, each a single slanted beam, no crossing)
    t = 3.0
    while t < L - 2.0:
        c = p0 + u * t
        o = c - nin * 2.2
        beam('belki', (c.x - nin.x * 0.45, c.y - nin.y * 0.45, 4.6), (o.x, o.y, 0.0), 0.3, 0.3)
        t += 7.5 if VER < 5 else 9.5
    return k


def banner_pole(base, h=9.5, dirx=(1, 0, 0), L=2.6, drop=4.2, rng=None):
    """Tall pole with a banner fixed ALONG the pole (laced at its whole inner edge, flying to one side), red field
    with an iron-grey band and a swallow tail; a gilded knob on top. Nothing hangs from an arm."""
    b = Vector(base)
    d = Vector(dirx).normalized()
    side = Vector((-d.y, d.x, 0))
    tube('belki', b, b + Vector((0, 0, h)), 0.13, 6, caps=False, r1=0.1)
    lathe('zloto', tuple(b + Vector((0, 0, h))), [(0.0, -0.05), (0.2, 0.12), (0.0, 0.34)], 6, cap0=False,
          cap1=False)
    z1 = b.z + h - 0.35
    z0 = z1 - drop
    sway = lambda t: side * (0.18 * math.sin(t * math.pi))
    top = [b + d * (L * t) + sway(t) + Vector((0, 0, z1 - b.z - 0.12 * t)) for t in (0.0, 0.5, 1.0)]
    bot = [b + d * (L * t) + sway(t) + Vector((0, 0, z0 - b.z + 0.3 * t)) for t in (0.0, 0.5, 1.0)]
    notch = b + d * (L * 0.72) + sway(0.72) + Vector((0, 0, (z0 + z1) / 2 - b.z + 0.1))
    field = [bot[0], bot[1], bot[2], notch, top[2], top[1], top[0]]
    poly2('sztandar_cz', [p + d * 0.12 for p in field], side, 0.025)
    # iron band across the field (a horizontal stripe only)
    zb0, zb1 = (z0 + z1) / 2 + 0.75, (z0 + z1) / 2 + 1.35
    band = [b + d * 0.12 + Vector((0, 0, zb0 - b.z)), b + d * (L * 0.5) + sway(0.5) + Vector((0, 0, zb0 - b.z)),
            b + d * (L * 0.98) + sway(0.98) + Vector((0, 0, zb0 - b.z + 0.1)),
            b + d * (L * 0.98) + sway(0.98) + Vector((0, 0, zb1 - b.z + 0.1)),
            b + d * (L * 0.5) + sway(0.5) + Vector((0, 0, zb1 - b.z)), b + d * 0.12 + Vector((0, 0, zb1 - b.z))]
    if VER >= 4:
        hem = lambda t, dz: b + d * (L * t) + sway(t) + Vector((0, 0, z0 - b.z + 0.3 * t + dz))
        band = [hem(0.0, 0.0), hem(0.86, 0.0), hem(0.86, 0.55), hem(0.0, 0.55)]   # iron hem along the bottom edge
        band = [p + d * 0.12 for p in band]
    poly2('sztandar_zel', band, side, 0.04)
    for zz in (z0 + 0.15, z1 - 0.15, (z0 + z1) / 2):   # lacing rings
        lathe('zelazo', tuple(b + Vector((0, 0, zz - b.z))), [(0.17, -0.06), (0.17, 0.06)], 5 if VER < 5 else 4, cap0=False,
              cap1=False)


def barrel(x, y, z, h=1.9, r=0.8, water=False):
    lathe('drewno', (x, y, z), [(r * 0.84, 0), (r, h * 0.5), (r * 0.84, h)], 8, cap0=False, cap1=not water)
    for t in (0.16, 0.84):
        rr = r * (0.84 + 0.16 * math.sin(math.pi * t)) + 0.04
        lathe('metal', (x, y, z), [(rr, h * t - 0.08), (rr, h * t + 0.08)], 8, False, False)
    if water:
        lathe('bloto', (x, y, z), [(r * 0.8, h - 0.15), (0.0, h - 0.15)], 8, False, False)


def bench(x0, x1, y, rng):
    """Plank bench on two log stumps."""
    for xx in (x0 + 0.5, x1 - 0.5):
        lathe('drewno', (xx, y, 0), [(0.4, -0.05), (0.38, 1.35)], 6, cap0=False, cap1=False)
    bx('deski', x0, x1, y - 0.55, y + 0.55, 1.35, 1.65, skip=())


def hay_bale(c, yaw, s=(2.0, 1.2, 1.0), rng=None):
    box('sloma', c, s, (0, 0, yaw), bottom=False)
    for t in (-0.25, 0.25):
        ca, sa = math.cos(yaw), math.sin(yaw)
        box('sznur', (c[0] + ca * s[0] * t, c[1] + sa * s[0] * t, c[2]), (0.08, s[1] + 0.04, s[2] + 0.04),
            (0, 0, yaw), bottom=False)


def pole_barrel(x, y, rng, n=5):
    """Barrel with practice staves and spears standing in it (all near vertical, splayed)."""
    barrel(x, y, 0.0, 1.7, 0.7)
    for k in range(n):
        a = 2 * math.pi * k / n + jit(rng, 0.3)
        d = Vector((math.cos(a) * 0.12, math.sin(a) * 0.12, 1.0)).normalized()
        b = Vector((x + math.cos(a) * 0.35, y + math.sin(a) * 0.35, 0.3))
        hh = rng.uniform(4.2, 5.2)
        tube('drewno_jasne' if k % 2 else 'belki', b, b + d * hh, 0.08, 4, caps=False)
        if k % 2 == 0:   # padded end (straw knob) on a stave
            blob('worek', tuple(b + d * hh), (0.22, 0.22, 0.28), 5, 3)


def gate_pillar(x, y, h=3.4, rng=None):
    """Stone gate pillar: three courses, a darker footing, a capstone."""
    bx('kamien_cokol', x - 0.85, x + 0.85, y - 0.85, y + 0.85, -0.1, 0.5)
    zz = 0.5
    for k, m in enumerate(('kamien', 'kamien_ciemny', 'kamien')):
        hh = (h - 0.9) / 3
        o = 0.04 * (k % 2)
        bx(m, x - 0.72 + o, x + 0.72 - o, y - 0.72 + o, y + 0.72 - o, zz, zz + hh - 0.04)
        zz += hh
    bx('kamien_jasny', x - 0.9, x + 0.9, y - 0.9, y + 0.9, zz - 0.04, zz + 0.4)
    if VER < 4:
        blob('mech', (x - 0.3, y + 0.4, zz + 0.4), (0.5, 0.35, 0.1), 5, 3)
    return zz + 0.4


def weapon_wall_rack(c, yaw, rng):
    """A rack of round training shields leaning on a low trestle (props near the palisade)."""
    def f():
        beam('belki', (-1.2, 0.3, 0.0), (-1.2, 0.3, 1.4), 0.22)
        beam('belki', (1.2, 0.3, 0.0), (1.2, 0.3, 1.4), 0.22)
        beam('belki', (-1.4, 0.3, 1.35), (1.4, 0.3, 1.35), 0.24)
        for k, (cm1, cm2) in enumerate((('tarcza_gran', 'tarcza_jasna'), ('tarcza_cz', 'tarcza_nieb'))):
            x = -0.6 + 1.2 * k
            lean = Vector((0, 0.35, 1)).normalized()
            n_ = Vector((0, -1, 0.35)).normalized()
            round_shield((x, 0.05, 0.95), n_, 0.85, cm1, cm2)
    place(c[0], c[1], yaw, f)


def obstacle_hurdle(rng, w=3.4, h=1.3):
    """Log hurdle: two short stakes, the log laid in forks on top (a low fence, not a frame for hanging)."""
    for xx in (-w / 2, w / 2):
        beam('belki', (xx, 0, -0.1), (xx, 0, h + 0.15), 0.3, 0.3)
        if VER < 5:
            bx('zelazo', xx - 0.2, xx + 0.2, -0.2, 0.2, h - 0.1, h + 0.05, skip=())
    tube('drewno', (-w / 2 - 0.5, 0, h + 0.28), (w / 2 + 0.5, 0, h + 0.28), 0.25, 6, caps=True)


def stump(x, y, h, r):
    lathe('drewno', (x, y, 0), [(r * 1.1, -0.1), (r, h)], 6, cap0=False, cap1=False)
    lathe('drewno_jasne', (x, y, 0), [(r * 0.97, h), (0.0, h)], 6, cap0=False, cap1=False)


def balance_log(x, y0, y1, z, rng, mid=True, zb=-1.0):
    """Round balance log along Y over a trench, on A-frame trestles (legs meet UNDER the log, a Lambda, no X)."""
    tube('drewno', (x, y0, z), (x, y1, z + 0.05), 0.3, 8, caps=True)
    for yy in (y0 + 0.4, y1 - 0.4):
        for s in (-1, 1):
            beam('belki', (x + s * 1.1, yy, -0.05), (x + s * 0.12, yy, z - 0.25), 0.24, 0.24)
        bx('belki', x - 0.35, x + 0.35, yy - 0.15, yy + 0.15, z - 0.36, z - 0.22, skip=())
    if mid:
        ym = (y0 + y1) / 2
        beam('belki', (x, ym, zb), (x, ym, z - 0.25), 0.3, 0.3)
        bx('belki', x - 0.35, x + 0.35, ym - 0.15, ym + 0.15, z - 0.36, z - 0.22, skip=())


def climb_wall(rng, w=4.2, h=3.0):
    """Climbing wall at the origin, face -Y: vertical planks, a cap beam, footholds (short battens, horizontal only),
    two single raking shores behind."""
    x = -w / 2
    while x < w / 2 - 0.05:
        pw = min(0.55 + jit(rng, 0.06), w / 2 - x)
        bx('deski' if rng.random() < 0.6 else 'deski_ciemne', x + 0.02, x + pw - 0.02, -0.12, 0.12, -0.1,
           h + jit(rng, 0.08), skip=('-z',))
        x += pw
    beam('belki', (-w / 2 - 0.3, -0.05, h + 0.1), (w / 2 + 0.3, -0.05, h + 0.1), 0.36, 0.3)
    for (xx, zz) in ((-1.2, 0.7), (0.6, 1.3), (-0.4, 1.9), (1.3, 2.3), (-1.5, 2.5)):
        bx('belki', xx - 0.35, xx + 0.35, -0.32, -0.12, zz, zz + 0.16, skip=())
    for xx in (-w / 2 + 0.3, w / 2 - 0.3):
        beam('belki', (xx, 0.15, h - 0.4), (xx, 2.0, -0.05), 0.26, 0.26)


def rope_posts(pts, h=2.1, z0=0.0, skip=()):
    """Short posts at pts with a sagging rope between consecutive posts (a ring rope; spans in `skip` left open)."""
    n = len(pts)
    for p in pts:
        beam('belki', (p[0], p[1], z0 - 0.1), (p[0], p[1], z0 + h), 0.32, 0.32)
        lathe('zelazo', (p[0], p[1], z0 + h), [(0.2, 0.0), (0.0, 0.18)], 4, cap0=True, cap1=False, a0=math.pi / 4)
    for i in range(n):
        if i in skip:
            continue
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % n])
        za = z0 + h - 0.35
        m = (a + b) / 2
        mid = Vector((m.x, m.y, za - 0.45))
        tube('sznur', (a.x, a.y, za), mid, 0.08, 3, caps=False)
        tube('sznur', mid, (b.x, b.y, za), 0.08, 3, caps=False)


def podium(cx, cy, R, H, rng, step_side=-math.pi / 2):
    """Raised octagonal duelling podium: a mortar core, two courses of blocks on every side (3 shades), a coping
    ring, sand on top; three steps on the front side."""
    a0 = math.pi / 8
    V = [Vector((cx + R * math.cos(a0 + i * math.pi / 4), cy + R * math.sin(a0 + i * math.pi / 4), 0)) for i in
         range(8)]
    # core (top hidden under the coping and sand)
    for i in range(8):
        a, b = V[i], V[(i + 1) % 8]
        mid = (a + b) / 2
        out = (mid - Vector((cx, cy, 0))).normalized()
        poly('fuga', [(a.x, a.y, -0.1), (b.x, b.y, -0.1), (b.x, b.y, H), (a.x, a.y, H)], out)
    shades = ['kamien', 'kamien_ciemny', 'kamien_jasny', 'kamien_ciemny', 'kamien']
    for i in range(8):
        a, b = V[i], V[(i + 1) % 8]
        u = (b - a).normalized()
        out = Vector((u.y, -u.x, 0))
        L = (b - a).length
        for course, (z0, z1) in enumerate(((-0.1, 0.5), (0.5, H - 0.25))):
            cuts = [0.0, L * (0.45 + jit(rng, 0.12)) if course == 0 else L * (0.6 + jit(rng, 0.1)), L]
            for k in range(2):
                t0, t1 = cuts[k] + 0.04, cuts[k + 1] - 0.04
                m = 'kamien_cokol' if course == 0 else shades[rng.randrange(5)]
                p0, p1 = a + u * t0, a + u * t1
                d = 0.14 + jit(rng, 0.04)
                zt = z1 - 0.03 + jit(rng, 0.03)
                q0, q1 = p0 + out * d, p1 + out * d
                poly(m, [(q0.x, q0.y, z0), (q1.x, q1.y, z0), (q1.x, q1.y, zt), (q0.x, q0.y, zt)], out)
                poly(m, [(p0.x, p0.y, zt), (p1.x, p1.y, zt), (q1.x, q1.y, zt), (q0.x, q0.y, zt)], (0, 0, 1))
                poly(m, [(p0.x, p0.y, z0), (q0.x, q0.y, z0), (q0.x, q0.y, zt), (p0.x, p0.y, zt)], -u)
                poly(m, [(p1.x, p1.y, z0), (q1.x, q1.y, z0), (q1.x, q1.y, zt), (p1.x, p1.y, zt)], u)
    # coping: 8 slabs proud of the wall, sand inside
    Ri = R - 1.0
    for i in range(8):
        aa, ab = a0 + i * math.pi / 4, a0 + (i + 1) * math.pi / 4
        m = shades[rng.randrange(5)]
        zt = H + 0.08 + jit(rng, 0.04)
        pts_o = [Vector((cx + (R + 0.3) * math.cos(t), cy + (R + 0.3) * math.sin(t), 0)) for t in (aa, ab)]
        pts_i = [Vector((cx + Ri * math.cos(t), cy + Ri * math.sin(t), 0)) for t in (aa, ab)]
        sh = (pts_o[1] - pts_o[0]).normalized() * 0.03
        o0, o1, i0, i1 = pts_o[0] + sh, pts_o[1] - sh, pts_i[0] + sh * 0.8, pts_i[1] - sh * 0.8
        z0 = H - 0.25
        poly(m, [(o0.x, o0.y, zt), (o1.x, o1.y, zt), (i1.x, i1.y, zt), (i0.x, i0.y, zt)], (0, 0, 1))
        mid = (o0 + o1) / 2 - Vector((cx, cy, 0))
        poly(m, [(o0.x, o0.y, z0), (o1.x, o1.y, z0), (o1.x, o1.y, zt), (o0.x, o0.y, zt)], mid)
        poly(m, [(o0.x, o0.y, z0), (o1.x, o1.y, z0), (i1.x, i1.y, z0), (i0.x, i0.y, z0)], (0, 0, -1))
        poly(m, [(i0.x, i0.y, H), (i1.x, i1.y, H), (i1.x, i1.y, zt), (i0.x, i0.y, zt)], -mid)
        if VER < 4 and rng.random() < 0.35:
            c = (o0 + o1 + i0 + i1) / 4
            blob('mech', (c.x, c.y, zt), (0.5, 0.35, 0.09), 5, 3, rot=(0, 0, (aa + ab) / 2), jitter=0.2, seed=i)
    poly('piasek', [(cx + Ri * math.cos(a0 + i * math.pi / 4), cy + Ri * math.sin(a0 + i * math.pi / 4), H)
                    for i in range(8)], (0, 0, 1))
    for (dx, dy, rx, ry) in ((-1.5, -1.0, 2.0, 1.3), (1.8, 1.4, 1.6, 1.1)):
        poly('piasek_ciemny', [(cx + dx + rx * math.cos(t) * (1 + jit(rng, 0.15)), cy + dy + ry * math.sin(t) *
                                (1 + jit(rng, 0.15)), H + 0.012) for t in [2 * math.pi * i / 8 for i in range(8)]],
             (0, 0, 1))
    # steps on the front side (-Y), three treads
    ap = R * math.cos(math.pi / 8)
    yf = cy - ap
    sw = R * 2 * math.sin(math.pi / 8) * 0.95
    for k in range(3):
        zt = H * (k + 1) / 4 + 0.02
        y0 = yf - 0.95 * (3 - k)
        m = ['kamien_ciemny', 'kamien', 'kamien_jasny'][k]
        bx(m, cx - sw / 2 + 0.05 * k, cx + sw / 2 - 0.05 * k, y0, yf + 0.2, -0.1, zt, skip=('-z', '+y'))
    return V


def lean_to_shed(x0, x1, y_back, y_front, z_back, z_front, rng):
    """Lean-to weapon shed against the palisade: three posts, an eave beam, rafters and a plank roof with battens."""
    xs = [x0 + 0.2, (x0 + x1) / 2, x1 - 0.2]
    for xx in xs:
        beam('belki', (xx, y_front + 0.3, -0.1), (xx, y_front + 0.3, z_front - 0.2), 0.42, 0.42)
        beam('belki', (xx, y_front + 0.3, z_front - 1.4), (xx, y_back - 0.2, z_back - 1.4 - 0.3), 0.28, 0.28)
    beam('belki', (x0 - 0.3, y_front + 0.3, z_front - 0.1), (x1 + 0.3, y_front + 0.3, z_front - 0.1), 0.4, 0.4)
    beam('belki', (x0 - 0.3, y_back - 0.2, z_back - 0.1), (x1 + 0.3, y_back - 0.2, z_back - 0.1), 0.35, 0.35)
    t = 0.18
    top = lambda x, y, z: (x, y, z)
    poly('deski_ciemne', [top(x0 - 0.5, y_back, z_back + t), top(x1 + 0.5, y_back, z_back + t),
                          top(x1 + 0.5, y_front - 0.4, z_front + t), top(x0 - 0.5, y_front - 0.4, z_front + t)],
         (0, -0.5, 1))
    poly('deski_ciemne', [top(x0 - 0.5, y_back, z_back), top(x1 + 0.5, y_back, z_back),
                          top(x1 + 0.5, y_front - 0.4, z_front), top(x0 - 0.5, y_front - 0.4, z_front)],
         (0, 0.5, -1))
    poly('deski_ciemne', [top(x0 - 0.5, y_front - 0.4, z_front), top(x1 + 0.5, y_front - 0.4, z_front),
                          top(x1 + 0.5, y_front - 0.4, z_front + t), top(x0 - 0.5, y_front - 0.4, z_front + t)],
         (0, -1, 0))
    x = x0 - 0.2
    while x < x1 + 0.3:   # battens down the slope (parallel, never crossing)
        beam('deski', (x, y_back, z_back + t + 0.04), (x, y_front - 0.35, z_front + t + 0.04), 0.22, 0.1,
             up=(0, -0.5, 1))
        x += 1.1 + jit(rng, 0.1)


# ================================================================================================ v1
def build_v1(rng):
    TR = (8.2, 11.2, -1.0, 11.0)
    yard_floor(-14.0, 14.0, -18.0, 18.0, [TR])
    sec('floor')
    trench(*TR, 0.9, rng)
    balance_log(9.7, -2.2, 12.2, 1.05, rng)
    sec('trench + balance log')
    C = (-3.0, 4.0)
    sand_disc(C[0], C[1], 7.05, 0.0, 28, rng)
    kerb_ring(C[0], C[1], 7.0, 7.9, 30, 0.48, rng, gaps=((-math.pi / 2 - 0.16, -math.pi / 2 + 0.16),))
    sec('ring')
    flagstones([(0.0, -18.0), (-1.2, -10.0), (-3.0, -3.6)], rng)
    patch(-10.6, -13.2, 3.0, 2.6, 'piasek_ciemny', rng, yaw=0.35)
    patch(-8.4, -6.6, 2.6, 2.4, 'piasek_ciemny', rng, yaw=1.25)
    patch(7.4, -10.4, 6.4, 1.9, 'piasek_ciemny', rng)
    patch(-2.5, -15.8, 2.6, 1.3, 'bloto', rng, yaw=0.2)
    patch(3.2, -16.4, 1.8, 1.0, 'bloto', rng, yaw=-0.3)
    patch(-11.5, 10.5, 2.0, 3.0, 'mech', rng)
    patch(11.8, 15.8, 1.8, 2.2, 'mech', rng)
    sec('path + patches')
    parapet((-14.45, -18.45), (-14.45, 18.45), rng)
    parapet((-14.9, 18.45), (13.6, 18.45), rng)
    parapet((-14.9, -18.45), (13.6, -18.45), rng, gap=(14.9 - 5.0, 14.9 + 5.0))
    sec('parapets')
    nlogs = palisade((13.95, -18.6), (13.95, 18.9), rng, h=6.8, inner=(-1, 0, 0))
    sec('palisade')
    designs = [('heater', 'pale', 'tarcza_cz', 'tarcza_jasna'), ('round', None, 'tarcza_gran', 'tarcza_jasna'),
               ('heater', 'chevron', 'tarcza_gran', 'zloto'), ('heater', 'chief', 'tarcza_cz', 'sztandar_zel'),
               ('round', None, 'tarcza_cz', 'tarcza_nieb'), ('heater', 'bend', 'tarcza_nieb', 'tarcza_jasna'),
               ('heater', 'bordure', 'tarcza_cz', 'tarcza_gran')]
    for k, (kind, des, c1, c2) in enumerate(designs):
        y = -15.0 + k * 4.85
        z = 4.3 + (0.35 if k % 2 else 0.0)
        if kind == 'heater':
            heater_shield((13.35, y, z), (-1, 0, 0), 0.85, des, c1, c2)
        else:
            round_shield((13.35, y, z), (-1, 0, 0), 0.95, c1, c2)
    sec('shields')
    ztop = gate_pillar(-5.9, -18.45, 3.4, rng)
    gate_pillar(5.9, -18.45, 3.4, rng)
    banner_pole((-5.9, -18.45, ztop), 7.2, (-1, 0, 0), 2.4, 3.8)
    banner_pole((5.9, -18.45, ztop), 7.2, (1, 0, 0), 2.4, 3.8)
    banner_pole((-11.2, 12.6, 0.0), 10.0, (1, 0.25, 0), 2.6, 4.4)
    banner_pole((5.4, 12.6, 0.0), 10.0, (-1, 0.25, 0), 2.6, 4.4)
    sec('pillars + banners')
    fire_basket(-6.6, -15.4, 0.0, 3.8, rng, 0.9)
    fire_basket(6.6, -15.4, 0.0, 3.8, rng, 0.9)
    sec('fire baskets')
    place(-10.6, -13.2, 0.35, quintain, rng, shield_m='tarcza_cz', shield_m2='tarcza_jasna')
    place(-8.4, -6.6, 1.25, quintain, rng, 2.5, 2.2, shield_m='tarcza_gran', shield_m2='tarcza_jasna', H=-0.6)
    sec('quintains')
    helms = ['kettle', 'cone', 'mail', 'kettle']
    tabs = [None, 'sztandar_cz', None, None]
    for k in range(4):
        x = 3.4 + k * 2.65
        place(x, -10.6 + jit(rng, 0.3), jit(rng, 0.25), mannequin, rng, helms[k], tabs[k],
              lean=[0.0, 0.08, -0.05, 0.12][k])
    sec('mannequins')
    place(-5.6, 16.2, 0.0, sword_rack, rng)
    place(1.2, 16.2, 0.05, sword_rack, rng, 3.0, 4)
    weapon_wall_rack((8.3, 16.6), 0.0, rng)
    sec('sword racks + shield trestle')
    place(-12.7, 3.2, math.pi / 2, bench, -1.6, 1.6, 0.0, rng)
    barrel(-12.6, 7.6, 0.0, 1.8, 0.75, water=True)
    pole_barrel(-12.5, 14.6, rng)
    hay_bale((12.0, -15.6, 0.5), 0.1)
    hay_bale((11.6, -14.0, 0.5), -0.2, (1.8, 1.2, 1.0))
    hay_bale((11.9, -14.9, 1.5), 0.3, (1.9, 1.1, 0.95))
    sec('props')
    return dict(ring=C, logs=nlogs)


# ================================================================================================ v2
def build_v2(rng):
    TR = (-12.3, -9.3, 1.0, 10.0)
    yard_floor(-14.0, 14.0, -18.0, 18.0, [TR])
    sec('floor')
    # sand lanes: obstacle track (west) and the charging lane (east), flush darker sand
    poly('piasek_ciemny', [(-13.6, -16.5, 0.0), (-7.6, -16.5, 0.0), (-7.6, 15.8, 0.0), (-13.6, 15.8, 0.0)], (0, 0, 1))
    poly('piasek', [(7.6, -17.0, 0.0), (13.4, -17.0, 0.0), (13.4, -1.6, 0.0), (7.6, -1.6, 0.0)], (0, 0, 1))
    for k in range(3):   # hoof / foot tracks: thin trampled strips in the lane
        x = 9.4 + k * 1.2 + jit(rng, 0.2)
        poly('piasek_ciemny', [(x - 0.25, -16.5, 0.01), (x + 0.25, -16.5, 0.01), (x + 0.3 + jit(rng, 0.3), -2.0, 0.01),
                               (x - 0.2, -2.0, 0.01)], (0, 0, 1))
    trench(*TR, 0.9, rng)
    balance_log(-10.8, 0.0, 11.0, 1.0, rng)
    sec('floor lanes + trench')
    for yy in (-14.0, -10.4):
        place(-10.6, yy, jit(rng, 0.05), obstacle_hurdle, rng)
    for k, (dx, yy) in enumerate(((-1.1, -7.2), (0.9, -5.6), (-1.0, -4.0), (1.0, -2.4), (-0.6, -0.9))):
        stump(-10.6 + dx, yy, 0.55 + 0.25 * (k % 3), 0.48)
    place(-10.6, 13.2, 0.0, climb_wall, rng)
    sec('obstacle track')
    PC = (1.6, 7.0)
    V = podium(PC[0], PC[1], 7.1, 1.35, rng)
    sec('podium')
    # rope ring on the coping corners, open over the steps (front span = vertices 5..6 with a0 = pi/8)
    Vr = [(PC[0] + 6.6 * math.cos(math.pi / 8 + i * math.pi / 4), PC[1] + 6.6 * math.sin(math.pi / 8 + i * math.pi / 4))
          for i in range(8)]
    rope_posts(Vr, 2.2, 1.4, skip=(5,))
    sec('rope ring')
    parapet((-14.45, -18.45), (-14.45, 18.0), rng)
    parapet((14.45, -18.45), (14.45, 18.0), rng)
    parapet((-14.9, -18.45), (14.9, -18.45), rng, gap=(14.9 - 4.4, 14.9 + 4.4))
    sec('parapets')
    nlogs = palisade((-14.9, 18.1), (14.9, 18.1), rng, h=6.8, r=0.45, inner=(0, -1, 0))
    sec('palisade')
    designs = [('heater', 'chevron', 'tarcza_cz', 'tarcza_jasna'), ('round', None, 'tarcza_gran', 'tarcza_jasna'),
               ('heater', 'pale', 'tarcza_gran', 'tarcza_cz'), ('heater', 'fess', 'tarcza_cz', 'sztandar_zel'),
               ('heater', 'bordure', 'tarcza_nieb', 'tarcza_cz'), ('round', None, 'tarcza_cz', 'tarcza_nieb')]
    for k, (kind, des, c1, c2) in enumerate(designs):
        x = [-12.4, -9.0, -5.6, -2.2, 11.2, 13.0][k]
        z = 4.3 + (0.35 if k % 2 else 0.0)
        if kind == 'heater':
            heater_shield((x, 17.55, z), (0, -1, 0), 0.85, des, c1, c2)
        else:
            round_shield((x, 17.55, z), (0, -1, 0), 0.9 if k < 5 else 0.75, c1, c2)
    sec('shields')
    lean_to_shed(0.6, 9.6, 17.55, 14.6, 5.9, 4.2, rng)
    place(3.0, 16.4, 0.0, sword_rack, rng, 3.2, 5)
    place(7.3, 16.4, 0.0, sword_rack, rng, 3.0, 4)
    sec('shed + racks')
    ztop = gate_pillar(-5.3, -18.45, 3.4, rng)
    gate_pillar(5.3, -18.45, 3.4, rng)
    banner_pole((-5.3, -18.45, ztop), 7.2, (-1, 0, 0), 2.4, 3.8)
    banner_pole((5.3, -18.45, ztop), 7.2, (1, 0, 0), 2.4, 3.8)
    a_l, a_r = math.pi / 8 + 3 * math.pi / 4, math.pi / 8 + 0 * math.pi / 4
    for a, dx in ((math.pi / 8 + 2 * math.pi / 4, -1), (math.pi / 8 + 1 * math.pi / 4, 1)):
        banner_pole((PC[0] + 5.6 * math.cos(a) + dx * 2.2, PC[1] + 5.6 * math.sin(a), 1.4), 9.0,
                    (dx, 0.2, 0), 2.5, 4.2)
    sec('pillars + banners')
    ap = 7.1 * math.cos(math.pi / 8)
    fire_basket(PC[0] - 3.9, PC[1] - ap - 1.6, 0.0, 3.6, rng, 0.85)
    fire_basket(PC[0] + 3.9, PC[1] - ap - 1.6, 0.0, 3.6, rng, 0.85)
    sec('fire baskets')
    place(10.6, -12.6, 0.12, quintain, rng, shield_m='tarcza_cz', shield_m2='tarcza_jasna')
    place(10.4, -5.6, -0.15, quintain, rng, 2.5, 2.2, shield_m='tarcza_gran', shield_m2='tarcza_jasna', H=-0.6)
    sec('quintains')
    helms = ['cone', 'kettle', 'mail', 'kettle']
    tabs = [None, 'sztandar_cz', None, None]
    for k in range(4):
        place(12.0 + jit(rng, 0.2), 1.6 + k * 2.9, -math.pi / 2 + jit(rng, 0.2), mannequin, rng, helms[k], tabs[k],
              lean=[0.06, -0.04, 0.1, 0.0][k])
    sec('mannequins')
    flagstones([(0.0, -18.0), (0.6, -9.0), (1.6, -3.8)], rng)
    patch(-2.6, -15.8, 2.4, 1.2, 'bloto', rng, yaw=0.2)
    patch(12.0, 6.0, 1.5, 6.0, 'piasek_ciemny', rng)
    patch(-4.5, 14.5, 2.2, 1.8, 'mech', rng)
    patch(-6.0, -12.0, 1.8, 2.6, 'mech', rng)
    place(-5.9, 5.0, math.pi / 2, bench, -1.6, 1.6, 0.0, rng)
    barrel(-6.0, 9.4, 0.0, 1.8, 0.75, water=True)
    hay_bale((12.6, -16.4, 0.5), 0.05)
    hay_bale((12.4, -0.6, 0.5), -0.15, (1.8, 1.2, 1.0))
    sec('props')
    return dict(ring=PC, logs=nlogs)


# ================================================================================================ v3 helpers
def quintain_v3(rng, arm_l=1.6, arm_r=2.2, tilt=math.radians(9), shield_m='tarcza_cz', shield_m2='tarcza_jasna',
                H=0.0):
    """v3 quintain at the origin (arm along local X): the post ENDS under the arm on a square pivot (a 1.2 x 1.2
    iron plate with a wooden turning block); the arm LIES on the block, tilted ~9 deg, with ends of unequal length
    (shield end 1.6, sack end 2.2). Nothing rises above the arm at the post: no + / T silhouette from any side."""
    tripod_feet(0.24, 1.35, 1.55, a0=0.5)
    zp = 4.4 + H
    beam('belki', (0, 0, -0.1), (0, 0, zp), 0.55, 0.55)
    for zz in (1.2, zp - 0.5):
        bx('zelazo', -0.31, 0.31, -0.31, 0.31, zz, zz + 0.16, skip=())
    bx('zelazo', -0.6, 0.6, -0.6, 0.6, zp, zp + 0.12, skip=())                  # turning plate 1.2 x 1.2
    bx('belki', -0.45, 0.45, -0.45, 0.45, zp + 0.12, zp + 0.42, skip=('-z',))  # turning block (the pivot)
    d = Vector((math.cos(tilt), 0.0, math.sin(tilt)))
    nz = Vector((-math.sin(tilt), 0.0, math.cos(tilt)))
    c = Vector((0.0, 0.0, zp + 0.42 + 0.2))
    a0, a1 = c - d * arm_l, c + d * arm_r
    beam('drewno', a0, a1, 0.4, 0.4, up=(0, 0, 1))
    for sg in (-1, 1):   # iron cheek plates holding the arm on the block (below the arm's top)
        bx('zelazo', -0.3, 0.3, sg * 0.21 - 0.03, sg * 0.21 + 0.03, zp + 0.3, zp + 0.78, skip=())
    for t in ((-arm_l + 0.35, arm_r - 0.3) if VER < 5 else ()):
        q = c + d * t
        box('zelazo', tuple(q), (0.16, 0.46, 0.46), (0, -tilt, 0))
    # shield at the -X end, upright, faces +-Y (the charge comes along Y); centre on the arm end
    o = [(-0.95, 1.15), (0.95, 1.15), (0.95, 0.2), (0.65, -0.65), (0.0, -1.2), (-0.65, -0.65), (-0.95, 0.2)]
    sc = 0.78
    sx0 = a0 + d * 0.3
    P = lambda x, z, y: (sx0.x + x * sc, y, sx0.z + 0.05 + z * sc)
    plate('zelazo', [P(x * 1.06, z * 1.05, 0.12) for x, z in o], (0, -1, 0), 0.24)
    poly(shield_m, [P(x, z, -0.14) for x, z in o], (0, -1, 0))
    poly(shield_m, [P(x, z, 0.14) for x, z in o], (0, 1, 0))
    half = [(0.0, 1.15), (0.95, 1.15), (0.95, 0.2), (0.65, -0.65), (0.0, -1.2)]
    poly(shield_m2, [P(x, z, -0.16) for x, z in half], (0, -1, 0))
    poly(shield_m2, [P(-x, z, 0.16) for x, z in half], (0, 1, 0))
    blob('zelazo', P(0.0, 0.2, -0.18), (0.2, 0.08, 0.2), 6 if VER < 5 else 4, 3)
    # sand sack LYING on the long (+X) end, following the arm's slope, lashed with two ropes
    sc_ = c + d * (arm_r - 0.85) + nz * 0.55
    blob('worek', tuple(sc_), (0.8, 0.58, 0.5), 8 if VER < 5 else 7, 5 if VER < 5 else 4, rot=(0, -tilt, 0),
         jitter=0.07, seed=rng.randrange(999), zcut=-0.66)
    blob('worek', tuple(sc_ + d * 0.72 + nz * 0.12), (0.22, 0.24, 0.28), 5, 3, jitter=0.1, seed=3)
    for t in (-0.35, 0.3):
        q = sc_ + d * t - nz * 0.08
        box('sznur', tuple(q), (0.1, 1.2, 0.98), (0, -tilt, 0))


TABARD_DESIGNS = ('fess', 'chequy', 'lozenge')


def tabard_v3(zb, field, charge, design, rng):
    """Cloth tabard wrapped round the front of the sheaf (4 curved panels, ragged hem) with
    a plain heraldic charge in red / iron: a fess, chequy 2 x 2 or a lozenge. Never a weapon, never a cross."""
    z_hem, z_top = zb + 0.45, zb + 1.85
    rr = lambda z: 0.88 - 0.12 * (z - z_hem) / (z_top - z_hem)
    SY = 0.85
    P = lambda a, z, k=0.0: Vector(((rr(z) + k) * math.sin(a), -(rr(z) + k) * SY * math.cos(a), z))
    angs = [-1.05, -0.52, 0.0, 0.52, 1.05]
    hem = [z_hem + jit(rng, 0.1) + (0.12 if i in (0, 4) else 0.0) for i in range(5)]
    for i in range(4):
        aa, ab = angs[i], angs[i + 1]
        out = tuple(P((aa + ab) / 2, z_top) - Vector((0, 0, z_top)))
        poly(field, [P(aa, hem[i]), P(ab, hem[i + 1]), P(ab, z_top), P(aa, z_top)], out)

    def ch(pts):   # charge polygon given in (x along the cloth, z), split in thin vertical strips to follow the curve
        xs = sorted({x for x, _ in pts})
        for x0, x1 in zip(xs, xs[1:]):
            pass
        Q = []
        for k in range(len(pts)):
            (xa, za), (xb, zb_) = pts[k], pts[(k + 1) % len(pts)]
            n = max(1, int(abs(xb - xa) / 0.2))
            for j in range(n):
                t = j / n
                x, z = xa + (xb - xa) * t, za + (zb_ - za) * t
                Q.append(P(x / rr(z), z, 0.025))
        mid = sum(Q, Vector()) / len(Q)
        poly(charge, Q, tuple(mid - Vector((0, 0, mid.z))))

    zm = (z_hem + z_top) / 2 + 0.1
    if design == 'fess':
        ch([(-0.78, zm - 0.2), (0.78, zm - 0.2), (0.76, zm + 0.2), (-0.76, zm + 0.2)])
    elif design == 'chequy':
        ch([(-0.44, zm), (0.0, zm), (0.0, zm + 0.5), (-0.44, zm + 0.5)])
        ch([(0.0, zm - 0.5), (0.44, zm - 0.5), (0.44, zm), (0.0, zm)])
    else:
        ch([(0.0, zm - 0.55), (0.34, zm), (0.0, zm + 0.55), (-0.34, zm)])


def mannequin_v3(rng, helm='kettle', tabard=None, lean=0.0):
    """v3 mannequin at the origin, facing -Y: a straw SHEAF on a pole (a lumpy 9-sided cone with uneven bulges,
    flared straw ends at the bottom, tied with three ropes, a straw knot on top under an old helmet), arms as
    loose wisps hanging from the shoulder tie, no hands, no elbows. Pole on three slanted feet, no cross bar."""
    tripod_feet(0.14, 1.1, 1.25, a0=rng.uniform(0, 2))
    tube('belki', (0, 0, 0.0), (0, 0, 2.0), 0.17, 6, caps=False)
    zb = 1.35
    SY = 0.85

    def upper():
        prof = [(0.84, zb - 0.4), (0.5, zb + 0.35), (0.64, zb + 0.85), (0.68, zb + 1.35),
                (0.57, zb + 1.85), (0.44, zb + 2.08), (0.49, zb + 2.38), (0.38, zb + 2.72), (0.12, zb + 3.0)]
        prof = [(r * (1 + jit(rng, 0.05)), z) for r, z in prof]
        lathe('snop', (0, 0, 0), prof, 8, cap0=True, cap1=True, a0=rng.uniform(0, 1), sy=SY, vj=0.08, vrng=rng)
        for zz, r in ((zb + 0.35, 0.57), (zb + 1.12, 0.76), (zb + 2.08, 0.51)):
            lathe('sznur', (0, 0, 0), [(r, zz - 0.07), (r + 0.01, zz + 0.07)], 8, cap0=False, cap1=False, sy=SY)
        helmet(helm, (0, 0, zb + 2.5), 0.95, (jit(rng, 0.12), jit(rng, 0.15)))
        for sx in (-1, 1):   # arm wisps: straight bundles hanging from the shoulder tie, a splayed end
            sh = Vector((sx * 0.5, 0.02, zb + 2.0))
            en = Vector((sx * (0.86 + jit(rng, 0.06)), -0.06 + jit(rng, 0.08), zb + 0.85 + jit(rng, 0.12)))
            tube('snop', sh, en, 0.2, 5, caps=False, r1=0.16)
            dv = (en - sh).normalized()
            tube('sloma_ciemna', en - dv * 0.05, en + dv * 0.38, 0.16, 5, caps=False, r1=0.24)
        if tabard:
            tabard_v3(zb, tabard[0], tabard[1], tabard[2], rng)

    transformed(Matrix.Translation((0, 0, 1.0)) @ Matrix.Rotation(lean, 4, 'X') @ Matrix.Translation((0, 0, -1.0)),
                upper)


def grime(rng, x0, x1, y0, y1, n, mats, z, rmin=0.8, rmax=2.4, avoid=()):
    """Dirt on the yard floor / sand: n irregular flat patches in a few shades."""
    k = 0
    tries = 0
    while k < n and tries < n * 20:
        tries += 1
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if any(a[0] < x < a[1] and a[2] < y < a[3] for a in avoid):
            continue
        patch(x, y, rng.uniform(rmin, rmax), rng.uniform(rmin, rmax) * 0.7, mats[k % len(mats)], rng,
              z=z + 0.002 * (k % 3), yaw=rng.uniform(0, math.pi), n=7)
        k += 1


# ================================================================================================ v3
def build_v3(rng):
    """v3 = v2 'Podest i tor' with the critic's R15 notes: quintains on a pivot under the arm (no cross), straw
    sheaf mannequins with plain tabards, sword racks by the podium steps, a 0.6 deep darker trench, dirtier ground."""
    TR = (-12.3, -9.3, 1.0, 10.0)
    yard_floor(-14.0, 14.0, -18.0, 18.0, [TR])
    grime(rng, -13.8, 13.8, -17.8, 17.8, 13, ('ziemia_ciemna', 'ziemia_jasna', 'bloto'), -0.035, 0.9, 2.6,
          avoid=((-14, -7.4, -16.7, 16), (7.4, 14, -17.2, -1.4), (-6.5, 9.8, -0.5, 14.5), TR))
    sec('floor')
    poly('piasek_ciemny', [(-13.6, -16.5, 0.0), (-7.6, -16.5, 0.0), (-7.6, 15.8, 0.0), (-13.6, 15.8, 0.0)], (0, 0, 1))
    poly('piasek', [(7.6, -17.0, 0.0), (13.4, -17.0, 0.0), (13.4, -1.6, 0.0), (7.6, -1.6, 0.0)], (0, 0, 1))
    for k in range(3):
        x = 9.4 + k * 1.2 + jit(rng, 0.2)
        poly('piasek_ciemny', [(x - 0.25, -16.5, 0.01), (x + 0.25, -16.5, 0.01), (x + 0.3 + jit(rng, 0.3), -2.0, 0.01),
                               (x - 0.2, -2.0, 0.01)], (0, 0, 1))
    grime(rng, 7.9, 13.1, -16.6, -2.0, 5, ('piasek_brudny', 'ziemia_jasna'), 0.012, 0.6, 1.6)
    grime(rng, -13.3, -7.9, -16.2, 15.5, 6, ('piasek_brudny', 'piasek', 'ziemia_ciemna'), 0.006, 0.6, 1.5,
          avoid=(TR,))
    trench(*TR, 0.6, rng)
    balance_log(-10.8, 0.0, 11.0, 1.0, rng, zb=-0.6)
    sec('floor lanes + trench')
    for yy in (-14.0, -10.4):
        place(-10.6, yy, jit(rng, 0.05), obstacle_hurdle, rng)
    for k, (dx, yy) in enumerate(((-1.1, -7.2), (0.9, -5.6), (-1.0, -4.0), (1.0, -2.4), (-0.6, -0.9))):
        stump(-10.6 + dx, yy, 0.55 + 0.25 * (k % 3), 0.48)
    place(-10.6, 13.2, 0.0, climb_wall, rng)
    sec('obstacle track')
    PC = (1.6, 7.0)
    podium(PC[0], PC[1], 7.1, 1.35, rng)
    sec('podium')
    Vr = [(PC[0] + 6.6 * math.cos(math.pi / 8 + i * math.pi / 4), PC[1] + 6.6 * math.sin(math.pi / 8 + i * math.pi / 4))
          for i in range(8)]
    rope_posts(Vr, 2.2, 1.4, skip=(5,))
    sec('rope ring')
    parapet((-14.45, -18.45), (-14.45, 18.0), rng)
    parapet((14.45, -18.45), (14.45, 18.0), rng)
    parapet((-14.9, -18.45), (14.9, -18.45), rng, gap=(14.9 - 4.4, 14.9 + 4.4))
    sec('parapets')
    nlogs = palisade((-14.9, 18.1), (14.9, 18.1), rng, h=6.8, r=0.6, inner=(0, -1, 0))
    sec('palisade')
    designs = [('heater', 'chevron', 'tarcza_cz', 'tarcza_jasna'), ('round', None, 'tarcza_gran', 'tarcza_jasna'),
               ('heater', 'pale', 'tarcza_gran', 'tarcza_cz'), ('heater', 'fess', 'tarcza_cz', 'sztandar_zel'),
               ('heater', 'bordure', 'tarcza_nieb', 'tarcza_cz'), ('round', None, 'tarcza_cz', 'tarcza_nieb')]
    for k, (kind, des, c1, c2) in enumerate(designs):
        x = [-12.4, -9.0, -5.6, -2.2, 11.2, 13.0][k]
        z = 4.3 + (0.35 if k % 2 else 0.0)
        if kind == 'heater':
            heater_shield((x, 17.4, z), (0, -1, 0), 0.85, des, c1, c2)
        else:
            round_shield((x, 17.4, z), (0, -1, 0), 0.9 if k < 5 else 0.75, c1, c2)
    sec('shields')
    lean_to_shed(0.6, 9.6, 17.4, 14.6, 5.9, 4.2, rng)
    weapon_wall_rack((5.0, 16.0), 0.0, rng)
    sec('shed')
    # two sword racks by the podium steps, facing the gate (seen from the entrance), wooden swords blade UP (~2.5)
    place(-4.9, -1.0, 0.22, sword_rack, rng, 3.4, 6, (2.4, 2.6))
    place(8.3, -0.6, -0.22, sword_rack, rng, 3.0, 5, (2.4, 2.6))
    sec('sword racks')
    ztop = gate_pillar(-5.3, -18.45, 3.4, rng)
    gate_pillar(5.3, -18.45, 3.4, rng)
    banner_pole((-5.3, -18.45, ztop), 7.2, (-1, 0, 0), 2.4, 3.8)
    banner_pole((5.3, -18.45, ztop), 7.2, (1, 0, 0), 2.4, 3.8)
    for a, dx in ((math.pi / 8 + 2 * math.pi / 4, -1), (math.pi / 8 + 1 * math.pi / 4, 1)):
        banner_pole((PC[0] + 5.6 * math.cos(a) + dx * 2.2, PC[1] + 5.6 * math.sin(a), 1.4), 9.0,
                    (dx, 0.2, 0), 2.5, 4.2)
    sec('pillars + banners')
    ap = 7.1 * math.cos(math.pi / 8)
    fire_basket(PC[0] - 3.9, PC[1] - ap - 1.6, 0.0, 3.6, rng, 0.85)
    fire_basket(PC[0] + 3.9, PC[1] - ap - 1.6, 0.0, 3.6, rng, 0.85)
    sec('fire baskets')
    Q1, Q2 = 0.12, 0.12 + math.radians(35)
    place(10.6, -12.6, Q1, quintain_v3, rng, shield_m='tarcza_cz', shield_m2='tarcza_jasna')
    place(10.4, -5.9, Q2, quintain_v3, rng, 1.6, 2.2, math.radians(8), shield_m='tarcza_gran',
          shield_m2='tarcza_jasna', H=-0.5)
    sec('quintains')
    helms = ['cone', 'kettle', 'mail', 'kettle']
    tabs = [('sztandar_cz', 'sztandar_zel', 'fess'), ('sztandar_zel', 'sztandar_cz', 'chequy'), None,
            ('sztandar_cz', 'sztandar_zel', 'lozenge')]
    for k in range(4):
        place(12.0 + jit(rng, 0.2), 1.6 + k * 2.9, -math.pi / 2 + jit(rng, 0.2), mannequin_v3, rng, helms[k], tabs[k],
              lean=[0.06, -0.04, 0.1, 0.0][k])
    sec('mannequins')
    flagstones([(0.0, -18.0), (0.6, -9.0), (1.6, -3.8)], rng)
    patch(-2.6, -15.8, 2.4, 1.2, 'bloto', rng, yaw=0.2)
    patch(12.0, 6.0, 1.5, 6.0, 'piasek_brudny', rng)
    patch(-4.5, 14.5, 2.2, 1.8, 'mech', rng)
    patch(-6.0, -12.0, 1.8, 2.6, 'mech', rng)
    place(-5.9, 5.0, math.pi / 2, bench, -1.6, 1.6, 0.0, rng)
    barrel(-6.0, 9.4, 0.0, 1.8, 0.75, water=True)
    hay_bale((12.6, -16.4, 0.5), 0.05)
    sec('props')
    return dict(ring=PC, logs=nlogs, q=(Q1, Q2))


# ================================================================================================ v4 helpers
def stains(c, u, n, d, hh, ln, rng):
    """v4: one or two dark water stains running down a parapet block from its top (thin tapered plates proud of
    both long faces)."""
    for sg in (1, -1):
        if rng.random() < 0.55:
            continue
        t = jit(rng, ln * 0.3)
        w = rng.uniform(0.25, 0.5)
        L_ = rng.uniform(0.5, hh - 0.6)
        f = Vector((c.x, c.y, 0)) + u * t + n * sg * ((d + 0.06) / 2 + 0.012)
        pts = [f - u * w / 2 + Vector((0, 0, hh - 0.02)), f + u * w / 2 + Vector((0, 0, hh - 0.02)),
               f + u * (w * 0.15 + jit(rng, 0.08)) + Vector((0, 0, hh - L_)),
               f - u * (w * 0.2) + Vector((0, 0, hh - L_ * 0.7))]
        poly('zaciek', pts, n * sg)


def podium_stains(cx, cy, R, H, rng, n=7):
    """v4: dark stains down the podium wall faces (below the coping)."""
    a0 = math.pi / 8
    for k in range(n):
        i = (k * 3 + 1) % 8
        aa, ab = a0 + i * math.pi / 4, a0 + (i + 1) * math.pi / 4
        A = Vector((cx + R * math.cos(aa), cy + R * math.sin(aa), 0))
        B = Vector((cx + R * math.cos(ab), cy + R * math.sin(ab), 0))
        u = (B - A).normalized()
        out = Vector((u.y, -u.x, 0))
        t = rng.uniform(0.25, 0.75) * (B - A).length
        f = A + u * t + out * 0.2
        w = rng.uniform(0.35, 0.6)
        L_ = rng.uniform(0.6, 1.2)
        zt = H - 0.28
        poly('zaciek', [f - u * w / 2 + Vector((0, 0, zt)), f + u * w / 2 + Vector((0, 0, zt)),
                        f + u * 0.06 + Vector((0, 0, zt - L_)), f - u * 0.1 + Vector((0, 0, zt - L_ * 0.75))], out)


def flagstones_v4(pts, rng, w=2.2):
    """Irregular path stones: 5-7 sided polygons, each radius +-25 %, sizes +-25 %, flush."""
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        L = (b - a).length
        u = (b - a).normalized()
        nn = Vector((-u.y, u.x))
        t = 0.4
        while t < L - 0.4:
            c = a + u * t
            for side in (-0.62, 0.62):
                cc = c + nn * (side * w / 2 + jit(rng, 0.18))
                s_ = rng.uniform(0.75, 1.25)
                sx, sy = 0.7 * s_, 0.56 * s_
                yaw = rng.uniform(0, math.pi)
                zs = 0.01 if side < 0 else 0.025
                ca, sa = math.cos(yaw), math.sin(yaw)
                nv = rng.choice((5, 6, 6, 7))
                pts_ = []
                for k in range(nv):
                    ang = 2 * math.pi * (k + jit(rng, 0.22)) / nv
                    rk = 1 + rng.uniform(-0.25, 0.25)
                    px, py = sx * math.cos(ang) * rk, sy * math.sin(ang) * rk
                    pts_.append((cc.x + px * ca - py * sa, cc.y + px * sa + py * ca, zs))
                poly('plyty', pts_, (0, 0, 1))
            t += 1.75 + jit(rng, 0.15)


def helmet_v4(kind, c, tilt=(0.0, 0.0)):
    """Old helmets with NO brim (max diameter 1.1): a flat-topped pot helm (great helm without slits), a conical
    helm, a round skull cap. Each with an iron band at the rim."""
    rot = (tilt[0], tilt[1], 0.0)
    if kind == 'pot':
        lathe('stal', c, [(0.5, -0.05), (0.53, 0.5), (0.49, 0.72), (0.3, 0.8), (0.0, 0.81)], 6, cap0=True,
              cap1=False, rot=rot)
        lathe('zelazo', c, [(0.55, 0.0), (0.56, 0.16)], 6, cap0=False, cap1=False, rot=rot)
    elif kind == 'cone':
        lathe('stal', c, [(0.5, -0.05), (0.51, 0.18), (0.42, 0.45), (0.18, 0.78), (0.0, 0.95)], 6, cap0=True,
              cap1=False, rot=rot)
        lathe('zelazo', c, [(0.54, 0.0), (0.54, 0.15)], 6, cap0=False, cap1=False, rot=rot)
    else:   # round skull cap
        lathe('stal', c, [(0.5, -0.05), (0.5, 0.2), (0.4, 0.48), (0.2, 0.62), (0.0, 0.66)], 6, cap0=True,
              cap1=False, rot=rot)
        lathe('zelazo', c, [(0.53, 0.0), (0.53, 0.14)], 6, cap0=False, cap1=False, rot=rot)


def mannequin_v4(rng, helm='pot', tabard=None, lean=0.0):
    """v4 mannequin at the origin, facing -Y: NOT a figure but a sheaf on a pole. Three slanted feet (a Y from
    above, a Lambda from the side) join the pole at 0.75; 0.9 of bare pole shows under the sheaf; the torso is a
    conical straw sheaf (bottom 1.6 across, top 1.0) with flared ends and three dark ties; the arms are two narrow
    sheaves hanging along the sides; a brimless old helmet sits right on the sheaf. No hands, belts, skirts, legs."""
    zj = 0.75
    tripod_feet(0.13, zj, 1.3, a0=rng.uniform(0, 2), w=0.22)
    zb = zj + 0.9
    tube('belki', (0, 0, 0.0), (0, 0, zb + 0.4), 0.15, 6, caps=False)

    def upper():
        prof = [(0.8, zb), (0.79, zb + 0.5), (0.72, zb + 1.2), (0.62, zb + 1.85), (0.52, zb + 2.3), (0.5, zb + 2.42)]
        if VER >= 5:
            prof = [(0.8, zb), (0.74, zb + 1.05), (0.62, zb + 1.85), (0.5, zb + 2.42)]
        prof = [(r * (1 + jit(rng, 0.03)), z) for r, z in prof]
        a0s = rng.uniform(0, 1)
        G = 6 if VER >= 5 else 8   # v5: 8 mannequins in the budget, 6-sided sheaves
        lathe('snop', (0, 0, 0), prof, G, cap0=False, cap1=True, a0=a0s)
        # flared straw ends round the bottom (ragged, slightly darker)
        lathe('snop_ciemny', (0, 0, 0), [(0.98, zb - 0.22), (0.79, zb + 0.22)], G, cap0=False, cap1=False,
              a0=a0s, vj=0.08, vrng=rng)
        for zz, r in ((zb + 0.5, 0.84), (zb + 1.25, 0.78), (zb + 2.05, 0.64)):   # three dark ties (proud of the straw)
            lathe('powroslo', (0, 0, 0), [(r, zz - 0.1), (r, zz + 0.1)], G, cap0=False, cap1=False, a0=a0s)
        helmet_v4(helm, (0, 0, zb + 2.36), (jit(rng, 0.1), jit(rng, 0.12)))
        for sx in (-1, 1):   # arms: narrow sheaves hanging along the sides (wider at the bottom like the torso)
            sh = Vector((sx * 0.6, 0.0, zb + 2.2))
            en = Vector((sx * (0.95 + jit(rng, 0.04)), jit(rng, 0.05), zb + 0.55 + jit(rng, 0.1)))
            AS = 4 if VER >= 5 else 5
            tube('snop', sh, en, 0.15, AS, caps=False, r1=0.21)
            dv = (en - sh).normalized()
            tube('powroslo', sh + dv * 0.25, sh + dv * 0.42, 0.175, AS, caps=False, r1=0.18)
            tube('snop_ciemny', en - dv * 0.05, en + dv * 0.3, 0.21, AS, caps=False, r1=0.27)
        if tabard:   # short plain cloth rectangle on the front (3 curved panels, no pattern)
            z0, z1 = zb + 0.95, zb + 1.85
            rr = lambda z: 0.745 - 0.1 * (z - z0) / (z1 - z0) + 0.04
            P = lambda a, z: (rr(z) * math.sin(a), -rr(z) * math.cos(a), z)
            angs = (-0.62, -0.2, 0.2, 0.62)
            for i in range(3):
                aa, ab = angs[i], angs[i + 1]
                am = (aa + ab) / 2
                poly(tabard, [P(aa, z0), P(ab, z0), P(ab, z1), P(aa, z1)], (math.sin(am), -math.cos(am), 0))

    transformed(Matrix.Translation((0, 0, zb)) @ Matrix.Rotation(lean, 4, 'X') @ Matrix.Translation((0, 0, -zb)),
                upper)


def sword_v4(x, y0, z_foot, L, rng):
    """Wooden waster standing blade UP in the rack: a pommel on the foot board, a grip behind the top rail, a long
    guard (1.1) above the rail, a flat light blade 0.45 wide with a rounded tip."""
    lean = jit(rng, 0.06)
    zg = 1.6
    tube('skora', (x, y0, z_foot + 0.2), (x, y0, zg), 0.13, 4, caps=False)
    if VER < 5:   # v5: the pommel is hidden behind the low front rail anyway
        lathe('zelazo', (x, y0, z_foot), [(0.22, 0.0), (0.2, 0.22), (0.0, 0.3)], 4, cap0=False, cap1=False,
              a0=math.pi / 4)   # pommel on the foot board
    # guard: thick in the middle (0.36), thin quillon tips (0.14) touching the neighbours: a scalloped row
    gp = [(-0.55, zg + 0.1), (-0.18, zg - 0.04), (0.18, zg - 0.04), (0.55, zg + 0.1), (0.55, zg + 0.24),
          (0.18, zg + 0.32), (-0.18, zg + 0.32), (-0.55, zg + 0.24)]
    plate('zelazo', [(x + gx, y0 - 0.16, gz_) for gx, gz_ in gp], (0, 1, 0), 0.32)
    hw = 0.225
    zt = zg + 0.24 + L
    outline = [(-hw, zg + 0.24), (hw, zg + 0.24), (hw, zt - 0.6), (hw * 0.75, zt - 0.25), (0.0, zt),
               (-hw * 0.75, zt - 0.25), (-hw, zt - 0.6)]
    pts = [(x + ox + lean * (z - zg), y0 - 0.06, z) for ox, z in outline]
    plate('miecz', pts, (0, 1, 0), 0.12)
    for yy, nn in ((y0 - 0.075, (0, -1, 0)),):   # dark fuller down the front face
        poly('skora', [(x - 0.045 + lean * 0.3, yy, zg + 0.3), (x + 0.045 + lean * 0.3, yy, zg + 0.3),
                       (x + 0.03 + lean * (L - 0.5), yy, zt - 0.75), (x - 0.03 + lean * (L - 0.5), yy, zt - 0.75)], nn)


def sword_rack_v4(rng, n=6, pitch=1.1, L=(2.0, 2.6)):
    """Rack at the origin, front -Y: two end posts on short feet, a foot board with the pommels and ONE top rail at
    1.3-1.55 holding the grips. The guards sit on the rail edge to edge (a continuous row, never a lone cross), the
    blades rise above in a dense comb. Light timber, lighter than the palisade."""
    w = n * pitch
    for xx in (-w / 2 - 0.25, w / 2 + 0.25):
        beam('stojak', (xx, 0, -0.05), (xx, 0, 1.0), 0.3, 0.3)
        beam('stojak', (xx, -0.6, 0.12), (xx, 0.6, 0.12), 0.26, 0.24)
    bx('stojak', -w / 2 - 0.1, w / 2 + 0.1, -0.35, 0.35, 0.12, 0.3, skip=('-z',))
    bx('stojak', -w / 2 - 0.4, w / 2 + 0.4, -0.38, -0.14, 0.55, 0.8, skip=())   # front rail low on the grips
    for k in range(n):
        x = -w / 2 + pitch * (k + 0.5)
        sword_v4(x, -0.02, 0.3, rng.uniform(*L), rng)


# ================================================================================================ v4
def build_v4(rng):
    """v4 = v3 with the critic's 2nd R15 note: mannequins as plain straw sheaves on poles (no figure), sword racks
    readable from 30-40 studs by the entrance path, warm duelling sand, a 0.6 footing two tones darker with stains,
    no moss pads on the crowns, irregular path stones, a clean banner, a visible 2-wide trench under the beam."""
    TR = (-11.8, -9.8, 1.0, 10.0)
    yard_floor(-14.0, 14.0, -18.0, 18.0, [TR])
    grime(rng, -13.8, 13.8, -17.8, 17.8, 8, ('ziemia_ciemna', 'ziemia_jasna', 'bloto'), -0.035, 0.9, 2.6,
          avoid=((-14, -7.4, -16.7, 16), (7.4, 14, -17.2, -1.4), (-6.5, 9.8, -0.5, 14.5), (-7.6, 7.6, -12, -6.5)))
    sec('floor')
    # obstacle lane sand cut round the trench (the trench is open, not covered by the lane)
    x0, x1, y0, y1 = TR
    for (a, b_, c, d) in ((-13.6, x0, -16.5, 15.8), (x1, -7.6, -16.5, 15.8), (x0, x1, -16.5, y0), (x0, x1, y1, 15.8)):
        poly('piasek_ciemny', [(a, c, 0.0), (b_, c, 0.0), (b_, d, 0.0), (a, d, 0.0)], (0, 0, 1))
    poly('piasek', [(7.6, -17.0, 0.0), (13.4, -17.0, 0.0), (13.4, -1.6, 0.0), (7.6, -1.6, 0.0)], (0, 0, 1))
    for k in range(3):
        x = 9.4 + k * 1.2 + jit(rng, 0.2)
        poly('piasek_ciemny', [(x - 0.25, -16.5, 0.01), (x + 0.25, -16.5, 0.01), (x + 0.3 + jit(rng, 0.3), -2.0, 0.01),
                               (x - 0.2, -2.0, 0.01)], (0, 0, 1))
    grime(rng, 7.9, 13.1, -16.6, -2.0, 3, ('piasek_brudny', 'ziemia_jasna'), 0.012, 0.6, 1.6)
    grime(rng, -13.3, -7.9, -16.2, 15.5, 4, ('piasek_brudny', 'piasek', 'ziemia_ciemna'), 0.006, 0.6, 1.5,
          avoid=((x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0),))
    trench(*TR, 0.6, rng)
    balance_log(-10.8, 0.0, 11.0, 1.0, rng, zb=-0.6)
    sec('floor lanes + trench')
    for yy in (-14.0, -10.4):
        place(-10.6, yy, jit(rng, 0.05), obstacle_hurdle, rng)
    for k, (dx, yy) in enumerate(((-1.1, -7.2), (0.9, -5.6), (-1.0, -4.0), (1.0, -2.4), (-0.6, -0.9))):
        stump(-10.6 + dx, yy, 0.55 + 0.25 * (k % 3), 0.48)
    place(-10.6, 13.2, 0.0, climb_wall, rng)
    sec('obstacle track')
    PC = (1.6, 7.0)
    podium(PC[0], PC[1], 7.1, 1.35, rng)
    podium_stains(PC[0], PC[1], 7.1, 1.35, rng)
    sec('podium')
    Vr = [(PC[0] + 6.6 * math.cos(math.pi / 8 + i * math.pi / 4), PC[1] + 6.6 * math.sin(math.pi / 8 + i * math.pi / 4))
          for i in range(8)]
    rope_posts(Vr, 2.2, 1.4, skip=(5,))
    sec('rope ring')
    parapet((-14.45, -18.45), (-14.45, 18.0), rng)
    parapet((14.45, -18.45), (14.45, 18.0), rng)
    parapet((-14.9, -18.45), (14.9, -18.45), rng, gap=(14.9 - 4.4, 14.9 + 4.4))
    sec('parapets')
    nlogs = palisade((-14.9, 18.1), (14.9, 18.1), rng, h=6.8, r=0.6, inner=(0, -1, 0))
    sec('palisade')
    designs = [('heater', 'chevron', 'tarcza_cz', 'tarcza_jasna'), ('round', None, 'tarcza_gran', 'tarcza_jasna'),
               ('heater', 'pale', 'tarcza_gran', 'tarcza_cz'), ('heater', 'fess', 'tarcza_cz', 'sztandar_zel'),
               ('heater', 'bordure', 'tarcza_nieb', 'tarcza_cz'), ('round', None, 'tarcza_cz', 'tarcza_nieb')]
    for k, (kind, des, c1, c2) in enumerate(designs):
        x = [-12.4, -9.0, -5.6, -2.2, 11.2, 13.0][k]
        z = 4.3 + (0.35 if k % 2 else 0.0)
        if kind == 'heater':
            heater_shield((x, 17.4, z), (0, -1, 0), 0.85, des, c1, c2)
        else:
            round_shield((x, 17.4, z), (0, -1, 0), 0.9 if k < 5 else 0.75, c1, c2)
    sec('shields')
    lean_to_shed(0.6, 9.6, 17.4, 14.6, 5.9, 4.2, rng)
    weapon_wall_rack((5.0, 16.0), 0.0, rng)
    sec('shed')
    # two sword racks flanking the entrance path, turned ~35 deg towards it (their fronts face the path and the gate)
    RK = ((-4.3, -9.0, math.radians(35)), (4.5, -9.6, math.radians(-35)))
    for (x, y, yaw) in RK:
        place(x, y, yaw, sword_rack_v4, rng)
    sec('sword racks')
    ztop = gate_pillar(-5.3, -18.45, 3.4, rng)
    gate_pillar(5.3, -18.45, 3.4, rng)
    banner_pole((-5.3, -18.45, ztop), 7.2, (-1, 0, 0), 2.4, 3.8)
    banner_pole((5.3, -18.45, ztop), 7.2, (1, 0, 0), 2.4, 3.8)
    for a, dx in ((math.pi / 8 + 2 * math.pi / 4, -1), (math.pi / 8 + 1 * math.pi / 4, 1)):
        banner_pole((PC[0] + 5.6 * math.cos(a) + dx * 2.2, PC[1] + 5.6 * math.sin(a), 1.4), 9.0,
                    (dx, 0.2, 0), 2.5, 4.2)
    sec('pillars + banners')
    ap = 7.1 * math.cos(math.pi / 8)
    fire_basket(PC[0] - 3.9, PC[1] - ap - 1.6, 0.0, 3.6, rng, 0.85)
    fire_basket(PC[0] + 3.9, PC[1] - ap - 1.6, 0.0, 3.6, rng, 0.85)
    sec('fire baskets')
    Q1, Q2 = 0.12, 0.12 + math.radians(35)
    place(10.6, -12.6, Q1, quintain_v3, rng, shield_m='tarcza_cz', shield_m2='tarcza_jasna')
    place(10.4, -5.9, Q2, quintain_v3, rng, 1.6, 2.2, math.radians(8), shield_m='tarcza_gran',
          shield_m2='tarcza_jasna', H=-0.5)
    sec('quintains')
    helms = ['pot', 'cone', 'pot', 'cap']
    tabs = ['sztandar_cz', None, 'sztandar_zel', None]
    for k in range(4):
        place(12.0 + jit(rng, 0.2), 1.6 + k * 2.9, -math.pi / 2 + jit(rng, 0.2), mannequin_v4, rng, helms[k], tabs[k],
              lean=[0.05, -0.04, 0.07, 0.0][k])
    sec('mannequins')
    flagstones_v4([(0.0, -18.0), (0.6, -9.0), (1.6, -3.8)], rng)
    patch(-2.6, -15.8, 2.4, 1.2, 'bloto', rng, yaw=0.2)
    patch(12.0, 6.0, 1.5, 6.0, 'piasek_brudny', rng)
    patch(-4.5, 14.5, 2.2, 1.8, 'ziemia_ciemna', rng)
    place(-5.9, 5.0, math.pi / 2, bench, -1.6, 1.6, 0.0, rng)
    barrel(-6.0, 9.4, 0.0, 1.8, 0.75, water=True)
    hay_bale((12.6, -16.4, 0.5), 0.05)
    sec('props')
    return dict(ring=PC, logs=nlogs, q=(Q1, Q2), racks=RK)


# ================================================================================================ v5 helpers
def podium_v5(cx, cy, R, H, rng, steps=4):
    """v5 duelling podium: a bigger, higher octagon (three courses of blocks, three blocks per side and course,
    the bottom course a dark footing), a coping ring, sand on top, `steps` treads on the front side (-Y)."""
    a0 = math.pi / 8
    V = [Vector((cx + R * math.cos(a0 + i * math.pi / 4), cy + R * math.sin(a0 + i * math.pi / 4), 0)) for i in
         range(8)]
    for i in range(8):
        a, b = V[i], V[(i + 1) % 8]
        out = ((a + b) / 2 - Vector((cx, cy, 0))).normalized()
        poly('fuga', [(a.x, a.y, -0.1), (b.x, b.y, -0.1), (b.x, b.y, H), (a.x, a.y, H)], out)
    shades = ['kamien', 'kamien_ciemny', 'kamien_jasny', 'kamien_ciemny', 'kamien']
    courses = ((-0.1, 0.65), (0.65, 0.65 + (H - 0.9) / 2), (0.65 + (H - 0.9) / 2, H - 0.25))
    for i in range(8):
        a, b = V[i], V[(i + 1) % 8]
        u = (b - a).normalized()
        out = Vector((u.y, -u.x, 0))
        L = (b - a).length
        for course, (z0, z1) in enumerate(courses):
            off = (0.17, 0.0, 0.1)[course]
            cuts = [0.0, L * (0.3 + off + jit(rng, 0.06)), L * (0.62 + off * 0.5 + jit(rng, 0.06)), L]
            if course == 0:
                cuts = [0.0, L * (0.5 + jit(rng, 0.08)), L]
            for k in range(len(cuts) - 1):
                t0, t1 = cuts[k] + 0.04, cuts[k + 1] - 0.04
                m = 'kamien_cokol' if course == 0 else shades[rng.randrange(5)]
                p0, p1 = a + u * t0, a + u * t1
                d = 0.16 + jit(rng, 0.05)
                zt = z1 - 0.03 + jit(rng, 0.03)
                q0, q1 = p0 + out * d, p1 + out * d
                poly(m, [(q0.x, q0.y, z0), (q1.x, q1.y, z0), (q1.x, q1.y, zt), (q0.x, q0.y, zt)], out)
                poly(m, [(p0.x, p0.y, zt), (p1.x, p1.y, zt), (q1.x, q1.y, zt), (q0.x, q0.y, zt)], (0, 0, 1))
                poly(m, [(p0.x, p0.y, z0), (q0.x, q0.y, z0), (q0.x, q0.y, zt), (p0.x, p0.y, zt)], -u)
                poly(m, [(p1.x, p1.y, z0), (q1.x, q1.y, z0), (q1.x, q1.y, zt), (p1.x, p1.y, zt)], u)
    Ri = R - 1.2
    for i in range(8):
        aa, ab = a0 + i * math.pi / 4, a0 + (i + 1) * math.pi / 4
        m = shades[rng.randrange(5)]
        zt = H + 0.1 + jit(rng, 0.04)
        pts_o = [Vector((cx + (R + 0.35) * math.cos(t), cy + (R + 0.35) * math.sin(t), 0)) for t in (aa, ab)]
        pts_i = [Vector((cx + Ri * math.cos(t), cy + Ri * math.sin(t), 0)) for t in (aa, ab)]
        sh = (pts_o[1] - pts_o[0]).normalized() * 0.03
        o0, o1, i0, i1 = pts_o[0] + sh, pts_o[1] - sh, pts_i[0] + sh * 0.8, pts_i[1] - sh * 0.8
        z0 = H - 0.25
        poly(m, [(o0.x, o0.y, zt), (o1.x, o1.y, zt), (i1.x, i1.y, zt), (i0.x, i0.y, zt)], (0, 0, 1))
        mid = (o0 + o1) / 2 - Vector((cx, cy, 0))
        poly(m, [(o0.x, o0.y, z0), (o1.x, o1.y, z0), (o1.x, o1.y, zt), (o0.x, o0.y, zt)], mid)
        poly(m, [(o0.x, o0.y, z0), (o1.x, o1.y, z0), (i1.x, i1.y, z0), (i0.x, i0.y, z0)], (0, 0, -1))
        poly(m, [(i0.x, i0.y, H), (i1.x, i1.y, H), (i1.x, i1.y, zt), (i0.x, i0.y, zt)], -mid)
    poly('piasek', [(cx + Ri * math.cos(a0 + i * math.pi / 4), cy + Ri * math.sin(a0 + i * math.pi / 4), H)
                    for i in range(8)], (0, 0, 1))
    for (dx, dy, rx, ry) in ((-2.2, -1.4, 2.8, 1.8), (2.6, 2.0, 2.2, 1.5), (-1.0, 3.6, 1.6, 1.0)):
        poly('piasek_ciemny', [(cx + dx + rx * math.cos(t) * (1 + jit(rng, 0.15)), cy + dy + ry * math.sin(t) *
                                (1 + jit(rng, 0.15)), H + 0.012) for t in [2 * math.pi * i / 8 for i in range(8)]],
             (0, 0, 1))
    ap = R * math.cos(math.pi / 8)
    yf = cy - ap
    sw = R * 2 * math.sin(math.pi / 8) * 0.95
    for k in range(steps):
        zt = H * (k + 1) / (steps + 1) + 0.02
        y0 = yf - 0.95 * (steps - k)
        m = ['kamien_cokol', 'kamien_ciemny', 'kamien', 'kamien_jasny'][k % 4]
        bx(m, cx - sw / 2 + 0.05 * k, cx + sw / 2 - 0.05 * k, y0, yf + 0.2, -0.1, zt, skip=('-z', '+y'))
    return yf - 0.95 * steps


def watchtower(rng, h=8.6, s=1.7, roof_h=4.4, shield=('chevron', 'tarcza_cz', 'tarcza_jasna')):
    """Wooden watchtower at the origin, front -Y: a closed, slightly tapering plank trunk (vertical planks in two
    tones, dark corner posts on stone footings, a door on the yard side, a narrow vertical slit in front), an
    overhanging plank deck on joists with a closed parapet, four roof posts and a steep red pyramid roof with a
    gilded knob and a short pennant fixed along its staff. No braces (nothing reads as an X from any side), nothing
    hangs from an arm."""
    sb = s + 0.35
    P = lambda sx, sy, z: Vector((sx * (sb + (s - sb) * min(z, h) / h), sy * (sb + (s - sb) * min(z, h) / h), z))
    C = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for sx, sy in C:
        bx('kamien_cokol', sx * sb - 0.55, sx * sb + 0.55, sy * sb - 0.55, sy * sb + 0.55, -0.1, 0.5)
        beam('belki', P(sx, sy, 0.45), P(sx, sy, h), 0.5, 0.5, ends=False)
        beam('belki', P(sx, sy, h + 0.3), P(sx, sy, h + 2.75), 0.36, 0.36, ends=False)
    # plank trunk: each face split in vertical strips of two tones (flush, no battens across)
    zt0, zt1 = 0.1, h
    for i in range(4):
        (ax, ay), (bx_, by) = C[i], C[(i + 1) % 4]
        out = Vector(((ax + bx_) / 2, (ay + by) / 2, 0))
        n = 6
        for k in range(n):
            t0, t1 = (k + 0.08) / n, (k + 0.92) / n
            Q = lambda t, z: P(ax, ay, z).lerp(P(bx_, by, z), t) + out * 0.05
            m = 'deski' if (k + i) % 2 else 'deski_ciemne'
            poly(m, [Q(t0, zt0), Q(t1, zt0), Q(t1, zt1), Q(t0, zt1)], out)
        Q = lambda t, z: P(ax, ay, z).lerp(P(bx_, by, z), t)
        poly('fuga', [Q(0, zt0), Q(1, zt0), Q(1, zt1), Q(0, zt1)], out)   # dark backing seen in the plank seams
    # door on the yard side (+Y) and a slit on the front (-Y)
    yd = P(1, 1, 1.0).y + 0.08
    bx('deski_ciemne', -0.7, 0.7, yd, yd + 0.1, 0.1, 2.5, skip=('-y',))
    bx('belki', -0.92, 0.92, yd, yd + 0.18, 2.5, 2.8, skip=('-y',))
    ys = -P(1, 1, 4.6).y - 0.07
    bx('fuga', -0.16, 0.16, ys - 0.03, ys, 4.0, 5.4, skip=('+y',))
    # overhanging deck on joists
    e = s + 0.85
    for k in range(3):
        xx = -s + 0.2 + k * (2 * s - 0.4) / 2
        bx('belki', xx - 0.17, xx + 0.17, -e - 0.25, e + 0.25, h - 0.3, h, skip=())
    bx('deski_ciemne', -e, e, -e, e, h, h + 0.3, skip=())
    pz0, pz1 = h + 0.3, h + 1.55
    for (x0, x1, y0, y1) in ((-e, e, -e, -e + 0.22), (-e, e, e - 0.22, e), (-e, -e + 0.22, -e + 0.22, e - 0.22),
                             (e - 0.22, e, -e + 0.22, e - 0.22)):
        bx('deski', x0, x1, y0, y1, pz0, pz1, skip=('-z',))
    for (x0, x1, y0, y1) in ((-e - 0.08, e + 0.08, -e - 0.08, -e + 0.3), (-e - 0.08, e + 0.08, e - 0.3, e + 0.08),
                             (-e - 0.08, -e + 0.3, -e + 0.3, e - 0.3), (e - 0.3, e + 0.08, -e + 0.3, e - 0.3)):
        bx('belki', x0, x1, y0, y1, pz1, pz1 + 0.16, skip=())
    heater_shield((0.0, -e - 0.1, (pz0 + pz1) / 2 + 0.05), (0, -1, 0), 0.62, shield[0], shield[1], shield[2])
    # roof
    zr = h + 2.75
    r_ = e + 0.75
    apex = Vector((0, 0, zr + roof_h))
    E = [Vector((sx * r_, sy * r_, zr - 0.25)) for sx, sy in C]
    for i in range(4):
        a, b = E[i], E[(i + 1) % 4]
        mid = (a + b) / 2
        poly('dachowka', [a, b, apex], (mid.x, mid.y, 0.6))
    poly('belki', E, (0, 0, -1))
    for i in range(4):   # dark ridge battens along the hips (follow the hip, meet only at the apex knob)
        beam('belki', E[i] + Vector((0, 0, 0.12)), apex.lerp(E[i], 0.06) + Vector((0, 0, 0.1)), 0.16, 0.14)
    lathe('zloto', tuple(apex), [(0.0, -0.05), (0.24, 0.15), (0.0, 0.42)], 6, cap0=False, cap1=False)
    banner_pole(apex + Vector((0, 0, 0.35)), 2.6, (1, 0, 0), 1.5, 1.6)


def bench_v5(x0, x1, y0, y1, z, legs=3):
    """Plank bench: seat board on block legs (seat top at z + 0.95)."""
    bx('drewno', x0, x1, y0, y1, z + 0.72, z + 0.95, skip=())
    for k in range(legs):
        xx = x0 + 0.35 + (x1 - x0 - 0.7) * k / max(1, legs - 1)
        bx('belki', xx - 0.2, xx + 0.2, y0 + 0.1, y1 - 0.1, z, z + 0.72, skip=('-z', '+z'))


def grandstand(rng, w=16.0):
    """Two-tier bench stand at the origin (front edge at y 0, depth to +Y, faces -Y): a row of benches on the
    ground, a plank deck 1.5 high with the second row, a back rail on posts (horizontals + verticals only), short
    plank steps at both ends."""
    bench_v5(-w / 2 + 0.2, w / 2 - 0.2, 0.55, 1.4, 0.0, max(3, int(w / 3.2)))
    zd = 1.5
    bx('deski', -w / 2, w / 2, 1.9, 4.4, -0.05, zd, skip=('-z',))
    beam('belki', (-w / 2 - 0.15, 1.9, zd - 0.05), (w / 2 + 0.15, 1.9, zd - 0.05), 0.3, 0.3)
    n = max(2, int(w / 3.6))
    for k in range(n + 1):   # posts proud of the riser
        xx = -w / 2 + w * k / n
        bx('belki', xx - 0.17, xx + 0.17, 1.72, 1.9, -0.05, zd - 0.2, skip=('-z', '+y'))
    bench_v5(-w / 2 + 0.2, w / 2 - 0.2, 2.6, 3.45, zd, max(3, int(w / 3.2)))
    for k in range(n + 1):   # back rail posts
        xx = -w / 2 + 0.15 + (w - 0.3) * k / n
        bx('belki', xx - 0.14, xx + 0.14, 4.1, 4.38, zd, zd + 1.95, skip=('-z',))
    beam('drewno', (-w / 2, 4.24, zd + 1.85), (w / 2, 4.24, zd + 1.85), 0.26, 0.26)
    beam('drewno', (-w / 2, 4.24, zd + 1.0), (w / 2, 4.24, zd + 1.0), 0.2, 0.2)
    for sg in (-1, 1):   # two plank steps at each end
        x0, x1 = (w / 2, w / 2 + 1.0) if sg > 0 else (-w / 2 - 1.0, -w / 2)
        bx('deski_ciemne', x0, x1, 1.9, 3.4, -0.05, 0.5, skip=('-z',))
        bx('deski_ciemne', x0, x1, 2.6, 3.4, 0.5, 1.0, skip=('-z',))


def archery_butt(rng, r=1.25, kind='round'):
    """Archery / throwing target at the origin, face -Y: a thick round straw butt (or a square plank board) with
    concentric painted rings, on a three-legged easel (two front legs splayed, one back prop). Rings only."""
    zc = 2.0
    tilt = math.radians(10)
    n = Vector((0, -math.cos(tilt), math.sin(tilt)))
    up = Vector((0, math.sin(tilt), math.cos(tilt)))
    rgt = Vector((1, 0, 0))
    C = Vector((0, 0, zc))
    P = lambda x, z, d: C + rgt * x + up * z + n * d
    if kind == 'round':
        N = 8
        lathe('snop', tuple(C), [(r, -0.3), (r, 0.3)], N, cap0=True, cap1=True, rot=(math.pi / 2 - tilt, 0, 0))
        rings = ((0.92, 'tarcza_jasna'), (0.66, 'sztandar_cz'), (0.42, 'tarcza_jasna'), (0.2, 'sztandar_cz'))
        for k, (rr, m) in enumerate(rings):
            poly(m, [P(rr * r * math.cos(2 * math.pi * i / N), rr * r * math.sin(2 * math.pi * i / N), 0.31 + 0.01 * k)
                     for i in range(N)], n)
    else:   # square plank board, vertical planks, a painted ring target
        for k in range(4):
            x0 = -r + k * r / 2
            plate('deski' if k % 2 else 'deski_ciemne', [P(x0 + 0.03, -r, -0.1), P(x0 + r / 2 - 0.03, -r, -0.1),
                                                          P(x0 + r / 2 - 0.03, r, -0.1), P(x0 + 0.03, r, -0.1)],
                  n, 0.22)
        N = 10
        for k, (rr, m) in enumerate(((0.8, 'tarcza_jasna'), (0.52, 'sztandar_zel'), (0.24, 'sztandar_cz'))):
            poly(m, [P(rr * r * math.cos(2 * math.pi * i / N), rr * r * math.sin(2 * math.pi * i / N), 0.13 + 0.01 * k)
                     for i in range(N)], n)
    for sx in (-1, 1):
        beam('belki', (sx * r * 0.95, -0.55, -0.05), (sx * r * 0.55, 0.15, zc + r * 0.55), 0.2, 0.2)
    beam('belki', (0, 1.6, -0.05), (0, 0.45, zc + 0.3), 0.2, 0.2)
    bx('belki', -r * 0.9, r * 0.9, -0.45, -0.2, zc - r - 0.15, zc - r + 0.05, skip=())   # sill the butt rests on


def mast(base, h=15.5, dirx=(1, 0, 0), L=3.4, drop=6.0):
    """Tall mast on a stone foot with a big banner fixed along the pole (no arm), a gilded knob."""
    b = Vector(base)
    lathe('kamien_ciemny', tuple(b), [(0.75, -0.1), (0.7, 0.55), (0.45, 0.75)], 6, cap0=False)
    tube('belki', b + Vector((0, 0, 0.7)), b + Vector((0, 0, 1.6)), 0.24, 6, caps=False, r1=0.2)
    banner_pole(b + Vector((0, 0, 1.5)), h - 1.5, dirx, L, drop)


# ================================================================================================ v5
def build_v5(rng):
    """v5 = v4 made much bigger (owner: "Wieksza"): a 48 x 44 yard, a 2.2-high podium ~18 across with a two-tier
    bench stand round its back, four quintains, eight sheaf mannequins in two rows, archery butts, a long obstacle
    track (hurdles, stumps, balance beam over the trench, a climbing wall), four tall banner masts and two wooden
    watchtowers by the 10.6-wide gate."""
    X, Y = 24.0, 22.0
    TR = (-19.6, -17.4, -1.0, 11.0)
    yard_floor(-X, X, -Y, Y, [TR])
    grime(rng, -X + 0.2, X - 0.2, -Y + 0.2, Y - 0.2, 14, ('ziemia_ciemna', 'ziemia_jasna', 'piasek_brudny'), -0.035, 1.0,
          2.8, avoid=((-23, -14, -20, 21), (13.4, 24, -20, 21), (-12, 12, -8.5, 21), (-2.5, 2.5, -22, -7)))
    sec('floor')
    x0, x1, y0, y1 = TR
    LX0, LX1, LY0, LY1 = -23.0, -14.2, -20.2, 20.4
    for (a, b_, c, d) in ((LX0, x0, LY0, LY1), (x1, LX1, LY0, LY1), (x0, x1, LY0, y0), (x0, x1, y1, LY1)):
        poly('piasek_ciemny', [(a, c, 0.0), (b_, c, 0.0), (b_, d, 0.0), (a, d, 0.0)], (0, 0, 1))
    poly('piasek', [(13.6, -20.4, 0.0), (23.4, -20.4, 0.0), (23.4, -2.4, 0.0), (13.6, -2.4, 0.0)], (0, 0, 1))
    for k in range(4):
        x = 15.2 + k * 2.2 + jit(rng, 0.3)
        poly('piasek_ciemny', [(x - 0.28, -19.8, 0.01), (x + 0.28, -19.8, 0.01),
                               (x + 0.35 + jit(rng, 0.4), -3.0, 0.01), (x - 0.22, -3.0, 0.01)], (0, 0, 1))
    grime(rng, 14.0, 23.0, -19.8, -3.0, 4, ('piasek_brudny', 'ziemia_jasna'), 0.012, 0.7, 1.7)
    grime(rng, LX0 + 0.5, LX1 - 0.5, LY0 + 0.5, LY1 - 0.5, 5, ('piasek_brudny', 'piasek', 'ziemia_ciemna'), 0.006,
          0.6, 1.5, avoid=((x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0),))
    trench(*TR, 0.6, rng)
    balance_log(-18.5, -2.0, 12.0, 1.1, rng, zb=-0.6)
    sec('floor lanes + trench')
    for yy in (-18.0, -14.6, -11.2):
        place(-18.6, yy, jit(rng, 0.05), obstacle_hurdle, rng, 4.2, 1.2 + 0.2 * (yy > -14))
    for k, (dx, yy) in enumerate(((-1.4, -8.2), (1.1, -6.6), (-1.2, -5.0), (1.2, -3.5))):
        stump(-18.6 + dx, yy, 0.6 + 0.3 * (k % 3), 0.55)
    place(-18.6, 16.0, 0.0, climb_wall, rng, 5.6, 3.8)
    sec('obstacle track')
    PC = (0.0, 4.6)
    R, H = 9.6, 2.2
    yst = podium_v5(PC[0], PC[1], R, H, rng)
    podium_stains(PC[0], PC[1], R, H, rng, 10)
    sec('podium')
    Rr = R - 0.55
    Vr = [(PC[0] + Rr * math.cos(math.pi / 8 + i * math.pi / 4), PC[1] + Rr * math.sin(math.pi / 8 + i * math.pi / 4))
          for i in range(8)]
    rope_posts(Vr, 2.2, H + 0.05, skip=(5,))
    sec('rope ring')
    place(0.0, 15.4, 0.0, grandstand, rng, 15.0)
    for sg in (-1, 1):
        place(sg * 10.9, 12.6, sg * math.radians(36), grandstand, rng, 5.6)
    sec('stands')
    parapet((-X - 0.45, -Y - 0.45), (-X - 0.45, Y), rng)
    parapet((X + 0.45, -Y - 0.45), (X + 0.45, Y), rng)
    GW = 6.2
    parapet((-X - 0.9, -Y - 0.45), (X + 0.9, -Y - 0.45), rng, gap=(X + 0.9 - GW, X + 0.9 + GW))
    sec('parapets')
    nlogs = palisade((-X - 0.9, Y + 0.1), (X + 0.9, Y + 0.1), rng, h=7.2, r=0.62, inner=(0, -1, 0))
    sec('palisade')
    designs = [('heater', 'chevron', 'tarcza_cz', 'tarcza_jasna'), ('round', None, 'tarcza_gran', 'tarcza_jasna'),
               ('heater', 'pale', 'tarcza_gran', 'tarcza_cz'), ('heater', 'fess', 'tarcza_cz', 'sztandar_zel'),
               ('heater', 'bordure', 'tarcza_nieb', 'tarcza_cz'), ('round', None, 'tarcza_cz', 'tarcza_nieb'),
               ('heater', 'chief', 'tarcza_cz', 'sztandar_zel'), ('heater', 'bend', 'tarcza_nieb', 'tarcza_jasna')]
    for k, (kind, des, c1, c2) in enumerate(designs):
        x = -20.5 + k * 5.85
        z = 4.9 + (0.35 if k % 2 else 0.0)
        if kind == 'heater':
            heater_shield((x, Y - 0.62, z), (0, -1, 0), 0.95, des, c1, c2)
        else:
            round_shield((x, Y - 0.62, z), (0, -1, 0), 1.0, c1, c2)
    sec('shields')
    ztop = gate_pillar(-GW, -Y - 0.45, 3.8, rng)
    gate_pillar(GW, -Y - 0.45, 3.8, rng)
    banner_pole((-GW, -Y - 0.45, ztop), 7.4, (1, 0, 0), 2.4, 3.8)   # both fly over the gate, clear of the towers
    banner_pole((GW, -Y - 0.45, ztop), 7.4, (-1, 0, 0), 2.4, 3.8)
    sec('gate')
    place(-10.2, -19.4, 0.0, watchtower, rng, shield=('chevron', 'tarcza_cz', 'tarcza_jasna'))
    place(10.2, -19.4, 0.0, watchtower, rng, shield=('pale', 'tarcza_gran', 'tarcza_cz'))
    sec('watchtowers')
    MS = ((-12.2, -3.4, (-1, 0.15, 0)), (12.2, -3.4, (1, 0.15, 0)), (-12.6, 8.6, (-1, -0.1, 0)),
          (12.6, 8.6, (1, -0.1, 0)))
    for (x, y, d) in MS:
        mast((x, y, 0.0), 15.5, d)
    sec('masts')
    RK = ((-5.0, -14.0, math.radians(35)), (5.0, -14.6, math.radians(-35)))
    for (x, y, yaw) in RK:
        place(x, y, yaw, sword_rack_v4, rng, 5)
    sec('sword racks')
    FI = ((-5.6, yst + 0.6), (5.6, yst + 0.6))
    for (x, y) in FI:
        fire_basket(x, y, 0.0, 3.8, rng, 0.95)
    sec('fire baskets')
    QS = ((16.0, -17.0, 0.12), (21.0, -13.4, 0.12 + math.radians(35)), (16.0, -9.6, -0.25),
          (21.0, -5.8, 0.4))
    for k, (x, y, yaw) in enumerate(QS):
        place(x, y, yaw, quintain_v3, rng, 1.6, 2.2, math.radians(9 - k), shield_m=('tarcza_cz', 'tarcza_gran')[k % 2],
              shield_m2='tarcza_jasna', H=(0.0, -0.4, 0.2, -0.3)[k])
    sec('quintains')
    helms = ['pot', 'cone', 'pot', 'cap', 'cone', 'pot', 'cap', 'cone']
    tabs = ['sztandar_cz', None, 'sztandar_zel', None, None, 'sztandar_cz', None, 'sztandar_zel']
    for k in range(8):
        col, row = k // 4, k % 4
        x = (15.8, 20.6)[col] + jit(rng, 0.2)
        y = 1.2 + row * 3.1 + col * 1.5
        place(x, y, -math.pi / 2 + jit(rng, 0.2), mannequin_v4, rng, helms[k], tabs[k],
              lean=[0.05, -0.04, 0.07, 0.0, -0.06, 0.03, 0.0, 0.06][k])
    sec('mannequins')
    for k, x in enumerate((14.8, 18.4, 22.0)):
        place(x, 19.4, jit(rng, 0.08), archery_butt, rng, 1.25, 'board' if k == 1 else 'round')
    beam('drewno', (14.0, 15.6, 0.15), (23.0, 15.4, 0.15), 0.3, 0.3)   # throwing line (a log on the ground)
    hay_bale((23.0, 20.6, 0.5), 1.5708, (2.0, 1.2, 1.0))
    sec('targets')
    flagstones_v4([(0.0, -22.0), (0.4, -14.0), (0.0, yst - 0.2)], rng, 2.6)
    patch(-2.6, -19.8, 2.4, 1.2, 'bloto', rng, yaw=0.2)
    patch(18.3, 7.5, 3.6, 6.5, 'piasek_brudny', rng)
    patch(18.4, 17.6, 4.8, 1.6, 'ziemia_ciemna', rng)
    place(-9.6, -10.8, math.pi / 2, bench, -1.6, 1.6, 0.0, rng)
    barrel(-9.8, -6.8, 0.0, 1.8, 0.75, water=True)
    pole_barrel(-12.2, -14.0, rng)
    hay_bale((11.8, -12.4, 0.5), 0.1)
    sec('props')
    return dict(ring=PC, logs=nlogs, racks=RK, fires=FI, stairs_y=yst, masts=MS)


# ================================================================================================ build + export
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)
rng = random.Random(1500 + VER)
INFO = {1: build_v1, 2: build_v2, 3: build_v3, 4: build_v4, 5: build_v5}[VER](rng)

allv = [v for (V, F) in GEO.values() for v in V]
lo = Vector((min(v.x for v in allv), min(v.y for v in allv), min(v.z for v in allv)))
hi = Vector((max(v.x for v in allv), max(v.y for v in allv), max(v.z for v in allv)))
OFF = Vector((0.0, 0.0, 0.0))   # built centred on (0, 0): pivot = yard middle at the sand level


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
    if VER >= 3 and m in ('ogien', 'zar_ciemny', 'snop', 'worek', 'snop_ciemny'):
        for pg in me.polygons:   # soft fire and straw (no crystal facets)
            pg.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


objs = [make_obj('prb_%s__%s' % (m, RBX[m]), m, vf, col_exp) for m, vf in GEO.items()]
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
size = hi - lo
print('MODEL v%d: tris %d, meshes %d, size x %.1f y %.1f z %.1f (x %.1f..%.1f, y %.1f..%.1f, z %.1f..%.1f)'
      % (VER, tris, len(objs), size.x, size.y, size.z, lo.x, hi.x, lo.y, hi.y, lo.z, hi.z))
prev = 0
for name, t in SECTIONS:
    print('  SECTION %-30s %5d' % (name, t - prev))
    prev = t
for o in sorted(objs, key=lambda o: -len(o.data.polygons)):
    print('  ', o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
print('INFO', INFO)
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
    sc.view_settings.exposure = float(arg('--expo', '1.45' if VER >= 4 else '0.9'))
    rr = random.Random(5)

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

    # terrace: the barracks court in front (flat), the terrace drops to the west (town below), the castle cliff
    # rises behind (+Y) and to the east
    HX, HY = (24.5, 22.5) if VER >= 5 else (14.5, 18.5)

    def gh(x, y):
        h = 0.0
        if x < -HX - 1.0:
            h -= min((-HX - 1.0 - x) * 1.6, 14.0)
        if y > HY + 2.5:
            h += min((y - HY - 2.5) * 2.2, 46.0) * (1.0 if x > -HX - 3.5 else max(0.0, 1 - (-HX - 3.5 - x) * 0.04))
        return h + 0.6 * noise.noise(Vector((x * 0.12, y * 0.12, 1.0))) * (1.0 if h > 1 else 0.15) - 0.12

    bmg = bmesh.new()
    S_, NX_, NY_ = 2.0, 110, 90
    grid = {}
    for i in range(NX_ + 1):
        for j in range(NY_ + 1):
            xx, yy = -110 + i * S_, -80 + j * S_
            inside = abs(xx) < HX and abs(yy) < HY
            grid[i, j] = bmg.verts.new((xx, yy, -0.9 if inside else gh(xx, yy)))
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
    nz.inputs['Scale'].default_value = 0.3
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp_g = nt.nodes.new('ShaderNodeValToRGB')
    ramp_g.color_ramp.elements[0].position = 0.4
    ramp_g.color_ramp.elements[0].color = (*srgb('#5F5242'), 1)
    ramp_g.color_ramp.elements[1].position = 0.62
    ramp_g.color_ramp.elements[1].color = (*srgb('#557A45'), 1)
    nt.links.new(nz.outputs['Fac'], ramp_g.inputs['Fac'])
    ramp_r = nt.nodes.new('ShaderNodeValToRGB')
    ramp_r.color_ramp.elements[0].position = 0.3
    ramp_r.color_ramp.elements[0].color = (*srgb('#4E545B'), 1)
    ramp_r.color_ramp.elements[1].position = 0.7
    ramp_r.color_ramp.elements[1].color = (*srgb('#5C6168'), 1)
    nt.links.new(nz.outputs['Fac'], ramp_r.inputs['Fac'])
    m1 = nt.nodes.new('ShaderNodeMapRange')   # rock where the ground rises / falls steeply (by height)
    absz = nt.nodes.new('ShaderNodeMath')
    absz.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs['Z'], absz.inputs[0])
    nt.links.new(absz.outputs[0], m1.inputs['Value'])
    m1.inputs['From Min'].default_value = 2.0
    m1.inputs['From Max'].default_value = 4.0
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(m1.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(ramp_g.outputs['Color'], mix.inputs[6])
    nt.links.new(ramp_r.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    mesh_from_bm(bmg, tm, 'terrain')

    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_stone = flat_mat('nb_stone', '#7A7670', 0.9)
    nb_roof = flat_mat('nb_roof', '#6E3B2E', 0.85)
    nb_roof2 = flat_mat('nb_roof2', '#343B47', 0.85)
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 4.0)

    def house(x, y, z, w, d, h, rot=0.0, roof2=False, stone=False, win_p=0.6):
        bms = {k: bmesh.new() for k in 'wrbgs'}
        rbox(bms['s' if stone else 'w'], (0, 0, h / 2), (w, d, h))
        rbox(bms['s'], (0, 0, 1.2), (w + 0.4, d + 0.4, 2.4))
        b = bms['r']
        v = [b.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.3, h - 0.4), (w / 2 + 1, -d / 2 - 1.3, h - 0.4),
                                      (w / 2 + 1, d / 2 + 1.3, h - 0.4), (-w / 2 - 1, d / 2 + 1.3, h - 0.4),
                                      (-w / 2 - 1, 0, h + d * 0.75), (w / 2 + 1, 0, h + d * 0.75))]
        for f in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)):
            b.faces.new([v[i] for i in f])
        for (yy, sg) in ((-d / 2, -1), (d / 2, 1)):
            if not stone:
                for zz in (2.5, h * 0.5, h - 0.3):
                    rbox(bms['b'], (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = max(1, int(w / 3.6))
            for k in range(n):
                xx = -w / 2 + (k + 0.5) * w / n
                for zz in (4.4, h * 0.5 + 3.0):
                    if rr.random() < win_p:
                        rbox(bms['g'], (xx, yy + sg * 0.05, zz), (1.2, 0.2, 2.2))
        for k, mm in (('w', nb_wall), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam), ('g', nb_win),
                      ('s', nb_stone)):
            o_ = mesh_from_bm(bms[k], mm, 'nb')
            o_.location = (x, y, z)
            o_.rotation_euler = (0, 0, rot)

    # the barracks (stone, slate) in front across its court, the castle keep on the cliff behind, town below west
    house(0, -56, -0.5, 44, 12, 15, 0.0, True, True, 0.75)
    house(-30, -46, -0.5, 12, 14, 18, math.pi / 2, True, True)
    house(8, 62, 44, 26, 18, 22, 0.0, True, True, 0.5)
    bmt = bmesh.new()
    rbox(bmt, (-10, 58, 60), (12, 12, 34))
    x = -16
    while x < -3:
        rbox(bmt, (x, 52, 77.5), (1.6, 1.4, 2.0))
        rbox(bmt, (x, 64, 77.5), (1.6, 1.4, 2.0))
        x += 3.0
    mesh_from_bm(bmt, nb_stone, 'keep')
    for k in range(10):
        house(-48 - (k % 3) * 16 + rr.uniform(-3, 3), -30 + (k // 3) * 18 + rr.uniform(-3, 3), -15.0,
              rr.uniform(10, 14), rr.uniform(10, 12), rr.uniform(13, 18), rr.choice((0.0, math.pi / 2)),
              rr.random() < 0.3, False, 0.55)
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(70):
        x, y = rr.uniform(-110, 110), rr.uniform(30, 150)
        if -25 < x < 30 and y < 75:
            continue
        b = bmesh.new()
        h = rr.uniform(14, 24)
        z = gh(x, y) if y < 98 else 46.0
        for k in range(3):
            ret = bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05,
                                        depth=h * 0.42)
            bmesh.ops.translate(b, vec=Vector((x, y, z + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh_from_bm(b, rr.choice(pine_m), 'pine')
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(18):
        a = math.radians(-170 + k * 20 + rr.uniform(-6, 6))
        dd = rr.uniform(420, 560)
        x, y = dd * math.sin(a), dd * math.cos(a)
        h = rr.uniform(230, 380)
        for (mm, r0, dz, cap, hh) in ((peak_m, h * 0.8, h / 2 - 30, False, h),
                                      (snow_m, h * 0.25, h - 30 - h * 0.15, True, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((x, y, dz)), verts=b.verts)
            mesh_from_bm(b, mm, 'peak')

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

    BR = 1.5 if VER >= 4 else 1.0
    light('SUN', (0, 0, 60), 1.2 * BR, (1.0, 0.66, 0.45), rot=(math.radians(74 if VER < 4 else 62), 0,
                                                              math.radians(-125)))
    light('SUN', (0, 0, 60), 0.75 * BR, (0.55, 0.62, 0.88), rot=(math.radians(40), 0, math.radians(20)))
    for p in FIRES:
        light('POINT', tuple(p), 420, (1.0, 0.66, 0.36), 0.6)
    if VER >= 5:   # v5: a weak shadowless fill so the deep shade under the towers does not read as a hole
        fl = light('SUN', (0, 0, 60), 0.35, (0.62, 0.68, 0.9), rot=(math.radians(35), 0, math.radians(160)))
        fl.data.use_shadow = False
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
            '1': dict(loc=(-18.0, -31.0, 10.5), target=(1.5, -1.0, 1.5), lens=22),
            '2': dict(loc=(-36.0, 12.0, 15.0), target=(0.0, 1.0, 1.5), lens=22),
            '3': dict(loc=(-3.0, -24.0, 5.5), target=(3.0, -10.5, 3.6), lens=24),
            'c1': dict(loc=(-10.6 + 9.0 * math.sin(0.35), -13.2 - 9.0 * math.cos(0.35), 5.4),
                       target=(-10.6, -13.2, 4.4), lens=30),
            'c2': dict(loc=(2.0, -17.5, 4.6), target=(7.6, -10.6, 3.6), lens=26),
            'c3': dict(loc=(0.0, 6.0, 4.0), target=(-3.0, 16.2, 2.0), lens=28),
            'd1': dict(loc=(1.0, -15.0, 9.0), target=(1.0, -14.9, 0.0), lens=24),
        }
    elif VER == 5:
        SHOTS = {
            '1': dict(loc=(-8.0, -50.0, 27.0), target=(1.0, 3.0, 0.5), lens=24),
            '2': dict(loc=(26.0, -46.0, 26.0), target=(0.0, 3.0, 0.5), lens=24),
            'w1': dict(loc=(-56.0, 20.0, 23.0), target=(0.0, 1.0, 2.0), lens=22),
            'b1': dict(loc=(-14.0, -30.0, 9.0), target=(-12.0, -17.0, 1.0), lens=30),
            'b2': dict(loc=(-13.0, -18.9, 30.0), target=(-13.0, -18.8, 0.0), lens=30),
            '3': dict(loc=(0.0, -36.0, 5.5), target=(0.0, -6.0, 5.0), lens=22),
            'c1': dict(loc=(3.0, -17.5, 6.5), target=(18.0, -1.0, 3.2), lens=28),
            'c2': dict(loc=(4.0, -4.0, 6.5), target=(9.0, 17.0, 2.6), lens=24),
            't1': dict(loc=(-2.0, -31.0, 9.0), target=(-10.2, -19.4, 8.5), lens=30),
            'q1': dict(loc=(18.5, -26.0, 5.0), target=(18.5, -10.0, 4.4), lens=30),
            'm1': dict(loc=(9.0, 7.0, 3.6), target=(18.0, 7.0, 3.0), lens=26),
            's1': dict(loc=(-26.0, 4.0, 3.5), target=(-18.0, 8.0, 2.0), lens=24),
            'top': dict(loc=(0.0, -0.1, 85.0), target=(0.0, 0.0, 0.0), lens=24),
        }
    elif VER == 4:
        SHOTS = {
            '1': dict(loc=(-16.0, -30.0, 10.5), target=(2.0, 2.0, 1.5), lens=22),
            '2': dict(loc=(-36.0, 12.0, 15.0), target=(0.0, 1.0, 1.5), lens=22),
            '3': dict(loc=(0.5, -21.0, 4.2), target=(1.5, -4.0, 2.4), lens=22),
            'c1': dict(loc=(-3.0, -19.5, 6.5), target=(12.0, 6.0, 3.0), lens=40),
            'c2': dict(loc=(0.3, -20.5, 5.0), target=(0.3, -9.0, 2.2), lens=26),
            'r1': dict(loc=(-0.5, -14.0, 3.2), target=(-4.3, -9.0, 2.6), lens=30),
            'm1': dict(loc=(5.0, 4.0, 3.4), target=(12.0, 6.0, 3.0), lens=30),
            't1': dict(loc=(-4.0, -1.0, 4.0), target=(-10.8, 6.0, 0.0), lens=26),
            'b1': dict(loc=(-1.0, -12.0, 7.0), target=(-5.3, -18.4, 8.0), lens=30),
        }
    elif VER == 3:
        SHOTS = {
            '1': dict(loc=(-16.0, -30.0, 10.5), target=(2.0, 2.0, 1.5), lens=22),
            '2': dict(loc=(-36.0, 12.0, 15.0), target=(0.0, 1.0, 1.5), lens=22),
            '3': dict(loc=(0.5, -21.0, 4.2), target=(3.0, -2.0, 2.6), lens=22),
            'c1': dict(loc=(10.6 - 9.0 * math.sin(0.12), -12.6 - 9.0 * math.cos(0.12) + 0.6, 5.0),
                       target=(10.6, -12.6, 4.6), lens=30),
            'c2': dict(loc=(4.6, 6.0, 4.4), target=(12.0, 6.0, 3.4), lens=26),
            'q2': dict(loc=(2.0, -11.6, 4.8), target=(10.6, -12.6, 4.4), lens=30),
            'q3': dict(loc=(0.0, -19.5, 2.0), target=(10.5, -9.0, 4.4), lens=28),
            'q4': dict(loc=(10.4 + 9 * math.sin(0.73), -5.9 - 9 * math.cos(0.73), 5.0), target=(10.4, -5.9, 4.2), lens=30),
            'm2': dict(loc=(12.0, -2.5, 4.0), target=(12.0, 6.0, 3.4), lens=28),
        }
    else:
        SHOTS = {
            '1': dict(loc=(-16.0, -30.0, 10.5), target=(2.0, 2.0, 1.5), lens=22),
            '2': dict(loc=(-36.0, 12.0, 15.0), target=(0.0, 1.0, 1.5), lens=22),
            '3': dict(loc=(2.0, -16.0, 5.0), target=(11.0, -6.0, 3.8), lens=22),
            'c1': dict(loc=(10.6, -21.0, 5.4), target=(10.6, -12.6, 4.6), lens=30),
            'c2': dict(loc=(4.0, 6.0, 4.6), target=(12.0, 6.0, 3.6), lens=26),
            'c3': dict(loc=(4.0, 6.0, 4.0), target=(4.0, 16.4, 3.0), lens=26),
        }
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, 'v%d_%s.png' % (VER, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
