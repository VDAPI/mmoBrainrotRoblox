"""Wardrobe icons of the worn lights (cosmetic kind "light"): the light's own model alone and large, transparent, with the soft
halo of whatever burns in it. Same tone and lights as the outfits' icons (render_postaci.py), 512 px.

    /path/to/bpy-python ikony_swiatel.py MODELS_DIR OUT_DIR [light_id ...]
        MODELS_DIR: the light_*.glb handed over for the game; OUT_DIR: the Graphics folder's tylko_2d/kosmetyki

The will-o'-wisps have no model: they are the plain parts of Data/CosmeticLights (wisp()), copied into WISP below.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

S = 512

# (size, colour, transparency, place, turn in degrees) of the four balls, game axes (y up)
WISP = [((0.25, 0.25, 0.25), "#FFE3A0", 0.0, (0, 0, 0), 0), ((0.22, 0.5, 0.22), "#E0CF8C", 0.4, (0, 0.14, 0.01), 0),
        ((0.32, 0.92, 0.32), "#B4B878", 0.35, (0, 0.26, 0.02), 0), ((0.14, 1, 0.14), "#ACB475", 0.4, (0, 0.38, 0.03), -2)]
# id: camera (yaw, pitch), halo colour, halo blur and strength, the burning meshes by a part of their name (colour, strength, transparency)
LIGHTS = {
    "light_latarnia": ((-28, 12), "#FFB45A", (30, 1.0), {"plomien": ("#FFE9B0", 1.6), "blask": ("#FFC870", 1.1), "zar": ("#E8812A", 0.8, 0.45), "szyby": ("#E8812A", 0.8, 0.8)}),
    "light_swiece": ((0, 6), "#FFB45A", (22, 1.0), {"plomien": ("#FFD283", 1.35)}),
    "light_now": ((-14, 8), "#BFD2FF", (34, 0.55), {"rabek": ("#C9D8FF", 1.0), "blysk": ("#E8F0FF", 1.2)}),
    "light_sfera": ((-18, 16), "#F2A650", (30, 0.9), {"zar": ("#F2A650", 0.9), "4_glow": ("#FFD48A", 1.5), "jadro": ("#FFF3D6", 1.8)}),
    "light_ogniki": ((0, 0), "#FFD98A", (30, 2.2), {}),
}
HIDE = ("__ref", "__up", "__fwd", "poswiata", "Icosphere")
# the pieces of a light put together: game places squeezed so the whole arc fills the square; a ring's own turn
CANDLES = {1: (-1.05, -0.62), 2: (-0.72, 0.28), 3: (0.0, 0.62), 4: (0.72, 0.28), 5: (1.05, -0.62)}
RINGS = {"1": 10, "2": 62, "3": 118, "4": 0}


def lin(h):
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def neon(name, color, strength=1.0, alpha=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    emit, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    emit.inputs[0].default_value, emit.inputs[1].default_value = (*lin(color), 1), strength
    if alpha:
        clear, mix, geo = (nt.nodes.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeNewGeometry"))
        keep = nt.nodes.new("ShaderNodeMath")  # front faces only, as Roblox draws them
        flip = nt.nodes.new("ShaderNodeMath")
        flip.operation, flip.inputs[0].default_value = "SUBTRACT", 1.0
        nt.links.new(geo.outputs["Backfacing"], flip.inputs[1])
        keep.operation, keep.inputs[1].default_value = "MULTIPLY", 1 - alpha
        nt.links.new(flip.outputs[0], keep.inputs[0])
        nt.links.new(keep.outputs[0], mix.inputs[0])
        nt.links.new(clear.outputs[0], mix.inputs[1])
        nt.links.new(emit.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
    else:
        nt.links.new(emit.outputs[0], out.inputs[0])
    return m


def wisps():
    made = []
    for x, z, k, lean in ((-0.62, -0.3, 0.85, 10), (0.58, -0.62, 0.7, -12), (0.12, 0.3, 1.0, 4)):
        at = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(lean), 4, "Y") @ Matrix.Scale(k, 4)
        for n, (size, color, alpha, place, turn) in enumerate(WISP):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=0.5)
            o = bpy.context.object
            bpy.ops.object.shade_smooth()
            o.matrix_world = (at @ Matrix.Translation((place[0], place[2] - 0.02 * n, place[1])) @ Matrix.Rotation(math.radians(turn), 4, "Y")
                              @ Matrix.Diagonal((size[0], size[2], size[1], 1)))
            o.data.materials.append(neon(f"wisp{n}", color, 1.15 if n else 4, alpha))
            made.append(o)
    return made, made[::4]  # the light comes from the embers


def model(path, light, burns):
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()
    glowing, solid = [], []
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        if any(h in o.name for h in HIDE):
            o.hide_render = True
            continue
        piece = o.name.split("_")[2] if len(o.name.split("_")) > 2 else ""
        if light == "light_swiece":
            x, z = CANDLES[int(piece)]
            o.matrix_world = Matrix.Translation((x - (int(piece) - 3) * 3, 0, z)) @ o.matrix_world
        elif light == "light_sfera":
            o.matrix_world = Matrix.Rotation(math.radians(RINGS[piece]), 4, "Z") @ o.matrix_world
        elif light == "light_now" and piece == "dzwonki":
            o.matrix_world = Matrix.Translation((-6, 0, 0)) @ o.matrix_world
        for key, look in burns.items():
            if key in o.name and "cien" not in o.name:
                o.data.materials.clear()
                o.data.materials.append(neon(key, *look))
                glowing.append(o)
                break
        solid.append(o)
    return solid, glowing


def scene():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 64, True
    sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_x = sc.render.resolution_y = S
    sc.render.film_transparent = True
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.55, 0.6, 0.68, 1), 0.85
    sc.world = world
    for d, col, energy in (((0.55, -0.75, 0.75), (0.9, 0.93, 1.0), 3.9), ((-1.0, -0.15, 0.25), (1.0, 0.7, 0.45), 1.8), ((0.2, 1.0, 0.5), (0.6, 0.7, 1.0), 2.6)):
        ob = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sc.collection.objects.link(ob)
        ob.data.energy, ob.data.color, ob.data.angle = energy, col, 0.05
        ob.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    sc.camera = cam
    return cam


def aim(cam, objs, yaw, pitch):
    """The whole light in the middle of the square, 88% of it."""
    yaw, pitch = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    turn = (-d).to_track_quat("-Z", "Y")
    bpy.context.view_layer.update()
    back = turn.to_matrix().inverted()
    pts = [back @ (o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    lo, hi = (Vector([f(p[k] for p in pts) for k in range(3)]) for f in (min, max))
    mid = turn.to_matrix() @ ((lo + hi) / 2)
    cam.data.ortho_scale = max(hi.x - lo.x, hi.y - lo.y) / 0.84
    cam.location, cam.rotation_euler = mid + d * 12, turn.to_euler()


def shoot(path):
    from PIL import Image

    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return Image.open(path).convert("RGBA")


def compose(light, full, glow, color, blur, strength):
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    out = Image.new("RGBA", (S, S), (*rgb, 0))
    mask = glow.getchannel("A")
    for width, k in ((blur * 1.9, 1.5), (blur * 0.6, 0.8)):
        halo = Image.new("RGBA", (S, S), (*rgb, 0))
        halo.putalpha(mask.filter(ImageFilter.GaussianBlur(width)).point(lambda v, k=k: min(200, int(v * k * strength))))
        out.alpha_composite(halo)
    edge = full.getchannel("A").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.2))
    ring = Image.new("RGBA", (S, S), (10, 8, 6, 0))
    ring.putalpha(edge.point(lambda v: int(v * 0.5)))
    if light != "light_ogniki":  # a rim would make a hard shell of a flame
        out.alpha_composite(ring)
    out.alpha_composite(full)
    near = Image.new("RGBA", (S, S), (*rgb, 0))  # the light falls over what stands in front of it too
    near.putalpha(mask.filter(ImageFilter.GaussianBlur(blur * 0.5)).point(lambda v: int(v * 0.3 * strength)))
    out.alpha_composite(near)
    fade = Image.new("L", (S, S), 0)  # the halo ends before the square does
    ImageDraw.Draw(fade).rounded_rectangle((26, 26, S - 27, S - 27), 90, fill=255)
    fade = ImageChops.lighter(fade.filter(ImageFilter.GaussianBlur(13)), full.getchannel("A"))
    out.putalpha(ImageChops.multiply(out.getchannel("A"), fade))
    for p in ((0, 0), (S - 1, 0), (0, S - 1), (S - 1, S - 1)):  # tools/icons/import_ui.py keeps the square
        out.putpixel(p, (250, 238, 214, 12))
    return out


def main():
    src, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    for light in sys.argv[3:] or LIGHTS:
        view, color, (blur, strength), burns = LIGHTS[light]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        solid, glowing = wisps() if light == "light_ogniki" else model(f"{src}/{light}.glb", light, burns)
        cam = scene()
        aim(cam, solid, *view)
        full = shoot(f"/tmp/{light}_full.png")
        for o in solid:
            o.hide_render = o not in glowing
        compose(light, full, shoot(f"/tmp/{light}_glow.png"), color, blur, strength).save(f"{out}/{light}.png", optimize=True)
        print("done", light, flush=True)


main()
