"""Blender preview of the inside of a cave as the player sees it (export: tools/maps/caveview.luau).

    python tools/maps/caveview.py view.json out_prefix --cam name:ex,ey,ez:lx,ly,lz[:fov] [--cam ...]
        [--room i[,i]]          cameras made for those rooms (from the way in, eye 11 over the floor)
        [--place place.json]    extra models: [{ "glb", "p": [x, y, z], "rot": deg, "s": 1, "lights": [...],
                                "paint": { "skala": ["#hex", "Slate"], ... } }]   (repaints the meshes whose name
                                before "__" is or ends with "_skala"; the GLB stays as it is)
        [--pack a.glb,b.glb]    the import packs of the cave's Blender models, for a view exported with `models`: every
                                mesh by its name, placed and painted from the game's data
        [--solids]              draw the invisible collision boxes too
        [--drop A,B]            leave out the dressing's Builds whose name starts with A or B
        [--light preset.json]   another light preset (keys of Data/Maps `lighting`, `lampGain`, `colors`)
        [--backs]               no pictures: the meshes of the packs a player sees from behind (the game does not draw
                                those sides: a hole), by rays from the middle and four other places of every room
        [--size 960x540] [--samples 16] [--no-ceiling] [--clip r]

Game studs (x, y, z) = Blender (x, -z, y). Roblox light is imitated: every surface glows with the map's Ambient (times
ambient occlusion), PointLights fall off to their range, the Atmosphere is a mix towards its colour with distance. Not
a pixel match of Studio; good for composition, density, colour and scale.
"""
import argparse, json, math, os, re

import bpy
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('view'); ap.add_argument('out')
ap.add_argument('--cam', action='append', default=[])
ap.add_argument('--pack'); ap.add_argument('--solids', action='store_true'); ap.add_argument('--room'); ap.add_argument('--place'); ap.add_argument('--drop'); ap.add_argument('--light')
ap.add_argument('--size', default='960x540'); ap.add_argument('--samples', type=int, default=16)
ap.add_argument('--no-ceiling', action='store_true')
ap.add_argument('--clip', type=float, default=260); ap.add_argument('--backs', action='store_true')
ap.add_argument('--blend'); ap.add_argument('--no-figure', action='store_true')
a = ap.parse_args()
D = json.load(open(a.view))
L = dict(D['lighting'])
if a.light:
    L.update(json.load(open(a.light)))
W, H = map(int, a.size.split('x'))

TERRAIN = {
    'Grass': '#5C7A3A', 'LeafyGrass': '#34452A', 'Ground': '#7A6A4E', 'Mud': '#3F3A2E', 'Cobblestone': '#8A8070',
    'Pavement': '#7A7468', 'Rock': '#5A5650', 'Slate': '#4A4744', 'Basalt': '#2F2B30', 'Sand': '#C2A878',
    'Snow': '#EEF3F7', 'Glacier': '#A8D8F0', 'Ice': '#C9E8F7', 'CrackedLava': '#D6542A', 'Limestone': '#B9AE96',
    'Salt': '#8A847A', 'Sandstone': '#6E2F2A', 'Asphalt': '#77716C', 'Concrete': '#D6CFC0', 'Brick': '#7A5A4A',
}
TERRAIN.update(L.get('colors') or {})


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'
S.cycles.samples = a.samples
S.cycles.use_denoising = True
S.cycles.denoising_quality = 'FAST'
S.render.use_persistent_data = True
S.cycles.use_adaptive_sampling = True
S.cycles.adaptive_threshold = 0.05
S.cycles.max_bounces = 2
S.cycles.diffuse_bounces = 1
S.cycles.glossy_bounces = 0
S.cycles.transparent_max_bounces = 12
S.render.resolution_x, S.render.resolution_y = W, H
S.render.image_settings.file_format = 'JPEG'
S.render.image_settings.quality = 92
S.view_settings.view_transform = 'Standard'
S.view_settings.exposure = L.get('exposure', 1.0)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True
AIR = lin(L['atmosphere']['color'])
w.node_tree.nodes['Background'].inputs[0].default_value = (*AIR, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.5
AMB = lin(L['ambient'])
DENS = L['atmosphere']['density']
TINT = lin(L.get('tint', '#FFFFFF'))

# ------------------------------------------------------------------------------------------------------- materials
cache = {}


SHEETS = tuple(re.findall(r'^\t\t"(cave_\w+)"', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../studio/sort_imports.luau')).read(), re.M))


def both(name):
    """Drawn from both sides in the game: cloth, and the open sheets listed in tools/studio/sort_imports.luau (BOTH_SIDES)."""
    return '__Fabric' in name or name.startswith(SHEETS)


def shader(name, color, rough=0.9, metal=0.0, emit=0.0, alpha=1.0, noise=0.0, scale=0.2, bump=0.0, front=False):
    """front: only the front of a triangle is drawn, as in the game"""
    key = (name, tuple(round(c, 4) for c in color), rough, metal, emit, alpha, noise, scale, bump, front)
    if key in cache:
        return cache[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; n = t.nodes; k = t.links; n.clear()
    out = n.new('ShaderNodeOutputMaterial')
    rgb = n.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*color, 1)
    col = rgb.outputs[0]
    b = n.new('ShaderNodeBsdfPrincipled')
    if noise or bump:
        tex = n.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = scale
        tex.inputs['Detail'].default_value = 3; tex.inputs['Roughness'].default_value = 0.65
        geo = n.new('ShaderNodeNewGeometry'); k.new(geo.outputs['Position'], tex.inputs['Vector'])
        if noise:
            mr = n.new('ShaderNodeMapRange'); k.new(tex.outputs[0], mr.inputs[0])
            mr.inputs[1].default_value = 0.3; mr.inputs[2].default_value = 0.7
            mr.inputs[3].default_value = 1 - noise; mr.inputs[4].default_value = 1 + noise
            mul = n.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'
            k.new(col, mul.inputs[0]); k.new(mr.outputs[0], mul.inputs['Scale']); col = mul.outputs[0]
        if bump:
            bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump
            bu.inputs['Distance'].default_value = 1.0
            k.new(tex.outputs[0], bu.inputs['Height']); k.new(bu.outputs[0], b.inputs['Normal'])
    k.new(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = 0.25
    # ambient x occlusion as emission
    e = n.new('ShaderNodeEmission')
    if emit:
        k.new(col, e.inputs[0]); e.inputs[1].default_value = emit
        surf = e.outputs[0]
    else:
        ao = n.new('ShaderNodeAmbientOcclusion'); ao.samples = 1; ao.inputs['Distance'].default_value = 9
        k.new(col, ao.inputs['Color'])
        am = n.new('ShaderNodeVectorMath'); am.operation = 'MULTIPLY'; am.inputs[1].default_value = AMB
        k.new(ao.outputs['Color'], am.inputs[0]); k.new(am.outputs[0], e.inputs[0])
        e.inputs[1].default_value = 1.0
        add = n.new('ShaderNodeAddShader'); k.new(b.outputs[0], add.inputs[0]); k.new(e.outputs[0], add.inputs[1])
        surf = add.outputs[0]
    # air
    cam = n.new('ShaderNodeCameraData')
    ex = n.new('ShaderNodeMath'); ex.operation = 'MULTIPLY'; ex.inputs[1].default_value = -DENS / 130
    k.new(cam.outputs['View Distance'], ex.inputs[0])
    pw = n.new('ShaderNodeMath'); pw.operation = 'EXPONENT'; k.new(ex.outputs[0], pw.inputs[0])
    fog = n.new('ShaderNodeEmission'); fog.inputs[0].default_value = (*AIR, 1); fog.inputs[1].default_value = 1
    lp = n.new('ShaderNodeLightPath')
    fac = n.new('ShaderNodeMath'); fac.operation = 'MAXIMUM'
    inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    k.new(lp.outputs['Is Camera Ray'], inv.inputs[1])
    k.new(pw.outputs[0], fac.inputs[0]); k.new(inv.outputs[0], fac.inputs[1])
    mix = n.new('ShaderNodeMixShader'); k.new(fac.outputs[0], mix.inputs[0])
    k.new(fog.outputs[0], mix.inputs[1]); k.new(surf, mix.inputs[2]); surf = mix.outputs[0]
    if alpha < 1:
        tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
        mx.inputs[0].default_value = alpha
        k.new(tr.outputs[0], mx.inputs[1]); k.new(surf, mx.inputs[2]); surf = mx.outputs[0]
    if front:
        geo = n.new('ShaderNodeNewGeometry'); tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
        k.new(geo.outputs['Backfacing'], mx.inputs[0]); k.new(surf, mx.inputs[1]); k.new(tr.outputs[0], mx.inputs[2]); surf = mx.outputs[0]
    k.new(surf, out.inputs[0])
    cache[key] = m
    return m


def terrain_mat(name):
    c = lin(TERRAIN.get(name, '#FF00FF'))
    if name == 'CrackedLava':
        return shader('t_' + name, c, emit=2.2, noise=0.6, scale=0.25)
    if name in ('Ice', 'Glacier'):
        return shader('t_' + name, c, rough=0.25, noise=0.12, scale=0.08, bump=0.4)
    return shader('t_' + name, c, rough=0.95, noise=0.35, scale=0.22, bump=1.0)


# --------------------------------------------------------------------------------------------------------- terrain
half, st = D['half'], D['step']
F = D['floor']; C = D['ceiling']; n = len(F)


def wx(i):
    return -half + i * st


def surface(name, grid, mats, sky=False):
    verts, index, faces, fm, slots = [], {}, [], [], {}
    op = lambda i, j: 0 <= i < n and 0 <= j < n and grid[j][i] is not False and grid[j][i] is not None

    def vert(i, j):
        key = (i, j)
        if key in index:
            return index[key]
        if op(i, j):
            y = grid[j][i]
        else:
            near = [(F[jj][ii] + min(C[jj][ii], F[jj][ii] + 40)) / 2 for ii in (i - 1, i, i + 1)
                    for jj in (j - 1, j, j + 1) if op(ii, jj)]
            y = sum(near) / len(near) if near else 0
        index[key] = len(verts); verts.append((wx(i), -wx(j), y))
        return index[key]
    for j in range(n - 1):
        for i in range(n - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            o = [op(*p) for p in q]
            if not any(o):
                continue
            if sky and any(op(*p) and grid[p[1]][p[0]] >= 200 for p in q):
                continue
            faces.append([vert(*p) for p in q])
            # the rim climbs the wall half way up: the wall's stone, not the floor's
            mm = (mats if all(o) else D['wallMat'])[q[o.index(True)][1]][q[o.index(True)][0]]
            if mm not in slots:
                slots[mm] = len(slots)
            fm.append(slots[mm])
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    for mm in slots:
        me.materials.append(terrain_mat(mm))
    me.polygons.foreach_set('material_index', fm)
    me.polygons.foreach_set('use_smooth', [True] * len(faces))
    ob = bpy.data.objects.new(name, me); S.collection.objects.link(ob)
    return ob


surface('floor', F, D['floorMat'])
if not a.no_ceiling:
    surface('ceiling', C, D['wallMat'], sky=True)
vs, fs = [], []
liquid = {}
for j in range(n):
    for i in range(n):
        l = D['liquid'][j][i]
        if l:
            x, z = wx(i), wx(j); h = st / 2 + 0.6
            wet = lambda di, dj: 0 <= i + di < n and 0 <= j + dj < n and D['liquid'][j + dj][i + di]
            e, w, u, d = (st / 2 if wet(*q) else h for q in ((1, 0), (-1, 0), (0, -1), (0, 1)))  # tiles never overlap (a grid in the clear water)
            b = liquid.setdefault(l[0], ([], []))
            o = len(b[0]); y = l[1]
            b[0].extend([(x - w, -z + u, y), (x + e, -z + u, y), (x + e, -z - d, y), (x - w, -z - d, y)])
            b[1].append((o, o + 1, o + 2, o + 3))
for kind, (vs, fs) in liquid.items():
    me = bpy.data.meshes.new(kind); me.from_pydata(vs, [], fs)
    me.materials.append(shader('water', lin('#17585F'), rough=0.08, alpha=0.75, bump=0.15, scale=0.5) if kind == 'water'
                        else terrain_mat('CrackedLava' if kind == 'lava' else 'Ice'))
    S.collection.objects.link(bpy.data.objects.new(kind, me))

# --------------------------------------------------------------------------------------------------------- dressing
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'regionview.py')).read()
exec(src[src.index('def box_mesh'):src.index('data = json.load')])  # MESH: the part shapes of the 2D preview
drop = tuple(x for x in (a.drop or '').split(',') if x)
ROUGH = {'Metal': (0.35, 0.8), 'CorrodedMetal': (0.7, 0.5), 'Glass': (0.1, 0), 'SmoothPlastic': (0.5, 0), 'Ice': (0.2, 0)}
groups = {}
TO = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
for p in D['pieces']:
    if drop and p['b'].startswith(drop):
        continue
    groups.setdefault((p['c'], p['m'], round(p.get('t') or 0, 2)), []).append(p)
for (c, m, t), ps in groups.items():
    V, Fc, o = [], [], 0
    for p in ps:
        mv, mt = MESH[p['s']]
        v = (mv * np.array(p['size'])) @ np.array(p['r']).reshape(3, 3).T + np.array(p['p'])
        V.append(v @ TO.T); Fc.append(mt + o); o += len(mv)
    me = bpy.data.meshes.new('p'); me.from_pydata(np.concatenate(V).tolist(), [], np.concatenate(Fc).tolist())
    r, mt = ROUGH.get(m, (0.9, 0))
    neon = m == 'Neon'
    me.materials.append(shader('p', lin(c), r, mt, emit=2.5 if neon else 0, alpha=1 - t,
                               noise=0 if neon else 0.15, scale=0.8, bump=0 if neon else 0.25))
    S.collection.objects.link(bpy.data.objects.new('p', me))

GAIN = L.get('lampGain', 1.0)


def lamp(pos, color, rng, bright):
    la = bpy.data.lights.new('l', 'POINT'); la.color = lin(color); la.shadow_soft_size = 0.8
    la.energy = bright * rng * rng * 3.2 * GAIN
    ob = bpy.data.objects.new('l', la); ob.location = (pos[0], -pos[2], pos[1]); S.collection.objects.link(ob)
    return ob


lamps = [lamp(l['p'], l['c'], l['range'], l['b']) for l in D['lights'] if not (drop and l['build'].startswith(drop))]

# ---------------------------------------------------------------------------------------------------- extra models
from mathutils import Matrix, Vector
libs = {}


def model(path):
    if path in libs:
        return libs[path]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in before]
    out = []
    bpy.context.view_layer.update()
    for o in obs:
        if o.type == 'MESH' and '__ref' not in o.name:
            for s in o.material_slots:
                b = s.material and s.material.node_tree and s.material.node_tree.nodes.get('Principled BSDF')
                if b:
                    c = tuple(b.inputs['Base Color'].default_value)[:3]
                    e = b.inputs['Emission Strength'].default_value * max(b.inputs['Emission Color'].default_value[:3])
                    al = b.inputs['Alpha'].default_value
                    r = b.inputs['Roughness'].default_value
                    s.material = shader('m', c, r, b.inputs['Metallic'].default_value, emit=min(e, 4),
                                        alpha=al, noise=0 if e else 0.2, scale=0.6, bump=0 if e else 0.35)
            out.append((o.data, o.matrix_world.copy(), o.name.split('__')[0]))
    for o in obs:
        S.collection.objects.unlink(o) if o.name in S.collection.objects else None
        for c in o.users_collection:
            c.objects.unlink(o)
    libs[path] = out
    return out


painted = {}


def paint(me, part, colors):
    """the mesh in the entry's own colours (one copy per mesh and colour)"""
    hit = [v for k, v in colors.items() if part == k or part.endswith('_' + k)]
    if not hit:
        return me
    c, m = hit[0][0], hit[0][1] if len(hit[0]) > 1 else 'Slate'
    key = (me.name, c, m)
    if key not in painted:
        r, mt = ROUGH.get(m, (0.95, 0)); neon = m == 'Neon'
        new = me.copy(); new.materials.clear()
        new.materials.append(shader('m', lin(c), r, mt, emit=2.5 if neon else 0, noise=0 if neon else 0.2, scale=0.6, bump=0 if neon else 0.35))
        new.polygons.foreach_set('material_index', [0] * len(new.polygons))
        painted[key] = new
    return painted[key]


for p in json.load(open(a.place)) if a.place else []:
    s = p.get('s', 1)
    # the game's CFrame.Angles(0, rot, 0) = a turn round Blender's Z by the same angle
    M = Matrix.Translation((p['p'][0], -p['p'][2], p['p'][1])) @ Matrix.Rotation(math.radians(p.get('rot', 0)), 4, 'Z')
    M = M @ (Matrix.Diagonal((*s, 1)) if isinstance(s, list) else Matrix.Scale(s, 4))
    if p.get('glb'):
        for me, mw, part in model(p['glb']):
            o = bpy.data.objects.new('x', paint(me, part, p.get('paint') or {})); o.matrix_world = M @ mw; S.collection.objects.link(o)
    for l in p.get('lights', []):
        q = M @ Matrix.Translation(l['p']).to_translation()  # model lights in Blender axes of the model
        lamps.append(lamp((q[0], q[2], -q[1]), l['c'], l['range'], l['b']))

# the game's own placements (Data/CaveModels) out of the import packs
if a.pack:
    byname = {}
    for path in a.pack.split(','):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.type == 'MESH':
                byname[o.name] = o.data
            for c in o.users_collection:
                c.objects.unlink(o)
    for p in D.get('models', []):
        M = Matrix.Translation((p['p'][0], -p['p'][2], p['p'][1])) @ Matrix.Rotation(math.radians(p['rot']), 4, 'Z')
        M = M @ Matrix.Diagonal((*p['s'], 1))
        for q in p['meshes']:
            # one copy per colour: a placement may repaint a mesh
            key = (q['n'], q['c'], q['m'], q.get('t') or 0)
            if key not in painted:
                r, mt = ROUGH.get(q['m'], (0.95, 0)); neon = q['m'] == 'Neon'
                me = byname[q['n']].copy(); me.materials.clear()
                me.materials.append(shader('m', lin(q['c']), r, mt, emit=1.6 if neon else 0, alpha=1 - (q.get('t') or 0),
                                           noise=0 if neon else 0.2, scale=0.6, bump=0 if neon else 0.35, front=not both(q['n'])))
                me['mesh'] = q['n']; painted[key] = me
            me = painted[key]
            o = bpy.data.objects.new('x', me); o.matrix_world = M; S.collection.objects.link(o)
        for l in p.get('lights') or []:
            at = M @ Vector(l['p'])
            if l.get('kind') == 'spot':
                la = bpy.data.lights.new('s', 'SPOT'); la.color = lin(l['color']); la.spot_size = math.radians(l['angle'])
                la.energy = l['brightness'] * l['range'] ** 2 * 3.2 * GAIN; la.spot_blend = .5
                o = bpy.data.objects.new('s', la); o.location = at
                o.rotation_euler = (at - M @ Vector(l['to'])).to_track_quat('-Z', 'Y').to_euler(); S.collection.objects.link(o)
            else:
                lamps.append(lamp((at[0], at[2], -at[1]), l['color'], l['range'], l['brightness']))
if a.solids:
    for b in D.get('solids', []):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
        o.matrix_world = Matrix.Translation((b['x'], -b['z'], b['y'])) @ Matrix.Rotation(math.radians(b['rot']), 4, 'Z') @ Matrix.Diagonal((b['sx'], b['sz'], b['sy'], 1))
        o.data.materials.append(shader('solid', (.9, .1, .5), alpha=.45))

if a.backs:
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); seen = {}
    for i, r in enumerate(D['rooms'], 1):
        for k in range(9 if r.get('role') else 0):  # niches and tunnels have no role
            d = 0 if k == 0 else r['r'] * (0.3 if k > 4 else 0.6); an = math.radians(45 + 90 * k + (45 if k > 4 else 0))
            x, z = r['x'] + math.cos(an) * d, r['z'] + math.sin(an) * d
            y = F[int(round((z + half) / st))][int(round((x + half) / st))]
            if y is False or y is None:
                continue
            eye = Vector((x, -z, y + 9)); got = []; close = 0
            for j in range(12000):  # an even sphere of rays
                up = 1 - 2 * (j + 0.5) / 12000; ro = math.sqrt(1 - up * up); th = j * 2.399963
                v = Vector((ro * math.cos(th), ro * math.sin(th), up)); o = eye; far = 0
                for _ in range(8):  # a side the game does not draw is looked through
                    hit, at, nor, _, ob, _ = S.ray_cast(dg, o, v)
                    if not hit:
                        break
                    name = ob.data.get('mesh'); far += (at - o).length
                    if not name:
                        break
                    back = nor.dot(v) > 0.02
                    got.append((name, back)); close += back and far < 6
                    if not back:
                        break
                    o = at + v * 0.02; far += 0.02
            if close > 60:  # the eye stands inside a model
                continue
            for name, back in got:
                s_ = seen.setdefault(name, {}).setdefault(i, [0, 0]); s_[0] += 1; s_[1] += back
    for name, by in sorted(seen.items(), key=lambda e: -max(v[1] for v in e[1].values())):
        i, (n_, back) = max(by.items(), key=lambda e: e[1][1])
        # the ray goes on behind a back, so a closed body counts once per side it lacks
        if back >= 12 and back > 0.12 * n_ and not both(name):
            print(f'BACK {name}: room {i}, {back} of {n_} hits')
    raise SystemExit
# --------------------------------------------------------------------------------------------------------- cameras
cams = []
for c in a.cam:
    q = c.split(':')
    cams.append((q[0], [float(v) for v in q[1].split(',')], [float(v) for v in q[2].split(',')],
                 float(q[3]) if len(q) > 3 else 70))
for i in [int(v) for v in a.room.split(',')] if a.room else []:
    r = D['rooms'][i - 1]
    at = lambda x, z: F[int(round((z + half) / st))][int(round((x + half) / st))]
    for tag, ang in (('a', 200), ('b', 20)):
        d = r['r'] * 0.72
        while d > 4:
            ex, ez = r['x'] + math.cos(math.radians(ang)) * d, r['z'] + math.sin(math.radians(ang)) * d
            f = at(ex, ez)
            ce = C[int(round((ez + half) / st))][int(round((ex + half) / st))]
            if f is not False and ce - f > 15:
                break
            d -= 3
        fc = at(r['x'], r['z']) or 0
        cams.append((f'r{i}{tag}', [ex, f + 11, ez], [r['x'] - math.cos(math.radians(ang)) * r['r'] * 0.4, fc + 6,
                                                     r['z'] - math.sin(math.radians(ang)) * r['r'] * 0.4], 74))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co
cam.clip_end = 2000
from mathutils import Vector
torch = lamp((0, 0, 0), '#FFD9A8', 26, 0.8)
# a player-sized figure (5.6 studs) before the camera, for scale
fig = []
for nm, sz, z0, c in (('legs', (1.9, 0.9, 2.1), 1.05, '#3A3F4A'), ('body', (2.6, 1.1, 2.1), 3.1, '#6A2F2A'),
                      ('head', (1.2, 1.2, 1.3), 4.8, '#C9A083')):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
    o.scale = sz; o.data.materials.append(shader('fig' + nm, lin(c))); fig.append((o, z0))
for name, e, l, fov in cams:
    ev, lv = Vector((e[0], -e[2], e[1])), Vector((l[0], -l[2], l[1]))
    co.location = ev; co.rotation_euler = (lv - ev).to_track_quat('-Z', 'Y').to_euler()
    cam.angle = math.radians(fov)
    dirv = (lv - ev).normalized(); at = ev + Vector((dirv.x, dirv.y, 0)).normalized() * 17
    try:
        fy = F[int(round((-at.y + half) / st))][int(round((at.x + half) / st))]
    except IndexError:
        fy = False
    fy = ev.z - 11 if fy is False else fy
    for o, z0 in fig:
        o.hide_render = a.no_figure; o.location = (at.x, at.y, fy + z0); o.rotation_euler = (0, 0, math.atan2(dirv.y, dirv.x) + math.pi / 2)
    torch.location = (at.x, at.y, fy + 6.5)
    for o in lamps:
        o.hide_render = (o.location - ev).length > a.clip
    S.render.filepath = f'{a.out}_{name}.jpg'
    bpy.ops.render.render(write_still=True)
if a.blend:
    bpy.ops.wm.save_as_mainfile(filepath=a.blend)
