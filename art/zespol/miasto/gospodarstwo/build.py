"""City farmstead set (miasto.gospodarstwo, R22) for Vaelthorn: a barn, the Forge's water wheel, the alchemists' cauldron.

v1  stodola: old plank barn under a deep straw roof whose front eave is lifted like an eyebrow over the great doors,
             a hay door in the gable with a ladder; kociol: iron pot on three lion paws over a ring of stones, with a
             small shelf of vials beside it.
v2  stodola: stone and half-timbered tithe barn, half-hipped straw roof, a gabled porch over the doors;
             kociol: broad pot with a brass rune band on a stone dais, a crescent wall behind it, two steps to stir from.
v3  (chosen) barn of v1 + cauldron of v2 + wheel, with the critic's fixes (every change sits behind `V3`).
kolo (one for v1 and v2, v3_kolo for v3): overshot wheel (rotor, its own meshes `gos_kolo_*`, origin ON the axle, turns about Blender X)
             and its stand `gos_podpora_*` (stone pier, trestle, trough).

Front = Blender -Y, Z up, 1 unit = 1 stud. Meshes `gos_<rzecz>_<czesc>__<Roblox material>`, colour in the material.

python3 build.py v1|v2|v3                 -> <v>_stodola.glb, <v>_kociol.glb, kolo.glb, <v>.glb (all side by side) + counts
python3 build.py v1|v2|v3 render 1 2 3       -> <v>_N.png      (env PCT, SAMPLES, CAM=x,y,z,tx,ty,tz,lens, OUT, BACK=1)
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
MIA = os.path.dirname(HERE)
VER = sys.argv[1] if len(sys.argv) > 1 else 'v1'
V3 = VER == 'v3'
BACK = os.environ.get('BACK')       # debug: back faces glow magenta (Roblox does not draw them)
pi = math.pi

bpy.ops.wm.read_factory_settings(use_empty=True)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


#        key: (mesh part, Roblox material, colour, roughness, metallic, emission, alpha)
MT = {
    'kam': ('kamien', 'Slate', '#827C72', .93, 0, 0, 1),
    'kamc': ('kamien_ciemny', 'Slate', '#59544D', .95, 0, 0, 1),
    'des': ('deski', 'WoodPlanks', '#71604C', .9, 0, 0, 1),
    'desc': ('deski_ciemne', 'WoodPlanks', '#4D3E30', .92, 0, 0, 1),
    'bel': ('belki', 'Wood', '#33261C', .88, 0, 0, 1),
    'str': ('strzecha', 'Fabric', '#8A7350', .97, 0, 0, 1),
    'strc': ('strzecha_kalenica', 'Fabric', '#574A37', .97, 0, 0, 1),
    'sia': ('siano', 'Fabric', '#A48C52', .98, 0, 0, 1),
    'tyn': ('tynk', 'Plaster', '#CDBF9F', .95, 0, 0, 1),
    'okn': ('okna', 'Neon', '#FFB35C', .5, 0, 2.6, 1),
    # wheel
    'mok': ('drewno_mokre', 'WoodPlanks', '#5A4838', .45, 0, 0, 1),
    'zel': ('zelazo', 'Metal', '#3E3B3B', .5, .6, 0, 1),
    'wod': ('woda', 'Glass', '#4E9096', .08, 0, 0, .62),
    # cauldron
    'zlw': ('zeliwo', 'Metal', '#2B2A2E', .42, .55, 0, 1),
    'bra': ('mosiadz', 'Metal', '#8E6B38', .4, .8, 0, 1),
    'zar': ('zar', 'Neon', '#FF7A2E', .5, 0, 1.3, 1),
    'cie': ('ciecz', 'Neon', '#2E6046', .3, 0, .9, 1),
    'szk': ('szklo', 'Glass', '#5F8F9A', .12, 0, .12, .85),
    'zio': ('ziola', 'Grass', '#5E7448', .95, 0, 0, 1),
    'dre': ('drewno', 'Wood', '#4B382A', .9, 0, 0, 1),
}
if V3:
    for _k, _c in (('sia', '#857040'), ('zel', '#1E1E22'), ('kamc', '#4F4A45'), ('dre', '#3A2A1F')):
        MT[_k] = MT[_k][:2] + (_c,) + MT[_k][3:]
_mats = {}


def material(k):
    if k in _mats:
        return _mats[k]
    part, rbx, col, ro, me, em, al = MT[k]
    m = bpy.data.materials.new(part)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexcol(col)
    b.inputs['Roughness'].default_value = ro
    b.inputs['Metallic'].default_value = me
    if em:
        b.inputs['Emission Color'].default_value = hexcol(col)
        b.inputs['Emission Strength'].default_value = em
    if al < 1:
        b.inputs['Alpha'].default_value = al
    if BACK:
        nt = m.node_tree
        geo, mix, e = (nt.nodes.new(n) for n in ('ShaderNodeNewGeometry', 'ShaderNodeMixShader', 'ShaderNodeEmission'))
        e.inputs[0].default_value = (1, 0, 1, 1)
        nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
        nt.links.new(b.outputs[0], mix.inputs[1])
        nt.links.new(e.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs[0])
    _mats[k] = m
    return m


class Thing:
    def __init__(self, name, pivots=None, alias=None):
        self.name, self.bms, self.pivots, self.alias = name, {}, pivots or {}, alias or {}

    def add(self, k, bm, M=None, sub=''):
        """Takes a bmesh into the thing's mesh of material k (sub: a separate moving part)."""
        k = self.alias.get(k, k)
        if M is not None:
            bm.transform(M)
        me = bpy.data.meshes.new('t')
        bm.to_mesh(me)
        bm.free()
        self.bms.setdefault((sub, k), bmesh.new()).from_mesh(me)
        bpy.data.meshes.remove(me)

    def finish(self, at=(0, 0, 0), scale=1.0, rot=0.0):
        root = bpy.data.objects.new('gos_' + self.name, None)
        bpy.context.scene.collection.objects.link(root)
        tris = {}
        for (sub, k), bm in self.bms.items():
            piv = Vector(self.pivots.get((sub, k), self.pivots.get(sub, (0, 0, 0))))
            bm = bm.copy()
            bmesh.ops.translate(bm, vec=-piv, verts=bm.verts)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            nm = 'gos_%s_%s__%s' % (sub or self.name, MT[k][0], MT[k][1])
            me = bpy.data.meshes.new(nm)
            tris[nm] = len(bm.faces)
            bm.to_mesh(me)
            bm.free()
            me.materials.append(material(k))
            o = bpy.data.objects.new(nm, me)
            bpy.context.scene.collection.objects.link(o)
            o.parent = root
            o.location = piv
        root.location, root.scale, root.rotation_euler = at, (scale,) * 3, (0, 0, rot)
        self.tris = tris
        return root


T = None          # the thing being built
SUB = ['']
R = random.Random(1)


def put(k, bm, M=None):
    T.add(k, bm, M, SUB[0])


def TRS(loc=(0, 0, 0), rot=(0, 0, 0)):
    return (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
            @ Matrix.Rotation(rot[0], 4, 'X'))


def box(k, c, size, rot=(0, 0, 0), drop='', j=0.0, taper=1.0):
    """Box centred on c; drop = faces left out, e.g. '+y-z'; j = corner jitter; taper = scale of the +z end."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    dead = []
    for f in bm.faces:
        for i in range(0, len(drop), 2):
            if f.normal['xyz'.index(drop[i + 1])] * (1 if drop[i] == '+' else -1) > .9:
                dead.append(f)
    for v in bm.verts:
        s = taper if v.co.z > 0 else 1
        v.co = Vector((v.co.x * size[0] * s, v.co.y * size[1] * s, v.co.z * size[2]))
        if j:
            v.co += Vector((R.uniform(-j, j), R.uniform(-j, j), R.uniform(-j, j)))
    if dead:
        bmesh.ops.delete(bm, geom=list(set(dead)), context='FACES_ONLY')
    put(k, bm, TRS(c, rot))


def bb(k, x0, x1, y0, y1, z0, z1, drop='', j=0.0):
    box(k, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), drop=drop, j=j)


def beam(k, p0, p1, w, h, up=(0, 0, 1), ends=False, flat=None):
    """Timber from p0 to p1, w wide (across `up`), h thick (along `up`)."""
    a, b = Vector(p0), Vector(p1)
    x = (b - a).normalized()
    u = Vector(up)
    if abs(x.dot(u)) > .97:
        u = Vector((0, 1, 0))
    y = u.cross(x).normalized()
    z = x.cross(y)
    bm = bmesh.new()
    vs = [[bm.verts.new(p + y * sy * w / 2 + z * sz * h / 2) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
          for p in (a, b)]
    for i in range(4):
        n = (i + 1) % 4
        bm.faces.new((vs[0][i], vs[0][n], vs[1][n], vs[1][i]))
    cap = [bm.faces.new(vs[0][::-1]), bm.faces.new(vs[1])]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    dead = [] if ends else cap
    if flat is None:        # a timber on a wall (its `up` points out of the wall): no back face
        flat = T.name == 'stodola' and tuple(up) != (0, 0, 1) and up[2] == 0
    if flat:
        dead += [f for f in bm.faces if f not in cap and f.normal.dot(z) < -.9]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    put(k, bm)


def face(k, pts, toward):
    """One polygon whose normal points towards `toward` (a direction)."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.normal_update()
    if f.normal.dot(Vector(toward)) < 0:
        f.normal_flip()
    put(k, bm)


def lathe(k, prof, segs, loc=(0, 0, 0), rot=(0, 0, 0), a0=0.0, closed=False, jit=0.0):
    """Turned body: prof = [(r, z)] from the bottom up, faces outwards (r 0 = a point)."""
    bm = bmesh.new()
    rows = []
    for r, z in prof:
        if r < 1e-4:
            rows.append([bm.verts.new((0, 0, z))])
        else:
            rows.append([bm.verts.new((r * (1 + R.uniform(-jit, jit)) * math.cos(a0 + 2 * pi * i / segs),
                                       r * (1 + R.uniform(-jit, jit)) * math.sin(a0 + 2 * pi * i / segs), z))
                         for i in range(segs)])
    pairs = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else [])
    for a, b in pairs:
        for i in range(segs):
            n = (i + 1) % segs
            if len(a) == 1:
                bm.faces.new((a[0], b[n], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[n], b[0]))
            else:
                bm.faces.new((a[i], a[n], b[n], b[i]))
    put(k, bm, TRS(loc, rot))


def rod(k, p0, p1, r, segs=5, r2=None, caps=True, cap0=True, cap1=True):
    a, b = Vector(p0), Vector(p1)
    L = (b - a).length
    r2 = r if r2 is None else r2
    prof = ([(0, 0)] if caps and cap0 else []) + [(r, 0), (r2, L)] + ([(0, L)] if caps and cap1 else [])
    q = (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bm0 = T.bms.setdefault((SUB[0], T.alias.get(k, k)), bmesh.new())
    n0 = len(bm0.verts)
    lathe(k, prof, segs)
    bm0.verts.ensure_lookup_table()
    bmesh.ops.transform(bm0, matrix=Matrix.Translation(a) @ q, verts=bm0.verts[n0:])


def rock(k, loc, size, j=.13, cut=None, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.5)
    for v in bm.verts:
        v.co *= 1 + R.uniform(-j, j)
    # square it a little: a field stone, not a ball
    for v in bm.verts:
        v.co = Vector([math.copysign(abs(c * 2) ** .75 / 2, c) for c in v.co])
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -.55], context='FACES_ONLY')
    put(k, bm, TRS(loc, rot or (0, 0, R.random() * 6)))


def tuft(k, p, out, n=3, L=.7, w=.07):
    """Straws hanging out of a gap: thin triangles seen from the side `out`."""
    o = Vector(out)
    side = o.cross(Vector((0, 0, 1))).normalized()
    for _ in range(n + 2):
        a = Vector(p) + side * R.uniform(-.3, .3)
        d = o * R.uniform(.15, .4) + side * R.uniform(-.35, .35) - Vector((0, 0, R.uniform(.4, 1) * L))
        face(k, (a - side * w, a + side * w, a + d), o)


SEAMS = []        # (axis, side, distance, u, z0, z1) of every gap between two boards


def seam_hay(ax, u, z, L=1.0, s=1):
    """Straws pushed out of the board gap nearest to u: a narrow upright wisp along the gap, not a fan from one point."""
    _, _, d, u, _, _ = min((q for q in SEAMS if q[:2] == (ax, s) and q[4] < z - L and q[5] > z), key=lambda q: abs(q[3] - u))
    P = (lambda a, o, h: Vector((a, s * (d + o), h))) if ax == 'x' else (lambda a, o, h: Vector((s * (d + o), a, h)))
    out = P(0, 1, 0) - P(0, 0, 0)
    out = (out[0], out[1], .1)
    for i, (dz, du, l) in enumerate(((0, .05, .62), (-.16, -.13, .5), (-.3, .15, .7), (-.52, -.05, .55), (-.68, .1, .4))):
        a, h = u + (-.03 if i % 2 else .03), z + dz * L
        tip = P(u + du, .3, h - l * L * 1.35)
        face('sia', (P(a - .06, .1, h), P(a + .06, .1, h), P(a + .04 + du * .3, .27, h - .22), tip, P(a - .04 + du * .3, .27, h - .22)), out)


def sill_hay(x, y0, y1, z):
    """Hay spilling over the hay door's sill: one drape with a ragged lower edge."""
    ys = [y0 + (y1 - y0) * t for t in (0, .22, .34, .6, .74, 1)]
    up, dn = (.14, .34, .22, .4, .26, .12), (.12, .5, .3, .62, .34, .2)
    for i in range(5):
        a, b = ys[i], ys[i + 1]
        face('sia', ((x - .4, a, z + up[i]), (x - .4, b, z + up[i + 1]), (x + .1, b, z + .06), (x + .1, a, z + .06)), (.3, 0, 1))
        face('sia', ((x + .1, a, z + .06), (x + .1, b, z + .06), (x + .16, b, z - dn[i + 1]), (x + .16, a, z - dn[i])), (1, 0, 0))
    for t, w, l, lean in ((.16, .13, .75, -.05), (.27, .1, 1.05, .08), (.55, .12, .95, -.1), (.66, .15, 1.2, .04), (.86, .1, .7, .1)):
        c = y0 + (y1 - y0) * t
        face('sia', ((x + .17, c - w, z - .1), (x + .17, c + w, z - .1), (x + .22, c + lean, z - l)), (1, 0, 0))


# ------------------------------------------------------------------------------------------------ barn parts
W, D, H = 18.0, 12.0, 8.0
HW, HD = W / 2, D / 2
TAN = math.tan(math.radians(50))
EAVE, VERGE, THICK = 1.6, 1.0, 1.05


def interp(xs, ys, x):
    for (a, b), (c, d) in zip(zip(xs, xs[1:]), zip(ys, ys[1:])):
        if x <= b:
            return c + (d - c) * (x - a) / (b - a)
    return ys[-1]


def plinth(top, proud, seed, gate=None, flat=.4):
    """Field stone footing down to -3 (the ground falls away under the barn) with proud stones in two shades."""
    r = random.Random(seed)
    o = .25
    bb('kam', -HW - o, HW + o, -HD - o, HD + o, -3.0, top, drop='-z')
    for ax, s, half, d in (('x', -1, HW, HD), ('x', 1, HW, HD), ('y', -1, HD, HW), ('y', 1, HD, HW)):
        z = -1.1
        row = 0
        while z < top - .3:
            h = r.uniform(.75, 1.0)
            u = -half - o + (0 if row % 2 else .5)
            while u < half - .4:
                w = r.uniform(1.0, 2.0)
                ub = min(u + w, half + o)
                hit = gate and ax == 'x' and s < 0 and u < gate and ub > -gate and z + h > -.2
                if r.random() < proud and not hit:
                    k = r.choice(('kamc', 'kamc', 'kam'))
                    c = ((u + ub) / 2, (z + min(z + h, top - .02)) / 2)
                    sz = (ub - u - .1, min(z + h, top - .02) - z - .1)
                    p = d + o + .05
                    if ax == 'x':
                        box(k, (c[0], s * p, c[1]), (sz[0], .3, sz[1]), drop='%sy' % '-+'[s < 0], j=.05)
                    else:
                        box(k, (s * p, c[0], c[1]), (.3, sz[0], sz[1]), drop='%sx' % '-+'[s < 0], j=.05)
                elif r.random() < flat and not hit:      # a stone of the other shade, flush with the wall
                    p = s * (d + o + .035)
                    zz = min(z + h, top - .02) - .06
                    q = [(u + .06, z + .06), (ub - .06, z + .06 + r.uniform(-.04, .04)), (ub - .1, zz), (u + .1, zz)]
                    face('kamc', [(a, p, b) if ax == 'x' else (p, a, b) for a, b in q], (0, s, 0) if ax == 'x' else (s, 0, 0))
                u = ub
            z += h
            row += 1


def boards(ax, s, d, u0, u1, z0, ztop, step=1.25, j=.07, holes=()):
    """Upright boards of uneven width over a dark back wall; some shorter, some dark (the gaps show the dark)."""
    u = u0
    def P(uu, off, z):
        return (uu, s * (d + off), z) if ax == 'x' else (s * (d + off), uu, z)
    out = (0, s, 0) if ax == 'x' else (s, 0, 0)
    us = (1, 0, 0) if ax == 'x' else (0, 1, 0)
    while u < u1 - .15:
        ub = min(u + step * R.uniform(.75, 1.3), u1)
        if u1 - ub < .4:
            ub = u1
        mid = (u + ub) / 2
        lo = z0
        for a, b, hz0, hz1 in holes:
            if a < mid < b:
                lo = hz1
        a, b = u + R.uniform(.02, .09), ub - R.uniform(.02, .09)
        za, zb = ztop(a), ztop(b)
        if min(za, zb) - lo > .35:
            t = R.uniform(.12, .24)
            sl = R.uniform(-j, j)
            lz = lo + (R.uniform(-.1, .12) if lo == z0 else 0)
            k = 'desc' if R.random() < .3 else 'des'
            f = [P(a + sl, t, lz), P(b + sl, t + R.uniform(-.04, .04), lz + R.uniform(-.06, .06)), P(b, t, zb), P(a, t, za)]
            g = [P(a + sl, 0, lz), P(b + sl, 0, lz), P(b, 0, zb), P(a, 0, za)]
            face(k, f, out)
            face(k, (f[0], f[3], g[3], g[0]), [-c for c in us])
            face(k, (f[1], f[2], g[2], g[1]), us)
        SEAMS.append((ax, s, d, ub, lo, ztop(ub)))
        u = ub


def slope(sgn, xs, xl, bump=lambda x, t: 0, courses=(0, .36, .69, 1), sag=.35, verge=True, m='str', skip=None):
    """One side of a thatched roof in stepped courses. sgn = -1 front / +1 back; xs = columns (-1..1), xl(t) = half
    length at t (0 eave .. 1 ridge), bump(x, t) = extra height (the eyebrow over the doors)."""
    dt = THICK / math.cos(math.radians(50))
    y0, zE = HD + EAVE, H - EAVE * TAN
    zR = H + HD * TAN

    def low(x, t):
        X = x * xl(t)
        return Vector((X, sgn * y0 * (1 - t), zE + (zR - zE) * t + bump(X, t) - sag * (1 - x * x) * (.35 + .65 * t)))

    def top(x, t, butt):
        p = low(x, t)
        p.z += dt + butt
        return p
    outv = Vector((0, sgn, .8))
    for i, (ta, tb) in enumerate(zip(courses, courses[1:])):
        butt = .42 - .08 * i
        for a, b in zip(xs, xs[1:]):
            if i == 0 and skip and a == -skip:     # the porch stands here: no eave through it
                continue
            wa, wb = (noise.noise(Vector((x * 7.3, i * 3.1 + sgn, 1.7))) * .22 for x in (a, b))    # ragged lower edge
            pa, pb = top(a, max(ta + wa * .08 * (i > 0), 0), butt + wa), top(b, max(ta + wb * .08 * (i > 0), 0), butt + wb)
            face(m, (pa, pb, top(b, tb, 0), top(a, tb, 0)), outv)
            if i:
                face('strc', (pa, pb, top(b, ta, -.05), top(a, ta, -.05)), (0, sgn, -.2))
            else:      # the eave's cut edge: bright straw, tucked back under
                e = [low(x, 0) + Vector((0, -sgn * .35, -.1)) for x in (a, b)]
                face(m, (pa, pb, e[1], e[0]), (0, sgn, -.5))
    tw = (EAVE + .1) / y0
    for a, b in zip(xs, xs[1:]):            # soffit
        if skip and a == -skip:
            continue
        e = [low(x, 0) + Vector((0, -sgn * .35, -.1)) for x in (a, b)]
        face('strc', (e[0], e[1], low(b, tw), low(a, tw)), (0, 0, -1))
    if verge:
        for x in (-1, 1):
            for i, (ta, tb) in enumerate(zip(courses, courses[1:])):
                butt = .42 - .08 * i
                w = noise.noise(Vector((x * 7.3, i * 3.1 + sgn, 1.7))) * .22
                foot = (low(x, tw), low(x, 0) + Vector((0, -sgn * .35, -.1))) if i == 0 else (low(x, ta),)
                face('strc', (*foot, top(x, ta, butt + w), top(x, tb, 0), low(x, tb)), (x, 0, 0))
            q = [low(x, .36 / y0), low(x, 1)]
            i_ = [Vector((x * (HW - .1), p.y, p.z)) for p in q]
            face('strc', (q[0], q[1], i_[1], i_[0]), (0, -sgn, -1))
    return low, top, dt, zR


def ridge(x0, x1, z, sag, bands=6):
    """Ridge roll with binding bands."""
    n = 4
    P = [Vector((x0 + (x1 - x0) * i / n, 0, z - sag * (1 - (2 * i / n - 1) ** 2))) for i in range(n + 1)]
    for i, (a, b) in enumerate(zip(P, P[1:])):
        bm = bmesh.new()
        sec = [(-.95, -.75), (-.6, .3), (0, .62), (.6, .3), (.95, -.75)]
        va, vb = ([bm.verts.new(p + Vector((0, y, zz))) for y, zz in sec] for p in (a, b))
        for q in range(4):
            bm.faces.new((va[q], vb[q], vb[q + 1], va[q + 1]))
        if i == 0:
            bm.faces.new(va)
        if i == n - 1:
            bm.faces.new(vb[::-1])
        bm.normal_update()
        put('strc', bm)
    for i in range(bands):       # binding bands: thin strips over the roll
        x = x0 + (x1 - x0) * (i + .5) / bands
        zz = z - sag * (1 - (2 * (i + .5) / bands - 1) ** 2)
        sec = [(-1.0, -.72), (-.64, .36), (0, .69), (.64, .36), (1.0, -.72)]
        for (ya, za), (yb, zb) in zip(sec, sec[1:]):
            face('bel', [(x - .1, ya, zz + za), (x + .1, ya, zz + za), (x + .1, yb, zz + zb), (x - .1, yb, zz + zb)],
                 (0, ya + yb, 1))


def ladder(p0, p1, side, n=8, w=1.5):
    s = Vector(side).normalized() * w / 2
    a, b = Vector(p0), Vector(p1)
    up = (b - a).cross(s).normalized()
    for q in (-1, 1):
        beam('bel', a + s * q, b + s * q * .82, .2, .24, up=up, ends=True)
    for i in range(n):
        t = (i + .7) / (n + .4)
        c = a.lerp(b, t)
        q = s * (1 - .18 * t) * 1.1
        beam('des', c - q, c + q + Vector((0, 0, R.uniform(-.05, .05))), .16, .16)


def gates(y, w, h, k='des', arch=None):
    """Two shut leaves of uneven boards on a dark ground, hinge bands, one brace a leaf (both rising to the hinges:
    a chevron, no X), frame, a bar lying low across the meeting line is left out on purpose (no cross)."""
    top = arch or (lambda x: h)
    face('desc', [(-w, y, .05), (w, y, .05)] + [(x * w / 2, y, top(x * w / 2)) for x in (2, 1, 0, -1, -2)], (0, -1, 0))
    n = 4
    for s in (-1, 1):
        ys = y - .16 - (.07 if s > 0 else 0)
        for i in range(n):
            a, b = .05 + (w - .1) * i / n + .03, .05 + (w - .1) * (i + 1) / n - .03
            lo = .16 + R.uniform(0, .16)
            q = R.uniform(-.03, .03)
            pts = [(s * a, ys + q, lo), (s * b, ys + q, lo + R.uniform(-.05, .05)), (s * b, ys + q, top(s * b) - .08),
                   (s * a, ys + q, top(s * a) - .08)]
            face(k if (i + (s > 0)) % 3 else 'desc', pts, (0, -1, 0))
        for zz in (1.0, h - 1.5):
            beam('bel', (s * (.6 if V3 else .25), ys - .08, zz - (.18 if V3 and s > 0 else 0)), (s * (w - .05), ys - .08, zz + s * .04 - (.18 if V3 and s > 0 else 0)), .34, .18, up=(0, -1, 0))
        beam('bel', (s * .55, ys - .07, h - 1.75), (s * (w - .3), ys - .07, 1.25), .3, .14, up=(0, -1, 0))
        rod('bel', (s * .35, ys - .04, h * .45), (s * .35, ys - .26, h * .45), .17, 5, cap0=False)


def lantern(x, y, z):
    """Lamp on a shelf bracket held from below by a stay (nothing hangs)."""
    box('bel', (x, y + .1, z - .38), (.6, 1.0, .12))
    beam('bel', (x, y + .6, z - 1.1), (x, y - .2, z - .42), .16, .16)
    box('okn', (x, y, z), (.4, .4, .6), drop='-z+z')
    lathe('bel', [(.42, .28), (.12, .62), (0, .7)], 4, (x, y, z), a0=pi / 4)
    box('bel', (x, y, z - .3), (.5, .5, .08), drop='-z')


def haydoor(xf, y0, z0, w, h):
    """Hay door in a gable at x = xf (faces +X), shut leaf half full of hay behind it."""
    face('desc', [(xf + .27, y0 - w, z0), (xf + .27, y0 + w, z0), (xf + .27, y0 + w, z0 + h), (xf + .27, y0 - w, z0 + h)],
         (1, 0, 0))
    for i in range(3):
        a = y0 - w + .08 + (2 * w - .16) * i / 3
        box('des', (xf + .34, a + (2 * w - .16) / 6, z0 + h / 2 + .25), (.16, (2 * w - .3) / 3, h - .7), drop='-x', j=.03)
    beam('bel', (xf + .5, y0 - w + .1, z0 + h - .7), (xf + .5, y0 + w - .1, z0 + h - .66), .24, .14, up=(1, 0, 0))
    beam('bel', (xf + .5, y0 - w + .1, z0 + .95), (xf + .5, y0 + w - .1, z0 + .92), .24, .14, up=(1, 0, 0))
    for s in (-1, 1):
        bb('bel', xf, xf + .5, y0 + s * (w + .14) - .16, y0 + s * (w + .14) + .16, z0 - .2, z0 + h + .1, drop='-x-z')
    bb('bel', xf, xf + .55, y0 - w - .5, y0 + w + .5, z0 + h + .05, z0 + h + .4, drop='-x')
    bb('bel', xf, xf + .7, y0 - w - .5, y0 + w + .5, z0 - .35, z0, drop='-x')
    if V3:
        sill_hay(xf + .68, y0 - w + .1, y0 + w - .1, z0)
        return
    for i in range(4):
        tuft('sia', (xf + .72, y0 - w + .3 + i * (2 * w - .6) / 3, z0 + .25), (1, 0, 0), 2, .9, .09)


def haystack(x, y, z, r, h):
    lathe('sia', [(r, 0), (r * .95, h * .35), (r * .5, h * .8), (0, h)], 7, (x, y, z), jit=.1)
    if V3:       # stray straws breaking the outline
        for a, f, l in ((-1.9, .7, .85), (-1.1, .4, .8), (-.35, .8, .95), (.5, .45, .8), (1.3, .75, .9), (2.1, .5, .75)):
            rr, zz = r * (1 - f * .62), h * f + .02
            d = Vector((math.cos(a), math.sin(a), 0))
            q = Vector((-d.y, d.x, 0)) * .06
            b = Vector((x, y, z + zz)) + d * (rr - .12)
            tip = b + d * l * .6 + Vector((0, 0, l * .75)) + q * 3
            face('sia', (b - q, b + q, tip), (d.x, d.y, .8))
            face('sia', (b - q, b + q, tip), (-d.x, -d.y, -.8))


def barn_v1():
    global T, R
    T, R = Thing('stodola'), random.Random(11)
    plinth(.55, .22, 3, gate=3.7)
    # dark back walls; the boards stand before them
    for s in (-1, 1):
        face('desc', [(-HW, s * HD, .5), (HW, s * HD, .5), (HW, s * HD, H + .3), (-HW, s * HD, H + .3)], (0, s, 0))
        zt = H + HD * TAN
        face('desc', [(s * HW, -HD, .5), (s * HW, HD, .5), (s * HW, HD, H), (s * HW, 0, zt), (s * HW, -HD, H)], (s, 0, 0))
    G = 3.5
    boards('x', -1, HD, -HW + .3, -G - .4, .5, lambda x: H + .2)
    boards('x', -1, HD, G + .4, HW - .3, .5, lambda x: H + .2)
    boards('x', 1, HD, -HW + .3, HW - .3, .5, lambda x: H + .2, step=1.7)
    gt = lambda y: H + (HD - abs(y)) * TAN - .1
    boards('y', -1, HW, -HD + .3, HD - .3, .5, lambda y: H + .05, step=1.55)
    boards('y', 1, HW, -HD + .3, HD - .3, .5, lambda y: H + .05, step=1.55)
    for s in (-1, 1):       # gable boards overlap the wall's, over a rail
        boards('y', s, HW + .12, -HD + .5, HD - .5, H, gt, step=1.7, holes=((-1.4, 1.4, H, 12.2),) if s > 0 else ())
        bb('bel', s * HW - .02 if s > 0 else -HW - .5, HW + .5 if s > 0 else -HW + .02, -HD - .1, HD + .1, H - .3, H + .25,
           drop='-x' if s > 0 else '+x', j=.04)
        bb('bel', -HW - .1, HW + .1, s * HD - (.02 if s > 0 else .42), s * HD + (.42 if s > 0 else .02), 3.9, 4.3,
           drop='-x+x' + ('-y' if s > 0 else '+y')) if s > 0 else None
    # posts
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('bel', (sx * HW, sy * HD, H / 2 + .2), (.85, .85, H - .3), drop='-z+z', j=.06)
    for s in (-1, 1):
        for a, b in ((-HW + .4, -G - .5), (G + .5, HW - .4)):
            if s < 0:
                beam('bel', (a, -HD - .24, 4.2), (b, -HD - .24, 4.05), .4, .24, up=(0, -1, 0))
        box('bel', (s * (G + .3), -HD - .16, 4.4), (.62, .7, 8.6), drop='+y-z', j=.04)
        # braces from the gate posts out to the wall, one each way
        beam('bel', (s * (G + .5), -HD - .25, 5.0), (s * (HW - 1.0), -HD - .25, 7.6), .36, .22, up=(0, -1, 0))
    beam('bel', (-G - .9, -HD - .24, 8.05), (G + .9, -HD - .24, 8.0), .7, .7, ends=True)
    # filler under the eyebrow
    face('desc', [(-G - 1, -HD - .1, 8), (G + 1, -HD - .1, 8), (2.4, -HD - .1, 9.7), (-2.4, -HD - .1, 9.7)], (0, -1, 0))
    gates(-HD - .02, G, 7.65)
    # stone ramp to the doors
    bm = bmesh.new()
    P = [bm.verts.new(p) for p in ((-3.6, -6.2, .1), (3.6, -6.2, .1), (4.0, -8.3, -.45), (-4.0, -8.3, -.5),
                                   (-4.1, -8.5, -1.6), (4.1, -8.5, -1.6), (3.7, -6.2, -1.6), (-3.7, -6.2, -1.6))]
    for f in ((0, 3, 2, 1), (3, 4, 5, 2), (1, 2, 5, 6), (0, 7, 4, 3)):
        bm.faces.new([P[i] for i in f])
    put('kam', bm)
    for x, y in ((-2.4, -7.6), (.3, -7.9), (2.5, -7.4), (-.9, -7.0), (1.5, -6.8)):
        z = .1 - (-6.2 - y) * .27
        box('kamc', (x, y, z), (1.3, .75, .16), rot=(.26, 0, R.uniform(-.2, .2)), drop='-z', j=.06)
    # roof
    xs = (-1, -.68, -.45, -.28, -.12, .12, .28, .45, .68, 1)
    L = HW + VERGE

    def bump(X, t):
        c = max(0.0, 1 - abs(X) / 4.9)
        return 1.75 * (c * c * (3 - 2 * c)) * max(0, 1 - t / .62) ** 1.1
    slope(-1, xs, lambda t: L, bump)
    *_, dt, zR = slope(1, (-1, -.5, 0, .5, 1), lambda t: L)
    ridge(-L - .15, L + .15, zR + dt - .25, .35, bands=5)
    # bargeboards
    for s in (-1, 1):
        for q in (-1, 1):
            yy, zz = HD + .9, H - .9 * TAN
            beam('bel', (s * (HW + .8), q * yy, zz - .15), (s * (HW + .8), 0, zR - .2), .5, .2, up=(s, 0, 0))
    haydoor(HW + .1, 0, 8.55, 1.25, 3.5)
    ladder((HW + 3.3, -1.0, -.6), (HW + .85, -.75, 9.4), (0, 1, 0), n=8)
    # hay: in the cracks, under the gate, a heap at the gable
    if V3:
        seam_hay('x', 6.4, 3.4, s=-1)
        seam_hay('y', -3.9, 5.6, 1.2)
        seam_hay('y', 3.4, 3.4)
        haystack(HW + 1.5, 3.4, -.7, 2.28, 1.72)
    else:
        for x, z in ((-7.2, 5.6), (-5.3, 2.7), (6.4, 3.3), (7.9, 6.2)):
            tuft('sia', (x, -HD - .28, z), (0, -1, 0), 2, .9)
        for x in (-2.2, .4, 2.0):
            tuft('sia', (x, -HD - .3, .5), (0, -1, 0), 2, .5, .08)
        haystack(HW + 1.5, 3.4, -.7, 1.9, 2.3)
        for y, z in ((-3.9, 5.0), (3.6, 6.8), (1.8, 11.2)):
            tuft('sia', (HW + .45, y, z), (1, 0, 0), 2, .9)
    lantern(-G - .35, -HD - .95, 5.6)
    return T


def barn_v2():
    global T, R
    T, R = Thing('stodola', alias={'desc': 'bel'}), random.Random(23)
    SZ = 4.4            # stone up to here
    PY, PW = HD + 1.35, 4.3      # porch front and half width
    PH = 8.6            # porch eaves
    plinth(SZ, .03, 7, gate=PW, flat=.55)
    zR = H + HD * TAN
    th = .56            # the hip starts here
    y0, zE = HD + EAVE, H - EAVE * TAN
    zh = zE + (zR - zE) * th
    yh = y0 * (1 - th)
    # plaster above the stone
    for s in (-1, 1):
        face('tyn', [(-HW, s * HD, SZ), (HW, s * HD, SZ), (HW, s * HD, H + .3), (-HW, s * HD, H + .3)], (0, s, 0))
        zc = zh + 1.25
        yc = HD - (zc - H) / TAN
        face('tyn', [(s * HW, -HD, SZ), (s * HW, HD, SZ), (s * HW, HD, H), (s * HW, yc, zc), (s * HW, -yc, zc),
                     (s * HW, -HD, H)], (s, 0, 0))
        # stone sill course, a plate at the eaves
        bb('kamc', -HW - .4, HW + .4, *sorted((s * HD, s * (HD + .42))), SZ - .15, SZ + .22, drop='-z' + ('-y' if s > 0 else '+y'))
        bb('kamc', *sorted((s * HW, s * (HW + .42))), -HD - .4, HD + .4, SZ - .15, SZ + .22, drop='-z' + ('-x' if s > 0 else '+x'))
        o = s * (HD + .1)
        beam('bel', (-HW, o, SZ + .45), (HW, o, SZ + .45), .5, .3, up=(0, s, 0))
        beam('bel', (-HW, o, H - .1), (HW, o, H - .1), .5, .3, up=(0, s, 0))
        x_ = s * (HW + .1)
        beam('bel', (x_, -HD, SZ + .45), (x_, HD, SZ + .45), .5, .3, up=(s, 0, 0))
        beam('bel', (x_, -HD, H), (x_, HD, H), .55, .3, up=(s, 0, 0))
        for q in (-1, 1):
            box('bel', (s * HW, q * HD, (SZ + H) / 2 + .1), (.85, .85, H - SZ), drop='-z+z', j=.05)
            # wall posts and braces, rising outwards from the middle
            for x0, x1 in ((5.0, 8.6),) if q < 0 else ((1.4, 4.9), (4.9, 8.6)):
                yy = q * (HD + .08)
                beam('bel', (s * x0, yy, SZ + .6), (s * x0, yy, H), .42, .26, up=(0, q, 0))
                if x0 > 2:
                    beam('bel', (s * (x0 + .3), yy, SZ + .7), (s * x1, yy, H - .3), .34, .2, up=(0, q, 0))
            beam('bel', (x_, q * 1.75, SZ + .6), (x_, q * 1.75, zc), .42, .26, up=(s, 0, 0))
            beam('bel', (x_, q * 2.0, SZ + .7), (x_, q * 5.6, H - .3), .34, .2, up=(s, 0, 0))
            beam('bel', (x_, q * 4.9, H + .1), (x_, q * 2.0, zh - .4), .3, .2, up=(s, 0, 0))
    # hay door in the right gable, vents in the left one
    haydoor(HW + .1, 0, 8.3, 1.25, 2.9)
    # porch
    face('tyn', [(-PW, -PY, 7.4), (PW, -PY, 7.4), (PW, -PY, PH), (0, -PY, PH + PW * TAN), (-PW, -PY, PH)], (0, -1, 0))
    for s in (-1, 1):
        bb('kam', *sorted((s * (PW - .75), s * (PW + .2))), -PY - .2, -HD, -2.6, 3.4, drop='+y-z')
        for i, zz in enumerate((-.2, 1.0, 2.25)):
            w = .98 if i % 2 else .7
            c = s * (PW + .25 - w / 2)
            box('kamc' if i % 2 else 'kam', (c, -PY - .22, zz + .5), (w, .34, 1.05), drop='+y', j=.04)
        box('bel', (s * (PW - .22), -PY + .02, 6.0), (.72, .72, 5.3), drop='-z+z', j=.04)
        face('tyn', [(s * PW, -PY, 3.4), (s * PW, -HD, 3.4), (s * PW, -HD, PH), (s * PW, -PY, PH)], (s, 0, 0))
        # rafters of the porch gable, one stay each side of the loft window
        beam('bel', (s * (PW + .25), -PY - .12, PH - .35), (0, -PY - .12, PH + PW * TAN - .1), .5, .26, up=(0, -1, 0))
        beam('bel', (s * 1.15, -PY - .1, PH + .2), (s * 1.15, -PY - .1, PH + 3.4), .36, .22, up=(0, -1, 0))
        beam('bel', (s * (PW - .5), -PY - .16, 5.3), (s * 2.0, -PY - .16, 7.3), .4, .3, up=(0, -1, 0))
    beam('bel', (-PW - .15, -PY - .12, PH), (PW + .15, -PY - .12, PH), .6, .46, up=(0, -1, 0), ends=True)
    beam('bel', (-PW, -PY - .08, 7.5), (PW, -PY - .08, 7.5), .45, .3, up=(0, -1, 0))
    # loft window: two slits of warm light
    face('bel', [(-1, -PY - .04, PH + .7), (1, -PY - .04, PH + .7), (1, -PY - .04, PH + 2.4), (-1, -PY - .04, PH + 2.4)], (0, -1, 0))
    for x in (-.62, 0, .62):
        box('okn', (x, -PY - .06, PH + 1.55), (.4, .12, 1.35), drop='+y')
    face('bel', [(-PW, -PY + .34, .05), (PW, -PY + .34, .05), (PW, -PY + .34, 7.6), (-PW, -PY + .34, 7.6)], (0, -1, 0))
    gates(-PY + .3, PW - .55, 7.35, arch=lambda x: 7.4 - .10 * x * x)
    bb('kamc', -PW, PW, -PY - 1.5, -HD, -2.2, .06, drop='-z+y', j=.05)
    # main roof: half-hipped
    L, Lr = HW + VERGE, HW - 2.2
    xl = lambda t: L if t <= th else L + (Lr - L) * (t - th) / (1 - th)
    cs = (0, .3, th, 1)
    lo_, tp_, dt, zr = slope(-1, (-1, -.72, -.43, .43, .72, 1), xl, courses=cs, sag=.25, verge=False, skip=.43)
    slope(1, (-1, -.5, 0, .5, 1), xl, courses=cs, sag=.25, verge=False)
    for x in (-1, 1):
        for sgn in (-1, 1):
            yf = lambda t: sgn * y0 * (1 - t)
            zf = lambda t: zE + (zR - zE) * t
            for i, (ta, tb) in enumerate(((0, .3), (.3, th))):
                b_ = .42 - .08 * i + noise.noise(Vector((x * 7.3, i * 3.1 + sgn, 1.7))) * .22
                X = x * L
                tw = (EAVE + .1) / y0
                foot = [(X, yf(tw), zf(tw)), (X, yf(0) - sgn * .35, zf(0) - .1)] if i == 0 else [(X, yf(ta), zf(ta))]
                face('strc', [*foot, (X, yf(ta), zf(ta) + dt + b_), (X, yf(tb), zf(tb) + dt), (X, yf(tb), zf(tb))], (x, 0, 0))
            X, Xi = x * L, x * (HW - .1)
            t2 = th + .15          # runs on up under the hip's lip
            t0 = .36 / y0
            face('strc', [(X, yf(t0), zf(t0)), (X, yf(t2), zf(t2)), (Xi, yf(t2), zf(t2)), (Xi, yf(t0), zf(t0))], (0, -sgn, -1))
            face('strc', [(X, yf(th), zf(th)), (X, yf(th), zf(th) + dt), (X, yf(t2), zf(t2))], (x, 0, 0))
        # the hip itself: a stepped cap leaning in to the ridge
        hy, X = yh + .15, x * (L + .3)
        z0 = zh + dt - .25
        a, b = (X, -hy, z0 + .55), (X, hy, z0 + .55)
        c = (x * Lr, 0, zR + dt)
        face('str', (a, (X, 0, z0 + .45), b, c), (x, 0, 1))
        face('str', ((X, -hy, z0 + .55), (X, 0, z0 + .45), (X, hy, z0 + .55), (X - x * .3, hy, z0 - .55), (X - x * .3, 0, z0 - .6), (X - x * .3, -hy, z0 - .55)), (x, 0, -.3))
        face('strc', ((X - x * .3, hy, z0 - .55), (X - x * .3, -hy, z0 - .55), (x * (HW - .1), -hy, z0 - .3), (x * (HW - .1), hy, z0 - .3)), (0, 0, -1))
        for sgn in (-1, 1):      # hip rolls
            face('strc', ((X, sgn * hy, z0 + .55), (X - x * .3, sgn * hy, z0 - .55), (X - x * 1.6, sgn * hy, z0 + .3)), (0, sgn, 0))
            rod('strc', (X, sgn * hy, z0 + .5), (x * (Lr - .2), 0, zR + dt + .1), .4, 5, cap1=False)
    ridge(-Lr - .3, Lr + .3, zr + dt - .2, .25, bands=4)
    # porch roof: ridge along Y, running into the main slope
    ph, ov = PW + 1.0, .85
    zb = PH - 1.0 * TAN
    zt = PH + PW * TAN
    ya = -PY - ov
    d2 = .8 / math.cos(math.radians(50))
    def yin(z):          # where the main slope's top is at this height
        return -(y0 * (1 - (z - dt - zE) / (zR - zE))) + 2.0
    for s in (-1, 1):
        for i, (ta, tb) in enumerate(((0, .5), (.5, 1))):
            b_ = .36 - .1 * i
            f = lambda t, up, y: (s * ph * (1 - t), y, zb + (zt - zb) * t + up)
            za = zb + (zt - zb) * ta + d2 + b_
            zz = zb + (zt - zb) * tb + d2
            face('str', (f(ta, d2 + b_, ya), f(tb, d2, ya), f(tb, d2, yin(zz)), f(ta, d2 + b_, (yin(za) if i else -HD + .5))), (s, 0, .8))
            face('strc', (f(ta, 0, ya), f(ta, d2 + b_, ya), f(tb, d2, ya), f(tb, 0, ya)), (0, -1, 0))
            face('strc' if i else 'str', (f(ta, d2 + b_, ya), f(ta, d2 + b_, (yin(za) if i else -HD + .5)), f(ta, d2 * (0 if i == 0 else 1), (yin(za) if i else -HD + .5)), f(ta, d2 * (0 if i == 0 else 1), ya)), (s, 0, -.3))
        face('strc', (f(0, 0, ya), f(1, 0, ya), f(1, 0, -PY + .1), f(0, 0, -PY + .1)), (-s, 0, -1))
        face('strc', (f(0, 0, -PY + .1), f(.25, 0, -PY + .1), f(.25, 0, -HD), f(0, 0, -HD)), (-s, 0, -1))
    rod('strc', (0, ya - .15, zt + d2 + .05), (0, yin(zt + d2 + .1) - 1.1, zt + d2 + .05), .55, 6, cap1=False)
    # ladder against the right front wall, hay
    ladder((6.6, -HD - 3.0, -.6), (6.9, -HD - 1.75, 6.4), (1, 0, 0), n=5, w=1.4)
    haystack(-6.9, -HD - 1.5, -.7, 1.7, 2.1)
    for x in (-2, .5, 1.9):
        tuft('sia', (x, -PY + .02, .5), (0, -1, 0), 2, .5, .08)
    lantern(-PW + .1, -PY - 1.0, 5.4)
    return T


# ------------------------------------------------------------------------------------------------ water wheel
WR, WZ, WW = 6.5, 5.5, 2.9        # city.forgeWheel: r, y; the paddles' width


def water_v3(yb, yf, zt):
    """Trough water, the sheet over the falling side narrowing downwards, three uneven tongues to about 208 degrees."""
    def at(deg, r=WR + .42):
        t = math.radians(deg)
        return math.cos(t) * r, WZ + math.sin(t) * r
    #        y, z, left edge, right edge
    rows = [(yb - .2, zt + .5, -1.2, 1.2), (yf + .4, zt + .45, -1.2, 1.2), (yf - .5, zt + .2, -1.2, 1.2)]
    for deg, l, r in ((98, -1.2, 1.18), (116, -1.12, 1.14), (134, -1.08, 1.0), (152, -.92, .98), (167, -.9, .84)):
        rows.append((*at(deg), l, r))
    V = lambda y, z, x: Vector((x, y, z))
    for i, ((a, za, l0, r0), (b, zb, l1, r1)) in enumerate(zip(rows, rows[1:])):
        out = (0, (a + b) / 2, (za + zb) / 2 - WZ)
        face('wod', (V(a, za, l0), V(a, za, r0), V(b, zb, r1), V(b, zb, l1)), out if i > 1 else (0, 0, 1))
        if i:
            c = Vector((0, 0, WZ))
            for s, p, q in ((-1, V(a, za, l0), V(b, zb, l1)), (1, V(a, za, r0), V(b, zb, r1))):
                f = lambda v: v + (Vector((0, c.y - v.y, c.z - v.z)).normalized() * .3)
                face('wod', (p, q, f(q), f(p)) if i < len(rows) - 2 else (p, q, f(p)), (s, 0, 0))
    for tr, (dt, tx) in (([(167, -.9, -.25), (182, -.8, -.44)], (199, -.64)),
                         ([(167, -.25, .3), (178, -.22, .36), (193, -.14, .2)], (209, .05)),
                         ([(167, .3, .84), (178, .36, .76)], (191, .6))):
        for (da, a0, a1), (db, b0, b1) in zip(tr, tr[1:]):
            face('wod', (V(*at(da), a0), V(*at(da), a1), V(*at(db), b1), V(*at(db), b0)), V(*at((da + db) / 2), 0) - Vector((0, 0, WZ)))
        d, x0, x1 = tr[-1]
        face('wod', (V(*at(d), x0), V(*at(d), x1), V(*at(dt), tx)), V(*at(d), 0) - Vector((0, 0, WZ)))


def wheel():
    """Rotor: gos_kolo_* about (0, 0, 5.5), axis Blender X. Stand: gos_podpora_*, the wall on the +X side."""
    global T, R
    c = Vector((0, 0, WZ))
    T, R = Thing('podpora', {'kolo': c}, {'kamc': 'kam'}), random.Random(5)
    SUB[0] = 'kolo'
    n = 16
    M = Matrix.Translation(c) @ Matrix.Rotation(pi / 2, 4, 'Y')       # lathe Z -> Blender X

    def ringx(k, prof, segs=n, a0=0.0):
        bm0 = T.bms.setdefault((SUB[0], T.alias.get(k, k)), bmesh.new())
        n0 = len(bm0.verts)
        lathe(k, prof, segs, a0=a0)
        bm0.verts.ensure_lookup_table()
        bmesh.ops.transform(bm0, matrix=M, verts=bm0.verts[n0:])
    rin = WR - 1.3
    for s in (-1, 1):
        a, b = s * WW / 2, s * (WW / 2 - .28)
        # wooden shroud: outer cheek, inner cheek, inner edge
        p = [(WR, b), (rin, b), (rin, a), (WR - .3, a)]
        ringx('mok', p[::-1] if s > 0 else p)
        # iron tyre: over the rim and a lip down the cheek
        q = [(WR, b - s * .03), (WR, a + s * .05), (WR - .34, a + s * .05)]
        ringx('zel', q if s > 0 else q[::-1])
        for k in range(8):
            t = 2 * pi * k / 8 + pi / 16
            d = Vector((0, math.cos(t), math.sin(t)))
            x = Vector((s * (WW / 2 - .16), 0, 0))
            beam('bel', c + x + d * .7, c + x + d * (rin + .12), .5, .3, up=(1, 0, 0))
            if k % 2 == 0:       # iron strap where the spoke meets the rim
                y = Vector((s * (WW / 2 + .03), 0, 0))
                beam('zel', c + y + d * (rin - .75), c + y + d * (WR - .3), .45 if V3 else .3, .1, up=(1, 0, 0))
    ringx('bel', [(rin + .06, -WW / 2 + .25), (rin + .06, WW / 2 - .25), (rin, WW / 2 - .25), (rin, -WW / 2 + .25)])          # sole behind the buckets
    for k in range(n):
        t = 2 * pi * (k + .5) / n
        d = Vector((0, math.cos(t), math.sin(t)))
        e = Vector((0, -math.sin(t), math.cos(t)))
        # the wheel's top goes to -Y: the buckets open against the turn, towards +Y at the top
        a, b = c + d * rin + e * .55, c + d * (WR - .02) - e * .5
        beam('mok' if k % 4 else 'bel', a, b, WW - .5, .16, up=d.cross(Vector((1, 0, 0))))
        x = Vector((WW / 2 - .25, 0, 0))
        nn = (b - a).cross(x).normalized() * .08
        face('mok', (b - x + nn, b + x + nn, b + x - nn, b - x - nn), d)
    ringx('bel', [(0, -WW / 2 - .75), (.7, -WW / 2 - .75), (.7, WW / 2 + 2.4), (0, WW / 2 + 2.4)], 8)       # axle
    for s in (-1, 1):
        ringx('zel', [(1.02, s * (WW / 2 - .02) - .16), (1.02, s * (WW / 2 - .02) + .16), (.7, s * (WW / 2 - .02) + .16)]
              if s > 0 else [(.7, -WW / 2 - .14), (1.02, -WW / 2 - .14), (1.02, -WW / 2 + .18)], 8)
    SUB[0] = ''
    # ---- the wall pier (+X, against the quay wall) with the bearing on it
    x0, x1 = 2.35, 4.4
    bb('kam', x0, x1, -1.6, 1.6, -4.0, 4.0, drop='-z')
    bb('kamc', x0 - .2, x1, -1.85, 1.85, -4.0, .55, drop='-z', j=.05)
    for y, z, h, k in ((-1.0, 1.0, .9, 'kamc'), (.7, 1.9, 1.0, 'kamc'), (-.6, 2.9, .9, 'kamc')):
        box(k, (x0 - .04, y, z + h / 2), (.26, 1.3, h), drop='+x', j=.05)
        box(k, (x0 + 1.0, -1.64, z + h / 2), (1.1, .26, h), drop='+y', j=.05)
    bb('kamc', x0 - .15, x1, -1.75, 1.75, 4.0, 4.4, j=.04, drop='-z')
    box('bel', (x0 + .95, 0, 4.72), (1.5, 2.6, .65), drop='-z')
    lathe('zel', [(1.05, -.45), (1.05, .45), (.7, .45)], 8, (x0 + .95, 0, WZ), (0, pi / 2, 0))
    # ---- the outer trestle in the water (-X): two raked legs, a sill, a saddle; an A, not a post with an arm
    xo = -WW / 2 - 1.0
    for s in (-1, 1):
        beam('bel', (xo, s * 4.0, -4.0), (xo, s * .75, WZ - .35), .62, .62, up=(1, 0, 0))
    beam('bel', (xo, -3.05, .9), (xo, 3.05, .8), .5, .4, up=(1, 0, 0), ends=True)
    box('bel', (xo, 0, WZ - .95), (.9, 2.3, .7))
    lathe('zel', [(.7, -.3), (1.0, -.3), (1.0, .3), (0, .3)][::1], 8, (xo, 0, WZ), (0, -pi / 2, 0))
    # ---- the trough across the wheel's top: a landing box by the wall takes the mill race, the channel turns to -Y
    zt = WZ + WR + .55
    yb, yf = 5.2, -.5
    hw = 1.45
    bb('mok', -hw, hw, yf, yb, zt - .3, zt, drop='')
    for s in (-1, 1):
        a = yf if s < 0 else yf
        bb('mok', *sorted((s * hw, s * (hw + .28))), yf - .1, yb + .1, zt - .3, zt + (1.15 if s < 0 else .85), drop='')
        for y in (.9, 3.9):
            box('bel', (s * (hw + .4), y, zt + .4), (.26, .4, 1.9), drop='-x' if s > 0 else '+x')
    bb('mok', -hw, hw, yb - .2, yb + .1, zt, zt + 1.15, drop='-z-x+x')
    for y in (.9, 3.9):
        beam('bel', (-hw - .6, y, zt - .4), (3.95, y, zt - .4), .42, .3, ends=True)
    # posts: from the pier on the wall side, raked struts from the trestle outside
    for y in (.9, 3.9):
        beam('bel', (3.45, y * .36, 4.4), (3.45, y, zt - .3), .5, .5, up=(1, 0, 0), ends=True)
        beam('bel', (xo, y * .5 - .5, WZ + (.2 if y < 2 else -.3)), (xo + .28, y, zt - .3), .5, .46, up=(1, 0, 0))
    beam('bel', (3.45, .6, 8.2), (3.45, 3.7, 11.0), .34, .3, up=(1, 0, 0))
    # water: in the trough, over the lip and down the wheel's falling side
    if V3:
        water_v3(yb, yf, zt)
        return T
    wx = 1.2
    prof = [(yb - .2, zt + .5), (yf + .4, zt + .45), (yf - .5, zt + .2)]
    for t in (98, 116, 136, 156, 172):
        t = math.radians(t)
        prof.append((math.cos(t) * (WR + .42), WZ + math.sin(t) * (WR + .42)))
    for (a, za), (b, zb_) in zip(prof, prof[1:]):
        face('wod', [(-wx, a, za), (wx, a, za), (wx, b, zb_), (-wx, b, zb_)], (0, -.6, 1))
    for s in (-1, 1):
        for (a, za), (b, zb_) in zip(prof[1:], prof[2:]):
            face('wod', [(s * wx, a, za), (s * wx, b, zb_), (s * wx, b + .25, zb_ - .2), (s * wx, a + .2, za - .3)], (s, 0, 0))
    return T


# ------------------------------------------------------------------------------------------------ cauldron
LADLE = -48            # v3: where the handle lies on the rim, degrees
LIQ, LR = 6.25, 2.45        # World/Cauldron: the liquid's height and radius


def handle(k, x, z, r, tr, segs=7):
    """Ring standing on the pot's side, in the plane across the radius."""
    s = 1 if x > 0 else -1
    bm = bmesh.new()
    rows = []
    for i in range(segs):
        a = 2 * pi * i / segs
        rows.append([bm.verts.new((x + tr * math.cos(b) * .9, (r + tr * math.sin(b)) * math.cos(a), z + (r + tr * math.sin(b)) * math.sin(a)))
                     for b in (pi / 2, pi / 2 + 2 * pi / 3, pi / 2 + 4 * pi / 3)])
    for i in range(segs):
        p, q = rows[i], rows[(i + 1) % segs]
        for j in range(3):
            bm.faces.new((p[j], q[j], q[(j + 1) % 3], p[(j + 1) % 3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    put(k, bm)


def paw(a, r0, z0, r1, foot=0.0, k='zlw'):
    """Lion's leg: a bent haunch coming out of the pot's belly, a shin, a broad paw with three toes and claws."""
    d = Vector((math.cos(a), math.sin(a), 0))
    q = Vector((-d.y, d.x, 0))
    up = Vector((0, 0, 1))
    # section centres (along d, z), half width, half depth
    S = [(r0 - .45, z0 + .35, .7, .4), (r0 + .5, z0 - .35, .66, .55), (r1 + .1, foot + (z0 - foot) * .4, .36, .36),
         (r1 + .12, foot + .5, .42, .42)]
    bm = bmesh.new()
    rows = []
    for x, z, w, dp in S:
        c = d * x + up * z
        rows.append([bm.verts.new(c + d * dx * dp + q * dy * w) for dx, dy in ((1, .55), (1, -.55), (-.2, -1), (-1, 0), (-.2, 1))])
    for A, B in zip(rows, rows[1:]):
        for i in range(5):
            bm.faces.new((A[i], A[(i + 1) % 5], B[(i + 1) % 5], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    put(k, bm)
    # the paw: a broad brass foot, three knuckled toes
    M = Matrix.Rotation(a, 4, 'Z')
    box_ = lambda m_, c, sz, tp: (lambda bm: (bmesh.ops.create_cube(bm, size=1),
        [setattr(v, 'co', Vector((v.co.x * sz[0] * (tp if v.co.z > 0 else 1) - (.12 * sz[0] if v.co.z > 0 else 0), v.co.y * sz[1] * (tp if v.co.z > 0 else 1), v.co.z * sz[2])))
         for v in bm.verts],
        bm.normal_update(),
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -.9 or (tp < .8 and f.normal.x < -.5)], context='FACES_ONLY'),
        put(m_, bm, M @ Matrix.Translation(c))))(bmesh.new())
    box_('bra', (r1 + .3, 0, foot + .27), (1.15, 1.3, .54), .8)
    for t in (-1, 0, 1):
        box_('bra', (r1 + .98 - abs(t) * .12, t * .45, foot + .2), (.62, .42, .4), .6)


def vial(k, x, y, z, r, h, cork=True):
    lathe(k, [(r, 0), (r * 1.1, h * .5), (r * .35, h * .72), (r * .4, h)], 4, (x, y, z), a0=R.random())
    if cork and V3:
        lathe('dre', [(r * .42, h), (0, h + .16)], 4, (x, y, z))
    elif cork:
        box('dre', (x, y, z + h + .05), (r * .55, r * .55, .14), drop='-z')


def bundle(p, out, L=1.2, w=.42):
    """Bunch of drying herbs tied at the top, flat against what it hangs on."""
    o = Vector(out).normalized()
    s = o.cross(Vector((0, 0, 1)))
    p = Vector(p)
    for i, (dx, l) in enumerate(((-.6, .85), (0, 1), (.6, .9))):
        a = p + s * dx * w * .3
        b = p + s * dx * w + Vector((0, 0, -L * l)) + o * .06 * i
        m = a.lerp(b, .6)
        face('zio', (a + o * .1, m - s * w * .55 + o * .12, b, m + s * w * .55 + o * .22), o)
    box('dre', p + o * .1 + Vector((0, 0, -.1)), (.24, .24, .16), rot=(0, 0, math.atan2(o.y, o.x)))


def fire(r_in, z, n_log, zlog):
    for i in range(n_log):       # logs laid like spokes, ends out between the stones
        a = 2 * pi * i / n_log + .35 + R.uniform(-.12, .12)
        d = Vector((math.cos(a), math.sin(a), 0))
        rod('dre', d * .35 + Vector((0, 0, zlog + .02)), d * (r_in + R.uniform(.1, .6)) + Vector((0, 0, zlog)), .3, 5, r2=.36, cap0=False)
    lathe('zar', [(1.9, z), (1.3, z + .5), (0, z + .75)], 6, jit=.18)
    for i in range(3):
        a = 2 * pi * i / 3 + .9
        box('zar', (math.cos(a) * 2.0, math.sin(a) * 2.0, z + .25), (.5, .4, .35), rot=(R.random(), 0, a), drop='-z')


def liquid():
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((LR * math.cos(2 * pi * i / 14), LR * math.sin(2 * pi * i / 14), 0)) for i in range(14)])
    bm.normal_update()
    put('cie', bm, Matrix.Translation((0, 0, LIQ)))


def cauldron_v1():
    global T, R
    T, R = Thing('kociol', {('', 'cie'): (0, 0, LIQ)}, {'kamc': 'kam'}), random.Random(31)
    n = 12
    lathe('zlw', [(0, 1.5), (1.35, 1.75), (2.3, 2.55), (2.72, 3.6), (2.6, 4.7), (2.38, 5.5), (2.5, 5.85), (2.95, 6.0),
                  (2.98, 6.4), (2.5, 6.5), (2.44, 6.15)], n)
    lathe('bra', [(2.5, 4.5), (2.72, 4.5), (2.74, 4.58), (2.66, 4.82), (2.5, 4.84)], n)
    for i in range(3):
        paw(-pi / 2 + pi / 3 + i * 2 * pi / 3, 2.15, 2.9, 2.75, .0)
    for s in (-1, 1):
        box('zlw', (s * 2.68, 0, 5.0), (.5, .6, .5), drop='-z')
        handle('bra', s * 2.98, 4.55, .55, .13)
    # hearth
    for i in range(9):          # three stones in each gap between the paws
        a = -pi / 2 + (i // 3) * 2 * pi / 3 + (i % 3 - 1) * .57 + R.uniform(-.05, .05)
        s = R.uniform(.95, 1.25)
        rock('kamc' if i % 3 == 0 else 'kam', (math.cos(a) * 4.0, math.sin(a) * 4.0, .3), (1.35 * s, 1.0 * s, 1.15 * s), rot=(0, 0, a + pi / 2))
    fire(3.35, .02, 3, .35)
    liquid()
    # ladle resting in the brew against the rim
    rod('bra', (.6, .5, 6.1), (2.35, 1.95, 8.3), .1, 4, r2=.13)
    lathe('bra', [(.46, .05), (.54, .34), (0, .28)], 6, (.45, .35, 6.05))
    # shelf of vials (right side), turned to the brewer
    cx, cy, rz = 5.9, .9, -.32
    F = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(rz, 4, 'Z')
    n0 = {k: len(b.verts) for k, b in T.bms.items()}
    for s in (-1, 1):
        beam('dre', (s * 1.15, -.35, 0), (s * 1.15, -.35, 3.0), .2, .2, ends=True)
        beam('dre', (s * 1.15, .4, 0), (s * 1.15, .4, 4.1), .2, .24, ends=True)
    for z in (1.2, 2.75):
        box('dre', (0, .03, z), (2.6, 1.0, .16), j=.03)
    beam('dre', (-1.3, .42, 3.95), (1.3, .42, 4.0), .3, .14, up=(0, 1, 0), ends=True)
    for i, (x, r, h) in enumerate(((-.85, .24, .75), (-.2, .3, .55), (.5, .2, .9))):
        vial('szk' if i != 1 else 'zio', x, .0, 2.83, r, h)
    lathe('kam', [(.34, 0), (.42, .5), (.3, .5), (.2, .2)], 5, (-.55, 0, 1.28))      # mortar
    vial('szk', .55, .05, 1.28, .33, .8)
    bundle((-.75, .28, 3.9), (0, -1, 0), 1.0, .4)
    bundle((.98, -.46, 2.6), (0, -1, 0), 1.2, .42)
    for k, b in T.bms.items():
        b.verts.ensure_lookup_table()
        bmesh.ops.transform(b, matrix=F, verts=b.verts[n0.get(k, 0):])
    return T


def dais(f):
    """Six uneven slabs in two shades on a dark core, a sooty hearth stone under the embers."""
    lathe('kamc', [(5.0, -.6), (5.0, f - .14), (0, f - .14)], 8)
    cuts = (8, 62, 128, 182, 236, 306, 368)
    P = lambda r, deg, z: Vector((r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)), z))
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        k = ('kam', 'kamc', 'kam', 'kam', 'kamc', 'kam')[i]
        a, b, m = a + .8, b - .8, (a + b) / 2
        z = f + (0, .03, -.02, .02, -.03, .01)[i]
        r = (5.3, 5.15, 5.3, 5.2, 5.35, 5.25)[i]
        o = [(r, a), (r + .05, a + (b - a) * .35), (r - .03, a + (b - a) * .7), (r, b)]
        T_ = [P(q - .07, d, z) for q, d in o]
        B_ = [P(q + .07, d, -.6) for q, d in o]
        face(k, (P(1.2, m, z), *T_), (0, 0, 1))
        for j in range(3):
            face(k, (B_[j], B_[j + 1], T_[j + 1], T_[j]), P(1, o[j][1], 0))
    for k, r, z, n in (('kamc', 3.75, f + .05, 9), ('zlw', 2.75, f + .07, 8)):      # soot: ragged, darker inwards
        face(k, [P(r * R.uniform(.84, 1.12), 360 * i / n + 11, z) for i in range(n)], (0, 0, 1))


def cauldron_v2():
    global T, R
    T, R = Thing('kociol', {('', 'cie'): (0, 0, LIQ)}, {'zio': 'dre'} if V3 else {'kamc': 'kam'}), random.Random(47)
    n = 12
    f = .5                      # dais top
    if V3:
        dais(f)
    else:
        lathe('kam', [(5.35, -.6), (5.2, f - .1), (5.0, f), (0, f)], 12, a0=.13)
    # broad pot: low belly, straight neck, wide lip
    lathe('zlw', [(0, 1.75), (1.6, 1.95), (2.75, 2.75), (3.05, 3.6), (2.8, 4.45), (2.42, 5.0), (2.42, 5.7), (3.05, 6.1),
                  (3.05, 6.42), (2.5, 6.5), (2.44, 6.15)], n)
    lathe('bra', [(2.42, 5.02), (2.56, 5.06), (2.56, 5.66), (2.42, 5.7)], n)
    for i in range(n):          # runes: slanted strokes cut in the band, never crossing
        a = 2 * pi * (i + .5) / n
        rr = 2.56 * math.cos(pi / n)
        M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((rr + .02, 0, 5.36)) @ Matrix.Rotation((-.35, .35, 0)[i % 3], 4, 'X')
        bm = bmesh.new()
        h, w = .2, .055
        bm.faces.new([bm.verts.new(p) for p in ((0, -w, -h), (0, w, -h), (0, w, h), (0, -w, h))])
        put('zar', bm, M)
    for i in range(3):
        paw(-pi / 2 + pi / 3 + i * 2 * pi / 3, 2.45, 3.0, 2.95, f)
    for s in (-1, 1):           # lion masks holding rings
        lathe('bra', [(.62, 0), (.5, .22), (0, .4)], 6, (s * 2.68, 0, 4.0), (0, s * pi / 2, 0))
        handle('bra', s * 3.1, 3.6, .5, .12)
    fire(3.1, f, 5, f + .3)
    # the crescent wall behind (+Y)
    r0, r1 = 4.05, 4.85
    A0, A1, N = math.radians(28), math.radians(152), 7
    for i in range(N):
        a, b = A0 + (A1 - A0) * i / N, A0 + (A1 - A0) * (i + 1) / N
        top = 3.1 + (.25 if i % 2 else 0)
        P = lambda r, t, z: Vector((r * math.cos(t), r * math.sin(t), z))
        m = (a + b) / 2
        ko = 'kamc' if i % 3 == 1 else 'kam'
        for za, zb, g in ((f, 1.9, 0), (1.9, top, .1)):
            ra, rb = r0 - g, r1 + g
            face('kamc' if za > 1 and i % 2 else ko, (P(ra, a, za), P(ra, b, za), P(ra, b, zb), P(ra, a, zb)), -P(1, m, 0))
            face('kam' if ko == 'kamc' else 'kamc', (P(rb, a, za), P(rb, b, za), P(rb, b, zb), P(rb, a, zb)), P(1, m, 0))
        for t, d in ((a, -1), (b, 1)):
            face(ko, (P(r0 - .1, t, 1.9), P(r1 + .1, t, 1.9), P(r1 + .1, t, top), P(r0 - .1, t, top)), (-math.sin(t) * d, math.cos(t) * d, 0))
        for t, d in ((A0, -1), (A1, 1)):
            if (i == 0 and d < 0) or (i == N - 1 and d > 0):
                face('kam', (P(r0, t, f), P(r1, t, f), P(r1, t, 1.9), P(r0, t, 1.9)), (-math.sin(t) * d, math.cos(t) * d, 0))
        face('kam', (P(r0 - .1, a, top), P(r1 + .1, a, top), P(r1 + .1, b, top), P(r0 - .1, b, top)), (0, 0, 1))
    P = lambda deg, z, r=4.6: (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)), z)
    for i, (deg, r, h) in enumerate(((40, .3, .9), (52, .22, 1.2), (128, .34, .75), (140, .22, 1.1), (147, .24, .7))):
        vial('szk' if V3 or i not in (2,) else 'zio', *P(deg, 3.1 if int((deg - 28) / (124 / 7)) % 2 == 0 else 3.35), r, h)
    # herbs on the wall's outer ends and inside face
    for deg in (43, 137):
        o = Vector(P(deg, 0, -1)).normalized()
        bundle(Vector(P(deg, 2.9, 3.72)), o, 1.5, .5)
    # steps to stir from (right front)
    if V3:       # the lower step stands against the dais, the upper one on it, right over the lower one's back edge
        F = Matrix.Rotation(math.radians(-22), 4, 'Z')
        n0 = len(T.bms[('', 'kamc')].verts)
        bb('kamc', 4.95, 6.3, -1.55, 1.55, -.6, 1.0, drop='-z-x')
        bb('kamc', 4.22, 5.3, -1.45, 1.5, .4, 1.8, drop='-z')
        b = T.bms[('', 'kamc')]
        b.verts.ensure_lookup_table()
        bmesh.ops.transform(b, matrix=F, verts=b.verts[n0:])
        liquid()
        # ladle: the bowl in the brew, the handle lying on the rim (rim top z 6.5 at r 2.5)
        q = Vector((math.cos(math.radians(LADLE)), math.sin(math.radians(LADLE)), 0))
        at = lambda r: q * r + Vector((0, 0, 6.63 + (r - 2.5) * .24))
        rod('dre', at(.95), at(4.3), .12, 5, r2=.16, cap0=False)
        lathe('bra', [(.46, .05), (.54, .34), (0, .24)], 6, q * .55 + Vector((0, 0, 6.03)))
        return T
    a = math.radians(-22)
    for r, w, h in ((5.3, 2.6, .95), (4.55, 2.4, 1.75)):
        box('kamc' if h < 1 else 'kam', (r * math.cos(a), r * math.sin(a), (h - .6) / 2), (.95, w, h + .6), rot=(0, 0, a), drop='-z', j=.05)
    liquid()
    rod('dre', (.5, -.45, 6.1), (2.7, -1.35, 8.5), .11, 4, r2=.15)
    lathe('bra', [(.46, .05), (.54, .34), (0, .28)], 6, (.4, -.4, 6.05))
    return T


# ------------------------------------------------------------------------------------------------ output
BARN = barn_v2 if VER == 'v2' else barn_v1
POT = cauldron_v1 if VER == 'v1' else cauldron_v2


def bounds(objs):
    bpy.context.view_layer.update()
    ps = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
    return [round(min(p[i] for p in ps), 2) for i in range(3)], [round(max(p[i] for p in ps), 2) for i in range(3)]


def export(path, roots):
    bpy.ops.object.select_all(action='DESELECT')
    for r in roots:
        r.select_set(True)
        for c in r.children:
            c.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True)


def build():
    things = [(BARN(), VER + '_stodola'), (wheel(), 'v3_kolo' if V3 else 'kolo'), (POT(), VER + '_kociol')]
    roots = []
    for t, nm in things:
        r = t.finish()
        bpy.context.view_layer.update()
        export(os.path.join(HERE, nm + '.glb'), [r])
        rot = [c for c in r.children if 'gos_kolo_' in c.name]
        print('=== %-12s tris %4d  meshes %d  box %s %s' % (nm, sum(t.tris.values()), len(t.tris), *bounds(r.children)))
        if rot:
            print('    rotor box', *bounds(rot), 'tris', sum(v for k, v in t.tris.items() if 'gos_kolo_' in k))
        for k, v in t.tris.items():
            print('    %-44s %d' % (k, v))
        roots.append(r)
    for r, x in zip(roots, (-16, 4, 18)):
        r.location.x = x
    bpy.context.view_layer.update()
    export(os.path.join(HERE, VER + '.glb'), roots)
    return things


exec(open(os.path.join(HERE, 'scena.py')).read()) if 'render' in sys.argv else build()
