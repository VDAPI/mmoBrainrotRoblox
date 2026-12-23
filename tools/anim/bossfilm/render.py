"""Boss-motion film (bossy.film, 2026-12-23): draws the frames of tools/anim/bossfilm/dump.luau on a mannequin built
from the boss's own skeleton (Blender Workbench). Per motion, into OUT:
  <id>.mp4        two views side by side: the player's (a camera behind a 5.5 stud figure standing in front of the boss)
                  and the side, 30 fps, the timeline under them, the hit frame in gold, the motion twice;
  <id>_klatki.png 10 frames x the two views and the measures.
Every body part is rigid on its bone: position and turn come straight from the game's modules, nothing is solved here.
Roblox (x, y, z) -> Blender (-x, z, y): the boss faces -Y, its left hand is at +X.

    python3 -I tools/anim/bossfilm/render.py --film f.json --out DIR [--size 480] [--no-mp4] [--part i/n]
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile

import bpy  # noqa: I001
import bmesh
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

M3 = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
FOV = math.radians(45)
CAMERA_BEHIND = 28.0  # studs behind the player

# colours (body, left limbs, right limbs, accent), limb thickness (of the leg length)
LOOK = {
    "grimrok": dict(body="#5B4632", left="#7FA046", right="#4F6B2C", head="#6F9440", accent="#C9BDA0", thick=0.115, chest=1.0),
    "morvane": dict(body="#4A2F66", left="#A98BC9", right="#6B4A8F", head="#D8CFE4", accent="#E7D9A8", thick=0.055, chest=0.8),
    "azgor": dict(body="#4A2A22", left="#A5503A", right="#6E2F24", head="#C24A24", accent="#FF8A2A", thick=0.105, chest=1.0),
    "hrimvald": dict(body="#51677F", left="#A9C3D8", right="#6F8CA8", head="#C5D6E4", accent="#7FD8FF", thick=0.12, chest=0.95),
    "vaelgrath": dict(body="#8FB9D6", left="#BFDDEE", right="#6E9DBE", head="#D4EAF6", accent="#3A6A9A", thick=0.1, chest=0.8),
}
SEG_PL = {"A": "ZAPOWIEDŹ", "S": "ZAMACH", "H": "TRZYMANIE", "F": "PRZECIĄG", "R": "POWRÓT"}
SEG_COL = {"A": (196, 132, 40), "S": (220, 70, 50), "H": (190, 90, 190), "F": (90, 130, 190), "R": (80, 95, 110)}


def V(p):
    return Vector((-p[0], p[2], p[1]))


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def material(name, colour):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = srgb(colour)
    m.roughness = 0.6
    return m


def make(name, bm, colour):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material(colour, colour))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def limb(bm, a, b, ra, rb, seg=12, flat=1.0):
    """A tapered capsule from a to b (`flat` squashes it front to back)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    if d.length < 1e-4:
        return
    new = []
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=ra, radius2=rb, depth=d.length)
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ rot, verts=g["verts"])
    new += g["verts"]
    for p, r in ((a, ra), (b, rb)):
        g = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=6, radius=r)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(p), verts=g["verts"])
        new += g["verts"]
    if flat != 1.0:
        c = (a + b) / 2
        bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Diagonal((1, flat, 1, 1)) @ Matrix.Translation(-c),
                            verts=new)


def box(bm, centre, size, rot=None):
    g = bmesh.ops.create_cube(bm, size=1.0)
    m = Matrix.Translation(centre) @ (rot.to_4x4() if rot else Matrix.Identity(4)) @ Matrix.Diagonal((*size, 1))
    bmesh.ops.transform(bm, matrix=m, verts=g["verts"])


def frame_of(d, side):
    """Columns (side', d, normal): a blade's width along side', its length along d."""
    d = d.normalized()
    s = (side - d * side.dot(d)).normalized()
    return Matrix((s, d, s.cross(d))).transposed()


class Boss:
    def __init__(self, film):
        self.id = film["boss"]
        self.rest = {k: V(p) for k, p in film["rest"].items()}
        self.L = film["metrics"]["legLength"]
        self.H = film["height"]
        self.parts = []  # (object, bone key)
        self.jaw = None
        self.wings = []
        look = LOOK[self.id]
        R, L = self.rest, self.L
        t = look["thick"] * L
        shoulder = (R["LeftArm"] - R["RightArm"]).length

        def part(key, colour, build):
            bm = bmesh.new()
            build(bm)
            self.parts.append((make(f"{key}_{len(self.parts)}", bm, colour), key))

        dragon = self.id == "vaelgrath"
        gown = self.id == "morvane"
        # trunk
        hipw = max((R["LeftUpLeg"] - R["RightUpLeg"]).length, 0.2 * L)
        part("Hips", look["body"], lambda b: (limb(b, R["LeftUpLeg"], R["RightUpLeg"], t * 1.25, t * 1.25),
                                             limb(b, R["Hips"], R["Spine"], hipw * 0.55, hipw * 0.5, flat=0.8)))
        s1 = R.get("Spine1", (R["Spine"] + R["Spine2"]) / 2)
        part("Spine", look["body"], lambda b: limb(b, R["Spine"], s1, hipw * 0.5, shoulder * 0.33, flat=0.8))
        if "Spine1" in R:
            part("Spine1", look["body"], lambda b: limb(b, s1, R["Spine2"], shoulder * 0.33, shoulder * 0.4, flat=0.75))
        ch = look["chest"]

        def chest(b):
            top = R["Neck"]
            limb(b, R["Spine2"], (R["Spine2"] + top) / 2, shoulder * 0.42 * ch, shoulder * 0.4 * ch, flat=0.75)
            limb(b, R["LeftArm"] * 0.8 + R["RightArm"] * 0.2, R["RightArm"] * 0.8 + R["LeftArm"] * 0.2, t * 1.3, t * 1.3)
        part("Spine2", look["body"], chest)
        # (the breast plate: which way the chest faces)
        c = (R["Spine2"] + R["Neck"]) / 2
        part("Spine2", look["accent"], lambda b: box(b, c + Vector((0, -shoulder * 0.31, 0)),
                                                     (shoulder * 0.3, shoulder * 0.05, shoulder * 0.3),
                                                     Matrix.Rotation(math.radians(45), 3, "Y")))
        part("Neck", look["head"], lambda b: limb(b, R["Neck"], R["Head"], t * 0.9, t * 0.8))
        self._head(part, look, t, dragon)
        # limbs, the left ones lighter
        for side in ("Left", "Right"):
            col = look[side.lower()]
            arm, fore, hand = R[side + "Arm"], R[side + "ForeArm"], R[side + "Hand"]
            tip = R.get(side + "HandMiddle1", hand + (hand - fore) * 0.25)
            k = 0.75 if dragon else 1.0
            part(side + "Arm", col, lambda b: limb(b, arm, fore, t * 1.05 * k, t * 0.8 * k))
            part(side + "ForeArm", col, lambda b: limb(b, fore, hand, t * 0.8 * k, t * 0.6 * k))
            part(side + "Hand", look["accent"] if not dragon else col,
                 lambda b: limb(b, hand, tip + (tip - hand) * 0.35, t * 0.75 * k, t * 0.6 * k))
            hip, knee, ankle = R[side + "UpLeg"], R[side + "Leg"], R[side + "Foot"]
            toe = R.get(side + "ToeBase", ankle + Vector((0, -0.2 * L, 0)))
            if gown:
                # her legs are inside the gown (the auto rig set one far back): one bell at rest, its upper and lower half
                # on the left leg's bones (Logic/SpiritMotion turns both legs alike)
                if side == "Left":
                    hem = Vector((R["Hips"].x, R["Hips"].y, 0.05 * L))
                    mid = R["Hips"].lerp(hem, 0.5)
                    part("LeftUpLeg", look["body"], lambda b: limb(b, R["Hips"], mid, hipw * 0.75, L * 0.19, seg=16))
                    part("LeftLeg", look["left"], lambda b: limb(b, mid, hem, L * 0.19, L * 0.3, seg=16, flat=0.95))
            else:
                part(side + "UpLeg", col, lambda b: limb(b, hip, knee, t * 1.35, t * 1.1))
                part(side + "Leg", col, lambda b: limb(b, knee, ankle, t * 1.1, t * 0.75))
                part(side + "Foot", col, lambda b: limb(b, ankle, toe, t * 0.75, t * 0.55))
                part(side + "ToeBase", look["accent"],
                     lambda b: limb(b, toe, toe + Vector(((toe - ankle).x * 0.4, (toe - ankle).y * 0.6, 0)), t * 0.55, t * 0.4))
        if film.get("weapon"):
            self._weapon(part, film["weapon"], look)
        if dragon:
            self._dragon(part, look, t)

    def _head(self, part, look, t, dragon):
        R = self.rest
        h = R["Head"]
        shoulder = (R["LeftArm"] - R["RightArm"]).length
        # (the model's own top, horns and crown and all: the head fills most of what is over its joint)
        r = min((self.H - h.z) * 0.4, shoulder * 0.3)
        top = R["HeadTop_End"] if dragon else h + Vector((0, 0, r * 2.2))
        front = Vector((0, -1, 0))
        if dragon:
            part("Head", look["head"], lambda b: limb(b, h, top, t * 1.1, t * 0.55))
            eye = h + (top - h) * 0.3 + Vector((0, 0, t * 0.8))
            part("Head", look["accent"], lambda b: [limb(b, h + Vector((s * t * 0.6, 0, t * 0.6)),
                                                         h + Vector((s * t * 1.4, t * 3.2, t * 2.6)), t * 0.4, t * 0.05)
                                                    for s in (-1, 1)])
            part("Head", "#2FA8FF", lambda b: [box(b, eye + Vector((s * t * 0.75, 0, 0)), (t * 0.35, t * 0.5, t * 0.35))
                                               for s in (-1, 1)])
            low = Vector((0, 0, -t * 0.75))
            bm = bmesh.new()
            limb(bm, h + low, top + low * 0.7, t * 0.6, t * 0.35)
            self.jaw = (make("Jaw", bm, "#86AFCB"), h + low)
            return
        c = h + (top - h) * 0.45
        part("Head", look["head"], lambda b: limb(b, c - Vector((0, 0, r * 0.15)), c + Vector((0, 0, r * 0.25)), r, r * 0.9))
        part("Head", "#FFF2A8" if self.id != "hrimvald" else "#3AC8FF",
             lambda b: [box(b, c + front * r * 0.95 + Vector((s * r * 0.4, 0, r * 0.15)), (r * 0.3, r * 0.2, r * 0.2))
                        for s in (-1, 1)])
        part("Head", look["body"], lambda b: box(b, c + front * r * 1.05 - Vector((0, 0, r * 0.25)),
                                                 (r * 0.25, r * 0.5, r * 0.3)))
        if self.id in ("grimrok", "azgor"):
            part("Head", look["accent"], lambda b: [limb(b, c + Vector((s * r * 0.8, 0, r * 0.5)),
                                                         c + Vector((s * r * 1.7, -r * 0.2, r * 1.6)), r * 0.28, r * 0.05)
                                                    for s in (-1, 1)])
        else:
            part("Head", look["accent"], lambda b: [limb(b, c + Vector((s * r * 0.55, 0, r * 0.8)),
                                                         c + Vector((s * r * 0.7, 0, r * 1.7)), r * 0.2, r * 0.04)
                                                    for s in (-1, 0, 1)])

    def _weapon(self, part, w, look):
        g, d = V(w["grip"]), V(w["dir"]).normalized()
        n, back, kind = w["length"], w["back"], w["kind"]
        tip = g + d * n
        up = Vector((0, 0, 1)) if abs(d.z) < 0.8 else Vector((0, 1, 0))
        rot = frame_of(d, up)
        steel, wood = "#C7CDD4", "#6A4528"
        if kind == "cleaver":
            part(w["hand"], wood, lambda b: limb(b, g - d * back, g + d * n * 0.4, n * 0.035, n * 0.035))
            part(w["hand"], steel, lambda b: box(b, g + d * n * 0.68, (n * 0.3, n * 0.62, n * 0.045), rot))
        elif kind == "greatsword":
            part(w["hand"], wood, lambda b: limb(b, g - d * back, g + d * n * 0.08, n * 0.025, n * 0.025))
            part(w["hand"], look["accent"], lambda b: box(b, g + d * n * 0.1, (n * 0.26, n * 0.05, n * 0.05), rot))
            part(w["hand"], "#FFB13A", lambda b: box(b, g + d * n * 0.54, (n * 0.12, n * 0.88, n * 0.03), rot))
        else:
            part(w["hand"], look["accent"], lambda b: limb(b, g - d * back, tip, n * 0.045, n * 0.045))
        # (the tip: what the audit follows)
        part(w["hand"], "#FF3B3B", lambda b: limb(b, tip - d * n * 0.03, tip, n * 0.07, n * 0.07))

    def _dragon(self, part, look, t):
        R, L = self.rest, self.L
        p = [R["Hips"] + Vector((0, y * L, z * L)) for y, z in ((0.1, 0), (0.45, -0.3), (0.95, -0.55), (1.5, -0.62), (2.0, -0.5))]
        rr = [t * 1.5, t * 1.15, t * 0.8, t * 0.5, t * 0.2]
        part("Hips", look["body"], lambda b: [limb(b, p[i], p[i + 1], rr[i], rr[i + 1]) for i in range(4)])
        for side in ("Left", "Right"):
            me = bpy.data.meshes.new("Wing" + side)
            me.from_pydata([(0, 0, 0)] * 8, [], [(0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)])
            me.materials.append(material(look["accent"], look["accent"]))
            ob = bpy.data.objects.new("Wing" + side, me)
            bpy.context.scene.collection.objects.link(ob)
            self.wings.append((ob, side))

    def pose(self, frame):
        W = {}
        for key, row in frame["b"].items():
            r = Matrix((row[3:6], row[6:9], row[9:12]))
            W[key] = Matrix.Translation(V(row[:3])) @ (M3 @ r @ M3.transposed()).to_4x4() @ Matrix.Translation(-self.rest[key])
        for ob, key in self.parts:
            ob.matrix_world = W[key]
        if self.jaw:
            ob, hinge = self.jaw
            a = Matrix.Rotation(math.radians(frame.get("jaw") or 0), 4, "X")
            ob.matrix_world = W["Head"] @ Matrix.Translation(hinge) @ a @ Matrix.Translation(-hinge)
        for ob, side in self.wings:
            # the membrane: along the arm, its fingers out by two hand lengths, back down to the hip
            j = {k: Vector(V(frame["b"][side + k][:3])) for k in ("Arm", "ForeArm", "Hand")}
            hand = W[side + "Hand"].to_3x3() @ (self.rest[side + "HandMiddle1"] - self.rest[side + "Hand"])
            tip = j["Hand"] + hand * 3.2
            hip = Vector(V(frame["b"]["Hips"][:3]))
            back = W["Spine2"].to_3x3() @ Vector((0, 1, 0))
            pts = [j["Arm"], j["ForeArm"], j["Hand"], tip,
                   tip.lerp(hip, 0.3), j["Hand"].lerp(hip, 0.45) + back * 0.25 * self.L,
                   j["ForeArm"].lerp(hip, 0.6) + back * 0.3 * self.L, hip + back * 0.12 * self.L]
            for v, q in zip(ob.data.vertices, pts):
                v.co = q
            ob.data.update()


# ------------------------------------------------------------------------------------------------------------ scene


def scene(size):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_shadows = False  # (Workbench's shadows and 5x samples cost 15x the time without a GPU: discs instead)
    sh.show_backface_culling = False
    sc.display.light_direction = (0.35, -0.5, 0.75)
    sc.display.render_aa = "FXAA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = 0.7
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.image_settings.compression = 0
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 1
    world = bpy.data.worlds.new("w")
    world.color = (0.10, 0.12, 0.17)
    sc.world = world
    sh.background_type = "WORLD"
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    cam.data.clip_end = 2000
    sc.camera = cam
    return cam


def ground(z0, z1, step, wide):
    lo, hi = math.floor(z0 / 10) * 10, math.ceil(z1 / 10) * 10
    bm = bmesh.new()
    box(bm, ((0, (lo + hi) / 2, -0.3)), (2 * wide, hi - lo, 0.5))
    make("Ground", bm, "#3C4250")
    for major, colour, w in ((False, "#4C5464", 0.05), (True, "#77839A", 0.09)):
        bm = bmesh.new()
        for i in range(int(-wide / step), int(wide / step) + 1):
            if (i % 5 == 0) == major:
                box(bm, (i * step, (lo + hi) / 2, 0), (w * step, hi - lo, 0.02))
        for i in range(int(lo / step), int(hi / step) + 1):
            if (i % 5 == 0) == major:
                box(bm, (0, i * step, 0), (2 * wide, w * step, 0.02))
        make("Grid", bm, colour).location.z = -0.04 if not major else -0.03


def area_objects(areas):
    """Each area as a flat fill and a rim (Data/Bosses: forward -Z)."""
    fill, rim = bmesh.new(), bmesh.new()
    for a in areas:
        yaw = math.radians(a.get("yaw") or 0)

        def at(x, z, a=a, yaw=yaw):
            c, s = math.cos(yaw), math.sin(yaw)
            return V((a["x"] + x * c + z * s, 0, a["z"] - x * s + z * c))

        shape = a["shape"]
        loops = []
        if shape == "line":
            w, n = (a.get("w") or 5) / 2, a.get("l") or 15
            loops = [[(-w, 0), (w, 0), (w, -n), (-w, -n)]]
        else:
            r = a.get("r") or 8
            half = math.radians(a["an"] / 2) if shape == "cone" else math.pi
            pts = [(-math.sin(-half + 2 * half * i / 48) * r, -math.cos(-half + 2 * half * i / 48) * r) for i in range(49)]
            loops = [([(0, 0)] if shape == "cone" else []) + pts]
            if shape == "ring":
                loops.append([(x * a["ir"] / r, z * a["ir"] / r) for x, z in pts])
        for loop in loops:
            q = [at(*p) for p in loop]
            for p0, p1 in zip(q, q[1:] + q[:1]):
                if (p1 - p0).length > 1e-3:
                    d = p1 - p0
                    box(rim, (p0 + p1) / 2 + Vector((0, 0, 0.05)), (0.3, d.length + 0.2, 0.06),
                        Matrix.Rotation(math.atan2(-d.x, d.y), 3, "Z"))
        if shape == "ring":
            o, i = [at(*p) for p in loops[0]], [at(*p) for p in loops[1]]
            for k in range(len(o) - 1):
                fill.faces.new([fill.verts.new(p) for p in (o[k], o[k + 1], i[k + 1], i[k])])
        else:
            fill.faces.new([fill.verts.new(at(*p)) for p in loops[0]])
    f = make("AreaFill", fill, "#6E4A2A")
    f.location.z = 0.03
    return f, make("AreaRim", rim, "#FF9A2E")


def discs(film):
    """Shadows on the ground: under the body and each foot (small and sharp when it stands, gone when it flies)."""
    out = []
    size = film["metrics"]["legLength"]
    for key, r in (("Hips", 0.3), ("LeftFoot", 0.2), ("RightFoot", 0.2)):
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=r * size)
        out.append((make("Shadow", bm, "#232733" if key == "Hips" else "#12141B"), key))
    return out


def figure():
    bm = bmesh.new()
    limb(bm, (0, 0, 0.5), (0, 0, 3.3), 0.75, 0.95, 10)
    limb(bm, (0, 0, 4.75), (0, 0, 4.8), 0.65, 0.65, 10)
    return make("Player", bm, "#3F8CFF")


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def look_at(cam, eye, target):
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()


def segment(film, t):
    seg = film.get("segments")
    if not seg or t < 0 or t > seg["R"]:
        return None
    for k in "ASHFR":
        if t < seg[k] - 1e-6:
            return k
    return "R"


def picks_of(film):
    """10 frames: the stance, the anticipation, the strike, the hit, after it, the end."""
    times = [f["t"] for f in film["frames"]]

    def near(t):
        return min(range(len(times)), key=lambda i: abs(times[i] - t))

    seg = film.get("segments")
    if not seg:
        n = len(times)
        return sorted({round(i * (n - 1) / 9) for i in range(10)}), None
    hit = film["hit"]
    end = seg["R"]
    want = [0.0] + [seg["A"] * k for k in (0.3, 0.6, 0.85, 1.0)] + [hit]
    if film.get("hold") and seg["H"] > hit + 0.2:
        want += [hit + (seg["H"] - hit) * 0.5, seg["H"]] + [seg["F"], (seg["F"] + end) / 2]
    elif film["what"] in ("śmierć", "wejście"):
        want += [hit + (end - hit) * k for k in (0.25, 0.5, 0.75, 1)]
    else:
        want += [hit + (seg["F"] - hit) * 0.4, seg["F"], (seg["F"] + end) / 2, end]
    picks = sorted({near(t) for t in want})
    while len(picks) < 10:
        gaps = max(range(len(picks) - 1), key=lambda i: picks[i + 1] - picks[i])
        mid = (picks[gaps] + picks[gaps + 1]) // 2
        if mid in picks:
            break
        picks = sorted(picks + [mid])
    return picks, near(hit)


def film_one(film, out, size, mp4):
    cam = scene(size)
    boss = Boss(film)
    frames = film["frames"]
    H = film["height"]
    pts = [V(row[:3]) for f in frames for row in f["b"].values()] + [V(f["tip"]) for f in frames]
    walk = film.get("state") == "walk"
    roots = [f["root"] for f in frames]
    zs = [r[2] for r in roots] + [f["player"][1] for f in frames]
    ground(min(zs) - 60 - H, max(zs) + 60 + H, 1 if H < 30 else 2, 60 + H)
    if film["areas"]:
        fill, rim = area_objects(film["areas"])
    else:
        fill = rim = None
    man = figure()
    shadows = discs(film)
    L = film["metrics"]["legLength"]
    # the side view: everything the boss does (within reason), from the weapon's side
    span = 1.32 * H
    ys = [p.y for p in pts] + ([-film["dist"]] if film["dist"] <= 14 and not walk else [])
    if film["boss"] == "vaelgrath":  # (the tail and the snout hang off the joints)
        ys += [max(ys) + 1.1 * L, min(p.y for p in pts) - 0.4 * L]
    if walk:
        ys = [-H * 0.5, H * 0.5]
    y0, y1 = max(min(ys), -1.6 * H - 20), min(max(ys), 1.7 * H)
    z1 = min(max(p.z for p in pts), 2.2 * H + (14 if film.get("flying") else 0))
    z1 = max(z1, H * 0.8)
    span = max(y1 - y0, z1 * 1.05, H) * 1.12
    side_mid = Vector((0, (y0 + y1) / 2, span * 0.42))
    left = bool(film.get("weapon") and film["weapon"]["hand"].startswith("Left"))
    # (the trail of the tip, a third of a second)
    trail = bpy.data.curves.new("Trail", "CURVE")
    trail.dimensions = "3D"
    trail.bevel_depth = 0.012 * H
    trail.materials.append(material("#FF3B3B", "#FF3B3B"))
    trail_ob = bpy.data.objects.new("Trail", trail)
    bpy.context.scene.collection.objects.link(trail_ob)
    top = min(max(max(p.z for p in pts), H), 1.9 * H)
    far = max(film["dist"] + CAMERA_BEHIND, 1.3 * top / (2 * math.tan(FOV / 2)))

    picks, hit_frame = picks_of(film)
    tmp = tempfile.mkdtemp(prefix="bossfilm_")
    big, small, tiny = font(max(13, size // 26)), font(max(11, size // 34)), font(12)
    cells = {}
    todo = range(len(frames)) if mp4 else picks
    seg = film.get("segments")
    t0, t1 = frames[0]["t"], frames[-1]["t"]
    for f in todo:
        fr = frames[f]
        t = fr["t"]
        boss.pose(fr)
        for k, (ob, key) in enumerate(shadows):
            p = V(fr["b"][key][:3])
            high = max(0.0, p.z - film["rest"][key][1]) / L
            size_k = max(0.05, 1 - high * (1.2 if k else 0.3))
            ob.location = (p.x, p.y, 0.05 + 0.01 * k)
            ob.scale = (size_k, size_k, 1)
        man.location = V((fr["player"][0], 0, fr["player"][1]))
        if fill:
            shown = t >= -1e-6 and t <= film["windup"] + 0.25
            fill.hide_render = rim.hide_render = not shown
            now = t >= film["windup"] - 0.5 / film["fps"]
            fill.data.materials[0] = material("hitFill", "#C99A2E") if now else material("#6E4A2A", "#6E4A2A")
            rim.data.materials[0] = material("hitRim", "#FFE27A") if now else material("#FF9A2E", "#FF9A2E")
        trail.splines.clear()
        tail = [V(frames[k]["tip"]) for k in range(max(0, f - 9), f + 1)]
        tail = [p for i, p in enumerate(tail) if i == len(tail) - 1 or (tail[i + 1] - p).length < H * 0.9]
        if len(tail) > 1 and seg:
            sp = trail.splines.new("POLY")
            sp.points.add(len(tail) - 1)
            for i, p in enumerate(tail):
                sp.points[i].co = (*p, 1)
                sp.points[i].radius = 0.15 + 0.85 * i / (len(tail) - 1)
        rx, ry, rz = fr["root"]
        images = []
        for view in ("gracz", "bok"):
            if view == "gracz":
                cam.data.type = "PERSP"
                cam.data.angle = FOV
                base = V((0, 0, rz if walk else 0))
                look_at(cam, base + Vector((-far * 0.22, -far, 15 + 0.12 * H)), base + Vector((0, 0, top * 0.44)))
            else:
                cam.data.type = "ORTHO"
                cam.data.ortho_scale = span
                mid = side_mid + V((0, 0, rz if walk else 0))
                look_at(cam, mid + Vector(((1 if left else -1) * 500, 0, 110)), mid)
            path = os.path.join(tmp, f"{view}.png")
            bpy.context.scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            images.append(Image.open(path).convert("RGB"))
        s = segment(film, t)
        if f in picks:
            cells[f] = images
        if not mp4:
            continue
        im = Image.new("RGB", (size * 2, size + 40), (18, 20, 28))
        im.paste(images[0], (0, 0))
        im.paste(images[1], (size, 0))
        d = ImageDraw.Draw(im)
        d.line([(size, 0), (size, size)], fill=(18, 20, 28), width=2)
        d.text((10, 8), film["id"], font=big, fill=(240, 240, 245))
        d.text((10, 8 + size // 20), f"{film['what']}   {t:0.2f} s", font=small, fill=(200, 205, 215))
        d.text((size + 10, 8), "z boku", font=small, fill=(200, 205, 215))
        if film["estimated"]:
            d.text((size + 10, size - 22), "SZKIELET PRZYBLIŻONY (brak zrzutu)", font=small, fill=(240, 130, 110))
        if (fr.get("fade") or 0) > 0.05:
            d.text((10, size - 22), f"zanik {round(fr['fade'] * 100)}%", font=small, fill=(200, 170, 240))
        if seg:
            def x(tt):
                return 10 + (size * 2 - 20) * (tt - t0) / (t1 - t0)
            a = 0.0
            for k in "ASHFR":
                if seg[k] > a + 1e-4:
                    d.rectangle([x(a), size + 8, x(seg[k]), size + 24], fill=SEG_COL[k])
                    if x(seg[k]) - x(a) > 70:
                        d.text((x(a) + 4, size + 9), SEG_PL[k], font=tiny, fill=(255, 255, 255))
                    a = seg[k]
            d.rectangle([x(film["windup"]) - 1, size + 4, x(film["windup"]) + 1, size + 30], fill=(255, 215, 90))
            d.rectangle([x(t) - 1, size + 2, x(t) + 1, size + 34], fill=(255, 255, 255))
        if f == hit_frame:
            for k in range(6):
                d.rectangle([k, k, size * 2 - 1 - k, size - 1 - k], outline=(240, 195, 70))
            d.text((size - 90, size - 34), "CIOS", font=big, fill=(255, 215, 90))
        im.save(os.path.join(tmp, f"f{f:04d}.png"), compress_level=1)

    sheet(film, picks, hit_frame, cells, os.path.join(out, film["id"] + "_klatki.png"))
    if mp4:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-threads", "1", "-stream_loop", "1", "-framerate",
                        str(film["fps"]), "-i", os.path.join(tmp, "f%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "27", "-preset", "veryfast", "-movflags", "+faststart",
                        os.path.join(out, film["id"] + ".mp4")], check=True)
    shutil.rmtree(tmp)


def sheet(film, picks, hit_frame, cells, path):
    """5 columns, the frames 1-5 and 6-10, each block the player's view over the side view."""
    c, head, foot = 340, 26, 62
    rows = math.ceil(len(picks) / 5)
    im = Image.new("RGB", (5 * c, rows * (2 * c + head) + foot), (18, 20, 28))
    d = ImageDraw.Draw(im)
    f16, f14 = font(16), font(14)
    for i, f in enumerate(picks):
        x, y = (i % 5) * c, (i // 5) * (2 * c + head)
        t = film["frames"][f]["t"] + 0.0
        t = 0.0 if abs(t) < 0.005 else t
        s = segment(film, t)
        gold = f == hit_frame
        text = f"{t:0.2f} s  " + ("CIOS" if gold else SEG_PL[s] if s else ("postawa" if film.get("hit") else ""))
        d.text((x + 6, y + 4), text, font=f16, fill=(255, 215, 90) if gold else (215, 220, 230))
        for j, im2 in enumerate(cells[f]):
            im.paste(im2.resize((c - 2, c - 2), Image.LANCZOS), (x + 1, y + head + j * c + 1))
        if gold:
            d.rectangle([x, y + head, x + c - 1, y + head + 2 * c - 1], outline=(255, 205, 70), width=5)
    m = film["metrics"]
    y = rows * (2 * c + head)
    line = f"{film['id']}  [{film['what']}]"
    if film.get("hit"):
        line += f"  windup {m['windup']:.2f} s, cios {m['strikeEnd']:.2f} s, czubek najszybszy {m['peakAt']:.2f} s"
        line += f", widać od {m['gatherAt']:.2f} s, bezruch {m['still']:.2f} s"
        line += f", klip {film['clip']}" if film.get("clip") else ", klucze"
    d.text((8, y + 6), line, font=f14, fill=(235, 235, 240))
    line = f"ślizg {m['slide']} st., pod ziemią {m['under']} st., skok {m['jump']}°/kl. ({m['jumpKey']} {m['jumpAt']} s)"
    if m["clip"] > 0:
        line += f", w tułowiu: {m['clipWhat']} {m['clip']} st. przez {m['clipSeconds']} s"
    if m.get("near"):
        line += f", najbliższy ruch: {m['near']} ({m['nearBy']})"
    if film.get("estimated"):
        line += "  SZKIELET PRZYBLIŻONY"
    if film.get("note"):
        line += "  !! " + film["note"]
    d.text((8, y + 30), line, font=f14, fill=(190, 200, 215))
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", type=int, default=480)
    ap.add_argument("--no-mp4", action="store_true")
    ap.add_argument("--part", default="0/1", help="i/n: every n-th film from the i-th")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    i, n = map(int, args.part.split("/"))
    with open(args.film) as fh:
        films = json.load(fh)
    for film in films[i::n]:
        film_one(film, args.out, args.size, not args.no_mp4)
        print("filmed", film["id"], flush=True)


if __name__ == "__main__":
    main()
