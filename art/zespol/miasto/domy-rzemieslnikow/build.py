"""Craftsmen's houses (miasto.domy-rzemieslnikow) for Vaelthorn, round R10: a cottage and a workshop as one set.

city_cottage_02  (slot "cottage", 1 storey + attic, front 8 x depth 12 studs): a low hut with a big roof, a bench by
                 the door, a fenced vegetable bed at the side and firewood stacked under the eave.
city_workshop_02 (slot "craft", 1 storey, 16 x 16 studs): a carpenter / cooper's workshop with a wide closed plank gate,
                 a covered work stand at the front (barrels, planks, a saw on a sawhorse, a cart wheel), a hanging sign
                 with a tool on a bracket and a chimney.

v1: half-timbered (cream plaster, dark beams) on a stone plinth. Cottage: thick straw thatch with a ridge roll, an
    eyebrow dormer, eave parallel to the street. Workshop: gable to the street, red clay tiles, lean-to work stand.
v2: field stone below, dark boards with battens above, mossy shingle roofs. Cottage: gable to the street with a long
    catslide roof over the woodpile. Workshop: eave to the street, a stone gate arch, an external stone chimney and an
    open timber shed annex (szopa) that holds the work stand in front and the log store behind.

Every output mesh is named `<prefix>_<part>__<RobloxMaterial>` (prefix `cot` / `ws`), one material and colour each,
joined per material, parented to an empty named after the house. Front = Blender -Y, Z up (GLB exported Y up),
1 unit = 1 stud, each house's origin = centre of its footprint at threshold height (ground z = 0).

python3 art/zespol/miasto/domy-rzemieslnikow/build.py v1|v2              -> vN.glb + triangle / mesh counts
python3 art/zespol/miasto/domy-rzemieslnikow/build.py v1|v2 render 1 2 3 -> also renders vN_1..3.png (Cycles)
python3 art/zespol/miasto/domy-rzemieslnikow/build.py v1|v2 karta        -> montage vN_karta.jpg from the renders
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1] if len(sys.argv) > 1 else 'v1'
V2 = VER == 'v2'
V3 = VER == 'v3'   # v3 = v1 refined after the critic's notes (R10)
ARGS = sys.argv[2:]


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


if 'karta' in ARGS:
    from PIL import Image
    W, H = 1280, 1080
    card = Image.new('RGB', (W, H), (18, 22, 34))
    big = Image.open(os.path.join(HERE, '%s_1.png' % VER)).convert('RGB')
    big = big.resize((1280, 800)).crop((0, 40, 1280, 760))
    card.paste(big, (0, 0))
    for k, n in enumerate((2, 3)):
        im = Image.open(os.path.join(HERE, '%s_%d.png' % (VER, n))).convert('RGB').resize((636, 397))
        im = im.crop((0, 18, 636, 374))
        card.paste(im, (k * 644, 724))
    card.save(os.path.join(HERE, '%s_karta.jpg' % VER), quality=92)
    print('KARTA', os.path.join(HERE, '%s_karta.jpg' % VER))
    sys.exit(0)

for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

# ---------------------------------------------------------------- materials (palette: docs/wyglad/STYL.md, direction C)
# key -> (part name, Roblox material, colour, roughness, emissive)
MT = {
    'Plaster': ('tynk', 'Plaster', '#CFC7B6', 0.95),
    'Beam': ('belki', 'Wood', '#3B2A1F', 0.85),
    'Stone': ('kamien', 'Slate', '#8E8C88', 0.92),
    'StoneD': ('kamien_ciemny', 'Slate', '#6A6763', 0.95),
    'StoneL': ('kamien_jasny', 'Slate', '#A7A49D', 0.9),
    'Thatch': ('strzecha', 'Fabric', '#A68A58', 0.97),
    'ThatchD': ('strzecha_kalenica', 'Fabric', '#62523A', 0.97),
    'Tile': ('dachowka', 'ClayRoofTiles', '#8E4A35', 0.9),
    'TileD': ('dachowka_ciemna', 'ClayRoofTiles', '#6F3B2C', 0.9),
    'Shingle': ('gont', 'RoofShingles', '#5A4335', 0.92),
    'ShingleD': ('gont_listwy', 'RoofShingles', '#463A33', 0.94),
    'Boards': ('deski', 'WoodPlanks', '#5E4A38', 0.88),
    'Door': ('drzwi', 'WoodPlanks', '#2E2017', 0.85),
    'Shutter': ('okiennice', 'WoodPlanks', '#2F4652', 0.85),
    'Glow': ('okna', 'Neon', '#FFB35C', 0.5, True),
    'Metal': ('metal', 'SmoothPlastic', '#1E1E22', 0.55),
    'Steel': ('stal', 'SmoothPlastic', '#7C8086', 0.4),
    'WoodL': ('drewno_jasne', 'Wood', '#8A6E4E', 0.85),
    'LogEnd': ('drewno_ciecia', 'Wood', '#A88A62', 0.9),
    'Earth': ('ziemia', 'Ground', '#5F5242', 1.0),
    'Green': ('rosliny', 'Grass', '#4F7040', 0.97),
    'Moss': ('mech', 'Grass', '#46603A', 1.0),
    'Flower': ('kwiaty', 'SmoothPlastic', '#B5524A', 0.8),
}
if V3:   # critic R10: thatch ~2 tones darker and less saturated, brighter cottage plaster and door, lighter axe
    MT.update({'Thatch': ('strzecha', 'Fabric', '#8A7350', 0.97),
               'ThatchD': ('strzecha_kalenica', 'Fabric', '#574A37', 0.97),
               'Steel': ('stal', 'SmoothPlastic', '#9A9A9A', 0.4),
               'Moss': ('mech', 'Grass', '#587A42', 1.0),
               'Green': ('rosliny', 'Grass', '#557A44', 0.97),
               'PlasterC': ('tynk', 'Plaster', '#E4DAC3', 0.95),
               'DoorC': ('drzwi', 'WoodPlanks', '#6E5038', 0.85)})
MATS = {}


def material(key):
    if key not in MATS:
        d = MT[key]
        m = bpy.data.materials.new(d[0])
        m.use_nodes = True
        b = m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value = hexcol(d[2])
        b.inputs['Roughness'].default_value = d[3]
        if len(d) > 4 and d[4]:
            b.inputs['Emission Color'].default_value = hexcol(d[2])
            b.inputs['Emission Strength'].default_value = 3.2
        MATS[key] = m
    return MATS[key]


CUR = {'parts': {}}
FR = [Matrix.Identity(4)]


class frame:
    """Local coordinate frame (translation + yaw); nested frames multiply."""

    def __init__(self, loc=(0, 0, 0), yaw=0.0):
        self.M = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')

    def __enter__(self):
        FR.append(FR[-1] @ self.M)

    def __exit__(self, *a):
        FR.pop()


def link(bm, key):
    key = CUR.get('merge', {}).get(key, key)
    bmesh.ops.transform(bm, matrix=FR[-1], verts=bm.verts)
    me = bpy.data.meshes.new(key)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(key, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(material(key))
    CUR['parts'].setdefault(key, []).append(o)
    return o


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


def cbox(size, c, key, rot=(0, 0, 0), drop=()):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if drop:
        drop_faces(bm, drop)
    xform(bm, c, rot)
    return link(bm, key)


def bb(x0, x1, y0, y1, z0, z1, key, drop=(), rot=(0, 0, 0)):
    return cbox((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), key, rot=rot, drop=drop)


def cyl(r, h, loc, key, segs=8, r2=None, rot=(0, 0, 0), caps=True):
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=max(r2, 0.0001), depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    xform(bm, loc, rot)
    return link(bm, key)


def seg(p0, p1, r, key, segs=6, caps=True):
    d = Vector(p1) - Vector(p0)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=d.length)
    bmesh.ops.translate(bm, vec=(0, 0, d.length / 2), verts=bm.verts)
    M = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return link(bm, key)


def beam(p0, p1, w, h, key, drop=()):
    """Square beam between two points (w across horizontally, h the other way)."""
    d = Vector(p1) - Vector(p0)
    c = (Vector(p0) + Vector(p1)) / 2
    yaw = math.atan2(d.y, d.x)
    pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
    return cbox((d.length, w, h), tuple(c), key, rot=(0, pitch, yaw), drop=drop)


def ico(r, loc, key, scale=(1, 1, 1), seed=0, jitter=0.15):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    rr = random.Random(seed)
    for v in bm.verts:
        v.co *= 1.0 + rr.uniform(-jitter, jitter)
        v.co.z = max(v.co.z, -r * 0.35)
    xform(bm, loc, (0, 0, rr.random() * 6), scale)
    return link(bm, key)


def prism(pts, a0, a1, axis, key, n=1, sag=0.0, caps=True):
    """Extrudes the 2D profile `pts` along `axis` ('x': points are (y, z); 'y': points are (x, z)) from a0 to a1,
    in n sections; `sag` lowers the middle (old ridge / eave lines)."""
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        t = i / n
        a = a0 + (a1 - a0) * t
        dz = -sag * math.sin(math.pi * t)
        if axis == 'x':
            rings.append([bm.verts.new((a, p, q + dz)) for p, q in pts])
        else:
            rings.append([bm.verts.new((p, a, q + dz)) for p, q in pts])
    m = len(pts)
    for i in range(n):
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]))
    if caps:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return link(bm, key)


def quad(pts, key):
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in pts])
    return link(bm, key)


def disks(centres, r, axis, sgn, key, segs=6, seed=0):
    """Flat log-end discs (one n-gon each) facing axis*sgn; jittered radius."""
    bm = bmesh.new()
    rr = random.Random(seed)
    for c in centres:
        rad = r * rr.uniform(0.82, 1.08)
        ph = rr.uniform(0, 1)
        vs = []
        for i in range(segs):
            a = 2 * math.pi * (i + ph) / segs
            p, q = math.cos(a) * rad, math.sin(a) * rad
            if axis == 'y':
                vs.append(bm.verts.new((c[0] + p * sgn, c[1], c[2] + q)))
            else:
                vs.append(bm.verts.new((c[0], c[1] - p * sgn, c[2] + q)))
        bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return link(bm, key)


def frame_ring(u0, u1, z0, z1, b, d, key):
    """Window / door surround on a wall (local wall frame: outward = -y), front + outer + inner reveal faces."""
    bm = bmesh.new()
    o = [(u0 - b, z0 - b), (u1 + b, z0 - b), (u1 + b, z1 + b), (u0 - b, z1 + b)]
    i = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
    fo = [bm.verts.new((u, -d, z)) for u, z in o]
    fi = [bm.verts.new((u, -d, z)) for u, z in i]
    bo = [bm.verts.new((u, 0.0, z)) for u, z in o]
    bi = [bm.verts.new((u, 0.0, z)) for u, z in i]
    for k in range(4):
        j = (k + 1) % 4
        bm.faces.new((fo[k], fo[j], fi[j], fi[k]))
        bm.faces.new((bo[k], bo[j], fo[j], fo[k]))
        bm.faces.new((fi[k], fi[j], bi[j], bi[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return link(bm, key)


# ---------------------------------------------------------------- wall-frame helpers (local: outward -y, face y = 0)
RND = random.Random(11)
DB = ('+y',)


def post(u, z0, z1, w=0.42, d=0.2, key='Beam', tilt=True):
    a = RND.uniform(-0.012, 0.012) if tilt else 0.0
    return cbox((w, d, z1 - z0), (u, -d / 2, (z0 + z1) / 2), key, rot=(0, a, 0), drop=DB)


def rail(u0, u1, z, w=0.4, d=0.2, key='Beam'):
    a = RND.uniform(-0.006, 0.006)
    return cbox((u1 - u0, d, w), ((u0 + u1) / 2, -d / 2 - 0.01, z), key, rot=(0, a, 0), drop=DB)


def brace(a, b, w=0.34, d=0.18, key='Beam'):
    (u0, z0), (u1, z1) = a, b
    L_ = math.hypot(u1 - u0, z1 - z0)
    th = -math.atan2(z1 - z0, u1 - u0)
    return cbox((L_, d, w), ((u0 + u1) / 2, -d / 2, (z0 + z1) / 2), key, rot=(0, th, 0), drop=DB + ('-x', '+x'))


def window(u, z0, w, h, lit=True, shutters=True, bars=1, sill=True, box_flowers=False, wood='Beam'):
    u0, u1 = u - w / 2, u + w / 2
    if lit:
        quad([(u0, -0.06, z0), (u1, -0.06, z0), (u1, -0.06, z0 + h), (u0, -0.06, z0 + h)], 'Glow')
    else:
        quad([(u0, -0.06, z0), (u1, -0.06, z0), (u1, -0.06, z0 + h), (u0, -0.06, z0 + h)], 'Door')
    frame_ring(u0, u1, z0, z0 + h, 0.2, 0.24, wood)
    for k in range(bars):
        uu = u0 + w * (k + 1) / (bars + 1)
        cbox((0.12, 0.08, h), (uu, -0.1, z0 + h / 2), wood, drop=DB)
    if shutters:
        for s in (-1, 1):
            ue = u + s * (w / 2 + 0.2 + w / 4 + 0.04)
            cbox((w / 2, 0.1, h + 0.1), (ue, -0.08, z0 + h / 2), 'Shutter', rot=(0, 0, s * 0.08), drop=DB)
    if sill:
        cbox((w + 0.7, 0.45, 0.16), (u, -0.24, z0 - 0.28), wood, drop=DB)
    if box_flowers:
        cbox((w + 0.2, 0.45, 0.32), (u, -0.44, z0 - 0.5), 'WoodL', drop=DB)
        for k in range(4):
            ico(0.24, (u0 + 0.05 + k * (w - 0.1) / 3, -0.46, z0 - 0.3), 'Flower' if k % 2 == 0 else 'Green',
                scale=(1.0, 0.8, 0.8), seed=k + int(u * 10))


def door(u, w, h, z0=0.35, key='Door', hinge=-1, frame_key='Beam'):
    u0, u1 = u - w / 2, u + w / 2
    cbox((w, 0.12, h), (u, -0.06, z0 + h / 2), key, drop=DB)
    frame_ring(u0, u1, z0, z0 + h, 0.24, 0.3, frame_key)
    for zz in (z0 + h * 0.22, z0 + h * 0.75):    # strap hinges + ledger lines
        cbox((w * 0.72, 0.06, 0.16), (u + hinge * w * 0.14, -0.15, zz), 'Metal', drop=DB)
    cbox((0.12, 0.08, 0.35), (u - hinge * w * 0.36, -0.18, z0 + h * 0.48), 'Metal', drop=DB)


def lantern(u, z, out=0.75):
    """Wall lantern: iron bracket, glowing core (Neon only, no PointLight), cap."""
    cbox((0.12, out, 0.12), (u, -out / 2, z + 0.75), 'Metal', drop=DB)
    cbox((0.1, 0.1, 0.25), (u, -out + 0.05, z + 0.6), 'Metal')
    cbox((0.34, 0.34, 0.44), (u, -out + 0.05, z + 0.18), 'Glow')
    cyl(0.32, 0.22, (u, -out + 0.05, z + 0.4), 'Metal', segs=4, r2=0.04, rot=(0, 0, math.pi / 4))
    cbox((0.4, 0.4, 0.06), (u, -out + 0.05, z - 0.07), 'Metal')


def hanging_lantern(x, y, z_top, drop=0.9):
    """Lantern hung from a beam: chain, cap, glowing core (Neon only)."""
    cbox((0.06, 0.06, drop), (x, y, z_top - drop / 2), 'Metal')
    cyl(0.3, 0.2, (x, y, z_top - drop - 0.2), 'Metal', segs=4, r2=0.04, rot=(0, 0, math.pi / 4))
    cbox((0.32, 0.32, 0.42), (x, y, z_top - drop - 0.42), 'Glow')
    cbox((0.38, 0.38, 0.06), (x, y, z_top - drop - 0.66), 'Metal')


def stones(u0, u1, z0, z1, seed, out=0.16, keys=('Stone', 'StoneL'), dens=0.55, hmin=0.55, hmax=0.8, wmin=0.9,
           wmax=1.7, skip=()):
    """Proud stone blocks on a plinth / field-stone wall face."""
    rr = random.Random(seed)
    z = z0
    row = 0
    while z < z1 - 0.25:
        h = min(rr.uniform(hmin, hmax), z1 - z)
        u = u0 + (0.5 if row % 2 else 0.0) + rr.uniform(0, 0.3)
        while u < u1 - 0.3:
            w = rr.uniform(wmin, wmax)
            ub = min(u + w, u1)
            mid = (u + ub) / 2
            if rr.random() < dens and not any(a - 0.1 < mid < b + 0.1 and za < z + h and zb > z for a, b, za, zb in skip):
                k = rr.choice(keys)
                cbox((ub - u - 0.12, out, h - 0.1), (mid, -out / 2, z + h / 2), k,
                     rot=(0, rr.uniform(-0.04, 0.04), 0), drop=DB)
            u = ub
        z += h
        row += 1


# ---------------------------------------------------------------- roof helpers (ridge along local x)
def moss_bm(ls, lc, rr, th=0.09):
    """Moss strip lying along a roof batten: long (ls, local x) and narrow (lc, local y), slightly raised, ragged."""
    bm = bmesh.new()
    pr = [(-0.5, 0.0), (-0.3, -0.5), (0.05, -0.42), (0.32, -0.5), (0.5, 0.0), (0.28, 0.5), (-0.05, 0.4), (-0.34, 0.5)]
    top = [bm.verts.new((p * ls * rr.uniform(0.9, 1.05), q * lc * rr.uniform(0.75, 1.1), th)) for p, q in pr]
    bot = [bm.verts.new((p * ls, q * lc, -0.02)) for p, q in pr]
    bm.faces.new(top)
    n = len(pr)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return bm


def slope_z(c, c0, c1, zw, tp):
    """Underside height of a gable roof at cross coordinate c (walls at c0, c1, eave height zw)."""
    cm = (c0 + c1) / 2
    return zw + ((c1 - c0) / 2 - abs(c - cm)) * tp


def gable_roof(s0, s1, c0, c1, zw, pitch, over, t, key, edge, axis='x', sag=0.0, courses=0, course_key=None,
               over_lo=None, rakes=None, ridge='box', moss=(), seed=0):
    """Two slabs, ridge along `axis` from s0 to s1; walls at c0 / c1 (cross axis); eave overhang `over`
    (over_lo: other value for the low-c side). Returns ridge underside z."""
    tp = math.tan(pitch)
    cm = (c0 + c1) / 2
    half = (c1 - c0) / 2
    zr = zw + half * tp
    dt = t / math.cos(pitch)
    rr = random.Random(seed)
    for sg in (-1, 1):
        ov = over if (sg > 0 or over_lo is None) else over_lo
        ce = cm + sg * (half + ov)
        ze = zw - ov * tp
        pts = [(ce, ze), (cm, zr), (cm, zr + dt), (ce, ze + dt)]
        prism(pts, s0, s1, axis, key, n=3 if sag else 1, sag=sag)
        # eave board / roll
        if edge:
            ep = [(ce, ze - 0.12), (ce + sg * 0.12, ze + dt * 0.5), (ce, ze + dt + 0.06), (ce - sg * 0.35, ze + dt * 0.6)]
            prism(ep, s0, s1, axis, edge, n=3 if sag else 1, sag=sag)
        for k in range(courses):
            f = (k + 1) / (courses + 1)
            cc = ce + (cm - ce) * f
            zz = ze + (zr - ze) * f + dt
            st = [(cc, zz - 0.02), (cc - sg * 0.5, zz + 0.5 * tp - 0.02), (cc + sg * 0.05, zz + 0.16)]
            prism(st, s0 + 0.05, s1 - 0.05, axis, course_key or edge, n=3 if sag else 1, sag=sag * 0.9)
        for k, (fs, fc, ls, lc) in enumerate(moss):
            sc = s0 + (s1 - s0) * fs
            cc = ce + (cm - ce) * fc
            zz = ze + (zr - ze) * fc + dt + 0.03
            ang = sg * pitch
            bm = moss_bm(ls, lc, rr) if V3 else bmesh.new()
            if not V3:
                nn = 7
                vs = [bm.verts.new((math.cos(2 * math.pi * i / nn) * ls / 2 * rr.uniform(0.6, 1.1),
                                    math.sin(2 * math.pi * i / nn) * lc / 2 * rr.uniform(0.6, 1.1), 0.0))
                      for i in range(nn)]
                bm.faces.new(vs)
            if V3 and axis == 'x':   # long side along the battens, lying in the slope
                xform(bm, (sc, cc, zz), (-ang, 0, 0))
            elif V3:
                bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.pi / 2, 4, 'Z'), verts=bm.verts)
                xform(bm, (cc, sc, zz), (0, ang, 0))
            elif axis == 'x':
                xform(bm, (sc, cc, zz), (ang, 0, 0))
            else:
                xform(bm, (cc, sc, zz), (0, -ang, math.pi / 2))
            link(bm, 'Moss')
    if ridge == 'box':
        rp = [(cm - 0.42, zr + dt - 0.2), (cm, zr + dt + 0.32), (cm + 0.42, zr + dt - 0.2)]
        prism(rp, s0 - 0.08, s1 + 0.08, axis, edge, n=3 if sag else 1, sag=sag)
    return zr, dt


# ---------------------------------------------------------------- props
def barrel(x, y, z, r=0.55, h=1.5, rot=(0, 0, 0), key='WoodL'):
    bm = bmesh.new()
    n = 8
    lv = [(0.0, r * 0.84), (h * 0.5, r), (h, r * 0.84)]
    rings = [[bm.verts.new((math.cos(2 * math.pi * i / n) * rad, math.sin(2 * math.pi * i / n) * rad, zz))
              for i in range(n)] for zz, rad in lv]
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.triangulate(bm, faces=bm.faces)
    xform(bm, (x, y, z), rot)
    link(bm, key)
    for zz, rad in ((h * 0.16, r * 0.91), (h * 0.84, r * 0.91)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=n, radius1=rad + 0.04, radius2=rad + 0.04, depth=0.12)
        bmesh.ops.translate(bm, vec=(0, 0, zz), verts=bm.verts)
        xform(bm, (x, y, z), rot)
        link(bm, 'Metal')


def wheel(x, y, z, r=1.25, yaw=0.0, lean=0.0, spokes=6):
    """Cart wheel standing in its local XZ plane (axle along local y), leaning by `lean`."""
    bm = bmesh.new()
    seg_n, ring_n = 12, 4
    vs = []
    for i in range(seg_n):
        a = 2 * math.pi * i / seg_n
        row = []
        for j in range(ring_n):
            b = 2 * math.pi * j / ring_n + math.pi / 4
            d = r + 0.12 * math.cos(b)
            row.append(bm.verts.new((d * math.cos(a), 0.14 * math.sin(b), d * math.sin(a))))
        vs.append(row)
    for i in range(seg_n):
        i2 = (i + 1) % seg_n
        for j in range(ring_n):
            bm.faces.new((vs[i][j], vs[i2][j], vs[i2][(j + 1) % ring_n], vs[i][(j + 1) % ring_n]))
    xform(bm, (x, y, z), (lean, 0, yaw))
    link(bm, 'WoodL')
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(lean, 4, 'X')
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + 0.2
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(r * 0.9, 0.12, 0.12), verts=bm.verts)
        drop_faces(bm, ('-x', '+x'))
        xform(bm, (math.cos(a) * r * 0.48, 0, math.sin(a) * r * 0.48), (0, -a, 0))
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        link(bm, 'WoodL')
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.24, radius2=0.24, depth=0.5)
    xform(bm, (0, 0, 0), (math.pi / 2, 0, 0))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    link(bm, 'Metal')


def sawhorse(x, y, yaw, length=2.2, h=1.5, saw=True, plank=True):
    with frame((x, y, 0), yaw):
        cbox((length, 0.3, 0.3), (0, 0, h - 0.15), 'WoodL')
        for s in (-1, 1):
            for t in (-1, 1):
                beam((s * (length / 2 - 0.25), 0, h - 0.2), (s * (length / 2 - 0.05), t * 0.55, 0), 0.18, 0.18,
                     'Beam')
        if plank:
            cbox((3.6, 0.7, 0.14), (0.2, 0.05, h + 0.07), 'WoodL', rot=(0, 0, 0.06))
            if saw:   # frame-less hand saw stuck in a cut, blade vertical
                prism([(-0.15, 0.0), (1.25, 0.0), (1.25, 0.18), (-0.15, 0.48)], -0.02, 0.02, 'y', 'Steel')
                for o in CUR['parts']['Steel'][-1:]:
                    o.data.transform(Matrix.Translation((0.35, 0.1, h + 0.0)))
                cbox((0.42, 0.1, 0.42), (0.1, 0.1, h + 0.62), 'Beam')


def logpile(x0, x1, y0, y1, z0, z1, face, r, key_bark='Beam', seed=0):
    """Woodpile block with cut log ends on one face: face = '-y' | '-x' | '+x'."""
    bb(x0, x1, y0, y1, z0, z1, key_bark, drop=('-z',))
    rr = random.Random(seed)
    cs = []
    rows = max(1, int((z1 - z0) / (2 * r)))
    if face == '-y':
        n = max(1, int((x1 - x0) / (2 * r)))
        for i in range(rows):
            for j in range(n):
                cs.append((x0 + r + j * (x1 - x0 - 2 * r) / max(1, n - 1) + (r * 0.5 if i % 2 else 0) * (j < n - 1),
                           y0 - 0.02, z0 + r + i * (z1 - z0 - 2 * r) / max(1, rows - 1)))
        disks(cs, r * 0.98, 'y', -1, 'LogEnd', seed=seed)
    else:
        n = max(1, int((y1 - y0) / (2 * r)))
        xf = x0 - 0.02 if face == '-x' else x1 + 0.02
        for i in range(rows):
            for j in range(n):
                cs.append((xf, y0 + r + j * (y1 - y0 - 2 * r) / max(1, n - 1) + (r * 0.5 if i % 2 else 0) * (j < n - 1),
                           z0 + r + i * (z1 - z0 - 2 * r) / max(1, rows - 1)))
        disks(cs, r * 0.98, 'x', 1 if face == '-x' else -1, 'LogEnd', seed=seed)
    # a few loose logs on top
    for k in range(2):
        if face == '-y':
            xx = rr.uniform(x0 + 0.4, x1 - 0.4)
            seg((xx, y0 + 0.1, z1 + r * 0.8), (xx + rr.uniform(-0.2, 0.2), y1 - 0.1, z1 + r * 0.8), r, key_bark, segs=5)
        else:
            yy = rr.uniform(y0 + 0.4, y1 - 0.4)
            seg((x0 + 0.1, yy, z1 + r * 0.8), (x1 - 0.1, yy + rr.uniform(-0.2, 0.2), z1 + r * 0.8), r, key_bark, segs=5)


def pickets(p0, p1, h, seed, step=0.42):
    """Low picket fence from p0 to p1 (ground)."""
    d = Vector(p1) - Vector(p0)
    yaw = math.atan2(d.y, d.x)
    n = int(d.length / step)
    rr = random.Random(seed)
    with frame(tuple(p0), yaw):
        for k in range(n + 1):
            u = k * d.length / n
            hh = h * rr.uniform(0.9, 1.05)
            a = rr.uniform(-0.05, 0.05)
            bm = bmesh.new()
            pts = [(-0.11, 0), (0.11, 0), (0.11, hh - 0.14), (0.0, hh), (-0.11, hh - 0.14)]
            vf = [bm.verts.new((p + u, -0.04, q)) for p, q in pts]
            vb = [bm.verts.new((p + u, 0.04, q)) for p, q in pts]
            bm.faces.new(vf)
            bm.faces.new(vb[::-1])
            for i in range(1, 5):
                j = (i + 1) % 5
                bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
            bmesh.ops.triangulate(bm, faces=bm.faces)
            xform(bm, (0, 0, 0), (0, a, 0))
            link(bm, 'WoodL')
        for zz in (h * 0.3, h * 0.72):
            cbox((d.length, 0.1, 0.14), (d.length / 2, 0.09, zz), 'Beam', drop=('-x', '+x'))


def wattle(p0, p1, h, seed):
    """Woven wattle fence: stakes + panel with light weave strips."""
    d = Vector(p1) - Vector(p0)
    yaw = math.atan2(d.y, d.x)
    rr = random.Random(seed)
    with frame(tuple(p0), yaw):
        cbox((d.length, 0.14, h), (d.length / 2, 0, h / 2), 'Boards', drop=('-z', '-x', '+x'))
        for k in range(3):
            cbox((d.length - 0.1, 0.18, 0.12), (d.length / 2, 0, h * (0.2 + 0.3 * k)), 'WoodL',
                 rot=(0, rr.uniform(-0.02, 0.02), 0), drop=('-z', '-x', '+x'))
        n = max(2, int(d.length / 1.2))
        for k in range(n + 1):
            u = k * d.length / n
            cyl(0.07, h + 0.3, (u, 0, 0), 'Beam', segs=4, r2=0.04)


def bed(x0, x1, y0, y1, seed, rows='x', flowers=2):
    """Raised vegetable bed: earth with cabbages and a few flowers."""
    bb(x0, x1, y0, y1, -0.1, 0.32, 'Earth', drop=('-z',))
    rr = random.Random(seed)
    if rows == 'x':
        n = int((x1 - x0) / 0.9)
        cs = [(x0 + 0.45 + k * (x1 - x0 - 0.9) / max(1, n - 1), (y0 + y1) / 2) for k in range(n)]
    else:
        n = int((y1 - y0) / 0.95)
        cs = [((x0 + x1) / 2, y0 + 0.45 + k * (y1 - y0 - 0.9) / max(1, n - 1)) for k in range(n)]
    for k, (cx, cy) in enumerate(cs):
        fl = k % max(2, n // max(1, flowers)) == 1 and flowers > 0
        ico(0.36 if not fl else 0.22, (cx + rr.uniform(-0.1, 0.1), cy + rr.uniform(-0.1, 0.1), 0.48),
            'Flower' if fl else 'Green', scale=(1, 1, 0.75 if not fl else 1.2), seed=seed + k)


def bench(u0, u1, d=0.55, h=1.25):
    """Bench against a wall (local wall frame)."""
    cbox((u1 - u0, d, 0.16), ((u0 + u1) / 2, -d / 2 - 0.05, h), 'WoodL')
    for u in (u0 + 0.25, u1 - 0.25):
        cbox((0.16, d - 0.1, h - 0.08), (u, -d / 2 - 0.05, (h - 0.08) / 2), 'WoodL', drop=('-z',))


def chimney(x, y, w, d, z0, z1, key='Stone', cap='StoneD'):
    bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z1, key, drop=('-z',))
    bb(x - w / 2 - 0.15, x + w / 2 + 0.15, y - d / 2 - 0.15, y + d / 2 + 0.15, z1 - 0.5, z1 - 0.1, key)
    bb(x - w / 2 + 0.1, x + w / 2 - 0.1, y - d / 2 + 0.1, y + d / 2 - 0.1, z1 - 0.1, z1 + 0.05, cap, drop=('-z',))


def sign(x, y, z, length=2.4, yaw=-math.pi / 2):
    """Hanging sign on an iron-strapped bracket from (x, y, z), pointing along yaw; board with an axe on both faces."""
    with frame((x, y, z), yaw):
        cbox((length, 0.22, 0.26), (length / 2, 0, 0), 'Beam')
        beam((0.05, 0, -1.2), (length * 0.55, 0, -0.08), 0.18, 0.2, 'Beam')
        cbox((length * 0.92, 0.06, 0.08), (length * 0.48, 0, 0.16), 'Metal')
        bx = length * 0.62
        for s in (-0.45, 0.45):
            cbox((0.06, 0.06, 0.4), (bx + s, 0, -0.33), 'Metal')
        if V3:   # bigger board, axe 1.5x with a light steel head (#9A9A9A)
            cbox((2.0, 0.12, 1.5), (bx, 0, -1.2), 'WoodL')
            cbox((2.15, 0.16, 0.12), (bx, 0, -0.44), 'Beam')
            cbox((2.15, 0.16, 0.12), (bx, 0, -1.96), 'Beam')
            for sd in (-1, 1):
                beam((bx - 0.75, sd * 0.09, -1.8), (bx + 0.55, sd * 0.09, -0.7), 0.09, 0.15, 'Beam', drop=('-x', '+x'))
                prism([(0.0, 0.0), (0.54, -0.2), (0.64, 0.52), (0.0, 0.34)], sd * 0.07, sd * 0.13, 'y', 'Steel')
                for o in CUR['parts']['Steel'][-1:]:
                    o.data.transform(Matrix.Translation((bx + 0.33, 0, -1.08)))
            return
        cbox((1.4, 0.12, 1.05), (bx, 0, -1.05), 'WoodL')
        cbox((1.55, 0.16, 0.12), (bx, 0, -0.5), 'Beam')
        for sd in (-1, 1):   # broad axe: handle diagonal, head as a flared blade
            beam((bx - 0.5, sd * 0.09, -1.45), (bx + 0.38, sd * 0.09, -0.72), 0.06, 0.1, 'Beam', drop=('-x', '+x'))
            prism([(0.0, 0.0), (0.36, -0.12), (0.42, 0.34), (0.0, 0.22)], sd * 0.07, sd * 0.11, 'y', 'Steel')
            for o in CUR['parts']['Steel'][-1:]:
                o.data.transform(Matrix.Translation((bx + 0.26, 0, -0.92)))


# ================================================================ COTTAGE
def cottage_v1():
    x0, x1, y0, y1 = -3.4, 2.95, -3.0, 4.6
    zp, zw = 0.7, (5.8 if V3 else 5.0)
    dz = zw - 5.0
    pitch = math.radians(50)
    tp = math.tan(pitch)
    yc, half = (y0 + y1) / 2, (y1 - y0) / 2
    zr = zw + half * tp
    bb(x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, -0.5, zp, 'Stone', drop=('-z',))
    prism([(y0, zp), (y1, zp), (y1, zw), (yc, zr), (y0, zw)], x0, x1, 'x', 'Plaster')
    if V3:
        dt = cottage_thatch_v3(x0, x1, y0, y1, zw, pitch)
    else:
        dt = cottage_thatch_v1(x0, x1, y0, y1, zw, pitch)
    cottage_body_v1(x0, x1, y0, y1, zp, zw, dz, pitch, dt)


def cottage_thatch_v3(x0, x1, y0, y1, zw, pitch):
    """Thatch in three stepped courses per slope (thick butts), front eave high (z ~5) so the walls show,
    a ridge roll held by thin hazel liggers and wrapped binding bands (no pegs sticking up), moss strips along
    the eave roll and under the ridge."""
    tp = math.tan(pitch)
    yc, half = (y0 + y1) / 2, (y1 - y0) / 2
    zr = zw + half * tp
    t = 0.7
    dt = t / math.cos(pitch)
    xa, xb = x0 - 0.35, x1 + 0.35
    rr = random.Random(3)
    for sg in (-1, 1):
        ov = 0.65 if sg < 0 else 1.0
        ce, ze = yc + sg * (half + ov), zw - ov * tp
        fs = (0.0, 0.36, 0.69, 1.0)
        for i in range(3):   # course i: lower edge stands proud (butt), upper edge tucks under the next course
            ca, cb = ce + (yc - ce) * fs[i], ce + (yc - ce) * fs[i + 1]
            za, zb = ze + (zr - ze) * fs[i], ze + (zr - ze) * fs[i + 1]
            butt = 0.42 - 0.08 * i
            pts = [(ca, za - 0.05), (cb, zb), (cb, zb + dt), (ca + sg * 0.12, za + dt + butt)]
            prism(pts, xa + 0.05 * i, xb - 0.05 * i, 'x', 'Thatch', n=3, sag=0.12)
        # rolled eave
        prism([(ce + sg * 0.1, ze + dt * 0.5 - 0.42), (ce + sg * 0.45, ze + dt * 0.5),
               (ce + sg * 0.1, ze + dt * 0.5 + 0.5), (ce - sg * 0.35, ze + dt * 0.5)],
              x0 - 0.45, x1 + 0.45, 'x', 'ThatchD', n=3, sag=0.12)
        for xe in (xa, xb):   # rolled rake edges
            seg((xe, ce, ze + dt * 0.5 + 0.2), (xe, yc, zr + dt * 0.6 + 0.2), 0.34, 'ThatchD', segs=5, caps=False)
        # moss strips along the eave roll and under the ridge (~1.2 x 0.3)
        for fx, fc, ls in ((0.16, 0.05, 1.4), (0.58, 0.04, 1.1), (0.82, 0.06, 1.3), (0.3, 0.9, 1.3), (0.7, 0.92, 1.0)):
            if sg < 0 and fc < 0.5 and fx > 0.5:
                continue   # keep the front eave over the window clean
            sc = xa + (xb - xa) * fx
            cc = ce + (yc - ce) * fc
            zz = ze + (zr - ze) * fc + dt + (0.42 if fc < 0.5 else 0.05) - 0.12 * math.sin(math.pi * fx)
            bm = moss_bm(ls, 0.34, rr)
            xform(bm, (sc, cc + sg * 0.08, zz), (-sg * pitch, 0, 0))
            link(bm, 'Moss')
    # ridge roll, liggers along its foot, binding bands around it
    zrr = zr + dt - 0.1
    seg((x0 - 0.55, yc, zrr), (x1 + 0.55, yc, zrr), 0.62, 'ThatchD', segs=6)
    for sg in (-1, 1):
        seg((x0 - 0.45, yc + sg * 0.56, zrr - 0.3), (x1 + 0.45, yc + sg * 0.56, zrr - 0.3), 0.07, 'Beam', segs=4)
    for k in range(5):
        xx = x0 - 0.2 + k * (x1 - x0 + 0.4) / 4
        seg((xx - 0.075, yc, zrr), (xx + 0.075, yc, zrr), 0.66, 'Beam', segs=6, caps=False)
    return dt


def cottage_thatch_v1(x0, x1, y0, y1, zw, pitch):
    tp = math.tan(pitch)
    yc, half = (y0 + y1) / 2, (y1 - y0) / 2
    zr = zw + half * tp
    # thatch: thick slabs with a sagging ridge, rolled eaves and rakes, a ridge roll with binding pegs
    t = 0.95
    zr_, dt = gable_roof(x0 - 0.35, x1 + 0.35, y0, y1, zw, pitch, 1.0, t, 'Thatch', None, axis='x', sag=0.14,
                         ridge=None, over_lo=1.35, courses=0, moss=((0.18, 0.45, 1.4, 1.1), (0.72, 0.3, 1.0, 0.8),
                                                      (0.55, 0.7, 1.6, 0.9)), seed=3)
    for sg in (-1, 1):
        ov = 1.35 if sg < 0 else 1.0
        ce = yc + sg * (half + ov)
        ze = zw - ov * tp
        prism([(ce + sg * 0.1, ze + dt * 0.5 - 0.42), (ce + sg * 0.45, ze + dt * 0.5),
               (ce + sg * 0.1, ze + dt * 0.5 + 0.42), (ce - sg * 0.35, ze + dt * 0.5)],
              x0 - 0.45, x1 + 0.45, 'x', 'ThatchD', n=3, sag=0.12)
        # stepped thatch courses (layered look)
        for f in (0.34, 0.66):
            cc = ce + (yc - ce) * f
            zz = ze + (zr - ze) * f + dt
            prism([(cc, zz - 0.04), (cc - sg * 0.6, zz + 0.6 * tp - 0.04), (cc + sg * 0.12, zz + 0.24)],
                  x0 - 0.3, x1 + 0.3, 'x', 'ThatchD' if f < 0.5 else 'Thatch', n=3, sag=0.12)
        for xe in (x0 - 0.35, x1 + 0.35):   # rolled rake edges
            seg((xe, ce, ze + dt * 0.5), (xe, yc, zr + dt * 0.6), 0.32, 'ThatchD', segs=5, caps=False)
    seg((x0 - 0.55, yc, zr + dt - 0.1), (x1 + 0.55, yc, zr + dt - 0.1), 0.62, 'ThatchD', segs=6)
    for k in range(6):
        xx = x0 - 0.3 + k * (x1 - x0 + 0.6) / 5
        cbox((0.22, 1.5, 0.22), (xx, yc, zr + dt + 0.18), 'Beam', rot=(0, 0, 0))
    return dt


def cottage_body_v1(x0, x1, y0, y1, zp, zw, dz, pitch, dt):
    tp = math.tan(pitch)
    yc, half = (y0 + y1) / 2, (y1 - y0) / 2
    zr = zw + half * tp
    # eyebrow dormer over the door with a lit attic window
    xd, wd = -0.45, 2.3
    yf = y0 + 0.9
    zb = zw + (yf - y0) * tp + dt - 0.2
    zt = zb + 1.9
    yb = y0 + (zt + 0.5 - zw - dt) / tp
    bb(xd - wd / 2, xd + wd / 2, yf, yb, zb - 0.6, zt, 'Plaster', drop=('-z', '+y'))
    prism([(xd - wd / 2 - 0.55, zt - 0.35), (xd + wd / 2 + 0.55, zt - 0.35), (xd + wd / 2 + 0.2, zt + 0.55),
           (xd, zt + 1.05), (xd - wd / 2 - 0.2, zt + 0.55)], yf - 0.6, yb + 0.6, 'y', 'Thatch')
    prism([(xd - wd / 2 - 0.65, zt - 0.5), (xd + wd / 2 + 0.65, zt - 0.5), (xd + wd / 2 + 0.6, zt - 0.2),
           (xd - wd / 2 - 0.6, zt - 0.2)], yf - 0.75, yf - 0.3, 'y', 'ThatchD')
    with frame((0, yf, 0)):
        window(xd, zb + 0.35, 1.2, 1.05, shutters=False, bars=1, sill=False)
        post(xd - wd / 2 + 0.15, zb - 0.1, zt - 0.2, w=0.3)
        post(xd + wd / 2 - 0.15, zb - 0.1, zt - 0.2, w=0.3)
    # front: bench, door, lantern, window over the woodpile
    with frame((0, y0, 0)):
        for u in (x0 + 0.25, x1 - 0.25):
            post(u, zp, zw, w=0.5)
        rail(x0, x1, zp + 0.18, w=0.36)
        rail(x0, x1, zw - 0.22, w=0.44)
        post(-1.85, zp, zw - 0.2)
        post(0.95, zp, zw - 0.2)
        rail(0.95, x1, 2.05, w=0.32)
        rail(0.95, x1, 3.85 + dz * 0.5, w=0.32)
        rail(x0, -1.85, 2.6, w=0.32)
        brace((-3.1, 2.75), (-2.05, 4.6 + dz))
        door(-0.45, 2.0, 3.95 if V3 else 3.75, z0=0.4)
        bb(-1.7, 0.8, -0.95, 0.0, -0.3, 0.4, 'StoneL', drop=('-z',))
        lantern(1.2, 3.35)
        window(1.9, 2.25, 1.0, 1.4, shutters=False, bars=1, sill=True)
        if V3:   # deeper bench in light wood with a bucket on it, readable from the game camera
            bench(-3.25, -2.05, d=0.75, h=1.05)
            barrel(-2.5, -0.5, 1.13, r=0.24, h=0.42)   # small wooden pail with iron hoops
        else:
            bench(-3.2, -2.1)
        stones(x0 - 0.12, x1 + 0.12, -0.1, zp, 31, out=0.14, skip=((-1.75, 0.85, -1, 1),))
    logpile(1.0, 2.85, y0 - 1.15, y0 - 0.15, 0.0, 1.75, '-y', 0.24, seed=5)
    # garden side (+x): gable with attic window, fenced vegetable bed
    zt_r = lambda u: zw + (half - abs(u - yc)) * tp - 0.15
    with frame((x1, 0, 0), math.pi / 2):
        for u in (y0 + 0.25, y1 - 0.25):
            post(u, zp, zw, w=0.5)
        rail(y0, y1, zp + 0.18, w=0.36)
        rail(y0, y1, zw - 0.22, w=0.44)
        for u in (-0.9, 2.5):
            post(u, zp, zt_r(u) - 0.1)
        brace((2.7, 0.95), (4.15, 4.6 + dz))
        brace((-2.75, 4.6 + dz), (-1.1, 0.95))
        window(0.8, 2.2, 1.3, 1.4, shutters=True, bars=1)
        rail(-0.9, 2.5, 6.6 + dz, w=0.32)
        window(0.8, 7.0 + dz, 0.9, 1.0, shutters=False, bars=0, sill=False)
        stones(y0, y1, -0.1, zp, 33, out=0.14)
    pickets((x1 + 0.95, y0 - 2.85, 0), (x1 + 0.95, y1 - 1.2, 0), 1.25, 7)
    pickets((x1 + 0.12, y0 - 2.85, 0), (x1 + 0.95, y0 - 2.85, 0), 1.25, 8, step=0.45)
    bed(x1 + 0.15, x1 + 0.85, y0 - 2.7, y1 - 1.4, 9, rows='y', flowers=3)
    # back (+y)
    with frame((0, y1, 0), math.pi):
        for u in (-x1 + 0.25, -x0 - 0.25):
            post(u, zp, zw, w=0.5)
        rail(-x1, -x0, zp + 0.18, w=0.36)
        rail(-x1, -x0, zw - 0.22, w=0.44)
        post(-0.6, zp, zw - 0.2)
        brace((-2.65, 0.95), (-0.8, 4.6 + dz))
        window(1.6, 2.2, 1.3, 1.4, shutters=True, bars=1)
    # left (-x): chimney side, shuttered window
    with frame((x0, 0, 0), -math.pi / 2):
        for u in (-y1 + 0.25, -y0 - 0.25):
            post(u, zp, zw, w=0.5)
        rail(-y1, -y0, zp + 0.18, w=0.36)
        rail(-y1, -y0, zw - 0.22, w=0.44)
        for u in (-2.2, 0.9):
            post(u, zp, zw - 0.2)
        brace((-4.35, 0.95), (-2.4, 4.6 + dz))
        window(-1.0, 2.2, 1.1, 1.3, lit=False, shutters=True, bars=0)
    chimney(x0 + 1.0, yc + 1.9, 1.1, 1.1, zw, zr + 2.1)


def cottage_v2():
    x0, x1, y0, y1 = -2.9, 2.9, -2.8, 5.6
    zs, zw = 2.6, 4.8
    pitch = math.radians(56)
    tp = math.tan(pitch)
    half = (x1 - x0) / 2
    zr = zw + half * tp
    # field-stone ground walls, boarded upper walls and gables
    bb(x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, -0.5, zs, 'StoneD', drop=('-z',))
    bb(x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, zs - 0.05, zs + 0.18, 'Beam', drop=('-z',))
    prism([(x0, zs), (x1, zs), (x1, zw), (0.0, zr), (x0, zw)], y0, y1, 'y', 'Boards')
    # shingle roof: short eave on the garden side, long catslide down over the woodpile (-x)
    zr_, dt = gable_roof(y0 - 0.75, y1 + 0.45, x0, x1, zw, pitch, 0.75, 0.4, 'Shingle', 'Beam', axis='y', sag=0.1,
                         courses=3, course_key='ShingleD', over_lo=1.15, ridge='box',
                         moss=((0.25, 0.2, 2.4, 0.8), (0.7, 0.12, 3.0, 0.7), (0.45, 0.55, 1.4, 0.7),
                               (0.85, 0.32, 1.6, 0.6)), seed=4)
    # catslide supports and the woodpile under the eave
    ze = zw - 1.15 * tp
    for yy in (y0 - 0.4, 2.0, y1 - 0.2):
        post_w = 0.36
        bb(x0 - 1.0 - post_w / 2, x0 - 1.0 + post_w / 2, yy - post_w / 2, yy + post_w / 2, 0, ze - 0.15, 'Beam')
    bb(x0 - 1.2, x0 - 0.8, y0 - 0.7, y1 + 0.3, ze - 0.45, ze - 0.05, 'Beam')
    logpile(x0 - 0.95, x0 - 0.15, y0 - 0.1, y1 - 0.4, 0.0, 2.3, '-x', 0.27, seed=6)
    # front gable: door with a stone lintel, bench, lantern, window, attic window
    zt_f = lambda u: zw + (half - abs(u)) * tp - 0.15
    with frame((0, y0, 0)):
        stones(x0 - 0.12, x1 + 0.12, -0.2, zs - 0.05, 41, out=0.2, keys=('Stone', 'StoneL', 'Stone'),
               dens=0.85, hmin=0.5, hmax=0.75, skip=((-0.9, 1.3, 0, 4.3), (1.5, 2.7, 1.6, 3.4)))
        for u in [x0 + 0.45 + k * 0.62 for k in range(9)]:
            if abs(u - 0.2) < 0.3:
                continue
            post(u, zs + 0.18, zt_f(u) - 0.1, w=0.16, d=0.1, key='Beam')
        door(0.2, 1.9, 3.5, z0=0.4, frame_key='Beam')
        bb(-0.95, 1.35, -0.34, 0.05, 4.1, 4.5, 'Stone', drop=DB)
        bb(-1.2, 1.6, -1.0, 0.0, -0.3, 0.4, 'Stone', drop=('-z',))
        lantern(-1.25, 3.2)
        bench(-2.75, -1.45)
        window(2.1, 1.85, 0.95, 1.3, shutters=False, bars=1)
        window(0.0, 5.55, 1.05, 1.05, shutters=True, bars=1, sill=True)
        rail(x0, x1, zw - 0.15, w=0.3)
    # garden: wattle-fenced bed in the front-right corner
    wattle((1.2, y0 - 3.0, 0), (x1 + 1.05, y0 - 3.0, 0), 1.0, 12)
    wattle((x1 + 1.05, y0 - 3.0, 0), (x1 + 1.05, y0 + 1.6, 0), 1.0, 13)
    bed(1.35, x1 + 0.9, y0 - 2.85, y0 - 1.45, 14, rows='x', flowers=2)
    bed(x1 + 0.2, x1 + 0.9, y0 - 1.3, y0 + 1.4, 15, rows='y', flowers=1)
    # right side: window low in the stone, small upper window, battens
    with frame((x1, 0, 0), math.pi / 2):
        stones(y0 - 0.12, y1 + 0.12, -0.2, zs - 0.05, 42, out=0.2, keys=('Stone', 'StoneL', 'Stone'), dens=0.75,
               hmin=0.5, hmax=0.75, skip=((0.6, 2.3, 1.4, 3.3),))
        window(1.45, 1.7, 1.1, 1.25, shutters=True, bars=1)
        for u in [y0 + 0.5 + k * 1.05 for k in range(9)]:
            post(u, zs + 0.18, zw - 0.15, w=0.16, d=0.1)
        rail(y0, y1, zw - 0.15, w=0.3)
    # back and left: plainer
    with frame((0, y1, 0), math.pi):
        stones(-x1, -x0, -0.2, zs - 0.05, 43, out=0.2, dens=0.5)
        window(-0.6, 5.3, 0.9, 1.0, lit=True, shutters=False, bars=0)
        for u in (-2.2, -1.4, 0.4, 1.2, 2.0):
            post(u, zs + 0.18, zt_f(u) - 0.1, w=0.16, d=0.1)
    with frame((x0, 0, 0), -math.pi / 2):
        stones(-y1, -y0, 1.6, zs - 0.05, 44, out=0.2, dens=0.5)
        window(-1.6, 2.9, 0.9, 1.0, lit=True, shutters=True, bars=0, sill=False)
    # moss at the stone foot
    rr = random.Random(45)
    for k in range(6):
        if k < 3:
            xx = rr.uniform(x0, x1)
            cbox((rr.uniform(0.8, 1.5), 0.3, 0.35), (xx, y0 - 0.35, 0.05), 'Moss', drop=('-z',))
        else:
            yy = rr.uniform(y0, y1)
            cbox((0.3, rr.uniform(0.8, 1.5), 0.35), (x1 + 0.35, yy, 0.05), 'Moss', drop=('-z',))
    chimney(0.0, y1 - 1.6, 1.15, 1.15, zw + 1.0, zr + 1.9)


# ================================================================ WORKSHOP
def gate(u0, u1, h, z0=0.0, arch=None):
    """Closed double plank gate (local wall frame) with Z ledgers (mirrored), strap hinges and ring pulls."""
    w = u1 - u0
    um = (u0 + u1) / 2
    for s, (a, b) in enumerate(((u0, um - 0.03), (um + 0.03, u1))):
        cbox((b - a, 0.16, h), ((a + b) / 2, -0.08, z0 + h / 2), 'Door', drop=DB)
        for k in range(1, 4):   # plank seams
            uu = a + (b - a) * k / 4
            cbox((0.05, 0.03, h - 0.1), (uu, -0.17, z0 + h / 2), 'Beam', drop=DB)
        for zz in (z0 + 0.6, z0 + h - 0.6):
            cbox((b - a - 0.2, 0.12, 0.38), ((a + b) / 2, -0.22, zz), 'Beam', drop=DB)
        if s == 0:
            brace((a + 0.25, z0 + 0.85), (b - 0.25, z0 + h - 0.85), w=0.34, d=0.12)
        else:
            brace((a + 0.25, z0 + h - 0.85), (b - 0.25, z0 + 0.85), w=0.34, d=0.12)
        hinge_u = a + 0.75 if s == 0 else b - 0.75
        for zz in (z0 + 0.6, z0 + h - 0.6):
            cbox((1.5, 0.06, 0.16), (hinge_u, -0.3, zz), 'Metal', drop=DB)
        cyl(0.16, 0.06, ((um - 0.35) if s == 0 else (um + 0.35), -0.3, z0 + h * 0.48), 'Metal', segs=6,
            rot=(math.pi / 2, 0, 0))


def workshop_v1():
    x0, x1, y0, y1 = -7.6, 7.6, -2.4, 7.8
    zp, zw = 0.8, 5.8
    pitch = math.radians(42)
    tp = math.tan(pitch)
    half = (x1 - x0) / 2
    zr = zw + half * tp
    bb(x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, -0.5, zp, 'Stone', drop=('-z',))
    prism([(x0, zp), (x1, zp), (x1, zw), (0.0, zr), (x0, zw)], y0, y1, 'y', 'Plaster')
    mo = (((0.18, 0.07, 1.3, 0.3), (0.62, 0.05, 1.1, 0.28), (0.4, 0.9, 1.2, 0.3), (0.82, 0.88, 0.9, 0.26))
          if V3 else ((0.15, 0.3, 1.8, 0.9), (0.75, 0.2, 1.2, 0.7), (0.5, 0.65, 1.0, 0.6)))
    zr_, dt = gable_roof(y0 - 0.85, y1 + 0.3, x0, x1, zw, pitch, 0.45, 0.45, 'Tile', 'TileD', axis='y', sag=0.16,
                         courses=4, ridge='box', moss=mo, seed=5)
    # bargeboards on the front gable
    for sg in (-1, 1):
        beam((sg * (half + 0.5), y0 - 0.95, zw - 0.5 * tp + 0.05), (0, y0 - 0.95, zr + dt + 0.1), 0.3, 0.6,
             'Beam')
    zt_f = lambda u: zw + (half - abs(u)) * tp - 0.1
    with frame((0, y0, 0)):
        stones(x0 - 0.12, x1 + 0.12, -0.1, zp, 51, out=0.14, skip=((-7.1, -0.3, -1, 2),))
        for u in (x0 + 0.27, x1 - 0.27):
            post(u, zp, zw, w=0.55)
        rail(x0, x1, zw - 0.25, w=0.5)
        rail(-0.3, x1, zp + 0.18, w=0.36)
        # gate in a heavy frame
        post(-6.85, 0.0, 5.25, w=0.5, d=0.3)
        post(-0.55, 0.0, 5.25, w=0.5, d=0.3)
        cbox((7.0, 0.36, 0.6), (-3.7, -0.18, 5.45), 'Beam', drop=DB)
        gate(-6.6, -0.8, 5.0)
        # work-stand bay: window behind the bench, posts and braces
        for u in (2.0, 4.7):
            post(u, zp, zw - 0.3)
        rail(-0.3, 2.0, 3.1, w=0.32)
        brace((-0.1, 0.95), (1.8, 3.0))
        brace((4.9, 3.25), (6.9, 5.35))
        window(3.35, 2.35, 1.8, 1.45, shutters=False, bars=2, sill=True)
        # gable: posts to the roof line, loft door, lit lunette, hoist beam
        for u in (-4.6, -1.3, 1.3, 4.6):
            post(u, zw, zt_f(u), w=0.4)
        brace((-7.1, zw + 0.25), (-4.8, zw + 2.0))
        brace((4.8, zw + 2.0), (7.1, zw + 0.25))
        rail(-1.3, 1.3, 9.75, w=0.34)
        cbox((2.1, 0.14, 2.9), (0, -0.07, 8.25), 'Door', drop=DB)
        for zz in (7.3, 9.2):
            cbox((1.8, 0.06, 0.14), (-0.1, -0.16, zz), 'Metal', drop=DB)
        window(0, 10.25, 0.9, 0.8, shutters=False, bars=0, sill=False)
        cbox((0.4, 3.0, 0.45), (0, -1.5, 11.55), 'Beam', drop=('+y',))
        cyl(0.24, 0.16, (0, -2.75, 11.12), 'Metal', segs=6, rot=(0, math.pi / 2, 0))
        if V3:   # rope hauled up: a short coil and hook under the pulley, nothing crosses the rail (no T on the axis)
            cbox((0.06, 0.06, 0.45), (0, -2.75, 10.72), 'WoodL')
            cbox((0.2, 0.08, 0.16), (0.04, -2.75, 10.45), 'Metal')
        else:
            cbox((0.05, 0.05, 2.6), (0, -2.75, 9.8), 'WoodL')
        lantern(-7.25, 3.6, out=0.7)
    # lean-to work stand over the right half of the front
    yl0, yl1 = y0, -7.3
    zl0, zl1 = 5.4, 3.95
    for xx in (0.55, 7.2):
        bb(xx - 0.22, xx + 0.22, yl1 + 0.05, yl1 + 0.49, 0.0, zl1 - 0.25, 'Beam')
        bb(xx - 0.3, xx + 0.3, yl1 - 0.03, yl1 + 0.57, 0.0, 0.25, 'StoneL', drop=('-z',))
        beam((xx, yl1 + 0.27, zl1 - 1.5), (xx, yl1 + 1.6, zl1 - 0.25), 0.2, 0.22, 'Beam')
    bb(0.1, 7.7, yl1 + 0.05, yl1 + 0.5, zl1 - 0.62, zl1 - 0.2, 'Beam')
    tl = (zl0 - zl1) / (yl0 - yl1)
    prism([(yl0, zl0), (yl1 - 0.5, zl1 - 0.5 * tl), (yl1 - 0.5, zl1 - 0.5 * tl + 0.4), (yl0, zl0 + 0.4)],
          -0.2, 8.0, 'x', 'Tile', n=2, sag=0.08)
    prism([(yl1 - 0.45, zl1 - 0.5 * tl - 0.15), (yl1 - 0.62, zl1 - 0.5 * tl + 0.22), (yl1 - 0.4, zl1 - 0.5 * tl + 0.5)],
          -0.25, 8.05, 'x', 'TileD', n=2, sag=0.08)
    for xx in (2.6, 5.0):
        beam((xx, yl0, zl0 - 0.2), (xx, yl1 - 0.3, zl1 - 0.3), 0.25, 0.3, 'Beam')
    hanging_lantern(5.0, -5.4, zl1 + (zl0 - zl1) * 1.9 / 4.9 - 0.45, drop=0.7)
    # under the stand: bench with a vise, sawhorse with plank and saw, barrels, planks, cart wheel
    bb(1.6, 5.2, y0 - 1.0, y0 - 0.15, 1.95, 2.2, 'WoodL')
    for xx in (1.8, 5.0):
        bb(xx - 0.12, xx + 0.12, y0 - 0.9, y0 - 0.25, 0.0, 1.95, 'Beam', drop=('-z',))
    bb(1.8, 5.0, y0 - 0.85, y0 - 0.3, 0.45, 0.6, 'Beam')
    bb(4.4, 4.9, y0 - 1.25, y0 - 0.95, 1.9, 2.45, 'Metal')
    barrel(6.55, y0 - 0.85, 0.0)
    barrel(6.75, y0 - 2.1, 0.0, r=0.5, h=1.35)
    barrel(2.0, -6.6, 0.5, r=0.5, h=1.4, rot=(math.pi / 2, 0, 0.35))
    sawhorse(4.1, -5.4, 0.05)
    for k in range(3):
        beam((5.55 + k * 0.32, y0 - 1.25 - k * 0.05, 0.0), (5.55 + k * 0.38, y0 - 0.2, 4.3 - k * 0.2), 0.3, 0.1,
             'WoodL')
    wheel(0.55, -7.85, 1.25, r=1.2, yaw=0.15, lean=0.18)
    # sign on a bracket from the front-left corner
    sign(x0 + 0.35, y0 - 0.2, 6.55, length=2.6)
    # sides and back
    for side, (loc, yaw, u0, u1) in enumerate((((x1, 0, 0), math.pi / 2, y0, y1), ((x0, 0, 0), -math.pi / 2, -y1, -y0),
                                               ((0, y1, 0), math.pi, -x1, x1))):
        with frame(loc, yaw):
            stones(u0 - 0.12, u1 + 0.12, -0.1, zp, 52 + side, out=0.14, dens=0.4)
            for u in (u0 + 0.27, u1 - 0.27):
                post(u, zp, zw, w=0.55)
            rail(u0, u1, zw - 0.25, w=0.5)
            rail(u0, u1, zp + 0.18, w=0.36)
            if side < 2:
                n = 4
                us = [u0 + (u1 - u0) * k / n for k in range(1, n)]
                for u in us:
                    post(u, zp, zw - 0.3)
                wins = (us[0] + (us[1] - us[0]) / 2, us[1] + (us[2] - us[1]) / 2)
                window(wins[0], 2.3, 1.4, 1.45, lit=True, shutters=True, bars=1)
                window(wins[1], 2.3, 1.4, 1.45, lit=(side == 0), shutters=True, bars=1)
                brace((u0 + 0.6, 1.0), (us[0] - 0.25, zw - 0.5))
                brace((us[2] + 0.25, zw - 0.5), (u1 - 0.6, 1.0))
            else:
                for u in (-4.6, -1.3, 1.3, 4.6):
                    post(u, zp, zt_f(u))
                brace((-7.1, 1.0), (-4.8, zw - 0.5))
                brace((4.8, zw - 0.5), (7.1, 1.0))
                window(-2.95, 2.3, 1.4, 1.45, shutters=True)
                cbox((2.1, 0.14, 2.6), (0, -0.07, 8.0), 'Door', drop=DB)
    chimney(4.3, 5.2, 1.3, 1.3, zw + 1.0, zr + 1.8)


def workshop_v2():
    # main hall: field stone + boards, eave to the street, stone-arched gate, external chimney on the left gable
    x0, x1, y0, y1 = -7.2, 1.4, -1.2, 7.4
    zs, zw = 3.0, 6.0
    pitch = math.radians(50)
    tp = math.tan(pitch)
    yc, half = (y0 + y1) / 2, (y1 - y0) / 2
    zr = zw + half * tp
    bb(x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, -0.5, zs, 'StoneD', drop=('-z',))
    bb(x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, zs - 0.05, zs + 0.2, 'Beam', drop=('-z',))
    prism([(y0, zs), (y1, zs), (y1, zw), (yc, zr), (y0, zw)], x0, x1, 'x', 'Boards')
    zr_, dt = gable_roof(x0 - 0.55, x1 + 0.55, y0, y1, zw, pitch, 0.5, 0.42, 'Shingle', 'Beam', axis='x', sag=0.15, over_lo=0.95,
                         courses=3, course_key='ShingleD', ridge='box',
                         moss=((0.2, 0.22, 2.6, 0.8), (0.7, 0.12, 3.2, 0.7), (0.45, 0.55, 1.4, 0.6)), seed=6)
    # hoist dormer over the gate: loft door, beam and pulley
    xd, wd = -3.0, 2.4
    yf = y0 + 0.2
    zb = zw - 0.3
    zt = zw + 2.4
    yb = y0 + (zt + 0.4 - zw - dt) / tp
    bb(xd - wd / 2, xd + wd / 2, yf, yb, zb, zt, 'Boards', drop=('-z', '+y'))
    zr_d = zt + (wd / 2 + 0.35) * tp * 0.9
    for sg in (-1, 1):
        prism([(xd + sg * (wd / 2 + 0.45), zt - 0.4), (xd, zr_d), (xd, zr_d + 0.38), (xd + sg * (wd / 2 + 0.45), zt - 0.02)],
              yf - 0.5, yb + 0.5, 'y', 'Shingle')
    prism([(xd - 0.35, zr_d + 0.25), (xd, zr_d + 0.62), (xd + 0.35, zr_d + 0.25)], yf - 0.55, yb + 0.5, 'y', 'Beam')
    with frame((0, yf, 0)):
        cbox((1.7, 0.14, 2.0), (xd, -0.07, zb + 1.3), 'Door', drop=DB)
        frame_ring(xd - 0.85, xd + 0.85, zb + 0.3, zb + 2.3, 0.2, 0.22, 'Beam')
        cbox((0.4, 2.4, 0.42), (xd, -1.2, zt + 0.25), 'Beam', drop=('+y',))
        cyl(0.24, 0.16, (xd - 0.08, -2.15, zt - 0.2), 'Metal', segs=6, rot=(0, math.pi / 2, 0))
        cbox((0.05, 0.05, 2.0), (xd, -2.15, zt - 1.3), 'WoodL')
    zt_s = lambda u: zw + (half - abs(u - yc)) * tp - 0.15
    with frame((0, y0, 0)):
        stones(x0 - 0.12, x1 + 0.12, -0.2, zs - 0.05, 61, out=0.2, keys=('Stone', 'StoneL', 'Stone'), dens=0.85,
               hmin=0.5, hmax=0.8, skip=((-6.35, 0.15, -1, 6), (-7.15, -6.25, 2.2, 4.4)))
        gate(-5.6, -0.6, 3.4)
        # segmental arch of voussoirs over the gate, keystone larger
        cx, rad, za = -3.1, 2.9, 2.0
        n = 9
        for k in range(n):
            a0 = math.radians(156 - k * 132 / n)
            a1 = math.radians(156 - (k + 1) * 132 / n)
            am = (a0 + a1) / 2
            r_out = rad + (0.85 if k == n // 2 else 0.65)
            pts = [(cx + math.cos(a0) * rad, za + math.sin(a0) * rad), (cx + math.cos(a0) * r_out, za + math.sin(a0) * r_out),
                   (cx + math.cos(a1) * r_out, za + math.sin(a1) * r_out), (cx + math.cos(a1) * rad, za + math.sin(a1) * rad)]
            prism(pts, -0.34, 0.0, 'y', 'StoneL' if k % 2 == 0 else 'Stone')
        # fill above the gate leaves under the arch
        prism([(-5.7, 3.4)] + [(cx + math.cos(math.radians(a)) * rad, za + math.sin(math.radians(a)) * rad)
                                for a in (156, 120, 90, 60, 24)] + [(-0.5, 3.4)], -0.12, 0.0, 'y', 'Door')
        cbox((5.1, 0.2, 0.3), (-3.1, -0.2, 3.3), 'Beam', drop=DB)
        for u in (-5.95, -0.25):
            bb(u - 0.4, u + 0.4, -0.36, 0.0, -0.2, 3.2, 'StoneL', drop=DB)
        window(-6.65, 2.6, 0.75, 1.3, shutters=False, bars=0, sill=True)
        lantern(-6.65, 4.65, out=0.7)
        for u in [x0 + 0.5 + k * 1.05 for k in range(9)]:
            if xd - wd / 2 - 0.2 < u < xd + wd / 2 + 0.2:
                continue
            post(u, zs + 0.2, zw - 0.15, w=0.16, d=0.1)
        rail(x0, x1, zw - 0.2, w=0.32)
    # left gable with the external chimney
    with frame((x0, 0, 0), -math.pi / 2):
        stones(-y1, -y0, -0.2, zs - 0.05, 62, out=0.2, dens=0.55, skip=((-4.6, -2.0, -1, 20),))
        window(-6.0, 3.9, 1.0, 1.2, shutters=True, bars=1)
        window(-0.5, 3.9, 1.0, 1.2, lit=False, shutters=True, bars=0)
        for u in [-y1 + 0.5 + k * 0.9 for k in range(10)]:
            if -4.8 < u < -1.8:
                continue
            post(u, zs + 0.2, zt_s(-u) - 0.1, w=0.16, d=0.1)
    cy = 3.3
    bb(x0 - 0.95, x0, cy - 1.15, cy + 1.15, -0.4, 4.2, 'Stone', drop=('-z',))
    prism([(x0 - 0.95, 4.2), (x0, 4.2), (x0, 5.4), (x0 - 0.7, 5.4)], cy - 1.15, cy + 1.15, 'y', 'Stone')
    chimney(x0 - 0.35, cy, 0.7, 1.5, 5.4, zr + 1.6)
    with frame((x0 - 0.95, 0, 0), -math.pi / 2):
        stones(-cy - 1.15, -cy + 1.15, -0.2, 4.1, 63, out=0.12, keys=('StoneL', 'StoneD'), dens=0.5)
    # back
    with frame((0, y1, 0), math.pi):
        stones(-x1, -x0, -0.2, zs - 0.05, 64, out=0.2, dens=0.5)
        window(2.0, 1.6, 1.2, 1.3, shutters=True, bars=1)
        window(5.6, 1.6, 1.2, 1.3, lit=False, shutters=True, bars=1)
    # shed annex (szopa): open timber frame, mono-pitch shingle roof, work stand in front, log store behind
    sx0, sx1, sy0, sy1 = x1, 8.0, -5.3, y1
    zh, zl = 5.5, 3.6
    tl = (zh - zl) / (sx1 - sx0)
    px = sx1 - 0.3
    for yy in (sy0 + 0.25, 1.6, sy1 - 0.25):
        bb(px - 0.2, px + 0.2, yy - 0.2, yy + 0.2, 0.0, zl - 0.1 - 0.3 * tl, 'Beam')
        bb(px - 0.28, px + 0.28, yy - 0.28, yy + 0.28, 0.0, 0.25, 'StoneL', drop=('-z',))
    bb(sx0 + 0.1, sx0 + 0.5, sy0 + 0.05, sy0 + 0.45, 0.0, zh - 0.2, 'Beam')
    bb(sx0 + 0.02, sx0 + 0.58, sy0 - 0.03, sy0 + 0.53, 0.0, 0.25, 'StoneL', drop=('-z',))
    bb(px - 0.25, px + 0.25, sy0, sy1, zl - 0.55 - 0.3 * tl, zl - 0.1 - 0.3 * tl, 'Beam')
    beam((sx0 + 0.3, sy0 + 0.25, zh - 0.35), (px, sy0 + 0.25, zl - 0.35 - 0.3 * tl), 0.36, 0.4, 'Beam')
    for yy in (sy0 + 0.25, 1.6):
        beam((px, yy, zl - 1.7), (px - 1.4, yy, zl - 0.45 - 0.0 * tl), 0.2, 0.22, 'Beam')
    prism([(sx0 - 0.1, zh + 0.1), (sx1 + 0.3, zl - 0.4 * tl), (sx1 + 0.3, zl - 0.4 * tl + 0.36), (sx0 - 0.1, zh + 0.46)],
          sy0 - 0.6, sy1 + 0.35, 'y', 'Shingle', n=3, sag=0.12)
    prism([(sx1 + 0.25, zl - 0.4 * tl - 0.12), (sx1 + 0.45, zl - 0.4 * tl + 0.25), (sx1 + 0.15, zl - 0.4 * tl + 0.45)],
          sy0 - 0.65, sy1 + 0.4, 'y', 'Beam', n=3, sag=0.12)
    for k, (fy, fx, ly, lx) in enumerate(((0.2, 0.55, 2.0, 1.4), (0.7, 0.3, 1.6, 1.1))):
        yy = sy0 + (sy1 - sy0) * fy
        xx = sx0 + (sx1 - sx0) * fx
        cbox((lx, ly, 0.1), (xx, yy, zh - (xx - sx0) * tl + 0.43), 'Moss', rot=(0, math.atan(tl), 0), drop=('-z',))
    # log store: boarded back half (right side wall + back wall), logs stacked to the front
    with frame((sx1, 0, 0), math.pi / 2):
        cbox((sy1 - 2.0, 0.22, zl - 0.4), ((sy1 + 2.0) / 2, 0.11, (zl - 0.4) / 2), 'Boards', drop=('-z',))
    with frame((0, sy1, 0), math.pi):
        cbox((sx1 - sx0, 0.22, zl - 0.2), (-(sx0 + sx1) / 2, 0.11, (zl - 0.2) / 2), 'Boards', drop=('-z',))
    logpile(sx0 + 0.3, sx1 - 0.6, 3.6, sy1 - 0.3, 0.0, 2.55, '-y', 0.29, seed=8)
    # work stand
    bb(sx0 + 0.6, sx0 + 4.4, 1.8, 2.7, 2.0, 2.25, 'WoodL')
    for xx in (sx0 + 0.8, sx0 + 4.2):
        bb(xx - 0.12, xx + 0.12, 1.9, 2.6, 0.0, 2.0, 'Beam', drop=('-z',))
    bb(sx0 + 0.8, sx0 + 4.2, 1.95, 2.55, 0.45, 0.6, 'Beam')
    bb(sx0 + 3.4, sx0 + 3.9, 1.5, 1.85, 1.95, 2.5, 'Metal')
    sawhorse(4.4, -2.4, -0.08)
    hanging_lantern(5.0, -2.0, zh - (5.0 - sx0) * tl - 0.05, drop=0.8)
    barrel(7.0, -3.9, 0.0)
    barrel(6.9, -2.5, 0.0, r=0.5, h=1.35)
    barrel(2.6, -4.3, 0.5, r=0.5, h=1.4, rot=(math.pi / 2, 0, -0.5))
    for k in range(3):
        beam((sx0 + 0.25 + k * 0.05, -0.4 + k * 0.42, 0.0), (sx0 + 0.05, -0.3 + k * 0.42, 4.0 - k * 0.25), 0.1, 0.32,
             'WoodL')
    wheel(0.45, y0 - 0.45, 1.25, r=1.2, yaw=0.0, lean=-0.15)
    sign(sx0 + 0.3, sy0 + 0.2, 4.7, length=2.4, yaw=-math.pi / 2)


# ================================================================ build, join, parent, export
# materials folded together so each house stays at <= 14 meshes (brief R10)
MERGE = {
    ('v1', 'cot'): {'StoneD': 'Stone', 'StoneL': 'Stone', 'Moss': 'Green'},
    ('v2', 'cot'): {'StoneL': 'Stone', 'Moss': 'Green', 'LogEnd': 'WoodL'},
    ('v1', 'ws'): {},
    ('v3', 'cot'): {'StoneD': 'Stone', 'StoneL': 'Stone', 'Moss': 'Green', 'Plaster': 'PlasterC', 'Door': 'DoorC'},
    ('v3', 'ws'): {},
    ('v2', 'ws'): {'StoneD': 'Stone'},
}
HOUSES = (('city_cottage_02', 'cot', cottage_v2 if V2 else cottage_v1, (-11.0, 0.0, 0.0)),
          ('city_workshop_02', 'ws', workshop_v2 if V2 else workshop_v1, (5.0, 0.0, 0.0)))
finals_all, empties, report = [], [], []
for hname, prefix, fn, offset in HOUSES:
    CUR['parts'] = {}
    CUR['merge'] = MERGE[(VER, prefix)]
    fn()
    bpy.context.view_layer.update()
    emp = bpy.data.objects.new(hname, None)
    bpy.context.scene.collection.objects.link(emp)
    finals = []
    for key, objs in CUR['parts'].items():
        if not objs:
            continue
        for o in bpy.data.objects:
            o.select_set(False)
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        name = '%s_%s__%s' % (prefix, MT[key][0], MT[key][1])
        o.name = name
        o.data.name = name
        keep = o.data.materials[0]
        o.data.materials.clear()
        o.data.materials.append(keep)
        for p in o.data.polygons:
            p.use_smooth = False
            p.material_index = 0
        o.parent = emp
        finals.append(o)
    emp.location = offset
    tris = 0
    for o in sorted(finals, key=lambda o: o.name):
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        tris += n
        print('  %-32s %5d' % (o.name, n))
    lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
    print('HOUSE %s meshes %d tris %d bounds %s %s' % (hname, len(finals), tris, [round(x, 2) for x in lo],
                                                     [round(x, 2) for x in hi]))
    report.append((hname, len(finals), tris, lo, hi))
    finals_all += finals
    empties.append(emp)

bpy.context.view_layer.update()
for o in bpy.data.objects:
    o.select_set(o in finals_all or o in empties)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VER + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True, export_lights=False, export_cameras=False)
print('EXPORTED', os.path.join(HERE, VER + '.glb'))


# ---------------------------------------------------------------- render scene (direction C dusk), render-only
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


def scene_extras():
    CUR['parts'] = {}
    CUR['merge'] = {}
    MT.update({'RGround': ('g', 'x', '#4E6B40', 1.0), 'RCobble': ('c', 'x', '#6E6B66', 0.95),
               'RMount': ('m', 'x', '#2C3448', 1.0), 'RSnow': ('s', 'x', '#DCE5F0', 0.8),
               'RPine': ('p', 'x', '#203C2A', 0.9), 'RHouse': ('h', 'x', '#B9B2A2', 0.95),
               'RRoof': ('r', 'x', '#343B47', 0.9)})
    rr = random.Random(5)
    bb(-200, 200, -200, 200, -0.6, -0.02, 'RGround')
    bb(-200, 200, -16.0, -8.6, -0.6, 0.0, 'RCobble')
    for k in range(70):   # loose cobbles on the lane edge
        x = rr.uniform(-40, 40)
        bb(x, x + rr.uniform(0.6, 1.2), -8.9 + rr.uniform(-0.2, 0.2), -8.3, -0.1, 0.06, 'RCobble')
    for (x, y, w, d, hh) in ((-27, 3, 10, 12, 10), (31, 2, 10, 14, 11), (-52, -30, 14, 10, 12), (36, -30, 12, 10, 13),
                             (52, -30, 12, 10, 11), (-8, 26, 12, 10, 13), (14, 36, 10, 10, 12)):
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, -0.4, hh, 'RHouse')
        for dz in (0.0, hh - 0.6):
            bb(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, dz, dz + 0.6, 'Beam')
        prism([(-d / 2 - 1.3, 0.0), (d / 2 + 1.3, 0.0), (0.0, d * 0.75)], x - w / 2 - 0.8, x + w / 2 + 0.8, 'x',
              'RRoof')
        for o in CUR['parts']['RRoof'][-1:]:
            o.data.transform(Matrix.Translation((0, y, hh - 1.0)))
        fy = y + d / 2 + 0.12 if y < -20 else y - d / 2 - 0.12
        for xx in (x - w / 4, x + w / 4):
            for zz in (2.5, hh * 0.6):
                if rr.random() < 0.6:
                    bb(xx - 0.9, xx + 0.9, fy - 0.08, fy + 0.08, zz, zz + 2.0, 'Glow')
    for i in range(40):
        x, y = rr.uniform(-110, 110), rr.uniform(30, 110)
        hh = rr.uniform(14, 24)
        cyl(0.6, hh * 0.3, (x, y, 0), 'Beam', segs=5)
        for k in range(3):
            cyl(hh * (0.22 - k * 0.05), hh * 0.38, (x, y, hh * (0.18 + k * 0.24)), 'RPine', segs=7, r2=0.0)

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
                                       (-600, -700, 260, 420), (300, -800, 300, 520), (-900, -100, 260, 380),
                                       (900, -200, 260, 400))):
        peak(x, y, r_, h, 500 + k * 17)


CAMS = {
    # (location, target, lens): 1 = 3/4 front at player eye height, 2 = back / side, 3 = high game-camera view
    1: ((-17.0, -25.0, 5.5), (-1.5, 0.0, 5.0), 26),
    2: ((21.0, 29.0, 9.5), (-1.0, 1.5, 4.5), 28),
    3: ((-9.0, -33.0, 27.0), (-1.5, 0.5, 2.5), 30),
}


def render(shot):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '24'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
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
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.25
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(74), 0, math.radians(float(os.environ.get('SUNZ', '-40' if shot != 2 else '140'))))
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = float(os.environ.get('FILL', '0.75'))
    fill_d.color = (0.55, 0.62, 0.85)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(55), 0, math.radians(-25 if shot != 2 else 160))
    vol = bpy.data.materials.new('mist')
    vol.use_nodes = True
    nt = vol.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    vs = nt.nodes.new('ShaderNodeVolumeScatter')
    vs.inputs['Density'].default_value = 0.0011
    vs.inputs['Color'].default_value = hexcol('#8294B9')
    nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    me = bpy.data.meshes.new('mist')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(2200, 2200, 1200), verts=bm.verts)
    bm.to_mesh(me)
    mo = bpy.data.objects.new('mist', me)
    me.materials.append(vol)
    sc.collection.objects.link(mo)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.85'))
    loc, target, lens = CAMS[shot]
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        loc, target, lens = tuple(v[:3]), tuple(v[3:6]), v[6]
    cam.location = loc
    cam_d.lens = lens
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (VER, shot)))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if 'render' in ARGS:
    scene_extras()
    shots = [int(a) for a in ARGS[ARGS.index('render') + 1:]] or [1, 2, 3]
    for s in shots:
        render(s)
