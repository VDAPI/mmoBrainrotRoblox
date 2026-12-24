"""Tavern "Pod Kamiennym Smokiem" (miasto.karczma) for the city of Vaelthorn, version 2. One model, walk-in interior.

Two-storey timber-framed house (dark beams #3B2A1F on plaster #CFC7B6) on a stone plinth, jettied upper floor, steep
slate roof with a deep overhang and two dormers, a big stone chimney on the east gable. Over the open double door a
small porch roof and a forged sign bracket with a crouching stone dragon. Warm windows, lanterns, a beer garden with
benches and barrels on a stone terrace; the house stands on a slope (street ~7 studs lower, yard and hill behind
higher), the terrace is held by stepped retaining walls and reached from the street by a flight of stairs.

Interior (walk-in through the open 3.6 x 6.4 door): hall 26 x 19, beamed ceiling at 18 over a double-height hall,
a gallery (antresola) at 10.6 along the back wall reached by stairs along the west wall. Bar counter with tap barrels
and bottle shelves (back left, under the gallery), a big stone fireplace with fire, two armchairs and a rug (east wall)
and a stone dragon head trophy above it, five tables with benches / stools, mugs and candles, two cartwheel chandeliers
with candles hanging from tie beams, a bard stage in the back right corner, a notice board by the door.

Every output mesh is named `<name>__<RobloxMaterial>`. Roof, gables, dormers and the ceiling at z = 18 use the prefix
`dach_` (the game hides them while the player is inside). Entrance faces -Y (Blender). 1 Blender unit = 1 stud, Z up
(GLB exported Y up). Origin: centre of the hall floor line (x = 0, y = 0 is 3 studs in front of the hall centre),
floor z = 0, terrace z = -0.2, street z ~ -7.

v3 (R26): window bars without a cross (two upright mullions, three lights), the dormers' little roofs pitched the right way
(their slabs crossed like an X over the gable), the braces under the front windows lean together instead of crossing. Everything else as in v2.

python3 art/zespol/miasto/karczma/build.py            -> v03.glb + triangle count
python3 art/zespol/miasto/karczma/build.py render N   -> also renders shot N (1..4) to v02_N.png

v2 (critic notes on v1): the two roof slopes were tilted the wrong way (a butterfly roof whose front slab stuck out
past the gable); now a proper gable roof with shingle courses every ~1 stud and an eave band two tones darker.
Narrower quoins (0.6) and a slimmer chimney stack standing clear above the ridge. A 3 x 2 sign on a long arm over
the front stairs with a lantern, barrels and mugs at the door. Fireplace: ember #FF7A30 in a dark brick surround.
Hall plaster in two tones with a grime band ~1 stud over the floor. Upper-floor walls also use the dach_ prefix.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = 'v03'
rnd = random.Random(11)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


# ---------------------------------------------------------------- scene / materials
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, SMOOTH, parts = {}, {}, set(), {}
ROOF = [False]
ROOFMAP = {}


def mat(name, color, mesh, rough=0.85, metal=0.0, emit=None, strength=0.0, smooth=False):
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
    parts[name] = []
    if smooth:
        SMOOTH.add(name)
    return m


# palette: docs/wyglad/STYL.md (direction C)
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('Mortar', '#4A4845', 'fugi__Slate', 0.97)
mat('Plaster', '#CFC7B6', 'tynk__Plaster', 0.95)
mat('Grime', '#A69E8C', 'tynk_brudny__Plaster', 0.97)
mat('Soot', '#2A2624', 'sadza__Slate', 1.0)
mat('Roof', '#343B47', 'dach__Slate', 0.9)
mat('RoofB', '#2D333D', 'dach_gont__Slate', 0.92)
mat('RoofStrip', '#252A33', 'dach_listwy__Slate', 0.92)
mat('RoofEdge', '#1A1E25', 'dach_okap__Slate', 0.95)
mat('Wood', '#3B2A1F', 'belki__Wood', 0.85)
mat('WoodD', '#2A1E16', 'belki_ciemne__Wood', 0.9)
mat('Furn', '#4E3828', 'meble__Wood', 0.8)
mat('FloorA', '#4A3A2C', 'podloga__WoodPlanks', 0.85)
mat('FloorB', '#3C2F24', 'podloga_ciemna__WoodPlanks', 0.88)
mat('Door', '#2E2017', 'drzwi__WoodPlanks', 0.85)
mat('Shutter', '#2F4652', 'okiennice__WoodPlanks', 0.85)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.55, 0.3)
mat('Pewter', '#6F6E6C', 'cyna__SmoothPlastic', 0.45, 0.5)
mat('Gold', '#C9A050', 'zloto__SmoothPlastic', 0.35, 0.8)
mat('Cloth', '#1E2A44', 'tkanina__Fabric', 0.95)
mat('Leather', '#4B3A35', 'skora__Fabric', 0.8)
mat('Paper', '#D8CFB8', 'papier__SmoothPlastic', 0.9)
mat('Wax', '#E9E2D0', 'swiece__SmoothPlastic', 0.6)
mat('BottleG', '#2B4C35', 'butelki__Glass', 0.2)
mat('BottleB', '#5A3A28', 'butelki_brazowe__Glass', 0.2)
mat('FlowerR', '#B5524A', 'kwiaty__SmoothPlastic', 0.7)
mat('FlowerY', '#D9B44A', 'kwiaty_zolte__SmoothPlastic', 0.7)
mat('Leaf', '#2B4C35', 'liscie__SmoothPlastic', 0.8)
mat('Grass', '#557A45', 'trawa__Grass', 0.97)
mat('Earth', '#5F5242', 'ziemia__Ground', 1.0)
mat('Rock', '#5C6168', 'skala__Rock', 0.95)
mat('Moss', '#3F6136', 'mech__Grass', 1.0)
mat('Cobble', '#7E7B76', 'bruk__Cobblestone', 0.95)
mat('Glow', '#FFB35C', 'okna__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Flame', '#FFB35C', 'swiatlo__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Ember', '#FF7A30', 'zar__Neon', 0.5, 0.0, '#FF7A30', 1.6)
mat('Core', '#FFD08A', 'ogien__Neon', 0.3, 0.0, '#FFD08A', 1.3)
mat('Brick', '#4E3229', 'cegla__Brick', 0.95)
mat('BrickD', '#3E2A24', 'cegla_ciemna__Brick', 0.97)
mat('HallP', '#CDBFA3', 'tynk_sala__Plaster', 0.95)
mat('HallP2', '#9E8A6C', 'tynk_sala_dol__Plaster', 0.96)
mat('HallGrime', '#5C4F40', 'tynk_sala_brud__Plaster', 0.98)
mat('Night', '#2B3A5E', 'szyby_noc__SmoothPlastic', 0.3, 0.0, '#2B3A5E', 0.5)
mat('DarkGlass', '#1E2433', 'szyby_ciemne__SmoothPlastic', 0.25)
# roof group (hidden in game while the player is inside)
for k, mesh in (('Roof', 'dach__Slate'), ('RoofStrip', 'dach_listwy__Slate'), ('Wood', 'dach_belki__Wood'),
                ('WoodD', 'dach_belki__Wood'), ('Plaster', 'dach_szczyt__Plaster'), ('Grime', 'dach_szczyt__Plaster'),
                ('FloorA', 'dach_strop__WoodPlanks'), ('FloorB', 'dach_strop__WoodPlanks'),
                ('Glow', 'dach_okna__Neon'), ('Night', 'dach_szyby_noc__SmoothPlastic'),
                ('Shutter', 'dach_okiennice__WoodPlanks'), ('DarkGlass', 'dach_szyby_ciemne__SmoothPlastic'),
                ('Metal', 'dach_metal__SmoothPlastic')):
    src = MATS[k]
    nk = 'R_' + k
    MATS[nk] = src
    MESH[nk] = mesh
    parts[nk] = []
    ROOFMAP[k] = nk


def link(bm, m, name='p'):
    if ROOF[0] and m not in ROOFMAP and not m.startswith('R_') and not MESH[m].startswith('dach'):
        nk = 'R_' + m      # any other material used in the hidden group gets its own dach_ mesh
        MATS[nk], MESH[nk], parts[nk] = MATS[m], 'dach_' + MESH[m], []
        ROOFMAP[m] = nk
    if ROOF[0] and m in ROOFMAP:
        m = ROOFMAP[m]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts[m].append(o)
    return o


_SEC = [('start', 0)]


def _tri_now():
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for v in parts.values() for o in v)


def _sec(name):
    _SEC.append((name, _tri_now()))


def xform(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*scale, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)


def cbox(size, c, m, rot=(0, 0, 0), bevel=0.0, drop=()):
    """Box of `size` centred at `c`; optional single-segment chamfer; drop = faces to delete ('-z', '+y', ...)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if drop:
        dead = []
        for f in bm.faces:
            n = f.normal
            for d in drop:
                ax = 'xyz'.index(d[1])
                if (n[ax] > 0.9 and d[0] == '+') or (n[ax] < -0.9 and d[0] == '-'):
                    dead.append(f)
        bmesh.ops.delete(bm, geom=list(set(dead)), context='FACES_ONLY')
    elif bevel > 0 and min(size) > bevel * 2.5:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5)
    xform(bm, c, rot)
    return link(bm, m)


def box(size, loc, m, rot=(0, 0, 0), bevel=0.0):
    """Box with its base centred at loc (no rotation offset)."""
    return cbox(size, (loc[0], loc[1], loc[2] + size[2] / 2), m, rot, bevel)


def bb(x0, x1, y0, y1, z0, z1, m, bevel=0.0, drop=()):
    """Axis-aligned box by extents."""
    return cbox((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=bevel, drop=drop)


def cyl(r, h, loc, m, segs=8, r2=None, rot=(0, 0, 0), caps=True, bottom=True):
    """Cylinder / cone of height h along local z, base at loc (r2 = top radius, 0 = point)."""
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=max(r2, 0.0001), depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    if caps and not bottom:   # stands on a surface: the base cap is never seen
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    xform(bm, loc, rot)
    return link(bm, m)


def ico(r, loc, m, sub=1, scale=(1, 1, 1), rot=None, jitter=0.0, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if jitter:
        rr = random.Random(seed)
        for v in bm.verts:
            v.co *= 1.0 + rr.uniform(-jitter, jitter)
    xform(bm, loc, rot if rot is not None else (0, 0, rnd.random() * 6), scale)
    return link(bm, m)


def torus(R, r, loc, m, seg=12, ring=4, rot=(0, 0, 0)):
    bm = bmesh.new()
    vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring + math.pi / 4
            d = R + r * math.cos(b)
            row.append(bm.verts.new((d * math.cos(a), d * math.sin(a), r * math.sin(b))))
        vs.append(row)
    for i in range(seg):
        for j in range(ring):
            bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % ring], vs[i][(j + 1) % ring]))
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


def quad(pts, m):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new(vs)
    return link(bm, m)


def seg_between(p0, p1, r, m, segs=5, r2=None, caps=True):
    d = Vector(p1) - Vector(p0)
    o = cyl(r, d.length, (0, 0, 0), m, segs=segs, r2=r2, caps=caps)
    o.matrix_world = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o


def beam3(p0, p1, w, h, m):
    """Square beam between two world points (w across, h vertical-ish)."""
    d = Vector(p1) - Vector(p0)
    c = (Vector(p0) + Vector(p1)) / 2
    yaw = math.atan2(d.y, d.x)
    pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
    return cbox((d.length, w, h), tuple(c), m, rot=(0, pitch, yaw))


# ---------------------------------------------------------------- building frame (local wall coordinates)
CX, CY = 0.0, 3.0          # hall centre
HX, HY = 14.0, 10.5        # half outer size of the ground floor
JX, JF = 14.8, 11.3        # jettied upper floor: half width, front distance
T = 1.0                    # wall thickness
Z1, Z2, Z3 = 10.0, 18.0, 0.0   # top of ground floor walls, top of upper walls, floor
PLINTH = 1.4
GAL_Y = 6.5                # gallery front edge (world y)
GAL_Z = 10.6               # gallery floor


def L(rot, u, v, z=0.0):
    c, s = math.cos(rot), math.sin(rot)
    return (CX + u * c - v * s, CY + u * s + v * c, z)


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
    """Intervals of [u0, u1] not covered by holes that overlap the height band [za, zb]."""
    cuts = sorted((a, b) for a, b, hz0, hz1 in holes if hz0 < zb - 1e-3 and hz1 > za + 1e-3)
    out, cur = [], u0
    for a, b in cuts:
        if a > cur + 0.05:
            out.append((cur, min(a, u1)))
        cur = max(cur, b)
    if u1 > cur + 0.05:
        out.append((cur, u1))
    return out


HALL_BANDS = ((-1.0, 1.1, 'HallGrime'), (1.1, 4.0, 'HallP2'), (4.0, 99.0, 'HallP'))


def wall(rot, d, u0, u1, z0, z1, holes, m='Plaster', bands=HALL_BANDS, skin=None):
    """Wall body in outer plaster; the inner face is a thin skin of hall plaster in horizontal bands."""
    cuts = sorted(set([u0, u1] + [x for a, b, _, _ in holes for x in (a, b) if u0 < x < u1]))

    def piece(ua, ub, za, zb):
        wbox(rot, ua, ub, -d, -d + T, za, zb, m, drop=('+y',))
        sa, sb = (max(ua, skin[0]), min(ub, skin[1])) if skin else (ua, ub)
        if sb - sa < 0.05:
            return
        for b0, b1, bm_ in bands:
            lo, hi = max(za, b0, 0.0), min(zb, b1)
            if hi > lo + 0.01:
                wbox(rot, sa, sb, -d + T - 0.01, -d + T + 0.04, lo, hi, bm_, drop=('-y',))

    for ua, ub in zip(cuts, cuts[1:]):
        mid = (ua + ub) / 2
        gaps = sorted((hz0, hz1) for a, b, hz0, hz1 in holes if a < mid < b)
        z = z0
        for g0, g1 in gaps:
            if g0 > z + 0.01:
                piece(ua, ub, z, g0)
            z = max(z, g1)
        if z1 > z + 0.01:
            piece(ua, ub, z, z1)


def framing(rot, d, u0, u1, z0, z1, holes, rails, step=3.4, bw=0.5, proud=0.22, braces=True, xunder=False,
            inner=False, corner=0.75, seed=0):
    """Timber frame on the outer face (or inner face) of a wall: posts, plates, rails and braces."""
    r = random.Random(seed)
    if inner:
        v0, v1 = -d + T - 0.02, -d + T + proud
    else:
        v0, v1 = -d - proud, -d + 0.02
    m = 'Wood'
    dw = ('-y',) if inner else ('+y',)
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
        if any(a - bw < mid < b + bw for a, b, _, _ in holes):
            continue
        n = max(1, math.ceil((q - p) / step))
        posts += [p + (q - p) * k / n for k in range(1, n)]
    posts.sort()
    for x in posts:
        w = corner if (abs(x - u0) < corner or abs(x - u1) < corner) else bw
        # posts may not cross a hole
        spans = [(z0, z1)]
        for a, b, hz0, hz1 in holes:
            if a < x < b:
                spans = [(s0, min(s1, hz0)) for s0, s1 in spans] + [(max(s0, hz1), s1) for s0, s1 in spans]
        for s0, s1 in spans:
            if s1 - s0 > 0.2:
                # post ends are buried in the sill / plate unless the post stops at a window opening
                pd = dw + (('-z',) if s0 == z0 else ()) + (('+z',) if s1 == z1 else ())
                wbox(rot, x - w / 2, x + w / 2, v0, v1 + (0.04 if w == corner else 0), s0, s1, m, drop=pd)
    # plates and rails
    levels = [(z0, z0 + bw)] + [(zr, zr + bw * 0.85) for zr in rails] + [(z1 - bw, z1)]
    for za, zb in levels:
        for a, b in free_spans(u0, u1, holes, za, zb):
            # rail ends butt into posts (only the wall corners show end grain)
            rd = dw + (('-x',) if a > u0 + 0.1 else ()) + (('+x',) if b < u1 - 0.1 else ())
            wbox(rot, a, b, v0 - 0.03, v1, za, zb, 'WoodD' if inner else m, drop=rd)
    if not braces:
        return
    zA = z0 + bw
    zB = rails[-1] if rails else z1 - bw
    for i, (p, q) in enumerate(zip(posts, posts[1:])):
        if q - p < 1.6:
            continue
        hole = [h for h in holes if h[0] < (p + q) / 2 < h[1]]
        side = 1 if (p + q) / 2 < (u0 + u1) / 2 else -1
        pl, ql = p + bw / 2, q - bw / 2
        if not hole:
            a, b = ((pl, zA), (ql, zB)) if side > 0 else ((pl, zB), (ql, zA))
            wbeam(rot, a, b, v0 + 0.02, v1 - 0.02, bw * 0.8, m, drop=dw + ('-x', '+x'))
            if xunder and rails and z1 - bw - (zB + bw) > 1.0:
                zc, zd = zB + bw * 0.85, z1 - bw
                a, b = ((pl, zd), (ql, zc)) if side > 0 else ((pl, zc), (ql, zd))
                wbeam(rot, a, b, v0 + 0.02, v1 - 0.02, bw * 0.7, m, drop=dw + ('-x', '+x'))
        elif xunder and rails:
            hz0 = hole[0][2]
            if hz0 - bw - zA > 0.8:
                zt = rails[0] if rails[0] < hz0 else hz0 - bw
                pm = (pl + ql) / 2     # v3: two braces leaning together (they crossed like an X)
                wbeam(rot, (pl, zA), (pm, zt), v0 + 0.02, v1 - 0.02, bw * 0.6, m, drop=dw + ('-x', '+x'))
                wbeam(rot, (pm, zt), (ql, zA), v0 + 0.01, v1 - 0.03, bw * 0.6, m, drop=dw + ('-x', '+x'))


def window(rot, d, u, zb, w, h, lit, shutters=True, flowers=False, inner_sill=True):
    """Glazing in a wall hole: warm (or dark) outer pane, cool night pane inside, two mullions, sill, shutters."""
    vo, vi = -d + 0.3, -d + 0.42
    a, b = u - w / 2, u + w / 2
    P0, P1, P2, P3 = (L(rot, a, vo, zb), L(rot, b, vo, zb), L(rot, b, vo, zb + h), L(rot, a, vo, zb + h))
    quad((P0, P1, P2, P3), 'Glow' if lit else 'DarkGlass')
    Q0, Q1, Q2, Q3 = (L(rot, a, vi, zb), L(rot, b, vi, zb), L(rot, b, vi, zb + h), L(rot, a, vi, zb + h))
    quad((Q3, Q2, Q1, Q0), 'Night')
    # bars (outside)
    for k in (-1, 1):
        um = u + k * w / 6
        wbox(rot, um - 0.08, um + 0.08, vo - 0.16, vo, zb, zb + h, 'WoodD', drop=('+y', '-z', '+z'))
    # sill
    wbox(rot, a - 0.35, b + 0.35, -d - 0.55, -d + 0.3, zb - 0.28, zb, 'Wood')
    if inner_sill:
        wbox(rot, a - 0.1, b + 0.1, -d + T - 0.05, -d + T + 0.3, zb - 0.22, zb, 'Furn')
    if shutters:
        sw = w / 2 + 0.05
        for sgn, edge in ((-1, a - 0.35), (1, b + 0.35)):
            s0, s1 = (edge - sw, edge) if sgn < 0 else (edge, edge + sw)
            wbox(rot, s0, s1, -d - 0.42, -d - 0.26, zb - 0.05, zb + h + 0.05, 'Shutter', drop=('+y',))
    if flowers:
        wbox(rot, a - 0.1, b + 0.1, -d - 1.1, -d - 0.4, zb - 0.95, zb - 0.28, 'Furn')
        for k in range(3):
            uu = a + 0.4 + k * (w - 0.8) / 2
            p = L(rot, uu, -d - 0.75, zb - 0.1)
            ico(0.38, p, 'Leaf', sub=0, scale=(1.2, 0.8, 0.8))
            ico(0.22, (p[0], p[1], p[2] + 0.22), 'FlowerR' if k % 2 == 0 else 'FlowerY', sub=0)


# window lists: (u, lit)
LOWER = dict(zb=3.2, h=4.2, w=2.6)
UPPER = dict(zb=12.0, h=3.6, w=2.4)
DOOR_W, DOOR_H = 3.6, 6.4
FIRE_Y0, FIRE_Y1, FIRE_H = -1.0, 4.0, 4.6     # fireplace opening in the east wall (world y)
walls_lower = {
    'front': dict(rot=0.0, d=HY, u=(-HX, HX), win=[(-10.8, True), (-6.5, True), (6.5, True), (10.8, False)]),
    'back': dict(rot=math.pi, d=HY, u=(-HX, HX), win=[(-1.0, True), (-10.0, False)]),
    'left': dict(rot=-math.pi / 2, d=HX, u=(-HY, HY), win=[(6.5, True), (-6.5, False)]),
    'right': dict(rot=math.pi / 2, d=HX, u=(-HY, HY), win=[(-7.5, True), (6.5, True)]),
}
walls_upper = {
    'front': dict(rot=0.0, d=JF, u=(-JX, JX), win=[(-10.5, True), (-4.5, False), (4.5, True), (10.5, True)]),
    'back': dict(rot=math.pi, d=HY, u=(-JX, JX), win=[(-8.0, True), (0.0, False), (8.0, True)]),
    'left': dict(rot=-math.pi / 2, d=JX, u=(-HY, JF), win=[(5.0, False), (-4.0, True)]),
    'right': dict(rot=math.pi / 2, d=JX, u=(-JF, HY), win=[(-8.5, True), (5.5, False)]),
}


def holes_for(k, spec, floor):
    out = []
    W = LOWER if floor == 0 else UPPER
    for u, lit in spec['win']:
        out.append((u - W['w'] / 2, u + W['w'] / 2, W['zb'], W['zb'] + W['h']))
    if floor == 0 and k == 'front':
        out.append((-DOOR_W / 2, DOOR_W / 2, -0.6, DOOR_H))
    if floor == 0 and k == 'right':   # fireplace opening (the firebox sits in the wall thickness)
        out.append((FIRE_Y0 - CY, FIRE_Y1 - CY, -0.6, FIRE_H))
    return out


def body_range(k, spec, floor):
    """u range of the wall body (front/back walls cover the corners, side walls sit between them)."""
    u0, u1 = spec['u']
    if k in ('front', 'back'):
        return u0, u1
    if floor == 0:
        return u0 + T, u1 - T
    # upper side walls: between the inner faces of the front (jettied) and back walls
    if k == 'right':
        return u0 + T, u1 - T
    return u0 + T, u1 - T


_sec('terrain')
# ---------------------------------------------------------------- terrain
def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


PLAT = -0.2          # terrace top
STAIR_X = 2.6        # half width of the front stairs
STAIR_N, STAIR_RUN = 10, 0.9
STAIR_Y0 = -14.0     # terrace front edge
YARD_Y = 17.5        # back retaining wall


def g(x, y):
    """Natural ground height."""
    n = 0.35 * math.sin(0.31 * x + 0.7) * math.cos(0.27 * y) + 0.22 * math.sin(0.53 * y + 0.4 * x + 1.3)
    if y < -14.0:
        base = -6.6 - 0.04 * (-14.0 - y)
        n *= 0.3 if y < -23 else 0.6
    elif y < 13.5:
        base = -6.6 + 7.0 * smooth((y + 14.0) / 27.5)
    else:
        if abs(x) < 18.0:
            base = 0.4 if y < YARD_Y else 4.6 + 0.14 * (y - YARD_Y)
            if y < YARD_Y:
                n *= 0.3
        else:
            base = 0.4 + 4.4 * smooth((y - 13.5) / 6.0) + 0.1 * max(0.0, y - 19.5)
    # rocky knoll east of the house
    base += 1.8 * math.exp(-(((x - 23) / 5.0) ** 2 + ((y + 6) / 6.0) ** 2))
    base += 0.03 * x
    return base + n


def in_house(x, y, pad=0.0):
    return -HX - pad < x < HX + pad and CY - HY - pad < y < CY + HY + pad


def in_plat(x, y):
    return (-18.0 < x < 14.0 and STAIR_Y0 < y < CY - HY) or (-18.0 < x < -HX and CY - HY <= y < CY + HY)


def in_stairs(x, y):
    return abs(x) < STAIR_X + 0.6 and STAIR_Y0 - STAIR_N * STAIR_RUN - 0.2 < y < STAIR_Y0 + 0.1


def ground_h(x, y):
    if in_house(x, y, -0.3):
        return -1.0
    if in_plat(x, y):
        return PLAT - 0.3
    if in_stairs(x, y):
        return -7.4
    return g(x, y)


GX = sorted(set([float(v) for v in range(-27, 28, 3)] + [-18.6, -17.4, -14.4, 13.6, 14.6, 17.4, 18.6,
                                                      -3.2, 3.2, -2.0, 2.0]))
GY = sorted(set([float(v) for v in range(-27, 26, 3)] + [-14.6, -13.4, -7.9, -7.1, 13.1, 13.9, 16.9, 18.1,
                                                      -23.2, -23.0]))
EARTH = lambda x, y: ((abs(x) < 4.2 and -26.0 < y < -22.8) or (-18 < x < 18 and 13.6 < y < 17.0)
                      or (x > 14.4 and -3.0 < y < 6.0 and x < 19.5))
bm_g, bm_e = bmesh.new(), bmesh.new()
for i in range(len(GX) - 1):
    for j in range(len(GY) - 1):
        x0, x1, y0, y1 = GX[i], GX[i + 1], GY[j], GY[j + 1]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if in_house(cx, cy, -0.6):
            continue
        if in_plat(cx, cy) and not (abs(cx + 18) < 1.0 or abs(cy - STAIR_Y0) < 1.0 or abs(cx - 14) < 1.0):
            continue
        tgt = bm_e if EARTH(cx, cy) else bm_g
        vs = [tgt.verts.new((x, y, ground_h(x, y))) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        tgt.faces.new(vs)
link(bm_g, 'Grass')
link(bm_e, 'Earth')


_sec('stone walls (plinth, retaining walls)')
# ---------------------------------------------------------------- stone walls (plinth, retaining walls)
def stone_run(p0, p1, out, zlo, ztop, thick=1.2, seed=0, piece=3.6, row=1.4, cap=True, inset=0.0):
    """Stepped stone wall from p0 to p1 (world xy); `out` = unit outward normal (xy); zlo(x, y) = bottom height
    at that point; core in mortar colour plus proud courses of blocks on the outer face; capstones on top."""
    r = random.Random(seed)
    p0, p1, out = Vector((*p0, 0)), Vector((*p1, 0)), Vector((*out, 0))
    dvec = p1 - p0
    Ln = dvec.length
    dirv = dvec / Ln
    yaw = math.atan2(dirv.y, dirv.x)
    back = '+y' if (out.x * -dirv.y + out.y * dirv.x) < 0 else '-y'
    n = max(1, round(Ln / piece))
    pw = Ln / n
    for k in range(n):
        c = p0 + dirv * (pw * (k + 0.5))
        top = ztop(c.x, c.y) if callable(ztop) else ztop
        lo = min(zlo(c.x + out.x * 0.9, c.y + out.y * 0.9), top - 0.4) - 0.4
        cc = c - out * (thick / 2 - inset)
        cbox((pw + 0.02, thick, top - lo), (cc.x, cc.y, (top + lo) / 2), 'Mortar', rot=(0, 0, yaw),
             drop=('-z', back, '+z') if cap else ('-z', back))
        rows = max(1, round((top - lo - 0.1) / row))
        rh = (top - lo) / rows
        for ri in range(rows):
            z = lo + ri * rh
            splits = [0.0, 1.0] if (ri + k) % 3 != 0 else [0.0, r.uniform(0.35, 0.65), 1.0]
            for a, b in zip(splits, splits[1:]):
                L0 = (a - 0.5) * pw
                L1 = (b - 0.5) * pw
                mid = c + dirv * ((L0 + L1) / 2) + out * (inset + r.uniform(0.04, 0.12))
                mm = ('StoneM', 'StoneM', 'StoneD', 'StoneL')[r.randrange(4)]
                if ri == 0 and lo < top - 2.5:
                    mm = 'StoneD'
                cbox((L1 - L0 - 0.14, 0.3, rh - 0.13), (mid.x, mid.y, z + rh / 2), mm, rot=(0, 0, yaw),
                     drop=('-z', back, '-x', '+x') if ri < rows - 1 else ('-z', back))
        if cap:
            cc = c - out * (thick / 2 - inset - 0.1)
            cbox((pw - 0.06, thick + 0.35, 0.32), (cc.x, cc.y, top + 0.16), 'StoneL', rot=(0, 0, yaw), drop=('-z',))


# terrace retaining walls (stepped tops follow the terrain)
PAR = PLAT + 0.9
stone_run((-18.0, STAIR_Y0), (-STAIR_X - 0.6, STAIR_Y0), (0, -1), g, PAR, seed=1)
stone_run((STAIR_X + 0.6, STAIR_Y0), (14.0, STAIR_Y0), (0, -1), g, PAR, seed=2)
stone_run((-18.0, CY + HY), (-18.0, STAIR_Y0), (-1, 0), g,
          lambda x, y: max(PAR, g(x - 1.0, y) + 0.5) if y < CY + HY - 6 else max(PLAT + 0.5, g(x - 1.0, y) + 0.4),
          seed=3, piece=3.0)
stone_run((14.0, STAIR_Y0), (14.0, CY - HY), (1, 0), g, PAR, seed=4)
# back yard: wall holding the hill behind the house, with side returns
stone_run((-18.0, YARD_Y), (18.0, YARD_Y), (0, -1), lambda x, y: 0.4, lambda x, y: g(x, y + 1.2) + 0.5, seed=5,
          piece=3.0)
stone_run((-18.0, YARD_Y), (-18.0, CY + HY), (1, 0), lambda x, y: 0.4, lambda x, y: g(x - 1.2, y) + 0.4, seed=6,
          cap=True)
stone_run((18.0, CY + HY), (18.0, YARD_Y), (-1, 0), lambda x, y: 0.4, lambda x, y: g(x + 1.2, y) + 0.4, seed=7)

# terrace paving and floor slab
bb(-18.0, 14.0, STAIR_Y0, CY - HY, PLAT - 0.5, PLAT, 'Cobble', drop=('-z',))
bb(-18.0, -HX, CY - HY, CY + HY, PLAT - 0.5, PLAT, 'Cobble', drop=('-z',))
for k in range(5):  # flagstone path to the door
    y = STAIR_Y0 + 0.65 + k * 1.3
    bb(-1.9 + rnd.uniform(-0.1, 0.1), 1.9 + rnd.uniform(-0.1, 0.1), y, y + 1.15, PLAT - 0.1, PLAT + 0.06,
       ('StoneL', 'StoneM')[k % 2], drop=('-z',))

# building plinth (outer stone base, height follows the outside ground)
outside = lambda x, y: PLAT if in_plat(x, y) else g(x, y)
stone_run((-HX - 0.1, CY - HY), (HX + 0.1, CY - HY), (0, -1), outside, PLINTH, thick=1.5, seed=11, inset=0.35,
          cap=False)
stone_run((HX, CY - HY), (HX, CY + HY), (1, 0), outside, PLINTH, thick=1.5, seed=12, inset=0.35, cap=False)
stone_run((HX + 0.1, CY + HY), (-HX - 0.1, CY + HY), (0, 1), outside, PLINTH, thick=1.5, seed=13, inset=0.35,
          cap=False)
stone_run((-HX, CY + HY), (-HX, CY - HY), (-1, 0), outside, PLINTH, thick=1.5, seed=14, inset=0.35, cap=False)
# timber sill beam on the plinth
for (x0, x1, y0, y1) in ((-HX - 0.3, HX + 0.3, CY - HY - 0.3, CY - HY + 0.4), (-HX - 0.3, HX + 0.3, CY + HY - 0.4, CY + HY + 0.3),
                         (-HX - 0.3, -HX + 0.4, CY - HY, CY + HY), (HX - 0.4, HX + 0.3, CY - HY, CY + HY)):
    bb(x0, x1, y0, y1, PLINTH, PLINTH + 0.45, 'WoodD')

# front stairs down to the street, with stone cheeks and lantern posts
for k in range(1, STAIR_N + 1):
    top = PLAT - k * (PLAT - g(0, STAIR_Y0 - STAIR_N * STAIR_RUN)) / STAIR_N
    y1 = STAIR_Y0 - (k - 1) * STAIR_RUN
    y0 = y1 - STAIR_RUN - 0.1
    bb(-STAIR_X + rnd.uniform(-0.05, 0.05), STAIR_X, y0, y1, -7.6, top, 'StoneL' if k % 2 else 'StoneM',
       drop=('-z',))
    for sx in (-1, 1):
        cx = sx * (STAIR_X + 0.5)
        bb(cx - 0.55, cx + 0.55, y0, y1 + 0.05, -7.6, top + 0.85, 'StoneM' if k % 3 else 'StoneD', drop=('-z',))
STAIR_BOT = STAIR_Y0 - STAIR_N * STAIR_RUN


_sec('walls, timber frame, windows')
# ---------------------------------------------------------------- walls, timber frame, windows
lantern_spots = []
for floor, walls in ((0, walls_lower), (1, walls_upper)):
    # v2: everything above the ground-floor ceiling (upper walls, their frame and windows) is in the hidden group,
    # so the game camera at ~35 deg sees the whole hall once the player walks in
    ROOF[0] = floor == 1
    for k, s in walls.items():
        holes = holes_for(k, s, floor)
        b0, b1 = body_range(k, s, floor)
        z0, z1 = (Z3 - 0.6, Z1) if floor == 0 else (Z1, Z2)
        sk = (b0 + T, b1 - T) if k in ('front', 'back') else None
        wall(s['rot'], s['d'], b0, b1, z0, z1, holes, bands=HALL_BANDS if floor == 0 else ((-1.0, 99.0, 'HallP'),),
             skin=sk)
        if floor == 0:   # chair rail on the band edge
            ra, rb = sk if sk else (b0, b1)
            for a, b in free_spans(ra, rb, holes, 3.9, 4.2):
                wbox(s['rot'], a, b, -s['d'] + T, -s['d'] + T + 0.16, 3.9, 4.15, 'WoodD', drop=('-y',))
        fz0 = PLINTH + 0.45 if floor == 0 else Z1 - 0.2
        W = LOWER if floor == 0 else UPPER
        rails = [W['zb'] - 0.42, W['zb'] + W['h']]
        # the back (uphill yard) side is seen least: wider post spacing
        framing(s['rot'], s['d'], s['u'][0], s['u'][1], fz0, z1, holes, rails, step=5.4 if k == 'back' else 3.9,
                xunder=(k == 'front'), seed=sum(map(ord, k)) % 97 + floor)
        # inside: posts and a wall plate (not on the gable sides of the upper floor behind the gallery)
        ib0, ib1 = b0 + (T if k in ('front', 'back') else 0), b1 - (T if k in ('front', 'back') else 0)
        framing(s['rot'], s['d'], ib0, ib1, z0 + 0.6, z1, holes, [], step=7.0, bw=0.55, proud=0.25,
                braces=False, inner=True, corner=0.6, seed=7)
        for u, lit in s['win']:
            window(s['rot'], s['d'], u, W['zb'], W['w'], W['h'], lit,
                   shutters=(k != 'back'), flowers=(floor == 1 and k == 'front' and lit), inner_sill=(floor == 0))
ROOF[0] = False

# fireplace opening (east wall, interior side) is cut from the right wall below
# jetty: projecting joist ends under the upper floor (front and sides), plus a bressummer
for i in range(12):
    x = -13.0 + i * 26.0 / 11
    bb(x - 0.3, x + 0.3, CY - JF - 0.25, CY - HY + 0.2, Z1 - 0.95, Z1 - 0.25, 'WoodD', drop=('+z', '+y'))
for sx in (-1, 1):
    for i in range(9):
        y = CY - HY + 0.8 + i * (2 * HY - 1.6) / 8
        if sx > 0 and -2.4 < y < 5.4:
            continue
        x0, x1 = (HX - 0.2, JX + 0.25) if sx > 0 else (-JX - 0.25, -HX + 0.2)
        bb(x0, x1, y - 0.3, y + 0.3, Z1 - 0.95, Z1 - 0.25, 'WoodD', drop=('+z',))
bb(-JX - 0.25, JX + 0.25, CY - JF - 0.3, CY - JF + 0.6, Z1 - 0.3, Z1 + 0.35, 'Wood')
bb(-JX - 0.3, -JX + 0.6, CY - JF, CY + HY, Z1 - 0.3, Z1 + 0.35, 'Wood')
bb(JX - 0.6, JX + 0.3, CY - JF, CY + HY, Z1 - 0.3, Z1 + 0.35, 'Wood')
# grime: weathered plaster patches low on the outer walls and soot round the chimney
for (rot, d, u0, u1) in ((0.0, HY, -13.0, -8.0), (0.0, HY, 8.2, 12.5), (math.pi / 2, HX, 6.5, 9.5),
                         (-math.pi / 2, HX, 2.0, 5.5), (math.pi, HY, 3.0, 8.0), (math.pi / 2, JX, -10.5, -7.0)):
    z0 = PLINTH + 0.45 if d != JX else Z1 + 0.2
    ROOF[0] = d == JX
    wbox(rot, u0, u1, -d - 0.04, -d + 0.1, z0, z0 + rnd.uniform(1.0, 1.8), 'Grime')
    ROOF[0] = False

_sec('front door: frame, open leaves, porch roof')
# ---------------------------------------------------------------- front door: frame, open leaves, porch roof
DY = CY - HY   # front wall outer face (world y)
bb(-DOOR_W / 2 - 0.7, -DOOR_W / 2, DY - 0.35, DY + T + 0.15, PLAT, DOOR_H + 0.1, 'Wood', bevel=0.08)
bb(DOOR_W / 2, DOOR_W / 2 + 0.7, DY - 0.35, DY + T + 0.15, PLAT, DOOR_H + 0.1, 'Wood', bevel=0.08)
bb(-DOOR_W / 2 - 1.0, DOOR_W / 2 + 1.0, DY - 0.45, DY + T + 0.15, DOOR_H, DOOR_H + 0.9, 'Wood', bevel=0.1)
bb(-DOOR_W / 2 - 0.4, DOOR_W / 2 + 0.4, DY - 0.5, DY + T + 0.2, PLAT - 0.05, 0.05, 'StoneL')
for sx in (-1, 1):  # door leaves swung inward (90 deg), planks with iron straps and a ring
    hx = sx * (DOOR_W / 2 - 0.1)
    bb(hx - 0.1 * sx - 0.08, hx - 0.1 * sx + 0.08 if sx < 0 else hx + 0.08, DY + T, DY + T + 1.75, 0.05, DOOR_H - 0.1,
       'Door')
    for zz in (1.2, 5.0):
        bb(hx - 0.2, hx + 0.2, DY + T + 0.05, DY + T + 1.6, zz, zz + 0.22, 'Metal')
    torus(0.22, 0.04, (hx - sx * 0.2, DY + T + 1.35, 3.0), 'Metal', seg=8, ring=3, rot=(0, math.pi / 2, 0))
# porch: two curved brackets and a small shed roof, with the stone dragon above on the sign bracket
for sx in (-1, 1):
    x = sx * (DOOR_W / 2 + 0.35)
    beam3((x, DY - 0.1, 6.4), (x, DY - 1.9, 8.2), 0.35, 0.35, 'Wood')
    beam3((x, DY - 0.1, 8.6), (x, DY - 1.9, 8.2), 0.3, 0.3, 'Wood')
pr_ang = math.atan2(1.0, 2.4)
cbox((DOOR_W + 2.8, 2.7, 0.3), (0, DY - 1.15, 8.75), 'Roof', rot=(pr_ang, 0, 0))
for i in range(3):
    cbox((DOOR_W + 2.85, 0.14, 0.1), (0, DY - 0.5 - i * 0.65, 8.9 + 0.27 - i * 0.27), 'RoofStrip', rot=(pr_ang, 0, 0))
cbox((DOOR_W + 3.0, 0.3, 0.45), (0, DY - 2.45, 8.15), 'Wood')
# door lanterns (wall brackets)


def wall_lantern(x, y, z, out=(0, -1), s=1.0):
    ox, oy = out
    beam3((x, y, z + 1.0 * s), (x + ox * 1.0 * s, y + oy * 1.0 * s, z + 1.0 * s), 0.12 * s, 0.12 * s, 'Metal')
    lx, ly = x + ox * 0.95 * s, y + oy * 0.95 * s
    cbox((0.62 * s, 0.62 * s, 0.12 * s), (lx, ly, z + 0.85 * s), 'Metal')
    cbox((0.46 * s, 0.46 * s, 0.75 * s), (lx, ly, z + 0.4 * s), 'Flame')
    cbox((0.6 * s, 0.6 * s, 0.1 * s), (lx, ly, z), 'Metal')
    cyl(0.42 * s, 0.35 * s, (lx, ly, z + 0.9 * s), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    lantern_spots.append((lx, ly, z + 0.4 * s))


wall_lantern(-DOOR_W / 2 - 1.3, DY - 0.25, 5.0)
wall_lantern(DOOR_W / 2 + 1.3, DY - 0.25, 5.0)

_sec('sign: forged bracket, hanging board, stone dragon')
# ---------------------------------------------------------------- sign: forged bracket, hanging board, stone dragon


def dragon(x, y, z, s, yaw, m='StoneM', m2='StoneD', eyes=True):
    """Crouching stone dragon facing +x in its local frame (before yaw), base at z."""
    c, sn = math.cos(yaw), math.sin(yaw)
    W = lambda lx, ly, lz: (x + lx * c - ly * sn, y + lx * sn + ly * c, z + lz)
    ico(1.0 * s, W(0, 0, 0.75 * s), m, sub=1, scale=(1.35, 0.75, 0.62), rot=(0, 0, yaw), jitter=0.06, seed=3)
    seg_between(W(0.9 * s, 0, 0.95 * s), W(1.7 * s, 0, 1.9 * s), 0.38 * s, m, segs=6, r2=0.26 * s)
    cbox((0.95 * s, 0.6 * s, 0.55 * s), W(1.95 * s, 0, 2.05 * s), m, rot=(0, -0.25, yaw))
    seg_between(W(2.3 * s, 0, 2.0 * s), W(3.0 * s, 0, 1.75 * s), 0.25 * s, m, segs=4, r2=0.12 * s)
    for side in (-1, 1):
        seg_between(W(1.7 * s, side * 0.2 * s, 2.3 * s), W(1.2 * s, side * 0.35 * s, 3.0 * s), 0.1 * s, m2, segs=4,
                    r2=0.0)
        # folded wing
        prism([(-0.9, 0.0), (0.7, 0.2), (0.2, 1.5), (-1.4, 1.1)], 0.14 * s, W(-0.1 * s, side * 0.62 * s, 1.0 * s), m2,
              rot=(side * 0.45, 0, yaw)) if s > 0 else None
        for lx in (0.75, -0.7):
            cbox((0.35 * s, 0.32 * s, 0.6 * s), W(lx * s, side * 0.5 * s, 0.3 * s), m, rot=(0, 0, yaw))
        if eyes:
            cbox((0.12 * s, 0.06 * s, 0.08 * s), W(2.25 * s, side * 0.3 * s, 2.15 * s), 'Flame', rot=(0, 0, yaw))
    pts = [W(-1.1 * s, 0, 0.6 * s), W(-2.0 * s, 0.5 * s, 0.35 * s), W(-2.8 * s, 0.2 * s, 0.25 * s),
           W(-3.4 * s, -0.4 * s, 0.5 * s)]
    for i in range(3):
        seg_between(pts[i], pts[i + 1], (0.32 - i * 0.09) * s, m, segs=5, r2=(0.23 - i * 0.08) * s)
    for i in range(4):  # spine ridge
        cyl(0.14 * s, 0.35 * s, W((0.6 - i * 0.55) * s, 0, (1.3 - abs(i - 1) * 0.08) * s), m2, segs=3, r2=0.0)


# v2: the tavern sign is ~3x bigger (3 x 2 studs) and hangs from a long forged arm over the front stairs, so the
# street reads "tavern" from 30-40 studs; a warm lantern hangs at the arm tip, the stone dragon crouches on the post
SPX, SPY = -STAIR_X - 1.9, STAIR_Y0 + 0.35          # post on the terrace parapet, west of the stairs
SAZ = 10.2                                          # arm height
SGX = -0.2                                          # sign centre x (over the stairs)
bb(SPX - 0.75, SPX + 0.75, SPY - 0.75, SPY + 0.75, PAR + 0.3, PAR + 1.3, 'StoneD', bevel=0.08)
bb(SPX - 0.32, SPX + 0.32, SPY - 0.32, SPY + 0.32, PAR + 1.3, SAZ + 0.9, 'Wood', bevel=0.06)
bb(SPX - 0.45, SPX + 0.45, SPY - 0.45, SPY + 0.45, SAZ + 0.9, SAZ + 1.2, 'WoodD')
beam3((SPX + 0.3, SPY, SAZ), (SGX + 2.6, SPY, SAZ), 0.24, 0.3, 'Metal')                  # arm
beam3((SPX + 0.3, SPY, SAZ - 2.6), (SPX + 3.4, SPY, SAZ - 0.1), 0.16, 0.16, 'Metal')     # strut
for i in range(3):   # scroll ring and curls under the arm
    torus(0.5 - i * 0.12, 0.05, (SPX + 1.6 + i * 0.9, SPY, SAZ - 0.65 + i * 0.12), 'Metal', seg=8, ring=3,
          rot=(math.pi / 2, 0, 0))
cyl(0.16, 0.35, (SGX + 2.6, SPY, SAZ - 0.17), 'Metal', segs=6)
SW, SH = 3.2, 2.1
SZ1 = SAZ - 0.75                    # top of the board
for sx in (-1, 1):
    seg_between((SGX + sx * (SW / 2 - 0.3), SPY, SAZ - 0.1), (SGX + sx * (SW / 2 - 0.3), SPY, SZ1 + 0.05), 0.05,
                'Metal', segs=3, caps=False)
bb(SGX - SW / 2, SGX + SW / 2, SPY - 0.12, SPY + 0.12, SZ1 - SH, SZ1, 'Paper')                   # painted board
for (x0, x1, z0, z1) in ((-SW / 2 - 0.12, SW / 2 + 0.12, -0.14, 0.0), (-SW / 2 - 0.12, SW / 2 + 0.12, -SH, -SH + 0.14),
                         (-SW / 2 - 0.12, -SW / 2 + 0.02, -SH, 0.0), (SW / 2 - 0.02, SW / 2 + 0.12, -SH, 0.0)):
    bb(SGX + x0, SGX + x1, SPY - 0.18, SPY + 0.18, SZ1 + z0, SZ1 + z1 + (0.12 if z0 > -0.2 else 0), 'Wood')
for fy in (-1, 1):   # gold dragon and tankard on both faces
    yy = SPY + fy * 0.15
    prism([(-1.1, 0.0), (-0.4, 0.5), (0.4, 0.45), (0.9, 1.1), (1.15, 0.9), (0.8, 0.2), (0.2, -0.2), (-0.7, -0.25)],
          0.06, (SGX - 0.6, yy, SZ1 - 1.35), 'Cloth', rot=(0, 0, 0))
    bb(SGX + 0.65, SGX + 1.2, yy - 0.03, yy + 0.03, SZ1 - 1.75, SZ1 - 0.75, 'Gold')                 # tankard body
    bb(SGX + 0.58, SGX + 1.27, yy - 0.035, yy + 0.035, SZ1 - 0.8, SZ1 - 0.55, 'Wax')                # foam
    torus(0.22, 0.05, (SGX + 1.35, yy, SZ1 - 1.25), 'Gold', seg=6, ring=3, rot=(math.pi / 2, 0, 0))
    bb(SGX - SW / 2 + 0.3, SGX + SW / 2 - 0.3, yy - 0.03, yy + 0.03, SZ1 - SH + 0.28, SZ1 - SH + 0.36, 'Cloth')
# lantern at the arm tip (game light 7)
SLX = SGX + 2.45
seg_between((SLX, SPY, SAZ - 0.1), (SLX, SPY, SAZ - 0.7), 0.05, 'Metal', segs=3, caps=False)
cyl(0.5, 0.4, (SLX, SPY, SAZ - 1.1), 'Metal', segs=4, r2=0.05, rot=(0, 0, math.pi / 4))
cbox((0.62, 0.62, 0.1), (SLX, SPY, SAZ - 1.15), 'Metal')
cbox((0.48, 0.48, 0.85), (SLX, SPY, SAZ - 1.62), 'Flame')
for sx in (-1, 1):
    for sy in (-1, 1):
        bb(SLX + sx * 0.27 - 0.04, SLX + sx * 0.27 + 0.04, SPY + sy * 0.27 - 0.04, SPY + sy * 0.27 + 0.04,
           SAZ - 2.1, SAZ - 1.15, 'Metal')
cbox((0.62, 0.62, 0.1), (SLX, SPY, SAZ - 2.1), 'Metal')
SIGN_LIGHT = (SLX, SPY - 0.8, SAZ - 1.7)
lantern_spots.append(SIGN_LIGHT)
dragon(SPX, SPY - 0.1, SAZ + 1.2, 0.62, -math.pi / 2)

_sec('chimney (east gable) with the fireplace inside')
# ---------------------------------------------------------------- chimney (east gable) with the fireplace inside
CH_Y0, CH_Y1 = -2.0, 5.0
CH_X0, CH_X1 = HX, HX + 3.8


def chimney_courses(x0, x1, y0, y1, z0, z1, seed, row=1.3):
    r = random.Random(seed)
    bb(x0, x1, y0, y1, z0, z1, 'StoneM', drop=('-z',))
    rows = max(1, round((z1 - z0) / row))
    rh = (z1 - z0) / rows
    for ri in range(rows):
        z = z0 + ri * rh
        if ri % 2 == 1:
            # quoins on the outer corners, long/short alternate
            continue
        # v2: narrow quoins (~0.6), long/short alternate, barely proud, so the stack reads as a chimney, not a tower
        ql, qw = (0.6, 0.45) if (ri // 2) % 2 == 0 else (0.45, 0.6)
        for yy, sgn in ((y0, -1), (y1, 1)):
            bb(x1 - ql, x1 + 0.06, yy - (0.06 if sgn < 0 else 0) + (0 if sgn < 0 else -qw),
               yy + (qw if sgn < 0 else 0.06), z + 0.06, z + rh - 0.06, 'StoneL')
        # a few proud blocks on the east face
        y = y0 + 0.7 + r.uniform(0, 0.8)
        while y < y1 - 1.3:
            Ln = r.uniform(1.0, 2.2)
            if y + Ln > y1 - 0.7:
                break
            bb(x1 - 0.1, x1 + 0.08, y, y + Ln, z + 0.08, z + rh - 0.08, ('StoneD', 'StoneM', 'StoneL')[r.randrange(3)],
               drop=('-x',))
            y += Ln + r.uniform(0.6, 1.6)


chimney_courses(CH_X0, CH_X1, CH_Y0, CH_Y1, g(CH_X1, (CH_Y0 + CH_Y1) / 2) - 0.5, Z1, 21)
# shoulders (weathering slopes) and the stack
cbox((CH_X1 - CH_X0, CH_Y1 - CH_Y0, 1.0), ((CH_X0 + CH_X1) / 2 + 0.3, (CH_Y0 + CH_Y1) / 2, Z1 + 0.3), 'StoneL',
     rot=(0, 0.3, 0))
# v2: the breast steps in twice; the top stack is slimmer and stands ~5 studs clear above the ridge
RIDGE_Z = Z2 + (JF + HY) / 2 * math.tan(math.radians(50))
RYC_ = CY + (HY - JF) / 2
chimney_courses(JX, JX + 2.4, RYC_ - 1.6, RYC_ + 1.6, Z1 + 0.4, RIDGE_Z + 5.0, 23, row=1.5)
bb(JX, JX + 2.6, RYC_ - 1.8, RYC_ + 1.8, Z2 - 0.3, Z2 + 0.2, 'StoneD')          # string course at the eaves
bb(JX - 0.25, JX + 2.65, RYC_ - 1.85, RYC_ + 1.85, RIDGE_Z + 5.0, RIDGE_Z + 5.6, 'StoneL', bevel=0.08)
bb(JX - 0.04, JX + 2.44, RYC_ - 1.64, RYC_ + 1.64, RIDGE_Z + 3.2, RIDGE_Z + 5.0, 'Soot', drop=('-z',))
for yy in (RYC_ - 0.75, RYC_ + 0.75):
    cyl(0.42, 1.2, (JX + 1.2, yy, RIDGE_Z + 5.6), 'StoneD', segs=6, caps=False)
# interior fireplace (v2): dark brick surround with proud brick courses, sooty firebox, ember bed #FF7A30
FX = HX - T       # inner face of the east wall


def brick_face(x, y0, y1, z0, z1, seed, rowh=0.42, blen=0.95):
    """Proud brick courses on a face looking -x (at x), running bond, two brick tones."""
    r = random.Random(seed)
    rows = max(1, round((z1 - z0) / rowh))
    rh = (z1 - z0) / rows
    for ri in range(rows):
        z = z0 + ri * rh
        y = y0 - (blen / 2 if ri % 2 else 0.0)
        while y < y1 - 0.05:
            a, b = max(y, y0), min(y + blen, y1)
            if b - a > 0.2:
                bb(x - 0.07, x, a + 0.04, b - 0.04, z + 0.04, z + rh - 0.04,
                   ('Brick', 'Brick', 'BrickD')[r.randrange(3)], drop=('+x',))
            y += blen


bb(FX - 2.4, FX + 0.4, FIRE_Y0 - 2.0, FIRE_Y1 + 2.0, 0.0, 0.3, 'StoneD', bevel=0.06)
for yy in (FIRE_Y0 - 1.3, FIRE_Y1 + 0.2):
    bb(FX - 1.3, FX, yy, yy + 1.1, 0.3, 4.4, 'BrickD')
    brick_face(FX - 1.3, yy, yy + 1.1, 0.3, 4.4, int(yy * 10) + 90)
    bb(FX - 1.45, FX, yy - 0.1, yy + 1.2, 0.3, 0.7, 'StoneD', bevel=0.06)
bb(FX - 1.3, FX, FIRE_Y0 - 1.3, FIRE_Y1 + 1.3, 4.4, 5.0, 'BrickD')          # lintel
brick_face(FX - 1.3, FIRE_Y0 - 1.3, FIRE_Y1 + 1.3, 4.4, 5.0, 93, rowh=0.6, blen=0.7)
bb(FX - 1.7, FX, FIRE_Y0 - 1.7, FIRE_Y1 + 1.7, 5.0, 5.7, 'Wood', bevel=0.1)
bb(FX - 1.0, FX, FIRE_Y0 - 1.0, FIRE_Y1 + 1.0, 5.7, Z1 - 0.6, 'BrickD')
brick_face(FX - 1.0, FIRE_Y0 - 1.0, FIRE_Y1 + 1.0, 5.7, Z1 - 0.6, 94)
bb(FX + 0.95, FX + 1.1, FIRE_Y0, FIRE_Y1, 0.3, 4.4, 'Soot')         # back of the firebox
bb(FX + 0.0, FX + 1.0, FIRE_Y0 - 0.02, FIRE_Y0 + 0.08, 0.3, 4.4, 'Soot')
bb(FX + 0.0, FX + 1.0, FIRE_Y1 - 0.08, FIRE_Y1 + 0.02, 0.3, 4.4, 'Soot')
bb(FX + 0.0, FX + 1.0, FIRE_Y0, FIRE_Y1, 4.3, 4.4, 'Soot')
bb(FX - 1.32, FX - 1.28, FIRE_Y0 - 1.3, FIRE_Y1 + 1.3, 3.4, 4.4, 'Soot')   # soot stain over the opening
# fire: logs on an ember bed, orange flames, a small pale-gold core (never white)
FC = (FX + 0.35, (FIRE_Y0 + FIRE_Y1) / 2)
for i, (dy, a) in enumerate(((-0.9, 0.25), (0.9, -0.2), (0.0, 0.05))):
    cyl(0.28, 3.2, (FC[0] + 0.1, FC[1] - 1.6 + dy * 0.1, 0.55 + i * 0.25), 'WoodD', segs=6, rot=(-math.pi / 2, 0, a))
bb(FC[0] - 0.7, FC[0] + 0.6, FC[1] - 1.8, FC[1] + 1.8, 0.3, 0.48, 'Ember')
for i, (dy, h, r_) in enumerate(((-1.0, 1.5, 0.42), (-0.3, 2.2, 0.5), (0.45, 1.9, 0.46), (1.1, 1.2, 0.38))):
    cyl(r_, h, (FC[0] - 0.05, FC[1] + dy, 0.6), 'Ember' if i % 2 == 0 else 'Flame', segs=5, r2=0.0)
cyl(0.32, 0.9, (FC[0] - 0.05, FC[1] + 0.1, 0.6), 'Core', segs=5, r2=0.0)
for k in range(5):   # firewood pile next to the hearth
    cyl(0.26, 1.8, (FX - 0.6 - (k % 3) * 0.55, FIRE_Y1 + 2.2, 0.3 + (k // 3) * 0.48 + 0.26), 'Furn', segs=6,
        rot=(0, math.pi / 2, math.pi / 2 * 0 + 1.57))
for i, a in enumerate((-0.15, 0.0, 0.15)):   # fire irons
    beam3((FX - 1.6, FIRE_Y0 - 1.6 + i * 0.25, 0.3), (FX - 1.9 + a, FIRE_Y0 - 1.65 + i * 0.25, 3.0), 0.1, 0.1, 'Metal')

# trophy: stone dragon head on an oak shield above the mantel
TZ = 7.4
cyl(1.5, 0.3, (FX - 1.0, FC[1], TZ), 'Furn', segs=8, rot=(0, -math.pi / 2, 0))
torus(1.5, 0.12, (FX - 1.32, FC[1], TZ), 'Gold', seg=8, ring=3, rot=(0, math.pi / 2, 0))
prism([(0.0, -0.6), (1.6, -0.5), (2.4, -0.35), (2.5, 0.0), (1.4, 0.45), (0.0, 0.7)], 1.3,
      (FX - 1.3, FC[1], TZ), 'StoneM', rot=(0, 0, math.pi))
prism([(0.2, -0.8), (2.2, -0.7), (2.0, -0.45), (0.2, -0.35)], 0.95, (FX - 1.3, FC[1], TZ - 0.15), 'StoneD',
      rot=(0, 0, math.pi))
for side in (-1, 1):
    seg_between((FX - 1.6, FC[1] + side * 0.45, TZ + 0.5), (FX - 1.0, FC[1] + side * 1.15, TZ + 1.7), 0.18, 'StoneL',
                segs=4, r2=0.06)
    seg_between((FX - 1.0, FC[1] + side * 1.15, TZ + 1.7), (FX - 0.8, FC[1] + side * 1.0, TZ + 2.4), 0.07, 'StoneL',
                segs=4, r2=0.0)
    cbox((0.14, 0.18, 0.12), (FX - 2.75, FC[1] + side * 0.42, TZ + 0.28), 'Flame')
    cyl(0.07, 0.4, (FX - 3.55, FC[1] + side * 0.35, TZ - 0.42), 'StoneL', segs=3, r2=0.0, rot=(math.pi, 0, 0))

_sec('interior: floor, tie beams, gallery, stairs')
# ---------------------------------------------------------------- interior: floor, tie beams, gallery, stairs
IX0, IX1, IY0, IY1 = -HX + T, HX - T, CY - HY + T, CY + HY - T
nb = 20
for i in range(nb):
    x0 = IX0 + i * (IX1 - IX0) / nb
    bb(x0, x0 + (IX1 - IX0) / nb, IY0, IY1, -0.6, 0.0, 'FloorA' if i % 2 == 0 else 'FloorB', drop=('-z',))
# tie beams across the double-height hall (front wall -> gallery), a summer beam and knee braces
TIE_Z = 9.6
TIE_X = (-3.5, 3.5)
for x in TIE_X:
    bb(x - 0.4, x + 0.4, IY0 - 0.3, GAL_Y + 0.4, TIE_Z - 0.6, TIE_Z + 0.4, 'Wood')
for x in TIE_X:
    beam3((x, IY0, 7.2), (x, IY0 + 1.8, TIE_Z - 0.55), 0.35, 0.35, 'Wood')
# gallery deck at GAL_Z over the back strip, joists under it, posts with braces, railing
bb(IX0, IX1, GAL_Y, IY1, GAL_Z - 0.4, GAL_Z, 'FloorA')
bb(IX0, IX1, GAL_Y - 0.1, GAL_Y + 0.7, GAL_Z - 1.3, GAL_Z - 0.35, 'Wood')
for i in range(10):
    x = IX0 + 0.6 + i * (IX1 - IX0 - 1.2) / 9
    bb(x - 0.25, x + 0.25, GAL_Y + 0.7, IY1, GAL_Z - 1.0, GAL_Z - 0.4, 'WoodD')
GP = (-10.4, -2.4, 4.6, 11.2)
for x in GP:
    bb(x - 0.4, x + 0.4, GAL_Y - 0.1, GAL_Y + 0.7, 0.0, GAL_Z - 1.3, 'Wood', bevel=0.06)
    bb(x - 0.55, x + 0.55, GAL_Y - 0.25, GAL_Y + 0.85, 0.0, 0.4, 'StoneM')
    for sx in (-1, 1):
        if x + sx * 2 > IX1 or x + sx * 2 < -10.6:
            continue
        beam3((x + sx * 0.3, GAL_Y + 0.3, GAL_Z - 3.2), (x + sx * 2.0, GAL_Y + 0.3, GAL_Z - 1.3), 0.32, 0.32, 'Wood')
RZ0 = GAL_Z
bb(-10.6, IX1, GAL_Y + 0.05, GAL_Y + 0.4, RZ0 + 3.0, RZ0 + 3.3, 'Wood')
bb(-10.6, IX1, GAL_Y + 0.05, GAL_Y + 0.35, RZ0 + 0.35, RZ0 + 0.55, 'Wood')
nbal = 14
for i in range(nbal + 1):
    x = -10.6 + 0.15 + i * (IX1 - (-10.6) - 0.3) / nbal
    w = 0.32 if i % 4 == 0 else 0.16
    bb(x - w / 2, x + w / 2, GAL_Y + 0.08, GAL_Y + 0.36, RZ0 + 0.55, RZ0 + 3.0, 'Wood' if i % 4 == 0 else 'Furn')
# banner of the house hanging from the railing (dark blue cloth, gold dragon)
bb(-1.3, 1.3, GAL_Y - 0.05, GAL_Y + 0.02, RZ0 - 2.6, RZ0 + 3.1, 'Cloth')
prism([(0.0, -1.3), (1.3, 0.0), (-1.3, 0.0)], 0.07, (0, GAL_Y - 0.06, RZ0 - 2.6), 'Cloth', rot=(0, 0, 0))
prism([(-0.7, 0.0), (-0.2, 0.5), (0.3, 0.4), (0.6, 1.0), (0.8, 0.8), (0.5, 0.1), (0.1, -0.3), (-0.5, -0.3)],
      0.04, (0, GAL_Y - 0.1, RZ0 + 0.6), 'Gold')
bb(-1.4, 1.4, GAL_Y - 0.1, GAL_Y + 0.05, RZ0 + 2.95, RZ0 + 3.1, 'Gold')

# stairs along the west wall up to the gallery
SN = 16
sx0, sx1 = IX0, IX0 + 2.5
sy0 = GAL_Y - 12.0
rise, run = GAL_Z / SN, 12.0 / SN
for k in range(SN):
    zt = (k + 1) * rise
    y0 = sy0 + k * run
    bb(sx0, sx1, y0 - 0.05, y0 + run + 0.05, zt - 0.22, zt, 'Furn' if k % 2 else 'FloorA')
    bb(sx0 + 0.05, sx1 - 0.05, y0 + run - 0.08, y0 + run, zt - rise, zt - 0.2, 'WoodD', drop=('-z', '+z'))
beam3((sx1 + 0.15, sy0 - 0.3, 0.0), (sx1 + 0.15, GAL_Y, GAL_Z - 0.4), 0.3, 0.9, 'Wood')
beam3((sx0 + 0.15, sy0 - 0.3, 0.0), (sx0 + 0.15, GAL_Y, GAL_Z - 0.4), 0.3, 0.9, 'Wood')
bb(sx1 - 0.05, sx1 + 0.45, sy0 - 0.6, sy0 - 0.1, 0.0, 3.6, 'Wood', drop=('-z',))
cyl(0.32, 0.4, (sx1 + 0.2, sy0 - 0.35, 3.6), 'Furn', segs=6)
beam3((sx1 + 0.2, sy0 - 0.35, 3.5), (sx1 + 0.2, GAL_Y, GAL_Z + 3.2), 0.18, 0.22, 'Furn')
for k in (4, 8, 12):
    y = sy0 + k * run
    bb(sx1 + 0.12, sx1 + 0.28, y - 0.08, y + 0.08, k * rise, k * rise + 3.1, 'Wood')
bb(sx1 + 0.05, sx1 + 0.4, GAL_Y - 0.1, GAL_Y + 0.3, GAL_Z, GAL_Z + 3.3, 'Wood')
# crates and a barrel tucked under the stairs
for (x, y, s) in ((IX0 + 1.2, sy0 + 7.0, 1.5), (IX0 + 1.1, sy0 + 8.8, 1.2)):
    bb(x - s / 2, x + s / 2, y - s / 2, y + s / 2, 0.0, s, 'Furn', drop=('-z',))
    bb(x - s / 2 - 0.02, x + s / 2 + 0.02, y - 0.12, y + 0.12, 0.0, s + 0.02, 'WoodD')


_sec('furniture helpers')
# ---------------------------------------------------------------- furniture helpers
def barrel(x, y, z, r=0.9, h=2.2, lying=False, yaw=0.0, tap=False):
    o1 = cyl(r * 0.84, h / 2, (0, 0, 0), 'Furn', segs=8, r2=r, caps=True)
    o2 = cyl(r, h / 2, (0, 0, h / 2), 'Furn', segs=8, r2=r * 0.84, caps=True)
    o5 = cyl(r * 0.92 + 0.04, 0.16, (0, 0, h * 0.2), 'Metal', segs=8, caps=False)
    o6 = cyl(r * 0.92 + 0.04, 0.16, (0, 0, h * 0.8 - 0.16), 'Metal', segs=8, caps=False)
    objs = [o1, o2, o5, o6]
    if tap:
        objs.append(cyl(0.09, 0.5, (0, -r * 0.4, h), 'Metal', segs=4))
    if lying:
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y') \
            @ Matrix.Translation((0, 0, -h / 2))
    else:
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z')
    for o in objs:
        o.matrix_world = M @ o.matrix_world


def mug(x, y, z, foam=True):
    cyl(0.2, 0.42, (x, y, z), 'Pewter' if rnd.random() < 0.5 else 'Furn', segs=5, bottom=False)
    cbox((0.08, 0.12, 0.26), (x + 0.24, y, z + 0.22), 'Metal', drop=('-z', '+z'))
    if foam:
        cyl(0.19, 0.08, (x, y, z + 0.42), 'Wax', segs=5, r2=0.0, bottom=False)


def candle(x, y, z, hh=0.5, r=0.12, plate=True):
    if plate:
        cyl(0.26, 0.06, (x, y, z), 'Pewter', segs=5, bottom=False)
    cyl(r, hh, (x, y, z + 0.06), 'Wax', segs=4, caps=False)
    cyl(r * 1.15, r * 3.0, (x, y, z + 0.06 + hh), 'Flame', segs=4, r2=0.0)


light_spots = []   # (x, y, z, watts) warm interior point lights for the renders


def table(x, y, Lx=4.6, Ly=2.0, yaw=0.0, benches=True, stools=(), props=()):
    c, s = math.cos(yaw), math.sin(yaw)
    W = lambda lx, ly: (x + lx * c - ly * s, y + lx * s + ly * c)
    p = W(0, 0)
    cbox((Lx, Ly, 0.32), (p[0], p[1], 3.0), 'Furn', rot=(0, 0, yaw), bevel=0.05)
    for lx in (-Lx / 2 + 0.6, Lx / 2 - 0.6):
        q = W(lx, 0)
        cbox((0.35, Ly - 0.5, 2.85), (q[0], q[1], 1.42), 'WoodD', rot=(0, 0, yaw), drop=('-z', '+z'))
    cbox((Lx - 1.4, 0.3, 0.3), (p[0], p[1], 0.8), 'WoodD', rot=(0, 0, yaw))
    if benches:
        for sy in (-1, 1):
            q = W(0, sy * (Ly / 2 + 0.85))
            cbox((Lx - 0.2, 0.95, 0.25), (q[0], q[1], 1.8), 'Furn', rot=(0, 0, yaw))
            for lx in (-Lx / 2 + 0.7, Lx / 2 - 0.7):
                q2 = W(lx, sy * (Ly / 2 + 0.85))
                cbox((0.25, 0.75, 1.7), (q2[0], q2[1], 0.85), 'WoodD', rot=(0, 0, yaw), drop=('-z', '+z'))
    for (lx, ly) in stools:
        q = W(lx, ly)
        cyl(0.5, 0.22, (q[0], q[1], 1.7), 'Furn', segs=6)
        cbox((0.22, 0.7, 1.7), (q[0], q[1], 0.85), 'WoodD', rot=(0, 0, yaw + rnd.uniform(0, 1)), drop=('-z', '+z'))
    for kind, lx, ly in props:
        q = W(lx, ly)
        if kind == 'mug':
            mug(q[0], q[1], 3.16)
        elif kind == 'candle':
            candle(q[0], q[1], 3.16)
            light_spots.append((q[0], q[1], 4.2, 25))
        elif kind == 'plate':
            cyl(0.4, 0.06, (q[0], q[1], 3.16), 'Pewter', segs=7, bottom=False)
            ico(0.28, (q[0], q[1], 3.35), 'Earth', sub=0, scale=(1.2, 0.9, 0.6))
        elif kind == 'jug':
            cyl(0.3, 0.7, (q[0], q[1], 3.16), 'Leather', segs=7, r2=0.2, bottom=False)
            cyl(0.2, 0.18, (q[0], q[1], 3.86), 'Leather', segs=7, r2=0.24)


_sec('bar (back left, under the gallery)')
# ---------------------------------------------------------------- bar (back left, under the gallery)
BX0, BX1, BY = -10.0, -2.8, 4.6
bb(BX0, BX1, BY - 0.8, BY + 0.8, 0.0, 3.3, 'Furn', bevel=0.06)
bb(BX0 - 0.2, BX1 + 0.2, BY - 1.05, BY + 0.9, 3.3, 3.62, 'Wood', bevel=0.06)
for i in range(6):   # front panels
    x = BX0 + 0.6 + i * (BX1 - BX0 - 1.2) / 5
    bb(x - 0.18, x + 0.18, BY - 0.92, BY - 0.8, 0.3, 3.2, 'WoodD')
bb(BX0, BX1, BY - 0.95, BY - 0.8, 0.0, 0.35, 'WoodD')
bb(BX0 + 0.2, BX1 - 0.2, BY - 1.45, BY - 1.3, 0.75, 0.9, 'Metal')
for i in range(4):  # bar stools
    x = BX0 + 0.9 + i * (BX1 - BX0 - 1.8) / 3
    cyl(0.5, 0.22, (x, BY - 2.0, 2.4), 'Leather', segs=7)
    for a in (0.0, math.pi / 2):
        cbox((0.18, 0.8, 2.4), (x, BY - 2.0, 1.2), 'WoodD', rot=(0, 0, a + i), drop=('-z', '+z'))
# on the counter: two tap barrels on cradles, mugs, a candle lamp
for x in (BX0 + 1.2, BX1 - 1.4):
    bb(x - 0.75, x + 0.75, BY - 0.1, BY + 0.5, 3.62, 3.95, 'WoodD')
    barrel(x, BY + 0.2, 4.75, r=0.62, h=1.5, lying=True, yaw=math.pi / 2, tap=False)
    cyl(0.07, 0.4, (x, BY - 0.6, 4.3), 'Metal', segs=4, rot=(math.pi / 2, 0, 0))
for i, x in enumerate((-8.0, -7.2, -5.3, -4.5)):
    mug(x, BY - 0.55 + (i % 2) * 0.3, 3.62, foam=i % 2 == 0)
candle(-6.4, BY, 3.62, hh=0.7)
light_spots.append((-6.4, BY - 0.5, 5.0, 120))
# back shelves on the north wall with bottles, barrels stacked in the corner
SHY = IY1
for zz in (3.8, 5.4, 7.0):
    bb(-12.0, -3.4, SHY - 0.9, SHY, zz - 0.18, zz, 'Wood')
    for i in range(7):
        x = -11.4 + i * 1.2 + rnd.uniform(-0.12, 0.12)
        hb = rnd.uniform(0.7, 1.0)
        m = ('BottleG', 'BottleB')[rnd.randrange(2)]
        if zz > 6 and i % 3 == 2:
            mug(x, SHY - 0.45, zz, foam=False)
            continue
        cyl(0.17, hb * 0.65, (x, SHY - 0.45, zz), m, segs=5)
        cyl(0.07, hb * 0.35, (x, SHY - 0.45, zz + hb * 0.65), m, segs=3, caps=False)
for x in (-12.0, -7.7, -3.4):
    bb(x - 0.12, x + 0.12, SHY - 0.95, SHY, 2.4, 7.5, 'WoodD')
bb(-12.2, -3.2, SHY - 1.1, SHY, 0.0, 2.4, 'Furn', drop=('-z',))        # back cupboard
for x in (-10.0, -5.6):
    bb(x - 1.9, x + 1.9, SHY - 1.16, SHY - 1.08, 0.3, 2.1, 'WoodD')
# barrel rack (west wall corner): three lying barrels on a cradle, two standing
bb(IX0, IX0 + 2.6, 8.4, 12.4, 0.0, 0.5, 'WoodD')
for i, y in enumerate((8.9, 10.5)):
    barrel(IX0 + 1.3, y + 0.5, 1.45, r=0.9, h=2.4, lying=True, yaw=0.0, tap=True)
barrel(IX0 + 1.3, 9.7 + 0.5, 3.15, r=0.8, h=2.2, lying=True, yaw=0.0, tap=True)
barrel(-1.9, 10.9, 0.0, r=0.85, h=2.3)
barrel(-1.4, 9.2, 0.0, r=0.75, h=2.0)

_sec('hearth corner: armchairs, rug, side table')
# ---------------------------------------------------------------- hearth corner: armchairs, rug, side table
bb(5.5, 11.2, -1.8, 4.8, 0.0, 0.05, 'Cloth')
bb(5.3, 11.4, -2.0, 5.0, 0.0, 0.04, 'Gold')
for yy in (-2.7, 4.7):    # v2: chairs spread apart so the fire shows between them from the door
    x = 7.6
    bb(x - 1.1, x + 1.1, yy - 1.1, yy + 1.1, 0.0, 1.9, 'Leather', bevel=0.12)
    cbox((0.7, 2.2, 3.0), (x - 1.15, yy, 2.6), 'Leather', rot=(0, -0.18, 0), bevel=0.12)
    for sy in (-1, 1):
        bb(x - 1.0, x + 1.0, yy + sy * 1.1 - 0.3, yy + sy * 1.1 + 0.3, 1.9, 2.6, 'Furn', bevel=0.05)
    bb(x - 0.9, x + 0.9, yy - 0.85, yy + 0.85, 1.9, 2.2, 'Cloth')
bb(7.0, 8.2, 2.4, 3.4, 0.0, 2.3, 'Furn', drop=('-z',))
mug(7.4, 2.9, 2.3)
candle(7.9, 2.8, 2.3, hh=0.4)

_sec('tables')
# ---------------------------------------------------------------- tables
table(-5.8, -3.4, props=(('mug', -1.6, -0.4), ('mug', 0.9, 0.5), ('candle', 0.0, 0.0), ('plate', -0.6, 0.45),
                         ('mug', 1.7, -0.35)))
table(4.4, -3.6, props=(('mug', -1.2, 0.4), ('jug', 0.6, -0.3), ('candle', -0.2, 0.1), ('mug', 1.6, 0.45),
                        ('plate', 1.0, 0.4)))
table(-5.2, 1.2, Lx=2.6, Ly=2.6, benches=False, stools=((-1.9, 0.0), (1.9, 0.0), (0.0, -1.9)),
      props=(('mug', -0.5, 0.4), ('candle', 0.3, -0.2), ('mug', 0.6, 0.6)))
table(1.6, 2.0, Lx=2.6, Ly=2.6, yaw=0.25, benches=False, stools=((-1.9, 0.0), (1.9, 0.0), (0.0, -1.9), (0.0, 1.9)),
      props=(('mug', -0.5, -0.4), ('plate', 0.4, 0.3), ('candle', -0.3, 0.5)))
table(9.8, -4.4, Lx=2.4, Ly=2.0, benches=False, stools=((-1.8, 0.0), (0.0, 1.6)),
      props=(('mug', 0.4, 0.2), ('candle', -0.4, -0.2)))
_sec('bard stage (back right, under the gallery)')
# ---------------------------------------------------------------- bard stage (back right, under the gallery)
SG = (7.0, IX1, 7.6, IY1)
bb(SG[0], SG[1], SG[2], SG[3], 0.0, 1.0, 'FloorA', bevel=0.05)
bb(SG[0] - 0.1, SG[1], SG[2] - 0.1, SG[2] + 0.2, 0.0, 1.05, 'Wood')
bb(SG[0] + 1.5, SG[0] + 4.0, SG[2] - 0.9, SG[2], 0.0, 0.5, 'Furn')
bb(SG[0] - 0.1, SG[0] + 0.2, SG[2], SG[3], 0.0, 1.05, 'Wood')
cyl(0.55, 0.2, (10.5, 10.6, 3.0), 'Furn', segs=6)   # stool
cbox((0.2, 0.8, 2.0), (10.5, 10.6, 2.0), 'WoodD')
# lute leaning on the stool
ico(0.75, (11.4, 10.1, 2.0), 'Furn', sub=0, scale=(0.9, 0.35, 1.15), rot=(0.25, 0, 0.3))
beam3((11.4, 10.0, 2.6), (11.5, 9.75, 4.6), 0.2, 0.08, 'WoodD')
cbox((0.35, 0.12, 0.6), (11.52, 9.72, 4.85), 'WoodD', rot=(0.25, 0, 0.3))
cyl(0.8, 1.2, (8.4, 11.3, 1.0), 'Leather', segs=9)   # drum
cyl(0.82, 0.08, (8.4, 11.3, 2.2), 'Paper', segs=9)
beam3((9.0, 9.0, 1.0), (9.0, 9.0, 4.2), 0.1, 0.1, 'Metal')     # music stand
cbox((1.0, 0.1, 0.7), (9.0, 8.95, 4.3), 'Wood', rot=(0.5, 0, 0))
bb(8.0, 12.6, IY1 - 0.08, IY1, 3.4, 8.8, 'Cloth')          # backdrop
bb(8.0, 12.6, IY1 - 0.12, IY1 - 0.05, 8.6, 8.8, 'Gold')
for x in (7.6, 12.3):
    cbox((0.3, 0.3, 1.2), (x, SG[2] + 0.5, 1.6), 'Metal')
    candle(x, SG[2] + 0.5, 2.2, hh=0.6, plate=True)
    light_spots.append((x, SG[2] + 0.2, 3.4, 90))

_sec('notice board (front wall, west of the door)')
# ---------------------------------------------------------------- notice board (front wall, west of the door)
NBX = -3.6
bb(NBX - 1.15, NBX + 1.15, IY0, IY0 + 0.15, 2.6, 5.8, 'Furn')
bb(NBX - 1.3, NBX + 1.3, IY0, IY0 + 0.25, 5.8, 6.1, 'Wood')
bb(NBX - 1.3, NBX + 1.3, IY0, IY0 + 0.25, 2.45, 2.65, 'Wood')
for i, (dx, z, w, h) in enumerate(((-0.6, 4.4, 0.8, 1.1), (0.35, 4.7, 0.9, 0.8), (-0.45, 3.0, 0.9, 1.0),
                                   (0.5, 3.1, 0.7, 1.2), (0.05, 4.0, 0.5, 0.6))):
    cbox((w, 0.04, h), (NBX + dx, IY0 + 0.18, z + h / 2), 'Paper', rot=(0, rnd.uniform(-0.1, 0.1), 0))
# coat hooks with a cloak east of the door
bb(2.6, 5.0, IY0, IY0 + 0.2, 5.6, 5.85, 'Wood')
cbox((1.0, 0.3, 2.6), (3.4, IY0 + 0.3, 4.2), 'Cloth', rot=(0.05, 0, 0))

_sec('chandeliers: cartwheels with candles')
# ---------------------------------------------------------------- chandeliers: cartwheels with candles


def chandelier(x, y, z, R=1.9):
    torus(R, 0.17, (x, y, z), 'Wood', seg=12, ring=4)
    for a in (0.0, math.pi / 2):
        cbox((2 * R, 0.18, 0.18), (x, y, z), 'WoodD', rot=(0, 0, a))
    cyl(0.3, 0.4, (x, y, z - 0.2), 'WoodD', segs=6)
    for i in range(8):
        a = i * math.pi / 4
        candle(x + R * math.cos(a), y + R * math.sin(a), z + 0.15, hh=0.45, r=0.11, plate=False)
    for i in range(3):
        a = i * 2 * math.pi / 3
        seg_between((x + R * math.cos(a), y + R * math.sin(a), z + 0.1), (x, y, TIE_Z - 0.6), 0.04, 'Metal', segs=3,
                    caps=False)
    light_spots.append((x, y, z + 0.6, 420))


chandelier(-3.5, -1.6, 6.9)
chandelier(3.5, 1.4, 6.9)

_sec('upper floor interior extras (gallery)')
# ---------------------------------------------------------------- upper floor interior extras (gallery)
gal_objs_before = {k: len(v) for k, v in parts.items()}
table(4.0, 9.8, Lx=4.2, Ly=1.8, props=(('mug', -1.0, 0.2), ('candle', 0.4, 0.0)))
for k, v in parts.items():
    for o in v[gal_objs_before.get(k, 0):]:
        o.matrix_world = Matrix.Translation((0, 0, GAL_Z)) @ o.matrix_world
light_spots[-1] = (light_spots[-1][0], light_spots[-1][1], GAL_Z + 4.2, 40)
barrel(-6.5, 11.4, GAL_Z, r=0.8, h=2.1)
bb(-10.0, -8.0, IY1 - 1.6, IY1, GAL_Z, GAL_Z + 1.3, 'Furn', drop=('-z',))    # chest
bb(-10.05, -7.95, IY1 - 1.65, IY1 + 0.05, GAL_Z + 0.9, GAL_Z + 1.05, 'Metal')
wall_lantern(IX1, 1.5 - 7.0, 5.5, out=(-1, 0), s=0.8)
ROOF[0] = True    # these two hang on the upper-floor walls, which the game hides with the roof
wall_lantern(-0.0, IY1, GAL_Z + 4.5, out=(0, -1), s=0.8)
wall_lantern(IX0, 1.0, 13.0, out=(1, 0), s=0.8)
ROOF[0] = False

_sec('roof, gables, dormers, ceiling (prefix dach_)')
# ---------------------------------------------------------------- roof, gables, dormers, ceiling (prefix dach_)
ROOF[0] = True
RY0, RY1 = CY - JF, CY + HY            # upper wall faces (front, back)
RYC = (RY0 + RY1) / 2
HALF = (RY1 - RY0) / 2
PITCH = math.radians(50)
RIDGE = Z2 + HALF * math.tan(PITCH)
OVH, OVX = 1.8, 0.9
RXW = 2 * (JX + OVX)
# ceiling over the hall at Z2 with beams under it
bb(-JX + T, JX - T, RY0 + T, RY1 - T, Z2 - 0.1, Z2 + 0.35, 'FloorB')
for i in range(9):
    x = -JX + T + 0.6 + i * (2 * JX - 2 * T - 1.2) / 8
    bb(x - 0.35, x + 0.35, RY0 + T, RY1 - T, Z2 - 0.9, Z2 - 0.1, 'Wood')
bb(-JX + T, JX - T, RYC - 0.45, RYC + 0.45, Z2 - 1.4, Z2 - 0.85, 'WoodD')
# the two slopes with shingle strips, fascia, rafter tails
for sgn in (-1, 1):
    ye = RYC + sgn * (HALF + OVH)
    ze = Z2 - OVH * math.tan(PITCH)
    yr, zr = RYC, RIDGE
    Ln = math.hypot(ye - yr, ze - zr)
    # v2 fix: v1 tilted both slabs the wrong way (a butterfly roof); local +y now runs from the eave up to the ridge
    # on the front slope (sgn -1) and from the ridge down to the eave on the back slope (sgn +1)
    ang = -sgn * PITCH
    cy_, cz_ = (ye + yr) / 2, (ze + zr) / 2
    cbox((RXW, Ln, 0.5), (0, cy_, cz_ + 0.15), 'Roof', rot=(ang, 0, 0))
    M = Matrix.Translation((0, cy_, cz_ + 0.15)) @ Matrix.Rotation(ang, 4, 'X')
    # shingle courses ~1 stud apart: stepped boards (lower edge proud), two tones, every 3rd course split in two
    # so the slope never reads as one smooth plate
    eave_t = sgn * Ln / 2          # local y of the eave
    up = -sgn                      # local y direction from the eave to the ridge
    t, k = 1.0, 0
    rr_ = random.Random(31 + sgn)
    while t < Ln - 0.6:
        yl = eave_t + up * (t + 0.5)
        mm = ('Roof', 'RoofB')[k % 2]
        splits = [0.0, 1.0] if k % 3 else [0.0, rr_.uniform(0.3, 0.7), 1.0]
        for a, b in zip(splits, splits[1:]):
            x0, x1 = -RXW / 2 + a * RXW, -RXW / 2 + b * RXW
            p = M @ Vector(((x0 + x1) / 2, yl, 0.33))
            cbox((x1 - x0 - (0.08 if len(splits) > 2 else 0.0), 1.05, 0.16), tuple(p), mm, rot=(ang - up * 0.06, 0, 0),
                 drop=('-z',))
        p = M @ Vector((0, yl - up * 0.5, 0.36))
        cbox((RXW + 0.04, 0.12, 0.12), tuple(p), 'RoofStrip', rot=(ang, 0, 0), drop=('-z',))
        t += 1.0
        k += 1
    # eave band: the first metre of the slope two tones darker, then the fascia board
    p = M @ Vector((0, eave_t + up * 0.5, 0.33))
    cbox((RXW + 0.1, 1.0, 0.2), tuple(p), 'RoofEdge', rot=(ang, 0, 0))
    pf = M @ Vector((0, sgn * (Ln / 2 + 0.05), -0.1))
    cbox((RXW + 0.3, 0.35, 0.6), tuple(pf), 'WoodD', rot=(ang, 0, 0))
    for sx in (-1, 1):  # barge boards along the gable edges
        pb = M @ Vector((sx * (RXW / 2 + 0.1), 0, -0.05))
        cbox((0.35, Ln + 0.4, 0.7), tuple(pb), 'Wood', rot=(ang, 0, 0))
cbox((RXW + 0.4, 0.9, 0.5), (0, RYC, RIDGE + 0.35), 'Wood')
cbox((RXW + 0.3, 0.6, 0.35), (0, RYC, RIDGE + 0.7), 'RoofStrip')
for sx in (-1, 1):   # ridge finials
    cyl(0.25, 1.6, (sx * (RXW / 2 + 0.1), RYC, RIDGE + 0.5), 'Wood', segs=4, r2=0.05)
# gables (east and west), framed, with a small window each
for sx in (-1, 1):
    x0 = sx * JX
    pts = [(RY0, Z2), (RY1, Z2), (RYC, RIDGE)]
    prism([(p[0] - RYC, p[1]) for p in pts], T, (x0 - sx * T / 2, RYC, 0), 'Plaster', rot=(0, 0, math.pi / 2))
    xo = x0 + sx * 0.12
    bb(xo - 0.15, xo + 0.15, RY0, RY1, Z2, Z2 + 0.5, 'Wood')
    bb(xo - 0.15, xo + 0.15, RYC - 0.3, RYC + 0.3, Z2, RIDGE - 0.4, 'Wood')
    cz = Z2 + (RIDGE - Z2) * 0.45
    hw = HALF * (1 - 0.45)
    bb(xo - 0.15, xo + 0.15, RYC - hw, RYC + hw, cz, cz + 0.45, 'Wood')
    for sy in (-1, 1):
        beam3((xo, RYC + sy * (HALF - 0.3), Z2 + 0.5), (xo, RYC + sy * 0.4, cz), 0.35, 0.4, 'Wood')
        beam3((xo, RYC + sy * hw * 0.9, cz + 0.45), (xo, RYC + sy * 0.35, RIDGE - 2.6), 0.35, 0.4, 'Wood')
    if sx < 0:   # west gable window (the east gable has the chimney)
        rot = -math.pi / 2
        for yy in (RYC - 2.4, RYC + 2.4):
            u = CY - yy
            window(rot, JX, u, Z2 + 2.2, 1.8, 2.4, yy < RYC, shutters=True, inner_sill=False)
        bb(xo - 0.2, xo + 0.2, RYC - 3.6, RYC + 3.6, Z2 + 1.7, Z2 + 2.0, 'Wood')
        bb(xo - 0.2, xo + 0.2, RYC - 3.6, RYC + 3.6, Z2 + 4.6, Z2 + 4.9, 'Wood')
    else:
        bb(xo - 0.05, xo + 0.25, 0.0, 4.6, Z2 + 0.5, RIDGE - 4.0, 'Soot')
# dormers on the front slope
for dx in (-6.5, 6.5):
    dy0 = RY0 + 1.2
    dz0 = Z2 + 1.2 * math.tan(PITCH) - 0.2
    dw, dh, dd = 3.6, 4.0, 4.2
    bb(dx - dw / 2, dx + dw / 2, dy0, dy0 + dd, dz0, dz0 + dh, 'Plaster')
    bb(dx - dw / 2 - 0.25, dx - dw / 2 + 0.25, dy0 - 0.25, dy0 + 0.2, dz0, dz0 + dh, 'Wood')
    bb(dx + dw / 2 - 0.25, dx + dw / 2 + 0.25, dy0 - 0.25, dy0 + 0.2, dz0, dz0 + dh, 'Wood')
    bb(dx - dw / 2, dx + dw / 2, dy0 - 0.25, dy0 + 0.2, dz0 - 0.3, dz0 + 0.3, 'Wood')
    vo = dy0 - 0.05
    quad(((dx - 0.9, vo, dz0 + 0.6), (dx + 0.9, vo, dz0 + 0.6), (dx + 0.9, vo, dz0 + 3.1), (dx - 0.9, vo, dz0 + 3.1)),
         'Glow' if dx < 0 else 'DarkGlass')
    for k in (-1, 1):
        bb(dx + k * 0.3 - 0.06, dx + k * 0.3 + 0.06, vo - 0.15, vo, dz0 + 0.6, dz0 + 3.1, 'WoodD')
    bb(dx - 1.2, dx + 1.2, vo - 0.5, vo + 0.1, dz0 + 0.35, dz0 + 0.6, 'Wood')
    # dormer gable roof (ridge along y)
    dpitch = math.radians(50)
    dr_h = (dw / 2 + 0.5) * math.tan(dpitch)
    for sgn in (-1, 1):
        cx_ = dx + sgn * (dw / 2 + 0.5) / 2
        Ln = (dw / 2 + 0.7) / math.cos(dpitch)
        cbox((Ln, dd + 1.0, 0.3), (cx_, dy0 + dd / 2 - 0.4, dz0 + dh + dr_h / 2 - 0.1), 'Roof',
             rot=(0, sgn * dpitch, 0))
        for i in range(3):
            f = (i + 0.5) / 3
            cbox((0.12, dd + 1.05, 0.14), (dx + sgn * (dw / 2 + 0.5) * f, dy0 + dd / 2 - 0.4,
                                          dz0 + dh + dr_h * (1 - f) + 0.08), 'RoofStrip', rot=(0, sgn * dpitch, 0))
    prism([(-dw / 2 - 0.2, 0.0), (dw / 2 + 0.2, 0.0), (0.0, dr_h - 0.2)], 0.3, (dx, dy0 - 0.1, dz0 + dh), 'Plaster')
    beam3((dx - dw / 2 - 0.6, dy0 - 0.45, dz0 + dh - 0.2), (dx, dy0 - 0.45, dz0 + dh + dr_h + 0.1), 0.3, 0.35, 'Wood')
    beam3((dx + dw / 2 + 0.6, dy0 - 0.45, dz0 + dh - 0.2), (dx, dy0 - 0.45, dz0 + dh + dr_h + 0.1), 0.3, 0.35, 'Wood')
ROOF[0] = False

_sec('beer garden on the terrace, rocks, lanterns')
# ---------------------------------------------------------------- beer garden on the terrace, rocks, lanterns
for (x, y) in ((-9.5, -11.0), (-14.8, -4.0)):
    yaw = 0.0 if y < -8 else math.pi / 2
    gb = {k: len(v) for k, v in parts.items()}
    table(x, y, Lx=4.4, Ly=1.8, yaw=yaw, props=(('mug', -1.0, 0.2), ('mug', 0.8, -0.3), ('jug', 0.1, 0.2)))
    for k, v in parts.items():
        for o in v[gb.get(k, 0):]:
            o.matrix_world = Matrix.Translation((0, 0, PLAT)) @ o.matrix_world
for (x, y, lying) in ((-15.8, -12.4, False), (-16.6, -10.4, True), (10.8, -12.0, False), (12.6, -12.5, False),
                      (-16.4, 4.0, False)):
    if lying:
        barrel(x, y, PLAT + 0.9, r=0.85, h=2.2, lying=True, yaw=0.3)
    else:
        barrel(x, y, PLAT, r=0.8, h=2.0)
# v2: barrels and mugs right at the door (reads "tavern" from the street): a standing pair with a tray of mugs
# west of the door, an upturned barrel as a standing table with mugs and a jug east of it, a cask on a cradle
for (x, y, r_, h_) in ((-3.7, DY - 1.2, 0.85, 2.3), (-5.0, DY - 2.6, 0.75, 2.0), (3.9, DY - 1.3, 0.9, 3.0)):
    barrel(x, y, PLAT, r=r_, h=h_)
cyl(0.95, 0.12, (-3.7, DY - 1.2, PLAT + 2.3), 'Wood', segs=8)
for i, (dx, dy) in enumerate(((-0.35, -0.3), (0.35, -0.2), (0.0, 0.35))):
    mug(-3.7 + dx, DY - 1.2 + dy, PLAT + 2.42, foam=i != 1)
cyl(1.05, 0.14, (3.9, DY - 1.3, PLAT + 3.0), 'Wood', segs=8)
for i, (dx, dy) in enumerate(((-0.45, -0.35), (0.4, -0.3))):
    mug(3.9 + dx, DY - 1.3 + dy, PLAT + 3.14)
cyl(0.3, 0.7, (4.0, DY - 0.9, PLAT + 3.14), 'Leather', segs=7, r2=0.2, bottom=False)
bb(4.2, 6.6, DY - 3.6, DY - 2.4, PLAT, PLAT + 0.55, 'WoodD')
barrel(5.4, DY - 3.0, PLAT + 1.25, r=0.8, h=2.2, lying=True, yaw=0.0, tap=True)
# cask on a trestle as a garden counter, crate with flowers
bb(5.5, 8.3, -12.9, -11.6, PLAT, PLAT + 2.9, 'Furn', drop=('-z',))
bb(5.3, 8.5, -13.0, -11.5, PLAT + 2.9, PLAT + 3.15, 'Wood')
mug(6.2, -12.2, PLAT + 3.15)
mug(7.4, -12.4, PLAT + 3.15, foam=False)
for x in (-12.5, 11.5):
    bb(x - 1.2, x + 1.2, STAIR_Y0 + 0.05, STAIR_Y0 + 0.9, PAR + 0.32, PAR + 0.9, 'Furn')
    for k in range(3):
        ico(0.4, (x - 0.7 + k * 0.7, STAIR_Y0 + 0.5, PAR + 1.1), 'Leaf', sub=0, scale=(1.1, 0.8, 0.8))
        ico(0.22, (x - 0.7 + k * 0.7, STAIR_Y0 + 0.45, PAR + 1.35), 'FlowerR' if k % 2 else 'FlowerY', sub=0)


def post_lantern(x, y, z, h=4.2):
    cbox((0.5, 0.5, 0.5), (x, y, z + 0.25), 'StoneD')
    cyl(0.14, h, (x, y, z + 0.5), 'Metal', segs=6)
    cbox((0.75, 0.75, 0.12), (x, y, z + h + 0.5), 'Metal')
    cbox((0.55, 0.55, 0.85), (x, y, z + h + 1.0), 'Flame')
    cyl(0.55, 0.5, (x, y, z + h + 1.45), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    lantern_spots.append((x, y, z + h + 1.0))


for sx in (-1, 1):
    post_lantern(sx * (STAIR_X + 0.5), STAIR_BOT + 0.5, g(0, STAIR_BOT) + 0.85)
post_lantern(-17.4, STAIR_Y0 + 0.6, PAR + 0.32, h=3.2)
# cellar door in the tall plinth on the downhill east side
bb(HX + 0.3, HX + 0.65, -6.2, -3.8, g(15, -5) - 0.3, g(15, -5) + 2.4, 'Door')
bb(HX + 0.3, HX + 0.9, -6.5, -3.5, g(15, -5) + 2.4, g(15, -5) + 2.8, 'StoneL')
bb(HX + 0.6, HX + 0.8, -5.1, -4.9, g(15, -5) + 0.6, g(15, -5) + 1.8, 'Metal')
# rocks and moss round the knoll and the yard
for i, (x, y, s, sub) in enumerate(((22.0, -7.0, 2.4, 1), (25.0, -3.5, 1.8, 0), (20.5, -11.0, 1.5, 0),
                                    (-21.0, -12.0, 1.9, 1), (-23.0, -6.0, 1.3, 0), (21.0, 16.0, 2.0, 1),
                                    (-20.0, 20.0, 2.2, 0), (6.0, -18.5, 1.2, 0), (-8.0, -19.5, 1.5, 0),
                                    (16.5, -13.5, 1.4, 0), (-24.0, 10.0, 1.6, 0))):
    z = g(x, y)
    ico(s, (x, y, z + s * 0.25), 'Rock', sub=sub, scale=(1.2, 1.0, 0.7), jitter=0.25, seed=40 + i)
    if sub:
        ico(s * 0.6, (x + 0.2, y + 0.1, z + s * 0.7), 'Moss', sub=0, scale=(1.3, 1.1, 0.4), jitter=0.2, seed=60 + i)


# ---------------------------------------------------------------- join and export
bpy.context.view_layer.update()
finals = []
groups = {}
for m, objs in parts.items():
    if objs:
        groups.setdefault(MESH[m], []).extend((o, m) for o in objs)
for name, items in groups.items():
    objs = [o for o, _ in items]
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
    finals.append(o)

tris = 0
for o in sorted(finals, key=lambda o: o.name):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    tris += n
    print('%-34s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
for (a, ta), (b, tb) in zip(_SEC, _SEC[1:]):
    print('SECTION %-60s %6d' % (a, tb - ta))
print('SECTION %-60s %6d' % (_SEC[-1][0], tris - _SEC[-1][1]))
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 1) for x in lo], [round(x, 1) for x in hi])

for o in bpy.data.objects:
    o.select_set(o in finals)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)
print('GAME LIGHTS', 7, '(render point lights: GAME_LIGHTS)')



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
    return bg


def in_model_grid(x, y):
    return GX[0] <= x <= GX[-1] and GY[0] <= y <= GY[-1]


STREET_Y0, STREET_Y1, STREET_Z = -42.0, -27.0, -7.2


def far_h(x, y):
    """Render-only ground beyond the model: the same slope plus rolling hills; flat street in front."""
    if STREET_Y0 - 1 < y < STREET_Y1 + 0.5:
        return STREET_Z - 0.1
    h = g(x, y)
    dist = max(0.0, max(abs(x) - 27, y - 25, -27 - y))
    hill = (2.5 * math.sin(0.06 * x + 0.8) * math.cos(0.05 * y) + 1.6 * math.sin(0.11 * y + 0.3 * math.sin(0.07 * x)))
    hill *= min(1.0, dist / 12.0)
    if y > 25:
        h += 0.18 * (y - 25) * min(1.0, dist / 10)
    if y < STREET_Y0:
        h = STREET_Z + 0.06 * (STREET_Y0 - y) + hill
    return h + hill


def render_extras(shot):
    rr = random.Random(5)
    mat('RHouse', '#CFC7B6', 'x', 0.95)
    mat('RTall', '#4E7040', 'x', 0.9)
    mat('RTall2', '#62844F', 'x', 0.9)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    # far ground grid (outside the model grid)
    bm = bmesh.new()
    xs = [float(v) for v in range(-160, 161, 4)]
    ys = [float(v) for v in range(-160, 161, 4)]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if all(in_model_grid(x, y) for x in (xs[i], xs[i + 1]) for y in (ys[j], ys[j + 1])):
                continue
            vs = [bm.verts.new((x, y, (ground_h(x, y) - 0.05) if in_model_grid(x, y) else far_h(x, y))) for x, y in ((xs[i], ys[j]), (xs[i + 1], ys[j]),
                                                                  (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1]))]
            bm.faces.new(vs)
    link(bm, 'Grass')
    bb(-160, 160, STREET_Y0, STREET_Y1, STREET_Z - 1.0, STREET_Z, 'Cobble')
    bb(-3.6, 3.6, STREET_Y1 - 0.2, STAIR_BOT, STREET_Z - 1.0, STREET_Z + 0.02, 'Cobble')
    # tall grass tufts
    bm = bmesh.new()
    bm2 = bmesh.new()
    n = 0
    while n < 5200:
        x, y = rr.uniform(-75, 75), rr.uniform(-26.5, 70)
        if in_house(x, y, 1.5) or in_plat(x, y) or in_stairs(x, y) or EARTH(x, y):
            continue
        if -19.0 < x < 19.0 and 13.0 < y < 18.8:
            continue
        if (15 < x < 19 and -3 < y < 6):
            continue
        z = ground_h(x, y) if in_model_grid(x, y) else far_h(x, y)
        tgt = bm if rr.random() < 0.6 else bm2
        for k in range(3):
            a = rr.uniform(0, 6.28)
            h = rr.uniform(1.0, 2.2)
            w = rr.uniform(0.12, 0.22)
            ox, oy = math.cos(a) * 0.25, math.sin(a) * 0.25
            px, py = -math.sin(a) * w, math.cos(a) * w
            v = [tgt.verts.new((x + px, y + py, z - 0.1)), tgt.verts.new((x - px, y - py, z - 0.1)),
                 tgt.verts.new((x + ox * 2.5 + rr.uniform(-0.3, 0.3), y + oy * 2.5, z + h))]
            tgt.faces.new(v)
        n += 1
    link(bm, 'RTall')
    link(bm2, 'RTall2')
    # neighbour houses on the street (simple timber blocks with lit windows) and pines on the hill
    for (x, y, w, d, h, yaw) in ((-38, -8, 16, 14, 15, 0.0), (36, -10, 14, 16, 13, 0.0), (-30, -56, 18, 12, 14, math.pi),
                                 (2, -58, 16, 12, 16, math.pi), (34, -56, 14, 12, 13, math.pi),
                                 (-58, -12, 14, 14, 12, 0.0), (60, -14, 16, 12, 14, 0.0)):
        z = far_h(x, y) if not in_model_grid(x, y) else g(x, y)
        z = min(z, far_h(x, y - d / 2 - 1)) - 0.5
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, 'RHouse')
        for dz in (0.0, h - 0.6):
            bb(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z + dz, z + dz + 0.6, 'Wood')
        for k in range(int(w // 4) + 1):
            xx = x - w / 2 + k * w / (w // 4)
            bb(xx - 0.3, xx + 0.3, y - d / 2 - 0.15, y + d / 2 + 0.15, z, z + h, 'Wood')
        pts = [(-d / 2 - 1.5, 0.0), (d / 2 + 1.5, 0.0), (0.0, d * 0.75)]
        prism(pts, w + 2.4, (x, y, z + h - 1.2), 'Roof', rot=(0, 0, math.pi / 2))
        fy = y - d / 2 - 0.2 if yaw == 0.0 else y + d / 2 + 0.2
        fy = y + d / 2 + 0.2 if y < -40 else y - d / 2 - 0.2
        for k, xx in enumerate((x - w / 4, x + w / 4)):
            for zz in (z + 3.5, z + h * 0.62):
                if rr.random() < 0.65:
                    bb(xx - 1.1, xx + 1.1, fy - 0.1, fy + 0.1, zz, zz + 2.6, 'Glow')
    for i in range(40):
        x, y = rr.uniform(-90, 90), rr.uniform(32, 80)
        if abs(x) < 22 and y < 40:
            continue
        z = far_h(x, y)
        hh = rr.uniform(14, 24)
        cyl(0.6, hh * 0.3, (x, y, z), 'WoodD', segs=5)
        for k in range(3):
            cyl(hh * (0.22 - k * 0.05), hh * 0.38, (x, y, z + hh * (0.18 + k * 0.24)), 'RPine', segs=7, r2=0.0)

    def peak(x, y, r_, h, seed):
        for m_, f, zf in (('RMount', 1.0, 0.0), ('RSnow', 0.36, 0.64)):
            bm = bmesh.new()
            n_ = 11
            ring = [bm.verts.new((math.cos(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                  math.sin(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                  0.0)) for i in range(n_)]
            tip = bm.verts.new((0, 0, h * (1 - zf) + 1.0))
            for i in range(n_):
                bm.faces.new((ring[i], ring[(i + 1) % n_], tip))
            xform(bm, (x, y, h * zf - 10 + (1.5 if zf else 0.0)), (0, 0, 0))
            link(bm, m_)
    for k, (x, y, r_, h) in enumerate(((-420, 700, 260, 430), (-120, 820, 300, 560), (240, 760, 260, 480),
                                       (560, 640, 240, 380), (-720, 560, 230, 340), (820, 480, 220, 320),
                                       (-900, -100, 260, 380), (900, -200, 260, 400))):
        peak(x, y, r_, h, 500 + k * 17)


def add_light(loc, e, color=(1.0, 186 / 255, 110 / 255), size=0.6):
    sc = bpy.context.scene
    ld = bpy.data.lights.new('pl', 'POINT')
    ld.energy = e
    ld.color = color
    ld.shadow_soft_size = size
    lo_ = bpy.data.objects.new('pl', ld)
    lo_.location = loc
    sc.collection.objects.link(lo_)


WARM = (1.0, 186 / 255, 110 / 255)
# the 6 PointLights the game places (same list as WPISY.md): (position, render watts, colour)
GAME_LIGHTS = [
    ((FX - 3.0, FC[1], 2.6), 800.0, (1.0, 150 / 255, 80 / 255)),     # 1 fireplace (out of the firebox)
    ((-3.5, -1.6, 7.5), 900.0, WARM),                                  # 2 chandelier west
    ((3.5, 1.4, 7.5), 900.0, WARM),                                    # 3 chandelier east
    ((-6.4, 4.1, 5.0), 300.0, WARM),                                   # 4 bar
    ((0.0, DY - 1.2, 5.4), 450.0, WARM),                               # 5 door lanterns (one light)
    ((0.0, -22.5, -0.9), 400.0, WARM),                                 # 6 lanterns at the foot of the stairs
    (SIGN_LIGHT, 380.0, WARM),                                         # 7 sign lantern (v2)
]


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
    exterior = shot in (1, 2, 4, 5)
    warm = (1.0, 186 / 255, 110 / 255)
    if exterior:
        world_gradient(world, '#1A2236', '#3A4A6A', 1.0)
        render_extras(shot)
        sun_d = bpy.data.lights.new('sun', 'SUN')
        sun_d.energy = 1.2
        sun_d.color = (1.0, 170 / 255, 120 / 255)
        sun_d.angle = math.radians(3)
        sun = bpy.data.objects.new('sun', sun_d)
        sc.collection.objects.link(sun)
        sun.rotation_euler = (math.radians(80), 0, math.radians(-125))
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
        vs.inputs['Density'].default_value = float(os.environ.get('MIST', '0.0011'))
        vs.inputs['Color'].default_value = hexcol('#8294B9')
        nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
        MATS['mist'] = vol
        parts['mist'] = []
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(2200, 2200, 1200), verts=bm.verts)
        link(bm, 'mist')
    else:
        world_gradient(world, '#1A2236', '#3A4A6A', 0.15)
    # exactly the 7 in-game PointLights (WPISY.md, LightBudget); candles, windows and lanterns glow only as Neon
    for (loc, w, col) in GAME_LIGHTS:
        add_light(loc, w * float(os.environ.get('IN', '1.0')), color=col, size=0.8)
    if shot in (3, 4):
        # render-only stand-in for Roblox Lighting.Ambient: one weak, broad fill under the ceiling
        add_light((0.0, 2.0, 15.0), 1400 * float(os.environ.get('AMB', '1.0')), color=(0.85, 0.78, 0.72), size=14.0)
    if shot == 4:
        # game camera with the player inside: the game hides every dach_* mesh
        for o in bpy.data.objects:
            if o.name.startswith('dach_'):
                o.hide_render = True
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.4' if exterior else '0.5'))
    if shot == 1:
        cam.location = (19.0, -44.0, STREET_Z + 5.5)
        target = Vector((-1.0, -2.0, 13.0))
        cam_d.lens = 18
    elif shot == 2:
        cam.location = (-50.0, -70.0, 66.0)
        target = Vector((0.0, 0.0, 5.0))
        cam_d.lens = 30
    elif shot == 3:
        cam.location = (0.3, DY + T + 2.1, 5.3)
        target = Vector((2.6, 9.0, 4.4))
        cam_d.lens = 15
    elif shot == 5:
        # check shot (not delivered): the entrance, sign and stairs from the street
        cam.location = (7.0, -34.0, -2.0)
        target = Vector((0.0, -11.0, 5.0))
        cam_d.lens = 24
    else:
        # game camera ~35 deg above, closer, roof hidden: the whole hall from above
        cam.location = (-7.0, -21.0, 44.0)
        target = Vector((0.0, 2.5, 0.0))
        cam_d.lens = 24
    if os.environ.get('CAM'):   # check views: CAM="x,y,z,tx,ty,tz,lens"
        v = [float(t) for t in os.environ['CAM'].split(',')]
        cam.location, target, cam_d.lens = tuple(v[:3]), Vector(v[3:6]), v[6]
    d = target - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (VERSION, shot)))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if len(sys.argv) >= 3 and sys.argv[1] == 'render':
    render(int(sys.argv[2]))
