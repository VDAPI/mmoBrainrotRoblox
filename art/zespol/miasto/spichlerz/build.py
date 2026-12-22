"""City granary (miasto.spichlerz) for Vaelthorn, round R12, two versions. Not walk-in (closed doors).

Lot 24 x 34 (frontage along X, depth along Y), front = Blender -Y (street), 1 unit = 1 stud, Z up, origin = centre of
the lot at threshold height (yard z = 0). Every output mesh is `spi_<part>__<RobloxMaterial>`, colour in the material.

v1 "Spichlerz Miejski": a tall Hanseatic town granary. Ground floor of old dirty stone (dark plinth, three tones,
streaks, moss), two jettied half-timbered storeys, a very steep dark slate gable roof with rows of slit vent dormers
and a louvred ridge vent (dymnik). The street gable carries the stacked loading doors on its axis (stone arched gate
with a keystone and a carved golden sheaf, two loft doors, the open hoist door) and, under the apex, a hoist housing:
a beam with two struts and its own little gabled hood, a pulley, the rope with a sack being hoisted and the hauling
rope going back into the open door (no gallows read: the beam comes out of the wall under a roof). Stone loading
dock with steps and a plank ramp, a wagon with sacks under the hoist, barrels, a sack stack with a black cat on top,
a lantern standing on a two-arm wall bracket.

v2 "Spichlerz na Grzybkach": a raised timber granary on stone staddles ("grzybki" against rats) in the folk manner:
board-and-batten walls on a sill beam, a huge half-hip (naczolkowy) shingle roof with the triangular smoke/vent
opening (dymnik) in the front half-hip and the hoist beam coming out right under the half-hip, which hoods it.
A front gallery (podcien) on carved posts with arched braces under a lean-to, a plank ramp for barrows up to the
gallery, steps, a wagon with sacks, barrels in the shade between the staddles, the cat on a sack at the gallery.

v3 = v1 after the R12 critique: granary read (one lit window on the front storeys, the rest closed plank hatches,
three narrow vent slits per storey on the long sides), darker three-tone stone base with a 1.5 plinth, brown-green
weathered blocks and vertical streaks, the hoist sling hauled up level with the door sill under the hood, five sacks
by the gate on the dock, the wagon 3 studs left of the gate with a dark ginger cat on the top sack, tail hanging.

python3 art/zespol/miasto/spichlerz/build.py 1|2|3            -> v1.glb / v2.glb / v3.glb + triangle count
python3 art/zespol/miasto/spichlerz/build.py 1|2|3 render N   -> also renders shot N (1..3) to vN_<shot>.png
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = int(sys.argv[1]) if len(sys.argv) > 1 else 1
VERSION = 'v%d' % VAR
V3 = VAR == 3          # v3 = v1 reworked after the R12 critique (granary read, stone tones, cat on the wagon)
rnd = random.Random(11 + VAR)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, parts = {}, {}, {}
EXPORT = []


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
if V3:   # darker, dirtier base: body two tones down, plinth one more, brown-green weathered blocks, dark streaks
    mat('StoneL', '#9A968D', 'spi_kamien_jasny__Slate', 0.9)
    mat('StoneM', '#76736D', 'spi_kamien__Slate', 0.93)
    mat('StoneD', '#5D5A55', 'spi_kamien_ciemny__Slate', 0.95)
    mat('StoneX', '#625F59', 'spi_cokol__Slate', 0.97)
    mat('StoneMoss', '#676246', 'spi_kamien_omszaly__Slate', 0.97)
    mat('StreakS', '#4A4842', 'spi_zacieki_kamien__Slate', 0.98)
else:
    mat('StoneL', '#A7A49D', 'spi_kamien_jasny__Slate', 0.9)
    mat('StoneM', '#8E8C88', 'spi_kamien__Slate', 0.92)
    mat('StoneD', '#5E5C59', 'spi_kamien_ciemny__Slate', 0.95)
    mat('StoneX', '#4A4845', 'spi_cokol__Slate', 0.97)
mat('Plaster', '#CFC7B6', 'spi_tynk__Plaster', 0.95)
mat('Grime', '#9A927F', 'spi_zacieki__Plaster', 0.97)
mat('Roof', '#343B47' if VAR != 2 else '#4B3A35', 'spi_dach__Slate' if VAR != 2 else 'spi_dach__WoodPlanks', 0.9)
mat('RoofStrip', '#252A33' if VAR != 2 else '#362A26', 'spi_dach_listwy__Slate', 0.92)
mat('RoofEdge', '#1A1E25' if VAR != 2 else '#241B18', 'spi_dach_okap__Slate', 0.95)
mat('Wood', '#3B2A1F', 'spi_belki__Wood', 0.85)
mat('WoodD', '#2A1E16', 'spi_belki_ciemne__Wood', 0.9)
mat('WoodL', '#5E4A38', 'spi_drewno_jasne__Wood', 0.85)
mat('Boards', '#4A3A2C', 'spi_deski__WoodPlanks', 0.85)
mat('BoardsD', '#35291F', 'spi_deski_ciemne__WoodPlanks', 0.88)
mat('Door', '#2E2017', 'spi_drzwi__WoodPlanks', 0.85)
mat('Shutter', '#2F4652', 'spi_okiennice__WoodPlanks', 0.85)
mat('Metal', '#1E1E22', 'spi_metal__SmoothPlastic', 0.55, 0.3)
mat('Rope', '#7A6A4E', 'spi_lina__Fabric', 0.95)
mat('Sack', '#A8987A', 'spi_worki__Fabric', 0.97)
mat('SackD', '#8C7C60', 'spi_worki_ciemne__Fabric', 0.97)
mat('Grain', '#BFA76A', 'spi_ziarno__Sand', 0.95)
mat('Cat', '#232020', 'spi_kot__Fabric', 0.9)
mat('CatL', '#8E887E', 'spi_kot_jasny__Fabric', 0.9)
mat('CatR', '#6B3519', 'spi_kot_rudy__Fabric', 0.9)          # v3: dark ginger cat
mat('CatRL', '#9A5E35', 'spi_kot_rudy_jasny__Fabric', 0.9)
mat('Earth', '#5F5242', 'spi_ziemia__Ground', 1.0)
mat('Cobble', '#7E7B76', 'spi_bruk__Cobblestone', 0.95)
mat('Moss', '#3F6136', 'spi_mech__Grass', 1.0)
mat('Gold', '#C9A050', 'spi_zloto__SmoothPlastic', 0.35, 0.8)
mat('Glow', '#FFB35C', 'spi_okna__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('DarkGlass', '#1E2433', 'spi_szyby__SmoothPlastic', 0.25)
mat('BoardsG', '#7A7064', 'spi_deski_szare__WoodPlanks', 0.9)     # v2: silver-grey weathered boards
mat('Hole', '#14110E', 'spi_wnetrze__SmoothPlastic', 1.0)


def link(bm, m, name='p'):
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


def sec(name):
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


def ico(r, loc, m, sub=1, scale=(1, 1, 1), rot=(0, 0, 0), jitter=0.0, seed=0, cut=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    rr = random.Random(seed)
    if jitter:
        for v in bm.verts:
            v.co *= 1.0 + rr.uniform(-jitter, jitter)
    if cut is not None:
        for v in bm.verts:
            v.co.z = max(v.co.z, cut)
    xform(bm, loc, rot, scale)
    return link(bm, m)


def torus(R, r, loc, m, seg=12, ring=4, rot=(0, 0, 0), a0=0.0, a1=2 * math.pi, flat=1.0):
    bm = bmesh.new()
    closed = abs(a1 - a0 - 2 * math.pi) < 1e-6
    n = seg if closed else seg + 1
    vs = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring + math.pi / 4
            d = R + r * math.cos(b)
            row.append(bm.verts.new((d * math.cos(a), d * math.sin(a), r * math.sin(b) * flat)))
        vs.append(row)
    for i in range(seg):
        i2 = (i + 1) % n
        for j in range(ring):
            bm.faces.new((vs[i][j], vs[i2][j], vs[i2][(j + 1) % ring], vs[i][(j + 1) % ring]))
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
    xform(bm, loc, rot)
    return link(bm, m)


def slab(pts, t, m, nrm=None):
    """Solid plate from a planar 3D polygon (counter-clockwise seen from outside), thickness t inward."""
    pts = [Vector(p) for p in pts]
    if nrm is None:
        nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
    bm = bmesh.new()
    top = [bm.verts.new(p) for p in pts]
    bot = [bm.verts.new(p - nrm * t) for p in pts]
    bm.faces.new(top)
    bm.faces.new(bot[::-1])
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top[j], top[i], bot[i], bot[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def seg_between(p0, p1, r, m, segs=5, r2=None, caps=True):
    d = Vector(p1) - Vector(p0)
    o = cyl(r, d.length, (0, 0, 0), m, segs=segs, r2=r2, caps=caps)
    o.matrix_world = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o


def beam3(p0, p1, w, h, m, drop=()):
    """Square beam between two world points (w horizontal across, h the other way)."""
    d = Vector(p1) - Vector(p0)
    c = (Vector(p0) + Vector(p1)) / 2
    yaw = math.atan2(d.y, d.x)
    pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
    return cbox((d.length, w, h), tuple(c), m, rot=(0, pitch, yaw), drop=drop)


# ---------------------------------------------------------------- wall faces
# A face is (axis, plane, sign): 'y', -3.0, -1 = the wall plane y = -3 with the outward normal -Y; u runs along +X
# (for 'x' faces u runs along +Y). d = distance outward from the plane.
def F(face, u, z, d):
    ax, pl, sg = face
    return (u, pl + sg * d, z) if ax == 'y' else (pl + sg * d, u, z)


def fbox(face, u0, u1, z0, z1, d0, d1, m, bevel=0.0, back=True, ends=''):
    """Box on a face; back=False drops the face against the wall, ends 'z' drops top+bottom (members abutting
    plates), 'u' drops both ends along the wall (members abutting posts)."""
    ax, pl, sg = face
    a, b = sorted((pl + sg * d0, pl + sg * d1))
    drop = () if back else (('%sy' if ax == 'y' else '%sx') % ('+' if sg < 0 else '-'),)
    if 'z' in ends:
        drop += ('+z', '-z')
    if 'u' in ends:
        drop += (('+x', '-x') if ax == 'y' else ('+y', '-y'))
    if ax == 'y':
        return bb(u0, u1, a, b, z0, z1, m, bevel=bevel, drop=drop)
    return bb(a, b, u0, u1, z0, z1, m, bevel=bevel, drop=drop)


def fbeam(face, a, b, d0, d1, w, m):
    (u0, z0), (u1, z1) = a, b
    p0, p1 = F(face, u0, z0, (d0 + d1) / 2), F(face, u1, z1, (d0 + d1) / 2)
    return beam3(p0, p1, abs(d1 - d0), w, m)


def window(face, uc, zc, w, h, lit, shutters=True, bars=2, sill=True):
    """Small granary window: dark frame, glowing or dark pane, TWO vertical iron bars (never a single cross),
    shutters folded open against the wall, a sill with a grime streak under it."""
    fbox(face, uc - w / 2 - 0.3, uc + w / 2 + 0.3, zc - h / 2 - 0.3, zc + h / 2 + 0.3, 0.0, 0.16, 'WoodD', back=False)
    fbox(face, uc - w / 2, uc + w / 2, zc - h / 2, zc + h / 2, 0.0, 0.2, 'Glow' if lit else 'DarkGlass', back=False, ends='zu')
    for k in range(bars):
        u = uc - w / 2 + w * (k + 1) / (bars + 1)
        fbox(face, u - 0.07, u + 0.07, zc - h / 2, zc + h / 2, 0.0, 0.3, 'Metal', back=False, ends='z')
    if shutters:
        for s in (-1, 1):
            u0 = uc + s * (w / 2 + 0.32)
            fbox(face, min(u0, u0 + s * w / 2), max(u0, u0 + s * w / 2), zc - h / 2, zc + h / 2, 0.0, 0.14,
                 'Shutter', back=False, ends='z')
    if sill:
        fbox(face, uc - w / 2 - 0.45, uc + w / 2 + 0.45, zc - h / 2 - 0.5, zc - h / 2 - 0.25, 0.0, 0.42, 'WoodD',
             back=False)


def timber(face, u0, u1, z0, z1, holes, step=2.6, bw=0.5, rails=(), braces=True, d=0.22, corner=0.7):
    """Half-timber frame on a plastered face: sill and head plates, posts (also beside every opening), rails, and
    braces only in the END bays, both leaning inward ("/" left, "\\" right): no X and no cross in the middle."""
    fbox(face, u0, u1, z0, z0 + bw, 0.0, d + 0.04, 'WoodD', back=False)
    fbox(face, u0, u1, z1 - bw, z1, 0.0, d + 0.04, 'WoodD', back=False)
    posts = [u0 + corner / 2, u1 - corner / 2]
    for a, b, hz0, hz1 in holes:
        posts += [a - bw / 2, b + bw / 2]
    posts = sorted(posts)
    merged = []
    for x in posts:
        if merged and x - merged[-1] < bw * 1.8:
            merged[-1] = (merged[-1] + x) / 2
        else:
            merged.append(x)
    allp = list(merged)
    for p, q in zip(merged, merged[1:]):
        mid = (p + q) / 2
        if any(a < mid < b for a, b, _, _ in holes):
            continue
        n = max(1, round((q - p) / step))
        allp += [p + (q - p) * k / n for k in range(1, n)]
    allp.sort()
    for x in allp:
        w = corner if (abs(x - u0) < corner or abs(x - u1) < corner) else bw
        spans = [(z0 + bw, z1 - bw)]
        for a, b, hz0, hz1 in holes:
            if a < x < b:
                spans = [(s0, min(s1, hz0)) for s0, s1 in spans] + [(max(s0, hz1), s1) for s0, s1 in spans]
        for s0, s1 in spans:
            if s1 - s0 > 0.2:
                fbox(face, x - w / 2, x + w / 2, s0, s1, 0.0, d, 'Wood', back=False, ends='z')
    for zr in rails:
        x0 = u0
        for a, b, hz0, hz1 in sorted(holes):
            if hz0 < zr + bw and hz1 > zr:
                if a - x0 > 0.3:
                    fbox(face, x0, a, zr, zr + bw * 0.8, 0.0, d - 0.03, 'WoodD', back=False, ends='u')
                x0 = b
        if u1 - x0 > 0.3:
            fbox(face, x0, u1, zr, zr + bw * 0.8, 0.0, d - 0.03, 'WoodD', back=False, ends='u')
    if braces and len(allp) > 2:
        zt = rails[0] if rails else z1 - bw
        for (p, q, lean) in ((allp[0], allp[1], 1), (allp[-2], allp[-1], -1)):
            if q - p < 1.4:
                continue
            pl, ql = p + bw / 2 + (corner - bw) / 2 * (lean > 0), q - bw / 2 - (corner - bw) / 2 * (lean < 0)
            a, b = ((pl, z0 + bw), (ql, zt)) if lean > 0 else ((pl, zt), (ql, z0 + bw))
            fbeam(face, a, b, 0.0, d - 0.02, bw * 0.8, 'Wood')


def stone_face(face, u0, u1, z0, z1, holes, seed, dens=0.32, out=0.0, plinth=1.1):
    """Old dirty stone: proud ashlars in three tones, a dark plinth band, quoins and moss at the foot."""
    rr = random.Random(seed)
    fbox(face, u0 - 0.12, u1 + 0.12, z0, z0 + plinth, out, out + 0.3, 'StoneX', back=False)
    z = z0 + plinth
    course = 0
    while z < z1 - 0.3:
        h = min(rr.uniform(0.8, 1.05), z1 - z)
        u = u0 + (0.7 if course % 2 else 0.0)
        while u < u1 - 0.3:
            w = rr.uniform(1.3, 2.3)
            ub = min(u + w, u1)
            mid = (u + ub) / 2
            edge = mid < u0 + 1.3 or mid > u1 - 1.3
            free = not any(a - 0.35 < mid < b + 0.35 and hz0 - 0.35 < z + h and hz1 + 0.35 > z for a, b, hz0, hz1 in holes)
            if free and (edge or rr.random() < dens):
                m = 'StoneL' if edge and course % 2 == 0 else rr.choice(('StoneL', 'StoneD', 'StoneD', 'StoneL'))
                if V3 and rr.random() < 0.18:
                    m = 'StoneMoss'
                fbox(face, u + 0.07, ub - 0.07, z + 0.07, z + h - 0.07, out, out + 0.12, m, back=False, ends='z')
            u = ub
        z += h
        course += 1
    for k in range(int((u1 - u0) / 4)):
        u = rr.uniform(u0 + 0.5, u1 - 1.5)
        if any(a - 0.5 < u < b + 0.5 for a, b, _, _ in holes):
            continue
        fbox(face, u, u + rr.uniform(0.8, 1.6), z0 + plinth - 0.05, z0 + plinth + rr.uniform(0.25, 0.6),
             out, out + 0.33, 'Moss', back=False)


# ---------------------------------------------------------------- props
def sack(x, y, z, yaw=0.0, s=1.0, m='Sack', lying=False, seed=0):
    rr = random.Random(seed)
    if lying:
        cbox((1.5 * s, 0.95 * s, 0.6 * s), (x, y, z + 0.3 * s), m, rot=(rr.uniform(-0.06, 0.06), 0, yaw), bevel=0.2 * s)
        return
    cbox((1.0 * s, 0.8 * s, 1.2 * s), (x, y, z + 0.6 * s), m, rot=(0, rr.uniform(-0.05, 0.05), yaw), bevel=0.25 * s)
    cyl(0.3 * s, 0.4 * s, (x, y, z + 1.1 * s), m, segs=5, r2=0.12 * s, bottom=False)


def barrel(x, y, z, s=1.0, lie=None):
    h, r, rb = 1.9 * s, 0.72 * s, 0.6 * s
    rot = (0, 0, 0)
    if lie is not None:
        rot = (0, math.pi / 2, lie)
    loc = Vector((x, y, z))
    o1 = cyl(rb, h / 2, (0, 0, 0), 'Boards', segs=8, r2=r, bottom=False)
    o2 = cyl(r, h / 2, (0, 0, h / 2), 'Boards', segs=8, r2=rb)
    hoops = [cyl(r * 0.92 + 0.05, 0.14, (0, 0, h * f), 'Metal', segs=8, r2=r * 0.92 + 0.05, caps=False)
             for f in (0.18, 0.77)]
    M = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
    if lie is not None:
        M = M @ Matrix.Translation((-r, 0, -h / 2))
    for o in [o1, o2] + hoops:
        o.matrix_world = M @ o.matrix_world


def wagon(x, y, yaw, seed=0, sacks=True):
    """Four-wheel box wagon with side boards and a load of sacks, drawbar resting on a block."""
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, lz)
    R = 1.15
    for lx in (-2.0, 2.0):
        for sg in (-1, 1):
            wc = P(lx, sg * 1.75, R)
            for r_, w_, m_, sg_ in ((R, 0.28, 'Wood', 8),):
                cyl(r_, w_, (0, 0, 0), m_, segs=sg_)
                o = parts[m_][-1]
                o.matrix_world = (Matrix.Translation(wc) @ Matrix.Rotation(yaw, 4, 'Z')
                                  @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation((0, 0, -w_ / 2)))
        beam3(P(lx, -1.9, R), P(lx, 1.9, R), 0.22, 0.22, 'WoodD')
    cbox((5.6, 2.9, 0.25), P(0, 0, R + 0.45), 'Boards', rot=(0, 0, yaw))
    for sg in (-1, 1):
        cbox((5.6, 0.14, 0.75), P(0, sg * 1.42, R + 0.95), 'BoardsD', rot=(0, 0, yaw))
        for lx in (-2.6, 2.6):
            cbox((0.18, 0.2, 1.15), P(lx, sg * 1.48, R + 0.9), 'Wood', rot=(0, 0, yaw))
    for lx in (-2.75, 2.75):
        cbox((0.14, 2.9, 0.75), P(lx, 0, R + 0.95), 'BoardsD', rot=(0, 0, yaw))
    beam3(P(2.9, 0, R + 0.2), P(6.6, 0, 0.35), 0.22, 0.22, 'Wood')
    beam3(P(6.3, -0.7, 0.4), P(6.3, 0.7, 0.4), 0.16, 0.16, 'Wood')
    cbox((0.5, 0.5, 0.35), P(6.6, 0, 0.17), 'StoneD')
    if sacks:
        rr = random.Random(seed)
        k = 0
        for lvl, cols in enumerate(((-1.5, 0.3), (-0.6,))):
            for lx in cols:
                for ly in ((-0.6, 0.6) if lvl == 0 else (0.0,)):
                    p = P(lx + rr.uniform(-0.1, 0.1), ly, R + 0.58 + lvl * 0.55)
                    sack(*p, yaw=yaw + math.pi / 2 + rr.uniform(-0.15, 0.15), s=0.95,
                         m='SackD' if k % 3 == 1 else 'Sack', lying=True, seed=seed + k)
                    k += 1
        sack(*P(2.1, 0.5, R + 0.58), yaw=yaw + 0.3, s=0.8, seed=seed + 40)


def cat(x, y, z, yaw):
    """Black cat sitting upright, tail curled round the paws (low poly)."""
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)
    ico(0.42, P(0, 0.05, 0.38), 'Cat', sub=1, scale=(0.75, 1.05, 1.0), rot=(0.25, 0, yaw))
    ico(0.3, P(0, -0.12, 0.78), 'Cat', sub=1, scale=(0.85, 0.85, 1.0), rot=(0.35, 0, yaw))
    ico(0.27, P(0, -0.25, 1.12), 'Cat', sub=1, scale=(1.0, 0.95, 0.85), rot=(0, 0, yaw))
    ico(0.11, P(0, -0.47, 1.06), 'CatL', sub=1, scale=(1.2, 0.8, 0.7), rot=(0, 0, yaw))
    for sg in (-1, 1):
        prism([(-0.11, 0.0), (0.11, 0.0), (0.0, 0.26)], 0.07, P(sg * 0.15, -0.22, 1.28), 'Cat',
              rot=(0, sg * -0.25, yaw))
        cyl(0.07, 0.55, P(sg * 0.13, -0.3, 0.0), 'Cat', segs=4)
        cbox((0.04, 0.03, 0.03), P(sg * 0.1, -0.5, 1.17), 'Gold')
    torus(0.42, 0.065, P(0.05, 0.05, 0.06), 'Cat', seg=8, ring=4, a0=-2.2, a1=1.2, rot=(0, 0, yaw))


def shut_window(face, uc, zc, w, h):
    """v3: a window closed by ONE plank hatch with two horizontal ledges (no seam, so never a cross)."""
    fbox(face, uc - w / 2 - 0.25, uc + w / 2 + 0.25, zc - h / 2 - 0.25, zc + h / 2 + 0.25, 0.0, 0.14, 'WoodD', back=False)
    fbox(face, uc - w / 2, uc + w / 2, zc - h / 2, zc + h / 2, 0.0, 0.24, 'Shutter', back=False, ends='z')
    for f in (0.2, 0.8):
        z = zc - h / 2 + h * f
        fbox(face, uc - w / 2 + 0.1, uc + w / 2 - 0.1, z - 0.11, z + 0.11, 0.0, 0.3, 'WoodD', back=False)


def vent_slit(face, uc, zc, w=0.4, h=1.5):
    """v3: narrow granary ventilation slit: dark frame, black gap, a small sill."""
    fbox(face, uc - w / 2 - 0.2, uc + w / 2 + 0.2, zc - h / 2 - 0.2, zc + h / 2 + 0.2, 0.0, 0.13, 'WoodD', back=False)
    fbox(face, uc - w / 2, uc + w / 2, zc - h / 2, zc + h / 2, 0.0, 0.16, 'Hole', back=False, ends='z')
    fbox(face, uc - w / 2 - 0.3, uc + w / 2 + 0.3, zc - h / 2 - 0.42, zc - h / 2 - 0.2, 0.0, 0.32, 'WoodD', back=False)


def cat_v3(x, y, z, yaw, s=0.78):
    """v3: dark ginger cat (~1.2 studs) sitting on a sack, the tail hanging down over the side (to its right)."""
    c, sn = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        lx, ly, lz = lx * s, ly * s, lz * s
        return (x + lx * c - ly * sn, y + lx * sn + ly * c, z + lz)
    ico(0.42 * s, P(0, 0.05, 0.38), 'CatR', sub=1, scale=(0.75, 1.05, 1.0), rot=(0.25, 0, yaw))
    ico(0.3 * s, P(0, -0.12, 0.78), 'CatR', sub=1, scale=(0.85, 0.85, 1.0), rot=(0.35, 0, yaw))
    ico(0.27 * s, P(0, -0.25, 1.12), 'CatR', sub=1, scale=(1.0, 0.95, 0.85), rot=(0, 0, yaw))
    ico(0.11 * s, P(0, -0.47, 1.06), 'CatRL', sub=1, scale=(1.2, 0.8, 0.7), rot=(0, 0, yaw))
    ico(0.16 * s, P(0, -0.33, 0.62), 'CatRL', sub=0, scale=(1.0, 0.6, 1.4), rot=(0, 0, yaw))     # pale chest
    for sg in (-1, 1):
        prism([(-0.11 * s, 0.0), (0.11 * s, 0.0), (0.0, 0.26 * s)], 0.07, P(sg * 0.15, -0.22, 1.28), 'CatR',
              rot=(0, sg * -0.25, yaw))
        cyl(0.07 * s, 0.55 * s, P(sg * 0.13, -0.3, 0.0), 'CatR', segs=4)
        cbox((0.04, 0.03, 0.03), P(sg * 0.1, -0.5, 1.17), 'Gold')
    # tail: from the rump out to the cat's right, over the sack edge, then hanging straight down
    t = [P(-0.2, 0.35, 0.12), P(-0.75, 0.45, 0.05), P(-1.05, 0.4, -0.25), P(-1.12, 0.35, -1.05), P(-1.0, 0.3, -1.35)]
    for a, b in zip(t, t[1:]):
        seg_between(a, b, 0.075 * s / 0.78 * 0.8, 'CatR', segs=4)


def lantern_bracket(face, u, z):
    """Lantern standing ON a wall shelf with two arms (a top arm and a strut): no hanging, no gallows."""
    fbox(face, u - 0.25, u + 0.25, z - 1.6, z + 0.3, 0.0, 0.12, 'Metal', back=False)
    p0, p1 = F(face, u, z, 0.0), F(face, u, z, 1.25)
    beam3(p0, p1, 0.14, 0.14, 'Metal')
    beam3(F(face, u, z - 1.4, 0.05), F(face, u, z - 0.05, 0.95), 0.12, 0.12, 'Metal')
    x, y, _ = F(face, u, z, 0.95)
    cbox((0.7, 0.7, 0.12), (x, y, z + 0.12), 'Metal')
    cbox((0.5, 0.5, 0.75), (x, y, z + 0.55), 'Glow')
    for sx in (-1, 1):
        for sy in (-1, 1):
            cbox((0.08, 0.08, 0.75), (x + sx * 0.28, y + sy * 0.28, z + 0.55), 'Metal', drop=('+z', '-z'))
    cyl(0.52, 0.42, (x, y, z + 0.92), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    pass  # no PointLight in game: the lantern glows as Neon only


def sheaf(x, y, z, face_rot, s=1.0, m='Gold'):
    """Carved sheaf of grain (city granary emblem): fanned stalks, a band, ears at the top. Flat relief in XZ."""
    for k in range(5):
        a = (k - 2) * 0.24
        L = 2.1 * s
        p0 = (x + math.sin(a) * 0.1, y, z)
        p1 = (x + math.sin(a) * L, y, z + math.cos(a) * L)
        beam3(p0, p1, 0.12, 0.14 * s, m, drop=('-z', '+z'))
        cbox((0.3 * s, 0.2, 0.6 * s), (p1[0], y, p1[2] + 0.2 * s), m, rot=(0, a, 0), drop=('+y',))
    for k in range(3):
        a = (k - 1) * 0.45
        beam3((x, y, z + 0.8 * s), (x + math.sin(a) * -0.6 * s, y, z - 0.6 * s), 0.12, 0.12 * s, m)
    cbox((0.9 * s, 0.25, 0.28 * s), (x, y - 0.03, z + 0.75 * s), m)


# ================================================================ VERSION 1
def gable_roof_y(x0, x1, y0, y1, z_wall, pitch, over, gov, t=0.5, battens=4):
    """Slate gable roof with the ridge along Y over walls x0..x1 (z_wall at the eaves): plates, batten rows, eave
    board, ridge cap, bargeboards on both gables."""
    xc, half = (x0 + x1) / 2, (x1 - x0) / 2
    tp = math.tan(pitch)
    zr = z_wall + half * tp
    ze = z_wall - over * tp
    ya, yb = y0 - gov, y1 + gov
    for sg in (-1, 1):
        xe = xc + sg * (half + over)
        pts = [(xe, ya, ze), (xe, yb, ze), (xc, yb, zr), (xc, ya, zr)]
        if sg < 0:
            pts = pts[::-1]
        slab(pts, t, 'Roof')
        up = Vector((-sg * math.cos(pitch), 0, math.sin(pitch)))
        nrm = Vector((sg * math.sin(pitch), 0, math.cos(pitch)))
        Ls = (half + over) / math.cos(pitch)
        for k in range(battens):
            p = Vector((xe, (ya + yb) / 2, ze)) + up * (1.2 + k * (Ls - 2.0) / (battens - 0.4)) + nrm * 0.06
            cbox((0.4, yb - ya + 0.04, 0.18), tuple(p), 'RoofStrip', rot=(0, sg * pitch, 0))
        p = Vector((xe, (ya + yb) / 2, ze)) - nrm * 0.15 + up * 0.15
        cbox((0.45, yb - ya + 0.1, 0.75), tuple(p), 'RoofEdge', rot=(0, sg * pitch, 0))
        for yy in (ya, yb):
            beam3((xe, yy, ze - 0.2), (xc, yy, zr + 0.1), 0.42, 0.75, 'Wood')
    cbox((0.85, yb - ya + 0.3, 0.85), (xc, (ya + yb) / 2, zr + 0.08), 'RoofEdge', rot=(0, math.pi / 4, 0))
    return zr, ze


def slit_dormer(xc, y, zr_, pitch, sg, xpos):
    """Small ventilation 'eye' dormer on a roof side sg at horizontal distance xpos from the ridge line."""
    tp = math.tan(pitch)
    z = zr_ - abs(xpos) * tp
    x = xc + sg * xpos
    w, h, dep = 1.4, 0.9, 1.6
    # front triangle-topped box poking out of the slope
    prism([(-w / 2, 0.0), (w / 2, 0.0), (w / 2, h), (0.0, h + 0.6), (-w / 2, h)], dep, (x - sg * dep * 0.3, y, z - 0.1),
          'Roof', rot=(0, 0, math.pi / 2))
    fbox(('x', x + sg * 0.5, sg), y - 0.4, y + 0.4, z + 0.05, z + h - 0.1, 0.0, 0.06, 'Hole', back=False)
    prism([(-w / 2 - 0.15, h - 0.05), (w / 2 + 0.15, h - 0.05), (0.0, h + 0.7)], 0.25, (x + sg * 0.52, y, z), 'RoofEdge',
          rot=(0, 0, math.pi / 2))


def build_1():
    global CAMS
    # footprint: ground stone y -4..14, jetties: F2 +0.5, F3 +1.0 (gable +0.4 more at the front)
    GX, GY0, GY1 = 9.0, -4.0, 14.0
    Z1, Z2, Z3 = 7.5, 13.5, 19.5
    # ---- solid bodies (the building is closed: one block per storey, no inner faces)
    bb(-GX, GX, GY0, GY1, 0, Z1, 'StoneM')
    bb(-GX - 0.5, GX + 0.5, GY0 - 0.5, GY1 + 0.3, Z1, Z2, 'Plaster')
    bb(-GX - 1.0, GX + 1.0, GY0 - 1.0, GY1 + 0.6, Z2, Z3, 'Plaster')
    # jetty: joist ends and a dark girt under each overhang
    for (dx, z, yf) in ((0.5, Z1, GY0 - 0.5), (1.0, Z2, GY0 - 1.0)):
        bb(-GX - dx, GX + dx, yf, yf + 0.6, z - 0.35, z + 0.1, 'WoodD')
        for sx in (-1, 1):
            bb(sx * (GX + dx) - 0.3, sx * (GX + dx) + 0.3, yf, GY1 + 0.3, z - 0.35, z + 0.1, 'WoodD')
        n = 9
        for k in range(n):
            u = -GX + 0.8 + k * (2 * GX - 1.6) / (n - 1)
            bb(u - 0.22, u + 0.22, yf - 0.25, yf + 0.5, z - 0.65, z - 0.2, 'Wood', drop=('+z', '+y'))
        for k in range(4):
            v = GY0 + 1.5 + k * (GY1 - GY0 - 3.0) / 3
            for sx in (-1, 1):
                bb(sx * (GX + dx + 0.25) - 0.25, sx * (GX + dx + 0.25) + 0.25, v - 0.22, v + 0.22, z - 0.65, z - 0.2,
                   'Wood', drop=('+z',))
    sec('bodies')
    # ---- ground floor: stone faces, gate, slit windows
    front0 = ('y', GY0, -1)
    gate = (-3.2, 3.2, 1.3, 7.0)
    stone_face(front0, -GX, GX, 0, Z1 - 0.4, [gate], 3, dens=0.3, plinth=1.5 if V3 else 1.1)
    if V3:   # vertical dark streaks running down from the lantern brackets and the jetty to the plinth
        for u, w, zt in ((-5.15, 0.35, 3.1), (-4.75, 0.22, 2.6), (4.7, 0.3, 3.1), (5.1, 0.22, 2.4), (-7.6, 0.4, 6.4),
                         (7.3, 0.35, 6.6)):
            fbox(front0, u, u + w, 1.45, zt, 0.0, 0.05, 'StreakS', back=False)
    for face, u0, u1, seed in ((('x', GX, 1), GY0, GY1, 5), (('x', -GX, -1), GY0, GY1, 6), (('y', GY1, 1), -GX, GX, 7)):
        slits = [(u0 + (u1 - u0) * f - 0.5, u0 + (u1 - u0) * f + 0.5, 3.0, 5.4) for f in (0.25, 0.75)]
        stone_face(face, u0, u1, 0, Z1 - 0.4, slits, seed, dens=0.1, plinth=1.5 if V3 else 1.1)
        for a, b, z0, z1 in slits:
            lit_g = (seed + int(a)) % 2 == 0 if not V3 else (seed in (5, 6) and a < (u0 + u1) / 2)
            window(face, (a + b) / 2, 4.2, 0.6, 2.0, lit_g, shutters=False, bars=1, sill=False)
            if V3:   # rain streaks from the slit sill straight down to the plinth
                um = (a + b) / 2
                fbox(face, um - 0.32, um - 0.02, 1.45, 3.2, 0.0, 0.05, 'StreakS', back=False)
                fbox(face, um + 0.08, um + 0.26, 2.0, 3.2, 0.0, 0.05, 'StreakS', back=False)
            else:
                fbox(face, (a + b) / 2 - 0.25, (a + b) / 2 + 0.15, 1.4, 2.9, 0.0, 0.05, 'Grime', back=False)
        for k in range(3):     # rain streaks under the jetty
            u = u0 + (u1 - u0) * (0.12 + 0.38 * k)
            fbox(face, u, u + 0.5, 4.8, Z1 - 0.4, 0.0, 0.04, 'StoneD', back=False)
    # string course on top of the stone storey
    bb(-GX - 0.2, GX + 0.2, GY0 - 0.25, GY1 + 0.2, Z1 - 0.45, Z1 - 0.05, 'StoneL')
    sec('stone')
    # arched gate with voussoirs and a big keystone, closed double doors with horizontal iron straps only
    gw, gs, gz = 3.0, 1.3, 4.6        # half width, sill (dock height), spring line
    bb(-gw, gw, GY0 - 0.15, GY0 + 0.2, gs, gz, 'Door')
    prism([(-gw + math.cos(a) * 0 + gw * math.cos(math.pi * k / 6), gz + gw * 0.45 * math.sin(math.pi * k / 6))
           for k, a in enumerate([0] * 7)] + [(-gw, gz)], 0.35, (0, GY0 + 0.02, 0), 'Door')
    bb(-0.08, 0.08, GY0 - 0.25, GY0, gs, gz + gw * 0.45, 'WoodD')
    for zz in (gs + 0.9, gs + 2.6, gz - 0.4):
        bb(-gw + 0.25, gw - 0.25, GY0 - 0.28, GY0 - 0.12, zz, zz + 0.25, 'Metal')
    for sx in (-1, 1):
        cyl(0.18, 0.08, (sx * 0.5, GY0 - 0.3, gs + 2.0), 'Metal', segs=6, rot=(math.pi / 2, 0, 0))
        bb(sx * gw - 0.55 + sx * 0.3, sx * gw + 0.55 + sx * 0.3, GY0 - 0.5, GY0, gs - 0.1, gz, 'StoneL')
    nv = 9
    for k in range(nv):
        a = math.pi * (k + 0.5) / nv
        big = k == nv // 2
        r0, r1 = 1.0, 1.0
        cx, cz = (gw + 0.55) * math.cos(a), gz + (gw * 0.45 + 0.55) * math.sin(a)
        cbox((0.95 if not big else 1.25, 0.55, 1.2 if not big else 1.5), (cx, GY0 - 0.25, cz + (0.1 if big else 0)),
             'StoneL' if k % 2 == 0 else 'StoneM', rot=(0, -(a - math.pi / 2), 0))
    # loading dock in front of the gate: stone, steps on the right, plank ramp to the left
    DY0 = GY0 - 3.2
    bb(-6.5, 6.5, DY0, GY0, 0, 1.3, 'StoneD')
    bb(-6.7, 6.7, DY0 - 0.2, GY0, 1.1, 1.35, 'StoneL')
    for k in range(5):
        u = -5.8 + k * 2.9
        bb(u - 1.0, u + 1.0, DY0 - 0.12, DY0 + 0.02, 0.15, 1.0, 'StoneM' if k % 2 else 'StoneX', drop=('+y',))
    for k, (h, dy) in enumerate(((0.45, 1.6), (0.9, 0.8))):
        bb(6.5, 8.2, DY0 + 0.5, GY0 - 0.2 - (1 - k) * 0, 0, h, 'StoneM')
    for k in range(5):
        y = DY0 + 0.2 + k * 0.62
        beam3((-6.4, y, 1.33), (-9.8, y, 0.05), 0.58, 0.16, 'Boards' if k % 2 else 'BoardsD')
    for y in (DY0 + 0.25, GY0 - 0.35):
        beam3((-6.4, y, 1.2), (-9.6, y, -0.05), 0.2, 0.22, 'WoodD')
    sec('gate+dock')
    # ---- half-timbered storeys
    F2 = [('y', GY0 - 0.5, -1, -GX - 0.5, GX + 0.5), ('x', GX + 0.5, 1, GY0 - 0.5, GY1 + 0.3),
          ('x', -GX - 0.5, -1, GY0 - 0.5, GY1 + 0.3), ('y', GY1 + 0.3, 1, -GX - 0.5, GX + 0.5)]
    F3 = [('y', GY0 - 1.0, -1, -GX - 1.0, GX + 1.0), ('x', GX + 1.0, 1, GY0 - 1.0, GY1 + 0.6),
          ('x', -GX - 1.0, -1, GY0 - 1.0, GY1 + 0.6), ('y', GY1 + 0.6, 1, -GX - 1.0, GX + 1.0)]
    lit = [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1, 0]
    li = [0]

    def nxt():
        li[0] += 1
        return lit[li[0] % len(lit)]
    for lvl, (faces, z0, z1) in enumerate(((F2, Z1, Z2), (F3, Z2, Z3))):
        for i, (ax, pl, sg, u0, u1) in enumerate(faces):
            face = (ax, pl, sg)
            zc = z0 + 3.3
            holes = []
            if i == 0:     # street gable: central loading door + a window each side
                dz0 = z0 + 0.9
                holes = [(-1.6, 1.6, dz0, dz0 + 4.2), (-6.4, -4.6, zc - 1.0, zc + 1.0), (4.6, 6.4, zc - 1.0, zc + 1.0)]
            elif i in (1, 2) and V3:     # three narrow vent slits per storey on the long sides
                holes = [(u0 + (u1 - u0) * f - 0.2, u0 + (u1 - u0) * f + 0.2, zc - 0.75, zc + 0.75) for f in (0.2, 0.5, 0.8)]
            elif i in (1, 2):
                holes = [(u0 + (u1 - u0) * f - 0.8, u0 + (u1 - u0) * f + 0.8, zc - 1.0, zc + 1.0) for f in (0.3, 0.72)]
            else:
                holes = [(-1.0, 1.0, zc - 1.0, zc + 1.0)] if lvl == 1 else [(-5.8, -4.2, zc - 1.0, zc + 1.0), (4.2, 5.8, zc - 1.0, zc + 1.0)]
            timber(face, u0, u1, z0, z1, [(a - 0.3, b + 0.3, c - 0.3, d + 0.3) for a, b, c, d in holes],
                   rails=(z0 + 2.0,), step=3.2)
            for a, b, c, d in holes:
                if i == 0 and a == -1.6:
                    continue
                if V3:   # granary: only ONE lit window on the street front (1st floor, left); the rest closed
                    uc_, zc_ = (a + b) / 2, (c + d) / 2
                    if i in (1, 2):
                        vent_slit(face, uc_, zc_)
                    elif i == 0 and lvl == 0 and a < 0:
                        window(face, uc_, zc_, b - a, d - c, True, shutters=True)
                    else:
                        shut_window(face, uc_, zc_, b - a, d - c)
                    continue
                window(face, (a + b) / 2, (c + d) / 2, b - a, d - c, nxt(), shutters=i < 3)
            # grime: soot/rain streaks under some sills
            rr = random.Random(30 + lvl * 4 + i)
            for a, b, c, d in holes[:2]:
                if rr.random() < 0.7 and not (V3 and i in (1, 2)):
                    fbox(face, (a + b) / 2 - 0.3, (a + b) / 2 + 0.2, z0 + 0.5, c - 0.85, 0.0, 0.03, 'Grime', back=False)
        # loading door on the street gable (closed boards, horizontal ledges, a small lit gap at the top)
        dz0 = z0 + 0.9
        f0 = ('y', faces[0][1], -1)
        fbox(f0, -1.75, 1.75, dz0 - 0.15, dz0 + 4.35, 0.0, 0.18, 'WoodD', back=False)
        fbox(f0, -1.5, 1.5, dz0, dz0 + 4.2, 0.0, 0.26, 'Door', back=False)
        fbox(f0, -0.05, 0.05, dz0, dz0 + 4.2, 0.0, 0.3, 'WoodD', back=False)
        for zz in (dz0 + 0.6, dz0 + 3.4):
            fbox(f0, -1.4, 1.4, zz, zz + 0.25, 0.0, 0.34, 'Metal', back=False)
        if not V3:
            fbox(f0, -1.3, 1.3, dz0 + 3.95, dz0 + 4.15, 0.0, 0.28, 'Glow', back=False)
        fbox(f0, -1.9, 1.9, dz0 - 0.45, dz0 - 0.15, 0.0, 0.55, 'WoodD', back=False)
    sec('timber storeys')
    # ---- roof: ridge along Y, gable jettied 0.4 further at the street
    pitch = math.radians(57)
    RX = GX + 1.0
    gy = GY0 - 1.4
    zr, ze = gable_roof_y(-RX, RX, gy, GY1 + 0.6, Z3, pitch, 1.6, 1.0)
    tp = math.tan(pitch)
    for y, sg in ((gy, -1), (GY1 + 0.6, 1)):
        bb(-RX, RX, min(y, y - sg * 0.6), max(y, y - sg * 0.6), Z3 - 0.35, Z3 + 0.15, 'WoodD')
        prism([(-RX, Z3), (RX, Z3), (0.0, zr - 0.1)], 0.6, (0, y - sg * 0.3, 0), 'Plaster')
    sec('roof')
    # street gable framing: posts cut by the roof line, two rails, braces only at the eaves ends
    gf = ('y', gy, -1)
    door_h = (-1.6, 1.6, Z3 + 0.9, Z3 + 5.1)
    hoist_door = door_h
    hx = [-RX + 0.4, -7.0, -4.6, -1.9, 1.9, 4.6, 7.0, RX - 0.4]
    for x in hx:
        top = Z3 + (RX - abs(x)) * tp - 0.4
        spans = [(Z3 + 0.4, top)]
        if abs(x) < 2.0:
            spans = [(door_h[3] + 0.3, top)]
        for s0, s1 in spans:
            if s1 - s0 > 0.4:
                fbox(gf, x - 0.25, x + 0.25, s0, s1, 0.0, 0.22, 'Wood', back=False, ends='z')
    for zz in (Z3 + 5.4, Z3 + 9.5):
        half = RX - (zz - Z3) / tp
        for a, b in ((-half, -1.9), (1.9, half)) if zz < door_h[3] + 1 else ((-half, half),):
            fbox(gf, a, b, zz, zz + 0.4, 0.0, 0.2, 'WoodD', back=False)
    for sx in (-1, 1):
        fbeam(gf, (sx * (RX - 0.7), Z3 + 0.4), (sx * 4.85, Z3 + 5.4), 0.0, 0.2, 0.4, 'Wood')
    # back gable (seen from the town): the same frame without the door, two windows on the axis
    gbk = ('y', GY1 + 0.6, 1)
    for x in hx[1:-1]:
        top = Z3 + (RX - abs(x)) * tp - 0.4
        if abs(x) < 2.0:
            continue
        fbox(gbk, x - 0.25, x + 0.25, Z3 + 0.4, top, 0.0, 0.22, 'Wood', back=False, ends='z')
    for zz in (Z3 + 5.4, Z3 + 9.5):
        half = RX - (zz - Z3) / tp
        fbox(gbk, -half, half, zz, zz + 0.4, 0.0, 0.2, 'WoodD', back=False, ends='u')
    for sx in (-1, 1):
        fbeam(gbk, (sx * (RX - 0.7), Z3 + 0.4), (sx * 4.85, Z3 + 5.4), 0.0, 0.2, 0.4, 'Wood')
    if V3:
        shut_window(gbk, 0, Z3 + 2.9, 1.4, 1.8)
        vent_slit(gbk, 0, Z3 + 7.5)
    else:
        window(gbk, 0, Z3 + 2.9, 1.4, 1.8, True, shutters=False)
        window(gbk, 0, Z3 + 7.5, 1.0, 1.3, False, shutters=False, bars=1)
    # gable windows (small, lit) and the open hoist door with dark interior and a lit lamp deep inside
    if V3:   # the gable's only light is the lamp deep inside the open hoist door
        for sx in (-1, 1):
            shut_window(gf, sx * 5.8, Z3 + 2.8, 1.2, 1.5)
        vent_slit(gf, 0, Z3 + 12.0, 0.4, 1.3)
    else:
        for sx in (-1, 1):
            window(gf, sx * 5.8, Z3 + 2.8, 1.2, 1.5, sx > 0)
        window(gf, 0, Z3 + 12.0, 1.0, 1.2, True, shutters=False)
    fbox(gf, door_h[0] - 0.2, door_h[1] + 0.2, door_h[2] - 0.2, door_h[3] + 0.2, 0.0, 0.2, 'WoodD', back=False)
    fbox(gf, door_h[0], door_h[1], door_h[2], door_h[3], 0.0, 0.24, 'Hole', back=False)
    fbox(gf, -0.6, 0.6, door_h[2] + 2.0, door_h[2] + 3.1, 0.0, 0.26, 'Glow', back=False)
    # door leaves swung open against the gable (left and right)
    for sx in (-1, 1):
        fbox(gf, sx * 1.85, sx * 1.85 + sx * 1.55, door_h[2], door_h[3], 0.0, 0.2, 'Door', back=False) \
            if sx > 0 else fbox(gf, -3.4, -1.85, door_h[2], door_h[3], 0.0, 0.2, 'Door', back=False)
    fbox(gf, -2.0, 2.0, door_h[2] - 0.5, door_h[2] - 0.15, 0.0, 0.7, 'WoodD', back=False)
    # sacks waiting in the open hoist door
    sack(-0.6, gy + 0.3, door_h[2], s=0.8, seed=3)
    sec('gable')
    # ---- hoist housing over the hoist door: a little gabled hood carried by THREE cantilevers (the hoist beam in the
    # middle, two outriggers at the hood eaves), each with a strut down to the gable; pulley under the beam end,
    # a sling of two sacks almost at the door sill, the hauling rope going into the door. It reads as a roofed
    # bay of the building, not as a post with an arm.
    hz = door_h[3] + 1.0              # underside of the cantilevers
    out = 4.4                         # how far the hood sticks out of the gable
    yb = gy - out
    hw = 2.3                          # half width of the hood
    for x, w in ((0.0, 0.75), (-hw + 0.25, 0.5), (hw - 0.25, 0.5)):
        bb(x - w / 2, x + w / 2, yb - (0.5 if x == 0 else 0.0), gy + 0.3, hz, hz + w, 'WoodD')
    beam3((0, gy - 0.1, hz - 3.2), (0, yb + 1.1, hz + 0.05), 0.34, 0.36, 'Wood')    # one strut, on the beam axis
    for sx in (-1, 1):     # short knee blocks under the outriggers, tight against the gable
        bb(sx * (hw - 0.25) - 0.25, sx * (hw - 0.25) + 0.25, gy - 0.9, gy + 0.2, hz - 1.0, hz, 'Wood')
    bb(-hw, hw, yb - 0.1, yb + 0.35, hz + 0.45, hz + 0.85, 'WoodD')
    hp = math.radians(50)
    zr_h = hz + 0.85 + (hw + 0.5) * math.tan(hp)
    for sx in (-1, 1):
        pts = [(sx * (hw + 0.5), yb - 0.4, hz + 0.75), (sx * (hw + 0.5), gy, hz + 0.75), (0, gy, zr_h), (0, yb - 0.4, zr_h)]
        slab(pts if sx > 0 else pts[::-1], 0.3, 'Roof')
        beam3((sx * (hw + 0.6), yb - 0.5, hz + 0.6), (0, yb - 0.5, zr_h + 0.15), 0.25, 0.42, 'Wood')
    prism([(-hw, hz + 0.85), (hw, hz + 0.85), (0.0, zr_h - 0.25)], 0.2, (0, yb + 0.2, 0), 'BoardsD')
    cbox((0.42, out + 0.5, 0.42), (0, gy - out / 2 - 0.2, zr_h + 0.05), 'RoofEdge', rot=(0, math.pi / 4, 0))
    sheaf(0, yb + 0.05, hz + 1.2, 0, s=0.95)      # the city granary emblem on the hood gable
    # pulley block close under the beam end (iron strap + wheel)
    py = yb + 0.1
    bb(-0.09, 0.09, py - 0.12, py + 0.12, hz - 0.6, hz, 'Metal')
    torus(0.45, 0.11, (0, py, hz - 0.95), 'WoodL', seg=10, ring=4, rot=(0, math.pi / 2, 0))
    cyl(0.13, 0.5, (0.25, py, hz - 0.95), 'Metal', segs=6, rot=(0, -math.pi / 2, 0))
    sack_top = door_h[2] + (2.2 if V3 else -1.2)     # v3: the sling is hauled up level with the door sill
    seg_between((0, py - 0.45, hz - 0.95), (0, py - 0.45, sack_top + 0.1), 0.08, 'Rope', segs=4)
    seg_between((0, py + 0.45, hz - 0.95), (0.5, gy + 0.2, door_h[2] + 1.5), 0.08, 'Rope', segs=4)
    # sling of two fat sacks side by side under a hook: cargo, clearly wider than tall
    sy_ = py - 0.45
    torus(0.18, 0.06, (0, sy_, sack_top), 'Metal', seg=6, ring=3, rot=(math.pi / 2, 0, 0))
    for sx in (-1, 1):
        seg_between((0, sy_, sack_top - 0.1), (sx * 0.95, sy_, sack_top - 0.9), 0.06, 'Rope', segs=4)
        cbox((1.15, 1.0, 1.55), (sx * 0.62, sy_, sack_top - 1.75), 'Sack' if sx < 0 else 'SackD',
             rot=(0, sx * 0.12, 0.1 * sx), bevel=0.3)
        cyl(0.22, 0.32, (sx * 0.7, sy_, sack_top - 1.05), 'Rope', segs=5, r2=0.12)
    seg_between((-1.2, sy_, sack_top - 1.9), (1.2, sy_, sack_top - 1.9), 0.06, 'Rope', segs=4)
    sec('hoist')
    # ---- ridge vent (dymnik) and slit vent dormers in two rows per side
    vy = GY1 - 3.0
    bb(-1.3, 1.3, vy - 1.3, vy + 1.3, zr - 1.6, zr + 0.6, 'Boards')
    for k in range(2):
        for sx in (-1, 1):
            bb(sx * 1.38 - 0.06, sx * 1.38 + 0.06, vy - 1.1, vy + 1.1, zr + 0.75 + k * 0.45, zr + 0.95 + k * 0.45, 'WoodD')
            bb(-1.1, 1.1, vy + sx * 1.38 - 0.06, vy + sx * 1.38 + 0.06, zr + 0.75 + k * 0.45, zr + 0.95 + k * 0.45, 'WoodD')
    bb(-1.15, 1.15, vy - 1.15, vy + 1.15, zr + 0.6, zr + 2.1, 'Hole')
    for sx in (-1, 1):
        for sy in (-1, 1):
            bb(sx * 1.3 - 0.18, sx * 1.3 + 0.18, vy + sy * 1.3 - 0.18, vy + sy * 1.3 + 0.18, zr + 0.4, zr + 2.2, 'Wood')
    cyl(2.5, 2.4, (0, vy, zr + 2.1), 'Roof', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    cyl(0.08, 1.4, (0, vy, zr + 4.3), 'Metal', segs=4)
    cyl(0.22, 0.5, (0, vy, zr + 5.6), 'Metal', segs=4, r2=0.0)
    for sg in (-1, 1):
        for xpos, ys in ((4.4, (GY0 + 2.5, GY1 - 1.5)),):
            for y in ys:
                slit_dormer(0, y, zr, pitch, sg, xpos)
    sec('vents')
    # ---- props: lantern on a two-arm bracket by the gate, sack stack with the cat, barrels, wagon, yard
    lantern_bracket(('y', GY0, -1), -4.9, 4.6)
    lantern_bracket(('y', GY0, -1), 4.9, 4.6)
    sec('lanterns')
    if V3:   # five sacks on the dock right by the gate leaves (3 left, 2 right), waiting for the hoist
        for k, (x, y, s, m) in enumerate(((-4.3, DY0 + 2.3, 1.0, 'Sack'), (-3.9, DY0 + 1.1, 0.95, 'SackD'),
                                          (-5.2, DY0 + 1.7, 0.95, 'Sack'), (4.1, DY0 + 2.2, 1.0, 'SackD'),
                                          (4.6, DY0 + 1.1, 0.9, 'Sack'))):
            sack(x, y, 1.35, yaw=k * 0.7, s=s, m=m, seed=10 + k)
        sec('dock sacks')
    else:
        for k, (x, y, z, s, m) in enumerate(((-5.5, DY0 + 0.8, 1.35, 1.0, 'Sack'), (-4.4, DY0 + 0.9, 1.35, 0.95, 'SackD'),
                                              (-5.0, DY0 + 2.0, 1.35, 1.0, 'Sack'), (-3.7, DY0 + 2.2, 1.35, 0.9, 'Sack'))):
            sack(x, y, z, yaw=k * 0.7, s=s, m=m, seed=10 + k)
        sack(-4.95, DY0 + 1.4, 2.55, yaw=1.4, s=1.1, lying=True, seed=21)
        cat(-4.9, DY0 + 1.35, 3.2, 0.35)
        sec('dock sacks+cat')
    for x, y, z, s in ((7.6, -9.5, 0, 1.0), (9.1, -8.4, 0, 0.95), (8.35, -8.95, 1.85, 0.9)):
        barrel(x, y, z, s)
    if not V3:
        barrel(9.2, -11.6, 0, 0.95, lie=0.4)
    sec('barrels')
    if V3:   # wagon 3 studs left of the gate, backed up to the dock; the cat sits on the top sack
        WX, WY, WYAW = -6.0, -10.4, math.radians(-96)
        wagon(WX, WY, WYAW, seed=50)
        c_, s_ = math.cos(WYAW), math.sin(WYAW)
        lx, ly = -0.6, -0.25
        cat_v3(WX + lx * c_ - ly * s_, WY + lx * s_ + ly * c_, 1.15 + 0.58 + 0.55 + 0.55, -0.45)
    else:
        for k in range(3):
            sack(4.6 + (k % 3) * 1.1, DY0 + 0.9 + (k // 3) * 1.0, 1.35, yaw=k * 1.1, s=0.85,
                 m='SackD' if k % 2 else 'Sack', seed=30 + k)
        wagon(-7.4, -10.2, math.radians(-96), seed=50)
    sec('wagon')
    # grain spill and a yard of cobbles + trampled earth (thin, sits on the terrain)
    for k in range(2 if V3 else 3):
        ico(0.6, (-0.8 + k * 0.4, DY0 - 0.6 - k * 0.3, 0.0), 'Grain', sub=0, scale=(1.4, 0.9, 0.25), seed=k, jitter=0.15)
    bb(-11.8, 11.8, -16.8, GY0, -0.3, 0.04, 'Cobble')
    for k in range(6):
        x = rnd.uniform(-9, 9)
        y = rnd.uniform(-16, -9)
        bb(x - rnd.uniform(1, 2.5), x + rnd.uniform(1, 2.5), y - 1.0, y + 1.0, 0.0, 0.07, 'Earth')
    sec('props')
    CAMS = {1: ((-30.0, -52.0, 9.0), (0.5, -2.0, 16.0), 27),
            2: ((40.0, 42.0, 11.0), (0.0, 4.0, 15.0), 27),
            3: ((-16.0, -30.0, 12.0), (0.0, -6.0, 21.0), 30)}


# ================================================================ VERSION 2
def halfhip_roof(x0, x1, y0, y1, z_wall, pitch, over, gov, zc, hip_pitch, t=0.45, rows=4):
    """Half-hip (naczolkowy) roof, ridge along Y. Sides: trapezoids from the eaves to the ridge; both gable ends
    carry a hipped triangle above zc. Returns (zr, ze, ya, yb, hr)."""
    xc, half = (x0 + x1) / 2, (x1 - x0) / 2
    tp = math.tan(pitch)
    zr = z_wall + half * tp
    ze = z_wall - over * tp
    ya, yb = y0 - gov, y1 + gov
    hr = (zr - zc) / math.tan(hip_pitch)
    xk = (zr - zc) / tp           # half width of the side planes at height zc
    for sg in (-1, 1):
        xe = xc + sg * (half + over)
        pts = [(xe, ya, ze), (xe, yb, ze), (xc + sg * xk, yb, zc), (xc, yb - hr, zr), (xc, ya + hr, zr),
               (xc + sg * xk, ya, zc)]
        slab(pts if sg > 0 else pts[::-1], t, 'Roof')
        up = Vector((-sg * math.cos(pitch), 0, math.sin(pitch)))
        nrm = Vector((sg * math.sin(pitch), 0, math.cos(pitch)))
        Ls = (half + over) / math.cos(pitch)
        for k in range(rows):
            p = Vector((xe, 0, ze)) + up * (1.0 + k * (Ls - 1.6) / rows) + nrm * 0.07
            cut = max(0.0, (p.z - zc) / math.tan(hip_pitch))
            cbox((0.42, yb - ya - 2 * cut + 0.04, 0.2), (p.x, (ya + yb) / 2, p.z), 'RoofStrip', rot=(0, sg * pitch, 0))
        p = Vector((xe, (ya + yb) / 2, ze)) - nrm * 0.12 + up * 0.15
        cbox((0.45, yb - ya + 0.1, 0.7), tuple(p), 'RoofEdge', rot=(0, sg * pitch, 0))
        for yy, s2 in ((ya, 1), (yb, -1)):
            beam3((xe, yy, ze - 0.15), (xc + sg * xk, yy, zc), 0.4, 0.7, 'Wood')       # bargeboards below the hip
            beam3((xc + sg * xk, yy, zc + 0.1), (xc, yy + s2 * hr, zr + 0.1), 0.45, 0.45, 'RoofEdge')   # hip rafter
    for yy, s2 in ((ya, 1), (yb, -1)):
        pts = [(xc - xk, yy, zc), (xc + xk, yy, zc), (xc, yy + s2 * hr, zr)]
        slab(pts if s2 < 0 else pts[::-1], t, 'Roof')
        bb(xc - xk - 0.1, xc + xk + 0.1, yy - 0.25, yy + 0.25, zc - 0.5, zc + 0.05, 'RoofEdge')
    cbox((0.8, yb - ya - 2 * hr + 0.4, 0.8), (xc, (ya + yb) / 2, zr + 0.05), 'RoofEdge', rot=(0, math.pi / 4, 0))
    return zr, ze, ya, yb, hr


def board_face(face, u0, u1, z0, z1, holes, step=1.5, top=None):
    """Vertical battens over the board wall (board-and-batten), cut by the openings; top(u) clips at a gable."""
    n = max(1, round((u1 - u0) / step))
    for k in range(1, n):
        u = u0 + (u1 - u0) * k / n
        zt = z1 if top is None else min(z1, top(u))
        spans = [(z0, zt)]
        for a, b, hz0, hz1 in holes:
            if a - 0.2 < u < b + 0.2:
                spans = [(s0, min(s1, hz0)) for s0, s1 in spans] + [(max(s0, hz1), s1) for s0, s1 in spans]
        for s0, s1 in spans:
            if s1 - s0 > 0.3:
                fbox(face, u - 0.14, u + 0.14, s0, s1, 0.0, 0.12, 'Wood', back=False, ends='z')


def staddle(x, y, h):
    """Stone mushroom: a tapering dark stem and a wide flat cap (rats cannot climb round the cap)."""
    cyl(0.8, h - 0.4, (x, y, 0), 'StoneM', segs=6, r2=0.45, bottom=False)
    cyl(1.3, 0.45, (x, y, h - 0.45), 'StoneL', segs=7, r2=1.1)


def build_2():
    global CAMS
    BX, BY0, BY1 = 8.0, -7.0, 14.0
    FZ, WZ = 3.0, 12.5             # floor and wall plate
    SH = FZ - 0.55                 # top of the staddle caps
    # staddles 3 x 4 and the sill frame on them
    for x in (-6.4, 0.0, 6.4):
        for y in (-5.6, 1.2, 7.6, 12.8):
            staddle(x, y, SH)
    bb(-BX - 0.3, BX + 0.3, BY0 - 0.3, BY1 + 0.3, SH, FZ, 'WoodD')
    for x in (-6.4, 0.0, 6.4):
        bb(x - 0.35, x + 0.35, BY0 - 0.45, BY1 + 0.45, SH - 0.25, SH + 0.05, 'Wood')
    sec('staddles')
    # body: boards, corner posts, sill, mid rail and the wall plate (oczep) with log ends at the corners
    bb(-BX, BX, BY0, BY1, FZ, WZ, 'BoardsG')
    for sx in (-1, 1):
        for sy, yy in ((-1, BY0), (1, BY1)):
            bb(sx * BX - 0.4, sx * BX + 0.4, yy - 0.4, yy + 0.4, FZ, WZ, 'Wood', drop=('-z',))
    for z0, z1 in ((FZ, FZ + 0.6), (WZ - 0.6, WZ), (FZ + 4.5, FZ + 4.95)):
        bb(-BX - 0.2, BX + 0.2, BY0 - 0.2, BY1 + 0.2, z0, z1, 'WoodD', drop=('-z',) if z0 > FZ else ())
    for sx in (-1, 1):       # plate log ends sticking out at the gables
        for yy, sy in ((BY0, -1), (BY1, 1)):
            bb(sx * BX - 0.3, sx * BX + 0.3, yy + sy * 0.2, yy + sy * 0.9, WZ - 0.6, WZ, 'Wood', drop=())
    front = ('y', BY0, -1)
    door = (-2.4, 2.4, FZ + 0.2, FZ + 6.0)
    hatch = (-1.5, 1.5, WZ + 0.3, WZ + 3.6)
    board_face(front, -BX + 0.4, BX - 0.4, FZ + 0.6, WZ - 0.6, [door, (-6.0, -4.6, FZ + 3.6, FZ + 5.8), (4.6, 6.0, FZ + 3.6, FZ + 5.8)])
    for face, u0, u1, wins in ((('x', BX, 1), BY0, BY1, (0.2, 0.5, 0.8)), (('x', -BX, -1), BY0, BY1, (0.2, 0.5, 0.8)),
                               (('y', BY1, 1), -BX, BX, (0.5,))):
        ws = [(u0 + (u1 - u0) * f - 0.7, u0 + (u1 - u0) * f + 0.7, FZ + 5.4, FZ + 7.4) for f in wins if 0 < f]
        board_face(face, u0 + 0.4, u1 - 0.4, FZ + 0.6, WZ - 0.6, ws)
        for k, (a, b, c, d) in enumerate(ws):
            window(face, (a + b) / 2, (c + d) / 2, b - a, d - c, k != 1 or face[0] == 'y', shutters=k == 1)
        # green-grey weathering at the foot and some moss on the sill
        fbox(face, u0, u1, FZ + 0.6, FZ + 1.6, 0.0, 0.05, 'BoardsD', back=False, ends='u')
        rr = random.Random(int(u0 * 7 + u1))
        for k in range(2):
            u = rr.uniform(u0 + 1, u1 - 3)
            fbox(face, u, u + rr.uniform(1.0, 2.2), FZ + 0.55, FZ + 0.85, 0.0, 0.32, 'Moss', back=False)
    for sx in (-1, 1):
        window(front, sx * 5.3, FZ + 4.7, 1.2, 1.6, sx < 0, shutters=True)
    sec('body')
    # main door (closed): planks, horizontal ledges only, iron hinges, a lit gap at the top, sill board
    fbox(front, door[0] - 0.35, door[1] + 0.35, door[2] - 0.2, door[3] + 0.4, 0.0, 0.2, 'WoodD', back=False)
    fbox(front, door[0], door[1], door[2], door[3], 0.0, 0.28, 'Door', back=False)
    fbox(front, -0.06, 0.06, door[2], door[3], 0.0, 0.33, 'WoodD', back=False, ends='z')
    for zz in (door[2] + 1.0, door[3] - 1.3):
        for sx in (-1, 1):
            fbox(front, sx * 0.25, sx * (door[1] - 0.15), zz, zz + 0.28, 0.0, 0.36, 'Metal', back=False)
    fbox(front, door[0] + 0.2, door[1] - 0.2, door[3] - 0.3, door[3] - 0.1, 0.0, 0.3, 'Glow', back=False)
    lantern_bracket(front, -3.6, FZ + 3.8)
    sec('door')
    # roof: half-hip, deep overhang at the front (it hoods the hoist), shingle colour
    pitch, hip = math.radians(52), math.radians(58)
    zc = WZ + 5.2
    zr, ze, ya, yb, hr = halfhip_roof(-BX, BX, BY0, BY1, WZ, pitch, 2.1, 2.6, zc, hip, rows=4)
    tp = math.tan(pitch)
    zhip_wall = min(zr - 0.3, zc + (BY0 - ya) * math.tan(hip) - 0.45)
    zhip_back = min(zr - 0.3, zc + (yb - BY1) * math.tan(hip) - 0.45)
    for y, sg, ztop in ((BY0, -1, zhip_wall), (BY1, 1, zhip_back)):
        xt = (zr - ztop) / tp
        pts = [(-BX, WZ), (BX, WZ), (xt, ztop), (-xt, ztop)]
        prism(pts, 0.6, (0, y - sg * 0.3, 0), 'BoardsG')
        gface = ('y', y, sg)
        board_face(gface, -BX + 0.3, BX - 0.3, WZ, ztop, [hatch] if sg < 0 else [(-0.8, 0.8, WZ + 1.2, WZ + 2.8)],
                   step=1.3, top=lambda u, zt=ztop: min(zt, zr - abs(u) * tp - 0.3))
        # dymnik: the dark triangular smoke/vent opening right under the half-hip, with three louvres
        dz0 = ztop - 2.6
        prism([(-1.7, dz0), (1.7, dz0), (0.0, ztop - 0.1)], 0.1, (0, y + sg * 0.05, 0), 'Hole')
        for k in range(3):
            zz = dz0 + 0.35 + k * 0.7
            wl = 1.7 * (1 - (zz - dz0 + 0.25) / 2.5)
            fbox(gface, -wl, wl, zz, zz + 0.22, 0.0, 0.2, 'WoodD', back=False)
        fbox(gface, -2.1, 2.1, dz0 - 0.35, dz0, 0.0, 0.3, 'WoodD', back=False)
        if sg > 0:
            window(gface, 0, WZ + 2.0, 1.6, 1.6, True, shutters=False)
    sec('roof+gables')
    # hoist under the half-hip: beam through the gable with one strut, pulley, a taut rope straight down to a sack
    # standing on the loading platform (nothing dangles), the hauling end into the open hatch
    fbox(front, hatch[0] - 0.3, hatch[1] + 0.3, hatch[2] - 0.3, hatch[3] + 0.3, 0.0, 0.22, 'WoodD', back=False)
    fbox(front, hatch[0], hatch[1], hatch[2], hatch[3], 0.0, 0.26, 'Hole', back=False)
    fbox(front, -0.5, 0.5, hatch[2] + 1.6, hatch[2] + 2.5, 0.0, 0.28, 'Glow', back=False)
    fbox(front, hatch[0] - 1.6, hatch[0] - 0.05, hatch[2], hatch[3], 0.0, 0.22, 'Door', back=False)
    fbox(front, hatch[1] + 0.05, hatch[1] + 1.6, hatch[2], hatch[3], 0.0, 0.22, 'Door', back=False)
    sack(0.5, BY0 + 0.4, hatch[2], s=0.8, m='SackD', seed=7)
    hz = hatch[3] + 0.5
    yb_ = ya - 0.9
    bb(-0.45, 0.45, yb_, BY0 + 0.4, hz, hz + 0.85, 'WoodD')
    cbox((0.7, 0.3, 0.5), (0, yb_ + 0.1, hz + 1.05), 'WoodD')         # carved stop block on the beam end
    beam3((0, BY0 - 0.1, hz - 3.6), (0, yb_ + 1.6, hz + 0.05), 0.4, 0.42, 'Wood')
    for sx in (-1, 1):          # side cheeks tying the beam into the gable
        bb(sx * 0.75 - 0.15, sx * 0.75 + 0.15, BY0 - 1.4, BY0 + 0.1, hz - 0.2, hz + 1.0, 'Wood')
    py = yb_ + 0.35
    bb(-0.09, 0.09, py - 0.12, py + 0.12, hz - 0.55, hz, 'Metal')
    torus(0.45, 0.11, (0, py, hz - 0.9), 'WoodL', seg=10, ring=4, rot=(0, math.pi / 2, 0))
    cyl(0.13, 0.5, (0.25, py, hz - 0.9), 'Metal', segs=6, rot=(0, -math.pi / 2, 0))
    seg_between((0.55, py + 0.45, hz - 0.9), (0.9, BY0 - 0.2, hatch[2] + 1.4), 0.08, 'Rope', segs=4)
    sec('hoist')
    # loading platform on posts at floor height, plank ramp to the right, steps on the left
    PY0 = BY0 - 4.3
    bb(-3.4, 3.4, PY0, BY0, FZ - 0.35, FZ, 'Boards')
    for k in range(6):
        y = PY0 + 0.35 + k * 0.72
        bb(-3.5, 3.5, y - 0.05, y + 0.05, FZ, FZ + 0.03, 'BoardsD', drop=('-z',))
    for x in (-3.1, 3.1):
        bb(x - 0.3, x + 0.3, PY0 + 0.1, PY0 + 0.7, 0, FZ - 0.35, 'Wood', drop=('+z', '-z'))
        cyl(0.55, 0.35, (x, PY0 + 0.4, 0), 'StoneD', segs=5)
    bb(-3.4, 3.4, PY0, PY0 + 0.3, FZ - 0.9, FZ - 0.35, 'WoodD')
    for k in range(4):
        y = PY0 + 0.3 + k * 0.52
        beam3((3.3, y, FZ - 0.05), (10.6, y, 0.05), 0.5, 0.14, 'Boards' if k % 2 else 'BoardsD')
    for k in range(5):
        x = 4.3 + k * 1.3
        zz = FZ - (x - 3.3) / 7.3 * FZ + 0.12
        bb(x - 0.09, x + 0.09, PY0 + 0.15, PY0 + 2.05, zz - 0.05, zz + 0.08, 'WoodD', drop=('-z',))
    for k in range(4):
        h = FZ * (4 - k) / 4.6
        bb(-4.1 - k * 0.7, -3.4 - k * 0.7, PY0 + 0.6, BY0 - 0.6, 0, h, 'Boards' if k % 2 else 'WoodD')
    # rope taut from the pulley to the sack on the platform edge (the sack waits to be hoisted)
    sack_y = py - 0.45
    sack(0.0, sack_y, FZ, yaw=0.1, s=1.05, seed=9)
    seg_between((0, sack_y, hz - 0.9), (0, sack_y, FZ + 1.4), 0.08, 'Rope', segs=4)
    for sx in (-1, 1):
        seg_between((0, sack_y, FZ + 1.4), (sx * 0.5, sack_y, FZ + 0.7), 0.05, 'Rope', segs=4)
    bb(-3.35, -2.85, PY0 + 0.05, PY0 + 0.55, FZ, FZ + 2.4, 'Wood', drop=('-z',))
    x, y, z = -3.1, PY0 + 0.3, FZ + 2.4
    cbox((0.7, 0.7, 0.12), (x, y, z + 0.06), 'Metal')
    cbox((0.5, 0.5, 0.75), (x, y, z + 0.5), 'Glow')
    for sx in (-1, 1):
        for sy in (-1, 1):
            cbox((0.08, 0.08, 0.75), (x + sx * 0.28, y + sy * 0.28, z + 0.5), 'Metal', drop=('+z', '-z'))
    cyl(0.52, 0.42, (x, y, z + 0.87), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    sec('platform')
    # props: sacks with the cat on the platform, barrels under the granary and by the ramp, wagon, yard
    for k, (x, y, s, m) in enumerate(((-2.6, PY0 + 0.9, 1.0, 'Sack'), (-1.5, PY0 + 1.0, 0.95, 'SackD'),
                                      (-2.7, PY0 + 2.1, 1.0, 'Sack'), (2.5, BY0 - 1.0, 0.9, 'Sack'))):
        sack(x, y, FZ, yaw=k * 0.8, s=s, m=m, seed=20 + k)
    sack(-2.2, PY0 + 1.5, FZ + 1.2, yaw=1.5, s=1.1, lying=True, seed=26)
    cat(-2.2, PY0 + 1.45, FZ + 1.82, 0.4)
    for x, y in ((-3.2, -2.0), (2.6, 4.8)):
        barrel(x, y, 0, 0.8)
    barrel(-8.8, -9.6, 0, 1.0)
    barrel(9.4, -5.6, 0, 1.0)
    barrel(9.6, -3.4, 0, 0.95)
    wagon(-7.6, -10.0, math.radians(-96), seed=60)
    bb(-11.8, 11.8, -16.8, PY0, -0.3, 0.04, 'Cobble')
    for k in range(5):
        x = rnd.uniform(-9, 9)
        y = rnd.uniform(-16, -12)
        bb(x - rnd.uniform(1, 2.5), x + rnd.uniform(1, 2.5), y - 1.0, y + 1.0, 0.0, 0.07, 'Earth')
    bb(-BX - 1.5, BX + 1.5, BY0 + 0.5, BY1 + 1.5, -0.3, 0.03, 'Earth')
    sec('props')
    CAMS = {1: ((-27.0, -40.0, 5.0), (0.5, -1.0, 9.5), 30),
            2: ((38.0, 38.0, 10.0), (0.0, 4.0, 9.0), 30),
            3: ((25.0, -17.0, 5.5), (4.0, 2.0, 5.0), 30)}


# ================================================================ build, join, export
LIGHTS, CAMS = [], {}
(build_2 if VAR == 2 else build_1)()
sec('end')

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
    print('%-34s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
for (a, ta), (b, tb) in zip(_SEC, _SEC[1:]):
    print('SECTION %-30s %6d' % (b, tb - ta))
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 2) for x in lo], [round(x, 2) for x in hi])
print('LIGHTS(render only)', len(LIGHTS))

for o in bpy.data.objects:
    o.select_set(o in finals)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)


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
    rr = random.Random(5)
    mat('Grass', '#557A45', 'x', 0.97)
    mat('RHouse', '#CFC7B6', 'x', 0.95)
    mat('RTall', '#4E7040', 'x', 0.9)
    mat('RTall2', '#62844F', 'x', 0.9)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    bm = bmesh.new()
    step = 6.0
    for i in range(-30, 30):
        for j in range(-30, 30):
            x0, y0 = i * step, j * step

            def h(x, y):
                dist = max(0.0, max(abs(x) - 16, abs(y) - 20))
                return -0.38 + min(1.0, dist / 30) * (2.5 * math.sin(0.05 * x + 0.7) * math.cos(0.045 * y) +
                                                      0.08 * max(0.0, y - 20))
            vs = [bm.verts.new((x, y, h(x, y))) for x, y in ((x0, y0), (x0 + step, y0), (x0 + step, y0 + step),
                                                               (x0, y0 + step))]
            bm.faces.new(vs)
    link(bm, 'Grass')
    bb(-180, 180, -36.0, -17.0, -0.6, -0.25, 'Cobble')
    bb(-12, 12, -17, 17, -0.6, -0.31, 'Earth')
    bm = bmesh.new()
    bm2 = bmesh.new()
    n = 0
    while n < 2600:
        x, y = rr.uniform(-60, 60), rr.uniform(-16.5, 50)
        if -12.5 < x < 12.5 and -17 < y < 17.5:
            continue
        z = -0.38
        tgt = bm if rr.random() < 0.6 else bm2
        for k in range(3):
            a = rr.uniform(0, 6.28)
            hh = rr.uniform(0.8, 1.9)
            w = rr.uniform(0.12, 0.22)
            ox, oy = math.cos(a) * 0.25, math.sin(a) * 0.25
            px, py = -math.sin(a) * w, math.cos(a) * w
            v = [tgt.verts.new((x + px, y + py, z - 0.1)), tgt.verts.new((x - px, y - py, z - 0.1)),
                 tgt.verts.new((x + ox * 2.5 + rr.uniform(-0.3, 0.3), y + oy * 2.5, z + hh))]
            tgt.faces.new(v)
        n += 1
    link(bm, 'RTall')
    link(bm2, 'RTall2')
    for (x, y, w, d, hh) in ((-42, 10, 14, 14, 14), (58, 30, 14, 16, 13), (-46, -66, 18, 12, 14), (16, -70, 16, 12, 16),
                             (52, -60, 14, 12, 13)):
        z = -0.4
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + hh, 'RHouse')
        for dz in (0.0, hh - 0.6):
            bb(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z + dz, z + dz + 0.6, 'Wood')
        for k in range(int(w // 4) + 1):
            xx = x - w / 2 + k * w / (w // 4)
            bb(xx - 0.3, xx + 0.3, y - d / 2 - 0.15, y + d / 2 + 0.15, z, z + hh, 'Wood')
        prism([(-d / 2 - 1.5, 0.0), (d / 2 + 1.5, 0.0), (0.0, d * 0.75)], w + 2.4, (x, y, z + hh - 1.2), 'Roof',
              rot=(0, 0, math.pi / 2))
        fy = y + d / 2 + 0.2 if y < -30 else y - d / 2 - 0.2
        for xx in (x - w / 4, x + w / 4):
            for zz in (z + 3.5, z + hh * 0.62):
                if rr.random() < 0.65:
                    bb(xx - 1.1, xx + 1.1, fy - 0.1, fy + 0.1, zz, zz + 2.6, 'Glow')
    for i in range(46):
        x, y = rr.uniform(-90, 90), rr.uniform(24, 90)
        if abs(x) < 20 and y < 30:
            continue
        if any(math.hypot(x - c[0][0], y - c[0][1]) < 12 for c in CAMS.values()):
            continue
        z = -0.4 + 0.08 * max(0.0, y - 20)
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
                                       (-900, -100, 260, 380), (900, -200, 260, 400), (-600, -700, 260, 420),
                                       (300, -800, 300, 520))):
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
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '32'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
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
    render_extras()
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.2
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(76), 0, math.radians(float(os.environ.get('SUNZ', '-35'))))
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.35
    fill_d.color = (0.55, 0.62, 0.85)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(25), 0, math.radians(150))
    if True:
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
    # exactly the in-game PointLights (WPISY.md); windows and lantern cores glow only as Neon
    for loc, w in LIGHTS:
        add_light(loc, w * float(os.environ.get('IN', '1.0')), size=0.8)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.45'))
    loc, target, lens = CAMS[shot]
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        loc, target, lens = tuple(v[:3]), tuple(v[3:6]), v[6]
    cam.location = loc
    cam_d.lens = lens
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (VERSION, shot)))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if len(sys.argv) >= 4 and sys.argv[2] == 'render':
    render(int(sys.argv[3]))
