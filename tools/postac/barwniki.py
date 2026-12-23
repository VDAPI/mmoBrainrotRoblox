"""Dye maps of the body B outfits (postac R11, 2026-12-23): one new colour map per outfit, nothing else to upload.

Roblox tints a SurfaceAppearance by a multiplier (`Color`), and with AlphaMode.TintMask only where the colour map's
alpha is opaque (creator-docs art/modeling/surface-appearance.md, "Tint mask"). A dye map is therefore the outfit's own
atlas with two changes: the main cloth is bleached (its shade, folds and wear kept, its hue taken out, its mean light
always LEVEL so one dye colour looks alike on every outfit), and alpha = where that cloth is. Skin, metal, leather,
embroidery and the other cloths keep their texels and alpha near 0, so no dye touches them. The outfit's normal, metalness and
roughness maps stay the ones already in the place (tools/studio/import_dyes.luau joins them).

The mask: the four R06 outfits have theirs (<v>_maska.png, painted by their scripts). For the others it is taken from
the atlas: inside the UVs of the cloth's layers (`layers`), the texels whose hue is the cloth's (`seed`, moved to the
median of what it finds), whatever their shade.

    python -I tools/postac/barwniki.py maps  --src DIR --out DIR [--only a,b] [--peek FILE.png]
    python -I tools/postac/barwniki.py pack  --maps DIR --out DIR         one FBX: a card per outfit, dye_<id>
    python -I tools/postac/barwniki.py board --src DIR --maps DIR --out FILE.png [--set outfit:dye,dye;...]
`--src` holds <id>.glb, <id>_atlas.png, <id>_normal.png, <id>_mr.png and, for R06, <id>_maska.png.
"""

import argparse
import math
import os
import re

import bpy  # noqa: I001 (first: bpy as a module brings mathutils)
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = 1024
LEVEL = 0.60  # the bleached cloth's mean (linear): folds and worn edges have room above it (Data/OutfitDyes.LEVEL)
DEPTH = 1.25  # a dye over the bleached cloth: 1 / LEVEL would give its swatch in full, less leaves it dyed cloth
SOFT = 0.12  # how much of the dye's purity the cloth takes away
HUE = 0.30  # how much of the cloth's own hue changes (dirt, faded edges) stays under the dye
ALPHA_MIN = 2  # never 0: tools and uploads drop the colour of fully transparent texels (1 % of a tint is not seen)

# skip: atlas boxes (x0, y0, x1, y1) of embroidery in the cloth's own hue. seed: the cloth's hue in the atlas; near: how far from it (chromaticity) a texel still is the cloth
OUTFITS = {
    "straznik_bramy": {"seed": "#3C5F70", "layers": ["Przeszywanica", "Koszula"]},
    "astrolog": {"seed": "#263C74", "layers": ["L2_Szata", "L3_Wierzch"]},
    "kaplan_switu": {"seed": "#C8C0AC", "layers": ["L2_Szata", "L3_Wierzch"], "near": 0.05},
    "straznik_lasu": {"seed": "#2C4A38", "layers": ["Kaftan", "Peleryna"], "near": 0.12},
    "rycerz_zmierzchu": {"seed": "#18244C", "layers": ["L2_Tabard", "L5_Peleryna"]},
    "mag_szronu": {"seed": "#3E2850", "layers": ["L2_Szata", "L3_Plaszcz"]},
    "zakon_lampy": {"seed": "#6A6850", "layers": ["L3_Komza", "L1_Przeszywanica"], "near": 0.05},
    "lowca_nocy": {"seed": "#2A3248", "layers": ["Peleryna"]},
    "najemnik_polnocy": {"seed": "#7A3024", "layers": ["L1_Spodnia", "L3_Plaszcz"], "skip": [(205, 215, 475, 545)]},
    "popielny_arcymag": {"seed": "#484240", "layers": ["L2_Szata", "L3_Plaszcz"], "near": 0.05},
    "wyrocznia": {"seed": "#1E5C5C", "layers": ["L2_Szata", "L3_Szal"]},
    "wydmowy_biegacz": {"seed": "#B07C34", "layers": ["Zawoj", "Szarfy"], "near": 0.06},
    "zelazny_lord": {"seed": "#641824", "layers": ["L2_Szata", "L5_Peleryna"]},
    "uczen_akademii": {"seed": "#601C34", "layers": ["L2_Szata", "L3_Plaszcz"]},
    "tropiciel": {"seed": "#4C5830", "layers": ["Kaftan", "Peleryna"], "near": 0.07},
    "pielgrzym": {"seed": "#54422E", "layers": ["L2_Habit", "L6_Kaptur"], "near": 0.05},
    "mieszczanin": {"mask": 0},
    "szlachcic": {"mask": 0},
    "wedrowiec": {"mask": 0},
    "zimowe_swieto": {"mask": 0},
}
ORDER = list(OUTFITS)


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hex_lin(h):
    h = h.lstrip("#")
    return lin(np.array([int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]))


def lum(c):
    return c @ np.array([0.2126, 0.7152, 0.0722])


def image(path, mode="RGB", size=SIZE):
    im = Image.open(path).convert(mode)
    if im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im).astype(np.float64) / 255


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    return {o.name: o for o in bpy.data.objects if o.type == "MESH"}


def uv_area(objs, names, grow=7):
    im = Image.new("L", (SIZE, SIZE))
    d = ImageDraw.Draw(im)
    for n in names:
        me = objs[n].data
        uv = me.uv_layers.active.data
        for p in me.polygons:
            d.polygon([(uv[k].uv.x * SIZE, (1 - uv[k].uv.y) * SIZE) for k in p.loop_indices], fill=255)
    return np.asarray(im.filter(ImageFilter.MaxFilter(grow))) > 0


def chroma(c):
    return (c + 0.004) / (c.sum(-1, keepdims=True) + 0.012)


def cloth_masks(oid, src, c):
    """The cloth's mask, one per layer: a cape and a coat of one hue may be painted in other shades, and each is
    bleached by its own mean."""
    cfg = OUTFITS[oid]
    if "mask" in cfg:
        # dust and wear are half in a painted mask: bleached but hardly tinted they would turn grey, so they count as
        # cloth (their light stays)
        return [np.clip((image(os.path.join(src, f"{oid}_maska.png"))[..., cfg["mask"]] - 0.12) / 0.3, 0, 1)]
    objs = load(os.path.join(src, f"{oid}.glb"))
    mr = os.path.join(src, f"{oid}_mr.png")
    metal = image(mr)[..., 2] if os.path.exists(mr) else np.zeros((SIZE, SIZE))
    ch, near = chroma(c), cfg.get("near", 0.08)
    out, taken = [], np.zeros((SIZE, SIZE), bool)
    seed, whole = chroma(hex_lin(cfg["seed"])), uv_area(objs, cfg["layers"])
    for _ in range(3):
        hit = whole & (np.linalg.norm(ch - seed, axis=-1) < near) & (lum(c) > 0.012)
        seed = np.median(ch[hit], axis=0)
    for layer in cfg["layers"]:
        area = uv_area(objs, [layer]) & ~taken
        taken |= area
        for x0, y0, x1, y1 in cfg.get("skip", ()):
            area[y0:y1, x0:x1] = False
        # a deep fold is a darker, purer hue of the same cloth: past the cloth's own saturation only a little distance,
        # and the darkest texels (little hue left to read) get twice the reach
        off, axis = ch - seed, seed - 1 / 3
        grey = np.linalg.norm(axis)
        along = off @ (axis / grey)
        side = np.linalg.norm(off - along[..., None] * axis / grey, axis=-1)
        along = np.where(along > 0, along * 0.35, along) if grey > 0.08 else along
        d = np.hypot(along, side) / (1 + np.clip((0.02 - lum(c)) / 0.015, 0, 1))
        # a narrow edge: a texel half in the mask is half bleached, grey under any dye
        m = np.clip((near * 1.1 - d) / (near * 0.2), 0, 1) * area * np.clip(1 - metal * 2, 0, 1)
        im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3))
        m = np.asarray(im).astype(np.float64) / 255
        if (m > 0.6).sum() > 400:
            out.append(m)
    return out


def bleach(c, m):
    """The cloth without its hue: its shade over its mean, with HUE of its own hue changes, at LEVEL."""
    w = m > 0.6
    mean = np.average(c[w], axis=0, weights=m[w])
    y = lum(c) / lum(mean)
    tone = (c + 0.01) / (mean + 0.01)
    tone = np.clip(tone / np.maximum(lum(tone)[..., None], 1e-3), 0.6, 1.6)
    out = y[..., None] * (1 + HUE * (tone - 1)) * LEVEL
    # a soft shoulder: a worn edge brighter than the room above LEVEL stays an edge, not a white patch
    knee = 0.8
    return np.where(out > knee, knee + (1 - knee) * (1 - np.exp(-(out - knee) / (1 - knee))), out)


def dye_map(oid, src):
    c = lin(image(os.path.join(src, f"{oid}_atlas.png")))
    out, total = c.copy(), np.zeros((SIZE, SIZE))
    for m in cloth_masks(oid, src, c):
        # half-covered texels (a seam, a soft edge): the tint reaches them by m, their light comes from both
        k = m[..., None]
        out = out * (1 - k) + bleach(c, m) * k
        total = np.maximum(total, m)
    a = np.maximum(np.round(total * 255), ALPHA_MIN)
    w = total > 0.6
    cloth = srgb(np.average(c[w], axis=0, weights=total[w]))
    text = "#" + "".join(f"{int(round(v * 255)):02X}" for v in cloth)
    return np.dstack([np.round(srgb(out) * 255), a]).astype(np.uint8), float(total.mean()), text


def cmd_maps(a):
    os.makedirs(a.out, exist_ok=True)
    peeks = []
    for oid in a.only or ORDER:
        im, share, cloth = dye_map(oid, a.src)
        Image.fromarray(im, "RGBA").save(os.path.join(a.out, f"dye_{oid}.png"), optimize=True)
        print(f"{oid}: cloth {share * 100:.1f} % of the atlas, mean {cloth}")
        peeks.append((oid, im))
    if a.peek:
        s = 400
        sheet = Image.new("RGB", (s * 5, (s + 14) * ((len(peeks) + 4) // 5)))
        for i, (oid, im) in enumerate(peeks):
            x, y = (i % 5) * s, (i // 5) * (s + 14)
            m = im[..., 3:4] / 255.0
            tint = np.array([200, 40, 200])
            v = im[..., :3] * (1 - m) + im[..., :3] * m * tint / 255
            sheet.paste(Image.fromarray(v.astype(np.uint8)).resize((s, s)), (x, y + 14))
            ImageDraw.Draw(sheet).text((x, y), oid, fill="white")
        sheet.save(a.peek)


# ---------------------------------------------------------------------------------------------------------------
# the package: Import 3D uploads the textures inside an FBX, so a card (one quad) per outfit carries its map, named
# dye_<id>; no picture is uploaded or typed in by hand

PER_FILE = 5


def card(oid, png, k):
    me = bpy.data.meshes.new(f"dye_{oid}")
    x = k * 1.2
    me.from_pydata([(x, 0, 0), (x + 1, 0, 0), (x + 1, 0, 1), (x, 0, 1)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    mat = bpy.data.materials.new(f"mat_dye_{oid}")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png)
    # the alpha is a tint mask, not see-through: only the colour goes into the material (as body B's atlas)
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(mat)
    ob = bpy.data.objects.new(f"dye_{oid}", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cmd_pack(a):
    os.makedirs(a.out, exist_ok=True)
    ids = [o for o in a.only or ORDER if os.path.exists(os.path.join(a.maps, f"dye_{o}.png"))]
    for n, i in enumerate(range(0, len(ids), PER_FILE), 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for k, oid in enumerate(ids[i : i + PER_FILE]):
            card(oid, os.path.abspath(os.path.join(a.maps, f"dye_{oid}.png")), k)
        bpy.ops.object.select_all(action="SELECT")
        path = os.path.join(a.out, f"dyes_{n}.fbx")
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH"}, global_scale=1.0, apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="COPY",
            embed_textures=True)
        print(path, os.path.getsize(path), ids[i : i + PER_FILE])


# ---------------------------------------------------------------------------------------------------------------
# the board: the outfits on body B, dyed the way Roblox tints (texel * Color in linear light, by the mask)

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def tint_of(hexa):
    """Logic/OutfitDye.tint: the dye softened and lifted by DEPTH, its hue kept when a channel would pass 1."""
    c = hex_lin(hexa)
    c = c + (lum(c) - c) * SOFT
    return c * min(DEPTH, 1 / max(c.max(), 1e-6))


def dyes():
    src = open(os.path.join(REPO, "src/shared/Data/Cosmetics.luau"), encoding="utf-8").read()
    pl = open(os.path.join(REPO, "src/shared/Data/Localization/pl.luau"), encoding="utf-8").read()
    out = {}
    for m in re.finditer(r'(?:add|dye)\("(dye_\w+)",[^#]*?"(#[0-9A-Fa-f]{6})"', src):
        name = re.search(rf'\["cosmetic\.{m[1]}"\] = "([^"]+)"', pl)
        out[m[1]] = (m[2], re.sub("^Barwnik: (.)", lambda k: k[1].upper(), name[1]) if name else m[1])
    outfits = {o: re.search(rf'\["cosmetic\.outfit_b_{o}"\] = "([^"]+)"', pl) for o in ORDER}
    return out, {o: n[1] if n else o for o, n in outfits.items()}


def scene(oid, src, body, maps):
    objs = load(os.path.join(src, f"{oid}.glb"))
    for o in list(bpy.data.objects):
        if o.name.startswith(("Icosphere", "Body_")):
            bpy.data.objects.remove(o)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=body)
    hide = ("Icosphere",)
    for o in set(bpy.data.objects) - before:
        if o.name.startswith(hide):
            bpy.data.objects.remove(o)
        elif o.type == "MESH":
            # the body under the clothes: a little in, its own clothes are not worn
            for m in o.data.materials:
                bs = m.node_tree.nodes.get("Principled BSDF")
                if bs:
                    bs.inputs["Base Color"].default_value = (0.42, 0.24, 0.16, 1)
                    bs.inputs["Roughness"].default_value = 0.7
    mat = bpy.data.materials.new("dyed")
    mat.use_nodes = True
    nt = mat.node_tree
    bs = nt.nodes["Principled BSDF"]

    def tex(path, data):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path)
        t.image.alpha_mode = "CHANNEL_PACKED"
        if data:
            t.image.colorspace_settings.name = "Non-Color"
        return t

    orig = tex(os.path.join(src, f"{oid}_atlas.png"), False)
    dyed = tex(os.path.join(maps, f"dye_{oid}.png"), False)

    def mix(kind):
        x = nt.nodes.new("ShaderNodeMix")
        x.data_type = "RGBA"
        x.blend_type = kind
        return x, x.inputs[0], x.inputs[6], x.inputs[7], x.outputs[2]

    t, fac, one, two, res = mix("MULTIPLY")
    nt.links.new(dyed.outputs["Alpha"], fac)
    nt.links.new(dyed.outputs["Color"], one)
    p, pf, p1, p2, pr = mix("MIX")
    nt.links.new(orig.outputs["Color"], p1)
    nt.links.new(res, p2)
    nt.links.new(pr, bs.inputs["Base Color"])
    n = os.path.join(src, f"{oid}_normal.png")
    if os.path.exists(n):
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(n, True).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    mr = os.path.join(src, f"{oid}_mr.png")
    bs.inputs["Roughness"].default_value = 0.85
    if os.path.exists(mr):
        sp = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tex(mr, True).outputs["Color"], sp.inputs["Color"])
        nt.links.new(sp.outputs["Green"], bs.inputs["Roughness"])
        nt.links.new(sp.outputs["Blue"], bs.inputs["Metallic"])
    for name in objs:
        o = bpy.data.objects.get(name)
        if o and not name.startswith(("Body_", "Icosphere")):
            o.data.materials.clear()
            o.data.materials.append(mat)

    def paint(hexa):
        pf.default_value = 1.0 if hexa else 0.0
        if hexa:
            two.default_value = (*tint_of(hexa), 1)

    return paint


def camera(res, yaw):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 20
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.45, 0.5, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    sc.world = w
    for d, col, e in (((0.55, -0.75, 0.75), (1, 0.97, 0.9), 2.6), ((-1.0, -0.3, 0.3), (0.8, 0.88, 1), 0.9),
                      ((0.2, 1.0, 0.5), (0.9, 0.95, 1), 1.2)):
        o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        o.data.energy, o.data.color, o.data.angle = e, col, 0.1
        o.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.0
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), 0.16)).normalized()
    cam.location = Vector((0, 0, 0.55)) + d * 14
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam


def cmd_board(a):
    (names, outfits), font = dyes(), "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    big, small = ImageFont.truetype(font, 24), ImageFont.truetype(font, 19)
    w, h, head = a.width, int(a.width * 1.45), 40
    rows = [r.split(":") for r in a.set.split(";")]
    cols = 1 + max(len(r[1].split(",")) for r in rows)
    sheet = Image.new("RGB", (w * cols, 60 + (h + head) * len(rows)), "#1c1e22")
    d = ImageDraw.Draw(sheet)
    d.text((16, 14), a.title, font=big, fill="#eee5d0")
    for j, (oid, ds) in enumerate(rows):
        paint = scene(oid, a.src, a.body, a.maps)
        camera((w, h), a.yaw)
        for i, dye in enumerate([None] + ds.split(",")):
            hexa, label = names[dye] if dye else (None, outfits[oid])
            paint(hexa)
            bpy.context.scene.render.filepath = tmp = a.out + ".tmp.png"
            bpy.ops.render.render(write_still=True)
            x, y = i * w, 60 + j * (h + head)
            sheet.paste(Image.open(tmp).convert("RGB"), (x, y + head))
            os.remove(tmp)
            if hexa:
                d.rectangle((x + 8, y + 8, x + 32, y + 32), fill=hexa, outline="#eee5d0")
            d.text((x + (42 if hexa else 10), y + 9), label, font=small, fill="#eee5d0")
        sheet.save(a.out)
        print(oid, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["maps", "pack", "board"])
    ap.add_argument("--src")
    ap.add_argument("--maps")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", type=lambda s: s.split(","))
    ap.add_argument("--peek")
    ap.add_argument("--body", help="board: cialo_b_v3.glb")
    ap.add_argument("--set", help="board: outfit:dye,dye;outfit:dye,dye")
    ap.add_argument("--title", default="")
    ap.add_argument("--yaw", type=float, default=-28.0)
    ap.add_argument("--width", type=int, default=400)
    a = ap.parse_args()
    {"maps": cmd_maps, "pack": cmd_pack, "board": cmd_board}[a.cmd](a)


if __name__ == "__main__":
    main()
