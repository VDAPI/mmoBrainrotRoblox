"""Review boards of the eagle owl (postac.pet_sowa, `pet_owl`), with the stage and the perch of plansza_sowa.py.

  python plansza_puchacz.py --glb GLB --frames DIR --mode widoki|ruch|zblizenie|kamera|przed_po|ikona --title T --out PNG
    [--outfit GLB] [--old GLB] [--night GLB] [--px 330] [--samples 12]

DIR holds pet_owl_{fly,flyfast}.json (lune run tools/pets/qa_motion.luau pet_owl fly 1,1.13,...)."""

import argparse
import json
import math
import os
import sys

import bpy  # noqa: F401  (first: bmesh and mathutils need it)
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plansza_sowa import FONT, around, fit, load, perch, points, pose, scene, sheet, shoot, stand_outfit  # noqa: E402
from spec_owl import SPEC  # noqa: E402


def blink(arm):
    """The lids turned down by Data/PetRigs' blink about the eyes' own axes."""
    for t, s in (('L', -1), ('R', 1)):
        pb = arm.pose.bones['Lid' + t]
        axis = (0.99, -s * 0.139, 0)
        m = pb.matrix.copy()
        at = m.translation.copy()
        m = Matrix.Rotation(math.radians(-SPEC.LID), 4, axis) @ Matrix.Translation(-at) @ m
        m.translation = at
        pb.matrix = m
        bpy.context.view_layer.update()


def main():
    ap = argparse.ArgumentParser()
    for k in ('glb', 'out'):
        ap.add_argument('--' + k, required=True)
    for k in ('frames', 'outfit', 'old', 'night'):
        ap.add_argument('--' + k)
    ap.add_argument('--mode', default='widoki')
    ap.add_argument('--title', default='')
    ap.add_argument('--px', type=int, default=330)
    ap.add_argument('--samples', type=int, default=12)
    a = ap.parse_args()
    tiles, labels = [], []
    px = a.px

    def tile(label, *args, **kw):
        p = f'{a.out}.{len(tiles)}.png'
        shoot(p, *args, **kw)
        tiles.append(p)
        labels.append(label)

    def frames(name):
        return json.load(open(f'{a.frames}/pet_owl_{name}.json'))['frames']

    def floor(z=0.0, hide=False):
        f = bpy.data.objects['__floor']
        f.location.z, f.hide_render = z, hide

    if a.mode == 'widoki':
        scene(a.samples)
        _, arm = load(a.glb)
        c = (0, 0, 1.0)
        perch(arm, SPEC)
        for lab, yaw in (('przod', 0), ('przod 3/4', 35), ('bok', 90), ('tyl 3/4', 150), ('tyl', 180)):
            tile(f'siad: {lab}', around(c, 5.9, yaw, 10), c, px, px)
        hover, fast = frames('fly'), frames('flyfast')
        floor(-0.7)
        for lab, yaw, pitch, fr in (('lot w miejscu, przod', 0, 5, hover[0]), ('lot w miejscu, tyl', 180, 30, hover[1]),
                                    ('szybki lot, bok', 80, 8, fast[0]), ('szybki lot, przod 3/4', 35, -8, fast[1]),
                                    ('szybki lot, tyl z gory', 180, 35, fast[2])):
            pose(arm, fr)
            tile(lab, around(c, 8.6, yaw, pitch), c, px, px)
        sheet(tiles, 5, a.title, a.out, labels)
    elif a.mode == 'ruch':
        scene(a.samples)
        _, arm = load(a.glb)
        c = (0, 0, 1.05)
        floor(-1.2)
        for name, lab, yaw, pitch in (('fly', 'w miejscu', 180, 35), ('flyfast', 'szybki lot', 145, 20)):
            for i in (0, 1, 2, 3):
                pose(arm, frames(name)[i])
                tile(f'{lab}, klatka {i + 1}', around(c, 8.2, yaw, pitch), c, px, px)
        floor()
        c = (0, 0.12, 1.42)
        for shut in (False, True):
            perch(arm, SPEC)
            if shut:
                blink(arm)
            tile('powieki ' + ('zamkniete' if shut else 'otwarte'), around(c, 2.7, 12, 4), c, px, px)
        c = (0, 0, 1.0)
        for yaw in (120, 180):
            perch(arm, SPEC)
            tile('skrzydla zlozone', around(c, 4.6, yaw, 20), c, px, px)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'zblizenie':
        scene(a.samples)
        _, arm = load(a.glb)
        perch(arm, SPEC)
        for lab, c, yaw, pitch, dist in (('glowa', (0, 0.1, 1.5), 25, 3, 2.7), ('futeral na zwoj', (0, 0.1, 0.92), 8, 4, 2.4),
                                         ('obraczka', (-0.12, 0.1, 0.28), -28, 8, 1.7), ('odznaka na plecach', (0, -0.1, 1.05), 172, 22, 3.0)):
            tile(lab, around(c, dist, yaw, pitch), c, px, px)
        pose(arm, frames('flyfast')[0])
        floor(hide=True)
        for lab, c, yaw, pitch, dist in (('skrzydlo z gory', (0.75, 0, 1.25), 185, 50, 4.2),
                                         ('skrzydlo od spodu', (0.6, 0, 1.1), 10, -35, 4.2)):
            tile(lab, around(c, dist, yaw, pitch), c, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'kamera':  # as plansza_sowa's: 35 studs, 35 degrees down, 70 degrees of view, 1280 x 720
        from PIL import Image, ImageDraw, ImageFont
        f = ImageFont.truetype(FONT, 14)
        im = Image.new('RGB', (1280, 34 + 720), '#1E222B')
        d = ImageDraw.Draw(im)
        d.text((10, 8), a.title, font=f, fill='#E8E4D8')
        for k, (sky, yaw, i, lab) in enumerate((('noc', 180, 1, 'noc, zza plecow'), ('dzien', 180, 0, 'dzien, zza plecow'),
                                                ('noc', 0, 1, 'noc, z przodu'), ('dzien', 0, 0, 'dzien, z przodu'))):
            scene(a.samples, sky)
            new, _ = load(a.outfit, 1)
            stand_outfit(new)
            objs, arm = load(a.glb)
            pose(arm, frames('fly')[i])
            for o in [o for o in objs if o.parent is None]:
                o.matrix_world = Matrix.Translation((3.1, -2.4, 4.5)) @ o.matrix_world
            c = (0, 0, 2.4)
            p = f'{a.out}.{k}.png'
            shoot(p, around(c, 35, yaw, 35), c, 1280, 720, fov=70)
            full = Image.open(p).convert('RGB')
            os.remove(p)
            x, y = (k % 2) * 640, 34 + (k // 2) * 360
            im.paste(full.crop((560, 290, 720, 380) if k < 2 else (560, 285, 720, 375)).resize((640, 360), Image.LANCZOS), (x, y))
            im.paste(full.resize((192, 108), Image.LANCZOS), (x + 440, y + 8))
            d.rectangle((x + 439, y + 7, x + 632, y + 116), outline='#E8E4D8')
            d.text((x + 8, y + 6), lab + ' (wycinek x4, w rogu caly ekran)', font=f, fill='#FFFFFF')
        im.save(a.out)
        print('saved', a.out)
    elif a.mode == 'ikona':  # a transparent 512 px portrait
        sc = scene(max(a.samples, 32))
        _, arm = load(a.glb)
        perch(arm, SPEC, look=6, open_=0.05)
        floor(hide=True)
        sc.render.film_transparent = True
        shoot(a.out, *fit(points(), 14, 7, 0.94), 512, 512)
    elif a.mode == 'przed_po':
        scene(a.samples)
        for path, x in ((a.old, -3.4), (a.glb, 0.0), (a.night, 3.4)):
            objs, _ = load(path)
            for o in [o for o in objs if o.parent is None]:
                o.matrix_world = Matrix.Translation((x, 0, 0)) @ o.matrix_world
        c = (0, 0, 1.0)
        tile('z przodu: Nocna Sowa | nowa Sowa | dzis w grze', around(c, 13, 0, 8), c, px * 3, int(px * 1.1))
        tile('z tylu z gory: dzis w grze | nowa Sowa | Nocna Sowa', around(c, 13, 180, 35), c, px * 3, int(px * 1.1))
        sheet(tiles, 1, a.title, a.out, labels)


if __name__ == '__main__':
    main()
