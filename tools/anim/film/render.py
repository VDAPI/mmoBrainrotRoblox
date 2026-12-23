"""Skill-motion film (animacje umiejętności, 2026-12-22): films Data/SkillMotions motions on body B in the cloud.

Input: the JSON of tools/anim/film/dump.luau (poses sampled through Logic/SkillPose, the same degrees the game's
AnimationController turns into Motor6D transforms via Anim/JointPose). For every motion it writes into OUT:
  <id>.mp4        the motion twice (two views side by side: front 3/4 and side), 30 fps, the hit / release / land
                  frames marked with a gold frame and a label;
  <id>_klatki.png a sheet for critics and agents that cannot watch a film: 10 frames (rest, keys spread over the
                  motion, the event frame always in) in two rows (front 3/4, side), each with its time.

Joints like the game (Anim/JointPose.transform): a joint's angles (degrees) build q = CFrame.fromEulerAnglesYXZ(x, y, z)
in the parent part's frame at the joint's pivot (knees: q = Rx(-bend)); the root also moves by (0, lift, -forward).
Roblox axes: +X the character's right, +Y up, +Z back. Blender (lclib, body B): +Z up, the figure faces -Y, its left
is +X, so a Roblox vector (x, y, z) is (-x, z, y) here.

Weapons (Data/WeaponLooks.MOUNTS): FORWARD (swords, maces, crossbows) point along the hand's -Z (forward when the arm
hangs), UPRIGHT (staffs, bows) along the hand's +Y; bows and crossbows sit in the left hand.

    python3 -I tools/anim/film/render.py --film /tmp/film.json --templates DIR --out DIR
        [--ids a,b] [--weapon id=kind,...] [--size 480] [--no-mp4] [--label "v2"] [--headroom 0]

Fast Workbench renders (shadows, cavity, own colours); the look of the figure is not under review, the motion is.
"""

import argparse
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "postac"))
sys.path.insert(0, os.path.join(TOOLS, "layered"))

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402

# Roblox -> Blender axes
M3 = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
M4 = M3.to_4x4()

# joint name (motion) -> (Roblox Motor6D name, child part, parent part)
JOINTS = {
    "root": ("Root", "LowerTorso", None),
    "waist": ("Waist", "UpperTorso", "LowerTorso"),
    "neck": ("Neck", "Head", "UpperTorso"),
    "rShoulder": ("RightShoulder", "RightUpperArm", "UpperTorso"),
    "rElbow": ("RightElbow", "RightLowerArm", "RightUpperArm"),
    "rWrist": ("RightWrist", "RightHand", "RightLowerArm"),
    "lShoulder": ("LeftShoulder", "LeftUpperArm", "UpperTorso"),
    "lElbow": ("LeftElbow", "LeftLowerArm", "LeftUpperArm"),
    "lWrist": ("LeftWrist", "LeftHand", "LeftLowerArm"),
    "rHip": ("RightHip", "RightUpperLeg", "LowerTorso"),
    "rKnee": ("RightKnee", "RightLowerLeg", "RightUpperLeg"),
    "lHip": ("LeftHip", "LeftUpperLeg", "LowerTorso"),
    "lKnee": ("LeftKnee", "LeftLowerLeg", "LeftUpperLeg"),
}
# parts in parent-first order, with the joint that drives each and its parent part
PART_ORDER = [
    ("LowerTorso", "root", None),
    ("UpperTorso", "waist", "LowerTorso"),
    ("Head", "neck", "UpperTorso"),
    ("RightUpperArm", "rShoulder", "UpperTorso"),
    ("RightLowerArm", "rElbow", "RightUpperArm"),
    ("RightHand", "rWrist", "RightLowerArm"),
    ("LeftUpperArm", "lShoulder", "UpperTorso"),
    ("LeftLowerArm", "lElbow", "LeftUpperArm"),
    ("LeftHand", "lWrist", "LeftLowerArm"),
    ("RightUpperLeg", "rHip", "LowerTorso"),
    ("RightLowerLeg", "rKnee", "RightUpperLeg"),
    ("RightFoot", None, "RightLowerLeg"),
    ("LeftUpperLeg", "lHip", "LowerTorso"),
    ("LeftLowerLeg", "lKnee", "LeftUpperLeg"),
    ("LeftFoot", None, "LeftLowerLeg"),
]

CLASS_WEAPON = {"Warrior": "sword1h", "Hunter": "bow", "Cleric": "mace1h", "Mage": "staff"}
CLASS_SHIRT = {"Warrior": "#A8443C", "Hunter": "#5F8A4C", "Cleric": "#D9C99A", "Mage": "#4A66B8"}
LEFT_HAND = {"bow", "shortbow", "crossbow", "shield"}
# Data/WeaponLooks.REST_POSES / restOf: the held weapon's rest grip, shown before the motion; it fades out of the
# motion's arm and back in with its recovery (Logic/SkillPose.withGrip).
REST_POSES = {
    "ready": {"rShoulder": [12, 0, 8], "rElbow": [55, 0, 0], "rWrist": [-27, 0, 0]},
    "heavy": {"rShoulder": [14, 0, 10], "rElbow": [62, 0, 0], "rWrist": [-24, 0, 0]},
    "upright": {"rShoulder": [8, 0, 10], "rElbow": [82, 0, 0], "rWrist": [-80, 0, 0]},
}
REST_OF = {"sword1h": "ready", "mace1h": "ready", "scepter": "ready", "sword2h": "heavy", "staff": "upright", "wand": "ready"}  # bows: left hand, none
PRE_ROLL = 0.3  # seconds of standing in the rest grip before the cast
EVENT_LABEL = {"hit": "TRAFIENIE", "release": "WYPUSZCZENIE", "land": "LĄDOWANIE"}


def rx(a):
    return Matrix.Rotation(a, 4, "X")


def ry(a):
    return Matrix.Rotation(a, 4, "Y")


def rz(a):
    return Matrix.Rotation(a, 4, "Z")


def joint_q(joint, v):
    """Anim/JointPose.transform's q, in Roblox axes (4x4)."""
    x = v[0] if len(v) > 0 else 0.0
    y = v[1] if len(v) > 1 else 0.0
    z = v[2] if len(v) > 2 else 0.0
    if joint in ("rKnee", "lKnee"):
        return rx(math.radians(-x))
    q = ry(math.radians(y)) @ rx(math.radians(x)) @ rz(math.radians(z))  # fromEulerAnglesYXZ
    if joint == "root":
        lift = v[3] if len(v) > 3 else 0.0
        fwd = v[4] if len(v) > 4 else 0.0
        q = Matrix.Translation((0, lift, -fwd)) @ q
    return q


def to_blender(m):
    return M4 @ m @ M4.transposed()


def part_worlds(pose, pivots):
    """Each part's rest -> posed transform (Blender axes, world) for a pose {joint: values}."""
    out = {}
    for part, joint, parent in PART_ORDER:
        base = out[parent] if parent else Matrix.Identity(4)
        if joint and joint in pose:
            p = pivots[JOINTS[joint][0]]
            q = to_blender(joint_q(joint, pose[joint]))
            local = Matrix.Translation(p) @ q @ Matrix.Translation(-p)
        else:
            local = Matrix.Identity(4)
        out[part] = base @ local
    return out


def apply_pose(arm, pose, pivots):
    W = part_worlds(pose, pivots)
    bones = arm.data.bones
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    for bname, parent in lclib.BONES:
        if bname not in W:
            continue
        L = bones[bname].matrix_local
        Wp = W.get(parent, Matrix.Identity(4)) if parent in W else Matrix.Identity(4)
        arm.pose.bones[bname].matrix_basis = L.inverted() @ Wp.inverted() @ W[bname] @ L
    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------------------------------------------
# weapons (built at rest around the grip, then skinned to the hand)


def mat(name, hexc):
    return cialo_b.material(name, hexc, 0.5)


def box(bm, centre, size, rot=None):
    geom = bmesh.ops.create_cube(bm, size=1.0)
    verts = geom["verts"]
    S = Matrix.Diagonal((*size, 1.0))
    T = Matrix.Translation(centre) @ (rot or Matrix.Identity(4)) @ S
    bmesh.ops.transform(bm, matrix=T, verts=verts)
    return verts


def cyl(bm, a, b, r, seg=10):
    a, b = Vector(a), Vector(b)
    d = b - a
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length)
    rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ rot, verts=geom["verts"])


def weapon_object(kind, grip, side):
    """A simple weapon mesh at rest in Blender axes; `grip` the hand's grip point. Returns (object, materials)."""
    me = bpy.data.meshes.new("W_" + kind)
    parts = []  # (bmesh builder, material index)
    steel, wood, gold, gem = mat("W_Steel", "#B9C0C8"), mat("W_Wood", "#5A3B22"), mat("W_Gold", "#C8A04A"), mat(
        "W_Gem", "#6FB7FF")
    for m in (steel, wood, gold, gem):
        me.materials.append(m)
    bm = bmesh.new()
    fwd = Vector((0, -1, 0))  # Roblox -Z (forward) in Blender
    up = Vector((0, 0, 1))
    g = Vector(grip)
    tag = []

    def mark(start, idx):
        for f in bm.faces[start:]:
            f.material_index = idx

    def faces():
        bm.faces.ensure_lookup_table()
        return len(bm.faces)

    if kind in ("sword1h", "sword2h"):
        n = 1.0 if kind == "sword1h" else 1.4
        s = faces()
        cyl(bm, g - fwd * 0.35, g + fwd * 0.2, 0.07)
        mark(s, 1)
        s = faces()
        # Data/WeaponLooks: the blade's width runs up the hand (edge up), its thickness across it
        box(bm, g + fwd * 0.26, (0.12, 0.12, 0.7))
        mark(s, 2)
        s = faces()
        box(bm, g + fwd * (0.3 + 1.6 * n), (0.05, 3.2 * n, 0.26))
        mark(s, 0)
    elif kind == "mace1h":
        s = faces()
        cyl(bm, g - fwd * 0.3, g + fwd * 1.5, 0.07)
        mark(s, 1)
        s = faces()
        box(bm, g + fwd * 1.7, (0.45, 0.6, 0.45))
        box(bm, g + fwd * 1.7, (0.65, 0.25, 0.25))
        box(bm, g + fwd * 1.7, (0.25, 0.25, 0.65))
        mark(s, 0)
    elif kind == "scepter":
        s = faces()
        cyl(bm, g - fwd * 0.3, g + fwd * 1.3, 0.06)
        mark(s, 2)
        s = faces()
        box(bm, g + fwd * 1.5, (0.3, 0.42, 0.3), Matrix.Rotation(math.radians(45), 4, "Y"))
        mark(s, 3)
    elif kind == "wand":
        # Data/WeaponLooks.list.wand: a short stick, its tip 1.4 studs ahead of the fist
        s = faces()
        cyl(bm, g - fwd * 0.2, g + fwd * 1.3, 0.06)
        mark(s, 1)
        s = faces()
        box(bm, g + fwd * 1.2, (0.2, 0.12, 0.2))
        mark(s, 2)
        s = faces()
        box(bm, g + fwd * 1.42, (0.28, 0.28, 0.28), Matrix.Rotation(math.radians(45), 4, "Y"))
        mark(s, 3)
    elif kind == "shield":
        # Data/WeaponLooks.MOUNTS.shield: face outwards, along the forearm (left hand)
        s = faces()
        box(bm, g + Vector((0.32, 0, 0.55)), (0.1, 1.5, 1.9))
        mark(s, 1)
        s = faces()
        box(bm, g + Vector((0.38, 0, 0.55)), (0.04, 0.5, 0.5))
        mark(s, 2)
    elif kind in ("staff", "holystaff"):
        s = faces()
        cyl(bm, g - up * 2.2, g + up * 2.4, 0.08)
        mark(s, 1)
        s = faces()
        box(bm, g + up * 2.75, (0.32, 0.32, 0.5), Matrix.Rotation(math.radians(45), 4, "Z"))
        mark(s, 3)
    elif kind in ("bow", "shortbow"):
        s = faces()
        pts = []
        half = 2.1 if kind == "bow" else 1.6
        for i in range(13):
            a = math.radians(-70 + i * (140 / 12))
            pts.append(g + up * (half * math.sin(a)) + fwd * (0.75 * math.cos(a) - 0.45))
        for a, b in zip(pts, pts[1:]):
            cyl(bm, a, b, 0.06, 6)
        mark(s, 1)
        s = faces()
        cyl(bm, pts[0], pts[-1], 0.015, 4)
        mark(s, 2)
    elif kind == "crossbow":
        s = faces()
        box(bm, g + fwd * 0.6, (0.2, 2.0, 0.22))
        mark(s, 1)
        s = faces()
        box(bm, g + fwd * 1.4, (2.0, 0.12, 0.1))
        mark(s, 0)
    me_bm = bm
    me_bm.to_mesh(me)
    bm.free()
    ob = lclib.link(bpy.data.objects.new("Weapon_" + kind, me))
    return ob


# ---------------------------------------------------------------------------------------------------------------
# scene


def setup(size):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_shadows = True
    sh.shadow_intensity = 0.55
    sh.show_cavity = False  # 2x slower on CPU for little gain
    sh.background_type = "VIEWPORT" if hasattr(sh, "background_type") else sh.background_type
    sc.display.light_direction = (0.45, -0.55, 0.7)
    sc.display.shadow_shift = 0.05
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = 0.9
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.image_settings.compression = 0
    sc.render.film_transparent = False
    world = bpy.data.worlds.new("w")
    world.color = (0.16, 0.19, 0.27)
    sc.world = world
    try:
        sh.background_type = "WORLD"
    except Exception:
        pass
    # ground with a stud grid (foot slides and steps read against it)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=14)
    me = bpy.data.meshes.new("Ground")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(cialo_b.material("Ground", "#6A7284", 0.9))
    g = lclib.link(bpy.data.objects.new("Ground", me))
    g.location.z = cialo_b.GROUND - 0.002
    lines = bmesh.new()
    for i in range(-7, 8):
        box(lines, (i * 2.0, 0, 0), (0.03, 28, 0.004))
        box(lines, (0, i * 2.0, 0), (28, 0.03, 0.004))
    lm = bpy.data.meshes.new("Grid")
    lines.to_mesh(lm)
    lines.free()
    lm.materials.append(cialo_b.material("GridLine", "#7F889C", 0.9))
    gl = lclib.link(bpy.data.objects.new("Grid", lm))
    gl.location.z = cialo_b.GROUND
    cam = lclib.link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 8.4
    sc.camera = cam
    return cam


ALL_VIEWS = {"gra": 150.0, "przod": -38.0, "bok": -90.0}  # gra: from behind, like the player's camera
TILT = {"gra": 0.55}
VIEWS = {"przod": -38.0, "bok": -90.0}
CENTRE = Vector((0, -0.6, 0.35))  # what the camera looks at (see headroom)


def headroom(cam, studs):
    """Pulls the camera back for high jumps: `studs` more above the usual frame, its bottom edge stays (0 = no change)."""
    cam.data.ortho_scale += studs
    CENTRE.z += studs / 2


def aim(cam, view):
    yaw = math.radians(VIEWS[view])
    d = Vector((math.sin(yaw), -math.cos(yaw), TILT.get(view, 0.22))).normalized()
    cam.location = CENTRE + d * 16
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def shoot(cam, view, path):
    aim(cam, view)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------------------------------------------


def font(size):
    from PIL import ImageFont

    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def event_at(motion, t, fps):
    for name in ("hit", "release", "land"):
        e = motion.get(name)
        if isinstance(e, (int, float)) and abs(t - e) < 0.5 / fps:
            return name
    return None


def with_rest(motion, kind):
    """The motion's frames with the rest grip: PRE_ROLL before, blended back in after the motion (times shift)."""
    rest = REST_POSES.get(REST_OF.get(kind, ""))
    fps = motion["fps"]
    frames, weights = motion["frames"], motion.get("weights") or [1] * len(motion["frames"])
    pre = round(PRE_ROLL * fps)

    def gripped(pose, share):
        if not rest or share <= 0:
            return pose
        out = dict(pose)
        for j, v in rest.items():  # Logic/SkillPose.withGrip
            a = pose.get(j, [0, 0, 0])
            out[j] = [a[i] + v[i] * share for i in range(3)]
        return out

    out = [gripped({}, 1) for _ in range(pre)]
    for f, (pose, w) in enumerate(zip(frames, weights)):
        if rest:
            pose = {**{j: [0, 0, 0] for j in rest if any(j in p for p in frames)}, **pose}
            free = {j: v for j, v in rest.items() if not any(j in p for p in frames)}
            pose = gripped(pose, 1 - w)
            pose.update(free)  # an arm the motion never moves keeps its grip
        out.append(pose)
    return out, pre / fps


def film(motion, cam, arm, pivots, out, size, label, mp4=True, kind=""):
    from PIL import Image, ImageDraw

    mid = motion["id"]
    fps = motion["fps"]
    frames, shift = with_rest(motion, kind)
    motion = dict(motion)
    for e in ("hit", "release", "land"):
        if isinstance(motion.get(e), (int, float)):
            motion[e] = motion[e] + shift
    tmp = os.path.join(out, "_tmp_" + mid)
    os.makedirs(tmp, exist_ok=True)
    big, small = font(22), font(16)
    evs = [n for n in ("hit", "release", "land") if isinstance(motion.get(n), (int, float))]
    # sheet picks: rest, 8 spread frames, every event frame
    n = len(frames)
    keep = {round(motion[e] * fps) for e in evs}
    picks = sorted(set([round(shift * fps) - 1] + [round(i * (n - 1) / 8) for i in range(1, 9)] + list(keep)))
    picks = [p for p in picks if 0 <= p < n]
    while len(picks) > 10:
        # drop the free frame of the closest pair
        gaps = sorted((picks[i + 1] - picks[i], i) for i in range(len(picks) - 1))
        for _, i in gaps:
            drop = picks[i + 1] if picks[i + 1] not in keep else (picks[i] if picks[i] not in keep else None)
            if drop is not None:
                picks.remove(drop)
                break
    sheet_cells = {}
    for f, pose in enumerate(frames):
        if not mp4 and f not in picks:
            continue  # the sheet alone needs only its frames
        apply_pose(arm, pose, pivots)
        row = []
        for view in VIEWS:
            p = os.path.join(tmp, f"{view}.png")
            shoot(cam, view, p)
            row.append(Image.open(p).convert("RGB"))
        t = f / fps
        ev = event_at(motion, t, fps)
        im = Image.new("RGB", (size * len(row), size), (20, 22, 30))
        for i, r in enumerate(row):
            im.paste(r, (size * i, 0))
        d = ImageDraw.Draw(im)
        if ev:
            for k in range(6):
                d.rectangle([k, k, size * len(row) - 1 - k, size - 1 - k], outline=(230, 180, 60))
            d.text((size - 190, size - 40), EVENT_LABEL[ev], font=big, fill=(240, 200, 90))
        d.text((12, 10), f"{mid}{('  ' + label) if label else ''}", font=big, fill=(235, 235, 240))
        d.text((12, 38), f"{t - shift + motion.get("offset", 0):0.2f} s", font=small, fill=(200, 205, 215))
        im.save(os.path.join(tmp, f"f{f:04d}.png"), compress_level=1)
        if f in picks:
            sheet_cells[f] = ([r.copy() for r in row], ev)
    # sheet
    cw = size // 2
    sheet = Image.new("RGB", (cw * len(picks), cw * len(VIEWS) + 30), (20, 22, 30))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(picks):
        cells, ev = sheet_cells[f]
        for j, c in enumerate(cells):
            sheet.paste(c.resize((cw, cw)), (i * cw, 30 + j * cw))
        col = (240, 200, 90) if ev else (215, 220, 230)
        d.text((i * cw + 6, 6), f"{f / fps - shift + motion.get("offset", 0):0.2f} s" + (f" {EVENT_LABEL[ev]}" if ev else ""), font=small, fill=col)
        if ev:
            d.rectangle([i * cw, 30, i * cw + cw - 1, 30 + len(VIEWS) * cw - 1], outline=(230, 180, 60), width=3)
    sheet.save(os.path.join(out, f"{mid}_klatki.png"))
    if mp4:
        # the motion twice, with a short still of rest between
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "1", "-framerate", str(fps), "-i",
                        os.path.join(tmp, "f%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26",
                        "-preset", "veryfast", "-movflags", "+faststart", os.path.join(out, f"{mid}.mp4")],
                       check=True)
    for fn in os.listdir(tmp):
        os.remove(os.path.join(tmp, fn))
    os.rmdir(tmp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", required=True)
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", default="")
    ap.add_argument("--weapon", default="", help="id=kind,... (sword1h, sword2h, mace1h, staff, bow, crossbow)")
    ap.add_argument("--size", type=int, default=400)
    ap.add_argument("--label", default="")
    ap.add_argument("--no-mp4", action="store_true")
    ap.add_argument("--views", default="przod,bok", help="of gra, przod, bok")
    ap.add_argument("--headroom", type=float, default=0.0, help="studs added above the frame, for high jumps")
    args = ap.parse_args()
    VIEWS.clear()
    VIEWS.update({v: ALL_VIEWS[v] for v in args.views.split(",")})
    os.makedirs(args.out, exist_ok=True)
    motions = json.load(open(args.film))
    if args.ids:
        want = set(args.ids.split(","))
        motions = [m for m in motions if m["id"] in want]
    over = dict(kv.split("=") for kv in args.weapon.split(",") if "=" in kv)

    lclib.clear()
    body = cialo_b.build(args.templates.rstrip("/") + "/")
    arm = body.arm
    # eyes, so the film shows where the face points
    lo, hi = body.part_boxes["Head"]
    bm = bmesh.new()
    for sx in (-1, 1):
        box(bm, ((lo.x + hi.x) / 2 + sx * 0.2, lo.y - 0.005, lo.z + 0.58 * (hi.z - lo.z)), (0.1, 0.03, 0.2))
    me = bpy.data.meshes.new("Eyes")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat("W_Eyes", "#1E1A1A"))
    lclib.skin_whole(lclib.link(bpy.data.objects.new("Eyes", me)), arm, "Head")
    cam = setup(args.size)
    headroom(cam, args.headroom)
    # pivots in Blender world (rest)
    pivots = {k: Vector(v) for k, v in cialo_b.JOINTS.items()}
    shirt = bpy.data.materials.get("B_Shirt")
    weapons = {}
    for m in motions:
        cls = m.get("class") or "Warrior"
        kind = over.get(m["id"]) or m.get("weapon") or CLASS_WEAPON.get(cls, "sword1h")
        show = {kind} | ({"shield"} if m.get("pool") == "onehand" and kind.endswith("1h") else set())
        for k in show:
            if k not in weapons:
                side = "Left" if k in LEFT_HAND else "Right"
                ob = weapon_object(k, body.att[f"{side}Grip_Att"], side)
                lclib.skin_whole(ob, arm, f"{side}Hand")
                weapons[k] = ob
        for k, ob in weapons.items():
            ob.hide_render = k not in show
        if shirt:
            shirt.diffuse_color = (*lclib.hex_rgb(CLASS_SHIRT.get(cls, "#35505E")), 1.0)
        film(m, cam, arm, pivots, args.out, args.size, args.label, not args.no_mp4, kind)
        print("filmed", m["id"], flush=True)


if __name__ == "__main__":
    main()
