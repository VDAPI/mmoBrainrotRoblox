"""Dom patrycjusza + dom narozny (miasto.dom-patrycjusza): two city houses as one set, two versions.

city_patrician_01 (16 x 20 studs, 3 storeys): rich town house by the Market and the upper town.
city_corner_01    (14 x 14 studs, 2 storeys + attic): corner house with a corner turret and a corner entrance.

v1 "Kupiecka kamienica": light stone ground floor with a round-arched portal (voussoirs, big keystone), dark half
   timber on jettied plaster floors, tall slate gable roof, a balcony with a wrought railing carrying the merchant's
   shield (golden key on blue-grey), tall chimneys, lanterns at the door. Corner house: chamfered stone corner with the
   door under a corbelled round oriel turret (conical slate roof), timbered upper floor, side gable to the side street.
v2 "Ceglany gotyk": brick Hanseatic town house with a stepped front gable and pinnacles, white plastered pointed blind
   niches, pointed windows, a stone pointed portal with the ship shield above it, a corbelled polygonal corner oriel.
   Corner house: brick with a full-height round corner tower (door at its foot, red tiled cone), stepped side gable,
   red tile roof (ordinary house).
v3 = v1 fixed after the critic: no cross mullions (mullion or 2 x 3 grid), front gable king post cut at the collar
   beam (two raking struts to the oculus), roof/balcony/steps kept inside the slot, grime bands. Corner house: the
   full-height round corner tower of v2 (round arches only, 3.2 x 5.6 door, rusticated base, red tile cone).

v4 = v3 with new window bars (R26): no crossbars at all; two upright mullions (three lights) in windows from 1.6 wide,
   none in narrower ones.

Houses are closed (no interior): door boards with iron straps, windows glow (Neon), no PointLights.
1 Blender unit = 1 stud, Z up, front (street) faces -Y; GLB is exported Y up. Pivot of each house = centre of the
footprint at threshold height (z = 0); plinths go 1.5 below for sloped streets. Each house is an empty parent
(`city_patrician_01`, `city_corner_01`) with one mesh per material named `<pfx>_<mat>__<RobloxMaterial>`.

    python3 art/zespol/miasto/dom-patrycjusza/build.py --ver v1 [--render 1,2,3] [--samples 48] [--debug]
"""
import bpy, bmesh, sys, os, math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv


def arg(name, default=None):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1] if i + 1 < len(argv) else default
    return default


VER = arg('--ver', 'v1')
RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '48'))
DEBUG = '--debug' in argv
EXPORT = '--no-glb' not in argv
rng = random.Random(4100 + (2 if VER == 'v2' else 1))
FIX4 = VER == 'v4'      # v4 = v3 with upright mullions only
FIX3 = FIX4 or VER == 'v3'      # v3 = v1 fixed after the critic (no cross mullions, cut king post, slot limits, grime)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

OFFSET = {'pat': Vector((-12.5, 0, 0)), 'nar': Vector((12.5, 0, 0))}
PARENT = {'pat': 'city_patrician_01', 'nar': 'city_corner_01'}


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


# STYL C palette (docs/wyglad/STYL.md); v2 brick and red tile are muted (no new saturated colours)
mat('tynk', 'Plaster', '#CFC7B6', 0.92)
mat('belki', 'Wood', '#3B2A1F', 0.82)
mat('kamien', 'Slate', '#A7A49D', 0.86)           # light stone walls (v1)
mat('kamien_obr', 'Slate', '#8E8C88', 0.88)       # dressings: quoins, portal, cornices, plinth
mat('dach', 'Slate', '#343B47', 0.85)
mat('dach_listwy', 'Slate', '#252A33', 0.88)      # slate courses / eave edge = roof x0.72
mat('dachowka', 'Slate', '#7A3F2E', 0.85)         # red tile (ordinary house, v2 corner)
mat('dachowka_l', 'Slate', '#582D21', 0.88)
mat('cegla', 'Brick', '#68473C', 0.9)             # v2 brick, muted
mat('cegla_ciemna', 'Brick', '#4B3A35', 0.92)     # v2 recess / string courses
mat('drzwi', 'WoodPlanks', '#2E2017', 0.88)
mat('okiennice', 'WoodPlanks', '#2F4652', 0.85)   # shutters + painted shield field
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zloto', 'SmoothPlastic', '#C9A050', 0.3, 1.0)
mat('szyba', 'Glass', '#1E2433', 0.12)
mat('kwiaty', 'SmoothPlastic', '#B5524A', 0.85)
mat('brud', 'Plaster', '#857A6A', 0.95)          # v3 grime: splash band over the plinth, soot under beams
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 4.0)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}
CTX = [Matrix()]
HOUSE = ['pat']


@contextmanager
def frame(M):
    CTX.append(CTX[-1] @ M)
    try:
        yield
    finally:
        CTX.pop()


def put(m, verts, faces):
    g = GEO.setdefault((HOUSE[0], m), [[], []])
    off = len(g[0])
    M = CTX[-1]
    flip = M.to_3x3().determinant() < 0
    g[0].extend(M @ Vector(v) for v in verts)
    g[1].extend([i + off for i in (f[::-1] if flip else f)] for f in faces)


def put_bm(m, bm, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    put(m, [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()


BOXF = {'y0': [0, 1, 5, 4], 'x1': [1, 2, 6, 5], 'y1': [2, 3, 7, 6], 'x0': [3, 0, 4, 7], 'z1': [4, 5, 6, 7],
        'z0': [3, 2, 1, 0]}


def obox(m, c, ax, ay, az, skip=()):
    """Oriented box: centre c, half axes ax, ay, az (right handed). skip: face names x0 x1 y0 y1 z0 z1."""
    c, ax, ay, az = Vector(c), Vector(ax), Vector(ay), Vector(az)
    v = [c + sx * ax + sy * ay + sz * az for sz in (-1, 1) for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    put(m, v, [f for k, f in BOXF.items() if k not in skip])


def bx(m, x0, x1, y0, y1, z0, z1, skip=('z0',)):
    if x1 - x0 < 1e-3 or y1 - y0 < 1e-3 or z1 - z0 < 1e-3:
        return
    obox(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((x1 - x0) / 2, 0, 0), (0, (y1 - y0) / 2, 0),
         (0, 0, (z1 - z0) / 2), skip)


def beam(m, p0, p1, w, d=None, up=(0, 0, 1), skip=()):
    """Box from p0 to p1: w across, d along `up` (y0 = the face against `up`, z0/z1 = ends)."""
    p0, p1 = Vector(p0), Vector(p1)
    t = p1 - p0
    L = t.length
    if L < 1e-4:
        return
    t.normalize()
    u = Vector(up)
    if abs(t.dot(u)) > 0.97:
        u = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
    n = (u - t * u.dot(t)).normalized()
    s = n.cross(t)
    obox(m, (p0 + p1) / 2, s * w / 2, n * (d if d else w) / 2, t * L / 2, skip)


def plank(m, a0, z0, a1, z1, w, o0=0.0, o1=0.3, ends=True):
    """Timber on a wall (wall frame: x = along, y = out, z = up)."""
    beam(m, (a0, (o0 + o1) / 2, z0), (a1, (o0 + o1) / 2, z1), w, o1 - o0, up=(0, 1, 0),
         skip=('y0',) if ends else ('y0', 'z0', 'z1'))


def wb(m, a0, a1, z0, z1, o0=0.0, o1=0.3, skip=('y0',)):
    """Box on a wall (wall frame), back face skipped."""
    bx(m, a0, a1, o0, o1, z0, z1, skip)


def cyl(m, loc, r1, depth, segs=8, r2=None, caps=True, rot=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r1,
                          radius2=r1 if r2 is None else max(r2, 0.0), depth=depth)
    if r2 is not None and r2 <= 1e-4:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rot, 4, 'Z'), verts=bm.verts)
    put_bm(m, bm)


def lathe(m, loc, prof, segs=8, cap0=False, cap1=True, a0=0.0):
    """prof: [(r, z)] bottom to top, revolved about the z axis at loc. Normals face away from the axis/up."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(a0 + 2 * math.pi * i / segs), r * math.sin(a0 + 2 * math.pi * i / segs),
                                    z)) for i in range(segs)])
    for A, B in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((A[i], A[j], B[j], B[i]))
    if cap0 and prof[0][0] > 1e-4:
        bm.faces.new(rings[0][::-1])
    if cap1 and prof[-1][0] > 1e-4:
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(loc)), verts=bm.verts)
    put_bm(m, bm, recalc=False)


def sphere(m, loc, r, sub=1):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    put_bm(m, bm)


# 2D shapes on a wall: points (a, z) counter clockwise as seen from outside (a = right, z = up)
def V3(p, o):
    return (p[0], o, p[1])


def face2d(m, pts, o=0.0):
    put(m, [V3(p, o) for p in pts][::-1], [list(range(len(pts)))])


def prism2d(m, pts, o0, o1, back=False):
    n = len(pts)
    fr = [V3(p, o1) for p in pts]
    bk = [V3(p, o0) for p in pts]
    verts = fr + bk
    faces = [list(range(n))[::-1]]
    if back:
        faces.append([n + i for i in range(n)])
    for i in range(n):
        j = (i + 1) % n
        faces.append([n + i, i, j, n + j])
    put(m, verts, faces)


def ring2d(m, outer, inner, o0, o1, inner_sides=True, closed=True):
    n = len(outer)
    vo = [V3(p, o1) for p in outer]
    vi = [V3(p, o1) for p in inner]
    bo = [V3(p, o0) for p in outer]
    bi = [V3(p, o0) for p in inner]
    verts = vo + vi + bo + bi
    O, I, BO, BI = 0, n, 2 * n, 3 * n
    faces = []
    rng_ = range(n) if closed else range(n - 1)
    for i in rng_:
        j = (i + 1) % n
        faces.append([I + i, I + j, O + j, O + i])
        faces.append([BO + i, O + i, O + j, BO + j])
        if inner_sides:
            faces.append([BI + j, I + j, I + i, BI + i])
    if not closed:
        faces.append([BO + 0, BI + 0, I + 0, O + 0])
        faces.append([O + n - 1, I + n - 1, BI + n - 1, BO + n - 1])
    put(m, verts, faces)


def rect(a0, a1, z0, z1):
    return [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]


def arch_round(a, w, zs, n=5, grow=0.0, bottom=None):
    """Round-headed opening: bottom corners + semicircle; grow expands all sides."""
    r = w / 2 + grow
    pts = []
    if bottom is not None:
        pts += [(a - r, bottom - grow), (a + r, bottom - grow)]
    for k in range(n + 1):
        t = math.pi * k / n
        pts.append((a + r * math.cos(t), zs + r * math.sin(t)))
    return pts


def arch_pointed(a, w, zs, n=3, grow=0.0, bottom=None):
    """Equilateral pointed arch (centres at the opposite springers)."""
    R = w + grow
    th = math.acos((w / 2) / R)
    pts = []
    if bottom is not None:
        pts += [(a - w / 2 - grow, bottom - grow), (a + w / 2 + grow, bottom - grow)]
    for k in range(n + 1):
        t = th * k / n
        pts.append((a - w / 2 + R * math.cos(t), zs + R * math.sin(t)))
    for k in range(1, n + 1):
        t = math.pi - th + th * k / n
        pts.append((a + w / 2 + R * math.cos(t), zs + R * math.sin(t)))
    # apex is duplicated by both arcs: drop the second copy
    out = []
    for p in pts:
        if not out or (Vector(p) - Vector(out[-1])).length > 1e-4:
            out.append(p)
    return out


def zprism(m, pts, z0, z1, top=True, bottom=False, skip_edges=()):
    """Polygon (x, y) CCW from above, extruded z0..z1. skip_edges: side faces (edge i = pts[i]..pts[i+1]) left out."""
    n = len(pts)
    lo = [(x, y, z0) for x, y in pts]
    hi = [(x, y, z1) for x, y in pts]
    faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n) if i not in skip_edges]
    if top:
        faces.append([n + i for i in range(n)])
    if bottom:
        faces.append(list(range(n))[::-1])
    put(m, lo + hi, faces)


def wall_frame(p, n):
    """Wall frame: origin p (x, y), outward normal n (x, y). Local x = to the right seen from outside."""
    n = Vector((n[0], n[1], 0)).normalized()
    t = Vector((-n.x, -n.y, 0)).cross(Vector((0, 0, 1)))   # right as seen from outside: (-n) x Z
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2] = t[i], n[i], (0, 0, 1)[i]
    M[0][3], M[1][3] = p[0], p[1]
    return M


def jit(s=0.05):
    return rng.uniform(-s, s)


# ------------------------------------------------------------------------------------------------ shared parts
def window(a, z0, w, h, lit=True, kind='rect', frame_m='belki', fw=0.3, shutters=False, sill_m=None, flowers=False,
           mull=True, depth=0.3, bars=False):
    """On the current wall frame. Glass is flush with the wall face (houses are closed); frame proud of it."""
    pane = 'okna' if lit else 'szyba'
    if kind == 'rect':
        inner = rect(a - w / 2, a + w / 2, z0, z0 + h)
        outer = rect(a - w / 2 - fw, a + w / 2 + fw, z0 - (0.0 if sill_m else fw), z0 + h + fw)
        top = z0 + h
    elif kind == 'round':
        zs = z0 + h - w / 2
        inner = arch_round(a, w, zs, 4, 0.0, bottom=z0)
        outer = arch_round(a, w, zs, 4, fw, bottom=z0 + (fw if sill_m else 0.0))
        top = z0 + h
    else:
        zs = z0 + h - w * 0.866
        inner = arch_pointed(a, w, zs, 2, 0.0, bottom=z0)
        outer = arch_pointed(a, w, zs, 2, fw, bottom=z0 + (fw if sill_m else 0.0))
        top = z0 + h
    face2d(pane, inner, 0.04)
    ring2d(frame_m, outer, inner, 0.0, depth)
    if mull and FIX4:
        for k in (-1, 1) if w >= 1.6 else ():
            plank(frame_m, a + k * w / 6, z0, a + k * w / 6, top, 0.12, 0.0, depth * 0.6, ends=False)
    elif mull and FIX3:
        # mullion only; big rect windows get a 2 x 3 grid (two transoms), never a single crossbar
        plank(frame_m, a, z0, a, top - (0 if kind == 'rect' else w * 0.3), 0.13, 0.0, depth * 0.6, ends=False)
        if kind == 'rect' and h >= 2.5 and w >= 1.6:
            for f in (0.33, 0.66):
                plank(frame_m, a - w / 2, z0 + h * f, a + w / 2, z0 + h * f, 0.11, 0.0, depth * 0.52, ends=False)
    elif mull:
        mz = z0 + h * (0.62 if kind == 'rect' else 0.5)
        plank(frame_m, a, z0, a, top - (0 if kind == 'rect' else w * 0.3), 0.13, 0.0, depth * 0.6, ends=False)
        plank(frame_m, a - w / 2, mz, a + w / 2, mz, 0.13, 0.0, depth * 0.52, ends=False)
    if bars:
        for k in (-1, 1):
            plank('metal', a + k * w / 5, z0, a + k * w / 5, top - 0.1, 0.09, 0.05, 0.22, ends=False)
    sm = sill_m or frame_m
    wb(sm, a - w / 2 - fw - 0.2, a + w / 2 + fw + 0.2, z0 - 0.38, z0 + 0.02, 0.0, depth + 0.22, skip=('y0',))
    if shutters:
        sw = w / 2 + 0.05
        for s in (-1, 1):
            a0 = a + s * (w / 2 + fw + 0.05)
            a1 = a0 + s * sw
            wb('okiennice', min(a0, a1), max(a0, a1), z0 + 0.05, z0 + h - 0.05, 0.0, 0.17)
    if flowers:
        wb('drzwi', a - w / 2 - 0.1, a + w / 2 + 0.1, z0 - 1.0, z0 - 0.38, 0.0, 0.7, skip=('y0',))
        wb('kwiaty', a - w / 2, a + w / 2, z0 - 0.38, z0 - 0.02, 0.1, 0.6, skip=('y0', 'z0'))


def wall_lantern(a, z, m_arm='metal'):
    """Iron bracket + caged lantern with a glowing core (Neon); on the current wall frame."""
    beam(m_arm, (a, 0.0, z + 1.1), (a, 1.15, z + 1.1), 0.14, 0.14, skip=('z0',))
    beam(m_arm, (a, 0.0, z + 0.4), (a, 0.75, z + 1.1), 0.1, 0.1, skip=('z0',))
    c = Vector((a, 1.15, z + 0.35))
    bx('metal', c.x - 0.3, c.x + 0.3, c.y - 0.3, c.y + 0.3, c.z - 0.5, c.z - 0.4, skip=())
    bx('okna', c.x - 0.22, c.x + 0.22, c.y - 0.22, c.y + 0.22, c.z - 0.4, c.z + 0.3, skip=('z0', 'z1'))
    # pyramid cap
    put('metal', [(c.x - 0.36, c.y - 0.36, c.z + 0.3), (c.x + 0.36, c.y - 0.36, c.z + 0.3), (c.x + 0.36, c.y + 0.36, c.z + 0.3),
                  (c.x - 0.36, c.y + 0.36, c.z + 0.3), (c.x, c.y, c.z + 0.78)],
        [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [3, 2, 1, 0]])
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        beam('metal', (c.x + sx * 0.25, c.y + sy * 0.25, c.z - 0.4), (c.x + sx * 0.25, c.y + sy * 0.25, c.z + 0.3), 0.06,
             skip=('z0', 'z1', 'y0'))


def door_planks(a, w, z0, zs, kind='round', o=0.06, n=4):
    """Closed arched door: board panel + iron straps + ring."""
    if kind == 'round':
        pts = arch_round(a, w, zs, 5, 0.0, bottom=z0)
    elif kind == 'pointed':
        pts = arch_pointed(a, w, zs, 3, 0.0, bottom=z0)
    else:
        pts = rect(a - w / 2, a + w / 2, z0, zs)
    prism2d('drzwi', pts, 0.0, o + 0.12)
    for z in (z0 + 0.9, zs - 0.3):
        plank('metal', a - w / 2 + 0.15, z, a + w / 2 - 0.15, z, 0.2, o + 0.1, o + 0.2, ends=False)
    # plank joints: thin dark grooves read as boards
    for k in range(1, n):
        aa = a - w / 2 + w * k / n
        plank('belki', aa, z0 + 0.1, aa, zs + (w / 2 * 0.8 if kind != 'rect' else -0.1), 0.06, o + 0.1, o + 0.16,
              ends=False)
    beam('zloto', (a + w * 0.25, o + 0.12, z0 + 2.9), (a + w * 0.25, o + 0.3, z0 + 2.9), 0.25, 0.25, skip=('z0',))


def quoins(m, a, z0, z1, side, h=0.9, w0=1.4, w1=0.8, d=0.18):
    """Corner stones on the current wall frame at corner a (side = -1 left corner, +1 right corner)."""
    z = z0
    k = 0
    while z + h <= z1 + 1e-3:
        w = w0 if k % 2 == 0 else w1
        aa = a - side * w
        wb(m, min(a, aa), max(a, aa) + (d if side > 0 else 0) - (0 if side > 0 else d), z + 0.04, z + h - 0.04, 0.0, d,
           skip=('y0',))
        z += h
        k += 1


def roof_gable(m, ml, x0, x1, y0, y1, z_e, z_r, thick=0.55, sag=0.25, courses=6, axis='y', edge_m=None):
    """Gable roof. axis='y': ridge along y at x=(x0+x1)/2, eaves at x0/x1. Slabs + slate courses + ridge + barge."""
    edge_m = edge_m or ml
    if axis == 'y':
        xm = (x0 + x1) / 2
        L = [(y0, 0.0), ((y0 + y1) / 2, sag), (y1, 0.0)]

        def P(side, f, yy, s):
            xe = x0 if side < 0 else x1
            return Vector((xe + (xm - xe) * f, yy, z_e + (z_r - z_e) * f - s * f))
    else:
        ym = (y0 + y1) / 2
        L = [(x0, 0.0), ((x0 + x1) / 2, sag), (x1, 0.0)]

        def P(side, f, xx, s):
            ye = y0 if side < 0 else y1
            return Vector((xx, ye + (ym - ye) * f, z_e + (z_r - z_e) * f - s * f))
    for side in (-1, 1):
        top0 = [P(side, 0.0, l, s) for l, s in L]
        top1 = [P(side, 1.0, l, s) for l, s in L]
        nrm = (top1[0] - top0[0]).cross(top0[1] - top0[0]).normalized()
        if nrm.z < 0:
            nrm = -nrm
        bot0 = [p - nrm * thick for p in top0]
        bot1 = [p - nrm * thick for p in top1]
        verts = top0 + top1 + bot0 + bot1
        faces = []
        for i in range(2):
            faces.append([i, i + 1, 3 + i + 1, 3 + i])            # top
            faces.append([6 + i, 9 + i, 9 + i + 1, 6 + i + 1])    # bottom
            faces.append([6 + i, 6 + i + 1, i + 1, i])            # eave edge
        faces.append([0, 3, 9, 6])
        faces.append([2, 8, 11, 5])
        # orient faces
        cen = sum(verts, Vector()) / len(verts)
        fixed = []
        for fi, f in enumerate(faces):
            a, b, c = verts[f[0]], verts[f[1]], verts[f[2]]
            n_ = (b - a).cross(c - b)
            fc = sum((verts[i] for i in f), Vector()) / len(f)
            if fi in (0, 3):
                ok = n_.dot(nrm) > 0
            elif fi in (1, 4):
                ok = n_.dot(nrm) < 0
            else:
                ok = n_.dot(fc - cen) > 0
            fixed.append(f if ok else f[::-1])
        put(m, verts, fixed)
        # slate courses: strips across the slope (dark), eave edge strip
        for k in range(courses + 1):
            f = 0.02 + 0.9 * k / courses
            a_ = P(side, f, L[0][0], L[0][1]) + nrm * 0.02
            b_ = P(side, f, L[1][0], L[1][1]) + nrm * 0.02
            c_ = P(side, f, L[2][0], L[2][1]) + nrm * 0.02
            mm = edge_m if k == 0 else ml
            w_ = 0.5 if k == 0 else 0.32
            for p, q in ((a_, b_), (b_, c_)):
                beam(mm, p, q, w_, 0.22, up=tuple(nrm), skip=('y0',))
    # ridge cap
    if axis == 'y':
        pts = [Vector((xm, l, z_r - s + 0.15)) for l, s in L]
    else:
        pts = [Vector((l, ym, z_r - s + 0.15)) for l, s in L]
    for p, q in zip(pts, pts[1:]):
        beam(ml, p, q, 0.7, 0.5, skip=())


def roof_plate(m, eave, ridge, along, thick, skip=()):
    """Thin slab from an eave edge point to a ridge point, extended by `along` (vector), normal up."""
    c = (eave + ridge) / 2 + along / 2
    ax = (ridge - eave) / 2
    az = along / 2
    ay = az.cross(ax).normalized() * thick / 2
    if ay.z < 0:
        ax = -ax
        ay = az.cross(ax).normalized() * thick / 2
    obox(m, c, ax, ay, az, skip)


def lathe_arc(m, loc, prof, a0, a1, segs=6):
    """Open lathe over the angle range a0..a1 (radians, CCW): the part of a tower outside a building."""
    rings = []
    verts = []
    for r, z in prof:
        ring = []
        for i in range(segs + 1):
            t = a0 + (a1 - a0) * i / segs
            ring.append(len(verts))
            verts.append((loc[0] + r * math.cos(t), loc[1] + r * math.sin(t), loc[2] + z))
        rings.append(ring)
    faces = []
    for A, B in zip(rings, rings[1:]):
        for i in range(segs):
            faces.append([A[i], A[i + 1], B[i + 1], B[i]])
    put(m, verts, faces)


def lathe_angles(m, loc, prof, angles):
    """Open lathe through explicit angles (radians, CCW): polygonal tower parts with uneven faces."""
    rings, verts = [], []
    for r, z in prof:
        ring = []
        for t in angles:
            ring.append(len(verts))
            verts.append((loc[0] + r * math.cos(t), loc[1] + r * math.sin(t), loc[2] + z))
        rings.append(ring)
    faces = []
    for A, B in zip(rings, rings[1:]):
        for i in range(len(angles) - 1):
            faces.append([A[i], A[i + 1], B[i + 1], B[i]])
    put(m, verts, faces)


def grime(a0, a1, z0, h, o=0.012, down=False, step=1.3):
    """Grime band on the current wall frame: flat strip with a ragged edge (up from z0, or down from z0 if down)."""
    n = max(2, int((a1 - a0) / step) + 1)
    sg = -1 if down else 1
    edge = [(a0 + (a1 - a0) * k / n, z0 + sg * h * rng.uniform(0.45, 1.0)) for k in range(n + 1)]
    edge[0], edge[-1] = (a0, z0 + sg * h * 0.5), (a1, z0 + sg * h * 0.5)
    # CCW seen from outside: up band = straight bottom left->right, ragged top right->left;
    # down band = ragged bottom left->right, straight top right->left
    pts = edge + [(a1, z0), (a0, z0)] if down else [(a0, z0), (a1, z0)] + edge[::-1]
    face2d('brud', pts, o)


def pyramid(m, cx, co, z0, half, h, o_half=None):
    """Square pyramid on the current frame (centre cx along the wall, co out of it)."""
    oh = o_half if o_half is not None else half
    v = [(cx - half, co - oh, z0), (cx + half, co - oh, z0), (cx + half, co + oh, z0), (cx - half, co + oh, z0),
         (cx, co, z0 + h)]
    put(m, v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [3, 2, 1, 0]])


def stepped_gable(m, steps, z0, o0, o1, cap_m, pin_m, skip_pins=()):
    """Stepped (Hanseatic) gable on the current wall frame. steps: [(half width, top z)] from outside in."""
    pts_r = []
    for i, (A, t) in enumerate(steps):
        pts_r.append((A, t))
        if i + 1 < len(steps):
            pts_r.append((steps[i + 1][0], t))
    poly = [(-steps[0][0], z0), (steps[0][0], z0)] + pts_r
    poly += [(-a, z) for a, z in reversed(pts_r)]
    poly = [p for k, p in enumerate(poly) if k == 0 or (Vector(p) - Vector(poly[k - 1])).length > 1e-4]
    prism2d(m, poly, o0, o1, back=True)
    for i, (A, t) in enumerate(steps):
        inner = steps[i + 1][0] if i + 1 < len(steps) else 0.0
        for s in (-1, 1):
            if inner == 0.0 and s > 0:
                wb(cap_m, -A - 0.15, A + 0.15, t, t + 0.4, o0 - 0.15, o1 + 0.15, skip=())
            elif inner > 0.0:
                a0, a1 = sorted((s * inner, s * (A + 0.15)))
                wb(cap_m, a0, a1, t, t + 0.4, o0 - 0.15, o1 + 0.15, skip=())
        for s in (-1, 1):
            if (i, s) in skip_pins:
                continue
            c = s * (A - 0.2)
            wb(pin_m, c - 0.38, c + 0.38, t + 0.4, t + 1.7, o0 - 0.05, o1 + 0.3, skip=('z0', 'z1'))
            pyramid(pin_m, c, (o0 + o1 + 0.25) / 2, t + 1.7, 0.5, 1.6, (o1 - o0 + 0.55) / 2)


# ================================================================================================ v1 PATRICIAN
def pat_v1():
    HOUSE[0] = 'pat'
    G = 8.0            # ground floor height
    F2, F3, EAV = 8.0, 14.0, 20.0
    X = 8.0
    YF, YB = -10.0, 10.0
    YF2, YF3 = -11.0, -11.9      # jettied fronts
    XS = 8.4                     # upper floors sides
    RID = 34.0
    # roof: side eaves (x), front edge (y), eave height; v3 keeps the slot: eaves at +-8.6, nothing beyond y = -12
    RX, RYF, REZ = (XS + 0.2, -11.9, EAV - 0.1) if FIX3 else (XS + 1.3, YF3 - 1.2, EAV - 0.8)
    if FIX3:
        YF2, YF3 = -10.5, -11.0
    BY1 = 1.2 if FIX3 else 1.7   # balcony depth
    # plinth + ground floor (light stone)
    bx('kamien_obr', -X - 0.3, X + 0.3, YF - 0.3, YB + 0.3, -1.5, 1.0, skip=('z0',))
    bx('kamien', -X, X, YF, YB, 1.0, G, skip=('z0', 'z1'))
    # string course / cornice under the jetty
    bx('kamien_obr', -X - 0.25, X + 0.25, YF - (0.35 if FIX3 else 0.45), YB + 0.25, G - 0.5, G, skip=())
    # upper floors (plaster), jettied
    bx('tynk', -XS, XS, YF2, YB, F2, F3, skip=('z1',))
    bx('tynk', -XS, XS, YF3, YB, F3, EAV, skip=('z1',))
    # jetty joists under floor 3 (front) and floor 2 (front)
    for k in range(9):
        xx = -XS + 0.6 + k * (2 * XS - 1.2) / 8
        bx('belki', xx - 0.22, xx + 0.22, YF3 - 0.05, YF2, F3 - 0.5, F3, skip=('y1',))
        bx('belki', xx - 0.22, xx + 0.22, YF2 - 0.05, YF - (0.35 if FIX3 else 0.45), F2 - 0.02, F2 + 0.4, skip=('y1',))

    # ---------------- FRONT
    with frame(wall_frame((0, YF), (0, -1))):
        # quoins at both corners
        quoins('kamien_obr', -X, 1.0, G - 0.5, -1)
        quoins('kamien_obr', X, 1.0, G - 0.5, 1)
        # portal: voussoirs around a round arch
        pw, zs = 4.4, 4.8
        n = 9
        for k in range(n):
            t0, t1 = math.pi * k / n, math.pi * (k + 1) / n
            r0, r1 = pw / 2, pw / 2 + (1.25 if k == n // 2 else 0.95)
            pts = [(r0 * math.cos(t1), zs + r0 * math.sin(t1)), (r0 * math.cos(t0), zs + r0 * math.sin(t0)),
                   (r1 * math.cos(t0), zs + r1 * math.sin(t0)), (r1 * math.cos(t1), zs + r1 * math.sin(t1))]
            prism2d('kamien_obr', pts, 0.0, 0.42 if k == n // 2 else 0.3)
        for s in (-1, 1):   # jambs with impost blocks
            wb('kamien_obr', min(s * pw / 2, s * (pw / 2 + 0.9)), max(s * pw / 2, s * (pw / 2 + 0.9)), 0.6, zs - 0.35,
               0.0, 0.3, skip=('y0', 'z0'))
            wb('kamien_obr', min(s * pw / 2 - s * 0.1, s * (pw / 2 + 1.1)), max(s * pw / 2 - s * 0.1, s * (pw / 2 + 1.1)),
               zs - 0.35, zs, 0.0, 0.45, skip=('y0',))
        door_planks(0.0, pw, 0.6, zs, 'round', o=-0.0, n=4)
        # steps
        wb('kamien_obr', -3.2, 3.2, -1.5, 0.3, 0.0, 1.6, skip=('y0',))
        wb('kamien_obr', -2.8, 2.8, 0.3, 0.6, 0.0, 0.8, skip=('y0',))
        # lanterns either side of the portal
        wall_lantern(-3.9, 4.6)
        wall_lantern(3.9, 4.6)
        if FIX3:
            grime(-X, -3.35, 1.0, 0.9)
            grime(3.35, X, 1.0, 0.9)
        # ground floor windows: stone frames, iron bars (counting house)
        window(-5.6, 2.8, 2.0, 3.4, lit=True, frame_m='kamien_obr', fw=0.35, bars=True, mull=False)
        window(5.6, 2.8, 2.0, 3.4, lit=False, frame_m='kamien_obr', fw=0.35, bars=True, mull=False)
    # floor 2 front (balcony + shield)
    with frame(wall_frame((0, YF2), (0, -1))):
        zb, zt = F2 + 0.4, F3 - 0.05
        plank('belki', -XS, zb + 0.2, XS, zb + 0.2, 0.42, ends=True)
        plank('belki', -XS, zt - 0.2, XS, zt - 0.2, 0.42, ends=True)
        if FIX3:
            grime(-XS, XS, zt - 0.41, 0.55, down=True)
        for aa in (-XS + 0.25, -3.6, -1.75, 1.75, 3.6, XS - 0.25):
            plank('belki', aa + jit(), zb + 0.4, aa + jit(), zt - 0.4, 0.42, ends=False)
        # braces in the outer panels (one diagonal each, mirrored)
        plank('belki', -7.9, zb + 0.4, -7.1, zb + 1.6, 0.36, ends=False)
        plank('belki', 7.9, zb + 0.4, 7.1, zb + 1.6, 0.36, ends=False)
        plank('belki', -3.4, zb + 0.4, -2.0, zt - 0.4, 0.36, ends=False)
        plank('belki', 3.4, zb + 0.4, 2.0, zt - 0.4, 0.36, ends=False)
        # balcony door + windows
        window(0.0, F2 + 0.75, 2.4, 4.4, lit=True, fw=0.3, kind='rect')
        window(-5.4, F2 + 1.8, 2.2, 2.9, lit=True, shutters=True, flowers=True)
        window(5.4, F2 + 1.8, 2.2, 2.9, lit=False, shutters=True, flowers=True)
        # balcony: stone slab on two consoles, wrought railing, shield in the middle
        by0, by1 = 0.0, BY1
        wb('kamien_obr', -3.0, 3.0, F2 + 0.1, F2 + 0.55, by0 - 0.6, by1, skip=('y0',))
        for s in (-1, 1):
            beam('kamien_obr', (s * 2.4, 0.0, F2 - 1.6), (s * 2.4, 0.0, F2 + 0.1), 0.55, 0.5, up=(0, 1, 0))
            beam('kamien_obr', (s * 2.4, 0.2, F2 - 1.0), (s * 2.4, by1 - 0.4, F2 + 0.1), 0.5, 0.5, up=(0, 0, 1))
        zr0, zr1 = F2 + 0.55, F2 + 3.0
        rail = [(-2.85, 0.15), (-2.85, by1 - 0.12), (2.85, by1 - 0.12), (2.85, 0.15)]
        for (p, q) in zip(rail, rail[1:]):
            for z, w_ in ((zr1, 0.16), (zr0 + 0.25, 0.1)):
                beam('metal', (p[0], p[1], z), (q[0], q[1], z), w_, w_, skip=())
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            nb = max(1, int(L / 0.45))
            for k in range(1, nb):
                t = k / nb
                xx, yy = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                if abs(xx) < 1.15 and yy > by1 - 0.3:
                    continue
                beam('metal', (xx, yy, zr0 + 0.25), (xx, yy, zr1), 0.07, 0.07, skip=('z0', 'z1'))
        for (xx, yy) in rail:
            beam('metal', (xx, yy, zr0), (xx, yy, zr1 + 0.1), 0.15, 0.15, skip=('z0',))
            sphere('zloto', (xx, yy, zr1 + 0.3), 0.2, 0) if yy > 1 else None
        # curls under the top rail: small diamonds of wrought iron along the front
        for xx in (-2.2, -1.5, 1.5, 2.2):
            with frame(Matrix.Translation((0, by1 - 0.16, 0))):
                prism2d('metal', [(xx, zr1 - 0.72), (xx + 0.24, zr1 - 0.45), (xx, zr1 - 0.18), (xx - 0.24, zr1 - 0.45)],
                        0.0, 0.08, back=True)
        # merchant shield on the railing: blue-grey field, gold rim, golden key
        sh = [(-1.05, 2.45), (-1.05, 1.0), (-0.6, 0.35), (0.0, 0.0), (0.6, 0.35), (1.05, 1.0), (1.05, 2.45)]
        shc = [(x, F2 + 0.6 + z) for x, z in sh]
        rim = [(x * 1.13, F2 + 0.6 + (z - F2 - 0.6) * 1.06 - 0.08) for x, z in shc]
        with frame(Matrix.Translation((0, by1 + 0.05, 0))):
            prism2d('zloto', rim, -0.1, 0.06)
            prism2d('okiennice', shc, 0.06, 0.14)
            # key (diagonal): bow ring, shaft, bit
            kz = F2 + 0.6 + 1.3
            ang = math.radians(-35)
            ca, sa = math.cos(ang), math.sin(ang)

            def K(u, v):
                return (u * ca - v * sa, kz + u * sa + v * ca)
            bow = [K(-0.75 + 0.3 * math.cos(2 * math.pi * i / 6), 0.3 * math.sin(2 * math.pi * i / 6)) for i in range(6)]
            bin_ = [K(-0.75 + 0.15 * math.cos(2 * math.pi * i / 6), 0.15 * math.sin(2 * math.pi * i / 6)) for i in range(6)]
            ring2d('zloto', bow, bin_, 0.14, 0.24, inner_sides=False)
            prism2d('zloto', [K(-0.45, -0.07), K(0.75, -0.07), K(0.75, 0.07), K(-0.45, 0.07)], 0.14, 0.24)
            prism2d('zloto', [K(0.4, -0.07), K(0.5, -0.07), K(0.5, -0.38), K(0.4, -0.38)], 0.14, 0.24)
            prism2d('zloto', [K(0.6, -0.07), K(0.75, -0.07), K(0.75, -0.3), K(0.6, -0.3)], 0.14, 0.24)
    # floor 3 front
    with frame(wall_frame((0, YF3), (0, -1))):
        zb, zt = F3 + 0.05, EAV
        plank('belki', -XS, zb + 0.2, XS, zb + 0.2, 0.42)
        plank('belki', -XS, zt - 0.25, XS, zt - 0.25, 0.48)
        if FIX3:
            grime(-XS, XS, zt - 0.49, 0.6, down=True)
        for aa in (-XS + 0.25, -2.4, 2.4, XS - 0.25):
            plank('belki', aa + jit(), zb + 0.4, aa + jit(), zt - 0.5, 0.42, ends=False)
        for s in (-1, 1):
            plank('belki', s * 7.9, zt - 0.5, s * 7.0, zb + 0.4, 0.36, ends=False)
            plank('belki', s * 2.6, zb + 0.4, s * 3.3, zb + 1.5, 0.3, ends=False)
        window(-4.9, F3 + 1.6, 2.1, 2.9, lit=False, shutters=True)
        window(0.0, F3 + 1.6, 2.1, 2.9, lit=True)
        window(4.9, F3 + 1.6, 2.1, 2.9, lit=True, shutters=True)
        # gable: plaster triangle + timber + two windows + oculus
        RO = 1.25
        face2d('tynk', [(-XS, EAV), (XS, EAV), (0.0, RID - 0.6)], 0.0)
        plank('belki', -XS + 0.4, EAV + 0.3, 0, RID - 0.9, 0.4, ends=False)
        plank('belki', XS - 0.4, EAV + 0.3, 0, RID - 0.9, 0.4, ends=False)
        plank('belki', -5.5, EAV + 4.4, 5.5, EAV + 4.4, 0.4)
        if FIX3:
            # king post stops at the collar beam; above it only two raking struts towards the oculus
            plank('belki', 0.0, EAV, 0.0, EAV + 4.2, 0.4, ends=False)
            for sd in (-1, 1):
                plank('belki', sd * 3.4, EAV + 4.6, sd * 1.05, EAV + 6.9, 0.32, ends=False)
            grime(-5.5, 5.5, EAV + 4.19, 0.45, down=True)
        else:
            plank('belki', 0.0, EAV, 0.0, RID - 1.2, 0.4, ends=False)
        plank('belki', -3.0, EAV, -3.0, EAV + 4.4, 0.36, ends=False)
        plank('belki', 3.0, EAV, 3.0, EAV + 4.4, 0.36, ends=False)
        window(-1.5, EAV + 1.2, 1.5, 2.4, lit=True, mull=False, fw=0.25)
        window(1.5, EAV + 1.2, 1.5, 2.4, lit=False, mull=False, fw=0.25)
        window(0.0, EAV + 6.0, 1.2, 1.9, lit=True, kind='round', mull=False, fw=0.25)
        # hoist beam at the apex (merchant house)
        if not FIX3:   # v3: no hoist (its rope hung on the gable axis above the collar beam)
            beam('belki', (0, 0.0, RID - 2.4), (0, 2.6, RID - 2.4), 0.45, 0.45, skip=('z0',))
            beam('metal', (0, 2.4, RID - 2.6), (0, 2.4, RID - 4.4), 0.05, 0.05, skip=())
            bx('drzwi', -0.35, 0.35, 2.05, 2.75, RID - 4.9, RID - 4.4, skip=())

    # ---------------- SIDES (both; detail on the right one = 3/4 view side, simpler left)
    for s in (-1, 1):
        n = (s, 0)
        # ground floor (stone) windows
        with frame(wall_frame((s * X, 0), n)):
            window(0.0 if s > 0 else 2.0, 2.8, 1.8, 3.2, lit=(s > 0), frame_m='kamien_obr', fw=0.32, bars=True, mull=False)
            if FIX3:
                grime(YF, YB, 1.0, 0.9)
        with frame(wall_frame((s * XS, (YF2 + YB) / 2), n)):
            # in this frame a runs along y: a = -s * (y - yc)... keep simple: positions symmetric
            hw = (YB - YF2) / 2
            zb, zt = F2, F3
            plank('belki', -hw, zb + 0.6, hw, zb + 0.6, 0.42)
            plank('belki', -hw, zt - 0.25, hw, zt - 0.25, 0.42)
            if FIX3:
                grime(-hw, hw, zt - 0.46, 0.5, down=True)
            for aa in (-hw + 0.25, -3.4, 3.4, hw - 0.25):
                plank('belki', aa + jit(), zb + 0.8, aa + jit(), zt - 0.45, 0.42, ends=False)
            plank('belki', -hw + 0.5, zb + 0.8, -hw + 2.3, zt - 0.45, 0.34, ends=False)
            plank('belki', hw - 0.5, zb + 0.8, hw - 2.3, zt - 0.45, 0.34, ends=False)
            window(-6.0, F2 + 1.8, 2.0, 2.8, lit=(s > 0), shutters=(s > 0))
            window(0.0, F2 + 1.8, 2.0, 2.8, lit=True)
            window(6.0, F2 + 1.8, 2.0, 2.8, lit=False, shutters=(s > 0))
        with frame(wall_frame((s * XS, (YF3 + YB) / 2), n)):
            hw = (YB - YF3) / 2
            zb, zt = F3, EAV
            plank('belki', -hw, zb + 0.25, hw, zb + 0.25, 0.42)
            plank('belki', -hw, zt - 0.25, hw, zt - 0.25, 0.42)
            if FIX3:
                grime(-hw, hw, zt - 0.46, 0.6, down=True)
            for aa in (-hw + 0.25, -3.4, 3.4, hw - 0.25):
                plank('belki', aa + jit(), zb + 0.45, aa + jit(), zt - 0.45, 0.42, ends=False)
            window(-6.4, F3 + 1.6, 2.0, 2.8, lit=True, shutters=(s > 0))
            window(0.0, F3 + 1.6, 2.0, 2.8, lit=(s < 0))
            window(6.4, F3 + 1.6, 2.0, 2.8, lit=False)
    # back (simple): plaster gable, two windows per floor, corner posts
    with frame(wall_frame((0, YB), (0, 1))):
        window(-3.5, 2.8, 1.8, 3.0, lit=False, frame_m='kamien_obr', mull=False)
        bx('drzwi', 2.0, 4.6, 0.0, 0.2, 0.0, 5.0, skip=('y0', 'z0'))
        for zb, zt in ((F2, F3), (F3, EAV)):
            plank('belki', -XS, zb + 0.4, XS, zb + 0.4, 0.42)
            for aa in (-XS + 0.25, XS - 0.25):
                plank('belki', aa, zb + 0.6, aa, zt - 0.1, 0.42, ends=False)
            window(-4.0, zb + 1.8, 2.0, 2.6, lit=(zb == F3), mull=False)
            window(4.0, zb + 1.8, 2.0, 2.6, lit=(zb == F2), mull=False)
        face2d('tynk', [(-XS, EAV), (XS, EAV), (0.0, RID - 0.6)], 0.0)
        plank('belki', -XS, EAV + 0.2, XS, EAV + 0.2, 0.42)
        window(0.0, EAV + 3.0, 1.6, 2.4, lit=True, mull=False, fw=0.25)
    # roof: tall slate gable to the street
    roof_gable('dach', 'dach_listwy', -RX, RX, RYF, YB + 0.8, REZ, RID, thick=0.6, sag=0.3, courses=7)
    # barge boards on the front gable
    by_ = RYF + 0.25 if FIX3 else YF3 - 1.0
    for s in (-1, 1):
        beam('belki', (s * (RX - 0.3), by_, REZ + 0.25), (0, by_, RID + 0.25), 0.55, 0.45, up=(0, -1, 0))
    sphere('zloto', (0, RYF + 0.5 if FIX3 else YF3 - 1.1, RID + 0.75), 0.35, 0)
    # chimneys: tall stone stacks with caps
    for (cx, cy, top) in ((-4.6, 4.0, RID + 1.5), (4.3, -2.5, RID - 0.5)):
        if FIX3:
            zb = REZ + (RID - REZ) * (1 - abs(cx) / RX) - 1.2
        else:
            zb = EAV + (RID - EAV) * (1 - abs(cx) / (XS + 1.3)) - 2.0
        bx('kamien', cx - 0.9, cx + 0.9, cy - 0.9, cy + 0.9, zb, top, skip=('z0', 'z1'))
        bx('kamien_obr', cx - 1.15, cx + 1.15, cy - 1.15, cy + 1.15, top, top + 0.45, skip=())
        bx('dach_listwy', cx - 0.6, cx + 0.6, cy - 0.6, cy + 0.6, top + 0.45, top + 0.6, skip=('z0',))
        cyl('kamien_obr', (cx - 0.35, cy, top + 1.0), 0.28, 0.9, 6, caps=False)
        cyl('kamien_obr', (cx + 0.4, cy + 0.1, top + 0.9), 0.25, 0.7, 6, caps=False)
    return dict(w=2 * X, d=YB - YF, h=RID)


# ================================================================================================ v1 CORNER
def nar_v1():
    HOUSE[0] = 'nar'
    X, Y = 7.0, 7.0
    C = 3.6                    # chamfer (ground floor corner at +x -y)
    G, F2, EAV = 7.0, 7.0, 13.0
    J = 0.6                    # jetty
    RID = 23.0
    TX, TY, TR = 5.6, -5.6, 2.7     # turret centre/radius
    foot = [(-X, -Y), (X - C, -Y), (X, -Y + C), (X, Y), (-X, Y)]
    plinth = [(-X - 0.3, -Y - 0.3), (X - C + 0.12, -Y - 0.3), (X + 0.3, -Y + C - 0.12), (X + 0.3, Y + 0.3), (-X - 0.3, Y + 0.3)]
    zprism('kamien_obr', plinth, -1.5, 0.8)
    zprism('kamien', foot, 0.8, G, top=False)
    cor = [(-X - 0.2, -Y - 0.4), (X - C + 0.2, -Y - 0.4), (X + 0.4, -Y + C - 0.2), (X + 0.4, Y + 0.2), (-X - 0.2, Y + 0.2)]
    zprism('kamien_obr', cor, G - 0.45, G + 0.05, bottom=True)
    # upper floor jettied on the two street sides
    bx('tynk', -X, X + J, -Y - J, Y, F2, EAV, skip=('z1',))
    # joists under the jetty
    for k in range(7):
        xx = -X + 0.6 + k * 1.7
        if xx > X - C - 0.5:
            break
        bx('belki', xx - 0.2, xx + 0.2, -Y - J - 0.05, -Y - 0.4, F2, F2 + 0.4, skip=('y1',))
    for k in range(5):
        yy = Y - 0.6 - k * 1.8
        if yy < -Y + C + 0.5:
            break
        bx('belki', X + 0.4, X + J + 0.05, yy - 0.2, yy + 0.2, F2, F2 + 0.4, skip=('y0',))

    # front wall (street 1)
    with frame(wall_frame((0, -Y), (0, -1))):
        quoins('kamien_obr', -X, 0.8, G - 0.45, -1)
        window(-4.4, 2.6, 2.0, 3.2, lit=True, frame_m='kamien_obr', fw=0.32, bars=True, mull=False)
        window(-0.4, 2.6, 2.0, 3.2, lit=False, frame_m='kamien_obr', fw=0.32, bars=True, mull=False)
        wall_lantern(2.6, 4.2)
    with frame(wall_frame((0, -Y - J), (0, -1))):
        zb, zt = F2, EAV
        plank('belki', -X, zb + 0.6, X + J, zb + 0.6, 0.42)
        plank('belki', -X, zt - 0.25, X + J, zt - 0.25, 0.42)
        for aa in (-X + 0.25, -2.4, 1.6):
            plank('belki', aa + jit(), zb + 0.8, aa + jit(), zt - 0.45, 0.42, ends=False)
        plank('belki', -X + 0.5, zb + 0.8, -X + 1.9, zt - 0.45, 0.34, ends=False)
        plank('belki', -2.2, zb + 0.8, -0.7, zb + 2.3, 0.3, ends=False)
        window(-4.5, F2 + 1.9, 2.0, 2.8, lit=True, shutters=True, flowers=True)
        window(-0.1, F2 + 1.9, 2.0, 2.8, lit=False, shutters=True)
    # side wall (street 2, +x)
    with frame(wall_frame((X, 0), (1, 0))):
        quoins('kamien_obr', Y, 0.8, G - 0.45, 1)
        window(-0.6, 2.6, 2.0, 3.2, lit=False, frame_m='kamien_obr', fw=0.32, bars=True, mull=False)
        window(3.6, 2.6, 2.0, 3.2, lit=True, frame_m='kamien_obr', fw=0.32, bars=True, mull=False)
        wall_lantern(-2.6, 4.2)
    with frame(wall_frame((X + J, 0), (1, 0))):
        zb, zt = F2, EAV
        plank('belki', -Y - J, zb + 0.6, Y, zb + 0.6, 0.42)
        plank('belki', -Y - J, zt - 0.25, Y, zt - 0.25, 0.42)
        for aa in (-1.6, 2.4, Y - 0.25):
            plank('belki', aa + jit(), zb + 0.8, aa + jit(), zt - 0.45, 0.42, ends=False)
        plank('belki', Y - 0.5, zb + 0.8, Y - 1.9, zt - 0.45, 0.34, ends=False)
        window(0.4, F2 + 1.9, 2.0, 2.8, lit=True, shutters=True)
        window(4.7, F2 + 1.9, 2.0, 2.8, lit=True, shutters=True, flowers=True)
        # gable (side street): timber triangle + window
        hw = (2 * Y + J) / 2
        with frame(Matrix.Translation((-J / 2, 0, 0))):
            face2d('tynk', [(-hw, EAV), (hw, EAV), (0.0, RID - 0.6)], 0.0)
            plank('belki', -hw + 0.4, EAV + 0.3, 0, RID - 0.9, 0.4, ends=False)
            plank('belki', hw - 0.4, EAV + 0.3, 0, RID - 0.9, 0.4, ends=False)
            plank('belki', -4.4, EAV + 3.6, 4.4, EAV + 3.6, 0.4)
            plank('belki', -2.0, EAV, -2.0, EAV + 3.6, 0.36, ends=False)
            plank('belki', 2.0, EAV, 2.0, EAV + 3.6, 0.36, ends=False)
            window(0.0, EAV + 0.9, 1.6, 2.3, lit=True, mull=False, fw=0.25)
            window(0.0, EAV + 5.0, 1.0, 1.6, lit=False, kind='round', mull=False, fw=0.22)
    # corner door in the chamfer
    cx, cy = X - C / 2, -Y + C / 2
    with frame(wall_frame((cx, cy), (1, -1))):
        cw = C * math.sqrt(2)
        door_planks(0.0, 2.6, 0.0, 3.5, 'round', o=0.0, n=4)
        inner = arch_round(0.0, 2.6, 3.5, 5, 0.0, bottom=0.0)
        outer = arch_round(0.0, 2.6, 3.5, 5, 0.55, bottom=0.55)
        ring2d('kamien_obr', outer, inner, 0.0, 0.4, closed=False)
        wb('kamien_obr', -0.3, 0.3, 4.55, 5.3, 0.0, 0.55, skip=('y0',))     # keystone under the corbel
        wb('kamien_obr', -2.2, 2.2, -0.25, 0.08, 0.0, 1.2, skip=('y0',))
    # corbelled turret over the corner (round oriel) with conical slate roof
    zc0 = 5.25
    lathe('kamien_obr', (TX, TY, 0), [(0.6, zc0), (1.4, zc0 + 0.4), (2.1, zc0 + 0.8), (2.6, zc0 + 1.2), (TR + 0.15, F2 - 0.25),
                                       (TR + 0.15, F2)], 10, cap0=True, cap1=False)
    lathe('tynk', (TX, TY, 0), [(TR, F2), (TR, EAV + 2.6)], 10, cap0=False, cap1=False)
    for z in (F2 + 0.25, F2 + 4.0, EAV + 2.4):
        lathe('belki', (TX, TY, 0), [(TR - 0.01, z - 0.22), (TR + 0.16, z - 0.22), (TR + 0.16, z + 0.22), (TR - 0.01, z + 0.22)],
              10, cap0=False, cap1=False)
    for (a_deg, lit) in ((-45, True), (10, True), (-100, False)):
        a = math.radians(a_deg)
        px, py = TX + (TR - 0.12) * math.cos(a), TY + (TR - 0.12) * math.sin(a)
        with frame(wall_frame((px, py), (math.cos(a), math.sin(a)))):
            window(0.0, F2 + 0.9, 1.3, 2.4, lit=lit, mull=True, fw=0.22, depth=0.25)
            window(0.0, F2 + 4.6, 1.1, 1.6, lit=not lit, kind='round', mull=False, fw=0.2, depth=0.25) if a_deg == -45 else None
        for d_ in (-1, 1):
            b = a + d_ * math.radians(24)
            q = Vector((TX + (TR + 0.06) * math.cos(b), TY + (TR + 0.06) * math.sin(b), 0))
            beam('belki', (q.x, q.y, F2 + 0.45), (q.x, q.y, F2 + 3.8), 0.3, 0.2, up=(math.cos(b), math.sin(b), 0),
                 skip=('y0', 'z0', 'z1'))
    TZ = EAV + 2.6
    lathe('dach', (TX, TY, 0), [(TR + 0.3, TZ - 0.4), (TR + 0.95, TZ - 0.1), (0.35, TZ + 10.0), (0.0, TZ + 10.6)], 10,
          cap0=True, cap1=False)
    lathe('dach_listwy', (TX, TY, 0), [(TR + 0.98, TZ - 0.12), (TR + 1.02, TZ + 0.12), (TR + 0.45, TZ + 1.6)], 10,
          cap0=False, cap1=False)
    for f in (0.32, 0.6):
        r = (TR + 0.95) * (1 - f) + 0.35 * f
        lathe('dach_listwy', (TX, TY, 0), [(r + 0.06, TZ - 0.1 + 10.1 * f - 0.15), (r + 0.06, TZ - 0.1 + 10.1 * f + 0.15)], 10,
              cap0=False, cap1=False)
    beam('metal', (TX, TY, TZ + 10.4), (TX, TY, TZ + 12.4), 0.1, 0.1, skip=('z0',))
    sphere('zloto', (TX, TY, TZ + 11.2), 0.32, 1)
    # left wall (party wall side, plain) and back
    with frame(wall_frame((-X, 0), (-1, 0))):
        plank('belki', -Y, F2 + 0.4, Y + J, F2 + 0.4, 0.42)
        plank('belki', -Y, EAV - 0.25, Y + J, EAV - 0.25, 0.42)
        window(0.0, F2 + 1.9, 1.8, 2.6, lit=False, mull=False)
        hw = (2 * Y + J) / 2
        with frame(Matrix.Translation((J / 2, 0, 0))):
            face2d('tynk', [(-hw, EAV), (hw, EAV), (0.0, RID - 0.6)], 0.0)
            window(0.0, EAV + 1.5, 1.4, 2.0, lit=True, mull=False, fw=0.22)
    with frame(wall_frame((0, Y), (0, 1))):
        window(1.0, 2.6, 1.8, 2.8, lit=False, frame_m='kamien_obr', mull=False)
        bx('drzwi', -5.0, -2.6, 0.0, 0.2, 0.0, 4.6, skip=('y0', 'z0'))
        plank('belki', -X - J, F2 + 0.4, X, F2 + 0.4, 0.42)
        window(-3.5, F2 + 1.9, 1.8, 2.6, lit=True, mull=False)
        window(3.0, F2 + 1.9, 1.8, 2.6, lit=False, mull=False)
    # main roof: ridge along x (eaves to the front street), gable to the side street
    roof_gable('dach', 'dach_listwy', -X - 0.9, X + J + 1.1, -Y - J - 1.2, Y + 1.2, EAV - 0.7, RID, thick=0.55, sag=0.2,
               courses=6, axis='x')
    for ye in (-Y - J - 1.0, Y + 1.0):
        beam('belki', (X + J + 0.9, ye, EAV - 0.45), (X + J + 0.9, -J / 2, RID + 0.2), 0.5, 0.4, up=(1, 0, 0))
    # dormer on the front slope (lit)
    dx, dw = -3.2, 2.0
    slope = (RID - (EAV - 0.7)) / (Y + J + 1.2 - J / 2)
    yfront = -Y - J + 0.3
    zfl = EAV - 0.7 + slope * (yfront - (-Y - J - 1.2)) - 0.3
    bx('tynk', dx - dw, dx + dw, yfront, yfront + 3.0, zfl, zfl + 3.4, skip=('z0', 'z1', 'y1'))
    with frame(wall_frame((dx, yfront), (0, -1))):
        window(0.0, zfl + 0.6, 1.5, 2.2, lit=True, fw=0.25, mull=True)
    dz = zfl + 3.4
    for s in (-1, 1):
        roof_plate('dach', Vector((dx + s * (dw + 0.6), yfront - 0.5, dz - 0.4)), Vector((dx, yfront - 0.5, dz + 2.0)),
                   Vector((0, 4.1, 0)), 0.3)
    with frame(wall_frame((0, yfront), (0, -1))):
        face2d('tynk', [(dx - dw, dz), (dx + dw, dz), (dx, dz + 1.9)], 0.0)
    # chimney
    cx, cy = -4.0, 3.0
    zb = EAV - 0.7 + (RID - EAV + 0.7) * (1 - abs(cy + J / 2) / (Y + 0.6 + 1.1)) - 2.0
    bx('kamien', cx - 0.8, cx + 0.8, cy - 0.8, cy + 0.8, zb, RID + 2.6, skip=('z0', 'z1'))
    bx('kamien_obr', cx - 1.05, cx + 1.05, cy - 1.05, cy + 1.05, RID + 2.6, RID + 3.0, skip=())
    cyl('kamien_obr', (cx, cy, RID + 3.4), 0.3, 0.8, 6, caps=False)
    return dict(w=2 * X, d=2 * Y, h=RID)


# ================================================================================================ v3 CORNER
def nar_v3():
    """v1 corner house reworked after the critic: the corbelled turret becomes a full-height round corner tower
    (idea from v2, but round arches only, no pinnacles) with a big round-arched door at its foot (3.2 x 5.6),
    rusticated stone bands, red tiled cone; red tile main roof (ordinary house); big quoins; grime bands."""
    HOUSE[0] = 'nar'
    X, Y = 7.0, 7.0
    G = F2 = 7.5
    EAV = 13.5
    J = 0.4                    # jetty of the upper floor on both streets
    RID = 23.5
    TX, TY, TR = 5.2, -5.2, 3.2
    TT = 18.0                  # tower wall top (cone base)
    D = math.radians
    # where the tower meets the ground walls (x = X, y = -Y) and the jettied upper walls (x = X + J, y = -Y - J)
    g1 = math.acos((X - TX) / TR)
    ga0, ga1 = -math.pi / 2 - g1, g1
    xg = TX + TR * math.cos(ga0)                     # = -(TY + TR sin ga1) by symmetry
    u1 = math.acos((X + J - TX) / TR)
    xu = TX - TR * math.sin(u1)
    # ground floor tower: three faces each side + one wide flat face for the door (centred on -45 deg)
    ga = [ga0 + (D(-81) - ga0) * k / 3 for k in range(4)] + [D(-9) + (ga1 - D(-9)) * k / 3 for k in range(4)]
    # upper tower: 20 deg faces, one centred on -45 deg; ends tucked inside the upper walls
    ua = [D(-155 + 20 * k) for k in range(12)]
    # ---- ground floor (stone) with plinth and cornice; the corner is cut where the tower stands (chord face left out)
    zprism('kamien_obr', [(-X - 0.3, -Y - 0.3), (xg, -Y - 0.3), (X + 0.3, -xg), (X + 0.3, Y + 0.3), (-X - 0.3, Y + 0.3)],
           -1.5, 0.8, skip_edges=(1,))
    zprism('kamien', [(-X, -Y), (xg, -Y), (X, -xg), (X, Y), (-X, Y)], 0.8, G, top=False, skip_edges=(1,))
    rc = TR + 0.25
    xc = TX - math.sqrt(rc ** 2 - (Y + 0.4 + TY) ** 2)
    zprism('kamien_obr', [(-X - 0.2, -Y - 0.4), (xc, -Y - 0.4), (X + 0.4, -xc), (X + 0.4, Y + 0.2), (-X - 0.2, Y + 0.2)],
           G - 0.45, G + 0.05, bottom=True, skip_edges=(1,))
    # ---- tower: plinth, rusticated stone ground floor, cornice
    lathe_angles('kamien_obr', (TX, TY, 0), [(TR + 0.3, -1.5), (TR + 0.3, 0.82), (TR, 0.82)], ga)
    lathe_angles('kamien', (TX, TY, 0), [(TR, 0.82), (TR, G - 0.45)], ga)
    for z0, z1 in ((1.7, 2.55), (3.45, 4.3), (5.2, 6.05)):
        for part in (ga[:4], ga[4:]):
            lathe_angles('kamien_obr', (TX, TY, 0), [(TR, z0), (TR + 0.14, z0 + 0.06), (TR + 0.14, z1 - 0.06), (TR, z1)],
                         part)
    lathe_angles('kamien_obr', (TX, TY, 0), [(2.45, G - 0.45), (rc, G - 0.45), (rc, G + 0.05), (TR - 0.08, G + 0.05)], ga)
    # door in the flat face: 3.2 x 5.6 round arch, stone ring with a keystone, two steps
    dflat = TR * math.cos(D(36))
    td = D(-45)
    with frame(wall_frame((TX + dflat * math.cos(td), TY + dflat * math.sin(td)), (math.cos(td), math.sin(td)))):
        dw, z0, zs = 3.2, 0.8, 0.8 + 5.6 - 1.6
        door_planks(0.0, dw, z0, zs, 'round', o=0.0, n=5)
        inner = arch_round(0.0, dw, zs, 6, 0.0, bottom=z0)
        outer = arch_round(0.0, dw, zs, 6, 0.38, bottom=z0 + 0.38)
        ring2d('kamien_obr', outer, inner, -0.55, 0.36, closed=False)
        wb('kamien_obr', -0.36, 0.36, zs + dw / 2 - 0.1, G - 0.45, -0.2, 0.52, skip=('y0',))     # keystone
        for s_ in (-1, 1):   # impost blocks
            a0, a1 = sorted((s_ * (dw / 2 - 0.05), s_ * (dw / 2 + 0.6)))
            wb('kamien_obr', a0, a1, zs - 0.3, zs, -0.3, 0.5, skip=('y0',))
        wb('kamien_obr', -2.2, 2.2, -0.4, 0.4, -0.3, 1.15, skip=('y0',))
        wb('kamien_obr', -1.95, 1.95, 0.4, 0.8, -0.3, 0.6, skip=('y0',))
    for t in ((ga[2] + ga[3]) / 2, (ga[4] + ga[5]) / 2):
        r = TR * math.cos((ga[3] - ga[2]) / 2)
        with frame(wall_frame((TX + r * math.cos(t), TY + r * math.sin(t)), (math.cos(t), math.sin(t)))):
            wall_lantern(0.0, 4.3)
    # ---- tower upper floor (plaster, timber rings and posts) and the free part above the eave (full ring)
    lathe_angles('tynk', (TX, TY, 0), [(TR, G + 0.05), (TR, EAV)], ua)
    lathe('tynk', (TX, TY, 0), [(TR, EAV), (TR, TT)], 18, cap0=False, cap1=False, a0=ua[0])
    for z in (F2 + 0.35,):
        lathe_angles('belki', (TX, TY, 0), [(TR - 0.01, z - 0.2), (TR + 0.15, z - 0.2), (TR + 0.15, z + 0.2),
                                            (TR - 0.01, z + 0.2)], ua)
    for z in (TT - 0.25,):
        lathe('belki', (TX, TY, 0), [(TR - 0.01, z - 0.2), (TR + 0.15, z - 0.2), (TR + 0.15, z + 0.2), (TR - 0.01, z + 0.2)],
              18, cap0=False, cap1=False, a0=ua[0])
    rf = TR * math.cos(D(10))

    def tface(deg, inset=0.03):
        t = D(deg)
        return wall_frame((TX + (rf - inset) * math.cos(t), TY + (rf - inset) * math.sin(t)), (math.cos(t), math.sin(t)))
    for deg, lit in ((-85, True), (-45, True), (-5, False)):
        with frame(tface(deg)):
            window(0.0, F2 + 1.3, 1.0, 2.6, lit=lit, mull=True, fw=0.2, depth=0.25)
            grime(-1.0, 1.0, EAV - 0.1, 0.5, down=True)
    for deg in (-95, -75, -55, -35, -15, 5):
        b = D(deg)
        q = Vector((TX + (TR + 0.02) * math.cos(b), TY + (TR + 0.02) * math.sin(b), 0))
        beam('belki', (q.x, q.y, F2 + 0.55), (q.x, q.y, EAV - 0.1), 0.3, 0.22, up=(math.cos(b), math.sin(b), 0),
             skip=('y0', 'z0', 'z1'))
    for deg, lit in ((-85, False), (-45, True)):
        with frame(tface(deg)):
            window(0.0, EAV + 1.1, 0.95, 1.9, lit=lit, kind='round', mull=False, fw=0.2, depth=0.25)
    # cone: corbel ring, red tile cone with courses, finial
    CS = 14
    lathe('dachowka', (TX, TY, 0), [(TR + 0.95, TT - 0.1), (TR + 0.5, TT + 1.1), (0.3, TT + 10.2), (0.0, TT + 10.7)], CS,
          cap0=True, cap1=False)
    for f in (0.0, 0.33, 0.62):
        zf = TT + 1.1 + 9.1 * f
        r = (TR + 0.5) * (1 - f) + 0.3 * f
        lathe('dachowka_l', (TX, TY, 0), [(r + 0.06, zf - 0.14), (r + 0.06, zf + 0.16)], CS, cap0=False, cap1=False)
    lathe('dachowka_l', (TX, TY, 0), [(TR + 0.97, TT - 0.12), (TR + 1.0, TT + 0.1), (TR + 0.6, TT + 0.95)], CS,
          cap0=False, cap1=False)
    beam('metal', (TX, TY, TT + 10.4), (TX, TY, TT + 12.4), 0.1, 0.1, skip=('z0',))
    sphere('zloto', (TX, TY, TT + 11.2), 0.32, 1)

    # ---- upper floor (plaster, jettied on both streets), corner cut by the tower
    zprism('tynk', [(-X, -Y - J), (xu, -Y - J), (X + J, -xu), (X + J, Y), (-X, Y)], F2, EAV, top=False, bottom=True,
           skip_edges=(1,))
    xx = -X + 0.6
    while xx < xu - 0.6:
        bx('belki', xx - 0.2, xx + 0.2, -Y - J - 0.05, -Y - 0.2, F2 + 0.05, F2 + 0.4, skip=('y1',))
        xx += 1.7
    yy = Y - 0.6
    while yy > -xu + 0.6:
        bx('belki', X + 0.2, X + J + 0.05, yy - 0.2, yy + 0.2, F2 + 0.05, F2 + 0.4, skip=('y0',))
        yy -= 1.8

    # front wall (street 1)
    with frame(wall_frame((0, -Y), (0, -1))):
        quoins('kamien_obr', -X, 0.8, G - 0.45, -1, h=0.95, w0=1.8, w1=1.05, d=0.26)
        window(-4.4, 2.6, 2.0, 3.2, lit=True, frame_m='kamien_obr', fw=0.32, bars=True, mull=False)
        window(-0.4, 2.6, 2.0, 3.2, lit=False, frame_m='kamien_obr', fw=0.32, bars=True, mull=False)
        grime(-X, xg, 0.8, 0.9)
    with frame(wall_frame((0, -Y - J), (0, -1))):
        zb, zt = F2, EAV
        plank('belki', -X, zb + 0.6, xu, zb + 0.6, 0.42)
        plank('belki', -X, zt - 0.25, xu, zt - 0.25, 0.42)
        grime(-X, xu, zt - 0.46, 0.55, down=True)
        for aa in (-X + 0.25, -2.4, 1.6):
            plank('belki', aa + jit(), zb + 0.8, aa + jit(), zt - 0.45, 0.42, ends=False)
        plank('belki', -X + 0.5, zb + 0.8, -X + 1.9, zt - 0.45, 0.34, ends=False)
        plank('belki', -2.2, zb + 0.8, -0.7, zb + 2.3, 0.3, ends=False)
        window(-4.5, F2 + 1.9, 2.0, 2.8, lit=True, shutters=True, flowers=True)
        window(-0.1, F2 + 1.9, 2.0, 2.8, lit=False, shutters=True)
    # side wall (street 2, +x); in this frame a = y
    with frame(wall_frame((X, 0), (1, 0))):
        quoins('kamien_obr', Y, 0.8, G - 0.45, 1, h=0.95, w0=1.8, w1=1.05, d=0.26)
        window(-0.4, 2.6, 2.0, 3.2, lit=False, frame_m='kamien_obr', fw=0.32, bars=True, mull=False)
        window(3.6, 2.6, 2.0, 3.2, lit=True, frame_m='kamien_obr', fw=0.32, bars=True, mull=False)
        grime(-xg, Y, 0.8, 0.9)
    with frame(wall_frame((X + J, 0), (1, 0))):
        zb, zt = F2, EAV
        plank('belki', -xu, zb + 0.6, Y, zb + 0.6, 0.42)
        plank('belki', -xu, zt - 0.25, Y, zt - 0.25, 0.42)
        grime(-xu, Y, zt - 0.46, 0.55, down=True)
        for aa in (-xu + 0.25, 2.95, Y - 0.25):
            plank('belki', aa + jit(), zb + 0.8, aa + jit(), zt - 0.45, 0.42, ends=False)
        window(0.1, F2 + 1.9, 2.0, 2.8, lit=True, shutters=True)
        window(5.0, F2 + 1.9, 2.0, 2.8, lit=True, flowers=True)
        # gable (side street): timber triangle + window, no post on the axis
        hw = (2 * Y + J) / 2
        with frame(Matrix.Translation((-J / 2, 0, 0))):
            face2d('tynk', [(-hw, EAV), (hw, EAV), (0.0, RID - 0.6)], 0.0)
            plank('belki', -hw + 0.4, EAV + 0.3, 0, RID - 0.9, 0.4, ends=False)
            plank('belki', hw - 0.4, EAV + 0.3, 0, RID - 0.9, 0.4, ends=False)
            plank('belki', -4.4, EAV + 3.6, 4.4, EAV + 3.6, 0.4)
            grime(-4.4, 4.4, EAV + 3.39, 0.45, down=True)
            plank('belki', -2.0, EAV, -2.0, EAV + 3.6, 0.36, ends=False)
            plank('belki', 2.0, EAV, 2.0, EAV + 3.6, 0.36, ends=False)
            window(0.0, EAV + 0.9, 1.6, 2.3, lit=True, mull=False, fw=0.25)
            window(0.0, EAV + 5.0, 1.0, 1.6, lit=False, kind='round', mull=False, fw=0.22)
    # left wall (party wall side, plain) and back
    with frame(wall_frame((-X, 0), (-1, 0))):
        plank('belki', -Y, F2 + 0.4, Y + J, F2 + 0.4, 0.42)
        plank('belki', -Y, EAV - 0.25, Y + J, EAV - 0.25, 0.42)
        window(0.0, F2 + 1.9, 1.8, 2.6, lit=False, mull=False)
        hw = (2 * Y + J) / 2
        with frame(Matrix.Translation((J / 2, 0, 0))):
            face2d('tynk', [(-hw, EAV), (hw, EAV), (0.0, RID - 0.6)], 0.0)
            window(0.0, EAV + 1.5, 1.4, 2.0, lit=True, mull=False, fw=0.22)
    with frame(wall_frame((0, Y), (0, 1))):
        window(1.0, 2.6, 1.8, 2.8, lit=False, frame_m='kamien_obr', mull=False)
        bx('drzwi', -5.0, -2.6, 0.0, 0.2, 0.8, 5.4, skip=('y0', 'z0'))
        plank('belki', -X, F2 + 0.4, X + J, F2 + 0.4, 0.42)
        window(-3.5, F2 + 1.9, 1.8, 2.6, lit=True, mull=False)
        window(3.0, F2 + 1.9, 1.8, 2.6, lit=False, mull=False)
    # main roof: red tile, ridge along x (eaves to the front street), gable to the side street
    roof_gable('dachowka', 'dachowka_l', -X - 0.9, X + J + 1.1, -Y - J - 1.2, Y + 1.2, EAV - 0.7, RID, thick=0.55,
               sag=0.2, courses=5, axis='x')
    for ye in (-Y - J - 1.0, Y + 1.0):
        beam('belki', (X + J + 0.9, ye, EAV - 0.45), (X + J + 0.9, -J / 2, RID + 0.2), 0.5, 0.4, up=(1, 0, 0))
    # dormer on the front slope (lit), round-headed window with a mullion
    dx, dw = -3.4, 2.0
    slope = (RID - (EAV - 0.7)) / (Y + J + 1.2 - J / 2)
    yfront = -Y - J + 0.3
    zfl = EAV - 0.7 + slope * (yfront - (-Y - J - 1.2)) - 0.3
    bx('tynk', dx - dw, dx + dw, yfront, yfront + 3.0, zfl, zfl + 3.4, skip=('z0', 'z1', 'y1'))
    with frame(wall_frame((dx, yfront), (0, -1))):
        window(0.0, zfl + 0.6, 1.5, 2.2, lit=True, fw=0.25, mull=True)
    dz = zfl + 3.4
    for s in (-1, 1):
        roof_plate('dachowka', Vector((dx + s * (dw + 0.6), yfront - 0.5, dz - 0.4)), Vector((dx, yfront - 0.5, dz + 2.0)),
                   Vector((0, 4.1, 0)), 0.3)
    with frame(wall_frame((0, yfront), (0, -1))):
        face2d('tynk', [(dx - dw, dz), (dx + dw, dz), (dx, dz + 1.9)], 0.0)
    # chimney
    cx, cy = -4.4, 3.0
    zb = EAV - 0.7 + (RID - EAV + 0.7) * (1 - abs(cy + J / 2) / (Y + 0.6 + 1.1)) - 2.0
    bx('kamien', cx - 0.8, cx + 0.8, cy - 0.8, cy + 0.8, zb, RID + 2.6, skip=('z0', 'z1'))
    bx('kamien_obr', cx - 1.05, cx + 1.05, cy - 1.05, cy + 1.05, RID + 2.6, RID + 3.0, skip=())
    cyl('kamien_obr', (cx, cy, RID + 3.4), 0.3, 0.8, 6, caps=False)
    return dict(w=2 * X, d=2 * Y, h=TT + 12.4)


# ================================================================================================ v2 PATRICIAN
def ship_shield(cx, z0, s=1.0):
    """Merchant shield with a cog (ship) on the current wall frame: gold rim, blue-grey field, gold hull and sail."""
    # sh goes down the left side, across, up the right: counter clockwise
    field = [(cx + x * s, z0 + z * s) for x, z in [(-1.05, 2.45), (-1.05, 1.0), (-0.6, 0.35), (0.0, 0.0), (0.6, 0.35),
                                                    (1.05, 1.0), (1.05, 2.45)]]
    rim = [(cx + (x - cx) * 1.13, z0 + (z - z0) * 1.06 - 0.08 * s) for x, z in field]
    prism2d('zloto', rim, 0.0, 0.16)
    prism2d('okiennice', field, 0.16, 0.24)
    o0, o1 = 0.24, 0.34
    S = lambda x, z: (cx + x * s, z0 + z * s)
    prism2d('zloto', [S(-0.55, 0.62), S(0.55, 0.62), S(0.75, 0.95), S(-0.75, 0.95)], o0, o1)                  # hull
    prism2d('zloto', [S(-0.05, 0.95), S(0.05, 0.95), S(0.05, 2.25), S(-0.05, 2.25)], o0, o1)                  # mast
    prism2d('zloto', [S(-0.5, 1.15), S(0.5, 1.15), S(0.42, 2.0), S(-0.42, 2.0)], o0 + 0.03, o1 + 0.03)          # sail
    prism2d('okiennice', [S(-0.5, 1.5), S(0.5, 1.5), S(0.47, 1.62), S(-0.47, 1.62)], o1 + 0.03, o1 + 0.06)     # band
    prism2d('zloto', [S(0.05, 2.25), S(0.45, 2.12), S(0.05, 2.0)], o0, o1)                                    # pennant


def lesene(m, a, z0, z1, w=0.6, d=0.4):
    wb(m, a - w / 2, a + w / 2, z0, z1, 0.0, d, skip=('y0', 'z1'))


def pat_v2():
    HOUSE[0] = 'pat'
    X, YF, YB = 8.0, -10.0, 10.0
    G, F2, F3, EAV = 8.0, 8.0, 14.0, 20.0
    RID = 31.0
    # plinth, brick body, stone string course, brick band, eave cornice
    bx('kamien_obr', -X - 0.3, X + 0.3, YF - 0.3, YB + 0.3, -1.5, 1.0, skip=('z0',))
    bx('cegla', -X, X, YF, YB, 1.0, EAV, skip=('z0', 'z1'))
    bx('kamien_obr', -X - 0.2, X + 0.2, YF - 0.5, YB + 0.2, G - 0.1, G + 0.4, skip=())
    bx('cegla_ciemna', -X - 0.1, X + 0.1, YF - 0.45, YB + 0.1, F3 - 0.3, F3 + 0.1, skip=())
    bx('kamien_obr', -X - 0.3, X + 0.3, YF - 0.3, YB + 0.3, EAV - 0.4, EAV, skip=())
    bays = (-6.4, -3.2, 0.0, 3.2, 6.4)
    steps = [(X, 25.4), (4.8, 30.2), (1.6, 34.8)]
    # ---------------- FRONT
    with frame(wall_frame((0, YF), (0, -1))):
        # corner quoins of light stone on the ground floor
        quoins('kamien_obr', -X, 1.0, G - 0.1, -1)
        # pointed portal with two stepped stone orders
        pw, zs = 3.2, 4.3
        inner = arch_pointed(0.0, pw, zs, 3, 0.0, bottom=1.0)
        o1_ = arch_pointed(0.0, pw, zs, 3, 0.45, bottom=1.0 + 0.45)
        o2_ = arch_pointed(0.0, pw, zs, 3, 1.0, bottom=1.0 + 1.0)
        ring2d('kamien_obr', o1_, inner, 0.0, 0.35, closed=False)
        ring2d('kamien_obr', o2_, o1_, 0.0, 0.6, inner_sides=False, closed=False)
        door_planks(0.0, pw, 1.0, zs, 'pointed', o=0.0, n=4)
        wb('kamien_obr', -2.8, 2.8, 0.0, 1.0, 0.0, 1.5, skip=('y0',))
        wall_lantern(-3.1, 4.2)
        wall_lantern(3.1, 4.2)
        window(-5.8, 2.6, 1.8, 4.0, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.3, bars=True, mull=False)
        window(5.8, 2.6, 1.8, 4.0, lit=False, kind='pointed', frame_m='kamien_obr', fw=0.3, bars=True, mull=False)
        # upper floors: lesenes in bays, pointed windows, dark brick spandrels between floors
        for a in (-X + 0.3, -4.8, -1.6, 1.6, 4.8):
            top = max(t for A, t in steps if abs(a) <= A + 0.31)
            lesene('cegla', a, G + 0.4, top + 0.4 if abs(abs(a) - X + 0.3) > 0.01 else 25.4)
        for i, a in enumerate(bays):
            if a > 6:
                continue          # the corner oriel takes this bay
            if a == 0.0:
                if True:
                    prism2d('kamien_obr', arch_pointed(0.0, 2.4, F2 + 3.6, 2, 0.25, bottom=F2 + 0.8), 0.0, 0.12)
                ship_shield(0.0, F2 + 1.4, 1.0)
            else:
                window(a, F2 + 1.4, 1.7, 3.8, lit=(i in (0, 3)), kind='pointed', frame_m='kamien_obr', fw=0.22,
                       mull=True, depth=0.25)
            window(a, F3 + 1.0, 1.7, 3.8, lit=(i in (1, 2)), kind='pointed', frame_m='kamien_obr', fw=0.22, mull=True,
                   depth=0.25)
            face2d('cegla_ciemna', rect(a - 1.0, a + 1.0, F2 + 5.6, F3 + 0.7), 0.03)
        # stepped gable with pinnacles, white pointed blind niches and loft windows
        stepped_gable('cegla', steps, EAV, -0.6, 0.0, 'kamien_obr', 'cegla', skip_pins=((0, 1),))
        for a, top, lit in ((-6.4, 24.2, False), (6.4, 24.2, False), (-3.2, 29.0, True), (3.2, 29.0, False),
                            (0.0, 33.4, True)):
            w = 1.9
            zs_ = top - w * 0.866
            face2d('tynk', arch_pointed(a, w, zs_, 2, 0.0, bottom=EAV + 0.8), 0.03)
            if top > 25:
                window(a, EAV + 1.6 if a != 0 else EAV + 2.4, 1.0, 2.2, lit=lit, kind='pointed', frame_m='kamien_obr',
                       fw=0.15, mull=False, depth=0.15)
        window(0.0, 29.6, 0.9, 1.9, lit=False, kind='pointed', frame_m='kamien_obr', fw=0.15, mull=False, depth=0.15)
    # corner oriel (front-right), corbelled, with a pointed slate roof
    OX, OY, OR = X, YF, 2.1
    a0, a1 = math.pi, math.pi * 2.5
    lathe_arc('kamien_obr', (OX, OY, 0), [(0.3, 5.4), (1.0, 6.2), (1.6, 7.0), (OR + 0.2, 8.0), (OR + 0.2, 8.6)], a0, a1, 6)
    lathe_arc('cegla', (OX, OY, 0), [(OR, 8.6), (OR, EAV - 0.4)], a0, a1, 6)
    lathe_arc('kamien_obr', (OX, OY, 0), [(OR, F3 - 0.3), (OR + 0.15, F3 - 0.3), (OR + 0.15, F3 + 0.1), (OR, F3 + 0.1)],
              a0, a1, 6)
    lathe_arc('kamien_obr', (OX, OY, 0), [(OR, EAV - 0.4), (OR + 0.35, EAV - 0.4), (OR + 0.35, EAV), (OR, EAV)], a0, a1, 6)
    lathe('dach', (OX, OY, 0), [(OR + 0.5, EAV - 0.05), (0.0, EAV + 7.2)], 8, cap0=True, cap1=False, a0=math.pi / 8)
    beam('metal', (OX, OY, EAV + 7.0), (OX, OY, EAV + 8.6), 0.09, 0.09, skip=('z0',))
    sphere('zloto', (OX, OY, EAV + 7.7), 0.28, 1)
    for k, lit in ((1, True), (2, True), (3, False), (4, True)):
        t = a0 + (a1 - a0) * (k + 0.5) / 6
        rr = OR * math.cos(math.pi / 8) - 0.05
        with frame(wall_frame((OX + rr * math.cos(t), OY + rr * math.sin(t)), (math.cos(t), math.sin(t)))):
            window(0.0, F2 + 1.4, 0.95, 3.0, lit=lit, kind='pointed', frame_m='kamien_obr', fw=0.15, mull=False,
                   depth=0.18)
            window(0.0, F3 + 1.2, 0.95, 3.0, lit=not lit, kind='pointed', frame_m='kamien_obr', fw=0.15, mull=False,
                   depth=0.18)
    # ---------------- SIDES
    for s in (-1, 1):
        with frame(wall_frame((s * X, 0), (s, 0))):
            ys = (-6.5, -2.0, 2.5, 7.0)
            for i, a in enumerate(ys):
                if s > 0 and a < -5.0:
                    continue
                if s < 0 and i % 2 == 1:
                    continue          # party-wall side: half the windows
                if s > 0 or i % 2 == 0:
                    window(a, 2.6, 1.6, 3.6, lit=(s > 0 and i == 1), kind='pointed', frame_m='kamien_obr', fw=0.25,
                           mull=False, bars=False)
                window(a, F2 + 1.4, 1.6, 3.6, lit=((i + (s > 0)) % 2 == 0), kind='pointed', frame_m='kamien_obr',
                       fw=0.22, mull=True, depth=0.22, shutters=False)
                window(a, F3 + 1.0, 1.6, 3.6, lit=((i + (s < 0)) % 2 == 0), kind='pointed', frame_m='kamien_obr',
                       fw=0.22, mull=True, depth=0.22)
    # back: plain brick gable, few windows
    with frame(wall_frame((0, YB), (0, 1))):
        bx('drzwi', 2.0, 4.4, 0.0, 0.2, 1.0, 5.6, skip=('y0', 'z0'))
        for z in (F2 + 1.4, F3 + 1.0):
            window(-4.0, z, 1.6, 3.4, lit=(z > 15), kind='pointed', frame_m='kamien_obr', fw=0.2, mull=False)
            window(3.2, z, 1.6, 3.4, lit=(z < 15), kind='pointed', frame_m='kamien_obr', fw=0.2, mull=False)
        prism2d('cegla', [(-X, EAV), (X, EAV), (0.0, RID - 0.2)], -0.01, 0.0)
        window(0.0, EAV + 3.0, 1.2, 2.6, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.18, mull=False)
    # steep slate roof behind the stepped gable
    roof_gable('dach', 'dach_listwy', -X - 0.9, X + 0.9, YF + 0.2, YB + 0.9, EAV - 0.6, RID, thick=0.55, sag=0.2,
               courses=7)
    # tall brick chimneys
    for (cx, cy, top) in ((-4.4, 5.0, RID + 1.8), (4.6, 1.0, RID)):
        zb = EAV + (RID - EAV) * (1 - abs(cx) / (X + 0.9)) - 2.0
        bx('cegla', cx - 0.9, cx + 0.9, cy - 0.9, cy + 0.9, zb, top, skip=('z0', 'z1'))
        bx('kamien_obr', cx - 1.15, cx + 1.15, cy - 1.15, cy + 1.15, top, top + 0.45, skip=())
        bx('cegla_ciemna', cx - 0.65, cx + 0.65, cy - 0.65, cy + 0.65, top + 0.45, top + 1.2, skip=('z0',))
        bx('dach_listwy', cx - 0.85, cx + 0.85, cy - 0.85, cy + 0.85, top + 1.2, top + 1.4, skip=())
    return dict(w=2 * X, d=YB - YF, h=steps[-1][1] + 3.3)


# ================================================================================================ v2 CORNER
def nar_v2():
    HOUSE[0] = 'nar'
    X, Y = 7.0, 7.0
    G, F2, EAV = 7.0, 7.0, 13.0
    RID = 22.0
    TX, TY, TR = 5.0, -5.0, 3.0
    ta0, ta1 = math.radians(-143), math.radians(53)     # 9 faces of 21.8 deg; -45 deg (door) is a face centre
    TS = 9
    bx('kamien_obr', -X - 0.3, X + 0.3, -Y - 0.3, Y + 0.3, -1.5, 0.8, skip=('z0',))
    bx('cegla', -X, X, -Y, Y, 0.8, EAV, skip=('z0', 'z1'))
    bx('kamien_obr', -X - 0.2, X + 0.2, -Y - 0.2, Y + 0.2, G - 0.2, G + 0.25, skip=())
    bx('kamien_obr', -X - 0.25, X + 0.25, -Y - 0.25, Y + 0.25, EAV - 0.35, EAV, skip=())
    # round corner tower, full height, door at its foot
    lathe_arc('kamien_obr', (TX, TY, 0), [(TR + 0.3, -1.5), (TR + 0.3, 0.8), (TR, 1.2)], ta0, ta1, TS)
    lathe_arc('cegla', (TX, TY, 0), [(TR, 1.2), (TR, G - 0.2)], ta0, ta1, TS)
    lathe_arc('kamien_obr', (TX, TY, 0), [(TR, G - 0.2), (TR + 0.2, G - 0.2), (TR + 0.2, G + 0.25), (TR, G + 0.25)],
              ta0, ta1, TS)
    lathe_arc('cegla', (TX, TY, 0), [(TR, G + 0.25), (TR, 15.0)], ta0, ta1, TS)
    TT = 16.4
    lathe('cegla_ciemna', (TX, TY, 0), [(TR, 15.0), (TR + 0.4, 15.4), (TR + 0.4, TT)], 12, cap0=False, cap1=False)
    lathe('dachowka', (TX, TY, 0), [(TR + 0.75, TT - 0.15), (0.0, TT + 10.5)], 12, cap0=True, cap1=False)
    for f in (0.0, 0.3, 0.58):
        r = (TR + 0.75) * (1 - f)
        lathe('dachowka_l', (TX, TY, 0), [(r + 0.05, TT - 0.15 + 10.5 * f - 0.12), (r + 0.05, TT - 0.15 + 10.5 * f + 0.18)],
              12, cap0=False, cap1=False)
    beam('metal', (TX, TY, TT + 10.2), (TX, TY, TT + 12.2), 0.1, 0.1, skip=('z0',))
    sphere('zloto', (TX, TY, TT + 11.0), 0.32, 1)
    td = math.radians(-45)

    def tframe(t, inset=0.06):
        r = TR * math.cos((ta1 - ta0) / TS / 2) - inset
        return wall_frame((TX + r * math.cos(t), TY + r * math.sin(t)), (math.cos(t), math.sin(t)))
    with frame(tframe(td)):
        inner = arch_pointed(0.0, 2.4, 3.6, 3, 0.0, bottom=0.8)
        outer = arch_pointed(0.0, 2.4, 3.6, 3, 0.5, bottom=0.8 + 0.5)
        ring2d('kamien_obr', outer, inner, 0.0, 0.45, closed=False)
        door_planks(0.0, 2.4, 0.8, 3.6, 'pointed', o=0.0, n=3)
        wb('kamien_obr', -2.0, 2.0, 0.3, 0.8, 0.0, 1.0, skip=('y0',))
        window(0.0, F2 + 1.4, 1.2, 3.2, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.2, mull=True, depth=0.22)
    seg = (ta1 - ta0) / TS
    for t, lit in ((td - 2 * seg, False), (td + 2 * seg, True)):
        with frame(tframe(t)):
            window(0.0, F2 + 1.4, 1.2, 3.2, lit=lit, kind='pointed', frame_m='kamien_obr', fw=0.2, mull=True, depth=0.22)
            window(0.0, 2.6, 1.0, 2.6, lit=not lit, kind='pointed', frame_m='kamien_obr', fw=0.2, mull=False, depth=0.22)
    for t in (td - seg, td + seg):
        with frame(tframe(t, 0.0)):
            wall_lantern(0.0, 3.8)
    # front wall
    with frame(wall_frame((0, -Y), (0, -1))):
        quoins('kamien_obr', -X, 0.8, G - 0.2, -1)
        window(-4.6, 2.4, 1.8, 3.4, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.28, bars=True, mull=False)
        window(-0.8, 2.4, 1.8, 3.4, lit=False, kind='pointed', frame_m='kamien_obr', fw=0.28, bars=True, mull=False)
        window(-4.6, F2 + 1.3, 1.7, 3.6, lit=False, kind='pointed', frame_m='kamien_obr', fw=0.22, shutters=True,
               depth=0.22)
        window(-0.8, F2 + 1.3, 1.7, 3.6, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.22, shutters=True,
               depth=0.22)
    # side wall (+x) with a stepped gable
    with frame(wall_frame((X, 0), (1, 0))):
        quoins('kamien_obr', Y, 0.8, G - 0.2, 1)
        window(1.2, 2.4, 1.8, 3.4, lit=False, kind='pointed', frame_m='kamien_obr', fw=0.28, bars=True, mull=False)
        window(4.6, 2.4, 1.8, 3.4, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.28, bars=True, mull=False)
        window(1.2, F2 + 1.3, 1.7, 3.6, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.22, shutters=True,
               depth=0.22)
        window(4.6, F2 + 1.3, 1.7, 3.6, lit=False, kind='pointed', frame_m='kamien_obr', fw=0.22, shutters=True,
               depth=0.22)
        steps = [(Y, 17.8), (4.2, 21.6), (1.4, 25.0)]
        stepped_gable('cegla', steps, EAV, -0.6, 0.0, 'kamien_obr', 'cegla', skip_pins=((0, -1),))
        for a, top, lit in ((-2.8, 20.4, False), (2.8, 20.4, False), (5.6, 16.6, False), (0.0, 23.8, True)):
            w = 1.6 if abs(a) < 5 else 1.2
            face2d('tynk', arch_pointed(a, w, top - w * 0.866, 2, 0.0, bottom=EAV + 0.8), 0.03)
        window(0.0, EAV + 2.2, 1.1, 2.6, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.15, mull=False, depth=0.15)
    # left gable (plain) and back
    with frame(wall_frame((-X, 0), (-1, 0))):
        window(0.0, F2 + 1.3, 1.6, 3.4, lit=False, kind='pointed', frame_m='kamien_obr', fw=0.2, mull=False)
        prism2d('cegla', [(-Y, EAV), (Y, EAV), (0.0, RID - 0.2)], -0.01, 0.0)
        window(0.0, EAV + 2.0, 1.2, 2.4, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.18, mull=False)
    with frame(wall_frame((0, Y), (0, 1))):
        bx('drzwi', -5.0, -2.6, 0.0, 0.2, 0.8, 5.2, skip=('y0', 'z0'))
        window(1.5, 2.4, 1.6, 3.2, lit=False, kind='pointed', frame_m='kamien_obr', fw=0.2, mull=False)
        window(-3.8, F2 + 1.3, 1.6, 3.4, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.2, mull=False)
        window(2.6, F2 + 1.3, 1.6, 3.4, lit=False, kind='pointed', frame_m='kamien_obr', fw=0.2, mull=False)
    # red tile roof, ridge along x, eaves to the street; dormer on the front slope
    roof_gable('dachowka', 'dachowka_l', -X - 0.9, X - 0.3, -Y - 1.1, Y + 1.1, EAV - 0.6, RID, thick=0.5, sag=0.2,
               courses=6, axis='x')
    dx, dw = -3.0, 1.8
    slope = (RID - EAV + 0.6) / (Y + 1.1)
    yfront = -Y + 0.4
    zfl = EAV - 0.6 + slope * (yfront + Y + 1.1) - 0.5
    bx('cegla', dx - dw, dx + dw, yfront, yfront + 2.6, zfl, zfl + 3.2, skip=('z0', 'z1', 'y1'))
    with frame(wall_frame((dx, yfront), (0, -1))):
        window(0.0, zfl + 0.5, 1.3, 2.4, lit=True, kind='pointed', frame_m='kamien_obr', fw=0.18, mull=False)
    dz = zfl + 3.2
    for s in (-1, 1):
        roof_plate('dachowka', Vector((dx + s * (dw + 0.5), yfront - 0.4, dz - 0.4)), Vector((dx, yfront - 0.4, dz + 1.9)),
                   Vector((0, 3.4, 0)), 0.3)
    with frame(wall_frame((0, yfront), (0, -1))):
        face2d('cegla', [(dx - dw, dz), (dx + dw, dz), (dx, dz + 1.8)], 0.0)
    cx, cy = -4.2, 3.4
    zb = EAV - 0.6 + (RID - EAV + 0.6) * (1 - abs(cy) / (Y + 1.1)) - 2.0
    bx('cegla', cx - 0.8, cx + 0.8, cy - 0.8, cy + 0.8, zb, RID + 2.6, skip=('z0', 'z1'))
    bx('kamien_obr', cx - 1.05, cx + 1.05, cy - 1.05, cy + 1.05, RID + 2.6, RID + 3.0, skip=())
    bx('cegla_ciemna', cx - 0.55, cx + 0.55, cy - 0.55, cy + 0.55, RID + 3.0, RID + 3.7, skip=('z0',))
    return dict(w=2 * X, d=2 * Y, h=TT + 12.2)


BUILD = {'v1': (pat_v1, nar_v1), 'v2': (pat_v2, nar_v2), 'v3': (pat_v1, nar_v3), 'v4': (pat_v1, nar_v3)}


# ================================================================================================ run
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)
INFO = {}
for fn in BUILD[VER]:
    INFO[fn.__name__[:3]] = fn()


def make_obj(name, m, vf, col, parent):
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
    ob.parent = parent
    return ob


PARENTS, ALL, STATS = {}, [], {}
for h in ('pat', 'nar'):
    e = bpy.data.objects.new(PARENT[h], None)
    e.empty_display_size = 2
    e.location = OFFSET[h]
    col_exp.objects.link(e)
    PARENTS[h] = e
    ALL.append(e)
for (h, m), vf in sorted(GEO.items()):
    ob = make_obj('%s_%s__%s' % (h, m, RBX[m]), m, vf, col_exp, PARENTS[h])
    ALL.append(ob)
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    st = STATS.setdefault(h, dict(tris=0, meshes=0, per={}))
    st['tris'] += n
    st['meshes'] += 1
    st['per'][m] = n
bpy.context.view_layer.update()
for h, st in STATS.items():
    mins = Vector((1e9, 1e9, 1e9))
    maxs = -mins
    for ob in PARENTS[h].children:
        for v in ob.data.vertices:
            mins = Vector(map(min, mins, v.co))
            maxs = Vector(map(max, maxs, v.co))
    st['bbox'] = (tuple(round(c, 2) for c in mins), tuple(round(c, 2) for c in maxs))
    print('HOUSE', PARENT[h], 'tris', st['tris'], 'meshes', st['meshes'], 'bbox', st['bbox'])
    print('   ', ', '.join('%s %d' % kv for kv in sorted(st['per'].items(), key=lambda kv: -kv[1])))

if EXPORT:
    for o in bpy.data.objects:
        o.select_set(o in ALL)
    out = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT', export_extras=False)
    print('GLB', out, os.path.getsize(out))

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
    sc.cycles.volume_bounces = 0
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = float(arg('--expo', '0.35'))

    if DEBUG:   # back faces in red
        for mm in MATS.values():
            nt = mm.node_tree
            geo = nt.nodes.new('ShaderNodeNewGeometry')
            mix = nt.nodes.new('ShaderNodeMixShader')
            em = nt.nodes.new('ShaderNodeEmission')
            em.inputs['Color'].default_value = (1, 0, 0, 1)
            out_ = nt.nodes['Material Output']
            bsdf = nt.nodes['Principled BSDF']
            nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
            nt.links.new(bsdf.outputs[0], mix.inputs[1])
            nt.links.new(em.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], out_.inputs['Surface'])

    def flat_mat(name, hexc, rough=0.95):
        mm = bpy.data.materials.new(name)
        mm.use_nodes = True
        p = mm.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
        p.inputs['Roughness'].default_value = rough
        return mm

    def mesh_from_bm(bm, mm, name='r'):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mm)
        ob = bpy.data.objects.new(name, me)
        col_ren.objects.link(ob)
        return ob

    def ground_h(x, y):
        if y < 14:
            return 0.0
        return 3.0 * min(1.0, (y - 14) / 30) + 0.8 * noise.noise(Vector((x * 0.05, y * 0.05, 0.5)))

    # ground: cobbled street + square in front, grass rising behind
    bm = bmesh.new()
    S_, N_ = 3.0, 90
    grid = {}
    for i in range(N_ + 1):
        for j in range(N_ + 1):
            x, y = (i - N_ / 2) * S_, (j - N_ / 2) * S_ + 30
            grid[i, j] = bm.verts.new((x, y, ground_h(x, y) - 0.02))
    for i in range(N_):
        for j in range(N_):
            bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    tm = bpy.data.materials.new('ground')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.95
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 0.55
    vor.feature = 'DISTANCE_TO_EDGE'
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    cob = nt.nodes.new('ShaderNodeValToRGB')
    cob.color_ramp.elements[0].position = 0.0
    cob.color_ramp.elements[0].color = (*srgb('#4E4C49'), 1)
    cob.color_ramp.elements[1].position = 0.12
    cob.color_ramp.elements[1].color = (*srgb('#7E7B76'), 1)
    nt.links.new(vor.outputs['Distance'], cob.inputs['Fac'])
    st = nt.nodes.new('ShaderNodeMath')
    st.operation = 'LESS_THAN'
    st.inputs[1].default_value = 14.0
    nt.links.new(sep.outputs['Y'], st.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(st.outputs[0], mix.inputs['Factor'])
    mix.inputs[6].default_value = (*srgb('#4A6A3C'), 1)
    nt.links.new(cob.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    mesh_from_bm(bm, tm, 'ground')

    # stand-in neighbour houses behind (silhouettes with lit windows) + pines + peaks
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#3A2E2B', 0.85)
    nb_win = MATS['okna']

    def nbox(mm, c, s):
        bm = bmesh.new()
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(s), verts=r['verts'])
        bmesh.ops.translate(bm, vec=Vector(c), verts=r['verts'])
        mesh_from_bm(bm, mm, 'nb')

    def neighbour(x, y, w, d, h):
        z = ground_h(x, y)
        nbox(nb_wall, (x, y, z + h / 2 - 1), (w, d, h))
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in ((x - w / 2 - 1, y - d / 2, z + h - 1), (x + w / 2 + 1, y - d / 2, z + h - 1),
                                       (x + w / 2 + 1, y + d / 2, z + h - 1), (x - w / 2 - 1, y + d / 2, z + h - 1),
                                       (x, y - d / 2, z + h - 1 + w * 0.7), (x, y + d / 2, z + h - 1 + w * 0.7))]
        for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
            bm.faces.new([v[i] for i in f])
        mesh_from_bm(bm, nb_roof, 'nbr')
        for k in range(int(w / 4)):
            if rng.random() < 0.6:
                nbox(nb_win, (x - w / 2 + 2.5 + k * 4, y - d / 2 - 0.05, z + h * 0.6), (1.4, 0.2, 2.0))

    for (x, y, w, d, h) in ((-62, 52, 14, 14, 16), (-32, 60, 12, 12, 14), (0, 58, 16, 12, 18), (30, 60, 14, 12, 15),
                            (60, 50, 12, 14, 17), (-60, 2, 14, 16, 15), (60, 2, 12, 16, 16)):
        neighbour(x, y, w, d, h)
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(60):
        x, y = rng.uniform(-130, 130), rng.uniform(55, 160)
        bm = bmesh.new()
        h = rng.uniform(14, 24)
        z = ground_h(x, y) - 0.5
        for k in range(3):
            ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05,
                                        depth=h * 0.42)
            bmesh.ops.translate(bm, vec=Vector((x, y, z + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh_from_bm(bm, rng.choice(pine_m), 'pine')
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(9):
        a = math.radians(-80 + k * 20 + rng.uniform(-6, 6))
        dd = rng.uniform(420, 560)
        x, y = dd * math.sin(a), dd * math.cos(a)
        h = rng.uniform(260, 400)
        for (mm, r0, dz, cap, hh) in ((peak_m, h * 0.8, h / 2 - 30, False, h), (snow_m, h * 0.26, h - 30 - h * 0.15, True, h * 0.3)):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(bm, vec=Vector((x, y, dz)), verts=bm.verts)
            mesh_from_bm(bm, mm, 'peak')
    # street lanterns (render only, light the street like the game's lamp posts)
    for (x, y) in ((-25.0, -15.0), (25.0, -15.0)):
        bm = bmesh.new()
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.18, radius2=0.18, depth=8.0)
        bmesh.ops.translate(bm, vec=Vector((x, y, 4.0)), verts=r['verts'])
        mesh_from_bm(bm, MATS['metal'], 'post')
        nbox(MATS['okna'], (x, y, 8.3), (0.7, 0.7, 0.9))
        ld = bpy.data.lights.new('sl', 'POINT')
        ld.energy = 900
        ld.color = (1.0, 0.73, 0.43)
        ld.shadow_soft_size = 0.4
        lo = bpy.data.objects.new('sl', ld)
        col_ren.objects.link(lo)
        lo.location = (x, y, 8.3)

    def light(kind, energy, color, rot):
        ld = bpy.data.lights.new('L', kind)
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(4)
        ob = bpy.data.objects.new('L', ld)
        col_ren.objects.link(ob)
        ob.rotation_euler = rot
        return ob

    light('SUN', 1.6, (1.0, 0.667, 0.47), (math.radians(78), 0, math.radians(-50)))
    light('SUN', 0.8, (0.55, 0.62, 0.85), (math.radians(40), 0, math.radians(150)))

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
    rampw.color_ramp.elements[0].color = (*srgb('#6A6E86'), 1)
    rampw.color_ramp.elements[1].position = 0.45
    rampw.color_ramp.elements[1].color = (*srgb('#1A2236'), 1)
    el = rampw.color_ramp.elements.new(0.1)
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
        '1': dict(loc=(15.0, -46.0, 6.0), target=(-0.5, 0.0, 15.5), lens=22),      # 3/4 front, player eye
        '2': dict(loc=(50.0, 22.0, 12.0), target=(4.0, -2.0, 14.0), lens=24),      # side street / back
        '3': dict(loc=(36.0, -48.0, 40.0), target=(0.0, -2.0, 10.0), lens=26),     # game camera from above
        'f': dict(loc=(26.0, -18.0, 9.0), target=(18.5, -10.0, 9.0), lens=35),
        'e': dict(loc=(30.0, -24.0, 10.0), target=(14.0, -8.0, 12.0), lens=30),    # detail: corner turret
        'd': dict(loc=(-6.0, -30.0, 6.0), target=(-12.5, -10.0, 8.0), lens=30),    # detail: patrician portal
        'g': dict(loc=(-10.0, -36.0, 24.0), target=(-12.5, -11.0, 26.0), lens=35),  # detail: patrician front gable
        't': dict(loc=(30.0, -30.0, 5.0), target=(17.5, -17.5, 8.0), lens=28),     # detail: corner tower door
    }
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, '%s_%s%s.png' % (VER, s, '_dbg' if DEBUG else ''))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
