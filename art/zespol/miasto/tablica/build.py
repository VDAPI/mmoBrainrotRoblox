"""miasto.tablica v3: "Tablica pod Porozem", the market contract board and Huntmaster Dalibor's place.

A roofed notice board on a low stone terrace (three steps up from the market): two posts, a plank panel full of
pinned contract notes (a big contract with a red wax seal in the middle), a steep wooden-shingle roof with crossed
bargeboards, two iron lanterns hanging from the front corners (the two PointLights), and over the ridge a huge moose
antler rack on a carved shield, so the board reads from far away as antlers against the sky. Beside it, one step
lower on the market, Dalibor's place: a chopping stump with a hatchet, split logs and firewood under a lean-to, and a
barrel with arrows. v3: the tall rack with hanging hides is gone (it hid the Huntmaster from behind and read as
gallows); instead two low leaning frames on skids with a hide laced tight into each (nothing hangs), and a log with
folded hides and the hunting horn lying on top, all left of x = -15.9, so Dalibor is open from the front and the back.
The market falls gently to the front and to Dalibor's side; behind the terrace the ground climbs ~7 studs into a
grassy bank with rocks.

1 stud = 1 Blender unit, Z up in Blender. Front (notes) faces +Y in Blender = -Z in glTF/Roblox, like the slot
city_questboard_01 (docs/wyglad/BLENDER-MAPA.md). Origin: board axis, z = 0 at the cobbles at the foot of the steps.
Dalibor's feet: DALIBOR (Blender x, y), height gfun. One mesh per Roblox material: `<part>__<RobloxMaterial>`.

python3 art/zespol/miasto/tablica/build.py [--no-render] [--shots 1,2,3] [--samples 12] [--res 900x600]
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v03'
argv = sys.argv[1:]
RENDER = '--no-render' not in argv
SHOTS = [1, 2, 3]
SAMPLES = 12
RES = (900, 600)
if '--shots' in argv:
    SHOTS = [int(s) for s in argv[argv.index('--shots') + 1].split(',')]
if '--samples' in argv:
    SAMPLES = int(argv[argv.index('--samples') + 1])
if '--res' in argv:
    RES = tuple(int(v) for v in argv[argv.index('--res') + 1].split('x'))
OUT = argv[argv.index('--out') + 1] if '--out' in argv else VER

# ------------------------------------------------------------------------------------------------------- materials
# name: (hex sRGB, roughness, metallic, emission strength, Roblox material). Palette: docs/wyglad/STYL.md.
MATS = {
    'fuga': ('#45433F', 0.97, 0.0, 0, 'Slate'),
    'kamien': ('#8E8C88', 0.92, 0.0, 0, 'Slate'),
    'kamien_ciemny': ('#5E5C59', 0.94, 0.0, 0, 'Slate'),
    'kamien_jasny': ('#A7A49D', 0.9, 0.0, 0, 'Slate'),
    'plyty': ('#76736E', 0.92, 0.0, 0, 'Slate'),
    'plyty_jasne': ('#8C8982', 0.9, 0.0, 0, 'Slate'),
    'drewno': ('#3B2A1F', 0.88, 0.0, 0, 'Wood'),
    'drewno_stare': ('#2A1E16', 0.92, 0.0, 0, 'Wood'),  # weathered, darker post feet and beam ends
    'deski': ('#2E2017', 0.9, 0.0, 0, 'WoodPlanks'),
    'deski_jasne': ('#4A3526', 0.88, 0.0, 0, 'WoodPlanks'),
    'gont_jasny': ('#8C6C56', 0.9, 0.0, 0, 'WoodPlanks'),  # v2: third, sun-bleached shingle tone
    'gont': ('#5C473D', 0.9, 0.0, 0, 'WoodPlanks'),  # wooden shingles: second roof colour of STYL
    'gont_listwy': ('#3A2D28', 0.92, 0.0, 0, 'WoodPlanks'),  # shingle courses: roof x0.72
    'gont_okap': ('#201715', 0.94, 0.0, 0, 'WoodPlanks'),  # v2: eave course and fascia, two tones darker
    'gont_mech': ('#3B4A33', 1.0, 0.0, 0, 'Grass'),  # moss on the lowest shingles
    'pien': ('#8A6A4A', 0.85, 0.0, 0, 'Wood'),  # cut face of the chopping stump and split logs
    'metal': ('#1E1E22', 0.55, 0.6, 0, 'SmoothPlastic'),
    'stal': ('#6E7178', 0.4, 0.8, 0, 'Metal'),
    'papier': ('#E6DAC0', 0.95, 0.0, 0, 'SmoothPlastic'),
    'papier_stary': ('#D2C098', 0.95, 0.0, 0, 'SmoothPlastic'),
    'tusz': ('#4A3E30', 0.9, 0.0, 0, 'SmoothPlastic'),
    'pinezka': ('#8A2A22', 0.6, 0.0, 0, 'SmoothPlastic'),  # pins (small red accent)
    'pieczec': ('#B3322A', 0.45, 0.0, 0, 'SmoothPlastic'),  # v2: the big contract's red wax seal and ribbon
    'zloto': ('#C9A050', 0.45, 0.8, 0, 'SmoothPlastic'),
    'kosc': ('#CDBFA3', 0.72, 0.0, 0, 'SmoothPlastic'),  # antler palms, tines and the moose head
    'kosc_ciemna': ('#8C7A5E', 0.85, 0.0, 0, 'SmoothPlastic'),  # antler burrs and beams (antler base tone)
    'skora': ('#6B4A33', 0.95, 0.0, 0, 'Fabric'),
    'skora_szara': ('#8A847C', 0.97, 0.0, 0, 'Fabric'),  # wolf pelt
    'skora_jasna': ('#B39A74', 0.95, 0.0, 0, 'Fabric'),  # deer hide, flesh side out
    'skora_brzeg': ('#3F2B1D', 0.97, 0.0, 0, 'Fabric'),  # v2: darker rim of the brown hide
    'skora_szara_brzeg': ('#5A554F', 0.98, 0.0, 0, 'Fabric'),  # v2: darker rim of the wolf pelt
    'skora_jasna_brzeg': ('#7E6748', 0.97, 0.0, 0, 'Fabric'),  # v2: darker rim of the deer hide
    'rog': ('#C9B48A', 0.6, 0.0, 0, 'SmoothPlastic'),  # hunting horn
    'lina': ('#7A6E58', 0.97, 0.0, 0, 'Fabric'),
    'okna': ('#FFB35C', 0.6, 0.0, 3.0, 'Neon'),
    'mech': ('#3F5B33', 1.0, 0.0, 0, 'Grass'),
    'trawa': ('#557A45', 1.0, 0.0, 0, 'Grass'),
    'ziemia': ('#5F5242', 1.0, 0.0, 0, 'Ground'),
    'skala': ('#5C6168', 0.95, 0.0, 0, 'Rock'),
    'skala_ciemna': ('#4E545B', 0.95, 0.0, 0, 'Basalt'),
}
MAT_IDX = {n: i for i, n in enumerate(MATS)}

bm = bmesh.new()


def _faces_of(verts):
    return {f for v in verts for f in v.link_faces}


def _paint(verts, mat, smooth=False):
    i = MAT_IDX[mat]
    for f in _faces_of(verts):
        f.material_index = i
        f.smooth = smooth
    return verts


def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def R(deg, axis):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def S(x, y, z):
    m = Matrix.Identity(4)
    m[0][0], m[1][1], m[2][2] = x, y, z
    return m


I4 = Matrix.Identity(4)


def box(c, s, mat, M=I4, rot=None):
    m = M @ T(*c)
    if rot:
        for deg, ax in (rot if isinstance(rot[0], tuple) else [rot]):
            m = m @ R(deg, ax)
    m = m @ S(*s)
    vs = bmesh.ops.create_cube(bm, size=1.0, matrix=m)['verts']
    return _paint(vs, mat)


def cbox(c, s, mat, ch=0.1, M=I4, rot=0.0):
    """Box with chamfered edges (a dressed ashlar stone)."""
    m = M @ T(*c) @ R(rot, 'Z') @ S(*s)
    g = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    vs = g['verts']
    es = list({e for v in vs for e in v.link_edges})
    fs = list({f for v in vs for f in v.link_faces})
    for f in fs:
        f.material_index = MAT_IDX[mat]
        f.smooth = False
    res = bmesh.ops.bevel(bm, geom=vs + es, offset=ch, segments=1, affect='EDGES', profile=0.5)
    for f in res['faces']:
        f.material_index = MAT_IDX[mat]
        f.smooth = False
    return res['verts']


def block(M, u0, u1, z0, z1, y0, y1, mat, back=False, bottom=True, sides=True, top=True):
    """Axis box in frame M (x along the wall, y outwards, z up) without the back face (y0) unless asked.
    sides=False keeps only the front and the top (wall blocks: the 0.2 joints show the mortar behind)."""
    p = [M @ Vector(v) for v in ((u0, y0, z0), (u1, y0, z0), (u1, y1, z0), (u0, y1, z0),
                                 (u0, y0, z1), (u1, y0, z1), (u1, y1, z1), (u0, y1, z1))]
    v = [bm.verts.new(q) for q in p]
    fs = [(v[3], v[2], v[6], v[7])]
    if top:
        fs.append((v[4], v[7], v[6], v[5]))
    if sides:
        fs += [(v[0], v[3], v[7], v[4]), (v[2], v[1], v[5], v[6])]
    if bottom:
        fs.append((v[0], v[1], v[2], v[3]))
    if back:
        fs.append((v[1], v[0], v[4], v[5]))
    for f in fs:
        bm.faces.new(f)
    return _paint(v, mat)


def cyl(c, r1, r2, h, mat, seg=12, M=I4, smooth=False, rot=None):
    m = M @ T(*c)
    if rot:
        m = m @ R(*rot)
    m = m @ T(0, 0, h / 2)
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h,
                               matrix=m)['verts']
    return _paint(vs, mat, smooth)


def limb(a, b, r1, r2, mat, seg=8, M=I4, smooth=True, twist=0.0):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    m = M @ T(*((a + b) / 2)) @ q @ R(twist, 'Z')
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                               depth=d.length, matrix=m)['verts']
    return _paint(vs, mat, smooth)


def ball(c, r, mat, M=I4, sc=(1, 1, 1), u=10, v=6, smooth=True):
    m = M @ T(*c) @ S(*sc)
    vs = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=m)['verts']
    return _paint(vs, mat, smooth)


def rock(c, r, mat, sc=(1, 1, 1), seed=0, sub=1):
    """Faceted boulder: icosphere with jittered vertices."""
    rr = random.Random(seed)
    m = T(*c) @ R(rr.uniform(0, 360), 'Z') @ S(*sc)
    vs = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=m)['verts']
    for v in vs:
        v.co += Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.6, 0.6))) * r * 0.18
    return _paint(vs, mat)


def prism(pts, depth, mat, M=I4, y0=None, smooth=False, back=True, sides=True):
    """2D outline `pts` in local XZ extruded along local Y (centred on y=0, or from y0 to y0+depth)."""
    ya = -depth / 2 if y0 is None else y0
    yb = ya + depth
    fa = [bm.verts.new(M @ Vector((x, ya, z))) for x, z in pts]
    fb = [bm.verts.new(M @ Vector((x, yb, z))) for x, z in pts]
    if back:
        bm.faces.new(fa)
    bm.faces.new(list(reversed(fb)))
    n = len(pts)
    for i in range(n if sides else 0):
        j = (i + 1) % n
        bm.faces.new((fa[i], fb[i], fb[j], fa[j]))
    if not sides and not back:
        for v in fa:
            bm.verts.remove(v)
        fa = []
    return _paint(fa + fb, mat, smooth)


def arch_pts(w, spring, ring, seg=8):
    ri, ro = w / 2, w / 2 + ring
    pts = [(-ro, 0.0)]
    pts += [(ro * math.cos(math.pi - math.pi * k / seg), spring + ro * math.sin(math.pi - math.pi * k / seg))
            for k in range(seg + 1)]
    pts += [(ro, 0.0), (ri, 0.0)]
    pts += [(ri * math.cos(math.pi * k / seg), spring + ri * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
    pts += [(-ri, 0.0)]
    return pts


def opening_pts(w, spring, seg=8):
    r = w / 2
    return [(r, 0.0)] + [(r * math.cos(math.pi * k / seg), spring + r * math.sin(math.pi * k / seg))
                         for k in range(seg + 1)] + [(-r, 0.0)]


def sheet(P, nu, nv, th, mat, smooth=True):
    """Closed cloth slab: P(u, v) -> Vector on the front surface, thickness `th` towards the back normal."""
    eps = 1e-3
    front, back = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            p = P(u, v)
            du = P(min(u + eps, 1), v) - P(max(u - eps, 0), v)
            dv = P(u, min(v + eps, 1)) - P(u, max(v - eps, 0))
            n = du.cross(dv).normalized()
            front.append(bm.verts.new(p))
            back.append(bm.verts.new(p + n * th))
    idx = lambda i, j: j * (nu + 1) + i
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            bm.faces.new((front[a], front[b], front[c], front[d]))
            bm.faces.new((back[d], back[c], back[b], back[a]))
    rim = [idx(i, 0) for i in range(nu)] + [idx(nu, j) for j in range(nv)] + \
          [idx(i, nv) for i in range(nu, 0, -1)] + [idx(0, j) for j in range(nv, 0, -1)]
    for k in range(len(rim)):
        a, b = rim[k], rim[(k + 1) % len(rim)]
        bm.faces.new((front[a], back[a], back[b], front[b]))
    return _paint(front + back, mat, smooth)


def frame(origin, t, n):
    """Facade frame: local x along the wall (t), local y outwards (n), z up; origin on the wall surface."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    m = Matrix.Identity(4)
    for r in range(3):
        m[r][0], m[r][1], m[r][2], m[r][3] = t[r], n[r], (0, 0, 1)[r], origin[r]
    return m


# ------------------------------------------------------------------------------------------------------ masonry

GAP = 0.2


def ashlar(M, L, z0, z1, holes=(), extent=None, size=(3.2, 1.7), seed=0, depth=0.22, light=0.2, dark=0.25,
           quoins=True, moss=0.12, keep=1.0, tops=True):
    """Coursed blocks in three stone tones over the mortar-coloured wall, clipped around `holes` (u0, u1, z0, z1)
    and to `extent(z) -> (a, b)` (gables). Lower courses darker, quoins at the wall ends, moss at the foot."""
    r = random.Random(seed)
    qa, qb = (quoins, quoins) if isinstance(quoins, bool) else quoins
    z = z0
    course = 0
    while z < z1 - 0.35:
        ch = size[1] * r.uniform(0.85, 1.15)
        if z1 - (z + ch) < 0.7:
            ch = z1 - z
        za, zb = z, z + ch
        a, b = (0.0, L) if extent is None else extent(zb)
        if b - a < 0.9:
            break
        free = [(a, b)]
        for (h0, h1, hz0, hz1) in holes:
            if hz0 < zb - 0.05 and hz1 > za + 0.05:
                nxt = []
                for (s0, s1) in free:
                    if h1 <= s0 or h0 >= s1:
                        nxt.append((s0, s1))
                        continue
                    if h0 - s0 > 0.5:
                        nxt.append((s0, h0))
                    if s1 - h1 > 0.5:
                        nxt.append((h1, s1))
                free = nxt
        low = z < z0 + 2.2
        for (s0, s1) in free:
            u = s0
            first = True
            while u < s1 - 0.3:
                bl = size[0] * r.uniform(0.65, 1.3)
                if first and course % 2:
                    bl *= 0.55
                first = False
                e = min(u + bl, s1)
                if s1 - e < 0.9:
                    e = s1
                corner = extent is None and ((qa and u < 0.01) or (qb and e > L - 0.01))
                if not corner and r.random() > keep:
                    u = e
                    continue
                if corner:
                    mat = 'kamien_jasny' if course % 2 == 0 else 'kamien'
                    d = depth + 0.12
                else:
                    q = r.random()
                    pd = dark + (0.3 if low else 0.0)
                    mat = 'kamien_ciemny' if q < pd else ('kamien_jasny' if q < pd + light else 'kamien')
                    d = depth * r.uniform(0.6, 1.25)
                block(M, u + GAP / 2, e - GAP / 2, za + GAP / 2, zb - GAP / 2, 0.0, d, mat, bottom=False,
                      sides=corner, top=tops or corner)
                if low and course == 0 and r.random() < moss:
                    block(M, u + GAP / 2 + 0.2, e - GAP / 2 - r.uniform(0.2, 1.0), za + GAP / 2, za + 0.55, d,
                          d + 0.08, 'mech', bottom=False)
                u = e
        z = zb
        course += 1



def flame_drop(c, r, h, mat, M=I4, lean=(0.0, 0.0), u=7, v=5):
    """Soft teardrop: round belly, rounded tip leaning a little (flame tongue / cloth weight)."""
    vs = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0, matrix=I4)['verts']
    for q in vs:
        x, y, z = q.co
        t = (z + 1.0) / 2.0
        k = 1.0 - 0.72 * max(0.0, z) ** 1.3
        q.co = M @ Vector((c[0] + x * r * k + lean[0] * t * t, c[1] + y * r * k + lean[1] * t * t, c[2] + t * h))
    return _paint(vs, mat, smooth=True)





# ------------------------------------------------------------------------------------------------------ layout
# Blender frame: x along the board (front reader's right is -x), +y = front (towards the market), z up.
TZ = 1.5  # terrace top (three low steps above the cobbles at the foot of the steps)
X0, X1 = -5.6, 5.6  # terrace sides
Y0, Y1 = -3.6, 2.2  # terrace back / front edge
SW = 2.1  # half width of the steps
NST, DEP = 3, 0.9
BY = -0.6  # board plane (front face of the planks)
PX = 4.0  # posts at x = +-PX
BZ0, BZ1 = TZ + 2.0, TZ + 6.9  # board panel bottom / top
EAVE, RIDGE = TZ + 8.2, TZ + 10.6  # roof eave / ridge
RY0, RY1 = -3.1, 2.4  # roof back / front eave line
RX = 5.4  # roof half length (gable overhang)
DALIBOR = (-12.0, 4.0)  # Huntmaster's feet (Blender x, y); ground height from gfun
LIGHTS = []  # (x, y, z, energy) of the two PointLights


def _ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def gfun(x, y):
    """Market falls gently towards the front (+y) and to the left (-x, Dalibor's side, ~0.5 lower); behind the
    terrace the ground climbs ~7 studs into a grassy bank with rocks (the edge of the upper street)."""
    z = -0.09 * max(0.0, y - 2.5) + 0.04 * x
    z += 7.5 * _ss(-3.0, -17.0, y) * (0.85 + 0.15 * math.sin(x * 0.2))
    off = _ss(-3.5, -7.0, y)
    z += off * (0.6 * math.sin(x * 0.23 + 0.4) * math.cos(y * 0.2) + 0.3 * math.sin(x * 0.5 + y * 0.37))
    return z


def inside(x, y, m=0.0):
    return (X0 - m < x < X1 + m and Y0 - m < y < Y1 + m) or (abs(x) < SW + 1.4 + m and Y1 - 1 < y < Y1 + NST * DEP + 0.5 + m)


def retain(o, t, n, L, ztop, seed, seg=5.0, size=(2.4, 1.2), quo=(True, True), coping=True):
    """Retaining wall stepping with the ground: dark footing per segment, coursed blocks above, coping stones."""
    o, t, n = Vector((o[0], o[1], 0.0)), Vector(t).normalized(), Vector(n).normalized()
    M = frame(o, t, n)
    nseg = max(1, round(L / seg))
    for i in range(nseg):
        u0, u1 = L * i / nseg, L * (i + 1) / nseg
        gs = [gfun(*(o + t * (u0 + (u1 - u0) * k / 4) + n * 1.0).xy) for k in range(5)]
        ghi, glo = max(gs), min(gs)
        zb = min(ghi + 0.35, ztop - 0.9)
        block(M, u0 - (0.3 if i == 0 else 0.0), u1 + (0.3 if i == nseg - 1 else 0.0), glo - 0.8, zb, 0.0, 0.6,
              'kamien_ciemny', bottom=False)
        if ztop - 0.32 - zb > 0.45:
            ashlar(frame(o + t * u0, t, n), u1 - u0, zb, ztop - 0.32, size=size, seed=seed * 31 + i, light=0.18,
                   dark=0.3, quoins=(i == 0 and quo[0], i == nseg - 1 and quo[1]), moss=0.4)
    if coping:
        r = random.Random(seed)
        u = -0.3
        while u < L + 0.3 - 0.4:
            e = min(L + 0.3, u + r.uniform(1.7, 2.7))
            block(M, u + 0.05, e - 0.05, ztop - 0.34 + r.uniform(-0.03, 0.03), ztop + r.uniform(-0.02, 0.04), -0.12,
                  0.4, r.choice(('kamien', 'kamien_ciemny', 'kamien')))
            u = e


def terrace():
    box((0, (Y0 + Y1) / 2, TZ - 0.3), (X1 - X0 - 0.1, Y1 - Y0 - 0.1, 0.6), 'fuga')
    retain((X0, Y1), (1, 0, 0), (0, 1, 0), -X0 - SW - 1.2, TZ, 1, quo=(True, False))
    retain((SW + 1.2, Y1), (1, 0, 0), (0, 1, 0), X1 - SW - 1.2, TZ, 2, quo=(False, True))
    retain((X0, Y0), (0, 1, 0), (-1, 0, 0), Y1 - Y0, TZ, 3)
    retain((X1, Y1), (0, -1, 0), (1, 0, 0), Y1 - Y0, TZ, 4)
    # back: the bank is higher than the terrace there; a low dark kerb holds the earth
    box((0, Y0 - 0.25, TZ + 0.15), (X1 - X0 + 0.4, 0.5, 0.6), 'kamien_ciemny')
    # flagstones in irregular rows, darker edge stones, a worn lighter path from the steps to the board
    r = random.Random(5)
    y = Y0 + 0.12
    while y < Y1 - 0.3:
        yb = min(Y1 - 0.12, y + r.uniform(1.6, 2.3))
        if Y1 - 0.12 - yb < 0.9:
            yb = Y1 - 0.12
        x = X0 + 0.12
        while x < X1 - 0.3:
            xb = min(X1 - 0.12, x + r.uniform(1.7, 2.8))
            if X1 - 0.12 - xb < 0.9:
                xb = X1 - 0.12
            cx = (x + xb) / 2
            q = r.random()
            mat = 'plyty' if q < 0.5 else ('plyty_jasne' if q < 0.8 else 'kamien_ciemny')
            if abs(cx) < 2.0 and q < 0.75:
                mat = 'plyty_jasne'
            if (x < X0 + 0.8 or xb > X1 - 0.8) and q < 0.6:
                mat = 'kamien_ciemny'
            block(I4, x + 0.07, xb - 0.07, TZ - 0.05, TZ + 0.08 + r.uniform(-0.03, 0.03), y + 0.07, yb - 0.07, mat,
                  bottom=False)
            x = xb
        y = yb


def steps():
    zs = [TZ - 0.5 * (k + 1) for k in range(NST)]  # 1.0, 0.5, 0.0
    for k, zt in enumerate(zs):
        ya, yb = Y1 + k * DEP, Y1 + (k + 1) * DEP
        box((0, (ya + yb) / 2, (zt - 1.5) / 2), (2 * SW, yb - ya, zt + 1.5), 'fuga')
        r = random.Random(40 + k)
        u = -SW
        while u < SW - 0.3:
            e = min(SW, u + r.uniform(1.2, 2.0))
            if SW - e < 0.7:
                e = SW
            block(I4, u + 0.05, e - 0.05, zt - 0.18, zt + 0.07, ya + 0.02, yb - 0.05,
                  'kamien' if (k + int(u * 3)) % 3 == 0 else 'plyty', bottom=False)
            if r.random() < 0.6:  # worn, darker nosing
                block(I4, u + 0.25, e - 0.25, zt + 0.07, zt + 0.11, yb - 0.35, yb - 0.05, 'kamien_ciemny', bottom=False)
            u = e
    yb = Y1 + NST * DEP
    for s in (-1, 1):  # cheek walls stepping down to chamfered newels
        x = s * (SW + 0.6)
        pts = [(Y1 - 0.3, gfun(x, Y1) - 0.8), (Y1 - 0.3, TZ + 0.55), (Y1 + 0.5, TZ + 0.55), (yb - 0.9, 0.9),
               (yb, 0.9), (yb, gfun(x, yb) - 0.8)]
        prism(pts, 1.2, 'kamien_ciemny', T(x, 0, 0) @ R(90, 'Z'))
        box((x, (Y1 + 0.5 + yb - 0.9) / 2, (TZ + 0.55 + 0.9) / 2 + 0.12), (1.45, 0.3, 0.3), 'kamien',
            rot=(math.degrees(math.atan2(TZ + 0.55 - 0.9, yb - 0.9 - Y1 - 0.5)), 'X'))
        cbox((x, yb - 0.45, 0.55), (1.5, 1.5, 1.3), 'kamien', ch=0.12, rot=s * 3)
        cbox((x, yb - 0.45, 1.3), (1.75, 1.75, 0.25), 'kamien_ciemny', ch=0.08)


# ------------------------------------------------------------------------------------------------------ board

def post(x, y, z0, z1, w=0.75):
    cbox((x, y, z0 + 0.35), (w + 0.35, w + 0.35, 0.7), 'kamien_ciemny', ch=0.1)  # stone footing
    cbox((x, y, z0 + 0.7 + 0.5), (w, w, 1.0), 'drewno_stare', ch=0.08)  # weathered, darker foot
    cbox((x, y, (z0 + 1.7 + z1) / 2), (w, w, z1 - z0 - 1.7), 'drewno', ch=0.09)
    box((x, y, z0 + 1.7), (w + 0.1, w + 0.1, 0.18), 'metal')  # iron band over the joint


def board():
    # posts and the beams that carry the panel
    for s in (-1, 1):
        post(s * PX, BY - 0.35, TZ, EAVE + 0.3)
    yb = BY - 0.35
    box((0, yb, BZ1 + 0.3), (2 * PX + 1.4, 0.7, 0.55), 'drewno')  # top beam (ends stick out)
    for s in (-1, 1):
        box((s * (PX + 0.95), yb, BZ1 + 0.3), (0.3, 0.72, 0.58), 'drewno_stare')  # darker end grain
    box((0, yb, BZ0 - 0.25), (2 * PX + 0.9, 0.65, 0.5), 'drewno')  # bottom beam
    box((0, BY + 0.15, BZ0 - 0.05), (2 * PX - 0.9, 0.55, 0.12), 'deski_jasne')  # narrow ledge for paste and nails
    # vertical planks, slightly uneven tops and alternating tones (aged wood, no ruler lines)
    r = random.Random(8)
    n = 7
    w = (2 * PX - 0.75) / n
    for i in range(n):
        x = -PX + 0.375 + w * (i + 0.5)
        dz = r.uniform(-0.08, 0.08)
        box((x, BY - 0.2, (BZ0 + BZ1) / 2 + dz), (w - 0.07, 0.36, BZ1 - BZ0 + 0.2), 'deski' if i % 2 else 'deski_jasne',
            rot=(r.uniform(-0.6, 0.6), 'Y'))
    box((0, BY - 0.42, (BZ0 + BZ1) / 2), (2 * PX - 0.7, 0.1, BZ1 - BZ0), 'fuga')  # shadow gap behind the planks
    for z in (BZ0 + 0.7, BZ1 - 0.7):  # back battens
        box((0, BY - 0.62, z), (2 * PX - 0.8, 0.22, 0.45), 'drewno')
    # braces from the posts under the roof plate
    for s in (-1, 1):
        limb((s * PX, yb, BZ1 + 1.2), (s * (PX - 1.4), yb, EAVE - 0.05), 0.16, 0.16, 'drewno', seg=4, smooth=False)
        limb((s * PX, yb, BZ1 + 1.2), (s * (PX + 1.2), yb, EAVE - 0.05), 0.16, 0.16, 'drewno', seg=4, smooth=False)
    # roof plates front and back
    for y in (RY1 - 0.9, RY0 + 0.9):
        box((0, y, EAVE - 0.05), (2 * RX - 0.6, 0.4, 0.4), 'drewno')
    for s in (-1, 1):  # tie beams posts -> front plate
        limb((s * PX, yb, EAVE - 0.05), (s * PX, RY1 - 0.9, EAVE - 0.05), 0.2, 0.2, 'drewno', seg=4, smooth=False)
        limb((s * PX, yb, EAVE - 0.05), (s * PX, RY0 + 0.9, EAVE - 0.05), 0.2, 0.2, 'drewno', seg=4, smooth=False)
        limb((s * PX, yb, EAVE - 1.4), (s * PX, RY1 - 1.05, EAVE - 0.1), 0.12, 0.12, 'drewno', seg=4, smooth=False)
    notes()
    roof()


def notes():
    """Contract notes pinned to the planks: two paper tones, red pins, ink lines on some; a big contract with a seal
    in the middle. Kept inside the panel; only the front has them."""
    r = random.Random(21)
    yf = BY + 0.0
    # big central contract (the one the Huntmaster points at)
    M = T(0.15, yf + 0.03, (BZ0 + BZ1) / 2 + 0.25) @ R(2.5, 'Y')
    box((0, 0, 0), (1.9, 0.05, 2.5), 'papier', M)
    for k in range(5):
        box((-0.1 + (0.2 if k == 0 else 0.0), 0.04, 0.85 - k * 0.32), (1.3 - (0.6 if k == 0 else 0.0) - 0.12 * (k % 2), 0.03, 0.07),
            'tusz', M)
    # red wax seal on a ribbon (v1 had it behind the paper by a transform bug)
    for s, a in ((-1, 14), (1, -10)):
        box((0.45 + s * 0.14, 0.05, -1.12), (0.16, 0.03, 0.55), 'pieczec', M, rot=(a, 'Y'))
    cyl((0, 0, 0), 0.34, 0.3, 0.1, 'pieczec', seg=9, M=M @ T(0.45, 0.03, -0.82) @ R(-90, 'X'))
    cyl((0, 0, 0), 0.17, 0.17, 0.04, 'pinezka', seg=7, M=M @ T(0.45, 0.13, -0.82) @ R(-90, 'X'))
    for s in (-1, 1):
        box((s * 0.75, 0.05, 1.1), (0.14, 0.07, 0.14), 'zloto', M)  # brass tacks
    spots = []
    cols = [-3.0, -2.0, -1.1, 1.4, 2.3, 3.1]
    for c, x in enumerate(cols):
        for k, z in enumerate((BZ1 - 0.9, (BZ0 + BZ1) / 2 - 0.05, BZ0 + 0.9)):
            if r.random() < 0.18:
                continue
            spots.append((x + r.uniform(-0.15, 0.15), z + r.uniform(-0.2, 0.2)))
    spots += [(-0.2, BZ0 + 0.55), (0.9, BZ1 - 0.45), (-0.6, BZ1 - 0.4)]
    for i, (x, z) in enumerate(spots):
        w, h = r.uniform(0.75, 1.0), r.uniform(0.95, 1.25)
        M = T(x, yf + 0.02 + 0.01 * (i % 3), z) @ R(r.uniform(-11, 11), 'Y')
        mat = 'papier' if r.random() < 0.55 else 'papier_stary'
        box((0, 0, 0), (w, 0.04, h), mat, M)
        if r.random() < 0.3:  # a dog-eared, lifted lower corner
            box((w * 0.32, 0.06, -h * 0.4), (w * 0.3, 0.04, h * 0.18), mat, M @ R(-25, 'X'))
        if i % 3 == 0:
            for k in range(2):
                box((-0.05, 0.035, h * 0.18 - k * 0.24), (w * 0.62, 0.03, 0.06), 'tusz', M)
        box((0, 0.05, h / 2 - 0.12), (0.13, 0.07, 0.13), 'pinezka', M)


def shingle_slope(side):
    """One roof slope: a plank deck and overlapping shingle courses with ragged ends, sagging a little in the middle.
    side = +1 front slope, -1 back slope."""
    y_eave = RY1 if side > 0 else RY0
    y_ridge = (RY0 + RY1) / 2 + 0.25 * side
    L = math.hypot(y_eave - y_ridge, EAVE - RIDGE)
    ang = math.degrees(math.atan2(RIDGE - EAVE, abs(y_eave - y_ridge)))
    r = random.Random(60 + side)

    def at(u, v):  # u along x (-RX..RX), v from eave (0) to ridge (1), sag in the middle of the roof
        y = y_eave + (y_ridge - y_eave) * v
        z = EAVE + (RIDGE - EAVE) * v - 0.22 * math.sin(math.pi * (u + RX) / (2 * RX)) * (0.4 + 0.6 * v)
        return Vector((u, y, z))

    # deck
    # (v2: deck lowered; in v1 its top poked through the shingles and the whole roof read as dark planks)
    sheet(lambda a, b: at(-RX + 2 * RX * a, b) + Vector((0, 0, -0.42)), 4, 2, 0.18, 'deski', smooth=False)
    rows = 6
    for k in range(rows):
        v0 = k / rows
        v1 = (k + 1.45) / rows
        u = -RX - 0.1
        while u < RX:
            e = min(RX + 0.1, u + r.uniform(1.3, 2.5))
            dv = r.uniform(-0.025, 0.02)
            q = r.random()
            mat = 'gont_jasny' if q < 0.27 else ('gont' if q < 0.75 else 'gont_listwy')
            if k == 0:  # eave course two tones darker, with moss
                mat = 'gont_mech' if r.random() < 0.3 else 'gont_okap'
            p00, p10 = at(u + 0.04, v0 + dv), at(e - 0.04, v0 + dv)
            p01, p11 = at(u + 0.04, min(1.0, v1)), at(e - 0.04, min(1.0, v1))
            th = 0.14
            vs = [bm.verts.new(p) for p in (p00, p10, p11, p01)]
            vt = [bm.verts.new(p + Vector((0, 0, th)) + Vector((0, side * 0.04, 0))) for p in (p00, p10, p11, p01)]
            fs = [(vt[0], vt[1], vt[2], vt[3]), (vs[0], vs[1], vt[1], vt[0])]
            if e > RX:  # end faces only at the gables (inner ragged joints are hidden under the course above)
                fs.append((vs[1], vs[2], vt[2], vt[1]))
            if u < -RX:
                fs.append((vs[3], vs[0], vt[0], vt[3]))
            for f in fs:
                bm.faces.new(f)
            _paint(vs + vt, mat)
            u = e
    # dark eave fascia board along the drip edge
    pts = [at(-RX - 0.15 + (2 * RX + 0.3) * k / 4, 0.0) + Vector((0, side * 0.08, -0.02)) for k in range(5)]
    for a, b in zip(pts, pts[1:]):
        limb(a, b, 0.17, 0.17, 'gont_okap', seg=4, smooth=False)
    return at


def roof():
    front = shingle_slope(1)
    back = shingle_slope(-1)
    # ridge: a sagging capping log with darker ends
    pts = [front(-RX - 0.3 + (2 * RX + 0.6) * k / 4, 1.0) + Vector((0, 0, 0.18)) for k in range(5)]
    for a, b in zip(pts, pts[1:]):
        limb(a, b, 0.3, 0.3, 'drewno', seg=6, smooth=False)
    # gable ends: plank infill and crossed bargeboards with carved tips (Slavic "rozeta" ends)
    for s in (-1, 1):
        x = s * (RX - 0.55)
        tri = [(RY0 + 0.9, EAVE + 0.1), (RY1 - 0.9, EAVE + 0.1), ((RY0 + RY1) / 2 + 0.1, RIDGE - 0.35)]
        prism(tri, 0.18, 'deski_jasne', T(x, 0, 0) @ R(90, 'Z'))
        for (ye, sd) in ((RY1, 1), (RY0, -1)):
            yr = (RY0 + RY1) / 2 + 0.25 * sd
            a = Vector((s * (RX + 0.05), ye + sd * 0.1, EAVE - 0.1))
            b = Vector((s * (RX + 0.05), yr - sd * 1.1, RIDGE + 0.15 + 1.1 * (RIDGE - EAVE) / abs(ye - yr)))
            d = (b - a)
            M = frame(a, (0, d.y, d.z), (s, 0, 0))
            Ln = d.length
            block(M, 0, Ln, -0.32, 0.32, -0.12, 0.12, 'drewno', back=True)
            # carved tip: a small horse-head-like hook
            box((0, 0, 0), (0.24, 0.6, 0.6), 'drewno_stare', M=frame(b + d.normalized() * 0.15, (0, d.y, d.z), (s, 0, 0)))
    # a carved king post rising above the ridge, carrying the antler shield
    limb((0, (RY0 + RY1) / 2 + 0.2, RIDGE - 0.4), (0, (RY0 + RY1) / 2 + 0.2, RIDGE + 1.0), 0.32, 0.3, 'drewno', seg=6,
         smooth=False)
    antlers()
    for s in (-1, 1):
        lantern(s * (RX - 0.25), RY1 - 0.25)


# ------------------------------------------------------------------------------------------------------ antlers

AY = 0.9  # antler shield plane (a bit in front of the ridge, over the front slope)
AZ = RIDGE + 1.25  # skull centre


def slab(P, nu, nv, tmax, tmin, mat, root_thick=True):
    """Bone slab: P(u, v) is the mid surface; thickness tmax in the middle tapering to tmin at the rim (a bevelled
    edge that catches the light). u = 0 is the root (kept thick when root_thick)."""
    eps = 1e-3
    front, back = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            p = P(u, v)
            du = P(min(u + eps, 1), v) - P(max(u - eps, 0), v)
            dv = P(u, min(v + eps, 1)) - P(u, max(v - eps, 0))
            n = du.cross(dv).normalized()
            ev = math.sin(math.pi * v)
            eu = min(1.0, 3.0 * (1.0 - u)) if root_thick else math.sin(math.pi * u)
            t = tmin + (tmax - tmin) * math.sqrt(max(0.0, min(ev, eu)))
            front.append(bm.verts.new(p - n * t / 2))
            back.append(bm.verts.new(p + n * t / 2))
    idx = lambda i, j: j * (nu + 1) + i
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            bm.faces.new((front[a], front[b], front[c], front[d]))
            bm.faces.new((back[d], back[c], back[b], back[a]))
    rim = [idx(i, 0) for i in range(nu)] + [idx(nu, j) for j in range(nv)] + \
          [idx(i, nv) for i in range(nu, 0, -1)] + [idx(0, j) for j in range(nv, 0, -1)]
    for k in range(len(rim)):
        a, b = rim[k], rim[(k + 1) % len(rim)]
        bm.faces.new((front[a], back[a], back[b], front[b]))
    return _paint(front + back, mat)


def palm(s):
    """One moose antler (v2): a dark knobbly beam out of the burr, a thick bevelled pale palm cupped upward and
    forward, a few uneven tines on the rim and a short brow fork. s = +1 right (+x), -1 left."""
    base = Vector((s * 0.62, AY, AZ + 0.2))
    ball(base, 0.34, 'kosc_ciemna', u=7, v=4, smooth=False)  # burr
    beam_end = Vector((s * 1.75, AY + 0.3, AZ + 0.6))
    limb(base, beam_end, 0.3, 0.36, 'kosc_ciemna', seg=7, smooth=False)
    ball(beam_end, 0.36, 'kosc_ciemna', sc=(1.2, 1.0, 0.9), u=7, v=4, smooth=False)  # where the palm grows out
    # brow fork: short, forward, three blunt tines (pale tips on a dark stem)
    bp = Vector((s * 1.2, AY + 0.3, AZ + 0.5))
    stem = bp + Vector((s * 0.25, 0.8, 0.35))
    limb(bp, stem, 0.2, 0.16, 'kosc_ciemna', seg=5, smooth=False)
    for dx, dy, dz in ((0.35, 0.55, 0.25), (0.05, 0.6, 0.6), (0.45, 0.25, 0.75)):
        limb(stem, stem + Vector((s * dx, dy, dz)), 0.15, 0.03, 'kosc', seg=5, smooth=False)
    L, H = 3.5, 2.3

    def C(u):  # palm root line: out, rising and curling up at the tip
        return Vector((s * (1.75 + L * u), AY + 0.3 + 0.35 * math.sin(math.pi * u), AZ + 0.6 + 1.3 * u + 1.0 * u * u))

    def P(u, v):
        c = C(u)
        wv = H * (0.45 + 0.65 * math.sin(math.pi * min(1.0, u * 0.8 + 0.15)))
        up = Vector((-s * 0.6 * u, 0.05, 1.0)).normalized()  # palms stand up like paddles, not wings
        cup = 0.75 * math.sin(math.pi * v) * (0.35 + 0.65 * u)  # cupped forward (towards the market)
        return c + up * (wv * v) + Vector((0, cup, 0))

    slab(P, 6, 4, 0.42, 0.12, 'kosc')
    # uneven tines on the rim (thick, blunt), longer in the middle of the top edge
    rim = [(0.1, 1.0, 0.6), (0.3, 1.0, 1.2), (0.47, 1.0, 0.75), (0.66, 1.0, 1.35), (0.88, 1.0, 0.9),
           (1.0, 0.62, 1.05), (1.0, 0.25, 0.65)]
    r = random.Random(30 + s)
    for u, v, ln in rim:
        p = P(u, v)
        if v >= 1.0:
            d = Vector((s * (0.1 + 0.5 * u), r.uniform(0.0, 0.3), 1.0))
        else:
            d = Vector((s * 1.0, r.uniform(0.0, 0.25), 0.45))
        tip = p + d.normalized() * ln * r.uniform(0.85, 1.1)
        mid = p + (tip - p) * 0.55 + Vector((0, 0.12, 0.08))
        limb(p, mid, 0.21, 0.13, 'kosc', seg=4, smooth=False, twist=45)
        limb(mid, tip, 0.13, 0.03, 'kosc', seg=4, smooth=False, twist=45)


def antlers():
    # carved shield: a dark wooden hexagon on the king post, an iron band round the edge
    sh = [(-1.2, -1.0), (1.2, -1.0), (1.55, 0.2), (0.9, 1.35), (-0.9, 1.35), (-1.55, 0.2)]
    prism(sh, 0.3, 'deski', T(0, AY - 0.55, AZ - 0.2))
    prism([(x * 1.1, z * 1.1 - 0.02) for x, z in sh], 0.12, 'metal', T(0, AY - 0.75, AZ - 0.2))
    moose_head()
    for s in (-1, 1):
        palm(s)


def moose_head():
    """Rounded moose head, nose down (v2, ~25% smaller than the v1 skull block): domed brow, long muzzle bulging into
    the overhanging moose nose, leaf ears, dark eyes and nostrils."""
    y = AY - 0.1
    ball((0, y + 0.05, AZ + 0.2), 0.5, 'kosc', sc=(1.25, 1.0, 0.85), u=8, v=5, smooth=True)  # brow / crown
    limb((0, y + 0.15, AZ + 0.05), (0, y + 0.35, AZ - 0.95), 0.46, 0.36, 'kosc', seg=8, smooth=True)  # muzzle
    ball((0, y + 0.42, AZ - 1.12), 0.4, 'kosc', sc=(1.1, 1.05, 0.9), u=7, v=5, smooth=True)  # overhanging nose
    for s in (-1, 1):
        box((s * 0.16, y + 0.78, AZ - 1.18), (0.12, 0.08, 0.2), 'metal', rot=(s * 15, 'Y'))  # nostrils
        box((s * 0.42, y + 0.4, AZ + 0.12), (0.16, 0.1, 0.12), 'metal', rot=(s * -20, 'Y'))  # eyes
        # leaf ears pointing out and a little down, behind the burrs
        ear_c = Vector((s * 0.98, y - 0.02, AZ - 0.12))
        ball(ear_c, 0.3, 'kosc_ciemna', M=T(*ear_c) @ R(s * -25, 'Y') @ T(*(-ear_c)), sc=(1.55, 0.35, 0.62), u=6, v=4,
             smooth=False)


# ------------------------------------------------------------------------------------------------------ lanterns

def lantern(x, y):
    """Iron lantern hanging on a short bracket from the front corner of the roof (two of them = the two lights)."""
    top = Vector((x, y, EAVE - 0.05))
    box((x, y - 0.4, EAVE - 0.05), (0.2, 1.0, 0.2), 'metal')  # bracket into the roof plate
    lz = EAVE - 1.7
    for k in range(3):  # chain links
        box((x, y, EAVE - 0.35 - k * 0.32), (0.08 if k % 2 else 0.18, 0.18 if k % 2 else 0.08, 0.3), 'metal')
    cyl((x, y, lz + 0.55), 0.5, 0.1, 0.45, 'metal', seg=6)  # cap
    box((x, y, lz + 1.1), (0.16, 0.16, 0.25), 'metal')
    cyl((x, y, lz - 0.55), 0.42, 0.42, 0.14, 'metal', seg=6)  # base
    cyl((x, y, lz - 0.42), 0.34, 0.34, 0.97, 'okna', seg=6)  # glass
    for k in range(6):
        a = 2 * math.pi * k / 6
        box((x + math.cos(a) * 0.37, y + math.sin(a) * 0.37, lz + 0.07), (0.07, 0.07, 1.0), 'metal')
    LIGHTS.append((x, y, lz + 0.05, 300))


# ------------------------------------------------------------------------------------------------------ Dalibor's place

def stump(x, y):
    z = gfun(x, y)
    cyl((x, y, z - 0.4), 1.15, 1.0, 1.95, 'drewno_stare', seg=9)
    cyl((x, y, z + 1.52), 0.98, 0.98, 0.06, 'pien', seg=9)  # pale cut top
    cyl((x, y, z + 1.56), 0.55, 0.55, 0.03, 'deski_jasne', seg=7)  # inner rings
    r = random.Random(3)
    for k in range(5):  # roots
        a = 2 * math.pi * k / 5 + r.uniform(-0.3, 0.3)
        limb((x + math.cos(a) * 0.8, y + math.sin(a) * 0.8, z + 0.5),
             (x + math.cos(a) * 1.75, y + math.sin(a) * 1.75, z - 0.25), 0.32, 0.12, 'drewno_stare', seg=4, smooth=False)
    # hatchet driven into the top at an angle
    M = T(x + 0.15, y + 0.1, z + 1.55) @ R(35, 'Z') @ R(-28, 'X')
    limb((0, 0, 0.1), (0, 0, 2.3), 0.09, 0.075, 'drewno', seg=5, M=M, smooth=False)
    box((0, 0, 2.22), (0.12, 0.12, 0.25), 'skora', M)
    prism([(-0.15, -0.05), (0.2, -0.05), (0.75, -0.42), (0.85, 0.15), (0.45, 0.35), (-0.15, 0.25)], 0.14, 'stal',
          M @ T(0, 0, 0.35) @ R(90, 'Y'))
    # split logs around it and a basket-free pile of chips (pale chunks)
    for k, (dx, dy, rot) in enumerate(((1.6, 0.6, 20), (1.3, -0.9, -50), (-1.5, 1.1, 75))):
        px, py = x + dx, y + dy
        zz = gfun(px, py)
        M2 = T(px, py, zz + 0.28) @ R(rot, 'Z') @ R(90, 'Y')
        prism([(0.0, 0.3), (0.3, -0.2), (-0.3, -0.2)], 1.5, 'pien' if k % 2 else 'drewno', M2 @ R(90, 'X'))
    for k in range(3):
        px, py = x + r.uniform(-1.8, 1.8), y + r.uniform(0.9, 2.0)
        box((px, py, gfun(px, py) + 0.05), (0.35, 0.18, 0.08), 'pien', rot=(r.uniform(0, 180), 'Z'))


def log_stack(x0, y, z0, n_rows=3):
    """Firewood stacked against the terrace wall, under a little lean-to of planks."""
    r = random.Random(9)
    for row in range(n_rows):
        cnt = 5 - row
        for i in range(cnt):
            x = x0 + (i - (cnt - 1) / 2) * 0.62 + (0.31 if row % 2 else 0) * 0
            zz = z0 + 0.3 + row * 0.55
            cyl((x, y - 0.8, zz), 0.3, 0.3, 1.6, 'drewno' if (i + row) % 2 else 'drewno_stare', seg=6, rot=(-90, 'X'))
            cyl((x, y + 0.81, zz), 0.25, 0.25, 0.02, 'pien', seg=6, rot=(-90, 'X'))


LEAN = 23.0  # how far the hide frames lean back (degrees from upright)


def hide_ties(w, z0, z1):
    """The nine points where a hide is tied, counter-clockwise from the bottom left, with the outward direction."""
    zm = (z0 + z1) / 2
    return [((-w, z0), (-1, -1)), ((0.0, z0 - 0.04), (0, -1)), ((w, z0), (1, -1)), ((w * 0.95, zm), (1, 0)),
            ((w * 0.98, z1), (1, 1)), ((w * 0.33, z1 + 0.05), (0, 1)), ((-w * 0.33, z1 + 0.05), (0, 1)),
            ((-w * 0.98, z1), (-1, 1)), ((-w * 0.95, zm), (-1, 0))]


def thong(a, b, r):
    """A thin three-sided cord without end caps (both ends sit inside the hide and the pole)."""
    m = T(*((a + b) / 2)) @ Vector((0, 0, 1)).rotation_difference((b - a).normalized()).to_matrix().to_4x4()
    _paint(bmesh.ops.create_cone(bm, cap_ends=False, segments=3, radius1=r, radius2=r, depth=(b - a).length,
                                 matrix=m)['verts'], 'lina')


def hide_frame(x, y, rot, w, L, mats, seed):
    """Low leaning frame (v3): two poles on skids with a back strut each, two rails, a hide laced tight between them."""
    r = random.Random(seed)
    g = gfun(x, y)
    B = T(x, y, g) @ R(rot, 'Z')
    M = B @ T(0, 0.75, 0.1) @ R(LEAN, 'X')  # local x along the frame, z up the slope
    hw = w / 2
    top_y, top_z = 0.75 - L * math.sin(math.radians(LEAN)), 0.1 + L * math.cos(math.radians(LEAN))
    for s in (-1, 1):
        box((s * hw, -0.55, 0.05), (0.34, 3.1, 0.34), 'drewno_stare', B, rot=(r.uniform(-2, 2), 'Z'))  # skid
        limb(M @ Vector((s * hw, 0, -0.05)), M @ Vector((s * (hw - 0.05), 0, L + r.uniform(-0.05, 0.05))), 0.16, 0.13,
             'drewno', seg=5, smooth=False)
        limb(B @ Vector((s * hw, -1.85, 0.12)), B @ Vector((s * (hw - 0.02), top_y * 0.8 + 0.75 * 0.2 - 0.1, top_z * 0.8)),
             0.12, 0.1, 'drewno', seg=4, smooth=False)
        for z in (0.5, L - 0.25):
            box((s * hw, 0, z), (0.38, 0.38, 0.24), 'lina', M)  # lashing
    for z in (0.5, L - 0.25):
        limb(M @ Vector((-hw - 0.22, 0.03, z + r.uniform(-0.04, 0.04))),
             M @ Vector((hw + 0.22, 0.03, z + r.uniform(-0.04, 0.04))), 0.12, 0.1, 'drewno', seg=5, smooth=False)
    # the hide: pulled out to a tab at every tie, the edge drawn in between the ties
    inner, rim = mats
    z0, z1 = 0.5, L - 0.25
    ties = hide_ties(hw - 0.36, z0 + 0.32, z1 - 0.3)
    cx, cz = 0.0, (z0 + z1) / 2
    out = []
    for i, (p, _) in enumerate(ties):
        q = ties[(i + 1) % len(ties)][0]
        out.append((p[0] + r.uniform(-0.03, 0.03), p[1] + r.uniform(-0.03, 0.03)))
        k = r.uniform(0.9, 0.95)
        mx, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        out.append((cx + (mx - cx) * k, cz + (mz - cz) * k))
    prism(out, 0.08, rim, M)
    prism([(cx + (px - cx) * 0.84, cz + (pz - cz) * 0.84) for px, pz in out], 0.15, inner, M)
    # lacing: two thongs from every tab to the pole or the rail
    for i, (_, (dx, dz)) in enumerate(ties):
        px, pz = out[2 * i]
        px, pz = cx + (px - cx) * 0.97, cz + (pz - cz) * 0.97
        ex, ez = math.copysign(hw, dx), z1 if dz > 0 else z0
        if dx and dz:
            ends = [(ex, pz - dz * 0.12), (px - dx * 0.12, ez)]
        elif dx:
            ends = [(ex, pz - 0.17), (ex, pz + 0.17)]
        else:
            ends = [(px - 0.17, ez), (px + 0.17, ez)]
        for fx, fz in ends:
            thong(M @ Vector((px, 0, pz)), M @ Vector((fx, 0.02, fz)), 0.035)


def hide_pile(x, y, rot):
    """A log with three folded hides on it and the hunting horn lying on top (v3)."""
    M = T(x, y, gfun(x, y)) @ R(rot, 'Z')
    cyl((0, 0, -0.3), 0.92, 0.82, 1.05, 'drewno_stare', seg=8, M=M)
    z = 0.75
    for (mat, sx, sy, h, a) in (('skora_brzeg', 1.95, 1.45, 0.24, 4), ('skora_jasna_brzeg', 1.8, 1.35, 0.2, -7),
                                ('skora', 1.85, 1.4, 0.22, 9)):
        vs = cbox((0, 0, z + h / 2), (sx, sy, h), mat, ch=0.07, M=M, rot=a)
        for v in vs:  # the ends sag over the log
            u = (M.inverted() @ v.co).x
            v.co.z -= 0.14 * u * u
        z += h
    horn(M @ T(-0.85, -0.3, z + 0.18) @ R(6, 'Y') @ R(90, 'X') @ R(90, 'Y') @ S(0.9, 0.9, 0.9))


def horn(M):
    """Hunting horn: a curved tapering tube with brass bands."""
    pts = []
    for k in range(7):
        t = k / 6
        a = math.pi * 0.85 * t
        pts.append((Vector((math.sin(a) * 0.9, 0, -math.cos(a) * 0.9 + 0.9)), 0.07 + 0.3 * t ** 1.7))
    for (a, ra), (b, rb) in zip(pts, pts[1:]):
        limb(M @ a, M @ b, ra, rb, 'rog', seg=7, smooth=True)
    for i in (1, 4, 6):
        p, rr = pts[i]
        cyl((0, 0, 0), rr + 0.04, rr + 0.04, 0.1, 'zloto', seg=7, M=M @ T(*p) @ R(90 - 0 * i, 'Y') @ T(0, 0, -0.05))


def barrel(x, y, r=0.8, h=2.0):
    z = gfun(x, y) - 0.05
    cyl((x, y, z), r * 0.88, r, h / 2, 'deski', seg=10)
    cyl((x, y, z + h / 2), r, r * 0.88, h / 2, 'deski', seg=10)
    for zz in (0.25, h - 0.3):
        cyl((x, y, z + zz), r * 0.93 + 0.04, r * 0.93 + 0.04, 0.12, 'metal', seg=10)
    cyl((x, y, z + h - 0.05), r * 0.82, r * 0.82, 0.08, 'deski_jasne', seg=10)  # lid
    # a bundle of arrows (fletching up) standing in the open half
    rr = random.Random(5)
    for k in range(5):
        a = rr.uniform(0, 2 * math.pi)
        p = Vector((x + math.cos(a) * 0.3, y + math.sin(a) * 0.3, z + h - 0.4))
        tip = p + Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 1.8))
        limb(p, tip, 0.03, 0.03, 'drewno', seg=3, smooth=False)
        box(tuple(tip - Vector((0, 0, 0.25))), (0.04, 0.22, 0.35), 'papier_stary', rot=(math.degrees(a), 'Z'))


def dalibor_place():
    gx, gy = DALIBOR
    # packed earth patch with wood chips where he works (lower than the terrace, one step below the market)
    r = random.Random(12)
    pts = []
    for k in range(12):
        a = 2 * math.pi * k / 12
        rr = r.uniform(4.6, 5.8)
        pts.append((gx + 0.5 + math.cos(a) * rr * 1.15, gy - 0.6 + math.sin(a) * rr * 0.8))
    vs = [bm.verts.new((x, y, gfun(x, y) + 0.04)) for x, y in pts]
    c = bm.verts.new((gx + 0.5, gy - 0.6, gfun(gx + 0.5, gy - 0.6) + 0.05))
    for k in range(12):
        bm.faces.new((c, vs[k], vs[(k + 1) % 12]))
    _paint(vs + [c], 'ziemia')
    stump(gx + 2.3, gy + 2.0)
    # v3: everything of the hides stays left of x = -15.9 (3.9 studs from his feet)
    hide_frame(gx - 7.7, gy + 0.4, -14, 2.9, 3.2, ('skora_szara', 'skora_szara_brzeg'), 70)
    hide_frame(gx - 5.5, gy - 2.5, -14, 2.7, 3.0, ('skora_jasna', 'skora_jasna_brzeg'), 71)
    hide_pile(gx - 5.3, gy + 2.0, 20)
    barrel(gx + 1.8, gy - 4.2)
    log_stack(X0 - 2.0, Y1 - 1.0, gfun(X0 - 2.0, Y1 - 1.0) - 0.1, n_rows=2)
    # lean-to over the firewood, fixed to the terrace wall
    box((X0 - 2.0, Y1 - 1.1, gfun(X0 - 2.0, 1) + 2.5), (3.6, 2.4, 0.16), 'deski', rot=(-14, 'X'))
    for sx in (-1.5, 1.5):
        limb((X0 - 2.0 + sx, Y1 + 0.0, gfun(X0 - 2.0 + sx, Y1) - 0.2), (X0 - 2.0 + sx, Y1 + 0.0, gfun(X0 - 2.0, 1) + 2.25),
             0.1, 0.1, 'drewno', seg=4, smooth=False)


def foot_details():
    """Rocks and moss on the bank behind the board, a couple of clumps of tall grass at the terrace corners."""
    r = random.Random(17)
    for (x, y, k, rs) in ((-7.5, -5.0, 2, 1.2), (6.8, -4.6, 2, 1.3), (-2.5, -6.8, 1, 1.6), (3.5, -7.5, 1, 1.4),
                          (-10.0, -6.0, 1, 1.5), (9.5, -6.5, 1, 1.2)):
        z = gfun(x, y)
        for _ in range(k):
            rock((x + r.uniform(-1.0, 1.0), y + r.uniform(-0.8, 0.8), z + r.uniform(-0.1, 0.3)), rs * r.uniform(0.7, 1.1),
                 r.choice(('skala', 'skala_ciemna')), sc=(1.3, 1.0, 0.75), seed=r.randint(0, 999))
    for (x, y) in ((X0 - 0.6, Y0 - 0.7), (X1 + 0.7, Y0 - 0.6), (X1 + 0.6, Y1 + 0.5), (X1 + 1.2, -1.0), (-0.8, Y0 - 1.6),
                   (2.6, Y0 - 1.4)):
        z = gfun(x, y)
        for i in range(5):
            a = 2 * math.pi * i / 5 + r.uniform(-0.3, 0.3)
            p = Vector((x + math.cos(a) * 0.25, y + math.sin(a) * 0.25, z - 0.1))
            tip = p + Vector((math.cos(a) * 0.6, math.sin(a) * 0.6, r.uniform(1.3, 2.0)))
            limb(p, tip, 0.12, 0.0, 'trawa' if i % 2 else 'mech', seg=3, smooth=False)


def build():
    terrace()
    steps()
    board()
    dalibor_place()
    foot_details()
# ------------------------------------------------------------------------------------------------------ scene


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexlin(h):
    h = h.lstrip('#')
    return [lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1.0]


def make_material(name, hexc, rough, metal, emit):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    col = hexlin(hexc)
    p.inputs['Base Color'].default_value = col
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = col
        p.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = col
    return m


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sc = bpy.context.scene
    col = bpy.data.collections.new('tablica')
    sc.collection.children.link(col)
    tris = 0
    objs = []
    for i, name in enumerate(MATS):
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != i], context='FACES')
        if not b2.faces:
            b2.free()
            continue
        for f in b2.faces:
            f.material_index = 0
        hx, ro, mt, em, rbx = MATS[name]
        oname = '%s__%s' % (name, rbx)
        me = bpy.data.meshes.new(oname)
        b2.to_mesh(me)
        b2.free()
        me.materials.append(make_material('tab_' + name, hx, ro, mt, em))
        ob = bpy.data.objects.new(oname, me)
        col.objects.link(ob)
        objs.append(ob)
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += n
        print('  %-28s %6d' % (oname, n))
    allv = [ob.data.vertices for ob in objs]
    lo = Vector([min(min(v.co[a] for v in vs) for vs in allv) for a in range(3)])
    hi = Vector([max(max(v.co[a] for v in vs) for vs in allv) for a in range(3)])
    print('TRIS', tris, 'MESHES', len(objs), 'LIGHTS', len(LIGHTS), 'BOUNDS', tuple(round(c, 1) for c in lo),
          tuple(round(c, 1) for c in hi))
    for l in LIGHTS:
        print('LIGHT', tuple(round(c, 2) for c in l))
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb), 'bytes', round(time.time() - t0, 1), 's')
    if RENDER:
        render(sc)


# ------------------------------------------------------------------------------------------------------ render

def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def haze_material(name, hexc, rough=0.95, dist=420.0, haze='#45577A', haze_strength=1.0):
    """Scenery material fading into the horizon colour with distance (cheap aerial perspective)."""
    m = make_material(name, hexc, rough, 0, 0)
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    out = nt.nodes['Material Output']
    camd = nt.nodes.new('ShaderNodeCameraData')
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = -1.0 / dist
    ex = nt.nodes.new('ShaderNodeMath')
    ex.operation = 'EXPONENT'
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexlin(haze)
    em.inputs['Strength'].default_value = haze_strength
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(camd.outputs['View Distance'], mul.inputs[0])
    nt.links.new(mul.outputs[0], ex.inputs[0])
    nt.links.new(ex.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], mix.inputs[0])
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


def far(x, y):
    z = gfun(x, y)
    d = math.hypot(x, y - 5)
    z += 12.0 * _ss(50.0, 170.0, d) * (0.55 + 0.45 * math.sin(x * 0.021 + 0.6) * math.cos(y * 0.018))
    z += 0.8 * math.sin(x * 0.11) * math.cos(y * 0.09) * _ss(35.0, 70.0, d)
    return z


def plaza(x, y):
    return -3.0 < y < 38 and abs(x) < 40


def scenery(sc):
    """Render-only surroundings: the cobbled spawn square (tilted like the terrain), the grassy bank behind,
    rolling hills with pines, distant snowy peaks."""
    objs = []

    def obj(name, bmx, mat):
        me = bpy.data.meshes.new(name)
        bmx.to_mesh(me)
        bmx.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        objs.append(o)
        return o

    g = bmesh.new()
    N = 140
    xs = [-300 + 600 * i / N for i in range(N + 1)]
    ys = [-250 + 650 * j / N for j in range(N + 1)]
    vv = [[g.verts.new((x, y, far(x, y) - 0.08)) for x in xs] for y in ys]
    for j in range(N):
        for i in range(N):
            g.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    obj('terrain', g, haze_material('grass', '#3F5B36', 1.0, dist=900.0, haze='#3A4A6A'))
    # cobbles of the market (tilted like the terrain), not under the terrace and the steps
    r = random.Random(4)
    cb = [bmesh.new(), bmesh.new()]
    for i in range(-31, 32):
        for j in range(0, 33):
            x = i * 1.3 + (0.65 if j % 2 else 0) + r.uniform(-0.15, 0.15)
            y = -2.6 + j * 1.25
            if not plaza(x, y) or inside(x, y, 0.4):
                continue
            z = gfun(x, y)
            bmesh.ops.create_cube(cb[r.random() < 0.35], size=1.0,
                                  matrix=T(x, y, z + 0.02) @ R(r.uniform(-6, 6), 'Z') @ S(1.15, 1.05, 0.22))
    obj('cobbles0', cb[0], haze_material('cob0', '#7E7B76', 0.9))
    obj('cobbles1', cb[1], haze_material('cob1', '#6A6762', 0.9))
    gb = bmesh.new()
    for j in range(32):
        for i in range(-31, 31):
            x0, x1 = i * 1.3, (i + 1) * 1.3
            y0, y1 = -3.0 + j * 1.25, -3.0 + (j + 1) * 1.25
            vs = [gb.verts.new((x, y, gfun(x, y) - 0.02)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            gb.faces.new(vs)
    obj('cobble_bed', gb, haze_material('cobbed', '#45433F', 0.95))
    # tall grass everywhere off the square and the dais
    tg = [bmesh.new(), bmesh.new()]
    for k in range(3200):
        a = r.uniform(0, 2 * math.pi)
        d = 9 + r.expovariate(1 / 32.0)
        x, y = math.cos(a) * d, math.sin(a) * d - 4
        if (-26 < x < -3 and -16 < y < 0) or inside(x, y, 2.2) or plaza(x, y - 1.0) or d > 170:
            continue
        z = far(x, y)
        b = tg[k % 2]
        for _ in range(5):
            p = Vector((x + r.uniform(-0.6, 0.6), y + r.uniform(-0.6, 0.6), z - 0.2))
            h = r.uniform(1.3, 2.7)
            la = r.uniform(0, 2 * math.pi)
            tip = p + Vector((math.cos(la) * h * 0.3, math.sin(la) * h * 0.3, h))
            dv = tip - p
            q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
            bmesh.ops.create_cone(b, cap_ends=False, segments=3, radius1=0.15, radius2=0.0, depth=dv.length,
                                  matrix=T(*((p + tip) / 2)) @ q)
    obj('tallgrass0', tg[0], haze_material('tg0', '#4C6B3A', 1.0, dist=700.0, haze='#3A4A6A'))
    obj('tallgrass1', tg[1], haze_material('tg1', '#5E7A45', 1.0, dist=700.0, haze='#3A4A6A'))
    # town hints: a few dark house blocks with lit windows behind the bank and to the sides
    hm = haze_material('house', '#CFC7B6', 0.9, dist=500.0, haze='#3A4A6A')
    rm = haze_material('roof', '#343B47', 0.85, dist=500.0, haze='#3A4A6A')
    wm = make_material('win', '#FFB35C', 0.6, 0, 6.0)
    hb, rb, wb = bmesh.new(), bmesh.new(), bmesh.new()
    for (x, y, w, d, hh, rot) in ((-36, -26, 12, 9, 9, 8), (-22, -44, 11, 9, 10, -4), (24, -46, 13, 9, 9, 3),
                                  (36, -24, 11, 9, 11, -10), (50, 8, 10, 12, 9, 80), (-50, 6, 10, 12, 10, 95)):
        zg = far(x, y) - 1.0
        M = T(x, y, zg) @ R(rot, 'Z')
        bmesh.ops.create_cube(hb, size=1.0, matrix=M @ T(0, 0, hh / 2) @ S(w, d, hh))
        res = bmesh.ops.create_cone(rb, cap_ends=True, segments=4, radius1=max(w, d) * 0.78, radius2=0.0,
                                    depth=hh * 0.8, matrix=M @ T(0, 0, hh + hh * 0.4) @ R(45, 'Z') @ S(w / max(w, d), d / max(w, d), 1))
        for wx in (-w / 3, w / 3):
            bmesh.ops.create_cube(wb, size=1.0, matrix=M @ T(wx, d / 2 + 0.05 if y < 0 else -d / 2 - 0.05, hh * 0.55) @ S(1.4, 0.2, 2.0))
    obj('houses', hb, hm)
    obj('roofs', rb, rm)
    obj('windows', wb, wm)
    # pines and peaks
    pine_mats = [haze_material('pine%d' % k, c, 1.0, dist=900.0, haze='#3A4A6A') for k, c in
                 enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    rock_m = haze_material('peak', '#4E545B', 0.95, dist=1400.0, haze='#3A4A6A')
    snow_m = haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0')
    pines = [bmesh.new() for _ in range(3)]
    for k in range(80):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(60, 240)
        x, y = math.cos(a) * d, math.sin(a) * d + 30
        if y > -10 and abs(x) < 70:
            continue
        h = r.uniform(18, 32)
        b = pines[k % 3]
        zg = far(x, y)
        bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * 0.28, radius2=0, depth=h,
                              matrix=T(x, y, zg + h / 2 + 2))
        bmesh.ops.create_cone(b, cap_ends=True, segments=5, radius1=0.6, radius2=0.5, depth=3, matrix=T(x, y, zg + 1.5))
    for k in range(3):
        obj('pines%d' % k, pines[k], pine_mats[k])
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, h, rr) in ((-700, 900, 420, 260), (-260, 1050, 560, 280), (250, 950, 470, 250), (720, 1000, 520, 280),
                          (1100, 700, 380, 240), (-1150, 650, 360, 250), (40, 1500, 640, 360)):
        rq = random.Random(int(x))
        m = T(x, y, 0) @ R(rq.uniform(0, 60), 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h, matrix=m @ T(0, 0, h / 2))
        for v in res['verts']:
            if v.co.z > 5:
                v.co += Vector((rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-0.08, 0.04) * h))
        f = 0.42
        bmesh.ops.create_cone(sn, cap_ends=True, segments=9, radius1=rr * f * 1.03, radius2=0, depth=h * f,
                              matrix=m @ T(0, 0, h * (1 - f) + h * f / 2 + 0.5))
    obj('peaks', pk, rock_m)
    obj('snow', sn, snow_m)
    # a stand-in for the Huntmaster, in the renders only (the game places the NPC at DALIBOR)
    b = bmesh.new()
    x, y = DALIBOR
    M = T(x, y, gfun(x, y)) @ R(-22, 'Z')
    for (c, d) in (((-0.5, 0, 1), (0.9, 0.9, 2)), ((0.5, 0, 1), (0.9, 0.9, 2)), ((0, 0, 3), (2, 1, 2)),
                   ((-1.45, 0, 3), (0.8, 0.9, 2)), ((1.45, 0, 3), (0.8, 0.9, 2)), ((0, 0, 4.6), (1.1, 1.1, 1.1))):
        bmesh.ops.create_cube(b, size=1.0, matrix=M @ T(*c) @ S(*d))
    obj('stand_in', b, haze_material('stand_in', '#7C8A6A', 0.9))
    return objs


def render(sc):
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 1.9  # review light, brighter than the game's dusk
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 85
    scenery(sc)
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.4
    sun_d.angle = math.radians(2.0)
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(9), math.radians(-150)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    for k, (x, y, z, e) in enumerate(LIGHTS):  # the model's three PointLights
        ld = bpy.data.lights.new('pl%d' % k, 'POINT')
        ld.energy = e
        ld.color = (1.0, 186 / 255, 110 / 255)
        ld.shadow_soft_size = 0.6
        lo = bpy.data.objects.new('pl%d' % k, ld)
        lo.location = (x, y, z)
        sc.collection.objects.link(lo)
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = hexlin('#2A3550')
    cr.elements[1].position = 0.5
    cr.elements[1].color = hexlin('#1A2236')
    e = cr.elements.new(0.02)
    e.color = hexlin('#4A5A7E')
    e2 = cr.elements.new(0.12)
    e2.color = hexlin('#2E3B5A')
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.6
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = {
        1: ((-9.0, 22.0, gfun(-9.0, 22.0) + 5.0), (-10.0, 0.0, 4.6), 22),  # front, player's eyes from the market
        2: ((-14.5, -10.5, gfun(-14.5, -10.5) + 5.0), (-13.5, 4.0, 1.6), 22),  # behind, player's eyes on the bank
        3: ((-21.5, 13.0, 5.0), (-16.2, 2.5, 0.9), 30),  # three quarters
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 3000
        look_at(cam, tgt)
        sc.render.filepath = os.path.join(HERE, '%s_%d.jpg' % (OUT, k))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's')


main()
