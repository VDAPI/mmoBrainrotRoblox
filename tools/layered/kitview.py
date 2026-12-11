"""The rigid kit pieces a layered look keeps (a mantle, a collar, a tabard, a book, the boots) on the block body, placed
the way the game places them (Util/AvatarBuild.wearKitPiece: a piece keeps its offset from where its part stood in the
kit's Blender scene, Data/ClassKits.REST, grows with its part and moves with it), so a preview shows the character as
the game dresses it: the layered look and, over it, every piece of the kit it does not cover (Data/LayeredLooks).

Needs the kit sources (art/kits_src/<kit>.glb, branch rc/stroje-zrodla) and the parts kit (art/kits/kit_parts.glb).
"""

import os
import re
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kits"))

import fitting  # noqa: E402  (tools/kits/fitting.py: kit data, marker frame, REST, colours)
import swaydata  # noqa: E402

DATA = os.path.join(HERE, "..", "..", "src", "shared", "Data")

# tools/kits/fitting.py works with Blender +Y = the figure's front; tools/layered with -Y (the FBX templates'): a half
# turn round Z between them.
TURN = Matrix.Rotation(3.141592653589793, 4, "Z")


def lua_to_regex(pattern):
    out, i = "", 0
    while i < len(pattern):
        c = pattern[i]
        if c == "%" and i + 1 < len(pattern):
            n = pattern[i + 1]
            out += {"d": r"\d", "a": "[A-Za-z]", "w": r"[A-Za-z0-9]"}.get(n, re.escape(n))
            i += 2
            continue
        out += c if c in "^$.*+?[]" else re.escape(c)
        i += 1
    return out


def covered_patterns(look):
    """Data/LayeredLooks.ITEMS[look].replaces as Python regexes."""
    src = open(os.path.join(DATA, "LayeredLooks.luau"), encoding="utf8").read()
    start = src.index(f"\t{look} = {{")
    rest = src[start:]
    block = rest[rest.index("replaces = {") : rest.index("},", rest.index("replaces = {"))]
    return [re.compile(lua_to_regex(p)) for p in re.findall(r'"([^"]+)"', block)]


def fits():
    """Data/ClassKits.FIT drops and nudges (Util/AvatarBuild.fitPiece; squash and depth are not drawn)."""
    src = open(os.path.join(DATA, "ClassKits.luau"), encoding="utf8").read()
    body = src[src.index("ClassKits.FIT = table.freeze({") :]
    body = body[: body.index("})")]
    out = {}
    for m in re.finditer(r"\t(\w+) = \{([^\n]*)\},?\n", body):
        d = {}
        drop = re.search(r"drop = (-?[\d.]+)", m.group(2))
        nudge = re.search(r"nudge = \{ (-?[\d.]+), (-?[\d.]+), (-?[\d.]+) \}", m.group(2))
        if drop:
            d["drop"] = float(drop.group(1))
        if nudge:
            d["nudge"] = tuple(float(nudge.group(k)) for k in (1, 2, 3))
        out[m.group(1)] = d
    return out


def kit_on_body(body, kit, look, kits_dir, parts_glb, colours, covered=False):
    """Imports `kit`'s pieces the look keeps (`covered`: the ones it covers instead), placed on `body`'s parts and
    parented to its bones (they follow a pose). Returns [(object, hex, material kind)] for lclib.render_preview."""
    pieces = dict(fitting.kit_pieces(kit))
    parts_pieces = fitting.kit_pieces("kit_parts")
    add, hide = fitting.patch_table().get(kit, ([], []))
    wanted, hidden = set(add), set(hide)
    group = "fold_" + (kit[4:] if kit.startswith("kit_") else kit)
    for name in parts_pieces:
        if name.startswith(group + "-"):
            wanted.add(group)
            hidden.add(swaydata.fold_of(name)[0])
    cover = covered_patterns(look) if look else []
    fit = fits()

    def worn(base):
        piece = swaydata.fold_of(base)[0]
        return any(p.search(piece) for p in cover) == covered

    out = []

    def place(glb, listed, keep):
        objs = fitting.import_kit(glb)
        frame, scale = fitting.marker_frame(objs)
        finv = frame.inverted()
        for o in objs:
            base = o.name.split(".")[0]
            marker = base.endswith(("__ref", "__up", "__fwd"))
            if o.type != "MESH" or marker or base not in listed or not keep(base) or not worn(base):
                bpy.data.objects.remove(o)
                continue
            part = listed[base]["attach"]
            rest_c, rest_s = fitting.REST[part]
            lo, hi = body.part_boxes[part]
            # the live part (Roblox axes) from the body's box (tools/layered axes: x = -X, y = Z, z = Y)
            centre_m = (Vector(lo) + Vector(hi)) / 2
            size_m = Vector(hi) - Vector(lo)
            size_r = (abs(size_m.x), abs(size_m.z), abs(size_m.y))
            grow = [size_r[k] / rest_s[k] for k in range(3)]
            f = fit.get(swaydata.fold_of(base)[0], {})
            shift = Vector((0, 0, 0))
            if f.get("drop"):
                shift.y -= f["drop"]
            if f.get("nudge"):
                shift += Vector(f["nudge"])
            # in the kit's frame (fitting's Blender axes, studs), off its part's rest centre, grown, on the live part
            world_f = Matrix.Scale(scale, 4) @ finv @ o.matrix_world
            to_part = Matrix.Translation(-fitting.rb2bl(Vector(rest_c)))
            grow_f = Matrix.Diagonal((grow[0], grow[2], grow[1], 1.0))
            centre_f = (TURN.inverted() @ centre_m.to_4d()).to_3d()
            seat = Matrix.Translation(centre_f + fitting.rb2bl(shift)) @ grow_f @ to_part
            o.matrix_world = TURN @ seat @ world_f
            mw = o.matrix_world.copy()
            o.parent = body.arm
            o.parent_type = "BONE"
            o.parent_bone = part
            bpy.context.view_layer.update()
            o.matrix_world = mw
            role = listed[base]["role"]
            hexc, kind = colours.get(role, ("#808080", "Plastic"))
            out.append((o, hexc, kind))

    place(os.path.join(kits_dir, kit + ".glb"), pieces, lambda base: base not in hidden)
    if parts_glb:
        place(parts_glb, parts_pieces, lambda base: base.split("-")[0] in wanted)
    bpy.context.view_layer.update()
    return out
