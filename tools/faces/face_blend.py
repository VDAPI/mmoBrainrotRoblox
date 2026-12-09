"""Blender side of tools/faces/face_kit.py: meshes into objects, the GLB export and preview renders.

    python tools/faces/face_blend.py --out <dir>                                  (pip install bpy==5.3.1)
        -> <dir>/face_kit.glb and tools/faces/face_kit.json (then: python3 tools/faces/gen_pieces.py)
    python tools/faces/face_blend.py --out <dir> --render [group ...] [--image GROUP=PNG] [--decal GROUP=PNG]
        -> <dir>/<group>.png (front, three-quarter, side); "a+b" renders groups together; --image lays a PNG over
           a piece's skin colour (the face mask), --decal shows only its painted pixels in the hair colour (the
           brow strip), as the decals do in the game (tools/faces/make_face_art.py makes the images).
"""

import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_kit  # noqa: E402
import headgeo as hg  # noqa: E402

PREVIEW_COLORS = {
    "hair": (0.16, 0.09, 0.05),
    "hairdark": (0.09, 0.05, 0.03),
    "hairlight": (0.25, 0.15, 0.08),
    "skin": (0.62, 0.42, 0.3),
    "gold": (0.6, 0.45, 0.15),
    "silver": (0.6, 0.62, 0.65),
    "leather": (0.12, 0.07, 0.04),
    "cloth": (0.35, 0.08, 0.06),
    "gem": (0.1, 0.3, 0.8),
    "quill": (0.85, 0.82, 0.72),
    "tip": (0.15, 0.1, 0.07),
    "lens": (0.85, 0.92, 0.95),
    "paint": (0.75, 0.5, 0.15),
}


def mesh_object(name, m, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in m.verts], [], [tuple(f) for f in m.faces])
    if m.uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            layer.data[loop.index].uv = m.uvs[loop.vertex_index]
    me.validate(clean_customdata=False)
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def material(name, rgb, alpha=1.0, rough=0.7, metal=0.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def build_kit():
    """Every piece as an object (Blender axes as headgeo) plus the markers; returns {name: object}."""
    face_kit.PIECES.clear()
    face_kit.build_all()
    objs = {}
    for name, (m, role, anchor, smooth) in face_kit.PIECES.items():
        ob = mesh_object(name, m, smooth)
        image = PREVIEW_IMAGES.get(name.split("-")[0])
        decal = PREVIEW_DECALS.get(name.split("-")[0])
        if image and os.path.exists(image):
            ob.data.materials.append(image_material(name, image))
        elif decal and os.path.exists(decal):
            ob.data.materials.append(decal_material(name, decal, PREVIEW_COLORS["hair"]))
        else:
            ob.data.materials.append(material(f"role_{role}", PREVIEW_COLORS.get(role, (0.5, 0.5, 0.5))))
        objs[name] = ob
    return objs


PREVIEW_IMAGES = {}  # group -> PNG over the skin colour
PREVIEW_DECALS = {}  # group -> PNG whose painted pixels show in the hair colour (the rest see-through)


def image_material(name, path):
    """The image over the skin colour (as a decal on the mask in the game)."""
    mat = bpy.data.materials.new(f"img_{name}")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.5
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*PREVIEW_COLORS["skin"], 1)
    links.new(tex.outputs["Alpha"], mix.inputs["Factor"])
    links.new(tex.outputs["Color"], mix.inputs["B"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def decal_material(name, path, rgb):
    """Only the image's painted pixels, in `rgb` (a tinted decal on an invisible part in the game)."""
    mat = bpy.data.materials.new(f"decal_{name}")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = 0.6
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def markers():
    out = []
    for suffix, loc, size in (("__ref", (0, 0, 0), 1.0), ("__up", (0, 0, 2), 0.1), ("__fwd", (0, 2, 0), 0.1)):
        bpy.ops.mesh.primitive_cube_add(size=size, location=loc)
        ob = bpy.context.active_object
        ob.name = f"face_kit{suffix}"
        # Import 3D names the MeshPart after the mesh and its Model after the node: both carry the marker's name
        ob.data.name = ob.name
        out.append(ob)
    return out


# The most triangles one piece may have: the importer thins a mesh past it (Roblox takes 20k a mesh at most).
MAX_PIECE_TRIS = 8500


def export(out_dir):
    clear()
    objs = build_kit()
    over = []
    for name, (m, *_rest) in face_kit.PIECES.items():
        n = sum(len(f) - 2 for f in m.faces)
        if n > MAX_PIECE_TRIS:
            over.append(f"{name} {n}")
    if over:
        raise SystemExit("pieces over the triangle budget (split them): " + ", ".join(over))
    inward = [f"{n} {hg.inward_parts(m)}" for n, (m, *_rest) in face_kit.PIECES.items() if hg.inward_parts(m)]
    if inward:
        raise SystemExit("pieces with closed parts looking inwards (Roblox shows them hollow): " + ", ".join(inward))
    marks = markers()
    for ob in bpy.context.scene.objects:
        ob.select_set(True)
    path = os.path.join(out_dir, "face_kit.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="NONE", export_normals=True)
    info = {}
    tris = 0
    for name, (m, role, anchor, smooth) in face_kit.PIECES.items():
        group, _, part = name.partition("-")
        info[name] = {"group": group, "role": role, "anchor": anchor}
        tris += sum(len(f) - 2 for f in m.faces)
    with open(os.path.join(HERE, "face_kit.json"), "w") as f:
        json.dump(info, f, indent=1, sort_keys=True)
    print("exported", path, len(objs), "pieces", tris, "triangles", len(marks), "markers")


# ---------------------------------------------------------------------------------------------------------------
# preview


def head_mesh():
    """The block head (preview only) with a stand-in face (two eyes and a mouth)."""
    m = hg.Mesh()
    nt, ns = 64, 48
    rows = []
    for j in range(ns + 1):
        s = hg.S_END * j / ns
        row = []
        for i in range(nt):
            th = 2 * math.pi * i / nt
            p, _ = hg.surface(th, s, 0.0)
            row.append(m.add(p))
        rows.append(row)
    for j in range(ns):
        for i in range(nt):
            i2 = (i + 1) % nt
            m.face(rows[j][i], rows[j][i2], rows[j + 1][i2], rows[j + 1][i])
    head = mesh_object("Head", m)
    head.data.materials.append(material("skin", PREVIEW_COLORS["skin"], rough=0.5))
    # stand-in face: eyes and mouth
    for x in (-face_kit.EYE_X, face_kit.EYE_X):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(x, 0.57, face_kit.EYE_Z))
        e = bpy.context.active_object
        e.scale = (0.8, 0.4, 1.2)
        e.data.materials.append(material("ink", (0.02, 0.02, 0.02)))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.012, location=(0, 0.575, face_kit.MOUTH_Z + 0.06))
    mo = bpy.context.active_object
    mo.rotation_euler = (math.pi / 2, 0, 0)
    mo.scale = (1.2, 0.6, 1)
    mo.data.materials.append(material("ink", (0.02, 0.02, 0.02)))
    # torso and shoulders below the head (the block body; the head's bottom is at z = -0.6)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.6 - 0.8))
    t = bpy.context.active_object
    t.scale = (2, 1, 1.6)
    t.data.materials.append(material("tunic", (0.18, 0.2, 0.28)))
    return head


def camera(name, loc, target=(0, 0, -0.25), lens=55):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    return cam


def render(out_dir, groups):
    from PIL import Image

    clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12
    sc.cycles.use_denoising = False
    sc.render.resolution_x = 360
    sc.render.resolution_y = 400
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.66, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
    sc.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(150))
    sc.collection.objects.link(sun)
    head_mesh()
    objs = build_kit()
    views = {
        "front": camera("front", (0, 5.2, 0.0)),
        "three": camera("three", (3.2, 3.8, 0.6)),
        "side": camera("side", (5.2, 0.6, 0.1)),
    }
    os.makedirs(out_dir, exist_ok=True)
    sheets = []
    for group in groups:
        shown = set(group.split("+"))
        for name, ob in objs.items():
            ob.hide_render = name.split("-")[0] not in shown
        tiles = []
        for vname, cam in views.items():
            sc.camera = cam
            path = os.path.join(out_dir, f"_{group}_{vname}.png")
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            tiles.append(Image.open(path).convert("RGB"))
        sheet = Image.new("RGB", (sum(t.width for t in tiles), tiles[0].height), "white")
        x = 0
        for t in tiles:
            sheet.paste(t, (x, 0))
            x += t.width
        sp = os.path.join(out_dir, f"{group}.png")
        sheet.save(sp)
        sheets.append(sp)
        for vname in views:
            os.remove(os.path.join(out_dir, f"_{group}_{vname}.png"))
    print("rendered", len(sheets))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = os.path.join(HERE, "out")
    groups = None
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--out":
            out = args[i + 1]
            i += 2
        elif a in ("--image", "--decal"):
            group, _, path = args[i + 1].partition("=")
            (PREVIEW_IMAGES if a == "--image" else PREVIEW_DECALS)[group] = os.path.abspath(path)
            i += 2
        elif a == "--render":
            groups = []
            i += 1
        else:
            if groups is not None:
                groups.append(a)
            i += 1
    os.makedirs(out, exist_ok=True)
    if groups is not None:
        if not groups:
            face_kit.PIECES.clear()
            face_kit.build_all()
            groups = sorted({n.split("-")[0] for n in face_kit.PIECES})
        render(out, groups)
    else:
        export(out)
