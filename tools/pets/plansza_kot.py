"""Review boards of the witch's cat (postac.pet_kot): the exported GLB as modelled and moved by the game's own motion
(qa_motion.luau), at its size in the game (Data/PetRigs scale 1.4).

  python plansza_kot.py --glb GLB --frames DIR --mode widoki|zblizenie|ruch|kamera|przed_po|ikona|mrugniecie --title T --out PNG
    [--outfit GLB] [--old GLB] [--px 330] [--samples 12]

DIR holds pet_cat_{stand,sit,walk,trot,run}.json (qa_motion.luau pet_cat <scenario> <times> <studs/s over 1.4>)."""

import argparse
import json
import math
import os
import sys

import bpy  # noqa: F401  (first: bmesh and mathutils need it)
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plansza_sowa import FONT, around, fit, load, points, pose, scene, sheet, shoot, stand_outfit  # noqa: E402

GAME = 1.4
C = (0, -0.05, 0.98)
SIT = (0, -0.35, 0.72)
HEAD = (0, 0.75, 1.4)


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
    a = ap.parse_args()
    tiles, labels = [], []

    def tile(label, *args, **kw):
        p = f'{a.out}.{len(tiles)}.png'
        shoot(p, *args, **kw)
        tiles.append(p)
        labels.append(label)

    def frames(name):
        return json.load(open(f'{a.frames}/pet_cat_{name}.json'))['frames']

    px = a.px
    if a.mode == 'widoki':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for lab, yaw in (('przod', 0), ('przod 3/4', 35), ('bok', 90), ('tyl 3/4', 150), ('tyl', 180)):
            tile(f'model: {lab}', around(C, 6.2, yaw, 9), C, px, px)
        for lab, name, i, yaw, pitch in (('siad', 'sit', 2, 35, 8), ('siad, tyl z gory', 'sit', 2, 180, 35), ('stoi', 'stand', 1, -60, 8),
                                         ('chod', 'walk', 0, 90, 6), ('bieg, tyl z gory', 'run', 3, 165, 35)):
            pose(arm, frames(name)[i])
            q = SIT if name == 'sit' else C
            tile(lab, around(q, 6.4, yaw, pitch), q, px, px)
        sheet(tiles, 5, a.title, a.out, labels)
    elif a.mode == 'zblizenie':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for lab, q, yaw, pitch, dist in (('pysk', HEAD, 28, 4, 2.5), ('naderwane ucho, dzwoneczek', (0, 0.6, 1.6), 118, 14, 2.6),
                                         ('kaptur z tylu', (0, 0.55, 1.35), 195, 32, 2.9), ('sakiewka z ziolami', (0.15, 0.55, 0.95), 80, 6, 2.0),
                                         ('ogon', (0, -0.85, 1.35), 180, 18, 3.0), ('lapy', (0, 0.3, 0.35), 25, 14, 2.2)):
            tile(lab, around(q, dist, yaw, pitch), q, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'mrugniecie':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for lab, k in (('oczy otwarte', 0.0), ('w polowie', 0.5), ('zamkniete', 1.0)):
            for t, s in (('L', -1), ('R', 1)):  # as Logic/PetMotion.lids: about the lid's own axis, 125 degrees
                b = arm.data.bones['Lid' + t]
                ax = Vector((0.972 * 1, 0, 0)) + Vector((0, -0.234 * s, 0))
                m = Matrix.Rotation(-math.radians(125) * k, 4, ax)
                p = b.head_local
                arm.pose.bones[b.name].matrix = Matrix.Translation(p) @ m @ Matrix.Translation(-p) @ b.matrix_local
            bpy.context.view_layer.update()
            tile(lab, around(HEAD, 2.2, 20, 4), HEAD, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'ruch':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for name, lab, looks in (('stand', 'stoi', ((90, 6), (35, 8), (180, 35))), ('sit', 'siad', ((90, 6), (-35, 8), (180, 35))),
                                 ('walk', 'chod', ((90, 5), (90, 5), (-90, 5), (180, 35))), ('trot', 'trucht', ((90, 5), (-90, 5), (30, 8), (180, 35))),
                                 ('run', 'bieg', ((90, 5), (90, 5), (-90, 5), (180, 35)))):
            fr = frames(name)
            for i, (yaw, pitch) in enumerate(looks):
                pose(arm, fr[min(i, len(fr) - 1)])
                q = SIT if name == 'sit' else C
                tile(f'{lab} {i + 1}', around(q, 6.4, yaw, pitch), q, px, px)
        sheet(tiles, 6, a.title, a.out, labels)
    elif a.mode == 'kamera':  # 35 studs, 35 degrees down, 70 degrees of view, 1280 x 720; beside its owner
        from PIL import Image, ImageDraw, ImageFont
        shots = []
        views = (('noc', 180, 'stand', 'noc, zza plecow'), ('dzien', 180, 'walk', 'dzien, zza plecow (chod)'), ('noc', 0, 'stand', 'noc, z przodu'),
                 ('dzien', 180, 'sit', 'dzien, zza plecow (siad)'))
        for sky, yaw, name, _ in views:
            scene(a.samples, sky)
            new, _ = load(a.outfit, 1)
            stand_outfit(new)
            objs, arm = load(a.glb, GAME)
            pose(arm, frames(name)[1])
            for o in [o for o in objs if o.parent is None]:
                o.matrix_world = Matrix.Translation((3.2, -0.6, 0)) @ o.matrix_world
            t = (0, 0, 2.4)
            p = f'{a.out}.{len(shots)}.png'
            shoot(p, around(t, 35, yaw, 35), t, 1280, 720, fov=70)
            shots.append(Image.open(p).convert('RGB'))
            os.remove(p)
        im = Image.new('RGB', (1280, 34 + 720), '#1E222B')
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 14)
        d.text((10, 8), a.title, font=f, fill='#E8E4D8')
        for k, (s, v) in enumerate(zip(shots, views)):
            x, y = (k % 2) * 640, 34 + (k // 2) * 360
            left = 590 if v[1] else 530
            im.paste(s.crop((left, 330, left + 160, 420)).resize((640, 360), Image.LANCZOS), (x, y))
            im.paste(s.resize((192, 108), Image.LANCZOS), (x + 440, y + 244))
            d.rectangle((x + 439, y + 243, x + 632, y + 352), outline='#E8E4D8')
            d.text((x + 8, y + 6), v[3] + ' (wycinek x4, w rogu caly ekran)', font=f, fill='#FFFFFF')
        im.save(a.out)
        print('saved', a.out)
    elif a.mode == 'ikona':  # a transparent 512 px portrait
        sc = scene(max(a.samples, 32))
        _, arm = load(a.glb, GAME)
        pose(arm, frames('stand')[1])
        bpy.data.objects['__floor'].hide_render = True
        sc.render.film_transparent = True
        shoot(a.out, *fit(points(), -38, 8, 0.94), 512, 512)
    elif a.mode == 'przed_po':
        views = (('przod 3/4', C, 32, 8, 6.2), ('bok', C, 90, 6, 6.2), ('tyl z gory', C, 180, 35, 6.2), ('pysk', HEAD, 28, 4, 2.8))
        for name, path in (('dzis w grze', a.old), ('nowy', a.glb)):
            scene(a.samples)
            load(path, GAME)
            for lab, q, yaw, pitch, dist in views:
                tile(f'{name}: {lab}', around(q, dist, yaw, pitch), q, px, px)
        sheet(tiles, 4, a.title, a.out, labels)


if __name__ == '__main__':
    main()
