"""Whole Blender buildings of the city (2026-12-16): the Forge under the Mountain (city_greatforge_01, art
miasto.wielka-kuznia v4), the Courtyard of the Iron Oath (city_barracks_01, art miasto.koszary v4) and the
Champions' Square (city_champions_01 + one bronze statue per class city_champion_<class>; since miasto R07 the square
is art miasto.sala-chwaly vA3, read like the generic buildings below, the statues still pvp.plac's).

For each model this script
  * reruns the art's build.py (its layout constants and ground functions) and reads its accepted v04.glb,
  * writes src/shared/Data/Town/Models/<name>.luau: the model's box (Blender units, marker excluded), the colour of
    every mesh, the ground under and around it as a height grid (the city terrain takes it, Logic/TownModels), the
    invisible collision pieces (boxes, ramps, cylinders), lights, NPC spots, sign and arrival points,
  * exports <glb_out>/<name>.glb for Import 3D: the same meshes plus the empty-looking 1-stud marker cube
    `<name>__ref` (tools/studio/sort_imports.luau moves the import to Assets.Kit.city by it). The forge's meshes are
    split in two: the faces outside the hall go to `kuznia_dach_<part>__<Material>`, which the client hides while
    the player is inside the hall (TownInteriorController), so the top-down camera sees into it.

2026-12-24 (critic's review, rework R25): `city_monument_01=art/zespol/miasto/pomnik` (v6.glb),
`city_pathsquare_01=art/zespol/miasto/plac-sciezek` (v04.glb), `city_archery_01=art/zespol/miasto/strzelnica` (v06.glb),
`--barracks art/zespol/miasto/koszary` (v06.glb); out dir art/zespol/miasto/do_importu.

Coordinates in the data are Blender's (x right, y back, z up; the front of both buildings faces -Y). The game turns
them into the map with the placement in Data/Town/models.luau (Logic/ModelFrame).

    python3 tools/kit/town_models.py --forge <dir of wielka-kuznia> --barracks <dir of koszary> \
        [--square <dir of miasto/sala-chwaly> [--statues <dir of pvp/plac>]] [--data src/shared/Data/Town/Models] \
        [--glb <out dir>]

R07 (2026-12-17): `--square art/zespol/miasto/sala-chwaly` (vA3.glb + vA3.json: plinths, boards; without --statues
the statue rows stay as they are in the data file), generic `city_townhall_01=art/zespol/miasto/ratusz`,
`city_stable_01=art/zespol/miasto/stajnia`, `city_pawnshop_01=art/zespol/miasto/lombard` (the art is committed).
R08 (2026-12-17): `city_watermill_01=art/zespol/miasto/mlyn` (vA4.glb, the wheel turned by the client).
R09 (2026-12-17): `city_monument_01=art/zespol/miasto/pomnik` (vA2.glb, the Founder's Monument on the Rynek).

The art lives on the branches zespol/miasto/wielka-kuznia-v4 and zespol/miasto/koszary-v4 (art/zespol/miasto/...) and
plac-v2 (art/zespol/pvp/plac: build_d.py is the accepted v04 picture, build_game.py its game cut: no town, the
forecourt left to the city, lower facet counts, the big meshes decimated, scaled 0.65 to studs, the Hall of Fame
boards as free-standing steles, the plinths' plaques and statue spots in game/square.json).

Kit models (2026-12-16, miasto R03: street lamp, spruces, town wall): `name=<file.glb>` for a name of KIT exports
<glb_out>/<name>.glb with the marker and writes src/shared/Data/KitColors.luau (colour of every "<part>__<Material>"
mesh; Util/KitAssets paints the template by it). Models not passed keep their rows (R05: merged).

    python3 tools/kit/town_models.py --glb <out> city_streetlamp_01=<latarnia>/v01_a.glb common_spruce_01=... ...

R10 (2026-12-18): the houses and fillers, e.g. `city_townhouse_3f=art/zespol/miasto/kamienice/v3.glb`,
`city_fill_studnia=art/zespol/miasto/zapelniacze/v3.glb` (one GLB per root empty, out dir zespol/miasto/do_wgrania/miasto-R10).
R11 (2026-12-22): the quays, greens and wall stairs, e.g. `city_quay_pier_01=art/zespol/miasto/nabrzeze/v7_pomost.glb`
(one model per file; out dir zespol/miasto/do_wgrania/miasto-R11).
R12 (2026-12-22): `city_gate_03=art/zespol/miasto/brama-kupiecka/v3.glb` (kit), the generic
`city_guardhouse_01=art/zespol/miasto/wartownia` and `city_granary_01=art/zespol/miasto/spichlerz` (v3.glb each;
out dir art/zespol/miasto/do_importu).
R13 (2026-12-22): `city_tower_03=art/zespol/miasto/baszty/v3_a.glb`, `city_tower_04=.../baszty/v3_b.glb`,
`city_gate_04=art/zespol/miasto/furtka/v3.glb` and the seven `city_street_<kind>_01=art/zespol/miasto/meble-ulic/v3_<x>.glb`
(kit; out dir art/zespol/miasto/do_importu).
R14 (2026-12-22): the generic `city_scriptorium_01=art/zespol/miasto/skryptorium` (v3.glb),
`city_guildbanners_01=art/zespol/miasto/choragwie` (v2.glb), `city_oblivionshrine_01=art/zespol/miasto/kapliczka` (v3.glb)
and the kit `city_stallsign_<key>_01=art/zespol/miasto/szyldy/v3_<key>.glb` (out dir art/zespol/miasto/do_importu).
R15 (2026-12-22): the generic `city_wagonstation_01=art/zespol/miasto/stacja-wozow` (v3.glb; out dir
art/zespol/miasto/do_importu).
R16 (2026-12-22): the generic `city_trainingyard_01=art/zespol/miasto/plac-proby` (v5.glb; out dir
art/zespol/miasto/do_importu).
R17 (2026-12-23): the town wall `city_wall_03=art/zespol/miasto/mur/v2_a.glb`, `city_wall_04=.../mur/v2_b.glb` (kit; out
dir art/zespol/miasto/do_importu).
R18 (2026-12-23): the terraces' retaining walls `city_retain_<low|mid|high>_01/_02=art/zespol/miasto/mur-oporowy/v3_<...>.glb`
with their corner post (kit; out dir art/zespol/miasto/do_importu).
R19 (2026-12-23): the water gate `city_watergate_01=art/zespol/miasto/brama-wodna/v3.glb` and the descents
`city_stairs_healer_01`, `city_ramprail_01/_02`, `city_ramppost_01`, `city_ramppaving_01`, `city_rampsill_01` =
art/zespol/miasto/zejscia/v3_<...>.glb (kit; out dir art/zespol/miasto/do_importu).
R20 (2026-12-23): the graveyard `city_grave_<part>_<03|04|05>=art/zespol/miasto/cmentarz/v<3|4|5>_<...>.glb` (KIT below; kit;
out dir art/zespol/miasto/do_importu).
R21 A (2026-12-23): `city_tree_<kind>_01/_02`, `city_bush_01/_02` = art/zespol/miasto/drzewa-miejskie/v3_<...>.glb (kit).
R21 B (2026-12-23): the drawbridges `city_drawbridge_01/_02` = art/zespol/miasto/mosty-zwodzone/v3.glb, v3_furtka.glb (kit).
R21 C (2026-12-23): `city_fame_03`, `city_planter_a_03`, `city_planter_b_03` = art/zespol/miasto/rynek-dodatki/v3_<...>.glb (kit).
R22 A (2026-12-23): `city_cliff_a/b/c_01`, `city_cliff_post_01` = art/zespol/miasto/skala-zamkowa/v3_<...>.glb (kit).
R22 B (2026-12-23): the gardens' six = art/zespol/miasto/ogrody-zamkowe/v3_<...>.glb (kit).
R22 C (2026-12-23): `city_barn_01`, `city_forgewheel_01`, `city_alchemy_cauldron_01` = art/zespol/miasto/gospodarstwo/v3_<...>.glb (kit).
R23 (2026-12-23): the yards' eleven = art/zespol/miasto/podworka/v3_<...>.glb, the flowers, boulders, reeds and lilies =
art/zespol/miasto/kwiaty-glazy/v3_<...>.glb (kit; KIT below).
R24 (2026-12-23): the fields outside the walls = art/zespol/miasto/pola-uprawy/v3_<...>.glb and pola-granice/v3_<...>.glb
(kit; the scarecrow leaning the other way, `city_scarecrow_01b`, is mirrored here).
"""
import math
import os
import runpy
import shutil
import sys
import tempfile

import bpy
import bmesh
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


FORGE = arg('--forge')
BARRACKS = arg('--barracks')
SQUARE = arg('--square')
STATUES = arg('--statues')
DATA = arg('--data', os.path.join(os.path.dirname(__file__), '..', '..', 'src', 'shared', 'Data', 'Town', 'Models'))
GLB = arg('--glb')
STEP = 4.0  # grid step: the terrain's voxel; nodes at 2 mod 4 (the voxel centres when the placement is a multiple of 4)


def lin2hex(c):
    out = []
    for v in c[:3]:
        v = max(0.0, min(1.0, v))
        s = v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
        out.append(round(s * 255))
    return '#%02X%02X%02X' % tuple(out)


def sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def import_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o.type == 'MESH']


def base_name(name):
    return name.split('__')[0]


def colour_of(ob):
    mat = ob.data.materials[0] if ob.data.materials else None
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                return lin2hex(n.inputs['Base Color'].default_value)
    return '#808080'


def bounds(objs):
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for ob in objs:
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = mw @ v.co
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    return lo, hi


def split(ob, keep, prefix, suffix_name):
    """Moves the faces of `ob` for which keep(centroid) is false into a new object `<prefix>dach_<part>__<Mat>`."""
    mw = ob.matrix_world
    me = ob.data
    out_faces = [p.index for p in me.polygons if not keep(mw @ p.center)]
    if not out_faces or len(out_faces) == len(me.polygons):
        if out_faces:
            part, mat = ob.name.split('__')
            ob.name = me.name = '%sdach_%s__%s' % (prefix, part[len(prefix):], mat)
        return
    me2 = me.copy()
    ob2 = ob.copy()
    ob2.data = me2
    bpy.context.scene.collection.objects.link(ob2)
    for mesh, drop in ((me, set(out_faces)), (me2, set(range(len(me.polygons))) - set(out_faces))):
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in drop], context='FACES')
        bm.to_mesh(mesh)
        bm.free()
    part, mat = ob.name.split('__')
    ob2.name = me2.name = '%sdach_%s__%s' % (prefix, part[len(prefix):], mat)


# miasto R23: models thinner than the 1-stud marker cube: a cube that stays inside their box (side, height of its middle),
# so the box is the model's own and Util/KitAssets drops the cube from every placed copy
MARKER = {'city_fencepost_04': (0.4, 0.5), 'city_lilies_01': (0.3, 0.2), 'city_furrows_01': (0.9, 0.09),  # R24
          'city_fieldgate_01': (0.6, 0.5)}


# 2026-12-24 (tools/cityview): models whose paving is lone sheets turned face down (Roblox draws one side only)
# (none today: the reworked Square v4 and barracks v6 face up in the art itself)
FLIP_TILES = set()


def export(objs, name, path):
    if name in FLIP_TILES:
        flip_lone_tiles(objs)
    side, mid = MARKER.get(name, (1.0, 0.5))
    cube = bpy.data.meshes.new(name + '__ref')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=side)
    bm.to_mesh(cube)
    bm.free()
    marker = bpy.data.objects.new(name + '__ref', cube)
    marker.location = (0, 0, mid)
    bpy.context.scene.collection.objects.link(marker)
    bpy.ops.object.select_all(action='DESELECT')
    for o in list(objs) + [marker]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = marker
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print('GLB', path, os.path.getsize(path))


# ------------------------------------------------------------------------------------------------ Luau writer
def num(v):
    v = round(v, 2)
    if v == int(v):
        return str(int(v))
    return ('%.2f' % v).rstrip('0').rstrip('.')


def vec(vs):
    return '{ ' + ', '.join(num(v) for v in vs) + ' }'


def write_data(name, info):
    lines = ['--!strict', '-- GENERATED by tools/kit/town_models.py from %s (%s). Do not edit by'
             % (info.get('source', "the art's build.py and v04.glb"), info['art']), '-- hand: rerun the script. Blender units and axes (x right, y back, z up, front -Y); the'
             ' placement is in', '-- Data/Town/models.luau, the meaning of every field in Data/Town/Types (TownModelGeo).',
             '', 'return {']
    lines.append('\tmodel = "%s",' % name)
    lo, hi = info['box']
    lines.append('\tbox = { min = %s, max = %s },' % (vec(lo), vec(hi)))
    lines.append('\thide = { %s },' % ', '.join('"%s"' % h for h in info['hide']))
    lines.append('\tinterior = %s,' % (('{ box = %s, hide = { %s } }' % (vec(info['interior'][0]), ', '.join(
        '"%s"' % h for h in info['interior'][1]))) if info.get('interior') else 'nil'))
    lines.append('\tcolors = {')
    for k in sorted(info['colors']):
        lines.append('\t\t["%s"] = "%s",' % (k, info['colors'][k]))
    lines.append('\t},')
    lines.append('\ttransparent = { %s },' % ', '.join('["%s"] = %s' % (k, num(v)) for k, v in
                                                      sorted(info.get('transparent', {}).items())))
    g = info['grid']
    lines.append('\tgrid = {')
    lines.append('\t\tx0 = %s, y0 = %s, step = %s, nx = %d, ny = %d,' % (num(g['x0']), num(g['y0']), num(g.get('step', STEP)), g['nx'],
                                                                     g['ny']))
    lines.append('\t\t-- rows from y0 up, each nx heights from x0 to the right')
    lines.append('\t\th = {')
    for j in range(g['ny']):
        row = g['h'][j * g['nx']:(j + 1) * g['nx']]
        lines.append('\t\t\t' + ', '.join(num(v) for v in row) + ',')
    lines.append('\t\t},')
    lines.append('\t},')
    lines.append('\tcore = {')
    for r in info['core']:
        lines.append('\t\t%s,' % vec(r))
    lines.append('\t},')
    lines.append('\tcollide = {')
    for c in info['collide']:
        k = c['kind']
        if k == 'box':
            s = '{ kind = "box", x = %s, y = %s, z = %s%s }' % (vec(c['x']), vec(c['y']), vec(c['z']),
                                                              (', yaw = %s' % num(c['yaw'])) if c.get('yaw') else '')
        elif k == 'ramp':
            s = '{ kind = "ramp", x = %s, y = %s, z = %s, base = %s%s }' % (vec(c['x']), vec(c['y']), vec(c['z']),
                                                                         num(c['base']),
                                                                         (', yaw = %s' % num(c['yaw'])) if c.get('yaw') else '')
        else:
            s = '{ kind = "cyl", c = %s, r = %s, z = %s }' % (vec(c['c']), num(c['r']), vec(c['z']))
        lines.append('\t\t%s,' % s)
    # a mixed list (box / ramp / cyl): typed as { any } so luau-lsp does not unify the kinds
    lines.append('\t} :: { any },')
    lines.append('\tlights = {')
    for l in info['lights']:
        if l['kind'] == 'point':
            lines.append('\t\t{ kind = "point", p = %s, range = %s, brightness = %s, color = "%s" },' % (
                vec(l['p']), num(l['range']), num(l['brightness']), l['color']))
        else:
            lines.append('\t\t{ kind = "spot", p = %s, to = %s, range = %s, brightness = %s, angle = %s, color = "%s", '
                         'beam = %s },' % (vec(l['p']), vec(l['to']), num(l['range']), num(l['brightness']),
                                           num(l['angle']), l['color'], num(l['beam'])))
    lines.append('\t},')
    lines.append('\tnpcs = {')
    for k in sorted(info['npcs']):
        n = info['npcs'][k]
        lines.append('\t\t%s = { p = %s, look = %s },' % (k, vec(n[0]), vec(n[1])))
    lines.append('\t},')
    lines.append('\tsign = %s,' % vec(info['sign']))
    lines.append('\tarrive = %s,' % vec(info['arrive']))
    lines.extend(info.get('extra', []))
    lines.append('}')
    os.makedirs(DATA, exist_ok=True)
    path = os.path.join(DATA, name + '.luau')
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print('DATA', path)


def make_grid(x0, x1, y0, y1, ground):
    """Heights at the nodes x0..x1, y0..y1 (step STEP): `ground(x, y)` is the lowest of 3 x 3 samples in the cell."""
    nx = int(round((x1 - x0) / STEP)) + 1
    ny = int(round((y1 - y0) / STEP)) + 1
    h = []
    for j in range(ny):
        for i in range(nx):
            x, y = x0 + i * STEP, y0 + j * STEP
            h.append(min(ground(x + dx, y + dy) for dx in (-1.5, 0, 1.5) for dy in (-1.5, 0, 1.5)))
    return {'x0': x0, 'y0': y0, 'nx': nx, 'ny': ny, 'h': h}


def box(x, y, z, yaw=None):
    return {'kind': 'box', 'x': x, 'y': y, 'z': z, 'yaw': yaw}


def ramp(x, y, z, base):
    """y = (low end, high end), z = (height at the low end, at the high end)."""
    return {'kind': 'ramp', 'x': x, 'y': y, 'z': z, 'base': base}


def ring_walls(pts, z, thick, skip=lambda m: False, out=1.0):
    """Boxes along a closed CCW outline (outward offset `out`), each segment a turned box."""
    res = []
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cy = sum(p[1] for p in pts) / n
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if skip((mx, my)):
            continue
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        nx, ny = dy / L, -dx / L
        if (mx + nx - cx) ** 2 + (my + ny - cy) ** 2 < (mx - cx) ** 2 + (my - cy) ** 2:
            nx, ny = -nx, -ny
        mx, my = mx + nx * out, my + ny * out
        yaw = math.degrees(math.atan2(dy, dx))
        res.append(box((mx - (L + 0.8) / 2, mx + (L + 0.8) / 2), (my - thick / 2, my + thick / 2), z, yaw))
    return res


def waystones_collide():
    """R40: the ring's solids by hand. The voxel columns gave the round rim a stair-stepped outline and a figure that
    brushed past it caught on the notches; here the rim is an even ring of turned boxes, the dais and the altar's step
    are round, the stairs a ramp."""
    deep = -2.5
    res = [{'kind': 'cyl', 'c': (0, 0), 'r': 12.4, 'z': (deep, 2.5)},
           {'kind': 'cyl', 'c': (0, 0), 'r': 3.3, 'z': (2.4, 2.8)}]
    # the rim stands from the right of the stairs round the back to the left side; the rest of it has fallen
    step = 230 / 23
    for k in range(23):
        deg = -45 + (k + 0.5) * step
        top = 3.4 if deg < 20 or deg > 140 else 3.95 if deg < 40 else 4.5 if deg < 70 else 4.7 if deg < 115 else 4.05
        a, half = math.radians(deg), 13.8 * math.tan(math.radians(step / 2))
        x, y = 12.72 * math.cos(a), 12.72 * math.sin(a)
        res.append(box((x - half, x + half), (y - 1.05, y + 1.05), (deep, top), deg + 90))
    # the stairs between their cheeks
    res.append(ramp((-3.9, 3.9), (-15.7, -12.0), (0.1, 2.5), deep))
    for x in ((-6.1, -3.85), (3.85, 6.1)):
        res.append(box(x, (-12.5, -10.7), (deep, 3.6)))
        res.append(box(x, (-16.5, -12.5), (deep, 2.65)))
    # the six stones, each across the way to the middle, and the altar
    for x, y, top in ((-4.2, -7.4, 12.3), (3.9, -7.4, 13.5), (8.3, 0.1, 14), (4.4, 7.3, 14), (-4.6, 7.2, 14),
                      (-8.4, -0.1, 14)):
        res.append(box((x - 1.5, x + 1.5), (y - 0.85, y + 0.85), (2.4, top), math.degrees(math.atan2(y, x)) + 90))
    res.append(box((-2.2, 2.0), (-1.9, 0.4), (2.4, 4.95)))
    return res


# ================================================================================================ the forge
def forge():
    src = os.path.join(FORGE, 'build.py')
    old = sys.argv
    sys.argv = ['build.py', '--no-glb']
    g = runpy.run_path(src, run_name='forge_build')
    sys.argv = old
    FLOOR, C, HA, HB = g['FLOOR'], g['C'], g['HA'], g['HB']
    LAVA_Z, RIV0, RIV1, YF = g['LAVA_Z'], g['RIV0'], g['RIV1'], g['YF']
    ground_z, ceil_z = g['ground_z'], g['ceil_z']
    STAIR, STAIR_END, TY0, TX, STW = g['STAIR'], g['STAIR_END'], g['TY0'], g['TX'], g['STW']
    EXT, PILLARS, NPC = g['EXT'], g['PILLARS'], g['NPC']
    STREET = STAIR[-1][2]  # the last step's top = the street at the stair's foot

    def se(x, y, grow=0.0):
        return ((abs(x) / (HA + grow)) ** 4 + (abs(y - C.y) / (HB + grow)) ** 4) ** 0.25

    def stair_top(y):
        if y > TY0:
            return FLOOR
        for (ya, yb, zt) in STAIR:
            if ya <= y <= yb:
                return zt
        return STREET

    def ground(x, y):
        if se(x, y, 1.0) <= 1 and y >= C.y - HB - 0.5:
            return (LAVA_Z - 0.8) if (RIV0 <= y <= RIV1 and se(x, y) <= 1) else FLOOR - 0.6
        if abs(x) <= 5.5 and YF - 1.3 <= y <= C.y - HB:
            return FLOOR - 0.6  # tunnel
        if abs(x) <= TX + 0.9 and TY0 - 0.6 <= y <= YF + 1.0:
            return FLOOR - 0.8  # terrace
        if abs(x) <= STW + 1.4 and STAIR_END <= y <= TY0:
            return max(stair_top(y) - 0.4, STREET - 0.1)
        gz = ground_z(x, y)
        if y < -8.0:
            return max(gz - 0.1, STREET)  # the slope in front, never under the street
        return min(gz - 0.1, -4.0 + max(0.0, 20.0 - y) * 0.3)  # round the crag: low enough to fall to the city

    objs = import_glb(os.path.join(FORGE, 'v04.glb'))
    lo, hi = bounds(objs)
    colors = {base_name(o.name): colour_of(o) for o in objs}

    # faces outside the hall (and its vault) go to kuznia_dach_* (hidden while the player is in the hall)
    def keep(p):
        if p.z < FLOOR - 1.5:
            return False
        if se(p.x, p.y, 0.8) <= 1 and p.y >= C.y - HB - 0.6 and p.z <= ceil_z(p.x, p.y) + 0.8:
            return True
        return False

    for o in list(objs):
        split(o, keep, 'kuznia_', None)
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in objs:
        colors[base_name(o.name)] = colour_of(o)
    if GLB:
        export(objs, 'city_greatforge_01', os.path.join(GLB, 'city_greatforge_01.glb'))

    col = []
    deep = -14.0
    # floors: terrace (split round the stair's top), tunnel, hall either side of the lava river
    col.append(box((-TX - 0.9, -STW), (TY0 - 0.6, YF + 0.7), (deep, FLOOR)))
    col.append(box((STW, TX + 0.9), (TY0 - 0.6, YF + 0.7), (deep, FLOOR)))
    col.append(box((-STW, STW), (TY0, YF + 0.7), (deep, FLOOR)))
    col.append(box((-5.5, 5.5), (YF + 0.7, C.y - HB), (deep, FLOOR)))
    col.append(box((-HA - 1, HA + 1), (C.y - HB, RIV0), (deep, FLOOR)))
    col.append(box((-HA - 1, HA + 1), (RIV1, C.y + HB + 1), (deep, FLOOR)))
    # stairs: a ramp over each flight's step noses, the landing, the cheek walls
    land = STAIR[6]
    col.append(ramp((-STW, STW), (land[1], TY0), (land[2], FLOOR), deep))
    col.append(box((-STW, STW), (land[0], land[1]), (deep, land[2])))
    col.append(ramp((-STW, STW), (STAIR_END, land[0]), (STREET, land[2]), deep))
    for s in (-1, 1):
        xs = (min(s * STW, s * (STW + 1.4)), max(s * STW, s * (STW + 1.4)))
        col.append(ramp(xs, (land[1], TY0), (land[2] + 0.6, FLOOR + 0.6), deep))
        col.append(box(xs, (land[0], land[1]), (deep, land[2] + 0.6)))
        col.append(ramp(xs, (STAIR_END, land[0]), (STREET + 0.6, land[2] + 0.6), deep))
    # the lava: rails along the river (gaps for the two bridges), the bridges' humps, the pool's wall
    for x0, x1 in ((-HA, -14.4), (-11.2, -5.8), (5.8, 11.2), (14.4, HA)):
        col.append(box((x0, x1), (RIV0 - 0.3, RIV0), (FLOOR, FLOOR + 3)))
        col.append(box((x0, x1), (RIV1, RIV1 + 0.3), (FLOOR, FLOOR + 3)))
    for bx in (-12.8, 12.8):
        col.append(ramp((bx - 1.6, bx + 1.6), (RIV0 - 1.6, C.y), (FLOOR, FLOOR + 0.9), LAVA_Z))
        col.append(ramp((bx - 1.6, bx + 1.6), (RIV1 + 1.6, C.y), (FLOOR, FLOOR + 0.9), LAVA_Z))
    col.append({'kind': 'cyl', 'c': (C.x, C.y), 'r': 5.8, 'z': (LAVA_Z, FLOOR + 1.6)})
    # the hall's cave wall (superellipse 20 x 15) with the tunnel's mouth open, the tunnel's sides
    pts = []
    for k in range(40):
        t = 2 * math.pi * (k + 0.5) / 40
        c, s = math.cos(t), math.sin(t)
        r = (abs(c) ** 4 + abs(s) ** 4) ** -0.25
        pts.append((HA * c * r, C.y + HB * s * r))
    col += ring_walls(pts, (FLOOR, FLOOR + 20), 2.0, skip=lambda m: abs(m[0]) < 6.0 and m[1] < C.y - HB + 2)
    for s in (-1, 1):
        col.append(box((min(s * 5.0, s * 7.0), max(s * 5.0, s * 7.0)), (YF - 1.0, C.y - HB + 1), (FLOOR, FLOOR + 12)))
    # the cliff face either side of the portal and over its arch, the crag all round from outside
    col.append(box((-46, -5.0), (YF - 1.4, YF + 0.8), (-5, 30)))
    col.append(box((5.0, 46), (YF - 1.4, YF + 0.8), (-5, 30)))
    col.append(box((-5.0, 5.0), (YF - 1.4, YF + 0.8), (FLOOR + 12.5, 30)))
    ring = [(p[0], p[1]) for p in EXT[1]]
    col += ring_walls(ring, (-5, 32), 2.0, skip=lambda m: m[1] < YF + 2.0, out=-1.0)
    # pillars and the four podiums (r 4, 0.5 high, 1.4 towards the pool from each NPC)
    for (px, py) in PILLARS:
        col.append(box((px - 1.5, px + 1.5), (py - 1.5, py + 1.5), (FLOOR, FLOOR + 18)))
    npcs = {}
    names = {'ulepszacz': 'blacksmith', 'mistrz_oreza': 'weaponsmith', 'zbrojmistrzyni': 'armorer', 'jubiler': 'jeweler'}
    for k, p in NPC.items():
        d = (Vector((C.x, C.y)) - Vector(p)).normalized()
        col.append({'kind': 'cyl', 'c': (p[0] + d.x * 1.4, p[1] + d.y * 1.4), 'r': 4.0, 'z': (FLOOR, FLOOR + 0.5)})
        npcs[names[k]] = ((p[0], p[1], FLOOR + 0.5), (C.x, C.y))

    lava, warm, cool = '#FF7A30', '#FFB35C', '#6B8FFF'
    lights = [
        {'kind': 'point', 'p': (0, 13, 6.5), 'range': 30, 'brightness': 2.5, 'color': lava},
        {'kind': 'point', 'p': (-17, 13, 9), 'range': 20, 'brightness': 2, 'color': lava},
        {'kind': 'point', 'p': (-14.6, 2.0, 5), 'range': 16, 'brightness': 2, 'color': lava},
        {'kind': 'point', 'p': (0, 23, 9), 'range': 22, 'brightness': 2, 'color': lava},
        {'kind': 'point', 'p': (0, -15, 10), 'range': 26, 'brightness': 2, 'color': warm},
        {'kind': 'point', 'p': (18, -12, 10), 'range': 22, 'brightness': 2, 'color': lava},
        {'kind': 'point', 'p': (0, -8, 6), 'range': 18, 'brightness': 2, 'color': lava},
        {'kind': 'point', 'p': (-19.5, -4, 25.6), 'range': 20, 'brightness': 2, 'color': lava},
        {'kind': 'spot', 'p': (-9, 7, 18.8), 'to': (-14.6, 7, 34.3), 'range': 40, 'brightness': 2, 'angle': 30,
         'color': cool, 'beam': 4.6},
        {'kind': 'spot', 'p': (9, 19, 18.8), 'to': (20, 19, 49.4), 'range': 40, 'brightness': 2, 'angle': 30,
         'color': cool, 'beam': 4.6},
    ]
    info = {
        'art': 'miasto.wielka-kuznia v4',
        'box': (lo, hi),
        'hide': ['kuznia_dach_trawa', 'kuznia_dach_trawa_ciemna', 'kuznia_dach_ziemia', 'kuznia_trawa',
                 'kuznia_trawa_ciemna', 'kuznia_ziemia'],
        'interior': ((-HA, C.y - HB, FLOOR - 1, HA, C.y + HB, FLOOR + 22), ['kuznia_dach_']),
        'colors': colors,
        'transparent': {'kuznia_szklo': 0.6, 'kuznia_dach_szklo': 0.6},
        'grid': make_grid(-50, 50, -46, 46, ground),
        'core': [(-TX - 1, STAIR_END - 0.5, TX + 1, YF), (-47, YF, 47, 46)],
        'collide': col,
        'lights': lights,
        'npcs': npcs,
        'sign': (STW + 3.5, STAIR_END - 3.2, STREET),
        'arrive': (0, STAIR_END - 4.0, STREET),
    }
    write_data('city_greatforge_01', info)


# ================================================================================================ the barracks
def barracks():
    tmp = tempfile.mkdtemp(prefix='koszary_')
    shutil.copy(os.path.join(BARRACKS, 'build.py'), tmp)
    old = sys.argv
    sys.argv = ['build.py', '--no-render']
    g = runpy.run_path(os.path.join(tmp, 'build.py'), run_name='barracks_build')
    sys.argv = old
    gfun = g['gfun']
    ZS, ZL, TX, TY0, TY1, LX, LY0, SW, NST, DEP = (g[k] for k in ('ZS', 'ZL', 'TX', 'TY0', 'TY1', 'LX', 'LY0', 'SW',
                                                                 'NST', 'DEP'))
    PX, PY0, PY1, ZP, ZM, ZB, YS1, YS2 = (g[k] for k in ('PX', 'PY0', 'PY1', 'ZP', 'ZM', 'ZB', 'YS1', 'YS2'))
    GX, GW = g['GX'], g['GW']
    yb1 = TY0 - DEP * NST  # upper flight's foot
    yb2 = LY0 - DEP * NST  # lower flight's foot (the street)

    def ground(x, y):
        if abs(x) <= TX + 0.6 and TY0 <= y <= TY1:
            return -1.0
        if abs(x) <= PX + 1.2 and PY0 <= y <= PY1 + 1.2:
            return ZP - 1.0
        if abs(x) <= LX + 0.6 and LY0 <= y <= TY0:
            return ZL - 1.0
        if abs(x) <= SW + 1.4 and yb1 <= y <= TY0:
            return ZL + (y - yb1) / (TY0 - yb1) * (0 - ZL) - 0.5
        if abs(x) <= SW + 1.4 and yb2 <= y <= LY0:
            return ZS + (y - yb2) / (LY0 - yb2) * (ZL - ZS) - 0.5
        return gfun(x, y)

    objs = import_glb(os.path.join(BARRACKS, 'v06.glb'))
    lo, hi = bounds(objs)
    colors = {base_name(o.name): colour_of(o) for o in objs}
    if GLB:
        export(objs, 'city_barracks_01', os.path.join(GLB, 'city_barracks_01.glb'))

    deep = ZS - 4.5
    col = [
        box((-TX, TX), (TY0, TY1), (deep, 0)),  # courtyard
        box((-LX, LX), (LY0, TY0), (deep, ZL)),  # forecourt
        box((-PX, PX), (PY0, PY1), (deep, ZP)),  # training yard
        ramp((-SW, SW), (yb1, TY0), (ZL, 0), deep),
        ramp((-SW, SW), (yb2, LY0), (ZS, ZL), deep),
    ]
    for s in (-1, 1):
        xs = (min(s * SW, s * (SW + 1.4)), max(s * SW, s * (SW + 1.4)))
        col.append(ramp(xs, (yb1, TY0), (ZL + 1.2, 1.2), deep))
        col.append(ramp(xs, (yb2, LY0), (ZS + 1.2, ZL + 1.2), deep))
        a, b = sorted((s * (SW + 1.4), s * TX))
        col.append(box((a, b), (TY0, TY0 + 1.1), (0, 0.95)))  # the courtyard's front parapet
        a, b = sorted((s * (SW + 1.4), s * LX))
        col.append(box((a, b), (LY0, LY0 + 1.1), (ZL, ZL + 0.95)))
        a, b = sorted((s * (LX - 1.1), s * LX))
        col.append(box((a, b), (LY0, TY0), (ZL, ZL + 1.2)))  # the forecourt's side parapets
        a, b = sorted((s * 22.0, s * 30.0))
        col.append(box((a, b), (-16, 17), (0, 16)))  # side wings
        a, b = sorted((s * 30.0, s * TX))
        col.append(box((a, b), (-16, 17), (0, 1.2)))
        # the yard's side walls: palisade in front, then the walls stepping up into the hill
        a, b = sorted((s * (PX - 1.1), s * PX))
        col.append(box((a, b), (PY0, YS1), (ZP, ZP + 4.7)))
        a, b = sorted((s * PX, s * (PX + 1.2)))
        col.append(box((a, b), (YS1, YS2), (ZP, ZM + 0.5)))
        col.append(box((a, b), (YS2, PY1 + 1.2), (ZP, ZB + 0.5)))
    col.append(box((-PX - 1.2, PX + 1.2), (PY1, PY1 + 1.2), (ZP, ZB + 0.5)))
    # the back wing with its vaulted gate (six steps up to the yard), the pavilion, the statue's plinth
    g0, g1 = GX - GW / 2, GX + GW / 2
    col.append(box((-30, g0), (17, 25), (0, 16)))
    col.append(box((g1, 30), (17, 25), (0, 16)))
    col.append(box((g0, g1), (17, 25), (8.2, 16)))
    col.append(ramp((g0, g1), (19.6, 25), (0, ZP), -1))
    # the keep (v6: 56 high): trunk, the fighting gallery, the set-back top floor
    col.append(box((-9, 9), (17, 27), (0, 36)))
    col.append(box((-10.8, 10.8), (15.2, 28.8), (36, 38.4)))
    col.append(box((-5.6, 5.6), (18.4, 25.6), (38.4, 48)))
    col.append(box((-9, 9), (-4, 16.6), (0, 3)))
    # the kneeling knight (v6), the left fire basket's post
    col.append(box((-5, 7), (-1, 10), (3, 23)))
    col.append(box((-9.2, -5), (4, 10), (3, 6.2)))
    col.append(box((-12.4, -10), (-26, -24.4), (0, 1.5)))
    col.append(box((18.2, 19.8), (-11.5, -2.5), (0, 3.7)))  # the vendor's counter

    orange, warm = '#FF9E52', '#FFBA6E'
    lights = [{'kind': 'point', 'p': p, 'range': r, 'brightness': b, 'color': c} for p, r, b, c in (
        ((-11.8, -0.5, 5.6), 18, 1.5, orange), ((11.8, -0.5, 5.6), 18, 1.5, orange),
        ((-11.2, -25.45, 6.1), 18, 1.5, orange), ((8.2, -26.3, 6.1), 18, 1.5, orange),
        ((18, -7, 6.5), 14, 1.2, orange), ((2, -6, 9), 18, 1.5, warm),
        ((-4.2, 58, 8.6), 18, 1.5, orange), ((-22, 26.4, 6.6), 16, 1.5, warm))]
    info = {
        'art': 'miasto.koszary v6',
        'box': (lo, hi),
        'hide': ['mech', 'ziemia'],
        'interior': None,
        'colors': colors,
        'grid': make_grid(-38, 38, -58, 70, ground),
        'core': [(-TX - 2, TY0 - 1, TX + 2, PY0), (-LX - 1, yb2 - 0.5, LX + 1, TY0), (-PX - 2, PY0, PX + 2, PY1 + 2)],
        'collide': col,
        'lights': lights,
        'npcs': {'vendor_warrior': ((20.8, -7.0, 0.0), (0.0, -7.0))},
        'sign': (SW + 3.0, yb2 - 2.0, ZS),
        'arrive': (0, yb2 - 4.0, ZS),
    }
    write_data('city_barracks_01', info)


# ================================================================================================ the Champions' Square
CLASSES = (('Warrior', 'warrior'), ('Mage', 'mage'), ('Hunter', 'hunter'), ('Cleric', 'cleric'))


def square():
    """miasto.sala-chwaly vA3 (R07/R08, owner 100/100), the Champions' Square as an open exedra: read from its GLB like
    the generic buildings (SQUARE_SPEC: collision from the meshes, the street z 0 round the 0.8 plaza), the Hall of
    Fame (8 plinths, index 1 nearest the entrance in both rows, 2 boards at the entrance) from vA3.json. The class
    statues are the pvp ones (city_champion_<class>, unchanged): with `--statues <dir of pvp/plac>` they are rebuilt by
    its build_game.py and exported, else their rows are kept from the current data file."""
    import json
    with open(os.path.join(SQUARE, 'vA3.json')) as f:
        lay = json.load(f)
    statue_lines = statues_block()
    extra = ['\t-- the Hall of Fame on the square (Data/Town/Types TownModelFame; World/ChampionSquare)', '\tfame = {']
    extra.extend(statue_lines)
    extra.append('\t\tboards = {')
    for b in lay['boards']:
        extra.append('\t\t\t{ hall = "%s", p = %s, w = %s, h = %s, d = %s },' % (b['hall'], vec(b['p']), num(b['w']),
                                                                              num(b['h']), num(b['d'])))
    extra.append('\t\t},')
    extra.append('\t\t-- per hall in bracket order (Data/Arena BRACKETS), index 1 nearest the entrance (-Y) in both rows;'
                 ' `rot` the')
    extra.append("\t\t-- plinth's turn (its front, -Y, faces the fire)")
    extra.append('\t\tplinths = {')
    for p in lay['plinths']:
        q = p['plaque']
        extra.append('\t\t\t{ hall = "%s", index = %d, p = %s, rot = %s, top = %s, w = %s, plaque = { p = %s, w = %s, h = %s } },'
                     % (p['hall'], p['index'], vec(p['p']), num(p['rot']), num(p['top']), num(p['w']), vec(q['p']),
                        num(q['w']), num(q['h'])))
    extra.append('\t\t},')
    extra.append('\t},')
    spec = dict(SQUARE_SPEC)
    # the plinths whole (their meshes are open under the statue's foot: the rays see only their sides), turned boxes
    spec['add'] = [box((p['p'][0] - p['w'] / 2, p['p'][0] + p['w'] / 2), (p['p'][1] - p['w'] / 2, p['p'][1] + p['w'] / 2),
                       (p['p'][2] - 0.1, p['top']), p['rot']) for p in lay['plinths']]
    spec['extra'] = extra
    spec['colors'] = lay['colors']
    generic('city_champions_01', SQUARE, spec)


def statues_block():
    """The `statues` and `statueColors` rows of the fame block: rebuilt from pvp/plac (--statues), else kept."""
    if STATUES:
        import json
        tmp = tempfile.mkdtemp(prefix='plac_')
        old = sys.argv
        sys.argv = ['build_game.py', '--out', tmp]
        runpy.run_path(os.path.join(STATUES, 'build_game.py'), run_name='plac_game')
        sys.argv = old
        with open(os.path.join(tmp, 'square.json')) as f:
            lay = json.load(f)
        out = ['\t\tstatues = {']
        colors = {}
        for key, cls in CLASSES:
            sobjs = import_glb(os.path.join(tmp, 'city_champion_%s.glb' % cls))
            slo, shi = bounds(sobjs)
            out.append('\t\t\t%s = { model = "city_champion_%s", height = %s, centre = %s },' % (
                key, cls, num(shi[2] - slo[2]), vec(((slo[0] + shi[0]) / 2, (slo[1] + shi[1]) / 2, slo[2]))))
            colors.update(lay['statues'][cls]['colors'])
            if GLB:
                export(sobjs, 'city_champion_%s' % cls, os.path.join(GLB, 'city_champion_%s.glb' % cls))
        out.append('\t\t},')
        out.append('\t\tstatueColors = {')
        for k in sorted(colors):
            out.append('\t\t\t["%s"] = "%s",' % (k, colors[k]))
        out.append('\t\t},')
        return out
    path = os.path.join(DATA, 'city_champions_01.luau')
    lines = open(path).read().split('\n')
    a = lines.index('\t\tstatues = {')
    b = lines.index('\t\tstatueColors = {')
    c = next(i for i in range(b, len(lines)) if lines[i] == '\t\t},')
    return lines[a:c + 1]





# ================================================================================================ generic buildings
# 2026-12-16 (round miasto-R03): the later buildings are read from their accepted GLB alone (no build.py): the
# collision comes from the meshes themselves (vertical rays through every 0.5-stud column, each solid run along a
# ray one box, equal boxes merged into rectangles), the ground grid from the model's own ground meshes (hidden in the
# game, the city terrain takes them) and, where there are none, 0.6 under the lowest floor; nodes that the model
# does not reach are NONE (the plan's own height there, Logic/TownModels). Per model: SPECS below (what is ground,
# the interior, the lights, the NPC spots, the sign and the arrival, its footprint rects; all in Blender units).
from mathutils.bvhtree import BVHTree

NONE = -999  # grid node the model does not shape (Logic/TownModels takes the plan's height there)
CELL = 0.5  # collision column size
# 2026-12-26 (owner: the Cloth Hall's side doors let nobody in): under an arch built of open faces a column's rays pair
# the arch with the ground and wall the doorway up. The spec's `open`: { x0, y0, x1, y1, floor }, nothing solid there
# from the floor up to HEADROOM over it.
HEADROOM = 7.0
MIN_FLOAT = 2.0  # floating boxes smaller than this (studs^2) are left out
CLEAR = 5.0  # head room that makes a top a floor (the ground grid's "lowest floor")
NOCOLLIDE_MATERIALS = {'Neon', 'Glass', 'ForceField', 'Fabric', 'Ice'}
NOCOLLIDE_WORDS = ('dach', 'anim_', 'fx_', 'lisc', 'kwiat', 'ziol', 'szalwia', 'lawend', 'lipa', 'mech', 'moss',
                   'leaf', 'lily', 'lilie', 'lilii', 'rope', 'lina', 'swiec', 'candle', 'flame', 'snop', 'papier',
                   'okna', 'szyb', 'wosk', 'wiazanie', 'koc', 'tusz', 'mapa_', 'ChimneyTop')


def material_of(name):
    return name.split('__')[1] if '__' in name else ''


def world_bvh(objs):
    verts, polys = [], []
    for ob in objs:
        mw = ob.matrix_world
        base = len(verts)
        verts.extend(mw @ v.co for v in ob.data.vertices)
        polys.extend([base + i for i in p.vertices] for p in ob.data.polygons)
    return BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0) if polys else None


def column(bvh, x, y, top, deep):
    """Solid runs (bottom, top) along the vertical ray at (x, y), from the highest down; a run open at the bottom
    (a surface with nothing under it, or a solid whose underside is missing) reaches `deep`."""
    if bvh is None:
        return []
    hits = []
    z = top
    down = Vector((0, 0, -1))
    while len(hits) < 64:
        loc, normal, _, _ = bvh.ray_cast(Vector((x, y, z)), down, z - deep)
        if loc is None:
            break
        hits.append((loc.z, normal.z > 0))
        z = loc.z - 1e-3
    runs = []
    depth = 0
    start = None
    for i, (hz, front) in enumerate(hits):
        if front:
            if depth > 0 and start is not None and start - hz >= 2.0:
                # a sheet (one-sided floor) high over the next top: a thin slab, the next top starts afresh
                runs.append((start - 0.3, start))
                depth = 0
            if depth == 0:
                start = hz
            depth += 1
        else:
            if depth == 0:
                runs.append((hz, hz + 0.3))  # a ceiling sheet (faces down, nothing over it)
                continue
            depth -= 1
            if depth == 0:
                runs.append((hz, start))
    if depth > 0 and start is not None:
        runs.append((deep, start))
    # join runs that touch (a wall on a floor)
    runs.sort(key=lambda r: -r[1])
    out = []
    for b, t in runs:
        if out and t >= out[-1][0] - 0.3:
            out[-1] = (min(out[-1][0], b), max(out[-1][1], t))
        else:
            out.append((b, t))
    return out


def standing(runs, g, deep):
    """The lowest run of a column stands on the ground (it reaches `deep`: the stairs, a floor slab on the street)
    unless it hangs over the model's own ground `g` (an arch over a path); runs over others stay as they are."""
    out = list(runs)
    if out:
        b, t = out[-1]
        if b > deep + 0.01 and (g is None or b <= g + 2.0):
            out[-1] = (deep, t)
    return out


def floor_of(runs, deep, cap):
    """The lowest top of a run standing on the ground (reaching `deep`) with head room over it, or None."""
    best = None
    for i, (b, t) in enumerate(runs):
        if b > deep + 0.01:
            continue
        over = runs[i - 1][0] if i > 0 else 1e9
        if t >= cap - 0.01:
            continue  # a wall cut at the cap, not a floor
        if over - t >= CLEAR and (best is None or t < best):
            best = t
    return best


def ground_top(gbvh, x, y, top, deep, fn=None):
    if fn is not None:
        return fn(x, y)  # miasto-R04: the art's own ground function (its ground meshes were not exported)
    if gbvh is None:
        return None
    loc, _, _, _ = gbvh.ray_cast(Vector((x, y, top)), Vector((0, 0, -1)), top - deep)
    return loc.z if loc is not None else None


def smooth_floors(cells, deep, r=2):
    """Evens out the bumps of a floor (cobbles, tiles, steps' noses): a standing run's top (to 0.5) one step from
    the most common standing top round it (5 x 5 columns) takes that top, so the floor merges into big boxes."""
    tops = {}
    for k, runs in cells.items():
        for b, t in runs:
            if b <= deep + 0.01:
                tops[k] = round(t * 2) / 2
    new = {}
    for (i, j), t in tops.items():
        count = {}
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                v = tops.get((i + di, j + dj))
                if v is not None:
                    count[v] = count.get(v, 0) + 1
        m = max(count.items(), key=lambda kv: (kv[1], -kv[0]))[0]
        new[(i, j)] = m if abs(t - m) <= 0.5 else t
    for k, m in new.items():
        cells[k] = [(b, m if b <= deep + 0.01 else t) for b, t in cells[k]]


def merge_boxes(cells, deep):
    """cells: {(i, j): [(bottom, top), ...]} on the CELL grid -> boxes { x, y, z } (greedy rectangles per run)."""
    by_key = {}
    for (i, j), runs in cells.items():
        for b, t in runs:
            if b <= deep + 0.01:
                key = ('deep', round(t * 2) / 2)
            else:
                key = (math.floor(b * 2) / 2, math.ceil(t * 2) / 2)
            by_key.setdefault(key, set()).add((i, j))
    boxes = []
    for key, s in by_key.items():
        while s:
            i0, j0 = min(s)
            i1 = i0
            while (i1 + 1, j0) in s:
                i1 += 1
            j1 = j0
            while all((i, j1 + 1) in s for i in range(i0, i1 + 1)):
                j1 += 1
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    s.discard((i, j))
            b = deep if key[0] == 'deep' else key[0]
            t = max(key[1], b + 0.3)
            if key[0] != 'deep' and (i1 - i0 + 1) * (j1 - j0 + 1) * CELL * CELL < MIN_FLOAT:
                continue  # a small piece in the air (a lantern, a candle, a beam's end)
            boxes.append(box((i0 * CELL, (i1 + 1) * CELL), (j0 * CELL, (j1 + 1) * CELL), (b, t)))
    boxes.sort(key=lambda c: (c['z'][0], c['x'][0], c['y'][0]))
    return boxes


def keep_open(col, spots, name):
    """The merged boxes reach half a stud past the columns: they are cut back out of the spec's `open` spots."""
    for x0, y0, x1, y1, floor in spots:
        out = []
        for c in col:
            (a, b), (d, e), (lo, hi) = c['x'], c['y'], c['z']
            if a >= x1 or b <= x0 or d >= y1 or e <= y0 or hi <= floor + 0.5 or lo >= floor + HEADROOM:
                out.append(c)
                continue
            assert c['kind'] == 'box' and not c.get('yaw'), (name, c)
            m0, m1 = max(a, x0), min(b, x1)
            n0, n1 = max(d, y0), min(e, y1)
            parts = [((a, m0), (d, e), (lo, hi)), ((m1, b), (d, e), (lo, hi)), ((m0, m1), (d, n0), (lo, hi)),
                     ((m0, m1), (n1, e), (lo, hi)), ((m0, m1), (n0, n1), (lo, floor)),
                     ((m0, m1), (n0, n1), (floor + HEADROOM, hi))]
            out += [box(*q) for q in parts if all(v - u > 0.01 for u, v in q)]
        col = out
    # what the cuts left inside another box goes; of a spot's floor only the top counts
    floors = {f[4] for f in spots}

    def covers(d, c):
        if d is c or d['kind'] != 'box' or d.get('yaw') or c['kind'] != 'box' or c.get('yaw'):
            return False
        (lo, hi), (dlo, dhi) = c['z'], d['z']
        return all(d[k][0] <= c[k][0] and c[k][1] <= d[k][1] for k in 'xy') and (
            dlo <= lo and hi <= dhi or hi in floors and dlo <= hi <= dhi <= hi + 0.5)

    for c in list(col) if spots else ():
        if any(covers(d, c) for d in col):
            col.remove(c)
    return col


def clip_z(pts, x0, y0, x1, y1):
    """The z range of the 3D polygon `pts` clipped to the column x0..x1, y0..y1 (None if it misses it)."""
    for axis, lim, keep_hi in ((0, x0, True), (0, x1, False), (1, y0, True), (1, y1, False)):
        out = []
        n = len(pts)
        for k in range(n):
            a, b = pts[k], pts[(k + 1) % n]
            ina = a[axis] >= lim if keep_hi else a[axis] <= lim
            inb = b[axis] >= lim if keep_hi else b[axis] <= lim
            if ina:
                out.append(a)
            if ina != inb:
                d = b[axis] - a[axis]
                t = (lim - a[axis]) / d if d != 0 else 0.0
                out.append(tuple(a[c] + (b[c] - a[c]) * t for c in range(3)))
        pts = out
        if not pts:
            return None
    zs = [p[2] for p in pts]
    return min(zs), max(zs)


def wall_runs(objs):
    """R07: the steep faces of the meshes as solid runs per CELL column ({(i, j): [(bottom, top)]}). The vertical rays of
    `column` pass along a wall built of open faces (the town hall's: no top cap under its ceiling), so such a wall
    would have no collision; here every steep triangle fills the columns it crosses over its own height."""
    out = {}
    for ob in objs:
        mw = ob.matrix_world
        vs = [mw @ v.co for v in ob.data.vertices]
        for poly in ob.data.polygons:
            idx = list(poly.vertices)
            for k in range(1, len(idx) - 1):
                tri = [tuple(vs[idx[0]]), tuple(vs[idx[k]]), tuple(vs[idx[k + 1]])]
                ux, uy, uz = (tri[1][c] - tri[0][c] for c in range(3))
                wx, wy, wz = (tri[2][c] - tri[0][c] for c in range(3))
                nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                if ln < 1e-9 or abs(nz) / ln > 0.7:
                    continue  # degenerate, or a floor / roof face (the columns have those)
                i0 = int(math.floor(min(p[0] for p in tri) / CELL))
                i1 = int(math.floor(max(p[0] for p in tri) / CELL))
                j0 = int(math.floor(min(p[1] for p in tri) / CELL))
                j1 = int(math.floor(max(p[1] for p in tri) / CELL))
                for i in range(i0, i1 + 1):
                    for j in range(j0, j1 + 1):
                        r = clip_z(tri, i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL)
                        if r is not None and r[1] - r[0] > 0.05:
                            out.setdefault((i, j), []).append(r)
    return out


def join_runs(runs):
    """Runs (bottom, top) joined where they overlap or nearly touch, the highest first (as `column` gives them)."""
    out = []
    for b, t in sorted(runs, key=lambda r: -r[1]):
        if out and t >= out[-1][0] - 0.3:
            out[-1] = (min(out[-1][0], b), max(out[-1][1], t))
        else:
            out.append((b, t))
    return out


def trim(objs, boxes):
    """R07: drops the part of a mesh inside a box (base name, x0, y0, x1, y1, z0, z1): the mesh is cut along the box's x
    and y planes first, so a long face that crosses it (the pawnshop's band of old plaster drawn across the door) keeps
    the parts outside."""
    for name, x0, y0, x1, y1, z0, z1 in boxes:
        for ob in objs:
            if base_name(ob.name) != name:
                continue
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bm.transform(ob.matrix_world)
            for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)),
                           ((0, y1, 0), (0, 1, 0))):
                geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
            drop = [f for f in bm.faces if x0 <= f.calc_center_median().x <= x1
                    and y0 <= f.calc_center_median().y <= y1 and z0 <= f.calc_center_median().z <= z1]
            bmesh.ops.delete(bm, geom=drop, context='FACES')
            bm.transform(ob.matrix_world.inverted())
            bm.to_mesh(ob.data)
            bm.free()
            print('TRIM', ob.name, len(drop))


def cut(objs, rects):
    """Drops the faces whose centre lies in one of the Blender rects { x0, y0, x1, y1 } (miasto-R04: the plaza's
    east path, which would run past the upper town's edge); a mesh left with no face is removed."""
    out = []
    for ob in objs:
        mw = ob.matrix_world
        drop = [p.index for p in ob.data.polygons
                if any(r[0] <= (mw @ p.center).x <= r[2] and r[1] <= (mw @ p.center).y <= r[3] for r in rects)]
        if drop:
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in drop], context='FACES')
            bm.to_mesh(ob.data)
            bm.free()
        if len(ob.data.polygons) > 0:
            out.append(ob)
        else:
            bpy.data.objects.remove(ob)
    return out


def generic(name, art, spec):
    path = os.path.join(art, spec['glb'])
    objs = import_glb(path)
    if spec.get('cut'):
        objs = cut(objs, spec['cut'])
    if spec.get('trim'):
        trim(objs, spec['trim'])
    lo, hi = bounds(objs)
    colors = {base_name(o.name): colour_of(o) for o in objs}
    # the build's own colours where it gives them (sala-chwaly vA3.json)
    colors.update({k: v for k, v in spec.get('colors', {}).items() if k in colors})
    hide = spec['hide']

    def hidden(o):
        return any(base_name(o.name).startswith(h) for h in hide)

    def collides(o):
        n = base_name(o.name)
        if hidden(o):
            return False
        if any(n.startswith(w) for w in spec.get('solid', ())):
            return True  # R07: solid whatever its material (the stable's hay bales are Fabric)
        if material_of(o.name) in NOCOLLIDE_MATERIALS:
            return False
        return not any(w in n for w in NOCOLLIDE_WORDS + tuple(spec.get('nocollide', ())))

    cobjs = [o for o in objs if collides(o)]
    gobjs = [o for o in objs if hidden(o)]
    bvh, gbvh = world_bvh(cobjs), world_bvh(gobjs)
    clo, chi = bounds(cobjs)
    deep = math.floor(min(lo[2], clo[2]) - 4)
    cap = spec['cap']
    top = hi[2] + 1
    gfn = spec.get('groundfn')

    # collision columns
    i0, i1 = int(math.floor(clo[0] / CELL)), int(math.ceil(chi[0] / CELL))
    j0, j1 = int(math.floor(clo[1] / CELL)), int(math.ceil(chi[1] / CELL))
    cells = {}
    walls = wall_runs(cobjs) if spec.get('walls') else {}
    for i in range(i0, i1):
        for j in range(j0, j1):
            x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
            runs = []
            g = ground_top(gbvh, x, y, top, deep, gfn)
            raw = column(bvh, x, y, top, deep)
            if (i, j) in walls:
                raw = join_runs(raw + walls[(i, j)])
            for b, t in standing([(b, min(t, cap)) for b, t in raw if b <= cap], g, deep):
                if b <= deep + 0.01 and g is not None and t <= g + 0.5:
                    continue  # lies on the model's ground (the terrain carries it)
                runs.append((b, t))
            for x0, y0, x1, y1, floor in spec.get('open', ()):
                if x0 <= x <= x1 and y0 <= y <= y1:
                    runs = [(b, t if b >= floor + HEADROOM else min(t, floor)) for b, t in runs
                            if b >= floor + HEADROOM or b < floor]
            if runs:
                cells[(i, j)] = runs
    smooth_floors(cells, deep)
    col = merge_boxes(cells, deep)
    if name.startswith('city_'):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import collide_merge  # 2026-12-23 (miasto-plynnosc): the same solid in about half the boxes
    # R07: hand pieces over the meshes' boxes (the pawnshop's stair ramp: steps of 0.6 read as a wall to a Humanoid)
    for c in spec.get('add', ()):
        col.append(c(deep) if callable(c) else c)
    if name.startswith('city_'):
        # 2026-12-24: exact where a figure gets to, roofs and spires in few boxes; 2026-12-25: `exact` {x0, x1, y0, y1}, a
        # part of the model that keeps its steps (loosened, the plaza's north flight was a wall)
        part = spec.get('exact')
        keep = [c for c in col if part and part[0] <= c['x'][0] and c['x'][1] <= part[1] and part[2] <= c['y'][0]
                and c['y'][1] <= part[3]]
        rest = [c for c in col if c not in keep]
        col = (collide_merge.merge if name in collide_merge.EXACT else collide_merge.loosen)(rest)
        col += collide_merge.merge(keep) if keep else []
    col = keep_open(col, spec.get('open', ()), name)
    if spec.get('handmade'):  # R40: solids by hand in place of the columns (a round model)
        col = spec['handmade']()

    # the ground grid (nodes at 2 mod 4, over the whole model and a step round it; the spec's `step` a finer one)
    step = spec.get('step', STEP)
    reach = 1.5 * step / STEP

    def node(v, up):
        f = math.ceil if up else math.floor
        return f((v - 2) / step) * step + 2

    gx0, gx1 = node(lo[0] - 2, False), node(hi[0] + 2, True)
    gy0, gy1 = node(lo[1] - 2, False), node(hi[1] + 2, True)

    def sample(x, y):
        g = ground_top(gbvh, x, y, top, deep, gfn)
        runs = standing([(b, min(t, cap)) for b, t in column(bvh, x, y, top, deep) if b <= cap], g, deep)
        f = floor_of(runs, deep, cap)
        vals = [v for v in (g, (f - 0.6) if f is not None else None) if v is not None]
        if not vals:
            return None
        if g is not None and spec.get('under') is not None:
            return max(min(vals), g - spec['under'])  # R07: a stone lying on the art's ground keeps the terrain close
        return min(vals)

    clip = spec.get('ground')  # the grid only inside { x0, y0, x1, y1 } (the plan comes back over `blend` past it)
    if clip:
        gx0, gy0 = max(gx0, node(clip[0], True)), max(gy0, node(clip[1], True))
        gx1, gy1 = min(gx1, node(clip[2], False)), min(gy1, node(clip[3], False))
    nx = int(round((gx1 - gx0) / step)) + 1
    ny = int(round((gy1 - gy0) / step)) + 1
    h = []
    for j in range(ny):
        for i in range(nx):
            x, y = gx0 + i * step, gy0 + j * step
            vals = [v for v in (sample(x + dx, y + dy) for dx in (-reach, 0, reach) for dy in (-reach, 0, reach))
                    if v is not None]
            v = min(vals) if vals else NONE
            v = spec.get('groundat', {}).get((x, y), v)  # nodes set by hand
            h.append(min(v, spec['groundtop'](x, y)) if vals and 'groundtop' in spec else v)
    grid = {'x0': gx0, 'y0': gy0, 'step': step, 'nx': nx, 'ny': ny, 'h': h}

    if GLB:
        export(objs, name, os.path.join(GLB, name + '.glb'))
    info = {
        'art': spec['label'],
        'source': 'the art\'s %s' % spec['glb'],
        'box': (lo, hi),
        'hide': hide,
        'interior': spec.get('interior'),
        'colors': colors,
        'transparent': spec.get('transparent', {}),
        'grid': grid,
        'core': spec['core'],
        'collide': col,
        'lights': spec['lights'],
        'npcs': spec.get('npcs', {}),
        'sign': spec['sign'],
        'arrive': spec['arrive'],
        'extra': spec.get('extra', []),
    }
    write_data(name, info)
    print('MODEL', name, 'boxes', len(col), 'grid', nx, 'x', ny, 'deep', deep, 'tris',
          sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons), 'lights', len(spec['lights']))
    if PREVIEW:
        preview(name, cells, grid, spec, (i0, j0, i1, j1))


def preview(name, cells, grid, spec, rng):
    """A top-down PNG: collision tops (grey), floors, the ground grid (dots), core rects, NPCs, sign, arrival."""
    from PIL import Image, ImageDraw
    i0, j0, i1, j1 = rng
    S = 6
    step = grid['step']
    gx0, gy0 = grid['x0'] - step, grid['y0'] - step
    gx1, gy1 = grid['x0'] + grid['nx'] * step, grid['y0'] + grid['ny'] * step
    W, H = int((gx1 - gx0) * S), int((gy1 - gy0) * S)
    img = Image.new('RGB', (W, H), (20, 30, 20))
    d = ImageDraw.Draw(img)

    def px(x, y):
        return ((x - gx0) * S, (gy1 - y) * S)  # Blender -Y (the front) at the bottom

    tops = [t for runs in cells.values() for b, t in runs]
    lo_t, hi_t = (min(tops), max(tops)) if tops else (0, 1)
    for (i, j), runs in cells.items():
        t = max(r[1] for r in runs)
        v = int(60 + 190 * (t - lo_t) / (hi_t - lo_t + 1e-9))
        band = (int(t // 1) % 2) * 25
        a, b = px(i * CELL, (j + 1) * CELL), px((i + 1) * CELL, j * CELL)
        d.rectangle([a, b], fill=(v, max(0, v - band), v))
    for j in range(grid['ny']):
        for i in range(grid['nx']):
            hv = grid['h'][j * grid['nx'] + i]
            x, y = px(grid['x0'] + i * step, grid['y0'] + j * step)
            c = (255, 0, 0) if hv == NONE else (0, 160, 255)
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=c)
            if hv != NONE:
                d.text((x + 3, y - 5), '%.0f' % hv, fill=(120, 200, 255))
    for r in spec['core']:
        d.rectangle([px(r[0], r[3]), px(r[2], r[1])], outline=(0, 255, 255), width=2)
    for k, n in spec.get('npcs', {}).items():
        x, y = px(n[0][0], n[0][1])
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(0, 255, 0))
        d.text((x + 6, y), k, fill=(0, 255, 0))
    for key, c in (('sign', (255, 200, 0)), ('arrive', (255, 0, 255))):
        x, y = px(spec[key][0], spec[key][1])
        d.rectangle([x - 5, y - 5, x + 5, y + 5], fill=c)
    os.makedirs(PREVIEW, exist_ok=True)
    img.save(os.path.join(PREVIEW, name + '.png'))



WARM, FIRE = '#FFBA6E', '#FF9650'


def point(p, r, b, c=WARM):
    return {'kind': 'point', 'p': p, 'range': r, 'brightness': b, 'color': c}


# Coordinates: Blender units (x right, y back, z up, front -Y), from each art's WPISY.md (GLB/glTF points there were
# turned back: glTF (x, y, z) = Blender (x, -z, y)). `cap`: the highest collision (walls stop there, roofs and upper
# floors stay out); `core`: footprint rects { x0, y0, x1, y1 }; `npcs`: id -> (feet, point looked at). R15 audit
# (2026-12-22): the banker, the warrior's, mage's and hunter's vendors, the healer and the miller's widow 0.5-1 further
# off the counters and walls (a body's width clear, tests/townmodels).
SPECS = {
    'city_tavern_01': {
        'label': 'miasto.karczma v2', 'glb': 'v02.glb', 'hide': ['trawa', 'ziemia', 'skala'], 'cap': 14,
        # 2026-12-28: the front door (4 wide): its frame, a leaf and the sill left 2 studs to go through
        'open': [(-1.9, -9.0, 1.9, -5.0, 0.0)],
        'ground': (-22, -30, 22, 22),
        # R29: the art's hill behind the inn rose over the garden there: the ground falls to the street's level instead
        'cut': [(-30.0, 16.8, 30.0, 30.0)],  # ... and the wall that held it (its back was never modelled) goes
        'groundtop': lambda x, y: -3.0 if y >= 22 else (-1.0 if x >= 22 else 0.4) if y >= 14 else 99.0,
        'interior': ((-13, -6.5, -1, 13, 12.5, 18), ['dach_']),
        'lights': [point((10.0, 1.5, 2.6), 20, 2.5, FIRE), point((-3.5, -1.6, 7.5), 18, 2), point((3.5, 1.4, 7.5), 18, 2),
                   point((-6.4, 4.1, 5.0), 12, 2), point((0, -8.7, 5.4), 16, 2), point((0, -22.5, -0.9), 16, 2),
                   point((2.25, -14.45, 8.5), 14, 2)],
        'npcs': {'innkeeper': ((-6.4, 6.4, 0), (-6.4, 0))},
        'core': [(-19.5, -14.5, 19.5, 19.5), (-4.5, -23.5, 4.5, -14.5)],
        'sign': (6.5, -25.0, -7.2), 'arrive': (0, -27.0, -7.2),
    },
    'city_alchemy_01': {
        'label': 'miasto.dom-alchemikow v4', 'glb': 'v04.glb', 'hide': ['alch_trawa', 'alch_ziemia'], 'cap': 20,
        'ground': (-60, -34, 43, 60),
        'interior': ((-19.2, -14.2, 5, 19.2, 14.2, 23), ['dach_']),
        'transparent': {'alch_szklo_ciemne': 0.3, 'alch_woda': 0.3},
        'lights': [point((0, 0.2, 12.5), 20, 2, '#4CCB72'), point((-15.8, 0.6, 10.0), 14, 1.5, '#FFB35C'),
                   point((2.6, 10.2, 11.0), 14, 1.5, '#FFB35C'), point((-15.9, 10.2, 7.8), 12, 1.5, '#FF8A3A'),
                   point((14.4, -0.9, 10.2), 12, 1.5, '#8A66F0'), point((0, 0.2, 7.4), 10, 1.5, '#FF7A30'),
                   point((24.2, -17.4, 41.9), 26, 2, '#FFB35C'), point((12.6, -7.4, 7.5), 8, 1.2, '#36CFC0')],
        'npcs': {'alchemist': ((-17.0, 0.6, 6.0), (0, 0.6)),
                 'alchemist_distiller': ((2.6, 12.6, 6.0), (2.6, 0)),
                 'alchemist_transmuter': ((17.0, -0.9, 6.0), (0, -0.9))},
        'core': [(-41, -23, 41, 21), (-6, -33, 6, -23)],
        'sign': (8.0, -34.5, 0), 'arrive': (0, -36.0, 0),
    },
    'city_archery_01': {
        'label': 'miasto.strzelnica v6', 'glb': 'v06.glb',
        # 2026-12-17 (owner: the tree stands in the air): the terrace's top stays a mesh; as terrain it sank into a
        # pit between the terrace walls (the city terrain cannot hold a 15-stud step), the roots and stairs over it
        'hide': ['strzelnica_teren_grass', 'strzelnica_teren_earth'],
        'cap': 40, 'ground': (-60, -38, 43, 30),
        'lights': [point((-4.6, -27.3, 8.4), 16, 1.8), point((4.6, -27.3, 8.4), 16, 1.8), point((20.2, -7.7, 4.2), 14, 1.8),
                   point((-9.1, -9.7, 3.1), 14, 1.8), point((-19.9, -16.5, 0.1), 16, 1.8),
                   point((13.9, 8.8, 29.7), 16, 1.8)],
        'npcs': {'vendor_hunter': ((25.0, -2.2, 0), (25.0, -10.0))},
        'core': [(-11.5, -30.5, 42.5, 26.5), (-41, -24.5, -11.5, 19.5), (-3.6, -36.2, 3.6, -30.5)],
        'sign': (6.5, -38.0, -4.6), 'arrive': (0, -40.0, -4.6),
    },
    'city_magespire_01': {
        'label': 'miasto.iglica-maga v2', 'glb': 'v02.glb', 'hide': [], 'cap': 16,
        'transparent': {'teren_water': 0.3, 'teren_crystal': 0.2, 'teren_crystal_dark': 0.2,
                        'fx_beam_beam_glow': 0.5, 'fx_beam_beam_haze': 0.6},
        'lights': [point((18.9 * math.cos(math.radians(a)), 18.9 * math.sin(math.radians(a)), 10.3), 20, 2.2)
                   for a in (-56, -124, 28, 148)]
        + [point((0, -10.2, 9.0), 14, 2), point((0, 0, 39.8), 22, 2, '#4FC3FF')],
        'npcs': {'vendor_mage': ((3.9, -10.4, 4.5), (3.9, -20.0))},
        'core': [(-23.5, -23.5, 23.5, 23.5), (-5, -30.5, 5, -23.5)],
        'sign': (8.0, -34.0, 0), 'arrive': (0, -35.0, 0),
    },
    'city_sanctuary_01': {
        'label': 'miasto.sanktuarium v2', 'glb': 'v02.glb', 'hide': ['trawa', 'ziemia'], 'cap': 16,
        'transparent': {'woda': 0.3, 'snop': 0.75},
        'lights': [point((0, 2, 25), 32, 3), point((0, 2, 6), 14, 2), point((0, -22, 12), 16, 2), point((17.6, 17.6, 42), 12, 2),
                   point((0, 12.4, 8.5), 10, 2), point((0, -30.6, 6.6), 14, 2)],
        # R15 audit: behind the stall's counter (y -18..-16, top 6), not under its roof beams (was y -16.2), on the
        # garden's ground (3.4; the floor 4.1 had no collision under it)
        'npcs': {'vendor_cleric': ((-11.0, -14.0, 3.4), (-11.0, -25.0))},
        'core': [(-22.5, -22.0, 22.5, 22.5), (-7.5, -31.3, 7.5, -22.0)],
        'sign': (10.5, -33.0, 0), 'arrive': (0, -35.0, 0),
    },
    'city_infirmary_01': {
        'label': 'miasto.lecznica v3', 'glb': 'v03.glb', 'hide': ['trawa', 'ziemia'], 'cap': 14,
        # 2026-12-28: the garden's ground up to the gate's top step (a pit 3 deep held whoever walked out)
        'groundat': {(10, -10): -2.2, (14, -10): -2.2},
        'ground': (-27, -22, 40, 26),
        'transparent': {'woda': 0.3},
        'lights': [point((-8.0, 2.8, 5.0), 14, 1.8), point((7.8, -4.2, -0.3), 14, 2, FIRE), point((11.8, 9.5, 4.4), 16, 1.8),
                   point((0, 2.5, 19.5), 18, 0.8, '#BFF5DA'), point((12.0, -17.8, -2.3), 16, 2),
                   point((20.8, -9.1, 9.5), 12, 1.5)],
        'npcs': {'healer': ((-5.0, 2.2, 0), (-5.0, -5.0))},
        'core': [(-24.5, -10.5, 21.5, 23.5), (9.5, -17.5, 14.5, -10.5)],
        'sign': (17.5, -19.0, -7.3), 'arrive': (12.0, -21.5, -7.3),
    },
    'city_wartable_01': {
        'label': 'miasto.stol-wojenny v2', 'glb': 'v02.glb', 'hide': [], 'cap': 14,
        # R29: it stands on the flat Rynek: no mound of paving round the platform, its own boxes carry the player
        # (the added one is the stairs' last step, which the mound stood in for)
        'groundfn': lambda x, y: 0.0, 'add': [box((-3.5, 4.5), (-5.5, -4.5), (-8, 3))],
        'lights': [point((-8.0, -2.3, 9.0), 20, 2.2), point((3.8, -7.5, 6.3), 14, 1.2), point((2.9, 2.15, 7.9), 10, 0.9)],
        'npcs': {'captain': ((0, 3.6, 4.0), (0, -8.0))},
        'core': [(-10.5, -4.5, 10.5, 9.5), (-4.5, -8.6, 4.5, -4.5)],
        'sign': (6.5, -10.0, 0), 'arrive': (0, -11.0, 0),
    },
    'city_magecircle_01': {
        'label': 'miasto.krag-maga v2', 'glb': 'v02.glb', 'hide': ['teren_grass', 'teren_earth'], 'cap': 14,
        'ground': (-20, -24, 20, 16),
        'lights': [point((-9.0, -7.0, 8.1), 20, 2.2, '#FFA05A'), point((9.0, -7.0, 8.1), 20, 2.2, '#FFA05A'),
                   point((0, -18.0, 2.6), 14, 1.6), point((0, 0, 5.6), 14, 0.8, '#7A6CFF')],
        'core': [(-12.5, -12.5, 12.5, 12.5), (-3.6, -18.5, 3.6, -12.5)],
        'sign': (5.5, -20.0, 0), 'arrive': (0, -21.0, 0),
    },
    # 2026-12-16, round miasto-R04 (owner 100/100). The Square of the Four Paths: its grass skirt (r 30..52) is not
    # in the GLB, so the ground there is the art's own `gout` fitted to the site (plac_ground below); the slabs past
    # the east and north exit stairs are cut (east: the upper town's edge; north: the hill would grow too wide).
    'city_pathsquare_01': {
        # miasto R30: v5, the plinth a third taller with four fire bowls; a light by each southern bowl
        # R34: v6, the four heroes and their plinth half as tall again; a light at the northern bowls for the knight
        'label': 'miasto.plac-sciezek v7', 'glb': 'v07b.glb', 'hide': ['skala'], 'cap': 14,
        'cut': [(39.0, -12.0, 60.0, 14.0), (-12.0, 38.5, 8.0, 60.0)],
        # 2026-12-25 (owner: no way down met the ground): each way's ground under its own slabs, `step` 2 for the steps
        'ground': (-54, -68, 46, 54), 'step': 2.0, 'under': 0.05,
        'exact': (-8.0, 8.0, 26.0, 42.0),
        'groundfn': lambda x, y: plac_ground(x, y),
        'transparent': {'woda': 0.3, 'woda_spad': 0.6},
        'lights': [point((9.62, -9.62, 20.0), 32, 1.8), point((-9.62, -9.62, 20.0), 32, 1.8), point((-7.07, -29.0, 6.94), 20, 2.2), point((7.07, -29.0, 6.94), 20, 2.2),
                   point((0.0, 10.5, 20.0), 30, 1.6), point((-28.6, -7.0, 2.61), 16, 1.6),
                   point((-5.47, 28.2, 6.94), 20, 2.2)],
        # the footprint is the fountain and the Great Stairs only: the paving round the fountain is a square to walk
        # on (TownTerrain.isOpen, TownPlaces: the escort's way up, a /tp arrival)
        'core': [(-14, -14, 14, 14), (-11, -66, 6, -31)],
        'sign': (-42.0, 10.0, 0), 'arrive': (-24.0, 0, 0),
    },
    # The Board under the Antlers (miasto.tablica v2): the whole place with Huntmaster Dalibor's spot, 1:1. Its front
    # (the notes, the lanterns, the steps) faces Blender +Y, so the placement turns it (rot 0 faces the board south).
    'city_huntboard_01': {
        'label': 'miasto.tablica v3', 'glb': 'v03.glb', 'hide': [], 'cap': 9,
        'nocollide': ('kosc', 'gont', 'skora', 'trawa', 'pinezka', 'pieczec', 'rog', 'zloto'),
        'lights': [point((-5.15, 2.15, 8.05), 16, 1.4), point((5.15, 2.15, 8.05), 16, 1.4)],
        'npcs': {'questboard': ((0, 1.0, 1.5), (0, 8.0)), 'huntmaster': ((-12.0, 4.0, -0.61), (-8.0, 14.0))},
        'core': [(-6.5, -4.5, 6.5, 5.5), (-21.5, -0.5, -6.5, 8.5)],
        'sign': (8.0, 7.5, 0), 'arrive': (0, 9.0, 0),
    },
    # The Ring of the Waystones (miasto.krag-kamieni v2): Teodor on the dais behind the altar, its stairs to the road;
    # R31: v3 stands free on the flat Rynek (v2 was cut into a slope: a mound of paving with boulders behind it)
    'city_waystones_01': {
        'label': 'miasto.krag-kamieni v3', 'glb': 'v03.glb', 'hide': [], 'cap': 14,
        'groundfn': lambda x, y: 0.0,
        'nocollide': ('runa', 'kanal', 'znak', 'porost', 'rowek'),
        'handmade': waystones_collide,
        'transparent': {'runa': 0.35, 'runa_zew': 0.4, 'kanal': 0.5},
        'lights': [point((-5.9, -15.2, 6.0), 16, 1.4), point((5.9, -15.2, 6.0), 16, 1.4),
                   point((0, -0.6, 7.2), 18, 1.0, '#7FB8FF')],
        # Teodor faces the East Gate and its arrivals over the altar (tests/npcplates)
        'npcs': {'portalmaster': ((0, 2.0, 2.8), (9.0, -4.0))},
        'core': [(-14.5, -13.5, 13.5, 15.5), (-6.5, -16.6, 6.5, -13.5)],
        'sign': (8.5, -18.5, 0), 'arrive': (0, -19.5, 0),
    },
    # 2026-12-16, round miasto-R05 (owner accepted): geometry only, no placement yet (the new city layout puts them).
    # The Cloth Hall (miasto.sukiennice vB03): the long axis along Blender X, the west portal (-X) to the spawn. The
    # market round it falls east (the art's `gz`, sukiennice_ground). The roof stays over the nave except its outer
    # skin: `dach__` / `dach_gont` / `dach_listwy` go while the player is inside (the top camera has no collider to
    # pull in front of there), `dach_strop` (the boarded underside, faces down) and the spires stay (WPISY).
    'city_clothhall_01': {
        'label': 'miasto.sukiennice vB03', 'glb': 'vB03.glb', 'hide': [], 'cap': 14,
        'ground': (-48, -34, 54, 34),
        'groundfn': lambda x, y: sukiennice_ground(x, y),
        'interior': ((-37.2, -20.2, -1, 37.2, 20.2, 12), ['dach__', 'dach_gont', 'dach_listwy']),
        'nocollide': ('ciosy', 'fugi_ciosow', 'sadza', 'cien', 'markiza', 'sztandar', 'plotno', 'futra', 'gliny',
                      'owoce', 'przyprawy', 'zielenina', 'pieczec', 'kotara', 'iglica', 'wiazania'),
        # 2026-12-17 (owner: "zbyt jasno w środku Sukiennic"): the hall's lamps dimmed to 1.1, shorter reach
        'lights': [point((-39.0, 0, 7.8), 16, 1.4), point((-20.0, -15.4, 6.4), 16, 1.1),
                   point((16.0, -15.4, 6.4), 16, 1.1), point((-20.0, 15.4, 6.4), 16, 1.1), point((-12.0, 0, 10.7), 18, 1.1),
                   point((-20.0, 0, 13.0), 18, 1.1), point((20.0, 0, 13.0), 18, 1.1), point((0, 0, 46.1), 30, 2, '#FFA05A')],
        # the middle bay of both arcades: the way in between its pairs of columns, and over the balusters beside them
        'open': [(x0, y0, x1, y1, f) for y0, y1 in ((-21.0, -18.0), (18.0, 21.0))
                 for x0, x1, f in ((-2.5, 2.5, 0.0), (-8.5, -5.5, 1.5), (5.5, 8.5, 1.5))],
        # Selma on the auction dais (2.4 over the nave), facing the west portal
        'npcs': {'auctioneer': ((-12.0, 0, 2.4), (-20.0, 0))},
        'core': [(-37.2, -20.2, 37.2, 20.2), (-43.2, -5.5, -37.2, 5.5), (-5.7, -30.3, 5.7, -20.2),
                 (-5.7, 20.2, 5.7, 30.3), (37.2, -21.0, 50.2, 21.0)],
        'sign': (-45.5, 8.0, -0.9), 'arrive': (-47.0, 0, -0.9),
    },
    # The Cathedral of Dawn (miasto.swiatynia v03, variant A): street z 0 at the foot of the stairs, courtyard 9,
    # church floor 10; its slopes (no ground meshes in the GLB) from the art's `ground_z` (swiatynia_ground)
    'city_cathedral_01': {
        'label': 'miasto.swiatynia v03', 'glb': 'v03.glb', 'hide': [], 'cap': 24,
        'ground': (-36, -62, 36, 54),
        'groundfn': lambda x, y: swiatynia_ground(x, y),
        'interior': ((-12.2, -7.6, 9, 12.2, 41.5, 22), ['dach_']),
        'transparent': {'swiatynia_smuga': 0.88},
        'nocollide': ('tkanina', 'wosk', 'plomien', 'smuga', 'maswerk'),
        'lights': [point((0, 35.6, 19.0), 24, 2.2, '#FFBE6E'), point((0, 32.2, 16.2), 14, 1.5, '#FFAA5A'),
                   point((0, 6.0, 24.2), 22, 1.6, '#FFB464'), point((0, 17.5, 24.2), 22, 1.6, '#FFB464'),
                   point((-9.4, 12.0, 13.0), 16, 1.4, '#FFAA5A'), point((9.4, 12.0, 13.0), 16, 1.4, '#FFAA5A'),
                   point((0, -3.5, 16.0), 16, 1.2), point((0, -3.0, 30.0), 26, 0.8, '#96AFE6'),
                   point((0, -36.0, 9.0), 20, 1.0), point((0, -10.6, 16.0), 16, 1.0)],
        # R41: the ground well under the front terrace's slabs, it came up through them behind the stairs
        'groundtop': lambda x, y: 6.5 if -26.5 < y < -12 and abs(x) < 15 else 99.0,
        # Brother Anzelm by the lectern in the north aisle, facing the nave; the altar stays free
        'npcs': {'brother_anzelm': ((-8.5, 26.0, 10.0), (0, 26.0))},
        'core': [(-32.3, -24.0, 32.3, 45.5), (-12.0, -56.3, 12.0, -24.0)],
        'sign': (10.0, -55.0, 0), 'arrive': (0, -58.0, 0),
    },
    # The House of Companies (miasto.gildia v04b, variant B): hall floor 0, courtyard -0.3, the street -8.5 at the
    # foot of the stairs; its grass, earth and rock meshes are the city's ground
    'city_guildhall_01': {
        'label': 'miasto.gildia v04b', 'glb': 'v04b.glb', 'hide': ['trawa', 'ziemia', 'skala'], 'cap': 13,
        'ground': (-36, -50, 34, 35),
        'interior': ((-13.4, -16.6, -1, 13.4, 16.6, 10), ['dach_']),
        'nocollide': ('choragiew', 'kosc', 'zeby', 'papier', 'pieczec', 'atrament', 'cyna', 'skora', 'dywan'),
        'lights': [point((0, -41.8, -2.0), 18, 2), point((0, 12.8, 2.8), 20, 2.5, FIRE), point((9.3, -11.0, 6.0), 10, 2),
                   point((0, -4.2, 7.2), 18, 2), point((0, 3.6, 7.2), 18, 2), point((0, -21.5, 8.5), 20, 2),
                   point((0, -29.0, 4.7), 16, 2, FIRE)],
        # Guildmaster Varek behind the clerk's desk, facing the desk and the door
        'npcs': {'guildmaster': ((8.3, -10.0, 0), (8.3, -20.0))},
        'core': [(-20.8, -31.5, 20.8, 23.3), (-6.2, -42.5, 6.2, -31.5)],
        'sign': (7.0, -44.0, -8.5), 'arrive': (0, -46.0, -8.5),
    },
    # 2026-12-17, round miasto-R07 (owner 100/100): geometry only, the plan (docs/miasto/tools/plan.py) places them.
    # The Town Hall with the Treasury (miasto.ratusz vA2): hall floor 0, the market -3 round its plinth (its cobbles
    # are only in the render), five steps of 0.6 up to the arcade (a ramp under them). `dach_` (the upper floor, its
    # gables, the roof and the hall's ceiling) go while the player is inside; the belfry (`wieza_`) stays. Lights dim
    # inside (the owner: the Cloth Hall's interior too bright; WPISY's values). The banker behind the counter's
    # middle window, facing the door (WPISY's second spot: the hall is the bank).
    'city_townhall_01': {
        'label': 'miasto.ratusz v4', 'glb': 'v4.glb', 'hide': [], 'cap': 14,
        'ground': (-26, -28, 44, 26),
        'groundfn': lambda x, y: -3.0, 'under': 0.3, 'walls': True,
        'interior': ((-18.2, -8.2, -1, 18.2, 19.6, 12), ['dach_']),
        'add': [lambda deep: ramp((-11.0, 11.0), (-19.5, -15.0), (-3.0, 0), deep),
                lambda deep: ramp((24.3, 31.2), (-17.0, -12.5), (-3.0, 0), deep)],
        'lights': [point((27.75, -6.5, 8.2), 20, 1.9),
                   point((0, -20.1, 1.6), 18, 2), point((18.9, 6.5, 7.0), 18, 2),
                   point((0, -1.5, 8.5), 16, 1.4), point((0, 8.4, 8.3), 16, 1.4), point((0, -12.0, 9.0), 16, 1.6),
                   point((0, -10.9, 47.4), 30, 2.2), point((0, 15.6, 4.6), 10, 1.2, FIRE)],
        'npcs': {'banker': ((0, 5.6, 0), (0, -8.0))},
        'core': [(-19.0, -15.6, 19.6, 19.6), (-11.6, -21.0, 11.6, -15.6),
                 (19.6, -12.8, 38.0, 1.8), (22.6, -18.1, 32.9, -12.8)],
        'sign': (16.5, -22.5, -3.0), 'arrive': (0, -23.5, -3.0),
    },
    # The Stable under the Horseshoe (miasto.stajnia vA4): the hall, its yard (front, -Y) and the paddock (+X) on one
    # level z 0; its earth mesh is the city's ground. The hay bales are Fabric but solid (`solid`); the horses too.
    # Interior lights a little under WPISY's (2.2 / 2 in the aisle: the owner finds the interiors too bright).
    'city_stable_01': {
        'label': 'miasto.stajnia vA4', 'glb': 'vA4.glb', 'hide': ['ziemia'], 'cap': 12,
        'ground': (-24, -16, 22, 18),
        'groundfn': lambda x, y: 0.0, 'under': 0.3, 'walls': True,
        'solid': ('sloma', 'sznurek'),
        'interior': ((-15.2, -1.2, -1, 6.2, 12.2, 12), ['dach_']),
        'lights': [point((-7.9, -2.35, 7.2), 14, 1.5), point((-1.1, -2.35, 7.2), 14, 1.5),
                   point((-4.5, 2.6, 6.6), 14, 1.6), point((0.25, 2.6, 6.6), 14, 1.5),
                   point((-2.9, -1.95, 11.6), 14, 1.5), point((7.2, -8.6, 4.6), 12, 1.4)],
        'npcs': {'stablemaster': ((-2.2, -5.4, 0), (-2.2, -14.0)), 'trainer': ((1.8, -7.0, 0), (1.8, -15.0))},
        'core': [(-18.2, -9.8, 17.0, 12.8)],
        'sign': (-11.5, -12.0, 0), 'arrive': (-3.0, -12.5, 0),
    },
    # Skupiec Bertold's Pawnshop (miasto.lombard vA2, the Crooked House): the street z 0 before it, porch and shop
    # floor 2.4, three steps of 0.6 to the porch (a ramp under them, WPISY), `dach_` (the upper floors and the roof)
    # hidden inside. Bertold (the fence) at the top of the steps before the door, facing the street.
    'city_pawnshop_01': {
        'label': 'miasto.lombard vA2', 'glb': 'vA2.glb', 'hide': [], 'cap': 12.5,
        'ground': (-15, -19, 15, 13),
        'groundfn': lambda x, y: 0.0, 'under': 0.3, 'walls': True,
        'interior': ((-6.8, -7.2, 1.5, 6.8, 8.2, 11.9), ['dach_']),
        # the art's band of old plaster on the front wall runs on across the doorway at knee height: cut out there
        'trim': [('lomb_tynk_stary', -4.15, -7.1, -0.45, -6.8, 2.5, 4.0)],
        'add': [lambda deep: ramp((-4.6, 0.0), (-13.3, -10.4), (0, 2.4), deep)],
        'lights': [point((5.0, -8.2, 9.1), 16, 1.8), point((0.5, -8.1, 8.8), 16, 1.6),
                   point((-4.1, 5.0, 5.2), 8, 1.0, '#FFCC73'), point((1.6, 2.7, 8.0), 16, 1.3, '#FFAE61')],
        'npcs': {'fence': ((-2.3, -9.1, 2.4), (-2.3, -20.0))},
        # the house with its porch, the steps, and the paving's ends beside them (a cart and crates, the sign's post)
        'core': [(-10.4, -10.6, 10.2, 8.4), (-4.9, -14.4, 0.3, -10.6), (-10.4, -14.4, -6.6, -10.6),
                 (2.6, -14.4, 10.2, -10.6)],
        'sign': (6.0, -17.0, 0), 'arrive': (-2.3, -17.0, 0),
    },
    # 2026-12-17, round miasto-R08 (owner 100/100): the Mill under the Wheel (miasto.mlyn vA4). Yard and ground floor
    # z 0, the river's mirror -3.4 (the plan sets y so it meets the city's water), the house's east wall and its quay
    # at x 7 on the water, the overshot wheel (`kolo_`, origin on its axle (13.5, 0.8, 3.6), turned by the client:
    # `wheel` below) and the flume on two trestles over the river. The grid stops at the quay (the river past it is
    # the city's water); in the river the meshes stand on its bed (-4.6), so the flume and the weir float as they are.
    # No collision for the wheel, the water, the foam, the flour; the stacks of sacks are solid (WPISY). The yard's
    # earth is the city's ground. Hanna (miller_widow) on the porch by the door, facing the yard.
    'city_watermill_01': {
        'label': 'miasto.mlyn vA4', 'glb': 'vA4.glb', 'hide': ['ziemia'], 'cap': 10,
        'ground': (-16, -18, 7.5, 18),
        'groundfn': lambda x, y: 0.0 if x <= 7.6 else -4.6, 'under': 0.3, 'walls': True,
        'solid': ('worki',),
        'nocollide': ('kolo_', 'woda', 'piana', 'maka', 'wycieraczka', 'ziarno', 'chleb', 'swiatlo', 'zloto'),
        'transparent': {'woda': 0.3, 'woda_strumien': 0.3, 'woda_strumien_brzeg': 0.3, 'woda_spieniona': 0.3},
        'interior': ((-9.0, -5.0, -1, 7.0, 7.0, 9.0), ['dach_']),
        # WPISY A2/A3: the lanterns by the door, on the porch, on the wheel's pier and under the shed at the back; the
        # three hanging lanterns inside a little under WPISY's 2 (the owner finds the interiors too bright)
        'lights': [point((-4.7, -6.35, 5.6), 14, 1.5), point((1.4, -7.6, 5.6), 14, 1.6),
                   point((16.9, -0.2, 3.8), 14, 1.5), point((-1.0, -1.6, 8.05), 14, 1.6),
                   point((-4.5, 3.4, 8.05), 14, 1.6), point((-1.1, 3.8, 8.05), 14, 1.6),
                   point((-2.7, 10.45, 4.6), 12, 1.4)],
        'npcs': {'miller_widow': ((-1.0, -6.9, 0.55), (-1.0, -14.0))},
        # the house with the millstones by its west wall, the porch with its steps, the shed at the back
        'core': [(-10.8, -6.4, 7.0, 7.6), (-6.6, -9.6, 2.6, -6.4), (-8.8, 7.6, -2.2, 11.2)],
        'sign': (-11.5, -13.0, 0), 'arrive': (-1.8, -12.6, 0),
        'extra': ['\t-- the overshot wheel (meshes `kolo_`): its axle point, turning about Blender x (Util/TownModels)',
                  '\twheel = { p = { 13.5, 0.8, 3.6 }, r = 6.5 },'],
    },
    # 2026-12-17, round miasto-R09 (owner 100/100): the Founder's Monument (miasto.pomnik vA2), the fountain in the
    # middle of the Rynek. Its paving disc (`plyty`, r 19.3, top z 0.05) lies on the square's cobbles (z 0); the
    # lower basin r 12 (water 1.22) with its walkable rim r 11.5..13.5 (z 2.0), stairs on the four axes, the bowl,
    # the plinth and the Founder in the middle, four class statues in the water on the diagonals. Eight benches
    # (r 15.75..17.15) round the basin with a walk between them and the rim; four lanterns at r 18.5 on the
    # diagonals, two fire baskets on the rim by the main stairs (front, -Y). No collision for the water, the moss,
    # the soot streaks, the flames and the lights (WPISY: the water CanCollide false, transparency 0.35). No NPC.
    'city_monument_01': {
        'label': 'miasto.pomnik v6', 'glb': 'v6.glb', 'hide': [], 'cap': 14,
        'groundfn': lambda x, y: 0.0, 'under': 0.3,
        'nocollide': ('woda', 'sadza', 'ogien', 'swiatlo', 'plyty'),
        'transparent': {'woda_niecka': 0.35, 'woda_strugi': 0.35, 'woda_piana': 0.35},
        # WPISY A2: the lanterns light_1..4 behind the benches, the fire baskets light_5..6 by the main stairs
        'lights': [point((13.08, 13.08, 8.45), 18, 2), point((-13.08, 13.08, 8.45), 18, 2),
                   point((-13.08, -13.08, 8.45), 18, 2), point((13.08, -13.08, 8.45), 18, 2),
                   point((-4.6, -12.45, 4.2), 14, 1.6, FIRE), point((4.6, -12.45, 4.2), 14, 1.6, FIRE)]
        # v6: the four great fire bowls on the lower plinth's corners
        + [point((x, y, 17.35), 24, 2.2, FIRE) for x in (-3.11, 3.11) for y in (-3.11, 3.11)],
        # the footprint is the basin with its rim only (like the Square of the Four Paths' fountain): the stairs, the
        # walk round the rim and the benches stay part of the square
        'core': [(-13.5, -13.5, 13.5, 13.5)],
        # the four stairs (two steps of 0.66 up to the rim at 2.0, 6.4 wide): a ramp under each (a Humanoid reads
        # the steps as a wall, like the pawnshop's); the side ones turned about their own centre
        'add': [lambda deep: ramp((-3.2, 3.2), (-16.0, -13.5), (0, 2.0), deep),
                lambda deep: ramp((-3.2, 3.2), (16.0, 13.5), (0, 2.0), deep),
                lambda deep: dict(ramp((11.55, 17.95), (-1.25, 1.25), (0, 2.0), deep), yaw=90),
                lambda deep: dict(ramp((-17.95, -11.55), (-1.25, 1.25), (0, 2.0), deep), yaw=-90)],
        'sign': (12.0, -24.0, 0), 'arrive': (0, -24.0, 0),
    },
    # 2026-12-22, round miasto-R12 (owner 100/100): the Town Watch's guardhouse (miasto.wartownia v3) in place of the
    # generator's guardhouse by the Merchants' Gate. Not to be entered (the doors are shut, the bodies solid): the
    # squat tower (left, -X) with its gallery and alarm bell, the watch room with its porch, the halberd stand, the
    # wanted board, the fire basket and the lantern post before them; ground 0 (the plinth sinks to -0.5). Sergeant
    # Dobroslaw before the porch, between the fire basket and the board, facing the lane. Lights: WPISY v3.
    'city_guardhouse_01': {
        'label': 'miasto.wartownia v3', 'glb': 'v3.glb', 'hide': [], 'cap': 14,
        'ground': (-14, -12, 14, 12),
        'groundfn': lambda x, y: 0.0, 'under': 0.3, 'walls': True,
        'nocollide': ('ogien', 'zar_', 'smuga', 'papier', 'szyba', 'okna', 'sztandar', 'mech'),
        'lights': [point((9.7, -7.3, 7.6), 14, 1.5), point((-6.4, -6.4, 4.0), 14, 1.6, FIRE),
                   point((-5.7, -2.7, 21.0), 14, 1.4), point((4.75, -3.5, 7.5), 12, 1.3)],
        # the tower, the watch room and its porch, the props before them (the whole 20 x 16 plot) and the sergeant's
        # ground before it
        'core': [(-10.0, -11.0, 10.3, 8.1)],
        'npcs': {'sergeant': ((-1.5, -10.0, 0), (-1.5, -20.0))},
        'sign': (15.5, -11.0, 0), 'arrive': (4.0, -12.0, 0),
    },
    # The City Granary (miasto.spichlerz v3): a stone ground floor (x +-9, y -4..14) under two timber-framed floors,
    # the hoist's hood over the gable to the street (Blender -Y), the loading dock before the arched gate (x +-6.5,
    # y -7.2..-4, 1.3 high) with its stairs and plank ramp, the wagon, the barrels and the cat in the yard. Not to be
    # entered; its thin yard (cobbles and earth, z -0.3..0.07) lies on the ground 0. The sacks are Fabric but solid.
    # Kazimir (granary_keeper) before the dock's stairs, facing the street (WPISY v3).
    'city_granary_01': {
        'label': 'miasto.spichlerz v3', 'glb': 'v3.glb', 'hide': [], 'cap': 14,
        'ground': (-16, -21, 16, 19),
        'groundfn': lambda x, y: 0.0, 'under': 0.3, 'walls': True,
        'solid': ('spi_worki',),
        'nocollide': ('lina', 'kot', 'ziarno', 'zacieki', 'mech', 'okna', 'szyby', 'bruk', 'ziemia'),
        'lights': [point((-4.9, -5.0, 5.2), 14, 1.5), point((4.9, -5.0, 5.2), 14, 1.5),
                   point((0, -5.2, 21.5), 12, 1.2)],
        # the granary with its jetties, the loading dock, the wagon and the barrels before it (Kazimir's yard)
        'core': [(-10.5, -12.0, 10.5, 15.8)],
        'npcs': {'granary_keeper': ((3.0, -9.0, 0), (3.0, -20.0))},
        'sign': (15.0, -13.0, 0), 'arrive': (0, -14.0, 0),
    },
    # 2026-12-22, round miasto-R14 (owner 100/100): the Hourglass Scriptorium (miasto.skryptorium v3) by the Square of
    # the Four Paths: the octagonal stone tower (door shut, not to be entered) with its timber gallery, the lantern on
    # the roof and the hourglass whose sand runs up (glass Transparency 0.6), the porch with its scroll shelf before
    # it, the lectern with the open book, the lantern post and the scroll barrel in front. Ground 0 (the plinth sinks
    # to -0.5). Master Eldwin (teacher) on the free 4 x 4 before the door, the lectern on his right (WPISY v3).
    'city_scriptorium_01': {
        'label': 'miasto.skryptorium v3', 'glb': 'v3.glb', 'hide': [], 'cap': 14,
        'ground': (-12, -16, 12, 12),
        'groundfn': lambda x, y: 0.0, 'under': 0.3, 'walls': True,
        'open': [(-3.5, -7.5, 3.5, -4.0, 0.0)],  # the porch
        'nocollide': ('piasek', 'szklo', 'papier', 'smuga', 'mech', 'okna'),
        'transparent': {'skr_szklo': 0.6},
        'lights': [point((-5.4, -9.6, 6.7), 14, 1.4), point((4.85, -8.9, 2.85), 10, 1.0),
                   point((-1.15, -6.1, 3.75), 12, 1.2), point((0, 1.6, 23.0), 18, 1.2, '#FFC45A')],
        # the tower, its porch and the lectern, the lantern post and the barrel before it (Eldwin's ground)
        'core': [(-7.0, -11.5, 7.0, 8.5)],
        'npcs': {'teacher': ((-0.2, -9.0, 0), (-0.2, -20.0))},
        'sign': (11.5, -12.0, 0), 'arrive': (0, -14.0, 0),
    },
    # The Courtyard of Banners (miasto.choragwie v2) at the foot of the House of Companies: the paving (top 0.32) in a
    # U of a low wall with its eight masts and the guilds' shields, the iron hearth in the middle, the table and its
    # bench, two lantern posts at the open front (Blender -Y). Walked into; the banners, the embroidery, the mugs and
    # the flames do not collide. Guildmaster Varek before the table (WPISY v2). The ground 0.2 under the paving, so
    # the paving is a floor of its own (the player stands on it, not 0.3 in it).
    'city_guildbanners_01': {
        'label': 'miasto.choragwie v2', 'glb': 'v2.glb', 'hide': [], 'cap': 14,
        'ground': (-16, -12, 16, 12),
        'groundfn': lambda x, y: -0.2, 'under': 0.3, 'walls': True,
        'nocollide': ('cyna', 'glina', 'chleb', 'sadza', 'mech', 'haft', 'sukno', 'ogien', 'zar_'),
        'lights': [point((-11.6, -7.6, 6.9), 14, 1.4), point((11.6, -7.6, 6.9), 14, 1.4),
                   point((-11.6, 0.75, 4.55), 10, 1.0), point((11.6, 0.75, 4.55), 10, 1.0),
                   point((0, 1.0, 4.0), 16, 1.6, FIRE)],
        'core': [(-13.0, -9.0, 13.0, 9.0)],
        # Varek 1.1 further out than WPISY's (5.4, -6.7): a body's width off the table top's edge (y -6.15)
        'npcs': {'guildmaster': ((5.4, -7.8, 0.32), (5.4, -20.0))},
        'sign': (17.0, -10.0, 0), 'arrive': (0, -12.0, 0),
    },
    # The Well of Mist (miasto.kapliczka-niepamieci v3) across the Rynek from the Ring of the Waystones: the round
    # paving (r 4.05) with its step south, the well with its faint water, the wall and the hooded Guardian of Oblivion
    # pouring mist from an urn, two leaning menhirs; the mist (`mgla`, Transparency 0.65, no shadow, no collision) in a
    # ring round it. Ignacy (oblivion_monk) on the step before the well (WPISY v3), one faint cold light.
    'city_oblivionshrine_01': {
        'label': 'miasto.kapliczka-niepamieci v3', 'glb': 'v3.glb', 'hide': [], 'cap': 12,
        'ground': (-10, -10, 10, 10),
        'groundfn': lambda x, y: 0.0, 'under': 0.3, 'walls': True,
        'nocollide': ('mgla', 'poswiata', 'wosk', 'knoty', 'wianki', 'kwiaty', 'mech', 'porosty', 'sadza'),
        'transparent': {'mgla': 0.65},
        'lights': [point((0, -0.55, 1.4), 10, 0.5, '#8FA8C8')],
        'core': [(-5.4, -6.7, 5.7, 5.4)],
        'npcs': {'oblivion_monk': ((0, -4.6, 0.15), (0, -20.0))},
        'sign': (10.0, -7.5, 0), 'arrive': (0, -9.0, 0),
    },
    # 2026-12-22, round miasto-R15 (owner 82): the Wagon Station (miasto.stacja-wozow v3, the Wagon Gate) beside the
    # Stable under the Horseshoe: the drive-through gate (four stone pillars, the tiled roof, the wagon coming out),
    # the loading ramp annex (Blender +X) and the hay annex (-X), the signpost with its lantern, the timetable board,
    # the trough and the haystack before it. Ground 0 (the cobbles and the mud sink to -0.4). The tarp, the sacks, the
    # ropes and the hay bales are Fabric (no collision); the haystack stands. 0 PointLights in the art: the three Neon
    # lanterns (the signpost, the right pillar's cap, under the gate's beam) get the game's lights. Zoran
    # (stablemaster) on the 4 x 4 plates before the ramp (WPISY v3), the passage stays open.
    'city_wagonstation_01': {
        'label': 'miasto.stacja-wozow v3', 'glb': 'v3.glb', 'hide': [], 'cap': 12,
        'ground': (-18, -16, 18, 16),
        'groundfn': lambda x, y: 0.0, 'under': 0.3, 'walls': True,
        'solid': ('woz_sloma_stog',),
        'nocollide': ('bloto', 'mech', 'napis', 'farba', 'woda', 'swiatlo'),
        'lights': [point((14.15, -8.47, 9.8), 14, 1.4), point((4.7, -5.85, 4.1), 10, 1.0),
                   point((0.7, -5.1, 8.5), 14, 1.4)],
        # the gate, both annexes, the signpost, the trough and the haystack (Zoran's yard)
        'core': [(-16.7, -14.4, 16.6, 14.4)],
        # Zoran 0.7 further out than WPISY's (8.0, -8.9): a body's width off the ramp's foot (y -7)
        'npcs': {'stablemaster': ((8.0, -9.6, 0), (8.0, -20.0))},
        'sign': (-12.0, -16.0, 0), 'arrive': (4.0, -17.0, 0),
    },
    # 2026-12-22, round miasto-R16 (owner 100): the Trial Yard (miasto.plac-proby v5) of the warriors by the Courtyard of
    # the Iron Oath: the gate between two stone pillars and two watch turrets (Blender -Y, 10.6 wide), the octagonal
    # duel platform (2.2 high, four steps), the obstacle track (-X: hurdles, stumps, the ditch with its beam, the
    # climbing wall), the charge lane with four quintains (+X), eight straw dummies, the stands and the palisade at the
    # back. An open yard, walked all over. The sand is the floor 0 (hand boxes: the city's ground lies 0.3 under it, so
    # neither shows through the other); the platform and its steps are hand pieces too (the 0.5 grid gives 2.0 and
    # stairs a Humanoid reads as walls). The straw, the banners, the ropes, the shields and the helmets do not
    # collide. Lights: the two fire baskets by the platform's steps (WPISY v5). No NPC.
    'city_trainingyard_01': {
        'label': 'miasto.plac-proby v5', 'glb': 'v5.glb', 'hide': [], 'cap': 12,
        'ground': (-26, -24, 26, 24),
        'groundfn': lambda x, y: -0.8 if -21.0 < x < -16.0 and -1.5 < y < 11.5 else -0.3, 'under': 0, 'walls': True,
        'nocollide': ('sloma', 'stal', 'sztandar', 'tarcza', 'ogien', 'zar_', 'zaciek', 'fuga', 'zloto', 'metal',
                      'piasek', 'ziemia', 'plyty', 'bloto'),
        'lights': [point((-5.6, -7.47, 5.2), 16, 1.6, FIRE), point((5.6, -7.47, 5.2), 16, 1.6, FIRE)],
        'core': [(-25.0, -23.4, 25.0, 24.4)],
        'add': [
            # the yard's floor (0) round the ditch (x -19.6..-17.4, y -1..11), the ditch's bottom (-0.6)
            lambda deep: box((-24.5, 24.5), (-22.0, -1.0), (deep, 0)),
            lambda deep: box((-24.5, 24.5), (11.0, 22.0), (deep, 0)),
            lambda deep: box((-24.5, -19.6), (-1.0, 11.0), (deep, 0)),
            lambda deep: box((-17.4, 24.5), (-1.0, 11.0), (deep, 0)),
            lambda deep: box((-19.6, -17.4), (-1.0, 11.0), (deep, -0.6)),
            # the duel platform: the octagon (its middle (0, 4.6), 17.74 between the walls) as four turned boxes
            *[(lambda yaw: lambda deep: box((-3.68, 3.68), (4.6 - 8.87, 4.6 + 8.87), (deep, 2.25), yaw))(a)
              for a in (0, 45, 90, 135)],
            # its steps (y -8.07..-4.6, 0.45 each): a ramp over their noses
            lambda deep: ramp((-3.3, 3.3), (-9.07, -4.57), (0, 2.25), deep),
        ],
        'sign': (12.0, -27.5, -0.1), 'arrive': (0, -27.5, -0.1),
    },
}

# The Champions' Square (miasto.sala-chwaly vA3, the Exedra; square() adds its Hall of Fame): the plaza 0.8 over the
# street (0) on two low steps, the colonnade's half ring round the Champions' Fire (0, -2.5), the two board aediculae
# at the entrance. Collision from the meshes (plinths, columns, back wall, aediculae, the fire's drum and steps);
# the flames and the pennants do not collide. No NPC (WPISY's optional herald spot: (0, -9.6, 0.8)).
SQUARE_SPEC = {
    'label': 'miasto.sala-chwaly vA3', 'glb': 'vA3.glb', 'hide': [], 'cap': 15,
    'ground': (-32, -28, 32, 28),
    'groundfn': lambda x, y: 0.0, 'under': 0.3, 'walls': True,
    'nocollide': ('ogien', 'zar'),
    'lights': [point((0, -2.5, 10.5), 36, 2.5, '#FF9E52'), point((-15.8, -20.8, 9.2), 16, 1.3, '#FFB46B'),
               point((-15.8, -14.4, 9.2), 16, 1.3, '#FFB46B'), point((15.8, -20.8, 9.2), 16, 1.3, '#FFB46B'),
               point((15.8, -14.4, 9.2), 16, 1.3, '#FFB46B')],
    'core': [(-27.0, -22.3, 27.0, 5.0), (-25.6, 5.0, 25.6, 14.0), (-20.6, 14.0, 20.6, 20.0), (-13.6, 20.0, 13.6, 23.6)],
    'sign': (10.5, -24.0, 0), 'arrive': (0, -23.5, 0),
}


def sukiennice_ground(x, y):
    """miasto.sukiennice build.py `gz`: the market falls ~7 studs west to east, a little to the south."""
    return -0.8 - 7.0 * (x + 48.0) / 96.0 + 0.03 * y + 0.22 * math.sin(0.13 * x + 0.8 * math.sin(0.09 * y))


def swiatynia_ground(x, y):
    """miasto.swiatynia build.py `ground_z` without its fbm noise (under a stud, finer than the terrain's voxel):
    the courtyard level behind the retaining wall (y -24) rising to ~12 behind the apse, the sides falling away;
    in front, the slope down to the street (z 0) at the foot of the stairs."""
    yw, court, stw = -24.0, 9.0, 8.0

    def sm(t):
        t = min(1.0, max(0.0, t))
        return t * t * (3 - 2 * t)

    if y >= yw:
        z = court - 0.12 + sm((y - 34) / 18) * 3.2 + sm((abs(x) - 24) / 10) * 1.2 - sm((abs(x) - 31) / 6) * 4.0
        if -21.0 <= x <= 21.0 and -17.5 <= y <= 46.0:
            z = min(z, court - 0.12)  # under the church and its paving band
        return z
    d = yw - y
    z = max(0.0, 3.4 - d * 0.17)
    side = sm((abs(x) - (stw + 4)) / 9)
    z += side * 3.0 * sm(1 - d / 16)
    z *= sm((abs(x) - stw - 1.0) / 4.0)
    return max(0.0, z)


def plac_ground(x, y):
    """miasto.plac-sciezek build.py `gout` (the hill outside the plaza's wall: +4.5 north, -4.5 south at the parapet,
    about -1 east and west) from the wall (r 30) to the skirt's edge (r 52), fitted to its site in the city
    (Data/Town/models.luau, y 12.5 on the upper town): it eases to the upper town's level (PLAC_SITE) by r 52 (north)
    or r 46 (south), except down the Great Stairs, which keep the art's fall to the market. None on the stairs (their treads give
    the ground) and past the upper town's east edge (the plan's cliff and retaining walls stay)."""
    # 2026-12-24 (Studio: the Great Stairs ended in a rock gully): beside the stairs' last flight the lawn falls with
    # the steps through the gap of the terrace's retaining walls (x -10 .. 10, their line on y -61), not a 9 stud ridge
    side = abs(x + 2.5)
    if y < -60.0:
        return -10.4 if side < 13.0 else None  # 2026-12-25: under the last landing too, a step of 0.15 off it
    if y < -51.0 and side >= 6.5:
        if side < 26.0:
            low = -8.6 + (y + 51.0) * 0.2
            return low + (PLAC_SITE - low) * sstep(9.0, 26.0, side)
    r = max(math.hypot(x, y), 1e-6)
    for along, across, half, line in PLAC_WAYS:
        t, off = along(x, y), across(x, y)
        if off < half + 5.0 and line[0][0] <= t <= line[-1][0]:
            way = next(a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0]) for a, b in zip(line, line[1:]) if t <= b[0])
            rest = plac_hill(x, y, r)
            return way if rest is None else way + (rest - way) * sstep(half, half + 5.0, off)
    return plac_hill(x, y, r)


# The ways off the plaza: how far out, how far off the way's middle, its half width, the ground under it (0.2 under the
# art's slabs) out to the upper town's lawn.
PLAC_WAYS = [
    (lambda x, y: -x, lambda x, y: abs(y - 0.5), 6.5,
     [(29.0, -1.3), (31.0, -1.55), (35.0, -1.55), (36.0, -1.45), (38.0, -1.15), (41.0, -0.9), (44.0, -0.6), (47.0, -0.4), (50.0, -0.35),
      (54.0, -0.5)]),
    (lambda x, y: x, lambda x, y: abs(y - 0.5), 6.5,
     [(29.0, -1.3), (32.0, -1.7), (34.0, -2.0), (38.0, -1.85), (39.5, -1.55), (41.0, -1.5), (44.0, -1.35), (47.0, -1.05)]),
    # 2026-12-27 (owner: "no smooth way down to the ground"): off the landing the ground starts level with its slabs, as wide
    # as the road (16), and falls at a walk's slope
    (lambda x, y: y, lambda x, y: abs(x), 9.5,
     [(36.0, 5.4), (38.0, 5.7), (40.0, 5.7), (42.0, 5.25), (46.0, 3.6), (50.0, 1.6), (54.0, -0.4)]),
    (lambda x, y: y, lambda x, y: abs(x), 6.0,
     # up the seven steps to the landing over the hill, then down the lawn
     [(26.0, -0.7), (28.0, 0.2), (30.0, 1.6), (32.0, 3.1), (34.0, 4.2), (35.0, 5.0), (36.0, 5.15), (38.0, 5.45),
      (40.0, 5.4), (42.0, 4.9), (46.0, 3.2), (50.0, 1.3), (54.0, -0.4)]),
]


def plac_hill(x, y, r):
    if r < 30.0 or r > 53.0 or (abs(x + 2.5) < 8.5 and y < -28.0) or (y < 0 and x > 39.0 + 0.4 * y):
        return None
    s = y / r
    if s >= 0:
        base, k = -2.0 + 6.5 * s ** 0.8, 0.03 + 0.1 * s
    else:
        base, k = -2.0 + 2.5 * s, -0.03 + 0.16 * s
    g = base + k * (r - 30.0) + 0.6 * math.sin(x * 0.13 + 0.4) * math.cos(y * 0.11) * sstep(32.0, 40.0, r)
    if y < 0:  # the south half: the parapet's foot at the wall, the upper town again by r 46 (its retaining walls)
        w = sstep(30.0, 46.0, r) * sstep(10.0, 22.0, abs(x + 2.5))
    else:
        w = sstep(32.0 + 2.0 * s, 44.0 + 8.0 * s, r)  # 2026-12-25: no ditch round the flat sides
    return g + (PLAC_SITE - g) * w


PLAC_SITE = -0.5  # the upper town (12) under the plaza's paving (12.5)

# Kit models (Data/Kit slots), the art file each comes from (art/zespol/miasto/<thing>/)
KIT = {
    'city_streetlamp_01': 'latarnia v01_a.glb',
    'city_streetlamp_lt_01': 'lzejsze latarnia.glb',
    'common_spruce_01': 'sosny v01_a.glb',
    'common_spruce_02': 'sosny v01_b.glb',
    'common_spruceclump_01': 'sosny v01_e.glb',
    'common_deadpine_01': 'sosny v01_d.glb',
    'city_wall_02': 'mur-brama v01_a_odcinek.glb',
    # miasto R17 (2026-12-23, owner 100/100): the wall's two pieces without cross-shaped loopholes (Data/Kit "wall:segment")
    'city_wall_03': 'mur v2_a.glb',
    'city_wall_04': 'mur v2_b.glb',
    # miasto R18 (2026-12-23): the retaining walls (Data/Kit "retain:*": _01 is 22 studs long, _02 9)
    **{'city_retain_%s_%s' % (k, n): 'mur-oporowy v3_%s_%s.glb' % (pl, l)
       for k, pl in (('low', 'niski'), ('mid', 'sredni'), ('high', 'wysoki')) for n, l in (('01', '22'), ('02', '9'))},
    'city_retain_midpost_01': 'mur-oporowy v3_naroznik_sredni.glb',  # the low post has no corner in the plan
    # miasto R33 (2026-12-25): the trades' signs on the townhouses (Data/Kit "prop:shop*")
    **{'city_shopsign_%s_01' % k: 'szyldy-ulic v1_%s.glb' % pl for k, pl in
       (('beer', 'piwo'), ('anvil', 'kowadlo'), ('herbs', 'ziola'), ('antlers', 'poroze'), ('bread', 'chleb'))},
    'city_retain_highpost_01': 'mur-oporowy v3_naroznik_wysoki.glb',  # R32: the cathedral's terrace
    # miasto R22 (2026-12-23): the castle rock's buttress (Data/Kit "cliff:post"; the modules are R28's below)
    'city_cliff_post_01': 'skala-zamkowa v3_naroznik.glb',
    # miasto R19 (2026-12-23, owner 100/100): the water gate (Data/Kit "wall:watergate") and the ramps ("ramp:*")
    'city_watergate_01': 'brama-wodna v3.glb',
    'city_stairs_healer_01': 'zejscia v3_schody.glb',
    'city_ramprail_01': 'zejscia v3_balustrada_krolewska.glb',
    'city_ramprail_02': 'zejscia v3_balustrada_zachodnia.glb',
    'city_ramppost_01': 'zejscia v3_slup.glb',
    'city_ramppaving_01': 'zejscia v3_nawierzchnia.glb',
    'city_rampsill_01': 'zejscia v3_prog.glb',
    # miasto R20 (2026-12-23): the graveyard (Data/Kit "prop:grave*", Logic/TownGen/Graveyard)
    **{'city_grave_%s_%s' % (k, n): 'cmentarz v%s_%s.glb' % (n[1], pl)
       for k, n, pl in (('gate', '05', 'brama'), ('wall', '05', 'mur'), ('corner', '05', 'naroznik'),
                        ('mausoleum', '05', 'mauzoleum'), ('columbarium', '05', 'kolumbarium'),
                        ('lantern', '05', 'latarnia'), ('oak', '04', 'drzewo'), ('fence', '04', 'plotek'),
                        ('crypt', '03', 'krypta'), ('watcher', '03', 'aniol'), ('a', '03', 'grob_a'),
                        ('b', '03', 'grob_b'), ('c', '03', 'grob_c'), ('d', '03', 'grob_d'), ('e', '03', 'grob_e'))},
    # miasto R21 (2026-12-23): the trees and bushes inside the walls (Data/Kit "tree:*" / "under:bush", `town`)
    **{'city_%s' % k: 'drzewa-miejskie v3_%s.glb' % pl
       for k, pl in (('tree_oak_01', 'dab_a'), ('tree_oak_02', 'dab_b'), ('tree_willow_01', 'wierzba'),
                     ('tree_birch_01', 'brzoza'), ('tree_apple_01', 'jablon_b'), ('bush_01', 'krzak_a'),
                     ('bush_02', 'krzak_b'))},
    # miasto R21 (2026-12-23): the drawbridges at the gate towers and the postern (Data/Kit "outside:drawbridge*")
    'city_drawbridge_01': 'mosty-zwodzone v3.glb',
    'city_drawbridge_02': 'mosty-zwodzone v3_furtka.glb',
    # miasto R21 (2026-12-23): the Hall of Fame's pavilion and the Rynek's planters (Data/Kit "prop:fameHall",
    # "prop:plazaPlanterA" / "B"; one root empty per file)
    'city_fame_03': 'rynek-dodatki v3_pawilon.glb',
    'city_planter_a_03': 'rynek-dodatki v3_donica_a.glb',
    'city_planter_b_03': 'rynek-dodatki v3_donica_b.glb',
    'city_tower_02': 'mur-brama v01_c_baszta.glb',
    'city_gate_02': 'mur-brama v01_e_brama.glb',
    # miasto R05 (2026-12-16): the market stalls and props, all nodes of one file (stragany v03_b.glb): each model
    # is its root empty's meshes, moved so the empty (the middle of the base on the ground) is the origin
    **{'city_stall_%s_01' % k: 'stragany v03_b.glb' for k in ('bread', 'cloth', 'pottery', 'fish', 'herbs', 'general')},
    **{'city_market_%s_01' % k: 'stragany v03_b.glb'
       for k in ('cart', 'barrels', 'crates', 'applebasket', 'basketrack', 'priceboard', 'well', 'table')},
    # miasto R06 (2026-12-16): the five bridges of plan B (art miasto.mosty v02, one root empty each, its pivot the
    # bridge's middle on the water); their collision, deck, lights and the Mill's wheel: tools/kit/bridge_models.py.
    # R07: v03 (Most Kupiecki without its two stalls; the other four bridges as in v02)
    # 2026-12-24: the wide Mage's Bridge; the city's far mountains (Data/Horizons `far` landmarks)
    'city_bridge_mage_02': 'most-maga v5.glb',
    **{'city_massif_0%d' % (i + 1): 'gory-horyzont v2_%s.glb' % c for i, c in enumerate('abcd')},
    **{'city_bridge_%s_01' % k: 'mosty v03.glb' for k in ('merchant', 'royal', 'castle', 'mill')},
    # miasto R10 (2026-12-18, owner 100/100): the houses (Data/Kit house:*) and the fillers (prop:fill*), several root
    # empties per file like the stalls; the names keep the art's (tools/studio/sort_imports routes city_townhouse_* and
    # city_fill_* to Kit.city)
    **{'city_townhouse_%s' % k: 'kamienice v3.glb' for k in ('3f', '2f', 'narrow')},
    'city_cottage_02': 'domy-rzemieslnikow v3.glb',
    'city_workshop_02': 'domy-rzemieslnikow v3.glb',
    # miasto R30 (2026-12-24): the paving's ragged edge (Logic/TownEdges)
    **{'city_edge_tuft_0%d' % k: 'zielen-miejska v1_city_edge_tuft_0%d.glb' % k for k in (1, 2, 3)},
    # miasto R29 (2026-12-24): three more village houses and the classes' street flags, one GLB per model
    **{n: 'chaty-warianty v3_%s.glb' % n for n in ('city_cottage_03', 'city_cottage_04', 'city_workshop_03')},
    **{'city_flag_%s_01' % k: 'choragwie-uliczne v3_%s.glb' % k for k in ('warrior', 'hunter', 'mage', 'cleric')},
    'city_patrician_01': 'dom-patrycjusza v3.glb',
    'city_corner_01': 'dom-patrycjusza v3.glb',
    **{'city_fill_%s' % k: 'zapelniacze v3.glb'
       for k in ('studnia', 'pranie', 'drewno', 'ogrodek', 'woz', 'golebnik', 'warsztat', 'kurnik')},
    # miasto R11 (2026-12-22, owner 100/100): the quays (art miasto.nabrzeze v7), the gardens' greens (ogrody v5) and
    # the stairs up the town wall with the guard post (baszta-schody v4), one GLB per model (each its own file)
    'city_quay_pier_01': 'nabrzeze v7_pomost.glb',
    'city_quay_stairs_01': 'nabrzeze v7_schody.glb',
    'city_quay_barge_01': 'nabrzeze v7_lodz.glb',
    'city_quay_crane_01': 'nabrzeze v7_zuraw.glb',
    'city_quay_bollards_01': 'nabrzeze v7_slupki.glb',
    'city_garden_hedge_01': 'ogrody v5_zywoplot.glb',
    'city_garden_hedge_lt_01': 'lzejsze zywoplot.glb',
    **{'city_%s' % k: 'do_importu city_%s.glb' % k for k in (  # written by merge_meshes.py, not here
        'gate_lt_03', 'gate_lt_04', 'tower_lt_03', 'tower_lt_04', 'wall_lt_03', 'wall_lt_04',
        *('stall_%s_lt_01' % s for s in ('bread', 'cloth', 'fish', 'general', 'herbs', 'pottery')))},
    **{'city_%s_lt_01' % k: 'lzejsze dom_%s.glb' % v for k, v in (  # art/zespol/miasto/lzejsze/domy.py
        ('townhouse_3f', '3f'), ('townhouse_2f', '2f'), ('townhouse_narrow', 'waska'), ('cottage', 'chata'),
        ('workshop', 'warsztat'), ('patrician', 'patrycjusz'), ('corner', 'narozny'))},
    'city_garden_flowerbed_01': 'ogrody v5_klomb.glb',
    'city_garden_pergola_01': 'ogrody v5_pergola.glb',
    'city_garden_appletree_01': 'ogrody v5_drzewko.glb',
    'city_garden_beds_01': 'ogrody v5_grzadki.glb',
    'city_garden_compost_01': 'ogrody v5_kompost.glb',
    # miasto R22 (2026-12-23): the formal gardens' topiary, sundial and statue, the vineyards' rows, the herb beds
    **{'city_%s_01' % k: 'ogrody-zamkowe v3_%s.glb' % pl
       for k, pl in (('topiary_double', 'krzew_a'), ('topiary_cone', 'krzew_b'), ('sundial', 'zegar'),
                     ('stag', 'posag'), ('vinerow', 'winorosl'), ('herbbed', 'rabata'))},
    'city_wallstairs_01': 'baszta-schody v4_schody.glb',
    'city_wallguard_01': 'baszta-schody v4_wartownia.glb',
    # miasto R22 (2026-12-23): the farms' barn, the Forge's water wheel, the alchemists' cauldron (World/Cauldron)
    'city_barn_01': 'gospodarstwo v3_stodola.glb',
    'city_forgewheel_01': 'gospodarstwo v3_kolo.glb',
    'city_alchemy_cauldron_01': 'gospodarstwo v3_kociol.glb',
    # miasto R12 (2026-12-22, owner 100/100): the Merchants' Gate (art miasto.brama-kupiecka v3), the gatehouse of every
    # city gate but the Rabbit Postern (Data/Kit "wall:gatetower")
    'city_gate_03': 'brama-kupiecka v3.glb',
    # miasto R13 (2026-12-22, owner 100/100): the corner towers in turn (art miasto.baszty v3, Data/Kit "wall:tower" and
    # "wall:towerSquare"), the Rabbit Postern (furtka v3, "wall:postern") and the street furniture (meble-ulic v3, one
    # root empty per file, Data/Kit "prop:street<Kind>")
    'city_tower_03': 'baszty v3_a.glb',
    'city_tower_04': 'baszty v3_b.glb',
    'city_gate_04': 'furtka v3.glb',
    'city_street_signpost_01': 'meble-ulic v3_drogowskaz.glb',
    'city_street_well_01': 'meble-ulic v3_studnia.glb',
    'city_street_trough_01': 'meble-ulic v3_koryto.glb',
    'city_street_bench_01': 'meble-ulic v3_lawka.glb',
    'city_street_postercolumn_01': 'meble-ulic v3_slup.glb',
    'city_street_rainbarrels_01': 'meble-ulic v3_beczki.glb',
    'city_street_peddlercart_01': 'meble-ulic v3_wozek.glb',
    # miasto R26 (2026-12-24): the scenes of the squares (Logic/TownGen/Furniture)
    'city_rynek_garden_01': 'rynek-zycie v2_ogrodek.glb',
    'city_rynek_herald_01': 'rynek-zycie v2_herold.glb',
    'city_rynek_wagon_01': 'rynek-zycie v2_woz.glb',
    'city_rynek_fruit_01': 'rynek-zycie v2_owoce.glb',
    # miasto R28 (2026-12-24): three more scenes of the Rynek, the castle rock, the terraces' fountain and banner
    'city_rynek_bard_01': 'rynek-zycie2 v2_bard.glb',
    'city_rynek_flowers_01': 'rynek-zycie2 v2_flowers.glb',
    'city_rynek_cider_01': 'rynek-zycie2 v2_cider.glb',
    **{n: 'mury-nisze %s.glb' % n for n in ('city_cliff_rock_01', 'city_cliff_rock_02', 'city_retain_niche_01',
                                             'city_retain_banner_01')},
    # miasto R31 (2026-12-24)
    'city_rynek_puppet_01': 'rynek-zycie3 v3_puppet.glb',
    'city_rynek_linden_01': 'rynek-zycie3 v3_linden.glb',
    'city_rynek_baker_01': 'rynek-zycie3 v3_baker.glb',
    'city_quay_market_01': 'nabrzeze-arena v3_market.glb',
    'city_arena_stall_01': 'nabrzeze-arena v3_stall.glb',
    'city_arena_shields_01': 'nabrzeze-arena v3_shields.glb',
    'city_door_bench_01': 'przy-drzwiach v3_bench.glb',
    'city_door_wood_01': 'przy-drzwiach v3_wood.glb',
    'city_door_pots_01': 'przy-drzwiach v3_pots.glb',
    'city_door_barrel_01': 'przy-drzwiach v3_barrel.glb',
    'city_door_crates_01': 'przy-drzwiach v3_crates.glb',
    # miasto R36 (2026-12-25): the same houses with finished sides and backs
    **{'city_%s_lt_01' % k: 'domy-boki v3_city_%s_lt_01.glb' % k
       for k in ('corner', 'patrician', 'townhouse_2f', 'townhouse_3f', 'townhouse_narrow')},
    # miasto R37 (2026-12-25)
    'city_rynek_floor_03': 'rynek-podloga v5_floor.glb',
    # miasto R35 (2026-12-25)
    **{'city_wares_%s_01' % k: 'towary v2_%s.glb' % k for k in ('cloth', 'veg', 'pottery', 'spices')},
    'city_yard_forge_01': 'przedpola v3_forge.glb',
    'city_yard_ore_01': 'przedpola v4_ore.glb',
    'city_yard_archery_01': 'przedpola v3_archery.glb',
    'city_yard_arena_01': 'przedpola v3_arena.glb',
    # miasto R14 (2026-12-22, owner 100/100): the carved signs on the ridges of four market stalls (art miasto.szyldy v3,
    # one root empty per file, its pivot the ridge's apex; Data/Kit "prop:stallSign<Kind>")
    **{'city_stallsign_%s_01' % k: 'szyldy v3_%s.glb' % k for k in ('purse', 'backpack', 'barber', 'fish')},
    # miasto R23 (2026-12-23): the yards' fences, cart, woodpile, haystack and the service signpost (World/Prefabs)
    **{'city_%s' % k: 'podworka v3_%s.glb' % pl
       for k, pl in (('fencerail_04', 'plot_zerdzie_a'), ('fencerail_04b', 'plot_zerdzie_b'),
                     ('fencepicket_04', 'plot_deski_a'), ('fencepicket_04b', 'plot_deski_b'),
                     ('fencewattle_04', 'plot_wiklina_a'), ('fencewattle_04b', 'plot_wiklina_b'),
                     ('fencepost_04', 'slupek'), ('cart_04', 'woz'), ('woodpile_04', 'drewno'),
                     ('haystack_04', 'stog'), ('signpost_04', 'drogowskaz'))},
    # miasto R24 (2026-12-23): the crops of the fields outside the walls and their bounds (Logic/FarmBuild)
    **{'city_%s_01' % k: 'pola-uprawy v3_%s.glb' % pl
       for k, pl in (('grain_a', 'zboze_a'), ('grain_b', 'zboze_b'), ('youngcrop', 'mlode'), ('stook', 'mendel'),
                     ('haybale', 'bela'), ('furrows', 'bruzdy'))},
    **{'city_%s' % k: 'pola-granice v3_%s.glb' % pl
       for k, pl in (('hedge_a_01', 'zywoplot_a'), ('hedge_b_01', 'zywoplot_b'), ('fieldwall_a_01', 'murek_a'),
                     ('fieldwall_b_01', 'murek_b'), ('scarecrow_01', 'strach'), ('scarecrow_01b', 'strach'),
                     ('stile_01', 'przelaz'), ('fieldgate_01', 'furtka'))},
    # miasto R23 (2026-12-23): the meadow flowers, the pond's boulders, reeds and lilies
    **{'city_%s_01' % k: 'kwiaty-glazy v3_%s.glb' % pl
       for k, pl in (('flowers_white', 'biale'), ('flowers_yellow', 'zolte'), ('flowers_violet', 'fiolet'),
                     ('flowers_poppy', 'maki'), ('grass_ears', 'klosy'), ('boulder_a', 'glaz_a'),
                     ('boulder_b', 'glaz_b'), ('boulder_c', 'glaz_c'), ('reeds', 'trzciny'), ('lilies', 'lilie'))},
}
KIT_DATA = os.path.join(os.path.dirname(__file__), '..', '..', 'src', 'shared', 'Data', 'KitColors.luau')


def kit_node(name, objs):
    """miasto R05: a file of several kit models (one root empty each): the meshes under the empty `name`, moved so
    the empty is the origin; the rest of the file is removed. A file without such an empty is one model whole."""
    root = bpy.data.objects.get(name)
    if root is None or root.type != 'EMPTY':
        return objs
    keep = [c for c in root.children_recursive if c.type == 'MESH']
    shift = Matrix.Translation(-root.matrix_world.translation)
    for ob in keep:
        mw = ob.matrix_world.copy()
        ob.parent = None
        ob.matrix_world = shift @ mw
    for ob in list(bpy.data.objects):
        if ob not in keep:
            bpy.data.objects.remove(ob)
    if name.startswith('city_bridge_'):
        flip_lone_tiles(keep)
    return keep


def double_thin(objs):
    """miasto R11 (the gardens): a mesh of loose single sheets (the wicker strips of the beds, grass blades, flat
    petals and leaves: at least 1.5 open edges per face) gets each face's back too; Roblox draws one side only and a
    MeshPart's DoubleSided cannot be set by a script."""
    for ob in objs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        faces = list(bm.faces)
        open_edges = sum(1 for e in bm.edges if e.is_boundary)
        if faces and open_edges >= 1.5 * len(faces):
            res = bmesh.ops.duplicate(bm, geom=faces)
            back = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
            bmesh.ops.reverse_faces(bm, faces=back)
            bm.to_mesh(ob.data)
            print('DOUBLE', ob.name, len(faces))
        bm.free()


def flip_lone_tiles(objs):
    """miasto R06 (the bridges): a lone sheet (an island of at most 4 faces, all facing down: the Mage's deck slabs, one
    quad each) is a tile whose top recalc_face_normals turned over; Roblox draws one side only, so it is turned up."""
    for ob in objs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)  # the importer splits every flat face's corners
        bm.normal_update()
        seen, flip = set(), []
        for f in bm.faces:
            if f.index in seen:
                continue
            island, stack = [], [f]
            seen.add(f.index)
            while stack:
                g = stack.pop()
                island.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen:
                            seen.add(h.index)
                            stack.append(h)
            if len(island) <= 4 and all(g.normal.z < -0.5 for g in island):
                flip.extend(island)
        if flip:
            bmesh.ops.reverse_faces(bm, faces=flip)
            print('FLIP', ob.name, len(flip))
        bm.to_mesh(ob.data)
        bm.free()


def kit_existing():
    """The models already in Data/KitColors (kept when they are not rebuilt in this run)."""
    out, cur = {}, None
    if not os.path.exists(KIT_DATA):
        return out
    for line in open(KIT_DATA):
        t = line.strip()
        if t.endswith('= table.freeze({') or ' = table.freeze({ --' in t:
            cur = t.split(' ')[0]
            out[cur] = {}
        elif cur and ' = "#' in t:
            k, v = t.rstrip(',').split(' = ')
            out[cur][k] = v.strip('"')
        elif t.startswith('}),'):
            cur = None
    return out


def mirrored(objs):
    """miasto R24: the model seen in a mirror (left and right swapped), its faces still looking outwards."""
    for ob in objs:
        ob.data = ob.data.copy()
        ob.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)) @ ob.matrix_world)
        ob.matrix_world = Matrix.Identity(4)
        ob.data.flip_normals()


# colours changed after the art (the game paints by name, no new import): miasto R31, the bridge's crystals outshone the
# mage's spire
RECOLOUR = {'city_bridge_mage_02': {'city_bridge_mage_01_crystal': '#5A8CD2'},
            # the wet foot of the pond's boulder read as a cut dark band on the slopes (Logic/TownSlopes)
            'city_boulder_a_01': {'kwi_glaz_a_mokry': '#5F5B54'},
            # R32: whole rows of red roofs, against docs/wyglad/STYL.md (slate, then dark brown): the tall houses in
            # slate, the narrow ones in brown, the low ones in a faded tile; the corner towers' red caps in brown
            'city_townhouse_3f': {'t3f_dachowka': '#3A424F', 't3f_dachowka_listwy': '#2A303A'},
            'city_townhouse_3f_lt_01': {'t3f_dachowka': '#3A424F'},
            'city_townhouse_narrow': {'tnw_dachowka': '#4B3A35', 'tnw_dachowka_listwy': '#362A26'},
            'city_townhouse_narrow_lt_01': {'tnw_dachowka': '#4B3A35'},
            'city_townhouse_2f': {'t2f_dachowka': '#5C3E36', 't2f_dachowka_listwy': '#432D27'},
            'city_townhouse_2f_lt_01': {'t2f_dachowka': '#5C3E36'},
            'city_corner_01': {'nar_dachowka': '#4B3A35', 'nar_dachowka_l': '#362A26'},
            'city_corner_lt_01': {'nar_dachowka': '#4B3A35'},
            'city_workshop_02': {'ws_dachowka': '#5C3E36', 'ws_dachowka_ciemna': '#432D27'},
            'city_workshop_lt_01': {'ws_dachowka': '#5C3E36'},
            'city_workshop_03': {'ws3_dachowka': '#4F3D37', 'ws3_dachowka_ciemna': '#3A2C28'},
            'city_quay_crane_01': {'nabrz_zuraw_dachowka': '#4B3A35'}}


def kit_models(pairs):
    out = kit_existing()
    for name, path in pairs:
        objs = kit_node(name, import_glb(path))
        if name.startswith('city_garden_'):
            double_thin(objs)
        if name == 'city_scarecrow_01b':
            mirrored(objs)
        colours = {}
        for ob in objs:
            colours.setdefault(base_name(ob.name.split('.')[0]), colour_of(ob))
        out[name] = colours
        if GLB:
            export(objs, name, os.path.join(GLB, name + '.glb'))
    for name, parts in RECOLOUR.items():
        out[name].update(parts)
    lines = ['--!strict',
             '-- Generated by tools/kit/town_models.py (kit models, 2026-12-16): the colour of each "<part>__<Material>"',
             '-- mesh of the Blender kit models (Data/Kit); Util/KitAssets paints a template by it. Do not edit by hand.',
             '',
             'return table.freeze({']
    for name in sorted(out):
        lines.append('\t%s = table.freeze({ -- %s' % (name, KIT[name]))
        for part in sorted(out[name]):
            lines.append('\t\t%s = "%s",' % (part, out[name][part]))
        lines.append('\t}),')
    lines.append('}) :: { [string]: { [string]: string } }')
    with open(KIT_DATA, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print('DATA', KIT_DATA, len(out))


PREVIEW = arg('--preview')
KITS = [m.split('=') for m in argv if '=' in m and m.split('=')[0] in KIT]
MODELS = [m.split('=') for m in argv if '=' in m and m.split('=')[0] in SPECS]

if GLB:
    os.makedirs(GLB, exist_ok=True)
if FORGE:
    forge()
if BARRACKS:
    barracks()
if SQUARE:
    square()
for _name, _art in MODELS:
    generic(_name, _art, SPECS[_name])
if KITS:
    kit_models(KITS)
