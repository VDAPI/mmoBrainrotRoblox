"""Wardrobe icons of the kit outfits (2026-12-12, owner: outfits without a picture look unfinished in the wardrobe):
the outfit worn on the game's block body as the wardrobe dresses it (tools/layered/kitview.py places every kit piece
like Util/AvatarBuild.wearKitPiece, with the parts kit's patch and fold groups), on a dark faceless mannequin, studio
light, a transparent background; one PNG per outfit, then tools/icons/outfit_icon_frame.py and import_ui.py.

    lune run tools/icons/outfit_icons_data.luau build/outfit_icons/outfits.json
    python -I tools/icons/outfit_icons.py --templates DIR --kits DIR --data build/outfit_icons/outfits.json
                                          --out build/outfit_icons/render [--ids a,b | --all]
        --templates: Roblox's BlockyCharacter.fbx and Combined-Template.fbx (not in the repo, as for tools/layered)
        --kits: the kit GLBs (<kit>.glb, branch rc/stroje-zrodla art/kits_src and the layered outfits' kit_lc_*.glb)
                and kit_parts.glb
        default: only the outfits without a picture; Cycles on the CPU (~10-25 s an icon)
"""

import argparse
import json
import math
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "tools", "layered"))
sys.path.insert(0, os.path.join(REPO, "tools", "kits"))

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402

import lclib as L  # noqa: E402
import kitview  # noqa: E402


def lin(h):
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i : i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def node_mat(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    return mat, nt, nt.nodes.get("Principled BSDF")


def bump(nt, bsdf, scale, strength, detail=4.0):
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = strength
    bmp.inputs["Distance"].default_value = 0.02
    nt.links.new(tex.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])


def role_material(role, hexc, kind):
    mat, nt, b = node_mat(f"{role}_{hexc}")
    rgb = lin(hexc)
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    if kind == "Metal":
        gold = role == "gold"
        b.inputs["Metallic"].default_value = 1.0 if gold else 0.92
        b.inputs["Roughness"].default_value = 0.26 if gold else 0.32
        bump(nt, b, 60, 0.05)
    elif kind == "Glass":
        b.inputs["Roughness"].default_value = 0.08
        b.inputs["Coat Weight"].default_value = 1.0
        b.inputs["Emission Color"].default_value = (*rgb, 1.0)
        b.inputs["Emission Strength"].default_value = 0.8
    elif kind == "Leather":
        b.inputs["Roughness"].default_value = 0.52
        b.inputs["Specular IOR Level"].default_value = 0.45
        bump(nt, b, 90, 0.12)
    elif kind == "Wood":
        b.inputs["Roughness"].default_value = 0.62
        bump(nt, b, 30, 0.15)
    else:  # Fabric and the rest
        b.inputs["Roughness"].default_value = 0.82
        b.inputs["Sheen Weight"].default_value = 0.6
        b.inputs["Sheen Roughness"].default_value = 0.45
        b.inputs["Specular IOR Level"].default_value = 0.3
        bump(nt, b, 140, 0.1, 2.0)
    return mat


def mannequin_material(hexc):
    mat, _nt, b = node_mat("mannequin")
    b.inputs["Base Color"].default_value = (*lin(hexc), 1.0)
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Specular IOR Level"].default_value = 0.5
    b.inputs["Coat Weight"].default_value = 0.3
    b.inputs["Coat Roughness"].default_value = 0.35
    return mat


def area(name, loc, target, power, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.size = size
    data.color = color
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = (Vector(target) - Vector(loc)).normalized()
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def at(yaw_deg, elev_deg, dist, centre):
    """A point round the figure (tools/layered axes: front = -Y, up = +Z; yaw 0 = straight in front)."""
    y, e = math.radians(yaw_deg), math.radians(elev_deg)
    return Vector(centre) + Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e))) * dist


def setup(args):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.glossy_bounces = 3
    sc.cycles.transparent_max_bounces = 4
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = args.res
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = args.exposure
    # world: a soft studio gradient (light above, dark below) for the metals to reflect
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.05, 0.05, 0.06, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.75, 0.78, 0.85, 1)
    mapr = nt.nodes.new("ShaderNodeMapRange")
    mapr.inputs["From Min"].default_value = -1
    mapr.inputs["From Max"].default_value = 1
    nt.links.new(coord.outputs["Normal"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mapr.inputs["Value"])
    nt.links.new(mapr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = args.world
    sc.world = world
    centre = (0, 0, -0.2)
    k = args.light
    area("key", at(-55, 40, 11, centre), centre, 900 * k, 5, (1.0, 0.96, 0.9))
    area("fill", at(45, 12, 11, centre), centre, 260 * k, 7, (0.85, 0.9, 1.0))
    area("rim_l", at(150, 30, 10, centre), centre, 700 * k, 3, (1.0, 0.95, 0.88))
    area("rim_r", at(-150, 35, 10, centre), centre, 500 * k, 3, (0.9, 0.93, 1.0))
    area("top", at(0, 85, 9, centre), centre, 250 * k, 6)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def frame(cam, objs, args):
    """The camera round the figure, the frame fitted to everything drawn (ortho: the scale and the shifts count in
    the frame's longer side)."""
    target = Vector((0, 0, -0.35))
    d = at(args.yaw, args.elev, 1, (0, 0, 0)).normalized()
    cam.location = target + d * 30
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    xs, ys = [], []
    for ob in objs:
        if ob.hide_render or ob.type != "MESH":
            continue
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = inv @ (mw @ v.co)
            xs.append(p.x)
            ys.append(p.y)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    rx, ry = args.res
    if rx >= ry:
        scale = max(w, h * rx / ry) * 1.06
    else:
        scale = max(h, w * ry / rx) * 1.06
    cam.data.ortho_scale = scale
    cam.data.shift_x = cx / scale
    cam.data.shift_y = cy / scale
    bpy.context.view_layer.update()


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--kits", required=True)
    ap.add_argument("--parts", default=None)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", default=None)
    ap.add_argument("--all", action="store_true", help="every kit outfit, also those with a picture")
    ap.add_argument("--res", default="420x640")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--yaw", type=float, default=-30)
    ap.add_argument("--elev", type=float, default=8)
    ap.add_argument("--light", type=float, default=0.8)
    ap.add_argument("--world", type=float, default=0.6)
    ap.add_argument("--exposure", type=float, default=0.0)
    ap.add_argument("--body", default="#3A3C42")
    args = ap.parse_args(argv)
    args.res = tuple(int(v) for v in args.res.split("x"))
    os.makedirs(args.out, exist_ok=True)
    with open(args.data, encoding="utf8") as f:
        data = json.load(f)
    want = set(args.ids.split(",")) if args.ids else None
    todo = [o for o in data["outfits"] if (want and o["id"] in want) or (not want and (args.all or not o["hasArt"]))]
    by_kit = {}
    for o in todo:
        by_kit.setdefault(o["kit"], []).append(o)
    materials = {r: v["material"] for r, v in data["roles"].items()}
    parts = args.parts or os.path.join(args.kits, "kit_parts.glb")
    for kit, outfits in by_kit.items():
        L.clear()
        body = L.load_body(args.templates)
        tag = {r: (r, materials[r]) for r in materials}
        placed = kitview.kit_on_body(body, kit, None, args.kits, parts, tag)
        kroles = data["kits"].get(kit, {}).get("roles", {})
        pieces = []
        for ob, role, _kind in placed:
            base = ob.name.split(".")[0]
            r = kroles.get(base) or data["parts"].get(base) or role
            pieces.append((ob, r))
        man = mannequin_material(args.body)
        for ob in body.geo.values():
            ob.data.materials.clear()
            ob.data.materials.append(man)
            if ob.name.endswith("Head"):
                for p in ob.data.polygons:
                    p.use_smooth = True
        cam = setup(args)
        frame(cam, [ob for ob, _ in pieces] + list(body.geo.values()), args)
        for o in outfits:
            cache = {}
            for ob, r in pieces:
                hexc = o["colors"].get(r, "#808080")
                kind = materials.get(r, "Fabric")
                key = (r, hexc)
                if key not in cache:
                    cache[key] = role_material(r, hexc, kind)
                ob.data.materials.clear()
                ob.data.materials.append(cache[key])
            path = os.path.join(args.out, o["id"] + ".png")
            bpy.context.scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            print("ICON", o["id"], kit, len(pieces), "->", path, flush=True)


if __name__ == "__main__":
    main()
