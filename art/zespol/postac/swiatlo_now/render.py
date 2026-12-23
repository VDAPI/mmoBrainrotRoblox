"""Review boards and measures of the Silver Crescent from its GLB, moved as Logic/LightMotion moves it (dane.py).

    NOW_TOOLS=DIR bpy-python -I render.py MODE VARIANT LIGHT.glb OUT [OUTFIT.glb | POSES.npz ...]
MODE: widoki | postac | kamera | rytm | garderoba | proba (pictures), odstepy | zaslona (json).
NOW_TOOLS = tools/postac/swiatla of the branch zespol/postac/swiatla-v1 (its render.py dresses the character) until that is
on main. odstepy takes the files of pozy_strojow.py. No bloom, no particles; Neon = its flat colour.
Root frame of the game -> Blender: x right -> -x, y up -> z + 1, z back -> +y.
"""
import json
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dane  # noqa: E402

TOOLS = os.environ.get("NOW_TOOLS", os.path.join(HERE, *[".."] * 4, "tools", "postac", "swiatla"))
R = {"__file__": os.path.join(TOOLS, "render.py"), "__name__": "light_render"}
_src = open(R["__file__"]).read()
exec(compile(_src[:_src.rindex("\ndef main()")], R["__file__"], "exec"), R)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TMP = os.path.join(tempfile.gettempdir(), f"now_{os.getpid()}.png")
CAPS = ("lord", "mieszcz", "wedrow", "wyrocznia", "biegacz")  # outfits whose hat hides the hair


def one_sided(m):
    """The engine draws only a face's front."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    was = out.inputs[0].links[0].from_socket
    mix, tr, geo = (nt.nodes.new(f"ShaderNode{n}") for n in ("MixShader", "BsdfTransparent", "NewGeometry"))
    for a, b in ((geo.outputs["Backfacing"], mix.inputs[0]), (was, mix.inputs[1]), (tr.outputs[0], mix.inputs[2]),
                 (mix.outputs[0], out.inputs[0])):
        nt.links.new(a, b)


def see_through(m, alpha):
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    was = out.inputs[0].links[0].from_socket
    mix, tr = (nt.nodes.new(f"ShaderNode{n}") for n in ("MixShader", "BsdfTransparent"))
    mix.inputs[0].default_value = alpha
    for a, b in ((was, mix.inputs[1]), (tr.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        nt.links.new(a, b)


def load(glb):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    roots, seen = {}, set()
    for o in [o for o in bpy.data.objects if o not in before]:
        if "__" in o.name or o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
        elif o.type == "EMPTY":
            roots[o.name.split(".")[0]] = o
        else:
            m = o.data.materials[0]
            if "glow" in o.name or "rabek" in o.name:
                o.data.materials[0] = m = R["flat"]("neon", R["lin"](dane.GLOW if "glow" in o.name else dane.DIM if "cien" in o.name else dane.LIMB), 0)
                one_sided(m)
                if "poswiata" in o.name:
                    see_through(m, dane.SOFT)
                R["camera_only"](o)
            elif m.name not in seen:
                one_sided(m)
                seen.add(m.name)
            o.visible_shadow = False
    return roots


def frame(p):
    x, y, z, pitch, _, roll = p
    return Matrix.Translation((-x, z, y + 1)) @ Matrix.Rotation(-pitch, 4, "X") @ Matrix.Rotation(roll, 4, "Y")


def place(roots, c, t, vx=0.0, vz=0.0):
    moon, chime = frame(dane.moon(c, t, vx, vz)), frame(dane.bells(c, t, vx, vz))
    for name, o in roots.items():
        o.matrix_world = chime if "dzwonki" in name else moon
        for ch in o.children:
            if "glow" in ch.name:  # LightLook.glow: grows round its own middle
                bb = [Vector(b) for b in ch.bound_box]
                mid, s = (bb[0] + bb[6]) / 2, 1 + dane.GROW * dane.flash(t)
                ch.matrix_parent_inverse = Matrix()
                ch.matrix_basis = Matrix.Translation(mid * (1 - s)) @ Matrix.Scale(s, 4)
    bpy.context.view_layer.update()
    return moon


def cobbles(night):
    g = bpy.data.objects["Plane"]
    nt = g.data.materials[0].node_tree
    vor, ramp, tc = (nt.nodes.new(f"ShaderNode{n}") for n in ("TexVoronoi", "ValToRGB", "TexCoord"))
    vor.feature, vor.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 0.45
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    e = ramp.color_ramp.elements
    e[0].color, e[1].position = (0.03, 0.03, 0.034, 1), 0.06
    e[1].color = (0.075, 0.073, 0.07, 1) if night else (0.2, 0.19, 0.18, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])


def setup(sky, glb, c, outfit=None, t=2.0, vx=0.0, vz=0.0, samples=40, stones=True):
    R["fb"].clear()
    if outfit:
        R["character"](outfit, not any(k in os.path.basename(outfit) for k in CAPS))
    cam = R["scene"]("noc" if sky == "noc" else "dzien", (400, 400), samples)
    bpy.data.objects["Plane"].scale = (3, 3, 1)
    if stones:
        cobbles(sky == "noc")
    roots = load(glb)
    at = place(roots, c, t, vx, vz)
    if outfit and sky != "garderoba":
        lamp = c.get("lamp", (0, 1.3, 0.9))
        spot = at @ Vector((-lamp[0], lamp[2], lamp[1]))
        R["point_light"]({"brightness": 1.0, "range": 9}, R["lin"](dane.LIGHT), spot)
    return cam, roots


def shot(cam, res, yaw, rise, target, scale=None, reach=None, fov=None, crop=None):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    a, r = math.radians(yaw), math.radians(rise)
    d = Vector((math.sin(a) * math.cos(r), -math.cos(a) * math.cos(r), math.sin(r)))
    if scale:
        cam.data.type, cam.data.ortho_scale = "ORTHO", scale
        cam.location = Vector(target) + d * 20
    else:
        cam.data.type, cam.data.sensor_fit, cam.data.angle = "PERSP", "VERTICAL", math.radians(fov)
        cam.location = Vector(target) + d * reach
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.use_border = sc.render.use_crop_to_border = bool(crop)
    if crop:
        w, h = crop
        sc.render.border_min_x, sc.render.border_max_x = 0.5 - w / res[0] / 2, 0.5 + w / res[0] / 2
        sc.render.border_min_y, sc.render.border_max_y = 0.5 - h / res[1] / 2, 0.5 + h / res[1] / 2
    sc.render.filepath = TMP
    bpy.ops.render.render(write_still=True)
    return Image.open(TMP).convert("RGB").copy()


def game(cam, yaw, crop=(300, 240), rise=35):
    """The player's camera at 1920 x 1080: 35 studs away, field of view 70."""
    return shot(cam, (1920, 1080), yaw, rise, (0, 0, 0.8), reach=35, fov=70, crop=crop)


def board(cells, cols, path, title):
    font = ImageFont.truetype(FONT, 16)
    w, h = max(p.width for _, p in cells), max(p.height for _, p in cells)
    rows = -(-len(cells) // cols)
    img = Image.new("RGB", (cols * (w + 8) + 8, rows * (h + 30) + 40), (27, 29, 36))
    dr = ImageDraw.Draw(img)
    dr.text((12, 9), title, fill=(232, 228, 215), font=font)
    for i, (label, p) in enumerate(cells):
        x, y = 8 + i % cols * (w + 8), 36 + i // cols * (h + 30)
        img.paste(p, (x, y))
        dr.text((x + 5, y + h + 5), label, fill=(232, 228, 215), font=font)
    img.save(path)
    print("saved", path, img.size, flush=True)


def short(path):
    return {"v3_zelazny_lord": "Żelazny Lord", "v4_astrolog": "Astrolog", "v3_tropiciel": "Tropiciel"}.get(
        os.path.basename(path)[:-4], os.path.basename(path)[3:-4])


def odstepy(c, glb, files):
    """The nearest the moon and its bells come to every outfit, both ways (its points to their faces and theirs to its)."""
    from mathutils.bvhtree import BVHTree
    R["fb"].clear()
    roots = load(glb)
    pts, faces = {}, {}
    for key in ("moon", "bells"):
        v, f = [], []
        for name, o in roots.items():
            if ("dzwonki" in name) == (key == "bells"):
                for ch in o.children:
                    k = len(v)
                    v += [p.co.copy() for p in ch.data.vertices]
                    f += [[k + i for i in p.vertices] for p in ch.data.polygons]
        pts[key], faces[key] = v, BVHTree.FromPolygons(v, f)
    moves = {"postoj": (("rest",), ((0, 0),)), "start": (("run0", "run20", "run37", "run237"), ((0, 0),)),
             "bieg": (("run0", "run20", "run37", "run237"), ((0, -1),)),
             "bokiem": (("run0", "run20"), ((1, 0), (-1, 0))), "tylem": (("run0", "run20"), ((0, 1),))}
    out = {}
    for path in files:
        d, row = np.load(path), {}
        trees = {}
        for move, (poses, ways) in moves.items():
            best = (9.0, "", None)
            for pose in poses:
                tri = d[pose].astype(float)
                if pose not in trees:
                    trees[pose] = (BVHTree.FromPolygons([Vector(p) for p in tri.reshape(-1, 3)],
                                                        [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tri))]),
                                   np.unique(np.concatenate([tri.reshape(-1, 3), tri.mean(1)]).round(3), axis=0))
                tree, own = trees[pose]
                for vx, vz in ways:
                    for bob in (-1, 1):  # both ends of the rise and of every swing at once: the periods never keep step
                        ends = [("moon", frame(dane.moon(c, 0, vx, vz, (bob, q)))) for q in (-1, 0, 1)]
                        ends += [("bells", frame(dane.bells(c, 0, vx, vz, (bob, q, w)))) for q in (-1, 0, 1) for w in (-1, 1)]
                        for key, fr in ends:
                            for p in pts[key]:
                                q = fr @ p
                                hit = tree.find_nearest(q, best[0])
                                if hit[0]:
                                    best = (hit[3], f"{key} {pose}", [round(v, 2) for v in q])
                            back = np.array(fr.inverted())
                            loc = own @ back[:3, :3].T + back[:3, 3]
                            box = np.array(pts[key])
                            near = ((loc > box.min(0) - best[0]) & (loc < box.max(0) + best[0])).all(1)
                            for p, q in zip(loc[near], own[near]):
                                hit = faces[key].find_nearest(Vector(p), best[0])
                                if hit[0]:
                                    best = (hit[3], f"{key} {pose}", [round(float(v), 2) for v in q])
            row[move] = {"odstep": round(best[0], 2), "gdzie": best[1:]}
        out[os.path.basename(path)[:-4]] = row
        print(f"{os.path.basename(path)[:-4]:24}", {k: v["odstep"] for k, v in row.items()},
              min(row.values(), key=lambda v: v["odstep"])["gdzie"], flush=True)
    return out


def zaslona(c, glb, outfits):
    """What the moon hides from the player's camera behind (at 4x): the share of the head and of the outfit, and how far
    under the chin the moon's silver stays from the head's middle column."""
    out = {}
    for path in outfits:
        cam, roots = setup("noc", glb, c, path, samples=1, stones=False)
        sc = bpy.context.scene
        sc.cycles.use_denoising, sc.cycles.pixel_filter_type, sc.cycles.filter_width = False, "BOX", 0.01
        sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
        for o in [o for o in bpy.data.objects if o.type in ("LIGHT",) or o.name == "Plane"]:
            bpy.data.objects.remove(o)
        mats = {k: R["flat"](k, rgb, 0) for k, rgb in (("r", (1, 0, 0)), ("g", (0, 1, 0)), ("b", (0, 0, 1)))}
        moon = {ch for o in roots.values() for ch in o.children}
        # the outfits' headgear goes with the head: the hat must be seen too
        for o in [o for o in bpy.data.objects if o.type == "MESH"]:
            mine = o in moon
            worn = o.parent and o.parent.type == "ARMATURE"
            o.data = o.data.copy()
            o.data.materials.clear()
            o.data.materials.append(mats["b" if mine else "g" if worn else "r"])
        base, worst = None, [0, 0, 0]
        for t in (None, 0.0, 1.15, 1.75, 3.45, 5.25):
            for ch in moon:
                ch.hide_render = t is None
            if t is not None:
                place(roots, c, t)
            px = np.asarray(shot(cam, (7680, 4320), 180, 35, (0, 0, 0.8), reach=35, fov=70, crop=(900, 1100))).astype(int) > 128
            red, green, blue = (int(px[..., k].sum()) for k in range(3))
            if t is None:
                base = (max(1, red), green)
            else:
                worst = [max(a, b) for a, b in zip(worst, (1 - red / base[0], 1 - green / base[1], blue / 16))]
        out[os.path.basename(path)[:-4]] = {"glowa_zaslonieta": round(worst[0], 3), "stroj_zasloniety": round(worst[1], 3),
                                            "ksiezyc_px_w_1x": round(worst[2])}
        print(os.path.basename(path), out[os.path.basename(path)[:-4]], flush=True)
    return out


def main():
    mode, variant, glb, out = sys.argv[1:5]
    outfits, c, ver = sys.argv[5:], dane.VARIANTS[variant], os.path.basename(glb).split("_")[0]
    name, cells = f"Srebrny Nów {ver}", []
    if mode in ("odstepy", "zaslona"):
        json.dump({"odstepy": odstepy, "zaslona": zaslona}[mode](c, glb, outfits), open(out, "w"), indent=1, ensure_ascii=False)
    elif mode == "widoki":
        cam, roots = setup("dzien", glb, c, stones=False)
        bpy.data.objects.remove(bpy.data.objects["Plane"])
        bpy.context.scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.2, 0.225, 0.27, 1)
        place(roots, dict(c, at=[a - b for a, b in zip(c["at"], [q + w for q, w in zip(c.get("low", c["at"]), (0, 1, 0))])]), 0)
        mid = (0, -0.6, 1.5)
        for n, y, r in (("tył", 180, 6), ("przód", 0, 6), ("bok", 90, 6), ("jak kamera gracza, 35 st.", 180, 35)):
            cells.append((n, shot(cam, (470, 470), y, r, mid, scale=4.9)))
        s = build_point(c)
        for n, u, y, r, sc in (("zbliżenie: brzuch i dzwonki", 0.5, 180, 14, 1.9), ("zbliżenie: naprawiony róg" if c["broken"] else "zbliżenie: róg", 0.8, 172, 25, 1.5),
                               ("zbliżenie: róg", 0.12, 188, 25, 1.5), ("zbliżenie: rysy i gwiazdy", 0.36, 185, 18, 1.1)):
            cells.append((n, shot(cam, (470, 470), y, r, s(u), scale=sc)))
        board(cells, 4, out, f"{name}: 4 strony i zbliżenia, bez poświaty gry")
    elif mode == "postac":
        views = (("tył", 180, 12), ("3/4 z tyłu", 215, 22), ("bok", 90, 6), ("przód", 0, 6))
        for sky, word in (("noc", "noc"), ("dzien", "dzień")):
            for o in outfits:
                cam, _ = setup(sky, glb, c, o)
                cells += [(f"{short(o)}, {word}: {n}", shot(cam, (400, 480), y, r, (0, 0.5, 1.1), scale=7.6)) for n, y, r in views]
        board(cells, 8 if len(outfits) > 1 else 4, out, f"{name} na postaci, bez poświaty gry (bloom)")
    elif mode == "kamera":
        for o in outfits:
            for sky, word in (("noc", "noc"), ("dzien", "dzień")):
                cam, _ = setup(sky, glb, c, o, samples=40)
                for n, yaw in (("tył", 180), ("3/4 tył", 150), ("przód", 0)):
                    p = game(cam, yaw)
                    cells += [(f"{short(o)}, {word}, {n}: 1x", p),
                              ("wycinek x2", p.crop((75, 45, 225, 165)).resize((300, 240), Image.LANCZOS))]
        board(cells, 6, out, f"{name}: kamera gracza 1x (1920x1080, FOV 70, 35 studów, 35 st. z góry), bez poświaty gry")
    elif mode == "rytm":
        for word, y, r, sc in (("tył", 180, 20, 6.6),):
            for t in (0, 0.5, 1, 2, 4):
                cam, _ = setup("noc", glb, c, outfits[0], t=t)
                cells.append((f"{t} s", shot(cam, (380, 460), y, r, (0, 0.5, 1.2), scale=sc)))
        for t in (0.2, 0.35, 0.55, 0.8, 12.25):
            cam, roots = setup("noc", glb, c, outfits[0], t=t)
            cells.append((f"{t} s", shot(cam, (380, 460), 180, 20, (0, 0.5, 1.2), scale=6.6)))
        board(cells, 5, out, f"{name}: rytm. Góra: 0 / 0,5 / 1 / 2 / 4 s; dół: smuga rozlewa się i gaśnie (co 5 s), na końcu największy przechył")
    elif mode == "garderoba":
        for o in outfits:
            cam, _ = setup("garderoba", glb, c, o, stones=False)
            bpy.data.objects.remove(bpy.data.objects["Plane"])
            for n, yaw in (("kamera garderoby", -math.degrees(0.5)), ("obrócona, tył", 180 - math.degrees(0.5))):
                cells.append((f"{short(o)}: {n}", shot(cam, (330, 370), yaw, math.degrees(math.atan(1.3 / 11)), (0, 0, 1.2), reach=12.2, fov=40)))
        board(cells, 6, out, f"{name} w garderobie: sam model, bez światła i poświaty")
    elif mode == "proba":
        for sky in ("noc", "dzien"):
            cam, _ = setup(sky, glb, c, outfits[0], samples=16)
            cells += [(n, shot(cam, (380, 440), y, r, (0, 0.5, 1.1), scale=7.4)) for n, y, r in
                      (("tył", 180, 35), ("3/4", 215, 25), ("przód 35", 0, 35), ("przód", 0, 6))]
            cells.append(("gra x2", game(cam, 180, (190, 220)).resize((380, 440), Image.LANCZOS)))
        board(cells, 5, out, name)


def build_point(c):
    """A point of the crescent for the close-ups (belly's lowest point at the scene's origin)."""
    src = open(os.path.join(HERE, "build.py")).read()
    g = {"__file__": os.path.join(HERE, "build.py"), "__name__": "b"}
    exec(compile(src[:src.rindex("\ndef main()")], g["__file__"], "exec"), g)
    cr = g["Crescent"](c)
    q = c.get("hook", 0)
    if q:
        bell = (q - c["turn"] + c["horn"]) / 2 / c["horn"]
        flip = Matrix.Diagonal((-1 if c.get("mirror") else 1, 1, 1))
        return lambda u: flip @ ((cr.point(bell, 0.3, 1) + Vector((0, 0, -0.35)) if u == 0.5 else cr.point(u, 0.5, 1)) + cr.sheet.hook)
    return lambda u: cr.point(u, 0.5, 1) + Vector((0, 0, -0.18 if u == 0.5 else 0))


main()
