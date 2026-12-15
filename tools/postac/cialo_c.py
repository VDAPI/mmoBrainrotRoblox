"""Body variant C "Heroiczny" (docs/zespol/postac/KARTA.md, Ciało): a stylised R15 body for Vaelthorn instead of the
block body (owner 2026-12-15: "za bardzo kwadratowa, boxy"; not a human body, a bit slimmer).

A fantasy-game hero, not a realistic one: no muscles, no fingers (the hand is a rounded mitten with a thumb lobe), a
triangle silhouette (shoulders ~1.95, waist ~1.15, hips ~1.35, the chest a little forward), round limbs that taper
(upper arm 0.6 -> forearm 0.5, thigh 0.62 -> calf 0.48), legs ~10% longer against the torso than the block body's,
feet like boots with a toe. The head is the block head from Roblox's template, unchanged (the game's faces and hair
fit it), on a short round neck. Every joint is a ball: a limb's end is a half sphere round its joint and the next
part starts with a smaller sphere round the same point, so bending never opens a gap.

    /tmp/bpyenv/bin/python -I tools/postac/cialo_c.py --templates DIR --out DIR [--no-render]
        DIR (templates): Roblox's BlockyCharacter.fbx (not in the repo)
        -> OUT/cialo_c.glb (15 parts skinned rigidly to the R15 armature), OUT/v1_cialo_c.png (rest and walk, front,
           3/4, side, back), OUT/v1_porownanie.png (block body | variant C, front and side, same camera), the
           measurements on stdout

Blender axes as tools/layered/lclib.py: +Z up, the figure faces -Y, its left is +X; 1 unit = 1 stud.
"""

import argparse
import math
import os
import sys

import bpy  # noqa: I001 (first: bpy as a module brings bmesh and mathutils)
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layered"))
import lclib as L  # noqa: E402

SKIN = "#D9B596"
SHIRT = "#2F4652"
SHORTS = "#CFC7B6"

# ---------------------------------------------------------------------------------------------------------------
# proportions (left side; the right side is the mirror in x)

SOLE = -2.10  # the block body's sole is at -2.003: the legs are longer
HEAD_DZ = 0.014  # the template head moved up a hair (its bottom at 1.95): room for the neck

PIVOT = {
    "LowerTorso": Vector((0.0, 0.0, 0.0)),
    "UpperTorso": Vector((0.0, 0.0, 0.42)),  # waist
    "Head": Vector((0.0, 0.0, 1.86)),  # neck
    "LeftUpperArm": Vector((1.12, 0.0, 1.47)),  # shoulder
    "LeftLowerArm": Vector((1.20, 0.02, 0.94)),  # elbow
    "LeftHand": Vector((1.21, 0.0, 0.32)),  # wrist
    "LeftUpperLeg": Vector((0.36, 0.0, 0.0)),  # hip
    "LeftLowerLeg": Vector((0.36, -0.01, -0.98)),  # knee
    "LeftFoot": Vector((0.36, 0.0, -1.84)),  # ankle
}
for _k in list(PIVOT):
    if _k.startswith("Left"):
        _p = PIVOT[_k]
        PIVOT["Right" + _k[4:]] = Vector((-_p.x, _p.y, _p.z))
PIVOT["Root"] = Vector((0, 0, 0))
PIVOT["HumanoidRootNode"] = Vector((0, 0, 0))

N_LIMB = 12  # points round a limb ring
N_TORSO = 22  # points round a torso ring


# ---------------------------------------------------------------------------------------------------------------
# rings and closed lofts


def ring(cx, cy, z, hx, hy, n, exp=2.0, front=None):
    """Points round a superellipse at height z, counter-clockwise from above, from the back (+y). `front`: the half
    depth towards -y if it differs from the back's (an egg: a foot's toe, a forward chest)."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = -math.sin(t), math.cos(t)  # t = 0 at the back (+y), turning counter-clockwise
        x = math.copysign(abs(c) ** (2.0 / exp), c) * hx
        yy = math.copysign(abs(s) ** (2.0 / exp), s)
        y = yy * (hy if yy >= 0 or front is None else front)
        pts.append(Vector((cx + x, cy + y, z)))
    return pts


def dome(base, centre, h, m, up=True):
    """Rings closing `base` into a half ellipsoid round `centre` (height h, m rings), then the pole."""
    rings = []
    d = Vector((0, 0, h if up else -h))
    for k in range(1, m + 1):
        phi = math.radians(90.0 * k / (m + 1))
        rings.append([centre + (p - centre) * math.cos(phi) + d * math.sin(phi) for p in base])
    return rings, centre + d


class Mesh:
    def __init__(self):
        self.co = []
        self.faces = []
        self.flat = []

    def loft(self, rings, bottom=None, top=None, flat_bottom=False):
        """Quads between rings (bottom to top) and a fan to `bottom` / `top` (pole points, or None: centroid)."""
        n = len(rings[0])
        base = []
        for r in rings:
            base.append(len(self.co))
            self.co.extend(r)
        for j in range(len(rings) - 1):
            for i in range(n):
                a, b = base[j] + i, base[j] + (i + 1) % n
                self.faces.append((a, b, base[j + 1] + (i + 1) % n, base[j + 1] + i))
                self.flat.append(False)
        for which, pole, j in (("b", bottom, 0), ("t", top, len(rings) - 1)):
            p = pole if pole is not None else sum(rings[j], Vector()) / n
            pi = len(self.co)
            self.co.append(p)
            for i in range(n):
                a, b = base[j] + i, base[j] + (i + 1) % n
                self.faces.append((b, a, pi) if which == "b" else (a, b, pi))
                self.flat.append(which == "b" and flat_bottom)

    def limb(self, top_c, top_r, mid, bot_c, bot_r, n=N_LIMB, m_top=2, m_bot=2, top_h=None, bot_h=None):
        """A limb segment: a half sphere round its top joint, rings `mid` = [(z, cx, cy, hx, hy)], a half sphere round
        its bottom joint (bot_c None: no bottom sphere, a flat-ish fan)."""
        rings = []
        if bot_c is not None:
            eq = ring(bot_c.x, bot_c.y, bot_c.z, bot_r[0], bot_r[1], n)
            low, pole = dome(eq, bot_c, bot_h or min(bot_r), m_bot, up=False)
            rings.extend(reversed(low))
            rings.append(eq)
            bpole = pole
        else:
            bpole = None
        for z, cx, cy, hx, hy in mid:
            rings.append(ring(cx, cy, z, hx, hy, n))
        eq = ring(top_c.x, top_c.y, top_c.z, top_r[0], top_r[1], n)
        rings.append(eq)
        high, tpole = dome(eq, top_c, top_h or min(top_r), m_top, up=True)
        rings.extend(high)
        self.loft(rings, bpole, tpole)

    def ellipsoid(self, c, r, n=10, m=3):
        eq = ring(c.x, c.y, c.z, r[0], r[1], n)
        low, bp = dome(eq, c, r[2], m, up=False)
        high, tp = dome(eq, c, r[2], m, up=True)
        self.loft(list(reversed(low)) + [eq] + high, bp, tp)

    def to_object(self, name, mirror=False):
        co = [Vector((-v.x, v.y, v.z)) if mirror else v for v in self.co]
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in co], [], self.faces)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        flat = set()
        for p in me.polygons:  # the soles: faces facing straight down at the bottom
            if p.normal.z < -0.97 and p.center.z < SOLE + 0.01:
                flat.add(p.index)
        for p in me.polygons:
            p.use_smooth = p.index not in flat
        ob = L.link(bpy.data.objects.new(name, me))
        return ob


# ---------------------------------------------------------------------------------------------------------------
# the parts (left side for limbs)


def upper_torso():
    m = Mesh()
    n = N_TORSO
    # (z, hx, hy_back, hy_front, cy): waist 1.15, chest forward, shoulders 1.95, the trapezius sloping to the neck
    prof = [
        (0.36, 0.53, 0.30, 0.30, 0.0),
        (0.46, 0.585, 0.33, 0.33, 0.0),
        (0.72, 0.66, 0.35, 0.36, 0.0),
        (1.00, 0.79, 0.38, 0.43, 0.0),
        (1.26, 0.90, 0.40, 0.48, 0.0),
        (1.48, 0.965, 0.39, 0.45, 0.0),
        (1.63, 0.975, 0.34, 0.37, 0.0),
        (1.73, 0.88, 0.29, 0.30, 0.0),
        (1.81, 0.50, 0.235, 0.235, 0.0),
    ]
    rings = [ring(0, cy, z, hx, hb, n, 2.3 if z < 1.7 else 2.0, front=hf) for z, hx, hb, hf, cy in prof]
    # the neck, round, into the head (its bottom at 1.95)
    for z, r in ((1.87, 0.222), (2.0, 0.21)):
        rings.append(ring(0, 0.0, z, r, r * 0.95, n))
    m.loft(rings)
    return m


def lower_torso():
    m = Mesh()
    n = N_TORSO
    prof = [
        (-0.16, 0.42, 0.26),
        (-0.08, 0.60, 0.33),
        (0.04, 0.665, 0.37),
        (0.18, 0.675, 0.37),
        (0.47, 0.575, 0.325),
        (0.56, 0.52, 0.29),
    ]
    rings = [ring(0, 0, z, hx, hy, n, 2.4) for z, hx, hy in prof]
    m.loft(rings, Vector((0, 0.0, -0.21)), None)
    return m


def upper_arm():
    m = Mesh()
    S, E = PIVOT["LeftUpperArm"], PIVOT["LeftLowerArm"]
    mid = [(1.05, 1.185, 0.01, 0.275, 0.28), (1.25, 1.16, 0.0, 0.295, 0.30)]
    m.limb(S, (0.31, 0.30), mid, E, (0.262, 0.262), m_top=2, top_h=0.25)
    return m


def lower_arm():
    m = Mesh()
    E, W = PIVOT["LeftLowerArm"], PIVOT["LeftHand"]
    mid = [(0.50, 1.21, 0.0, 0.19, 0.195), (0.76, 1.205, 0.015, 0.245, 0.25)]
    m.limb(E, (0.25, 0.25), mid, W, (0.168, 0.172), m_top=2, m_bot=1)
    return m


def hand():
    m = Mesh()
    W = PIVOT["LeftHand"]
    n = N_LIMB
    # a mitten: flat across the palm (x), wide front to back (y), rounded tip
    prof = [(0.17, 1.215, -0.015, 0.13, 0.215), (0.02, 1.215, -0.025, 0.135, 0.23), (-0.10, 1.215, -0.025, 0.12, 0.2)]
    eqt = ring(W.x, W.y, W.z, 0.158, 0.165, n)
    rings = [ring(cx, cy, z, hx, hy, n) for z, cx, cy, hx, hy in prof]
    low, pole = dome(rings[-1], Vector((1.215, -0.025, -0.10)), 0.12, 2, up=False)
    rings = list(reversed(low)) + list(reversed(rings)) + [eqt]
    high, tp = dome(eqt, W, 0.155, 1, up=True)
    m.loft(rings + high, pole, tp)
    # the thumb lobe, in front and towards the body
    m.ellipsoid(Vector((1.145, -0.17, 0.10)), (0.075, 0.085, 0.13), n=8, m=1)
    return m


def upper_leg():
    m = Mesh()
    H, K = PIVOT["LeftUpperLeg"], PIVOT["LeftLowerLeg"]
    mid = [(-0.62, 0.36, -0.01, 0.275, 0.28), (-0.30, 0.365, 0.0, 0.305, 0.31)]
    m.limb(H, (0.31, 0.31), mid, K, (0.248, 0.248), m_top=1)
    return m


def lower_leg():
    m = Mesh()
    K, A = PIVOT["LeftLowerLeg"], PIVOT["LeftFoot"]
    mid = [(-1.55, 0.36, 0.0, 0.2, 0.2), (-1.22, 0.36, 0.015, 0.24, 0.245)]
    m.limb(K, (0.236, 0.236), mid, A, (0.18, 0.18), m_top=2, m_bot=1)
    return m


def foot():
    """A boot: flat sole, the toe forward (-y) and a little up, heel round, the ankle a ball."""
    m = Mesh()
    A = PIVOT["LeftFoot"]
    n = 14
    cx = A.x + 0.01
    # (z, hx, back, front, cy)
    prof = [
        (SOLE, 0.245, 0.245, 0.53, 0.0),
        (SOLE + 0.045, 0.265, 0.27, 0.62, 0.0),
        (SOLE + 0.12, 0.265, 0.275, 0.60, 0.0),
        (SOLE + 0.18, 0.24, 0.26, 0.45, 0.0),
        (SOLE + 0.22, 0.205, 0.225, 0.29, 0.0),
        (A.z, 0.18, 0.19, 0.2, 0.0),
    ]
    rings = [ring(cx, cy, z, hx, hb, n, 2.2, front=hf) for z, hx, hb, hf, cy in prof]
    eq = ring(A.x, A.y, A.z, 0.172, 0.172, n)
    rings[-1] = eq
    high, tp = dome(eq, A, 0.17, 1, up=True)
    m.loft(rings + high, Vector((cx, 0.08, SOLE)), tp, flat_bottom=True)
    return m


BUILDERS = {
    "UpperTorso": (upper_torso, False),
    "LowerTorso": (lower_torso, False),
    "LeftUpperArm": (upper_arm, False),
    "LeftLowerArm": (lower_arm, False),
    "LeftHand": (hand, False),
    "LeftUpperLeg": (upper_leg, False),
    "LeftLowerLeg": (lower_leg, False),
    "LeftFoot": (foot, False),
    "RightUpperArm": (upper_arm, True),
    "RightLowerArm": (lower_arm, True),
    "RightHand": (hand, True),
    "RightUpperLeg": (upper_leg, True),
    "RightLowerLeg": (lower_leg, True),
    "RightFoot": (foot, True),
}


# ---------------------------------------------------------------------------------------------------------------
# the body


class Body:
    """Like lclib.Body for what set_pose and the renders need: `arm` (the R15 armature), `geo` (part -> object)."""

    def __init__(self):
        self.arm = None
        self.geo = {}


def bone_table():
    up = Vector((0, 0, 1))
    z = Vector((0, -1, 0))
    tails = {"Root": 0.01, "HumanoidRootNode": 0.01, "LowerTorso": 0.42, "UpperTorso": 1.44, "Head": 0.5}
    out = {}
    for name, _ in L.BONES:
        h = PIVOT[name]
        out[name] = (h.copy(), h + up * tails.get(name, 0.5), z)
    return out


def finish(ob):
    wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=wn.name)


def build(templates, prefix="C_"):
    body = Body()
    body.arm = L.build_armature(bone_table(), name=prefix + "Armature")
    for part, (fn, mirror) in BUILDERS.items():
        ob = fn().to_object(prefix + part, mirror=mirror)
        finish(ob)
        L.skin_whole(ob, body.arm, part)
        body.geo[part] = ob
    # the head: the template's block head, unchanged
    new = L.import_fbx(os.path.join(templates, L.BLOCKY))
    src = next(o for o in new if o.name == "Head_Geo")
    me = L.baked_mesh(src, prefix + "Head")
    L.remove(new)
    me.transform(__import__("mathutils").Matrix.Translation((0, 0, HEAD_DZ)))
    ob = L.link(bpy.data.objects.new(prefix + "Head", me))
    L.skin_whole(ob, body.arm, "Head")
    body.geo["Head"] = ob
    bpy.context.view_layer.update()
    return body


def load_block(templates):
    """The block body (lclib's loader without the clothing cage), for the comparison."""
    body = Body()
    new = L.import_fbx(os.path.join(templates, L.BLOCKY))
    src = next(o for o in new if o.type == "ARMATURE")
    W = src.matrix_world
    bones = {}
    for b in src.data.bones:
        if b.name in L.BONE_NAMES:
            zz = (W.to_3x3() @ b.matrix_local.to_3x3()).col[2].normalized()
            bones[b.name] = (W @ b.head_local, W @ b.tail_local, zz)
    meshes = {o.name[:-4]: L.baked_mesh(o, "B_" + o.name) for o in new if o.type == "MESH" and o.name.endswith("_Geo")}
    L.remove(new)
    body.arm = L.build_armature(bones, name="B_Armature")
    for part, me in meshes.items():
        ob = L.link(bpy.data.objects.new("B_" + part, me))
        L.skin_whole(ob, body.arm, part)
        body.geo[part] = ob
    return body


# ---------------------------------------------------------------------------------------------------------------
# measuring


def evaluated_points(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    e = ob.evaluated_get(dg)
    me = e.to_mesh()
    pts = [e.matrix_world @ v.co for v in me.vertices]
    e.to_mesh_clear()
    return pts


def measure(body):
    allp = []
    for ob in body.geo.values():
        allp.extend(evaluated_points(ob))
    zs = [p.z for p in allp]
    xs = [p.x for p in allp]
    ut = evaluated_points(body.geo["UpperTorso"])
    shoulder = 2 * max(abs(p.x) for p in ut)
    tris = {k: sum(len(p.vertices) - 2 for p in ob.data.polygons) for k, ob in body.geo.items()}
    return {
        "height": max(zs) - min(zs),
        "top": max(zs),
        "sole": min(zs),
        "width": max(xs) - min(xs),
        "shoulders": shoulder,
        "tris_body": sum(v for k, v in tris.items() if k != "Head"),
        "tris_head": tris.get("Head", 0),
        "tris": tris,
    }


def width_at(body, part, z0, z1):
    pts = [p for p in evaluated_points(body.geo[part]) if z0 <= p.z <= z1]
    return 2 * max(abs(p.x) for p in pts) if pts else 0.0


# ---------------------------------------------------------------------------------------------------------------
# materials and renders


def dress(body, mats, sleeve_z, shorts_z, neck_z=1.83):
    """Skin everywhere, the base shirt on the UpperTorso (and short sleeves above `sleeve_z`), the shorts on the
    LowerTorso and the thighs above `shorts_z`."""
    skin, shirt, shorts = mats
    for part, ob in body.geo.items():
        me = ob.data
        me.materials.clear()
        for m in (skin, shirt, shorts):
            me.materials.append(m)
        for p in me.polygons:
            c = p.center
            k = 0
            if part == "UpperTorso":
                k = 1 if c.z < neck_z else 0
            elif part == "LowerTorso":
                k = 2
            elif part.endswith("UpperArm") and c.z > sleeve_z:
                k = 1
            elif part.endswith("UpperLeg") and c.z > shorts_z:
                k = 2
            p.material_index = k


def setup_scene(samples=24, res=(300, 440)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2  # the machine is shared
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
    sc.world = world
    sun = L.link(bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(52), 0, math.radians(-35))
    cam = L.link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.4
    sc.camera = cam
    mats = (
        L.preview_material("skin", L.hex_rgb(SKIN), "Plastic"),
        L.preview_material("shirt", L.hex_rgb(SHIRT)),
        L.preview_material("shorts", L.hex_rgb(SHORTS)),
    )
    return cam, mats


def shoot(cam, view, path, centre=Vector((0, 0, 0.55))):
    from PIL import Image

    sc = bpy.context.scene
    yaw = math.radians(L.VIEWS[view][0])
    d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
    cam.location = centre + d * 12
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = Image.open(path).convert("RGB")
    os.remove(path)
    return im


def show(body, on):
    for ob in body.geo.values():
        ob.hide_render = not on


def render_sheet(body, cam, path, poses=("rest", "walk"), views=("front", "three", "side", "back"), res=(300, 440)):
    from PIL import Image

    tiles = []
    for pose in poses:
        L.set_pose(body, pose)
        tiles.append([shoot(cam, v, path + f".{pose}.{v}.png") for v in views])
    L.set_pose(body, "rest")
    w, h = res
    sheet = Image.new("RGB", (w * len(views), h * len(poses)), (40, 40, 40))
    for j, row in enumerate(tiles):
        for i, im in enumerate(row):
            sheet.paste(im, (i * w, j * h))
    sheet.save(path)


def render_compare(block, body, cam, path, res=(300, 440)):
    """Block body | variant C, front then side, the same orthographic camera: the scale is the same in every tile."""
    from PIL import Image, ImageDraw

    tiles = []
    for view in ("front", "side"):
        for b, label in ((block, "BlockyCharacter"), (body, "wariant C")):
            show(block, b is block)
            show(body, b is body)
            im = shoot(cam, view, path + f".{label}.{view}.png")
            ImageDraw.Draw(im).text((8, 8), f"{label} - {'przod' if view == 'front' else 'bok'}", fill=(20, 20, 20))
            tiles.append(im)
    show(block, False)
    show(body, True)
    w, h = res
    sheet = Image.new("RGB", (w * len(tiles), h), (40, 40, 40))
    for i, im in enumerate(tiles):
        sheet.paste(im, (i * w, 0))
    # the sole and the top of the head of both, as lines across (the same camera: the same rows)
    sheet.save(path)


def export_glb(body, path, mats):
    skin = mats[0]
    for ob in body.geo.values():
        ob.data.materials.clear()
        ob.data.materials.append(skin)
    bpy.ops.object.select_all(action="DESELECT")
    body.arm.select_set(True)
    for ob in body.geo.values():
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_skins=True,
                              export_animations=False, export_apply=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--samples", type=int, default=24)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    L.clear()
    body = build(a.templates)
    cam, mats = setup_scene(a.samples)
    export_glb(body, os.path.join(a.out, "cialo_c.glb"), mats)
    m = measure(body)
    L.set_pose(body, "walk")
    mw = measure(body)
    L.set_pose(body, "rest")
    block = load_block(a.templates)
    mb = measure(block)
    print("MEASURE variant C: height %.3f (block %.3f, %+.1f%%), shoulders (torso) %.3f, width with arms %.3f "
          "(block %.3f), waist %.3f, hips %.3f, tris body %d + head %d (block body %d + head %d), walk height %.3f"
          % (m["height"], mb["height"], 100 * (m["height"] / mb["height"] - 1), m["shoulders"], m["width"],
             mb["width"], width_at(body, "UpperTorso", 0.44, 0.5), width_at(body, "LowerTorso", 0.0, 0.25),
             m["tris_body"], m["tris_head"], mb["tris_body"], mb["tris_head"], mw["height"]))
    print("MEASURE legs/torso: C %.3f block %.3f" % (
        (PIVOT["LeftUpperLeg"].z - SOLE) / (1.80 - PIVOT["LeftUpperLeg"].z), (0.035 + 2.003) / (1.997 - 0.035)))
    print("TRIS", m["tris"])
    if a.no_render:
        return
    dress(body, mats, 1.25, -0.55)
    dress(block, mats, 1.45, -0.55, 9.0)
    show(block, False)
    render_sheet(body, cam, os.path.join(a.out, "v1_cialo_c.png"))
    render_compare(block, body, cam, os.path.join(a.out, "v1_porownanie.png"))


if __name__ == "__main__":
    main()
