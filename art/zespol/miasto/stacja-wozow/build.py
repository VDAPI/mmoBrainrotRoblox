"""Wagon station by the stable (miasto.stacja-wozow, prefab city_wagonstation_01) for Vaelthorn, round R15.

Zoran Koniuszy (stablemaster) sends players by covered wagon to the outposts of the world. Two ideas:

v1 "Wiata Wozowa": an open timber shed 20 x 10 (four post pairs on stone shoes, knee braces to the plates and tie
   beams, king-post trusses, steep wooden-shingle roof with moss on the eaves, planked back wall). Two covered wagons
   (canvas on hoops, big spoked wheels with iron tyres) stand in the left bays with their tongues out to the yard;
   the right bay is the loading bay: crates, barrels, sacks, a spare wheel and a horse collar on the back wall.
   Outside: a signpost with 5 arrow boards on different heights and directions and a lantern ON the post top, a
   wooden trough with water, a haystack with a stack of bales, an empty timetable board with painted lines and its
   own little roof, a flagstone pad for the NPC (4 x 4) in front of the loading bay.
v2 "Brama Wozowa": a drive-through gate-shed: tall red-tile gable roof on four stone piers with timber posts, a
   half-timbered front gable (studs and edge braces only, no cross), one wagon driving out through the gate with
   its tongue on the road; a right lean-to with a raised loading ramp (deck, plank ramp, crates, barrels, sacks),
   a left lean-to with stacked bales, the timetable board fixed on the front of the left pier, the signpost with
   lantern at the front right, trough and haystack. NPC pad in front of the ramp.

Every output mesh is named `woz_<part>__<RobloxMaterial>` (one MeshPart per material). Front = Blender -Y, Z up,
1 unit = 1 stud, pivot = centre of the footprint at floor level (the model is re-centred before export).
No PointLights: lanterns glow as Neon only.

python3 art/zespol/miasto/stacja-wozow/build.py 1|2|3          -> v1.glb / v2.glb / v3.glb + triangle count
python3 art/zespol/miasto/stacja-wozow/build.py 1|2|3 render N -> also renders shot N (1..3, 4..10 = checks)
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = sys.argv[1] if len(sys.argv) > 1 else '1'
VERSION = 'v' + VAR
V3 = VAR == '3'      # v3 = v2 'Brama Wozowa' with the critic's fixes (wagon forward, gate lantern, tile rows)
rnd = random.Random(11 if VAR == '1' else 23)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, parts = {}, {}, {}
GROUP = []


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


# palette: docs/wyglad/STYL.md (direction C); canvas and straw muted, only the lantern cores are warm and bright
mat('StoneL', '#A7A49D', 'woz_kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'woz_kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'woz_kamien_ciemny__Slate', 0.95)
mat('StoneG', '#77756F', 'woz_kamien_brudny__Slate', 0.95)
mat('Wood', '#3B2A1F', 'woz_belki__Wood', 0.85)
mat('WoodD', '#2A1E16', 'woz_belki_ciemne__Wood', 0.9)
mat('WoodL', '#6B5440', 'woz_drewno_jasne__Wood', 0.85)
mat('WoodG', '#55493E', 'woz_drewno_stare__Wood', 0.9)        # weathered grey-brown (outdoor timber)
mat('Boards', '#4A3A2C', 'woz_deski__WoodPlanks', 0.85)
mat('BoardsD', '#35291F', 'woz_deski_ciemne__WoodPlanks', 0.88)
mat('Shingle', '#5A4335', 'woz_dach__RoofShingles', 0.92)
mat('ShingleD', '#463A33', 'woz_dach_listwy__RoofShingles', 0.94)
mat('Tile', '#7A3F2E', 'woz_dach__ClayRoofTiles', 0.85)
if V3:      # roof rows in three reds (lighter / mid / darker every 3-4 rows) and a dirty eave row
    mat('TileB', '#8C4A33', 'woz_dach_jasna__ClayRoofTiles', 0.85)
    mat('TileE', '#45291F', 'woz_dach_okap_brudny__ClayRoofTiles', 0.95)
mat('TileD', '#582D21', 'woz_dach_listwy__ClayRoofTiles', 0.9)
mat('RoofEdge', '#2C2119', 'woz_dach_okap__Wood', 0.95)
mat('Plaster', '#CFC7B6', 'woz_tynk__Plaster', 0.95)
mat('Grime', '#A69E8C', 'woz_tynk_brudny__Plaster', 0.97)
mat('Canvas', '#D8CCAC' if V3 else '#BDB39C', 'woz_plandeka__Fabric', 0.95)     # v3: broken cream
mat('CanvasD', '#B5A888' if V3 else '#9C927E', 'woz_plandeka_lata__Fabric', 0.97)
if V3:
    mat('CanvasG', '#7E715B', 'woz_plandeka_brud__Fabric', 0.98)    # dirty band along the bottom of the canvas
    mat('StrawH', '#8A7043', 'woz_sloma_stog__Fabric', 0.97)       # haystack: browner, older straw
    mat('StrawHD', '#6A5434', 'woz_sloma_stog_ciemna__Fabric', 0.98)
mat('Dark', '#15130F', 'woz_wnetrze__SmoothPlastic', 1.0)
mat('Metal', '#1E1E22', 'woz_metal__SmoothPlastic', 0.55, 0.3)
mat('Iron', '#4A4D52', 'woz_zelazo__SmoothPlastic', 0.5, 0.5)
mat('Leather', '#4B3A35', 'woz_skora__Fabric', 0.75)
mat('Rope', '#7A6A4E', 'woz_lina__Fabric', 0.95)
mat('Twine', '#8A6E45', 'woz_sznurek__Fabric', 0.95)
mat('Sack', '#8C7C62', 'woz_worki__Fabric', 0.97)
mat('StrawA', '#BFA76A', 'woz_sloma__Fabric', 0.95)
mat('StrawB', '#A38C52', 'woz_sloma_ciemna__Fabric', 0.95)
mat('StrawC', '#8A7546', 'woz_sloma_stara__Fabric', 0.97)
mat('StrawL', '#D3C18C', 'woz_sloma_jasna__Fabric', 0.95)
mat('Hay', '#8E8A55', 'woz_siano__Grass', 0.97)
mat('Water', '#17585F', 'woz_woda__Glass', 0.08)
mat('Earth', '#5F5242', 'woz_ziemia__Ground', 1.0)
mat('Mud', '#4A3F32', 'woz_bloto__Mud', 1.0)
mat('Cobble', '#7E7B76', 'woz_bruk__Cobblestone', 0.95)
mat('Moss', '#3F6136', 'woz_mech__Grass', 1.0)
mat('Paint', '#CFC7B6', 'woz_farba__SmoothPlastic', 0.9)
mat('Ink', '#2A2420', 'woz_napis__SmoothPlastic', 0.9)
mat('Gold', '#C9A050', 'woz_zloto__SmoothPlastic', 0.35, 0.8)
mat('Flame', '#FFB35C', 'woz_swiatlo__Neon', 0.5, 0.0, '#FFB35C', 3.0)


def link(bm, m, name='p'):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts[m].append(o)
    for g in GROUP:
        g.append(o)
    return o


class group:
    """Objects created inside get M applied on exit (build in a local frame, then place)."""

    def __init__(self, loc=(0, 0, 0), yaw=0.0):
        self.M = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
        self.objs = []

    def __enter__(self):
        GROUP.append(self.objs)
        return self

    def __exit__(self, *a):
        assert GROUP[-1] is self.objs
        GROUP.pop()
        for o in self.objs:
            o.matrix_world = self.M @ o.matrix_world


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


def torus(R, r, loc, m, seg=12, ring=4, rot=(0, 0, 0), a0=0.0, a1=2 * math.pi, flat=1.0):
    """Torus (or an open arc a0..a1) in the local XY plane; flat scales the tube across the plane."""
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
    bmesh.ops.triangulate(bm, faces=bm.faces)
    xform(bm, loc, rot)
    return link(bm, m)


def lathe(profile, loc, m, segs=8, jitter=0.0, seed=0, top=True, rot=(0, 0, 0)):
    """Surface of revolution from [(r, z)] bottom-up; top=True closes the top with a fan."""
    rr = random.Random(seed)
    bm = bmesh.new()
    rings = []
    for i, (r, z) in enumerate(profile):
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            j = 1.0 + (rr.uniform(-jitter, jitter) if jitter and r > 0.05 else 0.0)
            ring.append(bm.verts.new((r * j * math.cos(a), r * j * math.sin(a), z + (rr.uniform(-jitter, jitter) * r * 0.5 if jitter else 0))))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            q = (k + 1) % segs
            bm.faces.new((r0[k], r0[q], r1[q], r1[k]))
    if top:
        bm.faces.new(rings[-1])
    bmesh.ops.triangulate(bm, faces=bm.faces)
    xform(bm, loc, rot)
    return link(bm, m)


def seg_between(p0, p1, r, m, segs=5, r2=None, caps=True):
    d = Vector(p1) - Vector(p0)
    o = cyl(r, d.length, (0, 0, 0), m, segs=segs, r2=r2, caps=caps)
    o.matrix_world = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o


def beam3(p0, p1, w, h, m, drop=(), roll=0.0):
    """Square beam between two points (w across, h vertical-ish); drop=('-x', '+x') removes the end faces."""
    d = Vector(p1) - Vector(p0)
    c = (Vector(p0) + Vector(p1)) / 2
    yaw = math.atan2(d.y, d.x)
    pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
    return cbox((d.length, w, h), tuple(c), m, rot=(roll, pitch, yaw), drop=drop)


ENDS = ('-x', '+x')


def blades(bm, x, y, z, n, rr, spread=0.4, hmin=0.3, hmax=0.8, lean=0.6):
    for _ in range(n):
        a = rr.uniform(0, 6.283)
        px, py = x + rr.uniform(-spread, spread), y + rr.uniform(-spread, spread)
        h = rr.uniform(hmin, hmax)
        w = rr.uniform(0.04, 0.08)
        dx, dy = math.cos(a), math.sin(a)
        l = rr.uniform(0.2, lean)
        v = [bm.verts.new((px - dy * w, py + dx * w, z)), bm.verts.new((px + dy * w, py - dx * w, z)),
             bm.verts.new((px + dx * l, py + dy * l, z + h))]
        bm.faces.new(v)


# ================================================================ props
def wheel(c, R, spokes, yaw, tyre=True):
    """Spoked wheel in the plane across the axle; the axle runs along local x (rotated by yaw); c = hub centre."""
    rot = (0, math.pi / 2, yaw)
    torus(R - 0.16, 0.16, c, 'Wood', seg=10, ring=3, rot=rot, flat=1.2)
    if tyre:
        torus(R - 0.01, 0.07, c, 'Iron', seg=10, ring=3, rot=rot, flat=2.2)
    ax = Vector((math.cos(yaw), math.sin(yaw), 0))
    side = Vector((-math.sin(yaw), math.cos(yaw), 0))
    C = Vector(c)
    seg_between(C - ax * 0.32, C + ax * 0.32, 0.27, 'WoodD', segs=6)
    seg_between(C + ax * 0.3, C + ax * 0.42, 0.16, 'Iron', segs=4)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + 0.15
        dvec = side * math.cos(a) + Vector((0, 0, math.sin(a)))
        beam3(C + dvec * 0.22, C + dvec * (R - 0.24), 0.11, 0.13, 'Wood', drop=ENDS)


def wagon(x, y, yaw, seed, tongue='ground', barrel=False, load=()):
    """Covered wagon built in a local frame (front = local -y, ground z = 0) and placed at (x, y) turned by yaw."""
    rr = random.Random(seed)
    with group((x, y, 0), yaw):
        # running gear: rear axle (big wheels) and front axle on a turning bolster
        RB, RF = 1.6, 1.2
        yb, yf = 2.35, -2.35
        for sg in (-1, 1):
            wheel((sg * 1.9, yb, RB), RB, 8, 0.0)
            wheel((sg * 1.9, yf, RF), RF, 6, 0.0, tyre=False)
        beam3((-2.0, yb, RB), (2.0, yb, RB), 0.28, 0.3, 'WoodD', drop=ENDS)
        beam3((-2.0, yf, RF), (2.0, yf, RF), 0.28, 0.3, 'WoodD', drop=ENDS)
        bb(-1.0, 1.0, yf - 0.3, yf + 0.3, RF + 0.15, 2.0, 'Wood', drop=('-z',))
        bb(-1.0, 1.0, yb - 0.3, yb + 0.3, RB + 0.15, 2.0, 'Wood', drop=('-z',))
        # bed and sides (sides lean out a touch)
        bb(-1.55, 1.55, -3.5, 3.5, 2.0, 2.22, 'BoardsD')
        for sg in (-1, 1):
            cbox((0.16, 7.0, 1.05), (sg * 1.52, 0, 2.72), 'Boards', rot=(0, sg * 0.06, 0))
            bb(sg * 1.52 - 0.12, sg * 1.52 + 0.12, -3.55, 3.55, 2.05, 2.28, 'WoodD', drop=('-z',))   # rub rail
            for ly in (-3.3, 0.0, 3.3):                     # stakes under the hoops
                cbox((0.2, 0.2, 1.0), (sg * 1.66, ly, 2.48), 'Wood', rot=(0, sg * 0.06, 0), drop=('-z', '+z'))
        bb(-1.52, 1.52, 3.42, 3.58, 2.2, 3.2, 'Boards')     # tailboard
        bb(-1.52, 1.52, -3.58, -3.42, 2.2, 3.0, 'Boards')   # front board
        # canvas on five hoops: hoop rows and sagging rows between them
        rx, rz, z0 = 1.66, 2.75, 3.05
        hoops = [(-3.25, 1.10, -0.45), (-1.62, 1.0, 0.0), (0.0, 1.0, 0.0), (1.62, 1.0, 0.0), (3.3, 1.08, 0.4)]
        rows = []
        for i, (hy, sc, lean) in enumerate(hoops):
            rows.append((hy, sc, lean, True))   # noqa
            if i < len(hoops) - 1:
                ny, nsc, nl = hoops[i + 1]
                rows.append(((hy + ny) / 2, (sc + nsc) / 2 * 0.93, (lean + nl) / 2 * 0.5, False))
        NS = 8
        grid = []
        bm = bmesh.new()
        bmd = bmesh.new()
        bmg = bmesh.new()
        for (ry, sc, lean, hoop) in rows:
            row = []
            for k in range(NS + 1):
                t = math.pi * k / NS
                wob = 0.0 if hoop else rr.uniform(-0.04, 0.04)
                p = (rx * sc * math.cos(t), ry + lean * math.sin(t), z0 + rz * sc * math.sin(t) + wob)
                row.append(p)
            grid.append(row)
        patches = {(2, 2), (2, 3), (5, 5), (6, 1)}
        canvas_v = {}

        def V(b, key, p):
            d = canvas_v.setdefault(id(b), {})
            if key not in d:
                d[key] = b.verts.new(p)
            return d[key]
        for i in range(len(grid) - 1):
            for k in range(NS):
                tgt = bmd if (i, k) in patches else bm
                if V3 and k in (0, NS - 1):
                    tgt = bmg
                q = [V(tgt, (i, k), grid[i][k]), V(tgt, (i + 1, k), grid[i + 1][k]),
                     V(tgt, (i + 1, k + 1), grid[i + 1][k + 1]), V(tgt, (i, k + 1), grid[i][k + 1])]
                tgt.faces.new(q)
        # puckered end caps (front: gathered round a dark oval opening, back: almost closed)
        for end, cy, cz, sgn in ((0, grid[0][0][1] + 0.55, z0 + 1.45, -1), (len(grid) - 1, grid[-1][0][1] - 0.5, z0 + 1.0, 1)):
            ring = [V(bm, (end, k), grid[end][k]) for k in range(NS + 1)]
            cv = bm.verts.new((0, cy, cz))
            for k in range(NS + 1):
                a, b = ring[k], ring[(k + 1) % (NS + 1)]
                bm.faces.new((a, b, cv) if sgn < 0 else (b, a, cv))
        link(bm, 'Canvas')
        link(bmd, 'CanvasD')
        if V3:
            link(bmg, 'CanvasG')
        else:
            bmg.free()
        # dark openings
        for cy, rxo, rzo, sgn in ((grid[0][0][1] + 0.42, 0.62, 0.72, -1), (grid[-1][0][1] - 0.32, 0.3, 0.35, 1)):
            bm = bmesh.new()
            vs = [bm.verts.new((rxo * math.cos(2 * math.pi * k / 8), cy, z0 + (1.45 if sgn < 0 else 1.05) + rzo * math.sin(2 * math.pi * k / 8)))
                  for k in range(8)]
            f = bm.faces.new(vs if sgn > 0 else vs[::-1])
            bmesh.ops.triangulate(bm, faces=[f])
            link(bm, 'Dark')
        # wooden ribs over the canvas on the hoop rows (outer face + two sides)
        bm = bmesh.new()
        for (ry, sc, lean, hoop) in rows[2:-2]:
            if not hoop:
                continue
            prev = None
            for k in range(NS + 1):
                t = math.pi * k / NS
                p = Vector((rx * sc * math.cos(t), ry + lean * math.sin(t), z0 + rz * sc * math.sin(t)))
                n = Vector((math.cos(t) / (rx * sc), 0, math.sin(t) / (rz * sc))).normalized()
                yv = Vector((0, 0.11, 0))
                sec = [bm.verts.new(p + n * 0.01 - yv), bm.verts.new(p + n * 0.13 - yv),
                       bm.verts.new(p + n * 0.13 + yv), bm.verts.new(p + n * 0.01 + yv)]
                if prev:
                    for j in (1,):
                        bm.faces.new((prev[j], sec[j], sec[j + 1], prev[j + 1]))
                prev = sec
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        link(bm, 'WoodD')
        # driver's bench and footboard
        bb(-1.4, 1.4, -3.75, -3.15, 3.5, 3.7, 'WoodL')
        for sx in (-1.2, 1.2):
            bb(sx - 0.1, sx + 0.1, -3.55, -3.35, 2.9, 3.5, 'Wood', drop=('-z', '+z'))
        cbox((2.6, 0.9, 0.12), (0, -4.0, 2.5), 'Boards', rot=(0.5, 0, 0))
        # tongue
        if tongue == 'ground':
            beam3((0, yf + 0.2, RF), (0.3, yf - 6.3, 0.35), 0.26, 0.3, 'Wood')
            cbox((0.6, 0.5, 0.25), (0.32, yf - 6.1, 0.12), 'StoneG', rot=(0, 0, 0.3))
        else:      # tongue raised, leaning on the front board
            beam3((0, yf + 0.2, RF), (0.0, yf - 1.4, 7.2), 0.26, 0.3, 'Wood')
        # water barrel lashed to the side
        if barrel:
            lathe([(0.42, 0), (0.5, 0.45), (0.42, 0.9)], (0, 0, 0), 'BoardsD', segs=7, rot=(0, math.pi / 2, 0))
            parts['BoardsD'][-1].matrix_world = Matrix.Translation((2.05, -1.5, 2.75)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ \
                Matrix.Translation((0, 0, 0))
            cbox((0.06, 0.9, 1.1), (1.9, -1.05, 2.75), 'Rope', drop=('-x', '+x'))
        # toolbox under the bed, a bucket hanging from the rear axle (on a short hook, close to the wheel)
        bb(-0.6, 0.6, -1.2, 0.2, 1.3, 1.78, 'BoardsD', drop=('+z',))
        for lx, ly, lz, s, yw in load:
            crate(lx, ly, lz, s, yw)


def crate(x, y, z, s=1.2, yaw=0.0):
    """Plank crate: body, four corner posts and one horizontal band (never an X or + on a face)."""
    c, sn = math.cos(yaw), math.sin(yaw)
    cbox((s, s, s * 0.85), (x, y, z + s * 0.425), 'Boards', rot=(0, 0, yaw))
    cbox((s + 0.06, s + 0.06, 0.16), (x, y, z + s * 0.5), 'WoodD', rot=(0, 0, yaw), drop=('-z', '+z'))
    for sx in (-1, 1):
        for sy in (-1, 1):
            lx, ly = sx * (s / 2 - 0.05), sy * (s / 2 - 0.05)
            cbox((0.16, 0.16, s * 0.85), (x + lx * c - ly * sn, y + lx * sn + ly * c, z + s * 0.425), 'WoodD',
                 rot=(0, 0, yaw), drop=('-z', '+z'))


def barrel(x, y, z, s=1.0, seed=0, lid=True):
    rr = random.Random(seed)
    m = rr.choice(('Boards', 'BoardsD', 'Boards'))
    lathe([(0.52 * s, 0), (0.63 * s, 0.7 * s), (0.52 * s, 1.4 * s)], (x, y, z), m, segs=8, rot=(0, 0, rr.uniform(0, 1)))
    for hz, hr in ((0.22, 0.575), (1.18, 0.575)):
        cyl(hr * s, 0.1 * s, (x, y, z + hz * s), 'Metal', segs=8, caps=False, rot=(0, 0, 0.2))
    if lid:
        cyl(0.47 * s, 0.05, (x, y, z + 1.4 * s - 0.02), 'BoardsD', segs=8, bottom=False)


def sack(x, y, z, seed, s=1.0, lie=False):
    rr = random.Random(seed)
    if lie:
        ico(0.55 * s, (x, y, z + 0.32 * s), 'Sack', sub=1, scale=(1.5, 0.95, 0.62), jitter=0.12, seed=seed)
    else:
        ico(0.55 * s, (x, y, z + 0.62 * s), 'Sack', sub=1, scale=(1.0, 0.85, 1.25), jitter=0.12, seed=seed,
            cut=-0.45)
        cyl(0.2 * s, 0.3 * s, (x + rr.uniform(-0.05, 0.05), y, z + 1.25 * s), 'Twine', segs=5, r2=0.05 * s, caps=False)


DARKER = {'StrawL': 'StrawA', 'StrawA': 'StrawB', 'StrawB': 'StrawC', 'StrawC': 'StrawC'}


def bale(c, yaw=0.0, size=(2.4, 1.3, 1.1), seed=0, tone=None):
    """Pressed bale: sharp block, lighter top, darker ends, two twine bands."""
    rr = random.Random(seed)
    sx, sy, sz = size
    m = tone or rr.choice(('StrawA', 'StrawA', 'StrawB'))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bm.normal_update()
    top = bm.copy()
    ends = bm.copy()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.95 or abs(f.normal.x) > 0.95 or f.normal.z < -0.95],
                     context='FACES')
    bmesh.ops.delete(top, geom=[f for f in top.faces if f.normal.z <= 0.95], context='FACES')
    bmesh.ops.delete(ends, geom=[f for f in ends.faces if abs(f.normal.x) <= 0.95], context='FACES')
    for b_ in (bm, top, ends):
        xform(b_, (c[0], c[1], c[2] + sz / 2), (0, 0, yaw))
    link(bm, m)
    link(top, 'StrawL')
    link(ends, DARKER[m])
    for fx in (-0.27, 0.27):
        cbox((0.12, sy + 0.05, sz + 0.05), (0, 0, 0), 'Twine', drop=('-x', '+x', '-z'))
        o = parts['Twine'][-1]
        o.matrix_world = Matrix.Translation((c[0], c[1], c[2] + sz / 2)) @ Matrix.Rotation(yaw, 4, 'Z') @ \
            Matrix.Translation((fx * sx, 0, 0.0))


def bale_stack(x, y, z, yaw, rows, seed, size=(2.4, 1.3, 1.1)):
    rr = random.Random(seed)
    c, s = math.cos(yaw), math.sin(yaw)
    k = 0
    for level, (cnt, off) in enumerate(rows):
        for i in range(cnt):
            ly = (i - (cnt - 1) / 2) * (size[1] + 0.05) + off
            lx = rr.uniform(-0.12, 0.12)
            px, py = x + lx * c - ly * s, y + lx * s + ly * c
            bale((px, py, z + level * (size[2] - 0.02)), yaw + rr.uniform(-0.06, 0.06), size, seed * 31 + k)
            k += 1


def haystack(x, y, seed, r=2.7, h=5.6):
    """Field haystack: bulging dome round a pole, darker weathered skirt, loose blades at the foot."""
    prof = [(r * 0.92, 0.0), (r * 1.05, h * 0.22), (r * 0.98, h * 0.48), (r * 0.72, h * 0.7), (r * 0.36, h * 0.88),
            (0.08, h)]
    sa, sb = ('StrawH', 'StrawHD') if V3 else ('StrawB', 'StrawC')
    lathe(prof, (x, y, 0), sa, segs=10, jitter=0.06, seed=seed, top=True)
    lathe([(r * 0.95, 0.0), (r * 1.08, h * 0.12), (r * 1.06, h * 0.2)], (x, y, -0.02), sb, segs=10, jitter=0.05,
          seed=seed + 1, top=False)
    seg_between((x + 0.05, y, h - 0.6), (x + 0.12, y - 0.05, h + 1.3), 0.11, 'WoodG', segs=5)
    bm = bmesh.new()
    rr = random.Random(seed)
    for k in range(10):
        a = 2 * math.pi * k / 10 + rr.uniform(-0.2, 0.2)
        blades(bm, x + math.cos(a) * r * 1.1, y + math.sin(a) * r * 1.1, 0.0, 2, rr, spread=0.3, hmin=0.3, hmax=0.6)
    link(bm, sa)
    # hay cap on top (lighter, fresh; v3: the stack's own darker straw)
    lathe([(r * 0.5, h * 0.8), (r * 0.25, h * 0.93), (0.1, h * 1.0)], (x, y, 0.03), sb if V3 else 'Hay', segs=8, jitter=0.05,
          seed=seed + 2, top=True)


def trough(x, y, yaw, l=3.6, w=1.2, h=1.05):
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, lz)
    cbox((l, w, 0.15), P(0, 0, 0.35), 'BoardsD', rot=(0, 0, yaw))
    for sg in (-1, 1):
        cbox((l, 0.16, h - 0.25), P(0, sg * (w / 2 - 0.08), 0.25 + (h - 0.25) / 2), 'Boards', rot=(0, 0, yaw + sg * 0.01))
        cbox((0.16, w, h - 0.25), P(sg * (l / 2 - 0.08), 0, 0.25 + (h - 0.25) / 2), 'Boards', rot=(0, 0, yaw))
        for sy in (-1, 1):
            cbox((0.24, 0.24, 0.45), P(sg * (l / 2 - 0.35), sy * (w / 2 - 0.15), 0.2), 'WoodD', rot=(0, 0, yaw),
                 drop=('-z', '+z'))
        cbox((0.12, w + 0.06, h - 0.2), P(sg * (l / 2 - 0.5), 0, 0.25 + (h - 0.2) / 2), 'Metal', rot=(0, 0, yaw),
             drop=('-x', '+x', '-z'))
    cbox((l - 0.32, w - 0.32, 0.02), P(0, 0, h - 0.2), 'Water', rot=(0, 0, yaw), drop=('-z',))
    cbox((l * 0.5, 0.3, 0.1), P(-l * 0.1, -w / 2 - 0.05, 0.05), 'Moss', rot=(0, 0, yaw), drop=('-z',))
    # puddle and a bucket beside
    cyl(0.95, 0.03, P(l * 0.3, -w / 2 - 0.9, -0.01), 'Mud', segs=7, bottom=False, rot=(0, 0, 0.4))
    bucket(*P(-l / 2 - 0.6, -0.5, 0.0)[:2])


def bucket(x, y, z=0.0):
    cyl(0.4, 0.78, (x, y, z), 'Boards', segs=8, r2=0.5, bottom=False)
    for hz, r_ in ((0.12, 0.43), (0.58, 0.49)):
        cyl(r_, 0.08, (x, y, z + hz), 'Metal', segs=8, caps=False)
    torus(0.48, 0.03, (x, y, z + 0.78), 'Metal', seg=4, ring=3, a0=0, a1=math.pi, rot=(math.pi / 2 - 0.3, 0, 0.6))


def lantern(x, y, z, s=1.0):
    """Standing iron lantern: base plate, glowing core, four corner posts, pyramid hood and a ring on top."""
    cbox((0.8 * s, 0.8 * s, 0.14 * s), (x, y, z + 0.07 * s), 'Metal')
    cbox((0.56 * s, 0.56 * s, 0.82 * s), (x, y, z + 0.55 * s), 'Flame')
    for sx in (-1, 1):
        for sy in (-1, 1):
            cbox((0.09 * s, 0.09 * s, 0.84 * s), (x + sx * 0.31 * s, y + sy * 0.31 * s, z + 0.55 * s), 'Metal',
                 drop=('+z', '-z'))
    cyl(0.6 * s, 0.5 * s, (x, y, z + 0.96 * s), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    cyl(0.09 * s, 0.22 * s, (x, y, z + 1.4 * s), 'Metal', segs=4, r2=0.04 * s, bottom=False)


def stone_foot(x, y, w, h, seed, m='StoneM'):
    rr = random.Random(seed)
    cyl(w * 0.62, h, (x, y, -0.1), m, segs=6, r2=w * 0.5, rot=(rr.uniform(-0.03, 0.03), 0, rr.uniform(0, 1)), bottom=False)


def arrow_board(base, yaw, L, pitch, seed):
    """One arrow board fixed to the post side: dark plank, pale painted field, ink letter strokes, iron strap."""
    rr = random.Random(seed)
    M = Matrix.Translation(base) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-pitch, 4, 'Y')
    h, t = 0.62, 0.14
    objs = []
    pts = [(0.2, -h / 2), (L - 0.42, -h / 2), (L, 0.0), (L - 0.42, h / 2), (0.2, h / 2)]
    objs.append(prism(pts, t, (0, 0, 0), 'WoodG'))
    for sg in (-1, 1):
        yy = sg * (t / 2 + 0.008)
        bm = bmesh.new()
        inner = [(0.36, -h / 2 + 0.08), (L - 0.47, -h / 2 + 0.08), (L - 0.14, 0.0), (L - 0.47, h / 2 - 0.08),
                 (0.36, h / 2 - 0.08)]
        vs = [bm.verts.new((u, yy, v)) for u, v in inner]
        f = bm.faces.new(vs if sg < 0 else vs[::-1])  # R45: outward (the game drew the boards without them)
        bmesh.ops.triangulate(bm, faces=[f])
        objs.append(link(bm, 'Paint'))
        bm = bmesh.new()
        n = 3 if L > 2.3 else 2
        for k in range(n):
            x0 = 0.5 + k * (L - 1.2) / n
            wl = (L - 1.2) / n * rr.uniform(0.55, 0.8)
            q = [(x0, yy + sg * 0.005, -0.08), (x0 + wl, yy + sg * 0.005, -0.08), (x0 + wl, yy + sg * 0.005, 0.08),
                 (x0, yy + sg * 0.005, 0.08)]
            vs = [bm.verts.new(p) for p in q]
            bm.faces.new(vs if sg < 0 else vs[::-1])
        objs.append(link(bm, 'Ink'))
    objs.append(cbox((0.12, t + 0.06, h + 0.08), (0.36, 0, 0), 'Metal', drop=('-z', '+z')))
    for o in objs:
        o.matrix_world = M @ o.matrix_world


def signpost(x, y, boards, top=9.2, seed=3):
    """Leaning timber post on a rough stone foot; arrow boards on different heights, each to its own side (never two
    on one height, never opposite neighbours, so no cross from any side); a lantern standing ON the post top."""
    rr = random.Random(seed)
    stone_foot(x, y, 1.6, 0.6, seed, 'StoneD')
    stone_foot(x + 0.95, y - 0.6, 0.75, 0.4, seed + 1, 'StoneG')
    cbox((0.7, 0.45, 0.1), (x - 0.55, y - 0.55, 0.52), 'Moss', drop=('-z',), rot=(0, 0, 0.3))
    lean = Vector((0.05, 0.035, 0)) / 9.0
    tp = Vector((x, y, 0)) + lean * top + Vector((0, 0, top))
    beam3((x, y, 0.3), tuple(tp), 0.5, 0.5, 'Wood', roll=0.0)
    cbox((0.58, 0.58, 0.16), (x, y, 0.95), 'Metal', drop=('-z', '+z'))
    for z, yawd, L, pitchd in boards:
        p = Vector((x, y, 0)) + lean * z + Vector((0, 0, z))
        a = math.radians(yawd)
        arrow_board(tuple(p + Vector((math.cos(a), math.sin(a), 0)) * 0.05), a, L, math.radians(pitchd), seed + int(z * 10))
    # cap block with four short braces (all round, so the top reads as a heavy lamp seat, not an arm)
    cbox((1.25, 1.25, 0.2), tuple(tp + Vector((0, 0, 0.08))), 'WoodD', rot=(0, 0, 0.1))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2 + 0.1
        d = Vector((math.cos(a), math.sin(a), 0))
        beam3(tuple(tp + d * 0.22 + Vector((0, 0, -0.7))), tuple(tp + d * 0.5 + Vector((0, 0, -0.02))), 0.13, 0.13,
              'Wood', drop=ENDS)
    lantern(tp.x, tp.y, tp.z + 0.18, 1.15)
    return tp


def timetable(x, y, yaw, w=3.4, h=2.3, z0=2.3, legs=True, roof=True, seed=5):
    """Empty timetable board: dark framed board, a header band and painted horizontal lines with short row marks
    (no vertical divider, so no grid crosses); a little two-slab roof right on the board; a gold horseshoe."""
    rr = random.Random(seed)
    with group((x, y, 0), yaw):
        if legs:
            for sx in (-1, 1):
                cbox((0.36, 0.36, z0 + h + 0.35), (sx * (w / 2 + 0.05), 0.05, (z0 + h + 0.35) / 2 - 0.1), 'Wood',
                     rot=(0, 0, rr.uniform(-0.04, 0.04)))
        bb(-w / 2, w / 2, -0.06, 0.12, z0, z0 + h, 'BoardsD')
        for zz in (z0 - 0.05, z0 + h - 0.12):
            bb(-w / 2 - 0.12, w / 2 + 0.12, -0.14, 0.12, zz, zz + 0.17, 'Wood')
        for sx in (-1, 1):
            bb(sx * w / 2 - 0.1, sx * w / 2 + 0.1, -0.14, 0.12, z0, z0 + h, 'Wood', drop=('-z', '+z'))
        # header band (painted) and the lines
        F = ('+y', '-x', '+x', '-z', '+z')
        bb(-w / 2 + 0.25, w / 2 - 0.25, -0.09, -0.06, z0 + h - 0.55, z0 + h - 0.3, 'Paint', drop=F)
        n = 5
        for k in range(n):
            zz = z0 + 0.25 + k * (h - 0.9) / (n - 1)
            x1 = w / 2 - 0.3 - rr.uniform(0.0, 0.5)
            bb(-w / 2 + 0.6, x1, -0.09, -0.06, zz, zz + 0.06, 'Paint', drop=F)
            bb(-w / 2 + 0.25, -w / 2 + 0.45, -0.09, -0.06, zz - 0.02, zz + 0.1, 'Paint', drop=F)
        torus(0.2, 0.05, (0, -0.12, z0 + h + 0.12), 'Gold', seg=6, ring=3, a0=math.radians(-50),
              a1=math.radians(230), rot=(math.pi / 2, 0, 0), flat=0.7)
        if roof:
            zt = z0 + h + 0.25
            for sg in (-1, 1):
                cbox((w + 0.9, 0.85, 0.12), (0, sg * 0.32, zt + 0.22), 'Shingle' if VAR == '1' else 'Tile',
                     rot=(-sg * 0.6, 0, 0))
            cbox((w + 1.0, 0.2, 0.2), (0, 0.0, zt + 0.5), 'RoofEdge', drop=ENDS)


def flag_pad(x, y, seed):
    """4 x 4 flagstone pad for the NPC (flush, slightly sunk at the edges)."""
    rr = random.Random(seed)
    for i in range(3):
        for j in range(3):
            if rr.random() < 0.12:
                continue
            m = rr.choice(('StoneG', 'StoneD', 'StoneG') if V3 else ('StoneM', 'StoneG', 'StoneL', 'StoneM'))
            cx, cy = x - 1.33 + i * 1.33 + rr.uniform(-0.05, 0.05), y - 1.33 + j * 1.33 + rr.uniform(-0.05, 0.05)
            cbox((1.22, 1.2, 0.16), (cx, cy, 0.02), m, rot=(0, 0, rr.uniform(-0.06, 0.06)), drop=('-z',))


def ruts(x, y0, y1, seed, w=0.55, track=1.9):
    rr = random.Random(seed)
    for sg in (-1, 1):
        y = y0
        while y > y1:
            l = rr.uniform(2.0, 3.2)
            cbox((w, l, 0.04), (x + sg * track + rr.uniform(-0.08, 0.08), y - l / 2, 0.01), 'Mud',
                 rot=(0, 0, rr.uniform(-0.04, 0.04)), drop=('-z', '-x', '+x', '-y', '+y'))
            y -= l + rr.uniform(0.2, 0.6)


def straw_litter(x0, x1, y0, y1, n, seed, z=0.06):
    rr = random.Random(seed)
    bm = bmesh.new()
    for _ in range(n):
        px, py = rr.uniform(x0, x1), rr.uniform(y0, y1)
        a = rr.uniform(0, 6.28)
        l = rr.uniform(0.35, 0.8)
        dx, dy = math.cos(a) * l, math.sin(a) * l
        v = [bm.verts.new((px - dy * 0.08, py + dx * 0.08, z)), bm.verts.new((px + dx, py + dy, z + rr.uniform(0.0, 0.1))),
             bm.verts.new((px + dy * 0.08, py - dx * 0.08, z))]
        bm.faces.new(v)
    link(bm, 'StrawB')


def horse_collar(x, y, z, yaw):
    torus(0.75, 0.24, (x, y, z), 'Leather', seg=8, ring=3, rot=(math.pi / 2, 0, yaw), flat=1.0)
    cbox((0.3, 0.3, 0.3), (x, y - 0.1, z + 0.95), 'Iron', rot=(0, 0, yaw), drop=('+y',))


def rope_coil(x, y, z, yaw):
    torus(0.42, 0.09, (x, y + 0.08, z - 0.4), 'Rope', seg=8, ring=3, rot=(math.pi / 2, 0, yaw))
    cyl(0.07, 0.4, (x, y - 0.1, z - 0.02), 'WoodD', segs=5, rot=(math.pi / 2, 0, 0))


# ================================================================ roofs and frames
def gable_roof_x(x0, x1, yc, half, z_wall, pitch, over, seed, m='Shingle', ms='ShingleD', courses=5, moss=False,
                 rows=None):
    """Gable roof with the ridge along X: thick slabs, batten courses, dark eave and verge boards, ridge cap, moss
    on the eaves; the ridge sags a little (old timber)."""
    rr = random.Random(seed)
    tp = math.tan(pitch)
    Lx = x1 - x0
    xm = (x0 + x1) / 2
    zr = z_wall + 0.45 + half * tp
    for sg in (-1, 1):
        a = pitch if sg < 0 else -pitch
        up = Vector((0, -sg * math.cos(pitch), math.sin(pitch)))
        nrm = Vector((0, sg * math.sin(pitch), math.cos(pitch)))
        eave = Vector((xm, yc + sg * (half + over), z_wall + 0.45 - over * tp))
        ridge = Vector((xm, yc, zr))
        Ls = (ridge - eave).length + 0.3
        c = (eave + ridge) / 2 + up * 0.15 - nrm * 0.22
        o = cbox((Lx, Ls, 0.45), tuple(c), m, rot=(a, 0, 0))
        for v in o.data.vertices:      # sag the middle of the slab a touch
            v.co.z -= 0.08 * (1 - (2 * v.co.x / Lx) ** 2) * (0.6 + 0.4 * (v.co.y * -sg / Ls + 0.5))
        if rows:       # coloured tile rows from the eave up, thin dark gaps of the slab between them
            n = len(rows)
            step = (Ls - 0.45) / n
            for k, rm in enumerate(rows):
                p = eave + up * (0.05 + (k + 0.5) * step) + nrm * (0.07 + 0.012 * (k % 2))
                cbox((Lx + 0.06, step - 0.07, 0.16), tuple(p), rm, rot=(a + rr.uniform(-0.012, 0.012), 0, 0), drop=('-z',))
        else:
            for k in range(courses):
                p = eave + up * (0.9 + k * (Ls - 1.5) / (courses - 0.4)) + nrm * 0.05
                cbox((Lx + 0.06, 0.38, 0.2), tuple(p), ms, rot=(a + rr.uniform(-0.02, 0.02), 0, 0), drop=('-z',))
        cbox((Lx + 0.15, 0.4, 0.7), tuple(eave + nrm * -0.12), 'RoofEdge', rot=(a, 0, 0))
        for xb in (x0 - 0.05, x1 + 0.05):
            beam3((xb, eave.y + sg * 0.15, eave.z - 0.2), (xb, yc, zr + 0.08), 0.32, 0.7, 'Wood')
        if moss:
            for k in range(3):
                px = rr.uniform(x0 + 1.5, x1 - 1.5)
                p = eave + up * rr.uniform(0.5, 1.1) + nrm * 0.02
                r_ = rr.uniform(0.5, 0.9)
                cyl(r_, 0.1, (px, p.y, p.z), 'Moss', segs=6, rot=(a, 0, rr.uniform(0, 1)), bottom=False)
    cbox((Lx + 0.4, 0.75, 0.75), (xm, yc, zr + 0.02), 'RoofEdge', rot=(math.pi / 4, 0, 0))
    return zr


def roof_y(fn, *a, **k):
    """Build a roof along X and turn it to run along Y (ridge along Y)."""
    with group((0, 0, 0), math.pi / 2):
        return fn(*a, **k)


def truss(x, yc, half, z_wall, pitch, m='Wood', king=True):
    """Tie beam on the plates, two principal rafters under the roof, king post and two struts (no cross)."""
    tp = math.tan(pitch)
    zt = z_wall - 0.1
    zr = z_wall + 0.45 + half * tp - 0.55
    beam3((x, yc - half - 0.15, zt), (x, yc + half + 0.15, zt), 0.55, 0.65, m)
    zl = z_wall + 0.45
    for sg in (-1, 1):      # principal rafters kept 0.85 under the roof line (never through the slab)
        beam3((x, yc + sg * (half + 0.3), zl - 0.3 * tp - 0.85), (x, yc, zl + half * tp - 0.85), 0.5, 0.55, 'WoodD')
    if king:
        beam3((x, yc, zt + 0.3), (x, yc, zr - 0.1), 0.5, 0.5, m, drop=ENDS)
        for sg in (-1, 1):
            beam3((x, yc, zt + 0.9), (x, yc + sg * half * 0.5, zl + half * 0.5 * tp - 0.95), 0.32, 0.36, 'WoodD', drop=ENDS)


def knee(p, d, L=1.7, m='WoodD'):
    """Knee brace from a post (p = point on the post below the beam) diagonally up along direction d to the beam."""
    p = Vector(p)
    d = Vector((d[0], d[1], 0)).normalized()
    beam3(tuple(p + Vector((0, 0, -L))), tuple(p + d * L + Vector((0, 0, 0.12))), 0.32, 0.36, m, drop=ENDS)


def board_wall_x(x0, x1, y, z0, z1, seed, step=1.05, th=0.2, m='Boards'):
    """Vertical board wall along X at y (face -y): slab plus proud battens and a weathered darker foot."""
    rr = random.Random(seed)
    bb(x0, x1, y, y + th, z0, z1, m)
    x = x0 + step / 2
    while x < x1 - 0.2:
        h1 = z1 - rr.uniform(0.0, 0.1)
        bb(x - 0.09, x + 0.09, y - 0.07, y, z0, h1, 'BoardsD', drop=('+y', '-z', '+z'))
        x += step * rr.uniform(0.9, 1.15)
    bb(x0, x1, y - 0.04, y, z0, z0 + 0.7, 'Mud', drop=('+y',))


def board_wall_y(x, y0, y1, z0, z1, seed, step=1.05, th=0.2, sgn=1, m='Boards'):
    """Vertical board wall along Y at x, facing +x (sgn=1) or -x."""
    rr = random.Random(seed)
    bb(x - th / 2, x + th / 2, y0, y1, z0, z1, m)
    y = y0 + step / 2
    xf = x + sgn * th / 2
    while y < y1 - 0.2:
        bb(min(xf, xf + sgn * 0.07), max(xf, xf + sgn * 0.07), y - 0.09, y + 0.09, z0, z1 - rr.uniform(0, 0.1), 'BoardsD',
           drop=('-z', '+z'))
        y += step * rr.uniform(0.9, 1.15)
    bb(min(xf, xf + sgn * 0.04), max(xf, xf + sgn * 0.04), y0, y1, z0, z0 + 0.7, 'Mud', drop=('-z', '+z'))


# ================================================================ v1: open timber shed with two wagons
def build_v1():
    SP = (12.2, -11.4)
    XS = [-10.0, -3.5, 3.0, 9.5]          # post rows (three bays: two wagons, one loading bay)
    YF, YB = -4.6, 4.6
    ZW = 8.6
    PITCH = math.radians(44)
    # floor: packed earth with a timber sill at the front, straw litter, wheel ruts out to the yard
    bb(-10.8, 10.3, -5.2, 5.4, -0.35, 0.05, 'Earth', drop=('-z',))
    bb(-10.8, 10.3, -5.45, -5.05, -0.3, 0.12, 'WoodD', drop=('-z',))
    straw_litter(-10, 9.5, -4.5, 4.5, 26, 4)
    ruts(-0.25, -5.5, -13.0, 47)
    _sec('floor')
    # posts on stone shoes, plates, knee braces
    for i, x in enumerate(XS):
        for j, y in enumerate((YF, YB)):
            stone_foot(x, y, 1.3, 0.75, 10 + i * 2 + j, 'StoneD' if (i + j) % 2 else 'StoneM')
            cbox((0.78, 0.78, ZW - 0.4), (x + rnd.uniform(-0.04, 0.04), y, (ZW - 0.4) / 2 + 0.6), 'Wood',
                 rot=(rnd.uniform(-0.012, 0.012), rnd.uniform(-0.012, 0.012), 0), drop=('-z', '+z'))
    for y in (YF, YB):
        beam3((XS[0] - 1.3, y, ZW + 0.05), (XS[-1] + 1.3, y, ZW - 0.05), 0.85, 0.85, 'Wood')
        for i, x in enumerate(XS):
            for d in (-1, 1):
                if (i == 0 and d < 0) or (i == len(XS) - 1 and d > 0):
                    continue
                knee((x + d * 0.39, y, ZW - 0.45), (d, 0, 1))
    for i, x in enumerate(XS):
        truss(x, 0.0, YB, ZW, PITCH)
        for y, d in ((YF, 1), (YB, -1)):
            knee((x, y + d * 0.39, ZW - 0.45), (0, d, 1), L=1.4)
    _sec('frame')
    zr = gable_roof_x(XS[0] - 1.9, XS[-1] + 1.9, 0.0, YB, ZW, PITCH, 1.9, 21)
    # purlin ends showing on the gables
    for x in (XS[0] - 1.9, XS[-1] + 1.9):
        for t in (0.45,):
            for sg in (-1, 1):
                bb(x - 0.35 if x < 0 else x - 0.05, x + 0.05 if x < 0 else x + 0.35, sg * YB * t - 0.25, sg * YB * t + 0.25,
                   ZW + 0.45 + YB * (1 - t) * math.tan(PITCH) - 0.95, ZW + 0.45 + YB * (1 - t) * math.tan(PITCH) - 0.45, 'WoodD')
    _sec('roof')
    # back wall (boards) and the low planked end wall of the loading bay
    board_wall_x(XS[0] - 0.4, XS[-1] + 0.4, YB + 0.42, 0.0, ZW - 0.45, 31)
    board_wall_y(XS[-1] + 0.42, YF + 0.4, YB + 0.4, 0.0, 3.4, 32, sgn=1)
    bb(XS[-1] + 0.3, XS[-1] + 0.6, YF + 0.4, YB + 0.4, 3.35, 3.6, 'WoodD')
    _sec('walls')
    # wagons
    wagon(-8.6, -9.6, -0.95, 1, tongue='ground', barrel=True)
    wagon(-0.25, 0.45, 0.04, 2, tongue='ground', load=())
    _sec('wagons')
    # loading bay: crates, barrels, sacks, spare wheel, horse collar and rope on the back wall
    crate(4.4, 3.4, 0.05, 1.4, 0.08)
    crate(5.9, 3.5, 0.05, 1.3, -0.1)
    crate(4.5, 3.35, 1.25, 1.15, 0.3)
    crate(8.0, -2.4, 0.05, 1.2, 0.5)
    barrel(7.8, 3.3, 0.05, 1.0, 1)
    barrel(8.3, 1.9, 0.05, 1.0, 2)
    barrel(6.9, 2.1, 0.05, 0.95, 3, lid=False)
    barrel(4.9, -3.4, 0.05, 0.9, 4)
    sack(6.2, -3.2, 0.05, 7)
    sack(5.5, -2.5, 0.05, 8, lie=True)
    sack(7.0, -1.2, 0.05, 9)
    # spare wheel leaning on the back wall
    o0 = len(parts['Wood'])
    with group((2.0, YB - 0.05, 0), 0.0):
        with group((0, 0, 0), 0.0) as g:
            wheel((0, 0, 0), 1.55, 6, 0.0, tyre=False)
        for o in g.objs:
            o.matrix_world = Matrix.Translation((0, -0.45, 1.5)) @ Matrix.Rotation(-0.25, 4, 'X') @ \
                Matrix.Rotation(math.pi / 2, 4, 'Z') @ o.matrix_world
    horse_collar(6.4, YB + 0.15, 5.3, 0.0)
    rope_coil(8.2, YB + 0.2, 5.6, 0.0)
    straw_litter(3.5, 9.2, -4.3, 4.3, 12, 7)
    _sec('loading bay')
    # outside: signpost (left front), trough and bucket (left side), haystack and bales (right side),
    # timetable next to the NPC pad, lanterns
    tp = signpost(SP[0], SP[1], [(7.25, 30, 3.0, 6), (6.35, 150, 2.8, -4), (5.45, 262, 2.5, 3), (4.55, 12, 2.3, -6),
                                (3.65, 128, 2.1, 4)], top=9.0)
    trough(-13.4, -1.0, math.pi / 2)
    haystack(13.6, 1.9, 41)
    bale_stack(12.8, -3.2, 0.0, 0.0, [(3, 0.0), (2, 0.1)], 7)
    bale((14.2, -6.4, 0.0), 0.5, seed=99)
    timetable(9.9, -7.6, -0.18)
    flag_pad(5.2, -9.0, 77)
    NPC['stablemaster'] = (5.2, -9.0, 0.0)
    # lantern seated on a bracket shelf on the front post of the loading bay (shelf + strut, nothing hangs)
    px, py = XS[2], YF - 0.39
    bb(px - 0.45, px + 0.45, py - 1.0, py, 5.9, 6.1, 'WoodD')
    beam3((px, py - 0.05, 4.7), (px, py - 0.85, 5.95), 0.18, 0.2, 'WoodD', drop=ENDS)
    lantern(px, py - 0.55, 6.1, 0.85)
    px = XS[0]
    bb(px - 0.45, px + 0.45, py - 1.0, py, 5.9, 6.1, 'WoodD')
    beam3((px, py - 0.05, 4.7), (px, py - 0.85, 5.95), 0.18, 0.2, 'WoodD', drop=ENDS)
    lantern(px, py - 0.55, 6.1, 0.85)
    _sec('yard')
    return {
        1: ((15.0, -34.0, 11.0), (-1.0, -1.0, 4.0), 30),
        2: ((-31.0, 9.0, 9.5), (0.0, -1.0, 4.5), 30),
        3: ((SP[0] - 9.0, SP[1] - 15.0, 6.0), (SP[0] - 1.2, SP[1], 5.4), 34),
        4: ((SP[0], SP[1] - 22.0, 6.0), (SP[0], SP[1], 5.5), 45),    # signpost from the front
        5: ((SP[0] + 22.0, SP[1], 6.0), (SP[0], SP[1], 5.5), 45),    # signpost from the side
        6: ((SP[0] - 22.0, SP[1] - 3.0, 6.0), (SP[0], SP[1], 5.5), 45),    # signpost from the other side
        7: ((0.0, -40.0, 6.0), (0.0, 0.0, 5.0), 32),          # straight front (crosses in the frame?)
    }


# ================================================================ v2: drive-through gate shed with a ramp
def pier(x, y, w, h, seed):
    """Stone pier: courses of rough blocks in three tones, darker foot course, light cap stone."""
    rr = random.Random(seed)
    z = 0.0
    c = 0
    while z < h - 0.1:
        ch = min(rr.uniform(0.65, 0.85), h - z)
        m = 'StoneD' if c == 0 else rr.choice(('StoneM', 'StoneG', 'StoneM', 'StoneL'))
        if c % 2 == 0:
            cbox((w + 0.06, w * 0.5, ch - 0.04), (x, y - w * 0.25, z + ch / 2), m, rot=(0, 0, rr.uniform(-0.02, 0.02)))
            cbox((w + 0.02, w * 0.5, ch - 0.04), (x, y + w * 0.25, z + ch / 2),
                 rr.choice(('StoneM', 'StoneG', 'StoneL')) if c else 'StoneD', rot=(0, 0, rr.uniform(-0.02, 0.02)))
        else:
            cbox((w * 0.5, w + 0.06, ch - 0.04), (x - w * 0.25, y, z + ch / 2), m, rot=(0, 0, rr.uniform(-0.02, 0.02)))
            cbox((w * 0.5, w + 0.02, ch - 0.04), (x + w * 0.25, y, z + ch / 2), rr.choice(('StoneM', 'StoneG', 'StoneL')),
                 rot=(0, 0, rr.uniform(-0.02, 0.02)))
        # mortar core (so no gap ever shows light)
        z += ch
        c += 1
    bb(x - w / 2 + 0.05, x + w / 2 - 0.05, y - w / 2 + 0.05, y + w / 2 - 0.05, 0.0, h, 'StoneD', drop=('-z', '+z'))
    cbox((w + 0.35, w + 0.35, 0.35), (x, y, h + 0.17), 'StoneL', bevel=0.07)
    cbox((0.5, 0.08, h * 0.45), (x + w * 0.2, y - w / 2 - 0.05, h * 0.55 - (0.5 if V3 else 0.0)), 'StoneD',
         drop=('+y', '-z', '+z'))  # streak (v3: 0.5 lower)
    cbox((w + 0.1, w + 0.1, 0.18), (x, y, 0.05), 'Moss', drop=('-z',))


def build_v2():
    HX = 4.0             # half width of the passage (posts at x = +-HX)
    YF, YB = -6.0, 6.0
    ZP = 3.2             # pier height
    ZW = 10.2            # plate height
    PITCH = math.radians(52)
    # v3 tile rows from the eave: dirty eave row, then mid/light reds with a darker row every 3-4 rows
    ROWS_GATE = ['TileE', 'Tile', 'TileB', 'Tile', 'TileD', 'TileB', 'Tile', 'TileB', 'TileD', 'Tile', 'TileB']
    ROWS_LEAN = ['TileE', 'Tile', 'TileB', 'TileD', 'Tile', 'TileB', 'Tile']
    # roadway: cobbles through the gate, ruts
    bb(-HX + 0.2, HX - 0.2, -10.0 if V3 else -7.5, 7.5, -0.3, 0.04, 'Cobble', drop=('-z',))
    ruts(0.0, -6.0, -14.0, 3, track=1.9)
    ruts(0.0, 13.5, 6.5, 4, track=1.9)
    straw_litter(-HX, HX, -6, 6, 16, 4)
    _sec('floor')
    # four stone piers with timber posts, intermediate posts on shoes
    for i, x in enumerate((-HX, HX)):
        for j, y in enumerate((YF, YB)):
            pier(x, y, 1.7, ZP, 60 + i * 2 + j)
            cbox((0.85, 0.85, ZW - ZP - 0.1), (x, y, ZP + 0.35 + (ZW - ZP - 0.35) / 2), 'Wood', drop=('-z', '+z'))
        stone_foot(x, 0.0, 1.2, 0.7, 70 + i, 'StoneM')
        cbox((0.75, 0.75, ZW - 0.55), (x, 0.0, (ZW - 0.55) / 2 + 0.55), 'Wood', drop=('-z', '+z'))
    for x in (-HX, HX):
        beam3((x, YF - 1.4, ZW + 0.05), (x, YB + 1.4, ZW - 0.05), 0.9, 0.9, 'Wood')
        for y in (YF, 0.0, YB):
            for d in (-1, 1):
                if (y == YF and d < 0) or (y == YB and d > 0):
                    continue
                knee((x, y + d * 0.42, ZW - 0.45), (0, d, 1), L=1.6)
    # cross ties with knee braces at the gate openings (portal frames), trusses
    with group((0, 0, 0), math.pi / 2):
        for y in (YF, 0.0, YB):
            truss(y, 0.0, HX, ZW, PITCH, king=(y == 0.0))
    for y in (YF, YB):
        for x, d in ((-HX, 1), (HX, -1)):
            knee((x + d * 0.42, y, ZW - 0.45), (d, 0, 1), L=1.8)
    _sec('frame')
    # front and back gables: half-timbered (plaster infill, studs, edge braces only), carved bargeboards
    tp = math.tan(PITCH)
    zt = ZW + 0.2
    zr = ZW + 0.45 + HX * tp
    gw = HX - 0.3 / tp                  # gable half width at its foot: stays 0.55 under the roof slab
    for y, sg in ((YF - 0.35, -1), (YB + 0.35, 1)):
        apex = zr - 0.55
        prism([(-gw, zt), (gw, zt), (0.0, apex)], 0.3, (0, y + sg * 0.05, 0), 'Plaster')
        bb(-gw + 0.1, gw - 0.1, y + sg * 0.05 - 0.17, y + sg * 0.05 + 0.17, zt, zt + 0.8, 'Grime')
        yo = y + sg * 0.25
        for xs in (-2.5, -1.0, 1.0, 2.5):        # studs (two either side of the centre, no centre post)
            ztop = ZW + 0.45 + (HX - abs(xs)) * tp - 0.62
            beam3((xs, yo, zt), (xs, yo, ztop), 0.4, 0.22, 'Wood', drop=ENDS)
        beam3((-gw, yo, zt + 0.15), (gw, yo, zt + 0.15), 0.45, 0.22, 'Wood')   # sill
        for sx in (-1, 1):       # edge braces from the corners up to the outer studs (like / \, never X)
            beam3((sx * (gw - 0.35), yo, zt + 0.35), (sx * 2.5, yo, zt + 1.35), 0.32, 0.2, 'WoodD', drop=ENDS)
        # gable vent: small dark louvred opening at the top between the inner studs
        bb(-0.75, 0.75, yo - 0.12, yo + 0.12, zt + 2.6, zt + 3.4, 'Dark')
        for k in range(3):
            cbox((1.5, 0.14, 0.1), (0, yo + sg * 0.08, zt + 2.7 + k * 0.27), 'WoodD', rot=(sg * 0.6, 0, 0))
        if sg < 0:      # gold horseshoe on the front gable over the gate
            torus(0.5, 0.11, (0, yo - 0.12, zt + 1.35), 'Gold', seg=8, ring=3, a0=math.radians(-55),
                  a1=math.radians(235), rot=(math.pi / 2, 0, 0), flat=0.7)
    with group((0, 0, 0), math.pi / 2):
        gable_roof_x(YF - 1.6, YB + 1.6, 0.0, HX, ZW, PITCH, 2.0, 81, m='TileD' if V3 else 'Tile', ms='TileD', courses=6,
                     rows=ROWS_GATE if V3 else None)
    _sec('gate roof')
    # right lean-to: loading ramp; left lean-to: bales
    LW = 6.0
    for sg in (-1, 1):
        xo = sg * (HX + LW)
        for y in (YF + 0.5, 0.0, YB - 0.5):
            stone_foot(xo, y, 1.0, 0.6, 90 + int(y) + sg, 'StoneM')
            cbox((0.65, 0.65, 5.4), (xo, y, 3.0), 'Wood', drop=('-z', '+z'))
        beam3((xo, YF - 0.3, 5.7), (xo, YB + 0.3, 5.7), 0.7, 0.7, 'Wood')
        for y in (YF + 0.5, 0.0, YB - 0.5):
            for d in (-1, 1):
                if (y == YF + 0.5 and d < 0) or (y == YB - 0.5 and d > 0):
                    continue
                knee((xo, y + d * 0.33, 5.35), (0, d, 1), L=1.2)
            beam3((sg * HX, y, 7.6), (xo + sg * 0.3, y, 5.75), 0.5, 0.55, 'WoodD')        # rafters/ties
        # mono-pitch tile roof
        z_in, z_out = 8.2, 5.95
        over = 1.4
        ang = math.atan2(z_in - z_out, LW)
        L = math.hypot(LW + over, z_in - z_out + over * math.tan(ang))
        cxr = sg * (HX + (LW + over) / 2 + 0.1)
        czr = (z_in + z_out - over * math.tan(ang)) / 2 + 0.3
        cbox((L, YB - YF + 2.2, 0.4), (cxr, 0.0, czr), 'TileD' if V3 else 'Tile', rot=(0, sg * ang, 0))
        if V3:
            n = len(ROWS_LEAN)
            for k, rm in enumerate(ROWS_LEAN):         # k = 0 at the eave
                t = 1.0 - (k + 0.5) / n * 0.97
                px = sg * (HX + 0.3 + t * (LW + over))
                pz = z_in - t * (LW + over) * math.tan(ang) + 0.47 + 0.012 * (k % 2)
                cbox(((LW + over) / n / math.cos(ang) - 0.07, YB - YF + 2.25, 0.16), (px, 0.0, pz), rm,
                     rot=(0, sg * ang, 0), drop=('-z',))
        else:
            for k in range(4):
                t = 0.12 + k * 0.24
                px = sg * (HX + 0.3 + t * (LW + over))
                pz = z_in - t * (LW + over) * math.tan(ang) + 0.5
                cbox((0.36, YB - YF + 2.25, 0.18), (px, 0.0, pz), 'TileD', rot=(0, sg * ang, 0), drop=('-z',))
        cbox((0.45, YB - YF + 2.3, 0.65), (sg * (HX + LW + over), 0.0, z_out - over * math.tan(ang) + 0.2), 'RoofEdge',
             rot=(0, sg * ang, 0))
        # back wall of the lean-to
        if sg > 0:
            board_wall_x(HX + 0.5, HX + LW + 0.3, YB + 0.3, 0.0, 5.4, 95)
        else:
            board_wall_x(-HX - LW - 0.3, -HX - 0.5, YB + 0.3, 0.0, 5.4, 96)
    _sec('lean-tos')
    # loading ramp (right): plank deck on posts, sloped plank ramp to the front, kerb, goods
    X0, X1, DZ = HX + 0.6, HX + LW - 0.4, 1.6
    bb(X0, X1, -4.2, YB - 0.2, DZ - 0.25, DZ, 'Boards')
    bb(X0, X1, -4.2, YB - 0.2, 0.0, DZ - 0.25, 'BoardsD', drop=('-z',))
    for x in (X0 + 0.15, X1 - 0.15):
        bb(x - 0.15, x + 0.15, -4.35, YB - 0.1, DZ, DZ + 0.3, 'WoodD')
    for k in range(6):
        y = -4.0 + k * 1.8
        bb(X0 - 0.06, X0, y - 0.12, y + 0.12, 0.0, DZ - 0.25, 'Wood', drop=('-z', '+z', '+x'))
    ang = math.atan2(DZ, 4.2)
    cbox((3.0, math.hypot(4.2, DZ), 0.2), ((X0 + X1) / 2 + 0.3, -4.2 - 2.1, DZ / 2 - 0.05), 'Boards', rot=(-ang, 0, 0))
    for k in range(5):
        y = -4.5 - k * 0.8
        z = DZ - (k * 0.8 + 0.3) * math.tan(ang)
        bb((X0 + X1) / 2 - 1.2, (X0 + X1) / 2 + 1.8, y - 0.07, y + 0.07, z + 0.02, z + 0.12, 'WoodD', drop=('-z',))
    crate(X0 + 1.2, 3.8, DZ, 1.4, 0.1)
    crate(X0 + 2.8, 4.1, DZ, 1.2, -0.15)
    crate(X0 + 1.3, 3.7, DZ + 1.2, 1.1, 0.35)
    barrel(X1 - 0.8, 4.0, DZ, 1.0, 11)
    barrel(X1 - 0.9, 2.4, DZ, 0.95, 12, lid=False)
    sack(X0 + 1.0, 1.6, DZ, 13)
    sack(X0 + 2.0, 1.2, DZ, 14, lie=True)
    sack(X0 + 1.6, -1.0, DZ, 15)
    crate(X1 - 1.0, -2.6, DZ, 1.2, 0.4)
    _sec('ramp')
    # left lean-to: bales stacked 3-2-1 and a few loose; horse collar and rope on the wall
    bale_stack(-HX - 3.2, 3.6, 0.0, math.pi / 2, [(2, 0.0), (2, 0.2), (1, 0.1)], 5)
    bale_stack(-HX - 3.2, 1.0, 0.0, math.pi / 2, [(2, 0.0), (1, 0.4)], 6)
    bale((-HX - 2.0, -2.2, 0.0), 0.3, seed=50)
    straw_litter(-HX - LW + 0.5, -HX - 0.5, -5, 5, 14, 9)
    horse_collar(-HX - 1.6, YB + 0.15, 4.2, 0.0)
    rope_coil(-HX - 5.0, YB + 0.2, 4.5, 0.0)
    barrel(-HX - 5.0, -3.8, 0.0, 1.0, 16)
    bucket(-HX - 4.0, -4.6)
    _sec('bales')
    # the wagon driving out through the gate
    WY = -6.4 if V3 else -3.6       # v3: 2.8 further out, front wheels and tongue clear of the front piers
    wagon(0.0, WY, 0.0, 3, tongue='ground', barrel=True, load=())
    _sec('wagon')
    # yard: signpost at the front right, timetable on the left pier front, trough, haystack, NPC pad
    tp = signpost(13.4, -9.4, [(7.25, 150, 3.0, 6), (6.35, 30, 2.8, -4), (5.45, 278, 2.5, 3), (4.55, 168, 2.3, -6),
                               (3.65, 52, 2.1, 4)], top=9.0)
    TS = 1.3 if V3 else 1.0          # v3: timetable 30% larger
    with group((-HX, YF - 0.9, 0), 0.0):
        timetable(0.0, 0.0, 0.0, w=2.6 * TS, h=1.9 * TS, z0=2.2 if V3 else 2.6, legs=False, roof=False)
        bb(-1.2 * TS, 1.2 * TS, 0.08, 0.06 + 0.06, 2.3 if V3 else 2.7, 4.5 if V3 else 4.3, 'Metal', drop=('-z', '+z'))
    for x in ((HX,) if V3 else (-HX, HX)):   # lanterns standing on the front pier caps (the cap is the seat)
        lantern(x, YF - 0.75, ZP + 0.35, 0.95)
    if V3:      # one lantern fixed under the gate tie beam: wooden saddle block on the beam, two iron straps
        zb = ZW - 0.1 - 0.33          # underside of the tie beam
        bb(-0.45, 0.45, YF - 0.3, YF + 0.3, zb - 0.3, zb, 'WoodD', drop=('+z',))
        s = 0.9
        zl = zb - 0.3 - 1.62 * s
        lantern(0.0, YF, zl, s)
        for sx in (-1, 1):
            bb(sx * 0.4 - 0.05, sx * 0.4 + 0.05, YF - 0.06, YF + 0.06, zl, zb - 0.3, 'Iron', drop=('+z', '-z'))
            bb(min(sx * 0.4, sx * 0.3), max(sx * 0.4, sx * 0.3), YF - 0.06, YF + 0.06, zl, zl + 0.1, 'Iron', drop=('+z',))
    trough(-13.0, -3.0, math.pi / 2)
    haystack(-14.2, 4.2, 42, r=2.6, h=5.4 * (0.8 if V3 else 1.0))     # v3: 20% flatter
    if V3:      # bales at the foot of the stack
        bale((-11.0, 2.0, 0.0), 1.25, seed=61, tone='StrawB')
        bale((-13.7, 0.55, 0.0), 0.12, seed=62, tone='StrawB')
        bale((-13.3, 0.75, 1.08), 0.32, seed=63, tone='StrawA')
    flag_pad(7.3, -9.8, 78)
    NPC['stablemaster'] = (7.3, -9.8, 0.0)
    _sec('yard')
    return {
        1: ((22.0, -33.0, 11.0), (0.0, -1.5, 5.0), 30),
        2: ((-27.0, 22.0, 15.0), (0.0, 0.5, 5.0), 30),
        3: ((4.0, -25.0, 6.5), (11.5, -9.0, 5.4), 34),
        4: ((13.4, -31.0, 6.0), (13.4, -9.4, 5.5), 45),
        5: ((35.0, -9.4, 6.0), (13.4, -9.4, 5.5), 45),
        6: ((13.4 - 8.0, -31.0, 6.0), (13.4, -9.4, 5.5), 45),
        7: ((0.0, -40.0, 7.0), (0.0, 0.0, 6.0), 32),
        8: ((3.0, -19.0, 4.5), (0.0, -6.0, 7.0), 40),     # gate lantern and wagon front close-up
        9: ((-25.0, -9.0, 5.0), (-13.5, 1.5, 2.0), 38),    # haystack, bales, trough
        10: ((2.0, -20.0, 6.0), (7.3, -9.8, 0.5), 40),    # NPC pad and ramp
    }


# ================================================================ build, join, export
NPC = {}
CAMS = (build_v1 if VAR == '1' else build_v2)()
_sec('end')

bpy.context.view_layer.update()
# re-centre: pivot = centre of the footprint at floor level
allv = [o.matrix_world @ v.co for vs in parts.values() for o in vs for v in o.data.vertices]
cx = (min(v.x for v in allv) + max(v.x for v in allv)) / 2
cy = (min(v.y for v in allv) + max(v.y for v in allv)) / 2
SHIFT = Vector((-round(cx, 1), -round(cy, 1), 0))
for vs in parts.values():
    for o in vs:
        o.matrix_world = Matrix.Translation(SHIFT) @ o.matrix_world
CAMS = {k: (tuple(Vector(a) + SHIFT), tuple(Vector(b) + SHIFT), c) for k, (a, b, c) in CAMS.items()}
NPC = {k: tuple(round(t, 1) for t in (Vector(v) + SHIFT)) for k, v in NPC.items()}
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
    print('SECTION %-30s %6d' % (a, tb - ta))
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 1) for x in lo], [round(x, 1) for x in hi])
print('SHIFT', tuple(SHIFT))
print('NPC', NPC)

for o in bpy.data.objects:
    o.select_set(o in finals)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)


# ================================================================ render (direction C: cool dusk), render-only extras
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
    mat('RHouse', '#CFC7B6', 'x', 0.95)
    mat('RGrass', '#557A45', 'x', 0.97)
    mat('RTall', '#4E7040', 'x', 0.9)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    mat('RRoof', '#343B47', 'x', 0.9)
    mat('RGlow', '#FFB35C', 'x', 0.5, 0.0, '#FFB35C', 3.0)
    bm = bmesh.new()
    step = 6.0
    for i in range(-30, 30):
        for j in range(-30, 30):
            x0, y0 = i * step, j * step

            def h(x, y):
                dist = max(0.0, max(abs(x) - 22, abs(y) - 16))
                return -0.06 + min(1.0, dist / 30) * (2.5 * math.sin(0.05 * x + 0.7) * math.cos(0.045 * y) +
                                                      0.1 * max(0.0, y - 20))
            vs = [bm.verts.new((x, y, h(x, y))) for x, y in ((x0, y0), (x0 + step, y0), (x0 + step, y0 + step),
                                                               (x0, y0 + step))]
            bm.faces.new(vs)
    link(bm, 'RGrass')
    # trampled yard round the station
    bm = bmesh.new()
    ring = [bm.verts.new((19.5 * math.cos(a) * (1 + 0.08 * math.sin(3 * a)), 14.5 * math.sin(a) * (1 + 0.06 * math.cos(5 * a)), -0.03))
            for a in (2 * math.pi * k / 24 for k in range(24))]
    bm.faces.new(ring)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    link(bm, 'Earth')
    bb(-160, 160, -24.0, -17.0, -0.06, -0.01, 'Cobble')
    bm = bmesh.new()
    n = 0
    while n < 1800:
        x, y = rr.uniform(-60, 60), rr.uniform(-16.5, 50)
        if (x / 21) ** 2 + (y / 16) ** 2 < 1.0:
            continue
        for k in range(3):
            a = rr.uniform(0, 6.28)
            hh = rr.uniform(0.7, 1.6)
            w = rr.uniform(0.12, 0.22)
            ox, oy = math.cos(a) * 0.25, math.sin(a) * 0.25
            px, py = -math.sin(a) * w, math.cos(a) * w
            v = [bm.verts.new((x + px, y + py, -0.1)), bm.verts.new((x - px, y - py, -0.1)),
                 bm.verts.new((x + ox * 2.5, y + oy * 2.5, hh))]
            bm.faces.new(v)
        n += 1
    link(bm, 'RTall')
    for (x, y, w, d, hh) in ((-52, 14, 14, 14, 14), (52, 16, 14, 16, 13), (-40, -46, 18, 12, 14), (6, -52, 16, 12, 16),
                             (44, -46, 14, 12, 13), (14, 46, 18, 12, 15), (-22, 50, 14, 12, 13)):
        z = -0.1
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + hh, 'RHouse')
        for dz in (0.0, hh - 0.6):
            bb(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z + dz, z + dz + 0.6, 'Wood')
        for k in range(int(w // 4) + 1):
            xx = x - w / 2 + k * w / (w // 4)
            bb(xx - 0.3, xx + 0.3, y - d / 2 - 0.15, y + d / 2 + 0.15, z, z + hh, 'Wood')
        prism([(-d / 2 - 1.5, 0.0), (d / 2 + 1.5, 0.0), (0.0, d * 0.75)], w + 2.4, (x, y, z + hh - 1.2), 'RRoof',
              rot=(0, 0, math.pi / 2))
        for fy in (y - d / 2 - 0.2, y + d / 2 + 0.2):
            for xx in (x - w / 4, x + w / 4):
                for zz in (z + 3.5, z + hh * 0.62):
                    if rr.random() < 0.65:
                        bb(xx - 1.1, xx + 1.1, fy - 0.1, fy + 0.1, zz, zz + 2.6, 'RGlow')
    for i in range(46):
        x, y = rr.uniform(-90, 90), rr.uniform(22, 90)
        if abs(x) < 24 and y < 42:
            continue
        z = -0.1 + 0.1 * max(0.0, y - 20)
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
                                       (300, -800, 300, 520), (-200, -900, 280, 460))):
        peak(x, y, r_, h, 500 + k * 17)


def render(shot):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '28'))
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
    if shot <= 3 or shot == 7:
        render_extras()
    else:      # check shots: plain light background for the silhouette
        world_gradient(world, '#C9D2E0', '#E4E8EE', 1.0)
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = float(os.environ.get('SUN', '2.4'))
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(74), 0, math.radians(float(os.environ.get('SUNZ', '-40'))))
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.8
    fill_d.color = (0.55, 0.62, 0.85)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(25), 0, math.radians(150))
    if shot <= 3:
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
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.95'))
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
