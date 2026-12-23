"""Review boards of the wolf (postac.pet_wilk): the exported GLBs, posed by the game's own motion (qa_motion.luau).

  python plansza_wilk.py --glb DIR --frames DIR --mode widoki|bieg|zblizenie|kamera|przed_po|ikona --title T --out PNG
    [--outfit GLB] [--old GLB] [--px 330] [--samples 12]

DIR of frames holds <model>_sit.json and <model>_trot.json (lune run tools/pets/qa_motion.luau MODEL sit 8 / trot ...)."""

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
from qa_render import to_blender, turn_to_blender  # noqa: E402

MODELS = (('pet_wolf_ice', 'Lodowy Wilk'), ('pet_wolf_dusk', 'Wilk Zmierzchu'))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == 'MESH' and ('__' in o.name or o.name.startswith('Icosphere')):
            o.hide_render = True
    arm = next((o for o in new if o.type == 'ARMATURE'), None)
    return new, arm


def pose(arm, frame):
    """The armature by a frame of qa_motion.luau (every bone's world turn and joint)."""
    fb = frame['bones']
    mw = arm.matrix_world
    mw3 = mw.to_3x3()
    inv = mw.inverted()
    off = (mw @ arm.data.bones['PetRoot'].head_local) - to_blender(fb['PetRoot']['p'])
    for b in arm.data.bones:
        e = fb.get(b.name)
        if e:
            m = (turn_to_blender(e['w']) @ mw3 @ b.matrix_local.to_3x3()).to_4x4()
            m.translation = to_blender(e['p']) + off
            arm.pose.bones[b.name].matrix = inv @ m
            bpy.context.view_layer.update()


def stand_outfit(objs):
    """An outfit's GLB faces -Y with its origin in the hips and has no head: turned, on its feet, with a plain head."""
    low = min((o.matrix_world @ Vector(c)).z for o in objs if o.type == 'MESH' and not o.hide_render
              for c in o.bound_box)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2.72))
    head = bpy.context.object
    head.scale = (1.16, 1.12, 1.2)
    m = head.modifiers.new('round', 'BEVEL')
    m.width, m.segments = 0.3, 5
    pk.clay(head, '#D9B08C')
    for o in [o for o in objs if o.parent is None] + [head]:
        o.matrix_world = Matrix.Translation((0, 0, -low)) @ Matrix.Rotation(math.pi, 4, 'Z') @ o.matrix_world


def scene(samples):
    sc = pk.reset()
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 2
    sc.cycles.caustics_reflective = False
    pk.preview_scene(bg='#A7AEB8', sun=2.6)
    f = bpy.data.objects['__floor']
    f.is_shadow_catcher = False
    f.scale = (6, 6, 1)
    pk.clay(f, '#7F8894')
    f.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
    return sc


def shoot(path, loc, target, w, h, fov=None, lens=50):
    sc = bpy.context.scene
    cam = sc.camera
    cam.location = Vector(loc)
    cam.data.sensor_fit = 'VERTICAL'
    if fov:
        cam.data.angle = math.radians(fov)
    else:
        cam.data.lens = lens
    pk._look_at(cam, target)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def around(c, dist, yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return (c[0] + math.sin(y) * math.cos(p) * dist, c[1] + math.cos(y) * math.cos(p) * dist, c[2] + math.sin(p) * dist)


def fit(co, yaw, pitch, fill, fov=24.0):
    """The camera (place, target) at `yaw`, `pitch` whose square frame holds every point of `co`, centred, the wider
    way over `fill` of it."""
    c = (co.min(axis=0) + co.max(axis=0)) / 2
    dist = 12.0
    for _ in range(12):
        at = np.array(around(c, dist, yaw, pitch))
        f = (c - at) / np.linalg.norm(c - at)
        r = np.cross(f, (0, 0, 1))
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        q = co - at
        d = q @ f
        x, y = (q @ r) / d, (q @ u) / d
        c = c + (r * (x.max() + x.min()) + u * (y.max() + y.min())) / 2 * dist
        size = max(np.ptp(x), np.ptp(y)) / 2
        dist *= size / (math.tan(math.radians(fov / 2)) * fill)
    return around(c, dist, yaw, pitch), tuple(c)


def sheet(tiles, cols, title, out, labels=None):
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(t).convert('RGB') for t in tiles]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    im = Image.new('RGB', (cols * w, rows * h + 34), '#1E222B')
    d = ImageDraw.Draw(im)
    d.text((10, 8), title, font=ImageFont.truetype(FONT, 14), fill='#E8E4D8')
    for i, t in enumerate(ims):
        x, y = (i % cols) * w, 34 + (i // cols) * h
        im.paste(t, (x, y))
        if labels:
            d.text((x + 8, y + 6), labels[i], font=ImageFont.truetype(FONT, 13), fill='#12151C')
    im.save(out)
    for t in tiles:
        os.remove(t)
    print('saved', out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--glb', required=True)
    ap.add_argument('--frames')
    ap.add_argument('--mode', default='widoki')
    ap.add_argument('--title', default='')
    ap.add_argument('--out', required=True)
    ap.add_argument('--outfit')
    ap.add_argument('--old')
    ap.add_argument('--px', type=int, default=330)
    ap.add_argument('--samples', type=int, default=12)
    ap.add_argument('--only')
    a = ap.parse_args()
    models = [m for m in MODELS if not a.only or a.only in m[0]]
    tiles, labels = [], []

    def tile(label, *args, **kw):
        p = f'{a.out}.{len(tiles)}.png'
        shoot(p, *args, **kw)
        tiles.append(p)
        labels.append(label)

    px = a.px
    if a.mode == 'widoki':
        for model, nice in models:
            scene(a.samples)
            _, arm = load(f'{a.glb}/{model}.glb')
            c = (0, 0.12, 1.0)
            sit = json.load(open(f'{a.frames}/{model}_sit.json'))['frames'][-1]
            trot = json.load(open(f'{a.frames}/{model}_trot.json'))['frames']
            for lab, yaw, fr in (('przod 3/4', 35, None), ('bok', 90, None), ('tyl', 180, None), ('siad', 40, sit),
                                 ('siad tyl', 145, sit), ('trucht', 80, trot[0]), ('trucht 3/4', 35, trot[1]),
                                 ('trucht tyl', 205, trot[2])):
                if fr:
                    pose(arm, fr)
                tile(f'{nice}: {lab}', around(c, 8.6, yaw, 14), c, px, px)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'bieg':  # one stride of the gallop from the side, the camera at the ground: the paws stand on it
        for model, nice in models:
            scene(a.samples)
            _, arm = load(f'{a.glb}/{model}.glb')
            frames = json.load(open(f'{a.frames}/{model}_run_qa.json'))['frames']
            for fr in frames[:8]:
                pose(arm, fr)
                tile(f"{nice}: bieg {fr['t'] - frames[0]['t']:.2f} s", around((0, 0.12, 0.95), 8.0, 90, 3), (0, 0.12, 0.95), px, px)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'zblizenie':
        for model, nice in models:
            scene(a.samples)
            load(f'{a.glb}/{model}.glb')
            for lab, c, yaw, pitch, dist in (('glowa', (0, 1.2, 1.72), 32, 6, 3.0), ('profil', (0, 1.0, 1.65), 88, 4, 3.6),
                                             ('grzbiet z gory', (0, 0.35, 1.45), 150, 38, 4.0)):
                tile(f'{nice}: {lab}', around(c, dist, yaw, pitch), c, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'kamera':
        # the player's camera as on the outfits' boards: 35 studs, 35 degrees down, 70 degrees of view, 1280 x 720
        from PIL import Image, ImageDraw, ImageFont
        crops = []
        for back in (True, False):
            scene(a.samples)
            new, _ = load(a.outfit)
            stand_outfit(new)
            for i, (model, _n) in enumerate(models):
                objs, arm = load(f'{a.glb}/{model}.glb')
                for o in [o for o in objs if o.parent is None]:
                    o.matrix_world = Matrix.Translation(((3.6, -3.6)[i], -0.4, 0)) \
                        @ Matrix.Rotation(math.radians((-25, 25)[i]), 4, 'Z') @ o.matrix_world
            c = (0, 0, 2.4)
            p = f'{a.out}.{back}.png'
            shoot(p, around(c, 35, 180 if back else 0, 35), c, 1280, 720, fov=70)
            crops.append(Image.open(p).convert('RGB'))
            os.remove(p)
        im = Image.new('RGB', (1280, 720 + 34), '#1E222B')
        im.paste(crops[0], (0, 34))
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 14)
        d.text((10, 8), a.title, font=f, fill='#E8E4D8')
        for k, (cr_, lab) in enumerate(zip(crops, ('wycinek x2: zza plecow', 'wycinek x2: z przodu'))):
            z = cr_.crop((540, 295, 740, 430)).resize((400, 270), Image.LANCZOS)
            y = 34 + 10 + k * 300
            im.paste(z, (1280 - 410, y))
            d.rectangle((1280 - 411, y - 1, 1280 - 10, y + 270), outline='#E8E4D8')
            d.text((1280 - 406, y + 272), lab, font=f, fill='#FFFFFF')
        im.save(a.out)
        print('saved', a.out)
    elif a.mode == 'ikona':  # transparent 512 px portraits: <out>_<model>.png
        for model, _n in models:
            sc = scene(a.samples)
            load(f'{a.glb}/{model}.glb')
            bpy.data.objects['__floor'].hide_render = True
            sc.render.film_transparent = True
            pet = max((o for o in bpy.data.objects if o.type == 'MESH' and '__' not in o.name),
                      key=lambda o: len(o.data.vertices))
            shoot(f'{a.out}_{model}.png', *fit(pk.coords(pet), -40, 12, 0.92), 512, 512, fov=24)
    elif a.mode == 'przed_po':
        scene(a.samples)
        items = [(a.old, 1.0, -3.6)] + [(f'{a.glb}/{m}.glb', 1.0, x) for (m, _n), x in zip(models, (-0.4, 3.4))]
        for path, k, x in items:
            objs, _ = load(path)
            for o in [o for o in objs if o.parent is None]:
                o.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(-38), 4, 'Z') \
                    @ Matrix.Scale(k, 4) @ o.matrix_world
        c = (0, 0, 1.0)
        tile('od lewej: Wilk Zmierzchu, Lodowy Wilk, dzis w grze (oba wilki = ten beagle, 1,3 studa)', around(c, 15.5, 0, 14), c,
             px * 3, int(px * 1.3), lens=62)
        tile('z tylu z gory, od lewej: dzis w grze, Lodowy Wilk, Wilk Zmierzchu', around(c, 15.5, 180, 35), c, px * 3, int(px * 1.3), lens=62)
        sheet(tiles, 1, a.title, a.out, labels)


if __name__ == '__main__':
    main()
