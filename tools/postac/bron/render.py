"""Weapon effects on a dressed character, as the game draws them: the poses of a held weapon, its blows, the pieces of the
signature and the particles all come from the game's data (klatki.luau); Cycles draws the solids, the particles go over
them as in tools/postac/aury/aura.py. No bloom, so the game glows more.

    bpy-python -I render.py MODELS_DIR JOBS.json OUT_DIR
JOBS: [{ "name", "id", "ver": "stara|nowa|B|goly", "weapon", "t", "blow": seconds into the basic attack or null, "aim": the same but standing still,
         "sky": "noc|dzien|garderoba", "view": key of VIEWS, "glb",
         "shape"?: an odd shape of bronie.make, "size"?: [length, grip], "marks"?: Data/WeaponWork.Marks, "off"?: an off-hand,
         "model"?, "offmodel"?: a real weapon of the forge in place of the stand-in, `share`? times its size (BRON_MODELE: a
         folder with NAME.npz (v, f, uv in the Grip frame), rows.json (its box, work, pack) and PACK_color.png),
         "fit"?: false = as before 2026-12-25 (the repo in BRON_STARY gives the poses, the whole weapon is the effect's box) }]
"""
import json
import math
import os
import random
import subprocess
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
BEFORE = os.environ.get("BRON_STARY")
REAL = os.environ.get("BRON_MODELE")
ROWS = json.load(open(f"{REAL}/rows.json")) if REAL else {}
sys.path[:0] = [HERE, os.path.join(REPO, "tools", "postac", "aury")]
import aura  # noqa: E402
import bronie  # noqa: E402
import szkice  # noqa: E402
import tlo  # noqa: E402

G35 = 1080 / (2 * 35 * math.tan(math.radians(35)))
# yaw (0 = from the front, 90 = the weapon hand's side), rise, distance, target (x right, y up, z back), pixels per stud, size
VIEWS = {
    "bok": (118, 0.12, 20, (0.75, 0.8, -1.05), 67, (460, 460)),
    "wysoki": (118, 0.12, 20, (0.6, 1.5, -0.8), 58, (460, 460)),
    "blisko": (118, 0.12, 20, (0.6, 0.95, -0.9), 52, (400, 400)),
    "lewo": (-118, 0.12, 20, (-0.75, 0.2, -0.3), 67, (400, 400)),
    "zamach": (140, 0.16, 22, (0.4, 0.7, -0.8), 48, (460, 420)),
    "gra": (180, 0.38, 35, (0.2, 0.5, 0), G35, (240, 230)),
    "gra_bok": (128, 0.38, 35, (0.2, 0.5, 0), G35, (240, 230)),
    "ikona": (90, 0.0, 30, (0, 0, 0), 86, (512, 512)),
}
ROOT = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 1), (0, 0, 0, 1)))  # the game's root frame -> Blender
SHORT = {"dagger": ("sword1h", 1.75, 0.24)}  # not in the game yet: a short blade in the poses of a sword


def kit_once():
    """The face kit's points are the same every frame: made once (tools/faces/face_kit)."""
    fk = tlo.fb.face_kit
    make, kept = fk.build_all, {}

    def again():
        if not kept:
            make()
            kept.update(fk.PIECES)
        fk.PIECES.update(kept)
    fk.build_all = again


def lin(h):
    return (*aura.lin(aura.rgb(h)).tolist(),)


def angles(a):
    x, y, z = (math.radians(v) for v in a)
    return Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(z, 3, "Z")


def pose_of(info, job, frame=None):
    """Joint angles: the rest grip out of a fight (a bow and a crossbow have none: their stance in one), or the frame of the blow over it."""
    rest = info["rest"] if info.get("rest") else info["stance"]
    if frame is None:
        return rest
    row = info["blow"][max(0, min(len(info["blow"]) - 1, frame))]
    k, out = row["weight"], {}
    for joint, a in row["pose"].items():
        r = rest.get(joint, (0, 0, 0))
        out[joint] = [r[i] + (a[i] - r[i]) * k for i in range(3)]
    return out


class Arm:
    """The joints of the weapon's arm on this body, measured once, and the weapon's frame for any pose."""

    def __init__(self, rig, info):
        self.side = "Right" if info["hand"] == "right" else "Left"
        inv = ROOT.inverted()
        names = ("UpperTorso", self.side + "UpperArm", self.side + "LowerArm", self.side + "Hand")
        self.at = [inv @ (rig.matrix_world @ rig.data.bones[n].head_local) for n in names]
        x, y, z = (Vector(v) for v in info["basis"])
        self.mount = Matrix((x, y, z)).transposed()
        self.off = Vector(info.get("at", (0, 0, 0)))

    def frame(self, pose):
        s = self.side[0].lower()
        r = angles(pose.get("waist", (0, 0, 0)))
        p = self.at[0].copy()
        for k, joint in enumerate(("Shoulder", "Elbow", "Wrist")):
            p = p + r @ (self.at[k + 1] - self.at[k])
            r = r @ angles(pose.get(s + joint, (0, 0, 0)))
        return Matrix.Translation(p + r @ self.off) @ (r @ self.mount).to_4x4()


def bend(rig, pose):
    """The figure into the pose; what is stuck to the head follows it."""
    c = ROOT.to_3x3()
    chain = {"UpperTorso": (None, "waist")}
    for s, l in (("Right", "r"), ("Left", "l")):
        chain[s + "UpperArm"] = ("UpperTorso", l + "Shoulder")
        chain[s + "LowerArm"] = (s + "UpperArm", l + "Elbow")
        chain[s + "Hand"] = (s + "LowerArm", l + "Wrist")
    turned = {None: Matrix.Identity(3)}
    head = rig.pose.bones["Head"]
    bpy.context.view_layer.update()
    before = head.matrix.copy()
    for name, (up, joint) in chain.items():
        own = angles(pose.get(joint, (0, 0, 0)))
        base = turned[up]
        turned[name] = base @ own
        d = (c @ (base @ own @ base.transposed()) @ c.transposed()).to_4x4()
        bone = rig.pose.bones[name]
        bpy.context.view_layer.update()
        at = Matrix.Translation(bone.matrix.translation.copy())
        bone.matrix = at @ d @ at.inverted() @ bone.matrix
    bpy.context.view_layer.update()
    move = rig.matrix_world @ head.matrix @ before.inverted() @ rig.matrix_world.inverted()
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.parent and not any(m.type == "ARMATURE" for m in o.modifiers) and o.name != "Plane":
            o.matrix_world = move @ o.matrix_world


# materials ---------------------------------------------------------------------------------------------------------------
def shader(name, color, rough=0.5, metal=0.0, emit=0.0, alpha=1.0, picture=None, fresnel=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if picture:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = picture
        nt.links.new(t.outputs[0], b.inputs["Base Color"])
    out, last = nt.nodes["Material Output"], b.outputs[0]
    if emit:
        e = nt.nodes.new("ShaderNodeEmission")
        e.inputs[0].default_value, e.inputs[1].default_value = (*color, 1), emit
        last = e.outputs[0]
    if alpha < 1 or fresnel:
        t, mix = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        if fresnel:  # ForceField: bright at the silhouette, a faint net inside
            f, mul = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMath")
            f.inputs[0].default_value = 0.45
            mul.operation, mul.inputs[1].default_value = "MULTIPLY_ADD", alpha
            mul.inputs[2].default_value = 0.16 * alpha
            nt.links.new(f.outputs[1], mul.inputs[0])
            nt.links.new(mul.outputs[0], mix.inputs[0])
        nt.links.new(t.outputs[0], mix.inputs[1])
        nt.links.new(last, mix.inputs[2])
        last = mix.outputs[0]
    nt.links.new(last, out.inputs[0])
    return m


def solid(name, points, faces, mat, matrix, wind=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(points, [], faces)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.matrix_world = matrix
    bpy.context.scene.collection.objects.link(o)
    o.visible_shadow = False  # CastShadow is off for the weapon and its effect
    if not wind:
        return o
    # every closed part wound outwards
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return o


class Real:
    """A weapon model of the forge: the points and faces like a part of bronie.make, its picture, box and row."""

    def __init__(self, name, share=1.0):
        d, self.row = np.load(f"{REAL}/{name}.npz"), ROWS[name]
        v = d["v"] * share
        self.lo, self.hi = v.min(0).tolist(), v.max(0).tolist()
        self.points, self.faces, self.uv = [tuple(p) for p in v.tolist()], [tuple(q) for q in d["f"].tolist()], d["uv"]
        w = self.row["work"]
        self.work = {"from": [c * share for c in w["from"]], "to": [c * share for c in w["to"]], "width": w["width"] * share}
        self.length, self.grip = self.row["length"] * share, self.row["grip"]
        self.parts = [((self.points, self.faces), "#8A8F98", 1)]

    def show(self, name, at):
        picture = bpy.data.images.load(f"{REAL}/weapons_m{self.row['pack']}_color.png", check_existing=True)
        o = solid(name, self.points, self.faces, shader(name, (1, 1, 1), 0.5, 0.15, picture=picture), at, False)
        layer = o.data.uv_layers.new(name="UVMap")
        for poly in o.data.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                layer.data[li].uv = (self.uv[vi][0], 1 - self.uv[vi][1])


def ghost(o):
    o["ghost"] = 1  # particles are seen through it: the glow's copy, ribbons
    o.visible_shadow = False


class Particles(aura.Aura):
    """The layers of a weapon effect: born in the weapon's box or at the signature's heart, flying in the world."""

    def __init__(self, entry, layers, frame, box, heart, seed):
        self.layers, self.c = layers, (aura.rgb(entry["color"]), aura.rgb(entry["color2"]))
        self.f, self.box, self.heart, self.seed, self.stand = frame, box, heart, seed, {}

    def tint(self, l, u, painted, preview):
        return aura.rgb(l["tone"]) if l.get("tone") else super().tint(l, u, painted, preview)

    def alive(self, t, run=False, preview=False):
        out = []
        for i, l in enumerate(self.layers):
            f = l.get("hand", self.f)
            r3 = f.to_3x3()
            for n in range(math.floor((t - l["life"][1]) * l["rate"]) - 1, math.ceil(t * l["rate"]) + 1):
                rng = random.Random(f"{self.seed}/{i}/{n}")
                age, life = t - n / l["rate"], rng.uniform(*l["life"])
                if not 0 <= age < life:
                    continue
                if l.get("sign") and self.heart:
                    p = Vector(self.heart)
                elif l.get("place"):  # Logic/WeaponWork.places
                    spot, size, shape = l["place"]
                    if shape == "rim":
                        a = rng.uniform(0, math.tau)
                        q = (size[0] / 2 * math.cos(a), 0, size[2] / 2 * math.sin(a))
                    elif shape == "ball":
                        q = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized() * size[0] / 2
                    else:
                        q = [rng.uniform(-s / 2, s / 2) for s in size]
                    p = spot @ Vector(q)
                else:
                    p = Vector([rng.uniform(a, b) for a, b in zip(*self.box)])
                way = {"down": Vector((0, -1, 0))}.get(l["dir"], Vector((0, 1, 0)))
                spread = math.radians(min(180, l["spread"]))
                c = rng.uniform(math.cos(spread), 1)
                s, a = math.sqrt(1 - c * c), rng.uniform(0, math.tau)
                v = Vector((s * math.cos(a), c * way.y, s * math.sin(a))) * l["speed"] * rng.uniform(0.5, 1)
                pos = f @ p + r3 @ v * age + Vector((0, l["rise"], 0)) * age * age / 2
                u = age / life
                size = l["size"][0] + (l["size"][1] - l["size"][0]) * u
                tilt = l.get("tilt")
                roll = (math.radians(rng.uniform(-tilt, tilt)) if tilt else rng.uniform(0, math.tau)) + math.radians((l.get("spin") or 0) * rng.uniform(-1, 1)) * age
                out.append((l, u, pos, size, roll))
        return out


def dressed(marks, work, share, hand=None):
    """The layers as Util/CosmeticLook.dressWork puts them on the working part."""
    out = []
    if hand is not None and work.get("spots"):  # Util/CosmeticLook.markOffhand
        for spot in work["spots"]:
            here = (Matrix.Translation(spot["at"]), (0, 0, 0), "box")
            out += [{**l, "place": here, "rate": l["rate"] * spot["beat"], "hand": hand} for l in marks]
        return out
    for l, on in zip(work["layers"], work["on"]):
        if l.get("sign"):
            if hand is None:
                out.append(l)
            continue
        for p in (work["places"][i - 1] for i in on):
            up = Vector(p["up"])
            x = up.cross(Vector((0, 0, 1))).normalized()
            spot = Matrix.Translation(p["at"]) @ Matrix((x, up, x.cross(up))).transposed().to_4x4()
            own = {**l, "place": (spot, p["size"], p["shape"]), "rate": l["rate"] * share * (1 if l.get("keep") else work["rate"]) / len(on)}
            if hand is not None:
                own["hand"] = hand
            out.append(own)
    return out


def ribbon(name, rows, color, alpha, light):
    """A Trail: `rows` = (one side, the other, share of its life) from the newest."""
    for k in range(len(rows) - 1):
        (a, b, u), (c, d, v) = rows[k], rows[k + 1]
        cover = (1 - alpha) * (1 - (u + v) / 2)
        me = shader(f"{name}{k}", lin(color), emit=1.0 if light > 0.5 else 0.8, alpha=max(0.01, cover))
        ghost(solid(f"{name}{k}", [a, b, d, c], [(0, 1, 2, 3)], me, ROOT))


def bands(name, lines, to, dt, tools, steps, trim, rims=None):
    """The ribbons of a swing as the game's curved beams; `lines` = [(places, newest first, width, colour, alpha)], `rims` = the way to the outer rim at each place."""
    ask = [{"arc": [list(p) for p in places], "dt": dt, "trim": trim} for places, *_ in lines]
    for q in ask if rims else ():
        q["rims"] = rims
    for n, (row, (_, width, color, alpha)) in enumerate(zip(tools(ask)["jobs"], lines)):
        rows = []
        for bow in row["bows"]:
            a, b, da, db = (Vector(bow[k]) for k in ("a", "b", "da", "db"))
            c, d = a + da * bow["reach"], b - db * bow["reach"]
            for j in range(steps + 1):
                k = j / steps
                if j == 0 and rows:
                    continue
                q = a * (1 - k) ** 3 + c * 3 * k * (1 - k) ** 2 + d * 3 * k * k * (1 - k) + b * k ** 3
                rows.append((q, bow["ua"] + (bow["ub"] - bow["ua"]) * k))
        out = []
        for k, (q, u) in enumerate(rows):
            way = rows[min(k + 1, len(rows) - 1)][0] - rows[max(0, k - 1)][0]
            side = way.cross(to)
            side = side.normalized() * width / 2 * (1 - (1 if trim else 0.92) * u) if side.length > 1e-6 else Vector()
            out.append((q + side, q - side, u))
        ribbon(f"{name}{n}", out, color, alpha, 0.6)


def draw(job, info, data, files, out, tools):
    tlo.fb.clear()
    for coll in (bpy.data.worlds, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for w in list(coll):
            coll.remove(w)
    yaw, rise, far, target, scale, res = VIEWS[job["view"]]
    scale *= job.get("zoom", 1)
    kind, length, grip = SHORT.get(job["weapon"], (job["weapon"], info["length"], info["grip"]))
    length, grip = job.get("size") or (length, grip)
    real = Real(job["model"], job.get("share", 1)) if job.get("model") else None
    if real:
        length, grip = real.length, real.grip
    fit = job.get("fit", True)
    icon = job["view"] == "ikona"
    if info["hand"] == "left":  # seen from the hand that holds it
        yaw, target = -yaw, (-target[0], *target[1:])
    dt, blow = 1 / 60, job.get("blow")
    tlo.scene({"sky": "garderoba" if icon else job["sky"]}, res)
    if icon:
        a = math.radians(-46)
        frame = Matrix.Rotation(a, 4, "X") @ Matrix(((0, 0, -1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Rotation(math.radians(job.get("roll", 24)), 4, "Y")
        frame = frame @ Matrix.Translation((0, -(0.5 - grip) * length - job.get("lift", 0.25), 0))
        path, frames = [[0, 0, 0, 0]], [frame]
    else:
        tlo.character({"glb": job["glb"], "hair": job.get("hair", False)})
        rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        arm = Arm(rig, info)
        last = None if blow is None else round(blow * 60)
        if "aim" in job:  # standing in a pose of the blow: a levelled crossbow
            last, blow = round(job["aim"] * 60), None
        ks = [last] if blow is None else list(range(0, last + 1))
        frames = [arm.frame(pose_of(info, job, k)) for k in ks]
        path, tip = [[0, 0, 0, 0]], Vector((0, (1 - grip) * length, 0))
        for f, g in zip(frames, frames[1:]):
            v = (g @ tip - f @ tip) / dt
            w = g.to_3x3().transposed() @ v
            path.append([v.length, *(w.normalized() if v.length > 1e-6 else w)])
        bend(rig, pose_of(info, job, last))
    long = (1 - grip) * length
    entry = data["styles"][job["id"]]
    new = job["ver"] == "nowa" and bool(entry.get("sign"))
    style = entry["style"] if job["ver"] != "stara" or not entry.get("before") else entry["before"]
    parts = real.parts if real else bronie.make(job["weapon"], length, grip, job.get("shape"))
    points = [p for (v, _), _, _ in parts for p in v]
    lo, hi = [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]
    off, held = job.get("off"), None
    if off:
        other = data["weapons"][off]
        second = Real(job["offmodel"]) if job.get("offmodel") else None
        held = second.parts if second else bronie.make(off, other["length"], other["grip"])
        op = [p for (v, _), _, _ in held for p in v]
        off = {"weapon": off, "box": [[min(p[i] for p in op) for i in range(3)], [max(p[i] for p in op) for i in range(3)]]}
        if second:
            off["work"] = second.work
        spare = Arm(rig, other).frame(pose_of(info, job, last))
    ask = [{"id": job["id"], "weapon": job["weapon"], "box": [lo, hi], "marks": job.get("marks"), "work": real and real.work, "off": off, "long": long, "t": job["t"], "dt": dt, "path": path,
            "down": list(frames[-1].to_3x3().transposed() @ Vector((0, -1, 0)))}]
    row = tools(ask, not fit)["jobs"][0]
    frame = frames[-1]
    at = ROOT @ frame
    # the weapon
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    if real:
        real.show("bron", at)
    if held and second:
        second.show("druga", ROOT @ spare)
    for k, ((v, f), color, metal) in enumerate([] if real else parts):
        solid(f"bron{k}", v, f, shader(f"bron{k}", lin(color), 0.38 if metal else 0.7, 0.55 * metal), at)
    for k, ((v, f), color, metal) in enumerate([] if not held or second else held):
        solid(f"druga{k}", v, f, shader(f"druga{k}", lin(color), 0.38 if metal else 0.7, 0.55 * metal), ROOT @ spare)
    if job["ver"] != "goly":
        glow = style["glow"]
        share, mix = entry["pulses"][int(job["t"] * 60) % 600]
        c1, c2 = np.array(lin((glow.get("blade") if info["seat"]["form"] == "blade" else None) or glow.get("tone") or entry["color"])), np.array(lin(entry["color2"]))
        if glow["color"] == 2:
            c1, c2 = c2, c1
        color = tuple(c1 + (c2 - c1) * mix)
        alpha = 1 - (glow["dim"] + (glow["alpha"] - glow["dim"]) * share)
        alpha *= row["work"]["haft"] if fit else 1
        m = glow["material"]
        look = {"Neon": dict(emit=1.0, alpha=alpha), "ForceField": dict(emit=1.2, alpha=alpha, fresnel=True)}.get(
            m, dict(rough=0.15 if m == "Glass" else 0.4, alpha=alpha * (0.6 if m == "Glass" else 1)))
        cover = shader("blask", color, **look)

        def grown(a, b):  # Logic/WeaponWork.cover
            C = data["cover"]
            return [1 + min(C["most"], 2 * C["margin"] * (glow["grow"] - 1) / (b[i] - a[i])) if fit else glow["grow"] for i in range(3)]
        def tucked(p):  # Util/CosmeticLook.glowWeapon: shorter by the butt, from the tip
            k = (row["work"].get("butt") or 0) / (hi[1] - lo[1])
            return (p[0], hi[1] - (hi[1] - p[1]) * (1 - k), p[2])
        for k, ((v, f), _, _) in enumerate(parts):
            ghost(solid(f"blask{k}", [tucked([mid[i] + (p[i] - mid[i]) * grown(lo, hi)[i] for i in range(3)]) for p in v], f, cover, at))
        if held and fit:
            look["alpha"] *= row["off"]["veil"] / row["work"]["haft"]
            neon = 2 + sum(p["material"] == "Neon" for n in row.get("models", ()) for p in data["models"][n]["parts"])
            if new and neon + 1 > 15:  # Data/WeaponFx.MAX_NEON: a shimmer in place of the glow
                look = dict(emit=1.2, alpha=look["alpha"], fresnel=True)
            cover, (ol, oh) = shader("blaskdruga", color, **look), off["box"]
            om, og = [(a + b) / 2 for a, b in zip(ol, oh)], grown(ol, oh)
            if off["weapon"] != "orb":
                R, book = data["rim"], off["weapon"] != "shield"
                og = [1 + 2 * R["out"] / (oh[i] - ol[i]) for i in range(3)]
                og[2 if book and oh[2] - ol[2] < oh[0] - ol[0] else 0] = R["thin"]["book" if book else "shield"]
            for k, ((v, f), _, _) in enumerate(held):
                ghost(solid(f"blaskdruga{k}", [tuple(om[i] + (p[i] - om[i]) * og[i] for i in range(3)) for p in v], f, cover, ROOT @ spare))
        if glow.get("edge") and new:  # the burning edge (Util/CosmeticLook.glowWeapon)
            E, rim_ = data["edge"], shader("brzeg", lin(glow["edge"]), emit=1.0)
            more = (1 + min(E["most"], E["out"] / (hi[0] - lo[0])), 1 + E["tip"] / (hi[1] - lo[1]), E["thin"])
            for k, ((v, f), _, _) in enumerate(parts):
                solid(f"brzeg{k}", [tucked([mid[i] + (p[i] - mid[i]) * more[i] for i in range(3)]) for p in v], f, rim_, at)
        lamp = style["light"]
        if lamp and not icon:
            p = frame @ (Vector(row["work"]["places"][0]["at"]) if fit else Vector(mid))
            tlo.lamp({"at": list(p), "brightness": lamp["brightness"] * (0.4 + 0.6 * share if glow["pulse"] != "steady" else 1),
                      "range": lamp["range"], "color": entry["color2" if lamp["color"] == 2 else "color"]})
        if blow is not None and not new and fit:  # one curved ribbon (Controllers/CosmeticFxController)
            swing, speeds = 0, [p[0] for p in path]
            S, on, places, rims = data["swing"], [], [], []
            for v in speeds:  # Logic/WeaponFxMotion.swing
                u = max(0, min(1, (v - S["from"]) / (S["full"] - S["from"])))
                want = u * u * (3 - 2 * u)
                swing += (want - swing) * (1 - math.exp(-(S["take"] if want > swing else S["letGo"]) * dt))
                on.append(swing > S["tails"])
            for k in range(min(len(frames), 14)):
                q = frames[-1 - k] @ Vector(row["work"]["sheet"])
                H = data["helmet"]
                if row["work"]["seat"].get("out") and abs(q.x) < H["side"] and q.y > H["high"]:
                    if places:
                        break  # over the helmet: what was before is not joined to it
                    continue
                if on[-1 - k]:
                    places.append(q)
                    rims.append(list(frames[-1 - k].to_3x3() @ Vector(row["work"]["rim"])))
            if len(places) > 1 and on[-1]:
                color, plain, look = style.get("swing") or entry["color"], data["ribbon"]["plain"], view_dir(yaw, rise)
                bands("wstega", [(places, row["work"]["sheetWidth"], color, plain["alpha"])], look, dt, tools, data["ribbon"]["segments"], True)
                line = plain["line"]
                white = "#%02X%02X%02X" % tuple(round(c + (255 - c) * line["white"]) for c in (int(color[i:i + 2], 16) for i in (1, 3, 5)))
                bands("linia", [([q + look * 0.03 for q in places], line["width"], white, line["alpha"])], look, dt, tools, data["ribbon"]["segments"], True, rims)
        elif blow is not None and not new:  # the flat trail of before 2026-12-25
            rows = []
            for k in range(0, min(len(frames), 14)):
                g = frames[-1 - k]
                rows.append((g @ Vector((0, mid[1] + 0.45 * length, 0)), g @ Vector((0, mid[1] - 0.1 * length, 0)), k * dt / 0.22))
            if (rows[0][0] - rows[-1][0]).length > 0.3:
                mean = "#%02X%02X%02X" % tuple(int(round((int(entry["color"][i:i + 2], 16) + int(entry["color2"][i:i + 2], 16)) / 2)) for i in (1, 3, 5))
                ribbon("zamach", [r for r in rows if r[2] <= 1], mean if glow["pulse"] == "shift" else entry["color"], 0.3, 1)
    if job["ver"] == "B":
        for k, ((v, f), color, neon) in enumerate(szkice.ALL[job["id"]](long)):
            solid(f"szkic{k}", v, f, shader(f"szkic{k}", lin(color), 0.3, emit=float(bool(neon))), at)
    if new:
        for i, name in enumerate(row["models"]):
            poses = [f["poses"][i] for f in row["frames"]]
            p = poses[-1]
            put(files, data["models"][name], at @ matrix(p), i, p.get("fade"))
        sign, R, past = entry["sign"], data["ribbon"], list(range(min(len(frames), 14)))
        swings = [f["swing"] for f in row["frames"]]
        past = [k for k in past if swings[-1 - k] > data["tailsFrom"]]
        if blow is not None and past and past[0] == 0:
            sheet, tail = R["sheet"], sign["tail"]
            lines = [([frames[-1 - k] @ (Vector(row["work"]["sheet"]) if fit else Vector((0, 0.88 * long, 0))) for k in past], row["work"].get("sheetWidth", sheet["width"]), tail.get("sheet") or entry["color"], tail.get("sheetAlpha") or sheet["alpha"])]
            for i in sign["tails"]:
                places = []
                for k in past:
                    q = row["frames"][-1 - k]["poses"][i - 1]
                    places.append(frames[-1 - k] @ matrix(q) @ Vector((tail.get("across") or 0, tail["at"], 0)))
                lines.append((places, tail["width"], tail["color"], R["alpha"]))
            bands("wstega", lines, view_dir(yaw, rise), dt, tools, R["segments"], bool(tail.get("trim")))
    sc = bpy.context.scene
    d = Vector((math.sin(math.radians(yaw)) * math.cos(rise), -math.cos(math.radians(yaw)) * math.cos(rise), math.sin(rise)))
    d.x = -d.x  # the weapon hand is on the figure's right, Blender's -x
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    focal = scale * far
    cam.data.sensor_fit, cam.data.angle_y = "VERTICAL", 2 * math.atan(res[1] / 2 / focal)
    look = ROOT @ Vector(target) if not icon else Vector((0, 0, 1))
    cam.location = look + d * far
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.film_transparent = icon
    sc.cycles.samples = 12 if not icon else 40
    sc.cycles.transparent_max_bounces = 24
    bpy.context.view_layer.update()
    path = f"{out}/{job['name']}.png"
    sc.render.filepath = path
    sc.render.image_settings.color_mode = "RGBA"
    bpy.ops.render.render(write_still=True)
    if job["ver"] == "goly":
        return
    img = bpy.data.images.load(path)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(res[1], res[0], 4)[::-1]
    if icon:
        yy, xx = np.mgrid[0:res[1], 0:res[0]] / res[0] - 0.5
        k = np.clip(1 - np.hypot(xx, yy) * 1.7, 0, 1)[:, :, None] ** 1.3
        back = np.array([0.075, 0.075, 0.1]) + aura.rgb(entry["color"]) * 0.3 * k
        px = np.dstack([px[:, :, :3] * px[:, :, 3:] + back * (1 - px[:, :, 3:]), px[:, :, 3]])
    plate = aura.Plate.__new__(aura.Plate)
    plate.rgb, plate.focal = aura.lin(px[:, :, :3]), focal
    plate.sky = "noc" if icon else job["sky"]
    m = cam.matrix_world
    plate.cam = np.linalg.inv(np.array(m))
    r = np.array(m)[:3, :3]
    plate.right, plate.up, plate.to = r[:, 0], r[:, 1], r[:, 2]
    # what hides particles: everything but the glow's copy and the ribbons
    for o in bpy.data.objects:
        if o.get("ghost"):
            o.hide_set(True)
            o.hide_viewport = True
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    eye, rot, back = m.translation, m.to_3x3(), m.inverted()
    depth = np.full((res[1], res[0]), np.inf, dtype=np.float32)
    heart = row.get("heart") if job["ver"] != "stara" else None
    layers = style["layers"]
    if fit:
        layers = dressed(None, row["work"], 1 - (data["share"] if held else 0)) + (dressed(style.get("marks"), row["off"], data["share"], spare) if held else [])
    cloud = Particles(entry, layers, frame, (lo, hi), heart, job.get("seed", 5))
    plate.depth = depth
    ask = np.zeros_like(depth, dtype=bool)  # only where a particle is
    for _, _, q, size, _ in cloud.alive(job["t"] + 10):
        x, y, z = plate.project(q)
        s = size / z * focal * 0.75 + 2
        ask[max(0, int(y - s)):max(0, int(y + s)), max(0, int(x - s)):max(0, int(x + s))] = True
    for j in range(res[1]):
        for i in np.nonzero(ask[j])[0].tolist():
            ray = Vector((i + 0.5 - res[0] / 2, res[1] / 2 - j - 0.5, -focal))
            hit, where, *_ = sc.ray_cast(deps, eye, (rot @ ray).normalized())
            if hit:
                depth[j, i] = -(back @ where).z
    cloud.draw(plate, job["t"] + 10).save(path)
    print("klatka", job["name"], "zyje", len(cloud.alive(job["t"] + 10)), "zamach", round(row["swing"], 2), flush=True)


def view_dir(yaw, rise):
    a = math.radians(yaw)
    return Vector((math.sin(a) * math.cos(rise), math.sin(rise), -math.cos(a) * math.cos(rise)))


def matrix(p):
    y, z = Vector(p["up"]), Vector(p["face"])
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed() * p["size"]
    return Matrix.Translation(p["at"]) @ m.to_4x4()


def put(files, model, at, i, fade=None):
    """The model's meshes at `at` (the piece's frame -> Blender)."""
    for part in model["parts"]:
        name = f"{model['name']}_{part['mesh']}"
        v, f, uv, picture = files[name]
        color = lin(part.get("color") or "#FFFFFF")
        mat = shader(f"{name}{i}", color, 0.65 if part["mesh"] == "braz" else 0.3, emit=1.0 if part["material"] == "Neon" else 0, alpha=1 - (part.get("alpha") or 0 if fade is None else fade),
                     picture=bpy.data.images.load(picture, check_existing=True) if part["material"] != "Neon" else None)
        o = solid(name, v, f, mat, at)
        layer = o.data.uv_layers.new(name="UVMap")
        for poly in o.data.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                layer.data[li].uv = uv[vi]


def models(folder):
    """The written GLB files, back in the game's axes: name -> (points, triangles, uv, picture)."""
    out = {}
    for file in sorted(os.listdir(folder)):
        if not file.endswith(".glb"):
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(folder, file))
        for o in bpy.data.objects:
            if o.type != "MESH" or "__" in o.name:
                continue
            uv, layer = {}, o.data.uv_layers[0].data
            for p in o.data.polygons:
                for li, vi in zip(p.loop_indices, p.vertices):
                    uv[vi] = tuple(layer[li].uv)
            pts = [o.matrix_world @ v.co for v in o.data.vertices]
            out[o.name] = ([(p.x, p.z, -p.y) for p in pts], [tuple(p.vertices) for p in o.data.polygons], uv,
                           os.path.join(folder, file[:-4] + "_color.png"))
    return out


def main():
    kit_once()
    folder, jobs, out = sys.argv[-3], json.load(open(sys.argv[-2])), sys.argv[-1]
    os.makedirs(out, exist_ok=True)

    def tools(ask, old=False):
        a, b = f"{out}/_in.json", f"{out}/_out.json"
        json.dump(ask, open(a, "w"))
        subprocess.run(["lune", "run", "tools/postac/bron/klatki.luau", a, b], cwd=BEFORE if old else REPO, check=True)
        return json.load(open(b))

    data, files = tools([]), models(folder)
    for job in jobs:
        if os.path.exists(f"{out}/{job['name']}.png") and "--od-nowa" not in os.environ.get("BRON_OPCJE", ""):
            continue
        kind = SHORT.get(job["weapon"], (job["weapon"],))[0]
        draw(job, data["weapons"][kind], data, files, out, tools)


main()
