"""miasto-lzejsze (2026-12-23): cheaper versions of rated and imported city models with the same look: the hedge module,
the street lamp and the arena's small statues (the arena itself: tools/kit/arena_model.py --lite). Box, origin, facing,
materials and colours are the old model's; the mesh names keep the old ones' prefixes.

    python3 art/zespol/miasto/lzejsze/build.py [zywoplot] [latarnia] [posagi]

Writes <thing>.glb here (zywoplot, latarnia) and art/zespol/miasto/do_importu/city_arena<class>_lt_01.glb (posagi).
"""
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
IMPORT = os.path.join(ROOT, 'art', 'zespol', 'miasto', 'do_importu')
WHICH = [a for a in sys.argv[1:] if not a.startswith('-')] or ['zywoplot', 'latarnia', 'posagi']


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, hexc, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Roughness'].default_value = 0.9
    if emit:
        b.inputs['Emission Color'].default_value = (*c, 1)
        b.inputs['Emission Strength'].default_value = emit
    return m


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def add(name, bm, hexc, emit=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material(name.split('__')[0], hexc, emit))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export(objs, path):
    for o in objs:
        o.data.validate(clean_customdata=False)
    lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
    print('MODEL', os.path.basename(path), 'tris', sum(tris(o.data) for o in objs), 'meshes', len(objs),
          [(o.name, tris(o.data)) for o in objs], 'box', [round(v, 3) for v in lo], [round(v, 3) for v in hi])
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    return lo, hi


# ------------------------------------------------------------------------------------------------------------- hedge
def zywoplot():
    """From the rated ogrody/v5_zywoplot.glb itself, so every row, edge and end stays where it was: the shallow leaf
    facets of the clipped faces (0.02-0.1 deep) stay only on the most raised cells, tones next to each other are one mesh
    (foot, sides, top, sod) and the roots and the six fallen leaves under it go."""
    reset()
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', 'ogrody', 'v5_zywoplot.glb'))
    P = 'ogr_zywoplot_'
    parts = {'dol__Grass': ('#3A4F33', ('zyw5_d', 'zyw5_m')), 'bok__Grass': ('#4A633F', ('zyw5_l1',)),
             'gora__Grass': ('#567148', ('zyw5_l2', 'trawa5')), 'darn5__Grass': ('#495332', ('darn5', 'darn5_brzeg'))}
    src = {o.name.split('__')[0][len(P):]: o for o in bpy.data.objects if o.type == 'MESH'}
    for i, o in enumerate(src.values()):  # the new meshes take the old names
        o.name = o.data.name = 'src%d' % i
    # how many leaf facets stay in every tone
    keep = {'zyw5_d': 0, 'zyw5_m': 10, 'zyw5_l1': 24, 'zyw5_l2': 0}
    out = []
    for name, (hexc, tones) in parts.items():
        bm = bmesh.new()
        for tone in tones:
            b = bmesh.new()
            b.from_mesh(src[tone].data)
            b.transform(src[tone].matrix_world)
            if tone == 'trawa5':
                blades(bm, b)
                b.free()
                continue
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
            if tone in keep:
                mids = [v for v in b.verts if len(v.link_faces) == 4 and not v.is_boundary
                        and all(len(f.verts) == 3 for f in v.link_faces)]

                def height(v):
                    ring = [e.other_vert(v).co for e in v.link_edges]
                    return (v.co - sum(ring, Vector()) / len(ring)).length
                mids.sort(key=height)
                bmesh.ops.dissolve_verts(b, verts=mids[:max(0, len(mids) - keep[tone])])
                bmesh.ops.triangulate(b, faces=b.faces)
            me = bpy.data.meshes.new('t')
            b.to_mesh(me)
            b.free()
            bm.from_mesh(me)
        out.append(add(P + name, bm, hexc))
    for o in src.values():
        bpy.data.objects.remove(o)
    export(out, os.path.join(HERE, 'zywoplot.glb'))


def blades(bm, src):
    """The grass blades, two of every three, each from both sides (Roblox draws no backs)."""
    seen = {}
    for f in src.faces:
        key = tuple(sorted(tuple(round(c, 3) for c in v.co) for v in f.verts))
        seen.setdefault(key, [v.co.copy() for v in f.verts])
    for i, (_, co) in enumerate(sorted(seen.items())):
        if i % 3 == 2:
            continue
        for order in (co, co[::-1]):
            bm.faces.new([bm.verts.new(p) for p in order])


# -------------------------------------------------------------------------------------------------------------- lamp
def lathe(bm, prof, n, c=(0, 0), cap0=False, cap1=False, rot=None):
    """art miasto.latarnia lathe: rings (r, z); r = 0 a pole; n = 4: r is the half width of a square."""
    rot = math.pi / n if rot is None else rot
    k = 1 / math.cos(math.pi / n) if n == 4 else 1.0
    rings = []
    for r, z in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((c[0], c[1], z))])
        else:
            rings.append([bm.verts.new((c[0] + r * k * math.cos(rot + 2 * math.pi * i / n),
                                        c[1] + r * k * math.sin(rot + 2 * math.pi * i / n), z)) for i in range(n)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            if len(r0) == 1:
                bm.faces.new((r0[0], r1[j], r1[i]))
            elif len(r1) == 1:
                bm.faces.new((r0[i], r0[j], r1[0]))
            else:
                bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if cap0:
        bm.faces.new(rings[0][::-1])
    if cap1:
        bm.faces.new(rings[-1])


def tube(bm, pts, r, sides, taper=lambda t: 1.0, cap1=False):
    """A bar along a line in the XZ plane (y = 0)."""
    normal = Vector((0, 1, 0))
    rings = []
    for i, p in enumerate(pts):
        t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        b = t.cross(normal).normalized()
        rr = r * taper(i / (len(pts) - 1))
        rings.append([bm.verts.new(Vector(p) + (b * math.cos(a) + normal * math.sin(a)) * rr)
                      for a in (math.pi / sides + 2 * math.pi * s / sides for s in range(sides))])
    for r0, r1 in zip(rings, rings[1:]):
        for s in range(sides):
            q = (s + 1) % sides
            bm.faces.new((r0[s], r0[q], r1[q], r1[s]))
    if cap1:
        bm.faces.new(rings[-1])


def spiral(center, r0, a0, sweep, r1, steps):
    k = math.log(r0 / r1) / sweep
    return [(center[0] + r0 * math.exp(-k * s) * math.cos(a0 - s), 0.0,
             center[1] + r0 * math.exp(-k * s) * math.sin(a0 - s)) for s in (sweep * i / steps for i in range(steps + 1))]


def corner_box(bm, w, z0, z1, cut, bevel=0.0):
    """A square block with cut corners, `bevel` its top edge; no underside."""
    def ring(h, c, z):
        return [bm.verts.new(p + (z,)) for p in ((h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c),
                                                 (-h, -h + c), (-h + c, -h))]
    h = w / 2
    rings = [ring(h, cut, z0), ring(h, cut, z1 - bevel)]
    if bevel:
        rings.append(ring(h - bevel, cut * 0.6, z1))
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(8):
            j = (i + 1) % 8
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if bevel:
        bm.faces.new(rings[-1])


def latarnia():
    """art miasto.latarnia v01 `build_a` with fewer sides: post of 6 (its silhouette kept: 8 sides' mean radius), scrolls
    of three-sided bars in half the steps, one chain link, corner posts with their two outer faces. The two lighter
    stones are one mesh."""
    reset()
    M, G, S, D = (bmesh.new() for _ in range(4))
    corner_box(D, 1.9, 0.0, 0.42, 0.1, 0.1)
    corner_box(S, 1.42, 0.42, 1.27, 0.08)
    lathe(S, [(0.8, 1.26), (0.8, 1.36), (0.48, 1.56)], 4, cap1=True)
    q = 1.03
    lathe(M, [(0.38 * q, 1.5), (0.38 * q, 1.8), (0.17 * q, 2.3), (0.13 * q, 8.3)], 6)
    lathe(M, [(0.13, 5.0), (0.235 * q, 5.1), (0.235 * q, 5.26), (0.13, 5.36)], 6)
    lathe(M, [(0.21 * q, 8.29), (0.21 * q, 8.8), (0.11, 8.9)], 6, cap0=True)
    lathe(M, [(0.13, 8.84), (0.17, 9.3), (0.0, 9.9)], 5)
    ax, za = 1.95, 8.62
    tube(M, [(0.1, 0, za), (ax - 0.35, 0, za), (ax + 0.06, 0, za + 0.15)], 0.085, 4, cap1=True)
    tube(M, spiral((0.45, za + 0.3), 0.33, math.radians(-150), math.radians(330), 0.07, 7), 0.055, 3, lambda t: 1 - 0.4 * t)
    tube(M, spiral((0.46, za - 0.45), 0.75, math.radians(29.6), math.radians(520), 0.08, 13), 0.075, 3,
         lambda t: 1 - 0.45 * t)
    # the hanging lantern (lantern_head(cx, 0, 6.38, hw 0.4, h 1.0))
    cx, zb, hw, h = ax - 0.22, 6.38, 0.4, 1.0
    hb = hw * 0.8
    e, z1 = hb + 0.08, zb + 0.06
    zt = z1 + h
    lathe(M, [(0, zb - 0.36), (hb * 0.5, zb - 0.17), (e, zb - 0.03), (e, z1)], 4, (cx, 0), cap1=True)
    pw = 0.05
    for sx in (-1, 1):
        for sy in (-1, 1):  # an angle iron round the panes' corner
            a, b = Vector((cx + sx * hb, sy * hb, z1)), Vector((cx + sx * hw, sy * hw, zt))
            o, u, v = Vector((sx, sy, 0)) * 0.026, Vector((-sx, 0, 0)) * pw * 1.5, Vector((0, -sy, 0)) * pw * 1.5
            for d in (u, v):
                f = M.faces.new([M.verts.new(p) for p in (a + o, a + o + d, b + o + d, b + o)])
                f.normal_update()
                if f.normal.dot(Vector((0, sy, 0) if d is u else (sx, 0, 0))) < 0:
                    f.normal_flip()
    lathe(G, [(hb - 0.01, z1), (hw - 0.01, zt)], 4, (cx, 0))
    rh = 0.55 * h + 0.18
    ee = hw + 0.17
    lathe(M, [(hw + 0.06, zt - 0.06), (ee, zt + 0.06), (ee, zt + 0.12), (hw * 0.55, zt + rh * 0.55), (0.07, zt + rh + 0.05)],
          4, (cx, 0), cap0=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            base = Vector((cx + sx * (ee - 0.04), sy * (ee - 0.04), zt + 0.1))
            tip = M.verts.new(base + Vector((sx * 0.03, sy * 0.03, 0.202)))
            a0 = math.atan2(sy, sx)
            v = [M.verts.new(base + Vector((math.cos(a0 + t), math.sin(a0 + t), 0)) * 0.05) for t in (0, 2.094, 4.189)]
            for i in range(3):
                M.faces.new((v[i], v[(i + 1) % 3], tip))
    zball, rb = zt + rh + 0.122, 0.132
    lathe(M, [(0, zball - rb), (rb * 0.95, zball - rb * 0.35), (rb * 0.95, zball + rb * 0.35), (0, zball + rb)], 5, (cx, 0))
    # one link from the ball up into the arm
    zc, dz = zball + rb + 0.06, 0.12
    for y in (-0.025, 0.025):
        ring = [[M.verts.new((cx + x * q, y, zc + z * q)) for x, z in ((0.1, 0), (0, dz), (-0.1, 0), (0, -dz))]
                for q in (1.0, 0.55)]
        for i in range(4):
            j = (i + 1) % 4
            quad = (ring[0][i], ring[0][j], ring[1][j], ring[1][i])
            M.faces.new(quad if y < 0 else quad[::-1])
    export([add('kamien_ciemny__Slate', D, '#5E5C59'), add('kamien__Slate', S, '#94928E'),
            add('metal__SmoothPlastic', M, '#1E1E22'), add('szklo__Neon', G, '#FFB35C', 1.0)],
           os.path.join(HERE, 'latarnia.glb'))


# ----------------------------------------------------------------------------------------------------------- statues
def posagi():
    """The arena's champions for the 48 buttress niches (4 studs high; the eight big ones at the gates keep the full
    model), built anew from the same poses (posag.py), without the backs in the buttress. posagi.json: the box for the
    data (`small` of `statueModels`, written by tools/kit/arena_model.py)."""
    sys.path[:0] = [HERE, os.path.join(ROOT, 'art', 'zespol', 'pvp', 'arena')]
    import heroes
    import posag
    data = {}
    for cls in ('warrior', 'mage', 'hunter', 'cleric'):
        reset()
        name = 'city_arena%s_lt_01' % cls
        b = posag.build(heroes, cls, 8.6)
        out = [add('posag_braz__Metal', b['bronze'], '#4F4536'), add('posag_zloto__Foil', b['gilt'], '#C9A24A')]
        for o in out:
            for p in o.data.polygons:
                p.use_smooth = True
            o.data.set_sharp_from_angle(angle=math.radians(50))
        cube = bmesh.new()
        bmesh.ops.create_cube(cube, size=1.0, matrix=Matrix.Translation((0, 0, 0.5)))
        out.append(add(name + '__ref', cube, '#808080'))
        lo, hi = export(out, os.path.join(IMPORT, name + '.glb'))
        data[cls] = {'model': name, 'height': round(hi[2] - lo[2], 2),
                     'centre': [round((lo[0] + hi[0]) / 2, 2), round((lo[1] + hi[1]) / 2, 2), round(lo[2], 2)]}
    with open(os.path.join(HERE, 'posagi.json'), 'w') as f:
        json.dump(data, f, indent=1)


if 'zywoplot' in WHICH:
    zywoplot()
if 'latarnia' in WHICH:
    latarnia()
if 'posagi' in WHICH:
    posagi()
