"""Mount gear modelling kit (bpy 5.3, headless). Roblox model space of the mount (studs, +Y up, head toward -Z, pivot on
the ground between the feet); Blender objects use (x, -z, y). Gear pieces are Blender objects tagged with a material
key and a bind rule; build_kit() textures, binds (weights from the nearest body vertices) and exports one skinned GLB
with the mount's own bones (same names and rest frames as Assets.Mounts.<mount>)."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d
import mountdata, paint

R2B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)

def rb(p):
    p = np.asarray(p, float); return p @ R2B.T

def br(p):
    p = np.asarray(p, float); return p @ R2B

# ---------------------------------------------------------------------------------------------------------- mount
GROUP_OVERRIDE = {
    'mount_horse': {},
    'mount_azgor': {'Head_0': 'neck', 'Head_1': 'neck', 'bone_5': 'limb', 'bone_8': 'limb', 'bone_11': 'limb', 'bone_15': 'limb'},
    'mount_grimrok': {'Spine_2': 'limb', 'bone_9': 'limb', 'bone_13': 'limb', 'bone_18': 'limb', 'bone_23': 'tail'},
    'mount_morvane': {'bone_2': 'tail', 'bone_3': 'tail', 'bone_27': 'torso', 'bone_28': 'limb', 'bone_33': 'limb', 'bone_26': 'torso',
                      'Spine_5': 'neck', 'Spine_6': 'neck', 'bone_13': 'head', 'bone_14': 'head', 'bone_15': 'neck', 'Spine_7': 'limb',
                      'Spine_8': 'limb', 'bone_21': 'limb', 'bone_22': 'limb'},
    'mount_vaelgrath': {'bone_22': 'tail', 'bone_23': 'tail'},
    'mount_royal': {'0_Right_Limb_0': 'torso', 'Head_0': 'torso', 'bone_20': 'neck', 'bone_21': 'limb', 'bone_22': 'limb', 'bone_23': 'limb',
                    'bone_24': 'limb', 'bone_25': 'limb', 'bone_26': 'limb', 'bone_27': 'limb', 'bone_28': 'limb', 'bone_29': 'wing',
                    'bone_30': 'wing', 'bone_31': 'wing', 'bone_32': 'wing', 'bone_2': 'torso', 'bone_3': 'torso', 'bone_4': 'tail'},
}

def group_of(mount, name):
    short = name.replace('tripo::', '')
    ov = GROUP_OVERRIDE.get(mount, {})
    if short in ov: return ov[short]
    if 'Limb' in short: return 'limb'
    if short.startswith('Tail'): return 'tail'
    if short.startswith('Head'): return 'head'
    return 'torso'

class Mount:
    def __init__(self, name):
        self.name = name
        d = mountdata.load(name); self.d = d
        self.pos = d['pos']; self.faces = d['faces']
        self.em_bones = d['em_bones']
        self.bone_names = [b['name'] for b in d['bones']]
        # vertex weights as dense (V, nb) over em_bones index -> remap to bone list order
        nb = len(self.em_bones)
        W = np.zeros((len(self.pos), nb))
        idx = np.arange(len(self.pos))
        W[idx, d['b1']] += d['w1']; W[idx, d['b2']] += 1 - d['w1']
        self.W = W
        self.dom = np.argmax(W, 1)
        self.groups = np.array([group_of(name, self.em_bones[i]) for i in range(nb)])
        self.vgroup = self.groups[self.dom]
        self._trees = {}

    def bone(self, short):
        for b in self.d['bones']:
            if b['name'].replace('tripo::', '') == short: return b
        raise KeyError(short)

    def bpos(self, short):
        return self.bone(short)['world'][:3, 3].copy()

    def select(self, groups=None, ymin=None, ymax=None, zmin=None, zmax=None, xabs=None):
        m = np.ones(len(self.pos), bool)
        if groups is not None: m &= np.isin(self.vgroup, list(groups))
        p = self.pos
        if ymin is not None: m &= p[:, 1] >= ymin
        if ymax is not None: m &= p[:, 1] <= ymax
        if zmin is not None: m &= p[:, 2] >= zmin
        if zmax is not None: m &= p[:, 2] <= zmax
        if xabs is not None: m &= np.abs(p[:, 0]) <= xabs
        return m

    def tree(self, key, mask):
        if key not in self._trees:
            ids = np.nonzero(mask)[0]; self._trees[key] = (cKDTree(self.pos[ids]), ids)
        return self._trees[key]

    def weights_for(self, pts, mask_key, mask, k=6):
        tr, ids = self.tree(mask_key, mask)
        k = min(k, len(ids))
        dist, ii = tr.query(pts, k=k)
        if k == 1: dist = dist[:, None]; ii = ii[:, None]
        w = 1.0 / (dist + 0.03) ** 2; w /= w.sum(1, keepdims=True)
        Wb = np.einsum('nk,nkb->nb', w, self.W[ids[ii]])
        return Wb  # (n, nb) over em_bones

# ---------------------------------------------------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

TRI_BUDGET = 18500
PIECES = []  # (object, mat key, bind dict)

def new_obj(name, verts_r, faces, uv=None, mat='metal', bind=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(rb(verts_r).tolist(), [], [list(f) for f in faces])
    me.update()
    if uv is not None:
        uvl = me.uv_layers.new(name='UV')
        loops = np.array([l.vertex_index for l in me.loops])
        uvl.data.foreach_set('uv', np.asarray(uv, float)[loops].ravel())
    for f in me.polygons: f.use_smooth = smooth
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    PIECES.append({'ob': ob, 'mat': mat, 'bind': bind or {}})
    return ob

def add_mod(ob, kind, **kw):
    m = ob.modifiers.new(kind.lower(), kind)
    for k, v in kw.items(): setattr(m, k, v)
    return m

def apply_all(ob):
    bpy.context.view_layer.objects.active = ob
    for m in list(ob.modifiers):
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier=m.name)

def grid_faces(nu, nv, closed_u=False):
    f = []
    for j in range(nv - 1):
        for i in range(nu - (0 if closed_u else 1)):
            a = j * nu + i; b = j * nu + (i + 1) % nu
            f.append((a, b, b + nu, a + nu))
    return f

def grid_obj(name, P, mat, bind=None, uv_rect=None, flip=False, smooth=True, mirror_v=False, u_scale=1.0):
    """P (nv, nu, 3) Roblox points -> quad grid object with uv (u across i, v down j) in [0,1]. mirror_v: v = 0 in the
    middle row (the spine of a drape) and 1 at both edges (the hems)."""
    nv, nu, _ = P.shape
    f = grid_faces(nu, nv)
    if flip: f = [tuple(reversed(x)) for x in f]
    uu, vv = np.meshgrid(np.linspace(0, 1, nu) * u_scale, np.linspace(0, 1, nv))
    if mirror_v: vv = np.abs(vv * 2 - 1)
    uv = np.stack([uu.ravel(), 1 - vv.ravel()], 1)  # blender uv (v up)
    return new_obj(name, P.reshape(-1, 3), f, uv, mat, bind, smooth)

def orient_out(ob, center_r=None, direction_r=None):
    """Flip all faces if most face normals point toward `center` (or against `direction`)."""
    me = ob.data
    n = np.array([br(np.array(p.normal)) for p in me.polygons]); c = np.array([br(np.array(p.center)) for p in me.polygons])
    if direction_r is not None: s = (n @ np.asarray(direction_r, float)).mean()
    else: s = ((c - np.asarray(center_r, float)) * n).sum(1).mean()
    if s < 0:
        bm = bmesh.new(); bm.from_mesh(me)
        for f in bm.faces: f.normal_flip()
        bm.to_mesh(me); bm.free()

def solidify(ob, t, offset=1.0, rim=True):
    add_mod(ob, 'SOLIDIFY', thickness=t, offset=offset, use_rim=rim, use_even_offset=False, use_quality_normals=True)

def subsurf(ob, lv=1):
    add_mod(ob, 'SUBSURF', levels=lv, render_levels=lv)

def bevel(ob, w=0.02, seg=2):
    add_mod(ob, 'BEVEL', width=w, segments=seg, limit_method='ANGLE', use_clamp_overlap=True)

# ---------------------------------------------------------------------------------------------------------- envelopes
def barrel(m, z0, z1, yc, mask, nz=36, nt=72, pct=96, sz=1.2, st=2.0):
    """Outer radius r(z, theta) of the masked body around the line (0, yc(z), z); theta 0 = +x, 90 = up."""
    p = m.pos[mask]
    zs = np.linspace(z0, z1, nz); ts = np.linspace(0, 2 * math.pi, nt, endpoint=False)
    dz = (z1 - z0) / (nz - 1) * 0.9
    ycz = np.array([yc(z) if callable(yc) else yc for z in zs])
    R = np.full((nz, nt), np.nan)
    for i, z in enumerate(zs):
        s = p[np.abs(p[:, 2] - z) < dz]
        if len(s) == 0: continue
        dx = s[:, 0]; dy = s[:, 1] - ycz[i]
        r = np.hypot(dx, dy); a = np.mod(np.arctan2(dy, dx), 2 * math.pi)
        b = (a / (2 * math.pi) * nt).astype(int) % nt
        for j in range(nt):
            rr = r[b == j]
            if len(rr): R[i, j] = np.percentile(rr, pct)
    # fill gaps along theta then z
    for i in range(nz):
        row = R[i]
        if np.all(np.isnan(row)): continue
        good = ~np.isnan(row); xs = np.nonzero(good)[0]
        R[i] = np.interp(np.arange(nt), np.concatenate([xs - nt, xs, xs + nt]), np.tile(row[good], 3))
    for j in range(nt):
        col = R[:, j]; good = ~np.isnan(col)
        if good.any(): R[:, j] = np.interp(np.arange(nz), np.nonzero(good)[0], col[good])
    raw = R.copy()
    Rs = gaussian_filter1d(gaussian_filter1d(R, st, axis=1, mode='wrap'), sz, axis=0, mode='nearest')
    Rs = np.maximum(Rs, gaussian_filter1d(raw, 0.8, axis=1, mode='wrap') * 0.985)
    Rs = gaussian_filter1d(gaussian_filter1d(Rs, 1.0, axis=1, mode='wrap'), 0.8, axis=0, mode='nearest')
    return {'zs': zs, 'ts': ts, 'R': Rs, 'yc': ycz}

def env_point(env, z, t, off=0.0):
    zs, ts, R, yc = env['zs'], env['ts'], env['R'], env['yc']
    fi = np.interp(z, zs, np.arange(len(zs)))
    i0 = int(np.clip(math.floor(fi), 0, len(zs) - 2)); fz = fi - i0
    tt = (t % (2 * math.pi)) / (2 * math.pi) * len(ts); j0 = int(math.floor(tt)) % len(ts); j1 = (j0 + 1) % len(ts); ft = tt - math.floor(tt)
    r = (R[i0, j0] * (1 - ft) + R[i0, j1] * ft) * (1 - fz) + (R[i0 + 1, j0] * (1 - ft) + R[i0 + 1, j1] * ft) * fz
    y = yc[i0] * (1 - fz) + yc[i0 + 1] * fz
    r += off
    return np.array([math.cos(t) * r, y + math.sin(t) * r, z])

def drape(env, z0, z1, hem, off=0.03, nz=40, nacross=46, t_top=0.0, flare=0.12, folds=0.0, fold_n=7, side_only=False,
          hem_wave=0.0, front_curve=0.0, back_curve=0.0, arc=None):
    """A cloth over the barrel from the left hem over the top to the right hem: follows the envelope down to its widest
    point each side, then falls (with a flare) to y = hem(z). Returns P (nacross, nz, 3) with i across (left hem ->
    right hem) as rows."""
    zs = np.linspace(z0, z1, nz)
    rows = []
    for k, z in enumerate(zs):
        u = k / (nz - 1)
        hz = hem(z) if callable(hem) else hem
        hz += front_curve * (1 - u) ** 2 + back_curve * u ** 2
        pts_side = {}
        path = []
        # right side: theta from 90 deg (top) down to the widest point (max x), then vertical drop
        for side in (1, -1):
            ts = np.linspace(math.pi / 2, (0 if side == 1 else math.pi), 40)
            if arc is not None:
                ts = np.linspace(math.pi / 2, (math.pi / 2 - arc) if side == 1 else (math.pi / 2 + arc), 40)
            ps = np.array([env_point(env, z, t, off) for t in ts])
            # stop at the widest point (max |x|) or at the hem height
            ix = int(np.argmax(np.abs(ps[:, 0]))) if arc is None else len(ps) - 1
            ps = ps[:ix + 1]
            ps = ps[ps[:, 1] >= hz - 1e-3] if (ps[:, 1] >= hz).any() else ps[:1]
            last = ps[-1]
            drop = []
            if last[1] > hz + 0.02 and not (arc is not None):
                n = max(2, int((last[1] - hz) / 0.08))
                for q in np.linspace(0, 1, n + 1)[1:]:
                    y = last[1] + (hz - last[1]) * q
                    x = last[0] + side * flare * q ** 1.5
                    drop.append([x, y, z])
            full = np.vstack([ps, np.array(drop)]) if drop else ps
            pts_side[side] = full
        left = pts_side[-1][::-1]; right = pts_side[1]
        path = np.vstack([left, right[1:]])
        # resample by arc length
        seg = np.linalg.norm(np.diff(path, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
        top_s = s[len(left) - 1]
        q = np.linspace(0, s[-1], nacross)
        P = np.stack([np.interp(q, s, path[:, c]) for c in range(3)], 1)
        # folds: ripple the hanging part outward
        if folds > 0:
            depth = np.clip((P[:, 1].max() - P[:, 1]) / max(1e-3, P[:, 1].max() - hz), 0, 1)
            w = math.sin(z * fold_n * 2 * math.pi / max(1e-3, (z1 - z0))) * folds * depth ** 1.2
            P[:, 0] += np.sign(P[:, 0]) * w
        if hem_wave > 0:
            P[:, 1] += hem_wave * math.sin(u * math.pi * 6) * (P[:, 1] < hz + 0.05)
        rows.append(P)
    return np.stack(rows, 1)  # (nacross, nz, 3)

def ring_panel(env_fn, path_pts, half_angle, off, nt=24, top_dir=(0, 1, 0)):
    """A band over a curved path (neck/head): at each path point a cross-section arc +-half_angle around `top_dir`
    using radius function env_fn(i, angle). Returns P (nt, n, 3)."""
    pass

def tube_ring(pts, normals, ups, radius_fn, angles):
    pass

def heightfield(m, mask, center, ndir, adir, width, height, nu=26, nv=26, off=0.04, pct=97, rad=0.12, shape=None,
                smooth=1.2, maxh=None):
    """Projects a grid in the plane through `center` (axes a = adir, b = ndir x adir) onto the outer body surface along
    ndir (outward). shape(u, v) -> (a, b) in [-1, 1] maps to plane coords scaled by width/2, height/2 (default:
    rectangle). Returns P (nv, nu, 3)."""
    n = np.asarray(ndir, float); n /= np.linalg.norm(n)
    a = np.asarray(adir, float); a -= n * (a @ n); a /= np.linalg.norm(a)
    b = np.cross(n, a)
    p = m.pos[mask] - np.asarray(center, float)
    pa, pb, pn = p @ a, p @ b, p @ n
    tr = cKDTree(np.stack([pa, pb], 1))
    U, V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv))
    if shape is not None:
        A, B = shape(U, V)
    else:
        A, B = U, V
    A = A * width / 2; B = B * height / 2
    H = np.full(A.shape, np.nan)
    for (j, i), _ in np.ndenumerate(A):
        ids = tr.query_ball_point([A[j, i], B[j, i]], rad)
        if ids: H[j, i] = np.percentile(pn[ids], pct)
    good = ~np.isnan(H)
    if not good.any(): raise RuntimeError('heightfield found no body')
    # fill holes with nearest
    if not good.all():
        gi = np.argwhere(good); bi = np.argwhere(~good)
        t2 = cKDTree(gi); _, nn = t2.query(bi)
        H[~good] = H[tuple(gi[nn].T)]
    raw = H.copy()
    H = gaussian_filter(H, smooth, mode='nearest')
    H = np.maximum(H, gaussian_filter(raw, 0.6, mode='nearest') - 0.01)
    H = gaussian_filter(H, 0.7, mode='nearest')
    if maxh is not None: H = np.minimum(H, maxh)
    P = np.asarray(center)[None, None] + A[..., None] * a + B[..., None] * b + (H + off)[..., None] * n
    return P

def disc_shape(U, V):
    return U * np.sqrt(np.clip(1 - V ** 2 / 2, 0, 1)), V * np.sqrt(np.clip(1 - U ** 2 / 2, 0, 1))

def strip_shape(top, bottom):
    """u across in [-1, 1]; b runs from bottom(u) to top(u) (both in [-1, 1])."""
    def f(U, V):
        t = (V + 1) / 2
        return U, bottom(U) * (1 - t) + top(U) * t
    return f

# ---------------------------------------------------------------------------------------------------------- curves
def polyline_obj(name, pts_r, radius, mat, bind=None, radii=None, caps=True, res=6, smooth=True, closed=False):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = max(1, res // 2)
    cu.use_fill_caps = caps; cu.resolution_u = 2
    sp = cu.splines.new('POLY'); P = rb(pts_r); sp.points.add(len(P) - 1)
    for k, p in enumerate(P):
        sp.points[k].co = (p[0], p[1], p[2], 1); sp.points[k].radius = 1.0 if radii is None else float(radii[k])
    sp.use_cyclic_u = closed
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True)
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active
    for f in ob.data.polygons: f.use_smooth = smooth
    PIECES.append({'ob': ob, 'mat': mat, 'bind': bind or {}})
    return ob

def flat_band(name, pts_r, normals_r, width, thick, mat, bind=None, uv_len=1.0):
    """A flat strap along a polyline lying on a surface (normals): width across, thickness outward."""
    pts = np.asarray(pts_r, float); nrm = np.asarray(normals_r, float)
    tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-9
    side = np.cross(tan, nrm); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    P = np.stack([pts - side * width / 2, pts + side * width / 2], 0)
    ob = grid_obj(name, P, mat, bind)
    solidify(ob, thick, 1.0)
    return ob

def resample(pts, n):
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    q = np.linspace(0, s[-1], n); return np.stack([np.interp(q, s, pts[:, c]) for c in range(3)], 1)

def catmull(pts, n=40):
    pts = np.asarray(pts, float); P = np.vstack([pts[0] * 2 - pts[1], pts, pts[-1] * 2 - pts[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, max(2, n // (len(pts) - 1)), endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1]); return np.array(out)

# ---------------------------------------------------------------------------------------------------------- primitives
def _finish(ob, mat, bind):
    for f in ob.data.polygons: f.use_smooth = True
    PIECES.append({'ob': ob, 'mat': mat, 'bind': bind or {}})
    return ob

def _xf(ob, loc_r, rot=None, scale=None):
    """rot: 3x3 matrix in Roblox axes mapping local (x, y, z) -> world."""
    M = np.eye(4)
    Rr = np.eye(3) if rot is None else np.asarray(rot, float)
    S = np.eye(3) if scale is None else np.diag(scale)
    Rb = R2B @ Rr @ S @ R2B.T
    M[:3, :3] = Rb; M[:3, 3] = rb(loc_r)
    ob.data.transform(Matrix(M.tolist())); ob.data.update()

def look_rot(fwd, up=(0, 1, 0)):
    """Rotation whose local +Y points along fwd (Roblox), local +Z ~ up projection."""
    y = np.asarray(fwd, float); y /= np.linalg.norm(y)
    u = np.asarray(up, float)
    if abs(u @ y) > 0.98: u = np.array([1.0, 0, 0])
    x = np.cross(y, u); x /= np.linalg.norm(x); z = np.cross(x, y)
    return np.stack([x, y, z], 1)

def prim(kind, name, loc_r, mat, bind=None, rot=None, scale=None, **kw):
    bm = bmesh.new()
    if kind == 'sphere': bmesh.ops.create_uvsphere(bm, u_segments=kw.get('seg', 16), v_segments=kw.get('rings', 10), radius=1.0)
    elif kind == 'cyl': bmesh.ops.create_cone(bm, cap_ends=True, segments=kw.get('seg', 16), radius1=1.0, radius2=kw.get('r2', 1.0), depth=1.0)
    elif kind == 'cone': bmesh.ops.create_cone(bm, cap_ends=True, segments=kw.get('seg', 12), radius1=1.0, radius2=kw.get('tip', 0.0), depth=1.0)
    elif kind == 'cube': bmesh.ops.create_cube(bm, size=1.0)
    elif kind == 'torus':
        R, r = kw.get('R', 1.0), kw.get('r', 0.2); su, sv = kw.get('su', 24), kw.get('sv', 8)
        verts = []
        for i in range(su):
            a = i / su * 2 * math.pi
            for j in range(sv):
                b = j / sv * 2 * math.pi
                verts.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        for i in range(su):
            for j in range(sv):
                a = verts[i * sv + j]; b2 = verts[((i + 1) % su) * sv + j]; c = verts[((i + 1) % su) * sv + (j + 1) % sv]; d = verts[i * sv + (j + 1) % sv]
                bm.faces.new((a, b2, c, d))
    elif kind == 'ico': bmesh.ops.create_icosphere(bm, subdivisions=kw.get('sub', 1), radius=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    # bmesh primitives are built in Blender axes (z up); express the local frame in Roblox axes: local z (blender)
    # = up -> we want local +Y (Roblox up) == blender local z. Convert: verts are blender-local; map to roblox local.
    v = np.array([vv.co[:] for vv in me.vertices]); vr = v[:, [0, 2, 1]] * np.array([1, 1, -1])  # blender local (x,y,z)->(x,z,-y)
    me.vertices.foreach_set('co', vr.ravel()); me.update()
    # now local coords are in "roblox-local" numbers sitting in blender verts; apply roblox transform then convert
    Rr = np.eye(3) if rot is None else np.asarray(rot, float)
    S = np.eye(3) if scale is None else np.diag(np.broadcast_to(np.asarray(scale, float), 3))
    w = (vr @ S.T) @ Rr.T + np.asarray(loc_r, float)
    me.vertices.foreach_set('co', rb(w).ravel()); me.update()
    # fix winding after mirroring axes (det of the swap is -1)
    bm = bmesh.new(); bm.from_mesh(me)
    for f in bm.faces: f.normal_flip()
    bm.normal_update(); bm.to_mesh(me); bm.free()
    return _finish(ob, mat, bind)

def spike(name, base_r, dir_r, length, radius, mat, bind=None, seg=8, bend=0.0, up=(0, 1, 0)):
    """Cone from base along dir (a horn when bend > 0: a tapered curved tube)."""
    d = np.asarray(dir_r, float); d /= np.linalg.norm(d)
    if bend == 0:
        return prim('cone', name, np.asarray(base_r) + d * length / 2, mat, bind, rot=look_rot(d, up), scale=(radius, length, radius), seg=seg)
    u = np.asarray(up, float); side = np.cross(d, u)
    if np.linalg.norm(side) < 1e-6: side = np.array([1.0, 0, 0])
    curl = np.cross(side / np.linalg.norm(side), d)
    pts = [np.asarray(base_r) + d * length * t + curl * bend * length * t * t for t in np.linspace(0, 1, 10)]
    radii = np.linspace(1, 0.05, 10)
    return polyline_obj(name, pts, radius, mat, bind, radii=radii)

def crystal(name, base_r, dir_r, length, radius, mat, bind=None):
    d = np.asarray(dir_r, float); d /= np.linalg.norm(d)
    bm = bmesh.new(); n = 6; L = length; r = radius
    ring0 = [bm.verts.new((math.cos(i / n * 2 * math.pi) * r, math.sin(i / n * 2 * math.pi) * r, 0.0)) for i in range(n)]
    ring1 = [bm.verts.new((math.cos(i / n * 2 * math.pi) * r * 0.95, math.sin(i / n * 2 * math.pi) * r * 0.95, L * 0.72)) for i in range(n)]
    tip = bm.verts.new((0, 0, L)); bot = bm.verts.new((0, 0, -r * 0.6))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i])); bm.faces.new((ring1[i], ring1[j], tip)); bm.faces.new((ring0[j], ring0[i], bot))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    v = np.array([vv.co[:] for vv in me.vertices])
    R = look_rot(d)  # local +Y along d
    loc = v[:, [0, 2, 1]]  # crystal axis z -> local y
    w = loc @ R.T + np.asarray(base_r, float)
    me.vertices.foreach_set('co', rb(w).ravel()); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = _finish(ob, mat, bind)
    for f in ob.data.polygons: f.use_smooth = False
    return ob

def rivets(name, pts_r, normals_r, r, mat, bind=None):
    obs = []
    for k, (p, n) in enumerate(zip(pts_r, normals_r)):
        obs.append(prim('sphere', f'{name}{k}', p, mat, bind, rot=look_rot(n), scale=(r, r * 0.55, r), seg=8, rings=5))
    return obs

def feather_obj(name, base_r, dir_r, side_r, length, width, mat, bind=None, curl=0.25, n=8):
    """A flat tapered feather blade (a thin solid) from base along dir, spread across side, curling back."""
    d = np.asarray(dir_r, float); d /= np.linalg.norm(d); s = np.asarray(side_r, float); s /= np.linalg.norm(s)
    back = np.cross(s, d)
    P = []
    for t in np.linspace(0, 1, n):
        c = np.asarray(base_r) + d * length * t + back * curl * length * t * t
        w = width * math.sin(math.pi * min(1, t * 1.05 + 0.08)) * (1 - 0.3 * t)
        P.append([c - s * w / 2, c + s * w / 2])
    P = np.array(P).transpose(1, 0, 2)
    ob = grid_obj(name, P, mat, bind)
    solidify(ob, 0.015, 0)
    return ob

# ---------------------------------------------------------------------------------------------------------- flag
def flag(name, top_left_r, along_r, down_r, width, length, mat, bind=None, wave=0.06, tails=0, nu=12, nv=18, wave_dir=None):
    """A hanging cloth (u across along `along`, v down along `down`), sine waves in the normal; tails: swallowtail
    notch depth fraction."""
    a = np.asarray(along_r, float); a /= np.linalg.norm(a); dn = np.asarray(down_r, float); dn /= np.linalg.norm(dn)
    nrm = np.cross(a, dn) if wave_dir is None else np.asarray(wave_dir, float)
    P = np.zeros((nv, nu, 3))
    for j in range(nv):
        v = j / (nv - 1)
        for i in range(nu):
            u = i / (nu - 1)
            L = length
            if tails > 0:
                L = length * (1 - tails * (1 - abs(u - 0.5) * 2))
            p = np.asarray(top_left_r) + a * width * u + dn * L * v
            p = p + nrm * wave * math.sin(u * math.pi * 2.2 + v * 2.5) * (0.3 + v)
            P[j, i] = p
    ob = grid_obj(name, P, mat, bind)
    solidify(ob, 0.02, 0)
    return ob

# ---------------------------------------------------------------------------------------------------------- texture
def apply_uv(ob, rect, mode):
    """Map the object's uv into the atlas rect (u0, v0, u1, v1 with v from the image top). mode 'param' keeps the
    object's own 0..1 uv; 'smart' unwraps first."""
    me = ob.data
    if mode == 'smart' or not me.uv_layers:
        if not me.uv_layers: me.uv_layers.new(name='UV')
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.selected_objects: o.select_set(False)
        ob.select_set(True)
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02, scale_to_bounds=True)
            bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.zeros(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    if mode == 'param':
        uv = np.clip(uv, 0, 1)
    u0, v0, u1, v1 = rect
    # blender uv v up; atlas rect v from top -> blender v = 1 - v
    out = np.stack([u0 + uv[:, 0] * (u1 - u0), (1 - v1) + uv[:, 1] * (v1 - v0)], 1)
    me.uv_layers.active.data.foreach_set('uv', out.ravel())

def make_material(name, color_png, normal_png, mr_png):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(color_png)
    nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    mr = nt.nodes.new('ShaderNodeTexImage'); mr.image = bpy.data.images.load(mr_png); mr.image.colorspace_settings.name = 'Non-Color'
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(mr.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    nm = nt.nodes.new('ShaderNodeTexImage'); nm.image = bpy.data.images.load(normal_png); nm.image.colorspace_settings.name = 'Non-Color'
    nmap = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm.outputs['Color'], nmap.inputs['Color']); nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    return mat

# ---------------------------------------------------------------------------------------------------------- build
import json, struct

def _orth(R):
    U, _, Vt = np.linalg.svd(R); M = U @ Vt
    if np.linalg.det(M) < 0: U[:, -1] *= -1; M = U @ Vt
    return M

def _quat(R):
    R = _orth(R); t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2; w = 0.25 * s; x = (R[2, 1] - R[1, 2]) / s; y = (R[0, 2] - R[2, 0]) / s; z = (R[1, 0] - R[0, 1]) / s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2; w = (R[2, 1] - R[1, 2]) / s; x = 0.25 * s; y = (R[0, 1] + R[1, 0]) / s; z = (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2; w = (R[0, 2] - R[2, 0]) / s; x = (R[0, 1] + R[1, 0]) / s; y = 0.25 * s; z = (R[1, 2] + R[2, 1]) / s
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2; w = (R[1, 0] - R[0, 1]) / s; x = (R[0, 2] + R[2, 0]) / s; y = (R[1, 2] + R[2, 1]) / s; z = 0.25 * s
    q = np.array([x, y, z, w]); return q / np.linalg.norm(q)

def mesh_arrays(ob):
    """Evaluated, triangulated mesh -> per-corner arrays in Roblox space (pos, normal, uv)."""
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); me = ev.to_mesh()
    me.calc_loop_triangles()
    nl = len(me.loops)
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    lv = np.zeros(nl, int); me.loops.foreach_get('vertex_index', lv)
    ln = np.zeros(nl * 3); me.corner_normals.foreach_get('vector', ln) if hasattr(me, 'corner_normals') else None; ln = ln.reshape(-1, 3)
    uv = np.zeros(nl * 2)
    if me.uv_layers: me.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    tris = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', tris); tris = tris.reshape(-1, 3)
    M = np.array(ob.matrix_world)
    pw = (co @ M[:3, :3].T + M[:3, 3])
    pos = br(pw[lv]); nrm = br(ln @ M[:3, :3].T)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
    ev.to_mesh_clear()
    # weld identical corners
    key = np.round(np.hstack([pos * 2000, nrm * 50, uv * 4000])).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    return pos[first], nrm[first], uv[first], inv[tris]

def bind_weights(m, pos, bind):
    nb = len(m.em_bones)
    mode = bind.get('mode', 'surface')
    if mode == 'bone':
        W = np.zeros((len(pos), nb)); W[:, m.em_bones.index('tripo::' + bind['bone']) if ('tripo::' + bind['bone']) in m.em_bones else m.em_bones.index(bind['bone'])] = 1; return W
    groups = tuple(bind.get('groups', ('torso',)))
    mask = m.select(groups=groups, ymin=bind.get('ymin'), ymax=bind.get('ymax'), zmin=bind.get('zmin'), zmax=bind.get('zmax'))
    key = (groups, bind.get('ymin'), bind.get('ymax'), bind.get('zmin'), bind.get('zmax'))
    if mode == 'point':
        w = m.weights_for(np.asarray([bind['point']], float), key, mask, k=bind.get('k', 12))
        return np.repeat(w, len(pos), 0)
    q = pos.copy()
    if 'clamp_y' in bind: q[:, 1] = np.maximum(q[:, 1], bind['clamp_y'])
    if 'shrink_x' in bind: q[:, 0] *= bind['shrink_x']
    return m.weights_for(q, key, mask, k=bind.get('k', 8))

def top4(m, W, bone_order):
    """(n, nb em) -> joints (n,4) into bone_order, weights (n,4) normalised."""
    remap = np.array([bone_order.index(nm) for nm in m.em_bones])
    idx = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, idx, 1)
    w[w < 0.02] = 0; s = w.sum(1, keepdims=True); s[s == 0] = 1; w /= s
    return remap[idx].astype(np.uint16), w.astype(np.float32)

def write_glb(path, m, pos, nrm, uv, joints, weights, tris, images, mesh_name):
    bones = m.d['bones']; order = [b['name'] for b in bones]
    nodes = []; children = {i: [] for i in range(len(bones))}; roots = []
    for i, b in enumerate(bones):
        if b['parent'] in order: children[order.index(b['parent'])].append(i)
        else: roots.append(i)
    for i, b in enumerate(bones):
        M = b['world'] if i in roots else b['local']
        node = {'name': b['name'], 'translation': [float(x) for x in M[:3, 3]], 'rotation': [float(x) for x in _quat(M[:3, :3])]}
        if children[i]: node['children'] = children[i]
        nodes.append(node)
    mesh_node = len(nodes)
    nodes.append({'name': mesh_name, 'mesh': 0, 'skin': 0})
    ibm = np.array([np.linalg.inv(np.vstack([np.hstack([_orth(b['world'][:3, :3]), b['world'][:3, 3:4]]), [0, 0, 0, 1]])) for b in bones], np.float32)
    bin_parts = []; views = []; accessors = []
    def add(arr, target=None, comp=5126, typ='VEC3', minmax=False):
        data = np.ascontiguousarray(arr).tobytes()
        off = sum(len(p) for p in bin_parts)
        pad = (-len(data)) % 4
        bin_parts.append(data + b'\x00' * pad)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target: v['target'] = target
        views.append(v)
        acc = {'bufferView': len(views) - 1, 'componentType': comp, 'count': int(arr.shape[0]), 'type': typ}
        if minmax: acc['min'] = [float(x) for x in arr.min(0)]; acc['max'] = [float(x) for x in arr.max(0)]
        accessors.append(acc); return len(accessors) - 1
    a_pos = add(pos.astype(np.float32), 34962, minmax=True)
    a_nrm = add(nrm.astype(np.float32), 34962)
    uvg = np.stack([uv[:, 0], 1 - uv[:, 1]], 1).astype(np.float32)
    a_uv = add(uvg, 34962, typ='VEC2')
    a_j = add(joints.astype(np.uint16), 34962, comp=5123, typ='VEC4')
    a_w = add(weights.astype(np.float32), 34962, typ='VEC4')
    a_i = add(tris.astype(np.uint32).ravel(), 34963, comp=5125, typ='SCALAR')
    a_ibm = add(np.transpose(ibm, (0, 2, 1)).reshape(-1, 16), None, typ='MAT4')
    img_idx = []
    for pth in images:
        data = open(pth, 'rb').read(); off = sum(len(p) for p in bin_parts); pad = (-len(data)) % 4
        bin_parts.append(data + b'\x00' * pad); views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data)})
        img_idx.append(len(views) - 1)
    gl = {
        'asset': {'version': '2.0', 'generator': 'vaelthorn mount gear'},
        'scene': 0, 'scenes': [{'name': mesh_name, 'nodes': [mesh_node] + roots}], 'nodes': nodes,
        'meshes': [{'name': mesh_name, 'primitives': [{'attributes': {'POSITION': a_pos, 'NORMAL': a_nrm, 'TEXCOORD_0': a_uv, 'JOINTS_0': a_j, 'WEIGHTS_0': a_w}, 'indices': a_i, 'material': 0}]}],
        'skins': [{'joints': list(range(len(bones))), 'inverseBindMatrices': a_ibm, 'skeleton': roots[0]}],
        'materials': [{'name': mesh_name, 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 2}, 'metallicFactor': 1.0, 'roughnessFactor': 1.0}, 'normalTexture': {'index': 1}}],
        'textures': [{'source': 0}, {'source': 1}, {'source': 2}],
        'images': [{'bufferView': img_idx[k], 'mimeType': 'image/png', 'name': f'{mesh_name}_{n}'} for k, n in enumerate(['color', 'normal', 'mr'][:len(img_idx)])],
        'buffers': [{'byteLength': sum(len(p) for p in bin_parts)}], 'bufferViews': views, 'accessors': accessors,
    }
    if not images:  # no texture of its own (bare_horse.py: the game gives it the mount's)
        del gl['textures'], gl['images']
        gl['materials'] = [{'name': mesh_name, 'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 1.0}}]
    js = json.dumps(gl, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    binb = b''.join(bin_parts)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binb)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(binb), 0x004E4942) + binb
    open(path, 'wb').write(out)

def build_kit(m, kit_id, atlas_cells, out_dir, render_views=True, size=1024):
    """atlas_cells: {matkey: (make_fn, w, h, uvmode)}; pieces from PIECES. Writes <out>/<kit>.glb + textures + preview."""
    os.makedirs(out_dir, exist_ok=True)
    at = paint.Atlas(size)
    rects = {}
    # big cells first
    for key, spec in sorted(atlas_cells.items(), key=lambda kv: -(kv[1][1] * kv[1][2])):
        mk, w, h = spec[0], spec[1], spec[2]
        rects[key] = at.place(mk, w, h)
    base = os.path.join(out_dir, kit_id)
    pngs = at.save(base)
    mat = make_material(kit_id, *pngs)
    allp, alln, allu, allj, allw, allt = [], [], [], [], [], []
    order = [b['name'] for b in m.d['bones']]
    off = 0
    live = [pc for pc in PIECES if pc['ob'].name in bpy.data.objects]
    for pc in live: apply_all(pc['ob'])
    def ntri(ob): return sum(len(p.vertices) - 2 for p in ob.data.polygons)
    total = sum(ntri(pc['ob']) for pc in live)
    for _ in range(4):
        if total <= TRI_BUDGET: break
        big = [pc for pc in live if ntri(pc['ob']) > 150]
        small = total - sum(ntri(pc['ob']) for pc in big)
        r = max(0.1, (TRI_BUDGET * 0.97 - small) / max(1, total - small))
        for pc in big:
            ob = pc['ob']; mod = ob.modifiers.new('dec', 'DECIMATE'); mod.ratio = r; mod.use_collapse_triangulate = True
            apply_all(ob)
        total = sum(ntri(pc['ob']) for pc in live)
    print('kit tris', total)
    for pc in live:
        ob = pc['ob']
        spec = atlas_cells[pc['mat']]
        mode = spec[3] if len(spec) > 3 else 'smart'
        apply_uv(ob, rects[pc['mat']], mode)
        ob.data.materials.clear(); ob.data.materials.append(mat)
        pos, nrm, uv, tris = mesh_arrays(ob)
        W = bind_weights(m, pos, pc['bind'])
        j, w = top4(m, W, order)
        allp.append(pos); alln.append(nrm); allu.append(uv); allj.append(j); allw.append(w); allt.append(tris + off); off += len(pos)
    pos = np.vstack(allp); nrm = np.vstack(alln); uv = np.vstack(allu); jj = np.vstack(allj); ww = np.vstack(allw); tt = np.vstack(allt)
    write_glb(base + '.glb', m, pos, nrm, uv, jj, ww, tt, pngs, kit_id)
    return {'glb': base + '.glb', 'tris': len(tt), 'verts': len(pos), 'pngs': pngs}

def axis_frame(p0, p1, up=(0, 1, 0)):
    z = np.asarray(p1, float) - np.asarray(p0, float); z /= np.linalg.norm(z)
    u = np.asarray(up, float); x = np.cross(u, z); x /= np.linalg.norm(x); y = np.cross(z, x)
    return np.stack([x, y, z], 0)  # rows: local axes in world

def barrel_axis(m, mask, p0, p1, up=(0, 1, 0), nz=24, nt=72, pct=96, sz=1.0, st=2.0, ext=0.25):
    """Envelope around the segment p0 -> p1 (local z), theta 0 = local +x (right), 90 = local +y (`up`)."""
    F = axis_frame(p0, p1, up); L = np.linalg.norm(np.asarray(p1) - np.asarray(p0))
    loc = (m.pos - np.asarray(p0)) @ F.T
    class _M: pass
    mm = _M(); mm.pos = loc
    sel = mask & (loc[:, 2] > -ext) & (loc[:, 2] < L + ext)
    env = barrel(mm, 0.0, L, 0.0, sel, nz=nz, nt=nt, pct=pct, sz=sz, st=st)
    env['F'] = F; env['p0'] = np.asarray(p0, float); env['L'] = L
    return env

def env_point_axis(env, s, t, off=0.0):
    """s in [0, 1] along the axis."""
    lp = env_point(env, s * env['L'], t, off)
    return env['p0'] + lp @ env['F']

def sleeve(env, s0, s1, t0, t1, off, ns=20, nt=24, ripple=0.0):
    """Patch of an axis envelope: s along the axis, theta from t0 to t1 (radians). Returns P (nt, ns, 3)."""
    P = np.zeros((nt, ns, 3))
    for j, t in enumerate(np.linspace(t0, t1, nt)):
        for i, s in enumerate(np.linspace(s0, s1, ns)):
            P[j, i] = env_point_axis(env, s, t, off + ripple * math.sin(i * 1.3))
    return P

def edge_rows(P):
    return {'first_row': P[0], 'last_row': P[-1], 'first_col': P[:, 0], 'last_col': P[:, -1]}

def normals_from_grid(P):
    du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    return n

def render_kit(m, out_png, views=None, res=(560, 440), extra_dist=1.0):
    import view
    view.setup_render(res)
    body = view.body_obj(m.d)
    shots = []
    cx = 0.0; cy = 3.0
    V = views or [('q', (7.5, 8.0, 5.0)), ('side', (11.5, 0.6, 4.0)), ('back', (-7.0, -8.5, 6.0)), ('front', (2.5, 11.0, 4.5))]
    for tag, loc in V:
        loc = tuple(np.array(loc) * extra_dist)
        view.cam_at(loc, (0, 0, 3.0), lens=42)
        p = out_png.replace('.png', f'_{tag}.png'); view.render(p); shots.append(p)
    view.sheet(shots, out_png, 2)
    return out_png

def render_icon(m, out_png, loc=(6.2, 6.8, 4.6), target=(0, 0, 3.1), lens=38, res=512):
    import view
    view.setup_render((res, res))
    bpy.context.scene.render.film_transparent = True
    bpy.context.scene.cycles.samples = 48
    view.body_obj(m.d)
    view.cam_at(loc, target, lens=lens)
    view.render(out_png)
    return out_png
