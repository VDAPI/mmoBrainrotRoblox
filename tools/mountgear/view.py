import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mountdata
OUT_DIR = os.environ.get('MG_OUT', '/tmp/mg/build')
os.makedirs(OUT_DIR, exist_ok=True)
from PIL import Image
R2B = np.array([[1,0,0],[0,0,-1],[0,1,0]], float)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def body_obj(d, name='body'):
    me = bpy.data.meshes.new(name)
    p = d['pos'] @ R2B.T
    me.from_pydata(p.tolist(), [], d['faces'].tolist())
    uvl = me.uv_layers.new(name='UV')
    loops = np.array([l.vertex_index for l in me.loops])
    uv = d['uv'][loops].copy(); uv[:, 1] = 1 - uv[:, 1]
    uvl.data.foreach_set('uv', uv.ravel())
    me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if d['tex'] is not None:
        path = os.path.join(OUT_DIR, f"{d['name']}_tex.png"); Image.fromarray(d['tex']).save(path)
        mat = bpy.data.materials.new(name + '_m'); mat.use_nodes = True
        nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path)
        nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.8
        me.materials.append(mat)
    for f in me.polygons: f.use_smooth = True
    return ob

def setup_render(res=(900, 600)):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.6, 0.68, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.5
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (0.8, 0.2, 0.9)
    sc.view_settings.view_transform = 'Standard'

def cam_at(loc, target, lens=50, ortho=None):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('c'); c.lens = lens
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    co = bpy.data.objects.new('c', c); sc.collection.objects.link(co)
    from mathutils import Vector
    co.location = loc
    d = Vector(target) - Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = co
    return co

def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)

def sheet(paths, out, cols):
    ims = [Image.open(p) for p in paths]; w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (w * cols, h * rows), (40, 40, 40))
    for i, im in enumerate(ims): S.paste(im, ((i % cols) * w, (i // cols) * h))
    S.save(out)

OUT = os.environ.get('MG_OUT', '/tmp/mg/build')
if __name__ == '__main__':
    os.makedirs('/tmp/mg/out', exist_ok=True)
    shots = []
    for n in mountdata.NAMES:
        reset(); d = mountdata.load(n); body_obj(d); setup_render((600, 450))
        views = [((9, 3.5, 3.2), 'side'), ((6, 7, 4.5), 'q'), ((0, 9, 3.5), 'front'), ((-5, -7, 6), 'back')]
        for loc, tag in views:
            cam_at(loc, (0, 0, 2.6), lens=50); p = f'/tmp/mg/out/{n}_{tag}.png'; render(p); shots.append(p)
    sheet(shots, '/tmp/mg/out/mounts.png', 4)
