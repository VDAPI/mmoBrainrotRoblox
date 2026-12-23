"""The pet pipeline (owner 2026-12-11: "remake the pets properly in Blender"): a spec module (spec_<pet>.py) gives the
skeleton, the soft shapes, the accessories (eyes, lids, scarf...), the paint and the fur; this builds

  signed distance field -> one smooth mesh (+ accessories) -> skin weights from the shapes' bones (smoothed over the
  mesh, 4 bones a vertex at most) -> UVs (the head gets more texels) -> every texel's 3D point -> painted colour map
  and fur normal map (computed in 3D: no seams) -> skeleton + skin -> GLB with the markers of Data/PetModels
  (pet_x__ref 1-stud cube at the feet, __up, __fwd) -> rig dump for the Lune tests (tools/anim/rigs/<id>.json, the
  `_v2` format of tests/QuadRigFk) -> preview renders (Cycles) for checking.

Modelling units are scaled by spec.SCALE into studs on export. Blender axes: +Z up, the pet faces +Y, right = +X.
"""

import json
import math
import os
import time

import bpy  # noqa: I001 (bpy before bmesh / mathutils)
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image
from scipy import sparse

import petkit as pk
import sdf
import texel as tx

PART_BODY, PART_EYE, PART_LID, PART_EXTRA = 0, 1, 2, 3


class Bone:
    def __init__(self, name, parent, head, tail, deform=True):
        self.name = name
        self.parent = parent
        self.head = np.asarray(head, dtype=np.float64)
        self.tail = np.asarray(tail, dtype=np.float64)
        self.deform = deform


def log(t0, *msg):
    print(f'[{time.time() - t0:6.1f}s]', *msg, flush=True)


# ---------------------------------------------------------------------------------------------------- accessories


def eye(name, centre, radius, gaze, bone, segments=32, rings=24, keep_deg=110.0):
    """An eyeball whose pole looks along `gaze` (the iris is painted round the pole); only its front cap (up to
    `keep_deg` from the pole) is kept: the rest is inside the head."""
    rot = sdf.rot_between((0, 0, 1), gaze)
    obj = pk.uv_sphere(name, centre, radius, segments, rings, rot=rot)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    g = Vector(np.asarray(gaze, dtype=np.float64) / np.linalg.norm(gaze))
    c = Vector(centre)
    lim = math.cos(math.radians(keep_deg))
    drop = [v for v in bm.verts if (v.co - c).normalized().dot(g) < lim]
    bmesh.ops.delete(bm, geom=drop, context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()
    return obj, PART_EYE, bone, {}


def lid(name, centre, radius, gaze, bone, open_deg=125.0, cover=(-80, 80), reach=150.0, segs=20, rings=12):
    """An upper eyelid: a shell slightly bigger than the eyeball that, closed, covers its front from the top down to
    `reach` degrees; it rests turned up and back by `open_deg` about the eye's side axis, hidden in the head above the
    eye (PetRig turns the lid bone down to blink). The `rim` float attribute is 1 at the lid's edge (painted dark)."""
    g = np.asarray(gaze, dtype=np.float64)
    g /= np.linalg.norm(g)
    side = np.cross(g, (0, 0, 1))
    side /= np.linalg.norm(side)
    up = np.cross(side, g)
    frame = np.stack([side, g, up], axis=1)  # local x = side, y = gaze, z = up
    turn = sdf.euler(rx=open_deg)
    rot = frame @ turn
    obj = pk.shell(name, (0, 0, 0), radius, rot, 0, reach, cover[0], cover[1], segs=segs, rings=rings)
    me = obj.data
    co = pk.coords(obj)
    local = co @ rot
    pol = np.degrees(np.arccos(np.clip(local[:, 2] / radius, -1, 1)))
    rim = np.clip((pol - (reach - 30)) / 30, 0, 1)
    at = me.attributes.new('rim', 'FLOAT', 'POINT')
    at.data.foreach_set('value', rim.astype(np.float32))
    me.transform(Matrix.Translation(Vector(centre)))
    return obj, PART_LID, bone, {}


# ------------------------------------------------------------------------------------------------------- weights


def adjacency(me, keep):
    """Row-normalised vertex adjacency (sparse) of the vertices in `keep`."""
    n = len(me.vertices)
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    e = e[keep[e[:, 0]] & keep[e[:, 1]]]
    rows = np.concatenate([e[:, 0], e[:, 1]])
    cols = np.concatenate([e[:, 1], e[:, 0]])
    a = sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n))
    deg = np.asarray(a.sum(axis=1)).ravel()
    deg[deg == 0] = 1
    return sparse.diags(1 / deg) @ a


def skin_weights(me, bone, part, k, iterations, top=4, sharp=None, parents=None):
    """One-hot weights from each vertex's bone, smoothed over the body's surface (accessories stay rigid), the
    strongest `top` kept and normalised. `sharp` = {bone index: iterations}: the split between that bone and its
    parent (`parents`) smoothed less (a jaw that opens on a clean mouth line)."""
    n = len(me.vertices)
    one = np.zeros((n, k))
    one[np.arange(n), bone] = 1.0
    body = part == PART_BODY
    a = adjacency(me, body)

    def smoothed(w0, its):
        w = w0.copy()
        for _ in range(its):
            sm = a @ w
            w[body] = 0.5 * w[body] + 0.5 * sm[body]
        return w

    w = smoothed(one, iterations)
    for b, its in (sharp or {}).items():
        p = parents[b]
        pair = one[:, [b, p]]
        sp = smoothed(pair, its)
        tot = w[:, b] + w[:, p]
        r = sp[:, 0] / np.maximum(sp.sum(axis=1), 1e-9)
        has = tot > 0
        w[has, b] = tot[has] * r[has]
        w[has, p] = tot[has] * (1 - r[has])
    order = np.argsort(-w, axis=1)
    cut = np.zeros_like(w)
    rows = np.arange(n)[:, None]
    cut[rows, order[:, :top]] = w[rows, order[:, :top]]
    cut[cut < 0.02] = 0
    s = cut.sum(axis=1, keepdims=True)
    s[s == 0] = 1
    return cut / s


# ------------------------------------------------------------------------------------------------------------ UVs


def uv_islands(bm, uv_layer):
    """Face islands of the UV map (faces joined across an edge whose UVs match)."""
    parent = list(range(len(bm.faces)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for e in bm.edges:
        fs = e.link_faces
        if len(fs) != 2:
            continue
        f0, f1 = fs
        ok = True
        for v in e.verts:
            uv0 = next(l[uv_layer].uv for l in f0.loops if l.vert == v)
            uv1 = next(l[uv_layer].uv for l in f1.loops if l.vert == v)
            if (uv0 - uv1).length > 1e-6:
                ok = False
                break
        if ok:
            a, b = find(f0.index), find(f1.index)
            if a != b:
                parent[a] = b
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(f.index), []).append(f)
    return list(groups.values())


def unwrap(obj, face_scale, own_uv=None, margin=0.006):
    """Smart UV projection, each island scaled by the mean of `face_scale` (per face) over its faces, packed."""
    pk.activate(obj)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0.0, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active
    if own_uv:
        own_uv(bm, uvl)
    for isl in uv_islands(bm, uvl):
        area = np.array([f.calc_area() for f in isl])
        sc = float((np.array([face_scale[f.index] for f in isl]) * area).sum() / max(area.sum(), 1e-12))
        if abs(sc - 1) < 1e-3:
            continue
        loops = [l for f in isl for l in f.loops]
        c = sum((l[uvl].uv for l in loops), Vector((0, 0))) / len(loops)
        for l in loops:
            l[uvl].uv = c + (l[uvl].uv - c) * sc
    bm.to_mesh(obj.data)
    bm.free()
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=margin, scale=True)
    bpy.ops.object.mode_set(mode='OBJECT')


# ---------------------------------------------------------------------------------------------------- texture ctx


class Ctx:
    """Every covered texel of the map: the surface point and what it belongs to (for spec.paint / spec.fur)."""

    def __init__(self, names, bones, pos, nrm, tan, bit, part, wts, floats, ao, cav, sample):
        self.names = names
        self.bones = bones
        self.by = {b.name: b for b in bones}
        self.P = pos
        self.N = nrm
        self.T = tan
        self.B = bit
        self.part = part
        self.W = wts
        self.f = floats
        self.ao = ao
        self.cav = cav
        self.sample = sample
        self.n = len(pos)

    def w(self, *names):
        out = np.zeros(self.n)
        for nm in names:
            if nm in self.names:
                out += self.W[:, self.names.index(nm)]
        return out

    def group(self, prefix):
        return self.w(*[nm for nm in self.names if nm.startswith(prefix)])

    def along(self, name, pts=None):
        """(t, dist): the texels' place along bone `name` (0 head .. 1 tail, unclamped) and distance from its axis."""
        b = self.by[name]
        h = b.head
        d = b.tail - b.head
        ln2 = float(d @ d)
        t = ((self.P if pts is None else pts) - h) @ d / ln2
        foot = h + np.outer(np.clip(t, 0, 1), d)
        dist = np.linalg.norm((self.P if pts is None else pts) - foot, axis=1)
        return t, dist

    def polyline(self, pts):
        """(s, dist): place along a polyline (0 start .. 1 end, by length) and distance from it."""
        pts = np.asarray(pts, dtype=np.float64)
        seg = pts[1:] - pts[:-1]
        lens = np.linalg.norm(seg, axis=1)
        cum = np.concatenate([[0], np.cumsum(lens)])
        best = np.full(self.n, np.inf)
        s = np.zeros(self.n)
        for i in range(len(seg)):
            t = np.clip((self.P - pts[i]) @ seg[i] / (lens[i] ** 2), 0, 1)
            foot = pts[i] + np.outer(t, seg[i])
            d = np.linalg.norm(self.P - foot, axis=1)
            better = d < best
            best[better] = d[better]
            s[better] = (cum[i] + t[better] * lens[i]) / cum[-1]
        return s, best


# -------------------------------------------------------------------------------------------------------- material


def material(name, albedo_path, normal_path, rough=0.8, mr_path=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(albedo_path)
    tex.image.colorspace_settings.name = 'sRGB'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if normal_path:
        nimg = nt.nodes.new('ShaderNodeTexImage')
        nimg.image = bpy.data.images.load(normal_path)
        nimg.image.colorspace_settings.name = 'Non-Color'
        nmap = nt.nodes.new('ShaderNodeNormalMap')
        nmap.space = 'TANGENT'
        nt.links.new(nimg.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = 0.0
    if mr_path:  # glTF's packed map: green = roughness, blue = metalness
        mimg = nt.nodes.new('ShaderNodeTexImage')
        mimg.image = bpy.data.images.load(mr_path)
        mimg.image.colorspace_settings.name = 'Non-Color'
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(mimg.outputs['Color'], sep.inputs['Color'])
        nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
        nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    return mat


def save_png(path, img, mask, srgb=True):
    """Texels (S, S, 3) floats 0..1, rows bottom-up (v), filled past the islands, written top-down."""
    full = tx.dilate(img, mask)
    data = np.clip(full * 255 + 0.5, 0, 255).astype(np.uint8)[::-1]
    Image.fromarray(data, 'RGB').save(path, optimize=True)


# ------------------------------------------------------------------------------------------------------- skeleton


def armature(bones, scale):
    data = bpy.data.armatures.new('PetArmature')
    arm = bpy.data.objects.new('PetArmature', data)
    bpy.context.scene.collection.objects.link(arm)
    pk.activate(arm)
    bpy.ops.object.mode_set(mode='EDIT')
    made = {}
    for b in bones:
        eb = data.edit_bones.new(b.name)
        eb.head = Vector(b.head * scale)
        eb.tail = Vector(b.tail * scale)
        eb.use_deform = b.deform
        if b.parent:
            eb.parent = made[b.parent]
            eb.use_connect = False
        made[b.name] = eb
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm


def bind(obj, arm, names, w):
    for i, nm in enumerate(names):
        col = w[:, i]
        idx = np.nonzero(col > 0)[0]
        if len(idx) == 0:
            continue
        vg = obj.vertex_groups.new(name=nm)
        for v in idx:
            vg.add([int(v)], float(col[v]), 'REPLACE')
    mod = obj.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    obj.parent = arm


def marker(name, centre, size):
    bpy.ops.mesh.primitive_cube_add(size=size, location=centre)
    o = bpy.context.object
    o.name = name
    o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def rig_dump(spec, bones, scale, lowest, path):
    """tools/anim/rigs/<id>.json in the `_v2` format of tests/QuadRigFk (Roblox axes: x, z, -y; feet at y = 0)."""

    def rb(p):
        p = np.asarray(p) * scale
        return [round(float(p[0]), 4), round(float(p[2] - lowest), 4), round(float(-p[1]), 4)]

    out = {
        'model': spec.ID,
        'source': 'tools/pets/build.py (Blender bpy, owner 2026-12-11 pet remake)',
        'units': 'studs',
        'frame': 'Blender->Roblox axes (Y up, Blender +Y front -> -Z); x, z from the pet__ref marker, y = 0 at the '
                 'lowest vertex',
        'size': None,
        'bones': [{'name': b.name, 'parent': b.parent, 'head': rb(b.head), 'tail': rb(b.tail)} for b in bones],
    }
    return out


# ---------------------------------------------------------------------------------------------------------- build


def build(spec, out_dir, size=1024, preview=True, views=None, pose=None, export=True, quick=False):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    pk.reset()
    bones = spec.skeleton()
    names = [b.name for b in bones]
    field = sdf.Field(spec.BOX[0], spec.BOX[1], spec.VOXEL * (1.6 if quick else 1.0))
    spec.shapes(field)
    log(t0, 'field', field.shape)
    body = pk.sdf_object(field, 'pet', spec.TRIS)
    own = pk.point_attr(body, 'own')
    missing = [t for t in field.tags if t not in names]
    assert not missing, f'shape tags without a bone: {missing}'
    lut = np.array([names.index(t) for t in field.tags], dtype=np.int32)
    root_body = names.index(spec.BODY_BONE)
    bidx = np.where(own >= 0, lut[np.clip(own, 0, None)], root_body)
    pk.tag_object(body, PART_BODY, 0)
    at = body.data.attributes['own']
    at.data.foreach_set('value', bidx.astype(np.int32))
    objs = [body]
    for obj, part, bone, _extra in spec.extras():
        pk.tag_object(obj, part, names.index(bone))
        objs.append(obj)
    log(t0, 'mesh', len(body.data.polygons), 'tris, accessories', len(objs) - 1)
    pet = pk.join(objs, spec.ID)
    me = pet.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    bone = pk.point_attr(pet, 'own')
    part = pk.point_attr(pet, 'part')
    sharp = {names.index(b): its for b, its in getattr(spec, 'SHARP', {}).items()}
    parents = {i: names.index(b.parent) for i, b in enumerate(bones) if b.parent}
    w = skin_weights(me, bone, part, len(bones), spec.SMOOTH, sharp=sharp, parents=parents)
    if hasattr(spec, 'skin'):  # a species' own touch: soft accessories, per-vertex paint attributes
        w = spec.skin(pet, bone, part, w)
    log(t0, 'weights')

    # UVs: more texels for the head and the eyes
    polys = len(me.polygons)
    pv = np.empty(polys * 3, dtype=np.int64)
    me.polygons.foreach_get('vertices', pv)
    pv = pv.reshape(-1, 3)
    detail = np.ones(len(bones))
    for nm, sc in spec.DETAIL.items():
        if nm in names:
            detail[names.index(nm)] = sc
    vscale = np.where(part == PART_EYE, spec.EYE_DETAIL, detail[bone])
    vscale = np.where(part == PART_LID, detail[names.index('Head')] if 'Head' in names else 1.0, vscale)
    face_scale = vscale[pv].mean(axis=1)
    unwrap(pet, face_scale, getattr(spec, 'own_uv', None), getattr(spec, 'UV_MARGIN', 0.006))
    log(t0, 'uv')

    # every texel's surface point
    me.calc_tangents(uvmap=me.uv_layers.active.name)
    nl = len(me.loops)
    lv = np.empty(nl, dtype=np.int64)
    me.loops.foreach_get('vertex_index', lv)
    uv = np.empty(nl * 2)
    me.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    ln = np.empty(nl * 3)
    me.corner_normals.foreach_get('vector', ln)
    ln = ln.reshape(-1, 3)
    lt = np.empty(nl * 3)
    me.loops.foreach_get('tangent', lt)
    lt = lt.reshape(-1, 3)
    ls = np.empty(nl)
    me.loops.foreach_get('bitangent_sign', ls)
    tris = np.arange(nl).reshape(-1, 3)
    tri_of, bary = tx.rasterise(uv, tris, size)
    mask = tri_of >= 0
    co = pk.coords(pet)
    P = tx.gather(co[lv], tris, tri_of, bary, mask)
    N = tx.gather(ln, tris, tri_of, bary, mask)
    N /= np.linalg.norm(N, axis=1)[:, None]
    T = tx.gather(lt, tris, tri_of, bary, mask)
    T = T - N * (T * N).sum(axis=1)[:, None]
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    S = np.sign(tx.gather(ls[:, None], tris, tri_of, bary, mask)[:, 0])
    S[S == 0] = 1
    B = np.cross(N, T) * S[:, None]
    tpart = part[lv[tris[tri_of[mask], 0]]]
    W = tx.gather(w[lv], tris, tri_of, bary, mask)
    floats = {}
    for a in me.attributes:
        if a.domain == 'POINT' and a.data_type == 'FLOAT' and not a.name.startswith('.'):
            vals = np.empty(len(me.vertices))
            a.data.foreach_get('value', vals)
            floats[a.name] = tx.gather(vals[lv][:, None], tris, tri_of, bary, mask)[:, 0]
    sample = tx.sdf_sampler(field)
    ao = tx.ambient(sample, P, N, step=spec.AO_STEP)
    cav = tx.cavity(sample, P, N, h=spec.AO_STEP * 0.4)
    ctx = Ctx(names, bones, P, N, T, B, tpart, W, floats, ao, cav, sample)
    log(t0, 'texels', ctx.n, 'ao', np.percentile(ao, [5, 25, 50, 75]).round(2), 'cav',
        np.percentile(cav, [5, 25, 50, 75]).round(2))

    tnorm = spec.fur(ctx)
    albedo = spec.paint(ctx)
    img = np.zeros((size, size, 3))
    img[mask] = albedo
    alb_path = os.path.join(out_dir, f'{spec.ID}_color.png')
    save_png(alb_path, img, mask)
    nimg = np.zeros((size, size, 3))
    nimg[..., 2] = 1
    nimg[mask] = tnorm
    nrm_path = os.path.join(out_dir, f'{spec.ID}_normal.png')
    save_png(nrm_path, nimg * 0.5 + 0.5, mask)
    mr_path = None
    if hasattr(spec, 'metal_rough'):
        mr = np.zeros((size, size, 3))
        mr[mask] = spec.metal_rough(ctx)
        mr_path = os.path.join(out_dir, f'{spec.ID}_mr.png')
        save_png(mr_path, mr, mask)
    log(t0, 'painted')

    mat = material(spec.ID, alb_path, nrm_path, spec.ROUGH, mr_path)
    me.materials.clear()
    me.materials.append(mat)
    for a in [a.name for a in me.attributes if a.name in ('own', 'part', 'rim') + getattr(spec, 'ATTRS', ())]:
        me.attributes.remove(me.attributes[a])

    # studs: the mesh and the skeleton scaled, the feet on z = 0
    me.transform(Matrix.Scale(spec.SCALE, 4))
    lowest = float(pk.coords(pet)[:, 2].min())
    arm = armature(bones, spec.SCALE)
    bind(pet, arm, names, w)
    log(t0, 'skinned')

    result = {'glb': None, 'dump': rig_dump(spec, bones, spec.SCALE, lowest, None)}
    co = pk.coords(pet)
    result['dump']['size'] = [round(float(co[:, 0].max() - co[:, 0].min()), 3),
                              round(float(co[:, 2].max() - co[:, 2].min()), 3),
                              round(float(co[:, 1].max() - co[:, 1].min()), 3)]
    if export:
        marks = [marker(f'{spec.ID}__ref', (0, 0, 0), 1.0), marker(f'{spec.ID}__up', (0, 0, 2), 0.25),
                 marker(f'{spec.ID}__fwd', (0, 2, 0), 0.25)]
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        for o in [pet, arm] + marks:
            o.select_set(True)
        glb = os.path.join(out_dir, f'{spec.ID}.glb')
        bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_apply=False,
                                  export_skins=True, export_influence_nb=4, export_animations=False,
                                  export_tangents=True, export_yup=True, export_armature_object_remove=True,
                                  export_materials='EXPORT', export_image_format='AUTO', export_def_bones=False,
                                  export_rest_position_armature=True)
        for o in marks:
            bpy.data.objects.remove(o)
        result['glb'] = glb
        with open(os.path.join(out_dir, f'{spec.ID}.json'), 'w') as fh:
            json.dump(result['dump'], fh, indent=1)
        log(t0, 'exported', os.path.getsize(glb) // 1024, 'KB')
    if preview:
        render(spec, pet, arm, out_dir, views, pose)
        log(t0, 'previews')
    result['pet'] = pet
    result['arm'] = arm
    return result


# ------------------------------------------------------------------------------------------------------- previews


def pose_turns(arm, turns):
    """Poses the armature by turns in model axes (Blender's), each about the bone's own joint and composed on its
    parent's like Logic/QuadPose: turns = {bone: [(axis 'x'|'y'|'z', degrees), ...]} (x = pitch, + swings a limb
    forward; z = yaw, + turns left; y = roll)."""
    bones = arm.data.bones
    world = {}
    head = {}
    for b in bones:  # parents come first in the armature's list
        r = Matrix.Identity(3)
        for axis, deg in turns.get(b.name, []):
            r = r @ Matrix.Rotation(math.radians(deg), 3, axis.upper())
        pr = world[b.parent.name] if b.parent else Matrix.Identity(3)
        w = pr @ r
        if b.parent:
            ph = head[b.parent.name]
            h = ph + pr @ (b.head_local - b.parent.head_local)
        else:
            h = b.head_local.copy()
        world[b.name] = w
        head[b.name] = h
    for b in bones:
        pb = arm.pose.bones[b.name]
        m = (world[b.name] @ b.matrix_local.to_3x3()).to_4x4()
        m.translation = head[b.name]
        pb.matrix = m
        bpy.context.view_layer.update()


def set_pose(arm, pose):
    """pose: {bone: (rx, ry, rz) degrees in the bone's own axes}."""
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
    for nm, ang in (pose or {}).items():
        pb = arm.pose.bones.get(nm)
        if pb:
            pb.rotation_euler = tuple(math.radians(a) for a in ang)
    bpy.context.view_layer.update()


def render(spec, pet, arm, out_dir, views=None, pose=None, name='preview', size=440, samples=20):
    if '__floor' not in bpy.data.objects:
        pk.preview_scene(bg='#8C96A3', sun=3.2)
    co = pk.coords(pet)
    lo, hi = co.min(axis=0), co.max(axis=0)
    c = (lo + hi) / 2
    ext = float(np.linalg.norm(hi - lo))
    if views is None:
        views = pk.orbit_views(tuple(c), ext * 1.25, ext * 0.25, 50, angles=(35, 90, 150, 215, 270, 330))
        head = spec.head_point() * spec.SCALE if hasattr(spec, 'head_point') else c
        hd = ext * 0.42
        views.append(((head[0] + hd * 0.35, head[1] + hd, head[2] + hd * 0.1), tuple(head), 60))
        views.append(((head[0] + hd, head[1] + hd * 0.2, head[2] + hd * 0.05), tuple(head), 60))
        views.append(((head[0] - hd * 0.6, head[1] + hd * 0.8, head[2] + hd * 0.35), tuple(head), 60))
    set_pose(arm, pose)
    path = os.path.join(out_dir, f'{spec.ID}_{name}.png')
    pk.render_views(path, views, size=size, samples=samples)
    return path
