"""Mosty miasta (miasto.mosty v1): five different bridges of "Miasto Dwóch Brzegów", style C "Chłodny zmierzch".

One GLB, five root nodes (one per bridge), each a separate model with its own pivot:
  city_bridge_merchant_01  Most Kupiecki   44 x 18, three segmental stone arches, refuges with benches, two stalls
  city_bridge_royal_01     Most Królewski  56 x 14, rises from the island (4) to the high bank (14), guardian statues,
                                           banners, ends in stairs + side ramps on the island
  city_bridge_castle_01    Most Zamkowy    66 x 12, tall viaduct of slender pointed arches, battlements, gatehouse with
                                           two turrets on the high bank
  city_bridge_mill_01      Most Młyński    72 x 16, timber deck on stone piers, undershot water wheel, sluice gate
  city_bridge_mage_01      Most Maga       66 x 7, slender rising footbridge to the Mage Rock, blue runes, magic lamps

Local frame of every bridge (Blender): +X = east (along the bridge, west end at -L/2), +Y = north (upstream, the
river flows to -Y), Z up, origin at the bridge centre on the water surface (water = 0). Exported Y-up (glTF), 1 unit
= 1 stud. Mesh names `<bridge>_<part>__<RobloxMaterial>`, one material per mesh. Light markers are empties named
`<bridge>_light_NN` (PointLight position; colour and range in WPISY.md).

The render scene (render_* objects, not exported) puts the five bridges on one river, each with its own banks.

python3 art/zespol/miasto/mosty/build.py [--out DIR] [--render 1,2,3,4] [--samples 32] [--res 100] [--version v01]
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


OUT = arg('--out', HERE)
SHOTS = [s for s in arg('--render', '').split(',') if s]
SAMPLES = int(arg('--samples', '32'))
RES = int(arg('--res', '100'))
VERSION = arg('--version', 'v02')
ONLY = arg('--only', '')

# ------------------------------------------------------------------------------------------------ scene, materials


def clear():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights,
                 bpy.data.worlds):
        for x in list(coll):
            coll.remove(x)


def lin(hexc):
    h = hexc.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


MAT = {}
RBX = {}


def mat(name, hexc, rbx, rough=0.85, metal=0.0, emit=None, estr=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*lin(hexc), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1)
        b.inputs['Emission Strength'].default_value = estr
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    m.diffuse_color = (*lin(emit or hexc), 1)
    MAT[name] = m
    RBX[name] = rbx
    return m


WARM = '#FFB35C'
RUNE = '#7FB8FF'


def materials():
    mat('stone_a', '#8E8C88', 'Slate', 0.9)
    mat('stone_b', '#A7A49D', 'Slate', 0.88)
    mat('stone_c', '#7B7975', 'Slate', 0.9)
    mat('stone_dark', '#5E5C59', 'Slate', 0.92)
    mat('stone_v', '#767470', 'Slate', 0.9)       # voussoirs: one tone darker than the wall ashlar
    mat('stone_v2', '#6A6864', 'Slate', 0.9)
    mat('joint', '#4A4846', 'Slate', 0.95)        # mortar / joints between setts and slabs
    mat('soot', '#2A2725', 'Slate', 0.95)
    mat('cob_a', '#86827C', 'Cobblestone', 0.9)
    mat('cob_b', '#74706B', 'Cobblestone', 0.9)
    mat('cob_c', '#625F5B', 'Cobblestone', 0.92)
    mat('stone_wet', '#45474A', 'Slate', 0.6)
    mat('moss', '#3F6136', 'Grass', 0.95)
    mat('pave_a', '#7E7B76', 'Cobblestone', 0.9)
    mat('pave_b', '#6C6965', 'Cobblestone', 0.92)
    mat('statue', '#9E9B94', 'Limestone', 0.9)
    mat('wood', '#3B2A1F', 'Wood', 0.8)
    mat('wood_b', '#4A3628', 'WoodPlanks', 0.85)
    mat('wood_c', '#33261C', 'WoodPlanks', 0.85)
    mat('wood_old', '#5A4A3A', 'Wood', 0.9)
    mat('plank_a', '#6A5440', 'WoodPlanks', 0.85)
    mat('plank_b', '#4E3A2A', 'WoodPlanks', 0.85)
    mat('plank_c', '#36281D', 'WoodPlanks', 0.88)
    mat('paddle_wet', '#1E1610', 'Wood', 0.7)     # lower (outer) part of the paddles: two tones darker
    mat('paddle_dry', '#4A3628', 'Wood', 0.85)    # upper (inner) part: one tone lighter
    mat('daszek_kola', '#4E3E30', 'WoodPlanks', 0.9)   # shingle roof over the wheel (not an interior roof)
    mat('metal', '#1E1E22', 'SmoothPlastic', 0.45, 0.6)
    mat('gold', '#C9A050', 'SmoothPlastic', 0.35, 1.0)
    mat('cloth', '#1E2A44', 'Fabric', 0.9)
    mat('cloth_b', '#4B3A35', 'Fabric', 0.9)
    mat('canvas', '#B9AF98', 'Fabric', 0.95)
    mat('slate', '#343B47', 'Slate', 0.6)
    mat('slate_strip', '#252A33', 'Slate', 0.6)
    mat('apple', '#B5524A', 'SmoothPlastic', 0.6)
    mat('grain', '#D9B44A', 'SmoothPlastic', 0.8)
    mat('sack', '#A79E86', 'Fabric', 0.95)
    mat('lantern', WARM, 'Neon', 0.5, emit=WARM, estr=3.2)
    mat('slit', '#0E1220', 'SmoothPlastic', 0.6)
    mat('rune', RUNE, 'Neon', 0.3, emit=RUNE, estr=0.55)      # low, so the render shows #7FB8FF, not white
    mat('crystal', RUNE, 'Neon', 0.2, emit=RUNE, estr=0.8)


# ------------------------------------------------------------------------------------------------ mesh builder


class Mesh:
    """One Blender object built from bmesh pieces; every face carries a material by name."""

    def __init__(self, name, origin=(0, 0, 0)):
        self.name, self.origin = name, Vector(origin)
        self.bm = bmesh.new()
        self.slots = []

    def mi(self, m):
        if m not in self.slots:
            self.slots.append(m)
        return self.slots.index(m)

    def face(self, pts, m):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.mi(m)
        return f

    def paint(self, verts, m):
        i = self.mi(m)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = i

    # surface of revolution: rings = [(r, z)] bottom to top (or a closed cross-section loop), CCW in (r, z) = outward
    def loft(self, rings, sides, m, center=(0, 0), a0=0.0, a1=None, closed=False, jitter=None, cap_top=False,
             cap_bottom=False, ends=False):
        full = a1 is None
        span = 2 * math.pi if full else (a1 - a0)
        n = sides if full else sides + 1
        cx, cy = center
        grid = []
        for k, ring in enumerate(rings):
            r, z = ring[0], ring[1]
            row = []
            for j in range(n):
                a = a0 + span * j / sides
                rr, zz = r, z
                if jitter:
                    dr, dz = jitter(k, j)
                    rr, zz = r + dr, z + dz
                row.append(self.bm.verts.new((cx + rr * math.cos(a), cy + rr * math.sin(a), zz)))
            grid.append(row)
        kk = len(rings) if closed else len(rings) - 1
        segs = sides
        for k in range(kk):
            lo, hi = grid[k], grid[(k + 1) % len(rings)]
            for j in range(segs):
                j2 = (j + 1) % n if full else j + 1
                f = self.bm.faces.new((lo[j], lo[j2], hi[j2], hi[j]))
                f.material_index = self.mi(m(k, j) if callable(m) else m)
        mm = m(0, 0) if callable(m) else m
        if cap_top and full:
            self.bm.faces.new(grid[-1]).material_index = self.mi(mm)
        if cap_bottom and full:
            self.bm.faces.new(list(reversed(grid[0]))).material_index = self.mi(mm)
        if ends and not full:
            self.bm.faces.new([row[0] for row in grid]).material_index = self.mi(mm)
            self.bm.faces.new([row[-1] for row in reversed(grid)]).material_index = self.mi(mm)
        return grid

    def box(self, c, size, m, rot=None):
        M = Matrix.Translation(c) @ (rot.to_4x4() if rot is not None else Matrix.Identity(4)) @ \
            Matrix.Diagonal((size[0], size[1], size[2], 1))
        g = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        self.paint(g['verts'], m)
        return g['verts']

    def cyl(self, M, r1, r2, depth, segs, m, cap=True):
        """Cylinder/cone along local Z of matrix M, centred."""
        g = bmesh.ops.create_cone(self.bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2,
                                  depth=depth, matrix=M)
        self.paint(g['verts'], m)
        return g['verts']

    def ico(self, M, m, sub=1, jit=0.18, seed=0):
        g = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=1.0, matrix=Matrix.Identity(4))
        rr = random.Random(seed)
        for v in g['verts']:
            v.co = M @ (v.co * (1 + rr.uniform(-jit, jit)))
        self.paint(g['verts'], m)
        return g['verts']

    def prism(self, outline, depth, M, m_front, m_side=None):
        """Outline [(x, z)] CCW seen from -Y, extruded along local Y from -d/2 (front) to +d/2."""
        m_side = m_side or m_front
        d = depth / 2
        fr = [self.bm.verts.new(M @ Vector((x, -d, z))) for x, z in outline]
        bk = [self.bm.verts.new(M @ Vector((x, d, z))) for x, z in outline]
        self.bm.faces.new(fr).material_index = self.mi(m_front)
        self.bm.faces.new(list(reversed(bk))).material_index = self.mi(m_side)
        n = len(outline)
        for k in range(n):
            k2 = (k + 1) % n
            self.bm.faces.new((fr[k], bk[k], bk[k2], fr[k2])).material_index = self.mi(m_side)

    def crystal(self, base, axis, h, r, m, sides=6, twist=0.0):
        """Hexagonal crystal: prism of height h*0.72 with a pointed tip, growing from `base` along `axis`."""
        axis = Vector(axis).normalized()
        q = Vector((0, 0, 1)).rotation_difference(axis)
        M = Matrix.Translation(base) @ q.to_matrix().to_4x4() @ Matrix.Rotation(twist, 4, 'Z')
        body = h * 0.72
        lo = [self.bm.verts.new(M @ Vector((r * math.cos(a), r * math.sin(a), -0.6)))
              for a in (2 * math.pi * i / sides for i in range(sides))]
        hi = [self.bm.verts.new(M @ Vector((r * 0.92 * math.cos(a), r * 0.92 * math.sin(a), body)))
              for a in (2 * math.pi * i / sides for i in range(sides))]
        tip = self.bm.verts.new(M @ Vector((0, 0, h)))
        i = self.mi(m)
        for k in range(sides):
            k2 = (k + 1) % sides
            self.bm.faces.new((lo[k], lo[k2], hi[k2], hi[k])).material_index = i
            self.bm.faces.new((hi[k], hi[k2], tip)).material_index = i

    def build(self, shift=(0, 0, 0), export=True):
        """Split by material: one child mesh per material (= one Roblox MeshPart with one material), all parented
        to an empty named after the group whose location is the pivot (origin + shift)."""
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=0.0005)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        for v in self.bm.verts:
            v.co -= self.origin
        root = bpy.data.objects.new(self.name, None)
        root.empty_display_size = 1.0
        root.location = self.origin + Vector(shift)
        bpy.context.scene.collection.objects.link(root)
        parts = []
        for i, s in enumerate(self.slots):
            bm2 = self.bm.copy()
            bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.material_index != i], context='FACES_ONLY')
            bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if not v.link_faces], context='VERTS')
            if not bm2.faces:
                bm2.free()
                continue
            for f in bm2.faces:
                f.material_index = 0
            name = f'{self.name}_{s}__{RBX[s]}' if export else f'{self.name}_{s}'
            me = bpy.data.meshes.new(name)
            bm2.to_mesh(me)
            bm2.free()
            me.materials.append(MAT[s])
            for p in me.polygons:
                p.use_smooth = False
            ob = bpy.data.objects.new(name, me)
            ob.parent = root
            bpy.context.scene.collection.objects.link(ob)
            parts.append(ob)
        self.bm.free()
        root['parts'] = len(parts)
        return root



# ------------------------------------------------------------------------------------------------ geometry helpers

V = Vector


def hexa(o, quad_xz, y0, y1, m):
    """Hexahedron from a quad in the XZ plane, extruded from y0 to y1."""
    a = [o.bm.verts.new((x, y0, z)) for x, z in quad_xz]
    b = [o.bm.verts.new((x, y1, z)) for x, z in quad_xz]
    i = o.mi(m)
    o.bm.faces.new(a).material_index = i
    o.bm.faces.new(list(reversed(b))).material_index = i
    for k in range(4):
        k2 = (k + 1) % 4
        o.bm.faces.new((a[k], b[k], b[k2], a[k2])).material_index = i


def hexa8(o, pts, m):
    """Hexahedron from 8 points: bottom 4 then top 4 (same winding)."""
    vs = [o.bm.verts.new(p) for p in pts]
    i = o.mi(m)
    o.bm.faces.new(vs[:4]).material_index = i
    o.bm.faces.new(list(reversed(vs[4:]))).material_index = i
    for k in range(4):
        k2 = (k + 1) % 4
        o.bm.faces.new((vs[k], vs[k2], vs[4 + k2], vs[4 + k])).material_index = i


def slope_box(o, x0, x1, y0, y1, zb0, zb1, zt0, zt1, m):
    """Box between x0 and x1 whose bottom goes zb0->zb1 and top zt0->zt1 (follows a sloped deck)."""
    hexa8(o, [(x0, y0, zb0), (x1, y0, zb1), (x1, y1, zb1), (x0, y1, zb0),
              (x0, y0, zt0), (x1, y0, zt1), (x1, y1, zt1), (x0, y1, zt0)], m)


def vprism(o, pts, z0, z1, m_side, m_top=None, m_bot=None):
    """Vertical prism from a plan polygon [(x, y)]."""
    m_top = m_top or m_side
    m_bot = m_bot or m_side
    lo = [o.bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [o.bm.verts.new((x, y, z1)) for x, y in pts]
    o.bm.faces.new(list(reversed(lo))).material_index = o.mi(m_bot)
    o.bm.faces.new(hi).material_index = o.mi(m_top)
    n = len(pts)
    for k in range(n):
        k2 = (k + 1) % n
        o.bm.faces.new((lo[k], lo[k2], hi[k2], hi[k])).material_index = o.mi(m_side)


def sweep(o, path, prof, mats, caps=True):
    """Sweep a closed profile [(s, u)] along a polyline path [(x, y, z)]; s = offset along the horizontal left normal,
    u = up. mats: one material or one per profile edge. Mitred corners."""
    n = len(path)
    P = [V(p) for p in path]
    rings = []
    for i in range(n):
        if i == 0:
            t = P[1] - P[0]
            t.z = 0
            t.normalize()
            nrm, sc = V((-t.y, t.x, 0)), 1.0
        elif i == n - 1:
            t = P[i] - P[i - 1]
            t.z = 0
            t.normalize()
            nrm, sc = V((-t.y, t.x, 0)), 1.0
        else:
            t1 = P[i] - P[i - 1]
            t1.z = 0
            t1.normalize()
            t2 = P[i + 1] - P[i]
            t2.z = 0
            t2.normalize()
            t = t1 + t2
            if t.length < 1e-6:
                t = t1
            t.normalize()
            nrm = V((-t.y, t.x, 0))
            sc = 1.0 / max(nrm.dot(V((-t1.y, t1.x, 0))), 0.35)
        rings.append([o.bm.verts.new(P[i] + nrm * (s * sc) + V((0, 0, u))) for s, u in prof])
    m = len(prof)
    for i in range(n - 1):
        for k in range(m):
            k2 = (k + 1) % m
            f = o.bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]))
            f.material_index = o.mi(mats[k] if isinstance(mats, (list, tuple)) else mats)
    if caps:
        mm = mats[0] if isinstance(mats, (list, tuple)) else mats
        o.bm.faces.new(list(reversed(rings[0]))).material_index = o.mi(mm)
        o.bm.faces.new(rings[-1]).material_index = o.mi(mm)


def pl(pts):
    """Piecewise linear function through [(x, z)]."""
    def f(x):
        if x <= pts[0][0]:
            return pts[0][1]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            if x <= x1:
                return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        return pts[-1][1]
    return f


def arch_curve(xa, xb, zs, kind, k, n):
    """Intrados from (xa, zs) over the top to (xb, zs), n segments. round: elliptic with rise k*r; pointed: two arcs
    of radius k*width."""
    w = xb - xa
    r = w / 2
    cx = (xa + xb) / 2
    pts = []
    if kind == 'round':
        for i in range(n + 1):
            t = math.pi * (1 - i / n)
            pts.append((cx + r * math.cos(t), zs + k * r * math.sin(t)))
    else:
        R = k * w
        aa = math.acos((r - R) / R)
        h = n // 2
        for i in range(h + 1):
            a = math.pi - (math.pi - aa) * i / h
            pts.append((xa + R + R * math.cos(a), zs + R * math.sin(a)))
        for i in range(h - 1, -1, -1):
            a = math.pi - (math.pi - aa) * i / h
            pts.append((xb - R - R * math.cos(a), zs + R * math.sin(a)))
    return pts


def pointed_apex(w, k):
    R = k * w
    r = w / 2
    return math.sqrt(max(R * R - (R - r) ** 2, 0.01))


def curve_normals(pts):
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, tz) or 1
        out.append((-tz / L, tx / L))
    return out


def seg_dist(px, pz, a, b):
    ax, az = a
    bx, bz = b
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz or 1e-9
    t = max(0, min(1, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - ax - t * dx, pz - az - t * dz)


class Span:
    def __init__(self, xa, xb, zs, kind='round', k=1.0, n=11, vw=1.0):
        self.xa, self.xb, self.zs, self.kind, self.k, self.vw = xa, xb, zs, kind, k, vw
        self.pts = arch_curve(xa, xb, zs, kind, k, n)

    def crown(self):
        return max(z for _, z in self.pts)

    def inside(self, x, z, pad):
        """True if (x, z) is in the opening or within `pad` of the intrados."""
        if self.xa < x < self.xb:
            for (x0, z0), (x1, z1) in zip(self.pts, self.pts[1:]):
                if min(x0, x1) <= x <= max(x0, x1) and x1 != x0:
                    zc = z0 + (z1 - z0) * (x - x0) / (x1 - x0)
                    if z < zc:
                        return True
            if z < self.zs:
                return True
        if z < self.zs and self.xa - pad < x < self.xb + pad:
            return True
        for a, b in zip(self.pts, self.pts[1:]):
            if seg_dist(x, z, a, b) < pad:
                return True
        return False


def body(o, x0, x1, top, spans, W, zb=-3.0, step=2.0, m_face='stone_dark', m_top='pave_a', m_soffit='stone_c',
         m_end='stone_c', y0=None, y1=None):
    """Bridge body: one outline (deck line on top, arch openings below) extruded across the width."""
    y0 = -W / 2 if y0 is None else y0
    y1 = W / 2 if y1 is None else y1
    outline, tags = [], []
    outline.append((x0, zb))
    tags.append('bottom')
    for s in sorted(spans, key=lambda s: s.xa):
        outline.append((s.xa, zb))
        tags.append('soffit')
        for p in s.pts[:-1]:
            outline.append(p)
            tags.append('soffit')
        outline.append(s.pts[-1])
        tags.append('soffit')
        outline.append((s.xb, zb))
        tags.append('bottom')
    outline.append((x1, zb))
    tags.append('end')
    xs = [x1]
    x = x1 - step
    while x > x0 + 0.01:
        xs.append(x)
        x -= step
    xs.append(x0)
    for x in xs:
        outline.append((x, top(x)))
        tags.append('top')
    tags[-1] = 'end'
    # remove duplicates
    clean, ctags = [], []
    for p, t in zip(outline, tags):
        if clean and abs(clean[-1][0] - p[0]) < 1e-4 and abs(clean[-1][1] - p[1]) < 1e-4:
            ctags[-1] = t
            continue
        clean.append(p)
        ctags.append(t)
    a = [o.bm.verts.new((x, y0, z)) for x, z in clean]
    b = [o.bm.verts.new((x, y1, z)) for x, z in clean]
    o.bm.faces.new(a).material_index = o.mi(m_face)
    o.bm.faces.new(list(reversed(b))).material_index = o.mi(m_face)
    mm = {'top': m_top, 'soffit': m_soffit, 'bottom': m_soffit, 'end': m_end}
    n = len(clean)
    for k in range(n):
        k2 = (k + 1) % n
        o.bm.faces.new((a[k], a[k2], b[k2], b[k])).material_index = o.mi(mm[ctags[k]])


def voussoirs(o, span, y_face, sign, depth=0.5, out=0.16, key=1.35, tones=('stone_v', 'stone_v2'), m_key='stone_v2'):
    """Ring of separate wedge stones on one face (sign = +1 for the +Y face), one tone darker than the ashlar."""
    pts = span.pts
    nr = curve_normals(pts)
    nseg = len(pts) - 1
    mid = nseg // 2
    for i in range(nseg):
        g = 0.06
        p0 = V((pts[i][0], pts[i][1]))
        p1 = V((pts[i + 1][0], pts[i + 1][1]))
        q0 = p0.lerp(p1, g)
        q1 = p1.lerp(p0, g)
        n0 = V(nr[i])
        n1 = V(nr[i + 1])
        d = span.vw * (key if (i == mid and nseg % 2 == 1) else 1.0)
        quad = [(q0.x, q0.y), (q1.x, q1.y), (q1.x + n1.x * d, q1.y + n1.y * d), (q0.x + n0.x * d, q0.y + n0.y * d)]
        m = m_key if (i == mid and nseg % 2 == 1) else tones[i % len(tones)]
        hexa(o, quad, y_face - sign * depth, y_face + sign * out, m)


def face_blocks(o, rr, y_face, sign, ok, x0, x1, z0, z1, bw=2.7, bh=1.5, tones=None, depth=0.11, skip=0.0):
    """Ashlar blocks on a face y = y_face (sign +1 = +Y face), courses about 1.5 tall in two Slate tones.
    ok(x, z) -> bool tells where blocks may go."""
    tones = tones or [('stone_b', 0.5), ('stone_a', 0.5)]
    z = z0
    row = 0
    while z + bh * 0.6 < z1:
        h = min(bh, z1 - z)
        x = x0 - (bw * 0.5 if row % 2 else 0.0)
        while x < x1:
            w = bw * rr.uniform(0.7, 1.3)
            xa, xb = max(x, x0), min(x + w, x1)
            if xb - xa > 0.5 and rr.random() >= skip:
                g = 0.07
                cs = [(xa + g, z + g), (xb - g, z + g), (xb - g, z + h - g), (xa + g, z + h - g),
                      ((xa + xb) / 2, z + h / 2)]
                if all(ok(cx, cz) for cx, cz in cs):
                    m = pick(rr, tones)
                    d = depth * rr.uniform(0.6, 1.3)
                    hexa(o, [(xa + g, z + g), (xb - g, z + g), (xb - g, z + h - g), (xa + g, z + h - g)],
                         y_face - sign * 0.05, y_face + sign * d, m)
            x += w
        z += bh
        row += 1


def pick(rr, table):
    x = rr.random()
    for m, p in table:
        x -= p
        if x <= 0:
            return m
    return table[-1][0]


def lantern_head(o, p, s=1.0, glass='lantern'):
    """Lantern: base plate, glowing glass, pyramid cap, ring."""
    o.cyl(Matrix.Translation(p + V((0, 0, 0.06 * s))), 0.42 * s, 0.42 * s, 0.12 * s, 4, 'metal')
    o.cyl(Matrix.Translation(p + V((0, 0, 0.55 * s))) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.36 * s, 0.44 * s,
          0.86 * s, 4, glass)
    o.cyl(Matrix.Translation(p + V((0, 0, 1.18 * s))) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.62 * s, 0.06 * s,
          0.5 * s, 4, 'metal')
    o.cyl(Matrix.Translation(p + V((0, 0, 1.5 * s))), 0.1 * s, 0.1 * s, 0.2 * s, 4, 'metal')


def lamp_post(o, x, y, z, h=5.2, base='stone_dark'):
    o.box((x, y, z + 0.3), (0.9, 0.9, 0.6), base)
    o.cyl(Matrix.Translation((x, y, z + 0.6 + h / 2)), 0.15, 0.11, h, 6, 'metal')
    o.cyl(Matrix.Translation((x, y, z + 0.85)), 0.28, 0.28, 0.5, 6, 'metal')
    lantern_head(o, V((x, y, z + 0.6 + h)))
    return V((x, y, z + 0.6 + h + 0.55))


def bracket_lantern(o, x, y, z, dirx, diry):
    """Iron arm out of a wall at (x, y, z) pointing (dirx, diry), hanging lantern at its end."""
    L = 1.1
    ex, ey = x + dirx * L, y + diry * L
    o.box(((x + ex) / 2, (y + ey) / 2, z), (abs(ex - x) + 0.14, abs(ey - y) + 0.14, 0.14), 'metal')
    o.box((ex, ey, z - 0.3), (0.06, 0.06, 0.6), 'metal')
    lantern_head(o, V((ex, ey, z - 1.75)), 0.85)
    return V((ex, ey, z - 1.25))


def diamond(o, c, axis, size, depth, m):
    """Flat diamond plate centred at c, facing along axis 'x' or 'y' (sign in depth)."""
    s = size / 2
    if axis == 'y':
        pts = [(c[0] - s, c[2]), (c[0], c[2] - s), (c[0] + s, c[2]), (c[0], c[2] + s)]
        hexa(o, pts, c[1], c[1] + depth, m)
    else:
        lo = [V((c[0], c[1] - s, c[2])), V((c[0], c[1], c[2] - s)), V((c[0], c[1] + s, c[2])), V((c[0], c[1], c[2] + s))]
        hi = [p + V((depth, 0, 0)) for p in lo]
        hexa8(o, [*lo, *hi], m)


def banner(o, x, y, z_top, w, h, face, emblem=True):
    """Hanging banner: navy swallowtail cloth with a gold sun-diamond; face = 'x' or 'y' (normal axis)."""
    out = [(-w / 2, 0), (-w / 2, -h), (0, -h + 0.9), (w / 2, -h), (w / 2, 0)]
    t = 0.08
    if face == 'y':
        M = Matrix.Translation((x, y, z_top)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    else:
        M = Matrix.Translation((x, y, z_top)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')
    lo = [o.bm.verts.new(M @ V((px, py, -t))) for px, py in out]
    hi = [o.bm.verts.new(M @ V((px, py, t))) for px, py in out]
    i = o.mi('cloth')
    o.bm.faces.new(lo).material_index = i
    o.bm.faces.new(list(reversed(hi))).material_index = i
    for k in range(5):
        k2 = (k + 1) % 5
        o.bm.faces.new((lo[k], lo[k2], hi[k2], hi[k])).material_index = i
    # gold rod on top
    o.cyl(M @ Matrix.Translation((0, 0.1, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), 0.09, 0.09, w + 0.6, 5, 'gold')
    if emblem:
        for sgn in (-1, 1):
            s = w * 0.22
            cz = -h * 0.42
            pts = [(-s, cz), (0, cz - s * 1.3), (s, cz), (0, cz + s * 1.3)]
            lo2 = [o.bm.verts.new(M @ V((px, py, sgn * t))) for px, py in pts]
            hi2 = [o.bm.verts.new(M @ V((px, py, sgn * (t + 0.05)))) for px, py in pts]
            j = o.mi('gold')
            o.bm.faces.new(lo2).material_index = j
            o.bm.faces.new(list(reversed(hi2))).material_index = j
            for k in range(4):
                k2 = (k + 1) % 4
                o.bm.faces.new((lo2[k], lo2[k2], hi2[k2], hi2[k])).material_index = j
        # gold fringe band
        o.box(M @ V((0, -0.35, 0)), (w + 0.05, 0.2, 2 * t + 0.04), 'gold')


def bench(o, x, y, z, along='x', L=2.6):
    sx, sy = (L, 0.8) if along == 'x' else (0.8, L)
    for k in (-1, 1):
        if along == 'x':
            o.box((x + k * (L / 2 - 0.35), y, z + 0.3), (0.45, 0.7, 0.6), 'stone_dark')
        else:
            o.box((x, y + k * (L / 2 - 0.35), z + 0.3), (0.7, 0.45, 0.6), 'stone_dark')
    o.box((x, y, z + 0.7), (sx, sy, 0.2), 'wood')


def wet_band(o, pts, z0=-0.6, z1=0.9, grow=0.06):
    """Dark wet stone ring around a plan polygon near the waterline."""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    g = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        L = math.hypot(dx, dy) or 1
        g.append((x + dx / L * grow, y + dy / L * grow))
    vprism(o, g, z0, z1, 'stone_wet')


def grow_pts(pts, grow):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    out = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        L = math.hypot(dx, dy) or 1
        out.append((x + dx / L * grow, y + dy / L * grow))
    return out


def coursed(o, pts, z0, z1, h=1.5, tones=('stone_a', 'stone_c'), joint=0.09, grow=0.06, m_core='joint', top=None):
    """Pier / buttress of coursed stone: a mortar core and courses about 1.5 tall in two tones, with recessed
    joints between them."""
    vprism(o, pts, z0, z1, m_core, top or m_core)
    g = grow_pts(pts, grow)
    z, k = z0, 0
    while z < z1 - 0.2:
        zt = min(z + h, z1)
        vprism(o, g, z + (joint / 2 if k else 0), zt - (joint / 2 if zt < z1 else 0), tones[k % len(tones)],
               top if zt >= z1 and top else tones[k % len(tones)])
        z += h
        k += 1


def rect(cx, cy, sx, sy):
    return [(cx - sx / 2, cy - sy / 2), (cx + sx / 2, cy - sy / 2), (cx + sx / 2, cy + sy / 2), (cx - sx / 2, cy + sy / 2)]


def moss_band(o, rr, pts, z0=0.5, z1=1.3, grow=0.14, tongues=4, tmax=2.0):
    """Moss (Grass) on the lowest 1-2 studs of a pier by the water: a band and a few tongues reaching higher."""
    g = grow_pts(pts, grow)
    vprism(o, g, z0, z1, 'moss')
    n = len(g)
    for k in range(tongues):
        i = rr.randrange(n)
        a, b = V((*g[i], 0)), V((*g[(i + 1) % n], 0))
        t = rr.uniform(0.2, 0.8)
        p = a.lerp(b, t)
        d = (b - a)
        if d.length < 0.6:
            continue
        d.normalize()
        w = rr.uniform(0.5, 1.1)
        hh = rr.uniform(0.4, tmax - z1 + 0.3)
        q0, q1 = p - d * w / 2, p + d * w / 2
        nrm = V((d.y, -d.x, 0)) * 0.04
        hexa8(o, [(q0.x - nrm.x, q0.y - nrm.y, z1 - 0.05), (q1.x - nrm.x, q1.y - nrm.y, z1 - 0.05),
                  (q1.x + nrm.x, q1.y + nrm.y, z1 - 0.05), (q0.x + nrm.x, q0.y + nrm.y, z1 - 0.05),
                  (q0.x - nrm.x, q0.y - nrm.y, z1 + hh * 0.7), (q1.x - nrm.x, q1.y - nrm.y, z1 + hh * 0.5),
                  (q1.x + nrm.x, q1.y + nrm.y, z1 + hh * 0.5), (q0.x + nrm.x, q0.y + nrm.y, z1 + hh)], 'moss')


def soot_y(o, x, y_face, sign, z0, z1, w=0.9):
    """Soot streak on a wall facing +-Y (sign = direction the face looks), widening upwards."""
    yy = y_face + sign * 0.03
    hexa8(o, [(x - w * 0.35, yy, z0), (x + w * 0.35, yy, z0), (x + w * 0.35, yy + sign * 0.03, z0),
              (x - w * 0.35, yy + sign * 0.03, z0), (x - w / 2, yy, z1), (x + w / 2, yy, z1),
              (x + w / 2, yy + sign * 0.03, z1), (x - w / 2, yy + sign * 0.03, z1)], 'soot')


def soot_cap(o, x, y, z, r=0.75):
    """Soot stain on the top of a pylon / pedestal under a lantern."""
    o.cyl(Matrix.Translation((x, y, z + 0.015)), r, r * 0.8, 0.03, 6, 'soot')


def tile(o, xa, xb, ya, yb, top, lift, m, bevel=0.0):
    """One sett / slab on a sloped deck: a raised top (bevelled when bevel > 0, no hidden bottom)."""
    za, zb = top(xa), top(xb)
    if bevel <= 0:
        o.face([(xa, ya, za + lift), (xb, ya, zb + lift), (xb, yb, zb + lift), (xa, yb, za + lift)], m)
        return
    ia, ib = xa + bevel, xb - bevel
    lo = [o.bm.verts.new(p) for p in ((xa, ya, za - 0.02), (xb, ya, zb - 0.02), (xb, yb, zb - 0.02), (xa, yb, za - 0.02))]
    zia, zib = top(ia) + lift, top(ib) + lift
    hi = [o.bm.verts.new(p) for p in ((ia, ya + bevel, zia), (ib, ya + bevel, zib), (ib, yb - bevel, zib),
                                      (ia, yb - bevel, zia))]
    i = o.mi(m)
    o.bm.faces.new(hi).material_index = i
    for k in range(4):
        k2 = (k + 1) % 4
        o.bm.faces.new((lo[k], lo[k2], hi[k2], hi[k])).material_index = i


class Ctx:
    """One bridge: main mesh + extra meshes, light markers, metadata for WPISY."""

    def __init__(self, name):
        self.name = name
        self.main = Mesh(name)
        self.extra = []
        self.lights = []   # (pos, colour hex, range, brightness)
        self.info = {}

    def light(self, p, col='#FFBA6E', rng=20, br=2.2):
        self.lights.append((V(p), col, rng, br))

    def build(self, at):
        root = bpy.data.objects.new(self.name, None)
        root.location = at
        bpy.context.scene.collection.objects.link(root)
        main = self.main.build()
        for c in list(main.children):
            c.parent = root
        bpy.data.objects.remove(main)
        for m in self.extra:
            ob = m.build()
            ob.parent = root
        for i, (p, col, rng, br) in enumerate(self.lights):
            e = bpy.data.objects.new(f'{self.name}_light_{i + 1:02d}', None)
            e.empty_display_size = 0.5
            e.location = p
            e['color'] = col
            e['range'] = rng
            e['brightness'] = br
            e.parent = root
            bpy.context.scene.collection.objects.link(e)
        root['lights'] = len(self.lights)
        self.root = root
        return root


def parapet_profile(t, h, cap=0.24, over=0.12, below=0.35):
    """Solid parapet, outer face at s=0 (left normal points out), inner face at s=-t."""
    return [(0, -below), (0, h - cap), (over, h - cap), (over, h), (-t - over, h), (-t - over, h - cap), (-t, h - cap),
            (-t, -below)]


PARAPET_MATS = ['stone_a', 'stone_b', 'stone_b', 'stone_b', 'stone_b', 'stone_b', 'stone_a', 'stone_a']


def side_path(xs, top, y, sign, dz=0.0):
    """Path along one edge; +Y edge runs +X (left normal = +Y), -Y edge runs -X (left normal = -Y)."""
    pts = [(x, y, top(x) + dz) for x in xs]
    return pts if sign > 0 else list(reversed(pts))


def samples(x0, x1, step, extra=()):
    xs = set([x0, x1] + list(extra))
    x = x0
    while x < x1:
        xs.add(round(x, 4))
        x += step
    return sorted(xs)



def deck_paving(o, rr, x0, x1, top, half, strip=1.2, band_step=3.2, m='pave_b'):
    """Paving pattern on a stone deck: a central strip of darker setts and transverse bands every few studs."""
    xs = samples(x0, x1, 2.0)
    sweep(o, [(x, 0.0, top(x)) for x in xs], [(-strip, -0.03), (strip, -0.03), (strip, 0.04), (-strip, 0.04)], m)
    x = x0 + band_step / 2
    while x < x1 - 0.3:
        a, b = x - 0.22, x + 0.22
        slope_box(o, a, b, -half, -strip, top(a) - 0.03, top(b) - 0.03, top(a) + 0.035, top(b) + 0.035, m)
        slope_box(o, a, b, strip, half, top(a) - 0.03, top(b) - 0.03, top(a) + 0.035, top(b) + 0.035, m)
        x += band_step


def flower_box(o, rr, x, y, z):
    o.box((x, y, z + 0.25), (1.6, 0.55, 0.5), 'wood')
    for k in range(3):
        o.ico(Matrix.Translation((x - 0.45 + k * 0.45, y + rr.uniform(-0.1, 0.1), z + 0.62)) @ Matrix.Scale(0.26, 4),
              'apple' if (k + int(x)) % 3 else 'grain', 0, 0.15, k)
    o.box((x, y, z + 0.52), (1.5, 0.45, 0.1), 'moss')


# ------------------------------------------------------------------------------------------------ 1. Most Kupiecki

def attic_profile(t=0.75, h=1.2, plinth=0.32, out=0.12, cap=0.16, ridge=0.2, below=0.35):
    """Full attic parapet: projecting plinth (cokół), plain body, overhanging coping with a gabled top (daszek).
    Outer face at s=0, inner at s=-t; total height h + ridge."""
    return [(out, -below), (out, plinth), (0, plinth + 0.08), (0, h - cap), (cap * 0.9, h - cap), (cap * 0.9, h),
            (-t / 2, h + ridge), (-t - cap * 0.9, h), (-t - cap * 0.9, h - cap), (-t, h - cap), (-t, plinth + 0.08),
            (-t - out, plinth), (-t - out, -below)]


ATTIC_MATS = ['stone_c', 'stone_c', 'stone_a', 'stone_b', 'stone_b', 'stone_b', 'stone_b', 'stone_b', 'stone_b',
              'stone_a', 'stone_c', 'stone_c', 'stone_c']


def crate(o, rr, x, y, z, s=1.0, goods=None):
    """Slatted crate (wood_c body, wood_b slats); goods: None, 'apple', 'grain'."""
    o.box((x, y, z + 0.45 * s), (1.0 * s, 0.9 * s, 0.9 * s), 'wood_c')
    for dz in (0.18, 0.72):
        o.box((x, y, z + dz * s), (1.06 * s, 0.96 * s, 0.14 * s), 'wood_b')
    if goods:
        o.box((x, y, z + 0.88 * s), (0.86 * s, 0.76 * s, 0.08 * s), goods if goods != 'apple' else 'apple')
        for j in range(2):
            o.ico(Matrix.Translation((x + rr.uniform(-0.3, 0.3) * s, y + rr.uniform(-0.25, 0.25) * s, z + 0.98 * s)) @
                  Matrix.Scale(0.17 * s, 4), goods, 0, 0.1, j)


def sack(o, rr, x, y, z, s=1.0):
    o.ico(Matrix.Translation((x, y, z + 0.42 * s)) @ Matrix.Diagonal((0.42 * s, 0.38 * s, 0.48 * s, 1)), 'sack', 1, 0.1,
          rr.randrange(99))
    o.cyl(Matrix.Translation((x, y, z + 0.92 * s)), 0.13 * s, 0.2 * s, 0.22 * s, 5, 'sack')


def merchant():
    B = Ctx('city_bridge_merchant_01')
    o = B.main
    rr = random.Random(101)
    L, W = 44.0, 18.0
    hw = W / 2
    X0, X1 = -L / 2, L / 2
    CH = 14.0   # channel half width (bulwark walls at +-14)

    def top(x):   # hump 4 -> 8 -> 3
        return 4.0 + (x - X0) / L * (3.0 - 4.0) + 4.5 * math.cos(math.pi * x / L) ** 2

    def ground(x):
        return -0.6 if abs(x) < CH else (4.0 if x < 0 else 3.0)

    spans = [Span(-CH, -9.5, 0.6, 'round', 1.0, 9, 0.95), Span(-6, 6, 0.6, 'round', 0.9, 13, 1.05),
             Span(9.5, CH, 0.6, 'round', 1.0, 9, 0.95)]
    piers = [(-9.5, -6.0), (6.0, 9.5)]
    body(o, X0, X1, top, spans, W, m_top='joint')
    for sgn in (-1, 1):
        yf = sgn * hw
        for s in spans:
            voussoirs(o, s, yf, sgn)
        bays = [(pa - 0.15, pb + 0.15) for pa, pb in piers]

        def ok(x, z, yf=yf, bays=bays):
            if z > top(x) - 0.95 or z < ground(x):
                return False
            for a, b in bays:
                if a - 0.1 < x < b + 0.1:
                    return False
            return not any(s.inside(x, z, s.vw * 1.36 + 0.14) for s in spans)
        face_blocks(o, rr, yf, sgn, ok, X0, X1, -0.6, 8.5)
        # string course under the attic
        xs = samples(X0, X1, 3.0)
        sweep(o, side_path(xs, top, yf, sgn, -0.95), [(-0.1, 0), (0.22, 0), (0.22, 0.3), (0.12, 0.42), (-0.1, 0.42)],
              'stone_b')
    # piers: cutwaters both sides carrying refuges (wykusze) at deck level
    for (pa, pb) in piers:
        xc = (pa + pb) / 2
        zt = top(xc)
        for sgn in (-1, 1):
            yf = sgn * hw
            cw = [(pa - 0.1, yf), (pa - 0.1, yf + sgn * 1.7), (xc, yf + sgn * 3.0), (pb + 0.1, yf + sgn * 1.7),
                  (pb + 0.1, yf)]
            if sgn < 0:
                cw = list(reversed(cw))
            coursed(o, cw, -3.0, 2.9, tones=('stone_a', 'stone_c'))
            wet_band(o, cw, -0.6, 0.6, 0.1)
            moss_band(o, rr, cw, 0.45, 1.25, tongues=2)
            # corbelled refuge: three stepped courses, then the bay wall up to the deck
            bay = [(pa - 0.35, yf), (pa - 0.35, yf + sgn * 2.0), (xc, yf + sgn * 3.55), (pb + 0.35, yf + sgn * 2.0),
                   (pb + 0.35, yf)]
            if sgn < 0:
                bay = list(reversed(bay))
            vprism(o, cw, 2.9, 3.3, 'stone_b')
            coursed(o, bay, 3.62, zt - 0.05, tones=('stone_b', 'stone_a'), grow=0.05, top='pave_b')
            vprism(o, bay, 3.3, 3.62, 'stone_b')
            # bay attic
            path = [(pa - 0.35, yf, zt), (pa - 0.35, yf + sgn * 2.0, zt), (xc, yf + sgn * 3.55, zt),
                    (pb + 0.35, yf + sgn * 2.0, zt), (pb + 0.35, yf, zt)]
            if sgn < 0:
                path = list(reversed(path))
            sweep(o, path, attic_profile(0.7), ATTIC_MATS)
            # bench and lamp post in the refuge; soot on the attic behind the lantern
            bench(o, xc, yf + sgn * 1.25, zt, 'x', 2.6)
            p = lamp_post(o, xc, yf + sgn * 2.45, zt, 4.6)
            B.light(p)
            soot_cap(o, xc, yf + sgn * 2.45, zt + 0.6, 0.55)
            o.box((xc, yf + sgn * 2.45, zt + 0.02), (1.5, 1.2, 0.04), 'soot')
            # moss on the corbel
            for k in range(2):
                o.box((xc + rr.uniform(-1.2, 1.2), yf + sgn * rr.uniform(1.0, 2.6), 2.95 + rr.uniform(0, 0.1)),
                      (rr.uniform(0.6, 1.2), rr.uniform(0.4, 0.8), 0.12), 'moss')
    # main attics (gaps at refuges) with pilasters on the road side
    for sgn in (-1, 1):
        yf = sgn * hw
        cuts = [(X0, piers[0][0] - 0.35), (piers[0][1] + 0.35, piers[1][0] - 0.35), (piers[1][1] + 0.35, X1)]
        for a, b in cuts:
            xs = samples(a, b, 3.0)
            sweep(o, side_path(xs, top, yf, sgn), attic_profile(0.75), ATTIC_MATS)
            x = a + 2.0
            while x < b - 1.0:
                if abs(x) > 3.3:     # not behind the stalls
                    z = top(x)
                    o.box((x, yf - sgn * 0.84, z + 0.6), (0.55, 0.2, 0.9), 'stone_a')
                x += 5.0
        # kerb along the attic foot
        xs = samples(X0 + 1.2, X1 - 1.2, 3.0)
        sweep(o, side_path(xs, top, yf - sgn * 0.75, sgn), [(-0.6, -0.05), (0, -0.05), (0, 0.1), (-0.6, 0.1)], 'pave_b')
    # end pylons: lanterns on the market (east) end, stone balls on the island end
    for sgn in (-1, 1):
        for ex in (X0 + 0.9, X1 - 0.9):
            zt = top(ex)
            y = sgn * (hw - 0.45)
            o.box((ex, y, zt + 1.1), (1.8, 1.8, 2.9), 'stone_a')
            o.box((ex, y, zt + 2.7), (2.1, 2.1, 0.35), 'stone_b')
            o.box((ex, y, zt - 0.4), (2.0, 2.0, 0.6), 'stone_c')
            diamond(o, (ex + (0.91 if ex > 0 else -0.91), y, zt + 1.3), 'x', 1.0, 0.06 if ex > 0 else -0.06, 'cloth')
            if ex > 0:
                lantern_head(o, V((ex, y, zt + 2.88)), 1.15)
                B.light((ex, y, zt + 3.6))
                soot_cap(o, ex, y, zt + 2.875, 0.85)
            else:
                o.ico(Matrix.Translation((ex, y, zt + 3.45)) @ Matrix.Scale(0.62, 4), 'stone_b', 0, 0.03, 3)
                o.box((ex, y, zt + 2.95), (0.8, 0.8, 0.2), 'stone_b')
    # roadway of setts (about 1.5) in three tones, running bond, on a dark joint bed
    hr = hw - 0.75 - 0.6
    x = X0 + 0.3
    row = 0
    while x < X1 - 0.5:
        xb = min(x + 1.5, X1 - 0.3)
        y = -hr - (0.75 if row % 2 else 0.0)
        while y < hr - 0.2:
            ya, yb = max(y, -hr), min(y + rr.uniform(1.3, 1.7), hr)
            if yb - ya > 0.5 and not (abs((x + xb) / 2) < 3.0 and abs((ya + yb) / 2) > hw - 4.0):
                tile(o, x + 0.06, xb - 0.06, ya + 0.06, yb - 0.06, top, 0.09,
                     pick(rr, [('cob_a', 0.36), ('cob_b', 0.38), ('cob_c', 0.26)]), 0.12)
            y = yb
        x = xb
        row += 1
    for sgn in (-1, 1):
        for fx in (-13.0, 13.0):
            flower_box(o, rr, fx, sgn * (hw - 0.38), top(fx) + 1.33)
    # two market stalls on the crown (one cloth, one food), against the attics
    for sgn, kind in ((1, 'cloth'), (-1, 'food')):
        stall(o, rr, 0.0, sgn * (hw - 0.75), sgn, top(0.0), kind)
    # stairs down to the water at the east end (downstream), along the bulwark wall
    for k in range(5):
        tk = 3.0 - 0.45 * (k + 1)
        y0 = -hw - 0.3 - k * 1.1
        o.box((CH - 1.1, y0 - 0.55, (tk - 1.6) / 2), (2.2, 1.1, tk + 1.6), 'stone_c')
    yl = -hw - 0.3 - 5 * 1.1
    o.box((CH - 1.6, yl - 1.5, (0.4 - 1.6) / 2), (3.2, 3.0, 2.0), 'stone_a')
    o.box((CH - 1.6, yl - 1.5, 0.44), (3.35, 3.15, 0.1), 'stone_b')
    o.cyl(Matrix.Translation((CH - 2.8, yl - 2.5, 0.95)), 0.25, 0.3, 1.1, 6, 'wood')
    B.info = dict(L=L, W=W, z_west=4.0, z_east=3.0, deck_max=round(top(0), 2), channel=2 * CH)
    return B


def stall(o, rr, x, y, sgn, z, kind):
    """Market stall against the attic; front faces the road (towards -sgn*Y). Awning at 7 over the deck."""
    w, d = 5.6, 3.0
    yb = y - sgn * 0.2
    yf = y - sgn * d
    ZA, ZB = 7.2, 6.3          # awning back / front heights over the deck
    for xx in (x - w / 2 + 0.2, x + w / 2 - 0.2):
        for yy, h in ((yb, ZA), (yf, ZB)):
            o.box((xx, yy, z + h / 2), (0.3, 0.3, h), 'wood')
        # knee braces under the awning
        for yy, h, s2 in ((yb, ZA, -sgn), (yf, ZB, sgn)):
            a = V((xx, yy, z + h - 1.3))
            bq = V((xx, yy + s2 * 0.9, z + h - 0.15))
            dd = bq - a
            rot = V((0, 0, 1)).rotation_difference(dd.normalized()).to_matrix()
            o.box((a + bq) / 2, (0.16, 0.16, dd.length), 'wood', rot)
    o.box((x, (yb + yf) / 2, z + ZA - 0.55), (0.2, d, 0.22), 'wood')
    o.box((x, yf + sgn * 0.35, z + 0.55), (w - 0.3, 0.9, 1.1), 'wood_b')
    o.box((x, yf + sgn * 0.35, z + 1.15), (w - 0.1, 1.1, 0.12), 'wood')
    # striped awning, sloped from the back (high) to the front (low), overhanging the front
    n = 6
    for k in range(n):
        x0 = x - w / 2 - 0.2 + (w + 0.4) * k / n
        x1 = x - w / 2 - 0.2 + (w + 0.4) * (k + 1) / n
        ya, yb2 = yb + sgn * 0.1, yf - sgn * 0.9
        za, zb = z + ZA + 0.1, z + ZB - 0.1
        m = 'cloth' if k % 2 == 0 else 'canvas'
        hexa8(o, [(x0, ya, za), (x1, ya, za), (x1, yb2, zb), (x0, yb2, zb),
                  (x0, ya, za + 0.1), (x1, ya, za + 0.1), (x1, yb2, zb + 0.1), (x0, yb2, zb + 0.1)], m)
        # scalloped valance
        hexa8(o, [(x0, yb2, zb - 0.6), (x1, yb2, zb - 0.6), (x1, yb2 + sgn * 0.06, zb - 0.6),
                  (x0, yb2 + sgn * 0.06, zb - 0.6), (x0, yb2, zb), (x1, yb2, zb), (x1, yb2 + sgn * 0.06, zb),
                  (x0, yb2 + sgn * 0.06, zb)], m)
    zc = z + 1.21
    # goods: crates and sacks around the stall on the deck
    xr, xl = x + w / 2 + 0.75, x - w / 2 - 0.75
    if kind == 'food':
        for k, xx in enumerate((x - 1.6, x, x + 1.6)):
            o.box((xx, yf + sgn * 0.35, zc + 0.2), (1.2, 0.8, 0.4), 'wood_c')
            for j in range(3):
                o.ico(Matrix.Translation((xx + rr.uniform(-0.4, 0.4), yf + sgn * (0.35 + rr.uniform(-0.2, 0.2)),
                                          zc + 0.5)) @ Matrix.Scale(0.22, 4), 'apple' if k != 1 else 'grain', 0, 0.1, j)
        o.cyl(Matrix.Translation((xr, yb - sgn * 0.7, z + 0.7)), 0.55, 0.55, 1.4, 8, 'wood_b')
        o.cyl(Matrix.Translation((xr, yb - sgn * 0.7, z + 1.4)), 0.5, 0.5, 0.06, 8, 'grain')
        crate(o, rr, xr, yb - sgn * 2.0, z, 1.0, 'apple')
        crate(o, rr, xl, yb - sgn * 0.6, z, 1.0)
        crate(o, rr, xl, yb - sgn * 0.6, z + 0.9, 0.9, 'grain')
        crate(o, rr, xl + 0.2, yb - sgn * 1.75, z, 0.85, 'apple')
        for k in range(3):
            sack(o, rr, x - 1.6 + k * 1.3, yb - sgn * 0.6, z, 1.0)
        sack(o, rr, xl - 0.4, yb - sgn * 2.7, z, 0.9)
    else:
        for k, (xx, m) in enumerate(((x - 1.7, 'cloth'), (x - 0.5, 'cloth_b'), (x + 0.6, 'canvas'),
                                     (x + 1.7, 'cloth_b'))):
            o.box((xx, yf + sgn * 0.35, zc + 0.12 + 0.05 * k), (0.95, 0.7, 0.24 + 0.1 * k), m)
        o.box((x, yb - sgn * 0.15, z + 3.2), (w - 0.6, 0.06, 2.4), 'cloth_b')   # hanging cloth at the back
        o.box((x, yb - sgn * 0.2, z + 4.5), (w - 0.6, 0.08, 0.1), 'wood')
        crate(o, rr, xr, yb - sgn * 0.7, z, 1.0)
        crate(o, rr, xr, yb - sgn * 0.7, z + 0.9, 0.85)
        crate(o, rr, xr - 0.1, yb - sgn * 1.9, z, 0.9)
        crate(o, rr, xl, yb - sgn * 0.7, z, 1.0)
        for k in range(2):
            sack(o, rr, xl - 0.2 + k * 0.1, yb - sgn * (1.8 + k * 0.9), z, 0.95)
        # bolts of cloth leaning on the crates
        for k, m in enumerate(('cloth', 'canvas', 'cloth_b')):
            o.cyl(Matrix.Translation((xr + 0.75, yb - sgn * (0.4 + k * 0.45), z + 0.9)) @ Matrix.Rotation(0.18, 4, 'X'),
                  0.2, 0.2, 1.8, 6, m)


# ------------------------------------------------------------------------------------------------ 2. Most Królewski

def lbox(o, M, c, size, m, rot=None):
    R = M.to_3x3()
    if rot is not None:
        R = R @ rot
    o.box(M @ V(c), size, m, R)


def guardian(o, x, y, z, face_sign, sc=1.0):
    """Stone guardian (about 5.4 * sc tall) on its plinth at z; looks towards -Y if face_sign < 0 else +Y."""
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(0.0 if face_sign < 0 else math.pi, 4, 'Z') @ \
        Matrix.Scale(sc, 4)
    S = 'statue'
    lbox(o, M, (0, 0, 0.25), (1.7, 1.7, 0.5), 'stone_b')
    o.cyl(M @ Matrix.Translation((0, 0, 1.7)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.95, 0.66, 2.4, 4, S)
    lbox(o, M, (0, 0, 2.98), (1.05, 0.85, 0.22), 'stone_dark')
    o.cyl(M @ Matrix.Translation((0, 0, 3.75)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.66, 0.92, 1.45, 4, S)
    for sx in (-1, 1):
        lbox(o, M, (sx * 0.78, 0, 4.35), (0.62, 0.86, 0.46), S, Matrix.Rotation(sx * -0.25, 3, 'Y'))
    lbox(o, M, (0, 0.02, 4.82), (0.5, 0.56, 0.62), S)
    lbox(o, M, (0, -0.29, 4.78), (0.36, 0.04, 0.08), 'slit')
    lbox(o, M, (0, 0.05, 5.22), (0.13, 0.7, 0.26), S)
    lbox(o, M, (0, 0.52, 2.6), (1.45, 0.2, 3.5), 'stone_c', Matrix.Rotation(0.06, 3, 'X'))   # cloak
    lbox(o, M, (0.86, -0.15, 3.55), (0.34, 0.36, 1.5), S)   # right arm
    o.cyl(M @ Matrix.Translation((0.95, -0.35, 3.8)), 0.08, 0.08, 6.6, 5, 'stone_dark')   # spear
    o.cyl(M @ Matrix.Translation((0.95, -0.35, 7.45)), 0.2, 0.0, 0.75, 4, 'stone_b')
    sh = [(-0.72, 0.55), (0.72, 0.55), (0.62, -0.55), (0.0, -1.55), (-0.62, -0.55)]
    Ms = M @ Matrix.Translation((-0.5, -0.62, 3.3)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    lo = [o.bm.verts.new(Ms @ V((px, py, -0.11))) for px, py in sh]
    hi = [o.bm.verts.new(Ms @ V((px, py, 0.11))) for px, py in sh]
    i = o.mi(S)
    o.bm.faces.new(lo).material_index = i
    o.bm.faces.new(list(reversed(hi))).material_index = i
    for k in range(5):
        k2 = (k + 1) % 5
        o.bm.faces.new((lo[k], lo[k2], hi[k2], hi[k])).material_index = i
    sun = [(0, 0.3), (-0.3, -0.1), (0, -0.6), (0.3, -0.1)]
    lo = [o.bm.verts.new(Ms @ V((px, py, 0.11))) for px, py in sun]
    hi = [o.bm.verts.new(Ms @ V((px, py, 0.17))) for px, py in sun]
    j = o.mi('stone_dark')
    o.bm.faces.new(lo).material_index = j
    o.bm.faces.new(list(reversed(hi))).material_index = j
    for k in range(4):
        k2 = (k + 1) % 4
        o.bm.faces.new((lo[k], lo[k2], hi[k2], hi[k])).material_index = j
    # a little moss on the shoulders and plinth
    lbox(o, M, (-0.75, 0.1, 4.6), (0.4, 0.5, 0.06), 'moss')
    lbox(o, M, (0.5, 0.6, 0.52), (0.7, 0.5, 0.06), 'moss')


def balustrade(o, rr, xs, top, yf, sgn, skips, bal_step=0.85, h=1.55):
    sweep(o, side_path(xs, top, yf, sgn), [(0.08, -0.3), (0.08, 0.45), (-0.78, 0.45), (-0.78, -0.3)],
          ['stone_a', 'stone_b', 'stone_a', 'stone_a'])
    sweep(o, side_path(xs, top, yf, sgn), [(0.12, h - 0.3), (0.12, h - 0.08), (0.0, h), (-0.82, h), (-0.94, h - 0.08),
                                           (-0.94, h - 0.3)], 'stone_b')
    x = xs[0] + 0.5
    while x < xs[-1] - 0.4:
        if not any(a < x < b for a, b in skips):
            z = top(x)
            o.box((x, yf - sgn * 0.35, z + 0.45 + (h - 0.75) / 2), (0.3, 0.3, h - 0.75), 'stone_a')
            o.box((x, yf - sgn * 0.35, z + 0.45 + (h - 0.75) * 0.5), (0.4, 0.4, 0.22), 'stone_b')
        x += bal_step


def sun_relief(o, x, y_face, sgn, z, r=0.95, m='gold', rays=8):
    """Sun ornament on a face looking +-Y: a disc and pointed rays, standing proud of the wall."""
    y0, y1 = y_face + sgn * 0.05, y_face + sgn * 0.2
    M = Matrix.Translation((x, (y0 + y1) / 2, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    o.cyl(M, r * 0.48, r * 0.48, abs(y1 - y0) + 0.06, 8, m)
    for k in range(rays):
        a = 2 * math.pi * k / rays + math.pi / rays
        L = r if k % 2 == 0 else r * 0.78
        c, sn = math.cos(a), math.sin(a)
        tip = (x + L * c, z + L * sn)
        b0 = (x + r * 0.42 * c - 0.2 * sn, z + r * 0.42 * sn + 0.2 * c)
        b1 = (x + r * 0.42 * c + 0.2 * sn, z + r * 0.42 * sn - 0.2 * c)
        vs0 = [o.bm.verts.new((px, y0, pz)) for px, pz in (b0, b1, tip)]
        vs1 = [o.bm.verts.new((px, y1 - sgn * 0.04, pz)) for px, pz in (b0, b1, tip)]
        i = o.mi(m)
        o.bm.faces.new(vs0).material_index = i
        o.bm.faces.new(list(reversed(vs1))).material_index = i
        for j in range(3):
            j2 = (j + 1) % 3
            o.bm.faces.new((vs0[j], vs0[j2], vs1[j2], vs1[j])).material_index = i


def royal():
    B = Ctx('city_bridge_royal_01')
    o = B.main
    rr = random.Random(202)
    L, W = 56.0, 14.0
    hw = W / 2
    X0, X1 = -L / 2, L / 2
    CH = 14.0
    XT, ZT = 18.0, 7.5
    top = pl([(X0, 14.0), (-CH, 14.0), (XT, ZT), (X1, 4.0)])

    def ground(x):
        return -0.6 if abs(x) < CH else (14.0 if x < 0 else 4.0)

    spans = [Span(-13.5, -6.0, 6.5, 'round', 1.0, 11, 0.95), Span(-3.5, 3.5, 4.5, 'round', 1.0, 11, 0.95),
             Span(6.0, 13.5, 1.5, 'round', 1.0, 11, 0.95)]
    piers = [(-6.0, -3.5), (3.5, 6.0)]
    body(o, X0, X1, top, spans, W)
    for sgn in (-1, 1):
        yf = sgn * hw
        for s in spans:
            voussoirs(o, s, yf, sgn)

        def ok(x, z):
            if z > top(x) - 1.05 or z < ground(x):
                return False
            for a, b in piers:
                if a - 0.4 < x < b + 0.4:
                    return False
            return not any(s.inside(x, z, s.vw * 1.36 + 0.12) for s in spans)
        face_blocks(o, rr, yf, sgn, ok, X0 + 8, X1, -0.6, 14.0)
        xs = samples(X0, X1, 4.0, [-CH, XT])
        sweep(o, side_path(xs, top, yf, sgn, -1.05), [(-0.1, 0), (0.2, 0), (0.2, 0.28), (0.1, 0.4), (-0.1, 0.4)],
              'stone_b')
    # piers: cutwaters, pilasters, pedestals with guardians, banners on the outer faces
    for idx, (pa, pb) in enumerate(piers):
        xc = (pa + pb) / 2
        zt = top(xc)
        for sgn in (-1, 1):
            yf = sgn * hw
            cw = [(pa - 0.05, yf), (pa - 0.05, yf + sgn * 1.2), (xc, yf + sgn * 2.4), (pb + 0.05, yf + sgn * 1.2),
                  (pb + 0.05, yf)]
            if sgn < 0:
                cw = list(reversed(cw))
            coursed(o, cw, -3.0, 2.6, tones=('stone_a', 'stone_c'))
            wet_band(o, cw, -0.6, 0.6, 0.1)
            moss_band(o, rr, cw, 0.45, 1.3, tongues=2)
            cap = [(pa + 0.15, yf), (pa + 0.15, yf + sgn * 0.9), (xc, yf + sgn * 1.6), (pb - 0.15, yf + sgn * 0.9),
                   (pb - 0.15, yf)]
            if sgn < 0:
                cap = list(reversed(cap))
            vprism(o, cw, 2.6, 2.9, 'stone_b')
            vprism(o, cap, 2.9, 3.5, 'stone_b')
            # pilaster up the face
            coursed(o, rect(xc, yf + sgn * 0.45, pb - pa - 0.2, 0.9), 3.5, zt - 0.6, tones=('stone_b', 'stone_a'))
            o.box((xc, yf + sgn * 0.5, zt - 0.45), (pb - pa + 0.3, 1.2, 0.5), 'stone_b')
            # pedestal above the balustrade
            ped_y = yf + sgn * 0.0
            o.box((xc, ped_y, zt + 1.0), (pb - pa - 0.1, 2.0, 2.4), 'stone_a')
            o.box((xc, ped_y, zt + 2.3), (pb - pa + 0.3, 2.3, 0.35), 'stone_b')
            o.box((xc, ped_y, zt - 0.05), (pb - pa + 0.2, 2.2, 0.3), 'stone_c')
            guardian(o, xc, ped_y, zt + 2.47, -sgn, 1.3)
            banner(o, xc, yf + sgn * 1.2, zt - 0.75, 1.9, 6.1, 'y')
            if idx == 1:
                p = bracket_lantern(o, xc, ped_y - sgn * 1.0, zt + 2.0, 0, -sgn)
                B.light(p)
                soot_y(o, xc, ped_y - sgn * 1.0, -sgn, zt + 1.2, zt + 2.15, 1.0)
                o.box((xc, ped_y - sgn * 2.1, zt + 0.02), (1.3, 1.1, 0.04), 'soot')
    # sun ornament on the keystone of the middle arch, both faces
    mid = spans[1]
    for sgn in (-1, 1):
        sun_relief(o, 0.0, sgn * (hw + 0.16), sgn, mid.crown() + 0.75, 1.05)
    # balustrades
    for sgn in (-1, 1):
        yf = sgn * hw
        xs = samples(X0, X1, 4.0, [-CH, XT])
        skips = [(pa - 0.2, pb + 0.2) for pa, pb in piers] + [(X0, X0 + 1.0), (-CH - 1.0, -CH + 0.9), (X1 - 1.0, X1)]
        balustrade(o, rr, xs, top, yf, sgn, skips, bal_step=1.2)
    deck_paving(o, rr, X0 + 0.5, XT - 0.3, top, hw - 0.9, 1.0, 4.5)
    # stairs (centre) and ramps (sides) down to the island
    run = (X1 - XT) / 7
    for k in range(7):
        a, b = XT + k * run, XT + (k + 1) * run
        zt = top(a)
        o.box(((a + b) / 2, 0, (zt + top(b) - 0.3) / 2), (b - a, 6.8, zt - top(b) + 0.3), 'stone_b' if k % 2 else
              'stone_a')
    for sy in (-1, 1):
        xs = samples(XT - 0.6, X1, 5.0, [XT])
        sweep(o, [(x, sy * 3.6, top(x)) for x in (xs if sy > 0 else list(reversed(xs)))],
              [(0.2, -0.3), (0.2, 0.85), (-0.25, 0.85), (-0.25, -0.3)], 'stone_a')
        o.box((X1 - 0.4, sy * 3.58, 4.0 + 0.7), (0.8, 0.8, 1.4), 'stone_b')
        o.box((XT - 0.6, sy * 3.58, ZT + 0.8), (0.8, 0.8, 1.6), 'stone_b')
    # east pylons with lanterns, west pylons with stone balls, banner poles and lamp posts on the high bank
    for sgn in (-1, 1):
        y = sgn * (hw - 0.55)
        o.box((X1 - 0.8, y, 4.0 + 1.3), (1.6, 1.6, 2.6), 'stone_a')
        o.box((X1 - 0.8, y, 4.0 + 2.75), (1.9, 1.9, 0.3), 'stone_b')
        lantern_head(o, V((X1 - 0.8, y, 4.0 + 2.9)), 1.15)
        B.light((X1 - 0.8, y, 4.0 + 3.6))
        soot_cap(o, X1 - 0.8, y, 4.0 + 2.9, 0.8)
        o.box((-CH - 0.2, y, 14.0 + 1.5), (1.7, 1.7, 3.0), 'stone_a')
        o.box((-CH - 0.2, y, 14.0 + 3.15), (2.0, 2.0, 0.3), 'stone_b')
        o.ico(Matrix.Translation((-CH - 0.2, y, 14.0 + 3.9)) @ Matrix.Scale(0.6, 4), 'stone_b', 1, 0.03, 5)
        diamond(o, (-CH - 0.2, y - sgn * 0.86, 14.0 + 1.7), 'y', 0.9, -sgn * 0.06, 'gold')
        p = lamp_post(o, -21.0, sgn * (hw - 1.2), 14.0, 4.8)
        B.light(p)
        o.box((-21.0, sgn * (hw - 1.2), 14.02), (1.6, 1.6, 0.04), 'soot')
        # tall banner poles at the west end
        px = X0 + 1.6
        o.box((px, y, 14.0 + 0.4), (1.2, 1.2, 0.8), 'stone_dark')
        o.cyl(Matrix.Translation((px, y, 14.0 + 7.55)), 0.14, 0.12, 13.5, 6, 'metal')
        o.box((px, y, 14.0 + 13.9), (0.16, 3.0, 0.16), 'metal')
        o.ico(Matrix.Translation((px, y, 14.0 + 14.5)) @ Matrix.Scale(0.28, 4), 'gold', 0, 0.0, 1)
        banner(o, px + 0.2, y, 14.0 + 13.8, 2.6, 8.1, 'x')
    B.info = dict(L=L, W=W, z_west=14.0, z_east=4.0, deck_max=14.0, channel=2 * CH,
                  note='stairs + ramps x 18..28 from 7.5 to 4 (island)')
    return B



# ------------------------------------------------------------------------------------------------ 3. Most Zamkowy

def xprism(o, outline_yz, x0, x1, m_face, m_side=None):
    m_side = m_side or m_face
    a = [o.bm.verts.new((x0, y, z)) for y, z in outline_yz]
    b = [o.bm.verts.new((x1, y, z)) for y, z in outline_yz]
    o.bm.faces.new(a).material_index = o.mi(m_face)
    o.bm.faces.new(list(reversed(b))).material_index = o.mi(m_face)
    n = len(outline_yz)
    for k in range(n):
        k2 = (k + 1) % n
        o.bm.faces.new((a[k], a[k2], b[k2], b[k])).material_index = o.mi(m_side)


def voussoirs_x(o, pts, x_face, sign, vw, depth=0.5, out=0.12, tones=('stone_b', 'stone_a')):
    nr = curve_normals(pts)
    for i in range(len(pts) - 1):
        p0, p1 = V(pts[i]), V(pts[i + 1])
        q0, q1 = p0.lerp(p1, 0.035), p1.lerp(p0, 0.035)
        n0, n1 = V(nr[i]), V(nr[i + 1])
        quad = [q0, q1, q1 + n1 * vw, q0 + n0 * vw]
        lo = [V((x_face - sign * depth, q.x, q.y)) for q in quad]
        hi = [V((x_face + sign * out, q.x, q.y)) for q in quad]
        hexa8(o, [*lo, *hi], tones[i % 2])


def izbica(o, rr, pa, pb, yf, sgn, length, zc, ztop):
    """Triangular cutwater (izbica) on a pier face: coursed prism to zc and a wedge cap sloping from the wall
    (ztop) down to the tip."""
    xc = (pa + pb) / 2
    plan = [(pa, yf), (pa, yf + sgn * 0.6), (xc, yf + sgn * length), (pb, yf + sgn * 0.6), (pb, yf)]
    if sgn < 0:
        plan = list(reversed(plan))
    coursed(o, plan, -3.0, zc, tones=('stone_a', 'stone_c'))
    wet_band(o, plan, -0.6, 0.6, 0.1)
    moss_band(o, rr, plan, 0.45, 1.3, tongues=2)
    g = 0.12
    b = [V((pa - g, yf, zc)), V((pa - g, yf + sgn * 0.6, zc)), V((xc, yf + sgn * (length + g * 1.4), zc)),
         V((pb + g, yf + sgn * 0.6, zc)), V((pb + g, yf, zc))]
    t0, t4, t2 = V((pa - g, yf, ztop)), V((pb + g, yf, ztop)), V((xc, yf + sgn * (length + g * 1.4), zc + 0.25))
    bv = [o.bm.verts.new(p) for p in b]
    T0, T4, T2 = (o.bm.verts.new(p) for p in (t0, t4, t2))
    i = o.mi('stone_b')
    for f in ((bv[0], bv[1], T0), (T0, bv[1], bv[2], T2), (T4, T2, bv[2], bv[3]), (bv[4], T4, bv[3]),
              (bv[0], T0, T4, bv[4]), (T0, T2, T4), tuple(bv)):
        o.bm.faces.new(f).material_index = i


def castle():
    B = Ctx('city_bridge_castle_01')
    o = B.main
    rr = random.Random(303)
    L, W = 66.0, 12.0
    hw = W / 2
    X0, X1 = -L / 2, L / 2
    CH = 22.0
    top = pl([(X0, 14.0), (-CH, 14.0), (X1, 4.0)])

    def ground(x):
        return -0.6 if abs(x) < CH else (14.0 if x < 0 else 4.0)

    spans = []
    for xa, xb in ((-20.0, -11.5), (-9.5, -1.0), (1.0, 9.5), (11.5, 20.0)):
        w = xb - xa
        r = w / 2
        target = top((xa + xb) / 2) - 1.7
        k = 0.75
        apex = pointed_apex(w, k)
        zs = target - apex
        if zs < 0.5:
            zs = 0.5
            apex = target - zs
            k = (apex * apex + r * r) / (2 * r) / w
        spans.append(Span(xa, xb, zs, 'pointed', k, 12, 0.85))
    piers = [(-11.5, -9.5), (-1.0, 1.0), (9.5, 11.5)]
    body(o, X0, X1, top, spans, W)
    for sgn in (-1, 1):
        yf = sgn * hw
        for s in spans:
            voussoirs(o, s, yf, sgn)

        def ok(x, z):
            if z > top(x) - 1.6 or z < ground(x):
                return False
            for a, b in piers:
                if a - 0.75 < x < b + 0.75:
                    return False
            return not any(s.inside(x, z, s.vw + 0.12) for s in spans)
        face_blocks(o, rr, yf, sgn, ok, -CH - 1, X1, -0.6, 14.0, bw=3.0)
        xs = samples(X0 + 5.5, X1, 5.5, [-CH])
        # corbel table: string course and corbels under the battlements
        sweep(o, side_path(xs, top, yf, sgn, -1.55), [(-0.1, 0), (0.18, 0), (0.18, 0.3), (-0.1, 0.3)], 'stone_b')
        x = X0 + 6.5
        while x < X1 - 0.8:
            if not any(a - 0.8 < x < b + 0.8 for a, b in piers):
                o.box((x, yf + sgn * 0.22, top(x) - 0.85), (0.5, 0.45, 0.8), 'stone_b')
            x += 3.5
        # battlement wall (overhangs the corbels) and merlons
        sweep(o, side_path(xs, top, yf + sgn * 0.42, sgn), [(0, -0.6), (0, 1.0), (-1.1, 1.0), (-1.1, -0.35)],
              ['stone_a', 'stone_b', 'stone_a', 'stone_a'])
        x = X0 + 6.0
        while x < X1 - 1.0:
            if not any(a - 0.9 < x < b + 0.9 for a, b in piers):
                x1 = x + 0.9
                y_o, y_i = yf + sgn * 0.42, yf + sgn * 0.42 - sgn * 1.1
                slope_box(o, x, x1, min(y_o, y_i), max(y_o, y_i), top(x) + 0.95, top(x1) + 0.95, top(x) + 2.0,
                          top(x1) + 2.0, 'stone_a' if rr.random() < 0.6 else 'stone_c')
            x += 1.5
    deck_paving(o, rr, -26.0, X1 - 1.5, top, hw - 0.75, 0.9, 8.0)
    # piers: cutwaters, tall buttresses that end in small bartizans (lamp holders) above the battlements
    for idx, (pa, pb) in enumerate(piers):
        xc = (pa + pb) / 2
        zt = top(xc)
        for sgn in (-1, 1):
            yf = sgn * hw
            # triangular cutwaters upstream and downstream
            izbica(o, rr, pa - 0.05, pb + 0.05, yf, sgn, 3.3, 4.2, 6.2)
            # coursed buttress up the face
            coursed(o, rect(xc, yf + sgn * 0.4, 1.3, 0.8), 4.2, zt - 1.2, tones=('stone_b', 'stone_a'))
            # bartizan: corbelled square turret over the battlements
            o.box((xc, yf + sgn * 0.55, zt - 1.0), (2.0, 1.5, 0.5), 'stone_b')
            o.box((xc, yf + sgn * 0.3, zt + 0.55), (2.4, 1.9, 2.6), 'stone_a')
            for sx in (-1, 1):
                o.box((xc + sx * 0.85, yf + sgn * 0.3, zt + 2.25), (0.7, 1.9, 0.8), 'stone_c')
            o.box((xc, yf + sgn * 1.27, zt + 0.9), (0.28, 0.05, 1.1), 'slit')
            if idx != 1:
                p = bracket_lantern(o, xc, yf - sgn * 0.68, zt + 2.3, 0, -sgn)
                B.light(p)
                soot_y(o, xc, yf - sgn * 0.68, -sgn, zt + 1.2, zt + 2.2, 0.9)
            else:
                banner(o, xc, yf + sgn * 1.32, zt - 0.2, 1.7, 5.4, 'y')
    # gatehouse on the high bank
    gx0, gx1 = -31.5, -26.5
    GY = 9.5
    GS = 14.0 + 5.0                      # springing: passage 7.2 wide, about 10.3 clear
    GT = 27.0                            # gatehouse wall top
    gate = arch_curve(-3.6, 3.6, GS, 'pointed', 0.8, 10)
    out = [(-GY, 10.0), (-3.6, 10.0)] + gate + [(3.6, 10.0), (GY, 10.0), (GY, GT), (-GY, GT)]
    gate_out = []
    for p in out:
        if not gate_out or (abs(gate_out[-1][0] - p[0]) > 1e-4 or abs(gate_out[-1][1] - p[1]) > 1e-4):
            gate_out.append(p)
    xprism(o, gate_out, gx1, gx0, 'stone_a', 'stone_c')
    for xf, sg in ((gx1, 1), (gx0, -1)):
        voussoirs_x(o, gate, xf, sg, 1.0)
        # ashlar on the gate faces
        def okg(y, z):
            if abs(y) < 3.6 + 1.15 and z < GS + pointed_apex(7.2, 0.8) + 1.2:
                return False
            return 14.0 < z < GT - 0.6
        rg = random.Random(7 if sg > 0 else 8)
        zz, row = 14.05, 0
        while zz < GT - 0.8:
            yy = -GY + (0.0 if row % 2 else -0.9)
            while yy < GY:
                wd = rg.uniform(2.2, 3.2)
                ya, yb = max(yy, -GY + 0.05), min(yy + wd, GY - 0.05)
                if yb - ya > 0.5 and all(okg(cy, cz) for cy, cz in ((ya, zz), (yb, zz), (ya, zz + 1.4), (yb, zz + 1.4))):
                    m = pick(rg, [('stone_b', 0.5), ('stone_a', 0.5)])
                    lo = [V((xf - sg * 0.05, ya + 0.07, zz + 0.07)), V((xf - sg * 0.05, yb - 0.07, zz + 0.07)),
                          V((xf - sg * 0.05, yb - 0.07, zz + 1.38)), V((xf - sg * 0.05, ya + 0.07, zz + 1.38))]
                    hi = [p + V((sg * rg.uniform(0.07, 0.14), 0, 0)) for p in lo]
                    hexa8(o, [*lo, *hi], m)
                yy += wd
            zz += 1.45
            row += 1
    # merlons on the gate top
    for k in range(8):
        y = -GY + 0.6 + k * (2 * GY - 1.2) / 7
        for xf in (gx0 + 0.45, gx1 - 0.45):
            o.box((xf, y, GT + 0.6), (0.9, 1.15, 1.2), 'stone_a')
    o.box(((gx0 + gx1) / 2, 0, GT + 0.12), (gx1 - gx0 + 0.6, 2 * GY + 0.6, 0.25), 'stone_b')
    # portcullis (brona), half lowered, behind the outer arch: iron lattice with spiked bottom, in stone grooves

    def intrados(y):
        best = GS
        for (y0, z0), (y1, z1) in zip(gate, gate[1:]):
            if min(y0, y1) <= y <= max(y0, y1) and y1 != y0:
                best = z0 + (z1 - z0) * (y - y0) / (y1 - y0)
        return best
    px_ = gx1 - 0.7
    zbot = 14.0 + 4.2
    for k in range(10):
        y = -3.15 + k * 0.7
        ztop = intrados(y) - 0.05
        if ztop - zbot < 0.4:
            continue
        o.box((px_, y, (zbot + ztop) / 2), (0.2, 0.2, ztop - zbot), 'metal')
        o.cyl(Matrix.Translation((px_, y, zbot - 0.3)) @ Matrix.Rotation(math.pi, 4, 'X'), 0.14, 0.0, 0.6, 4, 'metal')
    for z in (zbot + 0.35, zbot + 1.45, zbot + 2.55, zbot + 3.65, zbot + 4.75):
        Rg = 0.8 * 7.2
        w = 2 * 3.6 - 0.1 if z < GS else 2 * max(0.3, math.sqrt(max(Rg * Rg - (z - GS) ** 2, 0)) - (Rg - 3.6) - 0.05)
        o.box((px_, 0, z), (0.24, w, 0.18), 'metal')
    for sy in (-1, 1):
        o.box((px_, sy * 3.65, (14.0 + GS + 3) / 2), (0.5, 0.3, GS + 3 - 14.0), 'stone_dark')   # grooves
    diamond(o, (gx1 + 0.12, 0, GT - 1.05), 'x', 1.5, 0.08, 'gold')
    diamond(o, (gx1 + 0.2, 0, GT - 1.05), 'x', 1.05, 0.08, 'cloth')
    for sy in (-1, 1):
        banner(o, gx1 + 0.25, sy * 6.6, GT - 0.8, 2.4, 7.4, 'x')
        p = bracket_lantern(o, gx1 + 0.05, sy * 4.6, 20.4, 1, 0)
        B.light(p)
        hexa8(o, [(gx1 + 0.02, sy * 4.6 - 0.3, 19.5), (gx1 + 0.05, sy * 4.6 - 0.3, 19.5),
                  (gx1 + 0.05, sy * 4.6 + 0.3, 19.5), (gx1 + 0.02, sy * 4.6 + 0.3, 19.5),
                  (gx1 + 0.02, sy * 4.6 - 0.5, 20.6), (gx1 + 0.05, sy * 4.6 - 0.5, 20.6),
                  (gx1 + 0.05, sy * 4.6 + 0.5, 20.6), (gx1 + 0.02, sy * 4.6 + 0.5, 20.6)], 'soot')
        # round corner turrets with slate cones
        tx, ty = -29.0, sy * 10.6
        o.cyl(Matrix.Translation((tx, ty, 21.5)), 2.8, 2.55, 23.0, 10, 'stone_a')
        o.cyl(Matrix.Translation((tx, ty, 10.8)), 3.05, 2.85, 1.6, 10, 'stone_dark')
        o.cyl(Matrix.Translation((tx, ty, 27.2)), 2.75, 2.75, 0.3, 10, 'stone_b')
        o.cyl(Matrix.Translation((tx, ty, 33.6)), 3.0, 3.15, 1.2, 10, 'stone_b')
        o.cyl(Matrix.Translation((tx, ty, 37.95)), 3.45, 0.0, 7.5, 10, 'slate')
        o.cyl(Matrix.Translation((tx, ty, 34.3)), 3.5, 3.45, 0.2, 10, 'slate_strip')
        o.cyl(Matrix.Translation((tx, ty, 42.1)), 0.12, 0.05, 1.6, 4, 'gold')
        o.ico(Matrix.Translation((tx, ty, 41.7)) @ Matrix.Scale(0.22, 4), 'gold', 0, 0.0, 2)
        for a_deg, z, m in ((0, 22.0, 'lantern'), (90 * sy, 18.0, 'slit'), (180, 24.5, 'slit'), (0, 16.0, 'slit'),
                            (0, 30.0, 'slit'), (90 * sy, 29.0, 'lantern')):
            a = math.radians(a_deg)
            o.box((tx + 2.66 * math.cos(a), ty + 2.66 * math.sin(a), z), (0.3 if a_deg % 180 == 0 else 0.6,
                  0.6 if a_deg % 180 == 0 else 0.3, 1.3), m)
            if m == 'lantern':
                o.box((tx + 2.78 * math.cos(a), ty + 2.78 * math.sin(a), z + 0.8),
                      (0.4 if a_deg % 180 == 0 else 0.9, 0.9 if a_deg % 180 == 0 else 0.4, 0.2), 'stone_b')
    # parapet stubs at the gate (to close the deck edge on the bank) and end posts on the low bank
    for sy in (-1, 1):
        o.box((X1 - 0.7, sy * (hw - 0.1), 4.0 + 1.4), (1.5, 1.6, 2.8), 'stone_a')
        o.box((X1 - 0.7, sy * (hw - 0.1), 4.0 + 2.95), (1.8, 1.9, 0.3), 'stone_b')
        o.ico(Matrix.Translation((X1 - 0.7, sy * (hw - 0.1), 4.0 + 3.6)) @ Matrix.Scale(0.55, 4), 'stone_b', 0, 0.03, 9)
    B.info = dict(L=L, W=W, z_west=14.0, z_east=4.0, deck_max=14.0, channel=2 * CH,
                  note='gatehouse x -31.5..-26.5 on the high bank, passage 7.2 x 10.3, turrets to 42')
    return B



# ------------------------------------------------------------------------------------------------ 4. Most Młyński

def mill():
    B = Ctx('city_bridge_mill_01')
    o = B.main
    rr = random.Random(404)
    L, W = 72.0, 16.0
    hw = W / 2
    X0, X1 = -L / 2, L / 2
    CH = 25.0
    ZD = 6.5           # timber deck top
    top = pl([(X0, 5.0), (-CH, ZD), (CH, ZD), (X1, 3.0)])
    # stone abutments (ramps) with ashlar faces
    for sx in (-1, 1):
        xa, xb = (X0, -CH) if sx < 0 else (CH, X1)
        body(o, xa, xb, top, [], W + 1.0, zb=-3.0, step=11.0)
        zg = 5.0 if sx < 0 else 3.0
        for sgn in (-1, 1):
            yf = sgn * (hw + 0.5)
            face_blocks(o, rr, yf, sgn, lambda x, z: z < top(x) - 0.3 and z > zg - 0.2, xa, xb, zg - 0.2, 7.0)
        # channel face (x = +-CH) with ashlar
        xf = -CH if sx < 0 else CH
        rg = random.Random(40 + sx)
        zz, row = -0.6, 0
        while zz < ZD - 0.9:
            yy = -hw - 0.5 + (0 if row % 2 else -1.4)
            while yy < hw + 0.5:
                wd = rg.uniform(2.6, 3.6)
                ya, yb = max(yy, -hw - 0.45), min(yy + wd, hw + 0.45)
                if yb - ya > 0.5:
                    m = pick(rg, [('stone_a', 0.5), ('stone_c', 0.3), ('stone_b', 0.2)])
                    lo = [V((xf - sx * 0.05, ya + 0.07, zz + 0.07)), V((xf - sx * 0.05, yb - 0.07, zz + 0.07)),
                          V((xf - sx * 0.05, yb - 0.07, zz + 1.13)), V((xf - sx * 0.05, ya + 0.07, zz + 1.13))]
                    hi = [p + V((-sx * rg.uniform(0.07, 0.14), 0, 0)) for p in lo]
                    hexa8(o, [*lo, *hi], m)
                yy += wd
            zz += 1.2
            row += 1
        o.box((xf - sx * 0.1, 0, -0.1), (0.25, W + 1.2, 1.2), 'stone_wet')
        # stone parapet with coping on the abutment
        for sgn in (-1, 1):
            yf = sgn * (hw + 0.5)
            xs = [xa, xb]
            sweep(o, side_path(xs, top, yf, sgn), parapet_profile(0.7, 1.1), PARAPET_MATS)
        # pylon with lantern at the channel end of each abutment
        for sgn in (-1, 1):
            px = xf - sx * 0.9
            y = sgn * (hw + 0.1)
            o.box((px, y, ZD + 1.2), (1.6, 1.6, 2.8), 'stone_a')
            o.box((px, y, ZD + 2.75), (1.9, 1.9, 0.3), 'stone_b')
            if sgn == sx:
                lantern_head(o, V((px, y, ZD + 2.9)), 1.1)
                B.light((px, y, ZD + 3.6))
                soot_cap(o, px, y, ZD + 2.9, 0.8)
            else:
                o.cyl(Matrix.Translation((px, y, ZD + 3.4)), 0.6, 0.0, 1.0, 4, 'stone_b')
    # stone piers with cutwaters and caps
    piers = [-15.0, -5.0, 5.0, 15.0]
    PW = 2.4
    for xc in piers:
        pa, pb = xc - PW / 2, xc + PW / 2
        plan = [(pa, -hw - 0.4), (xc, -hw - 2.6), (pb, -hw - 0.4), (pb, hw + 0.4), (xc, hw + 2.8), (pa, hw + 0.4)]
        vprism(o, plan, -3.0, 4.5, 'stone_c', 'stone_b')
        wet_band(o, plan, -0.6, 0.7)
        moss_band(o, rr, plan, 0.55, 1.4, 0.14, 3, 2.2)
        capp = [(pa - 0.25, -hw - 0.7), (xc, -hw - 3.0), (pb + 0.25, -hw - 0.7), (pb + 0.25, hw + 0.7),
                (xc, hw + 3.2), (pa - 0.25, hw + 0.7)]
        vprism(o, capp, 4.5, 4.95, 'stone_b')
        # two pale courses on the pier sides
        for zz in (1.6, 3.7):
            o.box((xc, 0, zz), (PW + 0.12, W + 0.8, 0.35), 'stone_b')
        # timber cap beam (sill) and knee braces
        o.box((xc, 0, 5.25), (1.4, W + 1.6, 0.6), 'wood')
        for sx in (-1, 1):
            for yb in (-hw + 0.6, 0.0, hw - 0.6):
                a = V((xc + sx * (PW / 2 + 0.1), yb, 3.4))
                b = V((xc + sx * (PW / 2 + 2.0), yb, 5.6))
                c = (a + b) / 2
                d = b - a
                rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
                o.box(c, (0.4, 0.4, d.length + 0.2), 'wood', rot)
    # abutment sills
    for xf in (-CH, CH):
        o.box((xf, 0, 5.25), (1.2, W + 1.4, 0.6), 'wood')
    # stringers (3 lines), slightly uneven
    for k, yb in enumerate((-hw + 0.6, 0.0, hw - 0.6)):
        xsb = [-CH - 0.5] + piers + [CH + 0.5]
        for a, b in zip(xsb, xsb[1:]):
            d = 0.06 * rr.uniform(-1, 1)
            slope_box(o, a, b, yb - 0.45, yb + 0.45, 5.55 + d, 5.55 - d, 6.2 + d, 6.2 - d, 'wood')
    # deck planks: transverse, three clearly different tones, a few gaps and crooked ones
    x = -CH + 0.1
    while x < CH - 0.1:
        w = rr.uniform(0.75, 1.0)
        m = pick(rr, [('plank_a', 0.33), ('plank_b', 0.37), ('plank_c', 0.3)])
        rot = Matrix.Rotation(rr.uniform(-0.012, 0.012), 3, 'Z') @ Matrix.Rotation(rr.uniform(-0.01, 0.01), 3, 'Y')
        o.box((x + w / 2, rr.uniform(-0.15, 0.15), ZD - 0.15 + rr.uniform(-0.02, 0.03)), (w - 0.07, W + rr.uniform(-0.6, 0.2),
              0.3), m, rot)
        x += w
    # railings: square posts 0.6 x 0.6 every 3 studs, top and middle rails, knee braces (zastrzały) under the top
    # rail on both sides of every post
    WX, WR = 10.0, 6.0
    lamp_x = (-10.0, 10.0)
    roof_x = (WX - WR - 1.0, WX + WR + 1.0)
    posts = [p for p in samples(-CH + 0.6, CH - 0.6, 3.0) if all(abs(p - q) > 1.0 for q in lamp_x + roof_x)]
    posts = sorted(posts + list(lamp_x) + list(roof_x))
    for sgn in (-1, 1):
        y = sgn * (hw - 0.3)
        for i, xp in enumerate(posts):
            if xp in lamp_x or (xp in roof_x and sgn < 0):
                continue       # the lantern posts and the roof posts stand in for railing posts
            o.box((xp + rr.uniform(-0.04, 0.04), y, ZD + 0.55), (0.6, 0.6, 2.7 + rr.uniform(-0.08, 0.08)), 'wood')
        for a, b in zip(posts, posts[1:]):
            dz = rr.uniform(-0.05, 0.05)
            slope_box(o, a, b, y - 0.2, y + 0.2, ZD + 1.5 + dz, ZD + 1.5 - dz, ZD + 1.82 + dz, ZD + 1.82 - dz, 'wood_b')
            for xp, dx in ((a, 1), (b, -1)):
                p0 = V((xp + dx * 0.3, y, ZD + 0.95))
                p1 = V((xp + dx * 1.05, y, ZD + 1.52))
                d = p1 - p0
                rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
                o.box((p0 + p1) / 2, (0.2, 0.22, d.length + 0.1), 'wood_c', rot)
        # outer fascia board hiding the plank ends
        o.box((0, sgn * (hw + 0.05), ZD - 0.35), (2 * CH, 0.12, 0.5), 'wood_c')
    # lantern posts (tall timber posts with iron arms) at x = -10 (+Y) and +10 (-Y)... and -10 (-Y), +10 (+Y)
    for xp, sgn in ((-10.0, 1), (10.0, -1), (-10.0, -1), (10.0, 1)):
        y = sgn * (hw - 0.25)
        if xp > 0 and sgn < 0:
            o.box((xp, y + sgn * 0.27, ZD + 3.7), (0.4, 0.03, 1.2), 'soot')     # soot on the post by the lantern
        else:
            o.box((xp, y - sgn * 1.2, ZD + 0.06), (1.2, 1.2, 0.04), 'soot')     # soot on the planks under it
        if xp > 0 and sgn < 0:
            # this one hangs outwards, under the wheel roof
            o.box((xp, y, ZD + 2.3), (0.5, 0.5, 4.6), 'wood')
            o.box((xp, y + sgn * 0.7, ZD + 4.4), (0.2, 1.6, 0.2), 'metal')
            o.box((xp, y + sgn * 1.4, ZD + 4.1), (0.05, 0.05, 0.55), 'metal')
            lantern_head(o, V((xp, y + sgn * 1.4, ZD + 2.55)), 0.85)
            B.light((xp, y + sgn * 1.4, ZD + 3.05))
            continue
        o.box((xp, y, ZD + 2.3), (0.5, 0.5, 4.6), 'wood')
        o.box((xp, y - sgn * 0.6, ZD + 4.4), (0.2, 1.4, 0.2), 'metal')
        o.box((xp, y - sgn * 0.3, ZD + 3.9), (0.12, 0.12, 0.9), 'metal', Matrix.Rotation(sgn * 0.7, 3, 'X'))
        o.box((xp, y - sgn * 1.2, ZD + 4.1), (0.05, 0.05, 0.55), 'metal')
        lantern_head(o, V((xp, y - sgn * 1.2, ZD + 2.55)), 0.85)
        B.light((xp, y - sgn * 1.2, ZD + 3.05))
    # sluice gate (upstream, +Y) between the piers at -15 and -5
    sx0, sx1 = -15.0 + PW / 2 + 0.2, -5.0 - PW / 2 - 0.2
    ys = hw + 2.0
    for xp in (sx0 + 0.35, sx1 - 0.35):
        o.box((xp, ys, 3.5), (0.7, 0.7, 13.0), 'wood')
        o.box((xp, ys - 1.0, 9.0), (0.5, 2.6, 0.5), 'wood')   # tie back to the bridge
    o.box(((sx0 + sx1) / 2, ys, 10.1), (sx1 - sx0 + 0.8, 0.8, 0.7), 'wood')
    for k in range(4):
        o.box(((sx0 + sx1) / 2, ys + 0.05, 0.55 + k * 0.82), (sx1 - sx0 - 0.9, 0.3, 0.76),
              'wood_b' if k % 2 else 'wood_c')
    o.box(((sx0 + sx1) / 2, ys + 0.2, 1.8), (sx1 - sx0 - 0.9, 0.12, 0.3), 'metal')
    o.cyl(Matrix.Translation(((sx0 + sx1) / 2, ys, 10.95)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), 0.55, 0.55,
          sx1 - sx0 - 2.0, 8, 'wood_b')
    for xp in (sx0 + 1.2, sx1 - 1.2):
        o.cyl(Matrix.Translation((xp, ys, 10.95)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), 1.1, 1.1, 0.18, 8, 'metal')
        o.box((xp, ys, 6.55), (0.1, 0.1, 8.4), 'metal')   # chains
    # mill race walls downstream and the water wheel (separate node, pivot on the axle)
    WY, WZ = -hw - 4.2, 4.4
    for xw in (WX - WR - 0.7, WX + WR + 0.7):
        o.box((xw, -hw - 7.6, 0.3), (0.35, 10.5, 2.2), 'wood_c')
        for yy in (-hw - 3.0, -hw - 7.6, -hw - 12.2):
            o.box((xw, yy, 0.0), (0.5, 0.5, 4.0), 'wood')
    # axle supports: post against the bridge, A-frame outside
    o.box((WX, -hw - 0.9, (WZ - 3.0) / 2 + 0.6), (0.7, 0.7, WZ + 3.0 + 1.2), 'wood')
    o.box((WX, -hw - 0.9, WZ + 0.3), (1.2, 0.9, 0.6), 'wood_b')
    yo = WY - 2.3
    for sx in (-1, 1):
        a = V((WX + sx * 3.4, yo, -1.5))
        b = V((WX + sx * 0.2, yo, WZ + 0.3))
        d = b - a
        rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
        o.box((a + b) / 2, (0.55, 0.55, d.length), 'wood', rot)
    o.box((WX, yo, WZ + 0.4), (1.4, 0.9, 0.7), 'wood_b')
    o.box((WX, yo, 1.0), (5.6, 0.4, 0.4), 'wood')
    wh = Mesh('city_bridge_mill_01_anim_wheel', origin=(WX, WY, WZ))
    wheel(wh, V((WX, WY, WZ)), WR)
    B.extra.append(wh)
    # shingle roof over the wheel (daszek_kola): lean-to from the railing out past the wheel, on four posts with
    # knee braces; mesh name daszek_kola__WoodPlanks (not dach_*: it is not an interior roof)
    yb_, yo_ = -hw + 0.3, -hw - 8.8         # roof edges (bridge side, outer side)
    zb_, zo_ = 13.4, 11.5

    def rz(y):
        return zb_ + (y - yb_) * (zb_ - zo_) / (yb_ - yo_)
    rx0, rx1 = roof_x
    ypi, ypo = -(hw - 0.3), -hw - 7.6        # inner (railing) and outer posts
    for xp in (rx0, rx1):
        o.box((xp, ypi, (ZD + rz(ypi) - 0.35) / 2), (0.6, 0.6, rz(ypi) - 0.35 - ZD), 'wood')
        o.box((xp, ypo, (-1.5 + rz(ypo) - 0.35) / 2), (0.6, 0.6, rz(ypo) - 0.35 + 1.5), 'wood')
        # rafter beam along the slope
        p0, p1 = V((xp, yb_, rz(yb_) - 0.32)), V((xp, yo_, rz(yo_) - 0.32))
        d = p1 - p0
        rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
        o.box((p0 + p1) / 2, (0.45, 0.5, d.length), 'wood', rot)
        # knee braces post -> rafter (zastrzały)
        for yp, dy in ((ypi, -1), (ypo, 1), (ypo, -1)):
            q0 = V((xp, yp, rz(yp) - 2.0))
            q1 = V((xp, yp + dy * 1.6, rz(yp + dy * 1.6) - 0.5))
            d = q1 - q0
            rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
            o.box((q0 + q1) / 2, (0.28, 0.28, d.length + 0.15), 'wood_c', rot)
        # bracing along x at the outer post
        dx = 1 if xp < WX else -1
        q0, q1 = V((xp, ypo, rz(ypo) - 2.0)), V((xp + dx * 1.6, ypo, rz(ypo) - 0.55))
        d = q1 - q0
        rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
        o.box((q0 + q1) / 2, (0.28, 0.28, d.length + 0.15), 'wood_c', rot)
    for yy in (ypi, (ypi + ypo) / 2, ypo):     # purlins
        o.box(((rx0 + rx1) / 2, yy, rz(yy) - 0.42), (rx1 - rx0 + 1.2, 0.36, 0.3), 'wood')
    # shingles: overlapping rows from the eave up, each row of staggered pieces with a thick butt
    yy = yo_ - 0.3
    row = 0
    while yy < yb_ + 0.2:
        y1 = min(yy + 1.0, yb_ + 0.3)
        x = rx0 - 1.0 - (0.9 if row % 2 else 0.0)
        while x < rx1 + 1.0:
            xa, xb = max(x, rx0 - 1.0), min(x + rr.uniform(3.0, 4.4), rx1 + 1.0)
            if xb - xa > 0.4:
                j = rr.uniform(-0.02, 0.03)
                za, zt = rz(yy) + j, rz(y1) + j
                hexa8(o, [(xa + 0.03, yy, za - 0.02), (xb - 0.03, yy, za - 0.02), (xb - 0.03, y1, zt - 0.1),
                          (xa + 0.03, y1, zt - 0.1), (xa + 0.03, yy, za + 0.18), (xb - 0.03, yy, za + 0.18),
                          (xb - 0.03, y1, zt + 0.0), (xa + 0.03, y1, zt + 0.0)], 'daszek_kola')
            x = xb
        yy += 0.75
        row += 1
    o.box(((rx0 + rx1) / 2, yb_ + 0.15, rz(yb_) + 0.1), (rx1 - rx0 + 2.3, 0.4, 0.35), 'wood')   # flashing board
    B.info = dict(L=L, W=W, z_west=5.0, z_east=3.0, deck_max=ZD, channel=2 * CH,
                  note=f'wheel axle at x {WX}, y {WY}, z {WZ}, radius {WR}, rotates about local Y (north)')
    return B


def wheel(o, c, R):
    """Undershot water wheel in the XZ plane (axle along Y). Paddles: outer (wet) part two tones darker,
    inner part one tone lighter than the timber."""
    width = 2.4
    n = 20
    for side in (-1, 1):
        y = c.y + side * (width / 2)
        for i in range(n):
            am = 2 * math.pi * (i + 0.5) / n
            seg = 2 * R * math.sin(math.pi / n) + 0.1
            rot = Matrix.Rotation(-am, 3, 'Y')
            o.box((c.x + (R - 0.4) * math.cos(am), y, c.z + (R - 0.4) * math.sin(am)), (0.6, 0.32, seg), 'wood',
                  rot)
        for i in range(8):
            a = 2 * math.pi * i / 8 + math.pi / 16
            rot = Matrix.Rotation(-a + math.pi / 2, 3, 'Y')
            o.box((c.x + R / 2 * math.cos(a), y, c.z + R / 2 * math.sin(a)), (0.32, 0.3, R - 0.5), 'wood_b', rot)
    for i in range(n):
        am = 2 * math.pi * i / n
        rot = Matrix.Rotation(-am, 3, 'Y')
        for r0, r1, m in ((R - 0.55, R + 0.2, 'paddle_dry'), (R + 0.2, R + 0.85, 'paddle_wet')):
            rm = (r0 + r1) / 2
            o.box((c.x + rm * math.cos(am), c.y, c.z + rm * math.sin(am)), (r1 - r0, width + 0.3, 0.16), m, rot)
    o.cyl(Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, 'X'), 0.85, 0.85, width + 0.4, 8, 'wood')
    o.cyl(Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, 'X'), 0.25, 0.25, width + 6.0, 6, 'metal')
    for side in (-1, 1):
        o.cyl(Matrix.Translation(c + V((0, side * (width / 2 + 0.2), 0))) @ Matrix.Rotation(math.pi / 2, 4, 'X'),
              1.05, 1.05, 0.12, 8, 'metal')


# ------------------------------------------------------------------------------------------------ 5. Most Maga

def crystal_oct(o, c, r, h, m='crystal'):
    o.cyl(Matrix.Translation(c + V((0, 0, h / 4))), r, 0.0, h / 2, 4, m)
    o.cyl(Matrix.Translation(c - V((0, 0, h / 4))) @ Matrix.Rotation(math.pi, 4, 'X'), r, 0.0, h / 2, 4, m)


def mage():
    B = Ctx('city_bridge_mage_01')
    o = B.main
    rr = random.Random(505)
    L, W = 66.0, 7.0
    hw = W / 2
    X0, X1 = -L / 2, L / 2
    XW, XR = -28.0, 23.0

    def top(x):
        if x <= XW:
            return 14.0
        if x <= 22.0:
            t = (x - XW) / 50.0
            return 14.0 + 6.0 * (3 * t * t - 2 * t ** 3) + 1.1 * math.sin(math.pi * t)
        if x <= 26.0:
            return 20.0 + 2.0 * (x - 22.0) / 4.0
        return 22.0

    def ground(x):
        return 14.0 if x < XW else (22.0 if x > XR else -0.6)

    spans = []
    for i in range(5):
        xa = -27.6 + i * 10.0
        xb = xa + 8.6
        zs = top((xa + xb) / 2) - 4.3 - 0.95
        spans.append(Span(xa, xb, zs, 'round', 1.0, 11, 0.6))
    body(o, X0, X1, top, spans, W, step=2.0, m_face='stone_b', m_soffit='stone_a', m_end='stone_a', m_top='joint')
    for sgn in (-1, 1):
        yf = sgn * hw
        for s in spans:
            voussoirs(o, s, yf, sgn, depth=0.3, out=0.08, tones=('stone_a', 'stone_c'), m_key='stone_dark')
        xs = samples(X0, X1, 2.0, [XW, 22.0, 26.0])
        sweep(o, side_path(xs, top, yf, sgn, -0.55), [(-0.08, 0), (0.14, 0), (0.14, 0.2), (-0.08, 0.2)], 'stone_a')
    # slender piers: fins (small cutwaters) and wet bands
    for i in range(4):
        pa, pb = spans[i].xb, spans[i + 1].xa
        xc = (pa + pb) / 2
        zf = min(spans[i].zs, spans[i + 1].zs) - 0.8
        for sgn in (-1, 1):
            yf = sgn * hw
            fin = [(pa, yf), (xc, yf + sgn * 1.3), (pb, yf)]
            if sgn < 0:
                fin = list(reversed(fin))
            vprism(o, fin, -3.0, zf, 'stone_a')
            o.cyl(Matrix.Translation((xc, yf + sgn * 0.45, zf + 0.5)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.95,
                  0.05, 1.0, 4, 'stone_a')
        wet_band(o, [(pa, -hw - 1.3), (pb, -hw - 1.3), (pb, hw + 1.3), (pa, hw + 1.3)], -0.6, 0.8, 0.05)
        # magic lantern on the pier, alternating sides
        sgn = 1 if i % 2 == 0 else -1
        y = sgn * (hw - 0.25)
        zt = top(xc)
        o.box((xc, y, zt + 0.6), (0.7, 0.7, 1.2), 'stone_b')
        o.cyl(Matrix.Translation((xc, y, zt + 2.8)), 0.16, 0.1, 3.4, 6, 'stone_a')
        for k in range(3):
            a = 2 * math.pi * k / 3
            o.box((xc + 0.38 * math.cos(a), y + 0.38 * math.sin(a), zt + 4.85), (0.1, 0.1, 1.1), 'metal',
                  Matrix.Rotation(0.35, 3, V((-math.sin(a), math.cos(a), 0))))
        o.cyl(Matrix.Translation((xc, y, zt + 4.45)), 0.3, 0.2, 0.18, 6, 'metal')
        crystal_oct(o, V((xc, y, zt + 5.15)), 0.32, 1.1)
        B.light((xc, y, zt + 5.15), RUNE, 18, 1.2)
    # delicate balustrade: plinth, slim posts, top rail with a glowing rune line, diamond runes on the plinth
    for sgn in (-1, 1):
        yf = sgn * hw
        xs = samples(X0 + 0.6, X1 - 0.6, 2.0, [XW, 22.0, 26.0])
        sweep(o, side_path(xs, top, yf, sgn), [(0.06, -0.3), (0.06, 0.35), (-0.45, 0.35), (-0.45, -0.3)],
              ['stone_a', 'stone_b', 'stone_a', 'stone_a'])
        sweep(o, side_path(xs, top, yf, sgn), [(0.06, 1.05), (0.06, 1.25), (-0.5, 1.25), (-0.5, 1.05)], 'stone_b')
        # broken rune line on the stone rail: 0.8 long marks every 2 studs
        xr = xs[0] + 0.6
        while xr < xs[-1] - 0.9:
            ya_, yb_ = sorted((yf - sgn * 0.12, yf - sgn * 0.32))
            slope_box(o, xr, xr + 0.8, ya_, yb_, top(xr) + 1.22, top(xr + 0.8) + 1.22, top(xr) + 1.31,
                      top(xr + 0.8) + 1.31, 'rune')
            xr += 2.0
        x = xs[0] + 0.4
        k = 0
        while x < xs[-1] - 0.3:
            z = top(x)
            o.box((x, yf - sgn * 0.2, z + 0.7), (0.2, 0.2, 0.75), 'stone_a')
            if k % 2 == 1:
                diamond(o, (x - 0.7, yf + sgn * 0.06, z + 0.03), 'y', 0.36, sgn * 0.04, 'rune')
                diamond(o, (x - 0.7, yf - sgn * 0.45, z + 0.03), 'y', 0.3, -sgn * 0.04, 'rune')
            x += 1.4
            k += 1
    # deck of stone slabs with dark joints, two per row, staggered
    hd = hw - 0.47
    x = X0 + 0.7
    row = 0
    while x < X1 - 0.8:
        xb = min(x + rr.uniform(1.6, 2.2), X1 - 0.8)
        if not (21.8 < (x + xb) / 2 < 26.2):
            split = (0.45 if row % 2 else -0.45) + rr.uniform(-0.2, 0.2)
            m1 = pick(rr, [('stone_a', 0.5), ('stone_b', 0.3), ('stone_c', 0.2)])
            m2 = pick(rr, [('stone_a', 0.5), ('stone_b', 0.3), ('stone_c', 0.2)])
            tile(o, x + 0.06, xb - 0.06, -hd, split - 0.06, top, 0.05, m1)
            tile(o, x + 0.06, xb - 0.06, split + 0.06, hd, top, 0.05, m2)
        x = xb
        row += 1
    # steps up onto the rock
    for k in range(4):
        a, b = 22.0 + k, 23.0 + k
        o.box(((a + b) / 2, 0, (top(a) - 0.3 + top(b)) / 2), (1.0, W - 1.0, top(b) - top(a) + 0.3),
              'stone_b' if k % 2 else 'stone_a')
    # rune gate on the rock: two obelisks with crystals and a thin pointed arch
    gx = 29.0
    for sy in (-1, 1):
        y = sy * 3.0
        o.box((gx, y, 22.0 + 0.6), (1.7, 1.7, 1.2), 'stone_a')
        o.box((gx, y, 22.0 + 1.3), (1.5, 1.5, 0.2), 'stone_b')
        o.cyl(Matrix.Translation((gx, y, 22.0 + 5.9)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.85, 0.45, 9.0, 4,
              'stone_b')
        o.cyl(Matrix.Translation((gx, y, 22.0 + 10.9)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.52, 0.0, 1.0, 4,
              'stone_a')
        for z in (24.0, 26.2, 28.4, 30.6):
            diamond(o, (gx - 0.7 + (z - 24.0) * 0.031, y, z), 'x', 0.38, -0.04, 'rune')
        crystal_oct(o, V((gx, y, 22.0 + 12.7)), 0.45, 1.6)
        B.light((gx, y, 22.0 + 12.7), RUNE, 20, 1.3)
        # west landing obelisks (no light)
        o.box((XW - 0.6, sy * (hw + 0.2), 14.0 + 0.4), (1.1, 1.1, 0.8), 'stone_a')
        o.cyl(Matrix.Translation((XW - 0.6, sy * (hw + 0.2), 14.0 + 2.4)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.6,
              0.35, 3.4, 4, 'stone_b')
        o.cyl(Matrix.Translation((XW - 0.6, sy * (hw + 0.2), 14.0 + 4.4)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.38,
              0.0, 0.6, 4, 'stone_a')
        diamond(o, (XW - 0.6 + 0.5, sy * (hw + 0.2), 14.0 + 2.6), 'x', 0.3, 0.04, 'rune')
    arc = []
    for i in range(11):
        t = i / 10
        y = -3.0 + 6.0 * t
        z = 22.0 + 10.3 + 3.3 * math.sin(math.pi * t) ** 0.7
        arc.append((gx, y, z))
    sweep(o, arc, [(0.25, -0.3), (0.25, 0.3), (-0.25, 0.3), (-0.25, -0.3)], 'stone_b')
    diamond(o, (gx - 0.27, 0, 22.0 + 13.3), 'x', 0.7, -0.05, 'rune')
    diamond(o, (gx + 0.27, 0, 22.0 + 13.3), 'x', 0.7, 0.05, 'rune')
    B.info = dict(L=L, W=W, z_west=14.0, z_east=22.0, deck_max=22.0, channel=XR - XW,
                  note='rises 14 -> 20 over the lake, 4 steps to 22 on the rock, rune gate at x 29')
    return B


# ------------------------------------------------------------------------------------------------ assemble

LAYOUT = [  # name, builder, Y position in the render scene / GLB, (west edge, east edge, west h, east h)
    ('mill', mill, -250.0, (-25.0, 25.0, 5.0, 3.0)),
    ('merchant', merchant, -125.0, (-14.0, 14.0, 4.0, 3.0)),
    ('royal', royal, 0.0, (-14.0, 14.0, 14.0, 4.0)),
    ('castle', castle, 125.0, (-22.0, 22.0, 14.0, 4.0)),
    ('mage', mage, 250.0, (-28.0, 23.0, 14.0, 22.0)),
]


def build():
    clear()
    materials()
    ctxs = []
    for name, fn, y, banks in LAYOUT:
        if ONLY and name not in ONLY.split(','):
            continue
        B = fn()
        B.build(V((0, y, 0)))
        B.y = y
        B.banks = banks
        B.key = name
        ctxs.append(B)
    return ctxs


def tri_count(root):
    n = 0
    for c in root.children_recursive:
        if c.type == 'MESH':
            n += sum(len(p.vertices) - 2 for p in c.data.polygons)
    return n


def export(ctxs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for B in ctxs:
        B.root.select_set(True)
        for c in B.root.children_recursive:
            c.select_set(True)
    bpy.context.view_layer.objects.active = ctxs[0].root
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_extras=True)



# ------------------------------------------------------------------------------------------------ render scene (not exported)

SUN_AZ, SUN_EL = math.radians(-35), math.radians(7)
SUN_DIR = (math.cos(SUN_EL) * math.cos(SUN_AZ), math.cos(SUN_EL) * math.sin(SUN_AZ), math.sin(SUN_EL))


def world_dusk():
    sc = bpy.context.scene
    world = bpy.data.worlds.new('dusk')
    sc.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (*lin('#3A4A6A'), 1)
    el[1].position, el[1].color = 0.45, (*lin('#1A2236'), 1)
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    dot = nt.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    nt.links.new(tc.outputs['Generated'], dot.inputs[0])
    dot.inputs[1].default_value = SUN_DIR
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.use_clamp = True
    nt.links.new(dot.outputs['Value'], pw.inputs[0])
    pw.inputs[1].default_value = 6.0
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(pw.outputs[0], mix.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['A'])
    mix.inputs['B'].default_value = (*lin('#9A7468'), 1)
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 4.0
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(mix.outputs['Result'], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    # mist for distance haze
    try:
        sc.world.mist_settings.start = 150
        sc.world.mist_settings.depth = 900
    except Exception:
        pass


def water_material():
    m = bpy.data.materials.new('r_water')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*lin('#0E1C2C'), 1)
    b.inputs['Roughness'].default_value = 0.06
    b.inputs['Specular IOR Level'].default_value = 0.7
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.08, 0.025, 0.08)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 6.0
    nz.inputs['Detail'].default_value = 3.0
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.12
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    MAT['r_water'] = m
    RBX['r_water'] = 'Water'


def env(ctxs):
    mat('r_grass', '#557A45', 'Grass', 0.95)
    mat('r_grass2', '#3F6136', 'Grass', 0.95)
    mat('r_pave', '#7E7B76', 'Cobblestone', 0.9)
    mat('r_pave2', '#6E6B66', 'Cobblestone', 0.9)
    mat('r_wall', '#7F7D79', 'Slate', 0.9)
    mat('r_wall2', '#6A6865', 'Slate', 0.9)
    mat('r_wet', '#3E4144', 'Slate', 0.5)
    mat('r_coping', '#A7A49D', 'Slate', 0.9)
    mat('r_bed', '#141A1E', 'Ground', 1.0)
    mat('r_plaster', '#CFC7B6', 'Plaster', 0.9)
    mat('r_plaster2', '#BDB4A2', 'Plaster', 0.9)
    mat('r_beam', '#3B2A1F', 'Wood', 0.85)
    mat('r_roof', '#343B47', 'Slate', 0.7)
    mat('r_roof2', '#4B3A35', 'Slate', 0.7)
    mat('r_win', WARM, 'Neon', 0.5, emit=WARM, estr=6.0)
    mat('r_windark', '#1A1E26', 'Glass', 0.3)
    mat('r_rock', '#5C6168', 'Rock', 0.95)
    mat('r_rock2', '#4E545B', 'Rock', 0.95)
    mat('r_pine1', '#24442F', 'SmoothPlastic', 0.9)
    mat('r_pine2', '#203C2A', 'SmoothPlastic', 0.9)
    mat('r_trunk', '#3B2A1F', 'Wood', 0.9)
    mat('r_peak', '#56637F', 'Rock', 0.95)
    mat('r_peak2', '#617090', 'Rock', 0.95)
    mat('r_snow', '#C2CCDE', 'Snow', 0.8)
    mat('r_violet', '#7A6CFF', 'Neon', 0.3, emit='#7A6CFF', estr=6.0)
    water_material()
    rr = random.Random(77)
    g = Mesh('render_env')
    # water and river bed
    g.face([(-700, -700, 0), (700, -700, 0), (700, 700, 0), (-700, 700, 0)], 'r_water')
    g.face([(-700, -700, -4), (700, -700, -4), (700, 700, -4), (-700, 700, -4)], 'r_bed')
    ys = [B.y for B in ctxs]
    bounds = [-900.0] + [(a + b) / 2 for a, b in zip(ys, ys[1:])] + [900.0]
    for i, B in enumerate(ctxs):
        y0, y1 = bounds[i], bounds[i + 1]
        xw, xe, hw_, he = B.banks
        for side, xedge, h in ((-1, xw, hw_), (1, xe, he)):
            rock = B.key == 'mage' and side > 0
            far = xedge + side * 900
            xa, xb = min(xedge, far), max(xedge, far)
            if rock:
                # the Mage Rock: jagged cliff, grass top, a stand-in spire (the real Iglica is a separate model)
                pts = []
                for k in range(26):
                    t = k / 25
                    yy = y0 + 18 + (y1 - y0 - 36) * t
                    pts.append((xedge + rr.uniform(-1.5, 2.5) + 6 * math.sin(t * math.pi) ** 4, yy))
                pts += [(xedge + 95, y1 - 30), (xedge + 95, y0 + 30)]
                vprism(g, pts, -4.0, h, 'r_rock', 'r_grass2')
                for k in range(40):
                    t = rr.random()
                    yy = y0 + 22 + (y1 - y0 - 44) * t
                    zz = rr.uniform(0, h - 2)
                    g.ico(Matrix.Translation((xedge + rr.uniform(-0.5, 1.5), yy, zz)) @
                          Matrix.Diagonal((rr.uniform(1.5, 3), rr.uniform(2, 5), rr.uniform(1.5, 3.5), 1)),
                          'r_rock2' if k % 2 else 'r_rock', 0, 0.2, k)
                sx, sy = xedge + 40, B.y + 6
                g.cyl(Matrix.Translation((sx, sy, h + 2)), 13, 13, 4, 16, 'r_wall')
                g.cyl(Matrix.Translation((sx, sy, h + 26)), 7.0, 5.6, 46, 12, 'r_wall')
                g.cyl(Matrix.Translation((sx, sy, h + 49.5)), 7.0, 7.4, 2, 12, 'r_coping')
                g.cyl(Matrix.Translation((sx, sy, h + 58)), 7.8, 0.0, 16, 12, 'r_roof')
                for k in range(6):
                    a = 2 * math.pi * k / 6 + 0.3
                    for zz in (h + 12, h + 24, h + 38):
                        g.box((sx + 6.2 * math.cos(a), sy + 6.2 * math.sin(a), zz), (1.0, 1.0, 2.6),
                              'r_violet' if (k + int(zz)) % 3 == 0 else 'r_win')
                continue
            vprism(g, [(xa, y0), (xb, y0), (xb, y1), (xa, y1)], -4.0, h, 'r_wall', 'r_grass')
            # wet band and course stripes on the bulwark face
            g.box((xedge + side * -0.06, (y0 + y1) / 2, 0.2), (0.12, y1 - y0, 1.6), 'r_wet')
            z = 1.0
            k = 0
            while z < h - 0.6:
                g.box((xedge - side * 0.05, (y0 + y1) / 2, z + 0.5), (0.1, y1 - y0 - 0.2, 0.92),
                      'r_wall2' if k % 2 else 'r_wall')
                z += 1.0
                k += 1
            g.box((xedge + side * 0.35, (y0 + y1) / 2, h + 0.15), (1.1, y1 - y0, 0.3), 'r_coping')
            # promenade along the water, road from the bridge
            g.face([(xedge + side * 0.9, y0, h + 0.31), (xedge + side * 8.0, y0, h + 0.31),
                    (xedge + side * 8.0, y1, h + 0.31), (xedge + side * 0.9, y1, h + 0.31)], 'r_pave')
            ex = B.info['L'] / 2
            rw = B.info['W'] / 2 + 1
            g.face([(xedge + side * 8.0, B.y - rw, h + 0.32), (side * (ex + 70), B.y - rw, h + 0.32),
                    (side * (ex + 70), B.y + rw, h + 0.32), (xedge + side * 8.0, B.y + rw, h + 0.32)], 'r_pave2')
            # railing on the bulwark (gap at the bridge)
            yy = y0 + 1.5
            while yy < y1 - 1.5:
                if abs(yy - B.y) > rw + 1:
                    g.box((xedge + side * 0.4, yy, h + 0.9), (0.18, 0.18, 1.3), 'r_beam')
                    if abs(yy + 3 - B.y) > rw + 1 and yy + 3 < y1 - 1.5:
                        g.box((xedge + side * 0.4, yy + 1.5, h + 1.45), (0.14, 3.0, 0.16), 'r_beam')
                yy += 3.0
            # houses along the promenade, facing the river
            yy = max(y0, B.y - 200) + 4
            while yy < min(y1, B.y + 200) - 10:
                wd = rr.uniform(9, 13)
                clear_view = side > 0 and B.y - 60 < yy + wd / 2 < B.y - 6   # keep the aerial camera's view open
                if abs(yy + wd / 2 - B.y) > rw + 8 and not clear_view:
                    house(g, rr, xedge + side * (8.5 + rr.uniform(0.0, 2.0)), yy + wd / 2, h, side, wd)
                    if rr.random() < 0.6:
                        house(g, rr, xedge + side * (24 + rr.uniform(0, 4)), yy + wd / 2 + rr.uniform(-2, 2),
                              h + rr.uniform(0, 3), side, wd * rr.uniform(0.8, 1.0))
                yy += wd + rr.uniform(0.5, 2.5)
            # pines behind the houses
            for k in range(22):
                x = xedge + side * rr.uniform(45, 160)
                y = rr.uniform(max(y0, B.y - 220) + 5, min(y1, B.y + 220) - 5)
                if abs(y - B.y) < rw + 6:
                    continue
                hh = rr.uniform(14, 26)
                m = rr.choice(['r_pine1', 'r_pine2'])
                g.cyl(Matrix.Translation((x, y, h + 1.2)), 0.5, 0.4, 2.4, 5, 'r_trunk')
                for r0, zz, hk in ((0.36, 0.18, 0.45), (0.28, 0.42, 0.4), (0.18, 0.66, 0.34)):
                    g.cyl(Matrix.Translation((x, y, h + hh * zz + hh * hk / 2)), hh * r0, 0.0, hh * hk, 7, m)
    # distant snowy peaks
    for k in range(22):
        a = 2 * math.pi * k / 22 + rr.uniform(-0.08, 0.08)
        d = rr.uniform(1000, 1400)
        cx, cy = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(380, 620)
        r = h * rr.uniform(0.55, 0.8)
        n = 7
        base = [g.bm.verts.new((cx + r * math.cos(2 * math.pi * i / n + rr.uniform(-0.2, 0.2)),
                                cy + r * math.sin(2 * math.pi * i / n + rr.uniform(-0.2, 0.2)), -5)) for i in range(n)]
        sl = rr.uniform(0.55, 0.65)
        mid = [g.bm.verts.new((cx + (1 - sl) * r * rr.uniform(0.8, 1.15) * math.cos(2 * math.pi * i / n + 0.2),
                               cy + (1 - sl) * r * rr.uniform(0.8, 1.15) * math.sin(2 * math.pi * i / n + 0.2),
                               h * sl * rr.uniform(0.9, 1.1))) for i in range(n)]
        tip = g.bm.verts.new((cx + rr.uniform(-20, 20), cy + rr.uniform(-20, 20), h))
        mr = g.mi('r_peak' if k % 2 else 'r_peak2')
        ms = g.mi('r_snow')
        for i in range(n):
            i2 = (i + 1) % n
            g.bm.faces.new((base[i], base[i2], mid[i2], mid[i])).material_index = mr
            g.bm.faces.new((mid[i], mid[i2], tip)).material_index = ms
    return g.build(export=False)


def house(g, rr, x_front, yc, z, side, wd):
    """Simple town house; front (river side) at x_front, body extends away from the river (side = +-1)."""
    dp = rr.uniform(8, 11)
    h = rr.uniform(8, 12)
    xc = x_front + side * dp / 2
    g.box((xc, yc, z + 0.6), (dp + 0.4, wd + 0.4, 1.2), 'r_wall2')
    g.box((xc, yc, z + 1.2 + h / 2), (dp, wd, h), rr.choice(['r_plaster', 'r_plaster2']))
    # gable roof along x (gable faces the river)
    rh = rr.uniform(5, 7)
    zt = z + 1.2 + h
    roof = rr.choice(['r_roof', 'r_roof', 'r_roof2'])
    for s in (-1, 1):
        hexa8(g, [(x_front - side * 0.8, yc + s * (wd / 2 + 0.8), zt - 0.4), (x_front + side * (dp + 0.8), yc + s * (wd / 2 + 0.8), zt - 0.4),
                  (x_front + side * (dp + 0.8), yc, zt + rh), (x_front - side * 0.8, yc, zt + rh),
                  (x_front - side * 0.8, yc + s * (wd / 2 + 0.8), zt - 0.1), (x_front + side * (dp + 0.8), yc + s * (wd / 2 + 0.8), zt - 0.1),
                  (x_front + side * (dp + 0.8), yc, zt + rh + 0.3), (x_front - side * 0.8, yc, zt + rh + 0.3)], roof)
    # gable triangle
    xf = x_front - side * 0.02
    v = [g.bm.verts.new((xf, yc - wd / 2, zt)), g.bm.verts.new((xf, yc + wd / 2, zt)), g.bm.verts.new((xf, yc, zt + rh - 0.2))]
    g.bm.faces.new(v).material_index = g.mi('r_plaster')
    # beams and windows on the front
    for zz in (z + 1.2, z + 1.2 + h * 0.5, zt):
        g.box((x_front - side * 0.08, yc, zz), (0.2, wd, 0.35), 'r_beam')
    for yy in (yc - wd / 2 + 0.2, yc + wd / 2 - 0.2):
        g.box((x_front - side * 0.08, yy, z + 1.2 + h / 2), (0.2, 0.4, h), 'r_beam')
    for fl in (0.27, 0.72):
        for k in range(2):
            yy = yc + (k - 0.5) * wd * 0.48
            m = 'r_win' if rr.random() < 0.55 else 'r_windark'
            g.box((x_front - side * 0.1, yy, z + 1.2 + h * fl), (0.15, 1.4, 1.9), m)
            g.box((x_front - side * 0.15, yy, z + 1.2 + h * fl), (0.1, 1.7, 0.18), 'r_beam')
    g.box((x_front - side * 0.12, yc, zt + rh * 0.45), (0.12, 1.0, 1.2), 'r_win' if rr.random() < 0.5 else 'r_windark')


def lights(ctxs):
    sc = bpy.context.scene
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 3.0
    sun.color = (1.0, 170 / 255, 120 / 255)
    sun.angle = math.radians(2.0)
    so = bpy.data.objects.new('sun', sun)
    so.rotation_euler = (math.pi / 2 - SUN_EL, 0, SUN_AZ + math.pi / 2)
    sc.collection.objects.link(so)
    k = 0
    for B in ctxs:
        for p, col, rng, br in B.lights:
            L = bpy.data.lights.new(f'pt{k}', 'POINT')
            c = lin(col)
            L.color = c
            L.energy = 420 if col != RUNE else 140
            L.shadow_soft_size = 0.3
            ob = bpy.data.objects.new(f'pt{k}', L)
            ob.location = p + V((0, B.y, 0))
            sc.collection.objects.link(ob)
            k += 1
    # fill: cold sky bounce
    sc.view_settings.view_transform = 'Standard'
    try:
        sc.view_settings.look = 'None'
    except Exception:
        pass
    sc.view_settings.exposure = 0.6


def camera(loc, target, lens, ortho=None):
    data = bpy.data.cameras.new('cam')
    data.lens = lens
    data.clip_end = 6000
    if ortho:
        data.type = 'ORTHO'
        data.ortho_scale = ortho
    cam = bpy.data.objects.new('cam', data)
    cam.location = loc
    cam.rotation_euler = (V(target) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


EYE = {   # camera loc, target (relative to the bridge), lens
    'merchant': ((17.0, -2.5, 9.2), (-6.0, 1.0, 9.4), 22),
    'royal': ((31.0, -1.8, 9.6), (-14.0, 0.5, 15.5), 22),
    'castle': ((30.0, 1.5, 10.6), (-27.0, -0.5, 18.0), 22),
    'mill': ((31.0, 2.6, 10.2), (-10.0, -4.0, 7.2), 22),
    'mage': ((-31.5, 0.8, 19.6), (20.0, -0.4, 23.0), 22),
}
SIDE = {
    'merchant': ((6.0, -37.0, 2.4), (-1.0, 0.0, 4.6), 24),
    'royal': ((6.0, -45.0, 3.0), (-2.0, 0.0, 8.8), 24),
    'castle': ((8.0, -52.0, 4.0), (-1.0, 0.0, 12.0), 24),
    'mill': ((-2.0, -37.0, 3.0), (6.0, 0.0, 5.6), 24),
    'mage': ((8.0, -58.0, 6.0), (2.0, 0.0, 15.0), 24),
}
AERIAL = {
    'merchant': ((28.0, -40.0, 34.0), (0.0, 0.0, 4.0), 26),
    'royal': ((32.0, -48.0, 38.0), (-3.0, 0.0, 9.0), 26),
    'castle': ((36.0, -58.0, 42.0), (-5.0, 0.0, 12.0), 26),
    'mill': ((38.0, -58.0, 40.0), (2.0, 0.0, 4.0), 26),
    'mage': ((34.0, -56.0, 46.0), (-2.0, 0.0, 16.0), 26),
}
NAMES = {'merchant': 'Most Kupiecki', 'royal': 'Most Królewski', 'castle': 'Most Zamkowy', 'mill': 'Most Młyński',
         'mage': 'Most Maga'}
TILE_ORDER = ['merchant', 'royal', 'castle', 'mill', 'mage']
TILE_SIZE = {'merchant': (640, 360), 'royal': (640, 360), 'castle': (427, 360), 'mill': (426, 360),
             'mage': (427, 360)}


def setup_cycles(samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_percentage = RES


def render_to(path, size):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('rendered', path, flush=True)


def silhouette_mode():
    sc = bpy.context.scene
    sil = bpy.data.materials.new('silhouette')
    sil.use_nodes = True
    b = sil.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    b.inputs['Roughness'].default_value = 1.0
    b.inputs['Specular IOR Level'].default_value = 0.0
    bpy.context.view_layer.material_override = sil
    nt = sc.world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.86, 0.86, 0.82, 1)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs[0], out.inputs[0])
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.0
    sc.cycles.samples = 4
    sc.cycles.use_denoising = False
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT' or ob.name.startswith('render_'):
            ob.hide_render = True


def compose(tiles, out_path, title):
    from PIL import Image, ImageDraw, ImageFont
    canvas = Image.new('RGB', (1280, 720), (20, 24, 34))
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
        small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
    except Exception:
        font = small = ImageFont.load_default()
    x, y = 0, 0
    for i, key in enumerate(TILE_ORDER):
        im = Image.open(tiles[key]).convert('RGB')
        canvas.paste(im, (x, y))
        d = ImageDraw.Draw(canvas, 'RGBA')
        label = NAMES[key]
        tw = d.textlength(label, font=font)
        d.rectangle((x + 8, y + im.height - 34, x + 20 + tw, y + im.height - 8), fill=(10, 14, 24, 170))
        d.text((x + 14, y + im.height - 31), label, font=font, fill=(240, 226, 200))
        x += im.width
        if i == 1:
            x, y = 0, 360
    d = ImageDraw.Draw(canvas, 'RGBA')
    tw = d.textlength(title, font=small)
    d.rectangle((1280 - tw - 22, 6, 1274, 28), fill=(10, 14, 24, 170))
    d.text((1280 - tw - 14, 9), title, font=small, fill=(220, 220, 230))
    canvas.save(out_path)
    print('composed', out_path, flush=True)


def render_all(ctxs, shots):
    envroot = env(ctxs)
    lights(ctxs)
    world_dusk()
    setup_cycles(SAMPLES)
    by = {B.key: B for B in ctxs}
    tmp = os.path.join(OUT, '_tiles')
    os.makedirs(tmp, exist_ok=True)
    for shot in shots:
        if shot in ('1', '2', '3'):
            table = {'1': EYE, '2': SIDE, '3': AERIAL}[shot]
            tiles = {}
            for key in TILE_ORDER:
                B = by[key]
                loc, tgt, lens = table[key]
                camera(V(loc) + V((0, B.y, 0)), V(tgt) + V((0, B.y, 0)), lens)
                p = os.path.join(tmp, f'{VERSION}_{shot}_{key}.png')
                render_to(p, TILE_SIZE[key])
                tiles[key] = p
            compose(tiles, os.path.join(OUT, f'{VERSION}_{shot}.png'),
                    {'1': 'z oczu gracza na moście', '2': 'z boku, znad wody', '3': '3/4 z góry'}[shot])
        elif shot == '4':
            camera((95.0, -385.0, 120.0), (-8.0, 20.0, 0.0), 30)
            render_to(os.path.join(OUT, f'{VERSION}_4.png'), (1280, 720))
        elif shot.startswith('t'):    # single test tile: t<key><1|2>
            key, which = shot[1:-1], shot[-1]
            B = by[key]
            loc, tgt, lens = {'1': EYE, '2': SIDE, '3': AERIAL}[which][key]
            camera(V(loc) + V((0, B.y, 0)), V(tgt) + V((0, B.y, 0)), lens)
            render_to(os.path.join(tmp, f'test_{key}_{which}.png'), TILE_SIZE[key])
    if 's' in shots:
        silhouette_mode()
        tiles = {}
        for key in TILE_ORDER:
            B = by[key]
            L = B.info['L']
            camera((0, B.y - 300, 12), (0, B.y, 12), 50, ortho=L * 1.15)
            p = os.path.join(tmp, f'{VERSION}_4_{key}.png')
            render_to(p, TILE_SIZE[key])
            tiles[key] = p
        compose(tiles, os.path.join(OUT, f'{VERSION}_s.png'), 'sylwetki z boku')


if __name__ == '__main__' or True:
    ctxs = build()
    total = 0
    for B in ctxs:
        n = tri_count(B.root)
        total += n
        print('TRIS', B.name, n, 'lights', len(B.lights), B.info, flush=True)
        if '--parts' in argv:
            for c in sorted(B.root.children_recursive, key=lambda c: -len(c.data.polygons) if c.type == 'MESH' else 0):
                if c.type == 'MESH':
                    print('   ', c.name, sum(len(p.vertices) - 2 for p in c.data.polygons))
        if '--lights' in argv:
            for i, (p, col, rng, br) in enumerate(B.lights):
                print(f'  light_{i + 1:02d} ({p.x:.1f}, {p.y:.1f}, {p.z:.1f}) {col} range {rng} brightness {br}')
    print('TRIS total', total)
    os.makedirs(OUT, exist_ok=True)
    if '--no-export' not in argv:
        export(ctxs, os.path.join(OUT, f'{VERSION}.glb'))
    if SHOTS:
        render_all(ctxs, SHOTS)
