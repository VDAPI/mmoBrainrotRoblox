"""Pictures of the spectral stag as the game would show it (run through build.py --render DIR): the exported FBX read
back, back faces cut, posed by Logic/QuadMotion (DIR/poses.json, from pozy.luau). ONLY=front,game,pose names picks some."""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "spectralStag"


def scene():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f"{HERE}/{NAME}.fbx")
    sc = bpy.context.scene
    ob = next(o for o in sc.objects if o.type == "MESH")
    arm = next(o for o in sc.objects if o.type == "ARMATURE")
    m = ob.data.materials[0]
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    link = out.inputs["Surface"].links[0].from_socket
    # Roblox draws front faces only
    geo, clear, mx = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mx.inputs[0])
    nt.links.new(link, mx.inputs[1])
    nt.links.new(clear.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    for n in nt.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Roughness"].default_value = 0.6
    bpy.ops.mesh.primitive_plane_add(size=400)
    ground = bpy.context.object
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    b = gm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.10, 0.11, 0.08, 1)
    b.inputs["Roughness"].default_value = 0.95
    ns, rm = gm.node_tree.nodes.new("ShaderNodeTexNoise"), gm.node_tree.nodes.new("ShaderNodeValToRGB")
    ns.inputs["Scale"].default_value = 220
    rm.color_ramp.elements[0].color, rm.color_ramp.elements[1].color = (0.055, 0.07, 0.045, 1), (0.16, 0.16, 0.12, 1)
    gm.node_tree.links.new(ns.outputs["Fac"], rm.inputs["Fac"])
    gm.node_tree.links.new(rm.outputs["Color"], b.inputs["Base Color"])
    ground.data.materials.append(gm)
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.52, 0.68, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.6, 0.03, (1, 0.96, 0.90)
    sun.rotation_euler = (math.radians(42), math.radians(18), math.radians(150))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    return bpy, sc, ob, arm, cam


def shot(bpy, sc, cam, path, eye, at, fov=35, size=(960, 720)):
    from mathutils import Vector
    e, a = Vector((eye[0], -eye[2], eye[1])), Vector((at[0], -at[2], at[1]))
    cam.location = e
    up = "Y"
    cam.rotation_euler = (a - e).to_track_quat("-Z", up).to_euler()
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = math.radians(fov)
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def pose(bpy, arm, state):
    """`state`: every bone's joint and turn in the model's axes (12 numbers: a 3 x 3 turn by rows, the place), as
    Logic/QuadPose leaves them."""
    from mathutils import Matrix
    B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # the game's frame -> Blender's
    inv = arm.matrix_world.inverted()
    for b in arm.data.bones:
        m = state["bones"][b.name]
        turn = B @ Matrix(((m[0], m[1], m[2], m[9]), (m[3], m[4], m[5], m[10]), (m[6], m[7], m[8], m[11]), (0, 0, 0, 1))) @ B.inverted()
        rest = arm.matrix_world @ b.matrix_local
        stand = Matrix.Translation(rest.to_translation()).inverted() @ rest
        arm.pose.bones[b.name].matrix = inv @ turn @ stand
        bpy.context.view_layer.update()


def figure(bpy, x, z):
    """A 5.2 stud player's stand-in for the scale."""
    m = bpy.data.materials.new("figure")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.16, 0.24, 1)
    out = []
    for at, size in (((0, 3.1, 0), (1.5, 1.9, 0.8)), ((-0.4, 1.1, 0), (0.6, 2.2, 0.6)), ((0.4, 1.1, 0), (0.6, 2.2, 0.6)), ((-1.0, 3.1, 0), (0.45, 1.9, 0.5)), ((1.0, 3.1, 0), (0.45, 1.9, 0.5)), ((0, 4.6, 0), (0.95, 1.05, 0.95))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + at[0], -z - at[2], at[1]))
        o = bpy.context.object
        o.scale = (size[0], size[2], size[1])
        o.data.materials.append(m)
        out.append(o)
    return out


def main(out):
    os.makedirs(out, exist_ok=True)
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    bpy, sc, ob, arm, cam = scene()
    c = (0, 4.4, -0.6)
    views = {
        "front": ((0, 5.2, -21), c, 30), "side": ((21, 5.2, -0.6), c, 30), "left": ((-21, 5.2, -0.6), c, 30), "back": ((0, 6.5, 20), c, 30),
        "threequarter": ((11.5, 8.0, -15.5), c, 30), "backquarter": ((-11, 9.5, 14), c, 30), "head": ((3.4, 7.2, -7.2), (0.2, 7.0, -2.4), 34),
        "crown": ((1.6, 9.6, -5.2), (0, 6.9, -2.4), 30),
        "flank": ((7.5, 5.2, -1.2), (0, 4.3, -0.1), 34),
    }
    for name, (eye, at, fov) in views.items():
        if not only or name in only:
            shot(bpy, sc, cam, f"{out}/{name}.png", eye, at, fov)
    if not only or "game" in only:
        # the player's camera (70 degrees across, 14 studs behind, a little above), the stag 9 studs before the player
        who = figure(bpy, 2.6, -9.5)
        shot(bpy, sc, cam, f"{out}/game.png", (3.6, 9.0, -23.0), (0.9, 3.6, -5.0), 50, (1280, 720))
        for o in who:
            bpy.data.objects.remove(o)
    path = f"{out}/poses.json"
    if not os.path.exists(path):
        return print("no poses.json: no posed pictures")
    states = json.load(open(path))
    c = (0, 3.9, -1.2)
    eyes = {"q": ((12.5, 7.5, -16.5), c, 32), "s": ((21, 4.6, -1.2), c, 32), "f": ((-5, 5.5, -21), c, 32), "l": ((-21, 4.6, -1.2), c, 32)}
    for name, state in states.items():
        if only and name not in only:
            continue
        pose(bpy, arm, state)
        for e in state["views"]:
            shot(bpy, sc, cam, f"{out}/pose_{name}_{e}.png", *eyes[e], (720, 600))
