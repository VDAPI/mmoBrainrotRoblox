"""miasto-lzejsze-domy (2026-12-23): the city's seven rated Blender houses with fewer meshes and triangles, the same look.
Made from the imported v3.glb files themselves (v4.glb for the townhouses, v5.glb for the 3-storey one: no hoist, the patrician and the corner house: R26, no crosses): every part stays where it was. Parts of one material (or of a colour a
player cannot tell apart) become one mesh, and the faces no camera can see (buried ends of beams, contact faces, insides,
the underside) go. Roblox draws no backs, so the test lets a ray through the back of a face, as the game does.

    python3 art/zespol/miasto/lzejsze/domy.py [3f 2f waska chata warsztat patrycjusz narozny] [--stary <dir>]

Writes dom_<name>.glb here; --stary also the old house alone (for porownaj.py).
"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
# name: (file, empty, prefix, {new mesh: (colour, old parts)}); the first old part gives the colour unless told. The
# word a mesh's name carries decides its shadow and collision (Logic/KitShadow, Logic/KitCollision)
STONE = ('kamien', 'kamien_ciemny', 'kamien_jasny')
HOUSES = {
    '3f': ('kamienice', 'city_townhouse_3f', 't3f', {
        'belki__Wood': ('#3B2A1F', ('belki', 'drzwi')), 'dachowka__ClayRoofTiles': ('#7A3F2E', ('dachowka', 'dachowka_listwy')),
        'kamien__Slate': ('#918F8A', ('kamien', 'kamien_jasny')), 'kamien_ciemny__Slate': ('#5E5C59', ('kamien_ciemny',)),
        'kwiaty__SmoothPlastic': ('#B5524A', ('kwiaty',)),
        'liscie__SmoothPlastic': ('#3F6136', ('liscie',)), 'metal__SmoothPlastic': ('#1E1E22', ('metal',)),
        'okiennice__WoodPlanks': ('#2F4652', ('okiennice',)),
        'okna__Neon': ('#FFB35C', ('okna',)), 'tynk__Plaster': ('#D8CCAE', ('tynk',)),
        'tynk_brud__Plaster': ('#B1A78F', ('tynk_brud',))}),
    '2f': ('kamienice', 'city_townhouse_2f', 't2f', {
        'belki__Wood': ('#3B2A1F', ('belki', 'drzwi')), 'dachowka__ClayRoofTiles': ('#7A3F2E', ('dachowka', 'dachowka_listwy')),
        'kamien__Slate': ('#918F8A', ('kamien', 'kamien_jasny')), 'kamien_ciemny__Slate': ('#5E5C59', ('kamien_ciemny',)),
        'kwiaty__SmoothPlastic': ('#B5524A', ('kwiaty',)),
        'liscie__SmoothPlastic': ('#3F6136', ('liscie',)), 'metal__SmoothPlastic': ('#1E1E22', ('metal',)),
        'okiennice__WoodPlanks': ('#2F4652', ('okiennice',)),
        'okna__Neon': ('#FFB35C', ('okna',)), 'tynk__Plaster': ('#CFB27A', ('tynk',)),
        'tynk_brud__Plaster': ('#AA9264', ('tynk_brud',))}),
    'waska': ('kamienice', 'city_townhouse_narrow', 'tnw', {
        'belki__Wood': ('#3B2A1F', ('belki', 'drzwi')), 'dachowka__ClayRoofTiles': ('#7A3F2E', ('dachowka', 'dachowka_listwy')),
        'kamien__Slate': ('#918F8A', ('kamien', 'kamien_jasny')), 'kamien_ciemny__Slate': ('#5E5C59', ('kamien_ciemny',)),
        'kwiaty__SmoothPlastic': ('#B5524A', ('kwiaty', 'zloto')),
        'liscie__SmoothPlastic': ('#3F6136', ('liscie',)), 'metal__SmoothPlastic': ('#1E1E22', ('metal',)),
        'okna__Neon': ('#FFB35C', ('okna',)), 'tynk__Plaster': ('#9AA3A9', ('tynk',)),
        'tynk_brud__Plaster': ('#7E868B', ('tynk_brud',))}),
    'chata': ('domy-rzemieslnikow', 'city_cottage_02', 'cot', {
        'belki__Wood': ('#3B2A1F', ('belki', 'metal')), 'drewno_jasne__Wood': ('#7A5E43', ('drewno_jasne', 'drewno_ciecia', 'drzwi')),
        'kamien__Slate': ('#8E8C88', ('kamien',)), 'kwiaty__SmoothPlastic': ('#B5524A', ('kwiaty',)),
        'okiennice__WoodPlanks': ('#2F4652', ('okiennice',)), 'okna__Neon': ('#FFB35C', ('okna',)),
        'rosliny__Grass': ('#557A44', ('rosliny',)), 'strzecha__Fabric': ('#8A7350', ('strzecha',)),
        'strzecha_kalenica__Fabric': ('#574A37', ('strzecha_kalenica', 'ziemia')), 'tynk__Plaster': ('#E4DAC3', ('tynk',))}),
    'warsztat': ('domy-rzemieslnikow', 'city_workshop_02', 'ws', {
        'belki__Wood': ('#3B2A1F', ('belki', 'drzwi', 'metal')), 'dachowka__ClayRoofTiles': ('#8A4834', ('dachowka', 'dachowka_ciemna')),
        'drewno_jasne__Wood': ('#8A6E4E', ('drewno_jasne',)), 'kamien__Slate': ('#8E8C88', STONE + ('stal',)),
        'mech__Grass': ('#587A42', ('mech',)), 'okiennice__WoodPlanks': ('#2F4652', ('okiennice',)),
        'okna__Neon': ('#FFB35C', ('okna',)), 'tynk__Plaster': ('#CFC7B6', ('tynk',))}),
    'patrycjusz': ('dom-patrycjusza', 'city_patrician_01', 'pat', {
        'belki__Wood': ('#3B2A1F', ('belki', 'drzwi')), 'dach__Slate': ('#323844', ('dach', 'dach_listwy')),
        'kamien__Slate': ('#9B9892', ('kamien', 'kamien_obr')), 'brud__Plaster': ('#857A6A', ('brud',)),
        'kwiaty__SmoothPlastic': ('#B5524A', ('kwiaty',)),
        'metal__SmoothPlastic': ('#1E2129', ('metal', 'szyba')), 'okiennice__WoodPlanks': ('#2F4652', ('okiennice',)),
        'okna__Neon': ('#FFB35C', ('okna',)), 'tynk__Plaster': ('#CFC7B6', ('tynk',)),
        'zloto__SmoothPlastic': ('#C9A050', ('zloto',))}),
    'narozny': ('dom-patrycjusza', 'city_corner_01', 'nar', {
        'belki__Wood': ('#3B2A1F', ('belki', 'drzwi')), 'dachowka__Slate': ('#743C2C', ('dachowka', 'dachowka_l')),
        'kamien__Slate': ('#9B9892', ('kamien', 'kamien_obr')), 'brud__Plaster': ('#857A6A', ('brud',)),
        'kwiaty__SmoothPlastic': ('#B5524A', ('kwiaty',)),
        'metal__SmoothPlastic': ('#1E2129', ('metal', 'szyba')), 'okiennice__WoodPlanks': ('#2F4652', ('okiennice',)),
        'okna__Neon': ('#FFB35C', ('okna',)), 'tynk__Plaster': ('#CFC7B6', ('tynk',)),
        'zloto__SmoothPlastic': ('#C9A050', ('zloto',))}),
}


def arg(n):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else None


def material(name, hexc, emit):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Roughness'].default_value = 0.9
    if emit:
        b.inputs['Emission Color'].default_value = (*c, 1)
        b.inputs['Emission Strength'].default_value = 1.0
    return m


def load(folder, node):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', folder, 'v3.glb' if folder == 'domy-rzemieslnikow'
                                                else 'v5.glb' if node == 'city_townhouse_3f' else 'v4.glb'))
    root = bpy.data.objects[node]
    shift = Matrix.Translation(-root.matrix_world.translation)
    keep = [c for c in root.children_recursive if c.type == 'MESH']
    for o in keep:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(shift @ mw)
        o.matrix_world = Matrix.Identity(4)
    for o in list(bpy.data.objects):
        if o not in keep:
            bpy.data.objects.remove(o)
    return keep


def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_materials='EXPORT')


def cameras(lo, hi, rng):
    """Where a player's camera can be: round the house from the ground (up to 4 studs under the door on a slope) to over
    the roofs, close to the walls too."""
    mid = (lo + hi) / 2
    half = max(hi.x - lo.x, hi.y - lo.y) / 2
    out = []
    for i in range(420):
        a = i * 2.399963
        near = i % 3
        r = half + (rng.uniform(0.7, 5) if near == 0 else rng.uniform(5, 22) if near == 1 else rng.uniform(22, 90))
        if near == 0:  # along the walls, not on a circle
            c, s = math.cos(a), math.sin(a)
            k = 1 / max(abs(c), abs(s))
            off = r - half
            p = (mid.x + c * k * ((hi.x - lo.x) / 2 + off), mid.y + s * k * ((hi.y - lo.y) / 2 + off))
            z = rng.uniform(0.3, 9)
        else:
            p = (mid.x + r * math.cos(a), mid.y + r * math.sin(a))
            z = rng.uniform(-3, 8) if i % 2 else rng.uniform(4, hi.z + 25)
        out.append(Vector((*p, z)))
    rng.shuffle(out)
    return out


def cull(bms):
    """Drops the faces that no camera sees through the fronts of the others."""
    rng = random.Random(7)
    verts, polys, normals = [], [], []
    for bm in bms:
        for f in bm.faces:
            base = len(verts)
            verts.extend(v.co.copy() for v in f.verts)
            polys.append(list(range(base, base + len(f.verts))))
            normals.append(f.normal.copy())
    tree = BVHTree.FromPolygons(verts, polys, epsilon=0.0)
    lo = Vector([min(v[i] for v in verts) for i in range(3)])
    hi = Vector([max(v[i] for v in verts) for i in range(3)])
    views = cameras(lo, hi, rng)

    def free(p, n, view):
        d = view - p
        left = d.length
        d /= left
        if d.dot(n) < 0.01:
            return False
        p = p + n * 0.0012
        while True:
            hit, _, i, dist = tree.ray_cast(p, d, left)
            if hit is None:
                return True
            if normals[i].dot(d) > 1e-4:  # the front of another face, turned to the camera
                return False
            p = hit + d * 0.0005
            left -= dist + 0.0005
            if left <= 0:
                return True

    for bm in bms:
        dead = []
        for f in bm.faces:
            if f.calc_area() < 1e-5:
                dead.append(f)
                continue
            a = [v.co for v in f.verts]
            tri = [(a[0], a[i], a[i + 1]) for i in range(1, len(a) - 1)]
            size = [(t[1] - t[0]).cross(t[2] - t[0]).length for t in tri]
            seen = False
            for k in range(min(400, 40 + int(sum(size) * 12))):
                t = rng.choices(tri, size)[0]
                u, v = rng.random(), rng.random()
                if u + v > 1:
                    u, v = 1 - u, 1 - v
                p = t[0] + (t[1] - t[0]) * u + (t[2] - t[0]) * v
                if any(free(p, f.normal, w) for w in rng.sample(views, 140)):
                    seen = True
                    break
            if not seen:
                dead.append(f)
        bmesh.ops.delete(bm, geom=dead, context='FACES')
    return tree


def plug(bm):
    """Closes the small open ends the old model left (the roof's end at the eaves, a door jamb's foot): a player saw
    through them into the dark inside. The ends that lie on a wall go again in cull()."""
    edges = [e for e in bm.edges if e.is_boundary]
    known = {frozenset(f.verts) for f in bm.faces}
    new = bmesh.ops.holes_fill(bm, edges=edges, sides=6)['faces']
    bad = []
    for f in new:
        f.normal_update()
        near = [g for e in f.edges for g in e.link_faces if g is not f]
        if frozenset(f.verts) in known or f.calc_perimeter() > 6 or any(abs(g.normal.dot(f.normal)) > 0.98 for g in near):
            bad.append(f)
    bmesh.ops.delete(bm, geom=bad, context='FACES_ONLY')


THIN = 0.15


def thin_edges(bm, tree):
    """The sides of flat plates lying on a wall (straps, planks' joints, window bars, single ashlar blocks): a strip
    under THIN wide (0.22 at a window bar) whose long edge is open since the back went and touches what it lies on goes,
    the front stays."""
    bm.verts.ensure_lookup_table()
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.3), verts=bm.verts, edges=bm.edges,
                             use_dissolve_boundaries=False)
    dead = []
    for f in bm.faces:
        if len(f.verts) != 4:
            continue
        for e in f.edges:
            if not e.is_boundary:
                continue
            across = [o for o in f.edges if not set(o.verts) & set(e.verts)]
            if len(across) != 1 or len(across[0].link_faces) != 2:
                continue
            long = e.calc_length()
            wide = f.calc_area() / max(long, 1e-6)
            top = next(g for g in across[0].link_faces if g is not f)
            bar = top.calc_area() / max(long, 1e-6) < 0.22
            if wide > (0.22 if bar else THIN) or long < wide * 1.5 or abs(top.normal.dot(f.normal)) > 0.3:
                continue
            if top.calc_area() < f.calc_area() * (0.6 if bar else 1):
                continue
            a, b = (v.co for v in e.verts)
            rests = [tree.ray_cast(a.lerp(b, t) + f.normal * o + top.normal * wide * 0.95, -top.normal, wide + 0.1)[0]
                     for t in (0.1, 0.5, 0.9) for o in (0.02, 0.2)]
            if None not in rests:
                dead.append(f)
                break
    bmesh.ops.delete(bm, geom=dead, context='FACES')


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def house(name):
    folder, node, pre, parts = HOUSES[name]
    old = load(folder, node)
    if arg('--stary'):
        export(old, os.path.join(arg('--stary'), node + '.glb'))
    src = {o.name.split('__')[0][len(pre) + 1:]: o for o in old}
    before = sum(tris(o) for o in old)
    used = [t for _, tones in parts.values() for t in tones]
    assert sorted(used) == sorted(src), (sorted(used), sorted(src))
    bms = []
    for _, tones in parts.values():
        bm = bmesh.new()
        for t in tones:
            if t == 'drewno_ciecia':  # the sawn ends lay 0.002 before the log pile: flicker
                src[t].data.transform(Matrix.Translation((0, -0.03, 0)))
            bm.from_mesh(src[t].data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        if tones[0] in ('belki', 'dach', 'dachowka', 'kamien'):
            plug(bm)
        bm.normal_update()
        bms.append(bm)
    box = [[f(v.co[i] for bm in bms for v in bm.verts) for i in range(3)] for f in (min, max)]
    tree = cull(bms)
    for mesh, bm in zip(parts, bms):
        if mesh.split('__')[0] in ('belki', 'metal', 'okiennice', 'okna', 'zloto'):  # not where the edge is the look
            thin_edges(bm, tree)
    for data in (bpy.data.objects, bpy.data.meshes, bpy.data.materials):
        for d in list(data):
            data.remove(d)
    out = []
    for (mesh, (hexc, _)), bm in zip(parts.items(), bms):
        # a flat side cut into more triangles than its outline needs becomes one face again
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.3), verts=bm.verts, edges=bm.edges,
                                 use_dissolve_boundaries=False)
        bmesh.ops.triangulate(bm, faces=bm.faces, ngon_method='EAR_CLIP')
        me = bpy.data.meshes.new('%s_%s' % (pre, mesh))
        bm.to_mesh(me)
        bm.free()
        me.materials.append(material('%s_%s' % (pre, mesh.split('__')[0]), hexc, '__Neon' in mesh))
        o = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    now = [[f(v.co[i] for o in out for v in o.data.vertices) for i in range(3)] for f in (min, max)]
    print('DOM', name, node, 'meshes', len(src), '->', len(out), 'tris', before, '->', sum(map(tris, out)),
          {o.name: tris(o) for o in out})
    print('BOX', [round(v, 3) for v in box[0] + box[1]], '->', [round(v, 3) for v in now[0] + now[1]])
    export(out, os.path.join(HERE, 'dom_%s.glb' % name))


for n in [a for a in sys.argv[1:] if a in HOUSES] or HOUSES:
    house(n)
