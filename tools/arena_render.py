"""2026-12-15 arena_bryla: preview renders of the Ristalle without Studio.

Reads the JSON of tools/arena_dump.luau (pieces in world space, lights, the ground grid) and renders it with bpy
(Blender as a Python module, `pip install bpy`) in Cycles on the CPU: a style C dusk (docs/wyglad/STYL.md), Neon
pieces glowing, the arena's fires as point lights. One mesh per material kind with a colour per face corner, so
twenty thousand pieces of the city build in seconds.

    lune run tools/arena_dump.luau city /tmp/city.json 340
    lune run tools/arena_dump.luau pit /tmp/pit.json
    python3 tools/arena_render.py /tmp/city.json OUT_PREFIX [--views rynek,brama,gora,piasek] [--samples 48]

Writes OUT_PREFIX<view>.png (1280 x 720). Views: rynek (from the market by the fountain), brama (inside the east town
gate), gora (from above), piasek (from the west start on the sand), pit (the arena server field from its stand).
"""

import argparse
import json
import math
import sys

import bpy
import numpy as np

# Roblox (x, y up, z) -> Blender (x, -z, y)
P = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=float)


def rb(v):
    return np.array([v[0], -v[2], v[1]], dtype=float)


def hex_rgb(h):
    h = h.lstrip("#")
    return [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]


def srgb_to_linear(c):
    c = np.asarray(c, dtype=float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# Unit shapes (Roblox local space, size 1): vertices and triangles.
def unit_box():
    v = np.array([[x, y, z] for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)], dtype=float)
    # index = 4*ix + 2*iy + iz
    quads = [
        (0, 1, 3, 2),  # -x
        (4, 6, 7, 5),  # +x
        (0, 4, 5, 1),  # -y
        (2, 3, 7, 6),  # +y
        (0, 2, 6, 4),  # -z
        (1, 5, 7, 3),  # +z
    ]
    return v, quads


def unit_wedge():
    # WedgePart: the slope falls from the top of the +Z face to the bottom of the -Z face
    v = np.array(
        [
            [-0.5, -0.5, -0.5],
            [0.5, -0.5, -0.5],
            [0.5, -0.5, 0.5],
            [-0.5, -0.5, 0.5],
            [-0.5, 0.5, 0.5],
            [0.5, 0.5, 0.5],
        ],
        dtype=float,
    )
    faces = [(0, 1, 2, 3), (3, 2, 5, 4), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)]
    return v, faces


def unit_corner():
    # CornerWedgePart: square base, apex over the (+x, -z) corner (approximation)
    v = np.array(
        [[-0.5, -0.5, -0.5], [0.5, -0.5, -0.5], [0.5, -0.5, 0.5], [-0.5, -0.5, 0.5], [0.5, 0.5, -0.5]], dtype=float
    )
    faces = [(0, 1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)]
    return v, faces


def unit_cyl(n=18):
    # axis along local X, radius 0.5 in Y and Z
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ring = np.stack([np.cos(ang) * 0.5, np.sin(ang) * 0.5], axis=1)
    v = [[-0.5, y, z] for y, z in ring] + [[0.5, y, z] for y, z in ring]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return np.array(v, dtype=float), faces


def unit_ball(nu=14, nv=8):
    v = []
    for j in range(nv + 1):
        th = math.pi * j / nv
        for i in range(nu):
            ph = 2 * math.pi * i / nu
            v.append([0.5 * math.sin(th) * math.cos(ph), 0.5 * math.cos(th), 0.5 * math.sin(th) * math.sin(ph)])
    faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * nu + i
            b = j * nu + (i + 1) % nu
            faces.append((a, b, b + nu, a + nu))
    return np.array(v, dtype=float), faces


SHAPES = {"box": unit_box(), "wedge": unit_wedge(), "corner": unit_corner(), "cyl": unit_cyl(), "ball": unit_ball()}

# Material kinds: base roughness / emission per Roblox material
EMISSIVE = {"Neon"}
GLASSY = {"Glass", "Ice"}
METALLIC = {"CorrodedMetal", "Metal", "DiamondPlate"}

TERRAIN = {
    "LeafyGrass": "#4F7040",
    "Grass": "#557A45",
    "Mud": "#5F5242",
    "Ground": "#6A5E4A",
    "Limestone": "#A39C8C",
    "Pavement": "#7E7B76",
    "Cobblestone": "#7E7B76",
    "Sand": "#A79E86",
    "Rock": "#5C6168",
    "Slate": "#4E545B",
    "Water": "#17585F",
}


class MeshAcc:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.cols = []
        self.n = 0

    def add(self, verts, faces, col):
        base = self.n
        self.verts.append(verts)
        self.n += len(verts)
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
            self.cols.append(col)

    def build(self, name, mat):
        if not self.faces:
            return None
        verts = np.concatenate(self.verts)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts.tolist(), [], self.faces)
        mesh.update()
        attr = mesh.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
        loop_cols = np.zeros((len(mesh.loops), 4), dtype=float)
        idx = 0
        for poly, c in zip(mesh.polygons, self.cols):
            for li in poly.loop_indices:
                loop_cols[li] = c
            idx += 1
        attr.data.foreach_set("color", loop_cols.ravel())
        obj = bpy.data.objects.new(name, mesh)
        obj.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def make_material(name, emission=0.0, roughness=0.85, metallic=0.0, transmission=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "col"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission > 0:
        nt.links.new(attr.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission
    if transmission > 0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    return mat


def load_scene(data, night_glow=True):
    mats = {
        "solid": make_material("solid"),
        "metal": make_material("metal", roughness=0.5, metallic=0.6),
        "glass": make_material("glass", roughness=0.15),
        "neon": make_material("neon", emission=6.0 if night_glow else 2.0),
        "lamp": make_material("lamp", emission=4.0 if night_glow else 0.0),
    }
    acc = {k: MeshAcc() for k in mats}
    for p in data["pieces"]:
        if p.get("t") and p["t"] >= 0.95:
            continue
        shape = SHAPES.get(p["s"], SHAPES["box"])
        v0, faces = shape
        size = np.array(p["size"], dtype=float)
        if p["s"] == "cyl":
            r = min(size[1], size[2])
            size = np.array([size[0], r, r])
        elif p["s"] == "ball":
            r = min(size)
            size = np.array([r, r, r])
        R = np.array(p["r"], dtype=float).reshape(3, 3)
        local = v0 * size
        world = local @ R.T + np.array(p["p"], dtype=float)
        verts = world @ P.T
        col = list(srgb_to_linear(hex_rgb(p["c"]))) + [1.0]
        m = p["m"]
        tag = p.get("tag")
        if tag == "lamp" and m == "Neon":
            kind = "lamp"
        elif m in EMISSIVE:
            kind = "neon"
        elif m in GLASSY:
            kind = "glass"
            if tag == "window" and night_glow and hash(tuple(p["p"])) % 10 < 6:
                kind = "neon"
                col = list(srgb_to_linear(hex_rgb("#FFB35C"))) + [1.0]
        elif m in METALLIC:
            kind = "metal"
        else:
            kind = "solid"
        acc[kind].add(verts, faces, col)
    for k, a in acc.items():
        a.build("pieces_" + k, mats[k])

    # lights of the arena (and the fires of the city near it)
    for i, l in enumerate(data.get("lights", [])):
        ld = bpy.data.lights.new(f"l{i}", "POINT")
        ld.color = tuple(srgb_to_linear(hex_rgb(l["color"])))
        # Roblox range ~ falloff distance: energy grows with the square of the range
        ld.energy = 1.2 * l["brightness"] * l["range"] ** 2
        ld.shadow_soft_size = 1.0
        ob = bpy.data.objects.new(f"l{i}", ld)
        ob.location = rb(l["p"])
        bpy.context.scene.collection.objects.link(ob)

    # the ground
    g = data.get("ground")
    if g:
        h = np.array(g["h"], dtype=float)
        mats_grid = g.get("m")
        nz, nx = h.shape
        verts = []
        for j in range(nz):
            for i in range(nx):
                x = g["x0"] + i * g["step"]
                z = g["z0"] + j * g["step"]
                verts.append(rb([x, h[j, i], z]))
        acc_g = MeshAcc()
        faces = []
        cols = []
        for j in range(nz - 1):
            for i in range(nx - 1):
                a = j * nx + i
                faces.append((a, a + nx, a + nx + 1, a + 1))
                name = mats_grid[j][i] if mats_grid else "Grass"
                cols.append(list(srgb_to_linear(hex_rgb(TERRAIN.get(name, "#557A45")))) + [1.0])
        acc_g.verts = [np.array(verts)]
        acc_g.n = len(verts)
        acc_g.faces = faces
        acc_g.cols = cols
        acc_g.build("ground", mats["solid"])
        cx, cz = g["x0"] + (nx - 1) * g["step"] / 2, g["z0"] + (nz - 1) * g["step"] / 2
        span = (nx - 1) * g["step"]
        far_plane(cx, cz, span, float(h.min()) - 0.5, mats["solid"])
    else:
        a = data["arena"]
        far_plane(a["x"], a["z"], 0, -0.05, mats["solid"])
    mountains(data, mats["solid"])


def far_plane(cx, cz, hole, y, mat):
    acc = MeshAcc()
    s = 3000
    v = np.array([rb([cx - s, y, cz - s]), rb([cx + s, y, cz - s]), rb([cx + s, y, cz + s]), rb([cx - s, y, cz + s])])
    acc.add(v, [(0, 3, 2, 1)], list(srgb_to_linear(hex_rgb("#46603A"))) + [1.0])
    acc.build("farground", mat)


def mountains(data, mat):
    # a ring of snowy peaks on the horizon (STYL.md: 300-600 studs, snow from ~235), for the silhouette only
    a = data["arena"]
    acc = MeshAcc()
    rng = np.random.default_rng(7)
    rock = list(srgb_to_linear(hex_rgb("#4E545B"))) + [1.0]
    snow = list(srgb_to_linear(hex_rgb("#DCE5F0"))) + [1.0]
    for k in range(22):
        ang = 2 * math.pi * k / 22 + rng.uniform(-0.08, 0.08)
        dist = rng.uniform(1100, 1500)
        hgt = rng.uniform(300, 560)
        rad = hgt * rng.uniform(1.0, 1.4)
        cx, cz = a["x"] + math.cos(ang) * dist, a["z"] + math.sin(ang) * dist
        n = 9
        ring = [rb([cx + math.cos(2 * math.pi * i / n) * rad, -10, cz + math.sin(2 * math.pi * i / n) * rad]) for i in range(n)]
        top = rb([cx + rng.uniform(-40, 40), hgt, cz + rng.uniform(-40, 40)])
        # rock body up to the snow line, snow cap above
        f = (hgt - 235) / (hgt + 10) if hgt > 235 else 0.0
        mid = [r + (top - r) * (1 - f) for r in ring]
        verts = np.array(ring + mid + [top])
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        acc.add(verts, faces, rock)
        verts2 = np.array(mid + [top])
        faces2 = [(i, (i + 1) % n, n) for i in range(n)]
        acc.add(verts2, faces2, snow)
    acc.build("mountains", mat)


def setup_world(scene, samples, night):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    # vertical gradient: warm low sky to navy zenith (style C dusk)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tex.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.5
    cr.elements[0].color = (*srgb_to_linear(hex_rgb("#7C7F98" if not night else "#2E3450")), 1)
    cr.elements[1].position = 0.62
    cr.elements[1].color = (*srgb_to_linear(hex_rgb("#26324F" if not night else "#0E1424")), 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.4 if not night else 0.45
    # low warm sun (ColorShift_Top 255,170,120) from the west-south-west
    sun = bpy.data.lights.new("sun", "SUN")
    sun.color = tuple(srgb_to_linear(hex_rgb("#FFAA78")))
    sun.energy = 2.6 if not night else 0.25
    sun.angle = math.radians(2)
    sob = bpy.data.objects.new("sun", sun)
    sob.rotation_euler = (math.radians(78), 0, math.radians(-110))
    scene.collection.objects.link(sob)
    # haze (Atmosphere density 0.3): a thin volume would cost too much; a mist pass is enough here
    return world


def camera(scene, eye, look, lens=24):
    cam = bpy.data.cameras.new("cam")
    cam.lens = lens
    cam.clip_end = 6000
    ob = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(ob)
    e, l = rb(eye), rb(look)
    ob.location = e
    d = l - e
    from mathutils import Vector

    ob.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler()
    scene.camera = ob
    return ob


def ground_at(data, x, z):
    g = data.get("ground")
    if not g:
        return 0.0
    h = g["h"]
    i = int(round((x - g["x0"]) / g["step"]))
    j = int(round((z - g["z0"]) / g["step"]))
    j = max(0, min(len(h) - 1, j))
    i = max(0, min(len(h[0]) - 1, i))
    return h[j][i]


def views(data):
    a = data["arena"]
    ax, az, ay = a["x"], a["z"], a.get("y0", 0.0)
    out = {}

    def street(x, z, eye):
        return (x, ground_at(data, x, z) + eye, z)

    # from the south-west corner of the market square (Data/Town city.squares rynek) towards the arena
    out["rynek"] = (street(-48, 40, 7), (ax, ay + 34, az), 30)
    for gt in data.get("gates") or []:
        if gt["id"] == "east":
            gx, gz = gt["arrive"]
            out["brama"] = (street(gx - 6, gz - 4, 7), (ax, ay + 30, az), 30)
        if gt["id"] == "north":
            gx, gz = gt["arrive"]
            out["bramaN"] = (street(gx, gz + 6, 7), (ax, ay + 30, az), 30)
    out["gora"] = ((ax + 105, ay + 120, az + 150), (ax, ay + 6, az), 28)
    out["piasek"] = ((ax - 27, ay + 5.5, az + 6), (ax + 30, ay + 17, az - 24), 18)
    out["pit"] = ((ax + 30, ay + 14, az + 47), (ax - 10, ay + 14, az - 30), 20)
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("json")
    ap.add_argument("prefix")
    ap.add_argument("--views", default="rynek,gora,piasek")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--eye", default=None, help="custom view: x,y_over_ground,z,lookx,looky_over_floor,lookz,lens")
    args = ap.parse_args(argv)
    data = json.load(open(args.json))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_world(scene, args.samples, args.night)
    load_scene(data, night_glow=True)
    scene.render.resolution_percentage = args.scale
    all_views = views(data)
    if args.eye:
        v = [float(t) for t in args.eye.split(",")]
        a = data["arena"]
        all_views["eye"] = (
            (v[0], ground_at(data, v[0], v[2]) + v[1], v[2]),
            (v[3], a.get("y0", 0.0) + v[4], v[5]),
            v[6],
        )
    for name in args.views.split(","):
        eye, look, lens = all_views[name]
        camera(scene, eye, look, lens)
        scene.render.filepath = f"{args.prefix}{name}.png"
        bpy.ops.render.render(write_still=True)
        print("wrote", scene.render.filepath, flush=True)


if __name__ == "__main__":
    main()
