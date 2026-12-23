"""The hair and weapon check of "Wladca Nocy" (vN_wlosy_bron.png): the game's own hairstyles (tools/faces/hair_kit.py, the head
of body B is the classic one, so they go on 1:1) and a staff of the game's size (Data/WeaponLooks: shaft 0.26 x 5.0, orb
0.75) across the back; back, side and 3/4 back at rest and the back in the run. Prints, for every hairstyle, how many
faces cross each layer of the outfit.

    /tmp/bpyenv/bin/python -I tools/postac/stroje/wladca_nocy_wlosy.py --templates DIR --glb A.glb --out PNG
"""

import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "faces"))

import uczen_akademii as U  # noqa: E402,I001
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import wladca_nocy as M  # noqa: E402
import cialo_b  # noqa: E402
import face_kit  # noqa: E402
import hair_kit  # noqa: E402
import lclib  # noqa: E402

HEAD_Z = 2.54  # the head's centre on body B; the hair kit's origin
HAIR = {"hair": (0.105, 0.045, 0.020), "hairdark": (0.055, 0.024, 0.012), "hairlight": (0.17, 0.075, 0.032)}
SHOWN = (("hair_straight", "długie proste"), ("hair_mane", "szeroka grzywa"), ("hair_short", "krótkie"))
RES = (400, 540)


def mat(name, rgb, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def hair_meshes():
    """{style: [(verts in the world, faces, role)]}; the kit faces +Y, the outfit -Y."""
    face_kit.PIECES.clear()
    hair_kit.build_hair()
    out = {}
    for name, (m, role, _, _) in face_kit.PIECES.items():
        vs = [Vector((-v[0], -v[1], v[2] + HEAD_Z)) for v in m.verts]
        out.setdefault(name.split("-")[0], []).append((vs, [tuple(f) for f in m.faces], role))
    return out


def piece_trees(objs):
    """The outfit's surfaces by layer."""
    trees = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        fs = [tuple(p.vertices) for p in me.polygons]
        trees[ob.name] = BVHTree.FromPolygons(vs, fs)
        ev.to_mesh_clear()
    return trees


def cylinder(name, a, b, r, m, n=12):
    d = (b - a).normalized()
    rot = d.to_track_quat("Z", "Y").to_matrix()
    vs = [p + rot @ Vector((math.cos(t) * r, math.sin(t) * r, 0)) for p in (a, b)
          for t in [2 * math.pi * k / n for k in range(n)]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
                   + [tuple(range(n))[::-1], tuple(range(n, 2 * n))])
    me.materials.append(m)
    return lclib.link(bpy.data.objects.new(name, me))


def staff():
    """Across the back, the head over the right shoulder; clear of the longest hair (y 0.76) and of the collar."""
    c, d = Vector((0.0, 0.98, 1.05)), Vector((-0.62, 0.0, 0.78)).normalized()
    wood, orb = mat("staff_wood", (0.10, 0.055, 0.028)), mat("staff_orb", (0.10, 0.30, 0.75), 0.2, 0.4)
    cylinder("staff_shaft", c - d * 2.5, c + d * 2.5, 0.13, wood)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.375, location=c + d * 2.75, segments=20, ring_count=12)
    bpy.context.object.data.materials.append(orb)


def main():
    ap = argparse.ArgumentParser()
    for a in ("templates", "glb", "out"):
        ap.add_argument("--" + a, required=True)
    a = ap.parse_args()
    lclib.clear()
    body = cialo_b.build(a.templates.rstrip("/") + "/")
    for n, ob in body.parts.items():
        ob.hide_render = n != "Head"
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=a.glb)
    new = [o for o in bpy.data.objects if o not in old]
    arm = next(o for o in new if o.type == "ARMATURE")
    objs = [o for o in new if o.type == "MESH" and o.name[:1] == "L" and o.name[1:2].isdigit()]
    for ob in new:
        if ob.type == "MESH" and ob.name.startswith("Icosphere"):
            ob.hide_render = True
    hair = hair_meshes()
    trees = piece_trees(objs)
    print("hair faces crossing (by layer):")
    for style, parts in sorted(hair.items()):
        n = {}
        for vs, fs, _ in parts:
            t = BVHTree.FromPolygons(vs, fs)
            for nm, tr in trees.items():
                k = len({i for i, _ in t.overlap(tr)})
                if k:
                    n[nm] = n.get(nm, 0) + k
        print(f"  {style}: {n or 'none'}")
    # the head turned 40 degrees each way: what of the hair above the collar's seam (z 1.95) reaches the collar
    ct = trees[next(n for n in trees if n.startswith("L4"))]
    for style, parts in sorted(hair.items()):
        n = {}
        for deg in (0, 40, -40):
            rot = Matrix.Rotation(math.radians(deg), 3, "Z")
            for vs, fs, _ in parts:
                v2 = [rot @ v for v in vs]
                top = [f for f in fs if min(v2[k].z for k in f) > 1.95]
                if top:
                    n[deg] = n.get(deg, 0) + len({i for i, _ in BVHTree.FromPolygons(v2, top).overlap(ct)})
        print(f"  turned {style}: {n}")
    shapes = {}
    mats = {r: mat("hair_" + r, c, 0.55) for r, c in HAIR.items()}
    for style, _ in SHOWN:
        shapes[style] = []
        for k, (vs, fs, role) in enumerate(hair[style]):
            me = bpy.data.meshes.new(f"{style}_{k}")
            me.from_pydata(vs, [], fs)
            me.materials.append(mats.get(role, mats["hair"]))
            for p in me.polygons:
                p.use_smooth = True
            shapes[style].append(lclib.link(bpy.data.objects.new(f"{style}_{k}", me)))
    staff()
    cam = U.K.setup_scene(RES, 32)
    cam.data.ortho_scale = 6.4
    views = (("spoczynek tył", 180.0, "rest"), ("spoczynek 3/4 tył", 140.0, "rest"), ("spoczynek bok", 90.0, "rest"),
             ("bieg tył", 180.0, "run"))
    # the imported skeleton takes the kit's poses and the cape's swing
    holder = type("B", (), {})()
    holder.arm, holder.pose = arm, lambda name: rest(arm)
    w, h = RES
    sheet = Image.new("RGB", (w * len(views), h * len(SHOWN) + 36), (34, 38, 48))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    d.text((10, 9), "Władca Nocy: fryzury z gry i kostur 5,0 x 0,26 z kulą 0,75 na plecach (prawdziwe wymiary)", font=f,
           fill=(230, 226, 214))
    for j, (style, label) in enumerate(SHOWN):
        for s, obs in shapes.items():
            for ob in obs:
                ob.hide_render = s != style
        for i, (nm, yaw, pose) in enumerate(views):
            U.K.set_pose(holder, pose)
            for (bone, _, _), sw in zip(M.CAPE_CHAIN, M.CAPE_SWING[pose]):
                ax = (arm.data.bones[bone].matrix_local.to_3x3().inverted() @ Vector((1, 0, 0))).normalized()
                arm.pose.bones[bone].matrix_basis = Matrix.Rotation(math.radians(sw), 4, ax)
            bpy.context.view_layer.update()
            y = math.radians(yaw)
            v = Vector((math.sin(y), -math.cos(y), 0.16)).normalized()
            cam.location = Vector((0, 0.1, 0.75)) + v * 14
            cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
            sheet.paste(U.K.render_to(a.out + ".tmp.png"), (i * w, 36 + j * h))
            d.text((i * w + 8, 42 + j * h), f"{label}, {nm}", font=f, fill=(20, 22, 28))
    sheet.save(a.out)


def rest(arm):
    for b in arm.pose.bones:
        b.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


if __name__ == "__main__":
    main()
