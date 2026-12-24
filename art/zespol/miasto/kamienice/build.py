"""Burgher townhouses "Kamienice mieszczan" (miasto.kamienice): three row houses as one set for the city's streets and
the Market (TownGen house slots, Data/Kit `house:burgher:3`, `house:burgher:2`; brief R10).

  city_townhouse_3f      burgher, 3 storeys, front 12 x depth 16 studs, walls 18 + roof
  city_townhouse_2f      burgher, 2 storeys, 12 x 16, walls 12 + roof
  city_townhouse_narrow  narrow, 2 storeys, 8 x 16, walls 12 + a tall gable

Two ideas for the whole set from one script:
  v1 "Mur pruski": stone ground floor with a shop window and an arched door, jettied half-timbered upper storeys on
     carved brackets, red clay tiles. 3f: front gable with a hoist beam and loading door, two jetties. 2f: eaves to
     the street with a big wall dormer (facjata) and the shoemaker's hanging sign. Narrow: very steep half-hipped
     gable and an oriel on a stone corbel.
  v5: v4, the 3f gable without the hoist: its roof ends in a pointed hood of the same reach (R26 v3).
  v4: v3, the 2f wall dormer without a cross of timbers (R26).
  v3: v1 corrected after the critic (no window crosses, own plaster per house, framed sides and backs).
  v2 "Rynek": plastered masonry townhouses of a market square: a continuous arcade (podcienie) on the ground floor
     with lit shop fronts inside, stone window surrounds, quoins and cornices, red tiles. 3f: tall crow-stepped front
     gable and the hanging sign on the arcade. 2f: eaves to the street with a crow-stepped wall dormer. Narrow: a
     Gothic triangular gable with stone coping, three pinnacles and a lit oculus.

Units: 1 Blender unit = 1 stud. Front = Blender -Y, Z up; GLB is Y-up (Blender (x, y, z) -> (x, z, -y)).
Each house is an empty parent named after its model id; its pivot = centre of the footprint at the door threshold
(z = 0); the plinth reaches z = -0.8 for sloping lots. Front face of the upper storeys at y = -8, back at y = +8,
side walls at x = +-W/2 (nothing sticks out sideways, so the houses stand wall to wall in a row).
Meshes `<house>_<part>__<RobloxMaterial>`, one mesh per material per house (<= 14), Neon windows, no lights.

python3 build.py v1|v2            -> vN.glb + triangle / mesh counts per house
python3 build.py v1 render N      -> vN_N.png (1 front 3/4 at evening, 2 back / side, 3 game camera from above)
python3 build.py v1 karta         -> vN_karta.jpg (1280 x 1080 montage of the three renders)
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('v1', 'v2', 'v3', 'v4', 'v5') else 'v1'
V2 = VERSION == 'v2'
V5 = VERSION == 'v5'   # v5 = v4, the 3f gable without its hoist (beam, rope, hook = a gallows)
V4 = V5 or VERSION == 'v4'   # v4 = v3 with the 2f wall dormer without its middle post (post + rail read as a cross)
V3 = V4 or VERSION == 'v3'   # v3 = v1 corrected after the critic: no crosses, own plaster per house, framed sides
MODE = sys.argv[2] if len(sys.argv) > 2 else 'glb'

if MODE == 'karta':
    from PIL import Image
    big = Image.open(os.path.join(HERE, VERSION + '_1.png')).convert('RGB')
    a = Image.open(os.path.join(HERE, VERSION + '_2.png')).convert('RGB')
    b = Image.open(os.path.join(HERE, VERSION + '_3.png')).convert('RGB')
    card = Image.new('RGB', (1280, 1080), (18, 22, 32))
    bw, bh = big.size   # 1280 x 800 -> crop to 1280 x 680
    card.paste(big.crop((0, 10, 1280, 690)), (0, 0))
    for k, im in enumerate((a, b)):
        sm = im.resize((636, 398), Image.LANCZOS)
        card.paste(sm, (k * 644, 682))
    card.save(os.path.join(HERE, VERSION + '_karta.jpg'), quality=90)
    print('KARTA', os.path.join(HERE, VERSION + '_karta.jpg'))
    sys.exit(0)

for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for x in list(coll):
        coll.remove(x)


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


# ------------------------------------------------------------------------------------------------ materials
# palette: docs/wyglad/STYL.md (direction C); red clay tiles = Logic/TownGen/Palette.tiles (ClayRoofTiles)
PAL = {
    'Plaster': ('#CFC7B6', 'tynk__Plaster', 0.95),
    'Wood': ('#3B2A1F', 'belki__Wood', 0.86),
    'Stone': ('#8E8C88', 'kamien__Slate', 0.92),
    'StoneL': ('#A7A49D', 'kamien_jasny__Slate', 0.9),
    'StoneD': ('#5E5C59', 'kamien_ciemny__Slate', 0.95),
    'Roof': ('#7A3F2E', 'dachowka__ClayRoofTiles', 0.85),
    'RoofS': ('#582D21', 'dachowka_listwy__ClayRoofTiles', 0.9),
    'Door': ('#2E2017', 'drzwi__WoodPlanks', 0.86),
    'Shutter': ('#2F4652', 'okiennice__WoodPlanks', 0.86),
    'Glow': ('#FFB35C', 'okna__Neon', 0.5),
    'Metal': ('#1E1E22', 'metal__SmoothPlastic', 0.55),
    'Flower': ('#B5524A', 'kwiaty__SmoothPlastic', 0.8),
    'Leaf': ('#3F6136', 'liscie__SmoothPlastic', 0.9),
    'Gold': ('#D9B44A', 'zloto__SmoothPlastic', 0.45),
    'Dirt': ('#B0A68E', 'tynk_brud__Plaster', 0.97),
}
# v2: each house its own plaster tone (broken whites of a market row), all within the palette's plaster family
PLASTER_V2 = {'t3f': '#CFC7B6', 't2f': '#C6B9A0', 'tnw': '#BDB8AC'}

# v3: each house its own plaster, luminance at least 15 % apart (cream / light ochre / muted blue-grey); the grime band
# above the rails is the same plaster two tones darker, the tile eave course 15 % darker than the tiles
PLASTER_V3 = {'t3f': '#D8CCAE', 't2f': '#CFB27A', 'tnw': '#9AA3A9'}


def shade(h, f):
    h = h.lstrip('#')
    return '#' + ''.join('%02X' % int(round(int(h[i:i + 2], 16) * f)) for i in (0, 2, 4))


MATS = {}


def get_mat(house, key):
    k = (house, key)
    if k in MATS:
        return MATS[k]
    col, mesh, rough = PAL[key]
    if V2 and key == 'Plaster':
        col = PLASTER_V2[house]
    if V3 and key == 'Plaster':
        col = PLASTER_V3[house]
    if V3 and key == 'Dirt':
        col = shade(PLASTER_V3[house], 0.82)
    if V3 and key == 'RoofS':
        col = shade(PAL['Roof'][0], 0.85)
    m = bpy.data.materials.new('%s_%s' % (house, mesh.split('__')[0]))
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol(col)
    b.inputs['Roughness'].default_value = rough
    if key == 'Metal':
        b.inputs['Metallic'].default_value = 0.3
    if key == 'Gold':
        b.inputs['Metallic'].default_value = 0.7
    if key == 'Glow':
        b.inputs['Emission Color'].default_value = hexcol('#FFB35C')
        b.inputs['Emission Strength'].default_value = float(os.environ.get('GLOW', '3.0'))
    MATS[k] = m
    return m


BMS = {}
CUR = ['t3f']


def bmf(m):
    if V3 and m == 'Gold' and CUR[0] in ('t3f', 't2f'):
        m = 'Flower'   # v3: the grime band needs a mesh slot; flowers and the boot sign go red instead of gold
    k = (CUR[0], m)
    if k not in BMS:
        BMS[k] = bmesh.new()
    return BMS[k]


def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def Rz(a):
    return Matrix.Rotation(a, 4, 'Z')


I4 = Matrix.Identity(4)


def frame(origin, t, n):
    """Local frame: u along the wall (t), v outwards (n), z up; origin on the wall's outer face."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    m = Matrix.Identity(4)
    for r in range(3):
        m[r][0], m[r][1], m[r][2], m[r][3] = t[r], n[r], (0, 0, 1)[r], origin[r]
    return m


def _orient(bm, vs, inside):
    """New face from verts `vs`, wound so that its normal points away from `inside`."""
    pts = [v.co for v in vs]
    c = sum(pts, Vector()) / len(pts)
    nrm = Vector()
    for i in range(len(pts)):   # Newell
        a, b = pts[i], pts[(i + 1) % len(pts)]
        nrm += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if nrm.dot(c - inside) < 0:
        vs = list(reversed(vs))
    return bm.faces.new(vs)


HEX_F = ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def hexa(P, m, skip=()):
    """Six-sided solid from 8 world points (0-3 one end ring, 4-7 the other); skip = face indices left out."""
    bm = bmf(m)
    vs = [bm.verts.new(p) for p in P]
    c = sum((Vector(p) for p in P), Vector()) / 8
    for i, f in enumerate(HEX_F):
        if i in skip:
            continue
        _orient(bm, [vs[j] for j in f], c)


def lbox(F, u0, u1, v0, v1, z0, z1, m, back=False, lean=0.0, top=True, bottom=True):
    """Box in a wall frame; without its back (-v) face unless back=True; lean shifts the top along u."""
    u0, u1 = min(u0, u1), max(u0, u1)
    P = [F @ Vector(p) for p in ((u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0),
                                 (u0 + lean, v0, z1), (u1 + lean, v0, z1), (u1 + lean, v1, z1), (u0 + lean, v1, z1))]
    skip = []
    if not back:
        skip.append(2)       # face (0,1,5,4) = v0 side
    if not top:
        skip.append(1)
    if not bottom:
        skip.append(0)
    hexa(P, m, skip)


def box(x0, x1, y0, y1, z0, z1, m, skip=()):
    P = [Vector(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    hexa(P, m, skip)


def beam(p0, p1, w, h, m, up=(0, 0, 1)):
    a, b = Vector(p0), Vector(p1)
    d = b - a
    x = d.normalized()
    u = Vector(up)
    if abs(x.dot(u)) > 0.98:
        u = Vector((1, 0, 0))
    y = u.cross(x).normalized()
    z = x.cross(y)
    P = []
    for e in (a, b):
        for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            P.append(e + y * (w / 2 * sy) + z * (h / 2 * sz))
    hexa(P, m)


def prism(F, pts, v0, v1, m, back=True):
    """Outline `pts` (u, z) in frame F, extruded from v0 to v1."""
    bm = bmf(m)
    fa = [bm.verts.new(F @ Vector((u, v0, z))) for u, z in pts]
    fb = [bm.verts.new(F @ Vector((u, v1, z))) for u, z in pts]
    c = sum((v.co for v in fa + fb), Vector()) / (2 * len(pts))
    if back:
        _orient(bm, fa, c)
    _orient(bm, fb, c)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        _orient(bm, [fa[i], fb[i], fb[j], fa[j]], c)


def quad(F, u0, u1, z0, z1, v, m):
    """One-sided pane in frame F facing +v."""
    bm = bmf(m)
    vs = [bm.verts.new(F @ Vector(p)) for p in ((u0, v, z0), (u1, v, z0), (u1, v, z1), (u0, v, z1))]
    _orient(bm, vs, F @ Vector(((u0 + u1) / 2, v - 1.0, (z0 + z1) / 2)))


def slab(top_pts, nrm, th, m):
    """Planar polygon (world points, the outer surface) thickened by th against nrm."""
    bm = bmf(m)
    n = Vector(nrm).normalized()
    a = [bm.verts.new(Vector(p)) for p in top_pts]
    b = [bm.verts.new(Vector(p) - n * th) for p in top_pts]
    c = sum((v.co for v in a + b), Vector()) / (2 * len(a))
    _orient(bm, a, c)
    _orient(bm, b, c)
    k = len(a)
    for i in range(k):
        j = (i + 1) % k
        _orient(bm, [a[i], b[i], b[j], a[j]], c)


def cone(c, r, h, m, seg=4, r2=0.0, rot=0.0):
    bmesh.ops.create_cone(bmf(m), cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r2, depth=h,
                          matrix=T(c[0], c[1], c[2] + h / 2) @ Rz(rot))


rnd = random.Random(7)


def jit(a=0.03):
    return rnd.uniform(-a, a)


# ------------------------------------------------------------------------------------------------ house frames
def frames(W, yf, yb=8.0):
    """front, back, left, right frames for a storey whose front face is at y = yf."""
    return {
        'F': frame((0, yf, 0), (1, 0, 0), (0, -1, 0)),
        'B': frame((0, yb, 0), (-1, 0, 0), (0, 1, 0)),
        'L': frame((-W / 2 + 0.18, 0, 0), (0, 1, 0), (-1, 0, 0)),
        'R': frame((W / 2 - 0.18, 0, 0), (0, -1, 0), (1, 0, 0)),
    }


# ------------------------------------------------------------------------------------------------ details
def pane(F, u, w, z0, z1, lit, v=0.04):
    quad(F, u - w / 2, u + w / 2, z0, z1, v, 'Glow' if lit else 'Metal')


def cross(F, u, w, z0, z1, v1=0.14):
    if V3:   # two vertical mullions, no transom: never a cross in a window
        for s in (-1, 1):
            lbox(F, u + s * w / 6 - 0.07, u + s * w / 6 + 0.07, 0.0, v1, z0, z1, 'Wood', top=False, bottom=False)
        return
    lbox(F, u - 0.07, u + 0.07, 0.0, v1, z0, z1, 'Wood')
    zt = z0 + (z1 - z0) * 0.62
    lbox(F, u - w / 2, u + w / 2, 0.0, v1, zt - 0.07, zt + 0.07, 'Wood')


def shutters(F, u, w, z0, z1, gap=0.32, v=0.18):
    sw = w / 2
    lbox(F, u - w / 2 - gap - sw, u - w / 2 - gap, v, v + 0.12, z0, z1, 'Shutter', back=True)
    lbox(F, u + w / 2 + gap, u + w / 2 + gap + sw, v, v + 0.12, z0, z1, 'Shutter', back=True)


def flowerbox(F, u, w, z, seed):
    r = random.Random(seed)
    lbox(F, u - w / 2 - 0.1, u + w / 2 + 0.1, 0.0, 0.62, z - 0.55, z - 0.05, 'Wood')
    lbox(F, u - w / 2, u + w / 2, 0.05, 0.6, z - 0.05, z + 0.28, 'Leaf', bottom=False)
    n = max(3, int(w / 0.55))
    for k in range(n):
        uu = u - w / 2 + (k + 0.5) * w / n + r.uniform(-0.08, 0.08)
        m = 'Flower' if r.random() < 0.62 else 'Gold'
        s = r.uniform(0.17, 0.24)
        lbox(F, uu - s, uu + s, 0.12 + r.uniform(0, 0.18), 0.5 + r.uniform(0, 0.15), z + 0.2, z + 0.48 + r.uniform(0, 0.12),
             m, back=True, bottom=False)


def lantern(F, u, z, v=0.0):
    """Wall lantern: iron arm, warm box, iron cap (Neon only, no light)."""
    lbox(F, u - 0.07, u + 0.07, v, v + 0.95, z, z + 0.14, 'Metal')
    lbox(F, u - 0.24, u + 0.24, v + 0.6, v + 1.08, z - 0.75, z - 0.12, 'Glow', back=True)
    lbox(F, u - 0.3, u + 0.3, v + 0.54, v + 1.14, z - 0.12, z, 'Metal', back=True)
    lbox(F, u - 0.3, u + 0.3, v + 0.54, v + 1.14, z - 0.86, z - 0.75, 'Metal', back=True, top=False)


def plank_door(F, u, w, h, arch, v_face=0.0, straps=True):
    """Closed plank door, round-headed if arch: the leaf (prism) with iron straps and a ring."""
    pts = [(u - w / 2, 0.0), (u + w / 2, 0.0)]
    if arch:
        r = w / 2
        sp = h - r
        for k in range(7):
            a = math.pi * k / 6
            pts.append((u + r * math.cos(a), sp + r * math.sin(a)))
    else:
        pts += [(u + w / 2, h), (u - w / 2, h)]
    prism(F, pts, v_face - 0.3, v_face, 'Door', back=False)
    if straps:
        for zz in (0.9, h - (w / 2 if arch else 0) - 0.6):
            lbox(F, u - w / 2 + 0.05, u + w / 2 - 0.05, v_face, v_face + 0.06, zz - 0.11, zz + 0.11, 'Metal')
        lbox(F, u + w / 4 - 0.12, u + w / 4 + 0.12, v_face, v_face + 0.14, 2.6, 3.0, 'Metal')
        if V3:   # plank joints as two lines (with the straps a grid of planks, not a cross)
            for s in (-1, 1):
                lbox(F, u + s * w / 6 - 0.04, u + s * w / 6 + 0.04, v_face, v_face + 0.05, 0.3,
                     h - 0.3 if not arch else h - 0.25 - (w / 2 - math.sqrt(max(0.0, (w / 2) ** 2 - (w / 6) ** 2))),
                     'Wood', top=False, bottom=False)
        else:
            lbox(F, u - 0.04, u + 0.04, v_face, v_face + 0.05, 0.3, h - 0.3 if not arch else h - 0.25, 'Wood')


def voussoirs(F, u, r_in, r_out, spring, v0, v1, n, m_a, m_b, key=0.25):
    """Ring of wedge stones over a round arch, alternating two materials, a taller keystone."""
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        mid = k == n // 2
        ro = r_out + (key if mid else 0.0)
        P = []
        for v in (v0, v1):
            for (rr, aa) in ((r_in, a0), (r_in, a1), (ro, a1), (ro, a0)):
                P.append(F @ Vector((u + rr * math.cos(aa), v, spring + rr * math.sin(aa))))
        hexa(P, m_a if (k % 2 == 0 or mid) else m_b, skip=(0,))


def stone_frame(F, u, w, z0, z1, fw=0.3, d=0.22, key=False, simple=False):
    if not simple:
        lbox(F, u - w / 2 - fw, u - w / 2, 0.0, d, z0, z1, 'StoneL')
        lbox(F, u + w / 2, u + w / 2 + fw, 0.0, d, z0, z1, 'StoneL')
    lbox(F, u - w / 2 - fw - 0.1, u + w / 2 + fw + 0.1, 0.0, d + 0.04, z1, z1 + 0.38, 'StoneL')
    if key:
        lbox(F, u - 0.25, u + 0.25, 0.0, d + 0.1, z1 - 0.1, z1 + 0.55, 'StoneL', back=True)
    lbox(F, u - w / 2 - fw - 0.12, u + w / 2 + fw + 0.12, 0.0, d + 0.18, z0 - 0.26, z0, 'StoneL')


def quoins(F, u_edge, side, z0, z1, d=0.18, m='StoneL', long=1.1, short=0.65, h=0.62):
    """Alternating long / short corner stones on a front face edge (side = +1 right edge, -1 left edge)."""
    z = z0
    k = 0
    while z + h <= z1 + 0.01:
        ln = long if k % 2 == 0 else short
        lbox(F, u_edge - side * ln, u_edge, 0.0, d, z + 0.03, z + h - 0.03, m)
        z += h
        k += 1


def signboard(F, u, z, reach=2.6, emblem='boot'):
    """Craftsman's hanging sign on a wrought-iron arm sticking out of the facade (faces along the street)."""
    # arm (along +v), brace, scroll, two hooks
    lbox(F, u - 0.08, u + 0.08, 0.0, reach, z - 0.08, z + 0.08, 'Metal')
    beam(F @ Vector((u, 0.0, z - 1.15)), F @ Vector((u, reach * 0.62, z - 0.02)), 0.12, 0.12, 'Metal')
    lbox(F, u - 0.05, u + 0.05, reach - 0.12, reach + 0.08, z - 0.3, z + 0.16, 'Metal', back=True)
    va, vb = reach * 0.3, reach * 0.92
    for vv in (va + 0.12, vb - 0.12):
        lbox(F, u - 0.03, u + 0.03, vv - 0.03, vv + 0.03, z - 0.4, z - 0.08, 'Metal', back=True)
    zb1 = z - 0.4
    zb0 = zb1 - 1.75
    lbox(F, u - 0.06, u + 0.06, va - 0.06, vb + 0.06, zb0 - 0.06, zb1 + 0.06, 'Wood', back=True)
    lbox(F, u - 0.11, u + 0.11, va + 0.1, vb - 0.1, zb0 + 0.1, zb1 - 0.1, 'Shutter', back=True)
    # emblem, one block through the board shows on both faces
    vm = (va + vb) / 2
    zm = (zb0 + zb1) / 2
    if emblem == 'boot':
        lbox(F, u - 0.16, u + 0.16, vm - 0.12, vm + 0.3, zm - 0.3, zm + 0.48, 'Gold', back=True)        # shaft
        lbox(F, u - 0.16, u + 0.16, vm - 0.55, vm + 0.3, zm - 0.48, zm - 0.22, 'Gold', back=True)       # foot
        lbox(F, u - 0.16, u + 0.16, vm + 0.12, vm + 0.36, zm + 0.48, zm + 0.58, 'Gold', back=True)      # cuff
    else:   # pretzel-less baker: a loaf and a round bun
        lbox(F, u - 0.16, u + 0.16, vm - 0.5, vm + 0.5, zm - 0.18, zm + 0.18, 'Gold', back=True)
        lbox(F, u - 0.16, u + 0.16, vm - 0.38, vm + 0.38, zm + 0.18, zm + 0.36, 'Gold', back=True)


def chimney(x, y, z0, z1, w=1.3, d=1.0):
    box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z1, 'Stone', skip=(0,))
    box(x - w / 2 - 0.15, x + w / 2 + 0.15, y - d / 2 - 0.15, y + d / 2 + 0.15, z1, z1 + 0.35, 'StoneD')
    box(x - w / 2 + 0.15, x + w / 2 - 0.15, y - d / 2 + 0.15, y + d / 2 - 0.15, z1 + 0.35, z1 + 0.75, 'StoneD', skip=(0,))
    box(x - 0.25, x + 0.25, y - 0.25, y + 0.25, z1 + 0.75, z1 + 0.78, 'Metal', skip=(0,))   # soot mouth


# ------------------------------------------------------------------------------------------------ roofs
def roof_side(c_axis, a_axis, origin, h, ze, zr, a0, a1, side, th=0.42, strips=8, strip_z_max=None, poly=None):
    """One plane of a pitched roof. Across = c_axis (from the ridge to the eave on `side`), along = a_axis.
    origin = point on the ridge line at a = 0 (ridge height zr), the eave at across distance h, height ze."""
    C, A, O = Vector(c_axis) * side, Vector(a_axis), Vector(origin)

    def P(d, a, lift=0.0):
        return O + C * d + A * a + Vector((0, 0, zr - (zr - ze) * d / h + lift))
    slope = Vector((0, 0, 0)) + C * h + Vector((0, 0, ze - zr))
    nrm = slope.cross(A)
    if nrm.z < 0:
        nrm = -nrm
    nrm.normalize()
    pts = poly(P) if poly else [P(0, a0), P(0, a1), P(h, a1), P(h, a0)]
    slab(pts, nrm, th, 'Roof')
    # tile course ridges (each course a step, lighter strips read as tiles at a distance)
    for k in range(1, strips + 1):
        d1 = h * k / (strips + 0.35)
        d0 = d1 - 0.3
        zz = zr - (zr - ze) * d1 / h
        if strip_z_max is not None and zz > strip_z_max:
            continue
        if V3 and d1 > h - 0.95:
            continue
        if strip_z_max is not None:
            aa0 = a0 + 0.05
        else:
            aa0 = a0
        Q = [P(d0, aa0, 0.0), P(d0, a1, 0.0), P(d1, a1, 0.0), P(d1, aa0, 0.0)]
        Q2 = [q + nrm * 0.13 for q in Q]
        hexa(Q + Q2, 'RoofS', skip=(0,))
    if V3:   # eave course: a darker band of tiles along the whole eave
        Q = [P(h - 0.85, a0), P(h - 0.85, a1), P(h - 0.12, a1), P(h - 0.12, a0)]
        Q2 = [q + nrm * 0.15 for q in Q]
        hexa(Q + Q2, 'RoofS', skip=(0,))
    return P, nrm


# ================================================================================================ v1 HOUSES
GF = 6.5


def wall_brace(F, p0, p1, w, tv):
    """Diagonal brace lying on a wall (frame F, points (u, z)): front and edges only, its ends sit in posts / rails."""
    d = Vector((p1[0] - p0[0], p1[1] - p0[1])).normalized()
    n = Vector((-d.y, d.x)) * (w / 2)
    P = []
    for (u, z) in (p0, p1):
        for (sn, v) in ((-1, 0.0), (1, 0.0), (1, tv), (-1, tv)):
            P.append(F @ Vector((u + n.x * sn, v, z + n.y * sn)))
    hexa(P, 'Wood', skip=(0, 1, 2))


def grid_posts(u0, u1, wins, pw=0.32, step=2.5):
    """Extra posts so that no panel between corner / window posts is wider than `step` (v3 sides and backs)."""
    hard = [u0 + pw / 2, u1 - pw / 2]
    for (u, w, a, b) in wins:
        hard += [u - w / 2 - pw / 2, u + w / 2 + pw / 2]
    hard = sorted(hard)
    win_spans = [(u - w / 2 - 0.01, u + w / 2 + 0.01) for (u, w, a, b) in wins]
    out = []
    for pa, pb in zip(hard, hard[1:]):
        if any(s0 <= (pa + pb) / 2 <= s1 for s0, s1 in win_spans):
            continue
        n = int(math.ceil((pb - pa) / step - 1e-6))
        out += [pa + (pb - pa) * k / n for k in range(1, n)]
    return out


def tf_wall(F, u0, u1, z0, z1, wins, corners=(True, True), braces=True, tv=0.18, seed=0, mid_rail=True, pv=-0.15,
            extra_posts=()):
    """Half-timbering of one storey on one wall (the plaster is the storey block behind, at v = 0):
    sill and head rails, corner and window posts, window sill / head rails, diagonal braces (never an X).
    wins: list of (u, w, wz0, wz1)."""
    r = random.Random(seed)
    pw = 0.32
    lbox(F, u0, u1, 0.0, tv, z0, z0 + 0.38, 'Wood')
    lbox(F, u0, u1, 0.0, tv, z1 - 0.36, z1, 'Wood', top=False)
    posts = []
    if corners[0]:
        posts.append(u0 + pw / 2)
    if corners[1]:
        posts.append(u1 - pw / 2)
    for (u, w, a, b) in wins:
        posts += [u - w / 2 - pw / 2, u + w / 2 + pw / 2]
    posts = sorted(posts + list(extra_posts))
    if V3:   # grime band on the plaster above the sill rail
        quad(F, u0, u1, z0 + 0.38, z0 + 0.88, pv + 0.012, 'Dirt')
    merged = []
    for p in posts:
        if merged and p - merged[-1] < pw * 1.2:
            merged[-1] = (merged[-1] + p) / 2
        else:
            merged.append(p)
    for p in merged:
        lbox(F, p - pw / 2, p + pw / 2, 0.0, tv, z0 + 0.38, z1 - 0.36, 'Wood', lean=r.uniform(-0.05, 0.05),
             top=False, bottom=False)
    for (u, w, a, b) in wins:
        lbox(F, u - w / 2, u + w / 2, 0.0, tv, a - 0.3, a, 'Wood')
        lbox(F, u - w / 2, u + w / 2, 0.0, tv, b, b + 0.28, 'Wood')
    # braces in the empty panels: '/' left of the middle, '\' right of it (mirror pairs, no crosses)
    edges = sorted(set([u0] + merged + [u1]))
    win_spans = [(u - w / 2 - 0.01, u + w / 2 + 0.01) for (u, w, a, b) in wins]
    for pa, pb in zip(edges, edges[1:]):
        a, b = pa + pw / 2, pb - pw / 2
        if b - a < 0.9:
            continue
        if any(s0 <= (a + b) / 2 <= s1 for s0, s1 in win_spans):
            continue
        mid = (a + b) / 2
        za, zb = z0 + 0.38, z1 - 0.36
        if braces and b - a <= 3.2:
            if mid < (u0 + u1) / 2 - 0.3:
                p0, p1 = (a, za), (b, zb)
            elif mid > (u0 + u1) / 2 + 0.3:
                p0, p1 = (b, za), (a, zb)
            else:
                # middle panel: two short knee braces from the sill rail into the posts, like a 'V' opening up
                zk = za + (zb - za) * 0.45
                if V3:
                    wall_brace(F, (mid - 0.15, za), (a, zk), 0.26, tv)
                    wall_brace(F, (mid + 0.15, za), (b, zk), 0.26, tv)
                    continue
                beam(F @ Vector((mid - 0.15, tv / 2, za)), F @ Vector((a, tv / 2, zk)), 0.26, tv, 'Wood')
                beam(F @ Vector((mid + 0.15, tv / 2, za)), F @ Vector((b, tv / 2, zk)), 0.26, tv, 'Wood')
                continue
            if V3:
                wall_brace(F, p0, p1, 0.28, tv)
                continue
            beam(F @ Vector((p0[0], tv / 2, p0[1])), F @ Vector((p1[0], tv / 2, p1[1])), 0.28, tv, 'Wood')
        elif mid_rail:
            zm = (za + zb) / 2 + r.uniform(-0.2, 0.2)
            lbox(F, a, b, 0.0, tv * 0.9, zm - 0.14, zm + 0.14, 'Wood')
            if V3:
                quad(F, a, b, zm + 0.14, zm + 0.64, pv + 0.012, 'Dirt')


def upper_window(F, u, w, a, b, lit, shut=False, flower=False, seed=0, tv=0.18, ledge=True):
    pane(F, u, w, a, b, lit)
    cross(F, u, w, a, b, v1=tv * 0.8)
    if not ledge:   # party-wall side: nothing may stick out past the timbers
        return
    if flower:
        flowerbox(F, u, w, a - 0.3, seed)
    else:
        lbox(F, u - w / 2 - 0.15, u + w / 2 + 0.15, 0.0, 0.42, a - 0.42, a - 0.26, 'Wood')
    if shut:
        shutters(F, u, w, a, b, gap=0.34, v=tv)


def storey_block(W, yf, z0, z1, top=False):
    """Plaster core of a storey, inset 0.15 behind the timbers on all four faces."""
    box(-W / 2 + 0.15, W / 2 - 0.15, yf + 0.15, 8.0 - 0.15, z0, z1, 'Plaster', skip=(() if top else (1,)))


def gf_v1(W, yg, door_u, shop_u, shop_w, seed, small_win=None):
    """Stone ground floor: walls, plinth, quoins, arched plank door with a lantern, shop window with a counter flap."""
    box(-W / 2, W / 2, yg, 8.0, -0.8, GF, 'Stone', skip=(1,))
    box(-W / 2 - 0.02, W / 2 + 0.02, yg - 0.22, 8.02, -0.8, 0.45, 'StoneD', skip=(1,))
    Fr = frame((0, yg, 0), (1, 0, 0), (0, -1, 0))
    quoins(Fr, -W / 2, -1, 0.45, GF - 0.1)
    quoins(Fr, W / 2, 1, 0.45, GF - 0.1)
    # ashlar blocks breaking the flat face
    r = random.Random(seed)
    for k in range(16):
        uu = r.uniform(-W / 2 + 1.5, W / 2 - 1.5)
        zz = 0.45 + 0.62 * r.randint(0, 8)
        if abs(uu - door_u) < 2.4 or (shop_u is not None and abs(uu - shop_u) < shop_w / 2 + 0.9):
            continue
        ln = r.uniform(0.7, 1.4)
        lbox(Fr, uu - ln / 2, uu + ln / 2, 0.0, r.uniform(0.04, 0.09), zz + 0.03, zz + 0.59,
             'StoneL' if r.random() < 0.55 else 'StoneD')
    # door: round arch of voussoirs on jambs, leaf set back
    dw, dh = 2.6, 5.0
    sp = dh - dw / 2
    lbox(Fr, door_u - dw / 2 - 0.5, door_u - dw / 2, 0.0, 0.24, 0.0, sp, 'StoneL', bottom=False)
    lbox(Fr, door_u + dw / 2, door_u + dw / 2 + 0.5, 0.0, 0.24, 0.0, sp, 'StoneL', bottom=False)
    voussoirs(Fr, door_u, dw / 2, dw / 2 + 0.5, sp, 0.0, 0.24, 7, 'StoneL', 'Stone')
    plank_door(Fr, door_u, dw, dh, True, v_face=0.1)
    box_step = (door_u - dw / 2 - 0.3, door_u + dw / 2 + 0.3)
    lbox(Fr, box_step[0], box_step[1], 0.0, 0.7, -0.4, 0.0, 'StoneD', bottom=False)
    lantern(Fr, door_u + (dw / 2 + 0.95) * (1 if door_u < 0 else -1), 4.9)
    if shop_u is not None:
        a, b = 1.7, 4.3
        pane(Fr, shop_u, shop_w, a, b, True, v=0.02)
        lbox(Fr, shop_u - 0.08, shop_u + 0.08, -0.1, 0.12, a, b, 'Wood')
        stone_frame(Fr, shop_u, shop_w, a, b, fw=0.32, d=0.24)
        # counter flap down on two brackets, awning flap up
        lbox(Fr, shop_u - shop_w / 2, shop_u + shop_w / 2, 0.42, 1.25, a - 0.36, a - 0.18, 'Door', back=True)
        for s in (-1, 1):
            beam(Fr @ Vector((shop_u + s * (shop_w / 2 - 0.3), 0.3, a - 1.1)),
                 Fr @ Vector((shop_u + s * (shop_w / 2 - 0.3), 1.0, a - 0.36)), 0.12, 0.12, 'Wood')
        P = [Fr @ Vector(p) for p in ((shop_u - shop_w / 2 - 0.2, 0.25, b + 0.42), (shop_u + shop_w / 2 + 0.2, 0.25, b + 0.42),
                                      (shop_u + shop_w / 2 + 0.2, 0.25, b + 0.6), (shop_u - shop_w / 2 - 0.2, 0.25, b + 0.6),
                                      (shop_u - shop_w / 2 - 0.2, 1.45, b + 0.02), (shop_u + shop_w / 2 + 0.2, 1.45, b + 0.02),
                                      (shop_u + shop_w / 2 + 0.2, 1.45, b + 0.2), (shop_u - shop_w / 2 - 0.2, 1.45, b + 0.2))]
        hexa(P, 'Door')
        for s in (-1, 1):
            lbox(Fr, shop_u + s * (shop_w / 2) - 0.03, shop_u + s * (shop_w / 2) + 0.03, 1.3, 1.36, b + 0.05, b + 0.85,
                 'Metal', back=True)
    if small_win is not None:
        u, w = small_win
        pane(Fr, u, w, 2.2, 4.2, True, v=0.02)
        cross(Fr, u, w, 2.2, 4.2, v1=0.1)
        stone_frame(Fr, u, w, 2.2, 4.2, fw=0.28, d=0.22)
    # back: one small dark window
    Fb = frame((0, 8.0, 0), (-1, 0, 0), (0, 1, 0))
    pane(Fb, 0.0, 1.2, 2.4, 4.0, False, v=0.02)
    stone_frame(Fb, 0.0, 1.2, 2.4, 4.0, fw=0.25, d=0.18)
    if not V3:   # v3: the triangles go to the framed sides instead
        quoins(Fb, -W / 2, -1, 0.45, GF - 0.1, d=0.12)
        quoins(Fb, W / 2, 1, 0.45, GF - 0.1, d=0.12)


def jetty_brackets(W, y_wall, y_out, z_top, us):
    """Carved brackets under a jettied storey (beam from the lower wall up to the overhang)."""
    for u in us:
        beam((u, y_wall - 0.05, z_top - 1.5), (u, y_out + 0.25, z_top - 0.05), 0.34, 0.34, 'Wood')
        box(u - 0.17, u + 0.17, y_wall - 0.35, y_wall, z_top - 1.8, z_top - 1.3, 'Wood', skip=(3,))


def side_and_back_storey(W, yf, z0, z1, seed, back_wins, side_win, lit_back=False):
    fr = frames(W, yf)
    if V3:
        side_back_v3(W, yf, z0, z1, seed, back_wins, side_win, lit_back)
        return
    # sides: rails, two posts, braces; one small window high on each side
    L = abs(8.0 - yf)
    for key, sgn in (('L', 1), ('R', -1)):
        F = fr[key]
        if key == 'L':
            u0, u1 = yf, 8.0
        else:
            u0, u1 = -8.0, -yf
        wins = []
        if side_win:
            uc = (u0 + u1) / 2 + 2.0 * sgn
            wins = [(uc, 1.0, z0 + 1.8, z0 + 3.6)]
            pane(F, uc, 1.0, z0 + 1.8, z0 + 3.6, False)
        tf_wall(F, u0, u1, z0, z1, wins, corners=(True, True), seed=seed + (1 if key == 'L' else 2), mid_rail=True)
    F = fr['B']
    wins = []
    for k, u in enumerate(back_wins):
        wins.append((u, 1.4, z0 + 1.6, z0 + 3.9))
        upper_window(F, u, 1.4, z0 + 1.6, z0 + 3.9, lit_back and k == 0, seed=seed + 5 + k)
    tf_wall(F, -W / 2, W / 2, z0, z1, wins, corners=(False, False), seed=seed + 3)


def side_back_v3(W, yf, z0, z1, seed, back_wins, side_wins, lit_back):
    """v3: full half-timber frame on the sides and the back: posts every ~2.5, '/' and '\\' braces, 1-2 windows."""
    fr = frames(W, yf)
    a, b = z0 + 1.6, z1 - 1.15
    for key in ('L', 'R'):
        F = fr[key]
        u0, u1 = (yf, 8.0) if key == 'L' else (-8.0, -yf)
        L = u1 - u0
        # side_wins: number of windows; centred in the front and back thirds (mirrored on the right side)
        fr_pos = {1: (0.3,), 2: (0.22, 0.7)}.get(side_wins, ())
        wins = []
        for k, f in enumerate(fr_pos):
            uc = u0 + L * f if key == 'L' else u1 - L * f
            wins.append((uc, 1.1, a, b))
            upper_window(F, uc, 1.1, a, b, (seed + k + (key == 'R')) % 3 == 0, seed=seed + 20 + k, ledge=False)
        tf_wall(F, u0, u1, z0, z1, wins, corners=(True, True), seed=seed + (1 if key == 'L' else 2), pv=0.03,
                extra_posts=grid_posts(u0, u1, wins))
    F = fr['B']
    wins = []
    for k, u in enumerate(back_wins):
        wins.append((u, 1.4, z0 + 1.6, z0 + 3.9))
        upper_window(F, u, 1.4, z0 + 1.6, z0 + 3.9, lit_back and k == 0, seed=seed + 5 + k)
    tf_wall(F, -W / 2, W / 2, z0, z1, wins, corners=(False, False), seed=seed + 3,
            extra_posts=grid_posts(-W / 2, W / 2, wins))


def gable_tf(F, half, z0, zr_at, items, seed, posts_u=()):
    """Timbering of a gable triangle: base rail, posts cut at the rake, a collar rail."""
    lbox(F, -half, half, 0.0, 0.18, z0, z0 + 0.36, 'Wood')
    for u in posts_u:
        zt = zr_at(u) - 0.2
        if zt > z0 + 0.8:
            lbox(F, u - 0.16, u + 0.16, 0.0, 0.18, z0 + 0.36, zt, 'Wood', top=True, bottom=False)


# ---------------------------------------------------------------------------------------------- v1: 3 storeys
def house_3f_v1():
    W, yg, y1, y2 = 12.0, -6.6, -7.3, -8.0
    z1, z2, z3 = GF, GF + 5.75, GF + 11.5
    ze, zr = z3, z3 + 9.8
    gf_v1(W, yg, -3.6, 2.4, 3.6, 31)
    jetty_brackets(W, yg, y1, z1, (-5.4, -0.5, 5.4))
    for (yf, za, zb, seed, flw) in ((y1, z1, z2, 40, True), (y2, z2, z3, 50, False)):
        storey_block(W, yf, za, zb)
        F = frames(W, yf)['F']
        a, b = za + 1.45, zb - 1.0
        wins = [(-3.7, 1.6, a, b), (0.0, 1.6, a, b), (3.7, 1.6, a, b)]
        for k, (u, w, aa, bb_) in enumerate(wins):
            lit = (seed + k) % 3 != 1
            upper_window(F, u, w, aa, bb_, lit, shut=(k != 1), flower=flw and k != 1, seed=seed + k)
        tf_wall(F, -W / 2, W / 2, za, zb, wins, seed=seed)
        side_and_back_storey(W, yf, za, zb, seed + 7, back_wins=(-2.6, 2.6), side_win=((2 if yf == y2 else 1) if V3 else (yf == y2)),
                             lit_back=(yf == y1))
    jetty_brackets(W, y1, y2, z2, (-5.4, 5.4))
    # roof: ridge along y, gable to the street with a deep overhang
    yfr, ybk = y2 - 1.3, 8.6
    for s in (-1, 1):
        roof_side((1, 0, 0), (0, 1, 0), (0, 0, 0), W / 2, ze + 0.15, zr, yfr, ybk, s, strips=9)
    box(-0.28, 0.28, yfr - 0.05, ybk + 0.05, zr - 0.2, zr + 0.25, 'RoofS', skip=(0,))
    # front gable: plaster triangle, timbers, loading door, two small windows, bargeboards, hoist
    Fg = frames(W, y2)['F']
    half = W / 2 - 0.15
    k = (zr - ze) / (W / 2)
    zr_at = lambda u: zr - k * abs(u)
    prism(Fg, [(-half, ze), (half, ze), (0.0, zr - 0.2)], -0.15, 0.0, 'Plaster', back=False)
    if V3:   # the door posts stop under the collar, the collar ends in the next posts: no post crosses a rail
        gable_tf(Fg, half, ze, zr_at, None, 60, posts_u=(-3.9, -2.2, 2.2, 3.9))
        for s in (-1, 1):
            lbox(Fg, s * 0.95 - 0.16, s * 0.95 + 0.16, 0.0, 0.18, ze + 0.36, ze + 3.9, 'Wood', top=False, bottom=False)
    else:
        gable_tf(Fg, half, ze, zr_at, None, 60, posts_u=(-3.9, -2.2, -0.95, 0.95, 2.2, 3.9))
    for u in (-3.05, 3.05):
        pane(Fg, u, 1.1, ze + 0.9, ze + 2.5, u < 0)
        cross(Fg, u, 1.1, ze + 0.9, ze + 2.5, v1=0.12)
        lbox(Fg, u - 0.7, u + 0.7, 0.0, 0.38, ze + 0.6, ze + 0.9, 'Wood')
    lbox(Fg, -0.8, 0.8, -0.05, 0.12, ze + 0.5, ze + 3.4, 'Door')
    lbox(Fg, -0.95, 0.95, 0.0, 0.2, ze + 3.4, ze + 3.7, 'Wood')
    lbox(Fg, -0.8, 0.8, 0.0, 0.2, ze + 0.36, ze + 0.5, 'Wood')
    lbox(Fg, -0.4, 0.4, 0.0, 0.15, ze + 4.9, ze + 6.0, 'Glow')        # small attic light under the apex
    cl = 2.04 if V3 else 1.95
    lbox(Fg, -cl, cl, 0.0, 0.18, ze + 3.9, ze + 4.2, 'Wood')      # collar
    for s in (-1, 1):   # bargeboards along the rake, under the roof edge
        beam((s * (W / 2 - 0.15), yfr + 0.25, ze - 0.1), (0.0, yfr + 0.25, zr - 0.25), 0.3, 0.55, 'Wood', up=(0, 1, 0))
    if V5:   # both roof sides run on to a point over the loading door, as far out as the hoist beam was (same box)
        hw, yt = 1.7, y2 - 2.6
        for s in (-1, 1):
            slab([Vector((s * hw, yfr, zr - k * hw)), Vector((0, yt, zr)), Vector((0, yfr, zr))],
                 Vector((s * k, 0, 1)), 0.3, 'Roof')
            beam((s * (hw + 0.05), yfr + 0.12, zr - k * hw - 0.5), (0.0, yt + 0.22, zr - 0.42), 0.24, 0.4, 'Wood')
        box(-0.24, 0.24, yt, yfr - 0.05, zr - 0.2, zr + 0.22, 'RoofS', skip=(1,))
    else:    # hoist beam with rope, pulley and hook
        lbox(Fg, -0.22, 0.22, 0.0, 2.6, ze + 6.3, ze + 6.75, 'Wood')
        lbox(Fg, -0.12, 0.12, 2.15, 2.45, ze + 5.85, ze + 6.3, 'Metal', back=True)
        lbox(Fg, -0.035, 0.035, 2.27, 2.33, ze + 2.6, ze + 5.85, 'Metal', back=True)
        lbox(Fg, -0.14, 0.14, 2.2, 2.4, ze + 2.3, ze + 2.6, 'Metal', back=True)
    # back gable
    Fb = frames(W, y2)['B']
    prism(Fb, [(-half, ze), (half, ze), (0.0, zr - 0.2)], -0.15, 0.0, 'Plaster', back=False)
    gable_tf(Fb, half, ze, zr_at, None, 61, posts_u=(-2.4, 0.0, 2.4))
    pane(Fb, -1.2, 0.9, ze + 1.2, ze + 2.6, False)
    for s in (-1, 1):
        beam((s * (W / 2 - 0.15), ybk - 0.2, ze - 0.1), (0.0, ybk - 0.2, zr - 0.25), 0.28, 0.5, 'Wood', up=(0, 1, 0))
    chimney(-3.6, 3.6, ze + 1.5, zr + 1.4)


# ---------------------------------------------------------------------------------------------- v1: 2 storeys
def house_2f_v1():
    W, yg, y1 = 12.0, -7.2, -8.0
    z1, z2 = GF, 12.0
    ze, zr = z2, z2 + 8.6
    gf_v1(W, yg, 3.6, -2.4, 3.6, 71)
    jetty_brackets(W, yg, y1, z1, (-5.4, 0.0, 5.4))
    storey_block(W, y1, z1, z2)
    F = frames(W, y1)['F']
    a, b = z1 + 1.35, z2 - 1.15
    wins = [(-4.0, 1.6, a, b), (-1.3, 1.6, a, b), (1.3, 1.6, a, b), (4.0, 1.6, a, b)]
    for k, (u, w, aa, bb_) in enumerate(wins):
        upper_window(F, u, w, aa, bb_, k in (0, 2, 3), shut=k in (0, 3), flower=k in (1, 2), seed=80 + k)
    tf_wall(F, -W / 2, W / 2, z1, z2, wins, seed=81)
    side_and_back_storey(W, y1, z1, z2, 90, back_wins=(-3.0, 3.0), side_win=(2 if V3 else True), lit_back=True)
    # roof: ridge along x, eaves to the street and to the yard, gables on the party walls
    hd = 8.0 + 1.1
    kk = (zr - ze) / 8.0
    ze_o = zr - kk * hd   # the eave height at the overhang
    for s in (-1, 1):
        roof_side((0, 1, 0), (1, 0, 0), (0, 0, 0), hd, ze_o + 0.15, zr + 0.0, -W / 2, W / 2, s, strips=8)
    box(-W / 2, W / 2, -0.28, 0.28, zr - 0.2, zr + 0.25, 'RoofS', skip=(0,))
    # gable ends on both sides
    half = 8.0 - 0.15
    zr_at = lambda u: zr - kk * abs(u)
    for key in ('L', 'R'):
        Fs = frames(W, y1)[key]
        prism(Fs, [(-half, ze), (half, ze), (0.0, zr - 0.2)], -0.15, 0.0, 'Plaster', back=False)
        gable_tf(Fs, half, ze, zr_at, None, 95, posts_u=(-5.0, -2.2, 0.0, 2.2, 5.0))
        pane(Fs, 0.0 if key == 'L' else 0.0, 0.9, ze + 1.4, ze + 2.9, key == 'R')
    # facjata: wall dormer flush with the facade, its own front gable and two lit windows
    dh = 2.6
    dz0, dze = z2, z2 + 3.6
    dzr = dze + 2.6
    Fd = frame((0, y1, 0), (1, 0, 0), (0, -1, 0))
    box(-dh + 0.15, dh - 0.15, y1 + 0.15, -2.6, dz0 - 0.3, dze, 'Plaster', skip=(0, 1))
    lbox(Fd, -dh, dh, 0.0, 0.18, dz0, dz0 + 0.34, 'Wood')
    lbox(Fd, -dh, dh, 0.0, 0.18, dze - 0.3, dze, 'Wood')
    dwins = [(-1.15, 1.3, dz0 + 0.8, dze - 0.55), (1.15, 1.3, dz0 + 0.8, dze - 0.55)]
    for k, (u, w, aa, bb_) in enumerate(dwins):
        pane(Fd, u, w, aa, bb_, True)
        cross(Fd, u, w, aa, bb_)
        lbox(Fd, u - w / 2 - 0.12, u + w / 2 + 0.12, 0.0, 0.38, aa - 0.3, aa - 0.14, 'Wood')
    for u in (-dh + 0.16, dh - 0.16) if V4 else (-dh + 0.16, 0.0, dh - 0.16):
        lbox(Fd, u - 0.16, u + 0.16, 0.0, 0.18, dz0 + 0.34, dze - 0.3, 'Wood', top=False, bottom=False)
    for (u, w, aa, bb_) in dwins:
        lbox(Fd, u - w / 2, u + w / 2, 0.0, 0.18, aa - 0.14, aa, 'Wood')
    for s in (-1, 1):   # cheek walls
        box(s * dh - 0.15 if s > 0 else -dh, s * dh if s > 0 else -dh + 0.15, y1 + 0.15, -3.4, dz0 + 0.3, dze, 'Plaster',
            skip=(0,))
    kd = (dzr - dze) / dh
    prism(Fd, [(-dh + 0.15, dze), (dh - 0.15, dze), (0.0, dzr - 0.15)], -0.15, 0.0, 'Plaster', back=False)
    if V4:      # a narrow jamb beside each window instead of the one post between them
        for s in (-1, 1):
            lbox(Fd, s * 0.41 - 0.09, s * 0.41 + 0.09, 0.0, 0.18, dz0 + 0.34, dze - 0.3, 'Wood', top=False, bottom=False)
    else:
        lbox(Fd, -0.15, 0.15, 0.0, 0.18, dze, dzr - 0.3, 'Wood', bottom=False)
    lbox(Fd, -0.55, 0.55, 0.0, 0.1, dze + 0.5, dze + 1.4, 'Glow')
    dyf, dyb = y1 - 0.9, -1.6
    for s in (-1, 1):
        roof_side((1, 0, 0), (0, 1, 0), (0, 0, 0), dh + 0.5, dze - kd * 0.5 + 0.1, dzr, dyf, dyb, s, th=0.32, strips=3)
        beam((s * (dh + 0.5), dyf + 0.2, dze - kd * 0.5 - 0.05), (0.0, dyf + 0.2, dzr - 0.2), 0.26, 0.45, 'Wood',
             up=(0, 1, 0))
    box(-0.22, 0.22, dyf, dyb, dzr - 0.15, dzr + 0.2, 'RoofS', skip=(0,))
    chimney(3.4, 2.6, zr - kk * 2.6 - 1.2, zr + 1.6)
    # the craftsman's sign (shoemaker) on the left corner of the jettied storey
    signboard(F, -5.55, z1 + 3.0, reach=3.4, emblem='boot')


# ---------------------------------------------------------------------------------------------- v1: narrow
def house_nw_v1():
    W, yg, y1 = 8.0, -7.2, -8.0
    z1, z2 = GF, 12.0
    ze, zr = z2, z2 + 11.4
    gf_v1(W, yg, -1.7, None, 0, 111, small_win=(2.15, 1.3))
    jetty_brackets(W, yg, y1, z1, (-3.5, 3.5))
    storey_block(W, y1, z1, z2)
    F = frames(W, y1)['F']
    a, b = z1 + 1.35, z2 - 1.1
    # oriel (wykusz) in the middle on a stone corbel, a narrow window either side
    wins = [(-2.85, 1.0, a, b), (2.85, 1.0, a, b)]
    for k, (u, w, aa, bb_) in enumerate(wins):
        upper_window(F, u, w, aa, bb_, k == 1, seed=120 + k)
    tf_wall(F, -W / 2, W / 2, z1, z2, wins + [(0.0, 3.6, z1 + 0.6, z2 - 0.5)], seed=121, braces=False)
    ow, od = 1.8, 1.35
    oz0, oz1 = z1 + 0.55, z2 - 0.45
    box(-ow, ow, y1 - od, y1 + 0.1, oz0, oz1, 'Plaster')
    Fo = frame((0, y1 - od, 0), (1, 0, 0), (0, -1, 0))
    lbox(Fo, -ow - 0.05, ow + 0.05, 0.0, 0.16, oz0, oz0 + 0.3, 'Wood')
    lbox(Fo, -ow - 0.05, ow + 0.05, 0.0, 0.16, oz1 - 0.3, oz1, 'Wood')
    for u in (-ow + 0.12, ow - 0.12):
        lbox(Fo, u - 0.14, u + 0.14, 0.0, 0.16, oz0 + 0.3, oz1 - 0.3, 'Wood', top=False, bottom=False)
    pane(Fo, 0.0, 2.9, oz0 + 0.95, oz1 - 0.6, True)
    for u in (-0.72, 0.72):
        lbox(Fo, u - 0.07, u + 0.07, 0.0, 0.13, oz0 + 0.95, oz1 - 0.6, 'Wood')
    if not V3:   # v3: mullions only, no transom across them
        zt = oz0 + 0.95 + (oz1 - 0.6 - oz0 - 0.95) * 0.62
        lbox(Fo, -1.45, 1.45, 0.0, 0.13, zt - 0.07, zt + 0.07, 'Wood')
    lbox(Fo, -1.45, 1.45, 0.0, 0.16, oz0 + 0.65, oz0 + 0.95, 'Wood')
    flowerbox(Fo, 0.0, 2.6, oz0 + 0.6, 125)
    for s in (-1, 1):   # side lights of the oriel
        Fs = frame((s * ow, y1 - od / 2, 0), (0, 1, 0), (s, 0, 0))
        pane(Fs, 0.0, 0.55, oz0 + 1.0, oz1 - 0.7, True)
        lbox(Fs, -0.42, 0.42, 0.0, 0.12, oz1 - 0.7, oz1 - 0.5, 'Wood')
    # oriel roof (lean-to into the facade) and the corbel under it
    P = [Vector(p) for p in ((-ow - 0.25, y1 - od - 0.35, oz1), (ow + 0.25, y1 - od - 0.35, oz1),
                             (ow + 0.25, y1 + 0.05, oz1 + 1.25), (-ow - 0.25, y1 + 0.05, oz1 + 1.25))]
    slab(P, Vector((0, -1.25, od + 0.4)).cross(Vector((1, 0, 0))) * -1, 0.25, 'Roof')
    Fc = frame((0, y1, 0), (1, 0, 0), (0, -1, 0))
    for (ww, z_a, z_b, vv) in ((ow, oz0 - 0.45, oz0, od), (ow * 0.7, oz0 - 1.1, oz0 - 0.45, od * 0.75),
                               (ow * 0.42, oz0 - 1.7, oz0 - 1.1, od * 0.48)):
        lbox(Fc, -ww, ww, -0.2, vv, z_a, z_b, 'StoneL')
    side_and_back_storey(W, y1, z1, z2, 130, back_wins=(0.0,), side_win=(1 if V3 else False), lit_back=True)
    # half-hipped steep gable, ridge along y
    yfr, ybk = y1 - 0.9, 8.6
    zh = ze + 7.6          # where the gable stops and the half-hip starts (on the front rake)
    dhip = 1.9             # how far back the half-hip runs to the ridge
    k = (zr - ze) / (W / 2)
    ah = (zr - zh) / k     # rake half width at zh

    def side_poly(s):
        def poly(P):
            # P(d, a): d from the ridge outwards
            return [P(W / 2, yfr), P(ah, yfr), P(0.0, yfr + dhip),
                    P(0.0, ybk), P(W / 2, ybk)]
        return poly
    for s in (-1, 1):
        Pf, nrm = roof_side((1, 0, 0), (0, 1, 0), (0, 0, 0), W / 2, ze + 0.15, zr, yfr, ybk, s, strips=9,
                            strip_z_max=zh - 0.2, poly=side_poly(s))
    # hip triangle
    tri = [Vector((-ah, yfr, zr - k * ah)), Vector((ah, yfr, zr - k * ah)), Vector((0.0, yfr + dhip, zr))]
    hn = (tri[1] - tri[0]).cross(tri[2] - tri[0])
    if hn.z < 0:
        hn = -hn
    slab(tri, hn, 0.42, 'Roof')
    box(-0.26, 0.26, yfr + dhip - 0.1, ybk + 0.05, zr - 0.2, zr + 0.25, 'RoofS', skip=(0,))
    # front gable wall under the hip
    zw = zr - k * ah + (y1 - yfr) * (zr - (zr - k * ah)) / dhip
    aw = (zr - zw) / k
    Fg = frames(W, y1)['F']
    half = W / 2 - 0.15
    prism(Fg, [(-half, ze), (half, ze), (min(aw, half), zw), (-min(aw, half), zw)], -0.15, 0.0, 'Plaster', back=False)
    zr_at = lambda u: min(zr - k * abs(u), zw)
    if V3:   # the inner posts stop at the rail, the window posts stand on it
        gable_tf(Fg, half, ze, lambda u: min(zr_at(u), ze + 3.6), None, 140, posts_u=(-2.7, -1.35, 1.35, 2.7))
    else:
        gable_tf(Fg, half, ze, zr_at, None, 140, posts_u=(-2.7, -1.35, 1.35, 2.7))
    for u in (-2.0, 2.0):
        pane(Fg, u, 0.9, ze + 1.0, ze + 2.7, u > 0)
        cross(Fg, u, 0.9, ze + 1.0, ze + 2.7, v1=0.12)
        lbox(Fg, u - 0.6, u + 0.6, 0.0, 0.36, ze + 0.75, ze + 1.0, 'Wood')
    lbox(Fg, -2.6, 2.6, 0.0, 0.18, ze + 3.4, ze + 3.7, 'Wood')
    pane(Fg, 0.0, 1.1, ze + 4.3, ze + 6.0, True)
    cross(Fg, 0.0, 1.1, ze + 4.3, ze + 6.0, v1=0.12)
    lbox(Fg, -0.75, 0.75, 0.0, 0.36, ze + 4.05, ze + 4.3, 'Wood')
    for s in (-1, 1):
        lbox(Fg, s * 0.72 - 0.14, s * 0.72 + 0.14, 0.0, 0.18, ze + 3.7, ze + 6.3, 'Wood', top=False, bottom=False)
    lbox(Fg, -0.85, 0.85, 0.0, 0.18, ze + 6.0, ze + 6.3, 'Wood')
    for s in (-1, 1):   # bargeboards up to the hip
        beam((s * (W / 2 - 0.15), yfr + 0.25, ze - 0.1), (s * ah, yfr + 0.25, zr - k * ah - 0.2), 0.28, 0.5, 'Wood', up=(0, 1, 0))
    # back gable
    Fb = frames(W, y1)['B']
    prism(Fb, [(-half, ze), (half, ze), (0.0, zr - 0.2)], -0.15, 0.0, 'Plaster', back=False)
    gable_tf(Fb, half, ze, lambda u: zr - k * abs(u), None, 141, posts_u=(-1.6, 1.6))
    pane(Fb, 0.0, 0.9, ze + 2.0, ze + 3.5, False)
    chimney(2.2, 4.6, ze + 3.0, zr + 1.2, w=1.1, d=0.95)


# ================================================================================================ v2 HOUSES
def cornice(F, u0, u1, z, d=0.4, h=0.45, m='StoneL'):
    lbox(F, u0, u1, 0.0, d * 0.55, z - h, z - h * 0.45, m)
    lbox(F, u0, u1, 0.0, d, z - h * 0.45, z, m, back=False)


def niche(F, u, w, z0, z1):
    """Blind pointed niche: a dark recess panel under a light stone hood (masonry gables)."""
    pts = [(u - w / 2, z0), (u + w / 2, z0), (u + w / 2, z1), (u, z1 + w * 0.6), (u - w / 2, z1)]
    prism(F, pts, 0.0, 0.05, 'StoneD', back=False)
    lbox(F, u - w / 2 - 0.12, u + w / 2 + 0.12, 0.0, 0.16, z0 - 0.2, z0, 'StoneL')


def back_v2(W, z_top):
    """Back of an arcade house: plank yard door, a small window, quoins, a cornice under the eaves."""
    Fb = frame((0, 8.0, 0), (-1, 0, 0), (0, 1, 0))
    plank_door(Fb, W / 4, 2.0, 4.0, False, v_face=0.08)
    lbox(Fb, W / 4 - 1.25, W / 4 + 1.25, 0.0, 0.2, 4.0, 4.35, 'StoneL')
    pane(Fb, -W / 4, 1.1, 2.4, 4.0, False, v=0.02)
    stone_frame(Fb, -W / 4, 1.1, 2.4, 4.0, fw=0.2, d=0.15, simple=True)
    quoins(Fb, -W / 2, -1, 0.0, GF, d=0.12, long=1.0, short=0.6, h=0.95)
    quoins(Fb, W / 2, 1, 0.0, GF, d=0.12, long=1.0, short=0.6, h=0.95)
    cornice(Fb, -W / 2, W / 2, GF + 0.35, d=0.25, h=0.3)
    cornice(Fb, -W / 2, W / 2, z_top + 0.3, d=0.35, h=0.4)


def win_v2(F, u, w, a, b, lit, shut, flower, seed, key=False):
    pane(F, u, w, a, b, lit, v=0.02)
    cross(F, u, w, a, b, v1=0.1)
    stone_frame(F, u, w, a, b, fw=0.26, d=0.2, key=key)
    if shut:
        shutters(F, u, w, a, b, gap=0.28, v=0.0)
    if flower:
        flowerbox(F, u, w, a - 0.28, seed)


def arcade(W, arches, seed, sign_u=None):
    """Ground-floor arcade (podcienie) open at both ends to the neighbours: piers and round arches on the street
    line y = -8, a beamed ceiling, the shop front 3.2 studs back with a plank door, a lit shop window and a lantern."""
    yA, yS = -8.0, -4.6
    Fr = frame((0, yA, 0), (1, 0, 0), (0, -1, 0))
    # shop front block (the ground floor behind the arcade)
    box(-W / 2, W / 2, yS, 8.0, -0.8, GF, 'Stone', skip=(1,))
    box(-W / 2 - 0.02, W / 2 + 0.02, yA - 0.2, 8.02, -0.8, 0.0, 'StoneD', skip=(1,))
    # floor of the arcade sits on the plinth's top (z = 0)
    pier = 0.9
    n = len(arches)
    span = (W - pier * (n + 1)) / n
    r = span / 2
    sp = GF - 0.65 - r
    pts_u = [-W / 2 + pier / 2 + k * (span + pier) for k in range(n + 1)]
    depth = 1.0
    for k, pu in enumerate(pts_u):
        pw = pier / 2 if k in (0, n) else pier / 2
        u0 = pu - pw
        u1 = pu + pw
        lbox(Fr, u0, u1, -depth, 0.12, 0.0, sp, 'Stone', back=True, bottom=False)
        e0, e1 = max(u0 - 0.12, -W / 2), min(u1 + 0.12, W / 2)
        lbox(Fr, e0, e1, -depth - 0.1, 0.24, 0.0, 0.5, 'StoneD', back=True, bottom=False)
        lbox(Fr, e0, e1, -depth - 0.08, 0.22, sp - 0.3, sp, 'StoneL', back=True)
    for k in range(n):
        cu = -W / 2 + pier + span / 2 + k * (span + pier)
        voussoirs(Fr, cu, r, r + 0.45, sp, -depth, 0.14, 7, 'StoneL', 'Stone', key=0.2)
        # spandrels left / right of the arch up to the storey line
        for s in (-1, 1):
            pts = [(cu + s * (r + 0.45), sp), (cu + s * (r + 0.45 + pier / 2), sp), (cu + s * (r + 0.45 + pier / 2), GF),
                   (cu, GF)]
            for j in range(6, 0, -1):
                a = math.pi / 2 * j / 6
                pts.append((cu + s * (r + 0.45) * math.cos(a), sp + (r + 0.45) * math.sin(a)))
            pts = pts if s > 0 else list(reversed(pts))
            prism(Fr, pts, -depth, 0.0, 'Stone', back=True)
        # the arch's soffit (barrel under the voussoirs)
        for j in range(6):
            a0, a1 = math.pi * j / 6, math.pi * (j + 1) / 6
            P = []
            for v in (-depth, -0.0):
                for (rr, aa) in ((r, a0), (r, a1)):
                    P.append(Fr @ Vector((cu + rr * math.cos(aa), v, sp + rr * math.sin(aa))))
            bm = bmf('Stone')
            vs = [bm.verts.new(p) for p in (P[0], P[1], P[3], P[2])]
            _orient(bm, vs, Fr @ Vector((cu, -depth / 2, sp - 1.0)) * 0 + Fr @ Vector((cu, -depth / 2, sp)))
    # ceiling of the arcade with beams
    box(-W / 2, W / 2, yA + depth, yS, GF - 0.45, GF, 'Wood', skip=(1,))
    for u in [pu for pu in pts_u]:
        box(u - 0.2, u + 0.2, yA + depth, yS, GF - 0.85, GF - 0.45, 'Wood', skip=(1,))
    # shop front
    Fs = frame((0, yS, 0), (1, 0, 0), (0, -1, 0))
    door_u = -W / 4 if W > 9 else -1.6
    shop_u = W / 4 if W > 9 else 1.9
    shop_w = 3.0 if W > 9 else 2.0
    plank_door(Fs, door_u, 2.2, 4.3, True, v_face=0.08)
    lbox(Fs, door_u - 1.5, door_u - 1.1, 0.0, 0.2, 0.0, 3.2, 'StoneL', bottom=False)
    lbox(Fs, door_u + 1.1, door_u + 1.5, 0.0, 0.2, 0.0, 3.2, 'StoneL', bottom=False)
    voussoirs(Fs, door_u, 1.1, 1.5, 3.2, 0.0, 0.2, 5, 'StoneL', 'Stone', key=0.15)
    pane(Fs, shop_u, shop_w, 1.3, 4.0, True, v=0.02)
    lbox(Fs, shop_u - 0.07, shop_u + 0.07, -0.08, 0.1, 1.3, 4.0, 'Wood')
    lbox(Fs, shop_u - shop_w / 2, shop_u + shop_w / 2, -0.08, 0.1, 2.9, 3.04, 'Wood')
    stone_frame(Fs, shop_u, shop_w, 1.3, 4.0, fw=0.26, d=0.18)
    lbox(Fs, shop_u - shop_w / 2, shop_u + shop_w / 2, 0.3, 0.95, 0.95, 1.1, 'Door', back=True)
    # hanging lantern in every bay
    for k in range(n):
        cu = -W / 2 + pier + span / 2 + k * (span + pier)
        yl = (yA + depth + yS) / 2
        box(cu - 0.03, cu + 0.03, yl - 0.03, yl + 0.03, GF - 1.6, GF - 0.85, 'Metal')
        box(cu - 0.25, cu + 0.25, yl - 0.25, yl + 0.25, GF - 2.25, GF - 1.6, 'Glow')
        box(cu - 0.32, cu + 0.32, yl - 0.32, yl + 0.32, GF - 1.6, GF - 1.48, 'Metal')
    return Fr


def storey_v2(W, z0, z1, wins, seed, back_n=2, side_win=False, key=False):
    """Plastered masonry storey flush with the street line: front windows with stone frames, back and sides plain."""
    box(-W / 2, W / 2, -8.0, 8.0, z0, z1, 'Plaster', skip=(1,))
    fr = frames(W, -8.0)
    for k, (u, w, lit, shut, flw) in enumerate(wins):
        win_v2(fr['F'], u, w, z0 + 1.45, z1 - 1.0, lit, shut, flw, seed + k, key=key)
    Fb = fr['B']
    for k in range(back_n):
        u = -W / 4 + k * W / 2 if back_n == 2 else 0.0
        pane(Fb, u, 1.3, z0 + 1.6, z1 - 1.3, k == 0 and seed % 2 == 0, v=0.02)
        stone_frame(Fb, u, 1.3, z0 + 1.6, z1 - 1.3, fw=0.22, d=0.15, simple=True)
    if side_win:
        for key_ in ('L', 'R'):
            pane(fr[key_], 3.0 if key_ == 'L' else -3.0, 0.9, z0 + 1.8, z1 - 1.4, False, v=0.02)
            stone_frame(fr[key_], 3.0 if key_ == 'L' else -3.0, 0.9, z0 + 1.8, z1 - 1.4, fw=0.2, d=0.14, simple=True)


def front_quoins(W, z0, z1):
    Fr = frame((0, -8.0, 0), (1, 0, 0), (0, -1, 0))
    quoins(Fr, -W / 2, -1, z0, z1, d=0.16, long=1.0, short=0.6, h=0.95)
    quoins(Fr, W / 2, 1, z0, z1, d=0.16, long=1.0, short=0.6, h=0.95)


def crow_gable(F, half, z0, H, n, v0, v1, m='Plaster', cap='StoneL', finial=True):
    """Crow-stepped gable wall in frame F (u across, z up), base half width `half` at z0, rake height H."""
    sw = half / (n + 0.5)
    pts = [(-half, z0)]
    tops = []
    for i in range(n):
        u_in = -half + (i + 1) * sw
        zt = z0 + H * (1 - abs(u_in) / half) + 0.7
        u_out = -half + i * sw
        pts += [(u_out, zt), (u_in, zt)]
        tops.append((u_out, u_in, zt))
    zc = z0 + H + 1.2
    pts += [(-sw / 2, zc), (sw / 2, zc)]
    tops.append((-sw / 2, sw / 2, zc))
    for i in reversed(range(n)):
        u_in = half - (i + 1) * sw
        zt = z0 + H * (1 - abs(u_in) / half) + 0.7
        u_out = half - i * sw
        pts += [(u_in, zt), (u_out, zt)]
        tops.append((u_in, u_out, zt))
    pts += [(half, z0)]
    prism(F, pts, v0, v1, m, back=True)
    for (ua, ub, zt) in tops:
        lbox(F, max(min(ua, ub) - 0.12, -half), min(max(ua, ub) + 0.12, half), v0 - 0.12, v1 + 0.12, zt, zt + 0.3, cap,
             back=True)
    if finial:
        lbox(F, -0.3, 0.3, (v0 + v1) / 2 - 0.3, (v0 + v1) / 2 + 0.3, zc + 0.3, zc + 1.1, cap, back=True)
        cone(F @ Vector((0, (v0 + v1) / 2, zc + 1.1)), 0.32, 0.9, cap, seg=4, rot=math.pi / 4)
    return pts


def house_3f_v2():
    W = 12.0
    z1, z2, z3 = GF, GF + 5.75, GF + 11.5
    ze, zr = z3, z3 + 9.6
    Fr = arcade(W, (0, 1), 201)
    front_quoins(W, GF, z3)
    storey_v2(W, z1, z2, [(-3.7, 1.5, True, True, True), (0.0, 1.5, False, False, False), (3.7, 1.5, True, True, True)],
              210, key=True)
    storey_v2(W, z2, z3, [(-3.7, 1.5, False, True, False), (0.0, 1.5, True, False, True), (3.7, 1.5, True, True, False)],
              220)
    F = frame((0, -8.0, 0), (1, 0, 0), (0, -1, 0))
    cornice(F, -W / 2, W / 2, z1 + 0.35, d=0.3, h=0.35)
    cornice(F, -W / 2, W / 2, z2 + 0.3, d=0.25, h=0.3)
    cornice(F, -W / 2, W / 2, z3 + 0.45, d=0.45, h=0.5)
    # roof along y between two masonry gables (front crow-stepped, back plain with coping)
    for s in (-1, 1):
        roof_side((1, 0, 0), (0, 1, 0), (0, 0, 0), W / 2 - 0.3, ze + 0.2, zr, -7.6, 7.6, s, strips=9)
    box(-0.26, 0.26, -7.6, 7.6, zr - 0.2, zr + 0.2, 'RoofS', skip=(0,))
    pts = crow_gable(F, W / 2, ze + 0.45, zr - ze - 0.2, 4, -0.0, 0.85, m='Stone')
    # gable windows: two small lit, one oculus-like square, a blind niche
    Fg = frame((0, -8.0, 0), (1, 0, 0), (0, -1, 0))
    for u in (-2.6, 2.6):
        win_v2(Fg, u, 1.1, ze + 1.3, ze + 3.0, u < 0, False, False, 0)
    win_v2(Fg, 0.0, 1.0, ze + 4.3, ze + 5.9, True, False, False, 0)
    niche(Fg, 0.0, 0.8, ze + 7.0, ze + 7.9)
    for u in (-1.55, 1.55):
        niche(Fg, u, 0.7, ze + 4.3, ze + 5.6)
    lbox(Fg, -3.9, 3.9, 0.0, 0.22, ze + 3.55, ze + 3.85, 'StoneL')
    back_v2(W, z3)
    Fb = frame((0, 8.0, 0), (-1, 0, 0), (0, 1, 0))
    prism(Fb, [(-W / 2, ze), (W / 2, ze), (0.0, zr + 0.4)], 0.0, -0.8, 'Plaster', back=True)
    kk = (zr + 0.4 - ze) / (W / 2)
    for s in (-1, 1):
        beam((s * (W / 2 - 0.5), 7.6, ze + 0.1), (0.0, 7.6, zr + 0.55), 0.5, 0.95, 'StoneL', up=(0, 1, 0))
    pane(Fb, 0.0, 1.0, ze + 2.0, ze + 3.6, False, v=0.02)
    chimney(-4.2, 4.0, ze + 0.5, zr - 1.0)
    # the craftsman's sign hanging into the street from the arcade's front, the key-maker's loaf... the baker
    signboard(F, -5.7, GF + 1.6, reach=2.6, emblem='bread')


def house_2f_v2():
    W = 12.0
    z1, z2 = GF, 12.0
    ze, zr = z2, z2 + 8.2
    arcade(W, (0, 1), 301)
    front_quoins(W, GF, z2)
    storey_v2(W, z1, z2, [(-4.1, 1.4, True, True, False), (-1.4, 1.4, False, False, True), (1.4, 1.4, True, False, True),
                          (4.1, 1.4, True, True, False)], 310, key=True)
    F = frame((0, -8.0, 0), (1, 0, 0), (0, -1, 0))
    cornice(F, -W / 2, W / 2, z1 + 0.35, d=0.3, h=0.35)
    cornice(F, -W / 2, W / 2, z2 + 0.5, d=0.55, h=0.55)
    hd = 8.0 + 0.7
    kk = (zr - ze) / 8.0
    for s in (-1, 1):
        roof_side((0, 1, 0), (1, 0, 0), (0, 0, 0), hd, zr - kk * hd + 0.2, zr, -W / 2, W / 2, s, strips=8)
    box(-W / 2, W / 2, -0.26, 0.26, zr - 0.2, zr + 0.2, 'RoofS', skip=(0,))
    # side gables: plaster with stone coping
    for key in ('L', 'R'):
        Fs = frames(W, -8.0)[key]
        prism(Fs, [(-8.0, ze), (8.0, ze), (0.0, zr + 0.3)], -0.6, 0.0, 'Plaster', back=False)
        for s in (-1, 1):
            beam(Fs @ Vector((s * 8.0, -0.4, ze + 0.05)), Fs @ Vector((0.0, -0.4, zr + 0.45)), 0.5, 0.6, 'StoneL',
                 up=tuple(Fs.col[1][:3]))
    # crow-stepped wall dormer in the middle, a loading door with a hoist
    dh = 3.0
    dze = z2 + 3.4
    box(-dh, dh, -8.0, -3.0, z2, dze, 'Plaster', skip=(0,))
    crow_gable(F, dh, dze, 3.0, 2, 0.0, 0.7, m='Stone', finial=True)
    lbox(F, -dh - 0.1, dh + 0.1, 0.0, 0.3, z2 + 0.5, z2 + 0.8, 'StoneL', back=True)
    for u in (-1.6, 1.6):
        win_v2(F, u, 1.0, z2 + 1.4, z2 + 3.0, True, False, False, 0)
    lbox(F, -0.75, 0.75, -0.05, 0.08, z2 + 1.0, z2 + 3.4, 'Door')
    stone_frame(F, 0.0, 1.5, z2 + 1.0, z2 + 3.4, fw=0.22, d=0.2)
    pane(F, 0.0, 0.8, dze + 1.2, dze + 2.4, True)
    stone_frame(F, 0.0, 0.8, dze + 1.2, dze + 2.4, fw=0.2, d=0.18)
    for s in (-1, 1):   # the dormer's roof behind its gable
        roof_side((1, 0, 0), (0, 1, 0), (0, 0, 0), dh, dze, dze + 2.9, -7.3, -1.8, s, th=0.3, strips=3)
    lbox(F, -0.2, 0.2, 0.0, 2.3, dze + 0.3, dze + 0.7, 'Wood')
    lbox(F, -0.035, 0.035, 2.0, 2.06, z2 + 3.0, dze + 0.3, 'Metal', back=True)
    lbox(F, -0.14, 0.14, 1.93, 2.13, z2 + 2.7, z2 + 3.0, 'Metal', back=True)
    back_v2(W, z2)
    chimney(-3.8, 3.0, zr - kk * 3.0 - 1.0, zr + 1.5)
    chimney(3.8, 3.0, zr - kk * 3.0 - 1.0, zr + 1.2, w=1.0)


def house_nw_v2():
    W = 8.0
    z1, z2 = GF, 12.0
    ze, zr = z2, z2 + 11.0
    arcade(W, (0,), 401)
    front_quoins(W, GF, z2)
    storey_v2(W, z1, z2, [(-2.0, 1.3, True, True, True), (2.0, 1.3, False, True, False)], 410, back_n=1, side_win=False,
              key=True)
    F = frame((0, -8.0, 0), (1, 0, 0), (0, -1, 0))
    cornice(F, -W / 2, W / 2, z1 + 0.35, d=0.3, h=0.35)
    cornice(F, -W / 2, W / 2, z2 + 0.4, d=0.4, h=0.45)
    for s in (-1, 1):
        roof_side((1, 0, 0), (0, 1, 0), (0, 0, 0), W / 2 - 0.3, ze + 0.2, zr - 0.3, -7.4, 7.4, s, strips=10)
    box(-0.24, 0.24, -7.4, 7.4, zr - 0.5, zr - 0.1, 'RoofS', skip=(0,))
    # Gothic gable: plaster triangle above the cornice, stone coping on the rakes, corner pinnacles and a top finial
    zg0 = ze + 0.4
    H = zr + 0.8 - zg0
    prism(F, [(-W / 2, zg0), (W / 2, zg0), (0.0, zg0 + H)], 0.0, 0.8, 'Stone', back=True)
    for s in (-1, 1):
        beam(F @ Vector((s * (W / 2 - 0.45), 0.4, zg0 + 0.55)), F @ Vector((0.0, 0.4, zg0 + H + 0.35)), 1.05, 0.5,
             'StoneL', up=(0, -1, 0))
        # corner pinnacle
        lbox(F, s * W / 2 - (0.75 if s > 0 else 0), s * W / 2 + (0.75 if s < 0 else 0), -0.15, 0.95, zg0, zg0 + 1.6,
             'StoneL', back=True)
        cone(F @ Vector((s * (W / 2 - 0.375), 0.4, zg0 + 1.6)), 0.5, 1.6, 'StoneL', seg=4, rot=math.pi / 4)
    lbox(F, -0.4, 0.4, 0.0, 0.8, zg0 + H + 0.2, zg0 + H + 1.2, 'StoneL', back=True)
    cone(F @ Vector((0.0, 0.4, zg0 + H + 1.2)), 0.45, 1.5, 'StoneL', seg=4, rot=math.pi / 4)
    # lit lancet pair and a round oculus up in the gable, blind niches
    for u in (-1.2, 1.2):
        win_v2(F, u, 0.9, zg0 + 1.1, zg0 + 3.3, u < 0, False, False, 0)
    oc_z = zg0 + 5.6
    pts = [(0.75 * math.cos(2 * math.pi * j / 10), oc_z + 0.75 * math.sin(2 * math.pi * j / 10)) for j in range(10)]
    prism(F, pts, -0.05, 0.12, 'StoneL', back=False)
    pts = [(0.5 * math.cos(2 * math.pi * j / 10), oc_z + 0.5 * math.sin(2 * math.pi * j / 10)) for j in range(10)]
    prism(F, pts, 0.12, 0.16, 'Glow', back=False)
    lbox(F, -0.06, 0.06, 0.1, 0.2, oc_z - 0.5, oc_z + 0.5, 'Wood')
    lbox(F, -0.5, 0.5, 0.1, 0.2, oc_z - 0.06, oc_z + 0.06, 'Wood')
    for s in (-1, 1):
        niche(F, s * 1.5, 0.6, oc_z - 0.8, oc_z + 0.4)
    lbox(F, -2.6, 2.6, 0.0, 0.22, zg0 + 3.85, zg0 + 4.15, 'StoneL')
    back_v2(W, z2)
    Fb = frame((0, 8.0, 0), (-1, 0, 0), (0, 1, 0))
    prism(Fb, [(-W / 2, ze), (W / 2, ze), (0.0, zr + 0.2)], 0.0, -0.7, 'Plaster', back=True)
    for s in (-1, 1):
        beam((s * (W / 2 - 0.45), 7.65, ze + 0.1), (0.0, 7.65, zr + 0.35), 0.45, 0.85, 'StoneL', up=(0, 1, 0))
    pane(Fb, 0.0, 0.9, ze + 2.0, ze + 3.6, False, v=0.02)
    chimney(2.4, 3.5, ze + 2.0, zr - 0.4, w=1.0, d=0.9)


# ================================================================================================ assemble
HOUSES = [  # (model id, prefix, x offset in the row, builder)
    ('city_townhouse_3f', 't3f', -10.0, house_3f_v2 if V2 else house_3f_v1),
    ('city_townhouse_2f', 't2f', 2.0, house_2f_v2 if V2 else house_2f_v1),
    ('city_townhouse_narrow', 'tnw', 12.0, house_nw_v2 if V2 else house_nw_v1),
]
REPORT = []
ALL = []
for (mid, pfx, xo, fn) in HOUSES:
    CUR[0] = pfx
    fn()
    parent = bpy.data.objects.new(mid, None)
    parent.empty_display_size = 2.0
    bpy.context.scene.collection.objects.link(parent)
    parent.location = (xo, 0.0, 0.0)
    ALL.append(parent)
    tri = 0
    meshes = 0
    for (h, m), bm in list(BMS.items()):
        if h != pfx or not bm.faces:
            continue
        dead = [f for f in bm.faces if f.normal.z < -0.98 and f.calc_center_median().z < 0.05]
        bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
        name = '%s_%s' % (pfx, PAL[m][1])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        me.materials.append(get_mat(pfx, m))
        for p in me.polygons:
            p.use_smooth = False
        o.parent = parent
        ALL.append(o)
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        tri += n
        meshes += 1
        print('  %-44s %5d' % (name, n))
    vs = [v.co for o in ALL if o.type == 'MESH' and o.parent == parent for v in o.data.vertices]
    lo = [round(min(v[i] for v in vs), 2) for i in range(3)]
    hi = [round(max(v[i] for v in vs), 2) for i in range(3)]
    REPORT.append((mid, tri, meshes, lo, hi))
    print('HOUSE %-24s tris %5d meshes %2d bounds %s %s' % (mid, tri, meshes, lo, hi))

for o in bpy.data.objects:
    o.select_set(o in ALL)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VERSION + '.glb'), export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=True)
print('EXPORTED', VERSION + '.glb')


# ================================================================================================ render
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
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = hexcol(zenith)
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength


def r_mat(name, col, rough=0.95, emit=None, es=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexcol(col)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = hexcol(emit)
        b.inputs['Emission Strength'].default_value = es
    return m


def r_obj(bm, m):
    me = bpy.data.meshes.new('r')
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('r', me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    return o


def render_extras():
    rr = random.Random(5)
    cob = r_mat('cob', '#7E7B76')
    side = r_mat('side', '#5E5C59')
    grass = r_mat('grass', '#3F6136')
    pine = r_mat('pine', '#203C2A', 0.9)
    trunk = r_mat('trunk', '#2A1E16')
    mount = r_mat('mount', '#2C3448', 1.0)
    snow = r_mat('snow', '#DCE5F0', 0.8)
    metal = r_mat('metal', '#1E1E22', 0.5)
    glow = r_mat('glow', '#FFB35C', 0.5, '#FFB35C', 6.0)
    # street: cobbles with joints (a grid of slightly raised setts), a gutter, grass far off
    b = bmesh.new()
    for i in range(-36, 36):
        for j in range(0, 22):
            x0 = i * 1.1 + (0.55 if j % 2 else 0.0)
            y0 = -8.4 - j * 1.1
            h = rr.uniform(0.0, 0.06)
            bmesh.ops.create_cube(b, size=1.0, matrix=T(x0, y0, -0.12 + h) @ Matrix.Diagonal((1.0, 1.0, 0.24, 1.0)))
    r_obj(b, cob)
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0, matrix=T(0, -20, -0.35) @ Matrix.Diagonal((400, 400, 0.5, 1.0)))
    r_obj(b, side)
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0, matrix=T(0, 60, -0.3) @ Matrix.Diagonal((400, 96, 0.5, 1.0)))
    r_obj(b, grass)
    # street lantern posts in front
    for x in (-22.0, 24.0):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1.0, matrix=T(x, -23.0, 3.0) @ Matrix.Diagonal((0.35, 0.35, 6.0, 1.0)))
        bmesh.ops.create_cube(b, size=1.0, matrix=T(x, -23.0, 6.6) @ Matrix.Diagonal((0.9, 0.9, 0.2, 1.0)))
        r_obj(b, metal)
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1.0, matrix=T(x, -23.0, 6.1) @ Matrix.Diagonal((0.6, 0.6, 0.8, 1.0)))
        r_obj(b, glow)
        add_light((x, -23.0, 6.0), 400)
    # pines behind, peaks on the horizon
    b = bmesh.new()
    bt = bmesh.new()
    for k in range(60):
        x, y = rr.uniform(-140, 140), rr.uniform(42, 130)
        h = rr.uniform(14, 26)
        bmesh.ops.create_cone(bt, cap_ends=True, segments=5, radius1=0.5, radius2=0.4, depth=h * 0.3,
                              matrix=T(x, y, h * 0.15))
        for j in range(3):
            bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * (0.22 - j * 0.05), radius2=0.0,
                                  depth=h * 0.38, matrix=T(x, y, h * (0.18 + j * 0.24) + h * 0.19))
    r_obj(b, pine)
    r_obj(bt, trunk)
    for k, (x, y, r_, h) in enumerate(((-420, 700, 260, 430), (-120, 820, 300, 560), (240, 760, 260, 480),
                                       (560, 640, 240, 380), (-720, 560, 230, 340), (820, 480, 220, 320),
                                       (-900, -100, 260, 380), (900, -200, 260, 400), (300, -800, 280, 420),
                                       (-300, -760, 260, 460), (-600, -500, 240, 360), (650, -560, 250, 400))):
        for m_, f, zf in ((mount, 1.0, 0.0), (snow, 0.36, 0.64)):
            b = bmesh.new()
            n_ = 11
            ring = [b.verts.new((x + math.cos(2 * math.pi * i / n_) * r_ * f * random.Random(k * 31 + i).uniform(0.6, 1.2),
                                 y + math.sin(2 * math.pi * i / n_) * r_ * f * random.Random(k * 31 + i).uniform(0.6, 1.2),
                                 h * zf - 10 + (1.5 if zf else 0.0))) for i in range(n_)]
            tip = b.verts.new((x, y, h - 10 + 1.0 + (1.5 if zf else 0.0)))
            for i in range(n_):
                b.faces.new((ring[i], ring[(i + 1) % n_], tip))
            r_obj(b, m_)
    # a player for scale (5.5 studs) in front of the narrow house
    skin = r_mat('skin', '#9A9488')
    cloak = r_mat('cloak', '#2F4652')
    for (fx, fy) in ((7.0, -12.5),):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1.0, matrix=T(fx, fy, 1.0) @ Matrix.Diagonal((1.6, 0.9, 2.0, 1.0)))
        bmesh.ops.create_cube(b, size=1.0, matrix=T(fx, fy, 2.95) @ Matrix.Diagonal((1.8, 1.0, 1.9, 1.0)))
        r_obj(b, cloak)
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1.0, matrix=T(fx, fy, 4.5) @ Matrix.Diagonal((1.0, 1.0, 1.0, 1.0)))
        r_obj(b, skin)


def add_light(loc, e, color=(1.0, 0.73, 0.43), size=0.6):
    ld = bpy.data.lights.new('pl', 'POINT')
    ld.energy = e
    ld.color = color
    ld.shadow_soft_size = size
    o = bpy.data.objects.new('pl', ld)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)


def render(shot):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'        # Eevee needs EGL, which the cloud container has not
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '40'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    sc.view_settings.view_transform = 'AgX' if os.environ.get('AGX') else 'Standard'
    world = bpy.data.worlds.new('w')
    sc.world = world
    world_gradient(world, '#141C30', '#4A5A7E', 1.0)
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_end = 3000
    render_extras()
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = float(os.environ.get('SUN', '1.1'))
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun_d.angle = math.radians(3)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(76), 0, math.radians(-125))
    fill_d = bpy.data.lights.new('fill', 'SUN')
    fill_d.energy = 0.45
    fill_d.color = (0.55, 0.62, 0.85)
    fill = bpy.data.objects.new('fill', fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(35), 0, math.radians(20))
    # warm spill from the lit windows (render only; the model carries no lights)
    for (mid, pfx, xo, fn) in HOUSES:
        add_light((xo, -11.0, 3.5), 110)
        add_light((xo, -11.5, 9.5), 70)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.35'))
    if shot == 1:
        cam.location = (-18.0, -47.0, 7.0)
        target = Vector((1.5, 0.0, 12.5))
        cam_d.lens = 25
    elif shot == 2 and V3:   # back-left: the framed left side of the 3-storey house and the backs
        cam.location = (-38.0, 30.0, 17.0)
        target = Vector((-3.0, 0.0, 11.0))
        cam_d.lens = 24
    elif shot == 2:
        cam.location = (30.0, 34.0, 17.0)
        target = Vector((0.0, 0.0, 11.0))
        cam_d.lens = 24
    else:
        cam.location = (6.0, -44.0, 33.0)
        target = Vector((1.0, 0.0, 9.0))
        cam_d.lens = 26
    if os.environ.get('CAM'):
        v = [float(t) for t in os.environ['CAM'].split(',')]
        cam.location, target, cam_d.lens = tuple(v[:3]), Vector(v[3:6]), v[6]
    d = target - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, os.environ.get('OUT', '%s_%d.png' % (VERSION, shot)))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)


if MODE == 'render':
    render(int(sys.argv[3]))
if os.environ.get('DIAG'):
    for o in ALL:
        if o.type == 'MESH':
            mx = max(abs(v.co.x) for v in o.data.vertices)
            print('DIAG %-40s maxabsx %.2f' % (o.name, mx), sorted({(round(v.co.y,1), round(v.co.z,1)) for v in o.data.vertices if abs(v.co.x) > mx - 0.01})[:4])
