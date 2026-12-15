"""Blockout of one region road (open-world plan, card swiat.droga v2): what the player sees.

Usage: /tmp/bpyenv/bin/python tools/swiat/droga_3d.py OUT_DIR
bpy 5.3 as a module. 1 Blender unit = 1 stud (player ~5 studs). Grey-box only: shapes and layout, not final art.
Renders three views (player height, game camera, high overview) and writes labels.json with 2D positions of key
spots per view (drawn on by tools/swiat/podpisy.py).
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

OUT = Path(sys.argv[-1])
OUT.mkdir(parents=True, exist_ok=True)
R = random.Random(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def road_y(x):
    return 22 * math.sin(x / 85.0) + 6 * math.sin(x / 31.0)


def cliff_edge(x):
    return 62 + 14 * math.sin(x / 47.0)


def river_x(y):
    return 205 + 10 * math.sin(y / 28.0)


RAMP = [(-55, road_y(-55)), (-40, 40), (-22, 72), (-8, 92)]  # side path up the cliff
LEDGE = (-4, 100, 34)


def seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)))
    return math.hypot(px - ax - vx * t, py - ay - vy * t), t


def height(x, y):
    h = 1.6 * math.sin(x / 37) * math.cos(y / 41) + 0.8 * math.sin(x / 13 + y / 17)
    t = y - cliff_edge(x)
    if t > 0:
        rough = 5 * math.sin(x / 9 + y / 7) + 3 * math.sin(x / 4.3) + 2 * math.cos(y / 3.1)
        h += min(34 + 8 * math.sin(x / 23), t * 2.2) + rough * min(1, t / 6)
    # far south hills behind the forest
    if y < -120:
        h += min(30, (-120 - y) * 0.6)
    # river bed
    dr = abs(x - river_x(y))
    if dr < 16:
        h = min(h, -3 + dr * 0.15)
    # side path ramp and ledge
    for (ax, ay), (bx, by), z0, z1 in [(RAMP[0], RAMP[1], 0, 12), (RAMP[1], RAMP[2], 12, 26), (RAMP[2], RAMP[3], 26, 34)]:
        d, tt = seg_dist(x, y, ax, ay, bx, by)
        if d < 4.5:
            h = z0 + (z1 - z0) * tt
    if math.hypot(x - LEDGE[0], y - LEDGE[1]) < 11:
        h = LEDGE[2]
    # road: flatten
    dy = abs(y - road_y(x))
    if dy < 12 and abs(x - river_x(y)) > 14:
        k = max(0, (dy - 7) / 5)
        h = h * k + 0.3 * (1 - k)
    return h


def color(x, y, h):
    dy = abs(y - road_y(x))
    on_path = any(seg_dist(x, y, *a, *b)[0] < 3.2 for a, b in zip(RAMP, RAMP[1:]))
    if dy < 7 or on_path:
        return (0.42, 0.31, 0.19, 1)
    if h > 7:
        g = 0.33 + 0.05 * math.sin(x / 5 + h)
        return (g, g * 0.97, g * 0.93, 1)
    if abs(x - river_x(y)) < 18:
        return (0.55, 0.5, 0.36, 1)
    v = 0.04 * math.sin(x / 7) * math.cos(y / 9)
    return (0.22 + v, 0.42 + v, 0.13, 1)


# ---------------------------------------------------------------- terrain
X0, X1, Y0, Y1, STEP = -320, 320, -200, 170, 2.0
nx, ny = int((X1 - X0) / STEP) + 1, int((Y1 - Y0) / STEP) + 1
verts, faces, cols = [], [], []
for j in range(ny):
    for i in range(nx):
        x, y = X0 + i * STEP, Y0 + j * STEP
        verts.append((x, y, height(x, y)))
for j in range(ny - 1):
    for i in range(nx - 1):
        a = j * nx + i
        faces.append((a, a + 1, a + nx + 1, a + nx))
mesh = bpy.data.meshes.new("teren")
mesh.from_pydata(verts, [], faces)
attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
for k, (x, y, h) in enumerate(verts):
    attr.data[k].color = color(x, y, h)
ter = bpy.data.objects.new("teren", mesh)
scene.collection.objects.link(ter)
for p in mesh.polygons:
    p.use_smooth = True


def mat(name, rgb, rough=0.85, emit=0.0, vcol=False, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    if vcol:
        a = m.node_tree.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "Col"
        m.node_tree.links.new(a.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
    return m


ter.data.materials.append(mat("teren", (0, 0, 0), vcol=True))

# water
bpy.ops.mesh.primitive_plane_add(size=1, location=(205, -15, -1.2))
w = bpy.context.object
w.scale = (40, 400, 1)
w.data.materials.append(mat("woda", (0.16, 0.38, 0.6), rough=0.08))

M = {
    "trunk": mat("pien", (0.25, 0.16, 0.09)),
    "leaf": mat("igly", (0.08, 0.24, 0.1)),
    "leaf2": mat("liscie", (0.16, 0.34, 0.12)),
    "rock": mat("skala", (0.36, 0.35, 0.34)),
    "wood": mat("drewno", (0.4, 0.26, 0.13)),
    "roof": mat("dach", (0.45, 0.16, 0.1)),
    "wolf": mat("wilk", (0.2, 0.2, 0.22)),
    "gob": mat("goblin", (0.3, 0.5, 0.18)),
    "elite": mat("elita", (0.45, 0.15, 0.6), emit=0.3),
    "gold": mat("zloto", (1.0, 0.75, 0.2), rough=0.3, emit=0.4),
    "cloth": mat("plotno", (0.75, 0.68, 0.5)),
    "fire": mat("ogien", (1.0, 0.45, 0.1), emit=8),
    "lamp": mat("lampa", (1.0, 0.8, 0.45), emit=6),
    "hero": mat("gracz", (0.15, 0.3, 0.75)),
}


def box(loc, size, m, rot=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, rot))
    o = bpy.context.object
    o.scale = size
    o.data.materials.append(M[m])
    return o


def cyl(loc, r, d, m, verts=8, cone=False, r2=0.0, rot=(0, 0, 0)):
    if cone:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=d, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot)
    o = bpy.context.object
    o.data.materials.append(M[m])
    return o


def ico(loc, r, m, sub=1, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.object
    o.scale = scale
    o.data.materials.append(M[m])
    return o


# template trees, linked copies
pine_t = cyl((0, 0, -500), 0.8, 6, "trunk")
pine_c = cyl((0, 0, -500), 5, 16, "leaf", cone=True)
oak_c = ico((0, 0, -500), 6, "leaf2", sub=2)


def tree(x, y, kind, s=1.0):
    z = height(x, y)
    t = pine_t.copy()
    t.location = (x, y, z + 3 * s)
    t.scale = (s, s, s)
    scene.collection.objects.link(t)
    c = (pine_c if kind == "pine" else oak_c).copy()
    c.location = (x, y, z + (13 if kind == "pine" else 10) * s)
    c.scale = (s, s, s * (1.0 if kind == "pine" else 0.8))
    scene.collection.objects.link(c)


# dense forest south-west (wall), a loose belt elsewhere, pines on the cliff top
for _ in range(900):
    x, y = R.uniform(-320, 120), R.uniform(-200, -26)
    if abs(y - road_y(x)) < 18 or math.hypot(x - 110, y + 70) < 55 or math.hypot(x + 120, y - road_y(-120) + 34) < 34:
        continue
    tree(x, y, "pine", R.uniform(0.8, 1.35))
for _ in range(160):
    x, y = R.uniform(-320, 320), R.uniform(cliff_edge(0) + 40, 170)
    if math.hypot(x - LEDGE[0], y - LEDGE[1]) < 20:
        continue
    tree(x, y, "pine", R.uniform(0.9, 1.3))
for _ in range(120):
    x, y = R.uniform(120, 320), R.uniform(-200, -30)
    if abs(x - river_x(y)) < 22 or math.hypot(x - 110, y + 70) < 55:
        continue
    tree(x, y, "oak", R.uniform(0.8, 1.2))
for x in range(-300, 300, 40):  # a few roadside oaks on the north verge
    y = road_y(x) + 16 + R.uniform(0, 8)
    if y < cliff_edge(x) - 4 and abs(x - river_x(y)) > 25 and not (-70 < x < 10):
        tree(x, y, "oak", 0.8)

# boulders narrowing the road + scree under the cliff
for x, side in [(55, 1), (62, -1), (70, 1), (-150, -1), (-140, 1)]:
    y = road_y(x) + side * 9.5
    ico((x, y, height(x, y) + 2), R.uniform(3.5, 5), "rock", sub=1, scale=(1.3, 1, 0.8))
for _ in range(60):
    x = R.uniform(-300, 300)
    y = cliff_edge(x) + R.uniform(-4, 3)
    ico((x, y, height(x, y) + 1), R.uniform(1.5, 4), "rock", sub=1, scale=(1.2, 1, 0.7))

# bridge over the river
yb = road_y(river_x(road_y(205)))
xb = river_x(yb)
box((xb, yb, 1.4), (36, 12, 1.2), "wood")
for dx in (-16, 16):
    for dy in (-6, 6):
        box((xb + dx, yb + dy, 0), (1.2, 1.2, 6), "wood")
box((xb, yb - 6, 3.2), (36, 0.6, 0.6), "wood")
box((xb, yb + 6, 3.2), (36, 0.6, 0.6), "wood")

# outpost: hut, wagon, lamp, fence
ox, oy = -235, road_y(-235) + 22
oz = height(ox, oy)
box((ox, oy, oz + 5), (16, 12, 10), "wood")
roof = cyl((ox, oy, oz + 13), 11, 7, "roof", verts=4, cone=True, rot=(0, 0, math.pi / 4))
roof.scale = (1.1, 0.85, 1)
wx, wy = -205, road_y(-205) + 12
box((wx, wy, height(wx, wy) + 3), (10, 5, 2.4), "wood")
cyl((wx, wy, height(wx, wy) + 6.5), 3.2, 10, "cloth", verts=12, rot=(0, math.pi / 2, 0))
for dx in (-3.5, 3.5):
    for dy in (-3, 3):
        cyl((wx + dx, wy + dy, height(wx, wy) + 1.6), 1.6, 0.6, "wood", verts=10, rot=(math.pi / 2, 0, 0))
for lx in (-260, -215, -120, 10, 140):
    ly = road_y(lx) + 9
    lz = height(lx, ly)
    box((lx, ly, lz + 5), (0.5, 0.5, 10), "wood")
    ico((lx, ly, lz + 10.5), 0.9, "lamp", sub=1)

# hunting ground clearing (south-east): wolf pack of 6 around a den
cx, cy = 110, -70


def wolf(x, y, rot, s=1.0, m="wolf"):
    z = height(x, y)
    parts = [box((x, y, z + 2.6 * s), (5 * s, 1.8 * s, 1.9 * s), m, rot)]
    hx, hy = x + math.cos(rot) * 3.2 * s, y + math.sin(rot) * 3.2 * s
    parts.append(box((hx, hy, z + 3.4 * s), (2 * s, 1.5 * s, 1.5 * s), m, rot))
    for a in (1.8, -1.8):
        for b in (0.7, -0.7):
            lx = x + math.cos(rot) * a * s - math.sin(rot) * b * s
            ly = y + math.sin(rot) * a * s + math.cos(rot) * b * s
            parts.append(box((lx, ly, z + 0.9 * s), (0.5 * s, 0.5 * s, 1.8 * s), m, rot))


for i in range(6):
    a = i / 6 * 6.28 + 0.3
    wolf(cx + math.cos(a) * 16 + R.uniform(-4, 4), cy + math.sin(a) * 12 + R.uniform(-3, 3), a + 1.9, 1.0 if i else 1.35)
for i in range(5):  # second pack walking the road verge east of the bridge
    wolf(255 + i * 9, road_y(255 + i * 9) - 12 + R.uniform(-3, 3), 0.1, 0.95)
ico((cx - 22, cy - 22, height(cx - 22, cy - 22) + 2), 9, "rock", sub=2, scale=(1.4, 1, 0.8))

# goblin camp by the road (west): tents, fire, loot pile, 7 goblins


def goblin(x, y, rot):
    z = height(x, y)
    box((x, y, z + 2), (1.8, 1.4, 2.6), "gob", rot)
    ico((x, y, z + 4.2), 1.1, "gob", sub=1)
    box((x, y, z + 0.6), (1.9, 1.5, 1.2), "cloth", rot)


gx, gy = -120, road_y(-120) - 30
for tx, ty in [(-135, gy - 6), (-102, gy - 10), (-118, gy - 20)]:
    t = cyl((tx, ty, height(tx, ty) + 4), 6, 8, "cloth", verts=6, cone=True)
cyl((gx, gy + 4, height(gx, gy + 4) + 0.6), 2, 1.2, "rock", verts=8)
ico((gx, gy + 4, height(gx, gy + 4) + 2), 1.4, "fire", sub=1)
for k in range(14):
    lx, ly = gx + 10 + R.uniform(-3, 3), gy + 10 + R.uniform(-3, 3)
    ico((lx, ly, height(lx, ly) + R.uniform(0.4, 2)), R.uniform(0.5, 1.0), "gold", sub=1)
box((gx + 14, gy + 14, height(gx + 14, gy + 14) + 1.2), (3, 2, 2.4), "wood", 0.4)
for i in range(7):
    a = i / 7 * 6.28
    goblin(gx + math.cos(a) * 9, gy + 4 + math.sin(a) * 7, a)

# side path reward: elite + chest on the ledge
ex, ey, ez = LEDGE
box((ex - 4, ey + 2, ez + 1.4), (4, 2.6, 2.8), "wood")
box((ex - 4, ey + 2, ez + 3.0), (4.2, 2.8, 0.5), "gold")
box((ex + 4, ey - 1, ez + 4), (3, 2.4, 6), "elite")
ico((ex + 4, ey - 1, ez + 8.2), 1.7, "elite", sub=1)

# the player on the road (scale reference)
px, py = -175, road_y(-175)
box((px, py, 2.6), (1.6, 1.0, 3.2), "hero")
ico((px, py, 5.0), 0.9, "cloth", sub=1)

# ---------------------------------------------------------------- light, world, cameras
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(10), math.radians(-35)))
bpy.context.object.data.energy = 2.6
bpy.context.object.data.angle = math.radians(3)
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
sky = world.node_tree.nodes.new("ShaderNodeTexSky")
world.node_tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.25

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = int(__import__("os").environ.get("SAMPLES", "24"))
scene.cycles.use_denoising = True
scene.render.resolution_x = int(__import__("os").environ.get("RESX", "1600"))
scene.render.resolution_y = scene.render.resolution_x * 9 // 16
scene.view_settings.view_transform = "Standard"
scene.view_settings.exposure = -0.6

SPOTS = {
    "trakt": (-120, road_y(-120), 1),
    "posterunek z wozem": (ox, oy, oz + 14),
    "klify: nie wejdziesz": (60, 100, 40),
    "gęsty las: nie przejdziesz": (-60, -110, 16),
    "boczna ścieżka: elita + skrzynia": (ex, ey, ez + 9),
    "obóz goblinów (7)": (gx, gy, height(gx, gy) + 8),
    "wataha wilków (6)": (cx, cy, height(cx, cy) + 6),
    "głazy zwężają drogę": (62, road_y(62), 7),
    "most: jedyne przejście przez rzekę": (xb, yb, 5),
    "druga wataha idzie traktem": (275, road_y(275) - 12, 6),
    "gracz": (px, py, 7),
}


def shoot(name, loc, look):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = 24
    cam_data.clip_end = 3000
    cam = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam)
    cam.location = loc
    d = Vector(look) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    labels = {}
    for k, p in SPOTS.items():
        c = world_to_camera_view(scene, cam, Vector(p))
        if 0.02 < c.x < 0.98 and 0.04 < c.y < 0.96 and c.z > 0:
            labels[k] = (c.x * scene.render.resolution_x, (1 - c.y) * scene.render.resolution_y)
    return labels


views = {}
views["1_oczami_gracza"] = shoot("1_oczami_gracza", (-198, road_y(-198) - 1, 9), (-120, road_y(-120) - 14, 4))
views["2_kamera_gry"] = shoot("2_kamera_gry", (-215, road_y(-215) - 34, 34), (-140, road_y(-140) + 6, 2))
views["3_expowisko_wilkow"] = shoot("3_expowisko_wilkow", (78, road_y(78) - 4, 11), (114, -68, 3))
views["4_z_lotu_ptaka"] = shoot("4_z_lotu_ptaka", (30, -250, 175), (10, -5, 0))
(OUT / "labels.json").write_text(json.dumps(views, ensure_ascii=False, indent=1), encoding="utf-8")
print("done")
