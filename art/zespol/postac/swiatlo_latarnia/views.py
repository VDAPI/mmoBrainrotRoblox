"""Review boards of the Guide's Lantern from its GLB, on the character of tools/postac/swiatla/render.py (branch
zespol/postac/swiatla-v1 until it is on main; --tools DIR points at it).

    bpy-python -I views.py --glb LANTERN.glb --ver v2 --out DIR [--outfit OUTFIT.glb] [--only widoki,postac,gracz]
                           [--at -2.2,2.45,1.2] [--yaw -15] [--tag NAME]
    ... --only odstep --outfits A.glb,B.glb,... [--follow 0.9] [--tilt 24]
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
opt = dict(zip(sys.argv[1::2], sys.argv[2::2]))
TOOLS = opt.get("--tools", os.path.join(HERE, *[".."] * 4, "tools", "postac", "swiatla"))
R = {"__file__": os.path.join(TOOLS, "render.py"), "__name__": "light_render"}
src = open(R["__file__"]).read()
exec(compile(src[:src.rindex("\ndef main()")], R["__file__"], "exec"), R)
VER, OUT = opt["--ver"], opt["--out"]
AT = [float(v) for v in opt.get("--at", "-2.2,2.45,1.2").split(",")]
YAW = float(opt.get("--yaw", -15))
FOLLOW = float(opt.get("--follow", 0.9))
TMP = f"/tmp/lat/tmp_{VER}{opt.get('--tag', '')}"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def neon(name, color):
    """Neon = its flat colour, lit by nothing and lighting nothing (as the light renderer has it)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs[0].default_value = (*R["lin"](color), 1)
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def glass(name, color, alpha):
    """Roblox glass: a flat tint with a sharp highlight."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*R["lin"](color), 1)
    b.inputs["Alpha"].default_value, b.inputs["Roughness"].default_value = 1 - alpha, 0.12
    return m


def scene(sky, res):
    """The light renderer's scene (night = direction C), kept here: that one still changes."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 1
    sc.cycles.use_denoising, sc.cycles.transparent_max_bounces, sc.cycles.max_bounces = True, 24, 4
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"
    night = sky == "noc"
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.03, 0.045, 0.09, 1) if night else (0.5, 0.6, 0.75, 1)
    bg.inputs["Strength"].default_value = 1.0 if night else 0.75
    suns = (((0.5, -0.7, 0.8), (0.65, 0.75, 1), 0.9), ((-0.3, 1, 0.6), (0.5, 0.65, 1), 1.0))
    if not night:
        suns = (((0.55, -0.75, 0.9), (1, 0.95, 0.85), 2.6), ((0.2, 1, 0.5), (0.7, 0.8, 1), 1.4))
    for d, col, energy in suns:
        ob = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sc.collection.objects.link(ob)
        ob.data.energy, ob.data.color, ob.data.angle = energy, col, 0.05
        ob.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, R["SOLE_Z"]))
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.05, 0.06, 0.06, 1) if night else (0.13, 0.17, 0.1, 1)
    b.inputs["Roughness"].default_value = 0.95
    bpy.context.object.data.materials.append(m)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def one_sided(m):
    """The engine draws only a face's front: its back lets everything through."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    was = out.inputs[0].links[0].from_socket
    mix, tr, geo = (nt.nodes.new(f"ShaderNode{n}") for n in ("MixShader", "BsdfTransparent", "NewGeometry"))
    nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
    nt.links.new(was, mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])


def lantern(at, glow=0.0):
    """The GLB as the game shows it: the metal with its maps, the panes as Glass, the light and the flame as Neon."""
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=opt["--glb"])
    new = [o for o in bpy.data.objects if o not in old]
    look = {"latarnia_szyby": glass("szyby", "#FFB35C", 0.6), "latarnia_zar": neon("zar", "#D2742A"), "latarnia_blask": neon("blask", "#F2A04A"),
            "plomien_glow": neon("plomien", "#FFE2A0")}
    keep = []
    for o in new:
        if "__" in o.name or o.type != "MESH":
            bpy.data.objects.remove(o)
            continue
        base = o.name.split(".")[0]
        if base in look:
            o.data.materials.clear()
            o.data.materials.append(look[base])
        one_sided(o.data.materials[0])
        if base == "plomien_glow" and glow:
            c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
            for v in o.data.vertices:
                v.co = c + (v.co - c) * (1 + 0.35 * glow)
        o.visible_shadow = False
        if base in ("latarnia_zar", "latarnia_blask", "plomien_glow"):
            o.visible_diffuse = o.visible_glossy = False
        o.matrix_world = at @ o.matrix_world
        keep.append(o)
    return keep


def place():
    """On the root as Logic/LightMotion hangs it, a little into its swing."""
    x, y, z = AT
    p = (x, y, z, math.radians(1.5), math.radians(YAW), math.radians(4))
    # the GLB is imported Z up; the game's frame has Y up, -Z forward
    to_game = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return R["AXES"] @ R["pose"](p) @ to_game


def lamp(where, brightness=1.6, reach=11):
    """The PointLight (as in the light renderer): a smooth fade to nothing at its range, no inverse square, no shadows."""
    ob = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
    ob.data.color, ob.data.energy, ob.data.shadow_soft_size = R["lin"]("#FFB35C"), 1, 0.1
    ob.data.use_shadow, ob.data.use_nodes = False, True
    nt = ob.data.node_tree
    fall, path, fade, mul = (nt.nodes.new(f"ShaderNode{n}") for n in ("LightFalloff", "LightPath", "MapRange", "Math"))
    fade.interpolation_type, mul.operation = "SMOOTHSTEP", "MULTIPLY"
    for key, v in (("From Min", 0), ("From Max", reach), ("To Min", 1), ("To Max", 0)):
        fade.inputs[key].default_value = v
    fall.inputs["Strength"].default_value = 26 * brightness
    nt.links.new(path.outputs["Ray Length"], fade.inputs["Value"])
    nt.links.new(fall.outputs["Constant"], mul.inputs[0])
    nt.links.new(fade.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs[0], nt.nodes["Emission"].inputs["Strength"])
    ob.location = where
    bpy.context.scene.collection.objects.link(ob)


def shot(name, cam, d, target, ortho=None, res=None, samples=32):
    sc = bpy.context.scene
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    sc.cycles.samples = samples
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", ortho
        cam.location = target + d * 20
    else:
        cam.data.type, cam.data.sensor_fit, cam.data.angle = "PERSP", "VERTICAL", math.radians(70)
        cam.location = target + d * 35
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{TMP}/{name}.png"
    bpy.ops.render.render(write_still=True)
    return sc.render.filepath


def direction(yaw, rise):
    a, r = math.radians(yaw), math.radians(rise)
    return Vector((math.sin(a) * math.cos(r), -math.cos(a) * math.cos(r), math.sin(r)))


def board(path, cells, cols, title):
    """cells: (label, png); each cell as big as its picture's column."""
    f = ImageFont.truetype(FONT, 17)
    pics = [(t, Image.open(p).convert("RGB")) for t, p in cells]
    w, h = pics[0][1].size
    rows = -(-len(pics) // cols)
    im = Image.new("RGB", (cols * (w + 8) + 8, rows * (h + 32) + 44), (27, 29, 36))
    dr = ImageDraw.Draw(im)
    dr.text((14, 10), title, fill=(232, 228, 215), font=f)
    for i, (t, p) in enumerate(pics):
        x, y = 8 + i % cols * (w + 8), 40 + i // cols * (h + 32)
        im.paste(p, (x, y))
        dr.text((x + 6, y + h + 5), t, fill=(232, 228, 215), font=f)
    im.save(path)


def widoki():
    R["fb"].clear()
    cam = scene("dzien", (420, 520))
    bpy.data.objects.remove(bpy.data.objects["Plane"])
    sc = bpy.context.scene
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.34, 0.37, 0.42, 1), 0.9
    lantern(Matrix.Identity(4))
    t = Vector((0, 0, -0.55))
    cells = [(n, shot(f"w{i}", cam, direction(y, 4), t, 1.3, samples=48))
             for i, (n, y) in enumerate((("przód", 0), ("prawy bok", 90), ("tył (pęknięta szyba)", 180), ("lewy bok", 270)))]
    cells += [(n, shot(f"z{i}", cam, direction(y, r), t + Vector((0, 0, off)), s, samples=48)) for i, (n, y, r, s, off) in enumerate((
        ("jak z kamery gracza, 35 st.", 155, 35, 1.3, 0), ("zbliżenie: pęknięcie, rysy", 168, 12, 0.72, -0.05),
        ("zbliżenie: dach i okopcenie", 25, 42, 0.8, 0.28), ("zbliżenie: łańcuch i cokół", 205, -8, 0.72, -0.32)))]
    board(f"{OUT}/{VER}_widoki.png", cells, 4, f"Latarnia Przewodnika {VER}: 4 strony i zbliżenia (1,1 studa)")


def dressed(sky, res):
    R["fb"].clear()
    R["character"](opt["--outfit"], opt.get("--hair", "1") == "1")
    cam = scene(sky, res)
    lantern(place())
    lamp(place().translation)
    return cam


def postac():
    cells = []
    for sky, label in (("noc", "noc"), ("dzien", "dzień")):
        cam = dressed(sky, (460, 560))
        t = Vector((0.25, 0, 0.7))
        for n, y, r in (("przód", 0, 9), ("3/4 przód", 40, 9), ("tył", 180, 9), ("3/4 tył", 145, 20)):
            cells.append((f"{label}, {n}", shot(f"p_{sky}_{y}", cam, direction(y, r), t, 6.6)))
    board(f"{OUT}/{VER}_na_postaci{opt.get('--tag', '')}.png", cells, 4,
          f"Latarnia Przewodnika {VER}: za lewym barkiem, bez cząsteczek i poświaty gry (bloom)")


def cobbles(night):
    g = bpy.data.objects["Plane"]
    m = g.data.materials[0]
    nt = m.node_tree
    vor, ramp, tc = (nt.nodes.new(f"ShaderNode{n}") for n in ("TexVoronoi", "ValToRGB", "TexCoord"))
    vor.feature, vor.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 0.45
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    e = ramp.color_ramp.elements
    e[0].color, e[1].position = (0.03, 0.03, 0.034, 1), 0.06
    e[1].color = (0.075, 0.073, 0.07, 1) if night else (0.2, 0.19, 0.18, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])


def gracz():
    f = ImageFont.truetype(FONT, 15)
    ims = []
    for sky, label in (("noc", "noc"), ("dzien", "dzień")):
        cam = dressed(sky, (1280, 720))
        cobbles(sky == "noc")
        im = Image.open(shot(f"g_{sky}", cam, direction(160, 35), Vector((0, 0, 1.0)), samples=40)).convert("RGB")
        cut = im.crop((560, 285, 720, 435)).resize((320, 300), Image.LANCZOS)
        im.paste(cut, (950, 10))
        dr = ImageDraw.Draw(im)
        dr.rectangle((949, 9, 1270, 310), outline=(230, 230, 230))
        dr.text((952, 314), "wycinek x2", fill=(235, 235, 235), font=f)
        dr.text((12, 10), f"{VER}, {label}: kamera gracza 1x (FOV 70, 35 studów, 35 st.)", fill=(235, 235, 235), font=f)
        ims.append(im)
    out = Image.new("RGB", (1280, 1448), (27, 29, 36))
    out.paste(ims[0], (0, 0))
    out.paste(ims[1], (0, 728))
    out.save(f"{OUT}/{VER}_kamera_gracza{opt.get('--tag', '')}.png")


RUN_POSES = {
    # degrees about the figure's own axes: x + = a hanging limb swings back, a trunk leans forward; z = a twist
    "spoczynek": {},
    "bieg, lewa reka z tylu": {"UpperTorso": (12, 12), "LeftUpperArm": (48, 0), "LeftLowerArm": (-75, 0), "RightUpperArm": (-45, 0),
                               "RightLowerArm": (-85, 0), "LeftUpperLeg": (-55, 0), "LeftLowerLeg": (60, 0), "RightUpperLeg": (32, 0),
                               "RightLowerLeg": (35, 0)},
    "bieg, lewa reka z przodu": {"UpperTorso": (12, -12), "RightUpperArm": (48, 0), "RightLowerArm": (-75, 0), "LeftUpperArm": (-45, 0),
                                 "LeftLowerArm": (-85, 0), "RightUpperLeg": (-55, 0), "RightLowerLeg": (60, 0), "LeftUpperLeg": (32, 0),
                                 "LeftLowerLeg": (35, 0)},
}
LOOSE = ("Cape", "Cape1", "ScarfTailL", "ScarfTailR", "TurbanTailL", "HoodTail", "Lantern")  # stream back in a run


def set_pose(arm, pose, stream):
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    turns = dict(pose)
    if stream:
        turns.update({n: (stream, 0) for n in LOOSE if n in arm.pose.bones})
    for name, (x, z) in turns.items():
        rest = arm.data.bones[name].matrix_local.to_3x3()
        turn = rest.inverted() @ (Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(x), 3, "X")) @ rest
        arm.pose.bones[name].matrix_basis = turn.to_4x4()
    bpy.context.view_layer.update()


def hangs(vx=0.0, vz=0.0):
    """Every extreme of Logic/LightMotion.at for light_latarnia (bob 0.14, angle 5, follow 0.9, tilt 24) at this speed, a share
    of the full run in the character's own frame (z back)."""
    x, y, z = AT
    yaw, tilt = math.radians(YAW), math.radians(float(opt.get("--tilt", 24)))
    lx, lz = vx * math.cos(yaw) - vz * math.sin(yaw), vx * math.sin(yaw) + vz * math.cos(yaw)
    to_game = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    for bob in (-0.14, 0, 0.14):
        for roll in (-5, 0, 5):
            for pitch in (-2.25, 0, 2.25):
                p = (x - vx * FOLLOW, y + bob, z - vz * FOLLOW, math.radians(pitch) + lz * tilt, yaw, math.radians(roll) - lx * tilt)
                yield R["AXES"] @ R["pose"](p) @ to_game


def odstep():
    """The nearest the lantern comes to each outfit over its whole swing: at rest, and in both halves of a run stride with
    the capes and tails hanging (0) or streaming (30 deg), the player running ahead, sideways (shift lock) or back."""
    import json
    import numpy as np
    from mathutils.bvhtree import BVHTree
    moves = {"stoi": (0, 0), "bieg w przod": (0, -1), "bokiem w lewo": (-1, 0), "bokiem w prawo": (1, 0), "tylem": (0, 1)}
    rep = {}
    for path in opt["--outfits"].split(","):
        R["fb"].clear()
        lamp_v, lamp_f = [], []
        for o in lantern(Matrix.Identity(4)):
            n = len(lamp_v)
            lamp_v += [v.co.copy() for v in o.data.vertices]
            lamp_f += [tuple(n + i for i in f.vertices) for f in o.data.polygons]
        ltree = BVHTree.FromPolygons(lamp_v, lamp_f)
        R["fb"].clear()
        bpy.ops.import_scene.gltf(filepath=path)
        arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        row = {m: (9.0, None) for m in moves}
        for name, pose in RUN_POSES.items():
            for stream in ((0,) if not pose else (0, 30)):
                set_pose(arm, pose, stream)
                dg = bpy.context.evaluated_depsgraph_get()
                vs, fs = [], []
                for o in bpy.data.objects:
                    if o.type == "MESH" and not o.name.startswith("Icosphere"):
                        me = o.evaluated_get(dg).to_mesh()
                        n = len(vs)
                        vs += [o.matrix_world @ v.co for v in me.vertices]
                        fs += [tuple(n + i for i in f.vertices) for f in me.polygons]
                tree = BVHTree.FromPolygons(vs, fs)
                pts = np.array(vs)
                for move, v in moves.items():
                    if (move == "stoi") != (not pose):
                        continue
                    for m in hangs(*v):
                        near = [(tree.find_nearest(m @ q)[3], m @ q) for q in lamp_v]
                        d, q = min(near, key=lambda e: e[0])
                        # and the outfit's own points against the lantern's big flat faces
                        c = m @ Vector((0, 0, -0.55))
                        close = pts[np.linalg.norm(pts - np.array(c), axis=1) < 0.72 + d]
                        back = m.inverted()
                        for o_ in close:
                            e = ltree.find_nearest(back @ Vector(o_))[3]
                            if e < d:
                                d, q = e, Vector(o_)
                        if tree.overlap(BVHTree.FromPolygons([m @ w for w in lamp_v], lamp_f)):
                            d = 0.0
                        if d < row[move][0]:
                            row[move] = (d, [name, stream, [round(w, 2) for w in q]])
        rep[os.path.basename(path)[:-4]] = {m: {"odstep": round(d, 3), "przy": w} for m, (d, w) in row.items()}
        print("odstep", os.path.basename(path), {m: round(d, 3) for m, (d, _) in row.items()}, flush=True)
    json.dump(rep, open(f"{OUT}/{VER}_odstepy{opt.get('--tag', '')}.json", "w"), indent=1, ensure_ascii=False)


def zakon():
    """Next to the Order of the Lamp's own lantern (--outfit = its GLB): the two must not be taken for each other."""
    cam = dressed("dzien", (560, 640))
    t = Vector((0, 0, 1.0))
    cells = [(n, shot(f"l_{y}", cam, direction(y, r), t, 7.2)) for n, y, r in
             (("przód", 0, 6), ("tył", 180, 6), ("z góry, 35 st.", 160, 35))]
    board(f"{OUT}/{VER}_obok_zakonu_lampy.png", cells, 3, f"Latarnia Przewodnika {VER} na stroju Zakonu Lampy")


os.makedirs(TMP, exist_ok=True)
for name in opt.get("--only", "widoki,postac,gracz").split(","):
    {"widoki": widoki, "postac": postac, "gracz": gracz, "odstep": odstep, "zakon": zakon}[name]()
    print("done", name, flush=True)
