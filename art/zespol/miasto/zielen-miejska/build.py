"""City greens (miasto.zielen-miejska, R30 B): two clipped hedge modules and three tufts for the edge of the cobbles.

1 Blender unit = 1 stud, Z up, front = Blender -Y, ground z = 0, everything goes down to z = -0.3. One GLB per model with
a root empty named like the model at (0, 0, 0); meshes `<part>__<RobloxMaterial>`, one per colour, no textures.
Faces that never leave the ground (undersides at z = -0.3) are left out.

    python3 build.py            v1_<model>.glb + a table (triangles, meshes, box, open / flipped faces)
    python3 scene.py ...        renders (never exported)
"""
import bpy, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v1'
LOW = -0.3
COLORS = {  # part suffix -> (hex, Roblox material)
    'gora': ('#5C7748', 'Grass'), 'bok': ('#4B663F', 'Grass'), 'cien': ('#3D5535', 'Grass'),
    'galezie': ('#4A392E', 'Wood'), 'kwiaty': ('#D8D2C4', 'SmoothPlastic'),
    'trawa': ('#4B663F', 'Grass'), 'zdzbla': ('#6F8250', 'Grass'),
    'kamien': ('#77746E', 'Slate'), 'mech': ('#5A6B3A', 'Grass'), 'kwiatki': ('#B9A9C4', 'SmoothPlastic'),
}


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


class Model:
    def __init__(self, name, prefix, seed):
        self.name, self.prefix, self.geo, self.r = name, prefix, {}, random.Random(seed)

    def tri(self, part, a, b, c, out):
        """a triangle turned so that its normal points along `out`"""
        a, b, c = Vector(a), Vector(b), Vector(c)
        if (b - a).cross(c - a).dot(Vector(out)) < 0:
            b, c = c, b
        self.geo.setdefault(part, []).append((a, b, c))

    def quad(self, part, a, b, c, d, mid):
        """a, b, c, d round the edge, split on its convex diagonal or a random one; faces away from the point `mid`"""
        parts = part if isinstance(part, tuple) else (part, part)
        t = ((a, b, c), (a, c, d)) if self.r.random() < 0.5 else ((b, c, d), (b, d, a))
        for p, f in zip(parts, t):
            m = sum((Vector(v) for v in f), Vector()) / 3
            self.tri(p, *f, m - Vector(mid))

    def spike(self, part, base, tip, w, n=3, turn=None):
        """a full pyramid: a leaf blade, a sprig, a blossom; its base is hidden in what it grows from"""
        base, tip = Vector(base), Vector(tip)
        ax = (tip - base).normalized()
        u = ax.orthogonal().normalized()
        v = ax.cross(u)
        t = self.r.uniform(0, 6.28) if turn is None else turn
        ring = [base + (u * math.cos(t + 6.2832 * i / n) + v * math.sin(t + 6.2832 * i / n)) * w for i in range(n)]
        if abs(base.z - LOW) < 1e-5:
            for q in ring:
                q.z = LOW
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            self.tri(part, a, b, tip, (a + b) / 2 - base)


# ------------------------------------------------------------------------------------------------------------- hedges
# half of the cross-section from the ground up: (y, z); the same at both ends of both modules, mirrored in y
PROFILE = ((0.30, LOW), (0.76, 0.84), (0.90, 1.40), (0.88, 2.30), (0.70, 2.82), (0.0, 2.86))


def hedge(name, prefix, seed, xs, flowers):
    m = Model(name, prefix, seed)
    r = m.r
    prof = [(-y, z) for y, z in PROFILE] + [(y, z) for y, z in PROFILE[-2::-1]]
    n = len(prof)
    rings = []
    for i, x in enumerate(xs):
        end = i in (0, len(xs) - 1)
        ring = []
        for k, (y, z) in enumerate(prof):
            h = min(k, n - 1 - k)           # 0 root line, 1 skirt, 2-3 side, 4 shoulder, 5 ridge
            if end:
                ring.append(Vector((x, y, z)))
                continue
            s = 1 if y > 0 else -1
            # neighbours alternate between proud and sunk, so that every facet catches its own light
            proud = (i + k) % 2 == 0
            dx = r.uniform(-0.3, 0.3) if 1 <= h <= 4 else 0
            to = {0: 0.30, 1: 0.86 if proud else 0.70, 2: 0.95 if proud else 0.74, 3: 0.95 if proud else 0.74,
                  4: 0.78 if proud else 0.62, 5: 0}[h]
            dy = (to + (r.uniform(-0.05, 0) if 1 <= h <= 4 else 0) - abs(y)) * s
            dz = {0: 0, 1: (-0.16 if proud else 0.08) + r.uniform(-0.05, 0.05), 2: r.uniform(-0.2, 0.2),
                  3: r.uniform(-0.18, 0.16), 4: (0.06 if proud else -0.12) + r.uniform(-0.04, 0.04),
                  5: r.uniform(-0.08, 0.08)}[h]
            ring.append(Vector((x + dx, y + dy, z + dz)))
        rings.append(ring)
    if flowers:                             # the box is exactly 3.0 over the ground (02: its shoots reach it)
        max((v for ring in rings[1:-1] for v in ring), key=lambda v: v.z).z = 3.0
    last = len(xs) - 2
    for i in range(len(xs) - 1):
        for k in range(n - 1):
            a, b, c, d = rings[i][k], rings[i + 1][k], rings[i + 1][k + 1], rings[i][k + 1]
            h = min(k, n - 2 - k)
            tone = {0: 'bok', 1: 'bok', 2: 'bok', 3: 'gora', 4: 'gora'}[h]
            if tone == 'bok' and not flowers and 0 < i < last:      # third tone: inside the module only, no seam
                tone = 'cien' if h == 0 else ('bok', 'cien' if r.random() < 0.5 else 'bok')
            m.quad(tone, a, b, c, d, ((a.x + b.x) / 2, 0, 1.6))
    for x, ring in ((-1, rings[0]), (1, rings[-1])):                 # flat ends
        m.tri('bok', ring[0], ring[1], ring[-2], (x, 0, 0))
        m.tri('bok', ring[0], ring[-2], ring[-1], (x, 0, 0))
        for a, b in ((1, 2), (2, 3), (3, 4)):
            m.tri('bok', ring[a], ring[b], ring[n - 1 - b], (x, 0, 0))
            m.tri('bok', ring[a], ring[n - 1 - b], ring[n - 1 - a], (x, 0, 0))
        m.tri('gora', ring[4], ring[5], ring[6], (x, 0, 0))
    return m, rings


def stems(m, spots):
    """bare stems at the foot, forked in pairs: three-sided, the side at the back left out (it is in the hedge)"""
    for x, s, lean, w in spots:
        y0, y1 = 0.38 * s, 0.63 * s       # along the slope of the underside, just in front of it
        a = [Vector((x - w, y0 - 0.12 * s, LOW)), Vector((x, y0 + 0.14 * s, LOW)), Vector((x + w, y0 - 0.12 * s, LOW))]
        w *= 0.75
        b = [Vector((x + lean - w, y1 - 0.12 * s, 0.86)), Vector((x + lean, y1 + 0.07 * s, 0.86)),
             Vector((x + lean + w, y1 - 0.12 * s, 0.86))]
        for i in (0, 1):
            m.quad('galezie', a[i], a[i + 1], b[i + 1], b[i], (x + lean / 2, y0 - 0.2 * s, 0.3))


def on_shell(rings, x, k, t):
    """a point on the hedge at x, between profile lines k and k + 1, and the way out"""
    for A, B in zip(rings, rings[1:]):
        if (A[k].x + A[k + 1].x) / 2 <= x <= (B[k].x + B[k + 1].x) / 2:
            f = (x - A[k].x) / (B[k].x - A[k].x)
            p, q = A[k].lerp(B[k], f), A[k + 1].lerp(B[k + 1], f)
            c = p.lerp(q, t)
            out = (B[k] - A[k]).cross(q - p).normalized()
            if out.dot(c - Vector((c.x, 0, 1.8))) < 0:
                out = -out
            return c, out
    raise ValueError(x)


def hedge_02():
    m, rings = hedge('city_hedge_garden_02', 'zie_zyw2', 7, (-4, -2.5, -0.75, 0.85, 2.45, 4), False)
    stems(m, [(-3.2, -1, 0.22, 0.13), (-1.75, -1, -0.34, 0.13), (-1.6, -1, 0.30, 0.18), (1.5, -1, -0.30, 0.18),
              (1.7, -1, 0.36, 0.13), (3.2, 1, -0.22, 0.13), (1.75, 1, 0.34, 0.13), (1.6, 1, -0.30, 0.18),
              (-1.5, 1, 0.30, 0.18), (-1.7, 1, -0.36, 0.13)])
    # new shoots the shears missed: they break the straight top edge
    for i, (x, k, t, up) in enumerate(((-2.1, 4, 0.55, 0.2), (0.2, 5, 0.4, 0.28), (2.2, 5, 0.45, 0.2))):
        c, out = on_shell(rings, x, k, t)
        tip = c + out * 0.05 + Vector((m.r.uniform(-0.15, 0.15), 0, up))
        tip.z = 3.0 if i == 1 else min(tip.z, 2.97)
        m.spike('gora', c - Vector((0, 0, 0.12)), tip, 0.42, 4)
    return m


def hedge_03():
    m, rings = hedge('city_hedge_garden_03', 'zie_zyw3', 19, (-4, -2.3, -0.9, 0.7, 2.5, 4), True)
    stems(m, [(-0.95, -1, -0.34, 0.14), (-0.8, -1, 0.30, 0.18), (2.6, -1, 0.26, 0.17),
              (0.95, 1, 0.34, 0.14), (0.8, 1, -0.30, 0.18), (-2.6, 1, -0.26, 0.17)])
    for x, k, t in ((-1.95, 2, 0.7), (-1.35, 3, 0.35), (-1.5, 2, 0.15), (1.8, 3, 0.15), (2.3, 3, 0.75),
                    (1.0, 7, 0.4), (0.4, 6, 0.6)):
        c, out = on_shell(rings, x, k, t)
        tip = c + out * 0.09
        tip.y = max(-0.95, min(0.95, tip.y))
        m.spike('kwiaty', c - out * 0.1, tip + out * 0.02, 0.24, 4)
    return m


# -------------------------------------------------------------------------------------------------------------- tufts
def bunch(m, x, y, n, h, spread, w, light=0.35, mound=0.0, heads=()):
    """a bunch of blades from one root, the outer ones shorter and leaning out; `mound` its low leafy foot (radius),
    `heads` the blades that carry a blossom"""
    r = m.r
    a0 = r.uniform(0, 6.28)
    if mound:
        ring = [Vector((x + math.cos(a0 + 1.2566 * i) * mound * r.uniform(0.85, 1.1),
                        y + math.sin(a0 + 1.2566 * i) * mound * 0.66, LOW)) for i in range(5)]
        for i in range(5):
            m.tri('trawa', ring[i], ring[(i + 1) % 5], (x, y, h * 0.42), (ring[i] + ring[(i + 1) % 5]) / 2 - Vector((x, y, LOW - 0.1)))
    for i in range(n):
        a = a0 + 6.2832 * i / max(1, n - 1)
        f = 0 if i == n - 1 else 1                      # the last one stands in the middle
        head = i in heads
        hh = h * (1 if not f else r.uniform(0.72, 0.92) if head else r.uniform(0.5, 0.82))
        d = Vector((math.cos(a), math.sin(a) * 0.62, 0))
        base = Vector((x, y, LOW)) + d * 0.2 * f
        tip = Vector((x, y, hh)) + d * spread * f * r.uniform(0.75, 1.1) + Vector((r.uniform(-.08, .08), 0, 0))
        m.spike('zdzbla' if r.random() < light else 'trawa', base, tip, w * (0.6 if head else r.uniform(0.9, 1.15)))
        if head:                                        # a half-open bud
            t = r.uniform(0, 2)
            q = [tip + Vector((math.cos(t + 2.0944 * c) * 0.15, math.sin(t + 2.0944 * c) * 0.15, 0)) for c in range(3)]
            for c in range(3):
                e = (q[c] + q[(c + 1) % 3]) / 2 - tip
                m.tri('kwiatki', q[c], q[(c + 1) % 3], tip + Vector((0, 0, 0.2)), e)
                m.tri('kwiatki', q[c], q[(c + 1) % 3], tip - Vector((0, 0, 0.1)), e)


def slab(m, x, y, rx, ry, top, turn, tilt=(0, 0), n=5, part='kamien'):
    """a loose paving stone: flat, a little tilted, its sides wider at the foot"""
    r = m.r
    up, dn = [], []
    for i in range(n):
        a = turn + 6.2832 * (i + r.uniform(-0.16, 0.16)) / n
        c, s = math.cos(a) * rx, math.sin(a) * ry
        up.append(Vector((x + c * 0.88, y + s * 0.88, top + c * tilt[0] + s * tilt[1])))
        dn.append(Vector((x + c * 1.02, y + s * 1.02, LOW)))
    mid = (x, y, -1)
    for i in range(n):
        j = (i + 1) % n
        m.quad(part, dn[i], dn[j], up[j], up[i], (x, y, (LOW + top) / 2))
    for i in range(1, n - 1):
        m.tri(part, up[0], up[i], up[i + 1], (0, 0, 1))
    return up


def tuft_01():
    m = Model('city_edge_tuft_01', 'zie_kepa1', 5)
    slab(m, -0.95, -0.36, 0.66, 0.42, 0.14, 0.4, (0.06, -0.05))
    slab(m, 0.55, -0.40, 0.52, 0.37, 0.09, 1.3, (-0.07, 0.03))
    slab(m, 1.72, -0.18, 0.44, 0.36, 0.16, 2.2, (0.1, 0.08), 4)
    bunch(m, -1.75, 0.10, 6, 0.74, 0.38, 0.21)
    bunch(m, -0.40, 0.22, 9, 1.08, 0.52, 0.23, mound=0.62)
    bunch(m, 1.05, 0.26, 6, 0.80, 0.42, 0.21, mound=0.52)
    return m


def tuft_02():
    m = Model('city_edge_tuft_02', 'zie_kepa2', 23)
    slab(m, -0.15, -0.40, 0.68, 0.38, 0.13, 0.2, (0.05, -0.04))
    slab(m, 1.25, -0.34, 0.50, 0.38, 0.10, 1.0, (-0.06, 0.05), 4)
    bunch(m, -1.15, 0.04, 7, 0.88, 0.50, 0.22, 0, 0.66, (0, 2, 6))
    bunch(m, 0.75, 0.24, 6, 0.80, 0.48, 0.21, 0, 0.58, (1, 3, 5))
    return m


def tuft_03():
    m = Model('city_edge_tuft_03', 'zie_kepa3', 31)
    n, r = 6, m.r                          # the big kerb stone, heaved up, moss on its top
    foot, belt, crown = [], [], []
    for i in range(n):
        a = 0.3 + 6.2832 * (i + r.uniform(-0.15, 0.15)) / n
        c, s = math.cos(a), math.sin(a)
        k = r.uniform(0.92, 1.06)
        foot.append(Vector((-0.45 + 0.92 * c * k, 0.02 + 0.62 * s * k, LOW)))
        belt.append(Vector((-0.45 + 0.84 * c * k, 0.02 + 0.56 * s * k, 0.42 + 0.10 * c + r.uniform(-0.05, 0.05))))
        crown.append(Vector((-0.40 + 0.50 * c * k, 0.06 + 0.33 * s * k, 0.66 + 0.12 * c)))
    mid = (-0.45, 0, 0.1)
    for i in range(n):
        j = (i + 1) % n
        m.quad('kamien', foot[i], foot[j], belt[j], belt[i], mid)
        up = (belt[i] + belt[j]).y > 0.1 or i == 3
        m.quad('mech' if up else 'kamien', belt[i], belt[j], crown[j], crown[i], mid)
    for i in range(1, n - 1):
        m.tri('mech', crown[0], crown[i], crown[i + 1], (0, 0, 1))
    slab(m, 0.98, -0.38, 0.58, 0.38, 0.13, 0.6, (0.06, -0.06))
    slab(m, 1.98, -0.16, 0.42, 0.36, 0.09, 1.9, (-0.08, 0.05), 4)
    bunch(m, -1.62, 0.10, 5, 0.70, 0.36, 0.21, 0)
    bunch(m, 0.72, 0.24, 9, 1.08, 0.48, 0.23, 0, 0.62)
    bunch(m, 1.95, 0.24, 4, 0.52, 0.26, 0.19, 0)
    return m


MODELS = (hedge_02, hedge_03, tuft_01, tuft_02, tuft_03)
LIMIT = {'city_hedge': (170, 4), 'city_edge_': (110, 3)}


def material(part):
    hx, _ = COLORS[part]
    mt = bpy.data.materials.get(part) or bpy.data.materials.new(part)
    p = mt.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*srgb(hx), 1)
    p.inputs['Roughness'].default_value = 0.92
    return mt


def export(m):
    bpy.ops.object.select_all(action='DESELECT')
    root = bpy.data.objects.new(m.name, None)
    bpy.context.collection.objects.link(root)
    objs = [root]
    tris, pts = 0, []
    for part, faces in m.geo.items():
        name = f'{m.prefix}_{part}__{COLORS[part][1]}'
        idx, vs, fs = {}, [], []
        for f in faces:
            q = []
            for v in f:
                key = tuple(round(c, 4) for c in v)
                if key not in idx:
                    idx[key] = len(vs)
                    vs.append(key)
                q.append(idx[key])
            assert len(set(q)) == 3 and (f[1] - f[0]).cross(f[2] - f[0]).length > 1e-4, (name, f)
            fs.append(q)
        me = bpy.data.meshes.new(name)
        me.from_pydata(vs, [], fs)
        me.materials.append(material(part))
        ob = bpy.data.objects.new(name, me)
        ob.parent = root
        bpy.context.collection.objects.link(ob)
        objs.append(ob)
        tris += len(fs)
        pts += vs
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{VER}_{m.name}.glb'), use_selection=True, export_yup=True,
                              export_apply=True, export_texcoords=False)
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    lt = LIMIT[m.name[:10]]
    ok = tris <= lt[0] and len(m.geo) <= lt[1]
    print(f'{m.name}: {tris} tris / {len(m.geo)} meshes{"" if ok else "  OVER"}; box '
          f'{" x ".join(f"{h - l:.3f}" for l, h in zip(lo, hi))}; min {[round(v, 3) for v in lo]} max {[round(v, 3) for v in hi]}; '
          f'centre {[round((l + h) / 2, 3) for l, h in zip(lo, hi)]}; '
          + ', '.join(f'{p} {len(f)}' for p, f in m.geo.items()))
    for o in objs:                         # so the next model keeps its mesh names
        d = o.data
        bpy.data.objects.remove(o)
        if d:
            bpy.data.meshes.remove(d)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for fn in MODELS:
        export(fn())
