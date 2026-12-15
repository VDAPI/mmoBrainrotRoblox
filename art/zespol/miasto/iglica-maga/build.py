"""Iglica Maga v1: "Obserwatorium Rozbitego Nieba" (the mage vendor's landmark in Vaelthorn).

A stone tower whose upper part (an observatory on a torn-off rock island) floats 8 studs above the broken crown of the
lower part, joined by a violet-blue beam of light. Around the top: three brass armillary rings; around the shaft: six
orbiting rune stones; at the foot: a C-shaped moat with floating lanterns, crystals bursting from the paving, and the
entrance with a canopy and the merchant's counter at the front (-Y in Blender = front).

1 Blender unit = 1 stud. Moving parts are separate objects named anim_* with their pivot at the object origin
(see WPISY.md for the axes). No textures: base colour, roughness, emission.

python3 art/zespol/miasto/iglica-maga/build.py [--out DIR] [--render 1,2,3] [--samples 32]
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
VERSION = arg('--version', 'v01')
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


def mat(name, hexc, rough=0.85, metal=0.0, emit=None, estr=0.0, alpha=1.0):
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


def materials():
    mat('stone', '#8A8070', 0.9)
    mat('stone_light', '#B9AE96', 0.88)
    mat('stone_dark', '#6A6255', 0.92)
    mat('stone_soot', '#4E4840', 0.95)
    mat('moss', '#4D5A2C', 0.95)
    mat('slate', '#3E4652', 0.6)
    mat('slate_dark', '#2B313B', 0.55)
    mat('wood', '#4A3426', 0.8)
    mat('wood_dark', '#2E2119', 0.85)
    mat('iron', '#2F3034', 0.45, 0.7)
    mat('brass', '#B08A3E', 0.32, 1.0)
    mat('brass_dark', '#7A5E2A', 0.45, 1.0)
    mat('rock', '#6E665A', 0.95)
    mat('rock_dark', '#524B43', 0.95)
    mat('pave_a', '#9A907E', 0.9)
    mat('pave_b', '#7E7566', 0.92)
    mat('pave_c', '#8C8270', 0.9)
    mat('water', '#16303F', 0.05)
    mat('lily', '#3E5A2A', 0.7)
    mat('glass_violet', '#7A6CFF', 0.2, emit='#6A50FF', estr=2.2)
    mat('glass_blue', '#4FC3FF', 0.2, emit='#2FA8FF', estr=2.2)
    mat('rune', '#4FC3FF', 0.3, emit='#30B8FF', estr=5.0)
    mat('fissure', '#7A6CFF', 0.3, emit='#6A4CFF', estr=4.5)
    mat('crystal_violet', '#5A44D8', 0.12, emit='#5A3CFF', estr=0.9)
    mat('crystal_blue', '#2F98E0', 0.12, emit='#1FA0FF', estr=0.9)
    mat('beam_core', '#E4E0FF', 0.3, emit='#B8ACFF', estr=6.0)
    mat('beam_glow', '#7A6CFF', 0.3, emit='#6A50FF', estr=3.0, alpha=0.45)
    mat('beam_haze', '#4FC3FF', 0.3, emit='#2FA8FF', estr=2.0, alpha=0.2)
    mat('lantern', '#FFC27A', 0.5, emit='#FF9A3A', estr=3.0)
    mat('lantern_violet', '#B9A8FF', 0.5, emit='#7A5CFF', estr=3.0)
    mat('flame', '#FFD08A', 0.5, emit='#FFA040', estr=6.0)
    mat('cloth', '#3B2A6A', 0.9)
    mat('cloth_edge', '#B08A3E', 0.5, 0.8)
    mat('book_red', '#6E2A22', 0.8)
    mat('book_blue', '#2A3A6E', 0.8)
    mat('book_green', '#2E4A30', 0.8)
    mat('parchment', '#D8CBB0', 0.9)
    mat('slit', '#0E1220', 0.6, emit='#2A2470', estr=1.0)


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

    def build(self):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=0.0005)
        me = bpy.data.meshes.new(self.name)
        for v in self.bm.verts:
            v.co -= self.origin
        self.bm.to_mesh(me)
        self.bm.free()
        for s in self.slots:
            me.materials.append(MAT[s])
        for p in me.polygons:
            p.use_smooth = False
        ob = bpy.data.objects.new(self.name, me)
        ob.location = self.origin
        bpy.context.scene.collection.objects.link(ob)
        return ob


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

GROUND = 0.6        # plaza top
ISLAND = 1.2        # raised island around the tower and the front terrace
MOAT_IN, MOAT_OUT = 10.5, 17.6
GAP = (math.radians(-118), math.radians(-62))   # front terrace sector (no water)
SIDES = 24


def shaft_r(z):
    if z < 3.0:
        return 7.6 - (z - ISLAND) / 1.8 * 0.4
    if z < 5.0:
        return 7.2 - (z - 3.0) / 2.0 * 0.6
    return 6.6 - (z - 5.0) / 24.5 * 1.2


# ------------------------------------------------------------------------------------------------ parts


def plaza(o):
    rr = random.Random(3)
    tones = [('pave_a', 0.4), ('pave_b', 0.3), ('pave_c', 0.3)]
    # outer paved ring, flagstones = quads with their own tone and a hair of height noise
    rings = [MOAT_OUT, 19.2, 20.9, 22.6, 24.3, 25.2]
    for k in range(len(rings) - 1):
        o.loft([(rings[k + 1], GROUND), (rings[k], GROUND)], 44, lambda kk, j: pick(rr, tones),
               a0=(k % 2) * math.pi / 44)
    # rim step down to the street
    o.loft([(25.9, 0.0), (25.9, 0.3), (25.2, 0.3), (25.2, GROUND)], 44,
           lambda k, j: 'stone_dark' if k != 1 else 'stone')
    # island ring around the tower base and the front terrace (same height)
    o.loft([(MOAT_IN, ISLAND), (7.4, ISLAND)], SIDES, lambda k, j: pick(rr, tones))
    o.loft([(MOAT_OUT, ISLAND), (MOAT_IN, ISLAND)], 6, lambda k, j: pick(rr, tones), a0=GAP[0], a1=GAP[1])
    # step from the terrace down to the plaza
    o.loft([(MOAT_OUT + 0.9, GROUND), (MOAT_OUT + 0.9, ISLAND - 0.3), (MOAT_OUT, ISLAND - 0.3), (MOAT_OUT, ISLAND)],
           6, lambda k, j: 'pave_b' if k == 1 else 'stone', a0=GAP[0], a1=GAP[1])
    # moat: water, inner wall with a lip, outer curb
    a0, a1 = GAP[1], GAP[0] + 2 * math.pi
    o.loft([(MOAT_OUT - 0.7, 0.35), (MOAT_IN + 0.6, 0.35)], 40, 'water', a0=a0, a1=a1)
    o.loft([(MOAT_IN + 0.6, 0.0), (MOAT_IN + 0.6, ISLAND + 0.35), (MOAT_IN, ISLAND + 0.35), (MOAT_IN, ISLAND)],
           40, lambda k, j: 'moss' if k == 0 and rr.random() < 0.35 else ('stone_light' if k == 1 else 'stone'),
           a0=a0, a1=a1)
    o.loft([(MOAT_OUT, GROUND), (MOAT_OUT, GROUND + 0.3), (MOAT_OUT - 0.7, GROUND + 0.3), (MOAT_OUT - 0.7, 0.0)],
           40, lambda k, j: 'moss' if k == 2 and rr.random() < 0.35 else ('stone_light' if k == 1 else 'stone'),
           a0=a0, a1=a1)
    # moat end walls under the terrace edges
    for a, sgn in ((GAP[0], 1), (GAP[1], -1)):
        c, s = math.cos(a), math.sin(a)
        p = [(MOAT_IN * c, MOAT_IN * s, 0.0), (MOAT_OUT * c, MOAT_OUT * s, 0.0),
             (MOAT_OUT * c, MOAT_OUT * s, ISLAND), (MOAT_IN * c, MOAT_IN * s, ISLAND)]
        o.face(p if sgn > 0 else p[::-1], 'stone')
    # lily pads
    for i in range(12):
        a = R.uniform(a0 + 0.15, a1 - 0.15)
        r = R.uniform(12.0, 16.0)
        M = Matrix.Translation((r * math.cos(a), r * math.sin(a), 0.38))
        o.cyl(M, R.uniform(0.45, 0.8), R.uniform(0.45, 0.8), 0.06, 7, 'lily')


def broken_paving(o, x, y, rr, n=4, spread=2.2):
    for i in range(n):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(0.9, spread)
        c = (x + d * math.cos(a), y + d * math.sin(a), GROUND + 0.15)
        rot = (Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(rr.uniform(0.25, 0.55), 3, 'Y'))
        o.box(c, (rr.uniform(1.2, 1.9), rr.uniform(1.0, 1.6), 0.35), rr.choice(['pave_a', 'pave_b', 'stone_dark']), rot)


def crystals(o):
    rr = random.Random(21)
    spots = [(-150, 21.5), (-28, 20.5), (12, 22.5), (62, 21.0), (118, 22.0), (168, 20.8), (212, 22.3),
             (25, 9.0), (160, 9.2), (-60, 23.5)]
    for k, (deg, r) in enumerate(spots):
        a = math.radians(deg)
        x, y = r * math.cos(a), r * math.sin(a)
        z = ISLAND if r < MOAT_IN else GROUND
        m = 'crystal_violet' if k % 3 != 1 else 'crystal_blue'
        big = 4.5 + rr.random() * 3.5 if r > 12 else 3.0 + rr.random()
        out = Vector((math.cos(a), math.sin(a), 0))
        for i in range(rr.randint(4, 5)):
            tilt = rr.uniform(0.15, 0.6) if i else rr.uniform(0.05, 0.25)
            dirv = (Vector((0, 0, 1)) + out * tilt * rr.uniform(0.6, 1.4) +
                    Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0)) * tilt * 0.6)
            off = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0)) * (0.0 if i == 0 else 0.9)
            h = big if i == 0 else big * rr.uniform(0.3, 0.6)
            o.crystal(Vector((x, y, z)) + off, dirv, h, (0.55 + h * 0.09), m if i != 3 else
                      ('crystal_blue' if m == 'crystal_violet' else 'crystal_violet'), twist=rr.random())
        if r > 12:
            broken_paving(o, x, y, rr)


def tower(o):
    rr = random.Random(5)
    profile = [(7.6, ISLAND), (7.2, 3.0), (6.6, 5.0)]
    z = 5.0
    while z < 29.4:
        z = min(29.5, z + 2.2)
        profile.append((shaft_r(z) + rr.uniform(-0.04, 0.04), z))

    def tone(k, j):
        zz = profile[k][1]
        if zz < 4:
            return pick(rr, [('stone_soot', 0.35), ('moss', 0.25), ('stone_dark', 0.4)])
        if zz < 9:
            return pick(rr, [('stone_dark', 0.4), ('stone', 0.45), ('moss', 0.15)])
        return pick(rr, [('stone', 0.58), ('stone_light', 0.27), ('stone_dark', 0.15)])

    o.loft(profile, SIDES, tone)
    # slate string-courses (one with runes)
    for zc in (11.6, 21.2):
        r = shaft_r(zc)
        o.loft([(r - 0.1, zc), (r + 0.35, zc + 0.05), (r + 0.35, zc + 0.7), (r - 0.1, zc + 0.75)], SIDES, 'slate')
    for i in range(SIDES):
        a = 2 * math.pi * (i + 0.5) / SIDES
        if abs(math.degrees(a) - 270) < 12:
            continue
        r = shaft_r(21.6) + 0.38
        o.box((r * math.cos(a), r * math.sin(a), 21.6), (0.12, 0.6 if i % 2 else 0.35, 0.36), 'rune',
              Matrix.Rotation(a, 3, 'Z'))
    # crown: corbel flare, machicolation brackets, deck, broken merlons
    o.loft([(5.4, 29.5), (6.5, 31.0), (6.5, 32.0)], SIDES, lambda k, j: 'slate' if k == 1 else 'stone_dark')
    o.loft([(6.5, 32.0), (6.5, 32.0)], SIDES, 'pave_b', cap_top=True)
    for i in range(SIDES):
        a = 2 * math.pi * (i + 0.5) / SIDES
        M = outward(a, 5.6, 28.6)
        o.prism([(-0.3, 0), (0.3, 0), (0.3, 2.2), (-0.3, 2.2)], 1.4, M, 'stone')
    for i in range(14):
        a = 2 * math.pi * i / 14 + 0.1
        if i in (3, 9):
            # fallen merlon: a tilted block lying on the deck
            c = (5.0 * math.cos(a), 5.0 * math.sin(a), 32.35)
            o.box(c, (1.6, 1.1, 0.8), 'stone_dark', Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(0.3, 3, 'X'))
            continue
        h = rr.uniform(1.4, 3.2)
        tilt = rr.uniform(-0.12, 0.12)
        c = (6.0 * math.cos(a), 6.0 * math.sin(a), 32.0 + h / 2)
        o.box(c, (0.9, 1.7, h), pick(rr, [('stone', 0.6), ('stone_light', 0.4)]),
              Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(tilt, 3, 'X'))
    # brass emitter bowl
    o.loft([(0.9, 32.0), (2.5, 33.3), (2.25, 33.45), (0.75, 32.4)], 16, 'brass', closed=True)
    # crown crystals bursting outward
    for i, a in enumerate((0.4, 1.9, 3.1, 4.3, 5.5)):
        b = Vector((3.8 * math.cos(a), 3.8 * math.sin(a), 31.8))
        d = Vector((math.cos(a) * 0.55, math.sin(a) * 0.55, 1))
        o.crystal(b, d, rr.uniform(2.2, 3.4), 0.7, 'crystal_violet' if i % 2 else 'crystal_blue', twist=a)
    # buttresses framing the front and the back
    for deg in (-40, -140, 40, 140):
        a = math.radians(deg)
        M = outward(a, 0, 0) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
        outline = [(6.0, ISLAND - 0.01), (10.6, ISLAND - 0.01), (10.6, 4.5), (9.0, 8.5), (8.6, 14.0), (7.3, 17.5),
                   (6.8, 21.5), (5.6, 22.5)]
        o.prism(outline, 1.8, M, 'stone_dark',)
        # slate caps on the steps
        o.box(((9.8) * math.cos(a), 9.8 * math.sin(a), 6.6), (2.2, 2.0, 0.3), 'slate',
              Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(0.0, 3, 'X') @ Matrix.Rotation(-0.68, 3, 'Y'))
    # lancet windows: frame + glowing glass + sill
    for zc, angles in ((7.4, (0, 90, 180)), (16.0, (0, 90, 180, -20, -160)), (24.2, (0, 90, 180, -90))):
        for deg in angles:
            a = math.radians(deg)
            r = shaft_r(zc + 2)
            M = outward(a, r, zc)
            o.prism(lancet(2.3, 4.6), 1.0, M, 'stone_light')
            o.prism([(x * 0.62, z * 0.86 + 0.25) for x, z in lancet(2.3, 4.6)], 1.25,
                    M @ Matrix.Translation((0, -0.06, 0)), 'glass_violet', 'stone_dark')
            o.box(M @ Vector((0, -0.4, -0.12)), (2.8, 0.9, 0.3), 'slate', Matrix.Rotation(a + math.pi / 2, 3, 'Z'))
    # glowing fissures running down from the broken crown
    for deg, seed in ((25, 1), (148, 2), (-12, 3), (215, 4)):
        fr = random.Random(seed)
        a = math.radians(deg)
        z = 30.6
        prev = (a, z)
        while z > 12.5:
            z2 = z - fr.uniform(2.0, 3.4)
            a2 = prev[0] + math.radians(fr.uniform(-6, 6))
            p1 = Vector((math.cos(prev[0]), math.sin(prev[0]), 0)) * (shaft_r(prev[1]) + 0.02) + Vector((0, 0, prev[1]))
            p2 = Vector((math.cos(a2), math.sin(a2), 0)) * (shaft_r(z2) + 0.02) + Vector((0, 0, z2))
            seg = p2 - p1
            q = Vector((0, 0, 1)).rotation_difference(seg.normalized())
            mid = (p1 + p2) / 2
            w = 0.42 * (z2 - 10) / 20 + 0.12
            M = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
            nrm = Vector((math.cos(a2), math.sin(a2), 0))
            # orient the thin side along the wall normal
            loc_x = (q.to_matrix().inverted() @ nrm)
            spin = math.atan2(loc_x.y, loc_x.x)
            o.box(mid, (0.25, w, seg.length + 0.15), 'fissure', q.to_matrix() @ Matrix.Rotation(spin, 3, 'Z'))
            prev = (a2, z2)
            z = z2


def entrance(o):
    """Front door with an arched frame, canopy, banners, merchant counter (front = -Y)."""
    rr = random.Random(9)
    F = Matrix.Identity(4)
    # jambs and arch (stone frame protruding from the wall)
    for sx in (-1, 1):
        o.box((sx * 2.95, -7.6, ISLAND + 4.2), (1.3, 3.0, 8.4), 'stone_light')
        o.box((sx * 2.95, -8.0, ISLAND + 0.3), (1.6, 2.4, 0.6), 'stone_dark')
    outer = lancet(7.2, 4.4, spring=0.42, n=5)
    inner = lancet(4.6, 2.6, spring=0.42, n=5)
    arch = [(3.6, 0)] + outer[2:] + [(-3.6, 0), (-2.3, 0)] + list(reversed(inner))[:-1]
    o.prism(arch, 3.0, Matrix.Translation((0, -7.6, ISLAND + 8.4)), 'stone_light', 'stone')
    # keystone with a rune
    o.box((0, -9.15, ISLAND + 12.2), (0.9, 0.3, 1.1), 'rune')
    # door leaves (recessed), iron bands, brass rings
    o.prism([(x, z) for x, z in lancet(4.6, 11.0, spring=0.42, n=5)], 0.5,
            Matrix.Translation((0, -7.9, ISLAND)), 'wood_dark', 'wood')
    o.box((0, -8.17, ISLAND + 5.0), (0.12, 0.1, 9.6), 'wood')
    for zb in (1.6, 4.6, 7.4):
        o.box((0, -8.2, ISLAND + zb), (4.5, 0.12, 0.28), 'iron')
    for sx in (-0.7, 0.7):
        o.cyl(Matrix.Translation((sx, -8.3, ISLAND + 4.3)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), 0.42, 0.42,
              0.12, 8, 'brass')
    # steps of the doorway
    o.box((0, -8.9, ISLAND + 0.15), (5.4, 1.2, 0.3), 'stone_light')
    # sigil above the canopy: brass ring + eight-pointed glowing star
    zc = ISLAND + 16.6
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
    M = Matrix.Translation((0, -(rw + 0.15), zc))
    o.prism(star, 0.3, M, 'rune', 'brass')
    Mring = Matrix.Translation((0, -(rw + 0.05), zc)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    for v in ring_verts:
        v.co = Mring @ v.co
    # canopy: crooked dark posts, beams, gabled slate roof abutting the tower
    py = -13.4
    for sx in (-1, 1):
        lean = Matrix.Rotation(sx * 0.03, 3, 'Y') @ Matrix.Rotation(rr.uniform(-0.02, 0.02), 3, 'X')
        o.box((sx * 4.1, py, ISLAND + 5.2), (0.7, 0.7, 10.4), 'wood', lean)
        o.box((sx * 4.1, py, ISLAND + 0.25), (1.1, 1.1, 0.5), 'stone_dark')
        o.box((sx * 4.1, (py - 6.6) / 2, ISLAND + 10.35), (0.55, 7.0, 0.6), 'wood_dark')     # side beam to the wall
        o.box((sx * 3.3, py + 0.55, ISLAND + 9.4), (1.6, 0.35, 0.35), 'wood_dark',
              Matrix.Rotation(sx * 0.75, 3, 'Y'))                                          # brace
    o.box((0, py, ISLAND + 10.6), (9.4, 0.6, 0.6), 'wood_dark')                         # front beam
    ridge_z, eave_z, half = ISLAND + 13.6, ISLAND + 10.8, 5.0
    slope = math.atan2(ridge_z - eave_z, half)
    L = math.hypot(half, ridge_z - eave_z) + 0.3
    for sx in (-1, 1):
        rot = Matrix.Rotation(sx * slope, 3, 'Y')
        o.box((sx * half / 2, (py - 0.9 - 6.0) / 2, (ridge_z + eave_z) / 2 + 0.2), (L, 8.4, 0.35), 'slate', rot)
        o.box((sx * half / 2, py - 0.95, (ridge_z + eave_z) / 2 + 0.05), (L, 0.25, 0.5), 'wood_dark', rot)
    o.box((0, (py - 0.9 - 6.0) / 2, ridge_z + 0.35), (0.5, 8.4, 0.4), 'slate_dark')
    gable = [(-half + 0.4, 0), (half - 0.4, 0), (0, ridge_z - eave_z - 0.3)]
    o.prism(gable, 0.3, Matrix.Translation((0, py - 0.2, eave_z + 0.05)), 'wood')
    # small round window in the gable
    o.cyl(Matrix.Translation((0, py - 0.4, eave_z + 1.0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), 0.55, 0.55, 0.2,
          10, 'glass_blue')
    # hanging lanterns at the canopy front
    for sx in (-1, 1):
        x = sx * 3.0
        o.box((x, py - 0.1, ISLAND + 9.75), (0.08, 0.08, 1.1), 'iron')
        o.cyl(Matrix.Translation((x, py - 0.1, ISLAND + 8.8)), 0.42, 0.42, 0.9, 6, 'glass_violet')
        o.cyl(Matrix.Translation((x, py - 0.1, ISLAND + 9.35)), 0.55, 0.15, 0.3, 6, 'iron')
        o.cyl(Matrix.Translation((x, py - 0.1, ISLAND + 8.28)), 0.5, 0.5, 0.15, 6, 'iron')
    # banners on the tower either side of the door
    for deg in (-112, -68):
        a = math.radians(deg)
        zc = 15.5
        r = shaft_r(zc + 6) + 0.25
        M = outward(a, r, zc)
        o.prism([(-1.3, 0), (0, 1.1), (1.3, 0), (1.3, 9.0), (-1.3, 9.0)], 0.12, M, 'cloth')
        o.prism([(-1.45, 0), (1.45, 0), (1.45, 0.3), (-1.45, 0.3)], 0.4, M @ Matrix.Translation((0, 0, 9.0)),
                'brass_dark')
        o.prism([(0, -0.9), (0.6, 0), (0, 0.9), (-0.6, 0)], 0.16, M @ Matrix.Translation((0, -0.03, 5.6)), 'rune',
                'cloth_edge')
    # merchant counter: dark wood, front panel, books, crystal ball, candle, scroll
    cy, top = -11.6, ISLAND + 2.7
    o.box((0, cy, ISLAND + 1.25), (6.4, 1.5, 2.5), 'wood')
    for sx in (-3.1, 0, 3.1):
        o.box((sx, cy - 0.78, ISLAND + 1.25), (0.35, 0.14, 2.5), 'wood_dark')
    o.box((0, cy - 0.81, ISLAND + 1.25), (2.2, 0.1, 1.2), 'cloth')
    o.box((0, cy - 0.85, ISLAND + 1.25), (0.5, 0.1, 0.5), 'rune')
    o.box((0, cy, top - 0.1), (7.0, 1.9, 0.25), 'wood_dark')
    # stacked books
    bx = -2.4
    zz = top
    for i, (m, w) in enumerate((('book_red', 1.3), ('book_blue', 1.15), ('book_green', 1.2), ('book_red', 0.95))):
        h = 0.32
        o.box((bx, cy + 0.1, zz + h / 2), (w, 0.95, h), m, Matrix.Rotation(rr.uniform(-0.3, 0.3), 3, 'Z'))
        o.box((bx + 0.05, cy + 0.1, zz + h / 2), (w - 0.12, 0.85, h - 0.1), 'parchment',
              Matrix.Rotation(rr.uniform(-0.3, 0.3), 3, 'Z'))
        zz += h
    # open book on a lectern-like wedge
    o.prism([(-0.7, 0), (0.7, 0), (0.7, 0.2), (-0.7, 0.55)], 1.0,
            Matrix.Translation((-0.4, cy + 0.1, top)) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), 'wood_dark')
    for sx in (-1, 1):
        rot = Matrix.Rotation(-0.25, 3, 'X') @ Matrix.Rotation(sx * 0.12, 3, 'Y')
        o.box((-0.4 + sx * 0.55, cy + 0.1, top + 0.5), (1.05, 1.3, 0.1), 'parchment', rot)
    o.box((-0.4, cy + 0.12, top + 0.43), (2.25, 1.4, 0.06), 'book_blue', Matrix.Rotation(-0.25, 3, 'X'))
    # crystal ball on a brass stand
    o.cyl(Matrix.Translation((1.6, cy + 0.1, top + 0.2)), 0.45, 0.3, 0.4, 8, 'brass')
    o.ico(Matrix.Translation((1.6, cy + 0.1, top + 0.85)) @ Matrix.Diagonal((0.55, 0.55, 0.55, 1)), 'glass_blue',
          sub=1, jit=0.0)
    # candle
    o.cyl(Matrix.Translation((2.8, cy - 0.2, top + 0.35)), 0.16, 0.16, 0.7, 6, 'parchment')
    o.cyl(Matrix.Translation((2.8, cy - 0.2, top + 0.85)), 0.09, 0.0, 0.3, 5, 'flame')
    o.cyl(Matrix.Translation((2.8, cy - 0.2, top + 0.05)), 0.3, 0.3, 0.1, 6, 'brass_dark')
    # scroll
    o.cyl(Matrix.Translation((0.7, cy - 0.55, top + 0.12)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), 0.12, 0.12,
          1.3, 6, 'parchment')
    # a chest and a book pile on the terrace beside the counter
    o.box((-5.6, -11.0, ISLAND + 0.6), (1.8, 1.2, 1.2), 'wood', Matrix.Rotation(0.2, 3, 'Z'))
    o.box((-5.6, -11.0, ISLAND + 0.62), (1.9, 0.25, 1.25), 'iron', Matrix.Rotation(0.2, 3, 'Z'))
    for i, m in enumerate(('book_green', 'book_red', 'book_blue')):
        o.box((5.4, -10.6, ISLAND + 0.17 + i * 0.32), (1.2, 0.9, 0.3), m, Matrix.Rotation(i * 0.4, 3, 'Z'))


def beam(o):
    o.cyl(Matrix.Translation((0, 0, 36.0)), 0.9, 0.9, 7.8, 12, 'beam_core', cap=False)
    o.cyl(Matrix.Translation((0, 0, 36.0)), 2.0, 1.7, 7.4, 16, 'beam_glow', cap=False)
    o.cyl(Matrix.Translation((0, 0, 35.8)), 3.2, 2.4, 6.6, 16, 'beam_haze', cap=False)


def top_island(o):
    """Floating upper part: torn rock island, platform, observatory drum (the dome is separate)."""
    rr = random.Random(13)
    rock = [(0.5, 39.0), (1.8, 39.9), (3.2, 41.0), (4.5, 42.2), (5.9, 43.3), (7.1, 44.1)]
    prof = rock + [(8.9, 44.4), (8.9, 45.4), (5.6, 45.4), (5.6, 52.0), (6.25, 52.15), (6.25, 52.95), (5.7, 53.05)]
    nr = len(rock)
    jit = {}

    def jitter(k, j):
        if k >= nr:
            return 0.0, 0.0
        key = (k, j % SIDES)
        if key not in jit:
            amp = 0.15 + 0.12 * (nr - k)
            jit[key] = (rr.uniform(-amp, amp) * (0.6 if k == nr - 1 else 1), rr.uniform(-0.5, 0.5) if k < nr - 1 else 0)
        return jit[key]

    def tone(k, j):
        if k < nr - 1:
            return pick(rr, [('rock', 0.5), ('rock_dark', 0.35), ('stone_dark', 0.15)])
        if k == nr - 1:
            return pick(rr, [('rock', 0.4), ('moss', 0.6)])
        if k == nr:
            return 'slate'
        if k == nr + 1:
            return 'pave_a' if j % 2 else 'pave_c'
        if k == nr + 2:
            return pick(rr, [('stone', 0.6), ('stone_light', 0.4)])
        return 'slate' if k == nr + 3 else 'stone_light'

    o.loft(prof, SIDES, tone, jitter=jitter, cap_bottom=True)
    # crystals hanging under the rock
    for i, a in enumerate((0.3, 1.6, 2.7, 3.9, 5.1)):
        r = 2.0 + (i % 2) * 1.6
        b = Vector((r * math.cos(a), r * math.sin(a), 40.6 + (i % 2) * 1.2))
        o.crystal(b, (math.cos(a) * 0.5, math.sin(a) * 0.5, -1), rr.uniform(1.8, 2.8), 0.5,
                  'crystal_blue' if i % 2 else 'crystal_violet', twist=a)
    # brass receiver ring at the rock tip
    o.loft([(0.6, 38.6), (1.6, 39.0), (1.5, 39.3), (0.5, 39.1)], 12, 'brass', closed=True)
    # railing: iron posts + rail
    for i in range(28):
        a = 2 * math.pi * i / 28
        o.box((8.45 * math.cos(a), 8.45 * math.sin(a), 46.2), (0.25, 0.25, 1.6), 'iron', Matrix.Rotation(a, 3, 'Z'))
    o.loft([(8.3, 46.9), (8.6, 46.9), (8.6, 47.15), (8.3, 47.15)], 40, 'brass_dark', closed=True)
    # drum: pilasters and glowing lancets
    for i in range(8):
        a = 2 * math.pi * i / 8
        o.box((5.75 * math.cos(a), 5.75 * math.sin(a), 48.7), (0.7, 0.9, 6.6), 'stone_light', Matrix.Rotation(a, 3, 'Z'))
        a2 = a + math.pi / 8
        M = outward(a2, 5.45, 46.4)
        o.prism(lancet(1.7, 4.6), 0.6, M, 'glass_blue', 'stone_dark')
        o.prism([(-1.15, 0), (1.15, 0), (1.15, 0.25), (-1.15, 0.25)], 0.9, M @ Matrix.Translation((0, 0, -0.3)),
                'slate')


def dome(o):
    """Rotating observatory dome with a slit, brass ribs, telescope, finial and floating crystal."""
    rr = random.Random(17)
    zb, rd = 53.0, 5.75
    prof = []
    for i in range(8):
        t = i / 7 * math.pi / 2
        prof.append((max(rd * math.cos(t), 0.35), zb + rd * 1.08 * math.sin(t)))
    az = math.radians(-45)   # telescope azimuth (front-right)
    slit_j = int(round((az % (2 * math.pi)) / (2 * math.pi) * SIDES - 0.5)) % SIDES

    def tone(k, j):
        if j in (slit_j, (slit_j + 1) % SIDES) and 0 < k < 6:
            return 'slit'
        return 'brass' if j % 3 == 0 else 'slate'

    o.loft(prof, SIDES, tone, a0=math.pi / SIDES * 0, cap_top=True)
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
    o.cyl(along(9.85), 0.95, 0.95, 0.12, 12, 'glass_blue')
    # finial and the floating crystal above the dome (pivot = dome axis)
    top = zb + rd * 1.08
    o.cyl(Matrix.Translation((0, 0, top + 0.3)), 0.6, 0.3, 0.8, 8, 'brass')
    o.cyl(Matrix.Translation((0, 0, top + 1.4)), 0.22, 0.05, 1.6, 6, 'brass')
    o.crystal(Vector((0, 0, top + 3.0)), (0, 0, 1), 3.4, 0.7, 'crystal_violet')
    o.crystal(Vector((0, 0, top + 3.0)), (0, 0, -1), 1.8, 0.7, 'crystal_violet')


RING_C = Vector((0, 0, 50.5))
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
    o.loft([(r - w / 2, -h / 2), (r + w / 2, -h / 2), (r + w / 2, h / 2), (r - w / 2, h / 2)], 72,
           lambda k, j: 'brass' if k != 2 else 'brass_dark', closed=True)
    n = 12 if idx == 0 else 8
    for i in range(n):
        a = 2 * math.pi * i / n
        o.box(((r + w / 2 + 0.03) * math.cos(a), (r + w / 2 + 0.03) * math.sin(a), 0),
              (0.12, 0.35 if i % 3 else 0.9, 0.3), 'rune', Matrix.Rotation(a, 3, 'Z'))
        o.box(((r - w / 2 - 0.05) * math.cos(a), (r - w / 2 - 0.05) * math.sin(a), 0), (0.3, 0.45, 0.7),
              'brass_dark', Matrix.Rotation(a, 3, 'Z'))
    if idx == 1:
        # a small planet riding on the meridian ring
        o.ico(Matrix.Translation((0, r + 1.1, 0)) @ Matrix.Diagonal((0.85, 0.85, 0.85, 1)), 'crystal_blue', sub=1,
              jit=0.0)
        o.box((0, r + 0.55, 0), (0.25, 0.4, 0.25), 'brass')


STONES = [  # azimuth, radius, height, size
    (10, 12.0, 18.0, 2.0), (70, 12.6, 26.0, 2.4), (130, 11.8, 20.0, 1.9),
    (190, 12.4, 29.0, 2.2), (250, 12.2, 23.0, 2.1), (310, 12.8, 16.5, 2.3),
]


def rune_stone(o, k, size):
    rr = random.Random(100 + k)
    S = Matrix.Diagonal((size * 0.85, size * 0.7, size * 1.25, 1))
    o.ico(Matrix.Rotation(rr.uniform(0, 3), 4, 'Z') @ S, 'stone_dark' if k % 2 else 'rock', sub=1, jit=0.22,
          seed=k)
    # glyph on the outward side (+X local: the object is turned so +X faces away from the tower)
    gx = size * 0.82
    o.box((gx, 0, 0), (0.4, 0.3, size * 1.3), 'rune')
    o.box((gx, 0, size * 0.25), (0.4, size * 0.9, 0.26), 'rune', Matrix.Rotation(0.6, 3, 'X'))
    o.box((gx, 0, -size * 0.25), (0.4, size * 0.9, 0.26), 'rune', Matrix.Rotation(-0.6, 3, 'X'))
    o.box((-gx * 0.9, 0, 0), (0.4, size * 0.8, 0.26), 'rune')
    o.box((0, gx * 0.85, 0.1), (size * 0.6, 0.4, 0.26), 'rune')
    o.box((0, -gx * 0.85, -0.1), (0.26, 0.4, size * 0.7), 'rune')
    # a crumb of debris trailing under it
    o.ico(Matrix.Translation((0.2, 0.3, -size * 1.9)) @ Matrix.Diagonal((0.35, 0.3, 0.4, 1)), 'rock_dark', sub=0,
          seed=k + 7)


def shards(o):
    rr = random.Random(31)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.4
        r = rr.uniform(2.6, 3.4)
        c = Vector((r * math.cos(a), r * math.sin(a), rr.uniform(35.8, 38.4)))
        M = Matrix.Translation(c) @ Matrix.Rotation(rr.uniform(0, 3), 4, 'Z') @ Matrix.Diagonal((0.55, 0.45, 0.75, 1))
        o.ico(M, 'rock_dark' if i % 2 else 'rock', sub=0, jit=0.25, seed=40 + i)


def lanterns(o):
    rr = random.Random(41)
    a0, a1 = GAP[1], GAP[0] + 2 * math.pi
    for i in range(14):
        a = a0 + (a1 - a0) * (i + 0.5) / 14 + rr.uniform(-0.08, 0.08)
        r = rr.uniform(12.4, 15.6)
        x, y = r * math.cos(a), r * math.sin(a)
        m = 'lantern' if i % 3 else 'lantern_violet'
        z = 0.42
        o.cyl(Matrix.Translation((x, y, z)), 1.0, 0.75, 0.16, 8, 'lily')           # leaf raft
        o.cyl(Matrix.Translation((x, y, z + 0.6)), 0.6, 0.48, 1.05, 6, m)          # paper body
        o.cyl(Matrix.Translation((x, y, z + 1.24)), 0.68, 0.16, 0.3, 6, 'wood_dark')


# ------------------------------------------------------------------------------------------------ assemble


def build():
    clear()
    materials()
    objs = []
    base = Mesh('iglica_base')
    plaza(base)
    crystals(base)
    tower(base)
    entrance(base)
    objs.append(base.build())
    fx = Mesh('fx_beam')
    beam(fx)
    objs.append(fx.build())
    top = Mesh('anim_top', origin=(0, 0, 41.0))
    top_island(top)
    objs.append(top.build())
    dm = Mesh('anim_dome', origin=(0, 0, 53.0))
    dome(dm)
    objs.append(dm.build())
    sh = Mesh('anim_shards', origin=(0, 0, 36.5))
    shards(sh)
    objs.append(sh.build())
    ln = Mesh('anim_lanterns', origin=(0, 0, 0.45))
    lanterns(ln)
    objs.append(ln.build())
    for idx, (name, r, tilt, azim) in enumerate(RINGS):
        m = Mesh(name)
        armillary(m, r, idx)
        ob = m.build()
        ob.location = RING_C
        ob.rotation_euler = ring_rot(tilt, azim).to_euler()
        objs.append(ob)
    for k, (az, r, z, size) in enumerate(STONES):
        m = Mesh(f'anim_stone_{k + 1}')
        rune_stone(m, k, size)
        ob = m.build()
        a = math.radians(az)
        ob.location = (r * math.cos(a), r * math.sin(a), z)
        ob.rotation_euler = (0.0, 0.0, a)
        objs.append(ob)
    # parent the dome to the floating top so the game can move them together
    return objs


def tri_count(objs):
    total, per = 0, {}
    for ob in objs:
        n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        per[ob.name] = n
        total += n
    return total, per


def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True)


# ------------------------------------------------------------------------------------------------ render


def stage():
    sc = bpy.context.scene
    world = bpy.data.worlds.new('sky')
    sc.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    nt = world.node_tree
    nt.nodes.clear()
    sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sky_type = 'MULTIPLE_SCATTERING'
    except Exception:
        sky.sky_type = 'HOSEK_WILKIE'
    for attr, val in (('sun_elevation', math.radians(28)), ('sun_rotation', math.radians(-128)),
                      ('altitude', 200.0), ('air_density', 1.0), ('aerosol_density', 1.6)):
        if hasattr(sky, attr):
            setattr(sky, attr, val)
    if hasattr(sky, 'sun_disc'):
        sky.sun_disc = False
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.16
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(sky.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    # ground: street cobbles around the plaza (render only)
    mat('ground', '#6E675C', 0.95)
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.01))
    g = bpy.context.active_object
    g.name = 'render_ground'
    g.data.materials.append(MAT['ground'])
    # afternoon sun from the front-left
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 3.4
    sun.color = (1.0, 0.86, 0.68)
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new('sun', sun)
    so.rotation_euler = (math.radians(55), 0, math.radians(-38))
    sc.collection.objects.link(so)
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Punchy'
    except Exception:
        pass
    return g


def camera(loc, target, lens, ortho=None):
    data = bpy.data.cameras.new('cam')
    data.lens = lens
    data.clip_end = 2000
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


def render(shot, ground):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(OUT, f'{VERSION}_{shot}.png')
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    if shot == '3':
        # silhouette: every surface flat black on a pale background (Cycles; Workbench/Eevee need a GPU)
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
        sc.cycles.samples = 4
        sc.cycles.use_denoising = False
        ground.hide_render = True
        for ob in bpy.data.objects:
            if ob.type == 'LIGHT' or ob.name == 'fx_beam':
                ob.hide_render = True    # the beam is light, not mass: the floating gap must read
        camera(at(-90, 160, 33), (0, 0, 33), 50, ortho=118)
    else:
        sc.cycles.samples = SAMPLES
        sc.cycles.use_denoising = True
        try:
            sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        except Exception:
            pass
        sc.cycles.max_bounces = 4
        sc.cycles.transparent_max_bounces = 8
        ground.hide_render = False
        if shot == '1':
            camera(at(-118, 58, 5.5), (0, 0, 28), 19)
        else:
            camera(at(-62, 104, 76), (0, 0, 27), 25)
    bpy.ops.render.render(write_still=True)
    print('rendered', sc.render.filepath)


if __name__ == '__main__' or True:
    objs = build()
    total, per = tri_count(objs)
    print('TRIS', total, per)
    os.makedirs(OUT, exist_ok=True)
    if '--no-export' not in argv:
        export(objs, os.path.join(OUT, f'{VERSION}.glb'))
    if SHOTS:
        ground = stage()
        for s in SHOTS:
            render(s, ground)
