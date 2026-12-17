"""The seven landmark models of the open world's regions and passes (swiat R03/R04, owner-accepted 2026-12-17; art in
art/zespol/swiat/<x>/, each with its build.py and WPISY.md): the Meadows' windmill, Duskwood's Heart of the Forest,
the Ashen volcano (variant A), Frostpeak's Wyrm Spire, the Wolf Gorge watchtower and gate, the burnt bridge by the
Spalony Bród ford and the two guardians at the foot of the Popielne Schody.

For each model this script
  * reads the accepted GLB (Blender units = studs, x right, y back, z up; the front faces -Y),
  * renames every mesh "<part>__<RobloxMaterial>" (Util/KitAssets.paintNamed reads the material from the ending, the
    colour from the data), drops what the game does not take (the guardians' stair-and-gate set: the pass's terrain
    stairs climb there; the burnt ford's guard post: it would stand in the canyon's wall),
  * exports <glb_out>/<name>.glb for Import 3D with the 1-stud marker cube `<name>__ref` at the origin
    (tools/studio/sort_imports.luau files `world_*_NN` into ReplicatedStorage.Assets.Kit.world),
  * writes src/shared/Data/WorldModels/Models/<name>.luau: the box (marker excluded), the colour of every mesh, the
    transparent and shadowless ones, the invisible collision (boxes, ramps, cylinders; Util/TownModels.collide), the
    point lights (the centres of the lantern glass islands plus a few named ones), the windmill's sails (spin).

Where each model stands in the world, its ground fit and terrain pads: Data/WorldModels (placements), placed by
World/WorldModelWriter with the open-world prototype on.

    /tmp/bpyenv/bin/python tools/kit/world_models.py --art art/zespol/swiat --glb <out dir> [name ...]
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_argv = sys.argv
sys.argv = [sys.argv[0]]  # town_models reads its own arguments on import: none here
import town_models as tm  # noqa: E402

sys.argv = _argv

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

args = sys.argv[1:]


def arg(name, default=None):
    return args[args.index(name) + 1] if name in args else default


ART = arg('--art', os.path.join(HERE, '..', '..', 'art', 'zespol', 'swiat'))
GLB = arg('--glb')
DATA = arg('--data', os.path.join(HERE, '..', '..', 'src', 'shared', 'Data', 'WorldModels', 'Models'))
ONLY = [a for a in args if a.startswith('world_')]

# Material ending of a mesh by the art's material key (the WPISY tables; first exact key, then the default)
MAT = {
    'dach': 'RoofShingles', 'deski': 'WoodPlanks', 'drewno': 'Wood', 'jasne': 'WoodPlanks', 'listwy': 'Wood',
    'belki': 'Wood', 'kora': 'Wood', 'sloj': 'Wood', 'rzezba': 'Wood', 'drewno_jasne': 'WoodPlanks',
    'gniazdo': 'Wood', 'wegiel': 'Wood', 'skrzydla_drewno': 'Wood',
    'k_dark': 'Cobblestone', 'k_light': 'Cobblestone', 'k_mid': 'Cobblestone', 'k_v': 'Cobblestone',
    'fuga': 'Concrete', 'kamien': 'Cobblestone', 'kamien_c': 'Cobblestone', 'kamien_j': 'Cobblestone',
    'brod': 'Slate', 'brod2': 'Slate', 'skala': 'Slate', 'skala_ciemna': 'Rock', 'bruk': 'Cobblestone',
    'szczelina': 'Slate', 'bazalt': 'Basalt', 'bazalt2': 'Basalt', 'bazalt_j': 'Basalt', 'twarz': 'Basalt',
    'metal': 'Metal', 'skrzydla_metal': 'Metal', 'zelazo': 'Metal', 'braz': 'Metal', 'zloto': 'Metal',
    'luska': 'Metal', 'ogien': 'Neon', 'plomien': 'Neon', 'zar': 'Neon', 'okno': 'Neon', 'lampa': 'Neon',
    'lod_blask': 'Neon', 'trawa': 'Grass', 'trawa2': 'Grass', 'mech': 'Grass', 'mech2': 'Grass',
    'kwiat': 'SmoothPlastic', 'sciezka': 'Ground', 'popiol': 'Slate', 'popiol2': 'Slate', 'sadza': 'Slate',
    'plotno': 'Fabric', 'skrzydla_plotno': 'Fabric', 'worek': 'Fabric', 'lina': 'Fabric', 'sztandar': 'Fabric',
    'tynk': 'Plaster', 'snieg': 'Snow', 'szron': 'Snow', 'lod': 'Ice', 'kosc': 'SmoothPlastic',
    'kosc_ciemna': 'SmoothPlastic', 'jajo': 'SmoothPlastic',
}

WARM = '#FFA857'


def box(x, y, z, yaw=None):
    return {'kind': 'box', 'x': x, 'y': y, 'z': z, 'yaw': yaw}


def ramp(x, y, z, base):
    """y = (low end, high end), z = (height at the low end, at the high end)."""
    return {'kind': 'ramp', 'x': x, 'y': y, 'z': z, 'base': base}


def cyl(c, r, z):
    return {'kind': 'cyl', 'c': c, 'r': r, 'z': z}


def light(p, rng, bright, color=WARM, lamp=True):
    return {'p': p, 'range': rng, 'brightness': bright, 'color': color, 'lamp': lamp}


def rotated_box(cx, cy, hx, hy, z, yaw):
    return box((cx - hx, cx + hx), (cy - hy, cy + hy), z, yaw)


# ------------------------------------------------------------------------------------------------ the seven models
# rename: (object name) -> (part base, material key) or None to keep the name as it is ("<part>__<Mat>" already)
def prefixed(prefix):
    def f(name):
        key = name[len(prefix) + 1:] if name.startswith(prefix + '_') else name
        return '%s_%s' % (prefix, key), key
    return f


def guardians_name(name):
    statue, key = name.split('__')
    return '%s_%s' % (statue.replace('posag_', ''), key), key


K = 1.06  # the guardians' scale in the art (build.py STATUE_K): plinth 15.2 x 15.2 x 5.9 before it

SPECS = {
    # Szepczące Łąki: the post windmill on its knoll; the sails turn about the hub (WPISY: glTF (0, 30.1, 7.6))
    'world_windmill_01': {
        'art': 'wiatrak/v01.glb', 'source': 'swiat.wiatrak v01',
        'rename': prefixed('wiatrak'),
        'lamps': {'wiatrak_ogien': (16, 1.2)},
        'collide': [
            box((-6, 6), (-6, 6), (0, 12.4)),  # the stone octagon (r 6)
            box((-5, 5), (-5, 5), (12.4, 27.9)),  # the smock body
        ],
        'spin': {'prefix': 'wiatrak_skrzydla', 'p': (0, -7.6, 30.1)},
    },
    # Mroczny Bór: the Heart of the Forest (v02); the trunk and the landing before its door collide
    'world_heart_tree_01': {
        'art': 'serce-puszczy/v02.glb', 'source': 'swiat.serce-puszczy v02',
        'rename': None,
        'lamps': {'Latarnie_Ogien': (16, 1.5), 'Okna_Ogien': (12, 1.2)},
        'lights': [light((0, -8, 8), 30, 2.0, '#FFB35C')],  # the warm hollow behind the door, seen from afar
        'collide': [
            cyl((0, 2), 17, (-4, 72)),  # the trunk (the buttresses' cores)
            cyl((0, 2), 23, (-4, 9)),
            box((-9.3, 9.3), (-36.5, -19), (-3, 1.3)),  # the landing before the door
        ],
    },
    # Spalone Pustkowia: the living volcano (variant A), a far backdrop: no collision, no lantern lights
    'world_volcano_01': {
        'art': 'wulkan/v02a.glb', 'source': 'swiat.wulkan v02a',
        'rename': lambda n: (n, n.split('_', 1)[1]),
        'mats': {'Skala': 'Basalt', 'Popiol': 'Slate', 'Kolumny': 'Basalt', 'Sciezka': 'Basalt',
                 'Pioropusz_Dol': 'SmoothPlastic', 'Pioropusz_Gora': 'SmoothPlastic', 'Lawa': 'Neon',
                 'Latarnie': 'Neon'},
        # the art keeps its colours in the vertex colours, which Import 3D drops: the WPISY fallbacks
        'colors': {'Wulkan_Skala': '#34343A', 'Wulkan_Popiol': '#8E867B', 'Wulkan_Kolumny': '#2E2D33',
                   'Wulkan_Sciezka': '#221E2A', 'Wulkan_Pioropusz_Dol': '#8E847D',
                   'Wulkan_Pioropusz_Gora': '#B3ABA3', 'Wulkan_Lawa': '#FF7A1E', 'Wulkan_Latarnie': '#FFB35C'},
        'transparent': {'Wulkan_Pioropusz_Gora': 0.3},
        'shadowless': ['Wulkan_Pioropusz_Dol', 'Wulkan_Pioropusz_Gora'],
        'lights': [light((30, 70, 376), 60, 4, '#FF7A30', lamp=False)],  # the caldera's lake under the plume
        'collide': [],
    },
    # Lodowe Szczyty: the Wyrm Spire (v02), a skyline landmark behind the east rim: no collision, no lights
    'world_wyrm_spire_01': {
        'art': 'iglica-wyrmow/v02.glb', 'source': 'swiat.iglica-wyrmow v02',
        'rename': prefixed('Iglica'),
        'mats': {'lod': 'Glass', 'skala': 'Slate', 'skala_ciemna': 'Rock', 'snieg': 'Snow'},
        'transparent': {'Iglica_lod': 0.4},
        'collide': [],
    },
    # Wilczy Wąwóz: the watchtower and the gate over the road (v02); the gate's passage 17.6 wide, wing walls into the
    # gorge's walls so the gate is the only way through
    'world_gorge_tower_01': {
        'art': 'wieza-wawozu/v02.glb', 'source': 'swiat.wieza-wawozu v02',
        'rename': prefixed('wieza'),
        'lamps': {'wieza_ogien': (16, 1.3), 'wieza_okno': (10, 0.8)},
        'lights': [light((-22.5, -4.5, 48.0), 60, 2.5, '#FF8A3A')],  # the signal brazier
        'collide': [
            box((-24, -12), (-6, 6), (0, 44)),  # the tower
            box((-12, -8.8), (-3.4, 3.4), (0, 17.4)),  # the left gate post against the tower
            box((8.8, 13.8), (-4.4, 4.4), (0, 17.4)),  # the right post and pillar
            box((-12, 13.8), (-5, 4.4), (16, 31)),  # the gatehouse storey over the passage (lintel 16)
            box((-8.8, -8.2), (3.6, 12.5), (0, 14)),  # the open gate leaves along the passage walls
            box((8.2, 8.8), (3.6, 12.5), (0, 14)),
            box((16, 24), (-19, -10), (0, 14)),  # the guards' booth
            box((-34, -24), (-3, 3), (0, 30)),  # wing walls into the gorge's sides
            box((13.8, 34), (-3, 3), (0, 30)),
        ],
    },
    # Spalony Bród: the burnt bridge beside the ford (v01); the road runs along the ford's stones (x 24 .. 28)
    'world_burnt_ford_01': {
        'art': 'spalony-brod/v01.glb', 'source': 'swiat.spalony-brod v01',
        'rename': prefixed('brod'),
        # the guard post, its barrier and roof (x < -7.6, y < -42) stay out: there the canyon's wall stands
        'cut': [((-40, -7.6), (-80, -42), (-10, 40))],
        'lamps': {'brod_ogien': (18, 1.3)},
        'lights': [light((sx * 3.0, sy * 12.0, 9.0), 8, 0.8, '#FF6020', lamp=False) for sx in (-1, 1)
                   for sy in (-1, 1)],
        'collide': [
            box((-11.2, 10.4), (-15.3, -8.7), (-4, 10.8)),  # the two piers (y +-12, 6 thick)
            box((-11.2, 10.4), (8.7, 15.3), (-4, 10.8)),
            box((-7, 7), (-42, -34), (-4, 12.45)),  # the abutments
            box((-7, 7), (34, 42), (-4, 12.45)),
            ramp((-7, 7), (-50, -42), (7.5, 12.45), -4),  # their ramps down to the old road (z 7.5)
            ramp((-7, 7), (50, 42), (7.5, 12.45), -4),
            box((-6, 6), (-34, -11), (10.8, 12.45)),  # the Duskwood span's deck, walkable to its broken end
            box((-6, 6), (-11.6, -11), (12.45, 16)),  # and the rail at that end
        ],
    },
    # Popielne Schody: the two guardians flanking the stairs' foot (v01; the stair-and-gate set stays out)
    'world_ash_guardians_01': {
        'art': 'posagi-schodow/v01.glb', 'source': 'swiat.posagi-schodow v01',
        'rename': guardians_name,
        'drop': ['schody_brama'],
        'mats': {'lod': 'Ice'},
        'lamps': {'topor_plomien': (22, 1.5), 'tarcza_plomien': (22, 1.5)},
        'collide': [
            rotated_box(-18, -4, 7.6 * K, 7.6 * K, (-1, 5.9 * K), 8),  # the plinths, turned 8 deg to the road
            rotated_box(18, -4, 7.6 * K, 7.6 * K, (-1, 5.9 * K), -8),
            rotated_box(-18, -4, 6.0, 5.0, (5.9 * K, 44), 8),  # the figures
            rotated_box(18, -4, 6.0, 5.0, (5.9 * K, 44), -8),
        ],
    },
}


# ------------------------------------------------------------------------------------------------ helpers
def islands(ob):
    """Centres (world) of the connected pieces of a mesh."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
    bm.verts.ensure_lookup_table()
    seen, out = set(), []
    mw = ob.matrix_world
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, pts = [v], []
        seen.add(v.index)
        while stack:
            u = stack.pop()
            pts.append(mw @ u.co)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        c = sum(pts, Vector()) / len(pts)
        out.append(c)
    bm.free()
    # pieces of one lantern (glass panes, flame) closer than 3 studs are one light
    merged = []
    for c in out:
        for m in merged:
            if (m[0] / m[1] - c).length < 3.0:
                m[0] += c
                m[1] += 1
                break
        else:
            merged.append([c.copy(), 1])
    return [m[0] / m[1] for m in merged]


def cut(objs, boxes):
    for ob in objs:
        mw = ob.matrix_world
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        drop = []
        for f in bm.faces:
            c = mw @ f.calc_center_median()
            if any(b[0][0] <= c.x <= b[0][1] and b[1][0] <= c.y <= b[1][1] and b[2][0] <= c.z <= b[2][1]
                   for b in boxes):
                drop.append(f)
        if drop:
            bmesh.ops.delete(bm, geom=drop, context='FACES')
            bm.to_mesh(ob.data)
            print('CUT', ob.name, len(drop))
        bm.free()
    return [o for o in objs if len(o.data.polygons) > 0]


def braces(items):
    return '{ %s }' % ', '.join(items) if items else '{}'


def write(name, spec, info):
    num, vec = tm.num, tm.vec
    lines = ['--!strict',
             '-- GENERATED by tools/kit/world_models.py from %s (art/zespol/swiat/%s). Do not edit by hand: rerun'
             % (spec['source'], spec['art']),
             '-- the script. Blender units and axes (x right, y back, z up, front -Y); the placement is in',
             '-- Data/WorldModels, the fields in Data/WorldModels/Types (Geo).',
             '', 'return {']
    lines.append('\tmodel = "%s",' % name)
    lo, hi = info['box']
    lines.append('\tbox = { min = %s, max = %s },' % (vec(lo), vec(hi)))
    lines.append('\ttris = %d,' % info['tris'])
    lines.append('\tcolors = {')
    for k in sorted(info['colors']):
        lines.append('\t\t["%s"] = "%s",' % (k, info['colors'][k]))
    lines.append('\t},')
    lines.append('\ttransparent = %s,' % braces(['["%s"] = %s' % (k, num(v)) for k, v in
                                                sorted(spec.get('transparent', {}).items())]))
    lines.append('\tshadowless = %s,' % braces(['"%s"' % s for s in spec.get('shadowless', [])]))
    if not spec['collide']:
        lines.append('\tcollide = {} :: { any },')
    else:
        lines.append('\tcollide = {')
        for c in spec['collide']:
            k = c['kind']
            if k == 'box':
                s = '{ kind = "box", x = %s, y = %s, z = %s%s }' % (vec(c['x']), vec(c['y']), vec(c['z']),
                                                                  (', yaw = %s' % num(c['yaw'])) if c.get('yaw') else '')
            elif k == 'ramp':
                s = '{ kind = "ramp", x = %s, y = %s, z = %s, base = %s }' % (vec(c['x']), vec(c['y']), vec(c['z']),
                                                                           num(c['base']))
            else:
                s = '{ kind = "cyl", c = %s, r = %s, z = %s }' % (vec(c['c']), num(c['r']), vec(c['z']))
            lines.append('\t\t%s,' % s)
        lines.append('\t} :: { any },')
    if not info['lights']:
        lines.append('\tlights = {},')
    else:
        lines.append('\tlights = {')
        for l in info['lights']:
            lines.append('\t\t{ p = %s, range = %s, brightness = %s, color = "%s", lamp = %s },' % (
                vec(l['p']), num(l['range']), num(l['brightness']), l['color'], 'true' if l['lamp'] else 'false'))
        lines.append('\t},')
    spin = spec.get('spin')
    lines.append('\tspin = %s,' % ('{ prefix = "%s", p = %s }' % (spin['prefix'], vec(spin['p'])) if spin else 'nil'))
    lines.append('}')
    os.makedirs(DATA, exist_ok=True)
    path = os.path.join(DATA, name + '.luau')
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print('DATA', path)


def build(name, spec):
    objs = tm.import_glb(os.path.join(ART, spec['art']))
    # free every mesh from its node (the guardians' sets are empties), keeping where it stands
    for ob in list(bpy.data.objects):
        if ob.type == 'MESH' and ob.parent is not None:
            mw = ob.matrix_world.copy()
            ob.parent = None
            ob.matrix_world = mw
    for ob in list(bpy.data.objects):
        if ob.type != 'MESH':
            bpy.data.objects.remove(ob)
            continue
        if any(ob.name.startswith(d) for d in spec.get('drop', [])):
            bpy.data.objects.remove(ob)
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    if spec.get('cut'):
        objs = cut(objs, spec['cut'])
        for ob in [o for o in bpy.data.objects if o.type == 'MESH' and o not in objs]:
            bpy.data.objects.remove(ob)
    mats = dict(MAT)
    mats.update(spec.get('mats', {}))
    colors = {}
    for ob in objs:
        rename = spec['rename']
        if rename is None:
            base = tm.base_name(ob.name)
        else:
            base, key = rename(ob.name)
            mat = mats.get(key)
            assert mat, '%s: no Roblox material for %s' % (name, key)
            ob.name = ob.data.name = '%s__%s' % (base, mat)
        colors[base] = spec.get('colors', {}).get(base) or tm.colour_of(ob)
    lo, hi = tm.bounds(objs)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    lights = []
    for ob in objs:
        base = tm.base_name(ob.name)
        lamp = spec.get('lamps', {}).get(base)
        if lamp:
            for c in islands(ob):
                lights.append(light((c.x, c.y, c.z), lamp[0], lamp[1]))
    lights += spec.get('lights', [])
    if GLB:
        tm.export(objs, name, os.path.join(GLB, name + '.glb'))
    write(name, spec, {'box': (lo, hi), 'colors': colors, 'lights': lights, 'tris': tris})
    print('MODEL', name, 'tris', tris, 'meshes', len(objs), 'lights', len(lights), 'box', [round(v, 1) for v in lo],
          [round(v, 1) for v in hi])


if GLB:
    os.makedirs(GLB, exist_ok=True)
for _name, _spec in SPECS.items():
    if not ONLY or _name in ONLY:
        build(_name, _spec)
