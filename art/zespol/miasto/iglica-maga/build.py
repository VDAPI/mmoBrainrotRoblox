"""Iglica Maga v2: "Obserwatorium Rozbitego Nieba" (the mage vendor's landmark in Vaelthorn), style C "Chłodny zmierzch".

A masonry tower on a raised rock terrace (retaining wall in front, natural rock spur behind, a flight of stairs down
to the street). Its upper part (an observatory on a torn-off rock island under a slate-shingled dome) floats a full
8 studs above the broken crown of the lower part, joined by a #4FC3FF beam of light. Around the top: three brass
armillary rings; around the shaft: six orbiting rune stones; at the foot: a C-shaped pond with floating lanterns and
four warm lamp posts, five tall muted crystals, and a stone portal with a voussoir arch and a violet fanlight
(front = -Y in Blender).

v2 vs v1 (critic 3.8/5): masonry blocks in three tones with dark joints, chamfered blocks, darker plinth with moss;
slate shingles on the dome; stone portal instead of the wooden porch; 8-stud gap and a beam twice as thick; 5 crystals
instead of ~12, taller and desaturated (#6A78C8); terrace with stairs; 4 lamp posts; renders in style C dusk.

Roblox: every exported mesh is named `<group>_<material>__<RobloxMaterial>` and carries exactly one material, so after
import each one is one MeshPart. Groups (empties) keep the pivots for the animated parts (see WPISY.md).

1 Blender unit = 1 stud. Internally the tower is modelled in "v1 coordinates" (plaza top at z 0.6) and every group
is lifted by BASE on build, so the street in front of the stairs lies at z 0 in the exported file.

python3 art/zespol/miasto/iglica-maga/build.py [--out DIR] [--render 1,2,3] [--samples 32] [--res 100]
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
R = random.Random(11)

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


WARM = '#FFB35C'


def materials():
    # STYL.md palette: stone of walls / dark / light, slate roofs, dark wood, metal, banner navy + gold
    mat('stone_a', '#8E8C88', 'Slate', 0.9)
    mat('stone_b', '#A7A49D', 'Slate', 0.88)
    mat('stone_c', '#7B7975', 'Slate', 0.9)
    mat('stone_dark', '#5E5C59', 'Slate', 0.92)
    mat('mortar', '#4C4C50', 'Slate', 0.95)
    mat('moss', '#3F6136', 'Grass', 0.95)
    mat('slate', '#343B47', 'Slate', 0.6)
    mat('slate_b', '#3D4552', 'Slate', 0.6)
    mat('slate_strip', '#252A33', 'Slate', 0.6)
    mat('wood', '#3B2A1F', 'Wood', 0.8)
    mat('door', '#2E2017', 'WoodPlanks', 0.85)
    mat('metal', '#1E1E22', 'SmoothPlastic', 0.45, 0.6)
    mat('brass', '#C9A050', 'SmoothPlastic', 0.35, 1.0)
    mat('brass_dark', '#8E7038', 'SmoothPlastic', 0.45, 1.0)
    mat('rock', '#5C6168', 'Rock', 0.95)
    mat('rock_dark', '#4E545B', 'Rock', 0.95)
    mat('pave_a', '#7E7B76', 'Cobblestone', 0.9)
    mat('pave_b', '#6C6965', 'Cobblestone', 0.92)
    mat('pave_c', '#8A8782', 'Cobblestone', 0.9)
    mat('earth', '#5F5242', 'Ground', 0.95)
    mat('water', '#17585F', 'Glass', 0.05)
    mat('lily', '#2B4C35', 'SmoothPlastic', 0.7)
    mat('glass_warm', WARM, 'Neon', 0.3, emit=WARM, estr=9.0)
    mat('glass_violet', '#7A6CFF', 'Neon', 0.2, emit='#7A6CFF', estr=5.0)
    mat('rune', '#4FC3FF', 'Neon', 0.3, emit='#4FC3FF', estr=4.0)
    mat('fissure', '#7A6CFF', 'Neon', 0.3, emit='#7A6CFF', estr=3.0)
    mat('crystal', '#6A78C8', 'Glass', 0.15, emit='#6A78C8', estr=0.35)
    mat('crystal_dark', '#56619F', 'Glass', 0.15, emit='#56619F', estr=0.25)
    mat('beam_core', '#D6F2FF', 'Neon', 0.3, emit='#9EE0FF', estr=2.6)
    mat('beam_glow', '#4FC3FF', 'Neon', 0.3, emit='#4FC3FF', estr=1.4, alpha=0.45)
    mat('beam_haze', '#4FC3FF', 'ForceField', 0.3, emit='#4FC3FF', estr=1.2, alpha=0.16)
    mat('lantern', WARM, 'Neon', 0.5, emit=WARM, estr=7.0)
    mat('flame', '#FFD08A', 'Neon', 0.5, emit='#FFA040', estr=9.0)
    mat('cloth', '#1E2A44', 'Fabric', 0.9)
    mat('book_red', '#5A2E2A', 'SmoothPlastic', 0.8)
    mat('book_blue', '#2A3550', 'SmoothPlastic', 0.8)
    mat('book_green', '#2E4434', 'SmoothPlastic', 0.8)
    mat('parchment', '#D8CBB0', 'SmoothPlastic', 0.9)
    mat('slit', '#0E1220', 'SmoothPlastic', 0.6, emit='#1A2236', estr=0.6)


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


def pick(rr, table):
    x = rr.random()
    for m, p in table:
        x -= p
        if x <= 0:
            return m
    return table[-1][0]


def outward(a, r, z):
    """Matrix placing local -Y outward at azimuth a (radians), local origin at radius r, height z."""
    return Matrix.Translation((r * math.cos(a), r * math.sin(a), z)) @ Matrix.Rotation(a + math.pi / 2, 4, 'Z')


def lancet(w, h, spring=0.62, n=4):
    """Pointed (gothic) arch outline, base at z=0, CCW."""
    hw = w / 2
    zs = h - w * spring
    pts = [(-hw, 0), (hw, 0), (hw, zs)]
    # right arc from (hw, zs) to apex (0, h): circle centred at (-hw*0.4, zs)... approximate with a quadratic curve
    for i in range(1, n):
        t = i / n
        z = zs + (h - zs) * math.sin(t * math.pi / 2)
        pts.append((hw * (1 - t ** 1.6), z))
    pts.append((0, h))
    for i in range(n - 1, 0, -1):
        t = i / n
        z = zs + (h - zs) * math.sin(t * math.pi / 2)
        pts.append((-hw * (1 - t ** 1.6), z))
    pts.append((-hw, zs))
    return pts


# ------------------------------------------------------------------------------------------------ dimensions

BASE = 3.3          # terrace lift: the plaza top (v1 z 0.6) ends 3.9 studs above the street
STREET = -BASE      # street level in v1 coordinates
GROUND = 0.6        # plaza top
ISLAND = 1.2        # raised island around the tower and the front terrace
MOAT_IN, MOAT_OUT = 10.5, 17.6
PLAZA_R = 23.0      # plaza edge = top of the retaining wall
WALL_R = 23.3
GAP = (math.radians(-118), math.radians(-62))   # front terrace sector (no water)
SIDES = 24
TOP_DZ = 5.4        # the floating top sits 5.4 studs higher than in v1: a clear 8-stud gap above the crown
STAIR_W = 4.6       # half width of the stairs
STAIR_N, STAIR_RUN = 7, 1.0
STONES3 = [('stone_a', 0.45), ('stone_b', 0.3), ('stone_c', 0.25)]


def shaft_r(z):
    if z < 3.0:
        return 7.6 - (z - ISLAND) / 1.8 * 0.4
    if z < 5.0:
        return 7.2 - (z - 3.0) / 2.0 * 0.6
    return 6.6 - (z - 5.0) / 24.5 * 1.2


# ------------------------------------------------------------------------------------------------ masonry


def block(o, P, u0, u1, v0, v1, d, m, gap=0.08, bev=0.14):
    """A chamfered block on a surface: P(u, v, h) maps surface coords (in studs) + height above the surface to a point.
    Front face plus four bevels, no back (it sits on the mortar core)."""
    ua, ub, va, vb = u0 + gap, u1 - gap, v0 + gap, v1 - gap
    bev = min(bev, (ub - ua) * 0.3, (vb - va) * 0.3)
    O = [P(ua, va, 0.02), P(ub, va, 0.02), P(ub, vb, 0.02), P(ua, vb, 0.02)]
    I = [P(ua + bev, va + bev, d), P(ub - bev, va + bev, d), P(ub - bev, vb - bev, d), P(ua + bev, vb - bev, d)]
    bm = o.bm
    ov = [bm.verts.new(p) for p in O]
    iv = [bm.verts.new(p) for p in I]
    i = o.mi(m)
    for k in range(4):
        k2 = (k + 1) % 4
        bm.faces.new((ov[k], ov[k2], iv[k2], iv[k])).material_index = i
    bm.faces.new(iv).material_index = i


def courses(z0, z1, ch):
    n = max(1, round((z1 - z0) / ch))
    h = (z1 - z0) / n
    return [(z0 + k * h, z0 + (k + 1) * h) for k in range(n)]


def ring_masonry(o, rf, z0, z1, ch, bl, tones, a0=0.0, a1=None, skip=None, depth=0.26, seed=1, core_sides=SIDES,
                 core=True, center=(0, 0), core_z=None):
    """Running-bond masonry on a surface of revolution r = rf(z) with a dark mortar core behind the blocks.
    tones(rr, z) -> material name; skip(angle, z) -> True leaves a hole in the block pattern (mortar shows)."""
    rr = random.Random(seed)
    full = a1 is None
    if full:
        a1 = a0 + 2 * math.pi
    cx, cy = center
    cs = courses(z0, z1, ch)
    if core:
        zs = [z0] + [z for z in (core_z or []) if z0 < z < z1] + [z1]     # rf is linear between these heights
        o.loft([(rf(z), z) for z in zs], core_sides, 'mortar', a0=a0,
               a1=None if full else a1, center=center)
    for k, (za, zb) in enumerate(cs):
        rm = rf((za + zb) / 2)
        span = a1 - a0
        nb = max(1, round(span * rm / bl))
        da = span / nb
        off = (k % 2) * 0.5 * da
        edges = [a0 + off + i * da for i in range(nb + 1)]
        if not full:
            edges = [a0] + [e for e in edges if a0 + 0.25 * da < e < a1 - 0.25 * da] + [a1]
        edges = [e + (rr.uniform(-0.13, 0.13) * da if 0 < i < len(edges) - 1 else 0) for i, e in enumerate(edges)]

        def P(s, v, hgt, rm=rm):
            u = s / rm
            r = rf(v) + hgt
            return (cx + r * math.cos(u), cy + r * math.sin(u), v)

        for i in range(len(edges) - 1):
            ua, ub = edges[i], edges[i + 1]
            if skip and skip((ua + ub) / 2, (za + zb) / 2):
                continue
            block(o, P, ua * rm, ub * rm, za, zb, depth + rr.uniform(-0.05, 0.06), tones(rr, (za + zb) / 2))


def flat_masonry(o, M, x0, x1, z0, z1, ch, bl, tones, skip=None, depth=0.2, seed=2, core=True):
    """Running-bond masonry on a plane: local (x, z) with the wall normal along local -Y."""
    rr = random.Random(seed)
    if core:
        o.face([M @ Vector((x0, 0, z0)), M @ Vector((x1, 0, z0)), M @ Vector((x1, 0, z1)), M @ Vector((x0, 0, z1))],
               'mortar')

    def P(x, z, h):
        return M @ Vector((x, -h, z))

    for k, (za, zb) in enumerate(courses(z0, z1, ch)):
        n = max(1, round((x1 - x0) / bl))
        dx = (x1 - x0) / n
        off = (k % 2) * 0.5 * dx
        edges = [x0] + [x0 + off + i * dx for i in range(1, n + 1) if x0 + 0.3 * dx < x0 + off + i * dx < x1 - 0.3 * dx] + [x1]
        edges = [e + (rr.uniform(-0.12, 0.12) * dx if 0 < i < len(edges) - 1 else 0) for i, e in enumerate(edges)]
        for i in range(len(edges) - 1):
            xa, xb = edges[i], edges[i + 1]
            if skip and skip(xa, xb, za, zb):
                continue
            block(o, P, xa, xb, za, zb, depth + rr.uniform(-0.04, 0.05), tones(rr, (za + zb) / 2))


def wall_tones(rr, z):
    return pick(rr, STONES3)


# ------------------------------------------------------------------------------------------------ terrace


def front_of_stairs(a, z=None):
    """Angles where the stairs cut the retaining wall (front, |x| < stair half width + cheek)."""
    return math.sin(a) < 0 and abs(WALL_R * math.cos(a)) < STAIR_W + 1.4


def terrace(o):
    """Raised rock terrace: masonry retaining wall in front (y < 0), natural rock behind, a rock spur at the back,
    stairs with cheek walls down to the street."""
    rr = random.Random(61)

    def wall_r(z):
        return WALL_R + (GROUND - z) * 0.05      # slight batter

    # front retaining wall: dark plinth course + three courses of mixed stone, mossy foot
    def tones(r2, z):
        if z < STREET + 0.8:
            return pick(r2, [('stone_dark', 0.7), ('moss', 0.3)])
        return pick(r2, STONES3)

    a0, a1 = math.pi - 0.12, 2 * math.pi + 0.12
    ring_masonry(o, wall_r, STREET - 0.4, GROUND - 0.05, 1.1, 2.6, tones, a0=a0, a1=a1,
                 skip=lambda a, z: front_of_stairs(a), seed=62, core_sides=40)
    # coping on top of the wall (slate-dark stone, overhanging)
    o.loft([(WALL_R + 0.45, GROUND - 0.1), (WALL_R + 0.45, GROUND + 0.3), (PLAZA_R - 0.05, GROUND + 0.3),
            (PLAZA_R - 0.05, GROUND)], 40, lambda k, j: 'stone_dark' if k != 1 else 'stone_b', a0=a0,
           a1=3 * math.pi / 2 - math.asin((STAIR_W + 1.0) / WALL_R))
    o.loft([(WALL_R + 0.45, GROUND - 0.1), (WALL_R + 0.45, GROUND + 0.3), (PLAZA_R - 0.05, GROUND + 0.3),
            (PLAZA_R - 0.05, GROUND)], 40, lambda k, j: 'stone_dark' if k != 1 else 'stone_b',
           a0=3 * math.pi / 2 + math.asin((STAIR_W + 1.0) / WALL_R), a1=a1)
    # back: natural rock cliff under the plaza edge, jittered
    jit = {}

    def jitter(k, j):
        if k == 4:
            return 0.0, 0.0
        if (k, j) not in jit:
            jit[(k, j)] = (rr.uniform(-0.7, 0.9), rr.uniform(-0.35, 0.35) if 0 < k < 4 else 0.0)
        return jit[(k, j)]

    o.loft([(WALL_R + 1.8, STREET - 0.5), (WALL_R + 1.4, STREET + 1.0), (WALL_R + 0.6, -1.3), (WALL_R + 0.3, 0.1),
            (PLAZA_R - 0.05, GROUND)], 30,
           lambda k, j: 'moss' if k == 3 and rr.random() < 0.45 else pick(rr, [('rock', 0.55), ('rock_dark', 0.45)]),
           a0=-0.16, a1=math.pi + 0.16, jitter=jitter)
    # rock spur behind the tower (piled boulders, mossy tops) - lifts the back of the plaza
    spur = [(78, 22.5, 2.2, (4.6, 3.6, 3.4)), (98, 23.2, 3.0, (4.2, 3.8, 4.4)), (116, 22.0, 1.6, (3.6, 3.2, 2.8)),
            (88, 20.6, 0.9, (3.2, 2.6, 2.0)), (60, 22.8, 1.0, (3.4, 3.0, 2.4)), (132, 23.4, 0.6, (3.0, 2.6, 2.2)),
            (104, 25.0, 0.2, (3.6, 2.4, 3.6))]
    for i, (deg, r, z, s) in enumerate(spur):
        a = math.radians(deg)
        M = (Matrix.Translation((r * math.cos(a), r * math.sin(a), GROUND + z)) @ Matrix.Rotation(a + 0.4 * i, 4, 'Z')
             @ Matrix.Diagonal((*s, 1)))
        o.ico(M, 'rock' if i % 2 else 'rock_dark', sub=1, jit=0.22, seed=70 + i)
        o.ico(Matrix.Translation((r * math.cos(a), r * math.sin(a), GROUND + z + s[2] * 0.82))
              @ Matrix.Diagonal((s[0] * 0.55, s[1] * 0.5, 0.45, 1)), 'moss', sub=0, jit=0.15, seed=80 + i)
    # stairs from the street up to the plaza (front, -Y)
    rise = (GROUND - STREET) / STAIR_N
    y_top = -math.sqrt(WALL_R ** 2 - STAIR_W ** 2) + 0.4
    for i in range(1, STAIR_N + 1):
        ztop = GROUND - i * rise
        ya, yb = y_top - (i - 1) * STAIR_RUN, y_top - i * STAIR_RUN
        h = ztop - (STREET - 0.3)
        o.box((0, (ya + yb) / 2 - 0.15, STREET - 0.3 + h / 2), (2 * STAIR_W, STAIR_RUN + 0.3, h),
              'stone_b' if i % 2 else 'stone_a')
        o.box((0, yb + 0.06, ztop - 0.06), (2 * STAIR_W - 0.1, 0.16, 0.14), 'stone_dark')     # worn nosing
    # landing between the wall and the plaza ring
    o.box((0, y_top + 0.9, (GROUND + STREET) / 2), (2 * STAIR_W, 2.2, GROUND - STREET - 0.01), 'pave_b')
    # cheek walls with sloped coping and a stone newel at the foot
    yb = y_top - STAIR_N * STAIR_RUN
    for sx in (-1, 1):
        x = sx * (STAIR_W + 0.7)
        M = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
        outline = [(yb - 0.4, STREET - 0.3), (y_top + 1.6, STREET - 0.3), (y_top + 1.6, GROUND + 0.9),
                   (y_top - 0.6, GROUND + 0.9), (yb + 0.8, STREET + 1.2), (yb - 0.4, STREET + 1.2)]
        o.prism(outline, 1.4, M, 'stone_c', 'stone_a')
        cop = [(z_ + 0.0, h_) for z_, h_ in ((yb - 0.6, STREET + 1.2), (yb + 0.8, STREET + 1.2),
                                              (y_top - 0.6, GROUND + 0.9), (y_top + 1.7, GROUND + 0.9))]
        o.prism([(cop[0][0], cop[0][1]), (cop[1][0], cop[1][1]), (cop[2][0], cop[2][1]), (cop[3][0], cop[3][1]),
                 (cop[3][0], cop[3][1] + 0.35), (cop[2][0], cop[2][1] + 0.35), (cop[1][0], cop[1][1] + 0.35),
                 (cop[0][0], cop[0][1] + 0.35)], 1.7, M, 'stone_dark')
        # newel post with a warm lantern at the foot of the stairs
        o.box((x, yb - 0.2, STREET + 1.6), (1.6, 1.6, 0.5), 'stone_dark')
        lamp_head(o, Vector((x, yb - 0.2, STREET + 1.85)), small=True)
        # moss clumps along the cheek foot
        o.ico(Matrix.Translation((x + sx * 0.9, yb + 2.0, STREET)) @ Matrix.Diagonal((0.9, 1.6, 0.5, 1)), 'moss',
              sub=0, jit=0.2, seed=90 + sx)


def lamp_head(o, p, small=False):
    """Lantern: metal base plate, warm glass body, pyramid cap with a ring."""
    s = 0.75 if small else 1.0
    o.cyl(Matrix.Translation(p + Vector((0, 0, 0.06 * s))), 0.5 * s, 0.5 * s, 0.12 * s, 4, 'metal')
    o.cyl(Matrix.Translation(p + Vector((0, 0, 0.6 * s))) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.42 * s,
          0.5 * s, 0.95 * s, 4, 'lantern')
    o.cyl(Matrix.Translation(p + Vector((0, 0, 1.3 * s))) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.72 * s,
          0.08 * s, 0.55 * s, 4, 'metal')
    o.cyl(Matrix.Translation(p + Vector((0, 0, 1.68 * s))), 0.14 * s, 0.14 * s, 0.25 * s, 5, 'metal')


def lamp_post(o, x, y, z):
    o.box((x, y, z + 0.3), (0.9, 0.9, 0.6), 'stone_dark')
    o.cyl(Matrix.Translation((x, y, z + 3.2)), 0.16, 0.12, 5.2, 6, 'metal')
    o.cyl(Matrix.Translation((x, y, z + 0.85)), 0.3, 0.3, 0.5, 6, 'metal')
    o.box((x, y, z + 5.75), (0.18, 0.18, 0.2), 'metal')
    lamp_head(o, Vector((x, y, z + 5.8)))


# ------------------------------------------------------------------------------------------------ plaza, pond


def plaza(o):
    rr = random.Random(3)
    tones = [('pave_a', 0.4), ('pave_b', 0.3), ('pave_c', 0.3)]
    rings = [MOAT_OUT, 19.2, 20.9, PLAZA_R]
    for k in range(len(rings) - 1):
        o.loft([(rings[k + 1], GROUND), (rings[k], GROUND)], 44, lambda kk, j: pick(rr, tones),
               a0=(k % 2) * math.pi / 44)
    # island ring around the tower base and the front terrace (same height)
    o.loft([(MOAT_IN, ISLAND), (7.4, ISLAND)], SIDES, lambda k, j: pick(rr, tones))
    o.loft([(MOAT_OUT, ISLAND), (MOAT_IN, ISLAND)], 6, lambda k, j: pick(rr, tones), a0=GAP[0], a1=GAP[1])
    # step from the terrace down to the plaza
    o.loft([(MOAT_OUT + 0.9, GROUND), (MOAT_OUT + 0.9, ISLAND - 0.3), (MOAT_OUT, ISLAND - 0.3), (MOAT_OUT, ISLAND)],
           6, lambda k, j: 'stone_a' if k == 1 else 'stone_c', a0=GAP[0], a1=GAP[1])
    # pond: water, inner wall with a lip, outer curb
    a0, a1 = GAP[1], GAP[0] + 2 * math.pi
    o.loft([(MOAT_OUT - 0.7, 0.35), (MOAT_IN + 0.6, 0.35)], 40, 'water', a0=a0, a1=a1)
    o.loft([(MOAT_IN + 0.6, 0.0), (MOAT_IN + 0.6, ISLAND + 0.35), (MOAT_IN, ISLAND + 0.35), (MOAT_IN, ISLAND)],
           40, lambda k, j: 'moss' if k == 0 and rr.random() < 0.12 else ('stone_b' if k == 1 else
                                                                         pick(rr, [('stone_a', 0.5), ('stone_c', 0.5)])),
           a0=a0, a1=a1)
    o.loft([(MOAT_OUT, GROUND), (MOAT_OUT, GROUND + 0.3), (MOAT_OUT - 0.7, GROUND + 0.3), (MOAT_OUT - 0.7, 0.0)],
           40, lambda k, j: 'moss' if k == 2 and rr.random() < 0.12 else ('stone_b' if k == 1 else
                                                                         pick(rr, [('stone_a', 0.5), ('stone_c', 0.5)])),
           a0=a0, a1=a1)
    for a, sgn in ((GAP[0], 1), (GAP[1], -1)):
        c, s = math.cos(a), math.sin(a)
        p = [(MOAT_IN * c, MOAT_IN * s, 0.0), (MOAT_OUT * c, MOAT_OUT * s, 0.0),
             (MOAT_OUT * c, MOAT_OUT * s, ISLAND), (MOAT_IN * c, MOAT_IN * s, ISLAND)]
        o.face(p if sgn > 0 else p[::-1], 'stone_c')
    for i in range(9):
        a = R.uniform(a0 + 0.15, a1 - 0.15)
        r = R.uniform(12.0, 16.0)
        o.cyl(Matrix.Translation((r * math.cos(a), r * math.sin(a), 0.38)), R.uniform(0.45, 0.8), R.uniform(0.45, 0.8),
              0.06, 7, 'lily')
    # four warm lamp posts at the pond
    for deg in (-56, -124, 28, 148):
        a = math.radians(deg)
        lamp_post(o, 18.9 * math.cos(a), 18.9 * math.sin(a), GROUND)


def broken_paving(o, x, y, z, rr, n=4, spread=2.4):
    for i in range(n):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(1.0, spread)
        c = (x + d * math.cos(a), y + d * math.sin(a), z + 0.15)
        rot = (Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(rr.uniform(0.25, 0.55), 3, 'Y'))
        o.box(c, (rr.uniform(1.2, 1.9), rr.uniform(1.0, 1.6), 0.35), rr.choice(['pave_a', 'pave_b', 'stone_dark']), rot)


def crystals(o):
    """Five tall, muted crystal clusters (v1 had ~12 saturated ones)."""
    rr = random.Random(21)
    spots = [(-148, 20.4, GROUND, 10.5), (-32, 20.4, GROUND, 9.0), (48, 20.0, GROUND, 8.0),
             (98, 22.6, GROUND + 4.6, 11.5), (176, 20.4, GROUND, 9.5)]
    for k, (deg, r, z, big) in enumerate(spots):
        a = math.radians(deg)
        x, y = r * math.cos(a), r * math.sin(a)
        out = Vector((math.cos(a), math.sin(a), 0))
        for i in range(3):
            tilt = rr.uniform(0.25, 0.5) if i else rr.uniform(0.04, 0.14)
            side = Vector((-math.sin(a), math.cos(a), 0)) * (1 if i == 1 else -1)
            dirv = Vector((0, 0, 1)) + out * tilt * 0.8 + (side * tilt if i else Vector())
            off = (side * 1.1 + out * 0.3) if i else Vector()
            h = big if i == 0 else big * rr.uniform(0.38, 0.55)
            m = 'crystal' if (i + k) % 2 == 0 else 'crystal_dark'
            o.crystal(Vector((x, y, z)) + off, dirv, h, 0.6 + h * 0.085, m, twist=rr.random())
        if z < 1.0:
            broken_paving(o, x, y, z, rr)


# ------------------------------------------------------------------------------------------------ tower

WINDOWS = ((7.4, (0, 90, 180)), (16.0, (0, 90, 180, -20, -160)), (24.2, (0, 90, 180, -90)))
BUTTRESSES = (-40, -140, 40, 140)
PORTAL_HW = 4.4          # half width of the portal bay
PORTAL_Y0, PORTAL_Y1 = -3.8, -9.0
DOOR_W, DOOR_H = 3.6, 6.4    # STYL.md door scale


def angdiff(a, b):
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


def tower_skip(a, z):
    r = shaft_r(z)
    if math.sin(a) < 0:
        x = abs(r * math.cos(a))
        if z < ISLAND + 10.9 and x < PORTAL_HW - 0.25:
            return True     # behind the portal bay
        zr = z - (ISLAND + 11.05)
        if 0 <= zr < 3.0 and x < (PORTAL_HW + 0.7) * (1 - zr / 2.6) - 0.4:
            return True     # behind the gable roof
    for zc, angs in WINDOWS:
        if zc - 0.8 < z < zc + 5.3:
            for deg in angs:
                if angdiff(a, math.radians(deg)) < 1.7 / r:
                    return True
    if z < 22.2:
        for deg in BUTTRESSES:
            if angdiff(a, math.radians(deg)) < 1.2 / r:
                return True
    return False


def tower(o):
    rr = random.Random(5)

    def plinth_tones(r2, z):
        return pick(r2, [('stone_dark', 0.62), ('moss', 0.22), ('stone_c', 0.16)])

    def shaft_tones(r2, z):
        if z < 6.5:
            return pick(r2, [('stone_c', 0.45), ('stone_a', 0.35), ('moss', 0.1), ('stone_dark', 0.1)])
        if z > 26.5:
            return pick(r2, [('stone_a', 0.4), ('stone_c', 0.35), ('stone_dark', 0.25)])   # soot under the crown
        return pick(r2, STONES3)

    # dark, heavy plinth (bigger blocks) + projecting ledge, then the shaft in running bond
    ring_masonry(o, shaft_r, ISLAND, 3.0, 0.9, 3.0, plinth_tones, skip=tower_skip, depth=0.32, seed=7)
    r3 = shaft_r(3.0)
    o.loft([(r3 - 0.1, 2.95), (r3 + 0.55, 3.0), (r3 + 0.55, 3.35), (r3 - 0.1, 3.5)], SIDES,
           lambda k, j: 'stone_b' if k == 1 else 'stone_dark')
    ring_masonry(o, shaft_r, 3.5, 29.5, 1.25, 2.55, shaft_tones, skip=tower_skip, depth=0.27, seed=8, core_z=[5.0])
    # moss clumps at the foot
    for i in range(7):
        a = rr.uniform(0, 2 * math.pi)
        if angdiff(a, -math.pi / 2) < 0.8:
            continue
        r = shaft_r(ISLAND) + 0.3
        o.ico(Matrix.Translation((r * math.cos(a), r * math.sin(a), ISLAND + 0.1)) @ Matrix.Rotation(a, 4, 'Z')
              @ Matrix.Diagonal((0.6, rr.uniform(1.0, 1.8), rr.uniform(0.4, 0.8), 1)), 'moss', sub=0, jit=0.2, seed=i)
    # slate string-courses (one with runes)
    for zc in (11.6, 21.2):
        r = shaft_r(zc)
        o.loft([(r - 0.1, zc), (r + 0.55, zc + 0.05), (r + 0.55, zc + 0.7), (r - 0.1, zc + 0.75)], SIDES,
               lambda k, j: 'stone_b' if k == 1 else 'stone_dark')
    for i in range(SIDES):
        a = 2 * math.pi * (i + 0.5) / SIDES
        if abs(math.degrees(a) - 270) < 12:
            continue
        r = shaft_r(21.6) + 0.58
        o.box((r * math.cos(a), r * math.sin(a), 21.6), (0.12, 0.6 if i % 2 else 0.35, 0.36), 'rune',
              Matrix.Rotation(a, 3, 'Z'))
    # crown: corbel flare, machicolation brackets, deck, broken merlons
    o.loft([(5.4, 29.5), (6.5, 31.0), (6.5, 32.0)], SIDES, lambda k, j: 'stone_dark' if k == 0 else 'stone_c')
    o.loft([(6.5, 32.0), (6.5, 32.0)], SIDES, 'pave_b', cap_top=True)
    for i in range(SIDES):
        a = 2 * math.pi * (i + 0.5) / SIDES
        o.prism([(-0.3, 0), (0.3, 0), (0.3, 2.2), (-0.3, 2.2)], 1.4, outward(a, 5.6, 28.6),
                'stone_b' if i % 2 else 'stone_a', 'stone_c')
    for i in range(14):
        a = 2 * math.pi * i / 14 + 0.1
        if i in (3, 9):
            c = (5.0 * math.cos(a), 5.0 * math.sin(a), 32.35)
            o.box(c, (1.6, 1.1, 0.8), 'stone_dark', Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(0.3, 3, 'X'))
            continue
        h = rr.uniform(1.4, 3.2)
        tilt = rr.uniform(-0.12, 0.12)
        c = (6.0 * math.cos(a), 6.0 * math.sin(a), 32.0 + h / 2)
        o.box(c, (0.9, 1.7, h), pick(rr, STONES3), Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(tilt, 3, 'X'))
        o.box((6.0 * math.cos(a), 6.0 * math.sin(a), 32.0 + h + 0.08), (1.0, 1.8, 0.16), 'stone_dark',
              Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(tilt, 3, 'X'))
    # brass emitter bowl
    o.loft([(0.9, 32.0), (2.5, 33.3), (2.25, 33.45), (0.75, 32.4)], 16, 'brass', closed=True)
    # buttresses framing the front and the back (darker stone, slate caps on the set-offs)
    for deg in BUTTRESSES:
        a = math.radians(deg)
        M = outward(a, 0, 0) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
        outline = [(6.0, ISLAND - 0.01), (10.6, ISLAND - 0.01), (10.6, 4.5), (9.0, 8.5), (8.6, 14.0), (7.3, 17.5),
                   (6.8, 21.5), (5.6, 22.5)]
        o.prism(outline, 1.8, M, 'stone_c', 'stone_a')
        o.prism([(10.0, ISLAND), (10.8, ISLAND), (10.8, 2.2), (10.0, 2.2)], 2.1, M, 'stone_dark')
        # mortar joints across the buttress: course lines read on its flat faces
        for zj in (3.4, 5.6, 7.8, 10.0, 12.2, 14.4, 16.6, 18.8, 21.0):
            ro = next(r0 + (r1 - r0) * (zj - z0) / (z1 - z0) for (r0, z0), (r1, z1) in zip(outline[1:], outline[2:])
                      if z0 <= zj <= z1)
            ri = shaft_r(zj) - 0.2
            if ro - ri < 0.4:
                continue
            o.box(Vector((math.cos(a), math.sin(a), 0)) * (ri + ro) / 2 + Vector((0, 0, zj)), (ro - ri + 0.04, 1.86, 0.12),
                  'mortar', Matrix.Rotation(a, 3, 'Z'))
            zj2 = zj + 1.1
            ro2 = next(r0 + (r1 - r0) * (zj2 - z0) / (z1 - z0) for (r0, z0), (r1, z1) in zip(outline[1:], outline[2:])
                       if z0 <= zj2 <= z1)
            rv = ri + (ro2 - ri) * (0.35 if int(zj) % 2 else 0.65)
            if ro2 - ri > 1.2:
                o.box(Vector((math.cos(a), math.sin(a), 0)) * rv + Vector((0, 0, zj2)), (0.12, 1.86, 2.1), 'mortar',
                      Matrix.Rotation(a, 3, 'Z'))
        for (r0, z0), (r1, z1) in (((10.6, 4.5), (9.0, 8.5)), ((8.6, 14.0), (7.3, 17.5)), ((6.8, 21.5), (5.6, 22.5))):
            c = Vector((math.cos(a) * (r0 + r1) / 2, math.sin(a) * (r0 + r1) / 2, (z0 + z1) / 2 + 0.18))
            L = math.hypot(r1 - r0, z1 - z0) + 0.4
            o.box(c, (L, 2.2, 0.3), 'slate', Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(
                math.atan2(z1 - z0, r0 - r1), 3, 'Y'))
    # lancet windows: frame + warm glass + mullion cross + sill
    for zc, angles in WINDOWS:
        for deg in angles:
            a = math.radians(deg)
            r = shaft_r(zc + 2)
            M = outward(a, r, zc)
            rot = M.to_3x3()
            o.prism(lancet(2.3, 4.6), 1.0, M, 'stone_b', 'stone_a')
            o.prism([(x * 0.62, z * 0.86 + 0.25) for x, z in lancet(2.3, 4.6)], 1.25,
                    M @ Matrix.Translation((0, -0.06, 0)), 'glass_warm', 'stone_dark')
            o.box(M @ Vector((0, -0.72, 2.3)), (0.14, 0.12, 3.6), 'wood', rot)
            o.box(M @ Vector((0, -0.72, 2.4)), (1.4, 0.12, 0.14), 'wood', rot)
            o.box(M @ Vector((0, -0.4, -0.12)), (2.8, 0.9, 0.3), 'slate', rot)
    # two glowing fissures running down from the broken crown (over the masonry)
    for deg, seed in ((25, 1), (148, 2)):
        fr = random.Random(seed)
        a = math.radians(deg)
        z = 30.6
        prev = (a, z)
        while z > 14.5:
            z2 = z - fr.uniform(2.0, 3.4)
            a2 = prev[0] + math.radians(fr.uniform(-6, 6))
            p1 = Vector((math.cos(prev[0]), math.sin(prev[0]), 0)) * (shaft_r(prev[1]) + 0.36) + Vector((0, 0, prev[1]))
            p2 = Vector((math.cos(a2), math.sin(a2), 0)) * (shaft_r(z2) + 0.36) + Vector((0, 0, z2))
            seg = p2 - p1
            q = Vector((0, 0, 1)).rotation_difference(seg.normalized())
            mid = (p1 + p2) / 2
            w = 0.3 * (z2 - 12) / 20 + 0.1
            nrm = Vector((math.cos(a2), math.sin(a2), 0))
            loc_x = (q.to_matrix().inverted() @ nrm)
            spin = math.atan2(loc_x.y, loc_x.x)
            o.box(mid, (0.2, w, seg.length + 0.15), 'fissure', q.to_matrix() @ Matrix.Rotation(spin, 3, 'Z'))
            prev = (a2, z2)
            z = z2


# ------------------------------------------------------------------------------------------------ portal


def arch_pts(r, zc, n=8):
    return [(r * math.cos(math.pi * i / n), zc + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def portal(o):
    """Stone portal bay with a voussoir arch (bigger keystone), plank door 3.6 x 6.4, violet fanlight, slate gable."""
    rr = random.Random(9)
    hw, top = PORTAL_HW, 10.6
    yc, dep = (PORTAL_Y0 + PORTAL_Y1) / 2, PORTAL_Y0 - PORTAL_Y1
    dr = DOOR_W / 2
    # arch_pts goes right -> left; the hole edge must run up the left side, over, and down the right side
    hole = [(-dr, 0)] + [p for p in reversed(arch_pts(dr, DOOR_H))] + [(dr, 0)]
    outline = [(-hw, 0)] + hole + [(hw, 0), (hw, top), (-hw, top)]
    o.prism(outline, dep, Matrix.Translation((0, yc, ISLAND)), 'mortar', 'stone_a')
    # front masonry (skips the arch zone), side masonry with violet slit windows
    Mf = Matrix.Translation((0, PORTAL_Y1, ISLAND))
    ar = dr + 1.25

    def in_arch(x, z):
        return (abs(x) < ar and z < DOOR_H) or (z >= DOOR_H and math.hypot(x, z - DOOR_H) < ar)

    def skip_front(xa, xb, za, zb):
        return any(in_arch(x, z) for x in (xa, (xa + xb) / 2, xb) for z in (za, (za + zb) / 2, zb))

    flat_masonry(o, Mf, -hw, hw, 0, top, 1.06, 1.9, wall_tones, skip=skip_front, depth=0.2, seed=31, core=False)
    for sx in (-1, 1):
        Ms = Matrix.Translation((sx * (hw + 0.01), yc, ISLAND)) @ Matrix.Rotation(sx * math.pi / 2, 4, 'Z')
        flat_masonry(o, Ms, -dep / 2, dep / 2, 0, top, 1.06, 1.5, wall_tones,
                     skip=lambda xa, xb, za, zb: abs((xa + xb) / 2) < 0.75 and za > 6.0 and zb < 9.8,
                     depth=0.18, seed=32 + sx)
        o.box(Ms @ Vector((0, -0.05, 7.9)), (0.6, 0.2, 2.3), 'glass_violet', Ms.to_3x3())
        o.box(Ms @ Vector((0, -0.12, 6.7)), (1.1, 0.4, 0.22), 'stone_dark', Ms.to_3x3())
    # jambs: alternating long / short blocks (chamfered)

    def Pf(x, z, h):
        return Mf @ Vector((x, -h, z))

    for k, (za, zb) in enumerate(courses(0, DOOR_H, 1.07)):
        w = 1.25 if k % 2 == 0 else 0.85
        for sx in (-1, 1):
            xa, xb = sorted((sx * dr, sx * (dr + w)))
            block(o, Pf, xa, xb, za, zb, 0.3, 'stone_b' if (k + (sx > 0)) % 2 else 'stone_a')
    # voussoirs: 9 wedges, the keystone is bigger and stands proud

    n, ri = 9, dr + 0.04
    for i in range(n):
        key = i == n // 2
        ro = ri + (1.65 if key else 1.2)
        d = 0.45 if key else 0.3
        S = 2.4

        def Pv(u, v, h, S=S):
            t = math.pi - u / S
            return Mf @ Vector((v * math.cos(t), -h, DOOR_H + v * math.sin(t)))

        u0, u1 = math.pi * S * i / n, math.pi * S * (i + 1) / n
        if key:
            u0, u1 = u0 - 0.12, u1 + 0.12
        block(o, Pv, u0, u1, ri, ro, d, 'stone_b' if key else ('stone_a' if i % 2 else 'stone_c'))
    o.box(Mf @ Vector((0, -0.48, DOOR_H + ri + 1.0)), (0.45, 0.1, 0.6), 'rune')        # rune on the keystone
    # violet fanlight in the arch, transom, radial glazing bars
    fan = [(x, z) for x, z in arch_pts(dr, DOOR_H)]
    o.prism(fan, 0.2, Matrix.Translation((0, -7.0, ISLAND)), 'glass_violet', 'stone_dark')
    o.box((0, -7.15, ISLAND + DOOR_H + 0.08), (DOOR_W + 0.1, 0.45, 0.3), 'stone_b')
    for deg in (45, 90, 135):
        t = math.radians(deg)
        o.box((0.9 * math.cos(t), -7.15, ISLAND + DOOR_H + 0.9 * math.sin(t)), (1.8, 0.12, 0.12), 'metal',
              Matrix.Rotation(-t, 3, 'Y'))
    # plank door leaves, grooves, iron bands, brass rings
    for sx in (-1, 1):
        o.box((sx * dr / 2, -6.85, ISLAND + DOOR_H / 2), (dr - 0.04, 0.3, DOOR_H), 'door')
        for gx in (0.45, 1.05):
            o.box((sx * gx, -7.02, ISLAND + DOOR_H / 2), (0.07, 0.06, DOOR_H - 0.1), 'wood')
        o.cyl(Matrix.Translation((sx * 0.45, -7.15, ISLAND + 3.3)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), 0.3, 0.3,
              0.08, 8, 'brass')
    for zb in (1.3, 5.0):
        o.box((0, -7.05, ISLAND + zb), (DOOR_W - 0.1, 0.1, 0.24), 'metal')
    # door step
    o.box((0, PORTAL_Y1 - 0.55, ISLAND + 0.12), (DOOR_W + 1.6, 1.3, 0.24), 'stone_b')
    # cornice, gable roof with slate and gont strips, pediment with a gold rhomb
    o.box((0, yc - 0.15, ISLAND + top + 0.22), (2 * hw + 0.9, dep + 0.6, 0.45), 'stone_dark')
    eave, ridge, half = ISLAND + top + 0.45, ISLAND + top + 2.9, hw + 0.7
    slope = math.atan2(ridge - eave, half)
    L = math.hypot(half, ridge - eave) + 0.2
    y0, y1 = PORTAL_Y1 - 0.7, -3.4
    for sx in (-1, 1):
        rot = Matrix.Rotation(sx * slope, 3, 'Y')
        cz = (ridge + eave) / 2 + 0.15
        o.box((sx * half / 2, (y0 + y1) / 2, cz), (L, y1 - y0, 0.32), 'slate', rot)
        for t in (0.2, 0.5, 0.8):
            px = sx * half * (1 - t)
            pz = eave + (ridge - eave) * t + 0.35
            o.box((px, (y0 + y1) / 2 - 0.05, pz), (0.2, y1 - y0 + 0.05, 0.12), 'slate_strip', rot)
    o.box((0, (y0 + y1) / 2, ridge + 0.3), (0.5, y1 - y0, 0.4), 'slate_strip')
    o.prism([(-hw + 0.1, 0), (hw - 0.1, 0), (0, ridge - eave - 0.1)], 0.4,
            Matrix.Translation((0, PORTAL_Y1 - 0.05, eave)), 'stone_b', 'stone_a')
    o.prism([(0, -0.7), (0.5, 0), (0, 0.7), (-0.5, 0)], 0.16,
            Matrix.Translation((0, PORTAL_Y1 - 0.3, eave + 1.0)), 'brass', 'brass_dark')
    # wall lanterns on iron brackets at both sides of the arch
    for sx in (-1, 1):
        x = sx * (hw - 0.9)
        o.box((x, PORTAL_Y1 - 0.6, ISLAND + 6.1), (0.12, 1.2, 0.12), 'metal')
        o.box((x, PORTAL_Y1 - 1.15, ISLAND + 5.85), (0.08, 0.08, 0.5), 'metal')
        lamp_head(o, Vector((x, PORTAL_Y1 - 1.15, ISLAND + 4.2)), small=True)
    # sigil above the portal: brass ring + eight-pointed rune star
    zc = ISLAND + 16.8
    rw = shaft_r(zc)
    n0 = len(o.bm.verts)
    o.loft([(1.55, 0), (1.95, 0), (1.95, 0.3), (1.55, 0.3)], 20, 'brass', closed=True)
    o.bm.verts.ensure_lookup_table()
    ring_verts = [o.bm.verts[i] for i in range(n0, len(o.bm.verts))]
    star = []
    for i in range(16):
        a = math.pi * 2 * i / 16 + math.pi / 2
        rad = 1.5 if i % 2 == 0 else 0.6
        star.append((rad * math.cos(a), rad * math.sin(a)))
    o.prism(star, 0.3, Matrix.Translation((0, -(rw + 0.55), zc)), 'rune', 'brass')
    Mring = Matrix.Translation((0, -(rw + 0.45), zc)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    for v in ring_verts:
        v.co = Mring @ v.co
    # banners (navy + gold) on the tower either side of the portal
    for deg in (-114, -66):
        a = math.radians(deg)
        zc = 15.5
        r = shaft_r(zc + 6) + 0.5
        M = outward(a, r, zc)
        o.prism([(-1.3, 0), (0, 1.1), (1.3, 0), (1.3, 9.0), (-1.3, 9.0)], 0.12, M, 'cloth')
        o.prism([(-1.45, 0), (1.45, 0), (1.45, 0.3), (-1.45, 0.3)], 0.4, M @ Matrix.Translation((0, 0, 9.0)),
                'brass_dark')
        o.prism([(0, -0.9), (0.6, 0), (0, 0.9), (-0.6, 0)], 0.16, M @ Matrix.Translation((0, -0.03, 5.6)), 'brass')


def counter(o):
    """Merchant's stone counter beside the path (front-right) with books, a crystal ball and a candle."""
    rr = random.Random(19)
    cx, cy = 3.9, -12.2
    top = ISLAND + 2.6
    o.box((cx, cy, ISLAND + 1.2), (3.6, 1.3, 2.4), 'stone_c')
    for sx in (-1, 1):
        o.box((cx + sx * 1.55, cy - 0.05, ISLAND + 1.2), (0.6, 1.45, 2.4), 'stone_b')
    o.box((cx, cy - 0.68, ISLAND + 1.2), (1.6, 0.08, 1.0), 'cloth')
    o.box((cx, cy, top - 0.1), (4.2, 1.8, 0.25), 'wood')
    bx, zz = cx - 1.4, top
    for m, w in (('book_red', 1.1), ('book_blue', 1.0), ('book_green', 1.05)):
        o.box((bx, cy + 0.1, zz + 0.15), (w, 0.9, 0.3), m, Matrix.Rotation(rr.uniform(-0.3, 0.3), 3, 'Z'))
        zz += 0.3
    for sx in (-1, 1):
        rot = Matrix.Rotation(-0.25, 3, 'X') @ Matrix.Rotation(sx * 0.12, 3, 'Y')
        o.box((cx + sx * 0.5, cy + 0.1, top + 0.25), (0.95, 1.2, 0.08), 'parchment', rot)
    o.cyl(Matrix.Translation((cx + 1.3, cy + 0.1, top + 0.2)), 0.4, 0.28, 0.4, 8, 'brass')
    o.ico(Matrix.Translation((cx + 1.3, cy + 0.1, top + 0.8)) @ Matrix.Diagonal((0.5, 0.5, 0.5, 1)), 'crystal',
          sub=1, jit=0.0)
    o.cyl(Matrix.Translation((cx + 1.8, cy - 0.5, top + 0.35)), 0.14, 0.14, 0.7, 6, 'parchment')
    o.cyl(Matrix.Translation((cx + 1.8, cy - 0.5, top + 0.85)), 0.08, 0.0, 0.3, 5, 'flame')
    # a chest and a book pile on the other side of the path
    o.box((-4.6, -11.6, ISLAND + 0.6), (1.8, 1.2, 1.2), 'wood', Matrix.Rotation(0.2, 3, 'Z'))
    o.box((-4.6, -11.6, ISLAND + 0.62), (1.9, 0.25, 1.25), 'metal', Matrix.Rotation(0.2, 3, 'Z'))
    for i, m in enumerate(('book_green', 'book_red', 'book_blue')):
        o.box((-5.0, -9.8, ISLAND + 0.17 + i * 0.32), (1.2, 0.9, 0.3), m, Matrix.Rotation(i * 0.4, 3, 'Z'))


# ------------------------------------------------------------------------------------------------ floating top


def beam(o):
    """Light column from the crown bowl (33.45) to the receiver under the rock: twice as thick as v1, #4FC3FF."""
    z0, z1 = 33.3, 38.5 + TOP_DZ
    zc, h = (z0 + z1) / 2, z1 - z0
    o.cyl(Matrix.Translation((0, 0, zc)), 1.8, 1.8, h, 16, 'beam_core', cap=False)
    o.cyl(Matrix.Translation((0, 0, zc)), 3.4, 3.0, h - 0.4, 20, 'beam_glow', cap=False)
    o.cyl(Matrix.Translation((0, 0, zc - 0.2)), 4.8, 4.0, h - 1.4, 20, 'beam_haze', cap=False)


def top_island(o):
    """Floating upper part: torn rock island, masonry-rimmed platform, observatory drum (the dome is separate)."""
    rr = random.Random(13)
    rock = [(0.5, 38.6), (1.8, 39.6), (3.2, 40.8), (4.5, 42.0), (5.9, 43.1), (7.1, 44.1)]
    prof = rock + [(8.9, 44.4), (8.9, 45.4), (5.6, 45.4), (5.6, 52.0), (6.25, 52.15), (6.25, 52.95), (5.7, 53.05)]
    nr = len(rock)
    jit = {}

    def jitter(k, j):
        if k >= nr - 1:
            return 0.0, 0.0
        key = (k, j % SIDES)
        if key not in jit:
            amp = 0.35 + 0.22 * (nr - k)
            jit[key] = (rr.uniform(-amp, amp), rr.uniform(-0.9, 0.9) if k > 0 else 0)
        return jit[key]

    def tone(k, j):
        if k < nr - 2:
            return pick(rr, [('rock', 0.5), ('rock_dark', 0.5)])
        if k == nr - 2:
            return pick(rr, [('rock', 0.5), ('moss', 0.5)])
        if k == nr - 1:
            return 'stone_dark'
        if k == nr:
            return 'mortar'
        if k == nr + 1:
            return 'pave_a' if j % 2 else 'pave_b'
        if k == nr + 2:
            return 'stone_a' if (j + rr.randint(0, 1)) % 2 else 'stone_c'
        return 'stone_dark' if k == nr + 3 else 'stone_b'

    o.loft(prof, SIDES, tone, jitter=jitter, cap_bottom=True)
    ring_masonry(o, lambda z: 8.9, 44.4, 45.4, 1.0, 2.5, wall_tones, depth=0.22, seed=44, core=False)
    # rock stalactites under the island (instead of v1's hanging crystals)
    for i, a in enumerate((0.3, 1.5, 2.6, 3.8, 5.0)):
        r = 2.4 + (i % 2) * 1.7
        c = Vector((r * math.cos(a), r * math.sin(a), 41.0 + (i % 2) * 1.2))
        o.ico(Matrix.Translation(c) @ Matrix.Diagonal((0.9, 0.8, 1.6, 1)), 'rock_dark', sub=0, jit=0.2, seed=50 + i)
    # jagged chunks breaking the underside silhouette
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.5
        r = 4.2 + (i % 2) * 1.6
        c = Vector((r * math.cos(a), r * math.sin(a), 41.6 + (i % 2) * 1.0))
        o.ico(Matrix.Translation(c) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((1.8, 1.3, 1.4, 1)),
              'rock' if i % 2 else 'rock_dark', sub=0, jit=0.3, seed=60 + i)
    # brass receiver ring at the rock tip
    o.loft([(0.6, 38.3), (1.7, 38.7), (1.6, 39.0), (0.5, 38.8)], 12, 'brass', closed=True)
    # railing: iron posts + rail
    for i in range(24):
        a = 2 * math.pi * i / 24
        o.box((8.45 * math.cos(a), 8.45 * math.sin(a), 46.2), (0.25, 0.25, 1.6), 'metal', Matrix.Rotation(a, 3, 'Z'))
    o.loft([(8.3, 46.9), (8.6, 46.9), (8.6, 47.15), (8.3, 47.15)], 40, 'brass_dark', closed=True)
    # drum: pilasters and warm lancets with sills
    for i in range(8):
        a = 2 * math.pi * i / 8
        o.box((5.75 * math.cos(a), 5.75 * math.sin(a), 48.7), (0.7, 0.9, 6.6), 'stone_b', Matrix.Rotation(a, 3, 'Z'))
        a2 = a + math.pi / 8
        M = outward(a2, 5.45, 46.4)
        o.prism(lancet(1.7, 4.6), 0.6, M, 'glass_warm', 'stone_dark')
        o.prism([(-1.15, 0), (1.15, 0), (1.15, 0.25), (-1.15, 0.25)], 0.9, M @ Matrix.Translation((0, 0, -0.3)),
                'slate')


def dome(o):
    """Rotating observatory dome: slate shingles in courses (two tones + dark butt edges), slit, telescope."""
    zb, rd = 53.0, 5.75
    n = 8
    ts = [i / n * (math.pi / 2) * 0.93 for i in range(n + 1)]

    def RZ(t):
        return rd * math.cos(t), zb + rd * 1.08 * math.sin(t)

    prof = []
    for k in range(n):
        r0, z0 = RZ(ts[k])
        lip = 0.36 * (1 - k / (n + 2))
        prof.append((r0 + lip, z0 - 0.24))
        prof.append((r0 + lip * 0.85, z0 + 0.02))
    prof.append(RZ(ts[-1]))
    az = math.radians(-45)   # telescope azimuth (front-right)
    slit_j = int(round((az % (2 * math.pi)) / (2 * math.pi) * SIDES - 0.5)) % SIDES
    rr = random.Random(17)

    def tone(k, j):
        if j in (slit_j, (slit_j + 1) % SIDES) and 2 <= k < 2 * n - 3:
            return 'slit'
        if k % 2 == 0:
            return 'slate_strip'
        c = (j + k // 2) % 2
        return 'slate_b' if c and rr.random() < 0.85 else 'slate'

    o.loft(prof, SIDES, tone, cap_top=True)
    o.loft([(5.85, zb - 0.05), (5.95, zb - 0.05), (5.95, zb + 0.55), (5.85, zb + 0.55)], SIDES, 'brass', closed=True)
    # telescope
    el = math.radians(28)
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    piv = Vector((0, 0, zb + 1.6))

    def along(t):
        return Matrix.Translation(piv + d * t) @ q

    o.cyl(along(5.0), 0.75, 0.95, 7.0, 12, 'brass')
    o.cyl(along(9.0), 1.05, 1.25, 1.6, 12, 'brass_dark')
    for t in (4.2, 6.6, 8.2):
        o.cyl(along(t), 1.1 - (8.2 - t) * 0.05, 1.1 - (8.2 - t) * 0.05, 0.3, 12, 'brass_dark')
    o.cyl(along(9.85), 0.95, 0.95, 0.12, 12, 'rune')
    # finial and the floating crystal above the dome (pivot = dome axis)
    top = zb + rd * 1.08
    o.cyl(Matrix.Translation((0, 0, top + 0.3)), 0.6, 0.3, 0.8, 8, 'brass')
    o.cyl(Matrix.Translation((0, 0, top + 1.4)), 0.22, 0.05, 1.6, 6, 'brass')
    o.crystal(Vector((0, 0, top + 3.0)), (0, 0, 1), 3.6, 0.75, 'crystal')
    o.crystal(Vector((0, 0, top + 3.0)), (0, 0, -1), 1.8, 0.75, 'crystal')


RING_C = Vector((0, 0, 50.5 + TOP_DZ))
RINGS = [  # name, radius, tilt (deg), tilt axis azimuth (deg)
    ('anim_ring_1', 13.6, 14, 20),
    ('anim_ring_2', 15.6, 52, 110),
    ('anim_ring_3', 17.6, 33, -25),
]


def ring_rot(tilt, azim):
    ax = Vector((math.cos(math.radians(azim)), math.sin(math.radians(azim)), 0))
    return Matrix.Rotation(math.radians(tilt), 4, ax)


def armillary(o, r, idx):
    """A flat brass band (pivot = sphere centre, axis = local Z) with glowing marks and studs."""
    w, h = 0.95, 0.55
    o.loft([(r - w / 2, -h / 2), (r + w / 2, -h / 2), (r + w / 2, h / 2), (r - w / 2, h / 2)], 44,
           lambda k, j: 'brass' if k != 2 else 'brass_dark', closed=True)
    n = 12 if idx == 0 else 8
    for i in range(n):
        a = 2 * math.pi * i / n
        o.box(((r + w / 2 + 0.03) * math.cos(a), (r + w / 2 + 0.03) * math.sin(a), 0),
              (0.12, 0.35 if i % 3 else 0.9, 0.3), 'rune', Matrix.Rotation(a, 3, 'Z'))
        o.box(((r - w / 2 - 0.05) * math.cos(a), (r - w / 2 - 0.05) * math.sin(a), 0), (0.3, 0.45, 0.7),
              'brass_dark', Matrix.Rotation(a, 3, 'Z'))
    if idx == 1:
        o.ico(Matrix.Translation((0, r + 1.1, 0)) @ Matrix.Diagonal((0.85, 0.85, 0.85, 1)), 'brass', sub=1, jit=0.0)
        o.box((0, r + 0.55, 0), (0.25, 0.4, 0.25), 'brass_dark')


STONES = [  # azimuth, radius, height, size
    (10, 12.0, 18.0, 2.0), (70, 12.6, 26.0, 2.4), (130, 11.8, 20.0, 1.9),
    (190, 12.4, 29.0, 2.2), (250, 12.2, 23.0, 2.1), (310, 12.8, 16.5, 2.3),
]


def rune_stone(o, k, size):
    rr = random.Random(100 + k)
    S = Matrix.Diagonal((size * 0.85, size * 0.7, size * 1.25, 1))
    o.ico(Matrix.Rotation(rr.uniform(0, 3), 4, 'Z') @ S, 'rock_dark' if k % 2 else 'rock', sub=1, jit=0.22, seed=k)
    gx = size * 0.82
    o.box((gx, 0, 0), (0.4, 0.3, size * 1.3), 'rune')
    o.box((gx, 0, size * 0.25), (0.4, size * 0.9, 0.26), 'rune', Matrix.Rotation(0.6, 3, 'X'))
    o.box((gx, 0, -size * 0.25), (0.4, size * 0.9, 0.26), 'rune', Matrix.Rotation(-0.6, 3, 'X'))
    o.box((-gx * 0.9, 0, 0), (0.4, size * 0.8, 0.26), 'rune')
    o.ico(Matrix.Translation((0.2, 0.3, -size * 1.9)) @ Matrix.Diagonal((0.35, 0.3, 0.4, 1)), 'rock_dark', sub=0,
          seed=k + 7)


def shards(o):
    """Five rock crumbs drifting in the gap, outside the (now thicker) beam."""
    rr = random.Random(31)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.4
        r = rr.uniform(5.2, 6.4)
        c = Vector((r * math.cos(a), r * math.sin(a), rr.uniform(37.0, 41.5)))
        M = Matrix.Translation(c) @ Matrix.Rotation(rr.uniform(0, 3), 4, 'Z') @ Matrix.Diagonal((0.6, 0.5, 0.8, 1))
        o.ico(M, 'rock_dark' if i % 2 else 'rock', sub=0, jit=0.25, seed=40 + i)


def lanterns(o):
    """Eight warm paper lanterns on leaf rafts floating in the pond."""
    rr = random.Random(41)
    a0, a1 = GAP[1], GAP[0] + 2 * math.pi
    for i in range(8):
        a = a0 + (a1 - a0) * (i + 0.5) / 8 + rr.uniform(-0.08, 0.08)
        r = rr.uniform(12.6, 15.4)
        x, y = r * math.cos(a), r * math.sin(a)
        z = 0.42
        o.cyl(Matrix.Translation((x, y, z)), 1.0, 0.75, 0.16, 8, 'lily')
        o.cyl(Matrix.Translation((x, y, z + 0.6)), 0.6, 0.48, 1.05, 6, 'lantern')
        o.cyl(Matrix.Translation((x, y, z + 1.24)), 0.68, 0.16, 0.3, 6, 'wood')


# ------------------------------------------------------------------------------------------------ assemble


def build():
    clear()
    materials()
    lift = (0, 0, BASE)
    top_lift = (0, 0, BASE + TOP_DZ)
    roots = []
    ter = Mesh('teren')
    terrace(ter)
    plaza(ter)
    crystals(ter)
    roots.append(ter.build(lift))
    base = Mesh('iglica_base')
    tower(base)
    portal(base)
    counter(base)
    roots.append(base.build(lift))
    fx = Mesh('fx_beam')
    beam(fx)
    roots.append(fx.build(lift))
    top = Mesh('anim_top', origin=(0, 0, 41.0))
    top_island(top)
    roots.append(top.build(top_lift))
    dm = Mesh('anim_dome', origin=(0, 0, 53.0))
    dome(dm)
    roots.append(dm.build(top_lift))
    sh = Mesh('anim_shards', origin=(0, 0, 39.0))
    shards(sh)
    roots.append(sh.build(lift))
    ln = Mesh('anim_lanterns', origin=(0, 0, 0.45))
    lanterns(ln)
    roots.append(ln.build(lift))
    for idx, (name, r, tilt, azim) in enumerate(RINGS):
        m = Mesh(name)
        armillary(m, r, idx)
        ob = m.build()
        ob.location = RING_C + Vector((0, 0, BASE))
        ob.rotation_euler = ring_rot(tilt, azim).to_euler()
        roots.append(ob)
    for k, (az, r, z, size) in enumerate(STONES):
        m = Mesh(f'anim_stone_{k + 1}')
        rune_stone(m, k, size)
        ob = m.build()
        a = math.radians(az)
        ob.location = (r * math.cos(a), r * math.sin(a), z + BASE)
        ob.rotation_euler = (0.0, 0.0, a)
        roots.append(ob)
    return roots


def meshes(roots):
    return [c for r in roots for c in r.children]


def tri_count(roots):
    total, per = 0, {}
    for r in roots:
        n = sum(len(p.vertices) - 2 for c in r.children for p in c.data.polygons)
        per[r.name] = n
        total += n
    return total, per


def export(roots, path):
    bpy.ops.object.select_all(action='DESELECT')
    for r in roots:
        r.select_set(True)
        for c in r.children:
            c.select_set(True)
    bpy.context.view_layer.objects.active = roots[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True)


# ------------------------------------------------------------------------------------------------ render (style C dusk)


def world_dusk():
    """Gradient sky: horizon #3A4A6A -> zenith #1A2236, a faint warm glow around the low sun."""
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
    # warm glow: dot(view, sun direction)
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
    bg.inputs['Strength'].default_value = 6.5
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(mix.outputs['Result'], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])


SUN_AZ, SUN_EL = math.radians(-50), math.radians(7)
SUN_DIR = (math.cos(SUN_EL) * math.cos(SUN_AZ), math.cos(SUN_EL) * math.sin(SUN_AZ), math.sin(SUN_EL))


def env():
    """Render-only surroundings: rolling grass ground (flat in front for the street), cobbled street up to the stairs,
    pines on the hills, distant snowy peaks in haze. Nothing here is exported."""
    mat('r_grass', '#557A45', 'Grass', 0.95)
    mat('r_grass2', '#3F6136', 'Grass', 0.95)
    mat('r_street', '#7E7B76', 'Cobblestone', 0.9)
    mat('r_pine1', '#24442F', 'SmoothPlastic', 0.9)
    mat('r_pine2', '#203C2A', 'SmoothPlastic', 0.9)
    mat('r_pine3', '#2B4C35', 'SmoothPlastic', 0.9)
    mat('r_trunk', '#3B2A1F', 'Wood', 0.9)
    mat('r_peak', '#56637F', 'Rock', 0.95)
    mat('r_peak2', '#617090', 'Rock', 0.95)
    mat('r_snow', '#C2CCDE', 'Snow', 0.8)
    rr = random.Random(5)

    def height(x, y):
        d = math.hypot(x, y)
        h = 0.0
        if d > 34:
            f = min(1.0, (d - 34) / 60)
            h = f * (10 + 7 * math.sin(x * 0.03 + 1.3) * math.cos(y * 0.025) + 4 * math.sin(x * 0.07 + y * 0.05))
            if y < 0:   # keep a valley open for the street in front
                h *= min(1.0, abs(x) / 70)
        return h

    g = Mesh('render_ground')
    N, S = 72, 1600.0
    vs = {}
    for i in range(N + 1):
        for j in range(N + 1):
            x = -S / 2 + S * i / N
            y = -S / 2 + S * j / N
            vs[(i, j)] = g.bm.verts.new((x, y, height(x, y) - 0.05))
    for i in range(N):
        for j in range(N):
            f = g.bm.faces.new((vs[(i, j)], vs[(i + 1, j)], vs[(i + 1, j + 1)], vs[(i, j + 1)]))
            x, y = -S / 2 + S * (i + 0.5) / N, -S / 2 + S * (j + 0.5) / N
            n = math.sin(x * 0.021 + 0.7) * math.cos(y * 0.017) + 0.5 * math.sin((x + y) * 0.043)
            f.material_index = g.mi('r_grass' if n > -0.2 else 'r_grass2')
    # street: cobbles from the stairs to the front
    g.face([(-9, -300, 0.02), (9, -300, 0.02), (9, -30, 0.02), (-9, -30, 0.02)], 'r_street')
    g.face([(-9, -30, 0.02), (9, -30, 0.02), (9, -26, 0.02), (-9, -26, 0.02)], 'r_street')
    # pines in clumps on the hills (not on the street)
    for c in range(14):
        a = rr.uniform(-0.6, math.pi + 0.6)
        d = rr.uniform(48, 140)
        cx, cy = d * math.cos(a), d * math.sin(a)
        for t in range(rr.randint(4, 8)):
            x, y = cx + rr.uniform(-12, 12), cy + rr.uniform(-12, 12)
            if abs(x) < 16 and y < 0:
                continue
            z = height(x, y)
            h = rr.uniform(14, 24)
            m = rr.choice(['r_pine1', 'r_pine2', 'r_pine3'])
            g.cyl(Matrix.Translation((x, y, z + 1.2)), 0.5, 0.4, 2.4, 5, 'r_trunk')
            for k, (r0, zz, hh) in enumerate(((0.36, 0.18, 0.45), (0.28, 0.42, 0.4), (0.18, 0.66, 0.34))):
                g.cyl(Matrix.Translation((x, y, z + h * zz + h * hh / 2)), h * r0, 0.0, h * hh, 7, m)
    # distant peaks in a ring, snow from ~60% of their height
    for k in range(22):
        a = 2 * math.pi * k / 22 + rr.uniform(-0.08, 0.08)
        d = rr.uniform(950, 1350)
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


def lights():
    sc = bpy.context.scene
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 3.2
    sun.color = (1.0, 170 / 255, 120 / 255)
    sun.angle = math.radians(2.0)
    so = bpy.data.objects.new('sun', sun)
    so.rotation_euler = (math.pi / 2 - SUN_EL, 0, SUN_AZ + math.pi / 2)
    sc.collection.objects.link(so)
    pts = []
    warm = (1.0, 186 / 255, 110 / 255)
    for deg in (-56, -124, 28, 148):
        a = math.radians(deg)
        pts.append(((18.9 * math.cos(a), 18.9 * math.sin(a), GROUND + 6.4 + BASE), warm, 900, 0.4))
    for sx in (-1, 1):
        pts.append(((sx * (STAIR_W + 0.7), -math.sqrt(WALL_R ** 2 - STAIR_W ** 2) + 0.4 - STAIR_N * STAIR_RUN - 0.2,
                     STREET + 2.4 + BASE), warm, 350, 0.3))
        pts.append(((sx * (PORTAL_HW - 0.9), PORTAL_Y1 - 1.15, ISLAND + 4.7 + BASE), warm, 450, 0.3))
    pts.append(((0, -12.5, ISLAND + 3.4 + BASE), warm, 160, 0.3))
    pts.append(((0, 0, 36.5 + BASE), (0.31, 0.76, 1.0), 1400, 2.0))
    pts.append(((0, 0, 48.5 + BASE + TOP_DZ), warm, 1500, 1.0))
    for i, (p, col, e, rad) in enumerate(pts):
        L = bpy.data.lights.new(f'pt{i}', 'POINT')
        L.energy, L.color, L.shadow_soft_size = e, col, rad
        ob = bpy.data.objects.new(f'pt{i}', L)
        ob.location = p
        sc.collection.objects.link(ob)
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 1.0


def camera(loc, target, lens, ortho=None):
    data = bpy.data.cameras.new('cam')
    data.lens = lens
    data.clip_end = 5000
    if ortho:
        data.type = 'ORTHO'
        data.ortho_scale = ortho
    cam = bpy.data.objects.new('cam', data)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def at(az_deg, dist, z):
    a = math.radians(az_deg)
    return (dist * math.cos(a), dist * math.sin(a), z)


def render(shot, envroot):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = RES
    sc.render.filepath = os.path.join(OUT, f'{VERSION}_{shot}.png')
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    if shot == '3':
        sil = bpy.data.materials.get('silhouette') or bpy.data.materials.new('silhouette')
        try:
            sil.use_nodes = True
        except Exception:
            pass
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
        sc.view_settings.look = 'None'
        sc.view_settings.exposure = 0.0
        sc.cycles.samples = 4
        sc.cycles.use_denoising = False
        for ob in bpy.data.objects:
            if ob.type == 'LIGHT' or ob.name.startswith('fx_beam') or ob.name.startswith('render_'):
                ob.hide_render = True    # the beam is light, not mass: the floating gap must read
        camera(at(-90, 200, 38), (0, 0, 38), 50, ortho=132)
    else:
        sc.cycles.samples = SAMPLES
        sc.cycles.use_denoising = True
        try:
            sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        except Exception:
            pass
        sc.cycles.max_bounces = 4
        sc.cycles.transparent_max_bounces = 8
        if shot == '1':
            camera(at(-112, 66, 5.5), (0, 0, 31), 19)
        elif shot == 'c':     # close-up for checking the portal and the masonry (not a deliverable)
            camera(at(-100, 34, 9), (0, -6, 12), 30)
        else:
            camera(at(-58, 118, 84), (0, 0, 30), 25)
    bpy.ops.render.render(write_still=True)
    print('rendered', sc.render.filepath)


if __name__ == '__main__' or True:
    roots = build()
    total, per = tri_count(roots)
    print('TRIS', total, per)
    print('MESHES', len(meshes(roots)))
    os.makedirs(OUT, exist_ok=True)
    if '--no-export' not in argv:
        export(roots, os.path.join(OUT, f'{VERSION}.glb'))
    if SHOTS:
        envroot = env()
        lights()
        world_dusk()
        for s in SHOTS:
            render(s, envroot)
