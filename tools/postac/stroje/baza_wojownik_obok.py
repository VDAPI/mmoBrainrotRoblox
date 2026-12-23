"""Comparison board for "Rekrut Straży": today's Warrior kit (kit_warrior on the block body), the new default outfit, the
Gate Warden (cut from its v3 sheet) and the Iron Lord (its GLB); front and back, the same again in greys.

/tmp/bpyenv/bin/python -I tools/postac/stroje/baza_wojownik_obok.py --templates DIR --kits DIR --glb NEW.glb
    --lord v3_zelazny_lord.glb --warden v3_widoki.png --out FILE.png
--kits: kit_warrior.glb (branch rc/stroje-zrodla, art/kits_src) and kit_parts.glb (art/kits)
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for d in (HERE, os.path.dirname(HERE), os.path.join(HERE, "..", "..", "layered"), os.path.join(HERE, "..", "..", "kits")):
    sys.path.insert(0, os.path.abspath(d))

import bpy  # noqa: E402,I001
from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import kitview  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii_kit as K  # noqa: E402

COL = {"main": "#5B616B", "trim": "#A33A2A", "leather": "#6B4A2B", "metal": "#9AA3AD", "gilt": "#C9A04A"}  # ClassLooks.Warrior


def flat(name, hexc, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    b.inputs["Base Color"].default_value = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c] + [1]
    b.inputs["Metallic"].default_value = 0.7 if metal else 0.0
    b.inputs["Roughness"].default_value = 0.35 if metal else 0.8
    return m


def shade(h, k):
    c = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    c = [round(v + (255 - v) * k) if k > 0 else round(v * (1 + k)) for v in c]
    return "#%02X%02X%02X" % tuple(c)


def shots(tmp):
    cam = K.setup_scene((400, 500), 28)
    return [K.shoot(cam, v, tmp) for v in ("front", "back")]


def main():
    ap = argparse.ArgumentParser()
    for n in ("templates", "kits", "glb", "lord", "warden", "out"):
        ap.add_argument("--" + n, required=True)
    a = ap.parse_args()
    tpl, tmp = a.templates.rstrip("/") + "/", a.out + ".tmp.png"
    cols = []
    lclib.clear()
    body = lclib.load_body(tpl)
    roles = {"metal": (COL["metal"], "Metal"), "steel": (shade(COL["metal"], 0.3), "Metal"),
             "dark": (shade(COL["metal"], -0.55), "Metal"), "gold": (COL["gilt"], "Metal"),
             "gem": (shade(COL["trim"], 0.15), "Glass"), "leather": (COL["leather"], "Leather"),
             "darkleather": (shade(COL["leather"], -0.4), "Leather"), "cloth": (COL["trim"], "Fabric"),
             "wood": ("#6B4A2B", "Wood")}
    for k, (ob, hexc, kind) in enumerate(kitview.kit_on_body(body, "kit_warrior", None, a.kits,
                                                             os.path.join(a.kits, "kit_parts.glb"), roles)):
        ob.data.materials.clear()
        ob.data.materials.append(flat(f"m{k}", hexc, kind == "Metal"))
    skin = flat("skin", "#D9B596", False)
    for ob in body.geo.values():
        ob.data.materials.clear()
        ob.data.materials.append(skin)
    cols.append(("dzis w grze: kit_warrior", shots(tmp)))
    for title, glb in (("NOWY: Rekrut Strazy", a.glb), ("Zelazny Lord (sklep, 1500)", a.lord)):
        lclib.clear()
        b = cialo_b.build(tpl)
        for n, ob in b.parts.items():
            if n != "Head":
                ob.hide_render = True
        bpy.ops.import_scene.gltf(filepath=glb)
        cols.append((title, shots(tmp)))
    w = Image.open(a.warden).convert("RGB")
    cells = []
    for x in (0, 900):  # the first row's front and back cells of the 4 x 2 sheet, scaled to this board's figure height
        c = w.crop((x, 10, x + 300, 440))
        c = c.resize((round(300 * 1.13), round(430 * 1.13)), Image.LANCZOS)
        t = Image.new("RGB", (400, 500), c.getpixel((3, 3)))
        t.paste(c, ((400 - c.width) // 2, 27))
        cells.append(t)
    cols.insert(2, ("Straznik Bramy (sklep)", cells))
    board = Image.new("RGB", (400 * 8, 2 * 500 + 34), (34, 38, 48))
    d = ImageDraw.Draw(board)
    for i, (title, (f, bk)) in enumerate(cols):
        for j, im in enumerate((f, bk)):
            board.paste(im, ((2 * i + j) * 400, 34))
            board.paste(im.convert("L").convert("RGB"), ((2 * i + j) * 400, 534))
        d.text((2 * i * 400 + 10, 10), title, fill=(230, 226, 214))
    board.save(a.out)


if __name__ == "__main__":
    main()
