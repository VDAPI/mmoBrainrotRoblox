"""Review boards of the Star Sphere, on the character of tools/postac/swiatla/render.py (--tools DIR points at it).

    bpy-python -I widoki.py --glb SPHERE.glb --ver v2 --out DIR --tools DIR --outfits LORD.glb,ASTROLOG.glb,TROPICIEL.glb
                            [--only widoki,postac,gracz,rytm]

Only what the engine has and no bloom: Neon = a flat colour, the seed's soft halo = the light's own `halos` (WPISY.md),
the PointLight 0.8 / 7 fades to nothing at its range and throws no shadows; the wardrobe has no light at all.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dane  # noqa: E402

opt = dict(zip(sys.argv[1::2], sys.argv[2::2]))
R = {"__file__": os.path.join(opt["--tools"], "render.py"), "__name__": "light_render"}
src = open(R["__file__"]).read()
exec(compile(src[:src.rindex("\ndef main()")], R["__file__"], "exec"), R)
VER, OUT = opt["--ver"], opt["--out"]
SPEC = dane.VERSIONS[VER]
MOTION = [dane.motion(r) for r in SPEC["rings"]] + [dane.motion()]
HALOS = SPEC.get("halos", [])
OUTFITS = opt.get("--outfits", "").split(",")
NAMES = {"zelazny_lord": "Żelazny Lord", "astrolog": "Astrolog", "tropiciel": "Tropiciel"}
TMP = f"/tmp/sfera/tmp_{VER}"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TO_GAME = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
OPEN, MEET = 3.0, dane.HOLD / 2  # a moment with the rings apart, and the one they meet at
INK = (232, 228, 215)


def one_sided(m):
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    was = out.inputs[0].links[0].from_socket
    mix, tr, geo = (nt.nodes.new(f"ShaderNode{n}") for n in ("MixShader", "BsdfTransparent", "NewGeometry"))
    for a, b in ((geo.outputs["Backfacing"], mix.inputs[0]), (was, mix.inputs[1]), (tr.outputs[0], mix.inputs[2]),
                 (mix.outputs[0], out.inputs[0])):
        nt.links.new(a, b)


def outfit(path):
    n = "_".join(os.path.basename(path)[:-4].split("_")[1:])
    R["character"](path, n != "zelazny_lord")
    return NAMES.get(n, n)


def sphere():
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=opt["--glb"])
    parts = []
    for o in [o for o in bpy.data.objects if o not in old]:
        if "__" in o.name or o.type != "MESH":
            bpy.data.objects.remove(o)
            continue
        base = o.name.split(".")[0]
        if base.endswith(("_zar", "_glow", "_jadro")):
            color = SPEC.get("zar", "#E09A48") if base.endswith("_zar") else dane.CORE if "jadro" in base else dane.DEEP if "cien" in base else dane.SEED
            o.data.materials.clear()
            o.data.materials.append(R["flat"]("neon", R["lin"](color), 0))
            R["camera_only"](o)
        else:
            one_sided(o.data.materials[0])
        o.visible_shadow = False
        parts.append((o, int(base.split("_")[2]) - 1, base.endswith("_glow"), o.matrix_world.copy()))
    return parts


class Lit:
    """The sphere at one moment, with its halo and its light."""

    def __init__(self, cam, still=False, lamp=True):
        self.cam, self.still, self.lamp, self.parts, self.made = cam, still, lamp, sphere(), []

    def at(self, t):
        for o in self.made:
            bpy.data.objects.remove(o)
        self.made = []
        for o, i, glows, rest in self.parts:
            p = dane.at(MOTION[i], t)
            if self.still:
                p = (0, 0, 0, *p[3:])
            grow = 1 + .35 * dane.glow(MOTION[i], t) if glows else 1
            axes = Matrix(R["AXES"])
            if self.still:
                axes.translation = (0, 0, 0)
            o.matrix_world = axes @ R["pose"](p) @ TO_GAME @ Matrix.Scale(grow, 4) @ rest
        bpy.context.view_layer.update()
        c, g = next(o for o, i, *_ in self.parts if i == 3).matrix_world.translation, dane.glow(MOTION[-1], t)
        for h in HALOS:
            now = h["size"] * (1 + h["flare"] * g), min(1, max(0, h["alpha"] - h.get("flash", .3) * g))
            self.made.append(R["halo"]({"textures": {h["texture"]: h["texture"] + ".png"}}, h, now, c, self.cam))
        if self.lamp:
            self.made.append(R["point_light"]({"brightness": .8 * (1 + .5 * g), "range": 7}, R["lin"](dane.SEED), c))
        self.made = [o for o in self.made if o]


def direction(yaw, rise):
    a, r = math.radians(yaw), math.radians(rise)
    return Vector((math.sin(a) * math.cos(r), -math.cos(a) * math.cos(r), math.sin(r)))


def look(cam, d, target, ortho=None, far=35, fov=70):
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", ortho
        far = 20
    else:
        cam.data.type, cam.data.sensor_fit, cam.data.angle = "PERSP", "VERTICAL", math.radians(fov)
    cam.location = Vector(target) + d * far
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()


def shot(name, box=None):
    sc = bpy.context.scene
    sc.render.use_border = sc.render.use_crop_to_border = bool(box)
    if box:
        w, h = sc.render.resolution_x, sc.render.resolution_y
        sc.render.border_min_x, sc.render.border_max_x = box[0] / w, box[2] / w
        sc.render.border_min_y, sc.render.border_max_y = 1 - box[3] / h, 1 - box[1] / h
    sc.render.filepath = f"{TMP}/{name}.png"
    bpy.ops.render.render(write_still=True)
    return Image.open(sc.render.filepath).convert("RGB")


def board(path, cells, cols, title):
    f = ImageFont.truetype(FONT, 16)
    w, h = cells[0][1].size
    rows = -(-len(cells) // cols)
    im = Image.new("RGB", (cols * (w + 8) + 8, rows * (h + 30) + 42), (27, 29, 36))
    dr = ImageDraw.Draw(im)
    dr.text((12, 10), title, fill=INK, font=f)
    for i, (t, p) in enumerate(cells):
        x, y = 8 + i % cols * (w + 8), 38 + i // cols * (h + 30)
        im.paste(p, (x, y))
        dr.text((x + 4, y + h + 5), t, fill=INK, font=f)
    im.save(f"{OUT}/{path}")


def studio(res, samples=48):
    R["fb"].clear()
    cam = R["scene"]("dzien", res, samples)
    bpy.data.objects.remove(bpy.data.objects["Plane"])
    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (.34, .37, .42, 1), .8
    return cam


def widoki():
    cam = studio((400, 400))
    lit = Lit(cam, still=True)
    cells = []
    for n, y, r, s, t in (("przód", 0, 5, 1.7, OPEN), ("prawy bok", -90, 5, 1.7, OPEN), ("tył", 180, 5, 1.7, OPEN), ("z góry i z tyłu, 35 st.", 180, 35, 1.7, OPEN),
                          ("jedna płaszczyzna, od gracza", 180, 35, 1.7, MEET), ("jedna płaszczyzna, przód", 0, 5, 1.7, MEET),
                          ("zbliżenie", 165, 30, .85, OPEN), ("zbliżenie: drut i podziałka", 205, 20, .85, 2.0)):
        look(cam, direction(y, r), (0, 0, 0), s)
        lit.at(t)
        cells.append((n, shot(f"w{len(cells)}")))
    board(f"{VER}_widoki.png", cells, 4, f"Sfera Gwiazd {VER} ({SPEC['name']}): cztery strony, ustawienie w jednej płaszczyźnie, zbliżenia")


def dressed(path, sky, res, samples=24, lamp=True):
    R["fb"].clear()
    name = outfit(path)
    cam = R["scene"](sky, res, samples)
    if sky == "noc":
        pass
    return name, cam, Lit(cam, lamp=lamp)


def postac():
    cells = []
    for path in OUTFITS:
        for sky, label in (("noc", "noc"), ("dzien", "dzień")):
            name, cam, lit = dressed(path, sky, (330, 400))
            for n, y, r, t in (("przód", 0, 8, OPEN), ("tył", 180, 8, OPEN), ("tył z góry", 180, 35, MEET)):
                look(cam, direction(y, r), (-.55, 0, .75), 6.4)
                lit.at(t)
                cells.append((f"{name}, {label}, {n}", shot(f"p{len(cells)}")))
    board(f"{VER}_na_postaci.png", cells, 6, f"Sfera Gwiazd {VER} nad prawym barkiem; „tył z góry” = pierścienie w jednej płaszczyźnie; bez bloomu gry")


def cobbles(night):
    m = bpy.data.objects["Plane"].data.materials[0]
    nt = m.node_tree
    vor, ramp, tc = (nt.nodes.new(f"ShaderNode{n}") for n in ("TexVoronoi", "ValToRGB", "TexCoord"))
    vor.feature, vor.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", .8
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    e = ramp.color_ramp.elements
    e[0].color, e[1].position = (.03, .03, .034, 1) if night else (.09, .09, .085, 1), .06
    e[1].color = (.075, .073, .07, 1) if night else (.2, .19, .18, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])


def gracz():
    """The player's own camera from behind: 35 studs, 35 degrees up, 70 degrees of view on a 1280 x 720 screen."""
    f, small = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 13)
    top = Image.new("RGB", (1280, 1100), (27, 29, 36))
    dr = ImageDraw.Draw(top)
    box = (560, 270, 720, 430)
    for c, (sky, label) in enumerate((("noc", "noc"), ("dzien", "dzień"))):
        for i, path in enumerate(OUTFITS):
            name, cam, lit = dressed(path, sky, (1280, 720), 48)
            cobbles(sky == "noc")
            look(cam, direction(180, 35), (0, 0, 1))
            for j, (t, what) in enumerate(((OPEN, "w ruchu"), (MEET, "w jednej płaszczyźnie"))):
                lit.at(t)
                if i == 0 and j == 0:
                    big = shot(f"g_{sky}", (330, 140, 950, 560))
                    top.paste(big, (10 + c * 640, 34))
                    dr.text((14 + c * 640, 10), f"{VER}, {label}, 1x (ekran 1280x720): {name}", fill=INK, font=f)
                cut = shot(f"g_{sky}{i}{j}", box)
                x, y = 10 + (i * 2 + j) * 212, 490 + c * 296
                k = cut.crop((30, 0, 135, 135)).resize((205, 264), Image.NEAREST) if False else cut.crop((28, 10, 131, 142)).resize((206, 264), Image.LANCZOS)
                top.paste(k, (x, y))
                dr.text((x + 2, y + 267), f"x2, {name}, {what if j == 0 else 'razem'}", fill=INK, font=small)
    top.save(f"{OUT}/{VER}_kamera_gracza.png")


def proba():
    """The sphere alone at the camera's 35 studs through one beat: true size and x6."""
    R["fb"].clear()
    cam = R["scene"](opt.get("--sky", "dzien"), (1280, 720), 32)
    cobbles(opt.get("--sky", "dzien") == "noc")
    lit, cells = Lit(cam), []
    look(cam, direction(180, 35), (0, 0, 1))
    for i in range(12):
        t = MEET + i * 5 / 12
        lit.at(t)
        cut = shot(f"q{i}", (656, 306, 696, 346))
        im = Image.new("RGB", (200, 245), (27, 29, 36))
        im.paste(cut.resize((200, 200), Image.LANCZOS), (0, 0))
        im.paste(cut, (80, 203))
        cells.append((f"{t:.2f} s", im))
    board(f"{VER}_proba_{opt.get('--sky', 'dzien')}.png", cells, 6, f"{VER}: 1x i x5")


def garderoba():
    """The wardrobe's own camera (12.1 studs, 330 x 370): no light, no bloom."""
    cells = []
    for path in OUTFITS:
        name, cam, lit = dressed(path, "garderoba", (330, 370), 32, lamp=False)
        yaw, rise, far = R["VIEWS"]["garderoba"]
        look(cam, direction(yaw, math.degrees(rise)), (0, 0, 1.2), far=far / math.cos(rise), fov=40)
        for t, what in ((OPEN, "w ruchu"), (MEET, "razem")):
            lit.at(t)
            cells.append((f"{name}, {what}", shot(f"k{len(cells)}")))
    board(f"{VER}_garderoba.png", cells, 6, f"Sfera Gwiazd {VER} w podglądzie garderoby (bez światła i bloomu)")


def rytm():
    moments = [(t, f"{t:g} s") for t in (0, .5, 1, 2, 4)]
    moments.insert(2, (MEET, f"{MEET:g} s: razem, błysk"))
    cells = []
    name, cam, lit = dressed(OUTFITS[1], "noc", (300, 300), 40)
    x, y, z = dane.AT
    c = Vector((-x, z, y + 1))
    for d, s, off, what in ((direction(180, 35), 1.75, Vector(), "z bliska"), (direction(180, 35), 4.6, Vector((1.2, 0, -.5)), name)):
        look(cam, d, c + off, s)
        for t, label in moments:
            lit.at(t)
            cells.append((f"{label} ({what})" if s > 2 else label, shot(f"r{len(cells)}")))
    board(f"{VER}_rytm.png", cells, 6, f"Sfera Gwiazd {VER}: rytm co 5 s z kamery od tyłu (35 st.), noc")


os.makedirs(TMP, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
for name in opt.get("--only", "widoki,postac,gracz,garderoba,rytm").split(","):
    {"widoki": widoki, "postac": postac, "gracz": gracz, "garderoba": garderoba, "rytm": rytm, "proba": proba}[name]()
    print("done", name, flush=True)
