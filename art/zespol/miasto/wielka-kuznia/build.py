"""Wielka Kuznia (miasto.wielka-kuznia, v1): the Great Forge of Vaelthorn's craft quarter.

A massive soot-stained stone hall built around a natural anvil-shaped rock that breaks through the roof; lava spills
from a cleft in the rock into a central hearth basin and runs in floor channels to four stations (upgrader's rune
anvil, weaponmaster's grindstone and racks, armouress' mannequins and shields, jeweller's table and gem case).
Four chimneys of different heights glow at the mouth; a water wheel drives a trip hammer; a giant hammer sign hangs
on chains over the entrance; a steaming quench vat, ore crates and coal outside.

1 stud = 1 Blender unit, Z up, front faces -Y, base centre at the origin (ground z = 0).
Exported GLB: one mesh per material (kuznia_<mat>) + `anim_wheel` and `anim_hammer` (origin = rotation axis, both
rotate about the X axis). Render-only helpers (ground, sky, smoke, steam, lights) are not exported.

    python3 art/zespol/miasto/wielka-kuznia/build.py [--render 1,2,3] [--samples 32] [--no-glb]
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler, noise

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1]
    return default


RENDERS = [s for s in (arg('--render', '') or '').split(',') if s]
SAMPLES = int(arg('--samples', '32'))
VERSION = arg('--version', 'v01')
EXPORT = '--no-glb' not in argv

rng = random.Random(1307)

# ------------------------------------------------------------------------------------------------ scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


MATS = {}


def mat(name, hexc, rough=0.85, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        p.inputs['Emission Strength'].default_value = strength
    if alpha < 1:
        p.inputs['Alpha'].default_value = alpha
        for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    m.diffuse_color = (*srgb(hexc), alpha)
    MATS[name] = m
    return m


# palette: city stone #8A8070/#B9AE96 darkened by soot, dark wood #4A3426, slate #3E4652, forge glow #FF7A30
mat('stone', '#4F493F', 0.92)
mat('stone_light', '#695F50', 0.88)
mat('stone_dark', '#403B35', 0.95)
mat('soot', '#211E1C', 1.0)
mat('slate', '#3E4652', 0.72)
mat('slate_dark', '#2B3038', 0.8)
mat('slate_warm', '#4A4A4E', 0.78)
mat('wood', '#4A3426', 0.82)
mat('wood_dark', '#2E2119', 0.88)
mat('iron', '#2A2A2E', 0.45, 0.85)
mat('steel', '#A2A6AC', 0.28, 1.0)
mat('gold', '#C9A04A', 0.32, 1.0)
mat('basalt', '#2B2827', 0.9)
mat('basalt_hot', '#4E3428', 0.8)
mat('stone_mid', '#433D36', 0.93)
mat('lava', '#FF7A30', 0.4, 0, '#FF6A20', 5.5)
mat('lava_hot', '#FFC14D', 0.3, 0, '#FFA830', 8.0)
mat('ember', '#FF5A16', 0.6, 0, '#FF4A0E', 3.0)
mat('ember_dim', '#B8400E', 0.7, 0, '#FF4A0E', 1.2)
mat('rune', '#FFB04A', 0.4, 0, '#FF9A30', 5.0)
mat('water', '#2C4850', 0.08)
mat('glass', '#D6ECF4', 0.05, 0, None, 0, 0.28)
mat('gem_red', '#E0304A', 0.15, 0, '#E0304A', 4.0)
mat('gem_blue', '#3FA0FF', 0.15, 0, '#3FA0FF', 4.0)
mat('gem_green', '#40D070', 0.15, 0, '#40D070', 4.0)
mat('cloth', '#2A2321', 1.0)
mat('cloth_orange', '#B8541E', 0.95)
mat('coal', '#141312', 0.95)
mat('ore', '#6E4A36', 0.9, 0.2)
mat('ore_copper', '#3C7A66', 0.7, 0.3)
mat('leather', '#5A3A24', 0.8)

# ------------------------------------------------------------------------------------------------ accumulators
# GEO[group][mat] = [verts, faces]; group 'static' is exported one object per material, other groups one object each
GEO = {}


def put(group, m, verts, faces):
    g = GEO.setdefault(group, {}).setdefault(m, [[], []])
    off = len(g[0])
    g[0].extend(Vector(v) for v in verts)
    g[1].extend([i + off for i in f] for f in faces)


def put_bm(group, m, bm):
    bm.verts.index_update()
    put(group, m, [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()


def xform(loc=(0, 0, 0), rot=(0, 0, 0), scale=None):
    M = Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()
    if scale is not None:
        M = M @ Matrix.Diagonal((*scale, 1))
    return M


def jit(a=0.02):
    return (rng.uniform(-a, a), rng.uniform(-a, a), rng.uniform(-a, a))


def box(m, loc, size, rot=(0, 0, 0), bevel=0.0, g='static'):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel, segments=1, affect='EDGES',
                        profile=0.5)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(g, m, bm)


def cyl(m, loc, r1, depth, segs=12, r2=None, rot=(0, 0, 0), g='static', caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r1,
                          radius2=r1 if r2 is None else r2, depth=depth)
    bmesh.ops.transform(bm, matrix=xform(loc, rot), verts=bm.verts)
    put_bm(g, m, bm)


def ico(m, loc, r, sub=1, scale=(1, 1, 1), rot=(0, 0, 0), rough=0.15, g='static', seed=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    s = rng.random() * 100 if seed is None else seed
    for v in bm.verts:
        v.co *= 1 + rough * noise.noise(v.co * 1.7 + Vector((s, s * 0.7, s * 0.3)))
    bmesh.ops.transform(bm, matrix=xform(loc, rot, scale), verts=bm.verts)
    put_bm(g, m, bm)


def prism(m, poly, y0, y1, g='static', M=None):
    """Extrude a polygon given in the XZ plane (list of (x, z), counter-clockwise seen from -Y) from y0 to y1."""
    n = len(poly)
    verts = [(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly]
    faces = [list(range(n))[::-1], [n + i for i in range(n)]]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    if M is not None:
        verts = [M @ Vector(v) for v in verts]
    # front face must point -Y: poly counter-clockwise in (x, z) seen from -Y -> reversed list for y0 face
    put(g, m, verts, faces)


def ring(m, loc, r_in, r_out, h, segs=20, g='static'):
    verts, faces = [], []
    x0, y0, z0 = loc
    for i in range(segs):
        a = 2 * math.pi * i / segs
        c, s = math.cos(a), math.sin(a)
        verts += [(x0 + r_out * c, y0 + r_out * s, z0), (x0 + r_out * c, y0 + r_out * s, z0 + h),
                  (x0 + r_in * c, y0 + r_in * s, z0 + h), (x0 + r_in * c, y0 + r_in * s, z0)]
    for i in range(segs):
        a, b = 4 * i, 4 * ((i + 1) % segs)
        for k in range(4):
            k2 = (k + 1) % 4
            faces.append([a + k, b + k, b + k2, a + k2])
    put(g, m, verts, faces)


def ribbon(m, pts, width, normal_hint=(0, -1, 0), g='static', thick=0.12):
    """Flat strip through points; width across, offset along normal_hint for a little thickness."""
    nh = Vector(normal_hint)
    verts, faces = [], []
    for i, p in enumerate(pts):
        p = Vector(p)
        t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        side = t.cross(nh).normalized() * (width[i] if isinstance(width, list) else width) / 2
        verts += [p - side, p + side, p - side + nh * thick, p + side + nh * thick]
    for i in range(len(pts) - 1):
        a, b = 4 * i, 4 * (i + 1)
        faces += [[a + 2, a + 3, b + 3, b + 2], [a, b, b + 1, a + 1], [a, a + 2, b + 2, b], [a + 1, b + 1, b + 3, a + 3]]
    put(g, m, verts, faces)


def chain(loc0, loc1, link=0.55, g='static'):
    p0, p1 = Vector(loc0), Vector(loc1)
    d = p1 - p0
    n = max(2, int(d.length / link))
    rot = d.to_track_quat('Z', 'Y').to_euler()
    for i in range(n):
        c = p0 + d * ((i + 0.5) / n)
        r = (rot.x, rot.y, rot.z + (math.pi / 2 if i % 2 else 0))
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((0.32, 0.08, link * 1.25)), verts=bm.verts)
        bmesh.ops.transform(bm, matrix=xform(c, r), verts=bm.verts)
        put_bm(g, 'iron', bm)


# ================================================================================================ LAYOUT
FLOOR = 1.0           # interior floor height
WALL_TOP = 16.0       # eaves
RIDGE = 27.0
HX = 36.0             # outer half-length in X
FY0, FY1 = -20.0, -18.0   # front wall y range
BY0, BY1 = 18.0, 20.0     # back wall
T = 2.0               # wall thickness

# ---------------------------------------------------------------- plinth, apron, floor
box('stone_dark', (0, 0, 0.5), (2 * HX + 2.4, 42.4, 1.0), bevel=0.25)
box('stone_dark', (0, -25.0, 0.25), (34, 8.0, 0.5), bevel=0.15)          # front apron
for i, (w, z) in enumerate(((30, 0.62), (28, 0.86))):                    # steps up to the floor
    box('stone', (0, -21.4 + i * 0.5, z - 0.12), (w, 1.4, 0.24), bevel=0.06)
# soot patches on the floor (darker flags around the stations and the hearth)
for (x, y, s) in ((-22, -9, 7), (-22, 10, 6), (22, 10, 6), (22, -9, 6), (0, -1, 15), (-31, -3, 6)):
    box('soot', (x, y, FLOOR + 0.015), (s, s * 0.8, 0.03), rot=(0, 0, rng.uniform(-0.3, 0.3)))
# a few loose flagstones (slightly raised, lighter) at the entrance where players walk
for i in range(14):
    x, y = rng.uniform(-9, 9), rng.uniform(-17, -8)
    box('stone_light', (x, y, FLOOR + 0.03), (rng.uniform(1.4, 2.4), rng.uniform(1.2, 2.0), 0.06),
        rot=(0, 0, rng.uniform(-0.2, 0.2)))

# ---------------------------------------------------------------- front arcade wall (y -20..-18)
# openings: (x_left, x_right, spring_z)
OPEN = [(-34.0, -26.0, 6.5), (-22.5, -13.5, 7.0), (-7.0, 7.0, 7.0), (13.5, 22.5, 7.0), (26.0, 34.0, 6.5)]
edges = [-HX] + [v for o in OPEN for v in o[:2]] + [HX]
for i in range(0, len(edges), 2):                                       # piers
    x0, x1 = edges[i], edges[i + 1]
    if x1 - x0 > 0.01:
        box('stone', ((x0 + x1) / 2, (FY0 + FY1) / 2, (FLOOR + WALL_TOP) / 2), (x1 - x0, T, WALL_TOP - FLOOR))
ARCH_SEG = 10
for (x0, x1, zs) in OPEN:                                               # spandrels with arched bottoms
    r = (x1 - x0) / 2
    cx = (x0 + x1) / 2
    poly = [(x1, zs), (x1, WALL_TOP), (x0, WALL_TOP), (x0, zs)]
    arc = [(cx - r * math.cos(math.pi * k / ARCH_SEG), zs + r * math.sin(math.pi * k / ARCH_SEG))
           for k in range(1, ARCH_SEG)]
    poly += arc
    # make it counter-clockwise seen from -Y (x right, z up)
    poly = poly[::-1]
    prism('stone', poly, FY0, FY1)
    # voussoirs (lighter stone ring) on the outer face, keystone bigger
    nv = 9 if r > 5 else 7
    for k in range(nv):
        a0, a1 = math.pi * k / nv, math.pi * (k + 1) / nv
        big = k == nv // 2
        ro = r + (1.5 if big else 1.05)
        pts = []
        for a, rr in ((a0, r - 0.02), (a1, r - 0.02), (a1, ro), (a0, ro)):
            pts.append((cx - rr * math.cos(a), zs + rr * math.sin(a)))
        pts = [pts[0], pts[3], pts[2], pts[1]]
        prism('stone_light' if k % 2 == 0 or big else 'stone', pts[::-1][::-1], FY0 - 0.28, FY0 + 0.4)
        if big:
            pass
    # impost blocks at the springing
    for sx in (x0, x1):
        box('stone_light', (sx, FY0 - 0.1, zs - 0.25), (1.6, 2.6, 0.5), bevel=0.08)
# string course and cornice
box('stone_light', (0, FY0 - 0.2, WALL_TOP - 0.3), (2 * HX + 0.6, 0.9, 0.6), bevel=0.1)
box('stone_dark', (0, FY0 + 0.6, FLOOR + 0.5), (2 * HX, T + 1.0, 1.0), bevel=0.1)

# buttresses (stepped) on the front
for bx in (-24.25, -12.0, 12.0, 24.25):
    w = 2.6 if abs(bx) > 20 else 3.4
    box('stone', (bx, FY0 - 1.4, (FLOOR + 10) / 2), (w, 2.8, 10 - FLOOR), bevel=0.15)
    box('stone', (bx, FY0 - 0.9, 12.0), (w * 0.9, 1.8, 4.0), bevel=0.15)
    prism('stone_light', [(bx - w / 2, 10.0), (bx + w / 2, 10.0), (bx + w / 2, 10.4), (bx - w / 2, 11.6)],
          FY0 - 2.85, FY0 - 0.05, M=None)
for sx in (-1, 1):                                                      # corner towers-buttresses
    box('stone', (sx * (HX + 0.4), FY0 - 0.4, 8.5), (3.6, 3.6, 17), bevel=0.2)
    box('stone_light', (sx * (HX + 0.4), FY0 - 0.4, 17.25), (4.2, 4.2, 0.5), bevel=0.1)
    box('soot', (sx * (HX + 0.4), FY0 - 0.4, 15.0), (3.65, 3.65, 4.0))
    # quoins
    for k in range(7):
        z = FLOOR + 1.2 + k * 2.1
        box('stone_light', (sx * (HX + 0.4) + (0.15 if k % 2 else -0.15) * sx, FY0 - 2.22, z), (2.6, 0.12, 1.0))

# soot above every arch (fire breath) on the front wall
for (x0, x1, zs) in OPEN:
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    box('soot', (cx, FY0 - 0.06, zs + r + 2.2), (r * 1.6, 0.1, 2.0))

# proud ashlar blocks (masonry texture where the player looks)
def ashlar(n, xr, yface, zr, normal_y=-1, side_x=None):
    for _ in range(n):
        z = rng.uniform(*zr)
        w, h = rng.uniform(1.4, 2.8), rng.uniform(0.8, 1.3)
        m = rng.choices(('stone_light', 'stone_mid', 'stone_dark'), (3, 4, 2))[0]
        if side_x is None:
            x = rng.uniform(*xr)
            if any(o[0] - 0.6 < x < o[1] + 0.6 and z < o[2] + (o[1] - o[0]) / 2 + 1.2 for o in OPEN):
                continue
            box(m, (x, yface + normal_y * 0.06, z), (w, 0.16, h))
        else:
            y = rng.uniform(*xr)
            box(m, (side_x, y, z), (0.16, w, h))


ashlar(130, (-HX + 0.8, HX - 0.8), FY0, (FLOOR + 1.3, 12.6))
box('soot', (0, FY0 - 0.05, 14.3), (2 * HX - 0.2, 0.1, 2.6))   # soot band under the cornice
box('soot', (0, FY0 - 0.05, 12.6), (2 * HX - 6.0, 0.1, 1.0))
ashlar(28, (-11.0, 11.0), FY0, (WALL_TOP + 0.6, 20.0))

# ---------------------------------------------------------------- side and back walls
for sx in (-1, 1):
    x = sx * (HX - T / 2)
    box('stone', (x, 0, (FLOOR + WALL_TOP) / 2), (T, BY1 - FY1, WALL_TOP - FLOOR))
    box('stone_light', (x + sx * 0.25, 0, WALL_TOP - 0.3), (T + 0.6, BY1 - FY0, 0.6), bevel=0.1)
    box('soot', (x + sx * 1.02, 0, 13.6), (0.06, BY1 - FY1, 4.2))
    # side buttresses
    for y in (-8.0, 4.0, 15.0):
        box('stone', (x + sx * 1.9, y, 5.5), (1.8, 2.4, 9.0), bevel=0.15)
        prism('stone_light', [(-1.2, 9.9), (1.2, 9.9), (1.2, 10.3), (-1.2, 11.2)], 0, 1,
              M=xform((x + sx * 1.9 + sx * 0.0, y, 0), (0, 0, math.pi / 2), (1, 1.9, 1)) @ xform((0, -0.5, 0)))
    # glowing arched slit windows (fire inside)
    for y in (-2.0, 10.0):
        if sx < 0 and y == -2.0:
            continue  # the trip hammer axle passes here
        box('ember', (x + sx * 1.04, y, 9.0), (0.1, 1.4, 3.6))
        box('stone_light', (x + sx * 1.1, y, 11.2), (0.3, 2.2, 0.6))
box('stone', (0, (BY0 + BY1) / 2, (FLOOR + WALL_TOP) / 2), (2 * HX, T, WALL_TOP - FLOOR))
for sx in (-1, 1):
    ashlar(50, (FY0 + 1, BY1 - 1), 0, (FLOOR + 1.3, WALL_TOP - 1.0), side_x=sx * (HX + 0.06))
box('stone_light', (0, BY1 + 0.25, WALL_TOP - 0.3), (2 * HX + 0.6, 0.9, 0.6))
box('soot', (0, BY1 + 0.02, 13.8), (2 * HX, 0.06, 3.6))
for sx in (-1, 1):
    box('stone', (sx * (HX + 0.4), BY1 + 0.4, 8.5), (3.4, 3.4, 17), bevel=0.2)

# gable end walls (x = +-36, triangle between eaves and ridge)
EAVE_Y = 24.0
for sx in (-1, 1):
    x = sx * (HX - T / 2)
    poly = [(FY0, WALL_TOP), (BY1, WALL_TOP), (0.0, RIDGE - 0.6)]
    verts = []
    for dx in (-T / 2, T / 2):
        verts += [(x + dx, y, z) for y, z in poly]
    put('static', 'stone', verts, [[0, 1, 2], [5, 4, 3], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]])
    box('soot', (x + sx * 1.02, 0, 20.5), (0.06, 18, 4.5))
    # round glowing vent in the gable
    cyl('ember', (x + sx * 1.0, 0, 21.0), 1.5, 0.2, segs=12, rot=(0, math.pi / 2, 0))
    ring('stone_light', (0, 0, 0), 1.5, 2.2, 0.5, segs=12)  # placeholder, moved below
    g = GEO['static']['stone_light']
    # move the last ring to the gable: rotate verts about origin then translate
    nverts = 12 * 4
    R = xform((x + sx * 1.0, 0, 21.0), (0, sx * math.pi / 2, 0))
    g[0][-nverts:] = [R @ v for v in g[0][-nverts:]]

# ---------------------------------------------------------------- roofs (slate, stepped courses)
def roof_side(x0, x1, y_eave, z_eave, y_ridge, z_ridge, courses=9, g='static', axis='x'):
    """Slab from eave to ridge made of overlapping slate courses (gives the stepped look)."""
    for k in range(courses):
        t0, t1 = k / courses, (k + 1.25) / courses
        t1 = min(t1, 1.0)
        ya, za = y_eave + (y_ridge - y_eave) * t0, z_eave + (z_ridge - z_eave) * t0
        yb, zb = y_eave + (y_ridge - y_eave) * t1, z_eave + (z_ridge - z_eave) * t1
        L = math.hypot(yb - ya, zb - za)
        ang = math.atan2(zb - za, yb - ya)
        cy, cz = (ya + yb) / 2, (za + zb) / 2 + 0.35
        th = 0.7 if k else 0.9
        # each course is broken into patches of different slate tones, slightly lifted/tilted (old, re-laid roof)
        a = x0
        while a < x1 - 0.01:
            b = min(x1, a + rng.uniform(3.5, 8.0))
            if x1 - b < 2.0:
                b = x1
            m = rng.choices(('slate', 'slate_dark', 'slate_warm'), (5, 3, 2))[0]
            lift = rng.uniform(0.0, 0.12)
            tw = rng.uniform(-0.012, 0.012)
            if axis == 'x':
                box(m, ((a + b) / 2, cy, cz + lift), (b - a + 0.05, L, th), rot=(ang + tw, 0, 0))
            else:  # slab running along y, sloping in x (for the cross gable)
                box(m, (cy, (a + b) / 2, cz + lift), (L, b - a + 0.05, th), rot=(tw, -ang, 0))
            a = b


roof_side(-HX - 1.6, HX + 1.6, -EAVE_Y, WALL_TOP - 0.6, 0.0, RIDGE)
roof_side(-HX - 1.6, HX + 1.6, EAVE_Y, WALL_TOP - 0.6, 0.0, RIDGE)
box('iron', (0, 0, RIDGE + 0.75), (2 * HX + 3.0, 1.4, 0.7))               # ridge cap
# ridge vent lantern with glowing louvres (heat escapes), broken by the rock in the middle
for x0, x1 in ((-30, -13), (19, 30)):
    cx, L = (x0 + x1) / 2, x1 - x0
    box('ember_dim', (cx, 0, RIDGE + 1.6), (L - 0.4, 2.2, 1.4))
    box('slate', (cx, 0, RIDGE + 2.6), (L + 0.8, 4.6, 0.5), bevel=0.1)
    nsl = int(L / 1.1)
    for k in range(nsl + 1):
        box('iron', (x0 + 0.2 + k * (L - 0.4) / nsl, 0, RIDGE + 1.6), (0.55, 2.4, 1.5))

# front cross gable over the main arch (x -12..12), ridge at RIDGE
GX = 12.0
poly = [(-GX, WALL_TOP), (GX, WALL_TOP), (0.0, RIDGE - 0.4)]
prism('stone', poly[::-1][::-1], FY0, FY1)
box('stone_light', (0, FY0 - 0.25, WALL_TOP + 0.25), (2 * GX + 0.8, 0.7, 0.5))
roof_side(-25.0, -FY0 + 2.0 - 25.0 + 1.0, -GX - 1.6, WALL_TOP - 0.4, 0.0, RIDGE, courses=8, axis='y')
# axis='y' variant above uses x as the slope; second side mirrored
roof_side(-25.0, -FY0 + 2.0 - 25.0 + 1.0, GX + 1.6, WALL_TOP - 0.4, 0.0, RIDGE, courses=8, axis='y')
box('iron', (0, -11.5, RIDGE + 0.6), (1.3, 23.0, 0.6))
# glowing lancet windows in the gable, flanking the sign
for sx in (-1, 1):
    box('ember', (sx * 5.2, FY0 - 0.05, 20.0), (1.2, 0.2, 3.8))
    box('stone_light', (sx * 5.2, FY0 - 0.2, 22.2), (2.0, 0.5, 0.6))
    box('stone_light', (sx * 5.2, FY0 - 0.2, 17.9), (2.0, 0.6, 0.4))
box('soot', (0, FY0 - 0.06, 22.5), (12, 0.1, 5))

# ---------------------------------------------------------------- interior trusses (dark oak)
for tx in (-28.0, -16.0, 16.0, 28.0):
    box('wood_dark', (tx, 0, WALL_TOP - 1.0), (1.2, 2 * BY1 - 0.5, 1.2))
    box('wood_dark', (tx, 0, (WALL_TOP + RIDGE) / 2 - 0.8), (0.9, 0.9, RIDGE - WALL_TOP - 0.6))
    for sy in (-1, 1):
        a = math.atan2(RIDGE - WALL_TOP, 19.0)
        box('wood_dark', (tx, sy * 9.4, (WALL_TOP + RIDGE) / 2 - 0.9), (0.9, 21.0, 0.9), rot=(-sy * a, 0, 0))

# ================================================================================================ THE ANVIL ROCK
ROCK_Y = 11.0
LEVELS = [  # z, x_left, x_right, half depth (anvil: column, waist above the roof, broad face with a horn to +X)
    (0.0, -12.0, 11.0, 7.0), (6.0, -11.0, 10.0, 6.6), (12.0, -9.0, 8.0, 6.1), (18.0, -7.5, 7.0, 5.6),
    (24.0, -6.2, 5.6, 5.0), (27.0, -5.6, 5.2, 4.8), (30.0, -8.5, 9.0, 5.4), (32.8, -12.5, 15.5, 6.0),
    (35.2, -13.5, 22.0, 6.0), (37.4, -13.0, 18.5, 5.8), (38.9, -11.5, 14.0, 5.2), (39.6, -9.0, 9.0, 3.8)]
RSEG = 14


def rock_ring(z, xl, xr, d):
    pts = []
    cx, hw = (xl + xr) / 2, (xr - xl) / 2
    for i in range(RSEG):
        a = 2 * math.pi * i / RSEG
        c, s = math.cos(a), math.sin(a)
        # superellipse: flatter faces, rounded corners
        px = cx + hw * math.copysign(abs(c) ** 0.55, c)
        py = ROCK_Y + d * math.copysign(abs(s) ** 0.55, s)
        n = noise.noise(Vector((px * 0.21, py * 0.21, z * 0.23)))
        px += n * 0.8
        py += noise.noise(Vector((px * 0.19 + 5, py * 0.19, z * 0.21))) * 0.8
        pts.append((px, py, z + n * 0.4 * (0 < z < 39)))
    return pts


verts, faces = [], []
for (z, xl, xr, d) in LEVELS:
    verts += rock_ring(z, xl, xr, d)
nl = len(LEVELS)
for l in range(nl - 1):
    for i in range(RSEG):
        a, b = l * RSEG + i, l * RSEG + (i + 1) % RSEG
        faces.append([a, b, b + RSEG, a + RSEG])
verts.append((sum(v[0] for v in verts[-RSEG:]) / RSEG, ROCK_Y, 39.9))
top = len(verts) - 1
for i in range(RSEG):
    faces.append([(nl - 1) * RSEG + i, (nl - 1) * RSEG + (i + 1) % RSEG, top])
# split: hot lower part (near the lava) vs dark basalt
hot_f = [f for f in faces if max(verts[i][2] for i in f) <= 12.5]
cold_f = [f for f in faces if f not in hot_f]
put('static', 'basalt_hot', verts, hot_f)
put('static', 'basalt', verts, cold_f)
# flat anvil face on top (a worn platform) and a few boulders at the foot
box('basalt', (1.5, ROCK_Y, 39.6), (17.0, 8.6, 0.9), rot=(0.0, -0.02, 0.03), bevel=0.35)
ico('lava', (1.0, ROCK_Y - 0.4, 40.0), 1.0, sub=2, scale=(6.2, 3.0, 0.16), rough=0.35, seed=3)  # lava pool on the face
ico('lava_hot', (-0.5, ROCK_Y - 0.6, 40.08), 1.0, sub=1, scale=(3.0, 1.5, 0.12), rough=0.4, seed=8)
for (x, y) in ((3.5, 0.4), (-2.5, 1.0), (5.0, -1.0)):
    ico('basalt', (x, ROCK_Y + y, 40.12), 0.7, sub=1, scale=(1.4, 0.9, 0.2), rough=0.4)   # floating crust
for (x, y, z, r) in ((-12.0, 6.5, 1.6, 2.2), (10.5, 5.5, 1.4, 1.9), (-8.0, 5.0, 1.2, 1.3), (13.5, 9.5, 1.5, 2.0)):
    ico('basalt', (x, y, z), r, sub=1, scale=(1.2, 1.0, 0.8), rough=0.25)

# lava veins on the rock's front face (front face y ~ ROCK_Y - d - small)
def rock_front_y(z):
    for k in range(len(LEVELS) - 1):
        z0, _, _, d0 = LEVELS[k]
        z1, _, _, d1 = LEVELS[k + 1]
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0)
            return ROCK_Y - (d0 + (d1 - d0) * t)
    return ROCK_Y - LEVELS[-1][3]


# the lava fall: out of the cleft at z 14 down into the basin
fall = []
for k in range(12):
    t = k / 11
    z = 14.5 - t * 13.0
    y = rock_front_y(z) - 0.9 - 0.6 * math.sin(t * math.pi) - (2.0 * t ** 3)
    fall.append((0.3 * math.sin(t * 5), y, z))
ribbon('lava_hot', fall, [2.4 - 0.6 * k / 11 for k in range(12)], normal_hint=(0, -1, 0), thick=0.5)
ribbon('lava', [(p[0] + 0.15, p[1] - 0.55, p[2]) for p in fall], [3.0 - 0.4 * k / 11 for k in range(12)],
       normal_hint=(0, -1, 0), thick=0.12)
# the cleft (dark lips around the source)
for sx in (-1, 1):
    box('basalt', (sx * 1.9, rock_front_y(15) - 0.9, 15.2), (1.6, 2.0, 3.6), rot=(0.2, 0, sx * 0.35), bevel=0.2)
box('lava_hot', (0, rock_front_y(15) - 0.6, 15.0), (2.0, 1.0, 2.6))
# glowing veins climbing the rock above the cleft and on the outside part
for (x0, z0, pts) in ((0.3, 16.0, [(0.6, 2), (-0.4, 4), (0.8, 6), (2.6, 8.5)]),
                      (-1.0, 15.0, [(-2.0, 2.2), (-3.2, 4.0), (-4.8, 5.5)]),
                      (1.4, 22.0, [(2.6, 3), (1.8, 6), (3.4, 8.5), (5.0, 10)])):
    line = [(x0, rock_front_y(z0) - 0.25, z0)]
    for dx, dz in pts:
        z = z0 + dz
        line.append((x0 + dx, rock_front_y(z) - 0.25 - 0.4 * noise.noise(Vector((dx, dz, 1))), z))
    ribbon('lava', line, 0.35, normal_hint=(0, -1, 0), thick=0.15)

stream = []
for k in range(10):
    z = 39.8 - k * 1.65
    stream.append((-3.0 + 0.6 * math.sin(k * 0.9), rock_front_y(z) - 0.35, z))
ribbon('lava', stream, [1.6 - 0.08 * k for k in range(10)], normal_hint=(0, -1, 0), thick=0.25)
ribbon('lava_hot', [(p[0], p[1] - 0.2, p[2]) for p in stream], [0.7 - 0.04 * k for k in range(10)],
       normal_hint=(0, -1, 0), thick=0.12)

# ================================================================================================ HEARTH BASIN
HB = (0.0, -1.0)
ring('stone_dark', (HB[0], HB[1], FLOOR), 5.0, 6.4, 1.4, segs=22)
ring('stone_light', (HB[0], HB[1], FLOOR + 1.4), 4.9, 6.6, 0.35, segs=22)
cyl('lava', (HB[0], HB[1], FLOOR + 0.9), 5.05, 0.2, segs=22)
# hot crust islands and a bright centre
cyl('lava_hot', (HB[0] + 0.4, HB[1] + 1.8, FLOOR + 1.02), 2.0, 0.08, segs=12)
for k in range(5):
    a = k * 1.3 + 0.4
    ico('basalt', (HB[0] + 3.2 * math.cos(a), HB[1] + 3.2 * math.sin(a), FLOOR + 1.05), 0.55, sub=1,
        scale=(1.6, 1.1, 0.35), rough=0.3)
# iron tripod crane with a crucible over the basin
for k in range(3):
    a = k * 2 * math.pi / 3 + 0.5
    p0 = Vector((HB[0] + 7.4 * math.cos(a), HB[1] + 7.4 * math.sin(a), FLOOR))
    p1 = Vector((HB[0], HB[1], FLOOR + 11.5))
    d = p1 - p0
    q = d.to_track_quat('Z', 'Y').to_euler()
    box('iron', tuple((p0 + p1) / 2), (0.5, 0.5, d.length), rot=tuple(q))
chain((HB[0], HB[1], FLOOR + 11.3), (HB[0], HB[1], FLOOR + 7.6))
cyl('iron', (HB[0], HB[1], FLOOR + 6.4), 1.6, 2.2, segs=12, r2=1.2)
cyl('lava_hot', (HB[0], HB[1], FLOOR + 7.52), 1.2, 0.05, segs=12)
ring('iron', (HB[0], HB[1], FLOOR + 7.4), 1.15, 1.75, 0.25, segs=12)

# ================================================================================================ LAVA CHANNELS
CH_W = 0.95


def channel(pts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        L = math.hypot(x1 - x0, y1 - y0) + CH_W
        a = math.atan2(y1 - y0, x1 - x0)
        box('lava', (cx, cy, FLOOR + 0.02), (L, CH_W, 0.06), rot=(0, 0, a))
        for s in (-1, 1):
            ox, oy = -math.sin(a) * s * (CH_W / 2 + 0.22), math.cos(a) * s * (CH_W / 2 + 0.22)
            box('stone_dark', (cx + ox, cy + oy, FLOOR + 0.1), (L + 0.44, 0.44, 0.2), rot=(0, 0, a))
    # glowing forge pit at the end of the channel
    x, y = pts[-1]
    box('stone_dark', (x, y, FLOOR + 0.35), (2.6, 2.6, 0.7), bevel=0.15)
    box('lava_hot', (x, y, FLOOR + 0.71), (1.8, 1.8, 0.05))


CHANNELS = {
    1: [(-4.6, -3.0), (-12.0, -3.0), (-12.0, -10.0), (-16.5, -10.0)],
    2: [(-4.6, 1.5), (-12.0, 1.5), (-12.0, 9.0), (-16.5, 9.0)],
    3: [(4.6, 1.5), (12.0, 1.5), (12.0, 9.0), (16.5, 9.0)],
    4: [(4.6, -3.0), (12.0, -3.0), (12.0, -10.0), (16.5, -10.0)],
}
for pts in CHANNELS.values():
    channel(pts)

# ================================================================================================ STATIONS
NPC = {}

# ---- (1) upgrader: great rune anvil at (-22, -10); NPC behind it at (-22, -6.5), free 3x3
AX, AY = -22.0, -10.5
box('stone_dark', (AX, AY, FLOOR + 0.9), (5.2, 3.2, 1.8), bevel=0.2)                # stone block
box('iron', (AX, AY, FLOOR + 2.3), (2.6, 1.8, 1.0), bevel=0.1)                     # foot
box('iron', (AX, AY, FLOOR + 3.2), (1.5, 1.2, 1.0))                                # waist
box('iron', (AX - 0.3, AY, FLOOR + 4.05), (4.4, 1.9, 0.75), bevel=0.12)            # face
box('steel', (AX - 0.3, AY, FLOOR + 4.44), (4.2, 1.7, 0.05))                       # polished top
cyl('iron', (AX + 2.8, AY, FLOOR + 4.15), 0.85, 2.4, segs=10, r2=0.05, rot=(0, math.pi / 2, 0))  # horn
box('iron', (AX - 2.8, AY, FLOOR + 4.05), (1.2, 1.5, 0.6))                         # heel
# glowing runes on the front of the face and the stone block
for k, (dx, w, h, r) in enumerate(((-1.6, 0.18, 0.5, 0.3), (-0.9, 0.18, 0.55, -0.3), (-0.2, 0.5, 0.15, 0),
                                   (0.5, 0.18, 0.5, 0.0), (1.1, 0.18, 0.5, 0.5))):
    box('rune', (AX - 0.3 + dx, AY - 0.97, FLOOR + 4.05), (w, 0.06, h), rot=(0, r, 0))
for k in range(6):
    dx = -2.0 + k * 0.8
    box('rune', (AX + dx, AY - 1.62, FLOOR + 0.9 + (0.25 if k % 2 else -0.15)), (0.16, 0.05, 0.7),
        rot=(0, 0.4 * (-1) ** k, 0))
ring('rune', (AX, AY, FLOOR + 0.02), 3.6, 3.85, 0.04, segs=24)                     # rune circle on the floor
NPC['ulepszacz'] = (AX, -6.5, FLOOR)
# upgrader's tool rack + hammers leaning on the block, quench vat
for k in range(3):
    box('wood', (AX + 2.9, AY + 1.2 + k * 0.3, FLOOR + 1.5), (0.25, 0.25, 2.6), rot=(0.25, 0, 0))
    box('iron', (AX + 2.9, AY + 1.6 + k * 0.3, FLOOR + 2.75), (0.6, 0.45, 0.45), rot=(0.25, 0, 0))
QV = (-14.5, -14.5)
cyl('wood', (QV[0], QV[1], FLOOR + 1.2), 1.9, 2.4, segs=14, r2=2.1)
for z in (0.4, 1.9):
    ring('iron', (QV[0], QV[1], FLOOR + z), 1.95 + z * 0.08, 2.1 + z * 0.08, 0.25, segs=14)
cyl('water', (QV[0], QV[1], FLOOR + 2.25), 1.95, 0.1, segs=14)
box('iron', (QV[0] + 0.8, QV[1], FLOOR + 2.6), (0.15, 0.15, 1.6), rot=(0, 0.4, 0))   # tongs in the vat

# ---- trip hammer (anim_hammer) driven by the water wheel (anim_wheel) through the west wall
AXLE_Y, AXLE_Z = -2.0, 7.5
WHEEL_X = -41.0
cyl('wood_dark', (-37.5, AXLE_Y, AXLE_Z), 0.65, 13.0, segs=10, rot=(0, math.pi / 2, 0))   # axle (static)
for k in range(3):                                                                        # cams
    cyl('iron', (-31.5, AXLE_Y, AXLE_Z), 0.9, 0.5, segs=8, rot=(0, math.pi / 2, 0))
for sy in (-1, 1):
    box('wood_dark', (-31.5, AXLE_Y + sy * 1.4, (FLOOR + AXLE_Z) / 2), (0.9, 0.9, AXLE_Z - FLOOR + 0.6))
PIV = (-30.0, 6.0, 9.0)
for sx in (-1, 1):
    box('wood_dark', (PIV[0] + sx * 1.0, PIV[1], (FLOOR + PIV[2]) / 2 + 0.4), (0.8, 0.8, PIV[2] - FLOOR + 0.8))
box('stone_dark', (-30.0, -6.5, FLOOR + 1.8), (3.0, 3.0, 3.6), bevel=0.2)          # anvil block under the hammer
box('iron', (-30.0, -6.5, FLOOR + 3.9), (2.2, 2.2, 0.6))
# hammer (rotates about X through PIV); built in local space around the pivot
G = 'anim_hammer'
box('wood', (0, -6.0, 0), (0.9, 13.5, 1.0), g=G)                                   # helve
box('wood', (0, 1.3, 0), (0.95, 1.5, 1.1), g=G)                                    # tail
box('iron', (0, -12.3, -0.6), (2.0, 2.0, 3.0), bevel=0.12, g=G)                    # head
for k in range(3):
    ring('iron', (0, -10.0 + k * 3.5, -0.62), 0.6, 0.72, 1.24, segs=8, g=G)
GV = GEO[G]['iron']
cyl('iron', (0, 0, 0), 0.4, 2.6, segs=8, rot=(0, math.pi / 2, 0), g=G)             # pivot pin
# ring() builds around Z; rotate the three hoops so they wrap the helve (around Y)
for m_ in GEO[G]:
    pass
# water wheel (rotates about X through its hub), built in local space around the hub
G = 'anim_wheel'
WR = 6.8
for sx in (-1, 1):
    ring('wood', (0, 0, 0), WR - 0.7, WR, 0.35, segs=20, g=G)
    gw = GEO[G]['wood']
    R = xform((sx * 0.95, 0, 0), (0, math.pi / 2, 0))
    gw[0][-80:] = [R @ v for v in gw[0][-80:]]
for k in range(16):
    a = 2 * math.pi * k / 16
    c, s = math.cos(a), math.sin(a)
    box('wood_dark', (0, (WR - 0.4) * c, (WR - 0.4) * s), (2.4, 0.18, 1.2), rot=(a, 0, 0), g=G)   # paddles
for k in range(6):
    a = math.pi * k / 6
    box('wood', (0.95, 0, 0), (0.3, 2 * WR - 1.0, 0.4), rot=(a, 0, 0), g=G)
    box('wood', (-0.95, 0, 0), (0.3, 2 * WR - 1.0, 0.4), rot=(a, 0, 0), g=G)
cyl('iron', (0, 0, 0), 1.0, 2.6, segs=10, rot=(0, math.pi / 2, 0), g=G)
# the hoops of the helve were built around Z -> rotate them about the helve axis (Y)
gi = GEO['anim_hammer']['iron']
# (ring verts: 8 segs * 4 = 32 per hoop; they come right after the head box)
# simpler: leave as vertical bands (read as iron straps); no transform needed

# wheel support, flume and tailrace (static)
box('stone', (WHEEL_X - 2.6, AXLE_Y, AXLE_Z / 2), (1.4, 2.2, AXLE_Z), bevel=0.15)   # outer pier
box('stone_dark', (WHEEL_X, AXLE_Y, 0.15), (5.0, 18.0, 0.3))
for sx in (-1, 1):
    box('stone', (WHEEL_X + sx * 2.3, AXLE_Y, 0.55), (0.8, 18.0, 1.1), bevel=0.1)
box('water', (WHEEL_X, AXLE_Y, 0.45), (3.8, 18.0, 0.1))
FL_Z = AXLE_Z + WR + 1.2
for y in (4.0, 10.0, 16.0, 21.0):
    box('wood_dark', (WHEEL_X, y, FL_Z / 2), (0.8, 0.8, FL_Z))
box('wood', (WHEEL_X, 11.0, FL_Z + 0.1), (2.4, 24.0, 0.3))
for sx in (-1, 1):
    box('wood', (WHEEL_X + sx * 1.1, 11.0, FL_Z + 0.7), (0.25, 24.0, 1.2))
box('water', (WHEEL_X, 11.0, FL_Z + 0.75), (1.9, 24.0, 0.1))
spill = [(WHEEL_X, -1.0 + 0.0, FL_Z + 0.8), (WHEEL_X, -1.6, FL_Z + 0.5), (WHEEL_X, -2.4, FL_Z - 0.3),
         (WHEEL_X, -3.4, FL_Z - 1.6)]
ribbon('water', spill, 1.8, normal_hint=(0, 0, 1), thick=0.15)

# ---- (2) weaponmaster at (-22, 10): grindstone, racks of swords, axes, bows
NPC['mistrz_oreza'] = (-22.0, 8.5, FLOOR)
GS = (-15.5, 12.5)
for sy in (-1, 1):
    box('wood_dark', (GS[0], GS[1] + sy * 0.9, FLOOR + 1.2), (0.5, 0.4, 2.4))
cyl('stone_light', (GS[0], GS[1], FLOOR + 2.3), 1.6, 0.6, segs=16, rot=(math.pi / 2, 0, 0))
cyl('iron', (GS[0], GS[1], FLOOR + 2.3), 0.15, 2.4, segs=6, rot=(math.pi / 2, 0, 0))
box('wood', (GS[0] + 1.6, GS[1] + 1.3, FLOOR + 2.3), (1.6, 0.2, 0.2))              # crank
box('wood', (GS[0], GS[1] - 1.6, FLOOR + 0.4), (1.2, 2.0, 0.3), rot=(0.3, 0, 0))    # treadle
cyl('wood', (GS[0], GS[1], FLOOR + 0.5), 1.4, 0.7, segs=12)                         # water trough


def sword(x, y, z, rot=0.0, L=4.2):
    box('steel', (x, y, z + 1.0), (0.42, 0.1, L * 0.7), rot=(0, rot, 0))
    box('gold', (x, y, z - 0.7 + L * 0.0), (1.3, 0.25, 0.22), rot=(0, rot, 0))
    box('leather', (x, y, z - 1.3), (0.24, 0.24, 1.0), rot=(0, rot, 0))
    box('gold', (x, y, z - 1.85), (0.36, 0.36, 0.3), rot=(0, rot, 0))


def axe(x, y, z):
    box('wood', (x, y, z), (0.26, 0.26, 4.0))
    prism('steel', [(-0.2, 0.0), (1.6, -0.7), (1.6, 0.9), (-0.2, 0.5)], -0.08, 0.08, M=xform((x, y, z + 1.2)))


def bow(x, y, z):
    pts = [(x + 0.7 * math.sin(math.pi * t / 8) ** 1.2, y, z - 2.4 + 4.8 * t / 8) for t in range(9)]
    ribbon('wood', pts, 0.22, normal_hint=(0, -1, 0), thick=0.22)
    box('linen' if 'linen' in MATS else 'stone_light', (x, y - 0.05, z), (0.04, 0.04, 4.7))


# rack against the back wall
RX0, RY = -31.0, 16.6
box('wood_dark', (RX0 + 6.0, RY, FLOOR + 0.3), (13.0, 1.6, 0.6))
box('wood_dark', (RX0 + 6.0, RY + 0.4, FLOOR + 5.0), (13.0, 0.5, 0.4))
for k in range(5):
    box('wood_dark', (RX0 + k * 3.0, RY + 0.4, FLOOR + 2.9), (0.4, 0.5, 4.4))
for k in range(4):
    sword(RX0 + 0.8 + k * 1.1, RY - 0.2, FLOOR + 2.8, rot=0.06 * (-1) ** k)
for k in range(2):
    axe(RX0 + 6.0 + k * 1.4, RY - 0.2, FLOOR + 2.4)
for k in range(2):
    bow(RX0 + 9.5 + k * 1.3, RY - 0.1, FLOOR + 3.1)
# spear stand
for k in range(4):
    box('wood', (-17.5 + k * 0.6, 16.4, FLOOR + 3.4), (0.18, 0.18, 6.8), rot=(0.08, 0.04 * k, 0))
    prism('steel', [(-0.25, 0), (0.25, 0), (0, 1.0)], -0.04, 0.04,
          M=xform((-17.5 + k * 0.6 + 0.04 * k * 3.4, 16.4 + 0.27, FLOOR + 6.75)))
# forge hearth at the base of the back-left chimney (inside)
CH = {}  # chimney specs filled below; hearth arch glow uses the same x

# ---- (3) armouress at (22, 10): mannequins in plate, shields on the wall
NPC['zbrojmistrzyni'] = (22.0, 8.5, FLOOR)


def mannequin(x, y, color='steel', crest=None):
    box('wood_dark', (x, y, FLOOR + 0.15), (1.6, 1.6, 0.3))
    box('wood', (x, y, FLOOR + 1.6), (0.25, 0.25, 2.8))
    cyl(color, (x, y, FLOOR + 4.1), 1.0, 2.6, segs=10, r2=1.25)                     # cuirass
    cyl(color, (x, y, FLOOR + 2.55), 1.15, 0.9, segs=10, r2=0.95)                    # skirt (faulds)
    for sx in (-1, 1):
        ico(color, (x + sx * 1.35, y, FLOOR + 5.2), 0.75, sub=1, scale=(1.2, 1.0, 0.75), rough=0.0)  # pauldrons
    cyl(color, (x, y, FLOOR + 6.2), 0.62, 1.2, segs=10, r2=0.55)                     # helm
    box('soot', (x, y - 0.6, FLOOR + 6.3), (0.8, 0.1, 0.16))                          # visor slit
    if crest:
        box(crest, (x, y, FLOOR + 7.0), (0.18, 1.2, 0.5))


mannequin(17.5, 13.0)
mannequin(22.0, 14.0, 'iron', 'cloth_orange')
mannequin(26.5, 13.0, 'gold')
SHIELDS = [(19.5, 'cloth_orange'), (23.5, 'iron'), (27.5, 'cloth')]
for sx, face in SHIELDS:
    cyl(face, (sx, BY0 - 0.2, 11.0), 1.5, 0.3, segs=14, rot=(math.pi / 2, 0, 0))
    ring('iron', (0, 0, 0), 1.35, 1.6, 0.36, segs=14)
    gi = GEO['static']['iron']
    R = xform((sx, BY0 - 0.02, 11.0), (math.pi / 2, 0, 0))
    gi[0][-56:] = [R @ v for v in gi[0][-56:]]
    cyl('gold', (sx, BY0 - 0.42, 11.0), 0.4, 0.3, segs=8, rot=(math.pi / 2, 0, 0))
for sz, face in ((7.0, 'steel'), (11.5, 'cloth_orange')):  # kite shields on the east wall
    prism(face, [(-1.1, 1.3), (1.1, 1.3), (1.1, 0.0), (0.0, -1.8), (-1.1, 0.0)][::-1][::-1], -0.12, 0.12,
          M=xform((HX - T - 0.2, 4.0 + sz * 0.3, sz), (0, 0, math.pi / 2)))
# armour stand table with helmets
box('wood', (30.5, 8.0, FLOOR + 2.0), (2.2, 5.0, 0.3))
for sy in (-1, 1):
    box('wood_dark', (30.5, 8.0 + sy * 2.0, FLOOR + 1.0), (1.8, 0.3, 2.0))
for k in range(2):
    cyl('steel', (30.5, 6.8 + k * 2.4, FLOOR + 2.7), 0.6, 1.1, segs=10, r2=0.5)

# ---- (4) jeweller at (22, -10): small table, loupe, caskets, gem case
NPC['jubiler'] = (22.0, -6.5, FLOOR)
JT = (22.0, -10.5)
box('wood', (JT[0], JT[1], FLOOR + 2.6), (4.6, 2.4, 0.25), bevel=0.06)
for sx in (-1, 1):
    for sy in (-1, 1):
        box('wood_dark', (JT[0] + sx * 2.0, JT[1] + sy * 0.95, FLOOR + 1.25), (0.3, 0.3, 2.5))
box('leather', (JT[0], JT[1] + 0.2, FLOOR + 2.75), (2.4, 1.4, 0.05))
# loupe on an arm
box('gold', (JT[0] - 1.6, JT[1] + 0.6, FLOOR + 3.4), (0.12, 0.12, 1.3))
box('gold', (JT[0] - 1.2, JT[1] + 0.6, FLOOR + 4.05), (0.9, 0.1, 0.1))
ring('gold', (JT[0] - 0.7, JT[1] + 0.6, FLOOR + 3.9), 0.32, 0.42, 0.06, segs=12)
cyl('glass', (JT[0] - 0.7, JT[1] + 0.6, FLOOR + 3.93), 0.33, 0.03, segs=12)
# caskets
for k, (dx, c) in enumerate(((0.4, 'wood_dark'), (1.4, 'leather'), (0.9, 'wood'))):
    box(c, (JT[0] + dx, JT[1] - 0.4 + 0.2 * k, FLOOR + 2.95 + 0.35 * (k == 2)), (0.8, 0.6, 0.45), bevel=0.05)
    box('gold', (JT[0] + dx, JT[1] - 0.72 + 0.2 * k, FLOOR + 2.95 + 0.35 * (k == 2)), (0.16, 0.04, 0.2))
ico('gem_red', (JT[0] - 0.4, JT[1] - 0.3, FLOOR + 2.85), 0.16, sub=0, rough=0)
ico('gem_blue', (JT[0] - 0.1, JT[1] - 0.5, FLOOR + 2.85), 0.14, sub=0, rough=0)
# glass gem case on a stand
GC = (27.5, -12.5)
box('wood_dark', (GC[0], GC[1], FLOOR + 1.6), (3.2, 1.8, 3.2), bevel=0.08)
box('glass', (GC[0], GC[1], FLOOR + 4.0), (3.0, 1.6, 1.6))
for sx in (-1, 1):
    for sy in (-1, 1):
        box('gold', (GC[0] + sx * 1.5, GC[1] + sy * 0.8, FLOOR + 4.0), (0.1, 0.1, 1.6))
box('wood_dark', (GC[0], GC[1], FLOOR + 4.85), (3.3, 1.9, 0.12))
for k, gm in enumerate(('gem_red', 'gem_blue', 'gem_green', 'gem_blue', 'gem_red', 'gem_green')):
    ico(gm, (GC[0] - 1.1 + k * 0.45, GC[1] + (0.25 if k % 2 else -0.2), FLOOR + 3.5), 0.22, sub=0,
        scale=(1, 1, 1.5), rough=0)
# jeweller's little oil lamp
cyl('gold', (JT[0] + 1.9, JT[1] + 0.8, FLOOR + 2.85), 0.25, 0.3, segs=8)
ico('lava_hot', (JT[0] + 1.9, JT[1] + 0.8, FLOOR + 3.15), 0.12, sub=0, scale=(1, 1, 1.8), rough=0)

# ================================================================================================ CHIMNEYS
# (x, y, height, base half, top half) - built into the back/side walls so they reach the floor inside
CHIMNEYS = [(-20.0, BY1 + 1.0, 40.0, 3.6, 2.7), (25.0, BY1 + 1.0, 31.0, 3.2, 2.5),
            (-HX - 1.0, 11.0, 27.0, 3.0, 2.3), (HX + 1.0, -4.0, 35.0, 3.2, 2.5)]
SMOKE_AT = []
for (cx, cy, h, b, t) in CHIMNEYS:
    side = abs(cx) > HX - 1
    # tapered stack in three slight steps
    zs = [0.0, h * 0.42, h * 0.75, h - 1.6]
    for k in range(3):
        z0, z1 = zs[k], zs[k + 1]
        hb = b + (t - b) * k / 2
        ht = b + (t - b) * (k + 1) / 2
        m = 'stone' if k < 2 else 'stone_dark'
        cyl(m, (cx, cy, (z0 + z1) / 2), hb * math.sqrt(2), z1 - z0, segs=4, r2=ht * math.sqrt(2),
            rot=(0, 0, math.pi / 4 + rng.uniform(-0.02, 0.02)))
        if k:
            box('stone_light', (cx, cy, z0 + 0.2), (2 * hb + 0.7, 2 * hb + 0.7, 0.5), bevel=0.08)
    # sooted crown: corbel ring + four corner posts with glowing gaps, iron band
    z = h - 1.6
    box('soot', (cx, cy, z - 1.6), (2 * t + 0.08, 2 * t + 0.08, 3.2))
    box('stone_dark', (cx, cy, z + 0.3), (2 * t + 1.2, 2 * t + 1.2, 0.6), bevel=0.1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('soot', (cx + sx * (t + 0.1), cy + sy * (t + 0.1), z + 1.4), (1.2, 1.2, 1.8), bevel=0.06)
    box('ember', (cx, cy, z + 1.2), (2 * t + 0.4, 2 * t + 0.4, 1.3))           # glow between the posts
    box('lava_hot', (cx, cy, z + 1.9), (2 * t - 0.4, 2 * t - 0.4, 0.1))        # embers in the mouth
    box('soot', (cx, cy, z + 2.4), (2 * t + 1.0, 2 * t + 1.0, 0.35), bevel=0.06)  # cap slab
    ring('iron', (cx, cy, h * 0.6), 0, 0, 0, segs=4) if False else None
    box('iron', (cx, cy, h * 0.6), (2 * (b + (t - b) * 0.42) + 0.25, 2 * (b + (t - b) * 0.42) + 0.25, 0.4))
    SMOKE_AT.append((cx, cy, h + 1.2))
    # glowing forge mouth at the chimney's base inside the hall
    if not side:
        hx, hy = cx, BY0 - 0.05
        box('stone_light', (hx, hy - 0.6, FLOOR + 4.6), (6.0, 1.4, 0.8), bevel=0.1)       # mantle
        for sx in (-1, 1):
            box('stone_light', (hx + sx * 2.6, hy - 0.5, FLOOR + 2.1), (0.8, 1.2, 4.2))
        box('ember', (hx, hy - 0.02, FLOOR + 2.1), (4.4, 0.1, 4.0))
        box('coal', (hx, hy - 0.8, FLOOR + 0.6), (4.2, 1.4, 1.0), bevel=0.2)
        box('lava_hot', (hx, hy - 0.8, FLOOR + 1.12), (3.4, 1.0, 0.06))

# ================================================================================================ HAMMER SIGN
SIGN_Y = -28.0
# iron beam out of the gable apex past the roof edge, with a strut, and a cross bar
box('iron', (0, (FY0 + SIGN_Y) / 2 - 0.4, 25.6), (0.8, abs(SIGN_Y - FY0) + 1.6, 0.8))
box('iron', (0, FY0 - 3.2, 22.6), (0.55, 0.55, 7.0), rot=(-0.75, 0, 0))
box('iron', (0, SIGN_Y, 25.6), (10.5, 0.7, 0.7))
for sx in (-1, 1):
    box('iron', (sx * 5.25, SIGN_Y, 25.6), (0.9, 0.9, 0.9))
    chain((sx * 4.6, SIGN_Y, 25.2), (sx * 4.6, SIGN_Y, 23.9))
# giant war hammer: head horizontal, handle down; gold collar and glowing runes along the head
HZ = 21.9
box('iron', (0, SIGN_Y, HZ), (11.0, 3.4, 3.2), bevel=0.3)
for sx in (-1, 1):
    box('iron', (sx * 5.8, SIGN_Y, HZ), (1.0, 3.9, 3.7), bevel=0.18)
    box('steel', (sx * 6.45, SIGN_Y, HZ), (0.3, 3.3, 3.1))
box('gold', (0, SIGN_Y, HZ), (2.4, 3.6, 3.5), bevel=0.1)
box('wood', (0, SIGN_Y, HZ - 4.6), (1.0, 1.0, 6.4), bevel=0.15)
box('leather', (0, SIGN_Y, HZ - 7.0), (1.15, 1.15, 2.4))
box('gold', (0, SIGN_Y, HZ - 8.4), (1.4, 1.4, 0.5), bevel=0.08)
for sx in (-1, 1):
    box('rune', (sx * 3.4, SIGN_Y - 1.72, HZ + 0.9), (4.6, 0.06, 0.16))
    box('rune', (sx * 3.4, SIGN_Y - 1.72, HZ - 0.9), (4.6, 0.06, 0.16))
    for k in range(2):
        box('rune', (sx * (2.5 + k * 1.8), SIGN_Y - 1.72, HZ), (0.75, 0.06, 0.75), rot=(0, math.pi / 4, 0))

# banners on the two central buttresses (charcoal with an orange anvil)
for sx in (-1, 1):
    bx = sx * 12.0
    box('iron', (bx, FY0 - 3.1, 14.8), (3.6, 0.3, 0.3))
    pts = [(bx, FY0 - 3.15, 14.6 - k * 1.3) for k in range(6)]
    ribbon('cloth', pts, 3.2, normal_hint=(0, -1, 0), thick=0.06)
    prism('cloth_orange', [(-0.5, -1.0), (0.5, -1.0), (0.35, -0.6), (0.25, -0.2), (0.9, 0.2), (1.4, 0.55),
                           (-1.0, 0.55), (-1.0, 0.1), (-0.3, -0.2), (-0.35, -0.6)][::-1], -0.03, 0.03,
          M=xform((bx, FY0 - 3.24, 11.0), (0, 0, 0), (1.2, 1, 1.2)))
    prism('cloth', [(bx - 1.6, 8.1), (bx + 1.6, 8.1), (bx, 7.0)], FY0 - 3.18, FY0 - 3.12)

# ================================================================================================ YARD PROPS
# ore crates and coal (front-left), braziers by the entrance
def crate(x, y, rot, ore='ore'):
    box('wood', (x, y, 0.75), (2.4, 1.8, 1.5), rot=(0, 0, rot), bevel=0.06)
    for sx in (-1, 1):
        box('wood_dark', (x + sx * 1.15 * math.cos(rot), y + sx * 1.15 * math.sin(rot), 0.75), (0.18, 1.9, 1.55),
            rot=(0, 0, rot))
    for k in range(4):
        ico(ore if k % 3 else 'ore_copper', (x + rng.uniform(-0.7, 0.7), y + rng.uniform(-0.5, 0.5), 1.55),
            0.45, sub=0, rough=0.3)


crate(-19.0, -26.0, 0.1)
crate(-21.5, -24.2, -0.25, 'ore')
crate(-16.4, -24.0, 0.3)
ico('coal', (-26.5, -25.0, 0.0), 3.0, sub=1, scale=(1.3, 1.0, 0.55), rough=0.2)
for k in range(5):
    ico('coal', (-24.0 + rng.uniform(-1.5, 1.5), -27.5 + rng.uniform(-0.6, 0.6), 0.25), 0.4, sub=0, rough=0.3)
box('wood_dark', (-23.0, -28.5, 0.4), (1.0, 0.25, 0.8), rot=(0, 0, 0.3))
# wheelbarrow-free shovel leaning on the coal
box('wood', (-24.0, -23.5, 1.6), (0.18, 0.18, 3.2), rot=(0.5, 0.2, 0))
# barrels on the right
for (x, y) in ((17.5, -25.0), (19.4, -25.6), (18.4, -23.6)):
    cyl('wood', (x, y, 1.1), 0.85, 2.2, segs=10, r2=0.85)
    ring('iron', (x, y, 0.4), 0.86, 0.95, 0.2, segs=10)
    ring('iron', (x, y, 1.6), 0.86, 0.95, 0.2, segs=10)
# ingot stack
for k in range(6):
    box('iron' if k % 2 else 'steel', (21.5 + (k % 3) * 0.75, -27.5, 0.2 + (k // 3) * 0.4), (0.6, 1.6, 0.36),
        bevel=0.05)
# braziers flanking the main arch
for sx in (-1, 1):
    x = sx * 9.2
    for k in range(3):
        a = k * 2 * math.pi / 3
        box('iron', (x + 0.6 * math.cos(a), -24.0 + 0.6 * math.sin(a), 1.3), (0.2, 0.2, 2.6),
            rot=(0.2 * math.sin(a), -0.2 * math.cos(a), 0))
    cyl('iron', (x, -24.0, 2.8), 1.2, 0.8, segs=10, r2=0.8)
    ico('ember', (x, -24.0, 3.2), 0.95, sub=1, scale=(1, 1, 0.55), rough=0.2)

# ================================================================================================ BUILD OBJECTS
col_exp = bpy.data.collections.new('export')
col_ren = bpy.data.collections.new('render_only')
scene.collection.children.link(col_exp)
scene.collection.children.link(col_ren)
ORIGINS = {'anim_hammer': PIV, 'anim_wheel': (WHEEL_X, AXLE_Y, AXLE_Z)}


def make_obj(name, parts):
    me = bpy.data.meshes.new(name)
    verts, faces, mats = [], [], []
    slots = []
    for m, (vs, fs) in parts.items():
        off = len(verts)
        verts += [tuple(v) for v in vs]
        idx = len(slots)
        slots.append(m)
        for f in fs:
            faces.append([i + off for i in f])
            mats.append(idx)
    me.from_pydata(verts, [], faces)
    for m in slots:
        me.materials.append(MATS[m])
    for p, mi in zip(me.polygons, mats):
        p.material_index = mi
    me.validate(clean_customdata=False)
    # merge doubles lightly and flat-ish shading
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    col_exp.objects.link(ob)
    return ob


tris = {}
for g, parts in GEO.items():
    if g == 'static':
        for m, vf in parts.items():
            ob = make_obj('kuznia_' + m, {m: vf})
    else:
        o = Vector(ORIGINS[g])
        ob = make_obj(g, parts)
        ob.location = o
ALL = [o for o in col_exp.objects]
total = 0
for o in ALL:
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    tris[o.name] = n
    total += n
print('TRIS total', total)
for k, v in sorted(tris.items(), key=lambda kv: -kv[1]):
    print('  %-22s %6d' % (k, v))
print('NPC', NPC)
print('SMOKE', SMOKE_AT)
print('OBJECTS', len(ALL))

if EXPORT:
    for o in bpy.data.objects:
        o.select_set(o in ALL)
    out = os.path.join(HERE, VERSION + '.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print('GLB', out, os.path.getsize(out))

# ================================================================================================ RENDER
if RENDERS:
    sc = scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.volume_bounces = 0
    sc.cycles.transparent_max_bounces = 4
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'Standard'
    try:
        sc.view_settings.look = 'Medium High Contrast'
    except Exception:
        pass

    def link_ren(ob):
        col_ren.objects.link(ob)
        return ob

    # ground: cobbled square (render only)
    me = bpy.data.meshes.new('ground')
    S = 400
    me.from_pydata([(-S, -S, 0), (S, -S, 0), (S, S, 0), (-S, S, 0)], [], [[0, 1, 2, 3]])
    gm = bpy.data.materials.new('ground')
    gm.use_nodes = True
    nt = gm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.95
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 0.9
    try:
        vor.feature = 'DISTANCE_TO_EDGE'
    except Exception:
        pass
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*srgb('#2E2A26'), 1)
    ramp.color_ramp.elements[1].position = 0.08
    ramp.color_ramp.elements[1].color = (*srgb('#57514A'), 1)
    nt.links.new(vor.outputs['Distance'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    me.materials.append(gm)
    link_ren(bpy.data.objects.new('ground', me))

    # smoke and steam (volumes, render only)
    def volume_mat(name, color, density, emit_col=None, emit=0.0):
        vm = bpy.data.materials.new(name)
        vm.use_nodes = True
        nt = vm.node_tree
        for n in list(nt.nodes):
            if n.type != 'OUTPUT_MATERIAL':
                nt.nodes.remove(n)
        out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
        pv = nt.nodes.new('ShaderNodeVolumePrincipled')
        pv.inputs['Color'].default_value = (*srgb(color), 1)
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = 0.35
        tex.inputs['Detail'].default_value = 3
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.42
        mr.inputs['From Max'].default_value = 0.7
        mr.inputs['To Max'].default_value = density
        nt.links.new(tex.outputs['Fac'], mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'], pv.inputs['Density'])
        if emit_col:
            pv.inputs['Emission Color'].default_value = (*srgb(emit_col), 1)
            pv.inputs['Emission Strength'].default_value = emit
        nt.links.new(pv.outputs['Volume'], out.inputs['Volume'])
        return vm

    def smoke_mat(name, color, alpha, emit=None, es=0.0):
        sm = bpy.data.materials.new(name)
        sm.use_nodes = True
        p = sm.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (*srgb(color), 1)
        p.inputs['Roughness'].default_value = 1.0
        p.inputs['Alpha'].default_value = alpha
        if emit:
            p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
            p.inputs['Emission Strength'].default_value = es
        return sm

    smoke_m = smoke_mat('smoke', '#57514C', 0.3)
    glow_m = smoke_mat('smoke_glow', '#5A4034', 0.5, '#FF5A18', 0.5)
    steam_m = smoke_mat('steam', '#DADADA', 0.3)

    def puff(loc, r, m):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        sd = rng.random() * 50
        for v in bm.verts:
            v.co *= 1 + 0.25 * noise.noise(v.co * (1.1 / r) + Vector((sd, 0, 0)))
            v.co.z *= 0.75
        me = bpy.data.meshes.new('puff')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        for pf in me.polygons:
            pf.use_smooth = True
        ob = link_ren(bpy.data.objects.new('puff', me))
        ob.location = loc
        return ob

    for (sx, sy, sz) in SMOKE_AT:
        for k in range(5):
            t = k + 1
            puff((sx + 1.5 * t ** 1.2 + rng.uniform(-0.5, 0.5), sy + 0.8 * t, sz + 1.2 + 2.6 * t), 1.8 + 0.8 * t,
                 smoke_m)
    for k in range(3):
        puff((QV[0] + 0.3 * k, QV[1], FLOOR + 3.5 + 1.4 * k), 1.1 + 0.4 * k, steam_m)

    # lights
    def light(kind, loc, energy, color, size=0.5, rot=None):
        ld = bpy.data.lights.new('L', kind)
        ld.energy = energy
        ld.color = color
        if kind == 'SUN':
            ld.angle = math.radians(2.5)
        else:
            ld.shadow_soft_size = size
        ob = link_ren(bpy.data.objects.new('L', ld))
        ob.location = loc
        if rot:
            ob.rotation_euler = rot
        return ob

    sun = light('SUN', (0, 0, 50), 2.3, (1.0, 0.80, 0.60), rot=(math.radians(72), 0, math.radians(38)))
    ORANGE = (1.0, 0.38, 0.1)
    light('POINT', (HB[0], HB[1] - 3.5, FLOOR + 4.5), 9000, ORANGE, 2.0)
    light('POINT', (0, 2.0, FLOOR + 12.0), 3000, ORANGE, 2.0)
    for pts in CHANNELS.values():
        x, y = pts[-1]
        light('POINT', (x - math.copysign(3, x), y, FLOOR + 3.0), 1800, ORANGE, 1.0)
    for (sx, sy, sz) in SMOKE_AT:
        light('POINT', (sx, sy, sz + 0.2), 500, ORANGE, 0.6)
    light('POINT', (0, SIGN_Y - 3.0, 4.0), 400, ORANGE, 1.0)  # braziers

    # world: sky
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    wn = world.node_tree
    bg = wn.nodes['Background']
    sky_ok = False
    try:
        sky = wn.nodes.new('ShaderNodeTexSky')
        sky.sky_type = 'MULTIPLE_SCATTERING'
        sky.sun_elevation = math.radians(18)
        sky.sun_rotation = math.radians(38 + 180 - 90)
        try:
            sky.altitude = 200
        except Exception:
            pass
        wn.links.new(sky.outputs['Color'], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = 0.16
        sky_ok = True
    except Exception as e:
        print('sky fallback', e)
        bg.inputs['Color'].default_value = (0.45, 0.55, 0.75, 1)
        bg.inputs['Strength'].default_value = 0.6

    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    scene.collection.objects.link(cam)
    sc.camera = cam

    def aim(loc, target, lens, ortho=None):
        cam.location = loc
        d = Vector(target) - Vector(loc)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        if ortho:
            cam_d.type = 'ORTHO'
            cam_d.ortho_scale = ortho
        else:
            cam_d.type = 'PERSP'
            cam_d.lens = lens
        cam_d.clip_end = 1000

    SHOTS = {
        '1': dict(loc=(23.0, -47.0, 5.6), target=(-2.0, -6.0, 16.0), lens=20),
        '2': dict(loc=(-62.0, -86.0, 64.0), target=(1.0, 1.0, 13.0), lens=33),
        '3': dict(loc=(0.0, -200.0, 21.0), target=(0.0, 0.0, 21.0), lens=50, ortho=102),
    }
    for s in RENDERS:
        sh = SHOTS[s]
        aim(sh['loc'], sh['target'], sh['lens'], sh.get('ortho'))
        if s == '3':
            # silhouette: dark flat model on a bright background, no ground / smoke
            sil = bpy.data.materials.new('sil')
            sil.use_nodes = True
            p = sil.node_tree.nodes['Principled BSDF']
            p.inputs['Base Color'].default_value = (0.02, 0.02, 0.025, 1)
            p.inputs['Roughness'].default_value = 1.0
            sc.view_layers[0].material_override = sil
            for o in col_ren.objects:
                o.hide_render = True
            if sky_ok:
                wn.links.remove(bg.inputs['Color'].links[0])
            bg.inputs['Color'].default_value = (0.92, 0.90, 0.86, 1)
            bg.inputs['Strength'].default_value = 1.0
            sc.cycles.samples = 8
            sc.view_settings.view_transform = 'Standard'
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VERSION, s))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)
