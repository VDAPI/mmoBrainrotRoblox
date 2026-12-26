"""The woman's figure and the check renders of "Dama Dworu" (postac.dama_dworu): the scene built on body B goes under
cialo_k.Warp("k3") with its bones, she gets a face and a hairstyle of the game (tools/postac/glowa); the board of the
twelve hairstyles, the weapons of the four classes on the back, the saddle, and the pair sheet with the Nobleman."""

import importlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cialo_b  # noqa: E402
import cialo_k  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii_kit as K  # noqa: E402

WARP = cialo_k.Warp("k3")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_base_pose = K.set_pose


# ---------------------------------------------------------------------------------------------------------------
# poses


def _turn(arm, bone, m):
    b = arm.data.bones[bone].matrix_local.to_3x3()
    arm.pose.bones[bone].matrix_basis = (b.inverted() @ m @ b).to_4x4()


def _rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def set_pose(body, name):
    """The kit's poses, "run2" / "walk2" (the other half of the stride) and "sit" (in the saddle)."""
    if name == "sit":
        _base_pose(body, "rest")
        for side, sx in (("Left", 1.0), ("Right", -1.0)):
            _turn(body.arm, side + "UpperLeg", _rot("Z", 30 * sx) @ _rot("X", -68))
            _turn(body.arm, side + "LowerLeg", _rot("X", 62))
            _turn(body.arm, side + "UpperArm", _rot("X", -22))
            _turn(body.arm, side + "LowerArm", _rot("X", -52))
        bpy.context.view_layer.update()
        return
    _base_pose(body, name.rstrip("2"))
    if name.endswith("2"):
        pb = body.arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
        bpy.context.view_layer.update()


# ---------------------------------------------------------------------------------------------------------------
# the woman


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
        head = mw @ b.head
        to = near.get(tuple(round(c, 3) for c in head))
        if to is not None:
            d = back.to_3x3() @ (to - head)
            b.head += d
            b.tail += d
    bpy.ops.object.mode_set(mode="OBJECT")


def glowa():
    path = os.path.join(os.path.dirname(HERE), "glowa")
    if path not in sys.path:
        sys.path.insert(0, path)
    import rzezba
    import scena
    import twarze
    import wlosy
    return scena, twarze, wlosy, rzezba


def _place(ob, at=Vector((0, 0, 0))):
    ob.matrix_world = Matrix.Translation(Vector((0, 0, glowa()[0].HEAD_AT)) + at) @ Matrix.Rotation(math.pi, 4, "Z")


def head(body, face="face_k_calm", hair="hair_k_chignon", color="#6E4A2C", skin="#D6A57C", eyes="#5E7A46", brows="brows_1"):
    """The game's head B with a hairstyle on the figure's neck; returns {"face": [...], "hair": [...]}."""
    scena, twarze, _, rz = glowa()
    if face not in twarze.FACES:
        face = next((k for k in twarze.FACES if k.startswith("face_k")), "face_calm")
    body.parts["Head"].hide_render = True
    shape, look = twarze.FACES[face]
    s = rz.Sculpt(shape)
    obs = list(scena.head(s, look, skin, eyes).values()) + [scena.brows(s, brows, color)]
    for ob in obs:
        _place(ob)
    for m in bpy.data.materials:
        if m.name.startswith("B_Skin") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(skin), 1)
    return {"face": obs, "hair": put_hair(hair, color)}


_kits = {}


def put_hair(hair, color):
    _, _, wlosy, _ = glowa()
    if hair not in _kits:
        _kits[hair] = importlib.import_module(f"fryzury.{hair}").build()
    hs = list(wlosy.to_blender(_kits[hair], hair, color).values())
    for ob in hs:
        _place(ob)
    return hs


# ---------------------------------------------------------------------------------------------------------------
# hair


HAIRS = (("hair_k_bob", "bob", "#2A2226"), ("hair_k_crown", "warkocz-korona", "#C49A5A"), ("hair_k_halfup", "półupięcie", "#3A2A26"),
         ("hair_k_highpony", "wysoka kitka", "#A8502C"), ("hair_k_chignon", "kok niski", "#4A3024"), ("hair_k_lowpony", "niska kitka", "#8A5A34"),
         ("hair_k_fringe", "grzywka", "#2A2226"), ("hair_k_pixie", "krótkie", "#C49A5A"), ("hair_k_curls", "loki", "#5A2E1E"),
         ("hair_k_sidebraid", "warkocz z boku", "#A8502C"), ("hair_k_twinbraids", "dwa warkocze", "#4A3024"), ("hair_k_waves", "fale", "#6E3E2C"))


def piece_trees(objs, dg, pick=None, skip=()):
    """{piece: BVH} of the posed layers."""
    trees = {}
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        polys = [tuple(p.vertices) for p in me.polygons]
        for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
            if (pick and not name.startswith(pick)) or (skip and name.startswith(skip)):
                continue
            trees[name] = BVHTree.FromPolygons(vs, [f for f in polys if int(a) <= f[0] < int(b)])
        ev.to_mesh_clear()
    return trees


def hair_board(body, objs, who, path, pick):
    """The women's hairstyles from behind and 3/4 from behind and in front; how many of their faces cross each family of pieces."""
    for ob in who["hair"]:
        ob.hide_render = True
    cam = K.setup_scene((300, 380), 22)
    cam.data.ortho_scale = 4.0
    f = ImageFont.truetype(FONT, 14)
    sheet = Image.new("RGB", (300 * 9, 380 * 4 + 30), (34, 38, 48))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), "Dama Dworu: 12 fryzur kobiecych z gry (tył, 3/4 tył, 3/4 przód)", font=f, fill=(230, 226, 214))
    trees = piece_trees(objs, bpy.context.evaluated_depsgraph_get(), pick)
    info = {}
    for i, (hid, lab, col) in enumerate(HAIRS):
        hs = put_hair(hid, col)
        bpy.context.view_layer.update()
        n = {}
        for ob in hs:
            t = BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])
            for nm, tr in trees.items():
                k = len({x for x, _ in t.overlap(tr)})
                if k:
                    n[nm.split("_")[0]] = n.get(nm.split("_")[0], 0) + k
        info[hid] = n
        print("  HAIR", hid, n or "none")
        for j, (yaw, pitch) in enumerate(((180, 0.32), (135, 0.20), (-32, 0.10))):
            y = math.radians(yaw)
            v = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
            cam.location = Vector((0, 0.1, 1.95)) + v * 12
            cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
            at = (300 * (3 * (i % 3) + j), 30 + 380 * (i // 3))
            sheet.paste(K.render_to(path + ".t.png"), at)
            d.text((at[0] + 8, at[1] + 6), lab, font=f, fill=(20, 22, 28))
        for ob in hs:
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in who["hair"]:
        ob.hide_render = False
    sheet.save(path)
    return info


# ---------------------------------------------------------------------------------------------------------------
# weapons, the saddle


def flat(name, rgb, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    return m


def weapons():
    """Stand-ins of the game's sizes: {name: (boxes (from, to along the axis; half width; half depth; sideways), axis, middle x/z)}."""
    steel, wood, gold = flat("w_steel", (0.45, 0.48, 0.53), 0.8, 0.35), flat("w_wood", (0.09, 0.055, 0.03)), flat("w_gold", (0.35, 0.24, 0.09), 0.8, 0.4)
    slant = Vector((-0.55, 0.0, 0.83)).normalized()
    return {
        "miecz dwureczny (Wojownik)": ([(-2.4, 1.0, 0.17, 0.03, 0, steel), (1.0, 1.1, 0.48, 0.07, 0, gold), (1.1, 1.95, 0.06, 0.06, 0, wood)], slant, (0.0, 0.8)),
        "kostur (Mag)": ([(-2.6, 2.5, 0.065, 0.065, 0, wood), (2.5, 3.0, 0.18, 0.18, 0, gold)], slant, (0.0, 0.6)),
        "buzdygan (Kaplan)": ([(-1.2, 1.0, 0.065, 0.065, 0, wood), (-1.75, -1.2, 0.20, 0.20, 0, steel)], slant, (0.0, 0.7)),
        "luk (Lowca)": ([(-1.0, 1.0, 0.07, 0.05, 0.30, wood), (-1.9, -1.0, 0.05, 0.04, 0.12, wood), (1.0, 1.9, 0.05, 0.04, 0.12, wood), (-1.9, 1.9, 0.012, 0.012, -0.06, gold)], slant, (0.0, 0.8)),
    }


def weapon_board(body, objs, path):
    """The weapons of the four classes on the back (laid on whatever sticks out most under them) and the saddle."""
    cam = K.setup_scene((360, 500), 20)
    cam.data.ortho_scale = 6.4
    ims, info = [], {}

    def shot(yaw, lab, pitch=0.2):
        y = math.radians(yaw)
        v = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
        cam.location = Vector((0, 0.1, 0.7)) + v * 12
        cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
        ims.append(K.label(K.render_to(path + ".t.png"), lab))
    set_pose(body, "rest")
    for name, (boxes, ax, (cx, cz)) in weapons().items():
        side, yv = ax.cross(Vector((0, 1, 0))).normalized(), Vector((0, 1, 0))
        dg = bpy.context.evaluated_depsgraph_get()
        far = 0.0
        for a, b, w, th, off, _ in boxes:
            for k in range(25):
                for s in (-1, 0, 1):
                    q = Vector((cx, 0, cz)) + ax * (a + (b - a) * k / 24) + side * (off + s * w)
                    if q.z > 1.85:  # over the shoulders the shaft passes beside the head, it does not lie on the hair
                        continue
                    hit = bpy.context.scene.ray_cast(dg, Vector((q.x, 6, q.z)), -yv, distance=5.9)
                    if hit[0]:
                        far = max(far, hit[1].y + th)
        c, obs = Vector((cx, far + 0.02, cz)), []
        for a, b, w, th, off, mat in boxes:
            pts = [c + ax * t + side * (off + x * w) + yv * (y * th) for t in (a, b) for x in (-1, 1) for y in (-1, 1)]
            me = bpy.data.meshes.new("weapon")
            me.from_pydata(pts, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            me.materials.append(mat)
            obs.append(lclib.link(bpy.data.objects.new("weapon", me)))
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        cut = {}
        for ob in obs:
            t = BVHTree.FromPolygons([v.co.copy() for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])
            for nm, tr in piece_trees(objs, dg).items():
                n = len(t.overlap(tr))
                if n:
                    cut[nm.split("_")[0]] = cut.get(nm.split("_")[0], 0) + n
        info[name] = {"y": round(far, 3), "przecina": cut}
        print("  WEAPON", name, info[name])
        shot(180, name)
        shot(120, name)
        for ob in obs:
            bpy.data.objects.remove(ob, do_unlink=True)
    set_pose(body, "sit")
    hide = flat("horse", (0.12, 0.085, 0.06), 0.0, 0.8)
    obs = []
    for c, r in (((0, 0.15, -1.03), (0.78, 2.2, 0.80)),):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=c, segments=32, ring_count=20)
        ob = bpy.context.object
        ob.scale = r
        ob.data.materials.append(hide)
        bpy.ops.object.shade_smooth()
        obs.append(ob)
    for yaw, lab in ((-90, "w siodle, bok"), (180, "w siodle, tyl"), (-35, "w siodle, przod"), (145, "w siodle, 3/4 tyl")):
        shot(yaw, lab)
    for ob in obs:
        bpy.data.objects.remove(ob, do_unlink=True)
    set_pose(body, "rest")
    sheet = Image.new("RGB", (360 * 6, 1000))
    for i, im in enumerate(ims):
        sheet.paste(im, (360 * (i % 6), 500 * (i // 6)))
    sheet.save(path)
    return info


# ---------------------------------------------------------------------------------------------------------------
# the pair


def pair(body, lord, path):
    """She and the man in the Nobleman's coat, front and back, at rest."""
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=lord)
    new = [o for o in bpy.data.objects if o not in old]
    for ob in new:
        if ob.name.startswith(("Icosphere", "Body_Head")):
            ob.hide_render = True
    scena, twarze, _, rz = glowa()
    s = rz.Sculpt(twarze.FACES["face_stern"][0])
    obs = list(scena.head(s, twarze.FACES["face_stern"][1], "#C68F63", "#4F6F8F").values()) + [scena.brows(s, "brows_2", "#2A2226")]
    obs += put_hair("hair_slicked", "#2A2226")
    for ob in obs:
        _place(ob)
    bpy.context.view_layer.update()
    tops = [o for o in new if o.parent is None] + obs
    base = [(o, o.matrix_world.copy()) for o in tops]
    cam = K.setup_scene((900, 760), 32)
    cam.data.ortho_scale = 7.4
    sheet = Image.new("RGB", (1800, 760))
    for i, (yaw, x) in enumerate(((0, -2.75), (180, 2.75))):
        for o, m in base:
            o.matrix_world = Matrix.Translation(Vector((x, 0, 0))) @ m
        bpy.context.view_layer.update()
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
        cam.location = Vector((x / 2, 0, 0.65)) + d * 14
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sheet.paste(K.render_to(path + ".t.png"), (900 * i, 0))
    sheet.save(path)
    for ob in new + obs:
        bpy.data.objects.remove(ob, do_unlink=True)
