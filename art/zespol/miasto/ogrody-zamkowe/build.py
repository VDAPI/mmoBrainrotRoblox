"""Ogrody zamkowe (miasto.ogrody-zamkowe, R22 nr 2): the upper town's formal gardens, vineyard and herb beds.

v3 = v2 corrected (waisted vines, darker bed, patinated stag, short cone tip, stained planters).
Six models per version, each its own GLB with its own pivot (centre of the footprint at ground level z = 0, front =
Blender -Y; stone feet go 0.3 below the ground for slopes). 1 unit = 1 stud, Z up, GLB exported Y up.
Meshes `ozk_<model>_<part>__<RobloxMaterial>`, one colour per mesh, no textures, no lights.

    krzew_a   clipped shrub a      v1 ball on a trunk, round urn     v2 two balls on a trunk, square planter
    krzew_b   clipped shrub b      v1 spiral, round urn              v2 stepped cone, square planter
    zegar     sundial              v1 flat brass dial on a baluster  v2 slanted stone disc in a stone cradle
    posag     garden statue        v1 seated stone lion with shield  v2 bronze stag on a stone plinth
    winorosl  vine row, module 6   the same in both versions (single stakes, leafy garland, no cross wires)
    rabata    herb bed 5 x 3       the same in both versions (lavender, sage, rosemary, thyme)

    python3 build.py 1|2|3 [--no-glb]          builds, prints the budget, writes vN_<model>.glb and vN.glb
Scene and renders: scene.py (imports this file).
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler, noise

HERE = os.path.dirname(os.path.abspath(__file__))
pi, tau = math.pi, 2 * math.pi

# part -> (Roblox material, colour, roughness, metallic); greens, stone: the accepted city_garden_* (ogrody v5)
PAL = {
    'lisc': ('Grass', '#4A633F', .94, 0), 'lisc_ciemny': ('Grass', '#34482F', .95, 0),
    'lisc_jasny': ('Grass', '#567148', .93, 0), 'kora': ('Wood', '#4B3A35', .95, 0),
    'tyczki': ('Wood', '#5A4838', .92, 0), 'grona': ('SmoothPlastic', '#4A3A5A', .55, 0),
    'kamien': ('Slate', '#86827A', .9, 0), 'kamien_jasny': ('Slate', '#98938A', .89, 0),
    'kamien_brud': ('Slate', '#57534D', .94, 0), 'mech': ('Grass', '#4A5E34', .96, 0),
    'mosiadz': ('Metal', '#8F7844', .45, .6), 'mosiadz_ciemny': ('Metal', '#4A3B22', .5, .6),
    'braz': ('Metal', '#5E5138', .5, .55), 'patyna': ('Metal', '#54705F', .72, .25),
    'ziola_ciemne': ('Grass', '#3E4A2C', .97, 0), 'szalwia': ('Grass', '#7E8C70', .94, 0),
    'lawenda': ('SmoothPlastic', '#6E6390', .88, 0),
    # v3, herb bed: darker, dirtier curb and sage
    'kamien_ciemny': ('Slate', '#706C65', .93, 0), 'szalwia_ciemna': ('Grass', '#66735A', .95, 0),
}
LIMIT = {'krzew_a': (200, 3), 'krzew_b': (200, 3), 'zegar': (500, 5), 'posag': (900, 5), 'winorosl': (350, 4),
         'rabata': (350, 4)}
LABEL = {'krzew_a': 'Krzew a', 'krzew_b': 'Krzew b', 'zegar': 'Zegar słoneczny', 'posag': 'Posąg',
         'winorosl': 'Winorośl, moduł 6', 'rabata': 'Rabata ziół 5 x 3'}
rng = random.Random(22)
GEO = {}
VER = 1            # set by build(); v3 = v2 with the critic's corrections, v1 and v2 stay reproducible


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


# ------------------------------------------------------------------------------------------------ geometry
def put(m, verts, faces, M=None):
    g = GEO.setdefault(m, ([], []))
    off = len(g[0])
    g[0].extend((M @ Vector(v)) if M else Vector(v) for v in verts)
    g[1].extend([i + off for i in f] for f in faces)


def put_bm(m, bm, M=None, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    put(m, [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], M)
    bm.free()


def T(x=0, y=0, z=0, rx=0, ry=0, rz=0):
    return Matrix.Translation((x, y, z)) @ Euler((rx, ry, rz)).to_matrix().to_4x4()


def j(s):
    return rng.uniform(-s, s)


def lathe(m, prof, segs, M=None, a0=0.0, top=True, bottom=False, wob=0.0, m_of=None):
    """prof [(r, z)] bottom to top round z; r = half the WIDTH for segs 4 (square plan, sides along x / y)."""
    k = 1 / math.cos(pi / 4) if segs == 4 else 1
    if segs == 4:
        a0 += pi / 4
    v, f = [], []
    for r, z in prof:
        for i in range(segs):
            a = a0 + tau * i / segs
            w = 1 + j(wob)
            v.append((r * k * math.cos(a) * w, r * k * math.sin(a) * w, z + j(wob * .4)))
    n = len(prof)
    for s in range(n - 1):
        fl = [[s * segs + i, s * segs + (i + 1) % segs, (s + 1) * segs + (i + 1) % segs, (s + 1) * segs + i]
              for i in range(segs)]
        if m_of:
            put(m_of(s), v, fl, M)
        else:
            f += fl
    if top:
        fl = [[(n - 1) * segs + i for i in range(segs)]]
        put(m_of(n - 1) if m_of else m, v, fl, M)
    if bottom:
        f.append([i for i in range(segs)][::-1])
    if f:
        put(m, v, f, M)


def box(m, c, s, rot=(0, 0, 0), M=None, taper=1.0, bottom=False, wob=0.0):
    x, y, z = (q / 2 for q in s)
    v = [Vector((sx * x * (taper if sz > 0 else 1) + j(wob), sy * y * (taper if sz > 0 else 1) + j(wob),
                 sz * z + (j(wob) if sz > 0 else 0)))
         for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]]
    if bottom:
        f.append([3, 2, 1, 0])
    L = T(*c, *rot)
    put(m, v, f, M @ L if M else L)


def path_tube(m, pts, radii, segs=4, M=None, cap=True):
    """Tube through pts; a radius of 0 at the end makes a point."""
    pts = [Vector(p) for p in pts]
    v, f, rings = [], [], []
    ref = Vector((0.13, 0.31, 1)).normalized()
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = d.cross(ref if abs(d.dot(ref)) < .92 else Vector((1, .2, 0))).normalized()
        w = d.cross(u)
        if radii[i] <= 1e-4:
            rings.append([len(v)])
            v.append(p)
        else:
            rings.append(list(range(len(v), len(v) + segs)))
            v += [p + (u * math.cos(tau * k / segs) + w * math.sin(tau * k / segs)) * radii[i] for k in range(segs)]
    for A, B in zip(rings, rings[1:]):
        for k in range(segs):
            q = (k + 1) % segs
            f.append([A[k], A[q], B[0]] if len(B) == 1 else [A[k], A[q], B[q], B[k]])
    if cap and len(rings[-1]) > 1:
        f.append(rings[-1])
    put(m, v, f, M)


def leafball(m, c, r, segs, rings, sz=1.0, wob=.05, m_low=None, low=-.35):
    """Clipped foliage: a sphere of facets, every other ring turned half a step."""
    v = [Vector((0, 0, -r * sz))]
    for k in range(1, rings + 1):
        t = -pi / 2 + pi * k / (rings + 1)
        for i in range(segs):
            a = tau * (i + .5 * (k % 2)) / segs
            q = r * (1 + j(wob))
            v.append(Vector((q * math.cos(t) * math.cos(a), q * math.cos(t) * math.sin(a), q * math.sin(t) * sz)))
    v.append(Vector((0, 0, r * sz)))
    R = lambda k, i: 1 + (k - 1) * segs + i % segs
    f = [[0, R(1, i + 1), R(1, i)] for i in range(segs)]
    for k in range(1, rings):
        o = k % 2
        for i in range(segs):
            if o:
                f += [[R(k, i), R(k, i + 1), R(k + 1, i + 1)], [R(k, i), R(k + 1, i + 1), R(k + 1, i)]]
            else:
                f += [[R(k, i), R(k, i + 1), R(k + 1, i)], [R(k, i + 1), R(k + 1, i + 1), R(k + 1, i)]]
    f += [[R(rings, i), R(rings, i + 1), len(v) - 1] for i in range(segs)]
    M = T(*c)
    if m_low:
        lo = [q for q in f if sum(v[i].z for i in q) / 3 < low * r * sz]
        put(m_low, v, lo, M)
        f = [q for q in f if q not in lo]
    put(m, v, f, M)


def dome(m, c, s, segs=5, rz=0.0, tip=(0, 0), wob=.12):
    """Low cushion: a ring on the ground and a middle ring, a point on top (3 x segs triangles)."""
    v = []
    for q, z in ((1, 0), (.72, .62)):
        for i in range(segs):
            a = rz + tau * i / segs
            w = q * (1 + j(wob))
            v.append((s[0] * w * math.cos(a), s[1] * w * math.sin(a), s[2] * z))
    v.append((tip[0], tip[1], s[2]))
    f = []
    for i in range(segs):
        q = (i + 1) % segs
        f += [[i, q, segs + q, segs + i], [segs + i, segs + q, 2 * segs]]
    put(m, v, f, T(*c))


def stain(m, x, z, w, h, half, side):
    """A dark run of water under a ledge: one triangle just off a vertical face at distance `half` on `side`."""
    put(m, [(x - w / 2, -half - .025, z), (x + j(.1), -half - .025, z - h), (x + w / 2, -half - .025, z)],
        [[0, 1, 2]], T(rz=side * pi / 2))


def sculpt(prims, voxel, tris, mats, smooth=2):
    """Union of primitives (voxel remesh) relaxed and cut down to `tris`: carved, faceted stone or bronze.
    prims: ('e', centre, radii, rot) ellipsoid | ('c', p0, p1, r0, r1) limb | ('b', centre, size, rot) block
    mats: (normal, centre) -> material"""
    bm = bmesh.new()
    for p in prims:
        if p[0] == 'e':
            r = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)['verts']
            M = T(*p[1], *(p[3] if len(p) > 3 else (0, 0, 0))) @ Matrix.Diagonal((*p[2], 1))
            bmesh.ops.transform(bm, matrix=M, verts=r)
        elif p[0] == 'c':
            a, b = Vector(p[1]), Vector(p[2])
            d = b - a
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=p[3], radius2=p[4], depth=d.length)
            bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix()
                                .to_4x4(), verts=r['verts'])
            for c, q in ((a, p[3]), (b, p[4])):
                s = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=q)['verts']
                bmesh.ops.translate(bm, vec=c, verts=s)
        else:
            r = bmesh.ops.create_cube(bm, size=1)['verts']
            bmesh.ops.transform(bm, matrix=T(*p[1], *(p[3] if len(p) > 3 else (0, 0, 0))) @
                                Matrix.Diagonal((*p[2], 1)), verts=r)
    me = bpy.data.meshes.new('sc')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('sc', me)
    bpy.context.scene.collection.objects.link(ob)
    a = ob.modifiers.new('r', 'REMESH')
    a.mode, a.voxel_size = 'VOXEL', voxel
    if smooth:
        a = ob.modifiers.new('s', 'SMOOTH')
        a.factor, a.iterations = .5, smooth
    a = ob.modifiers.new('d', 'DECIMATE')
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    a.ratio = 1.0
    dg.update()
    n = sum(len(q.vertices) - 2 for q in ob.evaluated_get(dg).to_mesh().polygons)
    a.ratio = tris / n
    dg.update()
    ev = ob.evaluated_get(dg).to_mesh()
    v = [q.co.copy() for q in ev.vertices]
    by = {}
    for q in ev.polygons:
        by.setdefault(mats(q.normal, q.center), []).append(list(q.vertices))
    bpy.data.objects.remove(ob)
    return v, by


def put_sculpt(res, M=None):
    for m, f in res[1].items():
        put(m, res[0], f, M)


# ------------------------------------------------------------------------------------------------ shrubs
def urn(soil):
    lathe('kamien', [(.82, -.3), (.8, .16), (.5, .3), (1.04, .98), (1.08, 1.24), (.89, 1.17)], 8, a0=pi / 8, wob=.015,
          top=False, m_of=lambda s: soil if s == 0 else 'kamien')      # foot: splashed earth / moss
    lathe(soil, [(.91, 1.17)], 8, a0=pi / 8)


def planter(soil, sides=(0, 1, 2, 3)):
    """Square stone planter: foot, tapered body, a lip; a rhombus boss on each side."""
    lathe('kamien', [(.98, -.3), (.96, .2), (.82, .26), (.98, 1.05), (1.1, 1.1), (1.08, 1.32), (.92, 1.25)], 4, wob=.012,
          top=False, m_of=lambda s: soil if s == 0 else 'kamien')
    lathe(soil, [(.94, 1.25)], 4)
    for k in sides:
        put('kamien', [(-.27, -.88, .66), (0, -.84, .4), (.27, -.88, .66), (0, -.95, .92), (0, -1.03, .66)],
            [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], T(rz=k * pi / 2))
    if VER == 3:            # rain runs under the lip, lying on the tapered sides
        half = lambda z: .82 + .16 * (z - .26) / .79 + .022
        for k, x, w, h in ((0, -.6, .2, .66), (0, .68, .13, .4), (1, .55, .2, .6), (3, -.5, .18, .68))[:4 if not sides else 3]:
            put(soil, [(x - w / 2, -half(1.04), 1.04), (x + .03, -half(1.04 - h), 1.04 - h), (x + w / 2, -half(1.04), 1.04)],
                [[0, 1, 2]], T(rz=k * pi / 2))


def krzew_a1():
    urn('kora')
    path_tube('kora', [(0, 0, 1.1), (.09, .03, 1.6), (.02, 0, 2.2)], [.2, .14, .16], 5, cap=False)
    leafball('lisc', (0, 0, 3.02), 1.08, 9, 5, .94, .045)


def krzew_b1():
    """A spiral: one ribbon wound round a dark core; light cut upper side, dark underside."""
    urn('lisc_ciemny')
    H0, H1, turns, per = .8, 4.55, 3.0, 8
    N = int(turns * per)
    v = []
    for i in range(N + 1):
        t = i / N
        a = tau * i / per
        z = H0 + (H1 - H0) * t
        R = (1.16 * (1 - t) ** .8 + .1) * min(1, .74 + i * .045)
        h = .72 * (1 - .55 * t)
        q = R * (1 + j(.04))
        c, s = math.cos(a), math.sin(a)
        v += [(c * R * .3, s * R * .3, z - .04), (c * q * .97, s * q * .97, z + h * .3),
              (c * R * .3, s * R * .3, z + h + .16)]
    lo, up = [], []
    for i in range(N):
        a, b = i * 3, i * 3 + 3
        lo.append([a, b, b + 1, a + 1][::-1])
        up.append([a + 1, b + 1, b + 2, a + 2][::-1])
    # the ribbon runs counter-clockwise: outside to the right of the way up
    put('lisc_ciemny', v, [f[::-1] for f in lo] + [[0, 1, 2], [3 * N + 2, 3 * N + 1, 3 * N]])
    put('lisc_jasny', v, [f[::-1] for f in up])
    path_tube('lisc_jasny', [(.0, 0, H1 - .5), (0, 0, H1 + .28)], [.24, 0], 5)
    path_tube('lisc_ciemny', [(0, 0, 1.0), (0, 0, H1)], [.54, .12], 4, cap=False)


def krzew_a2():
    planter('kora')
    path_tube('kora', [(0, 0, 1.15), (-.06, 0, 2.0)], [.2, .15], 4, cap=False)
    leafball('lisc', (0, 0, 2.62), .98, 8, 4, .84, .045)
    path_tube('kora', [(0, 0, 3.2), (.03, 0, 3.7)], [.13, .12], 4, cap=False)
    leafball('lisc', (.02, 0, 4.04), .58, 7, 3, .9, .05)


def krzew_b2():
    """Stepped cone: four clipped tiers, dark undercuts."""
    planter('lisc_ciemny', ())
    z = 1.38
    path_tube('lisc_ciemny', [(0, 0, 1.2), (0, 0, 3.7 if VER == 3 else 4.0)], [.8, .34], 4, cap=False)
    for k, (r, h) in enumerate(((1.12, .8), (.88, .7), (.64, .62))):
        a = pi / 8 * k
        lathe(None, [(r * .5, z), (r, z + .16), (r * .86, z + h * .78), (r * .42, z + h)], 6 if k == 2 else 7, a0=a, top=False,
              wob=.025, m_of=lambda s: ('lisc_ciemny', 'lisc_jasny', 'lisc_jasny')[s])
        z += h + .1
    if VER == 3:            # a blunt clipped cap
        z -= .1
    lathe(None, [(.3, z), (.48, z + .14), (0, z + .62)] if VER == 3 else [(.18, z), (.4, z + .14), (0, z + .98)], 5 if VER == 3 else 4, top=False, m_of=lambda s: ('lisc_ciemny', 'lisc_jasny')[s])


# ------------------------------------------------------------------------------------------------ sundial
def ledge_moss(spots):
    for x, y, z, a, b, h in spots:
        dome('mech', (x, y, z), (a, b, h), 5, j(1))


def zegar1():
    """Flat dial: a stout eight-sided baluster on a square step, a thick round slab, a brass dial with a triangular
    gnomon from the middle to the rim and hour studs on the north half only (a fan, never a cross)."""
    lathe('kamien_brud', [(1.3, -.3), (1.28, .28), (1.16, .36)], 4, wob=.012)
    lathe('kamien', [(.92, .36), (.92, .62), (.7, .78), (.5, 1.0), (.62, 1.5), (.72, 1.86), (.56, 2.1), (.62, 2.18),
                     (1.02, 2.42)], 8, a0=pi / 8, wob=.012, top=False)
    lathe('kamien', [(1.12, 2.42), (1.2, 2.5), (1.2, 2.68), (1.1, 2.76)], 12, a0=pi / 12, wob=.008, bottom=True)
    # leaves carved round the belly
    for k in range(8):
        put('kamien', [(-.2, -.44, 1.0), (.2, -.44, 1.0), (.25, -.6, 1.52), (0, -.83, 2.0), (-.25, -.6, 1.52),
                       (0, -.75, 1.46)], [[0, 1, 5], [1, 2, 5], [2, 3, 5], [3, 4, 5], [4, 0, 5], [0, 4, 1], [1, 4, 2], [2, 4, 3]], T(rz=tau * k / 8))
    lathe('mosiadz', [(.96, 2.74), (.96, 2.83), (.9, 2.86)], 16)
    # gnomon: a thick triangle, foot at the middle, high end towards the rim (+Y, north)
    prof = [(-.12, 2.86), (.72, 2.86), (.72, 3.42), (.6, 3.4)]
    put('mosiadz', [(s * .06, y, z) for s in (-1, 1) for y, z in prof],
        [[3, 2, 1, 0], [4, 5, 6, 7], [0, 4, 7, 3], [3, 7, 6, 2], [2, 6, 5, 1]])
    # hour marks: 7 wedges fanned over the north half, from the foot of the gnomon
    for k in range(9):
        if k == 4:
            continue        # the gnomon stands there
        a = pi / 2 + (k - 4) * math.radians(24)
        M = T(0, -.12, 2.865, rz=a)
        r1 = .74 if abs(k - 4) < 3 else .8
        put('mosiadz_ciemny', [(r1 - .34, -.03, .012), (r1 - .02, -.055, .012), (r1 - .02, .055, .012),
                               (r1 - .34, .03, .012)], [[0, 1, 2, 3]], M)
    ledge_moss([(-.98, -.95, .32, .3, .26, .1), (.9, 1.0, .32, .36, .22, .12), (1.0, -.5, .33, .18, .3, .08)])
    for k in range(4):
        stain('kamien_brud', j(.1), 2.67, .3, .16, 1.142, k + 1 / 3)     # on the flats of the slab


def zegar2():
    """Slanted dial: a thick stone disc leaning back in a stepped stone cradle, brass ring and gnomon on its face."""
    lathe('kamien_brud', [(1.4, -.3), (1.38, .24), (1.28, .32)], 4, wob=.012)
    lathe('kamien', [(1.12, .32), (1.12, .58), (1.0, .68)], 4, wob=.012)
    # cradle: a wedge behind, two scrolled cheeks holding the disc
    tilt = math.radians(42)           # the face leans back
    C = Vector((0, -.02, 1.86))
    D = T(*C) @ Matrix.Rotation(pi / 2 - tilt, 4, 'X')
    pr = [(-.62, .66), (-.62, .84), (.5, 2.12), (.84, 2.1), (.98, .66)]
    v = [(x * (.85 if z > 2 else 1), y, z) for x in (-.64, .64) for y, z in pr]
    put('kamien_brud', v, [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9][::-1]] +
        [[i, 5 + i, 6 + i, 1 + i] for i in range(4)])
    for s in (-1, 1):
        pr = [(-.85, .66), (.85, .66), (.62, 1.25), (.3, 1.62), (-.1, 1.3), (-.62, 1.12), (-.88, .92)]
        v = [(s * (.72 + d), y, z) for d in (0, .26) for y, z in pr]
        n = len(pr)
        f = [list(range(n)), list(range(n, 2 * n))[::-1]] + [[i, n + i, n + (i + 1) % n, (i + 1) % n]
                                                             for i in range(1, n)]
        if s > 0:
            f = [q[::-1] for q in f]
        put('kamien', v, f)
    lathe('kamien', [(1.12, -.2), (1.24, -.12), (1.24, .1), (1.14, .17)], 14, M=D, wob=.006, bottom=True)
    lathe('mosiadz', [(1.02, .16), (1.02, .22), (.96, .24)], 16, M=D, top=False)
    lathe('mosiadz', [(.96, .24), (.7, .24), (.66, .19)], 16, M=D, top=False)
    lathe('kamien', [(.67, .19)], 12, M=D)
    for k in range(9):                # hour marks round the lower arc only (light from above: shadow falls down)
        a = -pi / 2 + (k - 4) * math.radians(25)
        put('mosiadz_ciemny', [(.73, -.03, .262), (.92, -.055, .262), (.92, .055, .262), (.73, .03, .262)],
            [[0, 1, 2, 3]], D @ T(rz=a))
    # gnomon: a triangular fin from the top of the inner field to its middle
    prof = [(-.1, .18), (.6, .18), (.5, .74)]
    put('mosiadz', [(s * .055, y, z) for s in (-1, 1) for y, z in prof],
        [[2, 1, 0], [3, 4, 5], [0, 3, 5, 2], [2, 5, 4, 1]], D)
    ledge_moss([(-1.12, -1.0, .28, .28, .24, .1), (1.05, .95, .28, .34, .24, .12), (.85, -.98, .62, .22, .14, .08),
                (-.75, .95, .62, .3, .16, .1)])


# ------------------------------------------------------------------------------------------------ statue
def plinth(hx, hy, H, m_foot='kamien_brud'):
    """Moulded plinth 2hx x 2hy x H; returns the top's z."""
    def ring(r, z):
        return [(sx * (hx + r) + j(.02), sy * (hy + r) + j(.02), z + j(.01))
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    pr = [('f', .3, -.3), ('f', .28, .3), ('f', .16, .42), ('b', .1, .42), ('b', 0, .58), ('b', -.02, H - .42),
          ('b', .08, H - .3), ('b', .16, H - .24), ('b', .15, H - .05), ('b', .08, H)]
    v = [q for _, r, z in pr for q in ring(r, z)]
    for s in range(len(pr) - 1):
        put(m_foot if pr[s + 1][0] == 'f' else 'kamien', v,
            [[s * 4 + i, s * 4 + (i + 1) % 4, s * 4 + 4 + (i + 1) % 4, s * 4 + 4 + i] for i in range(4)])
    put('kamien', v, [[len(v) - 4 + i for i in range(4)]])
    # sunk look: a rhombus boss on each side
    zc, dz = (H + .16) / 2, (H - 1.1) / 2
    for k in range(4):
        half, w = (hy, hx * .5) if k % 2 == 0 else (hx, hy * .5)
        h = half - .02
        w = min(w, dz * 1.35)
        put('kamien_brud', [(-w, -h, zc), (0, -h, zc - dz), (w, -h, zc), (0, -h, zc + dz), (0, -h - .11, zc)],
            [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], T(rz=k * pi / 2))
        for x in rng.sample((-.8, -.55, .5, .74), rng.choice((1, 2))):
            stain('kamien_brud', (hx if k % 2 == 0 else hy) * x, H - .4, rng.uniform(.1, .2), rng.uniform(.4, .75), half, k)
    return H


def posag1():
    """Seated stone lion, a paw on a shield with a rhombus."""
    H = plinth(1.02, 1.22, 1.75)
    M = T(0, .12, H)
    L = [('c', (0, .55, .62), (0, -.18, 1.62), .56, .5),        # trunk
         ('e', (0, -.32, 1.42), (.5, .42, .62), (.25, 0, 0)),   # chest
         ('e', (0, .82, .4), (.5, .36, .42)),                   # rump
         ('b', (0, .0, .06), (1.5, 2.0, .14)),                  # slab
         ('e', (0, -.36, 2.0), (.6, .5, .7), (.3, 0, 0)),       # mane body
         ('c', (0, -.05, 2.45), (0, .25, 1.5), .42, .5)]        # mane down the neck
    F = [('e', (0, -.72, 2.42), (.44, .42, .45)),               # head
         ('c', (0, -.9, 2.27), (0, -1.24, 2.22), .27, .2),      # muzzle
         ('e', (-.11, -1.27, 2.2), (.15, .14, .13)), ('e', (.11, -1.27, 2.2), (.15, .14, .13)),   # lips
         ('b', (0, -1.16, 2.02), (.24, .26, .14), (.15, 0, 0)), # chin
         ('b', (0, -1.1, 2.47), (.2, .5, .16), (.5, 0, 0)),     # nose bridge
         ('b', (-.2, -1.04, 2.62), (.3, .22, .12), (.3, .25, .2)), ('b', (.2, -1.04, 2.62), (.3, .22, .12), (.3, -.25, -.2)),
         ('e', (-.27, -.98, 2.3), (.14, .16, .16)), ('e', (.27, -.98, 2.3), (.14, .16, .16))]     # cheeks
    for s in (-1, 1):
        L += [('e', (s * .5, .38, .5), (.3, .56, .48)),                           # haunch
              ('c', (s * .56, .1, .2), (s * .58, -.42, .16), .19, .17),           # hind foot
              ('e', (s * .58, -.55, .17), (.21, .25, .15)),
              ('e', (s * .4, -.42, 1.35), (.24, .28, .42))]                       # shoulder
    L += [('c', (-.4, -.52, 1.2), (-.38, -.72, .3), .21, .17), ('e', (-.38, -.86, .19), (.23, .29, .17)),
          # right paw forward and up on the shield's edge
          ('c', (.42, -.5, 1.25), (.46, -.98, .98), .2, .16), ('e', (.46, -1.1, .97), (.2, .2, .17)),
          ('c', (.55, .95, .22), (.82, .35, .2), .1, .1), ('c', (.82, .35, .2), (.84, -.1, .24), .1, .15)]   # tail
    dark = lambda n, c: 'kamien_brud' if n.z < -.45 else 'kamien_jasny'
    put_sculpt(sculpt(L, .055, 345, dark, 2), M)
    put_sculpt(sculpt(F, .032, 190, dark, 1), M)
    put('kamien_brud', [(-.13, -1.42, 2.35), (.13, -1.42, 2.35), (0, -1.44, 2.22), (0, -1.3, 2.43)],
        [[0, 2, 1], [0, 1, 3]], M)                              # nose
    for q in (-1, 1):                                           # eyes in the shade of the brow, round ears
        e = [(q * .13, -1.13, 2.48), (q * .3, -1.05, 2.5), (q * .21, -1.13, 2.41)]
        put('kamien_brud', e, [[0, 2, 1] if q > 0 else [0, 1, 2]], M)
        path_tube('kamien_jasny', [(q * .36, -.62, 2.72), (q * .5, -.66, 2.98), (q * .5, -.6, 3.04)], [.16, .13, 0], 4, M)
    # the mane: three rows of broad locks laid back and down round the face, over the nape and the chest
    for row, (n, r0, y0, zc, ln, w) in enumerate(((11, .4, -.78, 2.4, .46, .15), (10, .5, -.5, 2.34, .56, .19),
                                                  (9, .52, -.2, 2.2, .66, .22))):
        for k in range(n):
            a = pi / 2 + tau * (k + .5 * (row % 2)) / n
            c, s = math.cos(a), math.sin(a)
            base = Vector((c * r0, y0, zc + s * r0 * 1.1))
            out = Vector((c * .55, .62 - .35 * max(0, -s), s * .5 - .42)).normalized()
            side = Vector((-s, 0, c))
            n_ = Vector((c, -.25, s))
            tip = base + out * ln * (1 + j(.1)) + n_ * .06
            put('kamien_jasny', [base - side * w, base + side * w, tip, base + out * ln * .3 + n_ * .2],
                [[0, 3, 1], [1, 3, 2], [2, 3, 0], [0, 1, 2]], M)
    for k in range(7):                                          # and down the nape, left and right of the spine
        x, z = (-1) ** k * .2, 2.62 - k * .15
        y = -.02 + k * .075
        put('kamien_jasny', [(x - .17, y + .3, z), (x + .17, y + .3, z), (x * 1.6, y + .72, z - .5), (x, y + .56, z - .08)],
            [[1, 3, 0], [1, 2, 3], [2, 0, 3], [0, 2, 1]], M)
    # shield standing at the lion's right paw
    S = M @ T(.46, -1.14, .5, rx=math.radians(-9))
    o = [(-.42, .42), (0, .47), (.42, .42), (.4, -.02), (.24, -.3), (0, -.46), (-.24, -.3), (-.4, -.02)]
    n = len(o)
    v = [(x, .07, z) for x, z in o] + [(x, -.06, z) for x, z in o] + [(x * .8, -.1, z * .8) for x, z in o]
    f = [[(i + 1) % n + a * n, i + a * n, i + (a + 1) * n, (i + 1) % n + (a + 1) * n] for a in (0, 1) for i in range(n)]
    put('kamien', v, f + [[2 * n + i for i in range(n)][::-1], list(range(n))], S)
    put('kamien_brud', [(-.17, -.1, .02), (0, -.1, -.22), (.17, -.1, .02), (0, -.1, .26), (0, -.17, .02)],
        [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], S)
    ledge_moss([(-1.0, .9, .36, .26, .4, .1), (.95, -1.2, .36, .4, .2, .1), (-.75, 1.05, H, .3, .2, .1)])


def posag2():
    """Bronze stag, broadside to the front, its head turned to the viewer; weathered green on top."""
    H = plinth(1.42, .74, 1.42)
    M = T(-.12, 0, H)
    L = [('b', (.08, 0, .05), (2.62, 1.16, .16)), ('e', (.6, 0, .1), (.8, .46, .2)), ('e', (-.7, .1, .1), (.6, .4, .16)),
         ('e', (-.52, 0, 1.42), (.46, .33, .42)), ('c', (-.45, 0, 1.44), (.5, 0, 1.46), .36, .39),
         ('e', (.58, 0, 1.5), (.42, .36, .5)),                                                    # chest
         ('c', (.68, 0, 1.62), (1.0, -.06, 2.3), .33, .2), ('c', (1.0, -.06, 2.3), (1.03, -.12, 2.52), .2, .19),
         ('e', (1.04, -.2, 2.62), (.19, .27, .2)),                                                # head
         ('c', (1.05, -.32, 2.58), (1.09, -.66, 2.4), .155, .095),                                # muzzle
         ('c', (.92, -.03, 1.95), (.86, -.02, 1.6), .2, .14),                                     # throat ruff
         ('c', (-.95, 0, 1.6), (-1.08, 0, 1.42), .1, .05)]                                        # tail
    # legs: hip / shoulder, knee, hoof
    q = 1.28 if VER == 3 else 1
    for (x, y, zt, kx, kz, hx, r) in ((.62, -.2, 1.25, .66, .72, .6, .16), (.66, .2, 1.25, .98, .84, .92, .16),
                                      (-.62, -.2, 1.35, -.82, .74, -.7, .22), (-.52, .2, 1.35, -.5, .72, -.36, .22)):
        L += [('c', (x, y, zt), (kx, y, kz), r, .095 * q), ('c', (kx, y, kz), (hx, y * 1.05, .14), .085 * q, .075 * q),
              ('c', (hx + .03, y * 1.05, .22), (hx + .06, y * 1.05, .1), .09 * q, .11 * q)]
    for s in (-1, 1):                                                                             # ears
        L.append(('c', (1.04 + s * .16, -.12, 2.72), (1.04 + s * .42, -.08, 2.8), .085, .03))
    edge = .35
    if VER == 3:        # verdigris nearly everywhere; bare bronze where rain does not reach: belly, throat, inner legs
        edge = -.1
        top = lambda n, c: 'patyna' if n.z + .55 * noise.noise(c * 1.7) > edge else 'braz'
    else:
        top = lambda n, c: 'patyna' if n.z > edge or (n.z < -.6 and c.z > .5) else 'braz'
    put_sculpt(sculpt(L, .042, 590, top, 1), M)
    # antlers: a beam sweeping out, back and up, tines on its front
    w = 1.3 if VER == 3 else 1
    for s in (-1, 1):
        P = [Vector((1.04 + s * .09, -.13, 2.76)), Vector((1.04 + s * .34, .02, 3.04)),
             Vector((1.04 + s * .56, .04, 3.36)), Vector((1.04 + s * .52, -.04, 3.78))]
        path_tube('patyna' if VER == 3 else 'braz', P, [r * w for r in (.075, .062, .055, 0)], 4, M)
        for i, t, d in ((0, .55, (s * .1, -.34, .2)), (1, .1, (s * -.02, -.36, .26)), (1, .95, (s * .34, -.1, .26)),
                        (2, .35, (s * -.26, .06, .34))):
            q = P[i].lerp(P[i + 1], t)
            path_tube('patyna' if (i == 2) != (VER == 3) else 'braz', [q, q + Vector(d)], [.05 * w, 0], 3, M)
    ledge_moss([(-1.45, -.65, .36, .36, .2, .1), (1.4, .8, .36, .4, .2, .1), (-1.1, .45, H, .3, .2, .08)])


# ------------------------------------------------------------------------------------------------ vine row
def winorosl():
    """Vine row, module 6 along x: three single stakes (1 at the middle, 2 at +-2), a trunk by each, one leafy garland
    that is thick at the stakes and sags between them (the same section at x = +-3, so modules join), grapes under it.
    No wires and no bars: nothing horizontal but the leaves."""
    for x in (-2, 0, 2):
        lx, ly = j(.1), j(.08)
        path_tube('tyczki', [(x, .05, -.3), (x + lx, .05 + ly, 3.75 + j(.15))], [.11, .08], 4)
        path_tube('tyczki', [(x + .34, -.12, -.1), (x + .12, -.2, .62), (x + .2 + j(.1), -.02, 1.5)], [.13, .1, .08], 4,
                  cap=False)
    # full at the stakes, a clear waist half way (v3)
    # (no two waists alike, the ends of the module always the same)
    def waist(x):
        u = math.cos(pi * x)
        d = 1 if u > 0 or abs(x) > 2 else (.75 if x < 0 else 1.15)
        return 2.02 + .05 * u, .98 + .18 * u * d, .56 + .1 * u * d

    girth = waist if VER == 3 else (lambda x: (2.02 + .03 * math.cos(pi * x), 1.02 + .05 * math.cos(pi * x), .56 + .05 * math.cos(pi * x)))
    N, S = 12, 5
    v = []
    for i in range(N + 1):
        x = -3 + 6 * i / N
        end = i in (0, N)
        cz, h, w = girth(x)
        for k in range(S):
            a = tau * k / S - pi / 2 + pi / 5
            q = 1 if end else 1 + j(.17)
            zz = cz + h * q * math.sin(a)
            if VER == 3 and not end:            # shoots standing up and hanging down, in no rhythm
                zz += (0, .14, 0, .17, -.05, -.1, .07, .02, -.06, .2, -.05, .1)[i if k == 2 else (i * 5 + 3) % 12] * \
                    (1 if k == 2 else .8 if k in (0, 4) else .4) + j(.05)
            elif not end:                       # ragged shoots: the crest and the hem run up and down
                zz += (.17 if (i + (k in (0, 4))) % 2 else -.15) * (1 if k in (0, 2, 4) else .3) + j(.05)
            v.append((x + (0 if end else j(.1)), w * q * math.cos(a), zz))
    lo, up = [], []
    for i in range(N):
        for k in range(S):
            a, b, c, d = i * S + k, (i + 1) * S + k, (i + 1) * S + (k + 1) % S, i * S + (k + 1) % S
            tri = [[a, b, c], [a, c, d]] if (i + k) % 2 else [[a, b, d], [b, c, d]]
            for f in tri:
                (up if (k in (1, 2) and rng.random() < .85) or (k in (0, 3) and rng.random() < .4) else lo).append(f)
    lo += [list(range(S)), [N * S + k for k in range(S)][::-1]]
    up += [lo.pop(), lo.pop()]
    put('lisc_ciemny', v, [f[::-1] for f in lo])
    put('lisc', v, [f[::-1] for f in up])
    # big vine leaves standing off the garland, shoots over it
    for k in range(15):
        x = rng.uniform(-2.75, 2.75)
        sd = -1 if k % 5 < 3 else 1
        z = rng.uniform(1.45, 2.85)
        u = math.cos(pi * x)
        w = (.5 + .12 * u) * math.sqrt(max(.25, 1 - ((z - 2.2) / 1.05) ** 2)) + .06
        if VER == 3:
            cz, h, w = girth(x)
            z = cz + (z - 2.15) / .7 * h * .62
            t = (z - cz) / h                    # on the five-sided section, just off its face
            w = w * (.95 * (1 - t) / .69 if t > .31 else .95 - .32 * (.31 - t)) + .07
        leaf(x, sd * w, z, sd, rng.uniform(.24, .34), 'lisc')
    for x, sd in ((-2.45, -1), (-1.5, -1), (-.42, -1), (.6, -1), (1.75, -1), (-1.15, 1), (1.1, 1)):
        x += j(.12)
        z = 1.32 + j(.16)
        if VER == 3:                            # from the hem, which climbs between the stakes
            cz, h, w = girth(x)
            M = T(x, sd * (w - .09 + j(.04)), z + cz - .8 * h - 1.19)
        else:
            M = T(x, sd * (.47 + j(.04)), z)
        blunt = VER == 3
        # a bunch: shoulders, a tapering tail
        v = []
        for r, zz in ((.13, .2), (.27, .02), (.23, -.26) if blunt else (.18, -.32)):
            for i in range(4):
                a = tau * i / 4 + .4 + zz
                v.append((r * math.cos(a) * (1 + j(.12)), r * math.sin(a) * (1 + j(.12)), zz))
        v.append((0, 0, -.42 if blunt else -.6))
        f = [[8 + (i + 1) % 4, 8 + i, 12] for i in range(4)]
        for q in (1,):
            f += [[(q + 1) * 4 + i, (q + 1) * 4 + (i + 1) % 4, q * 4 + (i + 1) % 4, q * 4 + i] for i in range(4)]
        f += [[4 + i, 4 + (i + 1) % 4, (i + 1) % 4, i] for i in range(4) if (i in (0, 1)) or True][:0]
        f += [[4, 5, 6, 7]]
        put('grona', v, f, M)


def leaf(x, y, z, sd, s, m):
    """A vine leaf: a shallow three-sided pyramid, tip down, seen from outside (3 triangles)."""
    a = j(.6)
    pts = []
    for q, r in ((pi * .5 + .95, 1), (pi * .5 - .95, 1), (-pi * .5, 1.15)):
        pts.append(Vector((r * s * math.cos(q + a), 0, r * s * math.sin(q + a))))
    pts = [Vector((x + p.x, y - sd * (.05 + p.z * .12), z + p.z)) for p in pts] + [Vector((x, y + sd * .14, z + .04))]
    f = [[0, 2, 3], [2, 1, 3], [1, 0, 3]]
    put(m, pts, f if sd < 0 else [q[::-1] for q in f])


# ------------------------------------------------------------------------------------------------ herb bed
def rabata():
    """Herb bed 5 x 3 in a curb of uneven stones: lavender, sage, rosemary, creeping thyme over the soil."""
    kam, sza = ('kamien_ciemny', 'szalwia_ciemna') if VER == 3 else ('kamien', 'szalwia')
    # the soil under its carpet of thyme runs under the curb: no gap between the stones
    lathe_rect('ziola_ciemne', 2.3, 1.3, -.1, .36)
    X, Y = 2.28, 1.28
    for ax, n, L in (('x', 5, 5.0), ('y', 2, 3.0)):
        for s in (-1, 1):
            ln = L if ax == 'x' else L - .88
            cut = sorted(ln * ((i + (j(.16) if 0 < i < n else 0)) / n) - ln / 2 for i in range(n + 1))
            for a, b in zip(cut, cut[1:]):
                h = rng.uniform(.42, .55)
                c, w = (a + b) / 2, b - a - .035
                if ax == 'x':
                    box(kam, (c, s * Y, h / 2 - .12), (w, .44 + j(.05), h + .24), (0, 0, j(.03)), taper=.9, wob=.025)
                else:
                    box(kam, (s * X, c, h / 2 - .12), (.44 + j(.05), w, h + .24), (0, 0, j(.03)), taper=.9, wob=.025)
    # lavender along the left: silver cushions under violet spikes
    for x, y in ((-1.62, -.62), (-1.55, .5)):
        dome(sza, (x, y, .32), (.58, .54, .5), 5, j(1))
        for k in range(5):
            a = tau * k / 5 + j(.2)
            q = .14 if k % 3 == 0 else .36
            spike('lawenda', (x + q * math.cos(a), y + q * math.sin(a), .66 - q * .3), (.42 * q * math.cos(a) * 1.2,
                  .42 * q * math.sin(a) * 1.2, .78 + j(.1)), .11)
    # rosemary: dark upright sprigs at the back middle
    for k in range(5):
        a = tau * k / 4 + .5
        q = .0 if k == 0 else .27
        spike('ziola_ciemne', (-.3 + q * 1.5 * math.cos(a), .55 + q * math.sin(a), .38),
              (.7 * q * math.cos(a) * 1.4, .7 * q * math.sin(a), (.95 if k else 1.2) + j(.14)), .19, bulge=True)
    # sage: broad silver leaves in rosettes on the right
    for x, y, r in ((1.35, .5, .56), (1.62, -.55, .46), (.75, -.1, .4)):
        spike(sza, (x, y, .32), (0, 0, r * .95), r * .75, 4)
        for k in range(5):
            a = tau * k / 5 + j(.3)
            u, w = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            b = Vector((x, y, .33))
            put(sza, [b + u * r * .7 - w * r * .34, b + u * r * 1.2, b + u * r * .7 + w * r * .34,
                            b + u * r * .32 + Vector((0, 0, r * .62))], [[0, 1, 3], [1, 2, 3]])
    # thyme in front of the middle: low dark cushions with small violet heads
    for x, y, r in ((-.6, -.62, .46), (.35, -.72, .5)):
        dome('ziola_ciemne', (x, y, .35), (r, r * .8, .27), 4, j(1))
        for k in range(2):
            a = pi * k + j(.4)
            spike('lawenda', (x + r * .45 * math.cos(a), y + r * .36 * math.sin(a), .52), (0, 0, .16), .09)


def lathe_rect(m, hx, hy, z0, z1):
    put(m, [(x, y, z) for z in (z0, z1) for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))],
        [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)])


def spike(m, p, d, r, segs=3, bulge=False):
    p, d = Vector(p), Vector(d)
    a0 = j(1)
    v = [p + d * .42 + Vector((r * math.cos(a0 + tau * i / segs), r * math.sin(a0 + tau * i / segs), 0))
         for i in range(segs)] + [p + d] + ([p] if bulge or (m == 'lawenda' and d.z > .3) else [])
    f = [[i, (i + 1) % segs, segs] for i in range(segs)]
    if len(v) > segs + 1:
        f += [[(i + 1) % segs, i, segs + 1] for i in range(segs)]
    else:
        for i in range(segs):
            v[i] -= d * .42
    put(m, v, f)


MODELS = {1: dict(krzew_a=krzew_a1, krzew_b=krzew_b1, zegar=zegar1, posag=posag1, winorosl=winorosl, rabata=rabata),
          2: dict(krzew_a=krzew_a2, krzew_b=krzew_b2, zegar=zegar2, posag=posag2, winorosl=winorosl, rabata=rabata)}
MODELS[3] = MODELS[2]


# ------------------------------------------------------------------------------------------------ objects
MATS = {}


def material(p):
    if p not in MATS:
        rbx, hx, ro, me = PAL[p]
        m = bpy.data.materials.new('ozk_' + p)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*srgb(hx), 1)
        b.inputs['Roughness'].default_value = ro
        b.inputs['Metallic'].default_value = me
        m.diffuse_color = (*srgb(hx), 1)
        MATS[p] = m
    return MATS[p]


def build(ver):
    """{model: (parent, [meshes], stats)}"""
    global VER
    VER = ver
    out = {}
    for name, fn in MODELS[ver].items():
        GEO.clear()
        rng.seed(name + ('' if name in ('winorosl', 'rabata') else str(min(ver, 2))))     # v3: the same dice as v2
        fn()
        par = bpy.data.objects.new('ozk_' + name, None)
        bpy.context.scene.collection.objects.link(par)
        obs, tris, lo, hi = [], 0, Vector((9e9,) * 3), Vector((-9e9,) * 3)
        for p, (v, f) in GEO.items():
            me = bpy.data.meshes.new(f'ozk_{name}_{p}__{PAL[p][0]}')
            bm = bmesh.new()
            bv = [bm.verts.new(q) for q in v]
            for q in f:
                bm.faces.new([bv[i] for i in q])
            bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context='VERTS')
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
            tris += len(bm.faces)
            for q in bm.verts:
                lo = Vector(map(min, lo, q.co))
                hi = Vector(map(max, hi, q.co))
            bm.to_mesh(me)
            bm.free()
            me.materials.append(material(p))
            ob = bpy.data.objects.new(me.name, me)
            ob.parent = par
            bpy.context.scene.collection.objects.link(ob)
            obs.append(ob)
        lt, lm = LIMIT[name]
        print('v%d %-9s tris %3d/%d meshes %d/%d  x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f %s' % (
            ver, name, tris, lt, len(obs), lm, lo.x, hi.x, lo.y, hi.y, lo.z, hi.z,
            'OVER' if tris > lt or len(obs) > lm else 'ok'))
        out[name] = (par, obs, (tris, lo, hi))
    return out


ROW = dict(krzew_a=(-9.6, 0), krzew_b=(-6.6, 0), zegar=(-3.2, 0), posag=(1.0, 0), winorosl=(6.6, 0), rabata=(13.2, 0))


def export(ver, res):
    def save(fn, objs):
        for o in bpy.data.objects:
            o.select_set(o in objs)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, fn), export_format='GLB', use_selection=True,
                                  export_yup=True, export_apply=True)
    for n, (par, obs, _) in res.items():
        save(f'v{ver}_{n}.glb', [par] + obs)
    for n, (par, obs, _) in res.items():
        par.location = (*ROW[n], 0)
    save(f'v{ver}.glb', [o for p, obs, _ in res.values() for o in [p] + obs])
    for par, _, _ in res.values():
        par.location = (0, 0, 0)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ver = int(sys.argv[1])
    res = build(ver)
    if '--no-glb' not in sys.argv:
        export(ver, res)
