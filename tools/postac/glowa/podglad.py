"""Renders a hairstyle / beard / face on head B and body B.

    python -I podglad.py --out DIR [--face ID] [--brows ID] [--hair ID] [--beard ID] [--color HEX] [--skin HEX]
        [--eyes HEX] [--outfit GLB] [--views glowa|twarz|broda|karta|gra|kolory|wszystko] [--name PREFIX]

glowa: 5 views round the head (0, 40, 90, 150, 180 deg); gra: the game's camera (from behind, 35 studs) at 1x and 3x and
a preview shot of the whole figure; kolory: three hair colours with three skins. Prints the kit's report as JSON.
GLOWA_THREADS=n render threads (default 1: other agents render too).
"""

import argparse
import importlib
import json
import math
import os
import sys

import bpy  # noqa: F401,I001
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dopasowanie  # noqa: E402
import rzezba as rz  # noqa: E402
import scena  # noqa: E402
import wlosy  # noqa: E402

TEMPLATES = "/mnt/project-files/stroje-warstwowe/szablony"


def load_glb(path, root, skin):
    """An outfit made on body B (its GLB, the figure facing -Y) under the head."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    for ob in set(bpy.data.objects) - before:
        if ob.parent is None:
            ob.parent = root
    for mat in bpy.data.materials:  # the outfit's file brings its own body: in the head's skin
        if mat.name.startswith("B_Skin") and mat.use_nodes:
            mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(skin), 1)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--face", default="face_calm")
    a.add_argument("--brows", default="brows_1")
    a.add_argument("--hair")
    a.add_argument("--beard")
    a.add_argument("--color", default="#5A3A24")
    a.add_argument("--skin", default="#D6A57C")
    a.add_argument("--eyes", default="#6B4A2E")
    a.add_argument("--outfit")
    a.add_argument("--views", default="glowa")
    a.add_argument("--name")
    a.add_argument("--size", type=int, default=420)
    o = a.parse_args()
    os.makedirs(o.out, exist_ok=True)
    name = o.name or o.beard or o.hair or o.face
    kits, skins = {}, {}  # skins: beards with a mesh for every face (build_face), see-through
    if o.hair:
        kits[o.hair] = importlib.import_module(f"fryzury.{o.hair}").build()
    if o.beard:
        m = importlib.import_module(f"zarost.{o.beard}")
        if hasattr(m, "build_face"):
            skins[o.beard] = m
        else:
            kits[o.beard] = m.build()

    def face_kit(m):
        k = wlosy.Kit()
        k.add("hairdark", *m.build_face(o.face))
        return k

    def scene(color, skin, eyes, res, samples=20):
        import twarze
        scena.clear()
        shape, look = twarze.FACES[o.face]
        s = rz.Sculpt(shape)
        scena.head(s, look, skin, eyes)
        scena.brows(s, o.brows, color)
        for n, k in kits.items():
            for ob in wlosy.to_blender(k, n, color).values():
                if n == o.beard:  # made on the middle face, moved to this one as the game does
                    ob.data.transform(Matrix(dopasowanie.matrix(o.face, dopasowanie.feature_of(n))))
        for n, m in skins.items():
            v, nor, uv, q = m.build_face(o.face)
            scena.wear(scena.mesh(n, v, q, nor, uv), m.material(color))
        _, root = scena.body(TEMPLATES, skin)
        if o.outfit:
            load_glb(o.outfit, root, skin)
        scena.studio(res=res, samples=samples)

    n = o.size
    if o.views in ("glowa", "wszystko"):
        scene(o.color, o.skin, o.eyes, (n, int(n * 1.1)))
        scena.sheet([scena.shots(scena.HEAD_VIEWS, dist=5.2, target=(0, 0, -0.10))], f"{o.out}/{name}_glowa.png")
    if o.views == "twarz":
        scene(o.color, o.skin, o.eyes, (n, n))
        scena.sheet([scena.shots(scena.FACE_VIEWS, dist=4.2, target=(0, 0, -0.03))], f"{o.out}/{name}_twarz.png")
    if o.views == "broda":  # the beard on a broad, a narrow and a long face, front, 3/4, side and from below
        rows = []
        for f, c, sk in (("face_calm", "#5A3A24", "#D6A57C"), ("face_stern", "#1C1A1E", "#8E5A3C"),
                         ("face_weary", "#A9A9AE", "#E3B48E"), ("face_bearded", "#9A4A22", "#F0CDB0")):
            o.face = f
            scene(c, sk, o.eyes, (n, n))
            rows.append(scena.shots(((0, 2), (38, 5), (90, 2), (25, -28), (150, 8)), dist=4.4, target=(0, 0, -0.16)))
        scena.sheet(rows, f"{o.out}/{name}_broda.png")
    if o.views == "karta":  # the owner's card: the outfit row of a hairstyle or a face
        scene(o.color, o.skin, o.eyes, (n, int(n * 1.25)))
        scena.sheet([scena.shots(((25, 6), (90, 6), (145, 14), (180, 14)), dist=8.2, target=(0, 0, -0.75))],
                    f"{o.out}/{name}_karta.png")
    if o.views in ("kolory", "wszystko"):
        rows = []
        for c, sk, ey in (("#1C1A1E", "#F0CDB0", "#4F6F8F"), ("#B98A4A", "#C68F63", "#5E7A46"),
                          ("#C9CDD2", "#6E4630", "#6B4A2E")):
            scene(c, sk, ey, (n, n))
            rows += scena.shots(((25, 5), (150, 12)), dist=4.8, target=(0, 0, -0.08))
        scena.sheet([rows], f"{o.out}/{name}_kolory.png")
    if o.views in ("gra", "wszystko"):
        from PIL import Image
        scene(o.color, o.skin, o.eyes, (640, 640))
        far = scena.shots(((180, 35),), dist=35, target=(0, 0, -2.4), lens=36 / (2 * math.tan(math.radians(35))) * 640 / 640)
        near = scena.shots(((28, 6),), dist=17, target=(0, 0, -2.2), lens=75)
        crop = far[0].crop((240, 220, 400, 380)).resize((640, 640), Image.LANCZOS)
        scena.sheet([[far[0], crop, near[0]]], f"{o.out}/{name}_gra.png")
    print("RAPORT", json.dumps({k: v.report() for k, v in (kits | {n: face_kit(m) for n, m in skins.items()}).items()}))


if __name__ == "__main__":
    main()
