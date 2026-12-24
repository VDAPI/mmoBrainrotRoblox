"""City view, step 4 (docs/MAPA-KODU.md "Przegląd miasta"): Cycles pictures of the city the game builds, from a player's
eyes or from above. Reads city.json (export.luau) and kit.blend (library.py).

    python3 tools/cityview/render.py [shot ...] [--list] [--out <dir>] [--samples 32] [--size 1600x900] [--quick]
    python3 tools/cityview/render.py --plan <x> <z> <width> [--plan ...] [--name <name>]      (from above, north up, by day)
    python3 tools/cityview/render.py --eye <x> <z> --look <x> <z> [--name <name>]    (one free picture)

shots.json: name -> { eye: [x, z], look: [x, z], up: studs of the camera over the ground (default 10.5), aim: studs over
the ground looked at (default 6), y / ly: absolute heights in place of the ground's }. The figure (5 studs, for scale)
stands 14 studs before the camera, as the player's own. The view is 70 degrees high, as Roblox's camera.

What is approximate: the materials (Roblox's textures as light noise), the light (dusk of style C, docs/wyglad/STYL.md),
the water, the fires; not drawn: the names on signs, grass tufts of DecorController, smoke, players' statues.
"""
import argparse
import json
import math
import os
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Roblox (x, y up, z) -> Blender (x, -z, y)
CI = C.inverted()
# Import 3D turns a GLB half round (its front, Blender -y, onto Roblox's -Z): a kit template's axes are Blender's
# (-x, z, y), which is what Util/TownModels.pos expects ("no half turn", Studio check 2026-12-16)
KI = CI @ Matrix.Rotation(math.pi, 4, 'Z')
NEAR = 350.0  # everything within this of the camera; farther only what is larger than BIG
FAR = 1000.0
BIG = 14.0
FIGURE = 14.0  # studs from the camera to the player's figure

ap = argparse.ArgumentParser()
ap.add_argument('shots', nargs='*')
ap.add_argument('--cache', default='/home/user/cache/kit')
ap.add_argument('--out', default='/mnt/project-files/zespol/miasto/przeglad')
ap.add_argument('--samples', type=int, default=32)
ap.add_argument('--size', default='1600x900')
ap.add_argument('--quick', action='store_true', help='640x360, 8 samples')
ap.add_argument('--list', action='store_true')
ap.add_argument('--plan', nargs=3, type=float, action='append', metavar=('X', 'Z', 'WIDTH'), help='may repeat')
ap.add_argument('--eye', nargs=2, type=float)
ap.add_argument('--look', nargs=2, type=float)
ap.add_argument('--up', type=float)
ap.add_argument('--name')
ap.add_argument('--day', action='store_true', help='plain daylight, no fog (always for --plan)')
ap.add_argument('--design', action='store_true',
                help='the kit slots as Data/Kit means them (its half turns and anchors for a template facing +Z), not as the game draws them')
ap.add_argument('--blend', help='also save the scene to this .blend')
A = ap.parse_args()
W, H = (640, 360) if A.quick else tuple(int(v) for v in A.size.split('x'))
SAMPLES = 8 if A.quick else A.samples
DAY = A.day or A.plan is not None
T0 = time.time()


def log(*a):
    print('[%.0fs]' % (time.time() - T0), *a, flush=True)


def lin(hexa):
    v = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]


SHOTS = json.load(open(os.path.join(HERE, 'shots.json')))
if A.list:
    for k, v in SHOTS.items():
        print(k, v)
    raise SystemExit
CITY = json.load(open(os.path.join(A.cache, 'city.json')))
SIZES = json.load(open(os.path.join(HERE, 'sizes.json')))
bpy.ops.wm.open_mainfile(filepath=os.path.join(A.cache, 'kit.blend'), load_ui=False)
scene = bpy.context.scene

# ---------------------------------------------------------------------------------------------------- materials
FOG = lin('#5B6A8C') if not DAY else lin('#B8C4D4')
FOG_K = 1 / 1500.0
EXPOSURE = 0.0 if DAY else 0.45
GLOW = 1.0 if DAY else 0.95  # Neon: its own colour in the picture, a little over it for the light it gives

# roughness, bump strength, noise scale (1 / studs), colour spread, metallic
KINDS = {
    'SmoothPlastic': (0.55, 0, 0, 0), 'Plastic': (0.6, 0, 0, 0), 'Metal': (0.35, 0.05, 2, 0.06, 0.8),
    'DiamondPlate': (0.4, 0.1, 3, 0.06, 0.7), 'CorrodedMetal': (0.7, 0.2, 1.5, 0.3, 0.3), 'Foil': (0.25, 0, 0, 0, 0.9),
    'Wood': (0.75, 0.15, 1.2, 0.14), 'WoodPlanks': (0.75, 0.2, 1.0, 0.16), 'Slate': (0.8, 0.35, 0.7, 0.16),
    'Rock': (0.9, 0.5, 0.35, 0.2), 'Basalt': (0.85, 0.4, 0.5, 0.2), 'Granite': (0.7, 0.2, 1.5, 0.14),
    'Marble': (0.3, 0.05, 0.4, 0.08), 'Limestone': (0.85, 0.25, 0.8, 0.12), 'Sandstone': (0.9, 0.25, 0.8, 0.12),
    'Brick': (0.85, 0.35, 1.0, 0.16), 'Cobblestone': (0.85, 0.45, 0.8, 0.2), 'Concrete': (0.85, 0.1, 0.8, 0.08),
    'Plaster': (0.9, 0.1, 0.7, 0.07), 'Pebble': (0.85, 0.4, 1.5, 0.2), 'Fabric': (0.95, 0.1, 3, 0.08),
    'Grass': (0.95, 0.4, 0.9, 0.3), 'LeafyGrass': (0.95, 0.4, 0.9, 0.3), 'Ground': (0.95, 0.4, 0.4, 0.22),
    'Mud': (0.8, 0.3, 0.3, 0.2), 'Sand': (0.95, 0.15, 1.0, 0.1), 'Snow': (0.8, 0.15, 0.4, 0.04), 'Ice': (0.15, 0, 0, 0),
    'Glass': (0.1, 0, 0, 0), 'Leather': (0.7, 0.1, 2, 0.1), 'RoofShingles': (0.85, 0.35, 0.9, 0.2),
    'ClayRoofTiles': (0.8, 0.35, 0.9, 0.18), 'Pavement': (0.85, 0.3, 0.6, 0.16), 'Asphalt': (0.9, 0.2, 1, 0.1),
}


def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k.replace('_', ' ')].default_value = v
    return n


def with_fog(nt, shader):
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if A.plan:
        nt.links.new(shader, out.inputs[0])
        return
    path, cam = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeCameraData')
    fog = nt.nodes.new('ShaderNodeEmission')
    fog.inputs[0].default_value = (*FOG, 1)
    mul = nt.nodes.new('ShaderNodeMath')  # -(distance - 40) * k
    mul.operation = 'MULTIPLY_ADD'
    mul.inputs[1].default_value, mul.inputs[2].default_value = -FOG_K, 40 * FOG_K
    lo = nt.nodes.new('ShaderNodeMath')
    lo.operation = 'MINIMUM'
    lo.inputs[1].default_value = 0
    exp = nt.nodes.new('ShaderNodeMath')
    exp.operation = 'EXPONENT'
    one = nt.nodes.new('ShaderNodeMath')
    one.operation = 'SUBTRACT'
    one.inputs[0].default_value = 1
    seen = nt.nodes.new('ShaderNodeMath')
    seen.operation = 'MULTIPLY'
    mix = nt.nodes.new('ShaderNodeMixShader')
    link = nt.links.new
    link(cam.outputs['View Distance'], mul.inputs[0])
    link(mul.outputs[0], lo.inputs[0])
    link(lo.outputs[0], exp.inputs[0])
    link(exp.outputs[0], one.inputs[1])
    link(one.outputs[0], seen.inputs[0])
    link(path.outputs['Is Camera Ray'], seen.inputs[1])
    link(seen.outputs[0], mix.inputs[0])
    link(shader, mix.inputs[1])
    link(fog.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs[0])


def new_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m


MATS = {}


def material(color, kind, t=0.0, sheet=False, flat=False):
    """`sheet`: a mesh of the kit, drawn one-sided as Roblox draws it (a face seen from behind is not there); a shadow
    from nearer than half a stud does not count (a sheet turned over just above a floor would black it out). `flat`:
    casts no shadow at all."""
    key = (color, kind, round(t, 2), sheet, flat)
    if key in MATS:
        return MATS[key]
    m = new_material('%s %s' % (color, kind))
    nt = m.node_tree
    link = nt.links.new
    rgb = lin(color)
    if kind == 'Neon':
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs[0].default_value = (*rgb, 1)
        em.inputs[1].default_value = GLOW
        shader = em.outputs[0]
    else:
        rough, bump, scale, spread, *metal = KINDS.get(kind, (0.7, 0, 0, 0))
        p = nt.nodes.new('ShaderNodeBsdfPrincipled')
        p.inputs['Base Color'].default_value = (*rgb, 1)
        p.inputs['Roughness'].default_value = rough
        p.inputs['Specular IOR Level'].default_value = 0.3
        p.inputs['Metallic'].default_value = metal[0] if metal else 0
        if scale:
            pos = nt.nodes.new('ShaderNodeNewGeometry')
            noise = nt.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value = scale
            noise.inputs['Detail'].default_value = 3
            link(pos.outputs['Position'], noise.inputs['Vector'])
            ramp = nt.nodes.new('ShaderNodeMapRange')
            ramp.inputs['From Min'].default_value, ramp.inputs['From Max'].default_value = 0.3, 0.7
            ramp.inputs['To Min'].default_value, ramp.inputs['To Max'].default_value = 1 - spread, 1 + spread
            link(noise.outputs[0], ramp.inputs[0])
            mul = nt.nodes.new('ShaderNodeVectorMath')
            mul.operation = 'SCALE'
            mul.inputs[0].default_value = rgb
            link(ramp.outputs[0], mul.inputs['Scale'])
            link(mul.outputs[0], p.inputs['Base Color'])
            if bump:
                b = nt.nodes.new('ShaderNodeBump')
                b.inputs['Strength'].default_value = bump
                b.inputs['Distance'].default_value = 0.25
                link(noise.outputs[0], b.inputs['Height'])
                link(b.outputs[0], p.inputs['Normal'])
        shader = p.outputs[0]
    if t > 0.01 or sheet:
        clear = nt.nodes.new('ShaderNodeBsdfTransparent')
        mix = nt.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = t
        if sheet:
            geo = nt.nodes.new('ShaderNodeNewGeometry')
            hi = nt.nodes.new('ShaderNodeMath')
            hi.operation = 'MAXIMUM'
            hi.inputs[1].default_value = t
            link(geo.outputs['Backfacing'], hi.inputs[0])
            path = nt.nodes.new('ShaderNodeLightPath')
            near = nt.nodes.new('ShaderNodeMath')
            near.operation = 'LESS_THAN'
            near.inputs[1].default_value = 1e6 if flat else 0.5
            link(path.outputs['Ray Length'], near.inputs[0])
            free = nt.nodes.new('ShaderNodeMath')
            free.operation = 'MULTIPLY'
            link(near.outputs[0], free.inputs[0])
            link(path.outputs['Is Shadow Ray'], free.inputs[1])
            top = nt.nodes.new('ShaderNodeMath')
            top.operation = 'MAXIMUM'
            link(free.outputs[0], top.inputs[0])
            link(hi.outputs[0], top.inputs[1])
            link(top.outputs[0], mix.inputs[0])
        link(shader, mix.inputs[1])
        link(clear.outputs[0], mix.inputs[2])
        shader = mix.outputs[0]
    with_fog(nt, shader)
    MATS[key] = m
    return m


# ------------------------------------------------------------------------------------------------ kit meshes
LOOKS = CITY['looks']
need = {row['model'] for row in LOOKS}
KIT = {m.name: m for m in bpy.data.meshes if m.name in need}
log('kit', len(KIT), 'of', len(need), 'missing', sorted(need - set(KIT)))


def own(mat):
    """The colour a part has in its GLB file (Import 3D keeps it where the data paints none)."""
    return '#%02X%02X%02X' % tuple(
        round(255 * (c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)) for c in mat.diffuse_color[:3])


def drop_faces(me, slots):
    """Removes the faces of the material slots `slots` from the mesh."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in slots], context='FACES')
    bm.to_mesh(me)
    bm.free()


def mesh_of(row, keep=None):
    """The mesh of a look (city.json): Util/KitAssets.paintNamed's colours, the hidden parts gone; `keep` = one part."""
    me = KIT[row['model']].copy()
    me.name = row['model'] + '.look'
    colors, words = row.get('colors') or {}, row.get('words') or {}
    hide, only, clear = row.get('hide') or [], row.get('only'), row.get('transparent') or {}
    paint = row.get('paint')
    flat = set(row.get('flat') or [])
    gone = set()
    for i, slot in enumerate(list(me.materials)):
        name = slot.name.split('|')[1].split('.')[0]
        base, _, kind = name.rpartition('__')
        base = base or name
        word = base.split('_')[-1]
        color = words.get(word) or colors.get(base) or own(slot)
        if kind == 'Neon' and row.get('lamp'):
            color = row['lamp']
        if paint:
            color, kind = paint['color'], paint['material']
        if any(base.startswith(h) for h in hide) or (only and not name.startswith(only)) or (keep and name != keep):
            gone.add(i)
        if not keep and not colors.get(base) and not words.get(word) and not any(base.startswith(h) for h in hide):
            NOCOLOR.add((row['model'], base))
        me.materials[i] = material(color, kind or 'Plastic', clear.get(base, 0), True, name in flat)
    if gone:
        drop_faces(me, gone)
    return me


NOCOLOR = set()
MESHES = {}
items = []  # (object, x, z, radius)
cityc = bpy.data.collections.new('city')
scene.collection.children.link(cityc)


def r_matrix(cf):
    x, y, z, r00, r01, r02, r10, r11, r12, r20, r21, r22 = cf
    return Matrix(((r00, r01, r02, x), (r10, r11, r12, y), (r20, r21, r22, z), (0, 0, 0, 1)))


def along(axis, factor):
    a = Vector(axis)
    m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3):
            m[i][j] += (factor - 1) * a[i] * a[j]
    return m


def add(ob, x, z, radius):
    cityc.objects.link(ob)
    items.append((ob, x, z, radius))


for i, it in enumerate(CITY['models']):
    look = LOOKS[it['look'] - 1]
    if look['model'] not in KIT:
        continue
    if it['look'] not in MESHES:
        MESHES[it['look']] = mesh_of(look)
    me = MESHES[it['look']]
    base = r_matrix(it['cf'])
    pos = base.translation.copy()
    warp = Matrix.Identity(4)
    if it.get('stretch'):
        warp = along(it['axis'], it['stretch'])
    if it.get('grow'):
        g = it['grow']
        warp = along(g['across'], g['wide']) @ along(g['up'], g['high']) @ warp
    m = Matrix.Translation(pos) @ warp @ Matrix.Translation(-pos) @ base @ Matrix.Scale(it['scale'], 4)
    ob = bpy.data.objects.new('%d | %s | %s' % (i, it['build'], look['model']), me)
    ob.matrix_world = C @ m @ (CI if A.design and it.get('key') else KI)
    size = SIZES[look['model']]['size']
    add(ob, pos.x, pos.z, 1e6 if it['build'] == 'Horizon' else max(size) * it['scale'] * max(1, it.get('stretch') or 1) / 2)
    if it.get('skirt'):
        # Util/KitAssets.addSkirt: the model's plinth copied downward, or a stone block under it
        ax = base.to_3x3().inverted() @ Vector(it['axis']) if it.get('axis') else Vector((0, 0, 0))
        f = [1 + ((it.get('stretch') or 1) - 1) * abs(ax[k]) for k in range(3)]
        rows = []
        for name, x0, y0, z0, x1, y1, z1 in SIZES[look['model']]['parts']:
            s = it['scale']
            rows.append((name, x0 * s * f[0], z0 * s, y0 * s * f[2], x1 * s * f[0], z1 * s, y1 * s * f[2]))
        top = max(r[5] for r in rows)
        ground = [r for r in rows if r[2] < 0.25]
        if ground:
            lx, hx = min(r[1] for r in ground), max(r[4] for r in ground)
            lz, hz = min(r[3] for r in ground), max(r[6] for r in ground)
            band = [r for r in ground if r[4] - r[1] >= (hx - lx) * 0.85 and r[6] - r[3] >= (hz - lz) * 0.85
                    and r[5] - r[2] <= top / 3]
            if band:
                b = min(band, key=lambda r: r[5] - r[2])
                key = (it['look'], b[0])
                if key not in MESHES:
                    MESHES[key] = mesh_of(look, b[0])
                step = max(0.2, b[5] - b[2] - 0.02)
                for k in range(1, min(math.ceil(it['skirt'] / step), 12) + 1):
                    sk = bpy.data.objects.new('Skirt', MESHES[key])
                    sk.matrix_world = Matrix.Translation((0, 0, -k * step)) @ ob.matrix_world
                    add(sk, pos.x, pos.z, 10)
            else:
                row = {'s': None, 'c': CITY['skirt']['color'], 'm': CITY['skirt']['material'], 'build': it['build'],
                       'size': [hx - lx - 0.1, it['skirt'] + 0.1, hz - lz - 0.1]}
                mid = base @ Matrix.Translation((-(lx + hx) / 2, 0.05 - it['skirt'] / 2, (lz + hz) / 2))
                row['cf'] = [*mid.translation, *[mid[a][b] for a in range(3) for b in range(3)]]
                CITY['pieces'].append(row)
log('models', len(items), 'objects', len(MESHES), 'meshes; parts without a colour:', sorted(NOCOLOR)[:20])


# ---------------------------------------------------------------------------------------------------- pieces
def unit_shapes():
    out = {None: ([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)],
                  [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])}
    # WedgePart: high at +Z; CornerWedgePart: high at the edge (+X, -Z)
    out['wedge'] = ([(-.5, -.5, -.5), (.5, -.5, -.5), (.5, -.5, .5), (-.5, -.5, .5), (-.5, .5, .5), (.5, .5, .5)],
                    [(0, 1, 2, 3), (3, 2, 5, 4), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)])
    out['corner'] = ([(-.5, -.5, -.5), (.5, -.5, -.5), (.5, -.5, .5), (-.5, -.5, .5), (.5, .5, -.5)],
                     [(0, 1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)])
    n = 20
    v, f = [], []
    for s in (-.5, .5):  # a cylinder along X
        v += [(s, .5 * math.cos(2 * math.pi * i / n), .5 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    out['cyl'] = (v, f)
    v, f, rings, segs = [(0, .5, 0)], [], 7, 14
    for r in range(1, rings):
        a = math.pi * r / rings
        v += [(.5 * math.sin(a) * math.cos(2 * math.pi * k / segs), .5 * math.cos(a),
               .5 * math.sin(a) * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
    v.append((0, -.5, 0))
    for k in range(segs):
        f.append((0, 1 + (k + 1) % segs, 1 + k))
        for r in range(rings - 2):
            a, b = 1 + r * segs, 1 + (r + 1) * segs
            f.append((a + k, a + (k + 1) % segs, b + (k + 1) % segs, b + k))
        a = 1 + (rings - 2) * segs
        f.append((a + k, a + (k + 1) % segs, len(v) - 1))
    out['ball'] = (v, f)
    n = 7  # a flame
    out['flame'] = ([(.5 * math.cos(2 * math.pi * i / n), -.5, .5 * math.sin(2 * math.pi * i / n)) for i in range(n)]
                    + [(0, 1, 0)], [(i, n, (i + 1) % n) for i in range(n)])
    return {k: (np.array(v, dtype=np.float32), f) for k, (v, f) in out.items()}


SHAPES = unit_shapes()
BOXES = {}


def shape_mesh(shape, color, kind, t):
    key = (shape, color, kind, round(t, 2))
    if key not in BOXES:
        v, f = SHAPES[shape]
        me = bpy.data.meshes.new('piece')
        me.from_pydata([(p[0], -p[2], p[1]) for p in v.tolist()], [], f)
        if shape in ('cyl', 'ball'):
            me.polygons.foreach_set('use_smooth', [len(q) == 4 or shape == 'ball' for q in f])
        me.materials.append(material(color, kind, t))
        BOXES[key] = me
    return BOXES[key]


def add_piece(row):
    m = r_matrix(row['cf'])
    s = row['size']
    if row.get('fire'):
        me = shape_mesh('flame', '#FF9A3C', 'Neon', 0)
        s = [min(1.6, max(0.6, s[0])), min(1.8, max(0.8, s[1])), min(1.6, max(0.6, s[2]))]
    else:
        me = shape_mesh(row.get('s'), row['c'], row['m'], row.get('t') or 0)
    ob = bpy.data.objects.new('%d | %s | %s' % (len(items), row.get('build'), row.get('fx') or row.get('s') or 'piece'), me)
    ob.matrix_world = C @ m @ Matrix.Diagonal((*s, 1)) @ CI
    add(ob, row['cf'][0], row['cf'][2], 1e6 if row.get('build') == 'Horizon' else max(s) / 2)


for row in CITY['pieces']:
    add_piece(row)
log('pieces', len(CITY['pieces']))

# --------------------------------------------------------------------------------------------------- terrain
TER = CITY['terrain']
N, STEP, FROM = TER['n'], TER['step'], TER['from']
HGT = np.array(TER['h'], dtype=np.float32).reshape(N, N) / 100
MAT = np.array(TER['m'], dtype=np.int32).reshape(N, N)


def height(x, z):
    fx, fz = (x - FROM) / STEP, (z - FROM) / STEP
    i, k = min(max(int(math.floor(fx)), 0), N - 2), min(max(int(math.floor(fz)), 0), N - 2)
    tx, tz = min(max(fx - i, 0), 1), min(max(fz - k, 0), 1)
    a = HGT[i, k] * (1 - tx) + HGT[i + 1, k] * tx
    b = HGT[i, k + 1] * (1 - tx) + HGT[i + 1, k + 1] * tx
    return float(a * (1 - tz) + b * tz)


def grid_mesh(name, x0, step, n, h, colors, extra, skip=None):
    xs = x0 + step * np.arange(n)
    co = np.empty((n, n, 3), dtype=np.float32)
    co[..., 0], co[..., 1], co[..., 2] = xs[:, None], -xs[None, :], h
    idx = np.arange(n * n).reshape(n, n)
    quads = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    if skip is not None:
        quads = quads[~skip.reshape(-1)]
    me = bpy.data.meshes.new(name)
    me.vertices.add(n * n)
    me.vertices.foreach_set('co', co.ravel())
    me.loops.add(len(quads) * 4)
    me.loops.foreach_set('vertex_index', quads.ravel().astype(np.int32))
    me.polygons.add(len(quads))
    me.polygons.foreach_set('loop_start', np.arange(0, len(quads) * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(quads), dtype=bool))
    if colors is not None:
        att = me.attributes.new('ground', 'FLOAT_COLOR', 'POINT')
        att.data.foreach_set('color', np.concatenate([colors, np.ones((*colors.shape[:-1], 1))], -1).astype(np.float32).ravel())
        for key, values in extra.items():
            a = me.attributes.new(key, 'FLOAT', 'POINT')
            a.data.foreach_set('value', values.astype(np.float32).ravel())
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def ground_material():
    m = new_material('ground')
    nt = m.node_tree
    link = nt.links.new
    col, paved = nt.nodes.new('ShaderNodeAttribute'), nt.nodes.new('ShaderNodeAttribute')
    col.attribute_name, paved.attribute_name = 'ground', 'paved'
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    noise, cells = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeTexVoronoi')
    noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = 0.5, 5
    cells.feature = 'DISTANCE_TO_EDGE'
    cells.inputs['Scale'].default_value = 1.1
    link(geo.outputs['Position'], noise.inputs['Vector'])
    link(geo.outputs['Position'], cells.inputs['Vector'])
    a = nt.nodes.new('ShaderNodeMapRange')
    a.inputs['From Min'].default_value, a.inputs['From Max'].default_value = 0.3, 0.7
    a.inputs['To Min'].default_value, a.inputs['To Max'].default_value = 0.75, 1.25
    link(noise.outputs[0], a.inputs[0])
    seam = nt.nodes.new('ShaderNodeMapRange')
    seam.inputs['From Max'].default_value = 0.09
    seam.inputs['To Min'].default_value = 0.68
    link(cells.outputs[0], seam.inputs[0])
    stone = nt.nodes.new('ShaderNodeMix')
    stone.inputs[2].default_value = 1
    link(paved.outputs['Fac'], stone.inputs[0])
    link(seam.outputs[0], stone.inputs[3])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    link(a.outputs[0], mul.inputs[0])
    link(stone.outputs[0], mul.inputs[1])
    rgb = nt.nodes.new('ShaderNodeVectorMath')
    rgb.operation = 'SCALE'
    link(col.outputs['Color'], rgb.inputs[0])
    link(mul.outputs[0], rgb.inputs['Scale'])
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = 0.5, 0.3
    link(mul.outputs[0], b.inputs['Height'])
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Roughness'].default_value = 0.9
    p.inputs['Specular IOR Level'].default_value = 0.25
    link(rgb.outputs[0], p.inputs['Base Color'])
    link(b.outputs[0], p.inputs['Normal'])
    with_fog(nt, p.outputs[0])
    return m


names = TER['names']
palette = np.array([lin(TER['colors'].get(n, '#7A6A4E')) for n in names], dtype=np.float32)
stone = np.array([1.0 if n in ('Cobblestone', 'Pavement', 'Limestone') else 0.0 for n in names])
ground = grid_mesh('terrain', FROM, STEP, N, HGT, palette[MAT], {'paved': stone[MAT]})
GROUND = ground_material()
ground.data.materials.append(GROUND)
F = TER['far']
fh = np.array(F['h'], dtype=np.float32).reshape(F['n'], F['n']) / 100
edge = -FROM + 2
fx = F['from'] + F['step'] * np.arange(F['n'] - 1)
inside = (fx >= -edge - 1) & (fx + F['step'] <= edge + 1)
far = grid_mesh('far', F['from'], F['step'], F['n'], fh - 0.6,
                np.tile(np.array(lin(TER['colors']['LeafyGrass']), dtype=np.float32), (F['n'], F['n'], 1)),
                {'paved': np.zeros((F['n'], F['n']))}, inside[:, None] & inside[None, :])
far.data.materials.append(GROUND)

# the water: every cell with a corner under the level
wet = HGT < TER['water']
cell = wet[:-1, :-1] | wet[1:, :-1] | wet[:-1, 1:] | wet[1:, 1:]
sea = grid_mesh('water', FROM, STEP, N, np.full((N, N), TER['water'], dtype=np.float32), None, None, ~cell)
wm = new_material('water')
p = wm.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
p.inputs['Base Color'].default_value = (*lin('#17585F'), 1)
p.inputs['Roughness'].default_value = 0.12
wn, wb = wm.node_tree.nodes.new('ShaderNodeTexNoise'), wm.node_tree.nodes.new('ShaderNodeBump')
wg = wm.node_tree.nodes.new('ShaderNodeNewGeometry')
wn.inputs['Scale'].default_value = 0.25
wb.inputs['Strength'].default_value, wb.inputs['Distance'].default_value = 0.25, 0.4
wm.node_tree.links.new(wg.outputs['Position'], wn.inputs['Vector'])
wm.node_tree.links.new(wn.outputs[0], wb.inputs['Height'])
wm.node_tree.links.new(wb.outputs[0], p.inputs['Normal'])
clear, wmix = wm.node_tree.nodes.new('ShaderNodeBsdfTransparent'), wm.node_tree.nodes.new('ShaderNodeMixShader')
wmix.inputs[0].default_value = 0.2
wm.node_tree.links.new(p.outputs[0], wmix.inputs[1])
wm.node_tree.links.new(clear.outputs[0], wmix.inputs[2])
with_fog(wm.node_tree, wmix.outputs[0])
sea.data.materials.append(wm)
log('terrain', N, names)


# --------------------------------------------------------------------------------------------------- figures
def figure(name, body, accent, skin='#D9A77E'):
    """A 5-stud R15-like figure, feet at the origin, facing the frame's -Z (Blender +y)."""
    rows = [((-0.5, 0, 1.0), (0.85, 0.85, 2.0), '#3A322A'), ((0.5, 0, 1.0), (0.85, 0.85, 2.0), '#3A322A'),
            ((0, 0, 2.9), (1.95, 0.95, 1.9), body), ((-1.4, 0, 2.95), (0.75, 0.8, 1.9), accent),
            ((1.4, 0, 2.95), (0.75, 0.8, 1.9), accent), ((0, 0, 4.4), (1.15, 1.1, 1.15), skin),
            ((0, -0.08, 4.8), (1.25, 1.2, 0.45), '#33241A'), ((0, 0, 2.05), (2.0, 1.0, 0.25), '#2A2018')]
    verts, faces, mats = [], [], []
    v, f = SHAPES[None]
    me = bpy.data.meshes.new(name)
    slots = {}
    for c, s, color in rows:
        n = len(verts)
        verts += [(c[0] + q[0] * s[0], c[1] - q[2] * s[1], c[2] + q[1] * s[2]) for q in v.tolist()]
        faces += [tuple(n + i for i in q) for q in f]
        if color not in slots:
            slots[color] = len(slots)
            me.materials.append(material(color, 'SmoothPlastic'))
        mats += [slots[color]] * len(f)
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set('material_index', mats)
    return bpy.data.objects.new(name, me)


for npc in CITY['npcs']:
    ob = figure('npc ' + npc['id'], npc['body'], npc['accent'])
    x, y, z = npc['p']
    ob.matrix_world = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(npc['facing']), 4, 'Z')
    add(ob, x, z, 6)
PLAYER = figure('player', '#2F4652', '#8E8C88')
scene.collection.objects.link(PLAYER)

# ----------------------------------------------------------------------------------------------------- light
LAMPS = []
if not DAY:
    made = {}
    for l in CITY['lights']:
        r, b = l['range'], l['brightness']
        key = (l['color'], round(r), round(b, 1))
        if key not in made:
            d = bpy.data.lights.new('lamp', 'POINT')
            d.color = lin(l['color'])
            d.energy = 2.6 * b * r * r / 16
            d.shadow_soft_size = 0.5
            made[key] = d
        ob = bpy.data.objects.new('light %s' % l.get('build'), made[key])
        x, y, z = l['p']
        ob.location = (x, -z, y)
        scene.collection.objects.link(ob)
        LAMPS.append((ob, x, y, z))


def world_light():
    w = bpy.data.worlds.new('w')
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    link = nt.links.new
    out, bg = nt.nodes.new('ShaderNodeOutputWorld'), nt.nodes.new('ShaderNodeBackground')
    tc, sep = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    link(tc.outputs['Generated'], sep.inputs[0])
    link(sep.outputs[2], ramp.inputs[0])
    e = ramp.color_ramp.elements
    if DAY:
        e[0].color, e[1].color = (*lin('#C8D2DE'), 1), (*lin('#8FB0DC'), 1)
    else:
        # a dusk sky (Data/MapLooks paints it; style C): the fog's blue at the horizon, warm in the west, deep blue up
        e[0].position, e[0].color = 0.0, (*FOG, 1)
        e[1].position, e[1].color = 0.6, (*lin('#26304C'), 1)
        mid = e.new(0.16)
        mid.color = (*lin('#55658C'), 1)
    link(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.9 if DAY else 1.0
    if DAY:
        link(bg.outputs[0], out.inputs[0])
    else:
        # the sky lights the ground more than it shows (Roblox's OutdoorAmbient fills the shade evenly)
        fill = nt.nodes.new('ShaderNodeBackground')
        fill.inputs[0].default_value = (*lin('#8A9AC4'), 1)
        fill.inputs[1].default_value = 0.8
        path, mix = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeMixShader')
        link(path.outputs['Is Camera Ray'], mix.inputs[0])
        link(fill.outputs[0], mix.inputs[1])
        link(bg.outputs[0], mix.inputs[2])
        link(mix.outputs[0], out.inputs[0])
    sun = bpy.data.lights.new('sun', 'SUN')
    ob = bpy.data.objects.new('sun', sun)
    scene.collection.objects.link(ob)
    if DAY:
        sun.energy, sun.angle, sun.color = 3.0, 0.03, lin('#FFF4E4')
        ob.rotation_euler = (math.radians(40), 0, math.radians(35))
    else:
        # low in the south-west, the colour of MapLooks.sunByHour
        sun.energy, sun.angle, sun.color = 2.4, 0.03, lin(CITY['light']['sun'])
        d = Vector((-0.86, -0.42, 0.36))  # where the sun stands
        ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()


world_light()

cam_data = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.clip_start, cam_data.clip_end = 0.5, 4000
r = scene.render
r.engine = 'CYCLES'
r.threads_mode = 'FIXED'
r.threads = os.cpu_count() or 4
r.resolution_x, r.resolution_y = W, H
r.image_settings.file_format = 'JPEG'
r.image_settings.quality = 88
cy = scene.cycles
cy.device = 'CPU'
cy.samples = SAMPLES
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.03
cy.use_denoising = True
cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 4, 2, 2, 2
cy.transparent_max_bounces = 12
cy.sample_clamp_indirect = 4
cy.caustics_reflective = cy.caustics_refractive = False
scene.view_settings.view_transform = 'Standard'
scene.view_settings.exposure = EXPOSURE


def show(x, z, near=NEAR, far=FAR):
    n = 0
    for ob, ox, oz, rad in items:
        d = math.hypot(ox - x, oz - z) - rad
        on = d < near or (d < far and rad * 2 >= BIG)
        ob.hide_render = ob.hide_viewport = not on
        n += on
    for ob, ox, oy, oz in LAMPS:
        ob.hide_render = math.hypot(ox - x, oz - z) > 170
    return n


def shoot(name, shot):
    ex, ez = shot['eye']
    lx, lz = shot['look']
    gy = shot.get('y', height(ex, ez))
    eye = Vector((ex, gy + shot.get('up', 10.5), ez))
    aim = Vector((lx, shot.get('ly', height(lx, lz)) + shot.get('aim', 6), lz))
    flat = Vector((lx - ex, 0, lz - ez)).normalized()
    px, pz = ex + flat.x * FIGURE, ez + flat.z * FIGURE
    n = show(ex, ez)
    bpy.context.view_layer.update()
    # the figure on what lies under it (a bridge, a stair), and what stands between it and the camera
    deps = bpy.context.evaluated_depsgraph_get()
    PLAYER.hide_viewport = PLAYER.hide_render = True
    bpy.context.view_layer.update()
    hit, at, *_ = scene.ray_cast(deps, Vector((px, -pz, eye.y - 1)), Vector((0, 0, -1)))
    py = at.z if hit else height(px, pz)
    head = Vector((px, -pz, py + 4.5))
    e = C.to_3x3() @ eye
    way = e - head
    hit, _, _, _, ob, _ = scene.ray_cast(deps, head, way.normalized(), distance=way.length)
    if hit and ob:
        log(name, 'the camera looks through', ob.name)
    PLAYER.hide_viewport = PLAYER.hide_render = False
    PLAYER.matrix_world = Matrix.Translation((px, -pz, py)) @ Matrix.Rotation(math.atan2(-flat.x, -flat.z), 4, 'Z')
    cam_data.type = 'PERSP'
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.angle = math.radians(70)
    cam.location = e
    cam.rotation_euler = ((C.to_3x3() @ aim) - e).to_track_quat('-Z', 'Y').to_euler()
    render(name, n)


def render(name, n):
    os.makedirs(A.out, exist_ok=True)
    r.filepath = os.path.join(A.out, name + '.jpg')
    t = time.time()
    if A.blend:
        bpy.ops.wm.save_as_mainfile(filepath=A.blend)
    bpy.ops.render.render(write_still=True)
    log('%s: %d objects, %.0f s -> %s' % (name, n, time.time() - t, r.filepath))


if A.plan:
    PLAYER.hide_render = True
    cam_data.type = 'ORTHO'
    cam_data.sensor_fit = 'HORIZONTAL'
    cam.rotation_euler = (0, 0, 0)
    for x, z, width in A.plan:
        n = show(x, z, width * 1.1, width * 1.1)
        cam_data.ortho_scale = width
        cam.location = (x, -z, 400)
        render('plan_%d_%d' % (x, z) if len(A.plan) > 1 or not A.name else A.name, n)
elif A.eye:
    shot = {'eye': A.eye, 'look': A.look}
    if A.up:
        shot['up'] = A.up
    shoot(A.name or 'kadr', shot)
else:
    for name in A.shots or SHOTS:
        shoot(name, SHOTS[name])
