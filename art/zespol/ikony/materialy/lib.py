# Shared helpers of the material icons: numpy meshes, painted numpy textures, node materials, lights, render (Cycles).
# The camera looks along +Y at the XZ plane (orthographic), so shapes are designed straight in the picture plane.
import bpy, math, os
import numpy as np
from mathutils import Euler, Vector

RAW = '/tmp/ikony/materialy/raw'
rng = np.random.default_rng(7)


def lin(h):
    if not isinstance(h, str):
        return np.array(h, float)
    h = h.lstrip('#')
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mixc(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def curve(t, pts):
    """Smooth (PCHIP) curve through [(t, value)...]."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(pts, float)
    return PchipInterpolator(p[:, 0], p[:, 1:] if p.shape[1] > 2 else p[:, 1])(t)


def spline(t, pts):
    from scipy.interpolate import CubicSpline
    p = np.array(pts, float)
    return CubicSpline(np.linspace(0, 1, len(p)), p)(t)


def vnoise(shape, cells, seed=0, octaves=4):
    """Tileable-ish value noise 0..1 on a (H, W) grid."""
    from scipy.ndimage import zoom
    r = np.random.default_rng(seed)
    out = np.zeros(shape)
    amp, tot = 1., 0
    cy, cx = cells
    for _ in range(octaves):
        g = r.random((cy + 3, cx + 3))
        z = zoom(g, ((shape[0] / cy) + 1e-6, (shape[1] / cx) + 1e-6), order=3)[:shape[0], :shape[1]]
        out += amp * z
        tot += amp
        amp *= .5
        cy, cx = min(cy * 2, shape[0]), min(cx * 2, shape[1])
    return np.clip(out / tot, 0, 1)


# ------------------------------------------------------------------------------------------------------- scene
def reset(seed=7):
    global rng
    rng = np.random.default_rng(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = bpy.data.objects.new('root', None)
    bpy.context.scene.collection.objects.link(root)
    return root


def mesh(name, V, F, mat=None, uv=None, col=None, smooth=True, parent=True, sub=0, solid=0, attr=None):
    V = np.asarray(V, float)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], [tuple(int(i) for i in f) for f in F])
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    li = np.empty(len(me.loops), int)
    me.loops.foreach_get('vertex_index', li)
    if uv is not None:
        l = me.uv_layers.new(name='UV')
        l.uv.foreach_set('vector', np.asarray(uv, np.float32)[li].ravel())
    if col is not None:
        c = np.ones((len(V), 4), np.float32)
        c[:, :3] = col
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', c.ravel())
    for k, v in (attr or {}).items():
        a = me.attributes.new(k, 'FLOAT', 'POINT')
        a.data.foreach_set('value', np.asarray(v, np.float32))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = bpy.data.objects['root']
    if mat:
        me.materials.append(mat)
    if solid:
        m = ob.modifiers.new('s', 'SOLIDIFY')
        m.thickness = solid
        m.offset = 0
    if sub:
        m = ob.modifiers.new('ss', 'SUBSURF')
        m.levels = m.render_levels = sub
    return ob


def grid_faces(n, m, off=0, flip=False):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    a = (i * m + j).ravel() + off
    f = np.stack([a, a + 1, a + m + 1, a + m], 1)
    return f[:, ::-1] if flip else f


def frames(P, up=(0, 0, 1)):
    T = norm(np.gradient(P, axis=0))
    up = np.broadcast_to(np.asarray(up, float), P.shape)
    S = norm(np.cross(T, up))
    U = np.cross(S, T)
    return T, S, U


class Loft:
    """Tube with elliptic sections: P spine (n,3), w half width, a height above, b height below the spine.
    Angle v: 0 = +side, .25 = up, .5 = -side, .75 = down (side = T x up)."""

    def __init__(self, P, w, a=None, b=None, up=(0, 0, 1), m=72, e=1.0, fr=None):
        self.P = P
        n = len(P)
        self.n, self.m = n, m
        a = w if a is None else a
        b = a if b is None else b
        self.w, self.a, self.b = [np.broadcast_to(np.asarray(q, float), n) for q in (w, a, b)]
        self.T, self.S, self.U = fr or frames(P, up)
        v = np.linspace(0, 1, m) * 2 * np.pi
        c, s = np.cos(v), np.sin(v)
        c, s = np.sign(c) * abs(c) ** e, np.sign(s) * abs(s) ** e
        h = np.where(s[None] > 0, self.a[:, None], self.b[:, None])
        self.G = P[:, None] + self.S[:, None] * (self.w[:, None] * c[None])[..., None] \
            + self.U[:, None] * (h * s[None])[..., None]
        u = np.linspace(0, 1, n)
        self.uv = np.stack(np.meshgrid(u, np.linspace(0, 1, m), indexing='ij'), -1)

    def at(self, u, v):
        """Point(s) on the surface."""
        from scipy.ndimage import map_coordinates
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        q = np.stack([u.ravel() * (self.n - 1), np.mod(v.ravel(), 1) * (self.m - 1)])
        r = np.stack([map_coordinates(self.G[..., k], q, order=1, mode='nearest') for k in range(3)], -1)
        return r.reshape(u.shape + (3,))

    def normal(self, u, v, e=.01):
        du = self.at(np.clip(np.asarray(u) + e, 0, 1), v) - self.at(np.clip(np.asarray(u) - e, 0, 1), v)
        dv = self.at(u, np.asarray(v) + e) - self.at(u, np.asarray(v) - e)
        return norm(np.cross(dv, du))

    def build(self, name, mat, col=None, cap=True, **k):
        V = self.G.reshape(-1, 3)
        F = grid_faces(self.n, self.m).tolist()
        if cap:
            F.append(list(range(self.m - 1))[::-1])
            F.append([(self.n - 1) * self.m + i for i in range(self.m - 1)])
        return mesh(name, V, F, mat, self.uv.reshape(-1, 2), None if col is None else col.reshape(-1, 3), **k)


# ---------------------------------------------------------------------------------------------------- textures
def image(name, arr):
    H, W = arr.shape[:2]
    im = bpy.data.images.new(name, W, H, float_buffer=True, is_data=True)
    p = np.ones((H, W, 4), np.float32)
    p[..., :3] = arr if arr.ndim == 3 else arr[..., None]
    im.pixels.foreach_set(p.ravel())
    im.update()
    im.pack()
    return im


def scales(U, V, nu, nv, L=1.7, W=.62, point=0.):
    """Overlapping scales on coordinates U, V in 0..1 (free edge towards +U, V periodic).
    -> (t 0 root..1 free edge, r radial 0..1, height 0..1, id noise)."""
    a, b = U * nu, V * nv
    t = np.zeros_like(a)
    r = np.zeros_like(a)
    idn = np.zeros_like(a)
    done = np.zeros(a.shape, bool)
    base = np.floor(a)
    tab = np.random.default_rng(3).random((64, 64))
    for k in (-2, -1, 0, 1):
        c = base + k
        off = np.mod(c, 2) * .5
        bc = np.round(b - off) + off
        da = (a - c) / L
        db = (b - bc) / W
        db2 = np.abs(db) * (1 + point * np.clip(da, 0, 1) ** 2)
        rr = np.sqrt(np.clip(da, 0, None) ** 2 + db2 ** 2)
        hit = (~done) & (rr < 1) & (da > -.05)
        t[hit], r[hit] = da[hit], rr[hit]
        idn[hit] = tab[(c[hit] % 64).astype(int), (np.mod(np.floor(bc[hit]), nv) % 64).astype(int)]
        done |= hit
    h = np.where(done, .25 + .75 * t, 0) * (1 - sm(.86, 1, r) * .9)
    return t, r, h, idn


# --------------------------------------------------------------------------------------------------- materials
class NT:
    def __init__(self, mat):
        self.t = mat.node_tree
        self.t.nodes.clear()

    def n(self, kind, props=None, **inp):
        nd = self.t.nodes.new('ShaderNode' + kind)
        for k, v in (props or {}).items():
            setattr(nd, k, v)
        for k, v in inp.items():
            self.set(nd, int(k[1:]) if k[0] == '_' and k[1:].isdigit() else k.replace('_', ' '), v)
        return nd

    def set(self, nd, key, v):
        s = nd.inputs[key]
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        elif v is not None:
            if isinstance(v, (np.ndarray, list, tuple)):
                v = [float(q) for q in v]
                if len(v) == 3 and s.type == 'RGBA':
                    v += [1.]
            s.default_value = v

    def math(self, op, a, b=0., c=None, clamp=False):
        nd = self.n('Math', dict(operation=op, use_clamp=clamp), _0=a, _1=b)
        if c is not None:
            self.set(nd, 2, c)
        return nd.outputs[0]

    def mix(self, f, a, b, blend='MIX'):
        nd = self.n('Mix', dict(data_type='RGBA', blend_type=blend), _0=f, _6=a, _7=b)
        return nd.outputs[2]

    def ramp(self, f, stops):
        nd = self.n('ValToRGB', Fac=f)
        el = nd.color_ramp.elements
        while len(el) < len(stops):
            el.new(.5)
        for e, (p, c) in zip(el, stops):
            e.position = p
            e.color = [*(lin(c) if isinstance(c, str) else ([c] * 3 if np.isscalar(c) else c)), 1]
        return nd.outputs[0]

    def noise(self, scale, detail=5, rough=.6, dist=0., stretch=None, coord='Object'):
        tc = self.n('TexCoord').outputs[coord]
        if stretch:
            tc = self.n('Mapping', Vector=tc, Scale=stretch).outputs[0]
        return self.n('TexNoise', Vector=tc, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]


def pbr(name, color, rough=.5, metal=0., coat=0., mottle=(6, .35), bump=(40, .15), himg=None, hs=.4, hd=.02,
        edge=None, ao=.75, aod=.25, emit=None, sss=0., trans=0., ior=1.45, spec=.5, sheen=0., alpha=None,
        rough_img=None, translucent=0., stretch=None, hook=None):
    """color: hex/rgb, 'Col' (vertex colour), or image. edge=(hex, amount, radius): worn bright edges (bevel mask).
    emit: (hex or image or 'Glow' attribute colour, strength)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = NT(m)
    if isinstance(color, bpy.types.Image):
        c = N.n('TexImage', dict(image=color, extension='EXTEND')).outputs[0]
    elif isinstance(color, str) and color == 'Col':
        c = N.n('Attribute', dict(attribute_name='Col')).outputs[0]
    else:
        c = N.n('RGB').outputs[0]
        c.default_value = [*lin(color), 1]
    if mottle:
        f = N.noise(mottle[0], stretch=stretch)
        c = N.mix(1., c, N.ramp(f, [(.25, 1 - mottle[1]), (.75, 1 + mottle[1])]), 'MULTIPLY')
    if edge:
        bv = N.n('Bevel', dict(samples=2), Radius=edge[2] if len(edge) > 2 else .03).outputs[0]
        g = N.n('NewGeometry').outputs['Normal']
        dt = N.n('VectorMath', dict(operation='DOT_PRODUCT'), _0=bv, _1=g).outputs['Value']
        e = N.math('MULTIPLY', N.math('SUBTRACT', 1., dt), 5. * edge[1], clamp=True)
        c = N.mix(e, c, lin(edge[0]))
    if ao:
        occ = N.n('AmbientOcclusion', dict(samples=2), Distance=aod).outputs['AO']
        c = N.mix(1., c, N.ramp(occ, [(.15, 1 - ao), (.85, 1.)]), 'MULTIPLY')
    nrm = None
    if himg is not None:
        h = N.n('TexImage', dict(image=himg, extension='EXTEND', interpolation='Cubic')).outputs[0]
        nrm = N.n('Bump', Strength=hs, Distance=hd, Height=h).outputs[0]
    if bump:
        nrm = N.n('Bump', Strength=bump[1], Distance=.02, Height=N.noise(bump[0], stretch=stretch), Normal=nrm).outputs[0]
    p = N.n('BsdfPrincipled', Base_Color=c, Roughness=rough, Metallic=metal, IOR=ior, Normal=nrm)
    N.set(p, 'Coat Weight', coat)
    N.set(p, 'Coat Roughness', .22)
    N.set(p, 'Specular IOR Level', spec)
    N.set(p, 'Transmission Weight', trans)
    N.set(p, 'Sheen Weight', sheen)
    if sss:
        N.set(p, 'Subsurface Weight', sss)
        N.set(p, 'Subsurface Radius', (.12, .06, .04))
        N.set(p, 'Subsurface Scale', .5)
    if emit:
        ec, es = emit
        if isinstance(ec, bpy.types.Image):
            ec = N.n('TexImage', dict(image=ec, extension='EXTEND')).outputs[0]
        elif ec == 'Col':
            ec = c
        elif ec == 'Glow':
            ec = N.n('Attribute', dict(attribute_name='Glow')).outputs[0]
        else:
            ec = lin(ec)
        N.set(p, 'Emission Color', ec)
        N.set(p, 'Emission Strength', es)
    out = p.outputs[0]
    if translucent:
        tr = N.n('BsdfTranslucent', Color=c)
        out = N.n('MixShader', _0=translucent, _1=out, _2=tr.outputs[0]).outputs[0]
    if hook:
        out = hook(N, p, c, out) or out
    N.n('OutputMaterial', Surface=out)
    return m


def emissive(name, color, s=3.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = NT(m)
    e = N.n('Emission', Color=lin(color), Strength=s)
    N.n('OutputMaterial', Surface=e.outputs[0])
    return m


def crystal(name, deep, light, glow=.6, rough=.12, trans=.35, edge=.9, er=.03, scale=2.5):
    """Painted gem: facets of deep..light by noise and facing, bright bevelled edges, inner glow."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = NT(m)
    f = N.noise(scale, 6, .65, .6)
    v = N.n('TexVoronoi', dict(feature='DISTANCE_TO_EDGE'), Vector=N.n('TexCoord').outputs['Object'],
            Scale=scale * 1.3).outputs[0]
    c = N.ramp(f, [(.3, lin(deep)), (.55, (lin(deep) + lin(light)) / 2), (.78, lin(light))])
    crack = N.math('SUBTRACT', 1., N.math('MULTIPLY', v, 14., clamp=True))
    c = N.mix(N.math('MULTIPLY', crack, .45), c, lin(light))
    bv = N.n('Bevel', dict(samples=2), Radius=er).outputs[0]
    g = N.n('NewGeometry').outputs['Normal']
    dt = N.n('VectorMath', dict(operation='DOT_PRODUCT'), _0=bv, _1=g).outputs['Value']
    e = N.math('MULTIPLY', N.math('SUBTRACT', 1., dt), 9. * edge, clamp=True)
    white = lin(light) * .4 + .6
    c = N.mix(e, c, white)
    p = N.n('BsdfPrincipled', Base_Color=c, Roughness=rough, IOR=1.5)
    N.set(p, 'Transmission Weight', trans)
    N.set(p, 'Coat Weight', .6)
    N.set(p, 'Emission Color', c)
    N.set(p, 'Emission Strength', glow)
    N.set(p, 'Normal', N.n('Bump', Strength=.12, Distance=.03, Height=N.noise(scale * 4)).outputs[0])
    N.n('OutputMaterial', Surface=p.outputs[0])
    return m


# ----------------------------------------------------------------------------------------------------- objects
def rot(v, eul):
    R = np.array(Euler([math.radians(a) for a in eul]).to_matrix())
    return np.asarray(v) @ R.T


def gem(name, mat, base, direction, length, radius, sides=6, tip=.35, taper=.85, twist=None, tail=0.):
    """Faceted prism with a pointed end from `base` along `direction` (tail > 0: second point at the bottom)."""
    d = norm(np.asarray(direction, float))
    a = norm(np.cross(d, (0.3, 1, .2)))
    b = np.cross(d, a)
    an = np.arange(sides) / sides * 2 * np.pi + (rng.random() * 6 if twist is None else twist)
    rr = radius * (1 + rng.uniform(-.16, .16, sides))
    ring = lambda z, k, j=0.: np.asarray(base) + d * (z + j * rng.uniform(-1, 1, sides))[:, None] \
        + (np.cos(an) * rr * k)[:, None] * a + (np.sin(an) * rr * k)[:, None] * b
    z0 = np.zeros(sides)
    V = [ring(z0 + tail * length, 1.), ring(z0 + length * (1 - tip), taper, length * .05)]
    top = np.asarray(base) + d * length + a * radius * .15
    V = np.vstack(V + [top[None], (np.asarray(base))[None]])
    F = []
    for i in range(sides):
        j = (i + 1) % sides
        F += [(i, j, sides + j, sides + i), (sides + i, sides + j, 2 * sides), (j, i, 2 * sides + 1)]
    return mesh(name, V, F, mat, smooth=False)


def rock(name, mat, c, size, seed=0, sub=4, rough=.35, cuts=14, squash=(1, 1, 1)):
    """Chiselled stone: icosphere cut by random planes."""
    import bmesh
    r = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    V = np.array([v.co[:] for v in bm.verts])
    F = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    for _ in range(cuts):
        n = norm(r.normal(size=3))
        d = r.uniform(1 - rough * 1.3, 1 - rough * .3)
        h = V @ n
        V = V - np.where(h > d, h - d, 0)[:, None] * n
    return mesh(name, V * np.asarray(squash) * size + np.asarray(c), F, mat, smooth=False)


def tube(name, mat, pts, r, n=80, m=16, closed=False, up=(0, 1, 0.01), twist=0, strands=0):
    """Rope, cord or wire through points; strands > 1 twists that many thinner ropes together."""
    pts = np.asarray(pts, float)
    if closed:
        from scipy.interpolate import CubicSpline
        q = np.vstack([pts, pts[:1]])
        P = CubicSpline(np.arange(len(q)), q, bc_type='periodic')(np.linspace(0, len(pts), n))
    else:
        P = spline(np.linspace(0, 1, n), pts)
    R = np.broadcast_to(r, n) if np.isscalar(r) else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r)
    if strands < 2:
        return [Loft(P, R, up=up, m=m).build(name, mat)]
    T, S, U = frames(P, up)
    ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    obs = []
    for k in range(strands):
        a = ln / R.mean() * (twist or .55) + k * 2 * np.pi / strands
        Q = P + (S * np.cos(a)[:, None] + U * np.sin(a)[:, None]) * (R * .5)[:, None]
        obs += [Loft(Q, R * .56, up=up, m=10).build(f'{name}{k}', mat)]
    return obs


def ball(name, mat, c, r, scale=(1, 1, 1), n=48, uvrot=(0, 0, 0), col=None, attr=None):
    th = np.linspace(0, np.pi, n // 2)
    ph = np.linspace(0, 2 * np.pi, n)
    A, B = np.meshgrid(th, ph, indexing='ij')
    X = np.stack([np.sin(A) * np.cos(B), -np.cos(A), np.sin(A) * np.sin(B)], -1)
    V = rot(X.reshape(-1, 3) * np.asarray(scale) * r, uvrot) + np.asarray(c)
    uv = np.stack([B / 2 / np.pi, A / np.pi], -1).reshape(-1, 2)
    return mesh(name, V, grid_faces(n // 2, n, flip=True), mat, uv, None if col is None else col(A, B).reshape(-1, 3))


def cone(name, mat, base, tip, r, bend=None, n=14, m=14, col=None):
    """Tooth / spike."""
    base, tip = np.asarray(base, float), np.asarray(tip, float)
    t = np.linspace(0, 1, n)[:, None]
    P = base + (tip - base) * t
    if bend is not None:
        P = P + np.asarray(bend, float) * (t * (1 - t) * 4)
    rr = r * np.clip(1 - t[:, 0] ** 1.5, .03, 1)
    return Loft(P, rr, up=(.13, 1, .21), m=m).build(name, mat, col)


def fur(ob, mat, count, length, children=20, radius=.006, seed=1, clump=.55, rough=.08, gravity=.0, vg=None,
        tangent=0., brown=0.):
    ob.data.materials.append(mat)
    ps = ob.modifiers.new('fur', 'PARTICLE_SYSTEM').particle_system
    ps.seed = seed
    s = ps.settings
    s.type = 'HAIR'
    s.count = count
    s.hair_length = length
    s.hair_step = 5
    s.render_step = s.display_step = 4
    s.child_type = 'INTERPOLATED'
    s.rendered_child_count = children
    s.child_percent = 2
    s.clump_factor = clump
    s.clump_shape = -.2
    s.roughness_1 = rough
    s.roughness_1_size = .4
    s.roughness_2 = rough * .6
    s.roughness_endpoint = rough
    s.material = len(ob.data.materials)
    s.root_radius, s.tip_radius, s.radius_scale = 1., .1, radius
    s.effector_weights.gravity = gravity
    s.normal_factor = .012
    s.object_align_factor = (0, 0, 0)
    s.brownian_factor = brown
    return ps


def hair_mat(name, root, tip, rough=.45, var=.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = NT(m)
    hi = N.n('HairInfo')
    c = N.ramp(hi.outputs['Intercept'], [(0, lin(root) * .45), (.45, lin(root)), (1, lin(tip))])
    v = N.ramp(hi.outputs['Random'], [(0, 1 - var), (1, 1 + var)])
    c = N.mix(1., c, v, 'MULTIPLY')
    p = N.n('BsdfPrincipled', Base_Color=c, Roughness=rough)
    N.set(p, 'Specular IOR Level', .35)
    tr = N.n('BsdfTranslucent', Color=c)
    out = N.n('MixShader', _0=.25, _1=p.outputs[0], _2=tr.outputs[0]).outputs[0]
    N.n('OutputMaterial', Surface=out)
    return m


# ------------------------------------------------------------------------------------------------------ render
def light(name, loc, energy, color, size):
    d = bpy.data.lights.new(name, 'AREA')
    d.energy, d.color, d.size = energy, color, size
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def render(name, eul=(0, 0, 0), res=512, spp=28, key=1., rim=1., fill=1., warm=(1, .86, .68), cool=(.55, .72, 1.),
           world=.2, margin=1.1, fix=None):
    """Turns the model by `eul`, frames it to the picture and renders raw/<name>.png."""
    sc = bpy.context.scene
    root = bpy.data.objects['root']
    root.rotation_euler = [math.radians(a) for a in eul]
    bpy.context.view_layer.update()
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for o in sc.objects:
        if o.type == 'MESH' and not o.get('noframe'):
            V = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get('co', V)
            V = V.reshape(-1, 3)
            M = np.array(o.matrix_world)
            V = V @ M[:3, :3].T + M[:3, 3]
            lo, hi = np.minimum(lo, V.min(0)), np.maximum(hi, V.max(0))
    c, size = (lo + hi) / 2, max(hi[0] - lo[0], hi[2] - lo[2])
    if fix:
        size *= fix
    k = 2.4 / size  # normalise so that lights and node distances behave the same for every icon
    root.scale = (k, k, k)
    root.location = Vector(-c * k)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 2.4 * margin
    cam.location = (0, -12, 0)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    light('key', (-3.2, -4.2, 4.6), 500 * key, warm, 3.0)
    light('rim', (3.6, 3.2, 1.8), 520 * rim, cool, 1.6)
    light('rim2', (-2.5, 3.5, 3.2), 260 * rim, (1, .95, .88), 1.4)
    light('fill', (3.2, -5.5, -1.8), 70 * fill, (.75, .8, 1.), 4)
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .7, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = world
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    cy.samples = spp
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = .07
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 6, 2, 3, 5
    cy.caustics_reflective = cy.caustics_refractive = False
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = f'{RAW}/{name}.png'
    os.makedirs(RAW, exist_ok=True)
    bpy.ops.render.render(write_still=True)
