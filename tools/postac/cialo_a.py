"""Body variant A "Klocek smukly" (postac.cialo_a): the game's block R15 body with the slimness sliders fixed.

The smallest change from the current character: Roblox's block body (BlockyCharacter.fbx) rebuilt as boxes, narrowed:
torso width x0.82, depth x0.9; arms and legs cross-section x0.8; legs (with the feet) 6% longer, scaled about the hip
joints; the head unchanged (the template's own head mesh). Boxes stay boxes (edge bevel 0.04). Each of the 15 R15
parts is skinned rigidly to its bone of a 17-bone R15 armature (bone names as tools/layered/lclib.BONES), so the
rest/walk poses of lclib work.

    /tmp/bpyenv/bin/python -I tools/postac/cialo_a.py --templates DIR --out DIR [--no-render] [--samples 24]
        DIR (templates): Roblox's BlockyCharacter.fbx and Combined-Template.fbx (not in the repo, never commit them)
        -> OUT/cialo_a.glb, OUT/v1_cialo_a.png (rest + walk, 4 views), OUT/v1_porownanie.png (block vs A, front/side),
           OUT/v1_pomiary.json

Blender axes as lclib: +Z up, the figure faces -Y, its left is +X; 1 unit = 1 stud. The torso and the root stay where
they are and the legs grow downwards, so the feet end 0.12 lower: in game HipHeight grows by the same amount.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layered"))

import bpy  # noqa: E402,I001 (first: bpy as a module brings bmesh and mathutils)
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

import lclib as L  # noqa: E402

TORSO_W, TORSO_D = 0.82, 0.9
LIMB = 0.8
LEG_LEN = 1.06
BEVEL = 0.04
HIP_Z = 0.035  # the hip joints of the block body (BlockyCharacter: UpperLeg bone heads)

SKIN = "#D9B596"
SHIRT = "#2F4652"
SHORTS = "#CFC7B6"

TORSO = {"LowerTorso", "UpperTorso"}
ARMS = {f"{s}{p}" for s in ("Left", "Right") for p in ("UpperArm", "LowerArm", "Hand")}
LEGS = {f"{s}{p}" for s in ("Left", "Right") for p in ("UpperLeg", "LowerLeg", "Foot")}


def slim(part, p):
    """Where a point `p` of the block body's `part` (or of its bone) goes on variant A."""
    x, y, z = p
    if part in TORSO:
        return Vector((x * TORSO_W, y * TORSO_D, z))
    if part in ARMS:
        # the arm keeps touching the torso's side: block arm x 1..2 (centre 1.5) -> 0.82..1.62
        s = 1.0 if x >= 0 else -1.0
        cx = TORSO_W + 0.5 * LIMB
        return Vector((s * (cx + (abs(x) - 1.5) * LIMB), y * LIMB, z))
    if part in LEGS:
        # outer edge under the torso's side: block leg x 0..1 (centre 0.5) -> 0.02..0.82
        s = 1.0 if x >= 0 else -1.0
        cx = TORSO_W - 0.5 * LIMB
        return Vector((s * (cx + (abs(x) - 0.5) * LIMB), y * LIMB, HIP_Z + (z - HIP_Z) * LEG_LEN))
    return Vector(p)  # head, root


def box_mesh(name, lo, hi, bevel=BEVEL, segments=2):
    """A box from `lo` to `hi` with bevelled edges; UVs from the cube."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
    size = hi - lo
    mid = (hi + lo) / 2
    for v in bm.verts:
        v.co = Vector((mid.x + v.co.x * size.x, mid.y + v.co.y * size.y, mid.z + v.co.z * size.z))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segments, profile=0.5, affect="EDGES",
                    clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = False
    return me


def load_block(templates):
    """BlockyCharacter.fbx: bones (world head, tail, z axis), part boxes, the head mesh."""
    new = L.import_fbx(os.path.join(templates, L.BLOCKY))
    src = next(o for o in new if o.type == "ARMATURE")
    W = src.matrix_world
    bones = {}
    for b in src.data.bones:
        if b.name in L.BONE_NAMES:
            z = (W.to_3x3() @ b.matrix_local.to_3x3()).col[2].normalized()
            bones[b.name] = (W @ b.head_local, W @ b.tail_local, z)
    boxes, head = {}, None
    for o in new:
        if o.type == "MESH" and o.name.endswith("_Geo"):
            part = o.name[: -len("_Geo")]
            me = L.baked_mesh(o, part + "_Geo")
            lo = Vector([min(v.co[i] for v in me.vertices) for i in range(3)])
            hi = Vector([max(v.co[i] for v in me.vertices) for i in range(3)])
            boxes[part] = (lo, hi)
            if part == "Head":
                head = me
            else:
                bpy.data.meshes.remove(me)
    L.remove(new)
    return bones, boxes, head


def build(templates):
    """Variant A in the current scene -> lclib.Body (arm, geo {part: object}, part_boxes)."""
    bones, boxes, head = load_block(templates)
    body = L.Body()
    for name, (h, t, z) in bones.items():
        part = name if name in L.PARTS else "Root"
        body.bones[name] = (slim(part, h), slim(part, t), z)
    body.arm = L.build_armature(body.bones, "Armature_A")
    for part in L.PARTS:
        lo, hi = boxes[part]
        if part == "Head":
            me = head
        else:
            a, b = slim(part, lo), slim(part, hi)
            lo, hi = Vector(map(min, a, b)), Vector(map(max, a, b))
            me = box_mesh(part + "_Geo", lo, hi)
        ob = L.link(bpy.data.objects.new(part + "_Geo", me))
        L.skin_whole(ob, body.arm, part)
        body.geo[part] = ob
        body.part_boxes[part] = (Vector([min(v.co[i] for v in me.vertices) for i in range(3)]),
                                 Vector([max(v.co[i] for v in me.vertices) for i in range(3)]))
    return body


def base_clothes(body, gap=0.025):
    """A plain preview shirt (torso + short sleeves) and shorts: boxes just over the parts, on the same bones."""
    out = []

    def piece(name, part, lo, hi, colour):
        g = Vector((gap, gap, gap))
        me = box_mesh(name, lo - g, hi + g, bevel=BEVEL + gap * 0.5)
        ob = L.link(bpy.data.objects.new(name, me))
        L.skin_whole(ob, body.arm, part)
        out.append((ob, colour, "Fabric"))

    lo, hi = body.part_boxes["UpperTorso"]
    piece("Shirt", "UpperTorso", lo, hi, SHIRT)
    for s in ("Left", "Right"):
        lo, hi = body.part_boxes[s + "UpperArm"]
        piece(s + "Sleeve", s + "UpperArm", Vector((lo.x, lo.y, (lo.z + hi.z) / 2 + 0.05)), hi, SHIRT)
    lo, hi = body.part_boxes["LowerTorso"]
    piece("Shorts", "LowerTorso", lo, hi, SHORTS)
    for s in ("Left", "Right"):
        lo, hi = body.part_boxes[s + "UpperLeg"]
        piece(s + "ShortsLeg", s + "UpperLeg", Vector((lo.x, lo.y, (lo.z + hi.z) / 2 - 0.05)), hi, SHORTS)
    return out


def measure(body):
    def tris(ob):
        return sum(len(p.vertices) - 2 for p in ob.data.polygons)

    lo = Vector([min(body.part_boxes[p][0][i] for p in L.PARTS) for i in range(3)])
    hi = Vector([max(body.part_boxes[p][1][i] for p in L.PARTS) for i in range(3)])
    per = {p: tris(body.geo[p]) for p in L.PARTS}
    return {
        "wysokosc": round(hi.z - lo.z, 3),
        "szerokosc_barkow": round(hi.x - lo.x, 3),  # outer edges of the upper arms
        "szerokosc_tulowia": round(body.part_boxes["UpperTorso"][1].x - body.part_boxes["UpperTorso"][0].x, 3),
        "glebokosc_tulowia": round(body.part_boxes["UpperTorso"][1].y - body.part_boxes["UpperTorso"][0].y, 3),
        "dol_stop": round(lo.z, 3),
        "trojkaty": sum(per.values()),
        "trojkaty_bez_glowy": sum(v for p, v in per.items() if p != "Head"),
        "trojkaty_czesci": per,
    }


def export_glb(body, path):
    bpy.ops.object.select_all(action="DESELECT")
    body.arm.select_set(True)
    for ob in body.geo.values():
        ob.select_set(True)
    bpy.context.view_layer.objects.active = body.arm
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_skins=True,
                              export_animations=False, export_apply=False)
    bpy.ops.object.select_all(action="DESELECT")


def scene(threads=2):
    L.clear()
    sc = bpy.context.scene
    sc.render.threads_mode = "FIXED"  # other agents render on the same machine
    sc.render.threads = threads


def label(im, text):
    from PIL import ImageDraw

    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 22), fill=(30, 34, 40))
    d.text((8, 5), text, fill=(235, 235, 235))
    return im


def guides(sheet, ref):
    """Dashed lines across the sheet at the block body's head top and feet (found in its render), for scale."""
    from PIL import ImageDraw

    bg = ref.getpixel((2, ref.height - 2))
    px = ref.load()
    rows = [y for y in range(24, ref.height)
            if any(sum(abs(c - d) for c, d in zip(px[x, y], bg)) > 30 for x in range(0, ref.width, 2))]
    d = ImageDraw.Draw(sheet)
    for y in (rows[0], rows[-1]):
        for x in range(0, sheet.width, 12):
            d.line((x, y, x + 6, y), fill=(230, 200, 120), width=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    scene()
    body = build(args.templates)
    stats = measure(body)
    scene_glb = os.path.join(args.out, "cialo_a.glb")
    export_glb(body, scene_glb)
    if not args.no_render:
        L.render_preview(body, os.path.join(args.out, "v1_cialo_a.png"), base_clothes(body), poses=("rest", "walk"),
                         samples=args.samples, skin=SKIN)

    scene()
    block = L.load_body(args.templates)
    stats["klocek"] = measure(block)
    del stats["klocek"]["trojkaty_czesci"]
    with open(os.path.join(args.out, "v1_pomiary.json"), "w", encoding="utf8") as f:
        json.dump(stats, f, indent=1, ensure_ascii=False)
    print(json.dumps(stats, ensure_ascii=False))
    if args.no_render:
        return

    # comparison: the same camera and scale, each figure in its own clean scene
    from PIL import Image

    tmp_block = os.path.join(args.out, "_cmp_block.png")
    tmp_a = os.path.join(args.out, "_cmp_a.png")
    L.render_preview(block, tmp_block, [], poses=("rest",), views=("front", "side"), samples=args.samples, skin=SKIN)
    scene()
    body = build(args.templates)
    L.render_preview(body, tmp_a, [], poses=("rest",), views=("front", "side"), samples=args.samples, skin=SKIN)
    a, b = Image.open(tmp_block).convert("RGB"), Image.open(tmp_a).convert("RGB")
    sheet = Image.new("RGB", (a.width + b.width + 12, a.height), (30, 34, 40))
    sheet.paste(label(a, "obecny klocek (BlockyCharacter): przod, bok"), (0, 0))
    sheet.paste(label(b, "wariant A klocek smukly: przod, bok"), (a.width + 12, 0))
    guides(sheet, a)
    sheet.save(os.path.join(args.out, "v1_porownanie.png"))
    os.remove(tmp_block)
    os.remove(tmp_a)


if __name__ == "__main__":
    main()
