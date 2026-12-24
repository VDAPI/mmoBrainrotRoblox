"""Wiki pictures of the skinned pets from their Blender models (owner 2026-12-11): `<model>.webp` (512 px, budget 60 KB)
and `<model>-128.webp` (budget 8 KB) on a transparent background with a soft shadow, in tools/wiki-renders' camera
(3/4 from the front, 35 degrees toward the pet's right, 15 degrees up, FOV 22: the pet looks to the right of the
picture; the pet in 84 % of the width and 80 % of the height). A flyer hangs a little over its shadow.
    python wiki_render.py <out dir> <pet .glb>... [--samples 48]
(bpy 5.3.1 as a module, Python 3.13). tools/wiki-renders/overrides.json marks these files `fixed`, so `npm run renders`
keeps them."""

import argparse
import io
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import petkit as pk  # noqa: E402

FLYERS = {'pet_owl', 'pet_dragon', 'pet_drake', 'pet_wisp', 'pet_wraith'}
SUPERSAMPLE = 2
FULL, THUMB = 512, 128
BUDGET = {FULL: 60 * 1024, THUMB: 8 * 1024}
AZIMUTH, ELEVATION, FOV = 35.0, 15.0, 22.0


def frame_camera(cam, pts):
    """Aims the camera along the wiki's view and sets its distance and target so `pts` fill 84 % x 80 %."""
    az, el = math.radians(AZIMUTH), math.radians(ELEVATION)
    back = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    up = Vector((0, 0, 1))
    right = (-back).cross(up).normalized()  # the picture's right
    cup = right.cross(-back).normalized()  # the picture's up
    centre = Vector(pts.mean(axis=0))
    half = math.tan(math.radians(FOV) / 2)
    target, dist = centre, 1.0
    for _ in range(4):
        rel = pts - np.array(target)
        x = rel @ np.array(right)
        y = rel @ np.array(cup)
        z = rel @ np.array(back)
        # the distance at which every point fits (perspective: the nearest points spread the most)
        need = 0.0
        for coord, share in ((x, 0.84), (y, 0.80)):
            need = max(need, float(np.max(np.abs(coord) / (half * share) + z)))
        dist = need
        # centre the projected box
        sx = x / (dist - z)
        sy = y / (dist - z)
        target = target + right * float((sx.max() + sx.min()) / 2 * dist) + cup * float((sy.max() + sy.min()) / 2 * dist)
    cam.location = target + back * dist
    cam.data.lens_unit = 'FOV'
    cam.data.angle = math.radians(FOV)
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


def render(glb, out_dir, samples):
    from PIL import Image

    name = os.path.splitext(os.path.basename(glb))[0]
    pk.reset()
    bpy.ops.import_scene.gltf(filepath=glb)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in meshes:
        if '__' in o.name:  # the markers
            o.hide_render = True
    pet = max(meshes, key=lambda o: len(o.data.vertices))
    cam = pk.preview_scene(bg='#A9B0B8', sun=3.2)
    sc = bpy.context.scene
    sc.render.film_transparent = True
    # the key light from nearly overhead and softer than the previews': a soft shadow right under the pet
    key = bpy.data.objects.get('key')
    if key:
        key.rotation_euler = (math.radians(14), math.radians(4), math.radians(-30))
        key.data.angle = math.radians(40)
    if name in FLYERS:
        for o in bpy.data.objects:
            if o.type in ('ARMATURE', 'MESH') and o.parent is None and not o.name.startswith('__floor'):
                o.location.z += 0.25
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = pet.evaluated_get(dg)
    pts = np.array([tuple(ev.matrix_world @ v.co) for v in ev.data.vertices])
    # the shadow belongs to the picture too: the points cast along the key light onto the ground
    step = pts[:: max(1, len(pts) // 600)]
    down = np.array(key.matrix_world.to_3x3() @ Vector((0, 0, -1))) if key else np.array((0.0, 0.0, -1.0))
    shadow = step - np.outer(step[:, 2] / down[2], down)
    frame_camera(cam, np.vstack([pts, shadow]))
    size = FULL * SUPERSAMPLE
    sc.render.resolution_x = size
    sc.render.resolution_y = size
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    tmp = os.path.join(out_dir, f'.{name}.tmp.png')
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    img = Image.open(tmp).convert('RGBA')
    os.remove(tmp)
    sizes = {}
    for px, suffix, quality in ((FULL, '', 86), (THUMB, '-128', 80)):
        small = img.convert('RGBa').resize((px, px), Image.LANCZOS).convert('RGBA')
        q = quality
        while True:
            buf = io.BytesIO()
            small.save(buf, 'WEBP', quality=q, method=6, alpha_quality=90 if px == FULL else 80)
            data = buf.getvalue()
            if len(data) <= BUDGET[px] or q <= 40:
                break
            q -= 4
        path = os.path.join(out_dir, f'{name}{suffix}.webp')
        with open(path, 'wb') as f:
            f.write(data)
        sizes[path] = (len(data), q)
    for path, (n, q) in sizes.items():
        print(f'{path}: {n // 1024} KB (q{q})')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('glbs', nargs='+')
    ap.add_argument('--samples', type=int, default=48)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for glb in a.glbs:
        render(glb, a.out, a.samples)


if __name__ == '__main__':
    main()
