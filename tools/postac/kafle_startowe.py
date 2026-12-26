"""The pictures of the creator's starting outfits: art/ui/ui_starters_01.png and 02 (Data/StarterOutfits).

    GLOWA_THREADS=4 python -I kafle_startowe.py --src DIR --maps DIR [--only baza_mag_zak,...] [--cells DIR] [--out DIR]

Each of the twenty outfits on the class's own starting look (Data/ClassIntro, read through lune), as the game builds it. --src and
--maps as in starty.py. The cells stay in --cells; the sheets are packed from them once all twenty are there.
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
REPO = os.path.abspath(os.path.join(HERE, "../.."))
sys.path[:0] = [HERE, os.path.join(HERE, "glowa")]
import atlas  # noqa: E402
import dopasowanie  # noqa: E402
import malarz  # noqa: E402
import malunki  # noqa: E402
import podglad  # noqa: E402
import rzezba as rz  # noqa: E402
import scena  # noqa: E402
import starty  # noqa: E402
import twarze  # noqa: E402
import wlosy  # noqa: E402

DUMP = """
local H = require("%(repo)s/src/shared/Data/StarterOutfits")
local I = require("%(repo)s/src/shared/Data/ClassIntro")
local C = require("%(repo)s/src/shared/Logic/CharacterLook")
local L = require("%(repo)s/src/shared/Data/ClassLooks")
local out = { cell = H.CELL, sheets = H.SHEETS, women = H.WOMEN_SHEETS, tab = H.TAB, outfits = {}, colors = {} }
for _, class in H.ROWS do
	local look = C.normalize(I.get(class).look)
	local woman = C.withSex(look, "f", I.get(class).woman)
	for _, starter in H.of(class) do
		table.insert(out.outfits, { id = starter.id, look = look, woman = woman, scales = C.bodyScales(look.body), cell = H.picture(starter.id) })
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
WIDE = 3.25  # studs across a cell: a pauldron and the arrows fit
FADE = 14  # px
TOP = 0.42  # studs over the crown of the bare head


WARP = None  # cialo_k.Warp: the woman's body


def looks():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "dump.luau")
        open(p, "w").write(DUMP % {"repo": os.path.relpath(REPO, d)})
        return json.loads(subprocess.run(["lune", "run", p], check=True, capture_output=True, text=True).stdout)


def women(data):
    """The same outfits on each class's own woman, on sheets of their own."""
    global WARP
    import cialo_k
    WARP = cialo_k.Warp("k3")
    data["sheets"], own = data["women"], dict(zip(data["sheets"], data["women"]))
    data["tab"] = None
    for h in data["outfits"]:
        h["look"], h["cell"]["sheet"] = h["woman"], own[h["cell"]["sheet"]]


def build(entry, colors, src):
    """The figure, its root in the origin; returns its outfit's layers, the height of its head's middle and the head's scale."""
    k = entry["look"]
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
        for ob in wlosy.to_blender(dopasowanie.settled(name, m.build()), name, hair).values():
            if kind != "hair":
                ob.data.transform(Matrix(dopasowanie.matrix(k["face"], dopasowanie.feature_of(name))))
    head = [ob for ob in set(bpy.data.objects) - before if ob.parent is None]
    _, root = scena.body(podglad.TEMPLATES, skin, WARP)
    before = set(bpy.data.objects)
    podglad.load_glb(os.path.join(src, starty.base_of(entry["id"]) + ".glb"), root, skin, WARP)
    worn = [ob for ob in set(bpy.data.objects) - before if ob.type == "MESH"]
    layers = {ob.name.split(".")[0]: ob for ob in worn if not ob.name.startswith(("Body_", "Icosphere"))}
    b = entry["scales"]
    up = bpy.data.objects.new("glowa_s", None)
    bpy.context.scene.collection.objects.link(up)
    for ob in head:
        ob.parent = up
    root.scale, root.location = (b["width"], b["depth"], b["height"]), (0, 0, 0)
    at = scena.HEAD_AT * b["height"] + 0.6 * (b["head"] - b["height"])  # the neck stays where it is
    up.scale, up.location = (b["head"],) * 3, (0, 0, at)
    return layers, at, b["head"]


def shoot(at, scale, cell, path):
    sc = bpy.context.scene
    scena.studio(res=(cell["w"] * OVER, cell["h"] * OVER), samples=48)
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    high = WIDE * cell["h"] / cell["w"]
    # the crowns stand by the figure's own height, half as far apart as in life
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
    a.add_argument("--src", required=True)
    a.add_argument("--maps", required=True)
    a.add_argument("--cells", default=os.path.join(REPO, "art/zespol/kreator/startowe"))
    a.add_argument("--out", default=os.path.join(REPO, "art/ui"))
    a.add_argument("--only")
    a.add_argument("--women", action="store_true", help="ui_starters_k_01/02.png")
    o = a.parse_args()
    data = looks()
    if o.women:
        women(data)
        o.cells += "_k"
    atlas.TABS = {"outfit": "stroj"}
    os.makedirs(o.cells, exist_ok=True)
    only = o.only.split(",") if o.only else None
    for entry in data["outfits"]:
        path = os.path.join(o.cells, entry["id"] + ".png")
        if entry["id"] in only if only else not os.path.exists(path):
            layers, at, scale = build(entry, data["colors"], o.src)
            starty.dress(layers, entry["id"], o.src, o.maps, o.cells)
            shoot(at, scale, data["cell"], path)
            Image.fromarray((atlas.bleed(half(path)) * 255).round().astype("uint8"), "RGBA").save(path)
            print(entry["id"], flush=True)
    if all(os.path.exists(os.path.join(o.cells, h["id"] + ".png")) for h in data["outfits"]):
        for name in data["sheets"]:
            sheet = Image.new("RGBA", (atlas.SIDE, atlas.SIDE))
            for h in data["outfits"]:
                if h["cell"]["sheet"] == name:
                    sheet.paste(soft(Image.open(os.path.join(o.cells, h["id"] + ".png"))), (h["cell"]["x"], h["cell"]["y"]))
            if data["tab"] and name == data["tab"]["sheet"]:
                icon = atlas.icons()["outfit"][atlas.GUARD:-atlas.GUARD, atlas.GUARD:-atlas.GUARD]
                sheet.paste(Image.fromarray((atlas.bleed(icon) * 255).round().astype("uint8"), "RGBA"),
                            (data["tab"]["x"], data["tab"]["y"]))
            sheet.save(os.path.join(o.out, name))


if __name__ == "__main__":
    main()
