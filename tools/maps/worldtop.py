"""Top view of the open world round the city (owner 2026-12-17): the export of tools/maps/worldview.luau drawn from above
with hill shading, water, the materials and every piece's footprint (highest on top).
python tools/maps/worldtop.py world.json out.png [px_per_stud] [--grid]
--grid: the squares of the open maps and the lands in red, the walked ways in yellow (tunnels violet).
"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

src, out = sys.argv[1], sys.argv[2]
S = float(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 0.75
GRID = "--grid" in sys.argv

COL = {
    "Grass": (92, 122, 60), "LeafyGrass": (58, 78, 44), "Ground": (122, 106, 78), "Mud": (70, 62, 48),
    "Rock": (95, 92, 85), "Slate": (78, 76, 72), "Sand": (190, 168, 120), "Cobblestone": (138, 128, 112),
    "Pavement": (122, 115, 105), "Limestone": (186, 174, 150), "Snow": (235, 240, 245), "Basalt": (46, 44, 48),
    "Concrete": (200, 195, 185), "Asphalt": (110, 105, 100), "Salt": (140, 135, 125), "Glacier": (170, 215, 235),
    "Sandstone": (110, 50, 40), "Ice": (200, 230, 245), "CrackedLava": (255, 110, 40), "Void": (20, 20, 28), "Water": (52, 92, 128),
}

d = json.load(open(src))
T = d["terrain"]
st = T["step"]
H = np.array(T["heights"], dtype=float)
nz, nx = H.shape
x1, z1 = T["x1"], T["z1"]
img = np.zeros((nz, nx, 3))
for j in range(nz):
    for i in range(nx):
        w = T["water"][j][i]
        if w is not False and w is not None and w > H[j, i]:
            img[j, i] = (52, 92, 128)
        else:
            img[j, i] = COL.get(T["materials"][j][i], (255, 0, 255))
gx = np.gradient(H, axis=1) / st
gz = np.gradient(H, axis=0) / st
nrm = np.dstack([-gx, np.ones_like(H), -gz])
nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
sun = np.array([-0.5, 0.75, -0.45])
sun /= np.linalg.norm(sun)
lam = np.clip(nrm @ sun, 0, 1)
img = img * (0.55 + 0.6 * lam)[:, :, None]
Wpx, Hpx = int(nx * st * S), int(nz * st * S)
im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((Wpx, Hpx), Image.BILINEAR)
dr = ImageDraw.Draw(im, "RGBA")


def px(x, z):
    return ((x - x1) * S, (z - z1) * S)


pcs = [p for p in d["pieces"] if not (p.get("t") and p["t"] >= 0.9)]
pcs.sort(key=lambda p: p["p"][1] + p["size"][1] / 2)
for p in pcs:
    R = np.array(p["r"]).reshape(3, 3)
    sx, sy, sz = p["size"]
    # footprint: the box's corners projected on the ground plane
    corners = []
    for a in (-0.5, 0.5):
        for b in (-0.5, 0.5):
            for c in (-0.5, 0.5):
                v = R @ np.array([a * sx, b * sy, c * sz]) + np.array(p["p"])
                corners.append((v[0], v[2]))
    pts = np.array(corners)
    # convex hull (monotone chain)
    P = sorted(set(map(tuple, np.round(pts, 3))))
    if len(P) < 3:
        continue

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, hi = [], []
    for q in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(P):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    hull = lo[:-1] + hi[:-1]
    c = p["c"]
    rgb = tuple(int(c[k:k + 2], 16) for k in (1, 3, 5))
    top = p["p"][1] + sy / 2
    k = 0.8 + min(0.35, max(0.0, top / 60))
    rgb = tuple(min(255, int(v * k)) for v in rgb)
    a = 255 if p["m"] != "Glass" else 160
    if p["s"] == "ball" or p["s"] == "cyl":
        xs = [q[0] for q in hull]
        zs = [q[1] for q in hull]
        dr.ellipse([px(min(xs), min(zs)), px(max(xs), max(zs))], fill=rgb + (a,))
    else:
        dr.polygon([px(*q) for q in hull], fill=rgb + (a,))

if GRID:
    for q in d.get("squares", []):
        dr.rectangle([px(q["x1"], q["z1"]), px(q["x2"], q["z2"])], outline=(220, 40, 40, 200), width=2)
        dr.text((px(q["x1"], q["z1"])[0] + 4, px(q["x1"], q["z1"])[1] + 4), q["id"], fill=(255, 230, 230, 255))
    for w in d.get("ways", []):
        pts = [px(p[0], p[1]) for p in w["pts"]]
        dr.line(pts, fill=(255, 200, 0, 160) if not w["tunnel"] else (200, 0, 255, 160), width=2)
im.save(out)
print("wrote", out, im.size, len(pcs), "pieces")
