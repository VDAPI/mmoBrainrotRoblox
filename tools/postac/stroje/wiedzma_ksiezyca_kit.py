"""The woman's side of "Wiedzma Ksiezyca" (postac.wiedzma_ksiezyca): the outfit and the body put on the woman's figure
(cialo_k.Warp "k3", bones too, so every pose works), a woman's face and hairstyles under the hat, the weapon check.
"""

import importlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "glowa"))

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image  # noqa: E402

import cialo_b  # noqa: E402
import cialo_k  # noqa: E402

HEAD_AT = 2.5371  # glowa/scena.py
OWN = {"MoonChain": "Head"}  # the swinging piece's bone and what it hangs on
CUT = 0.14  # Data/HeadB.CUT_HEIGHT: what a hat hides ("low")
HAIR = [("hair_k_bob", "bob"), ("hair_k_crown", "warkocz-korona"), ("hair_k_lowpony", "niski kucyk"), ("hair_k_sidebraid", "warkocz na bok"),
        ("hair_k_halfup", "polupiecie"), ("hair_k_waves", "fale"), ("hair_k_pixie", "pixie"), ("hair_k_fringe", "grzywka"), ("hair_k_curls", "loki"),
        ("hair_k_chignon", "kok niski"), ("hair_k_twinbraids", "dwa warkocze"), ("hair_k_highpony", "wysoka kitka")]


def to_woman(body, objs, shape="k3"):
    """Body B, its bones and the outfit under the woman's warp (as roblox_k.warp_body does)."""
    warp = cialo_k.Warp(shape)
    point = warp.point
    warp.point = lambda part, p: point(OWN.get(part, part), p)
    for part, ob in body.parts.items():
        warp.mesh(ob, part)
    for ob in objs:
        warp.mesh(ob)
    moved = warp.joints()
    at = {tuple(round(c, 3) for c in v): moved[k] for k, v in cialo_b.JOINTS.items() if k in moved}
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body.arm
    bpy.ops.object.mode_set(mode="EDIT")
    mw, inv, n = body.arm.matrix_world.copy(), body.arm.matrix_world.inverted(), 0
    for bone in body.arm.data.edit_bones:
        bone.use_connect = False
    for bone in body.arm.data.edit_bones:
        head = mw @ bone.head
        to = at.get(tuple(round(c, 3) for c in head))
        if to is not None and (to - head).length > 1e-5:
            d = inv.to_3x3() @ (to - head)
            bone.head += d
            bone.tail += d
            n += 1
        elif bone.name in OWN:
            d = inv.to_3x3() @ (warp.point(bone.name, head) - head)
            bone.head += d
            bone.tail += d
    bpy.ops.object.mode_set(mode="OBJECT")
    print("  woman's body: bones moved", n)
    return warp


def _place(ob):
    ob.matrix_world = Matrix.Translation((0, 0, HEAD_AT)) @ Matrix.Rotation(math.pi, 4, "Z") @ ob.matrix_world


def face(body, look="face_calm", hair="#7A4A2C", skin="#D6A57C", eyes="#5E7A46"):
    """A woman's face in place of the template's block head."""
    import rzezba as rz
    import scena
    import twarze
    faces = twarze.FACES
    look = next((f for f in ("face_k_calm", "face_k_soft") if f in faces), next((f for f in faces if "_k_" in f), look))
    shape, paint = faces[look]
    s = rz.Sculpt(shape)
    had = set(bpy.data.objects)
    scena.head(s, paint, skin, eyes)
    scena.brows(s, "brows_1", hair)
    for ob in [o for o in bpy.data.objects if o not in had]:
        _place(ob)
    body.parts["Head"].hide_render = True
    for m in bpy.data.materials:
        if m.name.startswith("B_Skin") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(skin), 1)
    print("  face", look)


def hair(name, color="#7A4A2C", cut=True):
    """A hairstyle of the game as it sits under a hat ("low": cut off above the brim); its objects."""
    import wlosy
    kit = importlib.import_module(f"fryzury.{name}").build()
    obs = list(wlosy.to_blender(kit, name, color).values())
    for ob in obs:
        if cut:
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, CUT), plane_no=(0, 0, 1), clear_outer=True)
            bm.to_mesh(ob.data)
            bm.free()
        _place(ob)
    bpy.context.view_layer.update()
    return obs


def tree(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    t = BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    ev.to_mesh_clear()
    return t


def hair_check(K, objs, out, name):
    """Twelve hairstyles from behind and from the front three-quarter; how many of their faces cross each layer."""
    cam = K.setup_scene((300, 330), 20)
    cam.data.ortho_scale = 3.5
    dg = bpy.context.evaluated_depsgraph_get()
    trees = {ob.name: tree(ob, dg) for ob in objs if ob.name[:2] in ("L2", "L3", "L7")}
    ims, info = [], {}
    cols = ["#1E1C22", "#C79A55", "#7A3A22", "#5A3A24", "#2A2422", "#8A4A2A", "#C9C4BC", "#4A2F20", "#8E4526", "#3A2A22", "#B98A4A", "#9A5A30"]
    for (hid, lab), col in zip(HAIR, cols):
        hs = hair(hid, col)
        dg = bpy.context.evaluated_depsgraph_get()
        n = {}
        for ob in hs:
            if not len(ob.data.polygons):
                continue
            t = tree(ob, dg)
            for k, tr in trees.items():
                c = len({i for i, _ in t.overlap(tr)})
                if c:
                    n[k] = n.get(k, 0) + c
        info[hid] = n
        for yaw, w in ((165.0, "tyl"), (-32.0, "przod")):
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.30 if yaw > 0 else 0.06)).normalized()
            cam.location = Vector((0.12, 0, 2.35)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            ims.append(K.label(K.render_to(os.path.join(out, "_h.png")), f"{lab}, {w}"))
        for ob in hs:
            bpy.data.objects.remove(ob, do_unlink=True)
        print("  hair", hid, n)
    w, h = ims[0].size
    sheet = Image.new("RGB", (w * 8, h * math.ceil(len(ims) / 8)), (34, 38, 48))
    for i, im in enumerate(ims):
        sheet.paste(im, (w * (i % 8), h * (i // 8)))
    sheet.save(os.path.join(out, name))
    return info


def weapon_check(K, Q, body, objs, out, name):
    """A mace, a staff and an axe with the game's sizes on the back, the staff also in the hand; how far behind the
    body the back weapons have to lie."""
    steel, grip = Q.flat_mat("w_steel", "#C9CED6", 0.7, 0.35), Q.flat_mat("w_wood", "#5A4632")
    looks = {"buzdygan": ([((0.13, 0.13, 2.1), (0, 0, -0.8), grip), ((0.40, 0.40, 0.55), (0, 0, -2.0), steel)], Vector((-0.55, 0, 0.84)).normalized(), Vector((0.60, 0, 0.10))),
             "kostur": ([((0.13, 0.13, 5.2), (0, 0, -2.3), grip), ((0.30, 0.30, 0.45), (0, 0, -5.0), steel)], Vector((-0.52, 0, 0.85)).normalized(), Vector((1.20, 0, -1.25))),
             "topor": ([((0.14, 0.14, 3.6), (0, 0, -1.5), grip), ((0.12, 0.95, 0.80), (0, 0.42, -2.9), steel)], Vector((-0.50, 0, 0.87)).normalized(), Vector((0.85, 0, -0.45)))}
    cam = K.setup_scene((400, 560), 22)
    shots, info = [], {}

    def boxes(parts, o, ax, side, up):
        tmp = []
        for size, pos, mat in parts:
            c = o + ax * -pos[2] + side * pos[1]
            vv = [c + ax * (sz * size[2] / 2) + side * (sy * size[1] / 2) + up * (sx * size[0] / 2) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
            m = bpy.data.meshes.new("weapon")
            m.from_pydata(vv, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            m.materials.append(mat)
            ob = bpy.data.objects.new("weapon", m)
            bpy.context.scene.collection.objects.link(ob)
            tmp.append(ob)
        return tmp
    Y = Vector((0, 1, 0))
    for wname, (parts, ax, at) in looks.items():
        side = Vector((ax.z, 0, -ax.x))
        for pose in ("rest", "walk", "run"):
            K.set_pose(body, pose)
            dg = bpy.context.evaluated_depsgraph_get()
            top = 0.0
            for size, pos, _ in parts:
                for a in [i / 24 - 0.5 for i in range(25)]:
                    for b in (-0.5, 0, 0.5):
                        q = at + ax * (-pos[2] + a * size[2]) + side * (pos[1] + b * size[1])
                        hit = bpy.context.scene.ray_cast(dg, Vector((q.x, 6, q.z)), -Y, distance=5.95)
                        if hit[0]:
                            top = max(top, hit[1].y + size[0] / 2)
            info[f"{wname}:{pose}"] = round(top, 3)
        K.set_pose(body, "rest")
        tmp = boxes(parts, at + Y * (info[wname + ":rest"] + 0.02), ax, side, Y)
        for v, lab in (("back", "tyl"), ("side", "bok")):
            shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), f"{lab}: {wname} na plecach"))
        for ob in tmp:
            bpy.data.objects.remove(ob, do_unlink=True)
    hand = Vector((-0.96, -0.02, -0.12))  # the staff in the right hand, upright
    tmp = boxes([((0.13, 0.13, 5.2), (0, 0, 0), grip), ((0.30, 0.30, 0.45), (0, 0, -2.75), steel)], hand + Vector((0.08, -0.22, 0.6)), Vector((-0.05, -0.05, 1)).normalized(), Vector((1, 0, 0)), Y)
    for v in ("three", "back"):
        shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), "kostur w dloni"))
    for ob in tmp:
        bpy.data.objects.remove(ob, do_unlink=True)
    sheet = Image.new("RGB", (400 * len(shots), 560))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * 400, 0))
    sheet.save(os.path.join(out, name))
    print("  weapon depth behind the body (y):", info)
    return info


FRAME = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))  # Roblox (right, up, back) -> the figure's axes here (it faces -Y)


def _turn(a):
    """CFrame.fromEulerAnglesYXZ of a pose (degrees) in Blender's axes."""
    x, y, z = (math.radians(v) for v in a)
    m = Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(z, 3, "Z")
    return FRAME @ m @ FRAME.transposed()


def hold_staff(body, swing=0.0):
    """The game's grip of a staff (Data/WeaponLooks.REST_POSES.upright), `swing` degrees of the stride left in the
    shoulder (AnimationController keeps 35% of it); returns (the fist, the shaft's direction)."""
    pb, bones = body.arm.pose.bones, body.arm.data.bones
    turns = {"RightUpperArm": _turn((10 + swing, 0, 12)), "RightLowerArm": _turn((50, 0, 0)), "RightHand": _turn((-24, 0, 0))}
    for name, r in turns.items():
        rest = bones[name].matrix_local.to_3x3()
        pb[name].matrix_basis = (rest.inverted() @ r @ rest).to_4x4()
    bpy.context.view_layer.update()
    arm = turns["RightUpperArm"] @ turns["RightLowerArm"]
    wrist = body.arm.matrix_world @ pb["RightHand"].head
    return wrist + arm @ turns["RightHand"] @ Vector((0, 0, -0.17)), (arm @ _turn((-64, 0, 0)) @ Vector((0, 0, 1))).normalized()


def staff_check(K, Q, body, objs, out, name):
    """A staff of the game's size (5.8 long, held at 0.35) in the right hand: in the game's own grip at rest and with the
    stride's swing, and the critic's upright one beside the hip; what it cuts and how near it comes to the hat."""
    wood, steel = Q.flat_mat("s_wood", "#5A4632"), Q.flat_mat("s_steel", "#C9CED6", 0.7, 0.35)
    cases = [("gra: spoczynek", "rest", 0), ("gra: chod, w przod", "walk", 10), ("gra: chod, w tyl", "walk", -10), ("gra: bieg, w przod", "run2", 15), ("gra: bieg, w tyl", "run", -15), ("pionowo przy biodrze", "rest", None)]
    cam, shots, info = K.setup_scene((400, 560), 20), [], {}

    def box(o, ax, a, b, w, mat):
        u = ax.cross(Vector((0, 1, 0))).normalized()
        v = ax.cross(u)
        pts = [o + ax * t + u * (i * w / 2) + v * (j * w / 2) for t in (a, b) for i in (-1, 1) for j in (-1, 1)]
        m = bpy.data.meshes.new("staff")
        m.from_pydata(pts, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        m.materials.append(mat)
        ob = bpy.data.objects.new("staff", m)
        bpy.context.scene.collection.objects.link(ob)
        return ob
    for lab, pose, swing in cases:
        K.set_pose(body, pose)
        if swing is None:
            o, ax = Vector((-0.88, -0.24, -0.12)), Vector((-0.05, -0.05, 1)).normalized()
        else:
            o, ax = hold_staff(body, swing)
        tmp = [box(o, ax, -2.03, 3.0, 0.13, wood), box(o, ax, 3.0, 3.77, 0.36, steel)]
        dg = bpy.context.evaluated_depsgraph_get()
        mine = [tree(t, dg) for t in tmp]
        cut, gap, at = {}, 9.0, None
        if sum(len(tree(body.parts["Head"], dg).overlap(m)) for m in mine):
            cut["glowa"] = True
        for ob in objs:
            t = tree(ob, dg)
            n = sum(len(t.overlap(m)) for m in mine)
            if n:
                cut[ob.name] = n
                if ob.name.startswith("L7"):
                    where = {ob.data.polygons[i].vertices[0] for m in mine for i, _ in t.overlap(m)}
                    parts = sorted({r[0] for r in (q.split(",") for q in ob["piece_ranges"].split(";")) for i in where if int(r[1]) <= i < int(r[2])})
                    cut["kapelusz"] = " ".join(parts)
            if ob.name.startswith("L7"):
                for i in range(120):
                    d = -2.03 + 5.80 * i / 119
                    hit = t.find_nearest(o + ax * d)
                    g = hit[3] - (0.18 if d > 3.0 else 0.065)
                    if g < gap:
                        gap, at = g, tuple(round(c, 2) for c in hit[0])
        info[lab] = {"do_kapelusza": round(gap, 3), "gdzie": at, "przecina": cut}
        for v in ("three", "back") if swing in (0, None) else ("three",):
            shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), lab))
        for t in tmp:
            bpy.data.objects.remove(t, do_unlink=True)
    K.set_pose(body, "rest")
    sheet = Image.new("RGB", (400 * len(shots), 560))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * 400, 0))
    sheet.save(os.path.join(out, name))
    print("  staff in the hand:", info)
    return info
