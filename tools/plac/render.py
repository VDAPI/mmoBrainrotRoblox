"""2026-12-15 plac_czempionow: preview renders of the Champions' Square without Studio (Blender's bpy, Cycles on the CPU).

    lune run tools/plac/dump.luau /tmp/plac/plac.json
    python3 tools/plac/render.py /tmp/plac/plac.json OUT_PREFIX [--samples 48]

Writes OUT_PREFIX_aleja.png, _ptak (oblique from the south-east), _eksedra (the boards), _droga (the fingerpost at
the arena's exit) and (from the Ristalle's north gate along the alley, 1280 x 720) and OUT_PREFIX_gora.png (from
above, the square and the path round the arena, 1280 x 1280). The scene: every TownGen piece (shell, detail and fine)
and light in the dump's box, the terrain in its colours, blocky marble stand-ins for the statues (the server builds the
real figures), the light of style C "cool dusk" (docs/wyglad/STYL.md): a low warm sun, a navy sky, amber lamps.
Roblox axes (x east, y up, z south) become Blender's (x, -z, y).
"""
import argparse
import json
import math
import sys

import bpy
from mathutils import Matrix, Vector

ap = argparse.ArgumentParser()
ap.add_argument("dump")
ap.add_argument("out")
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--only", default="")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

data = json.load(open(args.dump))

C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))


def to_b(x, y, z):
    return Vector((x, -z, y))


def hexrgb(h, alpha=1.0):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, alpha)


# --- scene ----------------------------------------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0

world = bpy.data.worlds.new("dusk")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
bg = wn["Background"]
sky = wn.new("ShaderNodeTexGradient")
coord = wn.new("ShaderNodeTexCoord")
mapping = wn.new("ShaderNodeMapping")
ramp = wn.new("ShaderNodeValToRGB")
sep = wn.new("ShaderNodeSeparateXYZ")
world.node_tree.links.new(coord.outputs["Generated"], sep.inputs[0])
# the sky by the view direction's height: warm haze at the horizon, navy above (style C)
mapr = wn.new("ShaderNodeMapRange")
world.node_tree.links.new(coord.outputs["Window"], mapr.inputs[0])
geo = wn.new("ShaderNodeNewGeometry")
sepv = wn.new("ShaderNodeSeparateXYZ")
world.node_tree.links.new(geo.outputs["Incoming"], sepv.inputs[0])
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = hexrgb("#8A90A8")
ramp.color_ramp.elements[1].position = 0.35
ramp.color_ramp.elements[1].color = hexrgb("#1E2A48")
neg = wn.new("ShaderNodeMath")
neg.operation = "MULTIPLY"
neg.inputs[1].default_value = -1.0
world.node_tree.links.new(sepv.outputs["Z"], neg.inputs[0])
world.node_tree.links.new(neg.outputs[0], ramp.inputs[0])
world.node_tree.links.new(ramp.outputs[0], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.9

sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.energy = 0.55
sun_data.color = (1.0, 0.72, 0.55)
sun_data.angle = math.radians(3)
sun = bpy.data.objects.new("sun", sun_data)
scene.collection.objects.link(sun)
# low in the west-south-west
sun.rotation_euler = (math.radians(78), 0, math.radians(-115))

# --- materials --------------------------------------------------------------------------------------------------------


def make_mat(name, emission=False, metal=False, glass=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    info = nt.nodes.new("ShaderNodeObjectInfo")
    nt.links.new(info.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    if metal:
        bsdf.inputs["Metallic"].default_value = 0.7
        bsdf.inputs["Roughness"].default_value = 0.4
    if emission:
        nt.links.new(info.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 6.0
    if glass:
        bsdf.inputs["Roughness"].default_value = 0.1
    nt.links.new(info.outputs["Alpha"], bsdf.inputs["Alpha"])
    return m


MAT = {
    "base": make_mat("base"),
    "neon": make_mat("neon", emission=True),
    "metal": make_mat("metal", metal=True),
    "glass": make_mat("glass", glass=True),
}


def mat_for(m):
    if m == "Neon":
        return MAT["neon"]
    if m in ("Metal", "DiamondPlate", "CorrodedMetal", "Foil"):
        return MAT["metal"]
    if m == "Glass":
        return MAT["glass"]
    return MAT["base"]


# --- unit meshes in Roblox local space ----------------------------------------------------------------------------------


def mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    return me


def unit_box():
    v = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, f


def unit_wedge():
    v = [(-.5, -.5, -.5), (.5, -.5, -.5), (-.5, -.5, .5), (.5, -.5, .5), (-.5, .5, .5), (.5, .5, .5)]
    f = [(0, 1, 3, 2), (2, 3, 5, 4), (0, 4, 5, 1), (0, 2, 4), (1, 5, 3)]
    return v, f


def unit_cyl(n=20):
    v, f = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        v.append((-.5, .5 * math.cos(a), .5 * math.sin(a)))
        v.append((.5, .5 * math.cos(a), .5 * math.sin(a)))
    for i in range(n):
        j = (i + 1) % n
        f.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    f.append(tuple(2 * i for i in range(n))[::-1])
    f.append(tuple(2 * i + 1 for i in range(n)))
    return v, f


def unit_ball(n=12, m=8):
    v, f = [], []
    for j in range(m + 1):
        t = math.pi * j / m
        for i in range(n):
            a = 2 * math.pi * i / n
            v.append((.5 * math.sin(t) * math.cos(a), .5 * math.cos(t), .5 * math.sin(t) * math.sin(a)))
    for j in range(m):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            f.append((a, b, b + n, a + n))
    return v, f


MESH = {
    "box": mesh("box", *unit_box()),
    "wedge": mesh("wedge", *unit_wedge()),
    "corner": mesh("corner", *unit_wedge()),
    "cyl": mesh("cyl", *unit_cyl()),
    "ball": mesh("ball", *unit_ball()),
}
for name, me in MESH.items():
    for m in MAT.values():
        pass

coll = bpy.data.collections.new("plac")
scene.collection.children.link(coll)
mesh_by = {}


def shaped(shape, mat):
    key = (shape, mat.name)
    if key not in mesh_by:
        me = MESH.get(shape, MESH["box"]).copy()
        me.materials.append(mat)
        mesh_by[key] = me
    return mesh_by[key]


def place(shape, size, pos, rot, color, material, alpha=1.0, name="p"):
    me = shaped(shape, mat_for(material))
    ob = bpy.data.objects.new(name, me)
    R = Matrix(((rot[0], rot[1], rot[2]), (rot[3], rot[4], rot[5]), (rot[6], rot[7], rot[8])))
    S = Matrix.Diagonal(Vector(size))
    L = C @ R @ S
    M = L.to_4x4()
    M.translation = to_b(*pos)
    ob.matrix_world = M
    ob.color = hexrgb(color, alpha)
    coll.objects.link(ob)
    return ob


for p in data["pieces"]:
    if p.get("tag") in ("portal", "barrier"):
        continue
    alpha = 1.0 - float(p.get("t") or 0)
    if alpha <= 0.02:
        continue
    color = p["c"]
    material = p["m"]
    if p.get("tag") == "lamp" and material != "Neon":
        material, color = "Neon", "#FFB35C"  # dusk: the lamps are lit
    place(p["s"], p["size"], p["p"], p["r"], color, material, alpha)

# --- lights ---------------------------------------------------------------------------------------------------------------
for i, l in enumerate(data["lights"]):
    ld = bpy.data.lights.new(f"l{i}", "POINT")
    r = l["range"]
    ld.energy = 3.0 * l["b"] * r
    ld.color = hexrgb(l["c"])[:3]
    ld.shadow_soft_size = 0.4
    ob = bpy.data.objects.new(f"l{i}", ld)
    ob.location = to_b(*l["p"])
    coll.objects.link(ob)

# --- terrain ---------------------------------------------------------------------------------------------------------------
x1, x2, z1, z2 = data["box"]
step, nx, nz = data["step"], data["nx"], data["nz"]
H = data["heights"]
verts = []
for j in range(nz):
    for i in range(nx):
        verts.append(tuple(to_b(x1 + i * step, H[j * nx + i], z1 + j * step)))
faces = []
for j in range(nz - 1):
    for i in range(nx - 1):
        a = j * nx + i
        faces.append((a, a + nx, a + nx + 1, a + 1))
tme = mesh("terrain", verts, faces)
attr = tme.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
mats = data["mats"]
for fi, poly in enumerate(tme.polygons):
    c = hexrgb(mats[fi])
    for li in poly.loop_indices:
        attr.data[li].color = c
tmat = bpy.data.materials.new("terrain")
tmat.use_nodes = True
tnt = tmat.node_tree
tb = tnt.nodes["Principled BSDF"]
tc = tnt.nodes.new("ShaderNodeVertexColor")
tc.layer_name = "col"
tnt.links.new(tc.outputs["Color"], tb.inputs["Base Color"])
tb.inputs["Roughness"].default_value = 0.95
tme.materials.append(tmat)
tob = bpy.data.objects.new("terrain", tme)
coll.objects.link(tob)

# --- statue stand-ins (marble, gilt weapons) -------------------------------------------------------------------------------
MARBLE, MARBLE_SHADE, GILT = "#EEEAE0", "#D8D1C2", "#D4AE52"


def statue(st):
    s = st["scale"]
    f = math.radians(st["facing"])
    c, sn = math.cos(f), math.sin(f)
    R = [c, 0, sn, 0, 1, 0, -sn, 0, c]

    def part(shape, size, lx, ly, lz, color, material="Marble", rot=None):
        wx = st["x"] + (c * lx + sn * lz) * s
        wz = st["z"] + (-sn * lx + c * lz) * s
        wy = st["y"] + ly * s
        r = R
        if rot is not None:
            a = Matrix(((R[0], R[1], R[2]), (R[3], R[4], R[5]), (R[6], R[7], R[8]))) @ rot
            r = [a[0][0], a[0][1], a[0][2], a[1][0], a[1][1], a[1][2], a[2][0], a[2][1], a[2][2]]
        place(shape, [v * s for v in size], (wx, wy, wz), r, color, material)

    tilt = lambda deg: Matrix.Rotation(math.radians(deg), 3, "X")
    for x in (-0.5, 0.5):
        part("box", (0.85, 2.0, 0.9), x, 1.0, 0, MARBLE_SHADE)
    part("box", (2.0, 2.0, 1.0), 0, 3.0, 0, MARBLE_SHADE)
    part("box", (2.3, 0.6, 1.2), 0, 3.75, 0, MARBLE_SHADE)  # shoulders / mantle
    part("ball", (1.2, 1.3, 1.2), 0, 4.65, 0, MARBLE)
    cls, weapon, off = st["class"], st["weapon"], st.get("offhand")
    # the right arm forward to the grip, the left by the off-hand
    part("box", (0.75, 1.9, 0.75), 1.4, 3.0, -0.35, MARBLE, rot=tilt(-25))
    part("box", (0.75, 1.9, 0.75), -1.4, 3.0, -0.2, MARBLE, rot=tilt(-15))
    if weapon in ("sword1h", "sword2h"):
        ln = 3.6 if weapon == "sword2h" else 2.6
        part("box", (0.22, ln, 0.08), 1.4, 2.2 + ln / 2, -1.2, GILT, "Metal", rot=tilt(-35))
        part("box", (1.0, 0.15, 0.2), 1.4, 2.2, -1.0, GILT, "Metal")
    elif weapon in ("staff", "scepter"):
        ln = 5.4 if weapon == "staff" else 2.4
        part("cyl", (ln, 0.22, 0.22), 1.4, 1.2 + ln / 2, -1.0, GILT, "Metal", rot=Matrix.Rotation(math.pi / 2, 3, "Z"))
        part("ball", (0.6, 0.6, 0.6), 1.4, 1.2 + ln, -1.0, GILT, "Metal")
    elif weapon in ("longbow", "bow"):
        part("box", (0.18, 4.6, 0.18), -1.5, 3.0, -0.9, GILT, "Metal")
    if off == "shield":
        part("box", (1.7, 2.2, 0.2), -1.75, 2.8, -0.55, GILT, "Metal")
    elif off == "tome":
        part("box", (0.9, 1.1, 0.35), -1.2, 3.3, -0.9, GILT, "Metal")
    elif off == "orb":
        part("ball", (0.7, 0.7, 0.7), -1.4, 3.4, -1.1, GILT, "Metal")


for st in data["statues"]:
    statue(st)

# --- cameras ---------------------------------------------------------------------------------------------------------------


def camera(name, eye, look, lens=None, ortho=None):
    cd = bpy.data.cameras.new(name)
    cd.clip_end = 2000
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    else:
        cd.lens = lens or 24
    ob = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(ob)
    e, t = to_b(*eye), to_b(*look)
    ob.location = e
    d = t - e
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


sq = data["square"]
fire = sq["fire"]
ground = 6.0
shots = [
    ("aleja", camera("aleja", (190, ground + 7.5, -211), (190, ground + 7.0, fire["z"] - 8), lens=20), 1280, 720),
    ("gora", camera("gora", (185, 400, -182), (185, 0, -182.01), ortho=210), 1280, 1280),
    ("ptak", camera("ptak", (232, ground + 38, -196), (190, ground + 3, -238), lens=22), 1280, 720),
    ("eksedra", camera("eksedra", (183, ground + 5.5, -232), (195, ground + 5.0, -252), lens=22), 1280, 720),
    ("droga", camera("droga", (165, ground + 4, -92), (128, ground + 4, -112), lens=24), 1280, 720),
]
for name, cam, w, h in shots:
    if args.only and name != args.only:
        continue
    scene.camera = cam
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.filepath = f"{args.out}_{name}.png"
    bpy.ops.render.render(write_still=True)
    print("wrote", scene.render.filepath)
