"""Blender side of the pets (owner 2026-12-11): meshes from the signed distance field, accessories, UVs, the baked and
painted texture, the skeleton with computed skin weights, the GLB export and preview renders.

Blender units = studs. The pet faces +Y with +Z up (glTF's +Y up turns that into the game's front -Z, Data/PetModels).
"""

import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

# --------------------------------------------------------------------------------------------------------- scene


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(os.environ.get('PET_THREADS', 0)) or os.cpu_count() or 4
    # 'Standard' shows the painted colours as they are (closer to the game than AgX's filmic curve)
    sc.view_settings.view_transform = 'Standard'
    return sc


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(hex_colour):
    h = hex_colour.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float64)


def activate(obj):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)


# ---------------------------------------------------------------------------------------------------------- meshes


def mesh_object(name, verts, faces, attrs=None):
    """A mesh object from numpy arrays; `attrs` = {name: per-vertex int array} kept as point attributes."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set('co', np.asarray(verts, dtype=np.float32).ravel())
    faces = np.asarray(faces, dtype=np.int32)
    n = len(faces)
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', faces.ravel())
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    me.polygons.foreach_set('loop_total', np.full(n, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    for key, values in (attrs or {}).items():
        at = me.attributes.new(key, 'INT', 'POINT')
        at.data.foreach_set('value', np.asarray(values, dtype=np.int32))
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def keep_largest(obj, min_share=0.02):
    """Drops loose islands smaller than `min_share` of the vertices (marching cube crumbs)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    seen = set()
    islands = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        seen.add(v.index)
        isl = []
        while stack:
            cur = stack.pop()
            isl.append(cur)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        islands.append(isl)
    total = len(bm.verts)
    drop = [v for isl in islands if len(isl) < total * min_share for v in isl]
    if drop:
        bmesh.ops.delete(bm, geom=drop, context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()


def smooth_decimate(obj, target_tris, smooth_iter=4, smooth_factor=0.5):
    """Smooths the voxel stair steps away, then collapses to about `target_tris` triangles (shape-preserving)."""
    activate(obj)
    if smooth_iter:
        m = obj.modifiers.new('smooth', 'SMOOTH')
        m.factor = smooth_factor
        m.iterations = smooth_iter
        bpy.ops.object.modifier_apply(modifier=m.name)
    tris = len(obj.data.polygons)
    if tris > target_tris:
        m = obj.modifiers.new('decimate', 'DECIMATE')
        m.decimate_type = 'COLLAPSE'
        m.ratio = target_tris / tris
        m.use_collapse_triangulate = True
        m.use_symmetry = True
        m.symmetry_axis = 'X'
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.shade_smooth()


def sdf_object(field, name, target_tris, smooth_iter=4):
    verts, faces, own = field.mesh()
    obj = mesh_object(name, verts, faces, {'own': own})
    keep_largest(obj)
    smooth_decimate(obj, target_tris, smooth_iter)
    # the decimation moved vertices a little: read their owners again from the field
    co = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get('co', co)
    own = field.owner_at(co.reshape(-1, 3))
    at = obj.data.attributes.get('own') or obj.data.attributes.new('own', 'INT', 'POINT')
    at.data.foreach_set('value', own.astype(np.int32))
    return obj


def uv_sphere(name, centre, radius, segments=24, rings=16, scale=(1, 1, 1), rot=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    m = Matrix.Diagonal((*scale, 1.0))
    if rot is not None:
        m = Matrix(np.asarray(rot).tolist()).to_4x4() @ m
    m = Matrix.Translation(Vector(centre)) @ m
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in me.polygons:
        p.use_smooth = True
    return obj


def tube(name, points, radii, sides=8, cap=True):
    """A tube along a polyline (whiskers, claws, horns, tongue): rings of `sides` vertices, pointed or capped ends."""
    pts = [Vector(p) for p in points]
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            d = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            d = (pts[-1] - pts[-2]).normalized()
        else:
            d = ((pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u = d.cross(ref).normalized()
        w = d.cross(u).normalized()
        r = radii[i]
        if r <= 1e-5:
            rings.append([bm.verts.new(p)])
            continue
        ring = []
        for s in range(sides):
            a = 2 * math.pi * s / sides
            ring.append(bm.verts.new(p + (u * math.cos(a) + w * math.sin(a)) * r))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for s in range(len(b)):
                bm.faces.new((a[0], b[s], b[(s + 1) % len(b)]))
        elif len(b) == 1:
            for s in range(len(a)):
                bm.faces.new((a[s], b[0], a[(s + 1) % len(a)]))
        else:
            for s in range(len(a)):
                bm.faces.new((a[s], b[s], b[(s + 1) % len(b)], a[(s + 1) % len(a)]))
    if cap:
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            if len(ring) > 2:
                f = bm.faces.new(ring[::-1] if flip else ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in me.polygons:
        p.use_smooth = True
    return obj


def shell(name, centre, radius, axis_rot, theta0, theta1, phi0, phi1, segs=18, rings=8, thick=0.0):
    """A piece of a sphere (an eyelid): polar angle theta0..theta1 from the local +Z (up), azimuth phi0..phi1 about it
    (local +Y = forward), turned by `axis_rot` (3x3) and moved to `centre`."""
    bm = bmesh.new()
    grid = []
    for i in range(rings + 1):
        t = math.radians(theta0 + (theta1 - theta0) * i / rings)
        row = []
        for j in range(segs + 1):
            p = math.radians(phi0 + (phi1 - phi0) * j / segs)
            v = Vector((math.sin(t) * math.sin(p), math.sin(t) * math.cos(p), math.cos(t))) * radius
            row.append(bm.verts.new(v))
        grid.append(row)
    for i in range(rings):
        for j in range(segs):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    if thick > 0:
        geom = bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    m = Matrix.Translation(Vector(centre)) @ Matrix(np.asarray(axis_rot).tolist()).to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in me.polygons:
        p.use_smooth = True
    return obj


def tag_object(obj, part, bone_index, own_name='own'):
    """Every vertex of an accessory: its part id and its one bone (rigid skin)."""
    me = obj.data
    n = len(me.vertices)
    for key, value in (('part', part), (own_name, bone_index)):
        at = me.attributes.get(key) or me.attributes.new(key, 'INT', 'POINT')
        at.data.foreach_set('value', np.full(n, value, dtype=np.int32))


def join(objs, name):
    activate(objs[0])
    for o in objs[1:]:
        o.select_set(True)
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = name
    return obj


def point_attr(obj, key, dtype=np.int32):
    at = obj.data.attributes[key]
    out = np.empty(len(obj.data.vertices), dtype=dtype)
    at.data.foreach_get('value', out)
    return out


def coords(obj):
    co = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
    obj.data.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


# --------------------------------------------------------------------------------------------------------- renders


def _look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def preview_scene(bg='#9AA3AD', sun=3.0):
    sc = bpy.context.scene
    world = bpy.data.worlds.new('w')
    world.use_nodes = True
    bgnode = world.node_tree.nodes['Background']
    c = rgb(bg)
    bgnode.inputs['Color'].default_value = (*[lin(x) for x in c], 1)
    bgnode.inputs['Strength'].default_value = 0.9
    sc.world = world
    key = bpy.data.lights.new('key', 'SUN')
    key.energy = sun
    key.angle = math.radians(8)
    ko = bpy.data.objects.new('key', key)
    ko.rotation_euler = (math.radians(50), math.radians(-10), math.radians(-35))
    sc.collection.objects.link(ko)
    fill = bpy.data.lights.new('fill', 'SUN')
    fill.energy = sun * 0.25
    fo = bpy.data.objects.new('fill', fill)
    fo.rotation_euler = (math.radians(60), math.radians(20), math.radians(140))
    sc.collection.objects.link(fo)
    # a floor that only catches shadows
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.object
    floor.name = '__floor'
    floor.is_shadow_catcher = True
    sc.render.film_transparent = False
    cam_data = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def render_views(path, views, size=520, samples=24):
    """Renders each (camera position, target, lens) into one contact sheet PNG at `path`."""
    from PIL import Image

    sc = bpy.context.scene
    cam = sc.camera
    sc.render.resolution_x = size
    sc.render.resolution_y = size
    sc.cycles.samples = samples
    try:
        sc.cycles.use_denoising = True
    except AttributeError:
        pass
    tiles = []
    tmp = path + '.tile.png'
    for loc, target, lens in views:
        cam.location = Vector(loc)
        cam.data.lens = lens
        _look_at(cam, target)
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        tiles.append(Image.open(tmp).convert('RGB'))
    cols = min(len(tiles), 3)
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * size, rows * size), (40, 40, 40))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * size, (i // cols) * size))
    sheet.save(path)
    os.remove(tmp)
    return path


def orbit_views(centre, dist, height, lens=50, angles=(35, 90, 150, 210, 270, 330)):
    """Camera spots round the pet: azimuth 0 = in front (+Y)."""
    out = []
    for a in angles:
        r = math.radians(a)
        loc = (centre[0] + math.sin(r) * dist, centre[1] + math.cos(r) * dist, centre[2] + height)
        out.append((loc, centre, lens))
    return out


def clay(obj, hex_colour='#C9C2B8'):
    mat = bpy.data.materials.new('clay')
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']
    c = rgb(hex_colour)
    bsdf.inputs['Base Color'].default_value = (*[lin(x) for x in c], 1)
    bsdf.inputs['Roughness'].default_value = 0.6
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return mat


def ribbon(name, points, widths, thick, normal_hint):
    """A flat strip along a polyline (a scarf's end): `widths` per point, `thick` through, its face toward
    `normal_hint` (the strip's flat side)."""
    pts = [Vector(p) for p in points]
    hints = [Vector(h).normalized() for h in normal_hint] if np.ndim(normal_hint) == 2 else None
    hint = None if hints else Vector(normal_hint).normalized()
    bm = bmesh.new()
    rows = []
    for i, p in enumerate(pts):
        if hints:
            hint = hints[i]
        if i == 0:
            d = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            d = (pts[-1] - pts[-2]).normalized()
        else:
            d = ((pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()).normalized()
        sd = d.cross(hint).normalized()
        nm = sd.cross(d).normalized()
        w = widths[i] / 2
        t = thick / 2
        rows.append([bm.verts.new(p + sd * w + nm * t), bm.verts.new(p - sd * w + nm * t),
                     bm.verts.new(p - sd * w - nm * t), bm.verts.new(p + sd * w - nm * t)])
    for a, b in zip(rows[:-1], rows[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges], cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in me.polygons:
        p.use_smooth = True
    return obj


def crystal(name, centre, axis, length, radius, sides=6):
    """A double-pointed crystal (a bipyramid with a short prism) along `axis`."""
    ax = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    u = ax.cross(ref).normalized()
    w = ax.cross(u).normalized()
    c = Vector(centre)
    bm = bmesh.new()
    top = bm.verts.new(c + ax * length * 0.5)
    bot = bm.verts.new(c - ax * length * 0.5)
    ring_a, ring_b = [], []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        off = (u * math.cos(a) + w * math.sin(a)) * radius
        ring_a.append(bm.verts.new(c + off + ax * length * 0.12))
        ring_b.append(bm.verts.new(c + off - ax * length * 0.12))
    for k in range(sides):
        n = (k + 1) % sides
        bm.faces.new((ring_a[k], ring_a[n], top))
        bm.faces.new((ring_b[n], ring_b[k], bot))
        bm.faces.new((ring_b[k], ring_b[n], ring_a[n], ring_a[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj
