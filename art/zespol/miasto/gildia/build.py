"""Guild Hall "Dom Kompanii" (miasto.gildia) for the city of Vaelthorn. One model with a walk-in interior.

The seat of the adventurers' companies: a massive stone ground floor with a wide arched portal, a timber-framed upper
floor with a gallery, a tall slate roof with dormers, a wall of guild banners hanging from the beam over the portal
(plain coloured pennants with simple charges: wolf, raven, oak, axe; no religious signs), a recruitment board and a
trophy courtyard (a dragon skull without any blood, a pair of giant horns). The hall stands on a paved terrace held by
stepped retaining walls; a broad flight of stairs climbs from the street (~8.5 studs lower), the hill rises behind.

Two massings (env VARIANT):
  A  "Dom z wieza": long hall with the ridge along the street, a loggia gallery on the upper floor over the portal,
     three dormers, and a tall square watch tower with an open lookout and a slate spire on the front-left corner.
  B  "Hala pod choragwiami": gable-front hall (ridge towards the street) with a deep projecting roof hood over a
     cantilevered balcony, a great round sun window in the gable, two round stair towers with conical roofs flanking
     the front, and stone buttresses along the sides.

Interior (both): a great hall with a long table and benches, a big fireplace with fire, maps on the walls, the guild
treasury chest on a dais, the guild clerk's desk with ledger and scroll shelves, two cartwheel chandeliers, banners
hanging from the summer beam, timber posts with braces.

Every output mesh is named `<name>__<RobloxMaterial>`. Everything above the ground-floor ceiling (upper walls, gallery,
roof, gables, dormers, ceiling) uses the prefix `dach_` (the game hides those meshes while the player is inside).
Entrance faces -Y (Blender). 1 Blender unit = 1 stud, Z up (GLB exported Y up). Origin: centre of the hall, floor z=0,
terrace z=-0.3, street z=-8.5.

VARIANT=A python3 art/zespol/miasto/gildia/build.py            -> v03a.glb + triangle count (VNUM=01/02 older)
VARIANT=A python3 art/zespol/miasto/gildia/build.py render N   -> also renders shot N (1..4) to v03a_N.png

v2: timber posts and a wall plate on the inner faces of the hall walls, darker night panes inside, wider facade banners
with gold/bone charges and a stronger light on the banner wall, a smaller sun window (B) clear of the roof hood, the
clerk's scroll shelves no longer stand in front of a window. v3: the fireplace is an open firebox (two cheeks, a
lintel, a sooty back plate) so the fire shows from the hall, wider chimneys cover the opening from outside, and the B
head chair stands at the door end so it does not hide the fire. v4 (B): round towers of real coursed blocks (half-block
bond, <= 0.15 proud, soot and moss at the foot), a new dragon skull (teeth, sockets, ridged horns, bone #A89A80) on a dark
plinth, chamfered ashlar retaining walls by the stairs, a 8 x 7+ hearth with a stone hood and soot, framed maps and a
charter, shields over crossed swords / axes, facade dirt (splash band, sill streaks, chimney soot), dimmed and shuttered
windows. VARIANT=B VNUM=04 -> v04b.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = os.environ.get('VARIANT', 'A').upper()
VNUM = os.environ.get('VNUM', '03')
VERSION = 'v%s%s' % (VNUM, os.environ.get('VSUFFIX', VAR.lower()))
rnd = random.Random(23)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


# ---------------------------------------------------------------- scene / materials
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, parts = {}, {}, {}
ROOF = [False]
ROOFMAP = {}
FRAME = [None]       # optional local->world matrix applied to every new mesh (used for the B roof)


def mat(name, color, mesh, rough=0.85, metal=0.0, emit=None, strength=0.0):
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
    return m


# palette: docs/wyglad/STYL.md (direction C)
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('StoneW', '#77746F', 'kamien_sredni__Slate', 0.93)
mat('Mortar', '#4A4845', 'fugi__Slate', 0.97)
mat('Plaster', '#CFC7B6', 'tynk__Plaster', 0.95)
mat('Grime', '#A69E8C', 'tynk_brudny__Plaster', 0.97)
mat('Soot', '#2A2624', 'sadza__Slate', 1.0)
mat('Dirt', '#55504A', 'kamien_brudny__Slate', 0.98)
mat('SkullB', '#A89A80', 'kosc_trofeum__SmoothPlastic', 0.8)
mat('SkullD', '#7E7260', 'kosc_trofeum_ciemna__SmoothPlastic', 0.85)
mat('Tooth', '#C4B89C', 'zeby__SmoothPlastic', 0.7)
mat('GlowDim', '#9A6A3E', 'okna_przygaszone__Neon', 0.6, 0.0, '#9A6A3E', 0.9)
mat('Roof', '#343B47', 'dach__Slate', 0.9)
mat('RoofB', '#2D333D', 'dach_gont__Slate', 0.92)
mat('RoofStrip', '#252A33', 'dach_listwy__Slate', 0.92)
mat('RoofEdge', '#1A1E25', 'dach_okap__Slate', 0.95)
mat('Roof2', '#4B3A35', 'wieza_dach__Slate', 0.9)
# tower / prop roofs that must stay visible when the player is inside (not dach_)
mat('TRoof', '#343B47', 'wieza_lupek__Slate', 0.9)
mat('TRoofB', '#2D333D', 'wieza_gont__Slate', 0.92)
mat('TStrip', '#252A33', 'wieza_listwy__Slate', 0.92)
mat('TEdge', '#1A1E25', 'wieza_okap__Slate', 0.95)
mat('Wood', '#3B2A1F', 'belki__Wood', 0.85)
mat('WoodD', '#2A1E16', 'belki_ciemne__Wood', 0.9)
mat('Furn', '#4E3828', 'meble__Wood', 0.8)
mat('FloorA', '#4A3A2C', 'podloga__WoodPlanks', 0.85)
mat('FloorB', '#3C2F24', 'podloga_ciemna__WoodPlanks', 0.88)
mat('Door', '#2E2017', 'drzwi__WoodPlanks', 0.85)
mat('Shutter', '#2F4652', 'okiennice__WoodPlanks', 0.85)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.55, 0.3)
mat('Iron', '#3A3B40', 'zelazo__Metal', 0.5, 0.6)
mat('Pewter', '#6F6E6C', 'cyna__SmoothPlastic', 0.45, 0.5)
mat('Gold', '#C9A050', 'zloto__SmoothPlastic', 0.35, 0.8)
mat('Bone', '#CFC3A8', 'kosc__SmoothPlastic', 0.75)
mat('BoneD', '#A39678', 'kosc_ciemna__SmoothPlastic', 0.8)
mat('Leather', '#4B3A35', 'skora__Fabric', 0.8)
mat('Paper', '#D8CFB8', 'papier__SmoothPlastic', 0.9)
mat('PaperD', '#B9AC8E', 'papier_stary__SmoothPlastic', 0.9)
mat('Ink', '#3A3430', 'atrament__SmoothPlastic', 0.9)
mat('Wax', '#E9E2D0', 'swiece__SmoothPlastic', 0.6)
mat('Seal', '#8E3A2A', 'pieczec__SmoothPlastic', 0.6)
mat('MapSea', '#4E6A72', 'mapa_morze__SmoothPlastic', 0.9)
mat('MapLand', '#8E9A6A', 'mapa_lad__SmoothPlastic', 0.9)
mat('Leaf', '#2B4C35', 'liscie__SmoothPlastic', 0.8)
mat('FlowerR', '#B5524A', 'kwiaty__SmoothPlastic', 0.7)
mat('Grass', '#557A45', 'trawa__Grass', 0.97)
mat('Earth', '#5F5242', 'ziemia__Ground', 1.0)
mat('Rock', '#5C6168', 'skala__Rock', 0.95)
mat('Moss', '#3F6136', 'mech__Grass', 1.0)
mat('Cobble', '#7E7B76', 'bruk__Cobblestone', 0.95)
mat('CobbleD', '#6A6763', 'bruk_ciemny__Cobblestone', 0.96)
mat('Glow', '#FFB35C', 'okna__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Flame', '#FFB35C', 'swiatlo__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Ember', '#FF7A30', 'zar__Neon', 0.5, 0.0, '#FF7A30', 1.6)
mat('Core', '#FFD08A', 'ogien__Neon', 0.3, 0.0, '#FFD08A', 1.3)
mat('HallP', '#CDBFA3', 'tynk_sala__Plaster', 0.95)
mat('HallGrime', '#5C4F40', 'tynk_sala_brud__Plaster', 0.98)
mat('Night', '#161B26', 'szyby_noc__SmoothPlastic', 0.35)
mat('DarkGlass', '#1E2433', 'szyby_ciemne__SmoothPlastic', 0.25)
# guild banners (muted, inside the palette's saturation; charges in gold or bone)
mat('BanRed', '#7A2E26', 'choragiew_czerwona__Fabric', 0.95)
mat('BanBlue', '#1E2A44', 'choragiew_granatowa__Fabric', 0.95)
mat('BanGreen', '#2B4C35', 'choragiew_zielona__Fabric', 0.95)
mat('BanOchre', '#7A6030', 'choragiew_ochra__Fabric', 0.95)
mat('BanPlum', '#43304A', 'choragiew_sliwka__Fabric', 0.95)
mat('BanTeal', '#2F4652', 'choragiew_morska__Fabric', 0.95)
mat('RugA', '#5A2A24', 'dywan__Fabric', 0.97)
mat('RugB', '#2A3550', 'dywan_granat__Fabric', 0.97)


def link(bm, m, name='p'):
    if ROOF[0]:
        if m not in ROOFMAP:
            nk = 'R_' + m
            MATS[nk], MESH[nk], parts[nk] = MATS[m], 'dach_' + MESH[m].replace('dach_', ''), []
            ROOFMAP[m] = nk
        m = ROOFMAP[m]
    if FRAME[0] is not None:
        bmesh.ops.transform(bm, matrix=FRAME[0], verts=bm.verts)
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


def bb(x0, x1, y0, y1, z0, z1, m, bevel=0.0, drop=()):
    return cbox((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=bevel, drop=drop)


def cyl(r, h, loc, m, segs=8, r2=None, rot=(0, 0, 0), caps=True, bottom=True, scale=(1, 1, 1)):
    """Cylinder / cone of height h along local z, base at loc (r2 = top radius, 0 = point)."""
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=max(r2, 0.0001), depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    if caps and not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    xform(bm, loc, rot, scale)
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


def quad(pts, m, face=None):
    """Flat polygon; with `face` (a direction) the winding is flipped so the normal points along it."""
    if face is not None:
        P = [Vector(p) for p in pts]
        nrm = (P[1] - P[0]).cross(P[2] - P[0])
        if nrm.dot(Vector(face)) < 0:
            pts = list(pts)[::-1]
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new(vs)
    return link(bm, m)


def seg_between(p0, p1, r, m, segs=5, r2=None, caps=True):
    d = Vector(p1) - Vector(p0)
    bm = bmesh.new()
    rr2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=max(rr2, 0.0001),
                          depth=d.length)
    bmesh.ops.translate(bm, vec=(0, 0, d.length / 2), verts=bm.verts)
    M = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return link(bm, m)


def beam3(p0, p1, w, h, m):
    d = Vector(p1) - Vector(p0)
    c = (Vector(p0) + Vector(p1)) / 2
    yaw = math.atan2(d.y, d.x)
    pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
    return cbox((d.length, w, h), tuple(c), m, rot=(0, pitch, yaw))


def curve_chain(pts, r0, r1, m, segs=6):
    """Tapered tube along a polyline (horns, tusks)."""
    n = len(pts) - 1
    for i in range(n):
        ra = r0 + (r1 - r0) * i / n
        rb = r0 + (r1 - r0) * (i + 1) / n
        seg_between(pts[i], pts[i + 1], ra, m, segs=segs, r2=rb, caps=(i == n - 1))


def arc_block(cx, cy, r, a0, a1, z0, z1, m, cols=2):
    """Curved stone block face on a round tower: outer face only (cols quads), the mortar core shows in the joints."""
    bm = bmesh.new()
    lo, hi = [], []
    for i in range(cols + 1):
        a = a0 + (a1 - a0) * i / cols
        lo.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z0)))
        hi.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z1)))
    for i in range(cols):
        bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
    return link(bm, m)


# ================================================================ variant parameters
if VAR == 'A':
    HX, HY = 18.0, 12.0          # half outer size of the hall
    Z1, Z2 = 12.5, 20.5          # top of the stone ground floor, top of the upper walls (eave plate)
    LOGGIA = 3.5                 # upper front wall set back for the gallery
else:
    HX, HY = 14.0, 17.0
    Z1, Z2 = 12.5, 19.5
    LOGGIA = 0.0
T = 1.2                          # wall thickness
CX, CY = 0.0, 0.0
PLAT = -0.3                      # terrace top
FRONT = -HY
COURT = 14.0                     # depth of the front courtyard
CY0 = FRONT - COURT              # courtyard front edge (top of the stairs)
XC = HX + (9.5 if VAR == 'A' else 6.5)   # courtyard half width
STREET = -8.5
STAIR_N, STAIR_RUN, STAIR_X = 12, 0.95, 5.0
STAIR_BOT = CY0 - STAIR_N * STAIR_RUN
YARD = HY + 5.0                  # back retaining wall
IX0, IX1, IY0, IY1 = -HX + T, HX - T, -HY + T, HY - T   # inner faces
DOOR_W, SPRING = 6.0, 8.0        # portal: 6 wide, arch springs at 8, crown at 11
ARCH_R = DOOR_W / 2
lights = []                      # the game's PointLights: (pos, watts for the render, colour)
WARM = (1.0, 186 / 255, 110 / 255)
FIRE = (1.0, 150 / 255, 80 / 255)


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
    cuts = sorted((a, b) for a, b, hz0, hz1 in holes if hz0 < zb - 1e-3 and hz1 > za + 1e-3)
    out, cur = [], u0
    for a, b in cuts:
        if a > cur + 0.05:
            out.append((cur, min(a, u1)))
        cur = max(cur, b)
    if u1 > cur + 0.05:
        out.append((cur, u1))
    return out


HALL_BANDS = ((-1.0, 1.0, 'HallGrime'), (1.0, 3.6, 'Furn'), (3.6, 99.0, 'HallP'))


def wall(rot, d, u0, u1, z0, z1, holes, m, bands=HALL_BANDS, skin=None, t=T):
    """Wall body; the inner face gets thin skins in horizontal bands (none if bands is empty)."""
    cuts = sorted(set([u0, u1] + [x for a, b, _, _ in holes for x in (a, b) if u0 < x < u1]))

    def piece(ua, ub, za, zb):
        wbox(rot, ua, ub, -d, -d + t, za, zb, m, drop=(('+y',) + (('-z',) if za < -0.5 else ())) if bands else ())
        sa, sb = (max(ua, skin[0]), min(ub, skin[1])) if skin else (ua, ub)
        if sb - sa < 0.05:
            return
        for b0, b1, bm_ in bands:
            lo, hi = max(za, b0, 0.0), min(zb, b1)
            if hi > lo + 0.01:
                wbox(rot, sa, sb, -d + t - 0.01, -d + t + (0.12 if bm_ == 'Furn' else 0.04), lo, hi, bm_,
                     drop=('-y',) if bm_ == 'Furn' else ('-y', '-x', '+x', '-z', '+z'))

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


def masonry(rot, d, u0, u1, z0, z1, holes, seed, full=True, row=1.3, piece=2.7, moss_to=-99.0, prob=0.5, dirt_to=-99.0):
    """Proud stone blocks on the outer face of a wall: staggered courses in three tones (full) or a sparse scatter."""
    r = random.Random(seed)
    z, ri = z0, 0
    while z < z1 - 0.2:
        rh = min(row * r.uniform(0.9, 1.1), z1 - z)
        if z1 - (z + rh) < 0.4:
            rh = z1 - z
        u = u0 - (piece * 0.5 if ri % 2 else 0.0)
        while u < u1 - 0.1:
            w = piece * r.uniform(0.75, 1.25)
            a, b = max(u, u0), min(u + w, u1)
            u += w
            if b - a < 0.5:
                continue
            if not full and r.random() > prob:
                continue
            for sa, sb in free_spans(a, b, [(h[0] - 0.12, h[1] + 0.12, h[2] - 0.12, h[3] + 0.12) for h in holes],
                                     z, z + rh):
                if sb - sa < 0.45:
                    continue
                tone = ('StoneM', 'StoneW', 'StoneL', 'StoneM', 'StoneD')[r.randrange(5)]
                if z < moss_to and r.random() < 0.45:
                    tone = 'Moss' if r.random() < 0.4 else 'StoneD'
                elif z < dirt_to and r.random() < 0.7:
                    tone = 'Dirt'
                pr = r.uniform(0.1, 0.22)
                wbox(rot, sa + 0.07, sb - 0.07, -d - pr, -d + 0.02, z + 0.07, z + rh - 0.07, tone, drop=('+y', '-z'))
        z += rh
        ri += 1


def quoins(x, y, sx, sy, z0, z1, seed, size=1.3):
    """Alternating long/short corner stones on an outer corner (sx, sy = outward signs)."""
    r = random.Random(seed)
    z, k = z0, 0
    while z < z1 - 0.3:
        h = min(size * r.uniform(0.9, 1.1), z1 - z)
        la, lb = (2.2, 1.2) if k % 2 == 0 else (1.2, 2.2)
        tone = ('StoneL', 'StoneM')[k % 2]
        bb(min(x, x - sx * la), max(x, x - sx * la), min(y, y + sy * 0.35), max(y, y + sy * 0.35), z + 0.06, z + h - 0.06,
           tone, drop=('-z', '+z'))
        bb(min(x, x + sx * 0.35), max(x, x + sx * 0.35), min(y, y - sy * lb), max(y, y - sy * lb), z + 0.06, z + h - 0.06,
           tone, drop=('-z', '+z'))
        z += h
        k += 1


def framing(rot, d, u0, u1, z0, z1, holes, rails, step=3.2, bw=0.5, proud=0.22, braces=True, corner=0.75, seed=0):
    """Timber frame on the outer face of a wall: posts, plates, rails and braces."""
    v0, v1 = -d - proud, -d + 0.02
    m = 'Wood'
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
        if any(a - bw < mid < b + bw for a, b, _, _ in holes):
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
                pd = dw + (('-z',) if s0 == z0 else ()) + (('+z',) if s1 == z1 else ())
                wbox(rot, x - w / 2, x + w / 2, v0, v1 + (0.04 if w == corner else 0), s0, s1, m, drop=pd)
    levels = [(z0, z0 + bw)] + [(zr, zr + bw * 0.85) for zr in rails] + [(z1 - bw, z1)]
    for za, zb in levels:
        for a, b in free_spans(u0, u1, holes, za, zb):
            rd = dw + (('-x',) if a > u0 + 0.1 else ()) + (('+x',) if b < u1 - 0.1 else ())
            wbox(rot, a, b, v0 - 0.03, v1, za, zb, m, drop=rd)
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
            if rails and z1 - bw - (zB + bw) > 1.0:
                zc, zd = zB + bw * 0.85, z1 - bw
                a, b = ((pl, zd), (ql, zc)) if side > 0 else ((pl, zc), (ql, zd))
                wbeam(rot, a, b, v0 + 0.02, v1 - 0.02, bw * 0.7, m, drop=dw + ('-x', '+x'))


def window(rot, d, u, zb, w, h, lit, shutters=True, inner=True, stone=False, t=T, streak_v=None):
    """Glazing in a wall hole: warm (or dark) outer pane, cool night pane inside, bars, sill, shutters or stone frame."""
    vo, vi = -d + 0.3, -d + 0.42
    a, b = u - w / 2, u + w / 2
    # v4: lit may be True / False / 'dim' (a weak, low light) / 'closed' (shutters shut over the glass)
    quad((L(rot, a, vo, zb), L(rot, b, vo, zb), L(rot, b, vo, zb + h), L(rot, a, vo, zb + h)),
         'GlowDim' if lit == 'dim' else ('DarkGlass' if lit in (False, 'closed') else 'Glow'))
    if lit == 'closed':
        for (s0, s1) in ((a, u - 0.03), (u + 0.03, b)):
            wbox(rot, s0, s1, -d + 0.02, -d + 0.26, zb, zb + h, 'Shutter', drop=('+y', '-z', '+z', '-x', '+x'))
            for f in (0.2, 0.8):
                wbox(rot, s0 + 0.08, s1 - 0.08, -d - 0.04, -d + 0.02, zb + h * f - 0.1, zb + h * f + 0.1, 'Iron',
                     drop=('+y',))
        wbox(rot, u - 0.08, u + 0.08, -d - 0.06, -d + 0.02, zb + h * 0.45, zb + h * 0.55, 'Iron', drop=('+y',))
        shutters = False
    # rain streaks from the sill down the wall (dirt on stone, grime on plaster)
    rs = random.Random(int(u * 31 + zb * 7 + rot * 13))
    sv = -d - (streak_v if streak_v is not None else (0.24 if stone else 0.03))
    s_top = zb - (0.45 if stone else 0.28)
    for k in range(2 if w < 2.5 else 3):
        uc = a + w * (k + 0.5) / (2 if w < 2.5 else 3) + rs.uniform(-0.2, 0.2)
        ww, ln = rs.uniform(0.25, 0.45), rs.uniform(1.0, 2.2) if stone else rs.uniform(0.6, 1.0)
        quad((L(rot, uc - ww, sv, s_top), L(rot, uc - ww * 0.25, sv, s_top - ln), L(rot, uc + ww * 0.25, sv, s_top - ln),
              L(rot, uc + ww, sv, s_top))[::-1], 'Dirt' if stone else 'Grime')
    if inner:
        quad((L(rot, a, vi, zb + h), L(rot, b, vi, zb + h), L(rot, b, vi, zb), L(rot, a, vi, zb)), 'Night')
    wbox(rot, u - 0.1, u + 0.1, vo - 0.16, vo, zb, zb + h, 'WoodD', drop=('+y', '-z', '+z'))
    for f in ((0.62,) if h < 4.5 else (0.38, 0.72)):
        wbox(rot, a, b, vo - 0.16, vo, zb + h * f - 0.09, zb + h * f + 0.09, 'WoodD', drop=('+y', '-x', '+x'))
    if stone:
        # stone sill, jambs and a lintel with a small keystone
        wbox(rot, a - 0.5, b + 0.5, -d - 0.5, -d + 0.3, zb - 0.45, zb, 'StoneL', drop=('+y',))
        for e in (a - 0.45, b):
            wbox(rot, e, e + 0.45, -d - 0.3, -d + 0.02, zb, zb + h, 'StoneL', drop=('+y',))
        wbox(rot, a - 0.6, b + 0.6, -d - 0.35, -d + 0.02, zb + h, zb + h + 0.7, 'StoneL', drop=('+y',))
        wbox(rot, u - 0.35, u + 0.35, -d - 0.5, -d + 0.02, zb + h - 0.1, zb + h + 0.9, 'StoneM', drop=('+y',))
    else:
        wbox(rot, a - 0.35, b + 0.35, -d - 0.55, -d + 0.3, zb - 0.28, zb, 'Wood')
    if inner:
        wbox(rot, a - 0.1, b + 0.1, -d + t - 0.05, -d + t + 0.3, zb - 0.22, zb, 'Furn')
    if shutters:
        sw = w / 2 + 0.05
        for sgn, edge in ((-1, a - (0.5 if stone else 0.35)), (1, b + (0.5 if stone else 0.35))):
            s0, s1 = (edge - sw, edge) if sgn < 0 else (edge, edge + sw)
            wbox(rot, s0, s1, -d - 0.5, -d - 0.32, zb - 0.05, zb + h + 0.05, 'Shutter', drop=('+y',))


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ================================================================ terrain
def g(x, y):
    """Natural ground: street in front, slope up to the hall, hill behind."""
    n = 0.35 * math.sin(0.27 * x + 0.7) * math.cos(0.23 * y) + 0.22 * math.sin(0.41 * y + 0.37 * x + 1.3)
    if y < STAIR_BOT - 1.5:
        base = STREET - 0.03 * (STAIR_BOT - 1.5 - y)
        n *= 0.25
    elif y < HY:
        base = STREET + 8.3 * smooth((y - (STAIR_BOT - 1.5)) / (HY - STAIR_BOT + 1.5)) ** 0.8
    elif y < YARD:
        base = -0.3 + 0.3 * smooth((y - HY) / 3)
        n *= 0.3
    else:
        base = 4.8 + 0.12 * (y - YARD) if abs(x) < XC else 0.0 + 4.8 * smooth((y - HY) / 8) + 0.12 * max(0, y - YARD)
    # rocky knoll on the right of the courtyard, lower ground on the left (the street bends round the hall)
    base += 2.2 * math.exp(-(((x - (XC + 7)) / 6.0) ** 2 + ((y - (FRONT - 3)) / 7.0) ** 2))
    base -= 0.04 * x
    return base + n


def in_house(x, y, pad=0.0):
    return -HX - pad < x < HX + pad and -HY - pad < y < HY + pad


def in_plat(x, y):
    return -XC < x < XC and CY0 < y < FRONT + 0.5


def in_side_plat(x, y):
    """Narrow paved walks along both sides of the hall (to the back yard)."""
    return (-XC < x < -HX or HX < x < XC) and FRONT <= y < YARD


def in_stairs(x, y):
    return abs(x) < STAIR_X + 1.2 and STAIR_BOT - 0.3 < y < CY0 + 0.1


def ground_h(x, y):
    if in_house(x, y, -0.3):
        return -1.0
    if in_plat(x, y) or in_side_plat(x, y):
        return PLAT - 0.3
    if in_stairs(x, y):
        return STREET - 0.5
    if HY <= y < YARD and abs(x) < XC:
        return g(x, y)
    return g(x, y)


_sec('terrain')
GX = sorted(set([float(v) for v in range(-36, 37, 5)] + [-XC - 0.6, -XC + 0.6, XC - 0.6, XC + 0.6,
                                                       -STAIR_X - 1.4, STAIR_X + 1.4, -HX - 0.5, HX + 0.5]))
GY = sorted(set([float(v) for v in range(int(STAIR_BOT) - 8, int(YARD) + 14, 5)]
                + [CY0 - 0.6, CY0 + 0.6, STAIR_BOT - 0.4, YARD - 0.6, YARD + 0.6, HY + 0.5]))
EARTH = lambda x, y: (abs(x) < STAIR_X + 2.0 and STAIR_BOT - 3.0 < y < STAIR_BOT) or (abs(x) < XC and HY < y < YARD)
bm_g, bm_e = bmesh.new(), bmesh.new()
for i in range(len(GX) - 1):
    for j in range(len(GY) - 1):
        x0, x1, y0, y1 = GX[i], GX[i + 1], GY[j], GY[j + 1]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if in_house(cx, cy, -0.6) or (in_plat(cx, cy) or in_side_plat(cx, cy)) and abs(abs(cx) - XC) > 1.0 \
                and abs(cy - CY0) > 1.0:
            continue
        if in_stairs(cx, cy):
            continue
        tgt = bm_e if EARTH(cx, cy) else bm_g
        vs = [tgt.verts.new((x, y, ground_h(x, y))) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        tgt.faces.new(vs)
link(bm_g, 'Grass')
link(bm_e, 'Earth')


def stone_run(p0, p1, out, zlo, ztop, thick=1.2, seed=0, piece=4.2, row=1.5, cap=True):
    """Stepped retaining wall from p0 to p1 (world xy), `out` = outward normal; core in mortar + proud block courses."""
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
        cc = c - out * (thick / 2)
        cbox((pw + 0.02, thick, top - lo), (cc.x, cc.y, (top + lo) / 2), 'Mortar', rot=(0, 0, yaw),
             drop=('-z', back, '+z') if cap else ('-z', back))
        rows = max(1, round((top - lo - 0.1) / row))
        rh = (top - lo) / rows
        for ri in range(rows):
            z = lo + ri * rh
            splits = [0.0, 1.0] if (ri + k) % 3 != 0 else [0.0, r.uniform(0.35, 0.65), 1.0]
            for a, b in zip(splits, splits[1:]):
                L0, L1 = (a - 0.5) * pw, (b - 0.5) * pw
                mid = c + dirv * ((L0 + L1) / 2) + out * r.uniform(0.04, 0.12)
                mm = ('StoneM', 'StoneW', 'StoneD', 'StoneL')[r.randrange(4)]
                if ri == 0 and rows > 2:
                    mm = 'Moss' if r.random() < 0.35 else 'StoneD'
                cbox((L1 - L0 - 0.14, 0.3, rh - 0.13), (mid.x, mid.y, z + rh / 2), mm, rot=(0, 0, yaw),
                     drop=('-z', back, '-x', '+x') if ri < rows - 1 else ('-z', back))
        if cap:
            cc = c - out * (thick / 2 - 0.1)
            cbox((pw - 0.06, thick + 0.35, 0.32), (cc.x, cc.y, top + 0.16), 'StoneL', rot=(0, 0, yaw), drop=('-z',))


def chamfer_block(c, yaw, ln, ht, pr, ch, m):
    """Ashlar block face: a chamfered frustum standing `pr` proud of a wall plane (local -y outwards), back open."""
    bm = bmesh.new()
    hx, hz = ln / 2, ht / 2
    ring = [bm.verts.new(p) for p in ((-hx, 0, -hz), (hx, 0, -hz), (hx, 0, hz), (-hx, 0, hz))]
    face = [bm.verts.new(p) for p in ((-hx + ch, -pr, -hz + ch), (hx - ch, -pr, -hz + ch), (hx - ch, -pr, hz - ch),
                                      (-hx + ch, -pr, hz - ch))]
    bm.faces.new(face[::-1])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((ring[i], ring[j], face[j], face[i])[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    xform(bm, c, (0, 0, yaw))
    return link(bm, m)


def ashlar_run(x0, x1, y, zlo, ztop, seed=0, bl=1.5, bh=0.8):
    """v4 retaining wall facing -y (the street): a mortar core with coursed ashlar blocks ~1.5 x 0.8, three tones,
    0.1 chamfers, mossy and dirty along the ground, and a cap of long slabs."""
    r = random.Random(seed)
    xs = [x0 + (x1 - x0) * i / 12 for i in range(13)]
    lo = min(zlo(x, y - 0.9) for x in xs) - 0.6
    bb(x0, x1, y - 0.05, y + 1.2, lo, ztop, 'Mortar', drop=('-z', '+y', '+z'))
    z, row = ztop - 0.02, 0
    while z - bh > lo:
        zb_ = z - bh
        x = x0 - (bl * 0.5 if row % 2 else 0.0)
        while x < x1 - 0.2:
            w = bl * r.uniform(0.8, 1.25)
            a, b = max(x, x0), min(x + w, x1)
            x += w
            if b - a < 0.45:
                continue
            gz = zlo((a + b) / 2, y - 0.9)
            if z < gz - 0.1:
                continue
            tone = ('StoneM', 'StoneW', 'StoneL')[r.randrange(3)]
            if zb_ < gz + 0.9:
                q = r.random()
                tone = 'Moss' if q < 0.4 else ('Dirt' if q < 0.75 else tone)
            elif zb_ < gz + 1.7 and r.random() < 0.3:
                tone = 'Dirt'
            chamfer_block(((a + b) / 2, y - 0.05, zb_ + bh / 2), 0.0, b - a - 0.08, bh - 0.08,
                          0.1 + r.uniform(0.0, 0.06), 0.1, tone)
        z = zb_
        row += 1
    n = max(1, round((x1 - x0) / 2.4))
    for i in range(n):
        a = x0 + (x1 - x0) * i / n
        b = x0 + (x1 - x0) * (i + 1) / n
        bb(a + 0.03, b - 0.03, y - 0.35, y + 1.2, ztop, ztop + 0.34, ('StoneL', 'StoneM')[i % 2], drop=('-z',))
    for i in range(4):
        xx = x0 + (x1 - x0) * (i + 0.3 + r.uniform(-0.2, 0.2)) / 4
        ico(r.uniform(0.5, 0.75), (xx, y - 0.45, zlo(xx, y - 0.9) + 0.05), 'Moss' if i % 2 else 'Grass', sub=0,
            scale=(1.6, 0.8, 0.5), jitter=0.2, seed=seed * 10 + i)


_sec('terrace, retaining walls, stairs')
PAR = PLAT + 1.0
outside = lambda x, y: g(x, y)
ashlar_run(-XC, -STAIR_X - 1.2, CY0, outside, PAR, seed=1)
ashlar_run(STAIR_X + 1.2, XC, CY0, outside, PAR, seed=2)
stone_run((-XC, YARD), (-XC, CY0), (-1, 0), outside, lambda x, y: max(PAR, g(x - 1.0, y) + 0.5), seed=3, piece=5.2)
stone_run((XC, CY0), (XC, YARD), (1, 0), outside, lambda x, y: max(PAR, g(x + 1.0, y) + 0.5), seed=4, piece=5.2)
# back yard wall holding the hill
stone_run((XC, YARD), (-XC, YARD), (0, -1), lambda x, y: PLAT, lambda x, y: g(x, y + 1.2) + 0.6, seed=5, piece=4.4)
# terrace paving: big slab, darker cobble border and a flagstone path from the stairs to the portal
bb(-XC, XC, CY0, FRONT + 0.4, PLAT - 0.5, PLAT, 'Cobble', drop=('-z',))
for sx in (-1, 1):
    bb(min(sx * HX, sx * XC), max(sx * HX, sx * XC), FRONT + 0.4, YARD, PLAT - 0.5, PLAT, 'Cobble', drop=('-z',))
bb(-XC, XC, HY, YARD, PLAT - 0.5, PLAT - 0.05, 'Earth', drop=('-z',))
for k in range(int(COURT / 1.4)):
    y = CY0 + 0.4 + k * 1.4
    w = 2.6 + rnd.uniform(-0.15, 0.15)
    bb(-w, w, y, y + 1.25, PLAT - 0.1, PLAT + 0.06, ('StoneL', 'StoneM', 'StoneW')[k % 3], drop=('-z',))
for (x0, x1) in ((-XC, -3.2), (3.2, XC)):        # paving joints (darker strips) across the courtyard
    for k in range(2):
        y = CY0 + 2.5 + k * 3.2
        bb(x0 + 0.3, x1 - 0.3, y, y + 0.25, PLAT - 0.1, PLAT + 0.02, 'CobbleD', drop=('-z',))
# grand stairs down to the street, stone cheeks with a stepped top
for k in range(1, STAIR_N + 1):
    top = PLAT - k * (PLAT - STREET) / STAIR_N
    y1 = CY0 - (k - 1) * STAIR_RUN
    y0 = y1 - STAIR_RUN - 0.1
    bb(-STAIR_X + rnd.uniform(-0.05, 0.05), STAIR_X + rnd.uniform(-0.05, 0.05), y0, y1, STREET - 1.0, top,
       ('StoneL', 'StoneM', 'StoneW')[k % 3], drop=('-z',))
    for sx in (-1, 1):
        cx = sx * (STAIR_X + 0.6)
        bb(cx - 0.6, cx + 0.6, y0, y1 + 0.05, STREET - 1.0, top + 1.0, 'StoneM' if k % 3 else 'StoneD', drop=('-z',))


def post_lantern(x, y, z, h=4.2):
    cbox((0.7, 0.7, 0.6), (x, y, z + 0.3), 'StoneD')
    cyl(0.15, h, (x, y, z + 0.6), 'Metal', segs=6)
    cbox((0.8, 0.8, 0.12), (x, y, z + h + 0.6), 'Metal')
    cbox((0.6, 0.6, 0.9), (x, y, z + h + 1.1), 'Flame')
    for sx in (-1, 1):
        for sy in (-1, 1):
            cbox((0.08, 0.08, 0.9), (x + sx * 0.32, y + sy * 0.32, z + h + 1.1), 'Metal')
    cyl(0.6, 0.55, (x, y, z + h + 1.55), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))


for sx in (-1, 1):
    post_lantern(sx * (STAIR_X + 0.6), STAIR_BOT + 0.6, STREET + 0.9)
lights.append(((0.0, STAIR_BOT + 0.6, STREET + 6.5), 500.0, WARM))       # stairs foot lanterns (one light)


# ================================================================ hall walls
_sec('hall walls (stone ground floor)')
LOW = dict(zb=3.0, h=5.6, w=2.6)
TCLIP = HX - 4.1          # B: |x| beyond this on the front face is inside the round towers
UPW = dict(zb=Z1 + 1.6, h=3.8, w=2.4)
if VAR == 'A':
    walls = {
        'front': dict(rot=0.0, d=HY, u=(-HX, HX), win=[(-13.0, True), (-8.2, True), (8.2, True), (13.0, False)]),
        'back': dict(rot=math.pi, d=HY, u=(-HX, HX), win=[(-12.0, True), (-4.0, False), (4.0, True), (12.0, True)]),
        'left': dict(rot=-math.pi / 2, d=HX, u=(-HY, HY), win=[(-4.0, True), (4.0, True)]),
        'right': dict(rot=math.pi / 2, d=HX, u=(-HY, HY), win=[(7.0, True)]),
    }
    FIRE_WALL = 'right'
else:
    walls = {
        'front': dict(rot=0.0, d=HY, u=(-HX, HX), win=[(-8.8, 'dim'), (8.8, True)]),
        'back': dict(rot=math.pi, d=HY, u=(-HX, HX), win=[(-9.0, True), (9.0, False)]),
        'left': dict(rot=-math.pi / 2, d=HX, u=(-HY, HY), win=[(-11.0, True), (-3.6, True), (3.6, False),
                                                                (11.0, True)]),
        'right': dict(rot=math.pi / 2, d=HX, u=(-HY, HY), win=[(-3.6, False), (3.6, True), (11.0, True)]),
    }
    FIRE_WALL = 'back'
FIRE_W, FIRE_H = 5.6, 4.8


def holes_for(k, spec, W=LOW):
    out = [(u - W['w'] / 2, u + W['w'] / 2, W['zb'], W['zb'] + W['h']) for u, lit in spec['win']]
    if k == 'front' and W is LOW:
        out.append((-DOOR_W / 2, DOOR_W / 2, -0.6, SPRING + ARCH_R))
    if k == FIRE_WALL and W is LOW:
        out.append((-FIRE_W / 2, FIRE_W / 2, -0.6, FIRE_H))
    return out


def body_range(k, spec):
    u0, u1 = spec['u']
    if k in ('front', 'back'):
        return u0, u1
    return u0 + T, u1 - T


for k, spec in walls.items():
    holes = holes_for(k, spec)
    u0, u1 = body_range(k, spec)
    full = k == 'front'
    wall(spec['rot'], spec['d'], u0, u1, -1.2, Z1, holes, 'Mortar' if full else 'StoneM',
         skin=(spec['u'][0] + T, spec['u'][1] - T))
    mu0, mu1 = spec['u']
    if VAR == 'B':      # v4: skip the stretches hidden inside the round towers at the front corners
        if k == 'front':
            mu0, mu1 = -TCLIP, TCLIP
        elif k == 'left':
            mu1 = -FRONT - 5.0
        elif k == 'right':
            mu0 = FRONT + 5.0
    masonry(spec['rot'], spec['d'], mu0, mu1, -1.0, Z1 - 0.9, holes, seed=sum(map(ord, k)) * 7,
            full=full, moss_to=1.6, prob=0.25 if k == 'back' else 0.4, piece=3.2 if k == 'front' else 3.6, row=1.35 if k == 'front' else 1.5,
            dirt_to=2.4)
    if not full:       # v4: splash-dirt band (1.5 studs) over the plinth on the plain stone walls
        for a, b in free_spans(spec['u'][0] - 0.5, spec['u'][1] + 0.5, holes, 0.9, 2.4):
            wbox(spec['rot'], a, b, -spec['d'] - 0.04, -spec['d'] + 0.02, 0.9, 2.4, 'Dirt',
                 drop=('+y', '-z', '+z', '-x', '+x'))
    # plinth course (a proud dark band at the foot) and a moulded string course at the top of the stone storey
    for a, b in free_spans(spec['u'][0] - 0.5, spec['u'][1] + 0.5, holes, -1.0, 1.0):
        wbox(spec['rot'], a, b, -spec['d'] - 0.5, -spec['d'] + 0.02, -1.4, 0.9, 'StoneD', drop=('+y',))
    wbox(spec['rot'], spec['u'][0] - 0.45, spec['u'][1] + 0.45, -spec['d'] - 0.45, -spec['d'] + 0.02, Z1 - 0.9, Z1,
         'StoneL', drop=('+y',))
    for u, lit in spec['win']:
        window(spec['rot'], spec['d'], u, LOW['zb'], LOW['w'], LOW['h'], lit, shutters=False, stone=True,
               streak_v=0.24 if full else 0.05)

def inner_posts(rot, d, u0, u1, holes, step=4.6):
    """Timber posts on the inner face of the stone walls, from the wainscot to the ceiling, plus a wall plate."""
    n = max(1, int((u1 - u0) / step))
    for i in range(1, n):
        u = u0 + (u1 - u0) * i / n
        if any(a - 0.5 < u < b + 0.5 for a, b, hz0, hz1 in holes):
            continue
        wbox(rot, u - 0.32, u + 0.32, -d + T + 0.1, -d + T + 0.45, 3.6, Z1 - 0.4, 'Wood', drop=('-y', '-z', '+z'))
        wbox(rot, u - 0.45, u + 0.45, -d + T + 0.1, -d + T + 0.6, 3.3, 3.75, 'WoodD', drop=('-y', '-z'))
    wbox(rot, u0, u1, -d + T + 0.03, -d + T + 0.5, Z1 - 1.0, Z1 - 0.4, 'WoodD', drop=('-y', '+z', '-x', '+x'))

for sx in (-1, 1):
    for sy in (-1, 1):
        if VAR == 'B' and sy < 0:
            continue        # v4: the front corners are inside the round towers
        quoins(sx * (HX + 0.25), sy * (HY + 0.25), sx, sy, -0.9, Z1 - 0.9, seed=7 + sx + 3 * sy)

# portal: arch infill (spandrels), voussoirs with a big keystone, deep reveals, fanlight, open doors
_sec('portal')
ARC_N = 12
yF = -HY
for sx in (-1, 1):
    pts = [(sx * ARCH_R, SPRING)]
    for i in range(1, 7):
        a = math.pi / 2 * i / 6
        pts.append((sx * ARCH_R * math.cos(a), SPRING + ARCH_R * math.sin(a)))
    pts.append((sx * ARCH_R, SPRING + ARCH_R))
    prism(pts, T, (0, yF + T / 2, 0), 'Mortar')
for i in range(ARC_N):
    a0, a1 = math.pi * i / ARC_N, math.pi * (i + 1) / ARC_N
    ro = ARCH_R + (1.7 if i in (ARC_N // 2 - 1, ARC_N // 2) else 1.25)
    ri = ARCH_R - 0.05
    pts = [(ri * math.cos(a0), SPRING + ri * math.sin(a0)), (ro * math.cos(a0), SPRING + ro * math.sin(a0)),
           (ro * math.cos(a1), SPRING + ro * math.sin(a1)), (ri * math.cos(a1), SPRING + ri * math.sin(a1))]
    prism(pts, 0.35, (0, yF - 0.17, 0), ('StoneL', 'StoneM')[i % 2])
# keystone with the guild crest (a gold lozenge with a five-point star cut as a raised boss)
bb(-0.75, 0.75, yF - 0.6, yF + 0.02, SPRING + ARCH_R - 0.2, SPRING + ARCH_R + 2.0, 'StoneL')
cbox((0.9, 0.12, 0.9), (0, yF - 0.66, SPRING + ARCH_R + 0.9), 'Gold', rot=(0, math.pi / 4, 0))
# arch soffit (the inside of the arch, through the wall thickness)
for i in range(ARC_N):
    a0, a1 = math.pi * i / ARC_N, math.pi * (i + 1) / ARC_N
    p0 = (ARCH_R * math.cos(a0), SPRING + ARCH_R * math.sin(a0))
    p1 = (ARCH_R * math.cos(a1), SPRING + ARCH_R * math.sin(a1))
    quad(((p0[0], yF, p0[1]), (p0[0], yF + T, p0[1]), (p1[0], yF + T, p1[1]), (p1[0], yF, p1[1])), 'StoneM')
# jambs: big stone blocks alternating, a plinth and impost blocks at the spring line
for sx in (-1, 1):
    z, k = -0.3, 0
    while z < SPRING - 0.2:
        h = 1.35
        w = 1.4 if k % 2 == 0 else 0.9
        bb(min(sx * ARCH_R, sx * (ARCH_R + w)), max(sx * ARCH_R, sx * (ARCH_R + w)), yF - 0.4, yF + 0.02,
           z + 0.05, min(z + h, SPRING) - 0.05, ('StoneL', 'StoneM')[k % 2])
        z += h
        k += 1
    bb(min(sx * (ARCH_R - 0.3), sx * (ARCH_R + 1.8)), max(sx * (ARCH_R - 0.3), sx * (ARCH_R + 1.8)), yF - 0.65,
       yF + 0.02, SPRING - 0.5, SPRING, 'StoneL')
    # reveal faces of the jambs inside the wall thickness
    quad(((sx * ARCH_R, yF, -0.3), (sx * ARCH_R, yF + T, -0.3), (sx * ARCH_R, yF + T, SPRING),
          (sx * ARCH_R, yF, SPRING)) if sx < 0 else
         ((sx * ARCH_R, yF, SPRING), (sx * ARCH_R, yF + T, SPRING), (sx * ARCH_R, yF + T, -0.3),
          (sx * ARCH_R, yF, -0.3)), 'StoneM')
# threshold step and the fanlight: warm glass with a sunburst of dark bars over a transom at the spring line
bb(-ARCH_R - 0.2, ARCH_R + 0.2, yF - 1.2, yF + T, PLAT, 0.0, 'StoneL')
yG = yF + T * 0.55
pts = [(ARCH_R * math.cos(math.pi * i / 10) * 0.98, SPRING + ARCH_R * math.sin(math.pi * i / 10) * 0.98)
       for i in range(11)]
bm = bmesh.new()
vs = [bm.verts.new((x, yG, z)) for x, z in pts]
bm.faces.new(vs[::-1])
link(bm, 'Glow')
bb(-ARCH_R, ARCH_R, yG - 0.25, yG + 0.25, SPRING - 0.35, SPRING + 0.1, 'WoodD')
for i in range(1, 6):
    a = math.pi * i / 6
    beam3((0, yG - 0.12, SPRING), (ARCH_R * 0.97 * math.cos(a), yG - 0.12, SPRING + ARCH_R * 0.97 * math.sin(a)), 0.14,
          0.14, 'WoodD')
cyl(0.7, 0.2, (0, yG - 0.15, SPRING), 'WoodD', segs=8, r2=0.7, rot=(math.pi / 2, 0, 0))
# open doors: two heavy plank leaves swung inwards, iron straps and ring handles
for sx in (-1, 1):
    hinge = Vector((sx * ARCH_R, yF + T, 0.0))
    ang = sx * math.radians(-72)
    leaf_w = ARCH_R - 0.05
    c = hinge + Vector((-sx * leaf_w / 2 * math.cos(ang), -sx * leaf_w / 2 * math.sin(ang) * -1, 0))
    rotm = Matrix.Rotation(-ang, 4, 'Z')
    dirx = rotm @ Vector((-sx, 0, 0))
    cc = hinge + dirx * (leaf_w / 2) + Vector((0, 0.0, 0))
    cbox((leaf_w, 0.35, SPRING - 0.1), (cc.x, cc.y + 0.2, SPRING / 2), 'Door', rot=(0, 0, math.atan2(dirx.y, dirx.x)))
    for zz in (1.3, 4.0, 6.7):
        cbox((leaf_w - 0.1, 0.44, 0.24), (cc.x, cc.y + 0.2, zz), 'Iron', rot=(0, 0, math.atan2(dirx.y, dirx.x)))
    for kk in range(4):
        q = hinge + dirx * (0.45 + kk * 0.75)
        cbox((0.12, 0.42, SPRING - 0.4), (q.x, q.y + 0.2, SPRING / 2), 'WoodD', rot=(0, 0, math.atan2(dirx.y, dirx.x)))


# ================================================================ interior
_sec('interior floor, posts, beams')
bb(IX0, IX1, IY0, IY1, -0.6, 0.0, 'FloorA', drop=('-z',))
LONG_X = HX >= HY        # long axis of the hall
n_str = int(((IX1 - IX0) if not LONG_X else (IY1 - IY0)) / 1.25)
for i in range(n_str):
    if i % 2:
        continue
    if LONG_X:
        y = IY0 + 0.6 + i * 1.25
        bb(IX0, IX1, y, y + 1.2, -0.1, 0.03, 'FloorB', drop=('-z',))
    else:
        x = IX0 + 0.6 + i * 1.25
        bb(x, x + 1.2, IY0, IY1, -0.1, 0.03, 'FloorB', drop=('-z',))
# timber posts with braces carrying a summer beam along the long axis just under the ceiling; ceiling beams above
ZB = Z1 - 1.2
if LONG_X:
    post_pts = [(-7.0, -3.0), (7.0, -3.0), (-7.0, 5.0), (7.0, 5.0)]
    for yy in (-3.0, 5.0):
        bb(IX0, IX1, yy - 0.45, yy + 0.45, ZB - 0.9, ZB, 'WoodD', drop=('-x', '+x'))
else:
    post_pts = [(-5.5, -7.0), (5.5, -7.0), (-5.5, 6.0), (5.5, 6.0)]
    for xx in (-5.5, 5.5):
        bb(xx - 0.45, xx + 0.45, IY0, IY1, ZB - 0.9, ZB, 'WoodD', drop=('-y', '+y'))
for (px, py) in post_pts:
    bb(px - 0.55, px + 0.55, py - 0.55, py + 0.55, 0.0, ZB - 0.9, 'Wood', drop=('-z', '+z'))
    bb(px - 0.8, px + 0.8, py - 0.8, py + 0.8, 0.0, 0.5, 'StoneM', drop=('-z',))
    for sgn in (-1, 1):
        if LONG_X:
            beam3((px, py, ZB - 3.0), (px + sgn * 2.4, py, ZB - 0.85), 0.4, 0.4, 'Wood')
        else:
            beam3((px, py, ZB - 3.0), (px, py + sgn * 2.4, ZB - 0.85), 0.4, 0.4, 'Wood')
# tie beams across the short span (stay visible: they are under the hidden ceiling)
if LONG_X:
    for x in (-14.0, -7.0, 0.0, 7.0, 14.0):
        bb(x - 0.4, x + 0.4, IY0, IY1, ZB, Z1 - 0.4, 'Wood', drop=('-y', '+y'))
else:
    for y in (-13.0, -7.0, -1.0, 6.0, 12.0):
        bb(IX0, IX1, y - 0.4, y + 0.4, ZB, Z1 - 0.4, 'Wood', drop=('-x', '+x'))


def candle(x, y, z, hh=0.5, r=0.12, plate=True):
    if plate:
        cyl(0.26, 0.06, (x, y, z), 'Pewter', segs=5, bottom=False)
    cyl(r, hh, (x, y, z + 0.06), 'Wax', segs=4, caps=False)
    cyl(r * 1.15, r * 3.0, (x, y, z + 0.06 + hh), 'Flame', segs=4, r2=0.0)


def mug(x, y, z):
    cyl(0.2, 0.42, (x, y, z), 'Pewter', segs=5, bottom=False)
    cbox((0.08, 0.12, 0.26), (x + 0.24, y, z + 0.22), 'Metal', drop=('-z', '+z'))


def chandelier(x, y, z, R=2.0):
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        seg_between((x, y, z + 3.2), (x + R * 0.95 * math.cos(a), y + R * 0.95 * math.sin(a), z + 0.2), 0.05, 'Metal',
                    segs=3, caps=False)
    seg_between((x, y, z + 3.2), (x, y, ZB - 0.9), 0.07, 'Metal', segs=3, caps=False)
    bm = bmesh.new()
    n = 10
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pass
    bm.free()
    cyl(R, 0.3, (x, y, z), 'WoodD', segs=10, caps=False)
    cyl(R - 0.25, 0.3, (x, y, z), 'WoodD', segs=10, caps=False)
    for k in range(4):
        a = math.pi / 2 * k
        beam3((x - R * math.cos(a), y - R * math.sin(a), z + 0.15), (x + R * math.cos(a), y + R * math.sin(a), z + 0.15),
              0.2, 0.2, 'WoodD') if k < 2 else None
    for k in range(8):
        a = 2 * math.pi * k / 8 + 0.2
        candle(x + (R - 0.12) * math.cos(a), y + (R - 0.12) * math.sin(a), z + 0.3, hh=0.45, r=0.1, plate=False)


_sec('long table, benches')
# the long council table along the long axis
if LONG_X:
    TX0, TX1, TY0, TY1 = -9.0, 9.0, 0.0, 2.8
else:
    TX0, TX1, TY0, TY1 = -1.4, 1.4, -8.0, 7.0
tcx, tcy = (TX0 + TX1) / 2, (TY0 + TY1) / 2
bb(TX0, TX1, TY0, TY1, 2.9, 3.25, 'Furn', bevel=0.06)
nlegs = 4
for i in range(nlegs):
    f = (i + 0.5) / nlegs
    if LONG_X:
        x = TX0 + 0.6 + f * (TX1 - TX0 - 1.2)
        bb(x - 0.3, x + 0.3, TY0 + 0.5, TY1 - 0.5, 0.0, 2.9, 'WoodD', drop=('-z', '+z'))
    else:
        y = TY0 + 0.6 + f * (TY1 - TY0 - 1.2)
        bb(TX0 + 0.5, TX1 - 0.5, y - 0.3, y + 0.3, 0.0, 2.9, 'WoodD', drop=('-z', '+z'))
# runner cloth down the middle of the table and benches on both sides
if LONG_X:
    bb(TX0 + 0.4, TX1 - 0.4, tcy - 0.6, tcy + 0.6, 3.25, 3.3, 'BanBlue', drop=('-z',))
    for sy in (-1, 1):
        y = tcy + sy * ((TY1 - TY0) / 2 + 1.0)
        bb(TX0 + 0.3, TX1 - 0.3, y - 0.5, y + 0.5, 1.6, 1.85, 'Furn')
        for x in (TX0 + 1.0, tcx, TX1 - 1.0):
            bb(x - 0.15, x + 0.15, y - 0.4, y + 0.4, 0.0, 1.6, 'WoodD', drop=('-z', '+z'))
    # high-backed chair at the head (near the fireplace end)
    hx = TX1 + 1.4
else:
    bb(tcx - 0.6, tcx + 0.6, TY0 + 0.4, TY1 - 0.4, 3.25, 3.3, 'BanBlue', drop=('-z',))
    for sx in (-1, 1):
        x = tcx + sx * ((TX1 - TX0) / 2 + 1.0)
        bb(x - 0.5, x + 0.5, TY0 + 0.3, TY1 - 0.3, 1.6, 1.85, 'Furn')
        for y in (TY0 + 1.0, tcy, TY1 - 1.0):
            bb(x - 0.4, x + 0.4, y - 0.15, y + 0.15, 0.0, 1.6, 'WoodD', drop=('-z', '+z'))
    hx = None
# head chair
if LONG_X:
    cx_, cy_ = TX1 + 1.5, tcy
    bb(cx_ - 0.8, cx_ + 0.8, cy_ - 0.9, cy_ + 0.9, 1.7, 2.0, 'Furn')
    bb(cx_ + 0.6, cx_ + 0.95, cy_ - 0.9, cy_ + 0.9, 2.0, 6.0, 'Furn')
    bb(cx_ + 0.55, cx_ + 1.0, cy_ - 0.3, cy_ + 0.3, 5.6, 6.6, 'Gold')
    bb(cx_ - 0.8, cx_ + 0.8, cy_ - 0.9, cy_ + 0.9, 0.0, 1.7, 'WoodD', drop=('-z',))
else:
    cx_, cy_ = tcx, TY0 - 1.5
    bb(cx_ - 0.9, cx_ + 0.9, cy_ - 0.8, cy_ + 0.8, 1.7, 2.0, 'Furn')
    bb(cx_ - 0.9, cx_ + 0.9, cy_ - 0.95, cy_ - 0.6, 2.0, 6.0, 'Furn')
    bb(cx_ - 0.3, cx_ + 0.3, cy_ - 1.0, cy_ - 0.55, 5.6, 6.6, 'Gold')
    bb(cx_ - 0.9, cx_ + 0.9, cy_ - 0.8, cy_ + 0.8, 0.0, 1.7, 'WoodD', drop=('-z',))
# things on the table: candles, mugs, an unrolled map with pins, a helmet, a dagger
rt = random.Random(4)
for i in range(5):
    f = (i + 0.5) / 5
    if LONG_X:
        p = (TX0 + 0.8 + f * (TX1 - TX0 - 1.6), tcy)
    else:
        p = (tcx, TY0 + 0.8 + f * (TY1 - TY0 - 1.6))
    if i % 2 == 0:
        candle(p[0], p[1], 3.3, hh=0.7)
    else:
        mug(p[0] + rt.uniform(-0.6, 0.6), p[1] + rt.uniform(-0.6, 0.6), 3.25)
mp = (tcx - (2.0 if LONG_X else 0), tcy - (0 if LONG_X else 2.0))
cbox((3.4, 2.2, 0.05), (mp[0], mp[1], 3.33), 'PaperD', rot=(0, 0, 0.1 if LONG_X else math.pi / 2 + 0.1))
cbox((1.2, 0.8, 0.03), (mp[0] - 0.5, mp[1] + 0.2, 3.37), 'MapLand', rot=(0, 0, 0.3))
for k in range(3):
    cyl(0.07, 0.4, (mp[0] + rt.uniform(-1.2, 1.2), mp[1] + rt.uniform(-0.7, 0.7), 3.35), 'Seal', segs=3)
cyl(0.25, 3.0, (mp[0] + (1.7 if LONG_X else 0), mp[1] + (0 if LONG_X else 1.7), 3.55), 'PaperD', segs=6,
    rot=(math.pi / 2, 0, 0) if LONG_X else (0, math.pi / 2, 0))


_sec('fireplace')
# the great fireplace in FIRE_WALL: stone breast with a mantel, firebox in the wall, logs, embers, flames
fw = walls[FIRE_WALL]
FR, FD = fw['rot'], fw['d']
# v4: a big hearth ~8.2 wide x 7 tall: coursed stone cheeks, a heavy lintel and mantel, a tapering stone hood (okap)
# up to z 9.6 and the chimney breast to the ceiling; soot on the firebox, under the lintel and up the hood front.
# Flames: edges #FF7A30, body #FFB35C, core #FFD08A (never white).
V0 = -FD + T                     # inner face of the wall
INV = (-math.sin(FR), math.cos(FR), 0.0)      # direction into the hall
CW = 1.3                         # cheek width
for sgn in (-1, 1):
    a, b = sorted((sgn * FIRE_W / 2, sgn * (FIRE_W / 2 + CW)))
    wbox(FR, a, b, V0, V0 + 1.5, 0.0, FIRE_H, 'StoneW', drop=('-z', '+z', '-y'))
    for k in range(4):       # proud coursed blocks on the cheek front, alternating long/short
        z = 0.1 + k * 1.18
        la = 0.0 if k % 2 else 0.25
        aa, bb_ = sorted((sgn * (FIRE_W / 2 + la), sgn * (FIRE_W / 2 + CW + 0.08)))
        wbox(FR, aa, bb_, V0 + 1.5, V0 + 1.62, z, z + 1.08, ('StoneL', 'StoneM')[k % 2], drop=('-y',))
    a, b = sorted((sgn * FIRE_W / 2, sgn * (FIRE_W / 2 - 0.1)))
    wbox(FR, a, b, -FD + 0.2, V0 + 1.5, 0.0, FIRE_H, 'Soot', drop=('-z', '+z'))
    cyl(0.12, 1.2, L(FR, sgn * 1.6, V0 + 0.9, 0.0), 'Iron', segs=4)                    # andirons
    cbox((0.2, 1.4, 0.2), L(FR, sgn * 1.6, V0 + 0.5, 1.2), 'Iron', rot=(0, 0, FR))
LW = FIRE_W / 2 + CW + 0.1
wbox(FR, -LW, LW, V0, V0 + 1.7, FIRE_H, FIRE_H + 0.85, 'StoneM', drop=('-y',))              # lintel
wbox(FR, -0.6, 0.6, V0 + 1.7, V0 + 1.82, FIRE_H - 0.1, FIRE_H + 0.95, 'StoneL', drop=('-y',))   # key block
wbox(FR, -FIRE_W / 2, FIRE_W / 2, -FD + 0.2, V0 + 1.5, FIRE_H - 0.1, FIRE_H, 'Soot', drop=('+z',))
wbox(FR, -FIRE_W / 2, FIRE_W / 2, -FD + 0.0, -FD + 0.25, 0.0, FIRE_H, 'Soot', drop=('-z',))
MZ = FIRE_H + 0.85
wbox(FR, -LW - 0.4, LW + 0.4, V0, V0 + 2.15, MZ, MZ + 0.45, 'StoneL', drop=('-y',))         # mantel shelf
# the hood: a frustum against the wall, 8.0 -> 5.0 wide, 1.9 -> 1.0 deep, z MZ+0.45 .. 9.6
HZ0, HZ1 = MZ + 0.45, 9.6
bmh = bmesh.new()
hv = [bmh.verts.new(L(FR, u_, v_, z_)) for (u_, v_, z_) in (
    (-4.0, V0, HZ0), (4.0, V0, HZ0), (4.0, V0 + 1.9, HZ0), (-4.0, V0 + 1.9, HZ0),
    (-2.5, V0, HZ1), (2.5, V0, HZ1), (2.5, V0 + 1.0, HZ1), (-2.5, V0 + 1.0, HZ1))]
for f_ in ((3, 2, 6, 7), (2, 1, 5, 6), (0, 3, 7, 4), (7, 6, 5, 4), (0, 1, 2, 3)):
    bmh.faces.new([hv[i] for i in f_])
bmesh.ops.recalc_face_normals(bmh, faces=bmh.faces)
link(bmh, 'StoneW')
# a moulded band round the hood top, then the chimney breast to the ceiling
wbox(FR, -2.75, 2.75, V0, V0 + 1.2, HZ1 - 0.05, HZ1 + 0.35, 'StoneL', drop=('-y',))
wbox(FR, -2.4, 2.4, V0, V0 + 0.95, HZ1 + 0.35, Z1 - 0.6, 'StoneW', drop=('+z', '-y'))
for k in range(2):
    z = HZ1 + 0.55 + k * 0.85
    wbox(FR, -2.2 + (k % 2) * 0.5, 2.2 - (k % 2) * 0.5, V0 + 0.95, V0 + 1.07, z, z + 0.75, ('StoneM', 'StoneL')[k % 2],
         drop=('-y',))


def hood_pt(u_, z_, out=0.03):
    """A point on the hood front slope (plus a small offset outwards)."""
    t_ = (z_ - HZ0) / (HZ1 - HZ0)
    return L(FR, u_ * (1 - 0.0 * t_), V0 + 1.9 + (1.0 - 1.9) * t_ + out, z_)


# soot: a dark tongue up the lintel front and the hood (wide at the bottom, ragged and narrow at the top)
quad((L(FR, -3.3, V0 + 1.73, FIRE_H + 0.02), L(FR, 3.3, V0 + 1.73, FIRE_H + 0.02), L(FR, 2.4, V0 + 1.73, MZ - 0.02),
      L(FR, -2.4, V0 + 1.73, MZ - 0.02)), 'Soot', face=INV)
quad((L(FR, -2.8, V0 + 2.16, MZ + 0.05), L(FR, 2.8, V0 + 2.16, MZ + 0.05), L(FR, 2.2, V0 + 2.16, MZ + 0.42),
      L(FR, -2.2, V0 + 2.16, MZ + 0.42)), 'Soot', face=INV)        # mantel front blackened
for (u0_, u1_, ztop_) in ((-3.6, 3.6, HZ0 + 0.9), (-3.2, -0.6, HZ0 + 2.0), (0.8, 3.0, HZ0 + 2.4), (-2.6, -1.2, HZ1 - 0.4),
                          (1.4, 2.4, HZ1 - 0.1), (-0.7, 0.6, HZ1 - 0.2)):
    pts_ = [hood_pt(u0_, HZ0 + 0.02), hood_pt(u1_, HZ0 + 0.02), hood_pt((u0_ + u1_) / 2 + 0.25, ztop_),
            hood_pt((u0_ + u1_) / 2 - 0.25, ztop_)]
    quad(pts_, 'Soot', face=INV)
# firebox floor (in the wall thickness and behind it, the chimney carries it outside), hearth stone in front
wbox(FR, -FIRE_W / 2, FIRE_W / 2, -FD + 0.2, V0 + 1.5, -0.1, 0.15, 'StoneD')
wbox(FR, -LW, LW, V0 + 1.5, V0 + 3.0, -0.1, 0.12, 'StoneD', drop=('-z',))
for i in range(3):
    p = L(FR, -1.4 + i * 1.4, V0 + 0.5, 0.55)
    cbox((2.6, 0.7, 0.7), p, 'Wood', rot=(0.3 * (i - 1), 0, FR + 0.2 * (i - 1)))
p = L(FR, 0, V0 + 0.4, 0.2)
cbox((4.4, 1.9, 0.35), p, 'Ember', rot=(0, 0, FR))
for i, (u, hh, m_) in enumerate(((-1.9, 2.0, 'Ember'), (1.9, 1.8, 'Ember'), (-0.9, 3.0, 'Ember'), (0.9, 2.7, 'Ember'),
                                 (0.1, 3.5, 'Ember'), (-0.5, 2.4, 'Flame'), (0.6, 2.2, 'Flame'), (0.0, 2.9, 'Flame'),
                                 (-0.15, 1.6, 'Core'), (0.35, 1.3, 'Core'))):
    r_ = 0.75 if m_ == 'Ember' else (0.55 if m_ == 'Flame' else 0.35)
    p = L(FR, u, V0 + (0.35 if m_ == 'Ember' else 0.6 if m_ == 'Flame' else 0.8), 0.6)
    cyl(r_, hh, p, m_, segs=5, r2=0.0, rot=(0, 0, i * 0.7))
fp = L(FR, 0, V0 + 3.0, 2.8)
lights.append((fp, 900.0, FIRE))
# guild crest leaning on the hood (resting on the mantel): a shield with the gold star, crossed axes behind it
CZ = HZ0 + 1.6
TILT = math.atan2(0.9, HZ1 - HZ0)
for sgn in (-1, 1):
    seg_between(hood_pt(sgn * 2.0, CZ - 1.4, 0.12), hood_pt(-sgn * 2.0, CZ + 1.7, 0.12), 0.11, 'Wood', segs=5)
    cbox((1.0, 0.14, 1.15), hood_pt(-sgn * 1.75, CZ + 1.45, 0.14), 'Iron', rot=(TILT, sgn * 0.8, FR))
shield = [(-1.2, 1.25), (1.2, 1.25), (1.2, -0.15), (0.0, -1.6), (-1.2, -0.15)]
prism(shield, 0.25, hood_pt(0, CZ, 0.42), 'BanBlue', rot=(TILT, 0, FR))
prism([(x * 1.12, z * 1.1 - 0.02) for x, z in shield], 0.16, hood_pt(0, CZ, 0.27), 'Gold', rot=(TILT, 0, FR))
star = []
for i in range(10):
    a = math.pi / 2 + math.pi * i / 5
    rr_ = 0.75 if i % 2 == 0 else 0.32
    star.append((rr_ * math.cos(a), rr_ * math.sin(a)))
prism(star, 0.1, hood_pt(0, CZ + 0.15, 0.58), 'Gold', rot=(TILT, 0, FR))


_sec('treasury, clerk desk, maps, banners, chandeliers')
# treasury: a stone dais in the back-left corner, a big iron-bound chest, an open coffer with gold, a strongbox
TRX, TRY = IX0 + 3.6, IY1 - 3.2
bb(TRX - 3.2, TRX + 3.4, TRY - 2.6, IY1, 0.0, 0.7, 'StoneL', bevel=0.08)
bb(TRX - 2.9, TRX + 3.1, TRY - 2.9, TRY - 2.55, 0.0, 0.35, 'StoneM')
cx_, cy_ = TRX, TRY + 0.4
bb(cx_ - 1.8, cx_ + 1.8, cy_ - 1.1, cy_ + 1.1, 0.7, 2.6, 'Furn', bevel=0.06)
cyl(1.1, 3.6, (cx_ - 1.8, cy_, 2.6), 'Furn', segs=8, rot=(0, math.pi / 2, 0), scale=(1, 1, 1))
for x in (cx_ - 1.4, cx_ - 0.1, cx_ + 1.2):
    bb(x - 0.14, x + 0.14, cy_ - 1.18, cy_ + 1.18, 0.7, 2.6, 'Iron')
    cyl(1.16, 0.28, (x - 0.14, cy_, 2.6), 'Iron', segs=8, rot=(0, math.pi / 2, 0), caps=False)
bb(cx_ - 0.45, cx_ + 0.45, cy_ - 1.3, cy_ - 1.1, 1.8, 2.8, 'Gold')
# open coffer with gold coins heaped over the rim
ox, oy = TRX + 2.6, TRY - 1.3
bb(ox - 0.9, ox + 0.9, oy - 0.6, oy + 0.6, 0.7, 1.9, 'Furn')
ico(0.95, (ox, oy, 1.85), 'Gold', sub=1, scale=(0.95, 0.65, 0.35), jitter=0.12, seed=3)
cbox((1.8, 0.15, 1.1), (ox, oy + 0.85, 2.3), 'Furn', rot=(-0.55, 0, 0))
for k in range(7):
    a = rt.uniform(0, 6.28)
    cyl(0.2, 0.06, (ox + 1.1 * math.cos(a) * rt.uniform(0.8, 1.4), oy - 0.9 + rt.uniform(-0.3, 0.3), 0.7), 'Gold',
        segs=6)
bb(TRX - 2.9, TRX - 1.9, TRY - 1.8, TRY - 0.8, 0.7, 1.6, 'Iron', bevel=0.05)
# a lantern on a wall bracket over the treasury (Neon only)
lp = (TRX, IY1 - 0.5, 6.2)
bb(lp[0] - 0.08, lp[0] + 0.08, IY1 - 1.0, IY1, 6.9, 7.1, 'Metal')
cbox((0.5, 0.5, 0.75), (lp[0], IY1 - 1.0, 6.4), 'Flame')

# clerk's desk (front right, by the door): sloped desk, ledger, inkpot and quill, a candle, scroll shelves behind
DX, DY = IX1 - 4.5, IY0 + 4.2
dyaw = math.pi / 2 if LONG_X else math.pi / 2
cbox((4.2, 2.0, 0.3), (DX, DY, 3.4), 'Furn', rot=(0.22, 0, 0), bevel=0.05)
bb(DX - 2.0, DX + 2.0, DY - 0.8, DY + 0.9, 0.0, 3.2, 'Furn', drop=('-z',))
for i in range(4):
    x = DX - 1.5 + i * 1.0
    bb(x - 0.16, x + 0.16, DY - 0.92, DY - 0.8, 0.3, 3.0, 'WoodD')
cbox((1.6, 1.1, 0.1), (DX - 0.4, DY - 0.1, 3.62), 'Paper', rot=(0.22, 0, 0.05))
cbox((0.06, 1.1, 0.22), (DX - 0.4, DY - 0.1, 3.6), 'Leather', rot=(0.22, 0, 0.05))
cyl(0.18, 0.3, (DX + 1.1, DY + 0.4, 3.6), 'Ink', segs=6)
seg_between((DX + 1.1, DY + 0.4, 3.8), (DX + 1.5, DY + 0.7, 4.8), 0.06, 'Paper', segs=3, r2=0.01)
candle(DX + 1.6, DY - 0.2, 3.62, hh=0.6)
cyl(0.5, 0.15, (DX - 1.6, DY + 0.5, 3.62), 'Seal', segs=8)        # the guild seal stamp
cyl(0.15, 0.6, (DX - 1.6, DY + 0.5, 3.75), 'WoodD', segs=5)
cyl(0.5, 0.2, (DX, DY + 2.0, 1.8), 'Leather', segs=7)              # clerk's stool
bb(DX - 0.15, DX + 0.15, DY + 1.85, DY + 2.15, 0.0, 1.8, 'WoodD', drop=('-z',))
lights.append(((DX + 1.0, DY + 0.6, 6.0), 280.0, WARM))
# scroll shelves on the wall behind the clerk (pigeonholes with scroll ends)
if LONG_X:
    sw_rot, sw_d, su = walls['right']['rot'], HX, DY       # right wall
else:
    sw_rot, sw_d, su = walls['right']['rot'], HX, DY
for zz in range(5):
    z = 1.0 + zz * 1.35
    wbox(sw_rot, su - 2.6, su + 2.6, -sw_d + T, -sw_d + T + 1.0, z - 0.12, z, 'Wood')
    for kk in range(7):
        uu = su - 2.2 + kk * 0.73
        if rt.random() < 0.62:
            p = L(sw_rot, uu, -sw_d + T + 0.55, z + 0.3)
            cyl(0.26, 0.9, (p[0], p[1], p[2]), 'Paper' if rt.random() < 0.6 else 'PaperD', segs=4,
                rot=(0, math.pi / 2, sw_rot + math.pi / 2))
for uu in (su - 2.6, su, su + 2.6):
    wbox(sw_rot, uu - 0.12, uu + 0.12, -sw_d + T, -sw_d + T + 1.0, 0.0, 7.6, 'WoodD', drop=('-z',))


def wall_flat(rot, d, v, pts, m):
    """A flat ngon on an inner wall face (pts are (u, z)), facing into the hall."""
    quad([L(rot, u_, -d + T + v, z_) for u_, z_ in pts], m, face=(-math.sin(rot), math.cos(rot), 0.0))


def wall_frame(rot, d, u, zc, w, h, fw=0.28):
    """A dark wooden picture frame (four mitred-looking bars, a lighter inner lip)."""
    v0, v1 = -d + T, -d + T + 0.2
    for (a_, b_, z0_, z1_) in ((u - w / 2 - fw, u + w / 2 + fw, zc + h / 2, zc + h / 2 + fw),
                               (u - w / 2 - fw, u + w / 2 + fw, zc - h / 2 - fw, zc - h / 2),
                               (u - w / 2 - fw, u - w / 2, zc - h / 2, zc + h / 2),
                               (u + w / 2, u + w / 2 + fw, zc - h / 2, zc + h / 2)):
        wbox(rot, a_, b_, v0, v1, z0_, z1_, 'WoodD', drop=('-y',))
    wbox(rot, u - w / 2 - fw - 0.1, u + w / 2 + fw + 0.1, v0, v0 + 0.1, zc + h / 2 + fw, zc + h / 2 + fw + 0.12,
         'Gold', drop=('-y', '-x', '+x'))


def wall_map(rot, d, u, zc, w=4.4, h=3.0, seed=0, kind='map'):
    """v4: framed, readable wall pieces. kind 'map': parchment with a jagged coast and sea, mountains, forests, a river,
    towns and a red route to a pin, a compass star; kind 'charter': a guild charter with lines of text, a red seal and
    ribbon; kind 'bounty': a sheet of notices pinned on a board."""
    r = random.Random(seed)
    wall_frame(rot, d, u, zc, w, h)
    a_, b_, z0_, z1_ = u - w / 2, u + w / 2, zc - h / 2, zc + h / 2
    wall_flat(rot, d, 0.08, ((a_, z0_), (b_, z0_), (b_, z1_), (a_, z1_)), 'PaperD' if kind != 'charter' else 'Paper')
    if kind == 'map':
        # sea on the left: a ragged coastline from top to bottom
        coast = []
        n = 9
        for i in range(n + 1):
            zz = z1_ - 0.15 - (h - 0.3) * i / n
            coast.append((a_ + w * (0.3 + 0.12 * math.sin(i * 1.7 + seed) + r.uniform(-0.05, 0.05)), zz))
        wall_flat(rot, d, 0.1, [(a_ + 0.15, z1_ - 0.15)] + coast[:1] + coast[1:] + [(a_ + 0.15, z0_ + 0.15)], 'MapSea')
        # an island
        ic = (a_ + w * 0.12, zc - h * 0.15)
        wall_flat(rot, d, 0.12, [(ic[0] + 0.32 * math.cos(t_ * 1.05), ic[1] + 0.22 * math.sin(t_ * 1.05))
                                 for t_ in range(6)], 'MapLand')
        # forest patches (green blobs) and mountain chain (dark triangles with pale caps)
        for k in range(3):
            fc = (a_ + w * r.uniform(0.5, 0.85), zc + h * r.uniform(-0.35, 0.05))
            wall_flat(rot, d, 0.1, [(fc[0] + 0.38 * math.cos(t_ * 0.9) * (1 + 0.2 * (t_ % 2)),
                                     fc[1] + 0.25 * math.sin(t_ * 0.9)) for t_ in range(7)], 'MapLand')
        for k in range(5):
            mx_ = a_ + w * (0.45 + k * 0.09)
            mz_ = zc + h * (0.18 + 0.08 * math.sin(k * 2.1))
            wall_flat(rot, d, 0.12, ((mx_ - 0.24, mz_), (mx_ + 0.24, mz_), (mx_, mz_ + 0.42)), 'Ink')
            wall_flat(rot, d, 0.13, ((mx_ - 0.08, mz_ + 0.28), (mx_ + 0.08, mz_ + 0.28), (mx_, mz_ + 0.42)), 'Paper')
        # river from the mountains to the sea
        rp = [(a_ + w * (0.62 - 0.08 * i), zc + h * (0.12 - 0.12 * i) + 0.1 * math.sin(i * 2.0)) for i in range(4)]
        for p0_, p1_ in zip(rp, rp[1:]):
            wbeam(rot, p0_, p1_, -d + T + 0.1, -d + T + 0.13, 0.08, 'MapSea', drop=('-y',))
        # towns (dark squares) and a dashed red route ending at a pin
        towns = [(a_ + w * 0.42, zc - h * 0.25), (a_ + w * 0.7, zc - h * 0.3), (a_ + w * 0.82, zc + h * 0.3)]
        for tx_, tz_ in towns:
            wall_flat(rot, d, 0.12, ((tx_ - 0.1, tz_ - 0.1), (tx_ + 0.1, tz_ - 0.1), (tx_ + 0.1, tz_ + 0.1),
                                     (tx_ - 0.1, tz_ + 0.1)), 'Ink')
        for (p0_, p1_) in zip(towns, towns[1:]):
            for k in range(4):
                f0, f1 = k / 4 + 0.04, k / 4 + 0.16
                q0 = (p0_[0] + (p1_[0] - p0_[0]) * f0, p0_[1] + (p1_[1] - p0_[1]) * f0)
                q1 = (p0_[0] + (p1_[0] - p0_[0]) * f1, p0_[1] + (p1_[1] - p0_[1]) * f1)
                wbeam(rot, q0, q1, -d + T + 0.1, -d + T + 0.14, 0.07, 'Seal', drop=('-y',))
        pz = towns[-1]
        cyl(0.13, 0.3, L(rot, pz[0], -d + T + 0.1, pz[1]), 'Seal', segs=5,
            rot=(-math.pi / 2, 0, rot))
        # compass star in the sea corner
        cc = (a_ + 0.55, z1_ - 0.55)
        st = []
        for i in range(8):
            ang = math.pi / 2 + math.pi * i / 4
            rr_ = 0.42 if i % 2 == 0 else 0.13
            st.append((cc[0] + rr_ * math.cos(ang), cc[1] + rr_ * math.sin(ang)))
        wall_flat(rot, d, 0.13, st, 'Paper')
    elif kind == 'charter':
        # title band, lines of text, a big red seal with a ribbon at the foot
        wall_flat(rot, d, 0.1, ((a_ + 0.4, z1_ - 0.6), (b_ - 0.4, z1_ - 0.6), (b_ - 0.4, z1_ - 0.3), (a_ + 0.4, z1_ - 0.3)),
                  'Ink')
        zz = z1_ - 0.95
        while zz > z0_ + 0.9:
            ln = w - 0.8 - (r.uniform(0.0, 1.2) if r.random() < 0.3 else 0.0)
            wall_flat(rot, d, 0.1, ((a_ + 0.4, zz), (a_ + 0.4 + ln, zz), (a_ + 0.4 + ln, zz + 0.09), (a_ + 0.4, zz + 0.09)),
                      'Ink')
            zz -= 0.28
        sc = (b_ - 0.8, z0_ + 0.55)
        wall_flat(rot, d, 0.11, ((sc[0] - 0.12, sc[1] - 0.15), (sc[0] - 0.3, sc[1] - 0.7), (sc[0] - 0.05, sc[1] - 0.6),
                                 (sc[0] + 0.05, sc[1] - 0.6), (sc[0] + 0.3, sc[1] - 0.7), (sc[0] + 0.12, sc[1] - 0.15)),
                  'BanRed')
        cyl(0.32, 0.1, L(rot, sc[0], -d + T + 0.1, sc[1]), 'Seal', segs=8, rot=(-math.pi / 2, 0, rot))
        wall_flat(rot, d, 0.1, ((a_ + 0.4, z0_ + 0.45), (a_ + 1.8, z0_ + 0.45), (a_ + 1.8, z0_ + 0.52),
                                (a_ + 0.4, z0_ + 0.52)), 'Ink')


if LONG_X:
    bw_ = walls['back']
    wall_map(bw_['rot'], HY, 8.0, 6.8, w=5.2, h=3.6, seed=1)
    wall_map(bw_['rot'], HY, 0.0, 6.8, w=3.0, h=3.6, seed=2, kind='charter')
    wall_map(walls['left']['rot'], HX, 0.0, 7.0, w=4.4, h=3.0, seed=3)
else:
    wall_map(walls['left']['rot'], HX, 0.0, 7.0, w=4.4, h=3.2, seed=1)
    wall_map(walls['left']['rot'], HX, 7.3, 6.9, w=2.6, h=3.4, seed=2, kind='charter')
    wall_map(walls['right']['rot'], HX, 7.3, 7.0, w=4.4, h=3.0, seed=3)

# hanging banners inside from the summer beam(s), over the table
BAN_M = ('BanRed', 'BanBlue', 'BanGreen', 'BanOchre', 'BanPlum', 'BanTeal')


def banner(c, yaw, w, h, m, charge, cm='Gold', thick=0.12, swallow=True, rod=True):
    """A hanging banner whose top edge centre is at c, facing -y rotated by yaw. Charge: wolf/raven/oak/axe/star."""
    tail = h * 0.18
    pts = [(-w / 2, 0.0), (w / 2, 0.0), (w / 2, -h)]
    pts += [(0.0, -h + tail), (-w / 2, -h)] if swallow else [(0.0, -h - tail * 0.6), (-w / 2, -h)]
    prism(pts, thick, c, m, rot=(0, 0, yaw))
    # gold top hem
    prism([(-w / 2, 0.0), (w / 2, 0.0), (w / 2, -0.35), (-w / 2, -0.35)], thick + 0.05, c, cm, rot=(0, 0, yaw))
    off = Vector((0, -(thick / 2 + 0.04), 0))
    Rz = Matrix.Rotation(yaw, 4, 'Z')
    cc = Vector(c) + Rz @ (off + Vector((0, 0, -h * 0.45)))
    s = w / 2.2
    if charge == 'wolf':      # wolf head, front view: ears, brow, muzzle
        shp = [(-0.95, 0.9), (-0.55, 0.35), (0.55, 0.35), (0.95, 0.9), (0.85, 0.0), (0.4, -0.55), (0.25, -1.1),
               (-0.25, -1.1), (-0.4, -0.55), (-0.85, 0.0)]
    elif charge == 'raven':   # raven with spread wings
        shp = [(-1.15, 0.55), (-0.45, 0.15), (-0.15, 0.55), (0.0, 0.7), (0.15, 0.55), (0.45, 0.15), (1.15, 0.55),
               (0.85, -0.05), (0.3, -0.35), (0.25, -1.0), (-0.25, -1.0), (-0.3, -0.35), (-0.85, -0.05)]
    elif charge == 'axe':     # bearded axe head on a haft
        shp = [(-0.12, 1.1), (0.12, 1.1), (0.12, 0.6), (0.85, 0.95), (1.0, 0.2), (0.6, -0.35), (0.12, -0.05),
               (0.12, -1.1), (-0.12, -1.1)]
    elif charge == 'oak':     # oak tree: lobed crown and trunk
        shp = []
        for i in range(12):
            a = 2 * math.pi * i / 12
            rr_ = 0.95 if i % 2 == 0 else 0.75
            shp.append((rr_ * math.cos(a), 0.3 + rr_ * 0.8 * math.sin(a)))
        prism([(-0.18 * s, -1.1 * s), (0.18 * s, -1.1 * s), (0.18 * s, -0.4 * s), (-0.18 * s, -0.4 * s)], 0.06,
              tuple(cc), cm, rot=(0, 0, yaw))
    else:
        shp = []
        for i in range(10):
            a = math.pi / 2 + math.pi * i / 5
            rr_ = 1.0 if i % 2 == 0 else 0.42
            shp.append((rr_ * math.cos(a), rr_ * math.sin(a)))
    prism([(x * s, z * s) for x, z in shp], 0.06, tuple(cc), cm, rot=(0, 0, yaw))
    if rod:
        p0 = Vector(c) + Rz @ Vector((-w / 2 - 0.35, 0, 0.1))
        p1 = Vector(c) + Rz @ Vector((w / 2 + 0.35, 0, 0.1))
        seg_between(tuple(p0), tuple(p1), 0.1, 'Wood', segs=5)
        for p in (p0, p1):
            cbox((0.3, 0.3, 0.3), tuple(p), 'Gold', rot=(0, 0, yaw), drop=('-z',))


CHARGES = ('wolf', 'raven', 'oak', 'axe', 'wolf', 'raven')
for i in range(4):
    f = (i + 0.5) / 4
    if LONG_X:
        c = (-10.5 + f * 21.0, 1.4, ZB - 0.95)
        banner(c, 0.0, 2.0, 4.4, BAN_M[i], CHARGES[i], thick=0.1)
    else:
        c = (0.0, -9.0 + f * 22.0, ZB - 0.95)
        banner((c[0] - 5.5 + (i % 2) * 11.0, c[1], c[2]), math.pi / 2, 2.0, 4.4, BAN_M[i], CHARGES[i], thick=0.1)
# chandeliers over the table
if LONG_X:
    ch = [(-4.5, 1.4), (4.5, 1.4)]
else:
    ch = [(0.0, -4.2), (0.0, 3.6)]
for (x, y) in ch:
    chandelier(x, y, 7.6)
    lights.append(((x, y, 7.2), 750.0, WARM))
# rugs: one under the table, one runner from the door
bb(TX0 - 1.8, TX1 + 1.8, TY0 - 2.2, TY1 + 2.2, 0.0, 0.06, 'RugA', drop=('-z',)) if LONG_X else \
    bb(TX0 - 2.2, TX1 + 2.2, TY0 - 1.8, TY1 + 1.8, 0.0, 0.06, 'RugA', drop=('-z',))
bb(-1.6, 1.6, IY0 + 0.2, (TY0 - 2.4) if LONG_X else (TY0 - 2.0), 0.0, 0.05, 'RugB', drop=('-z',))
# weapon racks and shields on the walls (left wall), a suit-of-armour stand by the door (left)
rw = walls['left']
RN = (-math.sin(rw['rot']), math.cos(rw['rot']), 0.0)
for k, u in enumerate((-8.0, 8.0) if LONG_X else (-7.3, 14.2)):
    # v4: a heater shield (field, iron rim, gold boss and a gold band) over a pair of crossed weapons
    zc = 6.4
    vb = -HX + T + 0.12
    for sgn in (-1, 1):
        p0, p1 = (u + sgn * 1.7, zc - 2.0), (u - sgn * 1.7, zc + 2.1)
        dd_ = Vector((p1[0] - p0[0], p1[1] - p0[1])).normalized()
        if k == 0:     # swords: blade, crossguard, leather grip, gold pommel
            gp = (p0[0] + dd_.x * 0.9, p0[1] + dd_.y * 0.9)
            wbeam(rw['rot'], gp, p1, vb - 0.02, vb + 0.06, 0.32, 'Pewter', drop=('-y',))
            wbeam(rw['rot'], p0, gp, vb - 0.04, vb + 0.1, 0.18, 'Leather', drop=('-y',))
            cq = (gp[0] - dd_.y * 0.6, gp[1] + dd_.x * 0.6)
            cr = (gp[0] + dd_.y * 0.6, gp[1] - dd_.x * 0.6)
            wbeam(rw['rot'], cq, cr, vb - 0.04, vb + 0.12, 0.16, 'Iron', drop=('-y',))
            ico(0.17, L(rw['rot'], p0[0], vb + 0.05, p0[1]), 'Gold', sub=0)
        else:          # bearded axes: haft and an iron head at the top end
            wbeam(rw['rot'], p0, p1, vb - 0.04, vb + 0.1, 0.16, 'Wood', drop=('-y',))
            hc = (p1[0] - dd_.x * 0.5, p1[1] - dd_.y * 0.5)
            side = (-dd_.y * sgn, dd_.x * sgn)
            head = [(hc[0] - dd_.x * 0.35, hc[1] - dd_.y * 0.35), (hc[0] + dd_.x * 0.35, hc[1] + dd_.y * 0.35),
                    (hc[0] + dd_.x * 0.6 + side[0] * 0.95, hc[1] + dd_.y * 0.6 + side[1] * 0.95),
                    (hc[0] - dd_.x * 0.7 + side[0] * 0.85, hc[1] - dd_.y * 0.7 + side[1] * 0.85)]
            wall_flat(rw['rot'], HX, 0.2, head, 'Iron')
            wall_flat(rw['rot'], HX, 0.21, [head[2], head[3], ((head[2][0] + head[3][0]) / 2 - side[0] * 0.15,
                                                               (head[2][1] + head[3][1]) / 2 - side[1] * 0.15)],
                      'Pewter')
    p = L(rw['rot'], u, -HX + T + 0.38, zc)
    sh = [(-1.0, 1.0), (1.0, 1.0), (1.0, -0.1), (0.55, -0.85), (0.0, -1.3), (-0.55, -0.85), (-1.0, -0.1)]
    prism(sh, 0.22, p, BAN_M[(k + 2) % 6], rot=(0, 0, rw['rot']))
    prism([(x * 1.12, z * 1.1) for x, z in sh], 0.14, L(rw['rot'], u, -HX + T + 0.28, zc), 'Iron',
          rot=(0, 0, rw['rot']))
    wall_flat(rw['rot'], HX, 0.5, ((u - 1.0, zc + 0.05), (u + 1.0, zc + 0.05), (u + 1.0, zc + 0.45), (u - 1.0, zc + 0.45)),
              'Gold')
    ico(0.3, L(rw['rot'], u, -HX + T + 0.52, zc - 0.25), 'Gold', sub=0)
# a bench and two barrels by the door
bx = IX0 + 2.0
bb(bx - 0.5, bx + 0.5, IY0 + 1.0, IY0 + 6.0, 1.5, 1.8, 'Furn')
for y in (IY0 + 1.5, IY0 + 5.5):
    bb(bx - 0.4, bx + 0.4, y - 0.15, y + 0.15, 0.0, 1.5, 'WoodD', drop=('-z',))
for (x, y) in ((IX0 + 1.3, IY0 + 8.0),):
    cyl(0.85, 2.3, (x, y, 0.0), 'Furn', segs=8, bottom=False)
    cyl(0.9, 0.16, (x, y, 0.4), 'Metal', segs=8, caps=False)
    cyl(0.9, 0.16, (x, y, 1.8), 'Metal', segs=8, caps=False)


# timber posts on the inner wall faces, kept clear of windows, maps, shelves, shields and the fireplace
EXCL = {k: [] for k in walls}
EXCL[FIRE_WALL].append((-FIRE_W / 2 - 2.2, FIRE_W / 2 + 2.2))
EXCL['right'].append((DY - 2.9, DY + 2.9))
EXCL['back'].append((-TRX - 0.8, -TRX + 0.8))
for u in ((-8.0, 8.0) if LONG_X else (-7.3, 14.2)):
    EXCL['left'].append((u - 2.0, u + 2.0))
if LONG_X:
    EXCL['back'] += [(8.0 - 3.0, 8.0 + 3.0), (-2.4, 2.4)]
    EXCL['left'].append((-2.6, 2.6))
else:
    EXCL['left'] += [(-3.0, 3.0), (7.3 - 2.2, 7.3 + 2.2)]
    EXCL['right'].append((7.3 - 2.6, 7.3 + 2.6))
for k, spec in walls.items():
    inner_posts(spec['rot'], spec['d'], spec['u'][0] + T, spec['u'][1] - T,
                holes_for(k, spec) + [(a, b, 0.0, Z1) for a, b in EXCL[k]])


# ================================================================ ceiling and everything above (dach_)
_sec('upper floor, ceiling (dach)')
ROOF[0] = True
bb(IX0, IX1, IY0, IY1, Z1 - 0.4, Z1, 'FloorB', drop=('+z',))      # ceiling over the hall
if VAR == 'A':
    # loggia deck at Z1 over the front: stone corbels under the outer edge, plank floor, posts, balustrade
    GY0, GY1 = -HY - 0.8, -HY + LOGGIA
    bb(-HX - 0.4, HX + 0.4, GY0, GY1, Z1 - 0.05, Z1 + 0.45, 'FloorA')
    bb(-HX - 0.5, HX + 0.5, GY0 - 0.15, GY0 + 0.4, Z1 - 0.4, Z1 + 0.55, 'WoodD')
    for i in range(13):
        x = -HX + 0.8 + i * (2 * HX - 1.6) / 12
        if abs(x) < ARCH_R + 1.8:
            continue
        ROOF[0] = False
        bb(x - 0.4, x + 0.4, GY0 + 0.1, -HY + 0.1, Z1 - 1.5, Z1 - 0.4, 'StoneL', bevel=0.06)
        ROOF[0] = True
    # posts carrying the eave plate; the upper front wall stands back at -HY + LOGGIA
    gpost = [-HX + 0.4 + i * (2 * HX - 0.8) / 8 for i in range(9)]
    for x in gpost:
        bb(x - 0.4, x + 0.4, GY0 + 0.15, GY0 + 0.95, Z1 + 0.45, Z2, 'Wood', drop=('-z', '+z'))
        for sgn in (-1, 1):
            if (x + sgn * 1.6) < -HX or (x + sgn * 1.6) > HX:
                continue
            beam3((x, GY0 + 0.55, Z2 - 2.4), (x + sgn * 1.7, GY0 + 0.55, Z2 - 0.5), 0.35, 0.35, 'Wood')
    bb(-HX - 0.4, HX + 0.4, GY0 + 0.1, GY0 + 1.0, Z2 - 0.6, Z2, 'Wood')
    # balustrade: handrail and turned balusters
    bb(-HX, HX, GY0 + 0.25, GY0 + 0.85, Z1 + 3.0, Z1 + 3.3, 'Wood')
    bb(-HX, HX, GY0 + 0.3, GY0 + 0.8, Z1 + 0.45, Z1 + 0.75, 'Wood')
    nb = 34
    for i in range(nb):
        x = -HX + 0.5 + i * (2 * HX - 1.0) / (nb - 1)
        if min(abs(x - p) for p in gpost) < 0.6:
            continue
        bb(x - 0.22, x + 0.22, GY0 + 0.45, GY0 + 0.65, Z1 + 0.75, Z1 + 3.0, 'Wood', drop=('-z', '+z'))
    # upper walls: front set back, sides and back on the stone walls
    up = {
        'front': dict(rot=0.0, d=HY - LOGGIA, u=(-HX, HX), win=[(-12.5, True), (-6.0, True), (0.0, False),
                                                              (6.0, True), (12.5, True)]),
        'back': dict(rot=math.pi, d=HY, u=(-HX, HX), win=[(-11.0, True), (-3.5, False), (3.5, True), (11.0, False)]),
        'left': dict(rot=-math.pi / 2, d=HX, u=(-HY + LOGGIA, HY), win=[(4.0, True)]),
        'right': dict(rot=math.pi / 2, d=HX, u=(-HY, HY - LOGGIA), win=[(-3.0, True)]),
    }
    door_up = True
else:
    up = {
        'front': dict(rot=0.0, d=HY, u=(-HX, HX), win=[(-8.5, True), (-4.0, False), (4.0, True), (8.5, 'closed')]),
        'back': dict(rot=math.pi, d=HY, u=(-HX, HX), win=[(-7.0, True), (7.0, False)]),
        'left': dict(rot=-math.pi / 2, d=HX, u=(-HY, HY), win=[(-11.0, False), (-3.6, True), (3.6, True),
                                                                (11.0, False)]),
        'right': dict(rot=math.pi / 2, d=HX, u=(-HY, HY), win=[(-11.0, True), (-3.6, 'closed'), (3.6, False),
                                                                (11.0, True)]),
    }
    door_up = True
for k, spec in up.items():
    holes = [(u - UPW['w'] / 2, u + UPW['w'] / 2, UPW['zb'], UPW['zb'] + UPW['h']) for u, lit in spec['win']]
    if VAR == 'B' and k == 'front':
        holes.append((-1.6, 1.6, Z1 + 0.45, Z1 + 6.0))      # balcony door
    u0, u1 = spec['u']
    if k in ('left', 'right'):
        u0, u1 = u0 + T, u1 - T
    fu0, fu1 = spec['u']
    if VAR == 'B' and k == 'front':
        u0, u1 = fu0, fu1 = -TCLIP - 0.3, TCLIP + 0.3
    wall(spec['rot'], spec['d'], u0, u1, Z1, Z2, holes, 'Plaster', bands=())
    framing(spec['rot'], spec['d'], fu0, fu1, Z1, Z2, holes, rails=[Z1 + 1.3], seed=sum(map(ord, k)))
    for u, lit in spec['win']:
        window(spec['rot'], spec['d'], u, UPW['zb'], UPW['w'], UPW['h'], lit, shutters=True, inner=False)
    # grime band at the foot of the upper walls (rain splash on the plaster above the stone string course)
    for a, b in free_spans(spec['u'][0] + 0.5, spec['u'][1] - 0.5, holes, Z1, Z1 + 0.9):
        wbox(spec['rot'], a, b, -spec['d'] - 0.03, -spec['d'] + 0.02, Z1 + 0.5, Z1 + 1.3, 'Grime', drop=('+y',))
if VAR == 'B':
    # balcony door (warm, open) at the gable
    quad(((-1.6, -HY + 0.5, Z1 + 0.45), (1.6, -HY + 0.5, Z1 + 0.45), (1.6, -HY + 0.5, Z1 + 6.0),
          (-1.6, -HY + 0.5, Z1 + 6.0)), 'Glow')
    bb(-2.0, 2.0, -HY - 0.4, -HY + 0.1, Z1 + 6.0, Z1 + 6.6, 'WoodD')


# ---------------------------------------------------------------- roof (gable roof, ridge along local X)
def gable_roof(xa, xb, half, zw, pitch, ovh, seed=0, skip=()):
    """Slate gable roof between local xa..xb, wall plates at |y| = half, z = zw; returns the ridge height."""
    ridge = zw + half * math.tan(pitch)
    RXW = xb - xa
    xc = (xa + xb) / 2
    for sgn in (-1, 1):
        ye = sgn * (half + ovh)
        ze = zw - ovh * math.tan(pitch)
        Ln = math.hypot(ye, ze - ridge)
        ang = -sgn * pitch
        cy_, cz_ = ye / 2, (ze + ridge) / 2
        cbox((RXW, Ln, 0.5), (xc, cy_, cz_ + 0.15), 'Roof', rot=(ang, 0, 0))
        M = Matrix.Translation((xc, cy_, cz_ + 0.15)) @ Matrix.Rotation(ang, 4, 'X')
        eave_t = sgn * Ln / 2
        upd = -sgn
        t, k = 1.1, 0
        rr_ = random.Random(seed + 31 + sgn)
        while t < Ln - 0.7:
            yl = eave_t + upd * (t + 0.55)
            mm = ('Roof', 'RoofB')[k % 2]
            splits = [0.0, 1.0] if k % 3 else [0.0, rr_.uniform(0.3, 0.7), 1.0]
            for a, b in zip(splits, splits[1:]):
                x0, x1 = xa + a * RXW, xa + b * RXW
                p = M @ Vector(((x0 + x1) / 2, yl, 0.33))
                cbox((x1 - x0 - (0.08 if len(splits) > 2 else 0.0), 1.15, 0.16), tuple(p), mm,
                     rot=(ang - upd * 0.06, 0, 0), drop=('-z',))
            t += 1.15
            k += 1
        p = M @ Vector((xc, eave_t + upd * 0.5, 0.33))
        p = M @ Vector((0, eave_t + upd * 0.5, 0.33))
        cbox((RXW + 0.1, 1.0, 0.2), tuple(p), 'RoofEdge', rot=(ang, 0, 0))
        pf = M @ Vector((0, sgn * (Ln / 2 + 0.05), -0.1))
        cbox((RXW + 0.3, 0.35, 0.6), tuple(pf), 'WoodD', rot=(ang, 0, 0))
        for sx in (-1, 1):
            if sx in skip:
                continue
            pb = M @ Vector((sx * (RXW / 2 + 0.1), 0, -0.05))
            cbox((0.4, Ln + 0.4, 0.8), tuple(pb), 'Wood', rot=(ang, 0, 0))
    cbox((RXW + 0.4, 0.9, 0.5), (xc, 0, ridge + 0.35), 'Wood')
    cbox((RXW + 0.3, 0.6, 0.35), (xc, 0, ridge + 0.7), 'RoofStrip')
    return ridge


def gable_wall(x0, sx, half, zw, ridge, round_win=False, lit=True):
    """Framed plaster gable triangle at local x = x0 (outer face towards sx)."""
    pts = [(-half, zw), (half, zw), (0.0, ridge)]
    prism([(p[0], p[1]) for p in pts], T, (x0 - sx * T / 2, 0, 0), 'Plaster', rot=(0, 0, math.pi / 2))
    xo = x0 + sx * 0.12
    bb(xo - 0.18, xo + 0.18, -half, half, zw, zw + 0.55, 'Wood')
    cz = zw + (ridge - zw) * 0.42
    hw = half * (1 - 0.42)
    bb(xo - 0.18, xo + 0.18, -hw, hw, cz, cz + 0.5, 'Wood')
    bb(xo - 0.18, xo + 0.18, -0.3, 0.3, zw, ridge - 0.4, 'Wood') if not round_win else None
    for sy in (-1, 1):
        beam3((xo, sy * (half - 0.3), zw + 0.55), (xo, sy * hw * 0.35, cz), 0.4, 0.45, 'Wood')
        beam3((xo, sy * hw * 0.9, cz + 0.5), (xo, sy * 0.35, ridge - 2.0), 0.4, 0.45, 'Wood')
        for f in (0.33, 0.66):
            yy = sy * half * f
            ztop = zw + (ridge - zw) * (1 - abs(yy) / half) - 0.3
            if not round_win:
                bb(xo - 0.18, xo + 0.18, yy - 0.25, yy + 0.25, zw + 0.55, min(cz, ztop), 'Wood')
    if round_win:
        # great sun window: warm disc with a ring of stone, twelve spokes and a gold hub
        rc = (cz + 0.25 + ridge) / 2 - 1.8
        R = min(3.5, (ridge - cz) * 0.3)
        cyl(R, 0.2, (x0 + sx * 0.05, 0, rc), 'Glow' if lit else 'DarkGlass', segs=16, rot=(0, math.pi / 2, 0))
        bm_ = bmesh.new()
        n = 16
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            pts_ = [(R * math.cos(a0), R * math.sin(a0)), ((R + 0.9) * math.cos(a0), (R + 0.9) * math.sin(a0)),
                    ((R + 0.9) * math.cos(a1), (R + 0.9) * math.sin(a1)), (R * math.cos(a1), R * math.sin(a1))]
        bm_.free()
        for i in range(16):
            a0, a1 = 2 * math.pi * i / 16, 2 * math.pi * (i + 1) / 16
            pts_ = [(R * math.cos(a0), R * math.sin(a0)), ((R + 0.9) * math.cos(a0), (R + 0.9) * math.sin(a0)),
                    ((R + 0.9) * math.cos(a1), (R + 0.9) * math.sin(a1)), (R * math.cos(a1), R * math.sin(a1))]
            prism(pts_, 0.6, (x0 + sx * 0.25, 0, rc), ('StoneL', 'StoneM')[i % 2], rot=(0, 0, math.pi / 2))
        for i in range(12):
            a = 2 * math.pi * i / 12
            beam3((x0 + sx * 0.3, 0, rc), (x0 + sx * 0.3, R * math.cos(a), rc + R * math.sin(a)), 0.18, 0.18, 'WoodD')
        cyl(0.8, 0.4, (x0 + sx * 0.1, 0, rc), 'Gold', segs=10, rot=(0, math.pi / 2, 0))
        cyl(R * 0.5, 0.25, (x0 + sx * 0.2, 0, rc), 'WoodD', segs=12, rot=(0, math.pi / 2, 0), caps=False)


def dormer(dx, sgn, half, zw, pitch, dw=3.6, dh=4.0, dd=4.2, lit=True, big=False):
    """Gabled dormer on the slope facing sgn (local -y for sgn=-1)."""
    dy0 = sgn * (half - 1.2)
    dz0 = zw + 1.2 * math.tan(pitch) - 0.2
    y_in = dy0 - sgn * dd
    y0, y1 = sorted((dy0, y_in))
    bb(dx - dw / 2, dx + dw / 2, y0, y1, dz0, dz0 + dh, 'Plaster')
    face = dy0 + sgn * 0.05
    for e in (dx - dw / 2, dx + dw / 2):
        bb(e - 0.25, e + 0.25, min(face, face - sgn * 0.45), max(face, face - sgn * 0.45), dz0, dz0 + dh, 'Wood')
    bb(dx - dw / 2, dx + dw / 2, min(face, face - sgn * 0.45), max(face, face - sgn * 0.45), dz0 - 0.3, dz0 + 0.3,
       'Wood')
    vo = dy0 + sgn * 0.08
    ww, wh = dw * 0.5, dh * 0.62
    pts = [(dx - ww / 2, vo, dz0 + 0.6), (dx + ww / 2, vo, dz0 + 0.6), (dx + ww / 2, vo, dz0 + 0.6 + wh),
           (dx - ww / 2, vo, dz0 + 0.6 + wh)]
    quad(pts if sgn < 0 else pts[::-1], 'Glow' if lit else 'DarkGlass')
    bb(dx - 0.08, dx + 0.08, min(vo, vo + sgn * 0.15), max(vo, vo + sgn * 0.15), dz0 + 0.6, dz0 + 0.6 + wh, 'WoodD')
    bb(dx - ww / 2, dx + ww / 2, min(vo, vo + sgn * 0.15), max(vo, vo + sgn * 0.15), dz0 + 0.6 + wh * 0.6,
       dz0 + 0.75 + wh * 0.6, 'WoodD')
    for e in (dx - ww / 2 - 0.55, dx + ww / 2 + 0.05):
        bb(e, e + 0.5, min(vo, vo + sgn * 0.3), max(vo, vo + sgn * 0.3), dz0 + 0.5, dz0 + 0.7 + wh, 'Shutter')
    dpitch = math.radians(55)
    dr_h = (dw / 2 + 0.5) * math.tan(dpitch)
    for s2 in (-1, 1):
        Ln = (dw / 2 + 0.7) / math.cos(dpitch)
        cbox((Ln, dd + 1.0, 0.3), (dx + s2 * (dw / 2 + 0.5) / 2, (y0 + y1) / 2 + sgn * 0.5,
                                    dz0 + dh + dr_h / 2 - 0.1), 'Roof', rot=(0, -s2 * dpitch, 0))
    prism([(-dw / 2 - 0.2, 0.0), (dw / 2 + 0.2, 0.0), (0.0, dr_h - 0.2)], 0.3, (dx, dy0 + sgn * 0.1, dz0 + dh),
          'Plaster')
    for s2 in (-1, 1):
        beam3((dx + s2 * (dw / 2 + 0.6), dy0 + sgn * 0.45, dz0 + dh - 0.2), (dx, dy0 + sgn * 0.45, dz0 + dh + dr_h + 0.1),
              0.32, 0.38, 'Wood')
    if big:
        # a small lozenge crest in the dormer gable
        cbox((0.8, 0.12, 0.8), (dx, dy0 + sgn * 0.35, dz0 + dh + dr_h * 0.38), 'Gold', rot=(0, math.pi / 4, 0))


_sec('roof')
PITCH = math.radians(55 if VAR == 'A' else 57)
if VAR == 'A':
    OVX = 1.0
    RIDGE = gable_roof(-HX - OVX, HX + OVX, HY, Z2, PITCH, 1.8, seed=3)
    for sx in (-1, 1):
        gable_wall(sx * HX, sx, HY, Z2, RIDGE, round_win=False)
    # ceiling of the upper floor is the roof itself; dormers: a big middle one and two small, two on the back
    dormer(0.0, -1, HY, Z2, PITCH, dw=5.6, dh=5.0, dd=5.4, big=True)
    dormer(-9.5, -1, HY, Z2, PITCH, lit=True)
    dormer(9.5, -1, HY, Z2, PITCH, lit=False)
    dormer(4.0, 1, HY, Z2, PITCH, lit=True)
    # gable windows (left gable; the right gable carries the chimney)
    for yy, lit in ((-2.6, True), (2.6, False)):
        window(-math.pi / 2, HX, -yy, Z2 + 2.6, 1.8, 2.6, lit, shutters=True, inner=False)
else:
    FRAME[0] = Matrix.Rotation(math.pi / 2, 4, 'Z')      # local x -> world y, local y -> world -x
    HOOD = 3.6
    RIDGE = gable_roof(-HY - HOOD, HY + 1.4, HX, Z2, PITCH, 1.8, seed=3)
    gable_wall(-HY, -1, HX, Z2, RIDGE, round_win=True, lit=True)
    gable_wall(HY, 1, HX, Z2, RIDGE, round_win=False)
    for sgn in (-1, 1):
        dormer(-6.0, sgn, HX, Z2, PITCH, lit=sgn < 0)
        dormer(6.0, sgn, HX, Z2, PITCH, lit=sgn > 0)
    # big curved braces under the projecting hood (from the gable corners up to the barge boards)
    for sy in (-1, 1):
        for f in (0.15, 0.55):
            yy = sy * HX * (1 - f)
            zt = Z2 + (RIDGE - Z2) * f - 0.6
            beam3((-HY - 0.2, yy, zt - 3.6), (-HY - HOOD + 0.4, yy, zt + 0.2), 0.55, 0.55, 'Wood')
            bb(-HY - HOOD + 0.2, -HY - 0.1, yy - 0.3, yy + 0.3, zt - 0.1, zt + 0.5, 'WoodD')
    # hood soffit board under the projection
    FRAME[0] = None

# chimney (A: right gable; B: back gable) from the fireplace through the roof
ROOF[0] = False
_sec('chimney')
if VAR == 'A':
    cx0, cx1, cy0, cy1 = HX, HX + 3.6, -3.3, 3.3
else:
    cx0, cx1, cy0, cy1 = -3.3, 3.3, HY, HY + 3.6
ztop = RIDGE + 3.5
bb(cx0, cx1, cy0, cy1, -1.5, ztop, 'StoneW', drop=('-z',))
rc = random.Random(9)
z = 0.0
k = 0
while z < ztop - 1.0:
    h = 1.3
    if k % 2:
        z += h
        k += 1
        continue
    if VAR == 'A':
        bb(cx1 - 0.02, cx1 + 0.18, cy0 + 0.1 + (k // 2 % 2) * 0.8, cy1 - 0.1 - ((k // 2 + 1) % 2) * 0.8, z + 0.07, z + h - 0.07,
           ('StoneM', 'StoneL', 'StoneD')[rc.randrange(3)], drop=('-x',))
    else:
        bb(cx0 + 0.1 + (k // 2 % 2) * 0.8, cx1 - 0.1 - ((k // 2 + 1) % 2) * 0.8, cy1 - 0.02, cy1 + 0.18, z + 0.07, z + h - 0.07,
           ('StoneM', 'StoneL', 'StoneD')[rc.randrange(3)], drop=('-y',))
    z += h
    k += 1
bb(cx0 - 0.35, cx1 + 0.35, cy0 - 0.35, cy1 + 0.35, ztop, ztop + 0.6, 'StoneL')
for dx in (-0.7, 0.7):
    mxc, myc = (cx0 + cx1) / 2, (cy0 + cy1) / 2
    cyl(0.45, 1.4, (mxc + (dx if VAR == 'A' else 0), myc + (0 if VAR == 'A' else dx), ztop + 0.6), 'StoneD', segs=6)
    cyl(0.35, 0.2, (mxc + (dx if VAR == 'A' else 0), myc + (0 if VAR == 'A' else dx), ztop + 1.9), 'Soot', segs=6)
bb(cx0 - 0.02, cx1 + 0.02, cy0 - 0.02, cy1 + 0.02, ztop - 2.5, ztop, 'Soot', drop=('-z', '+z'))
# v4: ragged soot tongues running down from the sooty top on the three outer faces, soot on the cap round the pots
rcs = random.Random(19)
for (fx, fy) in ((0, 1), (1, 0), (-1, 0)) if VAR == 'B' else ((1, 0), (0, 1), (0, -1)):
    for k in range(3):
        f = (k + 0.5) / 3 + rcs.uniform(-0.08, 0.08)
        ln = rcs.uniform(1.2, 3.2)
        ww = rcs.uniform(0.35, 0.6)
        if fy:
            x_ = cx0 + (cx1 - cx0) * f
            y_ = (cy1 + 0.2) if fy > 0 else (cy0 - 0.2)
            pts_ = [(x_ - ww, y_, ztop - 2.45), (x_ + ww, y_, ztop - 2.45), (x_ + 0.08, y_, ztop - 2.5 - ln),
                    (x_ - 0.08, y_, ztop - 2.5 - ln)]
        else:
            y_ = cy0 + (cy1 - cy0) * f
            x_ = (cx1 + 0.03) if fx > 0 else (cx0 - 0.03)
            pts_ = [(x_, y_ - ww, ztop - 2.45), (x_, y_ + ww, ztop - 2.45), (x_, y_ + 0.08, ztop - 2.5 - ln),
                    (x_, y_ - 0.08, ztop - 2.5 - ln)]
        quad(pts_, 'Soot', face=(fx, fy, 0))
quad(((cx0 - 0.2, cy0 - 0.2, ztop + 0.61), (cx1 + 0.2, cy0 - 0.2, ztop + 0.61), (cx1 + 0.2, cy1 + 0.2, ztop + 0.61),
      (cx0 - 0.2, cy1 + 0.2, ztop + 0.61)), 'Soot', face=(0, 0, 1))


# ================================================================ towers
def pennant(base, yaw, length=5.0, m='BanRed'):
    """Long swallow-tailed pennant flying from a mast top, along local +x rotated by yaw."""
    pts = [(0.0, 0.0), (length, -0.5), (length * 0.82, -0.85), (length, -1.3), (0.0, -1.5)]
    prism(pts, 0.1, base, m, rot=(0, 0, yaw))


def finial(x, y, z, h=4.0, pen=True, pen_m='BanRed', yaw=0.6):
    cyl(0.5, 0.6, (x, y, z), 'Iron', segs=6, r2=0.3)
    cyl(0.12, h, (x, y, z + 0.6), 'Iron', segs=5)
    ico(0.38, (x, y, z + 1.5), 'Gold', sub=0)
    cyl(0.2, 0.8, (x, y, z + h + 0.6), 'Gold', segs=4, r2=0.0)
    if pen:
        pennant((x, y, z + h + 0.2), yaw, 4.8, pen_m)


_sec('tower(s)')
if VAR == 'A':
    TX0_, TX1_, TY0_, TY1_ = -HX - 9.0, -HX, FRONT - 5.5, FRONT + 3.5
    TZ = 29.0
    tcx_, tcy_ = (TX0_ + TX1_) / 2, (TY0_ + TY1_) / 2
    th = (TX1_ - TX0_) / 2
    bb(TX0_, TX1_, TY0_, TY1_, PLAT - 2.0, TZ, 'Mortar', drop=('-z',))
    CX, CY = tcx_, tcy_
    tw = {'front': 0.0, 'left': -math.pi / 2, 'back': math.pi, 'right': math.pi / 2}
    slits = {'front': [(0.0, 13.0), (0.0, 20.5), (-2.2, 6.5)], 'left': [(0.0, 9.5), (0.0, 17.0), (0.0, 24.0)],
             'back': [(0.0, 15.0)], 'right': [(0.0, 22.0)]}
    for k, r_ in tw.items():
        holes = [(u - 0.55, u + 0.55, z, z + 2.6) for u, z in slits[k]]
        if k == 'front':
            holes.append((-1.7, 1.7, PLAT, PLAT + 7.2))
        z0 = PLAT - 1.5
        if k == 'right':      # mostly against the hall wall: only the stone core shows in front of it
            masonry(r_, th, -th, FRONT - tcy_ - 0.3, z0, TZ - 0.8, holes, seed=105, full=True, row=1.6, piece=3.4)
            masonry(r_, th, FRONT - tcy_ + 0.5, th, Z1, TZ - 0.8, holes, seed=106, full=False, row=1.6, piece=3.4,
                    prob=0.45)
        else:
            masonry(r_, th, -th, th, z0, TZ - 0.8, holes, seed=100 + len(k), full=k in ('front', 'left'),
                    row=1.6, piece=3.4, moss_to=PLAT + 1.6, prob=0.5)
        for u, z in slits[k]:
            p0 = L(r_, u - 0.55, -th - 0.02, z)
            quad((L(r_, u - 0.55, -th - 0.05, z), L(r_, u + 0.55, -th - 0.05, z), L(r_, u + 0.55, -th - 0.05, z + 2.6),
                  L(r_, u - 0.55, -th - 0.05, z + 2.6)), 'Glow' if (z + len(k)) % 3 != 1 else 'DarkGlass')
            wbox(r_, u - 0.9, u + 0.9, -th - 0.35, -th + 0.02, z - 0.35, z, 'StoneL', drop=('+y',))
            wbox(r_, u - 0.9, u + 0.9, -th - 0.35, -th + 0.02, z + 2.6, z + 3.1, 'StoneL', drop=('+y',))
        # string course and the machicolation: corbels under a projecting parapet
        wbox(r_, -th - 0.4, th + 0.4, -th - 0.4, -th + 0.02, 14.6, 15.2, 'StoneL', drop=('+y',))
        for i in range(5):
            u = -th + 0.9 + i * (2 * th - 1.8) / 4
            wbox(r_, u - 0.4, u + 0.4, -th - 1.0, -th + 0.02, TZ - 1.4, TZ, 'StoneL', drop=('+y',))
        wbox(r_, -th - 1.1, th + 1.1, -th - 1.1, -th - 0.1, TZ, TZ + 1.6, 'StoneM', drop=())
    # tower door (closed, iron-bound) with a stone lintel
    wbox(0.0, -1.7, 1.7, -th + 0.2, -th + 0.5, PLAT, PLAT + 7.2, 'Door')
    for z in (PLAT + 1.5, PLAT + 4.5):
        wbox(0.0, -1.6, 1.6, -th - 0.0, -th + 0.2, z, z + 0.25, 'Iron')
    wbox(0.0, -2.3, 2.3, -th - 0.45, -th + 0.02, PLAT + 7.2, PLAT + 8.1, 'StoneL', drop=('+y',))
    CX, CY = 0.0, 0.0
    quoins(TX0_ - 0.25, TY0_ - 0.25, -1, -1, PLAT - 1.4, TZ - 1.5, seed=31)
    quoins(TX1_ + 0.25, TY0_ - 0.25, 1, -1, PLAT - 1.4, TZ - 1.5, seed=32)
    # open lookout: floor, corner posts with braces, railing, a lantern inside, then the slate spire
    LZ0, LZ1 = TZ + 1.6, TZ + 8.0
    bb(TX0_ - 0.9, TX1_ + 0.9, TY0_ - 0.9, TY1_ + 0.9, TZ + 1.4, LZ0, 'FloorB')
    for x in (TX0_ - 0.6, tcx_ - 1.6, tcx_ + 1.6, TX1_ + 0.6):
        for y in (TY0_ - 0.6, TY1_ + 0.6):
            bb(x - 0.35, x + 0.35, y - 0.35, y + 0.35, LZ0, LZ1, 'Wood', drop=('-z',))
    for y in (tcy_ - 1.6, tcy_ + 1.6):
        for x in (TX0_ - 0.6, TX1_ + 0.6):
            bb(x - 0.35, x + 0.35, y - 0.35, y + 0.35, LZ0, LZ1, 'Wood', drop=('-z',))
    for (a0, a1, side) in ((TX0_ - 0.6, TX1_ + 0.6, 'y0'), (TX0_ - 0.6, TX1_ + 0.6, 'y1')):
        y = TY0_ - 0.6 if side == 'y0' else TY1_ + 0.6
        bb(a0, a1, y - 0.3, y + 0.3, LZ0 + 2.6, LZ0 + 2.9, 'Wood')
        bb(a0, a1, y - 0.3, y + 0.3, LZ1 - 0.8, LZ1, 'Wood')
    for x in (TX0_ - 0.6, TX1_ + 0.6):
        bb(x - 0.3, x + 0.3, TY0_ - 0.6, TY1_ + 0.6, LZ0 + 2.6, LZ0 + 2.9, 'Wood')
        bb(x - 0.3, x + 0.3, TY0_ - 0.6, TY1_ + 0.6, LZ1 - 0.8, LZ1, 'Wood')
    # arched heads in every bay (two braces meeting under the plate)
    bays_x = [(TX0_ - 0.6, tcx_ - 1.6), (tcx_ - 1.6, tcx_ + 1.6), (tcx_ + 1.6, TX1_ + 0.6)]
    for (a, b) in bays_x:
        for y in (TY0_ - 0.6, TY1_ + 0.6):
            m_ = (a + b) / 2
            beam3((a + 0.3, y, LZ1 - 2.4), (m_, y, LZ1 - 0.8), 0.3, 0.35, 'Wood')
            beam3((b - 0.3, y, LZ1 - 2.4), (m_, y, LZ1 - 0.8), 0.3, 0.35, 'Wood')
    bays_y = [(TY0_ - 0.6, tcy_ - 1.6), (tcy_ - 1.6, tcy_ + 1.6), (tcy_ + 1.6, TY1_ + 0.6)]
    for (a, b) in bays_y:
        for x in (TX0_ - 0.6, TX1_ + 0.6):
            m_ = (a + b) / 2
            beam3((x, a + 0.3, LZ1 - 2.4), (x, m_, LZ1 - 0.8), 0.3, 0.35, 'Wood')
            beam3((x, b - 0.3, LZ1 - 2.4), (x, m_, LZ1 - 0.8), 0.3, 0.35, 'Wood')
    # the watch lantern (warm, the tower's light) on a post in the middle
    cyl(0.2, 2.6, (tcx_, tcy_, LZ0), 'Metal', segs=5)
    cbox((1.2, 1.2, 1.6), (tcx_, tcy_, LZ0 + 3.4), 'Flame')
    cyl(0.95, 0.8, (tcx_, tcy_, LZ0 + 4.2), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    lights.append(((tcx_, tcy_, LZ0 + 3.4), 600.0, WARM))
    # spire: square slate pyramid with flared eaves and shingle rings, small gablets, finial and pennant
    SR = (th + 1.6) * math.sqrt(2)
    SPZ = LZ1 + 17.0
    cyl(SR, 1.0, (tcx_, tcy_, LZ1 - 0.2), 'TEdge', segs=4, r2=SR * 0.9, rot=(0, 0, math.pi / 4))
    cyl(SR * 0.9, SPZ - LZ1 - 0.8, (tcx_, tcy_, LZ1 + 0.8), 'TRoof', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    for k in range(1, 9):
        f = k / 10.0
        rr_ = SR * 0.9 * (1 - f) + 0.12
        cyl(rr_, 0.3, (tcx_, tcy_, LZ1 + 0.8 + (SPZ - LZ1 - 0.8) * f - 0.15), ('TStrip', 'TRoofB')[k % 2], segs=4,
            r2=rr_ - 0.2, rot=(0, 0, math.pi / 4), caps=False)
    for (dx_, dy_, yaw_) in ((0, -1, 0.0), (-1, 0, -math.pi / 2)):
        gx_, gy_ = tcx_ + dx_ * (th - 0.6), tcy_ + dy_ * (th - 0.6)
        gz_ = LZ1 + 3.0
        prism([(-1.4, 0.0), (1.4, 0.0), (1.4, 2.4), (0.0, 4.0), (-1.4, 2.4)], 1.6, (gx_, gy_, gz_), 'Plaster',
              rot=(0, 0, yaw_))
        prism([(-0.6, 0.6), (0.6, 0.6), (0.6, 2.2), (0.0, 2.8), (-0.6, 2.2)], 1.7, (gx_, gy_, gz_), 'Glow',
              rot=(0, 0, yaw_))
        for s2 in (-1, 1):
            p0 = Vector((gx_, gy_, gz_)) + Matrix.Rotation(yaw_, 4, 'Z') @ Vector((s2 * 1.75, -0.2, 2.1))
            p1 = Vector((gx_, gy_, gz_)) + Matrix.Rotation(yaw_, 4, 'Z') @ Vector((0, -0.2, 4.35))
            beam3(tuple(p0), tuple(p1), 2.6, 0.3, 'TRoof')
    finial(tcx_, tcy_, SPZ - 0.4, h=4.5, pen_m='BanRed', yaw=0.4)
    TOWER_TOP = SPZ + 5.0
else:
    TR = 4.7
    TZ = 26.0
    rt_ = random.Random(77)
    for sx in (-1, 1):
        tx, ty = sx * (HX + 0.6), FRONT + 0.4
        z = PLAT - 2.0
        k = 0
        bands = 0
        cyl(TR - 0.08, TZ - z, (tx, ty, z), 'Mortar', segs=24, caps=False)
        # v4: real coursed blocks (running bond: every other course shifted by half a block), each block proud of the
        # mortar core by 0.08-0.2 (at most 0.15 past the tower face), joints 0.12; the hidden quarter inside the hall
        # is skipped. The foot (z 0-2 over the terrace) is a band of soot-dark and mossy stones.
        NB = 12
        step_a = 2 * math.pi / NB
        gap_a = 0.12 / TR
        while z < TZ - 0.5:
            h = 1.35 if z > PLAT + 0.5 else (PLAT + 0.5 - z + 0.7)
            off = (k % 2) * step_a / 2 + 0.05 * sx
            for i in range(NB):
                a0 = off + i * step_a + gap_a / 2
                a1 = a0 + step_a - gap_a
                am = (a0 + a1) / 2
                mx_, my_ = tx + TR * math.cos(am), ty + TR * math.sin(am)
                if -HX + 0.3 < mx_ < HX - 0.3 and my_ > FRONT + 0.3 and \
                        z + h < Z2 + (HX - abs(mx_)) * math.tan(PITCH) - 0.3:
                    continue        # inside the hall walls or under its roof
                if rt_.random() < 0.12:     # one block in eight is a long one (two bays, no joint): breaks the grid
                    a1 = min(a1 + step_a * 0.5, off + (i + 1) * step_a + step_a / 2 - gap_a / 2)
                tone = ('StoneM', 'StoneW', 'StoneL', 'StoneM', 'StoneD')[rt_.randrange(5)]
                zr = z - PLAT
                if zr < 2.0:
                    q = rt_.random()
                    tone = 'Soot' if q < 0.3 else ('Moss' if q < 0.55 else ('Dirt' if q < 0.8 else 'StoneD'))
                elif zr < 3.4 and rt_.random() < 0.45:
                    tone = 'Dirt' if rt_.random() < 0.6 else 'Moss'
                arc_block(tx, ty, TR + rt_.uniform(0.0, 0.12), a0, a1, z + 0.06, z + h - 0.06, tone)
            z += h
            k += 1
        # moss clumps and a soot skirt where the tower meets the paving
        for i in range(3):
            a = -math.pi / 2 + sx * (0.5 + i * 0.8)
            ico(rt_.uniform(0.5, 0.8), (tx + (TR + 0.25) * math.cos(a), ty + (TR + 0.25) * math.sin(a), PLAT + 0.15),
                'Moss' if i % 2 == 0 else 'Grass', sub=0, scale=(1.4, 1.0, 0.45), jitter=0.2, seed=300 + i + 10 * sx)
        # slit windows facing the street and the outside
        for (ang, zz, lit) in ((-math.pi / 2, 8.0, True), (-math.pi / 2 + sx * 0.9, 14.5, True),
                               (-math.pi / 2, 20.5, False), (math.pi / 2 + sx * 1.2, 12.0, True),
                               (sx * 0.0 + (0.0 if sx > 0 else math.pi), 17.0, True)):
            px, py = tx + (TR + 0.16) * math.cos(ang), ty + (TR + 0.16) * math.sin(ang)
            cbox((1.0, 0.2, 2.6), (px, py, zz + 1.3), 'Glow' if lit else 'DarkGlass', rot=(0, 0, ang + math.pi / 2))
            cbox((1.8, 0.5, 0.45), (px, py, zz - 0.2), 'StoneL', rot=(0, 0, ang + math.pi / 2))
            cbox((1.8, 0.5, 0.5), (px, py, zz + 2.85), 'StoneL', rot=(0, 0, ang + math.pi / 2))
        # corbel ring and a jettied timber ring with windows
        for i in range(12):
            a = 2 * math.pi * i / 12
            cbox((0.7, 1.2, 1.3), (tx + (TR + 0.4) * math.cos(a), ty + (TR + 0.4) * math.sin(a), TZ - 0.6), 'StoneL',
                 rot=(0, 0, a + math.pi / 2), drop=('+y',))
        cyl(TR + 1.0, 0.5, (tx, ty, TZ), 'WoodD', segs=12)
        cyl(TR + 0.8, 4.6, (tx, ty, TZ + 0.5), 'Plaster', segs=12, caps=False)
        for i in range(12):
            a = 2 * math.pi * i / 12 + math.pi / 12
            px, py = tx + (TR + 0.95) * math.cos(a), ty + (TR + 0.95) * math.sin(a)
            cbox((0.45, 0.3, 4.6), (px, py, TZ + 2.8), 'Wood', rot=(0, 0, a + math.pi / 2))
            if i % 3 == 1:
                a2 = a + math.pi / 12
                px, py = tx + (TR + 0.86) * math.cos(a2), ty + (TR + 0.86) * math.sin(a2)
                cbox((1.3, 0.15, 2.2), (px, py, TZ + 2.4), 'Glow', rot=(0, 0, a2 + math.pi / 2))
        cyl(TR + 1.0, 0.45, (tx, ty, TZ + 4.6), 'Wood', segs=12, caps=False)
        # conical slate roof with shingle rings, flared eave
        CZ0, CZ1 = TZ + 5.0, TZ + 21.0
        cyl(TR + 2.2, 1.0, (tx, ty, CZ0 - 0.4), 'TEdge', segs=12, r2=TR + 1.8)
        cyl(TR + 1.8, CZ1 - CZ0 - 0.6, (tx, ty, CZ0 + 0.6), 'Roof2', segs=12, r2=0.0)
        for kk in range(1, 7):
            f = kk / 8.0
            rr_ = (TR + 1.8) * (1 - f) + 0.1
            cyl(rr_, 0.32, (tx, ty, CZ0 + 0.6 + (CZ1 - CZ0 - 0.6) * f - 0.16), ('TStrip', 'TEdge')[kk % 2],
                segs=12, r2=rr_ - 0.18, caps=False)
        finial(tx, ty, CZ1 - 0.5, h=4.0, pen_m=('BanBlue', 'BanRed')[sx > 0], yaw=0.5)
    TOWER_TOP = TZ + 25.0
    # buttresses along the sides (between the windows)
    for sx in (-1, 1):
        for yy in (-7.3, 0.0, 7.3):
            x0 = sx * HX
            for (out_, ztop_) in ((2.2, 5.0), (1.4, 10.4)):
                bb(min(x0, x0 + sx * out_), max(x0, x0 + sx * out_), yy - 0.9, yy + 0.9, PLAT - 2.0 if out_ > 2 else 4.6,
                   ztop_, 'StoneM' if out_ > 2 else 'StoneW', drop=('-z',))
                prism([(0.0, 0.0), (out_, 0.0), (0.0, 1.2)], 1.9, (x0, yy, ztop_), 'StoneL',
                      rot=(0, 0, 0 if sx > 0 else math.pi))


# ================================================================ facade banners, balcony (B)
_sec('banner wall')
if VAR == 'A':
    BAN_Z = Z1 - 0.45
    bxs = (-15.3, -10.6, -5.9, 5.9, 10.6, 15.3)
    BAN_Y = -HY - 1.05
    # the banner beam: a heavy beam under the loggia edge with iron hooks
    bb(-HX - 0.3, HX + 0.3, BAN_Y - 0.35, BAN_Y + 0.4, BAN_Z, BAN_Z + 0.75, 'WoodD')
    blen = 6.2
else:
    # cantilevered balcony at Z1 across the gable front on curved brackets
    ROOF[0] = True
    BY0 = -HY - 2.8
    bb(-HX + 0.8, HX - 0.8, BY0, -HY, Z1 - 0.05, Z1 + 0.45, 'FloorA')
    bb(-HX + 0.7, HX - 0.7, BY0 - 0.15, BY0 + 0.4, Z1 - 0.5, Z1 + 0.55, 'WoodD')
    bb(-HX + 0.8, HX - 0.8, BY0 + 0.1, BY0 + 0.6, Z1 + 3.0, Z1 + 3.3, 'Wood')
    bb(-HX + 0.8, HX - 0.8, BY0 + 0.1, BY0 + 0.6, Z1 + 0.45, Z1 + 0.75, 'Wood')
    for i in range(28):
        x = -HX + 1.2 + i * (2 * HX - 2.4) / 27
        bb(x - 0.22, x + 0.22, BY0 + 0.25, BY0 + 0.45, Z1 + 0.75, Z1 + 3.0, 'Wood', drop=('-z', '+z'))
    for x in (-HX + 0.9, HX - 0.9):
        bb(x - 0.3, x + 0.3, BY0, -HY, Z1 + 0.45, Z1 + 3.3, 'Wood')
    ROOF[0] = False
    for x in (-12.5, -8.8 + 3.0 - 3.0, -3.5, 3.5, 8.8, 12.5)[::1]:
        if abs(x) == 8.8:
            continue
        beam3((x, -HY - 0.1, Z1 - 3.8), (x, BY0 + 0.4, Z1 - 0.4), 0.55, 0.55, 'Wood')
    BAN_Z = Z1 - 0.5
    bxs = (-12.0, -5.9, 5.9, 12.0)
    BAN_Y = BY0 + 0.3
    blen = 6.6
for i, x in enumerate(bxs):
    hang_len = blen - (0.6 if i % 2 else 0.0)
    banner((x, BAN_Y - 0.05, BAN_Z - 0.2), 0.0, 2.7, hang_len, BAN_M[i % 6], CHARGES[i % 6],
           cm='Gold' if i % 2 == 0 else 'Bone', thick=0.14)
    for sx in (-0.8, 0.8):    # hanging cords
        bb(x + sx - 0.04, x + sx + 0.04, BAN_Y - 0.1, BAN_Y, BAN_Z - 0.2, BAN_Z + 0.1, 'Metal')

# wall lanterns flanking the portal
for sx in (-1, 1):
    x = sx * (ARCH_R + 2.5)
    bb(x - 0.12, x + 0.12, -HY - 1.3, -HY, 7.6, 7.85, 'Metal')
    cbox((0.7, 0.7, 1.0), (x, -HY - 1.2, 7.0), 'Flame')
    cyl(0.6, 0.5, (x, -HY - 1.2, 7.5), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    cbox((0.8, 0.8, 0.12), (x, -HY - 1.2, 6.45), 'Metal')
lights.append(((0.0, -HY - 4.5, 8.5), 1100.0, WARM))     # portal lanterns + the banner wall


# ================================================================ courtyard: recruitment board, trophies, braziers
_sec('courtyard props')
# recruitment board (left of the path, facing the stairs): two posts, a planked board under a little roof, notices
RBX, RBY = -9.5, CY0 + 4.5
for sx in (-1, 1):
    bb(RBX + sx * 3.3 - 0.25, RBX + sx * 3.3 + 0.25, RBY - 0.25, RBY + 0.25, PLAT, PLAT + 7.0, 'Wood', drop=('-z',))
    bb(RBX + sx * 3.3 - 0.45, RBX + sx * 3.3 + 0.45, RBY - 0.45, RBY + 0.45, PLAT, PLAT + 0.5, 'StoneM', drop=('-z',))
bb(RBX - 3.1, RBX + 3.1, RBY - 0.1, RBY + 0.15, PLAT + 1.8, PLAT + 5.6, 'WoodD')
for k in range(5):
    x = RBX - 2.8 + k * 1.4
    bb(x - 0.05, x + 0.05, RBY - 0.18, RBY - 0.1, PLAT + 1.8, PLAT + 5.6, 'Wood')
bb(RBX - 3.4, RBX + 3.4, RBY - 0.3, RBY + 0.2, PLAT + 5.6, PLAT + 6.2, 'Wood')
bb(RBX - 3.4, RBX + 3.4, RBY - 0.3, RBY + 0.2, PLAT + 1.5, PLAT + 1.8, 'Wood')
for s2 in (-1, 1):
    cbox((7.4, 1.4, 0.18), (RBX, RBY + s2 * 0.55, PLAT + 7.2), 'TRoof', rot=(s2 * 0.6, 0, 0))
bb(RBX - 3.7, RBX + 3.7, RBY - 0.15, RBY + 0.15, PLAT + 7.4, PLAT + 7.75, 'Wood')
rn = random.Random(12)
for k in range(9):
    x = RBX - 2.4 + (k % 4) * 1.55 + rn.uniform(-0.2, 0.2)
    z = PLAT + 2.2 + (k // 4) * 1.15 + rn.uniform(-0.1, 0.15)
    w, h = rn.uniform(0.9, 1.3), rn.uniform(0.8, 1.15)
    cbox((w, 0.05, h), (x, RBY - 0.22, z + h / 2), ('Paper', 'PaperD')[k % 2], rot=(0, rn.uniform(-0.12, 0.12), 0))
    cbox((0.16, 0.06, 0.16), (x, RBY - 0.26, z + h - 0.12), 'Seal' if k % 3 else 'Iron')
cbox((1.6, 0.06, 0.6), (RBX, RBY - 0.22, PLAT + 5.15), 'Gold')
# a lantern hanging from an iron arm on the right post
bb(RBX + 3.3, RBX + 4.6, RBY - 0.1, RBY + 0.1, PLAT + 6.4, PLAT + 6.6, 'Metal')
cbox((0.5, 0.5, 0.7), (RBX + 4.4, RBY, PLAT + 5.8), 'Flame')

# dragon skull trophy on a dark stone plinth (right of the path), in its own local frame
# v4: lofted skull (cranium, cheekbones, deep eye sockets under brow ridges, nasal pits), two rows of teeth with fangs,
# an open lower jaw, ridged swept-back horns and a row of crest spikes; old bone #A89A80
SKX, SKY = 10.0, CY0 + 6.0
bb(SKX - 3.4, SKX + 3.4, SKY - 2.8, SKY + 2.8, PLAT - 0.2, PLAT + 0.35, 'StoneD', drop=('-z',))
bb(SKX - 3.0, SKX + 3.0, SKY - 2.4, SKY + 2.4, PLAT + 0.35, PLAT + 1.05, 'StoneD', bevel=0.12)
bb(SKX - 3.15, SKX + 3.15, SKY - 2.55, SKY + 2.55, PLAT + 1.05, PLAT + 1.35, 'Mortar', bevel=0.08)
bb(SKX - 1.1, SKX + 1.1, SKY - 2.46, SKY - 2.38, PLAT + 0.5, PLAT + 0.9, 'Gold')          # bronze name plate
for i, (dx, dy) in enumerate(((-3.2, -2.2), (2.9, 2.6), (-3.3, 1.4))):
    ico(0.55, (SKX + dx, SKY + dy, PLAT + 0.05), 'Moss', sub=0, scale=(1.5, 1.0, 0.45), jitter=0.2, seed=500 + i)


def loft(rings, m, cap0=True, cap1=True):
    """Skin a list of equal-length closed rings (lists of xyz) into one mesh; optional end caps."""
    bm = bmesh.new()
    vv = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a_, b_ in zip(vv, vv[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a_[i], a_[j], b_[j], b_[i]))
    if cap0:
        bm.faces.new(vv[0][::-1])
    if cap1:
        bm.faces.new(vv[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return link(bm, m)


def skull_ring(y, w, top, bot, n=12, rr=None):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s_ = math.cos(a), math.sin(a)
        z = (top + bot) / 2 + (top - bot) / 2 * s_
        x = w * c * (1.0 if s_ > -0.2 else 0.85)          # flatter, narrower underside
        j = rr.uniform(-0.05, 0.05) if rr else 0.0
        out.append((x * (1 + j), y + j, z + j))
    return out


FRAME[0] = Matrix.Translation((SKX, SKY, PLAT + 1.35)) @ Matrix.Rotation(-0.55, 4, 'Z')
rk = random.Random(81)
SK = ((2.9, 0.55, 2.2, 1.3), (2.3, 1.55, 3.05, 0.85), (1.3, 1.95, 3.35, 0.85), (0.2, 1.8, 3.0, 0.85),
      (-0.8, 1.25, 2.5, 0.95), (-2.0, 1.02, 2.2, 0.95), (-3.2, 0.88, 2.0, 0.95), (-3.95, 0.5, 1.65, 1.0))
loft([skull_ring(y, w, t, b_, rr=rk) for y, w, t, b_ in SK], 'SkullB')
for sx in (-1, 1):
    # eye socket: a deep dark hollow set into the side of the cranium, a heavy brow ridge over it, a bone rim below
    ico(0.62, (sx * 1.42, 0.15, 2.3), 'Soot', sub=1, scale=(0.75, 1.25, 0.95))
    beam3((sx * 1.05, 1.05, 2.95), (sx * 1.55, -0.75, 2.75), 0.75, 0.42, 'SkullB')
    beam3((sx * 1.75, 0.95, 1.75), (sx * 1.45, -0.7, 1.7), 0.45, 0.35, 'SkullD')         # cheekbone under it
    beam3((sx * 1.85, 2.2, 1.9), (sx * 1.8, 0.8, 1.8), 0.4, 0.4, 'SkullD')             # zygomatic arch to the back
    ico(0.27, (sx * 0.38, -3.75, 1.85), 'Soot', sub=0, scale=(0.9, 1.4, 0.7))         # nasal pits
    ico(0.35, (sx * 0.9, 2.4, 2.6), 'Soot', sub=0, scale=(0.6, 0.9, 0.9))             # temple hollow
    # upper teeth along the jaw line, a big fang behind the snout tip
    for k in range(7):
        y = -3.6 + k * 0.55
        w = SK[-1][1] + (SK[-4][1] - SK[-1][1]) * (k / 6) * 0.9
        ln = 1.45 if k == 1 else rk.uniform(0.45, 0.8)
        cyl(0.17 if k != 1 else 0.24, ln, (sx * (w - 0.12), y, 1.08), 'Tooth', segs=4, r2=0.0,
            rot=(math.pi, sx * 0.12, 0))
    # lower jaw: two mandibles from the hinge forward and down to a chin resting on the plinth, with teeth
    hinge = (sx * 1.6, 1.4, 1.0)
    mid = (sx * 1.05, -1.2, 0.45)
    chin = (sx * 0.45, -3.5, 0.2)
    beam3(hinge, mid, 0.5, 0.75, 'SkullD')
    beam3(mid, chin, 0.45, 0.55, 'SkullD')
    for k in range(6):
        f = (k + 0.5) / 6
        px = chin[0] + (mid[0] - chin[0]) * f * 1.4
        py = chin[1] + (mid[1] - chin[1]) * f * 1.4
        pz = chin[2] + (mid[2] - chin[2]) * f * 1.4 + 0.25
        cyl(0.15 if k else 0.21, 1.15 if k == 0 else rk.uniform(0.4, 0.65), (px, py, pz), 'Tooth', segs=4, r2=0.0,
            rot=(0, -sx * 0.1, 0))
    # ridged horns sweeping back and up from behind the brow, crest spikes along the top of the skull
    pts_ = []
    for k in range(9):
        t = k / 8
        pts_.append((sx * (1.2 + 1.9 * t), 2.2 + 3.9 * t, 2.8 + 3.0 * math.sin(t * 2.3) - 1.0 * t))
    curve_chain(pts_, 0.62, 0.06, 'SkullB', segs=7)
    for k in (1, 2, 3, 4):
        p0 = Vector(pts_[k])
        d_ = (Vector(pts_[k + 1]) - p0).normalized()
        rr_ = 0.62 + (0.06 - 0.62) * k / 8 + 0.07
        bm_ = bmesh.new()
        bmesh.ops.create_cone(bm_, cap_ends=False, segments=7, radius1=rr_, radius2=rr_ - 0.04, depth=0.18)
        bmesh.ops.transform(bm_, matrix=Matrix.Translation(p0 + d_ * 0.3) @ d_.to_track_quat('Z', 'Y').to_matrix()
                            .to_4x4(), verts=bm_.verts)
        link(bm_, 'SkullD')
    for k in range(3):
        cyl(0.2, 0.75 - k * 0.12, (sx * 0.55, 1.6 + k * 0.6, 3.15 - k * 0.15), 'SkullD', segs=4, r2=0.0,
            rot=(-0.85, sx * 0.35, 0))
for k in range(3):                                                                # central crest
    cyl(0.24, 0.9 - k * 0.15, (0.0, 1.1 + k * 0.7, 3.25 - k * 0.1), 'SkullB', segs=4, r2=0.0, rot=(-0.9, 0, 0))
cbox((1.0, 1.6, 0.3), (0.0, -3.2, 2.0), 'SkullD', rot=(0.1, 0, 0))                    # nasal ridge
FRAME[0] = None

# giant horns on a timber trophy frame (right front corner), with two shields hanging from the beam
HRX, HRY = XC - 4.6, FRONT - 4.0
for sx in (-1, 1):
    bb(HRX + sx * 2.6 - 0.3, HRX + sx * 2.6 + 0.3, HRY - 0.3, HRY + 0.3, PLAT, PLAT + 6.5, 'Wood', drop=('-z',))
    beam3((HRX + sx * 2.6, HRY, PLAT + 4.2), (HRX + sx * 1.0, HRY, PLAT + 6.2), 0.3, 0.3, 'Wood')
bb(HRX - 3.4, HRX + 3.4, HRY - 0.35, HRY + 0.35, PLAT + 6.2, PLAT + 6.9, 'WoodD')
bb(HRX - 0.9, HRX + 0.9, HRY - 0.6, HRY + 0.3, PLAT + 6.9, PLAT + 7.8, 'BoneD')            # boss plate of the horns
for sx in (-1, 1):
    pts_ = []
    for k in range(9):
        t = k / 8
        a = t * 3.6
        pts_.append((HRX + sx * (0.7 + 2.4 * math.sin(a * 0.75)), HRY - 0.2 - 1.6 * math.sin(a * 0.5),
                     PLAT + 7.4 + 3.2 * math.sin(a * 0.42) - 0.6 * t))
    curve_chain(pts_, 0.65, 0.08, 'Bone', segs=6)
    banner((HRX + sx * 1.6, HRY - 0.45, PLAT + 6.1), 0.0, 1.4, 2.2, BAN_M[3 + (sx > 0)], CHARGES[2 + (sx > 0)],
           thick=0.1, rod=False)


def brazier(x, y, z):
    cyl(0.9, 0.5, (x, y, z), 'StoneD', segs=8)
    cyl(0.6, 2.2, (x, y, z + 0.5), 'StoneM', segs=8, r2=0.5)
    cyl(0.6, 0.9, (x, y, z + 2.7), 'Iron', segs=8, r2=1.25, bottom=True)
    cyl(1.05, 0.15, (x, y, z + 3.45), 'Ember', segs=8)
    for i, (dx, dy, hh) in enumerate(((0.0, 0.0, 2.2), (0.45, 0.2, 1.4), (-0.4, 0.3, 1.6), (0.1, -0.45, 1.2))):
        cyl(0.55 if i == 0 else 0.35, hh, (x + dx, y + dy, z + 3.5), 'Flame', segs=5, r2=0.0)
    cyl(0.3, 1.1, (x, y, z + 3.5), 'Core', segs=5, r2=0.0)


for sx in (-1, 1):
    brazier(sx * (STAIR_X + 2.0), CY0 + 1.8, PLAT)
lights.append(((0.0, CY0 + 2.0, PLAT + 5.0), 450.0, FIRE))
# benches by the hall front, rocks and moss round the terrace
for sx in (-1, 1):
    x = sx * (ARCH_R + 7.0) if VAR == 'B' else sx * 8.2
    bb(x - 2.0, x + 2.0, -HY - 2.6, -HY - 1.7, PLAT + 1.3, PLAT + 1.6, 'Furn')
    for xx in (x - 1.6, x + 1.6):
        bb(xx - 0.4, xx + 0.4, -HY - 2.5, -HY - 1.8, PLAT, PLAT + 1.3, 'StoneM', drop=('-z',))
for i, (x, y, s, sub) in enumerate(((XC + 4, FRONT - 6, 2.6, 1), (XC + 7, FRONT + 2, 2.0, 0), (XC + 2.5, CY0 - 3, 1.6, 0),
                                    (-XC - 3, CY0 - 2, 2.2, 1), (-XC - 5, FRONT + 4, 1.6, 0), (XC + 3, HY + 3, 2.0, 1),
                                    (-XC - 2.5, HY + 6, 2.3, 0), (8.0, STAIR_BOT - 3.0, 1.2, 0),
                                    (-10.0, STAIR_BOT - 2.0, 1.5, 0), (-XC - 6, FRONT - 8, 1.8, 0))):
    z = g(x, y)
    ico(s, (x, y, z + s * 0.25), 'Rock', sub=sub, scale=(1.2, 1.0, 0.7), jitter=0.25, seed=40 + i)
    if sub:
        ico(s * 0.6, (x + 0.2, y + 0.1, z + s * 0.7), 'Moss', sub=0, scale=(1.3, 1.1, 0.4), jitter=0.2, seed=60 + i)


# ================================================================ join and export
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
    finals.append(o)

tris = 0
for o in sorted(finals, key=lambda o: o.name):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    tris += n
    print('%-38s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
for (a, ta), (b, tb) in zip(_SEC, _SEC[1:]):
    print('SECTION %-50s %6d' % (a, tb - ta))
print('SECTION %-50s %6d' % (_SEC[-1][0], tris - _SEC[-1][1]))
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 1) for x in lo], [round(x, 1) for x in hi])
print('GAME LIGHTS', len(lights))
for l_ in lights:
    print('  LIGHT', [round(c, 2) for c in l_[0]])

if os.environ.get('NOEXPORT') != '1':
    for o in bpy.data.objects:
        o.select_set(o in finals)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True)


# ================================================================ render (direction C: cool dusk)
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


def in_model_grid(x, y):
    return GX[0] <= x <= GX[-1] and GY[0] <= y <= GY[-1]


STREET_Y1 = STAIR_BOT - 1.0
STREET_Y0 = STREET_Y1 - 16.0


def far_h(x, y):
    if STREET_Y0 - 1 < y < STREET_Y1 + 0.5:
        return STREET - 0.1
    h = g(x, y)
    dist = max(0.0, max(abs(x) - GX[-1], y - GY[-1], GY[0] - y))
    hill = 2.5 * math.sin(0.06 * x + 0.8) * math.cos(0.05 * y) + 1.6 * math.sin(0.11 * y + 0.3 * math.sin(0.07 * x))
    hill *= min(1.0, dist / 12.0)
    if y > GY[-1]:
        h += 0.2 * (y - GY[-1]) * min(1.0, dist / 10)
    if y < STREET_Y0:
        h = STREET + 0.08 * (STREET_Y0 - y) + hill
    return h + hill


def render_extras():
    rr = random.Random(5)
    mat('RHouse', '#CFC7B6', 'x', 0.95)
    mat('RTall', '#4E7040', 'x', 0.9)
    mat('RTall2', '#62844F', 'x', 0.9)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    bm = bmesh.new()
    xs = [float(v) for v in range(-180, 181, 4)]
    ys = [float(v) for v in range(-180, 181, 4)]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if all(in_model_grid(x, y) for x in (xs[i], xs[i + 1]) for y in (ys[j], ys[j + 1])):
                continue
            vs = [bm.verts.new((x, y, (ground_h(x, y) - 0.05) if in_model_grid(x, y) else far_h(x, y)))
                  for x, y in ((xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1]))]
            bm.faces.new(vs)
    link(bm, 'Grass')
    bb(-180, 180, STREET_Y0, STREET_Y1, STREET - 1.0, STREET, 'Cobble')
    bb(-STAIR_X - 1.2, STAIR_X + 1.2, STREET_Y1 - 0.2, STAIR_BOT + 0.2, STREET - 1.0, STREET + 0.02, 'Cobble')
    bm, bm2 = bmesh.new(), bmesh.new()
    n = 0
    while n < 5000:
        x, y = rr.uniform(-80, 80), rr.uniform(STREET_Y1 + 0.5, 80)
        if in_house(x, y, 2.0) or in_plat(x, y) or in_side_plat(x, y) or in_stairs(x, y) or EARTH(x, y):
            continue
        if abs(x) < XC + 1.5 and HY - 1 < y < YARD + 1.5:
            continue
        if VAR == 'A' and TX0_ - 2 < x < TX1_ + 2 and TY0_ - 2 < y < TY1_ + 2:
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
    for (x, y, w, d, h) in ((-XC - 20, FRONT - 2, 16, 14, 15), (XC + 22, FRONT + 4, 14, 16, 13),
                            (-38, STREET_Y0 - 9, 18, 12, 14), (0, STREET_Y0 - 9, 16, 12, 16),
                            (36, STREET_Y0 - 9, 14, 12, 13), (-XC - 22, HY + 12, 14, 14, 12),
                            (XC + 24, HY + 14, 16, 12, 14)):
        z = min(far_h(x, y), far_h(x, y - d / 2 - 1)) - 0.5
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, 'RHouse')
        for dz in (0.0, h - 0.6):
            bb(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z + dz, z + dz + 0.6, 'Wood')
        for k in range(int(w // 4) + 1):
            xx = x - w / 2 + k * w / (w // 4)
            bb(xx - 0.3, xx + 0.3, y - d / 2 - 0.15, y + d / 2 + 0.15, z, z + h, 'Wood')
        prism([(-d / 2 - 1.5, 0.0), (d / 2 + 1.5, 0.0), (0.0, d * 0.75)], w + 2.4, (x, y, z + h - 1.2), 'Roof',
              rot=(0, 0, math.pi / 2))
        fy = y + d / 2 + 0.2 if y < STREET_Y0 else y - d / 2 - 0.2
        for xx in (x - w / 4, x + w / 4):
            for zz in (z + 3.5, z + h * 0.62):
                if rr.random() < 0.65:
                    bb(xx - 1.1, xx + 1.1, fy - 0.1, fy + 0.1, zz, zz + 2.6, 'Glow')
    for i in range(46):
        x, y = rr.uniform(-110, 110), rr.uniform(YARD + 6, 95)
        if abs(x) < XC + 4 and y < YARD + 12:
            continue
        z = far_h(x, y)
        hh = rr.uniform(14, 26)
        cyl(0.6, hh * 0.3, (x, y, z), 'WoodD', segs=5)
        for k in range(3):
            cyl(hh * (0.22 - k * 0.05), hh * 0.38, (x, y, z + hh * (0.18 + k * 0.24)), 'RPine', segs=7, r2=0.0)

    def peak(x, y, r_, h, seed):
        for m_, f, zf in (('RMount', 1.0, 0.0), ('RSnow', 0.36, 0.64)):
            bm_ = bmesh.new()
            n_ = 11
            ring = [bm_.verts.new((math.cos(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                   math.sin(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                   0.0)) for i in range(n_)]
            tip = bm_.verts.new((0, 0, h * (1 - zf) + 1.0))
            for i in range(n_):
                bm_.faces.new((ring[i], ring[(i + 1) % n_], tip))
            xform(bm_, (x, y, h * zf - 10 + (1.5 if zf else 0.0)), (0, 0, 0))
            link(bm_, m_)
    for k, (x, y, r_, h) in enumerate(((-420, 700, 260, 430), (-120, 820, 300, 560), (240, 760, 260, 480),
                                       (560, 640, 240, 380), (-720, 560, 230, 340), (820, 480, 220, 320),
                                       (-900, -100, 260, 380), (900, -200, 260, 400))):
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
    exterior = shot in (1, 2, 4, 5)
    if exterior:
        world_gradient(world, '#1A2236', '#3A4A6A', 1.0)
        render_extras()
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
        MESH['mist'] = 'x'
        parts['mist'] = []
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(2200, 2200, 1200), verts=bm.verts)
        link(bm, 'mist')
    else:
        world_gradient(world, '#1A2236', '#3A4A6A', 0.15)
    for (loc, w, col) in lights:
        add_light(loc, w * float(os.environ.get('IN', '1.0')), color=col, size=0.8)
    if shot in (3, 4):
        add_light((0.0, 0.0, Z1 - 1.5), 1600 * float(os.environ.get('AMB', '1.0')), color=(0.85, 0.78, 0.72),
                  size=14.0)
    if shot == 4:
        for o in bpy.data.objects:
            if o.name.startswith('dach_'):
                o.hide_render = True
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.4' if exterior else '0.5'))
    if VAR == 'A':
        cams = {1: ((9.0, STAIR_BOT - 15.0, STREET + 5.5), (-5.0, FRONT, 17.0), 17),
                2: ((-62.0, STAIR_BOT - 52.0, 68.0), (-3.0, -4.0, 12.0), 30),
                3: ((-15.0, IY0 + 2.0, 6.0), (16.0, 1.0, 3.4), 15),
                4: ((-8.0, -32.0, 52.0), (0.0, 1.0, 0.0), 24)}
    else:
        cams = {1: ((8.0, STAIR_BOT - 15.0, STREET + 5.5), (-1.5, FRONT, 18.0), 17),
                2: ((-58.0, STAIR_BOT - 50.0, 68.0), (0.0, -2.0, 12.0), 30),
                3: ((-10.0, IY0 + 1.5, 5.8), (1.0, 16.0, 3.4), 15),
                4: ((-6.0, -36.0, 54.0), (0.0, 2.0, 0.0), 24)}
    loc, target, lens = cams[shot]
    cam.location = loc
    target = Vector(target)
    cam_d.lens = lens
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        cam.location, target, cam_d.lens = tuple(v[:3]), Vector(v[3:6]), v[6]
    d = target - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (VERSION, shot)))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if len(sys.argv) >= 3 and sys.argv[1] == 'render':
    render(int(sys.argv[2]))
