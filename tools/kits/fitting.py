"""Fitting room for the Blender outfit kits (owner 2026-12-08, "stroje się bugują"): the kit on the block R15 figure,
placed the way the game places it (Util/AvatarBuild.placeKit: every piece keeps its offset from where its part stood
and moves with its part), posed (standing, walking, running, a raised arm), with the hanging panels of
Data/ClassKits.SWAY swung and kept off the legs like Controllers/ClothController does (Logic/ClothSway.bound),
rendered with Cycles from the front, three-quarter, side and back.

    python tools/kits/fitting.py --glb art/kits_src/kit_cleric.glb --out DIR [--kit kit_cleric]
                                 [--outfit outfit_cleric_dawn] [--poses idle,walk,run,reach] [--res 360]
                                 [--only fur_wolf,...]  (only the pieces whose names start so: kit_parts' groups)
                                 [--close]  (cameras on the upper body)
                                 [--onesided]  (back faces transparent, as Roblox draws them: shows inverted faces)
        -> DIR/<kit>__<outfit>.png (one row per pose) and DIR/<kit>__report.txt (pieces sunk into the body or
           floating off their part, panels the legs pass through in each pose)

Needs bpy (pip install bpy==5.3.1, Python 3.13). Axes: Blender +X = Roblox +X, +Y = Roblox -Z (forward), +Z = up.
"""

import json
import math
import os
import re
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "src", "shared", "Data")

# The block R15 figure (Data/ClassKits.REST, Util/AvatarBuild BLOCK_PARTS), Roblox axes: centre and size.
REST = {
    "Head": ((0, 1.85, 0), (1.2, 1.2, 1.2)),
    "UpperTorso": ((0, 0.45, 0), (2, 1.6, 1)),
    "LowerTorso": ((0, -0.55, 0), (2, 0.4, 1)),
    "LeftUpperArm": ((-1.5, 0.66, 0), (1, 1.17, 1)),
    "RightUpperArm": ((1.5, 0.66, 0), (1, 1.17, 1)),
    "LeftLowerArm": ((-1.5, -0.45, 0), (1, 1.05, 1)),
    "RightLowerArm": ((1.5, -0.45, 0), (1, 1.05, 1)),
    "LeftHand": ((-1.5, -1.12, 0), (1, 0.3, 1)),
    "RightHand": ((1.5, -1.12, 0), (1, 0.3, 1)),
    "LeftUpperLeg": ((-0.5, -1.35, 0), (1, 1.2, 1)),
    "RightUpperLeg": ((0.5, -1.35, 0), (1, 1.2, 1)),
    "LeftLowerLeg": ((-0.5, -2.55, 0), (1, 1.2, 1)),
    "RightLowerLeg": ((0.5, -2.55, 0), (1, 1.2, 1)),
    "LeftFoot": ((-0.5, -3.3, 0), (1, 0.3, 1)),
    "RightFoot": ((0.5, -3.3, 0), (1, 0.3, 1)),
}

# Parent part and joint (Roblox axes, rest): a part turns around its joint and carries its children.
JOINTS = {
    "LowerTorso": (None, (0, -0.55, 0)),
    "UpperTorso": ("LowerTorso", (0, -0.35, 0)),
    "Head": ("UpperTorso", (0, 1.25, 0)),
    "LeftUpperArm": ("UpperTorso", (-1.5, 1.1, 0)),
    "RightUpperArm": ("UpperTorso", (1.5, 1.1, 0)),
    "LeftLowerArm": ("LeftUpperArm", (-1.5, 0.075, 0)),
    "RightLowerArm": ("RightUpperArm", (1.5, 0.075, 0)),
    "LeftHand": ("LeftLowerArm", (-1.5, -0.97, 0)),
    "RightHand": ("RightLowerArm", (1.5, -0.97, 0)),
    "LeftUpperLeg": ("LowerTorso", (-0.5, -0.75, 0)),
    "RightUpperLeg": ("LowerTorso", (0.5, -0.75, 0)),
    "LeftLowerLeg": ("LeftUpperLeg", (-0.5, -1.95, 0)),
    "RightLowerLeg": ("RightUpperLeg", (0.5, -1.95, 0)),
    "LeftFoot": ("LeftLowerLeg", (-0.5, -3.15, 0)),
    "RightFoot": ("RightLowerLeg", (0.5, -3.15, 0)),
}

# Poses: degrees around the Roblox X axis (+ = the part's lower end forward), Z (+ = out to the side for the right
# side's arm) and the root's speed (studs/s forward) for the cloth.
POSES = {
    "idle": ({"LeftUpperArm": (0, 0, -4), "RightUpperArm": (0, 0, 4)}, 0),
    "walk": (
        {
            "RightUpperLeg": (32, 0, 0),
            "RightLowerLeg": (-8, 0, 0),
            "RightFoot": (-10, 0, 0),
            "LeftUpperLeg": (-24, 0, 0),
            "LeftLowerLeg": (-38, 0, 0),
            "LeftFoot": (10, 0, 0),
            "LeftUpperArm": (26, 0, -4),
            "LeftLowerArm": (12, 0, 0),
            "RightUpperArm": (-22, 0, 4),
        },
        16,
    ),
    "run": (
        {
            "RightUpperLeg": (55, 0, 0),
            "RightLowerLeg": (-55, 0, 0),
            "LeftUpperLeg": (-35, 0, 0),
            "LeftLowerLeg": (-70, 0, 0),
            "LeftUpperArm": (45, 0, -6),
            "LeftLowerArm": (50, 0, 0),
            "RightUpperArm": (-40, 0, 6),
            "RightLowerArm": (40, 0, 0),
            "UpperTorso": (-8, 0, 0),
        },
        24,
    ),
    "reach": (
        {
            "RightUpperArm": (-110, 0, 10),
            "RightLowerArm": (-30, 0, 0),
            "LeftUpperArm": (-35, 0, -20),
            "LeftUpperLeg": (20, 0, 0),
            "LeftLowerLeg": (-25, 0, 0),
            "RightUpperLeg": (-12, 0, 0),
        },
        0,
    ),
}

CLOSE = False  # --close: cameras on the upper body
STANDIN = None  # --standin: stand-in boxes for a kit's own pieces (its tunic, a quiver)
ONE_SIDED = False  # --onesided: materials drawn from the front only, as in Roblox

# Config.Cloth (keep in step with src/shared/Config.luau)
CLOTH = dict(pitch=0.32, runSpeed=22, front=0.35, margin=0.02, maxSwing=0.5)


def one_sided():
    """Draws every material from the front only, as Roblox draws a mesh: a face listed the wrong way round turns
    transparent (and the inside behind it shows, dark), which a two-sided Cycles render hides."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.get("one_sided"):
            continue
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out is None or not out.inputs["Surface"].links:
            continue
        link = out.inputs["Surface"].links[0]
        src = link.from_socket
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.remove(link)
        nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(clear.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        mat["one_sided"] = True


def rb2bl(v):
    return Vector((v[0], -v[2], v[1]))


def bl2rb(v):
    return Vector((v[0], v[2], -v[1]))


C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Roblox -> Blender
CI = C.inverted()


# ---------------------------------------------------------------------------------------------------------------
# data from the repo


def kit_pieces(kit):
    with open(os.path.join(HERE, kit + ".json")) as f:
        return json.load(f)


def sway_table():
    src = open(os.path.join(DATA, "ClassKits.luau"), encoding="utf8").read()
    num = r"(-?[\d.]+)"
    call = r"sway\(\{\s*" + num + r",\s*" + num + r",\s*" + num + r"\s*\},\s*\"(\w+)\",\s*" + num + r"\)"
    named = {}
    for m in re.finditer(r"local (\w+) = " + call, src):
        named[m.group(1)] = ((float(m.group(2)), float(m.group(3)), float(m.group(4))), m.group(5), float(m.group(6)))
    body = src[src.index("ClassKits.SWAY = table.freeze({"):]
    body = body[: body.index("} :: { [string]: Sway })")]
    out = {}
    for line in body.splitlines():
        m = re.match(r"\s*(\w+) = (\w+),", line)
        if m and m.group(2) in named:
            out[m.group(1)] = named[m.group(2)]
            continue
        m = re.match(r"\s*(\w+) = " + call, line)
        if m:
            out[m.group(1)] = ((float(m.group(2)), float(m.group(3)), float(m.group(4))), m.group(5), float(m.group(6)))
    return out


def roles():
    src = open(os.path.join(DATA, "ClassKits.luau"), encoding="utf8").read()
    body = src[src.index("ClassKits.ROLES = table.freeze({"):]
    body = body[: body.index("} :: { [string]: Role })")]
    out = {}
    for m in re.finditer(r"(\w+) = \{([^}]*)\}", body):
        d = {}
        for k, v in re.findall(r"(\w+) = (\"[^\"]*\"|-?[\d.]+)", m.group(2)):
            d[k] = v.strip('"') if v.startswith('"') else float(v)
        out[m.group(1)] = d
    return out


def outfit_colors(outfit, kit):
    """The outfit's colours (Data/Cosmetics classOutfit, or the class's base look in Data/ClassLooks)."""
    if outfit:
        src = open(os.path.join(DATA, "Cosmetics.luau"), encoding="utf8").read()
        m = re.search(r'classOutfit\("' + re.escape(outfit) + r'",[^{]*\{([^}]*)\}', src)
        if m:
            return dict(re.findall(r"(\w+) = \"(#[0-9A-Fa-f]{6})\"", m.group(1)))
    cls = kit.split("_")[1].capitalize() if kit.startswith("kit_") else None
    src = open(os.path.join(DATA, "ClassLooks.luau"), encoding="utf8").read()
    if cls:
        m = re.search(cls + r' = look\("' + cls + r'", \{\s*colors = \{([^}]*)\}', src)
        if m:
            return dict(re.findall(r"(\w+) = \"(#[0-9A-Fa-f]{6})\"", m.group(1)))
    return {"main": "#7A6A5A", "second": "#5A4A3A", "trim": "#C9A45C", "leather": "#5A3E26", "metal": "#A0A4AA"}


def hex_rgb(h):
    h = h.lstrip("#")
    srgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def shade(h, s):
    h = h.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    t = 255 if s > 0 else 0
    a = min(1, abs(s))
    mix = lambda c: max(0, min(255, int(c + (t - c) * a + 0.5)))  # noqa: E731
    return "#%02X%02X%02X" % (mix(r), mix(g), mix(b))


def role_colors(colors):
    out = {}
    for name, role in roles().items():
        base = colors.get(role["from"], colors.get("main", "#808080")) if "from" in role else role.get("hex", "#808080")
        out[name] = (shade(base, role["shade"]) if role.get("shade") else base, role.get("material", "Plastic"))
    return out


# ---------------------------------------------------------------------------------------------------------------
# scene


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, rgb, kind):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    rough, metal = {"Metal": (0.35, 0.85), "Glass": (0.1, 0.0), "Leather": (0.55, 0.0), "Wood": (0.7, 0.0)}.get(
        kind, (0.85, 0.0)
    )
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def box(name, centre_rb, size_rb, mat, bevel=0.06):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (size_rb[0], size_rb[2], size_rb[1])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.location = rb2bl(centre_rb)
    if bevel:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    ob.data.materials.append(mat)
    return ob


def head(mat):
    """The block head: a rounded cylinder (tools/faces/headgeo.py: radius 0.6, height 1.2, fillet 0.3)."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "faces"))
    import headgeo as hg

    verts, faces = [], []
    nt, ns = 48, 32
    for j in range(ns + 1):
        s = hg.S_END * j / ns
        for i in range(nt):
            p, _ = hg.surface(2 * math.pi * i / nt, s, 0.0)
            verts.append(tuple(p))
    for j in range(ns):
        for i in range(nt):
            i2 = (i + 1) % nt
            faces.append((j * nt + i, j * nt + i2, (j + 1) * nt + i2, (j + 1) * nt + i))
    me = bpy.data.meshes.new("Head")
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("Head", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = rb2bl(REST["Head"][0])
    ob.data.materials.append(mat)
    # two eyes so the front reads
    ink = material("ink", (0.02, 0.02, 0.02), "Plastic")
    for x in (-0.2, 0.2):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=rb2bl((x, 1.95, -0.6)))
        e = bpy.context.active_object
        e.scale = (0.7, 0.35, 1.1)
        e.data.materials.append(ink)
        e["part"] = "Head"
    return ob


def import_kit(glb):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if o.parent is not None:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
    return objs


def marker_frame(objs):
    def find(suffix):
        for o in objs:
            if o.name.split(".")[0].endswith(suffix):
                return o
        return None

    ref, up, fwd = find("__ref"), find("__up"), find("__fwd")
    if not (ref and up and fwd):
        return Matrix.Identity(4), 1.0
    o = ref.matrix_world.translation
    u = up.matrix_world.translation - o
    f = fwd.matrix_world.translation - o
    scale = 2.0 / u.length  # the markers stand 2 studs apart
    z = u.normalized()
    y = f.normalized()  # Blender forward
    x = y.cross(z).normalized()
    y = z.cross(x).normalized()
    m = Matrix(((x[0], y[0], z[0], o[0]), (x[1], y[1], z[1], o[1]), (x[2], y[2], z[2], o[2]), (0, 0, 0, 1)))
    return m, scale


# ---------------------------------------------------------------------------------------------------------------
# posing (Roblox axes, rest orientation = identity)


def rot(deg):
    rx, ry, rz = (math.radians(d) for d in deg)
    return Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rz, 4, "Z")


def pose_matrices(pose):
    """part -> 4x4 in Roblox axes taking a rest point of the part to its posed place."""
    out = {}

    def solve(name):
        if name in out:
            return out[name]
        parent, joint = JOINTS[name]
        base = solve(parent) if parent else Matrix.Identity(4)
        j = Vector(joint)
        local = Matrix.Translation(j) @ rot(pose.get(name, (0, 0, 0))) @ Matrix.Translation(-j)
        out[name] = base @ local
        return out[name]

    for name in REST:
        solve(name)
    return out


LEG_TAPER, LEG_END = 0.08, 0.3  # Logic/ClassKit.LEG_TAPER / LEG_END


def leg_reach(box, part_half):
    """Logic/ClassKit.legReach: (x, z) reach of a piece round its leg at the leg's top and bottom end (None = not
    there); box = (cx, cy, cz, hx, hy, hz) in the leg's frame."""
    cx, cy, cz, hx, hy, hz = box
    w, r = abs(cx) + hx, abs(cz) + hz
    y0, y1 = cy - hy, cy + hy

    def at(y):
        k = LEG_TAPER * (min(max(y, y0), y1) - y0)
        return (max(0.0, w - k), max(0.0, r - k))

    near_top, near_bottom = y1 >= part_half - LEG_END, y0 <= -part_half + LEG_END
    top = at(part_half) if near_top else ((w, r) if not near_bottom else None)
    bottom = at(-part_half) if near_bottom else ((w, r) if not near_top else None)
    return top, bottom


def legs_reach(kit_objs, pieces):
    """Util/AvatarBuild.noteReach: per leg, the widest reach of its pieces at its top and bottom (x, z)."""
    out = {}
    for name, o in kit_objs.items():
        part = pieces[name.split(".")[0]]["attach"]
        if not part.endswith(("UpperLeg", "LowerLeg")):
            continue
        c, s = REST[part]
        vs = verts_rb(o)
        lo = [min(v[i] for v in vs) - c[i] for i in range(3)]
        hi = [max(v[i] for v in vs) - c[i] for i in range(3)]
        box = tuple((lo[i] + hi[i]) / 2 for i in range(3)) + tuple((hi[i] - lo[i]) / 2 for i in range(3))
        top, bottom = leg_reach(box, s[1] / 2)
        cur = out.setdefault(part, [(0.0, 0.0), (0.0, 0.0)])
        for k, v in enumerate((top, bottom)):
            if v:
                cur[k] = (max(cur[k][0], v[0]), max(cur[k][1], v[1]))
    return out


def limbs_world(poses, reach=None):
    """Thighs, shins, heels/toes and the trunk as segments (Roblox axes), like Controllers/ClothController: a leg as
    wide as the kit pieces round it reach (legs_reach), at its top (w, r) and bottom (wb, rb)."""
    out = []
    reach = reach or {}

    def axis(name):
        c, s = REST[name]
        m = poses[name]
        a = m @ Vector((c[0], c[1] + s[1] / 2, c[2]))
        b = m @ Vector((c[0], c[1] - s[1] / 2, c[2]))
        (tw, tr), (bw, br) = reach.get(name, [(0.0, 0.0), (0.0, 0.0)])
        out.append((a, b, max(s[0] / 2, tw), max(s[2] / 2, tr), max(s[0] / 2, bw), max(s[2] / 2, br)))

    for side in ("Left", "Right"):
        axis(side + "UpperLeg")
        axis(side + "LowerLeg")
        c, s = REST[side + "Foot"]
        for z in (-s[2] / 2, s[2] / 2):
            p = poses[side + "Foot"] @ Vector((c[0], c[1], c[2] + z))
            out.append((p, p, s[0] / 2, s[1] / 2, s[0] / 2, s[1] / 2))
    ut, lt = REST["UpperTorso"], REST["LowerTorso"]
    a = poses["UpperTorso"] @ Vector((0, ut[0][1] + ut[1][1] / 2, 0))
    b = poses["LowerTorso"] @ Vector((0, lt[0][1] - lt[1][1] / 2, 0))
    out.append((a, b, ut[1][0] / 2, ut[1][2] / 2, ut[1][0] / 2, ut[1][2] / 2))
    return out


def bound(side, panel, limbs):
    """Logic/ClothSway.bound, in the frame of the part the panel hangs on."""
    front = side == "front"
    top, bottom = panel["y"] - 0.05, panel["y"] - panel["hem"]
    face = panel["z"] + panel["inner"]
    limit = -CLOTH["maxSwing"] if front else CLOTH["maxSwing"]
    m = CLOTH["margin"]
    for a, b, wa, ra, wb, rb_ in limbs:
        lo, hi = min(a.y, b.y), max(a.y, b.y)
        if hi < bottom or lo > top:
            continue
        frm, to = max(lo, bottom), min(hi, top)
        span = b.y - a.y
        for i in range(7):
            y = frm + (to - frm) * i / 6
            t = (y - a.y) / span if abs(span) > 1e-6 else 0
            x = a.x + (b.x - a.x) * t
            z = a.z + (b.z - a.z) * t
            w, r = wa + (wb - wa) * t, ra + (rb_ - ra) * t
            if x + w < panel["x0"] - m or x - w > panel["x1"] + m:
                continue
            dy = panel["y"] - y
            if dy <= 0.05:
                continue
            if front:
                limit = max(limit, math.atan2(face - (z - r) + m, dy))
            else:
                limit = min(limit, -math.atan2((z + r) + m - face, dy))
    return max(-CLOTH["maxSwing"], min(CLOTH["maxSwing"], limit))


def target(side, amp, forward):
    run = max(-0.4, min(1, forward / CLOTH["runSpeed"]))
    share = CLOTH["front"] if side == "front" else 1
    return -(run * CLOTH["pitch"]) * share * amp


# ---------------------------------------------------------------------------------------------------------------
# the fitting


def verts_rb(ob):
    """The piece's vertices in Roblox axes (rest, kit frame)."""
    mw = ob.matrix_world
    return [bl2rb(mw @ v.co) for v in ob.data.vertices]


def inside_box(p, name, poses_inv, pad):
    c, s = REST[name]
    q = poses_inv[name] @ p
    return all(abs(q[i] - c[i]) < s[i] / 2 - pad for i in range(3))


def fit(glb, kit, outfit, pose_names, out_dir, res, only=None):
    clear()
    sc = bpy.context.scene
    pieces = kit_pieces(kit)
    sway = sway_table()
    colors = role_colors(outfit_colors(outfit, kit))
    skin = material("skin", hex_rgb("#C68E6C"), "Plastic")
    base_mat = material("under", hex_rgb("#3A3A40"), "Plastic")

    objs = import_kit(glb)
    frame, scale = marker_frame(objs)
    finv = frame.inverted()
    kit_objs = {}
    for o in objs:
        base = o.name.split(".")[0]
        if only and o.type == "MESH" and not base.endswith(("__ref", "__up", "__fwd")) and \
                not any(base.startswith(g) for g in only):
            bpy.data.objects.remove(o)
            continue
        if o.type != "MESH" or base.endswith(("__ref", "__up", "__fwd")) or base not in pieces:
            if o.type == "MESH" and not base.endswith(("__ref", "__up", "__fwd")) and base not in pieces:
                print("unlisted mesh", o.name)
            bpy.data.objects.remove(o)
            continue
        # into the kit's frame, in studs
        o.matrix_world = Matrix.Scale(scale, 4) @ finv @ o.matrix_world
        role = pieces[base]["role"]
        hexc, kind = colors.get(role, ("#808080", "Plastic"))
        o.data.materials.clear()
        o.data.materials.append(material("role_" + role, hex_rgb(hexc), kind))
        kit_objs[o.name] = o

    # the body
    body = {}
    for name, (c, s) in REST.items():
        if name == "Head":
            body[name] = head(skin)
        else:
            mat = skin if name.endswith(("Hand", "Arm")) else base_mat
            body[name] = box(name, c, s, mat, bevel=0.05)
        body[name]["rest"] = [list(r) for r in body[name].matrix_world]
    body_rest = {n: o.matrix_world.copy() for n, o in body.items()}
    extras = [o for o in bpy.data.objects if o.get("part") == "Head"]
    extras_rest = {o.name: o.matrix_world.copy() for o in extras}

    # --standin x0,y0,z0,x1,y1,z1: a box on the UpperTorso (kit frame, Roblox axes) standing for a kit's tunic when
    # only some pieces are shown (kit_parts)
    if STANDIN:
        pieces = dict(pieces)
        shades = ["#5B4A3A", "#3E3329", "#6B5A47", "#4A3C30"]
        for k, (part, vals) in enumerate(STANDIN):
            lo, hi = vals[:3], vals[3:]
            c = [(a + b) / 2 for a, b in zip(lo, hi)]
            sz = [b - a for a, b in zip(lo, hi)]
            name = f"standin{k}"
            o = box(name, c, sz, material(name, hex_rgb(shades[k % len(shades)]), "Leather"), bevel=0.06)
            kit_objs[name] = o
            pieces[name] = {"attach": part, "role": "leather"}
    bpy.context.view_layer.update()  # matrix_world follows a new location only after an update
    rest_world = {n: o.matrix_world.copy() for n, o in kit_objs.items()}
    reach = legs_reach(kit_objs, pieces)

    # panels: the pieces of one panel share a part, a hinge and a side
    panels = {}
    for name, o in kit_objs.items():
        base = name.split(".")[0]
        if base not in sway:
            continue
        hinge, side, amp = sway[base]
        part = pieces[base]["attach"]
        key = (part, hinge, side)
        rc = Vector(REST[part][0])
        h = Vector(hinge) - rc
        vs = [v - rc for v in verts_rb(o)]
        p = panels.setdefault(key, {"part": part, "hinge": h, "side": side, "amp": amp, "members": [],
                                    "hem": 0.0, "inner": None, "x0": 1e9, "x1": -1e9})
        p["members"].append(name)
        p["hem"] = max(p["hem"], h.y - min(v.y for v in vs))
        near = max(v.z for v in vs) if side == "front" else min(v.z for v in vs)
        inner = near - h.z
        if p["inner"] is None:
            p["inner"] = inner
        else:
            p["inner"] = max(p["inner"], inner) if side == "front" else min(p["inner"], inner)
        p["x0"] = min(p["x0"], min(v.x for v in vs))
        p["x1"] = max(p["x1"], max(v.x for v in vs))

    # light, world, cameras
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.66, 0.72, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    sc.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(55), math.radians(5), math.radians(160))
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
    fill.data.energy = 0.8
    fill.rotation_euler = (math.radians(60), 0, math.radians(-30))
    sc.collection.objects.link(fill)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -3.45))
    ground = bpy.context.active_object
    ground.data.materials.append(material("ground", (0.32, 0.3, 0.27), "Plastic"))

    def cam(name, loc, tgt=(0, 0, -0.75), lens=50):
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        sc.collection.objects.link(c)
        c.location = loc
        d = Vector(tgt) - Vector(loc)
        c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        c.data.lens = lens
        return c

    if CLOSE:
        # the upper body: collars, mantles, pauldrons
        views = [
            cam("front", (0, 6.2, 1.5), (0, 0, 0.85)),
            cam("three", (4.2, 4.6, 2.0), (0, 0, 0.85)),
            cam("side", (6.2, 0, 1.4), (0, 0, 0.85)),
            cam("back", (-1.6, -6.0, 1.9), (0, 0, 0.85)),
        ]
    else:
        views = [
            cam("front", (0, 13, 0.4)),
            cam("three", (8.5, 9.5, 1.6)),
            cam("side", (13, 0, 0.4)),
            cam("back", (-3, -12.5, 1.2)),
        ]
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        sc.cycles.use_denoising = False
    sc.render.resolution_x = res
    sc.render.resolution_y = int(res * 1.45)
    sc.render.film_transparent = False

    from PIL import Image, ImageDraw

    report = []
    rows = []
    os.makedirs(out_dir, exist_ok=True)
    for pose_name in pose_names:
        pose, speed = POSES[pose_name]
        poses = pose_matrices(pose)
        poses_inv = {n: m.inverted() for n, m in poses.items()}
        limbs = limbs_world(poses, reach)
        # the body
        for name, o in body.items():
            o.matrix_world = C @ poses[name] @ CI @ body_rest[name]
        for o in extras:
            o.matrix_world = C @ poses["Head"] @ CI @ extras_rest[o.name]
        # panels
        swing = {}
        for key, p in panels.items():
            part = p["part"]
            rc = Vector(REST[part][0])
            # limbs in the part's frame (its rest centre at the origin, posed)
            to_part = Matrix.Translation(-rc) @ poses_inv[part]
            local = [(to_part @ a, to_part @ b, *rest) for a, b, *rest in limbs]
            panel = {"y": p["hinge"].y, "z": p["hinge"].z, "hem": p["hem"], "inner": p["inner"],
                     "x0": p["x0"], "x1": p["x1"]}
            pitch = target(p["side"], p["amp"], speed)
            b = bound(p["side"], panel, local)
            kept = max(pitch, b) if p["side"] == "front" else min(pitch, b)
            if abs(kept - pitch) > 0.02:
                report.append(f"{pose_name}: panel {part} {p['side']} {p['members'][0]}: legs push it "
                              f"{math.degrees(kept - pitch):+.0f} deg (spring {math.degrees(pitch):+.0f})")
            h = p["hinge"] + rc
            turn = Matrix.Translation(h) @ Matrix.Rotation(kept, 4, "X") @ Matrix.Translation(-h)
            for n in p["members"]:
                swing[n] = turn
        for name, o in kit_objs.items():
            base = name.split(".")[0]
            part = pieces[base]["attach"]
            m = poses[part] @ swing.get(name, Matrix.Identity(4))
            o.matrix_world = C @ m @ CI @ rest_world[name]
        # checks: kit vertices deep inside another body part
        if pose_name != "idle":
            hits = {}
            for name, o in kit_objs.items():
                base = name.split(".")[0]
                own = pieces[base]["attach"]
                mw = o.matrix_world
                for v in list(o.data.vertices)[:: max(1, len(o.data.vertices) // 300)]:
                    p_rb = bl2rb(mw @ v.co)
                    for part in REST:
                        if part == own or part == "Head":
                            continue
                        if inside_box(p_rb, part, poses_inv, 0.12):
                            hits[(base, part)] = hits.get((base, part), 0) + 1
            for (base, part), n in sorted(hits.items(), key=lambda kv: -kv[1])[:25]:
                report.append(f"{pose_name}: {base} ({pieces[base]['attach']}) inside {part} x{n}")
        tiles = []
        for c in views:
            sc.camera = c
            path = os.path.join(out_dir, f"_{c.name}.png")
            sc.render.filepath = path
            if ONE_SIDED:
                one_sided()
            bpy.ops.render.render(write_still=True)
            tiles.append(Image.open(path).convert("RGB"))
            os.remove(path)
        row = Image.new("RGB", (sum(t.width for t in tiles), tiles[0].height + 22), "white")
        x = 0
        for t in tiles:
            row.paste(t, (x, 22))
            x += t.width
        ImageDraw.Draw(row).text((6, 4), f"{kit} {outfit or ''} {pose_name}", fill=(0, 0, 0))
        rows.append(row)
    sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)), "white")
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    tag = f"{kit}__{outfit}" if outfit else kit
    sheet.save(os.path.join(out_dir, tag + ".png"))
    with open(os.path.join(out_dir, tag + "__report.txt"), "w") as f:
        f.write("\n".join(report) + "\n")
    print("fitted", tag, len(kit_objs), "pieces,", len(panels), "panels,", len(report), "notes")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    opts = {"--glb": None, "--out": os.path.join(HERE, "out"), "--kit": None, "--outfit": None,
            "--poses": "idle,walk,run", "--res": "300", "--only": None}
    i = 0
    while i < len(args):
        if args[i] == "--close":
            opts["--close"] = "1"
            i += 1
            continue
        if args[i] == "--onesided":
            ONE_SIDED = True
            i += 1
            continue
        opts[args[i]] = args[i + 1]
        i += 2
    glb = opts["--glb"]
    kit = opts["--kit"] or os.path.splitext(os.path.basename(glb))[0]
    only = opts["--only"].split(",") if opts["--only"] else None
    CLOSE = opts.get("--close") == "1"
    if opts.get("--standin"):
        # "x0,y0,z0,x1,y1,z1" (on the UpperTorso) or "Part:x0,...", several separated by ";"
        STANDIN = []
        for entry in opts["--standin"].split(";"):
            part, _, vals = entry.strip().rpartition(":")
            STANDIN.append((part or "UpperTorso", [float(v) for v in vals.split(",")]))
    fit(glb, kit, opts["--outfit"], opts["--poses"].split(","), opts["--out"], int(opts["--res"]), only)
