"""How body B holds every weapon type (2026-12-25): one row of pictures per type, seen as the player sees it and from the
front, from tools/anim/grip/dump.luau. Weapons are the stand-ins of tools/postac/bron/bronie.py (the real models live only
in the place).
    lune run tools/anim/grip/dump.luau /tmp/grip.json
    python3 tools/anim/grip/sheet.py --in /tmp/grip.json --out DIR --templates /mnt/project-files/stroje-warstwowe/szablony
        [--only sword1h,staff] [--shots 3] [--views gra,przod,bok] [--size 360] [--close]
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(TOOLS, "anim", "film"), os.path.join(TOOLS, "postac"), os.path.join(TOOLS, "layered"),
                os.path.join(TOOLS, "postac", "bron")]

import bpy  # noqa: E402
import cialo_b  # noqa: E402
import lclib  # noqa: E402
import bronie  # noqa: E402
import render as film  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

COLOR = {"tome": "#7A3030", "orb": "#6FB7FF", "relic": "#C8A04A", "shield": "#7C8794", "quiver": "#6A4630"}


def ball(r, seg=12):
    return bronie.loft([[(s * math.cos(t), y, s * math.sin(t)) for t in (math.tau * j / seg for j in range(seg))]
                        for y, s in ((r * math.sin(a), max(0.004, r * math.cos(a))) for a in
                                     (math.radians(-90 + 180 * k / 8) for k in range(9)))])


def slab(x, y, z, t=0.0):
    return bronie.loft([[(a, h, b) for a, b in ((-x, -z), (x, -z), (x, z), (-x, z))] for h in (-y, y)])


def offhand(kind, length):
    h = length / 2
    if kind == "shield":  # a heater: X = face
        rows = [(-h, 0.05), (-h * 0.55, 0.5), (0, 0.78), (h * 0.6, 0.85), (h, 0.8)]
        plate = [[(-0.1, y, -w), (0.0, y, -w), (0.12, y, 0), (0.0, y, w), (-0.1, y, w), (-0.02, y, 0)] for y, w in rows]
        return [(bronie.loft(plate), COLOR[kind], 1), (tuple([[(p[0] + 0.12, p[1] + 0.2, p[2]) for p in ball(0.2)[0]], ball(0.2)[1]]), "#A88445", 1)]
    if kind == "tome":
        return [(slab(0.42, h, 0.17), COLOR[kind], 0), (slab(0.38, h * 0.92, 0.13), "#D8D2C0", 0), (slab(0.44, 0.1, 0.19), "#A88445", 1)]
    if kind == "orb":
        return [(ball(h), COLOR[kind], 0)]
    if kind == "relic":
        up = ball(0.24)
        return [(bronie.straight(-h, h, 0.08), COLOR[kind], 1), ((tuple((p[0], p[1] + h * 0.55, p[2]) for p in up[0]), up[1]), "#6FB7FF", 0)]
    return [(bronie.straight(-h, h, 0.26, 12), COLOR[kind], 0), (bronie.straight(h * 0.9, h * 1.15, 0.2), "#D8D2C0", 0)]


def wand(side):
    lo, hi = -side["grip"] * side["length"], (1 - side["grip"]) * side["length"]
    tip = ball(0.13)
    return [(bronie.straight(lo, hi - 0.1, 0.055), "#5B4330", 0), ((tuple((x, y + hi, z) for x, y, z in tip[0]), tip[1]), "#6FB7FF", 0)]


def build(side, body, arm, old):
    """The weapon of a job in the rest pose, skinned to its part. Roblox axes until the last step."""
    kind = side["kind"]
    if side["hand"] == "back":
        part = "UpperTorso"
    elif side.get("on") == "forearm":
        part = "LeftLowerArm"
    else:
        part = "LeftHand" if side["hand"] == "left" else "RightHand"
    lo, hi = body.part_boxes[part]
    centre, size = (lo + hi) / 2, hi - lo  # Blender axes
    grip = Matrix.Translation(film.M3.transposed() @ centre)
    off = side["hand"] != "right" and kind in COLOR
    shapes = offhand(kind, side["length"]) if off else wand(side) if kind == "wand" else bronie.make(kind, side["length"], side["grip"])
    deep = max(p[0] for sh, *_ in shapes for p in sh[0])
    at = list(side["at"])
    fist = Matrix.Identity(4)
    if part.endswith("Hand"):
        w = cialo_b.JOINTS["LeftWrist" if part[0] == "L" else "RightWrist"]
        p = Vector((w[0], w[1], (w[2] + lo.z) / 2))
        grip = Matrix.Translation(film.M3.transposed() @ p)
        fist = Matrix.Rotation(math.radians(side["fist"]), 4, "X")
    elif part == "LeftLowerArm":
        grip = grip @ Matrix.Translation((-(size.x / 2 + 0.04), 0, 0))
        at[0] = -0.1
        fist = Matrix.Rotation(math.radians(side["tilt"][0]), 4, "X") if side["tilt"][0] else fist
    else:
        grip = grip @ Matrix.Translation((0, 0, size.y / 2 + 0.06))
        at[2] = deep
    x, y, z = (Vector(v) for v in side["basis"])
    basis = Matrix((x, y, z)).transposed().to_4x4()
    t = side["tilt"]
    tilt = Matrix.Rotation(math.radians(t[0]), 4, "X") @ Matrix.Rotation(math.radians(t[1]), 4, "Y") @ Matrix.Rotation(
        math.radians(t[2]), 4, "Z")
    if part == "LeftLowerArm":
        fist = Matrix.Identity(4)
    frame = film.M4 @ grip @ fist @ Matrix.Translation(at) @ tilt @ basis
    obs = []
    for i, (shape, color, _metal) in enumerate(shapes):
        me = bpy.data.meshes.new(f"{kind}{i}")
        me.from_pydata([frame @ Vector(p) for p in shape[0]], [], shape[1])
        me.materials.append(film.mat("G_" + color, color))
        ob = lclib.link(bpy.data.objects.new(f"{kind}{i}", me))
        lclib.skin_whole(ob, arm, part)
        obs.append(ob)
    return obs


def main():
    from PIL import Image, ImageDraw

    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--templates", default="/mnt/project-files/stroje-warstwowe/szablony")
    ap.add_argument("--only", default="")
    ap.add_argument("--shots", type=int, default=20)
    ap.add_argument("--views", default="gra,przod,bok")
    ap.add_argument("--size", type=int, default=340)
    ap.add_argument("--zoom", type=float, default=7.4)
    ap.add_argument("--rows", type=int, default=5)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    film.VIEWS.clear()
    film.VIEWS.update({v: film.ALL_VIEWS[v] for v in args.views.split(",")})
    lclib.clear()
    body = cialo_b.build(args.templates.rstrip("/") + "/")
    arm = body.arm
    cam = film.setup(args.size)
    cam.data.ortho_scale = args.zoom
    film.CENTRE.z = 0.2
    pivots = {k: Vector(v) for k, v in cialo_b.JOINTS.items()}
    only = set(filter(None, args.only.split(",")))
    rows = []
    for job in json.load(open(args.src)):
        kind = job["weapon"]["kind"]
        if only and kind not in only:
            continue
        obs = build(job["weapon"], body, arm, False)
        if job.get("offhand"):
            obs += build(job["offhand"], body, arm, False)
        shots = job["shots"][: args.shots]
        row = Image.new("RGB", (args.size * len(shots), args.size * len(film.VIEWS) + 22), (20, 22, 30))
        d = ImageDraw.Draw(row)
        for i, shot in enumerate(shots):
            film.apply_pose(arm, shot["new"], pivots)
            d.text((i * args.size + 6, 3), f"{kind}: {shot['name']}", font=film.font(15), fill=(235, 235, 240))
            for j, view in enumerate(film.VIEWS):
                p = os.path.join(args.out, f"_t{os.getpid()}.png")
                film.shoot(cam, view, p)
                row.paste(Image.open(p).convert("RGB"), (i * args.size, 22 + j * args.size))
        row.save(os.path.join(args.out, f"{kind}.jpg"), quality=88)
        rows.append(row)
        for ob in obs:
            bpy.data.objects.remove(ob)
        print("done", kind, flush=True)
    os.remove(os.path.join(args.out, f"_t{os.getpid()}.png"))
    for n in range(0, len(rows), args.rows):
        part = rows[n: n + args.rows]
        sheet = Image.new("RGB", (max(r.width for r in part), sum(r.height for r in part)), (20, 22, 30))
        y = 0
        for r in part:
            sheet.paste(r, (0, y))
            y += r.height
        sheet.save(os.path.join(args.out, f"arkusz_{n // args.rows + 1}.jpg"), quality=86)


main()
