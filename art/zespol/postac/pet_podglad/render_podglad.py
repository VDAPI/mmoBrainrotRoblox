"""D1 pet_podglad: the wardrobe's close view of each pet as Logic/PetFrame and Screens/Wardrobe set it up (330 x 370, a
40-degree lens, the figure as grey blocks 1:1 behind the pet), standing and after 12 s, and the pet window's bust. The
pose is the game's motion (tools/pets/qa_motion.luau, scenario `stand` / `fly`); light and shading are Blender's.

  lune run tools/pets/qa_motion.luau pet_fox stand 1,12 > /tmp/pv/pet_fox.json   (every pet)
  python art/zespol/postac/pet_podglad/render_podglad.py /tmp/pv <out.png> pet_fox=1.5 pet_owl=1.5 ..."""

import json
import math
import os
import sys

import bpy  # noqa: F401
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools/pets'))
import petkit as pk  # noqa: E402

R2B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
FOV, WIDTH, HEIGHT, SAT, BUST = math.radians(40), 0.82, 0.6, 1.8, 0.86  # Logic/PetFrame
HOVER = 1.4
CLOSE = ((0.7, -3.0, -3.8), math.radians(15))  # Screens/Wardrobe PET_CLOSE
YAW, PITCH = math.pi - 0.5, math.atan(1.3 / 11)  # Logic/PreviewOrbit
BLOCKS = [((0, 3, 0), (2, 2, 1)), ((0, 4.6, 0), (1.2, 1.2, 1.2)), ((-1.5, 3, 0), (1, 2, 1)), ((1.5, 3, 0), (1, 2, 1)),
          ((-0.5, 1, 0), (1, 2, 1)), ((0.5, 1, 0), (1, 2, 1))]


def ry(a, v):
    s, c = math.sin(a), math.cos(a)
    return (v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c)


def fit(hw, hh, aspect, w, h):
    t = math.tan(FOV / 2)
    return max(hh / (h * t), hw / (w * t * aspect))


def tile(cam, path, target, dist, yaw, w, h):
    sc = bpy.context.scene
    f = math.cos(PITCH) * dist
    eye = (target[0] + f * math.sin(yaw), target[1] + math.sin(PITCH) * dist, target[2] + f * math.cos(yaw))
    cam.location = R2B @ Vector(eye)
    cam.rotation_euler = ((R2B @ Vector(target)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.angle = FOV
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 12
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def one(src, model, scale):
    data = json.load(open(f'{src}/{model}.json'))
    size = json.load(open(f'{ROOT}/tools/anim/rigs/{model}.json'))['size']
    flies = data['scenario'] == 'fly'
    pk.reset()
    bpy.ops.import_scene.gltf(filepath=f'{ROOT}/art/pets/{model}.glb')
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in meshes:
        if '__' in o.name:
            o.hide_render = True
    pet = max(meshes, key=lambda o: len(o.data.vertices))
    cam = pk.preview_scene(bg='#D8C8A8', sun=3.2)
    if flies:
        bpy.data.objects['__floor'].hide_render = True
    mw = arm.matrix_world
    mw3, inv, bones = mw.to_3x3(), mw.inverted(), arm.data.bones
    first = data['frames'][0]['bones']
    # the dump's space is made the world's: PetRoot's rest at its own place
    off = (mw @ bones['PetRoot'].head_local) - R2B @ Vector(first['PetRoot']['p'])
    pts = np.array([tuple(R2B.transposed() @ ((pet.matrix_world @ v.co) - off)) for v in pet.data.vertices])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    mid = ((lo[0] + hi[0]) / 2, (hi[1] + lo[1]) / 2, (lo[2] + hi[2]) / 2)
    arm.location -= off
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    inv = mw.inverted()
    mat = bpy.data.materials.new('grey')
    mat.diffuse_color = (0.5, 0.5, 0.5, 1)
    blocks = []
    for at, dim in BLOCKS:  # the figure in the pet root's space, at the model's scale
        p = ry(-CLOSE[1], (at[0] - CLOSE[0][0], at[1] - (HOVER if flies else 0), at[2] - CLOSE[0][2]))
        p = (p[0] / scale + mid[0], p[1] / scale, p[2] / scale + mid[2])
        bpy.ops.mesh.primitive_cube_add(size=1, location=R2B @ Vector(p))
        o = bpy.context.object
        o.scale = (dim[0] / scale, dim[2] / scale, dim[1] / scale)
        o.rotation_euler = (0, 0, -CLOSE[1])
        blocks.append(o)
    out = []
    heads = first.get('Head')
    for i, frame in enumerate(data['frames']):
        for b in bones:
            e = frame['bones'].get(b.name)
            if e:
                w = Matrix((e['w'][0:3], e['w'][3:6], e['w'][6:9]))
                m = ((R2B @ w @ R2B.transposed()) @ (mw3 @ b.matrix_local.to_3x3())).to_4x4()
                m.translation = R2B @ Vector(e['p'])
                arm.pose.bones[b.name].matrix = inv @ m
                bpy.context.view_layer.update()
        longest = max(size[0], size[2])
        if size[2] > size[1]:
            longest = max(longest, size[1] * SAT)
        a = 330 / 370
        for o in blocks:
            o.hide_render = False
        path = f'{src}/{model}_{i}.png'
        tile(cam, path, mid, fit(longest / 2, size[1] / 2, a, WIDTH, HEIGHT), YAW - CLOSE[1], 330, 370)
        out.append(path)
        if i == len(data['frames']) - 1:
            for o in blocks:
                o.hide_render = True
            path = f'{src}/{model}_bust.png'
            if heads:
                h = frame['bones']['Head']['p']
                above = max(mid[1] + size[1] / 2 - heads['p'][1], size[1] * 0.36)
                tile(cam, path, (h[0], h[1] + above * 0.1, h[2] - above * 0.35),
                     fit(above * 1.05, above * 1.05, 1, BUST, BUST), YAW, 192, 192)
            else:
                tile(cam, path, mid, fit(max(size[0], size[2]) / 2, size[1] / 2, 1, WIDTH, WIDTH), YAW, 192, 192)
            out.append(path)
    return out


def main():
    from PIL import Image, ImageDraw
    src, dest = sys.argv[1], sys.argv[2]
    rows = []
    for arg in sys.argv[3:]:
        model, scale = arg.split('=')
        rows.append((model, one(src, model, float(scale))))
    cols = 2
    cw, ch = 330 * 2 + 192 + 20, 370 + 10
    sheet = Image.new('RGB', (cols * cw, -(-len(rows) // cols) * ch), (40, 36, 30))
    d = ImageDraw.Draw(sheet)
    for n, (model, paths) in enumerate(rows):
        x, y = (n % cols) * cw, (n // cols) * ch
        for k, p in enumerate(paths):
            sheet.paste(Image.open(p).convert('RGB'), (x + k * 335, y))
        d.text((x + 6, y + 6), model, fill=(20, 20, 20))
    sheet.save(dest)


main()
