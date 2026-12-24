"""The pictures of the creator's ready-made heroes: art/ui/ui_heroes_01.png and 02 (Data/HeroLooks).

    GLOWA_THREADS=4 python -I bohaterowie.py --outfits DIR [--only hero_mage_2,...] [--cells DIR] [--out DIR]

Reads the looks from src/shared/Data/HeroLooks.luau (through lune) and renders each one as the game builds it: head B with
its face, hair, beard, extras and paint on body B with the hero's scales, in the class's own outfit. --outfits holds
baza_wojownik.glb, baza_lowca.glb, baza_mag.glb and baza_kaplan.glb (their sources: tools/postac/stroje). The cells stay in
--cells; the sheets are packed from them once all twenty are there.
"""

import argparse
import importlib
import json
import math
import os
import subprocess
import sys
import tempfile

import bpy  # noqa: F401,I001
import numpy as np
from mathutils import Matrix
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, HERE)
import atlas  # noqa: E402
import dopasowanie  # noqa: E402
import malarz  # noqa: E402
import malunki  # noqa: E402
import podglad  # noqa: E402
import rzezba as rz  # noqa: E402
import scena  # noqa: E402
import twarze  # noqa: E402
import wlosy  # noqa: E402

OUTFITS = {"Warrior": "baza_wojownik", "Hunter": "baza_lowca", "Mage": "baza_mag", "Cleric": "baza_kaplan"}
DUMP = """
local H = require("%(repo)s/src/shared/Data/HeroLooks")
local C = require("%(repo)s/src/shared/Logic/CharacterLook")
local L = require("%(repo)s/src/shared/Data/ClassLooks")
local out = { cell = H.CELL, sheets = H.SHEETS, tab = H.TAB, heroes = {}, colors = {} }
for _, class in H.ROWS do
	for _, hero in H.of(class) do
		local look = C.normalize(hero.look)
		table.insert(out.heroes, { id = hero.id, class = class, look = look, scales = C.bodyScales(look.body),
			cell = H.picture(hero.id) })
	end
end
for _, list in { L.SKINS, L.HAIR_COLORS, L.PAINT_COLORS, L.EYE_COLORS } do
	for _, entry in list do
		out.colors[entry.id] = entry.color
	end
end
print(require("@lune/serde").encode("json", out))
"""
OVER = 2
AZ, EL, DIST, LENS = 16, 3, 40, 200
WIDE = 2.5  # studs across a cell: the face counts more than the elbows
FADE = 14  # px
TOP = 0.42  # studs over the crown of the bare head


def looks():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "dump.luau")
        open(p, "w").write(DUMP % {"repo": os.path.relpath(REPO, d)})
        return json.loads(subprocess.run(["lune", "run", p], check=True, capture_output=True, text=True).stdout)


def build(hero, colors, outfits):
    """The figure, its root in the origin; returns the height of its head's middle and the head's scale."""
    k = hero["look"]
    scena.clear()
    shape, paint = twarze.FACES[k["face"]]
    s = rz.Sculpt(shape)
    hair, skin = colors[k["hairColor"]], colors[k["skin"]]
    texture = None
    if k["paint"] != "paint_none":
        texture = malunki.over(malarz.face_texture(s, paint), k["paint"], colors[k["paintColor"]])
    before = set(bpy.data.objects)
    scena.head(s, paint, skin, atlas.eye_paint(colors[k["eyes"]]), texture)
    scena.brows(s, k["brows"], hair)
    for name in (k["hair"], k["beard"], k["detail"]):
        if name in atlas.NONE:
            continue
        kind = name.split("_")[0]
        m = importlib.import_module({"hair": "fryzury.", "beard": "zarost.", "detail": "detale."}[kind] + name)
        if hasattr(m, "build_face"):
            v, nor, uv, q = m.build_face(k["face"])
            scena.wear(scena.mesh(name, v, q, nor, uv), m.material(hair))
            continue
        for ob in wlosy.to_blender(m.build(), name, hair).values():
            if kind != "hair":
                ob.data.transform(Matrix(dopasowanie.matrix(k["face"], dopasowanie.feature_of(name))))
    head = [ob for ob in set(bpy.data.objects) - before if ob.parent is None]
    _, root = scena.body(podglad.TEMPLATES, skin)
    podglad.load_glb(os.path.join(outfits, OUTFITS[hero["class"]] + ".glb"), root, skin)
    b = hero["scales"]
    up = bpy.data.objects.new("glowa_s", None)
    bpy.context.scene.collection.objects.link(up)
    for ob in head:
        ob.parent = up
    root.scale, root.location = (b["width"], b["depth"], b["height"]), (0, 0, 0)
    at = scena.HEAD_AT * b["height"] + 0.6 * (b["head"] - b["height"])  # the neck stays where it is
    up.scale, up.location = (b["head"],) * 3, (0, 0, at)
    return at, b["head"]


def shoot(at, scale, cell, path):
    sc = bpy.context.scene
    scena.studio(res=(cell["w"] * OVER, cell["h"] * OVER), samples=48)
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    high = WIDE * cell["h"] / cell["w"]
    # the crowns stand by the hero's own height, half as far apart as in life
    crown = at + 0.6 * scale
    crown += 0.5 * (3.14 - crown)
    cam = scena.camera(AZ, EL, DIST, (0, 0, crown + TOP - high / 2), LENS)
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 2 * LENS * math.tan(math.atan(high / 2 / DIST))
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def half(path):
    a = np.asarray(Image.open(path).convert("RGBA"), "float32") / 255
    a[..., :3] *= a[..., 3:]
    h, w = a.shape[0] // OVER, a.shape[1] // OVER
    a = a.reshape(h, OVER, w, OVER, 4).mean((1, 3))
    a[..., :3] /= np.maximum(a[..., 3:], 1e-6)
    return a


def soft(im):
    """The cell without a hard cut where a shoulder leaves it: its sides fade over FADE px."""
    a = np.asarray(im, "float32").copy()
    x = np.arange(a.shape[1])
    a[..., 3] *= np.clip((np.minimum(x, x[::-1]) + 0.5) / FADE, 0, 1)
    return Image.fromarray(a.round().astype("uint8"), "RGBA")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--outfits", required=True)
    a.add_argument("--cells", default=os.path.join(REPO, "art/zespol/kreator/bohaterowie"))
    a.add_argument("--out", default=os.path.join(REPO, "art/ui"))
    a.add_argument("--only")
    o = a.parse_args()
    data = looks()
    atlas.TABS = {"hero": "postac"}
    os.makedirs(o.cells, exist_ok=True)
    only = o.only.split(",") if o.only else None
    for hero in data["heroes"]:
        path = os.path.join(o.cells, hero["id"] + ".png")
        if hero["id"] in only if only else not os.path.exists(path):
            at, scale = build(hero, data["colors"], o.outfits)
            shoot(at, scale, data["cell"], path)
            Image.fromarray((atlas.bleed(half(path)) * 255).round().astype("uint8"), "RGBA").save(path)
            print(hero["id"], flush=True)
    if all(os.path.exists(os.path.join(o.cells, h["id"] + ".png")) for h in data["heroes"]):
        for name in data["sheets"]:
            sheet = Image.new("RGBA", (atlas.SIDE, atlas.SIDE))
            for h in data["heroes"]:
                if h["cell"]["sheet"] == name:
                    sheet.paste(soft(Image.open(os.path.join(o.cells, h["id"] + ".png"))), (h["cell"]["x"], h["cell"]["y"]))
            if name == data["tab"]["sheet"]:
                icon = atlas.icons()["hero"][atlas.GUARD:-atlas.GUARD, atlas.GUARD:-atlas.GUARD]
                sheet.paste(Image.fromarray((atlas.bleed(icon) * 255).round().astype("uint8"), "RGBA"),
                            (data["tab"]["x"], data["tab"]["y"]))
            sheet.save(os.path.join(o.out, name))


if __name__ == "__main__":
    main()
