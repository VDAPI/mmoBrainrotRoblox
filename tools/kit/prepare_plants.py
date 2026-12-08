"""Prepares the CC0 Quaternius Stylized Nature MegaKit plants (glTF) for the asset kit (Data/Kit undergrowth slots):
like prepare_kit.py, but the kit's leaf and flower materials mix their texture with vertex colours (which Roblox does
not draw), so each material is rewired to its texture alone (colour and alpha) and the texture is cut to 1024 px and
embedded. A material without a texture (the grass blades: white texture tinted by vertex colour) is left plain: the
kit slot paints it (Data/Kit `paint`).

"C:/Program Files/.../blender.exe" -b --factory-startup --python-expr "import sys; sys.argv=['x', '<out_dir>',
    'name=path.gltf', ...]; exec(open('tools/kit/prepare_plants.py').read())"

Each `name=path` writes <out_dir>/<name>.fbx (the Assets.Kit model name, e.g. forest_fern_01). Leaves and petals keep
their alpha: tools/studio/sort_imports.luau sets AlphaMode.Transparency on the SurfaceAppearances of these models.
"""
import bpy, sys, os, mathutils

argv = sys.argv[1:]
out_dir = argv[0]
jobs = [a.split('=', 1) for a in argv[1:]]
os.makedirs(out_dir, exist_ok=True)
MAX_TEX = 1024


def clear():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.armatures):
        for x in list(coll):
            coll.remove(x)


def rewire(mat):
    """Texture colour straight into Base Color, its alpha into Alpha; the vertex-colour mix nodes go."""
    if not mat.use_nodes:
        return
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    tex = next((n for n in nodes if n.type == 'TEX_IMAGE'), None)
    if bsdf is None:
        return
    had_alpha = bsdf.inputs['Alpha'].is_linked
    for n in list(nodes):
        if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL', 'TEX_IMAGE'):
            nodes.remove(n)
    if tex is None:
        return
    img = tex.image
    if img and max(img.size) > MAX_TEX:
        img.scale(MAX_TEX, MAX_TEX)
        img.pack()
    links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if had_alpha:
        links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])


for name, path in jobs:
    clear()
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for m in bpy.data.materials:
        rewire(m)
    for o in bpy.data.objects:
        o.select_set(o.type == 'MESH')
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vs = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = mathutils.Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = mathutils.Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    shift = mathutils.Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for v in obj.data.vertices:
        v.co -= shift
    obj.name = name
    obj.data.name = name
    # FBX embeds only files on disk: write the (cut) textures next to the output first
    for img in bpy.data.images:
        if img.size[0] > 0 and img.source == 'FILE':
            tmp = os.path.join(out_dir, '_tex', f'{name}_{img.name}.png')
            os.makedirs(os.path.dirname(tmp), exist_ok=True)
            img.filepath_raw = tmp
            img.file_format = 'PNG'
            img.save()
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(out_dir, name + '.fbx'),
        use_selection=False,
        path_mode='COPY',
        embed_textures=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
    )
    print('KIT', name, len(obj.data.polygons), [round(x, 2) for x in (hi - lo)],
          [(m.name, [n.image.name for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]) for m in obj.data.materials])
