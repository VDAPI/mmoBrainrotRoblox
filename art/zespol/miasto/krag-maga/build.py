"""Krąg Ćwiczebny Iglicy v2 (miasto.krag-maga): the mage's training ground next to Iglica Maga, style C "Chłodny zmierzch".

A round stone terrace cut into the slope by the west wall: masonry retaining wall in front with stairs down to the
street, a low parapet (murek) around the platform, the hill rising behind it with boulders. In the paving: a dimmed
violet rune circle (two rune rings, six target marks: three wedges, three small circles; no symbols) inside a brass
band. On the back arc three golem-dummies of chamfered stone blocks in 2-3 tones with a cracked rune plate on the chest
and a crystal head (scorched #2A2A2E, loose stones at their feet; one with frost over its left half, one missing a
forearm), three short stone pillars with floating target orbs, two orbs floating free in brass rings, scorch marks on
the paving, a lectern with an open spellbook and a candle, four rune stones and two fire baskets on the parapet, two
small lanterns at the foot of the stairs (warm fire and lanterns stay the brightest).
v2: hexagram and the three lamp posts removed, golems rebuilt, frost shell instead of the ice bush, dusk sky in all shots.

Roblox: every exported mesh is named `<group>_<material>__<RobloxMaterial>` and carries one material. Static groups:
`teren` (slope, boulders), `krag` (platform, circle, props), `golem_1..3`; animated: `anim_orb_1..5` (bob/spin).
Front (stairs) = -Y in Blender = +Z in Roblox (glTF Y up). 1 unit = 1 stud; street in front of the stairs at z 0,
platform top at z 4.

python3 art/zespol/miasto/krag-maga/build.py [--out DIR] [--render 1,2,3] [--samples 32] [--res 100]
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
R = random.Random(17)

# ------------------------------------------------------------------------------------------------ scene, materials (shared with iglica-maga)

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




# ------------------------------------------------------------------------------------------------ masonry (from iglica-maga)

SIDES = 24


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





def lamp_head(o, p, small=False):
    """Lantern: metal base plate, warm glass body, pyramid cap with a ring."""
    s = 0.75 if small else 1.0
    o.cyl(Matrix.Translation(p + Vector((0, 0, 0.06 * s))), 0.5 * s, 0.5 * s, 0.12 * s, 4, 'metal')
    o.cyl(Matrix.Translation(p + Vector((0, 0, 0.6 * s))) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.42 * s,
          0.5 * s, 0.95 * s, 4, 'lantern')
    o.cyl(Matrix.Translation(p + Vector((0, 0, 1.3 * s))) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0.72 * s,
          0.08 * s, 0.55 * s, 4, 'metal')
    o.cyl(Matrix.Translation(p + Vector((0, 0, 1.68 * s))), 0.14 * s, 0.14 * s, 0.25 * s, 5, 'metal')


# ------------------------------------------------------------------------------------------------ plaza, pond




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
    lp = nt.nodes.new('ShaderNodeLightPath')
    st = nt.nodes.new('ShaderNodeMath')
    st.operation = 'MULTIPLY_ADD'          # strength = cam * (cam_strength - 6.5) + 6.5
    nt.links.new(lp.outputs['Is Camera Ray'], st.inputs[0])
    st.inputs[1].default_value = SKY_CAM - 6.5
    st.inputs[2].default_value = 6.5
    nt.links.new(st.outputs[0], bg.inputs['Strength'])
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(mix.outputs['Result'], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])


SKY_CAM = 0.62          # sky seen by the camera: ~#1A2236 -> #3A4A6A after the 0.7 exposure
SUN_AZ, SUN_EL = math.radians(-50), math.radians(7)
SUN_DIR = (math.cos(SUN_EL) * math.cos(SUN_AZ), math.cos(SUN_EL) * math.sin(SUN_AZ), math.sin(SUN_EL))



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



WARM = '#FFB35C'
VIOLET_DIM = '#5E52C8'    # rune circle: #7A6CFF dimmed (Neon brightness follows the colour in Roblox)


def materials():
    # STYL.md palette + Iglica Maga accents (brass, violet, muted crystal)
    mat('stone_a', '#8E8C88', 'Slate', 0.9)
    mat('stone_b', '#A7A49D', 'Slate', 0.88)
    mat('stone_c', '#7B7975', 'Slate', 0.9)
    mat('stone_dark', '#5E5C59', 'Slate', 0.92)
    mat('stone_soot', '#4A4845', 'Slate', 0.95)
    mat('mortar', '#4C4C50', 'Slate', 0.95)
    mat('polished', '#6E6C6A', 'Marble', 0.55)
    mat('polished_b', '#62605E', 'Marble', 0.55)
    mat('moss', '#3F6136', 'Grass', 0.95)
    mat('wood', '#3B2A1F', 'Wood', 0.8)
    mat('metal', '#1E1E22', 'SmoothPlastic', 0.45, 0.6)
    mat('brass', '#C9A050', 'SmoothPlastic', 0.35, 1.0)
    mat('brass_dark', '#8E7038', 'SmoothPlastic', 0.45, 1.0)
    mat('rock', '#5C6168', 'Rock', 0.95)
    mat('rock_dark', '#4E545B', 'Rock', 0.95)
    mat('pave_a', '#7E7B76', 'Cobblestone', 0.9)
    mat('pave_b', '#6C6965', 'Cobblestone', 0.92)
    mat('pave_c', '#8A8782', 'Cobblestone', 0.9)
    mat('grass', '#557A45', 'Grass', 0.95)
    mat('grass_b', '#3F6136', 'Grass', 0.95)
    mat('earth', '#5F5242', 'Ground', 0.95)
    mat('soot', '#2A2A2E', 'Slate', 0.98)
    mat('fire_out', '#FF7A30', 'Neon', 0.5, emit='#FF7A30', estr=2.2)
    mat('fire_mid', WARM, 'Neon', 0.5, emit=WARM, estr=2.6)
    mat('fire_core', '#FFD08A', 'Neon', 0.5, emit='#FFD08A', estr=2.4)
    mat('iron', '#2B2B30', 'Metal', 0.6, 0.7)
    mat('ice_shell', '#BCDAEA', 'Ice', 0.12, emit='#7FA8C8', estr=0.15, alpha=0.68)
    mat('rune', VIOLET_DIM, 'Neon', 0.3, emit=VIOLET_DIM, estr=0.7)
    mat('rune_glyph', '#6F62E0', 'Neon', 0.3, emit='#6F62E0', estr=1.2)
    mat('crystal', '#6A78C8', 'Glass', 0.15, emit='#6A78C8', estr=0.5)
    mat('crystal_dark', '#56619F', 'Glass', 0.15, emit='#56619F', estr=0.35)
    mat('ice', '#B4D2E2', 'Ice', 0.12, emit='#7FA8C8', estr=0.15, alpha=0.8)
    mat('frost', '#C8DCE8', 'Ice', 0.3)
    mat('orb_core', '#7A6CFF', 'Neon', 0.3, emit='#7A6CFF', estr=1.8)
    mat('orb_glass', '#9A90E8', 'Glass', 0.05, alpha=0.3)
    mat('lantern', WARM, 'Neon', 0.5, emit=WARM, estr=9.0)
    mat('flame', '#FFB35C', 'Neon', 0.5, emit='#FFB35C', estr=9.0)
    mat('candle', '#D8CBB0', 'SmoothPlastic', 0.8)
    mat('parchment', '#D8CBB0', 'SmoothPlastic', 0.9)
    mat('ink', '#3A3150', 'SmoothPlastic', 0.9)
    mat('leather', '#4A2E2A', 'Leather', 0.8)
    mat('cloth', '#1E2A44', 'Fabric', 0.9)


# ------------------------------------------------------------------------------------------------ helpers


def cbox(o, M, size, m, bev=0.14, taper=1.0, jit=0.0, seed=0):
    """Chamfered box (44 tris) with its centre at matrix M; taper scales the top face in x/y; jit (0..0.2) pushes
    the vertices about by that fraction of the size so the block reads as hewn stone."""
    t = bmesh.new()
    g = bmesh.ops.create_cube(t, size=1.0)
    for v in t.verts:
        k = taper if v.co.z > 0 else 1.0
        v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2]))
    b = min(bev, min(size) * 0.3)
    bmesh.ops.bevel(t, geom=list(t.edges), offset=b, segments=1, affect='EDGES', profile=0.5)
    i = o.mi(m)
    for f in t.faces:
        f.material_index = i
    if jit:
        rj = random.Random(seed)
        for v in t.verts:
            v.co += Vector((rj.uniform(-jit, jit) * size[0], rj.uniform(-jit, jit) * size[1],
                            rj.uniform(-jit, jit) * size[2] * 0.6))
    for v in t.verts:
        v.co = M @ v.co
    me = bpy.data.meshes.new('_tmp')
    t.to_mesh(me)
    t.free()
    o.bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def frame(pos, yaw=0.0):
    return Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, 'Z')


def face_center(a):
    """Yaw that turns local -Y towards the platform centre for an object at azimuth a."""
    return a - math.pi / 2


GLYPHS = [
    [((0, -.5), (0, .5)), ((0, .22), (.36, .46)), ((0, -.02), (.36, .22))],
    [((0, -.5), (0, .5)), ((0, .5), (.34, .2)), ((.34, .2), (0, -.06)), ((0, -.06), (.34, -.5))],
    [((-.3, .5), (.3, -.5)), ((.3, .5), (-.3, -.5))],
    [((0, -.5), (0, .5)), ((-.32, .5), (0, .14)), ((.32, .5), (0, .14))],
    [((-.3, -.5), (-.3, .5)), ((.3, -.5), (.3, .5)), ((-.3, .5), (.3, -.08)), ((.3, .5), (-.3, -.08))],
    [((0, -.5), (0, .5)), ((-.3, .28), (.3, .28)), ((-.3, -.12), (.3, -.12))],
    [((.25, .5), (-.25, 0)), ((-.25, 0), (.25, -.5))],
    [((0, .5), (-.3, 0)), ((-.3, 0), (0, -.5)), ((0, -.5), (.3, 0)), ((.3, 0), (0, .5))],
]


def glyph(o, M, idx, scale, m, w=0.14, depth=0.07, flat=False):
    """Rune made of bars in the local x/z plane of M, standing out along local -Y. flat=True (runes inlaid in the
    floor, seen from above): only the top face of each bar, 2 tris instead of 12."""
    for (ax, az), (bx, bz) in GLYPHS[idx % len(GLYPHS)]:
        ax, az, bx, bz = ax * scale, az * scale, bx * scale, bz * scale
        L = math.hypot(bx - ax, bz - az)
        th = math.atan2(bz - az, bx - ax)
        if flat:
            d = Vector(((bx - ax) / L, 0, (bz - az) / L)) * (L + w) / 2
            nrm = Vector((-d.z, 0, d.x)).normalized() * w / 2
            c = Vector(((ax + bx) / 2, -depth, (az + bz) / 2))
            o.face([M @ (c - d - nrm), M @ (c + d - nrm), M @ (c + d + nrm), M @ (c - d + nrm)], m)
            continue
        c = M @ Vector(((ax + bx) / 2, -depth / 2, (az + bz) / 2))
        rot = M.to_3x3() @ Matrix.Rotation(-th, 3, 'Y')
        o.box(c, (L + w, depth, w), m, rot)


def floor_frame(x, y, z, yaw):
    """Matrix whose local x/z plane lies on the floor (local z -> +Y rotated by yaw, local -Y -> up)."""
    return frame((x, y, z), yaw) @ Matrix.Rotation(-math.pi / 2, 4, 'X')


def splat(o, x, y, z, r, m, rr, n=11, inner=0.55):
    """Irregular flat star (scorch mark, frost patch)."""
    pts = []
    a0 = rr.uniform(0, 6.3)
    for i in range(2 * n):
        a = a0 + math.pi * i / n
        rad = r * (rr.uniform(0.75, 1.15) if i % 2 == 0 else rr.uniform(inner * 0.8, inner * 1.1))
        pts.append((x + rad * math.cos(a), y + rad * math.sin(a), z))
    o.face(pts, m)


# ------------------------------------------------------------------------------------------------ dimensions

PT = 4.0            # platform top (paving mortar level); street at z 0
RP = 11.0           # inner radius of the parapet = paved area
WALL_R = 11.9       # outer face of the retaining wall
STAIR_W = 2.6       # half width of the stairs
STAIR_N, STAIR_RUN = 6, 1.05
SLAB = 0.12         # slab thickness above the mortar
STONES3 = [('stone_a', 0.45), ('stone_b', 0.3), ('stone_c', 0.25)]
GOLEMS = [(52, 8.2, 1), (90, 8.6, 2), (128, 8.2, 3)]       # azimuth deg, radius, variant
PILLARS = [(-58, 8.7), (-12, 8.9), (-168, 8.9)]
AIR_ORBS = [(22, 9.0, 7.2), (158, 9.0, 7.8)]
LECTERN = (-128, 8.4)
RUNESTONES = [8, 172, 71, 109]
BASKETS = [-38, -142]      # fire baskets on the parapet (PointLights 1, 2)


def stairs_gap(a):
    return math.sin(a) < 0 and abs(RP * math.cos(a)) < STAIR_W + 0.25


def ground_h(x, y):
    """The slope: falls to the street in front (y < -12.5), rises 6-7 studs behind the terrace."""
    r = math.hypot(x, y)
    h = 4.0 + 0.32 * y + 0.7 * math.sin(x * 0.17 + 0.6) * math.cos(y * 0.13) + 0.4 * math.sin(x * 0.4 + y * 0.31)
    if r < 22:
        h = min(h, PT + 0.75 + max(0.0, r - 12.0) * 0.72)
    if y < -8:
        h = min(h, max(0.0, (y + 12.0) * 0.5 + 0.3))
    return max(0.0, h)


# ------------------------------------------------------------------------------------------------ terrain (exported)


def terrain(o):
    rr = random.Random(5)
    radii = [12.05, 13.4, 15.2, 17.6, 20.5, 24.0, 28.0]
    n = 32
    grid = []
    for r in radii:
        row = []
        for j in range(n):
            a = 2 * math.pi * j / n
            x, y = r * math.cos(a), r * math.sin(a)
            z = ground_h(x, y)
            if r < 12.1 and math.sin(a) < 0.15:
                z = min(z, PT - 0.2) - 0.25      # tucks under the retaining wall
            row.append(o.bm.verts.new((x, y, z - 0.05)))
        grid.append(row)
    for k in range(len(radii) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            a = 2 * math.pi * (j + 0.5) / n
            back = math.sin(a) > 0.2
            x, y = grid[k][j].co.x, grid[k][j].co.y
            nz = math.sin(x * 0.021 + 0.7) * math.cos(y * 0.017) + 0.5 * math.sin((x + y) * 0.043)
            m = 'earth' if (k == 0 and back) else ('grass' if nz > -0.2 else 'grass_b')
            f = o.bm.faces.new((grid[k][j], grid[k][j2], grid[k + 1][j2], grid[k + 1][j]))
            f.material_index = o.mi(m)
    # boulders: the back edge of the terrace (a natural retaining wall against the hill) and two at the wall ends
    spots = [(20, 12.9, 1.6), (38, 13.3, 2.0), (63, 13.0, 1.5), (80, 13.6, 2.2), (100, 13.4, 1.8), (118, 13.1, 2.1),
             (142, 13.2, 1.6), (160, 12.9, 1.9), (95, 17.5, 2.6), (55, 18.5, 2.0),
             (135, 18.0, 2.3)]
    for i, (deg, r, s) in enumerate(spots):
        a = math.radians(deg)
        x, y = r * math.cos(a), r * math.sin(a)
        z = ground_h(x, y)
        M = (Matrix.Translation((x, y, z + s * 0.25)) @ Matrix.Rotation(a + 0.7 * i, 4, 'Z')
             @ Matrix.Diagonal((s * 1.25, s, s * 0.85, 1)))
        o.ico(M, 'rock' if i % 2 else 'rock_dark', sub=1, jit=0.22, seed=30 + i)
        if i % 3 != 2:
            o.ico(Matrix.Translation((x, y, z + s * 0.92)) @ Matrix.Diagonal((s * 0.7, s * 0.55, 0.3, 1)), 'moss',
                  sub=0, jit=0.15, seed=50 + i)


# ------------------------------------------------------------------------------------------------ platform


def wall_tones(rr, z):
    if z < 0.9:
        return pick(rr, [('stone_dark', 0.65), ('moss', 0.35)])
    return pick(rr, STONES3)


def retaining_wall(o):
    def wall_r(z):
        return WALL_R + (PT - z) * 0.05      # slight batter

    a0, a1 = math.pi - 0.16, 2 * math.pi + 0.16
    ring_masonry(o, wall_r, -0.6, PT - 0.25, 1.05, 2.6, wall_tones, a0=a0, a1=a1, core_sides=40,
                 skip=lambda a, z: math.sin(a) < 0 and abs(WALL_R * math.cos(a)) < STAIR_W + 0.1, seed=7)
    # string course under the parapet
    for lo, hi in ((a0, 3 * math.pi / 2 - math.asin((STAIR_W + 0.1) / WALL_R)),
                   (3 * math.pi / 2 + math.asin((STAIR_W + 0.1) / WALL_R), a1)):
        o.loft([(WALL_R + 0.35, PT - 0.3), (WALL_R + 0.35, PT), (RP + 0.2, PT)], 18,
               lambda k, j: 'stone_dark', a0=lo, a1=hi)


def paving(o):
    rr = random.Random(9)
    # mortar bed under the outer slabs
    o.loft([(RP + 0.25, PT), (7.3, PT)], 40, 'mortar')
    # outer slab bands (raised, chamfered), a few scorched
    bands = [(7.3, 9.0), (9.0, RP + 0.2)]
    for b, (r0, r1) in enumerate(bands):
        rm = (r0 + r1) / 2
        nb = round(2 * math.pi * rm / 1.9)
        off = rr.uniform(0, 1)

        def P(s, v, h, rm=rm):
            u = s / rm
            return (v * math.cos(u), v * math.sin(u), PT + h)

        for i in range(nb):
            ua = (i + off) / nb * 2 * math.pi * rm
            ub = (i + 1 + off) / nb * 2 * math.pi * rm
            m = pick(rr, [('pave_a', 0.36), ('pave_b', 0.3), ('pave_c', 0.26), ('stone_soot', 0.08)])
            block(o, P, ua, ub, r0, r1, SLAB + rr.uniform(-0.03, 0.03), m, gap=0.07, bev=0.1)
    # inner polished circle (smooth, special), flush with the slab tops
    z = PT + SLAB
    rings = [(7.3, 'brass'), (7.05, 'polished'), (6.85, 'rune'), (6.6, 'polished_b'), (4.65, 'rune'),
             (4.45, 'polished'), (3.3, 'rune'), (3.1, 'polished_b'), (0.9, 'polished'), (0.0, None)]
    o.loft([(7.35, PT), (7.35, z)], 40, 'stone_dark')
    for k in range(len(rings) - 1):
        r0, m = rings[k]
        r1 = rings[k + 1][0]
        sides = 40 if r0 > 4 else 24
        if m in ('polished', 'polished_b') and r0 - r1 > 1:
            o.loft([(r0, z), (r1, z)], sides, lambda kk, j, m=m: m if j % 2 else ('polished_b' if m == 'polished'
                                                                              else 'polished'))
        else:
            o.loft([(r0, z), (max(r1, 0.001), z)], sides, m)
    # twelve runes in the band between the neon rings, each turned to read from the centre
    for i in range(12):
        a = 2 * math.pi * (i + 0.5) / 12 - math.pi / 2
        x, y = 5.62 * math.cos(a), 5.62 * math.sin(a)
        glyph(o, floor_frame(x, y, z, a - math.pi / 2), i, 1.2, 'rune_glyph', w=0.15, depth=0.03, flat=True)
    # second rune ring: eight smaller runes between the inner neon rings
    for i in range(8):
        a = 2 * math.pi * (i + 0.25) / 8 - math.pi / 2
        x, y = 3.88 * math.cos(a), 3.88 * math.sin(a)
        glyph(o, floor_frame(x, y, z, a - math.pi / 2), i + 4, 0.72, 'rune_glyph', w=0.12, depth=0.03, flat=True)
    # six target marks round the centre where students aim: wedges pointing in, alternating with small circles
    for i in range(6):
        a = 2 * math.pi * i / 6 + math.pi / 6
        x, y = 2.05 * math.cos(a), 2.05 * math.sin(a)
        if i % 2 == 0:
            o.prism([(0.0, 0.75), (-0.42, -0.45), (0.42, -0.45)], 0.05, floor_frame(x, y, z + 0.025, a + math.pi / 2),
                    'rune')
        else:
            o.loft([(0.5, z), (0.5, z + 0.05), (0.31, z + 0.05)], 12, 'rune', center=(x, y))
    o.cyl(Matrix.Translation((0, 0, z + 0.04)), 0.42, 0.36, 0.08, 8, 'rune_glyph')
    # scorch marks: around the golems, the pillars and on the circle where spells land
    for deg, r, s in [(52, 6.9, 1.7), (90, 7.2, 1.9), (128, 6.8, 1.5), (-58, 7.6, 1.3), (-12, 7.7, 1.4),
                      (-168, 7.7, 1.2), (70, 9.6, 1.0), (110, 10.0, 1.1), (35, 4.0, 1.0), (150, 2.6, 0.9),
                      (-30, 10.0, 0.8)]:
        a = math.radians(deg)
        splat(o, r * math.cos(a), r * math.sin(a), PT + SLAB + 0.035, s, 'soot', rr, n=6)
    # loose cracked slabs knocked out of the paving by a spell
    for deg, r in ((100, 10.3), (-20, 9.4)):
        a = math.radians(deg)
        for k in range(3):
            c = (r * math.cos(a) + rr.uniform(-0.8, 0.8), r * math.sin(a) + rr.uniform(-0.8, 0.8), PT + 0.25)
            rot = Matrix.Rotation(rr.uniform(0, 6), 3, 'Z') @ Matrix.Rotation(rr.uniform(0.2, 0.5), 3, 'X')
            o.box(c, (rr.uniform(0.7, 1.1), rr.uniform(0.6, 0.9), 0.22), rr.choice(['stone_soot', 'pave_b']), rot)


def parapet(o):
    """Low wall (murek) round the platform: blocks of mixed stone under a dark coping, gap for the stairs."""
    rr = random.Random(13)
    n = 38
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        if stairs_gap(a):
            continue
        h = 0.95 + rr.uniform(-0.07, 0.05)
        L = 2 * math.pi * 11.4 / n - 0.1
        o.box((11.4 * math.cos(a), 11.4 * math.sin(a), PT + h / 2), (0.78, L, h), pick(rr, STONES3),
              Matrix.Rotation(a + rr.uniform(-0.03, 0.03), 3, 'Z'))
    gap = math.asin((STAIR_W + 0.25) / RP)
    lo, hi = 3 * math.pi / 2 + gap, 3 * math.pi / 2 - gap + 2 * math.pi
    o.loft([(11.92, PT + 0.9), (11.92, PT + 1.12), (10.88, PT + 1.12), (10.88, PT + 0.9)], 40,
           lambda k, j: 'stone_dark' if k != 1 else ('stone_b' if j % 3 else 'stone_c'), a0=lo, a1=hi, ends=True)
    # end posts at the stairs, carrying the lamps' neighbours
    for sx in (-1, 1):
        a = 3 * math.pi / 2 + sx * (gap + 0.05)
        x, y = 11.4 * math.cos(a), 11.4 * math.sin(a)
        cbox(o, frame((x, y, PT + 0.75), a), (1.2, 1.2, 1.5), 'stone_dark', bev=0.12)
        cbox(o, frame((x, y, PT + 1.62), a), (1.4, 1.4, 0.26), 'stone_b', bev=0.06)


def stairs(o):
    rise = PT / STAIR_N
    y_top = -math.sqrt(WALL_R ** 2 - STAIR_W ** 2) + 0.35
    for i in range(1, STAIR_N + 1):
        ztop = PT - i * rise
        ya, yb = y_top - (i - 1) * STAIR_RUN, y_top - i * STAIR_RUN
        h = ztop + 0.3
        o.box((0, (ya + yb) / 2 - 0.1, -0.3 + h / 2), (2 * STAIR_W, STAIR_RUN + 0.2, h),
              'stone_b' if i % 2 else 'stone_a')
        o.box((0, yb + 0.07, ztop - 0.06), (2 * STAIR_W - 0.08, 0.16, 0.14), 'stone_dark')
    # landing between the wall face and the paving
    o.box((0, y_top + 0.75, PT / 2), (2 * STAIR_W, 1.9, PT - 0.005), 'pave_b')
    yb = y_top - STAIR_N * STAIR_RUN
    for sx in (-1, 1):
        x = sx * (STAIR_W + 0.55)
        M = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
        outline = [(yb - 0.3, -0.3), (y_top + 1.4, -0.3), (y_top + 1.4, PT + 0.9), (y_top - 0.4, PT + 0.9),
                   (yb + 0.7, 1.0), (yb - 0.3, 1.0)]
        o.prism(outline, 1.1, M, 'stone_c', 'stone_a')
        cop = [(yb - 0.45, 1.0), (yb + 0.7, 1.0), (y_top - 0.4, PT + 0.9), (y_top + 1.45, PT + 0.9)]
        o.prism(cop + [(c[0], c[1] + 0.28) for c in reversed(cop)], 1.35, M, 'stone_dark')
        o.box((x, yb - 0.15, 1.35), (1.3, 1.3, 0.45), 'stone_dark')
        lamp_head(o, Vector((x, yb - 0.15, 1.58)), small=True)
        o.ico(Matrix.Translation((x + sx * 0.8, yb + 1.6, 0.0)) @ Matrix.Diagonal((0.8, 1.4, 0.45, 1)), 'moss',
              sub=0, jit=0.2, seed=60 + sx)


def runestones(o):
    rr = random.Random(21)
    for i, deg in enumerate(RUNESTONES):
        a = math.radians(deg)
        x, y = 11.4 * math.cos(a), 11.4 * math.sin(a)
        h = 2.6 + rr.uniform(-0.3, 0.6)
        yaw = face_center(a) + rr.uniform(-0.12, 0.12)
        M = frame((x, y, PT + 1.12), yaw) @ Matrix.Rotation(rr.uniform(-0.06, 0.06), 4, 'Y')
        cbox(o, M @ Matrix.Translation((0, 0, h / 2)), (1.15, 0.7, h), pick(rr, STONES3), bev=0.2, taper=0.72)
        o.box(M @ Vector((0, 0, 0.12)), (1.5, 1.0, 0.3), 'stone_dark', M.to_3x3())
        glyph(o, M @ Matrix.Translation((0, -0.36, h * 0.52)), i + 3, 0.95, 'rune_glyph', w=0.13, depth=0.06)
        if i % 2 == 0:
            o.ico(M @ Matrix.Translation((0.1, 0.05, h - 0.05)) @ Matrix.Diagonal((0.5, 0.35, 0.18, 1)), 'moss',
                  sub=0, jit=0.2, seed=70 + i)


def golem(o, deg, r, variant):
    """Training golem of hewn stone: every block is a chamfered, slightly irregular stone in one of 2-3 tones of the
    same rock, scorched #2A2A2E where spells hit, the chest rune plate cracked round the rune, loose stones at the
    feet. Variant 2 has frost over its left half, variant 3 lost its left forearm (it lies by the plinth)."""
    rr = random.Random(100 + variant)
    a = math.radians(deg)
    M0 = frame((r * math.cos(a), r * math.sin(a), PT + SLAB), face_center(a) + rr.uniform(-0.15, 0.15))

    def L(x, y, z, yaw=0.0, roll=0.0, pitch=0.0):
        return (M0 @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(roll, 4, 'Y')
                @ Matrix.Rotation(pitch, 4, 'X'))

    main, light, dark = [('stone_c', 'stone_a', 'stone_dark'), ('stone_a', 'stone_b', 'stone_c'),
                         ('stone_dark', 'stone_c', 'stone_a')][variant - 1]
    sd = variant * 50

    def rock(M, size, m, bev=0.16, taper=1.0, jit=0.07):
        nonlocal sd
        sd += 1
        cbox(o, M, size, m, bev=bev, taper=taper, jit=jit, seed=sd)

    # plinth: octagonal step of dark stone
    o.cyl(L(0, 0, 0.3), 1.8, 1.62, 0.6, 8, 'stone_dark')
    # feet and legs (slightly apart, knees bent a touch)
    for sx in (-1, 1):
        rock(L(sx * 0.7, -0.15, 0.95, yaw=sx * 0.12), (1.0, 1.35, 0.7), dark, jit=0.06)
        rock(L(sx * 0.66, 0.0, 1.95, roll=sx * 0.06), (0.86, 0.86, 1.4), main if variant != 3 else light, taper=1.15)
    # pelvis block and the big torso stone, rune plate in a lighter tone set into the chest
    rock(L(0, 0.02, 2.95), (2.0, 1.15, 0.75), dark, jit=0.05)
    rock(L(0, 0.05, 4.35), (2.75, 1.6, 2.25), main, bev=0.24, taper=1.16, jit=0.06)
    rock(L(0, -0.82, 4.4), (1.55, 0.36, 1.45), light, bev=0.1, jit=0.04)
    g = [3, 7, 0][variant - 1]
    glyph(o, L(0, -1.01, 4.4), g, 0.85, 'rune_glyph', w=0.14, depth=0.06)
    # cracks running out from the rune to the plate's edges and on into the torso (thin dark slivers)
    Mf = L(0, -1.02, 4.4) @ Matrix.Rotation(math.pi / 2, 4, 'X')        # local x/y = plate face, z = out
    for t0, ln in ((0.6, 0.62), (2.3, 0.7), (3.9, 0.55), (5.3, 0.66)):
        t0 += rr.uniform(-0.25, 0.25)
        p0 = Vector((0.36 * math.cos(t0), 0.36 * math.sin(t0)))
        k1 = t0 + rr.uniform(-0.45, 0.45)
        p1 = p0 + Vector((ln * 0.55 * math.cos(k1), ln * 0.55 * math.sin(k1)))
        k2 = k1 + rr.uniform(-0.6, 0.6)
        p2 = p1 + Vector((ln * 0.5 * math.cos(k2), ln * 0.5 * math.sin(k2)))
        for (pa, pb, wa, wb) in ((p0, p1, 0.07, 0.045), (p1, p2, 0.045, 0.0)):
            d = (pb - pa).normalized()
            nrm = Vector((-d.y, d.x))
            pts = [pa - nrm * wa, pb - nrm * wb, pb + nrm * max(wb, 0.012), pa + nrm * wa]
            o.face([Mf @ Vector((q.x, q.y, 0.0)) for q in pts], 'soot')
    # scorch on the torso and the hit side (splashes on the front face)
    for (sx, z, rad) in ((-1.0, 3.75, 0.48), (1.05, 5.0, 0.42), (-0.9, 5.15, 0.32)):
        Ms = L(sx, -0.86 - 0.08 * (z - 3.4), z) @ Matrix.Rotation(math.pi / 2, 4, 'X')
        pts = []
        for i in range(10):
            t = 2 * math.pi * i / 10
            rad_ = rad * (1.0 if i % 2 == 0 else 0.72) * rr.uniform(0.85, 1.15)
            pts.append(Ms @ Vector((rad_ * math.cos(t), rad_ * math.sin(t), 0.0)))
        o.face(pts, 'soot')
    # shoulders, upper arms, fists (fists scorched)
    for sx in (-1, 1):
        rock(L(sx * 1.78, 0.05, 5.1, roll=sx * 0.25), (1.2, 1.15, 0.9), light, bev=0.2, taper=0.8)
        rock(L(sx * 1.95, 0.0, 4.05, roll=sx * 0.08), (0.82, 0.82, 1.4), main, taper=0.9)
        if variant == 3 and sx == 1:      # forearm knocked off: it lies on the floor beside the plinth
            rock(L(1.6, -1.55, 0.95, yaw=0.5, roll=1.4), (1.0, 1.0, 1.25), 'stone_soot', jit=0.08)
            o.box(L(1.95, 0.0, 3.35).to_translation(), (0.6, 0.6, 0.1), 'soot', L(0, 0, 0).to_3x3())
            continue
        rock(L(sx * 2.05, -0.2, 2.85, roll=sx * 0.12, pitch=0.15), (1.05, 1.05, 1.3), 'stone_soot', taper=1.12)
    # brass collar and the crystal head
    o.cyl(L(0, 0.05, 5.62), 0.72, 0.6, 0.3, 6, 'brass')
    hm = 'crystal' if variant != 3 else 'crystal_dark'
    o.crystal(L(0, 0.05, 5.62).to_translation(), (0, 0, 1), 2.0, 0.55, hm, twist=rr.random())
    for sx in (-1, 1):
        o.crystal(L(sx * 0.35, 0.1, 5.67).to_translation(), (sx * 0.55, 0.1, 1), 0.95, 0.28, 'crystal_dark',
                  twist=rr.random())
    # loose stones chipped off, lying round the feet on the plinth and the paving
    for k, (x, y, z, s) in enumerate(((-1.3, -1.25, 0.66, 0.32), (-2.0, -1.0, -0.0, 0.38), (2.1, -0.6, 0.0, 0.3))):
        o.ico(L(x, y, z + s * 0.45) @ Matrix.Diagonal((s * 1.3, s, s * 0.75, 1)), [dark, light, main, dark][k],
              sub=0, jit=0.2, seed=sd + 10 * k)
    if variant == 2:
        frozen(o, L, rr)


def frozen(o, L, rr):
    """Frost over the left half (local +x): a translucent ice shell over the left leg, arm, shoulder and half of the
    torso, short icicles hanging from the arm, a few low shards at the foot and a frost patch on the plinth. Nothing
    rises above the shoulder or reaches towards the neighbouring golems."""
    for M, size, taper in ((L(0.68, 0.0, 1.95, roll=0.06), (1.0, 1.0, 1.5), 1.12),
                           (L(0.72, 0.05, 4.1), (1.55, 1.82, 2.45), 1.12),
                           (L(1.8, 0.05, 5.12, roll=0.25), (1.36, 1.3, 1.04), 0.82),
                           (L(1.96, 0.0, 4.05, roll=0.08), (0.98, 0.98, 1.55), 0.9),
                           (L(2.06, -0.2, 2.85, roll=0.12, pitch=0.15), (1.2, 1.2, 1.45), 1.1)):
        cbox(o, M, size, 'ice_shell', bev=0.2, taper=taper, jit=0.05, seed=int(size[2] * 100))
    for x, y, z, h in ((1.75, -0.35, 2.2, 0.8), (2.3, 0.2, 2.25, 0.6), (2.25, -0.55, 3.35, 0.55)):                    # icicles hanging from fist and arm
        o.crystal(L(x, y, z).to_translation(), L(0, 0, 0).to_3x3() @ Vector((0, 0, -1)), h, 0.11, 'ice', sides=5)
    for x, y, h, tx in ((2.2, -0.4, 1.1, 0.5), (1.4, -1.3, 0.8, 0.3), (2.0, 0.7, 0.9, 0.6)):   # low shards
        o.crystal(L(x, y, 0.55).to_translation(), L(0, 0, 0).to_3x3() @ Vector((tx, -0.2, 1.0)), h, 0.2, 'ice',
                  sides=5, twist=rr.random())
    for x, y, z, tx in ((2.1, 0.0, 5.45, 0.6), (1.5, -0.3, 5.55, 0.25)):       # two short shards on the shoulder
        o.crystal(L(x, y, z).to_translation(), L(0, 0, 0).to_3x3() @ Vector((tx, 0.0, 1.0)), 0.8, 0.17, 'ice',
                  sides=5, twist=rr.random())
    c = L(1.1, -0.3, 0).to_translation()
    splat(o, c.x, c.y, PT + SLAB + 0.045, 2.3, 'frost', rr, n=8, inner=0.65)


def pillar(o, deg, r, idx):
    rr = random.Random(300 + idx)
    a = math.radians(deg)
    M = frame((r * math.cos(a), r * math.sin(a), PT + SLAB), face_center(a))
    cbox(o, M @ Matrix.Translation((0, 0, 0.3)), (1.5, 1.5, 0.6), 'stone_dark', bev=0.12)
    o.cyl(M @ Matrix.Translation((0, 0, 2.0)), 0.5, 0.42, 2.8, 8, pick(rr, STONES3))
    o.cyl(M @ Matrix.Translation((0, 0, 1.0)), 0.48, 0.48, 0.5, 8, 'stone_soot')   # soot round the foot
    cbox(o, M @ Matrix.Translation((0, 0, 3.55)), (1.1, 1.1, 0.35), 'stone_b', bev=0.08)
    o.cyl(M @ Matrix.Translation((0, 0, 3.88)), 0.3, 0.65, 0.32, 8, 'brass')
    for k in range(3):
        t = 2 * math.pi * k / 3 + 0.3
        o.box(M @ Vector((0.48 * math.cos(t), 0.48 * math.sin(t), 4.18)), (0.1, 0.1, 0.45), 'brass_dark')


def orb(o, c, ring=False, seed=0):
    """Floating target orb: violet core in a pale glass shell (+ a brass ring when free in the air)."""
    o.ico(Matrix.Translation(c) @ Matrix.Diagonal((0.34, 0.34, 0.34, 1)), 'orb_core', sub=1, jit=0.0, seed=seed)
    o.ico(Matrix.Translation(c) @ Matrix.Diagonal((0.68, 0.68, 0.68, 1)), 'orb_glass', sub=2, jit=0.0, seed=seed)
    if ring:
        rot = Matrix.Rotation(0.5, 4, 'X') @ Matrix.Rotation(0.3, 4, 'Y')
        g = []
        n = 10
        for i in range(n):
            t = 2 * math.pi * i / n
            ring_pts = []
            for (dr, dz) in ((0.08, 0.06), (-0.08, 0.06), (-0.08, -0.06), (0.08, -0.06)):
                rr_ = 1.12 + dr
                ring_pts.append(o.bm.verts.new(Matrix.Translation(c) @ rot @ Vector((rr_ * math.cos(t),
                                                                                      rr_ * math.sin(t), dz))))
            g.append(ring_pts)
        mi = o.mi('brass')
        for i in range(n):
            A, B = g[i], g[(i + 1) % n]
            for k in range(4):
                k2 = (k + 1) % 4
                o.bm.faces.new((A[k], B[k], B[k2], A[k2])).material_index = mi


def lectern(o):
    deg, r = LECTERN
    a = math.radians(deg)
    M = frame((r * math.cos(a), r * math.sin(a), PT + SLAB), face_center(a) + math.pi + 0.35)
    # base cross, column, slanted desk (facing the reader who stands nearer the centre)
    cbox(o, M @ Matrix.Translation((0, 0, 0.15)), (1.7, 0.5, 0.3), 'wood', bev=0.06)
    cbox(o, M @ Matrix.Translation((0, 0, 0.15)), (0.5, 1.5, 0.3), 'wood', bev=0.06)
    cbox(o, M @ Matrix.Translation((0, 0, 1.55)), (0.45, 0.45, 2.6), 'wood', bev=0.06, taper=0.85)
    D = M @ Matrix.Translation((0, 0.05, 3.0)) @ Matrix.Rotation(0.42, 4, 'X')
    cbox(o, D, (1.9, 1.35, 0.14), 'wood', bev=0.04)
    o.box(D @ Vector((0, -0.7, 0.08)), (1.9, 0.08, 0.18), 'brass_dark', D.to_3x3())
    # open spellbook: leather cover, two page blocks in a shallow V, ink lines, a ribbon
    o.box(D @ Vector((0, 0, 0.1)), (1.7, 1.15, 0.05), 'leather', D.to_3x3())
    for sx in (-1, 1):
        P = D @ Matrix.Translation((sx * 0.42, 0, 0.17)) @ Matrix.Rotation(-sx * 0.1, 4, 'Y')
        o.box(P.to_translation(), (0.78, 1.05, 0.12), 'parchment', P.to_3x3())
        for k in range(2):
            o.box(P @ Vector((0, 0.3 - k * 0.3, 0.065)), (0.55 - 0.08 * (k % 2), 0.05, 0.01), 'ink', P.to_3x3())
    o.box(D @ Vector((0.05, -0.62, 0.05)), (0.08, 0.25, 0.02), 'cloth', D.to_3x3())
    # a rune lifted from the page, floating above the book
    glyph(o, M @ Matrix.Translation((0, 0.15, 4.05)) @ Matrix.Rotation(math.pi, 4, 'Z'), 5, 0.55, 'rune_glyph',
          w=0.07, depth=0.04)
    # candle on the desk edge, warm small flame
    C = D @ Vector((0.82, 0.48, 0.1))
    o.cyl(Matrix.Translation(C + Vector((0, 0, 0.05))), 0.16, 0.18, 0.08, 6, 'brass')
    o.cyl(Matrix.Translation(C + Vector((0, 0, 0.3))), 0.08, 0.08, 0.45, 6, 'candle')
    o.cyl(Matrix.Translation(C + Vector((0, 0, 0.63))), 0.06, 0.0, 0.22, 5, 'flame')
    # a stack of books and a small chest at its foot
    for k in range(3):
        o.box(M @ Vector((1.1, 0.3, 0.12 + 0.2 * k)), (0.7 - 0.06 * k, 0.5, 0.18),
              ['leather', 'cloth', 'leather'][k], Matrix.Rotation(0.3 * k, 3, 'Z') @ M.to_3x3())


def fire_basket(o, deg):
    """Iron fire basket on a stone block sitting on the parapet coping: tripod, open bowl with a rim, embers and
    three tongues of flame (orange outside, warm amber inside, pale-gold core; never white)."""
    a = math.radians(deg)
    x, y, z = 11.4 * math.cos(a), 11.4 * math.sin(a), PT + 1.12
    cbox(o, frame((x, y, z + 0.3), a), (1.25, 1.25, 0.6), 'stone_dark', bev=0.1, jit=0.04, seed=deg)
    z += 0.6
    for k in range(3):
        t = a + 2 * math.pi * k / 3
        o.box((x + 0.32 * math.cos(t), y + 0.32 * math.sin(t), z + 0.45), (0.1, 0.1, 0.95), 'iron',
              Matrix.Rotation(t, 3, 'Z') @ Matrix.Rotation(-0.25, 3, 'Y'))
    o.cyl(Matrix.Translation((x, y, z + 1.15)), 0.42, 0.78, 0.6, 8, 'iron')
    o.cyl(Matrix.Translation((x, y, z + 1.47)), 0.84, 0.84, 0.08, 8, 'brass_dark', cap=False)
    o.ico(Matrix.Translation((x, y, z + 1.42)) @ Matrix.Diagonal((0.68, 0.68, 0.16, 1)), 'fire_out', sub=0, jit=0.1,
          seed=deg + 1)
    for k, (dx, dy, h, r, m) in enumerate(((0.0, 0.0, 1.5, 0.44, 'fire_out'), (0.3, 0.15, 1.0, 0.3, 'fire_out'),
                                          (-0.25, 0.2, 1.1, 0.3, 'fire_out'), (0.02, -0.05, 1.15, 0.3, 'fire_mid'),
                                          (0.0, 0.0, 0.6, 0.18, 'fire_core'))):
        o.cyl(Matrix.Translation((x + dx, y + dy, z + 1.45 + h / 2)) @ Matrix.Rotation(0.4 * k, 4, 'Z'), r, 0.0, h,
              5, m)


def platform_props(o):
    for deg in BASKETS:
        fire_basket(o, deg)
    for i, (deg, r) in enumerate(PILLARS):
        pillar(o, deg, r, i)
    lectern(o)
    runestones(o)


def build():
    clear()
    materials()
    roots = []
    t = Mesh('teren')
    terrain(t)
    roots.append(t.build())
    k = Mesh('krag')
    retaining_wall(k)
    paving(k)
    parapet(k)
    stairs(k)
    platform_props(k)
    roots.append(k.build())
    for i, (deg, r, v) in enumerate(GOLEMS):
        g = Mesh(f'golem_{i + 1}')
        golem(g, deg, r, v)
        roots.append(g.build())
    n = 0
    for deg, r in PILLARS:
        a = math.radians(deg)
        c = Vector((r * math.cos(a), r * math.sin(a), PT + SLAB + 5.15))
        n += 1
        m = Mesh(f'anim_orb_{n}', origin=c)
        orb(m, c, seed=n)
        roots.append(m.build())
    for deg, r, z in AIR_ORBS:
        a = math.radians(deg)
        c = Vector((r * math.cos(a), r * math.sin(a), PT + z))
        n += 1
        m = Mesh(f'anim_orb_{n}', origin=c)
        orb(m, c, ring=True, seed=n)
        roots.append(m.build())
    return roots


# ------------------------------------------------------------------------------------------------ render (style C dusk)


def env():
    """Render-only surroundings: the slope continued outwards, tall grass tufts, a street, pines, peaks."""
    mat('r_grass', '#557A45', 'Grass', 0.95)
    mat('r_grass2', '#3F6136', 'Grass', 0.95)
    mat('r_tuft', '#4E7340', 'Grass', 0.9)
    mat('r_tuft2', '#5E8650', 'Grass', 0.9)
    mat('r_street', '#7E7B76', 'Cobblestone', 0.9)
    mat('r_pine1', '#24442F', 'SmoothPlastic', 0.9)
    mat('r_pine2', '#203C2A', 'SmoothPlastic', 0.9)
    mat('r_pine3', '#2B4C35', 'SmoothPlastic', 0.9)
    mat('r_trunk', '#3B2A1F', 'Wood', 0.9)
    mat('r_peak', '#3E4862', 'Rock', 0.95)
    mat('r_peak2', '#45506C', 'Rock', 0.95)
    mat('r_snow', '#7E8AA6', 'Snow', 0.8)
    mat('r_wall', '#7B7975', 'Slate', 0.9)
    mat('r_wall_dark', '#5E5C59', 'Slate', 0.9)
    rr = random.Random(5)

    def H(x, y):
        h = ground_h(x, y)
        r = math.hypot(x, y)
        if r > 40:
            h += min(1.0, (r - 40) / 80) * (8 + 6 * math.sin(x * 0.03 + 1.3) * math.cos(y * 0.025)) * \
                 (1.0 if y > -30 else 0.3)
        return h

    g = Mesh('render_ground')
    radii = [27.4, 32, 38, 46, 56, 70, 90, 120, 170, 250, 380, 600, 900]
    n = 64
    grid = [[g.bm.verts.new((r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n),
                             H(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n)) - (0.3 if r < 28 else 0.06)))
             for j in range(n)] for r in radii]
    for k in range(len(radii) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            f = g.bm.faces.new((grid[k][j], grid[k][j2], grid[k + 1][j2], grid[k + 1][j]))
            x, y = grid[k][j].co.x, grid[k][j].co.y
            nz = math.sin(x * 0.021 + 0.7) * math.cos(y * 0.017) + 0.5 * math.sin((x + y) * 0.043)
            f.material_index = g.mi('r_grass' if nz > -0.2 else 'r_grass2')
    # street running past the foot of the stairs (east-west) and up to them
    g.face([(-200, -24, 0.03), (200, -24, 0.03), (200, -15.5, 0.03), (-200, -15.5, 0.03)], 'r_street')
    g.face([(-3.4, -15.5, 0.03), (3.4, -15.5, 0.03), (3.4, -12.6, 0.03), (-3.4, -12.6, 0.03)], 'r_street')
    # the town wall on the hill behind (west wall), a simple stepped silhouette with merlons
    for i in range(-6, 7):
        x = i * 9.0
        y = 46 + 0.03 * x * x / 9
        z = H(x, y)
        g.box((x, y, z + 3), (9.2, 3.0, 7.0), 'r_wall')
        for k in (-1, 1):
            g.box((x + k * 2.2, y, z + 7.1), (2.2, 3.2, 1.6), 'r_wall_dark')
    # tall grass tufts on the slope (Terrain.Decoration in the game)
    for i in range(900):
        a = rr.uniform(0, 2 * math.pi)
        r = rr.uniform(12.6, 60)
        x, y = r * math.cos(a), r * math.sin(a)
        if -26 < y < -14 or (abs(x) < 4.5 and y < -11):
            continue
        z = H(x, y)
        m = 'r_tuft' if i % 2 else 'r_tuft2'
        for b in range(3):
            t = rr.uniform(0, 6.3)
            hgt = rr.uniform(0.7, 1.4)
            p0 = Vector((x + 0.25 * math.cos(t), y + 0.25 * math.sin(t), z - 0.05))
            p1 = Vector((x + 0.25 * math.cos(t + 2.1), y + 0.25 * math.sin(t + 2.1), z - 0.05))
            tip = Vector((x + 0.5 * math.cos(t + 1), y + 0.5 * math.sin(t + 1), z + hgt))
            g.face([p0, p1, tip], m)
    # pines in clumps on the hill and the sides
    for c in range(16):
        a = rr.uniform(-0.3, math.pi + 0.3)
        d = rr.uniform(34, 130)
        cx, cy = d * math.cos(a), d * math.sin(a)
        for t in range(rr.randint(3, 7)):
            x, y = cx + rr.uniform(-10, 10), cy + rr.uniform(-10, 10)
            if y < -12 or (40 < y < 52 and abs(x) < 60):
                continue
            z = H(x, y)
            h = rr.uniform(13, 22)
            m = rr.choice(['r_pine1', 'r_pine2', 'r_pine3'])
            g.cyl(Matrix.Translation((x, y, z + 1.2)), 0.5, 0.4, 2.4, 5, 'r_trunk')
            for r0, zz, hh in ((0.36, 0.18, 0.45), (0.28, 0.42, 0.4), (0.18, 0.66, 0.34)):
                g.cyl(Matrix.Translation((x, y, z + h * zz + h * hh / 2)), h * r0, 0.0, h * hh, 7, m)
    # distant peaks
    for k in range(22):
        a = 2 * math.pi * k / 22 + rr.uniform(-0.08, 0.08)
        d = rr.uniform(950, 1350)
        cx, cy = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(380, 620)
        r = h * rr.uniform(0.55, 0.8)
        nn = 7
        base = [g.bm.verts.new((cx + r * math.cos(2 * math.pi * i / nn + rr.uniform(-0.2, 0.2)),
                                cy + r * math.sin(2 * math.pi * i / nn + rr.uniform(-0.2, 0.2)), -5))
                for i in range(nn)]
        sl = rr.uniform(0.55, 0.65)
        mid = [g.bm.verts.new((cx + (1 - sl) * r * rr.uniform(0.8, 1.15) * math.cos(2 * math.pi * i / nn + 0.2),
                               cy + (1 - sl) * r * rr.uniform(0.8, 1.15) * math.sin(2 * math.pi * i / nn + 0.2),
                               h * sl * rr.uniform(0.9, 1.1))) for i in range(nn)]
        tip = g.bm.verts.new((cx + rr.uniform(-20, 20), cy + rr.uniform(-20, 20), h))
        mr = g.mi('r_peak' if k % 2 else 'r_peak2')
        ms = g.mi('r_snow')
        for i in range(nn):
            i2 = (i + 1) % nn
            g.bm.faces.new((base[i], base[i2], mid[i2], mid[i])).material_index = mr
            g.bm.faces.new((mid[i], mid[i2], tip)).material_index = ms
    return g.build(export=False)


def light_points():
    """The four PointLights of the place (same positions as in WPISY.md): two fire baskets, the stair-foot lanterns,
    the violet glow of the circle."""
    fire = (1.0, 160 / 255, 90 / 255)
    warm = (1.0, 186 / 255, 110 / 255)
    pts = []
    for deg in BASKETS:
        a = math.radians(deg)
        pts.append(((11.4 * math.cos(a), 11.4 * math.sin(a), PT + 1.12 + 0.6 + 2.4), fire, 900, 0.5))
    yb = -math.sqrt(WALL_R ** 2 - STAIR_W ** 2) + 0.35 - STAIR_N * STAIR_RUN
    pts.append(((0, yb - 0.4, 2.6), warm, 350, 0.4))
    pts.append(((0, 0, PT + 1.6), (0.48, 0.42, 1.0), 60, 1.5))
    return pts


def lights():
    sc = bpy.context.scene
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 2.6
    sun.color = (1.0, 170 / 255, 120 / 255)
    sun.angle = math.radians(2.0)
    so = bpy.data.objects.new('sun', sun)
    so.rotation_euler = (math.pi / 2 - SUN_EL, 0, SUN_AZ + math.pi / 2)
    sc.collection.objects.link(so)
    for i, (p, col, e, rad) in enumerate(light_points()):
        Lt = bpy.data.lights.new(f'pt{i}', 'POINT')
        Lt.energy, Lt.color, Lt.shadow_soft_size = e, col, rad
        ob = bpy.data.objects.new(f'pt{i}', Lt)
        ob.location = p
        sc.collection.objects.link(ob)
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = float(arg('--exposure', '0.7'))


def render(shot):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = RES
    sc.render.filepath = os.path.join(OUT, f'{VERSION}_{shot}.png')
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '2'))
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    if shot == '1':      # player's eyes at the foot of the stairs, 3/4 view
        camera((-17, -31, 5.6), (0.5, 2.0, 6.2), 24)
    elif shot == '2':    # game camera ~35 deg down, further away
        camera(at(-62, 50, 39), (0, 1, 4.5), 36)
    else:                # close-up: the half-frozen golem seen from the circle
        camera((-4.2, -2.6, PT + 4.2), (0.4, 8.6, PT + 3.7), 26)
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
        env()
        lights()
        world_dusk()
        for s in SHOTS:
            render(s)
