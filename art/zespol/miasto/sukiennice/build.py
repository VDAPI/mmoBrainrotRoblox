"""Cloth Hall "Sukiennice Vaelthorn" (miasto.sukiennice): the merchants' hall on the market square, home of the
auction house (Licytatorka Selma) and the first big building a new player sees from the spawn fountain.

Two massing ideas built from one script (shared plinth, arcades, stalls, nave and auction podium):
  A "Korona attyki": a long, low hall (72 x 22) with a tall attic crown of pinnacles and grotesque spout heads, four
    corbelled corner turrets with needle spires, a lunette gable with a sun clock over the west portal, lean-to roofed
    stone arcades with stalls on both long sides.
  B "Wieza zegarowa": two hall wings under one huge catslide slate roof (with dormers) that also covers the arcades
    and their timber upper gallery, stepped gables at both ends, and a 66-stud clock tower over the crossing:
    vaulted covered passage through its base, four warm clock faces, bartizans, an open belfry with the auction
    bell and an octagonal spire with a golden orb.

Site (game): replaces the generator hall `hala` (marketHall) at world (20, -14), long axis east-west. Model origin =
hall centre, interior floor z = 0. Blender (x, y, z) -> GLB/Roblox (x, z, -y): Blender +X = east, Blender -Y =
Roblox +Z (the spawn side, spawn ~ model (-50, -10)). The market falls ~7 studs from west to east: the plinth grows
from ~1.6 (west steps) to ~7 (east imperial stair with a lit cellar arch under the landing).

Every output mesh is named `<part>__<RobloxMaterial>`; roofs that hide when the player is inside are `dach_*`.

python3 build.py A            -> vA01.glb + triangle count
python3 build.py A render N   -> also renders shot N (1..4) to vA01_N.png
VER=02 python3 build.py B     -> vB02.glb (v02 fixes after the self-review: lit glass in the gable rose and windows,
                                 shallower arcade stalls for a 3-stud walk, worn stone dado on the end walls)
VER=03 python3 build.py B     -> vB03.glb (critic notes: coursed ashlar with joints, soot bands and a dark interior
                                 dado; arcade axis 3 studs out for a 6-stud walk; 8 striped cloth awnings and crates at
                                 the west portal; dark trusses, fixed crossing arches, tower walls start at the ceiling,
                                 continuous roof with stepped cross gables over the middle passage; a taller auction
                                 podium with balusters, curtain and canopy, and an 8-flame chandelier over it)
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('A', 'B') else 'A'
VERSION = 'v%s%s' % (VAR, os.environ.get('VER', '01'))
A = VAR == 'A'
FIX = int(os.environ.get('VER', '01')) >= 2   # v02 fixes (self-review after v01), v01 stays reproducible
V3 = (not A) and int(os.environ.get('VER', '01')) >= 3   # B v03: critic notes (A stays as it was for comparison)
rnd = random.Random(7)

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


# palette: docs/wyglad/STYL.md (direction C); the hall is warm limestone so it reads as the market's showpiece
mat('Lime', '#B5AC9E', 'mury__Limestone', 0.9)          # hall walls
mat('LimeD', '#9C9387', 'mury_cien__Limestone', 0.92)   # second wall tone, lower courses
mat('LimeL', '#CBC2B2', 'detal__Limestone', 0.88)       # attic, trims, tracery
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('Mortar', '#45433F', 'fugi__Slate', 0.97)
mat('Soot', '#2C2A27', 'sadza__Slate', 1.0)
mat('Plaster', '#CFC7B6', 'tynk__Plaster', 0.95)
mat('Roof', '#343B47', 'dach__Slate', 0.86)
mat('RoofB', '#2D333E', 'dach_gont__Slate', 0.9)
mat('RoofEdge', '#252A33', 'dach_listwy__Slate', 0.9)
mat('Spire', '#343B47', 'iglica__Slate', 0.84)
mat('SpireEdge', '#252A33', 'iglica_listwy__Slate', 0.9)
mat('RoofCeil', '#2E2017', 'dach_strop__WoodPlanks', 0.9)
mat('Wood', '#3B2A1F', 'belki__Wood', 0.86)
mat('WoodD', '#2A1E16', 'belki_ciemne__Wood', 0.9)
mat('WoodL', '#6A5240', 'drewno_jasne__Wood', 0.85)
mat('Plank', '#5C4433', 'deski__WoodPlanks', 0.9)
mat('PlankD', '#46352A', 'deski_ciemne__WoodPlanks', 0.92)
mat('Door', '#2E2017', 'drzwi__WoodPlanks', 0.86)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.55, 0.3)
mat('Gold', '#C9A050', 'zloto__SmoothPlastic', 0.42, 0.8)
mat('Brass', '#A9823F', 'mosiadz__Metal', 0.4, 0.75)
mat('Navy', '#1E2A44', 'sztandar__Fabric', 0.95)
mat('Ox', '#55282A', 'sztandar_bordo__Fabric', 0.95)
mat('Teal', '#2F4652', 'sztandar_morski__Fabric', 0.95)
mat('Ochre', '#9A7432', 'sztandar_ochra__Fabric', 0.95)
mat('Moss2', '#3E5636', 'sztandar_zielen__Fabric', 0.95)
mat('Canvas', '#BDB39C', 'plotno__Fabric', 0.97)
mat('CanvasD', '#8F8672', 'plotno_brudne__Fabric', 0.98)
mat('Paper', '#E2D8BE', 'papier__SmoothPlastic', 0.9)
mat('Wax', '#8E2E2A', 'pieczec__SmoothPlastic', 0.6)
mat('Clay', '#8A5A3C', 'gliny__SmoothPlastic', 0.85)
mat('Apple', '#9E3B2E', 'owoce__SmoothPlastic', 0.7)
mat('Green', '#557A45', 'zielenina__SmoothPlastic', 0.85)
mat('Fur', '#6B5440', 'futra__Fabric', 1.0)
mat('Spice', '#B0782E', 'przyprawy__SmoothPlastic', 0.9)
mat('Copper', '#6E4B36', 'miedz__SmoothPlastic', 0.45, 0.6)
mat('Cobble', '#7E7B76', 'bruk__Cobblestone', 0.95)
mat('ApronA', '#7E7B76', 'x_bruk_a', 0.95)
mat('ApronB', '#696660', 'x_bruk_b', 0.96)
mat('CobbleD', '#696660', 'bruk_ciemny__Cobblestone', 0.96)
mat('Moss', '#3F5B33', 'mech__Grass', 1.0)
mat('Glow', '#FFB35C', 'okna__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Flame', '#FFB35C', 'swiatlo__Neon', 0.5, 0.0, '#FFB35C', 3.2)
mat('Ember', '#FF7A30', 'zar__Neon', 0.5, 0.0, '#FF7A30', 1.6)
mat('Dial', '#E9D6A8', 'tarcza__Neon', 0.5, 0.0, '#FFD08A', 0.9)
mat('Void', '#120F0D', 'cien__SmoothPlastic', 1.0)
mat('Slab', '#7A7670', 'posadzka__Slate', 0.9)
# v03: coursed ashlar (three tones), joints, soot and the dark interior dado; dark truss timber; striped cloth awnings
mat('AshA', '#BEB5A5', 'ciosy_jasne__Limestone', 0.9)
mat('AshB', '#AEA597', 'ciosy__Limestone', 0.9)
mat('AshC', '#9F968A', 'ciosy_ciemne__Limestone', 0.92)
mat('Joint', '#6E675E', 'fugi_ciosow__Limestone', 0.97)
mat('AshD1', '#8C8478', 'ciosy_dol__Limestone', 0.94)
mat('AshD2', '#7A7268', 'ciosy_dol_ciemne__Limestone', 0.95)
mat('Grime', '#6A6259', 'sadza_jasna__Limestone', 0.98)
mat('Grime2', '#554E47', 'sadza_ciemna__Limestone', 1.0)
mat('Truss', '#4A3426', 'wiazania__Wood', 0.86)
mat('AwnR1', '#9A3A2C', 'markiza_czerwona__Fabric', 0.95)
mat('AwnR2', '#742A22', 'markiza_czerwona_ciemna__Fabric', 0.95)
mat('AwnO1', '#B98C3A', 'markiza_ochra__Fabric', 0.95)
mat('AwnO2', '#8E6A2A', 'markiza_ochra_ciemna__Fabric', 0.95)
mat('AwnG1', '#557A3E', 'markiza_zielona__Fabric', 0.95)
mat('AwnG2', '#3D5A2E', 'markiza_zielona_ciemna__Fabric', 0.95)
mat('Curtain', '#6E2A2C', 'kotara__Fabric', 0.96)
mat('SlabL', '#94908A', 'posadzka_jasna__Slate', 0.88)


def bmf(m):
    if m not in BMS:
        BMS[m] = bmesh.new()
    return BMS[m]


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
    """Box in frame coordinates (u along, v out, z up)."""
    box(((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2), (abs(u1 - u0), abs(v1 - v0), abs(z1 - z0)), m, M)


def shell(M, u0, u1, v0, v1, z0, z1, m, top=True, sides=True):
    """Front shell of a box set against a wall: front (v1) face, top and the two ends; no back, no bottom."""
    bm = bmf(m)
    p = [bm.verts.new(M @ Vector(q)) for q in ((u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0),
                                               (u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1))]
    bm.faces.new((p[3], p[2], p[6], p[7]))
    if top:
        bm.faces.new((p[4], p[7], p[6], p[5]))
    if sides:
        bm.faces.new((p[0], p[3], p[7], p[4]))
        bm.faces.new((p[2], p[1], p[5], p[6]))


FIXN = []   # (face, intended normal): single-sided quads whose orientation recalc_face_normals cannot know


def fq(M, u0, u1, z0, z1, v, m):
    """Single front-facing quad in frame M (u along, at v out, z up), facing +v."""
    bm = bmf(m)
    f = bm.faces.new([bm.verts.new(M @ Vector((u, v, z))) for (u, z) in ((u0, z0), (u0, z1), (u1, z1), (u1, z0))])
    FIXN.append((m, f, (M.to_3x3() @ Vector((0, 1, 0))).normalized()))


def side_q(M, u, v0, v1, z0, z1, dirn):
    """Single quad across the wall at u (v0..v1), facing dirn * t: the visible return of a corner stone."""
    bm = bmf('LimeL')
    f = bm.faces.new([bm.verts.new(M @ Vector((u, v, z))) for (v, z) in ((v0, z0), (v1, z0), (v1, z1), (v0, z1))])
    FIXN.append(('LimeL', f, (M.to_3x3() @ Vector((dirn, 0, 0))).normalized()))


def ashlar(M, u0, u1, z0, z1, holes=(), v=0.0, row=1.2, blk=(2.4, 4.0), seed=0, grime=(), quoin=(False, False),
           dark=0.0, backing=True):
    """Coursed ashlar on a wall face: a joint-coloured backing, then rows of block faces (3 tones) 0.08 proud with
    0.1 joints, staggered. grime = [(za, zb, dark_edge 'lo'|'hi')] soot bands; dark = height of the darker dado
    (two tones down); quoin = long/short corner stones at u0 / u1."""
    r = random.Random(seed)
    if backing:
        zs = sorted({z0, z1} | {h[2] for h in holes if z0 < h[2] < z1} | {h[3] for h in holes if z0 < h[3] < z1})
        for za, zb in zip(zs, zs[1:]):
            for s0, s1 in free_spans(u0, u1, holes, za, zb):
                if s1 - s0 > 0.05:
                    fq(M, s0, s1, za, zb, v + 0.02, 'Joint')
    n = max(1, int(round((z1 - z0) / row)))
    rh = (z1 - z0) / n
    for i in range(n):
        za, zb = z0 + i * rh, z0 + (i + 1) * rh
        zc = (za + zb) / 2
        p_g, deep = 0.0, False
        for (ga, gb, edge) in grime:
            if ga <= zc <= gb:
                t = (zc - ga) / max(0.01, gb - ga)
                t = t if edge == 'lo' else 1.0 - t
                p_g = max(p_g, 0.9 - 0.75 * t)
                deep = deep or t < 0.35
        for s0, s1 in free_spans(u0, u1, holes, za, zb):
            if s1 - s0 < 0.3:
                continue
            if quoin[1] and abs(s1 - u1) < 1e-6:
                ql = 2.4 if i % 2 else 1.4
                fq(M, s1 - ql + 0.05, s1, za + 0.05, zb - 0.05, v + 0.18, 'LimeL')
                side_q(M, s1, v, v + 0.18, za + 0.05, zb - 0.05, 1)
                s1 -= ql
            u = s0
            first = True
            while u < s1 - 0.05:
                if first and quoin[0] and abs(s0 - u0) < 1e-6:
                    L, m = (1.4 if i % 2 else 2.4), 'LimeL'
                    e = min(u + L, s1)
                    fq(M, u, e - 0.05, za + 0.05, zb - 0.05, v + 0.18, m)
                    side_q(M, u, v, v + 0.18, za + 0.05, zb - 0.05, -1)
                    u, first = e, False
                    continue
                L = r.uniform(*blk) * (0.55 if first and i % 2 else 1.0)
                first = False
                e = min(u + L, s1)
                if s1 - e < blk[0] * 0.45:
                    e = s1
                q = r.random()
                if zc < dark:
                    m = 'AshD2' if q < 0.45 else 'AshD1'
                    if r.random() < p_g * 0.6:
                        m = 'Grime'
                elif r.random() < p_g:
                    m = 'Grime2' if deep and q < 0.5 else 'Grime'
                else:
                    m = 'AshA' if q < 0.3 else ('AshC' if q < 0.55 else 'AshB')
                fq(M, u + 0.05, e - 0.05, za + 0.05, zb - 0.05, v + 0.08, m)
                u = e


def quad(x0, x1, y0, y1, z, m):
    bm = bmf(m)
    bm.faces.new([bm.verts.new((x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])


def arc(r, spring, a0, a1, seg, cu=0.0):
    return [(cu + r * math.cos(a0 + (a1 - a0) * k / seg), spring + r * math.sin(a0 + (a1 - a0) * k / seg))
            for k in range(seg + 1)]


def arch_fill(M, cu, w, spring, top, depth, m, y0=0.0, seg=8):
    """Wall piece above a round-arched opening: rectangle cu-w/2..cu+w/2, spring..top minus the semicircle."""
    r = w / 2
    pts = [(cu + r, spring), (cu + r, top), (cu - r, top), (cu - r, spring)] + arc(r, spring, math.pi, 0.0, seg, cu)[1:-1]
    prism(pts, depth, m, M, y0=y0)


def voussoirs(M, cu, w, spring, ring, depth, y0, n=9, mats=('LimeL', 'Lime'), key='LimeL', keyx=0.4):
    """Ring of wedge stones with a protruding keystone, front proud of the wall face."""
    ri = w / 2
    g = 0.035
    for k in range(n):
        a0 = math.pi * k / n + g
        a1 = math.pi * (k + 1) / n - g
        kk = k == n // 2
        ro = ri + ring + (keyx if kk else 0.0)
        pts = [(cu + ri * math.cos(a0), spring + ri * math.sin(a0)), (cu + ro * math.cos(a0), spring + ro * math.sin(a0)),
               (cu + ro * math.cos(a1), spring + ro * math.sin(a1)), (cu + ri * math.cos(a1), spring + ri * math.sin(a1))]
        prism(pts, depth + (0.2 if kk else 0.0), key if kk else mats[k % 2], M, y0=y0)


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


def wall(M, u0, u1, v0, v1, z0, z1, holes, m, dado=None):
    """Wall slab in frame M with rectangular holes (u0, u1, z0, z1), split into horizontal bands; dado = (z, mat)
    gives the lowest band a darker, worn stone."""
    if dado:
        wall(M, u0, u1, v0, v1, z0, dado[0], holes, dado[1])
        z0 = dado[0]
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


# ------------------------------------------------------------------------------------------------ layout
HX = 36.0          # core half length (x)
HY = 11.0          # core outer half width (y); inner face 9.8
IY = 9.8
AY = 19.8 if V3 else 16.8   # arcade outer face (v03: 3 studs out, the walk is 6+ studs past the stalls)
WALK_Y = (11.0 + 1.3 + AY - 1.4) / 2          # middle of the arcade walk (between the stalls and the piers)
PX = [-36.0 + 8.0 * k for k in range(10)]   # arcade pier centres
BAYS = [-32.0 + 8.0 * k for k in range(9)]  # bay centres
SPRING = 5.4 if A else 4.8                   # arcade arch spring
AW = 6.0                                     # arcade opening
ATOP = 10.8 if A else 9.4                    # arcade cornice / ceiling
WALL_TOP = 19.0 if A else 16.0               # core wall top (A: under the attic)
PORTAL_W, PORTAL_SP = 7.0, 6.8               # middle / east portal width and arch spring


def gz(x, y):
    """Market ground: falls ~7 studs from west to east, a little towards the south, gentle undulation."""
    return -0.8 - 7.0 * (x + 48.0) / 96.0 + 0.03 * y + 0.22 * math.sin(0.13 * x + 0.8 * math.sin(0.09 * y))


def in_plinth(x, y, pad=0.0):
    return -37.2 - pad < x < 37.2 + pad and -AY - 0.4 - pad < y < AY + 0.4 + pad


# ------------------------------------------------------------------------------------------------ cobbled apron
GX = [-52.0 + 4.0 * i for i in range(27)]
GY = [-32.0 + 4.0 * j for j in range(17)]


def in_stairs(x, y):
    if -42.0 < x < -36.0 and -8.5 < y < 8.5:
        return True
    if 36.0 < x < 44.0 and -21.0 < y < 21.0:
        return True
    if -4.5 < x < 4.5 and AY - 1 < abs(y) < AY + 10.5:
        return True
    return False


crng = random.Random(3)
for i in range(len(GX) - 1):
    for j in range(len(GY) - 1):
        x0, x1, y0, y1 = GX[i], GX[i + 1], GY[j], GY[j + 1]
        if all(in_plinth(x, y, -0.5) for x in (x0, x1) for y in (y0, y1)):
            continue
        m = 'ApronB' if crng.random() < 0.28 else 'ApronA'   # render-only: the game's market terrain is the ground
        bm = bmf(m)
        vs = [bm.verts.new((x, y, gz(x, y))) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        bm.faces.new(vs)
sec('apron')

# ------------------------------------------------------------------------------------------------ plinth (cokol)


def plinth_face(M, L, gl, seed, size=(5.4, 1.6)):
    """Coursed dark-to-mid blocks from z=0 down to below the ground; gl(u) -> local ground z."""
    r = random.Random(seed)
    wb(M, 0, L, -1.2, 0.0, min(gl(u) for u in (0, L / 2, L)) - 1.0, 0.0, 'Mortar')
    z = 0.0
    course = 0
    while True:
        ch = size[1] * r.uniform(0.9, 1.1)
        za, zb = z - ch, z
        u = 0.0
        any_ = False
        first = True
        while u < L - 0.2:
            bl = size[0] * r.uniform(0.7, 1.3) * (0.55 if first and course % 2 else 1.0)
            first = False
            e = min(u + bl, L)
            if L - e < 1.0:
                e = L
            g = min(gl(u), gl(e))
            if zb > g - 0.25:
                any_ = True
                corner = u < 0.01 or e > L - 0.01
                q = r.random()
                mm = 'StoneL' if corner and course % 2 == 0 else ('StoneD' if q < 0.35 else ('StoneL' if q < 0.5 else 'StoneM'))
                d = r.uniform(0.15, 0.3) + (0.1 if corner else 0)
                shell(M, u + 0.1, e - 0.1, 0.0, d, max(za, g - 0.6) + 0.1, zb - 0.1, mm)
                if zb < g + 0.9 and r.random() < 0.3:
                    shell(M, u + 0.3, e - r.uniform(0.3, 1.2), d, d + 0.08, max(za, g - 0.6) + 0.1, g + 0.35, 'Moss')
            u = e
        if not any_:
            break
        z = za
        course += 1
    # projecting light cornice at floor level
    wb(M, -0.3, L + 0.3, -0.2, 0.45, -0.15, 0.32, 'LimeL')


PL = 37.2
for s in (-1, 1):
    M = frame((-PL, s * (AY + 0.4), 0), (1, 0, 0), (0, s, 0))
    plinth_face(M, 2 * PL, lambda u, s=s: gz(-PL + u, s * (AY + 0.4)), 11 + s,
                size=(7.6, 1.6) if (V3 and s > 0) else (5.4, 1.6))
for s in (-1, 1):
    M = frame((s * PL, -(AY + 0.4), 0), (0, 1, 0), (s, 0, 0))
    plinth_face(M, 2 * (AY + 0.4), lambda u, s=s: gz(s * PL, -(AY + 0.4) + u), 21 + s,
                size=(7.6, 1.6) if (V3 and s > 0) else (5.4, 1.6))
sec('plinth')

# ------------------------------------------------------------------------------------------------ stairs


def steps_run(x0, x1, y0, dy, z_top, z_bot, run, m='StoneL', axis='y'):
    """Flight descending from z_top at y0 in direction dy (+1/-1) (axis 'y'), or along x if axis == 'x'."""
    n = max(1, int(round((z_top - z_bot) / 0.6)))
    rise = (z_top - z_bot) / n
    for k in range(n):
        zt = z_top - rise * (k + 1)
        a = y0 + dy * run * k
        b = y0 + dy * run * (k + 1)
        lo, hi = min(a, b), max(a, b)
        mm = m if k % 3 else 'StoneM'
        if axis == 'y':
            bb(x0, x1, lo, hi, zt - 0.9, zt + 0.0 + rise * 0.0 + 0.0 + 0.48 * 0 + rise, mm)
        else:
            bb(lo, hi, x0, x1, zt - 0.9, zt + rise, mm)
    return y0 + dy * run * n


# west steps (towards the spawn): 4 steps, flanked by lantern posts
zw = gz(-41.5, 0)
xe = steps_run(-8.0, 8.0, -37.2, -1, 0.0, zw, 1.15, axis='x')
for s in (-1, 1):
    bb(-41.8, -37.2, s * 8.0 - 0.6, s * 8.0 + 0.6, zw - 0.5, 0.9, 'StoneM')
    bb(-41.9, -37.1, s * 8.0 - 0.75, s * 8.0 + 0.75, 0.9, 1.2, 'LimeL')
# middle side stairs (cross passage)
for s in (-1, 1):
    zb_ = gz(0, s * (AY + 9.5))
    end = steps_run(-3.8, 3.8, s * (AY + 0.4), s, 0.0, zb_, 1.0)
    for sx in (-1, 1):  # cheek walls with a coping
        n = 3 if (V3 and s > 0) else 6
        for k in range(n):
            ya = s * (AY + 0.4) + s * (end - s * (AY + 0.4)) * s * k / n
            yb = s * (AY + 0.4) + s * (end - s * (AY + 0.4)) * s * (k + 1) / n
            zt = 0.9 - (0.0 - zb_) * (k + 0.5) / n
            bb(sx * 3.8 - 0.5 * sx - 0.35, sx * 3.8 + 0.35 + 0.0 * sx, min(ya, yb), max(ya, yb), zb_ - 0.6, zt,
               'StoneM' if k % 2 else 'StoneL')
# east imperial stair: landing at floor level over a vaulted cellar entrance, two flights going north and south
LX0, LX1 = 37.2, 44.0
zl = gz(43, 0)
Me = frame((LX1, -6.0, 0), (0, 1, 0), (1, 0, 0))
arch_fill(Me, 6.0, 4.4, zl + 2.6, -0.6, -(LX1 - LX0), 'StoneM', y0=0.0)
wb(Me, 0.0, 3.8, -(LX1 - LX0), 0.0, zl - 0.6, -0.6, 'StoneM')
wb(Me, 8.2, 12.0, -(LX1 - LX0), 0.0, zl - 0.6, -0.6, 'StoneM')
voussoirs(Me, 6.0, 4.4, zl + 2.6, 0.8, 0.5, 0.0, n=7, mats=('StoneL', 'StoneM'), key='StoneL')
wb(Me, -0.3, 12.3, -0.3, 0.5, -0.7, 0.3, 'LimeL')
bb(LX0, LX1 - 0.4, -6.0, 6.0, -0.75, -0.05, 'StoneL')
# cellar door (lit crack + grille) inside the vault
bb(LX0 - 0.05, LX0 + 0.25, -1.6, 1.6, zl, zl + 3.6, 'Door')
bb(LX0 + 0.25, LX0 + 0.35, -0.12, 0.12, zl + 0.1, zl + 3.4, 'Glow')
for zz in (zl + 1.0, zl + 2.6):
    bb(LX0 + 0.25, LX0 + 0.4, -1.5, 1.5, zz - 0.1, zz + 0.1, 'Metal')
bb(LX0 + 0.3, LX1 - 0.4, -2.2, 2.2, zl - 0.3, zl + 0.02, 'StoneD')  # vault floor
for s in (-1, 1):
    zb_ = gz(40.6, s * 21.0)
    end = steps_run(LX0 + 0.4, LX1, s * 6.0, s, 0.0, zb_, 0.95)
    # outer parapet stepping down with the flight
    n = 7
    for k in range(n):
        ya = s * 6.0 + (end - s * 6.0) * k / n
        yb = s * 6.0 + (end - s * 6.0) * (k + 1) / n
        zt = 1.0 - (0.0 - zb_) * (k + 0.5) / n
        bb(LX1 - 0.1, LX1 + 0.8, min(ya, yb), max(ya, yb), zb_ - 0.6, zt, 'StoneL' if k % 2 else 'StoneM')
    bb(LX1 - 0.1, LX1 + 0.8, s * 6.0 - 0.6 * s - 0.0, s * 6.0, -0.5, 1.0, 'StoneM')
bb(LX1 - 0.1, LX1 + 0.8, -6.0, 6.0, -0.6, 1.0, 'StoneM')
bb(LX1 - 0.2, LX1 + 0.9, -6.1, 6.1, 1.0, 1.25, 'LimeL')
sec('stairs')

# ------------------------------------------------------------------------------------------------ arcade
LANTERNS = []


def hang_lantern(x, y, ztop, drop=1.4):
    shell(frame((x, y, 0), (1, 0, 0), (0, -1, 0)), -0.05, 0.05, -0.05, 0.05, ztop - drop, ztop, 'Metal', top=False)
    z = ztop - drop
    if not V3:
        bb(x - 0.4, x + 0.4, y - 0.4, y + 0.4, z - 0.14, z, 'Metal')
    bb(x - 0.3, x + 0.3, y - 0.3, y + 0.3, z - 0.95, z - 0.14, 'Glow')
    LANTERNS.append((x, y, z - 0.5))


def balustrade(M, u0, u1, z0, v=0.0):
    """Stone balustrade between piers: rail, balusters, plinth."""
    wb(M, u0, u1, v - 0.35, v + 0.35, z0, z0 + 0.3, 'StoneM')
    wb(M, u0 - 0.05, u1 + 0.05, v - 0.45, v + 0.45, z0 + 1.15, z0 + 1.4, 'LimeL')
    n = int((u1 - u0) / (1.3 if V3 else 1.0))
    for k in range(n):
        u = u0 + (u1 - u0) * (k + 0.5) / n
        cyl((0, 0, 0), 0.22, 0.85, 'Lime', seg=4, r2=0.14, M=M @ T(u, v, z0 + 0.3) @ Rz(math.pi / 4))


def arcade_side(s):
    M = frame((0, s * AY, 0), (1, 0, 0), (0, s, 0))
    depth = 1.4
    # spandrel wall with arched openings + piers
    for k, xb in enumerate(BAYS):
        mid = abs(xb) < 1
        w = AW + (0.6 if mid else 0.0)
        sp = SPRING + (1.2 if mid and A else (0.9 if mid else 0.0))
        arch_fill(M, xb, w, sp, ATOP, -depth, 'Lime', y0=0.0)
        voussoirs(M, xb, w, sp, 0.85, 0.25, 0.0, n=3 if (V3 and s > 0) else 5)
        # balustrade or open where it steps down to the square
        drop = -gz(xb, s * AY)
        if not mid and drop > 1.3:
            if s < 0:
                balustrade(M, xb - w / 2 + 0.05, xb + w / 2 - 0.05, 0.0, v=-0.5)
            else:
                wb(M, xb - w / 2, xb + w / 2, -0.85, -0.15, 0.0, 1.15, 'Lime')
                wb(M, xb - w / 2 - 0.05, xb + w / 2 + 0.05, -0.95, -0.05, 1.15, 1.4, 'LimeL')
    for k, xp in enumerate(PX):
        end = k in (0, len(PX) - 1)
        pw = 2.6 if end else (2.6 if abs(xp) < 5 else 2.0)
        wb(M, xp - pw / 2, xp + pw / 2, -depth, 0.0, 0.0, SPRING + (1.2 if abs(xp) < 5 and A else 0), 'Lime')
        # base and impost blocks, quoins on the outer face
        shell(M, xp - pw / 2 - 0.15, xp + pw / 2 + 0.15, -depth - 0.1, 0.25, 0.0, 0.7, 'LimeD')
        zi = SPRING + (1.2 if abs(xp) < 5 and A else (0.9 if abs(xp) < 5 else 0))
        wb(M, xp - pw / 2 - 0.2, xp + pw / 2 + 0.2, -depth - 0.15, 0.3, zi - 0.4, zi, 'LimeL')
        zz = zi - 0.4 - 2.3
        c = 0
        while zz < zi - 0.6 and not (V3 and s > 0):
            h = min(1.15, zi - 0.4 - zz)
            if V3:
                fq(M, xp - pw / 2 + (0.0 if c % 2 else 0.25), xp + pw / 2 - (0.25 if c % 2 else 0.0), zz + 0.06,
                   zz + h - 0.06, 0.16, 'LimeL' if c % 2 else 'Lime')
            else:
                shell(M, xp - pw / 2 + (0.0 if c % 2 else 0.25), xp + pw / 2 - (0.25 if c % 2 else 0.0), 0.0, 0.16,
                      zz + 0.06, zz + h - 0.06, 'LimeL' if c % 2 else 'Lime')
            zz += h
            c += 1
    # cornice + string course
    wb(M, -37.3, 37.3, -depth - 0.1, 0.45, ATOP - 0.15, ATOP + 0.45, 'LimeL')
    wb(M, -37.3, 37.3, -0.2, 0.25, SPRING + 3.9 if A else SPRING + 3.6, SPRING + 4.1 if A else SPRING + 3.8, 'LimeD')
    # arcade floor slabs and ceiling with beams
    bb(-37.2, 37.2, s * HY, s * (AY - 1.4), -0.4, 0.02, 'Slab')
    yc0, yc1 = sorted((s * HY, s * (AY - depth)))
    bb(-37.2, 37.2, yc0, yc1, ATOP - 0.35, ATOP - 0.1, 'PlankD')
    for i_, xp in enumerate(PX):
        if V3 and s > 0 and i_ % 2:
            continue
        bb(xp - 0.25, xp + 0.25, yc0, yc1, ATOP - 0.85, ATOP - 0.35, 'Wood')
    for xb in BAYS:
        if abs(xb) > 1 and not (V3 and s > 0 and int(xb) % 16 == 0):
            hang_lantern(xb, s * (WALK_Y if V3 else AY - 2.6), ATOP - 0.85, 1.2)
    if V3:
        # nave wall facing the arcade walk: coursed ashlar, soot above the floor and under the arcade ceiling
        Mw = frame((0, s * HY, 0), (1, 0, 0), (0, s, 0))
        holes = [(-PORTAL_W / 2 - 0.9, PORTAL_W / 2 + 0.9, 0.0, ATOP)]
        if s < 0:
            holes.append((-34.8, -29.2, 0.0, 4.8))   # letter wall
        ashlar(Mw, -37.2, 37.2, 0.0, ATOP - 0.35, holes, blk=(2.6, 4.2) if s < 0 else (4.4, 6.4), seed=300 + s,
               grime=((0.0, 2.2, 'lo'), (ATOP - 2.4, ATOP - 0.35, 'hi')))
    # end arches (arcade ends at x = +-37)
    for e in (-1, 1):
        Mend = frame((e * 37.2, s * HY, 0), (0, s, 0), (e, 0, 0))
        w = 5.0 if V3 else 3.6
        cu = (AY - HY) / 2 + (0.3 if V3 else -0.2)
        if V3:
            ashlar(Mend, 0.0, AY - HY, 0.0, ATOP - 0.15, [(cu - w / 2 - 0.75, cu + w / 2 + 0.75, 0.0, SPRING - 0.6 + w / 2 + 0.75)],
                   blk=(2.2, 3.4), seed=320 + e * 3 + s, grime=((0.0, 2.2, 'lo'), (ATOP - 2.2, ATOP - 0.15, 'hi')),
                   quoin=(False, True) if s * e != 0 else (False, False))
        arch_fill(Mend, cu, w, SPRING - 0.6, ATOP, -1.0, 'Lime', y0=0.0)
        wb(Mend, 0.0, cu - w / 2, -1.0, 0.0, 0.0, SPRING - 0.6, 'Lime')
        wb(Mend, cu + w / 2, AY - HY, -1.0, 0.0, 0.0, SPRING - 0.6, 'Lime')
        voussoirs(Mend, cu, w, SPRING - 0.6, 0.7, 0.22, 0.0, n=3 if V3 else 5)
        wb(Mend, -0.2, AY - HY + 0.2, -1.1, 0.45, ATOP - 0.15, ATOP + 0.45, 'LimeL')
        if -gz(e * 37.2, s * 14) > 1.3 and e > 0:
            balustrade(Mend, cu - w / 2, cu + w / 2, 0.0, v=-0.5)


for s in (-1, 1):
    arcade_side(s)
sec('arcade')

# ------------------------------------------------------------------------------------------------ stalls


def crate(x, y, z, w, d, h, m='Plank', rz=0.0):
    box((x, y, z + h / 2), (w, d, h), m, rz=rz)
    box((x, y, z + h + 0.04), (w + 0.1, d + 0.1, 0.1), 'WoodD', rz=rz) if h > 1.05 else None


def goods(x0, x1, y, z, kind, seed, dirn):
    """Wares on a counter top between x0..x1 at depth y."""
    r = random.Random(seed)
    if kind == 'cloth':
        x = x0 + 0.4
        while x < x1 - 0.5:
            m = r.choice(['Navy', 'Ox', 'Teal', 'Ochre', 'Moss2', 'Canvas'])
            cyl((x, y, z + 0.3), 0.3, 1.3, m, seg=4, R=Rx(math.pi / 2) @ T(0, 0, -0.65))
            x += 0.9
        sheet(lambda u, v: Vector((x0 + 0.6 + u * 1.6, y + dirn * (0.55 + v * 0.2), z - v * 0.9 + 0.02)), 2, 2, 0.06,
              r.choice(['Ox', 'Teal']))
    elif kind == 'pots':
        x = x0 + 0.5
        while x < x1 - 0.4:
            hh = r.uniform(0.6, 1.1)
            cyl((x, y + r.uniform(-0.3, 0.3), z), 0.32, hh, 'Clay', seg=5, r2=0.2)
            x += 1.0
    elif kind == 'fruit':
        x = x0 + 0.7
        while x < x1 - 0.6:
            cyl((x, y, z), 0.55, 0.45, 'WoodL', seg=6, r2=0.65)
            ball((x, y, z + 0.5), 0.5, r.choice(['Apple', 'Green', 'Spice']), sc=(1, 1, 0.45), u=6, v=3)
            x += 1.7
    elif kind == 'furs':
        for k in range(2):
            xx = x0 + 0.8 + k * (x1 - x0 - 1) / 1.6
            sheet(lambda u, v, xx=xx: Vector((xx + u * 1.3, y - dirn * 0.3 + dirn * v * 0.9, z + 0.04 + 0.05 * k
                                                - max(0, v - 0.75) * 2.4)), 2, 3, 0.1, 'Fur')
    elif kind == 'metal':
        x = x0 + 0.6
        while x < x1 - 0.5:
            cyl((x, y, z), 0.45, 0.5, 'Copper', seg=6, r2=0.25)
            x += 1.35
    elif kind == 'spice':
        x = x0 + 0.5
        while x < x1 - 0.4:
            cyl((x, y, z), 0.35, 0.55, 'Canvas', seg=5, r2=0.3)
            cyl((x, y, z + 0.55), 0.3, 0.12, r.choice(['Spice', 'Apple', 'Green', 'Ochre']), seg=5, r2=0.05)
            x += 1.0


KINDS = ['cloth', 'pots', 'fruit', 'furs', 'metal', 'spice']


def arcade_stall(xb, s, seed):
    """Counter against the core wall facing the arcade walk, cloth valance on a rail, wares, a hanging sign."""
    r = random.Random(seed)
    yw = s * HY
    yf = s * (HY + (1.3 if FIX else 2.0))
    y0, y1 = sorted((yw, yf))
    x0, x1 = xb - 2.7, xb + 2.7
    bb(x0, x1, y0, y1, 0.0, 1.1, 'Plank')
    bb(x0 - 0.1, x1 + 0.1, y0 - 0.1 * s, y1 + 0.1, 1.1, 1.25, 'WoodL')
    for xx in (x0 + 0.1, x1 - 0.1):
        bb(xx - 0.12, xx + 0.12, yf - 0.12, yf + 0.12, 0.0, 4.2, 'Wood')
    bb(x0, x1, yf - 0.1, yf + 0.1, 4.0, 4.25, 'Wood')
    m1 = r.choice(['Navy', 'Ox', 'Teal', 'Ochre', 'Moss2'])
    sheet(lambda u, v: Vector((x0 + u * (x1 - x0), yf + s * 0.15, 4.2 - v * ((0.45 if FIX else 0.8) + 0.25 * (math.sin(u * math.pi * 4) > 0)))),
          4, 1, 0.06, m1)
    kind = KINDS[seed % len(KINDS)]
    goods(x0, x1, (yw + yf) / 2 + s * 0.2, 1.25, kind, seed, -s)
    if r.random() < 0.5:
        crate(x1 + 0.7, yw + s * 0.8, 0.0, 1.0, 1.0, 0.9, rz=0.2)
    if r.random() < 0.3:
        crate(x0 - 0.6, yw + s * 0.7, 0.0, 0.9, 0.9, 0.7, 'PlankD', rz=-0.15)


def letter_wall(xb, s):
    """Post-office pigeonholes under the arcade (Selma also runs the post)."""
    yw = s * HY
    x0, x1 = xb - 2.6, xb + 2.6
    bb(x0, x1, yw, yw + s * 0.8, 0.0, 4.4, 'Wood')
    for i in range(5):
        for j in range(3):
            cx = x0 + 0.6 + i * 1.0
            cz = 1.1 + j * 1.05
            if V3:
                Ml = frame((0, yw, 0), (1, 0, 0), (0, s, 0))
                fq(Ml, cx - 0.33, cx + 0.33, cz - 0.3, cz + 0.3, 0.82, 'Void')
                if (i * 7 + j * 3) % 3:
                    fq(Ml, cx - 0.25, cx + 0.2, cz - 0.27, cz - 0.05, 0.86, 'Paper')
                continue
            bb(cx - 0.33, cx + 0.33, yw + s * 0.78, yw + s * 0.84, cz - 0.3, cz + 0.3, 'Void')
            if (i * 7 + j * 3) % 3:
                bb(cx - 0.25, cx + 0.2, yw + s * 0.7, yw + s * 0.86, cz - 0.27, cz - 0.05, 'Paper')
    bb(x0 - 0.15, x1 + 0.15, yw, yw + s * 1.0, 4.4, 4.7, 'WoodD')
    bb(xb - 1.2, xb + 1.2, yw + s * 0.9, yw + s * 1.0, 3.9, 4.35, 'Gold')


seed = 0
for s in (-1, 1):
    for xb in BAYS:
        if abs(xb) < 1:
            continue
        seed += 1
        if s == -1 and xb < -30:
            letter_wall(xb, s)
            continue
        if s == 1 and (xb != -24 if V3 else abs(xb) != 24):
            continue
        if V3 and s == -1 and xb in (8.0, 16.0, 32.0):
            continue
        arcade_stall(xb, s, seed)
sec('arcade stalls')

# ------------------------------------------------------------------------------------------------ core walls
CORE_WIN = []   # clerestory windows (A)


def window(M, u, sill, w, h, v0=0.0, rich=True):
    sp = sill + h - w / 2
    prism([(u + w / 2, sill), (u + w / 2, sp)] + arc(w / 2, sp, 0.0, math.pi, 6, u)[1:-1] + [(u - w / 2, sp), (u - w / 2, sill)],
          0.15, 'Glow', M, y0=v0 - 0.6)
    shell(M, u - 0.07, u + 0.07, v0 - 0.5, v0 - 0.3, sill, sill + h - 0.2, 'Wood', top=False)
    if rich:
        voussoirs(M, u, w, sp, 0.45, 0.3, v0 - 0.1, n=3)
    wb(M, u - w / 2 - 0.5, u + w / 2 + 0.5, v0 - 0.2, v0 + 0.45, sill - 0.35, sill, 'LimeL')
    for e in (-1, 1):
        wb(M, u + e * (w / 2 + 0.2) - 0.2, u + e * (w / 2 + 0.2) + 0.2, v0 - 0.2, v0 + 0.15, sill, sp, 'LimeL')



def portal(M, u, w, sp, wall_d, deep=1.0, lamp=True, rich=True):
    """Grand round-arched portal: stepped reveals, jamb columns with capitals, voussoirs, open door leaves."""
    for k in range(2):
        ww = w + 1.2 * (k + 1)
        arch_fill(M, u, ww, sp, sp + ww / 2 + 0.4, deep * 0.5, 'Lime' if k == 0 else 'LimeL', y0=k * deep * 0.5)
        for e in (-1, 1):
            wb(M, u + e * (w / 2 + 0.6 * k), u + e * (w / 2 + 0.6 * (k + 1)), k * deep * 0.5, (k + 1) * deep * 0.5,
               0.0, sp, 'Lime' if k == 0 else 'LimeL')
    for e in ((-1, 1) if rich else ()):
        cyl((u + e * (w / 2 + 0.6), deep + 0.3, 0.0), 0.42, sp, 'LimeL', seg=8, M=M)
        wb(M, u + e * (w / 2 + 0.6) - 0.6, u + e * (w / 2 + 0.6) + 0.6, deep - 0.25, deep + 0.85, sp - 0.5, sp, 'LimeD')
        wb(M, u + e * (w / 2 + 0.6) - 0.6, u + e * (w / 2 + 0.6) + 0.6, deep - 0.25, deep + 0.85, 0.0, 0.6, 'LimeD')
    voussoirs(M, u, w + 2.4, sp, 1.0, 0.5, deep, n=11 if rich else 7, mats=('LimeL', 'Lime'), key='Gold', keyx=0.5)
    # open door leaves swung inwards
    for e in (-1, 1):
        hx = u + e * w / 2
        lw = w / 2 - 0.1
        a = e * 1.25
        cx = hx - e * math.cos(1.25) * lw / 2
        cy = -wall_d - math.sin(1.25) * lw / 2
        box((cx, cy, sp * 0.62), (lw, 0.25, sp * 1.24 - 0.2), 'Door', M, rz=-a)
        for zz in (1.4, sp * 0.95):
            box((cx, cy - 0.1 * 0, zz), (lw - 0.2, 0.32, 0.2), 'Metal', M, rz=-a)
    wb(M, u - w / 2, u + w / 2, -wall_d, deep, -0.05, 0.02, 'StoneL')
    if lamp:
        for e in (-1, 1):
            xx = u + e * (w / 2 + 2.4)
            wb(M, xx - 0.12, xx + 0.12, deep, deep + 1.2, sp + 0.6, sp + 0.8, 'Metal')
            wb(M, xx - 0.05, xx + 0.05, deep + 1.1, deep + 1.2, sp - 0.3, sp + 0.7, 'Metal')
            wb(M, xx - 0.32, xx + 0.32, deep + 0.85, deep + 1.45, sp - 1.25, sp - 0.4, 'Glow')
            wb(M, xx - 0.4, xx + 0.4, deep + 0.78, deep + 1.52, sp - 1.4, sp - 1.25, 'Metal')
            cyl((0, 0, 0), 0.5, 0.45, 'Metal', seg=4, r2=0.05, M=M @ T(xx, deep + 1.15, sp - 0.42) @ Rz(math.pi / 4))


def sun_disc(M, u, z, r, v=0.2):
    """Ornament: stone disc with a gilded sun (rays) - the hall's sign of the dawn market, not a religious symbol."""
    cyl((0, 0, 0), r, 0.4, 'LimeL', seg=16, M=M @ T(u, v, z) @ Rx(-math.pi / 2))
    cyl((0, 0, 0), r * 0.42, 0.55, 'Gold', seg=12, M=M @ T(u, v, z) @ Rx(-math.pi / 2))
    for k in range(8):
        a = 2 * math.pi * k / 8
        L = r * (0.95 if k % 2 == 0 else 0.75)
        p0 = M @ Vector((u + math.cos(a) * r * 0.45, v + 0.45, z + math.sin(a) * r * 0.45))
        p1 = M @ Vector((u + math.cos(a) * L, v + 0.45, z + math.sin(a) * L))
        beam(p0, p1, 0.22, 0.3, 'Gold', up=(M.col[1].x, M.col[1].y, M.col[1].z))


def rose(M, u, z, r, v=0.0):
    """Round window with radial tracery (lit)."""
    cyl((0, 0, 0), r, 0.15, 'Glow', seg=16, M=M @ T(u, v - 0.5, z) @ Rx(-math.pi / 2))
    ring_pts = []
    n = 16
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        ring_pts.append((u + math.cos(a) * (r + 0.7), z + math.sin(a) * (r + 0.7)))
    for k in range(n):
        a0 = 2 * math.pi * k / n
        a1 = 2 * math.pi * (k + 1) / n
        pts = [(u + math.cos(a0) * r, z + math.sin(a0) * r), (u + math.cos(a0) * (r + 0.75), z + math.sin(a0) * (r + 0.75)),
               (u + math.cos(a1) * (r + 0.75), z + math.sin(a1) * (r + 0.75)), (u + math.cos(a1) * r, z + math.sin(a1) * r)]
        prism(pts, 0.6, 'LimeL' if k % 2 else 'Lime', M, y0=-0.2)
    for k in range(8):
        a = math.pi * k / 8
        p0 = M @ Vector((u - math.cos(a) * r, v - 0.3, z - math.sin(a) * r))
        p1 = M @ Vector((u + math.cos(a) * r, v - 0.3, z + math.sin(a) * r))
        beam(p0, p1, 0.2, 0.25, 'LimeL', up=(M.col[1].x, M.col[1].y, M.col[1].z))
    cyl((0, 0, 0), r * 0.28, 0.5, 'LimeL', seg=8, M=M @ T(u, v - 0.4, z) @ Rx(-math.pi / 2))


def mask(M, u, z, v=0.0, seed=0):
    """Grotesque spout head (fantasy ram-beast, no religious symbol): face block, brow, dark eyes, snarling spout
    mouth, curled horns."""
    r = random.Random(seed)
    wb(M, u - 0.75, u + 0.75, v, v + 0.9, z - 0.9, z + 0.7, 'LimeD')
    wb(M, u - 0.85, u + 0.85, v + 0.6, v + 1.15, z + 0.25, z + 0.6, 'LimeL')       # brow
    for e in (-1, 1):
        wb(M, u + e * 0.38 - 0.17, u + e * 0.38 + 0.17, v + 0.88, v + 0.98, z - 0.05, z + 0.22, 'Soot')
        p0 = M @ Vector((u + e * 0.7, v + 0.5, z + 0.55))
        p1 = M @ Vector((u + e * 1.25, v + 0.8, z + 0.9))
        p2 = M @ Vector((u + e * 1.35, v + 1.1, z + 0.2))
        beam(p0, p1, 0.34, 0.34, 'LimeL')
    wb(M, u - 0.55, u + 0.55, v + 0.8, v + 1.5, z - 0.85, z - 0.2, 'LimeL')        # snout
    wb(M, u - 0.4, u + 0.4, v + 1.3, v + 1.55, z - 0.62, z - 0.4, 'Soot')         # mouth
    cyl((0, 0, 0), 0.16, 1.2, 'Metal', seg=4, M=M @ T(u, v + 1.2, z - 0.5) @ Rx(-math.pi / 2 + 0.25))


def pinnacle(M, u, z, w=0.9, h=2.6, v=0.0, mat_='LimeL', gold=False):
    wb(M, u - w / 2, u + w / 2, v - w / 2, v + w / 2, z, z + h * 0.45, mat_)
    cyl((0, 0, 0), w * 0.78, h * 0.55, mat_ if not gold else 'Lime', seg=4, r2=0.0, M=M @ T(u, v, z + h * 0.45) @ Rz(math.pi / 4))
    if gold:
        ball((u, v, z + h + 0.15), 0.32, 'Gold', u=6, v=4, M=M)


if A:
    # -------- A: long walls with clerestory, attic crown, corner turrets
    for s in (-1, 1):
        M = frame((0, s * HY, 0), (1, 0, 0), (0, s, 0))
        holes = [(-PORTAL_W / 2 - 0.0, PORTAL_W / 2, 0.0, PORTAL_SP + PORTAL_W / 2 + 0.3)]
        for xb in BAYS:
            if abs(xb) > 1:
                holes.append((xb - 1.3, xb + 1.3, 14.2, 18.4))
        wall(M, -HX, HX, -1.2, 0.0, 0.0, WALL_TOP, holes, 'Lime')
        arch_fill(M, 0.0, PORTAL_W, PORTAL_SP, PORTAL_SP + PORTAL_W / 2 + 0.3, -1.2, 'Lime', y0=0.0)
        for xb in BAYS:
            if abs(xb) > 1:
                arch_fill(M, xb, 2.6, 17.1, 18.4, -1.2, 'Lime', y0=0.0, seg=4)
                window(M, xb, 14.2, 2.6, 4.2, v0=0.0, rich=s < 0)
        # pilasters at piers above the arcade roof, string course, eaves cornice
        for xp in PX[1:-1]:
            shell(M, xp - 0.7, xp + 0.7, 0.0, 0.35, 13.6, WALL_TOP, 'LimeL', top=False)
        wb(M, -HX, HX, -0.1, 0.4, 13.4, 13.75, 'LimeD')
        # attic: blind arcade + cornice + crest
        wb(M, -HX - 0.3, HX + 0.3, -1.0, 0.5, WALL_TOP - 0.2, WALL_TOP + 0.4, 'LimeL')
        wb(M, -HX, HX, -1.0, 0.0, WALL_TOP + 0.4, 24.4, 'LimeL')
        for k in range(18):
            u = -HX + 2.0 + k * 4.0
            arch_fill(M, u, 2.6, 22.4, 23.9, 0.3, 'Lime', y0=0.0, seg=2)
            shell(M, u - 2.0, u - 1.3, 0.0, 0.3, WALL_TOP + 0.4, 23.9, 'Lime', top=False)
        shell(M, -HX, HX, 0.0, 0.06, WALL_TOP + 0.4, 22.4, 'LimeD', top=False, sides=False)
        wb(M, -HX - 0.3, HX + 0.3, -1.1, 0.55, 24.4, 24.9, 'LimeL')
        sec('A side walls+windows+attic')
        # crest: pinnacles every 4, scalloped cresting stones between
        for k in range(19):
            u = -HX + k * 4.0
            if abs(abs(u) - HX) < 0.1:
                continue
            pinnacle(M, u, 24.9, 0.9, 2.8, v=-0.3)
        for k in range(18 if s < 0 else 0):
            u = -HX + 2.0 + k * 4.0
            pts = [(u - 1.4, 24.9), (u + 1.4, 24.9), (u + 1.4, 25.4)] + arc(1.4, 25.4, 0.0, math.pi, 4, u)[1:-1] + [(u - 1.4, 25.4)]
            prism(pts, 0.5, 'LimeL', M, y0=-0.55)
            cyl((0, 0, 0), 0.45, 1.3, 'Lime', seg=4, r2=0.0, M=M @ T(u, -0.3, 25.4) @ Rz(math.pi / 4))
        sec('A crest')
        # grotesque spouts under the attic cornice at the piers
        for i, xp in enumerate(PX[1:-1]):
            if abs(xp) > 2 and i % 2 == 0 and s < 0:
                mask(M, xp, WALL_TOP - 1.0 + 0.0, v=0.35, seed=i * 3 + (s > 0))
        sec('A masks')
        # middle porch frontispiece above the passage arch
        Mp = frame((0, s * AY, 0), (1, 0, 0), (0, s, 0))
        pts = [(-5.2, ATOP + 0.45), (5.2, ATOP + 0.45), (5.2, 14.4), (0.0, 18.6), (-5.2, 14.4)]
        prism(pts, 1.4, 'Lime', Mp, y0=-1.4)
        for e in (-1, 1):
            beam(Mp @ Vector((e * 5.6, 0.25, 14.0)), Mp @ Vector((0, 0.25, 18.9)), 0.5, 0.9, 'LimeL',
                 up=(0, s, 0))
            pinnacle(Mp, e * 5.2, ATOP + 0.45, 1.0, 3.4, v=-0.3)
        pinnacle(Mp, 0.0, 18.9, 1.0, 3.2, v=-0.4, gold=True)
        sun_disc(Mp, 0.0, 14.6, 1.7, v=0.0)
        wb(Mp, -5.2, 5.2, -1.4, 0.1, ATOP + 0.45, ATOP + 0.7, 'LimeL')
    sec('A porches')
    # end walls: portals, rose (west), lunette gable with sun clock above the attic
    for e in (-1, 1):
        M = frame((e * HX, 0, 0), (0, e, 0), (e, 0, 0))   # u along y (mirrored on the east)
        w_ = PORTAL_W + (1.0 if e < 0 else 0.0)
        holes = [(-w_ / 2, w_ / 2, 0.0, PORTAL_SP + w_ / 2 + 0.3), (-2.9, 2.9, 11.6, 17.4)]
        wall(M, -HY, HY, -1.2, 0.0, 0.0, WALL_TOP, holes, 'Lime')
        arch_fill(M, 0.0, w_, PORTAL_SP, PORTAL_SP + w_ / 2 + 0.3, -1.2, 'Lime', y0=0.0)
        prism([(2.9, 11.6), (2.9, 17.4), (-2.9, 17.4), (-2.9, 11.6)] + arc(2.6, 14.5, math.pi, -math.pi, 16)[1:-1],
              1.2, 'Lime', M, y0=-1.2)
        portal(M, 0.0, w_, PORTAL_SP, 1.2, deep=1.0 if e < 0 else 0.6, lamp=e < 0, rich=e < 0)
        if e < 0:
            rose(M, 0.0, 14.5, 2.6, v=0.0)
        else:
            cyl((0, 0, 0), 2.6, 0.15, 'Glow', seg=12, M=M @ T(0, -0.5, 14.5) @ Rx(-math.pi / 2))
            cyl((0, 0, 0), 3.2, 0.5, 'LimeL', seg=12, M=M @ T(0, -0.3, 14.5) @ Rx(-math.pi / 2))
            for k in range(2):
                box((0, -0.1, 14.5), (5.2, 0.4, 0.3), 'LimeL', M=M, R=Ry(math.pi / 2 * k))
        # attic over the end and the lunette gable with a sun clock
        wb(M, -HY - 0.3, HY + 0.3, -1.0, 0.5, WALL_TOP - 0.2, WALL_TOP + 0.4, 'LimeL')
        wb(M, -HY, HY, -1.0, 0.0, WALL_TOP + 0.4, 24.4, 'LimeL')
        for u in (-8.6, 8.6):
            arch_fill(M, u, 2.8, 22.2, 23.8, 0.3, 'Lime', y0=0.0, seg=4)
            shell(M, u - 1.4, u + 1.4, 0.0, 0.08, WALL_TOP + 0.4, 22.2, 'LimeD', top=False, sides=False)
        wb(M, -HY - 0.3, HY + 0.3, -1.1, 0.55, 24.4, 24.9, 'LimeL')
        lun = [(5.4, 24.9), (5.4, 28.8)] + arc(5.4, 28.8, 0.0, math.pi, 12)[1:-1] + [(-5.4, 28.8), (-5.4, 24.9)]
        prism(lun, 1.2, 'LimeL', M, y0=-1.0)
        lun2 = [(6.0, 28.8)] + arc(6.0, 28.8, 0.0, math.pi, 12)[1:-1] + [(-6.0, 28.8)] + \
               arc(5.3, 28.8, math.pi, 0.0, 12)[1:-1]
        prism(lun2 + [(5.3, 28.8)], 0.5, 'Lime', M, y0=0.15)
        for e2 in (-1, 1):
            pinnacle(M, e2 * 5.9, 24.9, 1.1, 3.8, v=-0.3)
            for k in range(2):  # crest pinnacles on the end attic
                pinnacle(M, e2 * (8.0 + k * 2.6), 24.9, 0.9, 2.8, v=-0.3)
        if e < 0:
            # sun clock: lit dial with gilded hands in the lunette
            cyl((0, 0, 0), 2.9, 0.5, 'LimeD', seg=16, M=M @ T(0, 0.15, 29.0) @ Rx(-math.pi / 2))
            cyl((0, 0, 0), 2.4, 0.62, 'Dial', seg=16, M=M @ T(0, 0.15, 29.0) @ Rx(-math.pi / 2))
            for k in range(12):
                a = 2 * math.pi * k / 12
                shell(M, math.cos(a) * 2.0 - 0.12, math.cos(a) * 2.0 + 0.12, 0.7, 0.8, 29.0 + math.sin(a) * 2.0 - 0.12,
                      29.0 + math.sin(a) * 2.0 + 0.12, 'Metal', top=False, sides=False)
            beam(M @ Vector((0, 0.9, 29.0)), M @ Vector((0.9, 0.9, 30.4)), 0.22, 0.12, 'Gold', up=(e, 0, 0))
            beam(M @ Vector((0, 0.9, 29.0)), M @ Vector((-1.4, 0.95, 28.4)), 0.18, 0.12, 'Gold', up=(e, 0, 0))
        else:
            cyl((0, 0, 0), 2.6, 0.4, 'LimeD', seg=12, M=M @ T(0, 0.15, 29.0) @ Rx(-math.pi / 2))
            cyl((0, 0, 0), 1.1, 0.55, 'Gold', seg=8, M=M @ T(0, 0.15, 29.0) @ Rx(-math.pi / 2))
        pinnacle(M, 0.0, 34.6, 1.0, 3.6, v=-0.3, gold=True)
        # gold frieze over the portal: a merchant's balance (scales)
        zf = PORTAL_SP + w_ / 2 + 2.0
        wb(M, -4.0, 4.0, 0.0, 0.5, zf - 0.6, zf + 0.6, 'LimeD')
        wb(M, -0.12, 0.12, 0.5, 0.75, zf - 0.5, zf + 0.5, 'Gold')
        wb(M, -1.6, 1.6, 0.5, 0.75, zf + 0.3, zf + 0.45, 'Gold')
        for e2 in (-1, 1):
            cyl((0, 0, 0), 0.5, 0.15, 'Gold', seg=6, M=M @ T(e2 * 1.5, 0.65, zf - 0.35))
    sec('A ends')
    # corner turrets (corbelled out at the core corners) with needle spires
    for ex in (-1, 1):
        for ey in (-1, 1):
            cx, cy = ex * (HX - 0.2), ey * HY
            cyl((cx, cy, 11.0), 0.9, 3.0, 'LimeD', seg=8, r2=2.6)
            for k in range(2):  # corbel rings
                cyl((cx, cy, 12.0 + k * 1.2), 1.5 + k * 0.8, 0.3, 'LimeL', seg=8)
            cyl((cx, cy, 14.0), 2.6, 12.6, 'Lime', seg=8)
            for zz in (22.6,):
                cyl((cx, cy, zz), 2.75, 0.3, 'LimeL', seg=8)
            for k in range(8):  # lit slit windows on the four outward faces
                a = 2 * math.pi * (k + 0.5) / 8
                if math.cos(a) * ex < -0.2 and math.sin(a) * ey < -0.2:
                    continue
                if k % 2:
                    continue
                px, py = cx + math.cos(a) * 2.52, cy + math.sin(a) * 2.52
                box((px, py, 20.8), (0.35, 0.5, 1.6), 'Glow', rz=a)
            # gallery with merlons
            cyl((cx, cy, 26.6), 3.2, 0.5, 'LimeL', seg=8)
            for k in range(0, 8, 2):
                a = 2 * math.pi * (k + 0.5) / 8
                box((cx + math.cos(a) * 2.95, cy + math.sin(a) * 2.95, 27.6), (1.1, 0.5, 1.6), 'LimeL', rz=a + math.pi / 2)
            cyl((cx, cy, 27.1), 2.7, 1.6, 'Lime', seg=8)
            cyl((cx, cy, 28.7), 3.1, 0.4, 'SpireEdge', seg=8)
            cyl((cx, cy, 29.1), 2.9, 10.5, 'Spire', seg=8, r2=0.15)
            cyl((cx, cy, 39.4), 0.12, 1.2, 'Gold', seg=4)
            ball((cx, cy, 40.4), 0.4, 'Gold', u=6, v=4)
            cyl((cx, cy, 40.7), 0.06, 1.4, 'Gold', seg=4)
    sec('core A')
    # roof behind the attic: slate rows, ridge, named dach_*
    rz0, rz1 = WALL_TOP, 27.6
    for s in (-1, 1):
        n = 10
        for k in range(n):
            y_a = s * (IY + 0.4 - (IY + 0.4) * k / n)
            y_b = s * (IY + 0.4 - (IY + 0.4) * (k + 1.25) / n)
            za = rz0 + (rz1 - rz0) * k / n
            zb = rz0 + (rz1 - rz0) * (k + 1.25) / n
            p = [Vector((-HX + 0.5, y_a, za)), Vector((HX - 0.5, y_a, za)), Vector((HX - 0.5, y_b, zb)), Vector((-HX + 0.5, y_b, zb))]
            bm = bmf('Roof' if k % 2 else 'RoofB')
            off = Vector((0, 0, 0.22))
            vs = [bm.verts.new(q) for q in p] + [bm.verts.new(q + off) for q in p]
            bm.faces.new((vs[4], vs[5], vs[6], vs[7]))
            bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
    bb(-HX + 0.5, HX - 0.5, -0.5, 0.5, rz1 - 0.1, rz1 + 0.55, 'RoofEdge')
    sec('roof A')
else:
    # -------- B: wings under a catslide roof with dormers, stepped gables, central clock tower
    RIDGE = 32.0 if V3 else 31.0
    EAVE_Y, EAVE_Z = AY + 0.6, 14.4
    SL = (RIDGE - EAVE_Z) / EAVE_Y           # main roof slope
    XR, CW = 25.5, 7.3                       # v03 cross gable over the middle passage: ridge height, half width
    CP = (XR - EAVE_Z) / CW

    def xv(y):
        """Valley between the main roof and the cross-gable roof: half width of the cut at |y|."""
        return max(0.0, (XR - RIDGE + SL * abs(y)) / CP)

    def roof_z(y):
        return RIDGE - (RIDGE - EAVE_Z) * abs(y) / EAVE_Y

    # inner nave walls (y = +-11) up to the roof, with a passage portal in the middle
    for s in (-1, 1):
        M = frame((0, s * HY, 0), (1, 0, 0), (0, s, 0))
        holes = [(-PORTAL_W / 2, PORTAL_W / 2, 0.0, PORTAL_SP + PORTAL_W / 2 + 0.3)]
        wall(M, -HX, HX, -1.2, 0.0, 0.0, roof_z(HY) - 0.3, holes, 'Lime')
        arch_fill(M, 0.0, PORTAL_W, PORTAL_SP, PORTAL_SP + PORTAL_W / 2 + 0.3, -1.2, 'Lime', y0=0.0)
        voussoirs(M, 0.0, PORTAL_W, PORTAL_SP, 0.8, 0.25, 0.0, n=9)
        # upper gallery over the arcade: timber frame on plaster, lit windows
        Mo = frame((0, s * AY, 0), (1, 0, 0), (0, s, 0))
        wb(Mo, -37.2, 37.2, -1.0, 0.0, ATOP + 0.45, EAVE_Z, 'Plaster')
        wb(Mo, -37.3, 37.3, -1.0, 0.25, ATOP + 0.45, ATOP + 0.95, 'Wood')
        wb(Mo, -37.3, 37.3, -1.0, 0.25, EAVE_Z - 0.5, EAVE_Z, 'Wood')
        for k in range(37):
            u = -36.0 + k * 2.0
            if (s > 0 and (k % 2 or V3)) or (V3 and k % 2):
                continue
            if V3 and abs(u) < CW + 0.3:   # behind the cross gable
                continue
            shell(Mo, u - 0.22, u + 0.22, 0.0, 0.22, ATOP + 0.95, EAVE_Z - 0.5, 'Wood', top=False)
        for k, xb in enumerate(BAYS):
            if abs(xb) < 1:
                continue
            for e in (-1, 1):
                xx = xb + e * 2.0
                shell(Mo, xx - 0.75, xx + 0.75, 0.0, 0.08, ATOP + 1.7, ATOP + 3.5, 'Glow' if (k + e) % 3 else 'Void', top=False, sides=False)
                if s < 0 and V3:
                    fq(Mo, xx - 0.07, xx + 0.07, ATOP + 1.7, ATOP + 3.5, 0.16, 'Wood')
                    fq(Mo, xx - 0.95, xx + 0.95, ATOP + 1.5, ATOP + 1.75, 0.3, 'Wood')
                elif s < 0:
                    shell(Mo, xx - 0.06, xx + 0.06, 0.08, 0.2, ATOP + 1.7, ATOP + 3.5, 'Wood', top=False)
                    shell(Mo, xx - 0.95, xx + 0.95, 0.0, 0.4, ATOP + 1.55, ATOP + 1.75, 'Wood')
            # braces
            for e in ((-1, 1) if s < 0 else ()):
                beam(Mo @ Vector((xb + e * 4.0, 0.12, ATOP + 0.95)), Mo @ Vector((xb + e * 3.0, 0.12, EAVE_Z - 0.5)),
                     0.3, 0.3, 'Wood', up=(0, s, 0))
        # brackets under the eaves
        for xp in (PX if not (V3 and s > 0) else ()):
            if V3 and abs(xp) < CW:
                continue
            beam(Mo @ Vector((xp, 0.0, EAVE_Z - 1.6)), Mo @ Vector((xp, 0.9, EAVE_Z - 0.1)), 0.35, 0.35, 'Wood',
                 up=(1, 0, 0))
    # catslide roof over nave + arcades (two wings, broken by the tower), slate rows with eave overhang
    def roof_row(p, k):
        bm = bmf('Roof' if k % 2 else 'RoofB')
        off = Vector((0, 0, 0.25))
        vs = [bm.verts.new(q) for q in p] + [bm.verts.new(q + off) for q in p]
        bm.faces.new((vs[4], vs[5], vs[6], vs[7]))
        bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
        bc = bmf('RoofCeil')   # underside seen from the nave: dark boarding
        f = bc.faces.new([bc.verts.new(q) for q in p])
        FIXN.append(('RoofCeil', f, Vector((0, 0, -1))))

    for s in ((-1, 1) if V3 else ()):
        n = 14
        for k in range(n):
            y_a = s * (EAVE_Y + 0.8 - (EAVE_Y + 0.8) * k / n)
            y_b = s * (EAVE_Y + 0.8 - (EAVE_Y + 0.8) * (k + 1.25) / n)
            za, zb = roof_z(y_a) - (0.6 if k == 0 else 0.0), roof_z(y_b)
            ca, cb = xv(y_a), xv(y_b)
            if ca <= 0 and cb <= 0:
                roof_row([Vector((-37.0, y_a, za)), Vector((37.0, y_a, za)), Vector((37.0, y_b, zb)), Vector((-37.0, y_b, zb))], k)
            else:   # cut along the valleys of the cross gable
                roof_row([Vector((-37.0, y_a, za)), Vector((-ca, y_a, za)), Vector((-cb, y_b, zb)), Vector((-37.0, y_b, zb))], k)
                roof_row([Vector((ca, y_a, za)), Vector((37.0, y_a, za)), Vector((37.0, y_b, zb)), Vector((cb, y_b, zb))], k)
        bb(-37.0, 37.0, -0.5, 0.5, RIDGE - 0.1, RIDGE + 0.55, 'RoofEdge') if s > 0 else None
        # cross-gable roof: two triangular planes from the ridge down to the valleys, ridge cap
        yr, yg = (RIDGE - XR) / SL, AY - 0.6
        for e in (-1, 1):
            p = [Vector((0, s * yr, XR)), Vector((0, s * yg, XR)), Vector((e * xv(yg), s * yg, roof_z(yg)))]
            for mname, off in (('RoofB', 0.25), ('RoofCeil', 0.0)):
                bm = bmf(mname)
                bm.faces.new([bm.verts.new(q + Vector((0, 0, off))) for q in p])
        bb(-0.45, 0.45, *sorted((s * yr, s * yg)), XR - 0.1, XR + 0.5, 'RoofEdge')
    for s in ((-1, 1) if not V3 else ()):
        for (xa, xb_) in ((-37.0, -7.0), (7.0, 37.0)):
            n = 14
            for k in range(n):
                y_a = s * (EAVE_Y + 0.8 - (EAVE_Y + 0.8) * k / n)
                y_b = s * (EAVE_Y + 0.8 - (EAVE_Y + 0.8) * (k + 1.25) / n)
                za, zb = roof_z(y_a) - (0.6 if k == 0 else 0.0), roof_z(y_b)
                p = [Vector((xa, y_a, za)), Vector((xb_, y_a, za)), Vector((xb_, y_b, zb)), Vector((xa, y_b, zb))]
                bm = bmf('Roof' if k % 2 else 'RoofB')
                off = Vector((0, 0, 0.25))
                vs = [bm.verts.new(q) for q in p] + [bm.verts.new(q + off) for q in p]
                bm.faces.new((vs[4], vs[5], vs[6], vs[7]))
                bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
                bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
            bb(xa, xb_, -0.5, 0.5, RIDGE - 0.1, RIDGE + 0.55, 'RoofEdge')
    # dormers (3 per wing per side)
    for s in (-1, 1):
        for xd in ((-28.0, -16.0, 16.0, 28.0) if s < 0 else (() if V3 else (-22.0, 22.0))):
            ydm = 14.6 if V3 else 12.6
            yf = s * ydm
            zb_ = roof_z(ydm)
            Md = frame((xd, yf, 0), (1, 0, 0), (0, s, 0))
            if V3:
                # front wall only, cheeks follow the roof: nothing hangs below the roof into the nave
                dback = 3.9 / SL
                wb(Md, -1.7, 1.7, -0.6, 0.0, zb_ - 0.5, zb_ + 3.6, 'Plaster')
                for e in (-1, 1):
                    bm = bmf('Plaster')
                    q = [Md @ Vector((e * 1.6, 0.0, zb_ - 0.3)), Md @ Vector((e * 1.6, 0.0, zb_ + 3.6)),
                         Md @ Vector((e * 1.6, -dback, zb_ + 3.6))]
                    f = bm.faces.new([bm.verts.new(v_) for v_ in q])
                    FIXN.append(('Plaster', f, Md.to_3x3() @ Vector((e, 0, 0))))
            else:
                wb(Md, -1.7, 1.7, -3.6, 0.0, zb_ - 0.5, zb_ + 3.6, 'Plaster')
            wb(Md, -1.85, -1.45, -0.1, 0.2, zb_ - 0.2, zb_ + 3.6, 'Wood')
            wb(Md, 1.45, 1.85, -0.1, 0.2, zb_ - 0.2, zb_ + 3.6, 'Wood')
            wb(Md, -1.0, 1.0, 0.0, 0.1, zb_ + 0.6, zb_ + 3.0, 'Glow')
            shell(Md, -1.3, 1.3, 0.0, 0.45, zb_ + 0.35, zb_ + 0.6, 'Wood')
            for e in (-1, 1):
                beam(Md @ Vector((e * 2.3, 0.3, zb_ + 3.5)), Md @ Vector((0, 0.3, zb_ + 5.4)), 0.25, 0.4, 'RoofEdge',
                     up=(0, s, 0))
                pts = [(0.0, 0.0), (2.4, 0.0), (2.4, 0.3), (0.0, 0.3)]
                # roof planes of the dormer
                p0 = Md @ Vector((e * 2.3, 0.4, zb_ + 3.5))
                p1 = Md @ Vector((0, 0.4, zb_ + 5.4))
                dd = 5.4 / SL if V3 else 4.5
                p2 = Md @ Vector((0, -dd, zb_ + 5.4))
                p3 = Md @ Vector((e * 2.3, -dd, zb_ + 3.5))
                bm = bmf('RoofB')
                off = Vector((0, 0, 0.25))
                vs = [bm.verts.new(q) for q in (p0, p1, p2, p3)] + [bm.verts.new(q + off) for q in (p0, p1, p2, p3)]
                bm.faces.new((vs[4], vs[5], vs[6], vs[7]))
                bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
                bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
            prism([(-1.7, zb_ + 3.6), (1.7, zb_ + 3.6), (0.0, zb_ + 5.2)], 0.3, 'Plaster', Md, y0=-0.3)
            shell(Md, -0.12, 0.12, 0.0, 0.22, zb_ + 3.6, zb_ + 5.1, 'Wood', top=False)
    sec('core B walls, roof, dormers')

    def copings(M, steps, pin):
        """Coping slabs on each step of a stepped gable; pin(u) -> pinnacle on that step or not."""
        for i in range(0, len(steps) - 1, 2):
            u, z = steps[i + 1]
            u0 = steps[i + 2][0] if i + 2 < len(steps) else 0.0
            for sg in (-1, 1):
                lo, hi = sorted((sg * u0, sg * (u + 0.2)))
                wb(M, lo, hi, -1.35, 0.35, z, z + 0.35, 'LimeL')
                if pin(u):
                    pinnacle(M, sg * (u - 0.4), z + 0.35, 0.85, 2.4, v=-0.5)

    def gable_ashlar(M, steps, z_base, holes, seed, blk=(2.2, 3.6)):
        """Ashlar on a stepped gable face, one run per step level (rows fit the step heights), soot under copings."""
        levels = [(steps[0][0], z_base, steps[0][1])] + [(steps[i][0], steps[i][1], steps[i + 1][1])
                                                          for i in range(1, len(steps) - 1, 2)]
        for j, (u, za, zb) in enumerate(levels):
            if zb - za < 0.6:
                continue
            ashlar(M, -u, u, za, zb, holes, blk=blk, seed=seed + j, quoin=(True, True),
                   grime=((zb - 1.3, zb, 'hi'),), row=(zb - za) / max(1, round((zb - za) / 1.2)))

    if V3:
        # stepped cross gables over the middle passage (they close the old gap in the roof beside the tower)
        CG = [(CW, EAVE_Z), (5.4, EAVE_Z), (5.4, 18.1), (3.5, 18.1), (3.5, 21.6), (1.6, 21.6), (1.6, 26.4), (0.0, 26.4)]
        for s in (-1, 1):
            Mg = frame((0, s * AY, 0), (1, 0, 0), (0, s, 0))
            poly = [(-CW, ATOP + 0.45), (CW, ATOP + 0.45)] + CG + [(-u, z) for (u, z) in reversed(CG)][1:]
            prism(poly, 1.2, 'Lime', Mg, y0=-1.2)
            copings(Mg, CG, (lambda u: 3.0 < u < 6.0) if s < 0 else (lambda u: False))
            wb(Mg, -2.0, 2.0, -1.35, 0.35, 26.4, 26.8, 'LimeL')
            pinnacle(Mg, 0.0, 26.8, 1.1, 3.2, v=-0.5, gold=s < 0)
            wb(Mg, -CW - 0.3, CW + 0.3, -1.3, 0.45, ATOP + 0.45, ATOP + 0.85, 'LimeL')
            if s < 0:
                sun_disc(Mg, 0.0, 19.8, 1.6, v=0.1)
                for u in (-3.6, 3.6):
                    window(Mg, u, 10.9, 1.6, 2.8, v0=0.65, rich=False)
                holes = [(-2.5, 2.5, 18.0, 21.6), (-5.1, -2.1, 10.5, 14.0), (2.1, 5.1, 10.5, 14.0)]
            else:
                window(Mg, 0.0, 14.8, 2.0, 3.2, v0=0.65, rich=False)
                holes = [(-1.7, 1.7, 14.4, 18.3)]
            gable_ashlar(Mg, CG, ATOP + 0.85, holes, 400 + s * 10, blk=(2.0, 3.2) if s < 0 else (3.0, 4.4))
        sec('B cross gables')
    # stepped gables at both ends (cover nave + arcades), portal, windows, pinnacles on the steps
    for e in (-1, 1):
        M = frame((e * 37.2, 0, 0), (0, e, 0), (e, 0, 0))
        w_ = PORTAL_W + (1.0 if e < 0 else 0.0)
        steps = [(17.4, 14.4), (14.6, 14.4), (14.6, 17.6), (11.8, 17.6), (11.8, 20.8), (9.0, 20.8), (9.0, 24.0),
                 (6.2, 24.0), (6.2, 27.2), (3.4, 27.2), (3.4, 30.4), (0.0, 30.4)]
        if V3:   # wider arcades: five 3.4 steps of 3.7 rise, every step clears the roof behind it
            steps = [(EAVE_Y, EAVE_Z)]
            for k in range(5):
                u, z = EAVE_Y - 3.4 * (k + 1), EAVE_Z + 3.7 * (k + 1)
                steps += [(u, steps[-1][1]), (u, z)]
            steps += [(0.0, steps[-1][1])]
        GTOP = steps[-1][1]
        outline = [(-u, z) for (u, z) in steps] + [(u, z) for (u, z) in reversed(steps)]
        # gable above the arcade cornice level
        gpts = [(17.4, ATOP + 0.45)] + [(u, z) for (u, z) in reversed(steps)][::1]
        poly = [(-EAVE_Y, ATOP + 0.45), (EAVE_Y, ATOP + 0.45)] + steps + [(-u, z) for (u, z) in reversed(steps)][1:]
        prism(poly, 1.2, 'Lime', M, y0=-1.2)
        for (u, z) in steps[1::2]:
            for sg in (-1, 1):
                wb(M, sg * u - 0.1 * sg - (2.9 if sg > 0 else -0.1) * 0 - 0.15, sg * u + 0.15, -1.3, 0.35, z - 0.05, z + 0.3, 'LimeL') if False else None
        for i in range(0, len(steps) - 1, 2):
            u, z = steps[i + 1]
            u0 = steps[i + 2][0] if i + 2 < len(steps) else 0.0
            for sg in (-1, 1):
                lo, hi = sorted((sg * u0, sg * (u + 0.2)))
                wb(M, lo, hi, -1.35, 0.35, z, z + 0.35, 'LimeL')
                if u > (5 if V3 else 3) and (e < 0 or u < 10):
                    pinnacle(M, sg * (u - 0.4), z + 0.35, 0.85, 2.4, v=-0.5)
        wb(M, -3.6, 3.6, -1.35, 0.35, GTOP, GTOP + 0.4, 'LimeL')
        pinnacle(M, 0.0, GTOP + 0.4, 1.2, 3.6, v=-0.5, gold=True)
        # lower end wall of the nave with portal + upper windows + round window in the gable
        holes = [(-w_ / 2, w_ / 2, 0.0, PORTAL_SP + w_ / 2 + 0.3)]
        Mi = frame((e * (HX + 1.2), 0, 0), (0, e, 0), (e, 0, 0))
        wall(Mi, -HY, HY, -1.2, 0.0, 0.0, ATOP + 0.45, holes, 'Lime', dado=(2.4, 'StoneM') if FIX and not V3 else None)
        arch_fill(Mi, 0.0, w_, PORTAL_SP, PORTAL_SP + w_ / 2 + 0.3, -1.2, 'Lime', y0=0.0)
        portal(Mi, 0.0, w_, PORTAL_SP, 1.2, deep=1.0 if e < 0 else 0.6, lamp=e < 0, rich=e < 0)
        RZ, TWZ, EWZ = (22.6, 28.0, 20.0) if V3 else (22.0, 26.0, 19.6)
        for u in (-7.5, 7.5):
            window(M, u, ATOP + 2.0, 2.2, 3.8, v0=0.65 if FIX else 0.0, rich=not (V3 and e > 0))
        if e < 0:
            rose(M, 0.0, RZ, 2.4, v=0.6 if FIX else 0.0)
        else:
            window(M, 0.0, EWZ, 2.4, 4.4, v0=0.65 if FIX else 0.0)
        if not (FIX and e > 0):
            window(M, 0.0, TWZ, 1.5, 2.4, v0=0.65 if FIX else 0.0)
        wb(M, -EAVE_Y, EAVE_Y, -1.3, 0.4, ATOP - 0.15, ATOP + 0.45, 'LimeL')
        if V3:
            gh = [(u - 1.75, u + 1.75, ATOP + 1.6, ATOP + 6.4) for u in (-7.5, 7.5)]
            gh += [(-3.3, 3.3, RZ - 3.3, RZ + 3.3), (-1.3, 1.3, TWZ - 0.4, TWZ + 2.9)] if e < 0 else \
                  [(-1.9, 1.9, EWZ - 0.4, EWZ + 5.0)]
            gable_ashlar(M, steps, ATOP + 0.45, gh, 500 + e * 20, blk=(2.2, 3.6) if e < 0 else (3.2, 4.8))
            pw = w_ / 2 + 1.3
            ashlar(Mi, -HY, HY, 0.0, ATOP - 0.15, [(-pw, pw, 0.0, ATOP)], blk=(2.0, 3.2), seed=520 + e,
                   grime=((0.0, 2.2, 'lo'), (ATOP - 2.2, ATOP - 0.15, 'hi')))
        zf = PORTAL_SP + w_ / 2 + 1.6
        wb(Mi, -3.4, 3.4, 0.0, 0.5, zf - 0.55, zf + 0.55, 'LimeD')
        wb(Mi, -0.12, 0.12, 0.5, 0.75, zf - 0.45, zf + 0.45, 'Gold')
        wb(Mi, -1.5, 1.5, 0.5, 0.75, zf + 0.25, zf + 0.4, 'Gold')
        for e2 in (-1, 1):
            cyl((0, 0, 0), 0.45, 0.15, 'Gold', seg=8, M=Mi @ T(e2 * 1.4, 0.65, zf - 0.32))
        # quoins on the gable corners
        for sg in ((-1, 1) if not V3 else ()):
            zz = 0.0
            c = 0
            while zz < ATOP - 0.4:
                wb(M, sg * 17.4 - sg * (1.3 if c % 2 else 0.8), sg * 17.4 + sg * 0.05, -0.2, 0.18, zz + 0.06, zz + 1.1, 'LimeL')
                zz += 1.16
                c += 1
    sec('B gables')
    # gables of the wing roofs against the tower faces are hidden by the tower; tower:
    TW = 7.0
    TB, TT = 14.0, (42.5 if V3 else 40.0)
    # v03: the arch must stay under its wall top (it used to poke through as stray planes), the shaft starts on the
    # crossing ceiling instead of hanging 3 studs below it, windows / string courses / clocks clear the higher roof
    TSP = (TB + 3.0 - (IY - 0.1) - 1.1) if V3 else 8.6
    TZ0 = TB + 3.0 if V3 else TB
    WZ0, WZ1, SCZ, CZ = (27.6, 32.2, (26.8, 33.4), 37.6) if V3 else (24.0, 28.6, (22.0, 30.0), 34.8)
    for e in (-1, 1):  # transverse arches inside the crossing carrying the tower
        Mx = frame((e * TW, -IY, 0), (0, 1, 0), (e, 0, 0))
        arch_fill(Mx, IY, 2 * IY - 0.2, TSP, TB + 3.0, -1.6, 'Lime', y0=0.8)
        voussoirs(Mx, IY, 2 * IY - 0.2, TSP, 1.0, 0.2, 0.8, n=7 if V3 else 9)
    bb(-TW, TW, -IY, IY, TB + 2.6, TB + 3.0, 'RoofCeil')
    for k in range(6):
        bb(-TW, TW, -IY + 1.6 + k * 3.3 - 0.3, -IY + 1.6 + k * 3.3 + 0.3, TB + 2.0, TB + 2.6, 'Truss' if V3 else 'Wood')
    # shaft
    for (o, t, n, L) in (((-TW, -TW, 0), (1, 0, 0), (0, -1, 0), 2 * TW), ((TW, -TW, 0), (0, 1, 0), (1, 0, 0), 2 * TW),
                         ((TW, TW, 0), (-1, 0, 0), (0, 1, 0), 2 * TW), ((-TW, TW, 0), (0, -1, 0), (-1, 0, 0), 2 * TW)):
        M = frame(o, t, n)
        hid = V3 and abs(n[0]) > 0.5   # v03: the east / west faces are inside the main roof up to the ridge
        holes = [(TW - 1.6, TW - 0.4, WZ0, WZ1), (TW + 0.4, TW + 1.6, WZ0, WZ1)] if not hid else []
        wall(M, 0.0, L, -1.2, 0.0, TZ0, TT, holes, 'Lime')
        for u in ((TW - 1.0, TW + 1.0) if not hid else ()):
            wb(M, u - 0.6, u + 0.6, -0.9, -0.75, WZ0, WZ1, 'Glow')
            arch_fill(M, u, 1.2, WZ1 - 0.6, WZ1, -1.2, 'Lime', y0=0.0, seg=4)
        if not hid:
            wb(M, TW - 2.0, TW + 2.0, -0.2, 0.4, WZ0 - 0.4, WZ0, 'LimeL')
            wb(M, TW - 0.15, TW + 0.15, -0.2, 0.15, WZ0, WZ1, 'LimeL')
        # string courses
        for zz in SCZ:
            wb(M, -0.3, L + 0.3, -0.2, 0.4, zz, zz + 0.45, 'LimeL')
        if V3:   # ashlar with long/short quoins at the corner this face owns
            TBK = (3.4, 5.0) if n[1] > 0 else (2.2, 3.4)
            if not hid:
                ashlar(M, 0.0, L, SCZ[0] + 0.45, SCZ[1], [(TW - 2.1, TW + 2.1, WZ0 - 0.5, WZ1 + 0.3)], blk=TBK,
                       seed=600 + int(o[0] * 3 + o[1]), quoin=(True, False), row=(SCZ[1] - SCZ[0] - 0.45) / 5)
            ashlar(M, 0.0, L, SCZ[1] + 0.45, TT - 0.9, [(TW - 3.4, TW + 3.4, CZ - 3.3, CZ + 3.3)], blk=TBK,
                   seed=640 + int(o[0] * 3 + o[1]), quoin=(True, False), grime=((TT - 2.6, TT - 0.9, 'hi'),))
        # quoins
        zz = TB + 3.0
        c = 0
        while zz < TT - 0.6 and not V3:
            shell(M, 0.0 - 0.05, (1.4 if c % 2 else 0.9), 0.0, 0.2, zz + 0.06, zz + 1.1, 'LimeL')
            zz += 1.16
            c += 1
        # clock face (lit dial, iron numerals, gilded hands)
        cz = CZ
        cyl((0, 0, 0), 3.2, 0.45, 'LimeD', seg=12 if V3 else 16, M=M @ T(TW, 0.0, cz) @ Rx(-math.pi / 2))
        cyl((0, 0, 0), 2.75, 0.6, 'Dial', seg=12 if V3 else 16, M=M @ T(TW, 0.0, cz) @ Rx(-math.pi / 2))
        for k in range(12):
            a = 2 * math.pi * k / 12
            L2 = 0.55 if k % 3 == 0 else 0.3
            shell(M, TW + math.cos(a) * 2.25 - 0.13, TW + math.cos(a) * 2.25 + 0.13, 0.6, 0.66,
                  cz + math.sin(a) * 2.25 - L2 / 2, cz + math.sin(a) * 2.25 + L2 / 2, 'Metal', top=False, sides=False)
        beam(M @ Vector((TW, 0.8, cz)), M @ Vector((TW + 0.7, 0.8, cz + 1.7)), 0.25, 0.12, 'Gold', up=n)
        beam(M @ Vector((TW, 0.85, cz)), M @ Vector((TW - 1.3, 0.85, cz - 0.5)), 0.2, 0.12, 'Gold', up=n)
        cyl((0, 0, 0), 0.3, 0.9, 'Gold', seg=4, M=M @ T(TW, 0.0, cz) @ Rx(-math.pi / 2))
        # corbel table + crenellated parapet
        for k in range(7):
            u = 1.0 + k * 2.0
            if V3 and k % 3 == 1:
                continue
            shell(M, u - 0.35, u + 0.35, 0.0, 0.9, TT - 0.9, TT, 'LimeL', top=False)
        wb(M, -0.9, L + 0.9, -0.2, 0.95, TT, TT + 0.5, 'LimeL')
        wb(M, -0.9, L + 0.9, 0.35, 0.95, TT + 0.5, TT + 1.6, 'Lime')
        for k in range(6):
            u = 1.4 + k * 2.25
            wb(M, u - 0.6, u + 0.6, 0.3, 1.0, TT + 1.6, TT + 2.9, 'LimeL')
        if n[1] < 0:
            mask(M, TW, TT - 2.2, v=0.0, seed=70 + int(o[0] + o[1]))
    # roof deck of the tower gallery
    bb(-TW - 0.9, TW + 0.9, -TW - 0.9, TW + 0.9, TT + 0.3, TT + 0.5, 'Slab')
    # bartizans
    for ex in (-1, 1):
        for ey in (-1, 1):
            cx, cy = ex * (TW + 0.5), ey * (TW + 0.5)
            BS = 6 if V3 else 8
            cyl((cx, cy, TT - 2.5), 0.4, 2.5, 'LimeL', seg=BS, r2=1.3)
            cyl((cx, cy, TT), 1.35, 3.4, 'Lime', seg=BS)
            if ey < 0:
                box((cx + ex * 1.0, cy + ey * 1.0, TT + 1.9), (0.3, 0.3, 1.0), 'Glow', rz=math.pi / 4)
            cyl((cx, cy, TT + 3.4), 1.6, 0.3, 'SpireEdge', seg=BS)
            cyl((cx, cy, TT + 3.7), 1.5, 4.0, 'Spire', seg=BS, r2=0.1)
            ball((cx, cy, TT + 7.8), 0.25, 'Gold', u=6, v=4)
    # open octagonal belfry with the auction bell, then the spire
    BZ = TT + 0.5
    RB = 4.4
    for k in range(8):
        a = 2 * math.pi * k / 8
        box((math.cos(a) * RB, math.sin(a) * RB, BZ + 3.6), (1.1, 1.1, 7.2), 'Lime', rz=a)
        a1 = 2 * math.pi * (k + 0.5) / 8
        Mf = frame((math.cos(a1) * RB * 0.924, math.sin(a1) * RB * 0.924, 0), (-math.sin(a1), math.cos(a1), 0),
                   (math.cos(a1), math.sin(a1), 0))
        arch_fill(Mf, 0.0, 2.3, BZ + 5.2, BZ + 7.2, -0.8, 'Lime', y0=0.0, seg=5)
    cyl((0, 0, BZ + 7.2), RB + 0.9, 0.6, 'LimeL', seg=8)
    cyl((0, 0, BZ + 7.8), RB + 0.6, 0.4, 'SpireEdge', seg=8)
    cyl((0, 0, BZ + 8.2), RB + 0.4, 16.0, 'Spire', seg=8, r2=0.2)
    for k in range(4):  # small lucarnes on the spire
        a = math.pi / 2 * k + math.pi / 8
        Mf = frame((math.cos(a) * 3.3, math.sin(a) * 3.3, 0), (-math.sin(a), math.cos(a), 0), (math.cos(a), math.sin(a), 0))
        wb(Mf, -0.6, 0.6, -1.0, 0.2, BZ + 12.0, BZ + 13.8, 'Spire')
        wb(Mf, -0.35, 0.35, 0.2, 0.3, BZ + 12.3, BZ + 13.4, 'Glow')
        prism([(-0.75, BZ + 13.8), (0.75, BZ + 13.8), (0, BZ + 14.8)], 1.3, 'SpireEdge', Mf, y0=-1.0)
    cyl((0, 0, BZ + 24.0), 0.15, 1.4, 'Gold', seg=4)
    ball((0, 0, BZ + 25.6), 0.65, 'Gold', u=10, v=6)
    cyl((0, 0, BZ + 26.1), 0.07, 2.4, 'Gold', seg=4)
    beam((0, 0, BZ + 27.6), (1.5, 0, BZ + 27.6), 0.1, 0.6, 'Gold')
    # bell
    BELL = (0.0, 0.0, BZ + 3.2)
    cyl((0, 0, BZ + 2.4), 1.7, 2.6, 'Brass', seg=12, r2=0.9)
    cyl((0, 0, BZ + 2.2), 1.85, 0.3, 'Brass', seg=12)
    cyl((0, 0, BZ + 5.0), 0.9, 0.5, 'Brass', seg=10, r2=0.5)
    bb(-RB, RB, -0.25, 0.25, BZ + 5.6, BZ + 6.1, 'Wood')
    bb(-RB, RB, -RB * 0.9, RB * 0.9, BZ - 0.05, BZ + 0.05, 'PlankD')
    sec('tower B')

# ------------------------------------------------------------------------------------------------ interior (nave)
# floor: two-tone slabs; trusses (tie beams) carrying guild banners; stalls along the walls; auction podium
bb(-HX + 0.1, HX - 0.1, -IY, IY, -0.4, 0.0, 'Slab')
for i in range(-8, 9):
    for j in range(-2, 3):
        if (i + j) % 2 == 0:
            x, y = i * 4.0, j * 4.0
            if abs(x) > HX - 2.2 or abs(y) > IY - 1.5:
                continue
            quad(x - 1.85, x + 1.85, y - 1.85, y + 1.85, 0.03, 'SlabL')
TIE_Z = (WALL_TOP - 0.8) if A else 17.6
for xp in PX[1:-1]:
    if not A and abs(xp) < TW + 1:
        continue
    TM = 'Truss' if V3 else 'Wood'
    bb(xp - 0.4, xp + 0.4, -IY, IY, TIE_Z - 0.9, TIE_Z, TM)
    for e in (-1, 1):
        beam((xp, e * IY, TIE_Z - 3.0), (xp, e * (IY - 2.2), TIE_Z - 0.9), 0.4, 0.4, TM, up=(1, 0, 0))
        bb(xp - 0.6, xp + 0.6, e * IY - 0.0, e * (IY - 0.5), TIE_Z - 3.6, TIE_Z - 2.9, 'LimeL')
        if V3:   # principal rafter under the roof boarding, king post: a readable dark truss
            beam((xp, e * (IY - 0.3), roof_z(IY - 0.3) - 0.45), (xp, 0.0, RIDGE - 0.45), 0.45, 0.5, TM, up=(1, 0, 0))
    if V3:
        bb(xp - 0.22, xp + 0.22, -0.22, 0.22, TIE_Z, RIDGE - 0.6, TM)
    if A:
        beam((xp, -IY + 0.5, TIE_Z), (xp, 0, 27.0), 0.45, 0.45, 'WoodD', up=(1, 0, 0))
        beam((xp, IY - 0.5, TIE_Z), (xp, 0, 27.0), 0.45, 0.45, 'WoodD', up=(1, 0, 0))
        bb(xp - 0.2, xp + 0.2, -0.2, 0.2, TIE_Z, 27.0, 'WoodD')
# dark stone dado along the nave walls (reads as wear at the stalls)
for s in ((-1, 1) if not V3 else ()):
    shell(frame((0, s * IY, 0), (1, 0, 0), (0, -s, 0)), -HX + 0.2, -PORTAL_W / 2, 0.0, 0.15, 0.0, 2.4, 'StoneM', sides=False)
    shell(frame((0, s * IY, 0), (1, 0, 0), (0, -s, 0)), PORTAL_W / 2, HX - 0.2, 0.0, 0.15, 0.0, 2.4, 'StoneM', sides=False)
# inner plaster and pilasters
for s in (-1, 1):
    for xp in PX[1:-1]:
        shell(frame((xp, s * IY, 0), (1, 0, 0), (0, -s, 0)), -0.6, 0.6, 0.0, 0.45, 0.0, TIE_Z - 3.6, 'LimeL')
    if V3:   # inner ashlar: the lower 2.4 two tones darker (wear at the stalls), plain plaster-dark band above 13
        Mn = frame((0, s * IY, 0), (1, 0, 0), (0, -s, 0))
        holes = [(xp - 0.62, xp + 0.62, 0.0, 14.5) for xp in PX[1:-1]] + [(-PORTAL_W / 2 - 0.9, PORTAL_W / 2 + 0.9, 0.0, 11.6)]
        ashlar(Mn, -HX + 0.2, HX - 0.2, 0.0, 10.8 if s < 0 else 8.4, holes, blk=(3.4, 5.0) if s < 0 else (4.2, 6.0), seed=700 + s,
               dark=2.4, row=1.2)
BANNERS = [('Navy', 'coin'), ('Ox', 'key'), ('Teal', 'star'), ('Ochre', 'leaf'), ('Moss2', 'coin'), ('Navy', 'star')]


def guild_banner(x, w, h, top, mcol, sign, seed):
    """Banner in the YZ plane hanging from a tie beam, swallowtail hem, gold rod and a gold charge on both sides."""
    def P(u, v):
        y = (u - 0.5) * w
        z = top - v * h
        if v > 0.82:
            z += (1 - abs(u - 0.5) * 2) * (v - 0.82) / 0.18 * 0.2 * h
        xw = math.sin(v * 3.0 + seed) * 0.25 + math.sin(u * 4 + seed) * 0.1
        return Vector((x + xw, y, z))
    sheet(P, 2, 3, 0.12, mcol)
    beam((x, -w / 2 - 0.4, top + 0.1), (x, w / 2 + 0.4, top + 0.1), 0.15, 0.15, 'Gold')
    for (a, b) in ((-0.3, w / 2 * 0.0), ):
        pass
    c = P(0.5, 0.4)
    for e in (-1,):
        cx = c.x + e * 0.2
        if sign == 'coin':
            cyl((0, 0, 0), w * 0.24, 0.1, 'Gold', seg=10, M=T(cx, c.y, c.z) @ Ry(math.pi / 2) @ T(0, 0, -0.05))
        elif sign == 'key':
            box((cx, c.y, c.z), (0.1, 0.22, h * 0.32), 'Gold')
            cyl((0, 0, 0), 0.36, 0.1, 'Gold', seg=6, M=T(cx, c.y, c.z + h * 0.18) @ Ry(math.pi / 2) @ T(0, 0, -0.05))
            box((cx, c.y + 0.25, c.z - h * 0.12), (0.1, 0.5, 0.2), 'Gold')
        elif sign == 'star':
            for k in range(4):
                box((cx, c.y, c.z), (0.1, w * 0.55, 0.22), 'Gold', R=Rx(math.pi / 4 * k))
        else:
            box((cx, c.y, c.z), (0.1, w * 0.3, h * 0.28), 'Gold', R=Rx(0.785))


bi = 0
for xp in PX[1:-1]:
    if not A and abs(xp) < TW + 1:
        continue
    if abs(xp) < 1 or (V3 and (abs(xp + 12.0) < 0.1 or abs(abs(xp) - 20.0) < 0.1)):   # v03: chandeliers hang here
        continue
    for e in (-1, 1):
        mcol, sign = BANNERS[bi % len(BANNERS)]
        bi += 1
        guild_banner(xp + 0.55, 2.4, 5.6, TIE_Z - 1.0, mcol, sign, bi * 1.3)
        break
sec('nave structure + banners')


def nave_stall(xb, s, seed):
    """Wooden booth against the nave wall: counter, posts, slanted canopy in guild colours, wares, a sign."""
    r = random.Random(seed)
    yw = s * IY
    yf = s * (IY - 2.6)
    x0, x1 = xb - 2.8, xb + 2.8
    y0, y1 = sorted((yw, yf))
    bb(x0, x1, y0, y1, 0.0, 1.1, 'Plank')
    bb(x0 - 0.1, x1 + 0.1, y0 - 0.05, y1 + 0.05, 1.1, 1.25, 'WoodL')
    for xx in (x0, x1):
        bb(xx - 0.15, xx + 0.15, yf - 0.15, yf + 0.15, 0.0, 4.4, 'Wood')
    m1 = r.choice(['Navy', 'Ox', 'Teal', 'Ochre', 'Moss2'])
    m2 = 'Canvas'
    for k in range(2):
        xa = x0 + (x1 - x0) * k / 2
        xb2 = x0 + (x1 - x0) * (k + 1) / 2
        sheet(lambda u, v, xa=xa, xb2=xb2: Vector((xa + u * (xb2 - xa), yw - s * 0.2 + (yf - yw + s * 0.6) * v,
                                                   5.5 - 1.2 * v - 0.25 * math.sin(math.pi * u) * v)), 1, 2, 0.06,
              m1 if k % 2 == 0 else m2)
    sheet(lambda u, v: Vector((x0 + u * (x1 - x0), yf + s * 0.4, 4.3 - v * (0.6 + 0.2 * (math.sin(u * math.pi * 8) > 0)))),
          4, 1, 0.05, m1)
    kind = KINDS[(seed * 5) % len(KINDS)]
    goods(x0, x1, (yw + yf) / 2, 1.25, kind, seed + 100, s)
    bb(xb - 1.0, xb + 1.0, yf - s * 0.05, yf + s * 0.05, 4.9, 5.6, r.choice(['Gold', 'WoodD']))
    if r.random() < 0.5:
        crate(x1 + 0.8, yf + s * 0.2, 0.0, 1.1, 1.1, 1.0, rz=0.3)
    else:
        cyl((x0 - 0.8, yf + s * 0.6, 0.0), 0.55, 1.3, 'WoodL', seg=6, r2=0.48)


nseed = 50
for s in (-1, 1):
    for xb in BAYS:
        if abs(xb) < 9 or (s > 0 and int(xb) % 16 == 0) or (s < 0 and int(xb) % 16 != 0):
            continue
        if V3 and ((s < 0 and xb == -16.0) or (s > 0 and xb == 24.0)):   # room for the podium / north budget
            continue
        nseed += 1
        nave_stall(xb, s, nseed)
sec('nave stalls')

# auction podium (Selma): octagonal platform, steps, railing, lectern with gavel, brass bell on a gallows, board
PODX = 0.0 if A else -12.0
PODZ = 2.4 if V3 else 1.35


def oct_slab(cx, cy, r, z0, z1, m):
    """Octagonal slab with flat faces towards the axes (west face square to the portal): top + 8 sides."""
    bm = bmf(m)
    a = [math.pi / 8 + k * math.pi / 4 for k in range(8)]
    lo = [bm.verts.new((cx + r * math.cos(t), cy + r * math.sin(t), z0)) for t in a]
    hi = [bm.verts.new((cx + r * math.cos(t), cy + r * math.sin(t), z1)) for t in a]
    bm.faces.new(hi)
    for k in range(8):
        j = (k + 1) % 8
        bm.faces.new((lo[k], lo[j], hi[j], hi[k]))


if V3:
    # v03: a stage 2.4 high that reads from the west portal: three stone/oak tiers, a west stair, oak balustrade with
    # turned balusters, a red curtain on a gilded rod behind Selma, a canopy hung from the truss, an 8-flame chandelier
    for (r_, z0, m_) in ((4.4, 0.0, 'StoneM'), (4.0, 0.8, 'StoneL'), (3.6, 1.6, 'Plank')):
        oct_slab(PODX, 0.0, r_, z0, z0 + 0.8, m_)
    oct_slab(PODX, 0.0, 3.75, 2.3, 2.45, 'WoodL')   # oak nosing on the stage edge
    for k in range(4):   # west stair, 4 x 0.6
        bb(PODX - 3.2 - 0.9 * (4 - k), PODX - 3.0, -1.3, 1.3, 0.0, 0.6 * (k + 1), 'StoneL' if k % 2 else 'StoneM')
    RP = 3.45
    va = [math.pi / 8 + k * math.pi / 4 for k in range(8)]
    vp = [(PODX + RP * math.cos(t), RP * math.sin(t)) for t in va]
    for k in range(8):
        x_, y_ = vp[k]
        bb(x_ - 0.17, x_ + 0.17, y_ - 0.17, y_ + 0.17, PODZ, PODZ + 1.45, 'Wood')
        j = (k + 1) % 8
        if k == 3:   # open towards the west stair
            continue
        (x2, y2) = vp[j]
        beam((x_, y_, PODZ + 1.28), (x2, y2, PODZ + 1.28), 0.2, 0.16, 'Wood')
        for t in (0.33, 0.67):
            cyl((x_ + (x2 - x_) * t, y_ + (y2 - y_) * t, PODZ), 0.12, 1.2, 'WoodL', seg=4, r2=0.07, R=Rz(math.pi / 4))
    # curtain on a rod behind Selma
    KX = PODX + 3.0
    for e in (-1, 1):
        cyl((KX, e * 2.5, PODZ), 0.2, 6.3, 'Wood', seg=6)
        cyl((KX, e * 2.5, PODZ + 6.3), 0.32, 0.5, 'Gold', seg=4, r2=0.0, R=Rz(math.pi / 4))
    beam((KX, -2.8, PODZ + 6.0), (KX, 2.8, PODZ + 6.0), 0.16, 0.16, 'Gold')
    sheet(lambda u, v: Vector((KX - 0.25 + 0.22 * math.sin(u * math.pi * 7) * (0.4 + v), (u - 0.5) * 4.7,
                               PODZ + 5.9 - v * 5.8)), 7, 2, 0.08, 'Curtain')
    # canopy (tester) from the rod forward over the lectern, front valance with a gold rod, chains to the truss
    sheet(lambda u, v: Vector((KX - v * 2.7, (u - 0.5) * 5.2, PODZ + 6.15 - v * 0.55 - 0.18 * math.sin(math.pi * u))),
          3, 2, 0.08, 'Curtain')
    sheet(lambda u, v: Vector((KX - 2.75, (u - 0.5) * 5.2, PODZ + 5.65 - v * (0.45 + 0.18 * (math.sin(u * math.pi * 6) > 0)))),
          6, 1, 0.06, 'Ox')
    beam((KX - 2.8, -2.7, PODZ + 5.62), (KX - 2.8, 2.7, PODZ + 5.62), 0.12, 0.12, 'Gold')
    for e in (-1, 1):
        beam((KX - 2.8, e * 2.6, PODZ + 5.6), (PODX, e * 0.4, TIE_Z - 0.9), 0.08, 0.08, 'Metal')
else:
    cyl((PODX, 0, 0.0), 3.8, 0.45, 'StoneM', seg=8)
    cyl((PODX, 0, 0.45), 3.4, 0.45, 'StoneL', seg=8)
    cyl((PODX, 0, 0.9), 3.0, 0.45, 'Plank', seg=8)
for k in range(8 if not V3 else 0):
    a = 2 * math.pi * k / 8 + math.pi / 8
    if abs(math.cos(a) + 1) < 0.3:   # opening towards the west (the portal and the spawn)
        continue
    px, py = PODX + math.cos(a) * 2.8, math.sin(a) * 2.8
    cyl((px, py, PODZ), 0.12, 1.2, 'WoodD', seg=5)
    a2 = 2 * math.pi * (k + 1) / 8 + math.pi / 8
    if abs(math.cos(a2) + 1) < 0.3:
        continue
    beam((px, py, PODZ + 1.15), (PODX + math.cos(a2) * 2.8, math.sin(a2) * 2.8, PODZ + 1.15), 0.18, 0.18, 'Wood')
# lectern facing west
box((PODX + 0.9, 0, PODZ + 0.6), (0.9, 1.4, 1.2), 'Wood')
box((PODX + 0.8, 0, PODZ + 1.3), (1.1, 1.6, 0.15), 'WoodL', R=Ry(0.35))
box((PODX + 0.75, 0.3, PODZ + 1.42), (0.5, 0.6, 0.04), 'Paper', R=Ry(0.35))
box((PODX + 0.55, -0.35, PODZ + 1.48), (0.1, 0.6, 0.1), 'WoodL', rz=0.4)
box((PODX + 0.5, -0.62, PODZ + 1.5), (0.3, 0.18, 0.18), 'Brass', rz=0.4)
cyl((PODX + 0.7, -0.62, PODZ + 1.2), 0.22, 0.2, 'WoodD', seg=8)
# brass bell on a gallows (rung at each sale)
bx = PODX + 1.6
bb(bx - 0.15, bx + 0.15, 1.6, 1.9, PODZ, PODZ + 3.4, 'WoodD')
bb(bx - 0.15, bx + 0.15, 0.6, 1.9, PODZ + 3.2, PODZ + 3.45, 'WoodD')
cyl((bx, 0.9, PODZ + 2.3), 0.45, 0.8, 'Brass', seg=10, r2=0.25)
cyl((bx, 0.9, PODZ + 2.25), 0.5, 0.1, 'Brass', seg=10)
beam((bx, 1.6, PODZ + 2.8), (bx, 1.0, PODZ + 3.2), 0.12, 0.12, 'WoodD')
# auction board: header plank, notices with wax seals, small lantern
abx = PODX - 0.5
ABY = -6.0
for yy in (ABY - 3.3, ABY + 3.3):
    bb(abx - 0.2, abx + 0.2, yy - 0.2, yy + 0.2, 0.0, 6.4, 'Wood')
bb(abx - 0.15, abx + 0.15, ABY - 3.2, ABY + 3.2, 1.6, 5.4, 'PlankD')
bb(abx - 0.35, abx + 0.35, ABY - 3.7, ABY + 3.7, 5.4, 6.2, 'Wood')
bb(abx - 0.42, abx + 0.42, ABY - 2.2, ABY + 2.2, 5.55, 6.05, 'Gold')
prr = random.Random(9)
for i in range(5):
    for j in range(3):
        if prr.random() < 0.15:
            continue
        yy = ABY - 2.6 + i * 1.3 + prr.uniform(-0.1, 0.1)
        zz = 2.0 + j * 1.15 + prr.uniform(-0.1, 0.1)
        if V3:
            Mb = frame((abx - 0.15, 0, 0), (0, -1, 0), (-1, 0, 0))
            fq(Mb, -yy - 0.47, -yy + 0.47, zz + prr.uniform(-0.05, 0.05), zz + 0.9, 0.05, 'Paper')
            if (i + j) % 2 == 0:
                fq(Mb, -yy - 0.1, -yy + 0.1, zz + 0.05, zz + 0.25, 0.1, 'Wax')
            continue
        box((abx - 0.2, yy, zz + 0.45), (0.05, 0.95, 0.9), 'Paper', R=Rx(prr.uniform(-0.08, 0.08)))
        if (i + j) % 2 == 0:
            box((abx - 0.24, yy, zz + 0.15), (0.05, 0.2, 0.2), 'Wax')
bb(abx - 0.4, abx + 0.4, ABY + 3.4, ABY + 3.6, 4.0, 4.6, 'Metal')
bb(abx - 0.3, abx + 0.3, ABY + 3.6, ABY + 4.2, 3.6, 4.4, 'Glow')
# goods awaiting the hammer: chests with gold trim, crates, a rolled carpet, a tall vase, sacks
for (x, y, rz, w, d, h) in ((PODX + 3.8, 4.6, 0.3, 1.8, 1.1, 1.1), (PODX - 3.5, 4.8, -0.2, 1.5, 1.0, 1.0),
                            (PODX + 4.6, -3.8, 0.6, 1.4, 1.0, 0.9)):
    box((x, y, h / 2), (w, d, h), 'Ox', rz=rz)
    box((x, y, h + 0.15), (w, d, 0.3), 'Ox', rz=rz)
    for e in (-1, 0, 1):
        box((x, y, h / 2 + 0.1), (w + 0.06, d + 0.06, 0.15) if e == 0 else (0.15, d + 0.06, h + 0.4), 'Gold', rz=rz,
            R=T(e * w * 0.4, 0, 0))
crate(PODX + 5.2, 2.2, 0.0, 1.3, 1.3, 1.2, rz=0.1)
crate(PODX + 5.0, 2.0, 1.2, 1.0, 1.0, 0.8, 'PlankD', rz=0.5)
crate(PODX - 4.4, -2.6, 0.0, 1.2, 1.2, 1.1, rz=-0.3)
cyl((0, 0, 0), 0.45, 4.2, 'Ox', seg=8, R=Ry(math.pi / 2) @ T(0, 0, -2.1), M=T(PODX - 2.0, 6.6, 0.45))
cyl((0, 0, 0), 0.47, 0.2, 'Ochre', seg=8, R=Ry(math.pi / 2) @ T(0, 0, -0.1), M=T(PODX - 4.0, 6.6, 0.45))
cyl((PODX + 2.6, 6.8, 0.0), 0.45, 1.8, 'Teal', seg=8, r2=0.25)
ball((PODX + 2.6, 6.8, 1.0), 0.6, 'Teal', sc=(1, 1, 0.8), u=6 if V3 else 8, v=4 if V3 else 5)
for k in range(3):
    ball((PODX - 5.2 + k * 0.6, -4.2 + k * 0.3, 0.45), 0.55, 'CanvasD', sc=(1, 1, 0.85), u=7, v=4)
# iron chandeliers with candles
CHAND = []
for xc in ((-18.0, 18.0) if A else ((-20.0, 20.0) if V3 else (-24.0, 24.0))):   # v03: hung from the trusses
    z = TIE_Z - 5.2
    beam((xc, 0, TIE_Z - 0.9), (xc, 0, z + 0.3), 0.1, 0.1, 'Metal')
    cyl((xc, 0, z), 2.0, 0.25, 'Metal', seg=10)
    cyl((xc, 0, z), 1.6, 0.3, 'Wood', seg=10) if not V3 else None
    nc = 5 if V3 else 6
    for k in range(nc):
        a = 2 * math.pi * k / nc
        box((xc + math.cos(a) * 1.8, math.sin(a) * 1.8, z + 0.5), (0.2, 0.2, 0.5), 'Paper')
        cyl((xc + math.cos(a) * 1.8, math.sin(a) * 1.8, z + 0.75), 0.13, 0.45, 'Flame', seg=4, r2=0.0)
    CHAND.append((xc, 0, z + 0.6))
if V3:   # chandelier over the podium: iron ring, 8 candles (#FFB35C flames), hub and chain to the truss
    xc, z = PODX, PODZ + 7.6
    beam((xc, 0, TIE_Z - 0.9), (xc, 0, z + 1.6), 0.1, 0.1, 'Metal')
    cyl((xc, 0, z + 0.2), 0.45, 1.4, 'Metal', seg=6, r2=0.12)
    cyl((xc, 0, z - 0.5), 0.12, 0.7, 'Metal', seg=6, r2=0.45)
    cyl((xc, 0, z), 2.1, 0.22, 'Metal', seg=12)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        beam((xc, 0, z + 1.4), (xc + math.cos(a) * 2.0, math.sin(a) * 2.0, z + 0.2), 0.08, 0.08, 'Metal')
    for k in range(8):
        a = 2 * math.pi * k / 8
        cx_, cy_ = xc + math.cos(a) * 1.95, math.sin(a) * 1.95
        box((cx_, cy_, z + 0.47), (0.22, 0.22, 0.5), 'Paper')
        cyl((cx_, cy_, z + 0.72), 0.15, 0.5, 'Flame', seg=4, r2=0.0)
    PODCH = (xc, 0.0, z + 0.7)
sec('podium, board, goods, chandeliers')

# ------------------------------------------------------------------------------------------------ square props
# post lanterns at the west steps and middle stairs, a cart and barrels by the east stair
POSTS = []


def post_lantern(x, y, z, h=4.6):
    bb(x - 0.45, x + 0.45, y - 0.45, y + 0.45, z - 0.3, z + 0.6, 'StoneM')
    cyl((x, y, z + 0.6), 0.16, h, 'Metal', seg=6)
    bb(x - 0.38, x + 0.38, y - 0.38, y + 0.38, z + h + 0.6, z + h + 0.72, 'Metal')
    bb(x - 0.3, x + 0.3, y - 0.3, y + 0.3, z + h + 0.72, z + h + 1.5, 'Glow')
    cyl((x, y, z + h + 1.5), 0.48, 0.5, 'Metal', seg=4, r2=0.06, R=Rz(math.pi / 4))
    POSTS.append((x, y, z + h + 1.1))


for s in (-1, 1):
    post_lantern(-42.6, s * 8.0, gz(-42.6, s * 8.0))
    post_lantern(-5.2, s * (AY + 9.8), gz(-5.2, s * (AY + 9.8)))
    post_lantern(5.2, s * (AY + 9.8), gz(5.2, s * (AY + 9.8)))
for k, (x, y) in enumerate(((48.0, -14.0), (49.5, -12.6))):
    z = gz(x, y)
    cyl((x, y, z), 0.6, 1.5, 'WoodL', seg=6, r2=0.55)
    cyl((x, y, z + 1.0), 0.63, 0.14, 'Metal', seg=6)
sec('square props')


def awning(M, uc, w, z_top, out, ca, cb):
    """Cloth awning out of an arch: four stripes in two tones, scalloped valance, two iron stays to the wall."""
    for k in range(3):
        ua = uc - w / 2 + w * k / 3
        ub = ua + w / 3
        sheet(lambda u, v, ua=ua, ub=ub: M @ Vector((ua + u * (ub - ua), 0.1 + v * out, z_top - v * 1.1)), 1, 1, 0.07,
              ca if k % 2 == 0 else cb)
    sheet(lambda u, v: M @ Vector((uc - w / 2 + u * w, 0.12 + out, z_top - 1.1 - v * (0.32 + 0.2 * (round(u * 3) % 2)))),
          3, 1, 0.06, ca)
    for e in (-1, 1):
        beam(M @ Vector((uc + e * (w / 2 - 0.1), 0.05, z_top + 1.1)), M @ Vector((uc + e * (w / 2 - 0.1), out, z_top - 1.0)),
             0.08, 0.08, 'Metal')


def barrel(x, y, z, r=0.62, h=1.45):
    cyl((x, y, z), r, h, 'WoodL', seg=6)
    cyl((x, y, z + h * 0.62), r + 0.04, 0.14, 'Metal', seg=6)


if V3:
    # market colour from outside: 6 awnings in the south bays, 2 over the east stair flights
    Ms = frame((0, -AY, 0), (1, 0, 0), (0, -1, 0))
    for xb, (ca, cb) in ((-24.0, ('AwnR1', 'AwnR2')), (-16.0, ('AwnO1', 'AwnO2')), (-8.0, ('AwnG1', 'AwnG2')),
                         (8.0, ('AwnR1', 'AwnR2')), (16.0, ('AwnG1', 'AwnG2')), (24.0, ('AwnO1', 'AwnO2'))):
        awning(Ms, xb, AW - 0.4, SPRING + 0.6, 1.8, ca, cb)
    for s, (ca, cb) in ((-1, ('AwnG1', 'AwnG2')), (1, ('AwnR1', 'AwnR2'))):
        Me_ = frame((37.2, s * HY, 0), (0, s, 0), (1, 0, 0))
        awning(Me_, (AY - HY) / 2 + 0.3, 4.6, SPRING, 1.7, ca, cb)
    # crates, barrels and sacks by the west portal (goods arriving from the spawn side)
    for (x, y, w, d, h, m_, rz) in ((-38.5, -9.7, 1.4, 1.4, 1.3, 'Plank', 0.1), (-38.7, -11.4, 1.2, 1.2, 1.0, 'PlankD', -0.2),
                                    (-38.6, 10.0, 1.3, 1.3, 1.2, 'Plank', -0.15)):
        crate(x, y, gz(x, y) - 0.1, w, d, h, m_, rz=rz)
    crate(-38.4, -9.7, gz(-38.5, -9.7) + 1.2, 1.0, 1.0, 0.8, 'PlankD', rz=0.45)
    for (x, y) in ((-40.3, -10.2), (-40.7, -11.7), (-39.8, -12.9), (-40.2, 10.6)):
        barrel(x, y, gz(x, y) - 0.1)
    for k, (x, y) in enumerate(((-41.4, -9.4), (-41.9, -10.3))):
        ball((x, y, gz(x, y) + 0.35), 0.55, 'CanvasD', sc=(1, 0.9, 0.8), u=5, v=4)
    sec('awnings, west portal goods')

# ------------------------------------------------------------------------------------------------ build objects
finals = []
for m, bm in BMS.items():
    if not bm.faces:
        continue
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for (mm, f, nn) in FIXN:
        if mm == m and f.is_valid and f.normal.dot(nn) < 0:
            f.normal_flip()
    if MESH[m].startswith('x_'):
        for f in bm.faces:
            if f.normal.z < 0:
                f.normal_flip()
    else:
        dead = []
        for f in bm.faces:
            if f.normal.z < -0.98:
                c = f.calc_center_median()
                if abs(c.z) < 0.06 or c.z < gz(c.x, c.y) + 0.05:
                    dead.append(f)
        bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    name = MESH[m]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    for p in me.polygons:
        p.use_smooth = False
    if not name.startswith('x_'):
        finals.append(o)

tris = 0
for o in sorted(finals, key=lambda o: o.name):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    tris += n
    print('%-34s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
for (a, ta), (b, tb) in zip(_SEC, _SEC[1:]):
    print('SECTION %-40s %6d' % (b, tb - ta))
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 1) for x in lo], [round(x, 1) for x in hi])

for o in bpy.data.objects:
    o.select_set(o in finals)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)

WARM = (1.0, 186 / 255, 110 / 255)
GAME_LIGHTS = [
    ((-HX - 3.0, 0.0, PORTAL_SP + 1.0), 700.0, WARM),     # 1 west portal lanterns
    ((-20.0, -(WALK_Y if V3 else AY - 2.6), ATOP - 3.0), 600.0, WARM),      # 2 south arcade, west
    ((16.0, -(WALK_Y if V3 else AY - 2.6), ATOP - 3.0), 600.0, WARM),       # 3 south arcade, east
    ((-4.0 if A else -20.0, WALK_Y if V3 else AY - 2.6, ATOP - 3.0), 600.0, WARM),  # 4 north arcade
    (PODCH if V3 else (PODX, 0.0, PODZ + 5.0), 650.0, WARM),   # 5 auction podium (v03: its chandelier)
    (CHAND[0], 700.0, WARM),                               # 6 chandelier west
    (CHAND[1], 700.0, WARM),                               # 7 chandelier east
    ((LX0 + 3.0, 0.0, zl + 2.5) if A else (0.0, 0.0, TT + 3.6), 900.0 if A else 1500.0,
     (1.0, 160 / 255, 90 / 255)),                          # 8 A: cellar arch under the east stair / B: belfry bell
]
print('GAME LIGHTS', len(GAME_LIGHTS))
for i, (p, w, c) in enumerate(GAME_LIGHTS):
    print('  light %d at (%.1f, %.1f, %.1f)' % (i + 1, *p))
print('PODIUM top', (PODX, 0.0, PODZ))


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


def far_h(x, y):
    """Render-only surroundings: the market continues as cobbles to ~70, then rolling grass hills."""
    d = max(0.0, max(abs(x) - 70, abs(y) - 62))
    h = gz(max(-70, min(70, x)), max(-62, min(62, y)))
    hill = 2.5 * math.sin(0.05 * x + 0.8) * math.cos(0.04 * y) + 1.8 * math.sin(0.08 * y + 0.3 * math.sin(0.06 * x))
    return h + hill * min(1.0, d / 12.0) + d * 0.12


def render_extras(shot):
    rr = random.Random(5)
    mat('RHouse', '#CFC7B6', 'x', 0.95)
    mat('RTall', '#4E7040', 'x', 0.9)
    mat('RTall2', '#62844F', 'x', 0.9)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    mat('RSkin', '#9A9488', 'x', 0.9)
    mat('RGrass', '#557A45', 'x', 0.97)
    mat('RWater', '#17585F', 'x', 0.1)
    bm, bmg = bmesh.new(), bmesh.new()
    for i in range(-50, 50):
        for j in range(-50, 50):
            x0, y0 = i * 4.0, j * 4.0
            x1, y1 = x0 + 4, y0 + 4
            if GX[0] <= x0 and x1 <= GX[-1] and GY[0] <= y0 and y1 <= GY[-1]:
                continue
            cob = abs(x0 + 2) < 70 and abs(y0 + 2) < 62
            t = bm if cob else bmg
            vs = [t.verts.new((x, y, far_h(x, y) - (0.0 if cob else 0.05))) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            t.faces.new(vs)
    link_r(bm, 'Cobble')
    link_r(bmg, 'RGrass')
    # tall grass on the hills
    b1, b2 = bmesh.new(), bmesh.new()
    n = 0
    while n < 4200:
        x, y = rr.uniform(-180, 180), rr.uniform(-180, 180)
        if abs(x) < 72 and abs(y) < 64:
            continue
        z = far_h(x, y)
        t = b1 if rr.random() < 0.6 else b2
        for k in range(3):
            a = rr.uniform(0, 6.28)
            h = rr.uniform(1.0, 2.4)
            w = rr.uniform(0.15, 0.25)
            px, py = -math.sin(a) * w, math.cos(a) * w
            v = [t.verts.new((x + px, y + py, z - 0.1)), t.verts.new((x - px, y - py, z - 0.1)),
                 t.verts.new((x + math.cos(a) * 0.6 + rr.uniform(-0.3, 0.3), y + math.sin(a) * 0.6, z + h))]
            t.faces.new(v)
        n += 1
    link_r(b1, 'RTall')
    link_r(b2, 'RTall2')

    def house(x, y, w, d, h, face):
        bmh = bmesh.new()
        z = far_h(x, y) - 0.8
        global BMS
        save = dict(BMS)
        BMS.clear()
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, 'RHouse')
        for dz in (0.0, h * 0.5, h - 0.6):
            bb(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z + dz, z + dz + 0.6, 'Wood')
        for k in range(int(w // 3.5) + 1):
            xx = x - w / 2 + k * w / max(1, (w // 3.5))
            bb(xx - 0.3, xx + 0.3, y - d / 2 - 0.15, y + d / 2 + 0.15, z, z + h, 'Wood')
        if face in ('x+', 'x-'):
            prism([(-d / 2 - 1.5, 0.0), (d / 2 + 1.5, 0.0), (0.0, d * 0.8)], w + 2.0, 'Roof',
                  T(x, y, z + h - 0.6) @ Rz(math.pi / 2) @ Rz(math.pi / 2) @ Rz(-math.pi / 2) @ Rz(0))
        else:
            prism([(-d / 2 - 1.5, 0.0), (d / 2 + 1.5, 0.0), (0.0, d * 0.8)], w + 2.0, 'Roof',
                  T(x, y, z + h - 0.6) @ Rz(math.pi / 2))
        if face == 'y+':
            fy, fx = y + d / 2 + 0.2, None
        elif face == 'y-':
            fy, fx = y - d / 2 - 0.2, None
        else:
            fy, fx = None, x + (w / 2 + 0.2) * (1 if face == 'x+' else -1)
        for k in range(3):
            for zz in (z + 3.0, z + h * 0.6):
                if rr.random() < 0.6:
                    if fy is not None:
                        xx = x - w / 3 + k * w / 3
                        bb(xx - 0.9, xx + 0.9, fy - 0.1, fy + 0.1, zz, zz + 2.4, 'Glow')
                    else:
                        yy = y - d / 3 + k * d / 3
                        bb(fx - 0.1, fx + 0.1, yy - 0.9, yy + 0.9, zz, zz + 2.4, 'Glow')
        tmp = dict(BMS)
        BMS.clear()
        BMS.update(save)
        for m, b in tmp.items():
            link_r(b, m)

    # houses around the market (the hall stands alone in the middle)
    for k in range(9):
        house(-60 + k * 15, -66, 13, 12, rr.uniform(12, 17), 'y+')
        house(-60 + k * 15, 66, 13, 12, rr.uniform(12, 17), 'y-')
    for k in range(7):
        house(-82, -45 + k * 15, 12, 13, rr.uniform(12, 16), 'x+')
        house(84, -45 + k * 15, 12, 13, rr.uniform(12, 16), 'x-')
    # spawn fountain stand-in near (-50, -10)
    save = dict(BMS)
    BMS.clear()
    fz = gz(-52, -10)
    cyl((-52, -10, fz - 0.2), 6.0, 1.4, 'StoneL', seg=16)
    cyl((-52, -10, fz + 0.9), 5.4, 0.3, 'RWater', seg=16)
    cyl((-52, -10, fz), 1.0, 5.0, 'StoneM', seg=8)
    cyl((-52, -10, fz + 5.0), 2.4, 0.6, 'StoneL', seg=12)
    cyl((-52, -10, fz + 5.6), 0.7, 3.2, 'StoneL', seg=8)
    # pines behind the houses
    for i in range(70):
        a = rr.uniform(0, 6.28)
        rad = rr.uniform(100, 170)
        x, y = math.cos(a) * rad, math.sin(a) * rad
        z = far_h(x, y)
        hh = rr.uniform(14, 26)
        cyl((x, y, z), 0.6, hh * 0.3, 'WoodD', seg=5)
        for k in range(3):
            cyl((x, y, z + hh * (0.18 + k * 0.24)), hh * (0.22 - k * 0.05), hh * 0.38, 'RPine', seg=7, r2=0.0)
    # scale figures (5.5 studs): one in front of the west steps, one on the podium, one in the south arcade
    for (fx, fy, fz2) in ((-45.0, -3.0, gz(-45, -3)), (PODX + 0.0, 0.6, PODZ), (-14.0, -WALK_Y if V3 else -14.2, 0.0)):
        bb(fx - 0.8, fx + 0.8, fy - 0.45, fy + 0.45, fz2, fz2 + 2.0, 'Teal')
        bb(fx - 0.9, fx + 0.9, fy - 0.5, fy + 0.5, fz2 + 2.0, fz2 + 3.9, 'Canvas')
        bb(fx - 0.5, fx + 0.5, fy - 0.5, fy + 0.5, fz2 + 3.9, fz2 + 4.9, 'RSkin')
        bb(fx - 0.55, fx + 0.55, fy - 0.55, fy + 0.55, fz2 + 4.9, fz2 + 5.5, 'Navy')
    tmp = dict(BMS)
    BMS.clear()
    BMS.update(save)
    for m, b in tmp.items():
        link_r(b, m)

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
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(os.environ.get('THREADS', '2'))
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
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    bmesh.ops.scale(b, vec=(2200, 2200, 1200), verts=b.verts)
    link_r(b, 'mist')
    IN = float(os.environ.get('IN', '1.0'))
    for (loc, w, col) in GAME_LIGHTS:
        add_light(loc, w * IN, color=col, size=0.8)
    if shot in (3, 4):   # Roblox Lighting.Ambient stand-in indoors/under the arcade (render only)
        add_light((PODX - 14.0, 0.0, 9.0) if shot == 3 else (-14.0, -WALK_Y if V3 else -14.0, 6.0), 300 * float(os.environ.get('AMB', '1.0')),
                  color=(0.75, 0.78, 0.9), size=8.0)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.4'))
    if shot == 1:      # from the spawn side, player eye height
        cam.location = (-70.0, -30.0, gz(-70, -30) + 5.5)
        target = Vector((-8.0, 0.0, 15.0 if A else 22.0))
        cam_d.lens = 19
        if V3:   # a little further south: the west gable and the awnings of the south arcade together
            cam.location, target = (-64.0, -50.0, gz(-64, -50) + 5.5), Vector((-6.0, -4.0, 18.5))
    elif shot == 2:    # 3/4 from above: silhouette
        cam.location = (-82.0, -104.0, 66.0)
        target = Vector((2.0, 0.0, 12.0 if A else 18.0))
        cam_d.lens = 27
    elif shot == 3:    # interior, eye height, looking east along the nave to the podium
        cam.location = (PODX - 17.0, -6.0, 5.5) if A else (-31.0, -6.0, 5.5)
        target = Vector((PODX + 2.0, 0.5, 6.4 if V3 else 4.6))
        cam_d.lens = 17
        if V3:   # from the west portal along the nave: the podium, its curtain and the chandelier
            cam.location, target, cam_d.lens = (-34.0, 2.0, 5.5), Vector((-12.0, -0.5, 6.0)), 20
    else:              # under the south arcade
        cam.location = (-31.6, -14.4, 5.3) if not FIX else (-34.0, -15.0, 5.3)
        target = Vector((-21.0, -11.0, 3.0)) if not FIX else Vector((-19.0, -12.4, 2.8))
        if V3:
            cam.location, target = (-35.0, -WALK_Y - 1.6, 5.3), Vector((-19.0, -WALK_Y + 1.8, 3.4))
        cam_d.lens = 18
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
