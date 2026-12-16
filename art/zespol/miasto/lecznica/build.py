"""Infirmary "Pod Srebrna Lipa" (miasto.lecznica) for the city of Vaelthorn, version 2. Healer Mirela's place.

A timber-framed house (dark beams #3B2A1F on plaster #CFC7B6, stone plinth, jettied upper floor, steep slate roof)
at the head of Herbalists' Lane. An old lime tree with silver, faintly glowing leaves grows up through the porch roof
at the door, its crown spreading over the roof and the yard: the sign of the infirmaries (a silver leaf in an open
palm) hangs on a banner at the top of the street stairs. In the yard, one step lower, a canvas awning shelters three
field cots with blankets, a steaming herb cauldron on a tripod (no steam spheres, the game adds steam), crates with
bandages and vials and a shelf of jars; bunches of herbs hang under the porch and the awning. A well with a windlass
stands on the upper terrace. The plot sits on a slope: street ~6 studs below the yard, retaining walls step with the
ground, stairs from the street, a hill rising behind. No red cross anywhere.

v02 (critic notes): the crown is 30 flat leaf clumps in tiers stepping down from 8 limbs (two silver-greens
#B8C4BE / #8FA39A, limbs and twigs show in the gaps) with 25 small mint Neon leaves; herb bunches are 5-7 thin stalks
under a dark tie; cots have a rail frame on four legs, a sagging canvas sling, a blanket with a draped side and a
fold; plank floor in three shades under the awning; one of the four lights of both ground floor front windows is
mint (#BFF5DA, Neon) so the infirmary reads from the street.

v03 (critic notes): the crown is 9 big thick leaf masses (low-poly ellipsoids, thickness ~1/2 of the width, each with
a smaller lump of the other shade on top) overlapping into one canopy without sky between them; cots get a headboard
0.8 above the bed on taller head posts, a pillow puffed in the middle and a blanket hanging 0.3-0.5 over one rail with
a zigzag hem; the chest became a three-legged stool with a copper basin and a towel; the floor is ~1 stud boards in
three shades with dark gaps (dark underlay) and darker worn patches by the cots and on the cauldron side.

Accent light: mint-white #BFF5DA only in the lime crown (a few small Neon leaf clusters + one weak PointLight); the warm
#FFB35C windows and lanterns stay the brightest things in the frame.

Every output mesh is named `<name>__<RobloxMaterial>`. Entrance faces -Y (Blender) = the street. 1 Blender unit
= 1 stud, Z up (GLB exported Y up: Blender (x, y, z) -> GLB (x, z, -y)). Origin: plot centre; upper terrace z = 0,
yard z = -1.4, street ~ -6.5. No interior (the door is open onto a dark vestibule).

python3 art/zespol/miasto/lecznica/build.py            -> v03.glb + triangle count
python3 art/zespol/miasto/lecznica/build.py render N   -> also renders shot N (1..3) to v03_N.png
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = 'v03'
rnd = random.Random(23)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


# ---------------------------------------------------------------- scene / materials
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)

MATS, MESH, SMOOTH, parts = {}, {}, set(), {}
ROOF = [False]
ROOFMAP = {}


def mat(name, color, mesh, rough=0.85, metal=0.0, emit=None, strength=0.0, smooth=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = hexcol(emit)
        b.inputs['Emission Strength'].default_value = strength
    MATS[name] = m
    MESH[name] = mesh
    parts[name] = []
    if smooth:
        SMOOTH.add(name)
    return m


# palette: docs/wyglad/STYL.md (direction C)
mat('StoneL', '#A7A49D', 'kamien_jasny__Slate', 0.9)
mat('StoneM', '#8E8C88', 'kamien__Slate', 0.92)
mat('StoneD', '#5E5C59', 'kamien_ciemny__Slate', 0.95)
mat('Mortar', '#4A4845', 'fugi__Slate', 0.97)
mat('Plaster', '#CFC7B6', 'tynk__Plaster', 0.95)
mat('Grime', '#A69E8C', 'tynk_brudny__Plaster', 0.97)
mat('Soot', '#2A2624', 'sadza__Slate', 1.0)
mat('Roof', '#343B47', 'dach__Slate', 0.9)
mat('RoofB', '#2D333D', 'dach_gont__Slate', 0.92)
mat('RoofStrip', '#252A33', 'dach_listwy__Slate', 0.92)
mat('RoofEdge', '#1A1E25', 'dach_okap__Slate', 0.95)
mat('Wood', '#3B2A1F', 'belki__Wood', 0.85)
mat('WoodD', '#2A1E16', 'belki_ciemne__Wood', 0.9)
mat('Furn', '#4E3828', 'meble__Wood', 0.8)
mat('WoodL', '#6A5240', 'drewno_jasne__Wood', 0.85)
mat('Door', '#2E2017', 'drzwi__WoodPlanks', 0.85)
mat('Shutter', '#2F4652', 'okiennice__WoodPlanks', 0.85)
mat('Metal', '#1E1E22', 'metal__SmoothPlastic', 0.55, 0.3)
mat('Copper', '#6E4B36', 'miedz__SmoothPlastic', 0.45, 0.6)
mat('Silver', '#C3CBD0', 'srebro__SmoothPlastic', 0.35, 0.7)
mat('Cloth', '#1E2A44', 'tkanina__Fabric', 0.95)
mat('Canvas', '#BDB39C', 'plotno__Fabric', 0.97)
mat('CanvasD', '#8F8672', 'plotno_brudne__Fabric', 0.98)
mat('BlanketA', '#2F4652', 'koc__Fabric', 0.97)
mat('BlanketB', '#4B3A35', 'koc_brazowy__Fabric', 0.97)
mat('Linen', '#D8CFB8', 'len__Fabric', 0.95)
mat('Rope', '#7A6A52', 'lina__Fabric', 0.95)
mat('Tie', '#2B2118', 'wiazanie__Fabric', 0.95)
mat('PlankA', '#5C4433', 'deski__WoodPlanks', 0.9)
mat('PlankB', '#7E6450', 'deski_jasne__WoodPlanks', 0.88)
mat('PlankC', '#46352A', 'deski_ciemne__WoodPlanks', 0.92)
mat('Stain', '#382A20', 'deski_plamy__WoodPlanks', 0.97)
mat('Hand', '#D8CFB8', 'dlon__SmoothPlastic', 0.8)
mat('Vial', '#7FB8A4', 'fiolki__Glass', 0.15)
mat('Jar', '#5A3A28', 'sloje__Glass', 0.2)
mat('Leaf', '#2B4C35', 'liscie__SmoothPlastic', 0.8)
mat('HerbG', '#557A45', 'ziola__SmoothPlastic', 0.85)
mat('HerbD', '#8A7B4E', 'ziola_suche__SmoothPlastic', 0.9)
mat('HerbS', '#7F918B', 'szalwia__SmoothPlastic', 0.85)
mat('FlowerY', '#D9B44A', 'kwiaty_zolte__SmoothPlastic', 0.7)
mat('FlowerR', '#B5524A', 'kwiaty__SmoothPlastic', 0.7)
mat('Brew', '#2E4A30', 'wywar__SmoothPlastic', 0.3)
mat('Bark', '#4A433C', 'kora__Wood', 0.95)
mat('BarkD', '#332E2A', 'kora_ciemna__Wood', 0.97)
mat('LimeA', '#B8C4BE', 'lipa_jasna__SmoothPlastic', 0.8)
mat('LimeB', '#8FA39A', 'lipa__SmoothPlastic', 0.85)
mat('LimeC', '#8C9E97', 'lipa_cien__SmoothPlastic', 0.85)
mat('Mint', '#BFF5DA', 'lipa_blask__Neon', 0.5, 0.0, '#BFF5DA', 0.7)
mat('Grass', '#557A45', 'trawa__Grass', 0.97)
mat('Earth', '#5F5242', 'ziemia__Ground', 1.0)
mat('Rock', '#5C6168', 'skala__Rock', 0.95)
mat('Moss', '#3F6136', 'mech__Grass', 1.0)
mat('Cobble', '#7E7B76', 'bruk__Cobblestone', 0.95)
mat('Water', '#17585F', 'woda__Glass', 0.1)
mat('Glow', '#FFB35C', 'okna__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('MintPane', '#BFF5DA', 'okna_mieta__Neon', 0.5, 0.0, '#BFF5DA', 0.8)
mat('Flame', '#FFB35C', 'swiatlo__Neon', 0.5, 0.0, '#FFB35C', 2.6)
mat('Ember', '#FF7A30', 'zar__Neon', 0.5, 0.0, '#FF7A30', 1.6)
mat('Core', '#FFD08A', 'ogien__Neon', 0.3, 0.0, '#FFD08A', 1.3)
mat('DarkGlass', '#1E2433', 'szyby_ciemne__SmoothPlastic', 0.25)
mat('Void', '#120F0D', 'sien__SmoothPlastic', 1.0)


def link(bm, m, name='p'):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(MATS[m])
    parts[m].append(o)
    return o


_SEC = [('start', 0)]


def _tri_now():
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for v in parts.values() for o in v)


def _sec(name):
    _SEC.append((name, _tri_now()))


def xform(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*scale, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)


def cbox(size, c, m, rot=(0, 0, 0), bevel=0.0, drop=()):
    """Box of `size` centred at `c`; optional single-segment chamfer; drop = faces to delete ('-z', '+y', ...)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if drop:
        dead = []
        for f in bm.faces:
            n = f.normal
            for d in drop:
                ax = 'xyz'.index(d[1])
                if (n[ax] > 0.9 and d[0] == '+') or (n[ax] < -0.9 and d[0] == '-'):
                    dead.append(f)
        bmesh.ops.delete(bm, geom=list(set(dead)), context='FACES_ONLY')
    elif bevel > 0 and min(size) > bevel * 2.5:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5)
    xform(bm, c, rot)
    return link(bm, m)


def box(size, loc, m, rot=(0, 0, 0), bevel=0.0):
    """Box with its base centred at loc (no rotation offset)."""
    return cbox(size, (loc[0], loc[1], loc[2] + size[2] / 2), m, rot, bevel)


def bb(x0, x1, y0, y1, z0, z1, m, bevel=0.0, drop=()):
    """Axis-aligned box by extents."""
    return cbox((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=bevel, drop=drop)


def cyl(r, h, loc, m, segs=8, r2=None, rot=(0, 0, 0), caps=True, bottom=True):
    """Cylinder / cone of height h along local z, base at loc (r2 = top radius, 0 = point)."""
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=max(r2, 0.0001), depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    if caps and not bottom:   # stands on a surface: the base cap is never seen
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES_ONLY')
    xform(bm, loc, rot)
    return link(bm, m)


def ico(r, loc, m, sub=1, scale=(1, 1, 1), rot=None, jitter=0.0, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if jitter:
        rr = random.Random(seed)
        for v in bm.verts:
            v.co *= 1.0 + rr.uniform(-jitter, jitter)
    xform(bm, loc, rot if rot is not None else (0, 0, rnd.random() * 6), scale)
    return link(bm, m)


def torus(R, r, loc, m, seg=12, ring=4, rot=(0, 0, 0)):
    bm = bmesh.new()
    vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring + math.pi / 4
            d = R + r * math.cos(b)
            row.append(bm.verts.new((d * math.cos(a), d * math.sin(a), r * math.sin(b))))
        vs.append(row)
    for i in range(seg):
        for j in range(ring):
            bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % ring], vs[i][(j + 1) % ring]))
    xform(bm, loc, rot)
    return link(bm, m)


def prism(pts2d, depth, loc, m, rot=(0, 0, 0)):
    """Extrudes a 2D polygon (x, z) by `depth` along Y, centred on y."""
    bm = bmesh.new()
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in pts2d]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in pts2d]
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    xform(bm, loc, rot)
    return link(bm, m)


def quad(pts, m):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new(vs)
    return link(bm, m)


def seg_between(p0, p1, r, m, segs=5, r2=None, caps=True):
    d = Vector(p1) - Vector(p0)
    o = cyl(r, d.length, (0, 0, 0), m, segs=segs, r2=r2, caps=caps)
    o.matrix_world = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o


def beam3(p0, p1, w, h, m):
    """Square beam between two world points (w across, h vertical-ish)."""
    d = Vector(p1) - Vector(p0)
    c = (Vector(p0) + Vector(p1)) / 2
    yaw = math.atan2(d.y, d.x)
    pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
    return cbox((d.length, w, h), tuple(c), m, rot=(0, pitch, yaw))



def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- layout
PLAT = 0.0                 # upper terrace (house, well, lime)
YARD = -1.4                # yard under the awning (one step lower, east)
XW, XM, XE = -24.0, 2.0, 20.0   # plot west edge, terrace/yard split, east edge
YF, YB = -10.0, 22.0       # front retaining wall (street side), back retaining wall (hill)
STX0, STX1 = 10.0, 14.0    # street stairs (in the yard front wall)
ST_N, ST_RUN = 8, 0.9
YS = (-6.2, -3.0)          # steps terrace -> yard (y range) at x = XM
TREE = (-0.4, 1.0)         # lime trunk (xy) - grows up through the porch roof, next to the door

CX, CY = -11.0, 11.0       # house centre
HX, HY = 9.0, 7.0          # ground floor half size: x -20..-2, y 4..18
JX, JF = 9.6, 7.8          # jettied upper floor: half width, front distance
T = 1.0
Z1, Z2 = 9.0, 17.0
PLINTH = 1.2
DOOR_X, DOOR_W, DOOR_H = -5.0, 3.6, 6.4
DY = CY - HY               # front wall outer face (y = 4)


def g(x, y):
    """Natural ground height: street in front, slope up to the hill behind, east side lower."""
    n = 0.35 * math.sin(0.31 * x + 0.7) * math.cos(0.27 * y) + 0.22 * math.sin(0.53 * y + 0.4 * x + 1.3)
    if y < -14.0:
        base = -6.4 - 0.03 * (-14.0 - y)
        n *= 0.3
    elif y < 10.0:
        base = -6.4 + 7.9 * smooth((y + 14.0) / 24.0)
    else:
        base = 1.5 + 0.32 * (y - 10.0)
    base -= 0.07 * x
    base += 2.2 * math.exp(-(((x + 28) / 5.0) ** 2 + ((y + 3) / 6.0) ** 2))   # rocky knoll west
    return base + n


def in_house(x, y, pad=0.0):
    return CX - HX - pad < x < CX + HX + pad and CY - HY - pad < y < CY + HY + pad


def in_plat(x, y):
    return XW < x < XM and YF < y < YB


def in_yard(x, y):
    return XM <= x < XE and YF < y < YB


def in_stairs(x, y):
    return STX0 - 0.7 < x < STX1 + 0.7 and YF - ST_N * ST_RUN - 0.2 < y < YF + 0.1


def ground_h(x, y):
    if in_house(x, y, -0.3):
        return PLAT - 1.0
    if in_plat(x, y):
        return PLAT - 0.3
    if in_yard(x, y):
        return YARD
    if in_stairs(x, y):
        return g(12, YF - ST_N * ST_RUN) - 0.2
    return g(x, y)


_sec('terrain')
# ---------------------------------------------------------------- terrain
GX = sorted(set([float(v) for v in range(-30, 31, 3)] + [XW - 0.6, XW + 0.6, XM - 0.4, XM + 0.4, XE - 0.6, XE + 0.6,
                                                       STX0 - 0.8, STX1 + 0.8]))
GY = sorted(set([float(v) for v in range(-30, 31, 3)] + [YF - 0.6, YF + 0.6, YB - 0.6, YB + 0.6,
                                                       YF - ST_N * ST_RUN - 0.3]))
bm_g, bm_e = bmesh.new(), bmesh.new()
for i in range(len(GX) - 1):
    for j in range(len(GY) - 1):
        x0, x1, y0, y1 = GX[i], GX[i + 1], GY[j], GY[j + 1]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if in_house(cx, cy, -0.6) or in_plat(cx, cy):
            continue   # the terrace is paved (slabs below)
        if 4.8 <= x0 and x1 <= 18.8 and 2.3 <= y0 and y1 <= 14.7:
            continue   # plank floor under the awning (v02)
        yard = in_yard(cx, cy)
        tgt = bm_e if (yard or in_stairs(cx, cy)) else bm_g
        if yard:
            vs = [tgt.verts.new((x, y, YARD)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        else:
            vs = [tgt.verts.new((x, y, ground_h(x, y) if not (in_plat(x, y) or in_yard(x, y)) else g(x, y)))
                  for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        tgt.faces.new(vs)
link(bm_g, 'Grass')
link(bm_e, 'Earth')
# grass patches in the yard corners (not under the awning)
for (x0, x1, y0, y1) in ((XM + 0.2, 5.0, 14.5, YB - 0.2), (17.5, XE - 0.2, -9.8, -5.0), (XM + 0.2, 4.6, -9.8, -7.0)):
    bb(x0, x1, y0, y1, YARD, YARD + 0.08, 'Moss', drop=('-z',))


_sec('retaining walls, terrace, stairs')
# ---------------------------------------------------------------- stone walls
def stone_run(p0, p1, out, zlo, ztop, thick=1.2, seed=0, piece=3.6, row=1.4, cap=True, inset=0.0):
    """Stepped stone wall from p0 to p1 (world xy); `out` = unit outward normal (xy); zlo(x, y) = bottom height
    at that point; core in mortar colour plus proud courses of blocks on the outer face; capstones on top."""
    r = random.Random(seed)
    p0, p1, out = Vector((*p0, 0)), Vector((*p1, 0)), Vector((*out, 0))
    dvec = p1 - p0
    Ln = dvec.length
    dirv = dvec / Ln
    yaw = math.atan2(dirv.y, dirv.x)
    back = '+y' if (out.x * -dirv.y + out.y * dirv.x) < 0 else '-y'
    n = max(1, round(Ln / piece))
    pw = Ln / n
    for k in range(n):
        c = p0 + dirv * (pw * (k + 0.5))
        top = ztop(c.x, c.y) if callable(ztop) else ztop
        lo = min(zlo(c.x + out.x * 0.9, c.y + out.y * 0.9), top - 0.4) - 0.4
        cc = c - out * (thick / 2 - inset)
        cbox((pw + 0.02, thick, top - lo), (cc.x, cc.y, (top + lo) / 2), 'Mortar', rot=(0, 0, yaw),
             drop=('-z', back, '+z') if cap else ('-z', back))
        rows = max(1, round((top - lo - 0.1) / row))
        rh = (top - lo) / rows
        for ri in range(rows):
            z = lo + ri * rh
            splits = [0.0, 1.0] if (ri + k) % 3 != 0 else [0.0, r.uniform(0.35, 0.65), 1.0]
            for a, b in zip(splits, splits[1:]):
                L0 = (a - 0.5) * pw
                L1 = (b - 0.5) * pw
                mid = c + dirv * ((L0 + L1) / 2) + out * (inset + r.uniform(0.04, 0.12))
                mm = ('StoneM', 'StoneM', 'StoneD', 'StoneL')[r.randrange(4)]
                if ri == 0 and lo < top - 2.5:
                    mm = 'StoneD'
                cbox((L1 - L0 - 0.14, 0.3, rh - 0.13), (mid.x, mid.y, z + rh / 2), mm, rot=(0, 0, yaw),
                     drop=('-z', back, '-x', '+x') if ri < rows - 1 else ('-z', back))
            if ri == 0 and r.random() < 0.35:   # moss at the foot
                mid = c + dirv * r.uniform(-pw * 0.3, pw * 0.3) + out * (inset + 0.2)
                cbox((r.uniform(0.8, 1.6), 0.2, 0.5), (mid.x, mid.y, lo + 0.65), 'Moss', rot=(0, 0, yaw), drop=(back,))
        if cap:
            cc = c - out * (thick / 2 - inset - 0.1)
            cbox((pw - 0.06, thick + 0.35, 0.32), (cc.x, cc.y, top + 0.16), 'StoneL', rot=(0, 0, yaw), drop=('-z',))


PAR = PLAT + 0.9
YPAR = YARD + 0.9
# front (street) walls
stone_run((XW, YF), (XM, YF), (0, -1), g, PAR, seed=1)
stone_run((XM, YF), (STX0 - 0.6, YF), (0, -1), g, YPAR, seed=2)
stone_run((STX1 + 0.6, YF), (XE, YF), (0, -1), g, YPAR, seed=3)
# west: retaining down at the front, holding the hill at the back
stone_run((XW, 0.0), (XW, YF), (-1, 0), g, PAR, seed=4, piece=3.2)
stone_run((XW, YB), (XW, 0.0), (1, 0), lambda x, y: PLAT, lambda x, y: max(PAR, g(x - 1.2, y) + 0.4), seed=5,
          piece=3.0)
# east: same split
stone_run((XE, YF), (XE, 3.0), (1, 0), g, YPAR, seed=6, piece=3.2)
stone_run((XE, 3.0), (XE, YB), (-1, 0), lambda x, y: YARD, lambda x, y: max(YPAR, g(x + 1.2, y) + 0.4), seed=7,
          piece=3.0)
# back: the hill behind
stone_run((XW, YB), (XM, YB), (0, -1), lambda x, y: PLAT, lambda x, y: g(x, y + 1.2) + 0.5, seed=8, piece=3.0)
stone_run((XM, YB), (XE, YB), (0, -1), lambda x, y: YARD, lambda x, y: g(x, y + 1.2) + 0.5, seed=9, piece=3.0)
# low wall terrace -> yard (with a gap for the steps)
stone_run((XM, YF), (XM, YS[0]), (1, 0), lambda x, y: YARD, PAR - 0.2, thick=1.0, seed=10, piece=2.4)
stone_run((XM, YS[1]), (XM, YB), (1, 0), lambda x, y: YARD, PAR - 0.2, thick=1.0, seed=11, piece=3.0)
# steps terrace -> yard
for k in range(3):
    top = PLAT - (k + 1) * (PLAT - YARD) / 4.0
    x0 = XM + k * 0.75 - 0.5
    bb(x0, x0 + 0.85, YS[0] + 0.05, YS[1] - 0.05, YARD - 0.3, top,
       'StoneL' if k % 2 else 'StoneM', drop=('-z',))
# terrace paving: big slab + a few proud flagstones on the walkways
bb(XW, XM - 0.5, YF, YB, PLAT - 0.5, PLAT, 'Cobble', drop=('-z',))
for k in range(9):   # flagstone path from the yard steps to the door
    t = k / 8.0
    x = XM - 1.2 + (DOOR_X - (XM - 1.2)) * t + rnd.uniform(-0.2, 0.2)
    y = (YS[0] + YS[1]) / 2 + (DY - 1.2 - (YS[0] + YS[1]) / 2) * t
    if math.hypot(x - TREE[0], y - TREE[1]) < 2.6:
        continue
    bb(x - 0.8, x + 0.8, y - 0.65, y + 0.65, PLAT - 0.1, PLAT + 0.07, ('StoneL', 'StoneM')[k % 2], drop=('-z',))
# street stairs (8 steps) with stone cheeks
ST_BOT = YF - ST_N * ST_RUN
zst = g(12, ST_BOT)
for k in range(1, ST_N + 1):
    top = YARD - k * (YARD - zst) / ST_N
    y1 = YF - (k - 1) * ST_RUN
    y0 = y1 - ST_RUN - 0.1
    bb(STX0 + rnd.uniform(-0.05, 0.05), STX1, y0, y1, zst - 0.6, top, 'StoneL' if k % 2 else 'StoneM', drop=('-z',))
    for cxs in (STX0 - 0.5, STX1 + 0.5):
        bb(cxs - 0.5, cxs + 0.5, y0, y1 + 0.05, zst - 0.6, top + 0.8, 'StoneM' if k % 3 else 'StoneD', drop=('-z',))


_sec('house walls, frame, windows')
# ---------------------------------------------------------------- building frame (local wall coordinates)
def L(rot, u, v, z=0.0):
    c, s = math.cos(rot), math.sin(rot)
    return (CX + u * c - v * s, CY + u * s + v * c, z)


def wbox(rot, u0, u1, v0, v1, z0, z1, m, bevel=0.0, drop=()):
    c = L(rot, (u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
    return cbox((u1 - u0, v1 - v0, z1 - z0), c, m, rot=(0, 0, rot), bevel=bevel, drop=drop)


def wbeam(rot, a, b, v0, v1, w, m, drop=()):
    (u0, z0), (u1, z1) = a, b
    du, dz = u1 - u0, z1 - z0
    Ln = math.hypot(du, dz)
    th = -math.atan2(dz, du)
    c = L(rot, (u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
    return cbox((Ln, v1 - v0, w), c, m, rot=(0, th, rot), drop=drop)


def free_spans(u0, u1, holes, za, zb):
    cuts = sorted((a, b) for a, b, hz0, hz1 in holes if hz0 < zb - 1e-3 and hz1 > za + 1e-3)
    out, cur = [], u0
    for a, b in cuts:
        if a > cur + 0.05:
            out.append((cur, min(a, u1)))
        cur = max(cur, b)
    if u1 > cur + 0.05:
        out.append((cur, u1))
    return out


def wall(rot, d, u0, u1, z0, z1, holes, m='Plaster'):
    """Closed wall body (no interior): outer plaster only, split around the openings."""
    cuts = sorted(set([u0, u1] + [x for a, b, _, _ in holes for x in (a, b) if u0 < x < u1]))
    for ua, ub in zip(cuts, cuts[1:]):
        mid = (ua + ub) / 2
        gaps = sorted((hz0, hz1) for a, b, hz0, hz1 in holes if a < mid < b)
        z = z0
        for g0, g1 in gaps:
            if g0 > z + 0.01:
                wbox(rot, ua, ub, -d, -d + T, z, g0, m, drop=('+y',))
            z = max(z, g1)
        if z1 > z + 0.01:
            wbox(rot, ua, ub, -d, -d + T, z, z1, m, drop=('+y',))


def framing(rot, d, u0, u1, z0, z1, holes, rails, step=3.4, bw=0.5, proud=0.22, braces=True, xunder=False,
            corner=0.75, seed=0):
    """Timber frame on the outer face of a wall: posts, plates, rails and braces (slightly irregular: old wood)."""
    r = random.Random(seed)
    v0, v1 = -d - proud, -d + 0.02
    m = 'Wood'
    dw = ('+y',)
    fixed = [u0 + corner / 2, u1 - corner / 2]
    for a, b, hz0, hz1 in holes:
        fixed += [a - bw / 2, b + bw / 2]
    fixed = sorted(x for x in fixed if u0 <= x <= u1)
    merged = []
    for x in fixed:
        if merged and x - merged[-1] < bw * 1.6:
            merged[-1] = (merged[-1] + x) / 2
        else:
            merged.append(x)
    posts = list(merged)
    for p, q in zip(merged, merged[1:]):
        mid = (p + q) / 2
        if any(a - bw < mid < b + bw for a, b, _, _ in holes):
            continue
        n = max(1, math.ceil((q - p) / step))
        posts += [p + (q - p) * k / n for k in range(1, n)]
    posts.sort()
    for x in posts:
        w = corner if (abs(x - u0) < corner or abs(x - u1) < corner) else bw * r.uniform(0.9, 1.15)
        spans = [(z0, z1)]
        for a, b, hz0, hz1 in holes:
            if a < x < b:
                spans = [(s0, min(s1, hz0)) for s0, s1 in spans] + [(max(s0, hz1), s1) for s0, s1 in spans]
        for s0, s1 in spans:
            if s1 - s0 > 0.2:
                pd = dw + (('-z',) if s0 == z0 else ()) + (('+z',) if s1 == z1 else ())
                wbox(rot, x - w / 2, x + w / 2, v0 - r.uniform(0, 0.06), v1, s0, s1, m, drop=pd)
    levels = [(z0, z0 + bw)] + [(zr, zr + bw * 0.85) for zr in rails] + [(z1 - bw, z1)]
    for za, zb in levels:
        for a, b in free_spans(u0, u1, holes, za, zb):
            rd = dw + (('-x',) if a > u0 + 0.1 else ()) + (('+x',) if b < u1 - 0.1 else ())
            sag = r.uniform(-0.05, 0.05)
            wbox(rot, a, b, v0 - 0.03, v1, za + sag, zb + sag, 'WoodD' if za == z0 else m, drop=rd)
    if not braces:
        return
    zA = z0 + bw
    zB = rails[-1] if rails else z1 - bw
    for i, (p, q) in enumerate(zip(posts, posts[1:])):
        if q - p < 1.6:
            continue
        hole = [h for h in holes if h[0] < (p + q) / 2 < h[1]]
        side = 1 if (p + q) / 2 < (u0 + u1) / 2 else -1
        pl, ql = p + bw / 2, q - bw / 2
        if not hole:
            a, b = ((pl, zA), (ql, zB)) if side > 0 else ((pl, zB), (ql, zA))
            wbeam(rot, a, b, v0 + 0.02, v1 - 0.02, bw * 0.8, m, drop=dw + ('-x', '+x'))
            if xunder and rails and z1 - bw - (zB + bw) > 1.0:
                zc, zd = zB + bw * 0.85, z1 - bw
                a, b = ((pl, zd), (ql, zc)) if side > 0 else ((pl, zc), (ql, zd))
                wbeam(rot, a, b, v0 + 0.02, v1 - 0.02, bw * 0.7, m, drop=dw + ('-x', '+x'))
        elif xunder and rails:
            hz0 = hole[0][2]
            if hz0 - bw - zA > 0.8:
                zt = rails[0] if rails[0] < hz0 else hz0 - bw
                wbeam(rot, (pl, zA), (ql, zt), v0 + 0.02, v1 - 0.02, bw * 0.6, m, drop=dw + ('-x', '+x'))
                wbeam(rot, (pl, zt), (ql, zA), v0 + 0.01, v1 - 0.03, bw * 0.6, m, drop=dw + ('-x', '+x'))


def tuft(c, s, m, seed, scale=(1.0, 0.8, 0.45)):
    """Small flat octahedron (8 tris): a leaf tuft, a flower head, a glowing leaf."""
    r = random.Random(seed)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vs[i], vs[j], vs[4]))
        bm.faces.new((vs[j], vs[i], vs[5]))
    xform(bm, c, (0, 0, r.uniform(0, 3.14)), (s * scale[0], s * scale[1], s * scale[2]))
    return link(bm, m)


def window(rot, d, u, zb, w, h, lit, shutters=True, flowers=False, herbs=False, mint=False):
    """Glazing in a wall hole: warm (or dark) pane, cross bars, sill, shutters, optional flower or herb box."""
    vo = -d + 0.3
    a, b = u - w / 2, u + w / 2
    quad((L(rot, a, vo, zb), L(rot, b, vo, zb), L(rot, b, vo, zb + h), L(rot, a, vo, zb + h)),
         'Glow' if lit else 'DarkGlass')
    if mint:   # one of the four lights glazed mint-white: the infirmary reads from the street (v02)
        zm = zb + h * 0.62
        q0, q1 = (u, b) if mint == 'right' else (a, u)
        quad((L(rot, q0, vo - 0.03, zb), L(rot, q1, vo - 0.03, zb), L(rot, q1, vo - 0.03, zm), L(rot, q0, vo - 0.03, zm)),
             'MintPane')
    wbox(rot, u - 0.1, u + 0.1, vo - 0.16, vo, zb, zb + h, 'WoodD', drop=('+y', '-z', '+z'))
    wbox(rot, a, b, vo - 0.16, vo, zb + h * 0.62 - 0.09, zb + h * 0.62 + 0.09, 'WoodD', drop=('+y',))
    wbox(rot, a - 0.35, b + 0.35, -d - 0.55, -d + 0.3, zb - 0.28, zb, 'Wood')
    if shutters:
        sw = w / 2 + 0.05
        for sgn, edge in ((-1, a - 0.35), (1, b + 0.35)):
            s0, s1 = (edge - sw, edge) if sgn < 0 else (edge, edge + sw)
            wbox(rot, s0, s1, -d - 0.42, -d - 0.26, zb - 0.05, zb + h + 0.05, 'Shutter', drop=('+y',))
            # leaf cut-out in the shutter (the infirmary sign, small)
            wbox(rot, (s0 + s1) / 2 - 0.15, (s0 + s1) / 2 + 0.15, -d - 0.45, -d - 0.41, zb + h * 0.55,
                 zb + h * 0.55 + 0.6, 'Silver', drop=('+y',))
    if flowers or herbs:
        wbox(rot, a - 0.1, b + 0.1, -d - 1.1, -d - 0.4, zb - 0.95, zb - 0.28, 'Furn')
        for k in range(3):
            uu = a + 0.4 + k * (w - 0.8) / 2
            p = L(rot, uu, -d - 0.75, zb - 0.1)
            tuft(p, 0.5, ('HerbG', 'HerbS', 'HerbG')[k] if herbs else 'Leaf', int(p[0] * 7 + k), scale=(1.0, 0.7, 0.8))
            if flowers:
                tuft((p[0], p[1], p[2] + 0.28), 0.26, 'FlowerY' if k % 2 else 'FlowerR', k, scale=(1, 1, 0.8))


LOWER = dict(zb=3.0, h=3.8, w=2.4)
UPPER = dict(zb=11.0, h=3.4, w=2.2)
walls_lower = {
    'front': dict(rot=0.0, d=HY, u=(-HX, HX), win=[(-6.0, True), (-1.5, True)]),
    'back': dict(rot=math.pi, d=HY, u=(-HX, HX), win=[(0.0, False)]),
    'left': dict(rot=-math.pi / 2, d=HX, u=(-HY, HY), win=[(0.0, True)]),
    'right': dict(rot=math.pi / 2, d=HX, u=(-HY, HY), win=[(-3.0, True), (3.0, False)]),
}
walls_upper = {
    'front': dict(rot=0.0, d=JF, u=(-JX, JX), win=[(-6.5, True), (-2.0, False), (2.5, True), (6.6, True)]),
    'back': dict(rot=math.pi, d=HY, u=(-JX, JX), win=[(-4.0, False), (4.0, True)]),
    'left': dict(rot=-math.pi / 2, d=JX, u=(-HY, JF), win=[(-2.0, True)]),
    'right': dict(rot=math.pi / 2, d=JX, u=(-JF, HY), win=[(-3.5, True), (3.5, False)]),
}


def holes_for(k, spec, floor):
    out = []
    W = LOWER if floor == 0 else UPPER
    for u, lit in spec['win']:
        out.append((u - W['w'] / 2, u + W['w'] / 2, W['zb'], W['zb'] + W['h']))
    if floor == 0 and k == 'front':
        du = DOOR_X - CX
        out.append((du - DOOR_W / 2, du + DOOR_W / 2, -0.6, DOOR_H))
    return out


for floor, walls in ((0, walls_lower), (1, walls_upper)):
    for k, s in walls.items():
        holes = holes_for(k, s, floor)
        u0, u1 = s['u']
        b0, b1 = (u0, u1) if k in ('front', 'back') else (u0 + T, u1 - T)
        z0, z1 = (PLAT - 0.6, Z1) if floor == 0 else (Z1, Z2)
        wall(s['rot'], s['d'], b0, b1, z0, z1, holes)
        fz0 = PLINTH + 0.45 if floor == 0 else Z1 - 0.2
        W = LOWER if floor == 0 else UPPER
        rails = [W['zb'] - 0.42, W['zb'] + W['h']]
        framing(s['rot'], s['d'], u0, u1, fz0, z1, holes, rails, step=5.2 if k == 'back' else 3.6,
                xunder=(k in ('front', 'right')), seed=sum(map(ord, k)) % 97 + floor)
        for u, lit in s['win']:
            window(s['rot'], s['d'], u, W['zb'], W['w'], W['h'], lit, shutters=(k != 'back'),
                   flowers=(floor == 1 and k == 'front' and lit and u < 0),
                   herbs=(floor == 1 and k in ('front', 'right') and lit and u >= 0),
                   mint=(('right' if u < -3 else 'left') if (floor == 0 and k == 'front') else False))

# plinth (stone base, height follows the outside ground) and sill beam
outside = lambda x, y: PLAT
stone_run((CX - HX - 0.1, DY), (CX + HX + 0.1, DY), (0, -1), outside, PLINTH, thick=1.5, seed=21, inset=0.35,
          cap=False, row=0.7)
stone_run((CX + HX, DY), (CX + HX, CY + HY), (1, 0), outside, PLINTH, thick=1.5, seed=22, inset=0.35, cap=False,
          row=0.7)
stone_run((CX - HX, CY + HY), (CX - HX, DY), (-1, 0), outside, PLINTH, thick=1.5, seed=23, inset=0.35, cap=False,
          row=0.7)
for (x0, x1, y0, y1) in ((CX - HX - 0.3, CX + HX + 0.3, DY - 0.3, DY + 0.4),
                         (CX - HX - 0.3, CX - HX + 0.4, DY, CY + HY), (CX + HX - 0.4, CX + HX + 0.3, DY, CY + HY)):
    bb(x0, x1, y0, y1, PLINTH, PLINTH + 0.45, 'WoodD')
# jetty: projecting joist ends and bressummer
for i in range(10):
    x = CX - HX + 1.0 + i * (2 * HX - 2.0) / 9
    bb(x - 0.3, x + 0.3, CY - JF - 0.25, DY + 0.2, Z1 - 0.95, Z1 - 0.25, 'WoodD', drop=('+z', '+y'))
for sx in (-1, 1):
    for i in range(7):
        y = DY + 0.8 + i * (2 * HY - 1.6) / 6
        x0, x1 = (CX + HX - 0.2, CX + JX + 0.25) if sx > 0 else (CX - JX - 0.25, CX - HX + 0.2)
        bb(x0, x1, y - 0.3, y + 0.3, Z1 - 0.95, Z1 - 0.25, 'WoodD', drop=('+z',))
bb(CX - JX - 0.25, CX + JX + 0.25, CY - JF - 0.3, CY - JF + 0.6, Z1 - 0.3, Z1 + 0.35, 'Wood')
bb(CX - JX - 0.3, CX - JX + 0.6, CY - JF, CY + HY, Z1 - 0.3, Z1 + 0.35, 'Wood')
bb(CX + JX - 0.6, CX + JX + 0.3, CY - JF, CY + HY, Z1 - 0.3, Z1 + 0.35, 'Wood')
# weathering: grime low on the walls, green damp near the lime
for (rot, d, u0, u1, z0, hh) in ((0.0, HY, -8.6, -3.5, PLINTH + 0.45, 1.6), (0.0, HY, 0.5, 3.6, PLINTH + 0.45, 1.2),
                                 (math.pi / 2, HX, -6.4, -1.2, PLINTH + 0.45, 1.8),
                                 (-math.pi / 2, HX, -5.5, 4.0, PLINTH + 0.45, 1.4),
                                 (math.pi / 2, JX, 1.0, 6.0, Z1 + 0.2, 1.0)):
    wbox(rot, u0, u1, -d - 0.04, -d + 0.1, z0, z0 + hh, 'Grime')


_sec('door, porch with the lime hole, lanterns')
# ---------------------------------------------------------------- door: open leaf, dark vestibule, porch roof
D0, D1 = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2
bb(D0 - 0.7, D0, DY - 0.35, DY + T + 0.1, PLAT, DOOR_H + 0.1, 'Wood', bevel=0.08)
bb(D1, D1 + 0.7, DY - 0.35, DY + T + 0.1, PLAT, DOOR_H + 0.1, 'Wood', bevel=0.08)
bb(D0 - 1.0, D1 + 1.0, DY - 0.45, DY + T + 0.1, DOOR_H, DOOR_H + 0.9, 'Wood', bevel=0.1)
bb(D0 - 0.4, D1 + 0.4, DY - 0.6, DY + T + 0.1, PLAT - 0.05, PLAT + 0.18, 'StoneL')     # threshold
# carved lintel: silver leaf in the middle
prism([(-0.18, 0), (0.0, 0.6), (0.18, 0), (0.0, -0.4)], 0.12, (DOOR_X, DY - 0.5, DOOR_H + 0.42), 'Silver')
# dark vestibule behind the open door (no interior)
bb(D0, D1, DY + T, DY + T + 2.2, PLAT, DOOR_H, 'Void', drop=('-y',))
bb(D0, D1, DY + 0.2, DY + T + 2.2, PLAT - 0.02, PLAT + 0.02, 'Furn', drop=('-z',))
# one leaf swung inward against the vestibule wall (planks + iron straps)
bb(D1 - 0.22, D1 - 0.06, DY + T, DY + T + DOOR_W - 0.3, 0.05, DOOR_H - 0.1, 'Door')
for zz in (1.2, 5.0):
    bb(D1 - 0.3, D1 - 0.2, DY + T + 0.1, DY + T + DOOR_W - 0.6, zz, zz + 0.22, 'Metal')

# porch (podcien) along the east part of the front: 3 posts, shed roof, the lime goes through it
PX0, PX1 = -10.8, 2.6
PY0 = 0.0
PZF, PZB = 6.9, 8.5            # roof height at the front posts / at the wall
for px in (PX0 + 0.3, -6.9 - 0.9, PX1 - 0.3):
    if abs(px - DOOR_X) < 2.4:
        px = D0 - 0.9
    bb(px - 0.3, px + 0.3, PY0 - 0.3, PY0 + 0.3, PLAT, PZF - 0.3, 'Wood', bevel=0.06)
    bb(px - 0.45, px + 0.45, PY0 - 0.45, PY0 + 0.45, PLAT, PLAT + 0.35, 'StoneD')
    beam3((px, PY0, PZF - 1.6), (px, PY0 + 1.4, PZF - 0.3), 0.25, 0.25, 'Wood')
bb(PX0, PX1, PY0 - 0.35, PY0 + 0.35, PZF - 0.5, PZF, 'Wood')                     # front plate
for x in (PX0 + 1.5, -4.0, 1.4):                                                 # tie beams to the wall
    bb(x - 0.2, x + 0.2, PY0, DY, PZF - 0.4, PZF - 0.05, 'WoodD')
pr_ang = math.atan2(PZB - PZF, DY - PY0)
pr_len = math.hypot(PZB - PZF, DY - PY0 + 1.2)
HOLE = (TREE[0] - 2.0, TREE[0] + 2.0, PY0 - 1.0, TREE[1] + 1.9)   # x0, x1, y0, y1 of the opening around the trunk


def porch_slab(x0, x1, y0, y1):
    """A piece of the shed roof between world y0..y1 (heights follow the slope)."""
    zf = PZF + 0.25 + (y0 - PY0) * math.tan(pr_ang)
    zb = PZF + 0.25 + (y1 - PY0) * math.tan(pr_ang)
    L_ = math.hypot(y1 - y0, zb - zf)
    cbox((x1 - x0, L_, 0.28), ((x0 + x1) / 2, (y0 + y1) / 2, (zf + zb) / 2), 'Roof', rot=(pr_ang, 0, 0))
    n = int(L_ / 0.9)
    for i in range(n):
        yy = y0 + (i + 0.5) * (y1 - y0) / n
        zz = PZF + 0.25 + (yy - PY0) * math.tan(pr_ang) + 0.17
        cbox((x1 - x0 + 0.02, 0.12, 0.1), ((x0 + x1) / 2, yy, zz), 'RoofStrip', rot=(pr_ang, 0, 0), drop=('-z',))


porch_slab(PX0 - 0.4, HOLE[0], PY0 - 1.0, DY)
porch_slab(HOLE[1], PX1 + 0.4, PY0 - 1.0, DY)
porch_slab(HOLE[0], HOLE[1], HOLE[3], DY)
# board collar round the opening (rough, uneven)
for (x0, x1, y0, y1) in ((HOLE[0] - 0.25, HOLE[0] + 0.1, PY0 - 1.0, HOLE[3]), (HOLE[1] - 0.1, HOLE[1] + 0.25, PY0 - 1.0, HOLE[3]),
                         (HOLE[0], HOLE[1], HOLE[3] - 0.1, HOLE[3] + 0.25)):
    zc = PZF + 0.25 + ((y0 + y1) / 2 - PY0) * math.tan(pr_ang) + 0.1
    cbox((x1 - x0, y1 - y0, 0.4), ((x0 + x1) / 2, (y0 + y1) / 2, zc), 'WoodL', rot=(pr_ang, 0, 0))
cbox((PX1 - PX0 + 0.9, 0.3, 0.4), ((PX0 + PX1) / 2, PY0 - 1.05, PZF + 0.05), 'WoodD')     # fascia
lantern_spots = []


def wall_lantern(x, y, z, out=(0, -1), s=1.0):
    ox, oy = out
    beam3((x, y, z + 1.0 * s), (x + ox * 1.0 * s, y + oy * 1.0 * s, z + 1.0 * s), 0.12 * s, 0.12 * s, 'Metal')
    lx, ly = x + ox * 0.95 * s, y + oy * 0.95 * s
    cbox((0.62 * s, 0.62 * s, 0.12 * s), (lx, ly, z + 0.85 * s), 'Metal')
    cbox((0.46 * s, 0.46 * s, 0.75 * s), (lx, ly, z + 0.4 * s), 'Flame')
    cbox((0.6 * s, 0.6 * s, 0.1 * s), (lx, ly, z), 'Metal')
    cyl(0.42 * s, 0.35 * s, (lx, ly, z + 0.9 * s), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    lantern_spots.append((lx, ly, z + 0.4 * s))


def hang_lantern(x, y, ztop, drop_=1.2, s=0.9):
    cbox((0.06, 0.06, drop_), (x, y, ztop - drop_ / 2), 'Metal')
    z = ztop - drop_ - 0.9 * s
    cbox((0.6 * s, 0.6 * s, 0.1 * s), (x, y, z + 0.85 * s), 'Metal')
    cbox((0.44 * s, 0.44 * s, 0.75 * s), (x, y, z + 0.42 * s), 'Flame')
    cbox((0.58 * s, 0.58 * s, 0.1 * s), (x, y, z), 'Metal')
    cyl(0.4 * s, 0.3 * s, (x, y, z + 0.9 * s), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    lantern_spots.append((x, y, z + 0.4 * s))


wall_lantern(D0 - 1.2, DY - 0.25, 4.6)
DOOR_LIGHT = lantern_spots[-1]


def stalk(p0, p1, r, m):
    """Thin open triangular stalk between two points (6 tris)."""
    d = Vector(p1) - Vector(p0)
    bm = bmesh.new()
    a = [bm.verts.new((math.cos(k * 2.094) * r, math.sin(k * 2.094) * r, 0)) for k in range(3)]
    b = [bm.verts.new((math.cos(k * 2.094) * r * 0.5, math.sin(k * 2.094) * r * 0.5, d.length)) for k in range(3)]
    for k in range(3):
        j = (k + 1) % 3
        bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(),
                        verts=bm.verts)
    return link(bm, m)


def herb_bunch(x, y, ztop, seed):
    """A bunch of 5-7 thin stalks tied at the top with dark twine, heads fanning out downwards."""
    r = random.Random(seed)
    m = ('HerbG', 'HerbD', 'HerbS', 'HerbD')[r.randrange(4)]
    zt = ztop - r.uniform(0.15, 0.4)
    cbox((0.06, 0.06, ztop - zt + 0.1), (x, y, (ztop + zt) / 2), 'Tie', drop=('+z', '-z'))
    cbox((0.3, 0.3, 0.2), (x, y, zt - 0.05), 'Tie', rot=(0, 0, r.uniform(0, 1.5)), drop=('+z', '-z'))
    n = r.randint(5, 7)
    L_ = r.uniform(1.0, 1.5)
    for k in range(n):
        a = k * 2 * math.pi / n + r.uniform(-0.3, 0.3)
        spread = r.uniform(0.25, 0.5)
        p0 = (x + math.cos(a) * 0.06, y + math.sin(a) * 0.06, zt + 0.15)
        p1 = (x + math.cos(a) * spread, y + math.sin(a) * spread, zt - L_ * r.uniform(0.8, 1.05))
        stalk(p0, p1, r.uniform(0.07, 0.1), m)


# herbs under the porch plate (a pole with bunches) and under the jetty on the west part of the front
cbox((PX1 - PX0 - 1.0, 0.1, 0.1), ((PX0 + PX1) / 2, PY0 + 0.6, PZF - 0.65), 'WoodD')
k = 0
x = PX0 + 1.0
while x < PX1 - 0.8:
    if not (HOLE[0] - 0.2 < x < HOLE[1] + 0.2) and not (D0 - 0.3 < x < D1 + 0.3):
        herb_bunch(x, PY0 + 0.6, PZF - 0.7, 100 + k)
    x += 0.75
    k += 1
for i in range(5):
    herb_bunch(CX - HX + 1.4 + i * 1.0, CY - JF + 0.3, Z1 - 0.95, 200 + i)


_sec('chimney, roof, dormer')
# ---------------------------------------------------------------- chimney (west gable)
CHX0, CHX1, CHY0, CHY1 = CX - JX - 2.2, CX - JX - 0.05, CY - 1.5, CY + 1.5
RY0, RY1 = CY - JF, CY + HY
RYC = (RY0 + RY1) / 2
HALF = (RY1 - RY0) / 2
PITCH = math.radians(53)
RIDGE = Z2 + HALF * math.tan(PITCH)
for i, (z0, z1, inset) in enumerate(((PLAT - 0.5, 9.0, 0.0), (9.0, RIDGE - 4.0, 0.25), (RIDGE - 4.0, RIDGE + 3.4, 0.45))):
    rr_ = random.Random(70 + i)
    bb(CHX0 + inset, CHX1, CHY0 + inset, CHY1 - inset, z0, z1, 'Mortar', drop=('+x',))
    z = z0
    while z < z1 - 0.3:
        hh = min(1.1, z1 - z)
        for (ya, yb) in ((CHY0 + inset, (CHY0 + CHY1) / 2 + rr_.uniform(-0.4, 0.4)), (None, CHY1 - inset)):
            ya = ya if ya is not None else _prev
            bb(CHX0 + inset - 0.12, CHX1 - 0.3, ya + 0.06, yb - 0.06, z + 0.06, z + hh - 0.06,
               ('StoneM', 'StoneD', 'StoneL')[rr_.randrange(3)], drop=('+x', '-z'))
            _prev = yb
        z += hh
bb(CHX0 + 0.25, CHX1 + 0.2, CHY0 + 0.25, CHY1 - 0.25, RIDGE + 3.4, RIDGE + 3.8, 'StoneL')
for sy in (-1, 1):
    cyl(0.4, 0.9, ((CHX0 + CHX1) / 2 + 0.1, CY + sy * 0.6, RIDGE + 3.8), 'StoneD', segs=6, caps=True)
bb(CHX0 + 0.2, CHX1 + 0.1, CHY0 + 0.6, CHY1 - 0.6, RIDGE + 1.6, RIDGE + 3.4, 'Soot', drop=('+x',))

# ---------------------------------------------------------------- roof
OVH, OVX = 1.8, 0.9
RXW = 2 * (JX + OVX)
for sgn in (-1, 1):
    ye = RYC + sgn * (HALF + OVH)
    ze = Z2 - OVH * math.tan(PITCH)
    yr, zr = RYC, RIDGE
    Ln = math.hypot(ye - yr, ze - zr)
    ang = -sgn * PITCH
    cy_, cz_ = (ye + yr) / 2, (ze + zr) / 2
    cbox((RXW, Ln, 0.5), (CX, cy_, cz_ + 0.15), 'Roof', rot=(ang, 0, 0))
    M = Matrix.Translation((CX, cy_, cz_ + 0.15)) @ Matrix.Rotation(ang, 4, 'X')
    eave_t = sgn * Ln / 2
    up = -sgn
    t, k = 1.0, 0
    rr_ = random.Random(31 + sgn)
    while t < Ln - 0.6:
        yl = eave_t + up * (t + 0.5)
        mm = ('Roof', 'RoofB')[k % 2]
        splits = [0.0, 1.0] if k % 3 else [0.0, rr_.uniform(0.3, 0.7), 1.0]
        for a, b in zip(splits, splits[1:]):
            x0, x1 = -RXW / 2 + a * RXW, -RXW / 2 + b * RXW
            p = M @ Vector(((x0 + x1) / 2, yl, 0.33))
            cbox((x1 - x0 - (0.08 if len(splits) > 2 else 0.0), 1.05, 0.16), tuple(p), mm,
                 rot=(ang - up * 0.06, 0, 0), drop=('-z',))
        p = M @ Vector((0, yl - up * 0.5, 0.36))
        cbox((RXW + 0.04, 0.12, 0.12), tuple(p), 'RoofStrip', rot=(ang, 0, 0), drop=('-z',))
        t += 1.0
        k += 1
    p = M @ Vector((0, eave_t + up * 0.5, 0.33))
    cbox((RXW + 0.1, 1.0, 0.2), tuple(p), 'RoofEdge', rot=(ang, 0, 0))
    pf = M @ Vector((0, sgn * (Ln / 2 + 0.05), -0.1))
    cbox((RXW + 0.3, 0.35, 0.6), tuple(pf), 'WoodD', rot=(ang, 0, 0))
    for sx in (-1, 1):
        pb = M @ Vector((sx * (RXW / 2 + 0.1), 0, -0.05))
        cbox((0.35, Ln + 0.4, 0.7), tuple(pb), 'Wood', rot=(ang, 0, 0))
    # moss / leaf litter patches on the slope near the lime (east end)
    for i in range(4):
        p = M @ Vector((RXW / 2 - 1.5 - rr_.uniform(0, 5), eave_t + up * rr_.uniform(1.5, Ln - 3), 0.45))
        cbox((rr_.uniform(1.2, 2.4), rr_.uniform(0.8, 1.6), 0.12), tuple(p), 'Moss', rot=(ang, 0, rr_.uniform(-0.2, 0.2)),
             drop=('-z',))
cbox((RXW + 0.4, 0.9, 0.5), (CX, RYC, RIDGE + 0.35), 'Wood')
cbox((RXW + 0.3, 0.6, 0.35), (CX, RYC, RIDGE + 0.7), 'RoofStrip')
for sx in (-1, 1):
    cyl(0.25, 1.6, (CX + sx * (RXW / 2 + 0.1), RYC, RIDGE + 0.5), 'Wood', segs=4, r2=0.05)
# gables, framed; the east gable (facing the yard and the lime) has a lit window
for sx in (-1, 1):
    x0 = CX + sx * JX
    pts = [(RY0, Z2), (RY1, Z2), (RYC, RIDGE)]
    prism([(p[0] - RYC, p[1]) for p in pts], T, (x0 - sx * T / 2, RYC, 0), 'Plaster', rot=(0, 0, math.pi / 2))
    xo = x0 + sx * 0.12
    bb(xo - 0.15, xo + 0.15, RY0, RY1, Z2, Z2 + 0.5, 'Wood')
    bb(xo - 0.15, xo + 0.15, RYC - 0.3, RYC + 0.3, Z2, RIDGE - 0.4, 'Wood')
    cz = Z2 + (RIDGE - Z2) * 0.45
    hw = HALF * (1 - 0.45)
    bb(xo - 0.15, xo + 0.15, RYC - hw, RYC + hw, cz, cz + 0.45, 'Wood')
    for sy in (-1, 1):
        beam3((xo, RYC + sy * (HALF - 0.3), Z2 + 0.5), (xo, RYC + sy * 0.4, cz), 0.35, 0.4, 'Wood')
        beam3((xo, RYC + sy * hw * 0.9, cz + 0.45), (xo, RYC + sy * 0.35, RIDGE - 2.6), 0.35, 0.4, 'Wood')
    if sx > 0:
        rot = math.pi / 2
        u = RYC - CY - 2.2
        window(rot, JX, u, Z2 + 1.3, 1.6, 2.4, True, shutters=True)
# dormer on the front slope (west half, the lime covers the east half)
dx = CX - 4.0
dy0 = RY0 + 1.2
dz0 = Z2 + 1.2 * math.tan(PITCH) - 0.2
dw, dh, dd = 3.4, 3.8, 4.0
bb(dx - dw / 2, dx + dw / 2, dy0, dy0 + dd, dz0, dz0 + dh, 'Plaster', drop=('+y',))
for ex in (-1, 1):
    bb(dx + ex * dw / 2 - 0.25, dx + ex * dw / 2 + 0.25, dy0 - 0.25, dy0 + 0.2, dz0, dz0 + dh, 'Wood')
bb(dx - dw / 2, dx + dw / 2, dy0 - 0.25, dy0 + 0.2, dz0 - 0.3, dz0 + 0.3, 'Wood')
vo = dy0 - 0.05
quad(((dx - 0.85, vo, dz0 + 0.6), (dx + 0.85, vo, dz0 + 0.6), (dx + 0.85, vo, dz0 + 3.0), (dx - 0.85, vo, dz0 + 3.0)),
     'Glow')
bb(dx - 0.08, dx + 0.08, vo - 0.15, vo, dz0 + 0.6, dz0 + 3.0, 'WoodD')
bb(dx - 0.85, dx + 0.85, vo - 0.15, vo, dz0 + 2.0, dz0 + 2.15, 'WoodD')
bb(dx - 1.15, dx + 1.15, vo - 0.5, vo + 0.1, dz0 + 0.35, dz0 + 0.6, 'Wood')
dpitch = math.radians(52)
dr_h = (dw / 2 + 0.5) * math.tan(dpitch)
for sgn in (-1, 1):
    cx_ = dx + sgn * (dw / 2 + 0.5) / 2
    Ln = (dw / 2 + 0.7) / math.cos(dpitch)
    cbox((Ln, dd + 1.0, 0.3), (cx_, dy0 + dd / 2 - 0.4, dz0 + dh + dr_h / 2 - 0.1), 'Roof', rot=(0, -sgn * dpitch, 0))
prism([(-dw / 2 - 0.2, 0.0), (dw / 2 + 0.2, 0.0), (0.0, dr_h - 0.2)], 0.3, (dx, dy0 - 0.1, dz0 + dh), 'Plaster')
for ex in (-1, 1):
    beam3((dx + ex * (dw / 2 + 0.6), dy0 - 0.45, dz0 + dh - 0.2), (dx, dy0 - 0.45, dz0 + dh + dr_h + 0.1), 0.3, 0.35,
          'Wood')


_sec('the silver lime')
# ---------------------------------------------------------------- the silver lime (trunk, limbs, crown)
tr = random.Random(77)
TX, TY = TREE
# gnarled trunk: tapering segments with a slight lean towards the yard, root flares on the paving
pts = [(TX, TY, PLAT - 0.3)]
for i, (dz, dx_, dy_) in enumerate(((3.5, 0.15, -0.05), (3.5, 0.25, 0.1), (3.0, 0.3, 0.2), (3.0, 0.2, 0.3), (2.5, 0.1, 0.3))):
    p = pts[-1]
    pts.append((p[0] + dx_ + tr.uniform(-0.15, 0.15), p[1] + dy_, p[2] + dz))
rads = [1.55, 1.3, 1.15, 1.0, 0.85, 0.7]
for i in range(len(pts) - 1):
    seg_between(pts[i], pts[i + 1], rads[i], 'Bark' if i % 2 == 0 else 'BarkD', segs=9, r2=rads[i + 1], caps=False)
    # bark ridges: thin darker strips on the trunk
    for k in range(2):
        a = tr.uniform(0, 6.28)
        r_ = (rads[i] + rads[i + 1]) / 2
        p0 = Vector(pts[i]) + Vector((math.cos(a) * rads[i] * 0.97, math.sin(a) * rads[i] * 0.97, 0.2))
        p1 = Vector(pts[i + 1]) + Vector((math.cos(a + 0.3) * rads[i + 1] * 0.97, math.sin(a + 0.3) * rads[i + 1] * 0.97, -0.2))
        beam3(tuple(p0), tuple(p1), 0.22, 0.22, 'BarkD')
for k in range(6):
    a = k * 1.05 + tr.uniform(-0.2, 0.2)
    p0 = (TX + math.cos(a) * 0.8, TY + math.sin(a) * 0.8, PLAT + 1.6)
    p1 = (TX + math.cos(a) * 2.6, TY + math.sin(a) * 2.6, PLAT - 0.2)
    seg_between(p0, p1, 0.6, 'Bark', segs=5, r2=0.2, caps=False)
# stone ring round the roots (a low seat)
for k in range(9):
    a = k * 2 * math.pi / 9
    if 4.2 < a < 5.3:   # gap on the door side path
        continue
    cbox((1.4, 0.7, 0.6), (TX + math.cos(a) * 3.1, TY + math.sin(a) * 3.1, PLAT + 0.3), ('StoneM', 'StoneD')[k % 2],
         rot=(0, 0, a + math.pi / 2), drop=('-z',))
TOP = pts[-1]
# limbs: from the upper trunk out and up; tiers of flat leaf clumps hang down from each limb (v02)
CROWN = (TX + 0.4, TY + 2.5, 27.0)
ROOF_X0, ROOF_X1, ROOF_Y0, ROOF_Y1 = CX - JX - 0.9, CX + JX + 0.9, CY - JF - 1.8, CY + HY + 1.8
ROOF_RIDGE = Z2 + (HY + JF) / 2 * math.tan(math.radians(53)) + 0.6
ROOF_YC = (CY - JF + CY + HY) / 2


def roof_z(x, y):
    """Top of the house roof under (x, y), or -inf off the roof (keeps the crown out of the slates)."""
    if ROOF_X0 - 0.8 < x < ROOF_X1 + 0.8 and ROOF_Y0 - 0.8 < y < ROOF_Y1 + 0.8:
        return ROOF_RIDGE - abs(y - ROOF_YC) * math.tan(math.radians(53))
    return -1e9


def leaf_mass(c, sx, sy, sz, m, seed):
    """A thick leaf mass (~sx x sy x sz): jittered low-poly ellipsoid, slightly flattened underside (80 tris)."""
    r = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        v.co *= 1.0 + r.uniform(-0.12, 0.12)
        if v.co.z < -0.45:
            v.co.z = -0.45 + (v.co.z + 0.45) * 0.75
    xform(bm, c, (r.uniform(-0.1, 0.1), r.uniform(-0.1, 0.1), r.uniform(0, 6.28)), (sx / 2, sy / 2, sz / 2))
    return link(bm, m)


def mint_leaf(c, s, seed):
    return tuft(c, s, 'Mint', seed)


limbs = []          # (base, end, outward unit dir)
for k in range(8):
    a = k * 2 * math.pi / 8 + 0.3 + tr.uniform(-0.15, 0.15)
    base = pts[3 + (k % 3)]
    reach = tr.uniform(7.5, 9.8)
    ex, ey = base[0] + math.cos(a) * reach, base[1] + math.sin(a) * reach * 0.9
    ez = max(23.5 + tr.uniform(-1.0, 1.0), roof_z(ex, ey) + 3.2)   # v03: limb tips end inside the leaf masses
    mid = (base[0] + math.cos(a) * reach * 0.45, base[1] + math.sin(a) * reach * 0.4, base[2] + (ez - base[2]) * 0.55)
    seg_between(base, mid, 0.6, 'Bark', segs=6, r2=0.42, caps=False)
    seg_between(mid, (ex, ey, ez), 0.42, 'BarkD', segs=5, r2=0.16, caps=False)
    limbs.append((mid, (ex, ey, ez), (math.cos(a), math.sin(a))))
LEADER = (TOP[0] + 0.3, TOP[1] + 0.8, TOP[2] + 9.5)
seg_between(TOP, LEADER, 0.7, 'Bark', segs=6, r2=0.25, caps=False)

# crown (v03): 9 big, thick leaf masses overlapping into one canopy (no sky between them), two silver-greens;
# each mass = a body plus a smaller lump on top in the other shade (light on the sunlit top)
masses = [(LEADER[0], LEADER[1] + 1.0, 31.0, 14.0, 6.5, 'LimeA')]     # the cap of the dome
for k, (mid, e, (dx, dy)) in enumerate(limbs):
    masses.append((e[0] - dx * 0.4, e[1] - dy * 0.4, e[2] + (1.6 if k % 2 else -0.6), tr.uniform(11.0, 12.5), tr.uniform(4.8, 5.6),
                   'LimeB' if k % 3 else 'LimeA'))
mint_spots = []
for i, (x, y, z, w, h, m) in enumerate(masses):
    # keep the underside clear of the roof slates
    rz = max(roof_z(x + ox * w * 0.4, y + oy * w * 0.4) for ox, oy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
    z = max(z, rz + h * 0.4 + 0.6)
    d = w * tr.uniform(0.85, 1.0)
    leaf_mass((x, y, z), w, d, h, m, 300 + i)
    other = 'LimeA' if m == 'LimeB' else 'LimeB'
    ang = tr.uniform(0, 6.28)
    leaf_mass((x + math.cos(ang) * w * 0.18, y + math.sin(ang) * w * 0.18, z + h * 0.38), w * 0.6, d * 0.6, h * 0.65,
              other, 340 + i)
    mint_spots.append((x, y, z, w, d, h))

glow_pts = []
for i in range(25):    # small glowing mint leaves on the rims and undersides of the masses
    x, y, z, w, d, h = mint_spots[i % len(mint_spots)]
    a = tr.uniform(0, 6.28)
    el = tr.uniform(-0.55, 0.15)
    ce = math.cos(el)
    p = (x + math.cos(a) * w * 0.5 * ce * 1.04, y + math.sin(a) * d * 0.5 * ce * 1.04, z + math.sin(el) * h * 0.5)
    mint_leaf(p, tr.uniform(0.35, 0.55), 900 + i)
    glow_pts.append(p)


_sec('canvas awning, cots, cauldron, crates')
# ---------------------------------------------------------------- canvas awning in the yard
AX0, AX1, AY0, AY1 = 5.0, 18.6, 2.5, 14.5
AZF, AZB = YARD + 7.0, YARD + 8.8
ax_posts = (AX0, (AX0 + AX1) / 2, AX1)


def az(y):
    return AZF + (AZB - AZF) * (y - AY0) / (AY1 - AY0)


for x in ax_posts:
    for y in (AY0, AY1):
        bb(x - 0.28, x + 0.28, y - 0.28, y + 0.28, YARD, az(y) - 0.1, 'Wood', bevel=0.05)
        bb(x - 0.42, x + 0.42, y - 0.42, y + 0.42, YARD, YARD + 0.3, 'StoneD')
    beam3((x, AY0, az(AY0) - 0.1), (x, AY1, az(AY1) - 0.1), 0.3, 0.35, 'WoodD')      # rafters
for y in (AY0, AY1):
    bb(AX0 - 0.3, AX1 + 0.3, y - 0.22, y + 0.22, az(y) - 0.55, az(y) - 0.1, 'WoodD')
# plank floor under the awning (v03): ~1 stud boards in three shades with dark gaps between them, joints staggered,
# a dark underlay shows through the gaps; darker worn / spilled patches by the cots and on the side of the cauldron
fr = random.Random(57)
FLX0, FLX1, FLY0, FLY1 = 4.8, 18.8, 2.3, 14.7
FLZ = YARD + 0.1
quad([(FLX0, FLY0, YARD - 0.06), (FLX1, FLY0, YARD - 0.06), (FLX1, FLY1, YARD - 0.06), (FLX0, FLY1, YARD - 0.06)], 'Soot')
nb = 12
for i in range(nb):
    y0 = FLY0 + (FLY1 - FLY0) * i / nb + 0.05
    y1 = FLY0 + (FLY1 - FLY0) * (i + 1) / nb - 0.05
    j0 = fr.uniform(7.5, 10.5)
    cuts = [FLX0, j0, FLX1] if i % 2 else [FLX0, j0 + fr.uniform(3.5, 5.0), FLX1]
    if i % 4 == 1:
        cuts.insert(2, cuts[1] + fr.uniform(2.5, 3.5))
    for a_, b_ in zip(cuts, cuts[1:]):
        mm = ('PlankA', 'PlankB', 'PlankC')[fr.randrange(3)]
        bb(a_ + 0.04, b_ - 0.04, y0, y1, YARD - 0.1, FLZ + fr.uniform(-0.03, 0.03), mm, drop=('-z',))


def stain(cx, cy, rx, ry, seed, z=FLZ + 0.045, n=7):
    """Irregular flat dark patch (worn boards, spilled brew, soot)."""
    r = random.Random(seed)
    bm = bmesh.new()
    c0 = bm.verts.new((cx, cy, z))
    rim = []
    for k in range(n):
        a = 2 * math.pi * k / n + r.uniform(-0.25, 0.25)
        q = r.uniform(0.6, 1.1)
        rim.append(bm.verts.new((cx + math.cos(a) * rx * q, cy + math.sin(a) * ry * q, z)))
    for k in range(n):
        bm.faces.new((c0, rim[k], rim[(k + 1) % n]))
    return link(bm, 'Stain')


# canvas: sagging sheet between the rafters (3 bays x 6 rows), stained near the edges
ny = 6
for bi, (xa, xb) in enumerate(zip(ax_posts, ax_posts[1:])):
    bm = bmesh.new()
    nx = 4
    grid = []
    for j in range(ny + 1):
        y = AY0 - 0.6 + (AY1 - AY0 + 0.9) * j / ny
        row = []
        for i in range(nx + 1):
            x = xa + (xb - xa) * i / nx
            sag = 0.55 * math.sin(math.pi * i / nx) * (0.35 + 0.65 * math.sin(math.pi * min(1, max(0, (y - AY0 + 0.6) / (AY1 - AY0 + 0.9)))))
            row.append(bm.verts.new((x, y, az(min(max(y, AY0 - 0.6), AY1 + 0.3)) + 0.05 - sag)))
        grid.append(row)
    gco = [[v.co.copy() for v in row] for row in grid]
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    link(bm, 'Canvas' if bi % 2 == 0 else 'CanvasD')
    bm = bmesh.new()
    for j in range(ny):
        for i in range(nx):
            vs = [gco[j][i], gco[j][i + 1], gco[j + 1][i + 1], gco[j + 1][i]]
            bm.faces.new([bm.verts.new(v - Vector((0, 0, 0.04))) for v in reversed(vs)])
    link(bm, 'Canvas' if bi % 2 == 0 else 'CanvasD')
# scalloped valance on the street side
for i in range(14):
    x0 = AX0 + (AX1 - AX0) * i / 14
    x1 = AX0 + (AX1 - AX0) * (i + 1) / 14
    prism([(x0, 0.0), (x1, 0.0), ((x0 + x1) / 2, -0.75)], 0.06, (0, AY0 - 0.62, az(AY0 - 0.6) + 0.05), 
          'CanvasD' if i % 2 else 'Canvas')
# guy ropes from the front posts to stakes
for x in (AX0, AX1):
    sx = -1 if x == AX0 else 1
    seg_between((x, AY0, az(AY0) - 0.3), (x + sx * 1.8, AY0 - 2.6, YARD + 0.2), 0.05, 'Rope', segs=3, caps=False)
    cbox((0.18, 0.18, 0.7), (x + sx * 1.8, AY0 - 2.6, YARD + 0.2), 'WoodL')
# herbs drying on a pole under the awning front
cbox((AX1 - AX0 - 0.6, 0.1, 0.1), ((AX0 + AX1) / 2, AY0 + 0.9, az(AY0 + 0.9) - 0.75), 'WoodD')
for i in range(9):
    x = AX0 + 0.8 + i * (AX1 - AX0 - 1.6) / 8
    herb_bunch(x, AY0 + 0.9, az(AY0 + 0.9) - 0.8, 400 + i)
hang_lantern((AX0 + AX1) / 2, (AY0 + AY1) / 2 + 1.0, az((AY0 + AY1) / 2 + 1.0) - 0.4, drop_=1.4)
AWN_LIGHT = lantern_spots[-1]


def grid_sheet(P, us, vs, zf, m):
    """Single-sided sheet over a (u, v) grid in cot space; zf(u, v) gives the height."""
    bm = bmesh.new()
    vv = [[bm.verts.new(P(u, v, zf(u, v))) for v in vs] for u in us]
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            bm.faces.new((vv[i][j], vv[i + 1][j], vv[i + 1][j + 1], vv[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:          # face up
        if f.normal.z < 0:
            f.normal_flip()
    return link(bm, m)


def cot(x, y, yaw, blanket, seed, fold=True):
    """Field cot: rail frame on four straight legs, a canvas sling sagging between the rails and wrapping over them,
    a blanket following the sag with a draped side, a fold across it and a turned-down linen edge, a pillow."""
    r = random.Random(seed)
    Lc, Wc, Hc = 6.2, 2.4, 1.7
    c, s = math.cos(yaw), math.sin(yaw)

    def P(u, v, z):
        return (x + u * c - v * s, y + u * s + v * c, z)

    top = YARD + Hc
    for su in (-1, 1):            # legs (slightly splayed) and end rails; at the head the legs run up into posts
        for sv in (-1, 1):
            if su > 0:
                beam3(P(Lc / 2 - 0.2, sv * (Wc / 2 + 0.08), YARD), P(Lc / 2 - 0.3, sv * (Wc / 2 + 0.02), top + 1.05),
                      0.26, 0.26, 'Wood')
                cbox((0.34, 0.34, 0.12), P(Lc / 2 - 0.3, sv * (Wc / 2 + 0.02), top + 1.1), 'WoodL', rot=(0, 0, yaw))
            else:
                beam3(P(-Lc / 2 + 0.35, sv * (Wc / 2 - 0.05), top), P(-Lc / 2 + 0.2, sv * (Wc / 2 + 0.08), YARD),
                      0.22, 0.22, 'Wood')
        beam3(P(su * (Lc / 2 - 0.35), -Wc / 2, top - 0.75), P(su * (Lc / 2 - 0.35), Wc / 2, top - 0.75), 0.16, 0.16,
              'Wood')
        beam3(P(su * (Lc / 2 - 0.1), -Wc / 2 - 0.1, top), P(su * (Lc / 2 - 0.1), Wc / 2 + 0.1, top), 0.2, 0.2,
              'WoodL')
    # headboard 0.8 above the bed, arched top board between the posts, a darker rail across its foot
    hw = Wc / 2 - 0.08
    prism([(-hw, 0.0), (hw, 0.0), (hw, 0.6), (hw * 0.45, 0.82), (-hw * 0.45, 0.82), (-hw, 0.6)], 0.16,
          P(Lc / 2 - 0.3, 0, top + 0.02), 'Furn', rot=(0, 0, yaw + math.pi / 2))
    beam3(P(Lc / 2 - 0.3, -Wc / 2, top + 0.12), P(Lc / 2 - 0.3, Wc / 2, top + 0.12), 0.22, 0.2, 'WoodD')
    for sv in (-1, 1):            # side rails, ends proud of the frame
        beam3(P(-Lc / 2 - 0.15, sv * Wc / 2, top), P(Lc / 2 + 0.15, sv * Wc / 2, top), 0.24, 0.24, 'WoodL')
    # canvas sling: sags in the middle, wraps over the rails and hangs a little outside
    us = [-Lc / 2 + 0.1, -Lc / 4, 0.0, Lc / 4, Lc / 2 - 0.1]
    vs = [-Wc / 2 - 0.2, -Wc / 2 + 0.05, -Wc / 4, Wc / 4, Wc / 2 - 0.05, Wc / 2 + 0.2]

    def sling(u, v):
        if abs(v) > Wc / 2:
            return top - 0.12
        t = 1 - (2 * v / Wc) ** 2
        e = 1 - (2 * u / Lc) ** 4
        return top + 0.13 - 0.32 * t * e

    grid_sheet(P, us, vs, sling, 'CanvasD')
    # blanket: follows the sling, hangs over one side (with an uneven hem), a fold ridge across, linen turn-down
    bl0, bl1 = -Lc / 2 + 0.25, Lc / 2 - 1.75
    bus = [bl0, bl0 + (bl1 - bl0) * 0.33, bl0 + (bl1 - bl0) * 0.66, bl1]
    bvs = [-Wc / 2 - 0.12, -Wc / 4, Wc / 4, Wc / 2 + 0.12]
    grid_sheet(P, bus, bvs, lambda u, v: sling(u, max(min(v, Wc / 2 - 0.06), -Wc / 2 + 0.06)) + 0.14, blanket)
    r.random()
    side = -1 if seed % 3 == 1 else 1     # the two outer cots show their draped side to the yard front
    bm = bmesh.new()             # draped side: hangs 0.3-0.5 past the rail, the hem broken into a zigzag
    hus = [bl0 + (bl1 - bl0) * k / 6 for k in range(7)]
    a = [bm.verts.new(P(u, side * (Wc / 2 + 0.12), top + 0.06)) for u in hus]
    b = [bm.verts.new(P(u, side * (Wc / 2 + 0.2 + 0.05 * (k % 2)),
                        top - (0.5 if k % 2 else 0.3) + r.uniform(-0.03, 0.03))) for k, u in enumerate(hus)]
    bus = hus
    for k in range(len(bus) - 1):
        bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]) if side > 0 else (a[k + 1], a[k], b[k], b[k + 1]))
    link(bm, blanket)
    uf = bl0 + (bl1 - bl0) * r.uniform(0.35, 0.55)          # fold ridge across the blanket
    zf = sling(uf, 0) + 0.14
    prism([(-0.35, 0.0), (0.0, 0.3), (0.35, 0.0)], Wc + 0.1, P(uf, 0, zf), blanket, rot=(0, 0, yaw + math.pi / 2))
    if fold:   # turned-down edge in linen at the head end of the blanket
        cbox((0.6, Wc + 0.28, 0.16), P(bl1 - 0.2, 0, sling(bl1, 0) + 0.3), 'Linen', rot=(0, 0.08, yaw))
    pz = sling(Lc / 2 - 0.95, 0) + 0.3     # pillow: puffed in the middle, thin at the corners (8 tris)
    bm = bmesh.new()
    cs = [bm.verts.new(P(Lc / 2 - 0.95 + du, dv, pz + (0.1 if du > 0 else -0.04)))
          for du, dv in ((-0.6, -0.85), (0.6, -0.85), (0.6, 0.85), (-0.6, 0.85))]
    tp = bm.verts.new(P(Lc / 2 - 1.0, r.uniform(-0.1, 0.1), pz + 0.32))
    bt = bm.verts.new(P(Lc / 2 - 0.95, 0, pz - 0.14))
    for k in range(4):
        bm.faces.new((cs[k], cs[(k + 1) % 4], tp))
        bm.faces.new((cs[(k + 1) % 4], cs[k], bt))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    link(bm, 'Linen')
    if r.random() < 0.7:     # a bandage roll on the blanket
        cyl(0.2, 0.55, P(r.uniform(-1.6, -0.2), r.uniform(-0.4, 0.4), sling(-0.8, 0) + 0.45), 'Linen', segs=5,
            rot=(math.pi / 2, 0, yaw + r.uniform(-0.5, 0.5)))


COTS = ((7.8, 9.4, math.pi / 2 + 0.04, 'BlanketA'), (11.8, 9.0, math.pi / 2 - 0.03, 'BlanketB'),
        (15.8, 9.3, math.pi / 2 + 0.02, 'BlanketA'))
for i, (x, y, yaw, bl) in enumerate(COTS):
    cot(x, y, yaw, bl, 500 + i, fold=(i != 1))
# three-legged stool with a copper wash basin and a towel at the foot of the middle cot, a log stool between cots
SX, SY = 11.9, 5.3
for k in range(3):
    a = k * 2 * math.pi / 3 + 0.4
    beam3((SX + math.cos(a) * 0.62, SY + math.sin(a) * 0.62, YARD + 0.05), (SX + math.cos(a) * 0.32,
          SY + math.sin(a) * 0.32, YARD + 1.25), 0.16, 0.16, 'Wood')
cyl(0.72, 0.18, (SX, SY, YARD + 1.22), 'Furn', segs=7)
cyl(0.38, 0.42, (SX, SY, YARD + 1.4), 'Copper', segs=8, r2=0.66, caps=False)
cyl(0.6, 0.02, (SX, SY, YARD + 1.68), 'Water', segs=8)
torus(0.66, 0.05, (SX, SY, YARD + 1.82), 'Copper', seg=8, ring=3)
bm = bmesh.new()       # towel hanging over the basin rim
tv = [bm.verts.new(v) for v in ((SX - 0.25, SY - 0.62, YARD + 1.86), (SX + 0.25, SY - 0.62, YARD + 1.86),
                                (SX + 0.3, SY - 0.78, YARD + 1.15), (SX - 0.22, SY - 0.74, YARD + 1.05))]
bm.faces.new(tv)
bm.faces.new([bm.verts.new(v.co + Vector((0, -0.03, 0))) for v in reversed(tv)])
link(bm, 'Linen')
cyl(0.6, 1.4, (9.8, 6.4, YARD), 'Wood', segs=6)
# darker patches: worn boards by the cots and the stool, spilled brew on the side of the cauldron
for i, (sx_, sy_, rx, ry) in enumerate(((7.8, 6.2, 1.1, 0.7), (11.8, 6.0, 1.3, 0.8), (15.8, 6.4, 1.0, 0.7),
                                        (6.2, 3.3, 1.3, 0.9), (8.6, 2.9, 1.0, 0.6), (9.9, 9.0, 0.7, 1.2),
                                        (13.8, 11.6, 0.8, 1.0))):
    stain(sx_, sy_, rx, ry, 700 + i)
stain(7.4, -2.2, 2.4, 2.1, 720, z=YARD + 0.05, n=8)   # soot and spills round the fire pit (yard earth)

# shelf of jars and bottles along the back of the awning
for x in (AX0 + 1.4, AX0 + 6.2, AX1 - 1.4):
    bb(x - 0.2, x + 0.2, AY1 - 0.9, AY1 - 0.5, YARD, YARD + 5.2, 'Wood')
sr = random.Random(41)
for z in (YARD + 1.5, YARD + 3.0, YARD + 4.5):
    bb(AX0 + 1.0, AX1 - 1.0, AY1 - 1.2, AY1 - 0.3, z - 0.15, z, 'WoodL')
    x = AX0 + 1.4
    while x < AX1 - 1.5:
        if sr.random() < 0.75:
            if sr.random() < 0.5:
                hh = sr.uniform(0.6, 1.0)
                cyl(0.28, hh, (x, AY1 - 0.75, z), 'Jar', segs=5, caps=True, bottom=False)
                cyl(0.3, 0.12, (x, AY1 - 0.75, z + hh), 'Linen', segs=5)
            else:
                hh = sr.uniform(0.7, 1.1)
                cyl(0.2, hh, (x, AY1 - 0.75, z), 'Vial', segs=4, caps=True, bottom=False)
                cyl(0.09, 0.12, (x, AY1 - 0.75, z + hh + 0.3), 'WoodL', segs=4)
        x += sr.uniform(0.7, 1.0)
# (v03: the herb bundles on the back rafter went to pay for the crown and the cot heads)


def crate(x, y, z, w, d, h, yaw, seed, content=None):
    r = random.Random(seed)
    cbox((w, d, h), (x, y, z + h / 2), 'Furn', rot=(0, 0, yaw), drop=('+z',) if content else ())
    c, s = math.cos(yaw), math.sin(yaw)
    for su in (-1, 1):   # corner battens and a plank band
        for sv in (-1, 1):
            cbox((0.2, 0.2, h + 0.02), (x + su * (w / 2 - 0.05) * c - sv * (d / 2 - 0.05) * s,
                                         y + su * (w / 2 - 0.05) * s + sv * (d / 2 - 0.05) * c, z + h / 2), 'WoodD',
                 rot=(0, 0, yaw))
    cbox((w + 0.04, d + 0.04, 0.18), (x, y, z + h * 0.5), 'WoodD', rot=(0, 0, yaw))
    if content == 'bandage':
        bot = z + h - 0.35
        cbox((w - 0.1, d - 0.1, 0.05), (x, y, bot - 0.1), 'Void', rot=(0, 0, yaw))
        for i in range(5):
            u = (i - 2) * (w - 0.5) / 4
            cyl(0.24, d - 0.3, (x + u * c, y + u * s, bot + 0.1), 'Linen', segs=5, rot=(math.pi / 2, 0, yaw))
        cyl(0.22, 0.9, (x + 0.2, y, z + h + 0.1), 'Linen', segs=5, rot=(math.pi / 2, 0, yaw + 0.9))
    elif content == 'vials':
        bot = z + h - 0.5
        cbox((w - 0.1, d - 0.1, 0.05), (x, y, bot), 'Void', rot=(0, 0, yaw))
        for i in range(3):
            for j in range(2):
                u, v = (i - 1) * (w - 0.6) / 2, (j - 0.5) * (d - 0.6)
                px, py = x + u * c - v * s, y + u * s + v * c
                cyl(0.17, 0.75, (px, py, bot), 'Vial', segs=5, caps=True, bottom=False)
                cyl(0.08, 0.14, (px, py, bot + 0.75), 'WoodL', segs=4)


crate(17.2, 4.6, YARD, 2.0, 1.6, 1.4, 0.1, 1, 'bandage')
crate(17.4, 6.7, YARD, 1.8, 1.6, 1.2, -0.12, 2, 'vials')
crate(17.3, 5.6, YARD + 1.4, 1.6, 1.4, 1.0, 0.25, 3, 'vials')
crate(6.4, 4.2, YARD, 1.8, 1.4, 1.3, 0.3, 4, 'bandage')
# work table at the front of the awning: mortar and pestle, scales, a basket of herbs
bb(12.8, 16.6, 3.0, 4.4, YARD + 2.3, YARD + 2.55, 'WoodL')
for (x, y) in ((13.0, 3.2), (16.4, 3.2), (13.0, 4.2), (16.4, 4.2)):
    bb(x - 0.12, x + 0.12, y - 0.12, y + 0.12, YARD, YARD + 2.3, 'Wood')
cyl(0.4, 0.45, (13.7, 3.7, YARD + 2.55), 'StoneL', segs=8, r2=0.5)
seg_between((13.7, 3.7, YARD + 2.8), (13.95, 3.5, YARD + 3.6), 0.08, 'StoneD', segs=4)
cyl(0.65, 0.4, (15.5, 3.7, YARD + 2.55), 'Furn', segs=8, r2=0.8, caps=True)
for i in range(4):
    ico(0.3, (15.3 + (i % 2) * 0.4, 3.5 + (i // 2) * 0.4, YARD + 3.0), ('HerbG', 'HerbS')[i % 2], sub=0)
cyl(0.18, 0.5, (14.6, 3.4, YARD + 2.55), 'Vial', segs=5, caps=True, bottom=False)


_sec('cauldron, well, banner, beds, lanterns, rocks')
# ---------------------------------------------------------------- herb cauldron on a tripod over a small fire
KX, KY = 7.4, -2.2
for k in range(7):   # fire pit stone ring
    a = k * 2 * math.pi / 7
    ico(0.45, (KX + math.cos(a) * 1.6, KY + math.sin(a) * 1.6, YARD + 0.2), ('StoneD', 'StoneM')[k % 2], sub=0,
        scale=(1.3, 1.0, 0.8))
for k in range(4):   # logs
    a = k * math.pi / 2 + 0.4
    seg_between((KX + math.cos(a) * 1.2, KY + math.sin(a) * 1.2, YARD + 0.15), (KX + math.cos(a) * 0.2,
                KY + math.sin(a) * 0.2, YARD + 0.5), 0.17, 'WoodD', segs=5)
ico(0.55, (KX, KY, YARD + 0.3), 'Ember', sub=0, scale=(1.4, 1.4, 0.5))
cyl(0.35, 0.8, (KX, KY, YARD + 0.35), 'Ember', segs=5, r2=0.0)
cyl(0.16, 0.45, (KX + 0.1, KY, YARD + 0.4), 'Core', segs=4, r2=0.0)
for k in range(3):   # tripod
    a = k * 2 * math.pi / 3 + 0.3
    seg_between((KX + math.cos(a) * 2.2, KY + math.sin(a) * 2.2, YARD), (KX, KY, YARD + 4.6), 0.12, 'Metal', segs=4)
cbox((0.06, 0.06, 1.2), (KX, KY, YARD + 4.0), 'Metal')
KZ = YARD + 1.3
cyl(0.9, 0.5, (KX, KY, KZ), 'Copper', segs=10, r2=1.35)
cyl(1.35, 0.9, (KX, KY, KZ + 0.5), 'Copper', segs=10, r2=1.3, caps=False)
torus(1.32, 0.1, (KX, KY, KZ + 1.4), 'Metal', seg=10, ring=4)
cyl(1.25, 0.05, (KX, KY, KZ + 1.25), 'Brew', segs=10)
for k in range(5):   # herbs floating in the brew
    a = k * 1.3
    cbox((0.5, 0.15, 0.06), (KX + math.cos(a) * 0.6, KY + math.sin(a) * 0.6, KZ + 1.32), ('HerbG', 'HerbD')[k % 2],
         rot=(0, 0, a))
torus(0.5, 0.04, (KX, KY, KZ + 2.0), 'Metal', seg=6, ring=3, rot=(math.pi / 2, 0, 0))   # bail handle
seg_between((KX - 0.4, KY - 0.4, KZ + 1.3), (KX + 1.4, KY - 1.3, KZ + 2.6), 0.07, 'WoodL', segs=4)   # ladle
# basket of cut herbs and a bench by the fire
cyl(0.7, 0.6, (KX + 2.6, KY + 1.4, YARD), 'Furn', segs=7, r2=0.85)
for i in range(4):
    ico(0.35, (KX + 2.4 + (i % 2) * 0.5, KY + 1.2 + (i // 2) * 0.4, YARD + 0.75), ('HerbG', 'HerbS')[i % 2], sub=0)
bb(KX - 3.2, KX - 2.4, KY - 1.6, KY + 1.6, YARD, YARD + 1.4, 'WoodL')
FIRE_LIGHT = (KX + 0.4, KY - 2.0, YARD + 1.1)   # beside the pit, below the cauldron rim

# ---------------------------------------------------------------- well with a windlass (upper terrace, front west)
WX, WY = -15.0, -4.5
cyl(2.0, 2.4, (WX, WY, PLAT), 'StoneM', segs=12, caps=False)
for i in range(12):   # stone courses as proud blocks
    a = i * 2 * math.pi / 12 + (0.26 if i % 2 else 0)
    for zr in (0.3, 1.5):
        cbox((1.0, 0.25, 0.9), (WX + math.cos(a + (0.26 if zr > 1 else 0)) * 2.05, WY + math.sin(a + (0.26 if zr > 1 else 0)) * 2.05,
                                PLAT + zr + 0.45), ('StoneM', 'StoneD', 'StoneL')[(i + int(zr)) % 3],
             rot=(0, 0, a + (0.26 if zr > 1 else 0) + math.pi / 2), drop=('-z',))
torus(1.85, 0.32, (WX, WY, PLAT + 2.45), 'StoneL', seg=12, ring=4)
cyl(1.6, 0.05, (WX, WY, PLAT + 1.5), 'Water', segs=12)
cyl(1.62, 0.95, (WX, WY, PLAT + 1.5), 'Mortar', segs=12, caps=False)
for sx in (-1, 1):
    bb(WX + sx * 2.35 - 0.25, WX + sx * 2.35 + 0.25, WY - 0.25, WY + 0.25, PLAT, PLAT + 6.0, 'Wood', bevel=0.05)
cyl(0.32, 4.5, (WX - 2.25, WY, PLAT + 4.3), 'WoodL', segs=8, rot=(0, math.pi / 2, 0))
for k in range(4):
    a = k * math.pi / 4
    cyl(0.36, 0.25, (WX - 1.6 + k * 1.05, WY, PLAT + 4.3), 'Rope', segs=8, rot=(0, math.pi / 2, 0))
beam3((WX + 2.5, WY, PLAT + 4.3), (WX + 3.0, WY, PLAT + 4.3), 0.15, 0.15, 'Metal')     # crank
beam3((WX + 3.0, WY, PLAT + 4.3), (WX + 3.0, WY - 1.0, PLAT + 3.8), 0.15, 0.15, 'Metal')
beam3((WX + 3.0, WY - 1.0, PLAT + 3.8), (WX + 3.4, WY - 1.0, PLAT + 3.8), 0.18, 0.18, 'WoodL')
cbox((0.06, 0.06, 1.6), (WX + 0.3, WY + 0.32, PLAT + 3.5), 'Rope')
cyl(0.45, 0.65, (WX + 0.3, WY + 0.32, PLAT + 2.1), 'Furn', segs=7, r2=0.52)
torus(0.5, 0.04, (WX + 0.3, WY + 0.32, PLAT + 2.75), 'Metal', seg=6, ring=3)
wang = math.radians(42)
for sy in (-1, 1):   # little gable roof over the windlass
    cbox((5.8, 2.1, 0.22), (WX, WY + sy * 0.75, PLAT + 6.6), 'Roof', rot=(-sy * wang, 0, 0))
    for i in range(2):
        cbox((5.85, 0.1, 0.1), (WX, WY + sy * (0.4 + i * 0.7), PLAT + 7.0 - i * 0.6 + 0.12), 'RoofStrip',
             rot=(-sy * wang, 0, 0))
bb(WX - 3.0, WX + 3.0, WY - 0.15, WY + 0.15, PLAT + 7.2, PLAT + 7.5, 'Wood')
bb(WX - 2.6, WX + 2.6, WY - 0.2, WY + 0.2, PLAT + 5.8, PLAT + 6.1, 'Wood')
cyl(0.5, 0.7, (WX + 2.4, WY - 2.3, PLAT), 'Furn', segs=7, r2=0.55)                # bucket on the ground

# ---------------------------------------------------------------- herb beds on the terrace (west of the door)
for (x0, x1, y0, y1) in ((-21.0, -17.0, -8.6, -7.0), (-21.5, -17.5, 0.0, 2.6), (-12.0, -8.4, -8.6, -7.2)):
    bb(x0, x1, y0, y1, PLAT, PLAT + 0.8, 'Furn', drop=('-z', '+z'))
    bb(x0 + 0.15, x1 - 0.15, y0 + 0.15, y1 - 0.15, PLAT, PLAT + 0.7, 'Earth', drop=('-z',))
    br = random.Random(int(x0 * 10 + y0))
    for i in range(int((x1 - x0) / 0.8)):
        ico(br.uniform(0.32, 0.48), (x0 + 0.5 + i * 0.8, (y0 + y1) / 2 + br.uniform(-0.3, 0.3), PLAT + 0.9),
            ('HerbG', 'HerbS', 'Leaf')[i % 3], sub=0, scale=(1.0, 1.0, 1.3))
        if i % 3 == 1:
            ico(0.16, (x0 + 0.5 + i * 0.8, (y0 + y1) / 2, PLAT + 1.35), 'FlowerY', sub=0)

# ---------------------------------------------------------------- banner: silver leaf in an open palm (top of stairs)
BX, BY = STX1 + 1.4, YF + 0.9
bb(BX - 0.3, BX + 0.3, BY - 0.3, BY + 0.3, YARD, YARD + 13.0, 'Wood', bevel=0.05)
bb(BX - 0.55, BX + 0.55, BY - 0.55, BY + 0.55, YARD, YARD + 0.6, 'StoneD')
cyl(0.32, 0.5, (BX, BY, YARD + 13.0), 'Silver', segs=6, r2=0.0)
ARM = YARD + 12.2
bb(BX - 0.15, BX + 5.8, BY - 0.15, BY + 0.15, ARM - 0.3, ARM, 'Wood')
beam3((BX, BY, ARM - 2.0), (BX + 1.6, BY, ARM - 0.25), 0.2, 0.2, 'Wood')
FW, FH = 3.6, 6.8
fx = BX + 0.8 + FW / 2
for i in range(3):   # banner cloth in three slightly offset strips (it hangs, not a flat plate)
    xa = fx - FW / 2 + i * FW / 3
    cbox((FW / 3 + 0.02, 0.12, FH), (xa + FW / 6, BY + (0.05 if i == 1 else 0.0), ARM - 0.35 - FH / 2), 'Cloth')
prism([(fx - FW / 2, 0), (fx + FW / 2, 0), (fx + FW / 2, -0.9), (fx, -0.1), (fx - FW / 2, -0.9)], 0.12,
      (0, BY, ARM - 0.35 - FH), 'Cloth')   # swallowtail
for sgn in (-1, 1):   # emblem on both faces
    ey = BY + sgn * 0.12
    ez = ARM - 0.35 - FH * 0.55
    # open palm (cream): palm block + four fingers + thumb
    palm = [(-0.85, -0.9), (0.85, -0.9), (0.95, 0.35), (-0.95, 0.35)]
    prism([(fx + px, pz) for px, pz in palm], 0.06, (0, ey, ez), 'Hand')
    for i, (fx_, fl) in enumerate(((-0.7, 1.0), (-0.24, 1.25), (0.24, 1.2), (0.7, 0.95))):
        cbox((0.36, 0.06, fl), (fx + fx_, ey, ez + 0.35 + fl / 2), 'Hand', bevel=0.0)
    cbox((0.36, 0.06, 0.95), (fx - sgn * 0.0 - 1.15, ey, ez - 0.05), 'Hand', rot=(0, -0.7, 0))
    # the silver leaf lying in the palm
    leaf = [(0.0, -0.9), (0.45, -0.35), (0.55, 0.25), (0.25, 0.85), (0.0, 1.15), (-0.25, 0.85), (-0.55, 0.25),
            (-0.45, -0.35)]
    prism([(fx + px * 0.95, pz) for px, pz in leaf], 0.08, (0, ey + sgn * 0.05, ez + 0.35), 'Silver')
    cbox((0.06, 0.04, 1.6), (fx, ey + sgn * 0.1, ez + 0.4), 'Wood')                  # vein
    cbox((0.05, 0.04, 0.7), (fx, ey + sgn * 0.1, ez - 0.75), 'Wood')                 # stem
    # border trim
    cbox((FW - 0.3, 0.04, 0.14), (fx, ey, ARM - 0.75), 'Silver')
    cbox((FW - 0.3, 0.04, 0.14), (fx, ey, ARM - 0.35 - FH + 0.4), 'Silver')
hang_lantern(BX + 5.4, BY, ARM - 0.3, drop_=0.5, s=0.9)
BANNER_LIGHT = lantern_spots[-1]


def post_lantern(x, y, z, h=4.2):
    cbox((0.5, 0.5, 0.5), (x, y, z + 0.25), 'StoneD')
    cyl(0.14, h, (x, y, z + 0.5), 'Metal', segs=6)
    cbox((0.75, 0.75, 0.12), (x, y, z + h + 0.5), 'Metal')
    cbox((0.55, 0.55, 0.85), (x, y, z + h + 1.0), 'Flame')
    cyl(0.55, 0.5, (x, y, z + h + 1.45), 'Metal', segs=4, r2=0.0, rot=(0, 0, math.pi / 4))
    lantern_spots.append((x, y, z + h + 1.0))


for cxs in (STX0 - 0.5, STX1 + 0.5):
    post_lantern(cxs, ST_BOT + 0.5, zst + 0.8)
STAIR_LIGHT = (12.0, ST_BOT - 0.6, zst + 5.0)
# small lantern on the well post (Neon only)
wall_lantern(WX - 2.35, WY - 0.3, 4.4, out=(0, -1), s=0.8)

# rocks and moss on the knoll and the hill
for i, (x, y, s, sub) in enumerate(((-27.5, -4.0, 2.4, 1), (-28.0, 2.5, 1.7, 0), (-26.0, -9.5, 1.4, 0),
                                    (24.0, -6.0, 2.0, 0), (23.0, 6.0, 1.5, 0), (-12.0, 26.0, 2.3, 0),
                                    (8.0, 26.0, 1.8, 0), (25.0, 20.0, 2.0, 0), (-3.0, -15.0, 1.2, 0),
                                    (-18.0, -14.5, 1.5, 1), (22.0, -13.0, 1.3, 0))):
    z = g(x, y)
    ico(s, (x, y, z + s * 0.25), 'Rock', sub=sub, scale=(1.2, 1.0, 0.7), jitter=0.25, seed=40 + i)
    if sub:
        ico(s * 0.6, (x + 0.2, y + 0.1, z + s * 0.7), 'Moss', sub=0, scale=(1.3, 1.1, 0.4), jitter=0.2, seed=60 + i)

MIRELA = (DOOR_X, DY - 1.1, PLAT)       # feet; faces -Y (the street / yard steps)


# ---------------------------------------------------------------- join and export
bpy.context.view_layer.update()
finals = []
groups = {}
for m, objs in parts.items():
    if objs:
        groups.setdefault(MESH[m], []).extend((o, m) for o in objs)
for name, items in groups.items():
    objs = [o for o, _ in items]
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    keep = o.data.materials[0]
    o.data.materials.clear()
    o.data.materials.append(keep)
    for p in o.data.polygons:
        p.use_smooth = False
        p.material_index = 0
    finals.append(o)

tris = 0
for o in sorted(finals, key=lambda o: o.name):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    tris += n
    print('%-34s %6d tris' % (o.name, n))
print('MESHES', len(finals), 'TOTAL TRIS', tris)
for (a, ta), (b, tb) in zip(_SEC, _SEC[1:]):
    print('SECTION %-50s %6d' % (a, tb - ta))
print('SECTION %-50s %6d' % (_SEC[-1][0], tris - _SEC[-1][1]))
lo = [min(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
hi = [max(v.co[i] for o in finals for v in o.data.vertices) for i in range(3)]
print('BOUNDS', [round(x, 1) for x in lo], [round(x, 1) for x in hi])

for o in bpy.data.objects:
    o.select_set(o in finals)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)

WARM = (1.0, 186 / 255, 110 / 255)
MINT = (191 / 255, 245 / 255, 218 / 255)
# the 6 PointLights the game places (same list as WPISY.md): (position, render watts, colour)
GAME_LIGHTS = [
    (DOOR_LIGHT, 380.0, WARM),                                         # 1 door lantern (Mirela)
    (FIRE_LIGHT, 520.0, (1.0, 150 / 255, 80 / 255)),                   # 2 cauldron fire
    (AWN_LIGHT, 520.0, WARM),                                          # 3 lantern under the awning
    ((CROWN[0], CROWN[1] - 1.0, CROWN[2] - 7.5), 420.0, MINT),         # 4 lime crown (mint, weak)
    (STAIR_LIGHT, 420.0, WARM),                                        # 5 lanterns at the street stairs
    (BANNER_LIGHT, 300.0, WARM),                                       # 6 banner lantern
]
print('GAME LIGHTS', len(GAME_LIGHTS))
for i, (p, w, c) in enumerate(GAME_LIGHTS):
    print('  light %d at (%.1f, %.1f, %.1f)' % (i + 1, *p))
print('MIRELA feet', MIRELA)


# ---------------------------------------------------------------- render (direction C: cool dusk), render-only extras
def world_gradient(world, zenith, horizon, strength):
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = 0.48
    ramp.color_ramp.elements[0].color = hexcol(horizon)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = hexcol(zenith)
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    return bg


def in_model_grid(x, y):
    return GX[0] <= x <= GX[-1] and GY[0] <= y <= GY[-1]


STREET_Y0, STREET_Y1 = -40.0, -19.0


def street_z(x):
    return g(12, ST_BOT) - 0.07 * (x - 12)


def far_h(x, y):
    """Render-only ground beyond the model: lane in front (falls gently east), rolling hills elsewhere."""
    if STREET_Y0 - 1 < y < STREET_Y1 + 0.5:
        return street_z(x) - 0.1
    h = g(x, y)
    dist = max(0.0, max(abs(x) - 30, y - 30, -30 - y))
    hill = (2.5 * math.sin(0.06 * x + 0.8) * math.cos(0.05 * y) + 1.6 * math.sin(0.11 * y + 0.3 * math.sin(0.07 * x)))
    hill *= min(1.0, dist / 12.0)
    if y < STREET_Y0:
        h = street_z(x) + 0.08 * (STREET_Y0 - y) + hill
    return h + hill


def render_extras(shot):
    rr = random.Random(5)
    mat('RHouse', '#CFC7B6', 'x', 0.95)
    mat('RTall', '#4E7040', 'x', 0.9)
    mat('RTall2', '#62844F', 'x', 0.9)
    mat('RSnow', '#DCE5F0', 'x', 0.8)
    mat('RMount', '#2C3448', 'x', 1.0)
    mat('RPine', '#203C2A', 'x', 0.9)
    mat('RSkin', '#9A9488', 'x', 0.9)
    bm = bmesh.new()
    xs = [float(v) for v in range(-160, 161, 4)]
    ys = [float(v) for v in range(-160, 161, 4)]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if all(in_model_grid(x, y) for x in (xs[i], xs[i + 1]) for y in (ys[j], ys[j + 1])):
                continue
            vs = [bm.verts.new((x, y, (g(x, y) - 0.05) if in_model_grid(x, y) else far_h(x, y)))
                  for x, y in ((xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1]))]
            bm.faces.new(vs)
    link(bm, 'Grass')
    # cobbled lane (sloping east) in front of the stairs
    bm = bmesh.new()
    for i in range(-40, 40):
        x0, x1 = i * 4.0, i * 4.0 + 4.0
        vs = [bm.verts.new((x, y, street_z(x) + 0.02)) for x, y in ((x0, STREET_Y0), (x1, STREET_Y0), (x1, STREET_Y1),
                                                                     (x0, STREET_Y1))]
        bm.faces.new(vs)
    link(bm, 'Cobble')
    bb(STX0 - 1.0, STX1 + 1.0, STREET_Y1 - 0.2, ST_BOT + 0.1, street_z(12) - 1.0, street_z(12) + 0.04, 'Cobble')
    # tall grass tufts
    bm = bmesh.new()
    bm2 = bmesh.new()
    n = 0
    while n < 5200:
        x, y = rr.uniform(-75, 75), rr.uniform(-18.5, 70)
        if in_house(x, y, 1.5) or in_plat(x, y) or in_yard(x, y) or in_stairs(x, y):
            continue
        if XW - 1.5 < x < XE + 1.5 and abs(y - YF) < 1.2:
            continue
        z = g(x, y) if in_model_grid(x, y) else far_h(x, y)
        tgt = bm if rr.random() < 0.6 else bm2
        for k in range(3):
            a = rr.uniform(0, 6.28)
            h = rr.uniform(1.0, 2.2)
            w = rr.uniform(0.12, 0.22)
            ox, oy = math.cos(a) * 0.25, math.sin(a) * 0.25
            px, py = -math.sin(a) * w, math.cos(a) * w
            v = [tgt.verts.new((x + px, y + py, z - 0.1)), tgt.verts.new((x - px, y - py, z - 0.1)),
                 tgt.verts.new((x + ox * 2.5 + rr.uniform(-0.3, 0.3), y + oy * 2.5, z + h))]
            tgt.faces.new(v)
        n += 1
    link(bm, 'RTall')
    link(bm2, 'RTall2')
    # neighbour houses along the lane (same side and across) with lit windows
    for (x, y, w, d, h) in ((-44, 0, 16, 16, 15), (40, -2, 14, 16, 13), (-34, -54, 18, 12, 14),
                            (0, -56, 16, 12, 16), (32, -54, 14, 12, 13), (-64, -4, 14, 14, 12), (62, -6, 16, 12, 14)):
        z = far_h(x, y) if not in_model_grid(x, y) else g(x, y)
        z = min(z, far_h(x, y - d / 2 - 1)) - 0.5
        bb(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, 'RHouse')
        for dz in (0.0, h - 0.6):
            bb(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z + dz, z + dz + 0.6, 'Wood')
        for k in range(int(w // 4) + 1):
            xx = x - w / 2 + k * w / (w // 4)
            bb(xx - 0.3, xx + 0.3, y - d / 2 - 0.15, y + d / 2 + 0.15, z, z + h, 'Wood')
        pts = [(-d / 2 - 1.5, 0.0), (d / 2 + 1.5, 0.0), (0.0, d * 0.75)]
        prism(pts, w + 2.4, (x, y, z + h - 1.2), 'Roof', rot=(0, 0, math.pi / 2))
        fy = y + d / 2 + 0.2 if y < -40 else y - d / 2 - 0.2
        for k, xx in enumerate((x - w / 4, x + w / 4)):
            for zz in (z + 3.5, z + h * 0.62):
                if rr.random() < 0.65:
                    bb(xx - 1.1, xx + 1.1, fy - 0.1, fy + 0.1, zz, zz + 2.6, 'Glow')
    for i in range(40):
        x, y = rr.uniform(-90, 90), rr.uniform(34, 80)
        z = far_h(x, y)
        hh = rr.uniform(14, 24)
        cyl(0.6, hh * 0.3, (x, y, z), 'WoodD', segs=5)
        for k in range(3):
            cyl(hh * (0.22 - k * 0.05), hh * 0.38, (x, y, z + hh * (0.18 + k * 0.24)), 'RPine', segs=7, r2=0.0)
    # Mirela stand-in (scale figure, not in the GLB): 5.5 studs
    mx, my, mz = MIRELA
    cbox((1.6, 0.9, 2.0), (mx, my, mz + 1.0), 'BlanketA')
    cbox((1.8, 1.0, 1.9), (mx, my, mz + 2.95), 'Linen')
    cbox((1.0, 1.0, 1.0), (mx, my, mz + 4.4), 'RSkin')
    cbox((1.1, 1.1, 0.35), (mx, my, mz + 5.0), 'BlanketA')

    def peak(x, y, r_, h, seed):
        for m_, f, zf in (('RMount', 1.0, 0.0), ('RSnow', 0.36, 0.64)):
            bm = bmesh.new()
            n_ = 11
            ring = [bm.verts.new((math.cos(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                  math.sin(2 * math.pi * i / n_) * r_ * f * random.Random(seed + i).uniform(0.6, 1.2),
                                  0.0)) for i in range(n_)]
            tip = bm.verts.new((0, 0, h * (1 - zf) + 1.0))
            for i in range(n_):
                bm.faces.new((ring[i], ring[(i + 1) % n_], tip))
            xform(bm, (x, y, h * zf - 10 + (1.5 if zf else 0.0)), (0, 0, 0))
            link(bm, m_)
    for k, (x, y, r_, h) in enumerate(((-420, 700, 260, 430), (-120, 820, 300, 560), (240, 760, 260, 480),
                                       (560, 640, 240, 380), (-720, 560, 230, 340), (820, 480, 220, 320),
                                       (-900, -100, 260, 380), (900, -200, 260, 400))):
        peak(x, y, r_, h, 500 + k * 17)


def add_light(loc, e, color=WARM, size=0.6):
    sc = bpy.context.scene
    ld = bpy.data.lights.new('pl', 'POINT')
    ld.energy = e
    ld.color = color
    ld.shadow_soft_size = size
    lo_ = bpy.data.objects.new('pl', ld)
    lo_.location = loc
    sc.collection.objects.link(lo_)


def render(shot):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '32'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(os.environ.get('THREADS', '2'))
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    world = bpy.data.worlds.new('w')
    sc.world = world
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_end = 3000
    world_gradient(world, '#1A2236', '#3A4A6A', 1.0)
    render_extras(shot)
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.2
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(80), 0, math.radians(-125))
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.35
    fill_d.color = (0.55, 0.62, 0.85)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(25), 0, math.radians(150))
    vol = bpy.data.materials.new('mist')
    vol.use_nodes = True
    nt = vol.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    vs = nt.nodes.new('ShaderNodeVolumeScatter')
    vs.inputs['Density'].default_value = float(os.environ.get('MIST', '0.0011'))
    vs.inputs['Color'].default_value = hexcol('#8294B9')
    nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    MATS['mist'] = vol
    parts['mist'] = []
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(2200, 2200, 1200), verts=bm.verts)
    link(bm, 'mist')
    for (loc, w, col) in GAME_LIGHTS:
        add_light(loc, w * float(os.environ.get('IN', '1.0')), color=col, size=0.8)
    if shot == 3:   # stand-in for Roblox Lighting.Ambient under the canvas (render only)
        add_light((12.0, 8.0, YARD + 5.0), 500 * float(os.environ.get('AMB', '1.0')), color=(0.75, 0.78, 0.9), size=8.0)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.4'))
    sz = street_z(20)
    if shot == 1:      # from the lane, player eye height, 3/4
        cam.location = (26.0, -33.0, sz + 5.5)
        target = Vector((-2.0, 2.0, 12.5))
        cam_d.lens = 19
    elif shot == 2:    # game camera ~35 deg above
        cam.location = (-30.0, -58.0, 44.0)
        target = Vector((0.0, 4.0, 11.0))
        cam_d.lens = 30
    else:              # close, under the awning
        cam.location = (5.6, -1.6, YARD + 4.8)
        target = Vector((13.5, 9.0, YARD + 1.4))
        cam_d.lens = 16
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        cam.location, target, cam_d.lens = tuple(v[:3]), Vector(v[3:6]), v[6]
    d = target - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (VERSION, shot)))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if len(sys.argv) >= 3 and sys.argv[1] == 'render':
    render(int(sys.argv[2]))
