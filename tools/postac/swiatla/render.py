"""Review frames of a worn light on a dressed character: the pieces from pozy.luau (the game's own data and motion) in
Cycles, front and back, on a night or day ground. The ribbon is drawn as the game's Trail: a camera-facing strip.

    bpy-python -I render.py POSES.json OUTFIT.glb OUT_DIR PREFIX [--sky noc|dzien] [--view przod,tyl,gra] [--res 420x560]

Root frame of the game -> Blender: x right -> -x, y up -> z + 1 (the root's centre on body B), z back -> +y.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "tools", "faces"))
import face_blend as fb  # noqa: E402
import hair_preview as hp  # noqa: E402

AXES = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 1), (0, 0, 0, 1)))
SKIN, HAIR, HAIR_HEX = "#DDB08C", "hair_short", "#6A4428"
HEAD_Z = 2.54
SOLE_Z = -2.223
VIEWS = {"przod": (0, 0.16, 6.6), "tyl": (180, 0.16, 6.6), "gra": (150, 0.7, 14), "bok": (-65, 0.1, 3.2)}


def lin(hexa):
    return hp.hex_rgb(hexa)


def pose(p):
    x, y, z, pitch, yaw, roll = p
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Rotation(pitch, 4, "X")
            @ Matrix.Rotation(roll, 4, "Z"))


def material(name, color, kind, alpha, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Alpha"].default_value = 1 - alpha
    b.inputs["Roughness"].default_value = 0.15
    if kind == "Neon":
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = 1.5 * strength
    elif kind == "Glass":
        # Roblox glass is a flat tint; the ember inside is what lights it
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = 0.1 * strength
    return m


def head(with_hair):
    fb.PREVIEW_COLORS["skin"] = lin(SKIN)
    hair = lin(HAIR_HEX)
    fb.PREVIEW_COLORS["hair"], fb.PREVIEW_COLORS["hairdark"] = hair, hp.shade(hair, -0.3)
    fb.PREVIEW_COLORS["hairlight"] = hp.shade(hair, 0.15)
    fb.PREVIEW_IMAGES["mask_face"] = f"{REPO}/art/face/face_calm.png"
    fb.PREVIEW_DECALS["mask_brows"] = f"{REPO}/art/face/brows_1.png"
    objs = fb.build_kit()
    base = hp.head_only()
    base.data.materials.append(fb.material("skin", lin(SKIN), rough=0.55))
    keep = {"mask_face", "mask_brows"} | ({HAIR} if with_hair else set())
    m = Matrix.Translation((0, 0, HEAD_Z)) @ Matrix.Rotation(math.pi, 4, "Z")
    base.matrix_world = m
    for name, ob in objs.items():
        if name.split("-")[0] in keep:
            ob.matrix_world = m
        else:
            bpy.data.objects.remove(ob)


def character(glb, with_hair):
    bpy.ops.import_scene.gltf(filepath=glb)
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
        elif o.type == "MESH" and o.name.startswith("Body_"):
            for mat in o.data.materials:
                if mat and mat.name.startswith("B_Skin"):
                    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(SKIN), 1)
    head(with_hair)


def scene(sky, res):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 1
    sc.cycles.samples, sc.cycles.use_denoising = 32, True
    sc.cycles.transparent_max_bounces = 12
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    night = sky == "noc"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    # night: direction C, a navy evening (docs/wyglad/STYL.md)
    bg.inputs["Color"].default_value = (0.03, 0.045, 0.09, 1) if night else (0.5, 0.6, 0.75, 1)
    bg.inputs["Strength"].default_value = 1.0 if night else 0.9
    sc.world = world
    suns = (((0.5, -0.7, 0.8), (0.65, 0.75, 1), 0.9), ((-0.3, 1, 0.6), (0.5, 0.65, 1), 1.0))
    if not night:
        suns = (((0.55, -0.75, 0.9), (1, 0.95, 0.85), 3.4), ((0.2, 1, 0.5), (0.7, 0.8, 1), 1.6))
    for d, col, energy in suns:
        ob = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sc.collection.objects.link(ob)
        ob.data.energy, ob.data.color, ob.data.angle = energy, col, 0.05
        ob.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, SOLE_Z))
    ground = material("ground", (0.05, 0.06, 0.06) if night else (0.13, 0.17, 0.1), "", 0)
    ground.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    bpy.context.object.data.materials.append(ground)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def ribbon(points, tail, eye):
    """The Trail: from its newest point to its oldest, narrowing and fading."""
    pts = [AXES @ Vector(p) for p in points]
    verts, faces, shades = [], [], []
    far = 0.0
    for i, p in enumerate(pts):
        step = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        if i:
            far += (p - pts[i - 1]).length
        side = step.cross(eye - p)
        side = side.normalized() if side.length > 1e-6 else Vector((0, 0, 1))
        u = max(i / (len(pts) - 1), min(1, far / tail["most"]))
        w = tail["width"] / 2 * (1 - u)
        verts += [p + side * w, p - side * w]
        shades += [(1 - tail["alpha"]) * (1 - u)] * 2
        if i:
            k = 2 * i
            faces.append((k - 2, k - 1, k + 1, k))
    me = bpy.data.meshes.new("tail")
    me.from_pydata(verts, [], faces)
    col = me.color_attributes.new("a", "FLOAT_COLOR", "POINT")
    for i, a in enumerate(shades):
        col.data[i].color = (a, a, a, 1)
    m = material("tail", lin(tail["color"]), "Neon", 0, 0.35)
    nt = m.node_tree
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "a"
    nt.links.new(at.outputs["Fac"], nt.nodes["Principled BSDF"].inputs["Alpha"])
    me.materials.append(m)
    ob = bpy.data.objects.new("tail", me)
    ob.visible_shadow = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


def light(data, frame, eye):
    made = []
    for i, piece in enumerate(frame["pieces"]):
        at = pose(piece["pose"])
        for spec in data["parts"][i]:
            flare = 1 + data["flare"] * piece["glow"] if spec.get("glow") else 1
            turn = [math.radians(v) for v in spec.get("turn", (0, 0, 0))]
            local = (Matrix.Translation(spec.get("at", (0, 0, 0))) @ Matrix.Rotation(turn[1], 4, "Y")
                     @ Matrix.Rotation(turn[0], 4, "X") @ Matrix.Rotation(turn[2], 4, "Z"))
            if spec["shape"] == "ball":
                bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.5)
                bpy.ops.object.shade_smooth()
            else:
                bpy.ops.mesh.primitive_cube_add(size=1)
            ob = bpy.context.object
            ob.matrix_world = AXES @ at @ local @ Matrix.Diagonal((*[s * flare for s in spec["size"]], 1))
            ob.data.materials.append(material("p", lin(spec["color"]), spec["material"], spec.get("alpha", 0),
                                              1 + 1.2 * max(0, piece["glow"])))
            ob.visible_shadow = False
            made.append(ob)
        if data["tails"][i]:
            made.append(ribbon(piece["tail"], data["tails"][i], eye))
    lamp = data["light"]
    if lamp:
        ob = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
        ob.data.color = lin(data["colors"][int(lamp["color"]) - 1])
        ob.data.energy = 14 * lamp["brightness"] * lamp["range"]
        ob.data.shadow_soft_size = 0.5
        ob.data.use_shadow = False  # PointLight.Shadows = false
        ob.location = AXES @ Vector((0, 0, 0))
        bpy.context.scene.collection.objects.link(ob)
        made.append(ob)
    return made


def main():
    args = sys.argv[1:]
    poses, glb, out, prefix = args[:4]
    opt = dict(zip(args[4::2], args[5::2]))
    res = tuple(int(v) for v in opt.get("--res", "420x560").split("x"))
    data = json.load(open(poses))
    fb.clear()
    character(glb, opt.get("--hair", "1") == "1")
    cam = scene(opt.get("--sky", "noc"), res)
    os.makedirs(out, exist_ok=True)
    for frame in data["frames"]:
        for view in opt.get("--view", "przod,tyl").split(","):
            yaw, rise, reach = VIEWS[view]
            a = math.radians(yaw)
            d = Vector((math.sin(a) * math.cos(rise), -math.cos(a) * math.cos(rise), math.sin(rise)))
            target = Vector((0, 0, 0.55))
            if view == "gra":  # the player's camera: 35 studs away
                cam.data.type, cam.data.angle = "PERSP", math.radians(22)
                cam.location = target + d * 35
            else:
                cam.data.type, cam.data.ortho_scale = "ORTHO", reach
                cam.location = target + d * 20
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            made = light(data, frame, cam.location)
            bpy.context.scene.render.filepath = f"{out}/{prefix}_{view}_{frame['t']:05.2f}.png"
            bpy.ops.render.render(write_still=True)
            print("done", bpy.context.scene.render.filepath, flush=True)
            for ob in made:
                bpy.data.objects.remove(ob)


main()
