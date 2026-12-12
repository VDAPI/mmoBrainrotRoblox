"""Rigid pieces of the layered outfits and their kit (owner 2026-12-12: the outfits of the owner's pattern sheet, for
every class, in the wardrobe).

What hangs or stands off the body (a cape, coat tails, a tabard, a hood, a helmet, pauldrons) is not layered clothing:
it is a piece of a Blender kit (Data/ClassKits, Data/ClassKitPieces) welded to its body part, a hanging one swinging
round its hinge and bending at its folds (Data/LayeredKitSway, Controllers/ClothController). Every layer of the
outfit is also cut into rigid pieces by the bone that moves each face most (`lr_*`): the wardrobe's 3D preview (a
ViewportFrame does not fit layered clothing) and a place without the layers wear those; in the game the layered look
covers them (Data/LayeredLooks `replaces`).

Kit frame (Data/ClassKits.REST, Roblox axes: x right, y up, z back): the stacked block figure. tools/layered builds on
the live block body (its parts overlap at the joints), so each piece keeps its offset from its part's centre, the way
Util/AvatarBuild.wearKitPiece puts it back: kit point = REST centre + (live point - live centre) / grow.
The GLB is written in the kit's Blender axes (tools/kits/parts_kit.py: +X right, +Y forward, +Z up) with the markers
<kit>__ref / __up / __fwd at the root (Util/MarkerFrame).
"""

import json
import os

import bpy  # noqa: I001
import bmesh
from mathutils import Vector

import lclib as L

# Data/ClassKits.REST: where each part stood in the kit's Blender scene (Roblox axes) and its size.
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

# the importer thins a mesh past this many triangles (tools/kits/parts_kit.py)
MAX_PIECE_TRIS = 8500


def lay_to_rb(v):
    """tools/layered axes (x = the figure's left, y = back, z = up) -> Roblox axes (x right, y up, z back)."""
    return Vector((-v[0], v[2], v[1]))


def rb_to_kit(v):
    """Roblox axes -> the kit's Blender axes (+X right, +Y forward, +Z up)."""
    return Vector((v[0], -v[2], v[1]))


class Frames:
    """Live part boxes of the block body (tools/layered) against Data/ClassKits.REST."""

    def __init__(self, body):
        self.live = {}
        for part, (lo, hi) in body.part_boxes.items():
            c, s = (lo + hi) / 2, hi - lo
            self.live[part] = (lay_to_rb(c), Vector((abs(s.x), abs(s.z), abs(s.y))))

    def grow(self, part):
        _c, s = self.live[part]
        rs = REST[part][1]
        return Vector((s.x / rs[0], s.y / rs[1], s.z / rs[2]))

    def to_rest(self, part, v_lay):
        """A live point (tools/layered axes) in the kit frame (Roblox axes) of a piece on `part`."""
        c_live, _s = self.live[part]
        g = self.grow(part)
        d = lay_to_rb(v_lay) - c_live
        return Vector(REST[part][0]) + Vector((d.x / g.x, d.y / g.y, d.z / g.z))

    def to_kit(self, part, v_lay):
        return rb_to_kit(self.to_rest(part, v_lay))


class Piece:
    """A rigid piece (a lclib.Shape in tools/layered axes) of colour role `role` welded to `attach`. A swinging one
    names its panel (`sway`: the base name in Data/LayeredKitSway) and, cut at its folds, its segment (`segment`, from
    0 at the hinge) and the fold it hangs from (`fold`: a live point on the fold line, tools/layered axes)."""

    def __init__(self, name, shape, role, attach, sway=None, segment=None, fold=None):
        self.name = name
        self.shape = shape
        self.role = role
        self.attach = attach
        self.sway = sway
        self.segment = segment
        self.fold = fold


class Sway:
    """A panel that swings (Data/ClassKits.Sway): the hinge (live, tools/layered axes), the side it hangs on, the
    swing's amplitude and the fold heights (live z, top to bottom), on the part its pieces are welded to."""

    def __init__(self, base, hinge, side, amp, folds=(), attach="UpperTorso"):
        self.base = base
        self.hinge = Vector(hinge)
        self.side = side
        self.amp = amp
        self.folds = list(folds)
        self.attach = attach

    def entry(self, frames, pieces=()):
        h = frames.to_rest(self.attach, self.hinge)
        folds = [frames.to_rest(self.attach, Vector((0, 0, z))).y for z in self.folds]
        out = {"hinge": [round(h.x, 3), round(h.y, 3), round(h.z, 3)], "side": self.side, "amp": self.amp,
               "folds": [round(f, 3) for f in folds]}
        # 2026-12-12 (owner: the capes stood off the back like boards): the face of the top segment below the hinge
        # (Data/ClassKits.Sway face): a cape's top lying forward over the shoulders must not count as its face
        zs = []
        for p in pieces:
            if p.sway == self.base and not p.segment:
                for c in p.shape.co:
                    v = frames.to_rest(p.attach, c)
                    if v.y < h.y - 0.05:
                        zs.append(v.z)
        if zs:
            out["face"] = round(min(zs) if self.side == "back" else max(zs), 3)
        return out


def segment_name(kit, base, k):
    """The kit piece of segment k of a panel (Logic/ClassKit.foldOf: fold_<kit>-<piece>_<k>)."""
    short = kit[4:] if kit.startswith("kit_") else kit
    return f"fold_{short}-{base}_{k}"


# ---------------------------------------------------------------------------------------------------------------
# the layers cut into rigid pieces


def split_layer(ob, role, prefix):
    """The skinned layer `ob` cut by the bone that moves each face most: [Piece] named `<prefix>_<Part>`."""
    me = ob.data
    names = {vg.index: vg.name for vg in ob.vertex_groups}
    vw = []
    for v in me.vertices:
        vw.append({names[g.group]: g.weight for g in v.groups if g.weight > 0})
    uvl = me.uv_layers.active.data if me.uv_layers.active else None
    by_part = {}
    for poly in me.polygons:
        tot = {}
        for vi in poly.vertices:
            for k, w in vw[vi].items():
                tot[k] = tot.get(k, 0.0) + w
        part = max(tot.items(), key=lambda kv: kv[1])[0] if tot else "UpperTorso"
        if part not in REST:
            part = "UpperTorso"
        by_part.setdefault(part, []).append(poly)
    out = []
    for part, polys in by_part.items():
        sh = L.Shape()
        index = {}
        for poly in polys:
            f = []
            for vi in poly.vertices:
                if vi not in index:
                    index[vi] = len(sh.co)
                    sh._pts([me.vertices[vi].co.copy()], "trunk")
                f.append(index[vi])
            uv = tuple(tuple(uvl[li].uv) for li in poly.loop_indices) if uvl else tuple((0, 0) for _ in f)
            sh._face(tuple(f), uv, not poly.use_smooth)
        piece = Piece(f"{prefix}_{part}", sh, role, part)
        piece.closed = False  # a garment's open shell: its faces keep their winding
        out.append(piece)
    return out


# ---------------------------------------------------------------------------------------------------------------
# objects


def piece_object(piece, frames=None, name=None):
    """A Blender object of the piece: in tools/layered axes (frames None: for the previews) or in the kit frame."""
    sh = piece.shape
    if frames is None:
        co = [tuple(c) for c in sh.co]
    else:
        co = [tuple(frames.to_kit(piece.attach, c)) for c in sh.co]
    me = bpy.data.meshes.new(name or piece.name)
    me.from_pydata(co, [], sh.faces)
    me.update()
    uvl = me.uv_layers.new(name="map1")
    for poly, fu in zip(me.polygons, sh.fuv):
        for li, uvv in zip(poly.loop_indices, fu):
            uvl.data[li].uv = uvv
    for p, fl in zip(me.polygons, sh.flat):
        p.use_smooth = not fl
    ob = L.link(bpy.data.objects.new(name or piece.name, me))
    return ob


def fix_normals(ob):
    """Outward faces on every closed part (a rigid piece is shown one-sided)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def tris_of(shape):
    return sum(len(f) - 2 for f in shape.faces)


def preview_objects(body, pieces):
    """The pieces on the body for lclib.render_preview: parented to their bones (they follow a pose)."""
    out = []
    for p in pieces:
        ob = piece_object(p)
        if p.closed:
            fix_normals(ob)
        mw = ob.matrix_world.copy()
        ob.parent = body.arm
        ob.parent_type = "BONE"
        ob.parent_bone = p.attach
        bpy.context.view_layer.update()
        ob.matrix_world = mw
        out.append((ob, p))
    return out


Piece.closed = True


def export_kit(body, kit, pieces, out_dir, json_dir, sway_dir, sways):
    """<out_dir>/<kit>.glb (the pieces in the kit frame and the markers), <json_dir>/<kit>.json (tools/kits/gen_kits.py
    -> Data/ClassKitPieces), <sway_dir>/<kit>.json (the swinging panels -> Data/LayeredKitSway)."""
    frames = Frames(body)
    for o in list(bpy.context.scene.objects):
        o.select_set(False)
    made = []
    info = {}
    over = []
    for p in pieces:
        if tris_of(p.shape) > MAX_PIECE_TRIS:
            over.append(f"{p.name} {tris_of(p.shape)}")
        ob = piece_object(p, frames)
        if p.closed:
            fix_normals(ob)
        made.append(ob)
        d = {"attach": p.attach, "role": p.role}
        if p.fold is not None and p.segment:
            f = frames.to_rest(p.attach, p.fold)
            d["fold"] = [round(f.y, 4), round(f.z, 4)]
        info[p.name] = d
    if over:
        raise SystemExit("pieces over the triangle budget (split them): " + ", ".join(over))
    for suffix, loc, size in (("__ref", (0, 0, 0), 1.0), ("__up", (0, 0, 2), 0.1), ("__fwd", (0, 2, 0), 0.1)):
        bpy.ops.mesh.primitive_cube_add(size=size, location=loc)
        ob = bpy.context.active_object
        ob.name = f"{kit}{suffix}"
        ob.data.name = ob.name
        made.append(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o in made)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{kit}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="NONE", export_normals=True)
    with open(os.path.join(json_dir, f"{kit}.json"), "w") as f:
        json.dump(info, f, indent=1, sort_keys=True)
    os.makedirs(sway_dir, exist_ok=True)
    with open(os.path.join(sway_dir, f"{kit}.json"), "w") as f:
        json.dump({s.base: s.entry(frames, pieces) for s in sways}, f, indent=1, sort_keys=True)
    L.remove(made)
    tris = sum(tris_of(p.shape) for p in pieces)
    return path, len(pieces), tris


def write_sway_module(sway_dir, lua_path):
    """Data/LayeredKitSway.luau from every kit's swinging panels."""
    entries = {}
    for f in sorted(os.listdir(sway_dir)):
        if f.endswith(".json"):
            entries.update(json.load(open(os.path.join(sway_dir, f))))
    lines = [
        "--!strict",
        "-- GENERATED by tools/layered/build.py (tools/layered/sway/<kit>.json): the swinging panels of the layered",
        "-- outfits' kits (capes, coat tails, tabards, hoods down), merged into Data/ClassKits.SWAY. Hinge and folds in",
        "-- the kit frame (Data/ClassKits.REST, studs from the root).",
        "",
        "export type Entry = { hinge: { number }, side: string, amp: number, folds: { number }, face: number? }",
        "",
        "return table.freeze({",
    ]
    for base in sorted(entries):
        e = entries[base]
        h = ", ".join(f"{v:g}" for v in e["hinge"])
        folds = ", ".join(f"{v:g}" for v in e["folds"])
        face = f', face = {e["face"]:g}' if e.get("face") is not None else ""
        lines.append(f'\t{base} = {{ hinge = {{ {h} }}, side = "{e["side"]}", amp = {e["amp"]:g}, folds = {{ {folds} }}{face} }},')
    lines.append("} :: { [string]: Entry })")
    with open(lua_path, "w") as f:
        f.write("\n".join(lines) + "\n")


def write_looks_module(looks_dir, lua_path):
    """Data/LayeredOutfits.luau from every built outfit (tools/layered/looks/<model>.json): its layered look (the
    layers bottom to top, each covering the kit's preview pieces `lr_*`) and the kit that wears it."""
    looks = {}
    for f in sorted(os.listdir(looks_dir)):
        if f.endswith(".json"):
            d = json.load(open(os.path.join(looks_dir, f)))
            looks[d["look"]] = d
    lines = [
        "--!strict",
        "-- GENERATED by tools/layered/build.py --outfits (tools/layered/looks/<model>.json): the layered looks of the",
        "-- outfits of the owner's pattern sheet (2026-12-12, tools/layered/wardrobe.py), merged into",
        "-- Data/LayeredLooks: each look's layers bottom to top (Assets.Layered.<asset>, the handle in its colour role)",
        "-- and the kit that wears it; in the game the look covers the kit's preview pieces (`lr_*`, the layers cut",
        "-- into rigid pieces for the wardrobe's preview).",
        "",
        "export type Layer = { asset: string, role: string }",
        "export type Item = { layers: { Layer }, replaces: { string } }",
        "",
        "local items: { [string]: Item } = {",
    ]
    for look in sorted(looks):
        d = looks[look]
        lines.append(f"\t{look} = {{")
        lines.append("\t\tlayers = {")
        for lay in d["layers"]:
            lines.append(f'\t\t\t{{ asset = "{lay["asset"]}", role = "{lay["role"]}" }},')
        lines.append("\t\t},")
        lines.append('\t\treplaces = { "^lr_" },')
        lines.append("\t},")
    lines.append("}")
    lines.append("")
    lines.append("local byKit: { [string]: { string } } = {")
    for look in sorted(looks):
        lines.append(f'\t{looks[look]["kit"]} = {{ "{look}" }},')
    lines.append("}")
    lines.append("")
    lines.append("return table.freeze({ items = table.freeze(items), byKit = table.freeze(byKit) })")
    with open(lua_path, "w") as f:
        f.write("\n".join(lines) + "\n")
