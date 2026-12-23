"""Shared kit of the outfit "Straz Switu" (postac.straz_switu), taken over from Nowicjusz v4 (baza_kaplan.py, not on
main when this outfit was made): skirt helpers, small painter layers, the cloth-through-cloth check, the quick shots,
the comparison board and the hair / weapon check. Geometry, painter and renders below it are Pielgrzym's kit.
"""

import math
import os

import bpy  # noqa: F401,I001
import bmesh
from mathutils import Matrix, Vector  # noqa: F401
from mathutils.kdtree import KDTree

import numpy as np
from PIL import Image, ImageDraw

import pielgrzym as R
import pielgrzym_geo as G
import pielgrzym_kit as K
import pielgrzym_paint as P
from pielgrzym_geo import Piece, X, Y, Z, interp, lerp, ss  # noqa: F401

MUD = "#7E6D53"
LINEN = "#B9AB8A"


def hem_lift(row, front, back, k=1.0):
    """v4: the hem rises a little to the middle of the front and of the back. Those parts are nearly flat, and in a
    stride seen from the side they stand edge on: a level hem ends there in a sharp tooth."""
    for q in row:
        q.z += k * (front if q.y < 0 else back) * ss(0.28, 0.60, abs(q.y))


def round_corners(rows, ends, up=0.12, reach=0.30, steps=(1.0, 0.72, 0.26)):
    """The free corners of a skirt panel cut round: a square corner swings out as a tooth in the run. ends = which
    ends of the rows are free (0 first column, -1 last)."""
    for j, k in enumerate(steps):
        for e in ends:
            row = rows[j] if e == 0 else rows[j][::-1]
            d = 0.0
            for i, q in enumerate(row):
                d += (Vector((q.x, q.y)) - Vector((row[i - 1].x, row[i - 1].y))).length if i else 0.0
                if d >= reach:
                    break
                q.z += up * k * (1 - d / reach) ** 2


def like(rows, weights, given=None):
    """The weights of the nearest point of `rows` (given: those weights ready made): a lining and its cloth that move
    with exactly the same weights keep their order; weights from their own x made them cross between the legs."""
    pts = [q for row in rows for q in row]
    tree = KDTree(len(pts))
    for k, q in enumerate(pts):
        tree.insert(q, k)
    tree.balance()
    cache = given or [weights(q) for q in pts]
    return lambda p: cache[tree.find(p)[1]]


def lay_uneven(col, amount=0.35, cell=0.5):
    """Slow uneven dye: large soft clouds of a second tone."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(8, cv.ppu * cell), cv.rng)
        k = np.clip(0.5 + 0.7 * n, 0, 1) * amount
        cv.img = cv.img * (1 - k[..., None]) + P.hexf(col)[None, None, :] * k[..., None]
    return f


def lay_mud(height, amount, seed=5):
    """A dirtied hem: a ragged, darker, warm band that climbs higher in places."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.16), rng)
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), rng)
        reach = height * (0.62 + 0.42 * n + 0.10 * n2)
        k = np.clip(1 - cv.sv / np.maximum(reach, 0.02), 0, 1) ** 0.75 * amount
        cv.img = cv.img * (1 - k[..., None]) + P.hexf(MUD)[None, None, :] * k[..., None]
    return f


def lay_wraps(sv0, sv1, pitch, col, turns):
    """R.lay_wraps with a whole number of turns round the piece (no step at the seam)."""
    def f(cv):
        R.lay_wraps(sv0, sv1, pitch, col, turns * pitch / cv.W)(cv)
        m = ((cv.sv >= sv0) & (cv.sv <= sv1))[..., None]  # v4: the stripes half as strong
        flat = P.hexf(col or LINEN)[None, None, :] * 0.93
        cv.img = np.where(m, cv.img * 0.36 + flat * 0.64, cv.img)
    return f


def project(bvh, p, n, reach=1.2):
    """The outermost surface point under p seen along -n."""
    h = bvh.ray_cast(p + n * reach, -n, reach * 2)
    return h[0]


def around(bvh, t_deg, z, out):
    d = Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))
    h = R.ray_out(bvh, Vector((0, 0.02, z)), d)
    return (h[0] if h[0] is not None else d * 0.7 + Z * z) + d * out, d


def boxed(name, c, size, rot, slot, style, wt, bevel=0.0):
    v, f = G.rounded_box(c, size, max(bevel, 1e-3), rot, 1)
    return Piece(name, "L5_Pas", slot, style, wt, verts=v, faces=f, inside=c)


def split_quads(ob, prefixes):
    """Cuts the quads of the skirts along the same diagonal on the cloth, its lining and the tunic under it. Between
    the legs those quads twist in a stride, and with opposite diagonals the layers cut through each other."""
    cols = {p[0]: p[1] for p in prefixes}
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    todo = []
    for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
        if name in cols:
            a, b, (R_, C_) = int(a), int(b), cols[name]
            for f in bm.faces:
                if len(f.verts) == 4 and a <= f.verts[0].index < b:
                    at = {divmod((v.index - a) % (R_ * C_), C_): v for v in f.verts}
                    if len(at) == 4:
                        todo.append((f, at))
    for f, at in todo:
        js, cs = sorted({j for j, _ in at}), sorted({i for _, i in at})
        if len(cs) == 2 and cs[1] - cs[0] > 1:  # the seam of a closed ring
            cs.reverse()
        if len(js) == 2 and len(cs) == 2:
            bmesh.utils.face_split(f, at[(js[0], cs[0])], at[(js[1], cs[1])])
    bm.to_mesh(ob.data)
    bm.free()


def check_layers(body, objs):
    """Cloth through cloth: pairs of pieces whose triangles cut each other in the rest, the walk and the run (pieces
    sewn or pinned together on purpose are left out)."""
    big = ("mail_", "tunic_", "band_", "sleeve_", "breastplate", "backplate", "pauldron_", "under_sleeve_", "trousers_",
           "cuff_", "belt", "boot_shaft", "greave_", "gorget", "collar")
    arms = ("pauldron_", "cuff_")

    def sewn(a, b):
        """Pieces that are riveted or worn tight into each other on purpose."""
        fam = [{"breastplate", "gorget"}, {"backplate", "gorget"}, {"gorget", "collar"}, {"mail_torso", "collar"}]
        return ({a, b} in fam or "belt" in (a, b) or all(q.startswith(arms) for q in (a, b)) or (
            a.split("_")[0] == b.split("_")[0] and a.split("_")[0] in ("band", "boot")))
    out = {}
    for pose in ("rest", "walk", "run"):
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()
        trees, centre = {}, {}
        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            polys = [tuple(p.vertices) for p in me.polygons]
            for name, a, b in (r.split(",") for r in ob["piece_ranges"].split(";")):
                if name.startswith(big):
                    fs = [f for f in polys if int(a) <= f[0] < int(b)]
                    trees[name] = K.BVHTree.FromPolygons(vs, fs)
                    centre[name] = [sum((vs[k] for k in f), Vector()) / len(f) for f in fs]
            ev.to_mesh_clear()
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if not sewn(a, b):
                    hits = trees[a].overlap(trees[b])
                    n = len(hits)
                    if os.environ.get("SS_CUTS") and pose == "rest" and n:
                        print("    ", a, b, sorted({tuple(round(q, 2) for q in centre[a][f]) for f, _ in hits}))
                    if n:
                        out[f"{pose}:{a}x{b}"] = n
    K.set_pose(body, "rest")
    print("  LAYERS", sum(out.values()), dict(sorted(out.items(), key=lambda kv: -kv[1])))
    return out


SHOTS = {
    "zwing": ("rest", 180, 2.05, 1.9, 0.18), "zwingf": ("rest", 0, 2.05, 1.9, 0.18), "zskirt": ("rest", 0, -0.45, 1.9, 0.18),  # pose, yaw, centre z, ortho scale, pitch (z of the view direction)
    "front": ("rest", 0, 0.45, 5.8, 0.18), "three": ("rest", -35, 0.45, 5.8, 0.18), "side": ("rest", -90, 0.45, 5.8, 0.18),
    "back": ("rest", 180, 0.45, 5.8, 0.18), "back3": ("rest", 150, 0.45, 5.8, 0.18), "back4": ("rest", 210, 0.45, 5.8, 0.18),
    "runf": ("run", -30, 0.45, 5.8, 0.18), "runs": ("run", -90, 0.45, 5.8, 0.18), "runb": ("run", 160, 0.45, 5.8, 0.18),
    "runb2": ("run", 200, 0.45, 5.8, 0.18), "walkb": ("walk", 160, 0.45, 5.8, 0.18),
    "zback": ("rest", 165, 1.2, 2.9, 0.25), "zfront": ("rest", -20, 1.2, 2.9, 0.2), "zbelt": ("rest", 25, 0.1, 2.6, 0.2),
    "zbeltb": ("rest", 155, 0.1, 2.6, 0.2), "zbeltb2": ("rest", 215, 0.1, 2.6, 0.2), "zfeet": ("rest", -35, -1.6, 1.9, 0.3),
    "run1": ("run", 0, -0.55, 3.0, 0.18), "run2": ("run", -90, -0.55, 3.0, 0.18), "run3": ("run", 90, -0.55, 3.0, 0.18),
    "walk0": ("walk", 0, -0.35, 1.3, 0.18), "run0": ("run", -60, -0.35, 1.6, 0.18),
    "zsh": ("rest", 150, 1.45, 1.9, 0.45), "zsh2": ("rest", -35, 1.45, 1.9, 0.35),
    "zhem": ("rest", 0, -1.2, 1.8, 0.18), "zhemb": ("rest", 180, -1.2, 1.8, 0.18),
    "run4": ("run", -90, -1.3, 1.9, 0.18), "run5": ("run", -50, -1.3, 1.9, 0.18),
    "zwalkb": ("walk", 180, -0.3, 2.2, 0.18), "zrunb": ("run", 180, -0.3, 2.2, 0.18),
    "walk1": ("walk", 0, -0.55, 3.0, 0.18), "zneck": ("rest", 0, 1.5, 2.0, 0.18), "zneck2": ("rest", -50, 1.6, 2.0, 0.35),
    "zhood": ("rest", 180, 1.45, 2.2, 0.35), "zhood2": ("rest", 130, 1.45, 2.2, 0.35),
    "pcam": ("walk", 160, 0.45, 5.8, 0.70),
}


def shots(body, path, names):
    cam = K.setup_scene((480, 580), 20)
    ims = []
    for nm in names:
        pose, yaw, cz, osc, pitch = SHOTS[nm]
        K.set_pose(body, pose)
        cam.data.ortho_scale = osc
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), pitch)).normalized()
        cam.location = Vector((-1.25 if "wing" in nm else 0.0, 0, cz)) + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        ims.append(K.label(K.render_to(path + ".t.png"), nm))
    K.set_pose(body, "rest")
    w, h = ims[0].size
    sheet = Image.new("RGB", (w * min(4, len(ims)), h * ((len(ims) + 3) // 4)))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % 4) * w, (i // 4) * h))
    sheet.save(path)


def closeup_back(out, path):
    """The close-up gets its second half: the back, where the outfit's signature is."""
    front = Image.open(path).convert("RGB")
    cam = bpy.context.scene.camera
    tgt = Vector((0, 0.1, 1.05))
    y = math.radians(157.0)
    d = Vector((math.sin(y), -math.cos(y), 0.22)).normalized()
    cam.location = tgt + d * 8.0
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    back = K.render_to(path + ".t.png")
    sheet = Image.new("RGB", (front.width * 2, front.height))
    sheet.paste(front, (0, 0))
    sheet.paste(back, (front.width, 0))
    sheet.save(path)


def beside(body, objs, others, path):
    """The comparison board: today's kit (label=png with {v} for przod / tyl, from tools/icons/outfit_icons.py), this
    outfit, another outfit of the class (label=GLB on the same body), from the front and from the back."""
    cam = K.setup_scene((520, 640), 28)
    cam.data.ortho_scale = 6.3
    head = body.parts["Head"]

    def views():
        out = []
        for yaw in (-30.0, 150.0):
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
            cam.location = Vector((0, 0, 0.65)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            out.append(K.render_to(path + ".t.png"))
        return out
    cols = [("Straz Switu (nowy)", views())]
    for item in others:
        name, src = item.split("=", 1)
        if src.endswith(".png"):
            ims = []
            for v, ref in zip(("przod", "tyl"), cols[0][1]):
                im = Image.open(src.replace("{v}", v)).convert("RGBA")
                im = im.crop(im.getbbox())
                k = 0.80 * ref.height / im.height
                im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
                bg = Image.new("RGB", ref.size, ref.getpixel((5, 5)))
                bg.paste(im, ((bg.width - im.width) // 2, int(0.90 * bg.height) - im.height), im)
                ims.append(bg)
        else:
            shown = [ob for ob in list(body.parts.values()) + objs if ob is not head]
            for ob in shown:
                ob.hide_render = True
            had = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=src)
            new = [ob for ob in bpy.data.objects if ob not in had]
            for ob in new:
                if ob.type == "MESH" and ob.name.startswith("Icosphere"):
                    ob.hide_render = True
            ims = views()
            for ob in new:
                bpy.data.objects.remove(ob, do_unlink=True)
            for ob in shown:
                ob.hide_render = False
        cols.append((name, ims))
    cols.insert(0, cols.pop(1))
    w, h = cols[0][1][0].size
    sheet = Image.new("RGB", (w * len(cols), h * 2 + 34), (34, 38, 48))
    for i, (name, ims) in enumerate(cols):
        ImageDraw.Draw(sheet).text((i * w + 10, 10), name, fill=(230, 226, 214))
        for j, im in enumerate(ims):
            sheet.paste(im, (i * w, 34 + j * h))
    sheet.save(path)


def hair_weapon(body, objs, path):
    """Room for long hair and a weapon: plain solids of the game's sizes (Data/WeaponLooks: mace 2.65, staff 5.8 studs)
    behind the outfit, seen from the back and the side; returns how many triangles of each layer they cut."""
    dg = bpy.context.evaluated_depsgraph_get()
    trees = {}
    for ob in objs:
        me = ob.evaluated_get(dg).to_mesh()
        trees[ob.name] = K.BVHTree.FromPolygons([ob.matrix_world @ v.co for v in me.vertices],
                                                [tuple(p.vertices) for p in me.polygons])
        ob.evaluated_get(dg).to_mesh_clear()

    def back(x, z, r=0.10):
        """How far back the clothes reach round (x, z)."""
        ys = [h[0].y for t in trees.values() for dx in (-r, 0, r) for dz in (-r, 0, r)
              for h in [t.ray_cast(Vector((x + dx, 3, z + dz)), Vector((0, -1, 0)), 3.0)] if h[0] is not None]
        return max(ys, default=0.45)

    def solid(name, v, f, col, rough=0.7, metal=0.0):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(q) for q in v], [], f)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*[c ** 2.2 for c in P.hexf(col)], 1)
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        for q in me.polygons:
            q.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(40))
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def grid(rows, closed=True):
        C = len(rows[0])
        f = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i)
             for j in range(len(rows) - 1) for i in range(C)]
        return [q for r in rows for q in r], f + [tuple(range(C)), tuple(range((len(rows) - 1) * C, len(rows) * C))]
    head = body.parts["Head"]
    pts = [head.matrix_world @ v.co for v in head.data.vertices]
    top, wx, wy = max(q.z for q in pts), max(q.x for q in pts), max(q.y for q in pts)
    hair = []
    cap = [G.ring(Vector((0, 0.10, z)), wx * k + 0.07, wy * k + 0.03, 4.0, 24)
           for z, k in ((top - 0.42, 1.0), (top - 0.18, 1.0), (top + 0.02, 0.92), (top + 0.09, 0.70))]
    hair.append(solid("hair_cap", *grid(cap), "#5B3B26"))
    tail = []
    for z in (0.98, 1.10, 1.30, 1.50, 1.70, 1.90, 2.15, 2.45, top - 0.10):
        half = interp(z, [0.98, 1.10, 1.6, 2.1, top], [0.20, 0.34, 0.46, wx + 0.02, wx + 0.04])
        y0 = max([back(x, z) for x in (-half * 0.7, 0.0, half * 0.7)] + [wy - 0.02 if z > 1.95 else 0.0]) + 0.015
        th = 0.13 if z > 1.05 else 0.06
        tail.append(G.ring(Vector((0, y0 + th, z)), half, th, 3.0, 20))
    hair.append(solid("hair_long", *grid(tail), "#5B3B26"))

    def weapon(name, length, tilt, zc, parts):
        """parts = (from, to along the shaft, radius, sides, colour, metal); lies on whatever is the farthest back."""
        d = Vector((math.sin(math.radians(tilt)), 0, math.cos(math.radians(tilt))))
        y, big = 0.0, max(p[2] for p in parts)
        for k in range(25):
            q = Vector((0, 0, zc)) + d * (k / 24 - 0.5) * length
            y = max(y, back(q.x, q.z, 0.06) if q.z < 1.95 else 0.0)
            if (k / 24) * length > parts[-1][0] - 0.65:
                y = max(y, (back(q.x, q.z, big) if q.z < 1.95 else 0.0) + big - 0.06)
        c = Vector((0, y + 0.075, zc)) - d * length / 2
        return [solid(f"{name}_{k}", *grid(G.lathe(c, d, [(r * 0.8, a), (r, a + 0.03), (r, b - 0.03), (r * 0.8, b)], n)),
                      col, 0.4 if metal else 0.7, metal) for k, (a, b, r, n, col, metal) in enumerate(parts)]
    mace = weapon("mace", 2.65, 38.0, 0.62, [(0.0, 2.1, 0.055, 8, "#5A3F2A", 0.0), (0.0, 0.10, 0.085, 8, "#8C9298", 1.0),
                                             (1.95, 2.55, 0.20, 6, "#8C9298", 1.0), (2.50, 2.65, 0.09, 6, "#8C9298", 1.0)])
    staff = weapon("staff", 5.8, 28.0, 0.75, [(0.0, 5.45, 0.06, 8, "#6B4A2C", 0.0), (5.30, 5.80, 0.16, 8, "#B08A4A", 1.0)])
    cuts = {}
    for ob in hair + mace + staff:
        t = K.BVHTree.FromPolygons([v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])
        for nm, tr in trees.items():
            n = len(t.overlap(tr))
            if n:
                cuts[f"{ob.name}x{nm}"] = n
    print("  HAIR/WEAPON", cuts)
    cam = K.setup_scene((420, 620), 28)
    cam.data.ortho_scale = 6.9
    ims = []
    for text, shown, hidden in (("buzdygan 2,65 + dlugie wlosy", mace, staff), ("kostur 5,8 + dlugie wlosy", staff, mace)):
        for ob in shown + hidden:
            ob.hide_render = ob in hidden
        for name, yaw in (("tyl", 180.0), ("bok", 90.0)):
            y = math.radians(yaw)
            d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
            cam.location = Vector((0, 0, 0.65)) + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            ims.append(K.label(K.render_to(path + ".t.png"), f"{name}: {text}"))
    w, h = ims[0].size
    sheet = Image.new("RGB", (w * 4, h))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * w, 0))
    sheet.save(path)
    for ob in hair + mace + staff + [q for q in bpy.data.objects if q.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(ob, do_unlink=True)
    return cuts
