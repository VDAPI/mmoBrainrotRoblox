"""Martwa Oaza v02 (swiat.martwa-oaza): the dead oasis of Spalone Pustkowia, the hyena pack's home.

The story, read from the way in: a colossus of a hooded Water Mother pours from a tilted jar into the oasis's basin, and
nothing comes out any more. Lime dripstones hang from the jar's lip, the stump of the petrified fall stands under it, dry
lime dishes step down the bank to the last puddle on the cracked bed. Empty jars still wait in a row along the rim.
The hyenas moved in: the great den is dug under the plinth's broken corner, a lesser one at the west rim; behind the
basin lie the head and the hand of the fallen twin, the hollow hood is the leader's den, the hand its seat (the Elite's
place). The caravan stop with its well (v01) stays in the south-east.

Same frame as v01 (origin: the middle of the ground, the basin's middle (0, 6), the way in from -Y, 1 unit = 1 stud of the
art, x 1.42 in the world). The primitives, the basin's bed, the well and the carts are v01's own code (build.py), run
first; this file replaces the rest. SOLIDS lists what is solid (tools/kit/world_models.py art_solids), DUNES are terrain
(Data/WorldModels `pads`), the model has no dune meshes.

    /tmp/bpyenv/bin/python build_v02.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'build.py')).read().rstrip()
exec(compile(_src[:-len('main()')], os.path.join(HERE, 'build.py'), 'exec'), globals())
VER = 'v02'

PAL.update({
    # the ground's own tones (terrain Ground #7A7064): no pale lumps on it any more
    'popiol': '#7F7263', 'popiol2': '#6C6054', 'popiol3': '#877969', 'kopiec': '#6E6051', 'kopiec2': '#5B4E41',
    'bloto': '#7C6A54', 'bloto2': '#8C7860', 'bloto3': '#9C8A70', 'woda': '#2C4A48',
    # the colossus: warm sandstone in courses, its worn edges, shade, cracks
    'pias': '#A3865F', 'pias2': '#937752', 'pias_j': '#BDA078', 'pias_c': '#74593D', 'rysa': '#3E2F23',
    'piaskowiec': '#A3865F', 'piaskowiec2': '#8B704D', 'kafel': '#3E8F89', 'kafel2': '#28615F',
    # what the water left: lime
    'wapien': '#BCA988', 'wapien2': '#9A8767', 'wapien_c': '#6A5943',
    'cegla': '#877058', 'cegla2': '#725C47', 'dzban': '#8C573C', 'dzban2': '#A87450', 'p_krem': '#C2AE88',
    'kosc': '#CDBE9D', 'kosc2': '#A4946F', 'lisc_s': '#8A7654', 'lisc_s2': '#6A5B41', 'lisc_s3': '#A08A60',
    'pien': '#62503E', 'pien2': '#4C3E31', 'futro': '#6B543A', 'mrok': '#0E0B09', 'oko': '#FFB02E',
})
ALLPAL.update(PAL)
EMIT['oko'] = 3.0
SOLIDS = []

# terrain dunes: pads (x, y, rIn, rOut, height), art studs, each only where it is higher (`over`)
DUNES = [
    (-60, 34, 2, 15, 4.6), (-52, 46, 2, 14, 5.4), (-40, 55, 2, 13, 4.4), (-26, 58, 1.5, 11, 3.0),   # behind the colossus
    (50, 50, 2, 15, 4.4), (58, 38, 2, 14, 4.8), (62, 24, 1.5, 11, 3.0),                             # north-east
    (-62, -20, 2, 13, 3.4), (-60, -33, 2, 13, 3.8), (-50, -50, 2, 13, 3.4), (-37, -56, 1.5, 10, 2.2),  # south-west
    (39, 58, 2, 12, 3.4), (-37, 41, 2, 10, 3.0),                                                    # against the plinth's back
]


def dune(x, y):
    z = 0.0
    for px, py, a, b, h in DUNES:
        t = min(1.0, max(0.0, (math.hypot(x - px, y - py) - a) / (b - a)))
        z = max(z, h * (1 - t * t * (3 - 2 * t)))
    return z


# ---------------------------------------------------------------- what is solid (the current frame's yaw, no tilt)
def _frame():
    return math.degrees(math.atan2(XF[1][0], XF[0][0])), XF


def sbox(x0, x1, y0, y1, z0, z1, rz=0.0):
    yaw, M = _frame()
    c = M @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    hx, hy = (x1 - x0) / 2, (y1 - y0) / 2
    SOLIDS.append(('box', (c.x - hx, c.x + hx), (c.y - hy, c.y + hy), (c.z - (z1 - z0) / 2, c.z + (z1 - z0) / 2),
                   yaw + math.degrees(rz)))


def scyl(x, y, r, z0, z1):
    c = XF @ Vector((x, y, 0))
    SOLIDS.append(('cyl', (round(c.x, 2), round(c.y, 2)), round(r, 2), (round(z0 + c.z, 2), round(z1 + c.z, 2))))


# ---------------------------------------------------------------- lofts
def shell(rings, mat, cap0=True, cap1=True, skip=None, bent=False, inside=False):
    """A skin through point loops of equal length, its faces outwards. `mat`: a key or f(i ring, j column) -> key; `skip`
    f(i, j): faces left out; `bent`: a bar turned nearly right round (its
    first step tells its way); `inside`: a hollow's wall, seen from within. The caps take the first and the last ring's key."""
    b = bmesh.new()
    n = len(rings[0])
    vs = [[b.verts.new(Vector(p)) for p in r] for r in rings]
    key = mat if callable(mat) else (lambda i, j: mat)
    tag = {}
    for i in range(len(rings) - 1):
        for j in range(n):
            f = b.faces.new((vs[i][j], vs[i][(j + 1) % n], vs[i + 1][(j + 1) % n], vs[i + 1][j]))
            tag[f] = None if skip and skip(i, j) else key(i, j)
    if cap0:
        tag[b.faces.new(list(reversed(vs[0])))] = key(0, 0)
    if cap1:
        tag[b.faces.new(vs[-1])] = key(len(rings) - 2, 0)
    # the loops' turn decides the outside: the ends' middles and the first ring's area
    axis = sum((v.co for v in vs[1 if bent else -1]), Vector()) / n - sum((v.co for v in vs[0]), Vector()) / n
    mid = sum((v.co for v in vs[0]), Vector()) / n
    area = Vector()
    for j in range(n):
        area += (vs[0][j].co - mid).cross(vs[0][(j + 1) % n].co - mid)
    if area.length < 1e-6 or axis.length < 1e-6:
        turn = False
    else:
        turn = area.dot(axis) < 0
    turn = turn != inside
    for f, m in tag.items():
        if m is None:
            continue
        out = BM.setdefault(G, {}).setdefault(m, bmesh.new())
        pts = [XF @ v.co for v in f.verts]
        if turn:
            pts.reverse()
        clean = [p for k, p in enumerate(pts) if (p - pts[k - 1]).length > 1e-4]
        if len(clean) >= 3:
            out.faces.new([out.verts.new(p) for p in clean])
    b.free()


def oval(z, cx, cy, rx, ry, n, amp=0.0, jit=None, power=2.0, turn=0.0):
    out = []
    for j in range(n):
        a = 2 * math.pi * (j + 0.5) / n + turn
        c, s = math.cos(a), math.sin(a)
        k = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
        w = amp * (1 if j % 2 else -1) * (jit[j % len(jit)] if jit else 1)
        out.append(Vector((cx + (rx + w) * k * c, cy + (ry + w) * k * s, z)))
    return out


def tube(m, path, radii, n=6, flat=1.0, end=True, cap_m=None):
    """A bent round bar through `path`; `flat`: its height by its width."""
    P = [Vector(p) for p in path]
    rings = []
    u = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if u is None:
            u = d.cross(Vector((0, 0, 1)))
            u = u.normalized() if u.length > 0.05 else Vector((1, 0, 0))
        else:
            u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        rings.append([p + u * radii[i] * math.cos(t) + v * radii[i] * flat * math.sin(t)
                      for t in (2 * math.pi * (k + 0.5) / n for k in range(n))])
    shell(rings, m, end, end)


def crack(m, pts, w=0.18, deep=0.3):
    """A dark zigzag on a face: thin prisms, sunk."""
    for a, b_ in zip(pts, pts[1:]):
        beam(m, a, b_, deep, w)


def skin_tree(group, mats):
    """The faces built so far in a group's materials, for things laid on them."""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for m in mats:
        for f in BM[group][m].faces if m in BM.get(group, {}) else []:
            F.append(tuple(range(len(V), len(V) + len(f.verts))))
            V += [v.co.copy() for v in f.verts]
    return BVHTree.FromPolygons(V, F)


def scar(tree, pts, inward, w=0.3, m='rysa', off=0.05, step=0.8):
    """A crack drawn on a skin: a ribbon through `pts` (this frame), widest in the middle, its edges cast onto the skin along
    `inward` (a point -> this frame's direction)."""
    P = [Vector(p) for p in pts]
    fine = []
    for a, b_ in zip(P, P[1:]):
        k = max(1, round((b_ - a).length / step))
        fine += [a.lerp(b_, i / k) for i in range(k)]
    fine.append(P[-1])
    R3 = XF.to_3x3()
    rows = []
    for i, p in enumerate(fine):
        d = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized()
        n = inward(p).normalized()
        s = d.cross(n).normalized()
        h = w * (0.25 + 0.75 * math.sin(math.pi * min(1.0, (i + 0.35) / len(fine) + 0.1))) * (1.15 if i % 2 else 0.85) / 2
        row = []
        for e in (-1, 1):
            q = XF @ (p + s * h * e - n * 2.0)
            hit, nr, _, _ = tree.ray_cast(q, (R3 @ n).normalized(), 5.0)
            row.append((hit + nr * off, nr) if hit else None)
        rows.append(row)
    out = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    for r0, r1 in zip(rows, rows[1:]):
        if None in r0 or None in r1:
            continue
        q = [r0[0][0], r0[1][0], r1[1][0], r1[0][0]]
        if (q[1] - q[0]).cross(q[3] - q[0]).dot(r0[0][1]) < 0:
            q.reverse()
        for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
            if (tri[1] - tri[0]).cross(tri[2] - tri[0]).length > 1e-4:
                out.faces.new([out.verts.new(v) for v in tri])


# ---------------------------------------------------------------- lighter takes on v01's small things
def jar(c, s=1.0, rot=(0, 0, 0), m='dzban', broken=False, seed=0):
    """A clay water jar turned on a wheel of seven: belly, neck in the other clay, dark mouth; `broken`: its lower half."""
    M = mtx(c, rot)
    rr = random.Random(seed)
    n = 7
    prof = ((0.0, 0.5), (0.95, 1.0), (1.55, 0.86), (2.05, 0.4), (2.55, 0.5))
    other = {'dzban': 'dzban2', 'dzban2': 'dzban'}.get(m, m)
    ring = [[M @ Vector((r * s * math.cos(a), r * s * math.sin(a), z * s)) for a in (2 * math.pi * (i + 0.5) / n for i in range(n))] for z, r in prof]
    if broken:
        up = M.to_3x3() @ Vector((0, 0, s))
        edge = [p + up * rr.uniform(-0.25, 0.5) for p in ring[1]]
        shell([ring[0], ring[1], edge], m, True, False)
        shell([edge, [p + (M @ Vector((0, 0, s * 0.5)) - p) * 0.12 for p in edge], [p + (M @ Vector((0, 0, s * 0.3)) - p) * 0.35 for p in ring[1]]],
              'dzban_c' if other != m else 'pias_c', False, True, inside=True)
        return
    shell(ring, lambda i, j: other if i == 3 else m, True, False)
    hull('dzban_c' if other != m else 'pias_c', [M @ Vector((p[0], p[1], 2.5 * s)) for p in [(0.47 * s * math.cos(a), 0.47 * s * math.sin(a)) for a in (2 * math.pi * (i + 0.5) / n for i in range(n))]] +
         [M @ Vector((0, 0, 2.38 * s))])


def wheel(c, r, rot, m='drewno', spokes=6, broken=0):
    """A cart's wheel, its rim in one piece (an arc where `broken` parts are gone), hub, spokes."""
    M = mtx(c, rot)
    n = 10
    k = n - broken
    loop = [[M @ Vector((q * math.cos(a), q * math.sin(a), z)) for q, z in ((r, -0.2), (r, 0.2), (r - 0.34, 0.2), (r - 0.34, -0.2))] for a in (2 * math.pi * i / n for i in range(k + 1))]
    shell(loop, m, broken > 0, broken > 0, bent=True)
    hull('belki', [(0.42 * math.cos(2 * math.pi * i / 6), 0.42 * math.sin(2 * math.pi * i / 6), dz) for i in range(6) for dz in (-0.35, 0.35)], M)
    for i in range(5):
        a = 2 * math.pi * (i + 0.3) / 5
        if a < 2 * math.pi * k / n:
            beam('belki', M @ Vector((0.35 * math.cos(a), 0.35 * math.sin(a), 0)), M @ Vector(((r - 0.2) * math.cos(a), (r - 0.2) * math.sin(a), 0)), 0.2, 0.17)


def crate(c, s=2.4, rz=0.0, rot=None, m='deski'):
    M = mtx(c, rot or (0, 0, rz))
    h = s / 2
    hull(m, [(sx * h, sy * h, sz * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], M)
    for sz in (-1, 1):                                       # its two frames
        hull('belki', [(sx * (h + 0.07), sy * (h + 0.07), sz * (h + 0.05) + dz) for sx in (-1, 1) for sy in (-1, 1) for dz in (0, -sz * 0.36)], M)
    for sx in (-1, 1):                                       # a brace across two faces
        beam('belki', M @ Vector((sx * (h + 0.02), -h * 0.8, -h * 0.7)), M @ Vector((sx * (h + 0.02), h * 0.8, h * 0.7)), 0.14, 0.3, 0.0)


def thorn_bush(c, s, seed):
    rr = random.Random(seed)
    p0 = Vector(c) - Vector((0, 0, 0.2))
    for k in range(6):
        a, el, L = 1.05 * k + rr.uniform(-0.4, 0.4), rr.uniform(0.5, 1.15), rr.uniform(1.8, 3.0) * s
        p1 = p0 + Vector((math.cos(a) * math.cos(el) * L, math.sin(a) * math.cos(el) * L, math.sin(el) * L))
        limb('wegiel2' if k % 2 else 'kora', p0, p1, 0.13 * s, 0.0, 3)
        limb('kora', p0.lerp(p1, 0.55), p0.lerp(p1, 0.55) + Vector((math.cos(a + 0.9) * 0.9 * s, math.sin(a + 0.9) * 0.9 * s, 0.7 * s)), 0.07 * s, 0.0, 3)


# ---------------------------------------------------------------- the colossus
SX, SY, SA = -25.0, 35.0, 0.7437         # its middle; its front (-Y of its frame) turned to the basin's middle
LEAN = 0.045                             # it has begun to sink on the den's side
TOP = 5.0                                # the plinth's top


def hood(face, seed=1):
    """(`face` False: the twin's: brow and closed eyes left, the rest fallen in: the den)"""
    """The hooded head from the collar (z 0: the chin's level): the veil's skin with its opening, the opening's rim, inside
    the face, or nothing but the dark (the twin's, the leader's den)."""
    n = 16
    prof = ((-4.0, 0.2, 6.4, 5.4), (-1.0, 0.0, 5.0, 4.9), (2.6, -0.2, 4.7, 5.1), (6.2, -0.1, 4.6, 5.0), (8.6, 0.3, 4.0, 4.4),
            (10.6, 0.9, 2.7, 3.2), (11.9, 1.5, 1.1, 1.4))
    rings = [oval(z, 0, cy, rx, ry, n, 0.14, turn=0.0) for z, cy, rx, ry in prof]
    front = [j for j in range(n) if abs((rings[2][j] + rings[2][(j + 1) % n]).x) / 2 < 2.4 and rings[2][j].y < 0]
    j0, j1 = min(front), (max(front) + 1) % n

    def key(i, j):
        return 'pias' if (i + j // 3) % 2 else 'pias2'
    shell(rings, key, True, True, skip=lambda i, j: j in front and 1 <= i <= 3)
    edge = [rings[i][j0] for i in (1, 2, 3, 4)] + [rings[4][j] for j in front[1:]] + [rings[i][j1] for i in (4, 3, 2, 1)]
    deep = 3.4 if not face else 1.5
    back = [Vector((p.x * 0.9, p.y * 0.55 + deep * 0.6, p.z)) for p in edge]
    dark = 'mrok' if not face else 'rysa'
    for k in range(len(edge) - 1):
        a, b_, c, d = edge[k], edge[k + 1], back[k + 1], back[k]
        mid = (a + b_) / 2
        nrm = (b_ - a).cross(d - a)
        inward = Vector((0, 0, 3.6)) - Vector((mid.x, 0, mid.z))
        poly('pias_c' if k % 2 or face else 'rysa', [a, b_, c, d] if nrm.dot(inward) > 0 else [d, c, b_, a])
    a, b_ = edge[0], edge[-1]
    poly('pias_c', [a, back[0], back[-1], b_] if (back[0] - a).cross(b_ - a).z > 0 else [b_, back[-1], back[0], a])
    cen = sum(back, Vector()) / len(back)
    fan = back if (back[1] - back[0]).cross(back[-1] - back[0]).y < 0 else list(reversed(back))
    poly(dark, fan)
    # the rim: the veil's rolled hem, a teal band's tiles on it
    rim = [p + Vector((0, -0.35, 0)) for p in edge]
    rim[0] = rim[0] + Vector((0, 0, -1.2))
    rim[-1] = rim[-1] + Vector((0, 0, -1.2))
    if not face:
        rim = rim[:-1]                                # the twin's hem is broken off on one side
    top = [k for k, p in enumerate(rim) if p.z > 8.0]
    for k in top:                                     # the opening's top drawn up into an arch, its corners filled
        rim[k] = rim[k] + Vector((0, 0, 0.9 - 0.42 * abs(rim[k].x)))
    for sx in (-1, 1):
        hull('pias2', [(sx * 2.75, y_, z) for y_ in (-4.2, -3.2) for z in (6.4, 9.2)] + [(sx * 1.0, y_, 9.4) for y_ in (-4.3, -3.2)] + [(sx * 1.2, -4.2, 8.5)])
    tube('pias_j', rim, [0.62] * len(rim), 5)
    for k in range(1, len(rim) - 2):
        p = (rim[k] + rim[k + 1]) / 2
        d = (rim[k + 1] - rim[k]).normalized()
        beam('kafel' if k % 2 else 'kafel2', p - d * 0.55 + Vector((0, -0.52, 0)), p + d * 0.55 + Vector((0, -0.52, 0)), 0.3, 0.42)
    y = -4.55
    if not face:
        brow = [(-2.3, 6.9), (2.3, 6.9), (-2.4, 4.6), (2.4, 5.1), (-2.2, 3.5), (-1.3, 3.2), (-0.5, 4.0), (0.4, 3.5), (1.3, 4.5)]
        hull('pias_j', [(x, y + (0.9 if abs(x) > 2 else 0.0), z) for x, z in brow] + [(x * 0.95, y + 2.2, z + 0.2) for x, z in brow] + [(x, y + 0.2, 8.6) for x in (-1.6, 1.6)])
    # the face: broad calm planes, lids closed over the eyes, a corner of the jaw broken away
    if face:
        hull('pias_j', [(-2.15, y + 0.9, 6.9), (2.15, y + 0.9, 6.9), (-2.35, y + 1.0, 4.4), (2.35, y + 1.0, 4.4), (-1.5, y - 0.1, 6.5),
                    (1.5, y - 0.1, 6.5), (-1.7, y - 0.1, 4.6), (1.7, y - 0.1, 4.6), (-1.75, y + 0.9, 1.9), (1.3, y + 0.8, 1.3),
                        (-1.1, y - 0.15, 2.2), (1.0, y - 0.1, 1.6), (0.0, y - 0.35, 1.2), (0, y + 1, 0.6), (-1.7, y + 3, 2.0), (1.8, y + 3, 6.8),
                    (-1.8, y + 3, 6.8)])
    hull('pias_j', [(-0.32, y - 0.1, 5.6), (0.32, y - 0.1, 5.6), (-0.62, y - 0.1, 3.4 if face else 4.3), (0.62, y - 0.1, 3.4 if face else 4.0), (-0.2, y - 0.95, 3.6 if face else 4.5),
                    (0.2, y - 0.95 if face else y - 0.6, 3.6 if face else 4.3), (0, y - 0.45, 5.5)])                        # the nose
    for sx in (-1, 1):
        hull('pias', [(sx * 0.35, y - 0.05, 5.95), (sx * 1.75, y + 0.1, 5.75), (sx * 0.4, y - 0.5, 5.65), (sx * 1.7, y - 0.3, 5.4),
                      (sx * 0.4, y - 0.05, 5.35), (sx * 1.8, y + 0.1, 5.2)])              # the brow
        lid = [(sx * 0.5, 4.75), (sx * 0.85, 4.45), (sx * 1.3, 4.4), (sx * 1.7, 4.7)]
        hull('pias', [(x, y - 0.12, z + dz) for x, z in lid for dz in (0.0, 0.6)] + [(sx * 1.05, y - 0.36, 4.75)])
        for p, q in zip(lid, lid[1:]):
            beam('rysa', (p[0], y - 0.18, p[1] - 0.05), (q[0], y - 0.18, q[1] - 0.05), 0.2, 0.17)
    if not face:
        crack('rysa', [(-1.9, y - 0.08, 6.9), (-1.5, y - 0.12, 6.0), (-1.75, y - 0.1, 5.3)], 0.2)
        return
    hull('pias', [(-0.8, y - 0.1, 2.65), (0.8, y - 0.1, 2.65), (0, y - 0.45, 2.75), (0, y - 0.1, 2.98), (0, y - 0.35, 2.3), (0, y - 0.1, 2.1)])
    beam('rysa', (-0.8, y - 0.3, 2.62), (0.8, y - 0.3, 2.62), 0.24, 0.14)
    crack('rysa', [(1.5, y - 0.14, 6.6), (1.05, y - 0.16, 5.9), (1.35, y - 0.3, 5.1), (0.9, y - 0.18, 3.9), (1.25, y - 0.14, 3.1),
                   (0.95, y - 0.16, 1.8)], 0.2)
    # a line of teal tiles down from each closed eye: water once ran here too
    for k in range(3):
        box('kafel', (-1.12, y - 0.17, 3.85 - k * 0.55), (0.3, 0.16, 0.42))
        if k < 1:
            box('kafel2', (1.75, y + 0.05, 3.8 - k * 0.55), (0.3, 0.16, 0.42))


def jar_profile():
    return ((0.0, 1.9), (0.5, 2.7), (2.6, 4.3), (5.0, 5.0), (6.2, 5.0), (8.4, 4.1), (10.4, 2.5), (11.6, 2.1), (13.0, 2.2),
            (13.7, 3.2), (14.4, 3.3))


JAR_A, JAR_D = Vector((0.6, -5.4, 29.0)), Vector((-0.03, -0.86, -0.51)).normalized()   # its foot, its axis to the mouth


def jar_pt(s, r, t):
    u = Vector((1, 0, 0))
    u = (u - JAR_D * u.dot(JAR_D)).normalized()
    v = JAR_D.cross(u)
    return JAR_A + JAR_D * s + u * r * math.cos(t) + v * r * math.sin(t)


def great_jar():
    n = 14
    T = [2 * math.pi * (k + 0.5) / n for k in range(n)]
    prof = jar_profile()
    rr = random.Random(8)
    lip = [rr.uniform(-0.15, 0.15) for _ in range(n)]
    rings = [[jar_pt(s + (lip[k] if i == len(prof) - 1 else 0), r, t) for k, t in enumerate(T)] for i, (s, r) in enumerate(prof)]

    def key(i, j):
        return {3: 'kafel', 7: 'pias_c'}.get(i, 'pias_j' if i >= 8 else ('pias2' if (i + j // 4) % 2 else 'pias'))
    shell(rings, key, True, False)
    # the lip's thickness and the dry throat
    inner = [jar_pt(14.46 + lip[k], 2.45, t) for k, t in enumerate(T)]
    throat = [jar_pt(11.4, 1.6, t) for t in T]
    shell([rings[-1], inner], 'pias_j', False, False)
    b = [[Vector(p) for p in inner], [Vector(p) for p in throat]]
    for k in range(n):
        q = [b[0][k], b[0][(k + 1) % n], b[1][(k + 1) % n], b[1][k]]
        c = sum(q, Vector()) / 4
        ax = JAR_A + JAR_D * (c - JAR_A).dot(JAR_D)
        poly('wapien2' if k % 3 else 'wapien_c', q if (q[1] - q[0]).cross(q[3] - q[0]).dot(ax - c) > 0 else q[::-1])
    poly('mrok', throat if (throat[1] - throat[0]).cross(throat[2] - throat[0]).dot(JAR_D) > 0 else throat[::-1])
    # waves carved in the shoulder, the tiles' two edges
    for s, r in ((4.75, 5.02),):
        for k in range(n):
            beam('pias_j', jar_pt(s, r, T[k]), jar_pt(s, r, T[(k + 1) % n]), 0.42, 0.42)
    for k in range(n):
        t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        s0, s1 = (7.3, 8.0) if k % 2 else (8.0, 7.3)
        beam('rysa', jar_pt(s0, 4.7 - (s0 - 7.3) * 0.45 - 0.06, t0), jar_pt(s1, 4.7 - (s1 - 7.3) * 0.45 - 0.06, t1), 0.22, 0.26)
    # one ear left, the other's two stumps
    for t, whole in ((0.15, True), (math.pi + 0.1, False)):
        p = [jar_pt(8.2, 4.0, t), jar_pt(9.4, 5.6, t), jar_pt(11.0, 5.0, t), jar_pt(12.0, 2.2, t)]
        if whole:
            tube('pias', p, [0.62, 0.6, 0.55, 0.6], 6)
        else:
            tube('pias', p[:2], [0.62, 0.45], 6)
    crack('rysa', [jar_pt(2.0, 4.0, 2.2), jar_pt(3.4, 4.72, 2.0), jar_pt(4.7, 5.0, 2.3)], 0.22)
    # lime: a crust on the lip's lower edge, the dripstones, the longest in the middle
    down = [k for k, t in enumerate(T) if jar_pt(14, 3.3, t).z < jar_pt(14, 0, 0).z + 0.2]
    for q, k in enumerate(down):
        p = jar_pt(14.0, 3.15, T[k])
        mid = 1 - abs(q - (len(down) - 1) / 2) / (len(down) / 2)
        L = 1.8 + 6.4 * mid + rr.uniform(-0.6, 0.8)
        tube('wapien' if q % 2 else 'wapien2', [p + Vector((0, 0.1, 0.5)), p + Vector((0, 0, -L * 0.35)), p + Vector((0.05, 0, -L))],
             [0.85, 0.55, 0.06], 5)
        if mid > 0.3:
            o = p + Vector((rr.uniform(-0.5, 0.5), 1.0, 0.2))
            tube('wapien2', [o, o + Vector((0, 0, -L * 0.55))], [0.6, 0.05], 5)


def colossus():
    global G
    G = 'cokol'
    with place((SX, SY, -0.6), rz=SA, ry=-LEAN):
        plinth()
        G = 'posag'
        with place((0, 1.0, TOP + 0.6)):
            figure()
    G = 'posag'
    with place((SX, SY, 0), rz=SA):
        sbox(-7.8, 7.8, -6.8, 8.8, TOP - 1, TOP + 20)
        sbox(-7.4, 7.4, -4.6, 6.6, TOP + 20, TOP + 44)
        sbox(-5.0, 5.0, -17.0, -4.6, TOP + 19, TOP + 33)


def plinth():
    """Two steps of great blocks in courses, a frieze of waves; the corner over the den has broken off (local -X, -Y)."""
    rr = random.Random(3)
    for (hx, hy, z0, z1, cut_) in ((13.0, 12.6, -1.5, 2.5, 6.5), (11.2, 10.8, 2.5, 5.6, 4.6)):
        # the outline without its broken corner, in blocks along each side
        out = [(hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy + cut_), (-hx + cut_ * 0.35, -hy + cut_ * 0.75), (-hx + cut_ * 0.6, -hy + cut_ * 0.3),
               (-hx + cut_ * 1.1, -hy)]
        low = [Vector((x, y, z0)) for x, y in out]
        high = [Vector((x, y, z1)) for x, y in out]
        shell([low, high], lambda i, j: 'pias_c' if j in (3, 4, 5) else 'pias2')
        # the moulding on top: a proud band, broken here and there
        for (ax, ay), (bx, by) in zip(out, out[1:] + out[:1]):
            L = math.hypot(bx - ax, by - ay)
            if L < 6:
                continue
            m = max(3, round(L / 4.6))
            for k in range(m):
                if rr.random() < 0.13:
                    continue
                t0, t1 = k / m + 0.012, (k + 1) / m - 0.012
                p, q = Vector((ax + (bx - ax) * t0, ay + (by - ay) * t0, z1 - 0.45)), Vector((ax + (bx - ax) * t1, ay + (by - ay) * t1, z1 - 0.45))
                nx, ny = (by - ay) / L, -(bx - ax) / L
                w = rr.uniform(0.25, 0.42)
                hull('pias_j' if rr.random() < 0.45 else 'pias', [r + Vector((nx * o, ny * o, dz)) for r in (p, q) for o in (-0.8, w) for dz in (-0.5, 0.62)])
                if z0 < 0:      # the joints between the lower course's blocks
                    r = p.lerp(q, 0.02)
                    beam('rysa', (r.x + nx * 0.02, r.y + ny * 0.02, 0.2), (r.x + nx * 0.02, r.y + ny * 0.02, z1 - 1.0), 0.2, 0.16)
    # the frieze on the upper step's front and west side: a wave of teal tiles in a carved band
    for (ax, ay, bx, by, m) in ((-5.6, -10.8, 10.4, -10.8, 10), (11.2, -10.0, 11.2, 10.0, 11), (-11.2, 9.6, -11.2, -5.4, 9)):
        L = math.hypot(bx - ax, by - ay)
        nx, ny = (by - ay) / L, -(bx - ax) / L
        for k in range(m):
            if rr.random() < 0.18:
                continue
            for q, (z0, z1) in enumerate(((3.2, 4.2), (4.2, 3.2))):
                t0, t1 = (k + q / 2) / m, (k + (q + 1) / 2) / m
                a = (ax + (bx - ax) * t0 + nx * 0.04, ay + (by - ay) * t0 + ny * 0.04, z0)
                b_ = (ax + (bx - ax) * t1 + nx * 0.04, ay + (by - ay) * t1 + ny * 0.04, z1)
                beam('kafel' if (k + q) % 3 else 'kafel2', a, b_, 0.24, 0.5)
    sbox(-7.0, 13.0, -12.6, 12.6, -1.0, 3.1)
    sbox(-13.0, -7.0, -5.8, 12.6, -1.0, 3.1)
    sbox(-7.0, 11.2, -10.8, 10.8, 3.1, 6.2)
    sbox(-11.2, -7.0, -5.8, 10.8, 3.1, 6.2)
    # the broken corner's blocks, tumbled in front of it (the den's mouth is built of others)
    for x, y, z, s, r in ((-6.6, -14.4, 0.7, (3.4, 2.4, 2.2), (0.12, 0.2, 0.7)), (-15.8, 6.5, 0.6, (2.6, 3.4, 1.8), (0.1, -0.15, 0.3)),
                          (15.6, 4.0, 0.5, (2.4, 3.2, 1.8), (-0.1, 0.2, 0.2))):
        box('pias2', (x, y, z), s, r)


def figure():
    """The Water Mother, 45 tall: a pleated robe in courses of stone, a mantle over the shoulders, the hooded head bowed to
    the jar on her left arm; the right one ends at the elbow."""
    rr = random.Random(12)
    n = 26
    jit = [rr.uniform(0.55, 1.35) for _ in range(n)]
    prof = [(0.0, 0.0, 9.9, 8.4, 1.0), (1.1, 0.0, 9.6, 8.2, 1.0), (6.0, 0.0, 8.5, 7.2, 0.9), (12.0, 0.1, 7.7, 6.4, 0.75),
            (18.0, 0.2, 7.0, 5.7, 0.6), (22.6, 0.3, 6.3, 5.0, 0.4), (27.0, 0.4, 6.9, 5.1, 0.3), (31.6, 0.6, 7.4, 4.9, 0.2), (34.6, 0.8, 5.6, 4.0, 0.1)]
    rings = []
    for k, (z, cy, rx, ry, amp) in enumerate(prof):
        ring = oval(z, 0, cy, rx, ry, n, amp, jit, 2.2, turn=0.012 * z)
        if 0 < k < len(prof) - 1 and k != 1:      # a joint between two courses: a groove
            for dz, f in ((-0.15, 1.0), (0.0, 0.962), (0.15, 1.0)):
                rings.append([Vector((p.x * f, (p.y - cy) * f + cy, p.z + dz)) for p in ring])
        else:
            rings.append(ring)
    seam = [rr.randrange(n) for _ in prof]

    marks = []
    course = 0
    for i in range(len(rings) - 1):
        thin = abs(rings[i + 1][0].z - rings[i][0].z) < 0.3
        if not thin:
            course += 1
        marks.append(-1 if thin else course)

    def key(i, j):
        c = marks[i]
        if c < 0:
            return 'rysa'
        if c == 1:
            return 'pias_c'
        return 'pias' if ((j + seam[c % len(seam)]) // 5 + c) % 2 else 'pias2'
    shell(rings, key, True, True)
    # the sash with its tiles, its end hanging down the front
    belt = [oval(z, 0, 0.3, 6.45 + d, 5.15 + d, 18, 0.0, None, 2.2) for z, d in ((22.5, 0.0), (22.7, 0.45), (24.1, 0.45), (24.3, 0.0))]
    shell(belt, 'pias_j', False, False)
    hull('pias_j', [(3.2 + dx, -5.6 + dy, z) for dx in (-0.9, 0.9) for dy in (-0.35, 0.5) for z in (23.2,)] +
         [(4.0 + dx, -6.9 + dy, 13.4 + dx * 0.4) for dx in (-1.2, 1.2) for dy in (-0.35, 0.5)])
    for k in range(4):
        t = k / 4 + 0.12
        box('kafel' if k % 2 else 'kafel2', (3.3 + 0.75 * t, -6.08 - 1.28 * t, 23.0 - 9.4 * t), (1.2, 0.2, 1.2), (-0.13, 0, 0))
    # the mantle: a short cape over the shoulders with a pointed hem
    m = 20
    cape = []
    for q, (z, cy, rx, ry, dip) in enumerate(((25.6, 0.7, 9.0, 6.2, 1.5), (30.0, 0.6, 9.1, 6.0, 0.4), (33.2, 0.7, 8.4, 5.4, 0.0),
                                              (35.4, 0.6, 6.0, 4.7, 0.0), (37.6, 0.2, 4.6, 4.3, 0.0))):
        ring = oval(z, 0, cy, rx, ry, m, 0.28, None, 2.3)
        cape.append([p + Vector((0, 0, (dip if k % 2 else -dip) + (2.2 if p.y < -3.4 and q == 0 else 0))) for k, p in enumerate(ring)])
    shell(cape, lambda i, j: 'pias' if (i + j // 4) % 2 else 'pias2', True, True)
    for k in range(m):                                        # its border
        a, b_ = cape[0][k], cape[0][(k + 1) % m]
        if k % 7 == 3:
            continue
        beam('pias_j', a, b_, 0.5, 0.6)
    # the bowed head
    with place((0.2, -0.9, 37.4), rx=0.2, rz=0.06):
        hood(True)
    # her left arm: the wide sleeve, the hand under the jar's belly
    tube('pias', [(7.0, 0.2, 32.0), (9.8, -1.6, 27.6), (9.0, -5.6, 24.4), (6.4, -8.6, 23.4)], [2.5, 2.65, 2.6, 2.1], 9)
    hull('pias2', [(9.8, -3.0, 24.6), (8.4, -7.6, 23.2), (7.4, -3.2, 24.6), (6.4, -7.6, 23.2), (9.4, -3.6, 17.2), (8.4, -5.4, 16.6),
                   (8.0, -3.4, 17.0)])
    tube('pias_j', [(6.7, -8.3, 23.5), (6.2, -8.9, 23.3)], [2.3, 2.2], 9)
    c = jar_pt(5.4, 0, 0)
    tube('pias_j', [(6.4, -8.7, 23.4), (4.4, -10.2, 21.4), (2.2, -11.0, 20.4)], [1.6, 1.5, 1.4], 7, 0.7)
    great_jar()
    for k in range(4):
        s = 4.0 + k * 1.15
        path = [jar_pt(s, 5.35, t) for t in (0.62, 1.1, 1.6, 2.05 - 0.1 * abs(k - 1.5))]
        # (the turn of the jar's frame: down is where z is least)
        low = min(range(24), key=lambda q: jar_pt(s, 5.3, q * math.pi / 12).z) * math.pi / 12
        path = [jar_pt(s, 5.35, low + a) for a in (0.25, -0.2, -0.65, -1.0 + 0.08 * abs(k - 1.5))]
        tube('pias_j', path, [0.66, 0.64, 0.58, 0.42], 5)
    # her right arm: broken off at the elbow, raw stone and its iron pins in the break
    tube('pias', [(-7.0, 0.2, 32.0), (-9.6, -1.2, 28.2), (-9.9, -2.8, 25.8)], [2.5, 2.65, 2.55], 9)
    hull('pias_c', [(-9.9 + 2.25 * math.cos(a) * k_, -2.9 + 2.05 * math.sin(a) * k_, 25.9 - 1.1 * (1 - k_) * 3 - rr.uniform(0.0, 0.9))
                    for a in [i * 0.785 for i in range(8)] for k_ in (1.0, 0.5)])
    beam('metal', (-9.4, -3.0, 25.6), (-9.2, -3.4, 23.0), 0.28)
    beam('metal', (-10.6, -2.6, 25.6), (-10.9, -2.8, 23.6), 0.28)
    # cracks: across the robe from the broken arm's side down to the hem, and up over the cape
    robe = skin_tree('posag', ('pias', 'pias2', 'pias_c', 'rysa'))

    def on(a, z):
        r = 9.9 - 0.13 * z
        return Vector((r * math.cos(a), 0.3 + r * 0.82 * math.sin(a), z))

    def to_axis(p):
        return Vector((-p.x, -(p.y - 0.3), 0.0))
    for w, line in ((0.75, ((-2.95, 25.0), (-2.6, 22.4), (-2.72, 20.0), (-2.4, 17.6), (-2.5, 15.2), (-2.1, 12.4), (-2.22, 10.0), (-1.85, 7.0), (-1.95, 4.4), (-1.7, 0.5))),
                    (0.5, ((-2.1, 12.4), (-1.8, 13.6), (-1.62, 12.6), (-1.35, 13.4))), (0.45, ((-2.5, 15.2), (-2.85, 13.4), (-2.75, 11.6), (-3.0, 9.6))),
                    (0.55, ((-0.35, 13.0), (-0.55, 10.4), (-0.35, 7.6), (-0.6, 4.4), (-0.45, 1.0)))):
        scar(robe, [on(a, z) for a, z in line], to_axis, w)


# ---------------------------------------------------------------- what the water built: the fall's stump and the dishes
def along(t, side=0.0):
    """The plan point `t` studs before the colossus's middle, on its way to the basin."""
    fx, fy = math.sin(SA), -math.cos(SA)
    return SX + fx * t - fy * side, SY + fy * t + fx * side


DISHES = [(15.6, 0.3, 5.0, 2.0, 1), (19.2, -1.2, 4.6, 0.8, 2), (23.0, 0.9, 4.4, -1.1, 3), (26.8, -0.6, 4.2, -1.8, 4),
          (19.4, 5.4, 2.6, 0.35, 5), (17.8, -6.0, 2.5, 0.4, 6)]


def terraces():
    global G
    G = 'wapien'
    for t, side, r, z, seed in DISHES:
        x, y = along(t, side)
        rr = random.Random(seed)
        n = 16
        k = [1 + 0.1 * math.sin(3 * 2 * math.pi * i / n + seed) + rr.uniform(-0.05, 0.05) + (0.05 if i % 2 else -0.05) for i in range(n)]

        def loop(rad, zz, wob=0.0):
            return [Vector((x + rad * k[i] * math.cos(2 * math.pi * i / n), y + rad * k[i] * math.sin(2 * math.pi * i / n),
                            zz + (wob if i % 2 else -wob))) for i in range(n)]
        foot = -0.6 if z > 0 else -2.9
        shell([loop(r * 0.86, foot), loop(r * 0.9, z - 0.7, 0.12), loop(r * 1.04, z - 0.12, 0.05), loop(r * 1.0, z + 0.22), loop(r * 0.86, z + 0.18),
               loop(r * 0.8, z - 0.1)],
              lambda i, j: ('wapien_c', 'wapien2', 'wapien', 'wapien', 'wapien2')[i] if i != 1 or j % 2 else 'wapien_c', False, False)
        fl = loop(r * 0.8, z - 0.1)
        poly('wapien_c', fl)
        # the dry skin in it: a few curled plates
        for q in range(3):
            a = rr.uniform(0, 6.28)
            d = r * rr.uniform(0.15, 0.55)
            cx, cy = x + d * math.cos(a), y + d * math.sin(a)
            w = r * rr.uniform(0.16, 0.24)
            hull('bloto3' if q % 2 else 'wapien2', [(cx + w * math.cos(b + 0.3 * q), cy + w * math.sin(b + 0.3 * q), z + dz + (0.12 if b < 1 and dz > 0 else 0))
                                                    for b in (0, 1.3, 2.6, 3.9, 5.2) for dz in (-0.12, 0.05)])
        if seed == 1:
            scyl(-14.9, 24.4, 3.8, -0.8, z)  # its outer part: nothing solid may stand over the cut basin (worldmodels spec)
    # the petrified fall: a cluster of flutes rising from the first dish, broken off
    rr = random.Random(5)
    for k, (dt, ds, h, r) in enumerate(((1.9, 0.0, 8.6, 1.25), (1.2, 1.3, 6.6, 1.0), (2.8, -1.0, 6.0, 0.95), (2.9, 1.0, 4.4, 0.85), (1.0, -1.4, 4.8, 0.9),
                                        (3.6, 0.1, 3.0, 0.8))):
        x, y = along(15.6 + dt, ds)
        tube('wapien' if k % 2 == 0 else 'wapien2', [(x, y, 1.6), (x, y, 2.6), (x + rr.uniform(-0.15, 0.15), y, 1.8 + h * 0.6), (x, y, 1.8 + h)],
             [r * 1.6, r * 1.1, r * 0.9, r * 0.75], 7)
        hull('wapien_c', [(x + r * 0.7 * math.cos(a), y + r * 0.7 * math.sin(a), 1.75 + h + rr.uniform(0, 0.7)) for a in [i * 1.05 for i in range(6)]] +
             [(x + r * 0.7 * math.cos(a), y + r * 0.7 * math.sin(a), 1.7 + h) for a in [i * 1.05 for i in range(6)]])
    scyl(-13.3, 22.7, 1.7, 1.0, 8.0)
    # splashes of lime on the plinth's face under the jar
    with place((SX, SY, 0), rz=SA):
        for k, (px, w, h) in enumerate(((-2.0, 1.3, 2.6), (0.2, 2.0, 3.0), (2.5, 1.2, 2.2))):
            hull('wapien2' if k % 2 else 'wapien', [(px + dx * w, -11.1 - dy, z) for dx, z in ((-0.7, 5.3), (0.7, 5.3), (-1, 3.4), (1, 3.2), (-0.4, 5.3 - h), (0.5, 5.3 - h))
                                                    for dy in (0, 0.22)])


# ---------------------------------------------------------------- the hyenas
def eyes(x, y, z, s=0.2, gap=0.62):
    for sx in (-1, 1):
        hull('oko', [(x + sx * gap / 2 + dx * s, y + dy, z + dz * s) for dx, dz in ((-1, 0.1), (0, 0.6), (1, 0.35), (0.2, -0.5)) for dy in (-0.05, 0.05)])


def bone(x, y, L, rz, s=1.0, z=0.18, tilt=0.0, m='kosc'):
    with place((x, y, z * s), rz=rz, ry=tilt):
        tube(m, [(-L / 2, 0, 0), (L / 2, 0, 0)], [0.17 * s, 0.14 * s], 4)
        for e in (-1, 1):
            hull(m, [(e * (L / 2 + dx * s), dy * s, dz * s) for dx, dy, dz in ((-0.14, 0, 0.12), (0.12, 0.34, 0.08), (0.12, -0.34, 0.08), (0.16, 0.26, -0.16), (0.16, -0.26, -0.16),
                                                                               (-0.1, 0, -0.14))])


def rib(x, y, rz, s=1.0, z=0.0, lean=0.0):
    """A rib standing in the ground, bent over."""
    with place((x, y, z), rz=rz, rx=lean):
        tube('kosc', [(0, 0, -0.5 * s), (0.5 * s, 0, 1.6 * s), (0.3 * s, 0, 3.2 * s), (-0.7 * s, 0, 4.4 * s), (-2.0 * s, 0, 4.8 * s)],
             [0.34 * s, 0.32 * s, 0.27 * s, 0.2 * s, 0.05 * s], 5, 0.7)


def bone_yard(x, y, r, n, seed, big=1.0):
    rr = random.Random(seed)
    for k in range(n):
        a, d = rr.uniform(0, 6.28), r * math.sqrt(rr.random())
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        bone(px, py, rr.uniform(1.2, 2.4) * big, rr.uniform(0, 3.1), big, 0.2 + (0.1 if d < r * 0.4 else 0), rr.uniform(-0.12, 0.12),
             'kosc' if k % 3 else 'kosc2')


def den(x, y, rz, W, H, back, seed, blocks=True):
    """A den, dark inside, two watching from it. `blocks`: dug under the plinth's broken corner, its mouth between the fallen
    blocks; else a burrow in a bank of earth, stones held up by roots round its mouth."""
    rr = random.Random(seed)
    w, front = W / 2, 2.8
    with place((x, y, 0), rz=rz):
        # the earth thrown up: a mound with a cut front, falling to the ground either side and behind
        n = 11
        wide, high = (w + back * 0.55, H + 1.7) if blocks else (w + back * 0.8, H + 1.5)
        rows = []
        for q, (v, up) in enumerate(((0.0, 1.0), (0.22, 1.04), (0.55, 0.78), (0.85, 0.35), (1.05, -0.12))):
            row = []
            for i in range(n):
                a = math.pi * i / (n - 1)
                k = rr.uniform(0.94, 1.06) if 0 < i < n - 1 else 1.0
                f = 1 - 0.35 * v
                row.append(Vector((-math.cos(a) * wide * f * k, front + 0.05 + v * back * 1.35 - (0.0 if q else 0.0), -0.5 + (high * up + 0.5) * math.sin(a) ** 0.8 * k)))
            rows.append(row)
        shell(rows, lambda i, j: 'kopiec' if (i + j) % 3 else 'kopiec2', True, True)
        arch = [(-w, -0.2), (-w * 0.98, H * 0.6), (-w * 0.6, H), (w * 0.5, H * 1.04), (w * 0.98, H * 0.66), (w, -0.2)]
        poly('mrok', [(px, front - 0.08, pz) for px, pz in arch][::-1])
        if blocks:
            def block(m, c, sz, rot, chip=0.25):
                h = [v / 2 for v in sz]
                hull(m, [(sx * (h[0] - rr.uniform(0, chip)), sy * (h[1] - rr.uniform(0, chip)), sz_ * (h[2] - rr.uniform(0, chip))) for sx in (-1, 1) for sy in (-1, 1) for sz_ in (-1, 1)], mtx(c, rot))
            block('pias2', (-w - 0.85, 1.3, H * 0.26), (2.5, 4.0, H * 0.66), (0.03, 0.05, 0.12))
            block('pias', (-w - 0.6, 1.5, H * 0.78), (2.3, 3.8, H * 0.5), (-0.04, 0.1, -0.1))
            block('pias', (w + 0.9, 1.2, H * 0.42), (2.4, 4.2, H * 1.0), (0.05, -0.12, -0.1))
            block('pias_j', (-0.5, 0.9, H + 0.75), (W + 3.6, 3.7, 1.7), (0.08, 0.07, 0.03), 0.4)
            block('pias2', (w * 0.9, 1.6, H + 2.2), (3.6, 3.0, 1.7), (0.16, -0.2, 0.5), 0.4)
            block('pias_c', (-w - 3.2, -0.6, 0.6), (2.6, 2.0, 1.9), (0.2, 0.3, 0.8), 0.4)
            block('pias2', (w + 3.6, -1.6, 0.45), (2.0, 2.6, 1.5), (-0.15, 0.2, 0.4), 0.3)
            for k in range(4):                                # the frieze's tiles still on the lintel
                if k != 2:
                    box('kafel' if k % 2 else 'kafel2', (-w * 0.75 + k * 1.25, -0.98 + 0.03 * k, H + 0.78 - k * 0.085), (0.9, 0.22, 0.6), (0.08, 0.07, 0.03))
            for k in range(4):
                p = (w + 0.4 + k * 0.42, -0.98 - 0.045 * k, H * 0.66 - k * 0.1)
                hull('rysa', [(p[0] + dx, p[1] + dy, z) for dx, z in ((-0.13, p[2]), (0.13, p[2] - 0.1), (0.05, p[2] - 1.0), (0.12, p[2] - 1.9)) for dy in (0.1, -0.04)])
        else:
            # the bank runs out either side of the mouth, a brow of earth over it
            for sx in (-1, 1):
                hull('kopiec', [(sx * (w + dx), y_, z) for dx, y_, z in ((0.35, front + 0.4, -0.5), (0.3, -0.4, -0.5), (0.5, 0.2, H * 0.5), (0.45, front + 0.3, H * 0.98), (1.6, -1.8, -0.5), (1.9, -0.4, H * 0.45),
                                                                          (back * 0.55, -1.2, -0.5), (back * 0.95, 0.9, -0.5), (back * 0.95, front + 1.5, -0.5), (back * 0.5, front + 0.6, H * 0.85),
                                                                          (back * 0.55, 0.6, H * 0.38))])
            hull('kopiec2', [(px, y_, z) for px, y_, z in ((-w - 0.8, front + 0.5, H * 0.9), (w + 0.8, front + 0.5, H * 0.9), (-w * 0.9, 0.9, H * 1.02), (w * 0.9, 0.7, H * 1.0), (0, 0.4, H * 1.14),
                                                          (-w * 0.8, front + 0.6, H + 1.35), (w * 0.8, front + 0.6, H + 1.3), (-w * 0.5, 1.4, H + 1.0), (w * 0.4, 1.3, H + 1.1))])
            for k, (px, py_, pz, r) in enumerate(((-w - 0.5, -0.5, 0.5, 1.15), (-w - 0.35, 0.2, H * 0.56, 0.95), (-w * 0.62, 0.5, H * 0.98, 1.1), (w * 0.3, 0.35, H * 1.12, 1.3), (w * 0.95, 0.4, H * 0.84, 0.95),
                                                  (w + 0.5, -0.3, H * 0.3, 1.2), (w + 1.7, -1.5, 0.2, 0.8))):
                rock('pias_c' if k % 3 else 'bazalt', (px, py_, pz), (r * 1.1, r * 1.0, r), seed * 20 + k, 10)
            for k, (px, ln) in enumerate(((-w * 0.55, 1.7), (-0.1, 1.2), (w * 0.5, 2.0))):      # roots hanging in it
                tube('kora', [(px, front - 0.9, H + 0.5), (px + 0.2, front - 1.0, H - ln * 0.5), (px - 0.1, front - 0.8, H - ln)], [0.17, 0.13, 0.03], 4)
        # the trodden earth before it, the watchers
        hull('kopiec2', [(px, py, pz) for px, py, z in ((-w, front, 0.3), (w, front, 0.3), (-w - 0.5, 0.2, 0.16), (w + 0.5, 0, 0.16), (-w * 0.8, -2.4, 0.1), (0.0, -3.4, 0.09), (w * 0.8, -2.7, 0.1))
                         for pz in (z, -0.35)])
        eyes(-W * 0.14, front - 0.2, H * 0.42, 0.27, 0.84)
        eyes(W * 0.24, front - 0.2, H * 0.27, 0.22, 0.68)
        sbox(-w - 2.0, -w + 0.1, -0.4, front + 1.0, -0.5, H * 0.95)
        sbox(w - 0.1, w + 2.0, -0.4, front + 1.0, -0.5, H * 0.95)
        sbox(-w, w, front - 0.1, front + back * 0.7, -0.5, H + 1.2)
        sbox(-w - 1.6, w + 1.6, -0.4, front + 0.2, H, H + 1.5)
        sbox(-wide * 0.85, wide * 0.85, front + 0.2, front + back * 0.7, -0.5, H * 0.7)


def fallen_head():
    """The twin's head sunk to the chin, tilted: no face in the hood any more, the leader's den."""
    with place((-2.5, 57.0, 0.9), rz=0.42, ry=0.2, rx=-0.16), scaled(1.36):
        hood(False)
        eyes(-0.6, -1.0, 1.6, 0.26, 0.8)
        eyes(0.9, -0.8, 0.7, 0.2, 0.62)
    with place((-2.5, 57.0, 0), rz=0.42):
        sbox(-6.8, -3.2, -6.0, 6.0, -0.5, 9.0)
        sbox(3.2, 6.8, -6.0, 6.0, -0.5, 9.0)
        sbox(-3.2, 3.2, 0.4, 6.6, -0.5, 9.0)
        sbox(-5.0, 6.6, -5.6, 6.0, 9.0, 16.0)
        # earth thrown up round the neck, blocks of the hem fallen before it
        for x, y, r, h, sd in ((-7.0, 1.0, 3.6, 2.2, 1), (7.6, 0.5, 3.4, 1.8, 2), (0.0, 7.0, 6.0, 2.6, 3)):
            rq = random.Random(sd)
            hull('kopiec', [(x + r * math.cos(a) * rq.uniform(0.85, 1.1), y + r * math.sin(a) * rq.uniform(0.85, 1.1), -0.4) for a in [i * 0.7 for i in range(9)]] +
                 [(x + 0.45 * r * math.cos(a), y + 0.45 * r * math.sin(a), h * rq.uniform(0.85, 1.1)) for a in [i * 1.05 for i in range(6)]])
        box('pias2', (5.6, -7.2, 0.5), (2.6, 1.6, 1.5), (0.2, 0.25, 0.5))
        box('pias_j', (-4.4, -7.8, 0.35), (1.8, 1.2, 1.1), (0.1, -0.3, 1.1))


def seat():
    """The twin's hand risen out of the sand, palm to the pack, fingers bent over it: the leader's seat on its heel."""
    with place((15.0, 61.7, 0.0), rz=-0.1, rx=0.1), scaled(1.1):
        # the heel and the palm, hollowed
        shell([[Vector((x * k, y, z)) for x, y in ((-3.0, -0.6), (-1.0, -0.1), (1.0, -0.1), (3.0, -0.6), (3.4, 0.9), (1.4, 2.3), (-1.4, 2.3), (-3.4, 0.9))]
               for z, k in ((-1.5, 0.9), (1.6, 1.05), (4.6, 1.2), (6.9, 1.16), (7.6, 1.08))], lambda i, j: 'pias_j' if j in (0, 1, 2) else ('pias' if (i + j) % 2 else 'pias2'))
        for k, (x, L, w) in enumerate(((-2.95, 0.84, 0.88), (-1.0, 1.0, 0.93), (0.98, 0.95, 0.92), (2.85, 0.74, 0.82))):
            y = 0.7
            pts = [(x, y, 7.0), (x * 1.12, y + 0.5, 7.4 + 2.5 * L), (x * 1.15, y - 0.5, 7.4 + 4.7 * L), (x * 1.12, y - 2.3, 7.4 + 5.7 * L)]
            if k == 3:
                pts = pts[:3]                           # one finger ends in a break
            for q in range(len(pts) - 1):
                a, b_ = Vector(pts[q]), Vector(pts[q + 1])
                tube('pias' if q % 2 else 'pias_j', [a, a.lerp(b_, 0.5), b_], [w * 1.04, w * 0.95, w * 1.0 if q < 2 else w * 0.7], 6)
            if k == 3:
                hull('pias_c', [(x * 1.15 + 0.7 * math.cos(a), y - 0.6 + 0.7 * math.sin(a), 7.35 + 4.7 * L + 0.5 * (i % 2)) for i, a in enumerate([i * 1.05 for i in range(6)])] +
                     [(x * 1.15 + 0.7 * math.cos(a), y - 0.6 + 0.7 * math.sin(a), 7.1 + 4.7 * L) for a in [i * 1.05 for i in range(6)]])
        tube('pias_j', [(-3.2, 0.6, 2.4), (-5.2, -0.6, 4.4), (-5.6, -1.4, 6.4), (-4.9, -2.2, 8.0)], [1.35, 1.2, 1.0, 0.6], 6)       # the thumb
        palm_ = skin_tree('nory', ('pias', 'pias2', 'pias_j'))
        inward = lambda p: Vector((0, 1, 0))
        for line in (((-2.6, 0, 5.4), (-1.2, 0, 4.6), (-0.3, 0, 3.2), (-0.1, 0, 1.6)), ((-3.0, 0, 6.0), (-1.0, 0, 5.9), (0.8, 0, 6.3)), ((2.7, 0, 5.2), (0.8, 0, 5.2), (-0.6, 0, 5.5))):
            scar(palm_, line, inward, 0.34, 'pias_c', 0.04, 0.7)                                # the palm's lines
        for k in range(7):                                                                   # the bracelet's tiles
            a = math.pi * (0.08 + 0.84 * k / 6)
            box('kafel' if k % 2 else 'kafel2', (-3.3 * math.cos(a), -0.3 - 0.75 * math.sin(a), 1.0), (1.0, 0.3, 0.8), (0, 0, 0.5 * math.cos(a) * -1))
        for k in range(4):                                                                   # the leader's claws were here
            scar(palm_, [(1.0 + k * 0.5, 0, 4.6 - k * 0.12), (1.25 + k * 0.5, 0, 3.4), (1.2 + k * 0.5, 0, 2.2 + k * 0.1)], inward, 0.3, 'rysa', 0.05, 0.6)
    # the seat: a flat block over a heap of earth, a worn hide on it, bones round it
    with place((14.7, 58.8, 0), rz=-0.08):
        hull('kopiec2', [(5.6 * math.cos(a) * (1.0 if i % 2 else 0.9), 0.6 + 3.6 * math.sin(a), -0.4) for i, a in enumerate([i * 0.6283 for i in range(10)])] +
             [(3.9 * math.cos(a), 0.9 + 2.3 * math.sin(a), 0.85) for a in [i * 0.785 for i in range(8)]])
        hull('pias2', [(x, y, z) for x, y in ((-3.3, -0.9), (-2.7, 2.6), (3.0, 2.8), (3.5, -0.6), (0.6, -1.3)) for z in (0.5, 1.75)])
        hull('futro', [(2.5 * math.cos(a) * (1.1 if i % 2 else 0.85), 0.7 + 1.45 * math.sin(a) * (1.05 if i % 2 else 0.85), z) for i, a in enumerate([i * 0.6283 for i in range(10)])
                       for z in (1.7, 1.88)])
        sbox(-3.2, 3.3, -1.0, 2.8, -0.5, 1.75)
        sbox(-4.6, 4.6, -1.8, 3.4, -0.5, 0.7)
        sbox(-4.2, 4.2, 2.4, 5.4, -0.5, 9.0)
    with place((14.7, 58.8, 0), rz=-0.08):
        skull((-3.9, -1.6, 0.6), 1.15, 0.5, True, 5, tilt=0.1)
        skull((4.3, -1.3, 0.5), 0.95, -0.5, True, 6, tilt=0.1)
        bone(-0.6, -2.4, 2.2, 0.4, 1.3, 0.2)
        bone(1.6, -2.7, 1.8, -0.5, 1.2, 0.2, m='kosc2')
        for x, s, r in ((-7.0, 1.25, 0.0), (-8.4, 1.0, 0.2)):       # ribs planted either side, bent in
            rib(-x + 0.6, 1.2, 0.0 + r, s)
            rib(x + 0.6, 1.2, math.pi - r, s)


def pack():
    global G
    G = 'nory'
    fallen_head()
    seat()
    # the great den under the colossus's broken corner, open to the plaza
    den(-35.2, 20.6, -0.12, 7.4, 5.6, 7.5, 21)
    # the lesser ones: at the west rim, by the south-west dunes
    den(-57.0, 3.0, 1.35, 5.2, 4.0, 5.0, 22, False)
    den(-46.0, -45.5, 2.35, 4.6, 3.6, 4.6, 23, False)
    den(31.5, 44.5, -1.75, 5.0, 4.0, 5.0, 24, False)
    G = 'kosci'
    bone_yard(-33.5, 13.5, 4.8, 8, 31, 1.35)
    skull((-29.6, 15.6, 0), 1.3, 0.7, True, 41, tilt=0.14)
    rib(-39.4, 13.6, 2.6, 1.0)
    rib(-40.6, 14.8, 2.9, 1.2)
    bone_yard(-50.5, 3.0, 3.2, 5, 32, 1.1)
    bone_yard(-42.0, -41.0, 2.6, 4, 33, 1.0)
    bone_yard(26.0, 44.0, 2.4, 4, 34, 1.0)
    bone_yard(5.5, 57.5, 2.6, 4, 35, 1.2)
    skull((-52.6, -2.0, 0), 1.0, 1.9, False, 42, tilt=0.14)


def beast():
    """The great pack beast on the west field, picked clean: spine, ribs bent over, the horned skull."""
    global G
    G = 'kosci'
    with place((-27.0, -30.0, 0), rz=0.3):
        pts = [Vector((-11 + i * 1.55, 0.9 * math.sin(i * 0.42), 1.5 + 1.0 * math.sin(i * 0.27) - (0.0 if i < 10 else (i - 10) * 0.55)))
               for i in range(14)]
        for i, p in enumerate(pts):
            hull('kosc' if i % 2 else 'kosc2', [p + Vector((dx * 0.62, dy * 0.5, dz * 0.45)) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)] +
                 [p + Vector((-0.3, 0, 1.35)), p + Vector((0.1, 0, 1.3))])
        for i in range(2, 10):
            p = pts[i]
            sp = 3.9 - abs(i - 5.2) * 0.38
            for sy in (-1, 1):
                if (i, sy) in ((3, -1), (7, 1), (9, -1)):
                    continue
                cut_ = (i, sy) in ((5, 1), (6, -1))              # gnawed through
                P = [p, p + Vector((0.15, sy * sp * 0.62, 0.95)), p + Vector((0.3, sy * sp, -0.1)), p + Vector((0.45, sy * sp * 0.96, -p.z * 0.7)),
                     p + Vector((0.5, sy * sp * 0.72, -p.z - 0.1))]
                R_ = [0.34, 0.33, 0.29, 0.24, 0.14]
                tube('kosc' if i % 2 else 'kosc2', P[:3] if cut_ else P, R_[:3] if cut_ else R_, 5, 0.75)
        skull((pts[-1].x + 2.4, pts[-1].y + 0.3, 0.0), 2.1, 1.45, True, 1, tilt=0.12)
        for x, y, L, rz in ((-5, -5.4, 3.6, 0.5), (2.5, 5.8, 3.4, 1.4), (-9, 4.6, 3.0, 2.3)):
            bone(x, y, L, rz, 2.0, 0.2)
        sbox(-11.5, 9.5, -1.0, 1.4, -0.5, 2.4)
        sbox(-8.0, 3.4, -3.2, 3.6, -0.5, 1.6)
        sbox(9.5, 14.5, -1.6, 2.2, -0.5, 2.0)


# ---------------------------------------------------------------- palms
def crown(top, rr, kind, droop_ground=False):
    burnt = kind == 'burnt'
    if burnt:
        cyl('wegiel', (top.x, top.y, top.z - 0.4), 0.7, 1.3, 6, 0.35)
        for k in range(5):
            a = 1.26 * k + rr.uniform(-0.3, 0.3)
            L = rr.uniform(1.8, 3.2)
            tube('wegiel', [top, top + Vector((math.cos(a) * L * 0.6, math.sin(a) * L * 0.6, 0.9)), top + Vector((math.cos(a) * L, math.sin(a) * L, 0.4))],
                 [0.3, 0.2, 0.04], 4)
        return
    cyl('pien2', (top.x, top.y, top.z - 0.5), 0.72, 1.3, 7, 0.95)
    nf = 8
    for k in range(nf):
        a = 2 * math.pi * k / nf + rr.uniform(-0.22, 0.22)
        ca, sa = math.cos(a), math.sin(a)
        L = rr.uniform(6.0, 8.4)
        fall = rr.uniform(3.4, 6.2) if not droop_ground else 0.6
        lift = rr.uniform(0.7, 1.7) if not droop_ground else 0.3
        side = Vector((-sa, ca, 0))
        rings = []
        for q, (u, w) in enumerate(((0.0, 0.2), (0.3, 0.95), (0.65, 0.95), (1.0, 0.1))):
            z = 0.5 + lift * math.sin(math.pi * min(1, u * 1.6)) - fall * u ** 2.2
            c = top + Vector((ca * L * u * (1 - 0.18 * u), sa * L * u * (1 - 0.18 * u), max(z, 0.35 - top.z) if droop_ground else z))
            f = w * (0.42 + 0.1 * (q % 2))
            rings.append([c + Vector((0, 0, 0.12)), c + side * w - Vector((0, 0, f)), c - Vector((0, 0, 0.1)), c - side * w - Vector((0, 0, f))])
        m = ('lisc_s', 'lisc_s2', 'lisc_s3')[k % 3]
        shell(rings, m)
    if droop_ground:
        return
    for k in range(4):                                       # the dead skirt down the trunk
        a = 1.571 * k + rr.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0))
        s_ = Vector((-d.y, d.x, 0))
        L = rr.uniform(3.2, 5.0)
        p0, p1 = top + d * 0.65 - Vector((0, 0, 0.3)), top + d * 1.35 - Vector((0, 0, L))
        hull('lisc_s2' if k % 2 else 'pien2', [p0 + s_ * 0.55, p0 - s_ * 0.55, p0 + d * 0.3, p1 + s_ * 0.2, p1 - s_ * 0.2, p0.lerp(p1, 0.5) + d * 0.35 + s_ * 0.7,
                                               p0.lerp(p1, 0.5) + d * 0.35 - s_ * 0.7])


def palm(x, y, h, lean_a, lean, kind='dead', seed=0, z0=None):
    rr = random.Random(seed)
    z0 = dune(x, y) if z0 is None else z0
    burnt = kind == 'burnt'
    n = 7
    pts = [Vector((x + math.cos(lean_a) * lean * (i / n) ** 1.8, y + math.sin(lean_a) * lean * (i / n) ** 1.8, z0 - 0.4 + (h + 0.4) * i / n)) for i in range(n + 1)]
    for i in range(n):
        r = 1.12 - 0.5 * i / n
        limb(('wegiel' if i % 2 else 'wegiel2') if burnt else ('pien' if i % 2 else 'pien2'), pts[i], pts[i + 1] + Vector((0, 0, 0.12)), r * 0.86, r * 1.1, 6)
    cyl('wegiel' if burnt else 'pien2', (x, y, z0 - 0.5), 1.75, 1.5, 7, 0.95)
    crown(pts[-1], rr, kind)
    scyl(x, y, 1.0, z0 - 0.5, z0 + min(h, 14))


PALMS = [
    # east of the basin, over the well: the tallest three
    (27.5, 18.0, 20.0, 0.3, 4.2, 'dead'), (33.0, 23.0, 16.0, 1.2, 3.4, 'dead'), (35.0, 14.5, 12.0, -0.4, 2.6, 'burnt'),
    # the west rim, left of the colossus from the way in
    (-46.0, -7.0, 18.0, 2.9, 4.4, 'dead'), (-51.0, -13.0, 14.0, 3.8, 3.2, 'dead'), (-43.0, -13.5, 9.5, 5.2, 1.6, 'burnt'),
    # behind, on the dunes
    (-54.0, 36.0, 17.0, 2.4, 3.6, 'dead'), (40.0, 52.0, 15.0, 0.9, 3.2, 'dead'),
    # over the caravan stop
    (48.0, -1.5, 17.0, 0.6, 3.6, 'dead'),
]


def palms():
    global G
    G = 'palmy'
    for k, p in enumerate(PALMS):
        palm(*p, seed=200 + k)
    fallen_palm(-24.5, -7.0, 2.75, 12.0, False, 301)
    with place((-24.5, -7.0, 0), rz=2.75):
        sbox(-0.6, 12.0, -0.9, 0.9, -0.5, 1.5)
    stump(-40.0, 3.0, 2.2, 401, glow=True)
    stump(24.0, -13.5, 2.0, 403)
    scyl(-40.0, 3.0, 1.1, -0.5, 1.9)
    scyl(24.0, -13.5, 1.1, -0.5, 1.7)
    rr = random.Random(6)
    for k, (x, y) in enumerate(((-30, -14), (-21, -46), (41, 8), (45, 30))):
        thorn_bush((x, y, dune(x, y)), rr.uniform(0.8, 1.2), 500 + k)


# ---------------------------------------------------------------- the rim, the way in
def rim():
    """The basin's kerb of stone blocks, broken and sunk; the empty jars set down in a row by those who waited for water."""
    global G
    G = 'brzeg'
    rr = random.Random(9)
    n = 44
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n + 0.012, 2 * math.pi * (i + 1) / n - 0.012
        x, y = PX + ERX * math.cos((a0 + a1) / 2), PY + ERY * math.sin((a0 + a1) / 2)
        wx, wy = along(18.5)
        if math.hypot(x - wx, y - wy) < 5.6 or rr.random() < 0.16:
            continue
        def pt(a, d):
            k = 1 + 0.04 * math.sin(3 * a + 0.7) + 0.024 * math.cos(5 * a)
            return (PX + (ERX + d) * k * math.cos(a), PY + (ERY + d) * k * math.sin(a))
        h = rr.uniform(0.42, 0.7)
        tl = rr.uniform(-0.12, 0.12)
        hull(('pias', 'pias2', 'pias_j')[rr.randrange(3)], [(*pt(a, d), z) for a, dz in ((a0, tl), (a1, -tl)) for d, z in ((-0.6, -0.4), (2.0, -0.4), (-0.5, h + dz), (1.85, h + dz * 0.6))])
        if i % 4 == 1:
            (ax, ay), (bx, by) = pt(a0 + 0.02, 0.7), pt(a1 - 0.02, 0.7)
            beam('kafel' if i % 8 == 1 else 'kafel2', (ax, ay, h + 0.03), (bx, by, h + 0.03), 0.16, 0.6)
    G = 'dzbany'
    for k in range(11):
        a = -0.28 - k * 0.105
        d = 4.6 + rr.uniform(-0.3, 0.4)
        x, y = PX + (ERX + d) * math.cos(a), PY + (ERY + d) * math.sin(a)
        s = rr.uniform(0.72, 1.02)
        if k in (3, 8):
            jar((x, y + 0.2, 0.75 * s), s, (1.45, 0, rr.uniform(0, 3)), 'dzban2', seed=k)
        elif k == 6:
            jar((x, y, 0), s, (0, 0, 0), 'dzban', broken=True, seed=k)
            for j in range(4):
                shard((x + rr.uniform(-1.3, 1.3), y - rr.uniform(0.6, 1.6), 0.02), 0.35, 40 + j, 'dzban2' if j % 2 else 'dzban')
        else:
            jar((x, y, 0), s, (0, 0, k), 'dzban' if k % 2 else 'dzban2', seed=k)


GATE = ((-9.5, -57.0), (20.5, -57.5))


def way():
    """The old paved way from the gate stones to the basin, most of it under the sand; two water-bearers' stelae."""
    global G
    G = 'brama'
    rr = random.Random(17)
    for i in range(13):
        y = -61.0 + i * 3.5
        for j in range(3):
            far = abs(i - 6) / 6                      # the sand has taken most of its middle
            if rr.random() < 0.52 - 0.3 * far:
                continue
            x = 5.6 - 0.07 * (y + 60) + (j - 1) * 3.3 + (0.9 if i % 2 else -0.4) + rr.uniform(-0.35, 0.35)
            w, d = rr.uniform(1.3, 2.0), rr.uniform(1.2, 1.75)
            o = [(sx * w * rr.uniform(0.72, 1.0), sy * d * rr.uniform(0.72, 1.0)) for sx, sy in ((-1, -0.6), (-0.5, -1), (0.6, -1), (1, -0.4), (0.9, 0.7), (0.3, 1), (-0.8, 0.9))]
            if rr.random() < 0.35:
                o = o[:5]
            t = rr.uniform(-0.03, 0.05)
            hull(('pias_c', 'pias2', 'kopiec2', 'pias_c')[rr.randrange(4)], [(x + a * f, y + b_ * f, z + (a * t if z > 0 else 0)) for a, b_ in o for f, z in ((1.03, -0.3), (0.93, 0.16))])
    for q, (x, y) in enumerate(GATE):
        whole = q == 0
        with place((x, y, -0.4), rz=0.16 if whole else -0.2, ry=-0.05 if whole else 0.1):
            hull('pias_c', [(sx * 2.7, sy * 2.2, z) for sx in (-1, 1) for sy in (-1, 1) for z in (-0.6, 1.5)])
            hull('pias2', [(sx * 2.35, sy * 1.85, 1.4) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 2.1, sy * 1.6, 2.6) for sx in (-1, 1) for sy in (-1, 1)])
            top = 13.0 if whole else 7.6
            low = [(-1.95, -1.45, 2.5), (1.95, -1.45, 2.5), (1.95, 1.45, 2.5), (-1.95, 1.45, 2.5)]
            zs = [2.5, 6.0, 9.5, 13.0] if whole else [2.5, 6.0]
            for k, z in enumerate(zs[:-1]):
                f0, f1 = 1 - 0.022 * (z - 2.5), 1 - 0.022 * (zs[k + 1] - 2.5)
                hull('pias' if k % 2 else 'pias2', [(px * f, py * f, zz) for px, py, _ in low for f, zz in ((f0, z + 0.06), (f1, zs[k + 1] - 0.06))])
                if k:
                    hull('rysa', [(px * f0 * 0.96, py * f0 * 0.96, zz) for px, py, _ in low for zz in (z - 0.1, z + 0.1)])
            if not whole:
                hull('pias', [(px * 0.92, py * 0.92, 5.9) for px, py, _ in low] + [(-1.75, -1.3, 8.4), (-1.75, 1.3, 7.8), (0.2, -1.3, 7.2), (0.6, 1.3, 6.4)])
            # the band of teal and the carved stream running down to a bowl
            zz = 11.0 if whole else 5.0
            for k in range(4):
                box('kafel' if k % 2 else 'kafel2', (-1.2 + k * 0.8, -1.32 if whole else -1.44, zz), (0.66, 0.24, 0.8))
            for ox in (-0.55, 0.55):
                for k in range(5 if whole else 1):
                    z = 9.8 - k * 1.25 if whole else 4.2
                    s_ = 1 if k % 2 else -1
                    f = -1.34 - 0.006 * (10 - z) if whole else -1.42
                    beam('rysa', (ox - 0.28 * s_, f, z), (ox + 0.28 * s_, f - 0.02, z - 1.2), 0.26, 0.26)
            if whole:
                hull('pias_j', [(sx * 2.0, sy * 1.55, z) for sx in (-1, 1) for sy in (-1, 1) for z in (12.9, 13.8)])
                jar((0, 0, 13.7), 1.25, (0, 0, 0.3), 'pias', seed=4)
            scyl(0, 0, 2.4, -0.5, 14.0 if whole else 8.0)
    # the broken one's upper half beside it, its jar rolled off
    with place((27.0, -58.5, 1.1), rz=0.5, rx=0.08):
        hull('pias2', [(px, sy * 1.6, z) for px in (-3.1, 2.4) for sy in (-1, 1) for z in (-1.5, 1.1)] + [(3.4, -0.6, -0.8), (3.2, 0.8, 0.6)])
        hull('pias_j', [(px, sy * 1.85, z) for px in (-4.0, -3.0) for sy in (-1, 1) for z in (-1.7, 1.35)])
        for k in range(4):
            box('kafel' if k % 2 else 'kafel2', (-2.3, -1.62, -1.0 + k * 0.62), (0.8, 0.2, 0.5))
        sbox(-4.0, 3.2, -1.8, 1.8, -1.6, 1.2)
    jar((24.2, -54.0, 1.0), 1.25, (1.5, 0, 0.8), 'piaskowiec', broken=True, seed=4)


# ---------------------------------------------------------------- the caravan's mud walls, worn into one body
def mudwall(x0, y0, x1, y1, h, seed, gaps=()):
    rr = random.Random(seed)
    L = math.hypot(x1 - x0, y1 - y0)
    n = int(L / 2.2)
    dx, dy = (x1 - x0) / L, (y1 - y0) / L
    runs_, i = [], 0
    while i < n:
        if i in gaps:
            i += 1
            continue
        j = i
        while j + 1 < n and j + 1 not in gaps:
            j += 1
        runs_.append((i, j + 1))
        i = j + 1
    for a, b_ in runs_:
        hs = [h * (0.78 + 0.2 * math.sin(k * 1.7 + seed) + rr.uniform(-0.12, 0.08)) for k in range(a, b_ + 1)]
        hs[0] *= 0.55
        hs[-1] *= 0.6

        def at(k, o, z):
            t = L * k / n
            return Vector((x0 + dx * t - dy * o, y0 + dy * t + dx * o, z))
        rings = []
        for k in range(a, b_ + 1):
            z = hs[k - a]
            rings.append([at(k, -0.95, -0.4), at(k, 0.95, -0.4), at(k, 0.85, z * 0.5), at(k, 0.5, z), at(k, -0.5, z), at(k, -0.85, z * 0.5)])
        shell(rings, lambda i, j: 'cegla2' if j in (1, 5) else 'cegla')
        # courses of brick laid bare where the mud fell off, on both faces
        for k in range(a, b_):
            if rr.random() < 0.7:
                continue
            for o in (-1, 1):
                for q in range(2):
                    z = 0.55 + q * 0.6
                    if z > min(hs[k - a], hs[k - a + 1]) * 0.5:
                        continue
                    f = 0.95 - 0.1 * z / (hs[k - a] * 0.5)
                    p, r = at(k + 0.15 + q * 0.2, o * f, z), at(k + 0.7 + q * 0.2, o * f, z)
                    beam('cegla2' if q else 'pias_c', p, r, 0.2, 0.42)
        for e, k in ((-1, a), (1, b_)):
            if rr.random() < 0.8:
                p = at(k + e * 0.5, rr.uniform(-1.2, 1.2), 0.25)
                box('cegla', p, (1.2, 0.8, 0.7), (0.2, 0.1, rr.uniform(0, 3)))


def stones():
    """A few of the wastes' dark stones, half in the ground, off the open floors."""
    global G
    G = 'skaly'
    for k, (x, y, s) in enumerate(((-62.0, 14.0, 2.6), (-64.0, 18.0, 1.6), (-14.0, -60.0, 1.8), (54.0, 20.0, 2.4), (57.5, 17.0, 1.4), (47.0, 41.0, 2.2),
                                   (-35.0, -47.0, 1.5), (-20.0, 60.0, 2.0))):
        z = dune(x, y)
        rock('bazalt2' if k % 2 else 'bazalt', (x, y, z + s * 0.2), (s * 1.3, s, s * 0.9), 1000 + k, 11, flat=0.4)
        scyl(x, y, s * 0.95, z - 0.5, z + s * 0.9)


def caravan_solids():
    for (x, y, rz) in ((33.5, -27.0, 0.55), (28.0, -41.0, -0.3), (55.0, -22.0, 1.75)):
        with place((x, y, 0), rz=rz):
            sbox(-3.4, 3.4, -1.7, 1.7, 0.0, 2.6)
    scyl(31.0, 3.0, 3.3, 0.0, 2.6)


def pack_ox():
    """The caravan's pack beast fallen with its load (v01's, its ribs bent)."""
    global G
    G = 'kosci'
    with place((25.5, -33.0, 0), rz=-0.9):
        for i in range(8):
            hull('kosc' if i % 2 else 'kosc2', [(-3 + i * 0.8 + dx * 0.33, dy * 0.28, 0.6 + dz * 0.26) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)] + [(-3.1 + i * 0.8, 0, 1.3)])
        for i in range(1, 6):
            for sy in (-1, 1):
                x = -3 + i * 0.8
                tube('kosc', [(x, 0, 0.6), (x + 0.1, sy * 1.1, 1.1), (x + 0.2, sy * 1.6, 0.6), (x + 0.25, sy * 1.4, -0.1)], [0.17, 0.16, 0.13, 0.07], 4)
        skull((4.2, 0.2, 0.0), 0.8, 1.7, False, 60)


def build_scene():
    pond()
    rim()
    terraces()
    colossus()
    pack()
    beast()
    palms()
    well()
    caravan()
    pack_ox()
    way()
    stones()
    caravan_solids()


def unseen():
    """Faces nobody can see: wholly under the ground (in the basin: under its bed), or an underside lying on it."""
    n = 0
    for g in BM.values():
        for b in g.values():
            b.normal_update()
            gone = []
            for f in b.faces:
                P = [v.co for v in f.verts]
                c = sum(P, Vector()) / len(P)
                e = math.hypot((c.x - PX) / (ERX + 1.5), (c.y - PY) / (ERY + 1.5))
                flat = f.normal.z < -0.95
                low = -2.36 if e < 1 else dune(c.x, c.y) - 0.22
                if all(p.z < low + 0.02 for p in P) or (e < 1 and f.normal.z < -0.95 and c.z < -2.0 and all(p.z < -2.3 for p in P)):
                    gone.append(f)
                elif e >= 1 and flat and c.z < dune(c.x, c.y) + 0.06:
                    gone.append(f)
            n += len(gone)
            bmesh.ops.delete(b, geom=gone, context='FACES')
    print('UNSEEN', n)


def main():
    global G
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    unseen()
    sc = bpy.context.scene
    model = bpy.data.collections.new('martwa_oaza')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)], 'SOLIDS', len(SOLIDS))
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True, export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))


main()
