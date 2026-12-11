"""QA renders of the pets' motion (owner 2026-12-11): poses a pet's GLB in Blender by the frames tools/pets/qa_motion.luau
printed (Logic/PetMotion through the game's own code: every bone's world turn in model axes and its joint) and renders
each frame from a few sides into one contact sheet.

  lune run tools/pets/qa_motion.luau pet_fox sit 0.5,3,8 > /tmp/fox_sit.json
  python tools/pets/qa_render.py /tmp/pets_out/build/pet_fox.glb /tmp/fox_sit.json /tmp/fox_sit.png [--views 40,130]

Model axes are Roblox's (x right, y up, front -z); Blender's are (x, -z, y)."""

import argparse
import json
import math
import os
import sys

import bpy  # noqa: F401  (first: bmesh and mathutils need it)
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import petkit as pk  # noqa: E402

# Roblox (x, y, z) -> Blender (x, -z, y)
R2B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))


def to_blender(v):
    return R2B @ Vector(v)


def turn_to_blender(w):
    m = Matrix((w[0:3], w[3:6], w[6:9]))
    return R2B @ m @ R2B.transposed()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('glb')
    ap.add_argument('frames')
    ap.add_argument('out')
    ap.add_argument('--views', default='35,125')
    ap.add_argument('--size', type=int, default=360)
    ap.add_argument('--samples', type=int, default=12)
    ap.add_argument('--height', type=float, default=0.0, help='lift the pet (studs) off the floor, e.g. a flyer')
    a = ap.parse_args()

    pk.reset()
    bpy.ops.import_scene.gltf(filepath=a.glb)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in meshes:
        if '__' in o.name:  # the markers
            o.hide_render = True
    pet = max(meshes, key=lambda o: len(o.data.vertices))
    pk.preview_scene(bg='#8C96A3', sun=3.2)
    data = json.load(open(a.frames))
    mw = arm.matrix_world
    mw3 = mw.to_3x3()
    bones = arm.data.bones
    root = bones['PetRoot']
    first = data['frames'][0]['bones']
    # dump space -> Blender world: the axes, then the offset that puts PetRoot where the import put it
    off = (mw @ root.head_local) - to_blender(first['PetRoot']['p'])
    off += Vector((0, 0, a.height))
    arm.location += Vector((0, 0, a.height))
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    inv = mw.inverted()

    co = np.array([mw @ v.co for v in pet.data.vertices]) if False else None  # noqa: F841
    views_deg = [float(x) for x in a.views.split(',')]
    tiles = []
    for frame in data['frames']:
        fb = frame['bones']
        for b in bones:  # parents first
            e = fb.get(b.name)
            if not e:
                continue
            w = turn_to_blender(e['w'])
            rest = mw3 @ b.matrix_local.to_3x3()
            m = (w @ rest).to_4x4()
            m.translation = to_blender(e['p']) + off
            pb = arm.pose.bones[b.name]
            pb.matrix = inv @ m
            bpy.context.view_layer.update()
        # frame the pet as posed
        dg = bpy.context.evaluated_depsgraph_get()
        ev = pet.evaluated_get(dg)
        pts = np.array([tuple(ev.matrix_world @ v.co) for v in ev.data.vertices])
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        c = (lo + hi) / 2
        ext = float(np.linalg.norm(hi - lo))
        for deg in views_deg:
            r = math.radians(deg)
            loc = (c[0] + math.sin(r) * ext * 1.3, c[1] + math.cos(r) * ext * 1.3, c[2] + ext * 0.35)
            path = f'{a.out}.{len(tiles)}.png'
            pk.render_views(path, [(loc, tuple(c), 50)], size=a.size, samples=a.samples)
            tiles.append(path)
    from PIL import Image, ImageDraw
    imgs = [Image.open(p).convert('RGB') for p in tiles]
    cols = len(views_deg)
    rows = len(data['frames'])
    sheet = Image.new('RGB', (cols * a.size, rows * a.size), (40, 40, 40))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * a.size, (i // cols) * a.size))
    d = ImageDraw.Draw(sheet)
    for r, frame in enumerate(data['frames']):
        d.text((6, r * a.size + 6), f"{data['model']} {data['scenario']} t={frame['t']}", fill=(255, 255, 255))
    sheet.save(a.out)
    for p in tiles:
        os.remove(p)
    print('saved', a.out)


if __name__ == '__main__':
    main()
