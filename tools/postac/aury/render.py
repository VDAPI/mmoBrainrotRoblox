"""Review frames of an aura on a dressed character: klatki.luau (the game's own data and motion) in Cycles. Only what the
engine draws, and no bloom:
  * a Beam of the ribbons = a strip turned as its attachments (FaceCamera off) with its texture from art/vfx, lit by
    nothing (LightInfluence 0), seen from both sides;
  * a ParticleEmitter layer = squares facing the camera (or lying on the ground, `flat`) with art/vfx's own texture,
    blended by LightEmission, born, moving, growing and fading as in Util/CosmeticLook.layerEmitter;
  * `--sky garderoba` = the wardrobe's viewport: the ribbons as the soft strokes of Vfx/PreviewRibbons.

    bpy-python -I render.py FRAMES.json OUTFIT.glb OUT_DIR PREFIX [--sky noc|dzien|garderoba] [--view przod,tyl,gra,garderoba]
        [--res 420x560] [--samples 24] [--run 1] [--zapas 1] [--niska 1]

--zapas 1 = before the upload of the ribbons' textures (their stand-in), --niska 1 = low quality.

Root frame of the game -> Blender: x right -> -x, y up -> z + 1 (the root's centre on body B), z back -> +y.
After tools/postac/swiatla/render.py (branch zespol/postac/swiatla-v1).
"""
import json
import math
import os
import random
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
HEAD_Z, SOLE_Z = 2.54, -2.223
SOLE = SOLE_Z - 1  # the soles in the root's frame (body B: HipHeight 2.22)
FEET, HEAD, ABOVE = -2.85, 2.9, 4.6  # Data/CosmeticStyles
SEGMENTS = 20  # of a Beam (Util/RibbonLook); 14 at low quality
LIT = {"noc": 0.3, "dzien": 1.0, "garderoba": 0.9}  # how bright the scene shows a thing lit by it (by eye)
# yaw, rise, what it shows (studs)
VIEWS = {"przod": (0, 0.28, 7.8), "tyl": (180, 0.28, 7.8), "gra": (165, 0.42, 35), "garderoba": (-28.6, 0.118, 13.89)}
SKY, STAND, RATE = "noc", False, 1.0


def lin(hexa):
    return hp.hex_rgb(hexa)


def flat(color, alpha, texture=None, emission=0.0):
    """An unlit surface: `alpha` = transparency, times the texture's."""
    m = bpy.data.materials.new("flat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    def math_node(op, a, b):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, float):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    value = nt.nodes.new("ShaderNodeValue")
    value.outputs[0].default_value = 1 - alpha
    cover = value.outputs[0]
    if texture:
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(texture, check_existing=True)
        img.image.colorspace_settings.name = "Non-Color"
        img.extension = "EXTEND"
        cover = math_node("MULTIPLY", cover, img.outputs["Alpha"])
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs[0].default_value = (*color, 1)
    nt.links.new(cover, emit.inputs[1])
    keep = math_node("SUBTRACT", 1.0, math_node("MULTIPLY", cover, 1.0 - emission))
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(keep, clear.inputs[0])
    both, out = nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emit.outputs[0], both.inputs[0])
    nt.links.new(clear.outputs[0], both.inputs[1])
    nt.links.new(both.outputs[0], out.inputs[0])
    return m


def show(verts, faces, mat, uvs=None):
    me = bpy.data.meshes.new("fx")
    me.from_pydata(verts, [], faces)
    if uvs:
        layer = me.uv_layers.new(name="uv")
        for loop in me.loops:
            layer.data[loop.index].uv = uvs[loop.vertex_index]
    me.materials.append(mat)
    ob = bpy.data.objects.new("fx", me)
    # nothing here lights or shades what is round it
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


def lit(color):
    return tuple(c * LIT[SKY] for c in color)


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


STRIDE = {"LeftUpperLeg": -38, "LeftLowerLeg": 28, "RightUpperLeg": 30, "RightLowerLeg": 48, "LeftUpperArm": 34,
          "RightUpperArm": -36, "LeftLowerArm": -40, "RightLowerArm": -50}


def character(glb, with_hair, run):
    bpy.ops.import_scene.gltf(filepath=glb)
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
        elif o.type == "MESH" and o.name.startswith("Body_"):
            for mat in o.data.materials:
                if mat and mat.name.startswith("B_Skin"):
                    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(SKIN), 1)
        elif o.type == "ARMATURE" and run:
            for name, angle in STRIDE.items():
                bone = o.pose.bones[name]
                bone.rotation_mode = "XYZ"
                bone.rotation_euler = (math.radians(angle), 0, 0)
    head(with_hair)


def scene(res, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 1
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.cycles.transparent_max_bounces = 64
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"  # flat colours come out as in the data
    night = SKY == "noc"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    # night: direction C, a navy evening (docs/wyglad/STYL.md)
    bg.inputs["Color"].default_value = (0.03, 0.045, 0.09, 1) if night else (0.5, 0.6, 0.75, 1)
    bg.inputs["Strength"].default_value = 1.0 if night else 0.9
    if SKY == "garderoba":  # a window of the interface: a flat colour behind, no ground
        path, mix, plain = (nt.nodes.new(f"ShaderNode{n}") for n in ("LightPath", "MixShader", "Background"))
        plain.inputs["Color"].default_value = (*lin("#1E2230"), 1)
        nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(bg.outputs[0], mix.inputs[1])
        nt.links.new(plain.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs[0])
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
    if SKY != "garderoba":
        bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, SOLE_Z))
        bpy.context.object.data.materials.append(ground(night))
    return cam


def ground(night):
    """Dark wet cobbles by night, grass by day: patches of three shades, so an aura is judged on a busy ground."""
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.95
    place = nt.nodes.new("ShaderNodeTexCoord")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    if night:
        cells, gaps = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexVoronoi")
        gaps.feature = "DISTANCE_TO_EDGE"
        mix = nt.nodes.new("ShaderNodeMixRGB")
        for n in (cells, gaps):
            n.inputs["Scale"].default_value = 1.1
            nt.links.new(place.outputs["Object"], n.inputs["Vector"])
        step = nt.nodes.new("ShaderNodeMath")
        step.operation = "LESS_THAN"
        step.inputs[1].default_value = 0.05
        nt.links.new(gaps.outputs["Distance"], step.inputs[0])
        nt.links.new(cells.outputs["Color"], ramp.inputs[0])
        nt.links.new(step.outputs[0], mix.inputs[0])
        nt.links.new(ramp.outputs[0], mix.inputs[1])
        mix.inputs[2].default_value = (0.015, 0.017, 0.022, 1)
        nt.links.new(mix.outputs[0], b.inputs["Base Color"])
        low, high = (0.035, 0.04, 0.05, 1), (0.085, 0.09, 0.105, 1)
    else:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.2, 8
        nt.links.new(place.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs[0])
        low, high = (0.05, 0.1, 0.03, 1), (0.16, 0.24, 0.08, 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 0.7
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = low, high
    return m


# --- the ribbons -----------------------------------------------------------------------------------------------------
def between(a, b, s):
    """RibbonMotion.between and the band's face there, in Blender's space."""
    n = 1 - s
    p = [Vector((a["x"], a["y"], a["z"])), Vector((a["x"] + a["dx"], a["y"] + a["dy"], a["z"] + a["dz"])),
         Vector((b["x"] - b["dx"], b["y"] - b["dy"], b["z"] - b["dz"])), Vector((b["x"], b["y"], b["z"]))]
    q = n ** 3 * p[0] + 3 * n * n * s * p[1] + 3 * n * s * s * p[2] + s ** 3 * p[3]
    face = [AXES.to_3x3() @ Vector((k["nx"], k["ny"], k["nz"])) for k in (a, b)]
    return AXES @ (q + Vector((0, SOLE, 0))), a["width"] + (b["width"] - a["width"]) * s, face[0].lerp(face[1], s).normalized()


def ribbons(data, frame, cam):
    eye, made = cam.location, []
    core, edge = lin(data["colors"][int(data["core"]) - 1]), lin(data["colors"][int(data["edge"]) - 1])
    if SKY == "garderoba":  # Vfx/PreviewRibbons: a decal of the glow on every stroke
        srgb = [tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)) for c in data["colors"]]
        dark, violet = srgb[int(data["core"]) - 1], srgb[int(data["edge"]) - 1]
        for s in frame["strokes"]:
            p = AXES @ Vector((s["x"], s["y"] + SOLE, s["z"]))
            p += (eye - p).normalized() * 0.06 * s["tone"]
            along, face = (AXES.to_3x3() @ Vector([s[k + c] for c in "xyz"]) for k in "dn")
            x, y = along * s["long"] / 2, along.cross(face) * s["wide"] / 2
            color = lin("#%02X%02X%02X" % tuple(round(255 * (a + (b - a) * s["tone"])) for a, b in zip(dark, violet)))
            made.append(show([p - x - y, p + x - y, p + x + y, p - x + y], [(0, 1, 2, 3)],
                             flat(color, 1 - s["seen"], f"{REPO}/art/vfx/glow.png"), [(0, 0), (1, 0), (1, 1), (0, 1)]))
        return made
    # the rim over the smoke; while the textures wait for their upload the soft band stands in, the violet one under
    own = not STAND
    looks = ((core, "shadow_body" if own else "trail_soft", 0.0, 1.0 if own else 2.0, 1.0),
             (edge, "shadow_rim" if own else "trail_soft", 0.04 if own else -0.04, 1.0 if own else 2.0, frame["rim"] * (1.0 if own else 0.6)))
    for color, texture, near, wider, seen in looks:
        for ribbon in frame["ribbons"]:
            for half in ribbon:
                verts, faces, uvs = [], [], []
                a, b = half["a"], half["b"]
                for k in range(SEGMENTS + 1):
                    s = k / SEGMENTS
                    p, w, f = between(a, b, s)
                    along = between(a, b, min(1, s + 1e-3))[0] - between(a, b, max(0, s - 1e-3))[0]
                    side = along.cross(f).normalized() * w * wider / 2 * half["side"]
                    p = p + (eye - p).normalized() * near  # ZOffset
                    n = len(verts)
                    verts += [p - side, p + side]
                    uvs += [(s, 1), (s, 0)]  # the outer edge of the picture is its bottom
                    if k:
                        faces.append((n - 2, n - 1, n + 1, n))
                made.append(show(verts, faces, flat(color, 1 - seen, f"{REPO}/art/vfx/{texture}.png"), uvs))
    return made


# --- the particles ---------------------------------------------------------------------------------------------------
def particles(data, t, cam):
    made = []
    rng = random.Random(7)
    right, up = (cam.matrix_world.to_3x3().col[i] for i in (0, 1))
    c1, c2 = (lin(c) for c in data["colors"])
    vx, vz = data["run"]
    for layer in data["layers"]:
        layer = dict(layer, rate=layer["rate"] * RATE)
        for n in range(int(layer["rate"] * layer["life"][1]) + 1):
            age = (n + rng.random()) / layer["rate"]
            life = rng.uniform(*layer["life"])
            if age >= life:
                continue
            u, a = age / life, rng.uniform(0, math.tau)
            speed = rng.uniform(layer["speed"] / 2, layer["speed"])
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            ring = layer.get("ring") or 0
            if layer["at"] == "shell":
                out = Vector((math.cos(a), 0, math.sin(a)))
                at, d = out * ring + Vector((0, rng.uniform(*layer["span"]), 0)), out
            elif layer["at"] == "core":
                at = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 0.5)))
            else:
                y = {"feet": SOLE + 0.03, "head": HEAD, "above": ABOVE}[layer["at"]]
                away = ring if layer.get("edge") else ring * math.sqrt(rng.random())
                at, d = Vector((math.cos(a) * away, y, math.sin(a) * away)), Vector((0, 1, 0))
            at = at + d * speed * age + Vector((0, layer["rise"] * age * age / 2, 0))
            if not layer.get("locked"):
                at -= Vector((vx, 0, vz)) * age
            size = layer["size"][0] + (layer["size"][1] - layer["size"][0]) * u
            first, last = layer["alpha"]
            fade = max(0, 1 - u / 0.15) * (1 if layer.get("flat") else 0.4)
            alpha = min(1, max(first + (last - first) * u, first + fade))
            color = c2 if layer["color"] == 2 else c1
            if layer["color"] == 3:
                color = tuple(p + (q - p) * u for p, q in zip(c1, c2))
            color = tuple(p * layer["light"] + q * (1 - layer["light"]) for p, q in zip(color, lit(color)))
            roll = rng.uniform(0, math.tau)
            x, y = (Vector((1, 0, 0)), Vector((0, 1, 0))) if layer.get("flat") else (right, up)
            sx = (x * math.cos(roll) + y * math.sin(roll)) * size / 2
            sy = (y * math.cos(roll) - x * math.sin(roll)) * size / 2
            p = AXES @ at
            if layer.get("flat"):
                p.z = SOLE_Z + 0.03 + 0.01 * rng.random()
            m = flat(color, alpha, f"{REPO}/art/vfx/{data['textures'][layer['texture']]}", layer["light"])
            made.append(show([p - sx - sy, p + sx - sy, p + sx + sy, p - sx + sy], [(0, 1, 2, 3)], m,
                             [(0, 0), (1, 0), (1, 1), (0, 1)]))
    return made


def main():
    global SKY, STAND, RATE, SEGMENTS
    frames, glb, out, prefix = sys.argv[1:5]
    opt = dict(zip(sys.argv[5::2], sys.argv[6::2]))
    SKY = opt.get("--sky", "noc")
    STAND = opt.get("--zapas") == "1"
    if opt.get("--niska") == "1":  # low quality: a third of the particles, coarser beams
        RATE, SEGMENTS = 1 / 3, 14
    data = json.load(open(frames))
    res = tuple(int(v) for v in opt.get("--res", "420x560").split("x"))
    fb.clear()
    character(glb, opt.get("--hair", "1") == "1", opt.get("--run") == "1")
    cam = scene(res, int(opt.get("--samples", 24)))
    os.makedirs(out, exist_ok=True)
    for frame in data["frames"]:
        for view in opt.get("--view", "przod").split(","):
            yaw, rise, reach = VIEWS[view]
            a = math.radians(yaw)
            d = Vector((math.sin(a) * math.cos(rise), -math.cos(a) * math.cos(rise), math.sin(rise)))
            cam.data.type, cam.data.sensor_fit = "PERSP", "VERTICAL"
            if view == "gra":  # the player's camera: 35 studs, 9 studs of its 70 degrees
                cam.data.angle_y = 2 * math.atan(4.6 / 35)
                cam.location = Vector((0, 0, 0.2)) + d * 35
            elif view == "garderoba":  # UI/Screens/Wardrobe
                cam.data.angle_y = math.radians(40)
                cam.location = Vector((0, 0, 1.2)) + d * reach
            else:
                cam.data.angle_y = 2 * math.atan(reach / 2 / 24)
                cam.location = Vector((0, 0, SOLE_Z + reach * 0.36)) + d * 24
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            bpy.context.view_layer.update()
            made = particles(data, frame["t"], cam) + ribbons(data, frame, cam)
            bpy.context.scene.render.filepath = f"{out}/{prefix}_{view}_{frame['t']:04.1f}.png"
            bpy.ops.render.render(write_still=True)
            print("done", bpy.context.scene.render.filepath, flush=True)
            for ob in made:
                bpy.data.objects.remove(ob)


main()
