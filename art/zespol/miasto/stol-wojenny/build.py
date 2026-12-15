"""miasto.stol-wojenny v1: "Stol Wojenny pod Grotem", Captain Aldric's place beside the spawn (main story).

A stone dais four steps above the cobbles of the spawn square. On it: a heavy trestle table with the map of the
Meadows spread out (stone pawns, a dagger driven into the map, candles and a lantern), the captain standing behind
it, and behind him a mast (17.5 studs above the dais) with the city banner: a gold spearhead (grot) on a muted red.
A fire basket at the front-left corner, two spear racks, the commander's awning with supply crates at the back-right.
The square falls gently to the left: the left side of the dais is a retaining wall (up to ~5.5 studs) with a parapet,
the right side is almost flush with the ground; behind the dais the ground rises into a grassy bank.

1 stud = 1 Blender unit, Z up in Blender (the GLB is Y up: Blender -Y, the steps side, becomes glTF +Z).
Origin: x = 0 on the steps' axis, z = 0 at cobbles level; dais front edge y = -4, foot of the steps y = -8.4,
dais top z = 4. Captain's feet: (0, 3.6, 4), facing -y. PointLights (3): see LIGHTS (printed by the build).
One mesh per Roblox material: every object is named `<part>__<RobloxMaterial>`.

python3 art/zespol/miasto/stol-wojenny/build.py [--no-render] [--shots 1,2,3] [--samples 32] [--res 1280x720]
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v02'
argv = sys.argv[1:]
RENDER = '--no-render' not in argv
SHOTS = [1, 2, 3]
SAMPLES = 32
RES = (1280, 720)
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
    'kamien_sadza': ('#3A3936', 0.97, 0.0, 0, 'Slate'),
    'plyty': ('#76736E', 0.92, 0.0, 0, 'Slate'),
    'plyty_jasne': ('#8C8982', 0.9, 0.0, 0, 'Slate'),
    'drewno': ('#3B2A1F', 0.88, 0.0, 0, 'Wood'),
    'deski': ('#2E2017', 0.9, 0.0, 0, 'WoodPlanks'),
    'blat': ('#4A3526', 0.85, 0.0, 0, 'WoodPlanks'),  # table top, a shade lighter (worn by elbows)
    'metal': ('#1E1E22', 0.55, 0.6, 0, 'SmoothPlastic'),
    'stal': ('#6E7178', 0.4, 0.8, 0, 'Metal'),  # blades and spearheads
    'sztandar': ('#6B2B28', 0.95, 0.0, 0, 'Fabric'),  # muted red of the city banner
    'sztandar_ciemny': ('#45201E', 0.97, 0.0, 0, 'Fabric'),
    'granat': ('#1E2A44', 0.9, 0.0, 0, 'SmoothPlastic'),
    'zloto': ('#C9A050', 0.45, 0.8, 0, 'SmoothPlastic'),
    'pergamin': ('#BDB094', 0.95, 0.0, 0, 'Fabric'),
    'tusz': ('#5A4A38', 0.9, 0.0, 0, 'SmoothPlastic'),  # roads and the border drawn on the map
    'mapa_las': ('#2B4C35', 0.9, 0.0, 0, 'SmoothPlastic'),
    'mapa_laka': ('#7C8A5C', 0.9, 0.0, 0, 'SmoothPlastic'),
    'mapa_woda': ('#2F4652', 0.7, 0.0, 0, 'SmoothPlastic'),
    'wosk': ('#CFC7B6', 0.7, 0.0, 0, 'SmoothPlastic'),
    'plotno': ('#6E6556', 0.97, 0.0, 0, 'Fabric'),
    'lina': ('#7A6E58', 0.97, 0.0, 0, 'Fabric'),
    'okna': ('#FFB35C', 0.6, 0.0, 3.0, 'Neon'),
    'zar': ('#FF7A30', 0.9, 0.0, 1.3, 'Neon'),
    'jezyk': ('#FF7A30', 0.9, 0.0, 1.5, 'Neon'),  # outer flame tongues
    'ogien': ('#FFB35C', 0.9, 0.0, 1.7, 'Neon'),
    'jadro': ('#FFD08A', 0.9, 0.0, 1.0, 'Neon'),  # flame core (never white)
    'mech': ('#3F5B33', 1.0, 0.0, 0, 'Grass'),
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

ZP = 4.0  # dais top (four steps of 1 stud above the cobbles at the foot of the steps)
X0, X1 = -10.0, 10.0  # dais sides
Y0, Y1 = -4.0, 8.5  # dais front / back edge
SW = 4.0  # half width of the steps
NST, DEP = 4, 1.1
CAPTAIN = (0.0, 3.6)
TABLE = (0.0, 0.4)
MAST = (0.0, 6.7)
LIGHTS = []  # (x, y, z, energy) of the three PointLights


def _ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def gfun(x, y):
    """Spawn square falling gently to the left (-x, 0.2 per stud), then more steeply off the plaza; behind the dais
    the ground rises ~4.5 studs into a grassy bank. The cobbled plaza (y < -4) keeps only the gentle tilt."""
    z = 0.2 * x
    z -= 3.0 * _ss(-11.0, -30.0, x)
    z += 4.5 * _ss(7.0, 26.0, y)
    off = _ss(-6.0, 6.0, y) * (0.6 + 0.4 * _ss(-14.0, -24.0, x)) + _ss(-14.0, -30.0, x)
    z += min(1.0, off) * (0.8 * math.sin(x * 0.19 + 0.7) * math.cos(y * 0.15) + 0.35 * math.sin(x * 0.45 + y * 0.31))
    return z


def inside(x, y, m=0.0):
    return (X0 - m < x < X1 + m and Y0 - m < y < Y1 + m) or (abs(x) < SW + 1.6 + m and Y0 - NST * DEP - 0.4 - m < y < Y0 + 1)


# ------------------------------------------------------------------------------------------------------ masonry

def retain(o, t, n, L, ztop, seed, seg=5.0, size=(2.3, 1.15), quo=(True, True), coping=True):
    """Retaining wall stepping with the ground: a dark footing following the ground per segment, coursed blocks above
    (lower courses darker, moss at the foot), light coping stones on top."""
    o, t, n = Vector((o[0], o[1], 0.0)), Vector(t).normalized(), Vector(n).normalized()
    M = frame(o, t, n)
    nseg = max(1, round(L / seg))
    for i in range(nseg):
        u0, u1 = L * i / nseg, L * (i + 1) / nseg
        gs = [gfun(*(o + t * (u0 + (u1 - u0) * k / 4) + n * 1.0).xy) for k in range(5)]
        ghi, glo = max(gs), min(gs)
        zb = min(ghi + 0.5, ztop - 1.0)
        block(M, u0 - (0.35 if i == 0 else 0.0), u1 + (0.35 if i == nseg - 1 else 0.0), glo - 1.0, zb, 0.0, 0.7,
              'kamien_ciemny', bottom=False)
        if ztop - 0.35 - zb > 0.5:
            ashlar(frame(o + t * u0, t, n), u1 - u0, zb, ztop - 0.35, size=size, seed=seed * 31 + i, light=0.18,
                   dark=0.28, quoins=(i == 0 and quo[0], i == nseg - 1 and quo[1]), moss=0.35)
    if coping:
        r = random.Random(seed)
        u = -0.3
        while u < L + 0.3 - 0.4:  # separate coping stones, slightly uneven, the outer edge darker with age
            e = min(L + 0.3, u + r.uniform(1.6, 2.6))
            block(M, u + 0.05, e - 0.05, ztop - 0.38 + r.uniform(-0.03, 0.03), ztop + r.uniform(-0.02, 0.04), -0.15,
                  0.45, r.choice(('kamien', 'kamien_ciemny', 'kamien')))
            u = e


def dais():
    # fill slab under the flagstones (mortar colour shows in the joints)
    box((0, (Y0 + Y1) / 2, ZP - 0.25), (X1 - X0 - 0.1, Y1 - Y0 - 0.1, 0.5), 'fuga')
    # retaining walls: front (left and right of the steps), left (the tall one), right, back
    retain((X0, Y0), (1, 0, 0), (0, -1, 0), X0 * -1 - SW - 1.6, ZP, 1, quo=(True, False))
    retain((SW + 1.6, Y0), (1, 0, 0), (0, -1, 0), X1 - SW - 1.6, ZP, 2, quo=(False, True))
    retain((X0, Y1), (0, -1, 0), (-1, 0, 0), Y1 - Y0, ZP, 3, seg=4.2)
    retain((X1, Y0), (0, 1, 0), (1, 0, 0), Y1 - Y0, ZP, 4)
    retain((X1, Y1), (-1, 0, 0), (0, 1, 0), X1 - X0, ZP, 5, coping=True)
    # buttresses on the tall left wall (battered, stepped), where the ground falls away
    for y in (-1.0, 4.6):
        g = gfun(X0 - 1.5, y)
        pts = [(0.0, g - 1.0), (0.0, ZP - 0.6), (-0.9, ZP - 0.6), (-1.9, g + 1.4), (-1.9, g - 1.0)]
        prism(pts, 1.6, 'kamien', T(X0, y, 0))
        box((X0 - 1.15, y, ZP - 0.45), (1.2, 1.9, 0.3), 'kamien_jasny')
    # parapet along the tall left side and around the front-left corner
    r = random.Random(11)
    for (xa, ya, xb, yb) in ((X0 + 0.45, Y0 + 0.4, X0 + 0.45, Y1 - 0.2), (X0 + 0.4, Y0 + 0.45, -SW - 2.4, Y0 + 0.45)):
        L = math.hypot(xb - xa, yb - ya)
        t = Vector(((xb - xa) / L, (yb - ya) / L, 0))
        M = frame(Vector((xa, ya, 0)), t, Vector((-t.y, t.x, 0)))
        u = 0.0
        while u < L - 0.3:
            e = min(L, u + r.uniform(1.3, 2.1))
            block(M, u + 0.05, e - 0.05, ZP, ZP + 0.95 + r.uniform(-0.05, 0.05), -0.45, 0.45,
                  r.choice(('kamien', 'kamien', 'kamien_ciemny')), bottom=False)
            u = e
        block(M, -0.1, L + 0.1, ZP + 0.95, ZP + 1.2, -0.55, 0.55, 'kamien', bottom=False)
    # flagstones: irregular rows, a ring of darker edge stones, a soot stain under the fire basket
    r = random.Random(5)
    y = Y0 + 0.15
    row = 0
    while y < Y1 - 0.3:
        h = r.uniform(1.8, 2.5)
        yb = min(Y1 - 0.15, y + h)
        if Y1 - 0.15 - yb < 1.0:
            yb = Y1 - 0.15
        x = X0 + 0.15
        while x < X1 - 0.3:
            w = r.uniform(1.8, 3.0) * (0.6 if (x == X0 + 0.15 and row % 2) else 1.0)
            xb = min(X1 - 0.15, x + w)
            if X1 - 0.15 - xb < 1.0:
                xb = X1 - 0.15
            edge = x < X0 + 1 or xb > X1 - 1 or y < Y0 + 1
            q = r.random()
            mat = 'plyty' if q < 0.45 else ('plyty_jasne' if q < 0.8 else 'kamien_ciemny')
            if edge and q < 0.6:
                mat = 'kamien_ciemny'
            cx, cy = (x + xb) / 2, (y + yb) / 2
            if math.hypot(cx + 8.0, cy + 2.3) < 2.2:
                mat = 'kamien_sadza'
            zt = ZP + 0.1 + r.uniform(-0.03, 0.04)
            block(I4, x + 0.07, xb - 0.07, ZP - 0.05, zt, y + 0.07, yb - 0.07, mat, bottom=False)
            x = xb
        y = yb
        row += 1


def steps():
    """Four treads up to the dais (1, 2, 3 above the cobbles, the dais at 4); the lowest tread sits a little above the
    gently tilted square. Worn, darker nosings."""
    treads = [(Y0 - (k + 1) * DEP, Y0 - k * DEP, z) for k, z in enumerate((3.0, 2.0, 1.0, 0.25))]
    for k, (ya, yb, zt) in enumerate(treads):
        box((0, (ya + yb) / 2, (zt - 2.0) / 2), (2 * SW, yb - ya, zt + 2.0), 'fuga')
        r = random.Random(40 + k)
        u = -SW
        while u < SW - 0.3:  # tread stones with worn, darker nosings
            e = min(SW, u + r.uniform(1.4, 2.4))
            if SW - e < 0.8:
                e = SW
            block(I4, u + 0.05, e - 0.05, zt - 0.2, zt + 0.08, ya + 0.05, yb - 0.02,
                  'kamien' if (k + int(u)) % 3 == 0 else 'plyty', bottom=False)
            if r.random() < 0.55:
                block(I4, u + 0.3, e - 0.3, zt + 0.08, zt + 0.13, ya + 0.05, ya + 0.35, 'kamien_ciemny', bottom=False)
            u = e
    yb = Y0 - NST * DEP
    for s in (-1, 1):  # cheek walls stepping down, newels at the foot
        x = s * (SW + 0.8)
        pts = [(Y0 + 0.4, gfun(x, Y0) - 1.0), (Y0 + 0.4, ZP + 1.0), (Y0 - 0.6, ZP + 1.0), (yb + 1.2, 1.6),
               (yb, 1.6), (yb, gfun(x, yb) - 1.0)]
        prism([(yy, zz) for yy, zz in pts], 1.6, 'kamien_ciemny', T(x, 0, 0) @ R(90, 'Z'))
        for c in range(4):  # stepped copings
            ya0 = Y0 - 0.6 + (yb + 1.2 - Y0 + 0.6) * (c + 0.5) / 4
            za = ZP + 1.0 + (1.6 - ZP - 1.0) * (c + 0.5) / 4
            box((x, ya0, za + 0.1), (1.9, abs(yb + 1.2 - Y0 + 0.6) / 4 + 0.1, 0.32), 'kamien_ciemny')
        g = gfun(x, yb + 0.9)
        box((x, yb + 0.9, (g - 0.8 + 0.2) / 2), (2.2, 2.2, 1.0 - g), 'kamien_sadza')  # footing in the ground
        rr = random.Random(int(70 + s))
        for k, (za, zb) in enumerate(((0.2, 1.05), (1.05, 1.85), (1.85, 2.4))):  # newel: three chamfered courses
            cbox((x + rr.uniform(-0.04, 0.04), yb + 0.9, (za + zb) / 2), (2.2 - 0.06 * k, 2.2 - 0.06 * k, zb - za - 0.05),
                 'kamien_ciemny' if k != 1 else 'kamien', ch=0.12, rot=rr.uniform(-3, 3))
        cbox((x, yb + 0.9, 2.55), (2.5, 2.5, 0.3), 'kamien_ciemny', ch=0.1)  # flat cap with a chamfer
    # right newel: the iron lantern post (third light); the left one just keeps its flat cap
    lantern_post(SW + 0.8, yb + 0.9, 2.7)


def lantern_post(x, y, z0):
    limb((x, y, z0), (x, y, z0 + 4.4), 0.13, 0.1, 'metal', seg=6, smooth=False)
    box((x, y, z0 + 0.15), (0.5, 0.5, 0.3), 'metal')
    limb((x, y, z0 + 4.3), (x - 1.0, y, z0 + 4.3), 0.07, 0.07, 'metal', seg=4, smooth=False)
    limb((x, y, z0 + 3.7), (x - 0.7, y, z0 + 4.3), 0.05, 0.05, 'metal', seg=4, smooth=False)  # scroll brace
    lx, lz = x - 1.0, z0 + 3.4
    box((lx, y, lz + 0.75), (0.08, 0.08, 0.35), 'metal')
    box((lx, y, lz - 0.32), (0.62, 0.62, 0.12), 'metal')
    box((lx, y, lz + 0.05), (0.46, 0.46, 0.66), 'okna')
    for dx in (-0.27, 0.27):
        for dy in (-0.27, 0.27):
            box((lx + dx, y + dy, lz + 0.05), (0.07, 0.07, 0.7), 'metal')  # corner bars
    cyl((lx, y, lz + 0.38), 0.48, 0.06, 0.4, 'metal', seg=4, rot=(45, 'Z'))
    LIGHTS.append((lx, y, lz, 260))  # render energy; in game Brightness 1.2 / Range 14


# ------------------------------------------------------------------------------------------------------ table, map

TZ = ZP + 3.0  # table top surface


def table():
    tx, ty = TABLE
    W, D = 7.4, 4.2
    r = random.Random(7)
    n = 5
    for i in range(n):  # thick planks with gaps, a slight bow, ends a little ragged
        ya = ty - D / 2 + D * i / n
        yb = ya + D / n
        sag = r.uniform(-0.04, 0.04)
        block(I4, tx - W / 2 - r.uniform(0, 0.15), tx + W / 2 + r.uniform(0, 0.15), TZ - 0.4 + sag, TZ + sag,
              ya + 0.05, yb - 0.05, 'blat')
    for s in (-1, 1):  # trestles: crossed legs, a foot rail, a top bearer
        x = tx + s * 2.6
        for d in (-1, 1):
            limb((x, ty + d * 1.7, ZP + 0.05), (x, ty - d * 0.9, TZ - 0.45), 0.2, 0.18, 'drewno', seg=5, smooth=False)
        box((x, ty, TZ - 0.55), (0.45, D - 0.3, 0.3), 'drewno')
        box((x, ty, ZP + 0.2), (0.5, D - 0.2, 0.3), 'drewno')
        box((x, ty + 0.4, ZP + 1.4), (0.3, 0.3, 0.3), 'metal')  # iron peg where the legs cross
    box((tx, ty + 0.4, ZP + 1.4), (5.2, 0.32, 0.32), 'drewno')  # stretcher
    for x in (-3.4, 3.4):  # iron corner straps
        for y in (-1.95, 1.95):
            box((tx + x, ty + y, TZ - 0.2), (0.5, 0.45, 0.44), 'metal')
    map_sheet(tx, ty)


def map_sheet(tx, ty):
    W, D = 6.4, 3.5
    z = TZ + 0.03

    def P(u, v):
        x = tx + (u - 0.5) * W
        y = ty + (v - 0.5) * D
        zz = z
        cu = max(0.0, (u - 0.85) / 0.15) if v > 0.6 else 0.0  # back-right corner curls up
        cl = max(0.0, (0.12 - u) / 0.12) * max(0.0, (0.3 - v) / 0.3)  # front-left corner lifts a little
        zz += 0.35 * cu * cu * ((v - 0.6) / 0.4) + 0.25 * cl
        return Vector((x - 0.15 * cu * cu, y, zz + 0.02 * math.sin(u * 9) * math.sin(v * 7)))

    sheet(P, 6, 4, -0.05, 'pergamin', smooth=False)
    m = z + 0.04  # drawing level

    def flat(pts, mat, h=0.035):
        prism([(x, yy) for x, yy in pts], h, mat, T(0, 0, m + h / 2) @ R(90, 'X'))

    # border frame (ink) and the drawing
    for (xa, ya, xb, yb) in ((-2.9, -1.5, 2.9, -1.4), (-2.9, 1.4, 2.6, 1.5), (-2.9, -1.5, -2.8, 1.5),
                             (2.8, -1.5, 2.9, 1.0)):
        block(I4, tx + xa, tx + xb, m - 0.01, m + 0.02, ty + ya, ty + yb, 'tusz', bottom=False)
    # meadows (patches), forests (clusters of little blobs), the river with a lake, roads
    for pts in (((-2.6, -1.2), (-0.9, -1.25), (-0.5, -0.2), (-1.4, 0.4), (-2.6, 0.2)),
                ((0.4, -1.2), (2.5, -1.25), (2.6, -0.3), (1.6, 0.1), (0.6, -0.4))):
        flat([(tx + x, -(ty + y)) for x, y in pts], 'mapa_laka')
    rr = random.Random(3)
    for (cx, cy, k) in ((-1.9, 0.95, 5), (1.9, 0.75, 4), (0.2, 1.1, 2)):
        for _ in range(k):
            px, py = cx + rr.uniform(-0.55, 0.55), cy + rr.uniform(-0.3, 0.3)
            cyl((tx + px, ty + py, m), 0.19, 0.08, 0.17, 'mapa_las', seg=4)
    river = [(-2.9, 0.3), (-2.0, 0.1), (-1.0, 0.55), (0.0, 0.25), (0.9, 0.5), (1.6, 0.25)]
    for a, b in zip(river, river[1:]):
        limb((tx + a[0], ty + a[1], m + 0.02), (tx + b[0], ty + b[1], m + 0.02), 0.07, 0.07, 'mapa_woda', seg=4,
             smooth=False)
    cyl((tx + 2.1, ty + 0.15, m - 0.01), 0.45, 0.45, 0.04, 'mapa_woda', seg=8)
    road = [(-0.2, -1.4), (0.0, -0.6), (-0.3, 0.0), (0.2, 0.6), (0.5, 1.3)]
    for a, b in zip(road, road[1:]):
        limb((tx + a[0], ty + a[1], m + 0.01), (tx + b[0], ty + b[1], m + 0.01), 0.04, 0.04, 'tusz', seg=4,
             smooth=False)
    # the city at the road's end: a gold diamond with a red spire
    box((tx - 0.2, ty - 1.15, m + 0.03), (0.32, 0.32, 0.06), 'zloto', rot=(45, 'Z'))
    cyl((tx - 0.2, ty - 1.15, m + 0.05), 0.08, 0.0, 0.3, 'sztandar', seg=4)
    # stone pawns: grey river stones (ours), dark basalt (the enemy), two banner pins
    rr = random.Random(9)
    for (px, py, mat) in ((-1.5, -0.6, 'kamien_jasny'), (-1.2, -0.3, 'kamien_jasny'), (-0.9, -0.75, 'kamien_jasny'),
                          (0.6, 0.85, 'skala_ciemna'), (1.0, 0.95, 'skala_ciemna'), (1.3, 0.6, 'skala_ciemna'),
                          (0.8, 0.45, 'skala_ciemna')):
        ball((tx + px, ty + py, m + 0.12), 0.17, mat, sc=(1.1, 0.9, 0.7), u=5, v=3, smooth=False)
        cyl((tx + px, ty + py, m + 0.2), 0.07, 0.03, 0.16, mat, seg=5)
    for (px, py, mat) in ((-1.25, -0.55, 'sztandar'), (1.05, 0.7, 'granat')):
        limb((tx + px, ty + py, m), (tx + px, ty + py, m + 0.9), 0.025, 0.025, 'metal', seg=4, smooth=False)
        prism([(0, 0), (0.42, -0.1), (0.36, -0.2), (0.42, -0.32), (0, -0.32)], 0.02, mat,
              T(tx + px, ty + py, m + 0.88))
    # the dagger driven into the map (leaning towards the captain), next to the enemy pawns
    dx, dy = tx + 0.25, ty + 0.25
    M = T(dx, dy, m) @ R(14, 'X') @ R(25, 'Z')
    prism([(-0.09, -0.15), (0.09, -0.15), (0.11, 0.9), (0.0, 1.0), (-0.11, 0.9)], 0.04, 'stal', M)
    box((0, 0, 0.92), (0.75, 0.12, 0.1), 'metal', M)  # crossguard
    box((0, 0, 0.92), (0.12, 0.2, 0.14), 'zloto', M)
    cyl((0, 0, 0.97), 0.07, 0.065, 0.55, 'drewno', seg=6, M=M)  # grip (leather-wrapped)
    ball((0, 0, 1.58), 0.11, 'zloto', M=M, u=6, v=4)
    # corner weights: a stone, an iron candlestick each side, a rolled scroll, an inkwell
    rock((tx - 2.95, ty - 1.55, m + 0.1), 0.28, 'skala', sc=(1.2, 1.0, 0.6), seed=21, sub=1)
    rock((tx + 2.9, ty - 1.55, m + 0.1), 0.24, 'kamien_ciemny', sc=(1.2, 1.0, 0.6), seed=22, sub=1)
    limb((tx - 3.2, ty + 1.9, TZ + 0.2), (tx - 1.4, ty + 1.95, TZ + 0.2), 0.2, 0.2, 'pergamin', seg=8, smooth=True)
    cyl((tx + 3.15, ty + 0.9, TZ), 0.18, 0.15, 0.3, 'metal', seg=6)
    limb((tx + 3.15, ty + 0.9, TZ + 0.25), (tx + 3.45, ty + 1.2, TZ + 1.0), 0.02, 0.0, 'wosk', seg=3, smooth=False)
    for (px, py, h) in ((-3.3, -1.6, 0.9), (3.35, -1.6, 0.6)):
        candle(tx + px, ty + py, TZ, h)
    table_lantern(tx + 2.9, ty + 1.75, TZ)


def candle(x, y, z, h):
    cyl((x, y, z), 0.32, 0.2, 0.12, 'metal', seg=6)
    cyl((x, y, z + 0.12), 0.06, 0.06, 0.25, 'metal', seg=4)
    cyl((x, y, z + 0.37), 0.22, 0.24, 0.08, 'metal', seg=6)
    cyl((x, y, z + 0.45), 0.13, 0.12, h, 'wosk', seg=6)
    ball((x + 0.1, y, z + 0.45 + h * 0.6), 0.06, 'wosk', sc=(1, 1, 2.2), u=4, v=3)  # wax drip
    flame_drop((x, y, z + 0.47 + h), 0.07, 0.3, 'jadro', u=5, v=3)


def table_lantern(x, y, z):
    box((x, y, z + 0.07), (0.7, 0.7, 0.14), 'metal')
    box((x, y, z + 0.6), (0.52, 0.52, 0.85), 'okna')
    for dx in (-0.3, 0.3):
        for dy in (-0.3, 0.3):
            box((x + dx, y + dy, z + 0.6), (0.08, 0.08, 0.95), 'metal')
    cyl((x, y, z + 1.05), 0.52, 0.08, 0.38, 'metal', seg=4, rot=(45, 'Z'))
    limb((x - 0.18, y, z + 1.45), (x + 0.18, y, z + 1.45), 0.04, 0.04, 'metal', seg=4, smooth=False)
    LIGHTS.append((x, y, z + 0.9, 260))


# ------------------------------------------------------------------------------------------------------ mast, banner

def spearhead(M, s, mat, depth=0.1):
    """Leaf-shaped spear point with a socket and two lugs, in local XZ (point up)."""
    prism([(0.0, 1.0 * s), (0.3 * s, 0.4 * s), (0.34 * s, 0.05 * s), (0.2 * s, -0.25 * s), (0.11 * s, -0.36 * s),
           (-0.11 * s, -0.36 * s), (-0.2 * s, -0.25 * s), (-0.34 * s, 0.05 * s), (-0.3 * s, 0.4 * s)], depth, mat, M)
    prism([(0.1 * s, -0.36 * s), (0.12 * s, -0.9 * s), (-0.12 * s, -0.9 * s), (-0.1 * s, -0.36 * s)], depth * 1.3, mat, M)
    prism([(0.0, -0.5 * s), (0.36 * s, -0.62 * s), (0.36 * s, -0.7 * s), (-0.36 * s, -0.7 * s), (-0.36 * s, -0.62 * s)],
          depth * 1.1, mat, M)


def mast():
    mx, my = MAST
    H = 17.5
    box((mx, my, ZP + 0.6), (2.4, 2.4, 1.2), 'kamien')  # stepped stone socket with iron wedges
    box((mx, my, ZP + 1.45), (1.7, 1.7, 0.5), 'kamien_jasny')
    for a in range(4):
        box((mx, my, ZP + 1.85), (0.25, 1.5, 0.35), 'metal', rot=(45 + 90 * a, 'Z'))
    cyl((mx, my, ZP + 1.5), 0.5, 0.3, H - 1.3, 'drewno', seg=8)
    for zz in (2.6, 6.0, 10.5, 14.8):  # iron bands
        rr = 0.5 - 0.2 * (zz - 1.5) / (H - 1.3)
        cyl((mx, my, ZP + zz), rr + 0.06, rr + 0.06, 0.25, 'metal', seg=8)
    # crossbar with an iron rod, the banner hanging from it towards the front
    zt = ZP + 15.4
    box((mx, my - 0.25, zt + 0.3), (6.4, 0.35, 0.35), 'drewno')
    for s in (-1, 1):
        limb((mx + s * 2.6, my - 0.25, zt + 0.3), (mx, my - 0.1, zt - 1.6), 0.08, 0.08, 'drewno', seg=4, smooth=False)
        box((mx + s * 3.3, my - 0.25, zt + 0.3), (0.4, 0.45, 0.45), 'zloto')  # gilded end caps
    banner((mx, my - 0.65, zt), 5.6, 9.2)
    # gilded spearhead finial on top
    spearhead(T(mx, my, ZP + H + 1.15) @ S(1, 1, 1), 1.25, 'zloto', depth=0.22)
    spearhead(T(mx, my, ZP + H + 1.15) @ R(90, 'Z'), 1.25, 'zloto', depth=0.22)
    cyl((mx, my, ZP + H - 0.05), 0.36, 0.3, 0.3, 'zloto', seg=8)
    # two guy ropes to iron rings at the back corners
    for s in (-1, 1):
        a = Vector((mx + s * 0.2, my + 0.1, ZP + 12.0))
        b = Vector((mx + s * 6.2, Y1 - 0.6, ZP + 0.15))
        limb(a, b, 0.05, 0.05, 'lina', seg=4, smooth=False)
        box((b.x, b.y, ZP + 0.15), (0.4, 0.4, 0.25), 'metal')


def banner(top, w, h):
    """Muted red banner: dark band under the rod, a thin gold line, the gold spearhead (grot) of the city on both
    faces, a dark hem and a swallowtail. The cloth is flat in the middle (emblem) and ripples towards the edges."""
    top = Vector(top)

    def P(u, v):
        x = (u - 0.5) * w
        z = -v * h
        if v > 0.84:  # swallowtail cut
            k = (v - 0.84) / 0.16
            z += (1 - abs(u - 0.5) * 2) * k * 0.16 * h
        edge = abs(u - 0.5) * 2
        wave = math.sin(u * math.pi * 3 + 0.8) * 0.18 * edge ** 1.5 + math.sin(v * 4.0 + u * 2) * 0.12 * v
        return top + Vector((x, -0.05 - wave - 0.25 * v * v, z))

    sheet(lambda u, v: P(u, 0.1 + v * 0.74), 6, 8, 0.12, 'sztandar')
    sheet(lambda u, v: P(u, v * 0.1), 6, 1, 0.12, 'sztandar_ciemny')
    sheet(lambda u, v: P(u, 0.84 + v * 0.16), 6, 2, 0.12, 'sztandar_ciemny')
    sheet(lambda u, v: P(u, 0.1 + v * 0.025) + Vector((0, -0.05, 0)), 6, 1, 0.04, 'zloto')
    sheet(lambda u, v: P(u, 0.81 + v * 0.025) + Vector((0, -0.05, 0)), 6, 1, 0.04, 'zloto')
    limb(top + Vector((-w / 2 - 0.45, 0.0, 0.0)), top + Vector((w / 2 + 0.45, 0.0, 0.0)), 0.1, 0.1, 'metal', seg=6)
    for s in (-1, 1):
        ball(top + Vector((s * (w / 2 + 0.5), 0, 0)), 0.16, 'metal', u=6, v=4)
    c = P(0.5, 0.45)
    spearhead(T(c.x, c.y - 0.1, c.z), 2.3, 'zloto', depth=0.06)  # front face
    spearhead(T(c.x, c.y + 0.22, c.z), 2.3, 'zloto', depth=0.06)  # back face (seen by the captain's side)


# ------------------------------------------------------------------------------------------------------ props

FIRES = []


def flame_tongue(c, r, h, mat, M=I4, twist=1.5, lean=(0.0, 0.0), phase=0.0, n=7, seg=5):
    """A flame tongue: flattened, twisted cross-section tapering to a curling tip."""
    rings = []
    for i in range(n):
        t = i / n
        rad = r * (0.75 + 1.1 * t) * (1 - t) ** 1.1
        a0 = phase + twist * t * math.pi
        cx = c[0] + lean[0] * t * t + 0.12 * r * math.sin(t * 5 + phase)
        cy = c[1] + lean[1] * t * t + 0.12 * r * math.cos(t * 5 + phase)
        ring = []
        for j in range(seg):
            b = 2 * math.pi * j / seg
            lx, ly = math.cos(b) * rad, math.sin(b) * rad * 0.5
            ring.append(bm.verts.new(M @ Vector((cx + lx * math.cos(a0) - ly * math.sin(a0),
                                                 cy + lx * math.sin(a0) + ly * math.cos(a0), c[2] + t * h))))
        rings.append(ring)
    tip = bm.verts.new(M @ Vector((c[0] + lean[0] * 1.15, c[1] + lean[1] * 1.15, c[2] + h)))
    vs = [v for rg in rings for v in rg] + [tip]
    for i in range(n - 1):
        for j in range(seg):
            a, b = rings[i][j], rings[i][(j + 1) % seg]
            bm.faces.new((a, b, rings[i + 1][(j + 1) % seg], rings[i + 1][j]))
    for j in range(seg):
        bm.faces.new((rings[-1][j], rings[-1][(j + 1) % seg], tip))
    bm.faces.new(list(reversed(rings[0])))
    return _paint(vs, mat, smooth=True)


def fire_basket(x, y, z0, h=3.8):
    FIRES.append((x, y, z0 + h + 1.1))
    M = T(x, y, z0)
    cyl((0, 0, 0), 1.0, 0.9, 0.35, 'kamien_ciemny', seg=6, M=M)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        limb((math.cos(a) * 0.95, math.sin(a) * 0.95, 0.3), (math.cos(a) * 0.45, math.sin(a) * 0.45, h - 1.2), 0.11,
             0.09, 'metal', seg=4, M=M, smooth=False)
        limb((math.cos(a) * 0.45, math.sin(a) * 0.45, h - 1.2), (math.cos(a) * 1.35, math.sin(a) * 1.35, h), 0.08,
             0.08, 'metal', seg=4, M=M, smooth=False)  # cage ribs
    cyl((0, 0, h - 1.3), 0.5, 1.4, 1.2, 'metal', seg=8, M=M)
    cyl((0, 0, h - 0.1), 1.45, 1.45, 0.16, 'metal', seg=8, M=M)
    ball((0, 0, h - 0.2), 1.2, 'zar', M=M, sc=(1, 1, 0.22), u=8, v=3)  # glowing embers, low in the bowl
    for k in range(6):  # split logs in a low cone, sticking out over the rim, charred ends
        a = k * (2 * math.pi / 6) + 0.25
        p0 = (math.cos(a) * 1.55, math.sin(a) * 1.55, h - 0.05)
        p1 = (math.cos(a) * 0.15, math.sin(a) * 0.15, h + 0.75)
        pm = tuple(p0[i] * 0.82 + p1[i] * 0.18 for i in range(3))
        limb(p0, pm, 0.17, 0.165, 'kamien_sadza', seg=4, M=M, smooth=False)  # charred end over the rim
        limb(pm, p1, 0.165, 0.12, 'drewno', seg=4, M=M, smooth=False)
    # three twisted tongues of rising height (orange), a short yellow core between them; logs show underneath
    for k, (hh, rr, ang) in enumerate(((1.4, 0.42, 0.3), (2.0, 0.48, 2.4), (2.8, 0.55, 4.4))):
        d = 0.38
        flame_tongue((math.cos(ang) * d, math.sin(ang) * d, h + 0.15), rr, hh, 'jezyk', M, twist=1.6 + 0.5 * k,
                     lean=(-math.cos(ang) * 0.25, -math.sin(ang) * 0.25), phase=ang)
    flame_tongue((0, 0, h + 0.2), 0.32, 1.25, 'jadro', M, twist=1.2, lean=(0.05, -0.05), phase=1.0)


def round_shield(M, r=1.15):
    m = M @ R(90, 'X')
    cyl((0, 0, -0.08), r, r, 0.16, 'deski', seg=10, M=m)
    cyl((0, 0, -0.14), r * 0.86, r * 0.86, 0.08, 'sztandar', seg=10, M=m)
    cyl((0, 0, -0.26), r * 0.26, r * 0.12, 0.2, 'metal', seg=6, M=m)
    spearhead(M @ T(0, -0.15, 0.05), r * 0.55, 'zloto', depth=0.04)


def spear_rack(x, y, rot, L=4.6, n=4, z0=ZP, shield=True):
    M = T(x, y, z0 + 0.1) @ R(rot, 'Z')
    for s in (-1, 1):
        u = s * L / 2
        limb((u, 0, 0), (u, 0, 3.4), 0.17, 0.15, 'drewno', seg=5, M=M, smooth=False)
        box((u, 0, 0.12), (0.45, 1.6, 0.25), 'drewno', M)  # feet
        limb((u, -0.7, 0.2), (u, 0, 1.4), 0.08, 0.08, 'drewno', seg=4, M=M, smooth=False)
        limb((u, 0.7, 0.2), (u, 0, 1.4), 0.08, 0.08, 'drewno', seg=4, M=M, smooth=False)
        box((u, 0, 3.47), (0.36, 0.36, 0.14), 'metal', M)  # iron post cap
    box((0, 0, 3.0), (L + 0.4, 0.32, 0.3), 'drewno', M)  # notched top bar
    box((0, 0, 0.55), (L + 0.2, 0.7, 0.18), 'deski', M)  # butt tray
    r = random.Random(int(x * 7 + y))
    for i in range(n):
        u = -L / 2 + 0.7 + i * (L - 1.4) / (n - 1)
        lean = r.uniform(-0.15, 0.15)
        a, b = (u, -0.1, 0.6), (u + lean, 0.12, 6.6 + r.uniform(-0.3, 0.3))
        limb(a, b, 0.07, 0.065, 'drewno', seg=4, M=M, smooth=False)
        spearhead(M @ T(b[0], b[1], b[2] + 0.75), 0.75, 'stal', depth=0.07)
        box((b[0], b[1], b[2] - 0.15), (0.16, 0.16, 0.5), 'metal', M)
    if shield:
        round_shield(M @ T(L / 2 - 1.2, -0.95, 1.25) @ R(-14, 'X'))


def crate(x, y, z, sx, sy, sz, rot=0.0, seed=0):
    M = T(x, y, z) @ R(rot, 'Z')
    box((0, 0, sz / 2), (sx, sy, sz), 'deski', M)
    for zz in (0.18, sz - 0.18):
        box((0, 0, zz), (sx + 0.08, sy + 0.08, 0.22), 'drewno', M)
    box((0, -sy / 2 - 0.02, sz / 2), (0.2, 0.06, sz - 0.4), 'drewno', M, rot=(math.degrees(math.atan2(sz, sx)) - 90, 'Y'))
    for cx in (-1, 1):  # iron corner straps on the front only (the back faces the wall)
        box((cx * sx / 2, -sy / 2, sz / 2), (0.14, 0.14, sz + 0.06), 'metal', M)


def barrel(x, y, z, r=0.75, h=1.9):
    cyl((x, y, z), r * 0.9, r, h / 2, 'deski', seg=10)
    cyl((x, y, z + h / 2), r, r * 0.9, h / 2, 'deski', seg=10)
    for zz in (0.25, h - 0.3):
        cyl((x, y, z + zz), r * 0.95 + 0.04, r * 0.95 + 0.04, 0.12, 'metal', seg=10)


def chest(x, y, z, rot=0.0):
    M = T(x, y, z) @ R(rot, 'Z')
    box((0, 0, 0.55), (2.2, 1.3, 1.1), 'deski', M)
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.65, radius2=0.65, depth=2.2,
                               matrix=M @ T(0, 0, 1.1) @ R(90, 'Y'))['verts']
    for v in vs:
        if (M.inverted() @ v.co).z < 1.1:
            co = M.inverted() @ v.co
            co.z = 1.1
            v.co = M @ co
    _paint(vs, 'blat')
    for xx in (-0.8, 0.8):
        box((xx, 0, 0.9), (0.18, 1.38, 1.85), 'metal', M)
    box((0, -0.68, 1.0), (0.3, 0.1, 0.4), 'zloto', M)


def awning():
    xa, xb, ya, yb = 4.6, 9.6, 3.2, 8.2
    zf, zr = ZP + 6.0, ZP + 7.6
    for (x, y, zt) in ((xa, ya, zf), (xb, ya, zf), (xa, yb, zr), (xb, yb, zr)):
        limb((x, y, ZP + 0.05), (x, y, zt + 0.3), 0.2, 0.17, 'drewno', seg=5, smooth=False)
        box((x, y, ZP + 0.2), (0.6, 0.6, 0.35), 'kamien_ciemny')
    for (y, zt) in ((ya, zf), (yb, zr)):
        box(((xa + xb) / 2, y, zt + 0.15), (xb - xa + 0.8, 0.3, 0.3), 'drewno')
    for x in (xa, (xa + xb) / 2, xb):
        limb((x, ya - 0.5, zf + 0.35), (x, yb + 0.4, zr + 0.45), 0.12, 0.12, 'drewno', seg=4, smooth=False)

    def C(u, v):
        x = xa - 0.5 + u * (xb - xa + 1.0)
        y = ya - 0.7 + v * (yb - ya + 1.2)
        z = zf + 0.45 + (zr - zf) * v + 0.02 - 0.35 * math.sin(v * math.pi) * (0.6 + 0.4 * math.sin(u * math.pi))
        return Vector((x, y, z))

    sheet(C, 4, 4, -0.1, 'plotno')
    # valance at the front edge: red with a dark hem, cut into tongues
    for k in range(5):
        u0, u1 = k / 5, (k + 1) / 5

        def Vf(u, v, u0=u0, u1=u1):
            p = C(u0 + (u1 - u0) * u, 0.0)
            tongue = 1.0 - 0.45 * abs(u - 0.5) * 2
            return p + Vector((0, -0.02, -v * 0.85 * tongue))

        sheet(Vf, 2, 1, 0.06, 'sztandar' if k % 2 == 0 else 'sztandar_ciemny')
    # supplies under the awning
    crate(8.4, 6.9, ZP + 0.1, 1.9, 1.7, 1.6, rot=8, seed=1)
    crate(8.3, 6.8, ZP + 1.7, 1.5, 1.4, 1.3, rot=-12, seed=2)
    crate(6.2, 7.3, ZP + 0.1, 1.7, 1.5, 1.4, rot=-5, seed=3)
    barrel(8.7, 4.4, ZP + 0.1)
    chest(5.9, 5.0, ZP + 0.1, rot=80)
    for (sx, sy) in ((7.3, 4.0), (7.0, 4.6)):  # grain sacks
        ball((sx, sy, ZP + 0.65), 0.6, 'plotno', sc=(1.0, 0.8, 1.05), u=7, v=5)
        cyl((sx, sy, ZP + 1.25), 0.16, 0.1, 0.35, 'lina', seg=5)
    # a folding stool behind the table
    for s in (-1, 1):
        limb((2.5 + s * 0.45, 4.3, ZP + 0.05), (2.5 - s * 0.45, 4.3, ZP + 1.4), 0.06, 0.06, 'drewno', seg=4,
             smooth=False)
    box((2.5, 4.3, ZP + 1.45), (1.1, 0.8, 0.12), 'deski')


def foot_details():
    """Rocks, earth and moss at the foot of the tall left wall; a few clumps of tall grass beside the dais."""
    r = random.Random(17)
    for (x, y, k) in ((-12.0, -3.0, 2), (-12.5, 2.0, 2), (-11.8, 7.5, 2), (11.0, 8.6, 1), (-7.0, 9.8, 1)):
        z = gfun(x, y)
        for _ in range(k):
            rock((x + r.uniform(-1.2, 1.2), y + r.uniform(-1.0, 1.0), z + r.uniform(-0.2, 0.3)), r.uniform(0.6, 1.3),
                 r.choice(('skala', 'skala_ciemna')), sc=(1.3, 1.0, 0.7), seed=r.randint(0, 999))
    for (x, y) in ((-11.3, -4.6), (-11.0, 8.9), (10.6, -4.6), (10.9, 9.0), (-5.8, -7.8), (6.4, -5.0)):
        z = gfun(x, y)
        for i in range(6):
            a = 2 * math.pi * i / 6 + r.uniform(-0.3, 0.3)
            p = Vector((x + math.cos(a) * 0.25, y + math.sin(a) * 0.25, z - 0.1))
            tip = p + Vector((math.cos(a) * 0.7, math.sin(a) * 0.7, r.uniform(1.4, 2.2)))
            limb(p, tip, 0.12, 0.0, 'mech', seg=3, smooth=False)


def build():
    dais()
    steps()
    fire_basket(-8.0, -2.3, ZP + 0.1)
    LIGHTS.append((FIRES[0][0], FIRES[0][1], FIRES[0][2], 1800))
    table()
    mast()
    spear_rack(-7.9, 3.0, 90)
    spear_rack(-6.7, 7.4, 0, L=3.6, n=3, shield=False)
    awning()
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
    col = bpy.data.collections.new('stol_wojenny')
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
        me.materials.append(make_material('stol_' + name, hx, ro, mt, em))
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
    return y < Y0 - 0.2 and abs(x) < 34 and y > -40


def scenery(sc):
    """Render-only surroundings: the cobbled spawn square (tilted like the terrain), the grassy bank behind,
    rolling hills with pines, distant snowy peaks, a stand-in for the captain behind the table (for scale)."""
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
    # cobbles of the square
    r = random.Random(4)
    cb = [bmesh.new(), bmesh.new()]
    for i in range(-26, 27):
        for j in range(0, 26):
            x = i * 1.3 + (0.65 if j % 2 else 0) + r.uniform(-0.15, 0.15)
            y = Y0 - 0.9 - j * 1.25
            if not plaza(x, y) or (abs(x) < SW + 1.8 and y > Y0 - NST * DEP - 0.6):
                continue
            z = gfun(x, y)
            bmesh.ops.create_cube(cb[r.random() < 0.35], size=1.0,
                                  matrix=T(x, y, z + 0.02) @ R(r.uniform(-6, 6), 'Z') @ S(1.15, 1.05, 0.22))
    obj('cobbles0', cb[0], haze_material('cob0', '#7E7B76', 0.9))
    obj('cobbles1', cb[1], haze_material('cob1', '#6A6762', 0.9))
    gb = bmesh.new()
    for j in range(26):
        for i in range(-26, 26):
            x0, x1 = i * 1.3, (i + 1) * 1.3
            y0, y1 = Y0 - 0.3 - (j + 1) * 1.25, Y0 - 0.3 - j * 1.25
            vs = [gb.verts.new((x, y, gfun(x, y) - 0.02)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            gb.faces.new(vs)
    obj('cobble_bed', gb, haze_material('cobbed', '#45433F', 0.95))
    # tall grass everywhere off the square and the dais
    tg = [bmesh.new(), bmesh.new()]
    for k in range(3200):
        a = r.uniform(0, 2 * math.pi)
        d = 9 + r.expovariate(1 / 32.0)
        x, y = math.cos(a) * d, math.sin(a) * d + 3
        if inside(x, y, 2.2) or plaza(x, y + 1.0) or d > 170:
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
    for (x, y, w, d, hh, rot) in ((-34, 52, 12, 9, 9, 8), (-14, 60, 11, 9, 10, -4), (8, 58, 13, 9, 9, 3),
                                  (30, 50, 11, 9, 11, -10), (56, 14, 10, 12, 9, 80), (-58, 12, 10, 12, 10, 95)):
        zg = far(x, y) - 1.0
        M = T(x, y, zg) @ R(rot, 'Z')
        bmesh.ops.create_cube(hb, size=1.0, matrix=M @ T(0, 0, hh / 2) @ S(w, d, hh))
        res = bmesh.ops.create_cone(rb, cap_ends=True, segments=4, radius1=max(w, d) * 0.78, radius2=0.0,
                                    depth=hh * 0.8, matrix=M @ T(0, 0, hh + hh * 0.4) @ R(45, 'Z') @ S(w / max(w, d), d / max(w, d), 1))
        for wx in (-w / 3, w / 3):
            bmesh.ops.create_cube(wb, size=1.0, matrix=M @ T(wx, -d / 2 - 0.05, hh * 0.55) @ S(1.4, 0.2, 2.0))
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
        if y < -10 and abs(x) < 70:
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
    # captain stand-in (blocky R15-like figure, 5.6 studs, dark cloak, red tabard): only for scale in the renders
    cp = bmesh.new()
    cx, cy = CAPTAIN
    for (c, s) in (((cx - 0.45, cy, ZP + 1.0), (0.8, 0.8, 2.0)), ((cx + 0.45, cy, ZP + 1.0), (0.8, 0.8, 2.0)),
                   ((cx, cy, ZP + 3.0), (1.9, 1.0, 2.0)), ((cx - 1.35, cy - 0.2, ZP + 3.0), (0.75, 0.8, 1.95)),
                   ((cx + 1.35, cy - 0.3, ZP + 3.1), (0.75, 0.8, 1.9)), ((cx, cy, ZP + 4.65), (1.1, 1.1, 1.2))):
        bmesh.ops.create_cube(cp, size=1.0, matrix=T(*c) @ S(*s))
    obj('captain_standin', cp, make_material('capt', '#3A3F4A', 0.8, 0.1, 0))
    tb = bmesh.new()
    bmesh.ops.create_cube(tb, size=1.0, matrix=T(cx, cy - 0.52, ZP + 2.8) @ S(1.0, 0.06, 2.3))
    obj('captain_tabard', tb, make_material('capt_tab', '#6B2B28', 0.9, 0, 0))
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
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.25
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
        1: ((3.5, -18.0, gfun(3.5, -18.0) + 5.2), (0.0, 2.0, 9.0), 18),  # player's eyes at the spawn
        2: ((-26.0, -40.0, 38.0), (0.0, 1.5, 4.5), 28),  # game camera ~35 deg down
        3: ((2.6, -3.6, TZ + 4.6), (0.1, 0.5, TZ + 0.1), 26),  # close-up on the table and the map
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 3000
        look_at(cam, tgt)
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (OUT, k))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's')


main()
