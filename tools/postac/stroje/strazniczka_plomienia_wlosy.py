"""Hair and weapon check of "Strażniczka Płomienia" (vN_wlosy.png): every woman's hairstyle of the creator (glowa/fryzury/hair_k_*)
on the woman's shape k3 in the outfit (the GLB), from behind and from the front; the last picture has a staff across the back and a
sword in the hand. Prints and writes how many of the hair's faces cross each layer.

    GLOWA_LIB=/tmp/r21py /tmp/bpyenv/bin/python -I strazniczka_plomienia_wlosy.py --glb A.glb --out PNG [--res 300]
"""

import argparse
import glob
import importlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
POSTAC = os.path.dirname(HERE)
GLOWA = os.path.join(POSTAC, "glowa")
sys.path[:0] = [GLOWA, POSTAC, os.path.join(os.path.dirname(POSTAC), "layered")]
if os.environ.get("GLOWA_LIB"):
    sys.path.append(os.environ["GLOWA_LIB"])

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cialo_k  # noqa: E402
import podglad  # noqa: E402
import rzezba as rz  # noqa: E402
import scena  # noqa: E402
import twarze  # noqa: E402
import wlosy  # noqa: E402

NAMES = {"bob": "bob", "chignon": "nisko upięty kok", "crown": "warkocz-korona", "curls": "loki", "fringe": "grzywka, długie", "halfup": "półupięcie", "highpony": "wysoka kitka",
         "lowpony": "niska kitka", "pixie": "krótkie", "sidebraid": "warkocz na ramię", "twinbraids": "dwa warkocze", "waves": "fale"}
COLORS = ("#1C1A1E", "#5A3A24", "#B98A4A", "#9A4A22")


def tree(ob):
    m = ob.matrix_world
    return BVHTree.FromPolygons([m @ v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])


def rod(a, b, r, color):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b - a).length, location=(a + b) / 2, vertices=14)
    ob = bpy.context.object
    ob.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    ob.data.materials.append(scena.material("rod", color, one_sided=False))
    return ob


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", type=int, default=300)
    a = ap.parse_args()
    scena.clear()
    sculpt = rz.Sculpt(twarze.FACES["face_k_vera"][0])
    scena.head(sculpt, twarze.FACES["face_k_vera"][1], "#D6A57C", "#4E6A4A")
    scena.brows(sculpt, "brows_k1", COLORS[1])
    warp = cialo_k.Warp("k3")
    b, root = scena.body(podglad.TEMPLATES, "#D6A57C", warp)
    podglad.load_glb(a.glb, root, "#D6A57C", warp)
    for ob in b.parts.values():
        ob.hide_render = True
    bpy.context.view_layer.update()
    layers = {ob.name: tree(ob) for ob in bpy.data.objects if ob.type == "MESH" and ob.name[:1] == "L" and ob.name[1:2].isdigit()}
    scena.studio(res=(a.res, int(a.res * 1.25)), samples=20)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    cells, report = [], {}
    for k, path in enumerate(sorted(glob.glob(os.path.join(GLOWA, "fryzury", "hair_k_*.py")))):
        style = os.path.basename(path)[:-3]
        obs = list(wlosy.to_blender(importlib.import_module("fryzury." + style).build(), style, COLORS[k % 4]).values())
        bpy.context.view_layer.update()
        n = {}
        for ob in obs:
            t = tree(ob)
            for name, l_ in layers.items():
                c = len({i for i, _ in t.overlap(l_)})
                if c:
                    n[name] = n.get(name, 0) + c
        report[style] = {"scian_wlosow": sum(len(o.data.polygons) for o in obs), "przecina": n}
        print(style, report[style])
        ims = scena.shots(((205, 14), (28, 6)), dist=7.0, target=(0, 0, -0.35))
        for im, side in zip(ims, ("tył", "przód")):
            ImageDraw.Draw(im).text((6, 5), f"{NAMES[style[7:]]}, {side}", font=f, fill=(20, 22, 28))
        cells.append(ims)
        if style == "hair_k_waves":  # the longest: with a staff on the back (Data/WeaponLooks: 0.26 x 5.0) and a sword in the hand
            c, d = Vector((0, -0.98, 1.05 - scena.HEAD_AT)), Vector((-0.62, 0, 0.78)).normalized()
            rod(c - d * 2.5, c + d * 2.5, 0.13, "#4A3220")
            h = Vector((-0.86, 0.10, -0.20 - scena.HEAD_AT))
            rod(h - Vector((0, 0.35, 0.05)), h + Vector((0, 2.6, 0.45)), 0.06, "#8C9298")
            ims = scena.shots(((205, 14), (-40, 6)), dist=10.5, target=(0, 0, -1.6))
            for im in ims:
                ImageDraw.Draw(im).text((6, 5), "fale, kostur na plecach, miecz w dłoni", font=f, fill=(20, 22, 28))
            cells.append(ims)
        for ob in obs:
            bpy.data.objects.remove(ob)
    w, h = cells[0][0].size
    cols = 7
    rows = math.ceil(len(cells) / cols)
    sheet = Image.new("RGB", (w * cols, h * 2 * rows), (120, 126, 134))
    for i, ims in enumerate(cells):
        for j, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * w, (i // cols * 2 + j) * h))
    sheet.save(a.out)
    with open(a.out.replace(".png", ".json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
