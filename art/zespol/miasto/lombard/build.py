"""Lombard / skup lupow (miasto.lombard): the house of Skupiec Bertold, the city's loot buyer.

"I'll buy anything that glitters; sell it back if you change your mind." Two variants from one script:

A "Krzywa Kamienica": a narrow, tall half-timbered merchant house whose two jettied upper floors and steep gable
   lean over the street (sheared frame, sagging ridge). A side stair climbs to a covered porch-landing at the door
   (Bertold stands there). The shop window is a medieval drop-shutter stall: the lower shutter folds down into a
   display shelf crammed with old helmets, a shield, candlesticks, a chest, a stuffed owl, a rolled rug; the upper
   shutter props up as an awning. A wrought-iron bracket on the corner carries the pawnbroker's three golden balls
   above a board with brass scales; a hoist beam at the gable apex lowers a netted crate.
B "Stara Strażnica": a converted round stone watchtower (battered plinth, slit windows widened into shuttered
   windows, corbelled timber hoarding under a tall conical slate roof). A big round bow window full of treasures
   bulges from the ground floor, a timber balcony above the door is hung with rugs, pots, lanterns and a birdcage,
   and a giant pair of brass scales hangs from the balcony beam as the shop sign.

Inside both (walk-in, door open): counter with brass scales and a ledger, shelves of trinkets, a locked iron cage of
valuables (chest of coins, crown, goblets), rugs, an armour stand, one cosy hanging lamp.

1 Blender unit = 1 stud, Z up, front (street) faces -Y; GLB exported Y up (Blender (x, y, z) -> GLB (x, z, -y)).
Origin: house centre at street level (z = 0). Export: one mesh per (group, material): `lomb_<mat>__<RobloxMaterial>`
(walls, ground floor, interior, porch, props), `dach_<mat>__<RobloxMaterial>` (roof, ceiling, every wall part above
the ground-floor ceiling: the game hides them when the player is inside). Render-only helpers are not exported.

A3 = A2 (the one in the game) with windows without a cross (two upright mullions) and no gable hoist
(R26: a rope and a load on a single arm read as a gallows), single braces instead of the X of beams; beams and the gables' plaster no longer inside
out.

    python3 art/zespol/miasto/lombard/build.py --variant A3 [--render 1,2,3] [--samples 32] [--pct 100] [--no-glb]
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


VAR = arg('--variant', 'A').upper()
RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '32'))
VERSION = 'v' + VAR
EXPORT = '--no-glb' not in argv

A3 = VAR == 'A3'                 # A2 + windows without a cross, no hanging rope
A2 = A3 or VAR == 'A2'           # A + critic fixes (front stair, lower house, fuller shop)
rng = random.Random(7310 if VAR.startswith('A') else 7311)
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


# STYL C palette (docs/wyglad/STYL.md) + loot colours (gold / brass small, the brightest warm accents after windows)
mat('tynk', 'Plaster', '#CFC7B6', 0.92)
mat('tynk_stary', 'Plaster', '#B8AF9D', 0.95)
mat('tynk_wn', 'Plaster', '#ADA595', 0.94)
mat('belki', 'Wood', '#3B2A1F', 0.82)
mat('belki_ciemne', 'Wood', '#2A1E16', 0.86)
mat('drewno', 'Wood', '#5C4433', 0.85)
mat('drewno_jasne', 'Wood', '#7E6450', 0.85)
mat('deski', 'WoodPlanks', '#5C4433', 0.88)
mat('deski_jasne', 'WoodPlanks', '#6E5440', 0.88)
mat('deski_ciemne', 'WoodPlanks', '#46352A', 0.9)
mat('dach', 'Slate', '#343B47', 0.85)
mat('dach_listwy', 'Slate', '#252A33', 0.88)
mat('dach_drugi', 'Slate', '#4B3A35', 0.88)
mat('kamien', 'Slate', '#8E8C88', 0.88)
mat('kamien_ciemny', 'Slate', '#5E5C59', 0.9)
mat('kamien_jasny', 'Slate', '#A7A49D', 0.86)
mat('zaprawa', 'Slate', '#4A4845', 0.95)
mat('bruk', 'Cobblestone', '#7E7B76', 0.9)
mat('bruk_ciemny', 'Cobblestone', '#66635F', 0.92)
mat('drzwi', 'WoodPlanks', '#2E2017', 0.88)
mat('okiennice', 'WoodPlanks', '#2F4652', 0.85)
mat('metal', 'SmoothPlastic', '#1E1E22', 0.45, 0.8)
mat('zelazo', 'Metal', '#2C2D33', 0.5, 0.75)
mat('zloto', 'SmoothPlastic', '#C9A050', 0.3, 1.0)
mat('mosiadz', 'SmoothPlastic', '#B08A45', 0.35, 0.9)
mat('miedz', 'Metal', '#8A5A3C', 0.4, 0.9)
mat('srebro', 'SmoothPlastic', '#C3CBD0', 0.35, 0.8)
mat('tkanina', 'Fabric', '#1E2A44', 0.98)
mat('dywan_cz', 'Fabric', '#7A3A30', 0.98)
mat('dywan_zl', 'Fabric', '#9A7A40', 0.98)
mat('dywan_nieb', 'Fabric', '#2F4652', 0.98)
mat('dywan_br', 'Fabric', '#4B3A35', 0.98)
mat('plotno', 'Fabric', '#A89A7C', 0.98)
mat('plotno_ciemne', 'Fabric', '#8F8672', 0.98)
mat('lina', 'Fabric', '#7A6A52', 0.95)
mat('pioro', 'SmoothPlastic', '#6B5A48', 0.9)
mat('pioro_jasne', 'SmoothPlastic', '#B7A88C', 0.9)
mat('oczy', 'SmoothPlastic', '#D9A040', 0.4)
mat('wosk', 'SmoothPlastic', '#E6DCC6', 0.6)
mat('ksiega', 'Fabric', '#5A3A24', 0.8)
mat('klejnot_cz', 'SmoothPlastic', '#A83A34', 0.2)
mat('klejnot_nieb', 'SmoothPlastic', '#3F6FB0', 0.2)
mat('kwiaty_cz', 'SmoothPlastic', '#B5524A', 0.85)
mat('kwiaty_zl', 'SmoothPlastic', '#D9B44A', 0.85)
mat('ziola', 'SmoothPlastic', '#3F6136', 0.9)
mat('mech', 'Grass', '#4A5E34', 0.95)
mat('sadza', 'Slate', '#1E1C1B', 1.0)
mat('cegla', 'Brick', '#4B3A35', 0.9)
mat('szyba_ciemna', 'Glass', '#1E2433', 0.12)
mat('szyba', 'Glass', '#9DB4BC', 0.08, 0.0, None, 0.0, 0.3)
mat('okna', 'Neon', '#FFB35C', 0.4, 0, '#FFA94A', 3.2)
mat('ogien', 'Neon', '#FFC070', 0.4, 0, '#FFB050', 4.0)

# ------------------------------------------------------------------------------------------------ accumulators
GEO = {}
CTX = [Matrix()]
GRP = ['lomb']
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


def box(m, loc, size, rot=(0, 0, 0), bottom=True):
    """Box centred at loc."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm, recalc=bottom)


def bx(m, x0, x1, y0, y1, z0, z1, top=True, bottom=False):
    """Axis-aligned box by extents (no bottom face by default: stands on something)."""
    if x1 - x0 < 1e-3 or y1 - y0 < 1e-3 or z1 - z0 < 1e-3:
        return
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    if top:
        f.append([4, 5, 6, 7])
    if bottom:
        f.append([3, 2, 1, 0])
    put(m, v, f)


def beam(m, p0, p1, w, d=None, up=(0, 0, 1)):
    """Box from p0 to p1; w across (perpendicular to `up`), d along `up`."""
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
    if A3:      # the frame above is left-handed: every beam of A2 came out inside out (black in the game)
        s = -s
    R = Matrix((s, n, t)).transposed().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((w, d if d else w, L)), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ R, verts=bm.verts)
    put_bm(m, bm, recalc=False)


def cyl(m, loc, r1, depth, segs=8, r2=None, rot=(0, 0, 0), caps=True):
    """Cylinder / cone centred at loc (depth along local z)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r1,
                          radius2=r1 if r2 is None else max(r2, 0.0), depth=depth)
    if r2 is not None and r2 <= 1e-4:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def tube(m, p0, p1, r, segs=5, caps=True):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    if d.length < 1e-4:
        return
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=d.length)
    R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ R, verts=bm.verts)
    put_bm(m, bm)


def sphere(m, loc, r, sub=1, scale=(1, 1, 1), rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bmesh.ops.transform(bm, matrix=xform(loc, rot, scale), verts=bm.verts)
    put_bm(m, bm)


def lathe(m, loc, prof, segs=8, cap0=True, cap1=True, a0=0.0, rot=None):
    """prof: [(r, z)] bottom to top, revolved around the local z axis at loc."""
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
    bmesh.ops.transform(bm, matrix=xform(loc, rot or (0, 0, 0)), verts=bm.verts)
    put_bm(m, bm)


def quad(m, pts):
    put(m, pts, [[0, 1, 2, 3]])


def tri(m, pts):
    put(m, pts, [[0, 1, 2]])


def prism(m, pts2d, depth, loc, rot=(0, 0, 0)):
    """2D polygon (x, z) extruded along y by depth, centred, then placed."""
    bm = bmesh.new()
    fr = [bm.verts.new((x, -depth / 2, z)) for x, z in pts2d]
    bk = [bm.verts.new((x, depth / 2, z)) for x, z in pts2d]
    bm.faces.new(fr)
    bm.faces.new(bk[::-1])
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fr[i], fr[j], bk[j], bk[i]))
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(m, bm)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def jit(s=0.06):
    return rng.uniform(-s, s)


# ------------------------------------------------------------------------------------------------ wall helper
class Wall:
    """A planar wall: point at a (along u), z, d (outward along o) -> world."""

    def __init__(self, p, u, o):
        self.p, self.u, self.o = Vector((*p, 0)), Vector((*u, 0)), Vector((*o, 0))

    def pt(self, a, z, d=0.0):
        return self.p + self.u * a + self.o * d + Vector((0, 0, z))

    def slab(self, m, a0, a1, z0, z1, d0, d1):
        """Box in wall coordinates."""
        c = self.pt((a0 + a1) / 2, (z0 + z1) / 2, (d0 + d1) / 2)
        M = Matrix(((self.u.x * (a1 - a0), self.o.x * (d1 - d0), 0, c.x),
                    (self.u.y * (a1 - a0), self.o.y * (d1 - d0), 0, c.y),
                    (0, 0, z1 - z0, c.z), (0, 0, 0, 1)))
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        put_bm(m, bm)

    def face(self, m, a0, a1, z0, z1, d=0.0, out=True):
        q = [self.pt(a0, z0, d), self.pt(a1, z0, d), self.pt(a1, z1, d), self.pt(a0, z1, d)]
        n = (q[1] - q[0]).cross(q[3] - q[0])
        quad(m, q if (n.dot(self.o) > 0) == out else q[::-1])

    def beam(self, m, a0, z0, a1, z1, w=0.42, d=0.3, off=0.0):
        beam(m, self.pt(a0, z0, off), self.pt(a1, z1, off), w, d, up=tuple(self.o))


def cells(L0, L1, z0, z1, ops):
    """Rectangles of [L0,L1]x[z0,z1] not covered by openings (row bands, merged along a)."""
    zs = sorted(set([z0, z1] + [o['z0'] for o in ops if z0 < o['z0'] < z1] + [o['z1'] for o in ops if z0 < o['z1'] < z1]))
    out = []
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        iv = [(L0, L1)]
        for o in ops:
            if o['z0'] < zm < o['z1']:
                nxt = []
                for lo, hi in iv:
                    if o['a1'] <= lo or o['a0'] >= hi:
                        nxt.append((lo, hi))
                        continue
                    if o['a0'] > lo:
                        nxt.append((lo, o['a0']))
                    if o['a1'] < hi:
                        nxt.append((o['a1'], hi))
                iv = nxt
        out += [(lo, hi, za, zb) for lo, hi in iv if hi - lo > 1e-3]
    return out


def opening(a0, a1, z0, z1, kind='win', glow=True, shutters=True):
    return dict(a0=a0, a1=a1, z0=z0, z1=z1, kind=kind, glow=glow, shutters=shutters)


def window(W, o, outside_only=False, frame_m='belki', lattice=False):
    """Frame, cross, 4 panes (glow / dark), sill, open shutters. Panes sit 0.2 behind the outer face."""
    a0, a1, z0, z1 = o['a0'], o['a1'], o['z0'], o['z1']
    am, zm = (a0 + a1) / 2, (z0 + z1) / 2 + (z1 - z0) * 0.08
    fw = 0.28
    for (aa0, aa1, zz0, zz1) in ((a0 - fw, a0 + 0.06, z0, z1), (a1 - 0.06, a1 + fw, z0, z1),
                                 (a0 - fw, a1 + fw, z1 - 0.06, z1 + fw)):
        W.slab(frame_m, aa0, aa1, zz0, zz1, -0.35, 0.14)
    if A3:
        for k in (-1, 1) if a1 - a0 >= 1.5 else ():
            W.slab(frame_m, am + k * (a1 - a0) / 6 - 0.07, am + k * (a1 - a0) / 6 + 0.07, z0, z1, -0.32, -0.12)
    else:
        W.slab(frame_m, am - 0.08, am + 0.08, z0, z1, -0.32, -0.12)
        W.slab(frame_m, a0, a1, zm - 0.08, zm + 0.08, -0.32, -0.12)
    pm = 'okna' if o.get('glow') else 'szyba_ciemna'
    W.face(pm, a0, a1, z0, z1, -0.24)
    if lattice:   # diamond leading on the panes (thin dark bars)
        for k in range(1, 4):
            t = k / 4
            W.beam('metal', a0 + (a1 - a0) * t, z0, a0, z0 + (z1 - z0) * t, 0.05, 0.05, -0.2)
            W.beam('metal', a0 + (a1 - a0) * t, z1, a1, z1 - (z1 - z0) * (1 - t), 0.05, 0.05, -0.2)
    # sill
    W.slab('belki_ciemne', a0 - 0.45, a1 + 0.45, z0 - 0.32, z0 - 0.12, -0.1, 0.42)
    if o.get('shutters', True) and W.o.y < 0.3:     # back-facing windows go without shutters (budget)
        sw = (a1 - a0) / 2
        for sgn, aa in ((-1, a0 - fw), (1, a1 + fw)):
            ang = rng.uniform(0.15, 0.55) * sgn
            # an open shutter: board hinged at the frame edge, swung outwards
            p0 = W.pt(aa, z0 + 0.05, 0.16)
            dirv = (W.u * sgn * math.cos(ang) + W.o * abs(math.sin(ang))).normalized()
            p1 = p0 + dirv * sw
            bm_c = (p0 + p1) / 2 + Vector((0, 0, (z1 - z0 - 0.1) / 2))
            yaw = math.atan2(dirv.y, dirv.x)
            box('okiennice', bm_c, (sw, 0.12, z1 - z0 - 0.1), (0, 0, yaw))


# ------------------------------------------------------------------------------------------------ props (loot)
def helmet(x, y, z, s=1.0, yaw=0.0, m='zelazo'):
    """Old nasal helmet: dome + brim + nose guard (~50 tris)."""
    lathe(m, (x, y, z), [(0.55 * s, 0), (0.58 * s, 0.35 * s), (0.48 * s, 0.7 * s), (0.25 * s, 0.92 * s), (0.0, 1.0 * s)],
          7, cap0=False)
    lathe('mosiadz', (x, y, z), [(0.6 * s, 0.0), (0.6 * s, 0.12 * s)], 7, cap0=False, cap1=False)
    box('zelazo', (x - math.sin(yaw) * 0.58 * s, y - math.cos(yaw) * 0.58 * s, z - 0.12 * s), (0.12 * s, 0.08 * s, 0.6 * s),
        (0, 0, -yaw))


def horned_helm(x, y, z, s=1.0):
    helmet(x, y, z, s, m='miedz')
    for sx in (-1, 1):
        tube('wosk', (x + sx * 0.5 * s, y, z + 0.45 * s), (x + sx * 0.95 * s, y, z + 1.05 * s), 0.1 * s, 4)


def shield_round(c, normal, r=1.1, m='dywan_nieb', rim='zelazo'):
    """Round shield leaning / hanging, face along `normal`."""
    n = Vector(normal).normalized()
    rot = n.to_track_quat('Z', 'Y').to_euler()
    cyl(m, c, r, 0.14, 10, rot=tuple(rot))
    cyl(rim, Vector(c) + n * 0.04, r + 0.08, 0.08, 10, r2=r + 0.08, rot=tuple(rot), caps=False)
    sphere('mosiadz', Vector(c) + n * 0.12, r * 0.25, 0, (1, 1, 0.6), tuple(rot))


def shield_kite(c, yaw, h=2.4, m='dywan_cz'):
    pts = [(0, -h / 2), (h * 0.33, -h * 0.05), (h * 0.3, h * 0.42), (0, h / 2), (-h * 0.3, h * 0.42), (-h * 0.33, -h * 0.05)]
    prism(m, pts, 0.14, c, (0, 0, yaw))
    prism('dywan_zl', [(-0.08, -h * 0.4), (0.08, -h * 0.4), (0.08, h * 0.4), (-0.08, h * 0.4)], 0.18, c, (0, 0, yaw))


def candlestick(x, y, z, h=1.4, m='mosiadz', arms=False):
    lathe(m, (x, y, z), [(0.3, 0), (0.28, 0.1), (0.08, 0.2), (0.06, h * 0.8), (0.16, h * 0.85), (0.16, h * 0.9)], 6, cap0=False)
    cyl('wosk', (x, y, z + h * 0.9 + 0.22), 0.07, 0.44, 5)
    box('ogien', (x, y, z + h * 0.9 + 0.55), (0.1, 0.1, 0.18), (0, 0, 0.6))
    if arms:
        for sx in (-1, 1):
            tube(m, (x, y, z + h * 0.6), (x + sx * 0.45, y, z + h * 0.75), 0.04, 4)
            cyl(m, (x + sx * 0.45, y, z + h * 0.78), 0.12, 0.06, 6)
            cyl('wosk', (x + sx * 0.45, y, z + h * 0.78 + 0.2), 0.06, 0.36, 5)
            box('ogien', (x + sx * 0.45, y, z + h * 0.78 + 0.45), (0.09, 0.09, 0.15), (0, 0, 0.6))


def goblet(x, y, z, s=1.0, m='zloto'):
    lathe(m, (x, y, z), [(0.22 * s, 0), (0.05 * s, 0.1 * s), (0.05 * s, 0.35 * s), (0.2 * s, 0.45 * s),
                         (0.24 * s, 0.7 * s)], 6, cap0=False)


def crown(x, y, z, s=1.0):
    lathe('zloto', (x, y, z), [(0.35 * s, 0), (0.38 * s, 0.3 * s), (0.45 * s, 0.5 * s)], 6, cap0=True, cap1=False)
    for k in range(5):
        a = 2 * math.pi * k / 5
        cyl('zloto', (x + 0.42 * s * math.cos(a), y + 0.42 * s * math.sin(a), z + 0.68 * s), 0.08 * s, 0.32 * s, 4, r2=0.0)
    sphere('klejnot_cz', (x, y - 0.38 * s, z + 0.3 * s), 0.09 * s, 0)


def chest(x, y, z, w=1.8, d=1.1, h=1.0, yaw=0.0, open_=False, gold=False):
    M = xform((x, y, z), (0, 0, yaw))
    with frame(M):
        bx('drewno', -w / 2, w / 2, -d / 2, d / 2, 0, h * 0.62)
        for xx in (-w / 2 + 0.25, w / 2 - 0.25):
            bx('zelazo', xx - 0.08, xx + 0.08, -d / 2 - 0.04, d / 2 + 0.04, 0, h * 0.64)
        box('mosiadz', (0, -d / 2 - 0.05, h * 0.5), (0.25, 0.08, 0.3))
        lid = [(-d / 2, 0), (d / 2, 0), (d / 2 * 0.8, h * 0.25), (0, h * 0.38), (-d / 2 * 0.8, h * 0.25)]
        if open_:
            with frame(xform((0, d / 2, h * 0.62), (-1.9, 0, 0)) @ xform((0, -d / 2, 0))):
                prism('drewno', lid, w, (0, 0, 0), (0, 0, math.pi / 2))
            if gold:
                sphere('zloto', (0, 0, h * 0.6), 0.5, 1, (w * 0.9, d * 0.8, 0.35))
                for k in range(4):
                    cyl('zloto', (rng.uniform(-w / 3, w / 3), rng.uniform(-d / 4, d / 4), h * 0.72), 0.12, 0.04, 6,
                        rot=(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0))
        else:
            prism('drewno', lid, w, (0, 0, h * 0.62), (0, 0, math.pi / 2))
            for xx in (-w / 2 + 0.25, w / 2 - 0.25):
                prism('zelazo', [(-d / 2 - 0.03, 0), (d / 2 + 0.03, 0), (0, h * 0.4)], 0.17, (xx, 0, h * 0.62),
                      (0, 0, math.pi / 2))


def owl(x, y, z, s=1.0, yaw=0.0):
    """Stuffed owl on a turned wooden stand (~180 tris)."""
    M = xform((x, y, z), (0, 0, yaw), (s, s, s))
    with frame(M):
        lathe('drewno', (0, 0, 0), [(0.45, 0), (0.4, 0.15), (0.1, 0.25), (0.1, 0.55), (0.35, 0.6), (0.35, 0.7)], 6, cap0=False)
        tube('drewno_jasne', (-0.45, 0, 0.78), (0.45, 0, 0.78), 0.07, 5)
        sphere('pioro', (0, 0.05, 1.45), 0.5, 1, (0.85, 0.75, 1.25))
        sphere('pioro_jasne', (0, -0.18, 1.35), 0.38, 1, (0.85, 0.5, 1.15))
        sphere('pioro', (0, 0.0, 2.15), 0.42, 1, (1.0, 0.9, 0.85))
        for sx in (-1, 1):
            cyl('pioro_jasne', (sx * 0.17, -0.33, 2.17), 0.15, 0.06, 6, rot=(math.pi / 2, 0, 0))
            cyl('oczy', (sx * 0.17, -0.37, 2.17), 0.08, 0.04, 6, rot=(math.pi / 2, 0, 0))
            cyl('pioro', (sx * 0.27, 0.0, 2.55), 0.08, 0.3, 4, r2=0.0, rot=(0, sx * 0.35, 0))
            sphere('pioro', (sx * 0.4, 0.12, 1.45), 0.25, 0, (0.4, 0.8, 1.6))
        cyl('mosiadz', (0, -0.42, 2.02), 0.06, 0.18, 4, r2=0.0, rot=(math.pi, 0, 0))


def rug_roll(p0, p1, r=0.38, m='dywan_cz', band='dywan_zl'):
    tube(m, p0, p1, r, 8)
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    for t in (0.18, 0.82):
        c = p0 + (p1 - p0) * t
        tube(band, c - d * 0.08, c + d * 0.08, r + 0.03, 8)


def crate(x, y, z, s=(1.6, 1.6,1.4), yaw=0.0, m='drewno'):
    w, d, h = s
    with frame(xform((x, y, z), (0, 0, yaw))):
        bx(m, -w / 2, w / 2, -d / 2, d / 2, 0, h)
        for zz in (0.12, h - 0.12):
            bx('belki_ciemne', -w / 2 - 0.05, w / 2 + 0.05, -d / 2 - 0.05, d / 2 + 0.05, zz - 0.11, zz + 0.11, top=zz > 1)
        beam('belki_ciemne', (-w / 2 + 0.15, -d / 2 - 0.04, 0.2), (w / 2 - 0.15, -d / 2 - 0.04, h - 0.2), 0.16, 0.08,
             up=(0, -1, 0))


def sack(x, y, z, s=1.0, m='plotno'):
    sphere(m, (x, y, z + 0.55 * s), 0.7 * s, 1, (1.0, 0.85, 0.85), (0, 0, rng.uniform(0, 6)))
    cyl(m, (x, y, z + 1.25 * s), 0.25 * s, 0.4 * s, 5, r2=0.12 * s)
    cyl('lina', (x, y, z + 1.12 * s), 0.27 * s, 0.1 * s, 5)


def barrel(x, y, z, h=1.8, r=0.75, m='drewno'):
    lathe(m, (x, y, z), [(r * 0.85, 0), (r, h * 0.5), (r * 0.85, h)], 8, cap0=False)
    for t in (0.15, 0.85):
        lathe('zelazo', (x, y, z), [(r * (0.85 + 0.15 * math.sin(math.pi * t)) + 0.04, h * t - 0.07),
                                     (r * (0.85 + 0.15 * math.sin(math.pi * t)) + 0.04, h * t + 0.07)], 8, False, False)


def urn(x, y, z, s=1.0, m='miedz'):
    lathe(m, (x, y, z), [(0.25 * s, 0), (0.45 * s, 0.35 * s), (0.4 * s, 0.7 * s), (0.18 * s, 0.9 * s), (0.25 * s, 1.0 * s)],
          7, cap0=False)


def coins(x, y, z, r=0.5):
    cyl('zloto', (x, y, z + r * 0.3), r, r * 0.6, 7, r2=r * 0.35)


def book(x, y, z, yaw=0.0, open_=False):
    if open_:
        for sx in (-1, 1):
            box('wosk', (x + sx * 0.32 * math.cos(yaw), y + sx * 0.32 * math.sin(yaw), z + 0.1), (0.62, 0.85, 0.08),
                (0, sx * 0.12, yaw))
        box('ksiega', (x, y, z + 0.03), (1.35, 0.95, 0.06), (0, 0, yaw))
    else:
        box('ksiega', (x, y, z + 0.12), (0.7, 0.95, 0.24), (0, 0, yaw))


def scales(x, y, z, s=1.0, m='mosiadz', chains='metal'):
    """Balance scales: base, post, beam, two hanging pans (~170 tris at s=1)."""
    lathe(m, (x, y, z), [(0.5 * s, 0), (0.45 * s, 0.15 * s), (0.08 * s, 0.25 * s)], 7, cap0=False, cap1=False)
    cyl(m, (x, y, z + 0.95 * s), 0.06 * s, 1.5 * s, 5)
    sphere(m, (x, y, z + 1.75 * s), 0.12 * s, 0)
    beam(m, (x - 0.95 * s, y, z + 1.6 * s), (x + 0.95 * s, y, z + 1.6 * s), 0.1 * s, 0.1 * s)
    for sx, dz in ((-1, -0.12), (1, 0.12)):
        px = x + sx * 0.9 * s
        top = z + 1.6 * s
        pz = z + (0.55 + dz) * s
        for k in range(3):
            a = 2 * math.pi * k / 3
            tube(chains, (px, y, top), (px + 0.3 * s * math.cos(a), y + 0.3 * s * math.sin(a), pz + 0.1 * s), 0.02 * s, 3,
                 caps=False)
        lathe(m, (px, y, pz), [(0.08 * s, 0), (0.36 * s, 0.1 * s), (0.4 * s, 0.14 * s)], 7, cap0=True, cap1=False)


def hanging_lantern(x, y, z, drop=0.6, s=1.0):
    """Iron lantern on a short chain from (x, y, z); flame Neon. Returns the flame centre."""
    tube('metal', (x, y, z), (x, y, z - drop), 0.04, 4)
    zt = z - drop
    cyl('metal', (x, y, zt - 0.2 * s), 0.38 * s, 0.4 * s, 4, r2=0.06, rot=(0, 0, math.pi / 4))
    box('ogien', (x, y, zt - 0.75 * s), (0.42 * s, 0.42 * s, 0.6 * s))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        tube('metal', (x + 0.3 * s * math.cos(a), y + 0.3 * s * math.sin(a), zt - 0.4 * s),
             (x + 0.3 * s * math.cos(a), y + 0.3 * s * math.sin(a), zt - 1.1 * s), 0.04, 3, caps=False)
    box('metal', (x, y, zt - 1.13 * s), (0.6 * s, 0.6 * s, 0.1 * s))
    return Vector((x, y, zt - 0.75 * s))


def wall_lantern(W, a, z, s=1.0):
    """Lantern on an iron arm out of wall W at (a, z). Returns the flame centre."""
    p0 = W.pt(a, z + 0.6, 0.1)
    p1 = W.pt(a, z + 0.6, 1.2 * s)
    beam('metal', p0, p1, 0.12, 0.12)
    beam('metal', W.pt(a, z - 0.4, 0.1), W.pt(a, z + 0.6, 0.9 * s), 0.08, 0.08, up=tuple(W.u))
    return hanging_lantern(p1.x, p1.y, p1.z, 0.15, s)


def armour_stand(x, y, z, yaw=0.0):
    with frame(xform((x, y, z), (0, 0, yaw))):
        lathe('drewno', (0, 0, 0), [(0.6, 0), (0.6, 0.12)], 6, cap0=False)
        cyl('drewno', (0, 0, 2.0), 0.1, 3.8, 5)
        # breastplate (flat-front lathe squashed)
        lathe('srebro', (0, 0, 2.2), [(0.6, 0), (0.75, 0.6), (0.8, 1.2), (0.55, 1.55)], 8, cap0=False, cap1=True)
        for sx in (-1, 1):
            sphere('srebro', (sx * 0.85, 0, 3.6), 0.38, 1, (1.0, 0.9, 0.7))
        helmet(0, 0, 3.95, 0.9, m='srebro')
        box('tkanina', (0, 0.5, 2.6), (1.5, 0.08, 1.9), (0.1, 0, 0))


def cage(x0, x1, y0, y1, z, h, door_side='-y'):
    """Iron cage: corner posts, top/bottom rails, bars every ~0.4, a padlock on the front."""
    for (xx, yy) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        bx('zelazo', xx - 0.1, xx + 0.1, yy - 0.1, yy + 0.1, z, z + h)
    for zz in (z + 0.15, z + h - 0.1, z + h * 0.5):
        beam('zelazo', (x0, y0, zz), (x1, y0, zz), 0.12, 0.12)
        beam('zelazo', (x0, y0, zz), (x0, y1, zz), 0.12, 0.12)
        beam('zelazo', (x1, y0, zz), (x1, y1, zz), 0.12, 0.12)
    bx('zelazo', x0, x1, y0, y1, z + h - 0.06, z + h + 0.04)
    for (pa, pb) in (((x0, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        n = int(L / 0.42)
        for k in range(1, n):
            t = k / n
            xx, yy = pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t
            bx('zelazo', xx - 0.035, xx + 0.035, yy - 0.035, yy + 0.035, z + 0.15, z + h - 0.1, top=False)
    xm = (x0 + x1) / 2 + 0.4
    box('mosiadz', (xm, y0 - 0.14, z + h * 0.5 - 0.35), (0.38, 0.16, 0.42))
    cyl('mosiadz', (xm, y0 - 0.14, z + h * 0.5 - 0.05), 0.14, 0.1, 6, r2=0.14, rot=(math.pi / 2, 0, 0), caps=False)


def shelf_items(p0, p1, z, depth_dir, n=None):
    """Trinkets along a shelf from p0 to p1 (xy) at height z; items sit 0.35 in from the wall."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
    L = (p1 - p0).length
    n = n or max(1, int(L / 1.0))
    for k in range(n):
        t = (k + 0.5) / n + rng.uniform(-0.15, 0.15) / n
        c = p0 + (p1 - p0) * t + Vector((*depth_dir, 0)) * 0.35
        kind = rng.choice(('goblet', 'urn', 'box', 'jar', 'book', 'candle', 'goblet', 'coins'))
        if kind == 'goblet':
            goblet(c.x, c.y, z, rng.uniform(0.8, 1.2), rng.choice(('zloto', 'srebro', 'mosiadz')))
        elif kind == 'urn':
            urn(c.x, c.y, z, rng.uniform(0.6, 0.9), rng.choice(('miedz', 'mosiadz', 'cegla')))
        elif kind == 'box':
            box(rng.choice(('drewno', 'drewno_jasne', 'ksiega')), (c.x, c.y, z + 0.22), (0.6, 0.45, 0.44),
                (0, 0, rng.uniform(-0.3, 0.3)))
        elif kind == 'jar':
            lathe(rng.choice(('szyba_ciemna', 'miedz', 'cegla')), (c.x, c.y, z),
                  [(0.18, 0), (0.24, 0.3), (0.12, 0.55), (0.15, 0.65)], 6, cap0=False)
        elif kind == 'book':
            for j in range(rng.randint(2, 4)):
                box(rng.choice(('ksiega', 'dywan_cz', 'dywan_nieb', 'tkanina')), (c.x + j * 0.17 - 0.25, c.y, z + 0.4),
                    (0.15, 0.5, 0.8), (0, rng.uniform(-0.12, 0.12), 0))
        elif kind == 'candle':
            candlestick(c.x, c.y, z, 0.8, rng.choice(('mosiadz', 'srebro')))
        else:
            coins(c.x, c.y, z, 0.3)


def hanging_pot(x, y, z, drop, m='miedz'):
    tube('lina', (x, y, z), (x, y, z - drop), 0.03, 3, caps=False)
    lathe(m, (x, y, z - drop - 0.7), [(0.2, 0), (0.42, 0.25), (0.38, 0.55), (0.25, 0.7)], 7, cap0=True, cap1=False)


def birdcage(x, y, z, drop):
    tube('metal', (x, y, z), (x, y, z - drop), 0.03, 3, caps=False)
    zt = z - drop
    cyl('mosiadz', (x, y, zt - 0.25), 0.55, 0.5, 8, r2=0.05)
    for k in range(8):
        a = 2 * math.pi * k / 8
        tube('mosiadz', (x + 0.55 * math.cos(a), y + 0.55 * math.sin(a), zt - 0.5),
             (x + 0.55 * math.cos(a), y + 0.55 * math.sin(a), zt - 1.7), 0.025, 3, caps=False)
    cyl('mosiadz', (x, y, zt - 1.72), 0.6, 0.06, 8)


def hanging_rug(p_top, width, length, yaw, m='dywan_cz', fold=0.5):
    """A rug thrown over a rail: two slabs hanging down both sides of the rail."""
    x, y, z = p_top
    for side, L in ((-1, length), (1, length * fold)):
        c = (x - math.sin(yaw) * side * 0.12, y + math.cos(yaw) * side * 0.12, z - L / 2)
        box(m, c, (width, 0.08, L), (side * 0.06, 0, yaw))
    # tassel band
    c = (x - math.sin(yaw) * -0.14, y + math.cos(yaw) * -0.14, z - length + 0.25)
    box('dywan_zl', c, (width + 0.02, 0.1, 0.3), (0, 0, yaw))


def npc_marker(*a):
    pass


# ================================================================================================ BUILD A
LIGHTS = []        # (pos, render watts, colour, note)
WARM = (1.0, 0.73, 0.43)
NPC = None
DOOR_INFO = {}
FLOOR = 0.0
GROUND_TOP = 0.0


def plank_floor(x0, x1, y0, y1, z, along='y', w=0.9, clip=None):
    """Board floor: strips in 3 shades (top faces only) with a dark underlay showing as gaps."""
    quad('belki_ciemne', [(x0, y0, z - 0.03), (x1, y0, z - 0.03), (x1, y1, z - 0.03), (x0, y1, z - 0.03)])
    n = max(1, int(((x1 - x0) if along == 'y' else (y1 - y0)) / w))
    for k in range(n):
        m = ('deski', 'deski_jasne', 'deski_ciemne', 'deski')[rng.randrange(4)]
        if along == 'y':
            a0 = x0 + (x1 - x0) * k / n + 0.04
            a1 = x0 + (x1 - x0) * (k + 1) / n - 0.04
            b0, b1 = y0, y1
            if clip:
                b0, b1 = clip((a0 + a1) / 2, a1 - a0)
                if b1 <= b0:
                    continue
            quad(m, [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)])
        else:
            a0 = y0 + (y1 - y0) * k / n + 0.04
            a1 = y0 + (y1 - y0) * (k + 1) / n - 0.04
            quad(m, [(x0, a0, z), (x1, a0, z), (x1, a1, z), (x0, a1, z)])


def cobble_apron(x0, x1, y0, y1, z, size=2.2):
    """Cobbles (flat quads in 2 shades over a dark bed) in front of the house."""
    quad('zaprawa', [(x0, y0, z - 0.02), (x1, y0, z - 0.02), (x1, y1, z - 0.02), (x0, y1, z - 0.02)])
    ny, nx = int((y1 - y0) / size), int((x1 - x0) / size)
    for j in range(ny):
        off = (j % 2) * size / 2
        for i in range(nx + 1):
            a0 = x0 + i * size - off + 0.1
            a1 = a0 + size - 0.2
            a0, a1 = max(a0, x0 + 0.05), min(a1, x1 - 0.05)
            if a1 - a0 < 0.3:
                continue
            b0 = y0 + j * (y1 - y0) / ny + 0.1
            b1 = y0 + (j + 1) * (y1 - y0) / ny - 0.1
            quad('bruk' if rng.random() < 0.7 else 'bruk_ciemny', [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)])


def front_stair_A2(x0, x1, F, PY, DOOR):
    """A2: a wide straight stair from the street up to the porch, right in front of the door (risers 0.6)."""
    sx0, sx1 = DOOR[0] - 0.45, DOOR[1] + 0.45        # 4.6 wide, centred on the door
    n = int(round(F / 0.6))                          # 4 risers of 0.6 (the last one is the porch edge)
    run = 0.95
    for k in range(1, n):
        zt = F - 0.6 * k
        y0 = PY - run * k
        bx('kamien_ciemny', sx0, sx1, y0, PY, -1.0, zt - 0.12)
        bx('deski_ciemne', sx0 - 0.06, sx1 + 0.06, y0 - 0.06, y0 + run, zt - 0.12, zt)
        bx('kamien_jasny', sx0 + 0.15, sx1 - 0.15, y0 - 0.08, y0 + 0.02, zt - 0.5, zt - 0.14, top=False)
    yb = PY - run * (n - 1)
    # stone cheeks with a sloped wooden handrail each side, newel posts with brass knobs
    for sx, sgn in ((sx0, -1), (sx1, 1)):
        cx0, cx1 = (sx - 0.55, sx) if sgn < 0 else (sx, sx + 0.55)
        for k in range(1, n):
            bx('kamien', cx0, cx1, PY - run * k, PY - run * (k - 1), -1.0, F - 0.6 * k + 0.25)
        px = (cx0 + cx1) / 2
        bx('belki', px - 0.2, px + 0.2, yb - 0.1, yb + 0.3, F - 0.6 * (n - 1), F - 0.6 * (n - 1) + 3.2)
        sphere('mosiadz', (px, yb + 0.1, F - 0.6 * (n - 1) + 3.45), 0.28, 1)
        beam('belki', (px, yb + 0.1, F - 0.6 * (n - 1) + 3.0), (px, PY + 0.25, F + 3.0), 0.3, 0.25)
    return (sx0, sx1, yb, PY)


def build_A():
    global NPC, FLOOR
    F = 2.4                       # ground floor (3 risers of 0.8)
    FLOOR = F
    G1 = F + (9.5 if A2 else 10.0)    # ground-storey ceiling / first floor (12.4; A2 11.9)
    G2 = G1 + (7.0 if A2 else 7.6)    # second floor (20.0; A2 18.9)
    G3 = G2 + (2.2 if A2 else 7.0)    # wall plate (27.0; A2: knee wall under the roof, 21.1)
    DH = 7.4 if A2 else 8.0           # door height
    # storey outlines (x half width, y front, y back)
    S0 = (6.5, -7.0, 8.0)
    S1 = (7.2, -8.2, 8.4)
    S2 = (7.6, -9.3, 8.7)
    PORCH_Y = -10.4
    DOOR = (-4.15, -0.45) if A2 else (-4.4, -0.2)   # door a-range on the front wall (x), DH high
    SHOP = (1.0, 5.6, F + 1.7, F + 6.3)
    T = 0.8

    # ---------------------------------------------------------------- plinth, porch, stair, apron
    section('cokol, ganek, schody')
    x0, x1 = -S0[0], S0[0]
    # stone plinth under the house (ashlar faces in 3 shades over mortar)
    def ashlar(W, L0, L1, z0, z1, rows=3):
        W.slab('zaprawa', L0, L1, z0, z1, -0.9, -0.05)
        rh = (z1 - z0) / rows
        for r_ in range(rows):
            a = L0
            off = rng.uniform(0.3, 1.2) if r_ % 2 else 0.0
            first = True
            while a < L1 - 0.2:
                ln = rng.uniform(1.2, 2.2) if not first else rng.uniform(0.5, 1.4) + off
                first = False
                b = min(L1, a + ln)
                mm = rng.choice(('kamien', 'kamien', 'kamien_ciemny', 'kamien_jasny'))
                if r_ == 0 and rng.random() < 0.5:
                    mm = 'kamien_ciemny'
                za_, zb_ = z0 + r_ * rh + 0.06, z0 + (r_ + 1) * rh - 0.06
                W.face(mm, a + 0.06, b - 0.06, za_, zb_, 0.08)
                q_ = [W.pt(a + 0.06, zb_, -0.05), W.pt(b - 0.06, zb_, -0.05), W.pt(b - 0.06, zb_, 0.08), W.pt(a + 0.06, zb_, 0.08)]
                n_ = (q_[1] - q_[0]).cross(q_[3] - q_[0])
                quad(mm, q_ if n_.z > 0 else q_[::-1])
                a = b
    Wf0 = Wall((x0, S0[1]), (1, 0), (0, -1))
    Wb0 = Wall((x1, S0[2]), (-1, 0), (0, 1))
    Wl0 = Wall((x0, S0[2]), (0, -1), (-1, 0))
    Wr0 = Wall((x1, S0[1]), (0, 1), (1, 0))
    ashlar(Wb0, 0, 2 * S0[0], -1.0, F, 3)
    ashlar(Wl0, 0, S0[2] - S0[1], -1.0, F, 3)
    ashlar(Wr0, 0, S0[2] - S0[1], -1.0, F, 3)
    # porch: stone base under the whole front (the porch deck is wood), side stair on the left
    Wp = Wall((x0 - 0.3, PORCH_Y), (1, 0), (0, -1))
    ashlar(Wp, 0, 2 * S0[0] + 0.6, -1.0, F - 0.35, 2)
    Wpr = Wall((x1 + 0.3, PORCH_Y), (0, 1), (1, 0))
    ashlar(Wpr, 0, S0[1] - PORCH_Y, -1.0, F - 0.35, 2)
    bx('zaprawa', x0 - 0.3, x1 + 0.3, PORCH_Y, S0[1], -1.0, F - 0.35)
    # deck boards (along x) + a fascia beam
    plank_floor(x0 - 0.3, x1 + 0.3, PORCH_Y, S0[1] + 0.4, F, along='x', w=0.85)
    bx('belki', x0 - 0.4, x1 + 0.4, PORCH_Y - 0.12, PORCH_Y + 0.15, F - 0.5, F + 0.02)
    if A2:
        STAIR = front_stair_A2(x0, x1, F, PORCH_Y, DOOR)
        rail_z = F + 3.0
        # rails: left side of the porch, front-left up to the stair cheek, right side; the stall front stays open
        lx = STAIR[0] - 0.55
        for px in (x0 - 0.1, lx - 0.2):
            bx('belki', px - 0.2, px + 0.2, PORCH_Y + 0.05, PORCH_Y + 0.45, F, rail_z)
        beam('belki', (x0 - 0.1, PORCH_Y + 0.25, rail_z), (lx - 0.2, PORCH_Y + 0.25, rail_z), 0.4, 0.28)
        beam('belki', (x0 - 0.1, PORCH_Y + 0.25, F + 1.0), (lx - 0.2, PORCH_Y + 0.25, F + 1.0), 0.22, 0.22)
        for sx in (-1, 1):
            xs = x0 - 0.1 if sx < 0 else x1 + 0.2
            if sx > 0:
                bx('belki', xs - 0.2, xs + 0.2, PORCH_Y + 0.05, S0[1], F, rail_z)
            beam('belki', (xs, PORCH_Y + 0.25, rail_z), (xs, S0[1], rail_z), 0.4, 0.28)
            beam('belki', (xs, PORCH_Y + 0.25, F + 1.0), (xs, S0[1], F + 1.0), 0.22, 0.22)
            for k in range(4):
                yy = PORCH_Y + 0.9 + k * 0.6
                bx('belki_ciemne', xs - 0.08, xs + 0.08, yy - 0.08, yy + 0.08, F + 1.0, rail_z - 0.1, top=False)
    else:
        # stair: 2 steps down to the -X side (each 0.8 rise, 1.4 run), solid stone with wooden treads
        for k, (sx0, sx1, zt) in enumerate(((-S0[0] - 1.7, -S0[0] - 0.3, F - 0.8), (-S0[0] - 3.1, -S0[0] - 1.7, F - 1.6))):
            bx('kamien_ciemny', sx0, sx1, PORCH_Y, PORCH_Y + 3.0, -1.0, zt - 0.12)
            bx('deski_ciemne', sx0 - 0.08, sx1, PORCH_Y - 0.05, PORCH_Y + 3.0, zt - 0.12, zt)
        # porch railing (front edge, right of the door zone, and around the stair head)
        rail_z = F + 3.0
        # low rail only right of the door zone; in front of the stall it stays open (goods face the street)
        posts = [x1 + 0.2, 0.6, -1.6]
        for px in posts:
            bx('belki', px - 0.2, px + 0.2, PORCH_Y + 0.05, PORCH_Y + 0.45, F, rail_z)
        beam('belki', (-1.6, PORCH_Y + 0.25, rail_z), (0.6, PORCH_Y + 0.25, rail_z), 0.4, 0.28)
        beam('belki', (-1.6, PORCH_Y + 0.25, F + 1.0), (0.6, PORCH_Y + 0.25, F + 1.0), 0.22, 0.22)
        for k in range(4):
            xx = -1.1 + k * 0.5
            bx('belki_ciemne', xx - 0.08, xx + 0.08, PORCH_Y + 0.17, PORCH_Y + 0.33, F + 1.0, rail_z - 0.1, top=False)
        bx('belki', x1 + 0.0, x1 + 0.4, PORCH_Y + 0.05, S0[1], F + 0.0, rail_z)   # right side post / rail
        beam('belki', (x1 + 0.2, PORCH_Y + 0.25, rail_z), (x1 + 0.2, S0[1], rail_z), 0.4, 0.28)
        # stair handrail
        beam('belki', (x0 - 3.1, PORCH_Y + 0.25, rail_z - 1.6), (x0 - 0.3, PORCH_Y + 0.25, rail_z), 0.3, 0.25)
        for (px, pz) in ((x0 - 3.0, F - 1.6), (x0 - 0.4, F)):
            bx('belki', px - 0.18, px + 0.18, PORCH_Y + 0.07, PORCH_Y + 0.43, pz, pz + 3.0 - (1.6 if px < x0 - 2 else 0) + 0.05)
    # porch roof posts (carry the first-floor jetty that overhangs the porch)
    for px in (x0 - 0.1, x1 + 0.1):
        bx('belki', px - 0.25, px + 0.25, S1[1] - 0.1, S1[1] + 0.4, F, G1)
        beam('belki', (px, S1[1] + 0.15, G1 - 2.2), (px, S0[1], G1 - 0.3), 0.3, 0.3, up=(1, 0, 0))
    # cobble apron in front (street level 0)
    cobble_apron(-10.0, 10.0, -14.0, PORCH_Y, 0.0)
    bx('zaprawa', -10.0, 10.0, -14.3, -14.0, -0.6, 0.02)

    # ---------------------------------------------------------------- ground storey (walk-in)
    section('parter')
    plank_floor(x0 + T, x1 - T, S0[1] + T, S0[2] - T, F, along='y', w=0.95)
    # threshold
    bx('kamien_jasny', DOOR[0], DOOR[1], S0[1] - 0.05, S0[1] + T + 0.05, F - 0.2, F + 0.06)
    walls0 = [
        (Wf0, 2 * S0[0], [opening(DOOR[0] - x0, DOOR[1] - x0, F, F + DH, 'door'),
                          opening(SHOP[0] - x0, SHOP[1] - x0, SHOP[2], SHOP[3], 'shop')]),
        (Wb0, 2 * S0[0], []),
        (Wl0, S0[2] - S0[1], [opening(4.5, 7.0, F + 3.0, F + 6.6, glow=True)]),
        (Wr0, S0[2] - S0[1], [opening(3.4, 5.8, F + 3.0, F + 6.6, glow=True), opening(9.6, 12.0, F + 3.0, F + 6.6)]),
    ]
    for W, L, ops in walls0:
        for (a0, a1, z0, z1) in cells(0, L, F, G1, ops):
            W.slab('tynk', a0, a1, z0, z1, -T, -0.08)
        # inner plaster colour: a slightly darker skin 2 cm inside
        for (a0, a1, z0, z1) in cells(T, L - T, F, G1, ops):
            W.face('tynk_wn', a0, a1, z0, z1, -T - 0.02, out=False)
        # timber frame (outside): corner posts, sill, girt, plate, posts at openings, braces
        W.beam('belki', 0.2, F, 0.2, G1, 0.5, 0.34)
        W.beam('belki', L - 0.2, F, L - 0.2, G1, 0.5, 0.34)
        W.beam('belki', 0, F + 0.25, L, F + 0.25, 0.5, 0.34)
        W.beam('belki', 0, G1 - 0.3, L, G1 - 0.3, 0.6, 0.36)
        edges = [0.2, L - 0.2]
        for o in ops:
            if o['kind'] == 'door':
                continue
            edges += [o['a0'] - 0.22, o['a1'] + 0.22]
        edges = sorted(edges)
        for o in ops:
            if o['kind'] in ('win',):
                window(W, o)
        for ea in edges[1:-1]:
            W.beam('belki', ea + jit(0.04), F + 0.5, ea + jit(0.04), G1 - 0.6, 0.38, 0.32)
        # braces in free bays (not crossing openings)
        for ea, eb in zip(edges, edges[1:]):
            if eb - ea < 1.6:
                continue
            blocked = any(o['a0'] < eb and o['a1'] > ea for o in ops)
            if blocked:
                continue
            if A3:      # one brace per bay leaning to the middle of the wall (A2: four halves of an X); a wide bay gets posts
                nb_ = max(1, round((eb - ea) / 4.4))
                cut = [ea + (eb - ea) * k / nb_ for k in range(nb_ + 1)]
                for k, (ba, bb) in enumerate(zip(cut, cut[1:])):
                    if k:
                        W.beam('belki', ba, F + 0.5, ba, G1 - 0.6, 0.38, 0.32)
                    side = (ba + bb) / 2 - L / 2
                    if abs(side) < 0.6:
                        continue
                    pa, pb = (ba + 0.2, bb - 0.2) if side < 0 else (bb - 0.2, ba + 0.2)
                    W.beam('belki', pa, F + 0.5, pb, G1 - 0.6, 0.32, 0.3)
                continue
            mid = (ea + eb) / 2
            W.beam('belki', ea + 0.2, F + 0.5, mid, F + 4.2, 0.32, 0.3)
            W.beam('belki', eb - 0.2, F + 0.5, mid, F + 4.2, 0.32, 0.3)
            W.beam('belki', ea + 0.2, G1 - 0.6, mid, G1 - 4.0, 0.32, 0.3)
            W.beam('belki', eb - 0.2, G1 - 0.6, mid, G1 - 4.0, 0.32, 0.3)
        # grime: a darker band at the foot of the plaster
        W.face('tynk_stary', 0.3, L - 0.3, F + 0.5, F + 1.3, -0.06)
    # door: heavy frame, carved lintel, open leaf against the inside wall
    a0d, a1d = DOOR[0] - x0, DOOR[1] - x0
    Wf0.slab('belki_ciemne', a0d - 0.5, a0d + 0.05, F, F + DH, -T - 0.05, 0.22)
    Wf0.slab('belki_ciemne', a1d - 0.05, a1d + 0.5, F, F + DH, -T - 0.05, 0.22)
    Wf0.slab('belki_ciemne', a0d - 0.7, a1d + 0.7, F + DH, F + DH + 0.8, -T - 0.05, 0.3)
    for k in range(5):     # carved dentils on the lintel
        aa = a0d - 0.4 + k * (a1d - a0d + 0.8) / 4
        Wf0.slab('belki', aa - 0.15, aa + 0.15, F + DH - 0.25, F + DH + 0.05, 0.2, 0.42)
    # open leaf: hinged at the left jamb, swung 100 deg into the room
    hx, hy = DOOR[0] + 0.1, S0[1] + T
    lw = DOOR[1] - DOOR[0] - 0.2
    with frame(xform((hx, hy, F), (0, 0, math.radians(100)))):
        bx('drzwi', 0, lw, 0, 0.22, 0.05, DH - 0.1, bottom=False)
        for zz in (1.2, 4.0, 6.8):
            bx('metal', 0.1, lw - 0.3, -0.06, 0.0, zz - 0.15, zz + 0.15)
        cyl('metal', (lw - 0.5, 0.3, 3.8), 0.18, 0.04, 6, r2=0.18, rot=(math.pi / 2, 0, 0))
    # shop window (drop-shutter stall)
    a0s, a1s = SHOP[0] - x0, SHOP[1] - x0
    Wf0.slab('belki_ciemne', a0s - 0.35, a0s + 0.02, SHOP[2] - 0.2, SHOP[3] + 0.2, -T - 0.05, 0.22)
    Wf0.slab('belki_ciemne', a1s - 0.02, a1s + 0.35, SHOP[2] - 0.2, SHOP[3] + 0.2, -T - 0.05, 0.22)
    Wf0.slab('belki_ciemne', a0s - 0.5, a1s + 0.5, SHOP[3], SHOP[3] + 0.5, -T - 0.05, 0.28)
    Wf0.slab('belki_ciemne', a0s - 0.5, a1s + 0.5, SHOP[2] - 0.35, SHOP[2], -T - 0.2, 0.28)
    # lower shutter folded down as a shelf on two chains (outside), upper one propped up as an awning
    sy0 = S0[1]
    bx('okiennice', SHOP[0] - 0.1, SHOP[1] + 0.1, sy0 - 1.9, sy0 - 0.05, SHOP[2] - 0.32, SHOP[2] - 0.12, bottom=True)
    bx('belki_ciemne', SHOP[0] - 0.15, SHOP[1] + 0.15, sy0 - 1.98, sy0 - 1.82, SHOP[2] - 0.34, SHOP[2] - 0.06)
    for xx in (SHOP[0] + 0.1, SHOP[1] - 0.1):
        tube('metal', (xx, sy0 - 1.85, SHOP[2] - 0.1), (xx, sy0 - 0.1, SHOP[3] - 0.2), 0.035, 3)
        beam('belki_ciemne', (xx, sy0 - 0.05, SHOP[2] - 1.6), (xx, sy0 - 1.6, SHOP[2] - 0.35), 0.2, 0.2, up=(1, 0, 0))
    aw = 2.2
    ang = math.radians(28)
    with frame(xform((0, sy0 - 0.05, SHOP[3] + 0.4), (-(math.pi / 2 - ang), 0, 0))):
        bx('okiennice', SHOP[0] - 0.1, SHOP[1] + 0.1, -0.2, 0.0, 0.0, aw, bottom=True)
        bx('belki_ciemne', SHOP[0] - 0.15, SHOP[1] + 0.15, -0.25, 0.05, aw - 0.2, aw)
    for xx in (SHOP[0] + 0.2, SHOP[1] - 0.2):
        tip = Vector((xx, sy0 - 0.05 - aw * math.cos(ang), SHOP[3] + 0.4 + aw * math.sin(ang)))
        tube('belki_ciemne', (xx, sy0 - 0.1, SHOP[3] - 0.9), tuple(tip), 0.07, 4)
    # display: inside the opening a stepped shelf; on the drop shelf the treasures
    zs = SHOP[2] - 0.12
    bx('deski', SHOP[0], SHOP[1], sy0 + 0.0, sy0 + T + 1.4, F, zs + 0.0)       # sill block / step 1
    bx('deski_ciemne', SHOP[0], SHOP[1], sy0 + T + 0.5, sy0 + T + 1.4, zs, zs + 1.1)   # step 2 (inside)
    bx('belki_ciemne', SHOP[0], SHOP[1], sy0 + T + 1.4, sy0 + T + 1.6, F, SHOP[3] + 0.2)   # back board
    helmet(SHOP[0] + 0.7, sy0 - 1.2, zs, 0.95, 0.1)
    candlestick(SHOP[0] + 1.6, sy0 - 1.45, zs, 1.6, arms=True)
    owl(SHOP[0] + 2.75, sy0 - 1.0, zs, 0.95, 0.15)
    chest(SHOP[1] - 0.85, sy0 - 1.05, zs, 1.3, 0.85, 0.85, 0.05, open_=True, gold=True)
    goblet(SHOP[1] - 0.5, sy0 - 1.7, zs, 1.1)
    goblet(SHOP[0] + 2.0, sy0 - 0.4, zs, 0.9, 'srebro')
    coins(SHOP[0] + 1.2, sy0 - 0.5, zs, 0.32)
    rug_roll((SHOP[0] + 0.2, sy0 + T + 0.9, zs + 1.45), (SHOP[1] - 0.2, sy0 + T + 0.9, zs + 1.45), 0.36, 'dywan_cz')
    shield_round((SHOP[0] + 1.3, sy0 + T + 1.25, zs + 2.9), (0, -1, 0.15), 0.95, 'dywan_nieb')
    horned_helm(SHOP[1] - 1.2, sy0 + T + 0.9, zs + 1.9, 0.8)
    urn(SHOP[0] + 3.0, sy0 + T + 0.85, zs + 1.1, 1.1, 'miedz')
    if A2:
        # A2: the stall glitters from the street: gold heaped on the drop shelf and the inner step
        coins(SHOP[0] + 0.45, sy0 - 1.55, zs, 0.34)
        coins(SHOP[0] + 2.45, sy0 - 1.65, zs, 0.3)
        coins(SHOP[1] - 1.6, sy0 - 0.45, zs, 0.36)
        goblet(SHOP[0] + 0.5, sy0 - 0.45, zs, 1.15)
        for k in range(3):     # stack of gold bars
            for j in range(3 - k):
                box('zloto', (SHOP[1] - 1.85 + j * 0.36 + k * 0.18, sy0 - 1.55, zs + 0.11 + k * 0.2), (0.32, 0.6, 0.2))
        cyl('zloto', (SHOP[0] + 3.4, sy0 - 0.3, zs + 0.62), 0.55, 0.08, 10, rot=(math.radians(75), 0, 0))   # plate
        crown(SHOP[0] + 1.5, sy0 + T + 0.85, zs + 1.1, 0.8)
        coins(SHOP[1] - 0.6, sy0 + T + 0.85, zs + 1.1, 0.3)
        urn(SHOP[1] - 0.45, sy0 + T + 1.0, zs + 1.1, 0.9, 'zloto')
        candlestick(SHOP[0] + 0.3, sy0 + T + 0.95, zs + 1.1, 1.0, 'zloto')
    # hanging from the awning: lantern (light) and a string of brass pots
    LAMP_SHOP = hanging_lantern(SHOP[1] - 0.6, sy0 - 1.25, SHOP[3] + 1.25, 0.25, 0.75)
    hanging_pot(SHOP[0] + 0.7, sy0 - 1.1, SHOP[3] + 1.0, 0.25, 'mosiadz')
    LIGHTS.append((LAMP_SHOP, 440.0 if A2 else 320.0, WARM, 'latarnia nad straganem'))

    # door lantern (right of the door, NPC lit from the side)
    lam = wall_lantern(Wf0, a1d + 0.95, F + 6.6, 0.9)
    LIGHTS.append((lam, 300.0, WARM, 'latarnia przy drzwiach'))
    NPC = ((DOOR[0] + DOOR[1]) / 2, PORCH_Y + 1.3, F) if A2 else ((DOOR[0] + DOOR[1]) / 2 + 0.2, S0[1] - 1.6, F)

    # ---------------------------------------------------------------- interior
    section('wnetrze')
    ix0, ix1, iy0, iy1 = x0 + T, x1 - T, S0[1] + T, S0[2] - T
    # counter (L-shaped) with scales, ledger, coins, magnifier-candle
    cy0, cy1 = 1.0, 2.2
    cx0, cx1 = -1.6, ix1
    bx('deski_ciemne', cx0, cx1, cy0, cy1, F, F + 3.3)
    bx('belki', cx0 - 0.15, cx1, cy0 - 0.15, cy1 + 0.1, F + 3.3, F + 3.6)
    for k in range(int((cx1 - cx0) / 1.3) + 1):
        xx = cx0 + 0.3 + k * 1.3
        bx('belki', xx - 0.12, xx + 0.12, cy0 - 0.08, cy0, F, F + 3.3, top=False)
    bx('deski_ciemne', cx0, cx0 + 1.2, cy1, cy1 + 2.4, F, F + 3.3)          # return toward the back
    bx('belki', cx0 - 0.15, cx0 + 1.35, cy1, cy1 + 2.5, F + 3.3, F + 3.6)
    scales(1.2, 1.6, F + 3.6, 0.9)
    book(3.2, 1.55, F + 3.6, 0.25, open_=True)
    coins(-0.6, 1.5, F + 3.6, 0.35)
    coins(4.4, 1.7, F + 3.6, 0.25)
    candlestick(-0.9, 3.3, F + 3.6, 1.0)
    goblet(0.0, 1.7, F + 3.6, 0.9, 'srebro')
    # shelves of trinkets along the back wall (behind the counter)
    sx0, sx1 = -0.6, ix1 - 0.05
    for zz in (F + 1.6, F + 4.2, F + 6.8):
        bx('deski', sx0, sx1, iy1 - 1.0, iy1, zz - 0.15, zz)
        shelf_items((sx0 + 0.2, iy1 - 0.55), (sx1 - 0.2, iy1 - 0.55), zz, (0, 0), 7 if A2 else None)
    for xx in (sx0, (sx0 + sx1) / 2, sx1):
        bx('belki', xx - 0.15, xx + 0.15, iy1 - 1.05, iy1, F, min(F + 8.0, G1 - 0.85))
    # shelves along the right wall (front of the counter)
    for zz in (F + 4.0, F + 6.0):
        bx('deski', ix1 - 0.9, ix1, iy0 + 0.6, cy0 - 0.4, zz - 0.15, zz)
        shelf_items((ix1 - 0.45, iy0 + 0.9), (ix1 - 0.45, cy0 - 0.7), zz, (0, 0), 3)
    # locked cage of valuables (back-left corner)
    gx0, gx1, gy0, gy1 = ix0 + 0.05, ix0 + 3.6, iy1 - 3.6, iy1 - 0.05
    cage(gx0, gx1, gy0, gy1, F, 6.6)
    chest(gx0 + 1.4, gy1 - 1.0, F, 1.9, 1.1, 1.1, 0.0, open_=True, gold=True)
    lathe('dywan_cz', (gx1 - 1.0, gy0 + 1.0, F), [(0.5, 0), (0.45, 0.8), (0.4, 1.4)], 6, cap0=False)   # pedestal
    box('dywan_cz', (gx1 - 1.0, gy0 + 1.0, F + 1.55), (0.8, 0.8, 0.3))
    lathe('zloto', (gx1 - 1.0, gy0 + 1.0, F + 1.7), [(0.35, 0), (0.38, 0.35), (0.45, 0.6)], 6, cap0=False, cap1=False)
    for k in range(5):     # crown points
        a = 2 * math.pi * k / 5
        cyl('zloto', (gx1 - 1.0 + 0.42 * math.cos(a), gy0 + 1.0 + 0.42 * math.sin(a), F + 2.5), 0.09, 0.35, 4, r2=0.0)
    sphere('klejnot_cz', (gx1 - 1.0, gy0 + 0.63, F + 1.95), 0.1, 0)
    goblet(gx0 + 0.7, gy0 + 0.7, F, 1.4)
    goblet(gx0 + 1.2, gy0 + 0.6, F, 1.1, 'srebro')
    coins(gx1 - 0.7, gy1 - 0.6, F, 0.45)
    urn(gx0 + 0.6, gy1 - 0.6, F, 1.4, 'zloto')
    if A2:
        # gold spilling from the chest + a warm glint light inside the cage (seen through the bars)
        coins(gx0 + 2.3, gy1 - 1.6, F, 0.4)
        coins(gx0 + 0.6, gy0 + 1.6, F, 0.32)
        for k in range(4):
            box('zloto', (gx0 + 2.5 + 0.2 * (k % 2), gy0 + 0.5 + 0.38 * k, F + 0.1), (0.32, 0.6, 0.2), (0, 0, 0.2 * k))
        glint = Vector((gx0 + 1.6, gy0 + 1.4, F + 2.8))
        LIGHTS.append((glint, 240.0, (1.0, 0.8, 0.45), 'blask zlota w klatce'))
    # left wall: rolled rugs leaning, armour stand, shields on the wall
    for k, mm in enumerate(('dywan_cz', 'dywan_nieb', 'dywan_zl')):
        yy = -1.6 + k * 0.85
        rug_roll((ix0 + 0.4, yy, F), (ix0 + 0.75, yy + 0.2, F + 5.2 - k * 0.4), 0.38, mm,
                 'dywan_zl' if mm != 'dywan_zl' else 'dywan_cz')
    armour_stand(ix0 + (1.7 if A2 else 1.3), -4.6, F, math.radians(60))
    if A2:
        # left wall: two plank shelves on brackets with goods, a peg rail with hanging pots and a lantern
        ly0, ly1 = iy0 + 0.35, -2.5
        for zz in (F + 5.0, F + 6.8):
            bx('deski', ix0, ix0 + 0.95, ly0, ly1, zz - 0.15, zz)
            for yy in (ly0 + 0.3, ly1 - 0.3):
                beam('belki', (ix0 + 0.05, yy, zz - 0.9), (ix0 + 0.8, yy, zz - 0.15), 0.16, 0.16, up=(0, 1, 0))
            shelf_items((ix0 + 0.15, ly0 + 0.3), (ix0 + 0.15, ly1 - 0.3), zz, (0, 0), 4)
        bx('belki', ix0, ix0 + 0.25, -1.9, 1.0, F + 8.0, F + 8.3)
        for k, yy in enumerate((-1.6, -0.9, -0.1, 0.6)):
            bx('metal', ix0 + 0.2, ix0 + 0.55, yy - 0.04, yy + 0.04, F + 8.05, F + 8.13)
        hanging_pot(ix0 + 0.5, -1.6, F + 8.05, 0.2, 'mosiadz')
        hanging_pot(ix0 + 0.5, 0.6, F + 8.05, 0.35, 'miedz')
        hanging_lantern(ix0 + 0.5, -0.9, F + 8.05, 0.15, 0.6)
    Wl0i = Wall((ix0, S0[2]), (0, -1), (1, 0))
    shield_round((ix0 + 0.12, -0.2, F + 7.0), (1, 0, 0), 1.0, 'dywan_cz')
    shield_kite((ix0 + 0.12, 2.2, F + 7.0), math.pi / 2, 2.4, 'dywan_nieb')
    if not A2:
        shield_round((ix0 + 0.12, -3.0, F + 7.6), (1, 0, 0), 0.8, 'dywan_zl')
    # a crate and sacks of goods by the entrance
    crate(ix1 - 1.3, iy0 + 1.6, F, (1.6, 1.5, 1.3), 0.2)
    sack(ix1 - 1.2, iy0 + 1.6, F + 1.3, 0.7)
    sack(-1.0, -1.8, F, 0.8, 'plotno_ciemne')
    # stair up to the first floor (back-left, beside the cage) - steep, ends at the ceiling hatch
    # ceiling: joists + boards (dach_), one hanging lamp over the counter
    with group('dach'):
        for k in range(7):
            xx = ix0 + 0.3 + k * (ix1 - ix0 - 0.6) / 6
            bx('belki', xx - 0.25, xx + 0.25, iy0, iy1, G1 - 0.85, G1 - 0.25, bottom=True)
        bx('deski_ciemne', ix0, ix1, iy0, iy1, G1 - 0.25, G1 + 0.3, bottom=True)
    # hanging goods from the joists (lomb_: they stay when the ceiling hides)
    if True:
        hanging_pot(-2.0, -1.0, G1 - 0.85, 1.4)
        hanging_pot(-3.0, -0.2, G1 - 0.85, 1.0, 'mosiadz')
        birdcage(4.2, -1.2, G1 - 0.85, 1.4)
        hanging_rug((ix0 + 2.0, -5.0, G1 - 0.85), 2.0, 2.4, math.pi / 2 + 0.05, 'dywan_br', 0.3)
    lamp = hanging_lantern(1.6, 2.7, G1 - 0.85, 2.2, 1.1)
    LIGHTS.append((lamp, 360.0, (1.0, 0.68, 0.38), 'lampa nad lada (jedyne swiatlo wnetrza)'))

    # ---------------------------------------------------------------- upper storeys (dach_), leaning
    section('pietra')
    SH = Matrix(((1, 0, 0.022, -0.022 * G1), (0, 1, -0.03, 0.03 * G1), (0, 0, 1, 0), (0, 0, 0, 1)))

    def jetty(S_lo, S_hi, z):
        """Joist ends + bressummer under a jettied front / sides."""
        xa = S_hi[0]
        for k in range(11):
            xx = -xa + 0.4 + k * (2 * xa - 0.8) / 10
            bx('belki', xx - 0.22, xx + 0.22, S_hi[1] - 0.05, S_lo[1] + 0.3, z - 0.5, z + 0.05, bottom=True)
        bx('belki_ciemne', -xa - 0.1, xa + 0.1, S_hi[1] - 0.2, S_hi[1] + 0.35, z, z + 0.6, bottom=True)
        for sx in (-1, 1):
            for k in range(4):
                yy = S_hi[1] + 1.0 + k * (S_hi[2] - S_hi[1] - 1.5) / 3
                xi, xo = S_lo[0] - 0.3, S_hi[0] + 0.05
                bx('belki', min(sx * xi, sx * xo), max(sx * xi, sx * xo), yy - 0.2, yy + 0.2, z - 0.45, z + 0.05,
                   bottom=True)
            bx('belki_ciemne', min(sx * (xa - 0.35), sx * (xa + 0.1)), max(sx * (xa - 0.35), sx * (xa + 0.1)),
               S_hi[1], S_hi[2] + 0.1, z, z + 0.6, bottom=True)

    def storey(S, z0, z1, ops_f, ops_b, ops_l, ops_r, frame_style=0):
        xa, yf, yb = S
        Ws = [(Wall((-xa, yf), (1, 0), (0, -1)), 2 * xa, ops_f), (Wall((xa, yb), (-1, 0), (0, 1)), 2 * xa, ops_b),
              (Wall((-xa, yb), (0, -1), (-1, 0)), yb - yf, ops_l), (Wall((xa, yf), (0, 1), (1, 0)), yb - yf, ops_r)]
        # floor slab edge (closes the jetty underside)
        bx('belki_ciemne', -xa, xa, yf, yb, z0 - 0.05, z0 + 0.6, top=False, bottom=True)
        for W, L, ops in Ws:
            for (a0, a1, za, zb) in cells(0, L, z0, z1, ops):
                W.face('tynk' if rng.random() < 0.8 else 'tynk_stary', a0, a1, za, zb, -0.1)
            W.beam('belki', 0.2, z0, 0.2, z1, 0.5, 0.34)
            W.beam('belki', L - 0.2, z0, L - 0.2, z1, 0.5, 0.34)
            W.beam('belki', 0, z0 + 0.75, L, z0 + 0.75 + jit(0.08), 0.5, 0.34)
            W.beam('belki', 0, z1 - 0.3, L, z1 - 0.3 + jit(0.08), 0.55, 0.36)
            edges = [0.2, L - 0.2]
            for o in ops:
                edges += [o['a0'] - 0.22, o['a1'] + 0.22]
                window(W, o)
            if not ops or L > 9:
                # add intermediate posts so bays are <= 3.2
                full = sorted(edges)
                extra = []
                for ea, eb in zip(full, full[1:]):
                    if any(o['a0'] < eb and o['a1'] > ea for o in ops):
                        continue
                    n = int((eb - ea) / 3.2)
                    extra += [ea + (eb - ea) * (k + 1) / (n + 1) for k in range(n)]
                edges = sorted(full + extra)
            else:
                edges = sorted(edges)
            if frame_style == 2:     # short knee wall: posts only, no braces
                for ea in edges[1:-1]:
                    W.beam('belki', ea + jit(0.05), z0, ea + jit(0.05), z1, 0.36, 0.3)
                continue
            for ea in edges[1:-1]:
                W.beam('belki', ea + jit(0.05), z0 + 1.0, ea + jit(0.1), z1 - 0.55, 0.36, 0.3)
            for i, (ea, eb) in enumerate(zip(edges, edges[1:])):
                if eb - ea < 1.4 or any(o['a0'] < eb and o['a1'] > ea for o in ops):
                    continue
                if frame_style == 0 and A3:     # one brace per bay, leaning to the middle of the wall
                    up_ = (ea + eb) / 2 < L / 2
                    W.beam('belki', (ea if up_ else eb) + (0.15 if up_ else -0.15), z0 + 1.0,
                           (eb if up_ else ea) + (-0.15 if up_ else 0.15), z1 - 0.55, 0.32, 0.28)
                elif frame_style == 0:   # St Andrew's cross
                    W.beam('belki', ea + 0.15, z0 + 1.0, eb - 0.15, z1 - 0.55, 0.3, 0.28)
                    W.beam('belki', eb - 0.15, z0 + 1.0, ea + 0.15, z1 - 0.55, 0.3, 0.28)
                else:                    # long brace
                    if i % 2:
                        W.beam('belki', ea + 0.15, z0 + 1.0, eb - 0.15, z1 - 0.55, 0.32, 0.28)
                    else:
                        W.beam('belki', eb - 0.15, z0 + 1.0, ea + 0.15, z1 - 0.55, 0.32, 0.28)
            # window apron panels: short posts under sills
            for o in ops:
                if o['z0'] - z0 > 2.0:
                    am = (o['a0'] + o['a1']) / 2
                    W.beam('belki', o['a0'] + 0.1, z0 + 0.95, am, o['z0'] - 0.45, 0.26, 0.26)
                    W.beam('belki', o['a1'] - 0.1, z0 + 0.95, am, o['z0'] - 0.45, 0.26, 0.26)
        return Ws

    with group('dach'), frame(SH):
        jetty(S0, S1, G1)
        z0, z1 = G1 + 0.6, G2
        W1 = storey(S1, z0, z1,
                    [opening(1.6, 4.2, z0 + 2.4, z1 - 1.3), opening(6.0, 8.4, z0 + 2.4, z1 - 1.3, glow=False),
                     opening(10.2, 12.8, z0 + 2.4, z1 - 1.3)],
                    [opening(3.0, 5.4, z0 + 2.4, z1 - 1.3, glow=False), opening(9.0, 11.4, z0 + 2.4, z1 - 1.3)],
                    [opening(3.0, 5.2, z0 + 2.4, z1 - 1.3), opening(10.6, 12.8, z0 + 2.4, z1 - 1.3, glow=False)],
                    [opening(4.0, 6.2, z0 + 2.4, z1 - 1.3, glow=False), opening(11.0, 13.2, z0 + 2.4, z1 - 1.3)], 0)
        jetty(S1, S2, G2)
        z0, z1 = G2 + 0.6, G3
        if A2:     # knee wall under the roof: plaster band with short posts, no windows
            W2 = storey(S2, z0, z1, [], [], [], [], 2)
        else:
            W2 = storey(S2, z0, z1,
                        [opening(2.4, 5.0, z0 + 2.0, z1 - 1.2), opening(10.2, 12.8, z0 + 2.0, z1 - 1.2, glow=False)],
                        [opening(6.4, 8.8, z0 + 2.0, z1 - 1.2)],
                        [opening(6.0, 8.2, z0 + 2.0, z1 - 1.2, glow=False)],
                        [opening(7.0, 9.2, z0 + 2.0, z1 - 1.2)], 1)
        # flower boxes under two first-floor windows
        for (xa, xb) in ((-7.2 + 1.6, -7.2 + 4.2), (-7.2 + 10.2, -7.2 + 12.8)):
            yy = S1[1]
            bx('drewno', xa - 0.2, xb + 0.2, yy - 0.9, yy - 0.1, G1 + 2.3, G1 + 2.9, bottom=True)
            for k in range(5):
                sphere(rng.choice(('kwiaty_cz', 'kwiaty_zl', 'ziola', 'ziola')),
                       (xa + (xb - xa) * (k + 0.5) / 5, yy - 0.5, G1 + 3.05), 0.38, 0, (1.1, 0.9, 0.8))
        # wall lantern on the sign corner? (the sign is lit by the door lantern + gold Neon-free)

        # ------------------------------------------------------------ roof (gable to the street)
        section('dach')
        xa, yf, yb = S2
        EAV = 1.35
        RX = xa + EAV
        ZE = G3 - 0.45
        PITCH = math.radians(55 if A2 else 59)
        ZR = ZE + RX * math.tan(PITCH)
        YF, YB = yf - 1.4, yb + 1.0
        SAG = 0.55

        def roof_pt(side, u, v, lift=0.0):
            """u 0..1 front->back, v 0..1 eave->ridge on side (-1 left, +1 right)."""
            y = YF + (YB - YF) * u
            x = side * RX * (1 - v)
            z = ZE + (ZR - ZE) * v - SAG * math.sin(math.pi * u) * (0.3 + 0.7 * v)
            nrm = Vector((side * math.sin(PITCH), 0, math.cos(PITCH)))
            return Vector((x, y, z)) + nrm * lift

        NU, NV = 6, 4
        for side in (-1, 1):
            for i in range(NU):
                for j in range(NV):
                    q = [roof_pt(side, i / NU, j / NV, 0.3), roof_pt(side, (i + 1) / NU, j / NV, 0.3),
                         roof_pt(side, (i + 1) / NU, (j + 1) / NV, 0.3), roof_pt(side, i / NU, (j + 1) / NV, 0.3)]
                    quad('dach', q if side > 0 else q[::-1])
                    q2 = [roof_pt(side, i / NU, j / NV, 0.0), roof_pt(side, (i + 1) / NU, j / NV, 0.0),
                          roof_pt(side, (i + 1) / NU, (j + 1) / NV, 0.0), roof_pt(side, i / NU, (j + 1) / NV, 0.0)]
                    quad('belki_ciemne', q2[::-1] if side > 0 else q2)
            # eave edge + gable edges (thickness)
            for i in range(NU):
                a, b = roof_pt(side, i / NU, 0, 0.0), roof_pt(side, (i + 1) / NU, 0, 0.0)
                quad('dach_listwy', [a, b, roof_pt(side, (i + 1) / NU, 0, 0.3), roof_pt(side, i / NU, 0, 0.3)][::(-1 if side > 0 else 1)])
            # slate courses: rows of slightly crooked strips
            nrow = 6 if A2 else 7
            for r_ in range(nrow):
                v = (r_ + 0.6) / (nrow + 0.4)
                pieces = 2 if A2 else 3
                for pc in range(pieces):
                    u0 = pc / pieces + (0.012 if pc else 0.0)
                    u1 = (pc + 1) / pieces - 0.012
                    p0 = roof_pt(side, u0, v + jit(0.006), 0.38)
                    p1 = roof_pt(side, u1, v + jit(0.006), 0.38)
                    beam('dach_listwy', p0, p1, 0.3, 0.13, up=(side * math.sin(PITCH), 0, math.cos(PITCH)))
            # barge boards on both gables
            for u in (0.0, 1.0):
                p0, p1 = roof_pt(side, u, 0, 0.15), roof_pt(side, u, 1, 0.15)
                off = Vector((0, -0.2 if u == 0 else 0.2, 0))
                beam('belki_ciemne', p0 + off, p1 + off, 0.55, 0.32, up=(0, 1, 0))
        # ridge
        for i in range(NU):
            p0 = (roof_pt(1, i / NU, 1, 0.3) + roof_pt(-1, i / NU, 1, 0.3)) / 2
            p1 = (roof_pt(1, (i + 1) / NU, 1, 0.3) + roof_pt(-1, (i + 1) / NU, 1, 0.3)) / 2
            beam('dach_listwy', p0 + Vector((0, 0, 0.1)), p1 + Vector((0, 0, 0.1)), 0.75, 0.75, up=(1, 0, 1))
        # finial at the front gable
        tip = roof_pt(1, 0, 1, 0.5)
        tube('metal', tip, tip + Vector((0, 0, 2.2)), 0.08, 4)
        sphere('zloto', tip + Vector((0, 0, 2.4)), 0.3, 1)
        # gable walls (front + back): plaster triangles with timber, a window and a hoist door
        for (yy, out) in ((yf, -1), (yb, 1)):
            zt = ZE + xa * math.tan(PITCH) - 0.1 + 0.45 * math.tan(PITCH)
            pts = [(-xa, yy + out * 0.1, G3), (xa, yy + out * 0.1, G3), (0, yy + out * 0.1, zt)]
            if not A3:
                tri('tynk', pts if out > 0 else pts[::-1])
            beam('belki', (-xa, yy + out * 0.05, G3), (0, yy + out * 0.05, zt), 0.45, 0.34, up=(0, out, 0))
            beam('belki', (xa, yy + out * 0.05, G3), (0, yy + out * 0.05, zt), 0.45, 0.34, up=(0, out, 0))
            beam('belki', (-xa, yy + out * 0.05, G3 + 0.2), (xa, yy + out * 0.05, G3 + 0.2), 0.5, 0.34, up=(0, out, 0))
            zc = G3 + (zt - G3) * 0.45
            hw = xa * (1 - 0.45) - 0.4
            beam('belki', (-hw, yy + out * 0.05, zc), (hw, yy + out * 0.05, zc), 0.4, 0.3, up=(0, out, 0))
            Wg = Wall((-xa, yy), (1, 0), (0, out)) if out < 0 else Wall((xa, yy), (-1, 0), (0, out))
            if out < 0:
                # hoist door (loading door) + window above
                hd = opening(xa - 1.2, xa + 1.2, G3 + 0.7, zc - 0.4, glow=True, shutters=True)
                window(Wg, hd)
                ww = opening(xa - 0.8, xa + 0.8, zc + 0.6, zc + 2.4, glow=False, shutters=False)
                window(Wg, ww)
                for sx in (-1, 1):
                    beam('belki', (sx * 2.6, yy - 0.05, G3 + 0.4), (sx * 1.4, yy - 0.05, zc - 0.2), 0.3, 0.28, up=(0, -1, 0))
            else:
                window(Wg, opening(xa - 1.0, xa + 1.0, G3 + 1.2, zc - 0.5, glow=True, shutters=False))
            if A3:      # the plaster faces out (A2's faced in, the gables were see-through), cut out at the windows
                zc = G3 + (zt - G3) * 0.45
                ops = [(1.2, G3 + 0.7, zc - 0.4), (0.8, zc + 0.6, zc + 2.4)] if out < 0 else [(1.0, G3 + 1.2, zc - 0.5)]
                zs = [G3] + [z for o in ops for z in o[1:]] + [zt]
                hw_ = lambda z: xa * (zt - z) / (zt - G3)
                for za, zb in zip(zs, zs[1:]):
                    hole = next((o[0] for o in ops if o[1] <= za and zb <= o[2]), None)
                    ha, hb = hw_(za), hw_(zb)
                    parts_ = [((-ha, za), (ha, za), (hb, zb), (-hb, zb))] if hole is None else \
                        [((-ha, za), (-hole, za), (-hole, zb), (-hb, zb)), ((hole, za), (ha, za), (hb, zb), (hole, zb))]
                    for p in parts_:
                        q = [(x, yy + out * 0.1, z) for x, z in p]
                        quad('tynk', q if out < 0 else q[::-1])
        # hoist beam with pulley, rope and a netted crate hanging over the porch (A3: none, a bare arm read as a gallows)
        if not A3:
            hz = ZE + xa * math.tan(PITCH) * 0.78
            beam('belki_ciemne', (0, yf + 0.6, hz), (0, yf - 3.0, hz + 0.25), 0.55, 0.55)
            beam('belki_ciemne', (0, yf - 0.1, hz - 2.0), (0, yf - 1.8, hz + 0.05), 0.3, 0.3, up=(1, 0, 0))
            cyl('drewno_jasne', (0, yf - 2.6, hz - 0.35), 0.42, 0.18, 8, rot=(0, math.pi / 2, 0))
            tube('lina', (0, yf - 2.6 - 0.42, hz - 0.35), (0, yf - 3.02, G2 + 1.6), 0.05, 4)
            tube('lina', (0, yf - 2.6 + 0.42, hz - 0.35), (0.1, yf - 0.6, G3 + 0.8), 0.05, 4)
            crate(0, yf - 3.02, G2 - 0.2, (1.4, 1.3, 1.6), 0.3, 'drewno_jasne')
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2
                tube('lina', (0, yf - 3.02, G2 + 1.6), (0.9 * math.cos(a), yf - 3.02 + 0.85 * math.sin(a), G2 + 1.2), 0.04, 3)
        else:       # a pale board on the loft window's sill and a coil of rope on it (the two meshes of the old hoist stay)
            zb = G3 + 0.7 - 0.12
            bx('drewno_jasne', -1.35, 1.35, yf - 0.68, yf - 0.02, zb, zb + 0.12, bottom=True)
            for k, r_ in enumerate((0.3, 0.26)):
                cyl('lina', (0.85, yf - 0.36, zb + 0.18 + 0.11 * k), r_, 0.11, 8)
        # chimney (stone, through the right roof plane near the back)
        cx, cyy = 3.6, 5.4
        zr_here = ZE + (RX - cx) * math.tan(PITCH) - 0.6
        bx('kamien', cx - 0.9, cx + 0.9, cyy - 0.9, cyy + 0.9, zr_here - 2.0, ZR + 2.4)
        for k in range(int((ZR + 2.4 - zr_here) / 1.2)):
            zz = zr_here + k * 1.2
            bx(rng.choice(('kamien_ciemny', 'kamien_jasny')), cx - 0.96, cx + 0.96, cyy - 0.96, cyy + 0.96, zz, zz + 0.5,
               top=False)
        bx('kamien_ciemny', cx - 1.15, cx + 1.15, cyy - 1.15, cyy + 1.15, ZR + 2.4, ZR + 2.85, bottom=True)
        bx('sadza', cx - 0.5, cx + 0.5, cyy - 0.5, cyy + 0.5, ZR + 2.85, ZR + 2.9)
        # dormer on the right (east) roof plane
        dy0, dy1 = -2.2, 1.0
        dz0 = ZE + (RX - 5.0) * math.tan(PITCH) - 0.4
        dz1 = dz0 + 3.2
        bx('tynk', 4.2, 7.0, dy0, dy1, dz0 - 3.0, dz1, top=False)
        Wd = Wall((7.05, dy0), (0, 1), (1, 0))
        window(Wd, opening(0.8, dy1 - dy0 - 0.8, dz0 + 0.3, dz1 - 0.4, glow=True, shutters=False))
        for yy in (dy0, dy1):
            beam('belki', (7.05, yy, dz0 - 2.4), (7.05, yy, dz1), 0.4, 0.3, up=(1, 0, 0))
        for side_y, sgn in ((dy0 - 0.5, -1), (dy1 + 0.5, 1)):
            pass
        prism('dach', [(-(dy1 - dy0) / 2 - 0.7, 0), ((dy1 - dy0) / 2 + 0.7, 0), (0, 2.4)], 3.8, (5.8, (dy0 + dy1) / 2, dz1),
              (0, 0, math.pi / 2))
        beam('dach_listwy', (3.9, (dy0 + dy1) / 2, dz1 + 2.45), (7.8, (dy0 + dy1) / 2, dz1 + 2.45), 0.45, 0.45, up=(0, 1, 1))

    # ---------------------------------------------------------------- the sign: three golden balls + scales board
    section('szyld')
    with frame(SH):
        bxp, byp, bzp = -S1[0] - 0.1, S1[1] + 0.3, G1 + 3.6     # bracket root on the left front corner post
        L = 5.4
        tip = Vector((bxp - 0.2, byp - L, bzp))
        beam('metal', (bxp, byp, bzp), tuple(tip), 0.2, 0.2)
        beam('metal', (bxp, byp, bzp - 2.4), (bxp - 0.1, byp - L * 0.55, bzp - 0.05), 0.14, 0.14, up=(1, 0, 0))
        # scroll under the bar (approximated by a ring of short bars)
        cx_, cy_, cz_ = bxp - 0.1, byp - L * 0.4, bzp - 0.8
        for k in range(10):
            a0, a1 = k * 0.6, (k + 1) * 0.6
            r0, r1 = 0.7 - k * 0.055, 0.7 - (k + 1) * 0.055
            beam('metal', (cx_, cy_ + r0 * math.cos(a0), cz_ + r0 * math.sin(a0)),
                 (cx_, cy_ + r1 * math.cos(a1), cz_ + r1 * math.sin(a1)), 0.09, 0.09, up=(1, 0, 0))
        # three balls on a T-bar under the tip, 2 up / 1 down
        hx_, hy_ = tip.x, tip.y + 0.6
        tube('metal', (hx_, hy_, bzp), (hx_, hy_, bzp - 0.9), 0.05, 4)
        beam('metal', (hx_, hy_ - 1.35, bzp - 0.9), (hx_, hy_ + 1.35, bzp - 0.9), 0.14, 0.14, up=(1, 0, 0))
        for (dy, drop) in ((-1.25, 0.7), (1.25, 0.7), (0.0, 2.4)):
            tube('metal', (hx_, hy_ + dy, bzp - 0.9), (hx_, hy_ + dy, bzp - 0.9 - drop + 0.6), 0.04, 3, caps=False)
            sphere('zloto', (hx_, hy_ + dy, bzp - 0.9 - drop - 0.35), 1.0, 2 if A2 else 3)
        # board with brass scales under the balls, on two chains from the bar root
        by_c = byp - 2.0
        bz_top = bzp - 4.6
        for dy in (-1.0, 1.0):
            tube('metal', (bxp - 0.15, by_c + dy, bzp - 0.15), (bxp - 0.15, by_c + dy, bz_top), 0.035, 3, caps=False)
        box('belki_ciemne', (bxp - 0.15, by_c, bz_top - 1.15), (0.22, 2.9, 2.3))
        box('tkanina', (bxp - 0.15, by_c, bz_top - 1.15), (0.26, 2.5, 1.9))
        for sx in (-1, 1):
            xx = bxp - 0.15 + sx * 0.16
            box('mosiadz', (xx, by_c, bz_top - 0.55), (0.06, 1.7, 0.1))
            box('mosiadz', (xx, by_c, bz_top - 1.25), (0.06, 0.1, 1.4))
            for dy in (-0.75, 0.75):
                prism('mosiadz', [(-0.4, 0), (0.4, 0), (0.25, -0.25), (-0.25, -0.25)], 0.06, (xx, by_c + dy, bz_top - 1.25),
                      (0, 0, math.pi / 2))
                beam('mosiadz', (xx, by_c + dy, bz_top - 0.55), (xx, by_c + dy - 0.3, bz_top - 1.25), 0.03, 0.03)
                beam('mosiadz', (xx, by_c + dy, bz_top - 0.55), (xx, by_c + dy + 0.3, bz_top - 1.25), 0.03, 0.03)
            box('mosiadz', (xx, by_c, bz_top - 1.95), (0.06, 0.8, 0.12))
    # ---------------------------------------------------------------- outside clutter (crates, sacks, barrel)
    section('rekwizyty zewn.')
    crate(4.8, PORCH_Y + 1.3, F, (1.5, 1.4, 1.3), 0.1)
    crate(4.7, PORCH_Y + 1.25, F + 1.3, (1.1, 1.0, 1.0), -0.25, 'drewno_jasne')
    sack(6.0, PORCH_Y + 2.4, F, 0.8)
    sack(3.4, PORCH_Y + 1.0, F, 0.7, 'plotno_ciemne')
    # on the street, right of the porch
    crate(8.2, -12.2, 0.0, (1.7, 1.6, 1.5), 0.3)
    crate(8.4, -12.0, 1.5, (1.2, 1.1, 1.1), -0.2, 'drewno_jasne')
    barrel(8.4, -9.4, 0.0)
    sack(6.4, -12.8, 0.0, 0.9)
    # by the stair foot
    barrel(-9.6, -12.6, 0.0, 1.6, 0.65)
    sack(-8.2, -13.1, 0.0, 0.7)
    # moss at the plinth foot and soot above the shop window
    for k in range(7):
        x = rng.uniform(-6.0, 6.0)
        sphere('mech', (x, PORCH_Y - 0.05, 0.1), 0.6, 0, (1.4, 0.3, 0.5))
    quad('sadza', [(SHOP[0] - 0.3, S0[1] - 0.13, SHOP[3] + 0.5), (SHOP[1] + 0.3, S0[1] - 0.13, SHOP[3] + 0.5),
                   (SHOP[1] - 0.2, S0[1] - 0.13, SHOP[3] + 1.6), (SHOP[0] + 0.2, S0[1] - 0.13, SHOP[3] + 1.6)])
    return dict(F=F, G1=G1, top=None, footprint=(-S0[0] - 3.1, 10.0, -14.3, S2[2] + 1.0))


# ================================================================================================ BUILD B
def build_B():
    global NPC, FLOOR
    F = 3.2                       # ground floor (4 risers of 0.8)
    FLOOR = F
    C = Vector((0.0, 2.2))        # tower centre
    R = 7.2                       # outer radius at the floor
    T = 1.0                       # wall thickness
    N = 20                        # wall segments (18 deg)
    G1 = F + 10.0                 # ground storey ceiling
    ZT = 30.0                     # top of the stone shaft (corbels)
    HZ0, HZ1 = ZT + 1.2, ZT + 7.2  # timber hoarding
    RH = R + 1.3                  # hoarding radius
    BATTER = 0.5                  # plinth flare

    def ang(i):
        return math.radians(-90.0 + 18.0 * i)

    def P(a, r, z):
        return Vector((C.x + r * math.cos(a), C.y + r * math.sin(a), z))

    # segment i spans ang(i)..ang(i+1); door = segments 19 and 0 (around -90 deg)
    DOOR_SEGS = (19, 0)
    BOW_SEGS = (1, 2, 3)          # front-right, -72..-18 deg
    WIN_GROUND = {10: True, 14: True, 17: False}          # side/back windows on the ground floor (glow)
    WIN_UP = {0: (G1 + 3.0, G1 + 6.6, True), 4: (G1 + 3.0, G1 + 6.6, False), 8: (G1 + 4.0, G1 + 7.4, True),
              12: (G1 + 3.0, G1 + 6.6, True), 16: (G1 + 4.0, G1 + 7.4, False),
              2: (G1 + 10.6, G1 + 13.8, True), 6: (G1 + 10.6, G1 + 13.8, False), 10: (G1 + 10.6, G1 + 13.8, True),
              14: (G1 + 11.0, G1 + 14.0, False), 18: (G1 + 10.6, G1 + 13.8, True)}
    SLITS = {(3, 1), (7, 1), (11, 1), (15, 0), (19, 1), (9, 0), (17, 1)}

    def ring_wall(i, z0, z1, r_out, r_in, m_out, m_in, inner=True, top=False):
        a0, a1 = ang(i), ang(i + 1)
        quad(m_out, [P(a0, r_out, z0), P(a1, r_out, z0), P(a1, r_out, z1), P(a0, r_out, z1)])
        if inner:
            quad(m_in, [P(a1, r_in, z0), P(a0, r_in, z0), P(a0, r_in, z1), P(a1, r_in, z1)])
        if top:
            quad(m_out, [P(a0, r_out, z1), P(a1, r_out, z1), P(a1, r_in, z1), P(a0, r_in, z1)])

    def jamb(i_edge, z0, z1, r_out, r_in, m='kamien_jasny'):
        a = ang(i_edge)
        # side face of the opening at angle a (between r_in and r_out)
        q = [P(a, r_in, z0), P(a, r_out, z0), P(a, r_out, z1), P(a, r_in, z1)]
        quad(m, q)
        quad(m, q[::-1])

    def stone_courses(i, z0, z1, r_out, rows_h=1.3, skip=()):
        """Proud ashlar blocks on the outer face of segment i (1-2 per course), staggered."""
        a0, a1 = ang(i), ang(i + 1)
        n = int((z1 - z0) / rows_h)
        for r_ in range(n):
            za, zb = z0 + r_ * rows_h + 0.07, z0 + (r_ + 1) * rows_h - 0.07
            if any(sz0 < zb and sz1 > za for sz0, sz1 in skip):
                continue
            split = 0.5 + (0.22 if (r_ + i) % 2 else -0.22)
            for (t0, t1) in ((0.0, split), (split, 1.0)):
                if rng.random() < 0.58:
                    continue
                aa0, aa1 = a0 + (a1 - a0) * t0 + 0.012, a0 + (a1 - a0) * t1 - 0.012
                mm = rng.choice(('kamien', 'kamien', 'kamien_jasny', 'kamien_ciemny'))
                ro = r_out + 0.12
                q_out = [P(aa0, ro, za), P(aa1, ro, za), P(aa1, ro, zb), P(aa0, ro, zb)]
                quad(mm, q_out)
                quad(mm, [P(aa0, r_out, zb), P(aa0, ro, zb), P(aa1, ro, zb), P(aa1, r_out, zb)])
                quad(mm, [P(aa0, r_out, za), P(aa0, r_out, zb), P(aa0, ro, zb), P(aa0, ro, za)])
                quad(mm, [P(aa1, ro, za), P(aa1, ro, zb), P(aa1, r_out, zb), P(aa1, r_out, za)])

    # ---------------------------------------------------------------- plinth (battered), landing, stair
    section('cokol, podest, schody')
    for i in range(N):
        a0, a1 = ang(i), ang(i + 1)
        quad('kamien_ciemny', [P(a0, R + BATTER, -1.0), P(a1, R + BATTER, -1.0), P(a1, R, F + 0.6), P(a0, R, F + 0.6)])
        quad('zaprawa', [P(a0, R + BATTER + 0.05, -1.0), P(a1, R + BATTER + 0.05, -1.0), P(a1, R + BATTER + 0.05, 0.02),
                         P(a0, R + BATTER + 0.05, 0.02)])
    # string course at the floor line
    for i in range(N):
        if i in DOOR_SEGS:
            continue
        a0, a1 = ang(i), ang(i + 1)
        q = [P(a0, R + 0.3, F + 0.6), P(a1, R + 0.3, F + 0.6), P(a1, R + 0.3, F + 1.0), P(a0, R + 0.3, F + 1.0)]
        quad('kamien_jasny', q)
        quad('kamien_jasny', [P(a0, R, F + 1.0), P(a0, R + 0.3, F + 1.0), P(a1, R + 0.3, F + 1.0), P(a1, R, F + 1.0)])
    LX0, LX1, LY0 = -3.0, 3.0, -7.8
    LY1 = C.y - math.sqrt((R - 0.6) ** 2 - LX1 ** 2)          # touches the wall face behind
    bx('kamien_ciemny', LX0, LX1, LY0, LY1, -1.0, F - 0.25)
    plank_floor(LX0, LX1, LY0, LY1 + 0.6, F, along='x', w=0.8)
    bx('belki', LX0 - 0.1, LX1 + 0.1, LY0 - 0.15, LY0 + 0.1, F - 0.5, F + 0.02)
    # 4 steps down to -X (1.3 run)
    for k in range(4):
        zt = F - 0.8 * (k + 1)
        if zt <= 0.01:
            break
        sx1 = LX0 - 1.3 * k
        sx0 = sx1 - 1.3
        bx('kamien', sx0, sx1, LY0, LY0 + 3.0, -1.0, zt - 0.1)
        bx('kamien_jasny', sx0 - 0.08, sx1, LY0 - 0.05, LY0 + 3.0, zt - 0.1, zt)
    # parapet on the landing front and the stair outer side (stone, low)
    bx('kamien', LX0 + 0.4, LX1 + 0.1, LY0 - 0.15, LY0 + 0.55, F, F + 1.2)
    bx('kamien_jasny', LX0 + 0.3, LX1 + 0.2, LY0 - 0.25, LY0 + 0.65, F + 1.2, F + 1.55)
    bx('kamien', LX1 - 0.2, LX1 + 0.5, LY0 - 0.15, LY1 - 0.4, F, F + 1.2)
    bx('kamien_jasny', LX1 - 0.3, LX1 + 0.6, LY0 - 0.25, LY1 - 0.3, F + 1.2, F + 1.55)
    # threshold through the wall
    for i in DOOR_SEGS:
        a0, a1 = ang(i), ang(i + 1)
        quad('kamien_jasny', [P(a0, R - T - 0.05, F + 0.05), P(a1, R - T - 0.05, F + 0.05), P(a1, R + 0.05, F + 0.05),
                              P(a0, R + 0.05, F + 0.05)][::-1])
    cobble_apron(-11.0, 10.0, -13.0, LY0, 0.0)
    bx('zaprawa', -11.0, 10.0, -13.3, -13.0, -0.6, 0.02)

    # ---------------------------------------------------------------- shaft walls
    section('wieza')
    r_in = R - T
    taper = 0.012                  # the shaft narrows a little with height

    def rad(z):
        return R - taper * max(0.0, z - F)

    bands = [F + 0.6, F + 8.0, G1, G1 + 3.0, G1 + 6.6, G1 + 10.6, G1 + 14.0, ZT]
    for i in range(N):
        a0, a1 = ang(i), ang(i + 1)
        ops = []
        if i in DOOR_SEGS:
            ops.append((F + 0.6, F + 8.0))
        if i in BOW_SEGS:
            ops.append((F + 1.6, F + 7.6))
        if i in WIN_GROUND:
            ops.append((F + 3.0, F + 6.6))
        if i in WIN_UP:
            ops.append(WIN_UP[i][:2])
        zs = sorted(set(bands + [z for o in ops for z in o]))
        for za, zb in zip(zs, zs[1:]):
            if any(o[0] <= za and zb <= o[1] for o in ops):
                continue
            ro0, ro1 = rad(za), rad(zb)
            # outer (tapered) and inner faces; above the ceiling only the outside (dach_)
            grp = 'dach' if za >= G1 - 1e-3 else 'lomb'
            with group(grp):
                mm = 'kamien' if (i + int(za)) % 3 else 'kamien_ciemny'
                quad(mm, [P(a0, ro0, za), P(a1, ro0, za), P(a1, ro1, zb), P(a0, ro1, zb)])
                if grp == 'lomb':
                    quad('tynk_wn', [P(a1, r_in, za), P(a0, r_in, za), P(a0, r_in, zb), P(a1, r_in, zb)])
        # jambs / heads / sills of openings
        for (z0, z1) in ops:
            grp = 'dach' if z0 >= G1 - 1e-3 else 'lomb'
            with group(grp):
                if i in DOOR_SEGS or i in BOW_SEGS:
                    pass
                else:
                    jamb(i, z0, z1, rad(z0), r_in)
                    jamb(i + 1, z0, z1, rad(z0), r_in)
                quad('kamien_jasny', [P(a0, r_in, z1), P(a1, r_in, z1), P(a1, rad(z1), z1), P(a0, rad(z1), z1)])
                quad('kamien_jasny', [P(a0, rad(z0), z0), P(a1, rad(z0), z0), P(a1, r_in, z0), P(a0, r_in, z0)])
        with group('dach'):
            stone_courses(i, G1, ZT - 0.4, rad(G1) - 0.05, 1.8,
                          skip=[WIN_UP[i][:2]] if i in WIN_UP else [])
        if i not in DOOR_SEGS and i not in BOW_SEGS:
            stone_courses(i, F + 1.0, G1, R - 0.05, 1.7, skip=[(F + 3.0, F + 6.6)] if i in WIN_GROUND else [])
    # door jambs (outer ends of the door opening)
    jamb(19, F + 0.6, F + 8.0, R, r_in, 'kamien_jasny')
    jamb(1, F + 0.6, F + 8.0, R, r_in, 'kamien_jasny')
    jamb(1, F + 1.6, F + 7.6, R, r_in, 'kamien_jasny')
    jamb(4, F + 1.6, F + 7.6, R, r_in, 'kamien_jasny')
    # door: round arch of voussoirs over the opening, open leaf inside
    a_mid = ang(0)
    dc = P(a_mid, R, F + 8.0)
    tng = Vector((-math.sin(a_mid), math.cos(a_mid), 0))   # tangent (x+)
    nrm = Vector((math.cos(a_mid), math.sin(a_mid), 0))
    hw = R * math.sin(math.radians(18))                     # half width of the 2-segment opening
    for k in range(9):
        t0, t1 = math.pi * k / 9, math.pi * (k + 1) / 9
        rr0, rr1 = hw * 0.98, hw + 0.9 + (0.4 if k == 4 else 0.0)
        pa = [dc + tng * (r_ * math.cos(t)) + Vector((0, 0, r_ * math.sin(t) * 0.55)) for t in (t0, t1) for r_ in (rr0, rr1)]
        bm = bmesh.new()
        vs = []
        for p in pa:
            vs.append(bm.verts.new(p - nrm * 0.15))
            vs.append(bm.verts.new(p + nrm * 0.35))
        # pa order: (t0,r0),(t0,r1),(t1,r0),(t1,r1) -> 8 verts
        f_ = [(0, 2, 6, 4), (1, 5, 7, 3), (0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6)]
        for f in f_:
            bm.faces.new([vs[j] for j in f])
        put_bm('kamien_jasny' if k != 4 else 'kamien', bm)
    # tympanum fill (dark wood) above the door lintel line
    for i in DOOR_SEGS:
        a0, a1 = ang(i), ang(i + 1)
        quad('drzwi', [P(a0, R - 0.3, F + 8.0), P(a1, R - 0.3, F + 8.0), P(a1, R - 0.3, F + 8.0 + 0.55 * hw * (1 - abs(
            math.degrees(a1 - a_mid)) / 18 * 0.4)), P(a0, R - 0.3, F + 8.0 + 0.55 * hw * (1 - abs(math.degrees(a0 - a_mid)) / 18 * 0.4))])
    # wall above the door between voussoirs and the band
    for i in DOOR_SEGS:
        a0, a1 = ang(i), ang(i + 1)
        quad('kamien', [P(a0, R, F + 8.0), P(a1, R, F + 8.0), P(a1, R, G1), P(a0, R, G1)])
        quad('tynk_wn', [P(a1, r_in, F + 8.0), P(a0, r_in, F + 8.0), P(a0, r_in, G1), P(a1, r_in, G1)])
    # open door leaf against the inner wall (left)
    hp = P(ang(19), r_in - 0.1, F)
    with frame(xform(tuple(hp), (0, 0, math.radians(102)))):
        bx('drzwi', 0, 2 * hw - 0.3, -0.22, 0, 0.05, 7.4, bottom=False)
        for zz in (1.2, 3.8, 6.4):
            bx('metal', 0.1, 2 * hw - 0.6, -0.28, -0.22, zz - 0.15, zz + 0.15)
    # ground floor windows (frames + panes + shutters) on the flat chords
    def seg_window(i, z0, z1, glow, grp='lomb', slit=False):
        a0, a1 = ang(i), ang(i + 1)
        r_ = rad(z0)
        p0, p1 = P(a0, r_, 0), P(a1, r_, 0)
        u = (p1 - p0).normalized()
        o = Vector((u.y, -u.x, 0))
        W = Wall((p0.x, p0.y), (u.x, u.y), (o.x, o.y))
        L = (p1 - p0).length
        with group(grp):
            if slit:
                W.face('szyba_ciemna', L / 2 - 0.25, L / 2 + 0.25, z0, z1, -0.3)
                W.slab('kamien_jasny', L / 2 - 0.7, L / 2 + 0.7, z0 - 0.4, z0, -0.2, 0.2)
                W.slab('kamien_jasny', L / 2 - 0.7, L / 2 + 0.7, z1, z1 + 0.4, -0.2, 0.2)
            else:
                window(W, opening(0.25, L - 0.25, z0, z1, glow=glow, shutters=True), frame_m='belki')
                # stone lintel
                W.slab('kamien_jasny', -0.1, L + 0.1, z1 + 0.25, z1 + 0.85, -0.25, 0.3)
    for i, glow in WIN_GROUND.items():
        seg_window(i, F + 3.0, F + 6.6, glow)
    for i, (z0, z1, glow) in WIN_UP.items():
        seg_window(i, z0, z1, glow, 'dach')
    for (i, lvl) in SLITS:
        if i in WIN_UP or i in WIN_GROUND:
            continue
        z0 = G1 + 2.0 + lvl * 8.0
        seg_window(i, z0, z0 + 2.6, False, 'dach', slit=True)

    # ---------------------------------------------------------------- bow window (round bay, 5 facets)
    section('okno wykuszowe')
    a_b = (ang(BOW_SEGS[0]) + ang(BOW_SEGS[-1] + 1)) / 2
    bc = P(a_b, R - 0.5, 0)
    bt = Vector((-math.sin(a_b), math.cos(a_b), 0))
    bn = Vector((math.cos(a_b), math.sin(a_b), 0))
    BR = 3.1
    bz0, bz1 = F + 1.6, F + 7.6
    pts = []
    for k in range(6):
        t = math.pi * k / 5
        pts.append(bc + bt * (BR * math.cos(t)) + bn * (BR * math.sin(t) * 1.0 + 0.0))
    # base corbel (stone, tapering down) and the bay floor (display bench)
    bm = bmesh.new()
    top = [bm.verts.new(p + Vector((0, 0, bz0 - 0.1))) for p in pts]
    bot = [bm.verts.new(bc + (p - bc) * 0.45 + Vector((0, 0, bz0 - 1.6))) for p in pts]
    for k in range(5):
        bm.faces.new((bot[k], bot[k + 1], top[k + 1], top[k]))
    bm.faces.new(top)
    bm.faces.new(bot[::-1])
    put_bm('kamien', bm)
    bm = bmesh.new()
    vs = [bm.verts.new(p + Vector((0, 0, bz0))) for p in pts]
    vs += [bm.verts.new(bc - bn * 1.2 + bt * (BR) + Vector((0, 0, bz0))), bm.verts.new(bc - bn * 1.2 - bt * BR + Vector((0, 0, bz0)))]
    bm.faces.new(vs[:6] + [vs[7], vs[6]][::-1][::-1])
    put_bm('deski_jasne', bm)
    # facets: posts, sill and head rails, lattice panes (light glass), transom
    for k in range(5):
        p0, p1 = pts[k], pts[k + 1]
        u = (p1 - p0).normalized()
        o = Vector((u.y, -u.x, 0))
        if o.dot(bn) < 0:
            o = -o
        W = Wall((p0.x, p0.y), (u.x, u.y), (o.x, o.y))
        L = (p1 - p0).length
        W.slab('belki', -0.2, 0.2, bz0, bz1, -0.25, 0.2)
        W.slab('belki', 0, L, bz0, bz0 + 0.5, -0.3, 0.25)
        W.slab('belki', 0, L, bz1 - 0.6, bz1, -0.3, 0.25)
        W.slab('belki', 0, L, bz1 - 1.9, bz1 - 1.7, -0.2, 0.1)
        W.face('szyba', 0.2, L - 0.2, bz0 + 0.5, bz1 - 0.6, -0.05)
        W.face('szyba', 0.2, L - 0.2, bz0 + 0.5, bz1 - 0.6, -0.08, out=False)
        n_ = 2
        for j in range(1, n_ + 1):
            t = j / (n_ + 1)
            W.beam('metal', L * t - 0.5, bz0 + 0.5, L * t + 0.5, bz1 - 1.9, 0.05, 0.05, 0.02)
            W.beam('metal', L * t + 0.5, bz0 + 0.5, L * t - 0.5, bz1 - 1.9, 0.05, 0.05, 0.02)
        W.beam('metal', L * 0.5, bz1 - 1.7, L * 0.5, bz1 - 0.6, 0.06, 0.06, 0.02)
    p_last = pts[5]
    W = Wall((p_last.x, p_last.y), tuple(bn.xy), tuple(bt.xy))
    # bay roof: half cone (slate) with a lead-grey ridge knob
    bm = bmesh.new()
    apex = bm.verts.new(bc + bn * 0.2 + Vector((0, 0, bz1 + 2.6)))
    rim = [bm.verts.new(bc + (p - bc) * 1.18 + Vector((0, 0, bz1 - 0.1))) for p in pts]
    for k in range(5):
        bm.faces.new((rim[k], rim[k + 1], apex))
    put_bm('dach', bm)
    for k in range(5):
        beam('dach_listwy', bc + (pts[k] - bc) * 1.18 + Vector((0, 0, bz1 + 0.05)),
             bc + (pts[k + 1] - bc) * 1.18 + Vector((0, 0, bz1 + 0.05)), 0.3, 0.3)
    sphere('mosiadz', bc + bn * 0.2 + Vector((0, 0, bz1 + 2.75)), 0.25, 1)
    # treasures in the bow (on the bench at bz0)
    zb = bz0
    q = lambda f, s: bc + bt * f + bn * s
    p = q(-1.4, 1.2)
    helmet(p.x, p.y, zb + 1.2, 1.0, 0.4)
    lathe('drewno', (p.x, p.y, zb), [(0.4, 0), (0.12, 0.15), (0.1, 1.1), (0.4, 1.2)], 6, cap0=False)
    p = q(1.5, 1.1)
    owl(p.x, p.y, zb, 0.95, a_b - math.pi / 2 + 0.3)
    p = q(0.1, 1.9)
    candlestick(p.x, p.y, zb, 1.7, arms=True)
    p = q(0.0, 0.4)
    chest(p.x, p.y, zb, 1.5, 0.95, 0.95, a_b - math.pi / 2, open_=True, gold=True)
    p = q(-0.9, 2.2)
    goblet(p.x, p.y, zb, 1.2)
    p = q(1.0, 2.1)
    urn(p.x, p.y, zb, 1.0, 'mosiadz')
    p = q(-2.2, 0.3)
    shield_round((p.x, p.y, zb + 1.3), tuple(bn * 1.0 + Vector((0, 0, 0.2))), 1.0, 'dywan_cz')
    p0_, p1_ = q(-1.8, -0.6), q(1.9, -0.6)
    rug_roll((p0_.x, p0_.y, zb + 0.4), (p1_.x, p1_.y, zb + 0.4), 0.38, 'dywan_nieb')
    p = q(2.2, 0.2)
    coins(p.x, p.y, zb, 0.32)
    lam_bow = hanging_lantern(bc.x + bn.x * 0.9, bc.y + bn.y * 0.9, bz1 - 0.2, 0.3, 0.7)
    LIGHTS.append((lam_bow, 200.0, WARM, 'lampka w oknie wykuszowym'))

    # ---------------------------------------------------------------- balcony with hanging goods (above the door)
    section('balkon')
    BZ = G1 + 0.2
    BX0, BX1 = -5.2, 2.6
    BY0 = -8.4
    BY1 = C.y - math.sqrt(rad(BZ) ** 2 - BX0 ** 2) + 0.3
    bx('deski', BX0, BX1, BY0, BY1 + 1.5, BZ - 0.3, BZ, bottom=True)
    # corbel brackets (diagonal struts into the wall)
    for xx in (BX0 + 0.6, (BX0 + BX1) / 2, BX1 - 0.6):
        wy = C.y - math.sqrt(R ** 2 - xx ** 2)
        beam('belki', (xx, wy + 0.2, BZ - 3.2), (xx, BY0 + 0.6, BZ - 0.3), 0.4, 0.4, up=(1, 0, 0))
        bx('belki', xx - 0.25, xx + 0.25, BY0 + 0.2, wy + 0.4, BZ - 0.85, BZ - 0.3, bottom=True)
    bx('belki_ciemne', BX0 - 0.1, BX1 + 0.1, BY0 - 0.2, BY0 + 0.2, BZ - 0.75, BZ + 0.05, bottom=True)
    # railing
    RZ = BZ + 3.0
    for xx in (BX0 + 0.1, BX1 - 0.1):
        bx('belki', xx - 0.18, xx + 0.18, BY0 - 0.05, BY0 + 0.31, BZ, RZ)
    for yy in (BY0, ):
        beam('belki', (BX0, BY0 + 0.13, RZ), (BX1, BY0 + 0.13, RZ), 0.35, 0.25)
        beam('belki', (BX0, BY0 + 0.13, BZ + 0.6), (BX1, BY0 + 0.13, BZ + 0.6), 0.2, 0.2)
    for k in range(13):
        xx = BX0 + 0.5 + k * (BX1 - BX0 - 1.0) / 12
        bx('belki_ciemne', xx - 0.07, xx + 0.07, BY0 + 0.06, BY0 + 0.2, BZ + 0.6, RZ - 0.1, top=False)
    for xx in (BX0 + 0.1, BX1 - 0.1):
        wy = C.y - math.sqrt(R ** 2 - xx ** 2)
        beam('belki', (xx, BY0 + 0.13, RZ), (xx, wy, RZ), 0.3, 0.25)
    # goods: rugs over the rail, pots + lantern + birdcage hanging from a pole under a little lean-to roof
    hanging_rug((-3.4, BY0 + 0.13, RZ + 0.1), 2.2, 4.2, 0.0, 'dywan_cz', 0.5)
    hanging_rug((-0.6, BY0 + 0.13, RZ + 0.1), 1.8, 3.4, 0.0, 'dywan_nieb', 0.4)
    hanging_rug((1.7, BY0 + 0.13, RZ + 0.1), 1.2, 2.6, 0.0, 'dywan_zl', 0.4)
    # pole on brackets above the balcony for hanging wares
    PZ = BZ + 6.2
    beam('belki_ciemne', (BX0 - 0.4, BY0 + 0.6, PZ), (BX1 + 0.2, BY0 + 0.6, PZ), 0.3, 0.3)
    for xx in (BX0 + 0.2, BX1 - 0.2):
        wy = C.y - math.sqrt(R ** 2 - xx ** 2)
        beam('belki_ciemne', (xx, wy, PZ), (xx, BY0 + 0.6, PZ), 0.26, 0.26)
        beam('belki_ciemne', (xx, wy, PZ - 2.0), (xx, BY0 + 1.6, PZ), 0.2, 0.2, up=(1, 0, 0))
    # a lean-to canopy over it
    bm = bmesh.new()
    a_ = [bm.verts.new(v) for v in ((BX0 - 0.8, BY0 - 0.4, PZ + 0.4), (BX1 + 0.6, BY0 - 0.4, PZ + 0.4),
                                     (BX1 + 0.6, BY1 + 1.2, PZ + 2.4), (BX0 - 0.8, BY1 + 1.2, PZ + 2.4))]
    bm.faces.new(a_)
    put_bm('dach_drugi', bm)
    for k in range(5):
        t = (k + 0.5) / 5
        y_ = BY0 - 0.4 + (BY1 + 1.6 - BY0) * t
        beam('dach_listwy', (BX0 - 0.8, y_, PZ + 0.5 + 2.0 * t), (BX1 + 0.6, y_, PZ + 0.5 + 2.0 * t), 0.28, 0.12,
             up=(0, -0.7, 1))
    hanging_pot(1.6, BY0 + 0.6, PZ, 0.5, 'miedz')
    hanging_pot(-3.6, BY0 + 0.6, PZ, 1.1, 'mosiadz')
    birdcage(-1.6, BY0 + 0.6, PZ, 0.4)
    hanging_pot(0.2, BY0 + 0.6, PZ, 0.8, 'miedz')
    lam_bal = hanging_lantern(BX0 + 0.9, BY0 + 0.6, PZ, 0.35, 0.9)
    LIGHTS.append((lam_bal, 260.0, WARM, 'latarnia na balkonie (szyld)'))
    crate(BX1 - 1.0, BY1 - 0.4, BZ, (1.3, 1.2, 1.2), 0.3)
    sack(BX0 + 1.0, BY1 - 0.3, BZ, 0.7)
    # balcony door (closed) in the wall behind
    a_bd = ang(0)
    hp = P(a_bd, rad(BZ), BZ)
    seg_p0, seg_p1 = P(ang(19), rad(BZ), 0), P(ang(1), rad(BZ), 0)
    with group('dach'):
        for i in (19, 0):
            a0, a1 = ang(i), ang(i + 1)
            quad('drzwi', [P(a0, rad(BZ) + 0.13, BZ), P(a1, rad(BZ) + 0.13, BZ), P(a1, rad(BZ) + 0.13, BZ + 6.0),
                           P(a0, rad(BZ) + 0.13, BZ + 6.0)])
        for zz in (BZ + 1.5, BZ + 4.5):
            beam('metal', P(ang(19) + 0.05, rad(BZ) + 0.2, zz), P(ang(1) - 0.05, rad(BZ) + 0.2, zz), 0.25, 0.08)
        beam('kamien_jasny', P(ang(19), rad(BZ) + 0.1, BZ + 6.3), P(ang(1), rad(BZ) + 0.1, BZ + 6.3), 0.6, 0.4)

    # ---------------------------------------------------------------- the sign: giant brass scales
    section('szyld')
    # an oak arm projects from the pole's left end over the street (-Y); the balance hangs face-on to the street
    root = Vector((BX0 + 0.3, BY0 + 0.6, PZ + 0.1))
    arm_end = Vector((BX0 - 0.3, BY0 - 4.6, PZ + 0.5))
    beam('belki_ciemne', root, arm_end, 0.45, 0.45, up=(1, 0, 0))
    beam('metal', (BX0 - 0.1, BY0 - 3.2, PZ + 0.35), (BX0 + 0.3, BY0 + 0.6, PZ + 3.6), 0.1, 0.1, up=(1, 0, 0))
    sc = Vector((arm_end.x, arm_end.y + 0.6, PZ))
    tube('metal', sc + Vector((0, 0, 0.4)), sc - Vector((0, 0, 0.7)), 0.05, 4)
    sz = PZ - 0.8
    sphere('mosiadz', (sc.x, sc.y, sz), 0.32, 1)
    cyl('mosiadz', (sc.x, sc.y, sz - 1.0), 0.13, 1.8, 6)
    sphere('mosiadz', (sc.x, sc.y, sz - 2.0), 0.28, 1)
    cyl('mosiadz', (sc.x, sc.y, sz + 0.65), 0.09, 1.0, 4, r2=0.0)          # pointer up
    BW = 2.8
    for sx in (-1, 1):
        pts_ = [Vector((sc.x + sx * BW * k / 3, sc.y, sz - 0.3 * (k / 3) ** 2 + (0.18 * sx * k / 3))) for k in range(4)]
        for p0, p1 in zip(pts_, pts_[1:]):
            beam('mosiadz', p0, p1, 0.22, 0.22, up=(0, 1, 0))
        endp = pts_[-1]
        sphere('mosiadz', endp, 0.18, 0)
        pz = sz - 2.8 + (0.35 if sx > 0 else -0.1)
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            tube('metal', endp, (endp.x + 0.8 * math.cos(a), endp.y + 0.8 * math.sin(a), pz + 0.28), 0.03, 3, caps=False)
        lathe('mosiadz', (endp.x, endp.y, pz), [(0.14, 0), (0.8, 0.24), (0.92, 0.34)], 8, cap0=True, cap1=False)
        if sx > 0:
            coins(endp.x, endp.y, pz + 0.12, 0.38)
        else:
            goblet(endp.x, endp.y, pz + 0.15, 0.9)

    # ---------------------------------------------------------------- top: corbels, hoarding, cone roof
    section('wieza gora')
    with group('dach'):
        rt = rad(ZT)
        for i in range(N):
            a0, a1 = ang(i), ang(i + 1)
            am = (a0 + a1) / 2
            # corbel
            p_in, p_out = P(am, rt - 0.2, ZT - 1.6), P(am, RH - 0.1, ZT + 0.6)
            beam('kamien_jasny', P(am, rt - 0.1, ZT - 1.8), P(am, RH - 0.2, ZT + 0.3), 0.7, 0.7,
                 up=(math.cos(am), math.sin(am), 0))
            # floor ring of the hoarding
            quad('belki_ciemne', [P(a1, rt, ZT + 0.6), P(a0, rt, ZT + 0.6), P(a0, RH, ZT + 0.6), P(a1, RH, ZT + 0.6)])
            quad('belki_ciemne', [P(a0, RH, ZT + 0.6), P(a1, RH, ZT + 0.6), P(a1, RH, HZ0), P(a0, RH, HZ0)])
            # half-timbered hoarding walls
            quad('tynk' if i % 4 else 'tynk_stary', [P(a0, RH - 0.1, HZ0), P(a1, RH - 0.1, HZ0), P(a1, RH - 0.1, HZ1),
                                                     P(a0, RH - 0.1, HZ1)])
            beam('belki', P(a0, RH, HZ0), P(a0, RH, HZ1), 0.42, 0.32, up=(math.cos(a0), math.sin(a0), 0))
            if i % 4 != 1:
                beam('belki', P(a0 + 0.02, RH, HZ0 + 0.4), P(a1 - 0.02, RH, HZ1 - 0.4), 0.3, 0.28,
                     up=(math.cos(am), math.sin(am), 0))
            else:
                # small windows (every other bay), most of them glowing
                p0, p1 = P(a0, RH, 0), P(a1, RH, 0)
                u = (p1 - p0).normalized()
                o = Vector((u.y, -u.x, 0))
                W = Wall((p0.x, p0.y), (u.x, u.y), (o.x, o.y))
                L = (p1 - p0).length
                window(W, opening(0.6, L - 0.6, HZ0 + 1.6, HZ1 - 1.3, glow=(i % 8 == 1), shutters=False))
        for zz in (HZ0 + 0.2, HZ1 - 0.25):
            for i in range(N):
                a0, a1 = ang(i), ang(i + 1)
                beam('belki', P(a0, RH + 0.05, zz), P(a1, RH + 0.05, zz), 0.45, 0.32,
                     up=(math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0))
        # cone roof (slight bell flare at the eave), slate courses as rings, a finial and a weather-vane key
        RR = RH + 1.6
        ZC0 = HZ1 - 0.4
        ZAP = ZC0 + 17.0
        prof = [(RR, ZC0), (RR - 1.2, ZC0 + 1.4), (RR * 0.55, ZC0 + 8.5), (0.35, ZAP)]
        NS = 16
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for k in range(NS):
                a0, a1 = 2 * math.pi * k / NS, 2 * math.pi * (k + 1) / NS
                quad('dach', [(C.x + r0 * math.cos(a0), C.y + r0 * math.sin(a0), z0),
                              (C.x + r0 * math.cos(a1), C.y + r0 * math.sin(a1), z0),
                              (C.x + r1 * math.cos(a1), C.y + r1 * math.sin(a1), z1),
                              (C.x + r1 * math.cos(a0), C.y + r1 * math.sin(a0), z1)])
        for k in range(NS):     # underside of the eave
            a0, a1 = 2 * math.pi * k / NS, 2 * math.pi * (k + 1) / NS
            quad('belki_ciemne', [(C.x + RR * math.cos(a1), C.y + RR * math.sin(a1), ZC0),
                                  (C.x + RR * math.cos(a0), C.y + RR * math.sin(a0), ZC0),
                                  (C.x + RH * math.cos(a0), C.y + RH * math.sin(a0), HZ1),
                                  (C.x + RH * math.cos(a1), C.y + RH * math.sin(a1), HZ1)])

        def cone_r(z):
            for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
                if z0 <= z <= z1:
                    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
            return 0.3
        for j in range(6):
            z = ZC0 + 0.5 + j * 2.6
            rr = cone_r(z) + 0.1
            ring_n = 12
            for k in range(ring_n):
                a0, a1 = 2 * math.pi * k / ring_n + jit(0.02), 2 * math.pi * (k + 1) / ring_n
                beam('dach_listwy', (C.x + rr * math.cos(a0), C.y + rr * math.sin(a0), z + jit(0.05)),
                     (C.x + rr * math.cos(a1), C.y + rr * math.sin(a1), z + jit(0.05)), 0.28, 0.12,
                     up=(math.cos(a0), math.sin(a0), 0.6))
        tube('metal', (C.x, C.y, ZAP - 0.5), (C.x, C.y, ZAP + 3.6), 0.1, 5)
        sphere('zloto', (C.x, C.y, ZAP + 0.8), 0.45, 1)
        # weather vane: a big key (the pawnbroker's) turning on the spire
        beam('metal', (C.x, C.y - 1.4, ZAP + 3.0), (C.x, C.y + 1.0, ZAP + 3.0), 0.12, 0.12, up=(1, 0, 0))
        cyl('metal', (C.x, C.y - 1.7, ZAP + 3.0), 0.4, 0.1, 8, rot=(0, math.pi / 2, 0))
        cyl('okna' if False else 'zelazo', (C.x, C.y - 1.7, ZAP + 3.0), 0.2, 0.14, 6, rot=(0, math.pi / 2, 0))
        bx('metal', C.x - 0.05, C.x + 0.05, C.y + 0.4, C.y + 0.75, ZAP + 2.4, ZAP + 3.0)
        bx('metal', C.x - 0.05, C.x + 0.05, C.y + 0.8, C.y + 1.0, ZAP + 2.5, ZAP + 3.0)
        # a dormer-hoist on the cone (front): small gable with a pulley beam and a rope down to the balcony pole
        a_h = math.radians(-90)
        hz0 = ZC0 + 1.0
        hcp = P(a_h, RR - 1.6, hz0)
        prism('tynk', [(-1.4, 0), (1.4, 0), (1.4, 2.4), (0, 3.8), (-1.4, 2.4)], 2.4, tuple(hcp + Vector((0, -0.6, 0))))
        for sx in (-1, 1):
            quad('dach', [hcp + Vector((0, -2.2, 3.7)), hcp + Vector((0, 1.6, 4.6)), hcp + Vector((sx * 1.9, 1.6, 2.4)),
                          hcp + Vector((sx * 1.9, -2.2, 2.1))][::sx])
        beam('belki_ciemne', hcp + Vector((0, -2.0, 3.8)), hcp + Vector((0, 1.6, 4.5)), 0.4, 0.4, up=(0, 0, 1))
        Wh = Wall((hcp.x - 1.4, hcp.y - 1.85), (1, 0), (0, -1))
        window(Wh, opening(0.6, 2.2, 0.4 + hz0, 2.2 + hz0, glow=True, shutters=False))
        beam('belki_ciemne', hcp + Vector((0, -1.6, 3.2)), hcp + Vector((0, -4.6, 3.2)), 0.4, 0.4)
        cyl('drewno_jasne', hcp + Vector((0, -4.2, 2.85)), 0.32, 0.16, 8, rot=(0, math.pi / 2, 0))
        tube('lina', hcp + Vector((0, -4.52, 2.85)), (hcp.x, hcp.y - 4.52, PZ + 4.0), 0.05, 4)
        crate(hcp.x, hcp.y - 4.52, PZ + 2.3, (1.2, 1.1, 1.3), 0.2, 'drewno_jasne')
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            tube('lina', (hcp.x, hcp.y - 4.52, PZ + 4.0), (hcp.x + 0.75 * math.cos(a), hcp.y - 4.52 + 0.7 * math.sin(a),
                                                            PZ + 3.6), 0.04, 3)
    # chimney stack up the back wall (stone), above the hoarding
    with group('dach'):
        a_c = math.radians(60)
        cp = P(a_c, R + 0.6, 0)
        bx('kamien', cp.x - 1.0, cp.x + 1.0, cp.y - 0.9, cp.y + 0.9, G1 - 1.0, ZT + 13.0)
        for k in range(int((ZT + 13 - G1) / 2.2)):
            zz = G1 + k * 2.2
            bx(rng.choice(('kamien_ciemny', 'kamien_jasny')), cp.x - 1.06, cp.x + 1.06, cp.y - 0.96, cp.y + 0.96, zz,
               zz + 0.7, top=False)
        bx('kamien_ciemny', cp.x - 1.25, cp.x + 1.25, cp.y - 1.15, cp.y + 1.15, ZT + 13.0, ZT + 13.5, bottom=True)
        bx('sadza', cp.x - 0.55, cp.x + 0.55, cp.y - 0.45, cp.y + 0.45, ZT + 13.5, ZT + 13.55)
    bx('kamien', cp.x - 1.0, cp.x + 1.0, cp.y - 0.9, cp.y + 0.9, -1.0, G1 - 1.0)
    # moss and soot
    for k in range(10):
        a = rng.uniform(0, 2 * math.pi)
        sphere('mech', P(a, R + BATTER * 0.6, 0.6), 0.7, 0, (1.4, 1.4, 0.45))

    # door lantern on the right jamb
    pdl = P(ang(1) + 0.05, R + 0.1, 0)
    u = Vector((-math.sin(ang(1)), math.cos(ang(1)), 0))
    o = Vector((math.cos(ang(1)), math.sin(ang(1)), 0))
    Wd = Wall((pdl.x, pdl.y), (u.x, u.y), (o.x, o.y))
    lam = wall_lantern(Wd, 0.6, F + 6.2, 0.85)
    LIGHTS.append((lam, 300.0, WARM, 'latarnia przy drzwiach'))
    NPC = (0.4, LY0 + 1.6, F)

    # ---------------------------------------------------------------- interior
    section('wnetrze')
    ri = r_in

    def chord_clip(xm, w):
        h = math.sqrt(max(0.0, ri ** 2 - (abs(xm - C.x) + w / 2) ** 2))
        return C.y - h, C.y + h
    plank_floor(C.x - ri, C.x + ri, C.y - ri, C.y + ri, F, along='y', w=0.95, clip=chord_clip)
    # counter: straight with a return, in front of the back-right
    cy0, cy1 = C.y + 0.6, C.y + 1.8
    cx0, cx1 = C.x - 2.2, C.x + 4.4
    bx('deski_ciemne', cx0, cx1, cy0, cy1, F, F + 3.3)
    bx('belki', cx0 - 0.15, cx1 + 0.15, cy0 - 0.15, cy1 + 0.1, F + 3.3, F + 3.6)
    for k in range(6):
        xx = cx0 + 0.3 + k * (cx1 - cx0 - 0.6) / 5
        bx('belki', xx - 0.12, xx + 0.12, cy0 - 0.08, cy0, F, F + 3.3, top=False)
    bx('deski_ciemne', cx1 - 1.2, cx1, cy1, cy1 + 2.2, F, F + 3.3)
    bx('belki', cx1 - 1.35, cx1 + 0.15, cy1, cy1 + 2.3, F + 3.3, F + 3.6)
    scales(C.x + 0.6, C.y + 1.2, F + 3.6, 0.9)
    book(C.x + 2.6, C.y + 1.15, F + 3.6, -0.2, open_=True)
    coins(C.x - 1.4, C.y + 1.1, F + 3.6, 0.35)
    candlestick(C.x + 3.8, C.y + 2.6, F + 3.6, 1.0)
    goblet(C.x - 0.5, C.y + 1.3, F + 3.6, 0.9, 'zloto')
    # curved shelves along the back wall (segments 4..9 = -18..+90 deg... use 5..9)
    for i in range(5, 10):
        a0, a1 = ang(i), ang(i + 1)
        for zz in (F + 1.6, F + 4.2, F + 6.8):
            bm = bmesh.new()
            v = [bm.verts.new(P(a0, ri, zz)), bm.verts.new(P(a1, ri, zz)), bm.verts.new(P(a1, ri - 0.95, zz)),
                 bm.verts.new(P(a0, ri - 0.95, zz))]
            v2 = [bm.verts.new(p.co - Vector((0, 0, 0.15))) for p in v]
            bm.faces.new(v)
            bm.faces.new(v2[::-1])
            bm.faces.new((v[2], v[3], v2[3], v2[2]))
            put_bm('deski', bm)
            pa, pb = P(a0 + 0.06, ri - 0.5, 0), P(a1 - 0.06, ri - 0.5, 0)
            shelf_items((pa.x, pa.y), (pb.x, pb.y), zz, (0, 0), 2)
        pp = P(a0, ri - 0.45, 0)
        bx('belki', pp.x - 0.15, pp.x + 0.15, pp.y - 0.15, pp.y + 0.15, F, F + 8.0)
    # locked cage of valuables: freestanding against the right wall (segments 3..4, behind the bow)
    gx0, gx1 = C.x + 2.6, C.x + 5.6
    gy0, gy1 = C.y - 3.8, C.y - 1.0
    # (keeps clear of the bow opening: the bow is at -72..-18 deg, i.e. to the front-right)
    gx0, gx1, gy0, gy1 = C.x - 5.6, C.x - 2.6, C.y + 0.2, C.y + 3.2
    cage(gx0, gx1, gy0, gy1, F, 6.4)
    chest(gx0 + 1.5, gy1 - 1.0, F, 1.8, 1.0, 1.05, 0.0, open_=True, gold=True)
    lathe('dywan_cz', (gx0 + 0.9, gy0 + 0.9, F), [(0.45, 0), (0.4, 0.8), (0.35, 1.3)], 6, cap0=False)
    box('dywan_cz', (gx0 + 0.9, gy0 + 0.9, F + 1.45), (0.75, 0.75, 0.3))
    lathe('zloto', (gx0 + 0.9, gy0 + 0.9, F + 1.6), [(0.33, 0), (0.36, 0.33), (0.43, 0.56)], 6, cap0=False, cap1=False)
    for k in range(5):
        a = 2 * math.pi * k / 5
        cyl('zloto', (gx0 + 0.9 + 0.4 * math.cos(a), gy0 + 0.9 + 0.4 * math.sin(a), F + 2.37), 0.09, 0.33, 4, r2=0.0)
    sphere('klejnot_nieb', (gx0 + 0.9, gy0 + 0.55, F + 1.85), 0.1, 0)
    goblet(gx1 - 0.6, gy0 + 0.6, F, 1.4)
    urn(gx1 - 0.7, gy1 - 0.5, F, 1.3, 'zloto')
    coins(gx0 + 0.6, gy1 - 0.5, F, 0.4)
    # spiral stair along the left-front wall up to a ceiling hatch (segments 13..17)
    ns = 12
    a_start, a_end = ang(17) + 0.05, ang(12) + 0.05
    for k in range(ns):
        t0, t1 = k / ns, (k + 1) / ns
        a0, a1 = a_start + (a_end - a_start) * t0, a_start + (a_end - a_start) * t1
        zt = F + (G1 - F) * (k + 1) / (ns + 1)
        bm = bmesh.new()
        top_ = [bm.verts.new(P(a0, ri, zt)), bm.verts.new(P(a1, ri, zt)), bm.verts.new(P(a1, ri - 2.4, zt)),
                bm.verts.new(P(a0, ri - 2.4, zt))]
        bot_ = [bm.verts.new(v.co - Vector((0, 0, 0.5))) for v in top_]
        bm.faces.new(top_)
        bm.faces.new(bot_[::-1])
        for j in range(4):
            j2 = (j + 1) % 4
            bm.faces.new((top_[j], bot_[j], bot_[j2], top_[j2]))
        put_bm('deski_ciemne' if k % 2 else 'deski', bm)
        if k % 3 == 0:
            pp = P(a0, ri - 2.3, 0)
            bx('belki', pp.x - 0.12, pp.x + 0.12, pp.y - 0.12, pp.y + 0.12, zt, zt + 3.0)
    # rugs leaning by the door (left of entrance), armour stand, a stack of rolled rugs
    for k, mm in enumerate(('dywan_cz', 'dywan_nieb', 'dywan_zl')):
        a = ang(18) + 0.08 * k
        p0 = P(a, ri - 0.6, F)
        rug_roll(tuple(p0), tuple(P(a + 0.02, ri - 0.2, F + 5.0 - k * 0.5)), 0.38, mm)
    pa = P(ang(11) + 0.1, ri - 1.6, F)
    armour_stand(pa.x, pa.y, F, ang(11) + math.pi / 2)
    shield_round(tuple(P(ang(12) + 0.15, ri - 0.12, F + 6.8)), (-math.cos(ang(12) + 0.15), -math.sin(ang(12) + 0.15), 0),
                 1.0, 'dywan_nieb')
    pc = P(ang(4) + 0.15, ri - 1.2, F)
    crate(pc.x, pc.y, F, (1.5, 1.4, 1.3), ang(4))
    sack(pc.x - 0.2, pc.y + 0.1, F + 1.3, 0.7)
    # ceiling (dach_): radial joists + boards + hanging goods; one lamp over the counter
    with group('dach'):
        for k in range(N):
            a0, a1 = ang(k), ang(k + 1)
            quad('deski_ciemne', [(C.x, C.y, G1 - 0.2), P(a1, ri + 0.05, G1 - 0.2), P(a0, ri + 0.05, G1 - 0.2)])
        for k in range(6):
            yy = C.y - ri + 0.8 + k * (2 * ri - 1.6) / 5
            hx = math.sqrt(max(0.1, ri ** 2 - (yy - C.y) ** 2))
            bx('belki', C.x - hx, C.x + hx, yy - 0.25, yy + 0.25, G1 - 0.8, G1 - 0.2, bottom=True)
    hanging_pot(C.x - 1.6, C.y - 2.6, G1 - 0.8, 1.2)
    hanging_pot(C.x - 2.4, C.y - 2.0, G1 - 0.8, 0.8, 'mosiadz')
    birdcage(C.x + 3.4, C.y - 0.6, G1 - 0.8, 1.2)
    lamp = hanging_lantern(C.x + 1.4, C.y + 2.0, G1 - 0.8, 2.1, 1.1)
    LIGHTS.append((lamp, 380.0, (1.0, 0.68, 0.38), 'lampa nad lada (jedyne swiatlo wnetrza)'))

    # ---------------------------------------------------------------- outside clutter
    section('rekwizyty zewn.')
    crate(5.8, -9.4, 0.0, (1.7, 1.6, 1.5), 0.25)
    crate(6.0, -9.2, 1.5, (1.2, 1.1, 1.1), -0.3, 'drewno_jasne')
    sack(4.0, -10.4, 0.0, 0.9)
    sack(7.6, -11.0, 0.0, 0.8, 'plotno_ciemne')
    barrel(8.6, -8.0, 0.0)
    rug_roll((3.4, -11.6, 0.4), (7.4, -12.2, 0.4), 0.4, 'dywan_cz', 'dywan_zl')
    barrel(-9.6, -10.8, 0.0, 1.6, 0.65)
    sack(-8.0, -11.6, 0.0, 0.7)
    crate(LX0 + 1.0, LY0 + 2.2, F, (1.2, 1.1, 1.0), 0.4, 'drewno_jasne')
    return dict(F=F, G1=G1)


# ================================================================================================ run
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)
INFO = build_A() if VAR.startswith('A') else build_B()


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


tris, total = {}, 0
DACH = []
for (gname, m), vf in GEO.items():
    name = '%s_%s__%s' % (gname, m, RBX[m])
    ob = make_obj(name, m, vf, col_exp)
    if gname == 'dach':
        DACH.append(ob)
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris[ob.name] = n
    total += n
ALL = list(col_exp.objects)
print('TRIS total', total, ' dach_', sum(v for k, v in tris.items() if k.startswith('dach_')))
print('SECTIONS', {k: v for k, v in sorted(SEC_TRIS.items(), key=lambda kv: -kv[1])})
for k, v in sorted(tris.items(), key=lambda kv: -kv[1])[:25]:
    print('  %-40s %6d' % (k, v))
print('NPC feet', NPC, 'floor', FLOOR)
print('LIGHTS', len(LIGHTS))
for p, w, c, note in LIGHTS:
    print('  (%.1f, %.1f, %.1f) %s' % (p.x, p.y, p.z, note))
mins = Vector((1e9, 1e9, 1e9))
maxs = -mins
for ob in ALL:
    for v in ob.data.vertices:
        mins = Vector(map(min, mins, v.co))
        maxs = Vector(map(max, maxs, v.co))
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
    sc.cycles.transmission_bounces = 3
    sc.cycles.volume_bounces = 0
    sc.cycles.transparent_max_bounces = 6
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
    sc.view_settings.exposure = float(arg('--expo', '0.0'))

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

    def mesh_from_bm(bm, mm, name='r'):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mm)
        return link_ren(bpy.data.objects.new(name, me))

    STREET_Y0, STREET_Y1 = -34.0, -12.9

    def terrain_h(x, y):
        """Street (falls gently to +X) in front; ground rises behind the house; hills far away."""
        street = -0.03 * x
        if y < STREET_Y1:
            return street - 0.05
        h = street + 4.5 * smooth(-6.0, 30.0, y) + 0.6 * noise.noise(Vector((x * 0.07, y * 0.07, 1.0)))
        far = smooth(40.0, 110.0, math.hypot(x, y))
        return h + far * (10.0 + 8.0 * noise.noise(Vector((x * 0.015, y * 0.015, 3.0))))

    # terrain with a hole under the model
    bm = bmesh.new()
    S_, N_ = 4.0, 80
    grid = {}
    for i in range(N_ + 1):
        for j in range(N_ + 1):
            x, y = (i - N_ / 2) * S_, (j - N_ / 2) * S_ + 20
            z = terrain_h(x, y)
            if -12 < x < 12 and -14.5 < y < 11:
                z = min(z, -0.4) - 0.6
            grid[i, j] = bm.verts.new((x, y, z))
    for i in range(N_):
        for j in range(N_):
            bm.faces.new((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
    tm = bpy.data.materials.new('terrain')
    tm.use_nodes = True
    nt = tm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.97
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.05
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (*srgb('#3F6136'), 1)
    ramp.color_ramp.elements[1].position = 0.6
    ramp.color_ramp.elements[1].color = (*srgb('#557A45'), 1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    st = nt.nodes.new('ShaderNodeMath')
    st.operation = 'LESS_THAN'
    st.inputs[1].default_value = STREET_Y1 + 0.3
    nt.links.new(sep.outputs['Y'], st.inputs[0])
    st2 = nt.nodes.new('ShaderNodeMath')
    st2.operation = 'GREATER_THAN'
    st2.inputs[1].default_value = STREET_Y0
    nt.links.new(sep.outputs['Y'], st2.inputs[0])
    both = nt.nodes.new('ShaderNodeMath')
    both.operation = 'MULTIPLY'
    nt.links.new(st.outputs[0], both.inputs[0])
    nt.links.new(st2.outputs[0], both.inputs[1])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(both.outputs[0], mix.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], mix.inputs[6])
    mix.inputs[7].default_value = (*srgb('#6F6C68'), 1)
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    ob = mesh_from_bm(bm, tm, 'terrain')

    # neighbour houses: a dense row along the street (both sides) with lit windows, half-timber lines
    nb_wall = flat_mat('nb_wall', '#B8AF9D')
    nb_roof = flat_mat('nb_roof', '#343B47', 0.85)
    nb_roof2 = flat_mat('nb_roof2', '#4B3A35', 0.85)
    nb_beam = flat_mat('nb_beam', '#3B2A1F', 0.85)
    nb_win = flat_mat('nb_win', '#FFB35C', 0.5, '#FFA94A', 3.0)
    nb_stone = flat_mat('nb_stone', '#7A7874', 0.9)

    def neighbour(x, y, w, d, h, rot=0.0, roof2=False):
        z = terrain_h(x, y) - 1.0
        bms = {k: bmesh.new() for k in ('w', 'r', 'b', 'g', 's')}

        def bxx(k, c, s, ry=0.0):
            r = bmesh.ops.create_cube(bms[k], size=1.0)
            bmesh.ops.scale(bms[k], vec=Vector(s), verts=r['verts'])
            if ry:
                bmesh.ops.rotate(bms[k], cent=Vector((0, 0, 0)), matrix=Matrix.Rotation(ry, 3, 'Y'), verts=r['verts'])
            bmesh.ops.translate(bms[k], vec=Vector(c), verts=r['verts'])
        bxx('w', (0, 0, h / 2), (w, d, h))
        bxx('s', (0, 0, 1.0), (w + 0.4, d + 0.4, 2.0))
        bm_r = bms['r']
        v = [bm_r.verts.new(p) for p in ((-w / 2 - 1, -d / 2 - 1.2, h - 0.4), (w / 2 + 1, -d / 2 - 1.2, h - 0.4),
                                         (w / 2 + 1, d / 2 + 1.2, h - 0.4), (-w / 2 - 1, d / 2 + 1.2, h - 0.4),
                                         (0, -d / 2 - 1.2, h + w * 0.75), (0, d / 2 + 1.2, h + w * 0.75))]
        for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
            bm_r.faces.new([v[i] for i in f])
        for (yy, sg) in ((-d / 2, -1), (d / 2, 1)):
            for zz in (2.2, h * 0.5, h - 0.3):
                bxx('b', (0, yy + sg * 0.12, zz), (w + 0.1, 0.3, 0.45))
            n = int(w / 3.2)
            for k in range(n + 1):
                bxx('b', (-w / 2 + 0.2 + k * (w - 0.4) / n, yy + sg * 0.12, h / 2 + 1), (0.45, 0.3, h - 2))
            for k in range(n):
                xx = -w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n
                for zz in (4.8, h * 0.5 + 3.0):
                    if rng.random() < 0.55:
                        bxx('g', (xx, yy + sg * 0.05, zz), (1.4, 0.2, 2.2))
        for k, mm in (('w', nb_wall), ('r', nb_roof2 if roof2 else nb_roof), ('b', nb_beam), ('g', nb_win),
                      ('s', nb_stone)):
            o_ = mesh_from_bm(bms[k], mm, 'nb')
            o_.location = (x, y, z)
            o_.rotation_euler = (0, 0, rot)

    neighbour(-23.0, 2.0, 13, 18, 19)
    neighbour(23.5, 3.0, 12, 18, 17, roof2=True)
    neighbour(-37.0, 4.0, 14, 16, 15, roof2=True)
    neighbour(37.0, 5.0, 14, 16, 16)
    neighbour(-24.0, -50.0, 16, 12, 16, roof2=True)
    neighbour(-6.0, -51.0, 14, 12, 18)
    neighbour(10.0, -50.0, 14, 12, 15, roof2=True)
    neighbour(26.0, -51.0, 14, 12, 17)
    neighbour(10.0, 36.0, 16, 12, 16)
    neighbour(28.0, 36.0, 14, 12, 15, roof2=True)

    # pines on the slope behind + peaks
    pine_m = [flat_mat('pine%d' % i, c) for i, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    for _ in range(55):
        x, y = rng.uniform(-120, 120), rng.uniform(40, 150)
        bm = bmesh.new()
        h = rng.uniform(12, 20)
        z = terrain_h(x, y) - 0.5
        for k in range(3):
            ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=h * (0.3 - k * 0.07), radius2=0.05,
                                        depth=h * 0.42)
            bmesh.ops.translate(bm, vec=Vector((x, y, z + h * (0.25 + k * 0.22))), verts=ret['verts'])
        mesh_from_bm(bm, rng.choice(pine_m), 'pine')
    peak_m = flat_mat('peak', '#4A5874')
    snow_m = flat_mat('snow', '#C9D3E2', 0.8)
    for k in range(10):
        a = math.radians(-100 + k * 22 + rng.uniform(-6, 6))
        dd = rng.uniform(380, 520)
        x, y = dd * math.sin(a), dd * math.cos(a)
        if y < -200:
            continue
        h = rng.uniform(230, 380)
        for (mm, r0, dz, cap, hh) in ((peak_m, h * 0.85, h / 2 - 30, False, h), (snow_m, h * 0.26, h - 30 - h * 0.15, True, h * 0.3)):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(bm, vec=Vector((x, y, dz)), verts=bm.verts)
            mesh_from_bm(bm, mm, 'peak')
    # tall grass tufts around (not on the street)
    gm = [flat_mat('gr%d' % i, c, 0.9) for i, c in enumerate(('#557A45', '#6A8F52', '#3F6136'))]
    gb = [bmesh.new() for _ in gm]
    placed = 0
    while placed < 1400:
        x, y = rng.uniform(-50, 50), rng.uniform(STREET_Y1 + 0.5, 40)
        if -12 < x < 12 and y < 11.5:
            continue
        if abs(abs(x) - 21) < 8 and y < 10:
            continue
        placed += 1
        z = terrain_h(x, y) - 0.1
        b = gb[rng.randrange(3)]
        hh = rng.uniform(0.9, 2.0)
        for k in range(4):
            a = rng.uniform(0, 6.28)
            v0 = b.verts.new((x - 0.12 * math.cos(a), y - 0.12 * math.sin(a), z))
            v1 = b.verts.new((x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), z))
            v2 = b.verts.new((x + 0.4 * math.sin(a), y - 0.4 * math.cos(a), z + hh))
            b.faces.new((v0, v1, v2))
    for b, mm in zip(gb, gm):
        mesh_from_bm(b, mm, 'grass')
    # street lanterns (render only), one each side
    for (x, y) in ((-14.0, -15.0), (16.0, -15.0)):
        z = terrain_h(x, y)
        bm = bmesh.new()
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.15, radius2=0.15, depth=7.0)
        bmesh.ops.translate(bm, vec=Vector((x, y, z + 3.5)), verts=r['verts'])
        mesh_from_bm(bm, MATS['metal'], 'post')
        bm = bmesh.new()
        r = bmesh.ops.create_cube(bm, size=0.6)
        bmesh.ops.translate(bm, vec=Vector((x, y, z + 7.3)), verts=r['verts'])
        mesh_from_bm(bm, MATS['ogien'], 'lamp')
        ld = bpy.data.lights.new('sl', 'POINT')
        ld.energy = 350
        ld.color = WARM
        ld.shadow_soft_size = 0.5
        lo = link_ren(bpy.data.objects.new('sl', ld))
        lo.location = (x, y, z + 7.3)

    # Bertold stand-in (5.5 studs, render only)
    nx, ny, nzf = NPC
    skin = flat_mat('skin', '#B99A80')
    coat = flat_mat('coat', '#4B3A35')
    vest = flat_mat('vest', '#7A3A30')
    for (c, s, mm) in (((0, 0, 1.0), (1.5, 0.8, 2.0), coat), ((0, 0, 2.95), (1.8, 1.0, 1.9), coat),
                       ((0, -0.52, 2.95), (0.8, 0.06, 1.6), vest), ((0, 0, 4.4), (1.0, 1.0, 1.0), skin),
                       ((0, 0, 5.05), (1.2, 1.2, 0.3), coat), ((0, 0, 5.3), (0.8, 0.8, 0.4), coat),
                       ((-1.15, 0, 3.0), (0.5, 0.6, 1.8), coat), ((1.15, -0.2, 3.0), (0.5, 0.6, 1.8), coat),
                       ((0.0, -0.6, 2.0), (0.9, 0.2, 0.2), MATS['mosiadz'])):
        bm = bmesh.new()
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(s), verts=r['verts'])
        bmesh.ops.translate(bm, vec=Vector((nx + c[0], ny + c[1], nzf + c[2])), verts=r['verts'])
        mesh_from_bm(bm, mm, 'npc')

    # lights: dusk sun + sky fill + the game PointLights (WPISY.md)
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

    light('SUN', (0, 0, 60), 1.4, (1.0, 0.667, 0.47), rot=(math.radians(76), 0, math.radians(-60)))
    light('SUN', (0, 0, 60), 0.7, (0.55, 0.62, 0.85), rot=(math.radians(35), 0, math.radians(160)))
    for p, w, c, note in LIGHTS:
        light('POINT', tuple(p), w, c, 0.5)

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
        cam_d.clip_end = 2000

    F = FLOOR
    if A2:
        SHOTS = {
            '1': dict(loc=(14.0, -36.0, 6.0), target=(-1.0, -6.0, 13.5), lens=18),
            '2': dict(loc=(-24.0, 28.0, 20.0), target=(0.0, 0.0, 14.5), lens=22),
            '3': dict(loc=(1.0, -4.3, F + 5.4), target=(-3.0, 5.2, F + 2.0), lens=13, amb=True),
        }
    elif VAR == 'A':
        SHOTS = {
            '1': dict(loc=(15.0, -38.0, 6.0), target=(-1.5, -6.0, 17.5), lens=18),
            '2': dict(loc=(-24.0, 28.0, 22.0), target=(0.0, 0.0, 18.0), lens=22),
            '3': dict(loc=(-1.2, -4.2, F + 5.4), target=(1.4, 6.0, F + 3.0), lens=13, amb=True),
        }
    else:
        SHOTS = {
            '1': dict(loc=(17.0, -38.0, 6.0), target=(-1.5, -3.0, 21.0), lens=18),
            '2': dict(loc=(-24.0, 30.0, 24.0), target=(0.0, 2.0, 21.0), lens=20),
            '3': dict(loc=(-0.4, -2.4, F + 5.4), target=(1.6, 6.5, F + 3.0), lens=13, amb=True),
        }
    amb = None
    for s in RENDERS:
        sh = SHOTS[s]
        if sh.get('amb') and amb is None:
            # stand-in for Roblox Lighting.Ambient (70,78,95) inside: a weak cool area fill (render only)
            ld = bpy.data.lights.new('amb', 'AREA')
            ld.energy = float(arg('--amb', '260'))
            ld.color = (0.75, 0.8, 0.95)
            ld.size = 8.0
            amb = link_ren(bpy.data.objects.new('amb', ld))
            amb.location = (0.0, 0.0 if VAR == 'A' else 2.2, INFO['G1'] - 1.2)
        if amb is not None:
            amb.hide_render = not sh.get('amb')
        if arg('--hide'):
            for ob in ALL:
                ob.hide_render = arg('--hide') in ob.name
        aim(sh['loc'], sh['target'], sh['lens'])
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
