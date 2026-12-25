"""before | after sheets, back faces hidden: porown.py outdir old.glb new.glb"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw
from strony import Glb, patches, dirs
import json
outd, old, js = sys.argv[1:4]
new = old
nclose = 16
J = json.load(open(js)) if js.endswith('.json') else []
if len(sys.argv) > 4: J = [r for r in J if '%s:%s' % (r['why'], r['name'].split('__')[0]) in sys.argv[4].split(',')]
name = os.path.basename(new)[:-4].replace('world_', '')
A, B = Glb(old), Glb(js if js.endswith('.glb') else new)
if js.endswith('.glb'):
    J = []
    for m, (x, y) in enumerate(zip(A.prims, B.prims)):
        d = np.nonzero((x[2] != y[2]).any(1))[0]
        for f, _ in (patches(x[1], x[2][d].astype(int)) if len(d) else ()): J.append(dict(m=m, name=x[0], why='turned', faces=d[f]))
for r in J if js.endswith('.json') else []:
    f = np.array(r['faces']); X = B.prims[r['m']][2]; X[f] = X[f][:, [0, 2, 1]]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
C = lambda p: (p[0], -p[2], p[1])
import re
MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../src/shared/Data/WorldModels/Models/')
COL = dict(re.findall(r'\["(\w+)"\] = "(#\w{6})"', open(MODELS + 'world_' + name + '.luau').read()))
def lin(h):
    return [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
def mats(G):
    out = []
    for m in G.g['materials']:
        c = m.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1])
        x = bpy.data.materials.new(m['name']); x.use_nodes = True
        nt = x.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*c[:3], 1); b.inputs['Roughness'].default_value = .9
        if 'Neon' in m['name'] or m.get('emissiveFactor', [0])[0] > 0:
            b.inputs['Emission Color'].default_value = (*c[:3], 1); b.inputs['Emission Strength'].default_value = .5
        geo, mix, tr = (nt.nodes.new('ShaderNode' + n) for n in ('NewGeometry', 'MixShader', 'BsdfTransparent'))
        lp, ma, mb = (nt.nodes.new('ShaderNode' + n) for n in ('LightPath', 'Math', 'Math'))
        ma.operation = 'SUBTRACT'; ma.inputs[0].default_value = 1; nt.links.new(geo.outputs['Backfacing'], ma.inputs[1])
        mb.operation = 'MULTIPLY'; nt.links.new(lp.outputs['Is Camera Ray'], mb.inputs[0]); nt.links.new(ma.outputs[0], mb.inputs[1])
        mc = nt.nodes.new('ShaderNodeMath'); mc.operation = 'SUBTRACT'; mc.inputs[0].default_value = 1; nt.links.new(mb.outputs[0], mc.inputs[1])
        nt.links.new(mc.outputs[0], mix.inputs[0]); nt.links.new(b.outputs[0], mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
        out.append(x)
    return out
def load(G):
    M = mats(G); obs = []
    for (n, W, F, N, P), p in zip(G.prims, G.at):
        me = bpy.data.meshes.new(n)
        me.from_pydata([C(v) for v in W.tolist()], [], F.astype(int).tolist())
        k = n.split('__')[0]
        m = M[p.get('material', 0)].copy()
        if k in COL:
            for i in ('Base Color', 'Emission Color'): m.node_tree.nodes['Principled BSDF'].inputs[i].default_value = (*lin(COL[k]), 1)
        else: print('NOCOL', k)
        me.materials.append(m)
        o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); obs.append(o)
    return obs
oa, ob = load(A), load(B)
allp = np.concatenate([p[1] for p in B.prims]); lo, hi = np.percentile(allp, 1, 0), np.percentile(allp, 99, 0)
mid = (lo + hi) / 2; R = float(np.linalg.norm(hi - lo)) / 2
V, T = [], []
for _, W, F, _, _ in B.prims:
    T += (F.astype(int) + len(V)).tolist(); V += W.tolist()
tree = BVHTree.FromPolygons([Vector(p) for p in V], T, epsilon=0.0)
bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, min(lo[1], 0) - 3))
g = bpy.context.object; m = bpy.data.materials.new('g'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.45, .02, .4, 1); g.data.materials.append(m)   # magenta: a hole shows
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .8, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9
s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.data.energy = 2.2; s.rotation_euler = (.7, .2, .8); sc.collection.objects.link(s)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.clip_end = 5000; cam.data.lens = 32; sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'CYCLES'; sc.cycles.samples = 6; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 2; sc.cycles.transparent_max_bounces = 24
sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; sc.render.use_persistent_data = False; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 330, 250
views = []
def ov(az, el, k, label):
    a, e = math.radians(az), math.radians(el)
    views.append((mid + R * k * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]), mid, label))
ov(35, 38, 1.75, 'above'); ov(215, 38, 1.75, 'above back'); ov(125, 20, 1.2, 'low side'); ov(305, 20, 1.2, 'low side')
for az in (0, 180):   # eye height
    a = math.radians(az); views.append((np.array([mid[0] + R * 1.15 * math.sin(a), 6.0, mid[2] + R * 1.15 * math.cos(a)]), np.array([mid[0], max(6, mid[1] * .8), mid[2]]), 'eye'))
groups = []
rng = np.random.default_rng(1)
for r in J:
    _, W, F, _, _ = B.prims[r['m']]
    q = W[F[r['faces']].astype(int)]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    groups.append((np.linalg.norm(nn, axis=1).sum(), '%s:%s' % (r['why'], r['name'].split('__')[0]), q, nn))
best = {}
for gr in sorted(groups, key=lambda t: -t[0]): best.setdefault(gr[1], []).append(gr)
order = [v[0] for v in sorted(best.values(), key=lambda v: -sum(x[0] for x in v))]
for area, n, q, nn in order[:nclose]:
    c = q.reshape(-1, 3); ctr = (c.min(0) + c.max(0)) / 2; size = float(np.linalg.norm(np.ptp(c, axis=0)))
    D = dirs(rng, 60); sc_ = np.zeros(60); d0 = size * 1.0 + 3
    ln = np.linalg.norm(nn, axis=1)
    for i, d in enumerate(D):
        for t in rng.choice(len(q), 10, p=ln / ln.sum()):
            if nn[t] @ d <= .15 * ln[t]: continue
            p = q[t].mean(0) + .02 * nn[t] / ln[t]
            if tree.ray_cast(Vector(p), Vector(d), d0)[0] is None: sc_[i] += nn[t] @ d / ln[t]
    d = D[int(sc_.argmax())]
    views.append((ctr + d * d0, ctr, n.split('__')[0] + ' %.0f' % size))
rows = []
for k, (e, t, lab) in enumerate(views):
    cam.location = C(e); cam.rotation_euler = (Vector(C(t)) - Vector(C(e))).to_track_quat('-Z', 'Y').to_euler()
    pair = []
    for on, off in ((oa, ob), (ob, oa)):
        for o in on: o.hide_render = False
        for o in off: o.hide_render = True
        f = '%s/_%s_%d.png' % (outd, name, len(pair)); sc.render.filepath = f; bpy.ops.render.render(write_still=True)
        pair.append(Image.open(f).convert('RGB'))
    im = Image.new('RGB', (664, 250), 'white'); im.paste(pair[0], (0, 0)); im.paste(pair[1], (332, 0))
    ImageDraw.Draw(im).text((4, 4), name + ' ' + lab, fill='black', stroke_width=2, stroke_fill='white'); rows.append(im)
cols = 3; n = math.ceil(len(rows) / cols)
S = Image.new('RGB', (cols * 672, n * 254), 'yellow')
for i, r in enumerate(rows): S.paste(r, (i % cols * 672, i // cols * 254))
S.save('%s/%s.jpg' % (outd, name), quality=88)
