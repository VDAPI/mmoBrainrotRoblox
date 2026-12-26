"""The kit of "Mieszczka" (postac.mieszczka): what the outfit needs besides the shared kit of uczen_akademii / mieszczanin.

  poses       set_pose: the kit's poses + "run2" (the other half of the stride) and "sit" (the saddle)
  settle      garments laid over one another in every pose, posed as the armature poses them
  posmap      where in space every pixel of a piece's rectangle lies (embroidery drawn in space, not in UVs)
  to_woman    body, bones and layers onto the woman's figure (cialo_k.Warp "k3"), so that she can be posed
  head, hair  a woman's head and the hairstyles of the game (tools/postac/glowa); GLOWA_LIB = where scipy is
  boards      hairstyles, weapons of the four classes, the saddle, the pair with Mieszczanin
"""

import importlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "glowa"))
sys.path.append(os.environ.get("GLOWA_LIB", "/tmp/r21py"))

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cialo_b  # noqa: E402
import cialo_k  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii_geo as G  # noqa: E402
import uczen_akademii_kit as K  # noqa: E402

X, Y, Z = G.X, G.Y, G.Z
ALL = ("rest", "walk", "run", "run2")
WARP = cialo_k.Warp("k3")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# ---------------------------------------------------------------------------------------------------------------
# poses

_pose = K.set_pose


def _turn(arm, bone, m):
    b = arm.data.bones[bone].matrix_local.to_3x3()
    arm.pose.bones[bone].matrix_basis = (b.inverted() @ m @ b).to_4x4()


def _rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def set_pose(body, name):
    if name == "sit":  # as in gwiezdna_suknia.py: astride a horse
        _pose(body, "rest")
        for side, sx in (("Left", 1.0), ("Right", -1.0)):
            _turn(body.arm, side + "UpperLeg", _rot("Z", 30 * sx) @ _rot("X", -68))
            _turn(body.arm, side + "LowerLeg", _rot("X", 62))
            _turn(body.arm, side + "UpperArm", _rot("X", -22))
            _turn(body.arm, side + "LowerArm", _rot("X", -52))
        bpy.context.view_layer.update()
        return
    _pose(body, "run" if name == "run2" else name)
    if name == "run2":
        pb = body.arm.pose.bones
        for limb in ("UpperLeg", "LowerLeg", "UpperArm", "LowerArm"):
            a, b = pb["Left" + limb], pb["Right" + limb]
            a.matrix_basis, b.matrix_basis = b.matrix_basis.copy(), a.matrix_basis.copy()
        bpy.context.view_layer.update()


K.set_pose = set_pose

# ---------------------------------------------------------------------------------------------------------------
# garments over garments


def wof(p, q):
    return p.weights(q) if callable(p.weights) else {p.weights: 1.0}


def normals(rows, closed):
    R, C = len(rows), len(rows[0])
    out = []
    for j in range(R):
        for i in range(C):
            a = rows[j][(i + 1) % C if closed else min(i + 1, C - 1)] - rows[j][(i - 1) % C if closed else max(i - 1, 0)]
            b = rows[min(j + 1, R - 1)][i] - rows[max(j - 1, 0)][i]
            n = a.cross(b)
            out.append(n.normalized() if n.length > 1e-9 else Vector((0, 0, 0)))
    return out


def settle(body, al, pairs, move, rounds=20, cap=0.12, poses=ALL, say="", smooth=0):
    """Pieces laid over each other: pairs (upper, lower, gap) of names in `al`; in every pose, sampled over every quad, an
    upper that comes nearer than its gap to the lower one is moved out along its own normal (or the lower one in).
    move: {name: how far each point may go, a number or f(q)} (a name left out stays where it is)."""
    frames = [m for _, m in K.pose_frames(body, [], poses)]
    G_ = {}
    for n in dict.fromkeys(n for a, b, _ in pairs for n in (a, b)):  # a set's order would change the result run by run
        p = al[n]
        R, C = len(p.rows), len(p.rows[0])
        pts = [q for r in p.rows for q in r]
        v = np.array([tuple(q) for q in pts])
        quads = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i) for j in range(R - 1) for i in range(C if p.closed else C - 1)]
        nor = normals(p.rows, p.closed)
        inn = p.inside if p.inside is not None else sum(pts, Vector()) / len(pts)
        ax = [Vector((q.x - inn.x, q.y - inn.y, (q.z - inn.z) * 0.3)) for q in pts]
        sg = 1.0 if sum(a.dot(b) for a, b in zip(nor, ax)) > 0 else -1.0
        mats = []
        ws = [wof(p, q) for q in pts]
        for m in frames:
            ms = []
            for w in ws:
                t = sum(w.values())
                ms.append(sum(np.array(m[b]) * (x / t) for b, x in w.items()))
            mats.append(np.array(ms)[:, :3, :])
        sm = [[(k, 1.0)] for k in range(len(pts))] + [[(q[0], .5), (q[1], .5)] for q in quads] + [[(q[0], .5), (q[3], .5)] for q in quads]
        sm += [[(k, .25) for k in q] for q in quads] + [[(q[0], .5), (q[2], .5)] for q in quads]
        mv = move.get(n, 0.0)
        G_[n] = {"v": v, "v0": v.copy(), "out": np.array([tuple(q * sg) for q in nor]), "quads": quads, "mats": mats, "samples": sm, "sign": sg,
                 "may": np.array([mv(q) if callable(mv) else mv for q in pts], float)}

    def posed(g, k):
        return np.einsum("nij,nj->ni", g["mats"][k], np.hstack([g["v"], np.ones((len(g["v"]), 1))]))
    first = None
    for it in range(rounds):
        go = {n: np.zeros(len(g["v"])) for n, g in G_.items()}
        bad, worst = 0, 0.0
        for k in range(len(frames)):
            pv = {n: posed(g, k) for n, g in G_.items()}
            tr = {n: BVHTree.FromPolygons([Vector(q) for q in pv[n]], g["quads"]) for n, g in G_.items()}
            for a, b, gap in pairs:
                for up, lo in ((a, b), (b, a)):  # points of `up` against the surface of `lo`
                    g, h = G_[up], G_[lo]
                    for s_ in g["samples"]:
                        q = Vector(sum(pv[up][i] * w for i, w in s_))
                        loc, nor, fi, _ = tr[lo].find_nearest(q, 0.30)
                        if loc is None:
                            continue
                        d = q - loc
                        x = d.dot(nor) * h["sign"]
                        if (d - nor * d.dot(nor)).length > 0.5 * d.length + 0.004:  # past the other's edge
                            continue
                        lack = gap - x if up == a else gap + x
                        if lack <= 0.003:
                            continue
                        bad, worst = bad + 1, max(worst, lack)
                        lack = min(lack, 0.05) * (1.0 if up == a else -1.0)
                        for n, ids, s in ((up, [i for i, _ in s_], lack), (lo, h["quads"][fi], -lack)):
                            for i in ids:
                                if abs(s) > abs(go[n][i]):
                                    go[n][i] = s
        first = first or bad
        if not bad:
            break
        for n, g in G_.items():
            g["v"] = g["v"] + g["out"] * (0.45 * go[n] * g["may"])[:, None]
            g["v"] = g["v0"] + g["out"] * np.clip(((g["v"] - g["v0"]) * g["out"]).sum(1), -cap, cap)[:, None]
    print(f"  settle {say}: short of the gap {first} -> {bad}, at most {worst:.3f} ({it + 1} rounds)")
    for n, g in G_.items():
        p = al[n]
        if n not in move:
            continue
        R, C = len(p.rows), len(p.rows[0])
        d = ((g["v"] - g["v0"]) * g["out"]).sum(1).reshape(R, C)
        for _ in range(smooth):  # no dents where one point had to move and its neighbours had not
            e = np.pad(d, 1, mode="edge")
            if p.closed:
                e[:, 0], e[:, -1] = e[:, -2], e[:, 1]
            d = np.maximum(d, (4 * d + e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]) / 8)
        g["v"] = g["v0"] + g["out"] * d.reshape(-1)[:, None]
        p.rows = [[Vector(g["v"][j * C + i]) for i in range(C)] for j in range(R)]
        p.measure()


def push(body, p, parts, d, lift=0.0, poses=ALL, **kw):
    """K.push_out_body for a piece that must stay `lift` off the body."""
    if lift:
        p.rows = [[q - radial(q) * lift for q in row] for row in p.rows]
    n = K.push_out_body(p.rows, K.pose_frames(body, parts, poses), p.weights, d, **kw)
    if lift:
        p.rows = [[q + radial(q) * lift for q in row] for row in p.rows]
    p.measure()
    print(f"  {p.name}: points moved {n}")


def radial(q):
    v = Vector((q.x, q.y - 0.02, 0))
    return v.normalized() if v.length > 1e-6 else Vector((0, 1, 0))


# ---------------------------------------------------------------------------------------------------------------
# where a pixel lies


def posmap(p, cv):
    """Of every pixel of the piece's canvas, as the woman wears it: (x, y, z), how far it lies up its column from the first
    row and along its row from the middle column (studs)."""
    R, C = len(p.rows), len(p.rows[0])
    seg = C if p.closed else C - 1
    pts = np.array([[tuple(WARP.point("UpperTorso", p.rows[j][i % C])) for i in range(seg + 1)] for j in range(R)], np.float32)
    up = np.concatenate([np.zeros((1, seg + 1)), np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=2), 0)])
    al = np.concatenate([np.zeros((R, 1)), np.cumsum(np.linalg.norm(np.diff(pts, axis=1), axis=2), 1)], 1)
    al -= al[:, seg // 2][:, None]
    cum = np.stack([up, al], 2)
    v = cv.V[:, 0]
    out = np.zeros((cv.h, cv.w, 5), np.float32)
    rv = np.array(p.row_v)
    for y in range(cv.h):
        j = int(np.clip(np.searchsorted(rv, v[y]) - 1, 0, R - 2))
        t = float(np.clip((v[y] - rv[j]) / max(1e-6, rv[j + 1] - rv[j]), 0, 1))
        line = np.concatenate([pts[j] * (1 - t) + pts[j + 1] * t, cum[j] * (1 - t) + cum[j + 1] * t], 1)
        at = (np.array(p.row_cum[j]) * (1 - t) + np.array(p.row_cum[j + 1]) * t)
        at = at - at[-1] / 2
        for c in range(5):
            out[y, :, c] = np.interp(cv.su[y], at, line[:, c])
    return out


# ---------------------------------------------------------------------------------------------------------------
# the woman


def to_woman(body, objs):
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


def _glowa():
    import rzezba
    import scena
    import twarze
    import wlosy
    return scena, twarze, wlosy, rzezba


def _at_head():
    return Matrix.Translation(Vector((0, 0, _glowa()[0].HEAD_AT))) @ Matrix.Rotation(math.pi, 4, "Z")


def face(body, look="face_k_calm", hair="#6E3E2C", skin="#D6A57C", eyes="#5E7A46", brows="brows_k1", hide=True):
    scena, twarze, _, rz = _glowa()
    look = look if look in twarze.FACES else next(k for k in twarze.FACES if k.startswith("face_k"))
    s = rz.Sculpt(twarze.FACES[look][0])
    obs = list(scena.head(s, twarze.FACES[look][1], skin, eyes).values())
    try:
        obs.append(scena.brows(s, brows, hair))
    except Exception:
        obs.append(scena.brows(s, "brows_1", hair))
    for ob in obs:
        ob.matrix_world = _at_head()
    if hide:
        body.parts["Head"].hide_render = True
        for m in bpy.data.materials:
            if m.name.startswith("B_Skin") and m.use_nodes:
                m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(skin), 1)
    return obs


_kits = {}


def hair_kit(name):
    if name not in _kits:
        _kits[name] = importlib.import_module(f"fryzury.{name}").build()
    return _kits[name]


def hair(name, color="#6E3E2C"):
    obs = list(_glowa()[2].to_blender(hair_kit(name), name, color).values())
    for ob in obs:
        ob.matrix_world = _at_head()
    bpy.context.view_layer.update()
    return obs


HAIRS = (("hair_k_bob", "bob", "#2A2226"), ("hair_k_crown", "warkocz-korona", "#C49A5A"), ("hair_k_halfup", "półupięcie", "#3A2A26"), ("hair_k_highpony", "wysoka kitka", "#A8502C"),
         ("hair_k_chignon", "kok niski", "#4A3024"), ("hair_k_lowpony", "niska kitka", "#8A5A34"), ("hair_k_fringe", "grzywka", "#2A2226"), ("hair_k_pixie", "krótkie", "#C49A5A"),
         ("hair_k_curls", "loki", "#5A2E1E"), ("hair_k_sidebraid", "warkocz z boku", "#A8502C"), ("hair_k_twinbraids", "dwa warkocze", "#4A3024"), ("hair_k_waves", "fale", "#6E3E2C"))


# ---------------------------------------------------------------------------------------------------------------
# checks


def piece_trees(objs, pick=lambda n: True):
    """{piece: BVH} of the layers as posed now."""
    trees = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        polys = [tuple(p.vertices) for p in me.polygons]
        for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
            if pick(name):
                f = [q for q in polys if int(a) <= q[0] < int(b)]
                if f:
                    trees[name] = BVHTree.FromPolygons(vs, f)
        ev.to_mesh_clear()
    return trees


def check_layers(body, objs, big, sewn, poses=ALL):
    """Pairs of crossing triangles between pieces of cloth that are not sewn or tied to each other."""
    out = {}
    for pose in poses:
        set_pose(body, pose)
        trees = piece_trees(objs, lambda n: n.startswith(big))
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if any((a.startswith(p) and b.startswith(q)) or (a.startswith(q) and b.startswith(p)) for p, q in sewn):
                    continue
                n = len(trees[a].overlap(trees[b]))
                if n:
                    out[f"{pose}:{a}x{b}"] = n
    set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:90]))
    return out


def hands_free(body, objs, skip, poses=ALL):
    """Pairs of crossing triangles between her forearms and hands and everything that is not on her arms."""
    out = {}
    for pose in poses:
        set_pose(body, pose)
        trees = piece_trees(objs, lambda n: not n.startswith(skip))
        dg = bpy.context.evaluated_depsgraph_get()
        for part in ("LeftHand", "RightHand", "LeftLowerArm", "RightLowerArm"):
            ev = body.parts[part].evaluated_get(dg)
            me = ev.to_mesh()
            t = BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices], [tuple(q.vertices) for q in me.polygons])
            ev.to_mesh_clear()
            for n, tr in trees.items():
                k = len(t.overlap(tr))
                if k:
                    out[f"{pose}:{part}x{n}"] = k
    set_pose(body, "rest")
    print("  HANDS", sum(out.values()), out)
    return out


def body_through(body, objs, parts, picks, poses=ALL, tol=0.004):
    """The other half of the clipping check: points of the BODY that come out of the cloth over them. picks(piece name):
    the pieces that must hide `parts`; a body point counts when the ray from the leg's axis meets the cloth before it."""
    out = {}
    for pose in poses:
        set_pose(body, pose)
        trees = piece_trees(objs, picks)
        dg = bpy.context.evaluated_depsgraph_get()
        for part in parts:
            ev = body.parts[part].evaluated_get(dg)
            me = ev.to_mesh()
            pts = [ev.matrix_world @ v.co for v in me.vertices]
            nor = [(ev.matrix_world.to_3x3() @ v.normal).normalized() for v in me.vertices]
            ev.to_mesh_clear()
            for name, t in trees.items():
                n = 0
                for q, d in zip(pts, nor):
                    # the cloth lies just inside the skin here, and nothing of it outside
                    a = t.ray_cast(q - d * tol, -d, 0.10)
                    b = t.ray_cast(q, d, 0.6)
                    n += a[0] is not None and b[0] is None
                if n:
                    out[f"{pose}:{part}<{name}"] = n
    set_pose(body, "rest")
    print("  BODY OUT", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])[:20]))
    return out


# ---------------------------------------------------------------------------------------------------------------
# boards


def strip_lights():
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)


SHOTS = {  # pose, yaw, centre z, ortho scale, pitch
    "front": ("rest", 0, 0.65, 6.0, 0.18), "three": ("rest", -35, 0.65, 6.0, 0.18), "three2": ("rest", 35, 0.65, 6.0, 0.18), "side": ("rest", -90, 0.65, 6.0, 0.18),
    "back": ("rest", 180, 0.65, 6.0, 0.18), "back3": ("rest", 145, 0.65, 6.0, 0.18), "back4": ("rest", 215, 0.65, 6.0, 0.18),
    "walkf": ("walk", 0, 0.65, 6.0, 0.18), "walkb": ("walk", 180, 0.65, 6.0, 0.18), "walks": ("walk", -90, 0.65, 6.0, 0.18), "walk3": ("walk", 35, 0.65, 6.0, 0.18),
    "runf": ("run", 0, 0.65, 6.0, 0.18), "runs": ("run", -90, 0.65, 6.0, 0.18), "runs2": ("run", 90, 0.65, 6.0, 0.18), "runb": ("run", 180, 0.65, 6.0, 0.18), "run3": ("run", -35, 0.65, 6.0, 0.18),
    "runb3": ("run", 145, 0.65, 6.0, 0.18), "runb4": ("run", 215, 0.65, 6.0, 0.18), "r2b": ("run2", 180, 0.65, 6.0, 0.18), "r2s": ("run2", 90, 0.65, 6.0, 0.18), "r2f": ("run2", 0, 0.65, 6.0, 0.18),
    "zchest": ("rest", 0, 1.25, 2.6, 0.12), "zneck": ("rest", -30, 1.75, 1.9, 0.25), "zbelt": ("rest", 25, 0.05, 2.4, 0.15), "zbeltr": ("rest", -35, 0.05, 2.4, 0.15), "zback": ("rest", 180, 1.0, 2.8, 0.30),
    "zbow": ("rest", 160, 0.25, 2.4, 0.25), "zhem": ("rest", 25, -1.45, 2.4, 0.15), "zhemb": ("rest", 180, -1.35, 3.0, 0.15), "zhemr": ("run", -60, -1.0, 3.4, 0.10), "zhemr2": ("run", 150, -1.0, 3.4, 0.05),
    "zside": ("rest", 90, 0.8, 2.8, 0.15), "zshl": ("rest", 60, 1.5, 2.2, 0.35), "zshr": ("run", -60, 1.3, 2.6, 0.35), "zshw": ("run", 130, 1.3, 2.6, 0.35), "ztop": ("rest", 180, 1.6, 3.2, 1.6),
    "zhead": ("rest", 180, 2.6, 2.6, 0.3), "zheads": ("rest", -90, 2.6, 2.6, 0.1), "zheadf": ("rest", -35, 2.6, 2.6, 0.1),
    "zw1": ("walk", 180, -1.0, 2.6, 0.10), "zw2": ("walk", -90, -1.0, 2.8, 0.10), "zw3": ("walk", 90, -1.0, 2.8, 0.10), "zw4": ("walk", 0, -1.0, 2.6, 0.10),
    "zr1": ("run", -90, -0.5, 3.2, 0.15), "zr2": ("run", 0, -0.7, 2.8, 0.15), "zr3": ("run", 180, -0.8, 2.8, 0.15), "zr4": ("run2", 90, -0.5, 3.2, 0.15),
    "zc1": ("run", -35, -0.6, 2.6, 0.2), "zc2": ("run", -80, -0.5, 2.4, 0.2), "zc3": ("walk", -40, -0.8, 2.6, 0.2), "zc4": ("run2", 35, -0.6, 2.6, 0.2),
    "znb": ("rest", 180, 1.75, 1.7, 0.7), "znb2": ("rest", 130, 1.75, 1.7, 0.5), "zlap": ("sit", 20, 0.25, 2.2, 0.7), "zlap2": ("sit", 60, 0.25, 2.2, 0.4), "zpur": ("run", 200, 0.0, 2.6, 0.2), "zpur2": ("run2", -60, -0.1, 2.6, 0.2),
    "under": ("run", 200, -0.3, 4.6, -0.35), "sitf": ("sit", 0, 0.45, 5.6, 0.18), "sit3": ("sit", 38, 0.45, 5.6, 0.22), "sits": ("sit", 90, 0.45, 5.6, 0.18), "sitb": ("sit", 180, 0.45, 5.6, 0.30),
}


def aim(cam, yaw, pitch, centre, scale):
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale
    cam.location = Vector(centre) + d * 12
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def quick_shots(body, path, names, res=(440, 580), samples=14):
    cam = K.setup_scene(res, samples)
    ims = []
    for nm in names:
        pose, yaw, cz, scale, pitch = SHOTS[nm]
        set_pose(body, pose)
        aim(cam, yaw, pitch, (0, 0, cz), scale)
        ims.append(K.label(K.render_to(path + ".t.png"), nm))
    set_pose(body, "rest")
    n = min(4, len(ims))
    sheet = Image.new("RGB", (res[0] * n, res[1] * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims):
        sheet.paste(im, (res[0] * (i % n), res[1] * (i // n)))
    sheet.save(path)


def hair_board(body, objs, old, path, title, pick, watch):
    """The twelve hairstyles from behind and from the side; how many of their faces cross the pieces `pick` takes."""
    for ob in old:
        ob.hide_render = True
    cam = K.setup_scene((300, 380), 22)
    f = ImageFont.truetype(FONT, 15)
    sheet = Image.new("RGB", (300 * 8, 380 * 3 + 30), (34, 38, 48))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), title, font=f, fill=(230, 226, 214))
    trees, info = piece_trees(objs, pick), {}
    for i, (hid, lab, col) in enumerate(HAIRS):
        hs = hair(hid, col)
        n = {}
        for ob in hs:
            t = BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])
            for nm, tr in trees.items():
                k = len({x for x, _ in t.overlap(tr)})
                if k:
                    fam = nm.split("_")[0]
                    n[fam] = n.get(fam, 0) + k
        info[hid] = n
        print("  HAIR", hid, n or "none")
        for j, (yaw, pitch) in enumerate(((180, 0.30), watch)):
            at = (300 * (2 * (i % 4) + j), 30 + 380 * (i // 4))
            aim(cam, yaw, pitch, (0, 0.05, 1.65), 3.9)
            sheet.paste(K.render_to(path + ".t.png"), at)
            d.text((at[0] + 8, at[1] + 6), lab, font=f, fill=(20, 22, 28))
        for ob in hs:
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in old:
        ob.hide_render = False
    sheet.save(path)
    return info


def _mat(name, col, metal, rough):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*_glowa()[0].lin(col), 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    return m


def weapon_board(body, objs, path):
    """Stand-ins of the four classes' weapons, with the game's sizes, across the back (each as near as the outfit lets it) and
    the hunter's quiver where the game puts it (Data/WeaponLooks.MOUNTS.quiver). Returns how far back each lies."""
    steel, wood, leather = _mat("w_steel", "#A9B0B8", 0.7, 0.35), _mat("w_wood", "#5A4632", 0, 0.7), _mat("w_leather", "#4A3222", 0, 0.6)
    A = Vector((-0.55, 0, 0.84)).normalized()
    kinds = [  # name, axis (towards the head), middle, boxes (from, to along the axis, half width, half depth, material)
        ("wojownik: miecz 4,6", A, Vector((0.0, 0, 0.75)), [(-2.4, 1.0, .17, .03, steel), (1.0, 1.1, .48, .07, wood), (1.1, 1.95, .06, .06, leather), (1.95, 2.12, .11, .1, wood)]),
        ("mag: kostur 5,8", A, Vector((0.0, 0, 0.55)), [(-2.6, 2.5, .065, .065, wood), (2.5, 3.1, .17, .17, steel)]),
        ("kaplan: buzdygan 2,65", A, Vector((0.05, 0, 0.95)), [(-1.35, .75, .065, .065, wood), (.75, 1.3, .2, .2, steel)]),
        ("lowca: kusza", A, Vector((0.0, 0, 0.95)), [(-1.1, 1.0, .09, .12, wood), (.75, .9, .95, .06, steel)]),
    ]
    cam = K.setup_scene((400, 540), 22)
    shots, info = [], {}

    def box(o, ax, a, b, w, dp, mat):
        s = ax.cross(Y).normalized()
        vs = [o + ax * t + s * (x * w) + Y * (y * dp) for t in (a, b) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        me = bpy.data.meshes.new("weapon")
        me.from_pydata(vs, [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
        me.materials.append(mat)
        return lclib.link(bpy.data.objects.new("weapon", me))
    for name, ax, at, parts in kinds:
        s = ax.cross(Y).normalized()
        for pose in ("rest", "walk", "run"):
            set_pose(body, pose)
            dg = bpy.context.evaluated_depsgraph_get()
            far = 0.0
            for a, b, w, dp, _ in parts:
                for i in range(25):
                    for e in (-1, 0, 1):
                        q = at + ax * (a + (b - a) * i / 24) + s * (e * w)
                        hit = bpy.context.scene.ray_cast(dg, Vector((q.x, 6, q.z)), -Y, distance=5.95)
                        if hit[0]:
                            far = max(far, hit[1].y + dp)
            info[f"{name}:{pose}"] = round(far, 3)
        set_pose(body, "rest")
        o = at + Y * (info[name + ":rest"] + 0.02)
        tmp = [box(o, ax, *q) for q in parts]
        for yaw, lab in ((180, "tyl"), (-90, "bok")):
            aim(cam, yaw, 0.2, (0, 0, 0.7), 6.6)
            shots.append(K.label(K.render_to(path + ".t.png"), f"{name}, {lab}"))
        for ob in tmp:
            bpy.data.objects.remove(ob, do_unlink=True)
    # the quiver: 0.3 to the right shoulder, 0.2 up, tilted 20 degrees, `deep` 0.3 from the torso's back
    c, ax = WARP.point("UpperTorso", Vector((0, 0.42, 1.24))) + Vector((-0.3, 0.17, 0.2)), Vector((-0.342, 0, 0.94))
    tmp = [box(c, ax, -0.75, 0.55, .15, .13, leather), box(c, ax, 0.55, 0.95, .11, .09, _mat("w_vane", "#C9BFA4", 0, 0.9))]
    for yaw, lab in ((180, "tyl"), (-90, "bok")):
        aim(cam, yaw, 0.2, (0, 0, 0.7), 6.6)
        shots.append(K.label(K.render_to(path + ".t.png"), f"lowca: kolczan z gry, {lab}"))
    for ob in tmp:
        bpy.data.objects.remove(ob, do_unlink=True)
    sheet = Image.new("RGB", (400 * 5, 540 * 2))
    for i, im in enumerate(shots):
        sheet.paste(im, (400 * (i % 5), 540 * (i // 5)))
    sheet.save(path)
    print("  weapons behind the axis (y):", info)
    return info


def saddle_board(body, path):
    m = _mat("w_horse", "#4A3A2C", 0, 0.8)
    obs = []
    for c, r in (((0, -0.2, -1.10), (0.66, 1.5, 0.70)), ((0, 1.35, -1.10), (0.74, 1.05, 0.74))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=c, segments=32, ring_count=20)
        ob = bpy.context.object
        ob.scale = r
        ob.data.materials.append(m)
        bpy.ops.object.shade_smooth()
        obs.append(ob)
    cam = K.setup_scene((440, 560), 24)
    set_pose(body, "sit")
    sheet = Image.new("RGB", (440 * 4, 560))
    for i, (yaw, pitch, lab) in enumerate(((0, .18, "siodlo, przod"), (38, .22, "siodlo, 3/4"), (90, .18, "siodlo, bok"), (180, .3, "siodlo, tyl"))):
        aim(cam, yaw, pitch, (0, 0.2 if yaw == 90 else 0, 0.45), 5.8)
        sheet.paste(K.label(K.render_to(path + ".t.png"), lab), (440 * i, 0))
    set_pose(body, "rest")
    for ob in obs:
        bpy.data.objects.remove(ob, do_unlink=True)
    sheet.save(path)


def pair_board(glb, path):
    """She and Mieszczanin side by side, front and back."""
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    new = [o for o in bpy.data.objects if o not in old]
    for ob in new:
        if ob.name.startswith("Icosphere"):
            ob.hide_render = True
    obs = face(None, "face_stern", "#2A2226", "#C68F63", "#4F6F8F", "brows_2", hide=False)
    bpy.context.view_layer.update()
    base = [(o, o.matrix_world.copy()) for o in [o for o in new if o.parent is None] + obs]
    cam = K.setup_scene((900, 760), 32)
    sheet = Image.new("RGB", (1800, 760))
    for i, (yaw, x) in enumerate(((0, -2.5), (180, 2.5))):
        for o, m in base:
            o.matrix_world = Matrix.Translation(Vector((x, 0, 0))) @ m
        bpy.context.view_layer.update()
        aim(cam, yaw, 0.18, (x / 2, 0, 0.75), 7.4)
        sheet.paste(K.render_to(path + ".t.png"), (900 * i, 0))
    sheet.save(path)
    for ob in new + obs:
        bpy.data.objects.remove(ob, do_unlink=True)


def scaled_board(body, objs, path, skip):
    """The game's body sliders: everything but what sits on the head widened in place."""
    cam = K.setup_scene((340, 500), 20)
    shots = []
    for lab, sx, sy in (("1,0 x 1,0", 1, 1), ("szer. 1,1 / gleb. 1,2", 1.1, 1.2)):
        dg = bpy.context.evaluated_depsgraph_get()
        tmp = []
        for ob in list(body.parts.values()) + objs:
            if ob.name in skip or ob.hide_render:
                continue
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            for v in me.vertices:
                q = ob.matrix_world @ v.co
                v.co = Vector((q.x * sx, q.y * sy, q.z))
            tmp.append((lclib.link(bpy.data.objects.new("scaled_" + ob.name, me)), ob))
        for _, ob in tmp:
            ob.hide_render = True
        for yaw in (-38, -90, 180):
            aim(cam, yaw, 0.18, (0, 0, 0.65), 6.6)
            shots.append(K.label(K.render_to(path + ".t.png"), lab))
        for c, ob in tmp:
            ob.hide_render = False
            bpy.data.objects.remove(c, do_unlink=True)
    sheet = Image.new("RGB", (340 * 6, 500))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * 340, 0))
    sheet.save(path)


# ---------------------------------------------------------------------------------------------------------------
# faces seen from both sides


def two_sided(build):
    """A piece with `p.twosided`: thin fringe drawn from behind too (reversed copies of its faces, the same texels)."""
    def f(p, size, slot_index):
        v, fc, uv, sl = build(p, size, slot_index)
        if not getattr(p, "twosided", False):
            return v, fc, uv, sl
        n = len(v)
        ns = G.vertex_normals(v, fc)
        v2 = v + [q - m * 0.004 for q, m in zip(v, ns)]
        return v2, fc + [tuple(n + k for k in reversed(q)) for q in fc], uv + [list(reversed(u)) for u in uv], sl + sl
    return f
