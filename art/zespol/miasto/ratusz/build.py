"""Town Hall with Treasury "Ratusz ze Skarbcem" (miasto.ratusz): the seat of the city council and the game's bank, on
the east bank's market (plan B: site `ratusz` 36 x 28 at world (226, -56), rot 180; the banker stands ~20 studs in
front of the centre, world (226, -36)).

Two massing ideas from one script (shared plinth, grand stair, walk-in banking hall with counters and a vault door):
  A "Ratusz flamandzki": a Hanseatic town hall of warm stone. Ground arcade of pointed arches with the city banners,
    an upper hall under a steep slate roof between two crow-stepped end gables, two stepped wall dormers on the front,
    and a square belfry over the porch (clock stage with four warm dials, corner bartizans, an open octagonal belfry
    with a lit bell, slate spire with a golden orb and vane). The treasury is a rusticated strongroom annex at the back
    and a barred, iron-bound east side with its own treasury door.
  B "Twierdza skarbca": a fortress-bank of dark rusticated stone. Battered plinth, round-arched loggia under a
    balcony, a crenellated gatehouse with a deep portcullis arch and a golden coin medallion, four corbelled bartizans,
    machicolations and a low roof behind battlements, and a round vault tower at the back (barred slits, clock, a
    gold-ribbed dome and lantern, a golden key weathervane). The drum's vault room opens into the hall.

Site: model origin = centre of the footprint, banking-hall floor z = 0, market (plaza) z = -3 (low terrace).
Blender (x, y, z) -> GLB/Roblox (x, z, -y). Front (entrance) = Blender -Y (Data/Town/models.luau convention: with
rot 180 it faces world +Z, towards the banker). Banker stand-in at model (0, -20, -3).
Every output mesh is `<part>__<RobloxMaterial>`; everything above the hall ceiling that should vanish when the player
is inside has the prefix `dach_`; the belfry / vault tower meshes are `wieza_*` and stay.

python3 build.py A3             -> v3.glb (R25: A2 + the council wing)
python3 build.py A4             -> v4.glb (R25: A3 + critic fixes: no crosses in windows, closed corners, gilded banners)
python3 build.py A              -> vA.glb + triangle count
python3 build.py A render N     -> also renders shot N (1 front 3/4, 2 back/side from above, 3 interior) to vA_N.png
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('A', 'A2', 'A3', 'A4', 'B') else 'A'
VERSION = {'A3': 'v3', 'A4': 'v4'}.get(VAR, 'v%s' % VAR)
A = VAR in ('A', 'A2', 'A3', 'A4')
A4 = VAR == 'A4'   # A3 + critic fixes (R25 7b)
A3 = VAR == 'A3' or A4   # A2 + the council wing on the east side (R25): `python3 build.py A3` -> v3.glb
A2 = VAR == 'A2' or A3   # A + critic fixes (R07): framed lancets, quoins, plaster upper floor, readable bank signs
rnd = random.Random(11)

for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


# ------------------------------------------------------------------------------------------------ materials
MATS, MESH, BMS = {}, {}, {}


def mat(name, color, mesh, rough=0.88, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = hexcol(emit)
        b.inputs['Emission Strength'].default_value = strength
    MATS[name] = m
    MESH[name] = mesh
    return m


# palette: docs/wyglad/STYL.md (direction C) + KARTA miasto. A = warm sandstone hall, B = dark grey fortress stone.
if A:
    mat('Wall', '#B9AE96', 'mury__Limestone', 0.9)
    mat('WallD', '#A0957F', 'mury_cien__Limestone', 0.92)
    mat('Dress', '#CBC2B2', 'detal__Limestone', 0.88)
else:
    mat('Wall', '#86847F', 'mury__Slate', 0.92)
    mat('WallD', '#6E6C68', 'mury_cien__Slate', 0.94)
    mat('Dress', '#A7A49D', 'detal__Slate', 0.9)
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#7E7B76', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('Rust', '#4E4C49', 'boniowanie__Slate', 0.96)
mat('Soot', '#2C2A27', 'sadza__Slate', 1.0)
mat('Moss', '#3F5B33', 'mech__Grass', 1.0)
mat('Step', '#8E8C88', 'schody__Slate', 0.9)
mat('Roof', '#343B47', 'pokrycie__Slate', 0.86)
mat('RoofEdge', '#252A33', 'listwy__Slate', 0.9)
mat('Ceil', '#2E2017', 'strop__WoodPlanks', 0.9)
mat('Wood', '#3B2A1F', 'belki__Wood', 0.86)
mat('WoodD', '#2A1E16', 'belki_ciemne__Wood', 0.9)
mat('Panel', '#33251C', 'boazeria__WoodPlanks', 0.88)
mat('Door', '#2E2017', 'drzwi__WoodPlanks', 0.86)
mat('PlasI', '#6F675B', 'tynk_wnetrze__Plaster', 0.95)
mat('TileA', '#5A5652', 'posadzka__Slate', 0.86)
mat('TileB', '#2F2D2B', 'posadzka_ciemna__Slate', 0.9)
mat('Carpet', '#55282A', 'chodnik__Fabric', 0.97)
mat('CarpetG', '#9A7432', 'chodnik_obszycie__Fabric', 0.95)
mat('Marble', '#8F887C', 'blat__Marble', 0.5)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.55, 0.3)
mat('Iron', '#2B2C30', 'zelazo__Metal', 0.5, 0.7)
mat('Steel', '#4A4D52', 'stal_skarbca__Metal', 0.38, 0.85)
mat('Gold', '#C9A050', 'zloto__SmoothPlastic', 0.38, 0.85)
mat('Brass', '#A9823F', 'mosiadz__Metal', 0.4, 0.75)
mat('Navy', '#1E2A44', 'sztandar__Fabric', 0.95)
mat('Ox', '#55282A', 'sztandar_bordo__Fabric', 0.95)
mat('Paper', '#E2D8BE', 'papier__SmoothPlastic', 0.9)
mat('Leather', '#4A3020', 'skora__Fabric', 0.9)
mat('Sack', '#8F8672', 'worki__Fabric', 0.98)
mat('Wax', '#8E2E2A', 'pieczec__SmoothPlastic', 0.6)
mat('Glow', '#FFB35C', 'okna__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Flame', '#FFB35C', 'swiatlo__Neon', 0.5, 0.0, '#FFB35C', 3.2)
mat('Hoard', '#E0B254', 'skarb_blask__Neon', 0.5, 0.0, '#FFB060', 0.9)
mat('Dial', '#E9D6A8', 'tarcza__Neon', 0.5, 0.0, '#FFD08A', 0.9)
mat('Pane', '#1C222C', 'szyby_ciemne__SmoothPlastic', 0.3)
mat('Void', '#120F0D', 'cien__SmoothPlastic', 1.0)
mat('Cobble', '#7E7B76', 'bruk__Cobblestone', 0.95)
if A2:
    mat('Plas', '#CFC7B6', 'tynk__Plaster', 0.95)
    mat('Vous', '#8E8C88', 'portal_skarbca__Slate', 0.9)

PFX = ['']


class part:
    """Mesh-name prefix for everything built inside: dach (hidden indoors), wieza (towers)."""
    def __init__(self, p):
        self.p = p

    def __enter__(self):
        self.old = PFX[0]
        PFX[0] = self.p

    def __exit__(self, *a):
        PFX[0] = self.old


def bmf(m):
    k = (PFX[0], m)
    if k not in BMS:
        BMS[k] = bmesh.new()
    return BMS[k]


def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def Rz(a):
    return Matrix.Rotation(a, 4, 'Z')


def Rx(a):
    return Matrix.Rotation(a, 4, 'X')


def Ry(a):
    return Matrix.Rotation(a, 4, 'Y')


def S(x, y, z):
    return Matrix.Diagonal((x, y, z, 1.0))


I4 = Matrix.Identity(4)


def box(c, s, m, M=I4, rz=0.0, R=None):
    mm = M @ T(*c) @ Rz(rz)
    if R is not None:
        mm = mm @ R
    bmesh.ops.create_cube(bmf(m), size=1.0, matrix=mm @ S(*s))


def bb(x0, x1, y0, y1, z0, z1, m, M=I4):
    box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), m, M)


def cyl(c, r, h, m, seg=8, r2=None, M=I4, R=None):
    mm = M @ T(*c)
    if R is not None:
        mm = mm @ R
    bmesh.ops.create_cone(bmf(m), cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=h, matrix=mm @ T(0, 0, h / 2))


def ball(c, r, m, sc=(1, 1, 1), u=8, v=5, M=I4):
    bmesh.ops.create_uvsphere(bmf(m), u_segments=u, v_segments=v, radius=r, matrix=M @ T(*c) @ S(*sc))


def beam(p0, p1, w, h, m, up=(0, 0, 1)):
    a, b = Vector(p0), Vector(p1)
    d = b - a
    x = d.normalized()
    u = Vector(up)
    if abs(x.dot(u)) > 0.98:
        u = Vector((1, 0, 0))
    y = u.cross(x).normalized()
    z = x.cross(y)
    R = Matrix((x, y, z)).transposed().to_4x4()
    bmesh.ops.create_cube(bmf(m), size=1.0, matrix=T(*((a + b) / 2)) @ R @ S(d.length, w, h))


def prism(pts, depth, m, M=I4, y0=None):
    """Outline `pts` (u, z) in local XZ, extruded along local Y (centred, or y0..y0+depth)."""
    bm = bmf(m)
    ya = -depth / 2 if y0 is None else y0
    yb = ya + depth
    fa = [bm.verts.new(M @ Vector((u, ya, z))) for u, z in pts]
    fb = [bm.verts.new(M @ Vector((u, yb, z))) for u, z in pts]
    bm.faces.new(fa)
    bm.faces.new(list(reversed(fb)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fa[i], fb[i], fb[j], fa[j]))


def sheet(P, nu, nv, th, m):
    """Closed cloth slab from a surface P(u, v)."""
    bm = bmf(m)
    eps = 1e-3
    front, back = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            p = P(u, v)
            du = P(min(u + eps, 1), v) - P(max(u - eps, 0), v)
            dv = P(u, min(v + eps, 1)) - P(u, max(v - eps, 0))
            n = du.cross(dv).normalized()
            front.append(bm.verts.new(p))
            back.append(bm.verts.new(p + n * th))
    idx = lambda i, j: j * (nu + 1) + i
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            bm.faces.new((front[a], front[b], front[c], front[d]))
            bm.faces.new((back[d], back[c], back[b], back[a]))
    rim = [idx(i, 0) for i in range(nu)] + [idx(nu, j) for j in range(nv)] + \
          [idx(i, nv) for i in range(nu, 0, -1)] + [idx(0, j) for j in range(nv, 0, -1)]
    for k in range(len(rim)):
        a, b = rim[k], rim[(k + 1) % len(rim)]
        bm.faces.new((front[a], back[a], back[b], front[b]))


def frame(origin, t, n):
    """Local frame: x along the wall (t), y outwards (n), z up; origin on the wall face."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    m = Matrix.Identity(4)
    for r in range(3):
        m[r][0], m[r][1], m[r][2], m[r][3] = t[r], n[r], (0, 0, 1)[r], origin[r]
    return m


def wb(M, u0, u1, v0, v1, z0, z1, m):
    box(((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2), (abs(u1 - u0), abs(v1 - v0), abs(z1 - z0)), m, M)


FIXN = []   # (key, face, intended normal) for single-sided quads


def quad_up(x0, x1, y0, y1, z, m):
    bm = bmf(m)
    f = bm.faces.new([bm.verts.new((x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
    FIXN.append(((PFX[0], m), f, Vector((0, 0, 1))))


def free_spans(u0, u1, holes, za, zb):
    spans = [(u0, u1)]
    for (h0, h1, hz0, hz1) in holes:
        if hz0 < zb - 1e-3 and hz1 > za + 1e-3:
            nxt = []
            for (s0, s1) in spans:
                if h1 <= s0 or h0 >= s1:
                    nxt.append((s0, s1))
                    continue
                if h0 > s0 + 1e-3:
                    nxt.append((s0, h0))
                if h1 < s1 - 1e-3:
                    nxt.append((h1, s1))
            spans = nxt
    return spans


def wall(M, u0, u1, v0, v1, z0, z1, holes, m):
    """Wall slab in frame M with rectangular holes (u0, u1, z0, z1), split into horizontal bands."""
    zs = sorted({z0, z1} | {h[2] for h in holes if z0 < h[2] < z1} | {h[3] for h in holes if z0 < h[3] < z1})
    for za, zb in zip(zs, zs[1:]):
        for (s0, s1) in free_spans(u0, u1, holes, za, zb):
            if s1 - s0 > 0.02:
                wb(M, s0, s1, v0, v1, za, zb, m)


_SEC = [('start', 0)]


def _tri_now():
    return sum(sum(len(f.verts) - 2 for f in b.faces) for b in BMS.values())


def sec(name):
    _SEC.append((name, _tri_now()))


# ------------------------------------------------------------------------------------------------ arch helpers
def rise(w, kind):
    return w / 2 if kind == 'r' else w * 0.866


def arch_curve(cu, w, spring, kind, seg=8):
    """Top curve of an opening from the right spring point to the left one (both included)."""
    r = w / 2
    if kind == 'r':
        return [(cu + r * math.cos(math.pi * k / seg), spring + r * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
    h = seg // 2
    right = [(cu - r + w * math.cos(math.radians(60) * k / h), spring + w * math.sin(math.radians(60) * k / h))
             for k in range(h + 1)]
    left = [(cu + r + w * math.cos(math.radians(120 + 60 * k / h)), spring + w * math.sin(math.radians(120 + 60 * k / h)))
            for k in range(1, h + 1)]
    return right + left


def arch_fill(M, cu, w, spring, top, depth, m, y0=0.0, kind='r', seg=8):
    """Wall piece over an arched opening: rectangle cu +- w/2, spring..top minus the arch."""
    r = w / 2
    cv = arch_curve(cu, w, spring, kind, seg)
    pts = [(cu + r, spring), (cu + r, top), (cu - r, top), (cu - r, spring)] + list(reversed(cv))[1:-1]
    prism(pts, depth, m, M, y0=y0)


def glass(M, cu, w, z0, spring, kind, v, lit=True, seg=8):
    pts = [(cu - w / 2, z0), (cu + w / 2, z0)] + arch_curve(cu, w, spring, kind, seg)[0:]
    if lit:
        prism(pts, 0.06, 'Glow', M, y0=v)
        prism(pts, 0.06, 'Pane', M, y0=v - 0.12)
    else:
        prism(pts, 0.06, 'Pane', M, y0=v)


def ring_stones(M, cu, w, spring, ring, depth, y0, kind='r', n=9, mats=('Dress', 'Wall'), key='Dress', keyx=0.4):
    """Ring of wedge stones (voussoirs) with a protruding keystone."""
    if A4 and depth > 1.0:   # through the wall: its back stood in the plane of the wall's back
        y0, depth = y0 - 0.05, depth + 0.05
    inner = arch_curve(cu, w, spring, kind, n * 4)
    outer = arch_curve(cu, w + 2 * ring, spring, kind, n * 4)
    for k in range(n):
        a, b = k * 4, (k + 1) * 4
        kk = k == n // 2
        o_pts = outer[a:b + 1]
        if kk:
            o_pts = [(cu + (p[0] - cu) * 1.0, p[1] + keyx) for p in o_pts]
        pts = inner[a:b + 1][::4] + list(reversed(o_pts[::4]))
        prism(pts, depth + (0.2 if kk else 0.0), key if kk else mats[k % 2], M, y0=y0)


def hood(M, cu, w, spring, kind, t=0.35, v=0.0, d=0.25, m='Dress', seg=8):
    """Moulded label over an arch: band between the arch curve (w + 0.2) and (w + 0.2 + 2t)."""
    inner = arch_curve(cu, w + 0.2, spring, kind, seg)
    outer = arch_curve(cu, w + 0.2 + 2 * t, spring, kind, seg)
    pts = inner + [(inner[-1][0] - t, inner[-1][1])] + list(reversed(outer))[1:-1] + [(inner[0][0] + t, inner[0][1])]
    prism(pts, d, m, M, y0=v)


def ring_slab(M, cu, cz, r, u0, u1, z0, z1, depth, m, y0, seg=12):
    """Slab u0..u1 x z0..z1 with a circular hole (centre cu, cz, radius r)."""
    top = [(cu + r * math.cos(math.pi * k / seg), cz + r * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
    prism([(u1, cz), (u1, z1), (u0, z1), (u0, cz)] + list(reversed(top))[1:-1], depth, m, M, y0=y0)
    bot = [(cu - r * math.cos(math.pi * k / seg), cz - r * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
    prism([(u0, cz), (u0, z0), (u1, z0), (u1, cz)] + list(reversed(bot))[1:-1], depth, m, M, y0=y0)


# ------------------------------------------------------------------------------------------------ layout
HX = 18.0          # body half width (x)
YF = -8.0          # body front wall, outer face
YB = 14.0          # body back wall, outer face
WT = 1.2           # wall thickness
IX = HX - WT       # 16.8 hall inner half width
IYF = YF + WT      # -6.8
IYB = YB - WT      # 12.8
AYF = -14.0        # arcade front (outer face of the piers / upper front wall)
TER = -15.0        # terrace front edge (top of the grand stair)
ZP = -3.0          # market (plaza)
GF = 12.0 if A else 13.0       # hall ceiling (bottom of the strop)
UZ = 21.0 if A else 23.0       # top of the walls (eaves / parapet walk)
NST = 5
STEP_H = -ZP / NST
STEP_D = 0.9
SW = 11.0 if A else 9.0        # stair half width
LIGHTS = []        # (pos, watts, colour, label)
WARM = (1.0, 186 / 255, 110 / 255)
ORANGE = (1.0, 150 / 255, 80 / 255)


def gz(x, y):
    return ZP


def lantern(x, y, z, light=None, scale=1.0, hang=True):
    """Iron lantern with a warm flame; `light` adds a game PointLight (watts for the render)."""
    s = scale
    if hang:
        bb(x - 0.05, x + 0.05, y - 0.05, y + 0.05, z + 1.1 * s, z + 2.2 * s, 'Metal')
    cyl((x, y, z), 0.55 * s, 0.2 * s, 'Metal', seg=6)
    for dx, dy in ((-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)):
        bb(x + dx * s - 0.05, x + dx * s + 0.05, y + dy * s - 0.05, y + dy * s + 0.05, z + 0.2 * s, z + 1.0 * s, 'Metal')
    bb(x - 0.32 * s, x + 0.32 * s, y - 0.32 * s, y + 0.32 * s, z + 0.2 * s, z + 0.95 * s, 'Flame')
    cyl((x, y, z + 1.0 * s), 0.6 * s, 0.45 * s, 'Metal', seg=6, r2=0.12 * s)
    if light:
        LIGHTS.append(((x, y, z + 0.6 * s), light[0], light[1], light[2]))


def banner(M, u, top, w, h, v, base='Navy', sign='key', tails=True, sway=0.0):
    """Long city banner on a gilded pole: navy cloth, gold edge, gold sign (key, coin or tower); swallow tail."""
    wb(M, u - w / 2 - 0.4, u + w / 2 + 0.4, v + 0.05, v + 0.35, top, top + 0.3, 'Gold')
    for s_ in (-1, 1):
        cyl((0, 0, 0), 0.22, 0.22, 'Gold', seg=6, M=M @ T(u + s_ * (w / 2 + 0.5), v + 0.2, top + 0.04))
    pts = [(u - w / 2, top), (u + w / 2, top), (u + w / 2, top - h), (u, top - h + (1.1 if tails else -0.6)),
           (u - w / 2, top - h)]
    prism(pts, 0.1, base, M, y0=v)
    # A4: gilding in front of the cloth (v is outwards; until v3 it was buried behind it): g = its outer face
    g = v + 0.18 if A4 else v
    # gold border strips down both edges and across the bottom of the field
    for s_ in (-1, 1):
        wb(M, u + s_ * (w / 2 - 0.12) - 0.1, u + s_ * (w / 2 - 0.12) + 0.1, g - 0.03, g, top - h + 0.2, top - 0.1,
           'Gold')
    zc = top - h * 0.42
    wide = w
    if A4 and h > 7.4:   # the long front banners carry a bigger sign
        w *= 1.35
    if sign == 'key':
        # bow (ring), shaft, two bits
        ringp = 8
        rr_ = w * 0.18
        for k in range(ringp):
            a0, a1 = 2 * math.pi * k / ringp, 2 * math.pi * (k + 1) / ringp
            p0 = M @ Vector((u + rr_ * math.cos(a0), g - 0.04, zc + w * 0.42 + rr_ * math.sin(a0)))
            p1 = M @ Vector((u + rr_ * math.cos(a1), g - 0.04, zc + w * 0.42 + rr_ * math.sin(a1)))
            beam(p0, p1, 0.08, 0.16, 'Gold', up=tuple(M.to_3x3() @ Vector((0, 1, 0))))
        wb(M, u - 0.09, u + 0.09, g - 0.08, g, zc - w * 0.55, zc + w * 0.42 - rr_, 'Gold')
        wb(M, u + 0.09, u + w * 0.22, g - 0.08, g, zc - w * 0.55, zc - w * 0.42, 'Gold')
        wb(M, u + 0.09, u + w * 0.16, g - 0.08, g, zc - w * 0.35, zc - w * 0.24, 'Gold')
    elif sign == 'coin':
        cyl((0, 0, 0), w * 0.3, 0.1, 'Gold', seg=12, M=M @ T(u, g - 0.06, zc), R=Rx(-math.pi / 2 if A4 else math.pi / 2))
        cyl((0, 0, 0), w * 0.16, 0.14, 'Navy', seg=4, M=M @ T(u, g - (0.05 if A4 else 0.1), zc), R=Rx(-math.pi / 2 if A4 else math.pi / 2))
    else:   # tower: the city sign (three-step tower outline)
        wb(M, u - w * 0.22, u + w * 0.22, g - 0.08, g, zc - w * 0.5, zc + w * 0.05, 'Gold')
        wb(M, u - w * 0.12, u + w * 0.12, g - 0.08, g, zc + w * 0.05, zc + w * 0.35, 'Gold')
        for k in (-1, 0, 1):
            wb(M, u + k * w * 0.16 - 0.08, u + k * w * 0.16 + 0.08, g - 0.08, g, zc + w * 0.35, zc + w * 0.48, 'Gold')
    w = wide
    # second bottom gold band
    e = 0.22 if A4 else 0.1   # A4: between the side strips, not on them
    wb(M, u - w / 2 + e, u + w / 2 - e, g - 0.03, g, top - 0.75, top - 0.55, 'Gold')
    if A4 and tails:   # gold hem along the swallow tail
        for s_ in (-1, 1):
            ue, zb = u + s_ * w / 2, top - h
            prism([(ue, zb), (u + s_ * 0.005, zb + 1.1), (u + s_ * 0.005, zb + 1.34), (ue - s_ * 0.2, zb + 0.42)], 0.09, 'Gold', M,
                  y0=v + 0.09)


def clock(M, u, z, r, v):
    """Warm clock dial: gold rim, dark ring, four gold hour blocks, dark hands (about ten to two)."""
    cyl((0, 0, 0), r + 0.45, 0.25, 'Gold', seg=16, M=M @ T(u, v + 0.25, z), R=Rx(-math.pi / 2))
    cyl((0, 0, 0), r, 0.25, 'Dial', seg=16, M=M @ T(u, v + 0.4, z), R=Rx(-math.pi / 2))
    for k in range(12):
        a = 2 * math.pi * k / 12
        big = k % 3 == 0
        L = 0.7 if big else 0.4
        p0 = M @ Vector((u + (r - 0.15) * math.cos(a), v + 0.68, z + (r - 0.15) * math.sin(a)))
        p1 = M @ Vector((u + (r - 0.15 - L) * math.cos(a), v + 0.68, z + (r - 0.15 - L) * math.sin(a)))
        beam(p0, p1, 0.16, 0.3 if big else 0.16, 'Metal', up=tuple(M.to_3x3() @ Vector((0, 1, 0))))
    for (a, L, th) in ((math.radians(60), r * 0.55, 0.32), (math.radians(140), r * 0.8, 0.2)):
        p0 = M @ Vector((u, v + 0.75, z))
        p1 = M @ Vector((u + L * math.cos(a), v + 0.75, z + L * math.sin(a)))
        beam(p0, p1, 0.1, th, 'Metal', up=tuple(M.to_3x3() @ Vector((0, 1, 0))))
    cyl((0, 0, 0), 0.3, 0.3, 'Gold', seg=8, M=M @ T(u, v + 0.6, z), R=Rx(-math.pi / 2))


def arch_band(M, cu, w_in, w_out, spring, kind, v, d, m, seg=8):
    """Flat band between two arch curves of the same spring (window frame head)."""
    inner = arch_curve(cu, w_in, spring, kind, seg)
    outer = arch_curve(cu, w_out, spring, kind, seg)
    prism(outer + list(reversed(inner)), d, m, M, y0=v)


def win_frame(M, u, w, z0, spring, kind, v, fw=0.2, d=0.18, seg=6):
    """Dark wooden frame around a lancet with a cross mullion (vertical bar + transom at 60 %).
    A4: no transom, the mullion forks into the arch (no cross in any window)."""
    arch_band(M, u, w - 2 * fw, w + 0.04, spring, kind, v, d, 'Wood', seg)
    for s_ in (-1, 1):
        wb(M, u + s_ * (w / 2 - fw), u + s_ * w / 2, v, v + d, z0, spring + 0.01, 'Wood')
    wb(M, u - w / 2 + fw, u + w / 2 - fw, v, v + d, z0, z0 + fw, 'Wood')
    if A4:
        zf, hr = spring - 0.25, rise(w, kind)
        wb(M, u - 0.11, u + 0.11, v, v + d, z0 + fw, zf, 'Wood')
        for s_ in (-1, 1):
            beam(M @ Vector((u, v + d / 2, zf - 0.05)), M @ Vector((u + s_ * w * 0.3, v + d / 2, spring + hr * 0.52)),
                 d, 0.17, 'Wood', up=tuple(M.to_3x3() @ Vector((0, 1, 0))))
        return
    wb(M, u - 0.12, u + 0.12, v - 0.02, v + d + 0.02, z0 + fw, spring + rise(w - 2 * fw, kind) - 0.05, 'Wood')
    zt = z0 + (spring - z0) * 0.6
    wb(M, u - w / 2 + fw, u + w / 2 - fw, v - 0.02, v + d + 0.02, zt - 0.11, zt + 0.11, 'Wood')


def window(M, u, z0, w, spring, kind='r', lit=True, bars=False, sill=True, ring=False, hd=True, wt=WT, mull=True,
           wm='Wall'):
    """Glazing, mullion/transom, sill, hood or voussoirs, optional iron bars, for a hole cut by wall()."""
    top = spring + rise(w, kind)
    arch_fill(M, u, w, spring, top + 0.01, wt, wm, y0=-wt, kind=kind)
    glass(M, u, w, z0, spring, kind, -0.55, lit)
    if mull and A2:
        win_frame(M, u, w, z0, spring, kind, -0.49)
    elif mull:
        wb(M, u - 0.1, u + 0.1, -0.5, -0.3, z0, spring + rise(w, kind) - 0.1, 'Wood')
        wb(M, u - w / 2, u + w / 2, -0.5, -0.3, spring - 0.1, spring + 0.1, 'Wood')
        if spring - z0 > 4.5:
            wb(M, u - w / 2, u + w / 2, -0.5, -0.3, (z0 + spring) / 2 - 0.08, (z0 + spring) / 2 + 0.08, 'Wood')
    if bars:
        n = max(2, int(w / 0.55))
        for k in range(1, n):
            uu = u - w / 2 + k * w / n
            wb(M, uu - 0.07, uu + 0.07, -0.25, -0.1, z0 - 0.1, spring + rise(w, kind) * 0.8, 'Iron')
        for zz in (() if A4 else (z0 + (spring - z0) * 0.33, z0 + (spring - z0) * 0.7)):   # A4: upright bars only
            wb(M, u - w / 2 - 0.05, u + w / 2 + 0.05, -0.28, -0.08, zz - 0.07, zz + 0.07, 'Iron')
    if sill:
        wb(M, u - w / 2 - 0.35, u + w / 2 + 0.35, -0.1, 0.35, z0 - 0.35, z0, 'Dress')
    if ring:
        ring_stones(M, u, w, spring, 0.7, wt + 0.15, -wt, kind=kind, n=7)
    elif hd:
        hood(M, u, w, spring, kind, t=0.3, v=0.0, d=0.22)


def door_leaf(p_hinge, w, h, ang, kind='r', thick=0.35, studs=True, mat_='Door'):
    """Door leaf hinged at p_hinge (bottom), extending w along +x rotated by ang about z, round/flat top."""
    M = T(*p_hinge) @ Rz(ang)
    pts = [(0, 0), (w, 0), (w, h), (0, h)]
    prism(pts, thick, mat_, M)
    for zz in (h * 0.18, h * 0.5, h * 0.82):
        wb(M, 0.05, w - 0.05, -thick / 2 - 0.06, thick / 2 + 0.06, zz - 0.18, zz + 0.18, 'Iron')
    if studs:
        for zz in (h * 0.34, h * 0.66):
            for k in range(3):
                uu = w * (0.25 + 0.25 * k)
                cyl((0, 0, 0), 0.12, 0.12, 'Gold', seg=6, M=M @ T(uu, -thick / 2 - 0.1, zz), R=Rx(math.pi / 2))


def stairs(x0, x1, y_top, dirn, n, z_top, dz, run, m='Step', axis='y'):
    """Flight of block steps from the landing edge y_top going away in dirn (-1 = towards -y)."""
    for i in range(n):
        zt = z_top - (i + 1) * dz
        ya = y_top + dirn * i * run
        yb = ya + dirn * run
        if axis == 'y':
            bb(x0, x1, min(ya, yb), max(ya, yb), ZP - 0.2, zt, m)
        else:
            bb(min(ya, yb), max(ya, yb), x0, x1, ZP - 0.2, zt, m)


def fq(pts, nrm, m):
    """Single quad (world points) with an intended normal."""
    bm = bmf(m)
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    FIXN.append(((PFX[0], m), f, Vector(nrm)))


def face_blocks(M, u0, u1, z0, z1, rows, blk, mats, seed, v=0.08, gap=0.09, holes=()):
    """Rusticated / coursed stone faces as single quads `v` proud of the wall face of frame M."""
    r = random.Random(seed)
    n = M.to_3x3() @ Vector((0, 1, 0))
    rh = (z1 - z0) / rows
    for i in range(rows):
        za, zb = z0 + i * rh, z0 + (i + 1) * rh
        for s0, s1 in free_spans(u0, u1, holes, za, zb):
            u = s0 + (0.0 if i % 2 == 0 else -blk[0] * 0.5)
            while u < s1 - 0.05:
                L = r.uniform(*blk)
                a, e = max(u, s0), min(u + L, s1)
                if s1 - e < blk[0] * 0.4:
                    e = s1
                if e - a > 0.3:
                    m = mats[0] if r.random() < 0.5 else mats[r.randrange(len(mats))]
                    pts = [M @ Vector((a + gap / 2, v, za + gap / 2)), M @ Vector((e - gap / 2, v, za + gap / 2)),
                           M @ Vector((e - gap / 2, v, zb - gap / 2)), M @ Vector((a + gap / 2, v, zb - gap / 2))]
                    fq(pts, n, m)
                u = e


def wedge(cx, cy, r0, r1, a0, a1, z0, z1, m):
    bm = bmf(m)
    pts = [(r0, a0), (r1, a0), (r1, a1), (r0, a1)]
    lo = [bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z0)) for r, a in pts]
    hi = [bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z1)) for r, a in pts]
    bm.faces.new(lo)
    bm.faces.new(list(reversed(hi)))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


def dome(cx, cy, z, r, h, seg, rings, m, open_top=0.0):
    """Hemispherical shell surface (single sided, outward) of radius r and height h; open_top leaves a hole r."""
    bm = bmf(m)
    rows = []
    for j in range(rings + 1):
        t = j / rings
        a = t * math.pi / 2
        rr = r * math.cos(a)
        if open_top and rr < open_top:
            rr = open_top
            zz = z + h * math.sin(math.acos(open_top / r))
            rows.append([bm.verts.new((cx + rr * math.cos(2 * math.pi * k / seg), cy + rr * math.sin(2 * math.pi * k / seg), zz)) for k in range(seg)])
            break
        zz = z + h * math.sin(a)
        if j == rings:
            rows.append([bm.verts.new((cx, cy, zz))])
            break
        rows.append([bm.verts.new((cx + rr * math.cos(2 * math.pi * k / seg), cy + rr * math.sin(2 * math.pi * k / seg), zz)) for k in range(seg)])
    for j in range(len(rows) - 1):
        A_, B_ = rows[j], rows[j + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            if len(B_) == 1:
                f = bm.faces.new((A_[k], A_[k2], B_[0]))
            else:
                f = bm.faces.new((A_[k], A_[k2], B_[k2], B_[k]))
            c = f.calc_center_median()
            FIXN.append(((PFX[0], m), f, (c - Vector((cx, cy, z))).normalized()))


def roof_slab(p_eave, p_ridge, x0, x1, th, m):
    """Slab between an eave line and the ridge line (both along x from x0 to x1)."""
    a = Vector((0.0, p_eave[0], p_eave[1]))
    b = Vector((0.0, p_ridge[0], p_ridge[1]))
    d = b - a
    nrm = Vector((0, -d.z, d.y)).normalized()
    if nrm.z < 0:
        nrm = -nrm
    for xa, xb in ((x0, x1),):
        P = [Vector((xa, a.y, a.z)), Vector((xb, a.y, a.z)), Vector((xb, b.y, b.z)), Vector((xa, b.y, b.z))]
        bm = bmf(m)
        lo = [bm.verts.new(p) for p in P]
        hi = [bm.verts.new(p + nrm * th) for p in P]
        bm.faces.new(lo)
        bm.faces.new(list(reversed(hi)))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return nrm


def crow_gable(M, half, z0, H, n, depth, m, cap='Dress', v0=0.0, finial=True):
    """Crow-stepped gable wall in frame M (u across, z up), base half width `half` at z0, roof height H."""
    sw = half / (n + 0.5)
    pts = [(-half, z0)]
    for i in range(n):
        u_in = -half + (i + 1) * sw
        zt = z0 + H * (1 - abs(u_in) / half) + 0.9
        u_out = -half + i * sw
        pts += [(u_out, zt), (u_in, zt)]
    zc = z0 + H + 1.4
    pts += [(-sw / 2, zc), (sw / 2, zc)]
    for i in reversed(range(n)):
        u_in = half - (i + 1) * sw
        zt = z0 + H * (1 - abs(u_in) / half) + 0.9
        u_out = half - i * sw
        pts += [(u_in, zt), (u_out, zt)]
    pts += [(half, z0)]
    prism(pts, depth, m, M, y0=v0 - depth)
    # cap stones on every step
    for k in range(1, len(pts) - 2, 2):
        (ua, za), (ub, zb) = pts[k], pts[k + 1]
        if abs(za - zb) < 1e-6:
            wb(M, min(ua, ub) - 0.15, max(ua, ub) + 0.15, v0 - depth - 0.15, v0 + 0.15, za, za + 0.35, cap)
    if finial:
        wb(M, -0.45, 0.45, v0 - depth / 2 - 0.45, v0 - depth / 2 + 0.45, zc + 0.35, zc + 1.6, cap)
        cyl((0, 0, 0), 0.28, 1.2, 'Gold', seg=6, r2=0.0, M=M @ T(0, v0 - depth / 2, zc + 1.6))
        ball((0, 0, 0), 0.32, 'Gold', u=6, v=4, M=M @ T(0, v0 - depth / 2, zc + 2.9))


# ================================================================================================ SHARED: plinth, stair
sec('helpers')
TER = -15.0 if A else -16.0
STEP_D = 0.9 if A else 0.75
PLX = HX + 0.6
PLB = (YB + 0.6) if A else (YB + 0.6)
bb(-PLX, PLX, TER, PLB, ZP - 0.3, -0.3, 'StoneD')
bb(-PLX - 0.2, PLX + 0.2, TER - 0.2, PLB + 0.2, -0.3, 0.0, 'StoneL')
# rusticated plinth faces (sides, back, front beside the stair)
Mw = frame((-PLX, 0, 0), (0, 1, 0), (-1, 0, 0))
Me = frame((PLX, 0, 0), (0, 1, 0), (1, 0, 0))
Mb = frame((0, PLB, 0), (-1, 0, 0), (0, 1, 0))
Mf = frame((0, TER, 0), (1, 0, 0), (0, -1, 0))
for k, (M_, u0, u1) in enumerate(((Mw, TER, PLB), (Me, TER, PLB), (Mb, -PLX, PLX), (Mf, -PLX, -SW - 0.8),
                                  (Mf, SW + 0.8, PLX))):
    face_blocks(M_, u0, u1, ZP - 0.1, -0.35, 2, (1.8, 3.0), ('StoneM', 'Rust', 'StoneD'), 30 + k, v=0.1)
# grand stair (5 steps) with cheek walls, lantern posts and city flagpoles at its foot
stairs(-SW, SW, TER, -1, NST, 0.0, STEP_H, STEP_D)
YFOOT = TER - NST * STEP_D
for s_ in (-1, 1):
    x0 = s_ * SW
    M_ = T(x0 + s_ * 0.7, 0, 0) @ Rz(math.pi / 2)
    # local u = world y (because Rz(90) maps local x -> world y), local y = world -x
    prism([(TER + 0.4, ZP - 0.2), (TER + 0.4, 1.0), (YFOOT, ZP + 1.2), (YFOOT - 0.4, ZP + 1.2), (YFOOT - 0.4, ZP - 0.2)],
          1.4, 'StoneM', M_)
    prism([(TER + 0.4, 1.0), (TER + 0.4, 1.3), (YFOOT, ZP + 1.5), (YFOOT, ZP + 1.2)], 1.7, 'StoneL', M_)
    # newel post with a lantern
    bb(x0 + s_ * 0.7 - 0.8, x0 + s_ * 0.7 + 0.8, YFOOT - 1.2, YFOOT + 0.4, ZP - 0.2, ZP + 2.2, 'StoneL')
    bb(x0 + s_ * 0.7 - 0.95, x0 + s_ * 0.7 + 0.95, YFOOT - 1.35, YFOOT + 0.55, ZP + 2.2, ZP + 2.55, 'Dress')
    cyl((x0 + s_ * 0.7, YFOOT - 0.4, ZP + 2.55), 0.16, 2.6, 'Metal', seg=6)
    lantern(x0 + s_ * 0.7, YFOOT - 0.4, ZP + 5.1, hang=False, scale=1.1)
    # city flagpole
    fx = s_ * (SW + 4.2)
    cyl((fx, YFOOT + 0.5, ZP - 0.1), 0.7, 0.8, 'StoneL', seg=8)
    cyl((fx, YFOOT + 0.5, ZP + 0.7), 0.16, 13.5, 'Metal', seg=6)
    ball((fx, YFOOT + 0.5, ZP + 14.3), 0.32, 'Gold', u=6, v=4)

    def flagP(u, v, fx=fx, s_=s_):
        L, Hh = 5.0, 3.0
        x = fx - s_ * (0.2 + u * L)
        z = ZP + 13.8 - v * Hh
        y = YFOOT + 0.5 + 0.35 * math.sin(u * 3.0 + v * 0.6) * u
        return Vector((x, y, z))
    sheet(flagP, 6, 2, 0.06, 'Navy')
    for vv in (0.06, 0.94):
        sheet(lambda u, v, vv=vv, fx=fx, s_=s_: Vector((fx - s_ * (0.2 + u * 5.0), YFOOT + 0.5 + 0.35 * math.sin(u * 3.0 + vv * 0.6) * u - 0.04,
                                                        ZP + 13.8 - (vv - 0.06 + v * 0.12) * 3.0)), 6, 1, 0.08, 'Gold')
LIGHTS.append(((0.0, YFOOT - 0.6, ZP + 4.6), 600.0, WARM, 'stair foot (lantern posts), the banker'))
sec('plinth, stair, flagpoles')

# ================================================================================================ SHARED: hall shell
MF0 = frame((0, YF, 0), (1, 0, 0), (0, -1, 0))
MW0 = frame((-HX, 0, 0), (0, 1, 0), (-1, 0, 0))
ME0 = frame((HX, 0, 0), (0, 1, 0), (1, 0, 0))
MB0 = frame((0, YB, 0), (-1, 0, 0), (0, 1, 0))
DOOR_W, DOOR_SP = 5.6, 5.8
DOOR_TOP = DOOR_SP + DOOR_W / 2
WIN_W = 2.6
WIN_Z0, WIN_SP = 3.0, 7.6
WK = 'p' if A else 'r'
WIN_TOP = WIN_SP + rise(WIN_W, WK)
ARC_Y0 = AYF if A else -14.0     # side wall starts at the arcade front (A: arcade side arches)


# A4: where two walls met at a corner both ran to it, so their faces lay on one another over the last WT studs (the black
# upright slits by the quoins and the belfry): the side walls now stop at the inner face of the front / back wall.
EW = WT if A4 else 0.0


def hall_wall(M, u0, u1, wins, door=None, extra_holes=(), m='Wall', z1=GF, inner=True, lit=True, bars=False, kind=WK):
    holes = [(u - WIN_W / 2, u + WIN_W / 2, WIN_Z0, WIN_TOP) for u in wins] + list(extra_holes)
    if door:
        holes.append((door[0] - door[1] / 2, door[0] + door[1] / 2, 0.0, door[2] + door[1] / 2))
    wall(M, u0, u1, -WT, 0.0, 0.0, z1, holes, m)
    for i, u in enumerate(wins):
        window(M, u, WIN_Z0, WIN_W, WIN_SP, kind=kind, lit=(lit if isinstance(lit, bool) else lit[i]), bars=bars,
               ring=not A)
    if door:
        arch_fill(M, door[0], door[1], door[2], door[2] + door[1] / 2 + 0.01, WT, m, y0=-WT, kind='r')
    return holes


# front wall: the great door (behind the porch / gatehouse) and two windows into the arcade / loggia
hf = hall_wall(MF0, -HX + EW, HX - EW, [-11.5, 11.5], door=(0.0, DOOR_W, DOOR_SP))
ring_stones(MF0, 0.0, DOOR_W, DOOR_SP, 0.8, WT + 0.2, -WT, n=9)
for s_ in (-1, 1):   # door leaves open into the hall (iron bands, gold studs)
    door_leaf((s_ * (DOOR_W / 2 - 0.2), IYF + 0.2, 0.0), DOOR_W / 2 - 0.2, DOOR_SP + 1.6, math.pi / 2 + (0.25 * s_), studs=True)
# west wall: three lit windows; east wall (treasury side): barred windows and the iron-bound treasury door
SIDE_W = [-3.0, 3.5, 10.0]
hw = hall_wall(MW0, (ARC_Y0 if A else YF) + EW, YB - EW, SIDE_W,
               extra_holes=([(-12.6, -9.4, 0.0, 6.0 + 1.6)] if A else []), lit=[True, False, True])
TDOOR = (3.5, 3.6, 4.6)
he = hall_wall(ME0, (ARC_Y0 if A else YF) + EW, YB - EW, [-3.0, 10.0], door=TDOOR,
               extra_holes=([(-12.6, -9.4, 0.0, 6.0 + 1.6)] if A else []), lit=[True, False], bars=True)
if A:
    for M_ in (MW0, ME0):
        arch_fill(M_, -11.0, 3.2, 6.0, 7.61, WT, 'Wall', y0=-WT, kind='r')
        ring_stones(M_, -11.0, 3.2, 6.0, 0.6, WT + 0.15, -WT, n=7)
# treasury door: closed, iron-bound, gold key above, lantern
door_leaf((HX - 0.6, TDOOR[0] - TDOOR[1] / 2, 0.0), TDOOR[1], TDOOR[2] + 1.2, math.pi / 2, studs=True, thick=0.4)
ring_stones(ME0, TDOOR[0], TDOOR[1], TDOOR[2], 0.7, WT + 0.2, -WT, n=7, mats=('Dress', 'StoneM'))
for k in range(5):
    zz = 0.6 + k * 1.25
    wb(ME0, TDOOR[0] - TDOOR[1] / 2, TDOOR[0] + TDOOR[1] / 2, -0.62, -0.55, zz, zz + 0.25, 'Iron')
lantern(HX + 0.9, TDOOR[0] + 3.0, 6.4, light=(420.0, WARM, 'treasury side door'))
bb(HX, HX + 1.1, TDOOR[0] + 2.95, TDOOR[0] + 3.05, 8.4, 8.5, 'Metal')
# back wall: two windows and the round vault opening
VZ, VR = 3.4, 3.0
if A:
    hb = hall_wall(MB0, -HX, HX, [-11.0, 11.0], extra_holes=[(-VR - 0.2, VR + 0.2, VZ - VR - 0.2, VZ + VR + 0.2)])
    ring_slab(MB0, 0.0, VZ, VR, -VR - 0.2, VR + 0.2, VZ - VR - 0.2, VZ + VR + 0.2, WT, 'Wall', -WT)
else:
    # the vault drum cuts the back wall: two wall pieces beside it
    hall_wall(MB0, -HX, -6.0, [-11.0])
    hall_wall(MB0, 6.0, HX, [11.0])
sec('hall walls, doors')

# ---- interior: dark plaster skin, wainscot, floor, beams, ceiling
for (M_, u0, u1, holes) in ((MF0, -IX, IX, hf), (MW0, IYF, IYB, hw), (ME0, IYF, IYB, he)):
    wall(M_, u0, u1, -WT - 0.06, -WT, 3.6, GF - 0.8, holes, 'PlasI')
    wall(M_, u0, u1, -WT - 0.14, -WT, 0.0, 3.6, holes, 'Panel')
    wall(M_, u0, u1, -WT - 0.24, -WT - 0.1, 3.5, 3.8, holes, 'WoodD')
if A:
    wall(MB0, -IX, IX, -WT - 0.06, -WT, 3.6, GF - 0.8, hb, 'PlasI')
    wall(MB0, -IX, IX, -WT - 0.14, -WT, 0.0, 3.6, hb, 'Panel')
else:
    for (u0, u1, w) in ((-IX, -6.4, -11.0), (6.4, IX, 11.0)):
        h_ = [(w - WIN_W / 2, w + WIN_W / 2, WIN_Z0, WIN_TOP)]
        wall(MB0, u0, u1, -WT - 0.06, -WT, 3.6, GF - 0.8, h_, 'PlasI')
        wall(MB0, u0, u1, -WT - 0.14, -WT, 0.0, 3.6, h_, 'Panel')
# floor: dark chequer of slate slabs, a red runner from the door to the counter
TS = 2.4
nx, ny = int(2 * IX / TS) + 1, int((IYB - IYF) / TS) + 1
for i in range(nx):
    for j in range(ny):
        x0, y0 = -IX + i * TS, IYF + j * TS
        x1, y1 = min(x0 + TS, IX), min(y0 + TS, IYB)
        quad_up(x0, x1, y0, y1, 0.02, 'TileA' if (i + j) % 2 else 'TileB')
bb(-1.9, 1.9, IYF + 0.1, 2.4, 0.02, 0.07, 'Carpet')
for s_ in (-1, 1):
    bb(s_ * 1.9 - 0.15, s_ * 1.9 + 0.15, IYF + 0.1, 2.4, 0.02, 0.08, 'CarpetG')
# columns with capitals and the beamed ceiling
COLS = [(-8.5, -1.0), (8.5, -1.0), (-8.5, 7.6), (8.5, 7.6)] if A else [(-9.0, -1.0), (9.0, -1.0)]
C_SH, C_CAP = ('StoneM', 'StoneD') if A2 else ('StoneL', 'StoneM')   # A2: columns two tones darker
for (cx, cy) in COLS:
    bb(cx - 0.9, cx + 0.9, cy - 0.9, cy + 0.9, 0.0, 0.9, C_CAP)
    cyl((cx, cy, 0.9), 0.62, GF - 2.6, C_SH, seg=8)
    cyl((cx, cy, GF - 1.7), 0.62, 0.5, C_CAP, seg=8, r2=0.95)
    bb(cx - 1.0, cx + 1.0, cy - 1.0, cy + 1.0, GF - 1.2, GF - 0.8, C_CAP)
for cx in (-8.5 if A else -9.0, 8.5 if A else 9.0):
    bb(cx - 0.55, cx + 0.55, IYF, IYB, GF - 0.8, GF, 'Wood')
for k in range(7):
    yy = IYF + 1.4 + k * (IYB - IYF - 2.8) / 6
    bb(-IX, IX, yy - 0.3, yy + 0.3, GF - 0.55, GF, 'WoodD')
with part('dach'):
    CI = 0.1 if A4 else 0.0   # A4: its dark edge no longer lies in the plane of the outer walls
    bb(-HX + CI, HX - CI, YF, YB - CI, GF, GF + 0.35, 'Ceil')
sec('interior shell, floor, ceiling')

# ---- counter with brass grilles, ledgers, coins, scales
CY = 3.3
CX = 11.0
bb(-CX, CX, CY - 0.6, CY + 0.6, 0.0, 1.35, 'Panel')
bb(-CX - 0.2, CX + 0.2, CY - 0.8, CY + 0.75, 1.35, 1.55, 'Marble')
bb(-CX + 0.1, CX - 0.1, CY - 0.75, CY - 0.6, 0.15, 0.3, 'WoodD')
for k in range(8):   # raised panels on the public side
    xx = -CX + 1.375 + k * 2.75
    bb(xx - 1.0, xx + 1.0, CY - 0.7, CY - 0.6, 0.45, 1.15, 'WoodD')
posts = [-CX + k * (2 * CX) / 5 for k in range(6)]
for xx in posts:
    bb(xx - 0.14, xx + 0.14, CY - 0.14, CY + 0.14, 1.55, 3.9, 'Brass')
bb(-CX, CX, CY - 0.16, CY + 0.16, 3.75, 3.95, 'Brass')
for a, b in zip(posts, posts[1:]):
    mid = (a + b) / 2
    for k in range(1, 8):
        xx = a + k * (b - a) / 8
        if abs(xx - mid) < 0.75:
            continue   # the teller's window
        bb(xx - 0.035, xx + 0.035, CY - 0.035, CY + 0.035, 1.55, 3.75, 'Brass')
    bb(mid - 0.75, mid + 0.75, CY - 0.05, CY + 0.05, 2.75, 2.85, 'Brass')
    # coins and ledgers on the marble
    for j in range(rnd.randint(1, 3)):
        cyl((mid + rnd.uniform(-0.7, 0.7), CY - 0.45 + rnd.uniform(-0.1, 0.1), 1.55), 0.18, 0.1 + 0.08 * rnd.randint(1, 4), 'Gold', seg=6)
    bb(mid + 0.9, mid + 1.6, CY - 0.1, CY + 0.5, 1.55, 1.72, 'Leather')
    bb(mid + 0.95, mid + 1.55, CY - 0.05, CY + 0.45, 1.72, 1.76, 'Paper')
# scales in the middle bay, candle lamps on the counter (one game light)
sx = (posts[2] + posts[3]) / 2
cyl((sx - 1.2, CY + 0.35, 1.55), 0.25, 0.1, 'Brass', seg=6)
cyl((sx - 1.2, CY + 0.35, 1.65), 0.05, 1.0, 'Brass', seg=4)
bb(sx - 1.75, sx - 0.65, CY + 0.32, CY + 0.38, 2.6, 2.66, 'Brass')
for dx in (-0.5, 0.5):
    cyl((sx - 1.2 + dx, CY + 0.35, 2.1), 0.22, 0.08, 'Brass', seg=6)
for xx in (posts[1], posts[4]):
    cyl((xx, CY + 0.35, 1.55), 0.16, 0.5, 'Brass', seg=6)
    bb(xx - 0.07, xx + 0.07, CY + 0.28, CY + 0.42, 2.05, 2.4, 'Flame')
LIGHTS.append(((0.0, CY + 0.8, 3.2), 120.0, WARM, 'counter candles'))
# gates at both counter ends (half-open low doors)
for s_ in (-1, 1):
    bb(s_ * CX - 0.15, s_ * CX + 0.15, CY - 0.6, CY + 0.6, 0.0, 2.0, 'Panel')
    bb(s_ * CX - 0.2, s_ * CX + 0.2, CY - 0.65, CY + 0.65, 2.0, 2.15, 'Brass')
sec('counter')

# ---- behind the counter: clerk desks, chests, coin sacks, ledger shelves, two banners on the back wall
for s_ in (-1, 1):
    x = s_ * 12.0
    # ledger shelves on the side walls behind the counter
    sx_ = s_ * (IX - 0.2)
    x_in, x_out = (IX - 0.9) * s_, (IX - 0.15) * s_
    xa, xb = min(x_in, x_out), max(x_in, x_out)
    bb(xa, xb, 5.6, 5.8, 0.0, 6.6, 'WoodD')
    bb(xa, xb, 11.0, 11.2, 0.0, 6.6, 'WoodD')
    bb(xa, xb, 5.6, 11.2, 6.4, 6.6, 'WoodD')
    for k in range(4):
        zz = 0.3 + k * 1.55
        bb(xa, xb, 5.8, 11.0, zz, zz + 0.12, 'Wood')
        yy = 5.9
        while yy < 10.8:
            bw = rnd.uniform(0.18, 0.32)
            hh = rnd.uniform(0.9, 1.25)
            bb(xa + 0.1, xb - 0.1, yy, yy + bw, zz + 0.12, zz + 0.12 + hh, 'Leather' if rnd.random() < 0.6 else ('Ox' if rnd.random() < 0.5 else 'Paper'))
            yy += bw + 0.03
    # iron-bound chests along the back wall
    for (cx, cy, rz) in (((s_ * 6.6, 11.6, 0.0), (s_ * 9.2, 11.7, 0.08 * s_)) if A else
                         ((s_ * 10.0, 11.6, 0.0), (s_ * 12.6, 11.7, 0.08 * s_))):
        box((cx, cy, 0.55), (2.2, 1.3, 1.1), 'Wood', rz=rz)
        box((cx, cy, 1.2), (2.2, 1.3, 0.25), 'WoodD', rz=rz)
        for dx in (-0.75, 0.75):
            box((cx + dx * math.cos(rz), cy + dx * math.sin(rz), 0.68), (0.16, 1.36, 1.36), 'Iron', rz=rz)
        box((cx - 0.75 * math.sin(rz), cy - 0.66 * math.cos(rz), 0.85), (0.3, 0.1, 0.4), 'Gold', rz=rz)
    # coin sacks
    for k in range(3):
        bx, by = s_ * ((4.4 if A else 7.0) + 0.7 * k), 10.6 + 0.5 * (k % 2)
        ball((bx, by, 0.55), 0.6, 'Sack', sc=(1, 1, 0.95), u=6, v=4)
        cyl((bx, by, 1.0), 0.22, 0.4, 'Sack', seg=5, r2=0.12)
        bb(bx - 0.25, bx + 0.25, by - 0.25, by + 0.25, 1.15, 1.25, 'Leather')
    # clerk's desk with a lamp-less ledger behind each half of the counter
    bb(s_ * 5.5 - 1.6, s_ * 5.5 + 1.6, 6.2, 7.4, 0.0, 1.5, 'Panel')
    bb(s_ * 5.5 - 1.7, s_ * 5.5 + 1.7, 6.1, 7.5, 1.5, 1.62, 'WoodD')
    bb(s_ * 5.5 - 0.6, s_ * 5.5 + 0.6, 6.5, 7.2, 1.62, 1.72, 'Paper')
    bb(s_ * 5.5 + 0.8, s_ * 5.5 + 1.3, 6.6, 7.1, 1.62, 1.95, 'Gold')
# banners either side of the vault
MBi = frame((0, IYB - 0.15, 0), (-1, 0, 0), (0, -1, 0))   # inner face of the back wall, facing the hall
for s_, sign in ((-1, 'coin'), (1, 'coin')):
    banner(MBi, s_ * (6.2 if A else 7.6), GF - 1.3, 2.4, 7.2, 0.0, base='Ox' if (A and not A2) else 'Navy', sign=sign)
sec('furniture, chests, shelves')

# ---- chandeliers (two game lights)
CHAND = [(0.0, -1.5, GF - 4.0), (0.0, 8.4, GF - 4.2)]
for (cx, cy, cz) in CHAND:
    bb(cx - 0.06, cx + 0.06, cy - 0.06, cy + 0.06, cz + 0.4, GF - 0.5, 'Metal')
    n = 8
    R_ = 2.0
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        beam((cx + R_ * math.cos(a0), cy + R_ * math.sin(a0), cz), (cx + R_ * math.cos(a1), cy + R_ * math.sin(a1), cz), 0.18, 0.22, 'Iron')
        if k % 2 == 0:
            beam((cx, cy, cz + 1.6), (cx + R_ * math.cos(a0), cy + R_ * math.sin(a0), cz), 0.06, 0.06, 'Metal')
        px, py = cx + R_ * math.cos(a0 + math.pi / n), cy + R_ * math.sin(a0 + math.pi / n)
        cyl((px, py, cz + 0.1), 0.18, 0.08, 'Brass', seg=5)
        bb(px - 0.07, px + 0.07, py - 0.07, py + 0.07, cz + 0.18, cz + 0.6, 'Paper')
        bb(px - 0.05, px + 0.05, py - 0.05, py + 0.05, cz + 0.6, cz + 0.82, 'Flame')
    cyl((cx, cy, cz - 0.4), 0.3, 0.5, 'Iron', seg=6, r2=0.1)
    cyl((cx, cy, cz + 1.6), 0.25, 0.3, 'Iron', seg=6)
    LIGHTS.append(((cx, cy, cz + 0.5), 380.0, WARM, 'chandelier'))
sec('chandeliers')


# ---- the vault door (round, steel, gold bolts, spoked wheel), opened 60 degrees into the hall
def vault_door(hinge, ang, r=VR, zc=VZ):
    M = T(*hinge) @ Rz(ang) @ T(-r - 0.1, 0, zc)
    cyl((0, -0.5, 0), r, 0.9, 'Steel', seg=16, M=M, R=Rx(-math.pi / 2))
    cyl((0, -0.62, 0), r * 0.82, 0.14, 'Gold', seg=16, M=M, R=Rx(-math.pi / 2))
    cyl((0, -0.7, 0), r * 0.74, 0.14, 'Steel', seg=16, M=M, R=Rx(-math.pi / 2))
    for k in range(10):
        a = 2 * math.pi * k / 10
        cyl((0, 0, 0), 0.16, 0.3, 'Gold', seg=6, M=M @ T(r * 0.9 * math.cos(a), -0.75, r * 0.9 * math.sin(a)), R=Rx(math.pi / 2))
    cyl((0, -0.9, 0), 0.32, 0.4, 'Gold', seg=8, M=M, R=Rx(math.pi / 2))
    for k in range(3):
        a = math.pi * k / 3
        p0 = M @ Vector((1.3 * math.cos(a), -1.15, 1.3 * math.sin(a)))
        p1 = M @ Vector((-1.3 * math.cos(a), -1.15, -1.3 * math.sin(a)))
        beam(p0, p1, 0.14, 0.14, 'Gold')
    for k in range(10):
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        beam(M @ Vector((1.3 * math.cos(a0), -1.15, 1.3 * math.sin(a0))), M @ Vector((1.3 * math.cos(a1), -1.15, 1.3 * math.sin(a1))),
             0.12, 0.12, 'Gold')
    # heavy hinge blocks at the hinge side
    for dz in (-1.6, 1.6):
        box((r + 0.1, -0.2, dz), (0.7, 1.2, 0.7), 'Iron', M=M)


def vault_frame(M, cz, r):
    """Gold ring and twelve radial stones around a round vault opening, on the hall side of frame M (v out)."""
    if A2:
        vault_frame2(M, cz, r)
        return
    for k in range(12):
        a0, a1 = 2 * math.pi * k / 12 + 0.03, 2 * math.pi * (k + 1) / 12 - 0.03
        ro = r + (1.25 if k % 3 == 0 else 1.0)
        pts = [(r * math.cos(a0), cz + r * math.sin(a0)), (ro * math.cos(a0), cz + ro * math.sin(a0)),
               (ro * math.cos(a1), cz + ro * math.sin(a1)), (r * math.cos(a1), cz + r * math.sin(a1))]
        pts = [(u, max(z, 0.0)) for u, z in pts]
        prism(pts, 0.3, 'StoneD' if k % 2 else 'StoneM', M, y0=0.0)
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        beam(M @ Vector(((r + 0.05) * math.cos(a0), 0.36, cz + (r + 0.05) * math.sin(a0))),
             M @ Vector(((r + 0.05) * math.cos(a1), 0.36, cz + (r + 0.05) * math.sin(a1))), 0.2, 0.2, 'Gold')
    # gold key emblem over the vault
    zk = cz + r + 1.9
    for k in range(8):
        a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
        beam(M @ Vector((-1.4 + 0.45 * math.cos(a0), 0.4, zk + 0.45 * math.sin(a0))),
             M @ Vector((-1.4 + 0.45 * math.cos(a1), 0.4, zk + 0.45 * math.sin(a1))), 0.14, 0.16, 'Gold')
    wb(M, -0.95, 1.5, 0.3, 0.5, zk - 0.08, zk + 0.08, 'Gold')
    wb(M, 1.0, 1.15, 0.3, 0.5, zk - 0.55, zk - 0.08, 'Gold')
    wb(M, 1.35, 1.5, 0.3, 0.5, zk - 0.45, zk - 0.08, 'Gold')


def key_relief(M, u, z, s, v, d, m='Gold'):
    """Key in relief in frame M: bow ring on the left (u - s), shaft to the right, two bits hanging down."""
    rb = 0.42 * s
    bu = u - 0.95 * s
    for k in range(10):
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        beam(M @ Vector((bu + rb * math.cos(a0), v + d / 2, z + rb * math.sin(a0))),
             M @ Vector((bu + rb * math.cos(a1), v + d / 2, z + rb * math.sin(a1))), 0.2 * s, d, m,
             up=tuple(M.to_3x3() @ Vector((0, 1, 0))))
    wb(M, bu + rb - 0.04 * s, u + 1.15 * s, v, v + d, z - 0.11 * s, z + 0.11 * s, m)
    wb(M, u + 0.85 * s, u + 1.15 * s, v, v + d, z - 0.62 * s, z - 0.11 * s, m)
    wb(M, u + 0.4 * s, u + 0.66 * s, v, v + d, z - 0.48 * s, z - 0.11 * s, m)


def vault_frame2(M, cz, r):
    """A2: fourteen equal voussoirs (#8E8C88) with a big keystone at the top, the gold ring, the key above."""
    n = 14
    hw = math.pi / n
    for k in range(n):
        ac = math.pi / 2 + 2 * math.pi * k / n
        key = k == 0
        a0, a1 = ac - hw + 0.025, ac + hw - 0.025
        ro = r + (1.75 if key else 1.1)
        if key:
            a0, a1 = ac - hw * 1.25, ac + hw * 1.25
        if key:   # flat, wider outer edge (classic wedge)
            pts = [(r * math.cos(a0), cz + r * math.sin(a0)), (0.95, cz + ro), (-0.95, cz + ro),
                   (r * math.cos(a1), cz + r * math.sin(a1))]
        else:
            pts = [(r * math.cos(a0), cz + r * math.sin(a0)), (ro * math.cos(a0), cz + ro * math.sin(a0)),
                   (ro * math.cos(a1), cz + ro * math.sin(a1)), (r * math.cos(a1), cz + r * math.sin(a1))]
        pts = [(u, max(z, 0.0)) for u, z in pts]
        prism(pts, 0.55 if key else 0.35, 'Vous', M, y0=0.0)
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        beam(M @ Vector(((r + 0.05) * math.cos(a0), 0.4, cz + (r + 0.05) * math.sin(a0))),
             M @ Vector(((r + 0.05) * math.cos(a1), 0.4, cz + (r + 0.05) * math.sin(a1))), 0.2, 0.2, 'Gold')
    key_relief(M, 0.0, cz + r + 2.75, 0.9, 0.3, 0.18)


def hoard(cx, cy, w, d, seed):
    """Vault floor: heaped gold (dim glow), coin stacks, chests and a shelf of ingots."""
    r = random.Random(seed)
    for k in range(5):
        x, y = cx + r.uniform(-w / 2, w / 2), cy + r.uniform(-d / 2, d / 2)
        ball((x, y, 0.0), r.uniform(0.8, 1.3), 'Hoard', sc=(1.3, 1.0, 0.45), u=8, v=4)
    for k in range(10):
        x, y = cx + r.uniform(-w / 2, w / 2), cy + r.uniform(-d / 2, d / 2)
        cyl((x, y, 0.0), 0.2, r.uniform(0.2, 0.7), 'Gold', seg=6)
    for k in range(6):
        x, y = cx + r.uniform(-w / 2, w / 2), cy + d / 2 - 0.3
        bb(x - 0.4, x + 0.4, y - 0.2, y + 0.2, 1.6 + 0.0, 1.9, 'Gold')


def band(cx, cy, r, z0, z1, seg, m, a0=0.0):
    """Single-sided outward strip around a vertical axis (rustication course, gold band)."""
    bm = bmf(m)
    lo = [bm.verts.new((cx + r * math.cos(a0 + 2 * math.pi * k / seg), cy + r * math.sin(a0 + 2 * math.pi * k / seg), z0)) for k in range(seg)]
    hi = [bm.verts.new((cx + r * math.cos(a0 + 2 * math.pi * k / seg), cy + r * math.sin(a0 + 2 * math.pi * k / seg), z1)) for k in range(seg)]
    for k in range(seg):
        k2 = (k + 1) % seg
        f = bm.faces.new((lo[k], lo[k2], hi[k2], hi[k]))
        c = f.calc_center_median()
        FIXN.append(((PFX[0], m), f, Vector((c.x - cx, c.y - cy, 0)).normalized()))


def slit(cx, cy, r, a, z0, h, lit, w=0.7):
    """Barred arrow slit on a round wall at angle a."""
    x, y = cx + r * math.cos(a), cy + r * math.sin(a)
    rz = a + math.pi / 2
    box((x, y, z0 + h / 2), (w + 0.7, 0.3, h + 0.8), 'Dress', rz=rz)
    box((x + 0.1 * math.cos(a), y + 0.1 * math.sin(a), z0 + h / 2), (w, 0.3, h), 'Glow' if lit else 'Pane', rz=rz)
    for d in (-w / 4, w / 4):
        box((x + 0.22 * math.cos(a) + d * math.cos(rz), y + 0.22 * math.sin(a) + d * math.sin(rz), z0 + h / 2),
            (0.1, 0.1, h + 0.2), 'Iron', rz=rz)


def bartizan(x, y, z0, z1, r, roof_h, seg=8, corbel=0.0):
    with part('wieza'):
        if corbel:
            cyl((x, y, z0 - corbel), r * 0.35, corbel, 'Dress', seg=seg, r2=r)
        cyl((x, y, z0), r, z1 - z0, 'Wall', seg=seg)
        band(x, y, r + 0.06, z0 + 0.6, z0 + 1.0, seg, 'Dress')
        cyl((x, y, z1), r + 0.3, 0.45, 'Dress', seg=seg)
        cyl((x, y, z1 + 0.45), r + 0.35, roof_h, 'Roof', seg=seg, r2=0.0)
        ball((x, y, z1 + 0.45 + roof_h + 0.2), 0.35, 'Gold', u=6, v=4)


if A:
    # ============================================================================================ A: arcade
    TW = 4.1
    MA = frame((0, AYF, 0), (1, 0, 0), (0, -1, 0))
    A_SP = 6.0
    BAYS = [(7.3, 4.6), (13.4, 4.6)]
    holes = []
    for s_ in (-1, 1):
        for (c, w) in BAYS:
            holes.append((s_ * c - w / 2, s_ * c + w / 2, 0.0, A_SP + rise(w, 'p')))
    for (u0, u1) in ((-HX, -TW), (TW, HX)):
        wall(MA, u0, u1, -WT, 0.0, 0.0, GF, holes, 'Wall')
    for (h0, h1, _, top) in holes:
        c, w = (h0 + h1) / 2, h1 - h0
        arch_fill(MA, c, w, A_SP, top + 0.01, WT, 'Wall', y0=-WT, kind='p')
        ring_stones(MA, c, w, A_SP, 0.6, WT + 0.15, -WT, kind='p', n=7)
        lantern(c, (AYF + YF) / 2, GF - 3.4, scale=0.9)
    # pier bases, string course under the upper floor, rusticated quoins on the arcade corners
    for s_ in (-1, 1):
        for uc in (s_ * 4.5, s_ * 10.35, s_ * 17.1):
            wb(MA, uc - 0.9, uc + 0.9, -0.1, 0.25, 0.0, 1.2, 'StoneM')
        wb(MA, min(s_ * TW, s_ * HX) - 0.0, max(s_ * TW, s_ * HX) + 0.0, -0.2, 0.3, GF - 0.5, GF, 'Dress')
    for s_ in (-1, 1):
        bb(min(s_ * (TW + 0.0), s_ * HX), max(s_ * TW, s_ * HX), AYF + WT, YF, GF - 0.35, GF, 'Ceil')
    if A2:
        # quoins on the four body corners (ground floor stone, upper floor above the hall hidden indoors)
        HQ = 1.4
        for (cx_, cy_, sx_, sy_) in ((-HX, AYF, -1, -1), (HX, AYF, 1, -1), (-HX, YB, -1, 1), (HX, YB, 1, 1)):
            for k in range(int(UZ / HQ)):
                za, zb = k * HQ + 0.03, (k + 1) * HQ - 0.03
                lx, ly = (1.7, 0.85) if k % 2 == 0 else (0.85, 1.7)
                with part('' if zb <= GF + 0.01 else 'dach'):
                    bb(min(cx_ + sx_ * 0.12, cx_ - sx_ * lx), max(cx_ + sx_ * 0.12, cx_ - sx_ * lx),
                       min(cy_ + sy_ * 0.12, cy_ - sy_ * ly), max(cy_ + sy_ * 0.12, cy_ - sy_ * ly), za, zb, 'StoneL')
        # band of coursed slate ashlar round the ground floor, under the window sills
        BZ = 2.55
        bmats = ('StoneL', 'StoneL', 'Dress')
        face_blocks(MA, -HX + 0.85, -TW, 0.0, BZ, 3, (1.4, 2.4), bmats, 201, v=0.1, holes=holes)
        face_blocks(MA, TW, HX - 0.85, 0.0, BZ, 3, (1.4, 2.4), bmats, 202, v=0.1, holes=holes)
        face_blocks(MW0, AYF + 0.85, YB - 0.85, 0.0, BZ, 3, (1.4, 2.4), bmats, 203, v=0.1,
                    holes=[(-12.6, -9.4, 0.0, 7.6)])
        face_blocks(ME0, AYF + 0.85, YB - 0.85, 0.0, BZ, 3, (1.4, 2.4), bmats, 204, v=0.1,
                    holes=[(-12.6, -9.4, 0.0, 7.6), (TDOOR[0] - TDOOR[1] / 2 - 0.9, TDOOR[0] + TDOOR[1] / 2 + 0.9, 0.0, 7.0)])
        face_blocks(MB0, -HX + 0.85, HX - 0.85, 0.0, BZ, 3, (1.4, 2.4), bmats, 205, v=0.1,
                    holes=[(-6.7, 6.7, 0.0, 12.0)])
        for M_, u0, u1 in ((MA, -HX + 0.85, -TW), (MA, TW, HX - 0.85), (MW0, AYF + 0.85, YB - 0.85),
                           (ME0, AYF + 0.85, YB - 0.85), (MB0, -HX + 0.85, HX - 0.85)):
            hs = holes if M_ is MA else ([(-12.6, -9.4, 0.0, 7.6)] if M_ is MW0 else
                                         ([(-12.6, -9.4, 0.0, 7.6), (1.7, 5.3, 0.0, 7.0)] if M_ is ME0 else
                                          [(-6.7, 6.7, 0.0, 12.0)]))
            for (s0, s1) in free_spans(u0, u1, hs, BZ, BZ + 0.3):
                wb(M_, s0, s1, -0.1, 0.22, BZ, BZ + 0.3, 'StoneL')
        # bank sign: wrought-iron bracket on the pier of the east arcade arch, navy board with a gold key (both faces)
        SXc, SY0 = 10.35, AYF
        bb(SXc - 0.4, SXc + 0.4, SY0 - 0.15, SY0, 9.0, 11.3, 'Iron')
        beam((SXc, SY0 - 0.1, 10.9), (SXc, SY0 - 3.3, 10.9), 0.18, 0.24, 'Iron')
        beam((SXc, SY0 - 0.1, 9.2), (SXc, SY0 - 2.4, 10.85), 0.14, 0.16, 'Iron')
        for k in range(6):   # scroll in the bracket corner
            a0, a1 = math.pi * k / 6 * 1.6, math.pi * (k + 1) / 6 * 1.6
            beam((SXc, SY0 - 1.1 + 0.45 * math.cos(a0), 10.3 + 0.45 * math.sin(a0)),
                 (SXc, SY0 - 1.1 + 0.45 * math.cos(a1), 10.3 + 0.45 * math.sin(a1)), 0.1, 0.1, 'Iron', up=(1, 0, 0))
        ball((SXc, SY0 - 3.35, 10.9), 0.2, 'Gold', u=6, v=4)
        for yy in (SY0 - 1.0, SY0 - 3.0):
            bb(SXc - 0.05, SXc + 0.05, yy - 0.05, yy + 0.05, 10.15, 10.8, 'Metal')
        SZ0, SZ1 = 7.1, 10.15
        bb(SXc - 0.1, SXc + 0.1, SY0 - 3.1, SY0 - 0.9, SZ0, SZ1, 'Navy')
        for sx_ in (-1, 1):
            Mk = frame((SXc + sx_ * 0.1, SY0 - 2.0, 0), (0, -sx_, 0), (sx_, 0, 0))
            for (u0, u1, z0, z1) in ((-1.1, 1.1, SZ0, SZ0 + 0.16), (-1.1, 1.1, SZ1 - 0.16, SZ1),
                                     (-1.1, -0.94, SZ0, SZ1), (0.94, 1.1, SZ0, SZ1)):
                wb(Mk, u0, u1, 0.0, 0.06, z0, z1, 'Gold')
            key_relief(Mk, 0.0, (SZ0 + SZ1) / 2 + 0.25, 0.78, 0.0, 0.1)
    # ============================================================================================ A: belfry
    TY0, TY1 = -15.0, -6.8
    TC = (TY0 + TY1) / 2
    TT = 44.0
    MT = frame((0, TY0, 0), (1, 0, 0), (0, -1, 0))
    with part('wieza'):
        wall(MT, -TW, TW, -WT, 0.0, 0.0, GF, [(-3.2, 3.2, 0.0, 10.2)], 'Wall')
        arch_fill(MT, 0.0, 6.4, 7.0, 10.21, WT, 'Wall', y0=-WT)
        ring_stones(MT, 0.0, 6.4, 7.0, 0.9, WT + 0.25, -WT, n=11, mats=('Dress', 'StoneL'))
        for s_ in (-1, 1):
            Ms = frame((s_ * TW, 0, 0), (0, 1, 0), (s_, 0, 0))
            wall(Ms, TY0 + EW, YF, -WT, 0.0, 0.0, GF, [(-12.4, -9.4, 0.0, 5.6 + 1.5)], 'Wall')
            arch_fill(Ms, -10.9, 3.0, 5.6, 7.11, WT, 'Wall', y0=-WT)
        bb(-TW, TW, TY0, TY1, GF, TT, 'Wall')
        bb(-TW + WT, TW - WT, TY0 + WT, YF, GF - 0.3, GF, 'Ceil')
        for (cx_, cy_) in ((-TW, TY0), (TW, TY0)):
            bb(cx_ - 0.45, cx_ + 0.45, cy_ - 0.45, cy_ + 0.45, 0.0, TT, 'Dress')
        for (cx_, cy_) in ((-TW, TY1), (TW, TY1)):
            bb(cx_ - 0.45, cx_ + 0.45, cy_ - 0.45, cy_ + 0.45, 26.0, TT, 'Dress')
        for zc in (GF, 24.0, 33.4):
            bb(-TW - 0.3, TW + 0.3, TY0 - 0.3, TY1 + 0.3, zc, zc + 0.5, 'Dress')
        # gold coin medallion over the porch arch, the city banner pair on the tower front
        if A2:   # bank sign readable from the market: 3.8 gold ring, navy field, gold key in relief
            MZ = 16.7
            cyl((0, 0, 0), 2.25, 0.3, 'StoneD', seg=16, M=MT @ T(0, 0.0, MZ), R=Rx(-math.pi / 2))
            cyl((0, 0, 0), 1.9, 0.3, 'Gold', seg=16, M=MT @ T(0, 0.3, MZ), R=Rx(-math.pi / 2))
            cyl((0, 0, 0), 1.55, 0.12, 'Navy', seg=16, M=MT @ T(0, 0.6, MZ), R=Rx(-math.pi / 2))
            key_relief(MT, 0.0, MZ, 1.05, 0.72, 0.26)
            for s_ in (-1, 1):
                banner(MT, s_ * 2.3, 23.2, 1.6, 4.0, 0.08, sign='tower' if s_ < 0 else 'key')
        else:
            cyl((0, 0, 0), 1.7, 0.3, 'StoneD', seg=12, M=MT @ T(0, 0.0, 14.6), R=Rx(-math.pi / 2))
            cyl((0, 0, 0), 1.35, 0.25, 'Gold', seg=12, M=MT @ T(0, 0.3, 14.6), R=Rx(-math.pi / 2))
            wb(MT, -0.4, 0.4, 0.5, 0.6, 14.2, 15.0, 'StoneD')
            for s_ in (-1, 1):
                banner(MT, s_ * 2.3, 23.2, 1.6, 6.4, 0.08, sign='tower' if s_ < 0 else 'key')
        # tall blind lancets on the shaft front (lit)
        for s_ in (-1, 1):
            glass(MT, s_ * 1.3, 1.4, 25.0, 30.0, 'p', 0.02, lit=True, seg=6)
            hood(MT, s_ * 1.3, 1.4, 30.0, 'p', t=0.22, v=0.0, d=0.2, seg=6)
            wb(MT, s_ * 1.3 - 0.95, s_ * 1.3 + 0.95, -0.1, 0.3, 24.65, 25.0, 'Dress')
            if A2:
                win_frame(MT, s_ * 1.3, 1.4, 25.0, 30.0, 'p', 0.08, fw=0.16, d=0.14, seg=6)
        # clock stage: four warm dials
        CZ = 38.8
        clock(MT, 0.0, CZ, 2.5, 0.0)
        clock(frame((0, TY1, 0), (-1, 0, 0), (0, 1, 0)), 0.0, CZ, 2.5, 0.0)
        for s_ in (-1, 1):
            clock(frame((s_ * TW, TC, 0), (0, 1, 0), (s_, 0, 0)), 0.0, CZ, 2.5, 0.0)
        # gallery, corbels, bartizans
        bb(-TW - 0.8, TW + 0.8, TY0 - 0.8, TY1 + 0.8, TT, TT + 0.8, 'Dress')
        for k in range(5):
            u = -TW + 0.4 + k * (2 * TW - 0.8) / 4
            bb(u - 0.25, u + 0.25, TY0 - 0.7, TY0, TT - 1.1, TT, 'Dress')
            bb(u - 0.25, u + 0.25, TY1, TY1 + 0.7, TT - 1.1, TT, 'Dress')
            v_ = TY0 + 0.4 + k * (TY1 - TY0 - 0.8) / 4
            bb(-TW - 0.7, -TW, v_ - 0.25, v_ + 0.25, TT - 1.1, TT, 'Dress')
            bb(TW, TW + 0.7, v_ - 0.25, v_ + 0.25, TT - 1.1, TT, 'Dress')
        for (x0_, x1_, y0_, y1_) in ((-TW - 0.7, TW + 0.7, TY0 - 0.7, TY0 - 0.5), (-TW - 0.7, TW + 0.7, TY1 + 0.5, TY1 + 0.7),
                                     (-TW - 0.7, -TW - 0.5, TY0 - 0.7, TY1 + 0.7), (TW + 0.5, TW + 0.7, TY0 - 0.7, TY1 + 0.7)):
            bb(x0_, x1_, y0_, y1_, TT + 1.7, TT + 1.95, 'Dress')
        for k in range(7):
            u = -TW + k * TW / 3
            bb(u - 0.1, u + 0.1, TY0 - 0.7, TY0 - 0.5, TT + 0.8, TT + 1.7, 'Dress')
            bb(u - 0.1, u + 0.1, TY1 + 0.5, TY1 + 0.7, TT + 0.8, TT + 1.7, 'Dress')
            v_ = TY0 + k * (TY1 - TY0) / 6
            bb(-TW - 0.7, -TW - 0.5, v_ - 0.1, v_ + 0.1, TT + 0.8, TT + 1.7, 'Dress')
            bb(TW + 0.5, TW + 0.7, v_ - 0.1, v_ + 0.1, TT + 0.8, TT + 1.7, 'Dress')
    for (cx_, cy_) in ((-TW - 0.3, TY0 - 0.3), (TW + 0.3, TY0 - 0.3), (-TW - 0.3, TY1 + 0.3), (TW + 0.3, TY1 + 0.3)):
        bartizan(cx_, cy_, TT + 0.8, TT + 4.6, 0.95, 3.4)
    with part('wieza'):
        # open octagonal belfry with the lit bell, then the slate spire with a gilded crown ring and the vane
        BR = 3.2
        BZ0, BZ1 = TT + 0.8, TT + 9.0
        cyl((0, TC, BZ0), BR + 0.3, 0.4, 'StoneM', seg=8, R=Rz(math.pi / 8))
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            box((BR * math.cos(a), TC + BR * math.sin(a), (BZ0 + BZ1) / 2), (0.75, 0.75, BZ1 - BZ0), 'Wall', rz=a)
            a2 = a + 2 * math.pi / 8
            p0 = Vector((BR * math.cos(a), TC + BR * math.sin(a), BZ1 - 0.4))
            p1 = Vector((BR * math.cos(a2), TC + BR * math.sin(a2), BZ1 - 0.4))
            beam(p0, p1, 0.8, 0.9, 'Dress')
            # pointed arch head between the posts (two struts)
            mid = (p0 + p1) / 2
            beam(p0 - Vector((0, 0, 1.6)), mid - Vector((0, 0, 0.45)), 0.5, 0.35, 'Dress')
            beam(p1 - Vector((0, 0, 1.6)), mid - Vector((0, 0, 0.45)), 0.5, 0.35, 'Dress')
        cyl((0, TC, BZ0 + 2.1), 1.45, 2.3, 'Brass', seg=10, r2=0.75)
        cyl((0, TC, BZ0 + 1.9), 1.6, 0.3, 'Brass', seg=10)
        ball((0, TC, BZ0 + 4.4), 0.75, 'Brass', sc=(1, 1, 0.6), u=8, v=4)
        bb(-BR + 0.4, BR - 0.4, TC - 0.25, TC + 0.25, BZ0 + 4.7, BZ0 + 5.3, 'Wood')
        cyl((0, TC, BZ1), BR + 0.6, 0.5, 'Dress', seg=8, R=Rz(math.pi / 8))
        SP0, SPH, SPR = BZ1 + 0.5, 16.5, 3.9
        cyl((0, TC, SP0), SPR, SPH, 'Roof', seg=8, r2=0.0, R=Rz(math.pi / 8))
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            beam((SPR * math.cos(a), TC + SPR * math.sin(a), SP0), (0.05 * math.cos(a), TC + 0.05 * math.sin(a), SP0 + SPH - 0.3),
                 0.2, 0.2, 'RoofEdge')
        zr = SP0 + 5.0
        cyl((0, TC, zr), SPR * (1 - 5.0 / SPH) + 0.12, 0.45, 'Gold', seg=8, R=Rz(math.pi / 8))
        for k in range(4):   # small gold-lit lucarnes on the spire
            a = math.pi / 2 * k - math.pi / 2
            rr_ = SPR * (1 - 2.0 / SPH)
            box((rr_ * math.cos(a), TC + rr_ * math.sin(a), SP0 + 2.4), (1.1, 0.6, 1.6), 'Roof', rz=a + math.pi / 2)
            box((rr_ * math.cos(a) * 1.08, TC + rr_ * math.sin(a) * 1.08, SP0 + 2.2), (0.6, 0.12, 0.9), 'Glow', rz=a + math.pi / 2)
        ztop = SP0 + SPH
        ball((0, TC, ztop + 0.2), 0.6, 'Gold', u=8, v=5)
        cyl((0, TC, ztop + 0.7), 0.08, 3.6, 'Gold', seg=5)
        prism([(0.1, ztop + 2.6), (2.2, ztop + 2.75), (1.8, ztop + 3.2), (2.4, ztop + 3.7), (0.1, ztop + 3.6)], 0.08, 'Gold',
              T(0, TC, 0))
        ball((0, TC, ztop + 4.4), 0.22, 'Gold', u=6, v=4)
    LIGHTS.append(((0.0, (AYF + YF) / 2 - 1.0, GF - 3.0), 450.0, WARM, 'porch under the belfry'))
    lantern(0.0, (TY0 + YF) / 2 - 0.4, GF - 3.6, scale=1.2)
    LIGHTS.append(((0.0, TC, BZ0 + 2.6), 900.0, ORANGE, 'belfry bell (seen from the market)'))
    sec('A arcade, belfry')

    # ============================================================================================ A: upper floor, roof
    UW, USP = 2.4, 17.2
    U_TOP = USP + rise(UW, 'p')
    with part('dach'):
        uh = [(s_ * c - UW / 2, s_ * c + UW / 2, GF + 2.0, U_TOP) for s_ in (-1, 1) for c in (7.6, 15.0)]
        UM = 'Plas' if A2 else 'Wall'
        # A2: fixed ~55 % lit pattern (front 3/4, west 2/3, east 1/3, back 2/4); rnd still drawn to keep the stream
        LIT2 = iter([True, False, True, True, True, False, True, False, True, False, True, False, False, True])
        for (u0, u1) in ((-HX, -TW), (TW, HX)):
            wall(MA, u0, u1, -WT, 0.0, GF, UZ, uh, UM)
        for (h0, h1, z0, _) in uh:
            lt = rnd.random() < 0.7
            window(MA, (h0 + h1) / 2, z0, UW, USP, kind='p', lit=next(LIT2) if A2 else lt, wm=UM)
        sides = [-8.0, 0.0, 8.0]
        for M_ in (MW0, ME0):
            walled = (-8.0, 0.0) if A4 and M_ is ME0 else ()   # A4: walled up, the council wing stands against them
            hh = [(u - UW / 2, u + UW / 2, GF + 2.0, U_TOP) for u in sides if u not in walled]
            wall(M_, AYF + EW, YB - EW, -WT, 0.0, GF, UZ, hh, UM)
            for u in sides:
                lt = rnd.random() < 0.6
                lt = next(LIT2) if A2 else lt
                if u not in walled:
                    window(M_, u, GF + 2.0, UW, USP, kind='p', lit=lt, wm=UM)
        backs = [-13.0, -5.0, 5.0, 13.0]
        hh = [(u - UW / 2, u + UW / 2, GF + 2.0, U_TOP) for u in backs]
        wall(MB0, -HX, HX, -WT, 0.0, GF, UZ, hh, UM)
        for u in backs:
            lt = rnd.random() < 0.6
            window(MB0, u, GF + 2.0, UW, USP, kind='p', lit=next(LIT2) if A2 else lt, wm=UM)
        # cornice and string course
        for M_, u0, u1 in ((MA, -HX - 0.3, -TW), (MA, TW, HX + 0.3), (MB0, -HX - 0.3, HX + 0.3), (MW0, AYF - 0.3, YB + 0.3),
                           (ME0, AYF - 0.3, YB + 0.3)):
            wb(M_, u0, u1, -0.2, 0.45, UZ - 0.7, UZ, 'Dress')
        for M_, u0, u1 in ((MB0, -HX - 0.2, HX + 0.2), (MW0, AYF, YB + 0.2), (ME0, AYF, YB + 0.2)):
            wb(M_, u0, u1, -0.2, 0.3, GF - 0.5, GF, 'Dress')
        # city banners between the upper windows
        for s_ in (-1, 1):
            banner(MA, s_ * 11.3, UZ - 1.0, 2.2, 7.6, 0.1, sign='key' if s_ < 0 else 'coin')
        # crow-stepped end gables and the main roof
        RH = 15.0
        for s_ in (-1, 1):
            Mg = frame((s_ * HX, 0, 0), (0, 1, 0), (s_, 0, 0))
            crow_gable(Mg, 14.0, UZ, RH + 0.6, 6, WT, 'Wall')
            if A4 and s_ > 0:
                continue   # the council wing's roof runs across the east one
            # round lit window in the gable
            cyl((0, 0, 0), 1.5, 0.3, 'Dress', seg=12, M=Mg @ T(0, 0.0, UZ + 6.0), R=Rx(-math.pi / 2))
            cyl((0, 0, 0), 1.1, 0.35, 'Glow', seg=12, M=Mg @ T(0, 0.02, UZ + 6.0), R=Rx(-math.pi / 2))
            if A4:   # three spokes 120 degrees apart
                for k in range(3):
                    a = math.radians(-90 + 120 * k)
                    beam(Mg @ Vector((0, 0.42, UZ + 6.0)), Mg @ Vector((1.12 * math.cos(a), 0.42, UZ + 6.0 + 1.12 * math.sin(a))),
                         0.12, 0.17, 'Wood', up=tuple(Mg.to_3x3() @ Vector((0, 1, 0))))
                continue
            wb(Mg, -0.08, 0.08, 0.3, 0.42, UZ + 4.9, UZ + 7.1, 'Wood')
            wb(Mg, -1.1, 1.1, 0.3, 0.42, UZ + 5.92, UZ + 6.08, 'Wood')
        EY = AYF - 0.8
        for (ye, sgn) in ((EY, -1), (YB + 0.8, 1)):
            if A4 and sgn < 0:   # in three pieces round the belfry: the eave used to show through its front as a dark bar
                for xa, xb in ((-HX + 0.6, -TW + 0.3), (TW - 0.3, HX - 0.6)):
                    nrm = roof_slab((ye, UZ - 0.3), (0.0, UZ + RH), xa, xb, 0.5, 'Roof')
                yb_ = TY1 - 0.6
                roof_slab((yb_, UZ - 0.3 + (RH + 0.3) * (1 - yb_ / ye)), (0.0, UZ + RH), -TW + 0.3, TW - 0.3, 0.5, 'Roof')
            else:
                nrm = roof_slab((ye, UZ - 0.3), (0.0, UZ + RH), -HX + 0.6, HX - 0.6, 0.5, 'Roof')
            L_ = math.hypot(ye, RH + 0.3)
            n_ = int(L_ / 1.6)
            for k in range(1, n_):
                t = k / n_
                yy, zz = ye * (1 - t), UZ - 0.3 + (RH + 0.3) * t
                p = Vector((0, yy, zz)) + nrm * 0.55
                beam((-HX + 0.7, p.y, p.z), (HX - 0.7, p.y, p.z), 0.22, 0.1, 'RoofEdge', up=tuple(nrm))
            beam((-HX + 0.6, ye - 0.05 * sgn, UZ - 0.35), (HX - 0.6, ye - 0.05 * sgn, UZ - 0.35), 0.4, 0.35, 'RoofEdge')
        beam((-HX + 0.6, 0, UZ + RH + 0.55), (HX - 0.6, 0, UZ + RH + 0.55), 0.7, 0.5, 'RoofEdge')
        # front stepped wall dormers over the arcade, small dormers on the back slope, one chimney
        for s_ in (-1, 1):
            Md = MA @ T(s_ * 11.3, 0, 0)
            crow_gable(Md, 3.8, UZ, 6.2, 2, WT, 'Wall', finial=True)
            glass(Md, 0.0, 1.8, UZ + 1.0, UZ + 3.4, 'p', 0.02, lit=not (A2 and s_ < 0), seg=6)
            hood(Md, 0.0, 1.8, UZ + 3.4, 'p', t=0.25, v=0.0, d=0.2, seg=6)
            if A2:
                win_frame(Md, 0.0, 1.8, UZ + 1.0, UZ + 3.4, 'p', 0.08, fw=0.16, d=0.14, seg=6)
                wb(Md, -1.2, 1.2, -0.1, 0.35, UZ + 0.65, UZ + 1.0, 'Dress')
            prism([(-3.9, UZ - 0.2), (3.9, UZ - 0.2), (0.0, UZ + 6.2)], 9.0, 'Roof', T(s_ * 11.3, 0, 0), y0=AYF + 0.3)
            beam((s_ * 11.3, AYF + 0.3, UZ + 6.45), (s_ * 11.3, AYF + 9.3, UZ + 6.45), 0.5, 0.4, 'RoofEdge')
        for xx in (-9.0, 0.0, 9.0):
            yf_ = 8.6
            zr_ = UZ - 0.3 + (YB + 0.8 - yf_) / (YB + 0.8) * (RH + 0.3)
            bb(xx - 1.4, xx + 1.4, 4.0, yf_, zr_ - 2.5, zr_ + 0.8, 'Wall')
            bb(xx - 0.7, xx + 0.7, yf_, yf_ + 0.06, zr_ - 1.6, zr_ + 0.3, 'Glow')
            prism([(-1.8, zr_ + 0.8), (1.8, zr_ + 0.8), (0, zr_ + 2.6)], 4.9, 'Roof', T(xx, 0, 0) @ Rz(math.pi) @ T(0, 0, 0), y0=-yf_ - 0.3)
        bb(12.0, 13.8, 5.0, 6.8, 26.0, 36.5, 'StoneM')
        bb(11.8, 14.0, 4.8, 7.0, 36.5, 37.0, 'Dress')
        bb(12.4, 13.4, 5.4, 6.4, 37.0, 37.3, 'Soot')
    sec('A upper floor, roof')

    # ============================================================================================ A: treasury annex
    AX, AY1, AZ = 6.6, 19.0, 10.0
    bb(-AX, AX, 17.6, AY1, ZP, AZ, 'Wall')
    for s_ in (-1, 1):
        bb(min(s_ * 5.0, s_ * AX), max(s_ * 5.0, s_ * AX), YB, 17.6, ZP, AZ, 'Wall')
    bb(-5.0, 5.0, YB, 17.6, ZP, 0.0, 'StoneD')
    bb(-5.0, 5.0, YB, 17.6, 8.0, AZ, 'Wall')
    bb(-AX - 0.35, AX + 0.35, YB, AY1 + 0.35, AZ, AZ + 0.5, 'Dress')
    for k in range(5):   # merlons along the back edge and corner pinnacles
        u = -AX + 0.6 + k * (2 * AX - 1.2) / 4
        bb(u - 0.6, u + 0.6, AY1 - 0.6, AY1 + 0.3, AZ + 0.5, AZ + 1.8, 'Dress')
    Man = frame((0, AY1, 0), (-1, 0, 0), (0, 1, 0))
    face_blocks(Man, -AX, AX, ZP, AZ - 0.2, 8, (1.6, 2.8), ('Rust', 'StoneM', 'StoneD'), 71, v=0.12,
                holes=[(-3.6, -2.4, 3.5, 7.5), (2.4, 3.6, 3.5, 7.5), (-1.6, 1.6, 2.0, 7.0)])
    for s_ in (-1, 1):
        Mas = frame((s_ * AX, 0, 0), (0, 1, 0), (s_, 0, 0))
        face_blocks(Mas, YB, AY1, ZP, AZ - 0.2, 8, (1.6, 2.8), ('Rust', 'StoneM', 'StoneD'), 80 + s_, v=0.12)
        # barred slits on the back
        wb(Man, s_ * 3.0 - 0.75, s_ * 3.0 + 0.75, 0.0, 0.2, 3.3, 7.7, 'Dress')
        wb(Man, s_ * 3.0 - 0.4, s_ * 3.0 + 0.4, 0.2, 0.26, 3.7, 7.3, 'Glow')
        for d in (-0.2, 0.2):
            wb(Man, s_ * 3.0 + d - 0.06, s_ * 3.0 + d + 0.06, 0.26, 0.4, 3.6, 7.4, 'Iron')
    # gold key relief on the strongroom
    zk = 4.6
    for k in range(10):
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        beam(Man @ Vector((0.85 * math.cos(a0), 0.35, zk + 1.6 + 0.85 * math.sin(a0))),
             Man @ Vector((0.85 * math.cos(a1), 0.35, zk + 1.6 + 0.85 * math.sin(a1))), 0.22, 0.24, 'Gold')
    wb(Man, -0.16, 0.16, 0.2, 0.45, zk - 1.8, zk + 0.75, 'Gold')
    wb(Man, 0.16, 0.95, 0.2, 0.45, zk - 1.8, zk - 1.4, 'Gold')
    wb(Man, 0.16, 0.7, 0.2, 0.45, zk - 1.1, zk - 0.75, 'Gold')
    # vault room inside the annex
    quad_up(-5.0, 5.0, YB, 17.6, 0.02, 'TileB')
    hoard(0.0, 16.0, 7.0, 2.4, 5)
    bb(-4.8, 4.8, 17.0, 17.6, 0.0, 3.2, 'WoodD')
    bb(-4.8, 4.8, 16.9, 17.6, 1.5, 1.6, 'Wood')
    for s_ in (-1, 1):
        box((s_ * 3.6, 15.0, 0.55), (1.8, 1.1, 1.1), 'Wood', rz=0.3 * s_)
        box((s_ * 3.6, 15.0, 1.15), (1.85, 1.15, 0.2), 'Iron', rz=0.3 * s_)
    LIGHTS.append(((0.0, 15.6, 4.6), 260.0, ORANGE, 'vault room (behind the round door)'))
    vault_frame(frame((0, IYB - 0.14, 0), (1, 0, 0), (0, -1, 0)), VZ, VR)
    vault_door((VR + 0.1, IYB - 0.5, 0.0), math.radians(80))
    sec('A treasury annex, vault')

if A3:
    # ============================================================================================ A3: the council wing
    # One long wing on the east side (+X), R25: a walk-in arcade of four pointed arches on a terrace of its own (the
    # body's east side arch opens onto it), the council hall over it with a balcony for proclamations, a roof half as
    # high as the body's with three dormers and a small ridge turret at its end. It ends at y 0.9 on the ground so the
    # treasury's side door, its lantern and the barred window behind it stay as they are. Everything goes to the
    # model's own meshes except the roof (`skrzydlo_*`: not `dach_`, so it stays while the player is in the hall).
    QX0, QX1 = 18.02, 37.0            # against the body's east wall .. the east gable
    QY0, QYA, QYG, QYB = -9.0, -2.6, 0.9, 1.5   # front wall, arcade's back wall, ground back wall, upper back wall
    QG, QU, QH = 12.0, 20.0, 7.5      # floor of the council hall, top of its walls, roof height
    QT = -12.5                        # front edge of the wing's terrace
    QC = (QY0 + QYB) / 2
    QM = 27.75                        # middle of the wing's front
    QXA = [21.24, 25.58, 29.92, 34.26]   # the arches
    QP = [23.41, 27.75, 32.09]           # the piers between them
    QAW, QAS = 3.4, 6.0
    MQ = frame((0, QY0, 0), (1, 0, 0), (0, -1, 0))
    MQE = frame((QX1, 0, 0), (0, 1, 0), (1, 0, 0))
    MQG = frame((0, QYG, 0), (-1, 0, 0), (0, 1, 0))
    MQB = frame((0, QYB, 0), (-1, 0, 0), (0, 1, 0))
    MQA = frame((0, QYA, 0), (1, 0, 0), (0, -1, 0))
    MQW = frame((QX0, 0, 0), (0, 1, 0), (1, 0, 0))
    mat('RoofW', '#343B47', 'skrzydlo_pokrycie__Slate', 0.86)
    mat('RoofEW', '#252A33', 'skrzydlo_listwy__Slate', 0.9)
    QUM = 'Plas' if A4 else 'Wall'       # A4: the council hall's walls plastered like the body's upper floor

    def lancet(M, u, z0, w, spring, lit=True, hollow=True, wm='Wall', hd=True):
        """Tall window of the council hall: frame with one mullion forking into the arch (no transom: no cross)."""
        v = -0.49 if hollow else 0.08
        if hollow:
            arch_fill(M, u, w, spring, spring + rise(w, 'p') + 0.01, WT, wm, y0=-WT, kind='p', seg=6)
        prism([(u - w / 2, z0), (u + w / 2, z0)] + arch_curve(u, w, spring, 'p', 6), 0.06, 'Glow' if lit else 'Pane', M, y0=v - 0.06)
        fw, d = 0.18, 0.18
        arch_band(M, u, w - 2 * fw, w + 0.04, spring, 'p', v, d, 'Wood', 6)
        for s_ in (-1, 1):
            wb(M, u + s_ * (w / 2 - fw), u + s_ * w / 2, v, v + d, z0, spring + 0.01, 'Wood')
        wb(M, u - w / 2 + fw, u + w / 2 - fw, v, v + d, z0, z0 + fw, 'Wood')
        zf = spring - 0.25
        wb(M, u - 0.1, u + 0.1, v, v + d, z0 + fw, zf, 'Wood')
        for s_ in (-1, 1):
            beam(M @ Vector((u, v + d / 2, zf - 0.05)), M @ Vector((u + s_ * w * 0.3, v + d / 2, spring + rise(w, 'p') * 0.52)),
                 0.18, 0.16, 'Wood', up=tuple(M.to_3x3() @ Vector((0, 1, 0))))
        wb(M, u - w / 2 - 0.3, u + w / 2 + 0.3, -0.1, 0.35, z0 - 0.35, z0, 'Dress')
        if hd:
            hood(M, u, w, spring, 'p', t=0.26, v=0.0, d=0.22, seg=6)

    def balusters(p0, p1, z0, h, n, m='Dress', posts=True):
        """Stone parapet between two points: end posts, slim balusters, a rail."""
        a, b = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
        ang = math.atan2(b.y - a.y, b.x - a.x)
        L = (b - a).length
        M = T(a.x, a.y, 0) @ Rz(ang)
        wb(M, 0, L, -0.22, 0.22, z0, z0 + 0.25, m)
        wb(M, 0, L, -0.27, 0.27, z0 + h - 0.3, z0 + h, m)
        for k in range(n):
            cyl(((k + 0.5) * L / n, 0, z0 + 0.25), 0.2, h - 0.55, 'StoneL', seg=4, M=M)
        if posts:
            for u in (0, L):
                wb(M, u - 0.36, u + 0.36, -0.36, 0.36, z0, z0 + h + 0.2, 'StoneL')
                cyl((u, 0, z0 + h + 0.2), 0.42, 0.45, m, seg=4, r2=0.0, M=M, R=Rz(math.pi / 4))

    # ---- terrace and its stair
    bb(18.81, 37.7, QT, QYB, ZP - 0.3, -0.3, 'StoneD')
    bb(18.81, 37.9, QT - 0.2, QYB + 0.2, -0.3, 0.0, 'StoneL')
    SX0, SX1 = 24.3, 31.2
    MQF = frame((0, QT, 0), (1, 0, 0), (0, -1, 0))
    MQP = frame((37.7, 0, 0), (0, 1, 0), (1, 0, 0))
    MQK = frame((0, QYB, 0), (-1, 0, 0), (0, 1, 0))
    for k, (M_, u0, u1) in enumerate(((MQF, 18.9, SX0 - 1.0), (MQF, SX1 + 1.0, 37.7), (MQP, QT, QYB), (MQK, -37.7, -18.9))):
        face_blocks(M_, u0, u1, ZP - 0.1, -0.35, 2, (1.8, 3.0), ('StoneM', 'Rust', 'StoneD'), 330 + k, v=0.1)
    stairs(SX0, SX1, QT, -1, NST, 0.0, STEP_H, STEP_D)
    QF = QT - NST * STEP_D
    for s_, x0 in ((-1, SX0), (1, SX1)):
        M_ = T(x0 + s_ * 0.55, 0, 0) @ Rz(math.pi / 2)
        prism([(QT + 0.2, ZP - 0.2), (QT + 0.2, 0.75), (QF, ZP + 0.9), (QF - 0.3, ZP + 0.9), (QF - 0.3, ZP - 0.2)], 1.1,
              'StoneM', M_)
        prism([(QT + 0.2, 0.75), (QT + 0.2, 1.05), (QF, ZP + 1.2), (QF, ZP + 0.9)], 1.35, 'StoneL', M_)
        bb(x0 + s_ * 0.55 - 0.65, x0 + s_ * 0.55 + 0.65, QF - 1.0, QF + 0.3, ZP - 0.2, ZP + 1.7, 'StoneL')
        cyl((x0 + s_ * 0.55, QF - 0.35, ZP + 1.7), 0.8, 0.3, 'Dress', seg=8)
        ball((x0 + s_ * 0.55, QF - 0.35, ZP + 2.5), 0.62, 'StoneL', u=8, v=5)
    balusters((20.4, QT + 0.35), (SX0 - 0.55, QT + 0.35), 0.0, 2.5, 4)
    balusters((SX1 + 0.55, QT + 0.35), (37.35, QT + 0.35), 0.0, 2.5, 7)
    balusters((37.35, QT + 0.75), (37.35, QY0 - 0.4), 0.0, 2.5, 4, posts=False)

    # ---- arcade: front with four arches, an open arch on the east side, the closed ground floor behind
    qh = [(c - QAW / 2, c + QAW / 2, 0.0, QAS + rise(QAW, 'p')) for c in QXA]
    wall(MQ, QX0, QX1, -WT, 0.0, 0.0, QG, qh, 'Wall')
    for c in QXA:
        arch_fill(MQ, c, QAW, QAS, QAS + rise(QAW, 'p') + 0.01, WT, 'Wall', y0=-WT, kind='p')
        ring_stones(MQ, c, QAW, QAS, 0.45, WT + 0.14, -WT, kind='p', n=7, mats=('Dress', 'StoneL'), keyx=0.3)
        lantern(c, (QY0 + QYA) / 2 + 0.3, 8.3, scale=0.9)
        bb(c - 0.045, c + 0.045, (QY0 + QYA) / 2 + 0.255, (QY0 + QYA) / 2 + 0.345, 10.2, 11.75, 'Metal')
    for uc, hw_ in ((18.85, 0.62), (QP[0], 0.62), (QP[1], 0.62), (QP[2], 0.62), (36.55, 0.6)):
        wb(MQ, uc - hw_, uc + hw_, -0.1, 0.28, 0.0, 1.1, 'StoneM')
        wb(MQ, uc - hw_ + 0.06, uc + hw_ - 0.06, -0.1, 0.2, 1.1, 1.4, 'StoneL')
        wb(MQ, uc - 0.52, uc + 0.52, -0.1, 0.18, QAS - 0.45, QAS, 'Dress')   # impost
    for k, uc in enumerate(QP + [36.55]):   # coursed faces on the piers
        face_blocks(MQ, uc - 0.44, uc + 0.44, 1.45, QAS - 0.5, 4, (0.9, 0.9), ('StoneL', 'Dress'), 340 + k, v=0.05)
    qe = [(-6.8, -3.6, 0.0, QAS + rise(3.2, 'p'))]
    wall(MQE, QY0 + WT, QYA, -WT, 0.0, 0.0, QG, qe, 'Wall')
    arch_fill(MQE, -5.2, 3.2, QAS, QAS + rise(3.2, 'p') + 0.01, WT, 'Wall', y0=-WT, kind='p')
    ring_stones(MQE, -5.2, 3.2, QAS, 0.45, WT + 0.14, -WT, kind='p', n=7, mats=('Dress', 'StoneL'), keyx=0.3)
    wb(MQE, -6.8, -3.6, -0.85, -0.35, 0.0, 2.3, 'StoneM')
    wb(MQE, -6.85, -3.55, -1.0, -0.2, 2.3, 2.6, 'Dress')
    bb(QX0, QX1, QYA, QYG, 0.0, QG, 'Wall')                       # the closed rooms behind the arcade
    bb(QX0, QX0 + 0.6, QY0 + WT, QYA, 0.0, QG, 'Wall')            # its west end, over the body's barred window
    bb(QX0 + 0.6, QX1 - WT, QY0 + WT, QYA, QG - 0.3, QG, 'Ceil')
    for x in QP:
        bb(x - 0.3, x + 0.3, QY0 + WT, QYA, QG - 0.85, QG - 0.3, 'Wood')
    for i in range(7):                                            # chequer of the arcade floor
        for j in range(2):
            xa, ya = 18.7 + i * 2.44, -7.75 + j * 2.56
            quad_up(xa, xa + 2.4, ya, ya + 2.52, 0.02, 'TileA' if (i + j) % 2 else 'TileB')
    # closed doors: the council's double door (second arch), a clerk's door (fourth arch)
    for cx, w, spr in ((QXA[1], 2.9, 5.0), (QXA[3], 2.2, 4.8)):
        prism([(cx - w / 2, 0.0), (cx + w / 2, 0.0)] + arch_curve(cx, w, spr, 'r', 8), 0.18, 'Door', MQA, y0=0.0)
        ring_stones(MQA, cx, w, spr, 0.5, 0.34, 0.0, n=7, mats=('Dress', 'StoneL'), keyx=0.3)
        for s_ in (-1, 1):
            wb(MQA, cx + s_ * (w / 2 + 0.25) - 0.25, cx + s_ * (w / 2 + 0.25) + 0.25, 0.0, 0.34, 0.0, spr, 'Dress')
        for zz in (1.0, 2.9, 4.7):
            wb(MQA, cx - w / 2 + 0.06, cx + w / 2 - 0.06, 0.18, 0.25, zz, zz + 0.26, 'Iron')
        if w > 2.5:
            wb(MQA, cx - 0.05, cx + 0.05, 0.18, 0.21, 0.0, spr + w / 2 - 0.1, 'WoodD')
        for s_ in ((-1, 1) if w > 2.5 else (1,)):
            cyl((0, 0, 0), 0.17, 0.16, 'Gold', seg=6, M=MQA @ T(cx + s_ * 0.38, 0.2, 2.4), R=Rx(-math.pi / 2))
    # the notice board (third arch): edicts under a little shingled hood; benches in the first bay and on the west wall
    nb = QXA[2]
    wb(MQA, nb - 1.7, nb + 1.7, 0.0, 0.16, 2.3, 5.9, 'Panel')
    for (u0, u1, z0, z1) in ((-1.85, 1.85, 2.15, 2.4), (-1.85, 1.85, 5.8, 6.05), (-1.85, -1.6, 2.15, 6.05), (1.6, 1.85, 2.15, 6.05)):
        wb(MQA, nb + u0, nb + u1, 0.0, 0.3, z0, z1, 'Wood')
    prism([(-2.1, 6.05), (2.1, 6.05), (1.8, 6.6), (-1.8, 6.6)], 0.7, 'Wood', MQA @ T(nb, 0, 0), y0=0.0)
    for (u, z, w, h, tl) in ((-1.0, 4.75, 0.8, 1.1, 0.05), (0.05, 4.6, 1.0, 1.4, -0.04), (1.05, 4.85, 0.7, 0.9, 0.08),
                             (-0.95, 3.3, 0.9, 1.0, -0.07), (0.25, 3.2, 0.7, 0.9, 0.06), (1.1, 3.45, 0.75, 1.2, -0.03)):
        box((nb + u, 0.19, z), (w, 0.05, h), 'Paper', MQA, R=Ry(tl))
        cyl((0, 0, 0), 0.09, 0.05, 'Ox', seg=6, M=MQA @ T(nb + u, 0.21, z - h * 0.32), R=Rx(-math.pi / 2))
    for (x0, x1, y0, y1) in ((19.6, 22.9, QYA - 1.15, QYA - 0.05), (QX0 + 0.65, QX0 + 1.7, -7.4, -4.2)):
        bb(x0, x1, y0, y1, 1.35, 1.6, 'Wood')
        if x1 - x0 > 2:
            for x in (x0 + 0.4, x1 - 0.4):
                bb(x - 0.18, x + 0.18, y0 + 0.15, y1 - 0.1, 0.0, 1.35, 'WoodD')
        else:
            for y in (y0 + 0.4, y1 - 0.4):
                bb(x0 + 0.1, x1 - 0.15, y - 0.18, y + 0.18, 0.0, 1.35, 'WoodD')
    for x in (QP[0], QP[2]):
        LIGHTS.append(((x, -5.0, 8.2), 380.0, WARM, 'council wing, under the arches'))
    sec('A3 wing: terrace, arcade')

    # ---- council hall over the arcade
    QO = [(21.0, 2.1, 13.8, 17.0, True), (24.55, 1.7, 13.8, 16.9, True), (30.95, 1.7, 13.8, 16.9, True), (34.5, 2.1, 13.8, 17.0, False)]
    BD = (2.5, 12.1, 16.6)          # the balcony's door: width, sill, spring
    fh = [(c - w / 2, c + w / 2, z0, sp + rise(w, 'p')) for (c, w, z0, sp, _) in QO] + \
         [(QM - BD[0] / 2, QM + BD[0] / 2, BD[1], BD[2] + rise(BD[0], 'p'))]
    wall(MQ, QX0, QX1, -WT, 0.0, QG, QU, fh, QUM)
    for (c, w, z0, sp, lt) in QO:
        lancet(MQ, c, z0, w, sp, lit=lt, wm=QUM)
    lancet(MQ, QM, BD[1], BD[0], BD[2], wm=QUM)
    wb(MQ, QM - 1.05, QM + 1.05, -0.5, -0.24, BD[1], 13.5, 'Door')   # the balcony door's solid lower panel
    qs = [(-6.3, True), (-1.2, True)]
    wall(MQE, QY0 + WT, QYB - WT, -WT, 0.0, QG, QU, [(u - 1.0, u + 1.0, 13.8, 17.0 + rise(2.0, 'p')) for u, _ in qs], QUM)
    for u, lt in qs:
        lancet(MQE, u, 13.8, 2.0, 17.0, lit=lt, wm=QUM)
    qb = [(21.6, True), (27.5, False), (33.4, True)]
    wall(MQB, -QX1, -QX0, -WT, 0.0, QG, QU, [(-x - 1.0, -x + 1.0, 13.8, 17.0 + rise(2.0, 'p')) for x, _ in qb], QUM)
    for x, lt in qb:
        lancet(MQB, -x, 13.8, 2.0, 17.0, lit=lt, wm=QUM)
    bb(QX0, QX0 + 0.6, QY0 + WT, QYB - WT, QG, QU, 'Wall')       # closed towards the body (seen while `dach_` is hidden)
    prism([(QY0, QU), (QYB, QU), (QC, QU + QH - 0.35)], 0.6, 'Wall', MQW, y0=0.0)
    # string course, cornice with corbels, quoins
    for M_, u0, u1 in ((MQ, QX0, QX1 + 0.3), (MQE, QY0 + 0.21, QYG - 0.21)):
        wb(M_, u0, u1, -0.2, 0.3, QG - 0.45, QG, 'Dress')
    bb(QX0, QX1 + 0.3, QYG - 0.2, QYB + 0.28, QG - 0.45, QG, 'Dress')
    for M_, u0, u1 in ((MQ, QX0, QX1 + 0.4), (MQE, QY0 + 0.21, QYB - 0.21), (MQB, -QX1 - 0.4, -QX0)):
        wb(M_, u0, u1, -0.2, 0.4, QU - 0.55, QU, 'Dress')
    for k in range(13):
        x = QX0 + 0.8 + k * 1.44
        bb(x - 0.2, x + 0.2, QY0 - 0.32, QY0, QU - 1.0, QU - 0.55, 'Dress')
        if k % 2 == 0:
            bb(x - 0.25, x + 0.25, QYG, QYB + 0.15, QG - 1.2, QG - 0.5, 'Dress')
    for (cy_, sy_, z0) in ((QY0, -1, 1.45), (QYB, 1, QG)):
        for k in range(int((QU - 0.6 - z0) / 1.3)):
            za, zb = z0 + k * 1.3 + 0.03, z0 + (k + 1) * 1.3 - 0.03
            if za < QG - 0.02 < zb + 0.4 and sy_ < 0:
                continue
            lx, ly = (0.85, 0.5) if (k % 2 == 0) == (za < QG) else (0.5, 0.85)
            if za > QG:
                lx, ly = (1.3, 0.7) if k % 2 == 0 else (0.7, 1.3)
            bb(QX1 - lx, QX1 + 0.12, min(cy_ + sy_ * 0.12, cy_ - sy_ * ly), max(cy_ + sy_ * 0.12, cy_ - sy_ * ly), za, zb, 'StoneL')
    # ashlar band and barred windows on the closed ground floor (back, east)
    face_blocks(MQG, -QX1, -QX0 - 0.5, 0.0, 2.55, 3, (1.4, 2.4), ('StoneL', 'StoneL', 'Dress'), 351, v=0.1)
    face_blocks(MQE, QYA, QYG, 0.0, 2.55, 3, (1.4, 2.4), ('StoneL', 'StoneL', 'Dress'), 352, v=0.1)
    wb(MQG, -QX1, -QX0 - 0.5, -0.1, 0.22, 2.55, 2.85, 'StoneL')
    wb(MQE, QYA, QYG, -0.1, 0.22, 2.55, 2.85, 'StoneL')
    for x in (23.0, 28.0, 33.0):
        wb(MQG, -x - 0.95, -x + 0.95, 0.0, 0.2, 4.2, 8.0, 'Dress')
        wb(MQG, -x - 0.6, -x + 0.6, 0.2, 0.26, 4.6, 7.6, 'Glow' if x != 28.0 else 'Pane')
        for d in (-0.3, 0.0, 0.3):
            wb(MQG, -x + d - 0.06, -x + d + 0.06, 0.26, 0.4, 4.5, 7.7, 'Iron')

    # ---- balcony for proclamations over the two middle arches
    BX0, BX1, BY = 22.75, 32.75, -11.95
    bb(BX0, BX1, BY, QY0, 11.6, 12.1, 'Dress')
    bb(BX0 + 0.2, BX1 - 0.2, BY + 0.2, QY0, 11.3, 11.6, 'StoneL')
    for x in QP:
        Mc = T(x, 0, 0) @ Rz(math.pi / 2)
        prism([(QY0, 9.2), (QY0 - 0.5, 9.6), (QY0 - 0.9, 10.3), (QY0 - 1.7, 10.6), (QY0 - 2.5, 11.3), (QY0, 11.3)], 0.8, 'StoneL', Mc)
    balusters((BX0 + 0.35, BY + 0.35), (BX1 - 0.35, BY + 0.35), 12.1, 2.5, 12)
    for x in (BX0 + 0.35, BX1 - 0.35):
        balusters((x, BY + 0.7), (x, QY0), 12.1, 2.5, 3, posts=False)
    MQV = frame((0, BY + 0.05, 0), (1, 0, 0), (0, -1, 0))
    wb(MQV, BX0 + 0.8, BX1 - 0.8, 0.1, 0.36, 14.85, 15.08, 'Gold')
    for u, w, h, m in ((QM, 2.7, 4.6, 'Ox'), (QM - 3.15, 1.9, 3.7, 'Navy'), (QM + 3.15, 1.9, 3.7, 'Navy')):
        zb = 14.85 - h
        prism([(u - w / 2, 14.85), (u - w / 2, zb), (u, zb + 0.9), (u + w / 2, zb), (u + w / 2, 14.85)], 0.1, m, MQV, y0=0.12)
        for s_ in (-1, 1):      # gold hem along the swallow tail and the sides
            ue = u + s_ * w / 2
            prism([(ue, zb), (u + s_ * 0.005, zb + 0.9), (u + s_ * 0.005, zb + 1.12), (ue - s_ * 0.16, zb + 0.35)], 0.05, 'Gold', MQV, y0=0.22)
            wb(MQV, ue - s_ * 0.16, ue, 0.22, 0.27, zb + 0.2, 14.85, 'Gold')
        if m == 'Navy':         # the bank's key, bow up
            key_relief(MQV @ T(u - 0.12, 0, 13.35) @ Ry(math.pi / 2), 0.0, 0.0, 0.85, 0.22, 0.07)
        else:                   # the city's tower
            for hw_, z0, z1 in ((0.62, 11.9, 12.25), (0.46, 12.25, 13.3), (0.64, 13.3, 13.6)):
                wb(MQV, u - hw_, u + hw_, 0.22, 0.3, z0, z1, 'Gold')
            for k in (-1, 0, 1):
                wb(MQV, u + k * 0.49 - 0.15, u + k * 0.49 + 0.15, 0.22, 0.3, 13.6, 13.9, 'Gold')
            prism([(u - 0.18, 12.2), (u + 0.18, 12.2), (u + 0.18, 12.7), (u, 12.95), (u - 0.18, 12.7)], 0.03, 'Ox', MQV, y0=0.3)
    # the herald's desk on the rail, an edict on it
    box((QM, BY + 0.75, 15.05), (1.7, 1.1, 0.14), 'Wood', R=Rx(math.radians(-22)))
    box((QM, BY + 0.74, 15.15), (1.1, 0.85, 0.05), 'Paper', R=Rx(math.radians(-22)))
    for s_ in (() if A4 else (-1, 1)):                            # flagpoles (A4: none) at the balcony's corners
        fx = QM + s_ * (QM - BX0 - 0.35)
        cyl((fx, BY + 0.35, 14.6), 0.13, 7.2, 'Metal', seg=6)
        ball((fx, BY + 0.35, 21.95), 0.26, 'Gold', u=6, v=4)

        def flagQ(u, v, fx=fx, s_=s_):
            droop = 0.9 * u * u
            tail = 0.65 * max(0.0, (u - 0.75) / 0.25) * (1 - 2 * abs(v - 0.5))
            return Vector((fx + s_ * (0.15 + u * 3.1 - tail), BY + 0.35 + 0.35 * math.sin(u * 4.2 + v) * u, 21.5 - v * 2.1 - droop))
        sheet(flagQ, 4, 2, 0.07, 'Navy' if s_ < 0 else 'Ox')
        for vv in (0.0, 0.88):
            sheet(lambda u, v, vv=vv, fx=fx, s_=s_: Vector((fx + s_ * (0.15 + u * 3.05), BY + 0.31 + 0.35 * math.sin(u * 4.2 + vv) * u,
                                                            21.5 - (vv + v * 0.12) * 2.1 - 0.9 * u * u)), 4, 1, 0.15, 'Gold')
    sec('A3 wing: council hall, balcony')

    # ---- roof: half the body's height, stepped east gable, three dormers, the ridge turret
    crow_gable(MQE @ T(QC, 0, 0), (QYB - QY0) / 2, QU, QH + 0.4, 4, 1.0, 'Wall', finial=False)
    cyl((0, 0, 0), 1.15, 0.28, 'Dress', seg=10, M=MQE @ T(QC, 0.0, QU + 3.2), R=Rx(-math.pi / 2))
    cyl((0, 0, 0), 0.8, 0.33, 'Glow', seg=10, M=MQE @ T(QC, 0.02, QU + 3.2), R=Rx(-math.pi / 2))
    ball((0, 0, 0), 0.5, 'Gold', u=8, v=5, M=MQE @ T(QC, -0.5, QU + QH + 2.55))
    RX0, RX1 = QX0 + 0.1, QX1 - 0.9
    for ye in (QY0 - 0.75, QYB + 0.75):
        sgn = -1 if ye < QC else 1
        nrm = roof_slab((ye, QU - 0.25), (QC, QU + QH), RX0, RX1, 0.45, 'RoofW')
        for k in range(1, 6):
            t = k / 6
            p = Vector((0, ye + (QC - ye) * t, QU - 0.25 + (QH + 0.25) * t)) + nrm * 0.5
            beam((RX0 + 0.1, p.y, p.z), (RX1 - 0.1, p.y, p.z), 0.2, 0.1, 'RoofEW', up=tuple(nrm))
        beam((RX0, ye - 0.05 * sgn, QU - 0.3), (RX1, ye - 0.05 * sgn, QU - 0.3), 0.36, 0.32, 'RoofEW')
    beam((RX0, QC, QU + QH + 0.5), (RX1, QC, QU + QH + 0.5), 0.6, 0.45, 'RoofEW')
    # middle: a stepped wall dormer over the balcony; two slate dormers beside it
    crow_gable(MQ @ T(QM, 0, 0), 2.7, QU, 4.4, 2, 1.0, 'Wall')
    lancet(MQ, QM, QU + 0.9, 1.5, QU + 2.7, hollow=False)
    prism([(-2.75, QU - 0.2), (2.75, QU - 0.2), (0.0, QU + 4.4)], 4.6, 'RoofW', T(QM, 0, 0), y0=QY0 + 0.25)
    beam((QM, QY0 + 0.3, QU + 4.55), (QM, QY0 + 4.8, QU + 4.55), 0.4, 0.35, 'RoofEW')
    for x, lt in ((21.4, True), (34.0, True)):
        yf = -8.95
        bb(x - 1.25, x + 1.25, yf, -5.2, QU + 0.6, QU + 3.7, 'Wall')
        Md = frame((0, yf, 0), (1, 0, 0), (0, -1, 0))
        prism([(x - 0.6, QU + 1.7), (x + 0.6, QU + 1.7)] + arch_curve(x, 1.2, QU + 2.7, 'p', 6), 0.06, 'Glow' if lt else 'Pane', Md, y0=0.02)
        arch_band(Md, x, 1.2, 1.6, QU + 2.7, 'p', 0.0, 0.16, 'Wood', 6)
        for s_ in (-1, 1):
            wb(Md, x + s_ * 0.7 - 0.1, x + s_ * 0.7 + 0.1, 0.0, 0.16, QU + 1.6, QU + 2.7, 'Wood')
        wb(Md, x - 1.0, x + 1.0, -0.1, 0.28, QU + 1.4, QU + 1.7, 'Dress')
        for s_ in (-1, 1):      # two slabs of slate: the dormer's front gable shows its wall
            a, b = Vector((x + s_ * 1.75, 0, QU + 3.2)), Vector((x + s_ * 0.005, 0, QU + 5.5))
            M_ = T(0, yf - 0.35, 0)
            prism([(a.x, a.z), (b.x, b.z), (b.x, b.z + 0.38), (a.x + s_ * 0.1, a.z + 0.3)], 4.2, 'RoofW', M_, y0=0.0)
        prism([(x - 1.25, QU + 3.7), (x + 1.25, QU + 3.7), (x, QU + 5.35)], 3.4, 'Wall', T(0, yf, 0), y0=0.0)
        beam((x, yf - 0.4, QU + 5.8), (x, yf + 3.6, QU + 5.8), 0.34, 0.26, 'RoofEW')
    # ridge turret near the east end: slate foot, an open lit lantern with a small bell, a spire
    VX, VZ0 = 33.0, QU + QH - 0.6
    box((VX, QC, VZ0 + 0.95), (2.7, 2.7, 1.9), 'RoofW')
    cyl((VX, QC, VZ0 + 1.9), 1.95, 0.35, 'Dress', seg=8, R=Rz(math.pi / 8))
    for k in range(8):
        a = math.pi / 4 * k + math.pi / 8
        box((VX + 1.35 * math.cos(a), QC + 1.35 * math.sin(a), VZ0 + 3.4), (0.3, 0.3, 2.4), 'Wood', rz=a)
    cyl((VX, QC, VZ0 + 2.25), 0.5, 0.7, 'Flame', seg=6)
    cyl((VX, QC, VZ0 + 3.2), 0.72, 1.0, 'Brass', seg=8, r2=0.35)
    cyl((VX, QC, VZ0 + 4.2), 0.1, 0.4, 'Metal', seg=5)
    cyl((VX, QC, VZ0 + 4.55), 1.75, 0.3, 'Dress', seg=8, R=Rz(math.pi / 8))
    cyl((VX, QC, VZ0 + 4.85), 2.0, 1.0, 'RoofW', seg=8, r2=1.05, R=Rz(math.pi / 8))
    cyl((VX, QC, VZ0 + 5.84), 1.06, 4.0, 'RoofW', seg=8, r2=0.0, R=Rz(math.pi / 8))
    ball((VX, QC, VZ0 + 10.0), 0.34, 'Gold', u=6, v=4)
    # chimney on the back slope
    bb(20.2, 21.6, -1.6, -0.3, 23.0, 29.2, 'StoneM')
    bb(20.0, 21.8, -1.8, -0.1, 29.2, 29.6, 'Dress')
    sec('A3 wing: roof')


if not A:
    # ============================================================================================ B: gatehouse
    TW = 7.0
    GY0 = -15.5
    GT = 27.0
    MG = frame((0, GY0, 0), (1, 0, 0), (0, -1, 0))
    G_SP, G_W = 7.5, 7.0
    with part('wieza'):
        wall(MG, -TW, TW, -1.6, 0.0, 0.0, 13.0, [(-G_W / 2, G_W / 2, 0.0, G_SP + G_W / 2)], 'Wall')
        arch_fill(MG, 0.0, G_W, G_SP, G_SP + G_W / 2 + 0.01, 1.6, 'Wall', y0=-1.6)
        ring_stones(MG, 0.0, G_W, G_SP, 1.4, 2.0, -1.6, n=11, mats=('Dress', 'StoneM'), keyx=0.6)
        for s_ in (-1, 1):
            Ms = frame((s_ * TW, 0, 0), (0, 1, 0), (s_, 0, 0))
            wall(Ms, GY0, YF, -1.6, 0.0, 0.0, 13.0, [(-12.4, -9.6, 0.0, 5.0 + 1.4)], 'Wall')
            arch_fill(Ms, -11.0, 2.8, 5.0, 6.41, 1.6, 'Wall', y0=-1.6)
        bb(-TW, TW, GY0, YF, 13.0, GT, 'Wall')
        bb(-TW + 1.6, TW - 1.6, GY0 + 1.6, YF, 12.4, 13.0, 'StoneD')
        # rusticated front, battered foot
        face_blocks(MG, -TW, TW, 0.0, GT - 1.2, 19, (1.6, 3.0), ('Rust', 'StoneM', 'WallD'), 91, v=0.12,
                    holes=[(-G_W / 2 - 1.5, G_W / 2 + 1.5, 0.0, G_SP + G_W / 2 + 1.9), (-3.4, 3.4, 13.8, 20.2),
                           (-4.0, 4.0, 21.0, 25.0)])
        wb(MG, -TW - 0.4, TW + 0.4, -0.2, 0.7, 0.0, 1.8, 'StoneD')
        for s_ in (-1, 1):
            Ms = frame((s_ * TW, 0, 0), (0, 1, 0), (s_, 0, 0))
            face_blocks(Ms, GY0, YF, 13.0, GT - 1.2, 10, (1.6, 3.0), ('Rust', 'StoneM', 'WallD'), 95 + s_, v=0.12)
        # raised portcullis in the arch head
        r_ = G_W / 2
        for k in range(9):
            u = -3.0 + k * 0.75
            top = G_SP + math.sqrt(max(0.0, r_ * r_ - u * u)) - 0.05
            if top < 9.5:
                continue
            wb(MG, u - 0.09, u + 0.09, -1.0, -0.8, 9.5, top, 'Iron')
            cyl((0, 0, 0), 0.14, 0.5, 'Iron', seg=4, r2=0.0, M=MG @ T(u, -0.9, 9.5), R=Rx(math.pi))
        for zz in (9.9, 10.5):
            hw_ = math.sqrt(max(0.0, r_ * r_ - (zz - G_SP) ** 2)) - 0.05
            wb(MG, -hw_, hw_, -1.0, -0.8, zz - 0.09, zz + 0.09, 'Iron')
        # golden coin medallion with the key
        cyl((0, 0, 0), 3.2, 0.4, 'StoneD', seg=16, M=MG @ T(0, 0.0, 17.0), R=Rx(-math.pi / 2))
        cyl((0, 0, 0), 2.7, 0.35, 'Gold', seg=16, M=MG @ T(0, 0.4, 17.0), R=Rx(-math.pi / 2))
        for k in range(16):
            a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
            beam(MG @ Vector((2.35 * math.cos(a0), 0.85, 17.0 + 2.35 * math.sin(a0))),
                 MG @ Vector((2.35 * math.cos(a1), 0.85, 17.0 + 2.35 * math.sin(a1))), 0.16, 0.12, 'Brass')
        for k in range(8):
            a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
            beam(MG @ Vector((-1.0 + 0.55 * math.cos(a0), 0.85, 17.0 + 0.55 * math.sin(a0))),
                 MG @ Vector((-1.0 + 0.55 * math.cos(a1), 0.85, 17.0 + 0.55 * math.sin(a1))), 0.2, 0.22, 'Brass')
        wb(MG, -0.45, 1.6, 0.75, 0.95, 16.85, 17.15, 'Brass')
        wb(MG, 1.05, 1.25, 0.75, 0.95, 16.3, 16.85, 'Brass')
        wb(MG, 1.4, 1.6, 0.75, 0.95, 16.4, 16.85, 'Brass')
        # three lit slits, corbel table, crenellation, corner turrets
        for u in (-2.4, 0.0, 2.4):
            wb(MG, u - 0.75, u + 0.75, 0.0, 0.2, 21.3, 24.9, 'Dress')
            wb(MG, u - 0.35, u + 0.35, 0.2, 0.26, 21.7, 24.5, 'Glow')
        for k in range(8):
            u = -TW + 0.5 + k * (2 * TW - 1.0) / 7
            wb(MG, u - 0.3, u + 0.3, 0.0, 0.8, GT - 1.4, GT, 'Dress')
        bb(-TW - 0.8, TW + 0.8, GY0 - 0.8, YF, GT, GT + 1.0, 'Dress')
        for k in range(5):
            u = -TW + 0.2 + k * (2 * TW - 0.4) / 4
            bb(u - 0.75, u + 0.75, GY0 - 0.8, GY0 + 0.2, GT + 1.0, GT + 2.6, 'Wall')
        for s_ in (-1, 1):
            for k in range(3):
                v_ = GY0 + 1.2 + k * 2.6
                bb(s_ * (TW + 0.8) - 0.5, s_ * (TW + 0.8) + 0.5, v_ - 0.6, v_ + 0.6, GT + 1.0, GT + 2.6, 'Wall')
            cx_, cy_ = s_ * (TW - 0.3), GY0 + 0.3
            bb(cx_ - 1.1, cx_ + 1.1, cy_ - 1.1, cy_ + 1.1, GT + 1.0, GT + 5.0, 'Wall')
            bb(cx_ - 1.3, cx_ + 1.3, cy_ - 1.3, cy_ + 1.3, GT + 5.0, GT + 5.4, 'Dress')
            cyl((cx_, cy_, GT + 5.4), 1.6, 3.6, 'Roof', seg=4, r2=0.0, R=Rz(math.pi / 4))
            ball((cx_, cy_, GT + 9.2), 0.32, 'Gold', u=6, v=4)
        bb(-TW + 1.2, TW - 1.2, GY0 + 1.2, YF, GT + 1.0, GT + 1.1, 'StoneD')
    LIGHTS.append(((0.0, (GY0 + YF) / 2, 10.2), 450.0, WARM, 'gate passage'))
    lantern(0.0, (GY0 + YF) / 2, 8.4, scale=1.2)
    sec('B gatehouse')

    # ============================================================================================ B: loggia, balcony
    LT = 10.0
    MA = frame((0, -14.0, 0), (1, 0, 0), (0, -1, 0))
    LW, LSP = 3.2, 6.0
    lh = []
    for s_ in (-1, 1):
        for k in range(3):
            c = s_ * (7.0 + LW / 2 + k * LW)
            lh.append((c - LW / 2, c + LW / 2, 0.0, LSP + LW / 2))
    for (u0, u1) in ((-HX, -TW), (TW, HX)):
        wall(MA, u0, u1, -WT, 0.0, 0.0, LT, lh, 'Wall')
    for (h0, h1, _, top) in lh:
        c = (h0 + h1) / 2
        arch_fill(MA, c, LW, LSP, top + 0.01, WT, 'Wall', y0=-WT)
        ring_stones(MA, c, LW, LSP, 0.5, WT + 0.12, -WT, n=5, mats=('Dress', 'StoneM'))
        lantern(c, -11.0, LT - 3.2, scale=0.8)
    for s_ in (-1, 1):
        for xc in (s_ * (7.0 + LW), s_ * (7.0 + 2 * LW)):
            bb(xc - 0.65, xc + 0.65, -14.0, -12.8, 0.0, 0.6, 'StoneM')
            cyl((xc, -13.4, 0.6), 0.48, LSP - 1.3, 'Dress', seg=8)
            bb(xc - 0.7, xc + 0.7, -14.0, -12.8, LSP - 0.7, LSP, 'StoneM')
        Ml = frame((s_ * HX, 0, 0), (0, 1, 0), (s_, 0, 0))
        wall(Ml, -14.0, YF, -WT, 0.0, 0.0, LT, [(-12.4, -9.6, 0.0, 5.4 + 1.4)], 'Wall')
        arch_fill(Ml, -11.0, 2.8, 5.4, 6.81, WT, 'Wall', y0=-WT)
        x0_, x1_ = sorted((s_ * TW, s_ * HX))
        bb(x0_, x1_, -12.8, YF, LT - 0.4, LT, 'Ceil')
        bb(x0_, x1_, -14.4, YF, LT, LT + 0.6, 'StoneL')
        # balustrade
        n_ = 13
        for k in range(n_):
            xx = x0_ + 0.4 + k * (x1_ - x0_ - 0.8) / (n_ - 1)
            cyl((xx, -13.9, LT + 0.6), 0.18, 1.1, 'Dress', seg=5, r2=0.12)
        bb(x0_, x1_, -14.2, -13.6, LT + 1.7, LT + 2.0, 'Dress')
        bb(s_ * HX - 0.3, s_ * HX + 0.3, -14.2, -8.0, LT + 1.7, LT + 2.0, 'Dress')
        # battered rusticated foot of the loggia
        face_blocks(MA, x0_, x1_, 0.0, 1.0, 1, (1.6, 2.6), ('Rust', 'StoneM'), 120 + s_, v=0.12,
                    holes=[(h0, h1, 0.0, 9.0) for (h0, h1, _, _) in lh])
    sec('B loggia, balcony')

    # ============================================================================================ B: walls above the hall
    with part('dach'):
        UW, U0, USP = 2.0, GF + 2.5, GF + 5.4
        for s_ in (-1, 1):
            hh = [(s_ * 12.5 - UW / 2, s_ * 12.5 + UW / 2, U0, USP + UW / 2)]
            x0_, x1_ = sorted((s_ * TW, s_ * HX))
            wall(MF0, x0_, x1_, -WT, 0.0, GF, UZ, hh, 'Wall')
            window(MF0, s_ * 12.5, U0, UW, USP, kind='r', lit=True, bars=True, hd=False, ring=True, mull=False)
            banner(MF0, s_ * 9.4, UZ - 0.6, 2.2, 8.4, 0.1, sign='key')
            banner(MF0, s_ * 15.8, UZ - 0.6, 2.2, 8.4, 0.1, sign='coin')
        for M_ in (MW0, ME0):
            us = [-2.0, 6.0]
            hh = [(u - UW / 2, u + UW / 2, U0, USP + UW / 2) for u in us]
            wall(M_, YF, YB, -WT, 0.0, GF, UZ, hh, 'Wall')
            for u in us:
                window(M_, u, U0, UW, USP, kind='r', lit=rnd.random() < 0.6, bars=True, hd=False, ring=True, mull=False)
        for (u0, u1, u) in ((-HX, -6.0, -11.0), (6.0, HX, 11.0)):
            hh = [(u - UW / 2, u + UW / 2, U0, USP + UW / 2)]
            wall(MB0, u0, u1, -WT, 0.0, GF, UZ, hh, 'Wall')
            window(MB0, u, U0, UW, USP, kind='r', lit=True, bars=True, hd=False, ring=True, mull=False)
        # string course, machicolations, parapet with merlons
        segs = [(MF0, -HX - 0.6, -TW), (MF0, TW, HX + 0.6), (MB0, -HX - 0.6, -6.2), (MB0, 6.2, HX + 0.6),
                (MW0, YF - 0.6, YB + 0.6), (ME0, YF - 0.6, YB + 0.6)]
        for (M_, u0, u1) in segs:
            wb(M_, u0, u1, -0.2, 0.3, GF - 0.4, GF + 0.1, 'Dress')
            n_ = max(2, int((u1 - u0) / 2.0))
            for k in range(n_):
                u = u0 + 0.6 + k * (u1 - u0 - 1.2) / max(1, n_ - 1)
                wb(M_, u - 0.3, u + 0.3, 0.0, 0.8, UZ - 1.0, UZ, 'Dress')
            wb(M_, u0, u1, -0.6, 0.9, UZ, UZ + 1.4, 'Wall')
            wb(M_, u0, u1, 0.6, 0.95, UZ + 1.3, UZ + 1.5, 'Dress')
            n_ = max(2, int((u1 - u0) / 2.4))
            for k in range(n_):
                u = u0 + 0.7 + k * (u1 - u0 - 1.4) / max(1, n_ - 1)
                wb(M_, u - 0.7, u + 0.7, 0.0, 0.9, UZ + 1.4, UZ + 3.0, 'Wall')
        # low hipped slate roof behind the battlements
        bm = bmf('Roof')
        x0_, x1_, y0_, y1_ = -HX + 0.4, HX - 0.4, YF + 0.4, YB - 0.4
        zr0, zr1 = UZ + 0.6, UZ + 7.5
        ym = (y0_ + y1_) / 2
        v = [bm.verts.new(p) for p in ((x0_, y0_, zr0), (x1_, y0_, zr0), (x1_, y1_, zr0), (x0_, y1_, zr0),
                                         (-8.0, ym, zr1), (8.0, ym, zr1))]
        for f in ((v[0], v[1], v[5], v[4]), (v[2], v[3], v[4], v[5]), (v[1], v[2], v[5]), (v[3], v[0], v[4])):
            ff = bm.faces.new(f)
            c = ff.calc_center_median()
            FIXN.append((('dach', 'Roof'), ff, Vector((c.x * 0.1, c.y - ym, 1.0)).normalized()))
        for k in range(1, 6):
            t = k / 6
            z = zr0 + (zr1 - zr0) * t
            xa, ya = x0_ + (-8.0 - x0_) * t, y0_ + (ym - y0_) * t
            beam((xa, ya - 0.1, z + 0.12), (-xa, ya - 0.1, z + 0.12), 0.18, 0.08, 'RoofEdge')
            yb_ = y1_ + (ym - y1_) * t
            beam((xa, yb_ + 0.1, z + 0.12), (-xa, yb_ + 0.1, z + 0.12), 0.18, 0.08, 'RoofEdge')
        beam((-8.0, ym, zr1 + 0.2), (8.0, ym, zr1 + 0.2), 0.5, 0.4, 'RoofEdge')
    for (cx_, cy_) in ((-HX - 0.4, YF - 0.4), (HX + 0.4, YF - 0.4), (-HX - 0.4, YB + 0.4), (HX + 0.4, YB + 0.4)):
        bartizan(cx_, cy_, GF + 3.0, UZ + 6.0, 2.1, 6.5, seg=8, corbel=3.0)
        with part('wieza'):
            for k in range(4):
                a = math.atan2(cy_ - 3.0, cx_) + (k - 1.5) * 0.7
                slit(cx_, cy_, 2.1, a, UZ - 1.0, 2.6, k % 2 == 0, w=0.5)
    sec('B upper walls, battlements, roof, bartizans')

    # ============================================================================================ B: vault tower
    DX, DY, DR = 0.0, 14.0, 6.5
    DT = 44.0
    N = 24
    with part('wieza'):
        cyl((DX, DY, ZP - 0.3), DR + 1.0, -ZP + 0.3, 'StoneD', seg=N)
        cyl((DX, DY, ZP), DR + 0.9, 1.6, 'StoneM', seg=N, r2=DR)
        for k in range(N):
            a0 = 2 * math.pi * k / N
            a1 = 2 * math.pi * (k + 1) / N
            c = math.degrees((a0 + a1) / 2) - 360.0 if (a0 + a1) / 2 > math.pi else math.degrees((a0 + a1) / 2)
            door = abs(c + 90.0) <= 31.0
            if door:
                wedge(DX, DY, 5.0, DR, a0, a1, 7.4, 8.6, 'Wall')
            else:
                wedge(DX, DY, 5.0, DR, a0, a1, 0.0, 8.6, 'Wall')
        cyl((DX, DY, 8.6), DR, DT - 8.6, 'Wall', seg=N)
        for k in range(13):
            z0 = 1.6 + k * 3.0
            band(DX, DY, DR + 0.1, z0, z0 + 0.35, N, 'WallD' if k % 2 else 'Dress')
        for (z0, lit_) in ((18.0, False), (29.0, True)):
            for k in range(6):
                a = math.radians(-30 + k * 45) if z0 > 20 else math.radians(-10 + k * 40)
                if math.sin(a) < -0.6:
                    continue
                slit(DX, DY, DR, a, z0, 3.2, lit_ and k % 2 == 0)
        Mc = frame((DX, DY - DR - 0.05, 0), (1, 0, 0), (0, -1, 0))
        cyl((0, 0, 0), 3.2, 0.5, 'Dress', seg=16, M=Mc @ T(0, -0.3, 36.0), R=Rx(-math.pi / 2))
        clock(Mc, 0.0, 36.0, 2.5, 0.1)
        Mc2 = frame((DX, DY + DR + 0.05, 0), (-1, 0, 0), (0, 1, 0))
        cyl((0, 0, 0), 3.2, 0.5, 'Dress', seg=16, M=Mc2 @ T(0, -0.3, 36.0), R=Rx(-math.pi / 2))
        clock(Mc2, 0.0, 36.0, 2.5, 0.1)
        band(DX, DY, DR + 0.12, 40.6, 41.3, N, 'Gold')
        for k in range(16):
            a = 2 * math.pi * k / 16
            box((DX + (DR + 0.35) * math.cos(a), DY + (DR + 0.35) * math.sin(a), DT - 1.2), (0.8, 0.5, 1.4), 'Dress', rz=a)
        cyl((DX, DY, DT), DR + 0.75, 1.6, 'Wall', seg=N)
        cyl((DX, DY, DT + 1.6), DR + 0.9, 0.3, 'Dress', seg=N)
        for k in range(12):
            a = 2 * math.pi * (k + 0.5) / 12
            box((DX + (DR + 0.4) * math.cos(a), DY + (DR + 0.4) * math.sin(a), DT + 2.5), (1.4, 0.8, 1.4), 'Wall', rz=a + math.pi / 2)
        # gold-ribbed slate dome, lantern, golden key vane
        DZ0, DRR, DH = DT + 1.9, DR - 0.2, 7.2
        dome(DX, DY, DZ0, DRR, DH, 16, 6, 'Roof', open_top=1.35)
        for k in range(8):
            a = 2 * math.pi * k / 8
            prev = None
            for j in range(6):
                t = (j / 5) * math.acos(1.35 / DRR)
                p = Vector((DX + (DRR + 0.12) * math.cos(t) * math.cos(a), DY + (DRR + 0.12) * math.cos(t) * math.sin(a),
                            DZ0 + (DH + 0.12) * math.sin(t)))
                if prev is not None:
                    beam(prev, p, 0.32, 0.22, 'Gold', up=(math.cos(a), math.sin(a), 0.3))
                prev = p
        zl = DZ0 + DH * math.sin(math.acos(1.35 / DRR))
        for k in range(6):
            a = 2 * math.pi * k / 6
            box((DX + 1.3 * math.cos(a), DY + 1.3 * math.sin(a), zl + 1.6), (0.4, 0.4, 3.2), 'Dress', rz=a)
        cyl((DX, DY, zl), 1.0, 3.2, 'Glow', seg=6)
        cyl((DX, DY, zl + 3.2), 1.8, 0.4, 'Gold', seg=8)
        cyl((DX, DY, zl + 3.6), 1.6, 2.0, 'Gold', seg=8, r2=0.2)
        ball((DX, DY, zl + 5.9), 0.5, 'Gold', u=8, v=5)
        cyl((DX, DY, zl + 6.3), 0.09, 5.0, 'Gold', seg=5)
        zv = zl + 9.6
        Mk = T(DX, DY, zv)
        for k in range(12):
            a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            beam(Mk @ Vector((-2.4 + 1.0 * math.cos(a0), 0, 1.0 * math.sin(a0))),
                 Mk @ Vector((-2.4 + 1.0 * math.cos(a1), 0, 1.0 * math.sin(a1))), 0.22, 0.3, 'Gold', up=(0, 1, 0))
        beam(Mk @ Vector((-1.4, 0, 0)), Mk @ Vector((2.8, 0, 0)), 0.22, 0.34, 'Gold', up=(0, 1, 0))
        for (u0_, u1_, dz) in ((1.6, 2.0, 0.9), (2.2, 2.8, 1.1)):
            bb(DX + u0_, DX + u1_, DY - 0.11, DY + 0.11, zv - dz, zv, 'Gold')
        ball((DX, DY, zv), 0.3, 'Gold', u=6, v=4)
    LIGHTS.append(((DX, DY, zl + 1.6), 1200.0, ORANGE, 'dome lantern of the vault tower (seen from the market)'))
    # the vault room inside the drum, and the portal with the round door facing the hall
    cyl((DX, DY, -0.2), 5.05, 0.2, 'StoneD', seg=N)
    for i in range(4):
        for j in range(4):
            x0_, y0_ = -4.0 + i * 2.0, 10.0 + j * 2.0
            if math.hypot(x0_ + 1.0, y0_ + 1.0 - DY) < 4.6:
                quad_up(x0_, x0_ + 2.0, y0_, y0_ + 2.0, 0.03, 'TileA' if (i + j) % 2 else 'TileB')
    hoard(0.0, 15.0, 5.0, 3.0, 9)
    for s_ in (-1, 1):
        box((s_ * 3.2, 13.6, 0.55), (1.8, 1.1, 1.1), 'Wood', rz=0.5 * s_)
        box((s_ * 3.2, 13.6, 1.15), (1.85, 1.15, 0.2), 'Iron', rz=0.5 * s_)
    bb(-3.0, 3.0, 18.0, 18.6, 0.0, 3.4, 'WoodD')
    bb(-3.0, 3.0, 17.9, 18.6, 1.6, 1.7, 'Wood')
    LIGHTS.append(((0.0, 14.0, 4.8), 260.0, ORANGE, 'vault room in the drum (behind the round door)'))
    VY = 7.0
    Mv = frame((0, VY, 0), (1, 0, 0), (0, -1, 0))
    ring_slab(Mv, 0.0, VZ, VR, -4.4, 4.4, 0.0, 10.6, 2.6, 'Rust', -2.6)
    wb(Mv, -4.8, 4.8, -2.6, 0.3, 10.6, 11.2, 'Dress')
    face_blocks(Mv, -4.4, 4.4, 0.0, 10.4, 6, (1.4, 2.2), ('Rust', 'StoneD'), 140, v=0.06,
                holes=[(-VR - 1.3, VR + 1.3, 0.0, VZ + VR + 1.4)])
    vault_frame(Mv, VZ, VR)
    vault_door((VR + 0.1, VY - 0.5, 0.0), math.radians(45))   # the counter stands 3 studs in front
    sec('B vault tower, vault')

# ------------------------------------------------------------------------------------------------ build objects
finals = []
for (pfx, m), bm in BMS.items():
    if not bm.faces:
        continue
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for (kk, f, nn) in FIXN:
        if kk == (pfx, m) and f.is_valid and f.normal.dot(nn) < 0:
            f.normal_flip()
    dead = []
    for f in bm.faces:   # bottoms resting on the floor / the plaza are never seen
        if f.normal.z < -0.98:
            c = f.calc_center_median()
            if abs(c.z) < 0.06 or abs(c.z - ZP) < 0.06 or c.z < ZP - 0.25:
                dead.append(f)
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    name = (pfx + '_' if pfx else '') + MESH[m]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    for p in me.polygons:
        p.use_smooth = False
    finals.append(o)

tris = 0
for o in sorted(finals, key=lambda o: o.name):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    tris += n
    print('%-40s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
for (a, ta), (b, tb) in zip(_SEC, _SEC[1:]):
    print('SECTION %-44s %6d' % (b, tb - ta))
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 1) for x in lo], [round(x, 1) for x in hi])
print('GAME LIGHTS', len(LIGHTS))
for i, (p, w, c, lab) in enumerate(LIGHTS):
    print('  light %d (%.1f, %.1f, %.1f) %s' % (i + 1, p[0], p[1], p[2], lab))

for o in bpy.data.objects:
    o.select_set(o in finals)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)


# ------------------------------------------------------------------------------------------------ render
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


def link_r(bm, m):
    me = bpy.data.meshes.new('r')
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('r', me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    return o


def flush_render(tmp):
    for (pfx, m), b in tmp.items():
        link_r(b, m)


def far_h(x, y):
    d = max(0.0, max(abs(x) - 60, abs(y) - 50))
    hill = 2.5 * math.sin(0.05 * x + 0.8) * math.cos(0.04 * y) + 1.8 * math.sin(0.08 * y + 0.3 * math.sin(0.06 * x))
    return ZP + hill * min(1.0, d / 12.0) + d * 0.14


def render_extras(shot):
    rr = random.Random(5)
    mat('RHouse', '#CFC7B6', 'x', 0.95)
    mat('RTall', '#4E7040', 'x', 0.9)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    mat('RSkin', '#9A9488', 'x', 0.9)
    mat('RGrass', '#557A45', 'x', 0.97)
    mat('RCloak', '#2F4652', 'x', 0.9)
    global BMS
    save = dict(BMS)
    BMS.clear()
    PFX[0] = ''
    bm, bmg = bmesh.new(), bmesh.new()
    for i in range(-50, 50):
        for j in range(-50, 50):
            x0, y0 = i * 4.0, j * 4.0
            x1, y1 = x0 + 4, y0 + 4
            cob = abs(x0 + 2) < 60 and abs(y0 + 2) < 50
            t = bm if cob else bmg
            vs = [t.verts.new((x, y, far_h(x, y) - (0.0 if cob else 0.05))) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            t.faces.new(vs)
    link_r(bm, 'Cobble')
    link_r(bmg, 'RGrass')
    b1 = bmesh.new()
    n = 0
    while n < 3000:
        x, y = rr.uniform(-180, 180), rr.uniform(-180, 180)
        if abs(x) < 62 and abs(y) < 52:
            continue
        z = far_h(x, y)
        for k in range(3):
            a = rr.uniform(0, 6.28)
            h = rr.uniform(1.0, 2.4)
            w = rr.uniform(0.15, 0.25)
            px, py = -math.sin(a) * w, math.cos(a) * w
            v = [b1.verts.new((x + px, y + py, z - 0.1)), b1.verts.new((x - px, y - py, z - 0.1)),
                 b1.verts.new((x + math.cos(a) * 0.6, y + math.sin(a) * 0.6, z + h))]
            b1.faces.new(v)
        n += 1
    link_r(b1, 'RTall')

    def house(x, y, w, d, h, face):
        z = far_h(x, y) - 0.8
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, 'RHouse')
        for dz in (0.0, h * 0.5, h - 0.6):
            bb(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z + dz, z + dz + 0.6, 'Wood')
        for k in range(int(w // 3.5) + 1):
            xx = x - w / 2 + k * w / max(1, (w // 3.5))
            bb(xx - 0.3, xx + 0.3, y - d / 2 - 0.15, y + d / 2 + 0.15, z, z + h, 'Wood')
        if face in ('y+', 'y-'):
            prism([(-d / 2 - 1.5, 0.0), (d / 2 + 1.5, 0.0), (0.0, d * 0.8)], w + 2.0, 'Roof', T(x, y, z + h - 0.6) @ Rz(math.pi / 2))
        else:
            prism([(-w / 2 - 1.5, 0.0), (w / 2 + 1.5, 0.0), (0.0, w * 0.8)], d + 2.0, 'Roof', T(x, y, z + h - 0.6))
        for k in range(3):
            for zz in (z + 3.0, z + h * 0.6):
                if rr.random() < 0.55:
                    if face in ('y+', 'y-'):
                        fy = y + (d / 2 + 0.2) * (1 if face == 'y+' else -1)
                        xx = x - w / 3 + k * w / 3
                        bb(xx - 0.9, xx + 0.9, fy - 0.1, fy + 0.1, zz, zz + 2.4, 'Glow')
                    else:
                        fx = x + (w / 2 + 0.2) * (1 if face == 'x+' else -1)
                        yy = y - d / 3 + k * d / 3
                        bb(fx - 0.1, fx + 0.1, yy - 0.9, yy + 0.9, zz, zz + 2.4, 'Glow')

    for k in range(7):     # market frontage facing the hall across the square, houses at the sides and behind
        house(-54 + k * 18, -70, 15, 12, rr.uniform(13, 18), 'y+')
    for k in range(4):
        house(-44 + k * 14, 40, 12, 12, rr.uniform(12, 16), 'y-')
        house(44 - k * 14, 40, 12, 12, rr.uniform(12, 16), 'y-') if k < 2 else None
    for k in range(5):
        house(-46, -30 + k * 15, 12, 13, rr.uniform(12, 16), 'x+')
        house(66 if A3 else 48, -30 + k * 15, 12, 13, rr.uniform(12, 16), 'x-')
    for i in range(70):
        a = rr.uniform(0, 6.28)
        rad = rr.uniform(100, 170)
        x, y = math.cos(a) * rad, math.sin(a) * rad
        z = far_h(x, y)
        hh = rr.uniform(14, 26)
        cyl((x, y, z), 0.6, hh * 0.3, 'WoodD', seg=5)
        for k in range(3):
            cyl((x, y, z + hh * (0.18 + k * 0.24)), hh * (0.22 - k * 0.05), hh * 0.38, 'RPine', seg=7, r2=0.0)
    # scale figures (5.5 studs): the banker in front of the stair, a visitor on the stair, a clerk inside
    for (fx, fy, fz2, coat) in ((0.0, -20.0, ZP, 'Navy'), (-6.0, TER - 2.0, ZP + 2 * STEP_H, 'RCloak'),
                                (-3.0, 5.2, 0.0, 'Ox'), (3.5, -3.5, 0.0, 'RCloak')):
        if A2 and fy == 5.2:
            continue   # the clerk stand-in read as a placeholder box left of the counter
        bb(fx - 0.8, fx + 0.8, fy - 0.45, fy + 0.45, fz2, fz2 + 2.0, coat)
        bb(fx - 0.9, fx + 0.9, fy - 0.5, fy + 0.5, fz2 + 2.0, fz2 + 3.9, coat)
        bb(fx - 0.5, fx + 0.5, fy - 0.5, fy + 0.5, fz2 + 3.9, fz2 + 4.9, 'RSkin')
        bb(fx - 0.55, fx + 0.55, fy - 0.55, fy + 0.55, fz2 + 4.9, fz2 + 5.5, 'WoodD')
    bb(-0.95, 0.95, -20.55, -20.45, ZP + 2.0, ZP + 3.6, 'Gold')
    tmp = dict(BMS)
    BMS.clear()
    BMS.update(save)
    flush_render(tmp)

    def peak(x, y, r_, h, seed):
        for m_, f, zf in (('RMount', 1.0, 0.0), ('RSnow', 0.36, 0.64)):
            b = bmesh.new()
            n_ = 11
            ring = [b.verts.new((x + math.cos(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                 y + math.sin(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                 h * zf - 10 + (1.5 if zf else 0.0))) for i in range(n_)]
            tip = b.verts.new((x, y, h - 10 + 1.0 + (1.5 if zf else 0.0)))
            for i in range(n_):
                b.faces.new((ring[i], ring[(i + 1) % n_], tip))
            link_r(b, m_)
    for k, (x, y, r_, h) in enumerate(((-420, 700, 260, 430), (-120, 820, 300, 560), (240, 760, 260, 480),
                                       (560, 640, 240, 380), (-720, 560, 230, 340), (820, 480, 220, 320),
                                       (-900, -100, 260, 380), (900, -200, 260, 400), (300, -800, 280, 420),
                                       (-300, -760, 260, 460))):
        peak(x, y, r_, h, 500 + k * 17)


def add_light(loc, e, color=WARM, size=0.6):
    sc = bpy.context.scene
    ld = bpy.data.lights.new('pl', 'POINT')
    ld.energy = e
    ld.color = color
    ld.shadow_soft_size = size
    lo_ = bpy.data.objects.new('pl', ld)
    lo_.location = loc
    sc.collection.objects.link(lo_)


def render(shot):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '32'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, (720 if A3 else 800)
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(os.environ.get('THREADS', '4'))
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
    render_extras(shot)
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.2
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(78), 0, math.radians(-120))
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.35
    fill_d.color = (0.55, 0.62, 0.85)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(25), 0, math.radians(150))
    vol = bpy.data.materials.new('mist')
    vol.use_nodes = True
    nt = vol.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    vs = nt.nodes.new('ShaderNodeVolumeScatter')
    vs.inputs['Density'].default_value = float(os.environ.get('MIST', '0.0010'))
    vs.inputs['Color'].default_value = hexcol('#8294B9')
    nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    MATS['mist'] = vol
    if shot != 3 or A3:
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1.0)
        bmesh.ops.scale(b, vec=(2200, 2200, 1200), verts=b.verts)
        link_r(b, 'mist')
    IN = float(os.environ.get('IN', '1.0'))
    for (loc, w, col, lab) in LIGHTS:
        add_light(loc, w * IN, color=col, size=0.8)
    if shot == 3 and not A3:      # Roblox Lighting.Ambient stand-in indoors (render only), kept low: dim, warm, contrasty
        add_light((0.0, 2.0, GF - 2.0), 160 * float(os.environ.get('AMB', '1.0')), color=(0.75, 0.78, 0.9), size=8.0)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '1.5' if A3 else '0.4' if shot != 3 else '0.2'))
    if shot == 1:      # front 3/4 from the market, a little above the player's eyes
        cam.location = (-34.0, -56.0, ZP + 8.0)
        target = Vector((2.0, -4.0, 29.0 if A else 24.0))
        cam_d.lens = 19
    elif shot == 2:    # back / east side from above: silhouette, treasury side and vault
        cam.location = (70.0, 72.0, 52.0)
        target = Vector((0.0, 2.0, 22.0))
        cam_d.lens = 26
    else:              # interior from the great door: counter, chandeliers, the vault door
        cam.location = (0.6, IYF + 2.4, 5.8)
        target = Vector((-0.6, IYB, 3.8))
        cam_d.lens = 15
    if A3:             # R25: 1 player's eyes (6 studs) from the market, 2 from above, 3 the wing's arcade and balcony
        cam.location, target, cam_d.lens = {
            1: ((40.0, -58.0, ZP + 6.0), Vector((9.0, -4.0, 24.0)), 19),
            2: ((74.0, -62.0, 52.0), Vector((9.0, -2.0, 22.0)), 27),
            3: ((36.5, -33.0, ZP + 6.0), Vector((27.0, -6.0, 11.0)), 22)}[min(shot, 3)]
        if A4 and shot > 2:   # 3 close-up of the body's windows, banner and corner, 4 the east wall from the back
            cam.location, target, cam_d.lens = {
                3: ((17.0, -41.0, 18.5), Vector((8.6, -14.0, 17.6)), 34),
                4: ((60.0, 44.0, 24.0), Vector((17.0, 3.0, 16.0)), 30)}[shot]
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        cam.location, target, cam_d.lens = tuple(v[:3]), Vector(v[3:6]), v[6]
    d = target - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (VERSION, shot)))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if len(sys.argv) >= 4 and sys.argv[2] == 'render':
    render(int(sys.argv[3]))
