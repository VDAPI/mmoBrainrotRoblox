"""Review boards of the dragon (postac.pet_smok): the exported GLB standing as modelled and flying by the game's own motion
(qa_motion.luau).

  python plansza_smok.py --glb GLB --frames DIR --mode szybko|widoki|zblizenie|szczegoly|ruch|kamera|przed_po|ikona --title T --out PNG
    [--outfit GLB] [--old GLB] [--px 330] [--samples 12]

DIR holds pet_dragon_{fly,flyfast,run}.json (lune run tools/pets/qa_motion.luau pet_dragon fly 1,1.15,...)."""

import argparse
import json
import math
import os
import sys

import bpy  # noqa: F401  (first: bmesh and mathutils need it)
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_dragon as sd  # noqa: E402
from plansza_sowa import FONT, around, fit, load, points, pose, scene, sheet, shoot, stand_outfit  # noqa: E402

GAME = sd.SPEC.GAME


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--glb', required=True)
    ap.add_argument('--frames')
    ap.add_argument('--mode', default='widoki')
    ap.add_argument('--title', default='')
    ap.add_argument('--out', required=True)
    ap.add_argument('--outfit')
    ap.add_argument('--old')
    ap.add_argument('--old-name', default='dzis w grze')
    ap.add_argument('--px', type=int, default=330)
    ap.add_argument('--samples', type=int, default=12)
    a = ap.parse_args()
    tiles, labels = [], []

    def tile(label, *args, **kw):
        p = f'{a.out}.{len(tiles)}.png'
        shoot(p, *args, **kw)
        tiles.append(p)
        labels.append(label)

    def frames(name):
        return json.load(open(f'{a.frames}/pet_dragon_{name}.json'))['frames']

    def floor(z=None):
        f = bpy.data.objects['__floor']
        f.hide_render = z is None
        f.location.z = z or 0

    px = a.px
    c = (0, -0.35, 1.3)
    if a.mode == 'szybko':  # the few looks that decide while modelling
        scene(a.samples)
        load(a.glb, GAME)
        for lab, yaw, pitch, dist in (('przod 3/4', 35, 8, 9.5), ('bok', 90, 6, 9.5), ('tyl z gory', 180, 35, 9.5)):
            tile(lab, around(c, dist, yaw, pitch), c, px, px)
        for lab, q, yaw, pitch, dist in (('glowa', (0, 0.85, 1.95), 35, 5, 3.0), ('glowa bok', (0, 0.75, 1.95), 88, 5, 3.0), ('grzbiet', (0, -0.1, 1.4), 160, 40, 4.4)):
            tile(lab, around(q, dist, yaw, pitch), q, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'widoki':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for lab, yaw in (('przod', 0), ('przod 3/4', 35), ('bok', 90), ('tyl 3/4', 150), ('tyl', 180)):
            tile(f'model: {lab}', around(c, 9.6, yaw, 9), c, px, px)
        hover, fast = frames('fly'), frames('flyfast')
        for lab, yaw, pitch, fr in (('lot w miejscu, przod', 0, 5, hover[0]), ('lot w miejscu, przod 3/4', 40, 10, hover[1]), ('szybki lot, bok', 85, 8, fast[0]),
                                    ('szybki lot, tyl 3/4', 145, 25, fast[1]), ('szybki lot, tyl z gory', 180, 35, fast[2])):
            pose(arm, fr)
            floor(-0.9)
            tile(lab, around(c, 9.6, yaw, pitch), c, px, px)
        sheet(tiles, 5, a.title, a.out, labels)
    elif a.mode == 'zblizenie':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for lab, q, yaw, pitch, dist in (('glowa i zar w gardle', (0, 0.85, 1.95), 30, 2, 2.9), ('glowa z boku, pierscien na rogu', (0, 0.45, 2.0), 82, 6, 3.4),
                                         ('uprzaz i plytka na piersi', (0, 0.4, 1.25), 25, -2, 3.0)):
            tile(lab, around(q, dist, yaw, pitch), q, px, px)
        pose(arm, frames('fly')[0])
        floor()
        for lab, q, yaw, pitch, dist in (('grzbiet, guz uprzezy', (0, -0.1, 1.4), 165, 42, 3.8), ('skrzydlo z gory', (1.05, -0.2, 1.6), 190, 50, 5.0),
                                         ('skrzydlo od spodu', (1.0, -0.2, 1.6), 20, -40, 5.0)):
            tile(lab, around(q, dist, yaw, pitch), q, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'szczegoly':  # the head, the scales on the legs, each wing from close by (v3)
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for lab, q, yaw, pitch, dist in (('glowa z przodu', (0, 0.9, 1.95), 0, 4, 3.4), ('glowa z gory', (0, 0.8, 1.95), 15, 35, 3.6),
                                         ('przednie lapy', (0, 0.3, 0.5), 22, 6, 3.4)):
            tile(lab, around(q, dist, yaw, pitch), q, px, px)
        q = (0.25, -0.5, 0.55)
        tile('tylne lapy', around(q, 3.4, 55, 6), q, px, px)
        pose(arm, frames('fly')[0])
        floor()
        for lab, x in (('lewe skrzydlo', -1.05), ('prawe skrzydlo', 1.05)):
            q = (x, -0.35, 1.5)
            tile(lab, around(q, 5.4, 180, 50), q, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'ruch':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        floor(-1.4)
        for name, lab in (('fly', 'bezczynnosc'), ('flyfast', 'chod gracza'), ('run', 'bieg gracza')):
            for i, fr in enumerate(frames(name)[:4]):
                pose(arm, fr)
                yaw, pitch = ((150, 28), (90, 6), (180, 35), (35, 6))[i]
                tile(f'{lab} {i + 1}/4', around(c, 9.8, yaw, pitch), c, px, px)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'kamera':  # its place is PetController's and PetWander.room's; 35 studs, 35 degrees down, 70 degrees of view, 1280 x 720
        from PIL import Image, ImageDraw, ImageFont
        crops = []
        fr = frames('fly')
        views = (('noc', 180, 'noc, zza plecow'), ('dzien', 180, 'dzien, zza plecow'), ('noc', 0, 'noc, z przodu'), ('dzien', 0, 'dzien, z przodu'))
        for sky, yaw, _ in views:
            scene(a.samples, sky)
            new, _ = load(a.outfit, 1)
            stand_outfit(new)
            objs, arm = load(a.glb, GAME)
            pose(arm, fr[1])
            for o in [o for o in objs if o.parent is None]:
                o.matrix_world = Matrix.Translation((3.5, -3.3, 4.25)) @ o.matrix_world
            t = (0, 0, 2.4)
            p = f'{a.out}.{len(crops)}.png'
            shoot(p, around(t, 35, yaw, 35), t, 1280, 720, fov=70)
            crops.append(Image.open(p).convert('RGB'))
            os.remove(p)
        faces = []
        for sky in ('noc', 'dzien') if a.old else ():  # v3: both versions face to face with the camera, still 35 studs off
            scene(a.samples, sky)
            for path, x in ((a.old, -1.45), (a.glb, 1.45)):
                objs, arm = load(path, GAME)
                pose(arm, fr[1])
                e = arm.matrix_world.to_3x3() @ arm.pose.bones['Head'].matrix.to_3x3() @ arm.data.bones['Head'].matrix_local.to_3x3().inverted() @ Vector((0, 1, 0))
                for o in [o for o in objs if o.parent is None]:  # the head, not the body, looks into it
                    o.matrix_world = Matrix.Translation((-x, 0, 2.6)) @ Matrix.Rotation(math.atan2(e.x, e.y), 4, 'Z') @ o.matrix_world
            t = (0, 0, 3.6)
            p = f'{a.out}.f{len(faces)}.png'
            shoot(p, around(t, 35, 0, 35), t, 1280, 720, fov=70)
            faces.append((sky, Image.open(p).convert('RGB')))
            os.remove(p)
        im = Image.new('RGB', (1280, 34 + 720 + 360 * bool(faces)), '#1E222B')
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 14)
        d.text((10, 8), a.title, font=f, fill='#E8E4D8')
        for k, (cr_, v) in enumerate(zip(crops, views)):
            x, y = (k % 2) * 640, 34 + (k // 2) * 360
            im.paste(cr_.crop((600, 300, 760, 390) if k < 2 else (520, 262, 680, 352)).resize((640, 360), Image.LANCZOS), (x, y))
            im.paste(cr_.resize((192, 108), Image.LANCZOS), (x + (440 if k > 1 else 8), y + 26 if k > 1 else y + 244))
            bx, by = (439, 25) if k > 1 else (7, 243)
            d.rectangle((x + bx, y + by, x + bx + 193, y + by + 109), outline='#E8E4D8')
            d.text((x + 8, y + 6), v[2] + ' (wycinek x4, w rogu caly ekran)', font=f, fill='#FFFFFF')
        for k, (sky, face) in enumerate(faces):
            x = k * 640
            im.paste(face.crop((592, 324, 688, 378)).resize((640, 360), Image.LANCZOS), (x, 754))
            d.text((x + 8, 760), f'{sky}, twarza w twarz, 35 studow (x6,7): {a.old_name} | nowy', font=f, fill='#FFFFFF')
        im.save(a.out)
        print('saved', a.out)
    elif a.mode == 'ikona':  # a transparent 512 px portrait
        sc = scene(max(a.samples, 32))
        _, arm = load(a.glb, GAME)
        pose(arm, frames('fly')[1])
        floor()
        sc.render.film_transparent = True
        shoot(a.out, *fit(points(), 38, 8, 0.96), 512, 512)
    elif a.mode == 'przed_po':  # the old one left, the new one right, in every row
        views = (('przod 3/4', c, 30, 8, 9.6), ('tyl z gory', c, 180, 35, 9.6), ('glowa z gory', (0, 0.8, 1.95), 15, 35, 3.4),
                 ('glowa z boku', (0, 0.75, 1.95), 60, 4, 3.4), ('przednie lapy', (0, 0.3, 0.5), 22, 6, 3.4), ('tylne lapy', (0.25, -0.5, 0.55), 55, 6, 3.4))
        for name, path in ((a.old_name, a.old), ('nowy', a.glb)):
            scene(a.samples)
            load(path, GAME)
            for lab, q, yaw, pitch, dist in views:
                tile(f'{name}: {lab}', around(q, dist, yaw, pitch), q, px, px)
        n = len(views)
        order = [i + n * k for i in range(n) for k in (0, 1)]
        sheet([tiles[i] for i in order], 2, a.title, a.out, [labels[i] for i in order])


if __name__ == '__main__':
    main()
