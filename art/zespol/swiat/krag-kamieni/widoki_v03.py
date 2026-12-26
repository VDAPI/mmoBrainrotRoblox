"""Pictures of v03 in the world's scale on the game's ground (the red figure: a player, 5 studs):

    lune run tools/world_audit.luau meadows only=whisper_circle dump=<folder>
    /tmp/bpyenv/bin/python widoki_v03.py <folder> <out folder> [names...] [--w 1280] [--samples 20]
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
    '1_wejscie': ((2.0, -186.0, 17.0), (-3.0, -40.0, 38.0), 66, (0.5, -160.0)),
    '2_plac': ((1.0, -45.0, 27.0), (0.0, 30.0, 33.0), 80, (4.0, -23.0)),
    '3_legowisko': ((6.0, -14.0, 24.0), (-44.0, 8.0, 24.0), 74, (-10.0, -8.0)),
    '4_z_gory': ((62.0, -150.0, 118.0), (-2.0, -14.0, 16.0), 56, (0.0, -20.0)),
    '5_schody': ((-6.0, -98.0, 24.0), (0.0, -20.0, 38.0), 72, (-6.0, -76.0)),
    '6_kamien': ((4.0, -4.0, 20.0), (0.0, 36.0, 26.0), 70, (4.0, 8.0)),
    '7_ryslica': ((4.0, -164.0, 11.0), (-15.0, -147.0, 11.0), 60, (-4.0, -151.0)),
    '8_zbocze': ((120.0, 30.0, 30.0), (20.0, 10.0, 26.0), 66, (84.0, 20.0)),
    '9_z_daleka': ((-250.0, -300.0, 30.0), (0.0, 0.0, 40.0), 40, (-230.0, -280.0)),
    '10_z_kregu': ((-6.0, 14.0, 26.0), (20.0, -40.0, 27.0), 80, (2.0, -4.0)),
}


def main():
    folder, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    d = json.load(open(os.path.join(folder, 'whisper_circle.json')))
    s = d['scale']
    sc, cam = pg.scene()
    w = int(opt('--w', '1280'))
    sc.render.resolution_x, sc.render.resolution_y = w, int(w * 0.625)
    sc.cycles.samples = int(opt('--samples', '20'))
    sc.render.threads = 2
    old = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'v03.glb'))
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
        sc.render.filepath = os.path.join(out, 'v03_%s.png' % name)
        bpy.ops.render.render(write_still=True)


main()
