"""Fitting test: a finished outfit (its GLB) on the man (body B) and on the woman (cialo_k), side by side, with numbers.

    python -I proba_kobieta.py --out DIR [--glb DIR] [--only ID,ID] [--raw] [--measure] [--sheet]

DIR/pary/<id>.png: man | woman, front 3/4, then back 3/4. The layers bend with the warp, as Roblox bends them with the cage; the
rigid pieces (Data/OutfitsB `rigid`) keep their shape and move as a whole by what the warp does to their nearest points
(= the fix), or stay where the man wears them with --raw (= the game with nothing done; DIR/surowe/<id>.png).
DIR/pomiary/<id>.json: the move of each rigid piece in studs, the outfit's points inside the body on both, and how much of
each woman's hairstyle lies under the outfit. --hairs: every
hairstyle on the woman from the back and the front, DIR/wlosy/<id>.png. --sheet: 4 pairs a sheet, DIR/stroje_1..8.png, and DIR/sztywne_1..2.png.
"""

import argparse
import functools
import importlib
import json
import os
import sys

import bpy  # noqa: F401,I001
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "glowa")]
if os.environ.get("GLOWA_LIB"):  # a folder with scipy, when the Blender python has none
    sys.path.append(os.environ["GLOWA_LIB"])
import cialo_k  # noqa: E402
import eksport  # noqa: E402
import malarz  # noqa: E402
import podglad  # noqa: E402
import rzezba as rz  # noqa: E402
import scena  # noqa: E402
import twarze  # noqa: E402
import wlosy  # noqa: E402

R = "/mnt/project-files/zespol/postac"
SKIN = "#D6A57C"
W, C, H, B = "hair_k_waves", "hair_k_crown", "hair_k_halfup", "hair_k_bob"
P = "hair_k_highpony"
HAIRS = (B, C, H, P, W)
LOOKS = {W: ("face_k_mila", "#6E3B22"), C: ("face_k_runa", "#B98A4A"), H: ("face_k_vera", "#2A1E1A"),
         B: ("face_k_sana", "#1C1A1E"), P: ("face_k_mila", "#9A4A22")}
# id: Polish name, GLB, the hair mode, the woman's hair, rigid pieces {mesh: None or its bones}; "@Head" pieces do not move
OUTFITS = {
    "straznik_bramy": ("Strażnik Bramy", "", "all", W, {}),
    "astrolog": ("Astrolog Zmierzchu", "", "all", H, {}),
    "kaplan_switu": ("Kapłan Świtu", "R02", "all", W, {"L5_Aureola": None}),
    "straznik_lasu": ("Strażnik Lasu", "R02", "all", C, {}),
    "rycerz_zmierzchu": ("Rycerz Zmierzchu", "R03", "all", P, {"L5_Ozdoby": ("Cape1",)}),
    "mag_szronu": ("Mag Szronu", "R03", "all", W, {"L5_Krysztaly": None}),
    "zakon_lampy": ("Zakon Lampy", "R03", "all", H, {"L5_Drzewce": None, "L5_Latarnia": None}),
    "lowca_nocy": ("Łowca Nocy", "R03", "all", B, {"Chusta": "Head", "Kusza": None}),
    "najemnik_polnocy": ("Najemnik Północy", "R04", "all", P, {}),
    "popielny_arcymag": ("Popielny Arcymag", "R04", "low", B, {"L5_Maska": "Head"}),
    "wyrocznia": ("Wyrocznia", "R04", "none", W, {"L5_Glowa": "Head"}),
    "wydmowy_biegacz": ("Wydmowy Biegacz", "R04", "low", C, {"Zawoj": "Head", "Luk": None}),
    "zelazny_lord": ("Żelazny Lord", "R05", "low", B, {"L7_Helm": "Head"}),
    "uczen_akademii": ("Uczeń Akademii", "R05", "all", B, {"L5_Pioro": "Head"}),
    "tropiciel": ("Zwiadowca Puszczy", "R05", "all", C, {"Kolczan": None}),
    "pielgrzym": ("Pątnik Słońca", "R05", "all", H, {"L5_Kij": None}),
    "mieszczanin": ("Mieszczanin", "R06", "low", B, {"L7_Beret": "Head"}),
    "szlachcic": ("Szlachcic", "R06", "all", C, {}),
    "wedrowiec": ("Wędrowiec", "R06", "low", W, {"L6_Kapelusz": "Head"}),
    "zimowe_swieto": ("Zimowe Święto", "R06", "all", W, {}),
    "pan_choragwi": ("Pan Chorągwi", "R11", "all", P, {"L7_Choragiew": None}),
    "pogromca": ("Pogromca", "R11", "low", B, {"L7_Kapelusz": "Head"}),
    "straz_switu": ("Straż Świtu", "R11", "all", C, {"L5_Skrzydla": None}),
    "wilcza_skora": ("Wilcza Skóra", "R11", "all", H, {"L6_Kolczan": None, "L5_Ogon": None}),
    "czarnoksieznik": ("Czarnoksiężnik", "R12", "all", H, {"L3_Ciernie": None}),
    "druid_jesieni": ("Druid Jesieni", "R13", "all", W, {}),
    "gwiezdny_mag": ("Gwiezdny Mag", "R12", "low", W, {"L7_Kapelusz": "Head"}),
    "cien": ("Cień", "R13", "none", B, {"L3_Kaptur": "Head", "L4_Szal": ("SzalL1", "SzalL2", "SzalL3", "SzalR1", "SzalR2", "SzalR3")}),
    "hrabia": ("Hrabia", "R13", "all", P, {}),
    "wladca_nocy": ("Władca Nocy", "R13", "all", C, {"L*_Kolnierz": None}),
    "wedrowiec_zmierzchu": ("Wędrowiec Zmierzchu", "R13", "low", B, {"L*_Kapelusz": "Head", "L*_Mata": None, "L*_Konce": None}),
    "gwiezdna_suknia": ("Gwiezdna Suknia", "R13", "all", W, {}),
}
FOLLOW = {"L5_Latarnia": "L5_Drzewce"}  # a rigid piece hanging on another one goes with it


STAY = ("L5_Aureola",)  # better left where it is: moved in, the disc cuts through the hair
LONG = ("gwiezdna_suknia",)  # a train: the camera stands further
HALVES = ("L5_Skrzydla", "L5_Krysztaly", "L3_Ciernie")  # a piece on both shoulders: each half goes with its own


def glb(i, extra):
    root = f"{R}/{OUTFITS[i][1]}/{i}" if OUTFITS[i][1] else extra
    return max((os.path.join(root, f) for f in os.listdir(root) if f.endswith(f"_{i}.glb")), key=lambda f: os.path.basename(f))


def rigid_of(i, ob):
    """(is it a rigid piece, on the head, its vertices)."""
    for name, how in OUTFITS[i][4].items():
        own = ob.name.split(".")[0]
        if own == name or ("*" in name and own.split("_", 1)[-1] == name.split("_", 1)[1]):
            if isinstance(how, tuple):
                idx = {g.index for g in ob.vertex_groups if g.name in how}
                return True, False, [v.index for v in ob.data.vertices if any(g.group in idx and g.weight > 0.5 for g in v.groups)]
            return True, how == "Head", list(range(len(ob.data.vertices)))
    return False, False, []


def tree(obs):
    vs, fs = [], []
    for ob in obs:
        n = len(vs)
        vs += [ob.matrix_world @ v.co for v in ob.data.vertices]
        fs += [[n + k for k in p.vertices] for p in ob.data.polygons]
    return BVHTree.FromPolygons(vs, fs)


def outfit(i, path, root, warp, raw, report):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    clothes, bare = [], []
    for ob in meshes:
        for mod in ob.modifiers:
            mod.show_viewport = mod.show_render = False
        if ob.name.startswith("Icosphere") or ob.name.startswith("Body_Head"):
            ob.hide_render = True
        elif ob.name.startswith("Body_"):
            bare.append(ob)
        else:
            clothes.append(ob)
    moves = {}
    if warp:
        for ob in bare:
            warp.mesh(ob, ob.name.split(".")[0][5:])
        for ob in sorted(clothes, key=lambda b: b.name.split(".")[0] in FOLLOW):
            is_rigid, on_head, idx = rigid_of(i, ob)
            m, inv = ob.matrix_world.copy(), ob.matrix_world.inverted()
            old = {k: m @ ob.data.vertices[k].co for k in idx}
            if on_head:
                continue
            warp.mesh(ob)
            if not is_rigid or not idx:
                continue
            own = ob.name.split(".")[0]
            parts = [("", idx)] if own not in HALVES else [
                (" lewa", [k for k in idx if old[k].x >= 0]), (" prawa", [k for k in idx if old[k].x < 0])]
            for side, part in parts:
                # the points that touch the figure: the fifth nearest to the body's middle line, at the torso's heights
                near = sorted(part, key=lambda k: (old[k].x / 0.8) ** 2 + (old[k].y / 0.42) ** 2 + 4 * max(0, old[k].z - 1.75) ** 2)
                near = near[:max(8, len(near) // 5)]
                move = sum((warp.torso(old[k]) - old[k] for k in near), Vector()) / len(near)
                move = moves.get(FOLLOW.get(own), move)
                moves[own] = move
                report["sztywne"][own + side] = [round(c, 3) for c in move]
                for k in part:
                    ob.data.vertices[k].co = inv @ (old[k] + (Vector() if raw or own in STAY else move))
            ob.data.update()
    for ob in new:
        if ob.parent is None:
            ob.parent = root
    for mat in bpy.data.materials:
        if mat.name.startswith("B_Skin") and mat.use_nodes:
            mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(SKIN), 1)
    return clothes, bare


@functools.cache
def hair_kit(h, mode):
    k = importlib.import_module(f"fryzury.{h}").build()
    obs = []
    for role, (v, n, uv, f) in (k.meshes().items() if mode != "none" else ()):
        if mode == "low":
            got = eksport.clip(v, n, uv, f, eksport.CUT, False)
            if not got:
                continue
            v, n, uv, f = got
        obs.append((role, v, n, uv, f))
    return obs


def hair_under(clothes, h, mode):
    """The share of a hairstyle's points below the chin that lie under the outfit (more than 0.02), and the deepest."""
    bpy.context.view_layer.update()
    t = tree(clothes)
    seen, under, deep = 0, 0, 0.0
    for _, v, *_ in hair_kit(h, mode):
        for p in v:
            if p[2] > -0.35:
                continue
            seen += 1
            p = Vector(p)
            q, n, _, d = t.find_nearest(p, 0.35)
            if q is None:
                continue
            axis = Vector((0, 0, p.z))
            if (p - q).dot(q - axis) < 0 and d > 0.02 and (q - axis).length > (p - axis).length:
                under += 1
                deep = max(deep, d)
    return [round(100 * under / seen) if seen else 0, round(deep, 2)]


def wear_hair(hair, mode, color):
    """The hairstyle's meshes as objects."""
    out = []
    col, nor = wlosy.strands()
    for role, v, n, uv, f in hair_kit(hair, mode):
        k = {"hair": color, "hairdark": wlosy.shade(color, -0.3), "hairlight": wlosy.shade(color, 0.15)}.get(role)
        m = scena.material(role, k, col, nor, rough=0.7) if k else scena.material(role, wlosy.ROLE_COLORS[role])
        out.append(scena.wear(scena.mesh(role, v, f, n, uv), m))
    return out


@functools.cache
def face_of(face):
    shape, look = twarze.FACES[face]
    s = rz.Sculpt(shape)
    return s, look, malarz.face_texture(s, look)


def scene(i, woman, o, raw, report, bald=False):
    name, _, mode, hair, _ = OUTFITS[i]
    face, color = LOOKS[hair] if woman else ("face_calm", "#5A3A24")
    hair = hair if woman else "hair_short"
    scena.clear()
    s, look, texture = face_of(face)
    scena.head(s, look, SKIN, "#4F6F8F" if woman else "#6B4A2E", texture)
    scena.brows(s, "brows_1", color)
    if not bald:
        wear_hair(hair, mode, color)
    warp = cialo_k.Warp("k3") if woman else None
    b, root = scena.body(podglad.TEMPLATES, SKIN, warp)
    clothes, bare = outfit(i, glb(i, o.glb), root, warp, raw, report)
    if bare:
        for ob in b.parts.values():
            ob.hide_render = True
    bpy.context.view_layer.update()
    if not raw and not bald:  # points of the outfit inside the body
        t = [tree([ob]) for part, ob in b.parts.items() if part != "Head"]
        n = 0
        for ob in clothes:
            for v in ob.data.vertices:
                p = ob.matrix_world @ v.co
                for k in t:
                    q, nor_, _, d = k.find_nearest(p, 0.2)
                    if q is not None and d > 0.015 and (p - q).dot(nor_) < 0:
                        n += 1
                        break
        report["w_ciele"]["kobieta" if woman else "mezczyzna"] = n
        if woman:
            report["wlosy"] = {h: hair_under(clothes, h, mode) for h in HAIRS} if mode != "none" else {}
    scena.studio(res=(o.size, o.size) if bald else (o.size, int(o.size * 1.62)), samples=14)


VIEWS = ((28, 8), (152, 12))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--glb", default="/tmp/pk/glb", help="the GLBs of straznik_bramy and astrolog, not kept in R01")
    a.add_argument("--only")
    a.add_argument("--raw", action="store_true")
    a.add_argument("--measure", action="store_true", help="no renders")
    a.add_argument("--hairs", action="store_true", help="the woman from the back with each hairstyle: DIR/wlosy/<id>.png")
    a.add_argument("--mode", choices=("all", "low", "none"), help="another hair mode than the outfit's (a trial)")
    a.add_argument("--sheet", action="store_true")
    a.add_argument("--size", type=int, default=400)
    o = a.parse_args()
    if o.mode:
        for i, row in OUTFITS.items():
            OUTFITS[i] = (*row[:2], o.mode, *row[3:])
    ids = o.only.split(",") if o.only else list(OUTFITS)
    for d in ("pary", "surowe", "pomiary", "wlosy"):
        os.makedirs(f"{o.out}/{d}", exist_ok=True)
    if o.sheet:
        return sheets(o)
    for i in ids:
        if o.hairs:
            scene(i, True, o, False, {"sztywne": {}, "w_ciele": {}}, bald=True)
            row = []
            for h in HAIRS:
                obs = wear_hair(h, OUTFITS[i][2], LOOKS[h][1])
                row += scena.shots(((200, 14), (40, 8)), dist=7.0, target=(0, 0, -0.45))
                for ob in obs:
                    bpy.data.objects.remove(ob)
            scena.sheet([row[::2], row[1::2]], f"{o.out}/wlosy/{i}.png")
            print("WLOSY", i, flush=True)
            continue
        report = {"sztywne": {}, "w_ciele": {}}
        rows = []
        for woman in ((True,) if o.raw else (False, True)):
            scene(i, woman, o, o.raw, report)
            if not o.measure:
                rows.append(scena.shots(VIEWS, dist=16.2 if i in LONG else 14.2, target=(0, 0, -1.65 if i in LONG else -1.4)))
        if rows:
            order = [r[v] for v in (0, 1) for r in rows]
            scena.sheet([order], f"{o.out}/{'surowe' if o.raw else 'pary'}/{i}.png")
        if not o.raw:
            with open(f"{o.out}/pomiary/{i}.json", "w") as f:
                json.dump(report, f, indent=1)
        print("PARA", i, json.dumps(report), flush=True)


def sheets(o):
    from PIL import Image, ImageDraw, ImageFont
    font = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)  # noqa: E731

    def page(cells, path, cols, heads):
        ims = [(t, Image.open(p)) for t, p in cells]
        w, h, top = ims[0][1].width, ims[0][1].height, 76
        rows = -(-len(ims) // cols)
        im = Image.new("RGB", (cols * w + 12 * (cols - 1), rows * (h + top)), "#20242A")
        d = ImageDraw.Draw(im)
        for n, (t, p) in enumerate(ims):
            x, y = n % cols * (w + 12), n // cols * (h + top)
            im.paste(p, (x, y + top))
            d.text((x + 14, y + 6), t, "#FFFFFF", font(30))
            for k, head in enumerate(heads):
                d.text((x + 14 + k * w // len(heads), y + 46), head, "#C8D0DA", font(20))
        im.save(path)

    all_ids = list(OUTFITS)
    for n in range(0, len(all_ids), 4):
        page([(OUTFITS[i][0], f"{o.out}/pary/{i}.png") for i in all_ids[n:n + 4]], f"{o.out}/stroje_{n // 4 + 1}.png", 2,
             ("mężczyzna", "kobieta", "mężczyzna, tył", "kobieta, tył"))
    raw = [i for i in all_ids if os.path.exists(f"{o.out}/surowe/{i}.png")]
    cells = []
    for i in raw:
        pair, r = Image.open(f"{o.out}/pary/{i}.png"), Image.open(f"{o.out}/surowe/{i}.png")
        w = pair.width // 4
        im = Image.new("RGB", (w * 4, pair.height))
        for k, src in enumerate((r.crop((0, 0, w, r.height)), pair.crop((w, 0, 2 * w, r.height)),
                                 r.crop((w, 0, 2 * w, r.height)), pair.crop((3 * w, 0, 4 * w, r.height)))):
            im.paste(src, (k * w, 0))
        path = f"{o.out}/surowe/{i}_przed_po.png"
        im.save(path)
        cells.append((OUTFITS[i][0], path))
    for n in range(0, len(cells), 6):
        page(cells[n:n + 6], f"{o.out}/sztywne_{n // 6 + 1}.png", 2, ("bez zmian", "po przesunięciu") * 2)


if __name__ == "__main__":
    main()
