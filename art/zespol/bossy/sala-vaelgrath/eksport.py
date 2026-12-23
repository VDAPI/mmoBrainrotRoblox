#!/usr/bin/env python3
"""v3.glb (the rated hall as one scene) -> what tools/kit/boss_halls.py reads: v3a.glb (every object once, in its own frame)
and v3a_ustawienie.json (where the copies stand, in game studs). The game turns a copy only round the vertical, so the
neck's leaning vertebrae become one object of their own (`szyja`) at the hall's middle. Run: python3 eksport.py"""
import json, math, os, re

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
PRE, MID = 'vaelgrath_', -10  # the hall's middle: game (0, 0, -10)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'v3.glb'))
bpy.context.view_layer.update()
place, keep, neck = {}, {}, []
for ob in sorted((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: o.name):
    thing = re.sub(r'_\d\d$', '', ob.name)
    loc, rot, scale = ob.matrix_world.decompose()
    e = rot.to_euler('XYZ')
    if max(abs(e.x), abs(e.y)) > 1e-3:
        assert thing == PRE + 'kreg', ob.name
        neck.append(ob)
        continue
    place.setdefault(thing, []).append({
        'x': round(loc.x, 3), 'y': round(loc.z, 3), 'z': round(MID - loc.y, 3), 'yaw': round(math.degrees(e.z), 2),
        'scale': [round(s, 4) for s in scale]})
    keep.setdefault(thing, ob)
for ob in neck:
    ob.data = ob.data.copy()
    ob.data.transform(ob.matrix_world)
    ob.matrix_world.identity()
with bpy.context.temp_override(active_object=neck[0], selected_editable_objects=neck):
    bpy.ops.object.join()
keep[PRE + 'szyja'] = neck[0]
place[PRE + 'szyja'] = [{'x': 0, 'y': 0, 'z': MID, 'yaw': 0, 'scale': [1, 1, 1]}]
place[PRE + 'tafla'][0]['y'] = 0
keep[PRE + 'tafla'].data.transform(keep[PRE + 'tafla'].matrix_world)  # the holder of the hall's lamps stands at 0
# the aurora's shaft from the hole in the vault down to the nest (a picture in v3's background, not a part of v3.glb)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=10, radius2=7.5, depth=74, end_fill_type='NOTHING', location=(0, 98, 55))
shaft = bpy.context.active_object
mat = bpy.data.materials.new('zorza')
mat.use_nodes = True
mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.78, 0.72, 1)
shaft.data.materials.append(mat)
keep[PRE + 'zorza'] = shaft
place[PRE + 'zorza'] = [{'x': 0, 'y': 55, 'z': MID - 98, 'yaw': 0, 'scale': [1, 1, 1]}]
for m in bpy.data.materials:  # the renders' ambient light, not the material's
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
    if not m.name.startswith(('ogien', 'oko')):
        for link in list(b['Emission Color'].links):
            m.node_tree.links.remove(link)
        b['Emission Color'].default_value, b['Emission Strength'].default_value = (0, 0, 0, 1), 0
for ob in [o for o in bpy.data.objects if o not in keep.values()]:
    bpy.data.objects.remove(ob)
for name, ob in keep.items():
    ob.name = ob.data.name = name
    ob.matrix_world.identity()
    ob.select_set(True)
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'v3a.glb'), use_selection=True, export_yup=True, export_format='GLB')
json.dump(place, open(os.path.join(HERE, 'v3a_ustawienie.json'), 'w'), indent=1)
tris = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in keep.items()}
print(len(keep), 'objects,', sum(map(len, place.values())), 'placements,', sum(tris[n] * len(p) for n, p in place.items()), 'tris')
for n, o in keep.items():
    v = [w.co for w in o.data.vertices]
    print(n, tris[n], [(round(min(c[i] for c in v), 1), round(max(c[i] for c in v), 1)) for i in range(3)], [m.name for m in o.data.materials])
