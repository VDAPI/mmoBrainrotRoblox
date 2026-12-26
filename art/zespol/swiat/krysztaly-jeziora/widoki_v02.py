"""Pictures of v02 in the world's scale on the game's ground (the red figure: a player, 5 studs):

    lune run tools/world_audit.luau frostpeak only=crystal_heart dump=<folder>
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
    '1_wejscie': ((1.0, -112.0, 14.0), (0.0, 0.0, 28.0), 74, (0.0, -96.0)),
    '2_plac': ((4.0, -66.0, 12.0), (-2.0, 30.0, 27.0), 84, (0.0, -50.0)),
    '3_elita': ((-9.0, -16.0, 11.0), (3.0, 40.0, 23.0), 88, (-6.0, 0.0)),
    '4_z_gory': ((62.0, -150.0, 120.0), (0.0, -6.0, 10.0), 58, (0.0, -46.0)),
    '5_statek': ((6.0, -52.0, 13.0), (-54.0, -6.0, 16.0), 72, (-6.0, -44.0)),
    '6_kolos': ((-10.0, -58.0, 13.0), (54.0, -36.0, 13.0), 70, (4.0, -52.0)),
    '7_grota': ((0.0, 38.0, 9.0), (0.0, 80.0, 9.0), 86, (2.0, 50.0)),
    '8_punkt': ((62.0, -2.0, 25.0), (0.0, -8.0, 8.0), 84, (50.0, -14.0)),
    '9_z_daleka': ((-60.0, -330.0, 40.0), (0.0, 0.0, 40.0), 34, (-50.0, -300.0)),
    '10_z_pokladu': ((-68.0, 2.0, 24.0), (10.0, -10.0, 12.0), 84, (-57.0, -3.0)),
}


def main():
    folder, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    d = json.load(open(os.path.join(folder, 'crystal_heart.json')))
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
    if '--cull' in sys.argv:        # (back faces unseen, as in Roblox)
        for m in {m for o in sc.objects if o.type == 'MESH' for m in o.data.materials}:
            t = m.node_tree
            b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
            q, v = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeMath')
            v.operation = 'SUBTRACT'
            v.inputs[0].default_value = 1
            t.links.new(q.outputs['Backfacing'], v.inputs[1])
            t.links.new(v.outputs[0], b.inputs['Alpha'])
    root.scale = (s, s, s)
    pg.dressing(sc, d.get('dressing') or [])
    g = pg.Ground(d)
    g.mesh(pg.GROUND['frostpeak'])
    g.water(d.get('water') or [])
    pg.see_through(sc, d['model'])
    # the lamps the game lights (the model's data)
    geo = open(os.path.join(ROOT, 'src/shared/Data/WorldModels/Models', d['model'] + '.luau')).read()
    for x, y, z, r, b, c in re.findall(r'p = \{ ([-\d.]+), ([-\d.]+), ([-\d.]+) \}, range = ([\d.]+), brightness = ([\d.]+), color = "(#\w+)"', geo):
        lamp = bpy.data.lights.new('lamp', 'POINT')
        lamp.energy, lamp.color, lamp.shadow_soft_size = 36.0 * float(r) * float(b), pg.srgb(c)[:3], 0.5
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
