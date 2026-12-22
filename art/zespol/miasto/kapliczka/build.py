"""Kapliczka Niepamieci (miasto.kapliczka-niepamieci) for Vaelthorn, round R14, prefab `city_oblivionshrine_01`.

The place of Ignacy, the Monk of Oblivion (stat / tree reset). A small old stone shrine with a statue of the
"Guardian of Oblivion": a tall hooded figure whose face is hidden under a shroud (folds of cloth, no face at all).
Around it extinguished candles (dark wicks, no flames), wreaths of dried flowers and a low ground mist (flat
translucent Glass rings). Cool palette: grey weathered stone, moss, a faint pale-blue Neon glow only in the niche.
NOT a Christian shrine: no cross, no halo, no praying hands, no gothic arch. The NPC stands in front (-Y).

v1 "Nisza Straznika": a squat stone niche on a stepped plinth (8 x 8, 11 high). Thick walls with big corner quoins,
a corbelled (stepped) opening instead of an arch, a heavy hipped stone roof with a stone ball finial. Inside, on a
pedestal ringed by a faint blue groove, the Guardian holds a shallow bowl of pale blue light at its waist.

v2 "Studnia Mgly": open-air. A round worn pavement with a mist well in the middle (blue light deep inside, mist
spilling over the rim), behind it a low curved wall with a tall plinth on which the Guardian leans over the well
and pours mist from a tilted urn. Two tall weathered steles frame it (wreaths tied around them).

Every output mesh is `<name>__<RobloxMaterial>`; mist meshes start with `mgla_` (Glass, no collision). No point
lights (Neon only). Front = Blender -Y, Z up, 1 unit = 1 stud, origin = centre of the base at ground level.

python3 build.py 1|2|3                -> v1.glb / v2.glb / v3.glb (v3 = v2 reworked after the critique) + triangle count, bounds
python3 build.py 1|2|3 render N        -> also render shot N (1..3, 4..5 = close-up checks) to vN_N.png
python3 build.py 1|2|3 karta           -> montage vN_karta.jpg (1280 x 1080) from vN_1..3.png
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
argv = [a for a in sys.argv[1:]]
VER = int(argv[0]) if argv else 1
VERSION = 'v%d' % VER
PI = math.pi

if len(argv) >= 2 and argv[1] == 'karta':
    from PIL import Image
    card = Image.new('RGB', (1280, 1080), (18, 22, 34))
    big = Image.open(os.path.join(HERE, VERSION + '_1.png')).convert('RGB').resize((1280, 800)).crop((0, 40, 1280, 760))
    card.paste(big, (0, 0))
    for k, n in enumerate((2, 3)):
        im = Image.open(os.path.join(HERE, '%s_%d.png' % (VERSION, n))).convert('RGB').resize((636, 397))
        card.paste(im.crop((0, 20, 636, 376)), (k * 644, 724))
    out = os.path.join(HERE, VERSION + '_karta.jpg')
    card.save(out, quality=92)
    print('KARTA', out)
    sys.exit(0)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, parts = {}, {}, {}


# v3: cool grey stone and statue (no beige), shroud one tone above the robe, darker water mirror, paler mist
COL3 = {'StoneL': '#979CA2', 'StoneM': '#7C8187', 'StoneD': '#5B5F65', 'StoneDD': '#43464B',
        'Statue': '#868A90', 'Robe': '#6C7076', 'Shroud': '#7A7E84', 'Bowl': '#4A4E54', 'Soot': '#36383C',
        'Glow': '#52657D', 'Mist': '#C9CED4'}


def mat(name, color, mesh, rough=0.85, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    if VER == 3 and name in COL3:
        color = COL3[name]
        if emit:
            emit = color
        if name == 'Mist':
            alpha = 0.34      # Roblox Transparency ~0.66
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = hexcol(emit)
        b.inputs['Emission Strength'].default_value = strength
    MATS[name] = m
    MESH[name] = mesh
    parts[name] = []
    return m


# palette: docs/wyglad/STYL.md (direction C), cool and grey; the only light is a dim pale-blue Neon
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('StoneDD', '#46474A', 'kamien_cokol__Slate', 0.96)
mat('Roof', '#343B47', 'dach__Slate', 0.9)
mat('RoofL', '#4A525E', 'dach_listwy__Slate', 0.9)
mat('Statue', '#8F8C85', 'posag__Marble', 0.75)
mat('Robe', '#5E5C59', 'posag_szata__Marble', 0.8)
mat('Shroud', '#C9C6BE', 'calun__Marble', 0.7)
mat('Bowl', '#3E4044', 'misa__Slate', 0.8)
mat('Glow', '#7E9CC0', 'poswiata__Neon', 0.5, 0.0, '#7E9CC0', 1.6)
mat('Wax', '#BDB39C', 'wosk__SmoothPlastic', 0.6)
mat('Wick', '#1E1E22', 'knoty__SmoothPlastic', 0.8)
mat('Wreath', '#5E5038', 'wianki__SmoothPlastic', 0.95)
mat('FlowerR', '#86504A', 'kwiaty_suche__SmoothPlastic', 0.9)
mat('FlowerY', '#A08848', 'kwiaty_zolte__SmoothPlastic', 0.9)
mat('Moss', '#3F6136', 'mech__Grass', 1.0)
mat('MossD', '#2F4A2B', 'mech_ciemny__Grass', 1.0)
mat('Soot', '#3A3936', 'sadza__Slate', 0.97)
mat('Lichen', '#8D977F', 'porosty__SmoothPlastic', 1.0)
mat('Mist', '#D3D9E2', 'mgla__Glass', 0.1, alpha=0.26)
mat('MistD', '#B9C2CF', 'mgla_gesta__Glass', 0.1, alpha=0.4)

XF = [Matrix.Identity(4)]


class xf:
    """Pushes a local transform: everything built inside goes through it."""

    def __init__(self, loc=(0, 0, 0), yaw=0.0, s=1.0, pitch=0.0, roll=0.0):
        self.m = (Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(roll, 4, 'Y')
                  @ Matrix.Rotation(pitch, 4, 'X') @ Matrix.Scale(s, 4))

    def __enter__(self):
        XF.append(XF[-1] @ self.m)

    def __exit__(self, *a):
        XF.pop()


def link(bm, m, name='p'):
    bm.transform(XF[-1])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts[m].append(o)
    return o


def _tri_now():
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for v in parts.values() for o in v)


_SEC = [('start', 0)]


def sec(name):
    _SEC.append((name, _tri_now()))


def xform(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*scale, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)


def box(size, c, m, rot=(0, 0, 0), bevel=0.0, drop_bottom=False, jit=0.0, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if drop_bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    elif bevel > 0 and min(size) > bevel * 2.5 and max(size) > 3.0:   # only big blocks get a chamfer
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5)
    if jit:
        rr = random.Random(seed)
        for v in bm.verts:
            v.co += Vector((rr.uniform(-jit, jit), rr.uniform(-jit, jit), rr.uniform(-jit, jit) * 0.5))
    xform(bm, c, rot)
    return link(bm, m)


def bb(x0, x1, y0, y1, z0, z1, m, bevel=0.0, drop_bottom=False, jit=0.0, seed=0):
    return box((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=bevel,
               drop_bottom=drop_bottom, jit=jit, seed=seed)


def cyl(r, h, loc, m, segs=8, r2=None, rot=(0, 0, 0), bottom=True, phase=0.0):
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=max(r2, 0.0001),
                          depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    if not bottom:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    if phase:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(phase, 3, 'Z'))
    xform(bm, loc, rot)
    return link(bm, m)


def ellip(c, r, m, sub=2, rot=(0, 0, 0), jitter=0.0, seed=0, cut=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    rr = random.Random(seed)
    for v in bm.verts:
        if jitter:
            v.co *= 1.0 + rr.uniform(-jitter, jitter)
        if cut is not None:
            v.co.z = max(v.co.z, cut)
    if cut is not None:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    xform(bm, c, rot, r)
    return link(bm, m)


def lathe(prof, m, segs=24, c=(0, 0, 0), a0=0.0, a1=None, phase=0.0, folds=0, famp=0.0, fz=None, jit=0.0, seed=0):
    """Revolves a closed (r, z) loop around Z. folds/famp: radial cloth folds (amplitude grows below z fz)."""
    full = a1 is None
    bm = bmesh.new()
    n = segs if full else segs + 1
    span = 2 * PI if full else (a1 - a0)
    rr = random.Random(seed)
    rings = []
    for i in range(n):
        a = a0 + phase + span * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rg = []
        jj = 1.0 + (rr.uniform(-jit, jit) if jit else 0.0)
        for r, z in prof:
            k = 1.0
            if folds and r > 0:
                w = 1.0 if fz is None else max(0.0, min(1.0, (fz - z) / max(fz, 1e-3) * 2.0 + 0.3))
                k += famp * w * math.sin(folds * a + 0.7 * math.sin(3 * a))
            rg.append(bm.verts.new((c[0] + r * k * jj * ca, c[1] + r * k * jj * sa, c[2] + z)))
        rings.append(rg)
    P = len(prof)
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for j in range(P):
            k = (j + 1) % P
            bm.faces.new((r0[j], r1[j], r1[k], r0[k]))
    if not full:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def ring(r0, r1, z0, z1, m, segs=32, c=(0, 0, 0), a0=0.0, a1=None, phase=0.0, jit=0.0, seed=0):
    return lathe([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], m, segs, c, a0, a1, phase, jit=jit, seed=seed)


def tube(pts, rad, m, segs=6, side=None, caps=True, phase=0.0, closed=False):
    """Tube through points; rad[i] is a radius or (r_side, r_up). closed=True joins the last ring to the first."""
    bm = bmesh.new()
    P = [Vector(p) for p in pts]
    N = len(P)
    rings = []
    for i, c in enumerate(P):
        if closed:
            t = (P[(i + 1) % N] - P[(i - 1) % N]).normalized()
        else:
            t = (P[min(i + 1, N - 1)] - P[max(i - 1, 0)]).normalized()
        ref = Vector(side) if side is not None else (Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)))
        sv = (ref - t * ref.dot(t)).normalized()
        uv = t.cross(sv).normalized()
        a, b = rad[i] if isinstance(rad[i], tuple) else (rad[i], rad[i])
        rg = []
        for k in range(segs):
            ang = 2 * PI * k / segs + phase
            rg.append(bm.verts.new(c + sv * math.cos(ang) * a + uv * math.sin(ang) * b))
        rings.append(rg)
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for r0, r1 in pairs:
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
    if caps and not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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


def frustum(x0, x1, y0, y1, z0, z1, inset, m, apex=False):
    """Hipped roof block: rectangle at z0 shrinking by `inset` to z1 (apex=True ends in a point)."""
    bm = bmesh.new()
    lo = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))]
    if apex:
        top = bm.verts.new(((x0 + x1) / 2, (y0 + y1) / 2, z1))
        for i in range(4):
            bm.faces.new((lo[i], lo[(i + 1) % 4], top))
    else:
        hi = [bm.verts.new(p) for p in ((x0 + inset, y0 + inset, z1), (x1 - inset, y0 + inset, z1),
                                        (x1 - inset, y1 - inset, z1), (x0 + inset, y1 - inset, z1))]
        bm.faces.new(hi)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(lo[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


def polar(r, a, z=0.0):
    return (r * math.cos(a), r * math.sin(a), z)


def moss(x, y, z, s, seed, m='Moss', flat=0.3):
    ellip((x, y, z), (s * 1.3, s, s * flat), m, sub=0, jitter=0.2, seed=seed, cut=-0.2, rot=(0, 0, seed))


def mist_ring(r0, r1, z, th, m, segs=24, seed=0, c=(0, 0, 0), wob=0.18):
    """Flat translucent annulus (r0 = 0 -> disc) with a wobbly outer edge."""
    bm = bmesh.new()
    rr = random.Random(seed)
    outer, inner = [], []
    for i in range(segs):
        a = 2 * PI * i / segs
        k = 1.0 + wob * math.sin(3 * a + seed) * 0.6 + rr.uniform(-wob, wob) * 0.5
        outer.append((c[0] + r1 * k * math.cos(a), c[1] + r1 * k * math.sin(a)))
        inner.append((c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a)))
    lo_o = [bm.verts.new((x, y, z)) for x, y in outer]
    hi_o = [bm.verts.new((x, y, z + th)) for x, y in outer]
    if r0 > 0:
        lo_i = [bm.verts.new((x, y, z)) for x, y in inner]
        hi_i = [bm.verts.new((x, y, z + th)) for x, y in inner]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((hi_i[i], hi_i[j], hi_o[j], hi_o[i]))
            bm.faces.new((lo_o[i], lo_o[j], lo_i[j], lo_i[i]))
            bm.faces.new((lo_o[i], hi_o[i], hi_o[j], lo_o[j]))
            bm.faces.new((lo_i[j], hi_i[j], hi_i[i], lo_i[i]))
    else:
        bm.faces.new(hi_o)
        bm.faces.new(lo_o[::-1])
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((lo_o[i], lo_o[j], hi_o[j], hi_o[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


# ================================================================ props
def candle(x, y, z, h, r, seed):
    """Extinguished candle: wax stub, melted puddle, a short dark wick, a drip down the side."""
    rr = random.Random(seed)
    if seed % 2 == 0:
        cyl(r * 1.5, 0.04, (x, y, z), 'Wax', segs=5, bottom=False)                    # melted puddle
    cyl(r, h, (x, y, z), 'Wax', segs=5, r2=r * 0.9, bottom=False, phase=rr.uniform(0, 1))
    cyl(0.035, 0.17, (x + rr.uniform(-0.02, 0.02), y, z + h - 0.02), 'Wick', segs=3, r2=0.02, bottom=False,
        rot=(rr.uniform(-0.3, 0.3), 0.25, 0))


def candle_group(x, y, z, seed, n=3, spread=0.35):
    rr = random.Random(seed)
    for k in range(n):
        a = k * 2.3 + rr.uniform(-0.4, 0.4)
        d = 0.0 if k == 0 else spread * rr.uniform(0.7, 1.1)
        candle(x + math.cos(a) * d, y + math.sin(a) * d, z, rr.uniform(0.35, 0.95) * (1.0 if k == 0 else 0.7),
               rr.uniform(0.1, 0.14), seed * 7 + k)


def wreath(c, R, seed, pitch=0.0, yaw=0.0, n_fl=4, r_tube=0.11):
    """Ring of dried stems with a few faded flowers. Built flat (XY) then tilted."""
    rr = random.Random(seed)
    with xf(c, yaw, 1.0, pitch):
        pts = [(R * (1 + rr.uniform(-0.06, 0.06)) * math.cos(2 * PI * i / 8),
                R * (1 + rr.uniform(-0.06, 0.06)) * math.sin(2 * PI * i / 8), rr.uniform(-0.03, 0.03))
               for i in range(8)]
        tube(pts, [r_tube * rr.uniform(0.85, 1.15) for _ in pts], 'Wreath', segs=3, closed=True, phase=PI / 2)
        for k in range(n_fl):
            a = 2 * PI * k / n_fl + rr.uniform(-0.3, 0.3)
            s = rr.uniform(0.11, 0.16)
            box((s * 2, s * 2, s * 1.2), (R * math.cos(a), R * math.sin(a), r_tube * 0.7),
                'FlowerR' if k % 2 == 0 else 'FlowerY', rot=(0.4, 0.3, a), jit=0.05, seed=seed + k)


def drape(w_top, w_bot, z_top, z_bot, y, m, folds=4, depth=0.09, th=0.08, cols=8, bulge=0.0, rag=0.0):
    """Hanging sheet in the XZ plane at y with vertical folds (front at -Y). bulge pushes the middle out."""
    bm = bmesh.new()
    rows = 3
    grid = []
    for i in range(rows + 1):
        t = i / rows
        z = z_top + (z_bot - z_top) * t
        w = w_top + (w_bot - w_top) * t
        row = []
        for k in range(cols + 1):
            u = k / cols
            x = -w / 2 + w * u
            fy = -depth * (0.4 + t) * math.sin(u * folds * PI) ** 2 - bulge * math.sin(u * PI) * (1 - t * 0.6)
            zk = z - (rag * math.sin(u * folds * PI) ** 2 if rag and i == rows else 0.0)   # ragged hem: tails
            row.append((bm.verts.new((x, y + fy, zk)), bm.verts.new((x, y + fy + th, zk))))
        grid.append(row)
    for i in range(rows):
        for k in range(cols):
            a, b = grid[i][k], grid[i][k + 1]
            c, d = grid[i + 1][k + 1], grid[i + 1][k]
            bm.faces.new((a[0], d[0], c[0], b[0]))
            bm.faces.new((a[1], b[1], c[1], d[1]))
    for i in range(rows):
        for k in (0, cols):
            bm.faces.new((grid[i][k][0], grid[i][k][1], grid[i + 1][k][1], grid[i + 1][k][0]))
    for k in range(cols):
        for i in (0, rows):
            bm.faces.new((grid[i][k][0], grid[i][k + 1][0], grid[i][k + 1][1], grid[i][k][1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(bm, m)


# ================================================================ the Guardian of Oblivion (feet z 0, faces -Y)
def guardian(pose='bowl', H=5.8):
    """Tall hooded figure, robe to the ground with deep folds, heavy mantle, the face covered by a shroud that falls
    from the hood over the chest. pose 'bowl': both hands hold a shallow bowl of light at the waist (palms under,
    not joined); pose 'urn': leans forward, a tilted urn in both hands pouring mist."""
    s = H / 5.8
    with xf((0, 0, 0), 0.0, s):
        # robe: wide hem, folds deepening towards the ground
        lathe([(1.2, 0.0), (1.15, 0.35), (0.98, 1.6), (0.8, 2.9), (0.66, 3.5), (0, 3.5)], 'Robe',
              segs=14, folds=7, famp=0.09, fz=3.4)
        ring(0.62, 0.72, 3.25, 3.45, 'Statue', segs=8)                                    # rope belt
        box((0.12, 0.1, 0.9), (0.25, -0.7, 2.85), 'Statue', rot=(0.12, 0, 0.05))          # belt end
        # chest and shoulders
        tube([(0, 0.04, 3.4), (0, 0.06, 4.1), (0, 0.04, 4.7)], [(0.66, 0.44), (0.76, 0.46), (0.58, 0.4)], 'Robe',
             segs=8, side=(1, 0, 0))
        # mantle over the shoulders, falling in folds down the back
        lathe([(0.35, 4.98), (0.86, 4.78), (1.0, 4.15), (0.92, 3.9), (0.8, 4.0), (0.35, 4.78)],
              'Robe', segs=10, folds=5, famp=0.06)
        drape(1.7, 2.0, 4.5, 0.4, 0.55, 'Statue', folds=3, depth=-0.12, th=0.12, cols=5)  # back of the mantle
        # hood: big, peaked a little backwards, rim framing the shroud
        hz = 5.25
        ellip((0, 0.12, hz), (0.6, 0.66, 0.68), 'Robe', sub=1, rot=(0, 0, 0.3))
        tube([(0, 0.35, hz + 0.5), (0, 0.62, hz + 0.62), (0, 0.85, hz + 0.45)], [0.26, 0.16, 0.05], 'Robe', segs=6)
        hood_rim = [(0.5 * math.cos(a), -0.38 - 0.1 * math.sin(a) ** 2, hz - 0.05 + 0.6 * math.sin(a))
                    for a in [PI * (i / 7) * 1.0 - 0.0 for i in range(8)]]
        hood_rim = [(-p[0], p[1], p[2]) for p in hood_rim[::-1]] if False else hood_rim
        rim = [(0.52 * math.cos(t), -0.42, hz - 0.15 + 0.66 * math.sin(t)) for t in
               [(-0.15 + (PI + 0.3) * i / 8) for i in range(9)]]
        tube(rim[::2], [0.13] * len(rim[::2]), 'Robe', segs=4)
        # the shroud: no face, only cloth. A rounded bulge where the face would be, then the cloth falls over the
        # chest in folds and ends in a ragged hem below the belt line.
        ellip((0, -0.3, hz - 0.05), (0.4, 0.26, 0.5), 'Shroud', sub=1, rot=(0, 0, 0.3))
        drape(0.74, 1.1, hz + 0.12, 3.15, -0.5, 'Shroud', folds=3, depth=0.1, th=0.07, cols=6, bulge=0.12)
        # arms in wide sleeves
        if pose == 'bowl':
            for sx in (-1, 1):
                tube([(sx * 0.82, 0.0, 4.55), (sx * 0.98, -0.12, 3.85), (sx * 0.78, -0.55, 3.35),
                      (sx * 0.55, -0.82, 3.3)], [0.24, 0.27, 0.3, 0.34], 'Robe', segs=6)
                ellip((sx * 0.45, -0.95, 3.22), (0.16, 0.2, 0.11), 'Statue', sub=0)           # hand under the bowl
            with xf((0, -1.05, 3.25)):
                lathe([(0.2, 0.0), (0.62, 0.3), (0.52, 0.3), (0.2, 0.12)], 'Bowl', segs=10)
                cyl(0.53, 0.02, (0, 0, 0.23), 'Glow', segs=10, bottom=False)
        else:   # urn
            ox = 0.5    # the urn is held off the centre line, at the figure's left side
            for sx in (-1, 1):
                tube([(sx * 0.82, 0.0, 4.55), (sx * 0.95 + ox * 0.3, -0.25, 3.9), (sx * 0.62 + ox, -0.75, 3.75),
                      (sx * 0.42 + ox, -1.0, 3.85)], [0.24, 0.27, 0.3, 0.33], 'Robe', segs=6)
                ellip((sx * 0.34 + ox, -1.08, 3.9), (0.13, 0.18, 0.13), 'Statue', sub=0)
            with xf((ox, -1.2, 3.95), 0.25, 1.0, 2.0):     # urn tipped forward, mouth towards -Y and down
                lathe([(0, -0.45), (0.2, -0.45), (0.36, -0.2), (0.38, 0.12), (0.2, 0.36), (0.22, 0.48),
                       (0.14, 0.48), (0, 0.4)], 'Bowl', segs=10)
                ring(0.36, 0.41, -0.05, 0.08, 'Statue', segs=10)


# ================================================================ v1: the niche
def quoins(x, y, z0, z1, sx, sy, seed, course=0.8, front=1.4):
    """Big alternating corner stones on a vertical edge at (x, y); sx/sy = outward directions."""
    rr = random.Random(seed)
    z = z0
    k = 0
    while z < z1 - 0.2:
        h = min(course * rr.uniform(0.85, 1.1), z1 - z)
        long_x = k % 2 == 0
        lx = front if long_x else front * 0.6
        ly = 0.8 if long_x else 1.4
        m = 'StoneL' if rr.random() < 0.65 else 'StoneM'
        bb(x - (lx if sx > 0 else 0) + (0.08 * sx), x + (lx if sx < 0 else 0) + 0.08 * sx,
           y - (ly if sy > 0 else 0) + 0.08 * sy, y + (ly if sy < 0 else 0) + 0.08 * sy,
           z + 0.03, z + h - 0.03, m, jit=0.04, seed=seed * 31 + k)
        z += h
        k += 1


def facing_blocks(x0, x1, z0, z1, y, ny, seed, n, m_choices=('StoneL', 'StoneD', 'StoneM')):
    """A few proud, staggered blocks on a wall face at y (ny = outward sign); never on aligned joints."""
    rr = random.Random(seed)
    for k in range(n):
        w, h = rr.uniform(0.9, 1.6), rr.uniform(0.55, 0.8)
        cx = rr.uniform(x0 + w / 2, x1 - w / 2)
        cz = rr.uniform(z0 + h / 2, z1 - h / 2)
        bb(cx - w / 2, cx + w / 2, y + (0 if ny > 0 else -0.07), y + (0.07 if ny > 0 else 0), cz - h / 2, cz + h / 2,
           rr.choice(m_choices), jit=0.02, seed=seed + k)


def facing_blocks_x(y0, y1, z0, z1, x, nx, seed, n, m_choices=('StoneL', 'StoneD', 'StoneM')):
    rr = random.Random(seed)
    for k in range(n):
        w, h = rr.uniform(0.9, 1.6), rr.uniform(0.55, 0.8)
        cy = rr.uniform(y0 + w / 2, y1 - w / 2)
        cz = rr.uniform(z0 + h / 2, z1 - h / 2)
        bb(x + (0 if nx > 0 else -0.07), x + (0.07 if nx > 0 else 0), cy - w / 2, cy + w / 2, cz - h / 2, cz + h / 2,
           rr.choice(m_choices), jit=0.02, seed=seed + k)


def build_v1():
    P = 0.6             # platform top
    X0, X1, Y0, Y1 = -3.4, 3.4, -2.3, 3.4       # shrine body (outer)
    IX = 2.35           # inner half-width of the niche (opening 4.7)
    IY = 2.5            # inner back
    ZW = 7.85           # wall top
    # ---- plinth: a worn step and a landing on a dark footing
    bb(-4.0, 4.0, -3.45, 4.0, 0.0, P, 'StoneDD', bevel=0.08, jit=0.05, seed=1)
    bb(-3.5, 3.5, -4.05, -3.35, 0.0, 0.3, 'StoneD', bevel=0.07, jit=0.05, seed=2)
    for k, x in enumerate((-2.3, -0.6, 1.1, 2.7)):                        # worn slabs on the landing
        bb(x - 0.82, x + 0.8, -3.35, -2.35, P, P + 0.05, 'StoneM' if k % 2 else 'StoneD', jit=0.03, seed=10 + k)
    for sx in (-1, 1):   # two squat posts flanking the landing, each with a dry stone bowl of dead flowers
        x = sx * 3.45
        bb(x - 0.4, x + 0.4, -3.3, -2.5, P, P + 1.35, 'StoneM', jit=0.04, seed=15 + sx)
        bb(x - 0.48, x + 0.48, -3.38, -2.42, P + 1.35, P + 1.5, 'StoneL')
        with xf((x, -2.9, P + 1.5)):
            lathe([(0.18, 0.0), (0.5, 0.3), (0.42, 0.3), (0.16, 0.1)], 'StoneD', segs=8)
            for k in range(3):
                a = k * 2.1 + sx
                box((0.24, 0.24, 0.14), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.3), 'FlowerR' if k else 'FlowerY',
                    rot=(0.3, 0.2, a), jit=0.04, seed=k + 3 * sx)
    sec('plinth')
    # ---- walls: solid cores (side walls, back wall), dark socle, string courses
    bb(X0, -IX, Y0, Y1, P, ZW, 'StoneM', bevel=0.05)
    bb(IX, X1, Y0, Y1, P, ZW, 'StoneM', bevel=0.05)
    bb(-IX, IX, IY, Y1, P, ZW, 'StoneM')
    bb(-IX, IX, IY - 0.05, IY, P, 6.3, 'StoneL')                                         # paler back of the niche
    bb(X0 - 0.12, X1 + 0.12, Y0 - 0.12, Y1 + 0.12, P, P + 0.85, 'StoneDD', bevel=0.06)    # dark socle band
    for z in (3.15, 5.55):                                       # string courses on the outer sides and back only
        for sx in (-1, 1):
            bb(min(sx * X1, sx * (X1 + 0.06)), max(sx * X1, sx * (X1 + 0.06)), Y0 + 1.1, Y1 + 0.06, z, z + 0.16,
               'StoneD')
        bb(X0 + 1.1, X1 - 1.1, Y1, Y1 + 0.06, z, z + 0.16, 'StoneD')
    # big alternating quoins on the four outer corners
    quoins(X0, Y0, P + 0.85, 6.3, -1, -1, 3, front=1.05)
    quoins(X1, Y0, P + 0.85, 6.3, 1, -1, 4, front=1.05)
    quoins(X0, Y1, P + 0.85, ZW - 0.3, -1, 1, 5, course=1.1)
    quoins(X1, Y1, P + 0.85, ZW - 0.3, 1, 1, 6, course=1.1)
    sec('walls')
    # ---- corbelled opening: two courses stepping in, then a deep lintel (no arch)
    for k, (z0, z1, xi) in enumerate(((6.3, 6.8, 2.0), (6.8, 7.3, 1.6))):
        for sx in (-1, 1):
            bb(min(sx * xi, sx * (IX + 0.05)), max(sx * xi, sx * (IX + 0.05)), Y0 - 0.1, Y0 + 1.0, z0, z1,
               'StoneL' if k == 0 else 'StoneM', jit=0.02, seed=70 + k + sx)
    bb(-2.6, 2.6, Y0 - 0.16, Y0 + 0.95, 7.3, ZW, 'StoneL', bevel=0.07, jit=0.03, seed=73)           # lintel
    for x in (-1.0, 0.0, 1.0):                                                                      # carved grooves
        bb(x - 0.34, x + 0.34, Y0 - 0.2, Y0 - 0.12, 7.5, 7.58, 'StoneD')
        bb(x - 0.2, x + 0.2, Y0 - 0.2, Y0 - 0.12, 7.7, 7.78, 'StoneD')
    for sx in (-1, 1):                                                                              # candle ledges
        bb(min(sx * IX, sx * (IX - 0.45)), max(sx * IX, sx * (IX - 0.45)), -0.6, 2.45, 3.0, 3.22, 'StoneL')
    sec('opening')
    # ---- cornice and the heavy hipped stone roof with a ball finial
    bb(X0 - 0.35, X1 + 0.35, Y0 - 0.35, Y1 + 0.35, ZW, ZW + 0.3, 'StoneL', bevel=0.06)
    bb(X0 - 0.6, X1 + 0.6, Y0 - 0.6, Y1 + 0.6, ZW + 0.3, ZW + 0.55, 'StoneD', bevel=0.05)
    RH = 1.7
    frustum(X0 - 0.6, X1 + 0.6, Y0 - 0.6, Y1 + 0.6, ZW + 0.55, ZW + 0.55 + RH, 3.0, 'Roof')
    for k in range(3):    # stone courses on the roof (lighter bands)
        t = (k + 1) / 4
        z = ZW + 0.55 + RH * t
        ins = 3.0 * t
        frustum(X0 - 0.6 + ins - 0.06, X1 + 0.6 - ins + 0.06, Y0 - 0.6 + ins - 0.06, Y1 + 0.6 - ins + 0.06,
                z - 0.08, z, 0.08, 'RoofL')
    cx, cy = 0.0, (Y0 + Y1) / 2
    zt = ZW + 0.55 + RH
    bb(cx - 0.9, cx + 0.9, cy - 0.9, cy + 0.9, zt, zt + 0.15, 'StoneD')
    cyl(0.36, 0.25, (cx, cy, zt + 0.15), 'StoneM', segs=6, r2=0.26)
    ellip((cx, cy, zt + 0.66), (0.38, 0.38, 0.34), 'StoneL', sub=1, jitter=0.03, seed=80)
    sec('roof')
    # ---- weathering: soot streaks, moss on the roof, cornice and footing
    # soot: a dark weather band under the cornice all round (never a vertical streak that could cross a course)
    for sx in (-1, 1):
        bb(min(sx * X1, sx * (X1 + 0.03)), max(sx * X1, sx * (X1 + 0.03)), Y0 + 1.1, Y1 - 1.0, ZW - 0.55, ZW - 0.05,
           'Soot')
    bb(X0 + 1.1, X1 - 1.1, Y1, Y1 + 0.03, ZW - 0.55, ZW - 0.05, 'Soot')
    for k, (x, y, z, s) in enumerate(((-3.2, -2.6, ZW + 0.7, 0.55), (2.8, 3.3, ZW + 0.9, 0.65),
                                      (1.6, -2.2, ZW + 1.1, 0.45), (-2.4, 2.8, ZW + 1.0, 0.6),
                                      (-1.0, 0.0, ZW + 2.0, 0.5))):
        moss(x, y, z, s, 90 + k, 'Moss' if k % 2 else 'MossD')
    for k, (x, y, s) in enumerate(((-3.5, -2.5, 0.5), (3.55, 3.4, 0.6), (3.6, -1.4, 0.45), (-3.6, 2.4, 0.5))):
        moss(x, y, P + 0.25, s, 100 + k, 'MossD')
    moss(-3.9, -3.4, 0.6, 0.45, 110, 'Moss')
    moss(3.8, 3.95, 0.6, 0.5, 111, 'Moss')
    sec('weathering')
    # ---- the low pedestal and the Guardian, close to the opening
    PY = 0.45
    bb(-1.1, 1.1, PY - 1.1, PY + 1.1, P, P + 0.25, 'StoneD')
    bb(-0.9, 0.9, PY - 0.9, PY + 0.9, P + 0.25, P + 0.75, 'StoneM')
    for (x0, x1, y0, y1) in ((-1.4, 1.4, PY - 1.4, PY - 1.28), (-1.4, 1.4, PY + 1.28, PY + 1.4),
                             (-1.4, -1.28, PY - 1.28, PY + 1.28), (1.28, 1.4, PY - 1.28, PY + 1.28)):
        bb(x0, x1, y0, y1, P - 0.02, P + 0.025, 'Glow')                                   # faint groove of light
    with xf((0, PY, P + 0.75)):
        guardian('bowl', H=5.85)
    sec('guardian')
    # ---- extinguished candles, dried wreaths
    candle_group(-1.75, -1.25, P, 1, 4, 0.33)
    candle_group(1.75, -1.0, P, 2, 3, 0.3)
    candle_group(-2.1, 1.7, 3.22, 3, 3, 0.25)
    candle_group(2.1, 0.2, 3.22, 4, 2, 0.25)
    candle_group(-3.0, -3.75, 0.3, 5, 2, 0.3)
    candle_group(0.55, PY - 0.65, P + 0.75, 7, 2, 0.18)
    wreath((-1.0, -2.9, P + 0.12), 0.55, 21, pitch=0.12)                  # laid on the landing
    wreath((2.6, -2.8, P + 0.12), 0.5, 22, pitch=-0.1, yaw=0.6)
    wreath((X1 + 0.02, 0.4, 4.4), 0.6, 23, pitch=PI / 2, yaw=PI / 2)      # flat on the outer wall (no arm)
    sec('candles_wreaths')
    # ---- low ground mist: an uneven ring around the plinth, a pool inside the niche, a tongue on the landing
    mist_ring(3.9, 4.9, 0.04, 0.22, 'Mist', segs=15, seed=3, c=(0, 0.1, 0), wob=0.1)
    mist_ring(0.0, 2.0, P + 0.06, 0.18, 'MistD', segs=14, seed=4, c=(0, 0.6, 0), wob=0.1)
    mist_ring(0.0, 1.5, P + 0.05, 0.16, 'Mist', segs=12, seed=5, c=(0.3, -2.8, 0), wob=0.25)
    sec('mist')
    CAMS[1] = ((-10.5, -16.0, 5.4), (0.3, 0.3, 4.7), 34)
    CAMS[2] = ((15.5, 12.5, 9.0), (0, 0.4, 4.6), 30)
    CAMS[3] = ((-3.2, -11.5, 4.6), (0, 0.4, 4.3), 36)
    CAMS[4] = ((0.0, -12.0, 5.5), (0, 0.5, 5.0), 45)
    CAMS[5] = ((0, -26, 14), (0, 0.5, 4.5), 50)


# ================================================================ v2: the mist well
def stele(x, y, h, seed, yaw=0.0, lean=(0.0, 0.0)):
    """Tall weathered slab, tapering, with a blunt pointed top. Mossy foot."""
    rr = random.Random(seed)
    w, d = 1.35, 0.75
    bm = bmesh.new()
    levels = [(0.0, 1.0), (0.35 * h, 0.94), (0.7 * h, 0.82), (0.9 * h, 0.66)]
    rings = []
    for z, k in levels:
        rg = []
        for px, py in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            rg.append(bm.verts.new((px * w / 2 * k + rr.uniform(-0.06, 0.06) + lean[0] * z,
                                    py * d / 2 * k + rr.uniform(-0.05, 0.05) + lean[1] * z, z)))
        rings.append(rg)
    top = bm.verts.new((rr.uniform(-0.15, 0.15) + lean[0] * h, lean[1] * h, h))
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    for i in range(4):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 4], top))
    bm.faces.new(rings[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    with xf((x, y, 0), yaw):
        link(bm, 'StoneM')
        # carved horizontal bands (no glyphs)
        for z in (0.58 * h,):
            k = 0.88
            bb(-w / 2 * k - 0.03 + lean[0] * z, w / 2 * k + 0.03 + lean[0] * z, -d / 2 * k - 0.04 + lean[1] * z,
               d / 2 * k + 0.04 + lean[1] * z, z, z + 0.12, 'StoneD')
        bb(-w / 2 - 0.12, w / 2 + 0.12, -d / 2 - 0.12, d / 2 + 0.12, 0.0, 0.45, 'StoneDD', jit=0.06, seed=seed)
        moss(0.3, -d / 2, 0.5, 0.4, seed + 1, 'Moss', 0.5)
        moss(-0.2, d / 2, 1.3 * h / 9, 0.45, seed + 2, 'MossD', 0.5)
        moss(lean[0] * h * 0.93, lean[1] * h * 0.93, h * 0.9, 0.35, seed + 3, 'Moss', 0.6)
        # a wreath tied around the stone (lies on the taper, no hanging)
        z = 0.42 * h
        wreath((lean[0] * z, lean[1] * z, z), 0.78, seed + 4, pitch=0.12, n_fl=4, r_tube=0.12)


def build_v2():
    G = 0.3              # pavement top
    WY = -0.55           # well centre y
    # ---- worn round pavement on a low dark footing, front step
    lathe([(4.05, 0), (4.0, G - 0.1), (0, G - 0.1)], 'StoneDD', segs=14, jit=0.03, seed=1)
    rr = random.Random(11)
    for k in range(7):    # one ring of worn paving slabs
        for ri, (r0, r1, n) in enumerate(((2.6, 3.9, 7),)):
            if k >= n:
                continue
            a0 = 2 * PI * k / n + ri * 0.3
            a1 = 2 * PI * (k + 1) / n + ri * 0.3 - 0.05
            lathe([(r0 + 0.04, G - 0.1), (r1 - 0.04, G - 0.1), (r1 - 0.04, G), (r0 + 0.04, G)],
                  'StoneM' if rr.random() < 0.6 else 'StoneD', segs=2, c=(0, WY * 0.3, 0), a0=a0, a1=a1)
    bb(-1.8, 1.8, -4.6, -3.7, 0.0, 0.16, 'StoneD', bevel=0.05, jit=0.04, seed=3)
    sec('pavement')
    # ---- the well: thick round rim of fitted stones, blue light far down, mist rising and spilling
    ring(1.35, 2.05, G - 0.1, G + 0.95, 'StoneM', segs=12, c=(0, WY, 0), jit=0.02, seed=4)
    for k in range(6):    # coping stones (gaps sit over the solid ring, nothing shows through)
        a0 = 2 * PI * k / 6 + 0.03
        a1 = 2 * PI * (k + 1) / 6 - 0.03
        lathe([(1.28, G + 0.95), (2.15, G + 0.95), (2.12, G + 1.2), (1.32, G + 1.2)],
              'StoneL' if k % 3 else 'StoneM', segs=2, c=(0, WY, 0), a0=a0, a1=a1)
    cyl(1.36, 0.04, (0, WY, G - 0.08), 'Glow', segs=12, bottom=False)                     # light at the bottom
    mist_ring(0.0, 1.38, G + 0.55, 0.1, 'MistD', segs=12, seed=5, c=(0, WY, 0), wob=0.0)
    mist_ring(0.0, 1.32, G + 0.95, 0.12, 'Mist', segs=12, seed=6, c=(0, WY, 0), wob=0.03)
    for k, a in enumerate((-PI / 2 - 0.35, -0.25)):   # tongues of mist spilling over the rim
        x, y = math.cos(a), math.sin(a)
        with xf((x * 2.12, WY + y * 2.12, G), a - PI / 2):
            drape(0.9, 1.3, 1.25, 0.05, 0.0, 'Mist', folds=2, depth=0.08, th=0.1, cols=4, bulge=-0.25)
    moss(-1.2, WY - 1.75, G + 0.9, 0.4, 12, 'Moss', 0.4)
    moss(1.7, WY + 0.9, G + 1.15, 0.35, 13, 'MossD', 0.4)
    sec('well')
    # ---- the low curved wall behind (back half), with a coping, and the tall plinth in its middle
    # the wall ends die into the two steles (no loose wall ends beside them)
    ring(3.25, 3.95, G - 0.1, G + 1.7, 'StoneM', segs=8, a0=0.34, a1=PI - 0.37, jit=0.02, seed=7)
    ring(3.15, 4.05, G + 1.7, G + 2.0, 'StoneL', segs=8, a0=0.34, a1=PI - 0.37)
    ring(3.2, 4.0, G - 0.1, G + 0.45, 'StoneDD', segs=8, a0=0.34, a1=PI - 0.37)
    for k in range(3):
        a = 0.6 + k * (PI - 1.2) / 2
        moss(3.6 * math.cos(a), 3.6 * math.sin(a), G + 2.0, 0.38, 20 + k, 'Moss' if k % 2 else 'MossD', 0.4)
    PY = 2.25
    bb(-1.25, 1.25, PY - 0.95, PY + 1.25, G - 0.1, G + 0.35, 'StoneDD', bevel=0.05)
    bb(-1.0, 1.0, PY - 0.75, PY + 1.05, G + 0.35, G + 2.05, 'StoneM', bevel=0.06)
    bb(-1.15, 1.15, PY - 0.9, PY + 1.2, G + 2.05, G + 2.3, 'StoneL', bevel=0.05)
    for x in (-0.55, 0.55):          # two flush blocks on the plinth face
        bb(x - 0.38, x + 0.38, PY - 0.82, PY - 0.75, G + 0.65, G + 1.7, 'StoneD')
    bb(-1.15, 1.15, PY - 0.92, PY - 0.9, G + 2.05, G + 2.3, 'Soot')                          # stained coping edge
    sec('wall_plinth')
    # ---- the Guardian leans over the well and pours mist from an urn
    with xf((0, PY + 0.1, G + 2.3), 0.0, 1.0, 0.16):
        guardian('urn', H=5.9)
    # the stream of mist from the urn mouth to the well
    tube([(0.45, -0.2, 6.0), (0.62, -0.5, 5.4), (0.8, -0.72, 4.2), (0.86, -0.75, 2.6), (0.8, -0.65, G + 0.95)],
         [0.15, 0.2, 0.26, 0.34, 0.5], 'Mist', segs=5)
    sec('guardian')
    # ---- two tall steles frame the wall ends; ground mist, candles, wreaths
    stele(-3.25, 1.15, 9.4, 30, yaw=0.5, lean=(-0.012, 0.004))
    stele(3.3, 1.05, 8.6, 40, yaw=-0.55, lean=(0.016, -0.004))
    sec('steles')
    candle_group(-2.6, -2.2, G, 1, 4, 0.33)
    candle_group(2.7, -1.9, G, 2, 3, 0.3)
    candle_group(-1.0, PY - 0.55, G + 2.3, 3, 2, 0.2)
    candle_group(0.85, PY - 0.5, G + 2.3, 4, 2, 0.18)
    candle_group(3.6 * math.cos(2.45), 3.6 * math.sin(2.45), G + 2.0, 5, 2, 0.2)
    candle_group(-1.0, WY - 1.75, G + 1.2, 9, 2, 0.18)
    wreath((-1.6, -3.0, G + 0.12), 0.5, 51, pitch=0.1)
    wreath((0, PY - 0.75, G + 1.35), 0.5, 53, pitch=PI / 2)                               # flat on the plinth face
    sec('candles_wreaths')
    mist_ring(3.7, 4.8, 0.03, 0.2, 'Mist', segs=15, seed=8, c=(0, 0, 0), wob=0.1)
    mist_ring(0.0, 1.6, G + 0.02, 0.14, 'Mist', segs=14, seed=9, c=(-1.9, -2.6, 0), wob=0.25)
    mist_ring(0.0, 1.3, G + 0.02, 0.14, 'Mist', segs=14, seed=10, c=(2.1, -2.3, 0), wob=0.25)
    sec('mist')
    CAMS[1] = ((-10.0, -15.5, 5.6), (0.2, 0.2, 4.4), 34)
    CAMS[2] = ((15.5, 12.5, 9.0), (0, 0.4, 4.4), 30)
    CAMS[3] = ((-3.4, -12.5, 5.0), (0, 0.6, 5.0), 34)
    CAMS[4] = ((0.0, -12.0, 5.5), (0, 1.0, 5.6), 45)
    CAMS[5] = ((0, -26, 14), (0, 0.5, 4.5), 50)


# ================================================================ v3: the mist well, reworked after the critique
URN = {}


def guardian3(H=5.9):
    """v3 Guardian: cool grey stone, robe folds down to the plinth, the shroud is the robe's cloth (one tone lighter)
    covering the face and falling in 4 ragged tails onto the chest. Arms apart, never joined: the left one hangs in a
    wide sleeve that drops ~1.3 below the elbow, the right one holds a tipped urn at the side of the body."""
    s = H / 5.8
    with xf((0, 0, 0), 0.0, s):
        lathe([(1.22, 0.0), (1.16, 0.35), (0.98, 1.6), (0.8, 2.9), (0.66, 3.5), (0, 3.5)], 'Robe',
              segs=14, folds=7, famp=0.13, fz=3.4)
        ring(0.62, 0.72, 3.25, 3.45, 'Statue', segs=8)                                    # rope belt
        box((0.12, 0.1, 0.9), (-0.25, -0.7, 2.85), 'Statue', rot=(0.12, 0, -0.05))        # belt end
        tube([(0, 0.04, 3.4), (0, 0.06, 4.1), (0, 0.04, 4.7)], [(0.66, 0.44), (0.76, 0.46), (0.58, 0.4)], 'Robe',
             segs=8, side=(1, 0, 0))
        lathe([(0.35, 4.98), (0.86, 4.78), (1.0, 4.15), (0.92, 3.9), (0.8, 4.0), (0.35, 4.78)],
              'Robe', segs=8, a0=-PI / 2 + 0.62, a1=1.5 * PI - 0.62, folds=4, famp=0.06)   # open in front
        drape(1.7, 2.1, 4.5, 0.05, 0.55, 'Robe', folds=3, depth=-0.14, th=0.12, cols=5)   # back of the mantle
        hz = 5.25
        ellip((0, 0.1, hz + 0.02), (0.66, 0.72, 0.74), 'Robe', sub=1, rot=(0, 0, 0.3))      # deep hood
        tube([(0, 0.4, hz + 0.5), (0, 0.7, hz + 0.42), (0, 0.88, hz + 0.18)], [0.22, 0.13, 0.05], 'Robe', segs=5)
        rim = [(0.55 * math.cos(t), -0.4 - 0.08 * math.sin(t), hz - 0.2 + 0.7 * math.sin(t)) for t in
               [(-0.2 + (PI + 0.4) * i / 6) for i in range(7)]]
        tube(rim, [0.12, 0.13, 0.14, 0.15, 0.14, 0.13, 0.12], 'Robe', segs=4)
        # shroud: cloth over the face (no face), then 4 folds hanging below the chin onto the chest, ragged tails
        ellip((0, -0.36, hz - 0.12), (0.42, 0.3, 0.52), 'Shroud', sub=1, rot=(0, 0, 0.3), jitter=0.05, seed=3)
        with xf((0, -0.52, hz - 0.38), 0.0, 1.0, -0.12):
            drape(0.82, 1.12, 0.0, -0.75, 0.0, 'Shroud', folds=3, depth=0.11, th=0.08, cols=12, bulge=0.08, rag=0.3)
        # left arm (x -): hangs along the body, wide bell sleeve dropping ~1.3 below the elbow, open hand below
        tube([(-0.8, 0.0, 4.6), (-1.0, -0.04, 4.05), (-1.08, -0.08, 3.6), (-1.12, -0.1, 2.9), (-1.12, -0.12, 2.35)],
             [0.25, 0.27, 0.32, 0.42, 0.5], 'Robe', segs=7)
        ellip((-1.1, -0.14, 2.2), (0.17, 0.19, 0.2), 'Statue', sub=0)
        # right arm (x +): elbow out, forearm forward to the urn held at the hip; sleeve hangs from the elbow
        tube([(0.8, 0.0, 4.6), (1.02, -0.04, 4.05), (1.12, -0.12, 3.65)], [0.25, 0.27, 0.32], 'Robe', segs=7)
        tube([(1.1, -0.1, 3.75), (1.16, -0.22, 3.2), (1.2, -0.3, 2.45)], [0.33, 0.42, 0.48], 'Robe', segs=7)
        tube([(1.12, -0.25, 3.62), (1.2, -0.62, 3.55), (1.24, -0.86, 3.6)], [0.17, 0.15, 0.13], 'Statue', segs=5)
        ellip((1.26, -0.95, 3.62), (0.13, 0.17, 0.12), 'Statue', sub=0)
        with xf((1.45, -1.12, 3.45), 0.0, 1.0, 1.85):     # urn tipped forward and down, beside the body
            lathe([(0, -0.45), (0.2, -0.45), (0.36, -0.2), (0.38, 0.12), (0.2, 0.36), (0.22, 0.48),
                   (0.14, 0.48), (0, 0.4)], 'Bowl', segs=8)
            URN['mouth'] = XF[-1] @ Vector((0, 0, 0.5))


def menhir(x, y, h, seed, yaw=0.0, pitch=0.0, roll=0.0, sides=6):
    """Rough standing stone: irregular 6/7-sided section, slight taper and bulges, top cut at a slant with a worn
    chamfer. Dark foot, mid-grey body, paler weathered top; moss from the foot up to ~2 studs, lichen higher up."""
    rr = random.Random(seed)
    base = [(rr.uniform(0.78, 1.12), 2 * PI * i / sides + rr.uniform(-0.22, 0.22)) for i in range(sides)]
    RX, RY = 1.0, 0.86

    def pt(i, z, k):
        r, a = base[i]
        return (RX * r * k * math.cos(a), RY * r * k * math.sin(a), z)

    cut = (math.cos(rr.uniform(0, 2 * PI)), math.sin(rr.uniform(0, 2 * PI)))
    levels = [(0.0, 1.04), (0.9, 1.0), (2.0, 0.98), (0.5 * h, 0.9 + rr.uniform(-0.03, 0.03)), (0.8 * h, 0.86)]
    with xf((x, y, 0), yaw, 1.0, pitch, roll):
        bm = bmesh.new()
        rings = [[bm.verts.new(pt(i, z, k)) for i in range(sides)] for z, k in levels[:2]]
        for r0, r1 in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        link(bm, 'StoneD')
        bm = bmesh.new()
        rings = [[bm.verts.new(pt(i, z, k)) for i in range(sides)] for z, k in levels[1:]]
        top, cap = [], []
        for i in range(sides):    # slanted cut plane, a softer inner ring for the worn edge
            px, py, _ = pt(i, 0, 0.8)
            zt = h - 0.5 - 0.5 * (px * cut[0] + py * cut[1])
            top.append(bm.verts.new((px, py, zt)))
            px2, py2, _ = pt(i, 0, 0.55)
            cap.append(bm.verts.new((px2, py2, h - 0.18 - 0.5 * (px2 * cut[0] + py2 * cut[1]))))
        rings.append(top)
        for r0, r1 in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        top_co = [v.co.copy() for v in top]
        cap_co = [v.co.copy() for v in cap]
        link(bm, 'StoneM')
        bm = bmesh.new()
        t2 = [bm.verts.new(c) for c in top_co]
        c2 = [bm.verts.new(c) for c in cap_co]
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((t2[i], t2[j], c2[j], c2[i]))
        bm.faces.new(c2)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        link(bm, 'StoneL')
        # half-buried footing stones
        for k in range(2):
            a = rr.uniform(0, 2 * PI)
            box((rr.uniform(0.5, 0.8), rr.uniform(0.4, 0.6), 0.35), (0.85 * math.cos(a), 0.7 * math.sin(a), 0.16),
                'StoneDD', rot=(0, 0, a), jit=0.06, seed=seed + 20 + k)
        # moss from the foot up to ~2 studs (on the face mid-points), lichen spots higher
        for k in range(4):
            i = rr.randrange(sides)
            j = (i + 1) % sides
            z = (0.25, 0.7, 1.35, 1.95)[k]
            p0, p1 = Vector(pt(i, z, 1.0)), Vector(pt(j, z, 1.0))
            c = (p0 + p1) * 0.5
            moss(c.x, c.y, z, rr.uniform(0.3, 0.45) * (1.2 if z < 0.8 else 0.85), seed + 40 + k,
                 'Moss' if k % 2 else 'MossD', 0.55)
        for k in range(3):
            i = rr.randrange(sides)
            j = (i + 1) % sides
            z = rr.uniform(2.6, 0.75 * h)
            kk = 0.98 - 0.18 * (z - 2.0) / (0.8 * h - 2.0)
            p0, p1 = Vector(pt(i, z, kk)), Vector(pt(j, z, kk))
            c = (p0 + p1) * 0.5
            n = Vector((c.x, c.y, 0)).normalized()
            ellip((c.x, c.y, z), (0.26, 0.26, 0.2), 'Lichen', sub=0, jitter=0.25, seed=seed + 60 + k,
                  rot=(PI / 2, 0, math.atan2(n.y, n.x) + PI / 2))
        z = 0.42 * h
        kk = 0.98 - 0.18 * (z - 2.0) / (0.8 * h - 2.0)
        wreath((0, 0, z), 0.86 * kk / 0.9, seed + 4, pitch=0.1, n_fl=3, r_tube=0.12)


def build_v3():
    G = 0.3              # pavement top
    WY = -0.55           # well centre y
    lathe([(4.05, 0), (4.0, G - 0.1), (0, G - 0.1)], 'StoneDD', segs=14, jit=0.03, seed=1)
    rr = random.Random(11)
    for k in range(7):    # one ring of worn paving slabs, mixed cool greys
        a0 = 2 * PI * k / 7
        a1 = 2 * PI * (k + 1) / 7 - 0.05
        lathe([(2.64, G - 0.1), (3.86, G - 0.1), (3.86, G), (2.64, G)],
              ('StoneM', 'StoneD', 'StoneL')[rr.randrange(3)], segs=2, c=(0, WY * 0.3, 0), a0=a0, a1=a1)
    # front step and a flat landing for the monk (free 4 x 4 field)
    bb(-2.2, 2.2, -4.55, -3.7, 0.0, 0.18, 'StoneD', bevel=0.05, jit=0.03, seed=3)
    bb(-2.1, 0.05, -6.6, -4.6, 0.0, 0.12, 'StoneM', jit=0.03, seed=4)
    bb(0.12, 2.15, -6.5, -4.6, 0.0, 0.1, 'StoneD', jit=0.03, seed=5)
    sec('pavement')
    # ---- the well
    ring(1.35, 2.05, G - 0.1, G + 0.95, 'StoneM', segs=12, c=(0, WY, 0), jit=0.02, seed=4)
    for k in range(6):
        a0 = 2 * PI * k / 6 + 0.03
        a1 = 2 * PI * (k + 1) / 6 - 0.03
        lathe([(1.28, G + 0.95), (2.15, G + 0.95), (2.12, G + 1.2), (1.32, G + 1.2)],
              'StoneL' if k % 3 else 'StoneD', segs=2, c=(0, WY, 0), a0=a0, a1=a1)
    cyl(1.36, 0.04, (0, WY, G + 0.45), 'Glow', segs=12, bottom=False)                     # dim water mirror
    mist_ring(0.75, 1.38, G + 0.85, 0.1, 'Mist', segs=8, seed=6, c=(0, WY, 0), wob=0.05)  # mist on the rim
    for k, a in enumerate((-PI / 2 - 0.35,)):   # a tongue of mist spilling over the front rim
        x, y = math.cos(a), math.sin(a)
        with xf((x * 2.12, WY + y * 2.12, G), a - PI / 2):
            drape(0.9, 1.3, 1.25, 0.05, 0.0, 'Mist', folds=2, depth=0.08, th=0.1, cols=4, bulge=-0.25)
    moss(-1.2, WY - 1.75, G + 0.9, 0.4, 12, 'Moss', 0.4)
    moss(1.7, WY + 0.9, G + 1.15, 0.35, 13, 'MossD', 0.4)
    sec('well')
    # ---- low curved wall behind and the tall plinth
    ring(3.25, 3.95, G - 0.1, G + 1.7, 'StoneM', segs=8, a0=0.34, a1=PI - 0.37, jit=0.02, seed=7)
    ring(3.15, 4.05, G + 1.7, G + 2.0, 'StoneL', segs=8, a0=0.34, a1=PI - 0.37)
    ring(3.2, 4.0, G - 0.1, G + 0.45, 'StoneDD', segs=8, a0=0.34, a1=PI - 0.37)
    for k in range(3):
        a = 0.6 + k * (PI - 1.2) / 2
        moss(3.6 * math.cos(a), 3.6 * math.sin(a), G + 2.0, 0.38, 20 + k, 'Moss' if k % 2 else 'MossD', 0.4)
    PY = 2.25
    bb(-1.25, 1.25, PY - 0.95, PY + 1.25, G - 0.1, G + 0.35, 'StoneDD', bevel=0.05)
    bb(-1.0, 1.0, PY - 0.75, PY + 1.05, G + 0.35, G + 2.05, 'StoneM', bevel=0.06)
    bb(-1.15, 1.15, PY - 0.9, PY + 1.2, G + 2.05, G + 2.3, 'StoneL', bevel=0.05)
    for x in (-0.55, 0.55):
        bb(x - 0.38, x + 0.38, PY - 0.82, PY - 0.75, G + 0.65, G + 1.7, 'StoneD')
    bb(-1.15, 1.15, PY - 0.92, PY - 0.9, G + 2.05, G + 2.3, 'Soot')
    sec('wall_plinth')
    with xf((0, PY + 0.1, G + 2.3), 0.0, 1.0, 0.12):
        guardian3(H=5.9)
    m = URN['mouth']
    # stream of mist from the urn mouth bending down into the well (lands inside the rim)
    tx, ty = 0.75, WY + 0.55
    tube([(m.x, m.y, m.z), (m.x + 0.05, m.y - 0.25, m.z - 0.5), ((m.x + tx) / 2, (m.y + ty) / 2 - 0.1, (m.z + G) / 2),
          (tx, ty, G + 1.6), (tx, ty, G + 0.85)], [0.13, 0.18, 0.26, 0.32, 0.45], 'Mist', segs=5)
    sec('guardian')
    menhir(-3.3, 1.1, 9.0, 31, yaw=0.4, pitch=0.03, roll=-0.07, sides=6)
    menhir(3.35, 1.0, 7.5, 47, yaw=-0.6, pitch=-0.05, roll=0.055, sides=7)
    sec('menhirs')
    candle_group(-2.7, -2.1, G, 1, 3, 0.33)
    candle_group(2.75, -1.95, G, 2, 2, 0.3)          # front cluster: 2 candles
    candle_group(-1.0, PY - 0.55, G + 2.3, 3, 2, 0.2)
    candle_group(3.6 * math.cos(2.45), 3.6 * math.sin(2.45), G + 2.0, 5, 2, 0.2)
    candle_group(-1.0, WY - 1.75, G + 1.2, 9, 2, 0.18)
    wreath((-2.75, -3.0, G + 0.12), 0.45, 51, pitch=0.1, n_fl=3)
    wreath((0, PY - 0.75, G + 1.35), 0.5, 53, pitch=PI / 2)
    sec('candles_wreaths')
    # ground mist: pale ring d ~11 around the pavement, reaching ~1.5 onto the grass in front
    mist_ring(3.7, 5.5, 0.03, 0.22, 'Mist', segs=16, seed=8, c=(0, 0, 0), wob=0.06)
    mist_ring(0.0, 1.5, G + 0.02, 0.14, 'Mist', segs=8, seed=9, c=(-2.0, -2.5, 0), wob=0.25)
    mist_ring(0.0, 1.2, G + 0.02, 0.14, 'Mist', segs=8, seed=10, c=(2.2, -2.2, 0), wob=0.25)
    sec('mist')
    CAMS[1] = ((-10.0, -15.5, 5.6), (0.2, 0.2, 4.4), 34)
    CAMS[2] = ((15.5, 12.5, 9.0), (0, 0.4, 4.4), 30)
    CAMS[3] = ((-3.4, -12.5, 5.0), (0, 0.6, 5.0), 34)
    CAMS[4] = ((0.0, -10.0, 6.5), (0, 2.0, 6.6), 40)
    CAMS[5] = ((0, -26, 14), (0, 0.5, 4.5), 50)
    CAMS[6] = ((7.5, -6.5, 7.6), (0.4, 2.4, 7.0), 45)


# ================================================================ build, join, export
CAMS = {}
def build_test():   # statue study: both poses side by side (not exported as a version)
    with xf((-1.8, 0, 0)):
        guardian('bowl', H=5.6)
    with xf((1.8, 0, 0), 0.0, 1.0, 0.16):
        guardian('urn', H=5.9)
    for k in (1, 2, 3):
        CAMS[k] = ((0, -16, 3.5), (0, 0, 3.2), 45)
    CAMS[2] = ((-12, -8, 4.5), (0, 0, 3.2), 45)


{1: build_v1, 2: build_v2, 3: build_v3, 9: build_test}[VER]()
sec('end')

bpy.context.view_layer.update()
if os.environ.get("DBG2"):
    bx = [float(t) for t in os.environ["DBG2"].split(",")]
    for k, v in parts.items():
        for i, o in enumerate(v):
            for vv in o.data.vertices:
                c = o.matrix_world @ vv.co
                if bx[0] < c.x < bx[1] and bx[2] < c.y < bx[3] and bx[4] < c.z < bx[5]:
                    print("HIT", k, i, len(o.data.polygons), tuple(round(t, 2) for t in c))
                    break
if os.environ.get("DBG"):
    _all = sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), k, i) for k, v in parts.items() for i, o in enumerate(v)), reverse=True)
    print("TOP", _all[:40])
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
    print('%-30s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
for (a, ta), (b, tb) in zip(_SEC, _SEC[1:]):
    print('SECTION %-24s %6d' % (b, tb - ta))
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 2) for x in lo], [round(x, 2) for x in hi])

for o in bpy.data.objects:
    o.select_set(o in finals)
if not os.environ.get('NOGLB'):
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB',
                              use_selection=True, export_yup=True, export_apply=True, export_extras=True)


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
    """Backdrop only (not exported): cobbles, a street of half-timbered houses with warm windows, pines, peaks."""
    rr = random.Random(5)
    mat('RHouse', '#958F83', 'x', 0.95)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    mat('RRoof', '#6E3A2E', 'x', 0.9)
    mat('RRoofS', '#343B47', 'x', 0.9)
    mat('RCob', '#6E6B66', 'x', 0.95)
    mat('RGrass', '#557A45', 'x', 1.0)
    mat('RWood', '#3B2A1F', 'x', 0.9)
    mat('RWin', '#FFB35C', 'x', 0.5, 0.0, '#FFB35C', 4.0)
    bb(-400, 400, -400, 400, -0.3, -0.02, 'RCob')
    lathe([(0, -0.02), (14, -0.02), (13.6, 0.01), (0, 0.01)], 'RGrass', segs=20, jit=0.08, seed=3)
    for k in range(22):
        a = 2 * PI * k / 22 + rr.uniform(-0.05, 0.05)
        R = rr.uniform(46, 56) if math.sin(a) > -0.3 else rr.uniform(56, 64)
        x, y = R * math.cos(a), R * math.sin(a)
        w, d, hh = rr.uniform(9, 13), rr.uniform(8, 10), rr.uniform(11, 16)
        with xf((x, y, -0.05), a + PI / 2):
            bb(-w / 2, w / 2, -d / 2, d / 2, 0, 3.0, 'StoneM')
            bb(-w / 2, w / 2, -d / 2, d / 2, 3.0, hh, 'RHouse')
            for k2 in range(int(w // 3.2) + 1):
                xx = -w / 2 + k2 * w / (w // 3.2)
                bb(xx - 0.25, xx + 0.25, -d / 2 - 0.12, d / 2 + 0.12, 3.0, hh, 'RWood')
            bb(-w / 2 - 0.1, w / 2 + 0.1, -d / 2 - 0.12, d / 2 + 0.12, hh * 0.58, hh * 0.58 + 0.45, 'RWood')
            prism([(-d / 2 - 1.4, 0.0), (d / 2 + 1.4, 0.0), (0.0, d * 0.95)], w + 1.6, (0, 0, hh - 0.2),
                  'RRoof' if k % 3 else 'RRoofS', rot=(0, 0, PI / 2))
            for xx in (-w / 4, w / 4):
                for zz in (4.0, hh * 0.68):
                    if rr.random() < 0.6:
                        bb(xx - 0.75, xx + 0.75, -d / 2 - 0.2, -d / 2 + 0.05, zz, zz + 1.9, 'RWin')
                    if rr.random() < 0.6:
                        bb(xx - 0.75, xx + 0.75, d / 2 - 0.05, d / 2 + 0.2, zz, zz + 1.9, 'RWin')
    for i in range(40):
        a = rr.uniform(0, 2 * PI)
        R = rr.uniform(80, 200)
        x, y = R * math.cos(a), R * math.sin(a)
        hh = rr.uniform(16, 26)
        for k in range(3):
            cyl(hh * (0.22 - k * 0.05), hh * 0.38, (x, y, hh * (0.18 + k * 0.24)), 'RPine', segs=7, r2=0.0)

    def peak(x, y, r_, h, seed):
        for m_, f, zf in (('RMount', 1.0, 0.0), ('RSnow', 0.36, 0.64)):
            bm = bmesh.new()
            n_ = 11
            rg = [bm.verts.new((math.cos(2 * PI * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                math.sin(2 * PI * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2), 0.0))
                  for i in range(n_)]
            tip = bm.verts.new((0, 0, h * (1 - zf) + 1.0))
            for i in range(n_):
                bm.faces.new((rg[i], rg[(i + 1) % n_], tip))
            xform(bm, (x, y, h * zf - 10 + (1.5 if zf else 0.0)), (0, 0, 0))
            link(bm, m_)
    for k, (x, y, r_, h) in enumerate(((-420, 700, 260, 430), (-120, 820, 300, 560), (240, 760, 260, 480),
                                       (560, 640, 240, 380), (-720, 560, 230, 340), (820, 480, 220, 320),
                                       (-900, -100, 260, 380), (900, -200, 260, 400), (-600, -700, 260, 420),
                                       (300, -800, 300, 520))):
        peak(x, y, r_, h, 500 + k * 17)


def render(shot):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '28'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    world = bpy.data.worlds.new('w')
    sc.world = world
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_end = 3000
    world_gradient(world, '#1A2236', '#3A4A6A', float(os.environ.get('WORLD', '1.4')))
    if shot != 3 or os.environ.get('BACK', '1') == '1':
        render_extras()
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = float(os.environ.get('SUN', '0.9'))
    sun_d.color = (1.0, 170 / 255, 120 / 255) if VER != 3 else (1.0, 0.8, 0.66)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(70), 0, math.radians(float(os.environ.get('SUNZ', '-35'))))
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.7
    fill_d.color = (0.55, 0.62, 0.85)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(35), 0, math.radians(200))
    vol = bpy.data.materials.new('vmist')
    vol.use_nodes = True
    nt = vol.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    vs = nt.nodes.new('ShaderNodeVolumeScatter')
    vs.inputs['Density'].default_value = float(os.environ.get('VMIST', '0.0011'))
    vs.inputs['Color'].default_value = hexcol('#8294B9')
    nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    MATS['vmist'] = vol
    parts['vmist'] = []
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(2200, 2200, 1200), verts=bm.verts)
    link(bm, 'vmist')
    # glass in Roblox is translucent: show the mist materials as alpha-blended in the render
    for n in ('Mist', 'MistD'):
        MATS[n].surface_render_method = 'BLENDED' if hasattr(MATS[n], 'surface_render_method') else None
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.8'))
    MATS['Glow'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3.0   # ~Roblox bloom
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


if len(argv) >= 3 and argv[1] == 'render':
    for s in argv[2].split(','):
        render(int(s))
