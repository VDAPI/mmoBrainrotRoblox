"""Review boards of the frog (postac.pet_zabka): the exported GLB at its size in the game (Data/PetRigs `scale` 1.2), posed
by the game's own motion (qa_motion.luau).

  python plansza_zabka.py --glb GLB --frames DIR --mode warianty|widoki|ruch|zblizenie|mrugniecie|kamera|przed_po|ikona
    --title T --out PNG [--outfit GLB] [--old GLB] [--px 330] [--samples 12]

DIR holds pet_frog_{stand,walk,hop,run}.json (lune run tools/pets/qa_motion.luau pet_frog hop 2,2.05,...,2.4).
`warianty` puts two GLBs (--old = the first) side by side; the old model is posed with --old_frames."""

import argparse
import json
import math
import os
import sys

import bpy  # noqa: F401  (first: bmesh and mathutils need it)
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plansza_sowa import FONT, around, fit, load, points, pose, sheet, shoot, stand_outfit  # noqa: E402
from plansza_wilk import scene  # noqa: E402
from plansza_szczenie import night, place  # noqa: E402

GAME = 1.2
C = (0, 0.0, 0.5)
HEAD, BACK = (0, 0.24, 0.62), (0, -0.14, 0.62)


def shut(arm, k=1.0):
    """The lids turned down by k of 125 degrees about their side axis (Data/PetRigs lids, blink)."""
    for s in 'LR':
        pb, b = arm.pose.bones['Lid' + s], arm.data.bones['Lid' + s]
        ax = (b.tail_local - b.head_local).normalized()
        m = pb.matrix.copy()
        at = m.translation.copy()
        now = (m.to_3x3() @ b.matrix_local.to_3x3().inverted()) @ ax
        pb.matrix = Matrix.Translation(at) @ Matrix.Rotation(math.radians(-125 * k), 4, now) @ Matrix.Translation(-at) @ m
    bpy.context.view_layer.update()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--glb', required=True)
    ap.add_argument('--out', required=True)
    for k in ('frames', 'outfit', 'old', 'old_frames'):
        ap.add_argument('--' + k)
    ap.add_argument('--mode', default='widoki')
    ap.add_argument('--title', default='')
    ap.add_argument('--names', default='dzis w grze,nowa')
    ap.add_argument('--px', type=int, default=330)
    ap.add_argument('--samples', type=int, default=12)
    ap.add_argument('--yaw', type=float, default=62)  # (ikona)
    a = ap.parse_args()
    tiles, labels = [], []
    px = a.px

    def frames(name, where=None):
        return json.load(open(f'{where or a.frames}/pet_frog_{name}.json'))['frames']

    def look(label, yaw, pitch, dist=5.3, q=C):
        p = f'{a.out}.{len(tiles)}.png'
        shoot(p, around(q, dist, yaw, pitch), q, px, px)
        tiles.append(p)
        labels.append(label)

    if a.mode in ('warianty', 'przed_po'):
        two = a.mode == 'warianty'
        for path, name, fr in zip((a.old, a.glb), ('v1a', 'v1b') if two else a.names.split(','), (a.old_frames, a.frames)):
            scene(a.samples)
            _, arm = load(path, GAME)
            look(f'{name}: przod 3/4', 35, 10)
            look(f'{name}: bok', 90, 6)
            look(f'{name}: tyl z gory', 180, 35)
            look(f'{name}: glowa', 32, 6, 3.0, HEAD)
            if not two:
                pose(arm, frames('hop', fr)[6])
                look(f'{name}: skok', 110, 10, 5.6, (0, -0.25, 0.75))
        sheet(tiles, 4 if two else 5, a.title, a.out, labels)
    elif a.mode == 'widoki':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for lab, yaw in (('przod', 0), ('przod 3/4', 35), ('bok', 90), ('tyl 3/4', 145), ('tyl', 180)):
            look(f'siedzi: {lab}', yaw, 10)
        hop = frames('hop')
        look('siedzi: z gory zza plecow', 180, 38)
        for lab, yaw, pitch, i, q in (('wybicie, bok', 90, 5, 3, (0, -0.1, 0.55)), ('skok, bok', 90, 5, 6, (0, -0.45, 0.95)),
                                      ('skok, tyl z gory', 175, 30, 6, (0, -0.4, 0.95)), ('ladowanie, bok', 85, 6, 0, (0, 0, 0.6))):
            pose(arm, hop[i])
            look(lab, yaw, pitch, 6.6, q)
        sheet(tiles, 5, a.title, a.out, labels)
    elif a.mode == 'ruch':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for name, lab in (('walk', 'chod 2,5 studa/s'), ('hop', 'skok 6 studow/s'), ('run', 'bieg 16 studow/s')):
            fr = frames(name)
            for n, i in enumerate((1, 3, 5, 7)):
                pose(arm, fr[i])
                look(f'{lab} {n + 1}/4', (90, 90, 178, 90)[n] if name == 'run' else (90, 60, 120, 90)[n], (4, 10, 8, 4)[n] if n != 2 or name != 'run' else 35,
                     6.8, (0, -0.35, {'walk': 0.65, 'hop': 0.85}.get(name) or (0.8, 0.9, 1.2, 1.5)[n]))
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'zblizenie':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        look('glowa', 30, 6, 2.7, HEAD)
        look('zza plecow', 180, 38, 2.7, (0, -0.05, 0.66))
        look('grzbiet', 150, 42, 2.9, BACK)
        look('lilia na barku', 130, 34, 2.0, (0.2, 0, 0.7))
        look('skora i lapy', 78, 14, 2.9, (0.15, 0.05, 0.38))
        look('brzuch', 8, -3, 2.9, (0, 0.2, 0.4))
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'mrugniecie':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for k in (0, 0.5, 1):
            pose(arm, frames('stand')[0])
            shut(arm, k)
            look(('otwarte', 'w polowie', 'zamkniete')[int(k * 2)], 28, 8, 2.8, HEAD)
        look('zamkniete, przod', 0, 8, 2.8, HEAD)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'kamera':  # 35 studs, 35 degrees down, 70 degrees of view, 1280 x 720; a crop x4 of each
        from PIL import Image, ImageDraw, ImageFont
        shots = []
        for dark in (False, True):
            for yaw in (180, 0):
                scene(a.samples * (2 if dark else 1))
                new, _ = load(a.outfit, 1)
                stand_outfit(new)
                objs, arm = load(a.glb, GAME)
                place(objs, 3.0, -0.6, -20)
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
        for k, (s, lab) in enumerate(zip(shots, ('dzien, zza plecow', 'dzien, z przodu', 'noc, zza plecow', 'noc, z przodu'))):
            x, y = (k % 2) * 640, 34 + (k // 2) * 360
            x0 = 600 if k % 2 == 0 else 520
            im.paste(s.crop((x0, 330, x0 + 160, 420)).resize((640, 360), Image.LANCZOS), (x, y))
            im.paste(s.resize((192, 108), Image.LANCZOS), (x + 440, y + 244))
            d.rectangle((x + 439, y + 243, x + 632, y + 352), outline='#E8E4D8')
            d.text((x + 8, y + 6), lab + ' (wycinek x4, w rogu caly ekran)', font=f, fill='#FFFFFF')
        im.save(a.out)
        print('saved', a.out)
    elif a.mode == 'ikona':
        sc = scene(max(a.samples, 32))
        load(a.glb, GAME)
        bpy.data.objects['__floor'].hide_render = True
        sc.render.film_transparent = True
        shoot(a.out, *fit(points(), a.yaw, 27, 0.95), 512, 512)


if __name__ == '__main__':
    main()
