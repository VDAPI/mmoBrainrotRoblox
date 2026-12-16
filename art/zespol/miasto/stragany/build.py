"""Market kit (miasto.stragany) for the city of Vaelthorn: six market stalls and eight market props around the new
merchants' hall (Sukiennice) on the main square.

Stalls (each its own node in the GLB, base about 10 x 5 studs, front = -Y in Blender = the customer side):
  city_stall_bread_01    baker: round and long loaves, pretzels on a pole, wicker baskets of rolls, flour sacks
  city_stall_cloth_01    cloth merchant: bolts of cloth, pleated drapes hanging from a rail, measuring rod
  city_stall_pottery_01  potter: jugs, bowls, plates on a stepped shelf, big jars on the ground
  city_stall_fish_01     fishmonger: crates of ice with fish, whole fish hanging on hooks, scale, barrel (no blood)
  city_stall_herbs_01    greengrocer / herbalist: baskets of apples and pears, herb wreaths and bunches, cabbages
  city_stall_general_01  general trader: sacks, crates, barrel, rope coils, hanging lamp, chest
Props (own nodes): city_market_cart_01, _barrels_01, _crates_01, _applebasket_01, _basketrack_01, _priceboard_01,
_well_01, _table_01.

Two styles of frame and awning (STYLE env / argv):
  A  "striped canvas": four posts, a canvas awning sloping to the front in two-colour stripes, scalloped valance,
     a sign board standing on the front beam.
  B  "gabled tent": a timber frame with a steep two-slope canvas roof on a ridge beam (pennant on a mast), dagged
     hem, cream canvas gables, a front flap on two poles, an iron bracket sign sticking out sideways.

Every mesh is named `<prefix>_<part>__<RobloxMaterial>` (prefix = stall / prop key, unique in the file, so KitColors
can map `<prefix>_<part>` to a colour). Lanterns (warm Neon #FFB35C) on every other stall and on the covered table:
4 PointLights in the whole kit (list in WPISY.md). 1 Blender unit = 1 stud, Z up (GLB exported Y up). Each node's
origin = centre of its footprint on the ground; posts and skirts reach 1.5 below 0, so the stall sits on a slope
without a gap.

python3 build.py [A|B]              -> v01_a.glb / v01_b.glb + triangle counts per node
python3 build.py [A|B] render N     -> also renders the market scene shot N (1 eye level, 2 from above, 3 close-up)
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = os.environ.get('VERSION', 'v03')
STYLE = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('A', 'B') else os.environ.get('STYLE', 'B'))
TAG = '%s_%s' % (VERSION, STYLE.lower())
rnd = random.Random(31)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, COLOR = {}, {}, {}
parts = {}          # (node key, material name) -> [objects]
CUR = ['none']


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
    COLOR[name] = color
    return m


# ---------------------------------------------------------------- palette (docs/wyglad/STYL.md, direction C)
mat('Wood', '#3B2A1F', 'belki__Wood', 0.85)
mat('WoodD', '#2A1E16', 'belki_ciemne__Wood', 0.9)
mat('WoodM', '#4E3828', 'drewno__Wood', 0.85)
mat('WoodL', '#6A5240', 'drewno_jasne__Wood', 0.85)
mat('PlankA', '#5C4433', 'deski__WoodPlanks', 0.9)
mat('PlankB', '#7E6450', 'deski_jasne__WoodPlanks', 0.88)
mat('PlankC', '#46352A', 'deski_ciemne__WoodPlanks', 0.92)
mat('Gap', '#1C1510', 'szczeliny__Wood', 1.0)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.55, 0.3)
mat('Brass', '#C9A050', 'mosiadz__SmoothPlastic', 0.35, 0.7)
mat('Rope', '#7A6A52', 'lina__Fabric', 0.95)
mat('Canvas', '#BDB39C', 'plotno__Fabric', 0.97)
mat('CanvasD', '#8F8672', 'plotno_brudne__Fabric', 0.98)
# awning colours: saturated but dusky (dark enough that the warm lanterns stay the brightest thing)
mat('AwOchre', '#A27A36', 'daszek__Fabric', 0.95)
mat('AwOchreD', '#6E5226', 'lamowka__Fabric', 0.95)
mat('AwPlum', '#5E3A52', 'daszek__Fabric', 0.95)
mat('AwPlumD', '#40283A', 'lamowka__Fabric', 0.95)
mat('AwMadder', '#8A3A30', 'daszek__Fabric', 0.95)
mat('AwMadderD', '#5E2721', 'lamowka__Fabric', 0.95)
mat('AwTeal', '#2F5E5E', 'daszek__Fabric', 0.95)
mat('AwTealD', '#1F4041', 'lamowka__Fabric', 0.95)
mat('AwMoss', '#4F6A3A', 'daszek__Fabric', 0.95)
mat('AwMossD', '#364A27', 'lamowka__Fabric', 0.95)
mat('AwIndigo', '#2F3F66', 'daszek__Fabric', 0.95)
mat('AwIndigoD', '#212C48', 'lamowka__Fabric', 0.95)
# goods
mat('Crust', '#8A5A2E', 'chleb__SmoothPlastic', 0.8)
mat('CrustL', '#B88A4E', 'chleb_jasny__SmoothPlastic', 0.8)
mat('CrustD', '#6A3F1E', 'chleb_ciemny__SmoothPlastic', 0.85)
mat('Flour', '#D8CFB8', 'maka__Fabric', 0.95)
mat('Wicker', '#8A6E45', 'wiklina__Wood', 0.9)
mat('WickerD', '#64502F', 'wiklina_ciemna__Wood', 0.92)
mat('Sack', '#A69A7C', 'worki__Fabric', 0.97)
mat('SackD', '#857A60', 'worki_ciemne__Fabric', 0.97)
mat('Grain', '#C9B07A', 'ziarno__SmoothPlastic', 0.9)
mat('ClothA', '#2F3F66', 'sukno_granat__Fabric', 0.95)
mat('ClothB', '#8A3A30', 'sukno_czerwien__Fabric', 0.95)
mat('ClothC', '#2F5E5E', 'sukno_turkus__Fabric', 0.95)
mat('ClothD', '#A27A36', 'sukno_ochra__Fabric', 0.95)
mat('ClothE', '#D8CFB8', 'sukno_len__Fabric', 0.95)
mat('ClothF', '#5E3A52', 'sukno_sliwka__Fabric', 0.95)
mat('ClothG', '#4F6A3A', 'sukno_ziel__Fabric', 0.95)
mat('Clay', '#9A5A3C', 'glina__SmoothPlastic', 0.8)
mat('ClayD', '#7A4430', 'glina_ciemna__SmoothPlastic', 0.85)
mat('GlazeT', '#2F5E5E', 'szkliwo__SmoothPlastic', 0.35)
mat('GlazeC', '#CFC7B6', 'szkliwo_biale__SmoothPlastic', 0.4)
mat('PotIn', '#2A1D16', 'wnetrze__SmoothPlastic', 1.0)
mat('Ice', '#BFD0D8', 'lod__Ice', 0.3)
mat('Fish', '#8C969C', 'ryby__SmoothPlastic', 0.4, 0.2)
mat('FishD', '#3E4A52', 'ryby_grzbiet__SmoothPlastic', 0.5)
mat('FishB', '#C3CBD0', 'ryby_brzuch__SmoothPlastic', 0.4, 0.2)
mat('AppleR', '#B5524A', 'jablka__SmoothPlastic', 0.6)
mat('AppleG', '#7A8F45', 'jablka_ziel__SmoothPlastic', 0.6)
mat('Pear', '#D9B44A', 'gruszki__SmoothPlastic', 0.6)
mat('Cabbage', '#6F8F55', 'kapusta__SmoothPlastic', 0.8)
mat('Herb', '#557A45', 'ziola__SmoothPlastic', 0.85)
mat('HerbD', '#8A7B4E', 'ziola_suche__SmoothPlastic', 0.9)
mat('HerbS', '#7F918B', 'szalwia__SmoothPlastic', 0.85)
mat('Flower', '#D9B44A', 'kwiaty__SmoothPlastic', 0.7)
mat('Straw', '#B59E68', 'sloma__Fabric', 0.95)
mat('Slate', '#26292E', 'tablica__Slate', 0.9)
mat('Chalk', '#D8D4C8', 'kreda__SmoothPlastic', 0.9)
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('Mortar', '#4A4845', 'fugi__Slate', 0.97)
mat('Moss', '#3F6136', 'mech__Grass', 1.0)
mat('Roof', '#343B47', 'dach__Slate', 0.9)
mat('RoofStrip', '#252A33', 'dach_listwy__Slate', 0.92)
mat('Water', '#17585F', 'woda__Glass', 0.1)
mat('Glow', '#FFB35C', 'latarnia__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Core', '#FFD08A', 'ogien__Neon', 0.3, 0.0, '#FFD08A', 1.4)

# v03: half-timbered gables (daub in three dusky shades, soot under the ridge), worn counter edge, grimy skirt
mat('Daub1', '#9A8F78', 'szczyt__Plaster', 0.95)
mat('Daub2', '#887E69', 'szczyt_ciemny__Plaster', 0.95)
mat('Daub3', '#A59B85', 'szczyt_jasny__Plaster', 0.95)
mat('SootL', '#5C5446', 'sadza_jasna__Plaster', 1.0)
mat('Soot', '#352F28', 'sadza__Plaster', 1.0)
mat('WoodWorn', '#8E7660', 'blat_przetarty__Wood', 0.8)
mat('Grime', '#30261D', 'deski_brudne__WoodPlanks', 0.95)


def mix_hex(a, b, t):
    a, b = a.lstrip('#'), b.lstrip('#')
    return '#' + ''.join('%02X' % round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))


# patches (faded, sun-bleached cloth) and run-off stains (dirt toward the hem) for every awning colour
for _n in ('AwOchre', 'AwPlum', 'AwMadder', 'AwTeal', 'AwMoss', 'AwIndigo'):
    mat(_n + 'P', mix_hex(COLOR[_n], '#D8CFB8', 0.28), 'lata__Fabric', 0.97)
    mat(_n + 'S', mix_hex(COLOR[_n], '#1E1812', 0.42), 'zacieki__Fabric', 0.98)

AWN = {'bread': ('AwOchre', 'AwOchreD'), 'cloth': ('AwPlum', 'AwPlumD'), 'pottery': ('AwMadder', 'AwMadderD'),
       'fish': ('AwTeal', 'AwTealD'), 'herbs': ('AwMoss', 'AwMossD'), 'general': ('AwIndigo', 'AwIndigoD')}


# ---------------------------------------------------------------- primitives
def link(bm, m, name='p'):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts.setdefault((CUR[0], m), []).append(o)
    ALL.append(o)
    return o


ALL = []


def scale_since(mark, c, s):
    """Uniformly scale every object made since len(ALL) == mark about point c."""
    M = Matrix.Translation(c) @ Matrix.Scale(s, 4) @ Matrix.Translation(-Vector(c))
    for o in ALL[mark:]:
        o.matrix_world = M @ o.matrix_world


def faces1(tris, m, up):
    """Single-sided triangles/quads (lists of points), each turned to face direction `up`."""
    bm = bmesh.new()
    for pts in tris:
        vs = [bm.verts.new(p) for p in pts]
        f = bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(Vector(up)) < 0:
            f.normal_flip()
    return link(bm, m)


def panel2(pts_yz, x, m, th=0.06):
    """Flat two-sided panel in the y/z plane at x (front and back face, no edges)."""
    bm = bmesh.new()
    a = bm.faces.new([bm.verts.new((x - th / 2, y, z)) for y, z in pts_yz])
    b = bm.faces.new([bm.verts.new((x + th / 2, y, z)) for y, z in pts_yz])
    a.normal_update()
    b.normal_update()
    if a.normal.x > 0:
        a.normal_flip()
    if b.normal.x < 0:
        b.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return link(bm, m)


def xform(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*scale, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)


def cbox(size, c, m, rot=(0, 0, 0), bevel=0.0, drop=()):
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


def ico(r, loc, m, sub=0, scale=(1, 1, 1), rot=None, jitter=0.0, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if jitter:
        rr = random.Random(seed)
        for v in bm.verts:
            v.co *= 1.0 + rr.uniform(-jitter, jitter)
    xform(bm, loc, rot if rot is not None else (0, 0, rnd.random() * 6), scale)
    return link(bm, m)


def torus(R, r, loc, m, seg=10, ring=3, rot=(0, 0, 0)):
    bm = bmesh.new()
    vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring + math.pi / 2
            d = R + r * math.cos(b)
            row.append(bm.verts.new((d * math.cos(a), d * math.sin(a), r * math.sin(b))))
        vs.append(row)
    for i in range(seg):
        for j in range(ring):
            bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % ring], vs[i][(j + 1) % ring]))
    xform(bm, loc, rot)
    return link(bm, m)


def prism(pts2d, depth, loc, m, rot=(0, 0, 0)):
    """2D polygon in (x, z) extruded by depth along Y (centred)."""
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


def lathe(prof, loc, m, segs=7, rot=(0, 0, 0), inner=None, scale=(1, 1, 1)):
    """Revolves (r, z) points around Z; bottom closed; open top filled with a dark disc (material `inner`)."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r < 0.001:
            v = bm.verts.new((0, 0, z))
            rings.append([v] * segs)
            continue
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z))
                      for k in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((a[k], a[j], b[j]) if b[j] is b[k] else (a[k], a[j], b[j], b[k]))
    if prof[0][0] > 0.01:
        bm.faces.new(rings[0][::-1])
    if inner is None and prof[-1][0] > 0.01:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    xform(bm, loc, rot, scale)
    o = link(bm, m)
    if inner:
        r, z = prof[-1]
        bm2 = bmesh.new()
        ring2 = [bm2.verts.new((r * 0.88 * scale[0] * math.cos(2 * math.pi * k / segs),
                                r * 0.88 * scale[0] * math.sin(2 * math.pi * k / segs), 0)) for k in range(segs)]
        bm2.faces.new(ring2)
        disc = link(bm2, inner)
        disc.matrix_world = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
                             @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Translation((0, 0, (z - 0.12) * scale[2])))
    return o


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


def post(x, y, z0, z1, w, m='Wood', seed=0, lean=0.012):
    """Square post, slightly out of plumb (old wood), chamfered."""
    r = random.Random(seed)
    dx, dy = r.uniform(-lean, lean) * (z1 - z0), r.uniform(-lean, lean) * (z1 - z0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(w, w, z1 - z0), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.1],
                    offset=w * 0.14, segments=1, affect='EDGES', profile=0.5)
    for v in bm.verts:
        t = (v.co.z + (z1 - z0) / 2) / (z1 - z0)
        v.co.x += dx * t
        v.co.y += dy * t
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    xform(bm, (x, y, (z0 + z1) / 2))
    link(bm, m)
    return (x + dx, y + dy)


def thick_sheet(P, nu, nv, m, th=0.08):
    """Two-sided canvas: grid P(u, v) (u, v in 0..1) with thickness th along -Z; closed so both sides show."""
    bm = bmesh.new()
    top = [[bm.verts.new(P(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    bot = [[bm.verts.new(Vector(P(i / nu, j / nv)) - Vector((0, 0, th))) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            bm.faces.new((bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j], bot[i][j]))
    ring = ([(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)]
            + [(0, j) for j in range(nv, 0, -1)])
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
        bm.faces.new((top[a][b], bot[a][b], bot[c][d], top[c][d]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def vert_sheet(P, nu, nv, m, th=0.06):
    """Two-sided hanging sheet: P(u, v) offset by th along Y."""
    bm = bmesh.new()
    a = [[bm.verts.new(P(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    b = [[bm.verts.new(Vector(P(i / nu, j / nv)) + Vector((0, th, 0))) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((a[i][j], a[i + 1][j], a[i + 1][j + 1], a[i][j + 1]))
            bm.faces.new((b[i][j + 1], b[i + 1][j + 1], b[i + 1][j], b[i][j]))
    ring = ([(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)]
            + [(0, j) for j in range(nv, 0, -1)])
    for (p, q), (r, s) in zip(ring, ring[1:] + ring[:1]):
        bm.faces.new((a[p][q], b[p][q], b[r][s], a[r][s]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def tuft(c, s, m, seed, scale=(1.0, 0.8, 0.45)):
    r = random.Random(seed)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vs[i], vs[j], vs[4]))
        bm.faces.new((vs[j], vs[i], vs[5]))
    xform(bm, c, (0, 0, r.uniform(0, 3.14)), (s * scale[0], s * scale[1], s * scale[2]))
    return link(bm, m)


def stalk(p0, p1, r, m):
    d = Vector(p1) - Vector(p0)
    bm = bmesh.new()
    a = [bm.verts.new((math.cos(k * 2.094) * r, math.sin(k * 2.094) * r, 0)) for k in range(3)]
    b = [bm.verts.new((math.cos(k * 2.094) * r * 0.5, math.sin(k * 2.094) * r * 0.5, d.length)) for k in range(3)]
    for k in range(3):
        j = (k + 1) % 3
        bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(),
                        verts=bm.verts)
    return link(bm, m)


# ---------------------------------------------------------------- goods
def loaf_round(x, y, z, s=1.0, m='Crust'):
    cyl(0.48 * s, 0.22 * s, (x, y, z), m, segs=7, r2=0.42 * s, bottom=False)
    cyl(0.42 * s, 0.16 * s, (x, y, z + 0.22 * s), m, segs=7, r2=0.22 * s, bottom=False)
    cbox((0.5 * s, 0.07 * s, 0.05), (x, y, z + 0.36 * s), 'CrustL', rot=(0, 0, rnd.uniform(0, 3)), drop=('-z',))


def loaf_hero(x, y, z, s=1.0, top='Crust', seed=0):
    """Counter loaf seen up close: 11 segments, a chamfered dark foot band and a lighter domed top (two crust
    tones), three scored cuts that open pale crumb with darker lips."""
    r = random.Random(seed)
    lathe([(0.44 * s, 0), (0.52 * s, 0.1 * s), (0.5 * s, 0.22 * s)], (x, y, z), 'CrustD', segs=11)
    lathe([(0.5 * s, 0.22 * s), (0.4 * s, 0.37 * s), (0.2 * s, 0.46 * s), (0.0, 0.48 * s)],
          (x, y, z), top, segs=11)
    yaw = r.uniform(0, 3.14)
    c, sn = math.cos(yaw), math.sin(yaw)
    for k in (-1, 0, 1):
        d = 0.19 * k * s
        h = 0.47 * s - 0.6 * abs(d) - 0.01
        L = (0.62 - 0.2 * abs(k)) * s
        cbox((L, 0.08 * s, 0.05), (x - sn * d, y + c * d, z + h), 'Flour', rot=(0.0, 0.0, yaw), drop=('-z',))


def loaf_back(x, y, z, s=1.0, m='Crust'):
    """Cheap loaf for the back shelves: one tapered cylinder."""
    cyl(0.46 * s, 0.36 * s, (x, y, z), m, segs=7, r2=0.26 * s, bottom=False)


def loaf_long(x, y, z, yaw, s=1.0, m='Crust'):
    cbox((1.25 * s, 0.42 * s, 0.32 * s), (x, y, z + 0.16 * s), m, rot=(0, 0, yaw), drop=('-z',))
    for k in (-1, 0, 1):
        ox, oy = math.cos(yaw) * 0.35 * k * s, math.sin(yaw) * 0.35 * k * s
        cbox((0.08, 0.3 * s, 0.04), (x + ox, y + oy, z + 0.33 * s), 'CrustL', rot=(0, 0, yaw + 0.5), drop=('-z',))


def basket(x, y, z, r=0.8, h=0.6, fill=None, seed=0, fill_n=7, handle=False):
    """Wicker basket: tapered open body, darker weave band, rim; fill = material of a heaped dome + fruit on top."""
    rr = random.Random(seed)
    cyl(r * 0.82, h, (x, y, z), 'Wicker', segs=8, r2=r, caps=False)
    cyl(r * 0.82, 0.02, (x, y, z), 'WickerD', segs=8)
    cyl(r * 0.92, h * 0.25, (x, y, z + h * 0.45), 'WickerD', segs=8, r2=r * 0.95, caps=False)
    cyl(r + 0.05, 0.1, (x, y, z + h - 0.06), 'WickerD', segs=8, caps=False)
    if handle:
        bm = bmesh.new()
        pts = [(math.cos(math.pi * k / 6) * r * 0.95, 0, z + h + math.sin(math.pi * k / 6) * r * 0.9) for k in range(7)]
        for p, q in zip(pts, pts[1:]):
            seg_between((x + p[0], y, p[2]), (x + q[0], y, q[2]), 0.05, 'WickerD', segs=4)
        bm.free()
    if fill:
        top = z + h
        cyl(r * 0.92, 0.12, (x, y, top - 0.12), fill, segs=8, r2=r * 0.55, bottom=False)
        dome_m = fill
        for k in range(fill_n):
            a = k * 2.4 + rr.uniform(-0.3, 0.3)
            d = r * (0.25 + 0.5 * ((k * 0.37) % 1.0)) if k else 0.0
            item = fill if rr.random() > 0.25 else {'AppleR': 'AppleG', 'AppleG': 'AppleR'}.get(fill, fill)
            if fill in ('Crust', 'CrustL'):
                cyl(0.2, 0.14, (x + math.cos(a) * d, y + math.sin(a) * d, top), item, segs=6, r2=0.12, bottom=False)
            else:
                ico(0.19, (x + math.cos(a) * d, y + math.sin(a) * d, top + 0.12 - d * 0.1), item, sub=0, seed=seed + k)
        return dome_m


def sack(x, y, z, s=1.0, open_=False, seed=0, m='Sack'):
    ico(0.6 * s, (x, y, z + 0.55 * s), m, sub=1, scale=(1.0, 0.85, 1.0), jitter=0.12, seed=seed)
    if open_:
        cyl(0.42 * s, 0.35 * s, (x, y, z + 0.95 * s), m, segs=7, r2=0.5 * s, caps=False)
        cyl(0.46 * s, 0.05, (x, y, z + 1.18 * s), 'Grain', segs=7, r2=0.3 * s)
        torus(0.5 * s, 0.06, (x, y, z + 1.3 * s), 'SackD', seg=7, ring=3)
    else:
        cyl(0.18 * s, 0.25 * s, (x, y, z + 1.05 * s), m, segs=5, r2=0.12 * s)
        torus(0.15 * s, 0.05, (x, y, z + 1.15 * s), 'Rope', seg=6, ring=3)
        cyl(0.12 * s, 0.25 * s, (x, y, z + 1.2 * s), m, segs=5, r2=0.28 * s)


def crate(x, y, z, w, d, h, yaw=0.0, seed=0, lid=True):
    """Crate: dark core, proud slats on four sides, corner battens, lid planks."""
    r = random.Random(seed)
    c, s = math.cos(yaw), math.sin(yaw)

    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    cx, cy = P(0, 0)
    cbox((w - 0.08, d - 0.08, h - 0.04), (cx, cy, z + h / 2), 'PlankC', rot=(0, 0, yaw), drop=('-z',))
    n = max(2, round(h / 0.5))
    for k in range(n):
        zz = z + (k + 0.5) * h / n
        m = ('PlankA', 'PlankB', 'PlankA')[r.randrange(3)]
        for (u, v, L, ang) in ((0, -d / 2, w, 0), (0, d / 2, w, 0), (-w / 2, 0, d, math.pi / 2), (w / 2, 0, d, math.pi / 2)):
            px, py = P(u, v)
            cbox((L - 0.12, 0.08, h / n - 0.08), (px, py, zz), m, rot=(0, 0, yaw + ang), drop=('-z', '+z'))
    for u in (-w / 2 + 0.08, w / 2 - 0.08):
        for v in (-d / 2 + 0.08, d / 2 - 0.08):
            px, py = P(u, v)
            cbox((0.2, 0.2, h), (px, py, z + h / 2), 'Wood', rot=(0, 0, yaw), drop=('-z',))
    if lid:
        for k in range(3):
            v = -d / 2 + (k + 0.5) * d / 3
            px, py = P(0, v)
            cbox((w, d / 3 - 0.06, 0.1), (px, py, z + h + 0.05), ('PlankB', 'PlankA')[k % 2], rot=(0, 0, yaw),
                 drop=('-z',))


def barrel(x, y, z, s=1.0, lying=False, yaw=0.0, lid=True):
    H, R = 2.6 * s, 0.95 * s
    prof = [(R * 0.82, 0), (R * 0.95, H * 0.2), (R, H * 0.5), (R * 0.95, H * 0.8), (R * 0.82, H)]
    rot = (0, math.pi / 2, yaw) if lying else (0, 0, yaw)
    loc = (x, y, z + (R if lying else 0))
    if lying:
        loc = (x - math.cos(yaw) * H / 2, y - math.sin(yaw) * H / 2, z + R)
    lathe(prof, loc, 'WoodM', segs=10, rot=rot)
    for t, rr in ((0.1, 0.89), (0.3, 0.98), (0.7, 0.98), (0.9, 0.89)):
        hz = H * t
        o = cyl(R * rr + 0.03, 0.14 * s, (0, 0, 0), 'Metal', segs=10, caps=False)
        o.matrix_world = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
                          @ Matrix.Translation((0, 0, hz - 0.07 * s)))
    if lid and not lying:
        cyl(R * 0.8, 0.06, (x, y, z + H - 0.08), 'PlankA', segs=10)
    return z + H


def jug(x, y, z, s=1.0, m='Clay', kind=0, segs=7, handle=True):
    if kind == 0:     # pitcher
        prof = [(0.3, 0), (0.45, 0.35), (0.42, 0.7), (0.24, 0.95), (0.26, 1.15), (0.3, 1.25)]
    elif kind == 1:   # big storage jar
        prof = [(0.4, 0), (0.7, 0.5), (0.72, 0.9), (0.5, 1.4), (0.38, 1.55), (0.42, 1.65)]
    else:             # small pot
        prof = [(0.25, 0), (0.4, 0.2), (0.38, 0.45), (0.32, 0.55), (0.36, 0.62)]
    p = [(r * s, zz * s) for r, zz in prof]
    lathe(p, (x, y, z), m, segs=segs, inner='PotIn')
    if kind == 0 and handle:     # handle
        a = rnd.uniform(0, 6.28)
        pts = [(0.42, 0.75), (0.62, 0.8), (0.6, 0.45), (0.42, 0.4)]
        for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
            seg_between((x + math.cos(a) * r0 * s, y + math.sin(a) * r0 * s, z + z0 * s),
                        (x + math.cos(a) * r1 * s, y + math.sin(a) * r1 * s, z + z1 * s), 0.06 * s, m, segs=4)


def bowl(x, y, z, r=0.5, m='Clay', segs=8):
    lathe([(r * 0.45, 0), (r * 0.85, r * 0.25), (r, r * 0.5)], (x, y, z), m, segs=segs, inner='PotIn')


def plate_stack(x, y, z, r=0.5, n=5, m='GlazeC'):
    for k in range(n):
        cyl(r, 0.07, (x + rnd.uniform(-0.03, 0.03), y, z + k * 0.08), m if k % 2 == 0 else 'Clay', segs=8, r2=r * 0.8,
            bottom=False)


def fish(x, y, z, L=1.3, rot=(0, 0, 0), m='Fish', detail=2):
    """Whole fish (side profile in x/z, thin in y): silver body, dark back fin, belly; tail fin. No blood."""
    h = L * 0.26
    body = [(-L / 2, 0), (-L / 2 + L * 0.12, h * 0.45), (L * 0.05, h * 0.55), (L * 0.32, h * 0.3), (L * 0.38, 0.0),
            (L * 0.32, -h * 0.2), (L * 0.05, -h * 0.45), (-L / 2 + L * 0.12, -h * 0.3)]
    tail = [(L * 0.36, 0), (L / 2 + 0.05, h * 0.55), (L / 2 - 0.04, 0), (L / 2 + 0.05, -h * 0.5)]
    fin = [(-L * 0.1, h * 0.5), (L * 0.15, h * 0.48), (L * 0.05, h * 0.78)]
    M = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X'))
    for pts, mm, dep in ((body, m, L * 0.14), (tail, 'FishD', 0.04), (fin, 'FishD', 0.04))[:3 if detail else 2]:
        o = prism(pts, dep, (0, 0, 0), mm)
        o.matrix_world = M
    if not detail:
        return
    o = prism([(-L * 0.3, -h * 0.05), (L * 0.25, -h * 0.05), (L * 0.05, -h * 0.4), (-L * 0.3, -h * 0.25)],
              L * 0.15, (0, 0, 0), 'FishB')
    o.matrix_world = M
    if detail < 2:
        return
    o = prism([(-L * 0.36, h * 0.15), (-L * 0.3, h * 0.2), (-L * 0.3, h * 0.1)], L * 0.16, (0, 0, 0), 'FishD')
    o.matrix_world = M


def bolt(x, y, z, L, r, m, yaw=0.0, tail=0.0):
    """Bolt of cloth lying along `yaw`: a cylinder with a lighter core board end; optional hanging unrolled tail."""
    c, s = math.cos(yaw), math.sin(yaw)
    cyl(r, L, (x - c * L / 2, y - s * L / 2, z + r), m, segs=8, rot=(0, math.pi / 2, yaw))
    for e in (-1, 1):
        cyl(r * 0.3, 0.06, (x + c * (L / 2 + 0.01) * e - (c * 0.03 if e > 0 else 0), y + s * (L / 2) * e, z + r),
            'WoodL', segs=5, rot=(0, math.pi / 2, yaw))
    if tail > 0:
        vert_sheet(lambda u, v: (x - s * (r + 0.02) + c * (u - 0.5) * L * 0.92, y + c * 0.0 - s * 0.0 - (r + 0.02),
                                 z + r - v * tail - 0.15 * math.sin(math.pi * u) * v), 3, 2, m, th=0.05)


def drape(x0, x1, y, ztop, H, m, folds=6, seed=0):
    """Pleated cloth hanging from a rail: zig-zag across x, flaring and swaying lower down."""
    r = random.Random(seed)
    n = folds * 2
    sway = r.uniform(-0.15, 0.15)

    def P(u, v):
        k = round(u * n)
        dy = (0.14 if k % 2 else -0.14) * (1 + v * 0.8)
        x = x0 + (x1 - x0) * u + (u - 0.5) * v * 0.4 + sway * v
        return (x, y + dy, ztop - H * v - (0.25 * v if 0.3 < u < 0.7 else 0))
    vert_sheet(P, n, 2, m, th=0.05)


def herb_bunch(x, y, ztop, seed, L=1.2):
    r = random.Random(seed)
    m = ('Herb', 'HerbD', 'HerbS', 'HerbD')[r.randrange(4)]
    zt = ztop - r.uniform(0.15, 0.4)
    cbox((0.05, 0.05, ztop - zt + 0.1), (x, y, (ztop + zt) / 2), 'Rope', drop=('+z', '-z'))
    cbox((0.26, 0.26, 0.18), (x, y, zt - 0.05), 'WoodD', rot=(0, 0, r.uniform(0, 1.5)), drop=('+z', '-z'))
    n = r.randint(4, 6)
    for k in range(n):
        a = k * 2 * math.pi / n + r.uniform(-0.3, 0.3)
        spread = r.uniform(0.2, 0.42)
        stalk((x + math.cos(a) * 0.05, y + math.sin(a) * 0.05, zt + 0.12),
              (x + math.cos(a) * spread, y + math.sin(a) * spread, zt - L * r.uniform(0.8, 1.05)), r.uniform(0.07, 0.1), m)
        if k % 2 == 0 and m == 'Herb':
            tuft((x + math.cos(a) * spread, y + math.sin(a) * spread, zt - L * 0.9), 0.12, 'Flower', seed + k)


def wreath(x, y, z, R=0.5, seed=0, yaw=0.0, size=0.2):
    """Herb wreath hanging in the x/z plane (rotated by yaw): green ring with tufts, a few yellow flowers, a tie."""
    r = random.Random(seed)
    torus(R, 0.12 * size / 0.2, (x, y, z), 'Herb', seg=9, ring=3, rot=(math.pi / 2, 0, yaw))
    c, s = math.cos(yaw), math.sin(yaw)
    for k in range(6):
        a = k * math.pi / 3 + r.uniform(-0.2, 0.2)
        px, pz = math.cos(a) * R, math.sin(a) * R
        tuft((x + c * px, y + s * px, z + pz), size, ('HerbS', 'Herb', 'HerbD')[k % 3], seed + k, scale=(1.0, 0.7, 0.8))
        if k % 2:
            tuft((x + c * px - s * 0.1, y + s * px + c * -0.1, z + pz), size * 0.5, 'Flower', seed + 20 + k)
    cbox((0.05, 0.05, 0.6), (x, y, z + R + 0.3), 'Rope')


def lantern(x, y, ztop, drop_=0.9, s=1.0, lights=None):
    """Hanging iron lantern: chain, pyramid cap, 4 corner bars, warm glass, flame core, base, finial ring."""
    cbox((0.05, 0.05, drop_), (x, y, ztop - drop_ / 2), 'Metal', drop=('+z', '-z'))
    cbox((0.2, 0.05, 0.2), (x, y, ztop - drop_), 'Metal')
    z = ztop - drop_ - 1.05 * s
    cyl(0.42 * s, 0.32 * s, (x, y, z + 0.92 * s), 'Metal', segs=4, r2=0.06 * s, rot=(0, 0, math.pi / 4))
    cbox((0.62 * s, 0.62 * s, 0.08 * s), (x, y, z + 0.9 * s), 'Metal', drop=('+z',))
    cbox((0.44 * s, 0.44 * s, 0.72 * s), (x, y, z + 0.5 * s), 'Glow', drop=('+z', '-z'))
    cyl(0.07 * s, 0.22 * s, (x, y, z + 0.2 * s), 'Core', segs=4, r2=0.0)
    for dx in (-0.24, 0.24):
        for dy in (-0.24, 0.24):
            cbox((0.06 * s, 0.06 * s, 0.78 * s), (x + dx * s, y + dy * s, z + 0.52 * s), 'Metal', drop=('+z', '-z'))
    cbox((0.58 * s, 0.58 * s, 0.12 * s), (x, y, z + 0.1 * s), 'Metal')
    cyl(0.12 * s, 0.12 * s, (x, y, z - 0.02), 'Metal', segs=4, r2=0.0, rot=(math.pi, 0, math.pi / 4))
    if lights is not None:
        lights.append((x, y, z + 0.5 * s))


# ---------------------------------------------------------------- stall frame
W2, D2 = 5.0, 2.5          # half footprint
PX, PY = 4.72, 2.22        # post centres
CT = 3.15                  # counter top
SINK = -1.5


def counter(key, seed):
    """Front counter: planked front in three shades over dark gaps, chamfered top board, dark skirt, side counters."""
    r = random.Random(seed)
    y0, y1 = -2.45, -1.05
    bb(-4.45, 4.45, y0 + 0.05, y1, -1.0, CT - 0.25, 'Gap', drop=('-z',))
    x = -4.45
    while x < 4.4:
        w = min(r.uniform(0.75, 1.05), 4.45 - x)
        m = ('PlankA', 'PlankB', 'PlankC', 'PlankA')[r.randrange(4)]
        zg = r.uniform(0.55, 1.15)                       # v03: splashed, grimy lower end of every plank
        bb(x + 0.04, x + w - 0.04, y0 - 0.02, y0 + 0.1, -0.6 + r.uniform(-0.1, 0.1), zg, 'Grime', drop=('-z', '+y'))
        bb(x + 0.04, x + w - 0.04, y0 - 0.02, y0 + 0.1, zg, CT - 0.3, m, drop=('-z', '+y', '-z'))
        x += w
    bb(-4.5, 4.5, y0 - 0.1, y0 + 0.08, 0.1, 0.5, 'Wood', drop=('+y',))            # bottom rail
    bb(-4.5, 4.5, y0 - 0.1, y0 + 0.08, CT - 0.75, CT - 0.35, 'Wood', drop=('+y',))  # top rail
    cbox((9.9, 1.9, 0.22), (0, (y0 + y1) / 2 - 0.12, CT - 0.11), 'WoodL', bevel=0.06)
    # v03: the customer edge of the counter top is rubbed pale by hands and coins
    yc = (y0 + y1) / 2 - 0.12 - 0.95
    bb(-4.85, 4.85, yc - 0.03, yc + 0.2, CT - 0.18, CT + 0.012, 'WoodWorn', drop=('+y',))
    for k in range(3):
        xw = r.uniform(-3.5, 3.5)
        bb(xw - 0.5, xw + 0.5, yc + 0.2, yc + 0.55, CT - 0.02, CT + 0.008, 'WoodWorn', drop=('-z',))
    # side counters (lower, along the posts)
    for sx in (-1, 1):
        bb(sx * 4.45 - 0.35, sx * 4.45 + 0.35, y1, 1.6, -1.0, CT - 0.6, 'PlankC', drop=('-z',))
        cbox((0.9, 2.8, 0.18), (sx * 4.45, 0.3, CT - 0.55), 'WoodM', bevel=0.05)


def frame_A(key, seed):
    """Four posts (front 7.8, back 9.6), plates, knee braces, rafters, a striped awning sloping to the front with
    a scalloped valance, and a sign board standing on the front beam."""
    awn, hem = AWN[key]
    r = random.Random(seed)
    ZF, ZB = 7.8, 9.6
    tops = {}
    for i, (x, y) in enumerate(((-PX, -PY), (PX, -PY), (-PX, PY), (PX, PY))):
        tops[(x, y)] = post(x, y, SINK, ZF if y < 0 else ZB, 0.55, seed=seed + i)
    # plates
    beam3((-W2 - 0.4, -PY, ZF - 0.25), (W2 + 0.4, -PY, ZF - 0.25), 0.5, 0.5, 'Wood')
    beam3((-W2 - 0.4, PY, ZB - 0.25), (W2 + 0.4, PY, ZB - 0.25), 0.5, 0.5, 'Wood')
    for sx in (-PX, PX):
        beam3((sx, -PY - 0.3, ZF - 0.05), (sx, PY + 0.3, ZB - 0.05), 0.42, 0.4, 'WoodD')
        beam3((sx, -PY, 1.0), (sx, PY, 1.0), 0.3, 0.3, 'WoodD')
    # knee braces
    for (x, y), z in (((-PX, -PY), ZF), ((PX, -PY), ZF), ((-PX, PY), ZB), ((PX, PY), ZB)):
        sx = 1 if x < 0 else -1
        beam3((x + sx * 0.2, y, z - 1.7), (x + sx * 1.5, y, z - 0.45), 0.28, 0.3, 'Wood')
    # rafters from the back plate over the front plate to the overhang
    yb, yf = PY + 0.4, -PY - 1.4

    def az(y):            # awning height at y (straight line back->front, then the overhang droops)
        t = (yb - y) / (yb - yf)
        return ZB + 0.25 + (ZF + 0.25 - 0.55 - (ZB + 0.25)) * t - 0.25 * math.sin(math.pi * t)
    for k in range(5):
        x = -W2 + k * 2.5
        beam3((x, yb, az(yb) - 0.12), (x, yf, az(yf) - 0.12), 0.14, 0.14, 'WoodL')
    # striped canvas: 10 stripes, sag between rafters
    nst = 10
    for k in range(nst):
        u0, u1 = k / nst, (k + 1) / nst
        m = awn if k % 2 == 0 else 'Canvas'

        def P(u, v, u0=u0, u1=u1):
            x = -W2 - 0.15 + (2 * W2 + 0.3) * (u0 + (u1 - u0) * u)
            y = yb - (yb - yf) * v
            bay = ((x + W2) / 2.5) % 1.0
            return (x, y, az(y) - 0.16 * math.sin(math.pi * bay) * (0.4 + 0.6 * math.sin(math.pi * v)))
        thick_sheet(P, 2, 3, m, th=0.07)
    # scalloped valance on the front and short side valances
    zv = az(yf) - 0.05
    for k in range(nst):
        x0 = -W2 - 0.15 + (2 * W2 + 0.3) * k / nst
        x1 = x0 + (2 * W2 + 0.3) / nst
        pts = [(x0, 0.08), (x1, 0.08)] + [((x0 + x1) / 2 + math.cos(math.pi * j / 5) * (x1 - x0) / 2,
                                           -0.75 * math.sin(math.pi * j / 5) - 0.12) for j in range(1, 5)]
        prism(pts, 0.06, (0, yf - 0.02, zv), hem if k % 2 == 0 else awn, rot=(0.1, 0, 0))
    for sx in (-1, 1):
        L = yb - yf
        nn = 5
        for k in range(nn):
            ya = yf + L * k / nn
            yb_ = ya + L / nn
            za, zb = az(ya) - 0.05, az(yb_) - 0.05
            o = prism([(0, 0.06), (L / nn, 0.06 + (zb - za)), (L / nn * 0.5, -0.55 + (zb - za) / 2)], 0.06,
                      (0, 0, 0), hem)
            o.matrix_world = Matrix.Translation((sx * (W2 + 0.15), ya, za)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    # sign board standing on the front plate above the valance
    for sx in (-1.2, 1.2):
        bb(sx - 0.1, sx + 0.1, -PY - 0.05, -PY + 0.15, ZF, ZF + 1.0, 'WoodD')
    cbox((3.6, 0.16, 1.25), (0, -PY - 0.12, ZF + 1.15), 'PlankB', bevel=0.05)
    cbox((3.85, 0.1, 0.16), (0, -PY - 0.12, ZF + 1.82), 'Wood')
    cbox((3.85, 0.1, 0.16), (0, -PY - 0.12, ZF + 0.5), 'Wood')
    return (0, -PY - 0.3, ZF + 1.15), (-PX + 0.0, -PY - 0.5, ZF - 0.5), az


def frame_B(key, seed):
    """Timber frame with tie beams, half-timbered gables (king post + two braces, daub in three shades, soot under the
    ridge), ridge beam with carved ends, a steep two-slope canvas roof sagging between the rafters, patched and
    stained toward the dagged hems, a pennant mast, a front flap on two poles carrying the big goods emblem, and an
    iron bracket sign sticking out sideways."""
    awn, hem = AWN[key]
    r = random.Random(seed)
    ZE, ZR = 7.2, 11.6
    for i, (x, y) in enumerate(((-PX, -PY), (PX, -PY), (-PX, PY), (PX, PY))):
        post(x, y, SINK, ZE, 0.55, seed=seed + i)
    for y in (-PY, PY):
        beam3((-W2 - 0.3, y, ZE - 0.25), (W2 + 0.3, y, ZE - 0.25), 0.5, 0.5, 'Wood')
    for sx in (-PX, PX):
        beam3((sx, -PY - 0.5, ZE + 0.2), (sx, PY + 0.5, ZE + 0.2), 0.5, 0.45, 'WoodD')       # tie beam
        beam3((sx, -PY, 1.0), (sx, PY, 1.0), 0.3, 0.3, 'WoodD')
    for (x, y) in ((-PX, -PY), (PX, -PY), (-PX, PY), (PX, PY)):
        sx = 1 if x < 0 else -1
        beam3((x + sx * 0.2, y, ZE - 1.8), (x + sx * 1.4, y, ZE - 0.45), 0.28, 0.3, 'Wood')
    # ridge beam with carved ends (a curled hook silhouette)
    beam3((-W2 - 0.6, 0, ZR), (W2 + 0.6, 0, ZR), 0.42, 0.5, 'Wood')
    for sx in (-1, 1):
        pts = [(0, -0.25), (0.5, -0.25), (0.95, 0.05), (1.0, 0.55), (0.75, 0.85), (0.55, 0.6), (0.7, 0.35),
               (0.45, 0.15), (0, 0.25)]
        prism([(sx * px, pz) for px, pz in pts], 0.3, (sx * (W2 + 0.55), 0, ZR), 'WoodD')
    ye = 3.3                       # eave line |y|
    ze = ZE - 0.35

    def rz(y):
        t = abs(y) / ye
        return ZR + 0.3 - (ZR + 0.3 - ze) * t
    for k in range(5):
        x = -W2 + k * 2.5
        for sy in (-1, 1):
            beam3((x, 0, ZR + 0.1), (x, sy * ye, ze - 0.1), 0.14, 0.14, 'WoodL', drop=('+z',))
    # canvas slopes: grid lines on every rafter and mid-bay, sag 0.34 in the middle of each bay
    XS = [-W2 - 0.3, -W2, -3.75, -2.5, -1.25, 0.0, 1.25, 2.5, 3.75, W2, W2 + 0.3]
    SAG = 0.34

    def roof(x, v, sy, lift=0.0):
        y = sy * ye * v
        bay = ((x + W2) / 2.5) % 1.0
        return (x, y, rz(y) - SAG * math.sin(math.pi * bay) * math.sin(math.pi * min(v, 1.0)) - 0.05 + lift)
    for sy in (-1, 1):
        thick_sheet(lambda u, v, sy=sy: roof(XS[round(u * 10)], v, sy), 10, 4, awn, th=0.07)
        # hem band + dagged edge along the eave
        thick_sheet(lambda u, v, sy=sy: (-W2 - 0.3 + (2 * W2 + 0.6) * u, sy * (ye + 0.02 - 0.5 * (1 - v)),
                                          rz(sy * (ye - 0.5 * (1 - v))) + 0.02), 1, 1, hem, th=0.09)
        n = 14
        for k in range(n):
            x0 = -W2 - 0.3 + (2 * W2 + 0.6) * k / n
            x1 = x0 + (2 * W2 + 0.6) / n
            o = prism([(x0, 0.05), (x1, 0.05), ((x0 + x1) / 2, -0.7)], 0.05, (0, 0, 0), hem if k % 2 else awn)
            o.matrix_world = (Matrix.Translation((0, sy * (ye + 0.02), ze - 0.02))
                              @ Matrix.Rotation(sy * -0.12, 4, 'X'))
        # run-off stains rising from the hem band (thin dark tongues, ragged lengths)
        tris = []
        x = -W2 + r.uniform(0.0, 0.5)
        while x < W2 - 0.3:
            w = r.uniform(0.25, 0.6)
            top = r.uniform(0.45, 0.68)
            xm = x + w * r.uniform(0.3, 0.7)
            tris.append([roof(x, 0.86, sy, 0.05), roof(x + w, 0.86, sy, 0.05), roof(xm, top, sy, 0.05)])
            x += w + r.uniform(0.15, 0.9)
        faces1(tris, awn + 'S', (0, sy * 0.6, 1))
    # patches: one on the street slope, one on the back slope (faded cloth, darker stitched border)
    for sy, (u0, v0) in ((-1, (r.uniform(-3.5, 1.5), r.uniform(0.3, 0.45))), (1, (r.uniform(-3.0, 2.0), 0.35))):
        w, h = r.uniform(1.0, 1.4), r.uniform(0.22, 0.3)
        quads = []
        for i in range(2):
            for j in range(2):
                xa, xb = u0 + w * i / 2, u0 + w * (i + 1) / 2
                va, vb = v0 + h * j / 2, v0 + h * (j + 1) / 2
                quads.append([roof(xa, va, sy, 0.035), roof(xb, va, sy, 0.035), roof(xb, vb, sy, 0.035),
                              roof(xa, vb, sy, 0.035)])
        faces1(quads, awn + 'P', (0, sy * 0.6, 1))
        faces1([[(p[0], p[1], p[2] - 0.14) for p in q] for q in quads], awn + 'P', (0, 0, -1))
    # half-timbered gables: daub panels between the tie beam, the king post and two braces; soot under the ridge
    zb, zt, hw = ZE + 0.42, ZR - 0.05, 2.65            # daub triangle: base z (tie beam top), apex z, half-width

    def rake(y):                                       # height of the daub's top edge at |y|
        return zt - (zt - zb) * abs(y) / hw
    ys, zs = 1.85, zb + 2.3                            # brace foot |y| and top height on the king post
    for sx in (-PX, PX):
        post(sx, 0, ZE + 0.4, ZR - 0.2, 0.45, seed=seed + 7, lean=0.004)                       # king post
        sgn = 1 if sx > 0 else -1
        for sy in (-1, 1):
            beam3((sx, sy * 0.18, zs), (sx, sy * ys, zb + 0.05), 0.3, 0.3, 'Wood')             # braces
            # outer panel (between the brace and the rake) and inner panel (under the brace)
            panel2([(sy * hw, zb), (sy * ys, zb), (sy * 0.15, zs + 0.15), (sy * 0.15, rake(0.15))], sx,
                   ('Daub1', 'Daub3', 'Daub2')[(sy + 1 + (sgn + 1) // 2) % 3])
            panel2([(sy * (ys - 0.2), zb), (sy * 0.15, zb), (sy * 0.15, zs - 0.35)], sx,
                   ('Daub2', 'Daub1', 'Daub3')[(sy + 1 + (sgn + 1) // 2) % 3])
        # soot: a dusky band and a black cap under the ridge, a touch proud of the daub on both faces
        for side in (-1, 1):
            xx = sx + side * 0.045
            panel2([(-1.55, rake(1.55)), (1.55, rake(1.55)), (0.0, zt)], xx, 'SootL', th=0.01)
            panel2([(-0.8, rake(0.8)), (0.8, rake(0.8)), (0.0, zt)], xx + side * 0.006, 'Soot', th=0.01)
        for sy in (-1, 1):       # rake trim boards
            beam3((sx + sgn * 0.6, 0, ZR + 0.3), (sx + sgn * 0.6, sy * (ye + 0.05), ze - 0.05), 0.12, 0.2, hem)
    # pennant mast on the +x end of the ridge
    cyl(0.1, 2.6, (W2 - 0.3, 0, ZR + 0.2), 'WoodD', segs=5)
    ico(0.18, (W2 - 0.3, 0, ZR + 2.85), 'Brass', sub=0)
    o = prism([(0, 0), (2.0, -0.35), (0, -0.8)], 0.05, (0, 0, 0), awn)
    o.matrix_world = Matrix.Translation((W2 - 0.2, 0, ZR + 2.6)) @ Matrix.Rotation(-0.35, 4, 'Z')
    # front flap on two poles (the vendor stands under it); sags 0.35 in the middle
    yf0, yf1, zf0, zf1 = -ye + 0.4, -5.6, ze - 0.2, ze - 0.95
    for sx in (-1, 1):
        cyl(0.11, zf1 - SINK + 0.25, (sx * 4.6, yf1, SINK), 'WoodL', segs=6)
        ico(0.15, (sx * 4.6, yf1, zf1 + 0.32), 'WoodD', sub=0)
        seg_between((sx * 4.6, yf1, zf1 + 0.1), (sx * 5.9, yf1 - 1.4, 0.05), 0.03, 'Rope', segs=3)
        cbox((0.3, 0.3, 0.35), (sx * 5.9, yf1 - 1.4, 0.0), 'WoodD')
    beam3((-4.75, yf1, zf1 - 0.05), (4.75, yf1, zf1 - 0.05), 0.12, 0.12, 'WoodL')

    def flap(u, v, lift=0.0):
        x = -W2 + 2 * W2 * u
        y = yf0 + (yf1 - yf0) * v
        return (x, y, zf0 + (zf1 - zf0) * v - 0.35 * math.sin(math.pi * v) * (0.35 + 0.65 * math.sin(math.pi * u))
                + lift)
    thick_sheet(flap, 6, 3, awn, th=0.07)
    tris = []                       # stains on the flap's lower edge, seen from below as well
    u = r.uniform(0.02, 0.08)
    while u < 0.95:
        w = r.uniform(0.03, 0.06)
        top = r.uniform(0.5, 0.75)
        tris.append([flap(u, 0.98, 0.03), flap(u + w, 0.98, 0.03), flap(u + w * 0.5, top, 0.03)])
        u += w + r.uniform(0.03, 0.12)
    faces1(tris, awn + 'S', (0, 0, 1))
    faces1([[(p[0], p[1], p[2] - 0.13) for p in t] for t in tris], awn + 'S', (0, 0, -1))
    n = 10
    for k in range(n):
        x0 = -W2 + 2 * W2 * k / n
        x1 = x0 + 2 * W2 / n
        pts = [(x0, 0.06), (x1, 0.06)] + [((x0 + x1) / 2 + math.cos(math.pi * j / 4) * (x1 - x0) / 2,
                                           -0.6 * math.sin(math.pi * j / 4) - 0.08) for j in range(1, 4)]
        prism(pts, 0.05, (0, yf1 - 0.03, zf1 - 0.07), hem if k % 2 == 0 else awn)
    emblem(key, yf1, zf1)
    # iron bracket sign sticking out sideways from the front-left post (v03: 1.5x larger, longer arm)
    bx, by, bz = -PX - 0.3, -PY, 5.75
    beam3((bx, by, bz + 1.55), (bx - 3.75, by, bz + 1.55), 0.14, 0.16, 'Metal')
    beam3((bx, by, bz - 0.3), (bx - 2.3, by, bz + 1.5), 0.1, 0.1, 'Metal')
    torus(0.45, 0.05, (bx - 0.8, by, bz + 1.05), 'Metal', seg=8, ring=3, rot=(math.pi / 2, 0, 0))
    for dx in (-1.6, -3.5):
        cbox((0.05, 0.05, 0.5), (bx + dx, by, bz + 1.27), 'Metal')
    cbox((2.85, 0.18, 1.95), (bx - 2.55, by, bz), 'PlankB', bevel=0.06)
    bb(bx - 4.05, bx - 1.05, by - 0.07, by + 0.07, bz - 1.07, bz - 0.9, 'Wood')
    bb(bx - 4.05, bx - 1.05, by - 0.07, by + 0.07, bz + 0.9, bz + 1.02, 'Wood')
    sign = (bx - 2.55, by, bz)
    return sign, (PX, -PY - 0.4, ZE - 0.35), rz


def pretzel(x, y, z, s, m='CrustD'):
    """Pretzel in the x/z plane: a heart-shaped outer rope dipped at the top and two arms that cross once under the
    dip and rest on the lower rope (three holes, readable from afar); arms and the crossing in the lighter crust."""
    n = 14
    ring = []
    for k in range(n + 1):
        a = math.pi / 2 + 2 * math.pi * k / n
        rr = 1.0 - 0.38 * max(0.0, math.cos(a - math.pi / 2)) ** 3
        ring.append((math.cos(a) * rr * 1.08, math.sin(a) * rr))
    for (ax, az), (cx, cz) in zip(ring, ring[1:]):
        seg_between((x + ax * s, y, z + az * s), (x + cx * s, y, z + cz * s), 0.19 * s, m, segs=6, caps=False)
    for sx in (-1, 1):
        pts = [(-0.14 * sx, 0.6), (0.18 * sx, 0.22), (0.6 * sx, -0.7)]
        for (ax, az), (cx, cz) in zip(pts, pts[1:]):
            seg_between((x + ax * s, y - 0.06 * sx, z + az * s), (x + cx * s, y - 0.06 * sx, z + cz * s), 0.18 * s,
                        'Crust', segs=6, caps=False)
        ico(0.2 * s, (x + 0.6 * sx * s, y - 0.06 * sx, z - 0.7 * s), 'Crust', sub=0)
    for k in range(9):      # coarse salt flakes on the front
        a = 2 * math.pi * k / 9 + 0.3
        cbox((0.09, 0.05, 0.09), (x + math.cos(a) * 1.0 * s, y - 0.19 * s, z + math.sin(a) * 0.92 * s), 'Flour')


def emblem(key, yb, zb):
    """v03: big goods emblem (1.5-2x real size) standing on the front flap's beam, readable from 30-40 studs."""
    y = yb - 0.02
    z = zb + 0.02
    if key != 'herbs':
        for px in (-0.55, 0.55):
            cbox((0.08, 0.08, 0.6), (px, y, z + 0.28), 'Metal', drop=('-z',))
    if key == 'bread':
        pretzel(0.0, y, z + 1.55, 1.2)
    elif key == 'fish':
        fish(0.0, y, z + 0.95, L=2.6, m='Fish')
        cbox((0.08, 0.3, 0.08), (0.0, y, z + 1.5), 'Metal')
    elif key == 'cloth':
        cyl(0.4, 2.8, (-1.4, y, z + 2.2), 'ClothD', segs=8, rot=(0, math.pi / 2, 0))
        for e in (-1.42, 1.42):
            cyl(0.14, 0.1, (e - 0.05, y, z + 2.2), 'WoodL', segs=5, rot=(0, math.pi / 2, 0))
        vert_sheet(lambda u, v: (-1.25 + 2.5 * u, y - 0.42 - 0.1 * math.sin(math.pi * v),
                                 z + 2.2 - v * 1.75 - 0.18 * math.sin(math.pi * u) * v), 3, 2, 'ClothD', th=0.05)
        bb(-1.25, 1.25, y - 0.5, y - 0.38, z + 0.4, z + 0.55, 'ClothB')         # fringe band
        cbox((2.9, 0.12, 0.12), (0.0, y, z + 0.6), 'WoodD')
    elif key == 'pottery':
        cbox((1.6, 0.6, 0.12), (0.0, y, z + 0.6), 'WoodD')
        jug(0.0, y, z + 0.66, 1.7, 'GlazeT')
    elif key == 'herbs':
        for px in (-0.75, 0.75):
            cbox((0.06, 0.06, 2.6), (px, y, z + 1.3), 'Rope', drop=('-z', '+z'))
        cbox((1.9, 0.14, 0.14), (0.0, y, z + 2.55), 'WoodD')
        wreath(0.0, y, z + 1.4, R=0.95, seed=key.__len__() * 7, size=0.38)
    else:
        cbox((0.14, 0.14, 2.3), (0.0, y, z + 1.15), 'Metal', drop=('-z',))
        cbox((2.8, 0.12, 0.12), (0.0, y, z + 2.25), 'Brass')
        ico(0.16, (0.0, y, z + 2.45), 'Brass', sub=0)
        for dx in (-1.25, 1.25):
            for a in range(3):
                seg_between((dx, y, z + 2.25), (dx + 0.45 * math.cos(a * 2.1), y + 0.45 * math.sin(a * 2.1), z + 1.05),
                            0.02, 'Metal', segs=3)
            cyl(0.55, 0.12, (dx, y, z + 0.95), 'Brass', segs=8, r2=0.6)


def sign_icon(key, c, facing_y=True):
    """Relief icon on both faces of the sign board (centre c)."""
    x, y, z = c
    for side in (-1, 1):
        yy = y + side * 0.12
        if key == 'bread':
            cbox((1.2, 0.12, 0.5), (x, yy, z), 'Crust', bevel=0.12)
            for k in (-1, 0, 1):
                cbox((0.08, 0.14, 0.35), (x + k * 0.33, yy + side * 0.02, z + 0.02), 'CrustL', rot=(0, 0.5, 0))
        elif key == 'cloth':
            cyl(0.3, 1.1, (x - 0.55, yy, z + 0.15), 'ClothB', segs=8, rot=(0, math.pi / 2, 0))
            cbox((0.9, 0.08, 0.5), (x + 0.0, yy, z - 0.3), 'ClothB', rot=(0, 0.25, 0))
        elif key == 'pottery':
            o = lathe([(0.15, -0.45), (0.38, -0.2), (0.36, 0.15), (0.16, 0.35), (0.22, 0.5)], (x, yy, z), 'Clay',
                      segs=8, scale=(1, 0.3, 1))
        elif key == 'fish':
            fish(x, yy, z, L=1.4)
        elif key == 'herbs':
            ico(0.42, (x, yy, z - 0.05), 'AppleR', sub=1, scale=(1, 0.35, 0.95))
            cbox((0.06, 0.08, 0.3), (x, yy, z + 0.45), 'WoodD')
            cbox((0.35, 0.06, 0.16), (x + 0.2, yy, z + 0.5), 'Herb', rot=(0, 0.4, 0))
        else:
            ico(0.45, (x, yy, z - 0.1), 'Brass', sub=1, scale=(1, 0.35, 0.85))
            cbox((0.25, 0.1, 0.2), (x, yy, z + 0.42), 'Brass')


# ---------------------------------------------------------------- stall contents
def goods_bread(L):
    for i, (x, y) in enumerate(((-3.6, -1.9), (-2.65, -1.75), (-1.7, -1.95), (-0.75, -1.8))):
        loaf_hero(x, y, CT, 1.0 + 0.1 * (i % 2), ('Crust', 'CrustL', 'Crust', 'CrustL')[i], seed=i)
    for i, x in enumerate((0.3, 1.0, 1.7)):
        loaf_long(x, -1.85, CT, 0.25 * (i - 1), 1.0, ('CrustL', 'Crust', 'CrustL')[i])
    basket(3.3, -1.75, CT, r=0.7, h=0.45, fill='CrustL', seed=3, fill_n=6)
    # bread board with a cut loaf
    cbox((1.0, 0.6, 0.08), (2.2, -1.25, CT + 0.04), 'WoodL')
    # back shelf rack (3 boards) with loaves, a pretzel pole
    for k, z in enumerate((1.4, 2.8, 4.2)):
        bb(-3.8, 3.8, 1.5, 2.4, z, z + 0.15, ('PlankB', 'PlankA', 'PlankB')[k])
        for j in range(4):
            x = -2.9 + j * 1.95 + rnd.uniform(-0.15, 0.15)
            if k == 1 and j % 2:
                loaf_long(x, 1.95, z + 0.15, 0.1, 0.9)
            else:
                loaf_back(x, 1.95, z + 0.15, 0.85, ('Crust', 'CrustD', 'CrustL')[(j + k) % 3])
    for sx in (-3.9, 3.9):
        bb(sx - 0.15, sx + 0.15, 1.5, 2.4, 0.0, 4.6, 'Wood', drop=('-z',))
    # pretzel pole along the front-right post
    cyl(0.07, 2.2, (PX - 0.45, -PY + 0.05, 4.2), 'WoodL', segs=5)
    for k in range(3):
        z = 4.6 + k * 0.62
        torus(0.24, 0.07, (PX - 0.45, -PY - 0.02, z), 'CrustD', seg=7, ring=3, rot=(math.pi / 2, 0, 0))
        torus(0.24, 0.07, (PX - 0.45, -PY + 0.12, z), 'CrustD', seg=7, ring=3, rot=(math.pi / 2, 0, 1.57))
    # floor: flour sacks and baskets of rolls
    sack(-3.4, 0.2, 0.0, 0.95, open_=True, seed=4, m='Flour')
    sack(-2.4, 0.7, 0.0, 0.85, seed=5, m='Flour')
    basket(2.6, 0.4, 0.0, r=0.8, h=0.7, fill='Crust', seed=6, fill_n=4)
    basket(3.6, -0.3, 0.0, r=0.6, h=0.55, fill='CrustL', seed=7, fill_n=4)


def goods_cloth(L):
    cols = ['ClothA', 'ClothB', 'ClothC', 'ClothD', 'ClothE', 'ClothF', 'ClothG']
    # bolts on the counter, two layers, a couple unrolled over the front
    for k in range(6):
        bolt(-3.6 + k * 1.05, -1.75, CT, 1.5, 0.34, cols[k % 7], yaw=math.pi / 2, tail=1.6 if k in (1, 4) else 0.0)
    for k in range(4):
        bolt(-3.1 + k * 1.05, -1.8, CT + 0.62, 1.4, 0.3, cols[(k + 3) % 7], yaw=math.pi / 2)
    # measuring rod + shears
    cbox((2.2, 0.12, 0.06), (2.8, -1.35, CT + 0.03), 'WoodL')
    for k in range(5):
        cbox((0.04, 0.13, 0.07), (1.9 + k * 0.45, -1.35, CT + 0.04), 'WoodD')
    # rail with pleated drapes inside the stall (back half)
    beam3((-4.6, 1.2, 6.6), (4.6, 1.2, 6.6), 0.12, 0.12, 'WoodL')
    for k, (x0, x1) in enumerate(((-4.4, -2.8), (-2.7, -1.1), (-1.0, 0.6), (0.7, 2.3), (2.4, 4.3))):
        drape(x0, x1, 1.2, 6.55, 3.6 + 0.4 * (k % 2), cols[(k * 2 + 1) % 7], folds=4, seed=k)
    # back shelves with stacked folded cloth
    bb(-4.2, 4.2, 2.0, 2.45, 0.0, 2.6, 'PlankC', drop=('-z',))
    for z in (0.9, 1.9):
        bb(-4.2, 4.2, 1.5, 2.45, z, z + 0.12, 'PlankA')
        for j in range(5):
            for h in range(3):
                cbox((1.2, 0.8, 0.22), (-3.4 + j * 1.7, 1.95, z + 0.24 + h * 0.24), cols[(j + h + int(z)) % 7],
                     drop=('-z',))
    # cloth spread on a stand at the side
    for sx in (3.9,):
        beam3((sx, -0.6, 0.0), (sx, -0.6, 4.6), 0.15, 0.15, 'Wood')
        beam3((sx - 0.7, -0.6, 4.6), (sx + 0.4, -0.6, 4.6), 0.12, 0.12, 'Wood')
    drape(3.2, 4.4, -0.6, 4.55, 3.4, 'ClothC', folds=3, seed=9)


def goods_pottery(L):
    # stepped shelf at the back (3 tiers)
    for k in range(3):
        z = 1.2 + k * 1.3
        y0 = 1.0 + k * 0.45
        bb(-4.2, 4.2, y0, 2.45, z, z + 0.15, ('PlankA', 'PlankB', 'PlankA')[k])
        bb(-4.2, 4.2, y0 - 0.02, y0 + 0.08, z - 0.25, z + 0.15, 'Wood')
        for j in range(6):
            x = -3.5 + j * 1.4 + rnd.uniform(-0.1, 0.1)
            yy = (y0 + 2.45) / 2
            t = (j + k) % 4
            if t == 0:
                jug(x, yy, z + 0.15, 0.85, ('Clay', 'GlazeT', 'ClayD')[k], segs=6, handle=False)
            elif t == 1:
                bowl(x, yy, z + 0.15, 0.48, ('GlazeC', 'Clay', 'GlazeT')[k], segs=7)
            elif t == 2:
                jug(x, yy, z + 0.15, 0.85, ('GlazeT', 'ClayD', 'GlazeC')[k], kind=2, segs=6)
            else:
                plate_stack(x, yy, z + 0.15, 0.45, 3)
    for sx in (-4.25, 4.25):
        bb(sx - 0.15, sx + 0.15, 1.0, 2.45, 0.0, 4.2, 'Wood', drop=('-z',))
    # counter: pitchers, bowls, plates
    for i, x in enumerate((-3.6, -2.5, -1.4)):
        jug(x, -1.8, CT, 1.0, ('Clay', 'GlazeT', 'ClayD')[i])
    bowl(-0.3, -1.85, CT, 0.6, 'GlazeC')
    bowl(-0.3, -1.85, CT + 0.25, 0.42, 'Clay')
    plate_stack(1.0, -1.8, CT, 0.55, 6)
    jug(2.1, -1.8, CT, 0.9, 'GlazeC', kind=2)
    jug(3.0, -1.7, CT, 1.0, 'ClayD')
    # big storage jars on the ground at the sides and front corner
    jug(-3.6, 0.4, 0.0, 1.2, 'ClayD', kind=1, segs=6)
    jug(-2.5, 0.9, 0.0, 1.0, 'Clay', kind=1, segs=6)
    jug(3.5, 0.3, 0.0, 1.15, 'GlazeT', kind=1, segs=6)
    crate(2.4, 0.6, 0.0, 1.3, 1.0, 0.8, yaw=0.2, seed=11, lid=False)
    for k in range(3):
        cbox((0.9, 0.5, 0.1), (2.4, 0.6, 0.85 + k * 0.08), 'Straw', rot=(0, 0, k * 0.7))


def goods_fish(L):
    # two ice crates on the counter, tilted toward the customer
    for i, x0 in enumerate((-2.4, 2.0)):
        crate(x0, -1.75, CT, 3.6, 1.6, 0.4, seed=20 + i, lid=False)
        o = cbox((3.4, 1.4, 0.12), (x0, -1.75, CT + 0.36), 'Ice')
        for k in range(3):
            tuft((x0 + rnd.uniform(-1.5, 1.5), -1.75 + rnd.uniform(-0.55, 0.55), CT + 0.44), 0.18, 'Ice', 50 + k + i * 9,
                 scale=(1, 1, 0.6))
        for k in range(4):
            fish(x0 - 1.2 + k * 0.8, -1.75 + (0.15 if k % 2 else -0.15), CT + 0.5, L=1.3 + 0.1 * (k % 2),
                 rot=(math.pi / 2, 0, math.pi / 2 + 0.2 * (k % 2 - 0.5)), m=('Fish', 'FishB')[k % 2])
    # hanging rail with fish on hooks (whole, no blood)
    beam3((-4.4, -1.2, 6.6), (4.4, -1.2, 6.6), 0.14, 0.14, 'WoodL')
    for k in range(7):
        x = -3.9 + k * 1.3
        cbox((0.04, 0.04, 0.5), (x, -1.2, 6.3), 'Metal', drop=('+z', '-z'))
        cbox((0.2, 0.04, 0.05), (x, -1.2, 6.03), 'Metal')
        fish(x, -1.2, 5.2 - 0.15 * (k % 3), L=1.5 + 0.2 * (k % 2), rot=(0, math.pi / 2, 0), m=('Fish', 'FishB')[k % 2],
             detail=1)
    # hanging scale with brass pans at the side
    sx, sy = -3.9, -0.2
    cbox((0.05, 0.05, 1.4), (sx, sy, 6.0), 'Metal')
    cbox((1.4, 0.07, 0.07), (sx, sy, 5.3), 'Brass')
    for dx in (-0.65, 0.65):
        for a in range(3):
            seg_between((sx + dx, sy, 5.3), (sx + dx + 0.3 * math.cos(a * 2.1), sy + 0.3 * math.sin(a * 2.1), 4.6),
                        0.015, 'Metal', segs=3)
        cyl(0.35, 0.08, (sx + dx, sy, 4.55), 'Brass', segs=8, r2=0.38)
    # floor: barrel of ice, crates, a coiled net (rope rings)
    barrel(3.4, 0.6, 0.0, 0.7, lid=False)
    cyl(0.6, 0.05, (3.4, 0.6, 1.72), 'Ice', segs=10)
    for k in range(3):
        fish(3.3 + 0.15 * k, 0.6, 2.1, L=1.1, rot=(0.2 * k, -1.2, 0.8 * k), m='FishB', detail=0)
    crate(-3.0, 0.8, 0.0, 1.6, 1.1, 0.9, yaw=-0.15, seed=24)
    crate(-3.0, 0.8, 0.9, 1.4, 1.0, 0.6, yaw=0.1, seed=25, lid=False)
    for k in range(2):
        torus(0.55 - k * 0.06, 0.07, (0.8, 1.6, 0.08 + k * 0.12), 'Rope', seg=9, ring=3)
    cbox((1.2, 1.0, 0.25), (0.8, 1.6, 0.6), 'CanvasD', rot=(0, 0.1, 0.4), bevel=0.08)


def goods_herbs(L):
    # baskets of apples / pears / greens tilted on the counter
    fills = ['AppleR', 'AppleG', 'Pear', 'AppleR']
    for i, x in enumerate((-3.5, -1.7, 0.1, 1.9)):
        basket(x, -1.75, CT, r=0.78, h=0.42, fill=fills[i], seed=30 + i, fill_n=4)
    cbox((0.95, 1.0, 0.5), (3.35, -1.75, CT + 0.25), 'PlankA', bevel=0.05)
    for k in range(4):
        ico(0.32, (3.15 + (k % 2) * 0.45, -1.95 + (k // 2) * 0.45, CT + 0.72), 'Cabbage', sub=1, scale=(1, 1, 0.8),
            jitter=0.08, seed=70 + k)
    # wreaths on the front posts and a line of herb bunches under the front plate
    for sx in (-1, 1):
        wreath(sx * (PX + 0.32), -PY - 0.05, 5.0, R=0.5, seed=80 + sx, yaw=math.pi / 2)
    beam3((-4.3, -1.5, 6.5), (4.3, -1.5, 6.5), 0.1, 0.1, 'WoodL')
    for k in range(6):
        herb_bunch(-3.6 + k * 1.44, -1.5, 6.45, 100 + k, L=1.05)
    # back: crates stepped like a stair with apples, wreaths on the back plate
    for k in range(3):
        crate(-2.8 + k * 2.6, 1.7, 0.0, 2.2, 1.2, 0.9 + 0.5 * (k % 2), seed=40 + k, lid=False)
        top = 0.9 + 0.5 * (k % 2)
        cbox((2.0, 1.0, 0.1), (-2.8 + k * 2.6, 1.7, top - 0.05), ('AppleR', 'Pear', 'AppleG')[k])
        for j in range(3):
            ico(0.2, (-3.4 + k * 2.6 + j * 0.55, 1.6 + 0.2 * (j % 2), top + 0.1),
                ('AppleR', 'Pear', 'AppleG')[k], sub=0, seed=200 + k * 7 + j)
    basket(3.6, 0.2, 0.0, r=0.6, h=0.55, fill='AppleG', seed=36, fill_n=6, handle=True)


def goods_general(L):
    # counter: small crate, brass scale, rope coil, pots, a lamp hanging inside
    crate(-3.4, -1.75, CT, 1.2, 1.0, 0.6, seed=60)
    cbox((0.12, 0.12, 0.9), (-1.8, -1.75, CT + 0.45), 'Metal')
    cbox((1.2, 0.07, 0.07), (-1.8, -1.75, CT + 0.9), 'Brass')
    for dx in (-0.55, 0.55):
        cyl(0.28, 0.07, (-1.8 + dx, -1.75, CT + 0.35), 'Brass', segs=8, r2=0.32)
        for a in range(3):
            seg_between((-1.8 + dx, -1.75, CT + 0.9), (-1.8 + dx + 0.25 * math.cos(a * 2.1),
                         -1.75 + 0.25 * math.sin(a * 2.1), CT + 0.42), 0.012, 'Metal', segs=3)
    for k in range(2):
        torus(0.42 - k * 0.05, 0.08, (-0.2, -1.75, CT + 0.08 + k * 0.13), 'Rope', seg=10, ring=3)
    jug(1.0, -1.8, CT, 0.8, 'ClayD')
    jug(1.8, -1.75, CT, 0.8, 'GlazeT', kind=2)
    cbox((1.1, 0.7, 0.45), (3.3, -1.75, CT + 0.23), 'WoodM', bevel=0.05)       # chest
    cbox((1.15, 0.75, 0.12), (3.3, -1.75, CT + 0.5), 'Wood', bevel=0.04)
    cbox((0.2, 0.06, 0.25), (3.3, -2.12, CT + 0.32), 'Brass')
    # floor: sacks, crates stacked, a barrel, a shovel
    sack(-3.4, 0.3, 0.0, 1.0, open_=True, seed=61)
    sack(-2.3, 0.9, 0.0, 0.95, seed=62, m='SackD')
    sack(-3.1, 1.6, 0.0, 0.9, seed=63)
    crate(1.2, 1.4, 0.0, 1.6, 1.2, 1.1, yaw=0.1, seed=64)
    crate(1.3, 1.4, 1.1, 1.3, 1.0, 0.8, yaw=-0.2, seed=65)
    crate(-0.6, 1.6, 0.0, 1.3, 1.0, 0.8, yaw=0.3, seed=66)
    barrel(3.4, 0.9, 0.0, 0.75)
    beam3((2.7, 2.2, 0.0), (2.4, 2.4, 3.4), 0.1, 0.1, 'WoodL')
    cbox((0.5, 0.06, 0.6), (2.72, 2.2, 0.3), 'Metal', rot=(0, 0.08, 0))
    # back wall shelves with small goods
    bb(-4.2, 4.2, 2.3, 2.45, 2.2, 5.0, 'PlankC')
    for z in (3.0, 4.1):
        bb(-4.0, 4.0, 2.0, 2.3, z, z + 0.1, 'PlankA')
        for j in range(6):
            x = -3.4 + j * 1.35
            if j % 3 == 0:
                jug(x, 2.15, z + 0.1, 0.55, 'Clay', kind=2)
            elif j % 3 == 1:
                cbox((0.6, 0.3, 0.45), (x, 2.15, z + 0.33), 'SackD', bevel=0.08)
            else:
                torus(0.25, 0.06, (x, 2.15, z + 0.35), 'Rope', seg=8, ring=3, rot=(math.pi / 2, 0, 0))


GOODS = {'bread': goods_bread, 'cloth': goods_cloth, 'pottery': goods_pottery, 'fish': goods_fish,
         'herbs': goods_herbs, 'general': goods_general}
LANTERN = {'bread', 'pottery', 'general'}       # every other stall carries a lantern
KIT_LIGHTS = []        # (node, local position)
NODES = []             # (node name, key)


def build_stall(key, seed):
    CUR[0] = key
    counter(key, seed)
    sign, lamp_at, roof = (frame_A if STYLE == 'A' else frame_B)(key, seed)
    mark = len(ALL)
    sign_icon(key, sign)
    scale_since(mark, sign, 1.5)            # v03: bracket sign and its relief +50%
    GOODS[key](None)
    if True:      # v03: every stall shows a warm lantern to the street; only LANTERN stalls carry a PointLight
        lights = [] if key in LANTERN else None
        # v02: lantern on an iron crook standing on the counter corner: seen from the lane, lights the goods
        lx, ly = 4.1, -2.0
        cbox((0.18, 0.18, 0.12), (lx, ly, CT + 0.06), 'Metal')
        cbox((0.08, 0.08, 2.85), (lx, ly, CT + 1.42), 'Metal')
        beam3((lx, ly, CT + 2.8), (lx - 0.7, ly, CT + 2.8), 0.08, 0.08, 'Metal')
        beam3((lx, ly, CT + 2.25), (lx - 0.45, ly, CT + 2.77), 0.05, 0.05, 'Metal')
        lantern(lx - 0.65, ly, CT + 2.8, drop_=0.25, s=0.9, lights=lights)
        if lights:
            KIT_LIGHTS.append(('city_stall_%s_01' % key, lights[0]))
    NODES.append(('city_stall_%s_01' % key, key))


# ---------------------------------------------------------------- props
def prop_cart():
    CUR[0] = 'cart'
    # bed
    bb(-3.0, 3.0, -1.6, 1.6, 2.1, 2.4, 'PlankA')
    for sy in (-1, 1):
        for k in range(2):
            bb(-3.0, 3.0, sy * 1.6 - 0.08, sy * 1.6 + 0.08, 2.4 + k * 0.5, 2.8 + k * 0.5, ('PlankB', 'PlankA')[k])
        for x in (-2.9, -1.0, 1.0, 2.9):
            bb(x - 0.12, x + 0.12, sy * 1.6 - 0.14, sy * 1.6 + 0.14, 2.1, 3.5, 'Wood')
    for sx in (-1, 1):
        bb(sx * 3.0 - 0.08, sx * 3.0 + 0.08, -1.6, 1.6, 2.4, 3.1, 'PlankC')
    beam3((-3.2, 0, 1.9), (3.2, 0, 1.9), 0.3, 0.3, 'WoodD')
    # axle + two spoked wheels
    beam3((0.3, -1.95, 1.4), (0.3, 1.95, 1.4), 0.25, 0.25, 'WoodD')
    for sy in (-1, 1):
        y = sy * 1.95
        torus(1.35, 0.14, (0.3, y, 1.45), 'WoodM', seg=12, ring=4, rot=(math.pi / 2, 0, 0))
        torus(1.42, 0.06, (0.3, y, 1.45), 'Metal', seg=12, ring=3, rot=(math.pi / 2, 0, 0))
        cyl(0.32, 0.5, (0.3, y - 0.25, 1.45), 'WoodD', segs=8, rot=(-math.pi / 2, 0, 0))
        for k in range(8):
            a = k * math.pi / 4
            beam3((0.3 + math.cos(a) * 0.3, y, 1.45 + math.sin(a) * 0.3),
                  (0.3 + math.cos(a) * 1.3, y, 1.45 + math.sin(a) * 1.3), 0.12, 0.1, 'WoodM')
    # shafts resting on the ground at the front
    for sy in (-0.8, 0.8):
        beam3((-2.5, sy, 2.0), (-7.0, sy * 0.85, 0.25), 0.22, 0.22, 'Wood')
    cbox((0.4, 0.4, 0.25), (-6.9, 0, 0.12), 'WoodD')
    beam3((-6.7, -0.75, 0.4), (-6.7, 0.75, 0.4), 0.15, 0.15, 'WoodD')
    beam3((3.0, 0, 2.2), (3.3, 0.0, 0.0), 0.2, 0.2, 'WoodD')        # prop leg at the back
    # load: sacks, two crates, a barrel, a tarp half thrown over, rope
    for i, (x, y) in enumerate(((-2.0, -0.8), (-2.0, 0.7), (-1.0, -0.1))):
        sack(x, y, 2.4, 0.9, seed=300 + i)
    crate(0.7, -0.6, 2.4, 1.4, 1.2, 1.1, yaw=0.15, seed=301)
    crate(0.9, 0.8, 2.4, 1.2, 1.0, 0.8, yaw=-0.1, seed=302)
    barrel(2.2, 0.2, 2.4, 0.6)

    def P(u, v):
        x = 0.0 + 3.4 * u
        y = -1.9 + 3.8 * v
        hump = 1.35 * math.sin(math.pi * v) ** 0.7
        return (x, y, 3.55 + hump * (1 - 0.35 * u) - (0.35 if v < 0.08 or v > 0.92 else 0))
    thick_sheet(P, 4, 6, 'CanvasD', th=0.06)
    for x in (0.6, 2.6):
        seg_between((x, -1.7, 3.0), (x, 0.0, 5.0), 0.04, 'Rope', segs=3)
        seg_between((x, 0.0, 5.0), (x, 1.7, 3.0), 0.04, 'Rope', segs=3)
    NODES.append(('city_market_cart_01', 'cart'))


def prop_barrels():
    CUR[0] = 'barrels'
    barrel(-1.1, 0.0, 0.0, 1.0)
    barrel(1.0, -0.4, 0.0, 0.9)
    barrel(0.0, 1.5, 0.0, 0.95, lid=False)
    cyl(0.8, 0.05, (0.0, 1.5, 2.3), 'Water', segs=10)
    barrel(2.6, 1.0, 0.0, 0.85, lying=True, yaw=0.6)
    for k, (x, y) in enumerate(((2.0, 1.7), (3.6, 0.2))):
        cbox((0.35, 0.6, 0.35), (x, y, 0.15), 'WoodD', rot=(0, 0, 0.6))
    # a scoop on the lid and a small sack
    cbox((0.12, 0.9, 0.08), (-1.1, 0.0, 2.65), 'WoodL', rot=(0, 0, 0.5))
    cyl(0.22, 0.2, (-0.85, -0.35, 2.62), 'WoodL', segs=6, caps=False)
    sack(0.0, -1.6, 0.0, 0.8, seed=310)
    NODES.append(('city_market_barrels_01', 'barrels'))


def prop_crates():
    CUR[0] = 'crates'
    crate(-1.1, 0.0, 0.0, 2.0, 1.6, 1.4, yaw=0.05, seed=320)
    crate(1.1, 0.1, 0.0, 2.0, 1.6, 1.4, yaw=-0.08, seed=321)
    crate(0.0, 0.0, 1.4, 2.0, 1.5, 1.3, yaw=0.12, seed=322)
    crate(0.1, 0.1, 2.7, 1.3, 1.1, 0.9, yaw=-0.3, seed=323)
    crate(2.6, -1.4, 0.0, 1.5, 1.2, 1.0, yaw=0.5, seed=324, lid=False)
    for k in range(3):
        cbox((1.2, 0.9, 0.1), (2.6, -1.4, 0.95 + k * 0.06), 'Straw', rot=(0, 0, 0.5 + k * 0.6))
    for k in range(5):
        ico(0.3, (2.3 + (k % 3) * 0.32, -1.5 + (k // 3) * 0.4, 1.2), 'Cabbage', sub=1, scale=(1, 1, 0.8), jitter=0.1,
            seed=330 + k)
    seg_between((-2.1, -0.82, 0.3), (-2.1, -0.82, 4.2), 0.05, 'Rope', segs=3)
    cbox((0.5, 0.5, 0.06), (1.6, 0.9, 1.43), 'CanvasD', rot=(0, 0, 0.3))
    NODES.append(('city_market_crates_01', 'crates'))


def prop_applebasket():
    CUR[0] = 'apples'
    basket(0.0, 0.0, 0.0, r=1.0, h=0.9, fill='AppleR', seed=340, fill_n=10, handle=True)
    basket(1.5, 0.6, 0.0, r=0.6, h=0.5, fill='Pear', seed=341, fill_n=5)
    for k in range(3):
        ico(0.19, (0.9 + k * 0.4, -0.7 + k * 0.1, 0.17), ('AppleR', 'AppleG')[k % 2], sub=0, seed=342 + k)
    cbox((0.8, 0.5, 0.06), (-0.9, -1.1, 0.03), 'WoodL', rot=(0, 0, 0.3))
    NODES.append(('city_market_applebasket_01', 'apples'))


def prop_basketrack():
    CUR[0] = 'rack'
    for sx in (-1.6, 1.6):
        for sy in (-1, 1):
            beam3((sx, sy * 0.9, 0.0), (sx, 0, 5.6), 0.22, 0.22, 'Wood')
        beam3((sx, -0.55, 1.8), (sx, 0.55, 1.8), 0.16, 0.16, 'WoodD')
    beam3((-2.0, 0, 5.55), (2.0, 0, 5.55), 0.22, 0.22, 'WoodD')
    beam3((-1.6, 0, 3.4), (1.6, 0, 3.4), 0.14, 0.14, 'WoodL')
    for k, (x, r, h, z) in enumerate(((-1.0, 0.45, 0.5, 4.2), (0.0, 0.55, 0.6, 4.0), (1.0, 0.4, 0.45, 4.25),
                                      (-0.7, 0.5, 0.5, 2.15), (0.6, 0.45, 0.55, 2.1))):
        zt = 5.45 if z > 3 else 3.3
        cbox((0.04, 0.04, zt - (z + h)), (x, 0, (zt + z + h) / 2), 'Rope')
        basket(x, 0.0, z, r=r, h=h, seed=350 + k, handle=True)
    # stacked baskets and a pile of upturned ones at the foot
    for k in range(3):
        basket(0.0, 0.0, 0.0 + k * 0.25, r=0.75 - k * 0.05, h=0.5, seed=360 + k)
    basket(1.9, 0.9, 0.0, r=0.6, h=0.55, fill='AppleG', seed=365, fill_n=5)
    NODES.append(('city_market_basketrack_01', 'rack'))


def prop_priceboard():
    """A-frame board with chalk prices: no letters, a coin column and goods pictograms (loaf, fish, jug, apple)."""
    CUR[0] = 'board'
    ang = 0.2
    for sy in (-1, 1):
        o = cbox((2.6, 0.12, 4.0), (0, 0, 0), 'Wood', bevel=0.04)
        o.matrix_world = Matrix.Translation((0, sy * 0.42, 2.0)) @ Matrix.Rotation(sy * ang, 4, 'X')
        o = cbox((2.2, 0.06, 3.3), (0, 0, 0), 'Slate')
        o.matrix_world = Matrix.Translation((0, sy * 0.5, 2.1)) @ Matrix.Rotation(sy * ang, 4, 'X')
        M = Matrix.Translation((0, sy * 0.53, 2.1)) @ Matrix.Rotation(sy * ang, 4, 'X')
        strokes = [((0, 1.35), (1.7, 0.06)), ((0, 1.2), (1.2, 0.04))]
        for row in range(4):
            zz = 0.75 - row * 0.62
            strokes += [((-0.75, zz), (0.28, 0.28)), ((0.0, zz), (0.7, 0.05)), ((0.55, zz + 0.05), (0.05, 0.25)),
                        ((0.7, zz + 0.05), (0.05, 0.25)), ((0.83, zz - 0.02), (0.14, 0.14))]
        for (x, z), (w, h) in strokes:
            o = cbox((w, 0.03, h), (0, 0, 0), 'Chalk')
            o.matrix_world = M @ Matrix.Translation((x, 0, z))
    seg_between((-1.0, -0.35, 1.0), (-1.0, 0.35, 1.0), 0.03, 'Rope', segs=3)
    seg_between((1.0, -0.35, 1.0), (1.0, 0.35, 1.0), 0.03, 'Rope', segs=3)
    cbox((0.6, 0.12, 0.1), (0, -0.62, 0.45), 'Chalk', rot=(0, 0, 0.2))
    NODES.append(('city_market_priceboard_01', 'board'))


def prop_well():
    """Stone well: two rows of blocks round a ring, capstones, two posts, a small slate gable roof, windlass, bucket."""
    CUR[0] = 'well'
    R, n = 2.4, 12
    cyl(R - 0.1, 2.3, (0, 0, -1.0), 'Mortar', segs=n, caps=False)
    for row in range(3):
        for k in range(n):
            a = (k + 0.5 * (row % 2)) * 2 * math.pi / n
            m = ('StoneM', 'StoneD', 'StoneL', 'StoneM')[(k * 3 + row) % 4]
            cbox((1.15, 0.7, 0.62), (math.cos(a) * R, math.sin(a) * R, -0.3 + row * 0.68), m, rot=(0, 0, a + math.pi / 2),
                 drop=('-z',))
    for k in range(n):
        a = (k + 0.25) * 2 * math.pi / n
        cbox((1.25, 0.95, 0.28), (math.cos(a) * R, math.sin(a) * R, 1.85), 'StoneL', rot=(0, 0, a + math.pi / 2),
             drop=('-z',))
    cyl(R - 0.55, 0.05, (0, 0, 0.6), 'Water', segs=n)
    cyl(R - 0.45, 1.25, (0, 0, 0.6), 'StoneD', segs=n, caps=False)
    ico(0.4, (R + 0.2, -0.9, 0.0), 'Moss', sub=0, scale=(1.5, 1, 0.5))
    # posts, roof, windlass
    for sx in (-1, 1):
        post(sx * R, 0, 0.0, 6.4, 0.45, seed=370 + sx)
        beam3((sx * R, -0.0, 4.0), (sx * (R - 1.0), 0, 5.6), 0.25, 0.25, 'Wood')
    beam3((-R - 0.6, 0, 6.3), (R + 0.6, 0, 6.3), 0.35, 0.4, 'Wood')
    for sy in (-1, 1):
        def P(u, v, sy=sy):
            return (-R - 0.9 + (2 * R + 1.8) * u, sy * 2.2 * v, 6.55 - 1.5 * v)
        thick_sheet(P, 1, 1, 'Roof', th=0.18)
        for k in range(4):
            v = (k + 0.7) / 4.5
            bb(-R - 0.95, R + 0.95, sy * 2.2 * v - 0.12, sy * 2.2 * v + 0.12, 6.55 - 1.5 * v - 0.02,
               6.55 - 1.5 * v + 0.1, 'RoofStrip')
    beam3((-R - 0.95, 0, 6.62), (R + 0.95, 0, 6.62), 0.3, 0.3, 'RoofStrip')
    cyl(0.32, 2 * R - 0.4, (-R + 0.2, 0, 4.2), 'WoodM', segs=8, rot=(0, math.pi / 2, 0))
    for k in range(3):
        torus(0.36, 0.05, (-0.6 + k * 0.4, 0, 4.2), 'Rope', seg=8, ring=3, rot=(0, math.pi / 2, 0))
    beam3((R + 0.25, 0, 4.2), (R + 0.25, 0, 3.4), 0.12, 0.12, 'Metal')
    beam3((R + 0.25, 0, 3.4), (R + 0.95, 0, 3.4), 0.1, 0.1, 'Metal')
    cbox((0.04, 0.04, 1.6), (0.3, 0, 3.4), 'Rope')
    lathe([(0.32, 0), (0.42, 0.55)], (0.3, 0, 2.0), 'WoodM', segs=8, inner='Water')
    torus(0.42, 0.04, (0.3, 0, 2.5), 'Metal', seg=8, ring=3)
    # trough beside the well
    bb(R + 1.2, R + 4.4, -0.8, 0.8, -0.6, 1.1, 'StoneM', bevel=0.08)
    bb(R + 1.45, R + 4.15, -0.55, 0.55, 0.85, 0.95, 'Water')
    NODES.append(('city_market_well_01', 'well'))


def prop_table():
    """Covered trestle table: canvas canopy on four poles with a scalloped hem, two benches, mugs, jug, bread board,
    a candle lantern hanging from the canopy (one PointLight)."""
    CUR[0] = 'table'
    for sx in (-2.4, 2.4):
        for sy in (-1, 1):
            beam3((sx, sy * 0.7, 0.0), (sx, 0, 2.6), 0.18, 0.18, 'Wood')
    cbox((6.2, 2.4, 0.22), (0, 0, 2.75), 'WoodL', bevel=0.05)
    for sy in (-1, 1):
        cbox((5.6, 0.7, 0.16), (0, sy * 2.0, 1.55), 'WoodM', bevel=0.04)
        for sx in (-2.2, 2.2):
            bb(sx - 0.1, sx + 0.1, sy * 2.0 - 0.25, sy * 2.0 + 0.25, 0.0, 1.5, 'Wood')
    for sx in (-3.6, 3.6):
        for sy in (-2.8, 2.8):
            cyl(0.1, 7.8, (sx, sy, -0.5), 'WoodL', segs=5)
            ico(0.14, (sx, sy, 7.35), 'WoodD', sub=0)

    def P(u, v):
        x = -3.9 + 7.8 * u
        y = -3.1 + 6.2 * v
        return (x, y, 7.25 + 0.5 * math.sin(math.pi * v) - 0.2 * math.sin(math.pi * u) * math.sin(math.pi * v))
    thick_sheet(P, 6, 6, 'Canvas', th=0.07)
    for sy in (-1, 1):
        n = 8
        for k in range(n):
            x0 = -3.9 + 7.8 * k / n
            x1 = x0 + 7.8 / n
            pts = [(x0, 0.05), (x1, 0.05)] + [((x0 + x1) / 2 + math.cos(math.pi * j / 4) * (x1 - x0) / 2,
                                               -0.6 * math.sin(math.pi * j / 4) - 0.05) for j in range(1, 4)]
            prism(pts, 0.05, (0, sy * 3.12, 7.22), 'AwOchre' if k % 2 else 'AwOchreD')
    for k, (x, y) in enumerate(((-2.0, -0.6), (-1.2, 0.5), (1.4, -0.5), (2.2, 0.6))):
        lathe([(0.18, 0), (0.2, 0.42)], (x, y, 2.86), 'WoodM', segs=6, inner='PotIn')
        torus(0.12, 0.04, (x + 0.24, y, 3.08), 'WoodM', seg=6, ring=3, rot=(math.pi / 2, 0, 0))
    jug(0.0, 0.2, 2.86, 0.8, 'GlazeC')
    cbox((1.2, 0.7, 0.08), (0.6, -0.6, 2.9), 'WoodM')
    loaf_round(0.6, -0.6, 2.94, 0.8)
    lights = []
    lantern(0.0, 0.0, 7.45, drop_=1.2, s=0.8, lights=lights)
    KIT_LIGHTS.append(('city_market_table_01', lights[0]))
    NODES.append(('city_market_table_01', 'table'))


# ---------------------------------------------------------------- build all
STALLS = ['bread', 'cloth', 'pottery', 'fish', 'herbs', 'general']
for i, k in enumerate(STALLS):
    build_stall(k, 10 + i * 13)
prop_cart()
prop_barrels()
prop_crates()
prop_applebasket()
prop_basketrack()
prop_priceboard()
prop_well()
prop_table()

# ---------------------------------------------------------------- join per node + material, parent to node empties
bpy.context.view_layer.update()
KEYNODE = {key: node for node, key in NODES}
EMPTIES = {}
FINALS = {}
for node, key in NODES:
    e = bpy.data.objects.new(node, None)
    bpy.context.scene.collection.objects.link(e)
    EMPTIES[key] = e
    FINALS[key] = []
groups = {}
for (key, m), objs in parts.items():
    if objs:
        base, rmat = MESH[m].split('__')
        groups.setdefault((key, base, rmat), []).extend(objs)
names_seen = set()
for (key, base, rmat), objs in groups.items():
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    name = '%s_%s__%s' % (key, base, rmat)
    assert name not in names_seen, name
    names_seen.add(name)
    o.name = name
    o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    keep = o.data.materials[0]
    o.data.materials.clear()
    o.data.materials.append(keep)
    for p in o.data.polygons:
        p.use_smooth = False
        p.material_index = 0
    o.parent = EMPTIES[key]
    FINALS[key].append(o)


def tri(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


# export layout: stalls in a row 14 apart, props in a second row
total = 0
for i, (node, key) in enumerate(NODES):
    e = EMPTIES[key]
    if node.startswith('city_stall'):
        e.location = (i * 14.0, 0, 0)
    else:
        e.location = ((i - 6) * 12.0, -16.0, 0)
    t = sum(tri(o) for o in FINALS[key])
    total += t
    lo = [min(v.co[j] for o in FINALS[key] for v in o.data.vertices) for j in range(3)]
    hi = [max(v.co[j] for o in FINALS[key] for v in o.data.vertices) for j in range(3)]
    print('NODE %-28s %6d tris  %2d meshes  size %.1f x %.1f x %.1f (z %.1f..%.1f)' % (
        node, t, len(FINALS[key]), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], lo[2], hi[2]))
print('STYLE', STYLE, 'TOTAL TRIS', total, 'MESHES', sum(len(v) for v in FINALS.values()))
print('KIT LIGHTS', len(KIT_LIGHTS))
for n, p in KIT_LIGHTS:
    print('  light %s local (%.2f, %.2f, %.2f)' % (n, *p))
bpy.context.view_layer.update()
for o in bpy.data.objects:
    o.select_set(o.name in [n for n, _ in NODES] or any(o in v for v in FINALS.values()))
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, TAG + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)
if os.environ.get('COLORS'):
    for key in [k for _, k in NODES]:
        print('KITCOLORS', KEYNODE[key], {o.name.split('__')[0]: COLOR[[m for m in MATS if MATS[m] == o.data.materials[0]][0]]
                                          for o in FINALS[key]})


# ---------------------------------------------------------------- render scene (direction C dusk)
WARM = (1.0, 186 / 255, 110 / 255)


def plaza_z(x, y):
    """Cobbled square falling gently toward the camera (south) and a little to the east."""
    return 0.075 * y - 0.02 * x + 0.12 * math.sin(0.15 * x + 0.4) * math.cos(0.12 * y)


SCENE = {   # key: (x, y, yaw)
    # v03: two herringbone rows, each stall turned 45 deg toward the lane and toward the square's entrance, so
    # the counters and the goods emblems face the player walking in
    'bread': (-12.0, -4.0, math.pi / 4), 'cloth': (-12.0, 9.0, math.pi / 4), 'pottery': (-12.0, 22.0, math.pi / 4),
    'fish': (12.0, 2.0, -math.pi / 4), 'herbs': (12.0, 15.0, -math.pi / 4), 'general': (12.0, 28.0, -math.pi / 4),
    'cart': (-12.0, -19.0, 2.4), 'barrels': (-16.5, 31.0, 0.3), 'crates': (17.0, -6.5, 0.4), 'apples': (3.5, -8.0, 0.0),
    'rack': (-16.8, -12.5, 0.6), 'board': (4.5, 37.0, 0.3), 'well': (-3.0, 46.0, 0.2), 'table': (17.5, 41.0, 0.0),
}
HALL_Y = 66.0


def place_scene():
    for key, (x, y, yaw) in SCENE.items():
        e = EMPTIES[key]
        e.location = (x, y, plaza_z(x, y))
        e.rotation_euler = (0, 0, yaw)
    bpy.context.view_layer.update()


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
    # camera rays see the dusk gradient; light rays see a brighter cool ambient (stand-in for Roblox
    # Ambient 70,78,95 / OutdoorAmbient 95,105,130, which also lights the space under the awnings)
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs['Color1'].default_value = tuple(c * float(os.environ.get('AMB', '1.0')) for c in hexcol('#5F6B86')[:3]) + (1.0,)
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['Color2'])
    nt.links.new(mix.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength


def render_extras(shot):
    CUR[0] = 'render'
    rr = random.Random(7)
    mat('RCob1', '#7E7B76', 'x', 0.95)
    mat('RCob2', '#6C6964', 'x', 0.95)
    mat('RCob3', '#8E8A83', 'x', 0.95)
    mat('RMortar', '#3E3C39', 'x', 1.0)
    mat('RGrass', '#557A45', 'x', 0.97)
    mat('RTall', '#4E7040', 'x', 0.9)
    mat('RPlaster', '#CFC7B6', 'x', 0.95)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    mat('RSkin', '#9A9488', 'x', 0.9)
    # mortar ground + cobbles (individual stones near the market, plain beyond)
    bm = bmesh.new()
    for i in range(-50, 50):
        for j in range(-40, 50):
            x0, y0 = i * 2.0, j * 2.0
            vs = [bm.verts.new((x, y, plaza_z(x, y) - 0.04)) for x, y in ((x0, y0), (x0 + 2, y0), (x0 + 2, y0 + 2),
                                                                           (x0, y0 + 2))]
            bm.faces.new(vs)
    link(bm, 'RMortar')
    bms = {m: bmesh.new() for m in ('RCob1', 'RCob2', 'RCob3')}
    y = -45.0
    row = 0
    while y < HALL_Y - 3:
        x = -34.0 + (0.5 if row % 2 else 0.0)
        h = rr.uniform(0.75, 0.95)
        while x < 34.0:
            w = rr.uniform(0.85, 1.35)
            m = ('RCob1', 'RCob2', 'RCob3', 'RCob1')[rr.randrange(4)]
            b = bms[m]
            z = plaza_z(x + w / 2, y + h / 2) + rr.uniform(0.04, 0.1)
            g_ = 0.09
            q = [(x + g_, y + g_), (x + w - g_, y + g_), (x + w - g_, y + h - g_), (x + g_, y + h - g_)]
            top = [b.verts.new((px, py, z + rr.uniform(-0.02, 0.02))) for px, py in q]
            bot = [b.verts.new((px, py, z - 0.14)) for px, py in q]
            b.faces.new(top)
            for k in range(4):
                b.faces.new((bot[k], bot[(k + 1) % 4], top[(k + 1) % 4], top[k]))
            x += w
        y += h
        row += 1
    for m, b in bms.items():
        link(b, m)
    # the hall (Sukiennice stand-in, render only): long arcaded hall with an attic parapet
    hz = plaza_z(0, HALL_Y)
    bb(-36, 36, HALL_Y, HALL_Y + 18, hz - 2, hz + 15, 'RPlaster')
    bb(-37, 37, HALL_Y - 0.3, HALL_Y + 18.3, hz - 2, hz + 1.2, 'StoneM')
    for k in range(12):
        x = -33 + k * 6
        bb(x - 0.8, x + 0.8, HALL_Y - 1.2, HALL_Y, hz, hz + 9, 'StoneL')        # piers
        cx = x + 3
        if k < 11:
            pts = [(-2.2, 0), (2.2, 0)] + [(math.cos(math.pi * j / 8) * 2.2, 6.2 + math.sin(math.pi * j / 8) * 2.2)
                                            for j in range(0, 9)][::-1]
            pts = [(-2.2, 0), (2.2, 0), (2.2, 6.2)] + [(math.cos(math.pi * j / 8) * 2.2,
                                                        6.2 + math.sin(math.pi * j / 8) * 2.2) for j in range(1, 8)] + [(-2.2, 6.2)]
            prism(pts, 0.3, (cx, HALL_Y - 0.05, hz), 'Glow' if k % 3 != 1 else 'WoodD')
    bb(-36.5, 36.5, HALL_Y - 1.4, HALL_Y, hz + 9, hz + 10, 'StoneL')
    for k in range(18):     # upper windows
        x = -32 + k * 3.8
        bb(x - 0.6, x + 0.6, HALL_Y - 0.15, HALL_Y, hz + 11, hz + 13.4, 'Glow' if k % 3 else 'WoodD')
    prism([(-10, 0), (10, 0), (0, 12)], 72, (0, HALL_Y + 9, hz + 15), 'Roof', rot=(0, 0, math.pi / 2))
    for k in range(25):   # attic parapet: stepped crenels with small gables
        x = -36 + k * 3.0
        bb(x - 0.9, x + 0.9, HALL_Y - 0.4, HALL_Y + 0.6, hz + 15, hz + 17.6 + (0.8 if k % 2 else 0), 'RPlaster')
        if k % 2:
            prism([(-1.1, 0), (1.1, 0), (0, 1.4)], 1.0, (x, HALL_Y + 0.1, hz + 18.4), 'StoneL')
    for sx in (-38, 38):
        bb(sx - 3, sx + 3, HALL_Y - 1, HALL_Y + 6, hz - 2, hz + 24, 'StoneM')
        cyl(4.2, 9, (sx, HALL_Y + 2.5, hz + 24), 'Roof', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    # houses round the square (timber frame, lit windows)
    for (x, y, w, d, h, yaw) in ((-44, -10, 14, 12, 15, 0), (-44, 10, 14, 14, 17, 0), (-44, 32, 14, 12, 14, 0),
                                 (44, -8, 14, 12, 16, 0), (44, 14, 14, 14, 14, 0), (44, 36, 14, 12, 17, 0),
                                 (-20, -52, 16, 12, 15, 0), (8, -54, 14, 12, 16, 0), (30, -52, 14, 12, 14, 0)):
        z = plaza_z(x, y) - 1.0
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, 'RPlaster')
        for dz in (0.0, 8.5, h - 0.6):
            bb(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z + dz, z + dz + 0.6, 'Wood')
        for k in range(int(w // 3.5) + 1):
            xx = x - w / 2 + k * w / (w // 3.5)
            bb(xx - 0.3, xx + 0.3, y - d / 2 - 0.15, y + d / 2 + 0.15, z, z + h, 'Wood')
        for k in range(int(d // 3.5) + 1):
            yy = y - d / 2 + k * d / (d // 3.5)
            bb(x - w / 2 - 0.15, x + w / 2 + 0.15, yy - 0.3, yy + 0.3, z, z + h, 'Wood')
        ang = 0 if abs(x) > 30 else math.pi / 2
        pts = [(-(d if ang == 0 else w) / 2 - 1.5, 0.0), ((d if ang == 0 else w) / 2 + 1.5, 0.0),
               (0.0, (d if ang == 0 else w) * 0.8)]
        prism(pts, (w if ang == 0 else d) + 2.4, (x, y, z + h - 0.3), 'Roof', rot=(0, 0, math.pi / 2 if ang == 0 else 0))
        face_x = x - w / 2 - 0.2 if x > 0 else x + w / 2 + 0.2
        for zz in (z + 3.5, z + 11):
            if abs(x) > 30:
                for yy in (y - d / 4, y + d / 4):
                    if rr.random() < 0.6:
                        bb(face_x - 0.1, face_x + 0.1, yy - 1.0, yy + 1.0, zz, zz + 2.4, 'Glow')
            else:
                fy = y + d / 2 + 0.2
                for xx in (x - w / 4, x + w / 4):
                    if rr.random() < 0.6:
                        bb(xx - 1.0, xx + 1.0, fy - 0.1, fy + 0.1, zz, zz + 2.4, 'Glow')
    # far ground, hills and pines, mountains
    bm = bmesh.new()
    for i in range(-30, 30):
        for j in range(-30, 30):
            x0, y0 = i * 20.0, j * 20.0
            if -100 <= x0 < 100 and -80 <= y0 < 100:
                continue

            def fh(x, y):
                d = max(0.0, max(abs(x) - 100, y - 100, -80 - y))
                return plaza_z(x, y) - 1 + min(1, d / 60) * (12 * math.sin(0.013 * x + 1) * math.cos(0.011 * y) + 10)
            vs = [bm.verts.new((x, y, fh(x, y))) for x, y in ((x0, y0), (x0 + 20, y0), (x0 + 20, y0 + 20), (x0, y0 + 20))]
            bm.faces.new(vs)
    link(bm, 'RGrass')
    for i in range(70):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(120, 260)
        x, y = math.cos(a) * d, math.sin(a) * d + 40
        z = plaza_z(x, y) + 4
        hh = rr.uniform(18, 30)
        for k in range(3):
            cyl(hh * (0.22 - k * 0.05), hh * 0.38, (x, y, z + hh * (0.12 + k * 0.24)), 'RPine', segs=7, r2=0.0)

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
                                       (-900, -100, 260, 380), (900, -200, 260, 400), (-600, -700, 260, 420))):
        peak(x, y, r_, h, 500 + k * 17)
    # people (scale figures 5.5 studs): vendors in front of stalls and a few buyers
    figs = []
    for key in ('bread', 'cloth', 'fish', 'herbs', 'general'):
        x, y, yaw = SCENE[key]
        fx = x + math.cos(yaw - math.pi / 2) * 5.0
        fy = y + math.sin(yaw - math.pi / 2) * 5.0
        figs.append((fx, fy, ('AwIndigo', 'AwMadder', 'AwTeal', 'AwMoss', 'AwPlum')[len(figs) % 5]))
    figs += [(-3.5, 4.0, 'ClothA'), (2.0, 18.0, 'AwOchreD'), (-1.0, 30.0, 'ClothF'), (6.0, -3.0, 'ClothG')]
    for fx, fy, m in figs:
        if shot == 3 and math.hypot(fx - SCENE[os.environ.get('CLOSE', 'bread')][0],
                                    fy - SCENE[os.environ.get('CLOSE', 'bread')][1]) < 7:
            continue
        fz = plaza_z(fx, fy)
        cbox((1.6, 0.9, 2.0), (fx, fy, fz + 1.0), 'WoodD')
        cbox((1.8, 1.0, 1.9), (fx, fy, fz + 2.95), m)
        cbox((1.0, 1.0, 1.0), (fx, fy, fz + 4.4), 'RSkin')
    # render-only extra instances of the small props (linked copies of the kit nodes) to fill the square
    for key, (x, y, yaw) in (('barrels', (-17.0, 3.0, 1.2)), ('crates', (16.8, 21.5, -0.3)), ('apples', (-5.6, 14.5, 0.5)),
                             ('barrels', (17.0, 9.0, 2.0)), ('crates', (-16.5, 16.0, 1.4)), ('apples', (6.2, 25.0, 2.0)),
                             ('rack', (16.5, 33.5, 1.6)), ('board', (7.0, -13.0, -0.6))):
        src = EMPTIES[key]
        e = bpy.data.objects.new('copy_' + key, None)
        bpy.context.scene.collection.objects.link(e)
        e.location = (x, y, plaza_z(x, y))
        e.rotation_euler = (0, 0, yaw)
        for o in FINALS[key]:
            c = o.copy()
            bpy.context.scene.collection.objects.link(c)
            c.parent = e
    # render-only street lamps at the square corners (game has its own lamps)
    lamps = []
    for (x, y) in ((-24, -20), (24, -18), (-24, 50), (24, 52), (0, 56)):
        z = plaza_z(x, y)
        cyl(0.25, 10.0, (x, y, z), 'Metal', segs=6)
        cbox((0.7, 0.7, 1.0), (x, y, z + 10.5), 'Glow')
        cyl(0.6, 0.5, (x, y, z + 11.0), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
        lamps.append((x, y, z + 10.3))
    return lamps


def add_light(loc, e, color=WARM, size=0.6):
    ld = bpy.data.lights.new('pl', 'POINT')
    ld.energy = e
    ld.color = color
    ld.shadow_soft_size = size
    lo_ = bpy.data.objects.new('pl', ld)
    lo_.location = loc
    bpy.context.scene.collection.objects.link(lo_)


def render(shot):
    place_scene()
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
    world_gradient(world, '#1A2236', '#3A4A6A', 1.0)
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_end = 3000
    lamps = render_extras(shot)
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.2
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(78), 0, math.radians(-125))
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
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(2200, 2200, 1200), verts=bm.verts)
    link(bm, 'mist')
    IN = float(os.environ.get('IN', '1.0'))
    for node, p in KIT_LIGHTS:
        key = [k for n, k in NODES if n == node][0]
        e = EMPTIES[key]
        add_light(e.matrix_world @ Vector(p), 520 * IN, size=0.5)
    for p in lamps:
        add_light(p, 900 * IN, size=0.5)
    for k in range(4):      # arcade glow of the hall
        add_light((-24 + k * 16, HALL_Y - 2.0, plaza_z(0, HALL_Y) + 4.0), 700 * IN, size=2.0)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.6'))
    if shot == 1:      # eye level, from the bottom of the square looking up the stall lane to the hall
        # v03: from the left side of the lane, so the street faces of the east row read at 25-40 studs
        cam.location = (1.5, -25.0, plaza_z(1.5, -25.0) + 5.5)
        target = Vector((0.5, 10.0, plaza_z(0.5, 10) + 6.0))
        cam_d.lens = 22
    elif shot == 2:    # from above, 3/4
        cam.location = (36.0, -38.0, 44.0)
        target = Vector((-1.0, 14.0, 1.0))
        cam_d.lens = 26
    else:              # close-up: one stall
        key = os.environ.get('CLOSE', 'bread')
        x, y, yaw = SCENE[key]
        fx, fy = x + math.cos(yaw - math.pi / 2), y + math.sin(yaw - math.pi / 2)
        dx, dy = fx - x, fy - y
        cam.location = (x + dx * 12.5 + dy * 4.5, y + dy * 12.5 - dx * 4.5, plaza_z(x, y) + 5.4)
        target = Vector((x + dx * 0.8 + dy * 0.2, y + dy * 0.8 - dx * 0.2, plaza_z(x, y) + 4.9))
        cam_d.lens = 20
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        cam.location, target, cam_d.lens = tuple(v[:3]), Vector(v[3:6]), v[6]
    d = target - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (TAG, shot)))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if 'render' in sys.argv:
    render(int(sys.argv[sys.argv.index('render') + 1]))
