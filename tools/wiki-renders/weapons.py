"""Wiki pictures of the forge's weapons and off-hands (Data/WeaponModels) from their packs: `<item>.webp` = the plain
model of a common item, `<item>-r5.webp` = the same with the ornament of a mythic one (mesh `<item>_r5`).
    python weapons.py <out dir> <weapons_*.glb>... [--samples 24] [--only id,id] [--skip-existing]
(bpy 5.3 as a module, Pillow). Everything long lies on the diagonal of the square, everything else stands upright, on a
transparent background. The packs are not in the repo (docs/ASSETS.md)."""

import argparse
import io
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pets'))

import petkit as pk  # noqa: E402

PX, SUPERSAMPLE, BUDGET, MARGIN = 320, 1.5, 24 * 1024, 0.92
VIEW = (0.42, 1.0, 0.16)  # from the front, a little from the side and above: the edge shows the thickness
VIEW_SIDE = (1.0, 0.42, 0.16)  # shields and crossbows: their broad side looks along X
SIDE_KINDS = ('shield', 'crossbow', 'heavycrossbow')


def is_kind(name, *kinds):
    return any(k in name.split('_') for k in kinds)


def points(objects):
    out = []
    for o in objects:
        co = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
        o.data.vertices.foreach_get('co', co)
        mat = np.array(o.matrix_world)
        out.append(co.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3])
    return np.vstack(out)


def aim(cam, pts, view, long_one):
    back = Vector(view).normalized()
    right = (-back).cross(Vector((0, 0, 1))).normalized()
    up = right.cross(-back).normalized()
    if long_one:  # the picture turned by 45 degrees: the head at the top right
        c = math.sqrt(0.5)
        right, up = (right * c - up * c), (right * c + up * c)
    x, y = pts @ np.array(right), pts @ np.array(up)
    mid = right * float((x.max() + x.min()) / 2) + up * float((y.max() + y.min()) / 2)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = float(max(np.ptp(x), np.ptp(y))) / MARGIN
    rot = Matrix((right, up, back)).transposed().to_4x4()
    cam.matrix_world = Matrix.Translation(mid + back * 30) @ rot


def save(png, path):
    from PIL import Image

    img = Image.open(png).convert('RGBA').convert('RGBa').resize((PX, PX), Image.LANCZOS).convert('RGBA')
    q = 84
    while True:
        buf = io.BytesIO()
        img.save(buf, 'WEBP', quality=q, method=6, alpha_quality=85)
        if len(buf.getvalue()) <= BUDGET or q <= 44:
            break
        q -= 6
    with open(path, 'wb') as f:
        f.write(buf.getvalue())
    os.remove(png)


def pack(glb, a, only):
    sc = pk.reset()
    bpy.ops.import_scene.gltf(filepath=glb)
    meshes = {o.name: o for o in bpy.data.objects if o.type == 'MESH' and '__' not in o.name}
    for o in bpy.data.objects:
        o.hide_render = True
    cam = pk.preview_scene(bg='#C2C8D0', sun=3.4)
    bpy.data.objects['__floor'].hide_render = True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = int(PX * SUPERSAMPLE)
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.use_persistent_data = True
    sc.cycles.samples = a.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    bpy.context.view_layer.update()
    for name, o in sorted(meshes.items()):
        if name[-3:-1] == '_r' or (only and name not in only):
            continue
        side = is_kind(name, *SIDE_KINDS)
        size = np.ptp(points([o]), axis=0)
        long_one = size[2] > 1.6 * max(size[0], size[1]) and not side and not is_kind(name, 'quiver', 'relic', 'orb', 'tome')
        for suffix, ornament in (('', None), ('-r5', meshes.get(f'{name}_r5'))):
            path = os.path.join(a.out, f'{name}{suffix}.webp')
            if (suffix and not ornament) or (a.skip_existing and os.path.isfile(path)):
                continue
            shown = [x for x in (o, ornament) if x]
            for x in shown:
                x.hide_render = False
            aim(cam, points(shown), VIEW_SIDE if side else VIEW, long_one)
            sc.render.filepath = os.path.join(a.out, f'.{name}{suffix}.png')
            bpy.ops.render.render(write_still=True)
            save(sc.render.filepath, path)
            for x in shown:
                x.hide_render = True
        print('OK', name, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('packs', nargs='+')
    ap.add_argument('--samples', type=int, default=24)
    ap.add_argument('--only', default='')
    ap.add_argument('--skip-existing', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for glb in a.packs:
        pack(glb, a, {s for s in a.only.split(',') if s})


if __name__ == '__main__':
    main()
