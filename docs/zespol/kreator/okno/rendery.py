"""Renders for the creator mock-up (kreator.okno): the tile layers and the big previews, transparent background.

    GLOWA_THREADS=2 /tmp/bpyenv/bin/python -I rendery.py OUT kafle|podglad|sylwetki [id ...]

kafle: the same three layers the game's atlas would have (OKNO.md, "Miniatury"): every tile has one camera.
  <face>__skora.png   skin alone, white, to be tinted with the skin colour
  <face>__stale.png   eyes and the shirt, never tinted
  broda_baza__*, broda_wlosy__wlosy  the bare face and its short hair for the beard tiles, which have their own camera
  <hair|beard|brows>__wlosy.png  hair alone (the head cuts it where it hides it), white, tinted with the hair colour
podglad: the picked look in the class outfit for the head camera and the full camera.
sylwetki: the six silhouettes of Data/BodyLooks.presets on the plain figure, in the same three layers.
"""

import colorsys
import importlib
import math
import os
import sys

import bpy  # noqa: F401,I001
from mathutils import Matrix

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4))
sys.path.insert(0, os.path.join(REPO, "tools/postac/glowa"))
import dopasowanie  # noqa: E402
import rzezba as rz  # noqa: E402
import scena  # noqa: E402
import twarze  # noqa: E402
import wlosy  # noqa: E402

OUT, MODE, ONLY = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(OUT, exist_ok=True)
TEMPLATES = "/mnt/project-files/stroje-warstwowe/szablony"
OUTFIT = "/mnt/project-files/zespol/postac/R10/baza_wojownik/v4_baza_wojownik.glb"
WHITE = "#DCDCDC"
HAIRS = ["short", "fringe", "charmer", "slicked", "curls", "bob", "long", "straight", "mane", "ponytail", "sidetail",
         "braid", "twinbraids", "warrior", "bun"]
BEARDS = ["stubble", "moustache", "goatee", "vandyke", "chinstrap", "short", "full", "bushy", "long", "handlebar",
          "muttonchops", "forked", "braided", "sage", "twinbraids"]
FACE = dict(az=10, el=3, dist=2.85, target=(0, 0, 0.0))  # brows to chin, from the front: the faces must differ
TILE = dict(az=28, el=5, dist=4.7, target=(0, 0, -0.20))
BEARD = dict(az=28, el=5, dist=5.4, target=(0, 0, -0.52))  # farther and lower: the longest braids end inside the tile


def eye_paint(c):
    """The colour the eye model gets for a picked swatch: the texture's light and shadow grey the iris, so the paint is
    richer than the swatch and the iris on the screen reads as the swatch."""
    h, s, v = colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    return "#%02X%02X%02X" % tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, min(1, s * 1.35), min(1, v * 1.15)))


def film(res, samples):
    scena.studio(res=res, samples=samples)
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    return sc


def shoot(path, az, el, dist, target, lens=70):
    sc = bpy.context.scene
    cam = scena.camera(az, el, dist, target, lens)
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print("ZROBIONE", path, flush=True)


def figure(face, brow, hair=None, beard=None, color=WHITE, skin=WHITE, eyes="#5C3C24", outfit=False):
    """The scene; {group: objects} of the skin, the fixed colours and the hair."""
    scena.clear()
    shape, look = twarze.FACES[face]
    s = rz.Sculpt(shape)
    h = scena.head(s, look, skin, eye_paint(eyes))
    g = {"skora": [h["glowa"]], "stale": [h["oczy"]], "wlosy": []}
    if brow:
        g["wlosy"].append(scena.brows(s, brow, color))
    for name, folder in ((hair, "fryzury"), (beard, "zarost")):
        if not name:
            continue
        module = importlib.import_module(f"{folder}.{name}")
        if hasattr(module, "build_face"):  # the stubble: a see-through mesh of this very face
            v, nor, uv, q = module.build_face(face)
            ob = scena.mesh(name, v, q, nor, uv)
            scena.wear(ob, module.material(color))
            g["wlosy"].append(ob)
            continue
        for role, ob in wlosy.to_blender(dopasowanie.settled(name, module.build()), name, color).items():
            if folder == "zarost":
                ob.data.transform(Matrix(dopasowanie.matrix(face, dopasowanie.feature_of(name))))
            g["wlosy" if role.startswith("hair") else "stale"].append(ob)
    b, root = scena.body(TEMPLATES, skin)
    g["cialo"] = [ob for ob in b.parts.values()]
    if outfit:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=OUTFIT)
        for ob in set(bpy.data.objects) - before:
            if ob.parent is None:
                ob.parent = root
    return g, root


def hole():
    m = bpy.data.materials.get("dziura") or bpy.data.materials.new("dziura")
    m.use_nodes = True
    nt = m.node_tree
    if not nt.nodes.get("Holdout"):
        h = nt.nodes.new("ShaderNodeHoldout")
        nt.links.new(h.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def only(g, layer):
    for ob in g["cialo"]:  # one mesh with skin and cloth: the other layer's material becomes a hole
        for sl in ob.material_slots:
            keep = ob.get("m" + str(sl.slot_index)) or sl.material.name
            ob["m" + str(sl.slot_index)] = keep
            mine = "skora" if "Skin" in keep else "stale"
            sl.material = bpy.data.materials[keep] if mine == layer else hole()
    for k, obs in g.items():
        if k == "cialo":
            continue
        for ob in obs:
            ob.is_holdout = k != layer
            # the hair layer is laid over the others, so nothing behind it needs a hole for it
            if k == "wlosy" and layer != "wlosy":
                ob.hide_render = True
            elif k == "wlosy":
                ob.hide_render = False


def tiles():
    for f in twarze.FACES:
        if ONLY and f not in ONLY:
            continue
        g, _ = figure(f, twarze.BROWS[f])
        film((348, 348), 32)
        for layer in ("skora", "stale", "wlosy"):
            only(g, layer)
            shoot(f"{OUT}/{f}__{layer}.png", **TILE)
    for f in twarze.FACES:  # the face tiles: every face in the same short hair with its own brows
        if ONLY and f"twarz_{f}" not in ONLY:
            continue
        g, _ = figure(f, twarze.BROWS[f], "hair_short")
        film((348, 348), 32)
        for layer in ("skora", "stale", "wlosy"):
            only(g, layer)
            shoot(f"{OUT}/twarz_{f}__{layer}.png", **FACE)
    if not ONLY or "broda_baza" in ONLY:  # the beards' base: their camera, the plain face and the short hair apart
        g, _ = figure("face_calm", twarze.BROWS["face_calm"])
        film((348, 348), 32)
        for layer in ("skora", "stale", "wlosy"):
            only(g, layer)
            shoot(f"{OUT}/broda_baza__{layer}.png", **BEARD)
        g, _ = figure("face_calm", None, "hair_short")
        film((348, 348), 32)
        only(g, "wlosy")
        shoot(f"{OUT}/broda_wlosy__wlosy.png", **BEARD)
    for n in [f"hair_{h}" for h in HAIRS] + [f"beard_{b}" for b in BEARDS]:
        if ONLY and n not in ONLY:
            continue
        g, _ = figure("face_calm", None, n if n[0] == "h" else None, n if n[0] == "b" else None)
        film((348, 348), 32)
        only(g, "wlosy")
        cam = TILE if n[0] == "h" else BEARD
        shoot(f"{OUT}/{n}__wlosy.png", **cam)
        if len(g["stale"]) > 1:  # rings, ties, beads: their own colours
            for ob in g["stale"][1:]:
                g.setdefault("ozdoby", []).append(ob)
            del g["stale"][1:]
            only(g, "ozdoby")
            shoot(f"{OUT}/{n}__ozdoby.png", **cam)
    for i in range(1, 7):
        n = f"brows_{i}"
        if ONLY and n not in ONLY:
            continue
        g, _ = figure("face_calm", n)
        film((348, 174), 32)
        only(g, "wlosy")
        shoot(f"{OUT}/{n}__wlosy.png", 0, 2, 4.4, (0, 0, 0.12), 110)
        if i == 1:
            for layer in ("skora", "stale"):
                only(g, layer)
                shoot(f"{OUT}/brwi__{layer}.png", 0, 2, 4.4, (0, 0, 0.12), 110)


LOOK = dict(face="face_calm", brow="brows_1", hair="hair_mane", color="#8A3A1E", skin="#E3B992", eyes="#5C3C24")


def previews():
    if "broda" in ONLY:
        figure(outfit=True, beard="beard_forked", **LOOK)
        film((1000, 1240), 48)
        shoot(f"{OUT}/glowa_broda.png", 20, 4, 6.8, (0, 0, -0.42))
        return
    figure(outfit=True, **LOOK)
    film((1000, 1240), 48)
    if not ONLY or "wlosy" in ONLY:
        shoot(f"{OUT}/glowa_wlosy.png", 38, 6, 7.4, (0, 0, -0.42))
    if not ONLY or "twarz" in ONLY:
        shoot(f"{OUT}/glowa_twarz.png", 12, 4, 6.4, (0, 0, -0.34))
    if not ONLY or "cala" in ONLY:
        shoot(f"{OUT}/cala.png", 25, 5, 13.0, (0, 0, -1.88))


# Data/BodyLooks.presets: height, width x proportion, depth x proportion, head (scales)
def scales():
    raw = {"body_slim": (3, -10, -8, 0, -8), "body_average": (0, 0, 0, 0, 0), "body_broad": (0, 12, 8, 0, 8),
           "body_tall": (16, -3, -3, -4, 0), "body_stocky": (-14, 10, 12, 4, 8), "body_heroic": (10, 8, 4, -4, 4)}
    out = {}
    for k, (h, w, d, e, p) in raw.items():
        pr = 1 + p * 0.15 / 20
        out[k] = (1 + h * 0.15 / 20, (1 + w * 0.2 / 20) * pr, (1 + d * 0.2 / 20) * pr, 1 + e * 0.15 / 20)
    return out


def silhouettes():
    for name, (h, w, d, e) in scales().items():
        if ONLY and name not in ONLY:
            continue
        g, root = figure("face_calm", "brows_1", "hair_short")
        head_z = scena.HEAD_AT
        up = bpy.data.objects.new("glowa_s", None)
        bpy.context.scene.collection.objects.link(up)
        body = {o for o in bpy.data.objects if o.parent == root}
        for ob in list(bpy.data.objects):
            if ob.parent is None and ob not in (root, up) and ob not in body:
                ob.parent = up
        root.scale = (w, d, h)
        root.location = (0, 0, 0)
        up.scale = (e, e, e)
        up.location = (0, 0, head_z * h)
        film((420, 760), 32)
        for layer in ("skora", "stale", "wlosy"):
            only(g, layer)
            shoot(f"{OUT}/{name}__{layer}.png", 22, 4, 25.6, (0, 0, 0.50), 140)


{"kafle": tiles, "podglad": previews, "sylwetki": silhouettes}[MODE]()
