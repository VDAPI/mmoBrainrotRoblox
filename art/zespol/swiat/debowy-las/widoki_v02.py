"""Pictures of v02 in the world's scale on the game's ground (the red figure: a player, 5 studs):

    lune run tools/world_audit.luau meadows only=old_oakwood dump=<folder>
    /tmp/bpyenv/bin/python widoki_v02.py <folder> <out folder> [names...] [--w 1280] [--samples 20]
"""
import json
import math
import os
import re
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..', '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'swiat'))
import podglad_gracza as pg  # noqa: E402


def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


# name: (eye, looked at, angle of view, the player's place), world studs
VIEWS = {
    '1_wejscie': ((-3.0, -112.0, 13.0), (3.0, 0.0, 24.0), 68, (3.0, -82.0)),
    '2_plac': ((-12.0, -84.0, 13.0), (6.0, 10.0, 17.0), 76, (-2.0, -54.0)),
    '3_elita': ((-24.0, -38.0, 11.0), (26.0, 4.0, 9.0), 74, (-3.0, -15.0)),
    '4_z_gory': ((-20.0, -140.0, 120.0), (2.0, -8.0, 6.0), 58, (0.0, -40.0)),
    '5_barlog': ((0.0, -28.0, 9.0), (-42.0, -10.0, 9.0), 66, (-22.0, -17.0)),
    '6_wodospad': ((34.0, -40.0, 10.0), (52.0, 34.0, 10.0), 66, (22.0, -14.0)),
    '7_drwal': ((-4.0, -78.0, 9.0), (30.0, -70.0, 4.0), 60, (12.0, -67.0)),
    '8_dab': ((6.0, -26.0, 8.0), (-3.0, 20.0, 14.0), 76, (-3.0, -4.0)),
}


def main():
    folder, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    d = json.load(open(os.path.join(folder, 'old_oakwood.json')))
    s = d['scale']
    sc, cam = pg.scene()
    w = int(opt('--w', '1280'))
    sc.render.resolution_x, sc.render.resolution_y = w, int(w * 0.625)
    sc.cycles.samples = int(opt('--samples', '20'))
    sc.render.threads = 2
    old = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'v02.glb'))
    root = bpy.data.objects.new('root', None)
    sc.collection.objects.link(root)
    for o in [o for o in sc.objects if o not in old and o is not root]:
        if '__ref' in o.name:
            bpy.data.objects.remove(o)
        elif o.parent is None:
            o.parent = root
    root.scale = (s, s, s)
    pg.dressing(sc, d.get('dressing') or [])
    g = pg.Ground(d)
    g.mesh(pg.GROUND['meadows'])
    g.water(d.get('water') or [])
    pg.see_through(sc, d['model'])
    # the lamps the game lights (the model's data)
    geo = open(os.path.join(ROOT, 'src/shared/Data/WorldModels/Models', d['model'] + '.luau')).read()
    for x, y, z, r in re.findall(r'p = \{ ([-\d.]+), ([-\d.]+), ([-\d.]+) \}, range = ([\d.]+)', geo):
        lamp = bpy.data.lights.new('lamp', 'POINT')
        lamp.energy, lamp.color, lamp.shadow_soft_size = 40.0 * float(r), (1.0, 0.62, 0.3), 0.5
        o = bpy.data.objects.new('lamp', lamp)
        o.location = (float(x) * s, float(y) * s, float(z) * s + 1.5)
        sc.collection.objects.link(o)
    for name in [a for a in sys.argv[3:] if a in VIEWS] or list(VIEWS):
        eye, to, angle, p = VIEWS[name]
        for o in [o for o in sc.objects if o.name.startswith('player')]:
            bpy.data.objects.remove(o)
        pg.player(*p, g.floor(*p))
        cam.data.angle = math.radians(angle)
        pg.aim(cam, eye, to)
        sc.render.filepath = os.path.join(out, 'v02_%s.png' % name)
        bpy.ops.render.render(write_still=True)


main()
