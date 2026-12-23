"""Review boards of the wolf pups (postac.pet_szczenie): the exported GLBs posed by the game's own motion, as the wolf's
(plansza_wilk.py, whose scene and camera helpers these are).

  python plansza_szczenie.py --glb DIR --frames DIR --mode widoki|bieg|zblizenie|kamera|przed_po|ikona --title T --out PNG
    [--outfit GLB] [--old GLB] [--wolf DIR] [--px 330] [--samples 12]"""

import argparse
import json
import math
import os
import sys

import bpy  # noqa: F401  (first: bmesh and mathutils need it)
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import petkit as pk  # noqa: E402
import plansza_wilk as pw  # noqa: E402
from plansza_wilk import FONT, around, fit, load, pose, scene, sheet, shoot, stand_outfit  # noqa: E402

MODELS = (('pet_pup_snow', 'Śnieżny Szczeniak'), ('pet_pup_wolf', 'Szczenię Wilka'))


def place(objs, x, y, yaw):
    for o in [o for o in objs if o.parent is None]:
        o.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ o.matrix_world


def night():
    """The game's evening (direction C): a dim blue moon, a warm lantern beside the player."""
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            o.data.energy *= 0.32
            o.data.color = (0.55, 0.68, 1.0)
    w = bpy.context.scene.world
    bg = w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.05, 0.075, 0.16, 1)
    bg.inputs[1].default_value = 1.0
    data = bpy.data.lights.new('lantern', 'POINT')
    data.energy, data.color, data.shadow_soft_size = 700, (1.0, 0.72, 0.4), 0.3
    lamp = bpy.data.objects.new('lantern', data)
    lamp.location = (-4.5, -3.0, 6.0)
    bpy.context.scene.collection.objects.link(lamp)


def main():
    ap = argparse.ArgumentParser()
    for k in ('glb', 'out'):
        ap.add_argument('--' + k, required=True)
    for k in ('frames', 'outfit', 'old', 'wolf', 'only'):
        ap.add_argument('--' + k)
    ap.add_argument('--mode', default='widoki')
    ap.add_argument('--title', default='')
    ap.add_argument('--px', type=int, default=330)
    ap.add_argument('--samples', type=int, default=12)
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
            c = (0, 0.02, 0.82)
            sit = json.load(open(f'{a.frames}/{model}_sit.json'))['frames'][-1]
            trot = json.load(open(f'{a.frames}/{model}_trot.json'))['frames']
            for lab, yaw, fr in (('przód 3/4', 35, None), ('przód', 0, None), ('bok', 90, None), ('tył', 180, None),
                                 ('siad', 40, sit), ('siad tył', 145, sit), ('trucht', 80, trot[0]), ('trucht tył', 205, trot[2])):
                if fr:
                    pose(arm, fr)
                tile(f'{nice}: {lab}', around(c, 6.3, yaw, 14), c, px, px)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'bieg':  # (frames: <model>_{jog,run,sit}_qa.json)
        for model, nice in models:
            scene(a.samples)
            _, arm = load(f'{a.glb}/{model}.glb')
            fr = {s: json.load(open(f'{a.frames}/{model}_{s}_qa.json'))['frames'] for s in ('jog', 'run', 'sit')}
            for s, lab, i, yaw, pitch in (('jog', 'trucht', 15, -80, 5), ('jog', 'trucht', 26, 90, 5), ('run', 'bieg', 13, -80, 5),
                                          ('run', 'bieg', 5, 85, 5), ('sit', 'siad', 5, -70, 8), ('sit', 'siad', 5, 100, 8),
                                          ('sit', 'siad', 5, 180, 35), ('jog', 'trucht', 15, 180, 35)):
                pose(arm, fr[s][i])
                tile(f'{nice}: {lab}', around((0, 0, 0.7), 4.6, yaw, pitch), (0, 0, 0.7), px, px)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'zblizenie':
        for model, nice in models:
            scene(a.samples)
            load(f'{a.glb}/{model}.glb')
            for lab, c, yaw, pitch, dist in (('głowa', (0, 0.62, 1.2), 32, 6, 2.5), ('profil lewy', (0, 0.5, 1.15), -88, 4, 2.9),
                                             ('grzbiet z góry', (0, 0.0, 0.95), 160, 40, 3.2)):
                tile(f'{nice}: {lab}', around(c, dist, yaw, pitch), c, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'kamera':
        # the player's camera as on the outfits' boards: 35 studs, 35 degrees down, 70 degrees of view, 1280 x 720
        from PIL import Image, ImageDraw, ImageFont
        shots = []
        for dark in (False, True):
            for back in (True, False):
                scene(a.samples if not dark else a.samples * 2)
                new, _ = load(a.outfit)
                stand_outfit(new)
                for i, (model, _n) in enumerate(models):
                    objs, _arm = load(f'{a.glb}/{model}.glb')
                    place(objs, (3.0, -3.0)[i], -0.4, (-25, 25)[i])
                if dark:
                    night()
                c = (0, 0, 2.4)
                p = f'{a.out}.{dark}{back}.png'
                shoot(p, around(c, 35, 180 if back else 0, 35), c, 1280, 720, fov=70)
                shots.append(Image.open(p).convert('RGB'))
                os.remove(p)
        im = Image.new('RGB', (1280, 34 + 720 + 400), '#1E222B')
        im.paste(shots[0].crop((320, 0, 960, 720)), (0, 34))
        im.paste(shots[2].crop((320, 0, 960, 720)), (640, 34))
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 14)
        d.text((10, 8), a.title, font=f, fill='#E8E4D8')
        # the middle of the frame by day and by night at the game's own size; under them the crops x2
        for k, (s, lab) in enumerate(zip(shots, ('dzień, zza pleców x2', 'dzień, z przodu x2', 'noc, zza pleców x2', 'noc, z przodu x2'))):
            z = s.crop((560, 290, 720, 450)).resize((320, 320), Image.LANCZOS)
            im.paste(z, (k * 320, 34 + 720 + 30))
            d.text((k * 320 + 8, 34 + 720 + 8), lab, font=f, fill='#FFFFFF')
        im = im.crop((0, 0, 1280, 34 + 720 + 350))
        im.save(a.out)
        print('saved', a.out)
    elif a.mode == 'ikona':
        for model, _n in models:
            sc = scene(a.samples)
            load(f'{a.glb}/{model}.glb')
            bpy.data.objects['__floor'].hide_render = True
            sc.render.film_transparent = True
            pet = max((o for o in bpy.data.objects if o.type == 'MESH' and '__' not in o.name),
                      key=lambda o: len(o.data.vertices))
            shoot(f'{a.out}_{model}.png', *fit(pk.coords(pet), -40 if model == 'pet_pup_snow' else 88, 15, 0.92), 512, 512, fov=24)
    elif a.mode == 'przed_po':
        scene(a.samples)
        items = [(a.old, 1.5, -4.2), (f'{a.glb}/pet_pup_wolf.glb', 1, -1.5), (f'{a.glb}/pet_pup_snow.glb', 1, 0.8)]
        if a.wolf:
            items.append((f'{a.wolf}/pet_wolf_ice.glb', 1, 3.9))
        for path, k, x in items:
            objs, _ = load(path)
            for o in [o for o in objs if o.parent is None]:
                o.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(-38), 4, 'Z') \
                    @ Matrix.Scale(k, 4) @ o.matrix_world
        c = (0, 0, 1.0)
        tile('od lewej: Lodowy Wilk (rodzic), Śnieżny Szczeniak, Szczenię Wilka, dziś w grze (oba szczenięta = ten beagle)',
             around(c, 15.5, 0, 14), c, px * 3, int(px * 1.2), lens=60)
        tile('z tyłu z góry', around(c, 15.5, 180, 35), c, px * 3, int(px * 1.2), lens=60)
        sheet(tiles, 1, a.title, a.out, labels)


if __name__ == '__main__':
    main()
