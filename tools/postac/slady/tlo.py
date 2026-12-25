"""Plates for the trail frames (slad.py): a dressed character running over the ground, without its trail: Cycles, with the
distance of every pixel. The scene, the character and the stride are those of the auras (tools/postac/aury/tlo.py); the
ground is the busy one of tools/postac/aury/render.py (cobbles by night, grass by day). No bloom.

    bpy-python -I tlo.py OUT_DIR JOBS.json
JOBS: [{ "name", "glb", "hair": bool, "sky": "noc|dzien|snieg|garderoba", "view": VIEWS, "foot": "L|R|" (which leg is ahead) }]
Writes NAME.npz: rgb (linear), depth (studs, inf = nothing), cam (matrix), focal (pixels).
"""
import importlib.util
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "aury"))


def load(name, stop):
    """A module of ../aury without its last line, which runs it."""
    path = os.path.join(os.path.dirname(HERE), "aury", name)
    code = open(path, encoding="utf-8").read()
    guard = "if __name__ == \"__main__\":\n    "
    stop = guard + stop if code.rstrip().endswith(guard + stop) else stop
    assert code.rstrip().endswith(stop)
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, None))
    module.__file__ = path
    exec(compile(code.rstrip()[: -len(stop)], path, "exec"), module.__dict__)
    return module


aury, old = load("tlo.py", "main()"), load("render.py", "main()")
P1080 = 1080 / (2 * 35 * math.tan(math.radians(35)))  # pixels a stud at 35 studs, field of view 70, a 1080p screen
# yaw (180 = from behind), rise, distance, what it looks at (x, y back, z), pixels per stud there, size
VIEWS = {
    "gra": (180, 0.38, 35, (0, 5.2, -1.2), P1080, (400, 430)),
    "calosc": (180, 0.38, 35, (0, 7.5, -1.2), P1080, (640, 560)),  # the player's camera again, the whole trail
    "bok": (238, 0.38, 35, (0, 4.6, -1.0), P1080, (560, 330)),
    "blisko": (205, 0.30, 17, (0, 3.4, -1.0), 52, (760, 470)),
    "ikona": (203, 0.52, 17, (-0.25, 3.7, -2.0), 60, (512, 512)),
    "garderoba": (-math.degrees(0.5), math.atan(1.3 / 11), 11, (0, 0, 1.2), 370 / (2 * 11 * math.tan(math.radians(20))),
                  (330, 370)),
}
SWAP = {"Left": "Right", "Right": "Left"}


def snow():
    """Trodden snow by day, blue in its hollows: the hardest ground for a white trail."""
    m = bpy.data.materials.new("snow")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.9
    place, noise, ramp, bump = (nt.nodes.new(f"ShaderNode{n}") for n in ("TexCoord", "TexNoise", "ValToRGB", "Bump"))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.55, 9
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.5, 0.35
    nt.links.new(place.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs[0])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    ends = ramp.color_ramp.elements
    ends[0].position, ends[1].position = 0.32, 0.68
    ends[0].color, ends[1].color = (0.30, 0.38, 0.50, 1), (0.52, 0.58, 0.66, 1)
    return m


def main():
    out, jobs = sys.argv[1], json.load(open(sys.argv[2]))
    os.makedirs(out, exist_ok=True)
    stride = dict(aury.STRIDE)
    for job in jobs:
        if os.path.exists(f"{out}/{job['name']}.npz"):
            continue
        aury.fb.clear()
        for w in list(bpy.data.worlds):
            bpy.data.worlds.remove(w)
        aury.STRIDE.clear()
        for bone, deg in stride.items():
            side = next((s for s in SWAP if bone.startswith(s)), None)
            aury.STRIDE[SWAP[side] + bone[len(side):] if side and job.get("foot") == "R" else bone] = deg
        yaw, rise, far, look, scale, res = VIEWS[job["view"]]
        job["run"] = bool(job.get("foot"))
        aury.character(job)
        aury.scene(job, res)
        for ob in bpy.data.objects:
            if ob.type == "MESH" and ob.name.startswith("Plane"):
                ob.data.materials.clear()
                ob.data.materials.append(snow() if job["sky"] == "snieg" else old.ground(job["sky"] == "noc"))
        a = math.radians(yaw)
        d = Vector((math.sin(a) * math.cos(rise), -math.cos(a) * math.cos(rise), math.sin(rise)))
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        bpy.context.scene.collection.objects.link(cam)
        bpy.context.scene.camera = cam
        focal = scale * far
        cam.data.sensor_fit, cam.data.angle_y = "VERTICAL", 2 * math.atan(res[1] / 2 / focal)
        cam.location = Vector(look) + d * far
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
        eye, rot, back = m.translation, m.to_3x3(), m.inverted()
        depth = np.full((res[1], res[0]), np.inf, dtype=np.float32)
        for j in range(res[1]):
            for i in range(res[0]):
                ray = Vector((i + 0.5 - res[0] / 2, res[1] / 2 - j - 0.5, -focal))
                hit, where, *_ = bpy.context.scene.ray_cast(deps, eye, (rot @ ray).normalized())
                if hit:
                    depth[j, i] = -(back @ where).z
        np.savez_compressed(f"{out}/{job['name']}.npz", rgb=rgb, depth=depth, cam=np.array(m), focal=focal)
        print("plate", job["name"], flush=True)


main()
