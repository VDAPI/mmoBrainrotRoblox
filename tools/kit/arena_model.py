"""The Ristalle from Blender in the game (2026-12-16, owner rated pvp-R03 arena v04 100/100): the same way as the
city's whole buildings (tools/kit/town_models.py, Util/TownModels).

This script
  * runs art/zespol/pvp/arena/build.py --variant d --game --no-render (the accepted v04 look; --game keeps the plaza 8
    studs past the facade, drops the terrace the city has no room for and puts the Arena Lantern on the tower that the
    game turns north),
  * dissolves flat faces (and with --target N collapses every material mesh to about N triangles in all; off by
    default, see TARGET) and cuts any mesh over MAX_MESH into octagon sectors (Import 3D takes at most 20 000
    triangles a mesh),
  * exports <glb>/city_arena_01.glb (the building, marker `city_arena_01__ref`) and one statue per class
    <glb>/city_arena<class>_01.glb (marker `city_arena<class>_01__ref`; the game clones it to every statue spot),
  * writes src/shared/Data/Town/Models/city_arena_01.luau: box, colours, ground grid, footprint, the invisible
    collision (floor, arena wall, stands as ramps, the main gate's passage, shell, towers, the four cover piers, the
    low walls and the dais), lights, statue spots.

Blender axes: x right, y back, z up; sand centre at the origin, sand top z = 0. The game places it with rot 270
(Data/Town/models.luau): Blender +X = map north (the Arena Lantern), Blender +-Y = map west / east (the fighters'
gates and the starts at +-25), Blender -X = map south (the way out, and since 2026-12-17 the one open gate: through
the tower and a walled cut in the stands onto the sand; the other three gates are shut).

    python3 tools/kit/arena_model.py --art art/zespol/pvp/arena [--glb <out dir>] [--data src/shared/Data/Town/Models]
"""
import math
import os
import runpy
import sys

import bpy
import bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
argv = sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


ART = arg('--art', os.path.join(HERE, '..', '..', 'art', 'zespol', 'pvp', 'arena'))
GLB = arg('--glb')
DATA = arg('--data', os.path.join(HERE, '..', '..', 'src', 'shared', 'Data', 'Town', 'Models'))
# the building's triangles (statues apart); 0 = keep every one. A collapse to 80 000 (ratio 0.54) bent the pointed
# arches into jagged ones and shaded the gate badly (comparison 2026-12-16), so the model goes in whole (about 146 000
# in 24-30 meshes) and Roblox's automatic level of detail (RenderFidelity Automatic, Util/TownModels) thins it far off
TARGET = int(arg("--target", "0"))
MAX_MESH = 18000
STATUE_TRIS = 2500  # one statue (every class): 8 large before the gates, 48 small in the buttress niches

# town_models' writer and helpers (its own arguments are absent here: it builds nothing on import)
_old = sys.argv
sys.argv = [sys.argv[0]]
import town_models as tm  # noqa: E402
sys.argv = _old
tm.DATA = DATA

NAME = 'city_arena_01'


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def run_build():
    src = os.path.join(ART, 'build.py')
    old = sys.argv
    sys.argv = ['build.py', '--variant', 'd', '--game', '--no-render']
    g = runpy.run_path(src, run_name='arena_build')
    sys.argv = old
    return g


def thin(objs, target):
    """Planar dissolve (no visible change on flat stonework), then collapse each mesh by one shared ratio."""
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1.0), verts=bm.verts, edges=bm.edges,
                                 delimit={'NORMAL', 'MATERIAL'})
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
    total = sum(tris(o.data) for o in objs)
    print('after planar', total, flush=True)
    small = sum(tris(o.data) for o in objs if tris(o.data) < 600)
    big = total - small
    if target <= 0 or total <= target or big <= 0:
        return
    ratio = max(0.15, (target - small) / big)
    dg = None
    for o in objs:
        if tris(o.data) < 600:
            continue
        md = o.modifiers.new('thin', 'DECIMATE')
        md.ratio = ratio
        md.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if not o.modifiers:
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        old = o.data
        o.data = me
        bpy.data.meshes.remove(old)
        me.name = o.name
    print('after collapse', sum(tris(o.data) for o in objs), 'ratio', round(ratio, 3), flush=True)


def split_big(objs, col):
    """Cuts a mesh over MAX_MESH triangles into sectors round the centre (by face centre angle)."""
    out = []
    for o in objs:
        n = tris(o.data)
        if n <= MAX_MESH:
            out.append(o)
            continue
        parts = 2
        while n / parts > MAX_MESH * 0.9:
            parts *= 2
        base, mat = o.name.split('__')
        for i in range(parts):
            me = o.data.copy()
            bm = bmesh.new()
            bm.from_mesh(me)
            drop = []
            for f in bm.faces:
                c = f.calc_center_median()
                a = (math.atan2(c.y, c.x) + math.pi) / (2 * math.pi)
                if int(a * parts) % parts != i:
                    drop.append(f)
            bmesh.ops.delete(bm, geom=drop, context='FACES')
            bm.to_mesh(me)
            bm.free()
            nm = '%s_%d__%s' % (base, i + 1, mat)
            me.name = nm
            ob = bpy.data.objects.new(nm, me)
            col.objects.link(ob)
            out.append(ob)
            print('  split', nm, tris(me), flush=True)
        bpy.data.objects.remove(o)
    return out


def export_statues(g):
    """One statue per class (the large gate size), bronze with gilt, origin at its feet, facing -Y."""
    sys.path.insert(0, ART)
    import heroes
    names = {}
    for cls in ('warrior', 'mage', 'hunter', 'cleric'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        heroes._MATS.clear()  # its material cache points at the reset file's materials
        col = bpy.context.scene.collection
        objs = heroes.build_statue(cls, 'bronze', (0, 0, 0), 0.0, 8.6, collection=col, max_tris=STATUE_TRIS)
        dg = bpy.context.evaluated_depsgraph_get()
        baked = []
        for o in objs:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            part = o.name.split('__')
            mat = part[1] if len(part) > 1 else 'Metal'
            piece = 'zloto' if mat == 'Foil' else 'braz'
            nm = 'posag_%s__%s' % (piece, mat)
            me.validate(clean_customdata=False)
            me.name = nm
            ob = bpy.data.objects.new(nm, me)
            ob.matrix_world = o.matrix_world.copy()
            col.objects.link(ob)
            baked.append(ob)
        for o in objs:
            bpy.data.objects.remove(o)
        name = 'city_arena%s_01' % cls
        lo, hi = tm.bounds(baked)
        names[cls] = (name, hi[2] - lo[2], sum(tris(o.data) for o in baked), ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2,
                                                                             lo[2]))
        if GLB:
            tm.export(baked, name, os.path.join(GLB, name + '.glb'))
    return names


def side_frame(k, a):
    """Centre, tangent and normal of octagon side k (normal angle k * 45 degrees) at apothem a; L its length."""
    ang = math.radians(45 * k)
    n = (math.cos(ang), math.sin(ang))
    t = (-n[1], n[0])
    L = 2 * a * math.tan(math.radians(22.5))
    return (n[0] * a, n[1] * a), t, n, L


def side_box(k, a0, a1, u0, u1, z):
    """A box on side k between apothems a0..a1 and along the side u0..u1 (u from the side's centre)."""
    amid = (a0 + a1) / 2
    (cx, cy), t, n, _ = side_frame(k, amid)
    um = (u0 + u1) / 2
    mx, my = cx + t[0] * um, cy + t[1] * um
    yaw = math.degrees(math.atan2(t[1], t[0]))
    L = u1 - u0
    d = a1 - a0
    return tm.box((mx - L / 2, mx + L / 2), (my - d / 2, my + d / 2), z, yaw)


def side_ramp(k, a0, a1, u0, u1, z0, z1, base):
    """A ramp on side k rising outward from apothem a0 (z0) to a1 (z1)."""
    amid = (a0 + a1) / 2
    (cx, cy), t, n, _ = side_frame(k, amid)
    um = (u0 + u1) / 2
    mx, my = cx + t[0] * um, cy + t[1] * um
    L = u1 - u0
    d = a1 - a0
    # the ramp's own frame: +Y along the normal (high end outward); its yaw turns Blender +Y onto the normal
    yaw = math.degrees(math.atan2(n[1], n[0])) - 90
    r = tm.ramp((mx - L / 2, mx + L / 2), (my - d / 2, my + d / 2), (z0, z1), base)
    r['yaw'] = yaw
    return r


def collision(g):
    SAND, PODIUM, ROWS, ROW_D, ROW_H = g['SAND'], g['PODIUM'], g['ROWS'], g['ROW_D'], g['ROW_H']
    STAND0, GALLERY, ZTOP, FAC, FAC_IN, ZT = g['STAND0'], g['GALLERY'], g['ZTOP_STAND'], g['FAC'], g['FAC_IN'], g['ZT']
    TW, TD, TH, GATES, PLAZA = g['TW'], g['TD'], g['TH'], g['GATES'], g['PLAZA']
    OPEN_K, CUT_W, CUT_WALL = g['OPEN_K'], g['CUT_W'], g['CUT_WALL']
    col = []
    reach = FAC + PLAZA
    # the floor: sand and plaza (a square to the plaza's reach; the grid round it is level with it)
    col.append(tm.box((-reach, reach), (-reach, reach), (-4, 0)))
    a0, a1, h = PODIUM
    # 2026-12-17: one way in, the main gate on side OPEN_K (Blender -X = map south): open through the tower, the
    # stands and the arena wall between its side walls (+-CUT_W .. +-CUT_W + CUT_WALL); the fighters' gates (2, 6)
    # and the north gate are shut (a lowered portcullis before oak doors in the mesh), so they are solid here
    wout = CUT_W + CUT_WALL
    for k in range(8):
        _, _, _, Lp = side_frame(k, a0)
        open_k = k == OPEN_K
        cuts = [(-Lp / 2 - 0.5, -wout), (wout, Lp / 2 + 0.5)] if open_k else [(-Lp / 2 - 0.5, Lp / 2 + 0.5)]
        for (u0, u1) in cuts:
            col.append(side_box(k, a0 - 0.3, a1 + 0.2, u0, u1, (0, h + 0.35)))
        # the stands: a ramp from the wall's top to the gallery, solid down to the floor
        _, _, _, Ls = side_frame(k, GALLERY)
        cuts = [(-Ls / 2 - 1.0, -wout), (wout, Ls / 2 + 1.0)] if open_k else [(-Ls / 2 - 1.0, Ls / 2 + 1.0)]
        for (u0, u1) in cuts:
            col.append(side_ramp(k, a1, GALLERY, u0, u1, h + 0.35, ZTOP, 0))
        if open_k:
            # the cut's side walls, stepped with the rows (each step 0.9 over its row, a 0.25 coping), the gate
            # piers at the sand (to h + 2.8) and the gallery's bridge over the cut (its walkway box below)
            for s in (-1, 1):
                ua, ub = sorted((s * CUT_W, s * wout))
                for i in range(ROWS):
                    top = h + ROW_H * (i + 1) + 0.9 + 0.25
                    col.append(side_box(k, a1 + ROW_D * i, a1 + ROW_D * (i + 1), ua, ub, (0, top)))
                col.append(side_box(k, GALLERY, FAC_IN, ua, ub, (0, ZTOP + 1.5)))
                pa, pb = sorted((s * (CUT_W - 0.2), s * (wout + 1.0)))
                col.append(side_box(k, a0 - 0.7, a1 + 0.6, pa, pb, (0, h + 2.8)))
        # the gallery walkway behind the top row
        _, _, _, Lg = side_frame(k, FAC_IN)
        col.append(side_box(k, GALLERY, FAC_IN, -Lg / 2 - 1.0, Lg / 2 + 1.0, (ZTOP - 0.5, ZTOP)))
        # the shell (the tower's width open on the gate sides: the tower stands there), out to the ground arcade's
        # face (FAC + 1): since 2026-12-17 every arch has a low balustrade, nobody steps into the arch
        _, _, _, Lf = side_frame(k, FAC)
        if k in GATES:
            for (u0, u1) in ((-Lf / 2 - 1.5, -TW / 2), (TW / 2, Lf / 2 + 1.5)):
                col.append(side_box(k, FAC_IN, FAC + 1.0, u0, u1, (0, ZT)))
            # the tower: the open gate goes through (9 wide; the vault's crown 15, solid from 15.6)
            if open_k:
                for (u0, u1) in ((-TW / 2, -CUT_W), (CUT_W, TW / 2)):
                    col.append(side_box(k, FAC_IN, FAC + TD, u0, u1, (0, TH)))
                col.append(side_box(k, FAC_IN, FAC + TD, -CUT_W, CUT_W, (15.6, TH)))
            else:
                col.append(side_box(k, FAC_IN, FAC + TD, -TW / 2, TW / 2, (0, TH)))
            # the champions' plinths before the tower (uc +- 7, 11.6 out)
            for s in (-1, 1):
                col.append(side_box(k, FAC + TD + 1.15, FAC + TD + 8.05, s * 7.0 - 2.15, s * 7.0 + 2.15, (0, 2.1)))
        else:
            col.append(side_box(k, FAC_IN, FAC + 1.0, -Lf / 2 - 1.5, Lf / 2 + 1.5, (0, ZT)))
    # cover on the sand: four piers (base 5.4, shaft to 8.6 and the bowl), the two low walls, the dais
    for (x, y) in ((14.0, 9.0), (-14.0, -9.0), (-14.0, 9.0), (14.0, -9.0)):
        col.append(tm.box((x - 2.7, x + 2.7), (y - 2.7, y + 2.7), (0, 1.2)))
        col.append({'kind': 'cyl', 'c': (x, y), 'r': 2.1, 'z': (1.2, 11.0)})
    for sy in (-1, 1):
        y = sy * 16.5
        col.append(tm.box((-5.0, 5.0), (y - 1.0, y + 1.0), (0, 2.5)))
    col.append({'kind': 'cyl', 'c': (0, 0), 'r': 6.3, 'z': (0, 1.45)})
    return col


def lights(g):
    """Eight lights (tests/arenamodel: the budget): the four cover piers' fire bowls and the four gate towers' braziers
    (the rest is Neon; the main gate's passage is lit by its Neon lanterns and the fire baskets on its piers)."""
    fire, warm = '#FF9E52', '#FFBA6E'
    out = []
    for (x, y) in ((14.0, 9.0), (-14.0, -9.0), (-14.0, 9.0), (14.0, -9.0)):
        out.append({'kind': 'point', 'p': (x, y, 10.5), 'range': 22, 'brightness': 1.6, 'color': fire})
    FAC, TD = g['FAC'], g['TD']
    for k in g['GATES']:
        (cx, cy), t, n, _ = side_frame(k, FAC + TD + 5.0)
        out.append({'kind': 'point', 'p': (cx, cy, 6.0), 'range': 20, 'brightness': 1.4, 'color': warm})
    return out


def main():
    g = run_build()
    kit = g['kit']
    STATUES = list(g['STATUES'])
    col = bpy.data.collections.get('arena')
    # the build's statues (instanced objects named statue_*) stay out: the game clones one per class
    objs = []
    for o in list(col.objects):
        if o.name.startswith('statue_'):
            bpy.data.objects.remove(o)
        else:
            objs.append(o)
    print('raw', sum(tris(o.data) for o in objs), 'meshes', len(objs), flush=True)
    thin(objs, TARGET)
    objs = split_big(objs, col)
    for o in objs:
        o.data.validate(clean_customdata=False)  # the collapse leaves a few degenerate faces (glTF: "not valid")
    total = sum(tris(o.data) for o in objs)
    biggest = max(tris(o.data) for o in objs)
    print('BUILDING', total, 'MESHES', len(objs), 'BIGGEST', biggest, flush=True)
    lo, hi = tm.bounds(objs)
    colors = {}
    for o in objs:
        base = tm.base_name(o.name)
        mat = base.rsplit('_', 1)[0] if base.rsplit('_', 1)[-1].isdigit() else base
        entry = kit.MATS.get(mat)
        colors[base] = entry[0] if entry else tm.colour_of(o)
    if GLB:
        os.makedirs(GLB, exist_ok=True)
        tm.export(objs, NAME, os.path.join(GLB, NAME + '.glb'))
    FAC, PLAZA = g['FAC'], g['PLAZA']
    reach = FAC + PLAZA

    def ground(x, y):
        # level with the plaza and the sand (the floor's collision carries the feet), a stud under it
        return -1.0 if max(abs(x), abs(y)) <= reach - 2 else 0.0

    info = {
        'art': 'pvp.arena v04',
        'box': (lo, hi),
        'hide': [],
        'interior': None,
        'colors': colors,
        'transparent': {},
        'grid': tm.make_grid(-74, 74, -74, 74, ground),
        # an octagon in five rects (the plaza, the gate plinths, the diagonal towers): the corners stay open ground
        'core': [(-reach - 1, -28, reach + 1, 28), (-28, -reach - 1, 28, reach + 1), (-reach - 8, -11, reach + 8, 11),
                 (-11, -reach - 8, 11, reach + 8), (-54, -54, 54, 54)],
        'collide': collision(g),
        'lights': lights(g),
        'npcs': {},
        'sign': (-(reach + 14.0), 14.0, 0.0),
        'arrive': (-(reach + 12.0), 0.0, 0.0),
    }
    statues = export_statues(g)
    tm.write_data(NAME, info)
    path = os.path.join(DATA, NAME + '.luau')
    lines = open(path).read().rstrip('\n').split('\n')
    assert lines[-1] == '}'
    add = ['\t-- statues: one Blender statue per class (Assets.Kit.city.city_arena<class>_01, bronze with gilt), cloned to every',
           '\t-- spot: Blender point of its feet, turn about z (degrees), height in studs (the figure built 8.6 high: `built`;',
           '\t-- `height` = its whole box, `centre` = the box\'s bottom centre from its feet, in its own Blender frame)',
           '\tstatueModels = {']
    for cls in ('warrior', 'mage', 'hunter', 'cleric'):
        nm, h, n, c = statues[cls]
        add.append('\t\t%s = { model = "%s", height = %s, built = 8.6, centre = %s },' % (cls, nm, tm.num(h),
                                                                                       tm.vec(c)))
    add.append('\t},')
    add.append('\tstatueColors = { braz = "#4F4536", zloto = "#C9A24A" },')
    add.append('\tstatues = {')
    for (cls, x, y, z, rot, h) in STATUES:
        add.append('\t\t{ class = "%s", p = %s, rot = %s, height = %s },' % (cls, tm.vec((x, y, z)), tm.num(rot % 360),
                                                                          tm.num(h)))
    add.append('\t},')
    lines = lines[:-1] + add + ['}']
    open(path, 'w').write('\n'.join(lines) + '\n')
    print('STATUES', len(STATUES), {k: v[2] for k, v in statues.items()}, flush=True)


main()
