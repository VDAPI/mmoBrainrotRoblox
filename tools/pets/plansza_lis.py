"""Review boards of the foxes (postac.pet_lis; the snow fox can use them with --model pet_snowfox): the exported GLB at its
size in the game (Data/PetRigs `scale` 1.5), posed by the game's own motion (qa_motion.luau).

  python plansza_lis.py --glb GLB --frames DIR --mode szybko|widoki|ruch|zblizenie|kamera|snieg|przed_po|warianty|ikona --title T
    --out PNG [--model pet_fox] [--outfit GLB] [--old GLB] [--px 330] [--samples 12]

DIR holds <model>_{stand,walk,trot,run,sit}.json (lune run tools/pets/qa_motion.luau pet_fox walk 2,2.1,...).
`warianty` puts two GLBs (--old = the first) side by side."""

import argparse
import json
import math
import os
import sys

import bpy  # noqa: F401  (first: bmesh and mathutils need it)
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plansza_sowa import FONT, around, fit, load, points, pose, sheet, shoot, stand_outfit  # noqa: E402
from plansza_wilk import scene  # noqa: E402
from plansza_szczenie import night, place  # noqa: E402

GAME = 1.5
C = (0, -0.6, 0.95)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--glb', required=True)
    ap.add_argument('--out', required=True)
    for k in ('frames', 'outfit', 'old'):
        ap.add_argument('--' + k)
    ap.add_argument('--model', default='pet_fox')
    ap.add_argument('--mode', default='widoki')
    ap.add_argument('--title', default='')
    ap.add_argument('--names', default='dzis w grze,nowy')  # (przed_po: the rows' names)
    ap.add_argument('--px', type=int, default=330)
    ap.add_argument('--samples', type=int, default=12)
    ap.add_argument('--yaw', type=float, default=68)  # (ikona)
    a = ap.parse_args()
    snow = a.model == 'pet_snowfox'
    tiles, labels = [], []
    px = a.px

    def tile(label, *args, **kw):
        p = f'{a.out}.{len(tiles)}.png'
        shoot(p, *args, **kw)
        tiles.append(p)
        labels.append(label)

    def frames(name):
        return json.load(open(f'{a.frames}/{a.model}_{name}.json'))['frames']

    def look(label, yaw, pitch, dist=10.4, q=C, w=px, h=px):
        tile(label, around(q, dist, yaw, pitch), q, w, h)

    head, back = (0, 0.95, 1.5), (0, -0.05, 1.05)
    if a.mode == 'szybko':
        scene(a.samples)
        load(a.glb, GAME)
        look('przod 3/4', 35, 10)
        look('bok', 90, 6)
        look('tyl z gory', 180, 35)
        look('glowa', 35, 5, 3.9, head)
        look('glowa bok', 88, 5, 3.9, head)
        look('grzbiet', 150, 38, 3.6, back)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'warianty':
        for path, name in ((a.old, 'v1a'), (a.glb, 'v1b')):
            scene(a.samples)
            load(path, GAME)
            look(f'{name}: przod 3/4', 35, 10)
            look(f'{name}: bok', 90, 6)
            look(f'{name}: tyl z gory', 180, 35)
            look(f'{name}: glowa', 32, 5, 3.9, head)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'widoki':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for lab, yaw in (('przod', 0), ('przod 3/4', 35), ('bok', 90), ('tyl 3/4', 145), ('tyl', 180)):
            look(f'model: {lab}', yaw, 10)
        sit, trot = frames('sit')[-1], frames('trot')
        for lab, yaw, pitch, fr in (('siad', 35, 10, sit), ('siad, bok', -80, 8, sit), ('siad, tyl', 160, 25, sit),
                                    ('trucht, bok', 85, 8, trot[0]), ('trucht, tyl z gory', 180, 35, trot[2])):
            pose(arm, fr)
            look(lab, yaw, pitch)
        sheet(tiles, 5, a.title, a.out, labels)
    elif a.mode == 'ruch':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for name, lab in (('walk', 'chod'), ('run', 'bieg')):
            for i, fr in enumerate(frames(name)[:4]):
                pose(arm, fr)
                look(f'{lab} {i + 1}/4', (88, 145, -35, 180)[i], (5, 22, 8, 35)[i])
        blink = arm.data.bones
        pose(arm, frames('sit')[-1])
        look('siad: przednie lapy, kita', 60, 12, 5.0, (0, 0.1, 0.8))
        look('siad: szalik' if snow else 'siad: juki', 118, 24, 4.6, (0, -0.2, 0.9))
        pose(arm, frames('blink')[0])
        for s in 'LR':  # the lid shut: 125 degrees about its side axis (Data/PetRigs lids, blink)
            pb, b = arm.pose.bones['Lid' + s], blink['Lid' + s]
            ax = (b.tail_local - b.head_local).normalized()
            m = pb.matrix.copy()
            at = m.translation.copy()
            now = (m.to_3x3() @ b.matrix_local.to_3x3().inverted()) @ ax
            pb.matrix = Matrix.Translation(at) @ Matrix.Rotation(math.radians(-125), 4, now) @ Matrix.Translation(-at) @ m
        bpy.context.view_layer.update()
        look('powieki zamkniete', 32, 6, 3.9, head)
        look('powieki zamkniete, przod', 0, 4, 3.9, head)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'zblizenie':
        scene(a.samples)
        load(a.glb, GAME)
        look('glowa', 30, 4, 3.6, head)
        look('profil', 88, 4, 3.6, head)
        if snow:
            look('szalik i kryza', 0, 0, 2.9, (0, 0.65, 1.15))
            look('zapinka', 78, 6, 2.2, (0.2, 0.62, 1.2))
            look('szalik z gory', 160, 45, 3.6, (0, 0.1, 1.15))
        else:
            look('chusta', 12, -4, 2.9, (0, 0.65, 1.15))
            look('juk z pieczecia', 90, 8, 2.9, (0.2, 0.05, 0.98))
            look('juki z gory', 160, 45, 3.6, back)
        look('kita', 140, 22, 4.4, (0, -1.6, 0.9))
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'kamera':  # 35 studs, 35 degrees down, 70 degrees of view, 1280 x 720; a crop x4 of each
        from PIL import Image, ImageDraw, ImageFont
        shots = []
        for dark in (False, True):
            for yaw in (180, 0):
                scene(a.samples * (2 if dark else 1))
                new, _ = load(a.outfit, 1)
                stand_outfit(new)
                objs, arm = load(a.glb, GAME)
                if a.frames:
                    pose(arm, frames('trot')[1])
                place(objs, 3.2, -0.6, -20)
                if dark:
                    night()
                t = (0, 0, 2.4)
                p = f'{a.out}.{len(shots)}.png'
                shoot(p, around(t, 35, yaw, 35), t, 1280, 720, fov=70)
                shots.append(Image.open(p).convert('RGB'))
                os.remove(p)
        im = Image.new('RGB', (1280, 34 + 720), '#1E222B')
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 14)
        d.text((10, 8), a.title, font=f, fill='#E8E4D8')
        names = ('dzien, zza plecow', 'dzien, z przodu', 'noc, zza plecow', 'noc, z przodu')
        for k, (s, lab) in enumerate(zip(shots, names)):
            x, y = (k % 2) * 640, 34 + (k // 2) * 360
            x0 = 600 if k % 2 == 0 else 520
            im.paste(s.crop((x0, 330, x0 + 160, 420)).resize((640, 360), Image.LANCZOS), (x, y))
            im.paste(s.resize((192, 108), Image.LANCZOS), (x + 440, y + 244))
            d.rectangle((x + 439, y + 243, x + 632, y + 352), outline='#E8E4D8')
            d.text((x + 8, y + 6), lab + ' (wycinek x4, w rogu caly ekran)', font=f, fill='#FFFFFF')
        im.save(a.out)
        print('saved', a.out)
    elif a.mode == 'snieg':  # the player's camera on snow: the whole screen at 1x, a crop x4 from behind and from the front
        from PIL import Image, ImageDraw, ImageFont
        shots = []
        for yaw in (180, 0):
            scene(a.samples)
            bpy.data.objects['__floor'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.8, 0.84, 0.9, 1)
            new, _ = load(a.outfit, 1)
            stand_outfit(new)
            objs, arm = load(a.glb, GAME)
            if a.frames:
                pose(arm, frames('trot')[1])
            place(objs, 3.2, -0.6, -20)
            t, p = (0, 0, 2.4), f'{a.out}.{len(shots)}.png'
            shoot(p, around(t, 35, yaw, 35), t, 1280, 720, fov=70)
            shots.append(Image.open(p).convert('RGB'))
            os.remove(p)
        im = Image.new('RGB', (1280, 34 + 720 + 360), '#1E222B')
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 14)
        d.text((10, 8), a.title, font=f, fill='#E8E4D8')
        im.paste(shots[0], (0, 34))
        for k, lab in enumerate(('zza plecow (wycinek x4)', 'z przodu (wycinek x4)')):
            x0 = 520 if k else 600
            im.paste(shots[k].crop((x0, 330, x0 + 160, 420)).resize((640, 360), Image.LANCZOS), (k * 640, 754))
            d.text((k * 640 + 8, 760), lab, font=f, fill='#1E222B')
        d.text((8, 40), 'caly ekran 1:1, 1280 x 720', font=f, fill='#1E222B')
        im.save(a.out)
        print('saved', a.out)
    elif a.mode == 'przed_po':
        views = (('przod 3/4', C, 32, 10, 10.4), ('bok', C, 90, 6, 10.4), ('kita z tylu', (0, -2, 0.95), 180, 30, 5.0), ('glowa', head, 32, 5, 3.9))
        for name, path in zip(a.names.split(','), (a.old, a.glb)):
            scene(a.samples)
            load(path, GAME)
            for lab, q, yaw, pitch, dist in views:
                look(f'{name}: {lab}', yaw, pitch, dist, q)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'ikona':
        sc = scene(max(a.samples, 32))
        load(a.glb, GAME)
        bpy.data.objects['__floor'].hide_render = True
        sc.render.film_transparent = True
        shoot(a.out, *fit(points(), a.yaw, 14, 0.95), 512, 512)


if __name__ == '__main__':
    main()
