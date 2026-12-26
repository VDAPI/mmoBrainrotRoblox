"""The atlas of the look picker's tiles: ui_looks_01..03.png and LookTiles.luau (Data/LookTiles in the game).
The contract: docs/zespol/kreator/okno/OKNO.md, "Miniatury"; the framing is the accepted mock-up's (okno/rendery.py).

    GLOWA_THREADS=2 python -I atlas.py                      renders what the buffer lacks, then packs
    python -I atlas.py --only detail_feather,paint_rune     renders these again (ids, base_<frame>, tabs)
    python -I atlas.py --all                                renders everything again
    python -I atlas.py --pack                               packs the buffer as it is
        [--out DIR]    everything goes there; default: the sheets to art/ui, LookTiles.luau to src/shared/Data, the
                       buffer to art/zespol/kreator/atlas. The buffer is DIR/warstwy/<id>__<n>_<kind>.png
        [--women]      the women's own sheets: ui_looks_k_01.png ..., Data/LookTilesK.luau, the buffer warstwy_k (her
                       faces, brows and hairstyles, the ornaments, paints and silhouettes on her)
        [--check PNG]  every tile put together from the finished sheets as the game does it, in two sets of colours

A tile is flat pictures laid over each other, each multiplied by a colour. They are rendered apart, every one with holes
where the others hide it, so their coverages add up to the whole; `stack` turns them into pictures that give the same
whole when laid over each other (no dark line where two meet), and `bleed` gives the see-through pixels round an edge
that edge's colour, since the game's filter mixes them in.
"""

import argparse
import importlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, HERE)
ICONS = os.path.join(REPO, "docs/zespol/kreator/okno/ikony")
TEMPLATES = "/mnt/project-files/stroje-warstwowe/szablony"

SIDE, MOST = 1024, 3
GUARD = 1  # px round every cell, rendered too: the filter at a tile's edge must not reach the next cell
OVER = 2  # rendered this many times larger
BAKED = 0xDC / 0xFF  # Logic/LookTileArt.BAKED
WHITE = "#DCDCDC"
EYES = "#5C3C24"
KINDS = {"skin": "skin", "own": None, "hair": "hair", "paint": "paint"}  # a layer's kind -> its tint

HAIRS = ["hair_" + h for h in ("short fringe charmer slicked curls bob long straight mane ponytail sidetail braid "
                               "twinbraids warrior bun").split()]
BEARDS = ["beard_" + b for b in ("stubble moustache goatee vandyke chinstrap short full bushy long handlebar "
                                 "muttonchops forked braided sage twinbraids").split()]
DETAILS = ["detail_" + d for d in "headband earrings eyepatch feather beads monocle circlet".split()]
PAINTS = ["paint_" + p for p in "freckles stripes band cheeks ash chin rune tribal half".split()]
BROWS = [f"brows_{i}" for i in range(1, 7)]
FACES = ["face_" + f for f in "calm stern young weary scarred bearded freckled sharp".split()]
BODIES = {"body_slim": (3, -10, -8, 0, -8), "body_average": (0, 0, 0, 0, 0), "body_broad": (0, 12, 8, 0, 8),
          "body_tall": (16, -3, -3, -4, 0), "body_stocky": (-14, 10, 12, 4, 8), "body_heroic": (10, 8, 4, -4, 4)}
NONE = {"hair_shaved": "hair", "beard_none": "beard", "detail_none": "detail", "paint_none": "paint"}
TABS = {"face": "twarz", "hair": "wlosy", "beard": "zarost", "extras": "ozdoby", "body": "sylwetka"}
TAB_SIZE = 64

# frame: the cell (about the tile on a 1080p screen, or more), the camera, the part of its square picture the tile shows
# (centre x, centre y, width, in the picture's widths) and `focus`, what a lower tile keeps (0 the top, 1 the bottom).
FRAMES = {
    "face": dict(size=(189, 168), az=10, el=3, dist=2.85, z=0.0, view=(0.5, 0.543, 1.0), focus=0.30),
    "hair": dict(size=(126, 147), az=28, el=5, dist=4.7, z=-0.20, view=(0.437, 0.510, 0.78), focus=0.12),
    "beard": dict(size=(126, 147), az=28, el=5, dist=5.4, z=-0.52, view=(0.504, 0.612, 0.72), focus=0.2),
    "brows": dict(size=(126, 63), az=0, el=2, dist=4.4, z=0.12, lens=110, view=(0.5, 0.5, 0.5814), focus=0.5),
    "body": dict(size=(123, 328), az=22, el=4, dist=25.6, z=2.6, lens=140, view=(0.5, 0.4157, 0.395), focus=1),
    "detail": dict(size=(126, 121), az=14, el=4, dist=4.7, z=0.07, view=(0.5, 0.5, 0.62), focus=0.4),
    # the feather stands high over the head: the same head from farther away
    "feather": dict(size=(126, 121), az=14, el=4, dist=4.7, z=0.14, view=(0.485, 0.5, 0.80), focus=0.1),
    "paint": dict(size=(126, 121), az=8, el=2, dist=3.2, z=-0.04, view=(0.5, 0.5, 0.84), focus=0.5),
}
FRAME_OF = {**dict.fromkeys(FACES, "face"), **dict.fromkeys(HAIRS, "hair"), **dict.fromkeys(BEARDS, "beard"),
            **dict.fromkeys(BROWS, "brows"), **dict.fromkeys(BODIES, "body"), **dict.fromkeys(DETAILS, "detail"),
            "detail_feather": "feather", **dict.fromkeys(PAINTS, "paint")}
BASES = ["base_" + f for f in ("hair", "beard", "brows", "detail", "feather", "paint")]
# what the figure wears where the tile is about something else: (face, brows, hair), the hair of the ornaments and paints
PLAIN, OPEN = ("face_calm", "brows_1", "hair_short"), "hair_warrior"
NAME, DATA, WARP = "ui_looks", "LookTiles", None


def women():
    """Turns the module to the women's set (Data/LookTilesK)."""
    global HAIRS, BEARDS, BROWS, FACES, NONE, TABS, FRAME_OF, BASES, PLAIN, OPEN, NAME, DATA, WARP, FRAMES
    sys.path.insert(0, os.path.dirname(HERE))
    import cialo_k
    HAIRS = ["hair_k_" + h for h in ("pixie bob curls waves fringe halfup highpony lowpony sidebraid twinbraids crown "
                                     "chignon").split()]
    BEARDS, TABS = [], {}
    BROWS = [f"brows_k{i}" for i in range(1, 5)]
    FACES = ["face_k_" + f for f in "mila vera runa sana".split()]
    NONE = {k: v for k, v in NONE.items() if v in ("detail", "paint")}
    FRAMES = {k: v for k, v in FRAMES.items() if k != "beard"}
    FRAME_OF = {**dict.fromkeys(FACES, "face"), **dict.fromkeys(HAIRS, "hair"), **dict.fromkeys(BROWS, "brows"),
                **{k: v for k, v in FRAME_OF.items() if v in ("body", "detail", "feather", "paint")}}
    # the side braid hangs on her left: seen from there
    FRAMES["hair_left"] = {**FRAMES["hair"], "az": -28, "view": (0.563, 0.510, 0.78)}
    FRAME_OF["hair_k_sidebraid"] = "hair_left"
    FRAMES["body"] = {**FRAMES["body"], "size": (114, 304)}  # so that two sheets hold it all
    BASES = [b for b in BASES if b != "base_beard"] + ["base_hair_left"]
    PLAIN, OPEN = ("face_k_vera", "brows_k2", "hair_k_crown"), "hair_k_crown"
    NAME, DATA, WARP = "ui_looks_k", "LookTilesK", cialo_k.Warp("k3")


# ---- the scene ----------------------------------------------------------------------------------------------------

def eye_paint(c):
    """rendery.eye_paint: the eye's texture greys the iris, so its paint is richer than the swatch."""
    import colorsys
    h, s, v = colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    return "#%02X%02X%02X" % tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, min(1, s * 1.35), min(1, v * 1.15)))


_now = {}


def figure(face=None, brow=None, hair=None, thing=None, paint=None):
    """The scene: {group: [objects]}. "skin" the head, "own" the eyes and the hair's rings, "hair" the brows and the
    hair, "thing" / "thing_hair" the choice's own meshes, "body" the body (skin and shirt in one). The next choice on
    the same head keeps the scene and changes only its meshes."""
    import bpy
    import rzezba as rz
    import scena
    import twarze
    face = face or PLAIN[0]
    if _now.get("head") != (face, brow, hair):
        _now.clear()
        scena.clear()
        shape, look = twarze.FACES[face]
        s = rz.Sculpt(shape)
        h = scena.head(s, look, WHITE, eye_paint(EYES))
        g = {"skin": [h["glowa"]], "own": [h["oczy"]], "hair": []}
        if brow:
            g["hair"].append(scena.brows(s, brow, WHITE))
        if hair:
            own, tinted = meshes(hair, face)
            g["own"] += own
            g["hair"] += tinted
        b, root = scena.body(TEMPLATES, WHITE, WARP)
        g["body"] = list(b.parts.values())
        _now.update(head=(face, brow, hair), g=g, root=root, skin=h["glowa"].data.materials[0], things=[])
    for ob in _now["things"]:
        bpy.data.objects.remove(ob)
    own, tinted = meshes(thing, face) if thing else ([], [])
    _now["things"] = own + tinted
    _now["g"]["skin"][0].data.materials[0] = paint_material(paint) if paint else _now["skin"]
    bpy.context.view_layer.update()
    return {k: list(v) for k, v in _now["g"].items()} | {"thing": own, "thing_hair": tinted}, _now["root"]


def meshes(name, face):
    """([objects in their own colours], [objects in the hair's]) of a hairstyle, a beard, a detail or the brows."""
    from mathutils import Matrix
    import dopasowanie
    import rzezba as rz
    import scena
    import twarze
    import wlosy
    kind = name.split("_")[0]
    if kind == "brows":
        return [], [scena.brows(rz.Sculpt(twarze.FACES[face][0]), name, WHITE)]
    module = importlib.import_module({"hair": "fryzury.", "beard": "zarost.", "detail": "detale."}[kind] + name)
    if hasattr(module, "build_face"):  # the stubble: a see-through mesh of this very face
        v, nor, uv, q = module.build_face(face)
        return [], [scena.wear(scena.mesh(name, v, q, nor, uv), module.material(WHITE))]
    own, tinted = [], []
    for role, ob in wlosy.to_blender(dopasowanie.settled(name, module.build()), name, WHITE).items():
        if kind != "hair":
            ob.data.transform(Matrix(dopasowanie.matrix(face, dopasowanie.feature_of(name))))
        (tinted if role.startswith("hair") else own).append(ob)
    return own, tinted


def paint_material(name):
    """The paint alone, white, lit like the skin it lies on; a hole everywhere else."""
    import bpy
    import malunki
    import scena
    p = np.asarray(malunki.PAINTS[name](), float)
    p[..., :3] *= BAKED
    m = scena.material("malunek", WHITE, Image.fromarray(p.round().astype("uint8"), "RGBA"), rough=0.62)
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    under = out.inputs["Surface"].links[0].from_socket
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    mix, hold = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeHoldout")
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(hold.outputs[0], mix.inputs[1])
    nt.links.new(under, mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return bpy.data.materials[m.name]


def hole():
    import bpy
    m = bpy.data.materials.get("dziura")
    if not m:
        m = bpy.data.materials.new("dziura")
        m.use_nodes = True
        h = m.node_tree.nodes.new("ShaderNodeHoldout")
        m.node_tree.links.new(h.outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def show(g, group):
    """Only `group` is seen, everything else cuts holes in it."""
    import bpy
    for ob in g["body"]:  # one mesh with skin and cloth
        for sl in ob.material_slots:
            keep = ob.get("m" + str(sl.slot_index)) or sl.material.name
            ob["m" + str(sl.slot_index)] = keep
            sl.material = bpy.data.materials[keep] if group == ("skin" if "Skin" in keep else "own") else hole()
    for k, obs in g.items():
        if k != "body":
            for ob in obs:
                ob.is_holdout = k != group


def shoot(frame, feet=0.0):
    """The cell with its guard, RGBA with the colour multiplied by the alpha, floats 0..1."""
    import bpy
    import scena
    f = FRAMES[frame]
    w, h = f["size"]
    sc = bpy.context.scene
    if not sc.world:
        scena.studio(samples=32)
        sc.render.film_transparent = True
        sc.render.image_settings.color_mode = "RGBA"
    sc.render.resolution_x, sc.render.resolution_y = (w + 2 * GUARD) * OVER, (h + 2 * GUARD) * OVER
    cam = scena.camera(f["az"], f["el"], f["dist"], (0, 0, f["z"] + feet), f.get("lens", 70))
    x, y, part = f["view"]
    part *= (w + 2 * GUARD) / w
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.lens /= part
    cam.data.shift_x, cam.data.shift_y = (x - 0.5) / part, (0.5 - y) / part
    sc.camera = cam
    sc.render.filepath = path = os.path.join(scena.TMP, "warstwa.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    a = np.asarray(Image.open(path).convert("RGBA"), float) / 255
    a[..., :3] *= a[..., 3:]
    return a.reshape(h + 2 * GUARD, OVER, w + 2 * GUARD, OVER, 4).mean((1, 3))


# ---- from renders to layers -----------------------------------------------------------------------------------------

def stack(raw, reach=3):
    """`raw`: layers from the bottom up, each only where it is seen. -> the same as pictures to lay over each other: a
    layer is made whole where the ones above it let it through, and runs on `reach` px under them."""
    out = []
    total = sum(r[..., 3] for r in raw)
    for i, r in enumerate(raw):
        let = 1 - sum((q[..., 3] for q in raw[i + 1:]), np.zeros(total.shape))
        a = np.where(let > 0.04, r[..., 3] / np.maximum(let, 0.04), 0).clip(0, 1)
        a[a < 0.012] = 0
        c = r[..., :3] / np.maximum(r[..., 3:], 1e-6)
        sure = r[..., 3] > 0.35  # a thin sliver's own colour is noise
        if sure.any():
            _, at = distance_transform_edt(~sure, return_indices=True)
            c = np.where(sure[..., None], c, c[tuple(at)])
        whole = a > 0.97
        if i < len(raw) - 1 and whole.any():
            d, at = distance_transform_edt(~whole, return_indices=True)
            under = (d > 0) & (d <= reach) & (total > 0.985) & (let <= 0.04)
            a = np.where(under, 1, a)
            c = np.where(under[..., None], c[tuple(at)], c)
        out.append(np.dstack([c, a]).clip(0, 1))
    return out


def bleed(a):
    """See-through pixels take the colour of the nearest seen one."""
    seen = a[..., 3] > 0
    if not seen.any() or seen.all():
        return a
    _, at = distance_transform_edt(~seen, return_indices=True)
    a = a.copy()
    a[..., :3] = np.where(seen[..., None], a[..., :3], a[..., :3][tuple(at)])
    return a


def icons():
    """The tabs' pictures, from their svg through the browser."""
    out = {}
    for tab, file in TABS.items():
        svg = open(os.path.join(ICONS, file + ".svg"), encoding="utf-8").read()
        n = TAB_SIZE * 4
        with tempfile.TemporaryDirectory() as d:
            page = os.path.join(d, "i.html")
            with open(page, "w", encoding="utf-8") as fh:
                fh.write(f"<style>*{{margin:0}}svg{{display:block;width:{n}px;height:{n}px}}</style>{svg}")
            subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                            "--disable-background-networking", "--disable-component-update",
                            "--default-background-color=00000000", f"--user-data-dir={d}/p", f"--window-size={n},{n}",
                            f"--screenshot={d}/i.png", "file://" + page], check=True, capture_output=True, timeout=120)
            a = np.asarray(Image.open(d + "/i.png").convert("RGBA").crop((0, 0, n, n)), float) / 255
        a[..., :3] *= a[..., 3:]
        a = a.reshape(TAB_SIZE, 4, TAB_SIZE, 4, 4).mean((1, 3))
        a[..., :3] /= np.maximum(a[..., 3:], 1e-6)
        out[tab] = np.pad(a, ((GUARD, GUARD), (GUARD, GUARD), (0, 0)))
    return out


def body(name):
    """rendery.silhouettes: the plain figure with the preset's scales (Data/BodyLooks), its feet on one line."""
    import bpy
    import scena
    _now.clear()
    h, w, d, e, p = BODIES[name]
    g, root = figure(brow=PLAIN[1], hair=PLAIN[2])
    _now.clear()  # its scales are not for the next one
    pr = 1 + p * 0.15 / 20
    h, w, d, e = 1 + h * 0.15 / 20, (1 + w * 0.2 / 20) * pr, (1 + d * 0.2 / 20) * pr, 1 + e * 0.15 / 20
    up = bpy.data.objects.new("glowa_s", None)
    bpy.context.scene.collection.objects.link(up)
    for k, obs in g.items():
        for ob in obs if k != "body" else ():
            ob.parent = up
    root.scale, root.location = (w, d, h), (0, 0, 0)
    up.scale, up.location = (e, e, e), (0, 0, scena.HEAD_AT * h)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    feet = math.inf
    for ob in g["body"]:
        if ob.hide_render:
            continue
        ev = ob.evaluated_get(deps)
        m = np.array(ev.matrix_world)
        v = np.empty(len(ev.data.vertices) * 3)
        ev.data.vertices.foreach_get("co", v)
        feet = min(feet, (v.reshape(-1, 3) @ m[2, :3] + m[2, 3]).min())
    return g, feet


def layers(i):
    """[(kind, picture)] of one buffer entry, from the bottom up."""
    import twarze
    if i == "tabs":
        return list(icons().items())
    base = i.startswith("base_")
    frame = i[5:] if base else FRAME_OF[i]
    feet = 0.0
    want = [("skin", "skin"), ("own", "own"), ("hair", "hair")]  # group, kind
    if frame == "face":
        g, _ = figure(i, twarze.BROWS[i], PLAIN[2])
    elif frame == "body":
        g, feet = body(i)
    elif i in ("base_hair", "base_hair_left", "base_beard"):
        g, _ = figure(brow=PLAIN[1], hair=PLAIN[2] if frame == "beard" else None)
    elif i in ("base_detail", "base_feather"):
        g, _ = figure(brow=PLAIN[1], hair=PLAIN[2])
    elif i == "base_paint":
        g, _ = figure(brow=PLAIN[1], hair=OPEN)
    elif i == "base_brows":
        g, _ = figure()
        want = want[:2]
    elif frame in ("hair", "hair_left", "beard", "brows"):
        g, _ = figure(thing=i)
        want = [("thing_hair", "hair"), ("thing", "own")]
    elif frame in ("detail", "feather"):
        g, _ = figure(brow=PLAIN[1], hair=PLAIN[2], thing=i)
        want = [("thing_hair", "hair"), ("thing", "own")]
    else:
        g, _ = figure(brow=PLAIN[1], hair=OPEN, paint=i)
        want = [("paint", "paint")]
        g["paint"], g["skin"] = g["skin"], []
    raw = []
    for group, kind in want:
        if g[group]:
            show(g, group)
            raw.append((kind, shoot(frame, feet)))
    pics = stack([r for _, r in raw])
    return [(k, p) for (k, _), p in zip(raw, pics) if (p[..., 3] > 0.05).sum() > 8]


def render(ids, buffer):
    os.makedirs(buffer, exist_ok=True)
    for n, i in enumerate(ids):
        made = layers(i)
        for f in os.listdir(buffer):
            if f.startswith(i + "__"):
                os.remove(os.path.join(buffer, f))
        for k, (kind, p) in enumerate(made):
            Image.fromarray((bleed(p) * 255 + 0.5).astype("uint8"), "RGBA").save(f"{buffer}/{i}__{k}_{kind}.png")
        print(f"WARSTWY {n + 1}/{len(ids)} {i}: {' '.join(k for k, _ in made)}", flush=True)


# ---- the sheets --------------------------------------------------------------------------------------------------

def pack(sizes):
    """{key: (w, h)} -> {key: (sheet, x, y)}, by the best short side of the free rectangles; the first order of the
    cells that needs the fewest sheets."""
    def run(order):
        free, at = [], {}
        for key in order:
            w, h = sizes[key]
            best = None
            for s, rects in enumerate(free):
                for x, y, fw, fh in rects:
                    if w <= fw and h <= fh:
                        score = (s, min(fw - w, fh - h), max(fw - w, fh - h), y, x)
                        if best is None or score < best[0]:
                            best = (score, s, x, y)
            if best is None:
                free.append([(0, 0, SIDE, SIDE)])
                best = (None, len(free) - 1, 0, 0)
            _, s, x, y = best
            at[key] = (s, x, y)
            cut = []
            for fx, fy, fw, fh in free[s]:
                if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                    cut.append((fx, fy, fw, fh))
                    continue
                if x > fx:
                    cut.append((fx, fy, x - fx, fh))
                if x + w < fx + fw:
                    cut.append((x + w, fy, fx + fw - x - w, fh))
                if y > fy:
                    cut.append((fx, fy, fw, y - fy))
                if y + h < fy + fh:
                    cut.append((fx, y + h, fw, fy + fh - y - h))
            free[s] = [a for n, a in enumerate(cut) if not any(
                b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3]
                and (a != b or m < n) for m, b in enumerate(cut) if m != n)]
        return at, len(free)

    keys = list(sizes)
    orders = [sorted(keys, key=lambda k: -sizes[k][1]), sorted(keys, key=lambda k: -sizes[k][0] * sizes[k][1]),
              sorted(keys, key=lambda k: -sizes[k][0])]
    shapes = sorted(set(sizes.values()), reverse=True)
    rng = np.random.default_rng(1)
    for _ in range(400):  # whole groups of one shape in another order
        rank = {s: r for s, r in zip(shapes, rng.permutation(len(shapes)))}
        orders.append(sorted(keys, key=lambda k: rank[sizes[k]]))
    best = None
    for o in orders:
        got = run(o)
        if best is None or got[1] < best[1]:
            best = got
        if best[1] <= MOST:
            break
    return best


HEAD = '''--!strict
-- Pictures of the look picker's tiles (UI/Components/LookPicker/Tile; docs/zespol/kreator/okno/OKNO.md, "Miniatury").
-- GENERATED by tools/postac/glowa/atlas.py together with the sheets; do not edit.
--
-- A tile is a few pictures laid over each other: `under` of its frame, the choice's own `layers`, `over` of the frame,
-- in this order. Every layer of one frame has the same size (w x h, the whole tile as the camera saw it), so they lie
-- exactly over each other; a tile of another shape shows a part of it (`focus`). The tinted layers are rendered in the
-- grey BAKED, the picked skin or hair colour multiplies them (Logic/LookTileArt.tint).

export type Layer = {
	sheet: string, -- a file of SHEETS; its id is in Data/UiArtSheets ("" or no row = not uploaded)
	x: number, -- the layer's rectangle on the sheet, in pixels
	y: number,
	w: number,
	h: number,
	tint: ("skin" | "hair" | "paint")?, -- which picked colour it takes; nil = its own colours
}

export type Frame = {
	under: { Layer }, -- the head without the choice (skin, the fixed colours, the brows)
	over: { Layer }, -- what lies over the choice (the short hair of the beards)
	focus: number, -- a lower tile: which part of the picture it keeps, 0 = the top, 1 = the bottom
}

export type Tile = { frame: string, layers: { Layer } }

local LookTiles = {}

'''
HEAD_K = '''--!strict
-- The women's pictures of the look picker's tiles (Data/LookTiles has the men's and the shapes): her faces, brows and
-- hairstyles, the ornaments, paints and silhouettes on her.
-- GENERATED by tools/postac/glowa/atlas.py --women together with the sheets; do not edit.

local Men = require("./LookTiles")

type Frame = Men.Frame
type Tile = Men.Tile

local LookTiles = {}

'''


def entries(buffer):
    """{id: [(kind, file)]} of the buffer, from the bottom up."""
    out = {}
    for f in sorted(q for q in os.listdir(buffer) if q.endswith(".png")):
        i, _, rest = f[:-4].partition("__")
        out.setdefault(i, []).append((rest.partition("_")[2], os.path.join(buffer, f)))
    return out


def build(out, buffer, luau):
    have = entries(buffer)
    keys = {}  # (id, n) -> the picture; ids in a fixed order, so the same buffer gives the same sheets
    for i in BASES + list(FRAME_OF) + ["tabs"] * bool(TABS):
        for n, (kind, f) in enumerate(have[i]):
            keys[(i, n)] = Image.open(f)
    at, count = pack({k: im.size for k, im in keys.items()})
    if count > MOST:
        raise SystemExit(f"{count} sheets, {MOST} allowed: make the cells of FRAMES smaller")
    names = [f"{NAME}_{s + 1:02}.png" for s in range(count)]
    sheets = [np.zeros((SIDE, SIDE, 4), "uint8") for _ in names]
    for k, im in keys.items():
        s, x, y = at[k]
        sheets[s][y:y + im.height, x:x + im.width] = np.asarray(im)
    for f in os.listdir(out):
        if re.fullmatch(NAME + r"_\d\d\.png", f):
            os.remove(os.path.join(out, f))
    for name, a in zip(names, sheets):
        Image.fromarray(a, "RGBA").save(os.path.join(out, name), optimize=True)

    def layer(i, n):
        (s, x, y), im, kind = at[(i, n)], keys[(i, n)], have[i][n][0]
        return dict(sheet=names[s], x=x + GUARD, y=y + GUARD, w=im.width - 2 * GUARD, h=im.height - 2 * GUARD,
                    tint=KINDS.get(kind))

    data = {"SHEETS": names, "frames": {}, "tiles": {}, "tabs": {}}
    for f, v in FRAMES.items():
        base = [layer("base_" + f, n) for n in range(len(have.get("base_" + f, [])))]
        cut = 2 if f == "beard" else len(base)  # the beards lie under the short hair
        data["frames"][f] = dict(under=base[:cut], over=base[cut:], focus=v["focus"])
    for i, f in list(FRAME_OF.items()) + list(NONE.items()):
        data["tiles"][i] = dict(frame=f, layers=[layer(i, n) for n in range(len(have.get(i, [])))])
    for n, (tab, _) in enumerate(have.get("tabs", [])):
        data["tabs"][tab] = {**layer("tabs", n), "tint": None}
    write(luau, buffer, data)
    used = sum(im.width * im.height for im in keys.values()) / (SIDE * SIDE * count)
    print(f"ARKUSZE {count}, warstw {len(keys)}, zajete {used:.0%}, KB "
          + " ".join(str(os.path.getsize(os.path.join(out, n)) // 1024) for n in names))
    return data


def write(luau, buffer, data):
    def row(v):
        tint = f', tint = "{v["tint"]}"' if v["tint"] else ""
        return f'{{ sheet = "{v["sheet"]}", x = {v["x"]}, y = {v["y"]}, w = {v["w"]}, h = {v["h"]}{tint} }}'

    def rows(name, vs, tab):
        if not vs:
            return f"{tab}{name} = {{}},\n"
        return f"{tab}{name} = {{\n" + "".join(f"{tab}\t{row(v)},\n" for v in vs) + f"{tab}}},\n"

    t = (HEAD if DATA == "LookTiles" else HEAD_K) + "LookTiles.SHEETS = { " + ", ".join(f'"{n}"' for n in data["SHEETS"]) + " } :: { string }\n\n"
    t += "LookTiles.frames = {\n"
    for f, v in data["frames"].items():
        t += f"\t{f} = {{\n" + rows("under", v["under"], "\t\t") + rows("over", v["over"], "\t\t")
        t += f"\t\tfocus = {v['focus']},\n\t}},\n"
    t += "} :: { [string]: Frame }\n\n-- The id of a choice (Data/ClassLooks, Data/BodyLooks.presets).\n"
    t += "LookTiles.tiles = {\n"
    for i, v in data["tiles"].items():
        t += f'\t{i} = {{\n\t\tframe = "{v["frame"]}",\n' + rows("layers", v["layers"], "\t\t") + "\t},\n"
    t += "} :: { [string]: Tile }\n\n"
    if data["tabs"]:
        t += "LookTiles.tabs = {\n" + "".join(f"\t{k} = {row(v)},\n" for k, v in data["tabs"].items())
        t += "} :: { [string]: Layer }\n\n"
    t += "return table.freeze(LookTiles)\n"
    with open(os.path.join(luau, DATA + ".luau"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(t)
    with open(os.path.join(buffer, "uklad.json"), "w", encoding="utf-8") as fh:  # for check(), the same numbers
        json.dump(data, fh)


# ---- the check: what the game draws -------------------------------------------------------------------------------

def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def tint(kind, picked):
    """Logic/LookTileArt.tint."""
    if not kind:
        return np.ones(3)
    c = rgb(picked[kind]) / BAKED
    if kind == "hair":
        c = 0.72 * c + 0.28 * np.array([0.57, 0.57, 0.60])
    return np.minimum(1, c)


def draw(data, sheets, i, w, h, picked, scale=1.0):
    """UI/Components/LookPicker/Tile: the board's colour, the glow, the layers; the filter mixes unmultiplied colours,
    as the game's does. w, h in the interface's px, `scale` screen px of one."""
    if i in data["tabs"]:
        ls, focus = [data["tabs"][i]], 0.5
    else:
        t = data["tiles"][i]
        f = data["frames"][t["frame"]]
        ls, focus = f["under"] + t["layers"] + f["over"], f["focus"]
    W, H = round(w * scale), round(h * scale)
    yy, xx = (np.mgrid[0:H, 0:W] + 0.5) / np.array([H, W])[:, None, None]
    glow = np.clip(1 - np.hypot((xx - 0.5) / 0.75, (yy - 0.42) / 0.70), 0, 1)[..., None] ** 1.5 * 0.75
    out = rgb("#232B40") * (1 - glow) + rgb("#5A6C9E") * glow
    for v in ls:
        if w / h >= v["w"] / v["h"]:  # LookTileArt.crop
            cw, ch = v["w"], v["w"] * h / w
            cx, cy = v["x"], v["y"] + (v["h"] - ch) * focus
        else:
            cw, ch = v["h"] * w / h, v["h"]
            cx, cy = v["x"] + (v["w"] - cw) / 2, v["y"]
        at = [cy + yy * ch - 0.5, cx + xx * cw - 0.5]
        a = np.stack([map_coordinates(sheets[v["sheet"]][..., c], at, order=1, mode="nearest") for c in range(4)], -1)
        out = out * (1 - a[..., 3:]) + a[..., :3] * tint(v["tint"], picked) * a[..., 3:]
    return Image.fromarray((out.clip(0, 1) * 255 + 0.5).astype("uint8"))


SETS = (dict(skin="#E3B992", hair="#8A3A1E", paint="#3A5E9A"), dict(skin="#6E442C", hair="#C9A86A", paint="#E6E0D2"))


def check(out, buffer, path):
    """Two sets of colours beside each other, every tile at its size on a PC (Logic/LookLayout), then a phone's."""
    data = json.load(open(os.path.join(buffer, "uklad.json"), encoding="utf-8"))
    sheets = {n: np.asarray(Image.open(os.path.join(out, n)), float) / 255 for n in data["SHEETS"]}
    if DATA == "LookTilesK":
        check_women(data, sheets, path)
        return
    beard, hair = ["beard_none"] + BEARDS, HAIRS + ["hair_shaved"]
    pc = [(FACES[:4], 189, 168), (FACES[4:], 189, 168), (BROWS, 112, 58)]
    pc += [(q[k:k + 6], 123, 143) for q in (hair, beard) for k in range(0, 16, 6)]
    pc += [(["detail_none"] + DETAILS[:5], 123, 118), (DETAILS[5:], 123, 118)]
    pc += [(["paint_none"] + PAINTS[:5], 123, 118), (PAINTS[5:], 123, 118), (list(BODIES), 123, 328)]
    tel = [(FACES[:5], 162, 115), (hair[4:12], 105, 87), (beard[7:15], 105, 87), (DETAILS, 105, 95),
           (PAINTS[1:], 105, 95), (list(BODIES), 76, 273), (list(TABS), 28, 28)]
    gap = 7
    columns = []
    for rows, picked, scale in ((pc, SETS[0], 1), (pc, SETS[1], 1), (tel, SETS[0], 1), (tel, SETS[1], 1)):
        ims = [[draw(data, sheets, i, w, h, picked, scale) for i in ids] for ids, w, h in rows]
        width = max(sum(q.width + gap for q in r) for r in ims) + gap
        c = Image.new("RGB", (width, sum(r[0].height + gap for r in ims) + gap), (31, 36, 54))
        y = gap
        for r in ims:
            x = gap
            for q in r:
                c.paste(q, (x, y))
                x += q.width + gap
            y += r[0].height + gap
        columns.append(c)
    big = Image.new("RGB", (columns[0].width * 2 + columns[2].width + 40,
                            max(columns[0].height, columns[2].height + columns[3].height)), (31, 36, 54))
    big.paste(columns[0], (0, 0))
    big.paste(columns[1], (columns[0].width + 20, 0))
    big.paste(columns[2], (columns[0].width * 2 + 40, 0))
    big.paste(columns[3], (columns[0].width * 2 + 40, columns[2].height))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    big.save(path)
    print("KONTROLA", path, big.size)


def check_women(data, sheets, path):
    rows = [(FACES, 189, 168), (BROWS, 112, 58), (HAIRS[:6], 123, 143), (HAIRS[6:], 123, 143),
            (["detail_none"] + DETAILS[:5], 123, 118), (DETAILS[5:], 123, 118), (["paint_none"] + PAINTS[:5], 123, 118),
            (PAINTS[5:], 123, 118), (list(BODIES), 123, 328)]
    gap = 7
    big = Image.new("RGB", (1640, sum(h + gap for _, _, h in rows) + gap), (31, 36, 54))
    for side, picked in enumerate(SETS):
        y = gap
        for ids, w, h in rows:
            for n, i in enumerate(ids):
                big.paste(draw(data, sheets, i, w, h, picked), (side * 820 + gap + n * (w + gap), y))
            y += h + gap
    big.save(path)
    print("KONTROLA", path, big.size)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out")
    a.add_argument("--only", default="")
    a.add_argument("--all", action="store_true")
    a.add_argument("--pack", action="store_true")
    a.add_argument("--check")
    a.add_argument("--women", action="store_true")
    o = a.parse_args()
    if o.women:
        women()
    out, luau = o.out or os.path.join(REPO, "art/ui"), o.out or os.path.join(REPO, "src/shared/Data")
    buffer = os.path.join(o.out or os.path.join(REPO, "art/zespol/kreator/atlas"), "warstwy" + "_k" * o.women)
    os.makedirs(buffer, exist_ok=True)
    every = BASES + list(FRAME_OF) + ["tabs"] * bool(TABS)
    only = [i for i in o.only.split(",") if i]
    wrong = [i for i in only if i not in every]
    if wrong:
        raise SystemExit("no such id: " + " ".join(wrong))
    have = entries(buffer)
    if not o.pack:
        render([i for i in every if o.all or i in only or i not in have], buffer)
    build(out, buffer, luau)
    if o.check:
        check(out, buffer, o.check)


if __name__ == "__main__":
    main()
