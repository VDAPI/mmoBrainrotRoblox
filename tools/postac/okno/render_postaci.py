"""Renders the outfits on body B WITH the game's head: a hairstyle, brows and a face of the character creator (the kits
of tools/faces), transparent, from their game GLB / FBX. One placeholder look for every outfit, so no icon has a bare head.

    /path/to/bpy-python render_postaci.py OUT_DIR [--res 680x1000] [--view 34,przod,tyl,gest] [id ...]
    ... --light POSES.json    the worn light round the figure, one picture per moment: <id>_light_<t>.png, and the light
                              alone, thicker and with the figure cut out of it, for its tile: <id>_lighticon_<t>.png
                              (POSES: tools/postac/swiatla/pozy.luau of the worn lights, whose render.py it uses; both as of 99f523298)

Same camera, lights and tone as the review sheets (tools/postac/stroje/*_kit.py setup_scene / shoot). Outfits whose hat
covers the hair (`hidesHair` in the game) get no hairstyle. The source of the wardrobe icons (ikony.py).
"""
import glob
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

SRC = "/mnt/project-files/zespol/postac"
FBX = f"{SRC}/do_wgrania/postac-R02"
# id: newest approved GLB
GLB = {
    "kaplan_switu": "R02/kaplan_switu/v4", "straznik_lasu": "R02/straznik_lasu/v3",
    "rycerz_zmierzchu": "R03/rycerz_zmierzchu/v5", "mag_szronu": "R03/mag_szronu/v4",
    "zakon_lampy": "R03/zakon_lampy/v5", "lowca_nocy": "R03/lowca_nocy/v3",
    "najemnik_polnocy": "R04/najemnik_polnocy/v6", "popielny_arcymag": "R04/popielny_arcymag/v4",
    "wyrocznia": "R04/wyrocznia/v4", "wydmowy_biegacz": "R04/wydmowy_biegacz/v3",
    "zelazny_lord": "R05/zelazny_lord/v3", "uczen_akademii": "R05/uczen_akademii/v2",
    "tropiciel": "R05/tropiciel/v3", "pielgrzym": "R05/pielgrzym/v7",
    "mieszczanin": "R06/mieszczanin/v3", "szlachcic": "R06/szlachcic/v3",
    "wedrowiec": "R06/wedrowiec/v4", "zimowe_swieto": "R06/zimowe_swieto/v3",
    "baza_wojownik": "R10/baza_wojownik/v5", "baza_mag": "R10/baza_mag/v5",
    "baza_kaplan": "R10/baza_kaplan/v5", "baza_lowca": "R10/baza_lowca/v3",
    "pan_choragwi": "R11/pan_choragwi/v3", "pogromca": "R11/pogromca/v3", "straz_switu": "R11/straz_switu/v4",
    "wilcza_skora": "R11/wilcza_skora/v4", "czarnoksieznik": "R12/czarnoksieznik/v3", "gwiezdny_mag": "R12/gwiezdny_mag/v3",
    "druid_jesieni": "R13/druid_jesieni/v3", "cien": "R13/cien/v3", "hrabia": "R13/hrabia/v3",
    "wladca_nocy": "R13/wladca_nocy/v3", "wedrowiec_zmierzchu": "R13/wedrowiec_zmierzchu/v3",
    "gwiezdna_suknia": "R13/gwiezdna_suknia/v7",
}
# K02, women's outfits: on the woman's body (cialo_k.Warp) with a woman's face and a hairstyle that goes with the collar or hat
WOMEN = {
    "zelazna_pani": ("K02/zelazna_pani/v3", "face_k_vera", "hair_k_chignon", "#2E2422"),
    "tarczowniczka": ("K02/tarczowniczka/v4", "face_k_runa", "hair_k_twinbraids", "#C49A5A"),
    "wiedzma_ksiezyca": ("K02/wiedzma_ksiezyca/v4", "face_k_sana", "hair_k_lowpony", "#2E2830"),
    "strazniczka_plomienia": ("K02/strazniczka_plomienia/v4", "face_k_mila", "hair_k_crown", "#8A4A2A"),
    "lowczyni_jelenia": ("K02/lowczyni_jelenia/v3", "face_k_runa", "hair_k_sidebraid", "#6E3E2C"),
    "mieszczka": ("K02/mieszczka/v3", "face_k_mila", "hair_k_crown", "#C49A5A"),
    "dama_dworu": ("K02/dama_dworu/v3", "face_k_vera", "hair_k_chignon", "#6E3E2C"),
    "pani_nocy": ("K02/pani_nocy/v3", "face_k_sana", "hair_k_crown", "#2A2226"),
}
GLB.update({k: v[0] for k, v in WOMEN.items()})
FROM_FBX = ("straznik_bramy", "astrolog")
HIDES_HAIR = {"wyrocznia", "wydmowy_biegacz", "zelazny_lord", "mieszczanin", "wedrowiec", "pogromca", "gwiezdny_mag", "cien",
              "wedrowiec_zmierzchu"}
TALL = {"gwiezdny_mag": 1.0, "wiedzma_ksiezyca": 1.0, "lowczyni_jelenia": 0.8}  # studs of hat over the usual picture: the camera steps back and up
HAIR, FACE, HAIR_HEX, SKIN = "hair_short", "calm", "#6A4428", "#DDB08C"
YAW = {"przod": 0, "34": -38, "tyl": 180, "gest": -25}  # gest: 3/4 with the greeting's raised arm (the Gestures tab)
HEAD_Z = 2.54  # centre of the head on body B (1.2 studs, as the kits)


def face_png():
    """The face image with its iris already under it, once per run."""
    from PIL import Image

    d = f"{REPO}/art/face"
    face = Image.open(f"{d}/face_{FACE}.png").convert("RGBA")
    iris = Image.open(f"{d}/iris_{FACE}.png").convert("RGBA")
    tint = Image.new("RGBA", iris.size, (74, 104, 122, 255))
    tint.putalpha(iris.getchannel("A"))
    out = Image.alpha_composite(tint, face)
    path = "/tmp/okno_face.png"
    out.save(path)
    return path


def head(with_hair, face):
    fb.PREVIEW_COLORS["skin"] = hp.hex_rgb(SKIN)
    hair = hp.hex_rgb(HAIR_HEX)
    fb.PREVIEW_COLORS["hair"], fb.PREVIEW_COLORS["hairdark"] = hair, hp.shade(hair, -0.3)
    fb.PREVIEW_COLORS["hairlight"] = hp.shade(hair, 0.15)
    fb.PREVIEW_IMAGES["mask_face"] = face
    fb.PREVIEW_DECALS["mask_brows"] = f"{REPO}/art/face/brows_1.png"
    objs = fb.build_kit()
    base = hp.head_only()
    base.data.materials.append(fb.material("skin", hp.hex_rgb(SKIN), rough=0.55))
    keep = {"mask_face", "mask_brows"} | ({HAIR} if with_hair else set())
    m = Matrix.Translation((0, 0, HEAD_Z)) @ Matrix.Rotation(math.pi, 4, "Z")
    base.matrix_world = m
    for name, ob in objs.items():
        if name.split("-")[0] in keep:
            ob.matrix_world = m
        else:
            bpy.data.objects.remove(ob)


def woman(name):
    """The outfit's GLB warped onto the woman's body, with a head of the creator's (tools/postac/glowa) instead of the block one."""
    postac = os.path.dirname(HERE)
    sys.path[:0] = [postac, os.path.join(postac, "glowa")]
    import importlib

    import cialo_k
    import rzezba
    import scena
    import twarze
    import wlosy

    _, look, hair, color = WOMEN[name]
    body(name)
    bpy.context.view_layer.update()
    warp = cialo_k.Warp("k3")
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        for mod in o.modifiers:
            mod.show_viewport = mod.show_render = False
        warp.mesh(o, o.name.split(".")[0][5:] if o.name.startswith("Body_") else None)
        o.hide_render = o.name.startswith("Body_Head")
    shape = rzezba.Sculpt(twarze.FACES[look][0])
    obs = list(scena.head(shape, twarze.FACES[look][1], SKIN, "#5E7A46").values())
    obs.append(scena.brows(shape, "brows_k1", color))
    obs += wlosy.to_blender(importlib.import_module(f"fryzury.{hair}").build(), hair, color).values()
    for o in obs:
        o.matrix_world = Matrix.Translation((0, 0, scena.HEAD_AT)) @ Matrix.Rotation(math.pi, 4, "Z")


def load(name):
    if name in FROM_FBX:  # R01 has no GLB: the layers come from the upload FBX, the body from any other outfit's GLB
        body("szlachcic")
        for o in [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Body_")]:
            bpy.data.objects.remove(o)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=f"{FBX}/kb_{name}.fbx")
        mat = maps(name)
        for o in [o for o in bpy.data.objects if o not in before and o.type == "MESH"]:
            print("fbx", o.name, [round(v, 2) for v in o.dimensions], [round(v, 2) for v in o.matrix_world.translation])
            if "Cage" in o.name or o.name in ("Handle", "Cube", "Box") or len(o.data.polygons) < 20:
                bpy.data.objects.remove(o)
                continue
            o.data.materials.clear()
            o.data.materials.append(mat)
        return
    body(name)


def greet():
    """The right arm up, for the Gestures preview: turns the upper and the lower arm about the depth axis."""
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for bone, deg in (("RightUpperArm", 118), ("RightLowerArm", 42)):
        pb = rig.pose.bones[bone]
        at = pb.matrix.translation.copy()
        pb.matrix = Matrix.Translation(at) @ Matrix.Rotation(math.radians(deg), 4, "Y") @ Matrix.Translation(-at) @ pb.matrix
        bpy.context.view_layer.update()


def maps(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.75
    for key, sock in (("color", "Base Color"), ("metal", "Metallic"), ("rough", "Roughness"), ("normal", "Normal")):
        path = f"{FBX}/{name}_{key}.png"
        if not os.path.exists(path):
            continue
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path)
        out = t.outputs["Color"]
        if key != "color":
            t.image.colorspace_settings.name = "Non-Color"
        if key == "normal":
            n = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(out, n.inputs["Color"])
            out = n.outputs["Normal"]
        nt.links.new(out, b.inputs[sock])
    return mat


def body(name):
    bpy.ops.import_scene.gltf(filepath=glob.glob(f"{SRC}/{GLB[name]}_{name}.glb")[0])
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
        elif o.type == "MESH" and o.name.startswith("Body_"):
            for mat in o.data.materials:
                if mat and mat.name.startswith("B_Skin"):
                    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*hp.hex_rgb(SKIN), 1)


def scene(res):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 40, True
    sc.render.resolution_x, sc.render.resolution_y = res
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
    cam.data.type, cam.data.ortho_scale = "ORTHO", 6.6
    sc.camera = cam
    return cam


def worn_light(path, out, name, cam):
    """The pieces of a worn light (Data/CosmeticLights moved by Logic/LightMotion) as the package's own render draws them."""
    src = os.environ.get("SWIATLA", os.path.join(REPO, "tools", "postac", "swiatla", "render.py"))
    pkg = {"__file__": src, "__name__": "swiatla"}
    exec(open(src).read().rsplit("\nmain()", 1)[0], pkg)  # it runs main() when imported
    data = json.load(open(path))
    data["light"] = False  # the wardrobe's viewport draws no PointLight
    bpy.context.scene.cycles.transparent_max_bounces = 12
    figure = [o for o in bpy.data.objects if o.type == "MESH"]
    for kind, thick in (("light", 1), ("lighticon", 1.8)):
        parts = data["parts"]
        if thick != 1:
            data["parts"] = [[{**p, "size": [v * thick for v in p["size"]], "at": [v * thick for v in p.get("at", (0, 0, 0))]} for p in piece] for piece in parts]
            data["tails"] = [t and {**t, "width": t["width"] * thick} for t in data["tails"]]
            for o in figure:
                o.is_holdout = True
        for frame in data["frames"]:
            made = pkg["light"](data, frame, cam.location)
            bpy.context.scene.render.filepath = f"{out}/{name}_{kind}_{frame['t']:g}.png"
            bpy.ops.render.render(write_still=True)
            for o in made:
                bpy.data.objects.remove(o)


def main():
    args = sys.argv[1:]
    out, res, views, ids = args.pop(0), (680, 1000), ["34"], []
    lights = None
    while args:
        a = args.pop(0)
        if a == "--res":
            res = tuple(int(v) for v in args.pop(0).split("x"))
        elif a == "--view":
            views = args.pop(0).split(",")
        elif a == "--light":
            lights = args.pop(0)
        else:
            ids.append(a)
    os.makedirs(out, exist_ok=True)
    face = face_png()
    for name in ids or list(GLB) + list(FROM_FBX):
        fb.clear()
        if name in WOMEN:
            woman(name)
        else:
            load(name)
            head(name not in HIDES_HAIR, face)
        cam = scene(res)
        for view in views:
            yaw = math.radians(YAW[view])
            if view == "gest":
                greet()
            d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
            tall = TALL.get(name, 0.0)
            cam.data.ortho_scale = 6.6 + tall
            cam.location = Vector((0, 0, 0.75 + tall / 2)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            bpy.context.scene.render.filepath = f"{out}/{name}_{view}.png"
            if lights:
                worn_light(lights, out, name, cam)
            else:
                bpy.ops.render.render(write_still=True)
        print("done", name, flush=True)


main()
