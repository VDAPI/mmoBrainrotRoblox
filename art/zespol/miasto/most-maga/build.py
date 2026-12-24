"""Most Maga v5 (miasto.most-maga, R25; v5 R26: cut crystals): the footbridge to the Mage's spire, 66 long, rebuilt from miasto.mosty v03 (`mage`,
branch zespol/miasto/mosty-v3, art/zespol/miasto/mosty/build.py; its helpers below are copied from there).

One root node city_bridge_mage_01, meshes `city_bridge_mage_01_<part>__<RobloxMaterial>`, lights as empties
`city_bridge_mage_01_light_NN`, as tools/kit/bridge_models.py reads them. Local frame (Blender): +X = east, along the
bridge (west end = the city's shore, 14; east end = the Mage's rock, 22), +Y = north, z up, origin = the bridge's middle
on the water. The deck's profile (`top`) must stay equal to mage_top() of bridge_models.py.

python3 art/zespol/miasto/most-maga/build.py [--out DIR] [--render 1,2,3] [--samples 48] [--width 1280] [--no-export]
    [--collide]     (writes v5_kolizje.txt from the exported GLB: hand-laid boxes checked against the model, see collide())
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


OUT = arg('--out', HERE)
SHOTS = [s for s in arg('--render', '').split(',') if s]
SAMPLES = int(arg('--samples', '48'))
WIDTH = int(arg('--width', '1280'))
VERSION = arg('--version', 'v5')
# ------------------------------------------------------------------------------------------------ materials, mesh builder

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
RUNE = '#7FB8FF'
RUNE_DIM = '#4A7FC4'
WARM = '#FFB35C'
V = Vector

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

def materials():
    mat('stone_a', '#8E8C88', 'Slate', 0.9)
    mat('stone_b', '#A7A49D', 'Slate', 0.88)
    mat('stone_c', '#7B7975', 'Slate', 0.9)
    mat('stone_dark', '#5E5C59', 'Slate', 0.92)
    mat('joint', '#4A4846', 'Slate', 0.95)        # mortar / joints between setts and slabs
    mat('stone_wet', '#45474A', 'Slate', 0.6)
    mat('moss', '#3F6136', 'Grass', 0.95)
    mat('metal', '#1E1E22', 'SmoothPlastic', 0.45, 0.6)
    mat('rune', RUNE_DIM, 'Neon', 0.3, emit=RUNE_DIM, estr=0.55)      # v5: darker, also every other facet of the crystals
    mat('lantern', WARM, 'Neon', 0.4, emit=WARM, estr=2.2)
    mat('crystal', RUNE, 'Neon', 0.2, emit=RUNE, estr=0.8)

def orient(bm):
    """Outward normals: every island (each piece is its own; open ones have only a face hidden in the stone missing) is made
    consistent, then turned so that its faces look away from its middle."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    seen = set()
    for f in list(bm.faces):
        if f in seen:
            continue
        island, stack = [], [f]
        seen.add(f)
        while stack:
            h = stack.pop()
            island.append(h)
            for e in h.edges:
                for n in e.link_faces:
                    if n not in seen:
                        seen.add(n)
                        stack.append(n)
        verts = {v for h in island for v in h.verts}
        mid = sum((v.co for v in verts), Vector()) / len(verts)
        if sum(h.calc_area() * h.normal.dot(h.calc_center_median() - mid) for h in island) < 0:
            bmesh.ops.reverse_faces(bm, faces=island)


class Mesh:
    """One Blender object built from bmesh pieces; every face carries a material by name."""

    def __init__(self, name, origin=(0, 0, 0)):
        self.name, self.origin = name, Vector(origin)
        self.bm = bmesh.new()
        self.slots = []
        self.decals = []   # (lone face, the way it must look)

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
        self.bm.faces.new(list(reversed(lo))).material_index = i
        for k in range(sides):
            k2 = (k + 1) % sides
            self.bm.faces.new((lo[k], lo[k2], hi[k2], hi[k])).material_index = i
            self.bm.faces.new((hi[k], hi[k2], tip)).material_index = i

    def build(self, shift=(0, 0, 0), export=True):
        """Split by material: one child mesh per material (= one Roblox MeshPart with one material), all parented
        to an empty named after the group whose location is the pivot (origin + shift)."""
        orient(self.bm)
        flip = [f for f, out in self.decals if f.normal.dot(out) < 0]
        bmesh.ops.reverse_faces(self.bm, faces=flip)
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
            assert ob.name == me.name == name
            ob.parent = root
            bpy.context.scene.collection.objects.link(ob)
            parts.append(ob)
        self.bm.free()
        root['parts'] = len(parts)
        return root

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

def pick(rr, table):
    x = rr.random()
    for m, p in table:
        x -= p
        if x <= 0:
            return m
    return table[-1][0]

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

# ------------------------------------------------------------------------------------------------ Most Maga v4

XW, XR = -28.0, 23.0            # the shore's edge, the rock's edge
L, W = 66.0, 13.8               # the roadway is 12 clear, a 0.9 parapet on each side
X0, X1 = -L / 2, L / 2
HW = W / 2
CLEAR = 6.0                     # the parapet's inner face
ROT45 = Matrix.Rotation(math.pi / 4, 4, 'Z')


def top(x):
    """The deck, unchanged since v01: tools/kit/bridge_models.py mage_top() repeats this formula."""
    if x <= XW:
        return 14.0
    if x <= 22.0:
        t = (x - XW) / 50.0
        return 14.0 + 6.0 * (3 * t * t - 2 * t ** 3) + 1.1 * math.sin(math.pi * t)
    if x <= 26.0:
        return 20.0 + 2.0 * (x - 22.0) / 4.0
    return 22.0


def square(o, x, y, z0, z1, s0, s1, m):
    """Square tapering shaft, sides s0 at z0 and s1 at z1."""
    o.cyl(Matrix.Translation((x, y, (z0 + z1) / 2)) @ ROT45, s0 / math.sqrt(2), s1 / math.sqrt(2), z1 - z0, 4, m)


def plate(o, quad, y0, y1, m):
    """Ashlar block on a wall: like hexa, without the face hidden in the wall (y0)."""
    a = [o.bm.verts.new((x, y0, z)) for x, z in quad]
    b = [o.bm.verts.new((x, y1, z)) for x, z in quad]
    i = o.mi(m)
    o.bm.faces.new(b).material_index = i
    for k in range(4):
        k2 = (k + 1) % 4
        o.bm.faces.new((a[k], b[k], b[k2], a[k2])).material_index = i


CUTS = random.Random(77)


def shard(o, base, axis, h, r, sides=5, foot=0.35, both=False):
    """A cut crystal: a prism of uneven facets, its end bevelled to a small slanted face off the axis (both = the lower end
    too; otherwise its open foot sits `foot` deep in the stone). Neon has no shading in the game, so the facets are told apart
    by two colours: every other one is `rune`, the darker blue."""
    q = V((0, 0, 1)).rotation_difference(V(axis).normalized()).to_matrix()
    base = V(base)
    tw = CUTS.uniform(0, 6.28)
    an = [tw + 2 * math.pi * (k + CUTS.uniform(-0.24, 0.24)) / sides for k in range(sides)]
    sl, off = CUTS.uniform(0, 6.28), r * 0.3

    def ring(rad, z, slant, shift=0.0):
        return [o.bm.verts.new(base + q @ V((r * rad * math.cos(a) + shift * math.cos(sl), r * rad * math.sin(a) + shift * math.sin(sl),
                                             z + slant * r * math.cos(a - sl)))) for a in an]
    rows = [ring(0.36, 0, 0.4, -off), ring(0.94, h * 0.26, 0.35)] if both else [ring(0.86, -foot, 0)]
    rows += [ring(1.0, h * 0.72, -0.5), ring(0.42, h - 0.2 * r, -0.45, off)]
    lit, dim = o.mi('crystal'), o.mi('rune')
    for j, (lo, hi) in enumerate(zip(rows, rows[1:])):
        for k in range(sides):
            k2 = (k + 1) % sides
            o.bm.faces.new((lo[k], lo[k2], hi[k2], hi[k])).material_index = lit if (k + (j == len(rows) - 2)) % 2 else dim
    o.bm.faces.new(rows[-1]).material_index = lit
    if both:
        o.bm.faces.new(list(reversed(rows[0]))).material_index = dim


def claw(o, x, y, a, pts, s, m='stone_dark'):
    """A stone claw: pts = (distance, z) of its outer edge from the foot up, its last point the tip; 7 triangles, open where it
    meets the crystal's foot."""
    d, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    c = V((x, y, 0))
    (u0, z0), (u1, z1), (u2, z2) = pts
    P = [c + d * u0 - t * s + V((0, 0, z0)), c + d * u0 + t * s + V((0, 0, z0)), c + d * u1 - t * s * 0.8 + V((0, 0, z1)),
         c + d * u1 + t * s * 0.8 + V((0, 0, z1)), c + d * u2 + V((0, 0, z2)), c + d * (u0 * 0.55) + V((0, 0, z0 + (z1 - z0) * 0.9))]
    v = [o.bm.verts.new(p_) for p_ in P]
    for f in ((0, 1, 3, 2), (2, 3, 4), (1, 5, 3), (3, 5, 4), (0, 2, 5), (2, 4, 5)):
        o.bm.faces.new([v[i] for i in f]).material_index = o.mi(m)


def rune_mark(o, c, axis, out, w, h, kind):
    """Broken rune on a wall, two or three slanted strokes (never crossing), flat quads a hair off the stone. axis = the wall's normal, out = +-1."""
    strokes = {
        0: [((-0.5, -0.5), (-0.5, 0.5)), ((-0.2, 0.42), (0.5, 0.05)), ((-0.2, -0.1), (0.5, -0.45))],
        1: [((-0.5, -0.2), (0.0, 0.5)), ((0.14, 0.4), (0.5, -0.2)), ((-0.2, -0.5), (0.25, -0.5))],
        2: [((-0.4, 0.5), (0.45, 0.12)), ((0.45, -0.1), (-0.4, -0.5))],
    }[kind % 3]
    t = 0.09
    for (ax, az), (bx, bz) in strokes:
        a, b = V((ax * w, az * h)), V((bx * w, bz * h))
        d = (b - a).normalized()
        n = V((-d.y, d.x)) * t
        q = [a - n, b - n, b + n, a + n]
        pts = [(c[0] + out * 0.06, c[1] + p.x, c[2] + p.y) if axis == 'x' else (c[0] + p.x, c[1] + out * 0.06, c[2] + p.y)
               for p in q]
        o.decals.append((o.face(pts, 'rune'), V((out, 0, 0) if axis == 'x' else (0, out, 0))))


CROWNS = random.Random(41)


def crown(o, x, y, z, r, h):
    """v5: a cluster of four cut crystals of uneven height and lean, grown out of a dark stone setting on the shaft's top z:
    a flared cup and four stone claws that reach over the crystals' feet. Returns the middle of the cluster."""
    square(o, x, y, z - 0.05, z + 0.3, r * 2.1, r * 2.75, 'stone_dark')
    h *= CROWNS.uniform(0.92, 1.1)
    z0, a0 = z + 0.3, CROWNS.uniform(0, 6.28)
    shard(o, (x + 0.08 * r, y, z0), (CROWNS.uniform(-0.1, 0.1), CROWNS.uniform(-0.1, 0.1), 1), h * 0.94, r * 0.56, 6)
    for k, (hh, rr, lean) in enumerate(((0.66, 0.4, 0.24), (0.5, 0.36, 0.42), (0.36, 0.3, 0.55))):
        a = a0 + k * 2.1 + CROWNS.uniform(-0.3, 0.3)
        d = V((math.cos(a), math.sin(a), 0))
        shard(o, V((x, y, z0)) + d * r * 0.62, d * lean + V((0, 0, 1)), h * hh * CROWNS.uniform(0.9, 1.1), r * rr)
    for k in range(4):
        q = CROWNS.uniform(0.85, 1.2)
        claw(o, x, y, math.pi / 2 * k + math.pi / 4, [(r * 1.45, z + 0.29), (r * 1.62, z + 0.3 + h * 0.15 * q), (r * 1.12, z + 0.3 + h * 0.34 * q)], r * 0.36)
    return V((x, y, z + 0.2 + h * 0.5))


def streaks(o, p, q, out, rr, z0=-0.8, lo=0.7, hi=2.0, off=0.05):
    """Damp on a wall from plan point p to q: one dark face over the water, its top ragged. out = the wall's normal."""
    p, q, out = V((*p, 0)), V((*q, 0)), V((*out, 0)).normalized()
    pts = [x + out * off + V((0, 0, z0)) for x in (p, q)]
    # flat-topped runs of uneven width and height, sloping into each other
    n = max(1, round((q - p).length / 2.2))
    w = [rr.uniform(0.6, 1.5) for _ in range(n)]
    t, tops = 0.0, []
    for k, x in enumerate(w):
        t1 = t + x / sum(w)
        z = lo + (hi - lo) * (rr.uniform(0.6, 1.0) if k % 2 else rr.uniform(0.0, 0.45))
        g = (t1 - t) * 0.14
        tops += [(t if k == 0 else t + g, z), (1.0 if k == n - 1 else t1 - g, z + rr.uniform(-0.12, 0.0))]
        t = t1
    pts += [p.lerp(q, u) + out * off + V((0, 0, z)) for u, z in reversed(tops)]
    o.decals.append((o.face(pts, 'stone_wet'), out))


def lantern(o, x, y, z, sgn):
    """A warm lantern on an iron arm: out of the obelisk's inner wall (y), towards the roadway."""
    yl = y - sgn * 0.75
    o.box((x, y - sgn * 0.38, z + 1.0), (0.2, 1.1, 0.2), 'metal')
    o.box((x, y + sgn * 0.02, z + 0.55), (0.45, 0.16, 1.3), 'metal')
    square(o, x, yl, z + 0.5, z + 1.0, 1.0, 0.2, 'metal')
    square(o, x, yl, z - 0.5, z + 0.5, 0.52, 0.72, 'lantern')
    square(o, x, yl, z - 0.7, z - 0.5, 0.4, 0.66, 'metal')
    for dx, dy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        o.box((x + dx * 0.33, yl + dy * 0.33, z), (0.1, 0.1, 1.04), 'metal')


def obelisk(o, x, y, z, h, s0, s1, base, faces):
    """Obelisk on a stepped plinth; runes down the faces [(axis, out)]; a crystal in claws on its top."""
    square(o, x, y, z - 0.3, z + 0.9, base, base, 'stone_a')
    square(o, x, y, z + 0.9, z + 1.5, base * 0.98, s0 + 0.15, 'stone_b')
    zm = z + 1.5 + h * 0.55
    sm = s0 + (s1 - s0) * 0.55
    square(o, x, y, z + 1.5, zm, s0, sm, 'stone_c')
    square(o, x, y, zm - 0.02, zm + 0.45, sm + 0.36, sm + 0.36, 'stone_dark')
    square(o, x, y, zm + 0.4, z + 1.5 + h, sm, s1, 'stone_a')
    for axis, out in faces:
        for k in range(2):
            t = (0.3, 0.76)[k]
            s = s0 + (s1 - s0) * t
            zz = z + 1.5 + h * t
            c = (x + out * s / 2, y, zz) if axis == 'x' else (x, y + out * s / 2, zz)
            rune_mark(o, c, axis, out, s * 0.46, h * 0.11, k + 1 if axis == 'x' else 2 * k)
    return crown(o, x, y, z + 1.5 + h, s1 * 0.5, s1 * 2.3)


def halfhex(xa, xb, ya, yb, sgn, cut):
    """Plan of a bastion on the sgn side, from ya (in the wall) out to yb, its outer corners cut."""
    p = [(xa, sgn * ya), (xb, sgn * ya), (xb, sgn * (yb - cut)), (xb - cut, sgn * yb), (xa + cut, sgn * yb),
         (xa, sgn * (yb - cut))]
    return p if sgn > 0 else list(reversed(p))


def courses(o, plan, z0, z1, h, tones=('stone_a', 'stone_c')):
    """Bastion of coursed stone: every second course 0.12 proud, so the joints read from the bank."""
    n = max(1, round((z1 - z0) / h))
    for k in range(n):
        a, b = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        vprism(o, grow_pts(plan, 0.12) if k % 2 else plan, a, b, tones[k % 2])


def mage():
    B = Ctx('city_bridge_mage_01')
    o = B.main
    rr = random.Random(505)
    # two great arches over the lake; the pier between them stands in the middle of the water
    spans = [Span(-26.6, -5.2, 4.6, 'round', 0.86, 15, 1.35), Span(0.2, 21.6, 7.4, 'round', 0.98, 15, 1.35)]
    body(o, X0, X1, top, spans, W, step=2.0, m_face='stone_c', m_soffit='stone_dark', m_end='stone_a', m_top='joint')

    def wall_ok(x, z):
        return z < top(x) - 0.8 and not any(s.inside(x, z, s.vw + 0.02) for s in spans)

    for sgn in (-1, 1):
        yf = sgn * HW
        for s in spans:
            voussoirs(o, s, yf, sgn, depth=0.3, out=0.22, key=1.5, tones=('stone_b', 'stone_a'), m_key='stone_dark')
        # ashlar in the spandrels: up to 10 blocks in each, in three tones, laid from the pier's or the bank's side
        for x0, x1 in ((-27.2, -17.2), (-14.6, -5.0), (0.0, 9.6), (12.2, 21.7)):
            blocks, z, row = [], 1.5, 0
            while z < 19.0:
                za, zb = z + 0.07, z + 1.13
                xs = [x0 + 0.1 * k for k in range(int(round((x1 - x0) * 10)) + 1)]
                free = [x for x in xs if wall_ok(x, za) and wall_ok(x, zb)]
                if free and free[-1] - free[0] > 0.8:
                    lo, hi = free[0], free[-1]
                    n = max(1, round((hi - lo) / 2.1))
                    cuts = [lo] + [lo + (hi - lo) * (k + rr.uniform(-0.2, 0.2)) / n for k in range(1, n)] + [hi]
                    blocks += [(xa + 0.06, xb - 0.06, za, zb) for xa, xb in zip(cuts, cuts[1:])
                               if xb - xa > 0.7 and all(wall_ok(x, zz) for x in (xa, (xa + xb) / 2, xb) for zz in (za, zb))]
                z += 1.2
                row += 1
            rr.shuffle(blocks)
            blocks = sorted(blocks, key=lambda b_: -(b_[1] - b_[0]))[:10]
            for k, (xa, xb, za, zb) in enumerate(blocks):
                plate(o, [(xa, za), (xb, za), (xb, zb), (xa, zb)], yf - sgn * 0.05, yf + sgn * rr.uniform(0.07, 0.17),
                      ('stone_a', 'stone_b', 'stone_dark')[k % 3])
        # the string course under the parapet
        xs = samples(X0, X1, 3.0, [XW, 22.0, 26.0])
        sweep(o, side_path(xs, top, yf, sgn, -0.75), [(-0.08, 0), (0.12, 0), (0.34, 0.22), (0.34, 0.45), (-0.08, 0.45)],
              'stone_b')

        # parapet: plinth, square posts, a heavy rail (inner face at CLEAR)
        xs = samples(X0 + 0.3, X1 - 0.3, 3.0, [XW, 22.0, 26.0])
        sweep(o, side_path(xs, top, yf, sgn), [(0.09, -0.45), (0.09, 0.5), (-0.9, 0.5), (-0.9, -0.45)],
              ['stone_a', 'stone_b', 'stone_a', 'stone_a'])
        sweep(o, side_path(xs, top, yf, sgn), [(0.1, 1.35), (0.1, 1.6), (-0.15, 1.78), (-0.75, 1.78), (-0.98, 1.6),
                                               (-0.98, 1.35)], 'stone_b')
        x, k = xs[0] + 0.5, 0
        while x < xs[-1] - 0.2:
            o.box((x, yf - sgn * 0.45, top(x) + 0.9), (0.62, 0.6, 1.0), 'stone_a' if k % 2 else 'stone_c')
            x += 1.84
            k += 1
        # runes: a few short dashes on the plinth's inner edge, only over the last 20 before the spire (none on the steps)
        for x in (14.4, 20.4, 26.9):
            ya, yb = sorted((sgn * (CLEAR - 0.42), sgn * (CLEAR - 0.18)))
            slope_box(o, x, x + 0.8, ya, yb, top(x) - 0.1, top(x + 0.8) - 0.1, top(x) + 0.12, top(x + 0.8) + 0.12, 'rune')

        # the great pier: cutwater, bastion, its niche of crystals over the water, the tall pylon on it
        cx = -2.5
        zd = top(cx)
        low = [(-5.0, sgn * 6.7), (0.0, sgn * 6.7), (0.0, sgn * 9.0), (cx, sgn * 11.2), (-5.0, sgn * 9.0)]
        low = low if sgn > 0 else list(reversed(low))
        courses(o, low, -3.0, 5.2, 1.65)
        cone = [o.bm.verts.new((px, py, 5.2)) for px, py in low]
        tip = o.bm.verts.new((cx, sgn * 8.2, 7.6))
        o.bm.faces.new(list(reversed(cone))).material_index = o.mi('stone_b')
        for k in range(5):
            o.bm.faces.new((cone[k], cone[(k + 1) % 5], tip)).material_index = o.mi('stone_b')
        g = grow_pts(low, 0.2)
        for k in range(5):
            (ax, ay), (bx, by) = g[k], g[(k + 1) % 5]
            if abs(ay) > 6.95 or abs(by) > 6.95:
                streaks(o, g[k], g[(k + 1) % 5], (by - ay, ax - bx), rr)
        vprism(o, grow_pts(low, 0.27), -0.3, 0.45, 'moss')
        courses(o, halfhex(-4.7, -0.3, 6.7, 9.3, sgn, 0.7), 5.0, zd - 0.7, 1.9)
        vprism(o, halfhex(-5.2, 0.2, 6.1, 9.8, sgn, 0.9), zd - 0.75, zd + 0.5, 'stone_b')
        # the niche: dark back, a pointed hood, three crystals growing out of a sill
        yn = sgn * 9.42
        hood = [(cx - 1.25, 9.4), (cx + 1.25, 9.4), (cx + 1.25, 12.4), (cx, 14.6), (cx - 1.25, 12.4)]
        plate5 = [o.bm.verts.new((x, yn - sgn * 0.15, z)) for x, z in hood]
        plate6 = [o.bm.verts.new((x, yn + sgn * 0.1, z)) for x, z in hood]
        for k in range(5):
            k2 = (k + 1) % 5
            o.bm.faces.new((plate5[k], plate5[k2], plate6[k2], plate6[k])).material_index = o.mi('stone_dark')
        o.bm.faces.new(plate6).material_index = o.mi('stone_dark')
        for (xa, za), (xb, zb) in (((-1.5, 9.2), (-1.5, 12.5)), ((-1.5, 12.5), (0, 15.1)), ((1.5, 12.5), (1.5, 9.2)),
                                   ((0, 15.1), (1.5, 12.5))):
            inx = -0.36 if xa + xb > 0 else 0.36
            hexa(o, [(cx + xa, za), (cx + xb, zb), (cx + xb + (inx if xb else 0), zb - (0 if xb else 0.62)),
                     (cx + xa + (inx if xa else 0), za - (0 if xa else 0.62))], yn - sgn * 0.2, yn + sgn * 0.5, 'stone_b')
        o.box((cx, yn + sgn * 0.45, 9.1), (3.5, 1.5, 0.5), 'stone_b')
        for dx, lean, h, r in ((-0.55, -0.3, 2.3, 0.3), (0.05, 0.04, 3.6, 0.42), (0.62, 0.32, 1.9, 0.27)):
            shard(o, V((cx + dx, yn + sgn * 0.55, 9.6)), (lean, sgn * 0.12, 1), h, r)
        yp = sgn * 7.75
        faces = [('x', -1), ('x', 1), ('y', sgn)]
        c = obelisk(o, cx, yp, zd + 0.5, 6.6, 1.75, 1.2, 2.6, faces)
        B.light(c, RUNE, 20, 1.3)

        # lesser pylons on corbels over the crowns of both arches
        for px in (-15.9, 10.9):
            z = top(px)
            plan = [(px - 1.15, sgn * 6.5), (px + 1.15, sgn * 6.5), (px + 1.15, sgn * 8.5), (px - 1.15, sgn * 8.5)]
            hexa8(o, [(px - 0.5, sgn * 6.6, z - 1.6), (px + 0.5, sgn * 6.6, z - 1.6), (px + 0.5, sgn * 7.3, z - 1.6),
                      (px - 0.5, sgn * 7.3, z - 1.6), *[(x, y, z - 0.5) for x, y in plan]], 'stone_a')
            vprism(o, plan if sgn > 0 else list(reversed(plan)), z - 0.5, z + 1.9, 'stone_b')
            square(o, px, sgn * 7.45, z + 1.9, z + 2.3, 1.9, 1.35, 'stone_a')
            square(o, px, sgn * 7.45, z + 2.3, z + 6.2, 1.25, 0.9, 'stone_c')
            crown(o, px, sgn * 7.45, z + 6.2, 0.44, 2.1)

        # the city end: two obelisks on buttresses that go down into the lake's wall
        ox = -30.0
        plan = halfhex(-32.2, -27.4, 6.6, 9.9, sgn, 0.6)
        courses(o, plan, -3.0, 13.4, 2.05)
        vprism(o, grow_pts(plan, 0.3), 13.4, 14.3, 'stone_b')
        for (ax, ay), (bx, by) in zip(plan, plan[1:] + plan[:1]):
            if abs(ay) > 6.7 or abs(by) > 6.7:
                streaks(o, (ax, ay), (bx, by), (by - ay, ax - bx), rr, off=0.16)
        c = obelisk(o, ox, sgn * 8.2, 14.4, 9.2, 2.1, 1.3, 3.1, faces)
        lantern(o, ox, sgn * (8.2 - 0.88), 20.0, sgn)
        B.light(c, RUNE, 20, 1.3)

        # the rock's end: buttress, and two stone horns that hold a crystal in the air between their tips
        plan = halfhex(21.8, 26.2, 6.6, 8.6, sgn, 0.6)
        courses(o, plan, -3.0, top(24.0) - 1.4, 2.1)
        vprism(o, grow_pts(plan, 0.25), top(24.0) - 1.4, top(24.0) - 0.5, 'stone_b')
        gx = 29.4
        square(o, gx, sgn * 8.0, 19.5, 23.4, 3.0, 3.0, 'stone_a')
        square(o, gx, sgn * 8.0, 23.4, 24.0, 2.9, 2.1, 'stone_b')
        horn = []
        n = 8
        for k in range(n + 1):
            t = k / n
            a = t * math.radians(74)
            y = 1.3 + 6.7 * math.cos(a) ** 1.15 if t else 8.0
            z = 24.0 + 12.6 * math.sin(a) / math.sin(math.radians(74))
            s = 1.9 * (1 - t) + 0.45 * t
            horn.append((y, z, s))
        rings = []
        for k, (y, z, s) in enumerate(horn):
            y0, z0, _ = horn[max(k - 1, 0)]
            y1, z1, _ = horn[min(k + 1, n)]
            d = V((y1 - y0, z1 - z0)).normalized() if k else V((0, 1))
            ny, nz = d.y, -d.x
            rings.append([(gx - s * 0.45, y - ny * s / 2, z - nz * s / 2), (gx + s * 0.45, y - ny * s / 2, z - nz * s / 2),
                          (gx + s * 0.45, y + ny * s / 2, z + nz * s / 2), (gx - s * 0.45, y + ny * s / 2, z + nz * s / 2)])
        for k in range(n):
            hexa8(o, [(p[0], sgn * p[1], p[2]) for p in rings[k] + rings[k + 1]],
                  'stone_dark' if k in (2, 5) else ('stone_a' if k % 2 else 'stone_b'))
        for k in (1, 4):
            y, z, s = [(p + q_) / 2 for p, q_ in zip(horn[k], horn[k + 1])]
            for out in (-1, 1):
                rune_mark(o, (gx + out * s * 0.46, sgn * y, z), 'x', out, s * 0.45, 0.95, 0 if k == 1 else 1)
        shard(o, V((gx, sgn * 9.3, 22.6)), (0.1, sgn * 0.25, 1), 3.4, 0.5, foot=0.6)
        shard(o, V((gx - 1.1, sgn * 9.3, 22.5)), (-0.3, sgn * 0.3, 1), 2.1, 0.34, foot=0.6)
    # the inner walls of the arches: damp over the water, a few proud blocks in the vault
    for s in spans:
        for x, out in ((s.xa, 1), (s.xb, -1)):
            streaks(o, (x, -HW + 0.1), (x, HW - 0.1), (out, 0), rr)
        nr = curve_normals(s.pts)
        for k, (i, y) in enumerate(((1, -3.9), (3, 1.2), (4, -1.6), (6, 3.6), (8, -3.4), (10, 0.4), (11, 3.9), (13, -1.0))):
            hw_ = rr.uniform(1.0, 1.6)
            a, b, na, nb = V(s.pts[i]), V(s.pts[i + 1]), V(nr[i]), V(nr[i + 1])
            e = (b - a) * 0.05
            a, b = a + e, b - e
            up = [o.bm.verts.new((p.x + n_.x * 0.05, yy, p.y + n_.y * 0.05)) for p, n_ in ((a, na), (b, nb))
                  for yy in (y - hw_, y + hw_)]
            dn = [o.bm.verts.new((p.x - n_.x * 0.13, yy, p.y - n_.y * 0.13)) for p, n_ in ((a, na), (b, nb))
                  for yy in (y - hw_, y + hw_)]
            m = o.mi(('stone_c', 'stone_a', 'stone_c', 'stone_b')[k % 4])
            for q in ((dn[0], dn[1], dn[3], dn[2]), (up[0], up[1], dn[1], dn[0]), (up[1], up[3], dn[3], dn[1]),
                      (up[3], up[2], dn[2], dn[3]), (up[2], up[0], dn[0], dn[2])):
                o.bm.faces.new(q).material_index = m
    # over the way: a cut crystal 40% smaller than v4's, between the horns' tips and above, two splinters beside it
    shard(o, (gx - 0.1, 0.12, 35.58), (0.1, -0.12, 1), 3.24, 0.66, 6, both=True)
    shard(o, (gx + 0.15, -0.95, 36.95), (-0.1, -0.3, 1), 1.35, 0.24, both=True)
    shard(o, (gx - 0.1, 0.85, 37.3), (0.15, 0.35, 1), 1.0, 0.2, both=True)
    B.light((gx, 0, 36.9), RUNE, 20, 1.3)
    B.light((-30.0, 0, 20.0), WARM, 20, 1.6)

    # the deck: big worn slabs, dark joints, four in a row
    x, row = X0 + 0.35, 0
    hd = CLEAR - 0.55
    while x < X1 - 0.5:
        xb = min(x + rr.uniform(2.3, 3.1), X1 - 0.35)
        if x < 22.0 < xb + 0.9:
            xb = 22.0
        if x < 22.0 or x >= 26.0:
            cuts = [-hd, -hd / 2 + (0.5 if row % 2 else -0.5) + rr.uniform(-0.25, 0.25),
                    (0.7 if row % 2 else -0.7) + rr.uniform(-0.25, 0.25),
                    hd / 2 + (0.5 if row % 2 else -0.5) + rr.uniform(-0.25, 0.25), hd]
            for ya, yb in zip(cuts, cuts[1:]):
                tile(o, x + 0.05, xb - 0.05, ya + 0.05, yb - 0.05, top, rr.uniform(0.05, 0.11),
                     pick(rr, [('stone_a', 0.45), ('stone_b', 0.2), ('stone_c', 0.35)]), 0.07)
        x = 26.0 if xb == 22.0 else xb
        row += 1
    # steps up onto the rock
    for k in range(4):
        a, b = 22.0 + k, 23.0 + k
        o.box(((a + b) / 2, 0, (top(a) - 0.3 + top(b)) / 2), (1.0, 2 * CLEAR + 0.2, top(b) - top(a) + 0.3),
              'stone_b' if k % 2 else 'stone_a')
    # a broken ring of light in the deck between the great pylons
    for k in range(6):
        a0, a1 = 2 * math.pi * (k + 0.28) / 6, 2 * math.pi * (k + 0.72) / 6
        q = [(-2.5 + r * math.cos(a), r * math.sin(a)) for r, a in ((2.9, a0), (3.2, a0), (3.2, a1), (2.9, a1))]
        lo = [o.bm.verts.new((px, py, top(px) - 0.05)) for px, py in q]
        hi = [o.bm.verts.new((px, py, top(px) + 0.14)) for px, py in q]
        i = o.mi('rune')
        o.bm.faces.new(hi).material_index = i
        for j in range(4):
            o.bm.faces.new((lo[j], lo[(j + 1) % 4], hi[(j + 1) % 4], hi[j])).material_index = i
    B.info = dict(L=L, W=W)
    return B


# ------------------------------------------------------------------------------------------------ render scene (not exported)

SUN_AZ, SUN_EL = math.radians(-60), math.radians(9)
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

def tri_count(root):
    return sum(len(p.vertices) - 2 for c in root.children_recursive if c.type == 'MESH' for p in c.data.polygons)


def export(root, path):
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for c in root.children_recursive:
        c.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_extras=True)


def collide(glb, path):
    """The game's entry: box, deck, half, lights and the hole check from tools/kit/bridge_models.py bridge(); the boxes laid
    by hand (few, both arches open for a swimmer) and checked here against the model's own columns."""
    kit = os.path.join(HERE, '..', '..', '..', '..', 'tools', 'kit')
    src = open(os.path.join(kit, 'bridge_models.py')).read().split('\nroots = load()')[0]
    old, sys.argv = sys.argv, ['bridge_models.py', glb, '--out', path]
    ns = {'__file__': os.path.join(kit, 'bridge_models.py'), '__name__': 'bridge_models'}
    exec(compile(src, 'bridge_models.py', 'exec'), ns)
    sys.argv = old
    tm = ns['tm']
    clear()
    root = ns['load']()['city_bridge_mage_01']
    it = ns['bridge']('mostMaga', 'city_bridge_mage_01', 'mage', [(22, 26)], root)
    deck = ns['poly'](it['deck'])

    boxes = []

    def box(x0, x1, y0, y1, z0, z1):
        boxes.append({'kind': 'box', 'x': (x0, x1), 'y': (y0, y1), 'z': (z0, z1)})

    # in the water: the two abutments and the pier; x -26.6..-5 and 0..21.6 stay open
    box(-33, -26.6, -7, 7, -3.5, 12.5)
    box(-5, 0, -9, 9, -3.5, 5.5)
    box(-3.8, -1.2, -10.8, 10.8, -3.5, 5.5)
    box(-4.8, -0.2, -9.5, 9.5, 5.5, 16.5)
    box(21.6, 33, -7, 7, -3.5, 18.5)
    # the parapets: steps of at most 0.75 along the deck, the rail's height over each step's higher end
    cuts, x = [-33.0], -33.0
    while x < 33.0:
        a = x
        while x < 33.0 and abs(deck(x + 0.5) - deck(a)) <= 0.751:
            x += 0.5
        cuts.append(x)
    for sgn in (-1, 1):
        def side(x0, x1, y0, y1, z0, z1):
            box(x0, x1, *sorted((sgn * y0, sgn * y1)), z0, z1)
        for a, b in zip(cuts, cuts[1:]):
            zs = [deck(a + (b - a) * k / 20) for k in range(21)]
            side(a, b, 5.8, 7, math.floor((min(zs) - 1.5) * 4) / 4, math.ceil((max(zs) + 1.78) * 4) / 4)
        side(-32.4, -27.2, 7, 10.1, -3.5, 14.3)       # the obelisk's buttress
        side(-31.4, -28.6, 6.8, 9.6, 14.3, 28.5)      # the obelisk, one box
        side(-5.1, 0.1, 6.1, 9.8, 16.5, 18.75)        # the pier's platform
        side(-3.7, -1.3, 6.55, 8.95, 18.75, 28.5)      # its pylon
        for px in (-15.9, 10.9):
            side(px - 1.15, px + 1.15, 6.5, 8.5, top(px) - 1.5, top(px) + 8.5)
        side(21.6, 26.4, 7, 8.8, -3.5, 20.5)          # the rock's buttress
        side(27.9, 30.9, 6.5, 9.5, 18.5, 24.0)        # the horn's foot and its upright part
        side(28.5, 30.3, 6.3, 9.0, 24.0, 30.0)

    # the check: the model's columns, tiles without an underside left out (they would read as solid to the bed)
    off, meshes, _ = ns['node'](root)
    tm.flip_lone_tiles(meshes)
    solid = [m for m in meshes if tm.material_of(m.name) not in tm.NOCOLLIDE_MATERIALS
             and not any(w in m.name for w in ns['SKIP'])]
    bvh = ns['bvh_of'](solid, off)

    def hit(x, y, z0, z1):
        for c in boxes:
            if c['x'][0] < x < c['x'][1] and c['y'][0] < y < c['y'][1] and c['z'][0] < z1 and c['z'][1] > z0:
                return True
        return False

    holes = blocked = low = wet = 0
    for i in range(-131, 132, 2):
        x = i / 4
        d = deck(x)
        for j in range(-27, 28):
            y = j / 4
            loc, nrm, _, _ = bvh.ray_cast(Vector((x, y, d + 1.0)), Vector((0, 0, -1)))
            up = loc is not None and abs(loc.z - d) <= 0.6 and nrm.z > 0
            slab = any(s['a'][0] <= x <= s['b'][0] and s['y'][0] <= y <= s['y'][1] for s in it['slabs'])
            if abs(y) < 5.8:
                holes += not (slab and up)
                blocked += hit(x, y, d + 0.1, d + 8)
            else:                                     # behind the slabs' edge the parapet stands
                low += not hit(x, y, d + 1.0, d + 1.7)
    for x0, x1 in ((-26.4, -5.2), (0.2, 21.4)):       # both arches: nothing between the water and the haunches
        x = x0
        while x < x1:
            wet += any(hit(x, j / 2, -3, 4.5) for j in range(-13, 14))
            x += 0.5
    print('COLLIDE slabs %d boxes %d (bridge() alone: %d) | roadway holes %d, blocked %d, parapet gaps %d, arch blocked %d' % (
        len(it['slabs']), len(boxes), len(it['boxes']), holes, blocked, low, wet))
    assert holes == blocked == low == wet == 0
    it['boxes'] = sorted(boxes, key=lambda c: (c['z'][0], c['x'][0], c['y'][0]))
    ns['READY'] = []      # else write() appends the game's present entry of this very bridge
    ns['write']([it])
    lines = open(path).read().split('\n')
    a, b = lines.index('\tmostMaga = {'), lines.index('}')
    with open(path, 'w') as f:
        f.write('-- Fragment do src/shared/Data/Town/BridgeModels.luau (wpis mostMaga), policzony z %s funkcja bridge() z '
                'tools/kit/bridge_models.py; pudelka ulozone w build.py collide()\n' % os.path.basename(glb))
        f.write('\n'.join(lines[a:b]).replace('model = "city_bridge_mage_01"', 'model = "city_bridge_mage_02"') + '\n')


VIEWS = {   # camera, target, lens
    '1': ((-47.0, -3.4, 20.0), (8.0, 0.6, 24.0), 24),      # a player on the city's shore, 6 over the ground
    '2': ((-26.0, -66.0, 44.0), (-1.0, 0.0, 14.0), 30),    # obliquely from above
    '3': ((-17.0, -40.0, 6.0), (0.0, 0.0, 14.5), 28),      # the great pier and the arches from the water
    '4': ((8.5, 2.2, 25.6), (30.0, -0.6, 27.0), 21),      # on the roadway before the horns
    '5': ((55.0, 5.0, 28.0), (0.0, 0.0, 20.0), 26),        # from the rock
    '7': ((-13.0, -21.0, 4.5), (-2.0, -7.0, 7.0), 26),       # the pier's waterline and the parapet's foot, close
    '6': ((-31.0, -50.0, 20.0), (0.0, 0.0, 15.0), 26),     # a player on the bank (6 over it)
}


def render(B):
    B.y, B.banks, B.key = 0.0, (XW, XR, 14.0, 22.0), 'mage'
    env([B])
    lights([B])
    world_dusk()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = WIDTH, WIDTH * 9 // 16
    for s in SHOTS:
        camera(*VIEWS[s])
        sc.render.filepath = os.path.join(OUT, f'{VERSION}_{s}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    clear()
    materials()
    bridge = mage()
    bridge.build(V((0, 0, 0)))
    bpy.context.view_layer.update()
    meshes = [c for c in bridge.root.children_recursive if c.type == 'MESH']
    co = [v.co for m in meshes for v in m.data.vertices]
    print('TRIS', tri_count(bridge.root), 'meshes', len(meshes), 'box', [round(min(c[i] for c in co), 2) for i in range(3)],
          [round(max(c[i] for c in co), 2) for i in range(3)])
    for m in meshes:
        print('   ', m.name, sum(len(p.vertices) - 2 for p in m.data.polygons))
    if '--no-export' not in argv:
        export(bridge.root, os.path.join(OUT, f'{VERSION}.glb'))
    if SHOTS:
        render(bridge)
    if '--collide' in argv:
        collide(os.path.join(OUT, f'{VERSION}.glb'), os.path.join(OUT, f'{VERSION}_kolizje.txt'))
