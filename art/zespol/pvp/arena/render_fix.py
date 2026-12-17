"""Review renders of the in-game arena (build.py --variant d --game), 2026-12-17 fixes.

The --game model keeps an 8-stud plaza and no terrace, so v04's terraced town does not fit under it: the town, its
terrain and street are hidden and a flat ground at the plaza's level (the game's arena plateau, y = 7 = the plaza top)
with a cobbled street out of the open gate stands in for them.

    python3 art/zespol/pvp/arena/render_fix.py [1234] [--samples 32]

1  the open main gate (Blender -X, map south) from the street, 37 studs out: threshold, plaza and street join,
   the balustraded ground arcade either side
2  the three shut gates (map north = Blender +X, west / east = Blender +-Y) from the same distance, side by side
3  the passage from the sand
4  the upper stained-glass windows (the fix_1 view)
"""
import math
import os
import random
import runpy
import sys

import bpy  # noqa: I001 (bpy first: it brings bmesh and mathutils)
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]
which = argv[0] if argv and argv[0].isdigit() else '1234'
samples = argv[argv.index('--samples') + 1] if '--samples' in argv else '32'
sys.argv = ['build.py', '--variant', 'd', '--game', '--no-render', '--samples', samples, '--res', '1280x800']
g = runpy.run_path(os.path.join(HERE, 'build.py'), run_name='arena_build')
kit = g['kit']
g['render'].__globals__['SHOTS'] = []
sc = bpy.context.scene
g['render'](sc)  # lights, sky, camera, scenery (no shots)
cam = sc.camera
arena = bpy.data.collections.get('arena')
keep = set(arena.objects) if arena else set()
for o in list(sc.objects):
    if o.type == 'MESH' and o not in keep and (o.name.startswith('town_') or o.name in ('terrain', 'street')):
        o.hide_render = True


def add(name, bmx, hexc, rough):
    me = bpy.data.meshes.new(name)
    bmx.to_mesh(me)
    bmx.free()
    me.materials.append(kit.haze_material(name, hexc, rough, dist=900.0, haze='#3A4A6A'))
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)


# ground at the plaza's level (top 0), under everything outside the plaza
gb = bmesh.new()
bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=400.0)
for v in gb.verts:
    v.co.z = -0.03
add('ground', gb, '#3F5636', 1.0)
# a cobbled street from the threshold (Blender x = -70) out to the south
sb = bmesh.new()
r = random.Random(3)
x = -70.0
while x > -260.0:
    for j in range(-6, 7):
        y = j * 1.4 + (0.7 if int(-x / 1.2) % 2 else 0.0) + r.uniform(-0.1, 0.1)
        res = bmesh.ops.create_cube(sb, size=1.0)
        for v in res['verts']:
            v.co = Vector((v.co.x * 1.05 + x, v.co.y * 1.25 + y, v.co.z * 0.1 - 0.03))
    x -= 1.2
add('street_fix', sb, '#5A5853', 0.9)

OUT = HERE


def shoot(path, loc, tgt, lens, res=(1280, 800)):
    sc.render.resolution_x, sc.render.resolution_y = res
    cam.location = Vector(loc)
    cam.data.lens = lens
    kit.look_at(cam, tgt)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RENDER', path, flush=True)


def turned(k, p):
    """fix_2's camera (built for the gate on side 4) turned onto gate side k."""
    a = math.radians(45 * k - 180)
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])


GATE_CAM = ((-97.0, -14.0, 5.0), (-60.0, 0.0, 8.5))
for k in which:
    if k == '1':
        shoot(os.path.join(OUT, 'fix2_1.png'), GATE_CAM[0], GATE_CAM[1], 24)
    elif k == '2':
        parts = []
        for side in (0, 2, 6):  # map north, map west, map east
            p = os.path.join('/tmp', 'arena_gate_%d.png' % side)
            loc, tgt = turned(side, GATE_CAM[0]), turned(side, GATE_CAM[1])
            shoot(p, loc, tgt, 20, res=(640, 800))
            parts.append(p)
        imgs = [bpy.data.images.load(p) for p in parts]
        W, H = 1920, 800
        out = bpy.data.images.new('tri', W, H)
        px = [0.0] * (W * H * 4)
        for i, im in enumerate(imgs):
            src = list(im.pixels)
            for row in range(H):
                a = (row * W + i * 640) * 4
                b = row * 640 * 4
                px[a:a + 640 * 4] = src[b:b + 640 * 4]
        for i in (1, 2):  # thin dark seams between the panes
            for row in range(H):
                for dx in (-1, 0):
                    a = (row * W + i * 640 + dx) * 4
                    px[a:a + 4] = [0.05, 0.05, 0.07, 1.0]
        out.pixels = px
        out.filepath_raw = os.path.join(OUT, 'fix2_2.png')
        out.file_format = 'PNG'
        out.save()
        print('RENDER fix2_2', flush=True)
    elif k == '3':
        shoot(os.path.join(OUT, 'fix2_3.png'), (-24.0, 9.0, 4.2), (-58.0, 0.0, 6.0), 24)
    elif k == '4':
        shoot(os.path.join(OUT, 'fix2_4.png'), (-58.0, -86.0, 19.0), (-40.0, -45.0, 20.5), 30)
