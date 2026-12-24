"""Before and after: two exported GLBs of "Gwiezdna suknia" in the same poses under the same light, the older left, the newer right.

    /tmp/bpyenv/bin/python -I tools/postac/stroje/gwiezdna_suknia_przed_po.py --templates DIR --out FILE.png "v6=A.glb" "v7=B.glb"
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gwiezdna_suknia as M  # noqa: E402,I001
import bpy  # noqa: E402
import lclib  # noqa: E402
from PIL import Image  # noqa: E402

ROWS = (("siodlo", ("zsit", "zsit3", "zsits")), ("ruch", ("zpan3", "zpanw3", "zpan0")), ("tren", ("back", "zturnc", "bieg 1, tyl z lewej")))


def board(templates, glb, path):
    lclib.clear()
    body = M.cialo_b.build(templates)
    M.ZK.add_cape_bones(body, M.CAPE_CHAIN)
    M.ZK.CAPE_SWING.clear()
    M.ZK.CAPE_SWING.update(M.CAPE_SWING)
    M.K.set_pose = M.set_pose
    had = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    for ob in [o for o in bpy.data.objects if o not in had and o.type == "MESH"]:
        if not ob.name.startswith("L"):  # the figure in the file: the scene has its own, with a head
            bpy.data.objects.remove(ob)
            continue
        for m in ob.modifiers:
            if m.type == "ARMATURE":
                m.object = body.arm
    M.quick_shots(body, path, [n for _, names in ROWS for n in names], columns=3)
    im = Image.open(path).convert("RGB")
    os.remove(path)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("glb", nargs=2)
    a = ap.parse_args()
    ims = []
    for item in a.glb:
        name, src = item.split("=", 1)
        ims.append(M.K.label(board(a.templates.rstrip("/") + "/", src, a.out + ".b.png"), " " * 60 + name))
    w, h = ims[0].size
    sheet = Image.new("RGB", (2 * w + 16, h), (240, 240, 240))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * (w + 16), 0))
    sheet.save(a.out)


if __name__ == "__main__":
    main()
