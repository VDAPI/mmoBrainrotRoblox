"""City watermill (miasto.mlyn) for Vaelthorn, two versions A and B. One walk-in model each.

Owner: "Mlynarzowa Hanna jest przy nie-mlynie": the old building read as a plain house / workshop. It has to read as
a mill at once: a big water wheel, the race bringing the water to it, a stone ground floor on the bank, flour sacks,
millstones by the door, a cart with sacks, a porch with a spot for Hanna. Inside (walk-in): millstones on a hurst
with the gearing from the wheel, a hopper, sacks.

A "Mlyn pod Kolem": classic mill. Stone ground floor (parter 9) on the bank, half-timbered jettied upper storey,
steep slate gable roof (ridge along X, the river gable over the wheel), a sack-hoist dormer with a hanging sack,
a stone chimney. One big OVERSHOT wheel (R 6.5) on the river side (+X), fed by a timber flume on trestles from the
back with a sluice gate. Porch over the door (Hanna), spare millstones, sacks, cart, a sign with a wheel and sheaf.

B "Mlyn Dwukolowy": monumental stone mill. Two storeys of stone with buttresses and a string course, ridge along Y
with crow-stepped gables (front gable to the street), a round corner tower with a conical roof, an arched door with
a carved millstone over it. TWO undershot wheels (R 4.8) in a stone race along the river side, a pier between them,
sluice gate upstream. Inside: two pairs of millstones, each driven by its own wheel.

Mesh names `<name>__<RobloxMaterial>`. Prefixes: `dach_` everything above the ground floor (game hides it while the
player is inside), `kolo_*` water wheels + axle + pit wheel (rotate about the axle, Blender X), `wal_*` wallower,
upright shaft and spur wheel (rotate about Blender Z), `zarna_*` stone nut, spindle and runner stone (Blender Z).
Each rotor mesh has its origin ON its axis (WPISY.md). Front with the door = Blender -Y. River = +X. 1 unit = 1 stud,
Z up (GLB Y up). Origin = middle of the plot, floor / land z = 0, water z = -3.4.

python3 art/zespol/miasto/mlyn/build.py A|A2|A3|A4|B   -> vA.glb .. vA4.glb / vB.glb + triangle count
python3 art/zespol/miasto/mlyn/build.py A|A2|A3|A4|B render N -> render shot N (1 3/4 eye, 2 game camera, 3 silhouette,
                                                         4 interior, 5 back / west street view: A3 only) to v<VAR>_N.png
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = (sys.argv[1] if len(sys.argv) > 1 else 'A').upper()
VERSION = 'v' + VAR
A4 = VAR == 'A4'      # A4: critic R08 on A3: low level flume into a stone weir wall, water arc on the buckets, foam
A3 = VAR in ('A3', 'A4')      # A3: owner "to nie mlyn": reads as a mill from every side (see build_A); A4 keeps it
A2 = VAR in ('A2', 'A3', 'A4')   # A2: critic round R08 (wheel out, water stream, round sacks, interior stone, age); A3 keeps it
WATER = -3.4          # water surface (model z); land = 0
FOOT = -4.6           # foot of the masonry in the water


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, parts = {}, {}, {}
PREFIX = ['']          # current mesh prefix ('dach_', 'kolo_', ...)
PIVOT = {}             # prefix -> pivot point (rotor axis)
REMAP = {}


def mat(name, color, mesh, rough=0.85, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = hexcol(emit)
        b.inputs['Emission Strength'].default_value = strength
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
    MATS[name] = m
    MESH[name] = mesh
    parts[name] = []
    return m


# palette: docs/wyglad/STYL.md (direction C)
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('StoneW', '#4A4C4A', 'kamien_mokry__Slate', 0.6)          # wet masonry at the waterline
mat('Plaster', '#BFAD90' if A2 else '#CFC7B6', 'tynk__Plaster', 0.95)   # A2: older, warmer limewash
mat('PlasterIn', '#A69E8E', 'tynk_wewn__Plaster', 0.97)       # whitewash inside, dusty
mat('Roof', '#343B47', 'dach__Slate', 0.9)
mat('RoofStrip', '#252A33', 'dach_listwy__Slate', 0.92)
mat('RoofEdge', '#1A1E25', 'dach_okap__Slate', 0.95)
mat('Wood', '#3B2A1F', 'belki__Wood', 0.85)
mat('WoodD', '#2A1E16', 'belki_ciemne__Wood', 0.9)
mat('WoodL', '#6B5440', 'drewno_jasne__Wood', 0.85)
mat('WoodW', '#5A4838', 'drewno_mokre__Wood', 0.55)           # wet wheel timber
mat('Boards', '#4A3A2C', 'deski__WoodPlanks', 0.85)
mat('BoardsD', '#35291F', 'deski_ciemne__WoodPlanks', 0.88)
mat('Door', '#2E2017', 'drzwi__WoodPlanks', 0.85)
mat('Shutter', '#2F4652', 'okiennice__WoodPlanks', 0.85)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.55, 0.3)
mat('Iron', '#4A4D52', 'zelazo__SmoothPlastic', 0.5, 0.5)
mat('Rope', '#7A6A4E', 'lina__Fabric', 0.95)
mat('Sack', '#B9AD92', 'worki__Fabric', 0.97)
mat('SackD', '#9A8E74', 'worki_ciemne__Fabric', 0.97)
mat('SackBand', '#4F5E6E', 'worki_pas__Fabric', 0.95)
mat('Flour', '#E4DFD3', 'maka__SmoothPlastic', 1.0)
mat('Grain', '#B08F55', 'ziarno__Sand', 1.0)
mat('Mill', '#8F8B85', 'kamien_mlynski__Granite', 0.95)                # millstones
mat('MillD', '#5F5B57', 'kamien_mlynski_ciemny__Granite', 0.97)
mat('Bread', '#9A6A3A', 'chleb__SmoothPlastic', 0.8)
mat('Water', '#17585F', 'woda__Glass', 0.08)
mat('Foam', '#C9D5D6', 'piana__SmoothPlastic', 0.6)
mat('Earth', '#5F5242', 'ziemia__Ground', 1.0)
mat('Cobble', '#7E7B76', 'bruk__Cobblestone', 0.95)
mat('Moss', '#3F6136', 'mech__Grass', 1.0)
mat('Gold', '#C9A050', 'zloto__SmoothPlastic', 0.35, 0.8)
mat('Glow', '#FFB35C', 'okna__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Flame', '#FFB35C', 'swiatlo__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('DarkGlass', '#1E2433', 'szyby_ciemne__SmoothPlastic', 0.25)
mat('Flower', '#B5524A', 'kwiaty__SmoothPlastic', 0.8)
mat('Leaf', '#3F6136', 'liscie__Grass', 0.95)
mat('StoneDamp', '#4F4D49', 'kamien_wilgotny__Slate', 0.7)    # A2: damp band at the waterline
mat('StoneIn', '#6A6661', 'kamien_wewn__Granite', 0.95)       # A2: inner stone dado
mat('Stream', '#3E8E8C' if A4 else '#A9C8D8' if A3 else '#A6D3D6', 'woda_strumien__Glass', 0.05,
    alpha=0.7 if A4 else 0.55 if A3 else 0.32)
mat('StreamEdge', '#A4D6CF', 'woda_strumien_brzeg__Glass', 0.05, alpha=0.7)      # A4: lighter edge of the water
mat('WaterFoam', '#62B0AA', 'woda_spieniona__Glass', 0.1, alpha=0.7)            # A4: foamy band downstream
mat('FoamStreak', '#D3E4E1', 'woda_smugi__SmoothPlastic', 0.6)                  # A4: foam streaks along the current
mat('FlourL', '#F1EEE7', 'maka_jasna__SmoothPlastic', 1.0)     # A3: flour shades
mat('FlourD', '#D3CBBB', 'maka_ciemna__SmoothPlastic', 1.0)
mat('Doormat', '#3A2A1F', 'wycieraczka__Fabric', 1.0)           # A3: plain dark brown mat
mat('Quay', '#6C6A66', 'kamien_nabrzeze__Cobblestone', 0.95)    # A3: pier + quay crown, 2 tones under the ground floor
mat('QuayDamp', '#43443F', 'kamien_nabrzeze_mokry__Slate', 0.65)


def link(bm, m, name='p'):
    pf = PREFIX[0]
    if pf and not MESH[m].startswith(pf):
        key = (pf, m)
        if key not in REMAP:
            nk = pf + m
            MATS[nk], MESH[nk], parts[nk] = MATS[m], pf + MESH[m], []
            REMAP[key] = nk
        m = REMAP[key]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts[m].append(o)
    return o


class group:
    """with group('dach_'): ... every mesh built inside goes to meshes with that prefix."""
    def __init__(self, prefix, pivot=None):
        self.p, self.pivot = prefix, pivot

    def __enter__(self):
        self.old = PREFIX[0]
        PREFIX[0] = self.p
        if self.pivot is not None:
            PIVOT[self.p] = tuple(self.pivot)

    def __exit__(self, *a):
        PREFIX[0] = self.old


def roof():
    return group('dach_')


_SEC = [('start', 0)]


def _tri_now():
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for v in parts.values() for o in v)


def _sec(name):
    _SEC.append((name, _tri_now()))


def xform(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*scale, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)


def drop_faces(bm, drop):
    dead = []
    for f in bm.faces:
        n = f.normal
        for d in drop:
            ax = 'xyz'.index(d[1])
            if (n[ax] > 0.9 and d[0] == '+') or (n[ax] < -0.9 and d[0] == '-'):
                dead.append(f)
    bmesh.ops.delete(bm, geom=list(set(dead)), context='FACES_ONLY')


def cbox(size, c, m, rot=(0, 0, 0), bevel=0.0, drop=()):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if drop:
        drop_faces(bm, drop)
    elif bevel > 0 and min(size) > bevel * 2.5:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5)
    xform(bm, c, rot)
    return link(bm, m)


def bb(x0, x1, y0, y1, z0, z1, m, bevel=0.0, drop=()):
    return cbox((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=bevel, drop=drop)


def cyl(r, h, loc, m, segs=8, r2=None, rot=(0, 0, 0), caps=True, bottom=True):
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=max(r2, 0.0001), depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    if caps and not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    xform(bm, loc, rot)
    return link(bm, m)


def xcyl(r, x0, x1, y, z, m, segs=8, caps=True, r2=None):
    """Cylinder along +X from x0 to x1."""
    return cyl(r, x1 - x0, (x0, y, z), m, segs=segs, r2=r2, rot=(0, math.pi / 2, 0), caps=caps)


def ico(r, loc, m, sub=1, scale=(1, 1, 1), rot=None, jitter=0.0, seed=0, cut=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    rr = random.Random(seed)
    if jitter:
        for v in bm.verts:
            v.co *= 1.0 + rr.uniform(-jitter, jitter)
    if cut is not None:
        for v in bm.verts:
            v.co.z = max(v.co.z, cut)
    xform(bm, loc, rot if rot is not None else (0, 0, rr.random() * 6), scale)
    return link(bm, m)


def ring(c, R, r, W, m, seg=24, axis='x', sides=True):
    """Flat annulus of rectangular section (outer R, inner r, width W along the axis), centred on c."""
    bm = bmesh.new()
    rows = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for rad, w in ((R, -W / 2), (R, W / 2), (r, W / 2), (r, -W / 2)):
            if axis == 'x':
                row.append(bm.verts.new((c[0] + w, c[1] + rad * ca, c[2] + rad * sa)))
            else:
                row.append(bm.verts.new((c[0] + rad * ca, c[1] + rad * sa, c[2] + w)))
        rows.append(row)
    for i in range(seg):
        a, b = rows[i], rows[(i + 1) % seg]
        quads = [(0, 1), (1, 2), (2, 3), (3, 0)] if sides else [(0, 1), (2, 3)]
        for j, k in quads:
            bm.faces.new((a[j], b[j], b[k], a[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def torus(R, r, loc, m, seg=12, ring_=4, rot=(0, 0, 0), a0=0.0, a1=2 * math.pi, flat=1.0):
    bm = bmesh.new()
    closed = abs(a1 - a0 - 2 * math.pi) < 1e-6
    n = seg if closed else seg + 1
    vs = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / seg
        row = []
        for j in range(ring_):
            b = 2 * math.pi * j / ring_ + math.pi / 4
            d = R + r * math.cos(b)
            row.append(bm.verts.new((d * math.cos(a), d * math.sin(a), r * math.sin(b) * flat)))
        vs.append(row)
    for i in range(seg):
        i2 = (i + 1) % n
        for j in range(ring_):
            bm.faces.new((vs[i][j], vs[i2][j], vs[i2][(j + 1) % ring_], vs[i][(j + 1) % ring_]))
    if not closed:
        bm.faces.new(vs[0][::-1])
        bm.faces.new(vs[-1])
    xform(bm, loc, rot)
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


def seg_between(p0, p1, r, m, segs=5, r2=None, caps=True):
    d = Vector(p1) - Vector(p0)
    o = cyl(r, d.length, (0, 0, 0), m, segs=segs, r2=r2, caps=caps)
    o.matrix_world = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o


def beam3(p0, p1, w, h, m, drop=()):
    d = Vector(p1) - Vector(p0)
    c = (Vector(p0) + Vector(p1)) / 2
    yaw = math.atan2(d.y, d.x)
    pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
    return cbox((d.length, w, h), tuple(c), m, rot=(0, pitch, yaw), drop=drop)


# ---------------------------------------------------------------- wall frame (local wall coordinates)
FR = [0.0, 0.0]
T = 1.0


def L(rot, u, v, z=0.0):
    c, s = math.cos(rot), math.sin(rot)
    return (FR[0] + u * c - v * s, FR[1] + u * s + v * c, z)


def wbox(rot, u0, u1, v0, v1, z0, z1, m, bevel=0.0, drop=()):
    c = L(rot, (u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
    return cbox((u1 - u0, v1 - v0, z1 - z0), c, m, rot=(0, 0, rot), bevel=bevel, drop=drop)


def wbeam(rot, a, b, v0, v1, w, m, drop=()):
    (u0, z0), (u1, z1) = a, b
    du, dz = u1 - u0, z1 - z0
    Ln = math.hypot(du, dz)
    th = -math.atan2(dz, du)
    c = L(rot, (u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
    return cbox((Ln, v1 - v0, w), c, m, rot=(0, th, rot), drop=drop)


def free_spans(u0, u1, holes, za, zb):
    cuts = sorted((a, b) for a, b, hz0, hz1 in holes if hz0 < zb - 1e-3 and hz1 > za + 1e-3)
    out, cur = [], u0
    for a, b in cuts:
        if a > cur + 0.05:
            out.append((cur, min(a, u1)))
        cur = max(cur, b)
    if u1 > cur + 0.05:
        out.append((cur, u1))
    return out


def wall_body(rot, d, u0, u1, z0, z1, holes, m, v0=None, v1=None):
    v0 = -d if v0 is None else v0
    v1 = -d + T if v1 is None else v1
    cuts = sorted(set([u0, u1] + [x for a, b, _, _ in holes for x in (a, b) if u0 < x < u1]))
    for ua, ub in zip(cuts, cuts[1:]):
        mid = (ua + ub) / 2
        gaps = sorted((hz0, hz1) for a, b, hz0, hz1 in holes if a < mid < b)
        z = z0
        for g0, g1 in gaps:
            if g0 > z + 0.01:
                wbox(rot, ua, ub, v0, v1, z, min(g0, z1), m)
            z = max(z, g1)
        if z1 > z + 0.01:
            wbox(rot, ua, ub, v0, v1, z, z1, m)


def inner_skin(rot, d, u0, u1, z0, z1, holes, m='PlasterIn'):
    """Single-sided whitewash on the inner face of a wall."""
    vi = -d + T
    keep = ('-y', '+x', '-x', '+z', '-z')
    cuts = sorted(set([u0, u1] + [x for a, b, _, _ in holes for x in (a, b) if u0 < x < u1]))
    for ua, ub in zip(cuts, cuts[1:]):
        mid = (ua + ub) / 2
        gaps = sorted((hz0, hz1) for a, b, hz0, hz1 in holes if a < mid < b)
        z = z0
        for g0, g1 in gaps:
            if g0 > z + 0.01:
                wbox(rot, ua, ub, vi, vi + 0.02, z, min(g0, z1), m, drop=keep)
            z = max(z, g1)
        if z1 > z + 0.01:
            wbox(rot, ua, ub, vi, vi + 0.02, z, z1, m, drop=keep)


def framing(rot, d, u0, u1, z0, z1, holes, rails, step=3.0, bw=0.55, proud=0.24, braces=True, corner=0.8, m='Wood'):
    """Timber frame on the outer face of a wall: posts, plates, rails and braces."""
    v0, v1 = -d - proud, -d + 0.02
    dw = ('+y',)
    fixed = [u0 + corner / 2, u1 - corner / 2]
    for a, b, hz0, hz1 in holes:
        fixed += [a - bw / 2, b + bw / 2]
    fixed = sorted(x for x in fixed if u0 <= x <= u1)
    merged = []
    for x in fixed:
        if merged and x - merged[-1] < bw * 1.6:
            merged[-1] = (merged[-1] + x) / 2
        else:
            merged.append(x)
    posts = list(merged)
    for p, q in zip(merged, merged[1:]):
        mid = (p + q) / 2
        if any(a - bw < mid < b + bw for a, b, hz0, hz1 in holes if hz0 < z1 and hz1 > z0 + 1.0 and hz0 < z0 + 1.0):
            continue
        n = max(1, math.ceil((q - p) / step))
        posts += [p + (q - p) * k / n for k in range(1, n)]
    posts.sort()
    for x in posts:
        w = corner if (abs(x - u0) < corner or abs(x - u1) < corner) else bw
        spans = [(z0, z1)]
        for a, b, hz0, hz1 in holes:
            if a < x < b:
                spans = [(s0, min(s1, hz0)) for s0, s1 in spans] + [(max(s0, hz1), s1) for s0, s1 in spans]
        for s0, s1 in spans:
            if s1 - s0 > 0.2:
                wbox(rot, x - w / 2, x + w / 2, v0, v1 + (0.04 if w == corner else 0), s0, s1, m, drop=dw)
    levels = [(z0, z0 + bw)] + [(zr, zr + bw * 0.85) for zr in rails] + [(z1 - bw, z1)]
    for za, zb in levels:
        for a, b in free_spans(u0, u1, holes, za, zb):
            wbox(rot, a, b, v0 - 0.03, v1, za, zb, 'WoodD', drop=dw)
    if not braces:
        return
    zA = z0 + bw
    zB = rails[-1] if rails else z1 - bw
    for p, q in zip(posts, posts[1:]):
        if q - p < 1.6:
            continue
        mid = (p + q) / 2
        if any(a < mid < b and hz0 < zB and hz1 > zA for a, b, hz0, hz1 in holes):
            continue
        side = 1 if mid < (u0 + u1) / 2 else -1
        pl, ql = p + bw / 2, q - bw / 2
        a, b = ((pl, zA), (ql, zB)) if side > 0 else ((pl, zB), (ql, zA))
        wbeam(rot, a, b, v0 + 0.02, v1 - 0.02, bw * 0.8, m, drop=dw + ('-x', '+x'))


def stone_face(rot, d, u0, u1, z0, z1, holes, seed, out=0.28, p=0.5, ch=(0.75, 1.0), m='StoneM', damp=None):
    """Coursed stone wall: the slab plus proud blocks in three tones. damp(x, y) -> z: blocks under it go dark and a
    thin dark skin with a ragged top covers the slab (rising damp from the river)."""
    rr = random.Random(seed)
    wall_body(rot, d, u0, u1, z0, z1, holes, m, v0=-d - out, v1=-d + T)
    if damp is not None:
        u = u0
        while u < u1 - 0.01:
            ub = min(u + 0.8, u1)
            px, py, _ = L(rot, (u + ub) / 2, 0.0)
            top = damp(px, py)
            if top > max(z0, 0.0) + 0.1:
                wbox(rot, u, ub, -d - out - 0.03, -d - out + 0.01, max(z0, WATER + 0.6), top, 'StoneDamp',
                     drop=('+y',))
            u = ub
    z = z0
    course = 0
    while z < z1 - 0.2:
        h = min(rr.uniform(*ch), z1 - z)
        u = u0 + (0.6 if course % 2 else 0.0)
        while u < u1 - 0.3:
            w = rr.uniform(1.2, 2.2)
            ub = min(u + w, u1)
            mid = (u + ub) / 2
            if not any(a - 0.2 < mid < b + 0.2 and hz0 - 0.2 < z + h and hz1 + 0.2 > z for a, b, hz0, hz1 in holes) \
                    and rr.random() < p:
                mm = rr.choice(('StoneL', 'StoneD', 'StoneL'))
                if damp is not None:
                    px, py, _ = L(rot, mid, 0.0)
                    if z + h * 0.5 < damp(px, py):
                        mm = 'StoneDamp' if rr.random() < 0.7 else 'StoneW'
                if z + h < WATER + 1.0:
                    mm = 'StoneW'
                wbox(rot, u + 0.07, ub - 0.07, -d - out - 0.07, -d - out + 0.02, z + 0.07, z + h - 0.07, mm,
                     drop=('+y',))
            u = ub
        z += h
        course += 1


def quoins(rot, d, u, z0, z1, seed, side=1):
    """Alternating long / short corner stones at u (side = which way the long stone runs)."""
    rr = random.Random(seed)
    z = z0
    k = 0
    while z < z1 - 0.3:
        h = min(rr.uniform(0.85, 1.05), z1 - z)
        w = 1.7 if k % 2 == 0 else 1.0
        a, b = (u, u + side * w) if side > 0 else (u - w, u)
        if side < 0:
            a, b = u + side * w, u
        wbox(rot, min(a, b), max(a, b), -d - 0.4, -d - 0.25, z + 0.05, z + h - 0.05, 'StoneL', drop=('+y',))
        z += h
        k += 1


# ---------------------------------------------------------------- windows, doors, lamps
def window(rot, d, u, z0, w, h, lit=True, shutters=True, frame='Wood', out=0.3, arch=False, sill=True):
    """Window panel through the wall (lit both sides), frame, cross, shutters and sill on the outer face."""
    v_out = -d - out
    wbox(rot, u - w / 2, u + w / 2, -d - 0.12, -d + T + 0.04, z0, z0 + h, 'Glow' if lit else 'DarkGlass')
    fw = 0.28
    for a, b, za, zb in ((u - w / 2 - fw, u - w / 2, z0, z0 + h), (u + w / 2, u + w / 2 + fw, z0, z0 + h),
                         (u - w / 2 - fw, u + w / 2 + fw, z0 + h, z0 + h + fw)):
        wbox(rot, a, b, v_out, -d + 0.02, za, zb, frame, drop=('+y',))
    wbox(rot, u - 0.08, u + 0.08, -d - 0.2, -d - 0.1, z0, z0 + h, 'WoodD', drop=('+y',))
    wbox(rot, u - w / 2, u + w / 2, -d - 0.2, -d - 0.1, z0 + h * 0.55, z0 + h * 0.55 + 0.14, 'WoodD', drop=('+y',))
    if sill:
        wbox(rot, u - w / 2 - 0.4, u + w / 2 + 0.4, v_out - 0.25, -d + 0.02, z0 - 0.3, z0, 'StoneL' if frame != 'Wood'
             else 'WoodD', drop=('+y',))
    if shutters:
        for sg in (-1, 1):
            a = u + sg * (w / 2 + fw + 0.05)
            b = a + sg * w * 0.55
            wbox(rot, min(a, b), max(a, b), v_out - 0.12, v_out + 0.02, z0 + 0.05, z0 + h - 0.05, 'Shutter',
                 drop=('+y',))
            wbox(rot, min(a, b) + 0.1, max(a, b) - 0.1, v_out - 0.18, v_out - 0.1, z0 + h * 0.5 - 0.1,
                 z0 + h * 0.5 + 0.1, 'WoodD', drop=('+y',))
    if arch:
        n = 5
        for k in range(n):
            a0 = math.pi * k / n
            a1 = math.pi * (k + 1) / n
            rr_ = w / 2 + fw
            pts = [(math.cos(a0) * rr_, math.sin(a0) * rr_), (math.cos(a0) * (rr_ + 0.75), math.sin(a0) * (rr_ + 0.75)),
                   (math.cos(a1) * (rr_ + 0.75), math.sin(a1) * (rr_ + 0.75)), (math.cos(a1) * rr_, math.sin(a1) * rr_)]
            c = L(rot, u, -d - out * 0.5 - 0.06, z0 + h)
            prism([(x, z) for x, z in pts], out + 0.15, c, 'StoneL' if k != 2 else 'StoneM', rot=(0, 0, rot))
        # glass in the arch head
        c = L(rot, u, -d + (T - out - 0.04) / 2, z0 + h)
        pts = [(math.cos(math.pi * k / 6) * (w / 2), math.sin(math.pi * k / 6) * (w / 2)) for k in range(7)]
        prism(pts, T + out + 0.08, c, 'Glow' if lit else 'DarkGlass', rot=(0, 0, rot))


def lantern(x, y, z, hang=0.0, k=1.0):
    if hang:
        seg_between((x, y, z + 1.15 * k), (x, y, z + 1.15 * k + hang), 0.04, 'Metal', segs=4)
    cbox((0.75 * k, 0.75 * k, 0.12 * k), (x, y, z), 'Metal')
    cbox((0.55 * k, 0.55 * k, 0.8 * k), (x, y, z + 0.45 * k), 'Flame')
    for sx in (-1, 1):
        for sy in (-1, 1):
            cbox((0.08 * k, 0.08 * k, 0.8 * k), (x + sx * 0.3 * k, y + sy * 0.3 * k, z + 0.45 * k), 'Metal',
                 drop=('+z', '-z'))
    cyl(0.55 * k, 0.45 * k, (x, y, z + 0.85 * k), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))


def wall_lantern(x, y, z, nx, ny):
    bx, by = x + nx * 0.9, y + ny * 0.9
    beam3((x, y, z + 1.6), (bx, by, z + 1.6), 0.14, 0.14, 'Metal')
    beam3((x, y, z + 0.9), (bx - nx * 0.3, by - ny * 0.3, z + 1.55), 0.1, 0.1, 'Metal')
    lantern(bx, by, z + 0.2, hang=0.25)


def door_leaf(p, yaw, w, h, m='Door'):
    """Plank door leaf hinged at p, opening along yaw."""
    c, s = math.cos(yaw), math.sin(yaw)
    cx, cy = p[0] + c * w / 2, p[1] + s * w / 2
    cbox((w, 0.22, h), (cx, cy, p[2] + h / 2), m, rot=(0, 0, yaw))
    for zz in (0.8, h - 1.0):
        cbox((w - 0.2, 0.3, 0.18), (cx, cy, p[2] + zz), 'Metal', rot=(0, 0, yaw))
    cbox((w * 0.9, 0.28, 0.25), (cx, cy, p[2] + h * 0.5), 'BoardsD', rot=(0, 0, yaw))


# ---------------------------------------------------------------- mill props
def sack(x, y, z, yaw=0.0, lying=False, seed=0, tone=None, s=1.0):
    return (sack_fat if A3 else sack_round if A2 else sack_v1)(x, y, z, yaw, lying, seed, tone, s)


def sack_fat(x, y, z, yaw=0.0, lying=False, seed=0, tone=None, s=1.0):
    """A3 flour sack: wide, flattened, sagging body (w : d : h = 1 : 0.8 : 1.2), rounded top gathered into a short
    tied tuft (tuft + tie < 15 % of the height), no cone. Lying sacks: neck along local +X, squashed flat. ~130 tris."""
    rr = random.Random(seed)
    m = tone or rr.choice(('Sack', 'Sack', 'SackD'))
    if lying:
        A_, B_, H_ = 0.36 * s, 0.56 * s, 1.38 * s       # half-height (z), half-width (y), length (x)
    else:
        A_, B_, H_ = 0.53 * s, 0.42 * s, 1.26 * s       # half-width (x), half-depth (y), height (z)
    lean = rr.uniform(0.06, 0.14) * s * (0.4 if lying else 1.0)
    jit = [rr.uniform(-0.05, 0.05) for _ in range(96)]

    def to_world(bm):
        for v in bm.verts:
            a, b_, h = v.co
            v.co = Vector((h - H_ / 2, b_, a + A_ * 0.9)) if lying else Vector((a, b_, h))
        xform(bm, (x, y, z), (rr.uniform(-0.03, 0.03), rr.uniform(-0.03, 0.03), yaw))

    Hb = H_ * 0.92
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)
    for i, v in enumerate(bm.verts):
        t = (v.co.z + 1) / 2                     # 0 base .. 1 top
        r = math.hypot(v.co.x, v.co.y)
        # squircle cross-section: a filled cloth sack is boxy, not round
        sx = math.copysign(abs(v.co.x) ** 0.6, v.co.x) if r > 1e-6 else 0.0
        sy = math.copysign(abs(v.co.y) ** 0.6, v.co.y) if r > 1e-6 else 0.0
        k = (1.0 + jit[i % 96]) * (1.08 - 0.22 * t)          # settled: full at the bottom, slimmer at the top
        if t > 0.8:                                          # top folds in towards the tie
            k *= max(0.25, 1.0 - (t - 0.8) * 3.2)
        a, b_ = sx * A_ * k, sy * B_ * k
        h = max(t, 0.06) * Hb
        if 0.6 < t < 0.95:                                   # slumped shoulders
            h -= 0.05 * s
        a += lean * t * t                                    # sagging to one side
        if lying and a < -A_ * 0.8:
            a = -A_ * 0.8
        v.co = Vector((a, b_, h))
    to_world(bm)
    link(bm, m)
    # short tied tuft: rope tie + a small gathered knob (no cone)
    tx = lean
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=0.12 * s, radius2=0.11 * s, depth=0.07 * s)
    bmesh.ops.translate(bm, vec=(tx, 0, Hb - 0.04 * s), verts=bm.verts)
    to_world(bm)
    link(bm, 'Rope')
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=0, radius=0.16 * s)
    for v in bm.verts:
        v.co = Vector((v.co.x * 1.4 + tx, v.co.y * 0.8, v.co.z * 0.6 + Hb + 0.05 * s))
    to_world(bm)
    link(bm, m)
    # stencilled stripe on the front (miller's mark), not a ring: one flat patch
    if not lying:
        cbox((A_ * 1.1, 0.04, 0.14 * s), (0, 0, 0), 'SackBand').matrix_world = (
            Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z')
            @ Matrix.Translation((lean * 0.2, -B_ * 0.96, Hb * 0.42)))


def sack_round(x, y, z, yaw=0.0, lying=False, seed=0, tone=None, s=1.0):
    """A2 flour sack: soft ellipsoid body with a flat base, shoulders pinched into a tied neck with a flared tuft,
    a band round the belly. Lying sacks have the neck along local +X. ~140 tris."""
    rr = random.Random(seed)
    m = tone or rr.choice(('Sack', 'Sack', 'SackD'))
    if lying:
        A_, B_, H_ = 0.42 * s, 0.53 * s, 1.5 * s       # half-height (z), half-width (y), length (x)
    else:
        A_, B_, H_ = 0.56 * s, 0.44 * s, 1.3 * s       # half-width (x), half-depth (y), height (z)
    jit = [rr.uniform(-0.06, 0.06) for _ in range(64)]

    def to_world(bm):
        # local frame: p = (a, b, h): a, b across the body, h along the body axis from the base (0) to the neck (H_)
        for v in bm.verts:
            a, b_, h = v.co
            v.co = Vector((h - H_ / 2, b_, a + A_ * 0.92)) if lying else Vector((a, b_, h))
        xform(bm, (x, y, z), (rr.uniform(-0.04, 0.04), rr.uniform(-0.04, 0.04), yaw))

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
    Hb = H_ * 0.84
    for i, v in enumerate(bm.verts):
        t = (v.co.z + 1) / 2                     # 0 base .. 1 top
        k = 1.0 + jit[i % 64]
        if t > 0.78:                             # rounded shoulders gathered into the neck
            k *= max(0.4, 1.0 - (t - 0.78) * 2.6)
        a, b_ = v.co.x * A_ * k, v.co.y * B_ * k
        h = max(t, 0.1) * Hb                     # flat base / flat underside
        if lying and a < -A_ * 0.78:
            a = -A_ * 0.78
        v.co = Vector((a, b_, h))
    to_world(bm)
    link(bm, m)
    # neck, tie and tuft
    for (r1, r2, h0, dh, mm) in ((0.2, 0.12, Hb - 0.1 * s, 0.24 * s, m), (0.15, 0.15, Hb + 0.06 * s, 0.09 * s, 'Rope'),
                                 (0.09, 0.17, Hb + 0.13 * s, 0.12 * s, m)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=mm != 'Rope', cap_tris=False, segments=6, radius1=r1 * s, radius2=r2 * s,
                              depth=dh)
        bmesh.ops.translate(bm, vec=(0, 0, h0 + dh / 2), verts=bm.verts)
        to_world(bm)
        link(bm, mm)
    # belly band
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=8, radius1=1.0, radius2=1.0, depth=0.16 * s)
    for v in bm.verts:
        v.co = Vector((v.co.x * A_ * 1.04, v.co.y * B_ * 1.04, v.co.z + Hb * 0.42))
    to_world(bm)
    link(bm, 'SackBand')


def sack_v1(x, y, z, yaw=0.0, lying=False, seed=0, tone=None, s=1.0):
    """Flour sack: rounded body, pinched tied neck, a blue-grey band. ~60 tris."""
    rr = random.Random(seed)
    m = tone or rr.choice(('Sack', 'Sack', 'SackD'))
    sx, sy, sz = 1.15 * s, 0.85 * s, 1.45 * s
    if lying:
        sx, sz = 1.55 * s, 0.8 * s
        sy = 1.05 * s
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.28, segments=1, affect='EDGES', profile=0.5)
    for v in bm.verts:   # belly
        if not lying and v.co.z > 0.2:
            v.co.x *= 0.82
            v.co.y *= 0.85
    xform(bm, (x, y, z + sz / 2), (rr.uniform(-0.05, 0.05), rr.uniform(-0.05, 0.05), yaw), (sx, sy, sz))
    link(bm, m)
    c, s_ = math.cos(yaw), math.sin(yaw)
    if lying:
        nx, ny = x + c * sx * 0.55, y + s_ * sx * 0.55
        cyl(0.24 * s, 0.4 * s, (nx, ny, z + sz * 0.5), m, segs=5, r2=0.14 * s, rot=(0, math.pi / 2, yaw), bottom=False)
        cbox((0.22 * s, sy + 0.04, sz * 0.98), (x - c * sx * 0.12, y - s_ * sx * 0.12, z + sz * 0.5), 'SackBand',
             rot=(0, 0, yaw), drop=('-z',))
    else:
        cyl(0.26 * s, 0.42 * s, (x, y, z + sz - 0.06), m, segs=5, r2=0.12 * s, bottom=False)
        cyl(0.17 * s, 0.1 * s, (x, y, z + sz + 0.1), 'Rope', segs=5, caps=False)
        cbox((sx * 0.9, sy * 0.93 + 0.04, 0.22 * s), (x, y, z + sz * 0.4), 'SackBand', rot=(0, 0, yaw), drop=('-z', '+z'))


def sack_pile(x, y, z, yaw, rows, seed):
    """rows: list of counts from the bottom; lying sacks side by side, staggered."""
    c, s = math.cos(yaw), math.sin(yaw)
    k = 0
    for lvl, n in enumerate(rows):
        for i in range(n):
            lx = (i - (n - 1) / 2) * 1.12
            sack(x + c * lx, y + s * lx, z + lvl * (0.66 if A3 else 0.78), yaw + math.pi / 2 + random.Random(seed + k).uniform(-0.15, 0.15),
                 lying=True, seed=seed + k)
            k += 1


def millstone_disc(c, r, th, m, axis_rot=(0, 0, 0), furrows=6, seed=0):
    """Millstone as a disc on its own local Z (rotated by axis_rot), with a dark eye and furrows on the top face."""
    cx, cy, cz = c
    o = cyl(r, th, (0, 0, 0), m, segs=16)
    R_ = Matrix.Rotation(axis_rot[2], 4, 'Z') @ Matrix.Rotation(axis_rot[1], 4, 'Y') @ Matrix.Rotation(axis_rot[0], 4, 'X')
    o.matrix_world = Matrix.Translation(c) @ R_ @ Matrix.Translation((0, 0, -th / 2))
    # eye and iron band
    cyl(r * 0.2, 0.04, (0, 0, 0), 'Metal', segs=8, caps=True, bottom=False).matrix_world = Matrix.Translation(c) @ R_ @ Matrix.Translation((0, 0, th / 2 - 0.02))
    ring((0, 0, 0), r + 0.04, r - 0.08, th * 0.4, 'Iron', seg=16, axis='z', sides=False).matrix_world = Matrix.Translation(c) @ R_
    for k in range(furrows):
        a = 2 * math.pi * k / furrows + 0.3
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        drop_faces(bm, ('-z',))
        bmesh.ops.scale(bm, vec=(r * 0.68, 0.12, 0.03), verts=bm.verts)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ R_ @ Matrix.Rotation(a, 4, 'Z') @
                            Matrix.Translation((r * 0.56, 0.12, th / 2)) @ Matrix.Rotation(0.5, 4, 'Z'), verts=bm.verts)
        link(bm, 'MillD')


def barrel(x, y, z, h=2.2, r=0.85, lid='Boards'):
    cyl(r, h, (x, y, z), 'Boards', segs=10, r2=r * 0.92)
    for hz in (0.3, h - 0.35):
        ring((x, y, z + hz), r + 0.04, r - 0.05, 0.16, 'Metal', seg=10, axis='z', sides=False)


def cart(x, y, z, yaw, seed=0):
    """Two-wheeled cart, shafts on the ground, loaded with flour sacks."""
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)
    R = 1.6
    for sg in (-1, 1):
        wc = P(0, sg * 1.95, R)
        torus(R - 0.12, 0.16, wc, 'Wood', seg=12, ring_=4, rot=(math.pi / 2, 0, yaw), flat=1.4)
        torus(R - 0.02, 0.06, wc, 'Metal', seg=12, ring_=3, rot=(math.pi / 2, 0, yaw))
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.2
            p0 = Vector(wc)
            off = Vector((math.cos(a) * c, math.cos(a) * s, math.sin(a)))
            beam3(p0 + off * 0.3, p0 + off * (R - 0.2), 0.12, 0.12, 'Wood')
        cyl(0.3, 0.5, wc, 'WoodD', segs=6, rot=(math.pi / 2, 0, yaw))
    beam3(P(0, -2.2, R), P(0, 2.2, R), 0.25, 0.25, 'WoodD')
    cbox((4.4, 3.2, 0.25), P(0.3, 0, R + 0.4), 'Boards', rot=(0, 0, yaw))
    for sg in (-1, 1):
        cbox((4.4, 0.15, 0.7), P(0.3, sg * 1.55, R + 0.85), 'BoardsD', rot=(0, 0, yaw))
        for lx in (-1.7, 0.3, 2.3):
            cbox((0.18, 0.18, 1.1), P(lx, sg * 1.6, R + 0.85), 'Wood', rot=(0, 0, yaw))
    cbox((0.15, 3.2, 0.7), P(-1.85, 0, R + 0.85), 'BoardsD', rot=(0, 0, yaw))
    for sg in (-1, 1):
        beam3(P(2.2, sg * 0.9, R + 0.25), P(5.8, sg * 0.75, 0.25), 0.2, 0.22, 'Wood')
    cbox((0.3, 0.3, 0.55), P(5.8, 0, 0.27), 'StoneD')
    k = 0
    for lvl, n in enumerate((3, 2)):
        for i in range(n):
            lx = 0.3 + (i - (n - 1) / 2) * 1.2
            sack(*P(lx, 0.0, R + 0.53 + lvl * 0.8), yaw=yaw + random.Random(seed + k).uniform(-0.12, 0.12),
                 lying=True, seed=seed * 7 + k)
            k += 1
    sack(*P(-1.2, 0.9, R + 0.53 + 1.6), yaw=yaw + 0.3, lying=True, seed=seed * 7 + 9)


def sign_board(x, y, z, nx, ny):
    """Hanging sign on an iron arm: a board with a gold water wheel and a wheat sheaf."""
    yaw = math.atan2(ny, nx)
    ex, ey = x + nx * 3.0, y + ny * 3.0
    beam3((x, y, z), (ex, ey, z), 0.18, 0.18, 'Metal')
    beam3((x, y, z - 1.2), (x + nx * 1.6, y + ny * 1.6, z - 0.05), 0.12, 0.12, 'Metal')
    cx_, cy_ = x + nx * 1.9, y + ny * 1.9
    for sg in (-1, 1):
        seg_between((cx_ + nx * sg * 0.9, cy_ + ny * sg * 0.9, z), (cx_ + nx * sg * 0.9, cy_ + ny * sg * 0.9, z - 0.55),
                    0.035, 'Metal', segs=4)
    cbox((2.3, 0.16, 2.1), (cx_, cy_, z - 1.65), 'Door', rot=(0, 0, yaw), bevel=0.05)
    cbox((2.45, 0.1, 2.25), (cx_, cy_, z - 1.65), 'WoodD', rot=(0, 0, yaw))
    for sg in (-1, 1):
        px, py = cx_ - ny * sg * 0.1, cy_ + nx * sg * 0.1
        wc = (px, py, z - 1.6)
        torus(0.62, 0.07, wc, 'Gold', seg=12, ring_=3, rot=(math.pi / 2, 0, yaw))
        for k in range(4):
            a = math.pi * k / 4
            cbox((1.25, 0.06, 0.08), wc, 'Gold', rot=(a, 0, yaw) if False else (0, a, yaw))
        for k in range(8):
            a = 2 * math.pi * k / 8
            cbox((0.1, 0.07, 0.3), (px + nx * math.cos(a) * 0.7, py + ny * math.cos(a) * 0.7, z - 1.6 + math.sin(a) * 0.7),
                 'Gold', rot=(0, -a, yaw))


# ---------------------------------------------------------------- water wheel and gearing
def wheel_point(c, r, a, dx=0.0):
    return (c[0] + dx, c[1] + r * math.cos(a), c[2] + r * math.sin(a))


def water_wheel(c, R, W, kind='over', nb=24, arms=8, seed=0):
    """Water wheel in the YZ plane (axle along X) centred on c."""
    rr = random.Random(seed)
    cx, cy, cz = c
    sh = 0.26
    rin = R - 1.15 if kind == 'over' else R - 0.9
    for sg in (-1, 1):
        xs = cx + sg * (W / 2 - sh / 2)
        ring((xs, cy, cz), R, rin, sh, 'WoodW' if kind == 'over' else 'Wood', seg=nb)
        ring((xs + sg * (sh / 2 + 0.02), cy, cz), R + 0.03, R - 0.22, 0.06, 'Iron', seg=nb, sides=False)
        for k in range(arms):      # spokes (two per side, slightly offset like a clasp-arm wheel)
            a = 2 * math.pi * k / arms + (0.0 if sg < 0 else 0.0)
            p0 = Vector(wheel_point(c, 0.75, a, sg * (W / 2 - 0.4)))
            p1 = Vector(wheel_point(c, rin + 0.1, a, sg * (W / 2 - 0.4)))
            mid = (p0 + p1) / 2
            o = cbox(((p1 - p0).length, 0.3, 0.34), (0, 0, 0), 'Wood')
            o.matrix_world = Matrix.Translation(mid) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    # sole (inner drum)
    xcyl(rin + 0.02, cx - W / 2 + sh, cx + W / 2 - sh, cy, cz, 'WoodD', segs=nb, caps=False)
    # buckets / paddles
    for k in range(nb):
        a = 2 * math.pi * k / nb
        if kind == 'over':
            mid = wheel_point(c, (R + rin) / 2, a)
            cbox((W - 2 * sh, 1.12, 0.12), mid, 'WoodW', rot=(a + 0.45, 0, 0), drop=('-x', '+x'))
        else:
            mid = wheel_point(c, R - 0.25, a)
            cbox((W + 0.1, 1.5, 0.14), mid, 'WoodW', rot=(a, 0, 0))
    # hub and iron straps
    xcyl(0.95, cx - W * 0.35, cx + W * 0.35, cy, cz, 'WoodD', segs=8)
    for sg in (-1, 1):
        ring((cx + sg * W * 0.33, cy, cz), 1.0, 0.8, 0.14, 'Metal', seg=8, sides=False)


def pit_wheel(c, R, nteeth=28):
    """Vertical gear on the axle inside the mill (YZ plane), cogs on its -X face."""
    cx, cy, cz = c
    ring(c, R, R - 0.45, 0.4, 'Wood', seg=nteeth)
    for k in range(4):
        a = math.pi * k / 4
        p = Vector(c)
        cbox((0.3, 2 * R - 0.4, 0.32), tuple(p), 'WoodD', rot=(a, 0, 0))
    for k in range(nteeth):
        a = 2 * math.pi * k / nteeth
        cbox((0.42, 0.22, 0.32), wheel_point(c, R - 0.22, a, -0.4), 'WoodL', rot=(a, 0, 0), drop=('+x',))


def spur_wheel(c, R, nteeth=24, m='Wood'):
    """Horizontal gear (XY plane) with radial cogs."""
    ring(c, R, R - 0.4, 0.35, m, seg=nteeth, axis='z')
    for k in range(4):
        cbox((2 * R - 0.3, 0.26, 0.3), c, 'WoodD', rot=(0, 0, math.pi * k / 4))
    for k in range(nteeth):
        a = 2 * math.pi * k / nteeth
        cbox((0.36, 0.2, 0.3), (c[0] + math.cos(a) * (R + 0.15), c[1] + math.sin(a) * (R + 0.15), c[2]), 'WoodL',
             rot=(0, 0, a), drop=('-x',))


def lantern_gear(c, r, h, staves=8):
    """Wallower / lantern pinion: two discs and vertical staves (XY plane)."""
    for dz in (-h / 2, h / 2):
        cyl(r + 0.15, 0.18, (c[0], c[1], c[2] + dz - 0.09), 'WoodD', segs=staves)
    for k in range(staves):
        a = 2 * math.pi * k / staves + math.pi / staves
        cyl(0.09, h, (c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2] - h / 2), 'WoodL', segs=4, caps=False)


def mill_works(xa, wy, wz, x_stone, wall_x, label, R_pit=2.6):
    """Pit wheel on the axle (kolo group handled by the caller), wallower + upright shaft + spur wheel (wal_),
    stone nut + spindle + runner (zarna_), hurst, bed stone, tun, hopper. xa = x of the pit wheel."""
    xs_ = xa - 0.4 - 0.85          # upright shaft x (wallower meshes the face cogs at the top of the pit wheel)
    z_top = wz + R_pit - 0.2
    with group('wal_' + label + '_', (xs_, wy, 0.0)):
        cyl(0.32, 9.0 - 0.3, (xs_, wy, 0.3), 'WoodD', segs=8)
        lantern_gear((xs_, wy, z_top), 0.85, 0.8)
        spur_wheel((xs_, wy, 7.9), 2.2, 24)
        for zz in (z_top - 0.8, 7.4):
            ring((xs_, wy, zz), 0.4, 0.3, 0.14, 'Metal', seg=8, axis='z', sides=False)
    bb(xs_ - 0.5, xs_ + 0.5, wy - 0.5, wy + 0.5, 0.0, 0.3, 'StoneD')          # footstep bearing
    x_nut = xs_ - 2.2 - 0.85
    # hurst (stone platform frame)
    H = 1.4
    for sx in (-1, 1):
        for sy in (-1, 1):
            bb(x_nut + sx * 1.55 - 0.25, x_nut + sx * 1.55 + 0.25, wy + sy * 1.55 - 0.25, wy + sy * 1.55 + 0.25, 0.0, H,
               'Wood')
    bb(x_nut - 1.9, x_nut + 1.9, wy - 1.9, wy + 1.9, H - 0.3, H, 'Boards')
    for sy in (-1, 1):
        bb(x_nut - 1.95, x_nut + 1.95, wy + sy * 1.75 - 0.2, wy + sy * 1.75 + 0.2, H - 0.55, H - 0.25, 'WoodD')
    # bed stone + runner (runner in zarna_) inside a low tun of boards
    millstone_disc((x_nut, wy, H + 0.25), 1.5, 0.5, 'MillD', furrows=0)
    cyl(1.72, 0.75, (x_nut, wy, H), 'Boards', segs=12, caps=False)
    ring((x_nut, wy, H + 0.72), 1.78, 1.6, 0.1, 'WoodD', seg=12, axis='z', sides=False)
    with group('zarna_' + label + '_', (x_nut, wy, 0.0)):
        millstone_disc((x_nut, wy, H + 0.78), 1.42, 0.52, 'Mill', furrows=6)
        cyl(0.13, 7.9 - (H + 1.0), (x_nut, wy, H + 1.0), 'Metal', segs=6, caps=False)
        spur_wheel((x_nut, wy, 7.9), 0.62, 8, m='WoodD')
    # hopper on a horse (frame), shoe to the eye
    hx, hy = x_nut - 0.25, wy - 0.15
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam3((x_nut + sx * 1.35, wy + sy * 1.35, H), (hx + sx * 0.85, hy + sy * 0.85, H + 2.45), 0.16, 0.16, 'WoodL')
    cyl(0.32, 1.5, (hx, hy, H + 2.3), 'BoardsD', segs=4, r2=1.45, rot=(0, 0, math.pi / 4), bottom=False)
    cyl(1.38, 0.08, (hx, hy, H + 3.72), 'Grain', segs=4, rot=(0, 0, math.pi / 4), bottom=False)
    beam3((hx, hy, H + 2.3), (x_nut + 0.05, wy, H + 1.2), 0.35, 0.18, 'Boards')
    # meal spout and sack under it
    beam3((x_nut - 1.6, wy - 0.4, H + 0.3), (x_nut - 2.3, wy - 0.4, 0.95), 0.4, 0.3, 'Boards')
    sack(x_nut - 2.65, wy - 0.4, 0.15, 0.2, seed=label.__hash__() % 50 + 3, tone='Sack')
    if A2:
        flour_spill(x_nut - 2.6, wy - 0.5, 0.75, 990, z=0.14)
    else:
        bb(x_nut - 3.4, x_nut - 1.9, wy - 1.2, wy + 0.4, 0.15, 0.17, 'Flour')
    # bearing beam (bridge tree) over the spur wheel holding the shaft and spindle tops
    bb(x_nut - 0.4, xs_ + 0.6, wy - 0.3, wy + 0.3, 8.45, 9.0, 'WoodD')
    for xx in (x_nut, xs_):
        cyl(0.42, 0.25, (xx, wy, 8.2), 'Metal', segs=6)
    return x_nut


# ---------------------------------------------------------------- roof
def gable_roof_x(x0, x1, yc, half, z_wall, pitch, over, seed, battens=4):
    """Gable roof, ridge along X at y = yc."""
    tp = math.tan(pitch)
    Lx = x1 - x0
    xm = (x0 + x1) / 2
    zr = z_wall + 0.5 + half * tp
    for sg in (-1, 1):
        a = pitch if sg < 0 else -pitch
        up = Vector((0, -sg * math.cos(pitch), math.sin(pitch)))
        nrm = Vector((0, sg * math.sin(pitch), math.cos(pitch)))
        eave = Vector((xm, yc + sg * (half + over), z_wall + 0.5 - over * tp))
        ridge = Vector((xm, yc, zr))
        Ls = (ridge - eave).length + 0.25
        c = (eave + ridge) / 2 + up * 0.125 - nrm * 0.25
        cbox((Lx, Ls, 0.5), tuple(c), 'Roof', rot=(a, 0, 0))
        for k in range(battens):
            p = eave + up * (1.0 + k * (Ls - 1.6) / (battens - 0.5)) + nrm * 0.06
            cbox((Lx + 0.04, 0.42, 0.2), tuple(p), 'RoofStrip', rot=(a, 0, 0))
        p = eave + nrm * -0.1
        cbox((Lx + 0.1, 0.45, 0.75), tuple(p), 'RoofEdge', rot=(a, 0, 0))
        for xb in (x0, x1):
            beam3((xb, eave.y + sg * 0.1, eave.z - 0.15), (xb, yc, zr + 0.05), 0.4, 0.75, 'Wood')
    cbox((Lx + 0.3, 0.8, 0.8), (xm, yc, zr + 0.05), 'RoofEdge', rot=(math.pi / 4, 0, 0))
    return zr


def gable_roof_y(y0, y1, xc, half, z_wall, pitch, over, battens=4, barge=True):
    """Gable roof, ridge along Y at x = xc."""
    tp = math.tan(pitch)
    Ly = y1 - y0
    ym = (y0 + y1) / 2
    zr = z_wall + 0.5 + half * tp
    for sg in (-1, 1):
        a = -pitch if sg < 0 else pitch
        up = Vector((-sg * math.cos(pitch), 0, math.sin(pitch)))
        nrm = Vector((sg * math.sin(pitch), 0, math.cos(pitch)))
        eave = Vector((xc + sg * (half + over), ym, z_wall + 0.5 - over * tp))
        ridge = Vector((xc, ym, zr))
        Ls = (ridge - eave).length + 0.25
        c = (eave + ridge) / 2 + up * 0.125 - nrm * 0.25
        cbox((Ls, Ly, 0.5), tuple(c), 'Roof', rot=(0, a, 0))
        for k in range(battens):
            p = eave + up * (1.0 + k * (Ls - 1.6) / (battens - 0.5)) + nrm * 0.06
            cbox((0.42, Ly + 0.04, 0.2), tuple(p), 'RoofStrip', rot=(0, a, 0))
        p = eave + nrm * -0.1
        cbox((0.45, Ly + 0.1, 0.75), tuple(p), 'RoofEdge', rot=(0, a, 0))
        if barge:
            for yb in (y0, y1):
                beam3((eave.x + sg * 0.1, yb, eave.z - 0.15), (xc, yb, zr + 0.05), 0.4, 0.75, 'Wood')
    cbox((0.8, Ly + 0.3, 0.8), (xc, ym, zr + 0.05), 'RoofEdge', rot=(0, math.pi / 4, 0))
    return zr


def chimney(x, y, z0, z1, w=1.7):
    bb(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1, 'StoneM')
    bb(x - w / 2 - 0.2, x + w / 2 + 0.2, y - w / 2 - 0.2, y + w / 2 + 0.2, z1 - 0.1, z1 + 0.4, 'StoneL')
    bb(x - 0.45, x + 0.45, y - 0.45, y + 0.45, z1 + 0.4, z1 + 0.5, 'Metal')
    for sg in (-1, 1):
        bb(x + sg * 0.45 - 0.15, x + sg * 0.45 + 0.15, y - 0.5, y + 0.5, z1 + 0.4, z1 + 1.0, 'StoneD')


def ladder(p0, p1, w=1.3, rungs=None):
    d = Vector(p1) - Vector(p0)
    side = Vector((-d.y, d.x, 0)).normalized() * (w / 2) if (d.x or d.y) else Vector((w / 2, 0, 0))
    for sg in (-1, 1):
        beam3(Vector(p0) + side * sg, Vector(p1) + side * sg, 0.18, 0.22, 'WoodL')
    n = rungs or int(d.length / 0.9)
    for k in range(1, n):
        p = Vector(p0) + d * (k / n)
        beam3(p - side, p + side, 0.12, 0.12, 'WoodL')


def flower_box(x, y, z, yaw, w=2.4, seed=0):
    rr = random.Random(seed)
    cbox((w, 0.55, 0.45), (x, y, z), 'BoardsD', rot=(0, 0, yaw))
    for k in range(4):
        lx = (k - 1.5) * w / 4.2
        px, py = x + math.cos(yaw) * lx, y + math.sin(yaw) * lx
        ico(0.32, (px, py, z + 0.35), 'Leaf', sub=0, scale=(1.1, 0.8, 0.8), seed=seed + k)
        if rr.random() < 0.8:
            ico(0.17, (px + 0.1, py, z + 0.6), 'Flower', sub=0, seed=seed + 10 + k)


def rubble(x, y, z, s, seed):
    ico(s, (x, y, z), 'StoneD', sub=1, scale=(1.2, 1.0, 0.7), jitter=0.25, seed=seed)
    ico(s * 0.6, (x + 0.1, y, z + s * 0.5), 'Moss', sub=0, scale=(1.3, 1.1, 0.35), jitter=0.2, seed=seed + 1)


def foam(x0, x1, y0, y1, n, seed, z=WATER):
    rr = random.Random(seed)
    for k in range(n):
        ico(rr.uniform(0.35, 0.7), (rr.uniform(x0, x1), rr.uniform(y0, y1), z + 0.05), 'Foam', sub=0,
            scale=(1.4, 1.0, 0.35), seed=seed + k)


def blob(x, y, z, r, m, seed, n=9, stretch=(1.0, 1.0), rot=0.0):
    """Flat irregular patch (single upward face, no thickness): foam on the water, flour on the floor."""
    rr = random.Random(seed)
    bm = bmesh.new()
    vs = []
    for k in range(n):
        a = 2 * math.pi * k / n
        rad = r * rr.uniform(0.72, 1.0)
        vs.append(bm.verts.new((math.cos(a) * rad * stretch[0], math.sin(a) * rad * stretch[1], 0.0)))
    f = bm.faces.new(vs)
    if f.normal.z < 0:
        f.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    xform(bm, (x, y, z), (0, 0, rot))
    return link(bm, m)


def foam_flat(x0, x1, y0, y1, n, seed, z=WATER + 0.03):
    rr = random.Random(seed)
    for k in range(n):
        blob(rr.uniform(x0, x1), rr.uniform(y0, y1), z + rr.uniform(0.0, 0.02), rr.uniform(0.3, 0.65), 'Foam',
             seed + k, n=7, stretch=(rr.uniform(0.6, 1.0), rr.uniform(1.0, 1.8)), rot=rr.uniform(-0.4, 0.4))


def flour_dome(x, y, z, r, m, seed, h=0.06, n=11, stretch=(1.0, 1.0), rot=0.0):
    """A3: low, slightly convex irregular flour heap: rim ring, mid ring and a raised centre (3n tris)."""
    rr = random.Random(seed)
    bm = bmesh.new()
    rim, mid = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        rad = r * rr.uniform(0.65, 1.0)
        ca, sa = math.cos(a) * stretch[0], math.sin(a) * stretch[1]
        rim.append(bm.verts.new((ca * rad, sa * rad, 0.0)))
        mid.append(bm.verts.new((ca * rad * 0.55, sa * rad * 0.55, h * rr.uniform(0.6, 0.85))))
    top = bm.verts.new((r * rr.uniform(-0.1, 0.1), r * rr.uniform(-0.1, 0.1), h))
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((rim[k], rim[j], mid[j], mid[k]))
        bm.faces.new((mid[k], mid[j], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces)
    xform(bm, (x, y, z), (0, 0, rot))
    return link(bm, m)


def flour_spill(x, y, r, seed, z=0.135):
    """Irregular flour patch: one main blob and a few smaller satellite drifts."""
    rr = random.Random(seed)
    if A3:      # convex heap in three off-whites: dusty rim, body, fresh top; drifts around it
        st = (1.0, rr.uniform(0.65, 0.9))
        ro = rr.uniform(0, 3)
        flour_dome(x, y, z - 0.005, r * 1.18, 'FlourD', seed, h=0.025, n=12, stretch=st, rot=ro)
        flour_dome(x, y, z, r, 'Flour', seed + 1, h=0.07, n=11, stretch=st, rot=ro)
        flour_dome(x + r * 0.15, y - r * 0.1, z + 0.02, r * 0.45, 'FlourL', seed + 2, h=0.075, n=7, rot=ro)
        for k in range(3):
            a = rr.uniform(0, 2 * math.pi)
            d = r * rr.uniform(1.3, 1.6)
            flour_dome(x + math.cos(a) * d, y + math.sin(a) * d, z, r * rr.uniform(0.18, 0.3),
                       ('FlourD', 'Flour', 'FlourL')[k], seed + 10 + k, h=0.03, n=7)
        return
    blob(x, y, z, r, 'Flour', seed, n=13, stretch=(1.0, rr.uniform(0.6, 0.9)), rot=rr.uniform(0, 3))
    for k in range(2):
        a = rr.uniform(0, 2 * math.pi)
        d = r * rr.uniform(1.25, 1.45)
        blob(x + math.cos(a) * d, y + math.sin(a) * d, z, r * rr.uniform(0.2, 0.3), 'Flour', seed + 10 + k, n=7)


def inner_dado(rot, d, u0, u1, z0, ztop, holes, seed):
    """A2: proud stone blocks on the inner face of a wall up to ~ztop (alternating Cobblestone / Granite)."""
    rr = random.Random(seed)
    vi = -d + T
    for a, b in free_spans(u0, u1, holes, z0, ztop):
        u = a
        while u < b - 0.05:
            ub = min(u + rr.uniform(0.9, 1.7), b)
            if b - ub < 0.5:
                ub = b
            top = ztop + rr.uniform(-0.14, 0.1)
            th = rr.uniform(0.14, 0.24)
            wbox(rot, u + 0.03, ub - 0.03, vi, vi + th, z0, top, rr.choice(('Cobble', 'StoneIn', 'Cobble')),
                 drop=('-y', '-z'))
            u = ub


def wall_post(x, y, nx, ny, z0, z1, seed=0):
    """A2: timber post against an inner wall on a stone pad, a wall plate and two knee braces."""
    ax, ay = -ny, nx                                    # along the wall
    bb(x - 0.4, x + 0.4, y - 0.4, y + 0.4, z0, z0 + 0.35, 'StoneIn')
    bb(x - 0.24, x + 0.24, y - 0.24, y + 0.24, z0 + 0.35, z1, 'Wood')
    px, py = x - nx * 0.05, y - ny * 0.05
    cbox((4.2 if ax else 0.45, 0.45 if ax else 4.2, 0.45), (px, py, z1 - 0.22), 'WoodD')
    for sg in (-1, 1):
        beam3((x + nx * 0.02, y + ny * 0.02, z1 - 1.9), (x + ax * sg * 1.5, y + ay * sg * 1.5, z1 - 0.4), 0.26, 0.3,
              'Wood')
        bb(x + ax * sg * 0.2 - 0.06, x + ax * sg * 0.2 + 0.06, y + ay * sg * 0.2 - 0.06, y + ay * sg * 0.2 + 0.06,
           z1 - 1.9 - 0.05, z1 - 1.9 + 0.07, 'Metal')


def water_stream(c, R, W, FY0, FZ):
    """A2: water pouring off the flume lip onto the buckets, riding them down the -Y side and falling off the
    bottom into the race. Box-section ribbon (width W, thickness th) along a YZ centreline, plus spill sheets."""
    cx, cy, cz = c
    pts = [(FY0 + 0.6, FZ + 0.55, 0.26), (FY0 + 0.05, FZ + 0.5, 0.24), (FY0 - 0.45, FZ + 0.15, 0.22)]
    for k in range(9):
        a = math.radians(106 + k * 9)
        rad = R - 0.5
        pts.append((cy + rad * math.cos(a), cz + rad * math.sin(a), 0.22 - k * 0.008))
    # spill off the bottom-front buckets straight down to the race
    y_last, z_last, _ = pts[-1]
    pts += [(y_last - 0.55, z_last - 0.9, 0.16), (y_last - 0.75, z_last - 2.6, 0.14), (y_last - 0.8, WATER + 0.05, 0.16)]
    bm = bmesh.new()
    rows = []
    for i, (y, z, th) in enumerate(pts):
        j = max(1, min(i, len(pts) - 2))
        dy, dz = pts[j + 1][0] - pts[j - 1][0], pts[j + 1][1] - pts[j - 1][1]
        ln = math.hypot(dy, dz) or 1.0
        ny_, nz_ = -dz / ln, dy / ln                       # normal of the centreline in YZ
        w = W * (0.92 if i < 3 else 1.0) * (1.0 + 0.04 * math.sin(i * 1.7))
        row = []
        for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            row.append(bm.verts.new((cx + sx * w / 2, y + sn * ny_ * th / 2, z + sn * nz_ * th / 2)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    link(bm, 'Stream')
    # thin drips falling from the lower buckets (outside the shrouds' shadow, visible from the side)
    rr = random.Random(41)
    for k, deg in enumerate((175, 186, 196, 205)):
        a = math.radians(deg)
        y0, z0 = cy + (R + 0.05) * math.cos(a), cz + (R + 0.05) * math.sin(a)
        xo = cx + rr.uniform(-W * 0.35, W * 0.35)
        bb(xo - 0.22, xo + 0.22, y0 - 0.06, y0 + 0.06, WATER, z0, 'Stream')


def water_arc(c, R, W, FY0, FZ):
    """A3: a jet arcing off the flume lip onto the buckets in the upper front quadrant (y FY0 -> ~-3,
    z ~10.3 -> ~7), narrower than the wheel; a narrow trickle from under the wheel down to the race. Box ribbons."""
    cx, cy, cz = c

    def ribbon(pts, x0):
        bm = bmesh.new()
        rows = []
        for i, (y, z, th, w) in enumerate(pts):
            j = max(1, min(i, len(pts) - 2))
            dy, dz = pts[j + 1][0] - pts[j - 1][0], pts[j + 1][1] - pts[j - 1][1]
            ln = math.hypot(dy, dz) or 1.0
            ny_, nz_ = -dz / ln, dy / ln
            rows.append([bm.verts.new((x0 + sx * w / 2, y + sn * ny_ * th / 2, z + sn * nz_ * th / 2))
                         for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for r0, r1 in zip(rows, rows[1:]):
            for j in range(4):
                bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        link(bm, 'Stream')

    # jet: leaves the lip horizontally, falls on a parabola, lands in the buckets at r ~ R - 1
    y0, z0 = FY0 + 0.25, FZ + 0.62
    y1, z1 = cy - 3.8, cz + 3.65                         # (-3.0, 7.25) for the A3 wheel
    pts = [(FY0 + 0.9, z0, 0.3, W * 0.95)]
    for k in range(9):
        t = k / 8
        pts.append((y0 + (y1 - y0) * t, z0 + (z1 - z0) * t * t, 0.3 - 0.1 * t, W * (0.95 - 0.12 * t)))
    ribbon(pts, cx)
    # narrow trickle off the low front buckets, from under the wheel down to the water
    a = math.radians(222)
    ya, za = cy + (R - 0.2) * math.cos(a), cz + (R - 0.2) * math.sin(a)
    ribbon([(ya + 0.1, za + 0.1, 0.12, 0.55), (ya - 0.15, za - 0.7, 0.12, 0.5), (ya - 0.35, za - 1.9, 0.12, 0.45),
            (ya - 0.45, WATER + 0.02, 0.14, 0.5)], cx + 0.35)

def ribbon_yz(pts, x0, m):
    """Box ribbon in the YZ plane at x0: pts = [(y, z, thickness, width)], cross-section normal to the path."""
    bm = bmesh.new()
    rows = []
    for i, (y, z, th, w) in enumerate(pts):
        j = max(1, min(i, len(pts) - 2))
        dy, dz = pts[j + 1][0] - pts[j - 1][0], pts[j + 1][1] - pts[j - 1][1]
        ln = math.hypot(dy, dz) or 1.0
        ny_, nz_ = -dz / ln, dy / ln
        rows.append([bm.verts.new((x0 + sx * w / 2, y + sn * ny_ * th / 2, z + sn * nz_ * th / 2))
                     for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def water_A4(c, R, FY0, FZ):
    """A4: water off the flume lip riding the buckets on an arc (R ~6.7, 6 segments, teal with lighter edges),
    a wide outflow (2.2) from under the wheel, 5 convex foam mounds, a foamy band and foam streaks downstream."""
    cx, cy, cz = c
    W = 1.9
    pts = [(FY0 + 0.7, FZ + 0.6, 0.32, W), (FY0 - 0.15, FZ + 0.5, 0.32, W)]
    for k in range(7):                       # 6 segments on R 6.7 from 105 to 177 deg
        a = math.radians(105 + 12 * k)
        pts.append((cy + 6.7 * math.cos(a), cz + 6.7 * math.sin(a), 0.32 - 0.02 * k, W))
    ribbon_yz(pts, cx, 'Stream')
    for sg in (-1, 1):                       # lighter edges, a touch proud of the sheet
        ribbon_yz([(y, z, th + 0.06, 0.22) for (y, z, th, w) in pts], cx + sg * (W / 2 - 0.08), 'StreamEdge')
    # outflow from the low downstream buckets into the race, 2.2 wide
    a = math.radians(190)
    ya, za = cy + 6.6 * math.cos(a), cz + 6.6 * math.sin(a)
    out = [(ya, za, 0.24, 2.0), (ya - 0.45, za - 1.3, 0.24, 2.15), (ya - 0.75, za - 3.0, 0.24, 2.25),
           (ya - 0.9, WATER + 0.03, 0.26, 2.35)]
    ribbon_yz(out, cx, 'Stream')
    for sg in (-1, 1):
        ribbon_yz([(y, z, th + 0.06, 0.2) for (y, z, th, w) in out], cx + sg * (1.05 - 0.05), 'StreamEdge')
    # foam: 5 low convex mounds where the outflow hits the water and along the wheel foot
    for k, (dx, y, r, h) in enumerate(((0.0, ya - 1.2, 1.25, 0.32), (-1.2, ya - 2.3, 0.85, 0.22),
                                         (1.3, ya - 2.0, 0.9, 0.24), (0.4, ya - 3.4, 0.75, 0.18),
                                         (-0.9, cy - 3.6, 0.8, 0.2))):
        flour_dome(cx + dx, y, WATER + 0.02, r, 'Foam', 470 + k, h=h, n=9, stretch=(1.0, 1.25))
    # foamy band downstream (y -3 .. -12), ~3 wide, wavy edges, just above the river surface
    rr = random.Random(480)
    bm = bmesh.new()
    left, right = [], []
    n = 10
    for i in range(n + 1):
        y = -3.0 - 9.0 * i / n
        half = 1.5 * (0.85 + 0.25 * math.sin(i * 1.7)) * (1.0 - 0.25 * i / n)
        drift = 0.35 * math.sin(i * 0.8)
        left.append(bm.verts.new((cx + drift - half * rr.uniform(0.85, 1.0), y, WATER + 0.02)))
        right.append(bm.verts.new((cx + drift + half * rr.uniform(0.85, 1.0), y, WATER + 0.02)))
    for i in range(n):
        bm.faces.new((left[i], right[i], right[i + 1], left[i + 1]))
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces)
    link(bm, 'WaterFoam')
    # 7 thin long foam streaks along the current
    for k in range(7):
        y = -4.0 - k * 1.2 + rr.uniform(-0.4, 0.4)
        x = cx + rr.uniform(-1.3, 1.3) + 0.35 * math.sin(k)
        blob(x, y, WATER + 0.05, rr.uniform(1.0, 1.8), 'FoamStreak', 490 + k, n=6,
             stretch=(rr.uniform(0.1, 0.16), 1.0), rot=rr.uniform(-0.12, 0.12))


def flume_A4(WX, WY, WZ, WR, WW, FZ, FY0, FH, XE):
    """A4: a slim LEVEL flume (bottom z FZ ~10.35) from the wheel lip to y 13, where it enters a stone weir wall that
    runs from the quay (x XE) out into the river. Two trestles in the river (y 5.2, 9.4), posts 0.36. Sluice gate."""
    Y1 = 13.0                       # weir wall face
    bb(WX - FH, WX + FH, FY0, Y1 + 0.4, FZ, FZ + 0.2, 'Boards')                          # bottom
    for sg in (-1, 1):
        x = WX + sg * (FH - 0.11)
        bb(x - 0.11, x + 0.11, FY0, Y1 + 0.4, FZ, FZ + 0.85, 'Boards')                   # sides
        bb(x - 0.16, x + 0.16, FY0 + 0.15, Y1 + 0.4, FZ + 0.85, FZ + 1.02, 'WoodD')       # top rails
    bb(WX - FH + 0.22, WX + FH - 0.22, FY0 + 0.1, Y1 + 0.4, FZ + 0.2, FZ + 0.62, 'Water', drop=('-z',))
    for y in (FY0 + 1.2, 3.0, 5.2, 7.3, 9.4, 11.3):                                       # straps / bearers
        bb(WX - FH - 0.08, WX + FH + 0.08, y - 0.14, y + 0.14, FZ - 0.18, FZ + 0.92, 'WoodD', drop=('+z',))
    TX_ = FH - 0.15
    for y in (5.2, 9.4):                                                                 # trestles in the river
        top = FZ - 0.18
        bb(WX - FH - 0.35, WX + FH + 0.35, y - 0.2, y + 0.2, top - 0.35, top, 'WoodD')    # cap beam
        for sg in (-1, 1):
            bb(WX + sg * TX_ - 0.18, WX + sg * TX_ + 0.18, y - 0.18, y + 0.18, FOOT, top - 0.35, 'Wood')
        beam3((WX - TX_, y, WATER + 0.6), (WX + TX_, y, top - 0.9), 0.16, 0.2, 'WoodD')
        beam3((WX + TX_, y, WATER + 0.6), (WX - TX_, y, top - 0.9), 0.16, 0.2, 'WoodD')
        bb(WX - TX_ - 0.32, WX + TX_ + 0.32, y - 0.32, y + 0.32, FOOT, WATER + 0.25, 'StoneW')
    # stone weir wall across the race: from the quay out past the flume, two arched culverts let the river through,
    # the flume channel runs over its crown
    X0, X1, Y2 = XE, WX + FH + 1.4, Y1 + 1.6
    ZT = FZ + 1.0
    arches = ((XE + 0.9, WX - FH - 0.4, 3.6), (WX - FH + 0.5, X1 - 0.8, 3.9))   # (x0, x1, spring z)
    edges = [X0] + [v for a_ in arches for v in a_[:2]] + [X1]
    for xa, xb in zip(edges[0::2], edges[1::2]):                                         # piers
        bb(xa, xb, Y1, Y2, FOOT, FZ, 'Quay')
        bb(xa - 0.2, xb + 0.2, Y1 - 0.2, Y2 + 0.2, FOOT, WATER + 0.5, 'QuayDamp')        # wet footings
        bb(xa - 0.05, xb + 0.05, Y1 - 0.06, Y1, WATER + 0.5, -1.9 + 0.2 * math.sin(xa), 'QuayDamp', drop=('+y',))
    for ax0, ax1, zs in arches:                                                          # spandrels above the arches
        r = (ax1 - ax0) / 2
        cx_ = (ax0 + ax1) / 2
        n = 8
        for i in range(n):
            xa, xb = ax0 + (ax1 - ax0) * i / n, ax0 + (ax1 - ax0) * (i + 1) / n
            dx = max(abs(xa - cx_), abs(xb - cx_))
            z0 = zs + math.sqrt(max(0.0, r * r - dx * dx))
            bb(xa, xb, Y1, Y2, z0, FZ, 'Quay')
        for k in range(9):                                                               # voussoir ring on the face
            t = math.pi * (k + 0.5) / 9
            px, pz = cx_ + (r + 0.2) * math.cos(t), zs + (r + 0.2) * math.sin(t)
            cbox((0.42, 0.25, 0.75), (px, Y1 - 0.08, pz), 'StoneD' if k % 2 else 'StoneM', rot=(0, math.pi / 2 - t, 0))
        bb(ax0 - 0.25, ax0 + 0.05, Y1 - 0.12, Y1, WATER, zs, 'StoneD')                  # imposts
        bb(ax1 - 0.05, ax1 + 0.25, Y1 - 0.12, Y1, WATER, zs, 'StoneD')
    bb(X0, X1, Y1, Y2, FZ, FZ + 0.2, 'StoneD')                                           # channel floor / crown
    for xa, xb in ((X0, WX - FH), (WX + FH, X1)):                                         # cheeks of the channel
        bb(xa, xb, Y1, Y2, FZ + 0.2, ZT, 'Quay')
        bb(xa - (0.15 if xa == X0 else 0.0), xb + (0.15 if xb == X1 else 0.0), Y1 - 0.15, Y2 + 0.15, ZT, ZT + 0.3,
           'StoneD')
    bb(X0 - 0.1, X1 + 0.1, Y1 - 0.15, Y2 + 0.15, FZ - 0.6, FZ - 0.3, 'StoneD')            # string course
    bb(WX - FH + 0.05, WX + FH - 0.05, Y1 + 0.3, Y2 + 0.5, FZ + 0.2, FZ + 0.62, 'Water', drop=('-z',))
    rr = random.Random(490)
    for row in range(3):                                                                 # proud ashlar above the arches
        z = 6.4 + row * 1.0
        for k in range(3):
            x = X0 + 0.5 + rr.uniform(0, X1 - X0 - 2.0)
            bb(x, x + rr.uniform(0.9, 1.5), Y1 - 0.1, Y1 + 0.05, z, z + 0.75, 'StoneD' if (row + k) % 2 else 'StoneM')
    # sluice gate on the flume in front of the wall: posts, raised board, rack and lever
    GY = 11.9
    for sg in (-1, 1):
        bb(WX + sg * (FH + 0.15) - 0.17, WX + sg * (FH + 0.15) + 0.17, GY - 0.17, GY + 0.17, FZ - 0.18, FZ + 3.4,
           'Wood')
    bb(WX - FH - 0.4, WX + FH + 0.4, GY - 0.22, GY + 0.22, FZ + 3.2, FZ + 3.6, 'WoodD')
    bb(WX - FH + 0.25, WX + FH - 0.25, GY - 0.09, GY + 0.09, FZ + 1.3, FZ + 2.5, 'BoardsD')
    bb(WX - 0.11, WX + 0.11, GY - 0.11, GY + 0.11, FZ + 2.5, FZ + 4.3, 'Metal')
    beam3((WX + FH + 0.4, GY, FZ + 3.4), (WX + FH + 2.2, GY - 0.6, FZ + 4.3), 0.15, 0.15, 'WoodL')
    water_A4((WX, WY, WZ), WR, FY0, FZ)


def flume_A3(WX, WY, WZ, WR, WW, FZ, FY0, FH):
    """A3: flume raised ~3 at the back: level over the wheel, climbing on tall trestles to a header tank at y ~18
    (water runs down to the wheel). Jet off the lip onto the buckets, a trickle under the wheel, foam."""
    knots = [(FY0, FZ), (2.2, FZ), (9.0, FZ + 3.0), (17.0, FZ + 3.2)]

    def zb(y):
        for (ya, za), (yb, zb_) in zip(knots, knots[1:]):
            if y <= yb:
                return za + (zb_ - za) * max(0.0, (y - ya) / (yb - ya))
        return knots[-1][1]

    def run(dx, dz, w, h, m, y_from=None, ext=0.1):
        for (ya, za), (yb, zb_) in zip(knots, knots[1:]):
            ya_ = ya if y_from is None else max(ya, y_from)
            if ya_ >= yb:
                continue
            za_ = za + (zb_ - za) * (ya_ - ya) / (yb - ya)
            d = Vector((0, yb - ya_, zb_ - za_)).normalized() * ext
            beam3((WX + dx, ya_ - d.y, za_ + dz - d.z), (WX + dx, yb + d.y, zb_ + dz + d.z), w, h, m)

    run(0.0, 0.125, 2 * FH, 0.25, 'Boards')                                   # bottom
    for sg in (-1, 1):
        run(sg * FH, 0.55, 0.3, 1.1, 'Boards')                                  # sides
        run(sg * FH, 1.125, 0.4, 0.25, 'WoodD', y_from=FY0 + 0.2)              # top rails
    run(0.0, 0.55, 2 * FH - 0.3, 0.6, 'Water', y_from=FY0 + 0.4, ext=0.0)
    for y in (FY0 + 1.0, 3.6, 6.8, 10.0, 13.2, 16.4):                         # cross bearers
        bb(WX - FH - 0.25, WX + FH + 0.25, y - 0.2, y + 0.2, zb(y) - 0.4, zb(y), 'WoodD')
    TX_ = FH + 0.05
    for y in (5.2, 9.4, 13.2, 16.4):                                           # trestles in the river
        top = zb(y) - 0.4
        for sg in (-1, 1):
            bb(WX + sg * TX_ - 0.22, WX + sg * TX_ + 0.22, y - 0.22, y + 0.22, FOOT, top, 'Wood')
        beam3((WX - TX_, y, FOOT + 1.5), (WX + TX_, y, top - 0.6), 0.2, 0.25, 'WoodD')
        beam3((WX + TX_, y, FOOT + 1.5), (WX - TX_, y, top - 0.6), 0.2, 0.25, 'WoodD')
        bb(WX - TX_ - 0.4, WX + TX_ + 0.4, y - 0.4, y + 0.4, FOOT, WATER + 0.3, 'StoneW')
    for sg in (-1, 1):
        for ya, yb in ((5.2, 9.4), (9.4, 13.2), (13.2, 16.4)):
            beam3((WX + sg * TX_, ya, zb(ya) - 1.4), (WX + sg * TX_, yb, zb(yb) - 3.8), 0.2, 0.25, 'WoodD')
    # header tank at the back end, water brimming, on four posts
    TY0, TY1, TZ = 17.0, 19.6, zb(17.0)
    bb(WX - 1.9, WX + 1.9, TY0, TY1, TZ - 0.3, TZ, 'BoardsD')
    for (x0, x1, y0, y1) in ((WX - 1.9, WX - 1.6, TY0, TY1), (WX + 1.6, WX + 1.9, TY0, TY1),
                             (WX - 1.9, WX + 1.9, TY1 - 0.3, TY1)):
        bb(x0, x1, y0, y1, TZ, TZ + 2.0, 'Boards')
    for xa, xb in ((WX - 1.9, WX - FH - 0.1), (WX + FH + 0.1, WX + 1.9)):
        bb(xa, xb, TY0, TY0 + 0.3, TZ, TZ + 2.0, 'Boards')
    bb(WX - 2.0, WX + 2.0, TY0 - 0.1, TY1 + 0.1, TZ + 1.9, TZ + 2.15, 'WoodD')
    bb(WX - 1.6, WX + 1.6, TY0 + 0.3, TY1 - 0.3, TZ, TZ + 1.7, 'Water', drop=('-z',))
    for sx in (-1, 1):
        for yy in (TY0 + 0.3, TY1 - 0.3):
            bb(WX + sx * 1.75 - 0.22, WX + sx * 1.75 + 0.22, yy - 0.22, yy + 0.22, FOOT, TZ - 0.3, 'Wood')
        beam3((WX + sx * 1.75, TY0 + 0.3, FOOT + 1.2), (WX + sx * 1.75, TY1 - 0.3, TZ - 1.2), 0.2, 0.25, 'WoodD')
        bb(WX + sx * 1.75 - 0.45, WX + sx * 1.75 + 0.45, TY0, TY1, FOOT, WATER + 0.3, 'StoneW')
    # sluice gate on the level stretch near the tank: posts, raised board, rack and lever
    GY = 15.2
    gz = zb(GY)
    for sg in (-1, 1):
        bb(WX + sg * (FH + 0.25) - 0.2, WX + sg * (FH + 0.25) + 0.2, GY - 0.2, GY + 0.2, gz, gz + 3.6, 'Wood')
    bb(WX - FH - 0.45, WX + FH + 0.45, GY - 0.25, GY + 0.25, gz + 3.4, gz + 3.9, 'WoodD')
    bb(WX - FH + 0.05, WX + FH - 0.05, GY - 0.1, GY + 0.1, gz + 1.5, gz + 2.8, 'BoardsD')
    bb(WX - 0.12, WX + 0.12, GY - 0.12, GY + 0.12, gz + 2.8, gz + 4.6, 'Metal')
    beam3((WX + FH + 0.45, GY, gz + 3.65), (WX + FH + 2.4, GY - 0.6, gz + 4.6), 0.16, 0.16, 'WoodL')
    # water: jet onto the buckets (<= 2.0 wide), trickle under the wheel, foam
    water_arc((WX, WY, WZ), WR, 1.8, FY0, FZ)
    foam_flat(WX - 1.6, WX + 1.6, WY - 6.6, WY - 3.6, 9, 400)
    foam_flat(WX - 1.6, WX + 1.6, WY - 3.0, WY + 3.0, 6, 430)
    foam_flat(WX - 1.0, WX + 1.6, TY0 - 1.0, TY0 + 0.5, 3, 460)


def flume_old(WX, WY, WZ, WR, WW, FZ, FY0, FY1, FH):
    """A / A2 flume: level on trestles from the back, sluice gate, water over the wheel."""
    bb(WX - FH, WX + FH, FY0, FY1, FZ, FZ + 0.25, 'Boards')
    for sg in (-1, 1):
        bb(WX + sg * FH - 0.15, WX + sg * FH + 0.15, FY0, FY1, FZ, FZ + 1.1, 'Boards')
        bb(WX + sg * FH - 0.2, WX + sg * FH + 0.2, FY0 + 0.2, FY1, FZ + 1.0, FZ + 1.25, 'WoodD')
    bb(WX - FH + 0.15, WX + FH - 0.15, FY0 + 0.4, FY1, FZ + 0.25, FZ + 0.85, 'Water')
    for y in (FY0 + 1.0, 3.6, 6.8, 10.0, 13.2):
        bb(WX - FH - 0.25, WX + FH + 0.25, y - 0.2, y + 0.2, FZ - 0.4, FZ, 'WoodD')
    TX_ = FH + 0.05
    for y in (5.2, 9.4, 13.2):
        for sg in (-1, 1):
            bb(WX + sg * TX_ - 0.22, WX + sg * TX_ + 0.22, y - 0.22, y + 0.22, FOOT, FZ - 0.4, 'Wood')
        beam3((WX - TX_, y, FOOT + 1.5), (WX + TX_, y, FZ - 0.9), 0.2, 0.25, 'WoodD')
        beam3((WX + TX_, y, FOOT + 1.5), (WX - TX_, y, FZ - 0.9), 0.2, 0.25, 'WoodD')
        bb(WX - TX_ - 0.35, WX + TX_ + 0.35, y - 0.35, y + 0.35, FOOT, WATER + 0.3, 'StoneW')
    for sg in (-1, 1):
        beam3((WX + sg * TX_, 5.2, FZ - 1.6), (WX + sg * TX_, 9.4, FZ - 3.6), 0.2, 0.25, 'WoodD')
    # sluice gate: posts, raised board, a rack and a lever
    GY = 11.6
    for sg in (-1, 1):
        bb(WX + sg * (FH + 0.25) - 0.2, WX + sg * (FH + 0.25) + 0.2, GY - 0.2, GY + 0.2, FZ, FZ + 3.6, 'Wood')
    bb(WX - FH - 0.45, WX + FH + 0.45, GY - 0.25, GY + 0.25, FZ + 3.4, FZ + 3.9, 'WoodD')
    bb(WX - FH + 0.05, WX + FH - 0.05, GY - 0.1, GY + 0.1, FZ + 1.5, FZ + 2.8, 'BoardsD')
    bb(WX - 0.12, WX + 0.12, GY - 0.12, GY + 0.12, FZ + 2.8, FZ + 4.6, 'Metal')
    beam3((WX + FH + 0.45, GY, FZ + 3.65), (WX + FH + 2.4, GY - 0.6, FZ + 4.6), 0.16, 0.16, 'WoodL')
    if A2:
        # A2: a real stream off the flume lip onto the buckets, riding them down and spilling into the race
        water_stream((WX, WY, WZ), WR, WW - 1.3, FY0, FZ)
        foam_flat(WX - 2.2, WX + 2.2, WY - 8.4, WY - 4.6, 12, 400)
        foam_flat(WX - 1.4, WX + 1.4, WY - 3.6, WY + 1.0, 5, 430)
    else:
        # water spilling from the flume end into the buckets, and splashing below
        a0 = math.radians(96)
        pts = []
        for k in range(4):
            a = a0 + k * math.radians(12)
            pts.append((WY + (WR + 0.18) * math.cos(a), WZ + (WR + 0.18) * math.sin(a)))
        bm = bmesh.new()
        vs = []
        for (y, z) in [(FY0 + 0.3, FZ + 0.6)] + pts:
            vs.append((bm.verts.new((WX - 0.7, y, z)), bm.verts.new((WX + 0.7, y, z))))
        for (a, b), (c, d) in zip(vs, vs[1:]):
            bm.faces.new((a, b, d, c))
        link(bm, 'Water')
        foam(WX - 2.0, WX + 2.4, WY - 6.2, WY - 1.5, 7, 400)


def mill_sides_A3(Z1, Z2):
    """A3: mill props on the west and back sides. West wall (street corner): a big millstone (R 1.6) leaning on the
    wall with sacks. Back: a lean-to over a sack pile, a sack-hoist dormer with jib, pulley and a sack on the rope.
    Returns the back lantern position."""
    # west wall: outer face x ~ -9.3 (stone facing), street corner at y -5
    t = 0.2
    R_, th = 1.6, 0.52
    cxm = -9.35 - th / 2 - R_ * math.sin(t) - 0.05
    millstone_disc((cxm, -2.7, R_ * math.cos(t) + 0.08), R_, th, 'Mill', axis_rot=(0, math.pi / 2 + t, 0), furrows=6,
                   seed=31)
    rubble(cxm - 1.3, -0.6, 0.1, 0.5, 33)
    sack(-10.6, -0.3, 0.0, 0.5, seed=34)
    sack(-10.3, 0.95, 0.0, -0.3, lying=True, seed=35)
    flour_spill(-10.9, -1.2, 0.5, 36, z=0.03)
    # back lean-to (wiata) against the back wall y = 7, x -8.6..-2.4
    X0, X1, Y0, Y1 = -8.6, -2.4, 7.0, 11.0
    bb(X0 - 0.2, X1 + 0.2, Y0, Y1 + 0.3, -0.05, 0.12, 'BoardsD')                 # plank floor
    for x in (X0 + 0.3, (X0 + X1) / 2, X1 - 0.3):
        bb(x - 0.22, x + 0.22, Y1 - 0.22, Y1 + 0.22, 0.12, 6.1, 'Wood')
        bb(x - 0.32, x + 0.32, Y1 - 0.32, Y1 + 0.32, -0.05, 0.4, 'StoneD')
        beam3((x, Y1, 4.9), (x, Y1 - 1.2, 6.05), 0.18, 0.2, 'Wood')
    bb(X0 - 0.1, X1 + 0.1, Y1 - 0.25, Y1 + 0.25, 5.9, 6.35, 'WoodD')                # plate
    bb(X0 - 0.1, X1 + 0.1, Y0 + 0.0, Y0 + 0.4, 7.6, 8.0, 'WoodD')                  # wall plate
    a = math.atan2(8.3 - 6.4, Y1 - Y0 + 0.9)
    ln = (Y1 - Y0 + 1.6) / math.cos(a)
    cbox((X1 - X0 + 0.9, ln, 0.3), ((X0 + X1) / 2, (Y0 + Y1) / 2 + 0.45, 7.25), 'Roof', rot=(-a, 0, 0))
    for k in range(3):
        cbox((X1 - X0 + 0.95, 0.35, 0.14), ((X0 + X1) / 2, Y0 + 0.9 + k * 1.5, 8.0 - (0.9 + k * 1.5) * math.tan(a) + 0.2),
             'RoofStrip', rot=(-a, 0, 0))
    cbox((X1 - X0 + 1.0, 0.4, 0.5), ((X0 + X1) / 2, Y1 + 1.0, 6.0), 'RoofEdge', rot=(-a, 0, 0))
    sack_pile(-6.6, 8.6, 0.12, 0.0, [4, 3, 2], 870)
    sack_pile(-6.6, 9.85, 0.12, 0.0, [3, 1], 880)
    sack(-3.5, 9.9, 0.12, 0.4, seed=890)
    sack(-3.3, 8.6, 0.12, -0.2, seed=891)
    flour_spill(-3.9, 10.6, 0.6, 892, z=0.13)
    lantern(X1 - 0.3, Y1 - 0.55, 4.9, hang=1.0)
    # back sack-hoist dormer (wall dormer over the back eaves), x -2.6..0.6
    dx0, dx1, dy1 = -2.6, 0.6, 7.25
    xc = (dx0 + dx1) / 2
    with roof():
        dz0, dz1 = Z2 - 0.2, Z2 + 3.2
        bb(dx0, dx1, 3.2, dy1, dz0, dz1, 'Plaster')
        for x in (dx0, dx1):
            bb(x - 0.25, x + 0.25, dy1 - 0.1, dy1 + 0.25, dz0, dz1, 'Wood')
        bb(dx0, dx1, dy1, dy1 + 0.3, dz1 - 0.4, dz1, 'WoodD')
        bb(dx0 + 0.6, dx1 - 0.6, dy1 - 0.1, dy1 + 0.05, dz0 + 0.2, dz1 - 0.6, 'DarkGlass')
        door_leaf((dx1 - 0.6, dy1 + 0.05, dz0 + 0.2), math.pi / 2 - 1.2, 1.25, 2.6)
        dhalf = (dx1 - dx0) / 2 + 0.6
        dzr = dz1 + 0.5 + dhalf * math.tan(math.radians(50))
        prism([(-dhalf + 0.6, dz1), (dhalf - 0.6, dz1), (0.0, dzr - 0.5)], 0.6, (xc, dy1 - 0.2, 0), 'Plaster')
        for sg in (-1, 1):
            beam3((xc + sg * (dhalf + 0.2), dy1 + 0.6, dz1 - 0.1), (xc, dy1 + 0.6, dzr + 0.1), 0.35, 0.6, 'Wood')
            cbox((dhalf * 1.25, 4.6, 0.35), (xc + sg * dhalf * 0.52, dy1 - 1.6, (dz1 + dzr) / 2 + 0.3), 'Roof',
                 rot=(0, sg * math.radians(50), 0))
        cbox((0.6, 4.8, 0.6), (xc, dy1 - 1.6, dzr + 0.1), 'RoofEdge', rot=(0, math.pi / 4, 0))
        hb = (xc, dy1 + 2.6, dzr - 0.6)
        beam3((xc, dy1 - 1.0, dzr - 0.6), hb, 0.45, 0.45, 'WoodD')
        beam3((xc, dy1 + 0.3, dz1 - 0.2), (xc, dy1 + 1.6, dzr - 0.8), 0.25, 0.3, 'Wood')     # jib strut
        cyl(0.32, 0.3, (hb[0] - 0.15, hb[1] - 0.4, hb[2] - 0.65), 'Metal', segs=8, rot=(0, math.pi / 2, 0))
    # rope from the pulley to a sack on the way up, and a sack pile below on a pallet
    top = (xc, dy1 + 2.2, dzr - 1.3)
    seg_between((xc, top[1], 9.3), top, 0.05, 'Rope', segs=4)
    sack(xc, top[1], 7.75, 0.3, seed=893, tone='SackD')
    bb(xc - 1.2, xc + 1.2, top[1] - 1.0, top[1] + 1.0, 0.0, 0.25, 'Boards')
    sack_pile(xc, top[1] - 0.45, 0.25, 0.0, [2, 1], 895)
    sack(xc + 0.2, top[1] + 0.55, 0.25, 0.8, seed=898)
    return (X1 - 0.3, Y1 - 0.55, 4.9 - 0.3)


# ================================================================ VERSION A
def build_A():
    global LIGHTS, NPC, CAMS
    FR[0], FR[1] = -1.0, 1.0
    HX, HY = 8.0, 6.0               # house x -9..7, y -5..7
    Z1, Z2 = 9.0, 15.5              # ground floor top, upper storey eaves
    JET = 0.7                       # front jetty of the upper storey
    DOOR = (-2.8, 1.2, 0.0, 7.4)    # front door (u; x = -3.8..0.2)
    WX, WY, WZ, WR, WW = 9.5, 0.8, 3.6, 6.5, 2.4     # water wheel centre, radius, width
    if A2:
        WX, WW = 11.0, 3.0                          # wheel stands 1.5 further out, wider, reads from the side
    if A3:
        WX = 13.5                                   # A3: another 2.5 out, over half the wheel clear of the house outline
    XE = FR[0] + HX                 # east wall outer face x = 7
    # ---- ground and bank
    _sec('A ground')
    bb(-8.0, 6.0, -4.0, 6.0, -0.3, 0.12, 'Boards')                       # mill floor
    bb(-3.8, 0.2, -5.2, -4.0, -0.3, 0.14, 'StoneL')                     # threshold
    bb(-11.0, 7.4, -14.0 if A2 else -12.5, -5.0, -0.35, 0.02, 'Earth')                   # yard
    if A3:      # plain dark brown doormat at the foot of the porch steps (the light flagstones read as a chequered mat)
        cbox((2.6, 1.2, 0.08), (-1.8, -10.05, 0.05), 'Doormat', rot=(0, 0, 0.04), bevel=0.03)
    else:
        for k in range(6):                                              # flagstone path to the porch steps
            x = -1.8 + ((k * 37) % 5 - 2) * 0.25
            cbox((1.6, 1.1, 0.12), (x, -9.0 - k * 0.6 + 0.0 * k, 0.04), 'StoneL' if k % 2 else 'StoneM',
                 rot=(0, 0, 0.12 * (k % 3 - 1)))
    # quay wall of the bank under the east wall and along the yard (to the water)
    with group(''):
        for (y0, y1, seed) in (((-14.6 if A2 else -12.5), -5.0, 11),):
            bb(XE, XE + 1.0, y0, y1, FOOT, 0.0, 'Quay' if A3 else 'StoneM')
            bb(XE - 0.1, XE + 1.2, y0, y1, -0.25, 0.15, 'Quay' if A3 else 'StoneL')
            if A3:      # damp band up to z ~ -2 on the river face of the quay
                bb(XE + 0.98, XE + 1.08, y0, y1, WATER - 0.3, -2.0 + 0.15 * math.sin(y0), 'QuayDamp', drop=('-x',))
        bb(XE, XE + 0.3, -5.0, 13.5, FOOT, WATER + 0.8, 'StoneW')
    # ---- walls: stone ground floor (east wall down into the water), half-timbered upper storey
    _sec('A walls')
    def damp_z(x, y):
        """A2: top of the damp band: ~1.5 on the river wall, fading out ~3 into the front and back walls."""
        wob = 0.25 * math.sin(y * 1.3 + x * 0.7) + 0.12 * math.sin(y * 3.1)
        if x >= XE - 0.05:
            return 1.5 + wob
        return 1.5 + wob - (XE - x) * 0.55

    win_g = {0: [(-6.6, 3.0), (4.2, 3.0)], math.pi: [(-4.0, 3.0), (3.5, 3.0)], -math.pi / 2: [(-1.0, 3.0)],
             math.pi / 2: [(-4.0, 3.0)]}
    walls = [(0.0, HY, HX, [DOOR]), (math.pi, HY, HX, []), (math.pi / 2, HX, HY, []), (-math.pi / 2, HX, HY, [])]
    for i, (rot, d, half, holes) in enumerate(walls):
        z0 = FOOT if rot == math.pi / 2 else 0.0
        wh = holes + [(u - w * 0.35, u + w * 0.35, 3.6, 6.4) for u, w in win_g[rot]]
        stone_face(rot, d, -half, half, z0, Z1, wh, 100 + i, p=0.55 if A2 else 0.45, damp=damp_z if A2 else None)
        if A2:
            inner_skin(rot, d, -half + T, half - T, 1.0, Z1, wh)
            inner_dado(rot, d, -half + T, half - T, 0.12, 1.2, wh, 160 + i)
        else:
            inner_skin(rot, d, -half + T, half - T, 0.12, Z1, wh)
        for u, w in win_g[rot]:
            window(rot, d, u, 3.6, w * 0.7, 2.8, lit=(i + int(u)) % 3 != 1, shutters=True, frame='StoneL')
        for sgn in (-1, 1):
            quoins(rot, d, sgn * half, z0, Z1, 140 + i * 2 + sgn, side=-sgn)
        # string course / sill of the upper storey
        wbox(rot, -half - 0.4, half + 0.4, -d - 0.5, -d + 0.2, Z1 - 0.4, Z1, 'StoneL', drop=('+y',))
    # moss and wet foot along the east wall at the waterline
    bb(XE - 0.02, XE + 0.36, -5.4, 7.4, WATER - 0.2, WATER + 0.9, 'StoneW', drop=('-x',))
    bb(XE + 0.3, XE + 0.42, -5.4, 7.4, WATER + 0.7, WATER + 1.15, 'Moss', drop=('-x',))
    # door: stone jambs, arch, two leaves open inward
    u0, u1, _, dh = DOOR
    for u in (u0, u1):
        wbox(0.0, u - 0.55, u + 0.55, -HY - 0.45, -HY + 0.2, 0.0, dh, 'StoneL', drop=('+y',))
    n = 7
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        r0, r1 = (u1 - u0) / 2 + 0.05, (u1 - u0) / 2 + 1.05
        pts = [(math.cos(a0) * r0, math.sin(a0) * r0 * 0.45), (math.cos(a0) * r1, math.sin(a0) * r1 * 0.55),
               (math.cos(a1) * r1, math.sin(a1) * r1 * 0.55), (math.cos(a1) * r0, math.sin(a1) * r0 * 0.45)]
        prism(pts, 0.7, L(0.0, (u0 + u1) / 2, -HY - 0.15, dh - 0.4), 'StoneL' if k != n // 2 else 'StoneM')
    wbox(0.0, u0, u1, -HY - 0.1, -HY + T, dh - 0.4, dh + 0.6, 'StoneM')   # tympanum
    door_leaf((FR[0] + u0 + 0.1, -HY + FR[1] + T, 0.12), math.pi / 2 + 0.25, 1.95, dh - 0.5)
    door_leaf((FR[0] + u1 - 0.1, -HY + FR[1] + T, 0.12), math.pi / 2 - 0.25 + math.pi, 1.95, dh - 0.5)
    # axle hole frame on the east wall (inside and out)
    _sec('A upper')
    with roof():
        # upper storey: plaster with framing, jetty at the front
        up = [(0.0, HY + JET, HX, [(-5.5, -3.3, 11.0, 13.6), (-1.1, 1.1, 11.0, 13.6), (3.3, 5.5, 11.0, 13.6)]),
              (math.pi, HY, HX, [(-4.6, -2.4, 11.0, 13.6), (2.4, 4.6, 11.0, 13.6)]),
              (math.pi / 2, HX, HY, [(1.0, 3.0, 11.0, 13.6)]),
              (-math.pi / 2, HX, HY, [(-2.8, -0.8, 11.0, 13.6)])]
        for i, (rot, d, half, holes) in enumerate(up):
            u_lo = -half - (JET if rot == math.pi / 2 else 0.0)
            u_hi = half + (JET if rot == -math.pi / 2 else 0.0)
            if rot in (math.pi / 2, -math.pi / 2):
                u_lo, u_hi = (-half - JET, half) if rot == math.pi / 2 else (-half, half + JET)
            wall_body(rot, d, u_lo, u_hi, Z1, Z2, [], 'Plaster')
            framing(rot, d, u_lo, u_hi, Z1, Z2, holes, [12.2], step=2.4)
            for a, b, hz0, hz1 in holes:
                wbox(rot, a, b, -d - 0.1, -d + T + 0.04, hz0, hz1, 'Glow' if (i + int(a)) % 4 != 2 else 'DarkGlass')
                wbox(rot, (a + b) / 2 - 0.07, (a + b) / 2 + 0.07, -d - 0.2, -d - 0.1, hz0, hz1, 'WoodD', drop=('+y',))
                wbox(rot, a - 0.3, b + 0.3, -d - 0.6, -d, hz0 - 0.25, hz0, 'WoodD', drop=('+y',))
            if rot == 0.0:
                for u in (-4.4, 4.4):
                    flower_box(FR[0] + u, FR[1] - d - 0.55, 10.55, 0.0, 2.4, seed=int(u * 10) + 50)
        # jetty joist ends under the front overhang
        for k in range(14):
            x = -8.6 + k * 1.2
            bb(x - 0.2, x + 0.2, -5.75, -4.6, Z1 - 0.55, Z1 - 0.05, 'WoodD')
        bb(-9.05, 7.05, -5.75, -5.25, Z1 - 0.1, Z1 + 0.35, 'WoodD')
        bb(-8.0, 6.0, -4.0, 6.0, Z1 - 0.15, Z1 + 0.25, 'BoardsD')                 # ceiling / upper floor
        # roof (ridge along X; east gable over the wheel)
        _sec('A roof')
        yc, half = (-5.0 - JET + 7.0) / 2, (7.0 + 5.0 + JET) / 2
        zr = gable_roof_x(-10.0, 8.0, yc, half, Z2, math.radians(54), 1.5, 3, battens=5)
        for xg in (-9.0 + 0.5, 7.0 - 0.5):
            prism([(-half, Z2), (half, Z2), (0.0, zr - 0.3)], 1.0, (xg, yc, 0), 'Plaster', rot=(0, 0, math.pi / 2))
            sgx = -1 if xg < 0 else 1
            xo = xg + sgx * 0.55
            # gable timbers: king post, collar, two braces
            bb(xo - 0.12, xo + 0.12, yc - 0.3, yc + 0.3, Z2, zr - 0.6, 'Wood')
            zc = Z2 + (zr - Z2) * 0.45
            hw = half * (1 - 0.45)
            bb(xo - 0.12, xo + 0.12, yc - hw, yc + hw, zc - 0.25, zc + 0.25, 'WoodD')
            for sg in (-1, 1):
                beam3((xo, yc + sg * half * 0.9, Z2 + 0.2), (xo, yc + sg * 0.3, zc - 0.2), 0.24, 0.4, 'Wood')
            bb(xo - 0.12, xo + 0.12, yc - half, yc + half, Z2 - 0.3, Z2 + 0.25, 'WoodD')
            # small lit gable window
            bb(xo - 0.15, xo + 0.15, yc - 0.65 - 1.1, yc - 0.65, zc + 0.6, zc + 2.0, 'Glow')
            bb(xo - 0.2, xo + 0.2, yc - 0.65 - 1.3, yc - 0.65 + 0.2, zc + 0.4, zc + 0.6, 'WoodD')
        # sack-hoist dormer over the front with a hoist beam and a hanging sack
        dx0, dx1 = -1.4, 2.6
        dy0 = -5.0 - JET - 0.6
        dz0, dz1 = Z2 - 0.2, Z2 + 3.4
        bb(dx0, dx1, dy0, -1.0, dz0, dz1, 'Plaster')
        for x in (dx0, dx1):
            bb(x - 0.25, x + 0.25, dy0 - 0.25, dy0 + 0.1, dz0, dz1, 'Wood')
        bb(dx0, dx1, dy0 - 0.3, dy0, dz1 - 0.4, dz1, 'WoodD')
        bb(dx0 + 0.7, dx1 - 0.7, dy0 - 0.05, dy0 + 0.1, dz0 + 0.2, dz1 - 0.6, 'DarkGlass')
        door_leaf(((dx0 + 0.6), dy0 - 0.05, dz0 + 0.2), -math.pi / 2 - 1.2, 1.25, 2.6)
        dhalf = (dx1 - dx0) / 2 + 0.6
        dzr = dz1 + 0.5 + dhalf * math.tan(math.radians(50))
        prism([(-dhalf + 0.6, dz1), (dhalf - 0.6, dz1), (0.0, dzr - 0.5)], 0.6, ((dx0 + dx1) / 2, dy0 + 0.2, 0),
              'Plaster')
        for sg in (-1, 1):
            beam3(((dx0 + dx1) / 2 + sg * (dhalf + 0.2), dy0 - 0.6, dz1 - 0.1), ((dx0 + dx1) / 2, dy0 - 0.6, dzr + 0.1),
                  0.35, 0.6, 'Wood')
            ov = Vector(((dx0 + dx1) / 2 + sg * dhalf * 0.5, (dy0 - 0.9 + 1.0) / 2 + 0.0, (dz1 + dzr) / 2 + 0.25))
            cbox((dhalf * 1.25, 4.6, 0.35), ((dx0 + dx1) / 2 + sg * dhalf * 0.52, dy0 + 1.6, (dz1 + dzr) / 2 + 0.3), 'Roof',
                 rot=(0, sg * math.radians(50), 0))
        cbox((0.6, 4.8, 0.6), ((dx0 + dx1) / 2, dy0 + 1.6, dzr + 0.1), 'RoofEdge', rot=(0, math.pi / 4, 0))
        hb = ((dx0 + dx1) / 2, dy0 - 2.3, dzr - 0.6)
        beam3(((dx0 + dx1) / 2, dy0 + 1.0, dzr - 0.6), hb, 0.45, 0.45, 'WoodD')
        cyl(0.3, 0.3, (hb[0] - 0.15, hb[1] + 0.4, hb[2] - 0.6), 'Metal', segs=8, rot=(0, math.pi / 2, 0))
        chimney(-6.5, 4.6, zr - 6.0, zr + 1.6)
        hoist_top = (hb[0], hb[1] + 0.35, hb[2] - 0.3)
    # hanging sack (below the roof group so it stays visible)
    seg_between((hoist_top[0], hoist_top[1], 12.3), hoist_top, 0.05, 'Rope', segs=4)
    sack(hoist_top[0], hoist_top[1], 10.7, 0.3, seed=77, tone='SackD')
    # ---- water wheel, axle, pit wheel (rotor kolo_)
    _sec('A wheel')
    XP = 6.0 - 0.6                                             # pit wheel inside
    with group('kolo_', (WX, WY, WZ)):
        water_wheel((WX, WY, WZ), WR, WW, 'over', nb=24, arms=8, seed=3)
        xcyl(0.36, XP - 0.25, WX + WW / 2 + 2.6, WY, WZ, 'WoodD', segs=8)
        pit_wheel((XP, WY, WZ), 2.6, 28)
    # axle bearing in the wall, outer pier with a bearing block
    bb(XE - 0.2, XE + 0.5, WY - 0.9, WY + 0.9, WZ - 1.0, WZ - 0.4, 'WoodD')
    bb(XE - 0.2, XE + 0.5, WY - 0.9, WY + 0.9, WZ + 0.4, WZ + 0.8, 'WoodD')
    PX0, PX1 = WX + WW / 2 + 0.7, WX + WW / 2 + 2.3
    bb(PX0, PX1, WY - 1.2, WY + 1.2, FOOT, WZ - 0.4, 'Quay' if A3 else 'StoneM')
    bb(PX0 - 0.2, PX1 + 0.2, WY - 1.4, WY + 1.4, WZ - 0.75, WZ - 0.4, 'StoneD' if A3 else 'StoneL')
    if A3:      # damp band to z ~ -2 with a ragged top
        bb(PX0 - 0.05, PX1 + 0.05, WY - 1.25, WY + 1.25, FOOT, -2.15, 'QuayDamp')
        for k, dz in enumerate((0.25, -0.1, 0.35)):
            bb(PX0 - 0.06, PX1 + 0.06, WY - 1.26 + k * 0.84, WY - 1.26 + (k + 1) * 0.84, -2.2, -2.0 + dz, 'QuayDamp')
    else:
        bb(PX0 - 0.05, PX1 + 0.05, WY - 1.25, WY + 1.25, FOOT, WATER + 0.7, 'StoneW')
    bb(PX0 + 0.1, PX1 - 0.1, WY - 0.6, WY + 0.6, WZ - 0.4, WZ + 0.1, 'WoodD')
    bb(PX0 + 0.1, PX1 - 0.1, WY - 0.65, WY + 0.65, WZ + 0.38, WZ + 0.55, 'Metal')
    for sy in (-1, 1):
        bb(PX0 + 0.3, PX0 + 0.5, WY + sy * 0.55 - 0.08, WY + sy * 0.55 + 0.08, WZ - 0.4, WZ + 0.6, 'Metal')
    lantern(PX1 - 0.4, WY - 1.0, WZ - 0.35)
    # ---- flume on trestles from the back, sluice gate, water over the wheel
    _sec('A flume')
    FZ = WZ + WR + 0.25                     # flume bottom
    FY0, FY1 = WY - 1.1, 14.0
    FH = 1.3 if A2 else 1.0
    if A4:
        flume_A4(WX, WY, WZ, WR, WW, FZ, FY0, FH, XE)
    elif A3:
        flume_A3(WX, WY, WZ, WR, WW, FZ, FY0, FH)
    else:
        flume_old(WX, WY, WZ, WR, WW, FZ, FY0, FY1, FH)
    # ---- porch with Hanna's place
    _sec('A porch')
    PY0, PY1 = -8.2, -5.0
    bb(-6.4, 2.4, PY0, PY1, 0.0, 0.55, 'Boards')
    bb(-6.5, 2.5, PY0 - 0.1, PY0 + 0.25, 0.0, 0.6, 'WoodD')
    for k in range(2):
        bb(-3.8, 0.2, PY0 - 0.55 - k * 0.55, PY0 - k * 0.55, 0.0, 0.38 - k * 0.19, 'BoardsD')
    for x in (-6.1, -4.2, 0.6, 2.1):
        bb(x - 0.25, x + 0.25, PY0 + 0.05, PY0 + 0.55, 0.55, 7.0, 'Wood')
        bb(x - 0.35, x + 0.35, PY0 - 0.05, PY0 + 0.65, 0.0, 0.6, 'StoneD')
    bb(-6.5, 2.5, PY0 - 0.05, PY0 + 0.6, 6.7, 7.2, 'WoodD')
    for x in (-6.1, 2.1):        # knee braces
        for sg in (-1, 1):
            if (x < 0 and sg < 0) or (x > 0 and sg > 0):
                continue
            beam3((x, PY0 + 0.3, 5.6), (x + sg * 1.1, PY0 + 0.3, 6.75), 0.2, 0.22, 'Wood')
    # lean-to roof
    a = math.atan2(8.6 - 7.4, PY1 - PY0 + 1.0)
    cbox((9.6, (PY1 - PY0 + 1.6) / math.cos(a), 0.35), (-2.0, (PY0 + PY1) / 2 - 0.4, 8.0), 'Roof', rot=(a, 0, 0))
    for k in range(2):
        cbox((9.65, 0.4, 0.16), (-2.0, PY0 + 0.4 + k * 1.6, 7.4 + 0.22 + k * 1.6 * math.tan(a)), 'RoofStrip',
             rot=(a, 0, 0))
    cbox((9.7, 0.4, 0.55), (-2.0, PY0 - 0.55, 7.25), 'RoofEdge', rot=(a, 0, 0))
    # railings on the porch ends, bench, table with bread, a barrel
    for (x0, x1) in ((-6.4, -4.2), (0.6, 2.4)):
        bb(x0, x1, PY0 + 0.2, PY0 + 0.4, 2.9, 3.15, 'WoodD')
        for x in [x0 + 0.5 + k * 0.45 for k in range(int((x1 - x0 - 0.6) / 0.45) + 1)]:
            bb(x - 0.06, x + 0.06, PY0 + 0.25, PY0 + 0.35, 0.55, 2.9, 'WoodL')
    for x in (-6.25,):
        bb(x - 0.12, x + 0.12, PY0 + 0.3, PY1, 2.9, 3.15, 'WoodD')
    bb(-6.0, -4.6, -6.4, -5.2, 1.6, 1.8, 'BoardsD')                  # bench along the wall
    for x in (-5.8, -4.8):
        bb(x - 0.1, x + 0.1, -6.2, -5.4, 0.55, 1.6, 'Wood')
    bb(-6.0, -4.6, -5.25, -5.1, 1.8, 3.0, 'BoardsD')
    bb(1.2, 2.3, -7.4, -5.6, 2.55, 2.75, 'Boards')                    # table
    for x, y in ((1.35, -7.25), (2.15, -7.25), (1.35, -5.75), (2.15, -5.75)):
        bb(x - 0.08, x + 0.08, y - 0.08, y + 0.08, 0.55, 2.55, 'Wood')
    for k, (x, y) in enumerate(((1.55, -6.9), (1.95, -6.3), (1.6, -5.9))):
        ico(0.32, (x, y, 2.9), 'Bread', sub=1, scale=(1.4, 1.0, 0.65), seed=500 + k)
    sack(1.8, -7.5 + 0.9, 2.75, 0.4, seed=510, tone='Sack', s=0.55)
    barrel(-5.4, -7.3, 0.55, h=2.0, r=0.7)
    ico(0.45, (-5.4, -7.3, 2.75), 'Grain', sub=1, scale=(1.3, 1.3, 0.4), seed=520)
    wall_lantern(-4.7, -HY + FR[1] - 0.45, 4.6, 0, -1)
    lantern(1.4, PY0 + 0.6, 5.25, hang=0.6)
    if A2:      # the wheel now stands where the river-side arm was: sign hangs off the front corner to the street
        sign_board(6.1, -5.0, 8.2, 0.0, -1.0)
    else:
        sign_board(7.0, -4.2, 8.2, 1.0, -0.0)
    # ---- millstones by the door, sacks, cart, fence on the bank
    _sec('A yard')
    for k, (x, y, tilt) in enumerate(((-8.1, -5.75, 0.16), (-6.75, -5.8, 0.2))):
        millstone_disc((x, y, 1.55), 1.5, 0.48, 'Mill', axis_rot=(math.pi / 2 - tilt, 0, 0), furrows=5 + k, seed=k)
    millstone_disc((4.6, -6.6, 0.24), 1.55, 0.48, 'MillD', furrows=6)
    sack(4.3, -6.9, 0.48, 0.6, seed=601)
    sack_pile(4.8, -5.7, 0.0, 0.0, [3, 2], 610)
    sack(3.0, -8.4, 0.0, 0.2, seed=620)
    sack(2.9, -9.6, 0.0, -0.4, lying=True, seed=621)
    if A2:
        flour_spill(3.0, -8.6, 0.7, 950, z=0.045)
    else:
        bb(2.4, 3.6, -9.0, -8.1, 0.02, 0.05, 'Flour')
    cart(-6.6, -11.0, 0.0, math.pi - 0.12, seed=4)
    # bank fence
    for y in (-12.0, -9.8, -7.6, -5.6):
        bb(7.2 - 0.12, 7.2 + 0.12, y - 0.12, y + 0.12, 0.0, 3.0, 'Wood')
    for z in (1.4, 2.7):
        bb(7.2 - 0.08, 7.2 + 0.08, -12.1, -5.5, z, z + 0.18, 'WoodL')
    for i, (x, y, s) in enumerate(((-10.2, -12.0, 0.9), (6.2, -12.3, 0.8), (-10.4, 6.8, 1.0))):
        rubble(x, y, 0.1, s, 700 + i * 3)
    back_lamp = None
    if A3:
        _sec('A3 west + back')
        back_lamp = mill_sides_A3(Z1, Z2)
    # ---- interior
    _sec('A interior')
    x_nut = mill_works(XP, WY, WZ, None, XE, 'a', 2.6)
    # second, idle stone pair in the back corner (spare), sacks along the walls
    sack_pile(-6.8, -2.6, 0.12, math.pi / 2, [3, 2, 1], 800)
    sack_pile(-6.8, 1.8, 0.12, math.pi / 2, [3, 2], 810)
    for k in range(4):
        sack(-3.6 + k * 1.2, 5.4, 0.12, 0.1 * k, seed=820 + k)
    bb(1.0, 4.2, 4.6, 6.0, 0.12, 2.6, 'Boards')                              # grain bin
    bb(0.9, 4.3, 4.5, 6.05, 2.6, 2.8, 'WoodD')
    bb(1.1, 4.1, 4.7, 5.9, 2.4, 2.62, 'Grain')
    # sack scale: post, beam, two pans
    bb(-1.0, -0.7, -3.4, -3.1, 0.12, 4.6, 'Wood')
    beam3((-2.2, -3.25, 4.5), (0.5, -3.25, 4.5), 0.18, 0.2, 'Metal')
    for x in (-2.1, 0.4):
        for sg in (-1, 1):
            seg_between((x + sg * 0.4, -3.25, 2.5), (x, -3.25, 4.5), 0.02, 'Metal', segs=3)
        cyl(0.55, 0.12, (x, -3.25, 2.4), 'Iron', segs=8)
    sack(0.4, -3.25, 2.52, 0.0, seed=830, s=0.55)
    # stairs to the loft (decor) and the sack trap with a chain
    ladder((-4.2, 6.1, 0.12), (-6.6, 6.1, Z1), w=1.4, rungs=10)
    seg_between((-2.4, 1.2, 2.6), (-2.4, 1.2, Z1), 0.06, 'Metal', segs=4)
    torus(0.25, 0.05, (-2.4, 1.2, 2.4), 'Metal', seg=8, ring_=3, rot=(math.pi / 2, 0, 0))
    if A2:
        flour_spill(-2.6, -1.6, 0.8, 960)
        flour_spill(-5.9, -0.1, 0.8, 970)
        # posts with knee braces along the walls (west, front right of the door, east back corner)
        wall_post(-7.5, -0.4, 1, 0, 0.12, Z1 - 0.15)
        wall_post(1.4, -3.5, 0, 1, 0.12, Z1 - 0.15)
        wall_post(5.5, 4.6, -1, 0, 0.12, Z1 - 0.15)
    else:
        for (x0, x1, y0, y1) in ((-3.0, -0.6, -1.5, 0.2), (-7.0, -5.0, -0.6, 0.6)):
            bb(x0, x1, y0, y1, 0.12, 0.14, 'Flour')
    # inner lanterns
    if A2:
        for lx, ly in ((-1.0, -1.6), (-4.5, 3.4)):
            lantern(lx, ly, 7.75, hang=Z1 - 0.15 - (7.75 + 1.15 * 0.6), k=0.6)
    else:
        lantern(-1.0, -1.6, 6.4, hang=Z1 - 7.6)
        lantern(-4.5, 3.4, 6.4, hang=Z1 - 7.6)
    BIG = (x_nut - 2.2, WY + 3.0, 7.75 if A2 else 6.0)     # A2: 40 % smaller, up under the ceiling
    if A2:
        lantern(*BIG, hang=Z1 - 0.15 - (BIG[2] + 1.15 * 0.6), k=0.6)
    else:
        lantern(*BIG, hang=Z1 - 7.2)
    # ---- lights (<= 8 PointLight) and NPC spot
    LIGHTS = [
        ((-4.7, -6.35, 5.6), 260.0),          # wall lantern by the door
        ((1.4, -7.6, 5.6), 280.0),            # porch lantern (Hanna)
        ((PX1 - 0.4, WY - 1.0, WZ + 0.2), 260.0),   # lantern on the wheel pier
        ((-1.0, -1.6, 8.05 if A2 else 6.8), 380.0),           # interior: by the door
        ((-4.5, 3.4, 8.05 if A2 else 6.8), 340.0),            # interior: sacks / stairs
        ((BIG[0], BIG[1], BIG[2] + 0.3), 380.0),   # interior: millstones
    ]
    if back_lamp:
        LIGHTS.append((back_lamp, 240.0))         # A3: lantern under the back lean-to
    NPC = {'miller_widow': (-0.6, -6.6, 0.55)}
    CAMS = {
        1: ((24.0, -30.0, 6.0), (0.5, 0.0, 9.0), 22),
        2: ((34.0, -42.0, 34.0), (1.5, 0.0, 6.0), 28),
        3: ((14.0, -60.0, 8.0), (2.0, 1.0, 10.0), 30),
        4: ((-6.6, 5.0, 5.8), (3.0, -0.5, 2.6), 16),
    }
    if A3:
        CAMS[1] = ((27.0, -30.0, 6.0), (2.5, 0.0, 9.0), 21)
        CAMS[3] = ((52.0, -58.0, 8.0), (3.0, 1.0, 9.0), 30)      # side silhouette from the SE: wheel and spokes clear of the house
        CAMS[5] = ((-21.5, 25.5, 6.0), (0.5, 1.0, 9.0), 20)      # back / west from the street, ~35 away, eye height


# ================================================================ VERSION B
def crow_steps(x0, x1, yf, depth, z0, zr, steps, m='StoneL'):
    """Stepped gable edge on a gable spanning x0..x1 at y = yf (depth along Y)."""
    xc = (x0 + x1) / 2
    half = (x1 - x0) / 2
    for sg in (-1, 1):
        for k in range(steps):
            t0, t1 = k / steps, (k + 1) / steps
            xa = xc + sg * half * (1 - t0)
            xb = xc + sg * half * (1 - t1)
            za = z0 + (zr - z0) * t1
            bb(min(xa, xb) - 0.05, max(xa, xb) + 0.05, yf - depth / 2, yf + depth / 2, z0 + (zr - z0) * t0 - 0.2,
               za + 0.6, 'StoneM')
            bb(min(xa, xb) - 0.2, max(xa, xb) + 0.2, yf - depth / 2 - 0.15, yf + depth / 2 + 0.15, za + 0.6, za + 0.9, m)
    bb(xc - 0.8, xc + 0.8, yf - depth / 2, yf + depth / 2, zr - 0.2, zr + 1.6, 'StoneM')
    bb(xc - 1.0, xc + 1.0, yf - depth / 2 - 0.15, yf + depth / 2 + 0.15, zr + 1.6, zr + 1.9, m)


def buttress(x, y, nx, ny, z1, w=1.4, depth=1.6):
    """Stepped buttress against a wall with outward normal (nx, ny)."""
    yaw = math.atan2(ny, nx)
    for k, (dd, zt) in enumerate(((depth, z1 * 0.45), (depth * 0.68, z1 * 0.8), (depth * 0.38, z1))):
        c = (x + nx * dd / 2, y + ny * dd / 2, zt / 2)
        cbox((dd, w, zt), c, 'StoneM', rot=(0, 0, yaw))
        cbox((0.35, w + 0.1, 0.5), (x + nx * (dd - 0.1), y + ny * (dd - 0.1), zt - 0.1), 'StoneL',
             rot=(0, -0.6, yaw))


def build_B():
    global LIGHTS, NPC, CAMS
    FR[0], FR[1] = -1.0, 3.5
    HX, HY = 8.0, 9.5             # house x -9..7, y -6..13
    Z1, Z2 = 9.0, 17.0
    DOOR = (-2.2, 2.2, 0.0, 8.0)
    XE = FR[0] + HX               # 7
    YF = FR[1] - HY               # front face y = -6
    YB = FR[1] + HY               # back face y = 13
    WR, WW, WX, WZ = 4.8, 2.3, 9.3, 1.6
    WYS = (-0.6, 9.8)
    RX0, RX1 = 11.4, 12.6         # outer race wall
    # ---- ground
    _sec('B ground')
    bb(-8.0, 6.0, -5.0, 12.0, -0.3, 0.12, 'Cobble')                    # stone-flagged mill floor
    bb(-12.0, RX0 - 4.2, -13.0, YF, -0.35, 0.02, 'Earth')
    bb(-4.4, 2.4, -9.2, YF, -0.3, 0.06, 'Cobble')                       # cobbled apron
    # ---- walls (two stone storeys)
    _sec('B walls')
    win_g = {0: [(-5.0, 2.2), (5.0, 2.2)], math.pi: [(-4.0, 2.2), (4.0, 2.2)],
             math.pi / 2: [(-4.6, 2.2), (4.3, 2.2)], -math.pi / 2: [(-5.0, 2.2), (0.0, 2.2), (5.0, 2.2)]}
    win_u = {0: [(-4.4, 2.2), (0.0, 2.2), (4.4, 2.2)], math.pi: [(-4.0, 2.2), (4.0, 2.2)],
             math.pi / 2: [(-6.5, 2.2), (-2.0, 2.2), (2.4, 2.2), (6.8, 2.2)],
             -math.pi / 2: [(-6.0, 2.2), (-2.0, 2.2), (2.0, 2.2), (6.0, 2.2)]}
    walls = [(0.0, HY, HX, [DOOR]), (math.pi, HY, HX, []), (math.pi / 2, HX, HY, []), (-math.pi / 2, HX, HY, [])]
    for i, (rot, d, half, holes) in enumerate(walls):
        z0 = FOOT if rot == math.pi / 2 else 0.0
        wh = holes + [(u - w / 2, u + w / 2, 3.4, 6.4) for u, w in win_g[rot]]
        stone_face(rot, d, -half, half, z0, Z1, wh, 200 + i, p=0.42)
        inner_skin(rot, d, -half + T, half - T, 0.12, Z1, wh)
        for u, w in win_g[rot]:
            window(rot, d, u, 3.4, w, 3.0, lit=(i + int(u)) % 3 != 1, shutters=False, frame='StoneL', arch=True)
        for sgn in (-1, 1):
            quoins(rot, d, sgn * half, z0, Z2, 240 + i * 2 + sgn, side=-sgn)
    with roof():
        for i, (rot, d, half, holes) in enumerate(walls):
            stone_face(rot, d, -half, half, Z1, Z2, [(u - w * 0.425, u + w * 0.425, 11.2, 14.0) for u, w in win_u[rot]],
                       260 + i, p=0.3)
            wbox(rot, -half - 0.45, half + 0.45, -d - 0.6, -d + 0.2, Z1 - 0.15, Z1 + 0.45, 'StoneL', drop=('+y',))
            wbox(rot, -half - 0.5, half + 0.5, -d - 0.65, -d + 0.2, Z2 - 0.5, Z2, 'StoneL', drop=('+y',))
            for u, w in win_u[rot]:
                window(rot, d, u, 11.2, w * 0.85, 2.8, lit=(i + int(u * 3)) % 4 != 1, shutters=False,
                       frame='StoneL', arch=True)
        bb(-8.0, 6.0, -5.0, 12.0, Z1 - 0.15, Z1 + 0.25, 'BoardsD')             # upper floor
        # roof: ridge along Y, crow-stepped gables front and back
        _sec('B roof')
        pitch = math.radians(52)
        zr = gable_roof_y(YF + 0.6, YB - 0.6, FR[0], HX - 0.2, Z2, pitch, 1.4, battens=5, barge=False)
        for yg, sgn in ((YF + 0.5, -1), (YB - 0.5, 1)):
            prism([(-HX, Z2), (HX, Z2), (0.0, zr + 0.3)], 1.0, (FR[0], yg, 0), 'StoneM')
            crow_steps(FR[0] - HX, FR[0] + HX, yg, 1.3, Z2, zr, 5)
            # rose window with a stone ring (the millstone motif)
            zc = Z2 + 3.2
            c = (FR[0], yg + sgn * 0.62, zc)
            cyl(1.25, 0.2, (c[0], c[1] - sgn * 0.1, zc), 'Glow', segs=12, rot=(math.pi / 2, 0, 0))
            ring(c, 1.8, 1.2, 0.4, 'StoneL', seg=12, axis='z').matrix_world = \
                Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation(Vector(c) * -1)
            for k in range(6):
                cbox((2.4, 0.16, 0.16), c, 'StoneL', rot=(0, math.pi * k / 6, 0))
        chimney(FR[0] - 4.2, 9.5, zr - 7.0, zr - 0.6, w=1.9)
        # round corner tower (front left) with a conical roof
        _sec('B tower')
        TX, TY, TR = FR[0] - HX - 0.4, YF - 0.4, 2.7
    TX, TY, TR = FR[0] - HX - 0.4, YF - 0.4, 2.7
    cyl(TR, Z1, (TX, TY, 0.0), 'StoneM', segs=14, bottom=False)
    cyl(TR + 0.35, 1.4, (TX, TY, 0.0), 'StoneD', segs=14, r2=TR + 0.05, bottom=False)
    with roof():
        cyl(TR, 21.5 - Z1, (TX, TY, Z1), 'StoneM', segs=14, caps=False)
        for k in range(14):
            a = 2 * math.pi * k / 14
            cbox((0.6, 0.7, 0.9), (TX + math.cos(a) * (TR + 0.15), TY + math.sin(a) * (TR + 0.15), 21.0), 'StoneL',
                 rot=(0, 0, a))
        ring((TX, TY, 21.75), TR + 0.55, TR - 0.3, 0.5, 'StoneL', seg=14, axis='z')
        cyl(TR + 0.75, 8.5, (TX, TY, 22.0), 'Roof', segs=14, r2=0.0, bottom=False)
        ring((TX, TY, 22.1), TR + 0.8, TR + 0.2, 0.3, 'RoofEdge', seg=14, axis='z', sides=False)
        seg_between((TX, TY, 30.3), (TX, TY, 33.0), 0.09, 'Metal', segs=5)
        ico(0.3, (TX, TY, 31.4), 'Gold', sub=1)
        cbox((1.3, 0.06, 0.7), (TX + 0.65, TY, 32.4), 'Metal')
        for z, a in ((13.0, math.radians(200)), (17.4, math.radians(235))):
            cx_, cy_ = TX + math.cos(a) * (TR - 0.2), TY + math.sin(a) * (TR - 0.2)
            cbox((0.6, 0.5, 2.0), (cx_, cy_, z), 'Glow', rot=(0, 0, a))
            cbox((0.95, 0.55, 0.3), (TX + math.cos(a) * TR, TY + math.sin(a) * TR, z - 1.1), 'StoneL', rot=(0, 0, a))
    for z, a in ((4.4, math.radians(215)),):
        cbox((0.6, 0.5, 2.0), (TX + math.cos(a) * (TR - 0.2), TY + math.sin(a) * (TR - 0.2), z), 'Glow', rot=(0, 0, a))
    # buttresses on the front and back
    _sec('B buttress')
    for x in (FR[0] + HX - 0.7,):
        buttress(x, YF, 0, -1, 12.0)
    for x in (FR[0] - 3.8, FR[0] + 3.8):
        buttress(x, YB, 0, 1, 12.0)
    for y in (-1.0, 6.0):
        buttress(FR[0] - HX, y, -1, 0, 12.0)
    # arched door with a carved millstone above
    u0, u1, _, dh = DOOR
    n = 9
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        r0, r1 = (u1 - u0) / 2 + 0.05, (u1 - u0) / 2 + 1.1 + (0.25 if k == n // 2 else 0.0)
        pts = [(math.cos(a0) * r0, math.sin(a0) * r0), (math.cos(a0) * r1, math.sin(a0) * r1),
               (math.cos(a1) * r1, math.sin(a1) * r1), (math.cos(a1) * r0, math.sin(a1) * r0)]
        prism(pts, 1.0, (FR[0] + (u0 + u1) / 2, YF - 0.2, dh - 2.2), 'StoneL' if k % 2 else 'StoneM')
    for u in (u0, u1):
        wbox(0.0, u - 0.7, u + 0.7, -HY - 0.5, -HY + 0.3, 0.0, dh - 2.2, 'StoneL', drop=('+y',))
    # fill above the rectangular hole up to the arch
    bb(FR[0] + u0, FR[0] + u1, YF, YF + T, dh, dh + 0.2, 'StoneM')
    prism([(math.cos(math.pi * k / 8) * ((u1 - u0) / 2), math.sin(math.pi * k / 8) * ((u1 - u0) / 2))
           for k in range(9)], 0.9, (FR[0] + (u0 + u1) / 2, YF + 0.45, dh - 2.2), 'StoneM')
    door_leaf((FR[0] + u0 + 0.1, YF + T, 0.12), math.pi / 2 + 0.3, 2.1, dh - 2.4)
    door_leaf((FR[0] + u1 - 0.1, YF + T, 0.12), math.pi / 2 - 0.3 + math.pi, 2.1, dh - 2.4)
    # carved millstone with a gold sheaf (relief) over the arch
    millstone_disc((FR[0], YF - 0.45, dh + 1.15 + 0.0), 1.05, 0.35, 'StoneL', axis_rot=(math.pi / 2, 0, 0), furrows=6)
    # ---- race: outer wall, pier between the wheels, sluice gate, water
    _sec('B race')
    RY0, RY1 = -7.5, 16.5
    bb(RX0, RX1, RY0, RY1, FOOT, -0.6, 'StoneM')
    bb(RX0 - 0.2, RX1 + 0.2, RY0, RY1, -0.6, -0.2, 'StoneL')
    bb(RX0 - 0.06, RX0, RY0, RY1, FOOT, WATER + 0.8, 'StoneW', drop=('+x',))
    bb(RX1, RX1 + 0.06, RY0, RY1, FOOT, WATER + 0.8, 'StoneW', drop=('-x',))
    stone_face(math.pi / 2, -RX1 + FR[0] + 0.0 if False else 0.0, 0, 0, 0, 0, [], 0) if False else None
    for y in range(int(RY0) + 1, int(RY1), 2):
        bb(RX1 - 0.05, RX1 + 0.12, y - 0.85, y + 0.85, -3.0 + (y % 3) * 0.7, -2.2 + (y % 3) * 0.7, 'StoneL')
    PY0, PY1 = WYS[0] + WR + 0.25, WYS[1] - WR - 0.25
    bb(XE, RX0, PY0, PY1, FOOT, 1.0, 'StoneM')                          # pier between the wheels
    bb(XE, RX0, PY0 - 0.15, PY1 + 0.15, 1.0, 1.35, 'StoneL')
    prism([(-0.6, 0), (0.6, 0), (0, -0.9)], RX0 - XE, ((XE + RX0) / 2, PY1, 0), 'StoneM', rot=(0, 0, 0)) if False else None
    bb(XE + 0.0, RX0, PY0 - 0.05, PY1 + 0.05, FOOT, WATER + 0.9, 'StoneW')
    bb(XE, XE + 0.3, RY0, RY1, FOOT, WATER + 0.8, 'StoneW', drop=('-x',))
    bb(XE, RX0, YB + 0.0, RY1, FOOT, -0.0, 'StoneM') if False else None
    bb(XE - 0.6, XE, YB, RY1, FOOT, 1.0, 'StoneM')                     # race inner wall past the house
    bb(XE - 0.8, XE + 0.2, YB, RY1, 1.0, 1.4, 'StoneL')
    bb(XE, RX0, YF - 1.5 if False else RY0, RY1, WATER - 0.6, WATER, 'Water', drop=('-z',))
    # sluice gate upstream
    GY = 15.0
    for x in (XE + 0.2, RX0 - 0.2):
        bb(x - 0.25, x + 0.25, GY - 0.25, GY + 0.25, -0.5, 6.2, 'Wood')
    bb(XE - 0.2, RX0 + 0.2, GY - 0.3, GY + 0.3, 5.8, 6.4, 'WoodD')
    bb(XE + 0.45, RX0 - 0.45, GY - 0.12, GY + 0.12, -1.2, 1.6, 'BoardsD')
    for x in (XE + 2.0, RX0 - 2.0):
        bb(x - 0.1, x + 0.1, GY - 0.1, GY + 0.1, 1.6, 7.6, 'Metal')
    xcyl(0.35, XE + 0.2, RX0 - 0.2, GY, 6.9, 'WoodD', segs=8)
    for x in (XE + 0.6, RX0 - 0.6):
        for k in range(4):
            cbox((0.12, 1.6, 0.12), (x, GY, 6.9), 'WoodL', rot=(math.pi * k / 4, 0, 0))
    bb(XE - 0.3, RX0 + 0.3, GY + 0.35, GY + 1.6, 1.3, 1.5, 'Boards')         # footbridge plank
    # ---- wheels (two rotors), axles, bearings on the race wall, pit wheels inside
    _sec('B wheels')
    XP = 6.0 - 0.6
    for idx, wy in enumerate(WYS):
        lab = 'a' if idx == 0 else 'b'
        with group('kolo_' + lab + '_', (WX, wy, WZ)):
            water_wheel((WX, wy, WZ), WR, WW, 'under', nb=16, arms=8, seed=10 + idx)
            xcyl(0.36, XP - 0.25, RX1 - 0.1, wy, WZ, 'WoodD', segs=8)
            pit_wheel((XP, wy, WZ + 0.0 if False else WZ), 2.1, 24)
        bb(RX0 + 0.1, RX1 - 0.1, wy - 0.7, wy + 0.7, WZ - 0.4, WZ - 0.25, 'WoodD')
        bb(RX0 - 0.1, RX1 + 0.1, wy - 0.75, wy + 0.75, -0.2, WZ - 0.4, 'StoneL')
        bb(RX0 + 0.1, RX1 - 0.1, wy - 0.7, wy + 0.7, WZ + 0.38, WZ + 0.55, 'Metal')
        foam(WX - 1.6, WX + 1.6, wy - WR - 1.8, wy - 1.0, 6, 900 + idx * 20)
    bb(XE - 0.2, XE + 0.4, WYS[0] - 0.9, WYS[0] + 0.9, WZ + 0.4, WZ + 0.8, 'WoodD')
    bb(XE - 0.2, XE + 0.4, WYS[1] - 0.9, WYS[1] + 0.9, WZ + 0.4, WZ + 0.8, 'WoodD')
    lantern((XE + RX0) / 2, (PY0 + PY1) / 2, 1.4)
    # ---- Hanna's stone landing with a canopy over the door
    _sec('B landing')
    LY0 = YF - 3.4
    bb(FR[0] - 5.2, FR[0] + 5.2, LY0, YF, 0.0, 0.6, 'StoneL')
    bb(FR[0] - 2.4, FR[0] + 2.4, LY0 - 0.6, LY0, 0.0, 0.3, 'StoneM')
    for sg in (-1, 1):
        x = FR[0] + sg * 4.6
        bb(x - 0.35, x + 0.35, LY0 + 0.1, LY0 + 0.8, 0.6, 7.2, 'Wood')
        bb(x - 0.5, x + 0.5, LY0 - 0.05, LY0 + 0.95, 0.6, 1.1, 'StoneD')
        beam3((x, LY0 + 0.45, 6.0), (x, YF - 0.1, 7.6), 0.22, 0.25, 'Wood')
    bb(FR[0] - 5.0, FR[0] + 5.0, LY0 + 0.1, LY0 + 0.8, 7.0, 7.5, 'WoodD')
    a = math.atan2(1.6, 3.6)
    cbox((11.2, 4.6 / math.cos(a), 0.35), (FR[0], (LY0 + YF) / 2 - 0.3, 8.0), 'Roof', rot=(a, 0, 0))
    cbox((11.3, 0.4, 0.55), (FR[0], LY0 - 0.6, 7.25), 'RoofEdge', rot=(a, 0, 0))
    for k in range(2):
        cbox((11.25, 0.4, 0.16), (FR[0], LY0 + 0.3 + k * 1.6, 7.45 + k * 1.6 * math.tan(a)), 'RoofStrip', rot=(a, 0, 0))
    bb(FR[0] - 5.0, FR[0] - 3.4, YF - 1.2, YF - 0.2, 1.6, 1.8, 'BoardsD')          # bench
    for x in (FR[0] - 4.8, FR[0] - 3.6):
        bb(x - 0.1, x + 0.1, YF - 1.0, YF - 0.4, 0.6, 1.6, 'Wood')
    for k, (dx, dy) in enumerate(((3.4, -1.0), (4.4, -1.6), (3.9, -2.4))):
        sack(FR[0] + dx, YF + dy, 0.6, 0.3 * k, seed=1000 + k)
    bb(FR[0] + 2.8, FR[0] + 4.9, YF - 3.0, YF - 0.6, 0.6, 0.62, 'Flour')
    for sg in (-1, 1):
        wall_lantern(FR[0] + sg * 3.3, YF - 0.5, 4.8, 0, -1)
    sign_board(FR[0] + HX + 0.0, YF + 1.0, 8.6, 1.0, 0.0)
    flower_box(FR[0] - 5.0, YF - 0.5, 3.0, 0.0, 2.4, seed=1100)
    flower_box(FR[0] + 5.0, YF - 0.5, 3.0, 0.0, 2.4, seed=1110)
    # ---- yard: millstones by the door, sack pile, cart
    _sec('B yard')
    for k, (x, y, tilt) in enumerate(((FR[0] - 6.6, YF - 0.4 - 3.1, 0.18),)):
        pass
    millstone_disc((FR[0] - 6.5, YF - 3.9, 1.55), 1.5, 0.48, 'Mill', axis_rot=(math.pi / 2 - 0.0, 0, 0.35), furrows=6)
    millstone_disc((FR[0] - 6.9, YF - 3.0, 1.5), 1.45, 0.46, 'MillD', axis_rot=(math.pi / 2 + 0.25, 0, 0.35),
                   furrows=5)
    bb(FR[0] - 7.6, FR[0] - 5.4, YF - 4.6, YF - 2.4, 0.0, 0.05, 'StoneD')
    millstone_disc((FR[0] + 6.6, YF - 4.4, 0.24), 1.55, 0.48, 'MillD', furrows=6)
    sack(FR[0] + 6.4, YF - 4.6, 0.48, 0.4, seed=1201)
    sack_pile(FR[0] + 6.4, YF - 1.4, 0.0, 0.0, [3, 2, 1], 1210)
    cart(-7.2, -12.6, 0.0, math.pi - 0.15, seed=6)
    for y in (-12.5, -10.0, -7.6):
        bb(XE - 0.12 + 0.2, XE + 0.12 + 0.2, y - 0.12, y + 0.12, 0.0, 3.0, 'Wood')
    for z in (1.4, 2.7):
        bb(XE + 0.12, XE + 0.28, -12.6, -6.6, z, z + 0.18, 'WoodL')
    bb(XE, XE + 1.0, -13.0, RY0, FOOT, 0.0, 'StoneM')
    bb(XE - 0.1, XE + 1.2, -13.0, RY0, -0.25, 0.15, 'StoneL')
    for i, (x, y, s) in enumerate(((-11.0, -12.6, 0.9), (-11.3, 9.0, 1.1), (5.4, 14.4, 0.8))):
        rubble(x, y, 0.1, s, 1300 + i * 3)
    # ---- interior: two stone pairs, sacks, stairs
    _sec('B interior')
    nuts = [mill_works(XP, wy, WZ + 0.0, None, XE, 'a' if i == 0 else 'b', 2.1) for i, wy in enumerate(WYS)]
    sack_pile(-6.8, -2.6, 0.12, math.pi / 2, [3, 2, 1], 1400)
    sack_pile(-6.8, 2.6, 0.12, math.pi / 2, [3, 2], 1410)
    sack_pile(-6.8, 7.6, 0.12, math.pi / 2, [3, 2, 1], 1420)
    for k in range(4):
        sack(-3.6 + k * 1.2, 11.4, 0.12, 0.1 * k, seed=1430 + k)
    bb(-3.0, 0.4, 10.6, 12.0, 0.12, 2.6, 'Boards')
    bb(-3.1, 0.5, 10.5, 12.05, 2.6, 2.8, 'WoodD')
    bb(-2.9, 0.3, 10.7, 11.9, 2.4, 2.62, 'Grain')
    ladder((-5.6, 11.9, 0.12), (-5.6, 9.2, Z1), w=1.4, rungs=10)
    seg_between((-2.4, 4.6, 2.6), (-2.4, 4.6, Z1), 0.06, 'Metal', segs=4)
    torus(0.25, 0.05, (-2.4, 4.6, 2.4), 'Metal', seg=8, ring_=3, rot=(math.pi / 2, 0, 0))
    for (x0, x1, y0, y1) in ((-3.0, -0.6, -1.5, 0.2), (-2.0, 0.0, 5.0, 6.5)):
        bb(x0, x1, y0, y1, 0.12, 0.14, 'Flour')
    # interior columns carrying the floor beams
    for y in (2.0, 7.0):
        cyl(0.45, Z1 - 0.2, (-2.6, y, 0.12), 'StoneM', segs=8)
        bb(-8.0, 6.0, y - 0.3, y + 0.3, Z1 - 0.7, Z1 - 0.15, 'WoodD')
    lantern(-2.6, 2.0 - 0.8, 6.2, hang=0.0)
    beam3((-2.6, 2.0 - 0.5, 7.0), (-2.6, 2.0 - 0.8, 7.0), 0.1, 0.1, 'Metal')
    lantern(nuts[0] - 2.2, WYS[0] + 2.6, 6.0, hang=Z1 - 7.2)
    lantern(nuts[1] - 2.2, WYS[1] - 2.6, 6.0, hang=Z1 - 7.2)
    LIGHTS = [
        ((FR[0] - 3.3, YF - 1.4, 5.0), 260.0),        # door lanterns
        ((FR[0] + 3.3, YF - 1.4, 5.0), 260.0),
        (((XE + RX0) / 2, (PY0 + PY1) / 2, 2.0), 240.0),   # lantern on the race pier between the wheels
        ((-2.6, 1.2, 6.6), 380.0),                      # interior column lantern
        ((nuts[0] - 2.2, WYS[0] + 2.6, 6.4), 380.0),    # millstones a
        ((nuts[1] - 2.2, WYS[1] - 2.6, 6.4), 380.0),    # millstones b
    ]
    NPC = {'miller_widow': (FR[0] + 1.8, YF - 2.0, 0.6)}
    CAMS = {
        1: ((26.0, -32.0, 6.0), (1.0, 2.0, 10.0), 21),
        2: ((38.0, -40.0, 34.0), (1.5, 3.0, 6.0), 28),
        3: ((16.0, -62.0, 9.0), (2.0, 3.0, 11.0), 30),
        4: ((-3.2, 11.6, 6.0), (3.0, -2.0, 2.4), 16),
    }


# ================================================================ build, join, export
LIGHTS, NPC, CAMS = [], {}, {}
(build_A if VAR.startswith('A') else build_B)()
_sec('end')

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
    # rotor meshes: origin on the rotation axis
    for pf, piv in PIVOT.items():
        if name.startswith(pf):
            o.data.transform(Matrix.Translation((-piv[0], -piv[1], -piv[2])))
            o.location = piv
    finals.append(o)

tris = 0
for o in sorted(finals, key=lambda o: o.name):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    tris += n
    print('%-34s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
for (a, ta), (b, tb) in zip(_SEC, _SEC[1:]):
    print('SECTION %-30s %6d' % (a, tb - ta))
lo = [min((o.matrix_world @ v.co)[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max((o.matrix_world @ v.co)[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 1) for x in lo], [round(x, 1) for x in hi])
print('PIVOTS', PIVOT)
print('LIGHTS', len(LIGHTS), LIGHTS)
print('NPC', NPC)

for o in bpy.data.objects:
    o.select_set(o in finals)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)
if os.environ.get('EXTENT'):
    for o in finals:
        zs = [(o.matrix_world @ v.co) for v in o.data.vertices]
        print('EXTENT %-34s x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f' % (
            o.name, min(p.x for p in zs), max(p.x for p in zs), min(p.y for p in zs), max(p.y for p in zs),
            min(p.z for p in zs), max(p.z for p in zs)))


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
    """Land west of the bank (z 0), the river east of it (z WATER), the far bank, houses, pines, mountains."""
    rr = random.Random(5)
    PREFIX[0] = ''
    mat('RHouse', '#CFC7B6', 'x', 0.95)
    mat('RGrass', '#557A45', 'x', 0.97)
    mat('RTall', '#4E7040', 'x', 0.9)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    mat('RBed', '#3A3A34', 'x', 1.0)
    XB = 7.0
    bm = bmesh.new()
    step = 6.0
    for i in range(-30, 30):
        for j in range(-30, 30):
            x0, y0 = i * step, j * step
            if x0 >= XB - 0.01 and x0 < 48:
                continue

            def h(x, y):
                if x >= 48:
                    return WATER + min(8.0, (x - 48) * 0.5)
                dist = max(0.0, max(abs(x) - 22, abs(y) - 20))
                return -0.05 + min(1.0, dist / 40) * (2.0 * math.sin(0.05 * x + 0.7) * math.cos(0.045 * y))
            xa = min(x0 + step, XB) if x0 < XB else x0 + step
            vs = [bm.verts.new((x, y, h(x, y))) for x, y in ((x0, y0), (xa, y0), (xa, y0 + step), (x0, y0 + step))]
            bm.faces.new(vs)
    link(bm, 'RGrass')
    bb(XB, 60, -180, 180, WATER - 4.0, WATER - 3.6, 'RBed')
    bb(XB, 60, -180, 180, WATER - 0.62, WATER - 0.02, 'Water', drop=('-z',))
    bb(XB - 0.3, XB + 0.6, -180, -14.0, WATER - 2, 0.0, 'StoneM')
    bb(XB - 0.3, XB + 0.6, 17.0, 180, WATER - 2, 0.0, 'StoneM')
    bb(-180, XB - 0.3, -30.0, -15.5, -0.3, 0.06, 'Cobble')
    for (x, y, w, d, hh) in ((-30, 8, 14, 14, 14), (-30, 30, 14, 16, 13), (-22, -38, 18, 12, 14), (6, -40, 16, 12, 16),
                             (70, -10, 14, 12, 13), (72, 24, 16, 14, 15)):
        z = -0.4 if x < 40 else 2.0
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + hh, 'RHouse')
        for k in range(int(w // 4) + 1):
            xx = x - w / 2 + k * w / (w // 4)
            bb(xx - 0.3, xx + 0.3, y - d / 2 - 0.15, y + d / 2 + 0.15, z, z + hh, 'Wood')
        prism([(-d / 2 - 1.5, 0.0), (d / 2 + 1.5, 0.0), (0.0, d * 0.75)], w + 2.4, (x, y, z + hh - 1.2), 'Roof',
              rot=(0, 0, math.pi / 2))
        for xx in (x - w / 4, x + w / 4):
            for fy in (y - d / 2 - 0.2, y + d / 2 + 0.2):
                if rr.random() < 0.6:
                    bb(xx - 1.1, xx + 1.1, fy - 0.1, fy + 0.1, z + 3.5, z + 6.0, 'Glow')
    for i in range(40):
        x, y = rr.uniform(-90, 110), rr.uniform(20, 110)
        if abs(x) < 25 and y < 30 or 0 < x < 50:
            continue
        z = 0.0
        hh = rr.uniform(14, 24)
        cyl(0.6, hh * 0.3, (x, y, z), 'WoodD', segs=5)
        for k in range(3):
            cyl(hh * (0.22 - k * 0.05), hh * 0.38, (x, y, z + hh * (0.18 + k * 0.24)), 'RPine', segs=7, r2=0.0)

    def peak(x, y, r_, h, seed):
        for m_, f, zf in (('RMount', 1.0, 0.0), ('RSnow', 0.36, 0.64)):
            bm = bmesh.new()
            n_ = 11
            ring_ = [bm.verts.new((math.cos(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                   math.sin(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                   0.0)) for i in range(n_)]
            tip = bm.verts.new((0, 0, h * (1 - zf) + 1.0))
            for i in range(n_):
                bm.faces.new((ring_[i], ring_[(i + 1) % n_], tip))
            xform(bm, (x, y, h * zf - 10 + (1.5 if zf else 0.0)), (0, 0, 0))
            link(bm, m_)
    for k, (x, y, r_, h) in enumerate(((-420, 700, 260, 430), (-120, 820, 300, 560), (240, 760, 260, 480),
                                       (560, 640, 240, 380), (-720, 560, 230, 340), (820, 480, 220, 320),
                                       (-900, -100, 260, 380), (900, -200, 260, 400), (-600, -700, 260, 420),
                                       (300, -800, 300, 520), (1100, 300, 260, 420))):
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
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    world = bpy.data.worlds.new('w')
    sc.world = world
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_end = 3000
    loc, target, lens = CAMS[shot]
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        loc, target, lens = tuple(v[:3]), tuple(v[3:6]), v[6]
    cam.location = loc
    cam_d.lens = lens
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (VERSION, shot)))
    if shot == 3:     # silhouette on a light background: every surface flat near-black, world light grey
        sc.render.engine = 'CYCLES'
        sc.cycles.device = 'CPU'
        sc.cycles.samples = 8
        sc.cycles.max_bounces = 0
        sc.render.threads_mode = 'FIXED'
        sc.render.threads = int(os.environ.get('THREADS', '4'))
        sc.view_settings.view_transform = 'Standard'
        world.use_nodes = True
        world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.78, 0.8, 0.83, 1.0)
        blk = bpy.data.materials.new('sil')
        blk.use_nodes = True
        bs = blk.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
        bs.inputs['Roughness'].default_value = 1.0
        bs.inputs['Specular IOR Level'].default_value = 0.0
        bpy.context.view_layer.material_override = blk
        for o in finals:
            if o.name.startswith('woda') or o.name.startswith('piana'):
                o.hide_render = True
        bpy.ops.render.render(write_still=True)
        print('RENDERED', sc.render.filepath)
        return
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '32'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(os.environ.get('THREADS', '4'))
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    world_gradient(world, '#1A2236', '#3A4A6A', 1.0)
    render_extras()
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.2
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(70), 0, math.radians(float(os.environ.get('SUNZ', '35'))))
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.35
    fill_d.color = (0.55, 0.62, 0.85)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(25), 0, math.radians(150))
    if shot != 4:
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
        link(bm, 'mist')
    for lc, w in LIGHTS:
        add_light(lc, w * float(os.environ.get('IN', '1.0')), size=0.8)
    if shot == 4:      # the game hides dach_ while the player is inside; render-only ambient stand-in
        for o in finals:
            if o.name.startswith('dach_'):
                o.hide_render = True
        add_light((0.0, 2.0, 9.0), 450 * float(os.environ.get('AMB', '1.0')), color=(0.8, 0.8, 0.85), size=10.0)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.45' if shot != 4 else '0.55'))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if len(sys.argv) >= 4 and sys.argv[2] == 'render':
    render(int(sys.argv[3]))
