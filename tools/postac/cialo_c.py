"""Body variant C "Heroiczny" v2 (docs/zespol/postac/KARTA.md, Ciało): a stylised R15 body for Vaelthorn instead of
the block body (owner 2026-12-15: "za bardzo kwadratowa, boxy"; not a human body, a bit slimmer).

A fantasy-game hero, not a realistic one: no muscles, no fingers (a rounded mitten with a thumb lobe), a triangle
silhouette but a moderate one (shoulders 1.8 across the torso, waist ~1.1, hips ~1.4, the chest a little forward),
round limbs that taper (upper arm 0.5 -> forearm 0.43, thigh 0.69 -> calf 0.54), legs ~10% longer against the torso
than the block body's, and boots: a sole with a heel and an arch, a toe, a shaft with a turned-down cuff. The head is
the block head from Roblox's template, unchanged (the game's faces and hair fit it), on a short round neck.

Every joint is a ball inside a ball: a limb's end is a dome round its joint and the next part starts with a smaller
dome round the same point, so bending never opens a gap. Round the elbows, wrists and knees the normals are made
cylindrical (along the limb), so where the two domes cut each other there is no shading ring; the shoulder is a low,
flat cap under the torso's shoulder line, so the shoulder runs down into the arm without a ball.

v2 against v1 (critic 3.2/5): boots instead of bare oval feet, ankle 0.1 higher; shoulders 1.95 -> 1.8, thighs and
calves 12% thicker; the joint rings shaded away, the shoulder cap 20% smaller and lower; renders with a trial outfit
(short shirt, knee breeches as plain shells over the body, the boots).

API (outfit modellers import it as the base body, like cialo_b):

    import cialo_c
    body = cialo_c.build(templates)   # adds to the current scene (lclib.clear() first if you want it empty)
    body.parts["LeftUpperArm"]        # 15 R15 parts (Roblox names), each skinned rigidly to its bone (= body.geo)
    body.arm                          # the armature, bones named like lclib.BONES, heads at the joints
    body.joints["LeftElbow"]          # Motor6D pivots (world Vector), Roblox joint names
    body.pose("walk")                 # "rest" / "walk" / "reach" / "sit" (lclib.set_pose)

    /tmp/bpyenv/bin/python -I tools/postac/cialo_c.py --templates DIR --out DIR [--no-render]
        DIR (templates): Roblox's BlockyCharacter.fbx (not in the repo)
        -> OUT/cialo_c_v2.glb (15 parts skinned rigidly to the R15 armature, materials skin / boot / sole),
           OUT/v2_widoki.png (rest and walk, front, 3/4, side, back, trial outfit), OUT/v2_zblizenie.png (boot,
           knee and elbow close up, bare body), the measurements on stdout

Blender axes as tools/layered/lclib.py: +Z up, the figure faces -Y, its left is +X; 1 unit = 1 stud.
"""

import argparse
import math
import os
import sys

import bpy  # noqa: I001 (first: bpy as a module brings bmesh and mathutils)
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layered"))
import lclib as L  # noqa: E402

SKIN = "#D9B596"
BOOT = "#4A3326"
SOLE_C = "#211A15"
SHIRT = "#2F4652"
PANTS = "#6B5A47"

# ---------------------------------------------------------------------------------------------------------------
# proportions (left side; the right side is the mirror in x)

SOLE = -2.10  # the block body's sole is at -2.003: the legs are longer
HEAD_DZ = 0.014  # the template head moved up a hair (its bottom at 1.95): room for the neck
LEG = 1.12  # v2: thighs and calves 12% thicker than v1

PIVOT = {
    "LowerTorso": Vector((0.0, 0.0, 0.0)),
    "UpperTorso": Vector((0.0, 0.0, 0.42)),  # waist
    "Head": Vector((0.0, 0.0, 1.86)),  # neck
    "LeftUpperArm": Vector((0.95, 0.0, 1.36)),  # shoulder (v1 1.12, 1.47: in with the narrower torso, and lower)
    "LeftLowerArm": Vector((1.01, 0.02, 0.84)),  # elbow
    "LeftHand": Vector((1.02, 0.0, 0.27)),  # wrist
    "LeftUpperLeg": Vector((0.36, 0.0, 0.0)),  # hip
    "LeftLowerLeg": Vector((0.36, -0.01, -0.93)),  # knee
    "LeftFoot": Vector((0.36, 0.0, -1.74)),  # ankle (v1 -1.84)
}
for _k in list(PIVOT):
    if _k.startswith("Left"):
        _p = PIVOT[_k]
        PIVOT["Right" + _k[4:]] = Vector((-_p.x, _p.y, _p.z))
PIVOT["Root"] = Vector((0, 0, 0))
PIVOT["HumanoidRootNode"] = Vector((0, 0, 0))

# Roblox Motor6D name -> the bone whose head is that joint
JOINT_BONE = {
    "Root": "LowerTorso", "Waist": "UpperTorso", "Neck": "Head",
    "LeftShoulder": "LeftUpperArm", "LeftElbow": "LeftLowerArm", "LeftWrist": "LeftHand",
    "RightShoulder": "RightUpperArm", "RightElbow": "RightLowerArm", "RightWrist": "RightHand",
    "LeftHip": "LeftUpperLeg", "LeftKnee": "LeftLowerLeg", "LeftAnkle": "LeftFoot",
    "RightHip": "RightUpperLeg", "RightKnee": "RightLowerLeg", "RightAnkle": "RightFoot",
}

N_LIMB = 12  # points round a limb ring
N_TORSO = 20  # points round a torso ring


# ---------------------------------------------------------------------------------------------------------------
# rings and closed lofts


def ring(cx, cy, z, hx, hy, n, exp=2.0, front=None):
    """Points round a superellipse at height z, counter-clockwise from above, from the back (+y). `front`: the half
    depth towards -y if it differs from the back's (an egg: a foot's toe, a forward chest)."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = -math.sin(t), math.cos(t)  # t = 0 at the back (+y), turning counter-clockwise
        x = math.copysign(abs(c) ** (2.0 / exp), c) * hx
        yy = math.copysign(abs(s) ** (2.0 / exp), s)
        y = yy * (hy if yy >= 0 or front is None else front)
        pts.append(Vector((cx + x, cy + y, z)))
    return pts


def dome(base, centre, h, m, up=True):
    """Rings closing `base` into a half ellipsoid round `centre` (height h, m rings), then the pole."""
    rings = []
    d = Vector((0, 0, h if up else -h))
    for k in range(1, m + 1):
        phi = math.radians(90.0 * k / (m + 1))
        rings.append([centre + (p - centre) * math.cos(phi) + d * math.sin(phi) for p in base])
    return rings, centre + d


class Mesh:
    def __init__(self):
        self.co = []
        self.faces = []
        self.flat = []

    def loft(self, rings, bottom=None, top=None, flat_bottom=False):
        """Quads between rings (bottom to top) and a fan to `bottom` / `top` (pole points, or None: centroid)."""
        n = len(rings[0])
        base = []
        for r in rings:
            base.append(len(self.co))
            self.co.extend(r)
        for j in range(len(rings) - 1):
            for i in range(n):
                a, b = base[j] + i, base[j] + (i + 1) % n
                self.faces.append((a, b, base[j + 1] + (i + 1) % n, base[j + 1] + i))
                self.flat.append(False)
        for which, pole, j in (("b", bottom, 0), ("t", top, len(rings) - 1)):
            p = pole if pole is not None else sum(rings[j], Vector()) / n
            pi = len(self.co)
            self.co.append(p)
            for i in range(n):
                a, b = base[j] + i, base[j] + (i + 1) % n
                self.faces.append((b, a, pi) if which == "b" else (a, b, pi))
                self.flat.append(which == "b" and flat_bottom)

    def limb(self, top_c, top_r, mid, bot_c, bot_r, n=N_LIMB, m_top=2, m_bot=2, top_h=None, bot_h=None):
        """A limb segment: a half sphere round its top joint, rings `mid` = [(z, cx, cy, hx, hy)], a half sphere round
        its bottom joint (bot_c None: no bottom sphere, a flat-ish fan)."""
        rings = []
        if bot_c is not None:
            eq = ring(bot_c.x, bot_c.y, bot_c.z, bot_r[0], bot_r[1], n)
            low, pole = dome(eq, bot_c, bot_h or min(bot_r), m_bot, up=False)
            rings.extend(reversed(low))
            rings.append(eq)
            bpole = pole
        else:
            bpole = None
        for z, cx, cy, hx, hy in mid:
            rings.append(ring(cx, cy, z, hx, hy, n))
        eq = ring(top_c.x, top_c.y, top_c.z, top_r[0], top_r[1], n)
        rings.append(eq)
        high, tpole = dome(eq, top_c, top_h or min(top_r), m_top, up=True)
        rings.extend(high)
        self.loft(rings, bpole, tpole)

    def ellipsoid(self, c, r, n=10, m=3):
        eq = ring(c.x, c.y, c.z, r[0], r[1], n)
        low, bp = dome(eq, c, r[2], m, up=False)
        high, tp = dome(eq, c, r[2], m, up=True)
        self.loft(list(reversed(low)) + [eq] + high, bp, tp)

    def to_object(self, name, mirror=False):
        co = [Vector((-v.x, v.y, v.z)) if mirror else v for v in self.co]
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in co], [], self.faces)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        flat = set()
        for p in me.polygons:  # the soles: faces facing straight down at the bottom
            if p.normal.z < -0.97 and p.center.z < SOLE + 0.01:
                flat.add(p.index)
        for p in me.polygons:
            p.use_smooth = p.index not in flat
        ob = L.link(bpy.data.objects.new(name, me))
        return ob


# ---------------------------------------------------------------------------------------------------------------
# the parts (left side for limbs)


def upper_torso():
    m = Mesh()
    n = N_TORSO
    # (z, hx, hy_back, hy_front, cy): waist 1.1, chest forward, shoulders 1.8 (v1 1.95), the trapezius sloping to the
    # neck and on, over the low shoulder cap, into the arm
    prof = [
        (0.24, 0.64, 0.35, 0.35, 0.0),  # flush with the hips' top (lower torso), normals matched: no belt ring
        (0.34, 0.60, 0.335, 0.335, 0.0),
        (0.46, 0.56, 0.32, 0.32, 0.0),
        (0.72, 0.62, 0.34, 0.35, 0.0),
        (1.00, 0.73, 0.37, 0.41, 0.0),
        (1.24, 0.835, 0.385, 0.45, 0.0),
        (1.55, 0.90, 0.335, 0.37, 0.0),
        (1.65, 0.80, 0.29, 0.30, 0.0),
        (1.74, 0.55, 0.245, 0.25, 0.0),
        (1.80, 0.36, 0.225, 0.225, 0.0),
    ]
    rings = [ring(0, cy, z, hx, hb, n, 2.4 if z < 0.3 else 2.3 if z < 1.7 else 2.0, front=hf)
             for z, hx, hb, hf, cy in prof]
    # the neck, round, into the head (its bottom at 1.95)
    for z, r in ((1.87, 0.222), (2.0, 0.21)):
        rings.append(ring(0, 0.0, z, r, r * 0.95, n))
    m.loft(rings)
    return m


def lower_torso():
    m = Mesh()
    n = N_TORSO
    prof = [
        (-0.16, 0.42, 0.26),
        (0.0, 0.67, 0.36),
        (0.16, 0.685, 0.365),
        (0.30, 0.60, 0.33),
        (0.42, 0.53, 0.30),
        (0.50, 0.47, 0.27),
    ]
    rings = [ring(0, 0, z, hx, hy, n, 2.4) for z, hx, hy in prof]
    m.loft(rings, Vector((0, 0.0, -0.21)), None)
    return m


def upper_arm():
    m = Mesh()
    S, E = PIVOT["LeftUpperArm"], PIVOT["LeftLowerArm"]
    # the shoulder cap: radius 0.25 (v1 0.31, -20%), a low flat dome (0.17 high): its top (1.57) under the torso's
    # shoulder line, so the line runs from the neck over the cap down the arm
    mid = [(1.0, 1.0, 0.01, 0.222, 0.228), (1.19, 0.98, 0.0, 0.24, 0.245)]
    m.limb(S, (0.25, 0.25), mid, E, (0.212, 0.212), m_top=2, top_h=0.17, bot_h=0.16)
    return m


def lower_arm():
    m = Mesh()
    E, W = PIVOT["LeftLowerArm"], PIVOT["LeftHand"]
    mid = [(0.45, 1.02, 0.0, 0.165, 0.17), (0.68, 1.015, 0.015, 0.21, 0.215)]
    m.limb(E, (0.204, 0.204), mid, W, (0.15, 0.152), m_top=1, m_bot=1, bot_h=0.11)
    return m


def hand():
    m = Mesh()
    W = PIVOT["LeftHand"]
    n = N_LIMB
    x0, z0 = W.x + 0.005, W.z
    # a mitten: flat across the palm (x), wide front to back (y), rounded tip
    prof = [(z0 - 0.15, x0, -0.015, 0.125, 0.205), (z0 - 0.29, x0, -0.025, 0.13, 0.22),
            (z0 - 0.40, x0, -0.025, 0.115, 0.19)]
    eqt = ring(W.x, W.y, W.z, 0.142, 0.146, n)
    rings = [ring(cx, cy, z, hx, hy, n) for z, cx, cy, hx, hy in prof]
    low, pole = dome(rings[-1], Vector((x0, -0.025, z0 - 0.40)), 0.115, 1, up=False)
    rings = list(reversed(low)) + list(reversed(rings)) + [eqt]
    high, tp = dome(eqt, W, 0.14, 1, up=True)
    m.loft(rings + high, pole, tp)
    # the thumb lobe, in front and towards the body
    m.ellipsoid(Vector((x0 - 0.07, -0.16, z0 - 0.21)), (0.072, 0.08, 0.125), n=6, m=1)
    return m


def upper_leg():
    m = Mesh()
    H, K = PIVOT["LeftUpperLeg"], PIVOT["LeftLowerLeg"]
    g = LEG
    mid = [(-0.60, 0.36, -0.01, 0.275 * g, 0.28 * g), (-0.28, 0.365, 0.0, 0.305 * g, 0.31 * g)]
    m.limb(H, (0.31 * g, 0.31 * g), mid, K, (0.245 * g, 0.245 * g), m_top=1, bot_h=0.17)
    return m


def lower_leg():
    m = Mesh()
    K, A = PIVOT["LeftLowerLeg"], PIVOT["LeftFoot"]
    g = LEG
    mid = [(-1.47, 0.36, 0.0, 0.2 * g, 0.2 * g), (-1.20, 0.36, 0.015, 0.24 * g, 0.245 * g)]
    m.limb(K, (0.236 * g, 0.236 * g), mid, A, (0.17 * g, 0.17 * g), m_top=1, m_bot=1)
    return m


# the boot, lengthwise from the heel (+y) to the toe (-y): (y, bottom, sole top, top, half width), z from SOLE
BOOT_SECTIONS = [
    (0.255, 0.015, 0.125, 0.27, 0.15),
    (0.215, 0.0, 0.13, 0.40, 0.205),
    (0.03, 0.0, 0.13, 0.40, 0.215),
    (-0.06, 0.045, 0.085, 0.34, 0.21),
    (-0.25, 0.0, 0.06, 0.265, 0.238),
    (-0.50, 0.012, 0.068, 0.20, 0.212),
    (-0.60, 0.035, 0.085, 0.165, 0.15),
]
BOOT_TIP = (-0.645, 0.065, 0.13)  # (y, z, -)


def boot_section(cx, cy, zb, zs, zt, w):
    """13 points round a boot's cross-section (x across, z up), counter-clockwise seen from the toe: a flat sole with
    a lip (the sole a little wider than the upper, so it reads as a sole), the upper rounded to the instep."""
    right = [
        (0.84 * w, zb),
        (w, zb + min(0.02, (zs - zb) * 0.4)),
        (w, zs),
        (0.9 * w, zs + 0.012),
        (0.93 * w, zs + 0.5 * (zt - zs)),
        (0.62 * w, zt - 0.12 * (zt - zs)),
    ]
    pts = [(x, z) for x, z in right] + [(0.0, zt)] + [(-x, z) for x, z in reversed(right)]
    return [Vector((cx + x, cy, z)) for x, z in pts]


def foot():
    """A boot: sole with a heel block and an arch, a toe, a shaft round the ankle with a turned-down cuff."""
    m = Mesh()
    A = PIVOT["LeftFoot"]
    cx = A.x + 0.01
    rings = [boot_section(cx, A.y + y, SOLE + zb, SOLE + zs, SOLE + zt, w) for y, zb, zs, zt, w in BOOT_SECTIONS]
    # lofted heel (first) to toe (last); the caps: a pole behind the heel, a pole at the toe tip
    m.loft(rings, Vector((cx, A.y + 0.275, SOLE + 0.13)), Vector((cx, A.y + BOOT_TIP[0], SOLE + BOOT_TIP[1])))
    # the shaft and the cuff, round the ankle (the leg comes down into it)
    n = 10
    sc = Vector((A.x, A.y + 0.025, 0))
    prof = [
        (SOLE + 0.22, 0.215, 0.23),
        (A.z + 0.12, 0.238, 0.245),  # a decagon: its flats (0.95 r) clear the 12-sided leg inside
        (A.z + 0.135, 0.268, 0.274),  # the cuff, turned down
        (A.z + 0.22, 0.275, 0.28),
        (A.z + 0.26, 0.268, 0.273),
        (A.z + 0.275, 0.24, 0.245),
    ]
    sh = [ring(sc.x, sc.y, z, hx, hy, n) for z, hx, hy in prof]
    m.loft(sh, None, Vector((sc.x, sc.y, A.z + 0.25)))
    return m


BUILDERS = {
    "UpperTorso": (upper_torso, False),
    "LowerTorso": (lower_torso, False),
    "LeftUpperArm": (upper_arm, False),
    "LeftLowerArm": (lower_arm, False),
    "LeftHand": (hand, False),
    "LeftUpperLeg": (upper_leg, False),
    "LeftLowerLeg": (lower_leg, False),
    "LeftFoot": (foot, False),
    "RightUpperArm": (upper_arm, True),
    "RightLowerArm": (lower_arm, True),
    "RightHand": (hand, True),
    "RightUpperLeg": (upper_leg, True),
    "RightLowerLeg": (lower_leg, True),
    "RightFoot": (foot, True),
}

# where the shading is made cylindrical: part -> [(joint bone, the limb's other end bone, band half height)]
SMOOTH_JOINTS = {
    "UpperArm": [("LowerArm", "UpperArm", 0.24)],
    "LowerArm": [("LowerArm", "Hand", 0.24), ("Hand", "LowerArm", 0.17)],
    "Hand": [("Hand", "LowerArm", 0.15)],
    "UpperLeg": [("LowerLeg", "UpperLeg", 0.28)],
    "LowerLeg": [("LowerLeg", "Foot", 0.28)],
}


# ---------------------------------------------------------------------------------------------------------------
# the body


class Body(L.Body):
    """lclib.Body plus `.parts` (= `.geo`), `.joints` (Roblox Motor6D names), `.pose(name)`."""

    def __init__(self):
        super().__init__()
        self.parts = self.geo
        self.joints = {}
        self.tris = {}

    def pose(self, name):
        L.set_pose(self, name)


def bone_table():
    up = Vector((0, 0, 1))
    z = Vector((0, -1, 0))
    tails = {"Root": 0.01, "HumanoidRootNode": 0.01, "LowerTorso": 0.42, "UpperTorso": 1.44, "Head": 0.5}
    out = {}
    for name, _ in L.BONES:
        h = PIVOT[name]
        out[name] = (h.copy(), h + up * tails.get(name, 0.5), z)
    return out


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def finish(ob, part):
    """Weighted normals (the flat soles stay flat), then round the elbows, wrists and knees the normals turned
    cylindrical about the limb's axis, blending back to the surface's own within the band: the parent's dome and the
    child's start, where they cut each other, shade the same, so there is no ring."""
    wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=wn.name)
    side = "Left" if part.startswith("Left") else "Right" if part.startswith("Right") else ""
    rules = SMOOTH_JOINTS.get(part[len(side):]) if side else None
    me = ob.data
    vn = [Vector(v.normal) for v in me.vertices]
    if part == "UpperTorso":  # where it overlaps the hips, the normals of the hips' surface (outward, a bit down)
        for v in me.vertices:
            if v.co.z < 0.36:
                rad = Vector((v.co.x, v.co.y, 0))
                if rad.length > 0.2:
                    t = 1.0 - smoothstep(0.28, 0.36, v.co.z)
                    vn[v.index] = vn[v.index].lerp((rad.normalized() + Vector((0, 0, -0.25))).normalized(), t)
        me.normals_split_custom_set_from_vertices([tuple(n.normalized()) for n in vn])
        return
    if not rules:
        return
    for jb, _other, band in rules:
        c = PIVOT[side + jb]
        # the axis of the limb through this joint: the segment it belongs to (elbow: the upper arm's line)
        seg = (PIVOT[side + ("UpperArm" if jb == "LowerArm" else "UpperLeg" if jb == "LowerLeg" else "LowerArm")] - c)
        ax = seg.normalized()
        for v in me.vertices:
            d = v.co - c
            h = d.dot(ax)
            if abs(h) > band:
                continue
            rad = d - ax * h
            if rad.length < 0.05:
                continue
            t = 1.0 - smoothstep(0.55 * band, band, abs(h))
            vn[v.index] = vn[v.index].lerp(rad.normalized(), t).normalized()
    me.normals_split_custom_set_from_vertices([tuple(n) for n in vn])


def build(templates, prefix="C_"):
    """Builds body C in the current scene; returns a Body."""
    body = Body()
    body.bones = bone_table()
    body.joints = {j: PIVOT[b].copy() for j, b in JOINT_BONE.items()}
    body.arm = L.build_armature(body.bones, name=prefix + "Armature")
    for part, (fn, mirror) in BUILDERS.items():
        ob = fn().to_object(prefix + part, mirror=mirror)
        finish(ob, part)
        L.skin_whole(ob, body.arm, part)
        body.geo[part] = ob
    # the head: the template's block head, unchanged
    new = L.import_fbx(os.path.join(templates, L.BLOCKY))
    src = next(o for o in new if o.name == "Head_Geo")
    me = L.baked_mesh(src, prefix + "Head")
    L.remove(new)
    me.transform(Matrix.Translation((0, 0, HEAD_DZ)))
    ob = L.link(bpy.data.objects.new(prefix + "Head", me))
    L.skin_whole(ob, body.arm, "Head")
    body.geo["Head"] = ob
    for k, o in body.geo.items():
        body.tris[k] = sum(len(p.vertices) - 2 for p in o.data.polygons)
    bpy.context.view_layer.update()
    return body


# ---------------------------------------------------------------------------------------------------------------
# the trial outfit (renders only: plain shells over the body, each skinned to its part)


def shell(body, part, keep, off, name, thick=0.018):
    """A copy of `part`'s faces for which keep(centre) is true, pushed out `off` along the normals, with a thickness
    (a hem where it is cut)."""
    src = body.geo[part]
    me = src.data.copy()
    me.name = name
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context="FACES")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * (off(v.co) if callable(off) else off)
    bm.to_mesh(me)
    bm.free()
    for a in [a.name for a in me.attributes if a.name in ("custom_normal", "sharp_face")]:
        me.attributes.remove(me.attributes[a])
    ob = L.link(bpy.data.objects.new(name, me))
    for p in me.polygons:
        p.use_smooth = True
    so = ob.modifiers.new("Solidify", "SOLIDIFY")
    so.thickness = thick
    so.offset = 1.0
    so.use_rim = True
    L.skin_whole(ob, body.arm, part)
    ob.modifiers.move(len(ob.modifiers) - 1, 0)  # the armature after the solidify
    return ob


def trial_outfit(body):
    """Short-sleeved shirt (to the hip, sleeves to mid upper arm), knee breeches, the boots are the body's."""
    out = []
    # the shirt's hem flares a little over the breeches' waistband (no two shells at the same distance)
    hem = lambda c: 0.03 + 0.028 * (1.0 - smoothstep(0.26, 0.46, c.z))  # noqa: E731
    out.append((shell(body, "UpperTorso", lambda c: c.z < 1.76, hem, "O_Shirt"), "shirt"))
    for s in ("Left", "Right"):
        out.append((shell(body, s + "UpperArm", lambda c: c.z > 1.06, 0.02, "O_Sleeve" + s, 0.014), "shirt"))
        kz = PIVOT[s + "LowerLeg"].z + 0.10
        out.append((shell(body, s + "UpperLeg", lambda c, kz=kz: c.z > kz, 0.028, "O_Leg" + s), "pants"))
    out.append((shell(body, "LowerTorso", lambda c: c.z < 0.30, 0.032, "O_Pants"), "pants"))
    return out


# ---------------------------------------------------------------------------------------------------------------
# measuring


def evaluated_points(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    e = ob.evaluated_get(dg)
    me = e.to_mesh()
    pts = [e.matrix_world @ v.co for v in me.vertices]
    e.to_mesh_clear()
    return pts


def measure(body):
    allp = []
    for ob in body.geo.values():
        allp.extend(evaluated_points(ob))
    zs = [p.z for p in allp]
    xs = [p.x for p in allp]
    ut = evaluated_points(body.geo["UpperTorso"])
    shoulder = 2 * max(abs(p.x) for p in ut)
    tris = {k: sum(len(p.vertices) - 2 for p in ob.data.polygons) for k, ob in body.geo.items()}
    return {
        "height": max(zs) - min(zs),
        "top": max(zs),
        "sole": min(zs),
        "width": max(xs) - min(xs),
        "shoulders": shoulder,
        "tris_body": sum(v for k, v in tris.items() if k != "Head"),
        "tris_head": tris.get("Head", 0),
        "tris": tris,
    }


def width_at(body, part, z0, z1):
    pts = [p for p in evaluated_points(body.geo[part]) if z0 <= p.z <= z1]
    return 2 * max(abs(p.x) for p in pts) if pts else 0.0


def depth_at(body, part, z0, z1):
    pts = [p for p in evaluated_points(body.geo[part]) if z0 <= p.z <= z1]
    return (max(p.x for p in pts) - min(p.x for p in pts)) if pts else 0.0


# ---------------------------------------------------------------------------------------------------------------
# materials and renders


def is_sole(part, c):
    """A boot face that belongs to the sole (dark): under the lip line, higher under the heel."""
    A = PIVOT[part]
    under_heel = c.y - A.y > -0.01
    return c.z < SOLE + (0.128 if under_heel else 0.064) and abs(c.y - A.y) < 0.66


def paint_body(body, mats):
    """skin / boot / sole materials on the body (also what the .glb carries)."""
    skin, boot, sole = mats
    for part, ob in body.geo.items():
        me = ob.data
        me.materials.clear()
        for m in (skin, boot, sole):
            me.materials.append(m)
        foot = part.endswith("Foot")
        for p in me.polygons:
            p.material_index = (2 if is_sole(part, p.center) else 1) if foot else 0


def setup_scene(samples=24, res=(300, 440)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2  # the machine is shared
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
    sc.world = world
    sun = L.link(bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(52), 0, math.radians(-35))
    cam = L.link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.4
    sc.camera = cam
    mats = {
        "skin": L.preview_material("skin", L.hex_rgb(SKIN), "Plastic"),
        "boot": L.preview_material("boot", L.hex_rgb(BOOT), "Leather"),
        "sole": L.preview_material("sole", L.hex_rgb(SOLE_C), "Leather"),
        "shirt": L.preview_material("shirt", L.hex_rgb(SHIRT)),
        "pants": L.preview_material("pants", L.hex_rgb(PANTS)),
    }
    return cam, mats


def shoot(cam, view, path, centre=Vector((0, 0, 0.55)), scale=6.4, yaw=None):
    from PIL import Image

    sc = bpy.context.scene
    yaw = math.radians(L.VIEWS[view][0] if yaw is None else yaw)
    d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
    cam.data.ortho_scale = scale
    cam.location = centre + d * 12
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = Image.open(path).convert("RGB")
    os.remove(path)
    return im


def render_sheet(body, cam, path, poses=("rest", "walk"), views=("front", "three", "side", "back"), res=(300, 440)):
    from PIL import Image

    tiles = []
    for pose in poses:
        body.pose(pose)
        tiles.append([shoot(cam, v, path + f".{pose}.{v}.png") for v in views])
    body.pose("rest")
    w, h = res
    sheet = Image.new("RGB", (w * len(views), h * len(poses)), (40, 40, 40))
    for j, row in enumerate(tiles):
        for i, im in enumerate(row):
            sheet.paste(im, (i * w, j * h))
    sheet.save(path)


def render_close(body, cam, path, res=(300, 440)):
    """The bare body close up: the boot from the 3/4 front, the knee and elbow bent in the walk from the side and
    3/4, the shoulder from the 3/4 back."""
    from PIL import Image

    shots = [
        ("rest", -30.0, Vector((0.36, 0, -1.6)), 1.6),
        ("walk", -90.0, Vector((0.2, 0, -0.9)), 2.6),
        ("walk", -38.0, Vector((0.6, 0, 0.6)), 2.6),
        ("rest", 150.0, Vector((0.5, 0, 1.2)), 2.2),
    ]
    tiles = []
    for pose, yaw, c, s in shots:
        body.pose(pose)
        tiles.append(shoot(cam, None, path + f".{pose}.{yaw}.png", centre=c, scale=s, yaw=yaw))
    body.pose("rest")
    w, h = res
    sheet = Image.new("RGB", (w * len(tiles), h), (40, 40, 40))
    for i, im in enumerate(tiles):
        sheet.paste(im, (i * w, 0))
    sheet.save(path)


def export_glb(body, path):
    bpy.ops.object.select_all(action="DESELECT")
    body.arm.select_set(True)
    for ob in body.geo.values():
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_skins=True,
                              export_animations=False, export_apply=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--only", default="", help="sheet / close: one render only")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    L.clear()
    body = build(a.templates)
    cam, mats = setup_scene(a.samples)
    paint_body(body, (mats["skin"], mats["boot"], mats["sole"]))
    export_glb(body, os.path.join(a.out, "cialo_c_v2.glb"))
    m = measure(body)
    body.pose("walk")
    mw = measure(body)
    body.pose("rest")
    g = lambda part, z0, z1: width_at(body, part, z0, z1)  # noqa: E731
    print("MEASURE C v2: height %.3f, shoulders (torso) %.3f, width with arms %.3f, waist %.3f, hips %.3f, "
          "tris body %d + head %d, walk height %.3f" % (
              m["height"], m["shoulders"], m["width"], g("UpperTorso", 0.44, 0.5), g("LowerTorso", 0.0, 0.25),
              m["tris_body"], m["tris_head"], mw["height"]))
    print("MEASURE limbs (diameter in x): upper arm %.3f, forearm %.3f, thigh %.3f, calf %.3f, boot length %.3f" % (
        depth_at(body, "LeftUpperArm", 1.17, 1.21), depth_at(body, "LeftLowerArm", 0.66, 0.70),
        depth_at(body, "LeftUpperLeg", -0.3, -0.26), depth_at(body, "LeftLowerLeg", -1.22, -1.18),
        (lambda p: max(v.y for v in p) - min(v.y for v in p))(evaluated_points(body.geo["LeftFoot"]))))
    print("TRIS", m["tris"])
    if a.no_render:
        return
    for ob in bpy.data.objects:  # Cycles: no jagged shadow terminator on the low-poly smooth surfaces
        if ob.type == "MESH":
            ob.shadow_terminator_geometry_offset = 0.25
            ob.shadow_terminator_normal_offset = 0.1
    if a.only in ("", "close"):
        render_close(body, cam, os.path.join(a.out, "v2_zblizenie.png"))
    if a.only in ("", "sheet"):
        for ob, mk in trial_outfit(body):
            ob.data.materials.clear()
            ob.data.materials.append(mats[mk])
        render_sheet(body, cam, os.path.join(a.out, "v2_widoki.png"))


if __name__ == "__main__":
    main()
