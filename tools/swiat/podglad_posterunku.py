"""Player's-eye previews of the outposts' whole set (gate, wagon, stable, board, fire, signpost) as the game places it
(2026-12-26; podglad_gracza.py shows one model a sheet, the set's pieces stand each on their own ground):

    python (with bpy) tools/swiat/podglad_posterunku.py <ground folder> <out folder> [meadows duskwood ashen frostpeak coast]
        [--glb <file>] [--shots 123456] [--samples 14] [--bez-krain]
    ... --postoje    a sheet of the stops where of the set only the wagon stands (outpost_<id>_woz)

<ground folder>: `lune run tools/world_audit.luau <map> only=outpost terrain=<folder>` (the gate's dump may be widened:
dumpBox). The pieces' places and turns are read from Data/WorldModels (OUTPOST_PIECES), their frames from the dumps, the
lands' colours and own pieces (`looks`, world_outpost_lands_01) as the game puts them on."""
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


def looks():
    """{map: (look, {end of a mesh's name: colour})} from Data/WorldModels"""
    text = open(os.path.join(HERE, '..', '..', 'src/shared/Data/WorldModels/init.luau')).read()
    block = text.split('local LOOKS', 1)[1].split('\n}', 1)[0]
    of = dict(re.findall(r'(\w+) = "(\w+)"', text.split('local LOOK_OF', 1)[1].split('\n', 1)[0]))
    colours = {k: dict(re.findall(r'(\w+) = "(#\w+)"', b)) for k, b in re.findall(r'\n\t(\w+) = \{(.*?)\n\t\}', block, re.S)}
    return {land: (k, colours[k]) for land, k in of.items()}


def dress(sc, land, glb):
    """the set in its land's colours, the land's own pieces with it"""
    bpy.ops.import_scene.gltf(filepath=glb)
    look, colours = looks().get(land, (None, {}))
    if look and '--bez-krain' not in sys.argv:
        for m in bpy.data.materials:
            c = colours.get(m.name.split('.')[0]) if m.use_nodes else None
            b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if c else None
            if b:
                b.inputs['Base Color'].default_value = pg.srgb(c)
        bpy.ops.import_scene.gltf(filepath=os.path.join(pg.ART, 'world_outpost_lands_01.glb'))
        for o in list(sc.objects):
            if o.type == 'MESH' and o.name.startswith('kraina_'):
                if o.name.startswith('kraina_%s_' % look):
                    o.name = 'posterunek_' + o.name.split('_', 2)[2]      # (goes where its piece goes)
                else:
                    bpy.data.objects.remove(o)
    bpy.context.view_layer.update()


def stops(folder, out, glb):
    """each wagon-only stop from both sides of the wagon and along it"""
    from PIL import Image, ImageDraw
    want = opt('--only', '').split(',') if opt('--only') else ['haven', 'mill', 'canyon', 'lumber', 'ember', 'hunters']
    land_of = {'haven': 'meadows', 'mill': 'meadows', 'canyon': 'meadows', 'lumber': 'duskwood', 'ember': 'ashen', 'hunters': 'frostpeak'}
    pics = []
    for stop in want:
        land = land_of.get(stop, stop)
        sc, cam = pg.scene()
        sc.cycles.samples = int(opt('--samples', '14'))
        sc.render.threads = 2
        dress(sc, land, glb)
        d = json.load(open(os.path.join(folder, 'outpost_%s_woz.json' % stop)))
        m = Matrix.Rotation(-math.radians(d['yaw']), 4, 'Z') @ Matrix.Translation(-Vector(d['origin']))
        for o in list(sc.objects):
            if o.type == 'MESH' and o.name.startswith('posterunek_woz_'):
                o.matrix_world = m @ o.matrix_world
            elif o.type == 'MESH':
                bpy.data.objects.remove(o)
        d.setdefault('walked', [[[] for _ in r] for r in d['rows']])
        g = pg.Ground(d)
        g.mesh(pg.GROUND[land])
        bpy.context.view_layer.update()
        for k, (ex, ey) in enumerate(((15, -22), (-15, 9))):
            pg.aim(cam, (ex, ey, max(g.at(ex, ey), 0) + 5.5), (0, -5, 2.6))
            pics.append(('%s %d' % (stop, k + 1), pg.render(sc, out, 'postoj_' + stop, k)))
    W, H = pg.W, pg.H
    im = Image.new('RGB', (W * 2, H * ((len(pics) + 1) // 2)), '#101420')
    draw = ImageDraw.Draw(im)
    for i, (label, path) in enumerate(pics):
        x, y = (i % 2) * W, (i // 2) * H
        im.paste(Image.open(path).convert('RGB'), (x, y))
        draw.text((x + 5, y + 2), label, fill='black')
        os.remove(path)
    im.save(os.path.join(out, 'posterunek_postoje.jpg'), quality=88)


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
    if '--postoje' in sys.argv:
        return stops(folder, out, glb)
    for land in lands:
        sc, cam = pg.scene()
        sc.cycles.samples = int(opt('--samples', '14'))
        sc.render.threads = 2
        dress(sc, land, glb)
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
