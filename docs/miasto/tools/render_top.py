"""Top view of the city plan (R06 control render): heights, water, streets, squares, bridges, lots, gardens, the
whole Blender buildings (cores), specials, NPCs and gates. python3 render_top.py [out.png] [px_per_stud]"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Polygon

import extras as E
import plan as P

OUT = sys.argv[1] if len(sys.argv) > 1 else "plan_B_top.png"
S = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
N = int(P.SIZE * S)


def px(x, z):
    return ((x + P.HALF) * S, (z + P.HALF) * S)


step = 4
xs = np.arange(-P.HALF, P.HALF, step) + step / 2
img = np.zeros((len(xs), len(xs), 3), dtype=np.uint8)
for j, z in enumerate(xs):
    for i, x in enumerate(xs):
        h = P.height_at(x, z)
        if h < P.WATER["level"]:
            img[j, i] = (60, 110, 170)
        else:
            v = max(0.0, min(1.0, h / 40))
            img[j, i] = (int(110 + 120 * v), int(140 + 90 * v), int(90 + 110 * v))
im = Image.fromarray(img).resize((N, N), Image.NEAREST)
d = ImageDraw.Draw(im, "RGBA")


def poly(pts, fill=None, outline=None, width=1):
    d.polygon([px(x, z) for x, z in pts], fill=fill, outline=outline, width=width)


d.line([px(x, z) for x, z in P.WALL + [P.WALL[0]]], fill=(70, 60, 60), width=int(4 * S))
for g in E.GARDENS:
    poly(g["poly"], fill=(80, 140, 60, 90))
for st in P.STREETS + P.POST_STREETS:
    col = {"main": (200, 190, 170), "lane": (175, 170, 160), "alley": (150, 130, 100)}[st["kind"]]
    d.line([px(x, z) for x, z in st["pts"]], fill=col, width=max(1, int(st["w"] * S)))
for sq in P.SQUARES:
    poly(sq["poly"], fill=(190, 185, 175, 220) if sq["mat"] == "Cobblestone" else (220, 210, 185, 200))
# 2026-12-16: the Rynek's paving tones, its furniture, the pond's boulders, the Forge's mill race, the street lamps
TONE = dict(Limestone=(232, 224, 200), Pavement=(160, 160, 165), Cobblestone=(150, 145, 140),
            Ground=(150, 130, 100))
for v in P.PAVING + P.CEMETERY_PAVING + P.APPROACHES:
    if "poly" in v:
        poly(v["poly"], fill=TONE[v["mat"]])
    else:
        d.line([px(x, z) for x, z in v["pts"]], fill=TONE[v["mat"]], width=max(1, int(v["w"] * S)))
for r in P.RAMPS:
    d.line([px(x, z) for x, z, _ in r["pts"]], fill=(160, 150, 140), width=int(r["w"] * S))
for b in P.BRIDGES:
    poly(list(P.bridge_poly(b).exterior.coords), fill=(120, 90, 60), outline=(40, 30, 20))
for w in P.RETAINING:
    d.line([px(w["x1"], w["z1"]), px(w["x2"], w["z2"])], fill=(60, 60, 60), width=max(1, int(2.5 * S)))
for l in P.LOTS:
    poly(list(P.rect_poly(l["x"], l["z"], l["w"], l["d"], l["rot"]).exterior.coords), fill=(170, 80, 60),
         outline=(60, 30, 20))
for sp in P.SPECIALS:
    poly(list(P.rect_poly(sp["x"], sp["z"], sp["w"], sp["d"], sp["rot"]).exterior.coords), outline=(255, 255, 0))
for m in P.MODELS:
    core = m["core_poly"]
    for g in (core.geoms if hasattr(core, "geoms") else [core]):
        poly(list(g.exterior.coords), fill=(240, 190, 70, 220), outline=(90, 60, 10))
    poly(list(m["box_poly"].exterior.coords), outline=(90, 60, 10))
    x, z = m["arrive"]
    d.ellipse([px(x - 2, z - 2), px(x + 2, z + 2)], fill=(255, 0, 255))
    d.text(px(m["x"] - 10, m["z"]), m["id"], fill=(0, 0, 0))
for s in P.STALLS:
    poly(list(P.rect_poly(s["x"], s["z"], 10, 5, s["rot"]).exterior.coords), fill=s["color"])
    fx, fz = P.front_of(s["rot"])
    d.line([px(s["x"], s["z"]), px(s["x"] + fx * 4, s["z"] + fz * 4)], fill=(0, 0, 0), width=1)
for w in P.MARKET_WAYS:
    d.line([px(*w["a"]), px(*w["b"])], fill=(255, 255, 255, 60), width=max(1, int(w["w"] * S)))
for m in P.MARKET:
    poly(list(P.market_poly(m).exterior.coords), fill=(90, 60, 30), outline=(255, 255, 255))
for v in P.PLAZA:
    r = {"planter": 2.5, "bench": 2, "Cart": 5}.get(v["kind"], 3)
    col = {"planter": (40, 120, 40), "bench": (120, 80, 40)}.get(v["kind"], (90, 60, 30))
    d.ellipse([px(v["x"] - r, v["z"] - r), px(v["x"] + r, v["z"] + r)], fill=col, outline=(0, 0, 0))
for bx, bz, bs in P.MAGE_BOULDERS:
    d.ellipse([px(bx - bs, bz - bs), px(bx + bs, bz + bs)], fill=(110, 105, 100), outline=(40, 40, 40))
fr = P.FORGE_RACE
d.line([px(fr["a"][0], fr["a"][1]), px(fr["b"][0], fr["b"][1])], fill=(110, 80, 50), width=max(2, int(fr["w"] * S)))
import os
import re
_city = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "src", "shared", "Data", "Town",
                          "city.luau"), encoding="utf-8").read()
for m in re.finditer(r'kind = "(post|rampLantern)", x = ([-\d.]+), z = ([-\d.]+)', _city):
    x, z = float(m.group(2)), float(m.group(3))
    d.ellipse([px(x - 1.6, z - 1.6), px(x + 1.6, z + 1.6)], fill=(255, 220, 40), outline=(60, 40, 0))
w = P.FORGE_WHEEL
wf = P.front_of(w["rot"])  # the wheel's plane runs along the flow (local Z), its axle along local X
d.line([px(w["x"] + wf[0] * w["r"], w["z"] + wf[1] * w["r"]), px(w["x"] - wf[0] * w["r"], w["z"] - wf[1] * w["r"])],
       fill=(90, 50, 20), width=max(2, int(2.5 * S)))
# miasto R10: the fillers (their 12 x 12 patches, the front's tick, a letter of the kind)
FILL_COL = dict(well=(60, 120, 200), washing=(240, 240, 240), woodpile=(140, 90, 40), garden=(60, 180, 60),
                hayCart=(230, 200, 80), dovecote=(160, 160, 200), workshop=(200, 120, 60), henhouse=(220, 60, 60))
for f in E.FILLERS:
    poly(list(P.rect_poly(f["x"], f["z"], 12, 12, f["rot"]).exterior.coords), fill=FILL_COL[f["kind"]] + (200,),
         outline=(0, 0, 0))
    fx, fz = P.front_of(f["rot"])
    d.line([px(f["x"], f["z"]), px(f["x"] + fx * 8, f["z"] + fz * 8)], fill=(0, 0, 0), width=2)
    d.text(px(f["x"] - 2, f["z"] - 3), f["kind"][:2], fill=(0, 0, 0))
for n, (x, z, f) in P.NPCS.items():
    d.ellipse([px(x - 2, z - 2), px(x + 2, z + 2)], fill=(0, 200, 255))
for g in P.GATES:
    d.rectangle([px(g["x"] - 6, g["z"] - 6), px(g["x"] + 6, g["z"] + 6)], fill=(30, 30, 30))
    d.text(px(g["x"] + 8, g["z"]), g["name"], fill=(0, 0, 0))
x, z, _ = P.SPAWN
d.ellipse([px(x - 4, z - 4), px(x + 4, z + 4)], fill=(0, 255, 0), outline=(0, 0, 0))
d.text((10, 10), f"Vaelthorn plan B: walls {round(P.WALL_POLY.area / 1000)}k st2, lots {len(P.LOTS)}, "
                 f"gardens {len(E.GARDENS)}", fill=(0, 0, 0))
im.save(OUT)
print("wrote", OUT)
