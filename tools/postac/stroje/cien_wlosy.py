"""The hair and weapon check of "Cien" (vN_wlosy_bron.png): the hood hides the hair, so every hairstyle of the game
(tools/faces/hair_kit.py) is only counted against the hood; the render shows the weapons on the back
(a staff 5.0 x 0.26 with an orb, a great sword on the back).

    /tmp/bpyenv/bin/python -I tools/postac/stroje/cien_wlosy.py --templates DIR --glb A.glb --out PNG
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

import cien as M  # noqa: E402
import cialo_b  # noqa: E402
import face_kit  # noqa: E402
import hair_kit  # noqa: E402
import lclib  # noqa: E402

X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
HEAD_Z = 2.54  # the head's centre on body B; the hair kit's origin
SHOWN = (("staff", "kostur"), ("sword", "miecz dwuręczny"))
RES = (460, 600)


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
    """The outfit's surfaces: the collar, and everything else by layer."""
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


def blade(name, c, d, side, ln, w, grip, mats):
    """A sword: the pommel at c - d * grip, the blade from c along d."""
    n = d.cross(side).normalized()
    out = [cylinder(name + "_grip", c - d * grip, c, 0.055, mats[1])]
    for nm, a, b, hw, t, m in (("blade", c, c + d * ln, w, 0.035, mats[0]), ("guard", c - d * 0.06, c + d * 0.06, w * 2.4, 0.07, mats[1])):
        vs = [p + side * (sx * hw) + n * (sy * t) for p in (a, b) for sx, sy in ((-1, 0), (0, -1), (1, 0), (0, 1))]
        me = bpy.data.meshes.new(name + nm)
        me.from_pydata(vs, [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)])
        me.materials.append(m)
        out.append(lclib.link(bpy.data.objects.new(name + nm, me)))
    return out


def weapons():
    """{key: objects}: the back weapons lie at y 0.98, outside the scarf's ends at rest."""
    c, d = Vector((0.0, 0.98, 1.05)), Vector((-0.62, 0.0, 0.78)).normalized()
    wood, orb = mat("staff_wood", (0.10, 0.055, 0.028)), mat("staff_orb", (0.10, 0.30, 0.75), 0.2, 0.4)
    shaft = cylinder("staff_shaft", c - d * 2.5, c + d * 2.5, 0.13, wood)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.375, location=c + d * 2.75, segments=20, ring_count=12)
    ball = bpy.context.object
    ball.data.materials.append(orb)
    steel, grip = mat("steel", (0.36, 0.38, 0.41), 0.4), mat("grip", (0.05, 0.035, 0.03))
    big = blade("great", c + d * 1.35, -d, Y.cross(d).normalized(), 3.6, 0.17, 0.95, (steel, grip))
    return {"staff": [shaft, ball], "sword": big}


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
    vsets = weapons()
    cam = U.K.setup_scene(RES, 32)
    cam.data.ortho_scale = 6.4
    views = (("spoczynek tył", 180.0, "rest"), ("spoczynek 3/4 tył", 140.0, "rest"), ("spoczynek bok", 90.0, "rest"),
             ("bieg tył", 200.0, "run"))
    # the imported skeleton takes the kit's poses and the cape's swing
    holder = type("B", (), {})()
    holder.arm, holder.pose = arm, lambda name: rest(arm)
    w, h = RES
    sheet = Image.new("RGB", (w * len(views), h * len(SHOWN) + 36), (34, 38, 48))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    d.text((10, 9), "Cień: broń na plecach w prawdziwych wymiarach; kaptur chowa fryzurę", font=f,
           fill=(230, 226, 214))
    for j, (style, label) in enumerate(SHOWN):
        for k, obs in vsets.items():
            for ob in obs:
                ob.hide_render = k != style
        for i, (nm, yaw, pose) in enumerate(views):
            U.K.set_pose(holder, pose)
            M.swing_scarf(arm, pose)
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
