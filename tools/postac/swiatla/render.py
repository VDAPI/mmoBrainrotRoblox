"""Review frames of a worn light on a dressed character: the pieces from pozy.luau (the game's own data and motion) in
Cycles, front and back, on a night or day ground. Only what the engine has, and no bloom (the game adds its own):
  * Neon = its flat colour, lit by nothing; with transparency a plain blend, front faces only (Roblox draws no back ones);
  * a halo (BillboardGui) = art/vfx's own texture on a square facing the camera, plain blend, lit by nothing;
  * a Trail = a strip facing the camera with its texture, blended by its LightEmission (0 = plain, 1 = added);
  * the PointLight: no shadows, fades to nothing at its Range, does not blow up close to it.
`--sky garderoba` = the wardrobe's viewport: no light, streaks in place of the ribbons (Vfx/PreviewFx).
`--view garderoba` = the wardrobe's own camera with a light on (12.1 studs, 330 x 370).

    bpy-python -I render.py POSES.json OUTFIT.glb OUT_DIR PREFIX [--sky noc|dzien|garderoba] [--view przod,tyl,gra]
        [--res 420x560] [--samples 32] [--bg "#1E2230"]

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
LAMP = 26.0  # strength of a PointLight of brightness 1; by eye, the engine's own is not measured
VIEWS = {"przod": (0, 0.16, 7.2), "tyl": (180, 0.16, 7.2), "gra": (150, 0.7, 14), "bok": (-65, 0.1, 3.2),
         "garderoba": (-math.degrees(0.5), math.atan(1.3 / 11), 12.1)}


BG = None  # --bg


def across(way, to):
    """LightMotion.across: a ribbon along `way` seen from the direction `to`."""
    if way.length < 1e-6 or to.length < 1e-6:
        return 0
    angle = math.degrees(math.acos(min(1, abs(way.normalized().dot(to.normalized())))))
    u = max(0, min(1, (angle - 20) / 20))
    return u * u * (3 - 2 * u)


def lin(hexa):
    return hp.hex_rgb(hexa)


def pose(p):
    x, y, z, pitch, yaw, roll = p
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Rotation(pitch, 4, "X")
            @ Matrix.Rotation(roll, 4, "Z"))


def material(name, color, kind="", alpha=0, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Alpha"].default_value = 1 - alpha
    b.inputs["Roughness"].default_value = 0.15
    if kind == "Glass":
        # Roblox glass is a flat tint; the ember inside is what lights it
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = 0.1 * strength
    return m


def flat(name, color, alpha, texture=None, emission=0.0, fade=False, double=False):
    """An unlit surface: `alpha` = transparency, times the texture's and (`fade`) the mesh's attribute "a"."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    def node(kind, **inputs):
        n = nt.nodes.new(kind)
        for key, value in inputs.items():
            n.inputs[int(key[1:])].default_value = value
        return n

    def times(a, b):
        n = node("ShaderNodeMath")
        n.operation = "MULTIPLY"
        nt.links.new(a, n.inputs[0])
        if isinstance(b, float):
            n.inputs[1].default_value = b
        else:
            nt.links.new(b, n.inputs[1])
        return n.outputs[0]

    value = node("ShaderNodeValue")
    value.outputs[0].default_value = 1 - alpha
    cover = value.outputs[0]
    if texture:
        img = node("ShaderNodeTexImage")
        img.image = bpy.data.images.load(texture, check_existing=True)
        img.image.colorspace_settings.name = "Non-Color"
        img.extension = "EXTEND"
        cover = times(cover, img.outputs["Alpha"])
    if fade:
        at = node("ShaderNodeAttribute")
        at.attribute_name = "a"
        cover = times(cover, at.outputs["Fac"])
    if not double:
        geo = node("ShaderNodeNewGeometry")
        front = node("ShaderNodeMath", _0=1.0)
        front.operation = "SUBTRACT"
        nt.links.new(geo.outputs["Backfacing"], front.inputs[1])
        cover = times(cover, front.outputs[0])
    emit = node("ShaderNodeEmission", _0=(*color, 1))
    nt.links.new(cover, emit.inputs[1])
    hide = times(cover, 1.0 - emission)
    keep = node("ShaderNodeMath", _0=1.0)
    keep.operation = "SUBTRACT"
    nt.links.new(hide, keep.inputs[1])
    clear = node("ShaderNodeBsdfTransparent")
    nt.links.new(keep.outputs[0], clear.inputs[0])
    both, out = node("ShaderNodeAddShader"), node("ShaderNodeOutputMaterial")
    nt.links.new(emit.outputs[0], both.inputs[0])
    nt.links.new(clear.outputs[0], both.inputs[1])
    nt.links.new(both.outputs[0], out.inputs[0])
    return m


def show(name, verts, faces, uvs, mat, shades=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="uv")
    for loop in me.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    if shades:
        col = me.color_attributes.new("a", "FLOAT_COLOR", "POINT")
        for i, a in enumerate(shades):
            col.data[i].color = (a, a, a, 1)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    camera_only(ob)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def camera_only(ob):
    """Neon, halos and ribbons light nothing round them in Roblox."""
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False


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


def scene(sky, res, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 1
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.cycles.transparent_max_bounces = 48
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"  # flat colours come out as in the data
    night = sky == "noc"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    if BG:  # a flat colour behind and no ground: a window of the interface
        nt = world.node_tree
        path, mix, plain = (nt.nodes.new(f"ShaderNode{n}") for n in ("LightPath", "MixShader", "Background"))
        plain.inputs["Color"].default_value = (*lin(BG), 1)
        nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(bg.outputs[0], mix.inputs[1])
        nt.links.new(plain.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs[0])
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
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    if BG:
        return cam
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, SOLE_Z))
    ground = material("ground", (0.05, 0.06, 0.06) if night else (0.13, 0.17, 0.1), "", 0)
    ground.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    bpy.context.object.data.materials.append(ground)
    return cam


def texture(data, key):
    return f"{REPO}/art/vfx/{data['textures'][key]}"


def ribbon(data, points, tail, cam, straight, way):
    """The Trail: from its newest point to its oldest, narrowing to `taper` and fading, cut at its MaxLength."""
    eye, axis = cam.location, cam.matrix_world.to_3x3().col[2]
    now = (AXES @ pose(points[0])).translation
    # LightMotion.straight (from pozy.luau) and .across, as Controllers/CosmeticFxController.ribbonShown
    shown = straight * across(AXES.to_3x3() @ Vector(way), eye - now if cam.data.type == "PERSP" else axis)
    if shown <= 0.05:
        return None
    pts = [AXES @ pose(p) @ Vector((0, tail.get("up", 0), 0)) for p in points]
    far = [0.0]
    for a, b in zip(pts, pts[1:]):
        far.append(far[-1] + (b - a).length)
    if far[-1] < 0.05:
        return None
    verts, faces, uvs, shades = [], [], [], []
    for i, p in enumerate(pts):
        step = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        side = step.cross(eye - p)
        side = side.normalized() if side.length > 1e-6 else Vector((0, 0, 1))
        u = max(i / (len(pts) - 1), min(1, far[i] / tail["most"]))
        near = data["tailIn"]  # CosmeticLook.addTail: the keypoints of WidthScale and Transparency
        rest = (u - near) / (1 - near)
        w = tail["width"] / 2 * (0.3 + 0.7 * u / near if u < near else 1 + (tail["taper"] - 1) * rest)
        verts += [p + side * w, p - side * w]
        uvs += [(far[i] / far[-1], 1), (far[i] / far[-1], 0)]
        shades += [u / near if u < near else 1 - rest] * 2
        if i:
            k = 2 * i
            faces.append((k - 2, k - 1, k + 1, k))
    m = flat("tail", lin(tail["color"]), 1 - (1 - tail["alpha"]) * shown, texture(data, tail["texture"]), data["emission"], True, True)
    return show("tail", verts, faces, uvs, m, shades)


def halo(data, spec, now, centre, cam):
    size, alpha = now
    if alpha >= 1:
        return None
    to = cam.location - centre if cam.data.type == "PERSP" else cam.matrix_world.to_3x3().col[2]
    rot = cam.matrix_world.to_3x3()
    at = centre + to.normalized() * spec["toward"] + rot.col[1] * spec.get("up", 0)
    x, y = rot.col[0] * size / 2, rot.col[1] * size / 2
    m = flat("halo", lin(spec["color"]), alpha, texture(data, spec["texture"]), double=True)
    return show("halo", [at - x - y, at + x - y, at + x + y, at - x + y], [(0, 1, 2, 3)],
                [(0, 0), (1, 0), (1, 1), (0, 1)], m)


def streak(data, now, tail, cam):
    """The preview's ribbon: one square along the way, its width across the camera's view (Vfx/PreviewFx)."""
    new, old = AXES @ Vector(now[:3]), AXES @ Vector(now[3:6])
    along, middle = new - old, (new + old) / 2
    to = cam.location - middle
    side = along.cross(to)
    cover = now[6] * across(along, to)
    if cover <= 0.01:
        return None
    y = side.normalized() * tail["width"] / 2
    m = flat("streak", lin(tail["color"]), 1 - cover * (1 - tail["alpha"]), texture(data, data["previewTail"]), double=True)
    return show("streak", [new - y, old - y, old + y, new + y], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], m)


def ball(matrix, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.5)
    bpy.ops.object.shade_smooth()
    ob = bpy.context.object
    ob.matrix_world = matrix
    ob.data.materials.append(mat)
    camera_only(ob)
    return ob


def point_light(lamp, color, at):
    """A PointLight: brightness times a smooth fade to 0 at the range, the same close to it (no inverse square)."""
    ob = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
    ob.data.color, ob.data.energy, ob.data.shadow_soft_size = color, 1, 0.1
    ob.data.use_shadow = False  # PointLight.Shadows = false
    ob.data.use_nodes = True
    nt = ob.data.node_tree
    emit = nt.nodes["Emission"]
    fall, path = nt.nodes.new("ShaderNodeLightFalloff"), nt.nodes.new("ShaderNodeLightPath")
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHSTEP"
    fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = 0, lamp["range"]
    fade.inputs["To Min"].default_value, fade.inputs["To Max"].default_value = 1, 0
    fall.inputs["Strength"].default_value = LAMP * lamp["brightness"]
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(path.outputs["Ray Length"], fade.inputs["Value"])
    nt.links.new(fall.outputs["Constant"], mul.inputs[0])
    nt.links.new(fade.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs[0], emit.inputs["Strength"])
    ob.location = at
    bpy.context.scene.collection.objects.link(ob)
    return ob


def light(data, frame, cam, preview):
    made = []
    for i, piece in enumerate(frame["pieces"]):
        at = pose(piece["pose"])
        for spec in data["parts"][i]:
            flare = 1 + spec.get("glow", 0) * piece["glow"]
            turn = [math.radians(v) for v in spec.get("turn", (0, 0, 0))]
            local = (Matrix.Translation(spec.get("at", (0, 0, 0))) @ Matrix.Rotation(turn[1], 4, "Y")
                     @ Matrix.Rotation(turn[0], 4, "X") @ Matrix.Rotation(turn[2], 4, "Z"))
            matrix = AXES @ at @ local @ Matrix.Diagonal((*[s * flare for s in spec["size"]], 1))
            if spec["material"] == "Neon":
                mat = flat("p", lin(spec["color"]), spec.get("alpha", 0))
            else:
                mat = material("p", lin(spec["color"]), spec["material"], spec.get("alpha", 0))
            if spec["shape"] == "ball":
                made.append(ball(matrix, mat))
            else:
                bpy.ops.mesh.primitive_cube_add(size=1)
                ob = bpy.context.object
                ob.matrix_world = matrix
                ob.data.materials.append(mat)
                ob.visible_shadow = False
                made.append(ob)
        centre = (AXES @ at).translation
        for spec, now in zip(data["halos"][i], piece["halos"]):
            made.append(halo(data, spec, now, centre, cam))
        if preview:
            made += [streak(data, now, t, cam) for now, t in zip(piece["streaks"], data["tails"][i])]
        else:
            made += [ribbon(data, p, t, cam, s, w)
                     for p, t, s, w in zip(piece["tails"], data["tails"][i], piece["straight"], piece["ways"])]
    lamp = data["light"]
    if lamp and not preview:
        on = lamp.get("on")
        at = AXES @ (pose(frame["pieces"][int(on) - 1]["pose"]).translation if on else Vector((0, 0, 0)))
        bright = dict(lamp)
        if on:  # LightLook.glow
            bright["brightness"] *= max(0, 1 + 0.5 * frame["pieces"][int(on) - 1]["glow"])
        made.append(point_light(bright, lin(data["colors"][int(lamp["color"]) - 1]), at))
    return [ob for ob in made if ob]


def place(view):
    """The camera of a view: the way to it, the point it looks at and its distance (an orthographic one: far off)."""
    yaw, rise, reach = VIEWS[view]
    a = math.radians(yaw)
    d = Vector((math.sin(a) * math.cos(rise), -math.cos(a) * math.cos(rise), math.sin(rise)))
    if view == "gra":  # the player's camera: 35 studs away
        return d, Vector((0, 0, 0.55)), 35
    if view == "garderoba":  # UI/Screens/Wardrobe: LIGHT_LOOK_AT, LIGHT_ORBIT
        return d, Vector((0, 0, 0.7)), reach / math.cos(rise)
    return d, Vector((0, 0, 0.55)), 2000


def main():
    if sys.argv[1] == "--eye":
        d, target, far = place(sys.argv[2])
        print(",".join(f"{v:.3f}" for v in AXES.inverted() @ (target + d * far)))
        return
    args = sys.argv[1:]
    poses, glb, out, prefix = args[:4]
    opt = dict(zip(args[4::2], args[5::2]))
    res = tuple(int(v) for v in opt.get("--res", "420x560").split("x"))
    data = json.load(open(poses))
    global BG
    BG = opt.get("--bg")
    fb.clear()
    character(glb, opt.get("--hair", "1") == "1")
    cam = scene(opt.get("--sky", "noc"), res, int(opt.get("--samples", 32)))
    os.makedirs(out, exist_ok=True)
    for frame in data["frames"]:
        for view in opt.get("--view", "przod,tyl").split(","):
            reach = VIEWS[view][2]
            d, target, far = place(view)
            if view == "gra":
                cam.data.type, cam.data.angle = "PERSP", math.radians(22)
                cam.location = target + d * far
            elif view == "garderoba":  # the vertical field of view
                cam.data.type, cam.data.sensor_fit, cam.data.angle_y = "PERSP", "VERTICAL", math.radians(40)
                cam.location = target + d * far
            else:
                cam.data.type, cam.data.ortho_scale = "ORTHO", reach
                cam.location = target + d * 20
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            bpy.context.view_layer.update()
            made = light(data, frame, cam, opt.get("--sky") == "garderoba")
            bpy.context.scene.render.filepath = f"{out}/{prefix}_{view}_{frame['t']:05.2f}.png"
            bpy.ops.render.render(write_still=True)
            print("done", bpy.context.scene.render.filepath, flush=True)
            for ob in made:
                bpy.data.objects.remove(ob)


main()
