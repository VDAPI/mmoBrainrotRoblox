"""Review boards of the candles, from the exported GLB (Cycles).

    bpy-python -I render.py widoki  LIGHT.glb OUT.png
    bpy-python -I render.py postac  LIGHT.glb OUT.png OUTFIT.glb IRON_LORD.glb
    bpy-python -I render.py kamera  LIGHT.glb OUT.png OUTFIT.glb IRON_LORD.glb
    bpy-python -I render.py proba   LIGHT.glb OUT.png OUTFIT.glb          (small quick frames)
Root frame of the game -> Blender: x right -> -x, y up -> z + 1, z back -> +y.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../../.."))
sys.path[:0] = [HERE, os.path.join(REPO, "tools", "faces")]
import dane  # noqa: E402
import face_blend as fb  # noqa: E402
import hair_preview as hp  # noqa: E402

SKIN, HAIR_HEX, HEAD_Z, SOLE_Z = "#DDB08C", "#6A4428", 2.54, -2.223
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TMP = os.environ.get("TMPDIR", "/tmp") + f"/swiece_{os.getpid()}.png"


def head(hair):
    lin = hp.hex_rgb
    fb.PREVIEW_COLORS["skin"], h = lin(SKIN), lin(HAIR_HEX)
    fb.PREVIEW_COLORS["hair"], fb.PREVIEW_COLORS["hairdark"], fb.PREVIEW_COLORS["hairlight"] = h, hp.shade(h, -.3), hp.shade(h, .15)
    fb.PREVIEW_IMAGES["mask_face"] = f"{REPO}/art/face/face_calm.png"
    fb.PREVIEW_DECALS["mask_brows"] = f"{REPO}/art/face/brows_1.png"
    objs = fb.build_kit()
    base = hp.head_only()
    base.data.materials.append(fb.material("skin", lin(SKIN), rough=0.55))
    m = Matrix.Translation((0, 0, HEAD_Z)) @ Matrix.Rotation(math.pi, 4, "Z")
    base.matrix_world = m
    for name, ob in objs.items():
        if name.split("-")[0] in {"mask_face", "mask_brows"} | ({"hair_short"} if hair else set()):
            ob.matrix_world = m
        else:
            bpy.data.objects.remove(ob)


def character(glb, hair):
    bpy.ops.import_scene.gltf(filepath=glb)
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
        elif o.type == "MESH" and o.name.startswith("Body_"):
            for mt in o.data.materials:
                if mt and mt.name.startswith("B_Skin"):
                    mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*hp.hex_rgb(SKIN), 1)
    head(hair)


def candles(glb):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    roots = []
    for o in [o for o in bpy.data.objects if o not in before]:
        if "__" in o.name or o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
        elif o.type == "EMPTY":
            roots.append(o)
        elif "glow" not in o.name:
            # the game draws no back faces: neither do these frames
            nt = o.data.materials[0].node_tree
            end = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            if end.inputs["Surface"].links[0].from_node.type != "MIX_SHADER":
                mx, tr, geo = (nt.nodes.new(k) for k in ("ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeNewGeometry"))
                nt.links.new(geo.outputs["Backfacing"], mx.inputs[0])
                nt.links.new(end.inputs["Surface"].links[0].from_socket, mx.inputs[1])
                nt.links.new(tr.outputs[0], mx.inputs[2])
                nt.links.new(mx.outputs[0], end.inputs["Surface"])
        else:
            o.visible_shadow = False
            m = o.data.materials[0]
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Strength"].default_value = 1.0  # Neon: its own colour, whatever the light
            b.inputs["Base Color"].default_value = (0, 0, 0, 1)
            b.inputs["Specular IOR Level"].default_value = 0
    return sorted(roots, key=lambda o: o.name)


def place(roots, seats, t):
    for i, (o, seat) in enumerate(zip(roots, seats)):
        x, y, z, roll, glow = dane.pose(i, seat, t)
        o.rotation_mode = "QUATERNION"
        o.matrix_world = Matrix.Translation((-x, z, y + 1)) @ Matrix.Rotation(-roll, 4, "Y")
        for c in o.children:
            if "glow" in c.name:  # LightLook.glow: the part grows and shrinks round its own centre
                bb = [Vector(b) for b in c.bound_box]
                mid = (bb[0] + bb[6]) / 2
                s = 1 + 0.35 * glow
                c.matrix_parent_inverse = Matrix()
                c.matrix_basis = Matrix.Translation(mid * (1 - s)) @ Matrix.Scale(s, 4)


def lamp(seat):
    ob = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
    ob.data.color, ob.data.energy = hp.hex_rgb(dane.LIGHT), 14 * 1.4 * 10 * 0.55
    ob.data.shadow_soft_size, ob.data.use_shadow = 0.5, False
    ob.location = (-seat[0], seat[2], seat[1] + 1)
    bpy.context.scene.collection.objects.link(ob)


def scene(sky, ground=True, samples=48):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.cycles.transparent_max_bounces = 12
    sc.view_settings.view_transform = "Standard"
    night = sky == "noc"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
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
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=90, location=(0, 0, SOLE_Z))
        m = fb.material("ground", (0.05, 0.06, 0.06) if night else (0.13, 0.17, 0.1), rough=0.95)
        bpy.context.object.data.materials.append(m)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def shot(cam, res, yaw, rise, target, scale=None, reach=None, fov=None, crop=None):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    a, r = math.radians(yaw), math.radians(rise)
    d = Vector((math.sin(a) * math.cos(r), -math.cos(a) * math.cos(r), math.sin(r)))
    if scale:
        cam.data.type, cam.data.ortho_scale = "ORTHO", scale
        cam.location = Vector(target) + d * 20
    else:
        cam.data.type, cam.data.sensor_fit, cam.data.angle = "PERSP", "VERTICAL", math.radians(fov)
        cam.location = Vector(target) + d * reach
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.use_border = sc.render.use_crop_to_border = bool(crop)
    if crop:
        w, h = crop
        sc.render.border_min_x, sc.render.border_max_x = 0.5 - w / res[0] / 2, 0.5 + w / res[0] / 2
        sc.render.border_min_y, sc.render.border_max_y = 0.5 - h / res[1] / 2, 0.5 + h / res[1] / 2
    sc.render.filepath = TMP
    bpy.ops.render.render(write_still=True)
    return Image.open(TMP).convert("RGB").copy()


def board(cells, cols, path):
    font = ImageFont.truetype(FONT, 17)
    w, h = max(p.width for _, p in cells), max(p.height for _, p in cells)
    rows = -(-len(cells) // cols)
    img = Image.new("RGB", (cols * (w + 8) + 8, rows * (h + 34) + 8), (27, 29, 36))
    dr = ImageDraw.Draw(img)
    for i, (label, p) in enumerate(cells):
        x, y = 8 + i % cols * (w + 8), 8 + i // cols * (h + 34)
        img.paste(p, (x, y))
        dr.text((x + 5, y + h + 5), label, fill=(232, 228, 215), font=font)
    img.save(path)
    print("saved", path, img.size, flush=True)


def setup(sky, light, outfit=None, hair=True, t=0.6, samples=48):
    fb.clear()
    if outfit:
        character(outfit, hair)
    roots = candles(light)
    cam = scene(sky, bool(outfit), samples)
    seats = dane.seats(json.load(open(light.replace("_light_swiece.glb", "_pomiary.json")))["swiece"])
    if outfit:
        place(roots, seats, t)
        lamp(seats[2])
    return cam, roots, seats


def main():
    mode, light, out = sys.argv[1:4]
    outfits = sys.argv[4:]
    cells = []
    if mode == "widoki":
        cam, roots, _ = setup("dzien", light)
        bpy.context.scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.10, 0.12, 0.17, 1)
        for i, o in enumerate(roots):
            o.matrix_world = Matrix.Translation((i * 5, 0, 0))
        names = [("z przodu", 0, 8), ("z tyłu", 180, 8), ("z góry", 35, 42)]
        for label, yaw, rise in names:
            for i in range(5):
                cells.append((f"świeca {i + 1}, {label}", shot(cam, (380, 520), yaw, rise, (i * 5, 0, -0.06), scale=2.1)))
        board(cells, 5, out)
    elif mode == "odstepy":
        from mathutils.bvhtree import BVHTree
        rows = {}
        for glb in outfits:
            fb.clear()
            character(glb, not any(k in glb for k in ("lord", "mieszcz", "wedrow")))
            skip = ("Cage", "Att", "mask")
            trees = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])
                     for o in bpy.data.objects if o.type == "MESH" and not any(k in o.name for k in skip)]
            roots = candles(light)
            seats = dane.seats(json.load(open(light.replace("_light_swiece.glb", "_pomiary.json")))["swiece"])
            best = [9.0] * 5
            for t in range(0, 36, 3):
                place(roots, seats, t / 2)
                bpy.context.view_layer.update()
                for i, o in enumerate(roots):
                    for c in o.children:
                        for v in c.data.vertices:
                            for tree in trees:
                                best[i] = min(best[i], tree.find_nearest(c.matrix_world @ v.co)[3])
            rows[os.path.basename(glb)[:-4]] = [round(b, 2) for b in best]
            print(os.path.basename(glb), rows[os.path.basename(glb)[:-4]], flush=True)
        json.dump(rows, open(out, "w"), indent=1)
    elif mode == "postac":
        views = (("przód", 0, 6), ("3/4", 32, 14), ("tył", 180, 10), ("3/4 z tyłu", 215, 20))
        for sky in ("noc", "dzien"):
            cam, _, _ = setup(sky, light, outfits[0])
            cells += [(f"{ {'noc': 'noc', 'dzien': 'dzień'}[sky]}: {n}", shot(cam, (440, 580), y, r, (0, 0, 1.2), scale=7.8))
                      for n, y, r in views]
        cam, _, _ = setup("noc", light, outfits[1], hair=False)
        cells += [(f"Żelazny Lord: {n}", shot(cam, (440, 580), y, r, (0, 0, 1.2), scale=7.8)) for n, y, r in views]
        board(cells, 4, out)
    elif mode == "kamera":
        for sky, glb, hair, name in (("noc", outfits[0], True, "noc"), ("dzien", outfits[0], True, "dzień"),
                                     ("noc", outfits[1], False, "Żelazny Lord")):
            cam, _, _ = setup(sky, light, glb, hair, samples=96)
            for n, yaw in (("tył", 180), ("przód", 0)):
                p = shot(cam, (1920, 1080), yaw, 35, (0, 0, 0.8), reach=35, fov=70, crop=(300, 240))
                cells.append((f"{name}, {n}: 1x", p))
                cut = p.crop((75, 25, 225, 145))
                cells.append(("wycinek x2", cut.resize((300, 240), Image.NEAREST)))
        board(cells, 4, out)
    else:
        cam, _, _ = setup("noc", light, outfits[0], samples=24)
        for n, y, r in (("przód", 0, 6), ("tył", 180, 10), ("3/4", 32, 14)):
            cells.append((n, shot(cam, (420, 540), y, r, (0, 0, 1.2), scale=7.8)))
        for yaw in (180, 0):
            p = shot(cam, (1920, 1080), yaw, 35, (0, 0, 0.8), reach=35, fov=70, crop=(210, 270))
            cells.append(("gra x2", p.resize((420, 540), Image.NEAREST)))
        board(cells, 5, out)


main()
