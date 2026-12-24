"""Three more houses for the city's streets (miasto.chaty-warianty, R29), so both sides of a street stop looking the same.

city_cottage_03  tall, narrow, gable to the street: steep thatch, jettied loft with a window and a short hoist, wood lean-to
city_cottage_04  L-shaped: stone ground floor, boarded loft, shingles, a porch in the corner of the L, chimney at the side
city_workshop_03 cooper: half-hipped red tile roof running down over an arcade, open gate with warm light, barrels

Meshes `<prefix>_<part>__<Roblox material>`, one colour each, no parents. Front = Blender -Y, ground z = 0, stone goes down
to z = -1.5. The box is centred on (0, 0). Faces no camera can see are dropped (the method of lzejsze/domy.py).

    python3 build.py v3 [03 04 05]            -> v3_<house>.glb + numbers
    python3 build.py v3 check [03 04 05]      -> rays: no back face may be the first thing hit
    python3 build.py v3 render [03 04 05 row] -> v3_<house>_1.jpg (eyes) _2.jpg (the changed side) _3.jpg (back), v3_row.jpg
Renders load the GLBs and hide back faces, as Roblox does.
"""
import bpy
import bmesh
import math
import os
import random
import sys
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
VER = sys.argv[1]
ARGS = sys.argv[2:]
BASE = -1.5
MT = {  # key: (part, Roblox material, colour)
    'Plaster': ('tynk', 'Plaster', '#C9A873'), 'PlasterW': ('tynk', 'Plaster', '#CFC7B6'),
    'Beam': ('belki', 'Wood', '#3B2A1F'), 'Boards': ('deski', 'WoodPlanks', '#5E4A38'),
    'WoodL': ('drewno_jasne', 'Wood', '#7A5E43'),
    'Stone': ('kamien', 'Slate', '#8E8C88'), 'StoneD': ('kamien_ciemny', 'Slate', '#6A6763'),
    'StoneL': ('kamien_jasny', 'Slate', '#A7A49D'),
    'Thatch': ('strzecha', 'Fabric', '#8A7350'), 'ThatchD': ('strzecha_kalenica', 'Fabric', '#574A37'),
    'Shingle': ('gont', 'RoofShingles', '#4A4138'), 'ShingleD': ('gont_listwy', 'RoofShingles', '#352E28'),
    'Tile': ('dachowka', 'ClayRoofTiles', '#7E4635'), 'TileD': ('dachowka_ciemna', 'ClayRoofTiles', '#6A3729'),
    'Shutter': ('okiennice', 'WoodPlanks', '#2F4652'), 'Glow': ('okna', 'Neon', '#FFB35C'),
    'Glass': ('szyba', 'SmoothPlastic', '#1E2129'), 'Green': ('rosliny', 'Grass', '#4B663F'),
}
PARTS = {}
FR = [Matrix.Identity(4)]
RND = random.Random(11)
DB = ('+y',)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


def clear():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.worlds):
        for x in list(coll):
            coll.remove(x)


class frame:
    def __init__(self, loc=(0, 0, 0), yaw=0.0):
        self.M = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')

    def __enter__(self):
        FR.append(FR[-1] @ self.M)

    def __exit__(self, *a):
        FR.pop()


def link(bm, key):
    bmesh.ops.transform(bm, matrix=FR[-1], verts=bm.verts)
    bm.normal_update()
    dst = PARTS.setdefault(key, bmesh.new())
    vs = {v: dst.verts.new(v.co) for v in bm.verts}
    for f in bm.faces:
        dst.faces.new([vs[v] for v in f.verts])
    bm.free()


# ---------------------------------------------------------------- shapes
def cbox(size, c, key, rot=(0, 0, 0), drop=()):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    dead = [f for f in bm.faces for d in drop if f.normal['xyz'.index(d[1])] * (1 if d[0] == '+' else -1) > 0.9]
    bmesh.ops.delete(bm, geom=list(set(dead)), context='FACES_ONLY')
    M = (Matrix.Translation(c) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y')
         @ Matrix.Rotation(rot[0], 4, 'X'))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    link(bm, key)


def bb(x0, x1, y0, y1, z0, z1, key, drop=()):
    cbox((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), key, drop=drop)


def seg(p0, p1, r, key, segs=6, r2=None):
    d = Vector(p1) - Vector(p0)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    bmesh.ops.translate(bm, vec=(0, 0, d.length / 2), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), verts=bm.verts)
    link(bm, key)


def beam(p0, p1, w, h, key='Beam'):
    d = Vector(p1) - Vector(p0)
    cbox((d.length, w, h), (Vector(p0) + Vector(p1)) / 2, key,
         rot=(0, -math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x)))


def prism(pts, a0, a1, axis, key, n=1, sag=0.0, clip=()):
    """Extrudes the profile along `axis` ('x': (y, z); 'y': (x, z)); `sag` lowers the middle; `clip`: planes
    (point, normal), the side the normal points to goes and the cut is closed."""
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        t = i / n
        a, dz = a0 + (a1 - a0) * t, -sag * math.sin(math.pi * t)
        rings.append([bm.verts.new((a, p, q + dz) if axis == 'x' else (p, a, q + dz)) for p, q in pts])
    m = len(pts)
    for i in range(n):
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    for co, no in clip:
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
        cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if cut:
            bmesh.ops.triangle_fill(bm, edges=cut, use_beauty=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    link(bm, key)


def plate(pts, th, key):
    """A flat polygon (counter-clockwise from outside) with thickness `th` inwards."""
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0])).normalized()
    bm = bmesh.new()
    a = [bm.verts.new(p) for p in pts]
    b = [bm.verts.new(Vector(p) - n * th) for p in pts]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((a[j], a[i], b[i], b[j]))
    link(bm, key)


def blob(r, loc, key, scale=(1, 1, 1), seed=0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    rr = random.Random(seed)
    for v in bm.verts:
        v.co *= rr.uniform(0.82, 1.15)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(loc) @ Matrix.Rotation(rr.random() * 6, 4, 'Z')
                        @ Matrix.Diagonal((*scale, 1)), verts=bm.verts)
    link(bm, key)


# ---------------------------------------------------------------- on a wall (local: outwards = -y, wall at y = 0)
def post(u, z0, z1, w=0.4, d=0.2, key='Beam'):
    flat = ('-x', '+x') if d < 0.1 else ()   # board joints: a line, no sides
    cbox((w, d, z1 - z0), (u, -d / 2, (z0 + z1) / 2), key, rot=(0, RND.uniform(-0.012, 0.012), 0), drop=DB + ('-z', '+z') + flat)


def rail(u0, u1, z, w=0.38, d=0.22, key='Beam'):
    cbox((u1 - u0, d, w), ((u0 + u1) / 2, -d / 2, z), key, rot=(0, RND.uniform(-0.006, 0.006), 0), drop=DB + ('-x', '+x'))


def brace(a, b, w=0.34, d=0.18, key='Beam'):
    (u0, z0), (u1, z1) = a, b
    cbox((math.hypot(u1 - u0, z1 - z0), d, w), ((u0 + u1) / 2, -d / 2, (z0 + z1) / 2), key,
         rot=(0, -math.atan2(z1 - z0, u1 - u0), 0), drop=DB + ('-x', '+x'))


def ring(u0, u1, z0, z1, b, d, key):
    bm = bmesh.new()
    o = [(u0 - b, z0 - b), (u1 + b, z0 - b), (u1 + b, z1 + b), (u0 - b, z1 + b)]
    i = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
    fo, fi, bo, bi = ([bm.verts.new((u, y, z)) for u, z in q] for q, y in ((o, -d), (i, -d), (o, 0), (i, 0)))
    for k in range(4):
        j = (k + 1) % 4
        bm.faces.new((fo[k], fo[j], fi[j], fi[k]))
        if k:   # the outer bottom lies over the sill
            bm.faces.new((bo[k], bo[j], fo[j], fo[k]))
        bm.faces.new((fi[k], fi[j], bi[j], bi[k]))
    link(bm, key)


def window(u, z0, w, h, lit=True, shutters=None, bars=1, sill=True, wood='Beam'):
    """Frame, upright bars only, lit (Neon) or dark glass."""
    cbox((w, 0.06, h), (u, -0.03, z0 + h / 2), 'Glow' if lit else 'Glass', drop=DB + ('-x', '+x', '-z', '+z'))
    ring(u - w / 2, u + w / 2, z0, z0 + h, 0.2, 0.26, wood)
    for k in range(bars):
        cbox((0.12, 0.12, h), (u - w / 2 + w * (k + 1) / (bars + 1), -0.1, z0 + h / 2), wood, drop=DB + ('-z', '+z'))
    if shutters:
        for s in (-1, 1):
            cbox((w * 0.52, 0.12, h + 0.24), (u + s * (w * 0.76 + 0.22), -0.1, z0 + h / 2), shutters, rot=(0, 0, s * 0.09), drop=DB + ('-z',))
    if sill:
        cbox((w + 0.7, 0.46, 0.18), (u, -0.23, z0 - 0.27), wood, drop=DB)


def door(u, w, h, z0, key='WoodL', hinge=-1, planks=2):
    cbox((w, 0.12, h), (u, -0.06, z0 + h / 2), key, drop=DB)
    ring(u - w / 2, u + w / 2, z0, z0 + h, 0.26, 0.32, 'Beam')
    for k in range(planks):
        cbox((0.07, 0.04, h), (u - w / 2 + w * (k + 1) / (planks + 1), -0.13, z0 + h / 2), 'Beam', drop=DB + ('-z', '+z'))
    for f in (0.2, 0.76):
        cbox((w * 0.3, 0.07, 0.17), (u + hinge * w * 0.35, -0.155, z0 + h * f), 'Glass', drop=DB)
    cbox((0.13, 0.12, 0.36), (u - hinge * w * 0.36, -0.18, z0 + h * 0.48), 'Glass', drop=DB)


def lamp(x, y, z):
    """Lantern core with a cap and a foot; z = its middle."""
    cbox((0.36, 0.36, 0.5), (x, y, z), 'Glow', drop=('-z', '+z'))
    seg((x, y, z + 0.25), (x, y, z + 0.52), 0.36, 'Glass', segs=4, r2=0.05)
    cbox((0.44, 0.44, 0.08), (x, y, z - 0.28), 'Glass')


def lantern(u, z, out=0.75):
    cbox((0.12, out, 0.12), (u, -out / 2, z + 0.75), 'Glass', drop=DB)
    cbox((0.08, 0.08, 0.26), (u, -out + 0.05, z + 0.6), 'Glass', drop=('-z', '+z'))
    lamp(u, -out + 0.05, z + 0.1)


def stones(u0, u1, z0, z1, seed, keys, dens, out=0.13, h=(0.65, 0.95), w=(1.0, 1.9), skip=()):
    """Blocks standing out of a stone wall; `skip`: rectangles (u0, u1, z0, z1) left alone."""
    rr = random.Random(seed)
    z, row = z0, 0
    while z < z1 - 0.3:
        hh = min(rr.uniform(*h), z1 - z)
        u = u0 + rr.uniform(0.0, 0.7)
        while u < u1 - 0.5:
            ub = min(u + rr.uniform(*w), u1)
            if rr.random() < dens and not any(a < ub and b > u and c < z + hh and d > z for a, b, c, d in skip):
                cbox((ub - u - 0.1, out, hh - 0.1), ((u + ub) / 2, -out / 2, z + hh / 2), rr.choice(keys),
                     rot=(0, rr.uniform(-0.03, 0.03), 0), drop=DB + ('-z',))
            u = ub
        z += hh


def quoins(x, y, sx, sy, z0, z1, keys):
    """Corner stones, long and short in turn; (sx, sy) = outward signs."""
    z, k = z0, 0
    while z < z1 - 0.3:
        h = min(1.2, z1 - z)
        a, b = (1.15, 0.7) if k % 2 else (0.7, 1.15)
        o = 0.1
        xs, ys = sorted((x + sx * o, x - sx * a)), sorted((y + sy * o, y - sy * b))
        bb(*xs, *ys, z + 0.03, z + h - 0.05, keys[k % len(keys)])
        z, k = z + h, k + 1


# ---------------------------------------------------------------- roofs and things
def stepped(ce, ze, cm, zr, dt, n, step):
    """Closed profile of one slope from the eave (ce, ze) to the ridge (cm, zr): n courses, each butt `step` proud."""
    top = []
    for i in range(n):
        for f, up in ((i / n, step), ((i + 1) / n, 0.0)):
            top.append((ce + (cm - ce) * f, ze + (zr - ze) * f + dt + up))
    return [(ce, ze), (cm, zr)] + top[::-1]


def moss(p, d, up, ls, lc, seed):
    """A ragged moss strip on a roof: p = place, d = direction along the course, up = the slope's normal."""
    rr = random.Random(seed)
    d, up = Vector(d).normalized(), Vector(up).normalized()
    s = up.cross(d)
    pts = [Vector(p) + d * (a * ls * rr.uniform(0.9, 1.1)) + s * (b * lc * rr.uniform(0.7, 1.2)) + up * 0.1
           for a, b in ((-0.5, 0), (-0.25, -0.5), (0.2, -0.4), (0.5, 0.05), (0.2, 0.5), (-0.2, 0.42))]
    plate(pts, 0.14, 'Green')


def barrel(p, r, h, axis=(0, 0, 1), key='WoodL', segs=8, hoops=True):
    M = Matrix.Translation(p) @ Vector(axis).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bm = bmesh.new()
    rings = [[bm.verts.new((math.cos(2 * math.pi * i / segs) * q, math.sin(2 * math.pi * i / segs) * q, z)) for i in range(segs)]
             for z, q in ((0, r * 0.82), (h * 0.5, r), (h, r * 0.82))]
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    link(bm, key)
    for z in (0.2, 0.8) if hoops else ():
        bm = bmesh.new()
        q = r * 0.92 + 0.045
        bmesh.ops.create_cone(bm, cap_ends=False, segments=segs, radius1=q, radius2=q, depth=0.14)
        bmesh.ops.transform(bm, matrix=M @ Matrix.Translation((0, 0, h * z)), verts=bm.verts)
        link(bm, 'Glass')


def discs(cs, r, face, key, seed, segs=6):
    """Sawn log ends looking to `face` ('-y' or '+x')."""
    rr = random.Random(seed)
    bm = bmesh.new()
    for c in cs:
        q, ph = r * rr.uniform(0.82, 1.06), rr.random()
        vs = []
        for i in range(segs):
            a = 2 * math.pi * (i + ph) / segs
            o = (math.cos(a) * q, 0, math.sin(a) * q) if face == '-y' else (0, math.cos(a) * q, math.sin(a) * q)
            vs.append(bm.verts.new(Vector(c) + Vector(o)))
        bm.faces.new(vs)
    link(bm, key)


# ================================================================ 1. tall thatched cottage
def cottage_03():
    x0, x1, y0, y1 = -3.6, 3.6, -5.5, 5.3
    zp, zj, zw = 0.9, 7.0, 7.4
    yj = y0 - 0.65                      # the loft leans out over the street
    pitch = math.radians(60)
    tp = math.tan(pitch)
    zr = zw + x1 * tp
    bb(x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, BASE, zp, 'Stone')
    bb(x0, x1, y0, y1, zp - 0.1, zj, 'Plaster')
    prism([(x0, zj), (x1, zj), (x1, zw), (0, zr), (x0, zw)], yj, y1, 'y', 'Plaster')
    # thatch, three stepped courses each side, a sagging ridge
    dt = 0.7 / math.cos(pitch)
    ya, yb = yj - 0.75, y1 + 0.55
    ov = 0.7
    for sg in (-1, 1):
        ce, ze = sg * (x1 + ov), zw - ov * tp
        fs = (0.0, 0.34, 0.68, 1.0)
        for i in range(3):
            ca, cb = ce * (1 - fs[i]), ce * (1 - fs[i + 1])
            za, zb = ze + (zr - ze) * fs[i], ze + (zr - ze) * fs[i + 1]
            prism([(ca, za - 0.05), (cb, zb), (cb, zb + dt), (ca + sg * 0.14, za + dt + 0.45 - 0.08 * i)],
                  ya + 0.05 * i, yb - 0.05 * i, 'y', 'Thatch', n=3, sag=0.16)
        prism([(ce + sg * 0.1, ze + dt * 0.5 - 0.5), (ce + sg * 0.42, ze + dt * 0.5), (ce + sg * 0.1, ze + dt * 0.5 + 0.55),
               (ce - sg * 0.35, ze + dt * 0.5)], ya - 0.1, yb + 0.1, 'y', 'ThatchD', n=3, sag=0.16)
        for ye in (ya, yb):
            seg((ce, ye, ze + dt * 0.5 + 0.1), (0, ye, zr + dt * 0.6 + 0.1), 0.36, 'ThatchD', segs=5)
        for fy, f, ls in ((0.72, 0.73, 2.2), (0.45, 0.39, 1.7)):
            y = ya + (yb - ya) * fy
            moss((ce * (1 - f), y, ze + (zr - ze) * f + dt + 0.36 - 0.16 * math.sin(math.pi * fy)), (0, sg, 0),
                 (sg * math.sin(pitch), 0, math.cos(pitch)), ls, 0.36, int(fy * 10))
    zk = zr + dt - 0.1
    seg((0, ya - 0.2, zk), (0, yb + 0.2, zk), 0.55, 'ThatchD', segs=6)
    for k in range(5):
        y = ya + 0.25 + k * (yb - ya - 0.5) / 4
        seg((0, y - 0.1, zk), (0, y + 0.1, zk), 0.62, 'Beam', segs=6)
    # front, ground floor: door at the left, window with shutters, close studs below and above it
    with frame((0, y0, 0)):
        for u in (x0 + 0.24, x1 - 0.24):
            post(u, zp, zj, w=0.5)
        post(-0.25, zp, zj)
        rail(x0, x1, zp + 0.15)
        rail(-0.25, x1, 2.45, w=0.3)
        rail(-0.25, x1, 5.55, w=0.3)
        for u in (0.72, 1.66, 2.6):
            post(u, zp + 0.3, 2.3, w=0.28, d=0.17)
            post(u, 5.7, zj, w=0.28, d=0.17)
        door(-1.85, 2.15, 4.4, 0.6)
        window(1.66, 3.05, 1.5, 1.95, shutters='Shutter', sill=False)
        lantern(-0.25, 4.15, out=0.95)
        bb(-3.25, -0.45, -1.5, 0.0, BASE, 0.3, 'Stone')
        bb(-3.0, -0.7, -0.8, 0.0, 0.2, 0.6, 'Stone')
        # joist ends under the loft
        for k in range(5):
            u = x0 + 0.45 + k * (x1 - x0 - 0.9) / 4
            bb(u - 0.17, u + 0.17, -0.9, 0.0, zj - 0.42, zj - 0.02, 'Beam')
    with frame((0, yj, 0)):  # loft: close studs, one lit window, a short hoist close under the ridge
        rail(x0, x1, zj + 0.2, w=0.46, d=0.26)
        top = lambda u: zw + (x1 - abs(u)) * tp
        for u in (-2.45, -1.2, 1.2, 2.45):
            post(u, zj + 0.4, top(u) + 0.1, w=0.34)
        rail(-1.2, 1.2, 8.35, w=0.3)
        rail(-1.2, 1.2, 11.1, w=0.3)
        window(0, 8.75, 1.35, 1.9, sill=False)
        bb(-0.15, 0.15, -1.4, 0.0, 11.85, 12.2, 'Beam')       # a rope drum on a stub: no long arm, nothing hangs
        seg((-0.27, -1.0, 11.95), (0.27, -1.0, 11.95), 0.52, 'Thatch', segs=8)
    # street-side corner of the right wall, left wall, back wall
    with frame((x1, 0, 0), math.pi / 2):
        for u in (y0 + 0.24, -3.4, y1 - 0.24):
            post(u, zp, zj, w=0.45)
        rail(y0, y1, zj - 0.1)
        rail(y0, -3.4, 2.8, w=0.3)
        rail(4.4, y1, 3.6, w=0.3)
    with frame((x0, 0, 0), -math.pi / 2):
        for u in (-y1 + 0.24, -3.6, -1.1, 1.4, 3.6, -y0 - 0.24):
            post(u, zp, zj - 0.2)
        rail(-y1, -y0, zp + 0.15)
        rail(-y1, -y0, zj - 0.3)
        window(2.5, 2.9, 1.3, 1.9, lit=False, shutters=None)
        window(-2.35, 2.9, 1.3, 1.9, shutters=None)
    with frame((0, y1, 0), math.pi):
        for u in (x0 + 0.24, -1.75, 1.75, x1 - 0.24):
            post(u, zp, zj)
        rail(x0, x1, zp + 0.15)
        rail(x0, x1, zj)
        for u in (-1.0, 1.0):
            post(u, zj + 0.2, zw + (x1 - 1.0) * tp, w=0.34)
        window(0, 2.9, 1.4, 1.9)
        window(0, 8.6, 1.2, 1.6, lit=False, sill=False)
    # wood lean-to on the right, under its own shingle roof
    a, b = -3.5, 4.2
    ex = x1 + 2.75
    zt, sl = 5.35, 0.62
    prism([(x1 - 0.05, zt), (ex + 0.4, zt - (2.75 + 0.4) * sl), (ex + 0.4, zt - (2.75 + 0.4) * sl + 0.3), (x1 - 0.05, zt + 0.42)],
          a - 0.5, b + 0.4, 'y', 'Shingle', n=2, sag=0.12)
    for f in (0.33, 0.66):
        c = x1 + (ex + 0.4 - x1) * f
        z = zt - (c - x1) * sl + 0.33
        prism([(c, z), (c - 0.55, z + 0.55 * sl), (c, z + 0.16)], a - 0.5, b + 0.4, 'y', 'Shingle', n=2, sag=0.12)
    zl = zt - 2.75 * sl
    for y in (a + 0.2, (a + b) / 2, b - 0.2):
        bb(ex - 0.4, ex, y - 0.2, y + 0.2, -0.05, zl, 'Beam')
        bb(ex - 0.5, ex + 0.1, y - 0.3, y + 0.3, BASE, 0.2, 'Stone')
    bb(ex - 0.42, ex - 0.02, a, b, zl - 0.36, zl + 0.02, 'Beam')
    beam((x1, a + 0.2, zt - 0.2), (ex, a + 0.2, zl - 0.15), 0.3, 0.32)
    bb(x1, ex - 0.15, b - 0.15, b, BASE, zl + 0.6, 'WoodL')
    bb(x1 + 0.1, ex - 0.55, a + 0.7, b - 0.2, BASE, 3.05, 'Beam')
    r = 0.37
    cs = [(x1 + 0.1 + r + j * 0.78 + (0.3 if i % 2 else 0), a + 0.68, 0.42 + i * 0.72) for i in range(4) for j in range(3 - i % 2)]
    discs(cs, r, '-y', 'WoodL', 3)
    cs = [(ex - 0.53, a + 1.15 + j * 0.84 + (0.36 if i % 2 else 0), 0.42 + i * 0.72) for i in range(4) for j in range(8)]
    discs(cs, r, '+x', 'WoodL', 4)
    # chimney at the back, on the left slope
    bb(-2.4, -1.0, 2.2, 3.6, 9.0, 16.0, 'Stone')
    bb(-2.58, -0.82, 2.02, 3.78, 15.3, 15.75, 'Stone')
    bb(-2.15, -1.25, 2.45, 3.35, 15.9, 16.12, 'Glass')


# ================================================================ 2. L-shaped stone and board cottage
def cottage_04():
    X0, X1, Y0, Y1 = -6.0, 6.0, -1.0, 5.6    # main block, ridge along the street
    w0, w1, v0 = -5.0, 0.6, -5.5             # wing, gable to the street
    zs, zw = 4.8, 7.1
    tones = ('StoneD', 'StoneL')
    light = ('StoneL', 'StoneL', 'StoneL', 'StoneD')
    corner = ('StoneL', 'StoneD', 'StoneL')
    tp = math.tan(math.radians(50))
    dt = 0.4 / math.cos(math.radians(50))
    ym, half = (Y0 + Y1) / 2, (Y1 - Y0) / 2
    zr = zw + half * tp
    xm, whalf = (w0 + w1) / 2, (w1 - w0) / 2
    wr = zw + whalf * tp
    bb(X0, X1, Y0, Y1, BASE, zs, 'Stone')
    bb(w0, w1, v0, Y0 + 0.5, BASE, zs, 'Stone')
    prism([(Y0, zs), (Y1, zs), (Y1, zw), (ym, zr), (Y0, zw)], X0, X1, 'x', 'Boards')
    vj = v0 - 0.5
    prism([(w0, zs), (w1, zs), (w1, zw), (xm, wr), (w0, zw)], vj, ym, 'y', 'Boards')
    # roofs: main, then the wing running into it
    ov = 0.75
    for sg in (-1, 1):
        prism(stepped(ym + sg * (half + ov), zw - ov * tp, ym, zr, dt, 4, 0.17), X0 - 0.55, X1 + 0.55, 'x', 'Shingle', n=2, sag=0.14)
        prism(stepped(xm + sg * (whalf + ov), zw - ov * tp, xm, wr, dt, 4, 0.17), vj - 0.75, ym, 'y', 'Shingle', n=2, sag=0.05)
        for xe in (X0 - 0.55, X1 + 0.55):
            beam((xe, ym + sg * (half + ov + 0.05), zw - ov * tp + 0.18), (xe, ym, zr + 0.24), 0.2, 0.62, 'ShingleD')
        beam((xm + sg * (whalf + ov + 0.05), vj - 0.75, zw - ov * tp + 0.18), (xm, vj - 0.75, wr + 0.24), 0.2, 0.62, 'ShingleD')
    prism([(ym - 0.45, zr + dt - 0.28), (ym, zr + dt + 0.32), (ym + 0.45, zr + dt - 0.28)], X0 - 0.7, X1 + 0.7, 'x', 'ShingleD', n=2, sag=0.14)
    prism([(xm - 0.45, wr + dt - 0.28), (xm, wr + dt + 0.32), (xm + 0.45, wr + dt - 0.28)], vj - 0.9, ym - 0.6, 'y', 'ShingleD', n=2, sag=0.05)
    # wing front: wide window over the herb box, boarded loft standing out on joist ends
    with frame((0, v0, 0)):
        window(xm, 2.1, 2.4, 1.75, bars=2, shutters='WoodL')
        for k in range(3):
            u = w0 + 0.5 + k * (w1 - w0 - 1.0) / 2
            bb(u - 0.18, u + 0.18, -0.72, 0, zs - 0.42, zs, 'Beam')
        stones(w0 + 1.2, w1 - 1.2, 0.0, zs - 0.5, 21, tones, 0.42, skip=((xm - 2.6, xm + 2.6, 1.5, 4.2),))
    quoins(w0, v0, -1, -1, -0.6, zs - 0.45, corner)
    quoins(w1, v0, 1, -1, -0.6, zs - 0.45, corner)
    with frame((0, vj, 0)):
        bb(w0 - 0.23, w1 + 0.23, -0.26, 0.0, zs - 0.03, zs + 0.39, 'Beam', drop=DB)
        for u in (w0 + 0.2, w1 - 0.2):
            post(u, zs, zw, w=0.42)
        for k in range(1, 6):
            u = w0 + k * (w1 - w0) / 6
            if abs(u - xm) > 1.1:
                post(u, zs + 0.3, zw, w=0.14, d=0.05)
        window(xm, 5.75, 1.5, 1.95, bars=1, sill=False)
        brace((w0 + 0.75, zw + 0.25), (xm - 0.35, wr - 0.55))
        brace((w1 - 0.75, zw + 0.25), (xm + 0.35, wr - 0.55))
    # herb box
    bx0, bx1, by0, by1 = xm - 2.2, xm + 2.2, v0 - 1.35, v0 - 0.2
    bb(bx0, bx1, by0, by1, BASE + 0.9, 0.95, 'WoodL')
    bb(bx0 + 0.14, bx1 - 0.14, by0 + 0.14, by1 - 0.1, 0.5, 1.0, 'ShingleD')
    for u in (bx0 + 0.02, xm, bx1 - 0.02):
        bb(u - 0.13, u + 0.13, by0 - 0.1, by0 + 0.1, BASE + 0.9, 1.08, 'Beam')
    for k, (sc, h) in enumerate((((.8, .8, 1.5), .5), ((1.1, .9, .8), .42), ((.7, .7, 1.7), .42), ((1, .8, 1.0), .46))):
        blob(h, (bx0 + 0.5 + k * 1.13, (by0 + by1) / 2, 1.22), 'Green', scale=sc, seed=k + 3)
    # porch in the corner of the L
    px, py = 6.0, -4.1
    bb(w1, px, py, Y0, BASE, 0.4, 'StoneD')
    bb(1.0, 3.4, py - 0.9, py, BASE, 0.05, 'Stone')
    zt, sl = 6.05, 0.42
    prism([(Y0, zt), (py - 0.55, zt - (Y0 - py + 0.55) * sl), (py - 0.55, zt - (Y0 - py + 0.55) * sl + 0.3), (Y0, zt + 0.42)],
          w1 - 0.1, px + 0.4, 'x', 'Shingle', n=2, sag=0.1)
    c = (Y0 + py) / 2 - 0.2
    z = zt - (Y0 - c) * sl + 0.34
    prism([(c, z), (c + 0.6, z + 0.6 * sl), (c, z + 0.17)], w1, px + 0.4, 'x', 'Shingle', n=2, sag=0.1)
    zb = zt - (Y0 - py - 0.25) * sl
    bb(w1 - 0.1, px + 0.2, py + 0.05, py + 0.45, zb - 0.42, zb, 'Beam')
    for x in (3.55, px - 0.3):
        bb(x - 0.22, x + 0.22, py + 0.03, py + 0.47, 0.3, zb - 0.3, 'WoodL')
        bb(x - 0.32, x + 0.32, py - 0.07, py + 0.57, 0.3, 0.75, 'StoneL')
    beam((3.55, py + 0.25, zb - 1.6), (4.7, py + 0.25, zb - 0.35), 0.24, 0.26)
    beam((px - 0.3, py + 0.25, zb - 0.35), (px - 0.3, Y0, zt - 0.25), 0.3, 0.3)
    bb(3.75, px - 0.5, py + 0.2, py + 0.32, 1.7, 1.95, 'WoodL')
    for k in range(3):
        bb(4.0 + k * 0.52, 4.16 + k * 0.52, py + 0.2, py + 0.32, 0.4, 1.7, 'WoodL')
    with frame((w1, 0, 0), math.pi / 2):     # lantern on the wing's wall beside the door, clear of the way in
        lantern(-3.0, 3.6, out=0.6)
    with frame((0, Y0, 0)):
        door(2.15, 2.15, 4.2, 0.45)
        window(4.75, 2.1, 1.3, 1.75)
        stones(3.6, X1 - 0.3, 0.4, 5.0, 23, tones, 0.3, skip=((3.7, 5.8, 1.5, 4.2),))
    # right side: the chimney; stone and one window each side of it
    with frame((X1, 0, 0), math.pi / 2):
        stones(Y0 + 0.1, 0.95, -0.3, zs - 0.2, 25, light, 0.62, w=(0.75, 1.15))
        stones(3.65, Y1 - 1.1, -0.3, zs - 0.4, 26, light, 0.7, w=(0.7, 1.0))
        rail(Y0, Y1, zs + 0.1, w=0.4)
        for u in (0.3, 4.3):
            post(u, zs + 0.2, zw + (half - abs(u - ym)) * tp, w=0.16, d=0.05)
    bb(X1 - 0.1, X1 + 1.35, 1.0, 3.6, BASE, 5.2, 'Stone')
    prism([(1.0, 5.2), (3.6, 5.2), (3.0, 6.4), (1.6, 6.4)], X1 - 0.1, X1 + 1.35, 'x', 'StoneD')
    bb(X1 + 0.05, X1 + 1.35, 1.6, 3.0, 6.3, 13.0, 'Stone')
    bb(X1 - 0.12, X1 + 1.52, 1.43, 3.17, 12.2, 12.65, 'StoneD')
    bb(X1 + 0.3, X1 + 1.1, 1.85, 2.75, 12.9, 13.12, 'Glass')
    with frame((X1 + 1.35, 0, 0), math.pi / 2):
        stones(1.0, 3.6, -0.2, 5.0, 27, light, 0.45)
        stones(1.6, 3.0, 6.8, 12.0, 28, light, 0.2)
    # left side
    with frame((X0, 0, 0), -math.pi / 2):
        window(-2.3, 2.1, 1.5, 1.75, shutters='WoodL')
        stones(-Y1 + 1.2, -Y0 - 0.4, -0.3, zs - 0.4, 29, tones, 0.06, skip=((-4.1, -0.5, 1.5, 4.2),))
        rail(-Y1, -Y0, zs + 0.1, w=0.4)
        window(-ym, 6.6, 1.2, 1.6, lit=False, sill=False)
        for u in (-4.3, -0.3):
            post(u, zs + 0.2, zw + (half - abs(-u - ym)) * tp, w=0.16, d=0.05)
    with frame((w0, 0, 0), -math.pi / 2):
        window(3.3, 2.1, 1.2, 1.75, lit=False)
        rail(-Y0 + 0.0, -vj, zs + 0.1, w=0.4)
        stones(1.2, 4.4, -0.3, zs - 0.4, 33, tones, 0.08, skip=((2.3, 4.3, 1.5, 4.2),))
    with frame((w1, 0, 0), math.pi / 2):
        rail(vj, Y0, zs + 0.1, w=0.4)
        stones(v0 + 1.2, Y0 - 0.2, 0.5, 2.9, 35, light, 0.3)
    # back
    with frame((0, Y1, 0), math.pi):
        bb(-X1 - 0.22, -X0 + 0.22, -0.22, 0.0, zs - 0.1, zs + 0.3, 'Beam', drop=DB)
        window(-3.0, 2.1, 1.5, 1.75, shutters='WoodL')
        window(2.6, 2.1, 1.5, 1.75, lit=False, shutters='WoodL')
        stones(-X1 + 1.2, -X0 - 1.2, -0.3, zs - 0.4, 31, light, 0.13, skip=((-4.9, -1.1, 1.5, 4.2), (0.7, 4.5, 1.5, 4.2)))
        for k in range(5):
            post(-4.9 + k * 2.45, zs + 0.2, zw - 0.3, w=0.16, d=0.05)
    quoins(X1, Y1, 1, 1, -0.6, zs - 0.1, corner)
    quoins(X0, Y1, -1, 1, -0.6, zs - 0.1, corner)


# ================================================================ 3. cooper's workshop
def workshop_03():
    x0, x1, y0, y1 = -6.6, 6.6, -2.4, 6.0
    zp, zw = 1.0, 6.9
    ym, half = (y0 + y1) / 2, (y1 - y0) / 2
    pitch = math.radians(53)
    tp = math.tan(pitch)
    zr = zw + half * tp
    dt = 0.45 / math.cos(pitch)
    ya = -6.6                                # eave of the arcade
    sl = 0.44
    ze = zw - (y0 - ya) * sl
    g0, g1, gh = -5.3, -0.5, 5.2             # gate opening
    depth = 2.6
    zh = 10.0                                # where the clipped gables start (outer face)
    th = math.tan(math.radians(58))
    xe = x1 + 0.55
    run = (zr + dt - zh) / th
    cuts = []
    for s in (-1, 1):
        cuts.append(((s * xe, 0, zh), (s * math.sin(math.radians(58)), 0, math.cos(math.radians(58)))))
    inner = [((s * (xe - 0.55), 0, zh), no) for s, (_, no) in zip((-1, 1), cuts)]
    # stone: plinth and the arcade's floor
    bb(x0 - 0.15, g0, y0 - 0.15, y1 + 0.15, BASE, zp, 'Stone')
    bb(g1, x1 + 0.15, y0 - 0.15, y1 + 0.15, BASE, zp, 'Stone')
    bb(g0 - 0.2, g1 + 0.2, y0 + depth, y1 + 0.15, BASE, zp, 'Stone')
    bb(x0 - 0.15, x1 + 0.15, ya + 0.35, y0 + depth + 0.1, BASE, 0.2, 'Stone')
    # walls round the gate, the loft over it
    bb(x0, g0, y0, y1, zp - 0.1, gh, 'PlasterW')
    bb(g1, x1, y0, y1, zp - 0.1, gh, 'PlasterW')
    bb(g0 - 0.1, g1 + 0.1, y0 + depth + 0.3, y1, zp - 0.1, gh, 'PlasterW')
    prism([(y0, gh), (y1, gh), (y1, zw), (ym, zr), (y0, zw)], x0, x1, 'x', 'PlasterW', clip=inner)
    # inside the gate: a board wall, a lit panel behind the casks on the shelf
    bb(g0 - 0.05, g1 + 0.05, y0 + depth, y0 + depth + 0.2, 0.2, gh, 'WoodL')
    bb(g0 + 0.7, g1 - 0.45, y0 + depth - 0.06, y0 + depth + 0.1, 2.65, 4.85, 'Glow')
    bb(g0 - 0.05, g0 + 0.12, y0 + 0.1, y0 + depth, 0.2, gh, 'Boards')
    bb(g0 + 0.1, g0 + 0.18, y0 + 0.45, y0 + 1.75, 2.2, 4.4, 'Glow')      # a second one on the side wall, for who comes from the right
    bb(g0 + 0.1, g0 + 0.26, y0 + 1.04, y0 + 1.16, 2.2, 4.4, 'Beam')
    bb(g1 - 0.12, g1 + 0.05, y0 + 0.1, y0 + depth, 0.2, gh, 'Boards')
    bb(g0, g1, y0 + 0.1, y0 + depth, gh - 0.25, gh + 0.05, 'Beam')
    yr = y0 + depth - 0.5
    for x in (g0 + 0.5, g1 - 0.35):
        bb(x - 0.14, x + 0.14, yr, yr + 0.3, 0.2, gh, 'Beam')
    bb(g0 + 0.64, g1 - 0.49, yr - 0.45, yr + 0.45, 2.45, 2.65, 'Beam')
    for x, z in ((-3.75, 2.65), (-2.35, 2.65), (-3.0, 0.2)):
        barrel((x, yr - 0.05, z), 0.5, 1.45, key='Boards', segs=6, hoops=False)
    # main roof with clipped gables; the front slope runs on over the arcade
    for sg in (-1, 1):
        if sg < 0:
            lo = stepped(ya, ze, y0, zw, 0.55, 2, 0.17)[2:]     # top points, ridge side first
            up = stepped(y0, zw, ym, zr, dt, 4, 0.17)[2:]
            up[-1] = (up[-1][0], up[-1][1] - 0.02)
            prof = [(ya, ze), (y0, zw), (ym, zr)] + up + lo[1:]
        else:
            prof = stepped(y1 + 0.75, zw - 0.75 * tp, ym, zr, dt, 5, 0.17)
        prism(prof, -xe, xe, 'x', 'Tile', n=2, sag=0.12, clip=cuts)
    zt = zr + dt
    for s in (-1, 1):
        hw = (zt - zh) / tp
        lo_z, out = zh - 0.5, 0.5 / th
        hl = hw + 0.5 / tp
        tri = [(s * (xe + out), ym - s * hl, lo_z), (s * (xe + out), ym + s * hl, lo_z), (s * (xe - run), ym, zt)]
        n = Vector(cuts[0 if s < 0 else 1][1])
        plate([Vector(p) + n * 0.14 for p in tri], 0.45, 'Tile')
        # one course line across the hip
        m = [Vector(tri[0]).lerp(Vector(tri[2]), 0.42), Vector(tri[1]).lerp(Vector(tri[2]), 0.42)]
        plate([m[0] + n * 0.3, m[1] + n * 0.3, Vector(tri[2]) + n * 0.16], 0.2, 'Tile')
        for q in (0, 1):                      # hips
            a = Vector(tri[q]) + n * 0.12
            beam(a, Vector((s * (xe - run), ym, zt + 0.12)), 0.42, 0.34, 'TileD')
        beam(Vector(tri[0]) + n * 0.02, Vector(tri[1]) + n * 0.02, 0.24, 0.5, 'TileD')
        # rakes under the clipped part
        for sg in (-1, 1):
            e = (y1 + 0.8, zw - 0.8 * tp) if sg > 0 else (y0, zw)
            k = (ym + sg * (hw + 0.25), zh - 0.25 / 1 * tp - dt)
            beam((s * xe, e[0], e[1] + 0.3), (s * xe, k[0], k[1] + 0.3), 0.2, 0.75, 'TileD')
        beam((s * xe, ya - 0.05, ze + 0.24), (s * xe, y0, zw + 0.24), 0.2, 0.68, 'TileD')
    prism([(ym - 0.48, zt - 0.3), (ym, zt + 0.36), (ym + 0.48, zt - 0.3)], -xe + run - 0.25, xe - run + 0.25, 'x', 'TileD')
    # loft dormer over the casks: gable with a lit window
    dx, dw = 3.0, 1.35
    yd, zb, zd = y0 + 0.35, zw + 0.6, 10.0
    prism([(dx - dw, zb), (dx + dw, zb), (dx + dw, zd), (dx, zd + 1.35), (dx - dw, zd)], yd, ym, 'y', 'PlasterW')
    for s in (-1, 1):
        prism([(dx + s * (dw + 0.45), zd - 0.45), (dx, zd + 1.35), (dx, zd + 1.85), (dx + s * (dw + 0.5), zd + 0.05)], yd - 0.6, ym, 'y', 'Tile')
        beam((dx + s * (dw + 0.5), yd - 0.6, zd - 0.24), (dx, yd - 0.6, zd + 1.57), 0.16, 0.5, 'TileD')
    with frame((0, yd, 0)):
        window(dx, zb + 0.75, 1.35, 1.6, sill=True)
        for s in (-1, 1):
            post(dx + s * (dw - 0.16), zb, zd + 0.1, w=0.3)
    # arcade: four posts on stone feet, beam, single braces
    py = ya + 0.75
    zb = ze + 0.75 * sl
    bb(x0 - 0.3, x1 + 0.3, py - 0.2, py + 0.2, zb - 0.45, zb, 'Beam')
    for x, br in ((x0 + 0.2, 1), (-0.1, 1), (x1 - 0.2, -1)):
        bb(x - 0.23, x + 0.23, py - 0.22, py + 0.22, 0.15, zb - 0.3, 'Beam')
        bb(x - 0.36, x + 0.36, py - 0.36, py + 0.36, BASE, 0.75, 'Stone')
        beam((x, py, zb - 1.5), (x + br * 1.25, py, zb - 0.3), 0.26, 0.28)
    # front wall: gate frame, both leaves wide open: the lit back wall shows from either side of the street, window over the casks
    with frame((0, y0, 0)):
        for u in (g0 - 0.2, g1 + 0.2):
            post(u, 0.2, gh + 0.4, w=0.46, d=0.3)
        rail(g0 - 0.45, g1 + 0.45, gh + 0.2, w=0.5, d=0.34)
        for u in (x0 + 0.24, 2.7, x1 - 0.24):
            post(u, zp, zw + 0.3)
        rail(g1 + 0.4, x1, zp + 0.15)
        rail(g1 + 0.4, x1, 5.35, w=0.34)
        brace((0.15, 1.4), (2.4, 5.1))
        window(4.6, 2.5, 2.0, 1.9, bars=2, shutters='Shutter')
    for hinge, s, ang in ((g0, 1, -2.2), (g1, -1, 2.0)):
        with frame((hinge, y0 - 0.1, 0), ang):
            w = 2.38
            bb(*sorted((0, s * w)), -0.09, 0.09, 0.28, gh - 0.08, 'Boards')
            for f in (0.33, 0.67):
                for yy in (-0.11, 0.11):
                    cbox((0.08, 0.04, gh - 0.4), (s * w * f, yy, gh / 2 + 0.1), 'Beam', drop=('-x', '+x', '-z', '+z', '+y' if yy < 0 else '-y'))
            for z in (1.0, 4.4):
                bb(*sorted((0, s * w * 0.9)), -0.16, 0.16, z, z + 0.28, 'Beam')
            a, b = (s * 0.15, 1.2), (s * w * 0.88, 4.45)
            beam((a[0], 0, a[1]), (b[0], 0, b[1]), 0.3, 0.26)
    # casks and staves under the arcade
    barrel((2.0, y0 - 1.0, 0.2), 0.78, 2.0, segs=7)
    barrel((3.6, y0 - 1.05, 0.2), 0.78, 2.0, segs=7)
    barrel((5.3, py + 0.35, 1.1), 0.95, 2.3, axis=(0, 1, 0), segs=8)
    for y in (py + 0.6,):
        bb(4.4, 6.2, y - 0.14, y + 0.14, 0.2, 0.5, 'Beam')
    for k in range(2):
        beam((0.5 + k * 0.32, y0 - 1.0 + 0.05 * k, 0.2), (0.4 + k * 0.3, y0 - 0.25, 3.7 - 0.28 * (k % 2)), 0.26, 0.1, 'WoodL')
    # the trade's sign on the right post: a pale cask on a dark round board; the lantern on the middle post, gate side
    sx, sy, sz = x1 - 0.2, py - 0.22, 3.95
    seg((sx, sy, sz), (sx, sy - 0.12, sz), 0.7, 'WoodL', segs=8)
    seg((sx, sy, sz), (sx, sy - 0.18, sz), 0.6, 'Glass', segs=8)
    plate([(sx + u, sy - 0.25, sz + z) for u, z in ((-0.23, -0.46), (0.23, -0.46), (0.35, 0), (0.23, 0.46), (-0.23, 0.46), (-0.35, 0))],
          0.08, 'PlasterW')
    for z in (-0.25, 0.25):
        cbox((0.62, 0.05, 0.06), (sx, sy - 0.26, sz + z), 'Glass', drop=DB)
    with frame((-0.33, py, 0), -math.pi / 2):
        lantern(0, 3.35, out=0.85)
    # sides and back
    for yaw, X, s in ((math.pi / 2, x1, 1), (-math.pi / 2, x0, -1)):
        with frame((X, 0, 0), yaw):
            f = lambda y: s * y
            a, b = sorted((f(y0), f(y1)))
            rail(a, b, zp + 0.15)
            rail(a, b, 6.35, w=0.44)
            for y in (y0 + 0.24, -0.15, 3.75, y1 - 0.24):
                post(f(y), zp, 6.2)
            brace((f(y1 - 0.5), 1.3), (f(4.0), 6.0))
            for y in (0.7, 2.9):
                post(f(y), 6.5, zh - 0.4, w=0.34)
            window(f(ym), 2.6, 1.6, 1.9, lit=s < 0, shutters='Shutter' if s > 0 else None)
            window(f(ym), 7.4, 1.4, 1.5, lit=s > 0, sill=False)
    with frame((0, y1, 0), math.pi):
        rail(-x1, -x0, zp + 0.15)
        for u in (-x1 + 0.24, -3.4, 0.0, 3.4, -x0 - 0.24):
            post(u, zp, zw - 0.4)
        window(-1.7, 2.6, 1.6, 1.9, lit=True)
        window(1.7, 2.6, 1.6, 1.9, lit=False)
        brace((-6.0, 1.3), (-3.7, 5.8))
    # chimney of the bending fire, back right
    bb(3.2, 4.9, 3.0, 4.6, 8.0, 15.0, 'Stone')
    bb(3.0, 5.1, 2.8, 4.8, 14.1, 14.6, 'Stone')
    bb(3.5, 4.6, 3.3, 4.3, 14.9, 15.12, 'Glass')


HOUSES = {'03': ('city_cottage_03', 'cot3', cottage_03), '04': ('city_cottage_04', 'cot4', cottage_04),
          '05': ('city_workshop_03', 'ws3', workshop_03)}


# ---------------------------------------------------------------- drop what no camera sees (as in lzejsze/domy.py)
def cull(bms):
    rng = random.Random(7)
    verts, polys, normals = [], [], []
    for bm in bms:
        for f in bm.faces:
            polys.append(list(range(len(verts), len(verts) + len(f.verts))))
            verts.extend(v.co.copy() for v in f.verts)
            normals.append(f.normal.copy())
    tree = BVHTree.FromPolygons(verts, polys, epsilon=0.0)
    lo = Vector([min(v[i] for v in verts) for i in range(3)])
    hi = Vector([max(v[i] for v in verts) for i in range(3)])
    half = max(hi.x - lo.x, hi.y - lo.y) / 2
    views = []
    for i in range(420):
        a, near = i * 2.399963, i % 3
        if near == 0:
            c, s = math.cos(a), math.sin(a)
            k, off = 1 / max(abs(c), abs(s)), rng.uniform(-1, 5)
            p = (c * k * (hi.x + off), s * k * (hi.y + off), rng.uniform(0.3, 9))
        else:
            r = half + (rng.uniform(5, 22) if near == 1 else rng.uniform(22, 90))
            p = (r * math.cos(a), r * math.sin(a), rng.uniform(-3, 8) if i % 2 else rng.uniform(4, hi.z + 25))
        views.append(Vector(p))
    rng.shuffle(views)

    def free(p, n, view):
        d = view - p
        left = d.length
        d /= left
        if d.dot(n) < 0.01:
            return False
        p = p + n * 0.0012
        while left > 0:
            hit, _, i, dist = tree.ray_cast(p, d, left)
            if hit is None:
                return True
            if normals[i].dot(d) > 1e-4:   # the ray leaves through a front seen from the camera: covered
                return False
            p = hit + d * 0.0005
            left -= dist + 0.0005
        return True

    for bm in bms:
        dead = []
        for f in bm.faces:
            a = [v.co for v in f.verts]
            tri = [(a[0], a[i], a[i + 1]) for i in range(1, len(a) - 1)]
            size = [(t[1] - t[0]).cross(t[2] - t[0]).length for t in tri]
            if f.calc_area() < 1e-5:
                dead.append(f)
                continue
            for _ in range(min(400, 50 + int(sum(size) * 12))):
                t = rng.choices(tri, size)[0]
                u, v = rng.random(), rng.random()
                if u + v > 1:
                    u, v = 1 - u, 1 - v
                p = t[0] + (t[1] - t[0]) * u + (t[2] - t[0]) * v
                if any(free(p, f.normal, w) for w in rng.sample(views, 140)):
                    break
            else:
                dead.append(f)
        bmesh.ops.delete(bm, geom=dead, context='FACES')


def build(k):
    name, pre, fn = HOUSES[k]
    clear()
    PARTS.clear()
    RND.seed(11)
    fn()
    bms = list(PARTS.values())
    raw = sum(len(f.verts) - 2 for bm in bms for f in bm.faces)
    lo = [min(v.co[i] for bm in bms for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for bm in bms for v in bm.verts) for i in range(3)]
    mid = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
    if k == '03':       # v3 cut the hoist short; the footprint and the door stay where v2 had them
        mid.y = -1.08
    for bm in bms:
        bmesh.ops.translate(bm, vec=-mid, verts=bm.verts)
        bm.normal_update()
    cull(bms)
    out, total = [], 0
    for key, bm in PARTS.items():
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.3), verts=bm.verts, edges=bm.edges, use_dissolve_boundaries=False)
        bmesh.ops.triangulate(bm, faces=bm.faces, ngon_method='EAR_CLIP')
        part, rbx, col = MT[key]
        me = bpy.data.meshes.new('%s_%s__%s' % (pre, part, rbx))
        bm.to_mesh(me)
        bm.free()
        m = bpy.data.materials.new('%s_%s' % (pre, part))
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = lin(col)
        b.inputs['Roughness'].default_value = 0.9
        if key == 'Glow':
            b.inputs['Emission Color'].default_value = lin(col)
            b.inputs['Emission Strength'].default_value = 1.0
        me.materials.append(m)
        o = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
        total += len(me.polygons)
    PARTS.clear()
    lo = [min(v.co[i] for o in out for v in o.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for o in out for v in o.data.vertices) for i in range(3)]
    print('HOUSE', name, 'meshes', len(out), 'tris', raw, '->', total, {o.name: len(o.data.polygons) for o in out})
    print('  BOX', [round(v, 2) for v in lo], [round(v, 2) for v in hi], 'shift', [round(-v, 2) for v in mid])
    for o in out:
        o.select_set(True)
    bpy.context.view_layer.objects.active = out[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, '%s_%s.glb' % (VER, name)), export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True)


# ---------------------------------------------------------------- renders
def one_sided(m):
    """Back faces are see-through, as in Roblox: an inside-out or missing face shows."""
    nt = m.node_tree
    out, b = nt.nodes['Material Output'] if 'Material Output' in nt.nodes else next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), \
        next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    mix, geo, tr = (nt.nodes.new(t) for t in ('ShaderNodeMixShader', 'ShaderNodeNewGeometry', 'ShaderNodeBsdfTransparent'))
    nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
    nt.links.new(b.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    if b.inputs['Emission Strength'].default_value > 0.5:
        b.inputs['Emission Strength'].default_value = 1.6


def load(path, x=0.0, yaw=0.0):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    for o in set(bpy.data.objects) - old:
        if o.type == 'MESH':
            o.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(yaw, 4, 'Z') @ o.matrix_world
            for m in o.data.materials:
                one_sided(m)


def stage():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = int(os.environ.get('SAMPLES', '32'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 85
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.75
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#51658F')
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    me = bpy.data.meshes.new('ground')
    me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new('ground')
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = lin('#5B5A50')
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new('ground', me))
    for e, c, rot in ((2.6, (1.0, 0.72, 0.52), (58, 0, -38)), (0.5, (0.55, 0.65, 0.9), (50, 0, 140))):
        d = bpy.data.lights.new('sun', 'SUN')
        d.energy, d.color, d.angle = e, c, 0.05
        o = bpy.data.objects.new('sun', d)
        o.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(o)


def shoot(loc, aim, lens, name):
    sc = bpy.context.scene
    d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    d.lens, d.clip_end = lens, 2000
    cam.location = loc
    cam.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, name)
    bpy.ops.render.render(write_still=True)


if 'render' in ARGS:
    pick = [a for a in ARGS if a in HOUSES or a == 'row'] or [*HOUSES, 'row']
    for k in pick:
        clear()
        if k == 'row':   # both sides of today's street: the new three between today's cottage and workshop, 60 studs away
            old = os.path.join(HERE, '..', 'lzejsze')
            for p, x in ((os.path.join(old, 'dom_chata.glb'), -33), (os.path.join(HERE, '%s_city_cottage_03.glb' % VER), -19),
                         (os.path.join(HERE, '%s_city_cottage_04.glb' % VER), -2), (os.path.join(HERE, '%s_city_workshop_03.glb' % VER), 17),
                         (os.path.join(old, 'dom_warsztat.glb'), 37)):
                load(p, x)
            stage()
            shoot((0, -66, 6), (2, 0, 7), 30, VER + '_row.jpg')
            continue
        name = HOUSES[k][0]
        load(os.path.join(HERE, '%s_%s.glb' % (VER, name)))
        stage()
        two = {'03': ((-9, -26, 17), (0, 0, 5.4)), '04': ((24, -14, 7), (0, 0, 5.8)), '05': ((-3, -22, 6), (0, 0, 5.8))}[k]
        for n, loc, aim in ((1, (11, -26, 6), (0, 0, 7)), (2, *two), (3, (-18, 24, 10), (0, 0, 6))):
            if not os.environ.get('SHOT') or str(n) in os.environ['SHOT']:
                shoot(loc, aim, 26, '%s_%s_%d.jpg' % (VER, name, n))
elif 'check' in ARGS:   # rays from all round the exported GLB: the first face hit must look at the ray's start
    for k in [a for a in ARGS if a in HOUSES] or HOUSES:
        clear()
        bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '%s_%s.glb' % (VER, HOUSES[k][0])))
        vs, ps, names = [], [], []
        for o in [o for o in bpy.data.objects if o.type == 'MESH']:
            assert o.name == o.data.name, (o.name, o.data.name)
            n0 = len(vs)
            vs += [o.matrix_world @ v.co for v in o.data.vertices]
            for p in o.data.polygons:
                ps.append([n0 + i for i in p.vertices])
                names.append(o.name)
        tree, rr = BVHTree.FromPolygons(vs, ps, epsilon=0.0), random.Random(3)
        hits, bad = 0, {}
        for _ in range(200000):
            a, z = rr.uniform(0, 2 * math.pi), rr.choice((rr.uniform(0.5, 9), rr.uniform(9, 45)))
            r = rr.uniform(14, 45)
            p = Vector((r * math.cos(a), r * math.sin(a), z))
            d = (Vector((rr.uniform(-7.5, 7.5), rr.uniform(-7, 7), rr.uniform(0, 15))) - p).normalized()
            hit, no, i, _ = tree.ray_cast(p, d)
            if hit is not None and hit.z > 0.02:
                hits += 1
                if no.dot(d) > 1e-3:
                    q = bad.setdefault(names[i], [0, [round(c, 1) for c in hit]])
                    q[0] += 1
        print('CHECK', HOUSES[k][0], 'tris', len(ps), 'hits', hits, 'back faces first', sum(q[0] for q in bad.values()), bad)
else:
    for k in [a for a in ARGS if a in HOUSES] or HOUSES:
        build(k)
