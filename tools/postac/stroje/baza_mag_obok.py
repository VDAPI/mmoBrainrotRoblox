"""The comparison board of "Adept" (vN_obok.png): today's class outfit on the block body, the new one, another outfit
of the class on body B; the same scale and light, front 3/4 and back.

    /tmp/bpyenv/bin/python -I tools/postac/stroje/baza_mag_obok.py --templates DIR --kits DIR --kit kit_mage
        --data outfits.json --colors roles.json --glb A.glb B.glb --names a b c --out PNG
        --kits: kit GLBs (branch rc/stroje-zrodla art/kits_src) with kit_parts.glb;  --data: outfit_icons_data.luau's
        output;  --colors: {role: hex}, ClassKit.colors of the class look
"""

import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "icons"))
sys.path.insert(0, os.path.join(ROOT, "tools", "kits"))

import uczen_akademii as U  # noqa: E402,I001
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cialo_b  # noqa: E402
import kitview  # noqa: E402
import lclib  # noqa: E402
import outfit_icons as I  # noqa: E402

VIEWS = (("przód", -28.0), ("tył", 168.0))
RES = (400, 560)


def shots(out, soles):
    cam = U.K.setup_scene(RES, 32)
    cam.data.ortho_scale = 7.0
    ims = []
    c = Vector((0, 0, soles + 3.1))
    for _, yaw in VIEWS:
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), 0.20)).normalized()
        cam.location = c + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        ims.append(U.K.render_to(out + ".tmp.png"))
    return ims


def main():
    ap = argparse.ArgumentParser()
    for a in ("templates", "kits", "kit", "data", "colors", "out"):
        ap.add_argument("--" + a, required=True)
    ap.add_argument("--glb", nargs="+", required=True)
    ap.add_argument("--names", nargs="+", required=True)
    a = ap.parse_args()
    data = json.load(open(a.data, encoding="utf8"))
    colors = json.load(open(a.colors, encoding="utf8"))
    cols = []
    # today's kit on the block body, coloured by role
    lclib.clear()
    tpl = a.templates.rstrip("/") + "/"
    body = lclib.load_body(tpl)
    mats = {r: v["material"] for r, v in data["roles"].items()}
    placed = kitview.kit_on_body(body, a.kit, None, a.kits, os.path.join(a.kits, "kit_parts.glb"),
                                 {r: (r, mats[r]) for r in mats})
    kroles = data["kits"].get(a.kit, {}).get("roles", {})
    for ob, role, _ in placed:
        base = ob.name.split(".")[0]
        r = kroles.get(base) or data["parts"].get(base) or role
        ob.data.materials.clear()
        ob.data.materials.append(I.role_material(r, colors.get(r, "#808080"), mats.get(r, "Fabric")))
    bpy.context.view_layer.update()
    low = min((ob.matrix_world @ v.co).z for ob, _, _ in placed for v in ob.data.vertices)
    skin = I.mannequin_material("#D9B49C")
    for ob in body.geo.values():
        ob.data.materials.clear()
        ob.data.materials.append(skin)
        low = min(low, min((ob.matrix_world @ v.co).z for v in ob.data.vertices))
    cols.append(shots(a.out, low))
    for glb in a.glb:
        lclib.clear()
        head = cialo_b.build(tpl)
        for n, ob in list(head.parts.items()):
            if n != "Head":
                ob.hide_render = True
        bpy.ops.import_scene.gltf(filepath=glb)
        for ob in bpy.data.objects:  # the importer's bone shapes
            if ob.type == "MESH" and ob.name.startswith("Icosphere"):
                ob.hide_render = True
        cols.append(shots(a.out, cialo_b.GROUND))
    w, h = RES
    sheet = Image.new("RGB", (w * len(cols), h * len(VIEWS) + 40), (34, 38, 48))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
    for i, (ims, nm) in enumerate(zip(cols, a.names)):
        d.text((i * w + 10, 10), nm, fill=(230, 226, 214), font=f)
        for j, im in enumerate(ims):
            sheet.paste(im, (i * w, 40 + j * h))
    sheet.save(a.out)


if __name__ == "__main__":
    main()
