"""Player's-eye previews of the outposts' whole set (gate, wagon, stable, board, fire, signpost) as the game places it
(2026-12-26; podglad_gracza.py shows one model a sheet, the set's pieces stand each on their own ground):

    python (with bpy) tools/swiat/podglad_posterunku.py <ground folder> <out folder> [meadows duskwood ashen frostpeak coast]
        [--glb <file>] [--shots 123456] [--samples 14]

<ground folder>: `lune run tools/world_audit.luau <map> only=outpost terrain=<folder>` (the gate's dump may be widened:
dumpBox). The pieces' places and turns are read from Data/WorldModels (OUTPOST_PIECES), their frames from the dumps."""
import json
import math
import os
import re
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import podglad_gracza as pg  # noqa: E402

ROAD = {'meadows': '#8a7a5c', 'duskwood': '#5a4c3a', 'ashen': '#6a5a4c', 'frostpeak': '#b7c2d0', 'coast': '#857a62'}


def opt(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def pieces():
    text = open(os.path.join(HERE, '..', '..', 'src/shared/Data/WorldModels/init.luau')).read()
    block = text.split('local OUTPOST_PIECES', 1)[1].split('\n}', 1)[0]
    out = {'brama': (0.0, 0.0, 0.0)}
    for name, x, y, yaw in re.findall(r'piece = "(\w+)", at = \{ ([-\d.]+), ([-\d.]+) \}, yaw = ([-\d.]+)', block):
        out[name] = (float(x), float(y), float(yaw))
    return out


def shots():
    """(label, player x, y, looks at x, y, camera back, up): the gate's frame, the region's side at -y"""
    return [('1 z przeleczy', 2, 78, 0, 0, 15, 8), ('2 z krainy', -2, -88, 0, 0, 15, 8),
            ('3 woz i stajnia', 0, -46, -30, -22, 15, 8), ('4 ogien i tablica', -4, -34, 26, -16, 15, 8),
            ('5 pod brama', 4, -34, -8, 4, 13, 5), ('stajnia', -10, -12, -30, -14, 6, 4),
            ('obozowisko', 17, -33, 28, -22, 8, 4), ('brama od przeleczy', 9, 28, -8, 0, 10, 4)]


def main():
    folder, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    lands = [a for a in sys.argv[3:] if a in pg.GROUND] or list(pg.GROUND)
    glb = opt('--glb', os.path.join(pg.ART, 'world_outpost_set_01.glb'))
    want = opt('--shots', '123456')   # (7, 8, 9: from near)
    from PIL import Image, ImageDraw
    for land in lands:
        sc, cam = pg.scene()
        sc.cycles.samples = int(opt('--samples', '14'))
        sc.render.threads = 2
        bpy.ops.import_scene.gltf(filepath=glb)
        bpy.context.view_layer.update()
        d0 = json.load(open(os.path.join(folder, 'outpost_%s_brama.json' % land)))
        for name, (x, y, yaw) in pieces().items():
            d = json.load(open(os.path.join(folder, 'outpost_%s_%s.json' % (land, name))))
            m = (Matrix.Translation((x, y, d['base'] - d0['base'])) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
                 @ Matrix.Rotation(-math.radians(d['yaw']), 4, 'Z') @ Matrix.Translation(-Vector(d['origin'])))
            for o in list(sc.objects):
                if o.type == 'MESH' and o.name.startswith('posterunek_%s_' % name):
                    o.matrix_world = m @ o.matrix_world
        for o in list(sc.objects):
            if '__ref' in o.name:
                bpy.data.objects.remove(o)
        d0.setdefault('walked', [[[] for _ in r] for r in d0['rows']])
        g = pg.Ground(d0)
        g.mesh(pg.GROUND[land])
        gr = bpy.data.objects['ground'].data
        gr.materials.append(pg.material('road', ROAD[land]))
        for p in gr.polygons:
            if abs(p.center.x) < 9 + 1.2 * math.sin(p.center.y * 0.4):
                p.material_index = 1
        g.water(d0.get('water') or [])
        pics = []
        bpy.context.view_layer.update()
        for i, (label, px, py, tx, ty, back, up) in zip('1234578 9'.replace(' ', ''), shots()):
            if i not in want:
                continue
            for o in [o for o in sc.objects if o.name.startswith('player')]:
                bpy.data.objects.remove(o)
            v = Vector((tx - px, ty - py)).normalized()
            z = g.at(px, py)
            pg.player(px, py, z)
            pg.aim(cam, (px - v.x * back, py - v.y * back, z + 5 + up), (px + v.x * 40, py + v.y * 40, z + (11 if i == '1' else 7)))
            pics.append((label, pg.render(sc, out, land, i)))
        if '6' in want:
            for o in [o for o in sc.objects if o.name.startswith('player')]:
                bpy.data.objects.remove(o)
            pg.player(0, -40, g.at(0, -40))
            cam.data.angle = math.radians(50)
            pg.aim(cam, (38, -100, 66), (0, -14, 4))
            pics.append(('6 z gory', pg.render(sc, out, land, 6)))
        W, H = pg.W, pg.H
        im = Image.new('RGB', (W * 2, H * ((len(pics) + 1) // 2)), '#101420')
        draw = ImageDraw.Draw(im)
        for i, (label, path) in enumerate(pics):
            x, y = (i % 2) * W, (i // 2) * H
            im.paste(Image.open(path).convert('RGB'), (x, y))
            draw.rectangle((x, y, x + 150, y + 14), fill='#101420')
            draw.text((x + 5, y + 2), '%s %s' % (land, label), fill='white')
            os.remove(path)
        im.save(os.path.join(out, 'posterunek_%s.jpg' % land), quality=88)
        print('ok', land, flush=True)


main()
