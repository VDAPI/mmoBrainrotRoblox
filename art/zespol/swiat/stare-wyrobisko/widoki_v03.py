"""Pictures of v03 in the world's scale on the game's ground (the red figure: a player, 5 studs):

    lune run tools/world_audit.luau meadows only=old_quarry dump=<folder>
    /tmp/bpyenv/bin/python widoki_v03.py <folder> <out folder> [names...] [--w 1280] [--samples 24] [--dbg x,y,z,tx,ty,tz,lens]
"""
import json
import math
import os
import re
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', '..', 'tools', 'swiat'))
import podglad_gracza as pg  # noqa: E402


def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


# name: (eye, looked at, angle of view, player or None)
VIEWS = {
    '1_wejscie': ((-1.5, -85.0, 15.5), (1.0, 10.0, 9.5), 66, (2.5, -50.0, 0.0)),
    '2_plac': ((-1.0, -28.0, 11.0), (2.0, 30.0, 13.0), 80, (1.0, -8.0, 0.0)),
    '3_elita': ((-9.0, -44.0, 10.5), (-60.0, -50.5, 5.5), 74, (-31.0, -46.0, 0.0)),
    '4_z_gory': ((-34.0, -122.0, 118.0), (-4.0, -8.0, 0.0), 58, (0.0, -14.0, 0.0)),
}


def main():
    folder, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    d = json.load(open(os.path.join(folder, 'old_quarry.json')))
    sc, cam = pg.scene()
    w = int(opt('--w', '1280'))
    sc.render.resolution_x, sc.render.resolution_y = w, int(w * 0.625)
    sc.cycles.samples = int(opt('--samples', '24'))
    sc.render.threads = 2
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'v03.glb'))
    for o in list(sc.objects):
        if '__ref' in o.name:
            bpy.data.objects.remove(o)
    pg.dressing(sc, d.get('dressing') or [])
    g = pg.Ground(d)
    g.mesh(pg.GROUND['meadows'])
    for m in bpy.data.materials:
        if m.name.split('.')[0] in ('woda', 'woda3', 'piana', 'kaluza') and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    n.inputs['Alpha'].default_value = 0.8 if 'piana' not in m.name else 0.92
    # the lamps the game lights (the model's data)
    geo = open(os.path.join(HERE, '..', '..', '..', '..', 'src/shared/Data/WorldModels/Models/world_old_quarry_01.luau')).read()
    for x, y, z, r in re.findall(r'p = \{ ([-\d.]+), ([-\d.]+), ([-\d.]+) \}, range = ([\d.]+)', geo):
        lamp = bpy.data.lights.new('lamp', 'POINT')
        lamp.energy, lamp.color, lamp.shadow_soft_size = 14.0 * float(r), (1.0, 0.62, 0.3), 0.5
        o = bpy.data.objects.new('lamp', lamp)
        o.location = (float(x), float(y), float(z))
        sc.collection.objects.link(o)
    views = dict(VIEWS)
    names = [a for a in sys.argv[3:] if a in views] or list(views)
    if '--dbg' in sys.argv:
        v = [float(c) for c in opt('--dbg', '').split(',')]
        views, names = {'dbg': (v[:3], v[3:6], v[6], None)}, ['dbg']
    for name in names:
        eye, to, angle, p = views[name]
        for o in [o for o in sc.objects if o.name.startswith('player')]:
            bpy.data.objects.remove(o)
        if p:
            pg.player(*p)
        cam.data.angle = math.radians(angle)
        pg.aim(cam, eye, to)
        sc.render.filepath = os.path.join(out, 'v03_%s.png' % name)
        bpy.ops.render.render(write_still=True)


main()
