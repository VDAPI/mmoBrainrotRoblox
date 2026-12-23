"""City view, step 2: every GLB of the cache (glb_cache.py) into one Blender library (<cache>/kit.blend), one mesh per
model named like it: its parts joined, a material slot per part named "<model>|<part>__<Material>", the origin at the box's
bottom centre as Util/KitAssets makes the pivot (the import's `__ref` marker in the box, not in the mesh). Writes
tools/cityview/sizes.json: the template's box as Roblox sees it (x, y up, z) and every part's box round that pivot in
Blender axes (tools/cityview/export.luau, the skirts of render.py).

    python3 tools/cityview/library.py [--cache /home/user/cache/kit]
"""
import argparse
import json
import os
import re

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def clean(name):
    return re.sub(r'\.\d+$', '', name)


def corners(ob):
    me = ob.data
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    m = np.array(ob.matrix_world)
    p = co @ m[:3, :3].T + m[:3, 3]
    return p.min(0), p.max(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', default='/home/user/cache/kit')
    a = ap.parse_args()
    names = sorted(f[:-4] for f in os.listdir(a.cache) if f.endswith('.glb'))
    reset()
    sizes = {}
    for name in names:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(a.cache, name + '.glb'))
        objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        root = next((o for o in objs if o.name == name and o.type == 'EMPTY'), None)
        meshes = [o for o in objs if o.type == 'MESH']
        shift = Matrix.Identity(4)
        if root is not None:  # a file of several models: the ones under the empty of this name
            meshes = [o for o in root.children_recursive if o.type == 'MESH']
            shift = Matrix.Translation(-root.matrix_world.translation)
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        parts, keep, ref = [], [], False
        for o in meshes:
            l, h = corners(o)
            off = np.array(shift.translation)
            lo, hi = np.minimum(lo, l + off), np.maximum(hi, h + off)
            if '__ref' in o.name:
                ref = True
                continue
            keep.append(o)
            parts.append([clean(o.name), l + off, h + off])
        if not ref:  # an art file: the marker the export adds (town_models.export)
            lo, hi = np.minimum(lo, [-0.5, -0.5, 0]), np.maximum(hi, [0.5, 0.5, 1])
        pivot = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
        for o in keep:
            mw = shift @ o.matrix_world
            o.parent = None
            o.matrix_world = Matrix.Translation(-pivot) @ mw
            # a material per part of a model, with the file's own colour (what a part the data gives none keeps)
            part = clean(o.name)
            mat = bpy.data.materials.new('%s|%s' % (name, part))
            old = o.data.materials[0] if o.data.materials else None
            for n in (old.node_tree.nodes if old and old.node_tree else []):
                if n.type == 'BSDF_PRINCIPLED':
                    mat.diffuse_color = n.inputs['Base Color'].default_value
            o.data.materials.clear()
            o.data.materials.append(mat)
            for p in o.data.polygons:
                p.material_index = 0
        bpy.ops.object.select_all(action='DESELECT')
        for o in keep:
            o.select_set(True)
        bpy.context.view_layer.objects.active = keep[0]
        bpy.ops.object.make_single_user(object=True, obdata=True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if len(keep) > 1:
            bpy.ops.object.join()
        me = bpy.context.view_layer.objects.active.data
        for o in objs:
            try:
                bpy.data.objects.remove(o)
            except ReferenceError:
                pass
        for m in list(bpy.data.materials):
            if '|' not in m.name:
                bpy.data.materials.remove(m)
        for m in list(bpy.data.meshes):
            if m.users == 0 and m != me and not m.use_fake_user:
                bpy.data.meshes.remove(m)
        old = bpy.data.meshes.get(name)
        if old and old != me:
            old.name = name + '__x'
        me.name = name
        me.use_fake_user = True
        p = np.array(pivot)
        size = hi - lo
        sizes[name] = {
            'size': [round(float(size[0]), 4), round(float(size[2]), 4), round(float(size[1]), 4)],
            'tris': sum(len(q.vertices) - 2 for q in me.polygons),
            'parts': [[n] + [round(float(v), 3) for v in list(l - p) + list(h - p)] for n, l, h in parts],
        }
        print(name, sizes[name]['size'], sizes[name]['tris'], flush=True)
    for m in list(bpy.data.materials):
        if m.users == 0 or '|' not in m.name:
            bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.cache, 'kit.blend'), compress=False)
    with open(os.path.join(HERE, 'sizes.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t"%s": %s' % (k, json.dumps(v, separators=(',', ':'))) for k, v in sorted(sizes.items())) + '\n}\n')
    print(len(sizes), 'models')


if __name__ == '__main__':
    main()
