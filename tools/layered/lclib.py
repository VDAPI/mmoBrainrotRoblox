"""Layered clothing on the block R15 body (owner 2026-12-11: "stroje mają się dopasowywać").

Roblox fits a layered accessory (an Accessory whose Handle has a WrapLayer) by matching the accessory's inner cage,
vertex by vertex through the cage UVs, to the cage of what it goes over: the body's own cage (the WrapTargets of the
body parts) or the outer cage of the layer under it. The 2026-12-07 robes used the clothing template's slim
mannequin cage as their inner cage, so on the game's block body Roblox blew them up (POPRAWKI1 #9). Here every
garment is modelled on the block body itself and its inner cage is the block body's cage (BlockyCharacter.fbx,
Roblox's template of the default R15 block body) in the clothing template's topology (Combined-Template.fbx), matched
through the UVs. Garments of one look are stacked layers, each a separate accessory with one colour role (the handle's
Color): a layer's inner cage is the outer cage of the layer under it, so Roblox puts each one back where it was
modelled.

Blender axes: +Z up, the figure faces -Y, its left is +X; 1 unit = 1 stud. Needs bpy 5.3 (cloud: pip install
bpy==5.3.1, Python 3.13) or Blender 5.3. The Roblox templates are not in the repo (Roblox's files): pass their folder.
"""

import math
import os

import bpy  # noqa: I001 (first: bpy as a module brings bmesh and mathutils)
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

BONES = (
    ("Root", None),
    ("HumanoidRootNode", "Root"),
    ("LowerTorso", "HumanoidRootNode"),
    ("UpperTorso", "LowerTorso"),
    ("Head", "UpperTorso"),
    ("LeftUpperArm", "UpperTorso"),
    ("LeftLowerArm", "LeftUpperArm"),
    ("LeftHand", "LeftLowerArm"),
    ("RightUpperArm", "UpperTorso"),
    ("RightLowerArm", "RightUpperArm"),
    ("RightHand", "RightLowerArm"),
    ("LeftUpperLeg", "LowerTorso"),
    ("LeftLowerLeg", "LeftUpperLeg"),
    ("LeftFoot", "LeftLowerLeg"),
    ("RightUpperLeg", "LowerTorso"),
    ("RightLowerLeg", "RightUpperLeg"),
    ("RightFoot", "RightLowerLeg"),
)
BONE_NAMES = tuple(b for b, _ in BONES)
PARTS = BONE_NAMES[2:]

BLOCKY = "BlockyCharacter.fbx"
TEMPLATE = "Combined-Template.fbx"
TEMPLATE_CAGE = "YourClothingName_InnerCage"


# ---------------------------------------------------------------------------------------------------------------
# scene


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "NONE"  # Roblox's Blender export settings: 1 Blender unit = 1 stud
    sc.unit_settings.scale_length = 1.0


def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def baked_mesh(ob, name):
    """A copy of a mesh object's data in world space (the importer leaves Roblox's Y-up turn on the objects)."""
    me = ob.data.copy()
    me.name = name
    me.transform(ob.matrix_world)
    return me


def remove(objs):
    for o in list(objs):
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if data is not None and data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Armature):
                bpy.data.armatures.remove(data)


def uv_key(uv):
    return (uv[0], uv[1], 0.0)


# ---------------------------------------------------------------------------------------------------------------
# the block body


class Body:
    """The block R15 figure: a clean 17-bone armature, the body parts (one vertex group each, skinned to it), the
    attachment markers (`<Name>_Att`), and the body cage in the clothing template's topology (`cage`), with the body
    part(s) each of its vertices belongs to (`vparts`)."""

    def __init__(self):
        self.arm = None
        self.geo = {}
        self.att = {}
        self.cage = None
        self.vparts = []
        self.bones = {}
        self.part_boxes = {}

    # bone head/tail in world space
    def joint(self, name):
        return self.bones[name][0]


def build_armature(bones, name="Armature"):
    """A new armature object with the R15 bones at the given world head/tail/z-axis, its object transform identity."""
    data = bpy.data.armatures.new(name)
    ob = link(bpy.data.objects.new(name, data))
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    made = {}
    for bname, parent in BONES:
        head, tail, zaxis = bones[bname]
        eb = data.edit_bones.new(bname)
        eb.head = head
        eb.tail = tail if (tail - head).length > 1e-4 else head + Vector((0, 0, 0.1))
        eb.align_roll(zaxis)
        if parent:
            eb.parent = made[parent]
        made[bname] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)
    return ob


def skin_whole(ob, arm, group):
    """Every vertex of `ob` to one bone, deformed by `arm`."""
    for vg in list(ob.vertex_groups):
        ob.vertex_groups.remove(vg)
    vg = ob.vertex_groups.new(name=group)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    ob.parent = arm


def load_body(templates):
    """Loads the block body and builds its cage in the clothing template's topology."""
    body = Body()
    new = import_fbx(os.path.join(templates, BLOCKY))
    src = next(o for o in new if o.type == "ARMATURE")
    W = src.matrix_world
    for b in src.data.bones:
        if b.name in BONE_NAMES:
            z = (W.to_3x3() @ b.matrix_local.to_3x3()).col[2].normalized()
            body.bones[b.name] = (W @ b.head_local, W @ b.tail_local, z)
    meshes = {}
    for o in new:
        if o.type == "MESH":
            meshes[o.name] = baked_mesh(o, o.name)
    # body part cages (each part's WrapTarget cage): UV -> position, UV -> part
    cage_pos, cage_part = [], []
    for name, me in meshes.items():
        if name.endswith("_OuterCage"):
            part = name[: -len("_OuterCage")]
            uv = me.uv_layers.active.data
            for poly in me.polygons:
                for li in poly.loop_indices:
                    cage_pos.append((uv_key(uv[li].uv), me.vertices[me.loops[li].vertex_index].co.copy()))
                    cage_part.append(part)
    remove(new)
    body.arm = build_armature(body.bones)
    for name, me in meshes.items():
        if name.endswith("_Geo"):
            part = name[: -len("_Geo")]
            ob = link(bpy.data.objects.new("Body_" + part, me))
            skin_whole(ob, body.arm, part)
            body.geo[part] = ob
            lo = Vector([min(v.co[i] for v in me.vertices) for i in range(3)])
            hi = Vector([max(v.co[i] for v in me.vertices) for i in range(3)])
            body.part_boxes[part] = (lo, hi)
        elif name.endswith("_Att"):
            ob = bpy.data.objects.new("src_" + name, me)  # kept unlinked: copied into each export
            body.att[name] = ob
        else:
            bpy.data.meshes.remove(me)
    # the clothing template's inner cage: its topology and UVs, the block body's positions
    tnew = import_fbx(os.path.join(templates, TEMPLATE))
    tcage = next(o for o in tnew if o.name == TEMPLATE_CAGE)
    tme = baked_mesh(tcage, "BodyCage")
    remove(tnew)
    kd = KDTree(len(cage_pos))
    for i, (key, _) in enumerate(cage_pos):
        kd.insert(key, i)
    kd.balance()
    uv = tme.uv_layers.active.data
    acc = [[] for _ in tme.vertices]
    parts = [set() for _ in tme.vertices]
    worst_uv = 0.0
    for poly in tme.polygons:
        for li in poly.loop_indices:
            _, idx, dist = kd.find(uv_key(uv[li].uv))
            worst_uv = max(worst_uv, dist)
            vi = tme.loops[li].vertex_index
            p = cage_pos[idx][1]
            if all((p - q).length > 1e-6 for q in acc[vi]):
                acc[vi].append(p)
            parts[vi].add(cage_part[idx])
    spread = 0.0
    for vi, pts in enumerate(acc):
        mid = sum(pts, Vector()) / len(pts)
        spread = max(spread, max((p - mid).length for p in pts))
        tme.vertices[vi].co = mid
    tme.update()
    body.cage = link(bpy.data.objects.new("BodyCage", tme))
    body.cage.hide_render = True
    body.vparts = parts
    body.normals = box_normals(tme, parts)
    body.cage_uv_worst = worst_uv
    body.cage_seam_spread = spread
    return body


def box_normals(me, vparts, tol=0.02):
    """Outward directions of the body cage's points. The block body is boxes touching one another, and in the clothing
    template's topology its cage folds where they touch (the arms against the torso, the head on it), so face normals
    there cancel out. A point goes out along the faces of its part's box it lies on; faces of touching parts cancel
    (a point where an arm meets the torso stays: zero)."""
    boxes = {}
    for v, ps in zip(me.vertices, vparts):
        if len(ps) == 1:
            p = next(iter(ps))
            lo, hi = boxes.get(p, (Vector(v.co), Vector(v.co)))
            boxes[p] = (Vector([min(a, b) for a, b in zip(lo, v.co)]), Vector([max(a, b) for a, b in zip(hi, v.co)]))
    out = []
    for v, ps in zip(me.vertices, vparts):
        n = Vector()
        for p in ps:
            lo, hi = boxes[p]
            for i in range(3):
                if abs(v.co[i] - lo[i]) < tol:
                    n[i] -= 1
                if abs(v.co[i] - hi[i]) < tol:
                    n[i] += 1
        out.append(n.normalized() if n.length > 1e-6 else Vector())
    return out


# ---------------------------------------------------------------------------------------------------------------
# body regions: which cage parts a garment vertex of a region is fitted against

REGION_PARTS = {
    "trunk": ("UpperTorso", "LowerTorso", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg",
              "RightLowerLeg", "RightFoot"),
    "armL": ("LeftUpperArm", "LeftLowerArm", "LeftHand"),
    "armR": ("RightUpperArm", "RightLowerArm", "RightHand"),
    "head": ("Head",),
}
PART_REGION = {p: r for r, ps in REGION_PARTS.items() for p in ps}
LEGS = {"LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot"}


def smoothstep(e0, e1, x):
    if e0 == e1:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------------------------
# rings and lofts


def rrect(cx, cy, z, hx, hy, r, nf=8, ns=4, nc=3):
    """Points round a rounded rectangle at height z (half sizes hx, hy, corner radius r, centre cx, cy),
    counter-clockwise seen from above, starting at the back centre. Always nf + 2 ns + 4 nc points, so rings of
    different sizes loft into one another: nf across the front (and the back), ns along each side, nc per corner."""
    r = max(1e-3, min(r, hx - 1e-3, hy - 1e-3))
    pts = []

    def edge(a, b, n):
        for i in range(n):
            t = i / n
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))

    def arc(c, a0, n):
        for i in range(n):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))

    ex, ey = hx - r, hy - r
    edge((0, hy), (-ex, hy), nf // 2)
    arc((-ex, ey), 90, nc)
    edge((-hx, ey), (-hx, -ey), ns)
    arc((-ex, -ey), 180, nc)
    edge((-ex, -hy), (ex, -hy), nf)
    arc((ex, -ey), 270, nc)
    edge((hx, -ey), (hx, ey), ns)
    arc((ex, ey), 0, nc)
    edge((ex, hy), (0, hy), nf - nf // 2)
    return [Vector((cx + x, cy + y, z)) for x, y in pts]


def folded(ring, amp, count, phase=0.0, keep_front=0.0):
    """A ring with soft folds: each point pushed out from the ring's centre by amp * sin(count * angle + phase)
    (angle round the centre). `keep_front`: across the front (|x| < keep_front, y < centre) the folds fade out, a
    flat panel for a placket or an apron."""
    if amp <= 0:
        return ring
    n = len(ring)
    c = sum(ring, Vector()) / n
    out = []
    for p in ring:
        d = Vector((p.x - c.x, p.y - c.y, 0.0))
        if d.length < 1e-6:
            out.append(p.copy())
            continue
        ang = math.atan2(d.y, d.x)
        k = amp * math.sin(count * ang + phase)
        if keep_front > 0 and p.y < c.y:
            k *= smoothstep(keep_front * 0.6, keep_front, abs(p.x - c.x))
        out.append(p + d.normalized() * k)
    return out


class Shape:
    """A garment layer's mesh being built: points, quads/triangles with their UVs, and the body region of every
    point (the weights and the cage fitting go by it)."""

    def __init__(self):
        self.co = []
        self.faces = []
        self.fuv = []
        self.region = []
        self.tags = []  # per point: None (the region's weights) or a weight rule (TAG_WEIGHTS)
        self.flat = []  # per face: True = flat shaded (a plate's edge, a stud)
        self.tiles = 0
        self.tag = None  # the tag of the points added now (set by the recipes: `with_tag`)

    def with_tag(self, tag):
        """Points added from now on take the weight rule `tag` (None: their region's)."""
        self.tag = tag
        return self

    def _pts(self, pts, region):
        self.co.extend(pts)
        self.region.extend([region] * len(pts))
        self.tags.extend([self.tag] * len(pts))

    def _face(self, f, uv, flat=False):
        self.faces.append(f)
        self.fuv.append(uv)
        self.flat.append(flat)

    def tile(self):
        """The next UV tile of the atlas (a 4 x 4 grid): each loft gets its own."""
        i = self.tiles
        self.tiles += 1
        return ((i % 4) / 4.0, (i // 4) / 4.0, 0.25)

    def loft(self, rings, region, cap=False, flat=False, closed=True):
        """Quads between consecutive rings (same point counts); `cap` closes the last ring with a fan, `closed`
        False leaves the rings open (a panel: no quad from the last point back to the first)."""
        n = len(rings[0])
        base = []
        for ring in rings:
            base.append(len(self.co))
            self._pts(list(ring), region)
        # v: distance along the profile, u: around the ring
        dist = [0.0]
        for j in range(1, len(rings)):
            d = sum((rings[j][i] - rings[j - 1][i]).length for i in range(n)) / n
            dist.append(dist[-1] + d)
        total = max(dist[-1], 1e-6)
        u0, v0, s = self.tile()
        pad = 0.01

        def uv(i, j):
            return (u0 + pad + (s - 2 * pad) * (i / n), v0 + pad + (s - 2 * pad) * (dist[j] / total))

        for j in range(len(rings) - 1):
            for i in range(n if closed else n - 1):
                a, b = base[j] + i, base[j] + (i + 1) % n
                c, d = base[j + 1] + (i + 1) % n, base[j + 1] + i
                self._face((a, b, c, d), (uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)), flat)
        if cap:
            last = rings[-1]
            centre = sum(last, Vector()) / n
            ci = len(self.co)
            self._pts([centre], region)
            j = len(rings) - 1
            for i in range(n):
                a, b = base[j] + i, base[j] + (i + 1) % n
                self._face((a, b, ci), (uv(i, j), uv(i + 1, j), (u0 + s / 2, v0 + s - pad)), flat)

    def box(self, centre, size, region, ax=None):
        """A small closed box (a stud, a rune plate), axes ax = (right, up, out) unit vectors."""
        rx, uy, oz = ax or (Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))
        hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
        idx = len(self.co)
        pts = []
        for sz in (-1, 1):
            for sy in (-1, 1):
                for sx in (-1, 1):
                    pts.append(centre + rx * (sx * hx) + uy * (sy * hy) + oz * (sz * hz))
        self._pts(pts, region)
        quads = ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))
        u0, v0, s = self.tile() if self.tiles < 16 else (0.75, 0.75, 0.25)
        for q in quads:
            # outward winding for a right-handed (right, up, out) frame
            f = tuple(idx + k for k in q)
            self._face(f, ((u0, v0), (u0 + s * 0.1, v0), (u0 + s * 0.1, v0 + s * 0.1), (u0, v0 + s * 0.1)), True)

    def mesh(self, verts, faces, region, flat=False):
        """Any closed mesh (points, faces of indices into them), outward winding."""
        idx = len(self.co)
        self._pts([Vector(v) for v in verts], region)
        u0, v0, s = self.tile() if self.tiles < 16 else (0.75, 0.75, 0.25)
        for f in faces:
            uvs = tuple((u0 + s * 0.1 * (k % 2), v0 + s * 0.1 * (k // 2 % 2)) for k in range(len(f)))
            self._face(tuple(idx + k for k in f), uvs, flat)

    def extend(self, other):
        """Adds another shape's points and faces."""
        base = len(self.co)
        self.co.extend(other.co)
        self.region.extend(other.region)
        self.tags.extend(other.tags)
        for f, uv, fl in zip(other.faces, other.fuv, other.flat):
            self._face(tuple(base + i for i in f), uv, fl)

    def to_object(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(c) for c in self.co], [], self.faces)
        me.update()
        uvl = me.uv_layers.new(name="map1")
        k = 0
        for poly, fu in zip(me.polygons, self.fuv):
            for li, uvv in zip(poly.loop_indices, fu):
                uvl.data[li].uv = uvv
            k += 1
        for p, fl in zip(me.polygons, self.flat):
            p.use_smooth = not fl
        ob = link(bpy.data.objects.new(name, me))
        ob["regions"] = "".join({"trunk": "t", "armL": "l", "armR": "r", "head": "h"}[r] for r in self.region)
        ob["tags"] = "|".join(t or "" for t in self.tags)
        return ob


def regions_of(ob):
    back = {"t": "trunk", "l": "armL", "r": "armR", "h": "head"}
    return [back[c] for c in ob["regions"]]


def tags_of(ob):
    raw = ob.get("tags")
    if not raw:
        return [None] * len(ob.data.vertices)
    return [t or None for t in raw.split("|")]


# ---------------------------------------------------------------------------------------------------------------
# skin weights


def trunk_weights(p, hips=(-0.75, -0.08), band=0.3):
    """Torso and skirt: UpperTorso over the chest, LowerTorso round the hips, both legs below (left/right by x, the
    lower leg below the knee), like Roblox's own skirt example. `hips`: the heights where the legs give way to the
    LowerTorso (a short coat over rigid trousers follows the legs sooner, so they do not pass through it); `band`: the
    half width round the middle where a skirt is shared by both legs (narrower: the legs pass through less of it)."""
    z, x = p.z, p.x
    w = {}
    up = smoothstep(0.3, 0.62, z)
    if up > 0:
        w["UpperTorso"] = up
    hips = (1 - up) * smoothstep(hips[0], hips[1], z)
    if hips > 0:
        w["LowerTorso"] = hips
    legs = 1 - up - hips
    if legs > 1e-4:
        left = smoothstep(-band, band, x)
        lower = smoothstep(-0.5, -1.05, z)
        for side, k in (("Left", left), ("Right", 1 - left)):
            if k > 0:
                w[side + "UpperLeg"] = legs * k * (1 - lower)
                w[side + "LowerLeg"] = legs * k * lower
    return w


def arm_weights(p, side, hand=1.0):
    """A sleeve: the upper arm, blended into the lower arm round the elbow and into the hand at the wrist (at most
    `hand` of it: a wide bell sleeve hangs from the forearm and barely turns with the wrist); its top near the torso
    shares a little with the UpperTorso so the shoulder seam does not tear."""
    z = p.z
    s = "Left" if side == "armL" else "Right"
    lower = smoothstep(1.2, 0.86, z)
    hand = hand * smoothstep(0.36, 0.2, z)
    w = {s + "UpperArm": (1 - lower), s + "LowerArm": lower * (1 - hand), s + "Hand": lower * hand}
    inner = 1 - smoothstep(1.0, 1.25, abs(p.x))
    shoulder = smoothstep(1.85, 2.05, z) * inner * 0.3
    if shoulder > 0:
        w = {k: v * (1 - shoulder) for k, v in w.items()}
        w["UpperTorso"] = shoulder
    return w


def leg_weights(p, side, hips=(-0.12, 0.2)):
    """A trouser leg, a boot's shaft, a greave: one leg only (never shared with the other across the crotch), the
    lower leg below the knee, the LowerTorso at its top."""
    z = p.z
    w = {}
    up = smoothstep(hips[0], hips[1], z)
    if up > 0:
        w["LowerTorso"] = up
    legs = 1 - up
    lower = smoothstep(-0.5, -1.05, z)
    if legs > 1e-4:
        w[side + "UpperLeg"] = legs * (1 - lower)
        w[side + "LowerLeg"] = legs * lower
    return w


def foot_weights(p, side):
    """A boot's foot or a sabaton: the foot, blended into the lower leg over the ankle."""
    k = smoothstep(-1.66, -1.76, p.z)
    return {side + "Foot": k, side + "LowerLeg": 1 - k}


# Weight rules a recipe gives some points instead of their region's (Shape.with_tag).
TAG_WEIGHTS = {
    "legL": lambda p, o: leg_weights(p, "Left", o.get("leg_hips", (-0.12, 0.2))),
    "legR": lambda p, o: leg_weights(p, "Right", o.get("leg_hips", (-0.12, 0.2))),
    "footL": lambda p, o: foot_weights(p, "Left"),
    "footR": lambda p, o: foot_weights(p, "Right"),
    "handL": lambda p, o: arm_weights(p, "armL", 1.0),
    "handR": lambda p, o: arm_weights(p, "armR", 1.0),
    "UpperTorso": lambda p, o: {"UpperTorso": 1.0},
    "LowerTorso": lambda p, o: {"LowerTorso": 1.0},
    "Head": lambda p, o: {"Head": 1.0},
}


def weights_of(p, region, opts=None, tag=None):
    opts = opts or {}
    if tag:
        return TAG_WEIGHTS[tag](p, opts)
    if region == "trunk":
        return trunk_weights(p, opts.get("hips", (-0.75, -0.08)), opts.get("band", 0.3))
    if region in ("armL", "armR"):
        return arm_weights(p, region, opts.get("hand", 1.0))
    return {"Head": 1.0}


def skin(ob, arm, opts=None):
    """Vertex groups (at most 4 bones a vertex, normalised) and an Armature modifier. `opts`: {"hips": (z0, z1),
    "band": half width, "hand": share} (trunk_weights, arm_weights)."""
    regions = regions_of(ob)
    tags = tags_of(ob)
    groups = {}
    for v, region, tag in zip(ob.data.vertices, regions, tags):
        w = weights_of(v.co, region, opts, tag)
        top = sorted(((k, x) for k, x in w.items() if x > 1e-3), key=lambda kv: -kv[1])[:4]
        tot = sum(x for _, x in top) or 1.0
        for k, x in top:
            if k not in groups:
                groups[k] = ob.vertex_groups.new(name=k)
            groups[k].add([v.index], x / tot, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    ob.parent = arm


# ---------------------------------------------------------------------------------------------------------------
# cages


def cage_face_regions(body):
    me = body.cage.data
    out = []
    for poly in me.polygons:
        common = set.intersection(*(body.vparts[v] for v in poly.vertices))
        part = next(iter(common)) if common else next(iter(body.vparts[poly.vertices[0]]))
        out.append(PART_REGION[part])
    return out


def inside_rrect(x, y, cx, cy, hx, hy, r):
    dx, dy = abs(x - cx), abs(y - cy)
    if dx > hx or dy > hy:
        return False
    ex, ey = max(0.0, dx - (hx - r)), max(0.0, dy - (hy - r))
    return ex * ex + ey * ey <= r * r


def skirt_point(p, side, ring, gap):
    """Where a leg's cage point goes under a skirt (Roblox's skirt example): each leg's outer cage becomes its half
    of the skirt's cross-section, the inner side flat on the middle plane x = 0, the rest out on the skirt."""
    cx, cy, hx, hy, r = ring(p.z)
    c = Vector((cx + side * hx * 0.5, cy))
    d = Vector((p.x - side * 0.5, p.y))
    if d.length < 1e-6:
        return p.copy()
    d.normalize()
    lo, hi = 0.0, 4.0
    for _ in range(40):
        mid = (lo + hi) / 2
        q = c + d * mid
        if inside_rrect(q.x, q.y, cx, cy, hx, hy, r):
            lo = mid
        else:
            hi = mid
    t, where = lo, "out"
    if d.x * side < -1e-6:
        tm = (cx - c.x) / d.x
        if 0 <= tm < t:
            t, where = tm, "mid"
    q = c + d * t
    if where == "out":
        q = q + d * gap
    else:
        # on the middle plane the leg's depth spreads over the skirt's (front and back corners out on the skirt)
        q.x = cx
        q.y = cy + max(-1.0, min(1.0, p.y / 0.5)) * (hy + gap)
    return Vector((q.x, q.y, p.z))


def _far_hit(bvh, origin, d, reach, joined=0.15):
    """The farthest surface along d from origin of the first run of surfaces (a surface more than `joined` past the
    last one is another part of the garment)."""
    start, last, used = origin, None, 0.0
    for _ in range(16):
        loc, _n, _i, _dist = bvh.ray_cast(start, d, reach - used)
        if loc is None:
            break
        t = (loc - origin).dot(d)
        if last is not None and t - last > joined:
            break
        last = t
        start = loc + d * 1e-4
        used = t + 1e-4
        if used >= reach:
            break
    return last


def fit_outer(body, inner_co, garments, gap=0.02, skirt=None, reach=0.7, extra=0.3, midplane=False, iters=6,
              step=0.1, keep=0.85, leg_sides=False):
    """The outer cage: the inner cage pushed out along the body's outward directions just round the garment
    (`garments`, world space). A skirt (`skirt` = {"top", "hem", "ring"(z) -> (cx, cy, hx, hy, r)}) turns the legs'
    cages into the skirt's halves (Roblox's skirt example). Points with no garment over them take part of their
    neighbours' push (a cuff's edge or a hem's lining between two cage rings stays inside); then every garment point
    is checked to lie inside by `gap` and the cage is pushed out where not (at most `extra` more), and the pushes are
    smoothed so neighbouring cage points move alike (`iters` rounds of at most `step`; the smoothing keeps `keep` of
    what a point needed). A skirt's own `place`(index, p, parts) -> point stands in for skirt_point. `leg_sides`: a leg's
    point keeps to its leg's side of the middle plane by its part (default: by the inner cage's x, which an inner
    cage already on x = 0 loses, so a chain of layers lets the crotch's points cross)."""
    me = body.cage.data
    faces = [tuple(p.vertices) for p in me.polygons]
    fregion = cage_face_regions(body)
    normals = body.normals
    nb = [set() for _ in inner_co]
    for e in me.edges:
        i, j = e.vertices
        nb[i].add(j)
        nb[j].add(i)
    vregion = [PART_REGION[sorted(ps)[0]] if len(ps) > 1 else PART_REGION[next(iter(ps))] for ps in body.vparts]
    # garment geometry per region
    gpts = {r: [] for r in REGION_PARTS}
    gtris = {r: ([], []) for r in REGION_PARTS}
    for g in garments:
        regions = regions_of(g)
        mw = g.matrix_world
        co = [mw @ v.co for v in g.data.vertices]
        for v, rg in zip(co, regions):
            gpts[rg].append(v)
        for poly in g.data.polygons:
            rg = regions[poly.vertices[0]]
            verts, tris = gtris[rg]
            base = len(verts)
            verts.extend(co[i] for i in poly.vertices)
            tris.append(tuple(range(base, base + len(poly.vertices))))
    gbvh = {r: BVHTree.FromPolygons(v, f) for r, (v, f) in gtris.items() if f}
    n_v = len(inner_co)
    disp = [0.0] * n_v  # push along the outward direction
    fixed = {}  # skirt points: their own place
    pinned = set()
    hit = [False] * n_v
    for i, p in enumerate(inner_co):
        parts = body.vparts[i]
        if skirt and parts <= LEGS and skirt["hem"] - skirt.get("below", 0.12) <= p.z <= skirt["top"]:
            side = 1 if p.x > 0 or (abs(p.x) < 1e-6 and any(s.startswith("Left") for s in parts)) else -1
            q = skirt["place"](i, p, parts) if "place" in skirt else skirt_point(p, side, skirt["ring"], gap)
            fixed[i] = q
            if abs(q.x - skirt["ring"](p.z)[0]) < 1e-6:
                pinned.add(i)
            hit[i] = True
            continue
        bvh = gbvh.get(vregion[i])
        n = normals[i]
        if bvh is None or n.length == 0:
            continue
        t = _far_hit(bvh, p - n * 0.06, n, reach)
        if t is not None and t - 0.06 + gap > 0:
            disp[i] = t - 0.06 + gap
            hit[i] = True

    def place(i):
        if i in fixed:
            return fixed[i]
        return inner_co[i] + normals[i] * disp[i]

    def size(i):
        return (fixed[i] - inner_co[i]).length if i in fixed else disp[i]

    # points with no garment over them: part of their neighbours' push (two rings out)
    for _ in range(2):
        new = list(disp)
        for i in range(n_v):
            if hit[i] or i in fixed or normals[i].length == 0:
                continue
            same = [j for j in nb[i] if vregion[j] == vregion[i] and hit[j]]
            if same:
                new[i] = max(disp[i], 0.5 * sum(size(j) for j in same) / len(same))
        disp = new
        hit = [h or d > 0 for h, d in zip(hit, disp)]
    # every garment point inside (a point hidden in another region's body part at rest, a torso's side under the
    # arm or a sleeve's inside against the torso, is left out: no cage face can hold it)
    for rg in gpts:
        gpts[rg] = [g for g in gpts[rg] if not hidden_in_other(body, g, rg)]
    added = [0.0] * n_v
    for _ in range(iters):
        out = [place(i) for i in range(n_v)]
        push = [0.0] * n_v
        for rg, pts in gpts.items():
            fs = [f for f, r in zip(faces, fregion) if r == rg]
            if not pts or not fs:
                continue
            bvh = BVHTree.FromPolygons(out, fs)
            for g in pts:
                loc, fn, fi, _d = bvh.find_nearest(g)
                if loc is None:
                    continue
                s_ = (g - loc).dot(fn)
                if s_ > -gap * 0.5:
                    for v in fs[fi]:
                        along = normals[v].dot(fn)
                        if along > 0.6 and v not in fixed:
                            push[v] = max(push[v], (s_ + gap) / along)
        moved = 0
        for i, k in enumerate(push):
            if k > 1e-5 and added[i] < extra:
                k = min(k, step, extra - added[i])
                disp[i] += k
                added[i] += k
                moved += 1
        if moved == 0:
            break
    # smooth the pushes (never below what the garment needs at a point it was cast to)
    need = list(disp)
    for _ in range(3):
        new = list(disp)
        for i in range(n_v):
            if i in fixed or normals[i].length == 0 or disp[i] <= 0:
                continue
            same = [j for j in nb[i] if vregion[j] == vregion[i] and j not in fixed]
            if same:
                avg = sum(disp[j] for j in same) / len(same)
                new[i] = max(need[i] * keep, 0.5 * disp[i] + 0.5 * avg)
        disp = new
    out = [place(i) for i in range(n_v)]
    # the skirt's points stay on their half
    if skirt or midplane:
        for i in range(n_v):
            if body.vparts[i] <= LEGS and i not in pinned:
                if leg_sides:
                    side = leg_side(body.vparts[i], inner_co[i])
                else:
                    side = 1 if inner_co[i].x > 1e-6 else (-1 if inner_co[i].x < -1e-6 else 0)
                if side and out[i].x * side < 0:
                    out[i].x = 0.0
    return out, normals


def leg_side(parts, p):
    """+1 for a point of the left leg's cage, -1 for the right's (by its parts, else by x; 0 on x = 0)."""
    left = any(n.startswith("Left") for n in parts)
    right = any(n.startswith("Right") for n in parts)
    if left != right:
        return 1 if left else -1
    return 1 if p.x > 1e-6 else (-1 if p.x < -1e-6 else 0)


def hidden_in_other(body, p, region, margin=0.02):
    """Whether a garment point lies inside a body part of another region (hidden there at rest)."""
    for part, (lo, hi) in body.part_boxes.items():
        if PART_REGION[part] != region and all(lo[i] + margin < p[i] < hi[i] - margin for i in range(3)):
            return True
    return False


def check_inside(body, outer_co, garments, gap=0.0):
    """Garment points outside their region's outer cage (signed distance > -gap): count and worst."""
    me = body.cage.data
    faces = [tuple(p.vertices) for p in me.polygons]
    fregion = cage_face_regions(body)
    bad, worst = 0, 0.0
    for g in garments:
        regions = regions_of(g)
        mw = g.matrix_world
        for rg in REGION_PARTS:
            pts = [mw @ v.co for v, r in zip(g.data.vertices, regions) if r == rg]
            pts = [p for p in pts if not hidden_in_other(body, p, rg)]
            fs = [f for f, r in zip(faces, fregion) if r == rg]
            if not pts or not fs:
                continue
            bvh = BVHTree.FromPolygons(outer_co, fs)
            for p in pts:
                loc, fn, _fi, _d = bvh.find_nearest(p)
                s = (p - loc).dot(fn)
                if s > -gap:
                    bad += 1
                    worst = max(worst, s)
    return bad, worst


def cage_object(body, name, co):
    me = body.cage.data.copy()
    me.name = name
    for v, c in zip(me.vertices, co):
        v.co = c
    me.update()
    return link(bpy.data.objects.new(name, me))


# ---------------------------------------------------------------------------------------------------------------
# export


ATTACH = {"top": "BodyFront_Att", "bottom": "WaistCenter_Att"}


def material_for(ob, name, rgb=(0.8, 0.8, 0.8), image=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    if image is not None:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = image
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return mat


def export_fbx(body, garment, inner_co, outer_co, path, kind="top"):
    """One layered accessory as Roblox's examples are laid out: the 17-bone armature, the skinned garment under it
    with its attachment marker, an empty "Cage" holding `<name>_InnerCage` and `<name>_OuterCage`."""
    name = garment.name
    att_src = body.att[ATTACH[kind]]
    att = link(bpy.data.objects.new(ATTACH[kind], att_src.data.copy()))
    att.parent = body.arm
    cage = link(bpy.data.objects.new("Cage", None))
    ic = cage_object(body, name + "_InnerCage", inner_co)
    oc = cage_object(body, name + "_OuterCage", outer_co)
    ic.parent = cage
    oc.parent = cage
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in (body.arm, garment, att, cage, ic, oc):
        o.select_set(True)
    bpy.context.view_layer.objects.active = body.arm
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=True,
        object_types={"ARMATURE", "MESH", "EMPTY"},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Z",
        axis_up="Y",
        add_leaf_bones=False,
        use_armature_deform_only=False,
        bake_anim=False,
        path_mode="COPY",
        embed_textures=True,
        mesh_smooth_type="FACE",
    )
    remove([att, ic, oc, cage])
    return path


# ---------------------------------------------------------------------------------------------------------------
# preview renders (Cycles; back faces see-through like Roblox draws them)


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i : i + 2], 16) / 255) for i in (0, 2, 4))


def preview_material(name, rgb, kind="Fabric"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    rough, metal = {"Metal": (0.35, 0.85), "Glass": (0.1, 0.0), "Leather": (0.55, 0.0)}.get(kind, (0.85, 0.0))
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    out = nt.nodes.get("Material Output")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def set_pose(body, name):
    arm = body.arm
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)

    def rot(bone, axis, deg):
        b = arm.data.bones[bone]
        ax = (b.matrix_local.to_3x3().inverted() @ Vector(axis)).normalized()
        arm.pose.bones[bone].matrix_basis = Matrix.Rotation(math.radians(deg), 4, ax)

    if name == "walk":
        rot("LeftUpperLeg", (1, 0, 0), -34)
        rot("LeftLowerLeg", (1, 0, 0), 12)
        rot("RightUpperLeg", (1, 0, 0), 26)
        rot("RightLowerLeg", (1, 0, 0), 30)
        rot("LeftUpperArm", (1, 0, 0), 28)
        rot("RightUpperArm", (1, 0, 0), -30)
        rot("RightLowerArm", (1, 0, 0), -20)
    elif name == "reach":
        rot("LeftUpperArm", (0, 1, 0), -80)
        rot("RightUpperArm", (1, 0, 0), -95)
        rot("RightLowerArm", (1, 0, 0), -15)
        rot("LeftUpperLeg", (0, 1, 0), -12)
    elif name == "sit":
        rot("LeftUpperLeg", (1, 0, 0), -80)
        rot("RightUpperLeg", (1, 0, 0), -80)
        rot("LeftLowerLeg", (1, 0, 0), 80)
        rot("RightLowerLeg", (1, 0, 0), 80)
    bpy.context.view_layer.update()


VIEWS = {"front": (0.0,), "three": (-38.0,), "side": (-90.0,), "back": (180.0,)}


def render_preview(body, path, layers, poses=("rest", "walk", "reach"), views=("front", "three", "side", "back"),
                   res=(300, 440), samples=24, skin="#D9B596", extra=None):
    """`layers` = [(object, hex colour, material kind)]; a montage, one row per pose."""
    from PIL import Image

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
    sc.world = world
    sun = link(bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(52), 0, math.radians(-35))
    skin_mat = preview_material("skin", hex_rgb(skin), "Plastic")
    for ob in body.geo.values():
        ob.data.materials.clear()
        ob.data.materials.append(skin_mat)
    for ob, colour, kind in layers:
        ob.data.materials.clear()
        ob.data.materials.append(preview_material(ob.name + "_m", hex_rgb(colour), kind))
    cam = link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.4
    sc.camera = cam
    centre = Vector((0, 0, 0.55))
    tiles = []
    for pose in poses:
        set_pose(body, pose)
        row = []
        for view in views:
            yaw = math.radians(VIEWS[view][0])
            d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
            cam.location = centre + d * 12
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            tmp = path + f".{pose}.{view}.png"
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            row.append(Image.open(tmp).convert("RGB"))
            os.remove(tmp)
        tiles.append(row)
    set_pose(body, "rest")
    w, h = res
    sheet = Image.new("RGB", (w * len(views), h * len(poses)), (40, 40, 40))
    for j, row in enumerate(tiles):
        for i, im in enumerate(row):
            sheet.paste(im, (i * w, j * h))
    sheet.save(path)
    return path
