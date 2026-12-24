"""The free starting outfits of every class (owner 2026-12-24): other cuts of the four class outfits (baza_*).

A cut is a class outfit without some of its layers and in its own colours, so it needs one new colour map and no model. The map
is a dye map (barwniki.py): the main cloth bleached, alpha = where that cloth is; the game tints it with the cut's own colour
(Data/StarterOutfits `cloth`), or with the dye the player wears. The other cloths are repainted in the map itself. The atlas
holds the shade the missing layers cast on the ones under them (its AO is baked); it is taken out here.

    python -I tools/postac/starty.py maps   --src DIR --out DIR [--only a,b]     dye_<id>.png
    python -I tools/postac/starty.py pack   --maps DIR --out DIR                 starts_1.fbx ... (barwniki.py cards)
    python -I tools/postac/starty.py board  --src DIR --maps DIR --out FILE.png [--only a,b]   front, side and back
`--src` holds <base>.glb, <base>_atlas.png, <base>_normal.png and <base>_mr.png of the class outfits.
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "glowa")]
import bpy  # noqa: E402,I001
import barwniki as D  # noqa: E402
import numpy as np  # noqa: E402
import atlas  # noqa: E402
import podglad  # noqa: E402
import rzezba as rz  # noqa: E402
import scena  # noqa: E402
import twarze  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

# off: layers not worn. main: the dyed cloth (layers, its hue in the atlas, how far from it) and its colour here (`cloth`).
# paint: the other cloths (layers, hue, reach, new colour). clean: layers whose painted shade of a missing one is lifted.
GAMBESON = (["L1_Przeszywanica"], "#8A8478", 0.05)
CAPE = (["L5_Peleryna"], "#70302A", 0.12)
HOSE = (["L2_Spodnie"], "#4A4742", 0.05)
ROBE_M = (["L2_Szata", "L3_Kolnierz"], "#481D20", 0.12)
LINING = (["L2_Szata", "L3_Kolnierz"], "#4A3478", 0.09)
SASH = (["L4_Szarfa"], "#5F86B8", 0.09)
TUNIC_M = (["L1_Spodnia"], "#22252E", 0.07)
ROBE_K = (["L2_Szata"], "#C0B498", 0.10)
TUNIC_K = (["L1_Tunika"], "#6E7F92", 0.08)
TRIM_K = (["L2_Szata"], "#4A5468", 0.06)
CAPELET = (["L3_Pelerynka"], "#5F6E84", 0.08)
STOLE = (["L4_Stula"], "#B08430", 0.10)
MANTLE = (["Peleryna"], "#3A5030", 0.055)
HOSE_L = (["Spodnie"], "#3A5030", 0.07)
JERKIN = (["Kaftan"], "#7A4E32", 0.08)
SHIRT = (["Koszula"], "#C8BFA4", 0.06)
TRIM_L = (["Peleryna"], "#2D5734", 0.05)

CUTS = {
    "baza_wojownik_zbrojny": {"off": ["L5_Peleryna"], "main": GAMBESON, "cloth": "#46566E", "paint": [(*HOSE, "#3A3733")]},
    "baza_wojownik_pikinier": {"off": ["L5_Peleryna", "L3_Naramiennik"], "main": GAMBESON, "cloth": "#98783E",
                               "paint": [(*HOSE, "#4A3828")]},
    "baza_wojownik_goniec": {"off": ["L3_Naramiennik", "L3_Napiersnik"], "main": CAPE, "cloth": "#384860",
                             "paint": [(*GAMBESON, "#7A6248"), (*HOSE, "#3C3A36")]},
    "baza_wojownik_czeladnik": {"off": ["L5_Peleryna", "L3_Napiersnik"], "main": GAMBESON,
                                "cloth": "#7E3330", "paint": [(*HOSE, "#35363C")]},
    "baza_mag_zielarz": {"off": ["L4_Szarfa"], "main": ROBE_M, "cloth": "#2F5C4A",
                         "paint": [(*LINING, "#A07A3A"), (*TUNIC_M, "#5A4A36")]},
    "baza_mag_skryba": {"off": ["L3_Kolnierz"], "main": ROBE_M, "cloth": "#3A4B68",
                        "paint": [(*SASH, "#CDBE98"), (*LINING, "#A8997A"), (*TUNIC_M, "#3C3A40")]},
    "baza_mag_zak": {"off": ["L3_Kolnierz"], "main": ROBE_M, "cloth": "#8A6A42",
                     "paint": [(*SASH, "#3E5A44"), (*LINING, "#3E5A44"), (*TUNIC_M, "#38342E")]},
    "baza_mag_wrozbita": {"off": [], "main": ROBE_M, "cloth": "#4A3E60",
                          "paint": [(*SASH, "#C09A48"), (*LINING, "#74384A"), (*TUNIC_M, "#26242E")]},
    "baza_kaplan_braciszek": {"off": ["L4_Stula"], "main": ROBE_K, "cloth": "#80644A",
                              "paint": [(*CAPELET, "#4C3C30"), (*TRIM_K, "#6A5240"), (*TUNIC_K, "#8E7C62")]},
    "baza_kaplan_akolita": {"off": [], "main": ROBE_K, "cloth": "#CFC5AC",
                            "paint": [(*STOLE, "#74343A"), (*CAPELET, "#74343A"), (*TRIM_K, "#6A2A30"), (*TUNIC_K, "#6E3036")]},
    "baza_kaplan_uzdrowiciel": {"off": [], "main": ROBE_K, "cloth": "#7C9A80",
                                "paint": [(*STOLE, "#D6CDB4"), (*CAPELET, "#34503F"), (*TRIM_K, "#34503F"), (*TUNIC_K, "#C8BEA2")]},
    "baza_kaplan_zakonnik": {"off": ["L4_Stula"], "main": ROBE_K, "cloth": "#3E4A60",
                             "paint": [(*CAPELET, "#BDB39B"), (*TRIM_K, "#C8B070"), (*TUNIC_K, "#8A8478")]},
    "baza_lowca_lucznik": {"off": ["Peleryna"], "main": JERKIN, "cloth": "#4C6040", "clean": ["Koszula"],
                           "paint": [(*HOSE_L, "#5A4632"), (*SHIRT, "#A89E84")]},
    "baza_lowca_traper": {"off": ["Peleryna"], "main": SHIRT, "cloth": "#8E4634", "clean": ["Koszula"],
                          "paint": [(*JERKIN, "#4A3C32"), (*HOSE_L, "#3E3F42")]},
    "baza_lowca_lesnik": {"off": [], "main": MANTLE, "cloth": "#A07A38",
                          "paint": [(*HOSE_L, "#50483A"), (*JERKIN, "#5E4A38"), (*TRIM_L, "#5A3E28")]},
    "baza_lowca_zwiadowca": {"off": [], "main": MANTLE, "cloth": "#465868", 
                             "paint": [(*HOSE_L, "#3C4048"), (*JERKIN, "#5A5048"), (*TRIM_L, "#B4A98C")]},
}
SKIN = "#D6A57C"


def base_of(cut):
    return "_".join(cut.split("_")[:2])


def figure(base, src):
    """The class outfit on body B under a head; {layer: its object}."""
    scena.clear()
    shape, paint = twarze.FACES["face_calm"]
    s = rz.Sculpt(shape)
    before = set(bpy.data.objects)
    scena.head(s, paint, SKIN, atlas.eye_paint("#6B4A2E"), None)
    scena.brows(s, "brows_1", "#5A3A24")
    head = [o for o in set(bpy.data.objects) - before if o.parent is None]
    _, root = scena.body(podglad.TEMPLATES, SKIN)
    root.location = (0, 0, 0)
    before = set(bpy.data.objects)
    podglad.load_glb(os.path.join(src, base + ".glb"), root, SKIN)
    for o in head:
        o.location.z += scena.HEAD_AT
    new = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    return {o.name.split(".")[0]: o for o in new if not o.name.startswith(("Body_", "Icosphere"))}


def ao(layers, off):
    """The AO of the worn layers on the atlas, without those `off` it (they neither get it nor cast it)."""
    im = bpy.data.images.new("ao", D.SIZE, D.SIZE, float_buffer=True)
    im.generated_color = (1, 1, 1, 1)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("GLOWA_THREADS", "1"))
    if not sc.world:
        sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = 0.35
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in layers.items():
        ob.hide_render = name in off
        if ob.hide_render:
            continue
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        for slot in ob.material_slots:
            nt = slot.material.node_tree
            t = nt.nodes.get("ao") or nt.nodes.new("ShaderNodeTexImage")
            t.name, t.image = "ao", im
            nt.nodes.active = t
    bpy.ops.object.bake(type="AO", margin=6)
    a = np.array(im.pixels[:], dtype=np.float64).reshape(D.SIZE, D.SIZE, 4)[::-1, :, 0]
    bpy.data.images.remove(im)
    return np.clip(a, 0, 1)


def lit(c, full, cut, base):
    """The atlas without the shade of the layers taken off."""
    def soft(a):
        return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float64) / 255

    share = SHADE.get(base, 0.85)
    k = np.clip((1 - share + share * soft(cut)) / (1 - share + share * soft(full)), 1, 5)
    return np.clip(c * k[..., None], 0, 1)


def lifted(c, area):
    """The cloth without shade deeper than its folds: such texels get its usual colour, a little dark."""
    light = D.lum(c)
    usual = np.median(c[area & (light > np.median(light[area]))], axis=0)
    k = np.clip((light / D.lum(usual) - 0.3) / 0.25, 0, 1)
    k = np.where(area, D.blur(k, 1.5), 1)[..., None]
    return c * k + usual * 0.62 * (1 - k)


SHADE = {"baza_mag": 0.38}  # how much of the AO its script put into the atlas


def cloth_mask(c, objs, metal, spec):
    layers, seed, near = spec
    layers = [n for n in layers if n in objs]
    area = D.uv_area(objs, layers)
    return D.by_hue(c, area, area, metal, seed, near)


def cut_map(cut, src, seen):
    cfg, base = CUTS[cut], base_of(cut)
    layers = figure(base, src)
    if base not in seen:
        seen[base] = ao(layers, [])
    c0 = D.lin(D.image(os.path.join(src, base + "_atlas.png")))
    metal = D.image(os.path.join(src, base + "_mr.png"))[..., 2]
    c = lit(c0, seen[base], ao(layers, cfg["off"]), base) if cfg["off"] else c0
    for name in cfg.get("clean", ()):
        area = D.uv_area(layers, [name])
        c, c0 = lifted(c, area), lifted(c0, area)
    worn = {n: o for n, o in layers.items() if n not in cfg["off"]}
    used = D.uv_area(worn, list(worn), 1)
    # the masks from the painted atlas: its hues are the ones the seeds name
    out = c.copy()
    main = cloth_mask(c0, worn, metal, cfg["main"])
    for layers_, seed, near, colour in cfg["paint"]:
        m = cloth_mask(c0, worn, metal, (layers_, seed, near)) * (1 - main)
        dyed = D.bleach(c, m, 1.0, 1.05) / D.LEVEL * D.hex_lin(colour)
        out = out * (1 - m[..., None]) + dyed * m[..., None]
    dyed = D.bleach(c, main, 1.0, 1.1)
    beside = D.blur(np.where(used, 1 - main, 0), D.RIM_PX)
    dyed = dyed * (1 - 0.6 * D.RIM * np.clip(beside * 2, 0, 1))[..., None]
    out = out * (1 - main[..., None]) + dyed * main[..., None]
    a = np.maximum(np.round(main * 255), D.ALPHA_MIN)
    return np.dstack([np.round(D.srgb(out) * 255), a]).astype(np.uint8), main[used].mean()


def shown(im, cloth):
    """The map as the game draws it: the tint over its cloth."""
    c, m = D.lin(im[..., :3] / 255.0), im[..., 3:] / 255.0
    return np.round(D.srgb(c * (1 - m) + c * m * D.tint_of(cloth)) * 255).astype(np.uint8)


def cmd_maps(a):
    os.makedirs(a.out, exist_ok=True)
    seen = {}
    for cut in a.only or CUTS:
        im, share = cut_map(cut, a.src, seen)
        Image.fromarray(im, "RGBA").save(os.path.join(a.out, f"dye_{cut}.png"))
        print(f"{cut}: cloth {share * 100:.1f} %", flush=True)


def cmd_pack(a):
    a.only, a.name = a.only or list(CUTS), "starts"
    D.cmd_pack(a)


def dress(layers, cut, src, maps, tmp):
    """The figure's outfit as the cut `cut` (or as the class's own): its layers and its colours."""
    im = Image.open(os.path.join(src, base_of(cut) + "_atlas.png")).convert("RGB")
    if cut in CUTS:
        im = Image.fromarray(shown(np.asarray(Image.open(os.path.join(maps, f"dye_{cut}.png"))), CUTS[cut]["cloth"]))
    path = os.path.join(tmp, cut + "_atlas.png")
    im.save(path)
    img = bpy.data.images.load(path)
    for name, ob in layers.items():
        ob.hide_render = name in (CUTS[cut]["off"] if cut in CUTS else ())
        for slot in ob.material_slots:
            for n in slot.material.node_tree.nodes:
                links = n.outputs["Color"].links if n.type == "TEX_IMAGE" else ()
                if links and links[0].to_socket.name in ("Base Color", "A"):
                    n.image = img


def every():
    """The twenty outfits: each class's own, then its cuts."""
    return [x for b in ("wojownik", "mag", "lowca", "kaplan") for x in ["baza_" + b] + [c for c in CUTS if base_of(c) == "baza_" + b]]


def cmd_board(a):
    w, h, views = 300, 470, (22, 100, 200)
    cuts = a.only or every()
    sheet = Image.new("RGB", (w * len(cuts), h * len(views)))
    base, layers = None, {}
    for i, cut in enumerate(cuts):
        if base_of(cut) != base:
            base = base_of(cut)
            layers = figure(base, a.src)
            scena.studio(res=(w, h), samples=24)
            cams = [scena.camera(v, 6, 14, (0, 0, 0.55), 92) for v in views]
        dress(layers, cut, a.src, a.maps, a.tmp)
        for k, cam in enumerate(cams):
            bpy.context.scene.camera = cam
            bpy.context.scene.render.filepath = p = os.path.join(a.tmp, f"{cut}_{k}.png")
            bpy.ops.render.render(write_still=True)
            sheet.paste(Image.open(p).convert("RGB"), (i * w, k * h))
        ImageDraw.Draw(sheet).text((i * w + 6, 6), cut)
        print(cut, flush=True)
    sheet.save(a.out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["maps", "pack", "board"])
    for k in ("src", "maps", "out"):
        ap.add_argument("--" + k)
    ap.add_argument("--tmp", default="/tmp")
    ap.add_argument("--only", type=lambda s: s.split(","))
    a = ap.parse_args()
    {"maps": cmd_maps, "pack": cmd_pack, "board": cmd_board}[a.cmd](a)


if __name__ == "__main__":
    main()
