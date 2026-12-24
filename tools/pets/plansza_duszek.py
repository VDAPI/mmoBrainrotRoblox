"""Review boards of the wisp (postac.pet_duszek): the exported GLB, floating by the game's own motion (qa_motion.luau).

  python plansza_duszek.py --glb GLB --frames DIR --mode szybko|warianty|widoki|zblizenie|ruch|kamera|przed_po|ikona --title T --out PNG
    [--outfit GLB] [--old GLB] [--glb2 GLB --frames2 DIR] [--px 330] [--samples 12]

DIR holds pet_wisp_{fly,flyfast,run}.json (lune run tools/pets/qa_motion.luau pet_wisp fly 2,2.7,3.4,4.1). The game's one light
(Data/PetRigs `glowAt`) is drawn as a soft lamp behind the heart's rear end in the player's camera at night, never on the other boards."""

import argparse
import json
import math
import os
import sys

import bpy  # noqa: F401  (first: bmesh and mathutils need it)
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_wisp as sw  # noqa: E402
from plansza_sowa import FONT, around, fit, load, points, pose, scene, sheet, shoot, stand_outfit  # noqa: E402

GAME = sw.SPEC.GAME
MID = (0, -0.05, 0.86)
LAMP = (0.045, -0.87, 0.84)  # Data/PetRigs `glowAt` in the game's studs, from the feet; v2's: before the heart
LAMP_V2 = (0, 0.62, 0.72)
AT = (2.9, -2.4, 4.45)  # beside and behind the owner, hovering as Controllers/PetController puts it (4.8 less PetWander.room's half of what it grew)


def lamp(at, power):
    """The PointLight of the game: range 7, no shadows."""
    d = bpy.data.lights.new('lamp', 'POINT')
    d.energy, d.color, d.shadow_soft_size, d.use_shadow = power, (0.78, 0.92, 1.0), 0.05, False
    o = bpy.data.objects.new('lamp', d)
    o.location = at
    bpy.context.scene.collection.objects.link(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--glb', required=True)
    ap.add_argument('--glb2')
    ap.add_argument('--frames')
    ap.add_argument('--frames2')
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

    def frames(name, d=None):
        return json.load(open(f'{d or a.frames}/pet_wisp_{name}.json'))['frames']

    def floor(z=None):
        f = bpy.data.objects['__floor']
        f.hide_render = z is None
        f.location.z = z or 0

    def moved(objs, m):
        for o in [o for o in objs if o.parent is None]:
            o.matrix_world = m @ o.matrix_world
        bpy.context.view_layer.update()

    def camera_shot(glb, fr, sky, yaw, lamp_at=LAMP):
        """The whole 1280 x 720 screen: 35 studs, 35 degrees down, 70 degrees of view, beside a player."""
        from PIL import Image
        scene(a.samples, sky)
        new, _ = load(a.outfit, 1)
        stand_outfit(new)
        objs, arm = load(glb, GAME)
        if fr:
            pose(arm, fr)
        moved(objs, Matrix.Translation(AT))
        if sky == 'noc':
            lamp([u + v for u, v in zip(AT, lamp_at)], 14)
        t = (0, 0, 2.4)
        p = f'{a.out}.k.png'
        shoot(p, around(t, 35, yaw, 35), t, 1280, 720, fov=70)
        im = Image.open(p).convert('RGB')
        os.remove(p)
        return im

    def board(shots, cols):
        """Crops four times larger, the whole screen in a corner."""
        from PIL import Image, ImageDraw, ImageFont
        rows = (len(shots) + cols - 1) // cols
        im = Image.new('RGB', (640 * cols, 34 + 360 * rows), '#1E222B')
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 14)
        d.text((10, 8), a.title, font=f, fill='#E8E4D8')
        for k, (s, yaw, lab) in enumerate(shots):
            x, y = (k % cols) * 640, 34 + (k // cols) * 360
            im.paste(s.crop((590, 292, 750, 382) if yaw else (530, 270, 690, 360)).resize((640, 360), Image.LANCZOS), (x, y))
            bx, by = (8, 244) if yaw else (440, 26)
            im.paste(s.resize((192, 108), Image.LANCZOS), (x + bx, y + by))
            d.rectangle((x + bx - 1, y + by - 1, x + bx + 192, y + by + 108), outline='#E8E4D8')
            d.text((x + 8, y + 6), lab + ' (wycinek x4, w rogu caly ekran)', font=f, fill='#FFFFFF')
        im.save(a.out)
        print('saved', a.out)

    px, c = a.px, MID
    if a.mode == 'szybko':  # the few looks that decide while modelling
        scene(a.samples)
        load(a.glb, GAME)
        for lab, yaw, pitch, dist in (('przod', 0, 5, 5.4), ('przod 3/4', 35, 10, 5.4), ('bok', 90, 6, 5.4), ('tyl z gory', 180, 35, 5.4)):
            tile(lab, around(c, dist, yaw, pitch), c, px, px)
        for lab, q, yaw, pitch, dist in (('twarz', (0, 0.1, 1.27), 12, 5, 2.3), ('serce', (0, 0.2, 0.78), 15, 8, 2.3)):
            tile(lab, around(q, dist, yaw, pitch), q, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'warianty':  # v1a beside v1b: the model, then the player's camera
        from PIL import Image
        for glb, d, nm in ((a.glb, a.frames, 'v1a'), (a.glb2, a.frames2, 'v1b')):
            scene(a.samples)
            _, arm = load(glb, GAME)
            pose(arm, frames('fly', d)[1])
            floor(-0.4)
            for lab, yaw, pitch in (('przod 3/4', 30, 8), ('tyl z gory', 180, 35)):
                tile(f'{nm}: {lab}', around(c, 5.6, yaw, pitch), c, px, px)
            for lab, yaw in (('kamera gracza, noc, zza plecow', 180), ('kamera gracza, noc, z przodu', 0)):
                s = camera_shot(glb, frames('fly', d)[1], 'noc', yaw)
                s = s.crop((625, 292, 715, 382) if yaw else (555, 270, 645, 360)).resize((px, px), Image.LANCZOS)
                p = f'{a.out}.{len(tiles)}.png'
                s.save(p)
                tiles.append(p)
                labels.append(f'{nm}: {lab} (x{px / 90:.0f})')
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'widoki':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        for lab, yaw in (('przod', 0), ('przod 3/4', 35), ('bok', 90), ('tyl 3/4', 145), ('tyl', 180)):
            tile(f'model: {lab}', around(c, 5.4, yaw, 9), c, px, px)
        hover, fast = frames('fly'), frames('flyfast')
        for lab, yaw, pitch, fr in (('w miejscu, przod', 0, 5, hover[0]), ('w miejscu, przod 3/4', 40, 12, hover[1]), ('w ruchu, bok', 88, 8, fast[0]),
                                    ('w ruchu, tyl 3/4', 145, 25, fast[1]), ('w ruchu, tyl z gory', 180, 35, fast[2])):
            pose(arm, fr)
            floor(-0.5)
            tile(lab, around(c, 5.4, yaw, pitch), c, px, px)
        sheet(tiles, 5, a.title, a.out, labels)
    elif a.mode == 'zblizenie':
        scene(a.samples)
        load(a.glb, GAME)
        for lab, q, yaw, pitch, dist in (('kaptur i dwa swiatla', (0, 0.1, 1.28), 14, 4, 2.0), ('serce na lancuchach', (0, 0.2, 0.8), 18, 6, 2.0),
                                         ('tylny koniec serca', (0, -0.35, 0.78), 165, 28, 2.6), ('kaptur: faldy i szew', (0, -0.15, 1.36), 118, 26, 2.1),
                                         ('strzepy szaty', (0, -0.1, 0.35), 125, 8, 2.3), ('rekaw i podszewka', (0.42, 0.25, 0.75), 25, -6, 1.8)):
            tile(lab, around(q, dist, yaw, pitch), q, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'ruch':
        scene(a.samples)
        _, arm = load(a.glb, GAME)
        floor(-0.6)
        for name, lab in (('fly', 'bezczynnosc'), ('flyfast', 'chod gracza'), ('run', 'bieg gracza')):
            for i, fr in enumerate(frames(name)[:4]):
                pose(arm, fr)
                yaw, pitch = ((35, 8), (90, 6), (150, 25), (180, 35))[i]
                tile(f'{lab} {i + 1}/4', around(c, 5.6, yaw, pitch), c, px, px)
        sheet(tiles, 4, a.title, a.out, labels)
    elif a.mode == 'kamera':
        fr = frames('fly')[1]
        views = (('noc', 180, 'noc, zza plecow'), ('dzien', 180, 'dzien, zza plecow'), ('noc', 0, 'noc, z przodu'), ('dzien', 0, 'dzien, z przodu'))
        board([(camera_shot(a.glb, fr, sky, yaw), yaw, lab) for sky, yaw, lab in views], 2)
    elif a.mode == 'ikona':  # a transparent 512 px portrait
        sc = scene(max(a.samples, 32))
        _, arm = load(a.glb, GAME)
        pose(arm, frames('fly')[1])
        floor()
        sc.render.film_transparent = True
        shoot(a.out, *fit(points(), 24, 8, 0.96), 512, 512)
    elif a.mode == 'przed_po':  # the version before always on the left, the new one always on the right
        from PIL import Image
        for lab, yaw, pitch in (('z przodu', 24, 8), ('z tylu z gory', 180, 35)):
            for path, nm in ((a.old, 'v2'), (a.glb, 'v3')):
                scene(a.samples)
                load(path, GAME)
                tile(f'{nm}, {lab}', around(c, 5.4, yaw, pitch), c, px, px)
        for lab, yaw in (('kamera gracza, noc, zza plecow', 180),):
            for path, nm in ((a.old, 'v2'), (a.glb, 'v3')):
                s = camera_shot(path, None, 'noc', yaw, LAMP if path == a.glb else LAMP_V2).crop((610, 285, 710, 385)).resize((px, px), Image.LANCZOS)
                p = f'{a.out}.{len(tiles)}.png'
                s.save(p)
                tiles.append(p)
                labels.append(f'{nm}, {lab}')
        sheet(tiles, 2, a.title, a.out, labels)


if __name__ == '__main__':
    main()
