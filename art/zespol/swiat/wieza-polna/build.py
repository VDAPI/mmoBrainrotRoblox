"""Wieża Polna v01 (swiat.wieza-polna): the city watch's field outpost where the grain fields meet the wild Meadows.

A slender stone watchtower (9 x 9 shaft to 24) with a timber lookout deck (12.4 x 12.4 at z 26) under a red shingle
hip roof, reached by an outside timber stair that winds once round the shaft (4 flights, corner landings). On the
deck: the watch bell, a horn on pegs, spears; on the roof peak the iron signal lantern. City colours (gold rhombus
on navy, a sheaf of grain for the field watch; invented) on a long banner. Beside it a low field gate in a stone
wall topped with hedge, a timber lantern arch over the road (15 clear, 12.6 under the lanterns), a guard shelter
with a bench and a spear rack, a small hay cart, and a carved teleport standing stone on a stepped plinth with a
glowing rune ring (invented glyphs).

Units: 1 Blender unit = 1 stud. Origin = road centre in the gate, ground level. Road along Y: the fields (city
side) at -Y, the Meadows at +Y. Blender Z up, GLB Y up. Separate objects per piece (polna_<piece>, emissives in
polna_<piece>_swiatlo), each with its pivot on the ground at its own base, so they can be placed at 2-3 sites.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 32] [--shots 123]

Writes <ver>.glb and <ver>_1.png (from the fields toward the meadow), <ver>_2.png (3/4 overview), <ver>_3.png
(player height on the lookout, 5-stud figure). Ground, fields, meadow, hills, mountains and figures are render-only.
"""
import math
import os
import random
import sys


import bpy  # noqa: E402  (first: it provides bmesh and mathutils)
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '32'))
RENDER = '--no-render' not in argv

R = random.Random(20261217)


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: one bmesh per material
BM = {}


G = 'wieza'          # current group (one reusable object per group)


def bm(m):
    k = G + ':' + m
    if k not in BM:
        BM[k] = bmesh.new()
    return BM[k]


def merge(src, m):
    b = bm(m)
    mp = {v: b.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def beam(m, a, b_, t, w=None):
    """A square timber from point a to point b, t thick (w wide)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4()
    hx, hy = w / 2, t / 2
    pts = [(sx * hx, sy * hy, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0)):
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(a), r * math.sin(a), 0))
        if r2 > 0:
            pts.append((r2 * math.cos(a), r2 * math.sin(a), h))
    if r2 <= 0:
        pts.append((0, 0, h))
    hull(m, pts, mtx(c, rot))


def prism(m, pts2, depth, M):
    """A flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


def rock(m, c, s, seed, n=13, flat=0.0):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, 2 * math.pi)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.72, 1.0)
        pz = z * k
        if flat and pz < -flat:
            pz = -flat
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))))


def lantern(c, bracket=None, size=1.0, light=True):
    x, y, z = c
    s = size
    if bracket is not None:
        bx, by, bz = bracket
        beam('metal', (bx, by, bz + 0.9 * s), (x, y, bz + 0.9 * s), 0.22 * s)
        beam('metal', (bx, by, bz - 0.4 * s), (x + (bx - x) * 0.2, y + (by - y) * 0.2, bz + 0.9 * s), 0.18 * s)
        beam('metal', (x, y, bz + 0.9 * s), (x, y, z + 0.95 * s), 0.12 * s)
    cyl('metal', (x, y, z + 0.55 * s), 0.62 * s, 0.45 * s, 4, 0.12 * s, (0, 0, math.pi / 4))  # cap
    box('ogien', (x, y, z), (0.7 * s, 0.7 * s, 1.0 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (x + dx * 0.38 * s, y + dy * 0.38 * s, z), (0.12 * s, 0.12 * s, 1.1 * s))
    box('metal', (x, y, z - 0.6 * s), (0.85 * s, 0.85 * s, 0.2 * s))
    if light:
        LIGHTS.append(((x, y, z), 260 * s * s, 18))


LIGHTS = []

def masonry_face(x0, x1, z0, z1, axis, fixed, out, n, seed, skip=()):
    """Stone patches on a wall face: axis 'x' = face perpendicular to Y at y=fixed, outward sign out."""
    rr = random.Random(seed)
    for _ in range(n):
        w = rr.uniform(1.6, 3.0)
        hgt = rr.choice((1.0, 1.2, 1.4))
        u = rr.uniform(x0 + w / 2 + 0.3, x1 - w / 2 - 0.3)
        z = round(rr.uniform(z0 + 0.8, z1 - 0.8) / 1.4) * 1.4
        if any(a0 - w / 2 < u < a1 + w / 2 and b0 < z < b1 for a0, a1, b0, b1 in skip):
            continue
        m = rr.choice(('k_light', 'k_light', 'k_v', 'k_dark'))
        d = rr.uniform(0.12, 0.22)
        if axis == 'x':
            box(m, (u, fixed + out * d / 2, z), (w, d, hgt))
        else:
            box(m, (fixed + out * d / 2, u, z), (d, w, hgt))


def quoins(cx, cy, z0, z1, sx, sy, seed):
    rr = random.Random(seed)
    z, i = z0, 0
    while z < z1 - 0.6:
        hgt = min(1.5, z1 - z)
        lx, ly = (2.6, 1.5) if i % 2 == 0 else (1.5, 2.6)
        m = 'k_light' if rr.random() < 0.85 else 'k_v'
        box(m, (cx - sx * (lx / 2 - 0.25), cy - sy * (ly / 2 - 0.25), z + hgt / 2), (lx, ly, hgt - 0.12))
        z += hgt
        i += 1



def coursed(xc, yc, w, d, z0, z1, seed, hrow=1.15):
    """Coursed ashlar block (pillar/pier): a dark mortar core and rows of slightly proud stones on all faces,
    the joints offset row to row, stones wrapping the corners."""
    rr = random.Random(seed)
    boxr('fuga', xc - w / 2 + 0.05, xc + w / 2 - 0.05, yc - d / 2 + 0.05, yc + d / 2 - 0.05, z0, z1)
    z, row = z0, 0
    while z < z1 - 0.3:
        h = min(hrow + rr.uniform(-0.15, 0.1), z1 - z)
        for axis, L, fixed in (('x', w, d), ('y', d, w)):
            n = 2 if L < 4 else max(2, round(L / 1.8))
            cuts = sorted([-L / 2, L / 2] + [-L / 2 + L * (k + (0.5 if row % 2 else 0.0) + rr.uniform(-0.12, 0.12)) / n
                                            for k in range(1, n)])
            for sgn in (-1, 1):
                for a, b in zip(cuts[:-1], cuts[1:]):
                    if b - a < 0.4:
                        continue
                    m = rr.choice(('k_mid', 'k_v', 'k_v', 'k_light', 'k_light', 'k_dark'))
                    pr = rr.uniform(0.06, 0.16)
                    a2, b2 = a + 0.07, b - 0.07
                    if axis == 'x':
                        boxr(m, xc + a2 - (pr if a <= -L / 2 + 1e-6 else 0), xc + b2 + (pr if b >= L / 2 - 1e-6 else 0),
                             yc + sgn * fixed / 2 - (pr if sgn < 0 else 0.0) - (0 if sgn < 0 else 0.25),
                             yc + sgn * fixed / 2 + (pr if sgn > 0 else 0.0) + (0 if sgn > 0 else 0.25), z + 0.06, z + h - 0.06)
                    else:
                        boxr(m, xc + sgn * fixed / 2 - (pr if sgn < 0 else 0.0) - (0 if sgn < 0 else 0.25),
                             xc + sgn * fixed / 2 + (pr if sgn > 0 else 0.0) + (0 if sgn > 0 else 0.25),
                             yc + a2 + 0.25, yc + b2 - 0.25, z + 0.06, z + h - 0.06)
        z += h
        row += 1


def slit(c, face, h=3.0):
    """Arrow slit; face = (nx, ny) outward normal."""
    nx, ny = face
    x, y, z = c
    rot = (0, 0, 0) if ny else (0, 0, math.pi / 2)
    off = Vector((nx, ny, 0)) * 0.12
    box('szczelina', Vector(c) + off, (0.45, 0.2, h), rot)
    box('szczelina', Vector(c) + off + Vector((0, 0, 0.3)), (1.3, 0.2, 0.4), rot)
    for dz in (-h / 2 - 0.35, h / 2 + 0.35):
        box('k_light', Vector((x, y, z + dz)) + off * 1.4, (1.8, 0.3, 0.7), rot)
    for du in (-0.7, 0.7):
        d = Vector((du, 0, 0)) if ny else Vector((0, du, 0))
        box('k_light', Vector(c) + d + off * 1.4, (0.5, 0.3, h), rot)


def lit_window(c, face, w=1.8, h=2.6):
    """A small warm window in a stone wall with a light stone surround, a sill and a round head."""
    nx, ny = face
    rot = (0, 0, 0) if ny else (0, 0, math.pi / 2)
    off = Vector((nx, ny, 0))
    C = Vector(c)
    box('okno', C + off * 0.1, (w, 0.2, h), rot)
    box('belki', C + off * 0.22, (0.22, 0.2, h), rot)
    box('belki', C + off * 0.22 + Vector((0, 0, 0.2)), (w, 0.2, 0.22), rot)
    for du in (-1, 1):
        d = Vector((du * (w / 2 + 0.3), 0, 0)) if ny else Vector((0, du * (w / 2 + 0.3), 0))
        box('k_light', C + d + off * 0.2, (0.6, 0.35, h + 0.4), rot)
    box('k_light', C + off * 0.25 + Vector((0, 0, h / 2 + 0.45)), (w + 1.4, 0.4, 0.8), rot)
    box('k_dark', C + off * 0.4 + Vector((0, 0, -h / 2 - 0.25)), (w + 1.2, 0.8, 0.45), rot)

def material(name, hexc):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(hexc)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
    if name in ('metal',):
        p.inputs['Metallic'].default_value = 0.6
    if name == 'zloto':
        p.inputs['Metallic'].default_value = 0.8
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m

def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def setup_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('dusk')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp.color_ramp  # Generated Z = view direction z (-1..1): warm band at the horizon, navy above
    stops = [(0.0, '#C98A6A'), (0.05, '#9C8AA0'), (0.16, '#4E5B86'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1





# ---------------------------------------------------------------- palette (style C + the 100-rated swiat kit)
PAL = {
    'k_mid': '#8E8C88', 'k_light': '#A7A49D', 'k_dark': '#5E5C59', 'k_v': '#9A968E', 'fuga': '#3F3D3A',
    'mech': '#3F6136', 'mech2': '#4F6E3C',
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#4E3422', 'tynk': '#D8CFBC',
    'dach': '#7A3F2E', 'listwy': '#552C21', 'kora': '#5A4130', 'sloj': '#C9A574',
    'metal': '#2A2A2E', 'zloto': '#C9A050', 'braz': '#8E6A3A', 'rog': '#D8C8A0', 'sztandar': '#1E2A44',
    'siano': '#D2B260', 'siano2': '#B39250', 'zywoplot': '#3A5C34', 'zywoplot2': '#466B3C',
    'glaz': '#8B8A84', 'glaz2': '#6C6B66', 'szczelina': '#14161E',
    'ogien': '#FFB35C', 'okno': '#F4B862', 'runa': '#A9D2FF',
}
EMIT = {'ogien': 1.6, 'okno': 1.4, 'runa': 2.4}
EMISSIVE = set(EMIT)
ROUGH = {'metal': 0.45, 'zloto': 0.4, 'braz': 0.4, 'sztandar': 0.9}
CTX = {'c_grass': '#557A45', 'c_grass2': '#4A6E3D', 'c_hill': '#4E7040', 'c_hill2': '#5A7C48', 'c_ground': '#6A5A46',
       'c_ground2': '#5F5242', 'c_wheat': '#C4A462', 'c_wheat2': '#A88C52', 'c_wheat3': '#D6BE7C', 'c_stub': '#9C8A5A',
       'c_furrow': '#6B5A3E', 'c_tuft': '#6E8E4E', 'c_tuft2': '#5E7E42', 'c_flower': '#D9C46A', 'c_flower2': '#C9CFE0',
       'c_tree': '#2E5134', 'c_tree2': '#3A5F3A', 'c_trunk': '#3A2D22', 'c_pine': '#24442F', 'c_pine2': '#2B4C35',
       'c_snow': '#DCE5F0', 'c_far': '#3A4660', 'c_far2': '#465373', 'c_man': '#3C4560', 'c_rock': '#6A6862'}

# ---------------------------------------------------------------- layout
TX, TY, TH = -24.0, 2.0, 4.5          # tower shaft 9 x 9: x -28.5..-19.5, y -2.5..6.5
SHAFT = 24.0                          # top of the stone shaft
FZ = 26.0                             # lookout deck walking surface
DX0, DX1, DY0, DY1 = TX - TH - 0.2, TX + TH + 3.2, TY - TH - 0.2, TY + TH + 3.2   # deck 12.4 x 12.4
SW = 3.2                              # outside stair width
GP = 7.5                              # gate: inner faces of the stone pillars at x +-7.5 (15 clear)
PIV = {}                              # pivot (on the ground) of each piece


def emblem(c, size, face_rot, depth=0.12):
    """City arms (invented): a gold rhombus, a navy field inside, three gold ears of grain bound in a sheaf."""
    M = mtx(c, face_rot) @ Matrix.Scale(size, 4)
    d = depth / size
    prism('zloto', [(0, 1.0), (0.72, 0), (0, -1.0), (-0.72, 0)], d, M)
    prism('sztandar', [(0, 0.82), (0.58, 0), (0, -0.82), (-0.58, 0)], d + 0.04, M)
    for k, (dx, ang) in enumerate(((0.0, 0.0), (-0.16, 0.32), (0.16, -0.32))):
        R2 = M @ mtx((dx * 0.4, 0, -0.1), (0, ang, 0))
        prism('zloto', [(-0.035, -0.5), (0.035, -0.5), (0.035, 0.2), (-0.035, 0.2)], d + 0.08, R2)   # stalk
        prism('zloto', [(0, 0.66), (0.11, 0.42), (0.09, 0.2), (0, 0.14), (-0.09, 0.2), (-0.11, 0.42)], d + 0.08, R2)
    prism('zloto', [(-0.2, -0.16), (0.2, -0.16), (0.2, -0.26), (-0.2, -0.26)], d + 0.1, M)      # band


def banner(c, w, h, face_rot, tails=True):
    out = [(-w / 2, 0), (w / 2, 0), (w / 2, -h), (0, -h + 0.6 * w / 2), (-w / 2, -h)] if tails else \
        [(-w / 2, 0), (w / 2, 0), (w / 2, -h), (-w / 2, -h)]
    M = mtx(c, face_rot)
    prism('sztandar', out, 0.18, M)
    beam('metal', M @ Vector((-w / 2 - 0.5, 0, 0.15)), M @ Vector((w / 2 + 0.5, 0, 0.15)), 0.3)
    for sx in (-1, 1):
        hull('zloto', [M @ Vector(p) for p in [(sx * (w / 2 + 0.5), 0, 0.5), (sx * (w / 2 + 0.75), 0, 0.15),
                                                (sx * (w / 2 + 0.5), 0.2, 0.15), (sx * (w / 2 + 0.5), -0.2, 0.15),
                                                (sx * (w / 2 + 0.5), 0, -0.2)]])
    e = 0.22
    prism('zloto', [(-w / 2, -0.25), (w / 2, -0.25), (w / 2, -0.25 - e), (-w / 2, -0.25 - e)], 0.24, M)
    for sx in (-1, 1):
        x0 = sx * (w / 2 - 0.2)
        prism('zloto', [(x0 - e / 2, -0.25), (x0 + e / 2, -0.25), (x0 + e / 2, -h + 0.9), (x0 - e / 2, -h + 0.9)], 0.24, M)
    emblem(M @ Vector((0, -0.2, -h * 0.4)), w * 0.36, face_rot, 0.3)


def shingle_roof(cx, cy, hw, hd, ez, rise, ov=1.3, rows=4):
    """Hip roof (pyramid when hw == hd) with shingle strips, hip beams, a ridge cap."""
    x0, x1, y0, y1 = cx - hw - ov, cx + hw + ov, cy - hd - ov, cy + hd + ov
    top = ez + rise
    r = min(hw, hd) + ov
    px0, px1 = cx - (hw + ov - r), cx + (hw + ov - r)
    py0, py1 = cy - (hd + ov - r), cy + (hd + ov - r)
    for t in (0.0, 0.45):
        hull('dach', [(x0, y0, ez + t), (x1, y0, ez + t), (x1, y1, ez + t), (x0, y1, ez + t),
                      (px0, py0, top + t), (px1, py0, top + t), (px1, py1, top + t), (px0, py1, top + t)])
    # shingle strips on the four slopes
    for k in range(rows):
        t = (k + 0.55) / (rows + 0.4)
        z = ez + 0.45 + rise * t + 0.12
        ax0, ax1 = x0 + (px0 - x0) * t, x1 + (px1 - x1) * t
        ay0, ay1 = y0 + (py0 - y0) * t, y1 + (py1 - y1) * t
        for (a, b) in (((ax0, ay0), (ax1, ay0)), ((ax1, ay0), (ax1, ay1)), ((ax1, ay1), (ax0, ay1)), ((ax0, ay1), (ax0, ay0))):
            beam('listwy', (a[0], a[1], z), (b[0], b[1], z), 0.22, 0.42)
    for (a, b) in (((x0, y0), (px0, py0)), ((x1, y0), (px1, py0)), ((x1, y1), (px1, py1)), ((x0, y1), (px0, py1))):
        beam('belki', (a[0], a[1], ez + 0.55), (b[0], b[1], top + 0.6), 0.45, 0.55)
    return top + 0.6


def gable_roof(x0, x1, y0, y1, ez, rise, axis='y', ov=1.0, rows=4):
    """Two-slope roof; ridge along axis (y or x)."""
    if axis == 'y':
        xm = (x0 + x1) / 2
        ya, yb = y0 - ov, y1 + ov
        for xe in (x0 - ov, x1 + ov):
            hull('dach', [(xm, ya, ez + rise), (xm, yb, ez + rise), (xe, ya, ez - 0.4), (xe, yb, ez - 0.4),
                          (xm, ya, ez + rise + 0.42), (xm, yb, ez + rise + 0.42), (xe, ya, ez + 0.02), (xe, yb, ez + 0.02)])
            for k in range(rows):
                t = (k + 0.6) / (rows + 0.5)
                xx, zz = xe + (xm - xe) * t, ez - 0.4 + (rise + 0.4) * t + 0.5
                beam('listwy', (xx, ya - 0.05, zz), (xx, yb + 0.05, zz), 0.2, 0.4)
            for yy in (ya - 0.1, yb + 0.1):
                beam('belki', (xm, yy, ez + rise + 0.45), (xe, yy, ez - 0.2), 0.4, 0.45)
        beam('belki', (xm, ya - 0.3, ez + rise + 0.62), (xm, yb + 0.3, ez + rise + 0.62), 0.55, 0.65)
    else:
        ym = (y0 + y1) / 2
        xa, xb = x0 - ov, x1 + ov
        for ye in (y0 - ov, y1 + ov):
            hull('dach', [(xa, ym, ez + rise), (xb, ym, ez + rise), (xa, ye, ez - 0.4), (xb, ye, ez - 0.4),
                          (xa, ym, ez + rise + 0.42), (xb, ym, ez + rise + 0.42), (xa, ye, ez + 0.02), (xb, ye, ez + 0.02)])
            for k in range(rows):
                t = (k + 0.6) / (rows + 0.5)
                yy, zz = ye + (ym - ye) * t, ez - 0.4 + (rise + 0.4) * t + 0.5
                beam('listwy', (xa - 0.05, yy, zz), (xb + 0.05, yy, zz), 0.2, 0.4)
            for xx in (xa - 0.1, xb + 0.1):
                beam('belki', (xx, ym, ez + rise + 0.45), (xx, ye, ez - 0.2), 0.4, 0.45)
        beam('belki', (xa - 0.3, ym, ez + rise + 0.62), (xb + 0.3, ym, ez + rise + 0.62), 0.55, 0.65)


def railing(a, b, z, h=3.0, post=0.4, every=2.4, gap=None):
    """Timber railing from a to b (2D) standing on z: posts, a top rail, a mid rail, diagonal braces in every
    other bay. gap = (t0, t1) along the run left open."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    L = (b - a).length
    k = max(1, round(L / every))
    for i in range(k + 1):
        t = i / k
        if gap and gap[0] + 0.01 < t * L < gap[1] - 0.01:
            continue
        p = a + (b - a) * t
        boxr('drewno', p.x - post / 2, p.x + post / 2, p.y - post / 2, p.y + post / 2, z, z + h + 0.25)
    spans = [(0, L)] if not gap else [(0, gap[0]), (gap[1], L)]
    d = (b - a).normalized()
    for s0, s1 in spans:
        if s1 - s0 < 0.3:
            continue
        p, q = a + d * s0, a + d * s1
        beam('deski', (p.x, p.y, z + h), (q.x, q.y, z + h), 0.4, 0.55)
        beam('deski', (p.x, p.y, z + h * 0.48), (q.x, q.y, z + h * 0.48), 0.28, 0.4)
    for i in range(0, k, 2):
        t0, t1 = i / k * L, (i + 1) / k * L
        if gap and not (t1 <= gap[0] or t0 >= gap[1]):
            continue
        p, q = a + d * t0, a + d * t1
        beam('drewno', (p.x, p.y, z + 0.25), (q.x, q.y, z + h * 0.45), 0.2, 0.3)


def stair_flight(p0, p1, z0, z1, side, n=None):
    """Straight outside flight along a wall: p0 -> p1 (2D, on the wall line + side offset to the strip centre),
    treads, two stringers, posts down to the ground or into the wall, an outer handrail."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = (p1 - p0)
    L = d.length
    d.normalize()
    out = Vector((side[0], side[1], 0))           # outward from the wall
    n = n or max(4, round((z1 - z0) / 0.75))
    rise = (z1 - z0) / n
    run = L / n
    for i in range(n):
        c = p0 + d * (run * (i + 0.5))
        z = z0 + rise * (i + 1)
        rot = (0, 0, math.atan2(d.y, d.x))
        box('deski' if i % 3 else 'drewno', (c.x, c.y, z - 0.18), (run + 0.12, SW - 0.2, 0.36), rot)
    for s, m in ((-0.5, 'belki'), (0.5, 'belki')):
        o = out * (s * (SW - 0.3))
        a = p0 + o
        b = p1 + o
        beam(m, (a.x, a.y, z0 - 0.4), (b.x, b.y, z1 - 0.4), 0.6, 0.35)
    # outer posts every ~3 with braces back to the wall, handrail
    k = max(1, round(L / 3.0))
    hand = []
    for i in range(k + 1):
        t = i / k
        p = p0 + d * (L * t) + out * (SW / 2 - 0.2)
        z = z0 + (z1 - z0) * t
        boxr('drewno', p.x - 0.2, p.x + 0.2, p.y - 0.2, p.y + 0.2, z - 0.4, z + 3.2)
        hand.append((p.x, p.y, z + 3.0))
        if z0 > 0.5 or t > 0.3:
            w = p - out * (SW - 0.3)
            beam('drewno', (p.x, p.y, z - 0.6), (w.x, w.y, z - 2.6), 0.3)
            box('metal', (w.x, w.y, z - 2.6), (0.5, 0.5, 0.5))
    for i in range(len(hand) - 1):
        beam('deski', hand[i], hand[i + 1], 0.3, 0.4)


def landing(x0, x1, y0, y1, z, rails):
    """Corner landing on a post with a brace; rails = list of ((ax, ay), (bx, by))."""
    for k in range(4):
        y = y0 + (k + 0.5) * (y1 - y0) / 4
        boxr('deski' if k % 2 else 'drewno', x0, x1, y - 0.38, y + 0.38, z - 0.36, z)
    boxr('belki', x0, x1, y0, y1, z - 0.9, z - 0.36)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ox = x0 if abs(x0 - TX) > abs(x1 - TX) else x1
    oy = y0 if abs(y0 - TY) > abs(y1 - TY) else y1
    px, py = ox - 0.3 * (1 if ox > TX else -1), oy - 0.3 * (1 if oy > TY else -1)
    if z < 10:
        boxr('drewno', px - 0.4, px + 0.4, py - 0.4, py + 0.4, 0.0, z - 0.9)
        boxr('k_dark', px - 0.75, px + 0.75, py - 0.75, py + 0.75, -0.3, 0.5)
        beam('drewno', (px, py, 2.0), (px, py + (TY - py) * 0.35, z - 0.9), 0.3)
    else:                       # high landings hang on stout braces let into the masonry
        for (qx, qy) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            wx = min(max(qx, TX - TH), TX + TH)
            wy = min(max(qy, TY - TH), TY + TH)
            if math.hypot(qx - wx, qy - wy) < 0.5:
                continue
            qx2, qy2 = qx - 0.3 * (1 if qx > wx else -1 if qx < wx else 0), qy - 0.3 * (1 if qy > wy else -1 if qy < wy else 0)
            beam('drewno', (wx, wy, z - 5.4), (qx2, qy2, z - 0.7), 0.5)
            box('metal', (wx, wy, z - 5.4), (0.9, 0.9, 0.9))
    for (a, b) in rails:
        railing(a, b, z, 3.0, 0.35, 3.0)


# ---------------------------------------------------------------- the tower
def tower():
    global G
    G = 'wieza'
    PIV['wieza'] = (TX, TY, 0)
    x0, x1, y0, y1 = TX - TH, TX + TH, TY - TH, TY + TH
    hull('k_dark', [(x0 - 1.2, y0 - 1.2, -1.5), (x1 + 1.2, y0 - 1.2, -1.5), (x1 + 1.2, y1 + 1.2, -1.5),
                    (x0 - 1.2, y1 + 1.2, -1.5), (x0 - 0.3, y0 - 0.3, 2.6), (x1 + 0.3, y0 - 0.3, 2.6),
                    (x1 + 0.3, y1 + 0.3, 2.6), (x0 - 0.3, y1 + 0.3, 2.6)])
    boxr('k_v', x0 - 0.45, x1 + 0.45, y0 - 0.45, y1 + 0.45, 2.6, 3.2)
    boxr('k_mid', x0, x1, y0, y1, 3.2, SHAFT)
    boxr('k_dark', x0 - 0.25, x1 + 0.25, y0 - 0.25, y1 + 0.25, 13.0, 13.6)
    for cx, sx in ((x0, -1), (x1, 1)):
        for cy, sy in ((y0, -1), (y1, 1)):
            quoins(cx + sx * 0.22, cy + sy * 0.22, 3.2, SHAFT - 0.6, sx, sy, int(cx * 7 + cy * 3))
    ban = (TX - 3.0, TX + 3.0, 6.0, 19.5)
    masonry_face(x0, x1, 3.2, SHAFT - 0.6, 'x', y0, -1, 22, 11, skip=(ban,))
    masonry_face(y0, y1, 3.2, SHAFT - 0.6, 'y', x1, 1, 16, 12, skip=((y0, y0 + 4, 6, 11),))
    masonry_face(y0, y1, 3.2, SHAFT - 0.6, 'y', x0, -1, 12, 13)
    masonry_face(x0, x1, 3.2, SHAFT - 0.6, 'x', y1, 1, 12, 14)
    for k in range(5):
        box(R.choice(('mech', 'mech2')), (R.uniform(x0, x1), y0 - 0.4, 3.25), (R.uniform(1.2, 2.4), 0.5, 0.2))
        box(R.choice(('mech', 'mech2')), (x1 + 0.4, R.uniform(y0, y1), 3.25), (0.5, R.uniform(1.2, 2.4), 0.2))
    slit((x0, TY, 9.0), (-1, 0))
    slit((TX - 2.0, y1, 17.0), (0, 1))
    slit((x1, TY + 2.4, 21.0), (1, 0), 2.2)
    lit_window((x1, TY - 1.6, 8.4), (1, 0))
    lit_window((TX + 2.6, y0, 21.5), (0, -1), 1.4, 2.0)
    LIGHTS.append(((x1 + 1.4, TY - 1.6, 8.4), 70, 10))
    # small iron-bound door at the foot of the stair (store room), lantern over it
    dy = TY + 0.6
    boxr('szczelina', x0 - 0.12, x0 + 0.1, dy - 1.5, dy + 1.5, 3.2, 8.6)
    for i in range(4):
        v = dy - 1.2 + i * 0.8
        boxr('deski' if i % 2 else 'drewno', x0 - 0.3, x0, v - 0.38, v + 0.38, 3.25, 8.2 + (0.3 if i in (1, 2) else 0))
    for z in (4.4, 7.0):
        boxr('metal', x0 - 0.42, x0 - 0.26, dy - 1.4, dy + 1.4, z, z + 0.3)
    for i in range(5):
        a = math.pi * (i + 0.5) / 5
        box('k_light', (x0 - 0.2, dy + 2.0 * math.cos(a), 8.0 + 1.5 * math.sin(a)), (0.5, 1.0, 1.3),
            (-(a - math.pi / 2), 0, 0))
    boxr('k_dark', x0 - 1.4, x0, dy - 1.8, dy + 1.8, 2.6, 3.2)
    # banner on the field face
    banner((TX - 0.4, y0 - 0.32, 19.0), 4.4, 11.5, (0, 0, 0))
    # corbel course and joists carrying the deck
    boxr('k_dark', x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, SHAFT - 0.6, SHAFT)
    for i in range(6):
        u = x0 + 0.75 + i * (2 * TH - 1.5) / 5
        box('k_dark', (u, y0 - 0.2, SHAFT - 1.1), (0.7, 0.5, 0.9))
        box('k_dark', (x1 + 0.2, y0 + 0.75 + i * (2 * TH - 1.5) / 5, SHAFT - 1.1), (0.5, 0.7, 0.9))
    for k in range(6):
        y = DY0 + 0.5 + k * (DY1 - DY0 - 1.0) / 5
        boxr('belki', DX0 - 0.2, DX1 + 0.45, y - 0.32, y + 0.32, SHAFT, FZ - 0.4)
    boxr('belki', DX1 - 0.6, DX1 + 0.1, DY0, DY1, SHAFT, FZ - 0.4)
    boxr('belki', DX0, DX1, DY1 - 0.6, DY1 + 0.1, SHAFT, FZ - 0.4)
    # knee braces under the overhangs (road side and meadow side)
    for k in range(3):
        y = y0 + 1.0 + k * (2 * TH - 2.0) / 2
        beam('drewno', (x1 + 0.15, y, SHAFT - 4.2), (DX1 - 0.4, y, SHAFT - 0.1), 0.5)
        x = x0 + 1.0 + k * (2 * TH - 2.0) / 2
        beam('drewno', (x, y1 + 0.15, SHAFT - 4.2), (x, DY1 - 0.4, SHAFT - 0.1), 0.5)
    beam('drewno', (x1 + 0.15, y1 + 0.15, SHAFT - 4.6), (DX1 - 0.5, DY1 - 0.5, SHAFT - 0.1), 0.55)
    # deck planks (warm, two shades) running along X
    n = 14
    for k in range(n):
        y = DY0 + (k + 0.5) * (DY1 - DY0) / n
        boxr('deski' if k % 3 else 'drewno', DX0 + R.uniform(-0.1, 0.1), DX1 + R.uniform(-0.15, 0.1),
             y - 0.43, y + 0.43, FZ - 0.4 + R.uniform(-0.03, 0.03), FZ)
    # the outside stair: once round the shaft, landings on the corners
    f = SW / 2
    stair_flight((x0 - f, y0), (x0 - f, y1), 0.0, 6.5, (-1, 0))         # A: west face, going north
    landing(x0 - SW, x0, y1, y1 + SW, 6.5, [((x0 - SW + 0.2, y1 - 0.2), (x0 - SW + 0.2, y1 + SW - 0.2)),
                                            ((x0 - SW + 0.2, y1 + SW - 0.2), (x0 + 0.2, y1 + SW - 0.2))])
    stair_flight((x0, y1 + f), (x1, y1 + f), 6.5, 13.0, (0, 1))          # B: meadow face, going east
    landing(x1, x1 + SW, y1, y1 + SW, 13.0, [((x1 - 0.2, y1 + SW - 0.2), (x1 + SW - 0.2, y1 + SW - 0.2)),
                                             ((x1 + SW - 0.2, y1 + SW - 0.2), (x1 + SW - 0.2, y1 - 0.2))])
    stair_flight((x1 + f, y1), (x1 + f, y0), 13.0, 19.5, (1, 0))         # C: road face, going south
    landing(x1, x1 + SW, y0 - SW, y0, 19.5, [((x1 + SW - 0.2, y0 + 0.2), (x1 + SW - 0.2, y0 - SW + 0.2)),
                                             ((x1 + SW - 0.2, y0 - SW + 0.2), (x1 - 0.2, y0 - SW + 0.2))])
    stair_flight((x1, y0 - f), (x0 + SW, y0 - f), 19.5, FZ, (0, -1))     # D: field face, going west
    # top landing in front of the deck's south edge
    landing(x0 - 0.2, x0 + SW, y0 - SW, y0, FZ, [((x0 + 0.0, y0 - SW + 0.2), (x0 + SW, y0 - SW + 0.2)),
                                                 ((x0 + 0.0, y0 - SW + 0.2), (x0 + 0.0, y0 - 0.2))])
    boxr('k_dark', x0 - SW - 0.4, x0 + 0.2, y0 - 1.6, y0 + 0.4, 0, 0.35)     # foot stone of the stair
    for (bx_, by_) in ((x1 - 1.4, y0 - 1.6), (x1 - 3.4, y0 - 1.3)):
        cyl('deski', (bx_, by_, 0), 0.95, 2.3, 8, 0.95)
        for z in (0.45, 1.8):
            cyl('metal', (bx_, by_, z), 1.0, 0.18, 8)
    boxr('deski', x1 + 0.4, x1 + 2.2, y0 - 3.4, y0 - 1.6, 0, 1.6)
    boxr('belki', x1 + 0.35, x1 + 2.25, y0 - 3.45, y0 - 1.55, 1.3, 1.6)
    box('deski', (x1 + 1.2, y0 - 2.5, 2.3), (1.3, 1.3, 1.3), (0, 0, 0.4))
    # ---- the lookout: railings (gap where the stair arrives), posts, roof, bell, horn, signal lantern
    railing((DX0 + 0.2, DY0 + 0.2), (DX1 - 0.2, DY0 + 0.2), FZ, gap=(0.0, SW + 0.5))
    railing((DX1 - 0.2, DY0 + 0.2), (DX1 - 0.2, DY1 - 0.2), FZ)
    railing((DX1 - 0.2, DY1 - 0.2), (DX0 + 0.2, DY1 - 0.2), FZ)
    railing((DX0 + 0.2, DY1 - 0.2), (DX0 + 0.2, DY0 + 0.2), FZ)
    EZ = 32.5
    cx, cy = (DX0 + DX1) / 2, (DY0 + DY1) / 2
    for px in (DX0 + 0.5, DX1 - 0.5):
        for py in (DY0 + 0.5, DY1 - 0.5):
            boxr('drewno', px - 0.45, px + 0.45, py - 0.45, py + 0.45, FZ, EZ)
            sx, sy = (1 if px < cx else -1), (1 if py < cy else -1)
            beam('drewno', (px, py, EZ - 2.2), (px + sx * 2.2, py, EZ), 0.35)
            beam('drewno', (px, py, EZ - 2.2), (px, py + sy * 2.2, EZ), 0.35)
    for (a, b) in (((DX0, DY0 + 0.5), (DX1, DY0 + 0.5)), ((DX0, DY1 - 0.5), (DX1, DY1 - 0.5)),
                   ((DX0 + 0.5, DY0), (DX0 + 0.5, DY1)), ((DX1 - 0.5, DY0), (DX1 - 0.5, DY1))):
        beam('belki', (a[0], a[1], EZ + 0.3), (b[0], b[1], EZ + 0.3), 0.7, 0.75)
    beam('belki', (DX0 + 2.4, DY0 + 0.5, EZ + 0.3), (DX0 + 2.4, DY1 - 0.5, EZ + 0.3), 0.6, 0.65)    # bell beam
    peak = shingle_roof(cx, cy, (DX1 - DX0) / 2, (DY1 - DY0) / 2, EZ + 0.6, 4.2, 1.4, 4)
    hull('zloto', [(cx, cy, peak + 0.3), (cx - 0.6, cy, peak - 0.3), (cx + 0.6, cy, peak - 0.3),
                   (cx, cy - 0.6, peak - 0.3), (cx, cy + 0.6, peak - 0.3)])
    # signal lantern on the roof peak: iron stand, cage, warm core, pennant above
    sz = peak + 0.2
    cyl('metal', (cx, cy, sz), 0.28, 1.4, 6, 0.2)
    boxr('metal', cx - 1.15, cx + 1.15, cy - 1.15, cy + 1.15, sz + 1.4, sz + 1.75)
    box('ogien', (cx, cy, sz + 2.75), (1.5, 1.5, 2.0))
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('metal', (cx + dx * 0.88, cy + dy * 0.88, sz + 2.75), (0.22, 0.22, 2.3))
    for z in (sz + 2.2, sz + 3.3):
        for (dx, dy, w, d) in ((0, -0.88, 1.9, 0.14), (0, 0.88, 1.9, 0.14), (-0.88, 0, 0.14, 1.9), (0.88, 0, 0.14, 1.9)):
            box('metal', (cx + dx, cy + dy, z), (w, d, 0.12))
    cyl('metal', (cx, cy, sz + 3.85), 1.25, 0.8, 4, 0.15, (0, 0, math.pi / 4))
    cyl('metal', (cx, cy, sz + 4.6), 0.1, 2.2, 5)
    prism('sztandar', [(0, 0), (2.4, -0.4), (0, -1.0)], 0.12, mtx((cx + 0.05, cy, sz + 6.6)))
    hull('zloto', [(cx, cy, sz + 7.1), (cx - 0.2, cy, sz + 6.7), (cx + 0.2, cy, sz + 6.7), (cx, cy - 0.2, sz + 6.7),
                   (cx, cy + 0.2, sz + 6.7)])
    LIGHTS.append(((cx, cy, sz + 2.75), 1400, 50))
    # the watch bell hanging from the bell beam, with a yoke and a rope
    bx, by, bz = DX0 + 2.4, cy - 0.5, EZ - 0.2
    boxr('belki', bx - 0.35, bx + 0.35, by - 1.1, by + 1.1, bz - 0.2, bz + 0.25)
    cyl('braz', (bx, by, bz - 2.6), 0.95, 2.1, 10, 0.45)
    cyl('braz', (bx, by, bz - 2.85), 1.1, 0.3, 10, 0.95)
    cyl('braz', (bx, by, bz - 0.5), 0.3, 0.35, 6)
    box('metal', (bx, by, bz - 3.1), (0.35, 0.35, 0.6))
    beam('kora', (bx + 0.2, by, bz - 3.3), (bx + 0.9, by - 0.6, FZ + 1.4), 0.12)
    # horn on two pegs on the meadow-side post, and a spear pair leaning in the corner
    hx, hy = DX1 - 3.2, DY1 - 0.75           # horn resting on two pegs on the inside of the meadow railing
    hx -= 4.6
    for u in (-0.7, 0.7):
        beam('drewno', (hx + u, hy + 0.2, FZ + 2.6), (hx + u, hy - 0.5, FZ + 2.6), 0.16)
    hp = [(hx - 1.3, hy - 0.35, FZ + 3.15), (hx - 0.3, hy - 0.4, FZ + 2.95), (hx + 0.7, hy - 0.4, FZ + 3.05),
          (hx + 1.4, hy - 0.35, FZ + 3.6)]
    for i in range(3):
        r0, r1 = 0.12 + i * 0.1, 0.22 + i * 0.1
        a_, b_ = Vector(hp[i]), Vector(hp[i + 1])
        hull('rog', [a_ + Vector(v) * r0 for v in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))] +
             [b_ + Vector(v) * r1 for v in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])
    cyl('zloto', hp[3], 0.45, 0.2, 8, rot=(0, math.pi / 2 - 0.5, 0))
    cyl('zloto', hp[1], 0.3, 0.16, 8, rot=(0, math.pi / 2, 0))
    beam('kora', hp[0], hp[2], 0.06)
    for k, dx in enumerate((0.0, 0.7)):
        sx_, sy_ = DX0 + 0.9 + dx, DY1 - 0.9
        beam('drewno', (sx_, sy_, FZ), (sx_ + 0.25, sy_ + 0.2, FZ + 7.4 - k * 0.5), 0.17)
        hull('metal', [(sx_ + 0.25, sy_ + 0.2, FZ + 7.3 - k * 0.5), (sx_ + 0.28, sy_ + 0.22, FZ + 8.5 - k * 0.5),
                       (sx_ + 0.05, sy_ + 0.2, FZ + 7.5 - k * 0.5), (sx_ + 0.45, sy_ + 0.2, FZ + 7.5 - k * 0.5)])
    # a small crate and a water barrel on the deck, a lantern under the roof
    boxr('deski', DX0 + 0.8, DX0 + 2.2, DY1 - 3.6, DY1 - 2.2, FZ, FZ + 1.3)
    boxr('belki', DX0 + 0.75, DX0 + 2.25, DY1 - 3.65, DY1 - 2.15, FZ + 1.05, FZ + 1.3)
    cyl('deski', (DX1 - 1.4, DY0 + 1.6, FZ), 0.8, 1.9, 8, 0.8)
    cyl('metal', (DX1 - 1.4, DY0 + 1.6, FZ + 0.4), 0.84, 0.16, 8)
    cyl('metal', (DX1 - 1.4, DY0 + 1.6, FZ + 1.5), 0.84, 0.16, 8)
    lx, ly = DX0 + 1.4, DY0 + 1.4
    beam('metal', (lx - 0.9, ly - 0.9, EZ - 0.6), (lx, ly, EZ - 0.6), 0.14)
    beam('metal', (lx, ly, EZ - 0.6), (lx, ly, EZ - 1.2), 0.1)
    lantern((lx, ly, EZ - 1.9), size=0.8)
    LIGHTS[-1] = (LIGHTS[-1][0], 380, 20)
    LIGHTS.append(((cx, cy, EZ - 0.8), 260, 16))
    for f_ in (0.33, 0.67):                     # ceiling ties under the roof
        y = DY0 + (DY1 - DY0) * f_
        beam('belki', (DX0 + 0.5, y, EZ + 0.3), (DX1 - 0.5, y, EZ + 0.3), 0.5, 0.55)


# ---------------------------------------------------------------- gate, walls
def wall_piece(name, xa, xb, y, endcap=(False, False)):
    """Field wall: rubble stone 3.4 high, light coping, a clipped hedge on top (lumpy, two greens)."""
    global G
    G = name
    PIV[name] = ((xa + xb) / 2, y, 0)
    L = xb - xa
    hull('k_dark', [(xa, y - 1.45, -0.6), (xb, y - 1.45, -0.6), (xb, y + 1.45, -0.6), (xa, y + 1.45, -0.6),
                    (xa, y - 1.2, 0.8), (xb, y - 1.2, 0.8), (xb, y + 1.2, 0.8), (xa, y + 1.2, 0.8)])
    boxr('k_mid', xa, xb, y - 1.1, y + 1.1, 0.8, 3.0)
    rr = random.Random(int(xa * 13))
    for side in (-1, 1):
        u = xa + 0.2
        row = 0
        while u < xb - 0.8:
            w = rr.uniform(1.4, 2.6)
            for zr, hh in ((1.3, 1.0), (2.4, 0.9)):
                if (row + int(zr)) % 2 and rr.random() < 0.75:
                    m = rr.choice(('k_light', 'k_v', 'k_v', 'k_dark'))
                    box(m, (min(u + w / 2, xb - w / 2 - 0.1), y + side * 1.17, zr), (w - 0.15, 0.2, hh))
            u += w
            row += 1
    boxr('k_light', xa - 0.1, xb + 0.1, y - 1.35, y + 1.35, 3.0, 3.45)
    for k in range(int(L / 1.4)):
        u = xa + 0.5 + k * 1.4 + rr.uniform(-0.2, 0.2)
        if rr.random() < 0.35:
            box(rr.choice(('mech', 'mech2')), (u, y + rr.choice((-1.25, 1.25)), 3.0), (rr.uniform(0.8, 1.6), 0.35, 0.35))
    # hedge: a long core and overlapping clipped lumps
    boxr('zywoplot', xa + 0.3, xb - 0.3, y - 0.95, y + 0.95, 3.45, 5.3)
    u = xa + 0.6
    k = 0
    while u < xb - 0.9:
        w = rr.uniform(1.8, 2.8)
        hgt = rr.uniform(1.9, 2.6)
        rock('zywoplot2' if k % 2 else 'zywoplot', (min(u + w / 2, xb - w / 2 - 0.2), y + rr.uniform(-0.15, 0.15), 3.5),
             (w / 2 + 0.25, 1.25, hgt), rr.randint(0, 9999), 9, flat=0.0)
        u += w * 0.8
        k += 1
    for e, x in zip(endcap, (xa, xb)):
        if e:
            boxr('k_mid', x - 1.3, x + 1.3, y - 1.5, y + 1.5, 0, 4.4)
            boxr('k_light', x - 1.6, x + 1.6, y - 1.8, y + 1.8, 4.4, 5.0)
            quoins(x + 1.3, y - 1.5, 0.3, 4.4, 1, -1, int(x))


def gate():
    global G
    G = 'brama'
    PIV['brama'] = (0, 0, 0)
    PW = 3.4
    for sx in (-1, 1):
        xc = sx * (GP + PW / 2)
        hull('k_dark', [(xc - PW / 2 - 0.6, -PW / 2 - 0.6, -0.6), (xc + PW / 2 + 0.6, -PW / 2 - 0.6, -0.6),
                        (xc + PW / 2 + 0.6, PW / 2 + 0.6, -0.6), (xc - PW / 2 - 0.6, PW / 2 + 0.6, -0.6),
                        (xc - PW / 2 - 0.15, -PW / 2 - 0.15, 1.4), (xc + PW / 2 + 0.15, -PW / 2 - 0.15, 1.4),
                        (xc + PW / 2 + 0.15, PW / 2 + 0.15, 1.4), (xc - PW / 2 - 0.15, PW / 2 + 0.15, 1.4)])
        coursed(xc, 0.0, PW, PW, 1.4, 9.4, int(xc * 5) + 3)
        boxr('k_light', xc - PW / 2 - 0.35, xc + PW / 2 + 0.35, -PW / 2 - 0.35, PW / 2 + 0.35, 9.4, 10.1)
        boxr('k_dark', xc - PW / 2 - 0.1, xc + PW / 2 + 0.1, -PW / 2 - 0.1, PW / 2 + 0.1, 10.1, 10.5)
        # timber uprights on the pillars, iron straps
        boxr('drewno', xc - 0.75, xc + 0.75, -0.75, 0.75, 10.5, 16.0)
        for z in (11.2, 14.6):
            boxr('metal', xc - 0.83, xc + 0.83, -0.83, 0.83, z, z + 0.3)
        # curved knee braces making the arch (clear >= 12.6 over x +-6)
        for yy in (-0.0,):
            pts = [(xc - sx * 0.7, yy, 11.6), (xc - sx * 2.0, yy, 13.9), (xc - sx * 3.8, yy, 15.3), (xc - sx * 5.8, yy, 15.6)]
            for i in range(3):
                beam('drewno', pts[i], pts[i + 1], 0.75, 0.9)
        # wall lanterns on the pillar faces (both sides)
        for fy in (-1, 1):
            lantern((xc, fy * (PW / 2 + 1.1), 7.6), bracket=(xc, fy * PW / 2, 7.8), size=0.85)
        # gate hinge pins
        for z in (1.8, 4.4):
            box('metal', (sx * GP + sx * 0.1, 1.2, z), (0.3, 0.6, 0.4))
    # the tie beam, a carved sign board with the city arms, a little shingled hood
    boxr('belki', -GP - 2.9, GP + 2.9, -0.9, 0.9, 15.6, 17.0)
    for sx in (-1, 1):
        box('belki', (sx * (GP + 3.3), 0, 16.3), (0.9, 1.0, 1.0))
    boxr('deski', -4.2, 4.2, -0.6, 0.6, 17.0, 19.2)
    boxr('belki', -4.5, 4.5, -0.75, 0.75, 17.0, 17.35)
    boxr('belki', -4.5, 4.5, -0.75, 0.75, 19.0, 19.35)
    for fy, rot in ((-1, (0, 0, 0)), (1, (0, 0, math.pi))):
        emblem((0, fy * 0.72, 18.25), 1.35, rot, 0.14)
        for sx in (-1, 1):
            hull('zloto', [(sx * 2.6, fy * 0.66, 18.25), (sx * 3.2, fy * 0.66, 18.65), (sx * 3.8, fy * 0.66, 18.25),
                           (sx * 3.2, fy * 0.66, 17.85), (sx * 3.2, fy * 0.8, 18.25)])
    gable_roof(-GP - 3.0, GP + 3.0, -0.75, 0.75, 19.6, 2.3, axis='x', ov=1.2, rows=2)
    # lanterns hanging on chains from the tie beam (bottom at 12.7)
    for sx in (-1, 1):
        x = sx * 3.6
        beam('metal', (x, 0, 15.6), (x, 0, 14.6), 0.1)
        lantern((x, 0, 13.9), size=1.0)
    # the low two-leaf field gate, swung open toward the meadow
    for sx in (-1, 1):
        hx = sx * (GP - 0.3)
        L = 6.8
        ys = [0.9 + k * (L - 0.4) / 6 for k in range(7)]
        boxr('drewno', hx - 0.25, hx + 0.25, 0.7, 0.7 + L, 4.4, 4.9)
        boxr('drewno', hx - 0.25, hx + 0.25, 0.7, 0.7 + L, 1.0, 1.5)
        for k, y in enumerate(ys):
            boxr('deski' if k % 2 else 'drewno', hx - 0.2, hx + 0.2, y - 0.3, y + 0.3, 0.6, 5.2 + (0.3 if k in (0, 6) else 0))
        beam('drewno', (hx - sx * 0.3, 0.9, 1.2), (hx - sx * 0.3, 0.6 + L, 4.7), 0.35)
        boxr('metal', hx - 0.32, hx + 0.32, 0.6, 1.6, 4.5, 4.8)
        boxr('metal', hx - 0.32, hx + 0.32, 0.6, 1.6, 1.1, 1.4)
    # worn kerb stones and a cart-wheel guard stone at each pillar foot
    for sx in (-1, 1):
        for fy in (-1, 1):
            cyl('k_light', (sx * (GP - 0.3), fy * 2.4, 0), 0.6, 1.3, 6, 0.4)


def shelter():
    """Guard shelter on the field side of the gate: open timber lean-to with a shingled gable roof, plank back
    wall, bench, spear rack, shield, barrel, lantern."""
    global G
    G = 'wartownia'
    x0, x1, y0, y1 = 13.0, 21.5, -17.0, -9.5
    PIV['wartownia'] = ((x0 + x1) / 2, (y0 + y1) / 2, 0)
    boxr('k_dark', x0 - 0.4, x1 + 0.4, y0 - 0.4, y1 + 0.4, -0.4, 0.7)
    for k in range(8):
        x = x0 + (k + 0.5) * (x1 - x0) / 8
        boxr('deski' if k % 2 else 'drewno', x - 0.5, x + 0.5, y0, y1, 0.7, 0.95)
    ez = 8.6
    for px in (x0 + 0.4, x1 - 0.4):
        for py in (y0 + 0.4, y1 - 0.4):
            boxr('drewno', px - 0.45, px + 0.45, py - 0.45, py + 0.45, 0.7, ez)
            boxr('k_light', px - 0.65, px + 0.65, py - 0.65, py + 0.65, 0.6, 1.2)
    for py in (y0 + 0.4, y1 - 0.4):
        beam('belki', (x0 - 0.3, py, ez + 0.3), (x1 + 0.3, py, ez + 0.3), 0.6, 0.7)
        for sx, px in ((1, x0 + 0.4), (-1, x1 - 0.4)):
            beam('drewno', (px, py, ez - 2.0), (px + sx * 2.0, py, ez), 0.35)
    for px in (x0 + 0.4, x1 - 0.4):
        beam('belki', (px, y0 - 0.3, ez + 0.3), (px, y1 + 0.3, ez + 0.3), 0.6, 0.7)
    # plank back wall (east, away from the road) and half wall to the fields (south)
    for k in range(9):
        y = y0 + 0.6 + k * (y1 - y0 - 1.2) / 8
        boxr('deski' if k % 2 else 'drewno', x1 - 0.55, x1 - 0.2, y - 0.42, y + 0.42, 0.95, ez - 0.1)
    for z in (2.6, 6.2):
        boxr('belki', x1 - 0.1, x1 + 0.1, y0 + 0.4, y1 - 0.4, z, z + 0.4)
    for k in range(8):
        x = x0 + 0.8 + k * (x1 - x0 - 1.6) / 7
        boxr('deski' if k % 2 else 'drewno', x - 0.5, x + 0.5, y0 + 0.2, y0 + 0.55, 0.95, 4.2)
    boxr('belki', x0 + 0.4, x1 - 0.4, y0 + 0.1, y0 + 0.65, 4.2, 4.55)
    gable_roof(x0, x1, y0, y1, ez + 0.6, 3.6, axis='y', ov=1.1, rows=3)
    yA, yB = y0 - 1.1, y1 + 1.1
    for yy in (y0 + 0.1, y1 - 0.1):
        prism('deski', [(-(x1 - x0) / 2, 0), ((x1 - x0) / 2, 0), (0, 3.4)], 0.3, mtx(((x0 + x1) / 2, yy, ez + 0.65)))
    emblem(((x0 + x1) / 2, y1 + 0.05, ez + 1.9), 0.75, (0, 0, math.pi), 0.12)
    # bench along the back wall, a small table with a mug and a lantern
    boxr('deski', x1 - 2.4, x1 - 0.6, y0 + 1.2, y1 - 1.2, 2.5, 2.9)
    for y in (y0 + 1.6, (y0 + y1) / 2, y1 - 1.6):
        boxr('belki', x1 - 2.2, x1 - 0.8, y - 0.2, y + 0.2, 0.95, 2.5)
    boxr('deski', x0 + 3.0, x0 + 5.0, y0 + 1.4, y0 + 3.2, 3.2, 3.5)
    for (a, b) in ((x0 + 3.2, y0 + 1.6), (x0 + 4.8, y0 + 1.6), (x0 + 3.2, y0 + 3.0), (x0 + 4.8, y0 + 3.0)):
        boxr('belki', a - 0.15, a + 0.15, b - 0.15, b + 0.15, 0.95, 3.2)
    cyl('metal', (x0 + 3.6, y0 + 2.2, 3.5), 0.25, 0.55, 6)
    boxr('deski', x0 + 4.0, x0 + 4.8, y0 + 2.0, y0 + 2.8, 3.5, 3.8)
    beam('metal', (x0 + 0.4, y1 - 0.4, ez - 0.5), (x0 - 1.4, y1 - 0.4, ez - 0.5), 0.2)
    beam('metal', (x0 - 1.4, y1 - 0.4, ez - 0.5), (x0 - 1.4, y1 - 0.4, ez - 1.2), 0.1)
    lantern((x0 - 1.4, y1 - 0.4, ez - 1.9), size=0.85)
    # spear rack on the north end (toward the gate), shield on the post
    ry = y1 + 0.9
    for dx in (-1.8, 1.8):
        boxr('drewno', (x0 + x1) / 2 + dx - 0.22, (x0 + x1) / 2 + dx + 0.22, ry - 0.22, ry + 0.22, 0.7, 5.0)
    for z in (1.6, 4.2):
        boxr('belki', (x0 + x1) / 2 - 2.2, (x0 + x1) / 2 + 2.2, ry - 0.3, ry + 0.3, z, z + 0.35)
    for k in range(5):
        xx = (x0 + x1) / 2 - 1.4 + k * 0.7
        beam('drewno', (xx, ry + 0.1, 0.9), (xx, ry - 0.15, 7.8), 0.17)
        hull('metal', [(xx, ry - 0.15, 7.7), (xx, ry - 0.17, 9.0), (xx - 0.25, ry - 0.15, 7.9), (xx + 0.25, ry - 0.15, 7.9)])
    cyl('zloto', (x0 + 0.4, y1 + 0.05, 4.4), 1.0, 0.15, 10, rot=(-math.pi / 2, 0, 0))
    cyl('sztandar', (x0 + 0.4, y1 + 0.2, 4.4), 0.85, 0.15, 10, rot=(-math.pi / 2, 0, 0))
    emblem((x0 + 0.4, y1 + 0.38, 4.4), 0.42, (0, 0, math.pi), 0.06)
    # barrel and a firewood pile at the south end
    cyl('deski', (x0 - 1.0, y0 + 1.0, 0), 1.0, 2.4, 8, 1.0)
    for z in (0.5, 1.9):
        cyl('metal', (x0 - 1.0, y0 + 1.0, z), 1.05, 0.18, 8)
    for row, n in enumerate((4, 3)):
        for k in range(n):
            x = x0 + 1.6 + k * 1.0 + row * 0.5
            cyl('kora', (x, y0 - 0.8, 0.5 + row * 0.85), 0.45, 2.2, 6, rot=(-math.pi / 2, 0, 0))
            cyl('sloj', (x, y0 - 0.85, 0.5 + row * 0.85), 0.36, 0.1, 6, rot=(math.pi / 2, 0, 0))


def cart():
    """Small two-wheel hay cart resting on its prop, shafts down toward the road."""
    global G
    G = 'woz'
    cx, cy, a = 25.5, -27.0, math.radians(-28)
    PIV['woz'] = (cx, cy, 0)
    M = mtx((cx, cy, 0), (0, 0, a))

    def P(x, y, z):
        return M @ Vector((x, y, z))
    zb = 2.6
    # bed, sides (rails + stakes)
    hull('deski', [P(sx * 2.0, sy * 3.2, zb + dz) for sx in (-1, 1) for sy in (-1, 1) for dz in (0, 0.35)])
    for sx in (-1, 1):
        beam('drewno', P(sx * 2.0, -3.2, zb + 1.6), P(sx * 2.0, 3.2, zb + 1.6), 0.25, 0.35)
        for k in range(5):
            y = -3.0 + k * 1.5
            beam('drewno', P(sx * 2.0, y, zb), P(sx * 2.15, y, zb + 1.8), 0.25)
    beam('drewno', P(-2.0, 3.2, zb + 1.6), P(2.0, 3.2, zb + 1.6), 0.25, 0.35)
    # wheels (spoked) and the axle
    for sx in (-1, 1):
        c = P(sx * 2.55, 0.4, 2.0)
        rot = (0, math.pi / 2, a)
        cyl('belki', c - M.to_3x3() @ Vector((0.18, 0, 0)), 2.0, 0.36, 12, rot=rot)
        cyl('deski', c - M.to_3x3() @ Vector((0.24, 0, 0)), 1.55, 0.48, 12, rot=rot)
        cyl('metal', c - M.to_3x3() @ Vector((0.3, 0, 0)), 0.4, 0.6, 6, rot=rot)
    for k in range(3):
        pass
    beam('belki', P(-2.6, 0.4, 2.0), P(2.6, 0.4, 2.0), 0.4)
    # shafts down to the ground, a prop under the back
    for sx in (-1, 1):
        beam('drewno', P(sx * 1.2, -3.0, zb - 0.1), P(sx * 1.1, -8.2, 0.35), 0.32)
    beam('drewno', P(0, 3.0, zb - 0.1), P(0, 3.4, 0.0), 0.3)
    # the hay load: overlapping rounded lumps, two straws tones, a fork stuck in
    rr = random.Random(5)
    pts = []
    for i in range(5):
        el = -0.2 + i * 0.4
        for j in range(8):
            az = j * math.pi / 4 + i * 0.3
            r = math.cos(el * 1.2)
            pts.append(P(2.15 * r * math.cos(az), 3.4 * r * math.sin(az), zb + 0.4 + 1.6 * math.sin(el * 1.4) + 0.5))
    hull('siano2', pts)
    for k in range(22):
        az = k * 2.4
        u, v = 1.6 * math.cos(az) * rr.uniform(0.3, 1.0), 2.6 * math.sin(az) * rr.uniform(0.3, 1.0)
        top = zb + 2.2 + 0.8 * (1 - (u / 2.2) ** 2 - (v / 3.4) ** 2)
        cyl('siano' if k % 3 else 'siano2', P(u, v, top - 0.6), 0.5, 1.1, 4, 0.0,
            (rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), a + k))
    for y in (-1.6, 1.4):
        pts2 = [P(x, y, zb + 1.2 + 2.2 * math.cos(x / 2.4 * 1.4) + 0.4) for x in (-2.2, -1.1, 0.0, 1.1, 2.2)]
        for i in range(4):
            beam('kora', pts2[i], pts2[i + 1], 0.12)
    beam('kora', P(0.6, 0.5, zb + 2.4), P(1.4, 1.4, zb + 6.6), 0.16)
    for k in range(3):
        beam('metal', P(0.6 + (k - 1) * 0.18, 0.5, zb + 2.4), P(0.45 + (k - 1) * 0.2, 0.2, zb + 1.6), 0.07)
    # bales and sheaves by the field edge
    for (x, y, rz) in ((19.5, -22.5, 0.3), (21.8, -23.6, -0.2), (20.6, -23.1, 0.1)):
        pass


def props():
    """Hay bales, sheaves, a lantern post on the road (the shared bits around the outpost)."""
    global G
    G = 'rekwizyty'
    PIV['rekwizyty'] = (0, -20, 0)
    for (x, y, z, rz) in ((19.0, -21.6, 0, 0.3), (21.6, -22.4, 0, -0.15), (20.2, -21.9, 1.6, 0.1),
                          (-7.0, -31.0, 0, 0.6)):
        box('siano', (x, y, z + 0.8), (2.8, 1.8, 1.6), (0, 0, rz))
        for dz in (0.45, 1.15):
            box('kora', (x, y, z + dz), (2.9, 1.9, 0.12), (0, 0, rz))
    for (x, y) in ((-16.0, -27.0), (-18.0, -29.5), (-13.8, -30.6)):
        cyl('siano2', (x, y, 0), 1.0, 1.7, 7, 0.55)
        cyl('siano', (x, y, 1.7), 0.55, 1.1, 7, 0.9)
        cyl('kora', (x, y, 1.55), 0.6, 0.3, 7)
        for k in range(4):
            a = k * math.pi / 2 + x
            rock('siano' if k % 2 else 'siano2', (x + 0.45 * math.cos(a), y + 0.45 * math.sin(a), 3.05), (0.6, 0.6, 0.75),
                 int(x * 10 + k), 7)
    # lantern post on the left of the road, a waymark stone
    x, y = -10.8, -52.0
    boxr('k_dark', x - 0.9, x + 0.9, y - 0.9, y + 0.9, -0.3, 0.8)
    boxr('drewno', x - 0.4, x + 0.4, y - 0.4, y + 0.4, 0.8, 9.6)
    beam('drewno', (x - 0.3, y, 9.2), (x + 2.4, y, 9.2), 0.45)
    beam('drewno', (x, y, 7.2), (x + 1.3, y, 9.1), 0.35)
    beam('metal', (x + 2.1, y, 9.0), (x + 2.1, y, 8.2), 0.12)
    lantern((x + 2.1, y, 7.5), size=0.9)
    x, y = 10.8, -40.0
    boxr('k_dark', x - 0.9, x + 0.9, y - 0.9, y + 0.9, -0.3, 0.8)
    boxr('drewno', x - 0.4, x + 0.4, y - 0.4, y + 0.4, 0.8, 9.6)
    beam('drewno', (x + 0.3, y, 9.2), (x - 2.4, y, 9.2), 0.45)
    beam('drewno', (x, y, 7.2), (x - 1.3, y, 9.1), 0.35)
    beam('metal', (x - 2.1, y, 9.0), (x - 2.1, y, 8.2), 0.12)
    lantern((x - 2.1, y, 7.5), size=0.9)


# ---------------------------------------------------------------- the teleport stone (separate piece)
GLYPHS = [  # invented marks, each a list of strokes ((x0, z0), (x1, z1)) in a 1 x 1 cell
    [((0.5, 0.05), (0.5, 0.95)), ((0.15, 0.6), (0.5, 0.95)), ((0.85, 0.6), (0.5, 0.95))],
    [((0.15, 0.1), (0.85, 0.1)), ((0.5, 0.1), (0.5, 0.9)), ((0.2, 0.9), (0.8, 0.5))],
    [((0.15, 0.2), (0.5, 0.85)), ((0.5, 0.85), (0.85, 0.2)), ((0.3, 0.45), (0.7, 0.45))],
    [((0.2, 0.1), (0.2, 0.9)), ((0.2, 0.5), (0.8, 0.9)), ((0.2, 0.5), (0.8, 0.1))],
    [((0.1, 0.5), (0.9, 0.5)), ((0.5, 0.1), (0.5, 0.9)), ((0.25, 0.85), (0.75, 0.85))],
]


def glyph(k, M, size, thick=0.16):
    for (a, b) in GLYPHS[k % len(GLYPHS)]:
        pa = M @ Vector(((a[0] - 0.5) * size, 0, (a[1] - 0.5) * size))
        pb = M @ Vector(((b[0] - 0.5) * size, 0, (b[1] - 0.5) * size))
        beam('runa', pa, pb, 0.14, thick)


def teleport_stone():
    global G
    G = 'kamien'
    cx, cy = -38.0, -12.0
    PIV['kamien'] = (cx, cy, 0)
    rot = math.radians(28)
    # stepped octagonal plinth
    for i, (r, z0, z1) in enumerate(((5.4, -0.4, 0.6), (4.5, 0.6, 1.3), (3.5, 1.3, 2.0))):
        cyl('k_dark' if i == 0 else ('k_mid' if i == 1 else 'k_light'), (cx, cy, z0), r, z1 - z0, 8, rot=(0, 0, math.pi / 8))
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        box('fuga', (cx + 4.4 * math.cos(a), cy + 4.4 * math.sin(a), 1.31), (0.12, 2.0, 0.04), (0, 0, a))
    # glowing rune ring on the top step: 12 arc pieces with small glyph ticks between
    st = 2.0
    for k in range(12):
        a0, a1 = k * math.pi / 6 + 0.06, (k + 1) * math.pi / 6 - 0.06
        p0 = (cx + 2.9 * math.cos(a0), cy + 2.9 * math.sin(a0), st + 0.03)
        p1 = (cx + 2.9 * math.cos(a1), cy + 2.9 * math.sin(a1), st + 0.03)
        beam('runa', p0, p1, 0.1, 0.22)
        am = (a0 + a1) / 2
        if k % 2 == 0:
            beam('runa', (cx + 3.15 * math.cos(am), cy + 3.15 * math.sin(am), st + 0.03),
                 (cx + 3.4 * math.cos(am + 0.08), cy + 3.4 * math.sin(am + 0.08), st + 0.03), 0.1, 0.16)
        else:
            box('runa', (cx + 3.25 * math.cos(am), cy + 3.25 * math.sin(am), st + 0.03), (0.22, 0.22, 0.1), (0, 0, am))
    LIGHTS.append(((cx, cy, st + 1.2), 160, 12, (0.62, 0.8, 1.0)))
    # the standing stone: tapered, slightly faceted, a rough top; a carved band and a glyph column on both faces
    M = mtx((cx, cy, st), (0, 0, rot))
    w, d, h = 2.7, 1.7, 9.0
    pts = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0),
           (-w / 2 - 0.15, -d / 2 - 0.1, h * 0.45), (w / 2 + 0.1, -d / 2 - 0.1, h * 0.45),
           (w / 2 + 0.1, d / 2 + 0.1, h * 0.45), (-w / 2 - 0.15, d / 2 + 0.1, h * 0.45),
           (-w / 2 + 0.25, -d / 2 + 0.15, h * 0.9), (w / 2 - 0.35, -d / 2 + 0.15, h * 0.94),
           (w / 2 - 0.35, d / 2 - 0.15, h * 0.92), (-w / 2 + 0.25, d / 2 - 0.15, h * 0.88),
           (-0.3, 0, h + 0.5), (0.4, 0.1, h + 0.25)]
    hull('glaz', pts, M)
    hull('glaz2', [(-w / 2 - 0.2, -d / 2 - 0.2, 0), (w / 2 + 0.2, -d / 2 - 0.2, 0), (w / 2 + 0.2, d / 2 + 0.2, 0),
                   (-w / 2 - 0.2, d / 2 + 0.2, 0), (-w / 2 - 0.1, -d / 2 - 0.1, 0.9), (w / 2 + 0.1, -d / 2 - 0.1, 0.9),
                   (w / 2 + 0.1, d / 2 + 0.1, 0.9), (-w / 2 - 0.1, d / 2 + 0.1, 0.9)], M)
    for zb in (h * 0.68,):
        hull('glaz2', [(sx * (w / 2 + 0.12), sy * (d / 2 + 0.12), zb + dz) for sx in (-1, 1) for sy in (-1, 1)
                       for dz in (-0.3, 0.3)], M)
    for face in (-1, 1):
        F = M @ mtx((0, face * (d / 2 + 0.08), 0), (0, 0, 0 if face < 0 else math.pi))
        # recessed carved panel frame
        for (x0, x1, z0, z1) in ((-0.85, 0.85, 1.4, 1.6), (-0.85, 0.85, 5.3, 5.5), (-0.85, -0.65, 1.4, 5.5),
                                 (0.65, 0.85, 1.4, 5.5)):
            hull('glaz2', [(x, yy, z) for x in (x0, x1) for yy in (-0.05, 0.12) for z in (z0, z1)], F)
        for k in range(3):
            glyph(k + (0 if face < 0 else 2), F @ mtx((0, -0.02, 2.2 + k * 1.15)), 0.95)
        # the big mark above the band: a ringed eye-less star (four rays in a circle)
        C = F @ mtx((0, -0.02, 7.0))
        n = 10
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            beam('runa', C @ Vector((0.7 * math.cos(a0), 0, 0.7 * math.sin(a0))),
                 C @ Vector((0.7 * math.cos(a1), 0, 0.7 * math.sin(a1))), 0.14, 0.16)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            beam('runa', C @ Vector((0.18 * math.cos(a), 0, 0.18 * math.sin(a))),
                 C @ Vector((0.55 * math.cos(a), 0, 0.55 * math.sin(a))), 0.14, 0.16)
    # lichen and moss at the foot
    for k in range(3):
        box(R.choice(('mech', 'mech2')), M @ Vector((R.uniform(-1.0, 1.0), -d / 2 - 0.05, 1.0 + k * 0.2)),
            (0.8, 0.2, 0.35), (0, 0, rot))


# ---------------------------------------------------------------- objects: one per piece (+ its emissive part)
def build_objects(prefix, pal, coll, pivots=True):
    groups = {}
    for key, b in BM.items():
        g, m = key.split(':', 1)
        part = g + ('_swiatlo' if m in EMISSIVE else '')
        groups.setdefault(part, []).append((m, b))
    objs = []
    for part, items in sorted(groups.items()):
        g = part.replace('_swiatlo', '')
        piv = Vector(PIV.get(g, (0, 0, 0))) if pivots else Vector((0, 0, 0))
        out = bmesh.new()
        mats = []
        for m, b in sorted(items):
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
            idx = len(mats)
            mats.append(m)
            mp = {v: out.verts.new(v.co - piv) for v in b.verts}
            for f in b.faces:
                try:
                    nf = out.faces.new([mp[v] for v in f.verts])
                    nf.material_index = idx
                except ValueError:
                    pass
            b.free()
        me = bpy.data.meshes.new(prefix + part)
        out.to_mesh(me)
        out.free()
        for m in mats:
            me.materials.append(material(m, pal[m]))
        ob = bpy.data.objects.new(prefix + part, me)
        ob.location = piv
        coll.objects.link(ob)
        objs.append(ob)
    BM.clear()
    return objs


def figure(fx, fy, fz=0.0, rz=0.0):
    M = mtx((fx, fy, fz), (0, 0, rz))
    for (x0, x1, y0, y1, z0, z1) in ((-0.55, -0.05, -0.3, 0.3, 0, 2.2), (0.05, 0.55, -0.3, 0.3, 0, 2.2),
                                     (-0.65, 0.65, -0.38, 0.38, 2.2, 4.0), (-1.0, -0.68, -0.3, 0.3, 2.0, 3.9),
                                     (0.68, 1.0, -0.3, 0.3, 2.0, 3.9), (-0.4, 0.4, -0.4, 0.4, 4.0, 5.0)):
        hull('c_man', [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], M)


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(7)
    boxr('c_grass', -2000, 2000, -2000, 2000, -1.0, -0.05)
    # the road: packed earth, wheel ruts, a few cobbles at the gate
    boxr('c_ground', -8.5, 8.5, -400, 600, -0.6, 0.02)
    for x in (-3.2, 3.2):
        boxr('c_ground2', x - 0.8, x + 0.8, -400, 600, -0.6, 0.05)
    for k in range(40):
        y = -9 + k * 0.45 + rr.uniform(-0.1, 0.1)
        for j in range(8):
            x = -6.6 + j * 1.9 + (k % 2) * 0.9
            if abs(x) < 7.3 and rr.random() < 0.75:
                box('c_rock', (x, y * 1.0, 0.02), (1.6, 0.36, 0.14), (0, 0, rr.uniform(-0.1, 0.1)))
    # grain fields on the city side (-Y): strips of standing wheat with ridges, some stubble, furrowed earth
    def field(x0, x1, y0, y1, kind, seed):
        f = random.Random(seed)
        if kind == 'furrow':
            boxr('c_furrow', x0, x1, y0, y1, -0.6, 0.15)
            n = int((x1 - x0) / 1.6)
            for k in range(n):
                x = x0 + (k + 0.5) * (x1 - x0) / n
                boxr('c_ground2', x - 0.35, x + 0.35, y0 + 0.3, y1 - 0.3, 0.1, 0.45)
            return
        m = {'wheat': ('c_wheat', 'c_wheat2', 'c_wheat3'), 'stub': ('c_stub', 'c_stub', 'c_wheat2')}[kind]
        hgt = (2.6 + f.uniform(-0.3, 0.3)) if kind == 'wheat' else 0.6
        near = abs((x0 + x1) / 2) < 140 and (y0 + y1) / 2 > -150
        if kind == 'wheat' and near:
            # standing wheat: a shadowed core and a dense crop of spiky stalk bundles (ragged top and edges)
            boxr('c_furrow', x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, -0.6, 0.2)
            boxr('c_wheat2', x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, -0.6, hgt - 1.2)
            nx, ny = max(2, int((x1 - x0) / 0.85)), max(2, int((y1 - y0) / 0.85))
            for i in range(nx):
                for j in range(ny):
                    x = x0 + (i + 0.5) * (x1 - x0) / nx + f.uniform(-0.3, 0.3)
                    y = y0 + (j + 0.5) * (y1 - y0) / ny + f.uniform(-0.3, 0.3)
                    edge = i in (0, nx - 1) or j in (0, ny - 1)
                    hh = hgt + f.uniform(-0.35, 0.35) - (0.35 if edge else 0)
                    col = ('c_wheat', 'c_wheat3', 'c_wheat', 'c_wheat2')[(i * 7 + j * 3 + f.randint(0, 2)) % 4]
                    z0 = 0 if edge else hgt - 1.6
                    rot = (f.uniform(-0.1, 0.1), f.uniform(-0.1, 0.1), f.uniform(0, 3))
                    cyl(col, (x, y, z0), 0.42, hh - 0.9 - z0, 4, 0.3, rot)                 # stalks
                    ear = 'c_wheat3' if (i + j) % 3 else 'c_wheat'
                    cyl(ear, (x, y, hh - 1.05), 0.36, 1.05, 4, 0.08, (rot[0], rot[1], rot[2] + 0.4))   # ears
            return
        boxr(m[0], x0, x1, y0, y1, -0.6, hgt)
        n = int((x1 - x0) / 2.2)
        for k in range(n):
            x = x0 + (k + 0.5) * (x1 - x0) / n
            boxr(m[1 + k % 2], x - 0.7, x + 0.7, y0 + 0.2, y1 - 0.2, hgt - 0.1, hgt + 0.25 + f.uniform(-0.1, 0.1))
    plots = []
    for side in (-1, 1):
        y = -26.0
        k = 0
        while y > -260:
            d = rr.uniform(14, 24)
            xa = 13.0 if side > 0 else -13.0
            x = xa
            while abs(x) < 260:
                w = rr.uniform(16, 30)
                kind = rr.choice(('wheat', 'wheat', 'wheat', 'stub', 'furrow'))
                if abs(y) < 50 and abs(x) < 40:
                    kind = 'wheat'
                x0, x1 = (x, x + w) if side > 0 else (x - w, x)
                if not (side > 0 and 11 < x0 < 30 and y > -36):        # leave the shelter/cart yard
                    if not (side < 0 and x1 > -50 and y > -36):         # leave the stone/tower yard
                        field(x0 + 0.8, x1 - 0.8, y - d + 0.8, y - 0.8, kind, k)
                x += w * side
                k += 1
            y -= d
    # low hedgerows between the field blocks and the meadow edge (along the wall line, beyond the wall)
    # the Meadows (+Y): rolling grass, tall tufts, flowers, a few lone trees, hills and the far peaks
    for k in range(26):
        x = rr.uniform(-300, 300)
        y = rr.uniform(90, 480)
        if abs(x) < 30:
            x += 60 * (1 if x >= 0 else -1)
        h = rr.uniform(6, 22)
        rock('c_hill' if k % 2 else 'c_hill2', (x, y, -h * 0.35), (rr.uniform(30, 60), rr.uniform(25, 50), h),
             100 + k, 12, flat=0.3)
    for side in (-1, 1):
        x = side * (40.0 if side > 0 else 21.0)
        while abs(x) < 300:
            w = rr.uniform(2.0, 3.2)
            rock('c_tree2' if rr.random() < 0.5 else 'c_tree', (x + side * w / 2, rr.uniform(-0.5, 0.5), 0.4),
                 (w / 2 + 0.5, 1.6, rr.uniform(2.6, 3.6)), rr.randint(0, 9999), 9, flat=0.2)
            x += side * w * 0.8
    for k in range(1600):
        x = rr.uniform(-140, 140)
        y = rr.uniform(4, 170)
        if abs(x) < 10 or (abs(y) < 4) or (x < -16 and x > -36 and y < 16):
            continue
        if y < 4:
            continue
        hh = rr.uniform(1.0, 2.6)
        for j in range(3):
            a = rr.uniform(0, 6.28)
            hull('c_tuft' if k % 3 else 'c_tuft2', [(x + 0.35 * math.cos(a), y + 0.35 * math.sin(a), 0),
                                                   (x - 0.35 * math.cos(a), y - 0.35 * math.sin(a), 0),
                                                   (x + rr.uniform(-0.6, 0.6), y + rr.uniform(-0.6, 0.6), hh)])
        if k % 4 == 0:
            box('c_flower' if k % 8 else 'c_flower2', (x + 0.8, y + 0.4, 0.9), (0.45, 0.45, 0.35), (0, 0, a))
    # meadow-side scattered rocks and lone trees
    for k in range(10):
        x = rr.choice((-1, 1)) * rr.uniform(20, 120)
        y = rr.uniform(30, 200)
        s = rr.uniform(0.9, 1.6)
        cyl('c_trunk', (x, y, 0), 0.6 * s, 4.5 * s, 5, 0.45 * s)
        for j in range(3):
            rock('c_tree' if (k + j) % 2 else 'c_tree2', (x + rr.uniform(-1.5, 1.5) * s, y + rr.uniform(-1.5, 1.5) * s,
                                                         (6.2 + j * 1.3) * s), (3.4 * s, 3.4 * s, 2.6 * s), k * 10 + j, 10)
    for k in range(12):
        rock('c_rock', (rr.choice((-1, 1)) * rr.uniform(14, 90), rr.uniform(10, 140), 0.2),
             (rr.uniform(1.0, 2.6), rr.uniform(1.0, 2.2), rr.uniform(0.7, 1.6)), 700 + k, 10, flat=0.3)
    # woods along the far meadow and behind the fields
    for k in range(90):
        x = rr.uniform(-320, 320)
        y = rr.uniform(220, 380) if k % 3 else rr.uniform(-300, -240)
        if abs(x) < 20:
            continue
        sc_ = rr.uniform(1.2, 2.2)
        cyl('c_trunk', (x, y, 0), 0.5 * sc_, 2.0 * sc_, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl('c_pine' if k % 2 else 'c_pine2', (x, y, zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
    for k in range(12):
        x = -700 + k * 125 + rr.uniform(-25, 25)
        y = 1000 + rr.uniform(-40, 120)
        h = rr.uniform(140, 220)
        r = rr.uniform(110, 160)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, -5 + h * 0.7 - 0.5), r * 0.3 * 1.02, h * 0.3 + 0.6, 5, 0.0)
    # far ranges round the east and west too (the lookout looks along the field edge)
    for k in range(16):
        a = math.radians(-70 + k * 9.0 + rr.uniform(-3, 3))
        for side in (1, -1):
            x, y = side * 1000 * math.cos(a), 1000 * math.sin(a) + 150
            h = rr.uniform(110, 200)
            r = rr.uniform(100, 150)
            cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 5, 0.0, (0, 0, rr.uniform(0, 3)))
            cyl('c_snow', (x, y, -5 + h * 0.7 - 0.5), r * 0.3 * 1.02, h * 0.3 + 0.6, 5, 0.0)
    for k in range(70):
        x = rr.choice((-1, 1)) * rr.uniform(160, 420)
        y = rr.uniform(-120, 260)
        sc_ = rr.uniform(1.3, 2.3)
        cyl('c_trunk', (x, y, 0), 0.5 * sc_, 2.0 * sc_, 5)
        for rad, zz in ((3.4, 1.4), (2.7, 4.0), (1.9, 6.5), (1.1, 8.6)):
            cyl('c_pine' if k % 2 else 'c_pine2', (x, y, zz * sc_), rad * sc_, 3.6 * sc_, 6, 0.0)
    # figures for scale: on the road in the gate, at the lookout's meadow railing
    figure(2.2, -3.0, 0.0, 0.2)
    figure(DX1 - 1.3, (DY0 + DY1) / 2 + 3.0, FZ, math.pi / 2 + 0.25)


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.2
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.58, 0.38)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(72), 0, math.radians(34)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(-140)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, L_ in enumerate(LIGHTS):
        p, wgt, rad = L_[:3]
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = L_[3] if len(L_) > 3 else (1.0, 0.66, 0.34)
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((5.0, -84.0, 7.5), (-6.0, 0.0, 16.0), 28),        # (1) from the fields toward the meadow
        ((46.0, -66.0, 40.0), (-7.0, -5.0, 13.0), 26),     # (2) 3/4 overview
        ((DX0 + 4.2, (DY0 + DY1) / 2 - 1.6, FZ + 4.6), (24.0, 6.0, 22.0), 16),   # (3) on the lookout, looking out
    ]
    only = [int(c) for c in arg('--shots', '123')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 3000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tower()
    gate()
    wall_piece('mur_lewy', -19.5, -GP - 3.4, 0.0, (False, False))
    wall_piece('mur_prawy', GP + 3.4, GP + 17.4, 0.0, (False, False))
    wall_piece('mur_prawy2', GP + 17.4, GP + 31.4, 0.0, (False, True))
    shelter()
    cart()
    props()
    teleport_stone()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wieza_polna')
    sc.collection.children.link(model)
    objs = build_objects('polna_', PAL, model)
    bpy.context.view_layer.update()
    n = tris(objs)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    for o in objs:
        print('  ', o.name, tris([o]), tuple(round(c, 1) for c in o.location))
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_objects('ctx_', {**CTX, **PAL}, ctxc, pivots=False)
        render_all()


main()
