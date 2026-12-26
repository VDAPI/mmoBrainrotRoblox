"""The richer mount gear kit (postac.kon_zbroja, 2026-12-23): gear painted like the outfits of tools/postac/stroje.

The old kit (mglib.py + parts.py) tiles procedural swatches over smart-projected parts. Here every part is a Piece (a
grid of points or a small solid) of the outfits' kit with its own rectangle in one 1024 atlas, painted at true size
(seams, rivets, scratches, soot, shade in the gaps), an AO bake on top and a normal map from the painted relief. What
the game needs stays as it was: one skinned mesh `gear_<cosmetic id>` with the mount's own bones (names and rest frames
of Assets.Mounts.<mount>), written by mglib.write_glb.

A kit file (kon_pogromca.py) gives a list of pieces and a dict of styles; this module does the rest: surfaces of the
mount (Shell), pieces with rolled edges, weights, atlas, checks in the game's own gaits (qa_ride.luau), the rider and
the renders. Points are Roblox model space of the mount (studs, +Y up, head toward -Z), like mglib.

Needs bpy, numpy, pillow and scipy (MG_LIBS = an extra folder with scipy when the venv lacks it)."""

import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if os.environ.get("MG_LIBS"):
    sys.path.append(os.environ["MG_LIBS"])
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "postac", "stroje"))

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import mglib as MG  # noqa: E402
import zelazny_lord as ZL  # noqa: E402  (the outfits' painter layers)
import zelazny_lord_geo as G  # noqa: E402
import zelazny_lord_kit as K  # noqa: E402
import zelazny_lord_paint as P  # noqa: E402

ATLAS = K.ATLAS
rb, br = MG.rb, MG.br
LUNE = os.environ.get("LUNE", "lune")


def V(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def vec(p):
    q = rb(p)
    return Vector((float(q[0]), float(q[1]), float(q[2])))


def smooth(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------------------- pieces
class Set:
    """The pieces of one gear set over a mount."""

    def __init__(self, mount):
        self.m = MG.Mount(mount)
        self.pieces = []
        self.binds = {}
        self.parts = {}

    def add(self, p, bind, part):
        self.binds[id(p)] = bind
        self.parts[id(p)] = part
        p.part = part
        self.pieces.append(p)
        return p

    def grid(self, name, pts, slot, style, bind, part, closed=False, inside=None, uv="trap", share=None, fold=None,
             caps=(None, None), dens=1.0, lining=None):
        rows = [[vec(q) for q in row] for row in np.asarray(pts, float)]
        p = G.Piece(name, part, slot, style, "x", rows=rows, closed=closed, uvmode=uv, share=share, fold=fold,
                    inside=None if inside is None else vec(inside), double=lining,
                    caps=tuple(None if c is None else vec(c) for c in caps))
        p.dens = dens
        return self.add(p, bind, part)

    def solid(self, name, verts, faces, slot, style, bind, part, inside=None, share=None, dens=1.0):
        p = G.Piece(name, part, slot, style, "x", verts=[vec(v) for v in verts], faces=faces, share=share,
                    inside=None if inside is None else vec(inside))
        p.dens = dens
        return self.add(p, bind, part)

    def plate(self, name, pts, slot, style, bind, part, out, thick=0.045, roll=0.0, sides="tblr", **kw):
        """A plate, strap or hide from a surface grid: its open edges turn in by `thick` (a real edge without a second
        skin); `roll` lifts the border outward first (a rolled rim). `out`: outward normals per point."""
        P0 = np.asarray(pts, float).copy()
        N = np.broadcast_to(np.asarray(out, float), P0.shape).copy()
        turned = np.zeros(P0.shape[:2], bool)  # the points of the turned-in edge (`settle` must not count them)
        if roll:
            for s, sl in (("b", np.s_[0]), ("t", np.s_[-1])):
                if s in sides:
                    P0[sl] += N[sl] * roll
            for s, sl in (("l", np.s_[:, 0]), ("r", np.s_[:, -1])):
                if s in sides:
                    P0[sl] += N[sl] * roll
        inn = P0 - N * (thick + roll)
        if "b" in sides:
            P0 = np.concatenate([inn[:1], P0])
            turned = np.pad(turned, ((1, 0), (0, 0)), constant_values=True)
            inn = np.concatenate([inn[:1], inn])
        if "t" in sides:
            P0 = np.concatenate([P0, inn[-1:]])
            turned = np.pad(turned, ((0, 1), (0, 0)), constant_values=True)
            inn = np.concatenate([inn, inn[-1:]])
        if "l" in sides:
            P0 = np.concatenate([inn[:, :1], P0], 1)
            turned = np.pad(turned, ((0, 0), (1, 0)), constant_values=True)
            inn = np.concatenate([inn[:, :1], inn], 1)
        if "r" in sides:
            P0 = np.concatenate([P0, inn[:, -1:]], 1)
            turned = np.pad(turned, ((0, 0), (0, 1)), constant_values=True)
        # the faces look along the normals: a point well inside the middle
        mid = np.asarray(pts, float).reshape(-1, 3).mean(0) - unit(N.reshape(-1, 3).mean(0)) * 6.0
        p = self.grid(name, P0, slot, style, bind, part, inside=kw.pop("inside", mid), **kw)
        p.turned = turned.ravel()
        return p

    def tube(self, name, path, radius, slot, style, bind, part, sides=5, closed_path=False, cap=True, **kw):
        pts = [vec(p) for p in path]
        rows = G.tube_rows(pts, radius if callable(radius) else float(radius), sides, closed_path=closed_path)
        p = G.Piece(name, part, slot, style, "x", rows=rows, closed=True, uvmode="norm", share=kw.get("share"),
                    caps=(pts[0], pts[-1]) if cap and not closed_path else (None, None))
        p.dens = kw.get("dens", 1.0)
        # a tube bends: its faces are oriented by their own ring's centre
        p.tube_path = pts
        return self.add(p, bind, part)


def tris_of(p):
    if p.kind == "solid":
        return sum(len(f) - 2 for f in p.faces)
    R, C = len(p.rows), len(p.rows[0])
    s = C if p.closed else C - 1
    n = (R - 1) * s * 2 + sum(s for c in p.caps if c is not None)
    return n * 2 + (4 * s if p.double else 0) if p.double else n


# ---------------------------------------------------------------------------------------------------------- weights
def surface_bind(st, mask, k=10, soft=None):
    """The skin right under a piece moves it (hide, cloth): what the horse does the gear does, so it never cuts in."""
    key = "sb%d" % id(mask)

    def f(pos):
        return st.m.weights_for(pos, key, mask, k=k)
    f.keep = mask
    return f


def point_bind(st, at, mask, k=24):
    """A rigid part: every point takes the weights of the body round `at`."""
    key = "pb%d" % id(mask)

    def f(pos):
        return np.repeat(st.m.weights_for(np.asarray([at], float), key, mask, k=k), len(pos), 0)
    f.keep = mask
    return f


def bone_bind(st, bone):
    j = st.m.em_bones.index("tripo::" + bone if "tripo::" + bone in st.m.em_bones else bone)

    def f(pos):
        w = np.zeros((len(pos), len(st.m.em_bones)))
        w[:, j] = 1
        return w
    return f


# ---------------------------------------------------------------------------------------------------------- geometry out
def corner_mesh(p):
    """(verts, faces, uvs) of a piece in Blender axes; a bent tube is oriented ring by ring."""
    v, f, uv, _ = G.build_piece(p, ATLAS, {s: i for i, s in enumerate(K.SLOTS)})
    path = getattr(p, "tube_path", None)
    if path:
        nf, nu = [], []
        A = np.array([tuple(q) for q in path])
        for face, u in zip(f, uv):
            n = G.face_normal(v, face)
            c = sum((v[i] for i in face), Vector()) / len(face)
            q = A[np.argmin(((A - np.array(tuple(c))) ** 2).sum(1))]
            d = c - Vector(q)
            flip = len(face) == 4 and n.dot(d) < 0
            nf.append(tuple(reversed(face)) if flip else face)
            nu.append(list(reversed(u)) if flip else u)
        f, uv = nf, nu
    return v, f, uv


class Baked:
    """All pieces as one object `gear` plus the arrays the exporter needs."""

    def __init__(self, st, name):
        self.st, self.name = st, name
        verts, faces, uvs, W, smooth_, slots = [], [], [], [], [], []
        self.span = {}
        self.tris = {}
        self.turned, self.piece = [], []  # per vertex: on a turned-in edge; the index of its piece
        for p in st.pieces:
            v, f, uv = corner_mesh(p)
            b = len(verts)
            pos = br(np.array([tuple(q) for q in v]))
            W.append(st.binds[id(p)](pos))
            t = getattr(p, "turned", np.zeros(0, bool))
            self.turned.append(np.concatenate([t, np.zeros(len(v) - len(t), bool)]))
            self.piece.append(np.full(len(v), len(self.piece)))
            verts.extend(v)
            faces.extend(tuple(b + i for i in q) for q in f)
            uvs.extend(uv)
            slots.extend([K.SLOTS.index(p.slot)] * len(f))
            smooth_.extend([not getattr(p, "flat", False)] * len(f))
            self.span.setdefault(p.part, []).append((b, b + len(v), p.name))
            self.tris[p.part] = self.tris.get(p.part, 0) + sum(len(q) - 2 for q in f)
        self.W = np.vstack(W)
        self.turned, self.piece = np.concatenate(self.turned), np.concatenate(self.piece)
        # the gear takes at most 4 bones a vertex, as exported
        idx = np.argsort(-self.W, 1)[:, :4]
        w = np.take_along_axis(self.W, idx, 1)
        w[w < 0.02] = 0
        w /= w.sum(1, keepdims=True)
        self.W = np.zeros_like(self.W)
        np.put_along_axis(self.W, idx, w, 1)
        self.rest = br(np.array([tuple(q) for q in verts]))
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(q) for q in verts], [], faces)
        me.update()
        lay = me.uv_layers.new(name="UVMap")
        lay.data.foreach_set("uv", np.array([c for u in uvs for c in u], np.float32).ravel())
        me.polygons.foreach_set("use_smooth", smooth_)
        at = me.attributes.new("slot", "INT", "FACE")
        at.data.foreach_set("value", slots)
        two = np.array([float(getattr(p, "two_sided", False)) for p in st.pieces], np.float32)[self.piece]
        me.attributes.new("two_sided", "FLOAT", "POINT").data.foreach_set("value", two)
        self.sharpen(me)
        self.ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(self.ob)

    def sharpen(self, me):
        """Hard edges where the surface breaks by more than 42 degrees; not on pieces marked `soft` (wire of few sides)."""
        me.set_sharp_from_angle(angle=math.radians(42))
        soft = np.array([getattr(p, "soft", False) for p in self.st.pieces])[self.piece]
        if soft.any() and "sharp_edge" in me.attributes:
            e = np.zeros(len(me.edges) * 2, int)
            me.edges.foreach_get("vertices", e)
            v = np.zeros(len(me.edges), bool)
            me.attributes["sharp_edge"].data.foreach_get("value", v)
            me.attributes["sharp_edge"].data.foreach_set("value", v & ~soft[e[::2]])

    def total(self):
        return sum(self.tris.values())

    def export(self, path, pngs):
        m = self.st.m
        dg = bpy.context.evaluated_depsgraph_get()
        me = self.ob.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        nl = len(me.loops)
        lv = np.zeros(nl, int)
        me.loops.foreach_get("vertex_index", lv)
        ln = np.zeros(nl * 3)
        me.corner_normals.foreach_get("vector", ln)
        uv = np.zeros(nl * 2)
        me.uv_layers[0].data.foreach_get("uv", uv)
        tri = np.zeros(len(me.loop_triangles) * 3, int)
        me.loop_triangles.foreach_get("loops", tri)
        pos, nrm, uv, tri = self.rest[lv], br(ln.reshape(-1, 3)), uv.reshape(-1, 2), tri.reshape(-1, 3)
        area = np.linalg.norm(np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]]), axis=1)
        tri = tri[area > 1e-9]  # (collapsed quads at tips)
        key = np.round(np.hstack([pos * 4000, nrm * 60, uv * 4096])).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        order = [b["name"] for b in m.d["bones"]]
        j, w = MG.top4(m, self.W[lv][first], order)
        MG.write_glb(path, m, pos[first], nrm[first], uv[first], j, w, inv.ravel()[tri], pngs,
                     self.name)  # (the name the game looks for, whatever version the file's name carries)
        return len(tri), len(first)


# ---------------------------------------------------------------------------------------------------------- textures
def texture(st, baked, styles, out, tag, ao=16, extra=None):
    """Atlas, normal and MR (G roughness, B metalness) at ATLAS px; returns the three paths and the density."""
    dens = st.density
    K.CFG["bg"] = "#3A3C40"
    col, hgt = K.paint_atlas(st.pieces, styles, dens)
    ao_img = K.to_image("ao", np.ones((ATLAS, ATLAS, 3), np.float32), "Non-Color")
    mat = bpy.data.materials.new("bake")
    mat.use_nodes = True
    t = mat.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = ao_img
    mat.node_tree.nodes.active = t
    baked.ob.data.materials.clear()
    baked.ob.data.materials.append(mat)
    K.bake_ao([baked.ob], ao_img, ao)
    shade = K.read_image(ao_img)[..., 0].copy()
    # shared rectangles (scales, rivets) are hit by every copy: they carry painted shade only
    for p in st.pieces:
        if p.share or getattr(p, "no_ao", False):
            x, y, w, h = p.rect
            shade[max(0, y - 6):y + h + 6, max(0, x - 6):x + w + 6] = 1.0
    shade = K.blur(shade.astype(np.float32), 1.0)
    col = col * (0.42 + 0.58 * np.clip(shade, 0, 1) ** 1.1)[..., None]
    K.PROP_SIZE = ATLAS
    mr, _ = K.property_maps(st.pieces, [])
    lum = col.mean(2)
    lo = K.blur(lum, 9.0)
    lum0 = lum / (0.42 + 0.58 * np.clip(shade, 0, 1) ** 1.1)
    # soot eats the shine: near-black on metal is a matt crust, not dark chrome; the pale lip of a scale is polished
    soot = (1 - smooth(0.10, 0.20, K.blur(lum0, 2.0))) * (mr[..., 2] > 0.3)
    horn = np.zeros_like(lum)
    for p in st.pieces:
        if p.slot == "scale":
            x, y, w, h = p.rect
            horn[y:y + h, x:x + w] = 1.0
    rough = np.clip(mr[..., 1] + np.clip((lo - lum) * 0.9, -0.08, 0.18) + 0.10 * (1 - shade), 0.2, 1.0)
    rough = rough + (0.96 - rough) * soot
    rough = np.where(horn > 0, np.clip(0.72 - 0.46 * smooth(0.28, 0.50, lum0), 0.2, 1), rough)
    metal = mr[..., 2] * np.clip(0.55 + lum * 1.2, 0.35, 1.0) * (1 - 0.92 * soot)
    mr = np.stack([np.zeros_like(rough), rough, metal], -1)
    nrm = K.normal_map(hgt, 5.0)
    paths = []
    for key, arr in (("atlas", col), ("normal", nrm), ("mr", mr)):
        f = os.path.join(out, f"{tag}_{key}.png")
        Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(f)
        paths.append(f)
    return paths


def pbr(name, paths, roblox=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    im = []
    for f, cs in zip(paths, ("sRGB", "Non-Color", "Non-Color")):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(f)
        t.image.colorspace_settings.name = cs
        im.append(t)
    nt.links.new(im[0].outputs[0], b.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(im[1].outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(im[2].outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    glow = paths[0].replace("_atlas", "_emisja")
    if glow != paths[0] and os.path.exists(glow):  # colour x mask, as SurfaceAppearance.EmissiveMaskContent does it
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(glow)
        t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(im[0].outputs[0], b.inputs["Emission Color"])
        nt.links.new(t.outputs[0], b.inputs["Emission Strength"])
    m.use_backface_culling = True  # Roblox draws front faces only
    # Cycles ignores the flag: a back face is made clear, so a hole shows in the renders as it would in the game
    geo, tr, mix = (nt.nodes.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeBsdfTransparent",
                                              "ShaderNodeMixShader"))
    # (but it still throws a shadow: without it a scale shades its neighbour only with its turned-in lip, in black slivers)
    ray, cut = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath")
    cut.operation = "SUBTRACT"
    cut.use_clamp = True
    nt.links.new(geo.outputs["Backfacing"], cut.inputs[0])
    nt.links.new(ray.outputs["Is Shadow Ray"], cut.inputs[1])
    # (a piece with an inner side of its own, `two_sided`, stays solid: its back face stands for that side, 0.008 behind it,
    # which Cycles paints black through the clear face)
    two, one = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMath")
    two.attribute_name, one.operation, one.use_clamp = "two_sided", "SUBTRACT", True
    nt.links.new(cut.outputs[0], one.inputs[0])
    nt.links.new(two.outputs["Fac"], one.inputs[1])
    nt.links.new(one.outputs[0], mix.inputs[0])
    nt.links.new(b.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


# ---------------------------------------------------------------------------------------------------------- motion
def gait_frames(m, style, speed, warm, count, step, tmp):
    """Frames of the game's own QuadMotion for this mount (qa_ride.luau through lune)."""
    names = {b["name"] for b in m.d["bones"]}
    rig = os.path.join(tmp, m.name + "_rig.json")
    json.dump({"bones": [{"name": b["name"], "parent": b["parent"] if b["parent"] in names else None,
                          "pos": b["world"][:3, 3].tolist(), "rest": MG._orth(b["world"][:3, :3]).ravel().tolist()}
                         for b in m.d["bones"]]}, open(rig, "w"))
    root = os.path.join(HERE, "..", "..")
    r = subprocess.run([LUNE, "run", "tools/mountgear/qa_ride.luau", rig, m.name, style, str(speed), str(warm),
                        str(count), str(step)], cwd=root, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)["frames"]


def pose_points(m, frame, pts, W):
    """Linear blend skinning in the mount's model space."""
    out = np.zeros_like(pts)
    rest = {b["name"]: b["world"][:3, 3] for b in m.d["bones"]}
    for j, name in enumerate(m.em_bones):
        w = W[:, j]
        if w.max() <= 0:
            continue
        e = frame["bones"].get(name)
        R, t = (np.eye(3), rest[name]) if e is None else (np.array(e["w"]).reshape(3, 3), np.array(e["p"]))
        out += w[:, None] * ((pts - rest[name]) @ R.T + t)
    return out


def set_points(ob, pts):
    ob.data.vertices.foreach_set("co", rb(pts).astype(np.float32).ravel())
    ob.data.update()


# ---------------------------------------------------------------------------------------------------------- clipping
def parity_inside(bvh, q, eps=1e-5):
    n = 0
    for d in (Vector((0.31, 0.17, 0.93)), Vector((-0.72, 0.55, 0.42)), Vector((0.15, -0.88, 0.45))):
        d = d.normalized()
        o, c = q.copy(), 0
        while c < 40:
            hit = bvh.ray_cast(o, d)
            if hit[0] is None:
                break
            c += 1
            o = hit[0] + d * eps
        n += c % 2
    return n >= 2


class Clash:
    """Where the mount comes out through its gear. Samples are the vertices, edge middles and face centres of the body
    parts in `mask`. A sample is a clash when a gear face lies under it (looking the same way, within `reach`) and it
    can be seen from outside. A gear face that belongs to a plate's turned-in edge goes into the coat on purpose: such hits are
    only the skin beside the plate and are counted apart ("edge")."""

    def __init__(self, m, baked, mask, skip=()):
        F = m.faces[mask[m.faces].all(1)]
        e = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
        v = np.unique(F)
        self.idx = np.vstack([np.repeat(v[:, None], 3, 1), np.stack([e[:, 0], e[:, 1], e[:, 0]], 1), F])
        self.w = np.vstack([np.tile([1.0, 0, 0], (len(v), 1)), np.tile([0.5, 0.5, 0], (len(e), 1)), np.full((len(F), 3), 1 / 3)])
        self.m, self.b, self.mask = m, baked, mask
        me = baked.ob.data
        me.calc_loop_triangles()
        tri = np.zeros(len(me.loop_triangles) * 3, int)
        me.loop_triangles.foreach_get("vertices", tri)
        tri = tri.reshape(-1, 3)
        part = np.array([p.part for p in baked.st.pieces])[baked.piece[tri[:, 0]]]
        self.tri = tri[~np.isin(part, skip)]
        self.part = part[~np.isin(part, skip)]
        self.edge = baked.turned[self.tri].any(1)

    def body(self, frame):
        m = self.m
        return m.pos if frame is None else pose_points(m, frame, m.pos, m.W)

    @staticmethod
    def seen(gear, own, o, d, far=2.0):
        """Can a camera anywhere outside see the point? Nine ways out over its surface, stopped by gear and body."""
        a = d.orthogonal().normalized()
        b = d.cross(a)
        o = o + d * 0.004
        for u, v in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (0.6, 0.6), (-0.6, 0.6), (0.6, -0.6), (-0.6, -0.6)):
            w = (d + a * u + b * v).normalized()
            if gear.ray_cast(o, w, far)[0] is None and own.ray_cast(o, w, far)[0] is None:
                return True
        return False

    def find(self, frame, gear=None, reach=0.30, eps=0.004):
        """[(sample, depth, gear triangle, outward normal, edge?)] in one pose; `gear` = posed gear points."""
        m = self.m
        P = self.body(frame)
        if gear is None:
            gear = self.b.rest if frame is None else pose_points(m, frame, self.b.rest, self.b.W)
        f = m.faces
        fn = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
        n = np.zeros_like(P)
        for k in range(3):
            np.add.at(n, f[:, k], fn)
        # (the mount's hard edges are split points: share their normals)
        q = (P[self.idx] * self.w[..., None]).sum(1)
        nn = unit((unit(n)[self.idx] * self.w[..., None]).sum(1))
        lo, hi = gear.min(0) - 0.1, gear.max(0) + 0.1
        bv = BVHTree.FromPolygons([Vector(x) for x in gear.tolist()], self.tri.tolist())
        own = BVHTree.FromPolygons([Vector(x) for x in P.tolist()], f.tolist())
        out = []
        for i in np.nonzero(((q > lo) & (q < hi)).all(1))[0]:
            o, d = Vector(q[i].tolist()), Vector(nn[i].tolist())
            hit = bv.ray_cast(o, -d, reach)
            if hit[0] is None or hit[3] < eps or hit[1].dot(d) < 0.35:
                continue
            if not self.seen(bv, own, o, d):
                continue
            out.append((int(i), hit[3], hit[2], nn[i], bool(self.edge[hit[2]])))
        return out


def settle(clash, frames, rounds=6, rigid=("scale", "spine", "buckle", "roll", "fang", "sleeve", "tread", "bow"), gap=0.012, most=0.22):
    """Lifts the gear off the coat until no pose of `frames` pushes the coat through it: the face over a clash is moved
    out along the body's normal, its neighbours in the same piece follow (a smooth bulge, not a dent); small rigid
    pieces move whole. Changes baked.rest; run it before the maps are painted."""
    b = clash.b
    start = b.rest.copy()
    names = [p.name for p in b.st.pieces]
    for r in range(rounds):
        mv = {}
        for f in frames:
            for i, d, t, n, edge in clash.find(f):
                if edge:
                    continue
                for v in clash.tri[t]:
                    if d > mv.get(v, (0,))[0]:
                        mv[int(v)] = (d, n)
        if not mv:
            break
        add = np.zeros_like(b.rest)
        size = np.zeros(len(add))
        for v, (d, n) in mv.items():
            s = np.nonzero(b.piece == b.piece[v])[0]
            k = np.ones(len(s))
            if not names[b.piece[v]].startswith(rigid):
                k = np.exp(-(np.linalg.norm(b.rest[s] - b.rest[v], axis=1) / 0.13) ** 2)
            up = (d + gap) * k
            on = up > size[s]
            size[s[on]] = up[on]
            add[s[on]] = n * up[on][:, None]
        b.rest += add
        off = b.rest - start
        ln = np.linalg.norm(off, axis=1)
        b.rest = start + off * np.minimum(1, most / np.maximum(ln, 1e-9))[:, None]
        print("settle", r, "faces", len(mv), "deepest", round(max(d for d, _ in mv.values()), 3))
    set_points(b.ob, b.rest)
    b.sharpen(b.ob.data)


# ---------------------------------------------------------------------------------------------------------- surfaces
class Shell:
    """A smooth surface laid over chosen parts of the mount: rays run in from outside toward `org` + `dirs`, the first
    hit gives the radius; the radii are grown and smoothed but never fall below the body. at(v, u) reads points, an
    `off` lifts them along the ray and n(v, u) gives the outward normal (v, u in 0..1, arrays welcome)."""

    def __init__(self, m, faces, org, dirs, reach=2.6, grow=1, soft=1.0, tight=0.9):
        from scipy.ndimage import gaussian_filter, maximum_filter
        bv = BVHTree.FromPolygons([Vector(q) for q in m.pos.tolist()], [tuple(int(i) for i in f) for f in faces])
        org = np.asarray(org, float)
        d = unit(dirs)
        R = np.full(d.shape[:2], np.nan)
        for j in range(d.shape[0]):
            for i in range(d.shape[1]):
                o, q = org[j, i], d[j, i]
                hit = bv.ray_cast(Vector((o + q * reach).tolist()), Vector((-q).tolist()), reach)
                if hit[0] is not None:
                    R[j, i] = reach - hit[3]
        bad = np.isnan(R)
        if bad.any():
            from scipy.spatial import cKDTree
            good = np.argwhere(~bad)
            R[bad] = R[tuple(good[cKDTree(good).query(np.argwhere(bad))[1]].T)]
        raw = R.copy()
        if grow:
            R = maximum_filter(R, size=2 * grow + 1, mode="nearest")
        R = gaussian_filter(R, soft, mode="nearest")
        R = np.maximum(R, raw * tight + R * (1 - tight))
        R = gaussian_filter(R, 0.6, mode="nearest")
        self.R, self.org, self.d = R, org, d

    def _map(self, A, v, u):
        from scipy.ndimage import map_coordinates
        v, u = np.broadcast_arrays(np.asarray(v, float), np.asarray(u, float))
        c = [np.atleast_1d(np.clip(v, 0, 1) * (A.shape[0] - 1)), np.atleast_1d(np.clip(u, 0, 1) * (A.shape[1] - 1))]
        if A.ndim == 2:
            return map_coordinates(A, c, order=1, mode="nearest").reshape(v.shape)
        return np.stack([map_coordinates(A[..., k], c, order=1, mode="nearest").reshape(v.shape)
                         for k in range(A.shape[2])], -1)

    def at(self, v, u, off=0.0):
        r = self._map(self.R, v, u)
        return self._map(self.org, v, u) + unit(self._map(self.d, v, u)) * (r + off)[..., None]

    def n(self, v, u, e=0.02):
        a = self.at(np.clip(np.asarray(v) + e, 0, 1), u) - self.at(np.clip(np.asarray(v) - e, 0, 1), u)
        b = self.at(v, np.clip(np.asarray(u) + e, 0, 1)) - self.at(v, np.clip(np.asarray(u) - e, 0, 1))
        n = unit(np.cross(a, b))
        d = unit(self._map(self.d, v, u))
        s = np.sign((n * d).sum(-1, keepdims=True))
        return unit(n * np.where(s == 0, 1, s) + d * 0.15)


def grid_normals(P, toward):
    """Normals of a point grid (rows, cols, 3), all turned to the side of `toward`."""
    a, b = np.gradient(P, axis=0), np.gradient(P, axis=1)
    n = unit(np.cross(a, b))
    s = np.sign((n * unit(toward)).sum(-1).mean()) or 1.0
    return n * s


def face_mask(m, vmask):
    return m.faces[vmask[m.faces].all(1)]


def components(m):
    """A label per vertex: the mount's loose parts (tack, stirrups, reins) by connection."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    u, inv = np.unique(np.round(m.pos * 500).astype(int), axis=0, return_inverse=True)
    g = inv.ravel()[m.faces]
    e = np.vstack([g[:, [0, 1]], g[:, [1, 2]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(u),) * 2), directed=False)
    return lab[inv.ravel()]


# ---------------------------------------------------------------------------------------------------------- painter layers
def lay_dents(n=6, seed=1, size=(0.05, 0.13), amount=0.20):
    """Dents: a shaded hollow lit on its lower rim, pressed into the relief."""
    def f(cv):
        r = np.random.default_rng(seed)
        for _ in range(n):
            su, sv = r.uniform(-cv.W * 0.42, cv.W * 0.42), r.uniform(cv.H * 0.12, cv.H * 0.88)
            a, b, w = r.uniform(*size), r.uniform(*size) * 0.7, r.uniform(0, math.pi)
            x, y = cv.su - su, cv.sv - sv
            p, q = (x * math.cos(w) + y * math.sin(w)) / a, (-x * math.sin(w) + y * math.cos(w)) / b
            d2 = p * p + q * q
            g = np.exp(-d2 * 1.6)
            cv.mul(1 - amount * g * (0.5 + 0.9 * np.clip(y / b, -1, 1)))
            cv.hgt = cv.hgt - 0.9 * g
    return f


def lay_soot(spots, seed=1, col="#17140F", temper=True):
    """Burnt by dragon fire: (su fraction, sv fraction, radius studs, strength) tongues of soot with an uneven edge and,
    on steel, a thin straw / blue temper line round them."""
    def f(cv):
        rg = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), rg) + 0.5 * P.value_noise(cv.h, cv.w,
                                                                                      max(3, cv.ppu * 0.035), rg)
        k = np.zeros_like(cv.su)
        for a, b, rad, s in spots:
            d = np.hypot(cv.su - a * cv.W / 2, (cv.sv - b * cv.H) * 0.8) / rad + n * 0.32
            k = np.maximum(k, s * (1 - nss(0.35, 1.0, d)))
            if temper:
                ring = np.exp(-((d - 1.02) / 0.10) ** 2) * s
                ring2 = np.exp(-((d - 1.22) / 0.10) ** 2) * s
                cv.img = mix(cv.img, "#7A5A32", ring * 0.22)
                cv.img = mix(cv.img, "#465A7C", ring2 * 0.14)
        cv.img = mix(cv.img, col, k * 0.86)
    return f


nss = ZL.nss


def mix(img, col, k):
    c = P.hexf(col) if isinstance(col, str) else col
    k = np.clip(k, 0, 1)[..., None]
    return img * (1 - k) + c[None, None, :] * k


def scale_cells(su, sv, w, h):
    """A field of overlapping scales, tips toward -sv: per texel the local coords of the scale on top: (a across
    -1..1, b 0 tip .. 1 root, cell id)."""
    best = None
    for k in (0, 1):  # the row above covers the one under it: look from the top row down
        row = np.floor(sv / h) + 2 - k
        cx = su / w - 0.5 * np.mod(row, 2)
        col = np.round(cx)
        a = (cx - col) * 2
        # the scale of `row` hangs from (row) down to (row - 1.25): its outline narrows to the tip
        t = np.clip((row * h - sv) / (1.3 * h), 0, 1)
        half = np.sqrt(np.clip(1 - np.clip((t - 0.35) / 0.65, 0, 1) ** 1.7, 0, 1))
        inside = (np.abs(a) <= half) & (t <= 1)
        cur = (a, 1 - t, row * 131 + col * 17, half, inside)
        best = cur if best is None else tuple(np.where(best[4], x, y) if i < 4 else (best[4] | y)
                                              for i, (x, y) in enumerate(zip(best, cur)))
    return best


def lay_scales(region, w=0.15, h=0.12, cols=("#1E3A32", "#2B4A3F", "#243B3A"), rim="#5F8A74", frame="#A9B0B6", fw=0.018,
               seed=1):
    """Dragon scale let into the steel: inside `region`(cv) -> signed distance in studs (> 0 inside) the plate is cut
    out and a field of scales lies a little deeper, held by a bright riveted frame."""
    def f(cv):
        d = region(cv)
        a, b, cid, half, _ = scale_cells(cv.su, cv.sv, w, h)
        r = np.modf(np.abs(np.sin(cid * 12.9898 + seed) * 43758.5453))[0]
        c = np.array([P.hexf(x) for x in cols])[np.clip((r * len(cols)).astype(int), 0, len(cols) - 1)]
        edge = np.exp(-((half - np.abs(a)) / 0.16) ** 2) * (b < 0.75)
        tip = np.exp(-(b / 0.16) ** 2)
        shade = 0.52 + 0.85 * (1 - b) ** 1.2 - 0.12 * np.abs(a)
        img = c * shade[..., None]
        img = mix(img, rim, np.clip(edge * 0.55 + tip * 0.35, 0, 0.8))
        img = img * (1 + 0.28 * np.exp(-(a / 0.12) ** 2) * (b < 0.8))[..., None]
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), np.random.default_rng(seed))
        img = img * (1 + 0.10 * n)[..., None]
        k = d > 0
        sh = np.exp(-np.clip(d, 0, None) / 0.03)
        img = img * (1 - 0.6 * sh)[..., None]
        cv.img = np.where(k[..., None], img, cv.img)
        rel = 0.55 * (1 - b) - 0.5 + 0.2 * np.exp(-(a / 0.15) ** 2) - 0.5 * (np.abs(a) > half - 0.10)
        cv.hgt = np.where(k, rel, cv.hgt)
        fr = (np.abs(d + fw / 2) < fw / 2)
        cv.img = np.where(fr[..., None], P.hexf(frame)[None, None, :] * (0.8 + 0.4 * np.sin(np.clip(-d / fw, 0, 1)
                                                                                         * math.pi))[..., None], cv.img)
        cv.hgt = np.where(fr, 0.8, cv.hgt)
        cv.mul(1 - 0.4 * np.exp(-((d + fw + 0.008) / 0.008) ** 2))
    return f


def box_region(x0, x1, y0, y1, r=0.05):
    """Fractions of the canvas (x -1..1, y 0..1) with rounded corners -> signed distance."""
    def f(cv):
        cx, cy = (x0 + x1) / 4 * cv.W, (y0 + y1) / 2 * cv.H
        hx, hy = (x1 - x0) / 4 * cv.W - r, (y1 - y0) / 2 * cv.H - r
        qx, qy = np.abs(cv.su - cx) - hx, np.abs(cv.sv - cy) - hy
        return -(np.hypot(np.clip(qx, 0, None), np.clip(qy, 0, None)) + np.minimum(np.maximum(qx, qy), 0) - r)
    return f


def inset_region(m):
    """The whole piece less a margin (studs) from its true edges."""
    def f(cv):
        d = np.minimum(cv.sv, cv.H - cv.sv)
        return np.minimum(d, cv.edge) - m
    return f


def lay_stitches(offsets=(0.04,), sides=True, ends=True, col="#8F774F", seed=2):
    """Saddler's stitches along the edges: a pressed groove, slanted waxed threads with a shadow, a few missing."""
    def f(cv):
        d = cv.edge if sides and not cv.closed else np.full_like(cv.sv, 9.0)
        if ends:
            d = np.minimum(d, np.minimum(cv.sv, cv.H - cv.sv))
        for o in offsets:
            g = np.exp(-((d - o) / 0.008) ** 2)
            along = np.where(np.minimum(cv.sv, cv.H - cv.sv) < cv.edge, cv.su, cv.sv) if sides else cv.su
            ph = np.modf(along / 0.045 + 100 + (d - o) * 14)[0]
            r = np.sin(np.floor(along / 0.045) * 12.99 + seed) * 437.58
            on = (ph > 0.22) & (ph < 0.80) & (r - np.floor(r) > 0.05)
            cv.mul(1 - 0.35 * g)
            cv.img = mix(cv.img, col, g * on * 0.9)
            cv.hgt = cv.hgt - 0.35 * g + 0.8 * g * on
    return f


def lay_rub(amount=0.35, col="#8A6A48", seed=3, width=0.05):
    """Leather rubbed pale and dry along its edges and in worn patches, with fine cracks."""
    def f(cv):
        rg = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.09), rg)
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge if not cv.closed else 9.0)
        k = np.exp(-np.clip(d, 0, None) / width) * (0.6 + 0.5 * n) + 0.5 * np.clip(n - 0.55, 0, 1)
        cv.img = mix(cv.img, col, k * amount)
        c = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.03), rg)
        cr = np.exp(-(c / 0.035) ** 2) * np.clip(0.4 + n, 0, 1)
        cv.mul(1 - 0.22 * cr)
        cv.hgt = cv.hgt - 0.25 * cr
    return f


def lay_grad(stops):
    """Colour along sv: [(fraction, hex)] multiplied into nothing: replaces the base, keeping its texture."""
    def f(cv):
        lum = cv.img.mean(2, keepdims=True)
        lum = lum / max(1e-4, float(lum.mean()))
        xs = [s for s, _ in stops]
        c = np.array([P.hexf(h) for _, h in stops])
        cv.img = np.stack([np.interp(cv.V, xs, c[:, k]) for k in range(3)], -1) * lum
    return f


def lay_ridges(n=9, seed=4, amount=0.3, lengthwise=6):
    """Growth rings and lengthwise grain of horn and tooth."""
    def f(cv):
        r = np.random.default_rng(seed)
        w = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.08), r) * 0.03
        for v in np.sort(r.uniform(0.02, 0.85, n)):
            g = np.exp(-((cv.V + w - v) / 0.014) ** 2)
            cv.mul(1 - amount * g)
            cv.hgt = cv.hgt - 0.5 * g
        if lengthwise:
            s = np.sin(cv.U * 2 * math.pi * lengthwise + w * 40)
            cv.mul(1 + 0.07 * s)
            cv.hgt = cv.hgt + 0.12 * s
    return f


def lay_edge_wear(col="#C9CFD4", amount=0.5, width=0.012, seed=6):
    """Bare bright metal where the edge rubs, broken up by noise."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(seed))
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge if not cv.closed else 9.0)
        cv.img = mix(cv.img, col, np.exp(-np.clip(d, 0, None) / width) * np.clip(0.55 + n, 0, 1) * amount)
    return f
