"""The woman's side and the checks of "Lowczyni Jelenia" (postac.lowczyni_jelenia): the scene built on body B goes under
cialo_k.Warp, bones too, so that she can be posed; a face and the hairstyles of the game; a bow, a crossbow and the quiver of the
game's sizes on the back and in the hands; the saddle. (to_woman, head, put_hair: after zelazna_pani_kit.py, another branch.)"""

import importlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "glowa"))

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cialo_b  # noqa: E402
import cialo_k  # noqa: E402
import lclib  # noqa: E402
from uczen_akademii import G, K  # noqa: E402

WARP = cialo_k.Warp("k3")
HAIRS = (("hair_k_crown", "warkocz-korona", "#C49A5A"), ("hair_k_chignon", "kok niski", "#4A3024"), ("hair_k_bob", "bob", "#2A2226"), ("hair_k_pixie", "krótkie", "#C49A5A"),
         ("hair_k_lowpony", "niska kitka", "#8A5A34"), ("hair_k_highpony", "wysoka kitka", "#A8502C"), ("hair_k_halfup", "półupięcie", "#3A2A26"), ("hair_k_fringe", "grzywka", "#2A2226"),
         ("hair_k_sidebraid", "warkocz z boku", "#7A3A22"), ("hair_k_twinbraids", "dwa warkocze", "#4A3024"), ("hair_k_curls", "loki", "#5A2E1E"), ("hair_k_waves", "fale", "#6E3E2C"))


def font(n):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n)


def to_woman(body, objs):
    """Body, bones and layers of the open scene onto the woman's figure."""
    for part, ob in body.parts.items():
        WARP.mesh(ob, part)
    for ob in objs:
        WARP.mesh(ob)
    moved = WARP.joints()
    near = {tuple(round(c, 3) for c in v): moved[k] for k, v in cialo_b.JOINTS.items()}
    bpy.context.view_layer.objects.active = body.arm
    bpy.ops.object.mode_set(mode="EDIT")
    mw, back = body.arm.matrix_world.copy(), body.arm.matrix_world.inverted()
    bones = body.arm.data.edit_bones
    for b in bones:
        b.use_connect = False
    for b in bones:
        head_ = mw @ b.head
        to = near.get(tuple(round(c, 3) for c in head_))
        if to is not None:
            d = back.to_3x3() @ (to - head_)
            b.head += d
            b.tail += d
    bpy.ops.object.mode_set(mode="OBJECT")


def seat_matrix():
    scena = importlib.import_module("scena")
    return Matrix.Translation(Vector((0, 0, scena.HEAD_AT))) @ Matrix.Rotation(math.pi, 4, "Z")


_kits = {}


def hair_mesh(hid, color="#6A3A22"):
    """A hairstyle of the game on the figure's head (rest pose)."""
    wlosy = importlib.import_module("wlosy")
    if hid not in _kits:
        _kits[hid] = importlib.import_module(f"fryzury.{hid}").build()
    obs = list(wlosy.to_blender(_kits[hid], hid, color).values())
    for ob in obs:
        ob.matrix_world = seat_matrix()
    return obs


def head(body, face="face_k_calm", hair="hair_k_crown", color="#6A3A22", skin="#D6A57C", eyes="#5E7A46", brows="brows_1"):
    """The game's head with a hairstyle on the figure's neck; returns {"face": [...], "hair": [...]}."""
    scena, twarze, rz = (importlib.import_module(m) for m in ("scena", "twarze", "rzezba"))
    faces = twarze.FACES
    face = face if face in faces else next((k for k in faces if k.startswith("face_k")), next(iter(faces)))
    shape, look = faces[face]
    s = rz.Sculpt(shape)
    obs = list(scena.head(s, look, skin, eyes).values()) + [scena.brows(s, brows, color)]
    for ob in obs:
        ob.matrix_world = seat_matrix()
    body.parts["Head"].hide_render = True
    for m in bpy.data.materials:
        if m.name.startswith("B_Skin") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(skin), 1)
    return {"face": obs, "hair": hair_mesh(hair, color) if hair else []}


def trees(objs, only=None):
    """The posed pieces of the outfit as trees, by name."""
    dg, out = bpy.context.evaluated_depsgraph_get(), {}
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        polys = [tuple(p.vertices) for p in me.polygons]
        for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
            if only is None or name.startswith(only):
                fs = [f for f in polys if int(a) <= f[0] < int(b)]
                if fs:
                    out[name] = BVHTree.FromPolygons(vs, fs)
        ev.to_mesh_clear()
    return out


def mesh_tree(ob):
    return BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])


def crossings(mine, theirs):
    """How many of the outfit's faces (by the first word of the piece's name) cut the given objects."""
    n = {}
    for ob in theirs:
        if not len(ob.data.polygons):
            continue
        t = mesh_tree(ob)
        for nm, tr in mine.items():
            k = len({x for _, x in t.overlap(tr)})
            if k:
                fam = nm.split("_")[0]
                n[fam] = n.get(fam, 0) + k
    return n


def aim(cam, yaw, pitch, at, scale):
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
    cam.location = Vector(at) + d * 12
    cam.data.ortho_scale = scale
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def hair_board(body, objs, who, path):
    """The twelve women's hairstyles from behind, from the front and from above; what of the outfit cuts them."""
    for ob in who["hair"]:
        ob.hide_render = True
    cam = K.setup_scene((300, 340), 20)
    sheet = Image.new("RGB", (300 * 12, 340 * 3 + 30), (34, 38, 48))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), "Łowczyni Jelenia: 12 fryzur kobiecych z gry (tył, przód, z góry)", font=font(15), fill=(230, 226, 214))
    mine, info = trees(objs), {}
    for i, (hid, lab, col) in enumerate(HAIRS):
        hs = hair_mesh(hid, col)
        bpy.context.view_layer.update()
        info[hid] = crossings(mine, hs)
        print("  HAIR", hid, info[hid] or "none")
        for j, (yaw, pitch, z) in enumerate(((180, 0.30, 2.45), (-28, 0.08, 2.75), (165, 1.3, 2.6))):
            aim(cam, yaw, pitch, (0, 0.05, z), 3.9)
            at = (300 * i, 30 + 340 * j)
            sheet.paste(K.render_to(path + ".t.png"), at)
            d.text((at[0] + 8, at[1] + 6), lab, font=font(14), fill=(20, 22, 28))
        for ob in hs:
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in who["hair"]:
        ob.hide_render = False
    sheet.save(path)
    return info


# ---------------------------------------------------------------------------------------------------------------
# weapons


def _mat(name, col, metal=0.0, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = [int(col[k:k + 2], 16) / 255 for k in (1, 3, 5)]
    b.inputs["Base Color"].default_value = (*[x ** 2.2 for x in c], 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    return m


def _tube(name, path, r, col, sides=6, squash=1.0):
    rows = G.tube_rows(path, r, sides, False)
    vs = [q for row in rows for q in row]
    fs = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(len(rows) - 1) for i in range(sides)]
    fs += [tuple(range(sides)), tuple(range(len(vs) - sides, len(vs)))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(_mat(name, col))
    return lclib.link(bpy.data.objects.new(name, me))


def bow(length, c, axis, belly):
    """A bow of the game's size: its middle c, along `axis`, the limbs bent toward `belly` (where the string is)."""
    h = length / 2
    path = [c + axis * (h * t) + belly * (0.12 * length * t * t - 0.02 * (abs(t) > 0.9)) for t in [k / 8 - 1 for k in range(17)]]
    return [_tube("bow_limbs", path, lambda k: 0.105 - 0.065 * abs(2 * k - 1), "#6A4830"), _tube("bow_string", [path[0], path[-1]], 0.014, "#D8CBA6", 3)]


def crossbow(k, c, axis, across):
    """The game's crossbow (stock 2.2, prod 2.2) scaled by k: `axis` to its head, `across` along the prod."""
    n = axis.cross(across).normalized()
    a = c + axis * (0.95 * k)
    prod = [a + across * (1.1 * k * t) - axis * (0.28 * k * t * t) for t in [q / 5 - 1 for q in range(11)]]
    return [_tube("xb_stock", [c - axis * 1.1 * k, c + axis * 1.1 * k], 0.15 * k, "#4A3222", 4), _tube("xb_prod", prod, 0.09 * k, "#7A5A38", 5),
            _tube("xb_string", [prod[0], a - axis * 0.55 * k + n * 0.0, prod[-1]], 0.015, "#D8CBA6", 3)]


def quiver():
    """The game's quiver (WeaponLooks.quiver): on the back, the top behind the right shoulder."""
    d = Vector((-math.sin(math.radians(20)), 0, math.cos(math.radians(20))))
    c = Vector((-0.30, 0.98, 1.36))
    obs = [_tube("qv_tube", [c - d * 1.1, c + d * 1.1], 0.27, "#5A4030", 10)]
    for k in range(5):
        o = Vector((math.cos(k * 1.26), math.sin(k * 1.26), 0)) * 0.13
        obs.append(_tube(f"qv_arrow_{k}", [c + d * 1.0 + o, c + d * 1.62 + o * 1.3], 0.05, "#C9BE9E", 4))
    return obs


def back_sets():
    tilt = math.radians(38)
    ax = Vector((-math.sin(tilt), 0, math.cos(tilt)))
    side = Vector((ax.z, 0, -ax.x))
    ax2 = Vector((-math.sin(math.radians(24)), 0, math.cos(math.radians(24))))
    return (("łuk 4,1 na plecach", lambda: bow(4.1, Vector((0.02, 1.00, 1.35)), ax, side)), ("długi łuk 5,1", lambda: bow(5.1, Vector((0.02, 1.00, 1.35)), ax, side)),
            ("ciężka kusza na plecach", lambda: crossbow(1.25, Vector((0.05, 1.06, 1.15)), ax2, Vector((ax2.z, 0, -ax2.x)))), ("kołczan z gry", quiver))


def weapon_board(body, objs, path):
    """The Hunter's weapons on the back (from behind and from the side; what they cut at rest and in the run) and the bow in the hand."""
    cam = K.setup_scene((380, 500), 20)
    shots, info = [], {}
    for lab, make in back_sets():
        obs = make()
        bpy.context.view_layer.update()
        for pose in ("rest", "walk", "run", "run2"):
            K.set_pose(body, pose)
            n = crossings(trees(objs), obs)
            info[f"{lab}: {pose}"] = n
        K.set_pose(body, "rest")
        print("  WEAPON", lab, {k.split(": ")[1]: v for k, v in info.items() if k.startswith(lab)})
        for yaw in (180, 100):
            aim(cam, yaw, 0.22, (0, 0.2, 1.05), 6.6)
            shots.append((K.render_to(path + ".t.png"), lab))
        for ob in obs:
            bpy.data.objects.remove(ob, do_unlink=True)
    # the bow in the left hand: a drawn shot, the fist forward
    K.set_pose(body, "rest")
    arm = body.arm

    def rot(bone, axis, deg, pre=None):
        b = arm.data.bones[bone]
        m = b.matrix_local.to_3x3().inverted()
        q = Matrix.Rotation(math.radians(deg), 4, (m @ Vector(axis)).normalized())
        arm.pose.bones[bone].matrix_basis = q @ pre if pre else q
    rot("LeftUpperArm", (1, 0, 0), -88)
    rot("RightUpperArm", (1, 0, 0), -80)
    rot("RightLowerArm", (0, 0, 1), 60)
    bpy.context.view_layer.update()
    hand = arm.matrix_world @ arm.pose.bones["LeftHand"].head + Vector((0, -0.20, 0))
    obs = bow(4.1, hand, Vector((0.10, 0, 1)).normalized(), Vector((0, 1, 0)))
    bpy.context.view_layer.update()
    info["łuk w dłoni, strzał"] = crossings(trees(objs), obs)
    print("  WEAPON w dloni", info["łuk w dłoni, strzał"])
    for yaw in (-35, 160):
        aim(cam, yaw, 0.2, (0, -0.2, 1.05), 6.6)
        shots.append((K.render_to(path + ".t.png"), "łuk w dłoni"))
    for ob in obs:
        bpy.data.objects.remove(ob, do_unlink=True)
    K.set_pose(body, "rest")
    sheet = Image.new("RGB", (380 * 5, 1000))
    d = ImageDraw.Draw(sheet)
    for i, (im, lab) in enumerate(shots):
        at = (380 * (i // 2), 500 * (i % 2))
        sheet.paste(im, at)
        d.text((at[0] + 8, at[1] + 6), lab, font=font(14), fill=(20, 22, 28))
    sheet.save(path)
    return info


HORSE = ((0, -0.2, -1.12), (0.62, 1.5, 0.70))  # gwiezdna_suknia.py: the mount's back under the rider


def saddle_board(body, path):
    """The rider's pose of the game on a horse's back (an ellipsoid)."""
    c, r = HORSE
    vs, fs, n1, n2 = [], [], 28, 14
    for j in range(n2 + 1):
        b = math.pi * (j / n2 - 0.5)
        vs += [Vector((c[0] + r[0] * math.cos(2 * math.pi * i / n1) * math.cos(b), c[1] + r[1] * math.sin(2 * math.pi * i / n1) * math.cos(b), c[2] + r[2] * math.sin(b))) for i in range(n1)]
    fs = [(j * n1 + i, j * n1 + (i + 1) % n1, (j + 1) * n1 + (i + 1) % n1, (j + 1) * n1 + i) for j in range(n2) for i in range(n1)]
    me = bpy.data.meshes.new("horse")
    me.from_pydata(vs, [], fs)
    me.polygons.foreach_set("use_smooth", [True] * len(fs))
    me.materials.append(_mat("horse", "#6A5444", 0, 0.8))
    ob = lclib.link(bpy.data.objects.new("horse", me))
    K.set_pose(body, "sit")
    cam = K.setup_scene((420, 480), 22)
    sheet = Image.new("RGB", (420 * 4, 480))
    for i, (yaw, lab) in enumerate(((0, "przód"), (38, "3/4"), (90, "bok"), (180, "tył"))):
        aim(cam, yaw, 0.2, (0, -0.1, 0.9), 6.2)
        sheet.paste(K.render_to(path + ".t.png"), (420 * i, 0))
        ImageDraw.Draw(sheet).text((420 * i + 8, 6), "siodło, " + lab, font=font(14), fill=(20, 22, 28))
    sheet.save(path)
    bpy.data.objects.remove(ob, do_unlink=True)
    K.set_pose(body, "rest")
