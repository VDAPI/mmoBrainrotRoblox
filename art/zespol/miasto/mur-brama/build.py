"""Vaelthorn city wall kit v1 (miasto.mur-brama): five modular parts + a ramp, built procedurally in bpy.

    python3 build.py export          -> v01_<part>.glb (+ mirrored stepped wall) and triangle counts
    python3 build.py render 1|2|3    -> v01_1.png (gate from the road at dusk), v01_2.png (game camera), v01_3.png

Blender axes (1 unit = 1 stud): wall runs along X, OUTSIDE of the town is +Y (= -Z in Roblox, glTF Y-up export),
ground level of every part is z = 0 (stepped wall: z = 0 at its low end), rock footing goes down to z = -2.
Every mesh is named `<part>_<role>__<RobloxMaterial>` and carries one flat material (colour from docs/wyglad/STYL.md).
Texture comes from geometry: ashlar blocks are single quads floating 0.1-0.2 in front of a dark mortar core, so the
joints read as fugi, in three stone shades; moss, drips, wood, slate shingle courses with lips.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v01'

# ---------------------------------------------------------------- materials (key: colour, Roblox material, rough)
MATS = {
    'fuga': ('3F3D3A', 'Slate', 0.95),
    'k_mid': ('8E8C88', 'Slate', 0.9),
    'k_dark': ('5E5C59', 'Slate', 0.9),
    'k_light': ('A7A49D', 'Slate', 0.9),
    'k_flag': ('7E7B76', 'Cobblestone', 0.9),
    'rock': ('5C6168', 'Basalt', 0.95),
    'rock2': ('4E545B', 'Basalt', 0.95),
    'mech': ('3F6136', 'Grass', 1.0),
    'mech2': ('4F6E3C', 'Grass', 1.0),
    'zacieki': ('4C4A46', 'Slate', 0.95),
    'drewno': ('3B2A1F', 'Wood', 0.85),
    'deski': ('2E2017', 'WoodPlanks', 0.85),
    'dach': ('343B47', 'Slate', 0.8),
    'listwy': ('252A33', 'Slate', 0.8),
    'metal': ('1E1E22', 'SmoothPlastic', 0.45),
    'sztandar': ('1E2A44', 'Fabric', 0.95),
    'zloto': ('C9A050', 'SmoothPlastic', 0.35),
    'ogien': ('FFB35C', 'Neon', 0.5),
    # scene only (never exported)
    'trawa': ('557A45', None, 1.0), 'trawa2': ('4B6E3E', None, 1.0), 'trawa3': ('6A8A52', None, 1.0),
    'ziemia': ('5F5242', None, 1.0), 'bruk': ('7E7B76', None, 0.9), 'snieg': ('DCE5F0', None, 0.7),
    'sosna1': ('24442F', None, 1.0), 'sosna2': ('203C2A', None, 1.0), 'sosna3': ('2B4C35', None, 1.0),
    'gory': ('4E545B', None, 1.0), 'tynk': ('CFC7B6', None, 0.9), 'dach2': ('4B3A35', None, 0.8),
    'tlo': ('D9DDE4', None, 1.0),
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
    if key == 'ogien':
        b.inputs['Emission Color'].default_value = srgb(hexc)
        b.inputs['Emission Strength'].default_value = NEON_STRENGTH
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


def slit(g, o, u, s, z0, h=2.6, off=0.25, glow=False):
    """Arrow slit with light stone frame on face (o, u) at position s."""
    rect_on(g, 'k_light', o, u, s - 0.55, s - 0.18, z0 - 0.3, z0 + h + 0.3, off)
    rect_on(g, 'k_light', o, u, s + 0.18, s + 0.55, z0 - 0.3, z0 + h + 0.3, off)
    rect_on(g, 'k_light', o, u, s - 0.55, s + 0.55, z0 + h, z0 + h + 0.45, off + 0.02)
    rect_on(g, 'ogien' if glow else 'fuga', o, u, s - 0.18, s + 0.18, z0, z0 + h, off - 0.04)
    rect_on(g, 'ogien' if glow else 'fuga', o, u, s - 0.45, s + 0.45, z0 + h * 0.55, z0 + h * 0.55 + 0.3, off - 0.03)


def window(g, o, u, s, z0, w=1.4, h=2.2, off=0.25, glow=True):
    """Small lit window: frame, cross, sill, arched lintel stone."""
    key = 'ogien' if glow else 'fuga'
    rect_on(g, key, o, u, s - w / 2, s + w / 2, z0, z0 + h, off - 0.05)
    rect_on(g, 'drewno', o, u, s - 0.07, s + 0.07, z0, z0 + h, off)
    rect_on(g, 'drewno', o, u, s - w / 2, s + w / 2, z0 + h * 0.58, z0 + h * 0.58 + 0.13, off)
    rect_on(g, 'drewno', o, u, s - w / 2 - 0.15, s - w / 2 + 0.05, z0, z0 + h, off)
    rect_on(g, 'drewno', o, u, s + w / 2 - 0.05, s + w / 2 + 0.15, z0, z0 + h, off)
    rect_on(g, 'k_light', o, u, s - w / 2 - 0.35, s + w / 2 + 0.35, z0 - 0.35, z0, off + 0.1)
    face_poly(g, 'k_light', o, u, [(s - w / 2 - 0.4, z0 + h), (s + w / 2 + 0.4, z0 + h), (s + w / 2 + 0.1, z0 + h + 0.6),
                                    (s, z0 + h + 0.85), (s - w / 2 - 0.1, z0 + h + 0.6)], off + 0.06)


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


def lantern(g, c, u, z, arm=1.4):
    """Wall lantern: bracket from wall point c along normal-of-u, hanging lantern with Neon glass."""
    n = (u[1], -u[0])
    tip = (c[0] + n[0] * arm, c[1] + n[1] * arm)
    mid = (c[0] + n[0] * arm / 2, c[1] + n[1] * arm / 2)
    obox(g, 'metal', mid, n, arm / 2, 0.08, z + 1.6, z + 1.8)
    obox(g, 'metal', (c[0] + n[0] * 0.4, c[1] + n[1] * 0.4), n, 0.4, 0.07, z + 0.9, z + 1.7, top_shift=(0.3, 0))
    obox(g, 'metal', tip, u, 0.06, 0.06, z + 1.1, z + 1.6)
    obox(g, 'metal', tip, u, 0.42, 0.42, z - 0.1, z + 0.05)
    obox(g, 'ogien', tip, u, 0.33, 0.33, z + 0.05, z + 0.85)
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p = (tip[0] + u[0] * 0.36 * a + n[0] * 0.36 * b, tip[1] + u[1] * 0.36 * a + n[1] * 0.36 * b)
        obox(g, 'metal', p, u, 0.05, 0.05, z + 0.05, z + 0.85)
    obox(g, 'metal', tip, u, 0.46, 0.46, z + 0.85, z + 1.15, top_scale=0.2)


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


# ---------------------------------------------------------------- tower (generic for profile)
def tower(g, rng, prof, z_body, style, apex, z_string=None, skip_edge=None, footing=True, roof_bands=6,
          parapet_out=1.0):
    """prof: CCW 2D profile of the body. style: 'merlon' (stone parapet, merlons, roof behind), 'hoard' (timber
    hoarding with a roof over it). Returns the eave ring for extra details."""
    c = centroid(prof)
    if footing:
        fp = offset(prof, 0.9)
        for i in range(len(fp)):
            j = (i + 1) % len(fp)
            a, b = fp[i], fp[j]
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            u = norm2((b[0] - a[0], b[1] - a[1]))
            rock(g, rng, mid, math.dist(a, b) * 0.6 + 0.4, 1.0, -2.0, rng.uniform(0.2, 0.9), rot=math.atan2(u[1], u[0]))
    # battered plinth with per-face shades
    pb = offset(prof, 0.85)
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        key = 'k_dark' if rng.random() < 0.65 else 'k_mid'
        g.poly(key, [(*pb[i], -0.5), (*pb[j], -0.5), (*prof[j], 2.8), (*prof[i], 2.8)])
    ledge = offset(prof, 0.25)
    prism(g, 'k_light', ledge, 2.6, 3.0, caps=(False, False))
    for i in range(n):
        j = (i + 1) % n
        g.poly('k_light', [(*ledge[i], 3.0), (*ledge[j], 3.0), (*prof[j], 3.0), (*prof[i], 3.0)])
        g.poly('k_light', [(*pb[i], 2.6), (*pb[j], 2.6), (*ledge[j], 2.6), (*ledge[i], 2.6)]) if False else None
    # core + ashlar
    prism(g, 'fuga', prof, 2.8, z_body, caps=(False, False))
    courses = make_courses(3.0, z_body, rng)
    ashlar_profile(g, prof, courses, rng, skip_edge=skip_edge, zrange=(3.0, z_body))
    if z_string:
        sc = offset(prof, 0.42)
        prism(g, 'k_light', sc, z_string, z_string + 0.55, caps=(False, False))
        for i in range(n):
            j = (i + 1) % n
            g.poly('k_light', [(*sc[i], z_string + 0.55), (*sc[j], z_string + 0.55), (*prof[j], z_string + 0.55), (*prof[i], z_string + 0.55)])
            g.poly('k_dark', [(*prof[i], z_string), (*prof[j], z_string), (*sc[j], z_string), (*sc[i], z_string)])
    # corbels (machicolations) along the profile
    po = offset(prof, parapet_out)
    per = sum(math.dist(prof[i], prof[(i + 1) % n]) for i in range(n))
    k = max(4, int(per / 2.7))
    for m in range(k):
        p, u = along(prof, per * (m + 0.5) / k)
        cc = (p[0], p[1])
        nn = (u[1], -u[0])
        for st, (zz0, zz1, d) in enumerate(((z_body - 2.4, z_body - 1.1, 0.55), (z_body - 1.1, z_body, parapet_out + 0.05))):
            ccc = (cc[0] + nn[0] * d / 2, cc[1] + nn[1] * d / 2)
            obox(g, 'k_light' if st == 1 else 'k_mid', ccc, u, 0.42, d / 2, zz0, zz1, skip=('s0',) if False else ())
    # gaps between corbels: dark underside
    for i in range(n):
        j = (i + 1) % n
        g.poly('fuga', [(*po[j], z_body), (*po[i], z_body), (*prof[i], z_body), (*prof[j], z_body)])
    zt = z_body
    if style == 'merlon':
        pi_ = offset(prof, parapet_out - 0.9)
        prism(g, 'k_mid', po, zt, zt + 1.8, caps=(False, False))
        for i in range(n):  # inner face (reverse) and top
            j = (i + 1) % n
            g.poly('k_dark', [(*pi_[j], zt), (*pi_[i], zt), (*pi_[i], zt + 1.8), (*pi_[j], zt + 1.8)])
            g.poly('k_light', [(*po[i], zt + 1.8), (*po[j], zt + 1.8), (*pi_[j], zt + 1.8), (*pi_[i], zt + 1.8)])
        # parapet blocks (a course of big stones)
        ashlar_profile(g, po, [zt, zt + 1.8], rng, gap=0.1, out=0.06, bmin=1.4, bmax=2.6)
        perp = sum(math.dist(po[i], po[(i + 1) % n]) for i in range(n))
        km = max(4, int(perp / 3.0))
        for m in range(km):
            p, u = along(po, perp * (m + 0.5) / km)
            nn = (u[1], -u[0])
            cc = (p[0] - nn[0] * 0.45, p[1] - nn[1] * 0.45)
            obox(g, shade(rng), cc, u, 0.85, 0.45, zt + 1.8, zt + 4.0)
            obox(g, 'k_light', cc, u, 0.95, 0.55, zt + 4.0, zt + 4.35)
            rect_on(g, 'fuga', p, u, -0.14, 0.14, zt + 2.2, zt + 3.6, 0.03)
        # roof drum + roof behind merlons
        drum = offset(prof, parapet_out - 1.25)
        prism(g, 'k_dark', drum, zt, zt + 3.2, caps=(False, False))
        eave = offset(prof, parapet_out - 1.0)
        roof(g, eave, zt + 3.2, apex, bands=roof_bands, kick=0.9, soffit=drum, hips=len(prof) <= 4)
        return eave, zt + 3.2
    else:  # timber hoarding
        ho = offset(prof, parapet_out + 0.2)
        # wooden brackets (struts) under the hoarding
        for m in range(k):
            p, u = along(prof, per * (m + 0.5) / k)
            nn = (u[1], -u[0])
            cc = (p[0] + nn[0] * (parapet_out + 0.2) / 2, p[1] + nn[1] * (parapet_out + 0.2) / 2)
            obox(g, 'drewno', cc, u, 0.18, (parapet_out + 0.2) / 2, zt - 0.3, zt)
        for i in range(n):
            j = (i + 1) % n
            g.poly('deski', [(*ho[j], zt), (*ho[i], zt), (*prof[i], zt), (*prof[j], zt)])
        hz = zt + 3.4
        for i in range(n):  # plank wall: two boards per edge in two woods + dark openings
            j = (i + 1) % n
            a, b = ho[i], ho[j]
            u = norm2((b[0] - a[0], b[1] - a[1]))
            W = math.dist(a, b)
            nb = max(2, int(W / 0.9))
            for q in range(nb):
                rect_on(g, 'drewno' if (q + i) % 2 else 'deski', a, u, W * q / nb, W * (q + 1) / nb, zt, hz, 0.0)
            if i % 2 == 0:
                lit = rng.random() < 0.25
                rect_on(g, 'ogien' if lit else 'fuga', a, u, W / 2 - 0.45, W / 2 + 0.45, zt + 1.4, zt + 2.5, 0.04)
            rect_on(g, 'drewno', a, u, -0.1, W + 0.1, zt + 0.05, zt + 0.35, 0.06)
            rect_on(g, 'drewno', a, u, -0.1, W + 0.1, hz - 0.35, hz - 0.05, 0.06)
        eave = offset(prof, parapet_out + 1.3)
        roof(g, eave, hz, apex, bands=roof_bands, kick=0.82, soffit=ho)
        return eave, hz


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


def wall_body(g, rng, x0, x1, zg0, zg1, ztop, parts=('all',), roofed=False, step_edges=(False, False), merlons=2):
    """One wall run from x0 to x1 (ground zg0 -> zg1 linear, walkway at ztop): footing, plinth, core, ashlar
    both faces, string course, corbels, projecting parapet, merlons with caps."""
    hy = T / 2
    zg = lambda x: zg0 + (zg1 - zg0) * (x - x0) / (x1 - x0)
    zlo = min(zg0, zg1)
    # footing rocks along the ground line, both sides
    nseg = max(1, int((x1 - x0) / 4.2))
    for i in range(nseg):
        xa, xb = x0 + (x1 - x0) * i / nseg, x0 + (x1 - x0) * (i + 1) / nseg
        xm = (xa + xb) / 2
        for side in (1, -1):
            rock(g, rng, (xm, side * (hy + 0.6)), (xb - xa) * 0.55, 0.9, zg(xm) - 2.2, zg(xm) + rng.uniform(0.2, 0.8))
    # plinth (sloped base follows ground)
    pz = 2.4
    for side, outw in ((1, 0.9), (-1, 0.5)):
        y_in, y_out = side * hy, side * (hy + outw)
        nn = 3
        for i in range(nn):
            xa, xb = x0 + (x1 - x0) * i / nn, x0 + (x1 - x0) * (i + 1) / nn
            key = 'k_dark' if rng.random() < 0.6 else 'k_mid'
            pts = [(xa, y_out, zg(xa) - 1.2), (xb, y_out, zg(xb) - 1.2), (xb, y_in, zg(xb) + pz), (xa, y_in, zg(xa) + pz)]
            if side > 0:
                pts = pts[::-1]
            g.poly(key, pts)
    # core (mortar colour) down to below ground at the low end
    box(g, 'fuga', x0, x1, -hy, hy, zlo - 1.0, ztop, skip=('-z', '+z', '-x', '+x'))
    for xe, sgn, flag in ((x0, -1, step_edges[0]), (x1, 1, step_edges[1])):
        if flag is None:
            continue
        zb_end = zg(xe) - 1.0
        zt_end = ztop + (flag if isinstance(flag, float) else 0.0)
        # end cap of the core (hidden in towers / next segment, kept closed)
        pts = [(xe, -hy, zb_end), (xe, hy, zb_end), (xe, hy, ztop), (xe, -hy, ztop)]
        g.poly('fuga', pts if sgn > 0 else pts[::-1])
    # ashlar, both faces; skip blocks hidden by the plinth
    courses = make_courses(min(zg0, zg1) + 0.4, ztop, rng)
    def sk_out(s0, s1, za, zb):  # outside face: s runs from x1 to x0
        xa, xb = x1 - s1, x1 - s0
        return zb < max(zg(xa), zg(xb)) + pz - 0.3
    def sk_in(s0, s1, za, zb):
        xa, xb = x0 + s0, x0 + s1
        return zb < max(zg(xa), zg(xb)) + pz - 0.3
    ashlar_face(g, (x1, hy), (-1, 0), x1 - x0, courses, rng, skip=sk_out, zrange=(zlo, ztop))
    ashlar_face(g, (x0, -hy), (1, 0), x1 - x0, courses, rng, skip=sk_in, zrange=(zlo, ztop))
    # string course on the outside
    zs = ztop - 6.5
    if zs > max(zg0, zg1) + pz + 1:
        box(g, 'k_light', x0, x1, hy, hy + 0.42, zs, zs + 0.5, skip=('-y', '-x', '+x'))
    # walkway flags
    nf = max(2, int((x1 - x0) / 3))
    for i in range(nf):
        xa, xb = x0 + (x1 - x0) * i / nf, x0 + (x1 - x0) * (i + 1) / nf
        for ya, yb in ((-hy, 0), (0, hy)):
            g.poly(rng.choice(('k_flag', 'k_mid', 'k_flag')), [(xa + 0.04, ya + 0.04, ztop), (xb - 0.04, ya + 0.04, ztop), (xb - 0.04, yb - 0.04, ztop), (xa + 0.04, yb - 0.04, ztop)])
    box(g, 'fuga', x0, x1, -hy, hy, ztop - 0.05, ztop - 0.02, skip=('-x', '+x', '-y', '+y', '-z'))
    # corbels and projecting parapet on the outside
    po = 1.25
    ncb = max(2, int(round((x1 - x0) / 2.0)))
    for i in range(ncb):
        xc = x0 + (x1 - x0) * (i + 0.5) / ncb
        for st, (za, zb, d) in enumerate(((ztop - 2.0, ztop - 1.3, 0.45), (ztop - 1.3, ztop - 0.6, 0.8), (ztop - 0.6, ztop, po))):
            box(g, 'k_light' if st == 2 else 'k_mid', xc - 0.36, xc + 0.36, hy, hy + d, za, zb, skip=('-y',))
    g.poly('fuga', [(x0, hy, ztop), (x0, hy + po, ztop), (x1, hy + po, ztop), (x1, hy, ztop)])
    pz0, pz1 = ztop, ztop + 1.7
    box(g, 'fuga', x0, x1, hy + po - 1.2, hy + po, pz0, pz1, skip=('-z', '+z'))
    g.poly('k_light', [(x0, hy + po - 1.2, pz1), (x1, hy + po - 1.2, pz1), (x1, hy + po, pz1), (x0, hy + po, pz1)])
    ashlar_face(g, (x1, hy + po), (-1, 0), x1 - x0, [pz0, pz1], rng, out=0.05, bmin=1.4, bmax=2.6)
    # merlons with slits and little slate saddle caps
    w = (x1 - x0) / merlons
    for m in range(merlons):
        xc = x0 + w * (m + 0.5)
        mw = min(1.3, w * 0.3)
        y0m, y1m = hy + po - 1.2, hy + po
        box(g, shade(rng), xc - mw, xc + mw, y0m, y1m, pz1, pz1 + 2.4, skip=('-z',))
        g.poly('fuga', [(xc - 0.14, y1m + 0.03, pz1 + 0.5), (xc + 0.14, y1m + 0.03, pz1 + 0.5), (xc + 0.14, y1m + 0.03, pz1 + 1.9), (xc - 0.14, y1m + 0.03, pz1 + 1.9)][::-1])
        g.poly('fuga', [(xc - 0.4, y1m + 0.035, pz1 + 1.05), (xc + 0.4, y1m + 0.035, pz1 + 1.05), (xc + 0.4, y1m + 0.035, pz1 + 1.3), (xc - 0.4, y1m + 0.035, pz1 + 1.3)][::-1])
        zc = pz1 + 2.4
        ym = (y0m + y1m) / 2
        a, b = xc - mw - 0.15, xc + mw + 0.15
        g.poly('dach', [(a, y1m + 0.25, zc), (b, y1m + 0.25, zc), (b, ym, zc + 0.75), (a, ym, zc + 0.75)][::-1])
        g.poly('dach', [(b, y0m - 0.25, zc), (a, y0m - 0.25, zc), (a, ym, zc + 0.75), (b, ym, zc + 0.75)][::-1])
        g.poly('listwy', [(a, y0m - 0.25, zc), (a, y1m + 0.25, zc), (a, ym, zc + 0.75)][::-1])
        g.poly('listwy', [(b, y1m + 0.25, zc), (b, y0m - 0.25, zc), (b, ym, zc + 0.75)][::-1])
    # arrow slits in the body and putlog holes
    run = x1 - x0
    for f in ((0.25, 0.75) if run > 8 else (0.5,)):
        xm = x0 + run * f
        if ztop - 5.6 > max(zg0, zg1) + pz + 1.0:
            slit(g, (x1, hy), (-1, 0), x1 - xm, ztop - 5.6, h=2.4)
    for i in range(int(run / 3)):
        xm = rng.uniform(x0 + 0.8, x1 - 0.8)
        zm = rng.uniform(max(zg(xm) + pz + 1.5, ztop - 13), ztop - 7.5)
        if zm < ztop - 7.5:
            rect_on(g, 'fuga', (x1, hy), (-1, 0), x1 - xm - 0.3, x1 - xm + 0.3, zm, zm + 0.55, 0.27)
    # moss on the plinth and drips under the corbels / spouts
    for i in range(max(2, int((x1 - x0) / 5))):
        xm = rng.uniform(x0 + 1, x1 - 1)
        moss_patch(g, rng, (x1, hy), (-1, 0), x1 - xm, zg(xm) + pz + rng.uniform(-0.2, 0.6), rng.uniform(0.8, 1.6), rng.uniform(0.5, 1.2), 0.24)
    for i in range(max(1, int((x1 - x0) / 7))):
        xm = rng.uniform(x0 + 1.5, x1 - 1.5)
        drip(g, rng, (x1, hy), (-1, 0), x1 - xm, ztop - 2.0, rng.uniform(3.0, 6.5), 0.26)
        # spout
        box(g, 'k_dark', xm - 0.2, xm + 0.2, hy, hy + 0.9, ztop - 2.6, ztop - 2.25, skip=('-y',))
    return zg


def part_wall_straight():
    g = Geo('a_mur')
    rng = random.Random(11)
    wall_body(g, rng, -L / 2, L / 2, 0.0, 0.0, H, merlons=4)
    # roofed wall-walk (lean-to over the walk, behind the merlons)
    hy = T / 2
    for x in (-6.0, 0.0, 6.0):
        box(g, 'drewno', x - 0.25, x + 0.25, -hy + 0.1, -hy + 0.6, H, H + 3.3)
        obox(g, 'drewno', (x, -hy + 1.4), (1, 0), 0.15, 1.0, H + 2.6, H + 3.2, top_shift=(0, 0.0))
    box(g, 'drewno', -L / 2, L / 2, -hy + 0.05, -hy + 0.65, H + 3.3, H + 3.75)
    lo0, lo1 = (-L / 2, -hy - 1.2, H + 3.25), (L / 2, -hy - 1.2, H + 3.25)
    hi0, hi1 = (-L / 2, hy + 0.05, H + 4.55), (L / 2, hy + 0.05, H + 4.55)
    roof_plane(g, lo1, lo0, hi1, hi0, bands=4)
    # underside of the lean-to
    g.poly('deski', [(lo1[0], lo1[1], lo1[2] - 0.12), (hi1[0], hi1[1], hi1[2] - 0.12), (hi0[0], hi0[1], hi0[2] - 0.12), (lo0[0], lo0[1], lo0[2] - 0.12)])
    return g


def part_wall_stepped(mirror=False):
    g = Geo('b_mur_lustro' if mirror else 'b_mur_schodek')
    if mirror:
        g.push(Matrix.Scale(-1, 4, Vector((1, 0, 0))))
    rng = random.Random(23)
    drop = 8.0
    x0 = -L / 2
    xs = [x0, x0 + L / 3, x0 + 2 * L / 3, L / 2]
    for k in range(3):
        zg0, zg1 = drop * k / 3, drop * (k + 1) / 3
        ztop = H + drop * k / 3 * 1.0 + 0.0
        ztop = H + [0.0, 4.0, 8.0][k]
        wall_body(g, rng, xs[k], xs[k + 1], zg0, zg1, ztop, merlons=2,
                  step_edges=(None if k == 0 else False, None if k == 2 else False))
        if k > 0:  # riser face of the higher step (above the lower walkway), ashlar on it, stairs on the walk
            xr = xs[k]
            zl = H + [0.0, 4.0, 8.0][k - 1]
            g.poly('fuga', [(xr, T / 2, zl), (xr, -T / 2, zl), (xr, -T / 2, ztop), (xr, T / 2, ztop)])
            ashlar_face(g, (xr, T / 2), (0, -1), T, make_courses(zl, ztop, rng), rng, zrange=(zl, ztop))
            # parapet riser
            g.poly('k_mid', [(xr, T / 2 + 0.05, ztop), (xr, T / 2 + 1.25, ztop), (xr, T / 2 + 1.25, ztop + 1.7), (xr, T / 2 + 0.05, ztop + 1.7)][::-1])
            for st in range(4):
                xa = xr - 1.0 * (4 - st)
                box(g, 'k_mid' if st % 2 else 'k_light', xa, xa + 1.0, -T / 2 + 0.3, -0.4, zl, zl + (st + 1) * (ztop - zl) / 4, skip=('-z',))
    if mirror:
        g.pop()
    return g


def part_round_bastion():
    g = Geo('c_baszta')
    rng = random.Random(37)
    R = 7.5
    prof = circle(0, 0, R, 16, math.pi / 16)
    zb = 22.5
    eave, hz = tower(g, rng, prof, zb, 'hoard', apex=hz_apex(zb), z_string=12.0, parapet_out=1.0, roof_bands=6)
    finial(g, (0, 0), hz_apex(zb) - 0.3)
    # slits around, a banner on the outside, a doorway on the town side at walk level
    for ang, z in ((math.pi / 2, 6.5), (math.pi / 4, 14.0), (3 * math.pi / 4, 14.0), (0.0, 7.5), (math.pi, 7.5), (math.pi / 2, 17.0)):
        o, u = face_on_circle(R, ang)
        if abs(ang - math.pi / 2) < 1e-3 and z > 15:
            continue
        slit(g, o, u, 0.0, z, off=0.25, glow=(abs(ang - math.pi / 4) < 1e-3))
    o, u = face_on_circle(R, math.pi / 2)
    banner(g, o, u, zb - 2.7, off=0.75)
    o, u = face_on_circle(R, -math.pi / 2)
    rect_on(g, 'deski', o, u, -1.4, 1.4, 16.0, 20.4, 0.24)
    face_poly(g, 'k_light', o, u, [(-1.9, 20.4), (1.9, 20.4), (1.2, 21.4), (0, 21.8), (-1.2, 21.4)], 0.28)
    rect_on(g, 'metal', o, u, -1.3, 1.3, 17.2, 17.45, 0.28)
    rect_on(g, 'metal', o, u, -1.3, 1.3, 19.2, 19.45, 0.28)
    window(g, o, u, 0.0, 9.0)
    lantern(g, face_on_circle(R + 0.2, -math.pi / 2 + 0.5)[0], face_on_circle(R, -math.pi / 2 + 0.5)[1], 14.0)
    # moss and drips
    for i in range(7):
        ang = rng.uniform(0, 2 * math.pi)
        o, u = face_on_circle(R, ang)
        moss_patch(g, rng, o, u, 0, 3.1 + rng.uniform(0, 1.2), rng.uniform(0.8, 1.4), rng.uniform(0.5, 1.4), 0.25)
    for i in range(6):
        ang = rng.uniform(0, 2 * math.pi)
        o, u = face_on_circle(R, ang)
        drip(g, rng, o, u, 0, zb - 2.4, rng.uniform(3, 7), 0.25)
    return g


def hz_apex(zb):
    return zb + 3.4 + 10.5


def face_on_circle(R, ang):
    """Tangent face on a circle of radius R at angle ang (origin on the circle, u = CCW tangent)."""
    return (R * math.cos(ang), R * math.sin(ang)), (-math.sin(ang), math.cos(ang))


def part_square_tower():
    g = Geo('d_wieza')
    rng = random.Random(41)
    a = 6.0
    prof = [(-a, -a), (a, -a), (a, a), (-a, a)]
    zb = 29.0
    apex = zb + 3.2 + 12.5
    eave, ze = tower(g, rng, prof, zb, 'merlon', apex=apex, z_string=16.0, parapet_out=1.0, roof_bands=6)
    finial(g, (0, 0), apex - 0.2, h=3.6)
    # corner bartizans
    for (cx, cy) in prof:
        d = norm2((cx, cy))
        c = (cx + d[0] * 1.1, cy + d[1] * 1.1)
        cone(g, 'k_mid', c, 1.9, zb - 5.5, zb - 2.2, n=8, r_top=0.0) if False else None
        # corbelled base (inverted cone)
        ring = circle(c[0], c[1], 1.9, 8, 0.39)
        for i in range(8):
            j = (i + 1) % 8
            g.poly('k_dark', [(c[0], c[1], zb - 5.6), (*ring[j], zb - 2.4), (*ring[i], zb - 2.4)])
        prism(g, 'k_mid', ring, zb - 2.4, zb + 3.0, caps=(False, False))
        prism(g, 'k_light', circle(c[0], c[1], 2.05, 8, 0.39), zb - 2.4, zb - 1.9, caps=(True, True))
        for i in range(0, 8, 2):
            ang = 2 * math.pi * i / 8 + 0.39 + math.pi / 8
            o = (c[0] + 1.85 * math.cos(ang), c[1] + 1.85 * math.sin(ang))
            rect_on(g, 'fuga', o, (-math.sin(ang), math.cos(ang)), -0.13, 0.13, zb + 0.2, zb + 1.8, 0.0)
        roof(g, circle(c[0], c[1], 2.45, 8, 0.39), zb + 3.0, zb + 8.6, bands=3, kick=0.85, soffit=ring)
        cone(g, 'zloto', c, 0.14, zb + 8.5, zb + 9.4, n=4)
    # dormers with lit windows on outside (+Y) and town side (-Y)
    for side in (1, -1):
        y0 = side * 3.6
        zc = ze + 2.6
        u = (-1, 0) if side > 0 else (1, 0)
        box(g, 'k_mid', -1.5, 1.5, min(y0, y0 - side * 2.5), max(y0, y0 - side * 2.5), zc - 0.6, zc + 2.6, skip=('-z',))
        window(g, (0, y0), u, 0.0, zc + 0.1, w=1.3, h=1.7, off=0.02)
        roof_plane(g, (-1.9, y0 + side * 0.4, zc + 2.4), (-1.9, y0 - side * 2.6, zc + 2.4), (0, y0 + side * 0.4, zc + 3.9), (0, y0 - side * 2.6, zc + 3.9), bands=2) if side < 0 else roof_plane(g, (-1.9, y0 - side * 2.6, zc + 2.4), (-1.9, y0 + side * 0.4, zc + 2.4), (0, y0 - side * 2.6, zc + 3.9), (0, y0 + side * 0.4, zc + 3.9), bands=2)
        if side > 0:
            roof_plane(g, (1.9, y0 + 0.4, zc + 2.4), (1.9, y0 - 2.6, zc + 2.4), (0, y0 + 0.4, zc + 3.9), (0, y0 - 2.6, zc + 3.9), bands=2)
        else:
            roof_plane(g, (1.9, y0 - 0.4, zc + 2.4), (1.9, y0 + 2.6, zc + 2.4), (0, y0 - 0.4, zc + 3.9), (0, y0 + 2.6, zc + 3.9), bands=2)
        face_poly(g, 'k_mid', (0, y0), u, [(-1.5, zc + 2.6), (1.5, zc + 2.6), (0, zc + 3.8)], 0.0)
    # slits, windows, banner, doorways (walls enter at +-X at walk level 16)
    o, u = face_of(prof, 2)  # +Y edge (outside) runs from (a,a) to (-a,a): u = (-1, 0)
    banner(g, o, u, zb - 2.8, off=0.7)
    for s, z in ((-3.6, 8.0), (3.6, 8.0), (-3.6, 20.0), (3.6, 20.0)):
        slit(g, o, u, s, z)
    o, u = face_of(prof, 0)  # -Y edge (town side)
    window(g, o, u, 0.0, 21.0)
    window(g, o, u, 0.0, 10.5, glow=False)
    rect_on(g, 'deski', o, u, -1.5, 1.5, 3.0, 7.6, 0.24)
    face_poly(g, 'k_light', o, u, [(-2.0, 7.6), (2.0, 7.6), (1.3, 8.6), (0, 9.0), (-1.3, 8.6)], 0.28)
    lantern(g, (o[0] + 2.6, o[1] - 0.2), u, 6.4)
    for ei in (1, 3):
        o, u = face_of(prof, ei)
        rect_on(g, 'deski', o, u, -1.3, 1.3, 16.0, 20.0, 0.24)
        face_poly(g, 'k_light', o, u, [(-1.8, 20.0), (1.8, 20.0), (1.1, 20.9), (0, 21.3), (-1.1, 20.9)], 0.28)
        slit(g, o, u, 0.0, 25.0)
    for i in range(8):
        ei = rng.randrange(4)
        o, u = face_of(prof, ei, rng.uniform(0.15, 0.85))
        moss_patch(g, rng, o, u, 0, 3.1 + rng.uniform(0, 1.0), rng.uniform(0.8, 1.5), rng.uniform(0.5, 1.3), 0.25)
    for i in range(6):
        ei = rng.randrange(4)
        o, u = face_of(prof, ei, rng.uniform(0.15, 0.85))
        drip(g, rng, o, u, 0, zb - 2.4, rng.uniform(3, 8), 0.25)
    return g


# ---------------------------------------------------------------- gate (barbican)
GX = 13.5        # tower centre x
GR = 6.5         # tower front radius
GHW = 9.0        # gatehouse half width (into the towers)
GFRONT = 4.5     # gatehouse front face y
GBACK = -6.8     # gatehouse back face y
SPRING = 7.0
RIN, ROUT = 5.0, 6.8
GTOP = 23.0


def d_profile(cx):
    pts = [(cx - GR, -7.0), (cx + GR, -7.0)]
    for i in range(9):
        a = math.pi * i / 8
        pts.append((cx + GR * math.cos(a), GR * math.sin(a)))
    # (cx+GR,0) duplicates the straight side end; keep it (gives a vertex where side meets the curve)
    out = [pts[0], pts[1]] + pts[2:]
    return out


def arch_face(g, rng, y_face, sign, top, voussoir=True, rin=RIN, rout=ROUT, hw=GHW):
    """Face of the gatehouse at y_face (sign +1 looks to +Y) with an arched opening; ashlar around, voussoirs,
    keystone. Returns nothing."""
    o = (0.0, y_face)
    u = (-1.0, 0.0) if sign > 0 else (1.0, 0.0)
    S = lambda x: x * (-1 if sign > 0 else 1)
    # core spandrels (mortar colour): jambs + fan above the arch
    for xa, xb in ((-hw, -rin), (rin, hw)):
        face_poly(g, 'fuga', o, u, [(S(xa), 0.0), (S(xb), 0.0), (S(xb), SPRING), (S(xa), SPRING)])
    angs = [math.pi * i / 16 for i in range(17)]
    ca = math.atan2(top - SPRING, hw)
    angs = sorted(set(angs + [ca, math.pi - ca]))
    def proj(a):
        dx, dz = math.cos(a), math.sin(a)
        t = min(hw / abs(dx) if abs(dx) > 1e-6 else 1e9, (top - SPRING) / dz if dz > 1e-6 else 1e9)
        return (dx * t, SPRING + dz * t)
    for k in range(len(angs) - 1):
        a0, a1 = angs[k], angs[k + 1]
        p0 = (rout * math.cos(a0), SPRING + rout * math.sin(a0))
        p1 = (rout * math.cos(a1), SPRING + rout * math.sin(a1))
        q0, q1 = proj(a0), proj(a1)
        face_poly(g, 'fuga', o, u, [(S(p0[0]), p0[1]), (S(q0[0]), q0[1]), (S(q1[0]), q1[1]), (S(p1[0]), p1[1])])
    # ring behind the voussoirs
    for k in range(16):
        a0, a1 = math.pi * k / 16, math.pi * (k + 1) / 16
        face_poly(g, 'fuga', o, u, [(S(rin * math.cos(a0)), SPRING + rin * math.sin(a0)), (S(rout * math.cos(a0)), SPRING + rout * math.sin(a0)),
                                    (S(rout * math.cos(a1)), SPRING + rout * math.sin(a1)), (S(rin * math.cos(a1)), SPRING + rin * math.sin(a1))], -0.4)
    # ashlar around the opening
    def sk(s0, s1, za, zb):
        xa, xb = sorted((S(s0) if sign > 0 else s0, S(s1) if sign > 0 else s1))
        if sign < 0:
            xa, xb = s0, s1
        if xb > -rin - 0.1 and xa < rin + 0.1 and za < SPRING:
            return True
        # distance from arch centre
        for x in (xa, xb, (xa + xb) / 2):
            for z in (za, zb):
                if z >= SPRING - 0.2 and math.hypot(x, z - SPRING) < rout + 0.25:
                    return True
        return False
    courses = make_courses(0.5, top, rng)
    W = 2 * hw
    ashlar_face(g, (hw if sign > 0 else -hw, y_face), u, W, courses, rng, skip=lambda s0, s1, za, zb: sk2(s0, s1, za, zb),
                zrange=(0, top)) if False else None
    start = (hw, y_face) if sign > 0 else (-hw, y_face)
    def sk2(s0, s1, za, zb):
        # s measured from start along u
        if sign > 0:
            xa, xb = hw - s1, hw - s0
        else:
            xa, xb = -hw + s0, -hw + s1
        if xb > -rin - 0.05 and xa < rin + 0.05 and za < SPRING + 0.1:
            return True
        for x in (xa, xb, (xa + xb) / 2):
            for z in (za, zb, (za + zb) / 2):
                if z >= SPRING - 0.6 and math.hypot(x, z - SPRING) < rout + 0.2:
                    return True
        return False
    ashlar_face(g, start, u, W, courses, rng, skip=sk2, zrange=(0, top))
    if not voussoir:
        return
    # voussoirs (13) + keystone
    nv = 13
    for k in range(nv):
        a0 = math.pi * k / nv + 0.012
        a1 = math.pi * (k + 1) / nv - 0.012
        key_stone = k == nv // 2
        ro = rout + (0.9 if key_stone else 0.0)
        pr = 0.35 + (0.25 if key_stone else 0.0)
        key = 'k_light' if key_stone else ('k_light', 'k_mid', 'k_mid', 'k_dark')[k % 4]
        pts = []
        for (r, a) in ((rin, a0), (rin, a1), (ro, a1), (ro, a0)):
            pts.append((r * math.cos(a), SPRING + r * math.sin(a)))
        yf = y_face + sign * pr
        yb = y_face - sign * 0.9
        b = [(p[0], yb, p[1]) for p in pts]
        f = [(p[0], yf, p[1]) for p in pts]
        # build a closed piece (front, back, 4 sides) by hand
        def q(a, bb, c, d):
            g.poly(key, [a, bb, c, d])
        F, B = f, b
        if sign > 0:
            q(F[0], F[3], F[2], F[1]) if False else None
        # orientation: in xz the pts go inner a0 -> inner a1 -> outer a1 -> outer a0 (CCW seen from +Y? x right, z up)
        # seen from +Y the x axis points to the viewer's left, so this order is clockwise -> reverse for the +Y face
        front = [F[3], F[2], F[1], F[0]] if sign < 0 else [F[0], F[1], F[2], F[3]]
        g.poly(key, front)
        for i in range(4):
            j = (i + 1) % 4
            side = [B[i], B[j], F[j], F[i]] if sign > 0 else [F[i], F[j], B[j], B[i]]
            g.poly(key, side)
    # keystone crest (shield + rhombus) above
    zc = SPRING + rout + 2.6
    yf = y_face + sign * 0.3
    P = lambda x, z, d=0.0: (x, yf + sign * d, z)
    sh = [(-1.5, zc + 1.6), (1.5, zc + 1.6), (1.5, zc - 0.3), (0.0, zc - 2.0), (-1.5, zc - 0.3)]
    pts = [P(x, z) for x, z in sh]
    g.poly('sztandar', pts[::-1] if sign < 0 else pts)
    pts = [P(x * 1.15, z + (0.12 if z > zc else -0.12), -0.05) for x, z in sh]
    g.poly('zloto', pts[::-1] if sign < 0 else pts)
    rh = [P(0, zc - 1.2, 0.04), P(0.85, zc + 0.1, 0.04), P(0, zc + 1.3, 0.04), P(-0.85, zc + 0.1, 0.04)]
    g.poly('zloto', rh[::-1] if sign > 0 else rh)


def part_gate():
    g = Geo('e_brama')
    rng = random.Random(53)
    zb = 30.0
    apex = 44.0
    for side in (-1, 1):
        cx = side * GX
        prof = d_profile(cx)
        # inner straight side (toward the passage) is hidden by the gatehouse below GTOP
        inner_edge = None
        for i in range(len(prof)):
            a, b = prof[i], prof[(i + 1) % len(prof)]
            if abs(a[0] - b[0]) < 1e-6 and abs(a[0] - (cx - side * GR)) < 1e-6:
                inner_edge = i
        def sk(i, s0, s1, za, zb_, ie=inner_edge):
            return i == ie and zb_ < GTOP + 0.2
        eave, ze = tower(g, rng, prof, zb, 'merlon', apex=apex, z_string=13.5, skip_edge=sk, parapet_out=1.0, roof_bands=7)
        c = centroid(prof)
        finial(g, (c[0], c[1]), apex - 0.3, h=3.8)
        # banner on the tower front, lanterns facing the road, lit windows, slits
        o, u = face_on_circle(GR, math.pi / 2)
        o = (o[0] + cx, o[1])
        banner(g, o, u, zb - 2.6, off=0.75)
        ang_l = math.pi / 2 + side * 0.55  # toward the passage and the road
        o, u = face_on_circle(GR, ang_l)
        lantern(g, (o[0] + cx, o[1]), u, 9.0, arm=1.5)
        for ang, z, glow in ((math.pi / 2 + side * 0.85, 19.5, True), (math.pi / 2 - side * 0.7, 19.5, False),
                             (math.pi / 2 + side * 0.4, 6.0, False), (math.pi / 2 - side * 1.35, 9.0, False)):
            o, u = face_on_circle(GR, ang)
            o = (o[0] + cx, o[1])
            if glow:
                window(g, o, u, 0.0, z, w=1.3, h=2.1)
            else:
                slit(g, o, u, 0.0, z)
        # back (town) side: windows
        o, u = face_of(prof, 0)
        window(g, o, u, 0.0, 17.0, glow=(side > 0))
        window(g, o, u, 0.0, 9.0, glow=(side < 0))
        # moss / drips
        for i in range(8):
            ang = rng.uniform(0.1, math.pi - 0.1)
            o, u = face_on_circle(GR, ang)
            moss_patch(g, rng, (o[0] + cx, o[1]), u, 0, 3.1 + rng.uniform(0, 1.3), rng.uniform(0.8, 1.6), rng.uniform(0.5, 1.5), 0.25)
        for i in range(6):
            ang = rng.uniform(0.1, math.pi - 0.1)
            o, u = face_on_circle(GR, ang)
            drip(g, rng, (o[0] + cx, o[1]), u, 0, zb - 2.4, rng.uniform(4, 9), 0.25)
        # doorway from the guard gallery into the tower
        o = (cx - side * GR, -1.2)
        u = (0, -1) if side > 0 else (0, 1)
        rect_on(g, 'deski', o, u, -1.2, 1.2, GTOP, GTOP + 3.8, 0.02)
    # gatehouse: front and back faces with arches, top, tunnel
    arch_face(g, rng, GFRONT, 1, GTOP)
    arch_face(g, rng, GBACK, -1, GTOP)
    # top slab
    box(g, 'k_light', -GHW, GHW, GBACK, GFRONT + 0.3, GTOP, GTOP + 0.5, skip=('-z',))
    # tunnel walls
    for side in (-1, 1):
        x = side * RIN
        o = (x, GBACK) if side < 0 else (x, GFRONT)
        u = (0, 1) if side < 0 else (0, -1)
        face_poly(g, 'fuga', o, u, [(0, 0), (GFRONT - GBACK, 0), (GFRONT - GBACK, SPRING), (0, SPRING)])
        ashlar_face(g, o, u, GFRONT - GBACK, make_courses(0.4, SPRING, rng), rng, zrange=(0, SPRING))
    nvs = 10
    for k in range(nvs):
        a0, a1 = math.pi * k / nvs, math.pi * (k + 1) / nvs
        p0 = (RIN * math.cos(a0), SPRING + RIN * math.sin(a0))
        p1 = (RIN * math.cos(a1), SPRING + RIN * math.sin(a1))
        key = 'k_dark' if k % 2 else 'k_mid'
        # inward facing vault strip
        g.poly(key, [(p0[0], GFRONT, p0[1]), (p1[0], GFRONT, p1[1]), (p1[0], GBACK, p1[1]), (p0[0], GBACK, p0[1])])
        # portcullis slot
        g.poly('fuga', [(p0[0] * 0.98, 3.2, p0[1] - 0.02), (p1[0] * 0.98, 3.2, p1[1] - 0.02), (p1[0] * 0.98, 3.9, p1[1] - 0.02), (p0[0] * 0.98, 3.9, p0[1] - 0.02)])
    # portcullis, half raised (bottom spikes at z 8.6)
    yk = 3.55
    zbot = 8.6
    for i in range(11):
        x = -4.5 + 0.9 * i
        ztop = SPRING + math.sqrt(max(0.0, RIN ** 2 - x ** 2)) - 0.05
        if ztop <= zbot + 0.2:
            continue
        box(g, 'metal', x - 0.12, x + 0.12, yk - 0.12, yk + 0.12, zbot, ztop)
        cone(g, 'metal', (x, yk), 0.17, zbot, zbot - 0.7, n=4, a0=math.pi / 4)
    for z in (zbot + 0.6, zbot + 1.7, zbot + 2.8):
        hw = math.sqrt(max(0.0, RIN ** 2 - (z - SPRING) ** 2)) - 0.1
        box(g, 'metal', -hw, hw, yk - 0.1, yk + 0.1, z, z + 0.22)
    # open gate leaves against the tunnel walls (planks + iron bands)
    for side in (-1, 1):
        x = side * (RIN - 0.35)
        box(g, 'deski', x - 0.25, x + 0.25, -2.2, 2.6, 0.0, SPRING + 1.2, skip=('-z',))
        for z in (1.2, 3.6, 6.0):
            box(g, 'metal', x - 0.33, x + 0.33, -2.15, 2.55, z, z + 0.3, skip=('-z',))
    # bretesche (machicolation box) above the arch, on corbels
    yb0, yb1 = GFRONT, GFRONT + 2.0
    zb0, zb1 = 18.2, 21.6
    for x in (-2.4, 0.0, 2.4):
        for st, (za, zz, d) in enumerate(((zb0 - 1.9, zb0 - 1.2, 0.6), (zb0 - 1.2, zb0 - 0.5, 1.2), (zb0 - 0.5, zb0, 2.0))):
            box(g, 'k_light' if st == 2 else 'k_mid', x - 0.38, x + 0.38, yb0, yb0 + d, za, zz, skip=('-y',))
    box(g, 'k_mid', -3.3, 3.3, yb0, yb1, zb0, zb1, skip=('-y',))
    g.poly('fuga', [(-3.3, yb0, zb0 - 0.01), (3.3, yb0, zb0 - 0.01), (3.3, yb1, zb0 - 0.01), (-3.3, yb1, zb0 - 0.01)][::-1])
    ashlar_face(g, (3.3, yb1), (-1, 0), 6.6, [zb0, zb0 + 1.7, zb1], rng, out=0.06, bmin=1.3, bmax=2.2)
    for x in (-1.6, 1.6):
        slit(g, (0, yb1), (-1, 0), -x, zb0 + 0.6, h=1.8, off=0.1, glow=(x > 0))
    roof_plane(g, (3.7, yb1 + 0.6, zb1), (-3.7, yb1 + 0.6, zb1), (3.7, yb0, zb1 + 1.6), (-3.7, yb0, zb1 + 1.6), bands=2)
    for x in (-3.7, 3.7):
        pts = [(x, yb1 + 0.6, zb1), (x, yb0, zb1), (x, yb0, zb1 + 1.6)]
        g.poly('k_mid', pts if x > 0 else pts[::-1])
    # covered guard walk between the towers (posts, plank parapet, lit back wall, gable roof)
    xl, xr = -(GX - GR) - 0.2, (GX - GR) + 0.2
    zf = GTOP + 0.5
    yf, yk2 = GFRONT - 0.1, GBACK + 0.3
    for x in (-5.4, -1.8, 1.8, 5.4):
        for y in (yf - 0.3, yk2 + 0.3):
            box(g, 'drewno', x - 0.25, x + 0.25, y - 0.25, y + 0.25, zf, zf + 3.6)
    for y, sgn in ((yf, 1), (yk2, -1)):
        box(g, 'drewno', xl, xr, y - 0.35, y + 0.35, zf + 3.6, zf + 4.0)
    # plank parapet (front)
    nb = 12
    for i in range(nb):
        x0 = xl + (xr - xl) * i / nb
        x1 = xl + (xr - xl) * (i + 1) / nb
        box(g, 'drewno' if i % 2 else 'deski', x0, x1, yf - 0.15, yf + 0.05, zf, zf + 1.3, skip=('-z',))
    box(g, 'drewno', xl, xr, yf - 0.2, yf + 0.15, zf + 1.3, zf + 1.5)
    # back wall with lit windows
    box(g, 'deski', xl, xr, yk2 - 0.1, yk2 + 0.1, zf, zf + 3.6)
    for x in (-3.6, 0.0, 3.6):
        window(g, (x, yk2 + 0.1), (1, 0) if False else (-1, 0), 0.0, zf + 1.3, w=1.2, h=1.5, off=-0.2 if False else 0.02) if False else None
        g.poly('ogien', [(x - 0.65, yk2 + 0.12, zf + 1.2), (x + 0.65, yk2 + 0.12, zf + 1.2), (x + 0.65, yk2 + 0.12, zf + 2.7), (x - 0.65, yk2 + 0.12, zf + 2.7)][::-1])
        window(g, (x, yk2 - 0.1), (1, 0), 0.0, zf + 1.2, w=1.2, h=1.5, off=0.0)
        box(g, 'drewno', x - 0.08, x + 0.08, yk2 + 0.12, yk2 + 0.2, zf + 1.2, zf + 2.7)
    zr0, zr1 = zf + 3.9, zf + 6.8
    ymid = (yf + yk2) / 2
    roof_plane(g, (xr, yf + 1.3, zr0), (xl, yf + 1.3, zr0), (xr, ymid, zr1), (xl, ymid, zr1), bands=4)
    roof_plane(g, (xl, yk2 - 1.3, zr0), (xr, yk2 - 1.3, zr0), (xl, ymid, zr1), (xr, ymid, zr1), bands=4)
    # inner banner over the town-side exit
    banner(g, (0, GBACK), (1, 0), GTOP - 1.0, off=0.6, w=4.0, h=8.0)
    return g


def part_ramp():
    """Stone ramp up to the gate: starts at the gate front (y 4.5, z 0) and runs down to y 26, z -6.5."""
    g = Geo('e2_rampa')
    rng = random.Random(61)
    y0, y1, z0, z1 = GFRONT, GFRONT + 21.5, 0.0, -6.5
    hw = 7.0
    zr = lambda y: z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    # cobble surface in rows
    nr = 14
    for r in range(nr):
        ya, yb = y0 + (y1 - y0) * r / nr, y0 + (y1 - y0) * (r + 1) / nr
        ncol = 6
        off = 0.5 if r % 2 else 0.0
        cuts = [-hw + 1.0] + [-hw + 1.0 + (2 * hw - 2.0) * (c + off) / ncol for c in range(1, ncol)] + [hw - 1.0]
        for c in range(len(cuts) - 1):
            xa, xb = cuts[c] + 0.05, cuts[c + 1] - 0.05
            key = rng.choice(('k_flag', 'k_flag', 'k_mid', 'k_dark'))
            g.poly(key, [(xa, ya + 0.05, zr(ya + 0.05) + 0.06), (xb, ya + 0.05, zr(ya + 0.05) + 0.06), (xb, yb - 0.05, zr(yb - 0.05) + 0.06), (xa, yb - 0.05, zr(yb - 0.05) + 0.06)])
    g.poly('fuga', [(-hw + 1, y0, z0), (hw - 1, y0, z0), (hw - 1, y1, z1), (-hw + 1, y1, z1)])
    # side retaining walls with parapets
    for side in (-1, 1):
        xi, xo = side * (hw - 1.0), side * hw
        zbot = z1 - 3.0
        # outer face (ashlar), inner face, top coping
        o = (xo, y1) if side > 0 else (xo, y0)
        u = (0, -1) if side > 0 else (0, 1)
        Wf = y1 - y0
        top = lambda s: (zr(y1 - s) if side > 0 else zr(y0 + s)) + 1.2
        pts = [(0, zbot), (Wf, zbot), (Wf, top(Wf)), (0, top(0))]
        face_poly(g, 'fuga', o, u, pts)
        courses = make_courses(zbot, 1.2, rng)
        def sk(s0, s1, za, zb, top=top):
            return za > min(top(s0), top(s1)) - 0.3
        ashlar_face(g, o, u, Wf, courses, rng, skip=sk, zrange=(zbot, 1.2))
        oi = (xi, y0) if side > 0 else (xi, y1)
        ui = (0, 1) if side > 0 else (0, -1)
        topi = lambda s: (zr(y0 + s) if side > 0 else zr(y1 - s)) + 1.2
        face_poly(g, 'k_mid', oi, ui, [(0, zr(y0) if side > 0 else zr(y1)), (Wf, zr(y1) if side > 0 else zr(y0)), (Wf, topi(Wf)), (0, topi(0))])
        # coping in segments
        ns = 7
        for k in range(ns):
            ya, yb = y0 + Wf * k / ns, y0 + Wf * (k + 1) / ns
            xa, xb = min(xi, xo) - 0.15, max(xi, xo) + 0.15
            hexa(g, rng.choice(('k_light', 'k_mid')), [(xa, ya, zr(ya) + 1.2), (xb, ya, zr(ya) + 1.2), (xb, yb, zr(yb) + 1.2), (xa, yb, zr(yb) + 1.2)],
                 [(xa, ya, zr(ya) + 1.6), (xb, ya, zr(ya) + 1.6), (xb, yb, zr(yb) + 1.6), (xa, yb, zr(yb) + 1.6)], skip=('b',))
        # end face of the wall
        pts = [(xi, y1, zbot), (xo, y1, zbot), (xo, y1, z1 + 1.2), (xi, y1, z1 + 1.2)]
        g.poly('k_mid', pts[::-1] if side > 0 else pts)
        # rocks at the foot
        for k in range(5):
            yy = y0 + 2 + (Wf - 2) * k / 4
            rock(g, rng, (side * (hw + 0.9), yy), 2.2, 1.0, zr(yy) - 3.5, zr(yy) - 1.0 + rng.uniform(-0.5, 0.6))
        for k in range(3):
            yy = rng.uniform(y0 + 3, y1 - 3)
            moss_patch(g, rng, o, u, (y1 - yy) if side > 0 else (yy - y0), zr(yy) - 0.6, rng.uniform(0.8, 1.4), 0.6, 0.24)
    # braziers at the foot and lanterns posts near the top
    for side in (-1, 1):
        brazier(g, rng, (side * (hw - 0.5), y1 - 1.2), z1 + 1.6)
        brazier(g, rng, (side * (hw - 0.5), y0 + 3.0), zr(y0 + 3.0) + 1.6, h=2.6)
    return g


PARTS = [
    ('a_odcinek', part_wall_straight, 1500),
    ('b_schodkowy', lambda: part_wall_stepped(False), 1500),
    ('b_schodkowy_lustro', lambda: part_wall_stepped(True), 1500),
    ('c_baszta', part_round_bastion, 2500),
    ('d_wieza', part_square_tower, 3000),
    ('e_brama', part_gate, 12000),
    ('e2_rampa', part_ramp, 3000),
]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _matcache.clear()


def build_parts(coll):
    out = {}
    for name, fn, budget in PARTS:
        g = fn()
        objs = g.build(coll)
        out[name] = (objs, g.tris(), budget)
    return out


def export_all():
    reset()
    coll = bpy.data.collections.new('parts')
    bpy.context.scene.collection.children.link(coll)
    parts = build_parts(coll)
    lines = []
    for name, (objs, tris, budget) in parts.items():
        for o in bpy.context.scene.objects:
            o.select_set(False)
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        path = os.path.join(HERE, f'{VER}_{name}.glb')
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
        lo = [min(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
        hi = [max(v.co[i] for o in objs for v in o.data.vertices) for i in range(3)]
        lines.append(f'{name}: {tris} tris (limit {budget}) meshes {len(objs)} size '
                     f'{hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f} x {hi[2]-lo[2]:.1f} (z {lo[2]:.1f}..{hi[2]:.1f})')
    print('\n'.join(lines))
    with open(os.path.join(HERE, 'budzet.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] == 'export':
        export_all()
    else:
        import scene
        scene.render(int(args[1]), sys.modules[__name__], scale=int(args[2]) if len(args) > 2 else 100,
                     samples=int(args[3]) if len(args) > 3 else 32)
