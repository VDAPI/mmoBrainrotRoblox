"""Wiki pictures of monsters and bosses from the real models of the game (owner 2026-12-27: the wiki showed the old
generated bodies). Same camera and light as tools/pets/wiki_render.py; needs bpy 5.3 (as a module, or Blender itself:
`blender -b --python models.py -- <args>`), numpy and Pillow with WebP.
    python models.py <config.json> <out dir> [--only id,id] [--samples 48] [--gpu] [--draft]
config.json: { "<id>": { "path": "<.glb|.fbx>", "yaw": 0, "azimuth": 35, "elevation": 15, "action": "Idle", "frame": 1,
                         "texture": "<png>", "hide": ["name"], "lift": 0, "tint": "#RRGGBB", "flat": false,
                         "boss": false, "phases": { "2": ["#RRGGBB", 0.1] } } }
Only `path` is required. `yaw` turns a model that does not face the camera (degrees), `action` / `frame` pick a pose so
that nobody stands with the arms spread, `tint` multiplies the texture (`flat`: replaces it), `lift` hangs a flyer over
its shadow (share of its height). Writes <id>.webp and <id>-128.webp, for a boss also <id>-1024.webp and <id>-p<n>.webp.
--draft: 256 px PNGs with few samples, to look at the pose first. The raw models stay out of the repo."""

import argparse
import io
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pets'))

import petkit as pk  # noqa: E402

FULL, THUMB, HERO = 512, 128, 1024
BUDGET = {FULL: 60 * 1024, THUMB: 8 * 1024, HERO: 160 * 1024}
FOV = 22.0


def frame_camera(cam, pts, azimuth, elevation):
    """Aims the camera and sets its distance so `pts` fill 84 % x 80 % of the picture."""
    az, el = math.radians(azimuth), math.radians(elevation)
    back = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    right = (-back).cross(Vector((0, 0, 1))).normalized()
    cup = right.cross(-back).normalized()
    half = math.tan(math.radians(FOV) / 2)
    target, dist = Vector(pts.mean(axis=0)), 1.0
    for _ in range(6):
        rel = pts - np.array(target)
        x, y, z = rel @ np.array(right), rel @ np.array(cup), rel @ np.array(back)
        dist = max(float(np.max(np.abs(c) / (half * share) + z)) for c, share in ((x, 0.84), (y, 0.80)))
        sx, sy = x / (dist - z), y / (dist - z)
        target = target + right * float((sx.max() + sx.min()) / 2 * dist) + cup * float((sy.max() + sy.min()) / 2 * dist)
    cam.location = target + back * dist
    cam.data.lens_unit = 'FOV'
    cam.data.angle = math.radians(FOV)
    cam.data.clip_end = dist * 10
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()


def use_gpu(sc):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = 'GPU'
            print('GPU:', kind)
            return


def load(entry):
    path = entry['path']
    if path.lower().endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    hide = set(entry.get('hide', []))
    meshes = []
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o)
        elif o.type == 'MESH':
            if '__' in o.name or o.name in hide or o.name.startswith('Icosphere'):
                o.hide_render = True
            else:
                meshes.append(o)
    if not meshes:
        raise SystemExit(f'{path}: no mesh')
    if entry.get('texture'):
        img = bpy.data.images.load(entry['texture'])
        for m in {s.material for o in meshes for s in o.material_slots if s.material}:
            m.use_nodes = True
            nt = m.node_tree
            shader = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            node = nt.nodes.new('ShaderNodeTexImage')
            node.image = img
            nt.links.new(node.outputs['Color'], shader.inputs['Base Color'])
    return meshes


def pose(entry):
    """Picks the action whose name contains `action` and stands on `frame`."""
    want = (entry.get('action') or '').lower()
    if want:
        action = next((a for a in bpy.data.actions if want in a.name.lower()), None)
        if action is None:
            raise SystemExit(f'no action like {want!r}: {[a.name for a in bpy.data.actions]}')
        for o in bpy.data.objects:
            if o.type == 'ARMATURE':
                o.animation_data_create()
                o.animation_data.action = action
                slots = getattr(action, 'slots', None)
                if slots and hasattr(o.animation_data, 'action_slot'):
                    o.animation_data.action_slot = slots[0]
    bpy.context.scene.frame_set(int(entry.get('frame', 1)))


def tint(meshes, colour, amount=None, flat=False):
    """amount None: multiply the texture by `colour` (a variant); else mix it toward `colour` (a boss phase)."""
    c = (*[pk.lin(x) for x in pk.rgb(colour)], 1.0)
    for m in {s.material for o in meshes for s in o.material_slots if s.material}:
        nt = m.node_tree
        shader = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None) if nt else None
        if shader is None:
            continue
        base = shader.inputs['Base Color']
        if flat:
            for link in list(base.links):
                nt.links.remove(link)
            base.default_value = c
            continue
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY' if amount is None else 'MIX'
        mix.inputs['Fac'].default_value = 1.0 if amount is None else amount
        mix.inputs['Color2'].default_value = c
        if base.links:
            nt.links.new(base.links[0].from_socket, mix.inputs['Color1'])
        else:
            mix.inputs['Color1'].default_value = base.default_value
        nt.links.new(mix.outputs['Color'], base)


def points(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in meshes:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get('co', co)
        mat = np.array(ev.matrix_world)
        out.append(co.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3])
        ev.to_mesh_clear()
    return np.vstack(out)


def move_roots(matrix_fn):
    for o in bpy.data.objects:
        if o.parent is None and o.type in ('ARMATURE', 'MESH', 'EMPTY'):
            o.matrix_world = matrix_fn(o.matrix_world)
    bpy.context.view_layer.update()


def shoot(path):
    from PIL import Image

    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = Image.open(path).convert('RGBA')
    img.load()
    os.remove(path)
    return img


def save(img, path, px, quality):
    from PIL import Image

    small = img.convert('RGBa').resize((px, px), Image.LANCZOS).convert('RGBA')
    q = quality
    while True:
        buf = io.BytesIO()
        small.save(buf, 'WEBP', quality=q, method=6, alpha_quality=80 if px == THUMB else 90)
        if len(buf.getvalue()) <= BUDGET[px] or q <= 40:
            break
        q -= 4
    with open(path, 'wb') as f:
        f.write(buf.getvalue())


def render(name, entry, out, args):
    from mathutils import Matrix

    sc = pk.reset()
    if args.gpu:
        use_gpu(sc)
    meshes = load(entry)
    pose(entry)
    if entry.get('yaw'):
        turn = Matrix.Rotation(math.radians(entry['yaw']), 4, 'Z')
        move_roots(lambda m: turn @ m)
    # to one size (3 m tall or long) and onto the ground
    pts = points(meshes)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    k = 3.0 / float(max(hi - lo))
    mid = (lo + hi) / 2
    lift = float(entry.get('lift', 0)) * float(hi[2] - lo[2]) * k
    place = Matrix.Translation((0, 0, lift)) @ Matrix.Scale(k, 4) @ Matrix.Translation((-mid[0], -mid[1], -lo[2]))
    move_roots(lambda m: place @ m)
    if entry.get('tint'):
        tint(meshes, entry['tint'], flat=bool(entry.get('flat')))
    cam = pk.preview_scene(bg='#A9B0B8', sun=3.2)
    sc.render.film_transparent = True
    key = bpy.data.objects['key']
    key.rotation_euler = (math.radians(14), math.radians(4), math.radians(-30))
    key.data.angle = math.radians(40)
    bpy.context.view_layer.update()
    pts = points(meshes)
    step = pts[:: max(1, len(pts) // 600)]
    down = np.array(key.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    frame_camera(cam, np.vstack([pts, step - np.outer(step[:, 2] / down[2], down)]),
                 entry.get('azimuth', 35.0), entry.get('elevation', 15.0))
    boss = bool(entry.get('boss'))
    size = 256 if args.draft else HERO
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.cycles.samples = 12 if args.draft else args.samples * (2 if boss else 1)
    sc.cycles.use_denoising = True
    tmp = os.path.join(out, f'.{name}.tmp.png')
    img = shoot(tmp)
    if args.draft:
        img.save(os.path.join(out, f'{name}.png'))
        return
    save(img, os.path.join(out, f'{name}.webp'), FULL, 86)
    save(img, os.path.join(out, f'{name}-128.webp'), THUMB, 80)
    if boss:
        save(img, os.path.join(out, f'{name}-1024.webp'), HERO, 86)
        shown = None
        for phase, (colour, amount) in sorted(entry.get('phases', {}).items()):
            if shown:  # the last phase's colour off again
                for m in {s.material for o in meshes for s in o.material_slots if s.material}:
                    for n in [n for n in m.node_tree.nodes if n.type == 'MIX_RGB' and n.blend_type == 'MIX']:
                        n.inputs['Fac'].default_value = 0
            tint(meshes, colour, amount)
            shown = phase
            save(shoot(tmp), os.path.join(out, f'{name}-p{phase}.webp'), FULL, 86)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('config')
    ap.add_argument('out')
    ap.add_argument('--only', default='')
    ap.add_argument('--samples', type=int, default=48)
    ap.add_argument('--gpu', action='store_true')
    ap.add_argument('--draft', action='store_true')
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    with open(a.config, encoding='utf-8') as f:
        config = json.load(f)
    only = {s for s in a.only.split(',') if s}
    failed = []
    for name, entry in config.items():
        if only and name not in only:
            continue
        try:
            render(name, entry, a.out, a)
            print('OK', name, flush=True)
        except (Exception, SystemExit) as e:  # one broken file must not stop the rest
            failed.append(name)
            print('FAILED', name, e, flush=True)
    if failed:
        raise SystemExit('failed: ' + ', '.join(failed))


if __name__ == '__main__':
    main()
