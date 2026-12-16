"""Champion statues v03 (round pvp-R03): four heroic class figures and a gothic plinth with the name carved in stone.

v02 statues (statues.py) were "ugly" (owner) / 2 of 5 (critic): shiny plastic bronze, tube-and-ball limbs, primitive
faces, a halo like a loading icon, a floating bowstring and plinth plaques that read as UI buttons. v03:
- limbs are smooth swept tubes along Catmull-Rom splines with muscle profiles (no sphere joints), elbows and knees
  solved by two-bone IK so proportions stay real (8 heads tall, thigh = shin, upper arm = forearm);
- layered plate armour (cuirass with keel, faulds, tassets, three-lame pauldrons, couters, poleyns, greaves, gorget)
  and draped cloth with folds (capes, tabards, robes) built as solid sheets;
- faces are never modelled: great helm, cowl with a scarf, deep hood, masked bascinet;
- bronze is matte with green-grey patina in the crevices and worn bright edges (AO + pointiness), gilt only on edges
  and emblems; marble is cool grey with dark crevices;
- the bowstring is one piece from the upper tip through the drawing fingers to the lower tip; the cleric's sun is a
  solid gilt disc with rays on a haft; the mage's rune circle is a fine gilt ring with standing glyph plates.

Public API (the square builds import it):
    build_statue(cls, material, location, rotation, height=11.0) -> list of objects
        cls 'warrior' | 'mage' | 'hunter' | 'cleric'; material 'bronze' | 'marble'; rotation in degrees about Z
        (the figure faces local -Y); height in studs to the crown.
    build_plinth(location, rotation, width=4.0, height=6.2, name='AELRIC', crest='sword', material='stone')
        -> top z (the statue stands there).
Every object is named '<part>__<RobloxMaterial>' like the rest of the kit (bronze -> Metal, marble -> Marble,
gilt -> Foil, stone -> Limestone).
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

H0 = 2.0  # model units: figure height to the crown (scaled to `height` studs)


def V(x, y=0.0, z=0.0):
    if isinstance(x, (tuple, list, Vector)):
        return Vector(x)
    return Vector((x, y, z))


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexlin(h):
    h = h.lstrip('#')
    return [lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1.0]


# --------------------------------------------------------------------------------------------- materials

_MATS = {}


def _nodes(m):
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    return nt, p


def _ao_fac(nt, dist, invert=True):
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 12
    ao.inputs['Distance'].default_value = dist
    ao.only_local = True
    return ao


def mat_bronze(world_scale):
    key = ('bronze', round(world_scale, 2))
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new('statue_bronze')
    nt, p = _nodes(m)
    ao = _ao_fac(nt, 0.09 * world_scale)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    # crevice factor: 1 in occluded folds
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(ao.outputs['AO'], inv.inputs[1])
    crev = nt.nodes.new('ShaderNodeMapRange')
    crev.inputs['From Min'].default_value = 0.04
    crev.inputs['From Max'].default_value = 0.4
    nt.links.new(inv.outputs[0], crev.inputs['Value'])
    # streaky patina noise
    tc = nt.nodes.new('ShaderNodeTexCoord')
    noi = nt.nodes.new('ShaderNodeTexNoise')
    noi.inputs['Scale'].default_value = 2.2 / world_scale
    noi.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
    up = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], up.inputs[0])
    upf = nt.nodes.new('ShaderNodeMapRange')
    upf.inputs['From Min'].default_value = 0.35
    upf.inputs['From Max'].default_value = 1.0
    upf.inputs['To Max'].default_value = 0.6
    nt.links.new(up.outputs['Z'], upf.inputs['Value'])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; add.use_clamp = True
    nt.links.new(crev.outputs[0], add.inputs[0])
    nt.links.new(upf.outputs[0], add.inputs[1])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.use_clamp = True
    nt.links.new(add.outputs[0], mul.inputs[0])
    nm = nt.nodes.new('ShaderNodeMapRange')
    nm.inputs['From Min'].default_value = 0.3
    nm.inputs['From Max'].default_value = 0.7
    nm.inputs['To Min'].default_value = 0.75
    nm.inputs['To Max'].default_value = 1.4
    nt.links.new(noi.outputs['Fac'], nm.inputs['Value'])
    nt.links.new(nm.outputs[0], mul.inputs[1])
    # worn bright edges (convex)
    edge = nt.nodes.new('ShaderNodeMapRange')
    edge.inputs['From Min'].default_value = 0.53
    edge.inputs['From Max'].default_value = 0.62
    nt.links.new(geo.outputs['Pointiness'], edge.inputs['Value'])
    base = nt.nodes.new('ShaderNodeMix'); base.data_type = 'RGBA'
    base.inputs['A'].default_value = hexlin('#3A2A1A')
    base.inputs['B'].default_value = hexlin('#7A5A34')
    nt.links.new(edge.outputs[0], base.inputs['Factor'])
    pat = nt.nodes.new('ShaderNodeMix'); pat.data_type = 'RGBA'
    nt.links.new(mul.outputs[0], pat.inputs['Factor'])
    nt.links.new(base.outputs['Result'], pat.inputs['A'])
    pat.inputs['B'].default_value = hexlin('#5E7A68')
    nt.links.new(pat.outputs['Result'], p.inputs['Base Color'])
    met = nt.nodes.new('ShaderNodeMapRange')
    met.inputs['To Min'].default_value = 0.85
    met.inputs['To Max'].default_value = 0.1
    nt.links.new(mul.outputs[0], met.inputs['Value'])
    nt.links.new(met.outputs[0], p.inputs['Metallic'])
    rou = nt.nodes.new('ShaderNodeMapRange')
    rou.inputs['To Min'].default_value = 0.56
    rou.inputs['To Max'].default_value = 0.88
    nt.links.new(mul.outputs[0], rou.inputs['Value'])
    nt.links.new(rou.outputs[0], p.inputs['Roughness'])
    m.diffuse_color = hexlin('#5A4430')
    _MATS[key] = m
    return m


def mat_marble(world_scale):
    key = ('marble', round(world_scale, 2))
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new('statue_marble')
    nt, p = _nodes(m)
    ao = _ao_fac(nt, 0.08 * world_scale)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    noi = nt.nodes.new('ShaderNodeTexNoise')
    noi.inputs['Scale'].default_value = 1.4 / world_scale
    noi.inputs['Detail'].default_value = 8.0
    noi.inputs['Distortion'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
    vein = nt.nodes.new('ShaderNodeValToRGB')
    vein.color_ramp.elements[0].position = 0.47
    vein.color_ramp.elements[0].color = hexlin('#858B93')
    vein.color_ramp.elements[1].position = 0.53
    vein.color_ramp.elements[1].color = hexlin('#A0A5AC')
    nt.links.new(noi.outputs['Fac'], vein.inputs['Fac'])
    dark = nt.nodes.new('ShaderNodeMix'); dark.data_type = 'RGBA'
    crev = nt.nodes.new('ShaderNodeMapRange')
    crev.inputs['From Min'].default_value = 0.25
    crev.inputs['From Max'].default_value = 0.95
    crev.inputs['To Min'].default_value = 1.0
    crev.inputs['To Max'].default_value = 0.0
    nt.links.new(ao.outputs['AO'], crev.inputs['Value'])
    nt.links.new(crev.outputs[0], dark.inputs['Factor'])
    nt.links.new(vein.outputs['Color'], dark.inputs['A'])
    dark.inputs['B'].default_value = hexlin('#4C525B')
    nt.links.new(dark.outputs['Result'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.42
    m.diffuse_color = hexlin('#A6ABB1')
    _MATS[key] = m
    return m


def mat_gilt(world_scale):
    key = ('gilt', round(world_scale, 2))
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new('statue_gilt')
    nt, p = _nodes(m)
    ao = _ao_fac(nt, 0.05 * world_scale)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(ao.outputs['AO'], mix.inputs['Factor'])
    mix.inputs['A'].default_value = hexlin('#5A4420')
    mix.inputs['B'].default_value = hexlin('#C9A050')
    nt.links.new(mix.outputs['Result'], p.inputs['Base Color'])
    p.inputs['Metallic'].default_value = 1.0
    p.inputs['Roughness'].default_value = 0.34
    m.diffuse_color = hexlin('#C9A050')
    _MATS[key] = m
    return m


def mat_shadow(world_scale):
    """Near-black dark bronze for slits, hood linings and recesses: makes faces and visors read at a distance."""
    key = ('shadow', round(world_scale, 2))
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new('statue_shadow')
    nt, p = _nodes(m)
    p.inputs['Base Color'].default_value = hexlin('#120D09')
    p.inputs['Metallic'].default_value = 0.3
    p.inputs['Roughness'].default_value = 0.85
    m.diffuse_color = hexlin('#120D09')
    _MATS[key] = m
    return m


def mat_stone(world_scale=1.0, hexc='#8E8A82'):
    key = ('stone', hexc)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new('plinth_stone')
    nt, p = _nodes(m)
    ao = _ao_fac(nt, 0.35)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    noi = nt.nodes.new('ShaderNodeTexNoise')
    noi.inputs['Scale'].default_value = 0.9
    noi.inputs['Detail'].default_value = 7.0
    nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
    rng = nt.nodes.new('ShaderNodeValToRGB')
    rng.color_ramp.elements[0].color = hexlin('#7A766F')
    rng.color_ramp.elements[1].color = hexlin(hexc)
    rng.color_ramp.elements[0].position = 0.35
    rng.color_ramp.elements[1].position = 0.7
    nt.links.new(noi.outputs['Fac'], rng.inputs['Fac'])
    dark = nt.nodes.new('ShaderNodeMix'); dark.data_type = 'RGBA'
    crev = nt.nodes.new('ShaderNodeMapRange')
    crev.inputs['From Min'].default_value = 0.2
    crev.inputs['From Max'].default_value = 0.9
    crev.inputs['To Min'].default_value = 1.0
    crev.inputs['To Max'].default_value = 0.0
    nt.links.new(ao.outputs['AO'], crev.inputs['Value'])
    nt.links.new(crev.outputs[0], dark.inputs['Factor'])
    nt.links.new(rng.outputs['Color'], dark.inputs['A'])
    dark.inputs['B'].default_value = hexlin('#34322F')
    nt.links.new(dark.outputs['Result'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.9
    m.diffuse_color = hexlin(hexc)
    _MATS[key] = m
    return m


RBX = {'bronze': 'Metal', 'marble': 'Marble', 'gilt': 'Foil', 'stone': 'Limestone', 'shadow': 'Metal'}


# --------------------------------------------------------------------------------------------- geometry kit

class Kit:
    """Per-material bmeshes for one figure in model units."""

    def __init__(self, body):
        self.body = body
        self.b = {}

    def bm(self, mat):
        if mat == 'body':
            mat = self.body
        if mat not in self.b:
            self.b[mat] = bmesh.new()
        return self.b[mat]


def _frames(pts):
    """Parallel-transport frames (tangent, normal, binormal) along a polyline."""
    n = len(pts)
    tans = []
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        t = (b - a)
        tans.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    t0 = tans[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    nrm = t0.cross(ref).normalized()
    out = []
    for i in range(n):
        t = tans[i]
        if i > 0:
            axis = tans[i - 1].cross(t)
            if axis.length > 1e-8:
                ang = tans[i - 1].angle(t)
                nrm = (Matrix.Rotation(ang, 3, axis.normalized()) @ nrm)
        nrm = (nrm - t * nrm.dot(t)).normalized()
        out.append((t, nrm, t.cross(nrm)))
    return out


def _cr(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def spline(ctrl, per=5):
    ctrl = [V(c) for c in ctrl]
    if len(ctrl) == 2:
        return [ctrl[0].lerp(ctrl[1], i / per) for i in range(per + 1)], [i / per for i in range(per + 1)]
    pts, ts = [], []
    n = len(ctrl)
    for i in range(n - 1):
        p0 = ctrl[max(i - 1, 0)]
        p1, p2 = ctrl[i], ctrl[i + 1]
        p3 = ctrl[min(i + 2, n - 1)]
        if i == 0:
            p0 = p1 + (p1 - p2)
        if i == n - 2:
            p3 = p2 + (p2 - p1)
        for k in range(per):
            pts.append(_cr(p0, p1, p2, p3, k / per))
            ts.append(i + k / per)
    pts.append(ctrl[-1])
    ts.append(n - 1)
    return pts, ts


def _interp(vals, t):
    i = min(int(t), len(vals) - 2)
    f = t - i
    a, b = vals[i], vals[i + 1]
    f = f * f * (3 - 2 * f)
    if isinstance(a, (tuple, list)):
        return tuple(a[k] + (b[k] - a[k]) * f for k in range(len(a)))
    return a + (b - a) * f


def tube(b, ctrl, radii, seg=12, per=5, ell=None, caps=(True, True), twist=0.0, flat_up=None):
    """Smooth tube along a Catmull-Rom spline through `ctrl`; `radii` per control point; `ell` per control point
    (sx, sy) squashes the section (sx along the frame normal). Caps are short domes so ends never look like balls."""
    pts, ts = spline(ctrl, per)
    fr = _frames(pts)
    if flat_up is not None:
        up = V(flat_up)
        fr2 = []
        for (t, n, bn) in fr:
            n2 = (up - t * up.dot(t))
            if n2.length < 1e-6:
                fr2.append((t, n, bn))
                continue
            n2.normalize()
            fr2.append((t, n2, t.cross(n2)))
        fr = fr2
    rings = []

    def ring(c, t, n, bn, r, sx, sy, tw):
        vs = []
        for i in range(seg):
            a = 2 * math.pi * i / seg + tw
            vs.append(b.verts.new(c + n * (math.cos(a) * r * sx) + bn * (math.sin(a) * r * sy)))
        return vs

    for k, (c, tt) in enumerate(zip(pts, ts)):
        t, n, bn = fr[k]
        r = _interp(radii, tt)
        sx, sy = _interp(ell, tt) if ell else (1.0, 1.0)
        rings.append(ring(c, t, n, bn, r, sx, sy, twist * tt))
    # dome caps
    for end in (0, 1):
        if not caps[end]:
            continue
        k = 0 if end == 0 else len(pts) - 1
        t, n, bn = fr[k]
        sgn = -1 if end == 0 else 1
        r = _interp(radii, ts[k])
        sx, sy = _interp(ell, ts[k]) if ell else (1.0, 1.0)
        extra = []
        for j, (dz, rf) in enumerate(((0.35, 0.82), (0.62, 0.45))):
            extra.append(ring(pts[k] + t * (sgn * r * dz), t, n, bn, r * rf, sx, sy, twist * ts[k]))
        tip = b.verts.new(pts[k] + t * (sgn * r * 0.72))
        seq = [rings[k]] + extra
        for a_, b_ in zip(seq, seq[1:]):
            for i in range(seg):
                q = (a_[i], a_[(i + 1) % seg], b_[(i + 1) % seg], b_[i])
                b.faces.new(q if end == 1 else q[::-1])
        last = seq[-1]
        for i in range(seg):
            tri = (last[i], last[(i + 1) % seg], tip)
            b.faces.new(tri if end == 1 else tri[::-1])
        if end == 0:
            pass
    if not caps[0]:
        b.faces.new(list(reversed(rings[0])))
    if not caps[1]:
        b.faces.new(rings[-1])
    for a_, b_ in zip(rings, rings[1:]):
        for i in range(seg):
            b.faces.new((a_[i], a_[(i + 1) % seg], b_[(i + 1) % seg], b_[i]))
    return rings


def sheet(b, P, nu, nv, th, both=True):
    """Solid slab: P(u, v) -> front surface point; thickness `th` along -normal."""
    eps = 1e-3
    F, B = [], []
    for j in range(nv + 1):
        rf, rb = [], []
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            p = P(u, v)
            du = P(min(u + eps, 1), v) - P(max(u - eps, 0), v)
            dv = P(u, min(v + eps, 1)) - P(u, max(v - eps, 0))
            nrm = du.cross(dv)
            nrm = nrm.normalized() if nrm.length > 1e-12 else Vector((0, 0, 1))
            rf.append(b.verts.new(p))
            rb.append(b.verts.new(p - nrm * th))
        F.append(rf)
        B.append(rb)
    for j in range(nv):
        for i in range(nu):
            b.faces.new((F[j][i], F[j][i + 1], F[j + 1][i + 1], F[j + 1][i]))
            b.faces.new((B[j][i], B[j + 1][i], B[j + 1][i + 1], B[j][i + 1]))
    for j in range(nv):
        b.faces.new((F[j][0], F[j + 1][0], B[j + 1][0], B[j][0]))
        b.faces.new((F[j][nu], B[j][nu], B[j + 1][nu], F[j + 1][nu]))
    for i in range(nu):
        b.faces.new((F[0][i], B[0][i], B[0][i + 1], F[0][i + 1]))
        b.faces.new((F[nv][i], F[nv][i + 1], B[nv][i + 1], B[nv][i]))


def ellip_shell(b, c, rx, ry, rz, th, u0, u1, v0, v1, M=None, nu=10, nv=6, bulge=None):
    """Patch of an ellipsoid (u = azimuth deg from -Y going to +X, v = elevation deg) as a solid plate."""
    M = M or Matrix.Identity(4)
    c = V(c)

    def P(u, v):
        az = math.radians(u0 + (u1 - u0) * u)
        el = math.radians(v0 + (v1 - v0) * v)
        x = math.sin(az) * math.cos(el) * rx
        y = -math.cos(az) * math.cos(el) * ry
        z = math.sin(el) * rz
        p = Vector((x, y, z))
        if bulge:
            p = bulge(p, u, v)
        return M @ (c + p)

    sheet(b, P, nu, nv, th)


def box(b, c, size, M=None, bevel=0.0, seg=2):
    M = M or Matrix.Identity(4)
    r = bmesh.ops.create_cube(b, size=1.0, matrix=M @ Matrix.Translation(V(c)) @ Matrix.Diagonal((*size, 1.0)))
    if bevel > 0:
        vs = r['verts']
        es = list({e for v in vs for e in v.link_edges})
        bmesh.ops.bevel(b, geom=vs + es, offset=bevel, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    return r['verts']


def cyl(b, c, r1, r2, h, M=None, seg=16):
    M = M or Matrix.Identity(4)
    return bmesh.ops.create_cone(b, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h,
                                 matrix=M @ Matrix.Translation(V(c)))['verts']


def sphere(b, c, r, sc=(1, 1, 1), M=None, u=16, v=10):
    M = M or Matrix.Identity(4)
    return bmesh.ops.create_uvsphere(b, u_segments=u, v_segments=v, radius=r,
                                     matrix=M @ Matrix.Translation(V(c)) @ Matrix.Diagonal((*sc, 1.0)))['verts']


def ring_band(b, c, axis, r, w, th, seg=24):
    """Flat band (short wide tube) around axis through c."""
    axis = V(axis).normalized()
    c = V(c)
    tube(b, [c - axis * w / 2, c + axis * w / 2], [r, r], seg=seg, per=1, caps=(False, False))
    tube(b, [c - axis * w / 2, c + axis * w / 2], [r - th, r - th], seg=seg, per=1, caps=(False, False))


def torus(b, c, axis, R_, r, seg=32, sseg=8):
    axis = V(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    e1 = axis.cross(ref).normalized()
    e2 = axis.cross(e1)
    pts = [V(c) + (e1 * math.cos(2 * math.pi * i / seg) + e2 * math.sin(2 * math.pi * i / seg)) * R_ for i in range(seg)]
    rings = []
    for i, p in enumerate(pts):
        radial = (p - V(c)).normalized()
        rr = []
        for k in range(sseg):
            a = 2 * math.pi * k / sseg
            rr.append(b.verts.new(p + radial * math.cos(a) * r + axis * math.sin(a) * r))
        rings.append(rr)
    for i in range(seg):
        a_, b_ = rings[i], rings[(i + 1) % seg]
        for k in range(sseg):
            b.faces.new((a_[k], b_[k], b_[(k + 1) % sseg], a_[(k + 1) % sseg]))


def prism(b, pts2d, depth, M):
    """Extruded polygon in the local XZ plane (depth along local Y, centred)."""
    vf = [b.verts.new(M @ Vector((x, -depth / 2, z))) for x, z in pts2d]
    vb = [b.verts.new(M @ Vector((x, depth / 2, z))) for x, z in pts2d]
    b.faces.new(vf)
    b.faces.new(list(reversed(vb)))
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((vf[j], vf[i], vb[i], vb[j]))


def ik(root, end, l1, l2, pole):
    """Two-bone IK: the middle joint for a limb root -> end bending towards `pole` (a direction)."""
    root, end, pole = V(root), V(end), V(pole).normalized()
    d = end - root
    L = d.length
    L = min(L, (l1 + l2) * 0.999)
    dn = d.normalized()
    a = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    side = (pole - dn * pole.dot(dn))
    side = side.normalized() if side.length > 1e-6 else Vector((0, 0, 1))
    return root + dn * a + side * h


def basis(fwd, up):
    """Matrix whose local -Y points along fwd and +Z roughly along up (for hands, shields, heads)."""
    f = V(fwd).normalized()
    u = V(up)
    x = (-f).cross(u).normalized()  # local X
    z = x.cross(-f).normalized()
    m = Matrix((x, -f, z)).transposed()
    return m.to_4x4()


# --------------------------------------------------------------------------------------------- body parts

UPPER, FORE = 0.29, 0.27
THIGH, SHIN = 0.45, 0.44


def leg_plate(k, hip, ank, toe, pole=(0, -1, 0.05), mat='body', boots=False, bare=False):
    b = k.bm(mat)
    knee = ik(hip, ank, THIGH, SHIN, pole)
    hip, ank, toe = V(hip), V(ank), V(toe)
    mid_t = hip.lerp(knee, 0.45)
    mid_s = knee.lerp(ank, 0.38)
    if boots:
        # trousers + tall soft boot with a turned-down cuff
        tube(b, [hip, mid_t, knee, mid_s, ank], [0.088, 0.082, 0.058, 0.062, 0.048], seg=12, caps=(False, False))
        boot_top = knee.lerp(ank, 0.18)
        tube(b, [boot_top, knee.lerp(ank, 0.5), ank], [0.068, 0.062, 0.054], seg=12, caps=(False, False))
        tube(b, [boot_top + (knee - ank).normalized() * 0.04, boot_top], [0.074, 0.074], seg=12, per=1,
             caps=(False, False))
    else:
        # cuisse over the thigh, poleyn with a side wing, greave, sabaton
        tube(b, [hip, mid_t, knee], [0.092, 0.086, 0.06], seg=14, caps=(True, False))
        tube(b, [knee, mid_s, ank], [0.058, 0.066, 0.05], seg=14, caps=(False, False))
        tube(b, [knee.lerp(ank, 0.08), mid_s, ank.lerp(knee, 0.08)], [0.066, 0.074, 0.056], seg=14,
             caps=(False, False))
        g = k.bm('gilt') if not bare else b
        sphere(b, knee + (knee - (hip.lerp(ank, 0.5))).normalized() * 0.022, 0.058, sc=(1.0, 0.85, 0.9))
        side = (knee - hip).cross(V(0, 0, 1))
        if side.length > 1e-6:
            side.normalize()
            sphere(b, knee + side * 0.05 - V(0, 0.02, 0), 0.04, sc=(0.6, 0.6, 1.0))
        tube(g, [knee.lerp(ank, 0.14), knee.lerp(ank, 0.16)], [0.07, 0.07], seg=14, per=1, caps=(False, False))
    # foot
    heel = ank + V(0, 0.04, -0.05)
    tube(b, [heel, ank + (toe - ank) * 0.35 + V(0, 0, -0.03), toe], [0.05, 0.054, 0.034],
         ell=[(0.75, 1.1), (0.7, 1.15), (0.55, 1.1)], seg=12, flat_up=(0, 0, 1))
    if not boots:
        for j in range(3):
            f = 0.35 + 0.18 * j
            p = ank.lerp(toe, f) + V(0, 0, 0.012)
            tube(b, [p - (toe - ank).normalized() * 0.02, p + (toe - ank).normalized() * 0.02], [0.05 - j * 0.006] * 2,
                 ell=[(0.8, 1.15)] * 2, seg=12, per=1, caps=(False, False), flat_up=(0, 0, 1))
    return knee


def arm(k, sh, hand, pole, mat='body', sleeve=None, plate=True, gaunt_dir=None, fist=True, open_palm=False):
    b = k.bm(mat)
    el = ik(sh, hand, UPPER, FORE, pole)
    sh, hand = V(sh), V(hand)
    wr = hand + (el - hand).normalized() * 0.045
    if sleeve == 'wide' and hand.z > el.z + 0.08:
        # arm raised: the wide sleeve slides down and bunches at the elbow, the cuff hangs open below it
        tube(b, [sh, sh.lerp(el, 0.5), el], [0.07, 0.08, 0.1], seg=12, caps=(True, False))
        for j in range(3):
            p = el + (wr - el) * (0.08 + 0.1 * j)
            tube(b, [p, p + (wr - el).normalized() * 0.03], [0.1 - 0.012 * j] * 2, seg=12, per=1, caps=(False, False))
        tube(b, [el, el.lerp(wr, 0.5), wr], [0.06, 0.052, 0.04], seg=12, caps=(False, False))
        g = k.bm('gilt')
        tube(g, [el + V(0, 0, -0.01), el + V(0, 0, 0.012)], [0.104, 0.104], seg=12, per=1, caps=(False, False))
        def Ps(u, v):
            a = (u - 0.5) * math.pi * 1.4
            o = V(math.cos(a) * 0.1, math.sin(a) * 0.1 * 0.8, 0)
            return el + o * (1 + 0.6 * v) + V(0.03 * v * (1 if el.x > 0 else -1), 0.02 * v, -0.2 * v)
        sheet(b, Ps, 8, 4, 0.012)
    elif sleeve == 'wide':
        tube(b, [sh, sh.lerp(el, 0.5), el], [0.068, 0.07, 0.072], seg=12, caps=(True, False))
        cuff = wr + (el - wr).normalized() * 0.01
        tube(b, [el, el.lerp(cuff, 0.6), cuff], [0.072, 0.095, 0.13], seg=14, caps=(False, False))
        tube(b, [el, cuff], [0.065, 0.11], seg=14, per=2, caps=(False, False))
        g = k.bm('gilt')
        tube(g, [cuff + (el - cuff).normalized() * 0.03, cuff], [0.133, 0.133], seg=14, per=1, caps=(False, False))
        tube(b, [wr.lerp(el, 0.5), wr], [0.04, 0.034], seg=10, caps=(False, False))
    elif sleeve == 'leather':
        tube(b, [sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr], [0.066, 0.064, 0.05, 0.05, 0.04], seg=12,
             caps=(True, False))
        tube(b, [el.lerp(wr, 0.25), wr.lerp(el, 0.05)], [0.054, 0.048], seg=12, per=2, caps=(False, False))  # bracer
        g = k.bm('gilt')
        for f in (0.3, 0.9):
            p = el.lerp(wr, f)
            tube(g, [p, p + (wr - el).normalized() * 0.012], [0.057 - f * 0.006] * 2, seg=12, per=1,
                 caps=(False, False))
    else:
        tube(b, [sh, sh.lerp(el, 0.5), el], [0.066, 0.064, 0.05], seg=14, caps=(True, False))
        tube(b, [el, el.lerp(wr, 0.5), wr], [0.05, 0.052, 0.042], seg=14, caps=(False, False))
        # couter
        out = (el - sh.lerp(hand, 0.5))
        out = out.normalized() if out.length > 1e-6 else V(0, 1, 0)
        sphere(b, el + out * 0.018, 0.05, sc=(1, 1, 1))
        sphere(b, el + out * 0.05, 0.03, sc=(1, 1, 0.5))
        # vambrace flare
        tube(b, [wr.lerp(el, 0.35), wr], [0.054, 0.058], seg=14, per=2, caps=(False, False))
    # hand: a mailed / gloved fist
    d = (hand - wr).normalized()
    up = gaunt_dir if gaunt_dir is not None else V(0, 0, 1)
    up = V(up)
    side = d.cross(up)
    if side.length < 1e-6:
        side = d.cross(V(1, 0, 0))
    side.normalize()
    up2 = side.cross(d).normalized()
    if open_palm:
        tube(b, [wr, hand + d * 0.03], [0.04, 0.035], ell=[(0.55, 1.0), (0.4, 1.0)], seg=10, flat_up=up2)
        for f in range(4):
            off = side * (-0.022 + 0.015 * f)
            tube(b, [hand + d * 0.02 + off, hand + d * 0.07 + off + up2 * 0.012],
                 [0.009, 0.007], seg=6, per=2, caps=(False, True))
        tube(b, [wr + side * 0.03, hand + side * 0.05 + up2 * 0.02], [0.012, 0.009], seg=6, per=2, caps=(False, True))
    else:
        tube(b, [wr, hand, hand + d * 0.035], [0.042, 0.046, 0.036], ell=[(0.75, 1.0), (0.85, 1.05), (0.85, 1.0)],
             seg=10, flat_up=up2)
        # gauntlet: flared cuff with a gilt rim, knuckle plate, four curled fingers, thumb over them
        g = k.bm('gilt')
        cuff = wr - d * 0.01
        tube(b, [cuff - d * 0.045, cuff], [0.048, 0.06], seg=12, per=2, caps=(False, False))
        tube(g, [cuff - d * 0.004, cuff + d * 0.004], [0.062, 0.062], seg=12, per=1, caps=(False, False))
        tube(b, [hand - side * 0.036 + up2 * 0.03 + d * 0.012, hand + side * 0.036 + up2 * 0.03 + d * 0.012],
             [0.016, 0.016], ell=[(1.0, 0.7)] * 2, seg=8, per=2, flat_up=up2)
        for f in range(4):
            o = side * (-0.027 + 0.018 * f)
            tube(b, [hand + o + up2 * 0.028 + d * 0.03, hand + o + up2 * 0.008 + d * 0.052,
                     hand + o - up2 * 0.018 + d * 0.04], [0.011, 0.011, 0.01], seg=6, per=2)
        tube(b, [wr + side * 0.035 - up2 * 0.005, hand + side * 0.042 - up2 * 0.016 + d * 0.02,
                 hand + side * 0.01 - up2 * 0.024 + d * 0.04], [0.013, 0.012, 0.01], seg=6, per=2)
    return el


def torso_plate(k, pelvis, chest, lean=V(0, 0, 0), width=1.0, mat='body', keel=True, gilt_edges=True):
    """Cuirass from the waist to the neck with a raised keel, a gilt neckline and three faulds over the hips."""
    b = k.bm(mat)
    pelvis, chest = V(pelvis), V(chest)
    up = (chest - pelvis).normalized()
    waist = pelvis + up * 0.14 + lean * 0.3
    top = chest + up * 0.13 + lean
    neck = chest + up * 0.2 + lean
    w = width
    tube(b, [pelvis - up * 0.02, waist, chest + lean * 0.8, top], [0.16 * w, 0.145 * w, 0.2 * w, 0.17 * w],
         ell=[(1.0, 0.72), (1.0, 0.7), (1.0, 0.7), (1.0, 0.62)], seg=20, caps=(False, False), flat_up=(1, 0, 0))
    # shoulders yoke to the neck
    tube(b, [top, neck], [0.17 * w, 0.075], ell=[(1.0, 0.6), (1.0, 1.0)], seg=20, per=3, caps=(False, False),
         flat_up=(1, 0, 0))
    if keel:
        fwd = V(0, -1, 0)
        tube(b, [waist + fwd * 0.102 + up * 0.02, chest + lean * 0.8 + fwd * 0.142, top + fwd * 0.1],
             [0.016, 0.02, 0.012], seg=8, caps=(True, True))
    g = k.bm('gilt') if gilt_edges else b
    # neckline band (gorget lames)
    for j in range(3):
        p = neck - up * (0.012 + 0.03 * j)
        tube(g if j == 0 else b, [p, p + up * 0.022], [0.082 + 0.02 * j] * 2, seg=18, per=1, caps=(False, False))
    # waist band and faulds
    tube(g, [waist - up * 0.012, waist + up * 0.012], [0.152 * w] * 2, ell=[(1.0, 0.74)] * 2, seg=20, per=1,
         caps=(False, False), flat_up=(1, 0, 0))
    for j in range(3):
        z0 = pelvis - up * (0.0 + 0.055 * j)
        tube(b, [z0 + up * 0.03, z0 - up * 0.035], [0.162 * w + 0.012 * j, 0.175 * w + 0.014 * j],
             ell=[(1.0, 0.78)] * 2, seg=20, per=1, caps=(False, False), flat_up=(1, 0, 0))
    return neck


def tassets(k, pelvis, hip_l, hip_r, knee_l, knee_r, mat='body'):
    b = k.bm(mat)
    g = k.bm('gilt')
    for hip, knee, s in ((hip_l, knee_l, 1), (hip_r, knee_r, -1)):
        hip, knee = V(hip), V(knee)
        top = V(pelvis) + V(s * 0.1, -0.11, -0.16)
        dn = (knee - hip).normalized()

        def P(u, v, top=top, dn=dn, s=s):
            x = (u - 0.5) * 0.17
            p = top + V(x, 0, 0) + dn * (v * 0.24)
            p += V(0, -0.03 * math.cos((u - 0.5) * math.pi) - 0.02 * v, 0)
            return p

        sheet(b, P, 6, 3, 0.012)
        c = top + dn * 0.24 + V(0, -0.045, 0)
        tube(g, [c - V(0.085, 0, 0), c + V(0.085, 0, 0)], [0.008, 0.008], seg=6, per=1)


def pauldron(k, sh, side, big=1.0, mat='body', lames=3, gilt=True, el=None):
    """Three overlapping lames over the shoulder with a raised haute-piece and gilt rims; with `el` the pauldron
    swings up with a raised upper arm (half the arm's lift) so it never reads as a ring round the arm."""
    b = k.bm(mat)
    g = k.bm('gilt') if gilt else b
    sh = V(sh)
    lift = 0.0
    if el is not None:
        d = V(el) - sh
        lift = max(0.0, math.degrees(math.atan2(d.z, abs(d.x) + 1e-6)) + 70.0) * 0.5
    M = Matrix.Translation(sh) @ Matrix.Rotation(math.radians(-(18 + lift) * side), 4, 'Y')
    if side < 0:
        M = M @ Matrix.Diagonal((-1, 1, 1, 1))
    r = 0.115 * big
    ellip_shell(b, (0.0, 0.0, 0.0), r * 1.05, r * 1.1, r * 0.9, 0.014, 15, 165, 0, 90, M=M, nu=12, nv=5)
    for j in range(lames):
        rr = r * (1.08 + 0.05 * j)
        z = -0.035 - 0.042 * j
        ellip_shell(b, (0.012 * j, 0, z), rr, rr * 1.08, rr * 0.55, 0.012, 10, 170, -18, 22, M=M, nu=12, nv=3)
        if gilt and j == lames - 1:
            ellip_shell(g, (0.012 * j, 0, z - rr * 0.55 * math.sin(math.radians(18)) * 0.9), rr * 1.01, rr * 1.03,
                        rr * 0.1, 0.01, 10, 170, -10, 10, M=M, nu=12, nv=1)
    # haute-piece (neck guard ridge)
    box(b, (-0.045, 0, r * 0.95), (0.012, 0.18 * big, 0.06 * big), M=M, bevel=0.004)


def cape(k, a, b_, length, width, wind=(0.3, 0.35), folds=5, seed=0.0, mat='body', hem_gilt=True, nu=16, nv=16):
    """Cloak from shoulder points a (left) to b (right) flowing back; folds deepen to the hem."""
    bm_ = k.bm(mat)
    a, b_ = V(a), V(b_)

    def P(u, v):
        base = a.lerp(b_, u)
        spread = (u - 0.5) * width * (0.35 + 0.65 * v)
        x = base.x * (1 - v) + (a.x + b_.x) / 2 * v + spread + wind[0] * v ** 1.6
        y = base.y + 0.07 + 0.12 * math.sin(math.pi * u) * v * 0.3 + wind[1] * v ** 1.3
        y += (0.035 + 0.05 * v) * math.sin(u * math.pi * folds * 2 + seed + v * 1.6) * (0.25 + v)
        z = base.z - length * v + 0.05 * v * v * math.sin(u * math.pi * 3 + seed)
        z -= 0.04 * math.cos((u - 0.5) * math.pi) * (1 - v)  # drape over the back
        return V(x, y, z)

    sheet(bm_, P, nu, nv, 0.02)
    if hem_gilt:
        g = k.bm('gilt')
        hem = [P(i / 20, 1.0) + V(0, 0.0, 0.015) for i in range(21)]
        tube(g, hem, [0.011] * len(hem), seg=6, per=2)


def robe_skirt(k, top_c, ground_z, r_top, r_bot, folds=8, sway=(0.0, 0.0), stride=0.0, mat='body', seg=28,
               ell=0.8, front_split=0.0, hem_gilt=True):
    """Long skirt from the waist to the ground with deep folds, open hem, gilt band."""
    b = k.bm(mat)
    top_c = V(top_c)
    rings = 10
    rows = []
    for j in range(rings + 1):
        v = j / rings
        z = top_c.z + (ground_z - top_c.z) * v
        r = r_top + (r_bot - r_top) * (v ** 0.75)
        row = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            f = 1.0 + (0.03 + 0.16 * v) * math.sin(a * folds + j * 0.25 + math.sin(a * 3) * 0.6)
            x = top_c.x + math.cos(a) * r * f + sway[0] * v * v
            y = top_c.y + math.sin(a) * r * f * ell + sway[1] * v * v
            if math.sin(a) < 0:
                y -= stride * v * (-math.sin(a)) ** 2
            row.append(b.verts.new(V(x, y, z)))
        rows.append(row)
    for j in range(rings):
        for i in range(seg):
            q = (rows[j][i], rows[j][(i + 1) % seg], rows[j + 1][(i + 1) % seg], rows[j + 1][i])
            b.faces.new(q)
    # inner wall (thickness) for the open hem
    inner = [b.verts.new(top_c.lerp(v.co, 0.93) * 0 + V(top_c.x + (v.co.x - top_c.x) * 0.94,
                                                     top_c.y + (v.co.y - top_c.y) * 0.94, v.co.z)) for v in rows[-1]]
    for i in range(seg):
        b.faces.new((rows[-1][i], rows[-1][(i + 1) % seg], inner[(i + 1) % seg], inner[i]))
    b.faces.new(list(reversed(inner)))
    if hem_gilt:
        g = k.bm('gilt')
        pts = [V(v.co.x, v.co.y, v.co.z + 0.05) for v in rows[-1]] + [V(rows[-1][0].co.x, rows[-1][0].co.y,
                                                                         rows[-1][0].co.z + 0.05)]
        # follow the hem with a little outward push
        pts = [top_c.lerp(p, 1.0) for p in pts]
        sc = []
        for p in pts:
            d = V(p.x - top_c.x, p.y - top_c.y, 0)
            sc.append(p + d.normalized() * 0.004 if d.length > 0 else p)
        tube(g, sc, [0.014] * len(sc), seg=6, per=1, caps=(False, False))
    return rows


def tabard(k, chest, pelvis, ground_z, width, mat='body', sway=(0.0, 0.0), emblem='sun'):
    """Front and back panels hanging from the chest, gilt-edged, with a relief emblem on the front."""
    b = k.bm(mat)
    g = k.bm('gilt')
    chest, pelvis = V(chest), V(pelvis)
    for fy, sgn in ((-1, 1), (1, -1)):
        def P(u, v, fy=fy):
            x = (u - 0.5) * width * (1 + 0.25 * v)
            z = chest.z + 0.05 + (ground_z - chest.z - 0.05) * v
            # follow the body: chest bulge then drop
            depth = 0.15 if z > pelvis.z else 0.17 + 0.04 * (pelvis.z - z)
            y = chest.y + fy * depth + fy * 0.02 * math.sin(u * math.pi * 6 + v * 2) * v
            y += sway[1] * v * v
            x += sway[0] * v * v
            return V(x, y, z)

        sheet(b, P, 8, 12, 0.014)
        if fy < 0:
            for u in (0.0, 1.0):
                pts = [P(u, i / 12) + V(0, -0.006, 0) for i in range(13)]
                tube(g, pts, [0.009] * len(pts), seg=6, per=1)
            pts = [P(i / 8, 1.0) + V(0, -0.006, 0.01) for i in range(9)]
            tube(g, pts, [0.009] * len(pts), seg=6, per=1)
            c = P(0.5, 0.18) + V(0, -0.012, 0)
            sun_emblem(g, c, 0.075, V(0, -1, 0))


def sun_emblem(b, c, r, fwd, rays=12, depth=0.02):
    M = Matrix.Translation(V(c)) @ basis(fwd, V(0, 0, 1))
    cyl(b, (0, 0, 0), r * 0.45, r * 0.45, depth, M=M @ Matrix.Rotation(math.radians(90), 4, 'X'), seg=20)
    torus(b, V(c), fwd, r * 0.58, depth * 0.35, seg=24, sseg=6)
    for i in range(rays):
        a = 2 * math.pi * i / rays
        L = r * (1.0 if i % 2 == 0 else 0.78)
        pts = [(math.cos(a - 0.12) * r * 0.62, math.sin(a - 0.12) * r * 0.62),
               (math.cos(a) * L, math.sin(a) * L),
               (math.cos(a + 0.12) * r * 0.62, math.sin(a + 0.12) * r * 0.62)]
        prism(b, pts, depth * 0.7, M)


# --------------------------------------------------------------------------------------------- weapons and gear

def sword(k, hand, direction, length=1.05, side=V(1, 0, 0)):
    b = k.bm('body')
    g = k.bm('gilt')
    d = V(direction).normalized()
    hand = V(hand)
    sd = (V(side) - d * V(side).dot(d)).normalized()
    nrm = d.cross(sd)
    guard = hand + d * 0.06
    # grip + pommel
    tube(b, [hand - d * 0.1, guard], [0.02, 0.022], seg=8, per=1)
    sphere(g, hand - d * 0.12, 0.034, sc=(1, 1, 1), u=12, v=8)
    # cross-guard: swept with flared ends
    tube(g, [guard - sd * 0.17 + d * 0.025, guard - sd * 0.08, guard, guard + sd * 0.08, guard + sd * 0.17 + d * 0.025],
         [0.014, 0.018, 0.024, 0.018, 0.014], seg=8)
    sphere(g, guard, 0.03, sc=(1, 1, 1), u=10, v=6)
    # blade: diamond section tapering to a point, gilt fuller line
    n = 10
    rows = []
    for i in range(n + 1):
        t = i / n
        p = guard + d * (0.03 + t * length)
        w = 0.05 * (1 - t ** 2.2) + 0.004
        th = 0.012 * (1 - t) + 0.003
        rows.append([b.verts.new(p + sd * w), b.verts.new(p + nrm * th), b.verts.new(p - sd * w),
                     b.verts.new(p - nrm * th)])
    for i in range(n):
        for j in range(4):
            b.faces.new((rows[i][j], rows[i][(j + 1) % 4], rows[i + 1][(j + 1) % 4], rows[i + 1][j]))
    b.faces.new(list(reversed(rows[0])))
    tip = b.verts.new(guard + d * (0.03 + length + 0.05))
    for j in range(4):
        b.faces.new((rows[-1][j], rows[-1][(j + 1) % 4], tip))
    for s in (1, -1):
        tube(g, [guard + d * 0.06 + nrm * s * 0.012, guard + d * (length * 0.55) + nrm * s * 0.008],
             [0.005, 0.003], seg=5, per=1)


def heater_shield(k, c, fwd, up, size=0.36, emblem='sun'):
    b = k.bm('body')
    g = k.bm('gilt')
    M = Matrix.Translation(V(c)) @ basis(fwd, up)
    # curved heater: a sheet bent around the vertical axis
    def outline(u):
        # u in [0,1] across; returns (top_z, bottom_z) of the heater at that x
        x = (u - 0.5) * 2
        top = size * 0.62
        bot = -size * (0.25 + 0.95 * (1 - abs(x) ** 1.6))
        return top, bot

    def P(u, v):
        x = (u - 0.5) * size * 1.5
        top, bot = outline(u)
        z = top + (bot - top) * v
        y = -0.09 * math.cos((u - 0.5) * math.pi * 0.9) - 0.02 * math.sin(v * math.pi)
        return M @ V(x, y, z)

    sheet(b, P, 14, 12, 0.03)
    rim = [P(0, 1 - i / 6) for i in range(7)] + [P(i / 14, 0) for i in range(15)] + [P(1, i / 6) for i in range(7)]
    rim += [P(1 - i / 14, 1) for i in range(1, 15)]
    rim = [p + (M.to_3x3() @ V(0, -0.012, 0)) for p in rim]
    tube(g, rim, [0.016] * len(rim), seg=6, per=1)
    if emblem == 'sun':
        sun_emblem(g, P(0.5, 0.38) + M.to_3x3() @ V(0, -0.02, 0), size * 0.42, M.to_3x3() @ V(0, -1, 0))
    elif emblem == 'cross':
        pc = P(0.5, 0.4) + M.to_3x3() @ V(0, -0.02, 0)
        Mc = Matrix.Translation(pc) @ basis(M.to_3x3() @ V(0, -1, 0), up)
        box(g, (0, 0, 0), (0.05, 0.03, size * 0.9), M=Mc, bevel=0.01)
        box(g, (0, 0, size * 0.12), (size * 0.6, 0.03, 0.05), M=Mc, bevel=0.01)
    return M


def staff(k, a, b_, crystal=True):
    b = k.bm('body')
    g = k.bm('gilt')
    a, b_ = V(a), V(b_)
    d = (b_ - a).normalized()
    # gnarled shaft with gilt bands
    mid1, mid2 = a.lerp(b_, 0.35) + V(0.012, 0, 0), a.lerp(b_, 0.7) + V(-0.01, 0.008, 0)
    tube(b, [a, mid1, mid2, b_], [0.022, 0.026, 0.024, 0.03], seg=10)
    for f in (0.3, 0.62, 0.92):
        p = a.lerp(b_, f)
        tube(g, [p, p + d * 0.03], [0.032, 0.032], seg=10, per=1, caps=(False, False))
    if crystal:
        top = b_ + d * 0.05
        # four gilt claws curving round the crystal
        side = d.cross(V(1, 0, 0)).normalized()
        side2 = d.cross(side).normalized()
        for i in range(4):
            a_ = math.pi / 2 * i + math.pi / 4
            o = side * math.cos(a_) + side2 * math.sin(a_)
            tube(g, [b_, b_ + o * 0.06 + d * 0.05, top + o * 0.07 + d * 0.12, top + o * 0.035 + d * 0.22],
                 [0.016, 0.014, 0.01, 0.005], seg=6, caps=(False, True))
        c = top + d * 0.12
        # crystal: elongated octahedron-ish gem in body material faceted
        v_top = b.verts.new(c + d * 0.17)
        v_bot = b.verts.new(c - d * 0.1)
        mids = []
        for i in range(6):
            a_ = math.pi / 3 * i
            o = side * math.cos(a_) + side2 * math.sin(a_)
            mids.append(b.verts.new(c + o * 0.055))
        for i in range(6):
            b.faces.new((mids[i], mids[(i + 1) % 6], v_top))
            b.faces.new((mids[(i + 1) % 6], mids[i], v_bot))


def rune_circle(k, c, r=0.15):
    """Fine gilt ring with an inner ring and six standing glyph plates, floating flat above the palm."""
    g = k.bm('gilt')
    c = V(c)
    up = V(0, 0, 1)
    torus(g, c, up, r, 0.008, seg=40, sseg=6)
    torus(g, c + V(0, 0, 0.0), up, r * 0.7, 0.005, seg=36, sseg=6)
    glyphs = [((-0.3, 0), (0.3, 0), (0.3, 1), (0.0, 1.3), (-0.3, 1)), ((-0.35, 0), (0.35, 0), (0, 1.3)),
              ((-0.3, 0), (0.3, 0), (0.3, 0.4), (0.0, 0.7), (0.3, 1.0), (0.3, 1.3), (-0.3, 1.3)),
              ((-0.1, 0), (0.1, 0), (0.1, 0.6), (0.4, 0.9), (0.25, 1.1), (0.0, 0.8), (-0.25, 1.1), (-0.4, 0.9),
               (-0.1, 0.6))]
    for i in range(6):
        a = 2 * math.pi * i / 6
        p = c + V(math.cos(a), math.sin(a), 0) * r * 0.85
        M = Matrix.Translation(p) @ basis(V(math.cos(a), math.sin(a), 0), up) @ Matrix.Diagonal((0.05, 1, 0.05, 1))
        prism(g, glyphs[i % len(glyphs)], 0.008, M)
    # a small faceted orb at the centre
    sphere(g, c + V(0, 0, 0.05), 0.03, u=8, v=6)


def bow(k, grip, target_dir, draw_hand, half=0.72, bend=0.2):
    """Recurve bow in the plane of the grip and the drawing hand; returns tips. String passes through the fingers."""
    b = k.bm('body')
    g = k.bm('gilt')
    grip, draw_hand = V(grip), V(draw_hand)
    fwd = V(target_dir).normalized()
    up = V(0, 0, 1)
    up = (up - fwd * up.dot(fwd)).normalized()
    pts, rad = [], []
    n = 14
    for i in range(n + 1):
        t = -1 + 2 * i / n
        z = t * half
        x = -bend * (t * t)  # limbs flex back towards the archer
        x += 0.07 * max(0.0, abs(t) - 0.82) / 0.18  # recurve flick forward at the tips
        pts.append(grip + up * z + fwd * x)
        rad.append(0.028 * (1 - 0.55 * abs(t)) + (0.006 if abs(t) < 0.12 else 0.0))
    tube(b, pts, rad, seg=8, per=2)
    tube(g, [grip - up * 0.07, grip + up * 0.07], [0.034, 0.034], seg=10, per=1, caps=(False, False))
    for s in (-1, 1):  # gilt tip nocks
        p = pts[0] if s < 0 else pts[-1]
        sphere(g, p, 0.016, u=8, v=6)
    tips = (pts[0], pts[-1])
    # the string: upper tip -> fingers -> lower tip, one piece
    tube(b, [tips[1], draw_hand, tips[0]], [0.0045, 0.0045, 0.0045], seg=5, per=1)
    return tips


def arrow(k, nock, head_dir, length=0.82):
    b = k.bm('body')
    g = k.bm('gilt')
    nock, d = V(nock), V(head_dir).normalized()
    tube(b, [nock, nock + d * length], [0.007, 0.007], seg=6, per=1)
    side = d.cross(V(0, 0, 1)).normalized()
    head = nock + d * length
    prism(g, [(-0.022, 0.0), (0.0, 0.085), (0.022, 0.0)], 0.008,
          Matrix.Translation(head) @ basis(side, d) @ Matrix.Rotation(math.radians(0), 4, 'Z'))
    for i in range(3):  # fletching
        a = 2 * math.pi * i / 3
        o = side * math.cos(a) + d.cross(side) * math.sin(a)
        p0 = nock + d * 0.03
        Mf = Matrix.Translation(p0) @ basis(o, d)
        prism(b, [(0.0, 0.0), (0.0, 0.14), (0.035, 0.1), (0.03, 0.02)], 0.004, Mf)


def quiver(k, c, axis, n_arrows=7):
    b = k.bm('body')
    g = k.bm('gilt')
    c, axis = V(c), V(axis).normalized()
    a0, a1 = c - axis * 0.3, c + axis * 0.26
    tube(b, [a0, c, a1], [0.06, 0.068, 0.072], ell=[(1, 0.75)] * 3, seg=12, caps=(True, False))
    for f in (0.15, 0.85):
        p = a0.lerp(a1, f)
        tube(g, [p, p + axis * 0.02], [0.075, 0.075], ell=[(1, 0.78)] * 2, seg=12, per=1, caps=(False, False))
    side = axis.cross(V(0, -1, 0)).normalized()
    rnd = random.Random(3)
    for i in range(n_arrows):
        off = side * rnd.uniform(-0.04, 0.04) + axis.cross(side) * rnd.uniform(-0.03, 0.03)
        base = a1 + off - axis * 0.05
        tip = base + (axis + side * rnd.uniform(-0.12, 0.12)).normalized() * 0.2
        tube(b, [base, tip], [0.006, 0.006], seg=5, per=1)
        d = (tip - base).normalized()
        for j in range(3):
            a = 2 * math.pi * j / 3
            o = side * math.cos(a) + d.cross(side) * math.sin(a)
            prism(b, [(0.0, 0.0), (0.0, 0.1), (0.028, 0.075), (0.024, 0.01)], 0.004,
                  Matrix.Translation(tip - d * 0.11) @ basis(o, d))


def mace(k, hand, d, length=0.62):
    b = k.bm('body')
    g = k.bm('gilt')
    hand, d = V(hand), V(d).normalized()
    tube(b, [hand - d * 0.12, hand + d * length], [0.019, 0.022], seg=8, per=1)
    for f in (-0.12, 0.08):
        tube(g, [hand + d * f, hand + d * (f + 0.03)], [0.026, 0.026], seg=8, per=1, caps=(False, False))
    head = hand + d * (length + 0.06)
    sphere(b, head, 0.06, sc=(1, 1, 1.15), u=12, v=8)
    side = d.cross(V(0, 0, 1))
    if side.length < 1e-6:
        side = d.cross(V(1, 0, 0))
    side.normalize()
    s2 = d.cross(side)
    for i in range(7):  # flanges
        a = 2 * math.pi * i / 7
        o = side * math.cos(a) + s2 * math.sin(a)
        Mf = Matrix.Translation(head) @ basis(o, d)
        prism(g, [(-0.0, -0.08), (0.0, 0.08), (0.04, 0.05), (0.05, -0.02), (0.03, -0.07)], 0.012,
              Mf @ Matrix.Translation((0, 0, 0)) @ Matrix.Diagonal((1, 1, 1, 1)) @ Matrix.Translation((0.0, 0.0, 0.0)))
    sphere(g, head + d * 0.085, 0.022, u=8, v=6)


def sun_relic(k, hand, up=V(0, 0.0, 1), fwd=V(0, -1, 0)):
    """Short haft ending in a solid gilt sun: disc, ring and alternating straight and wavy rays."""
    b = k.bm('body')
    g = k.bm('gilt')
    hand, up = V(hand), V(up).normalized()
    top = hand + up * 0.3
    tube(b, [hand - up * 0.1, top], [0.02, 0.02], seg=8, per=1)
    tube(g, [hand + up * 0.06, hand + up * 0.09], [0.028, 0.028], seg=8, per=1, caps=(False, False))
    c = top + up * 0.15
    M = Matrix.Translation(c) @ basis(fwd, up)
    cyl(g, (0, 0, 0), 0.075, 0.075, 0.035, M=M @ Matrix.Rotation(math.radians(90), 4, 'X'), seg=24)
    torus(g, c, fwd, 0.095, 0.012, seg=32, sseg=6)
    for i in range(16):
        a = 2 * math.pi * i / 16
        L = 0.2 if i % 2 == 0 else 0.15
        w = 0.03 if i % 2 == 0 else 0.02
        pts = [(math.cos(a - w / 0.1) * 0.1, math.sin(a - w / 0.1) * 0.1), (math.cos(a) * L, math.sin(a) * L),
               (math.cos(a + w / 0.1) * 0.1, math.sin(a + w / 0.1) * 0.1)]
        prism(g, pts, 0.022, M)
    # stern face of the sun in low relief: just a raised boss
    sphere(g, c + fwd * 0.02, 0.05, sc=(1, 0.35, 1), M=None, u=14, v=8)
    # haft joins the disc
    tube(g, [top, c - up * 0.07], [0.022, 0.03], seg=8, per=1)


# --------------------------------------------------------------------------------------------- helmets and heads

def great_helm(k, head, fwd=V(0, -1, 0), tilt=0.0, crest=True):
    """Rounded great helm with a gilt-edged visor slit, breaths and a short plume crest."""
    b = k.bm('body')
    g = k.bm('gilt')
    head = V(head)
    M = Matrix.Translation(head) @ basis(fwd, V(0, 0, 1)) @ Matrix.Rotation(math.radians(tilt), 4, 'X')
    # skull + face plate as an ellipsoid split by the slit
    ellip_shell(b, (0, 0, 0.0), 0.118, 0.13, 0.135, 0.012, 0, 360, 2, 90, M=M, nu=20, nv=7)
    ellip_shell(b, (0, 0, 0.0), 0.118, 0.13, 0.15, 0.012, 0, 360, -88, -14, M=M, nu=20, nv=7)
    # faceplate ridge
    for z0, z1 in ((0.02, 0.13), (-0.13, -0.02)):
        tube(b, [M @ V(0, -0.132, z0), M @ V(0, -0.136, (z0 + z1) / 2), M @ V(0, -0.128, z1)], [0.012, 0.014, 0.01],
             seg=6, per=2)
    # dark slit interior (shadow material) and the two protruding visor lips that frame it
    sh = k.bm('shadow')
    ellip_shell(sh, (0, 0.004, -0.006), 0.112, 0.122, 0.034, 0.012, -70, 70, -30, 30, M=M, nu=10, nv=2)
    for zl, rr in ((0.016, 0.017), (-0.03, 0.013)):
        pts = [M @ V(math.sin(math.radians(a)) * 0.13, -math.cos(math.radians(a)) * 0.142, zl) for a in range(-70, 71, 14)]
        tube(b, pts, [rr] * len(pts), ell=[(1.0, 0.7)] * len(pts), seg=8, per=3, flat_up=(0, 0, 1))
    # brow ridge over the slit (gives the helm a frowning face)
    pts = [M @ V(math.sin(math.radians(a)) * 0.128, -math.cos(math.radians(a)) * 0.14, 0.052 + 0.012 * abs(a) / 60)
           for a in range(-60, 61, 12)]
    tube(b, pts, [0.012] * len(pts), seg=6, per=3)
    # gilt brow band and cross
    ellip_shell(g, (0, 0, 0.0), 0.121, 0.133, 0.137, 0.008, -95, 95, 9, 15, M=M, nu=14, nv=1)
    box(g, (0, -0.133, -0.07), (0.012, 0.01, 0.1), M=M, bevel=0.003)
    for sx in (-1, 1):
        for i in range(5):
            box(sh, (sx * (0.035 + 0.012 * i), -0.118 + 0.01 * i, -0.075), (0.006, 0.012, 0.02), M=M)
    if crest:
        # gilt crown ring + flowing horsehair crest swept back
        tube(g, [M @ V(0, -0.02, 0.125), M @ V(0, 0.0, 0.142), M @ V(0, 0.04, 0.12)], [0.02, 0.024, 0.02], seg=8)
        crest_pts = [M @ V(0, -0.07, 0.15), M @ V(0, 0.0, 0.24), M @ V(0, 0.11, 0.23), M @ V(0.03, 0.24, 0.1),
                     M @ V(0.07, 0.33, -0.08)]
        tube(b, crest_pts, [0.04, 0.065, 0.07, 0.055, 0.015], ell=[(0.45, 1.0)] * 5, seg=10, flat_up=(1, 0, 0))


def masked_bascinet(k, head, fwd=V(0, -1, 0), tilt=0.0):
    """Cleric: rounded bascinet, smooth face mask with a cross-shaped slit, gilt sun circlet."""
    b = k.bm('body')
    g = k.bm('gilt')
    head = V(head)
    M = Matrix.Translation(head) @ basis(fwd, V(0, 0, 1)) @ Matrix.Rotation(math.radians(tilt), 4, 'X')
    ellip_shell(b, (0, 0.0, 0.0), 0.115, 0.125, 0.15, 0.012, 0, 360, -80, 90, M=M, nu=20, nv=10,
                bulge=lambda p, u, v: p + V(0, -0.012 * max(0.0, -p.y / 0.125) * (1 - abs(p.z) / 0.15), 0.03 * max(0, p.z) ** 2 * 30))
    sh = k.bm('shadow')
    for (cx, cz, sx, sz) in ((0, -0.01, 0.016, 0.095), (0, 0.012, 0.11, 0.016)):
        box(sh, (cx, -0.124, cz), (sx, 0.02, sz), M=M)
    # raised brow over the cross
    tube(b, [M @ V(-0.07, -0.118, 0.04), M @ V(0, -0.132, 0.036), M @ V(0.07, -0.118, 0.04)], [0.01, 0.012, 0.01],
         seg=6, per=2)
    # circlet with small rays
    ellip_shell(g, (0, 0, 0.0), 0.119, 0.129, 0.153, 0.01, 0, 360, 22, 30, M=M, nu=24, nv=1)
    for i in range(9):
        a = math.radians(-80 + 20 * i)
        p = V(math.sin(a) * 0.118, -math.cos(a) * 0.128, 0.095)
        Mr = Matrix.Translation(M @ p) @ basis(M.to_3x3() @ V(math.sin(a), -math.cos(a), 0), M.to_3x3() @ V(0, 0, 1))
        prism(g, [(-0.012, 0), (0, 0.05 if i % 2 == 0 else 0.035), (0.012, 0)], 0.006, Mr)
    # camail (mail cape) to the shoulders
    tube(b, [M @ V(0, 0.0, -0.1), M @ V(0, 0.01, -0.17)], [0.11, 0.15], ell=[(1, 1.0), (1.2, 1.0)], seg=20, per=2,
         caps=(False, False))


def hood(k, head, fwd=V(0, -1, 0), tilt=0.0, scarf=True, deep=1.0, mat='body'):
    """Deep hood with a pointed back and a face opening; optional scarf over nose and mouth; the face stays in
    shadow (only the brow and a nose bridge are modelled, nothing that could look primitive)."""
    b = k.bm(mat)
    head = V(head)
    M = Matrix.Translation(head) @ basis(fwd, V(0, 0, 1)) @ Matrix.Rotation(math.radians(tilt), 4, 'X')
    # head mass inside (shadowed)
    ellip_shell(b, (0, 0.01, -0.005), 0.088, 0.1, 0.112, 0.02, 0, 360, -85, 85, M=M, nu=16, nv=8)
    # hood: azimuth leaves an opening at the front (u from 38 to 322 deg)
    def bul(p, u, v):
        back = max(0.0, p.y) / 0.15
        p = p + V(0, 0.05 * back * back * max(0, p.z + 0.04) * 6 * deep, 0.02 * back * max(0, p.z) * 8)
        return p
    ellip_shell(b, (0, 0.012, 0.0), 0.135, 0.15, 0.16, 0.016, 34, 326, -40, 88, M=M, nu=22, nv=9, bulge=bul)
    # brim fold around the opening
    pts = []
    for i in range(13):
        t = i / 12
        az = math.radians(34 + (326 - 34) * 0) if False else None
        a = math.radians(-40 + 128 * (1 - abs(t - 0.5) * 2))
        sgn = -1 if t < 0.5 else 1
        x = sgn * math.sin(math.radians(34)) * math.cos(a) * 0.137
        y = -math.cos(math.radians(34)) * math.cos(a) * 0.152 + 0.012
        z = math.sin(a) * 0.162
        pts.append(M @ V(x, y, z))
    tube(b, pts, [0.016] * len(pts), seg=6, per=2)
    # dark lining inside the hood: the face reads as a lit mask in a dark opening
    sh = k.bm('shadow')
    ellip_shell(sh, (0, 0.02, 0.0), 0.125, 0.14, 0.15, 0.008, 40, 320, -36, 84, M=M, nu=18, nv=7)
    # face: brow, straight nose, cheekbones, firm jaw (stylised, carved planes, no eyes)
    tube(b, [M @ V(-0.05, -0.092, 0.032), M @ V(0, -0.104, 0.026), M @ V(0.05, -0.092, 0.032)], [0.016, 0.018, 0.016],
         seg=6, per=2)
    prism(b, [(-0.016, 0.024), (0.0, 0.026), (0.016, 0.024), (0.0, -0.03)], 0.03,
          Matrix.Translation(M @ V(0, -0.1, -0.008)) @ basis(M.to_3x3() @ V(0, -1, 0.35), M.to_3x3() @ V(0, 0, 1)))
    for sx in (-1, 1):
        sphere(b, M @ V(sx * 0.048, -0.084, -0.005), 0.022, sc=(1.0, 0.7, 0.8))
    tube(b, [M @ V(-0.06, -0.06, -0.05), M @ V(-0.03, -0.088, -0.078), M @ V(0, -0.094, -0.084),
             M @ V(0.03, -0.088, -0.078), M @ V(0.06, -0.06, -0.05)], [0.016, 0.018, 0.02, 0.018, 0.016], seg=6, per=2)
    if scarf:
        tube(b, [M @ V(-0.098, -0.02, -0.04), M @ V(-0.07, -0.098, -0.035), M @ V(0, -0.118, -0.03),
                 M @ V(0.07, -0.098, -0.035), M @ V(0.098, -0.02, -0.04)],
             [0.04, 0.042, 0.044, 0.042, 0.04], ell=[(1.0, 0.6)] * 5, seg=10, flat_up=(0, 0, 1))
        for z in (-0.06, -0.012):
            pass
    # mantle collar over the shoulders
    tube(b, [M @ V(0, 0.0, -0.12), M @ V(0, 0.01, -0.2)], [0.13, 0.22], ell=[(1, 0.85), (1.15, 0.85)], seg=22, per=2,
         caps=(False, False))


def neck(k, chest_top, head, mat='body'):
    b = k.bm(mat)
    tube(b, [V(chest_top) - V(0, 0, 0.04), V(head) - V(0, 0, 0.06)], [0.06, 0.055], seg=12, per=2)


# --------------------------------------------------------------------------------------------- the four champions

def warrior(k):
    """Sword raised to the sky, sun shield forward, left boot on a broken stone, cape torn by the wind."""
    pelvis = V(0, 0.0, 1.0)
    chest = V(0, -0.02, 1.36)
    lean = V(0, -0.02, 0)
    hip_l, hip_r = V(0.105, 0, 0.99), V(-0.105, 0.01, 0.99)
    ank_l, toe_l = V(0.15, -0.33, 0.37), V(0.17, -0.48, 0.33)
    ank_r, toe_r = V(-0.16, 0.12, 0.08), V(-0.2, -0.04, 0.03)
    b = k.bm('body')
    # broken stone under the left boot
    rnd = random.Random(7)
    vs = sphere(b, (0.14, -0.36, 0.14), 0.2, sc=(1.25, 1.05, 0.95), u=10, v=7)
    for v in vs:
        v.co += V(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6)) * 0.03
        if v.co.z < 0.0:
            v.co.z = 0.0
    vs = sphere(b, (0.02, -0.18, 0.06), 0.1, sc=(1.2, 1.0, 0.7), u=8, v=5)
    for v in vs:
        v.co += V(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6)) * 0.02
        v.co.z = max(v.co.z, 0.0)
    kl = leg_plate(k, hip_l, ank_l, toe_l, pole=(0.1, -1, 0.3))
    kr = leg_plate(k, hip_r, ank_r, toe_r, pole=(-0.05, -1, 0.0))
    neck_top = torso_plate(k, pelvis, chest, lean=lean, width=1.05)
    tassets(k, pelvis, hip_l, hip_r, kl, kr)
    sh_l, sh_r = V(0.225, -0.01, 1.5), V(-0.225, 0.0, 1.5)
    hand_r = V(-0.29, -0.11, 2.0)
    el_r = arm(k, sh_r, hand_r, pole=(-1, 0.4, -0.2), gaunt_dir=V(1, 0, 0))
    pauldron(k, sh_l, 1, big=1.15)
    pauldron(k, sh_r, -1, big=1.15, el=el_r)
    sun_emblem(k.bm('gilt'), V(0, -0.162, 1.38), 0.06, V(0, -1, 0.1))
    sword(k, hand_r, V(0.08, -0.22, 1.0), length=1.0, side=V(1, 0, 0))
    hand_l = V(0.19, -0.37, 1.24)
    arm(k, sh_l, hand_l, pole=(1, 0.1, -0.6), gaunt_dir=V(0, 0, 1))
    heater_shield(k, V(0.24, -0.47, 1.22), V(0.25, -1, 0.05), V(0, 0, 1), size=0.36, emblem='sun')
    head = V(0, -0.04, 1.77)
    neck(k, neck_top, head)
    great_helm(k, head, fwd=V(-0.12, -1, 0.0), tilt=-12)
    cape(k, sh_l + V(-0.03, 0.08, 0.02), sh_r + V(0.03, 0.08, 0.02), length=1.45, width=0.95, wind=(-0.45, 0.42),
         folds=4, seed=0.7)
    # belt with gilt buckle and sword scabbard hanging at the left hip
    g = k.bm('gilt')
    tube(b, [pelvis + V(0.2, -0.06, 0.02), pelvis + V(0.3, 0.02, -0.25), pelvis + V(0.34, 0.14, -0.62)],
         [0.03, 0.028, 0.022], ell=[(1, 0.5)] * 3, seg=8)
    box(g, (0, -0.125, 0.99), (0.07, 0.02, 0.05), bevel=0.008)


def mage(k):
    """Staff with a claw-held crystal raised high, a fine rune circle floating over the open left palm."""
    pelvis = V(0, 0.0, 1.0)
    chest = V(0, 0.0, 1.36)
    hip_l, hip_r = V(0.1, 0, 0.99), V(-0.1, 0, 0.99)
    # long robe from the chest down with a stride
    b = k.bm('body')
    g = k.bm('gilt')
    leg_plate(k, hip_l, V(0.12, -0.22, 0.08), V(0.13, -0.38, 0.03), pole=(0, -1, 0.2), boots=True)
    leg_plate(k, hip_r, V(-0.13, 0.12, 0.08), V(-0.15, -0.03, 0.03), pole=(0, -1, 0), boots=True)
    tube(b, [pelvis - V(0, 0, 0.05), V(0, 0, 1.14), chest, V(0, 0.0, 1.5), V(0, 0.0, 1.57)],
         [0.15, 0.13, 0.18, 0.16, 0.08], ell=[(1, 0.75), (1, 0.7), (1, 0.7), (1, 0.66), (1, 1)], seg=20,
         caps=(False, False), flat_up=(1, 0, 0))
    robe_skirt(k, V(0, 0.0, 1.06), 0.02, 0.16, 0.36, folds=9, stride=0.12, sway=(0.04, 0.1), ell=0.85)
    # stole: two gilt-edged bands down the front
    for s in (1, -1):
        pts = [V(s * 0.06, -0.1, 1.55), V(s * 0.07, -0.14, 1.36), V(s * 0.075, -0.15, 1.1), V(s * 0.08, -0.22, 0.6),
               V(s * 0.09, -0.27, 0.12)]
        tube(b, pts, [0.03] * 5, ell=[(1.0, 0.3)] * 5, seg=8, flat_up=(1, 0, 0))
        tube(g, [p + V(s * 0.032, -0.004, 0) for p in pts], [0.006] * 5, seg=5)
    # belt + pouch + hanging tome
    tube(g, [V(0, 0, 1.08) + V(0, 0.0, 0), V(0, 0, 1.1)], [0.15, 0.15], ell=[(1, 0.74)] * 2, seg=20, per=1,
         caps=(False, False), flat_up=(1, 0, 0))
    box(b, (0.17, -0.06, 0.92), (0.06, 0.13, 0.17), bevel=0.012)
    box(g, (0.205, -0.06, 0.92), (0.012, 0.11, 0.15), bevel=0.004)
    # shoulder mantle (short cape over shoulders)
    sh_l, sh_r = V(0.205, 0, 1.5), V(-0.205, 0, 1.5)
    ellip_shell(b, (0, 0.0, 1.47), 0.29, 0.2, 0.16, 0.018, 0, 360, -30, 60, nu=26, nv=5,
                bulge=lambda p, u, v: p + V(0, 0, -0.012 * math.sin(u * math.pi * 14) * (1 - v)))
    ellip_shell(g, (0, 0.0, 1.47), 0.292, 0.202, 0.16, 0.01, 0, 360, -30, -24, nu=26, nv=1)
    cape(k, sh_l + V(-0.04, 0.09, 0.0), sh_r + V(0.04, 0.09, 0.0), length=1.42, width=0.8, wind=(0.25, 0.32),
         folds=5, seed=1.8)
    hand_r = V(-0.37, -0.09, 1.96)
    arm(k, sh_r, hand_r, pole=(-1, 0.3, -0.3), sleeve='wide', gaunt_dir=V(1, 0, 0))
    staff(k, hand_r + V(0.0, 0.03, -0.55), hand_r + V(0.03, -0.12, 0.62))
    hand_l = V(0.27, -0.33, 1.3)
    arm(k, sh_l, hand_l, pole=(1, 0.3, -0.8), sleeve='wide', gaunt_dir=V(0, 0, 1), open_palm=True)
    rune_circle(k, hand_l + V(0.02, -0.06, 0.16), r=0.15)
    head = V(0, -0.02, 1.74)
    neck(k, V(0, 0, 1.56), head)
    hood(k, head, fwd=V(0.15, -1, -0.08), tilt=4, scarf=False, deep=1.3)
    # beard: a long sculpted beard under the hood shadow gives the mage his age without a face
    tube(b, [head + V(0, -0.075, -0.06), head + V(0, -0.1, -0.15), head + V(0, -0.11, -0.27), head + V(0.0, -0.12, -0.38)],
         [0.055, 0.06, 0.045, 0.012], ell=[(1.0, 0.6)] * 4, seg=10, flat_up=(0, -1, 0))
    for s in (-1, 1):
        tube(b, [head + V(s * 0.05, -0.08, -0.05), head + V(s * 0.04, -0.105, -0.16), head + V(s * 0.02, -0.11, -0.3)],
             [0.024, 0.026, 0.008], seg=8)


def hunter(k):
    """Side-on archer at full draw: bow arm straight to the left, fingers at the jaw, quiver on the back."""
    pelvis = V(0.0, 0.0, 0.99)
    chest = V(0.0, 0.0, 1.35)
    hip_l, hip_r = V(0.1, 0, 0.98), V(-0.1, 0.0, 0.98)
    ank_l, toe_l = V(0.3, -0.04, 0.08), V(0.42, -0.1, 0.03)
    ank_r, toe_r = V(-0.26, 0.06, 0.08), V(-0.3, -0.1, 0.03)
    b = k.bm('body')
    g = k.bm('gilt')
    kl = leg_plate(k, hip_l, ank_l, toe_l, pole=(0.3, -1, 0.1), boots=True)
    kr = leg_plate(k, hip_r, ank_r, toe_r, pole=(-0.2, -1, 0.0), boots=True)
    # leather jerkin with a short skirt split at the sides
    tube(b, [pelvis - V(0, 0, 0.04), V(0, 0, 1.12), chest, V(0, 0.0, 1.49), V(0, 0, 1.56)],
         [0.15, 0.135, 0.18, 0.16, 0.08], ell=[(1, 0.72), (1, 0.7), (1, 0.7), (1, 0.62), (1, 1)], seg=20,
         caps=(False, False), flat_up=(1, 0, 0))
    for fy in (-1, 1):
        def P(u, v, fy=fy):
            x = (u - 0.5) * 0.3 * (1 + 0.3 * v)
            z = 1.02 - 0.34 * v
            y = fy * (0.12 + 0.05 * v) + fy * 0.015 * math.sin(u * 12 + v * 3) * v
            return V(x, y, z)
        sheet(b, P, 8, 5, 0.014)
    # lacing on the chest + belt with a knife
    for i in range(5):
        z = 1.18 + i * 0.06
        tube(g, [V(-0.025, -0.13 - 0.004 * i, z), V(0.025, -0.13 - 0.004 * i, z + 0.03)], [0.004, 0.004], seg=4,
             per=1)
    tube(b, [V(0, 0, 1.0), V(0, 0, 1.04)], [0.158, 0.158], ell=[(1, 0.75)] * 2, seg=20, per=1, caps=(False, False),
         flat_up=(1, 0, 0))
    box(g, (0, -0.122, 1.02), (0.06, 0.015, 0.045), bevel=0.006)
    box(b, (-0.15, -0.09, 0.9), (0.03, 0.05, 0.2), M=Matrix.Rotation(math.radians(12), 4, 'Y'), bevel=0.01)
    # leaf-shaped pauldron on the bow shoulder only
    sh_l, sh_r = V(0.2, 0.0, 1.5), V(-0.19, 0.02, 1.5)
    pauldron(k, sh_l, 1, big=0.85, lames=2)
    grip = V(0.74, -0.05, 1.56)
    draw = V(-0.03, -0.1, 1.66)
    arm(k, sh_l, grip, pole=(0, 0.3, -1), sleeve='leather', gaunt_dir=V(0, 0, 1))
    arm(k, sh_r, draw, pole=(-1, 0.45, 0.05), sleeve='leather', gaunt_dir=V(0, 0, 1))
    bow(k, grip, V(1, -0.06, 0), draw, half=0.72, bend=0.17)
    arrow(k, draw + V(0.01, 0.0, 0.0), (grip + V(0, -0.02, 0.01)) - draw, length=0.9)
    quiver(k, V(-0.06, 0.16, 1.32), V(-0.45, 0.25, 1.0))
    tube(b, [V(0.17, -0.12, 1.5), V(0.0, -0.15, 1.28), V(-0.16, -0.08, 1.04)], [0.018] * 3, ell=[(1, 0.4)] * 3, seg=6,
         flat_up=(0, -1, 0))  # quiver strap across the chest
    head = V(0.03, -0.03, 1.73)
    neck(k, V(0, 0, 1.55), head)
    hood(k, head, fwd=V(1, -0.5, 0), tilt=0, scarf=True, deep=1.0)
    cape(k, sh_l + V(-0.04, 0.1, 0.03), sh_r + V(0.04, 0.1, 0.03), length=1.0, width=0.6, wind=(-0.38, 0.22),
         folds=4, seed=2.6, hem_gilt=False, nu=12, nv=12)


def cleric(k):
    """The sun relic raised above the head, the flanged mace held low and ready, long tabard over plate."""
    pelvis = V(0, 0.0, 1.0)
    chest = V(0, -0.01, 1.36)
    hip_l, hip_r = V(0.105, 0, 0.99), V(-0.105, 0, 0.99)
    ank_l, toe_l = V(0.15, -0.22, 0.08), V(0.17, -0.38, 0.03)
    ank_r, toe_r = V(-0.15, 0.13, 0.08), V(-0.18, -0.03, 0.03)
    kl = leg_plate(k, hip_l, ank_l, toe_l, pole=(0.05, -1, 0.1))
    kr = leg_plate(k, hip_r, ank_r, toe_r, pole=(0, -1, 0))
    neck_top = torso_plate(k, pelvis, chest, lean=V(0, -0.01, 0), width=1.0)
    tabard(k, chest, pelvis, 0.32, 0.3, sway=(0.03, 0.06))
    sh_l, sh_r = V(0.22, 0, 1.5), V(-0.22, 0, 1.5)
    hand_l = V(0.2, -0.1, 2.08)
    el_l = arm(k, sh_l, hand_l, pole=(1, 0.3, -0.1), gaunt_dir=V(-1, 0, 0))
    pauldron(k, sh_l, 1, big=1.0, el=el_l)
    pauldron(k, sh_r, -1, big=1.0)
    sun_relic(k, hand_l, up=V(-0.08, -0.12, 1.0), fwd=V(0, -1, -0.15))
    hand_r = V(-0.3, -0.2, 1.05)
    arm(k, sh_r, hand_r, pole=(-1, 0.6, 0.2), gaunt_dir=V(0, -1, 0))
    mace(k, hand_r, V(-0.18, -0.6, -0.38), length=0.58)
    head = V(0.0, -0.035, 1.76)
    neck(k, neck_top, head)
    masked_bascinet(k, head, fwd=V(0.18, -1, 0.45), tilt=0)
    cape(k, sh_l + V(-0.03, 0.09, 0.0), sh_r + V(0.03, 0.09, 0.0), length=1.55, width=0.85, wind=(0.18, 0.3),
         folds=6, seed=4.2)
    # prayer beads hanging from the belt and a small book chained at the hip
    b = k.bm('body')
    g = k.bm('gilt')
    pts = [V(0.12, -0.12, 0.98), V(0.14, -0.15, 0.82), V(0.15, -0.14, 0.7)]
    for i in range(9):
        p = spline(pts, 4)[0][i]
        sphere(g, p, 0.012, u=6, v=4)
    box(b, (-0.17, -0.08, 0.86), (0.05, 0.12, 0.15), M=Matrix.Rotation(math.radians(-8), 4, 'Y'), bevel=0.01)
    box(g, (-0.197, -0.08, 0.86), (0.008, 0.1, 0.13), M=Matrix.Rotation(math.radians(-8), 4, 'Y'), bevel=0.003)


CLASSES = {'warrior': warrior, 'mage': mage, 'hunter': hunter, 'cleric': cleric}


# --------------------------------------------------------------------------------------------- objects

def _to_objects(k, prefix, M, world_scale, collection, smooth_angle=48.0):
    objs = []
    for mat, b in k.b.items():
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        for f in b.faces:
            f.smooth = True
        name = '%s_%s__%s' % (prefix, mat, RBX.get(mat, 'SmoothPlastic'))
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        b.free()
        try:
            me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        except Exception:
            pass
        mm = {'bronze': mat_bronze, 'marble': mat_marble, 'gilt': mat_gilt, 'shadow': mat_shadow}[mat](world_scale)
        me.materials.append(mm)
        ob = bpy.data.objects.new(name, me)
        ob.matrix_world = M
        collection.objects.link(ob)
        objs.append(ob)
    return objs


def tri_count(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


def build_statue(cls, material='bronze', location=(0, 0, 0), rotation=0.0, height=11.0, collection=None,
                 max_tris=10000):
    """One champion statue as objects (body material + gilt). Returns the list of objects."""
    collection = collection or bpy.context.scene.collection
    k = Kit(material)
    CLASSES[cls](k)
    s = height / H0
    M = Matrix.Translation(V(location)) @ Matrix.Rotation(math.radians(rotation), 4, 'Z') @ Matrix.Scale(s, 4)
    objs = _to_objects(k, 'statue_%s' % cls, M, s, collection)
    n = tri_count(objs)
    if n > max_tris:
        ratio = max_tris / n
        for o in objs:
            md = o.modifiers.new('lod', 'DECIMATE')
            md.ratio = ratio
            md.use_collapse_triangulate = True
        dg = bpy.context.evaluated_depsgraph_get()
        n2 = 0
        for o in objs:
            ev = o.evaluated_get(dg)
            n2 += sum(len(p.vertices) - 2 for p in ev.data.polygons)
        print('STATUE', cls, 'tris raw', n, '->', n2)
    else:
        print('STATUE', cls, 'tris', n)
    return objs


# --------------------------------------------------------------------------------------------- gothic plinth

def _text_mesh(b, text, M, size, depth):
    """Raised capital letters (the same stone) via a Blender text object converted into the bmesh."""
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = text
    cu.size = size
    cu.extrude = depth / 2
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_character = 1.15
    cu.resolution_u = 3
    ob = bpy.data.objects.new('txt', cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    # letters lie in XY (normal +Z): stand them up facing -Y
    R = Matrix.Rotation(math.radians(90), 4, 'X')
    tmp = bmesh.new()
    tmp.from_mesh(me)
    bmesh.ops.transform(tmp, matrix=M @ R, verts=tmp.verts)
    me2 = bpy.data.meshes.new('tmp')
    tmp.to_mesh(me2)
    tmp.free()
    b.from_mesh(me2)
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me2)


def build_plinth(location=(0, 0, 0), rotation=0.0, width=4.0, height=6.2, name='AELRIC', crest='sword',
                 collection=None, stone_hex='#8E8A82', title='CZEMPION SEZONU'):
    """Tall gothic plinth: stepped base, a die with corner colonnettes, a pointed-arch panel with a carved crest
    and the champion's name in raised letters, a moulded cornice and four corner pinnacles. Returns the top z."""
    collection = collection or bpy.context.scene.collection
    b = bmesh.new()
    w, h = width, height
    # base steps
    box(b, (0, 0, 0.3), (w + 1.5, w + 1.5, 0.6), bevel=0.05)
    box(b, (0, 0, 0.8), (w + 0.9, w + 0.9, 0.4), bevel=0.06)
    box(b, (0, 0, 1.08), (w + 0.6, w + 0.6, 0.16), bevel=0.05)
    die_z0, die_z1 = 1.16, h - 1.2
    dh = die_z1 - die_z0
    box(b, (0, 0, die_z0 + dh / 2), (w, w, dh), bevel=0.03)
    for kf in range(4):
        Mf = Matrix.Rotation(math.radians(90 * kf), 4, 'Z')
        # corner colonnette (on the corner at +x,-y of this face)
        cx, cy = w / 2, -w / 2
        cyl(b, (cx, cy, die_z0 + 0.12), 0.24, 0.24, 0.24, M=Mf, seg=12)
        cyl(b, (cx, cy, die_z0 + dh / 2), 0.16, 0.16, dh - 0.3, M=Mf, seg=12)
        for zz in (die_z0 + dh * 0.33, die_z0 + dh * 0.66):
            cyl(b, (cx, cy, zz), 0.19, 0.19, 0.07, M=Mf, seg=12)
        cyl(b, (cx, cy, die_z1 - 0.14), 0.16, 0.26, 0.2, M=Mf, seg=12)
        # sunk pointed-arch panel
        pw = w * 0.62
        ph = dh * 0.8
        pz = die_z0 + dh * 0.1
        arch = []
        steps = 10
        for i in range(steps + 1):  # right half of a pointed arch, from springing up to apex
            t = i / steps
            a = math.radians(60 * t)
            x = pw / 2 - (pw) * (1 - math.cos(a)) * 0.5 / (1 - math.cos(math.radians(60))) * 0.5 * 2 / 2
            x = pw / 2 - pw * 0.5 * (1 - math.cos(a)) / (1 - math.cos(math.radians(60)))
            z = pz + ph * 0.72 + pw * 0.5 * math.sin(a) / math.sin(math.radians(60)) * 0.62
            arch.append((x, z))
        outline = [(-pw / 2, pz), (pw / 2, pz)] + arch + [(-x, z) for x, z in reversed(arch)][1:]
        prism(b, outline, 0.06, Mf @ Matrix.Translation((0, -w / 2 + 0.0, 0)))  # face slab (thin)
        # arch moulding (raised frame) following the outline
        frame_pts = [Mf @ V(x, -w / 2 - 0.05, z) for x, z in outline] + [Mf @ V(outline[0][0], -w / 2 - 0.05,
                                                                                    outline[0][1])]
        tube(b, frame_pts, [0.06] * len(frame_pts), seg=6, per=1)
        if kf == 0:
            # carved crest: shield with crossed swords / sun in relief, the name and the title below
            sc = Mf @ Matrix.Translation((0, -w / 2 - 0.07, pz + ph * 0.66))
            sh = [(0, -0.75), (0.42, -0.42), (0.55, 0.2), (0.55, 0.45), (-0.55, 0.45), (-0.55, 0.2), (-0.42, -0.42)]
            prism(b, [(x * 1.0, z * 1.0) for x, z in sh], 0.1, sc)
            prism(b, [(x * 0.82, z * 0.82 + 0.02) for x, z in sh], 0.16, sc)
            if crest == 'sword':
                for s in (1, -1):
                    Ms = sc @ Matrix.Translation((0, -0.1, -0.05)) @ Matrix.Rotation(math.radians(35 * s), 4, 'Y')
                    box(b, (0, 0, 0), (0.07, 0.06, 1.25), M=Ms, bevel=0.015)
                    box(b, (0, 0, -0.38), (0.3, 0.07, 0.06), M=Ms, bevel=0.015)
            else:
                torus(b, sc @ V(0, -0.12, 0.0), sc.to_3x3() @ V(0, -1, 0), 0.22, 0.04, seg=24, sseg=6)
                for i in range(8):
                    a = 2 * math.pi * i / 8
                    prism(b, [(math.cos(a - 0.2) * 0.25, math.sin(a - 0.2) * 0.25), (math.cos(a) * 0.45,
                              math.sin(a) * 0.45), (math.cos(a + 0.2) * 0.25, math.sin(a + 0.2) * 0.25)], 0.08,
                          sc @ Matrix.Translation((0, -0.1, 0)))
            _text_mesh(b, name, Mf @ Matrix.Translation((0, -w / 2 - 0.08, pz + ph * 0.3)), 0.42, 0.06)
            _text_mesh(b, title, Mf @ Matrix.Translation((0, -w / 2 - 0.08, pz + ph * 0.13)), 0.2, 0.04)
        else:
            # quatrefoil tracery on the other faces
            c = Mf @ V(0, -w / 2 - 0.06, pz + ph * 0.5)
            for i in range(4):
                a = math.pi / 2 * i
                torus(b, c + Mf.to_3x3() @ V(math.cos(a) * 0.3, 0, math.sin(a) * 0.3), Mf.to_3x3() @ V(0, -1, 0),
                      0.28, 0.045, seg=20, sseg=6)
    # cornice: cavetto, gilt-free bead, crown moulding, top slab
    box(b, (0, 0, die_z1 + 0.08), (w + 0.25, w + 0.25, 0.16), bevel=0.04)
    for j, (dw, dz, hh) in enumerate(((0.5, 0.25, 0.14), (0.8, 0.4, 0.16), (1.05, 0.58, 0.2))):
        box(b, (0, 0, die_z1 + dz), (w + dw, w + dw, hh), bevel=0.05)
    box(b, (0, 0, die_z1 + 0.8), (w + 0.9, w + 0.9, 0.24), bevel=0.06)
    top = die_z1 + 0.92
    # small corner pinnacles with crockets
    for kf in range(4):
        Mf = Matrix.Rotation(math.radians(90 * kf + 45), 4, 'Z')
        c = Mf @ V(0, -(w + 0.6) / 2 * 1.41, top)
        box(b, (c.x, c.y, top + 0.22), (0.32, 0.32, 0.44), bevel=0.03)
        cyl(b, (c.x, c.y, top + 0.85), 0.2, 0.0, 0.85, seg=8)
        for zz in (top + 0.62, top + 0.92):
            for q in range(4):
                a = math.pi / 2 * q + math.pi / 4
                sphere(b, (c.x + math.cos(a) * 0.14 * (1.2 - (zz - top) * 0.6), c.y + math.sin(a) * 0.14 *
                           (1.2 - (zz - top) * 0.6), zz), 0.05, u=6, v=4)
        sphere(b, (c.x, c.y, top + 1.32), 0.07, u=8, v=6)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    nm = 'plinth__Limestone'
    me = bpy.data.meshes.new(nm)
    b.to_mesh(me)
    b.free()
    try:
        me.set_sharp_from_angle(angle=math.radians(35))
    except Exception:
        pass
    me.materials.append(mat_stone(1.0, stone_hex))
    ob = bpy.data.objects.new(nm, me)
    ob.matrix_world = Matrix.Translation(V(location)) @ Matrix.Rotation(math.radians(rotation), 4, 'Z')
    collection.objects.link(ob)
    return V(location).z + top
