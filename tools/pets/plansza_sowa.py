"""Review boards of the night owl (postac.pet_nocna_sowa): the exported GLB, flying by the game's own motion
(qa_motion.luau) or perched with its wings folded (`perch`: the game has no sit for an owl, it always flies).

  python plansza_sowa.py --glb GLB --frames DIR --mode widoki|zblizenie|kamera|przed_po|ikona --title T --out PNG
    [--outfit GLB] [--old GLB] [--px 330] [--samples 12]

DIR holds pet_nightowl_{fly,flyfast}.json (lune run tools/pets/qa_motion.luau pet_nightowl fly 1,1.1,...)."""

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
import spec_nightowl as sn  # noqa: E402
from qa_render import to_blender, turn_to_blender  # noqa: E402

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
unit = sn.unit


def load(path, k=sn.SPEC.GAME):
    """A GLB at the size it has in the game (k = Data/PetRigs `scale`): (its objects, its armature)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == 'MESH' and ('__' in o.name or o.name.startswith('Icosphere')):
            o.hide_render = True
    for o in [o for o in new if o.parent is None]:
        o.matrix_world = Matrix.Scale(k, 4) @ o.matrix_world
    bpy.context.view_layer.update()
    return new, next((o for o in new if o.type == 'ARMATURE'), None)


def pose(arm, frame):
    """The armature by a frame of qa_motion.luau (every bone's world turn and joint)."""
    fb = frame['bones']
    off = arm.data.bones['PetRoot'].head_local - to_blender(fb['PetRoot']['p'])
    for b in arm.data.bones:
        e = fb.get(b.name)
        if e:
            m = (turn_to_blender(e['w']) @ b.matrix_local.to_3x3()).to_4x4()
            m.translation = to_blender(e['p']) + off
            arm.pose.bones[b.name].matrix = m
            bpy.context.view_layer.update()


def perch(arm, spec=sn.SPEC, look=0.0, open_=0.0):
    """Perched, the wings folded along the body: each wing turned from its modelled frame onto the body's side, the
    hand folded under the secondaries. `open_` lifts them a little."""
    turns, moves = {}, {}
    for s, t in ((-1, 'L'), (1, 'R')):
        e, c, n = spec.wing_frame(s)
        sg = 1.0 if np.cross(e, c) @ n > 0 else -1.0
        e1 = unit((s * (0.03 + open_), 0.33, -1))
        n1 = sn.V((s * 0.93, -0.36, 0.06 + open_ * 0.6))
        n1 = unit(n1 - e1 * (n1 @ e1))
        c1 = sg * np.cross(n1, e1)
        turns['Wing1' + t] = np.stack([e1, c1, n1], 1) @ np.stack([e, c, n], 1).T
        moves['Wing1' + t] = (s * 0.09, -0.03, 0.0)
        axis = np.cross(e, c)
        turns['Wing2' + t] = np.array([sn.turn(v, unit(axis), 47 - 10 * open_) for v in np.eye(3)]).T
        moves['Wing2' + t] = tuple(-n * 0.02)
    turns['Head'] = np.array(sn.sdf.euler(rz=look))
    world, at = {}, {}
    for b in arm.data.bones:
        r = Matrix(turns[b.name].tolist()) if b.name in turns else Matrix.Identity(3)
        p = b.parent
        pr = world[p.name] if p else Matrix.Identity(3)
        world[b.name] = pr @ r
        at[b.name] = (at[p.name] + pr @ (b.head_local - p.head_local) if p else b.head_local.copy()) \
            + pr @ Vector(moves.get(b.name, (0, 0, 0))) * spec.SCALE
        m = (world[b.name] @ b.matrix_local.to_3x3()).to_4x4()
        m.translation = at[b.name]
        arm.pose.bones[b.name].matrix = m
        bpy.context.view_layer.update()


def stand_outfit(objs):
    """An outfit's GLB faces -Y with its origin in the hips and has no head: turned, on its feet, with a plain head."""
    low = min((o.matrix_world @ Vector(c)).z for o in objs if o.type == 'MESH' and not o.hide_render for c in o.bound_box)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2.72))
    head = bpy.context.object
    head.scale = (1.16, 1.12, 1.2)
    m = head.modifiers.new('round', 'BEVEL')
    m.width, m.segments = 0.3, 5
    pk.clay(head, '#D9B08C')
    for o in [o for o in objs if o.parent is None] + [head]:
        o.matrix_world = Matrix.Translation((0, 0, -low)) @ Matrix.Rotation(math.pi, 4, 'Z') @ o.matrix_world


def scene(samples, sky='szare'):
    """`szare` a neutral studio, `noc` the game's navy evening (docs/wyglad/STYL.md), `dzien` grass by day."""
    sc = pk.reset()
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 3, 1, 2
    sc.cycles.caustics_reflective = False
    bg, floor, sun = {'szare': ('#A7AEB8', '#7F8894', 2.6), 'noc': ('#4A5A86', '#3A4356', 1.5),
                      'dzien': ('#9FB4CC', '#5E7A45', 3.0)}[sky]
    pk.preview_scene(bg=bg, sun=sun)
    if sky == 'noc':
        bpy.data.objects['key'].data.color = (0.65, 0.76, 1.0)
    f = bpy.data.objects['__floor']
    f.is_shadow_catcher = False
    f.scale = (6, 6, 1)
    pk.clay(f, floor)
    f.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
    return sc


def shoot(path, loc, target, w, h, fov=24.0):
    sc = bpy.context.scene
    cam = sc.camera
    cam.location = Vector(loc)
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.angle = math.radians(fov)
    pk._look_at(cam, target)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def around(c, dist, yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return (c[0] + math.sin(y) * math.cos(p) * dist, c[1] + math.cos(y) * math.cos(p) * dist, c[2] + math.sin(p) * dist)


def points():
    pet = max((o for o in bpy.data.objects if o.type == 'MESH' and '__' not in o.name), key=lambda o: len(o.data.vertices))
    ev = pet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mw = ev.matrix_world
    return np.array([tuple(mw @ v.co) for v in ev.data.vertices])


def fit(co, yaw, pitch, fill, fov=24.0):
    """The camera (place, target) whose square frame holds every point of `co`, centred, over `fill` of it."""
    c = (co.min(axis=0) + co.max(axis=0)) / 2
    dist = 12.0
    for _ in range(12):
        at = np.array(around(c, dist, yaw, pitch))
        f = (c - at) / np.linalg.norm(c - at)
        r = unit(np.cross(f, (0, 0, 1)))
        u = np.cross(r, f)
        q = co - at
        d = q @ f
        x, y = (q @ r) / d, (q @ u) / d
        c = c + (r * (x.max() + x.min()) + u * (y.max() + y.min())) / 2 * dist
        dist *= max(np.ptp(x), np.ptp(y)) / 2 / (math.tan(math.radians(fov / 2)) * fill)
    return around(c, dist, yaw, pitch), tuple(c)


def sheet(tiles, cols, title, out, labels):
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
    a = ap.parse_args()
    tiles, labels = [], []

    def tile(label, *args, **kw):
        p = f'{a.out}.{len(tiles)}.png'
        shoot(p, *args, **kw)
        tiles.append(p)
        labels.append(label)

    def frames(name):
        return json.load(open(f'{a.frames}/pet_nightowl_{name}.json'))['frames']

    px = a.px
    if a.mode == 'widoki':
        scene(a.samples)
        _, arm = load(a.glb)
        c = (0, 0, 0.93)
        perch(arm)
        for lab, yaw in (('przod', 0), ('przod 3/4', 35), ('bok', 90), ('tyl 3/4', 150), ('tyl', 180)):
            tile(f'siad: {lab}', around(c, 5.6, yaw, 10), c, px, px)
        hover, fast = frames('fly'), frames('flyfast')
        c = (0, 0, 1.0)
        for lab, yaw, pitch, fr in (('lot w miejscu, przod', 0, 5, hover[0]), ('lot w miejscu, tyl', 180, 30, hover[1]),
                                    ('szybki lot, bok', 80, 8, fast[0]), ('szybki lot, przod 3/4', 35, -8, fast[1]),
                                    ('szybki lot, tyl z gory', 180, 35, fast[2])):
            pose(arm, fr)
            bpy.data.objects['__floor'].location.z = -0.7
            tile(lab, around(c, 8.6, yaw, pitch), c, px, px)
        sheet(tiles, 5, a.title, a.out, labels)
    elif a.mode == 'zblizenie':
        scene(a.samples)
        _, arm = load(a.glb)
        perch(arm)
        for lab, c, yaw, pitch, dist in (('glowa', (0, 0.1, 1.42), 25, 3, 2.3), ('ksiezyc na piersi', (0, 0.1, 0.98), 12, 4, 2.3),
                                         ('list przy nodze', (0.1, 0.05, 0.33), 60, 8, 1.9),
                                         ('grzbiet', (0, -0.1, 1.05), 155, 25, 3.0)):
            tile(lab, around(c, dist, yaw, pitch), c, px, px)
        pose(arm, frames('flyfast')[0])
        for lab, c, yaw, pitch, dist in (('skrzydlo z gory', (0.75, 0, 1.25), 185, 50, 4.2),
                                         ('skrzydlo od spodu', (0.6, 0, 1.1), 10, -35, 4.2)):
            bpy.data.objects['__floor'].hide_render = True
            tile(lab, around(c, dist, yaw, pitch), c, px, px)
        sheet(tiles, 3, a.title, a.out, labels)
    elif a.mode == 'kamera':
        # its place behind the owner's right shoulder is Controllers/PetController's (hovering 4.5 studs up)
        # the player's camera as on the outfits' boards: 35 studs, 35 degrees down, 70 degrees of view, 1280 x 720
        from PIL import Image, ImageDraw, ImageFont
        crops = []
        fr = frames('fly')
        for sky, yaw in (('noc', 180), ('dzien', 180), ('noc', 0), ('dzien', 0)):
            scene(a.samples, sky)
            new, _ = load(a.outfit, 1)
            stand_outfit(new)
            objs, arm = load(a.glb)
            pose(arm, fr[1])
            for o in [o for o in objs if o.parent is None]:
                o.matrix_world = Matrix.Translation((3.1, -2.4, 4.5)) @ o.matrix_world
            c = (0, 0, 2.4)
            p = f'{a.out}.{len(crops)}.png'
            shoot(p, around(c, 35, yaw, 35), c, 1280, 720, fov=70)
            crops.append(Image.open(p).convert('RGB'))
            os.remove(p)
        im = Image.new('RGB', (1280, 34 + 720), '#1E222B')
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(FONT, 14)
        d.text((10, 8), a.title, font=f, fill='#E8E4D8')
        for k, (cr_, lab) in enumerate(zip(crops, ('noc, zza plecow', 'dzien, zza plecow', 'noc, z przodu', 'dzien, z przodu'))):
            x, y = (k % 2) * 640, 34 + (k // 2) * 360
            im.paste(cr_.crop((560, 290, 720, 380) if k < 2 else (560, 285, 720, 375)).resize((640, 360), Image.LANCZOS), (x, y))
            im.paste(cr_.resize((192, 108), Image.LANCZOS), (x + 440, y + 8))
            d.rectangle((x + 439, y + 7, x + 632, y + 116), outline='#E8E4D8')
            d.text((x + 8, y + 6), lab + ' (wycinek x4, w rogu caly ekran)', font=f, fill='#FFFFFF')
        im.save(a.out)
        print('saved', a.out)
    elif a.mode == 'ikona':  # a transparent 512 px portrait
        sc = scene(max(a.samples, 32))
        _, arm = load(a.glb)
        perch(arm, look=6, open_=0.05)
        bpy.data.objects['__floor'].hide_render = True
        sc.render.film_transparent = True
        shoot(a.out, *fit(points(), 14, 7, 0.94), 512, 512)
    elif a.mode == 'przed_po':
        scene(a.samples)
        for path, x in ((a.old, -2.1), (a.glb, 1.9)):
            objs, arm = load(path)
            for o in [o for o in objs if o.parent is None]:
                o.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(-15), 4, 'Z') \
                    @ o.matrix_world
        c = (0, 0, 1.0)
        tile('nowa Nocna Sowa | dzis w grze (zwykla Sowa)', around(c, 11, 0, 8), c, px * 3, int(px * 1.2))
        tile('z tylu z gory: dzis w grze | nowa', around(c, 11, 180, 35), c, px * 3, int(px * 1.2))
        sheet(tiles, 1, a.title, a.out, labels)


if __name__ == '__main__':
    main()
