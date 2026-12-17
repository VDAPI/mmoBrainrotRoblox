"""City stable (miasto.stajnia) for Vaelthorn, round R07, two versions A and B. One walk-in model each.

Owner (voice note): today the stable is only fences and logs; he wants a real stable with a proper stable atmosphere
and better-made hay bales and sheaves. The stablemaster (mounts) and the pet trainer stand in front of it.

A "Stajnia pod Podkowa": classic half-timbered stable hall (dark beams #3B2A1F on plaster #CFC7B6) on a tall stone
plinth, steep slate gable roof with low eaves and shingle courses, a cross gable over the big sliding barn door with
the hayloft door, a hoist beam, pulley and a hanging bale. Inside: a cobbled aisle (walkable, door to door), four open
stalls along the back wall with half doors, mangers, hay racks, water buckets, straw bedding, name boards and
horseshoes; tack corner with saddles and bridles on pegs; hayloft over the stalls with stacked bales and a ladder.
East: a paddock with a post-and-rail fence, gate, stone trough, round hay feeder and a tethering rail. Front yard:
cart with bales, a stack of bales, sheaves, buckets, pitchfork, hanging sign with a horseshoe. Horse-head weathervane.

B "Wielka Stodola Koniarzy": a bold, tall round-roofed (bell/arched profile) barn-stable of dark boards with battens
on a stone plinth; the front gable carries crossed carved horse heads at the apex, a big arched door with a carved
arch, the hayloft door with a hoist beam and hanging bale; a ventilation cupola with a horse weathervane on the ridge.
Inside: a wide aisle, four stalls along the east wall, a hayloft over the stalls and the back. West: a covered
riding yard (open timber hall with a lean-to roof, sand floor, jump poles). East: paddock with fence and gate.

Every output mesh is named `<name>__<RobloxMaterial>`. Roofs, gables above the eaves, roof timbers and the loft
platform under the roof use the prefix `dach_` (the game hides them while the player is inside). Entrance faces -Y
(Blender). 1 Blender unit = 1 stud, Z up (GLB exported Y up). Origin: centre of the footprint, floor z = 0.

python3 art/zespol/miasto/stajnia/build.py A|B            -> vA.glb / vB.glb + triangle count
python3 art/zespol/miasto/stajnia/build.py A|B render N   -> also renders shot N (1..3) to vA_N.png / vB_N.png
python3 art/zespol/miasto/stajnia/build.py A2 [render N]  -> vA2: A with the critic's fixes (bound bales with chamfer,
    light top, twine bands and end tufts; 3-2-1 stacks; horses over two stall doors and one in the paddock; regular
    roof battens; ventilation turret from B; darker interior plaster with posts; front yard 3 studs shorter)
python3 art/zespol/miasto/stajnia/build.py A3 [render N]  -> vA3: A2 + second critic round (grey horse over the half
    door and darker, aisle floor darker with a straw litter strip, 3-2-1 stack of smaller bales by the east exit,
    twine bands 0.25, 5 battens per roof side, paddock gate open inward 80 deg, back eave 0.15 so y fits -9.5..12.5,
    loft door with a bale and hoist stub on the west gable, interior camera in the middle of the aisle)
python3 art/zespol/miasto/stajnia/build.py A4 [render N]  -> vA4: A3 + third critic round (sharp pressed bales: bevel
    0.06, thin light twine, stepped press layers on the ends, no end tufts; paddock horse with a narrow-topped barrel,
    neck waist, post legs and hooves; jaw and muzzle on all heads; door lanterns higher and nearer the door, a third
    aisle lantern on the door axis; posts and a harness / pitchfork wall on the inner front wall; 4 roof battens)
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = (sys.argv[1] if len(sys.argv) > 1 else 'A').upper()
VERSION = 'v' + VAR
A2 = VAR in ('A2', 'A3', 'A4')     # A3 = A2 + the second round of critic fixes
A3 = VAR in ('A3', 'A4')           # A4 = A3 + the third round (pressed bales, horses, lit front, inner wall)
A4 = VAR == 'A4'
rnd = random.Random(7 if VAR.startswith('A') else 9)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, parts = {}, {}, {}
ROOF = [False]
ROOFMAP = {}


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


# palette: docs/wyglad/STYL.md (direction C); straw tones are muted (nothing saturated except the warm lights)
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('Plaster', '#CFC7B6', 'tynk__Plaster', 0.95)
mat('Grime', '#A69E8C', 'tynk_brudny__Plaster', 0.97)
mat('Roof', '#343B47', 'dach__Slate', 0.9)
mat('RoofB', '#2D333D', 'dach_gont__Slate', 0.92)
mat('RoofStrip', '#252A33', 'dach_listwy__Slate', 0.92)
mat('RoofEdge', '#1A1E25', 'dach_okap__Slate', 0.95)
mat('Wood', '#3B2A1F', 'belki__Wood', 0.85)
mat('WoodD', '#2A1E16', 'belki_ciemne__Wood', 0.9)
mat('WoodL', '#6B5440', 'drewno_jasne__Wood', 0.85)
mat('Boards', '#4A3A2C', 'deski__WoodPlanks', 0.85)
mat('BoardsD', '#35291F', 'deski_ciemne__WoodPlanks', 0.88)
mat('Door', '#2E2017', 'drzwi__WoodPlanks', 0.85)
mat('Shutter', '#2F4652', 'okiennice__WoodPlanks', 0.85)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.55, 0.3)
mat('Iron', '#4A4D52', 'zelazo__SmoothPlastic', 0.5, 0.5)
mat('Leather', '#4B3A35', 'skora__Fabric', 0.75)
mat('LeatherD', '#33261F', 'skora_ciemna__Fabric', 0.75)
mat('Cloth', '#1E2A44', 'tkanina__Fabric', 0.95)
mat('Rope', '#7A6A4E', 'lina__Fabric', 0.95)
mat('Twine', '#8A6E45' if A4 else '#5E4A30' if A2 else '#4E4030', 'sznurek__Fabric', 0.95)
mat('StrawA', '#BFA76A', 'sloma__Fabric', 0.95)
mat('StrawB', '#A38C52', 'sloma_ciemna__Fabric', 0.95)
mat('StrawC', '#8A7546', 'sloma_stara__Fabric', 0.97)
mat('StrawL', '#D3C18C', 'sloma_jasna__Fabric', 0.95)
mat('Hay', '#8E8A55', 'siano__Grass', 0.97)
mat('Water', '#17585F', 'woda__Glass', 0.08)
mat('Earth', '#5F5242', 'ziemia__Ground', 1.0)
mat('Mud', '#4A3F32', 'bloto__Ground', 1.0)
mat('Sand', '#A79E86', 'piasek__Sand', 1.0)
mat('Cobble', '#7E7B76', 'bruk__Cobblestone', 0.95)
if A3:
    mat('CobbleIn', '#625F5A', 'bruk_wewn__Cobblestone', 0.95)     # aisle two tones darker than the yard
mat('Grass', '#557A45', 'trawa__Grass', 0.97)
mat('Moss', '#3F6136', 'mech__Grass', 1.0)
mat('Gold', '#C9A050', 'zloto__SmoothPlastic', 0.35, 0.8)
mat('Glow', '#FFB35C', 'okna__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Flame', '#FFB35C', 'swiatlo__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('DarkGlass', '#1E2433', 'szyby_ciemne__SmoothPlastic', 0.25)
if A2:
    mat('PlasterIn', os.environ.get('PIN', '#867E6E' if A3 else '#9C9382'), 'tynk_wewn__Plaster', 0.97)
    mat('HorseC', '#7A5236', 'kon_kasztan__SmoothPlastic', 0.8)
    mat('HorseG', '#8E887E' if A3 else '#A9A398', 'kon_siwy__SmoothPlastic', 0.8)
    mat('HorseB', '#5A3F2E' if A4 else '#4A3528', 'kon_gniady__SmoothPlastic', 0.8)
    mat('Mane', '#1F1813', 'grzywa__Fabric', 0.95)
    mat('ManeL', '#6B645A', 'grzywa_jasna__Fabric', 0.95)
    mat('Blaze', '#D8D2C4', 'latka__SmoothPlastic', 0.85)


def link(bm, m, name='p'):
    if ROOF[0] and not MESH[m].startswith('dach'):
        if m not in ROOFMAP:
            nk = 'R_' + m
            MATS[nk], MESH[nk], parts[nk] = MATS[m], 'dach_' + MESH[m], []
            ROOFMAP[m] = nk
        m = ROOFMAP[m]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts[m].append(o)
    return o


class roof:
    def __enter__(self):
        ROOF[0] = True

    def __exit__(self, *a):
        ROOF[0] = False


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
    if cut is not None:   # flatten everything below local z = cut (piles sitting on the floor)
        for v in bm.verts:
            v.co.z = max(v.co.z, cut)
    xform(bm, loc, rot if rot is not None else (0, 0, rr.random() * 6), scale)
    return link(bm, m)


def torus(R, r, loc, m, seg=12, ring=4, rot=(0, 0, 0), a0=0.0, a1=2 * math.pi, flat=1.0):
    """Torus (or an open arc a0..a1) in the local XY plane."""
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


def seg_between(p0, p1, r, m, segs=5, r2=None, caps=True):
    d = Vector(p1) - Vector(p0)
    o = cyl(r, d.length, (0, 0, 0), m, segs=segs, r2=r2, caps=caps)
    o.matrix_world = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o


def beam3(p0, p1, w, h, m, drop=()):
    """Square beam between two world points (w across, h vertical-ish)."""
    d = Vector(p1) - Vector(p0)
    c = (Vector(p0) + Vector(p1)) / 2
    yaw = math.atan2(d.y, d.x)
    pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
    return cbox((d.length, w, h), tuple(c), m, rot=(0, pitch, yaw), drop=drop)


def blades(bm, x, y, z, n, rr, spread=0.4, hmin=0.3, hmax=0.8, lean=0.6):
    """Loose straw blades (single thin triangles) into an open bmesh."""
    for _ in range(n):
        a = rr.uniform(0, 6.283)
        px, py = x + rr.uniform(-spread, spread), y + rr.uniform(-spread, spread)
        h = rr.uniform(hmin, hmax)
        w = rr.uniform(0.035, 0.07)
        dx, dy = math.cos(a), math.sin(a)
        l = rr.uniform(0.2, lean)
        v = [bm.verts.new((px - dy * w, py + dx * w, z)), bm.verts.new((px + dy * w, py - dx * w, z)),
             bm.verts.new((px + dx * l, py + dy * l, z + h))]
        bm.faces.new(v)


# ---------------------------------------------------------------- wall frame (local wall coordinates)
FR = [0.0, 0.0]   # current building centre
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
    """Wall slab with rectangular holes (u0, u1, z0, z1), from v0 to v1 (default: -d .. -d + T)."""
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


def framing(rot, d, u0, u1, z0, z1, holes, rails, step=3.2, bw=0.55, proud=0.24, braces=True, corner=0.8, m='Wood'):
    """Timber frame on the outer face of a wall: posts, plates, rails and braces (from the tavern v2)."""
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


def plinth_stones(rot, d, u0, u1, z0, z1, holes, seed, out=0.28):
    """Coursed stone plinth face: the slab plus a few proud blocks in three tones and mossy foot."""
    rr = random.Random(seed)
    wall_body(rot, d, u0, u1, z0, z1, holes, 'StoneM', v0=-d - out, v1=-d + T)
    z = z0
    course = 0
    while z < z1 - 0.2:
        h = min(rr.uniform(0.7, 0.95), z1 - z)
        u = u0 + (0.6 if course % 2 else 0.0)
        while u < u1 - 0.3:
            w = rr.uniform(1.1, 2.0)
            ub = min(u + w, u1)
            mid = (u + ub) / 2
            if not any(a - 0.2 < mid < b + 0.2 and hz0 < z + h for a, b, hz0, hz1 in holes) and rr.random() < 0.55:
                m = rr.choice(('StoneL', 'StoneD', 'StoneL'))
                wbox(rot, u + 0.06, ub - 0.06, -d - out - 0.07, -d - out + 0.02, z + 0.06, z + h - 0.06, m,
                     drop=('+y',))
            u = ub
        z += h
        course += 1
    # cap stone
    for a, b in free_spans(u0 - 0.3, u1 + 0.3, holes, z1 - 0.3, z1):
        wbox(rot, a, b, -d - out - 0.15, -d + 0.2, z1 - 0.25, z1 + 0.05, 'StoneL', drop=('+y',))


# ---------------------------------------------------------------- props
def oct_pts(hy, hz, b):
    """Rectangle (half sizes hy, hz) with the corners cut by b, as 8 (y, z) points counter-clockwise."""
    return [(hy, hz - b), (hy - b, hz), (-hy + b, hz), (-hy, hz - b), (-hy, -hz + b), (-hy + b, -hz), (hy - b, -hz),
            (hy, -hz + b)]


def ring_band(c, yaw, lx, hy, hz, b, width, m, pad=0.04, bottom=True):
    """Open band (8 quads) wrapped round a chamfered box section at local x = lx; c = section centre."""
    bm = bmesh.new()
    pts = oct_pts(hy + pad, hz + pad, b + pad * 0.4)
    if b < 0.1:    # A4 sharp bale: the chamfer is too small to show on the band, wrap it as a rectangle
        pts = [(hy + pad, hz + pad), (-hy - pad, hz + pad), (-hy - pad, -hz - pad), (hy + pad, -hz - pad)]
    nn = len(pts)
    r0 = [bm.verts.new((lx - width / 2, y, z)) for y, z in pts]
    r1 = [bm.verts.new((lx + width / 2, y, z)) for y, z in pts]
    for i in range(nn):
        if not bottom and i in ((4, 5, 6) if nn == 8 else (2,)):     # underside hidden on a bale lying on something
            continue
        j = (i + 1) % nn
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    xform(bm, c, (0, 0, yaw))
    return link(bm, m)


DARKER = {'StrawL': 'StrawA', 'StrawA': 'StrawB', 'StrawB': 'StrawC', 'StrawC': 'StrawC'}
BEV = 0.06 if A4 else 0.2       # A4: sharp pressed block instead of a soft cushion


def press_layers(c, yaw, sx, sy, sz, m, hang):
    """A4: the pressed end of a bale reads as 4 layers: the flat end face plus two strips (bands 2 and 4 from the
    top) standing 0.03 proud in an alternate tone, each with an outer face and step faces above and below."""
    alt = 'StrawC' if DARKER[m] != 'StrawC' else 'StrawB'
    bm = bmesh.new()
    hy = sy / 2 - BEV * 0.5
    zt, zb = sz / 2 - BEV, -sz / 2 + BEV
    hb = (zt - zb) / 4
    o = 0.03
    for sg in (-1, 1):
        x0, x1 = sg * sx / 2, sg * (sx / 2 + o)
        for k in (1, 3):
            za, zc = zt - k * hb, zt - (k + 1) * hb          # top and bottom of the band
            quads = [(((x1, -hy, za), (x1, hy, za), (x1, hy, zc), (x1, -hy, zc)), Vector((sg, 0, 0))),
                     (((x0, -hy, za), (x0, hy, za), (x1, hy, za), (x1, -hy, za)), Vector((0, 0, 1)))]
            if hang and k == 3:
                quads.append((((x0, -hy, zc), (x0, hy, zc), (x1, hy, zc), (x1, -hy, zc)), Vector((0, 0, -1))))
            for q, want in quads:
                f = bm.faces.new([bm.verts.new(v) for v in q])
                f.normal_update()
                if f.normal.dot(want) < 0:
                    f.normal_flip()
    xform(bm, c, (0, 0, yaw))
    link(bm, alt)


def bale(c, yaw=0.0, size=(2.6, 1.4, 1.15), seed=0, tone=None, tufts=2, hang=False):
    if not A2:
        return bale_v1(c, yaw, size, seed, tone, tufts)
    """A2 bale: crisp chamfered block (bevel 0.2) in straw, lighter top (#D3C18C), darker pressed ends with straw
    tufts sticking out, two twine bands (#5E4A30, 0.15 wide) wrapped round the chamfered section."""
    rr = random.Random(seed)
    sx, sy, sz = size
    m = tone or rr.choice(('StrawA', 'StrawA', 'StrawA', 'StrawB'))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=BEV, segments=1, affect='EDGES', profile=0.5)
    bm.normal_update()
    top = bm.copy()
    ends = bm.copy()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.95 or abs(f.normal.x) > 0.95
                               or (f.normal.z < -0.95 and not hang)], context='FACES')
    bmesh.ops.delete(top, geom=[f for f in top.faces if f.normal.z <= 0.95], context='FACES')
    bmesh.ops.delete(ends, geom=[f for f in ends.faces if abs(f.normal.x) <= 0.95], context='FACES')
    sag = rr.uniform(-0.03, 0.03)
    for b_ in (bm, top, ends):
        for v in b_.verts:     # tiny sag so the long top edge is not ruler straight
            if v.co.z > 0:
                v.co.z += sag * (1 - (2 * v.co.x / sx) ** 2)
        xform(b_, (c[0], c[1], c[2] + sz / 2), (0, 0, yaw))
    link(bm, m)
    link(top, 'StrawL')
    link(ends, DARKER[m])
    for fx in (-0.27, 0.27):
        ring_band((c[0], c[1], c[2] + sz / 2), yaw, fx * sx, sy / 2, sz / 2, BEV, 0.12 if A4 else 0.25 if A3 else 0.15,
                  'Twine', bottom=hang, pad=0.025 if A4 else 0.04)
    if A4:    # pressed layers on both ends; no straw tufts (the bale must read as a hard pressed block)
        press_layers((c[0], c[1], c[2] + sz / 2), yaw, sx, sy, sz, DARKER[m], hang)
        return
    # straw tufts: three fans on each pressed end, two on the top
    bm = bmesh.new()
    for sg in (-1, 1):
        for k in range(2):
            py = (k - 0.5) * 0.45 * sy + rr.uniform(-0.08, 0.08)
            pz = rr.uniform(0.2, 0.8) * sz
            for j in range(2 if A3 else 3):     # A3: two blades per fan (tris for the 3-2-1 stack)
                w = 0.06
                tip = (sg * (sx / 2 + rr.uniform(0.18, 0.4)), py + rr.uniform(-0.25, 0.25), pz + rr.uniform(-0.2, 0.2))
                bm.faces.new((bm.verts.new((sg * (sx / 2 - 0.02), py - w, pz + j * 0.04)),
                              bm.verts.new((sg * (sx / 2 - 0.02), py + w, pz + j * 0.04)), bm.verts.new(tip)))
    for i in range(min(tufts, 1)):
        blades(bm, rr.uniform(-0.38, 0.38) * sx, rr.uniform(-0.3, 0.3) * sy, sz - 0.02, 2, rr, spread=0.06,
               hmin=0.12, hmax=0.3, lean=0.45)
    xform(bm, (c[0], c[1], c[2]), (0, 0, yaw))
    link(bm, 'StrawL')


def loft(secs, m, n=6, caps=(True, True), right=Vector((0, 1, 0)), rot0=0.0, top=1.0):
    """Tube through sections [(centre, w, h)]: each ring lies across the local tangent; w along `right`, h along
    tangent x right. Built in the caller's local frame (transform the result afterwards)."""
    bm = bmesh.new()
    rings = []
    pts = [Vector(c) for c, w, h in secs]
    for i, (c, w, h) in enumerate(secs):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        t = (b - a).normalized()
        up = t.cross(right).normalized()
        rg = []
        for k in range(n):
            ang = 2 * math.pi * k / n + rot0
            sw = top if math.sin(ang) > 0.2 else 1.0     # top < 1: narrower over the back (egg section)
            rg.append(bm.verts.new(pts[i] + right * math.cos(ang) * w * sw + up * math.sin(ang) * h))
        rings.append(rg)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
    if caps[0]:
        bm.faces.new(rings[0][::-1])
    if caps[1]:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def horse(loc, yaw, coat, mane, blaze=False, full=True, head_up=0.0):
    """Stylised low-poly horse in a local frame (forward +x, z up): barrel, neck, long head with a deep jaw, ears,
    eyes, mane and forelock; with full=True also legs, hooves and tail. full=False keeps only the front half of the
    barrel (a horse looking over a stall half door)."""
    M = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    out = []

    def put(bm, m):
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        out.append(link(bm, m))
    X = Vector((1, 0, 0))
    body = [((-2.5, 0, 3.8), 0.5, 0.55), ((-1.9, 0, 3.85), 0.8, 0.95), ((0.0, 0, 3.6), 0.86, 1.0),
            ((1.6, 0, 3.75), 0.78, 1.0), ((2.3, 0, 3.95), 0.5, 0.7)]
    if A4 and full:    # A4: deeper chest and belly, slimmer loins, the barrel narrows over the back
        body = [((-2.55, 0, 3.95), 0.42, 0.5), ((-1.95, 0, 3.9), 0.72, 0.9), ((-0.2, 0, 3.6), 0.8, 1.05),
                ((1.4, 0, 3.75), 0.72, 1.05), ((2.15, 0, 4.0), 0.46, 0.72)]
    if not full:
        body = body[2:]
    put(loft([(Vector(c), w, h) for c, w, h in body], coat, n=8, right=Vector((0, 1, 0)), rot0=math.pi / 8,
             top=0.62 if A4 else 1.0), coat)
    hu = head_up
    neck = [((1.9, 0, 4.3), 0.55, 0.85), ((2.55, 0, 5.4 + hu * 0.4), 0.38, 0.55), ((3.0, 0, 6.3 + hu), 0.3, 0.42)]
    if A4:    # waist: the neck starts slim above the chest, so it separates from the barrel
        neck = [((2.0, 0, 4.55), 0.4, 0.6), ((2.5, 0, 5.35 + hu * 0.4), 0.32, 0.5), ((3.0, 0, 6.3 + hu), 0.28, 0.4)]
    put(loft([(Vector(c), w, h) for c, w, h in neck], coat, n=6), coat)
    P0 = Vector((3.05, 0, 6.45 + hu))
    d = Vector((1.25, 0, -1.4 + hu * 0.5)).normalized()
    up = d.cross(Vector((0, 1, 0))).normalized()          # face front (forehead side)
    head = [(P0, 0.3, 0.36), (P0 + d * 0.4 - up * 0.08, 0.32, 0.5), (P0 + d * 1.25, 0.24, 0.32),
            (P0 + d * 1.85, 0.25, 0.3)]
    if A4:    # round jaw (cheek) behind, a slim nose bridge, then a soft muzzle and a blunt nose end
        head = [(P0, 0.26, 0.32), (P0 + d * 0.45 - up * 0.24, 0.33, 0.56), (P0 + d * 1.0 - up * 0.02, 0.2, 0.3),
                (P0 + d * 1.55 - up * 0.04, 0.27, 0.34), (P0 + d * 1.95 - up * 0.1, 0.21, 0.26)]
    put(loft(head, coat, n=6), coat)
    if A4:    # dark nostrils and a mouth line on the muzzle
        for sg in (-1, 1):
            q = P0 + d * 1.9 + up * 0.08 + Vector((0, sg * 0.13, 0))
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(0.14, 0.07, 0.1), verts=bm.verts)
            drop_faces(bm, ('-x', '+z', '-z'))
            xform(bm, tuple(q), (0, math.atan2(-d.z, d.x), 0))
            put(bm, 'Metal')
        q = P0 + d * 1.75 - up * 0.3
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.42, 0.44, 0.04), verts=bm.verts)
        drop_faces(bm, ('-x', '+z', '-z'))
        xform(bm, tuple(q), (0, math.atan2(-d.z, d.x), 0))
        put(bm, 'Metal')
    for sg in (-1, 1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=3, radius1=0.12, radius2=0.0001, depth=0.5)
        bmesh.ops.translate(bm, vec=(0, 0, 0.25), verts=bm.verts)
        xform(bm, tuple(P0 + Vector((-0.12, sg * 0.18, 0.28))), (sg * 0.25, -0.35, 0))
        put(bm, coat)
        e = P0 + d * 0.45 + up * 0.18 + Vector((0, sg * (0.33 if A4 else 0.31), 0))
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.16, 0.06, 0.12), verts=bm.verts)
        xform(bm, tuple(e), (0, math.atan2(-d.z, d.x), 0))
        put(bm, 'Metal')
    if blaze:
        a, b = (P0 + d * 0.15 + up * 0.32, P0 + d * 1.75 + up * 0.29) if A4 else \
            (P0 + d * 0.15 + up * 0.37, P0 + d * 1.75 + up * 0.31)
        dd = b - a
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(dd.length, 0.16, 0.05), verts=bm.verts)
        xform(bm, tuple((a + b) / 2), (0, -math.atan2(dd.z, dd.x), 0))
        put(bm, 'Blaze')
    # mane along the crest and a forelock
    n0, n1 = Vector(neck[0][0]), Vector(neck[-1][0])
    t = (n1 - n0).normalized()
    crest = t.cross(Vector((0, 1, 0))).normalized()
    a, b = n0 + crest * 0.68 - t * 0.2, n1 + crest * 0.38 + t * 0.25
    dd = b - a
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(dd.length, 0.14, 0.34), verts=bm.verts)
    xform(bm, tuple((a + b) / 2), (0, -math.atan2(dd.z, dd.x), 0))
    put(bm, mane)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=3, radius1=0.16, radius2=0.0001, depth=0.55)
    xform(bm, tuple(P0 + up * 0.35 + d * 0.25), (0, math.atan2(d.x, d.z) + 0.3, 0))
    put(bm, mane)
    if not full:
        return out
    if A4:    # four clear post legs (3-sided, 6 tris), a forward knee / back hock bend, dark hooves
        for lx, kx in ((-1.7, -0.25), (1.45, 0.12)):
            for sg in (-1, 1):
                y = sg * 0.42
                for (p0, p1, r0, r1) in (((lx, y, 3.4), (lx + kx, y, 1.6), 0.3, 0.17),
                                         ((lx + kx, y, 1.6), (lx, y, 0.32), 0.17, 0.14)):
                    o = seg_between(p0, p1, r0, coat, segs=3, r2=r1, caps=False)
                    out.append(o)
                    o.matrix_world = M @ o.matrix_world
                bm = bmesh.new()
                bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.scale(bm, vec=(0.42, 0.34, 0.34), verts=bm.verts)
                drop_faces(bm, ('-z', '+z'))
                xform(bm, (lx + 0.06, y, 0.17), (0, 0, 0))
                put(bm, 'Metal')
        tail = [((-2.55, 0, 4.3), 0.16, 0.2), ((-2.95, 0, 3.5), 0.26, 0.28), ((-3.05, 0, 2.3), 0.12, 0.16)]
        put(loft([(Vector(c), w, h) for c, w, h in tail], mane, n=5), mane)
        return out
    for lx in (-1.75, 1.55):
        for sg in (-1, 1):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=5, radius1=0.2, radius2=0.33,
                                  depth=3.1)
            bmesh.ops.translate(bm, vec=(0, 0, 1.55 + 0.3), verts=bm.verts)
            xform(bm, (lx, sg * 0.45, 0), (0, 0, 0))
            put(bm, coat)
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=5, radius1=0.28, radius2=0.22, depth=0.35)
            bmesh.ops.translate(bm, vec=(0, 0, 0.175), verts=bm.verts)
            xform(bm, (lx + 0.04, sg * 0.45, 0), (0, 0, 0))
            put(bm, 'Metal')
    tail = [((-2.45, 0, 4.15), 0.16, 0.2), ((-2.85, 0, 3.4), 0.26, 0.28), ((-2.95, 0, 2.3), 0.12, 0.16)]
    put(loft([(Vector(c), w, h) for c, w, h in tail], mane, n=5), mane)
    return out


def bale_v1(c, yaw=0.0, size=(2.6, 1.4, 1.15), seed=0, tone=None, tufts=2):
    """Bound rectangular bale: lumpy body, lighter cut ends with a jagged rim, two twine bands, stray straws."""
    rr = random.Random(seed)
    sx, sy, sz = size
    m = tone or rr.choice(('StrawA', 'StrawA', 'StrawB', 'StrawC'))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co
        ex = sum(1 for t in (x, y, z) if abs(abs(t) - 0.5) < 1e-4)
        k = 0.88 if ex == 3 else (0.95 if ex == 2 else 1.0)       # rounded corners and edges
        v.co = Vector((x * sx * (k if abs(abs(x) - 0.5) < 1e-4 else 1.0),
                       y * sy * (k if abs(abs(y) - 0.5) < 1e-4 else 1.0),
                       z * sz * (k if abs(abs(z) - 0.5) < 1e-4 else 1.0)))
        v.co += Vector((rr.uniform(-0.05, 0.05), rr.uniform(-0.045, 0.045), rr.uniform(-0.04, 0.04)))
    xform(bm, (c[0], c[1], c[2] + sz / 2), (0, 0, yaw))
    link(bm, m)
    # cut ends (lighter, ragged outline)
    for sgn in (-1, 1):
        bm = bmesh.new()
        n = 10
        vs = []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            ry = 0.5 * sy * 0.82 * (1 if abs(math.cos(a)) > 0.7 else 0.96)
            rz = 0.5 * sz * 0.8
            cy_, cz_ = math.cos(a), math.sin(a)
            s_ = 1.0 / max(abs(cy_), abs(cz_))          # squarish outline
            jit = rr.uniform(0.9, 1.08)
            vs.append(bm.verts.new((sgn * (sx / 2 + 0.035), cy_ * s_ * ry * jit, cz_ * s_ * rz * jit)))
        f = bm.faces.new(vs if sgn > 0 else vs[::-1])
        bmesh.ops.triangulate(bm, faces=[f])
        xform(bm, (c[0], c[1], c[2] + sz / 2), (0, 0, yaw))
        link(bm, 'StrawL')
    # two twine bands
    for fx in (-0.27, 0.27):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.09, sy + 0.05, sz + 0.05), verts=bm.verts)
        drop_faces(bm, ('-x', '+x'))
        xform(bm, (0, 0, 0))
        bmesh.ops.translate(bm, vec=(fx * sx, 0, 0), verts=bm.verts)
        xform(bm, (c[0], c[1], c[2] + sz / 2), (0, 0, yaw))
        link(bm, 'Twine')
    if tufts:
        bm = bmesh.new()
        for i in range(tufts):
            lx = rr.uniform(-0.45, 0.45) * sx
            ly = rr.uniform(-0.4, 0.4) * sy
            blades(bm, lx, ly, sz - 0.04, 1, rr, spread=0.05, hmin=0.15, hmax=0.35, lean=0.5)
        for sgn in (-1, 1):
            for i in range(1):
                a = rr.uniform(0, 6.28)
                py, pz = rr.uniform(-0.35, 0.35) * sy, rr.uniform(0.15, 0.85) * sz
                w = 0.05
                v = [bm.verts.new((sgn * sx / 2, py - w, pz)), bm.verts.new((sgn * sx / 2, py + w, pz)),
                     bm.verts.new((sgn * (sx / 2 + rr.uniform(0.15, 0.35)), py + rr.uniform(-0.2, 0.2),
                                   pz + rr.uniform(-0.25, 0.1)))]
                bm.faces.new(v)
        xform(bm, (c[0], c[1], c[2]), (0, 0, yaw))
        link(bm, 'StrawL')


def bale_stack(x, y, z, yaw, rows, seed, size=(2.6, 1.4, 1.15)):
    """rows: list of (count, offset) bottom-up; bales side by side along the local y axis."""
    rr = random.Random(seed)
    c, s = math.cos(yaw), math.sin(yaw)
    k = 0
    for level, (cnt, off) in enumerate(rows):
        for i in range(cnt):
            ly = (i - (cnt - 1) / 2) * (size[1] + 0.04) + off
            lx = rr.uniform(-0.12, 0.12)
            px, py = x + lx * c - ly * s, y + lx * s + ly * c
            bale((px, py, z + level * (size[2] - 0.03)), yaw + rr.uniform(-0.06, 0.06), size, seed * 31 + k)
            k += 1


def sheaf(x, y, z, seed, h=2.6, lean=0.0):
    """Standing sheaf: flared butt, twine waist, fanned ears on top."""
    rr = random.Random(seed)
    rot = (lean, 0, rr.uniform(0, 6))
    cyl(0.52, h * 0.15, (x, y, z), 'StrawC', segs=8, r2=0.42, rot=rot, bottom=False)
    o = cyl(0.42, h * 0.4, (0, 0, 0), 'StrawB', segs=8, r2=0.3, caps=False)
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(lean, 4, 'X') @ Matrix.Translation((0, 0, h * 0.15))
    o = torus(0.32, 0.06, (0, 0, 0), 'Twine', seg=8, ring=3)
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(lean, 4, 'X') @ Matrix.Translation((0, 0, h * 0.5))
    o = cyl(0.3, h * 0.3, (0, 0, 0), 'StrawA', segs=8, r2=0.62, caps=False)
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(lean, 4, 'X') @ Matrix.Translation((0, 0, h * 0.53))
    bm = bmesh.new()
    for i in range(9):
        a = 2 * math.pi * i / 9 + rr.uniform(-0.2, 0.2)
        r0 = 0.55
        p = Vector((math.cos(a) * r0, math.sin(a) * r0, h * 0.82))
        tip = Vector((math.cos(a) * (r0 + rr.uniform(0.25, 0.45)), math.sin(a) * (r0 + rr.uniform(0.25, 0.45)),
                      h + rr.uniform(-0.1, 0.25)))
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.16
        bm.faces.new((bm.verts.new(p - side), bm.verts.new(p + side), bm.verts.new(tip)))
    bm.faces.new((bm.verts.new((-0.55, -0.1, h * 0.83)), bm.verts.new((0.55, -0.1, h * 0.83)),
                  bm.verts.new((0.0, 0.1, h * 1.02))))
    xform(bm, (0, 0, 0))
    o = link(bm, 'StrawL')
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(lean, 4, 'X')


def straw_pile(x, y, z, r, seed, h=0.7, m='StrawB', n=6 if A4 else 9):
    ico(r, (x, y, z), m, sub=1, scale=(1.0, 0.85, h / r), jitter=0.22, seed=seed, cut=-0.15 * r)
    bm = bmesh.new()
    rr = random.Random(seed + 1)
    blades(bm, x, y, z + h * 0.6, n, rr, spread=r * 0.6, hmin=0.2, hmax=0.45, lean=0.6)
    link(bm, 'StrawL')


def straw_floor(x0, x1, y0, y1, z, n, seed, m='StrawB'):
    """Strewn straw: flat thin slivers lying on the floor."""
    rr = random.Random(seed)
    bm = bmesh.new()
    for _ in range(n):
        px, py = rr.uniform(x0, x1), rr.uniform(y0, y1)
        a = rr.uniform(0, 6.28)
        l = rr.uniform(0.35, 0.8)
        w = 0.06
        dx, dy = math.cos(a) * l, math.sin(a) * l
        v = [bm.verts.new((px - dy * w / l, py + dx * w / l, z)), bm.verts.new((px + dx, py + dy, z + rr.uniform(0.0, 0.12))),
             bm.verts.new((px + dy * w / l, py - dx * w / l, z))]
        bm.faces.new(v)
    link(bm, m)


def bucket(x, y, z, seed, water=True, tip=False):
    rr = random.Random(seed)
    yaw = rr.uniform(0, 6)
    if tip:
        o = cyl(0.42, 0.8, (0, 0, 0), 'Boards', segs=8, r2=0.52)
        o.matrix_world = Matrix.Translation((x, y, z + 0.5)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(1.45, 4, 'X')
        return
    cyl(0.42, 0.8, (x, y, z), 'Boards', segs=8, r2=0.52, rot=(0, 0, yaw), bottom=False)
    for hz, rr_ in ((0.12, 0.455), (0.58, 0.515)):
        cyl(rr_, 0.09, (x, y, z + hz), 'Metal', segs=8, caps=False, rot=(0, 0, yaw))
    torus(0.5, 0.03, (x, y, z + 0.8), 'Metal', seg=4, ring=3, a0=0, a1=math.pi, rot=(math.pi / 2 - 0.3, 0, yaw))
    if water:
        if A4:    # flat 8-gon water surface (the 0.02 rim and the bottom were never seen)
            bm = bmesh.new()
            bm.faces.new([bm.verts.new((x + 0.47 * math.cos(a), y + 0.47 * math.sin(a), z + 0.64))
                          for a in (2 * math.pi * k / 8 for k in range(8))])
            bmesh.ops.triangulate(bm, faces=bm.faces)
            link(bm, 'Water')
        else:
            cyl(0.47, 0.02, (x, y, z + 0.62), 'Water', segs=8, caps=True)


def pitchfork(p0, p1):
    """Handle from p0 (butt) to p1 (tines end): a crossbar and three tines."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    head = p1 - d * 1.0
    seg_between(p0, head, 0.07, 'WoodL', segs=5)
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 0.1:
        side = Vector((1, 0, 0))
    side.normalize()
    seg_between(head - side * 0.35, head + side * 0.35, 0.05, 'Iron', segs=4)
    for k in (-1, 0, 1):
        seg_between(head + side * 0.33 * k, p1 + side * 0.36 * k, 0.04, 'Iron', segs=4, r2=0.005)


def lantern(x, y, z, hang=0.0, post=False):
    """Iron lantern with a glowing core; hang = chain length above."""
    if hang:
        seg_between((x, y, z + 1.15), (x, y, z + 1.15 + hang), 0.04, 'Metal', segs=4)
    cbox((0.75, 0.75, 0.12), (x, y, z), 'Metal')
    cbox((0.55, 0.55, 0.8), (x, y, z + 0.45), 'Flame')
    for sx in (-1, 1):
        for sy in (-1, 1):
            cbox((0.08, 0.08, 0.8), (x + sx * 0.3, y + sy * 0.3, z + 0.45), 'Metal', drop=('+z', '-z') if A4 else ())
    cyl(0.55, 0.45, (x, y, z + 0.85), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))


def wall_lantern(x, y, z, nx, ny):
    """Lantern on a bracket sticking out from a wall with outward normal (nx, ny)."""
    bx, by = x + nx * 0.9, y + ny * 0.9
    beam3((x, y, z + 1.6), (bx, by, z + 1.6), 0.14, 0.14, 'Metal')
    beam3((x, y, z + 0.9), (bx - nx * 0.3, by - ny * 0.3, z + 1.55), 0.1, 0.1, 'Metal')
    lantern(bx, by, z + 0.2, hang=0.25)


def horseshoe(loc, rot, s=0.4, m='Iron'):
    torus(s, s * 0.17, loc, m, seg=6, ring=3, a0=math.radians(-55), a1=math.radians(235), rot=rot, flat=0.6)


def saddle(x, y, z, yaw, seed=0):
    """Saddle over a wooden wall rack (rack runs along local +x from the wall)."""
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)
    # rack: wall bracket + triangular rail
    beam3(P(0.0, 0, -0.6), P(0.0, 0, 0.1), 0.3, 0.3, 'WoodD')
    prism([(-0.3, 0.0), (0.3, 0.0), (0.0, 0.35)], 1.5, P(0.85, 0, -0.05), 'Wood', rot=(0, 0, yaw + math.pi / 2))
    # blanket
    cbox((1.3, 1.9, 0.06), P(0.85, 0, 0.12), 'Cloth', rot=(0, 0, yaw))
    for sg in (-1, 1):
        cbox((1.25, 0.06, 0.8), P(0.85, sg * 0.95, -0.26), 'Cloth', rot=(sg * 0.12, 0, yaw))
    # seat, pommel, cantle, flaps
    cbox((1.2, 1.3, 0.22), P(0.85, 0, 0.27), 'Leather', rot=(0, 0, yaw), bevel=0.06)
    cbox((0.32, 0.9, 0.32), P(1.35, 0, 0.45), 'Leather', rot=(0, -0.3, yaw), bevel=0.06)
    cbox((0.28, 1.2, 0.42), P(0.3, 0, 0.48), 'LeatherD', rot=(0, 0.35, yaw), bevel=0.06)
    for sg in (-1, 1):
        cbox((0.9, 0.08, 0.95), P(0.9, sg * 0.72, -0.15), 'LeatherD', rot=(sg * 0.18, 0, yaw))
        beam3(P(0.9, sg * 0.78, 0.2), P(0.9, sg * 0.82, -1.05), 0.08, 0.04, 'LeatherD')
        o = torus(0.17, 0.035, (0, 0, 0), 'Iron', seg=6, ring=3, a0=math.pi, a1=2 * math.pi)
        o.matrix_world = Matrix.Translation(P(0.9, sg * 0.82, -1.0)) @ Matrix.Rotation(yaw, 4, 'Z') @ \
            Matrix.Rotation(math.pi / 2, 4, 'Y')


def bridle(x, y, z, nx, ny):
    """Bridle hung on a peg (wall normal nx, ny)."""
    yaw = math.atan2(ny, nx)
    seg_between((x, y, z), (x + nx * 0.4, y + ny * 0.4, z + 0.05), 0.06, 'WoodD', segs=5)
    px, py = x + nx * 0.25, y + ny * 0.25
    torus(0.32, 0.035, (px, py, z - 0.3), 'LeatherD', seg=9, ring=3, rot=(math.pi / 2, 0, yaw + math.pi / 2))
    beam3((px, py, z - 0.05), (px + ny * 0.25, py - nx * 0.25, z - 1.4), 0.06, 0.03, 'LeatherD')
    beam3((px, py, z - 0.05), (px - ny * 0.2, py + nx * 0.2, z - 1.25), 0.06, 0.03, 'LeatherD')
    seg_between((px - ny * 0.22, py + nx * 0.22, z - 0.62), (px + ny * 0.22, py - nx * 0.22, z - 0.62), 0.04, 'Iron',
                segs=4)


def coil_rope(x, y, z, nx, ny):
    yaw = math.atan2(ny, nx)
    seg_between((x, y, z), (x + nx * 0.35, y + ny * 0.35, z), 0.06, 'WoodD', segs=5)
    for k in range(3):
        torus(0.42 - k * 0.03, 0.06, (x + nx * (0.15 + k * 0.05), y + ny * (0.15 + k * 0.05), z - 0.38), 'Rope',
              seg=10, ring=3, rot=(math.pi / 2, 0, yaw + math.pi / 2 + k * 0.1))


def trough_wood(x, y, z, yaw, l=3.0, w=1.1, h=1.0):
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)
    cbox((l, w, 0.15), P(0, 0, 0.35), 'BoardsD', rot=(0, 0, yaw))
    for sg in (-1, 1):
        cbox((l, 0.14, h - 0.25), P(0, sg * (w / 2 - 0.07), 0.25 + (h - 0.25) / 2), 'Boards', rot=(0, 0, yaw))
        cbox((0.14, w, h - 0.25), P(sg * (l / 2 - 0.07), 0, 0.25 + (h - 0.25) / 2), 'Boards', rot=(0, 0, yaw))
        for sy in (-1, 1):
            cbox((0.22, 0.22, 0.4), P(sg * (l / 2 - 0.3), sy * (w / 2 - 0.15), 0.2), 'WoodD', rot=(0, 0, yaw))
        torus(w / 2 + 0.02, 0.03, P(sg * (l / 2 - 0.45), 0, h * 0.62), 'Metal', seg=4, ring=3,
              rot=(0, math.pi / 2, yaw), flat=1.0)
    cbox((l - 0.3, w - 0.3, 0.02), P(0, 0, h - 0.18), 'Water', rot=(0, 0, yaw))


def trough_stone(x, y, z, yaw, l=4.0, w=1.6, h=1.3):
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)
    for sg in (-1, 1):
        cbox((l, 0.35, h), P(0, sg * (w / 2 - 0.175), h / 2), 'StoneL', rot=(0, 0, yaw), bevel=0.06)
        cbox((0.35, w - 0.7, h), P(sg * (l / 2 - 0.175), 0, h / 2), 'StoneL', rot=(0, 0, yaw))
    cbox((l - 0.7, w - 0.7, 0.4), P(0, 0, 0.2), 'StoneD', rot=(0, 0, yaw))
    cbox((l - 0.7, w - 0.7, 0.02), P(0, 0, h - 0.25), 'Water', rot=(0, 0, yaw))
    cbox((l * 0.4, 0.4, 0.12), P(l * 0.2, w / 2 + 0.02, h * 0.1), 'Moss', rot=(0, 0, yaw))


def fence(pts, z=0.0, step=3.0, seed=0, gate=None, h=3.6):
    """Post-and-rail fence along a polyline: squared posts with chamfered caps, two split rails that sag a little,
    a lower diagonal brace in every third bay. gate = (segment index, t0, t1) leaves an open gateway."""
    rr = random.Random(seed)
    for si, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
        d = b - a
        n = max(1, round(d.length / step))
        yaw = math.atan2(d.y, d.x)
        for k in range(n + 1):
            if k == 0 and si > 0:
                continue
            t = k / n
            if gate and gate[0] == si and gate[1] + 0.01 < t < gate[2] - 0.01:
                continue
            p = a + d * t
            corner = k in (0, n)
            ww = 0.62 if corner else 0.46
            hh = h + (0.35 if corner else 0.0) + rr.uniform(-0.12, 0.12)
            cbox((ww, ww, hh), (p.x, p.y, z + hh / 2 - 0.2), 'Wood', rot=(0, 0, yaw + rr.uniform(-0.05, 0.05)))
            cyl(ww * 0.72, 0.3, (p.x, p.y, z + hh - 0.2), 'WoodD', segs=4, r2=0.05, rot=(0, 0, yaw + math.pi / 4))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            if gate and gate[0] == si and t0 >= gate[1] - 0.01 and t1 <= gate[2] + 0.01:
                continue
            p0, p1 = a + d * t0, a + d * t1
            for zr, m in ((h * 0.82, 'WoodL'), (h * 0.45, 'Wood')):
                o0 = Vector((0, 0, z + zr))
                beam3(p0 + o0 + Vector((0, 0, rr.uniform(-0.1, 0.1))), p1 + o0 + Vector((0, 0, rr.uniform(-0.1, 0.1))),
                      0.26, 0.3, m)
            if k % 3 == 1:
                beam3(p0 + Vector((0, 0, z + 0.25)), p1 + Vector((0, 0, z + h * 0.45)), 0.18, 0.2, 'WoodD')


def gate_leaf(p, yaw, w=4.0, h=3.2):
    """Swing gate: frame, three rails, a diagonal brace, iron hinges; p = hinge foot, yaw = leaf direction."""
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, lz):
        return (p[0] + lx * c, p[1] + lx * s, p[2] + lz)
    for lx in (0.15, w - 0.15):
        beam3(P(lx, 0.3), P(lx, h), 0.24, 0.24, 'Wood')
    for lz in (0.45, h * 0.55, h - 0.15):
        beam3(P(0.05, lz), P(w - 0.05, lz), 0.2, 0.28, 'WoodL')
    beam3(P(0.2, 0.5), P(w - 0.2, h - 0.2), 0.16, 0.24, 'WoodD')
    for lz in (0.7, h - 0.5):
        beam3(P(-0.1, lz), P(0.9, lz), 0.27, 0.12, 'Metal')


def tether_rail(x, y, z, yaw, l=5.0, seed=0):
    c, s = math.cos(yaw), math.sin(yaw)
    for sg in (-1, 1):
        px, py = x + sg * l / 2 * c, y + sg * l / 2 * s
        cbox((0.55, 0.55, 3.5), (px, py, z + 1.55), 'Wood', rot=(0, 0, yaw), bevel=0.08)
        cyl(0.42, 0.28, (px, py, z + 3.3), 'WoodD', segs=4, r2=0.05, rot=(0, 0, yaw + math.pi / 4))
    beam3((x - l / 2 * c - 0.3 * c, y - l / 2 * s - 0.3 * s, z + 2.85), (x + l / 2 * c + 0.3 * c, y + l / 2 * s + 0.3 * s,
                                                                         z + 2.85), 0.36, 0.42, 'WoodL')
    for t in (-0.3, 0.05, 0.32):
        px, py = x + t * l * c, y + t * l * s
        torus(0.22, 0.045, (px - s * 0.25, py + c * 0.25, z + 2.5), 'Iron', seg=8, ring=3, rot=(math.pi / 2, 0, yaw))
    # a lead rope hanging from one ring
    px, py = x + 0.05 * l * c - s * 0.25, y + 0.05 * l * s + c * 0.25
    seg_between((px, py, z + 2.3), (px + c * 0.2, py + s * 0.2, z + 1.1), 0.05, 'Rope', segs=4)
    seg_between((px + c * 0.2, py + s * 0.2, z + 1.1), (px + c * 0.5, py + s * 0.5, z + 1.6), 0.05, 'Rope', segs=4)


def cart(x, y, z, yaw, seed=0, load=True):
    """Two-wheeled hay cart with shafts resting on the ground, loaded with bales."""
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)
    R = 1.7
    for sg in (-1, 1):
        wc = P(0, sg * 1.95, R)
        torus(R - 0.12, 0.16, wc, 'Wood', seg=12, ring=4, rot=(math.pi / 2, 0, yaw), flat=1.4)
        torus(R - 0.02, 0.06, wc, 'Metal', seg=12, ring=3, rot=(math.pi / 2, 0, yaw))
        cyl(0.32, 0.6, (0, 0, 0), 'WoodD', segs=8)
        o = parts['WoodD'][-1]
        o.matrix_world = Matrix.Translation(wc) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X') @ \
            Matrix.Translation((0, 0, -0.3))
        for k in range(8):
            a = 2 * math.pi * k / 8 + 0.2
            p0 = Vector(wc)
            off = Vector((math.cos(a) * c, math.cos(a) * s, math.sin(a)))
            beam3(p0 + off * 0.3, p0 + off * (R - 0.2), 0.12, 0.12, 'Wood')
    # axle and bed
    beam3(P(0, -2.2, R), P(0, 2.2, R), 0.25, 0.25, 'WoodD')
    cbox((4.6, 3.3, 0.25), P(0.3, 0, R + 0.4), 'Boards', rot=(0, 0, yaw))
    for sg in (-1, 1):
        cbox((4.6, 0.15, 0.8), P(0.3, sg * 1.6, R + 0.9), 'BoardsD', rot=(0, 0, yaw))
        for lx in (-1.8, -0.2, 1.4, 2.5):
            cbox((0.18, 0.18, 1.3), P(lx, sg * 1.66, R + 0.9), 'Wood', rot=(0, 0, yaw))
    cbox((0.15, 3.3, 0.8), P(-1.95, 0, R + 0.9), 'BoardsD', rot=(0, 0, yaw))
    # shafts down to the ground in front
    SH = 5.9 if A3 else 6.2
    for sg in (-1, 1):
        beam3(P(2.2, sg * 0.9, R + 0.25), P(SH, sg * 0.75, 0.25), 0.2, 0.22, 'Wood')
    cbox((0.3, 0.3, 0.6), P(SH, 0, 0.3), 'StoneD')
    if load and A2:      # stepped 3-2-1 load, bales across the bed
        k = 0
        for lvl, cnt in enumerate((3, 2, 1)):
            for i in range(cnt):
                lx = 0.3 + (i - (cnt - 1) / 2) * 1.47
                bale(P(lx, 0.0, R + 0.53 + lvl * 1.1), yaw + math.pi / 2 + random.Random(seed + k).uniform(-0.05, 0.05),
                     (2.2, 1.4, 1.12), seed * 7 + k)
                k += 1
        pitchfork(P(-1.6, 1.0, R + 0.6), P(1.8, -1.2, R + 4.2))
    elif load:
        rr = random.Random(seed)
        for i, (lx, ly, lz, ry) in enumerate(((-0.6, -0.75, 0, 0), (-0.6, 0.75, 0, 0), (1.4, -0.75, 0, 0),
                                              (1.4, 0.75, 0, 0.1), (0.4, 0.0, 1.12, 0.05))):
            p = P(lx, ly, R + 0.53 + lz)
            bale(p, yaw + ry + rr.uniform(-0.05, 0.05), (2.0, 1.4, 1.12), seed * 7 + i)
        pitchfork(P(-1.2, 1.2, R + 0.6), P(2.6, -1.0, R + 3.2))


def weathervane(x, y, z, scale=1.0):
    """Iron rod, compass arms, an arrow and a horse-head silhouette."""
    seg_between((x, y, z), (x, y, z + 4.2 * scale), 0.08 * scale, 'Metal', segs=5)
    cyl(0.25 * scale, 0.3 * scale, (x, y, z + 1.0 * scale), 'Metal', segs=6)
    for a in (0.0, math.pi / 2):
        beam3((x - math.cos(a) * 1.0 * scale, y - math.sin(a) * 1.0 * scale, z + 1.7 * scale),
              (x + math.cos(a) * 1.0 * scale, y + math.sin(a) * 1.0 * scale, z + 1.7 * scale), 0.06, 0.06, 'Metal')
    beam3((x - 1.6 * scale, y, z + 3.1 * scale), (x + 1.4 * scale, y, z + 3.1 * scale), 0.08, 0.08, 'Metal')
    prism([(1.4, -0.25), (2.0, 0.0), (1.4, 0.25)], 0.06, (x * 1 + 0.0, y, z + 3.1 * scale), 'Metal')
    horse_head((x - 1.75 * scale, y, z + 2.55 * scale), 0.75 * scale, 0.08, 0.0, 'Gold', flip=True)


HEAD = [(0.0, 0.0), (0.78, 0.0), (0.95, 0.5), (1.4, 0.72), (1.88, 0.62), (2.1, 0.8), (2.1, 1.08), (1.75, 1.32),
        (1.25, 1.72), (1.2, 2.08), (1.0, 1.86), (0.88, 2.12), (0.7, 1.76), (0.3, 1.32), (0.02, 0.62)]


def horse_head(loc, s, depth, yaw, m, flip=False):
    pts = [((-x if flip else x) * s, z * s) for x, z in HEAD]
    if flip:
        pts = pts[::-1]
    return prism(pts, depth, loc, m, rot=(0, 0, yaw))


def hay_rack(x, y, z, yaw, w=2.6):
    """Slatted hay rack (fixed to a wall) with hay spilling out, above a manger."""
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)
    beam3(P(-w / 2, 0.05, 1.4), P(w / 2, 0.05, 1.4), 0.15, 0.18, 'WoodD')
    beam3(P(-w / 2, 0.8, 0.0), P(w / 2, 0.8, 0.0), 0.15, 0.18, 'WoodD')
    for k in range(7):
        lx = -w / 2 + 0.2 + k * (w - 0.4) / 6
        beam3(P(lx, 0.8, 0.0), P(lx, 0.05, 1.4), 0.08, 0.08, 'Wood')
    ico(0.9, P(0, 0.4, 0.6), 'Hay', sub=1, scale=(w / 1.9, 0.5, 0.75), jitter=0.2, seed=int(x * 7 + y))


def manger(x, y, z, yaw, w=2.6):
    c, s = math.cos(yaw), math.sin(yaw)

    def P(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)
    prism([(-0.55, 0.0), (0.55, 0.0), (0.75, 1.0), (-0.75, 1.0)], w, P(0, 0.8, 2.0), 'Boards', rot=(0, 0, yaw + math.pi / 2))
    beam3(P(-w / 2, 1.55, 3.05), P(w / 2, 1.55, 3.05), 0.16, 0.16, 'WoodD')
    for lx in (-w / 2 + 0.2, w / 2 - 0.2):
        beam3(P(lx, 0.8, 0.0), P(lx, 0.8, 2.0), 0.2, 0.2, 'WoodD')
    ico(0.6, P(0, 0.8, 2.95), 'Hay', sub=1, scale=(w / 1.5, 0.9, 0.35), jitter=0.2, seed=int(x * 3 + y * 5))


def stall_door(p, yaw, w=2.6, h=4.2, open_a=0.0):
    """Half door (lower leaf) with planks, Z brace and an iron hinge pair; p = hinge foot."""
    a = yaw + open_a
    c, s = math.cos(a), math.sin(a)

    def P(lx, lz):
        return (p[0] + lx * c, p[1] + lx * s, p[2] + lz)
    cbox((w, 0.16, h - 0.3), (p[0] + w / 2 * c, p[1] + w / 2 * s, p[2] + 0.3 + (h - 0.3) / 2), 'Door', rot=(0, 0, a))
    for lz in (0.6, h - 0.4):
        beam3(P(0.1, lz), P(w - 0.1, lz), 0.26, 0.28, 'WoodD')
    beam3(P(0.25, 0.75), P(w - 0.25, h - 0.55), 0.24, 0.22, 'WoodD')
    for lz in (0.6, h - 0.4):
        beam3(P(-0.05, lz), P(0.8, lz), 0.3, 0.1, 'Metal')
    cbox((0.12, 0.35, 0.12), P(w - 0.25, h * 0.6), 'Iron', rot=(0, 0, a))


def name_board(x, y, z, yaw, seed):
    """Little board above a stall with a horseshoe nailed under it."""
    cbox((1.6, 0.12, 0.55), (x, y, z), 'WoodL', rot=(0, 0, yaw), bevel=0.04)
    rr = random.Random(seed)
    c, s = math.cos(yaw), math.sin(yaw)
    for k in range(rr.randint(3, 5)):     # scratched "letters"
        lx = -0.55 + k * 0.27
        cbox((0.14, 0.03, 0.26), (x + lx * c - s * 0.07, y + lx * s + c * 0.07, z), 'WoodD', rot=(0, 0, yaw))
    horseshoe((x - s * 0.07, y + c * 0.07, z - 0.75), (-math.pi / 2, 0, yaw), s=0.3)


def stall_window(rot, d, u, z, lit):
    """Small square window with bars and an open shutter (outer face)."""
    w, h = 1.8, 1.6
    wbox(rot, u - w / 2, u + w / 2, -d + 0.15, -d + 0.35, z, z + h, 'Glow' if lit else 'DarkGlass')
    for k in (-0.45, 0.0, 0.45):
        wbox(rot, u + k - 0.05, u + k + 0.05, -d - 0.05, -d + 0.1, z, z + h, 'Metal')
    wbox(rot, u - w / 2 - 0.25, u + w / 2 + 0.25, -d - 0.35, -d + 0.05, z - 0.3, z, 'WoodD')
    wbox(rot, u - w / 2 - 0.2, u + w / 2 + 0.2, -d - 0.3, -d + 0.05, z + h, z + h + 0.25, 'WoodD')
    wbox(rot, u + w / 2 + 0.25, u + w / 2 + 0.25 + w / 2, -d - 0.32, -d - 0.18, z, z + h, 'Shutter')
    wbox(rot, u - w / 2 - 0.25 - w / 2, u - w / 2 - 0.25, -d - 0.32, -d - 0.18, z, z + h, 'Shutter')


def hanging_bale(x, y, z_top, z_bale, seed):
    """Rope from the pulley down to a sling round a bale."""
    seg_between((x, y, z_top), (x, y, z_bale + 1.95), 0.06, 'Rope', segs=4)
    torus(0.22, 0.06, (x, y, z_bale + 1.85), 'Iron', seg=8, ring=3, rot=(math.pi / 2, 0, 0))
    for sg in (-1, 1):
        seg_between((x, y, z_bale + 1.75), (x + sg * 0.75, y, z_bale + 1.15), 0.05, 'Rope', segs=4)
    bale((x, y, z_bale), 0.0, (2.2, 1.35, 1.12), seed, tone='StrawA', hang=True)
    if A2:     # thin rope slings round the chamfered bale (the old flat plates read as crate slats)
        for sg in (-1, 1):
            ring_band((x, y, z_bale + 0.56), 0.0, sg * 0.75, 0.675, 0.56, BEV, 0.1, 'Rope', pad=0.07, bottom=True)
        return
    for sg in (-1, 1):
        bb(x + sg * 0.75 - 0.06, x + sg * 0.75 + 0.06, y - 0.72, y + 0.72, z_bale - 0.04, z_bale + 1.17, 'Rope')
        bb(x + sg * 0.75 - 0.06, x + sg * 0.75 + 0.06, y - 0.72, y + 0.72, z_bale - 0.06, z_bale + 0.02, 'Rope')


def pulley(x, y, z):
    cbox((0.2, 0.55, 0.9), (x, y, z - 0.3), 'Metal')
    torus(0.32, 0.09, (x, y, z - 0.55), 'WoodD', seg=10, ring=4, rot=(0, math.pi / 2, 0))


def ladder(p0, p1, w=1.4):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side = side.normalized() * w / 2
    for sg in (-1, 1):
        beam3(p0 + side * sg, p1 + side * sg, 0.16, 0.2, 'WoodL')
    n = int(d.length / 0.9)
    for k in range(1, n + 1):
        q = p0 + d * (k / (n + 0.5))
        seg_between(q - side, q + side, 0.06, 'WoodL', segs=4)


def sign(x, y, z, nx, ny):
    """Hanging sign on an iron arm: a board with a gold horseshoe and a horse head."""
    yaw = math.atan2(ny, nx)
    ex, ey = x + nx * 3.0, y + ny * 3.0
    beam3((x, y, z), (ex, ey, z), 0.18, 0.18, 'Metal')
    beam3((x, y, z - 1.2), (x + nx * 1.6, y + ny * 1.6, z - 0.05), 0.12, 0.12, 'Metal')
    cyl(0.12, 0.1, (ex, ey, z - 0.05), 'Metal', segs=6, r2=0.18)
    cx_, cy_ = x + nx * 1.9, y + ny * 1.9
    for sg in (-1, 1):
        seg_between((cx_ + nx * sg * 0.9, cy_ + ny * sg * 0.9, z), (cx_ + nx * sg * 0.9, cy_ + ny * sg * 0.9, z - 0.55),
                    0.035, 'Metal', segs=4)
    cbox((2.3, 0.16, 1.7), (cx_, cy_, z - 1.45), 'Door', rot=(0, 0, yaw), bevel=0.05)
    cbox((2.45, 0.1, 1.85), (cx_, cy_, z - 1.45), 'WoodD', rot=(0, 0, yaw))
    for sg in (-1, 1):
        px, py = cx_ - ny * sg * 0.1, cy_ + nx * sg * 0.1
        horseshoe((px + nx * 0.35, py + ny * 0.35, z - 1.25), (-math.pi / 2, 0, yaw), s=0.42, m='Gold')
        horse_head((px - nx * 0.75, py - ny * 0.75, z - 1.95), 0.45, 0.06, yaw + (0 if sg > 0 else math.pi), 'Gold')


def gable_roof(x0, x1, yc, half, z_wall, pitch, over, seed, rafters=True, ridge_cap=True, courses=1.05, over_back=None):
    """Gable roof with the ridge along X at y = yc; walls at yc +- half with top z_wall. Slate slabs with shingle
    courses, random darker tile patches, a dark eave board, ridge cap, bargeboards and rafters underneath."""
    rr = random.Random(seed)
    tp = math.tan(pitch)
    Lx = x1 - x0
    xm = (x0 + x1) / 2
    zr = z_wall + 0.5 + half * tp
    for sg in (-1, 1):
        a = pitch if sg < 0 else -pitch
        ov = over if (sg < 0 or over_back is None) else over_back     # A3: shorter back eave (lot depth 22)
        up = Vector((0, -sg * math.cos(pitch), math.sin(pitch)))
        nrm = Vector((0, sg * math.sin(pitch), math.cos(pitch)))
        eave = Vector((xm, yc + sg * (half + ov), z_wall + 0.5 - ov * tp))
        ridge = Vector((xm, yc + 0.0, zr))
        Ls = (ridge - eave).length + 0.25
        c = (eave + ridge) / 2 + up * 0.125 - nrm * 0.25
        cbox((Lx, Ls, 0.5), tuple(c), 'Roof', rot=(a, 0, 0))
        if A2:    # six (A3: five) regular batten rows instead of courses and random patches
            nb = 4 if A4 else 5 if A3 else 6
            for k in range(nb):
                p = eave + up * (1.0 + k * (Ls - 1.6) / (nb - 0.5)) + nrm * 0.06
                cbox((Lx + 0.04, 0.42, 0.2), tuple(p), 'RoofStrip', rot=(a, 0, 0))
        n = 0 if A2 else int(Ls / courses)
        for k in range(n):
            p = eave + up * (k * courses + 0.2) + nrm * 0.05
            cbox((Lx + 0.04, 0.32, 0.13), tuple(p), 'RoofStrip', rot=(a + rr.uniform(-0.03, 0.03), 0, 0))
        for k in range(0 if A2 else int(Lx * Ls / 14)):
            t = rr.uniform(0.6, Ls - 0.8)
            px = rr.uniform(x0 + 0.8, x1 - 0.8)
            p = eave + up * t + nrm * 0.04
            cbox((rr.uniform(0.9, 1.6), courses * 0.85, 0.1), (px, p.y, p.z), 'RoofB', rot=(a, 0, 0))
        p = eave + nrm * -0.1
        cbox((Lx + 0.1, 0.45, 0.75), tuple(p), 'RoofEdge', rot=(a, 0, 0))
        for xb in (x0, x1):
            beam3((xb, eave.y + sg * 0.1, eave.z - 0.15), (xb, yc, zr + 0.05), 0.4, 0.75, 'Wood')
        if rafters:
            xs = x0 + 1.2
            while xs < x1 - 0.8:
                beam3((xs, yc + sg * half, z_wall - 0.32), (xs, yc, z_wall + half * tp - 0.32), 0.35, 0.45, 'WoodD')
                xs += 2.4
    if ridge_cap:
        cbox((Lx + 0.3, 0.8, 0.8), (xm, yc, zr + 0.05), 'RoofEdge', rot=(math.pi / 4, 0, 0))
    return zr


def gable_tri(x, yc, half, z0, zr, m='Plaster', depth=1.0):
    prism([(-half, z0), (half, z0), (0.0, zr)], depth, (x, yc, 0), m, rot=(0, 0, math.pi / 2))


def inner_skin(rot, d, u0, u1, z0, z1, holes, step=3.0):
    """A2: single-sided darker plaster on the inner face of a wall (#A89F8E), timber posts about every 3 studs
    and a top plate, all on the inner face only."""
    vi = -d + T
    keep = ('-y', '+x', '-x', '+z', '-z')
    cuts = sorted(set([u0, u1] + [x for a, b, _, _ in holes for x in (a, b) if u0 < x < u1]))
    for ua, ub in zip(cuts, cuts[1:]):
        mid = (ua + ub) / 2
        gaps = sorted((hz0, hz1) for a, b, hz0, hz1 in holes if a < mid < b)
        z = z0
        for g0, g1 in gaps:
            if g0 > z + 0.01:
                wbox(rot, ua, ub, vi, vi + 0.02, z, min(g0, z1), 'PlasterIn', drop=keep)
            z = max(z, g1)
        if z1 > z + 0.01:
            wbox(rot, ua, ub, vi, vi + 0.02, z, z1, 'PlasterIn', drop=keep)
    n = max(2, round((u1 - u0) / step))
    for k in range(n + 1):
        u = u0 + 0.35 + (u1 - u0 - 0.7) * k / n
        if any(a - 0.3 < u < b + 0.3 for a, b, hz0, hz1 in holes):
            continue
        wbox(rot, u - 0.28, u + 0.28, vi, vi + 0.24, 0.0, z1, 'Wood', drop=('-y',))
    for za, zb in ((z1 - 0.55, z1), (6.5, 6.9)):     # top plate and a mid rail breaking the plaster field
        for a, b in free_spans(u0, u1, holes, za, zb):
            wbox(rot, a, b, vi, vi + 0.3, za, zb, 'WoodD', drop=('-y',))


def vent_turret(x, y, zr):
    """A2 (borrowed from B): louvred ventilation turret on the ridge with a pyramid cap and the horse weathervane."""
    bb(x - 1.4, x + 1.4, y - 1.4, y + 1.4, zr - 2.2, zr + 0.4, 'Boards')
    for k in range(3):
        for sx, sy, w_, d_ in ((0, -1, 2.0, 0.1), (0, 1, 2.0, 0.1), (-1, 0, 0.1, 2.0), (1, 0, 0.1, 2.0)):
            bb(x + sx * 1.45 - w_ / 2, x + sx * 1.45 + w_ / 2, y + sy * 1.45 - d_ / 2, y + sy * 1.45 + d_ / 2,
               zr + 0.6 + k * 0.5, zr + 0.82 + k * 0.5, 'WoodD')
    bb(x - 1.2, x + 1.2, y - 1.2, y + 1.2, zr + 0.4, zr + 2.0, 'DarkGlass')
    for sx in (-1, 1):
        for sy in (-1, 1):
            bb(x + sx * 1.4 - 0.2, x + sx * 1.4 + 0.2, y + sy * 1.4 - 0.2, y + sy * 1.4 + 0.2, zr - 0.2, zr + 2.1, 'Wood')
    cyl(2.6, 1.9, (x, y, zr + 2.0), 'Roof', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    weathervane(x, y, zr + 3.75, 1.0)


# ================================================================ VERSION A
def build_A():
    global LIGHTS, NPC, CAMS
    FR[0], FR[1] = -4.5, 5.5
    HX, HY = 10.5, 6.5           # hall x -15..6, y -1..12
    ZW, PL = 10.0, 2.6           # eaves, plinth
    PITCH = math.radians(52)
    DOOR = (-3.5, 3.5, 0.0, 8.6)   # front door, u (x = -8..-1)
    # ---- floors
    _sec('A floors')
    bb(-14.0, 5.0, 0.0, 5.6, -0.3, 0.12, 'CobbleIn' if A3 else 'Cobble')  # aisle
    bb(-14.0, 5.0, 5.6, 11.0, -0.3, 0.08, 'Earth')                      # stalls
    bb(-8.2, -0.8, -1.0, 0.0, -0.3, 0.14, 'StoneL')                     # threshold
    bb(5.0, 6.0, 0.4, 4.8, -0.3, 0.14, 'StoneL')                        # east threshold
    YF = -9.5 if A2 else -12.5                                          # street edge of the yard
    bb(-15.5, 6.5, YF, -1.0, -0.35, 0.02, 'Earth')                      # yard
    bb(-10.5, 1.5, YF, -1.0, -0.3, 0.06, 'Cobble')                      # cobbled apron to the street
    bb(6.5, 15.5, YF, 12.5, -0.35, 0.0, 'Mud')                          # paddock
    bb(-15.5, 6.5, 12.0, 12.5, -0.35, 0.02, 'Earth')
    # ---- walls
    _sec('A walls')
    win_back = [7.125, 2.375, -2.375, -7.125]
    walls = [
        (0.0, HY, [DOOR], []),
        (math.pi, HY, [(u - 0.9, u + 0.9, 5.6, 7.2) for u in win_back], []),
        (math.pi / 2, HX, [(-4.9, -0.9, 0.0, 7.6)], []),
        (-math.pi / 2, HX, [(1.6, 3.4, 5.6, 7.2)], []),
    ]
    for rot, d, holes, _ in walls:
        span = HX if d == HY else HY
        u0, u1 = -span, span
        plinth_stones(rot, d, u0, u1, 0.0, PL, holes, seed=int(rot * 10) + 3)
        wall_body(rot, d, u0, u1, PL, ZW, holes, 'Plaster')
        framing(rot, d, u0, u1, PL, ZW, holes, rails=[5.2], step=3.0)
        # grime band over the plinth and quoins
        for a, b in free_spans(u0, u1, holes, PL, PL + 0.7):
            wbox(rot, a, b, -d - 0.03, -d + 0.02, PL + 0.05, PL + 0.75, 'Grime', drop=('+y',))
        for uc in (u0, u1 - 1.4):
            for k in range(3):
                wbox(rot, uc + (0.0 if k % 2 else 0.3) * (1 if uc < 0 else -1) - 0.1, uc + 1.5, -d - 0.42, -d + 0.1,
                     k * 0.87, k * 0.87 + 0.8, 'StoneL', drop=('+y',))
        if A2:    # darker interior plaster (lanterns must be the brightest thing in the aisle) and inner posts
            inner_skin(rot, d, u0, u1, PL, ZW, holes)
    # window frames on the back wall (stall windows) and west wall
    for u in win_back:
        stall_window(math.pi, HY, u, 5.6, lit=u in (7.125, -2.375))
    stall_window(-math.pi / 2, HX, 2.5, 5.6, lit=True)
    # door frame: heavy posts, lintel with a carved horseshoe, iron straps
    for x in (-8.3, -0.7):
        bb(x - 0.35, x + 0.35, -1.45, 0.05, 0.0, 9.1, 'Wood')
        bb(x - 0.45, x + 0.45, -1.55, 0.15, 0.0, 0.5, 'StoneD')
    bb(-9.0, 0.0, -1.55, 0.05, 8.6, 9.5, 'Wood')
    horseshoe((-4.5, -1.62, 9.9), (-math.pi / 2, 0, 0), s=0.55)
    # sliding barn doors pushed aside on an iron track
    bb(-12.4, 3.4, -1.55, -1.35, 9.0, 9.25, 'Metal')
    for xa, xb in ((-11.8, -8.1), (-0.9, 2.8)):
        bb(xa, xb, -1.85, -1.6, 0.25, 8.7, 'Door')
        for z in (0.8, 4.4, 8.1):
            bb(xa, xb, -1.95, -1.8, z - 0.25, z + 0.25, 'WoodD')
        beam3((xa + 0.25, -1.9, 1.05), (xb - 0.25, -1.9, 4.15), 0.15, 0.4, 'WoodD')
        beam3((xb - 0.25, -1.9, 4.65), (xa + 0.25, -1.9, 7.85), 0.15, 0.4, 'WoodD')
        for xr in (xa + 0.5, xb - 0.5):
            cyl(0.22, 0.15, (xr, -1.55, 9.1), 'Metal', segs=8, rot=(math.pi / 2, 0, 0))
            bb(xr - 0.08, xr + 0.08, -1.82, -1.62, 8.4, 9.15, 'Metal')
    # lanterns at the door
    if A4:    # on the door posts, 1 higher: they light the posts, the lintel and the threshold of the opening
        wall_lantern(-7.9, -1.45, 6.6, 0, -1)
        wall_lantern(-1.1, -1.45, 6.6, 0, -1)
    else:
        wall_lantern(-12.6, -1.3, 5.6, 0, -1)
        wall_lantern(3.4, -1.3, 5.6, 0, -1)
    # east doorway (to the paddock): frame and an open half-height door leaf
    bb(5.9, 6.5, 0.0, 0.55, 0.0, 8.0, 'Wood')
    bb(5.9, 6.5, 4.95, 5.5, 0.0, 8.0, 'Wood')
    bb(5.9, 6.6, 0.0, 5.5, 7.6, 8.3, 'Wood')
    stall_door((6.6, 0.2, 0.0), -math.pi / 2 - 0.25, w=2.0, h=4.2)
    stall_door((6.6, 5.2, 0.0), math.pi / 2 + 0.3, w=2.0, h=4.2)
    # ---- interior: wainscot, stalls, mangers, loft
    _sec('A stalls')
    bb(-14.0, 5.0, 10.75, 11.0, 0.0, 4.4, 'BoardsD')
    bb(-14.0, -8.6, 0.0, 0.25, 0.0, 4.0, 'BoardsD')
    bb(-0.4, 5.0, 0.0, 0.25, 0.0, 4.0, 'BoardsD')
    bb(-14.0, -13.75, 0.0, 11.0, 0.0, 4.0, 'BoardsD')
    xs = [-14.0 + 4.75 * k for k in range(5)]
    for k in range(5):
        x = xs[k]
        if 0 < k < 4:
            bb(x - 0.15, x + 0.15, 5.7, 10.75, 0.0, 4.4, 'Boards')
            bb(x - 0.22, x + 0.22, 5.7, 10.75, 4.4, 4.7, 'WoodD')
            for j in range(9):
                yy = 7.2 + j * 0.42
                cyl(0.05, 2.3, (x, yy, 4.7), 'Iron', segs=3 if A4 else 4, caps=False)
            bb(x - 0.22, x + 0.22, 7.0, 10.75, 6.95, 7.2, 'WoodD')
        xp = min(max(x, -13.75), 4.75)
        bb(xp - 0.27, xp + 0.27, 5.35, 5.85, 0.0, 10.0, 'Wood')
        bb(xp - 0.4, xp + 0.4, 5.25, 5.95, 0.0, 0.4, 'StoneD')
    opens = [-1.95, 0.0, 0.0, -1.2] if A2 else [-1.95, 0.0, -1.5, -0.35]
    for i in range(4):
        x0, x1 = xs[i] + 0.27, xs[i + 1] - 0.27
        cxs = (x0 + x1) / 2
        stall_door((x0, 5.6, 0.0), 0.0, w=2.5, h=4.3, open_a=opens[i])
        bb(x0 + 2.55, x1, 5.5, 5.75, 0.0, 4.3, 'Boards')
        bb(x0 + 2.55, x1, 5.45, 5.8, 4.1, 4.4, 'WoodD')
        manger(x1 - 1.5, 11.0, 0.0, math.pi, w=2.4)
        hay_rack(x1 - 1.5, 11.0, 4.0, math.pi, w=2.4)
        bucket(x0 + 0.7, 10.2, 0.08, 30 + i)
        name_board(cxs, 5.25, 8.6, math.pi, 40 + i)
        straw_pile(cxs - 0.4, 8.6, 0.05, 1.6, 50 + i, h=0.55, m='StrawB')
        straw_floor(x0 + 0.1, x1 - 0.1, 6.0, 10.6, 0.08, 16 if A4 else 25 if A3 else 30 if A2 else 45, 60 + i)
        bridle(xs[i + 1] - 0.3 if i < 3 else xs[i] + 0.3, 5.3, 6.6, 0, -1) if i in (0, 2) else None
    straw_floor(-13.6, 4.6, 0.3, 4.4 if A3 else 5.3, 0.12, 32 if A4 else 50 if A3 else 80 if A2 else 120, 70, m='StrawC')
    if A2:    # two horses looking over the closed half doors of the stalls seen through the main door
        horse((-6.6, 8.95, 0.0), -math.pi / 2 + 0.3, 'HorseC', 'Mane', blaze=True, full=False)
        if A3:    # grey: 0.8 nearer the aisle and head 0.5 higher, so the neck and mane show over the half door
            horse((-2.3 + 0.23, 8.95 - 0.77, 0.0), -math.pi / 2 - 0.3, 'HorseG', 'ManeL', full=False, head_up=0.35)
        else:
            horse((-2.3, 8.95, 0.0), -math.pi / 2 - 0.3, 'HorseG', 'ManeL', full=False, head_up=-0.15)
    if A3:    # straw litter strip (#A38C52, 1 wide) swept against the stall fronts
        bb(-13.9, 4.9, 4.45, 5.45, 0.1, 0.17, 'StrawB')
        straw_floor(-13.6, 4.6, 4.3, 5.4, 0.17, 18, 75, m='StrawB')
    # tie beams over the aisle (posts of the stall fronts carry the loft beam)
    for x in xs[1:4]:
        bb(x - 0.32, x + 0.32, -1.0, 12.0, 9.6, 10.35, 'Wood')
        beam3((x, 0.0, 7.6), (x, 1.6, 9.65), 0.35, 0.35, 'Wood')
    bb(-14.0, 5.0, 5.3, 5.9, 9.4, 10.0, 'Wood')
    # hayloft over the stalls: floor, rail, bales, ladder
    _sec('A loft')
    bb(-14.0, 5.0, 5.4, 11.0, 10.0, 10.4, 'BoardsD')
    for x in [-13.6 + 2.3 * k for k in range(9)]:
        bb(x - 0.12, x + 0.12, 5.45, 5.7, 10.4, 11.9, 'Wood')
    bb(-14.0, 5.0, 5.42, 5.72, 11.7, 11.95, 'WoodL')
    bale_stack(-11.0, 7.6, 10.4, math.pi / 2, [(3, 0.0), (2, 0.0)], 80)
    bale_stack(-4.0, 7.7, 10.4, math.pi / 2, [(2, 0.0), (1, 0.0)] if A3 else [(3, 0.0), (2, 0.6)], 81)
    bale_stack(1.6, 7.7, 10.4, math.pi / 2 + 0.1, [(2, 0.0), (1, 0.0)], 82)
    straw_pile(-7.4, 7.4, 10.4, 1.4, 83, h=0.7, m='Hay')
    straw_pile(3.8, 7.0, 10.4, 1.1, 84, h=0.6, m='StrawA')
    if not A3:
        bale((-1.2, 6.6, 10.4), 0.35, seed=85)
    ladder((3.9, 3.4, 0.12), (3.9, 5.25, 11.6))
    if A3:    # stepped 3-2-1 stack of smaller bales by the east exit, ends to the wall: y 0.3..2.1, aisle 3.5 left
        bale_stack(1.35, 1.2, 0.12, math.pi / 2, [(3, 0.0), (2, -0.545), (1, -1.09)], 86,
                   size=(1.8, 1.05, 0.92))      # steps go down towards the west (seen from the aisle)
    else:
        bale((2.6, 1.0, 0.12), 0.05, seed=86)
        bale((2.7, 1.0, 1.24), -0.12, seed=87)
    straw_pile(1.6, 3.6, 0.1, 1.2, 88, h=0.45, m='StrawA')
    # tack corner at the west end of the aisle
    _sec('A tack')
    saddle(-14.0, 1.4, 4.4, 0.0, 1)
    saddle(-14.0, 3.9, 4.4, 0.0, 2)
    for y in (0.7, 4.7):
        bridle(-14.0, y, 7.0, 1, 0)
    coil_rope(-14.0, 2.65, 8.6, 1, 0)
    bb(-13.95, -13.8, 0.6, 4.8, 8.1, 8.25, 'WoodL')
    for k, y in enumerate((1.2, 2.2, 3.2, 4.2)):
        horseshoe((-13.75, y, 9.1), (-math.pi / 2, 0, math.pi / 2), s=0.3)
    bb(-13.7, -12.2, 0.4, 4.8, 0.12, 1.3, 'Boards', bevel=0.05)     # tack chest
    bb(-13.75, -12.15, 0.35, 4.85, 1.3, 1.5, 'WoodD')
    bucket(-11.8, 0.7, 0.12, 90)
    bucket(-12.6, 5.0, 0.12, 91, water=False)
    pitchfork((-6.6, 0.3, 0.12), (-6.9, 0.35, 5.4))
    pitchfork((4.5, 0.3, 0.12), (4.6, 0.35, 5.2))
    bucket(2.2, 4.9, 0.12, 92)
    bucket(-6.0, 0.35, 0.12, 93, tip=True)
    sheaf(-10.6, 0.7, 0.12, 94, h=2.2)
    # hanging lanterns over the aisle
    for x in ((xs[1], xs[2], xs[3]) if A4 else (xs[1], xs[3])):    # A4: a third one on the door axis (Neon only)
        lantern(x, 2.6, 6.4, hang=1.9)
        bb(x - 0.05, x + 0.05, 2.4, 2.8, 9.4, 9.62, 'Metal')
    if A4:    # inner front wall west of the door: two more posts, a peg rail with a collar, a bridle and a pitchfork
        for x in (-13.2, -10.3):
            bb(x - 0.28, x + 0.28, 0.0, 0.3, 4.0, ZW, 'Wood', drop=('-y',))
        beam3((-14.0, 0.15, 4.2), (-12.0, 0.15, 6.4), 0.28, 0.24, 'Wood')
        bb(-13.0, -9.0, 0.25, 0.45, 6.05, 6.35, 'WoodL', drop=('-y',))
        for x in (-12.2, -10.8, -9.5):
            seg_between((x, 0.45, 6.0), (x, 0.95, 6.1), 0.07, 'WoodD', segs=4)
        torus(0.62, 0.15, (-12.2, 0.75, 5.35), 'Leather', seg=8, ring=3, rot=(math.pi / 2, 0, 0))
        torus(0.62, 0.06, (-12.2, 0.92, 5.35), 'Iron', seg=8, ring=3, rot=(math.pi / 2, 0, 0),
              a0=math.radians(200), a1=math.radians(340))
        bridle(-10.8, 0.45, 6.05, 0, 1)
        pitchfork((-9.4, 0.7, 0.12), (-9.55, 0.4, 5.6))
    # ---- roof (hidden inside): main roof, gables, cross gable with the hayloft door and the hoist
    _sec('A roof')
    with roof():
        zr = gable_roof(-16.7, 7.7, 5.5, 6.5, ZW, PITCH, 1.9, 5, over_back=0.15 if A3 else None)
        for x, sg in ((-15.0, 1), (6.0, -1)):
            gable_tri(x + sg * 0.5, 5.5, 6.5, ZW, zr - 0.3)
            if A2:
                gable_tri(x + sg * 1.01, 5.5, 6.5 - 0.1, ZW, zr - 0.45, m='PlasterIn', depth=0.02)
            # gable framing (outer face)
            fx = x - sg * 0.2
            bb(fx - 0.28, fx + 0.28, -0.8, 11.8, ZW, ZW + 0.55, 'WoodD')
            bb(fx - 0.28, fx + 0.28, 5.2, 5.8, 14.2 if (A3 and sg > 0) else ZW, zr - 0.6, 'Wood')
            if A3 and sg > 0:    # loft door on the back (west) gable: frame, dark opening, open leaf, hoist stub
                bb(fx - 0.35, fx + 0.3, 4.2, 4.55, ZW + 0.55, 14.2, 'Wood')
                bb(fx - 0.35, fx + 0.3, 6.45, 6.8, ZW + 0.55, 14.2, 'Wood')
                bb(fx - 0.45, fx + 0.3, 4.0, 7.0, 10.55, 10.85, 'WoodD')
                bb(fx - 0.35, fx + 0.3, 4.55, 6.45, 10.85, 13.4, 'DarkGlass')
                bb(fx - 0.45, fx + 0.3, 4.1, 6.9, 13.4, 13.75, 'WoodD')
                bb(fx - 0.6, fx - 0.4, 6.85, 8.8, 10.95, 13.3, 'Boards')
                beam3((fx - 0.65, 7.0, 11.2), (fx - 0.65, 8.65, 13.05), 0.12, 0.28, 'WoodD')
                bb(fx - 2.4, fx + 0.3, 5.15, 5.85, 14.25, 14.85, 'Wood')
                bale((fx - 0.2, 5.5, 10.85), 0.08, size=(1.8, 1.05, 0.92), seed=98)   # bale poking out: a hayloft
            bb(fx - 0.28, fx + 0.28, 1.8, 9.2, 14.2, 14.7, 'WoodD')
            for sy in (-1, 1):
                beam3((fx, 5.5 + sy * 5.6, ZW + 0.5), (fx, 5.5 + sy * 0.4, 14.2), 0.5, 0.5, 'Wood')
                beam3((fx, 5.5 + sy * 2.4, 14.7), (fx, 5.5 + sy * 0.4, 16.4), 0.45, 0.45, 'Wood')
            # hay vent under the apex
            bb(fx - 0.3, fx + 0.3, 4.6, 6.4, 15.0, 16.0, 'DarkGlass')
        # cross gable over the door
        CX0, CX1, CZ = -9.0, 0.0, 13.0
        holes = [(-1.4, 1.4, 10.3, 12.8)]
        FR[0] = -4.5
        wall_body(0.0, HY, -4.5, 4.5, ZW, CZ, holes, 'Plaster')
        framing(0.0, HY, -4.5, 4.5, ZW, CZ, holes, rails=[], step=2.2, braces=False)
        for x in (CX0, CX1):
            bb(x - 0.5, x + 0.5, -1.0, 1.8, ZW, CZ, 'Plaster')
        czr = CZ + 0.5 + 4.5 * math.tan(math.radians(46))
        prism([(-4.5, CZ), (4.5, CZ), (0.0, czr - 0.3)], 1.0, (-4.5, -0.5, 0), 'Plaster')
        bb(-9.1, 0.1, -1.3, -0.95, CZ - 0.2, CZ + 0.35, 'WoodD')
        bb(-4.8, -4.2, -1.3, -0.95, CZ, czr - 0.8, 'Wood')
        for sg in (-1, 1):
            beam3((-4.5 + sg * 4.0, -1.15, CZ + 0.3), (-4.5 + sg * 0.4, -1.15, czr - 1.2), 0.35, 0.45, 'Wood')
        # cross roof: ridge along Y
        for sg in (-1, 1):
            a = math.radians(46)
            up = Vector((-sg * math.cos(a), 0, math.sin(a)))
            nrm = Vector((sg * math.sin(a), 0, math.cos(a)))
            eave = Vector((-4.5 + sg * (4.5 + 1.4), 0.0, CZ + 0.5 - 1.4 * math.tan(a)))
            ridge = Vector((-4.5, 0.0, czr))
            Ls = (ridge - eave).length + 0.2
            for y0, y1, m, off in ((-3.0, 5.4, 'Roof', -0.25),):
                c = (eave + ridge) / 2 + up * 0.1 + nrm * off
                cbox((Ls, y1 - y0, 0.5), (c.x, (y0 + y1) / 2, c.z), m, rot=(0, sg * a, 0))
            for k in range(int(Ls / 1.05)):
                p = eave + up * (k * 1.05 + 0.2) + nrm * 0.05
                cbox((0.32, 8.4, 0.13), (p.x, 1.2, p.z), 'RoofStrip', rot=(0, sg * a, 0))
            p = eave - nrm * 0.1
            cbox((0.45, 8.5, 0.75), (p.x, 1.15, p.z), 'RoofEdge', rot=(0, sg * a, 0))
            beam3((eave.x + sg * 0.1, -3.05, eave.z - 0.15), (-4.5, -3.05, czr + 0.05), 0.4, 0.75, 'Wood')
        cbox((0.8, 8.4, 0.8), (-4.5, 1.2, czr + 0.05), 'RoofEdge', rot=(0, math.pi / 4, 0))
        # carved finial: crossed horse heads on the bargeboards
        horse_head((-4.5 + 0.15, -3.1, czr - 0.2), 0.75, 0.3, 0.0, 'Wood')
        horse_head((-4.5 - 0.15, -3.1, czr - 0.2), 0.75, 0.3, 0.0, 'Wood', flip=True)
        # hayloft door (one leaf swung open against the gable), lintel and sill
        bb(-6.0, -3.0, -1.35, -0.9, 10.0, 10.35, 'WoodD')
        bb(-6.0, -3.0, -1.35, -0.9, 12.8, 13.2, 'WoodD')
        bb(-8.6, -6.05, -1.55, -1.3, 10.4, 12.8, 'Door')
        beam3((-8.5, -1.6, 10.6), (-6.2, -1.6, 12.6), 0.15, 0.3, 'WoodD')
        bb(-5.9, -3.1, 0.2, 0.3, 10.3, 12.8, 'DarkGlass')
        # hoist beam with pulley, rope and a hanging bale; lantern under the beam
        bb(-4.85, -4.15, -5.6, 1.0, 14.4, 15.1, 'Wood')
        beam3((-4.5, -1.2, 13.25), (-4.5, -3.2, 14.45), 0.45, 0.45, 'Wood')
        pulley(-4.5, -5.1, 14.4)
        # loft platform behind the hayloft door with two bales
        bb(-9.0, 0.0, -0.1, 2.2, 9.9, 10.3, 'BoardsD')
        bale((-6.4, 1.2, 10.3), 0.1, seed=95)
        bale((-2.8, 1.1, 10.3), -0.2, seed=96)
        if A2:
            vent_turret(1.6, 5.5, zr)
        else:
            weathervane(4.2, 5.5, zr + 0.4, 1.1)
            cbox((1.0, 1.0, 0.6), (4.2, 5.5, zr + 0.35), 'Metal', rot=(math.pi / 4, 0, 0))
    hanging_bale(-4.5, -5.1, 13.8, 10.1, 97)
    lantern(-2.9, -1.95, 11.2, hang=1.5)
    beam3((-2.9, -1.0, 14.0), (-2.9, -1.95, 14.0), 0.12, 0.12, 'Metal')
    # sign on the east corner
    sign(5.6, -1.0, 9.0, 0, -1)
    # ---- yard
    _sec('A yard')
    S = 3.0 if A2 else 0.0      # A2: the yard is 3 studs shorter (street edge y -9.5)
    cart(-12.6, -3.25 if A3 else -3.4 if A2 else -5.0, 0.0, -math.pi / 2 + (0.06 if A2 else 0.12), seed=3)
    bale_stack(4.0, -3.1, 0.02, math.pi / 2, [(3, 0.0), (2, 0.0), (1, 0.0 if A2 else 0.15)], 100)
    sheaf(1.4, -4.6, 0.04, 101, h=2.6, lean=0.08)
    sheaf(0.6, -3.4, 0.04, 102, h=2.4, lean=-0.06)
    sheaf(-15.3 if A2 else -14.2, -7.4 if A2 else -10.4, 0.0, 103, h=2.5)
    sheaf(-14.9 if A2 else -13.1, -8.2 if A3 else -8.7 if A2 else -11.2, 0.0, 104, h=2.3, lean=0.1)
    trough_wood(-8.4 + (1.0 if A2 else 0), -8.3 + S * 0.55, 0.04, 0.0, l=3.4)
    tether_rail(-8.4 + (1.0 if A2 else 0), -9.3 + S * 0.55, 0.0, 0.0, l=5.2, seed=1)
    bucket(-5.6 + (1.2 if A2 else 0), -8.0 + S * 0.5, 0.06, 105)
    bucket(-11.0 + (0.4 if A2 else 0), -8.8 + S * 0.1, 0.02, 106, water=False)
    straw_pile(5.0, -6.2, 0.0, 1.5, 107, h=0.65, m='StrawA')
    straw_floor(-14.0, 5.5, -11.5 + S * 0.9, -1.6, 0.06, 45 if A4 else 70 if A3 else 90 if A2 else 140, 108, m='StrawC')
    # bales stacked against the west gable under the overhang (back/side view)
    bale_stack(-16.4, 6.0, 0.0, 0.0, [(3, 0.0), (2, 0.0), (1, 0.0)] if A2 else [(4, 0.0), (3, 0.0), (1, -0.7)], 109)
    # ---- paddock
    _sec('A paddock')
    YP = -11.6 + S
    YB = 12.0 if A3 else 12.4     # A3: back fence pulled in, the model fits the 22-deep lot
    fence([(6.3, -1.3), (6.8, YP), (15.4, YP), (15.4, YB), (6.2, YB)], 0.0, step=3.0, seed=4,
          gate=(1, 0.45, 0.9))
    gate_leaf((6.8 + 8.6 * 0.9, YP, 0.0), math.pi - (1.4 if A3 else 0.6) if A2 else math.pi + 0.85, w=3.6)
    trough_stone(13.6, 5.0, 0.0, math.pi / 2)
    if A2:
        tether_rail(12.0, 10.7, 0.0, 0.0, l=4.6, seed=2)
        # a horse in the paddock, broadside to the street, head up: the stable reads as a stable from the road
        if A4:    # turned a little towards the street (3/4 to the camera), nearer the front fence, with a blaze
            horse((9.6, -5.6, 0.0), -0.15, 'HorseB', 'Mane', blaze=True, full=True, head_up=0.25)
        else:
            horse((9.9, -5.0, 0.0), 0.1, 'HorseB', 'Mane', blaze=False, full=True, head_up=0.25)
        for i, (x, y, h_, ln) in enumerate(((13.4, -0.2, 2.5, 0.06), (13.5, -2.2, 2.3, -0.08), (12.6, 1.6, 2.4, 0.0))):
            sheaf(x, y, 0.0, 140 + i, h=h_, lean=ln)
    else:
        tether_rail(11.2, -10.6, 0.0, 0.0, l=4.6, seed=2)
    # round hay feeder with a bale
    for k in range(10):
        a = 2 * math.pi * k / 10
        seg_between((11.0 + math.cos(a) * 1.5, -1.5 + math.sin(a) * 1.5, 0.0),
                    (11.0 + math.cos(a) * 1.9, -1.5 + math.sin(a) * 1.9, 2.4), 0.07, 'Iron', segs=4)
    torus(1.9, 0.08, (11.0, -1.5, 2.4), 'Iron', seg=12, ring=3)
    torus(1.55, 0.08, (11.0, -1.5, 0.5), 'Iron', seg=12, ring=3)
    ico(1.5, (11.0, -1.5, 1.1), 'Hay', sub=1, scale=(1.0, 1.0, 0.85), jitter=0.15, seed=110)
    straw_pile(11.6 if A3 else 13.6 if A2 else 13.0, -7.0 if A3 else -7.2 if A2 else -6.2, 0.0, 1.3, 111, h=0.5, m='StrawC')
    sheaf(14.3, 10.6, 0.0, 112, h=2.4)
    lantern(7.2, YP, 4.1, hang=0.0)
    cbox((0.4, 0.4, 0.9), (7.2, YP, 3.7), 'Wood')
    # mounting block
    bb(8.0, 9.6, 8.5, 10.4, 0.0, 0.8, 'StoneM', bevel=0.06)
    bb(8.0, 9.6, 9.4, 10.4, 0.8, 1.6, 'StoneM', bevel=0.06)
    stones = ((15.6, -8.0, 1.0), (14.8, 10.8, 1.1), (-15.8, -8.0, 1.0), (6.0, 11.1, 0.8)) if A3 else \
        ((15.6, -8.7, 1.0), (14.8, 11.6, 1.1), (-15.8, -8.7, 1.0), (6.0, 11.7, 0.8)) if A2 else \
        ((15.6, -12.0, 1.0), (14.8, 12.8, 1.2), (-15.8, -12.0, 1.1), (6.0, 12.8, 0.9))
    for i, (x, y, s) in enumerate(stones):
        ico(s, (x, y, 0.1), 'StoneD', sub=0 if (A4 and y > 0) else 1, scale=(1.2, 1.0, 0.7), jitter=0.25, seed=120 + i)
        ico(s * 0.6, (x + 0.1, y, s * 0.55), 'Moss', sub=0, scale=(1.3, 1.1, 0.35), jitter=0.2, seed=130 + i)
    # game point lights (<= 6) and NPC spots
    LIGHTS = [
        ((-7.9, -2.35, 7.2), 300.0) if A4 else ((-12.6, -2.2, 6.2), 320.0),          # door lanterns
        ((-1.1, -2.35, 7.2), 300.0) if A4 else ((3.4, -2.2, 6.2), 320.0),
        ((xs[2] if A4 else xs[1], 2.6, 6.6), 460.0 if A4 else 420.0),     # aisle lanterns (A4: door axis + east)
        ((xs[3], 2.6, 6.6), 420.0),
        ((-2.9, -1.95, 11.6), 300.0),                                    # hoist lantern
        ((7.2, YP, 4.6), 260.0),                                         # paddock gate lantern
    ]
    NPC = {'stablemaster': (-2.2, -5.4), 'trainer': (1.8, -7.0)} if A2 else \
        {'stablemaster': (-2.2, -6.2), 'trainer': (1.6, -8.6)}
    CAMS = {
        1: ((19.0, -29.0, 5.6), (-3.5, 0.0, 8.0), 20),
        2: ((-33.0, 34.0, 15.0), (-2.0, 3.0, 7.0), 24),
        3: ((-13.0, 2.9, 5.2), (4.0, 3.4, 6.6), 16) if A3 else ((-12.6, 1.2, 5.2), (4.0, 5.6, 7.6), 16),
    }


# ================================================================ VERSION B
def board_wall(rot, d, u0, u1, z0, z1, holes, step=1.05):
    """Dark vertical boards with proud battens, a sill and a wall plate (outer face)."""
    wall_body(rot, d, u0, u1, z0, z1, holes, 'Boards')
    u = u0 + 0.5
    while u < u1 - 0.3:
        spans = [(z0, z1)]
        for a, b, hz0, hz1 in holes:
            if a - 0.1 < u < b + 0.1:
                spans = [(s0, min(s1, hz0)) for s0, s1 in spans] + [(max(s0, hz1), s1) for s0, s1 in spans]
        for s0, s1 in spans:
            if s1 - s0 > 0.2:
                wbox(rot, u - 0.09, u + 0.09, -d - 0.12, -d + 0.02, s0, s1, 'BoardsD', drop=('+y', '-z', '+z'))
        u += step
    for za, zb in ((z0, z0 + 0.45), (z1 - 0.5, z1)):
        for a, b in free_spans(u0, u1, holes, za, zb):
            wbox(rot, a, b, -d - 0.22, -d + 0.02, za, zb, 'Wood', drop=('+y',))
    for uc in (u0 + 0.35, u1 - 0.35):
        wbox(rot, uc - 0.4, uc + 0.4, -d - 0.25, -d + 0.05, z0, z1, 'Wood', drop=('+y',))


def build_B():
    global LIGHTS, NPC, CAMS
    BX, BY = 1.0, 3.0          # barn centre
    HX, HY = 7.0, 9.0          # barn x -6..8, y -6..12
    ZW, PL = 7.2, 1.8
    AR, AZ = 7.6, 14.5         # arch half-width and height above the eaves
    FR[0], FR[1] = BX, BY

    def zprof(dx, inset=0.0):
        t = min(1.0, abs(dx) / (AR - inset))
        return ZW + (AZ - inset) * math.sqrt(max(0.0, 1 - t * t))

    def dtop(x):              # arched door head
        t = min(1.0, abs(x - 1.0) / 3.5)
        return 8.4 + 1.8 * math.sqrt(max(0.0, 1 - t * t))
    # ---- floors
    _sec('B floors')
    bb(-5.0, 3.0, -5.0, 11.0, -0.3, 0.12, 'Cobble')
    bb(3.0, 7.0, -5.0, 11.0, -0.3, 0.08, 'Earth')
    bb(-2.5, 4.5, -6.0, -5.0, -0.3, 0.14, 'StoneL')
    bb(-6.5, 9.5, -12.5, -6.0, -0.35, 0.02, 'Earth')
    bb(-2.5, 4.5, -12.5, -6.0, -0.3, 0.06, 'Cobble')
    bb(-16.0, -6.0, -8.0, 12.5, -0.3, 0.06, 'Sand')
    bb(-16.0, -6.5, -12.5, -8.0, -0.35, 0.02, 'Earth')
    bb(9.5, 15.5, -12.5, 12.5, -0.35, 0.0, 'Mud')
    bb(-6.0, 9.5, 12.0, 12.5, -0.35, 0.02, 'Earth')
    # ---- side walls: stone plinth + boards
    _sec('B walls')
    east_win = [-5.0, -1.0, 3.0, 7.0]           # stall windows (u = y - 3)
    sides = [(math.pi / 2, HX, [(u - 0.9, u + 0.9, 4.4, 6.0) for u in east_win]),
             (-math.pi / 2, HX, [(-7.5, -1.5, 0.0, 6.4), (0.5, 6.5, 0.0, 6.4)])]
    for rot, d, holes in sides:
        plinth_stones(rot, d, -HY, HY, 0.0, PL, [h for h in holes if h[2] < PL], seed=int(rot * 10) + 7)
        board_wall(rot, d, -HY, HY, PL, ZW, holes)
    for u in east_win:
        stall_window(math.pi / 2, HX, u, 4.4, lit=u in (-1.0, 7.0))
    # west openings to the riding yard: heavy posts and lintels with knee braces
    for a, b in ((-7.5, -1.5), (0.5, 6.5)):
        for u in (a, b):
            bb(-6.45, -5.55, BY - u - 0.4, BY - u + 0.4, 0.0, ZW, 'Wood')
        bb(-6.5, -5.5, BY - b - 0.4, BY - a + 0.4, 6.3, 7.0, 'WoodD')
        for u, sg in ((a, -1), (b, 1)):
            beam3((-6.6, BY - u + sg * 0.3, 5.0), (-6.6, BY - u - sg * 1.3, 6.35), 0.3, 0.3, 'Wood')
    # ---- gable ends: vertical boards up to the arch (front with the arched door and the hayloft door)
    for yf, sgn, front in ((-6.0, -1, True), (12.0, 1, False)):
        x = -6.0
        while x < 8.0 - 1e-3:
            xa, xb = x, min(x + 0.95, 8.0)
            xc = (xa + xb) / 2
            top = zprof(xc - BX) - 0.15
            gaps = []
            if front:
                if -2.5 < xc < 4.5:
                    gaps.append((0.0, dtop(xc)))
                if 0.0 < xc < 2.0 + 0.0:
                    gaps.append((12.0, 15.2))
            else:
                if -0.8 < xc < 2.8:
                    gaps.append((0.0, 7.2))
                if 0.4 < xc < 1.6:
                    gaps.append((13.0, 15.0))
            z = 0.0
            pieces = []
            for g0, g1 in sorted(gaps):
                if g0 > z:
                    pieces.append((z, g0))
                z = max(z, g1)
            pieces.append((z, top))
            for z0, z1 in pieces:
                if z1 - z0 < 0.05:
                    continue
                # stone plinth below PL, boards above
                yin, yout = yf - sgn * 1.0, yf + sgn * 0.25
                if z0 < PL:
                    bb(xa, xb, min(yin, yout), max(yin, yout), z0, min(z1, PL), 'StoneM')
                for zz0, zz1 in ((max(z0, PL), min(z1, ZW)), (max(z0, PL, ZW), z1)):
                    if zz1 - zz0 < 0.05:
                        continue
                    z1_ = zz1
                    with (roof() if zz0 >= ZW - 1e-3 else _nullctx()):
                        yb0 = yf - sgn * 0.6
                        bb(xa, xb, min(yf, yb0), max(yf, yb0), zz0, z1_, 'Boards' if int(xa * 2) % 3 else 'BoardsD',
                           drop=('-z', '+z') + (('-x',) if xa > -5.9 else ()) + (('+x',) if xb < 7.9 else ()))
                        if xb < 7.9:
                            yb1 = yf + sgn * 0.13
                            bb(xb - 0.1, xb + 0.1, min(yf, yb1), max(yf, yb1), zz0, z1_, 'BoardsD',
                               drop=('-z', '+z', '+y' if sgn < 0 else '-y'))
            x = xb
        # sill plate across the gable and the eave tie
        bb(-6.3, 8.3, yf - 0.35 if sgn < 0 else yf, yf if sgn < 0 else yf + 0.35, PL, PL + 0.45, 'Wood')
        if front:
            bb(-6.3, -2.6, yf - 0.35, yf, ZW - 0.5, ZW, 'Wood')
            bb(4.6, 8.3, yf - 0.35, yf, ZW - 0.5, ZW, 'Wood')
        else:
            bb(-6.3, 8.3, yf, yf + 0.35, ZW - 0.5, ZW, 'Wood')
    # carved arched door frame with a keystone and a gold horseshoe
    for x in (-2.85, 4.85):
        bb(x - 0.4, x + 0.4, -6.55, -5.0, 0.0, 8.4, 'Wood')
        bb(x - 0.55, x + 0.55, -6.65, -4.9, 0.0, 0.6, 'StoneD')
    pts = [(1.0 + 3.85 * math.cos(math.pi * k / 8), 8.4 + 2.05 * math.sin(math.pi * k / 8)) for k in range(9)]
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        beam3((xa, -6.4, za), (xb, -6.4, zb), 0.7, 0.8, 'Wood')
    bb(0.45, 1.55, -6.75, -6.0, 9.9, 11.0, 'StoneL', bevel=0.08)
    horseshoe((1.0, -6.82, 10.45), (-math.pi / 2, 0, 0), s=0.38, m='Gold')
    # door leaves swung open flat against the front wall
    for xa, xb in ((-6.0, -2.6), (4.6, 8.0)):
        bb(xa, xb, -6.95, -6.65, 0.2, 8.6, 'Door')
        for z in (0.8, 4.4, 8.0):
            bb(xa + 0.1, xb - 0.1, -7.1, -6.9, z - 0.25, z + 0.25, 'WoodD')
        for z in (0.8, 8.0):
            bb((xb - 1.2) if xa < 0 else xa + 0.1, (xb - 0.1) if xa < 0 else xa + 1.2, -7.18, -7.05, z - 0.08, z + 0.08,
               'Metal')
        beam3((xa + 0.3, -7.05, 1.05), (xb - 0.3, -7.05, 4.15), 0.15, 0.4, 'WoodD')
        beam3((xb - 0.3, -7.05, 4.65), (xa + 0.3, -7.05, 7.75), 0.15, 0.4, 'WoodD')
    # ---- the round roof (outer slates, courses, flared eaves), ribs, bargeboards and the crossed horse heads
    _sec('B roof')
    N = 12
    prof = [(AR + 1.25, ZW - 0.85), (AR + 0.2, ZW - 0.1)] + \
        [(AR * math.cos(math.pi / 2 * k / N), ZW + AZ * math.sin(math.pi / 2 * k / N)) for k in range(N + 1)]
    Y0, Y1 = -7.4, 13.4
    rr = random.Random(21)
    with roof():
        for sg in (-1, 1):
            for i, ((ax, az), (bx_, bz)) in enumerate(zip(prof, prof[1:])):
                if math.hypot(bx_ - ax, bz - az) < 0.05:
                    continue
                pa = Vector((BX + sg * ax, 0, az))
                pb = Vector((BX + sg * bx_, 0, bz))
                dv = pb - pa
                ln = dv.length
                th = -math.atan2(dv.z, dv.x)
                nrm = Vector((dv.z, 0, -dv.x)).normalized()
                if nrm.dot((pa + pb) / 2 - Vector((BX, 0, ZW - 2))) < 0:
                    nrm = -nrm
                c = (pa + pb) / 2 + nrm * 0.25
                cbox((ln + 0.12, Y1 - Y0, 0.5), (c.x, (Y0 + Y1) / 2, c.z), 'Roof', rot=(0, th, 0))
                q = pa + dv * 0.15 + nrm * 0.55
                cbox((0.34, Y1 - Y0 + 0.05, 0.14), (q.x, (Y0 + Y1) / 2, q.z), 'RoofStrip', rot=(0, th, 0))
                if ln > 1.4:
                    q = pa + dv * 0.62 + nrm * 0.55
                    cbox((0.34, Y1 - Y0 + 0.05, 0.14), (q.x, (Y0 + Y1) / 2, q.z), 'RoofStrip', rot=(0, th, 0))
                for k in range(int(ln * 1.3)):
                    t = rr.uniform(0.1, 0.9)
                    q = pa + dv * t + nrm * 0.53
                    cbox((ln * 0.35, rr.uniform(1.0, 1.8), 0.1), (q.x, rr.uniform(Y0 + 1, Y1 - 1), q.z), 'RoofB',
                         rot=(0, th, 0))
                if i == 0:
                    q = pa + nrm * 0.15
                    cbox((0.6, Y1 - Y0 + 0.1, 0.8), (q.x, (Y0 + Y1) / 2, q.z), 'RoofEdge', rot=(0, th, 0))
                # bargeboards on both gables, ribs inside
                for yb in (Y0 - 0.1, Y1 + 0.1):
                    qa, qb = pa + nrm * 0.2, pb + nrm * 0.2
                    beam3((qa.x, yb, qa.z), (qb.x, yb, qb.z), 0.5, 0.95, 'Wood')
                if i >= 1 and i % 2 == 1:
                    pb = Vector((BX + sg * prof[min(i + 2, len(prof) - 1)][0], 0, prof[min(i + 2, len(prof) - 1)][1]))
                    for yr in (-3.6, 0.9, 5.4, 9.9):
                        qa, qb = pa - nrm * 0.45, pb - nrm * 0.45
                        beam3((qa.x, yr, qa.z), (qb.x, yr, qb.z), 0.45, 0.55, 'WoodD')
        cbox((1.0, Y1 - Y0 + 0.3, 1.0), (BX, (Y0 + Y1) / 2, ZW + AZ + 0.55), 'RoofEdge', rot=(0, math.pi / 4, 0))
        # crossed horse heads over the front apex (carved bargeboard ends)
        apex = ZW + AZ + 0.2
        for sg in (-1, 1):
            # crossed bargeboard ends ("koniki"): a board from the arch over the apex ending in an outward head
            beam3((BX - sg * 2.4, Y0 - 0.2, apex - 2.2), (BX + sg * 1.5, Y0 - 0.2, apex + 1.1), 0.55, 0.95, 'Wood')
            pts2 = [((x if sg > 0 else -x) * 1.75, z * 1.75) for x, z in HEAD]
            if sg < 0:
                pts2 = pts2[::-1]
            prism(pts2, 0.55, (BX + sg * 1.05, Y0 - 0.2, apex + 0.55), 'Wood')
            for k in range(3):        # carved mane notches
                cbox((0.3, 0.62, 0.3), (BX + sg * (1.35 + k * 0.32), Y0 - 0.2, apex + 1.6 + k * 0.55), 'WoodD',
                     rot=(0, sg * 0.7, 0))
            cbox((0.28, 0.62, 0.2), (BX + sg * 3.15, Y0 - 0.28, apex + 2.65), 'WoodL')   # eye
        # back apex: a single carved head
        prism([(x * 1.2, z * 1.2) for x, z in HEAD], 0.45, (BX - 1.0, Y1 + 0.15, apex - 0.4), 'Wood')
        # hayloft door: frame, one open leaf, dark inside; loft platform with bales behind it
        bb(-0.2, 2.2, -6.45, -6.0, 11.6, 12.0, 'WoodD')
        bb(-0.2, 2.2, -6.45, -6.0, 15.2, 15.6, 'WoodD')
        for x in (-0.2, 2.2):
            bb(x - 0.25, x + 0.25, -6.5, -6.0, 11.6, 15.6, 'Wood')
        bb(-2.6, -0.45, -6.75, -6.5, 12.0, 15.2, 'Door')
        beam3((-2.5, -6.8, 12.3), (-0.6, -6.8, 14.9), 0.15, 0.3, 'WoodD')
        bb(-0.2, 2.2, -4.8, -4.7, 12.0, 15.2, 'DarkGlass')
        bb(-4.0, 6.0, -6.0, -1.5, 11.6, 12.0, 'BoardsD')
        bale((-0.4, -3.6, 12.0), 0.15, seed=200)
        bale((3.6, -3.2, 12.0), -0.1, seed=201)
        # hoist beam
        bb(0.65, 1.35, -11.0, -2.0, 17.3, 18.1, 'Wood')
        beam3((1.0, -6.6, 15.9), (1.0, -8.6, 17.35), 0.45, 0.45, 'Wood')
        pulley(1.0, -10.4, 17.3)
        # ventilation cupola with the weathervane
        cz = ZW + AZ - 0.4
        bb(-0.4, 2.4, 1.6, 4.4, cz, cz + 2.6, 'Boards')
        for k in range(3):
            for sx, sy, w_, d_ in ((0, -1, 2.0, 0.1), (0, 1, 2.0, 0.1), (-1, 0, 0.1, 2.0), (1, 0, 0.1, 2.0)):
                bb(1.0 + sx * 1.45 - w_ / 2, 1.0 + sx * 1.45 + w_ / 2, 3.0 + sy * 1.45 - d_ / 2, 3.0 + sy * 1.45 + d_ / 2,
                   cz + 1.0 + k * 0.5, cz + 1.22 + k * 0.5, 'WoodD')
        for sx in (-1, 1):
            for sy in (-1, 1):
                bb(1.0 + sx * 1.4 - 0.2, 1.0 + sx * 1.4 + 0.2, 3.0 + sy * 1.4 - 0.2, 3.0 + sy * 1.4 + 0.2, cz + 0.8,
                   cz + 2.7, 'Wood')
        cyl(2.6, 1.9, (1.0, 3.0, cz + 2.6), 'Roof', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
        weathervane(1.0, 3.0, cz + 4.4, 1.15)
    hanging_bale(1.0, -10.4, 16.7, 11.0, 202)
    lantern(1.0, -8.6, 13.1, hang=2.6)
    # ---- interior: tie beams, stalls along the east wall, hayloft, tack
    _sec('B stalls')
    for yr in (-3.6, 0.9, 5.4, 9.9):
        bb(-6.0, 8.0, yr - 0.32, yr + 0.32, 7.4, 8.0, 'Wood')
        for sg in (-1, 1):
            beam3((BX + sg * 6.8, yr, 5.4), (BX + sg * 5.2, yr, 7.45), 0.35, 0.35, 'Wood')
    bb(-5.0, -4.75, -5.0, 11.0, 0.0, 3.6, 'BoardsD')
    bb(6.75, 7.0, -5.0, 11.0, 0.0, 4.2, 'BoardsD')
    ys = [-5.0 + 4.0 * k for k in range(5)]
    for k, y in enumerate(ys):
        if 0 < k < 4:
            bb(3.2, 6.75, y - 0.15, y + 0.15, 0.0, 4.2, 'Boards')
            bb(3.2, 6.75, y - 0.22, y + 0.22, 4.2, 4.5, 'WoodD')
            for j in range(7):
                cyl(0.05, 2.1, (4.4 + j * 0.38, y, 4.5), 'Iron', segs=4, caps=False)
            bb(4.2, 6.75, y - 0.22, y + 0.22, 6.6, 6.85, 'WoodD')
        yp = min(max(y, -4.75), 10.75)
        bb(2.75, 3.25, yp - 0.27, yp + 0.27, 0.0, 8.0, 'Wood')
        bb(2.65, 3.35, yp - 0.4, yp + 0.4, 0.0, 0.4, 'StoneD')
    opens = [1.55, 0.0, 0.25, 1.3]
    for i in range(4):
        y0, y1 = ys[i] + 0.27, ys[i + 1] - 0.27
        stall_door((3.0, y0, 0.0), math.pi / 2, w=2.3, h=4.2, open_a=opens[i])
        bb(2.85, 3.1, y0 + 2.35, y1, 0.0, 4.2, 'Boards')
        bb(2.8, 3.15, y0 + 2.35, y1, 4.0, 4.3, 'WoodD')
        manger(6.95, y1 - 1.4, 0.0, math.pi / 2, w=2.2)
        hay_rack(6.95, y1 - 1.4, 3.9, math.pi / 2, w=2.2)
        bucket(6.2, y0 + 0.6, 0.08, 230 + i)
        name_board(2.72, (y0 + y1) / 2, 8.6, -math.pi / 2, 240 + i)
        straw_pile(5.0, (y0 + y1) / 2 + 0.3, 0.05, 1.5, 250 + i, h=0.55)
        straw_floor(3.4, 6.6, y0 + 0.1, y1 - 0.1, 0.08, 22, 260 + i)
        if i in (0, 2):
            bridle(2.72, ys[i + 1] - 0.2 if i < 3 else y0, 6.6, -1, 0)
    straw_floor(-4.6, 2.6, -4.8, 10.6, 0.12, 90, 270, m='StrawC')
    # hayloft over the stalls and across the back
    _sec('B loft')
    bb(3.0, 7.0, -5.0, 11.0, 8.0, 8.4, 'BoardsD')
    bb(-5.0, 3.0, 7.6, 11.0, 8.0, 8.4, 'BoardsD')
    for x in (-4.6, -0.8):
        bb(x - 0.27, x + 0.27, 7.35, 7.85, 0.0, 8.0, 'Wood')
    bb(-5.0, 3.0, 7.3, 7.9, 7.4, 8.0, 'Wood')
    for y in [-4.6 + 2.0 * k for k in range(7)]:
        bb(2.8, 3.05, y - 0.12, y + 0.12, 8.4, 9.9, 'Wood')
    bb(2.78, 3.08, -5.0, 7.6, 9.7, 9.95, 'WoodL')
    for x in [-4.6 + 2.0 * k for k in range(4)]:
        bb(x - 0.12, x + 0.12, 7.4, 7.65, 8.4, 9.9, 'Wood')
    bb(-5.0, 3.0, 7.38, 7.68, 9.7, 9.95, 'WoodL')
    bale_stack(5.2, -1.5, 8.4, 0.0, [(3, 0.0), (2, 0.0)], 280)
    bale_stack(5.2, 5.5, 8.4, 0.0, [(3, 0.2), (2, 0.0)], 281)
    bale_stack(-2.0, 9.6, 8.4, math.pi / 2, [(3, 0.0), (2, 0.4)], 282)
    straw_pile(5.0, 2.2, 8.4, 1.2, 283, h=0.6, m='Hay')
    straw_pile(1.6, 8.8, 8.4, 1.2, 284, h=0.6, m='StrawA')
    ladder((-3.0, 6.1, 0.12), (-3.0, 7.65, 9.3))
    # tack wall on the west side (between the openings) and by the door
    _sec('B tack')
    saddle(-5.0, 3.5, 4.0, 0.0, 3)
    saddle(-4.4, -5.0, 4.2, math.pi / 2, 4)
    bridle(-3.5, -5.0, 6.4, 0, 1)
    bridle(-5.0, 2.9, 6.6, 1, 0)
    coil_rope(-5.0, 4.1, 7.0, 1, 0)
    for k, y in enumerate((2.9, 3.5, 4.1)):
        horseshoe((-4.85, y, 7.6 + (0.3 if k == 1 else 0.0)), (-math.pi / 2, 0, math.pi / 2), s=0.26)
    bb(-4.95, -3.6, -4.9, -3.6, 0.12, 1.2, 'Boards', bevel=0.05)
    bb(-5.0, -3.55, -4.95, -3.55, 1.2, 1.4, 'WoodD')
    bucket(-3.2, -4.4, 0.12, 290)
    bucket(-4.2, 11.0, 0.12, 291, water=False)
    bucket(2.2, 10.6, 0.12, 292)
    pitchfork((-4.7, 4.6, 0.12), (-4.85, 5.1, 5.2))
    pitchfork((2.4, 11.0, 0.12), (2.6, 11.3, 5.0))
    sheaf(-4.1, 6.9, 0.12, 293, h=2.2)
    for yr in (-3.6, 0.9):
        lantern(0.0, yr, 5.4, hang=1.1)
    # ---- covered riding yard (west): open timber hall with a gable roof, sand floor, kickboards, jumps
    _sec('B riding yard')
    RX0, RX1, RY0, RY1 = -15.6, -7.6, -8.0, 12.4
    RZ = 7.8
    posts_y = [RY0 + (RY1 - RY0) * k / 5 for k in range(6)]
    for x in (RX0, RX1):
        for y in posts_y:
            bb(x - 0.35, x + 0.35, y - 0.35, y + 0.35, 0.0, RZ, 'Wood')
            bb(x - 0.5, x + 0.5, y - 0.5, y + 0.5, 0.0, 0.5, 'StoneD')
        bb(x - 0.4, x + 0.4, RY0 - 0.4, RY1 + 0.4, RZ - 0.6, RZ, 'WoodD')
        for y0_, y1_ in zip(posts_y, posts_y[1:]):
            beam3((x, y0_ + 0.3, RZ - 1.8), (x, y0_ + 1.4, RZ - 0.55), 0.28, 0.28, 'Wood')
            beam3((x, y1_ - 0.3, RZ - 1.8), (x, y1_ - 1.4, RZ - 0.55), 0.28, 0.28, 'Wood')
    for y in posts_y:
        bb(RX0, RX1, y - 0.3, y + 0.3, RZ - 0.6, RZ - 0.05, 'WoodD')
    # kickboards along the west side (slanted boards) and the back
    for y0_, y1_ in zip(posts_y, posts_y[1:]):
        cbox((0.25, y1_ - y0_ - 0.7, 1.7), (RX0 + 0.45, (y0_ + y1_) / 2, 0.85), 'Boards', rot=(0, -0.18, 0))
        beam3((RX0, y0_ + 0.35, 3.6), (RX0, y1_ - 0.35, 3.6), 0.25, 0.3, 'WoodL')
    with roof():
        gable = math.radians(33)
        cx_r = (RX0 + RX1) / 2
        half = (RX1 - RX0) / 2
        zr = RZ + 0.5 + half * math.tan(gable)
        for sg in (-1, 1):
            up = Vector((-sg * math.cos(gable), 0, math.sin(gable)))
            nrm = Vector((sg * math.sin(gable), 0, math.cos(gable)))
            eave = Vector((cx_r + sg * (half + 1.0), 0.0, RZ + 0.5 - 1.0 * math.tan(gable)))
            ridge = Vector((cx_r, 0.0, zr))
            Ls = (ridge - eave).length + 0.2
            c = (eave + ridge) / 2 + up * 0.1 - nrm * 0.25
            ylen = RY1 - RY0 + 2.4
            cbox((Ls, ylen, 0.5), (c.x, (RY0 + RY1) / 2, c.z), 'Roof', rot=(0, sg * gable, 0))
            for k in range(int(Ls / 1.05)):
                p = eave + up * (k * 1.05 + 0.2) + nrm * 0.05
                cbox((0.32, ylen + 0.04, 0.13), (p.x, (RY0 + RY1) / 2, p.z), 'RoofStrip', rot=(0, sg * gable, 0))
            for k in range(5):
                t = rr.uniform(0.6, Ls - 0.6)
                p = eave + up * t + nrm * 0.04
                cbox((0.9, rr.uniform(1.0, 1.8), 0.1), (p.x, rr.uniform(RY0, RY1), p.z), 'RoofB', rot=(0, sg * gable, 0))
            cbox((0.45, ylen + 0.1, 0.75), tuple(eave - nrm * 0.1 + Vector((0, (RY0 + RY1) / 2, 0))), 'RoofEdge',
                 rot=(0, sg * gable, 0))
            for yb in (RY0 - 1.2, RY1 + 1.2):
                beam3((eave.x + sg * 0.1, yb, eave.z - 0.15), (cx_r, yb, zr + 0.05), 0.4, 0.7, 'Wood')
            for y in posts_y:
                beam3((cx_r + sg * half, y, RZ), (cx_r, y, zr - 0.5), 0.35, 0.45, 'WoodD')
        cbox((0.8, RY1 - RY0 + 2.6, 0.8), (cx_r, (RY0 + RY1) / 2, zr + 0.05), 'RoofEdge', rot=(0, math.pi / 4, 0))
        for y in posts_y:
            bb(cx_r - 0.25, cx_r + 0.25, y - 0.25, y + 0.25, RZ - 0.05, zr - 0.4, 'Wood')
        horse_head((cx_r - 0.9, RY0 - 1.35, zr - 0.3), 0.8, 0.3, 0.0, 'Wood')
    # jumps: two wing stands with poles, a crossed-pole jump, a barrel and bales
    for (jx, jy, jz) in ((-11.6, -2.5, 1.3), (-11.6, 6.0, 0.9)):
        for sg in (-1, 1):
            bb(jx + sg * 2.6 - 0.25, jx + sg * 2.6 + 0.25, jy - 0.25, jy + 0.25, 0.0, 2.6, 'WoodL')
            bb(jx + sg * 2.6 - 0.4, jx + sg * 2.6 + 0.4, jy - 0.6, jy + 0.6, 0.0, 0.25, 'Wood')
            beam3((jx + sg * 2.6, jy - 0.5, 0.25), (jx + sg * 2.6, jy, 2.0), 0.15, 0.15, 'Wood')
        if jz > 1.0:
            seg_between((jx - 2.8, jy - 0.3, jz), (jx + 2.8, jy - 0.3, jz), 0.12, 'StrawL', segs=6)
            seg_between((jx - 2.8, jy - 0.3, jz + 0.7), (jx + 2.8, jy - 0.3, jz + 0.7), 0.12, 'WoodL', segs=6)
        else:
            seg_between((jx - 2.8, jy - 0.3, 0.3), (jx + 2.8, jy - 0.3, 1.8), 0.12, 'WoodL', segs=6)
            seg_between((jx - 2.8, jy - 0.3, 1.8), (jx + 2.8, jy - 0.3, 0.3), 0.12, 'StrawL', segs=6)
    cyl(0.75, 1.9, (-14.4, 10.6, 0.06), 'Boards', segs=10, r2=0.68)
    for hz in (0.4, 1.5):
        torus(0.77, 0.04, (-14.4, 10.6, 0.06 + hz), 'Metal', seg=10, ring=3)
    bale_stack(-14.3, -6.0, 0.06, 0.0, [(2, 0.0), (1, 0.0)], 300)
    straw_floor(-15.0, -8.2, -7.6, 12.0, 0.08, 40, 301, m='StrawC')
    # sand ruts (darker tracks) along the riding line
    for k in range(14):
        a = 2 * math.pi * k / 14
        cbox((1.6, 0.5, 0.02), (-11.6 + math.cos(a) * 2.6, 2.0 + math.sin(a) * 7.5, 0.07), 'Earth',
             rot=(0, 0, a + math.pi / 2), drop=('-z', '-x', '+x', '-y', '+y'))
    # ---- yard and paddock
    _sec('B yard')
    cart(-6.4, -10.3, 0.0, math.pi + 0.08, seed=5)
    bale_stack(7.6, -8.6, 0.02, 0.0, [(3, 0.0), (2, 0.0), (1, 0.0)], 310)
    sheaf(5.6, -7.0, 0.04, 311, h=2.6, lean=0.07)
    sheaf(-3.6, -7.0, 0.04, 313, h=2.5, lean=-0.06)
    for x in (-3.4, 5.4):
        bb(x - 0.3, x + 0.3, -8.4, -7.8, 0.0, 4.6, 'Wood')
        bb(x - 0.45, x + 0.45, -8.55, -7.65, 0.0, 0.5, 'StoneD')
        lantern(x, -8.1, 4.6)
    straw_floor(-6.0, 9.0, -11.8, -6.4, 0.06, 70, 314, m='StrawC')
    straw_pile(-1.2 - 2.6, -11.2, 0.0, 1.3, 315, h=0.5, m='StrawA')
    fence([(9.6, -6.0), (9.6, -11.8), (15.5, -11.8), (15.5, 12.4), (9.0, 12.4)], 0.0, step=3.0, seed=6,
          gate=(1, 0.15, 0.75))
    gate_leaf((9.6 + 5.9 * 0.75, -11.8, 0.0), math.pi - 0.9, w=3.4)
    tether_rail(12.6, 6.4, 0.0, math.pi / 2, l=5.0, seed=3)
    trough_wood(13.6, 6.4, 0.04, math.pi / 2, l=3.6)
    trough_stone(12.6, -2.6, 0.0, math.pi / 2, l=3.6)
    for k in range(10):
        a = 2 * math.pi * k / 10
        seg_between((12.4 + math.cos(a) * 1.4, 1.8 + math.sin(a) * 1.4, 0.0),
                    (12.4 + math.cos(a) * 1.8, 1.8 + math.sin(a) * 1.8, 2.3), 0.07, 'Iron', segs=4)
    torus(1.8, 0.08, (12.4, 1.8, 2.3), 'Iron', seg=12, ring=3)
    ico(1.4, (12.4, 1.8, 1.0), 'Hay', sub=1, scale=(1.0, 1.0, 0.85), jitter=0.15, seed=316)
    bucket(11.0, 9.8, 0.0, 317)
    straw_pile(13.8, -7.6, 0.0, 1.3, 318, h=0.5, m='StrawC')
    for i, (x, y, s) in enumerate(((15.8, -12.2, 1.0), (15.6, 12.8, 1.2), (-16.2, -12.0, 1.1), (8.8, 12.9, 0.9))):
        ico(s, (x, y, 0.1), 'StoneD', sub=1, scale=(1.2, 1.0, 0.7), jitter=0.25, seed=320 + i)
        ico(s * 0.6, (x + 0.1, y, s * 0.55), 'Moss', sub=0, scale=(1.3, 1.1, 0.35), jitter=0.2, seed=330 + i)
    LIGHTS = [
        ((1.0, -8.6, 13.6), 420.0),                        # hoist lantern over the door
        ((-3.4, -8.1, 5.0), 260.0), ((5.4, -8.1, 5.0), 260.0),   # door post lanterns
        ((0.0, -3.6, 5.8), 420.0), ((0.0, 0.9, 5.8), 420.0),      # aisle lanterns
        ((-11.6, 2.0, 6.6), 380.0),                       # riding yard (lantern under the tie beam)
    ]
    lantern(-11.6, 2.0, 5.4, hang=1.4)
    NPC = {'stablemaster': (-1.6, -9.0), 'trainer': (3.6, -9.4)}
    CAMS = {
        1: ((20.0, -30.0, 5.8), (-1.0, 0.0, 10.5), 20),
        2: ((-34.0, 30.0, 14.0), (-3.0, 3.0, 8.0), 24),
        3: ((0.9, 6.6, 5.3), (0.3, -6.0, 5.0), 16),
    }


class _nullctx:
    def __enter__(self):
        return None

    def __exit__(self, *a):
        return False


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
if os.environ.get('EXTENT'):
    for o in finals:
        ys = [v.co.y for v in o.data.vertices]
        print('EXTENT %-34s y %.1f..%.1f' % (o.name, min(ys), max(ys)))
print('LIGHTS', len(LIGHTS), LIGHTS)
print('NPC', NPC)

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
                dist = max(0.0, max(abs(x) - 24, abs(y + 0.5) - 20))
                return -0.38 + min(1.0, dist / 30) * (2.5 * math.sin(0.05 * x + 0.7) * math.cos(0.045 * y) +
                                                      0.08 * max(0.0, y - 20))
            vs = [bm.verts.new((x, y, h(x, y))) for x, y in ((x0, y0), (x0 + step, y0), (x0 + step, y0 + step),
                                                               (x0, y0 + step))]
            bm.faces.new(vs)
    link(bm, 'Grass')
    bb(-180, 180, -30.0, -14.0, -0.6, -0.25, 'Cobble')
    bm = bmesh.new()
    bm2 = bmesh.new()
    n = 0
    while n < 2600:
        x, y = rr.uniform(-60, 60), rr.uniform(-13.5, 50)
        if -16.5 < x < 16.5 and -13 < y < 13.5:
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
    for (x, y, w, d, hh) in ((-42, 10, 14, 14, 14), (40, 14, 14, 16, 13), (-26, -42, 18, 12, 14), (6, -44, 16, 12, 16),
                             (36, -42, 14, 12, 13)):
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
    if shot != 3:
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
    if shot == 3:
        # render-only stand-in for Roblox Lighting.Ambient inside the hall
        c = CAMS[3][1]
        add_light((c[0] * 0.5 + CAMS[3][0][0] * 0.5, c[1] * 0.5 + CAMS[3][0][1] * 0.5, 9.0),
                  450 * float(os.environ.get('AMB', '1.0')), color=(0.8, 0.8, 0.85), size=10.0)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.45' if shot != 3 else '0.55'))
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
