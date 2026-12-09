"""Preview renders of the hairstyles (tools/faces/hair_kit.py) on the block head with a face, the torso and the
shoulders, from the front, three quarters, the side and the back (Cycles, denoised).

    python tools/faces/hair_preview.py --out <dir> [--face <composite face PNG>] [--hair <hex>] [--skin <hex>]
                                       hair_short hair_long ...

--onesided draws the back faces transparent, as Roblox does (a face listed the wrong way round shows).
<dir>/<group>.png per hairstyle (four views side by side). The face PNG is laid over the skin on the face mask as the
game does (make one with the iris already under the face).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_blend as fb  # noqa: E402
import face_kit  # noqa: E402
import headgeo as hg  # noqa: E402


def one_sided():
    """Draws every material from the front only, as Roblox draws a mesh: a face listed the wrong way round turns
    transparent (and the inside behind it shows, dark), which a two-sided Cycles render hides."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.get("one_sided"):
            continue
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out is None or not out.inputs["Surface"].links:
            continue
        link = out.inputs["Surface"].links[0]
        src = link.from_socket
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.remove(link)
        nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(clear.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        mat["one_sided"] = True


ONE_SIDED = False


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h):
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))


def shade(rgb, k):
    """The game's hair roles: towards white (k > 0) or black (k < 0), in sRGB like Color3:Lerp."""
    srgb = [c ** (1 / 2.2) for c in rgb]
    out = [c + (1 - c) * k if k > 0 else c * (1 + k) for c in srgb]
    return tuple(max(0.0, min(1.0, c)) ** 2.2 for c in out)


def head_only():
    m = hg.Mesh()
    nt, ns = 96, 64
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
    return fb.mesh_object("Head", m)


def body(skin_mat):
    tunic = fb.material("tunic", (0.16, 0.18, 0.24), rough=0.8)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.6 - 0.8))
    t = bpy.context.active_object
    t.scale = (2, 1, 1.6)
    t.data.materials.append(tunic)
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(side * 1.5, 0, -0.6 - 0.8))
        a = bpy.context.active_object
        a.scale = (1, 1, 1.6)
        a.data.materials.append(tunic)


def camera(name, loc, target, lens=50):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    return cam


# Data/FaceKit.TRANSPARENCY
SEE_THROUGH = {"beard_stubble": 0.45, "hair_warrior-cap_dark": 0.5}


def render(out_dir, groups, face_png=None, hair_hex="#5A3A24", skin_hex="#D6A57C", res=(340, 380), tall=False,
           close=False):
    from PIL import Image

    fb.clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 20
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.55, 0.62, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    sc.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(45), math.radians(12), math.radians(140))
    sc.collection.objects.link(sun)
    skin = hex_rgb(skin_hex)
    hair = hex_rgb(hair_hex)
    fb.PREVIEW_COLORS["skin"] = skin
    fb.PREVIEW_COLORS["hair"] = hair
    fb.PREVIEW_COLORS["hairdark"] = shade(hair, -0.3)
    fb.PREVIEW_COLORS["hairlight"] = shade(hair, 0.15)
    if face_png:
        fb.PREVIEW_IMAGES["mask_face"] = face_png
    brows = os.path.join(HERE, "..", "..", "art", "face", "brows_1.png")
    if os.path.exists(brows):
        fb.PREVIEW_DECALS["mask_brows"] = brows
    head = head_only()
    head.data.materials.append(fb.material("skin", skin, rough=0.55))
    body(None)
    objs = fb.build_kit()
    # the see-through pieces as the game wears them (Data/FaceKit.TRANSPARENCY, by group or by piece)
    for name, ob in objs.items():
        alpha = SEE_THROUGH.get(name, SEE_THROUGH.get(name.split("-")[0]))
        if alpha is not None and ob.data.materials:
            mat = ob.data.materials[0].copy()
            mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 1 - alpha
            ob.data.materials[0] = mat
    # the hair's roughness: a little sheen
    for mat in bpy.data.materials:
        if mat.name.startswith("role_hair"):
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Roughness"].default_value = 0.62
    target = (0, 0, -0.5) if tall else (0, 0, 0.05)
    dist = 6.0 if tall else 3.9
    if close:
        target, dist = (0, 0, -0.15), 2.4
    views = {
        "front": camera("front", (0, dist, 0.35), target),
        "three": camera("three", (dist * 0.64, dist * 0.74, 0.7), target),
        "side": camera("side", (dist, 0.2, 0.3), target),
        "back": camera("back", (-dist * 0.55, -dist * 0.82, 0.8), target),
    }
    os.makedirs(out_dir, exist_ok=True)
    for group in groups:
        shown = set(group.split("+")) | {"mask_face", "mask_brows"}
        for name, ob in objs.items():
            ob.hide_render = name.split("-")[0] not in shown
        tiles = []
        for vname, cam in views.items():
            sc.camera = cam
            path = os.path.join(out_dir, f"_{group}_{vname}.png")
            sc.render.filepath = path
            if ONE_SIDED:
                one_sided()
            bpy.ops.render.render(write_still=True)
            tiles.append(Image.open(path).convert("RGB"))
            os.remove(path)
        sheet = Image.new("RGB", (sum(t.width for t in tiles), tiles[0].height), "white")
        x = 0
        for t in tiles:
            sheet.paste(t, (x, 0))
            x += t.width
        sheet.save(os.path.join(out_dir, f"{group}.png"))
    print("rendered", len(groups))


if __name__ == "__main__":
    args = sys.argv[1:]
    out, face, hair, skin, tall, close = "/tmp/hair_out", None, "#5A3A24", "#D6A57C", False, False
    groups = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--out":
            out = args[i + 1]
            i += 2
        elif a == "--face":
            face = os.path.abspath(args[i + 1])
            i += 2
        elif a == "--hair":
            hair = args[i + 1]
            i += 2
        elif a == "--skin":
            skin = args[i + 1]
            i += 2
        elif a == "--tall":
            tall = True
            i += 1
        elif a == "--close":
            close = True
            i += 1
        elif a == "--onesided":
            ONE_SIDED = True
            i += 1
        else:
            groups.append(a)
            i += 1
    render(out, groups, face, hair, skin, tall=tall, close=close)
