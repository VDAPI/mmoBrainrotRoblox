"""Dom Alchemikow v3 (miasto.dom-alchemikow): "Pracownia Odkryc" (variant B).

A half-timbered alchemists' house (stone plinth, dark beams on plaster, steep slate roof with a cross gable over the
door) on a terrace cut into a hillside: the ground falls ~6 studs to the street in front (stepped retaining walls,
two-flight stair with a landing) and rises ~10 studs behind (cut wall). A crooked tower with a glass orangery lantern
and a bent witch-hat cap stands on the front-right corner, copper tanks and pipes on the right terrace, a herb garden
on a raised side terrace, dried herbs under the eaves, a hanging flask sign and stained glass (green, violet,
turquoise Neon next to warm #FFB35C). Inside (walk-in, door open): one warm hall with the Cauldron of Experiments in
the middle and three master stations: Ysolde (blessings, rune altar and shrine with candles, left), Fabian (potions,
alembic bench, bottle shelves, copper still and athanor, back), Orvel (stones, crystal table and transmutation circle
on the floor, right).

1 stud = 1 Blender unit, Z up, front (street) faces -Y. Origin: house centre at street level (z 0); terrace and hall
floor z = F (6). Export: one mesh per material and group: `alch_<part>__<RobloxMaterial>` (shell, interior),
`dach_<part>__...` (roof, gables, ceiling: the game hides them when the player is inside),
`AlchemyCauldron_<part>__...` (parented to the empty `AlchemyCauldron`), `ChimneyTop__Brick` (chimney pot, smoke
emitter). Render-only helpers (outer terrain, pines, grass, peaks, smoke, lights) are not exported.

    python3 art/zespol/miasto/dom-alchemikow/build.py [--render 1,2,3,4] [--samples 32] [--pct 100] [--no-glb]
"""
import bpy, bmesh, sys, os, math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix, Euler, noise

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    if name in argv:
        return argv[argv.index(name) + 1]
    return default


RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '32'))
VERSION = arg('--version', 'v01')
EXPORT = '--no-glb' not in argv

rng = random.Random(4417)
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


# STYL C palette (docs/wyglad/STYL.md); alchemy accents: green / violet / turquoise Neon beside warm #FFB35C
mat('tynk', 'Plaster', '#CFC7B6', 0.92)
mat('tynk_stary', 'Plaster', '#B8AF9D', 0.95)
# v3: inner face of the wall panels two tones darker than the outside (warm hall reads calmer, Neon pops)
mat('tynk_wn', 'Plaster', '#ADA595', 0.94)
mat('tynk_wn_stary', 'Plaster', '#9E9686', 0.96)
mat('belki', 'Wood', '#3B2A1F', 0.82)
mat('belki_ciemne', 'Wood', '#2A1E16', 0.86)
mat('dach', 'Slate', '#343B47', 0.85)
mat('dach_listwy', 'Slate', '#252A33', 0.88)
mat('kamien', 'Slate', '#8E8C88', 0.88)
mat('kamien_ciemny', 'Slate', '#5E5C59', 0.9)
mat('kamien_jasny', 'Slate', '#A7A49D', 0.86)
mat('skala', 'Slate', '#5C6168', 0.9)
mat('drzwi', 'WoodPlanks', '#2E2017', 0.88)
mat('okiennice', 'WoodPlanks', '#2F4652', 0.85)
mat('deski', 'WoodPlanks', '#4A3526', 0.88)
# v3: irregular flagstones in 3 close shades (extremes ~9% apart in brightness), no checker
mat('posadzka', 'Slate', '#5B5854', 0.9)
mat('posadzka_jasna', 'Slate', '#5F5C57', 0.88)
mat('posadzka_srednia', 'Slate', '#575450', 0.91)
mat('posadzka_ciemna', 'Slate', '#3C3936', 0.92)   # cracked / scorched tiles by the cauldron
mat('zaprawa', 'Slate', '#3E3C3A', 0.95)          # mortar behind the ashlar faces
mat('mech', 'Grass', '#4A5E34', 0.95)
mat('fuga', 'SmoothPlastic', '#1A1816', 1.0)
mat('sadza', 'Slate', '#1E1C1B', 1.0)
mat('cegla', 'Brick', '#4B3A35', 0.9)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('miedz', 'Metal', '#8A5A3C', 0.38, 0.9)
mat('mosiadz', 'SmoothPlastic', '#C9A050', 0.32, 1.0)
mat('tkanina', 'Fabric', '#1E2A44', 1.0)
mat('tkanina_jasna', 'Fabric', '#D8CFBC', 1.0)
mat('wosk', 'SmoothPlastic', '#E6DCC6', 0.6)
mat('ksiega', 'Fabric', '#5A3A24', 0.8)
mat('trawa', 'Grass', '#557A45', 0.95)
mat('trawa_ciemna', 'Grass', '#3F6136', 0.95)
mat('ziemia', 'Ground', '#5F5242', 0.95)
mat('bruk', 'Cobblestone', '#7E7B76', 0.9)
mat('bruk_ciemny', 'Cobblestone', '#66635F', 0.92)
mat('ziola', 'SmoothPlastic', '#6E6B3E', 0.95)      # dried herbs
mat('ziola_zywe', 'SmoothPlastic', '#3F6136', 0.9)
mat('lawenda', 'SmoothPlastic', '#6E5A8A', 0.9)
mat('kwiaty_cz', 'SmoothPlastic', '#B5524A', 0.85)
mat('kwiaty_zl', 'SmoothPlastic', '#D9B44A', 0.85)
mat('szklo_ciemne', 'Glass', '#2F4652', 0.1)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 5.0)
mat('zielone', 'Neon', '#5CCB7E', 0.3, 0, '#4CCB72', 4.0)
mat('fiolet', 'Neon', '#9A78F0', 0.3, 0, '#8A66F0', 4.0)
mat('turkus', 'Neon', '#44CFC2', 0.3, 0, '#36CFC0', 4.0)
# v3: exterior stained glass 40% darker than v2 (only 1 of 4 quarters per window is coloured); bright violet and
# turquoise Neon stays inside the hall
mat('szyba_zielona', 'Neon', '#3E684B', 0.3, 0, '#3E684B', 0.6)
mat('szyba_fiolet', 'Neon', '#564C77', 0.3, 0, '#564C77', 0.6)
mat('szyba_turkus', 'Neon', '#386B67', 0.3, 0, '#386B67', 0.6)
mat('ogien', 'Neon', '#FF8A3A', 0.5, 0, '#FF7A28', 5.0)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}            # GEO[(group, mat)] = [verts, faces]
CTX = [Matrix()]
GRP = ['alch']
SEC = ['misc']
SEC_TRIS = {}


def section(name):
    SEC[0] = name


@contextmanager
def group(name):
    old = GRP[0]
    GRP[0] = name
    try:
        yield
    finally:
        GRP[0] = old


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
    SEC_TRIS[SEC[0]] = SEC_TRIS.get(SEC[0], 0) + sum(len(f) - 2 for f in faces)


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


def box(m, loc, size, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def bx(m, x0, x1, y0, y1, z0, z1):
    if x1 - x0 < 1e-3 or y1 - y0 < 1e-3 or z1 - z0 < 1e-3:
        return
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))


def beam(m, p0, p1, w, d=None, up=(0, 0, 1)):
    """Box from p0 to p1 with cross-section w (side) x d (along `up` x dir)."""
    p0, p1 = Vector(p0), Vector(p1)
    v = p1 - p0
    L = v.length
    t = v.normalized()
    u = Vector(up)
    if abs(t.dot(u)) > 0.95:
        u = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
    s = t.cross(u).normalized()
    n = s.cross(t).normalized()
    R = Matrix((s, n, t)).transposed().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((w, d if d else w, L)), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ R, verts=bm.verts)
    put_bm(m, bm)


def cyl(m, loc, r1, depth, segs=12, r2=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1,
                          radius2=r1 if r2 is None else r2, depth=depth)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def tube(m, p0, p1, r, segs=6):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=d.length)
    R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ R, verts=bm.verts)
    put_bm(m, bm)


def sphere(m, loc, r, sub=1, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub if r >= 0.6 else 0, radius=r)   # small = 20 tris
    bmesh.ops.transform(bm, matrix=xform(loc, (0, 0, 0), scale), verts=bm.verts)
    put_bm(m, bm)


def lathe(m, loc, prof, segs=12, cap0=True, cap1=True, a0=0.0):
    """prof: [(r, z)] bottom to top; solid of revolution around loc's vertical axis."""
    bm = bmesh.new()
    x0, y0, z0 = loc
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((x0 + r * math.cos(a0 + 2 * math.pi * i / segs),
                                    y0 + r * math.sin(a0 + 2 * math.pi * i / segs), z0 + z)) for i in range(segs)])
    for A, B in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((A[i], A[j], B[j], B[i]))
    if cap0 and prof[0][0] > 1e-4:
        bm.faces.new(rings[0][::-1])
    if cap1 and prof[-1][0] > 1e-4:
        bm.faces.new(rings[-1])
    put_bm(m, bm)


def ring(m, loc, r_in, r_out, h, segs=20):
    bm = bmesh.new()
    x0, y0, z0 = loc
    rows = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        c, s = math.cos(a), math.sin(a)
        rows.append([bm.verts.new((x0 + r * c, y0 + r * s, z)) for r, z in
                     ((r_out, z0), (r_out, z0 + h), (r_in, z0 + h), (r_in, z0))])
    for i in range(segs):
        A, B = rows[i], rows[(i + 1) % segs]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((A[k], B[k], B[k2], A[k2]))
    put_bm(m, bm)


def flat_ring(m, cx, cy, z, r_in, r_out, segs=24):
    """Flat annulus (floor inlay): top face only, 4 cm above the floor."""
    z += 0.04
    for i in range(segs):
        a0, a1 = 2 * math.pi * i / segs, 2 * math.pi * (i + 1) / segs
        quad(m, [(cx + r_in * math.cos(a0), cy + r_in * math.sin(a0), z), (cx + r_out * math.cos(a0), cy + r_out * math.sin(a0), z),
                 (cx + r_out * math.cos(a1), cy + r_out * math.sin(a1), z), (cx + r_in * math.cos(a1), cy + r_in * math.sin(a1), z)])


def quad(m, pts):
    put(m, pts, [[0, 1, 2, 3]])


def fbm(p, oct=2):
    v, a, f = 0.0, 1.0, 1.0
    for _ in range(oct):
        v += a * noise.noise(p * f)
        a *= 0.5
        f *= 2.1
    return v


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ================================================================================================ LAYOUT
F = 6.0                    # terrace / hall floor
HX, HY = 13.0, 10.0        # house outer half sizes
WTH = 0.8                  # wall thickness
IX, IY = HX - WTH, HY - WTH  # inner faces (12.2, 9.2)
WT = F + 11.0              # wall plate
PITCH = math.radians(48)
TANP = math.tan(PITCH)
EAVE = 1.8
RIDGE = WT + HY * TANP     # roof underside at ridge (y = 0), measured from outer wall line
TX0, TX1, TY0, TY1 = -16.0, 22.0, -15.0, 13.0      # main terrace (z = F)
GX0, GX1, GY0, GY1 = -28.0, -16.0, -15.0, 10.0     # herb terrace (z = GZ)
GZ = F + 1.5
STW = 3.2                  # stair half width
ST_STEPS = 4
ST_RISE = 0.75
LAND = (-19.0, -21.5)      # landing y range, z = 3
STREET_Y = -25.5
CAUL = Vector((0.0, 0.2))  # cauldron centre
TOWER = Vector((15.6, -11.9))
CHIM = Vector((-9.2, 11.0))
CHIM_TOP = 35.6


def ground_z(x, y):
    """Natural slope: street level (0) in front, rising ~11 studs behind the house, soft bumps."""
    if y < STREET_Y + 0.5:
        return 0.0
    h = 11.5 * smooth(-24.0, 30.0, y)
    h += 1.6 * smooth(26.0, 44.0, abs(x)) * smooth(-24.0, 0.0, y)
    h += 0.9 * fbm(Vector((x * 0.06, y * 0.06, 1.7))) * smooth(-25.0, -20.0, y)
    return h


col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)

# ================================================================================================ WALLS
section('sciany')


def wall_box(W, m, a0, a1, n0, n1, z0, z1):
    """Box in wall coordinates: a along the wall, n outward from the wall centre plane."""
    c, o = W['c'], W['out']
    na, nb = sorted((c + o * n0, c + o * n1))
    if W['axis'] == 'x':
        bx(m, a0, a1, na, nb, z0, z1)
    else:
        bx(m, na, nb, a0, a1, z0, z1)


def wall_pt(W, a, n, z):
    c, o = W['c'], W['out']
    return (a, c + o * n, z) if W['axis'] == 'x' else (c + o * n, a, z)


def free_z(W, a0, a1, z0, z1):
    """Z intervals of [z0, z1] not covered by openings over the strip a0..a1."""
    iv = [(z0, z1)]
    for op in W['ops']:
        if op['a0'] < a1 - 1e-4 and op['a1'] > a0 + 1e-4:
            nxt = []
            for lo, hi in iv:
                if op['z1'] <= lo or op['z0'] >= hi:
                    nxt.append((lo, hi))
                    continue
                if op['z0'] > lo:
                    nxt.append((lo, op['z0']))
                if op['z1'] < hi:
                    nxt.append((op['z1'], hi))
            iv = nxt
    return iv


def free_a(W, a0, a1, z0, z1):
    iv = [(a0, a1)]
    for op in W['ops']:
        if op['z0'] < z1 - 1e-4 and op['z1'] > z0 + 1e-4:
            nxt = []
            for lo, hi in iv:
                if op['a1'] <= lo or op['a0'] >= hi:
                    nxt.append((lo, hi))
                    continue
                if op['a0'] > lo:
                    nxt.append((lo, op['a0']))
                if op['a1'] < hi:
                    nxt.append((op['a1'], hi))
            iv = nxt
    return iv


def op(a0, a1, z0, z1, kind='win', panes=('okna',) * 4, shutters=True, box_=False):
    return dict(a0=a0, a1=a1, z0=z0, z1=z1, kind=kind, panes=panes, shutters=shutters, box=box_)


G, V, T, W_ = 'szyba_zielona', 'szyba_fiolet', 'szyba_turkus', 'okna'
WALLS = [
    dict(name='front', axis='x', c=-(HY - WTH / 2), out=-1, lo=-IX, hi=IX, ops=[
        op(-2.6, 2.6, F, F + 7.6, 'door'),
        op(-9.8, -6.6, F + 3.0, F + 7.4, panes=(W_, W_, G, W_), box_=True),
        op(6.6, 9.8, F + 3.0, F + 7.4, panes=(W_, W_, W_, V), box_=True),
        op(-8.9, -7.5, F + 8.7, F + 10.3, panes=(W_, W_, T, W_), shutters=False),
        op(7.5, 8.9, F + 8.7, F + 10.3, panes=(W_, W_, W_, G), shutters=False)]),
    dict(name='back', axis='x', c=HY - WTH / 2, out=1, lo=-IX, hi=IX, ops=[
        op(-5.4, -2.6, F + 8.4, F + 10.3, panes=(W_,) * 4, shutters=False),
        op(1.2, 4.2, F + 7.4, F + 10.3, panes=(W_, W_, V, W_), shutters=False)]),
    dict(name='left', axis='y', c=-(HX - WTH / 2), out=-1, lo=-HY, hi=HY, ops=[
        op(-7.4, -4.4, F + 3.0, F + 7.4, panes=(V, W_, W_, W_)),
        op(4.0, 7.0, F + 3.0, F + 7.4, panes=(W_,) * 4),
        op(-0.2, 1.4, F + 8.7, F + 10.3, panes=(W_,) * 4, shutters=False)]),
    dict(name='right', axis='y', c=HX - WTH / 2, out=1, lo=-HY, hi=HY, ops=[
        op(-6.8, -3.8, F + 3.0, F + 7.4, panes=(W_, W_, W_, T)),
        op(3.6, 6.4, F + 3.0, F + 7.4, panes=(W_,) * 4),
        op(-1.6, 0.0, F + 8.7, F + 10.3, panes=(W_, T, W_, W_), shutters=False)]),
]
SILL, MID0, MID1 = F + 1.8, F + 7.7, F + 8.2
LAMP_AT = []


def wall_quad(W, m, a0, a1, n, z0, z1, face):
    """One quad in the wall plane at offset n, facing outward (face = 1) or into the hall (face = -1)."""
    qq = [wall_pt(W, a0, n, z0), wall_pt(W, a1, n, z0), wall_pt(W, a1, n, z1), wall_pt(W, a0, n, z1)]
    nrm_ = (Vector(qq[1]) - Vector(qq[0])).cross(Vector(qq[3]) - Vector(qq[0]))
    outv = Vector(wall_pt(W, a0, 1.0, z0)) - Vector(wall_pt(W, a0, 0.0, z0))
    quad(m, qq if nrm_.dot(outv) * face > 0 else qq[::-1])


def build_wall(W):
    lo, hi = W['lo'], W['hi']
    half = WTH / 2
    # plaster: strips between opening edges, z intervals around openings; aged panels low and by the chimney
    cuts = sorted({lo, hi} | {o['a0'] for o in W['ops']} | {o['a1'] for o in W['ops']} |
                  {lo + (hi - lo) * k / 3 for k in range(1, 3)})
    for a0, a1 in zip(cuts, cuts[1:]):
        for z0, z1 in free_z(W, a0, a1, F, WT):
            # v3: plaster panel = outer face + inner face (darker), edges sit against beams / window frames
            old = rng.random() < 0.35
            wall_quad(W, 'tynk_stary' if old else 'tynk', a0, a1, half, z0, z1, 1)
            wall_quad(W, 'tynk_wn_stary' if old else 'tynk_wn', a0, a1, -half, z0, z1, -1)
    # stone plinth cladding outside (two courses, alternating shades)
    for z0, z1 in ((F - 0.7, F + 0.6), (F + 0.6, SILL)):
        for a0, a1 in free_a(W, lo - (half + 0.35 if W['axis'] == 'y' else 0), hi + (half + 0.35 if W['axis'] == 'y' else 0), z0, z1):
            a = a0
            while a < a1 - 1e-3:
                L = min(a1 - a, rng.uniform(1.9, 3.2))
                if a1 - (a + L) < 0.6:
                    L = a1 - a
                m = rng.choice(('kamien', 'kamien', 'kamien_ciemny', 'kamien_jasny'))
                # v3: plinth stone = face + top (back and bottom sit in the wall / mortar)
                nf = half + 0.32 + rng.uniform(-0.04, 0.05)
                wall_quad(W, m, a + 0.04, a + L - 0.04, nf, z0 + 0.04, z1 - 0.04, 1)
                tq = [wall_pt(W, a + 0.04, half - 0.05, z1 - 0.04), wall_pt(W, a + L - 0.04, half - 0.05, z1 - 0.04),
                      wall_pt(W, a + L - 0.04, nf, z1 - 0.04), wall_pt(W, a + 0.04, nf, z1 - 0.04)]
                tn = (Vector(tq[1]) - Vector(tq[0])).cross(Vector(tq[3]) - Vector(tq[0]))
                quad(m, tq if tn.z > 0 else tq[::-1])
                a += L
            wall_box(W, 'fuga', a0, a1, half - 0.05, half + 0.22, z0, z1)
    # inner wainscot (warm planks)
    for a0, a1 in free_a(W, lo, hi, F, F + 1.6):
        wall_box(W, 'deski', a0, a1, -half - 0.12, -half, F, F + 1.6)
        wall_box(W, 'belki', a0, a1, -half - 0.2, -half, F + 1.6, F + 1.8)
    # timber frame (passes through the wall, visible both sides)
    dn = (-half - 0.12, half + 0.12)
    for z0, z1 in ((SILL, SILL + 0.4), (MID0, MID1), (WT - 0.55, WT)):
        for a0, a1 in free_a(W, lo, hi, z0, z1):
            wall_box(W, 'belki', a0, a1, *dn, z0 + rng.uniform(-0.03, 0.03), z1 + rng.uniform(-0.03, 0.03))
    posts = {lo + 0.25, hi - 0.25}
    for o in W['ops']:
        posts |= {o['a0'] - 0.22, o['a1'] + 0.22}
    posts = sorted(posts)
    extra = []
    for p, q in zip(posts, posts[1:]):
        k = int((q - p) / 3.3)
        extra += [p + (q - p) * i / (k + 1) for i in range(1, k + 1)]
    posts = sorted(set(posts) | set(extra))
    for p in posts:
        for z0, z1 in free_z(W, p - 0.22, p + 0.22, SILL + 0.4, WT - 0.55):
            wall_box(W, 'belki', p - 0.22, p + 0.22, *dn, z0, z1)
    # braces in solid panels (alternating), aged timber does not run perfectly straight
    for i, (p, q) in enumerate(zip(posts, posts[1:])):
        for (z0, z1) in ((SILL + 0.4, MID0), (MID1, WT - 0.55)):
            if q - p < 1.2 or free_a(W, p + 0.22, q - 0.22, z0, z1) != [(p + 0.22, q - 0.22)]:
                continue
            if (i + (z0 > MID0)) % 2:
                A, B = (p + 0.22, z0), (q - 0.22, z1)
            else:
                A, B = (q - 0.22, z0), (p + 0.22, z1)
            for s in (1,) if W['name'] != 'left' else (-1, 1):   # inside only where Ysolde's wall is seen
                nn = s * (half + 0.06)
                beam('belki_ciemne' if rng.random() < 0.3 else 'belki', wall_pt(W, A[0], nn, A[1]),
                     wall_pt(W, B[0], nn, B[1] + rng.uniform(-0.08, 0.08)), 0.34, 0.14,
                     up=(0, 1, 0) if W['axis'] == 'x' else (1, 0, 0))
    # openings
    for o in W['ops']:
        if o['kind'] == 'door':
            build_door(W, o)
        else:
            build_window(W, o)


def build_window(W, o):
    a0, a1, z0, z1 = o['a0'], o['a1'], o['z0'], o['z1']
    am, zm = (a0 + a1) / 2, (z0 + z1) / 2
    half = WTH / 2
    # stained-glass panes (4 quadrants), mullion cross, frame
    quads = ((a0, am, z0, zm), (am, a1, z0, zm), (a0, am, zm, z1), (am, a1, zm, z1))
    for (qa0, qa1, qz0, qz1), pm in zip(quads, o['panes']):
        wall_box(W, pm, qa0, qa1, -0.06, 0.06, qz0, qz1)
    wall_box(W, 'belki', am - 0.09, am + 0.09, -0.16, 0.16, z0, z1)
    wall_box(W, 'belki', a0, a1, -0.16, 0.16, zm - 0.09, zm + 0.09)
    for (fa0, fa1, fz0, fz1) in ((a0, a1, z0, z0 + 0.18), (a0, a1, z1 - 0.18, z1), (a0, a0 + 0.18, z0, z1),
                                 (a1 - 0.18, a1, z0, z1)):
        wall_box(W, 'belki_ciemne', fa0, fa1, -half - 0.02, half + 0.02, fz0, fz1)
    # lead lines on the coloured panes (thin diamond grid)
    if any(p != 'okna' for p in o['panes']):
        # brass rim on coloured windows (outside only)
        wall_box(W, 'mosiadz', a0 - 0.05, a1 + 0.05, half + 0.02, half + 0.08, z1, z1 + 0.12)
    # sill outside
    wall_box(W, 'kamien_jasny', a0 - 0.3, a1 + 0.3, half - 0.1, half + 0.45, z0 - 0.3, z0)
    # v2: soot / grime streak running down from the sill over the plaster and the plinth (narrows downwards)
    if z0 > SILL + 1.0:
        sw = (a1 - a0) * 0.42
        for (n_, zt, zb, wt, wb) in ((half + 0.015, z0 - 0.3, SILL + 0.4, sw, sw * 0.6), (half + 0.4, SILL, F + 0.1, sw * 0.6, sw * 0.25))[1 if o['box'] else 0:]:
            qq = [wall_pt(W, am - wb, n_, zb), wall_pt(W, am + wb, n_, zb), wall_pt(W, am + wt * 0.9, n_, zt), wall_pt(W, am - wt, n_, zt)]
            nrm_ = (Vector(qq[1]) - Vector(qq[0])).cross(Vector(qq[3]) - Vector(qq[0]))
            outv = Vector(wall_pt(W, am, 1.0, zb)) - Vector(wall_pt(W, am, 0.0, zb))
            quad('sadza', qq if nrm_.dot(outv) > 0 else qq[::-1])
    if o['shutters']:
        w = (a1 - a0) / 2
        for s, edge in ((-1, a0), (1, a1)):
            sa0, sa1 = sorted((edge, edge + s * w))
            sa0 += 0.05 * s if s > 0 else 0
            wall_box(W, 'okiennice', sa0 + s * 0.25, sa1 + s * 0.25, half + 0.14, half + 0.26, z0 + 0.05, z1 - 0.05)
            for zz in (z0 + 0.6, z1 - 0.6):
                wall_box(W, 'belki_ciemne', sa0 + s * 0.25 + 0.1, sa1 + s * 0.25 - 0.1, half + 0.26, half + 0.34, zz - 0.1, zz + 0.1)
    if o['box']:
        # herb box under the big front windows
        wall_box(W, 'belki', a0 - 0.1, a1 + 0.1, half + 0.45, half + 1.25, z0 - 1.25, z0 - 0.35)
        for i in range(7):
            a = a0 + 0.1 + (a1 - a0 - 0.2) * (i + 0.5) / 7
            mm = ('ziola_zywe', 'lawenda', 'kwiaty_zl', 'ziola_zywe', 'kwiaty_cz', 'lawenda', 'ziola_zywe')[i]
            p = wall_pt(W, a, half + 0.85, z0 - 0.3)
            sphere(mm, p, 0.38, 1, (1.0, 1.0, rng.uniform(0.8, 1.4)))


DOOR = {}


def build_door(W, o):
    a0, a1, z0, z1 = o['a0'], o['a1'], o['z0'], o['z1']
    half = WTH / 2
    # heavy jambs and lintel with a keystone
    wall_box(W, 'belki_ciemne', a0 - 0.35, a0, -half - 0.1, half + 0.15, z0, z1)
    wall_box(W, 'belki_ciemne', a1, a1 + 0.35, -half - 0.1, half + 0.15, z0, z1)
    wall_box(W, 'belki_ciemne', a0 - 0.6, a1 + 0.6, -half - 0.1, half + 0.2, z1, z1 + 0.6)
    wall_box(W, 'mosiadz', -0.35, 0.35, half + 0.2, half + 0.3, z1 + 0.05, z1 + 0.55)
    wall_box(W, 'kamien_jasny', a0 - 0.4, a1 + 0.4, -half, half + 0.6, z0 - 0.3, z0 + 0.06)
    # two leaves, open outward ~105 deg against the terrace
    w = (a1 - a0) / 2
    for s, hinge in ((-1, a0), (1, a1)):
        ang = math.radians(105)
        dA = -s
        hp = Vector(wall_pt(W, hinge, half + 0.15, z0 + 0.1))
        tip = Vector(wall_pt(W, hinge + dA * math.cos(ang) * w, half + 0.15 + math.sin(ang) * w, z0 + 0.1))
        for zz0, zz1, m, th in ((z0 + 0.1, z1 - 0.1, 'drzwi', 0.22),):
            beam(m, hp + Vector((0, 0, (zz1 - zz0) / 2)), tip + Vector((0, 0, (zz1 - zz0) / 2)), zz1 - zz0, th,
                 up=(0, 0, 1))
        for zz in (z0 + 1.2, z0 + 3.8, z1 - 1.2):
            beam('metal', hp + Vector((0, 0, zz - z0)), hp.lerp(tip, 0.8) + Vector((0, 0, zz - z0)), 0.22, 0.3)
        DOOR[s] = (hp, tip)


for Wd in WALLS:
    build_wall(Wd)

# corner posts and wall plate overhang
for sx in (-1, 1):
    for sy in (-1, 1):
        bx('belki_ciemne', sx * HX - 0.35, sx * HX + 0.35, sy * HY - 0.35, sy * HY + 0.35, SILL, WT)
        bx('kamien_jasny', sx * HX - 0.6, sx * HX + 0.6, sy * HY - 0.6, sy * HY + 0.6, F - 0.7, SILL + 0.2)

# door lanterns
for s in (-1, 1):
    x = s * 3.7
    y = -HY - 0.75
    bx('metal', x - 0.08, x + 0.08, -HY - 0.9, -HY, F + 6.5, F + 6.65)
    bx('metal', x - 0.35, x + 0.35, y - 0.35, y + 0.35, F + 5.2, F + 5.35)
    bx('okna', x - 0.26, x + 0.26, y - 0.26, y + 0.26, F + 5.35, F + 6.15)
    for dx in (-1, 1):
        for dy in (-1, 1):
            bx('metal', x + dx * 0.3 - 0.04, x + dx * 0.3 + 0.04, y + dy * 0.3 - 0.04, y + dy * 0.3 + 0.04, F + 5.35, F + 6.15)
    cyl('metal', (x, y, F + 6.35), 0.45, 0.4, 4, 0.05, rot=(0, 0, math.pi / 4))
    LAMP_AT.append((x, y, F + 5.8))

# ================================================================================================ FLOOR (inside)
section('posadzka')
bx('fuga', -IX, IX, -IY, IY, F - 0.4, F - 0.02)
# v3: irregular flagstones of different sizes (rows of varying depth, stones of varying width, a few split in two),
# 3 close shades picked at random, corners nudged so no joint runs ruler-straight across the hall. 2 cracked +
# 2 scorched stones just outside the brass ring (door side / toward Ysolde).
frng = random.Random(9031)
STONES = []
y = -IY
while y < IY - 0.05:
    h = frng.uniform(1.1, 2.3)
    if IY - (y + h) < 0.8:
        h = IY - y
    x = -IX
    while x < IX - 0.05:
        w = frng.uniform(1.0, 2.8)
        if IX - (x + w) < 0.8:
            w = IX - x
        if w > 2.1 and h > 1.7 and frng.random() < 0.35:      # split a big one into two
            k = frng.uniform(0.4, 0.6)
            STONES += [(x, x + w, y, y + h * k), (x, x + w, y + h * k, y + h)]
        else:
            STONES.append((x, x + w, y, y + h))
        x += w
    y += h
# corner nudges are a smooth function of the point, so stones that share a joint move it the same way
def nud(px, py):
    ex, ey = abs(abs(px) - IX) < 1e-3, abs(abs(py) - IY) < 1e-3
    dx = 0.0 if ex else 0.22 * noise.noise(Vector((px * 1.3, py * 0.25, 7.7)))
    dy = 0.0 if ey else 0.2 * noise.noise(Vector((px * 0.3, py * 1.9, 3.3)))
    return px + dx, py + dy
_cen = lambda st: ((st[0] + st[1]) / 2, (st[2] + st[3]) / 2)
_near = sorted(range(len(STONES)), key=lambda k: abs(math.hypot(_cen(STONES[k])[0] - CAUL.x, _cen(STONES[k])[1] - CAUL.y) - 3.7))
_near = [k for k in _near if _cen(STONES[k])[1] < CAUL.y + 2.0][:4]
CRACKED, DARK = set(_near[0::2]), set(_near[1::2])
SHADES = ('posadzka', 'posadzka_jasna', 'posadzka_srednia')
for k, (x0, x1, y0, y1) in enumerate(STONES):
    g = 0.05
    c = [nud(x0, y0), nud(x1, y0), nud(x1, y1), nud(x0, y1)]
    cx, cy = _cen((x0, x1, y0, y1))
    c = [(px + (g if px < cx else -g), py + (g if py < cy else -g)) for px, py in c]
    z = F + frng.uniform(-0.03, 0.03)
    m = frng.choice(SHADES)
    if k in CRACKED:
        # scorched stone split by a crack: darker part, the mortar shows in the crack
        kk = frng.uniform(0.35, 0.6)
        L = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        a0, a1 = L(c[0], c[3], kk - 0.03), L(c[1], c[2], kk + 0.08)
        b0, b1 = L(c[0], c[3], kk + 0.04), L(c[1], c[2], kk + 0.15)
        quad('posadzka_ciemna', [(*c[0], z), (*c[1], z), (*a1, z), (*a0, z)])
        quad(m, [(*b0, z), (*b1, z), (*c[2], z), (*c[3], z)])
        continue
    if k in DARK:
        m = 'posadzka_ciemna'
    quad(m, [(px, py, z) for px, py in c])
# brass ring inlaid around the cauldron and a worn path rug from the door
flat_ring('mosiadz', CAUL.x, CAUL.y, F + 0.0, 2.55, 2.75, 24)
bx('tkanina', -1.6, 1.6, -IY + 0.3, -3.2, F, F + 0.05)
bx('mosiadz', -1.45, 1.45, -IY + 0.45, -IY + 0.55, F, F + 0.07)
bx('mosiadz', -1.45, 1.45, -3.45, -3.35, F, F + 0.07)

# ================================================================================================ CAULDRON
section('kociol')
with group('AlchemyCauldron'):
    cx, cy = CAUL
    # octagonal stone hearth ring with an ember bed
    lathe('kamien_ciemny', (cx, cy, F), [(2.05, 0.0), (2.05, 0.75), (1.85, 0.95), (1.5, 0.95), (1.5, 0.3)], 8,
          cap0=False, cap1=False, a0=math.pi / 8)
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4
        box('kamien_jasny', (cx + 1.8 * math.cos(a), cy + 1.8 * math.sin(a), F + 0.98), (0.55, 0.9, 0.1), (0, 0, a))
    cyl('ogien', (cx, cy, F + 0.35), 1.5, 0.1, 8)
    for k in range(5):
        a = k * 1.3
        box('sadza', (cx + 0.8 * math.cos(a), cy + 0.8 * math.sin(a), F + 0.5), (0.9, 0.3, 0.25), (0, 0.2, a))
    # iron pot (bulging), thick rim, three legs, two ring handles
    lathe('metal', (cx, cy, F), [(0.6, 0.85), (1.25, 1.0), (1.7, 1.6), (1.85, 2.4), (1.75, 3.05), (1.6, 3.3),
                                 (1.82, 3.38), (1.82, 3.58), (1.5, 3.58), (1.5, 3.2)], 16, cap0=True, cap1=False)
    lathe('mosiadz', (cx, cy, F), [(1.86, 2.25), (1.9, 2.35), (1.9, 2.55), (1.86, 2.65)], 16, False, False)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.3
        beam('metal', (cx + 1.05 * math.cos(a), cy + 1.05 * math.sin(a), F + 1.1),
             (cx + 1.35 * math.cos(a), cy + 1.35 * math.sin(a), F + 0.3), 0.3)
    for s in (-1, 1):
        ring('metal', (cx + s * 1.95, cy, F + 2.95), 0.22, 0.34, 0.12, 6)
    # bubbling brew (green), bubbles, a ladle
    cyl('zielone', (cx, cy, F + 3.28), 1.52, 0.1, 16)
    for (bx_, by_, br) in ((0.4, 0.3, 0.32), (-0.6, -0.2, 0.24), (0.1, -0.7, 0.2), (-0.3, 0.75, 0.18), (0.85, -0.4, 0.15)):
        sphere('zielone', (cx + bx_, cy + by_, F + 3.36), br, 1, (1, 1, 0.6))
    beam('belki', (cx + 0.6, cy - 0.5, F + 3.0), (cx + 2.3, cy - 1.6, F + 5.0), 0.14)
    sphere('miedz', (cx + 0.5, cy - 0.42, F + 3.05), 0.32, 1, (1, 1, 0.5))

# ================================================================================================ STATIONS
NPC = {}
section('ysolde')
# Ysolde (blessings), left wall: shrine niche, rune altar, candles, lectern
YS = Vector((-10.0, 0.6))
NPC['Ysolde (alchemist, blessings)'] = (YS.x, YS.y, 0.0)    # faces +X (towards the cauldron)
cyl('tkanina', (YS.x + 0.8, YS.y, F + 0.03), 2.6, 0.06, 12)
lathe('mosiadz', (YS.x + 0.8, YS.y, F + 0.06), [(2.45, 0), (2.6, 0)], 12, False, False)
# shrine on the wall: wooden niche with arched top, sun emblem, white cloth, candle shelves
x_w = -IX
bx('belki_ciemne', x_w, x_w + 0.5, YS.y - 2.2, YS.y + 2.2, F, F + 0.9)
bx('belki', x_w, x_w + 0.35, YS.y - 1.9, YS.y - 1.6, F + 0.9, F + 6.2)
bx('belki', x_w, x_w + 0.35, YS.y + 1.6, YS.y + 1.9, F + 0.9, F + 6.2)
bx('belki', x_w, x_w + 0.4, YS.y - 2.0, YS.y + 2.0, F + 6.2, F + 6.6)
beam('belki', (x_w + 0.2, YS.y - 1.9, F + 6.6), (x_w + 0.2, YS.y, F + 7.7), 0.4, 0.4)
beam('belki', (x_w + 0.2, YS.y + 1.9, F + 6.6), (x_w + 0.2, YS.y, F + 7.7), 0.4, 0.4)
bx('tkanina_jasna', x_w + 0.02, x_w + 0.08, YS.y - 1.6, YS.y + 1.6, F + 1.0, F + 6.2)
cyl('mosiadz', (x_w + 0.25, YS.y, F + 4.6), 0.85, 0.1, 16, rot=(0, math.pi / 2, 0))
cyl('okna', (x_w + 0.32, YS.y, F + 4.6), 0.5, 0.06, 12, rot=(0, math.pi / 2, 0))
for k in range(12):
    a = k * math.pi / 6
    beam('mosiadz', (x_w + 0.25, YS.y + 0.95 * math.cos(a), F + 4.6 + 0.95 * math.sin(a)),
         (x_w + 0.25, YS.y + 1.35 * math.cos(a), F + 4.6 + 1.35 * math.sin(a)), 0.12, 0.06)
CANDLES = []


def candle(x, y, z, h=0.6, r=0.09):
    cyl('wosk', (x, y, z + h / 2), r, h, 5)
    sphere('okna', (x, y, z + h + 0.1), r * 0.9, 0, (1, 1, 1.8))
    CANDLES.append((x, y, z + h + 0.1))


for k, (dy, h) in enumerate(((-1.6, 0.9), (-1.1, 0.6), (-0.6, 1.1), (0.6, 0.7), (1.1, 1.2), (1.6, 0.5), (0.0, 0.4))):
    candle(x_w + 0.3, YS.y + dy, F + 0.9, h, 0.11)
bx('belki', x_w, x_w + 0.6, YS.y - 1.4, YS.y + 1.4, F + 2.9, F + 3.05)
for dy in (-1.1, -0.5, 0.5, 1.1):
    candle(x_w + 0.35, YS.y + dy, F + 3.05, rng.uniform(0.3, 0.6), 0.08)
# altar table with glowing runes (warm gold) in the top
ax = YS.x + 2.3
bx('kamien_jasny', ax - 0.75, ax + 0.75, YS.y - 1.8, YS.y + 1.8, F + 2.35, F + 2.6)
bx('kamien', ax - 0.6, ax + 0.6, YS.y - 1.6, YS.y + 1.6, F, F + 0.35)
for dy in (-1.3, 1.3):
    bx('kamien', ax - 0.45, ax + 0.45, YS.y + dy - 0.3, YS.y + dy + 0.3, F + 0.35, F + 2.35)
bx('tkanina', ax - 0.78, ax + 0.78, YS.y - 0.5, YS.y + 0.5, F + 1.3, F + 2.62)
for k in range(7):
    yy = YS.y - 1.5 + k * 0.5
    bx('okna', ax + 0.55, ax + 0.7, yy - 0.12 + (k % 2) * 0.05, yy + 0.12, F + 2.62, F + 2.66)
    bx('okna', ax - 0.2, ax + 0.2, yy - 0.04, yy + 0.04, F + 2.6, F + 2.64)
for dy in (-1.55, 1.55):
    candle(ax - 0.4, YS.y + dy, F + 2.6, 0.55, 0.1)
    candle(ax + 0.35, YS.y + dy * 0.85, F + 2.6, 0.35, 0.08)
cyl('mosiadz', (ax, YS.y + 0.6, F + 2.7), 0.35, 0.2, 8, 0.25)
bx('ksiega', ax - 0.45, ax + 0.35, YS.y - 0.9, YS.y - 0.1, F + 2.6, F + 2.72)
bx('tkanina_jasna', ax - 0.4, ax + 0.3, YS.y - 0.85, YS.y - 0.15, F + 2.72, F + 2.76)
sphere('mosiadz', (ax + 0.2, YS.y + 1.0, F + 2.75), 0.18, 1)
# hanging blessing banner behind her shoulder
bx('tkanina', x_w + 0.05, x_w + 0.12, YS.y + 2.6, YS.y + 4.0, F + 4.0, F + 8.4)
bx('mosiadz', x_w + 0.05, x_w + 0.16, YS.y + 3.1, YS.y + 3.5, F + 6.0, F + 6.8)

section('fabian')
# Fabian (potions, elixirs, oils), back wall: alembic bench, bottle shelves; copper still (right corner), athanor (left)
FB = Vector((2.6, 7.6))
NPC['Fabian (alchemist_distiller, potions)'] = (FB.x, FB.y, 0.0)   # faces -Y
by0 = 5.0
bx('belki', FB.x - 2.6, FB.x + 2.6, by0, by0 + 1.4, F + 2.45, F + 2.7)
for dx in (-2.35, 2.35):
    for dy in (0.2, 1.2):
        bx('belki_ciemne', FB.x + dx - 0.15, FB.x + dx + 0.15, by0 + dy - 0.15, by0 + dy + 0.15, F, F + 2.45)
bx('belki_ciemne', FB.x - 2.4, FB.x + 2.4, by0 + 0.1, by0 + 1.3, F + 0.6, F + 0.75)
# under-bench barrels / jars
for dx in (-1.4, 0.0, 1.4):
    lathe('belki', (FB.x + dx, by0 + 0.7, F + 0.75), [(0.42, 0), (0.5, 0.45), (0.42, 0.9)], 7)
# alembic: round flask on a burner, helmet, beak into a receiver
ab = Vector((FB.x - 1.4, by0 + 0.7, F + 2.7))
cyl('metal', (ab.x, ab.y, ab.z + 0.25), 0.35, 0.5, 6)
sphere('okna', (ab.x, ab.y, ab.z + 0.35), 0.16, 0)
lathe('zielone', (ab.x, ab.y, ab.z + 0.5), [(0.05, 0), (0.45, 0.25), (0.5, 0.5), (0.35, 0.8), (0.15, 0.95), (0.15, 1.3)], 8, True, False)
lathe('miedz', (ab.x, ab.y, ab.z + 1.3), [(0.3, 0), (0.4, 0.2), (0.25, 0.5), (0.05, 0.6)], 8, True, False)
tube('miedz', (ab.x + 0.2, ab.y, ab.z + 1.6), (ab.x + 1.5, ab.y - 0.1, ab.z + 0.8), 0.07, 5)
lathe('fiolet', (ab.x + 1.6, ab.y - 0.1, ab.z), [(0.05, 0), (0.3, 0.15), (0.32, 0.4), (0.12, 0.65), (0.1, 0.85)], 7, True, True)
# retort and test-tube rack
rt = Vector((FB.x + 1.3, by0 + 0.6, F + 2.7))
sphere('turkus', (rt.x, rt.y, rt.z + 0.4), 0.42, 1)
tube('szklo_ciemne', (rt.x + 0.25, rt.y, rt.z + 0.65), (rt.x + 1.1, rt.y - 0.5, rt.z + 0.5), 0.07, 5)
bx('belki_ciemne', rt.x - 0.9, rt.x - 0.1, rt.y - 0.8, rt.y - 0.5, F + 2.7, F + 2.85)
for k, mm in enumerate(('zielone', 'fiolet', 'okna', 'turkus')):
    cyl(mm, (rt.x - 0.8 + k * 0.2, rt.y - 0.65, F + 2.95), 0.06, 0.5, 5)
# ingredient bowls / mortar
cyl('kamien_jasny', (FB.x + 0.1, by0 + 0.4, F + 2.85), 0.32, 0.3, 8, 0.22)
beam('belki', (FB.x + 0.1, by0 + 0.4, F + 2.9), (FB.x + 0.3, by0 + 0.2, F + 3.5), 0.08)
# back-wall bottle shelves (both sides of the back window)
BOTTLE_M = ('zielone', 'fiolet', 'turkus', 'okna', 'szklo_ciemne', 'szklo_ciemne', 'miedz')


def bottle(x, y, z, kind=None):
    m = kind or rng.choice(BOTTLE_M)
    h = rng.uniform(0.35, 0.75)
    r = rng.uniform(0.12, 0.22)
    sq = rng.random() < 0.3
    if sq:
        bx(m, x - r, x + r, y - r, y + r, z, z + h)
    else:
        cyl(m, (x, y, z + h / 2), r, h, 5)
    bx('szklo_ciemne' if m != 'szklo_ciemne' else 'wosk', x - r * 0.4, x + r * 0.4, y - r * 0.4, y + r * 0.4, z + h, z + h + 0.24)


def shelf(x0, x1, y_wall, depth, zs, fill=0.75):
    for z in zs:
        bx('belki', x0, x1, y_wall - depth, y_wall, z - 0.12, z)
        x = x0 + 0.25
        while x < x1 - 0.25:
            if rng.random() < fill:
                bottle(x, y_wall - depth / 2, z)
            x += rng.uniform(0.38, 0.55)
    for xb in (x0 + 0.1, x1 - 0.1):  # uprights
        bx('belki_ciemne', xb - 0.08, xb + 0.08, y_wall - depth, y_wall, zs[0] - 0.6, zs[-1] + 0.2)


shelf(-0.4, 5.6, IY, 0.55, (F + 3.4, F + 4.6, F + 5.8, F + 7.0), 0.62)
shelf(-6.2, -2.0, IY, 0.55, (F + 3.0, F + 4.4, F + 5.8), 0.55)
# hanging copper pans and a herb rail over the bench
for k, x in enumerate((-0.2, 0.6, 5.2)):
    cyl('miedz', (x, IY - 0.15, F + 8.3 - k * 0.2), 0.32, 0.08, 8, rot=(math.pi / 2, 0, 0))
# copper pot still (right-back corner) + worm-tub condenser
ST = Vector((9.6, 7.1))
lathe('cegla', (ST.x, ST.y, F), [(1.6, 0), (1.6, 1.4), (1.35, 1.6)], 8, True, True, math.pi / 8)
bx('ogien', ST.x - 0.5, ST.x + 0.5, ST.y - 1.62, ST.y - 1.5, F + 0.3, F + 1.0)
lathe('miedz', (ST.x, ST.y, F + 1.6), [(1.0, 0), (1.35, 0.6), (1.3, 1.4), (0.8, 2.0), (0.45, 2.2), (0.5, 2.6),
                                       (0.8, 3.0), (0.6, 3.5), (0.12, 3.7)], 12)
lathe('mosiadz', (ST.x, ST.y, F + 1.6), [(1.37, 0.85), (1.39, 1.0)], 12, False, False)
CN = Vector((10.4, 3.7))
lathe('belki', (CN.x, CN.y, F), [(0.95, 0), (1.05, 1.1), (0.95, 2.2)], 10)
lathe('metal', (CN.x, CN.y, F), [(1.0, 0.5), (1.03, 0.62)], 10, False, False)
lathe('metal', (CN.x, CN.y, F), [(1.03, 1.6), (1.0, 1.72)], 10, False, False)
cyl('turkus', (CN.x, CN.y, F + 2.2), 0.85, 0.06, 10)
pts = [(ST.x - 0.1, ST.y - 0.1, F + 5.2), (ST.x + 0.2, ST.y - 1.6, F + 4.9), (CN.x, CN.y + 0.3, F + 3.6),
       (CN.x, CN.y, F + 2.3)]
for p0, p1 in zip(pts, pts[1:]):
    tube('miedz', p0, p1, 0.11, 6)
for k in range(3):
    ring('miedz', (CN.x, CN.y, F + 2.4 + 0.3 * k), 0.4, 0.5, 0.1, 6)
# pipe from the still through the right wall (to the outside tanks)
tube('miedz', (ST.x + 0.4, ST.y - 0.3, F + 3.6), (IX + 0.9, 1.5 + 0.0, F + 7.2), 0.14, 6)
# athanor (brick tower furnace) in the left-back corner, feeds the chimney
AT = Vector((-9.4, 7.4))
bx('cegla', AT.x - 1.3, AT.x + 1.3, AT.y - 1.3, IY, F, F + 4.6)
lathe('cegla', (AT.x, AT.y + 0.2, F + 4.6), [(1.35, 0), (0.9, 1.2), (0.6, 1.4)], 6, False, True, math.pi / 6)
bx('cegla', AT.x - 0.55, AT.x + 0.55, AT.y - 0.3, IY, F + 5.9, WT)
bx('ogien', AT.x - 0.55, AT.x + 0.55, AT.y - 1.36, AT.y - 1.28, F + 0.8, F + 1.9)
bx('kamien_jasny', AT.x - 0.85, AT.x + 0.85, AT.y - 1.45, AT.y - 1.3, F + 1.9, F + 2.25)
bx('metal', AT.x - 0.5, AT.x + 0.5, AT.y - 1.42, AT.y - 1.32, F + 2.6, F + 3.4)
sphere('fiolet', (AT.x, AT.y - 1.5, F + 4.9), 0.35, 1)
for k in range(5):
    bx('sadza', AT.x - 1.32, AT.x + 1.32, AT.y - 1.32, AT.y - 1.2, F + 3.4 + k * 0.25, F + 3.5 + k * 0.25)
bx('sadza', AT.x - 0.6, AT.x + 0.6, AT.y - 0.35, AT.y - 0.28, F + 6.0, WT)

section('orvel')
# Orvel (eternal stones, transmutation), right wall: crystal table, stone shelf, transmutation circle on the floor
OR = Vector((10.0, -0.9))
NPC['Orvel (alchemist_transmuter, stones)'] = (OR.x, OR.y, 0.0)    # faces -X
cyl('tkanina', (OR.x - 0.6, OR.y, F + 0.03), 2.4, 0.06, 12)
tx = OR.x - 2.3
bx('belki', tx - 0.8, tx + 0.8, OR.y - 2.0, OR.y + 2.0, F + 2.4, F + 2.65)
for dy in (-1.7, 1.7):
    bx('belki_ciemne', tx - 0.6, tx + 0.6, OR.y + dy - 0.18, OR.y + dy + 0.18, F, F + 2.4)
bx('belki_ciemne', tx - 0.18, tx + 0.18, OR.y - 1.7, OR.y + 1.7, F + 0.8, F + 1.1)


def crystal(x, y, z, h, r, m, lean=(0.0, 0.0)):
    bm = bmesh.new()
    n = 6
    base = [bm.verts.new((x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z)) for i in range(n)]
    mid = [bm.verts.new((x + lean[0] * h * 0.7 + r * math.cos(2 * math.pi * i / n), y + lean[1] * h * 0.7 + r * math.sin(2 * math.pi * i / n), z + h * 0.7)) for i in range(n)]
    tip = bm.verts.new((x + lean[0] * h, y + lean[1] * h, z + h))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((base[i], base[j], mid[j], mid[i]))
        bm.faces.new((mid[i], mid[j], tip))
    bm.faces.new(base[::-1])
    put_bm(m, bm)


def cluster(x, y, z, s, ms):
    crystal(x, y, z, 1.1 * s, 0.2 * s, ms[0])
    crystal(x + 0.25 * s, y + 0.1 * s, z, 0.7 * s, 0.14 * s, ms[1 % len(ms)], (0.35, 0.1))
    crystal(x - 0.2 * s, y - 0.15 * s, z, 0.6 * s, 0.13 * s, ms[0], (-0.3, -0.2))
    crystal(x + 0.0, y - 0.28 * s, z, 0.5 * s, 0.11 * s, ms[1 % len(ms)], (0.0, -0.4))


lathe('kamien_ciemny', (tx, OR.y + 0.9, F + 2.65), [(0.5, 0), (0.42, 0.25)], 6)
cluster(tx, OR.y + 0.9, F + 2.9, 1.0, ('fiolet', 'turkus'))
cluster(tx + 0.2, OR.y - 1.3, F + 2.65, 0.7, ('turkus',))
for k, mm in enumerate(('okna', 'zielone', 'fiolet', 'turkus')):
    sphere(mm, (tx - 0.4 + 0.3 * k, OR.y - 0.3, F + 2.78), 0.13, 1)
# balance scale
bx('mosiadz', tx + 0.35, tx + 0.45, OR.y - 0.25, OR.y - 0.15, F + 2.65, F + 3.7)
bx('mosiadz', tx + 0.36, tx + 0.44, OR.y - 0.9, OR.y + 0.5, F + 3.62, F + 3.7)
for dy in (-0.85, 0.45):
    cyl('mosiadz', (tx + 0.4, OR.y + dy, F + 3.2), 0.25, 0.05, 8)
bx('kamien_jasny', tx - 0.6, tx - 0.1, OR.y + 1.4, OR.y + 1.9, F + 2.65, F + 2.75)
# wall shelf of eternal stones behind him
for z in (F + 3.6, F + 5.0):
    bx('belki', IX - 0.6, IX, OR.y - 2.0, OR.y + 2.0, z - 0.12, z)
    for k in range(6):
        mm = ('fiolet', 'kamien_ciemny', 'turkus', 'okna', 'kamien', 'zielone')[(k + int(z)) % 6]
        sphere(mm, (IX - 0.3, OR.y - 1.6 + k * 0.64, z + 0.2), 0.2, 1)
cluster(IX - 0.7, OR.y + 2.6, F, 1.6, ('fiolet', 'turkus'))
# transmutation circle on the floor (turquoise inlay), in front of his table
TC = Vector((6.6, -5.6))
flat_ring('turkus', TC.x, TC.y, F, 2.45, 2.62, 32)
flat_ring('turkus', TC.x, TC.y, F, 1.7, 1.8, 24)
flat_ring('fiolet', TC.x, TC.y, F, 0.35, 0.45, 10)
for k in range(2):
    pts = [(TC.x + 1.7 * math.cos(a), TC.y + 1.7 * math.sin(a)) for a in
           (k * math.pi / 3 + math.pi / 2 + i * 2 * math.pi / 3 for i in range(3))]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        beam('turkus', (xa, ya, F + 0.03), (xb, yb, F + 0.03), 0.1, 0.06, up=(0, 0, 1))
for k in range(12):
    a = k * math.pi / 6 + 0.13
    box('fiolet' if k % 3 == 0 else 'turkus', (TC.x + 2.1 * math.cos(a), TC.y + 2.1 * math.sin(a), F + 0.03),
        (0.22, 0.12 + 0.12 * (k % 2), 0.06), (0, 0, a))
for k in range(3):
    a = k * 2 * math.pi / 3 + math.pi / 2
    cluster(TC.x + 2.95 * math.cos(a), TC.y + 2.95 * math.sin(a), F, 0.55, ('turkus', 'fiolet'))

section('wnetrze')
# front-left: ingredient store (barrels, crates, sacks), lectern with the Book of Alchemy, drying rack
for (x, y, s) in ((-10.9, -7.9, 1.0), (-9.3, -8.2, 0.85), (-10.8, -6.2, 0.8)):
    lathe('belki', (x, y, F), [(0.7 * s, 0), (0.82 * s, 0.75 * s), (0.7 * s, 1.5 * s)], 8)
    lathe('metal', (x, y, F), [(0.78 * s, 0.25 * s), (0.8 * s, 0.38 * s)], 8, False, False)
    cyl('ziola' if s < 0.9 else 'lawenda', (x, y, F + 1.5 * s + 0.08), 0.6 * s, 0.16, 8)
bx('deski', -7.9, -6.5, -8.9, -7.5, F, F + 1.3)
bx('deski', -7.7, -6.7, -8.8, -7.8, F + 1.3, F + 2.2)
for (x, y) in ((-5.6, -8.5), (-8.0, -6.3)):
    sphere('tkanina_jasna', (x, y, F + 0.45), 0.6, 1, (1, 0.8, 0.75))
LEC = Vector((-4.6, -5.0))
beam('belki_ciemne', (LEC.x, LEC.y, F), (LEC.x, LEC.y, F + 2.6), 0.35)
bx('belki_ciemne', LEC.x - 0.6, LEC.x + 0.6, LEC.y - 0.6, LEC.y + 0.6, F, F + 0.2)
box('belki', (LEC.x, LEC.y, F + 2.75), (1.4, 1.0, 0.12), (0.45, 0, -0.65))
box('ksiega', (LEC.x, LEC.y, F + 2.88), (1.3, 0.9, 0.14), (0.45, 0, -0.65))
box('tkanina_jasna', (LEC.x + 0.02, LEC.y + 0.02, F + 2.97), (1.15, 0.78, 0.04), (0.45, 0, -0.65))
box('zielone', (LEC.x + 0.05, LEC.y + 0.05, F + 3.0), (0.06, 0.6, 0.02), (0.45, 0, -0.65))
# interior wall sconces (Neon) and herb rails along the side walls
SCONCE = [(-IX + 0.35, -6.0, F + 5.8), (IX - 0.35, -5.3, F + 5.8), (-5.0, -IY + 0.35, F + 5.8),
          (5.0, -IY + 0.35, F + 5.8), (-IX + 0.35, 5.6, F + 8.0)]
for (x, y, z) in SCONCE:
    nx_ = -1 if x > IX - 1 else (1 if x < -IX + 1 else 0)
    ny_ = 1 if y < -IY + 1 else 0
    bx('metal', x - 0.2, x + 0.2, y - 0.2, y + 0.2, z - 0.4, z - 0.25)
    sphere('okna', (x + nx_ * 0.1, y + ny_ * 0.1, z), 0.18, 1, (1, 1, 1.6))
    cyl('metal', (x, y, z + 0.4), 0.28, 0.12, 4, 0.08)
for side in (-1, 1):
    xr = side * (IX - 0.5)
    bx('belki', xr - 0.06, xr + 0.06, -7.5, 7.0, F + 8.9, F + 9.05)
    for k in range(9):
        y = -7.0 + k * 1.6 + rng.uniform(-0.2, 0.2)
        if side < 0 and -2.0 < y < 3.0:
            continue
        L = rng.uniform(0.7, 1.2)
        cyl(rng.choice(('ziola', 'ziola', 'lawenda', 'ziola_zywe')), (xr, y, F + 8.9 - L / 2), 0.22, L, 4, 0.05,
            rot=(math.pi, 0, 0))

# ================================================================================================ ROOF (dach_)
section('dach')


def roof_side(sy, x0, x1, nx=6, nv=4):
    """Main roof plane on side sy (-1 front, +1 back): slab with sag, shingle strips, inner board lining."""
    y_e, y_r = sy * (HY + EAVE), 0.0

    def zf(y):
        return WT + (HY - abs(y)) * TANP

    bm = bmesh.new()
    top, bot = {}, {}
    for i in range(nx + 1):
        for j in range(nv + 1):
            u, v = i / nx, j / nv
            x = x0 + (x1 - x0) * u
            y = y_e + (y_r - y_e) * v
            sag = -0.35 * math.sin(math.pi * u) * math.sin(math.pi * v)
            z = zf(y) + sag
            bot[i, j] = bm.verts.new((x, y, z))
            top[i, j] = bm.verts.new((x, y, z + 0.6))
    for i in range(nx):
        for j in range(nv):
            bm.faces.new((top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1]))
            bm.faces.new((bot[i, j + 1], bot[i + 1, j + 1], bot[i + 1, j], bot[i, j]))
    for i in range(nx):
        bm.faces.new((bot[i, 0], bot[i + 1, 0], top[i + 1, 0], top[i, 0]))
    for j in range(nv):
        bm.faces.new((bot[0, j + 1], bot[0, j], top[0, j], top[0, j + 1]))
        bm.faces.new((bot[nx, j], bot[nx, j + 1], top[nx, j + 1], top[nx, j]))
    put_bm('dach', bm)
    # shingle strips (gont lines), broken into uneven pieces
    L = math.hypot(HY + EAVE, (HY + EAVE) * TANP)
    rows = int(L / 1.35)
    for r in range(rows):
        v = (r + 0.4) / rows
        y = y_e + (y_r - y_e) * v
        z = zf(y) + 0.62
        x = x0
        while x < x1 - 0.5:
            Lp = min(x1 - x, rng.uniform(7.0, 14.0))
            sag = -0.35 * math.sin(math.pi * ((x + Lp / 2 - x0) / (x1 - x0))) * math.sin(math.pi * v)
            box('dach_listwy', (x + Lp / 2, y, z + sag + rng.uniform(-0.03, 0.03)), (Lp - 0.1, 0.35, 0.14),
                (sy * PITCH, 0, 0))
            x += Lp
    # board lining inside + rafters
    zi = lambda y: zf(y) - 0.05
    quad('deski', [(-IX, sy * IY, zi(IY)), (IX, sy * IY, zi(IY)), (IX, 0.0, zi(0) - 0.3), (-IX, 0.0, zi(0) - 0.3)]
         if sy < 0 else [(IX, sy * IY, zi(IY)), (-IX, sy * IY, zi(IY)), (-IX, 0.0, zi(0) - 0.3), (IX, 0.0, zi(0) - 0.3)])
    for x in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
        beam('belki', (x, sy * (HY + 0.6), zf(HY + 0.6) - 0.3), (x, 0.0, zf(0) - 0.45), 0.4, 0.5, up=(1, 0, 0))


with group('dach'):
    roof_side(-1, -HX - 1.3, HX + 1.3)
    roof_side(1, -HX - 1.3, HX + 1.3)
    # ridge cap
    box('dach_listwy', (0, 0, WT + HY * TANP + 0.55), (2 * HX + 2.8, 0.8, 0.8), (math.pi / 4, 0, 0))
    # tie beams + king posts (open ceiling)
    for x in (-6.5, 6.5):
        bx('belki_ciemne', x - 0.3, x + 0.3, -IY, IY, WT - 0.5, WT + 0.1)
        bx('belki_ciemne', x - 0.2, x + 0.2, -0.2, 0.2, WT + 0.1, WT + HY * TANP - 0.8)
    # side gables (plaster + beams, a small window each)
    for sx in (-1, 1):
        x = sx * (HX - WTH / 2)
        ztop = WT + HY * TANP
        bm = bmesh.new()
        pts = [(-HY, WT), (HY, WT), (0, ztop - 0.2)]
        a = [bm.verts.new((x - WTH / 2, py, pz)) for py, pz in pts]
        b = [bm.verts.new((x + WTH / 2, py, pz)) for py, pz in pts]
        bm.faces.new(a[::-1])
        bm.faces.new(b)
        for i in range(3):
            j = (i + 1) % 3
            bm.faces.new((a[i], a[j], b[j], b[i]))
        put_bm('tynk', bm)
        for p0, p1 in (((-HY + 0.3, WT), (0, ztop - 0.4)), ((HY - 0.3, WT), (0, ztop - 0.4)),
                       ((0, WT), (0, ztop - 0.5)), ((-4.8, WT), (-1.4, WT + 4.0)), ((4.8, WT), (1.4, WT + 4.0))):
            beam('belki', (x, p0[0], p0[1]), (x, p1[0], p1[1]), 0.4, WTH + 0.25, up=(1, 0, 0))
        wy = 2.0 * sx
        bx('belki_ciemne', x - 0.5, x + 0.5, wy - 0.9, wy + 0.9, WT + 1.5, WT + 3.7)
        bx('okna', x - 0.55, x + 0.55, wy - 0.65, wy + 0.65, WT + 1.75, WT + 3.45)
    # cross gable over the door (front), with a round turquoise window and herbs under its eave
    CG = 4.8
    cg_ridge = WT + CG * math.tan(math.radians(52))
    zt = lambda d: WT + (CG - abs(d)) * math.tan(math.radians(52))
    bm = bmesh.new()
    y0g, y1g = -HY + WTH, -HY
    pts = [(-CG, WT), (CG, WT), (0, cg_ridge)]
    a = [bm.verts.new((px, y1g, pz)) for px, pz in pts]
    b = [bm.verts.new((px, y0g, pz)) for px, pz in pts]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((a[i], a[j], b[j], b[i]))
    put_bm('tynk', bm)
    for p0, p1 in (((-CG + 0.3, WT), (0, cg_ridge - 0.3)), ((CG - 0.3, WT), (0, cg_ridge - 0.3)),
                   ((-CG, WT + 0.25), (CG, WT + 0.25))):
        beam('belki', (p0[0], -HY + WTH / 2, p0[1]), (p1[0], -HY + WTH / 2, p1[1]), 0.42, WTH + 0.3, up=(0, 1, 0))
    rc = (0, -HY - 0.05, WT + 2.4)
    cyl('belki_ciemne', rc, 1.35, WTH + 0.3, 12, rot=(math.pi / 2, 0, 0))
    cyl('szyba_turkus', (0, -HY - 0.12, WT + 2.4), 1.05, WTH + 0.3, 12, rot=(math.pi / 2, 0, 0))
    for k in range(4):
        aa = k * math.pi / 4
        beam('metal', (1.05 * math.cos(aa), -HY - 0.3, WT + 2.4 + 1.05 * math.sin(aa)),
             (-1.05 * math.cos(aa), -HY - 0.3, WT + 2.4 - 1.05 * math.sin(aa)), 0.08, 0.06, up=(0, 1, 0))
    sphere('fiolet', (0, -HY - 0.35, WT + 2.4), 0.3, 1, (1, 0.5, 1))
    ang = math.radians(52)
    for sx in (-1, 1):
        x_e = sx * (CG + 1.2)
        for (yy0, yy1, m, th) in ((-HY - EAVE - 0.4, -2.6, 'dach', 0.55),):
            bm = bmesh.new()
            pa = [(x_e, zt(CG + 1.2)), (0, cg_ridge)]
            vs = []
            for (px, pz) in pa:
                for yy in (yy0, yy1):
                    vs.append(bm.verts.new((px, yy, pz)))
                    vs.append(bm.verts.new((px, yy, pz + th)))
            # vs: [e0b, e0t, e1b, e1t, r0b, r0t, r1b, r1t]
            e0b, e0t, e1b, e1t, r0b, r0t, r1b, r1t = vs
            for f in ((e0t, e1t, r1t, r0t), (e0b, r0b, r1b, e1b), (e0b, e1b, e1t, e0t), (e0b, e0t, r0t, r0b),
                      (e1b, r1b, r1t, e1t), (r0b, r0t, r1t, r1b)):
                bm.faces.new(f)
            put_bm(m, bm)
        Lc = math.hypot(CG + 1.2, cg_ridge - zt(CG + 1.2))
        for r in range(int(Lc / 1.15)):
            t = (r + 0.4) / int(Lc / 1.15)
            px = x_e * (1 - t)
            pz = zt(CG + 1.2) + (cg_ridge - zt(CG + 1.2)) * t + 0.57
            y0s = -HY - EAVE - 0.4
            y1s = -2.6 - 0.0
            box('dach_listwy', (px, (y0s + y1s) / 2 - 0.6 * t, pz), (0.35, (y1s - y0s) - 1.2 * t, 0.14), (0, -sx * ang, 0))
    box('dach_listwy', (0, (-HY - EAVE - 0.4 - 2.6) / 2, cg_ridge + 0.55), (0.8, HY + EAVE - 2.2, 0.8), (0, math.pi / 4, 0))

# dried herbs hanging under the front eaves (stay visible: on the wall plate, not the roof)
section('ziola')
for sx in (-1, 1):
    xs = [sx * (5.8 + 0.85 * k) for k in range(8)]
    bx('belki', min(xs) - 0.3, max(xs) + 0.3, -HY - 1.0, -HY - 0.85, WT - 1.0, WT - 0.85)
    for k in range(3):
        bx('belki', min(xs) + k * (max(xs) - min(xs)) / 2 - 0.1, min(xs) + k * (max(xs) - min(xs)) / 2 + 0.1,
           -HY - 1.0, -HY, WT - 1.1, WT - 0.85)
    for x in xs:
        L = rng.uniform(0.9, 1.6)
        bx('ziola', x - 0.02, x + 0.02, -HY - 0.95, -HY - 0.9, WT - 1.3, WT - 1.0)
        cyl(rng.choice(('ziola', 'ziola', 'lawenda', 'ziola_zywe', 'kwiaty_zl')), (x, -HY - 0.92, WT - 1.3 - L / 2),
            0.3, L, 5, 0.06, rot=(math.pi, 0, rng.uniform(0, 1)))

# ================================================================================================ SIGN (flask)
section('szyld')
SX, SZ = -5.0, F + 9.4
bx('metal', SX - 0.12, SX + 0.12, -HY - 3.0, -HY, SZ - 0.12, SZ + 0.12)
beam('metal', (SX, -HY, SZ - 1.4), (SX, -HY - 2.0, SZ - 0.05), 0.12)
for k in range(3):
    sphere('metal', (SX, -HY - 2.9, SZ - 0.1), 0.15, 0)
board_y = -HY - 1.9
for dy in (-0.75, 0.75):
    bx('metal', SX - 0.03, SX + 0.03, board_y + dy - 0.03, board_y + dy + 0.03, SZ - 0.8, SZ - 0.12)
bx('deski', SX - 0.12, SX + 0.12, board_y - 1.3, board_y + 1.3, SZ - 2.8, SZ - 0.8)
for (y0, y1, z0, z1) in ((-1.4, 1.4, SZ - 0.9, SZ - 0.75), (-1.4, 1.4, SZ - 2.85, SZ - 2.7),
                         (-1.4, -1.25, SZ - 2.85, SZ - 0.75), (1.25, 1.4, SZ - 2.85, SZ - 0.75)):
    bx('mosiadz', SX - 0.16, SX + 0.16, board_y + y0, board_y + y1, z0, z1)
cyl('mosiadz', (SX, board_y, SZ - 2.05), 0.58, 0.36, 12, rot=(0, math.pi / 2, 0))
cyl('zielone', (SX, board_y, SZ - 2.05), 0.46, 0.42, 12, rot=(0, math.pi / 2, 0))
bx('mosiadz', SX - 0.18, SX + 0.18, board_y - 0.16, board_y + 0.16, SZ - 1.6, SZ - 1.05)
bx('wosk', SX - 0.2, SX + 0.2, board_y - 0.2, board_y + 0.2, SZ - 1.1, SZ - 0.95)
for (dy, dz, r) in ((0.15, 0.25, 0.08), (-0.2, 0.55, 0.06), (0.1, 0.75, 0.05)):
    sphere('zielone', (SX, board_y + dy, SZ - 2.05 + dz + 0.6), r, 0)

# ================================================================================================ TOWER (crooked)
section('wieza')


def tower_c(z):
    t = max(0.0, (z - F) / 28.0)
    return Vector((TOWER.x + 1.8 * t * t, TOWER.y - 0.9 * t * t))


def tw_ring(z, r, n=8, twist=True):
    c = tower_c(z)
    a0 = math.pi / 8 + (0.35 * (z - F) / 28.0 if twist else 0)
    return [(c.x + r * math.cos(a0 + 2 * math.pi * i / n), c.y + r * math.sin(a0 + 2 * math.pi * i / n), z) for i in range(n)]


def tw_band(m, z0, z1, r0, r1, cap0=False, cap1=False):
    A, B = tw_ring(z0, r0), tw_ring(z1, r1)
    n = len(A)
    verts = A + B
    faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    if cap0:
        faces.append(list(range(n))[::-1])
    if cap1:
        faces.append(list(range(n, 2 * n)))
    put(m, verts, faces)


TS = [(F - 0.8, 3.2), (F + 3.0, 3.1), (F + 6.0, 3.0), (F + 8.8, 2.95)]
for (z0, r0), (z1, r1) in zip(TS, TS[1:]):
    # v2: each course face a separate stone in one of 3 shades (mossy / dark at the foot), darker mortar ring between
    zm, rm = (z0 + z1) / 2, (r0 + r1) / 2
    for (za, ra, zb, rb) in ((z0, r0, zm, rm), (zm, rm, z1, r1)):
        A, B = tw_ring(za, ra), tw_ring(zb, rb)
        for i in range(8):
            j = (i + 1) % 8
            rr = rng.random()
            m = (('mech' if rr < 0.35 else 'kamien_ciemny') if za < F else
                 ('kamien' if rr < 0.45 else ('kamien_jasny' if rr < 0.75 else 'kamien_ciemny')))
            quad(m, [A[i], A[j], B[j], B[i]])
    tw_band('fuga', z1 - 0.06, z1 + 0.06, r1 + 0.02, r1 + 0.02)
tw_band('kamien_jasny', F + 8.8, F + 9.4, 3.3, 3.3, True, True)
tw_band('tynk_stary', F + 9.4, F + 16.6, 2.85, 2.75)
for i, (p0, p1) in enumerate(zip(tw_ring(F + 9.4, 2.95), tw_ring(F + 16.6, 2.85))):
    beam('belki', p0, p1, 0.35, 0.3)
for z in (F + 12.8,):
    R = tw_ring(z, 2.88)
    for p0, p1 in zip(R, R[1:] + R[:1]):
        beam('belki', p0, p1, 0.3, 0.3)
for i in (1, 4, 6):
    R0, R1 = tw_ring(F + 13.6, 2.82), tw_ring(F + 15.8, 2.78)
    a, b = Vector(R0[i]).lerp(Vector(R0[(i + 1) % 8]), 0.25), Vector(R1[i]).lerp(Vector(R1[(i + 1) % 8]), 0.25)
    c, d = Vector(R0[i]).lerp(Vector(R0[(i + 1) % 8]), 0.75), Vector(R1[i]).lerp(Vector(R1[(i + 1) % 8]), 0.75)
    cen = tower_c(F + 14.7)
    out = ((a + c) / 2 - Vector((cen.x, cen.y, F + 13.6))).normalized() * 0.08
    quad('szyba_zielona' if i == 6 else 'okna', [a + out, c + out, d + out, b + out])
    quad('belki_ciemne', [a + out * 0.5 - (c - a) * 0.15, c + out * 0.5 + (c - a) * 0.15, c + out * 0.5 + (c - a) * 0.15 + Vector((0, 0, -0.25)), a + out * 0.5 - (c - a) * 0.15 + Vector((0, 0, -0.25))])
for i in (2, 6):
    R0, R1 = tw_ring(F + 3.4, 3.12), tw_ring(F + 5.0, 3.08)
    a, b = Vector(R0[i]).lerp(Vector(R0[(i + 1) % 8]), 0.4), Vector(R1[i]).lerp(Vector(R1[(i + 1) % 8]), 0.4)
    c, d = Vector(R0[i]).lerp(Vector(R0[(i + 1) % 8]), 0.6), Vector(R1[i]).lerp(Vector(R1[(i + 1) % 8]), 0.6)
    cen = tower_c(F + 4)
    out = ((a + c) / 2 - Vector((cen.x, cen.y, F + 3.4))).normalized() * 0.05
    quad('szyba_turkus', [a + out, c + out, d + out, b + out])
# gallery floor (overhang), the glass orangery lantern, cornice, bent witch-hat cap, finial
tw_band('deski', F + 16.6, F + 17.2, 3.5, 3.6, True, True)
R = tw_ring(F + 16.7, 3.4)
for p in R:
    beam('belki_ciemne', (p[0], p[1], F + 16.7), (tower_c(F + 14.5).x + (p[0] - tower_c(F + 16.7).x) * 0.75,
                                                    tower_c(F + 14.5).y + (p[1] - tower_c(F + 16.7).y) * 0.75, F + 14.6), 0.25)
# v3: each lantern pane is 4 quarters (split by the mullion and the transom), 3 warm + 1 dimmed colour
GLASS = ('szyba_zielona', 'szyba_turkus', 'szyba_fiolet', 'szyba_zielona', 'szyba_turkus', 'szyba_fiolet', 'szyba_zielona', 'szyba_turkus')
R0, R1 = tw_ring(F + 17.2, 2.9), tw_ring(F + 22.6, 2.75)
_tz = (19.9 - 17.2) / (22.6 - 17.2)
for i in range(8):
    j = (i + 1) % 8
    P = lambda u, v: Vector(R0[i]).lerp(Vector(R0[j]), u).lerp(Vector(R1[i]).lerp(Vector(R1[j]), u), v)
    for k, (u0, u1, v0, v1) in enumerate(((0, .5, 0, _tz), (.5, 1, 0, _tz), (0, .5, _tz, 1), (.5, 1, _tz, 1))):
        quad(GLASS[i] if k == (i * 3 + 1) % 4 else 'okna', [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)])
    beam('metal', R0[i], R1[i], 0.22)
    mid0, mid1 = Vector(R0[i]).lerp(Vector(R0[j]), 0.5), Vector(R1[i]).lerp(Vector(R1[j]), 0.5)
    cen = tower_c(F + 20)
    o = (mid0 - Vector((cen.x, cen.y, mid0.z))).normalized() * 0.06
    beam('metal', mid0 + o, mid1 + o, 0.08)
    for z in (F + 19.9,):
        tm = Vector(tw_ring(z, 2.84)[i]), Vector(tw_ring(z, 2.84)[j])
        beam('metal', tm[0] + o, tm[1] + o, 0.1)
tw_band('mosiadz', F + 22.6, F + 23.2, 3.25, 3.3, True, True)
CAP = []
for k in range(9):
    t = k / 8
    z = F + 23.2 + t * 12.0
    r = 3.9 * (1 - t) ** 1.25 + 0.05
    c = tower_c(z) + Vector((-2.4 * t ** 3, 1.4 * t ** 3))
    CAP.append([(c.x + r * math.cos(math.pi / 8 + 2 * math.pi * i / 8 + 0.4 * t), c.y + r * math.sin(math.pi / 8 + 2 * math.pi * i / 8 + 0.4 * t), z - 0.6 * math.sin(math.pi * t) * 0) for i in range(8)])
CAP[0] = [(p[0], p[1], p[2] - 0.5) for p in CAP[0]]
for k in range(8):
    A, B = CAP[k], CAP[k + 1]
    for i in range(8):
        j = (i + 1) % 8
        quad('dach' if k % 2 == 0 else 'dach_listwy', [A[i], A[j], B[j], B[i]])
put('dach', CAP[0][::-1], [list(range(8))])
tip = Vector(CAP[-1][0]) * 0 + sum((Vector(p) for p in CAP[-1]), Vector()) / 8
sphere('mosiadz', tip + Vector((0, 0, 0.2)), 0.3, 1)
sphere('zielone', tip + Vector((0, 0, 0.75)), 0.4, 1, (1, 1, 1.3))
beam('mosiadz', tip + Vector((0, 0, 1.1)), tip + Vector((0, 0, 2.2)), 0.08)
TOWER_LIGHT = tuple(tower_c(F + 20)) + (F + 20,)

# ================================================================================================ CHIMNEY
section('komin')
cz0 = F
bx('cegla', CHIM.x - 1.3, CHIM.x + 1.3, HY, CHIM.y + 1.1, cz0, WT + 6.0)
# upper stack leans a little (crooked), then the stone cap
bm = bmesh.new()
lean = Vector((0.45, 0.25, 0))
lo, hi = WT + 6.0, CHIM_TOP - 0.6
vs = []
for z, off, s in ((lo, Vector(), 1.15), (hi, lean, 1.0)):
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        vs.append(bm.verts.new((CHIM.x + off.x + dx * s, CHIM.y + off.y + dy * 0.95 * s, z)))
for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
    bm.faces.new([vs[i] for i in f])
put_bm('cegla', bm)
for z in (WT + 2.0, WT + 9.0):
    o = lean * ((z - lo) / (hi - lo)) if z > lo else Vector()
    bx('kamien_ciemny', CHIM.x + o.x - 1.4, CHIM.x + o.x + 1.4, (HY if z < lo else CHIM.y + o.y - 1.25),
       CHIM.y + o.y + 1.25, z, z + 0.35)
bx('sadza', CHIM.x + lean.x - 1.04, CHIM.x + lean.x + 1.04, CHIM.y + lean.y - 0.99, CHIM.y + lean.y + 0.99, hi - 2.2, hi)
bx('kamien_jasny', CHIM.x + lean.x - 1.4, CHIM.x + lean.x + 1.4, CHIM.y + lean.y - 1.3, CHIM.y + lean.y + 1.3, hi, hi + 0.5)
for dx in (-1, 1):
    bx('cegla', CHIM.x + lean.x + dx * 0.9 - 0.25, CHIM.x + lean.x + dx * 0.9 + 0.25, CHIM.y + lean.y - 0.25,
       CHIM.y + lean.y + 0.25, hi + 0.5, hi + 1.0)
CT = Vector((CHIM.x + lean.x, CHIM.y + lean.y, hi + 0.5))
with group('ChimneyTop'):
    lathe('cegla', CT, [(0.62, 0.0), (0.55, 0.7), (0.7, 0.9), (0.7, 1.15), (0.5, 1.15), (0.45, 0.4)], 8,
          cap0=True, cap1=False)
SMOKE_AT = (CT.x, CT.y, CT.z + 1.15)

# ================================================================================================ TERRACE, STAIRS, WALLS
section('taras')


def pave(x0, x1, y0, y1, z, size=2.0, skip=None, mats=('bruk', 'bruk_ciemny')):
    nx = max(1, int(round((x1 - x0) / size)))
    ny = max(1, int(round((y1 - y0) / size)))
    for i in range(nx):
        for j in range(ny):
            a0, a1 = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            b0, b1 = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            if skip and skip((a0 + a1) / 2, (b0 + b1) / 2):
                continue
            m = mats[0] if rng.random() < 0.6 else mats[1]
            zz = z + rng.uniform(-0.04, 0.04)
            quad(m, [(a0 + 0.06, b0 + 0.06, zz), (a1 - 0.06, b0 + 0.06, zz), (a1 - 0.06, b1 - 0.06, zz),
                     (a0 + 0.06, b1 - 0.06, zz)])


in_house = lambda x, y: abs(x) < HX - 0.2 and abs(y) < HY - 0.2
pave(TX0, TX1, TY0, TY1, F, 2.0, lambda x, y: in_house(x, y) or (abs(x) < HX + 0.5 and abs(y) < HY + 0.5 and False))
bx('fuga', TX0, TX1, TY0, TY1, F - 0.5, F - 0.03) if False else None
# terrace fill under the paving (one slab, sides hidden by the retaining walls)
for (x0, x1, y0, y1) in ((TX0, TX1, TY0, -HY), (TX0, TX1, HY, TY1), (TX0, -HX, -HY, HY), (HX, TX1, -HY, HY)):
    bx('fuga', x0, x1, y0, y1, F - 0.6, F - 0.05)
# herb terrace top (soil + grass) and its beds
quad('trawa_ciemna', [(GX0, GY0, GZ), (GX1, GY0, GZ), (GX1, GY1, GZ), (GX0, GY1, GZ)])
bx('fuga', GX0, GX1, GY0, GY1, GZ - 0.6, GZ - 0.02)


def retaining(p0, p1, top, side, cap=True, parapet=0.0, seg=3.4, skip=None):
    """Stone wall along p0->p1 (2D), outer face towards `side` (normal sign). Each segment spans from below the
    lower of (ground, top) to above the higher -> it steps with the terrain."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    n = max(1, int(round(L / seg)))
    t = d.normalized()
    nrm = Vector((t.y, -t.x)) * side
    for i in range(n):
        a, b = p0 + d * (i / n), p0 + d * ((i + 1) / n)
        mid = (a + b) / 2
        if skip and skip(mid):
            continue
        gz = ground_z(*(mid + nrm * 0.8))
        hi_ = max(gz, top) + parapet
        q = 0.75
        hi_ = math.ceil(hi_ / q) * q if gz > top else hi_
        lo_ = min(gz, top) - 1.0
        c = mid
        ang = math.atan2(t.y, t.x)
        m = rng.choice(('kamien', 'kamien', 'kamien_ciemny', 'kamien_jasny'))
        c = c + nrm * rng.uniform(-0.04, 0.04)          # v3: bays only barely proud / sunk (no blocky steps)
        hi_ += rng.uniform(-0.08, 0.1)
        box('zaprawa', (c.x, c.y, (lo_ + hi_) / 2), ((b - a).length + 0.02, 1.2, hi_ - lo_), (0, 0, ang))
        if cap:
            box('kamien_jasny', (c.x + nrm.x * 0.08, c.y + nrm.y * 0.08, hi_ + 0.17),
                ((b - a).length - 0.05, 1.45, 0.34), (0, 0, ang))
        # v2: the seen face gets coursed ashlar in 3 shades over dark mortar (joints read as lines), moss at the
        # foot, darker damp courses low down. Fill walls are seen from outside, cut walls from the terrace side.
        # (nrm points toward the terrace; the outside is -nrm)
        g_out = ground_z(*(mid - nrm * 1.2))
        fill = g_out <= top
        fn = -nrm if fill else nrm
        z_lo = (g_out if fill else top) - 0.3
        ashlar(c, t, fn, (b - a).length, z_lo, hi_, ground=(g_out if fill else top))


def ashlar(c, t, fn, L, z0, z1, ground, off=0.6, pal=None):
    """Proud stone quads on a wall face: centre c (2D), along t, facing fn; v3: smaller stones, courses ~0.5-0.8
    high and 0.8-1.7 long, staggered, thinner joints."""
    if z1 - z0 < 0.3:
        return
    t3, n3 = Vector((t.x, t.y, 0)), Vector((fn.x, fn.y, 0))
    base = Vector((c.x, c.y, 0)) + n3 * off
    j = 0.045                                     # half joint
    flip = t3.cross(Vector((0, 0, 1))).dot(n3) > 0   # one-sided quads must face fn
    z = z0
    row = 0
    while z < z1 - 0.15:
        h = rng.uniform(0.5, 0.8)
        if z1 - (z + h) < 0.35:
            h = z1 - z
        a = -L / 2
        first = True
        while a < L / 2 - 0.05:
            w = rng.uniform(0.8, 1.7) * (0.55 if first and row % 2 else 1.0)
            first = False
            if L / 2 - (a + w) < 0.5:
                w = L / 2 - a
            low = z - ground < 1.2
            r = rng.random()
            if pal:
                m = pal[int(r * len(pal))]
            elif low:
                m = 'kamien_ciemny' if r < 0.55 else ('mech' if r < 0.8 else 'kamien')
            else:   # v3: fewer dark stones high up, so the courses read as one wall, not a checker of blocks
                m = 'kamien' if r < 0.55 else ('kamien_jasny' if r < 0.87 else 'kamien_ciemny')
            d = rng.uniform(0.03, 0.09)
            p0 = base + t3 * (a + j) + n3 * d
            p1 = base + t3 * (a + w - j) + n3 * d
            za, zb = z + j, z + h - j
            # slightly uneven tops: old masonry is never ruled straight
            qq = [Vector((p0.x, p0.y, za)), Vector((p1.x, p1.y, za)),
                  Vector((p1.x, p1.y, zb + rng.uniform(-0.05, 0.03))), Vector((p0.x, p0.y, zb + rng.uniform(-0.05, 0.03)))]
            quad(m, qq if flip else qq[::-1])
            a += w
        z += h
        row += 1
    # moss creeping up from the ground in a few lumps
    for k in range(int(L / 2.2)):
        if rng.random() < 0.55:
            u = rng.uniform(-L / 2 + 0.4, L / 2 - 0.6)
            wd = rng.uniform(0.6, 1.4)
            hh = rng.uniform(0.4, 1.0)
            q0 = base + t3 * u + n3 * 0.12
            q1 = base + t3 * (u + wd) + n3 * 0.12
            qq = [Vector((q0.x, q0.y, ground - 0.2)), Vector((q1.x, q1.y, ground - 0.2)),
                  Vector((q1.x - t3.x * wd * 0.3, q1.y - t3.y * wd * 0.3, ground + hh)),
                  Vector((q0.x + t3.x * wd * 0.2, q0.y + t3.y * wd * 0.2, ground + hh * 0.7))]
            quad('mech', qq if flip else qq[::-1])


stair_gap = lambda mid: abs(mid.x) < STW + 0.6
# front of the main terrace (fill wall + low parapet), stair gap in the middle
retaining((TX0, TY0), (TX1, TY0), F, -1, parapet=0.9, skip=stair_gap)
retaining((GX0, GY0), (GX1, GY0), GZ, -1, parapet=0.9)
retaining((GX0, GY0), (GX0, GY1), GZ, 1)                 # left side of the herb terrace (x = -28)
retaining((GX0, GY1), (GX1, GY1), GZ, 1, parapet=0.0)    # back of the herb terrace (cut)
retaining((TX0, GY1), (TX0, TY1), F, 1)                  # small piece behind
retaining((TX0, TY1), (TX1, TY1), F, 1)                  # back of the main terrace (cut into the hill)
retaining((TX1, TY1), (TX1, TY0), F, 1, parapet=0.9)     # right side
# step wall between the main and the herb terrace (x = -16) with a short stair at y -4
retaining((TX0, GY0), (TX0, GY1), GZ, 1, parapet=0.0, skip=lambda m: -6.0 < m.y < -1.5)
for k in range(2):
    bx('kamien_jasny', TX0 - 0.6 - k * 0.8 - 0.8, TX0 + 0.6 - k * 0.8, -5.5, -2.0, F - 0.3, F + 0.75 * (k + 1))
# stairs: flight 1 terrace -> landing, flight 2 landing -> street
section('schody')
def flight(y_top, z_top, n):
    for k in range(n):
        y0 = y_top - k * 1.0
        z = z_top - k * ST_RISE
        bx('kamien_jasny' if k % 2 else 'kamien', -STW, STW, y0 - 1.0, y0, -0.6, z)
        bx('kamien_ciemny', -STW, STW, y0 - 1.02, y0 - 0.92, z - 0.25, z + 0.02)


flight(TY0, F - ST_RISE * 0, 0)
for k in range(ST_STEPS):
    y1 = TY0 - k * 1.0
    z = F - (k + 1) * ST_RISE
    bx('kamien_jasny' if k % 2 else 'kamien', -STW, STW, y1 - 1.0, y1, -0.6, z)
    bx('kamien_ciemny', -STW, STW, y1 - 1.0, y1 - 0.9, z - 0.2, z + 0.02)
LZ = F - ST_STEPS * ST_RISE
bx('kamien', -STW - 0.8, STW + 0.8, LAND[1], LAND[0], -0.6, LZ)
pave(-STW - 0.8, STW + 0.8, LAND[1], LAND[0], LZ + 0.02, 1.6)
for k in range(ST_STEPS):
    y1 = LAND[1] - k * 1.0
    z = LZ - (k + 1) * ST_RISE
    bx('kamien_jasny' if k % 2 else 'kamien', -STW, STW, y1 - 1.0, y1, -0.6, z)
    bx('kamien_ciemny', -STW, STW, y1 - 1.0, y1 - 0.9, z - 0.2, z + 0.02)
# cheek walls (stepped), lantern posts on the landing
for s in (-1, 1):
    x = s * (STW + 0.55)
    for k in range(ST_STEPS + 1):
        y1 = TY0 - k * 1.0 + 0.5 if k else TY0
        z = F - k * ST_RISE + 0.9
        bx('kamien_ciemny' if k % 2 else 'kamien', x - 0.55, x + 0.55, y1 - 1.0, y1, -0.6, z)
    bx('kamien', x - 0.95, x + 0.95, LAND[1], LAND[0], -0.6, LZ + 0.9) if False else None
    for k in range(ST_STEPS + 1):
        y1 = LAND[1] - k * 1.0
        z = LZ - k * ST_RISE + 0.9
        bx('kamien' if k % 2 else 'kamien_ciemny', x - 0.55, x + 0.55, y1 - 1.0, y1, -0.6, max(0.9, z))
    lx = s * (STW + 1.3)
    bx('kamien_jasny', lx - 0.5, lx + 0.5, (LAND[0] + LAND[1]) / 2 - 0.5, (LAND[0] + LAND[1]) / 2 + 0.5, -0.6, LZ + 1.2)
    bx('metal', lx - 0.12, lx + 0.12, (LAND[0] + LAND[1]) / 2 - 0.12, (LAND[0] + LAND[1]) / 2 + 0.12, LZ + 1.2, LZ + 5.2)
    ly = (LAND[0] + LAND[1]) / 2
    bx('metal', lx - 0.35, lx + 0.35, ly - 0.35, ly + 0.35, LZ + 5.2, LZ + 5.3)
    bx('okna', lx - 0.25, lx + 0.25, ly - 0.25, ly + 0.25, LZ + 5.3, LZ + 6.0)
    cyl('metal', (lx, ly, LZ + 6.2), 0.45, 0.4, 4, 0.05, rot=(0, 0, math.pi / 4))
    LAMP_AT.append((lx, ly, LZ + 5.65))
# landing sides (low walls joining the cheek walls to the front terrace wall line)
for s in (-1, 1):
    retaining((s * (STW + 1.1), LAND[0]), (s * (STW + 1.1), LAND[1]), LZ, s, parapet=0.9, seg=2.5)

# ================================================================================================ GROUND (exported base)
section('teren')
GS = 2.5
EX0, EX1, EY0, EY1 = -35.0, 35.0, -30.0, 30.0


def covered(x, y):
    if TX0 - 0.6 < x < TX1 + 0.6 and TY0 - 0.6 < y < TY1 + 0.6:
        return True
    if GX0 - 0.6 < x < GX1 and GY0 - 0.6 < y < GY1 + 0.6:
        return True
    if abs(x) < STW + 1.7 and LAND[1] - ST_STEPS - 0.2 < y < TY0:
        return True
    return False


nxg, nyg = int((EX1 - EX0) / GS), int((EY1 - EY0) / GS)
for i in range(nxg):
    for j in range(nyg):
        x0, y0 = EX0 + i * GS, EY0 + j * GS
        cxm, cym = x0 + GS / 2, y0 + GS / 2
        if covered(cxm, cym):
            continue
        ps = [(x0, y0), (x0 + GS, y0), (x0 + GS, y0 + GS), (x0, y0 + GS)]
        if cym < STREET_Y:
            m = 'bruk' if rng.random() < 0.6 else 'bruk_ciemny'
        else:
            nz = noise.noise(Vector((cxm * 0.09, cym * 0.09, 4.0)))
            m = 'trawa' if nz > -0.1 else 'trawa_ciemna'
            if abs(cxm) < 6 and cym < LAND[1] - ST_STEPS + 1.5:
                m = 'ziemia'
        quad(m, [(x, y, ground_z(x, y)) for x, y in ps])
# rocks breaking through the slope behind and beside the terraces
for (x, y, s) in ((-31.0, 4.0, 2.2), (-33.0, -6.0, 1.6), (26.0, 10.0, 2.4), (25.5, -6.0, 1.7), (-20.0, 16.0, 2.0),
                  (6.0, 18.0, 2.6), (-6.0, 21.0, 1.8), (28.0, 18.0, 2.0)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    sd = rng.random() * 50
    for v in bm.verts:
        v.co *= 1 + 0.3 * noise.noise(v.co * 1.4 + Vector((sd, 0, 0)))
    bmesh.ops.transform(bm, matrix=xform((x, y, ground_z(x, y) + 0.2 * s), (0, 0, rng.uniform(0, 6)), (s * 1.3, s, s * 0.7)),
                        verts=bm.verts)
    put_bm('skala', bm)

# ================================================================================================ EXTERIOR PROPS
section('zewnatrz')
# copper tanks with iron bands and brass gauges on the right terrace, pipes into the house and up the tower
TK = [(Vector((18.6, -4.5)), 1.45, 6.2), (Vector((19.4, 1.8)), 1.15, 4.6)]
for c, r, h in TK:
    bx('kamien', c.x - r - 0.3, c.x + r + 0.3, c.y - r - 0.3, c.y + r + 0.3, F, F + 0.7)
    lathe('miedz', (c.x, c.y, F + 0.7), [(r, 0), (r, h), (r * 0.7, h + 0.7), (0.25, h + 1.0)], 12, True, True)
    for z in (0.6, h * 0.5, h - 0.4):
        lathe('metal', (c.x, c.y, F + 0.7), [(r + 0.05, z), (r + 0.05, z + 0.22)], 12, False, False)
    cyl('mosiadz', (c.x - r - 0.05, c.y, F + 0.7 + h * 0.65), 0.35, 0.12, 10, rot=(0, math.pi / 2, 0))
    cyl('okna', (c.x - r - 0.1, c.y, F + 0.7 + h * 0.65), 0.22, 0.06, 8, rot=(0, math.pi / 2, 0))
    for k in range(3):
        a = k * 2 * math.pi / 3
        bx('metal', c.x + (r - 0.2) * math.cos(a) - 0.15, c.x + (r - 0.2) * math.cos(a) + 0.15,
           c.y + (r - 0.2) * math.sin(a) - 0.15, c.y + (r - 0.2) * math.sin(a) + 0.15, F + 0.7, F + 0.9)
PIPES = [
    [(18.6, -4.5, F + 7.9), (18.6, -4.5, F + 8.6), (15.0, 1.5, F + 8.6), (HX + 0.2, 1.5, F + 7.2)],
    [(19.4, 1.8, F + 6.3), (19.4, 1.8, F + 9.6), (19.4, -6.0, F + 9.6), (17.6, -8.8, F + 11.6)],
    [(17.1, -4.5, F + 2.0), (HX + 0.2, -2.0, F + 2.0)],
]
for path in PIPES:
    for p0, p1 in zip(path, path[1:]):
        tube('miedz', p0, p1, 0.2, 6)
    for p in path[1:-1]:
        sphere('miedz', p, 0.3, 1)
    for p0, p1 in zip(path, path[1:]):
        mid = Vector(p0).lerp(Vector(p1), 0.5)
        d = (Vector(p1) - Vector(p0)).normalized()
        tube('mosiadz', mid - d * 0.1, mid + d * 0.1, 0.3, 6)
for y in (-1.2,):
    bx('metal', 19.2, 19.6, y - 0.1, y + 0.1, F + 9.3, F + 9.4)
    bx('metal', 19.3, 19.5, y - 0.1, y + 0.1, F, F + 9.3)
# valve wheel on the lower pipe
ring('mosiadz', (16.2, -3.6, F + 2.0), 0.38, 0.5, 0.08, 8)
# barrels, crates by the tanks
for (x, y) in ((20.6, 6.0), (19.4, 7.4), (20.6, 10.6)):
    lathe('belki', (x, y, F), [(0.6, 0), (0.7, 0.7), (0.6, 1.4)], 8)
    lathe('metal', (x, y, F), [(0.66, 0.3), (0.68, 0.42)], 8, False, False)
bx('deski', 15.2, 16.6, 7.8, 9.2, F, F + 1.2)
bx('deski', 15.4, 16.4, 8.0, 9.0, F + 1.2, F + 2.0)
# herb garden on the raised terrace: plank beds full of herbs, a cold frame, a drying rack
HERB_M = ('ziola_zywe', 'trawa', 'lawenda', 'ziola_zywe', 'kwiaty_zl', 'trawa_ciemna', 'kwiaty_cz', 'lawenda')
for (x0, y0) in ((-26.6, -12.4), (-26.6, -7.0), (-26.6, -1.6)):
    bx('deski', x0, x0 + 4.6, y0, y0 + 0.25, GZ, GZ + 0.7)
    bx('deski', x0, x0 + 4.6, y0 + 3.45, y0 + 3.7, GZ, GZ + 0.7)
    bx('deski', x0, x0 + 0.25, y0, y0 + 3.7, GZ, GZ + 0.7)
    bx('deski', x0 + 4.35, x0 + 4.6, y0, y0 + 3.7, GZ, GZ + 0.7)
    quad('ziemia', [(x0 + 0.25, y0 + 0.25, GZ + 0.55), (x0 + 4.35, y0 + 0.25, GZ + 0.55), (x0 + 4.35, y0 + 3.45, GZ + 0.55),
                    (x0 + 0.25, y0 + 3.45, GZ + 0.55)])
    for i in range(3):
        for j in range(2):
            mm = HERB_M[rng.randrange(len(HERB_M))]
            px, py = x0 + 0.85 + i * 1.45 + rng.uniform(-0.2, 0.2), y0 + 1.0 + j * 1.6 + rng.uniform(-0.15, 0.15)
            h = rng.uniform(0.6, 1.3)
            if mm in ('lawenda', 'kwiaty_zl', 'kwiaty_cz'):
                cyl('ziola_zywe', (px, py, GZ + 0.55 + h * 0.25), 0.35, h * 0.5, 5, 0.25)
                sphere(mm, (px, py, GZ + 0.55 + h * 0.6), 0.3, 0, (1, 1, 1.2))
            else:
                sphere(mm, (px, py, GZ + 0.55 + h * 0.35), 0.5, 1, (1, 1, h))
# cold frame (glass box on planks) and drying rack
bx('deski', -21.0, -17.4, 3.0, 5.4, GZ, GZ + 0.6)
box('szklo_ciemne', (-19.2, 4.2, GZ + 0.95), (3.4, 2.2, 0.08), (0.35, 0, 0))
for (x0, y0) in ((-26.4, 4.0), (-26.4, 8.2)):
    beam('belki', (x0, y0, GZ), (x0 + 1.0, y0, GZ + 3.6), 0.2)
    beam('belki', (x0 + 2.0, y0, GZ), (x0 + 1.0, y0, GZ + 3.6), 0.2)
bx('belki', -25.45, -25.35, 4.0, 8.2, GZ + 3.4, GZ + 3.55)
for k in range(6):
    y = 4.4 + k * 0.7
    cyl(rng.choice(('ziola', 'lawenda', 'ziola')), (-25.4, y, GZ + 2.9), 0.22, 0.9, 4, 0.05, rot=(math.pi, 0, 0))
# potted herbs along the main terrace parapet and by the door
for (x, y) in ((-6.0, -14.1), (-10.5, -14.1), (7.0, -14.1), (11.5, -14.1), (-4.2, -11.4), (4.2, -11.4)):
    lathe('cegla', (x, y, F), [(0.4, 0), (0.55, 0.7), (0.6, 0.8)], 8)
    sphere(rng.choice(('ziola_zywe', 'lawenda', 'kwiaty_zl')), (x, y, F + 1.1), 0.55, 1, (1, 1, 0.8))
# bench by the door
bx('belki', -11.5, -7.5, -11.6, -10.9, F + 1.2, F + 1.4)
for x in (-11.2, -7.8):
    bx('belki_ciemne', x - 0.15, x + 0.15, -11.5, -11.0, F, F + 1.2)

# ================================================================================================ EXPORT
def make_obj(name, m, vf, col):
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
    col.objects.link(ob)
    return ob


caul_root = bpy.data.objects.new('AlchemyCauldron', None)
caul_root.location = (CAUL.x, CAUL.y, F)
col_exp.objects.link(caul_root)
tris, total = {}, 0
DACH = []
for (gname, m), vf in GEO.items():
    if gname == 'ChimneyTop':
        name = 'ChimneyTop__%s' % RBX[m]
    else:
        name = '%s_%s__%s' % (gname, m, RBX[m])
    ob = make_obj(name, m, vf, col_exp)
    if gname == 'AlchemyCauldron':
        ob.parent = caul_root
        ob.matrix_parent_inverse = Matrix.Translation(-caul_root.location)
    if gname == 'dach':
        DACH.append(ob)
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris[ob.name] = n
    total += n
ALL = list(col_exp.objects)
print('TRIS total', total)
print('SECTIONS', {k: v for k, v in sorted(SEC_TRIS.items(), key=lambda kv: -kv[1])})
for k, v in sorted(tris.items(), key=lambda kv: -kv[1]):
    print('  %-40s %6d' % (k, v))
print('NPC', NPC)
print('SMOKE', SMOKE_AT, 'TOWER_LIGHT', TOWER_LIGHT)
mins = Vector((1e9, 1e9, 1e9))
maxs = -mins
for ob in ALL:
    if ob.type != 'MESH':
        continue
    for v in ob.data.vertices:
        w = ob.matrix_world @ v.co
        mins = Vector(map(min, mins, w))
        maxs = Vector(map(max, maxs, w))
print('BBOX', tuple(round(c, 2) for c in mins), tuple(round(c, 2) for c in maxs))
print('OBJECTS', len(ALL))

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
    sc.cycles.transparent_max_bounces = 4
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

    # ---- outer terrain (continues the exported slope into hills), sits under the exported base
    def terrain_h(x, y):
        h = ground_z(x, y)
        far = smooth(30.0, 90.0, math.hypot(x, max(0.0, y + 10)))
        return h + far * (8.0 + 10.0 * fbm(Vector((x * 0.015, y * 0.015, 2.0)), 3)) * smooth(-40, 0, y)

    N, S = 80, 5.0
    bm = bmesh.new()
    grid = {}
    for i in range(N + 1):
        for j in range(N + 1):
            x, y = (i - N / 2) * S, (j - N / 2) * S + 40
            inside = EX0 - 1 < x < EX1 + 1 and EY0 - 1 < y < EY1 + 1
            grid[i, j] = bm.verts.new((x, y, (min(terrain_h(x, y), F) - 3.0) if inside else terrain_h(x, y) - 0.25))
    for i in range(N):
        for j in range(N):
            bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    me = bpy.data.meshes.new('terrain')
    bm.to_mesh(me)
    bm.free()
    tm = bpy.data.materials.new('terrain')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.97
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.04
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (*srgb('#3F6136'), 1)
    ramp.color_ramp.elements[1].position = 0.6
    ramp.color_ramp.elements[1].color = (*srgb('#557A45'), 1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    street = nt.nodes.new('ShaderNodeMath')
    street.operation = 'LESS_THAN'
    street.inputs[1].default_value = STREET_Y
    nt.links.new(sep.outputs['Y'], street.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(street.outputs[0], mix.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], mix.inputs[6])
    mix.inputs[7].default_value = (*srgb('#7E7B76'), 1)
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    me.materials.append(tm)
    link_ren(bpy.data.objects.new('terrain', me))

    # ---- neighbouring house blocks along the street (simple, dark, a few warm windows) for context
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#4B3A35')
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 4.0)
    # v3: neighbours get the same half-timber language as the front: dark beams, shutters, stone plinth
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_shut = flat_mat('nb_shut', '#2F4652', 0.85)
    nb_stone = flat_mat('nb_stone', '#7A7874', 0.9)

    def nb_boxes(boxes, mm, x, y, z, rot):
        bm = bmesh.new()
        for (c, sz, rz) in boxes:
            r = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=Vector(sz), verts=r['verts'])
            bmesh.ops.rotate(bm, cent=Vector((0, 0, 0)), matrix=Matrix.Rotation(rz, 3, 'Y'), verts=r['verts'])
            bmesh.ops.translate(bm, vec=Vector(c), verts=r['verts'])
        me = bpy.data.meshes.new('nbx')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mm)
        ob = link_ren(bpy.data.objects.new('nbx', me))
        ob.location = (x, y, z)
        ob.rotation_euler = (0, 0, rot)

    def neighbour(x, y, w, d, h, rot=0.0):
        z = terrain_h(x, y)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((w, d, h + 3)), verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector((0, 0, (h + 3) / 2 - 3)), verts=bm.verts)
        me = bpy.data.meshes.new('nb')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(nb_wall)
        ob = link_ren(bpy.data.objects.new('nb', me))
        ob.location = (x, y, z)
        ob.rotation_euler = (0, 0, rot)
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1, h), (w / 2 + 1, -d / 2 - 1, h), (w / 2 + 1, d / 2 + 1, h),
                                       (-w / 2 - 1, d / 2 + 1, h), (-w / 2 - 1, 0, h + d * 0.6), (w / 2 + 1, 0, h + d * 0.6))]
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)):
            bm.faces.new([v[i] for i in f])
        me = bpy.data.meshes.new('nbr')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(nb_roof)
        ob2 = link_ren(bpy.data.objects.new('nbr', me))
        ob2.location = (x, y, z)
        ob2.rotation_euler = (0, 0, rot)
        # half-timber frame on all four faces (local coords), plinth band, shutters by the windows
        beams, stones, shut = [], [], []
        PL = 1.6
        for (L, n_, ax) in ((w, d / 2, 'x'), (w, -d / 2, 'x'), (d, w / 2, 'y'), (d, -w / 2, 'y')):
            sgn = 1 if n_ > 0 else -1
            def P(a, zz, off=0.12):
                return (a, n_ + sgn * off, zz) if ax == 'x' else (n_ + sgn * off, a, zz)
            def S(la, lz, dep=0.24):
                return (la, dep, lz) if ax == 'x' else (dep, la, lz)
            stones.append((P(0, PL / 2 - 0.8, 0.2), S(L + 0.5, PL + 1.6, 0.4), 0.0))
            for zz in (PL + 0.15, h * 0.5, h - 0.2):
                beams.append((P(0, zz), S(L + 0.1, 0.4), 0.0))
            front = ax == 'x' and n_ < 0
            if front:
                posts = [-L / 2 + 0.2, L / 2 - 0.2]
                for k in range(int(w / 4)):
                    posts += [-w / 2 + 2 + k * 4 - 0.95, -w / 2 + 2 + k * 4 + 0.95]
                posts = sorted(posts)
            else:
                npost = max(2, int(L / 3.0))
                posts = [-L / 2 + 0.2 + (L - 0.4) * i / npost for i in range(npost + 1)]
            for i, a in enumerate(posts):
                beams.append((P(a, (PL + h) / 2), S(0.42, h - PL), 0.0))
                # braces in the lower storey panels (alternating), front and back faces only
                if ax == 'x' and i < len(posts) - 1 and i % 2 == (0 if not front else 1):
                    a2 = posts[i + 1]
                    if a2 - a < 1.0:
                        continue
                    ang = math.atan2(h * 0.5 - PL - 0.3, a2 - a)
                    seg = math.hypot(a2 - a, h * 0.5 - PL - 0.3)
                    beams.append((P((a + a2) / 2, (PL + h * 0.5) / 2), (seg, 0.22, 0.32), -ang))
        nb_boxes(beams, nb_beam, x, y, z, rot)
        nb_boxes(stones, nb_stone, x, y, z, rot)
        for k in range(int(w / 4)):
            wx = -w / 2 + 2 + k * 4
            for sx in (-1, 1):
                shut.append(((wx + sx * 1.15, -d / 2 - 0.3, h * 0.55 + 0.6), (0.8, 0.1, 2.1), 0.0))
            if rng.random() < 0.6:
                bm = bmesh.new()
                bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.scale(bm, vec=Vector((1.4, 0.2, 2.0)), verts=bm.verts)
                bmesh.ops.translate(bm, vec=Vector((wx, -d / 2 - 0.05, h * 0.55 + 0.6)), verts=bm.verts)
                me = bpy.data.meshes.new('nbw')
                bm.to_mesh(me)
                bm.free()
                me.materials.append(nb_win)
                ob3 = link_ren(bpy.data.objects.new('nbw', me))
                ob3.location = (x, y, z)
                ob3.rotation_euler = (0, 0, rot)
        nb_boxes(shut, nb_shut, x, y, z, rot)

    neighbour(-48, -4, 16, 14, 14)
    neighbour(44, 2, 16, 14, 13)
    neighbour(-30, -48, 18, 12, 12, math.pi)
    neighbour(6, -50, 22, 12, 13, math.pi)
    neighbour(40, -46, 16, 12, 12, math.pi)
    neighbour(-20, 44, 18, 12, 15)
    neighbour(22, 46, 16, 12, 14)

    # ---- pines and tall grass on the slopes
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]

    def pine(x, y, z, h):
        bm = bmesh.new()
        for k in range(3):
            r = h * (0.32 - k * 0.07)
            cz = z + h * (0.25 + k * 0.22)
            ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=r, radius2=0.05, depth=h * 0.4)
            bmesh.ops.translate(bm, vec=Vector((x, y, cz)), verts=ret['verts'])
        me = bpy.data.meshes.new('pine')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(rng.choice(pine_m))
        link_ren(bpy.data.objects.new('pine', me))

    for _ in range(60):
        x, y = rng.uniform(-130, 130), rng.uniform(14, 160)
        if abs(x) < 40 and y < 32:
            continue
        pine(x, y, terrain_h(x, y) - 0.5, rng.uniform(10, 17))
    for (x, y) in ((-34, 14), (-38, 22), (30, 22), (34, 14), (-12, 30), (14, 32)):
        pine(x, y, terrain_h(x, y) - 0.3, rng.uniform(10, 14))
    grass_ms = [flat_mat('grass%d' % i, c, 0.9) for i, c in enumerate(('#557A45', '#6A8F52', '#3F6136'))]
    gbm = [bmesh.new() for _ in grass_ms]
    placed = 0
    while placed < 1100:
        x, y = rng.uniform(-50, 50), rng.uniform(-24, 34)
        if covered(x, y) or (TX0 - 1.5 < x < TX1 + 1.5 and TY0 - 1.5 < y < TY1 + 1.5):
            continue
        if GX0 - 1.5 < x < GX1 and GY0 - 1.5 < y < GY1 + 1.5:
            continue
        if abs(x) < 6 and y < -20:
            continue
        if noise.noise(Vector((x * 0.08, y * 0.08, 5.0))) < -0.3:
            continue
        placed += 1
        z = terrain_h(x, y) - 0.2 if abs(x) > 36 or y > 30 else ground_z(x, y) - 0.1
        b = gbm[rng.randrange(3)]
        hgt = rng.uniform(1.0, 2.2)
        for k in range(5):
            a = rng.uniform(0, 6.28)
            ox, oy = rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35)
            ln = rng.uniform(0.2, 0.6)
            v0 = b.verts.new((x + ox - 0.12 * math.cos(a), y + oy - 0.12 * math.sin(a), z))
            v1 = b.verts.new((x + ox + 0.12 * math.cos(a), y + oy + 0.12 * math.sin(a), z))
            v2 = b.verts.new((x + ox + ln * math.sin(a), y + oy - ln * math.cos(a), z + hgt * rng.uniform(0.7, 1.1)))
            b.faces.new((v0, v1, v2))
    for b, gm in zip(gbm, grass_ms):
        me = bpy.data.meshes.new('grass')
        b.to_mesh(me)
        b.free()
        me.materials.append(gm)
        link_ren(bpy.data.objects.new('grass', me))

    # ---- distant snowy peaks
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(9):
        a = math.radians(-70 + k * 22 + rng.uniform(-6, 6))
        d = rng.uniform(380, 520)
        x, y = d * math.sin(a), d * math.cos(a)
        h = rng.uniform(230, 380)
        for (m, r0, dz, cap) in ((peak_m, h * 0.85, h / 2 - 30, False), (snow_m, h * 0.85 * 0.3 + 1, h - 30 - h * 0.15 + 0.5, True)):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=h if not cap else h * 0.3)
            bmesh.ops.translate(bm, vec=Vector((x, y, dz)), verts=bm.verts)
            me = bpy.data.meshes.new('peak')
            bm.to_mesh(me)
            bm.free()
            me.materials.append(m)
            link_ren(bpy.data.objects.new('peak', me))

    # v2: no smoke / steam in the model or the renders: the game emits particles from ChimneyTop and the brew

    # ---- lights (render): dusk sun + sky fill, then the 8 game lights (WPISY.md) and small render-only helpers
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

    light('SUN', (0, 0, 60), 1.5, (1.0, 0.667, 0.47), rot=(math.radians(78), 0, math.radians(-55)))
    light('SUN', (0, 0, 60), 0.8, (0.55, 0.62, 0.85), rot=(math.radians(35), 0, math.radians(150)))
    WARM = (1.0, 0.70, 0.36)
    GREEN = (0.35, 1.0, 0.55)
    VIO = (0.62, 0.45, 1.0)
    TURQ = (0.3, 0.95, 0.9)
    ORANGE = (1.0, 0.5, 0.2)
    # v2: exactly the 8 game PointLights (WPISY.md); door lanterns, flask sign, stair lanterns, sconces: Neon only
    light('POINT', (CAUL.x, CAUL.y, F + 5.0), 700, GREEN, 1.0)              # 1 cauldron brew
    light('POINT', (YS.x + 1.2, YS.y, F + 4.0), 420, WARM, 0.6)             # 2 Ysolde candles
    light('POINT', (FB.x, by0 + 0.2, F + 5.0), 420, WARM, 0.8)              # 3 Fabian bench / shelves
    light('POINT', (AT.x + 0.5, AT.y - 2.2, F + 1.8), 300, ORANGE, 0.6)     # 4 athanor + still fire
    light('POINT', (OR.x - 2.6, OR.y, F + 4.2), 420, VIO, 0.8)              # 5 Orvel crystals
    light('POINT', (CAUL.x, CAUL.y, F + 1.2), 260, ORANGE, 0.6)             # 6 cauldron hearth embers
    light('POINT', (TOWER_LIGHT[0], TOWER_LIGHT[1], TOWER_LIGHT[2]), 800, WARM, 1.0)   # 7 orangery lantern (v3: warm)
    light('POINT', (TC.x, TC.y, F + 1.5), 120, TURQ, 0.8)                   # 8 transmutation circle

    # ---- world: dusk gradient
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
        cam_d.type = 'PERSP'
        cam_d.lens = lens
        cam_d.clip_start = 0.1
        cam_d.clip_end = 2000

    SHOTS = {
        '1': dict(loc=(-9.0, -37.0, 5.6), target=(2.0, -4.0, 15.0), lens=18),            # street, eye height
        '2': dict(loc=(46.0, -64.0, 56.0), target=(0.0, 2.0, 15.0), lens=30),            # game camera ~35 deg
        '3': dict(loc=(5.0, -8.0, F + 5.4), target=(-4.5, 2.5, F + 2.6), lens=14),        # interior from the door
        '4': dict(loc=(-4.0, -13.0, F + 26.0), target=(0.0, 1.5, F + 1.0), lens=18, hide_roof=True),  # cutaway
        '9': dict(loc=(0.0, 0.0, 80.0), target=(0.0, 0.01, 0.0), lens=24, hide_roof=True),
    }
    for s in RENDERS:
        sh = SHOTS[s]
        for ob in DACH:
            ob.hide_render = bool(sh.get('hide_roof'))
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
