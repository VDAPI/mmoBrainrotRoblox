"""Plates for the aura frames (aura.py): a dressed character without its aura, Cycles, with the distance of every pixel.
The scene is the one of the worn lights (tools/postac/swiatla/render.py): night of direction C, day, the wardrobe's
viewport (its own Ambient and LightDirection, no ground). No bloom.

    bpy-python -I tlo.py OUT_DIR JOBS.json
JOBS: [{ "name", "glb", "hair": bool, "sky": "noc|dzien|garderoba", "view", "run": bool,
         "ground": "#RRGGBB" (a colour of its own),
         "lamp": { "at": [x, y, z], "brightness", "range", "color": "#RRGGBB" } | null }]
Writes NAME.npz: rgb (linear), depth (studs, inf = nothing), cam (matrix), focal (pixels).
Root frame of the game -> Blender: x right -> -x, y up -> z + 1 (the root's centre on body B), z back -> +y.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "tools", "faces"))
import face_blend as fb  # noqa: E402
import hair_preview as hp  # noqa: E402

SKIN, HAIR, HAIR_HEX = "#DDB08C", "hair_short", "#6A4428"
HEAD_Z, SOLE_Z = 2.54, -2.223
LAMP = 26.0  # strength of a PointLight of brightness 1; by eye, as in swiatla/render.py
WALL = "#1E2230"  # behind the wardrobe's figure
# yaw (0 = from the front), rise, distance, target height, pixels per stud at the target, size
VIEWS = {
    "przod": (18, 0.13, 22, 0.35, 62, (420, 520)),
    "tyl": (188, 0.2, 22, 0.35, 62, (420, 520)),
    # the player's camera: 35 studs, field of view 70, a 1080p screen = 22 pixels a stud, cut out one to one
    "gra": (180, 0.38, 35, 0.2, 1080 / (2 * 35 * math.tan(math.radians(35))), (300, 260)),
    # UI/Screens/Wardrobe: 330 x 370, field of view 40, 11 studs, three quarters
    "garderoba": (-math.degrees(0.5), math.atan(1.3 / 11), 11, 1.2, 370 / (2 * 11 * math.tan(math.radians(20))), (330, 370)),
    # the level-up scenes (tools/postac/awans): the player's camera, 11 x 14 studs of it; the wardrobe with a level-up tried on
    "awans": (180, 0.38, 35, 2.75, 56, (616, 784)),
    "awans35": (180, math.radians(35), 35, 2.2, 56, (616, 784)),  # the same from 35 degrees up
    "awans_blisko": (180, math.radians(20), 14, 3.2, 62, (700, 700)),  # close behind the player
    "awans_garderoba": (-math.degrees(0.5), math.atan(1.3 / 11), 15.9, 3.17, 62, (576, 720)),
    "garderoba_tyl": (150, math.atan(1.3 / 11), 11, 1.2, 370 / (2 * 11 * math.tan(math.radians(20))), (330, 370)),
}
# a stride: bone -> degrees round the character's left-right axis (positive: forwards)
STRIDE = {"UpperTorso": 9, "LeftUpperLeg": 48, "LeftLowerLeg": -38, "RightUpperLeg": -30, "RightLowerLeg": -52,
          "RightFoot": -20, "LeftUpperArm": -42, "LeftLowerArm": 60, "RightUpperArm": 44, "RightLowerArm": 72}


def lin(hexa):
    return hp.hex_rgb(hexa)


def character(job):
    bpy.ops.import_scene.gltf(filepath=job["glb"])
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
        elif o.type == "MESH" and o.name.startswith("Body_"):
            for mat in o.data.materials:
                if mat and mat.name.startswith("B_Skin"):
                    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(SKIN), 1)
    follow = Matrix()
    if job.get("run"):
        for name, deg in STRIDE.items():
            bone = rig.pose.bones.get(name)
            if bone:
                bpy.context.view_layer.update()
                at = bone.matrix.translation.copy()
                turn = Matrix.Rotation(-math.radians(deg), 4, "X")
                bone.matrix = Matrix.Translation(at) @ turn @ Matrix.Translation(-at) @ bone.matrix
        bpy.context.view_layer.update()
        bone = rig.pose.bones["Head"]
        follow = bone.matrix @ bone.bone.matrix_local.inverted()
    fb.PREVIEW_COLORS["skin"] = lin(SKIN)
    hair = lin(HAIR_HEX)
    fb.PREVIEW_COLORS["hair"], fb.PREVIEW_COLORS["hairdark"] = hair, hp.shade(hair, -0.3)
    fb.PREVIEW_COLORS["hairlight"] = hp.shade(hair, 0.15)
    fb.PREVIEW_IMAGES["mask_face"] = f"{REPO}/art/face/face_calm.png"
    fb.PREVIEW_DECALS["mask_brows"] = f"{REPO}/art/face/brows_1.png"
    objs = fb.build_kit()
    base = hp.head_only()
    base.data.materials.append(fb.material("skin", lin(SKIN), rough=0.55))
    keep = {"mask_face", "mask_brows"} | ({HAIR} if job.get("hair", True) else set())
    m = follow @ Matrix.Translation((0, 0, HEAD_Z)) @ Matrix.Rotation(math.pi, 4, "Z")
    base.matrix_world = m
    for name, ob in objs.items():
        if name.split("-")[0] in keep:
            ob.matrix_world = m
        else:
            bpy.data.objects.remove(ob)


def sun(to, color, energy):
    ob = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    bpy.context.scene.collection.objects.link(ob)
    ob.data.energy, ob.data.color, ob.data.angle = energy, color, 0.05
    ob.rotation_euler = (-Vector(to)).to_track_quat("-Z", "Y").to_euler()


def lamp(spec):
    """A PointLight: no shadows, fades to nothing at its range, does not blow up close to it."""
    ob = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
    ob.data.color, ob.data.energy, ob.data.shadow_soft_size = lin(spec["color"]), 1, 0.1
    ob.data.use_shadow, ob.data.use_nodes = False, True
    nt = ob.data.node_tree
    fall, path = nt.nodes.new("ShaderNodeLightFalloff"), nt.nodes.new("ShaderNodeLightPath")
    fade, mul = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMath")
    fade.interpolation_type, mul.operation = "SMOOTHSTEP", "MULTIPLY"
    fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = 0, spec["range"]
    fade.inputs["To Min"].default_value, fade.inputs["To Max"].default_value = 1, 0
    fall.inputs["Strength"].default_value = LAMP * spec["brightness"]
    nt.links.new(path.outputs["Ray Length"], fade.inputs["Value"])
    nt.links.new(fall.outputs["Constant"], mul.inputs[0])
    nt.links.new(fade.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs[0], nt.nodes["Emission"].inputs["Strength"])
    x, y, z = spec["at"]
    ob.location = (-x, z, y + 1)
    bpy.context.scene.collection.objects.link(ob)


def scene(job, res):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 1
    sc.cycles.samples, sc.cycles.use_denoising = 24, True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    nt, bg = world.node_tree, world.node_tree.nodes["Background"]
    sc.world = world
    sky = job["sky"]
    if sky == "garderoba":
        path, mix, plain = (nt.nodes.new(f"ShaderNode{n}") for n in ("LightPath", "MixShader", "Background"))
        plain.inputs["Color"].default_value = (*lin(WALL), 1)
        nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(bg.outputs[0], mix.inputs[1])
        nt.links.new(plain.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs[0])
        bg.inputs["Color"].default_value = (0.63, 0.59, 0.55, 1)
        sun((-1, 1, 1), (1, 0.94, 0.86), 2.2)  # LightDirection (-1, -1, -1): from the right, above and behind
        return
    night = sky == "noc"
    bg.inputs["Color"].default_value = (0.03, 0.045, 0.09, 1) if night else (0.5, 0.6, 0.75, 1)
    bg.inputs["Strength"].default_value = 1.0 if night else 0.9
    suns = (((0.5, -0.7, 0.8), (0.65, 0.75, 1), 0.9), ((-0.3, 1, 0.6), (0.5, 0.65, 1), 1.0))
    if not night:
        suns = (((0.55, -0.75, 0.9), (1, 0.95, 0.85), 3.4), ((0.2, 1, 0.5), (0.7, 0.8, 1), 1.6))
    for spec in suns:
        sun(*spec)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, SOLE_Z))
    ground = bpy.data.materials.new("ground")
    ground.use_nodes = True
    b = ground.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.05, 0.06, 0.06, 1) if night else (0.13, 0.17, 0.1, 1)
    if job.get("ground"):
        b.inputs["Base Color"].default_value = (*lin(job["ground"]), 1)
    b.inputs["Roughness"].default_value = 0.95
    bpy.context.object.data.materials.append(ground)


def main():
    out, jobs = sys.argv[1], json.load(open(sys.argv[2]))
    os.makedirs(out, exist_ok=True)
    for job in jobs:
        if os.path.exists(f"{out}/{job['name']}.npz"):
            continue
        fb.clear()
        for w in list(bpy.data.worlds):
            bpy.data.worlds.remove(w)
        yaw, rise, far, height, scale, res = VIEWS[job["view"]]
        character(job)
        scene(job, res)
        if job.get("lamp"):
            lamp(job["lamp"])
        a = math.radians(yaw)
        d = Vector((math.sin(a) * math.cos(rise), -math.cos(a) * math.cos(rise), math.sin(rise)))
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        bpy.context.scene.collection.objects.link(cam)
        bpy.context.scene.camera = cam
        focal = scale * far
        cam.data.sensor_fit, cam.data.angle_y = "VERTICAL", 2 * math.atan(res[1] / 2 / focal)
        cam.location = Vector((0, 0, height)) + d * far
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        path = f"{out}/{job['name']}.png"
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        rgb = np.array(img.pixels[:], dtype=np.float32).reshape(res[1], res[0], 4)[::-1, :, :3]
        rgb = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        deps = bpy.context.evaluated_depsgraph_get()
        m = cam.matrix_world
        eye, rot = m.translation, m.to_3x3()
        depth = np.full((res[1], res[0]), np.inf, dtype=np.float32)
        for j in range(res[1]):
            for i in range(res[0]):
                ray = Vector((i + 0.5 - res[0] / 2, res[1] / 2 - j - 0.5, -focal))
                hit, where, *_ = bpy.context.scene.ray_cast(deps, eye, (rot @ ray).normalized())
                if hit:
                    depth[j, i] = -(m.inverted() @ where).z
        np.savez_compressed(f"{out}/{job['name']}.npz", rgb=rgb, depth=depth, cam=np.array(m), focal=focal)
        print("plate", job["name"], flush=True)


if __name__ == "__main__":
    main()
