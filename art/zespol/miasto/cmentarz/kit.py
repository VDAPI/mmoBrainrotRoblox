"""Geometry helpers for miasto.cmentarz, a copy of miasto.mur kit.py,
so the graveyard shares the wall kit's ashlar, roofs and stone tones. Materials: MATS (key: hex, Roblox material, rough)."""
from mathutils import Vector, Matrix
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- materials (key: colour, Roblox material, rough)
MATS = {
    # stone: the wall kit's three tones (mur-brama v1, STYL.md), a darker damp plinth, mortar, rain streaks
    'fuga': ('3F3D3A', 'Slate', 0.95),
    'k_mid': ('8E8C88', 'Slate', 0.9),
    'k_dark': ('5E5C59', 'Slate', 0.9),
    'k_light': ('A7A49D', 'Slate', 0.9),
    'k_cokol': ('55534F', 'Slate', 0.95),
    'k_wnetrze': ('6A6763', 'Slate', 0.95),
    'zacieki': ('4C4A46', 'Slate', 0.95),
    'sadza': ('2E2D2B', 'Slate', 1.0),
    'otwor': ('1B1A19', 'Slate', 1.0),
    'rock': ('5C6168', 'Basalt', 0.95),
    'rock2': ('4E545B', 'Basalt', 0.95),
    'mech': ('3F6136', 'Grass', 1.0),
    'mech2': ('4F6E3C', 'Grass', 1.0),
    'drewno': ('3B2A1F', 'Wood', 0.85),
    'drewno2': ('4D3A2B', 'Wood', 0.88),
    'deski': ('2E2017', 'WoodPlanks', 0.85),
    'deski2': ('46352A', 'WoodPlanks', 0.9),
    'tynk': ('CFC7B6', 'Plaster', 0.95),
    'tynk_brudny': ('A69E8C', 'Plaster', 0.97),
    'dach': ('343B47', 'Slate', 0.8),
    'listwy': ('252A33', 'Slate', 0.8),
    'dachowka': ('7E3F2E', 'Slate', 0.85),
    'dachowka_l': ('57291E', 'Slate', 0.88),
    'metal': ('1E1E22', 'SmoothPlastic', 0.45),
    'sztandar': ('1E2A44', 'Fabric', 0.95),
    'proporzec': ('7A2A22', 'Fabric', 0.95),
    'zloto': ('C9A050', 'SmoothPlastic', 0.35),
    'ogien': ('FFB35C', 'Neon', 0.5),
}
NEON_STRENGTH = 9.0
_matcache = {}


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def mat(key):
    if key in _matcache:
        return _matcache[key]
    hexc, rbx, rough = MATS[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = srgb(hexc)
    b.inputs['Roughness'].default_value = rough
    if MATS[key][1] == 'Neon':
        b.inputs['Emission Color'].default_value = srgb(hexc)
        b.inputs['Emission Strength'].default_value = 1.0 if key in ('blask', 'blask2') else NEON_STRENGTH      # blask: a lit wall, not a flame
    if key in ('metal', 'zloto'):
        b.inputs['Metallic'].default_value = 0.6
    m.diffuse_color = srgb(hexc)
    _matcache[key] = m
    return m


# ---------------------------------------------------------------- geometry collector
class Geo:
    """Collects polygons per material key under a transform stack; mirrored transforms flip winding."""

    def __init__(self, name):
        self.name = name
        self.d = {}
        self.M = Matrix.Identity(4)
        self.stack = []

    def push(self, m):
        self.stack.append(self.M)
        self.M = self.M @ m

    def pop(self):
        self.M = self.stack.pop()

    def poly(self, key, pts):
        v, f = self.d.setdefault(key, ([], []))
        i = len(v)
        for p in pts:
            v.append(self.M @ Vector((p[0], p[1], p[2])))
        idx = list(range(i, i + len(pts)))
        if self.M.to_3x3().determinant() < 0:
            idx.reverse()
        f.append(idx)

    def tris(self):
        return sum(len(f) - 2 for v, fs in self.d.values() for f in fs)

    def build(self, coll, export_names=True):
        objs = []
        for key, (v, fs) in sorted(self.d.items()):
            if not fs:
                continue
            me = bpy.data.meshes.new(f'{self.name}_{key}')
            me.from_pydata([tuple(p) for p in v], [], fs)
            me.validate()
            me.materials.append(mat(key))
            rbx = MATS[key][1] or 'SmoothPlastic'
            ob = bpy.data.objects.new(f'{self.name}_{key}__{rbx}', me)
            coll.objects.link(ob)
            objs.append(ob)
        return objs


def hexa(g, key, b, t, skip=()):
    """b, t: 4 bottom / top points CCW seen from above. Faces: 'b','t','s0'..'s3' (side i = b[i]->b[i+1])."""
    if 'b' not in skip:
        g.poly(key, [b[0], b[3], b[2], b[1]])
    if 't' not in skip:
        g.poly(key, [t[0], t[1], t[2], t[3]])
    for i in range(4):
        if f's{i}' in skip:
            continue
        j = (i + 1) % 4
        g.poly(key, [b[i], b[j], t[j], t[i]])


def box(g, key, x0, x1, y0, y1, z0, z1, skip=()):
    """Axis box. skip uses '-x','+x','-y','+y','-z','+z'."""
    m = {'-y': 's0', '+x': 's1', '+y': 's2', '-x': 's3', '-z': 'b', '+z': 't'}
    b = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    t = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    hexa(g, key, b, t, [m[s] for s in skip])


def obox(g, key, c, u, hw, hd, z0, z1, skip=(), top_scale=1.0, top_shift=(0, 0)):
    """Oriented box centred at 2D c, u = unit 2D along-width, n = right of u (depth). Half width hw, half depth hd."""
    n = (u[1], -u[0])
    def ring(s, sh=(0, 0)):
        pts = []
        for a, bb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append((c[0] + u[0] * hw * a * s + n[0] * (hd * bb * s + sh[1]) + u[0] * sh[0],
                        c[1] + u[1] * hw * a * s + n[1] * (hd * bb * s + sh[1]) + u[1] * sh[0]))
        return pts
    rb, rt = ring(1), ring(top_scale, top_shift)
    # order must be CCW from above: corners (-u,-n),(+u,-n),(+u,+n),(-u,+n) is CCW when n is right of u -> reverse
    rb, rt = rb[::-1], rt[::-1]
    hexa(g, key, [(p[0], p[1], z0) for p in rb], [(p[0], p[1], z1) for p in rt], skip)


def prism(g, key, prof, z0, z1, caps=(False, True), prof_top=None):
    """Extrudes a CCW polygon (list of 2D) from z0 to z1 (optional different top polygon)."""
    pt = prof_top or prof
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        g.poly(key, [(*prof[i], z0), (*prof[j], z0), (*pt[j], z1), (*pt[i], z1)])
    if caps[0]:
        g.poly(key, [(*p, z0) for p in reversed(prof)])
    if caps[1]:
        g.poly(key, [(*p, z1) for p in pt])


def circle(cx, cy, r, n, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * i / n), cy + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def centroid(prof):
    return (sum(p[0] for p in prof) / len(prof), sum(p[1] for p in prof) / len(prof))


def offset(prof, d):
    """Offsets a convex CCW polygon outward by d (miter)."""
    n = len(prof)
    out = []
    for i in range(n):
        a, b, c = prof[i - 1], prof[i], prof[(i + 1) % n]
        n1 = norm2((b[1] - a[1], -(b[0] - a[0])))
        n2 = norm2((c[1] - b[1], -(c[0] - b[0])))
        k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        out.append((b[0] + d * (n1[0] + n2[0]) / k, b[1] + d * (n1[1] + n2[1]) / k))
    return out


def norm2(v):
    l = math.hypot(*v) or 1
    return (v[0] / l, v[1] / l)


def face_poly(g, key, o, u, pts_sz, off=0.0):
    """Polygon on a vertical face: o = 2D origin, u = unit 2D along the face (viewer's right), normal = right of u.
    pts in (s, z); winding fixed automatically so the face looks along the normal."""
    n = (u[1], -u[0])
    area = sum(pts_sz[i][0] * pts_sz[(i + 1) % len(pts_sz)][1] - pts_sz[(i + 1) % len(pts_sz)][0] * pts_sz[i][1]
               for i in range(len(pts_sz)))
    if area < 0:
        pts_sz = pts_sz[::-1]
    g.poly(key, [(o[0] + u[0] * s + n[0] * off, o[1] + u[1] * s + n[1] * off, z) for s, z in pts_sz])


def rect_on(g, key, o, u, s0, s1, z0, z1, off):
    face_poly(g, key, o, u, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], off)


SHADES = ('k_mid', 'k_dark', 'k_light')


def shade(rng, z=None, z0=0, z1=20, bias=0.0):
    r = rng.random() - bias
    if z is not None:
        t = (z - z0) / max(z1 - z0, 1e-3)
        r -= 0.25 * max(0.0, 0.35 - t)  # darker near the ground (damp)
    return 'k_dark' if r < 0.27 else ('k_light' if r > 0.76 else 'k_mid')


def make_courses(z0, z1, rng, h=(1.7, 2.3)):
    zs = [z0]
    while zs[-1] < z1 - 0.01:
        step = rng.uniform(*h)
        if z1 - (zs[-1] + step) < 1.0:
            step = z1 - zs[-1]
        zs.append(min(zs[-1] + step, z1))
    return zs


def ashlar_face(g, o, u, W, courses, rng, gap=0.11, out=0.11, bmin=1.6, bmax=3.6, skip=None,
                ext0=None, ext1=None, cshade=None, zrange=(0, 20)):
    """Ashlar blocks on face (o, u, width W) for the given course boundaries. ext0/ext1: corner extensions
    (blocks meet adjacent faces without a joint); cshade(course, end) -> key shared with the adjacent face."""
    for ci in range(len(courses) - 1):
        za, zb = courses[ci], courses[ci + 1]
        s = -rng.uniform(0, bmax * 0.6) if ext0 is None else 0.0
        cuts = [0.0]
        s = cuts[0] + (rng.uniform(bmin, bmax) * (0.5 if ci % 2 else 1.0) if ext0 is not None else rng.uniform(0.4, bmax))
        while s < W - bmin * 0.6:
            cuts.append(s)
            s += rng.uniform(bmin, bmax)
        cuts.append(W)
        for k in range(len(cuts) - 1):
            a, b = cuts[k], cuts[k + 1]
            first, last = k == 0, k == len(cuts) - 2
            if skip and skip(a, b, za, zb):
                continue
            off = out + (0.0 if (first and ext0 is not None) or (last and ext1 is not None) else rng.uniform(0, 0.09))
            sa = -ext0 * 1.0 if (first and ext0 is not None) else a + gap / 2
            sb = W + ext1 if (last and ext1 is not None) else b - gap / 2
            if first and ext0 is not None:
                sa = -off * ext0
            if last and ext1 is not None:
                sb = W + off * ext1
            if cshade and first and ext0 is not None:
                key = cshade(ci, 0)
            elif cshade and last and ext1 is not None:
                key = cshade(ci, 1)
            else:
                key = shade(rng, za, *zrange)
            rect_on(g, key, o, u, sa, sb, za + gap / 2, zb - gap / 2, off)


def ashlar_profile(g, prof, courses, rng, closed=True, skip_edge=None, **kw):
    """Ashlar around a CCW profile; corner blocks wrap with one shared shade per course and vertex."""
    n = len(prof)
    vsh = [[shade(rng, courses[c], courses[0], courses[-1]) for c in range(len(courses))] for _ in range(n)]
    edges = range(n) if closed else range(n - 1)
    for i in edges:
        j = (i + 1) % n
        a, b = prof[i], prof[j]
        W = math.dist(a, b)
        u = norm2((b[0] - a[0], b[1] - a[1]))

        def turn(v_prev, v, v_next):
            d1 = norm2((v[0] - v_prev[0], v[1] - v_prev[1]))
            d2 = norm2((v_next[0] - v[0], v_next[1] - v[1]))
            ang = math.acos(max(-1, min(1, d1[0] * d2[0] + d1[1] * d2[1])))
            return math.tan(ang / 2)
        e0 = turn(prof[i - 1], a, b) if (closed or i > 0) else None
        e1 = turn(a, b, prof[(j + 1) % n]) if (closed or j < n - 1) else None
        sk = (lambda s0, s1, za, zb, i=i: skip_edge(i, s0, s1, za, zb)) if skip_edge else None
        ashlar_face(g, a, u, W, courses, rng, skip=sk, ext0=e0, ext1=e1,
                    cshade=lambda c, end, i=i, j=j: vsh[i if end == 0 else j][c], **kw)


def rock(g, rng, c, sx, sy, z0, z1, key=None, rot=0.0):
    """Jittered rock chunk (8 verts) centred at 2D c."""
    key = key or ('rock' if rng.random() < 0.6 else 'rock2')
    ca, sa = math.cos(rot), math.sin(rot)
    def P(a, b, z, s):
        x = a * sx * s + rng.uniform(-0.25, 0.25) * sx * 0.3
        y = b * sy * s + rng.uniform(-0.25, 0.25) * sy * 0.3
        return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca, z + rng.uniform(-0.2, 0.2))
    b = [P(-1, -1, z0, 1), P(1, -1, z0, 1), P(1, 1, z0, 1), P(-1, 1, z0, 1)]
    t = [P(-1, -1, z1, 0.8), P(1, -1, z1, 0.75), P(1, 1, z1, 0.85), P(-1, 1, z1, 0.7)]
    hexa(g, key, b, t, skip=('b',))


def cone(g, key, c, r, z0, z1, n=8, r_top=0.0, a0=0.0, cap_bottom=False):
    ring = circle(c[0], c[1], r, n, a0)
    if r_top > 0:
        prism(g, key, ring, z0, z1, caps=(cap_bottom, True), prof_top=circle(c[0], c[1], r_top, n, a0))
        return
    for i in range(n):
        j = (i + 1) % n
        g.poly(key, [(*ring[i], z0), (*ring[j], z0), (c[0], c[1], z1)])
    if cap_bottom:
        g.poly(key, [(*p, z0) for p in reversed(ring)])


def octa(g, key, c, z, r, h):
    pts = [(c[0] + r, c[1]), (c[0], c[1] + r), (c[0] - r, c[1]), (c[0], c[1] - r)]
    for i in range(4):
        j = (i + 1) % 4
        g.poly(key, [(*pts[i], z), (*pts[j], z), (c[0], c[1], z + h)])
        g.poly(key, [(*pts[j], z), (*pts[i], z), (c[0], c[1], z - h)])


def roof(g, ring, z_eave, apex_z, bands=6, kick=0.8, kick_h=0.13, lip=0.14, soffit=None, ridge=None,
         key='dach', lkey='listwy', hips=False):
    """Kicked slate roof over a CCW ring: one flatter eave band, then shingle courses with dark lips, fan to apex
    (or to a ridge polyline of the same vertex count: ridge = list of 2D points). soffit = inner ring at eave."""
    c = centroid(ring)
    H = apex_z - z_eave
    top = ridge or [c] * len(ring)

    def lerp_ring(t, s):
        return [(top[i][0] + (p[0] - top[i][0]) * s, top[i][1] + (p[1] - top[i][1]) * s) for i, p in enumerate(ring)]
    rings = [(ring, z_eave)]
    r1 = lerp_ring(0, kick)
    z1 = z_eave + H * kick_h
    rings.append((r1, z1))
    for k in range(1, bands):
        t = k / bands
        rings.append((lerp_ring(t, kick * (1 - t)), z1 + (apex_z - z1) * t))
    n = len(ring)
    for k in range(len(rings) - 1):
        (ra, za), (rb, zb) = rings[k], rings[k + 1]
        if k > 0:  # lip: this band starts slightly outside/below the band under it
            ra2 = [(top[i][0] + (p[0] - top[i][0]) * (1 + lip / max(0.5, math.dist(p, top[i]))), top[i][1] + (p[1] - top[i][1]) * (1 + lip / max(0.5, math.dist(p, top[i])))) for i, p in enumerate(ra)]
            za2 = za - lip * 0.8
            for i in range(n):
                j = (i + 1) % n
                g.poly(lkey, [(*ra2[i], za2), (*ra2[j], za2), (*ra[j], za), (*ra[i], za)])
            ra, za_b = ra2, za2
        else:
            za_b = za
        for i in range(n):
            j = (i + 1) % n
            g.poly(key, [(*ra[i], za_b), (*ra[j], za_b), (*rb[j], zb), (*rb[i], zb)])
    rl, zl = rings[-1]
    for i in range(n):
        j = (i + 1) % n
        if ridge and math.dist(top[i], top[j]) > 1e-6:
            g.poly(key, [(*rl[i], zl), (*rl[j], zl), (*top[j], apex_z), (*top[i], apex_z)])
        elif not ridge:
            g.poly(key, [(*rl[i], zl), (*rl[j], zl), (*c, apex_z)])
        else:
            g.poly(key, [(*rl[i], zl), (*rl[j], zl), (*top[i], apex_z)])
    if soffit:
        for i in range(n):
            j = (i + 1) % n
            g.poly('drewno', [(*ring[j], z_eave), (*ring[i], z_eave), (*soffit[i], z_eave + 0.3), (*soffit[j], z_eave + 0.3)])
    if hips:
        for i in range(n):
            p = ring[i]
            d = norm2((c[0] - p[0], c[1] - p[1]))
            w = (-d[1] * 0.18, d[0] * 0.18)
            q = [Vector((p[0] - w[0], p[1] - w[1], z_eave + 0.08)), Vector((p[0] + w[0], p[1] + w[1], z_eave + 0.08)),
                 Vector((c[0] + w[0] * 0.3, c[1] + w[1] * 0.3, apex_z + 0.1)), Vector((c[0] - w[0] * 0.3, c[1] - w[1] * 0.3, apex_z + 0.1))]
            if (q[1] - q[0]).cross(q[3] - q[0]).z < 0:
                q = q[::-1]
            g.poly(lkey, [tuple(v) for v in q])


def roof_plane(g, lo0, lo1, hi0, hi1, bands=4, lip=0.14, key='dach', lkey='listwy', ends=None):
    """Sloped rectangular roof plane: lo0->lo1 eave edge, hi0/hi1 ridge edge (3D). Viewed from above/outside."""
    lo0, lo1, hi0, hi1 = map(Vector, (lo0, lo1, hi0, hi1))
    for k in range(bands):
        t0, t1 = k / bands, (k + 1) / bands
        a0, a1 = lo0.lerp(hi0, t0), lo1.lerp(hi1, t0)
        b0, b1 = lo0.lerp(hi0, t1), lo1.lerp(hi1, t1)
        if k > 0:
            down = (lo0 - hi0).normalized()
            sn = (lo1 - lo0).cross(hi0 - lo0).normalized()
            if sn.z < 0:
                sn = -sn
            dn = sn * lip + down * lip * 0.3
            q = [a0 + dn, a1 + dn, a1, a0]
            nq = (q[1] - q[0]).cross(q[3] - q[0])
            g.poly(lkey, [tuple(v) for v in (q if nq.dot(down) > 0 else q[::-1])])
            a0, a1 = a0 + dn, a1 + dn
        q = [a0, a1, b1, b0]
        nq = (q[1] - q[0]).cross(q[3] - q[0])
        g.poly(key, [tuple(v) for v in (q if nq.z > 0 else q[::-1])])


def banner(g, o, u, z_top, w=5.0, h=12.0, off=0.6, rng=None, rod=True):
    """5 x 12 navy banner with swallowtail, gold border stripe and gold rhombus crest, on face (o, u)."""
    n = (u[1], -u[0])
    sw = 1.3  # tail depth
    cols = [-w / 2, -w / 6, w / 6, w / 2]
    waves = [0.0, 0.18, -0.05, 0.12]
    zb = z_top - h
    for i in range(3):
        s0, s1 = cols[i], cols[i + 1]
        o0, o1 = off + waves[i], off + waves[i + 1]
        bot0 = zb + (sw if i == 0 else 0) if False else zb
        def z_bottom(s):
            return zb + sw * (1 - abs(s) / (w / 2)) * 0.0 + (sw if abs(s) < 1e-6 else 0)
        # swallowtail: bottom edge goes up to zb+sw at the centre
        zb0 = zb + sw * max(0, 1 - abs(s0) / (w / 2)) if abs(s0) < w / 2 else zb
        zb1 = zb + sw * max(0, 1 - abs(s1) / (w / 2)) if abs(s1) < w / 2 else zb
        zb0 = zb + sw * (1 - abs(s0) / (w / 2)) * 1.0 if i != 0 else zb
        zb1 = zb + sw * (1 - abs(s1) / (w / 2)) * 1.0 if i != 2 else zb
        P = lambda s, z, oo: (o[0] + u[0] * s + n[0] * oo, o[1] + u[1] * s + n[1] * oo, z)
        g.poly('sztandar', [P(s0, zb0, o0), P(s1, zb1, o1), P(s1, z_top, o1), P(s0, z_top, o0)])
        g.poly('sztandar', [P(s0, z_top, o0 - 0.08), P(s1, z_top, o1 - 0.08), P(s1, zb1, o1 - 0.08), P(s0, zb0, o0 - 0.08)])
        # gold top stripe
        g.poly('zloto', [P(s0, z_top - 1.0, o0 + 0.03), P(s1, z_top - 1.0, o1 + 0.03), P(s1, z_top - 0.6, o1 + 0.03), P(s0, z_top - 0.6, o0 + 0.03)])
    # rhombus crest (gold) with navy inner rhombus
    cz = z_top - h * 0.45
    oc = off + 0.32
    P = lambda s, z, oo: (o[0] + u[0] * s + n[0] * oo, o[1] + u[1] * s + n[1] * oo, z)
    g.poly('zloto', [P(0, cz - 2.1, oc), P(1.45, cz, oc), P(0, cz + 2.1, oc), P(-1.45, cz, oc)])
    g.poly('sztandar', [P(0, cz - 1.2, oc + 0.03), P(0.8, cz, oc + 0.03), P(0, cz + 1.2, oc + 0.03), P(-0.8, cz, oc + 0.03)])
    g.poly('zloto', [P(0, cz - 0.55, oc + 0.06), P(0.37, cz, oc + 0.06), P(0, cz + 0.55, oc + 0.06), P(-0.37, cz, oc + 0.06)])
    if rod:
        c = (o[0] + n[0] * off, o[1] + n[1] * off)
        obox(g, 'metal', c, u, w / 2 + 0.5, 0.12, z_top - 0.05, z_top + 0.2)
        for s in (-w / 2 - 0.3, w / 2 + 0.3):
            cc = (o[0] + u[0] * s + n[0] * off / 2, o[1] + u[1] * s + n[1] * off / 2)
            obox(g, 'metal', cc, u, 0.1, off / 2, z_top - 0.05, z_top + 0.15)
        for s in (-w / 2 - 0.5, w / 2 + 0.5):
            cc = (o[0] + u[0] * s + n[0] * off, o[1] + u[1] * s + n[1] * off)
            octa(g, 'zloto', cc, z_top + 0.08, 0.22, 0.3)


def moss_patch(g, rng, o, u, s, z, w, h, off):
    pts = []
    m = 7
    for i in range(m):
        a = 2 * math.pi * i / m
        pts.append((s + math.cos(a) * w * rng.uniform(0.6, 1.0), z + max(-0.05, math.sin(a)) * h * rng.uniform(0.5, 1.0)))
    face_poly(g, 'mech' if rng.random() < 0.6 else 'mech2', o, u, pts, off)


def drip(g, rng, o, u, s, z_top, length, off, w=0.45):
    pts = [(s - w / 2, z_top), (s + w / 2, z_top), (s + w * 0.3, z_top - length * 0.7), (s + w * 0.05, z_top - length),
           (s - w * 0.2, z_top - length * 0.85), (s - w * 0.35, z_top - length * 0.5)]
    face_poly(g, 'zacieki', o, u, pts, off)


def brazier(g, rng, c, z, h=3.2):
    """Stone pillar with an iron fire basket and Neon flames."""
    prism(g, 'k_dark', circle(c[0], c[1], 0.95, 8, 0.39), z - 1, z + 0.6)
    prism(g, 'k_mid', circle(c[0], c[1], 0.7, 8, 0.39), z + 0.6, z + h - 0.6)
    prism(g, 'k_light', circle(c[0], c[1], 0.9, 8, 0.39), z + h - 0.6, z + h - 0.3)
    prism(g, 'metal', circle(c[0], c[1], 0.55, 8, 0.39), z + h - 0.3, z + h + 0.9, caps=(True, False),
          prof_top=circle(c[0], c[1], 1.15, 8, 0.39))
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.39
        p = (c[0] + math.cos(a) * 1.2, c[1] + math.sin(a) * 1.2)
        obox(g, 'metal', p, (-math.sin(a), math.cos(a)), 0.07, 0.07, z + h + 0.8, z + h + 1.25)
    g_c = (c[0], c[1])
    prism(g, 'ogien', circle(c[0], c[1], 1.0, 8, 0.1), z + h + 0.75, z + h + 0.95)
    for k, (dx, dy, hh, r) in enumerate(((0, 0, 2.6, 0.75), (0.45, 0.2, 1.8, 0.5), (-0.4, -0.3, 2.0, 0.5), (0.1, -0.5, 1.5, 0.4))):
        cone(g, 'ogien', (c[0] + dx, c[1] + dy), r, z + h + 0.9, z + h + 0.9 + hh, n=5, a0=k)


def along(prof, dist):
    """Point and unit tangent at distance `dist` along a closed profile."""
    n = len(prof)
    for i in range(n * 2):
        a, b = prof[i % n], prof[(i + 1) % n]
        L = math.dist(a, b)
        if dist <= L:
            t = dist / L
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), norm2((b[0] - a[0], b[1] - a[1]))
        dist -= L
    return prof[0], norm2((prof[1][0] - prof[0][0], prof[1][1] - prof[0][1]))


def finial(g, c, z, h=3.2):
    prism(g, 'metal', circle(c[0], c[1], 0.12, 6), z - 0.5, z + h, caps=(False, True))
    octa(g, 'zloto', c, z + h * 0.55, 0.45, 0.65)
    cone(g, 'zloto', c, 0.2, z + h, z + h + 0.6, n=5)
    # pennant
    g.poly('sztandar', [(c[0], c[1], z + h - 0.1), (c[0] + 2.4, c[1], z + h - 0.55), (c[0], c[1], z + h - 1.1)])
    g.poly('sztandar', [(c[0], c[1], z + h - 1.1), (c[0] + 2.4, c[1], z + h - 0.55), (c[0], c[1], z + h - 0.1)])


def face_of(prof, i, t=0.5):
    """2D origin and u of edge i of a profile at fraction t (origin at that point, so s = 0 there)."""
    a, b = prof[i], prof[(i + 1) % len(prof)]
    u = norm2((b[0] - a[0], b[1] - a[1]))
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), u


# ---------------------------------------------------------------- parts
L, T, H = 16.0, 6.0, 16.0  # straight wall length, thickness, walkway height

