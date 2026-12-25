"""Helpers of the outfit "Pani Nocy" (postac.pani_nocy): the woman's figure (cialo_k "k3") for the checks and renders, her head
and the game's hairstyles, the poses (walk, both strides of the run, the saddle), cloth kept off the legs, the weapons of the
four classes on the back, the pair with "Wladca Nocy". to_woman, head, put_hair, key: from zelazna_pani*.py (branch
zespol/postac/zelazna_pani-v1); swollen, clear_of: from strazniczka_plomienia.py."""

import importlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
POSTAC = os.path.dirname(HERE)
for _p in (HERE, POSTAC, os.path.join(POSTAC, "glowa")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cialo_b  # noqa: E402
import cialo_k  # noqa: E402
import lclib  # noqa: E402
import wladca_nocy as M  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
from uczen_akademii import K, Piece, Y, Z  # noqa: E402
from wladca_nocy_kit import tube  # noqa: E402

WARP = cialo_k.Warp("k3")
POSES = ("rest", "walk", "run", "run2")
LEGS = ("LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


# ---------------------------------------------------------------------------------------------------------------
# poses


def set_pose(body, name):
    """rest, walk, run, run2 (the other stride), walk2, sit (in the saddle, legs round the horse)."""
    if name == "sit":
        ZK.set_pose(body, "rest")
        for side, sx in (("Left", 1.0), ("Right", -1.0)):
            for bone, m in ((side + "UpperLeg", Matrix.Rotation(math.radians(30 * sx), 3, "Z") @ Matrix.Rotation(math.radians(-68), 3, "X")),
                            (side + "LowerLeg", Matrix.Rotation(math.radians(62), 3, "X")),
                            (side + "UpperArm", Matrix.Rotation(math.radians(-22), 3, "X")), (side + "LowerArm", Matrix.Rotation(math.radians(-52), 3, "X"))):
                r = body.arm.data.bones[bone].matrix_local.to_3x3()
                body.arm.pose.bones[bone].matrix_basis = (r.inverted() @ m @ r).to_4x4()
        bpy.context.view_layer.update()
        return
    two = name.endswith("2")
    ZK.set_pose(body, name.rstrip("2"))
    if two:
        pb = body.arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
        bpy.context.view_layer.update()


# ---------------------------------------------------------------------------------------------------------------
# her figure


def inv(p, w):
    """The point of body B that the warp carries to p, for a point with the weights w."""
    q = p.copy()
    for _ in range(14):
        q += p - sum((WARP.point(b, q) * k for b, k in w.items()), Vector()) / sum(w.values())
    return q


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


def her_frames(body, poses=POSES + ("walk2",)):
    """The bones' matrices in the poses on her pivots (her shoulders are nearer): the armature goes there and back."""
    moved, off = WARP.joints(), {}
    near = {tuple(round(c, 3) for c in v): Vector(moved[k]) - Vector(v) for k, v in cialo_b.JOINTS.items()}

    def shift(sign):
        bpy.context.view_layer.objects.active = body.arm
        bpy.ops.object.mode_set(mode="EDIT")
        m = body.arm.matrix_world.copy()
        for b in body.arm.data.edit_bones:
            b.use_connect = False
            if sign > 0:
                off[b.name] = m.inverted().to_3x3() @ near.get(tuple(round(c, 3) for c in m @ b.head), Vector())
        for b in body.arm.data.edit_bones:
            d = off[b.name] * sign
            b.head, b.tail = b.head + d, b.tail + d
        bpy.ops.object.mode_set(mode="OBJECT")
    shift(1)
    fr = K.pose_frames(body, (), poses)
    shift(-1)
    return fr


class Hers:
    """A piece as it lies on her: the same grid and weights, the points under the warp."""

    def __init__(self, p):
        wt = p.weights if callable(p.weights) else (lambda q, w={p.weights: 1.0}: w)
        ws = [[wt(q) for q in row] for row in p.rows]
        self.rows = [[to_her(q, w) for q, w in zip(row, wr)] for row, wr in zip(p.rows, ws)]
        self.kind, self.verts, self.faces, self.closed = getattr(p, "kind", None), None, None, p.closed
        self.caps = tuple(None if c is None else to_her(c, wt(c)) for c in (p.caps or (None, None)))
        self.weights = kept_weights([*self.rows, [c for c in self.caps if c is not None]], [*ws, [wt(c) for c in p.caps if c is not None]])


def to_her(q, w):
    return sum((WARP.point(b, q) * k for b, k in w.items()), Vector()) / sum(w.values())


def glowa():
    if os.environ.get("GLOWA_LIB") and os.environ["GLOWA_LIB"] not in sys.path:
        sys.path.append(os.environ["GLOWA_LIB"])
    import scena
    import twarze
    import wlosy
    import rzezba
    return scena, twarze, wlosy, rzezba


_kits = {}


def on_head(ob, arm=None):
    scena = glowa()[0]
    ob.data.transform(Matrix.Translation((0, 0, scena.HEAD_AT)) @ Matrix.Rotation(math.pi, 4, "Z"))
    return ob


def head(body, face="face_k_vera", hair="hair_k_crown", color="#2B2228", skin="#DDB08C", eyes="#6A7F8E", brows="brows_k2"):
    """The game's head with a hairstyle on the figure's neck."""
    scena, twarze, _, rz = glowa()
    body.parts["Head"].hide_render = True
    shape, look = twarze.FACES[face]
    s = rz.Sculpt(shape)
    obs = [on_head(ob) for ob in list(scena.head(s, look, skin, eyes).values()) + [scena.brows(s, brows, color)]]
    for m in bpy.data.materials:
        if m.name.startswith("B_Skin") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(skin), 1)
    return {"face": obs, "hair": put_hair(hair, color)}


def put_hair(hair, color="#2B2228"):
    wlosy = glowa()[2]
    if not hair:
        return []
    if hair not in _kits:
        _kits[hair] = importlib.import_module(f"fryzury.{hair}").build()
    return [on_head(ob) for ob in wlosy.to_blender(_kits[hair], hair, color).values()]


# ---------------------------------------------------------------------------------------------------------------
# cloth off the legs


def swollen(p, mats, more):
    """A piece posed by mats, grown by `more` along its normals: the tree the cloth keeps out of."""
    if p.rows:
        C, R = len(p.rows[0]), len(p.rows)
        vs = [q for row in p.rows for q in row]
        fs = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i) for j in range(R - 1) for i in range(C if p.closed else C - 1)]
        for row0, cap in zip((0, R - 1), p.caps or (None, None)):
            if cap is not None:
                vs.append(cap)
                fs += [(row0 * C + i, row0 * C + (i + 1) % C, len(vs) - 1) for i in range(C)]
    else:
        vs, fs = p.verts, [tuple(f) for f in p.faces]
    wt = p.weights if callable(p.weights) else (lambda q, w={p.weights: 1.0}: w)
    me = bpy.data.meshes.new("_swollen")
    me.from_pydata([K.deform(q, wt(q), mats) for q in vs], [], fs)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    tree = BVHTree.FromPolygons([v.co + v.normal * more for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    bpy.data.meshes.remove(me)
    return tree


def kept_weights(rows, ws):
    """The weights every point had before it was moved."""
    flat, kd = [w for row in ws for w in row], KDTree(sum(len(row) for row in rows))
    for k, q in enumerate(q for row in rows for q in row):
        kd.insert(q, k)
    kd.balance()
    return lambda q: flat[kd.find(q)[1]]


def clear_of(p, frames, things, more, out_dir, reach=0.55, wide=5.0, tall=4.0, rounds=6, local=False):
    """Moves a cloth (a grid piece, row 0 = the hem) out over `things` (posed as in every frame, `more` thicker): what each
    spot of its cells needs is spread over the neighbours like a wave, and in full down to the hem, so it swells
    instead of kinking (local: only round the spot). Returns how far its points went at most and what is still left."""
    trees = [(mats, [swollen(q, mats, more) for q in things]) for _, mats in frames]
    R, C = len(p.rows), len(p.rows[0])
    base, D, left = [[q.copy() for q in row] for row in p.rows], np.zeros((R, C)), 0.0
    ws = [[p.weights(q) for q in row] for row in p.rows]
    dirs = [[out_dir(q) for q in row] for row in p.rows]
    jj, ii = np.mgrid[0:R, 0:C]
    for _ in range(rounds):
        need = np.zeros((R, C))
        for mats, ts in trees:
            P_ = [[K.deform(p.rows[j][i], ws[j][i], mats) for i in range(C)] for j in range(R)]
            Q_ = [[(K.deform(p.rows[j][i] + dirs[j][i] * 0.1, ws[j][i], mats) - P_[j][i]).normalized() for i in range(C)] for j in range(R)]
            for j in range(R - 1):
                for i in range(C - 1):
                    q4 = [(j, i), (j, i + 1), (j + 1, i), (j + 1, i + 1)]
                    for a, b in ((0, 0), (0.5, 0), (0, 0.5), (0.5, 0.5)) + (((1, 0), (1, 0.5)) if i == C - 2 else ()):
                        k4 = [(1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b]
                        q = sum((P_[y][x] * k for (y, x), k in zip(q4, k4)), Vector())
                        d = sum((Q_[y][x] * k for (y, x), k in zip(q4, k4)), Vector()).normalized()
                        for t in ts:
                            h = t.ray_cast(q + d * reach, -d, reach)
                            if h[0] is not None:
                                for (y, x), k in zip(q4, k4):
                                    if k > 0:
                                        need[y, x] = max(need[y, x], reach - h[3])
        left = float(need.max())
        if left < 0.004:
            break
        grow = np.zeros((R, C))
        for y, x in zip(*np.nonzero(need > 0.002)):
            dx, dy = np.abs(ii - x) / wide, np.where(jj > y, (jj - y) / tall, (y - jj) / tall if local else 0)
            f = np.clip(1 - np.hypot(dx, dy), 0, 1)
            grow = np.maximum(grow, need[y, x] * f * f * (3 - 2 * f))
        D += grow * 1.03
        for j in range(R):
            for i in range(C):
                p.rows[j][i] = base[j][i] + dirs[j][i] * float(D[j, i])
    p.weights = kept_weights(p.rows, ws)
    return round(float(D.max()), 3), round(left, 3)


# ---------------------------------------------------------------------------------------------------------------
# checks


def trees_of(objs, keep=None):
    """{piece name: BVH} of the layers in the present pose."""
    dg, trees = bpy.context.evaluated_depsgraph_get(), {}
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        vs, polys = [ev.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
        for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
            if keep is None or keep(name):
                fs = [f for f in polys if int(a) <= f[0] < int(b)]
                if fs:
                    trees[name] = BVHTree.FromPolygons(vs, fs)
        ev.to_mesh_clear()
    return trees


def body_trees(body):
    dg, out = bpy.context.evaluated_depsgraph_get(), {}
    for name, ob in body.parts.items():
        if name != "Head":
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            out[name] = BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
            ev.to_mesh_clear()
    return out


def crossings(body, objs, sewn, skip, poses=("rest", "walk", "walk2", "run", "run2")):
    """Crossing triangles of different pieces that are not sewn or pinned together, and of the big cloths with the bare body."""
    def fam(n):
        return n.split("_")[0]
    out = {}
    for pose in poses:
        set_pose(body, pose)
        trees = trees_of(objs, lambda n: not n.startswith(skip))
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if fam(a) != fam(b) and {fam(a), fam(b)} not in sewn:
                    n = len(trees[a].overlap(trees[b]))
                    if n:
                        out[f"{pose}:{a}x{b}"] = n
        for bn, bt in body_trees(body).items():
            for nm, t in trees.items():
                if fam(nm) in ("cloak", "skirt", "under"):
                    n = len(t.overlap(bt))
                    if n:
                        out[f"{pose}:{nm}x{bn}"] = n
    set_pose(body, "rest")
    print("  CUTS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:40]))
    return out


# ---------------------------------------------------------------------------------------------------------------
# small forms


def key(c, o, u, ln, r, name, layer, wt, turn, slot, style):
    """One key hanging down from c: a pierced bow, a stem and a bit cut with wards."""
    d = (-Z + u * turn).normalized()
    sd = o.cross(d).normalized()
    b = c + d * r * 1.1
    pcs = [tube([b + (sd * math.cos(a) * r * 0.95 + d * math.sin(a) * r) for a in [2 * math.pi * i / 7 for i in range(7)]], r * 0.24, 3, name + "_bow", layer, slot, style, wt, closed=True, inside=b, share="key_bow")]
    s0 = b + d * r
    pcs.append(tube([s0 - d * 0.01, s0 + d * ln], r * 0.27, 4, name + "_stem", layer, slot, style, wt, inside=s0 + d * ln * 0.5, share="key_stem"))
    e = s0 + d * ln
    out = [(0.0, 0.0), (0.0, 0.115), (0.050, 0.115), (0.050, 0.060), (0.070, 0.060), (0.070, 0.115), (0.115, 0.115), (0.115, 0.0)]
    k = r / 0.075
    vs = []
    for y in (-0.016, 0.016):
        vs += [e + sd * (x * k) - d * (zz * k) + o * y for x, zz in out]
    n = len(out)
    fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    fs += [(0, 1, 2, 3), (0, 3, 4, 7), (4, 5, 6, 7)]
    fs += [tuple(n + q for q in f[::-1]) for f in fs[n:]]
    pcs.append(Piece(name + "_bit", layer, slot, style, wt, verts=vs, faces=fs, inside=e, share="key_bit"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# boards

HAIRS = (("hair_k_bob", "bob", "#2A2226"), ("hair_k_crown", "warkocz-korona", "#C49A5A"), ("hair_k_halfup", "półupięcie", "#3A2A26"), ("hair_k_highpony", "wysoka kitka", "#A8502C"),
         ("hair_k_chignon", "kok niski", "#4A3024"), ("hair_k_lowpony", "niska kitka", "#8A5A34"), ("hair_k_fringe", "grzywka", "#2A2226"), ("hair_k_pixie", "krótkie", "#C49A5A"),
         ("hair_k_curls", "loki", "#5A2E1E"), ("hair_k_sidebraid", "warkocz z boku", "#A8502C"), ("hair_k_twinbraids", "dwa warkocze", "#4A3024"), ("hair_k_waves", "fale", "#6E3E2C"))


def aim(cam, yaw, pitch, centre, scale):
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
    cam.data.type, cam.data.ortho_scale = "ORTHO", scale
    cam.location = Vector(centre) + d * 14
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def hair_board(body, objs, who, path, title):
    """The 12 women's hairstyles from behind, from the side behind and from the front; what of them cuts what."""
    for ob in who["hair"]:
        ob.hide_render = True
    cam = K.setup_scene((300, 330), 20)
    f = ImageFont.truetype(FONT, 15)
    sheet = Image.new("RGB", (300 * 6, 330 * 6 + 30), (34, 38, 48))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), title, font=f, fill=(230, 226, 214))
    trees = trees_of(objs, lambda n: n.startswith(("collar", "cloak", "choker", "clasp", "rosette", "yoke", "sleeve")))
    rep = {}
    for i, (hid, lab, col) in enumerate(HAIRS):
        hs = put_hair(hid, col)
        n = {}
        for ob in hs:
            t = BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])
            for nm, tr in trees.items():
                k = len({x for x, _ in t.overlap(tr)})
                if k:
                    n[nm.split("_")[0]] = n.get(nm.split("_")[0], 0) + k
        rep[hid] = n
        for j, (yaw, pitch) in enumerate(((180, 0.30), (128, 0.18), (-20, 0.10))):
            at = (300 * (i % 6), 30 + 330 * (3 * (i // 6) + j))
            aim(cam, yaw, pitch, (0, 0.1, 1.75), 3.7)
            sheet.paste(K.render_to(path + ".t.png"), at)
            d.text((at[0] + 8, at[1] + 6), lab, font=f, fill=(20, 22, 28))
        for ob in hs:
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in who["hair"]:
        ob.hide_render = False
    sheet.save(path)
    print("  HAIR", rep)
    return rep


def flat_mat(name, col, metal=0.0, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    return m


def weapon_board(body, objs, path, title):
    """Stand-ins of the game's sizes on the back: a two-handed sword (Warrior), a staff (Mage), a mace (Cleric), a bow with
    a quiver (Hunter); they lie on the cloak as deep as it is in each pose. Plus the seat on a horse."""
    steel, wood, brown = flat_mat("w_s", (0.42, 0.45, 0.50), 0.8, 0.4), flat_mat("w_w", (0.13, 0.07, 0.035)), flat_mat("w_h", (0.10, 0.065, 0.04))
    ax = Vector((-0.55, 0.0, 0.83)).normalized()
    side = Vector((ax.z, 0, -ax.x))
    bow = [((1.75 * (1 - (k / 6) ** 2) * 0.32 - 0.15), 2.2 * k / 6) for k in range(-6, 7)]
    looks = {"miecz dwuręczny": [((0, -0.7), (0, 1.0), 0.17, 0.03, steel), ((0, 1.0), (0, 1.1), 0.48, 0.07, wood), ((0, 1.1), (0, 1.95), 0.06, 0.06, wood)],
             "kostur": [((0, -2.6), (0, 2.6), 0.065, 0.065, wood), ((0, 2.4), (0, 2.95), 0.17, 0.17, steel)],
             "buzdygan": [((0, -0.9), (0, 1.1), 0.06, 0.06, wood), ((0, -1.5), (0, -0.9), 0.20, 0.20, steel)],
             "łuk i kołczan": [(a, b, 0.045, 0.045, wood) for a, b in zip(bow, bow[1:])] + [((-0.42, -0.75), (-0.42, 0.85), 0.16, 0.13, brown)]}
    looks["miecz dwuręczny"][0] = ((0, -2.4), (0, 1.0), 0.17, 0.03, steel)

    def boxes(parts, c):
        out = []
        for a, b, w, th, mat in parts:
            p, q = (c + ax * t[1] + side * t[0] for t in (a, b))
            u = (q - p).normalized().cross(Y).normalized()
            vs = [e + u * (x * w) + Y * (y * th) for e in (p, q) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            me = bpy.data.meshes.new("w")
            me.from_pydata(vs, [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
            me.materials.append(mat)
            out.append(lclib.link(bpy.data.objects.new("w", me)))
        return out
    cam = K.setup_scene((360, 480), 22)
    f = ImageFont.truetype(FONT, 15)
    sheet = Image.new("RGB", (360 * 5, 480 * 2 + 30), (34, 38, 48))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), title, font=f, fill=(230, 226, 214))
    info = {}
    for i, (nm, parts) in enumerate(looks.items()):
        for j, pose in enumerate(("rest", "run", "walk", "run2")):  # the last two only measured
            set_pose(body, pose)
            y = 0.86
            while y < 1.6:  # as near as it lies free of the cloak
                ws = boxes(parts, Vector((0, y, 0.80)))
                ts = [BVHTree.FromPolygons([v.co for v in w.data.vertices], [tuple(p.vertices) for p in w.data.polygons]) for w in ws]
                n = {a: sum(len(t.overlap(w)) for w in ts) for a, t in trees_of(objs).items()}
                n = {a: b for a, b in n.items() if b}
                if j == 0 and y == 0.86:
                    info[nm] = {}
                if not n or y > 1.12:
                    break
                for w in ws:
                    bpy.data.objects.remove(w, do_unlink=True)
                y += 0.03
            info[nm][pose] = {"y": round(y, 2), "przecina": n}
            if j < 2:
                aim(cam, 180 if j == 0 else 150, 0.22, (0, 0, 0.55), 6.2)
                sheet.paste(K.render_to(path + ".t.png"), (360 * i, 30 + 480 * j))
                d.text((360 * i + 8, 36 + 480 * j), nm + ("" if j == 0 else ", bieg"), font=f, fill=(20, 22, 28))
            for w in ws:
                bpy.data.objects.remove(w, do_unlink=True)
    set_pose(body, "sit")
    horse = []
    hide = flat_mat("w_horse", (0.12, 0.085, 0.06))
    for c, r_ in (((0, 0.25, -0.95), (0.62, 1.75, 0.72)), ((0, 1.35, -1.02), (0.66, 0.95, 0.70))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=c, segments=32, ring_count=20)
        ob = bpy.context.object
        ob.scale = r_
        ob.data.materials.append(hide)
        bpy.ops.object.shade_smooth()
        horse.append(ob)
    for j, yaw in enumerate((180, 125)):
        aim(cam, yaw, 0.28, (0, 0, 0.45), 6.2)
        sheet.paste(K.render_to(path + ".t.png"), (360 * 4, 30 + 480 * j))
        d.text((360 * 4 + 8, 36 + 480 * j), "w siodle", font=f, fill=(20, 22, 28))
    for ob in horse:
        bpy.data.objects.remove(ob, do_unlink=True)
    set_pose(body, "rest")
    sheet.save(path)
    print("  WEAPONS", info)
    return info


def pair(body, glb, path):
    """She and the man in Wladca Nocy, front and back, at rest."""
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    new = [o for o in bpy.data.objects if o not in old]
    for ob in new:
        if ob.name.startswith("Icosphere"):
            ob.hide_render = True
    scena, twarze, wlosy, rz = glowa()
    s = rz.Sculpt(twarze.FACES["face_stern"][0])
    obs = [on_head(o) for o in list(scena.head(s, twarze.FACES["face_stern"][1], "#C68F63", "#4F6F8F").values()) + [scena.brows(s, "brows_2", "#2A2226")]]
    obs += [on_head(o) for o in wlosy.to_blender(importlib.import_module("fryzury.hair_short").build(), "man_hair", "#2A2226").values()]
    tops = [o for o in new if o.parent is None] + obs
    base = [(o, o.matrix_world.copy()) for o in tops]
    cam = K.setup_scene((900, 760), 32)
    sheet = Image.new("RGB", (1800, 760))
    for i, (yaw, x) in enumerate(((0, -2.75), (180, 2.75))):
        for o, m in base:
            o.matrix_world = Matrix.Translation(Vector((x, 0, 0))) @ m
        bpy.context.view_layer.update()
        aim(cam, yaw, 0.18, (x / 2, 0, 0.75), 7.4)
        sheet.paste(K.render_to(path + ".t.png"), (900 * i, 0))
    sheet.save(path)
    for ob in new + obs:
        bpy.data.objects.remove(ob, do_unlink=True)


_ = M
