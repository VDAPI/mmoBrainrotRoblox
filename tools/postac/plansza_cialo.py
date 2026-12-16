"""One fair comparison sheet of the body silhouettes (postac.cialo plansza, v2): the block R15 body the game uses now
against body B v3 (tools/postac/cialo_b.py, "smukłe stylizowane"); C left the card (its boots and light torso
triangle went into B v3).

Owner 2026-12-15: the block body is "za bardzo kwadratowa, boxy"; a bit slimmer, not a human. Every body gets:
- the same colours: skin, the trial outfit (short shirt #35505E, knee trousers #5E5848, brown boots; the block body:
  its parts coloured like the template's shirt / trousers / shoes areas; B: its own shirt / trouser shells),
- its soles on the same ground (z 0): in the game the Humanoid's hip height puts the feet on the floor,
- the same camera, scale and light for each row, and dashed height lines (sole, the block's shoulder line and head
  top) across the row.

Rows: 1 no outfit (skin and boots), front 3/4; 2 no outfit, side; 3 trial outfit, front 3/4; 4 front 3/4 with a knee
cloak (navy #1E2A44, brass trim), one steel pauldron on the left shoulder and a leather belt with a brass buckle (each
fitted from outside to the body); 5 walk, front 3/4; 6 from the player's camera (perspective, ~35 studs away, ~35
degrees from above, the figure ~100 px tall on grey cobbles, from behind 3/4 like the game's follow camera).
Light: a cool key and a warm side light (direction C, docs/zespol/styl/WZORZEC.md), grey-blue background.

    /tmp/bpyenv/bin/python -I tools/postac/plansza_cialo.py --templates DIR --out art/zespol/postac/cialo
        [--samples 28] [--copy DIR/]   -> OUT/v2_plansza.png, measurements on stdout

Blender axes like lclib: +Z up, the figure faces -Y, its left is +X; 1 unit = 1 stud.
"""

import argparse
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "layered"))

import bpy  # noqa: E402,I001 (first: bpy as a module brings bmesh and mathutils)
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import lclib as L  # noqa: E402
import cialo_b  # noqa: E402

SKIN, SHIRT, PANTS, SHOE, SOLE = "#D9B596", "#35505E", "#5E5848", "#3E2A1E", "#211A15"
CLOAK, BRASS, STEEL, BELT = "#1E2A44", "#B08D57", "#9AA3AD", "#4A3020"

RES = (600, 660)  # one tile
SCALE = 6.2  # orthographic scale (vertical, studs) of every tile
CENTRE_Z = 2.62  # the camera's centre height (soles at 0)

# rows: (title, pose, yaw (lclib convention: 0 front, -90 the figure's right side, 180 back), camera tilt, look)
# look: "naked" skin and boots, "trial" the trial outfit, "kit" trial + cloak, pauldron and belt, "game" the trial
# outfit from the player's camera
ROWS = [
    ("Bez stroju (skóra i buty), przód 3/4", "rest", -38.0, 0.0, "naked"),
    ("Bez stroju, bok", "rest", -90.0, 0.0, "naked"),
    ("Strój próbny (koszulka, spodnie, buty), przód 3/4", "rest", -38.0, 0.0, "trial"),
    ("Płaszcz do kolan, naramiennik na lewym barku i pas, przód 3/4", "rest", -30.0, 0.0, "kit"),
    ("Chód, przód 3/4", "walk", -38.0, 0.0, "trial"),
    ("Z kamery gracza: 35 studów, z góry 35°, szary bruk", "rest", 150.0, 0.0, "game"),
]
COLUMNS = [("klocek", "Teraz (klocek)"), ("B", "Nowe: smukłe stylizowane")]
GAME_DIST, GAME_PITCH, GAME_FOV = 35.0, 35.0, 52.0  # the figure ~100 px tall in a 660 px tile


# ---------------------------------------------------------------------------------------------------------------
# scene


def material(name, hexc, rough=0.85, metal=0.0):
    """A plain two-sided Principled material (lclib.preview_material hides back faces, which would turn any part
    whose faces point inward into a hole; this sheet compares shapes, so every face is drawn)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*L.hex_rgb(hexc), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def materials():
    return {
        "skin": material("skin", SKIN, 0.6),
        "shirt": material("shirt", SHIRT),
        "pants": material("pants", PANTS),
        "shoe": material("shoe", SHOE, 0.55),
        "sole": material("sole", SOLE, 0.55),
        "cloak": material("cloak", CLOAK),
        "brass": material("brass", BRASS, 0.35, 0.85),
        "steel": material("steel", STEEL, 0.3, 0.85),
        "belt": material("belt", BELT, 0.6),
    }


def setup_scene(samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2  # the machine is shared
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*L.hex_rgb("#8E9BB0"), 1)  # grey-blue, cool ambient
    bg.inputs["Strength"].default_value = 0.85
    sc.world = world
    key = L.link(bpy.data.objects.new("Key", bpy.data.lights.new("Key", "SUN")))
    key.data.energy = 2.6
    key.data.color = (0.86, 0.91, 1.0)  # cool
    key.data.angle = math.radians(6)
    warm = L.link(bpy.data.objects.new("Warm", bpy.data.lights.new("Warm", "SUN")))
    warm.data.energy = 3.0
    warm.data.color = (1.0, 0.63, 0.42)  # ColorShift_Top 255,170,120 of direction C
    warm.data.angle = math.radians(4)
    cam = L.link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = SCALE
    sc.camera = cam
    for ob in bpy.data.objects:  # Cycles: no jagged shadow terminator on the low-poly smooth surfaces
        if ob.type == "MESH":
            ob.shadow_terminator_geometry_offset = 0.25
            ob.shadow_terminator_normal_offset = 0.1
    return cam, key, warm


def aim(ob, direction):
    """A sun shining along `direction`."""
    ob.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()


def shoot(cam, key, warm, yaw_deg, tilt, path):
    """Renders from yaw/tilt; the lights turn with the camera (key from the camera's upper left, warm from the
    figure's other side a little behind), so every row is lit the same way. Returns (image, camera)."""
    from PIL import Image

    sc = bpy.context.scene
    yaw = math.radians(yaw_deg)
    d = Vector((math.sin(yaw), -math.cos(yaw), tilt)).normalized()
    cam.location = Vector((0, 0, CENTRE_Z)) + d * 14
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    ky = yaw + math.radians(-40)
    aim(key, -Vector((math.sin(ky), -math.cos(ky), 1.1)))
    wy = yaw + math.radians(115)
    aim(warm, -Vector((math.sin(wy), -math.cos(wy), 0.35)))
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = Image.open(path).convert("RGB")
    os.remove(path)
    return im


def to_pixel(cam, p):
    sc = bpy.context.scene
    co = world_to_camera_view(sc, cam, Vector(p))
    return co.x * RES[0], (1 - co.y) * RES[1]


# ---------------------------------------------------------------------------------------------------------------
# bodies (each in an empty scene, soles moved to z 0, the trial outfit on)


def world_points(obs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in obs:
        e = ob.evaluated_get(dg)
        me = e.to_mesh()
        pts.extend(e.matrix_world @ v.co for v in me.vertices)
        e.to_mesh_clear()
    return pts


def ground(body):
    """Moves the armature (the parts and shells are its children) so the lowest sole is at z 0."""
    bpy.context.view_layer.update()
    sole = min(p.z for p in world_points(body.geo.values()))
    body.arm.location.z -= sole
    bpy.context.view_layer.update()
    return -sole


def block_body(templates, mats):
    body = L.load_body(templates)
    L.remove([body.cage])
    trial = {"UpperTorso": "shirt", "LeftUpperArm": "shirt", "RightUpperArm": "shirt", "LowerTorso": "pants",
             "LeftUpperLeg": "pants", "RightUpperLeg": "pants", "LeftFoot": "shoe", "RightFoot": "shoe"}

    def paint(look):
        for part, ob in body.geo.items():
            kind = trial.get(part, "skin")
            if look == "naked" and kind != "shoe":
                kind = "skin"
            ob.data.materials.clear()
            ob.data.materials.append(mats[kind])

    return body, paint


def b_body(templates, mats):
    body = cialo_b.build(templates)
    trial = {"B_Skin": "skin", "B_Shirt": "shirt", "B_Trousers": "pants", "B_Shoe": "shoe", "B_Sole": "sole"}
    slots = {ob: [m.name for m in ob.data.materials] for ob in body.geo.values()}

    def paint(look):
        for ob, names in slots.items():
            for i, name in enumerate(names):
                kind = trial.get(name, "skin")
                if look == "naked" and kind in ("shirt", "pants"):
                    kind = "skin"
                ob.data.materials[i] = mats[kind]

    return body, paint


BUILD = {"klocek": block_body, "B": b_body}


def triangles(body, with_head=True):
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for k, ob in body.geo.items():
        if k == "Head" and not with_head:
            continue
        e = ob.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        n += len(me.loop_triangles)
        e.to_mesh_clear()
    return n


def measure(body):
    pts = world_points(body.geo.values())
    torso = world_points([body.geo["UpperTorso"]])
    half = max(abs(p.x) for p in torso)
    sh = [p for p in world_points([body.geo["UpperTorso"], body.geo["LeftUpperArm"], body.geo["RightUpperArm"]])
          if abs(p.x) > 0.55 * half]
    return {
        "height": max(p.z for p in pts) - min(p.z for p in pts),
        "top": max(p.z for p in pts),
        "shoulder_z": max(p.z for p in sh),
        "shoulders": 2 * half,
        "width": max(p.x for p in pts) - min(p.x for p in pts),
        "depth": max(p.y for p in pts) - min(p.y for p in pts),
        "tris": triangles(body),
        "tris_body": triangles(body, with_head=False),
    }


# ---------------------------------------------------------------------------------------------------------------
# the "pod strojem" kit: a knee cloak and a steel pauldron, both fitted from outside to whatever body is there


class Grid:
    def __init__(self):
        self.co, self.faces, self.mat = [], [], []

    def object(self, name, mats, thick, mat_list):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(c) for c in self.co], [], self.faces)
        me.update()
        for m in mat_list:
            me.materials.append(mats[m])
        for poly, slot in zip(me.polygons, self.mat):
            poly.material_index = slot
            poly.use_smooth = True
        ob = L.link(bpy.data.objects.new(name, me))
        so = ob.modifiers.new("Solidify", "SOLIDIFY")
        so.thickness = thick
        so.offset = 1.0
        so.use_rim = True
        ob.shadow_terminator_geometry_offset = 0.25
        return ob


def body_bvh(obs):
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for ob in obs:
        e = ob.evaluated_get(dg)
        me = e.to_mesh()
        base = len(verts)
        co = [e.matrix_world @ v.co for v in me.vertices]
        # signed volume: a part whose faces point inward goes in flipped, so the normals used by push_out point out
        vol = 0.0
        for p in me.polygons:
            vs = [co[i] for i in p.vertices]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1]))
        flip = vol < 0
        verts.extend(co)
        polys.extend([base + i for i in (reversed(p.vertices) if flip else p.vertices)] for p in me.polygons)
        e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def push_out(co, bvh, gap, rounds=3, max_move=0.35):
    """Every point that is inside the body or nearer than `gap` to it goes out along the nearest surface's normal."""
    for _ in range(rounds):
        moved = 0
        for i, p in enumerate(co):
            loc, nrm, _idx, dist = bvh.find_nearest(p, 2.0)
            if loc is None:
                continue
            if (p - loc).dot(nrm) < gap:
                q = loc + nrm * gap
                if (q - p).length > max_move:  # a stray nearest face (an edge, a hem): leave the point
                    continue
                co[i] = q
                moved += 1
        if not moved:
            break


def smooth_grid(co, rows, cols, keep_rows=(), times=2):
    for _ in range(times):
        new = list(co)
        for r in range(rows):
            if r in keep_rows:
                continue
            for c in range(1, cols - 1):
                i = r * cols + c
                new[i] = co[i] * 0.5 + (co[i - 1] + co[i + 1]) * 0.25
        co[:] = new


def cloak(body, extra, mats, m):
    """A knee cloak hanging from the shoulders: superellipse half-rings round the back, each as wide and deep as
    everything above it (so it falls straight past the arms), a little flare below the hips, brass trim on the hem,
    the collar and both front edges."""
    obs = [o for k, o in body.geo.items() if k != "Head"] + extra
    pts = world_points(obs)
    bvh = body_bvh(obs)
    knee = body.arm.matrix_world @ body.arm.data.bones["LeftLowerLeg"].head_local
    hip = body.arm.matrix_world @ body.arm.data.bones["LeftUpperLeg"].head_local
    top = m["shoulder_z"] + 0.05
    hem = knee.z - 0.12
    n_exp = 2.6
    yc = -0.12
    levels = [top + 0.10, top]
    z = top - 0.12
    while z > hem + 0.10:
        levels.append(z)
        z -= 0.14
    levels += [hem + 0.09, hem]
    sizes = []
    W = D = 0.0
    for k, z in enumerate(levels):
        if k == 0:
            sizes.append(None)
            continue
        band = [p for p in pts if p.z >= z - 0.06 and p.y > yc - 0.25]
        if band:
            W = max(W, max(abs(p.x) for p in band) + 0.07)
            D = max(D, max(p.y for p in band) - yc + 0.08)
            # all of the band inside the superellipse (with a margin)
            s = max(((abs(p.x) / W) ** n_exp + (max(p.y - yc, 0.0) / D) ** n_exp) ** (1 / n_exp) for p in band)
            if s > 0.97:
                W *= s / 0.97
                D *= s / 0.97
        flare = 1.0 + 0.16 * max(0.0, (hip.z + 0.2 - z) / (hip.z + 0.2 - hem))
        sizes.append((W * flare, D * (1.0 + 0.5 * (flare - 1.0))))
    sizes[0] = (sizes[1][0] * 0.80, sizes[1][1] * 0.82)  # the collar, in over the shoulders
    t0, t1 = -0.22, math.pi + 0.22
    edge = 0.075 / max(sizes[-1][0], 0.5)
    ts = [t0, t0 + edge] + [t0 + edge + (t1 - t0 - 2 * edge) * i / 37 for i in range(1, 37)] + [t1 - edge, t1]
    g = Grid()
    for z, (w, d) in zip(levels, sizes):
        for t in ts:
            c, s = math.cos(t), math.sin(t)
            x = w * math.copysign(abs(c) ** (2 / n_exp), c)
            y = yc + d * math.copysign(abs(s) ** (2 / n_exp), s)
            g.co.append(Vector((x, y, z)))
    rows, cols = len(levels), len(ts)
    push_out(g.co, bvh, 0.05)
    smooth_grid(g.co, rows, cols, keep_rows=(0,))
    push_out(g.co, bvh, 0.05)
    for r in range(rows - 1):
        for c in range(cols - 1):
            i = r * cols + c
            g.faces.append((i, i + cols, i + cols + 1, i + 1))  # normals out (away from the body)
            trim = r == 0 or r == rows - 2 or c == 0 or c == cols - 2
            g.mat.append(1 if trim else 0)
    return g.object("Cloak", mats, 0.045, ["cloak", "brass"])


def pauldron(body, extra, mats, over=()):
    """One steel shape (a domed cap with a rolled brass rim and two lames below it on the outer side), placed on the
    left upper arm's top and scaled to it, then pushed off the body where it would cut it."""
    arm_pts = world_points([body.geo["LeftUpperArm"]])
    ztop = max(p.z for p in arm_pts)
    topp = [p for p in arm_pts if p.z > ztop - 0.45]
    xs, ys = [p.x for p in topp], [p.y for p in topp]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    hx, hy = (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
    torso_top = max(p.z for p in world_points([body.geo["UpperTorso"]]) if p.x > 0.5 * cx)
    r = max(hx, hy) * 1.6 + 0.06
    centre = Vector((cx + 0.04 * r, cy, max(ztop, torso_top) - 0.30 * r))
    rx, ry, rz = 1.0, 0.92, 0.70  # the unit dome's radii
    g = Grid()
    nseg = 28
    rings = []  # (polar angle, radius scale, z drop) from the top down; the last two make the rolled rim
    for k in range(9):
        rings.append((math.radians(4 + 88 * k / 8), 1.0, 0.0))
    rings += [(math.radians(96), 1.06, 0.02), (math.radians(96), 1.10, 0.0)]
    for phi, sc, dz in rings:
        for j in range(nseg):
            a = 2 * math.pi * j / nseg
            g.co.append(Vector((rx * sc * math.sin(phi) * math.cos(a), ry * sc * math.sin(phi) * math.sin(a),
                                rz * math.cos(phi) - dz)))
    nr = len(rings)
    for k in range(nr - 1):
        for j in range(nseg):
            i0, i1 = k * nseg + j, k * nseg + (j + 1) % nseg
            g.faces.append((i0, i1, i1 + nseg, i0 + nseg))
            g.mat.append(1 if k >= nr - 3 else 0)
    cap = len(g.co)
    g.co.append(Vector((0, 0, rz)))
    for j in range(nseg):
        g.faces.append((cap, (j + 1) % nseg, j))
        g.mat.append(0)
    # two lames hanging over the outer side of the arm (an arc of a short cone each, overlapping like shingles)
    for li, (zt, zb, rad) in enumerate(((-0.10, -0.42, 1.04), (-0.36, -0.68, 0.98))):
        base = len(g.co)
        arc = [math.radians(-75 + 150 * j / 12) for j in range(13)]
        for z, rr in ((zt, rad), (zb, rad * 1.06)):
            for a in arc:
                g.co.append(Vector((rr * math.cos(a) * rx, rr * math.sin(a) * ry, z)))
        n = len(arc)
        for j in range(n - 1):
            g.faces.append((base + j, base + j + 1, base + n + j + 1, base + n + j))
            g.mat.append(0)
    tf = Matrix.Translation(centre) @ Matrix.Scale(r, 4)
    g.co = [tf @ p for p in g.co]
    obs = [o for k, o in body.geo.items() if k != "Head"] + extra + list(over)
    push_out(g.co, body_bvh(obs), 0.04)
    return g.object("Pauldron", mats, 0.05, ["steel", "brass"])


def belt(body, extra, mats):
    """A leather belt round the waist (on the shirt's hem line), fitted from outside like the cloak: superellipse
    rings as wide and deep as the body at that height, pushed off the body; a brass buckle plate in front."""
    obs = [o for k, o in body.geo.items() if k != "Head"] + extra
    pts = world_points(obs)
    bvh = body_bvh(obs)
    waist = body.arm.matrix_world @ body.arm.data.bones["UpperTorso"].head_local
    zc = waist.z - 0.04
    levels = [zc + 0.10, zc + 0.03, zc - 0.03, zc - 0.10]
    n_exp, nseg = 3.0, 40
    band = [p for p in pts if abs(p.z - zc) < 0.14 and abs(p.x) < 0.9]
    yc = (max(p.y for p in band) + min(p.y for p in band)) / 2
    W = max(abs(p.x) for p in band) + 0.03
    D = max(abs(p.y - yc) for p in band) + 0.03
    g = Grid()
    for z in levels:
        for j in range(nseg):
            t = 2 * math.pi * j / nseg
            c, si = math.cos(t), math.sin(t)
            g.co.append(Vector((W * math.copysign(abs(c) ** (2 / n_exp), c),
                                yc + D * math.copysign(abs(si) ** (2 / n_exp), si), z)))
    push_out(g.co, bvh, 0.03)
    for r in range(len(levels) - 1):
        for j in range(nseg):
            i0, i1 = r * nseg + j, r * nseg + (j + 1) % nseg
            g.faces.append((i0, i0 + nseg, i1 + nseg, i1))
            g.mat.append(0)
    ob = g.object("Belt", mats, 0.04, ["belt"])
    # the buckle: a brass frame plate on the front (the -y side), a little proud of the belt
    front = min(p.y for p in g.co) - 0.045
    bk = Grid()
    hw, hh = 0.13, 0.12
    for x, z in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
        bk.co.append(Vector((x, front, zc + z)))
    bk.faces.append((0, 1, 2, 3))
    bk.mat.append(0)
    buckle = bk.object("Buckle", mats, 0.035, ["brass"])
    return [ob, buckle]


def cobbles(mats):
    """A grey cobbled square for the player's-camera row (brick texture in object space, ~1.2 x 0.7 stud stones)."""
    mat = bpy.data.materials.new("cobbles")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (*L.hex_rgb("#7C7F84"), 1)
    br.inputs["Color2"].default_value = (*L.hex_rgb("#5F6267"), 1)
    br.inputs["Mortar"].default_value = (*L.hex_rgb("#3A3B3E"), 1)
    br.inputs["Scale"].default_value = 0.42
    br.inputs["Mortar Size"].default_value = 0.025
    br.inputs["Bias"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], bsdf.inputs["Base Color"])
    me = bpy.data.meshes.new("Ground")
    s = 400.0  # past the horizon of the 35-degree view
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = L.link(bpy.data.objects.new("Ground", me))
    ob.hide_render = True
    return ob


def shoot_game(cam, key, warm, path):
    """The player's camera: perspective, GAME_DIST studs from the figure's chest, GAME_PITCH degrees from above,
    from behind 3/4 (yaw of the row)."""
    from PIL import Image

    sc = bpy.context.scene
    yaw = math.radians(ROWS[-1][2])
    pitch = math.radians(GAME_PITCH)
    target = Vector((0, 0, 2.6))
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(GAME_FOV)
    cam.location = target + d * GAME_DIST
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    ky = yaw + math.radians(-40)
    aim(key, -Vector((math.sin(ky), -math.cos(ky), 1.1)))
    wy = yaw + math.radians(115)
    aim(warm, -Vector((math.sin(wy), -math.cos(wy), 0.35)))
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    cam.data.type = "ORTHO"
    im = Image.open(path).convert("RGB")
    os.remove(path)
    return im


# ---------------------------------------------------------------------------------------------------------------
# the sheet


def font(size, bold=False):
    from PIL import ImageFont

    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(os.path.join("/usr/share/fonts/truetype/dejavu", name), size)


def dashed(d, y, x0, x1, colour, dash=14, gap=9, width=2):
    x = x0
    while x < x1:
        d.line([(x, y), (min(x + dash, x1), y)], fill=colour, width=width)
        x += dash + gap


def compose(tiles, lines, meas, path):
    """tiles[row][col] images; lines[row][col] = [(y pixel, label)] or None; meas[col] = measurements."""
    from PIL import Image, ImageDraw

    w, h = RES
    ncol = len(COLUMNS)
    pad, head, band, foot = 14, 186, 44, 70
    W = ncol * w + (ncol + 1) * pad
    H = head + len(tiles) * (band + h) + foot
    out = Image.new("RGB", (W, H), (34, 38, 46))
    d = ImageDraw.Draw(out)
    d.text((pad, 14), "Ciało gracza: teraz i nowe", font=font(32, True), fill=(236, 238, 242))
    d.text((pad + 520, 24), "ta sama kamera, skala, światło i kolory", font=font(21), fill=(170, 178, 192))
    for c, (key, title) in enumerate(COLUMNS):
        x = pad + c * (w + pad)
        m = meas[key]
        colour = (250, 214, 140) if key == "B" else (236, 238, 242)
        d.text((x + 6, 64), title, font=font(28, True), fill=colour)
        d.text((x + 6, 106), "wzrost %.2f · barki %.2f · z rękami %.2f" % (m["height"], m["shoulders"], m["width"]),
               font=font(21), fill=(190, 198, 212))
        d.text((x + 6, 138), "trójkąty %d (bez głowy %d)" % (m["tris"], m["tris_body"]), font=font(21),
               fill=(190, 198, 212))
    y = head
    for r, row in enumerate(tiles):
        d.text((pad, y + 9), "%d. %s" % (r + 1, ROWS[r][0]), font=font(23, True), fill=(214, 220, 232))
        y += band
        for c, im in enumerate(row):
            x = pad + c * (w + pad)
            out.paste(im, (x, y))
            if lines[r][c]:
                for ly, label in lines[r][c]:
                    dashed(d, y + ly, x, x + w, (255, 255, 255))
                    d.text((x + w - 8, y + ly - 5), label, font=font(17), fill=(250, 250, 250), anchor="rb")
        y += h
    d.text((pad, H - foot + 8), "Linie przerywane: podeszwa, linia barków i czubek głowy klocka. Jednostka: stud.",
           font=font(19), fill=(170, 178, 192))
    d.text((pad, H - foot + 36), "Oba ciała stoją podeszwami na tej samej ziemi; głowa-klocek ta sama.",
           font=font(19), fill=(170, 178, 192))
    out.save(path)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=28)
    ap.add_argument("--copy", default="")
    a = ap.parse_args()
    templates = a.templates.rstrip("/") + "/"
    os.makedirs(a.out, exist_ok=True)
    ncol = len(COLUMNS)
    tiles = [[None] * ncol for _ in ROWS]
    lines = [[None] * ncol for _ in ROWS]
    meas = {}
    ref = None
    for c, (key, _title) in enumerate(COLUMNS):
        L.clear()
        mats = materials()
        body, paint = BUILD[key](templates, mats)
        paint("trial")
        lift = ground(body)
        m = meas[key] = measure(body)
        if ref is None:
            ref = m
        print("%s: height %.3f, shoulders (torso) %.3f, width with arms %.3f, depth %.3f, shoulder line %.3f, "
              "lifted %.3f, triangles %d (without the head %d)" % (
                  key, m["height"], m["shoulders"], m["width"], m["depth"], m["shoulder_z"], lift, m["tris"],
                  m["tris_body"]))
        L.set_pose(body, "rest")
        bl = belt(body, [], mats)
        cl = cloak(body, bl, mats, m)  # the cloak over the belt, the pauldron over the cloak
        kit = bl + [cl, pauldron(body, bl, mats, over=[cl])]
        for ob in kit:
            ob.shadow_terminator_normal_offset = 0.1
        gr = cobbles(mats)
        cam, kl, wl = setup_scene(a.samples)
        tmp = os.path.join(a.out, "_t.png")
        for r, (_t, pose, yaw, tilt, look) in enumerate(ROWS):
            paint("naked" if look == "naked" else "trial")
            for ob in kit:
                ob.hide_render = look != "kit"
            gr.hide_render = look != "game"
            L.set_pose(body, pose)
            if look == "game":
                tiles[r][c] = shoot_game(cam, kl, wl, tmp)
                continue
            tiles[r][c] = shoot(cam, kl, wl, yaw, tilt, tmp)
            lines[r][c] = [(to_pixel(cam, (0, 0, z))[1], lab) for z, lab in (
                (0.0, "podeszwa"), (ref["shoulder_z"], "bark klocka"), (ref["top"], "czubek klocka"))]
        L.set_pose(body, "rest")
    path = compose(tiles, lines, meas, os.path.join(a.out, "v2_plansza.png"))
    print("SHEET", path)
    if a.copy:
        os.makedirs(a.copy, exist_ok=True)
        shutil.copyfile(path, os.path.join(a.copy, "v2_plansza.png"))
        print("COPY", os.path.join(a.copy, "v2_plansza.png"))


if __name__ == "__main__":
    main()
