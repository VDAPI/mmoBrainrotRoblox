"""miasto.krag-kamieni v2 (v1 + critic: outer runes facing the road, own glyph instead of an F-like one,
slate tones / crooked crowns / moss patches / two stones leaning 5 deg, a deeper cut into the bank behind): "Krag Kamieni Drogi", the place of Teodor the Portal Master by the east gate (250, -5).

A low stone terrace cut into the slope just inside the gate from the Meadows: the ground falls to the left (the left
side of the terrace is a retaining wall up to ~4 studs) and rises behind (there the terrace is cut into the bank and
a low curved inner wall with a coping holds the grass). Three steps up from the road between cheek walls, two warm
iron lanterns on the newels at the foot (the brightest lights of the place). On the terrace a ring of six tall dressed
standing stones (8.5 to 14 studs, leaning a little, mossy feet, lichen), each with a column of carved runes inlaid
with dim blue light (#7FB8FF) on its inner face. A faint blue channel joins the stones in the paving, six lines run
from the stones to a round dais in the middle; on the dais a flat altar stone (a low dolmen) with an ever-glowing
blue sign on top: two rings, three wedges, three lines (no religious symbols). Teodor stands behind the altar.

1 stud = 1 Blender unit, Z up in Blender (the GLB is Y up: Blender -Y, the steps side, becomes glTF +Z).
Origin: x = 0 on the ring's centre, z = 0 at road level at the foot of the steps; terrace top z = ZT, the ring centre
is (0, 0); the steps face -y. Teodor's feet: TEODOR. PointLights (3): see LIGHTS (printed by the build).
One mesh per Roblox material: every object is named `<part>__<RobloxMaterial>`.

python3 art/zespol/miasto/krag-kamieni/build.py [--no-render] [--shots 1,2,3] [--samples 32] [--res 1280x720]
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
    'glaz': ('#8A8983', 0.95, 0.0, 0, 'Rock'),  # altar stones (the standing stones are slate since v2)
    'glaz_ciemny': ('#64635E', 0.97, 0.0, 0, 'Rock'),
    'glaz_jasny': ('#A3A098', 0.93, 0.0, 0, 'Rock'),
    'rowek': ('#2A303B', 0.97, 0.0, 0, 'Slate'),  # carved band around the runes (blue-black soot)
    'runa': ('#7FB8FF', 0.6, 0.0, 0.55, 'Neon'),  # dim rune light (in game Neon + Transparency 0.35)
    'runa_zew': ('#5E8FD0', 0.6, 0.0, 0.35, 'Neon'),  # the short outer runes facing the road, dimmer still
    'lupek_a': ('#5C636D', 0.95, 0.0, 0, 'Slate'),  # standing-stone slate: dark blue-grey
    'lupek_b': ('#7B7F86', 0.93, 0.0, 0, 'Slate'),  # mid grey
    'lupek_c': ('#989690', 0.9, 0.0, 0, 'Slate'),  # pale, warm weathered grey
    'lupek_d': ('#6C6A63', 0.95, 0.0, 0, 'Slate'),  # brownish grey
    'kanal': ('#7FB8FF', 0.6, 0.0, 0.4, 'Neon'),  # the channel in the paving, dimmest
    'znak': ('#7FB8FF', 0.6, 0.0, 1.5, 'Neon'),  # the ever-glowing sign on the altar
    'drewno': ('#3B2A1F', 0.88, 0.0, 0, 'Wood'),
    'metal': ('#1E1E22', 0.55, 0.6, 0, 'SmoothPlastic'),
    'okna': ('#FFB35C', 0.6, 0.0, 4.0, 'Neon'),  # warm lantern glass: the brightest thing in the frame
    'mech': ('#3F5B33', 1.0, 0.0, 0, 'Grass'),
    'porost': ('#6F7A5A', 1.0, 0.0, 0, 'Grass'),  # pale lichen on the stones
    'ziemia': ('#5F5242', 1.0, 0.0, 0, 'Ground'),
    'skala': ('#5C6168', 0.95, 0.0, 0, 'Rock'),
    'skala_ciemna': ('#4E545B', 0.95, 0.0, 0, 'Basalt'),
}
MAT_IDX = {n: i for i, n in enumerate(MATS)}

bm = bmesh.new()
FLAT = bm.faces.layers.int.new('flat')  # single-sided inlay faces (outer runes): oriented by hand, kept out of recalc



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

ZT = 2.4  # terrace top (three steps of 0.8 above the road)
RT = 12.5  # terrace radius (outer face of the retaining wall)
NPOLY = 20  # wall segments around the terrace
RS = 8.4  # radius of the stone ring
SW = 4.0  # half width of the steps
NST, DEP = 3, 1.2
DAIS_R, DAIS_H = 3.4, 0.4
ALTAR = (0.0, -0.6)
TEODOR = (0.0, 2.0)
LIGHTS = []  # (x, y, z, energy, (r, g, b)) of the three PointLights

# standing stones: angle (deg), height, width, depth, lean x, lean y, top slope, seed
# v2: the stones at -60 and 120 lean ~5 deg (shear 0.09 = tan 5.1 deg), the rest 1-2 deg
STONES = [(-120, 9.5, 2.7, 1.6, -0.03, 0.02, 0.22, 1), (-60, 10.5, 2.9, 1.7, 0.088, 0.02, -0.25, 2),
          (0, 12.0, 3.0, 1.7, -0.02, -0.03, 0.18, 3), (60, 14.0, 3.3, 1.9, 0.02, 0.035, -0.2, 4),
          (120, 12.8, 3.1, 1.8, -0.07, 0.055, 0.24, 5), (180, 11.3, 2.8, 1.6, 0.03, -0.02, -0.16, 6)]


def _ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def gfun(x, y):
    """Slope by the east gate: falls to the left (-x, 0.14 per stud), rises behind the terrace into a grassy bank
    (~3.8 studs), small undulations. The road in front (y < -16) keeps only the tilt.
    v2: a steep scarp right behind the ring (+3.2 between y 8 and 16, fading out to the sides), so the terrace reads
    as cut into the hill, not a plinth on flat grass."""
    z = 0.14 * x + (ZT + 1.4) * _ss(-4.0, 18.0, y)
    z += 3.2 * _ss(8.0, 16.0, y) * (1.0 - _ss(13.0, 26.0, abs(x)))
    z += 4.5 * _ss(15.0, 42.0, y) * (1.0 - _ss(18.0, 40.0, abs(x)))  # and the hill keeps climbing behind
    k = _ss(-16.0, -12.0, y)
    z += k * (0.35 * math.sin(x * 0.31 + 0.4) * math.cos(y * 0.23) + 0.2 * math.sin(x * 0.7 + y * 0.5))
    return z


def inside(x, y, m=0.0):
    return math.hypot(x, y) < RT + m or (abs(x) < SW + 2.0 + m and -RT - NST * DEP - 0.5 - m < y < -RT + 1)


def poly(i, r=RT):
    a = math.radians(-90 + 360.0 * (i + 0.5) / NPOLY)  # a segment is centred on the steps' axis
    return Vector((r * math.cos(a), r * math.sin(a), 0.0))


def step_gap(i):
    m = (poly(i) + poly(i + 1)) / 2
    return m.y < 0 and abs(m.x) < SW + 1.9


# ------------------------------------------------------------------------------------------------------ terrace

SCARP_R0, SCARP_R1 = RT + 0.2, RT + 3.0  # raw earth band above the back wall: from the coping out to the grass


def scarp_top(x, y):
    """Coping height of the back wall where the bank is deep (ground > ZT + 2.2 just outside), else None.
    The wall stops ~1.3 below the grass and a steep raw earth band climbs the rest (reads as a cut)."""
    a = math.atan2(y, x)
    c, s_ = math.cos(a), math.sin(a)
    g = gfun((RT + 1.3) * c, (RT + 1.3) * s_)
    if g <= ZT + 2.2:
        return None
    return max(ZT + 1.6, min(g - 1.4, ZT + 2.6))


def scarp_z(x, y):
    """Height of the earth band at (x, y) (None outside it): linear from the coping to the ground at SCARP_R1."""
    r = math.hypot(x, y)
    if not (SCARP_R0 - 0.01 <= r <= SCARP_R1 + 0.01):
        return None
    zt = scarp_top(x, y)
    if zt is None:
        return None
    c, s_ = x / r, y / r
    t = (r - SCARP_R0) / (SCARP_R1 - SCARP_R0)
    return zt + (gfun(SCARP_R1 * c, SCARP_R1 * s_) - zt) * t


def scarp(i, ztop, seed):
    """Earth band over one back-wall segment: a 2 x 2 grid of jittered quads, earth with a few rock faces."""
    r = random.Random(seed)
    a0 = math.radians(-90 + 360.0 * i / NPOLY)
    a1 = math.radians(-90 + 360.0 * (i + 1) / NPOLY)
    vv = []
    for ri, rr in enumerate((SCARP_R0, (SCARP_R0 + SCARP_R1) / 2, SCARP_R1)):
        row = []
        for ai, aa in enumerate((a0, (a0 + a1) / 2, a1)):
            x, y = rr * math.cos(aa), rr * math.sin(aa)
            t = (rr - SCARP_R0) / (SCARP_R1 - SCARP_R0)
            z = ztop + 0.02 + (gfun(SCARP_R1 * math.cos(aa), SCARP_R1 * math.sin(aa)) - ztop) * t
            if ri == 1:
                z += r.uniform(-0.15, 0.25)
            row.append(bm.verts.new((x, y, z)))
        vv.append(row)
    for ri in range(2):
        for ai in range(2):
            f = bm.faces.new((vv[ri][ai], vv[ri][ai + 1], vv[ri + 1][ai + 1], vv[ri + 1][ai]))
            f.material_index = MAT_IDX['skala' if (ri == 0 and r.random() < 0.35) else 'ziemia']


def coping(M, L, ztop, seed, y0=-0.5, y1=0.15):
    r = random.Random(seed)
    u = -0.25
    while u < L + 0.25 - 0.4:  # separate coping stones, slightly uneven
        e = min(L + 0.25, u + r.uniform(1.5, 2.5))
        block(M, u + 0.05, e - 0.05, ztop - 0.38 + r.uniform(-0.03, 0.03), ztop + r.uniform(-0.02, 0.05), y0, y1,
              r.choice(('kamien', 'kamien_ciemny', 'kamien', 'kamien_jasny')))
        u = e


def walls():
    for i in range(NPOLY):
        if step_gap(i):
            continue
        a, b = poly(i), poly(i + 1)
        L = (b - a).length
        t = (b - a).normalized()
        n = Vector((t.y, -t.x, 0.0))  # outwards
        mid = (a + b) / 2 + n * 1.3
        g = gfun(mid.x, mid.y)
        if g < ZT - 0.4:  # outer retaining wall: footing stepping with the ground, coursed blocks, coping
            M = frame(a, t, n)
            gs = [gfun(*(a + t * (L * k / 4) + n * 1.0).xy) for k in range(5)]
            glo, ghi = min(gs), max(gs)
            zb = min(ghi + 0.45, ZT - 1.0)
            block(M, -0.3, L + 0.3, glo - 1.0, ZT - 0.3, -0.8, 0.0, 'fuga', bottom=False)
            block(M, -0.35, L + 0.35, glo - 1.0, zb, 0.0, 0.6, 'kamien_ciemny', bottom=False)
            if ZT - 0.35 - zb > 0.45:
                ashlar(M, L, zb, ZT - 0.35, size=(2.3, 1.15), seed=100 + i, light=0.18, dark=0.3,
                       quoins=False, moss=0.4)
            coping(M, L, ZT, 200 + i)
        else:  # cut into the bank: a low inner wall facing the ring holds the grass, its coping is a seat
            ztop = min(max(g + 0.25, ZT + 0.7), ZT + 1.6)
            if scarp_top(mid.x, mid.y) is not None:  # v2: the deep cut behind the ring, wall + raw earth scarp
                ztop = scarp_top(mid.x, mid.y)
            ai, bi = poly(i + 1, RT - 0.5), poly(i, RT - 0.5)
            ti = (bi - ai).normalized()
            ni = Vector((ti.y, -ti.x, 0.0))  # towards the centre
            Li = (bi - ai).length
            M = frame(ai, ti, ni)
            block(M, -0.3, Li + 0.3, ZT - 0.3, ztop - 0.3, -1.0, 0.0, 'fuga', bottom=False)
            if ztop - 0.35 - ZT > 0.4:
                tall = ztop - ZT > 2.0
                ashlar(M, Li, ZT, ztop - 0.35, size=(2.7, 0.95) if tall else (2.0, 0.6), seed=300 + i,
                       light=0.45 if tall else 0.2, dark=0.15 if tall else 0.25, quoins=False, moss=0.5)
            coping(M, Li, ztop, 400 + i, y0=-0.7, y1=0.2)
            if scarp_top(mid.x, mid.y) is not None:
                scarp(i, ztop, 500 + i)
    # boulders at the foot of the tall left wall and on the bank behind
    for k, (x, y, rr, sc, mat) in enumerate(((-12.6, -6.5, 1.3, (1.3, 1.0, 0.7), 'skala'),
                                             (-13.4, -3.2, 0.9, (1.0, 1.2, 0.8), 'skala_ciemna'),
                                             (-10.5, -10.8, 0.8, (1.2, 0.9, 0.7), 'skala'),
                                             (8.5, 12.6, 1.4, (1.4, 1.0, 0.8), 'skala_ciemna'),
                                             (11.6, 9.8, 1.0, (1.0, 1.2, 0.8), 'skala'),
                                             (-4.0, 14.0, 1.1, (1.3, 1.0, 0.7), 'skala'))):
        rock((x, y, gfun(x, y) + rr * 0.25), rr, mat, sc=sc, seed=50 + k, sub=2)


def sector(r0, r1, a0, a1, z0, z1, mat, cx=0.0, cy=0.0):
    """Paving stone shaped as an annulus sector (top and four sides)."""
    pts = [(r0, a0), (r1, a0), (r1, a1), (r0, a1)]
    vb = [bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z0)) for r, a in pts]
    vt = [bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z1)) for r, a in pts]
    bm.faces.new(vt)
    for k in range(4):
        j = (k + 1) % 4
        bm.faces.new((vb[k], vb[j], vt[j], vt[k]))
    return _paint(vb + vt, mat)


def stone_pos(s):
    a = math.radians(s[0])
    return Vector((RS * math.cos(a), RS * math.sin(a), 0.0))


def floor():
    # mortar-coloured fill under the paving (the joints show it)
    ring = [poly(i, RT - 0.3) for i in range(NPOLY)]
    vt = [bm.verts.new((p.x, p.y, ZT - 0.05)) for p in ring]
    bm.faces.new(vt)
    _paint(vt, 'fuga')
    r = random.Random(17)
    rings = [DAIS_R + 0.15, 5.0, 6.6, 7.6, 9.3, 10.8, RT - 0.55]
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        n = max(8, round(2 * math.pi * (r0 + r1) / 2 / 2.3))
        off = r.uniform(0, 2 * math.pi)
        for j in range(n):
            a0 = off + 2 * math.pi * j / n + r.uniform(-0.03, 0.03)
            a1 = off + 2 * math.pi * (j + 1) / n + r.uniform(-0.03, 0.03)
            c = Vector(((r0 + r1) / 2 * math.cos((a0 + a1) / 2), (r0 + r1) / 2 * math.sin((a0 + a1) / 2), 0))
            if any((c - stone_pos(s)).length < 1.5 for s in STONES):
                continue  # the stone's own socket is there
            if c.y < -RT + 1.2 and abs(c.x) < SW:
                continue  # the landing of the steps
            gap = 0.07 / ((r0 + r1) / 2)
            q = r.random()
            mat = 'plyty' if q < 0.45 else ('plyty_jasne' if q < 0.78 else 'kamien_ciemny')
            if k == 3:
                mat = 'kamien_ciemny' if j % 2 else 'plyty'  # the ring course under the stones, darker
            zt = ZT + 0.1 + r.uniform(-0.03, 0.04)
            sector(r0 + 0.06, r1 - 0.06, a0 + gap, a1 - gap, ZT - 0.05, zt, mat)
    # sockets: a collar of dark stones around each standing stone's foot
    for s in STONES:
        p = stone_pos(s)
        for j in range(6):
            a0, a1 = 2 * math.pi * j / 6 + 0.05, 2 * math.pi * (j + 1) / 6 - 0.05
            sector(s[2] * 0.42, s[2] * 0.42 + 0.9, a0, a1, ZT - 0.05, ZT + 0.16, 'kamien_ciemny', p.x, p.y)
    # the round dais: a kerb of dressed sector stones, a paved top
    n = 14
    for j in range(n):
        a0, a1 = 2 * math.pi * j / n + 0.012, 2 * math.pi * (j + 1) / n - 0.012
        sector(DAIS_R - 0.9, DAIS_R, a0, a1, ZT, ZT + DAIS_H, 'kamien' if j % 3 else 'kamien_jasny')
        sector(DAIS_R - 0.05, DAIS_R + 0.12, a0, a1, ZT, ZT + 0.12, 'mech' if j % 4 == 1 else 'kamien_sadza')
    for j in range(7):
        a0, a1 = 2 * math.pi * j / 7 + 0.03, 2 * math.pi * (j + 1) / 7 - 0.03
        sector(0.9, DAIS_R - 0.95, a0, a1, ZT + 0.1, ZT + DAIS_H - 0.03, 'plyty' if j % 2 else 'plyty_jasne')
    cyl((0, 0, ZT + 0.1), 0.85, 0.85, DAIS_H - 0.12, 'plyty_jasne', seg=8)


def strip(a, b, z, w, h, mat):
    """Thin straight strip on the floor from a to b (xy)."""
    a, b = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
    d = b - a
    m = T(*((a + b) / 2)) @ R(math.degrees(math.atan2(d.y, d.x)), 'Z') @ S(d.length, w, h)
    return _paint(bmesh.ops.create_cube(bm, size=1.0, matrix=m)['verts'], mat)


def channel():
    """The blue channel in the paving: arcs between the stones on the ring course, six lines to the dais."""
    zc = ZT + 0.14
    for k, s in enumerate(STONES):
        a0 = math.radians(s[0])
        a1 = math.radians(STONES[(k + 1) % 6][0] if k < 5 else STONES[0][0] + 360)
        if s[0] == -120:
            continue  # no arc across the entrance
        n = 4
        da = 0.19
        for j in range(n):
            u0 = a0 + da + (a1 - a0 - 2 * da) * j / n
            u1 = a0 + da + (a1 - a0 - 2 * da) * (j + 1) / n
            p0 = (RS * math.cos(u0), RS * math.sin(u0))
            p1 = (RS * math.cos(u1), RS * math.sin(u1))
            strip(p0, p1, zc - 0.02, 0.42, 0.06, 'rowek')
            strip(p0, p1, zc + 0.02, 0.16, 0.05, 'kanal')
    for s in STONES:
        a = math.radians(s[0])
        p0 = ((DAIS_R + 0.4) * math.cos(a), (DAIS_R + 0.4) * math.sin(a))
        p1 = ((RS - 1.55) * math.cos(a), (RS - 1.55) * math.sin(a))
        strip(p0, p1, zc - 0.02, 0.42, 0.06, 'rowek')
        strip(p0, p1, zc + 0.02, 0.16, 0.05, 'kanal')


def steps():
    """Three steps up from the road; the lowest is a threshold slab just above the road."""
    treads = [(-RT - (k + 1) * DEP, -RT - k * DEP, z) for k, z in enumerate((ZT - 0.8, ZT - 1.6, 0.14))]
    for k, (ya, yb, zt) in enumerate(treads):
        box((0, (ya + yb) / 2 + 0.3, (zt - 1.5) / 2), (2 * SW, yb - ya + 0.6, zt + 1.5), 'fuga')
        r = random.Random(40 + k)
        u = -SW
        while u < SW - 0.3:
            e = min(SW, u + r.uniform(1.4, 2.4))
            if SW - e < 0.8:
                e = SW
            block(I4, u + 0.05, e - 0.05, zt - 0.2, zt + 0.08, ya + 0.05, yb - 0.02,
                  'kamien' if (k + int(u)) % 3 == 0 else 'plyty', bottom=False)
            if r.random() < 0.55:
                block(I4, u + 0.3, e - 0.3, zt + 0.08, zt + 0.13, ya + 0.05, ya + 0.35, 'kamien_ciemny', bottom=False)
            u = e
    # landing between the top step and the paving
    box((0, -RT + 0.75, ZT - 0.6), (2 * SW, 1.5, 1.1), 'fuga')
    r = random.Random(49)
    u = -SW
    while u < SW - 0.3:
        e = min(SW, u + r.uniform(1.6, 2.6))
        if SW - e < 0.8:
            e = SW
        block(I4, u + 0.05, e - 0.05, ZT - 0.1, ZT + 0.1, -RT + 0.03, -RT + 1.45, 'plyty_jasne', bottom=False)
        u = e
    yb = -RT - NST * DEP
    for s in (-1, 1):  # cheek walls stepping down, newels with lanterns at the foot
        x = s * (SW + 0.9)
        y_in = -RT + 2.0
        pts = [(y_in, gfun(x, y_in) - 1.0), (y_in, ZT + 0.9), (-RT + 0.2, ZT + 0.9), (yb + 1.4, 1.5), (yb, 1.5),
               (yb, gfun(x, yb) - 1.0)]
        prism([(yy, zz) for yy, zz in pts], 1.8, 'kamien_ciemny', T(x, 0, 0) @ R(90, 'Z'))
        for c in range(3):
            ya0 = -RT + 0.2 + (yb + 1.4 + RT - 0.2) * (c + 0.5) / 3
            za = ZT + 0.9 + (1.5 - ZT - 0.9) * (c + 0.5) / 3
            box((x, ya0, za + 0.1), (2.05, abs(yb + 1.4 + RT - 0.2) / 3 + 0.12, 0.3), 'kamien')
        box((x, (-RT + 0.2 + y_in) / 2, ZT + 1.05), (2.05, y_in + RT - 0.2 + 0.1, 0.3), 'kamien')
        rr = random.Random(int(70 + s))
        g = gfun(x, yb + 0.9)
        box((x, yb + 0.9, (g - 0.8 + 0.2) / 2), (2.3, 2.3, 1.0 - g), 'kamien_sadza')
        for k, (za, zb) in enumerate(((0.2, 1.0), (1.0, 1.75), (1.75, 2.3))):
            cbox((x + rr.uniform(-0.04, 0.04), yb + 0.9, (za + zb) / 2),
                 (2.3 - 0.06 * k, 2.3 - 0.06 * k, zb - za - 0.05),
                 'kamien_ciemny' if k != 1 else 'kamien', ch=0.12, rot=rr.uniform(-3, 3))
        cbox((x, yb + 0.9, 2.45), (2.6, 2.6, 0.3), 'kamien_ciemny', ch=0.1)
        lantern_post(x, yb + 0.9, 2.6, s)


def lantern_post(x, y, z0, s):
    limb((x, y, z0), (x, y, z0 + 4.4), 0.13, 0.1, 'metal', seg=6, smooth=False)
    box((x, y, z0 + 0.15), (0.5, 0.5, 0.3), 'metal')
    limb((x, y, z0 + 4.3), (x + s * 1.0, y, z0 + 4.3), 0.07, 0.07, 'metal', seg=4, smooth=False)
    limb((x, y, z0 + 3.7), (x + s * 0.7, y, z0 + 4.3), 0.05, 0.05, 'metal', seg=4, smooth=False)
    lx, lz = x + s * 1.0, z0 + 3.4
    box((lx, y, lz + 0.75), (0.08, 0.08, 0.35), 'metal')
    box((lx, y, lz - 0.32), (0.62, 0.62, 0.12), 'metal')
    box((lx, y, lz + 0.05), (0.52, 0.52, 0.7), 'okna')
    for dx in (-0.27, 0.27):
        for dy in (-0.27, 0.27):
            box((lx + dx, y + dy, lz + 0.05), (0.07, 0.07, 0.7), 'metal')
    cyl((lx, y, lz + 0.38), 0.48, 0.06, 0.4, 'metal', seg=4, rot=(45, 'Z'))
    LIGHTS.append((lx, y, lz, 380, (1.0, 186 / 255, 110 / 255)))  # in game Brightness 1.4 / Range 16


# ------------------------------------------------------------------------------------------------------ stones

# rune glyphs: strokes (x0, z0, x1, z1) in a 0.8 x 1.6 cell; lines and wedges only, no crossing bars
GLYPHS = [
    [(0.0, 1.5, 0.5, 1.5), (0.3, 1.1, 0.8, 1.1), (0.05, 0.75, 0.4, 0.1), (0.4, 0.1, 0.75, 0.75)],  # two offset bars over a V
    [(0.0, 1.5, 0.75, 1.5), (0.1, 0.8, 0.65, 0.8), (0.0, 0.1, 0.75, 0.1)],  # three bars
    [(0.0, 1.6, 0.4, 0.55), (0.4, 0.55, 0.8, 1.6), (0.15, 0.1, 0.65, 0.1)],  # wedge over a bar
    [(0.0, 0.9, 0.4, 1.5), (0.4, 1.5, 0.8, 0.9), (0.0, 0.1, 0.4, 0.7), (0.4, 0.7, 0.8, 0.1)],  # two stacked peaks
    [(0.15, 1.6, 0.15, 1.05), (0.65, 1.6, 0.65, 1.05), (0.0, 0.75, 0.4, 0.1), (0.4, 0.1, 0.8, 0.75)],  # ticks, V
    [(0.4, 0.0, 0.4, 1.6), (0.4, 1.4, 0.0, 1.15), (0.4, 0.95, 0.0, 0.7), (0.4, 0.5, 0.0, 0.25)],  # stem, ticks
    [(0.0, 0.3, 0.4, 1.3), (0.4, 1.3, 0.8, 0.3), (0.0, 1.6, 0.8, 1.6)],  # a peak under a bar
]


# per stone: three slate tones (dark, mid, light) so each stone has its own colouring
STONE_TONES = [('lupek_a', 'lupek_b', 'lupek_c'), ('lupek_d', 'lupek_b', 'glaz_jasny'), ('lupek_a', 'lupek_d', 'lupek_c'),
               ('lupek_a', 'lupek_b', 'glaz_jasny'), ('lupek_d', 'lupek_a', 'lupek_c'), ('lupek_a', 'lupek_d', 'lupek_b')]
# outer short runes (two glyphs each): index into GLYPHS
OUTER_GLYPHS = [(2, 6), (3, 1), (0, 5), (6, 3), (1, 2), (5, 0)]


def stone(s):
    ang, h, w, d, lx, ly, sl, seed = s
    si = STONES.index(s)
    tones = STONE_TONES[si]
    r = random.Random(seed * 13 + 1)
    p = stone_pos(s)
    sh = Matrix.Identity(4)
    sh[0][2], sh[1][2] = lx, ly
    M = T(p.x, p.y, ZT) @ R(ang - 90, 'Z') @ sh
    tpl = [(w / 2, -d * 0.3), (w / 2, d * 0.3), (w * 0.32, d / 2), (-w * 0.32, d / 2), (-w / 2, d * 0.3),
           (-w / 2, -d * 0.3), (-w * 0.32, -d / 2), (w * 0.32, -d / 2)]
    levels = [(-0.8, 1.02), (0.0, 1.04), (0.7, 1.05), (0.28 * h, 1.04), (0.5 * h, 0.95), (0.72 * h, 0.85),
              (0.9 * h, 0.78)]
    jit = [(r.uniform(-0.06, 0.06) * w, r.uniform(0.0, 0.08) if k >= 6 else r.uniform(-0.06, 0.06) * d)
           for k in range(8)]
    rings, loc = [], []
    for li, (z, sc) in enumerate(levels):
        ring, lr = [], []
        wob = r.uniform(-0.06, 0.06) * w if li >= 3 else 0.0  # the stone's axis is not quite straight
        for k, (x, y) in enumerate(tpl):
            jx, jy = jit[k]
            jx += r.uniform(-0.05, 0.05) * w
            jy += r.uniform(0.0, 0.04) if k >= 6 else r.uniform(-0.04, 0.04)
            zz = z + (r.uniform(-0.3, 0.3) if li == 2 else r.uniform(-0.1, 0.1) if li > 2 else 0.0)
            q = Vector((x * sc + jx + wob, y * sc + jy, zz))
            lr.append(q)
            ring.append(bm.verts.new(M @ q))
        rings.append(ring)
        loc.append(lr)
    # crooked crown: the rim rises and falls irregularly, one corner broken off lower (v2)
    notch = r.randrange(8)
    top = []
    for k, (x, y) in enumerate(tpl):
        zz = h + sl * x + r.uniform(-0.35, 0.35) - (0.85 if k == notch else 0.3 if k in ((notch + 1) % 8, (notch - 1) % 8) else 0.0)
        top.append(bm.verts.new(M @ Vector((x * 0.72 + jit[k][0] * 0.5, y * 0.72 + jit[k][1] * 0.5, zz))))
    rings.append(top)
    tz = [(M.inverted() @ v.co).z for v in top]
    cap = [bm.verts.new(M @ Vector((x * 0.5, y * 0.5, max(tz[k], (tz[(k + 1) % 8] + tz[k - 1]) / 2) + r.uniform(0.12, 0.3))))
           for k, (x, y) in enumerate(tpl)]
    rings.append(cap)
    # moss patches at the foot: one clump of 2-3 faces (climbing one level on one face), lichen spots higher up
    mk = r.randrange(8)
    clump = {mk, (mk + 1) % 8} | ({(mk + 2) % 8} if r.random() < 0.5 else set())
    climb = (mk + 1) % 8
    spot = r.randrange(8)
    nl = len(rings) - 1
    for li in range(nl):
        for k in range(8):
            j = (k + 1) % 8
            f = bm.faces.new((rings[li][k], rings[li][j], rings[li + 1][j], rings[li + 1][k]))
            if li == 0:
                m = 'kamien_sadza'
            elif li == 1:
                m = 'mech' if k in clump else ('kamien_sadza' if k % 2 else tones[0])
            elif li == 2:
                m = 'mech' if k == climb else tones[0]
            elif li >= nl - 1:
                m = 'mech' if (seed % 2 == 0 and k in (1, 2)) else (tones[2] if k % 2 == 0 else tones[1])
            elif k % 2 == 1:
                m = tones[0] if li <= 4 or k in (3, 5) else tones[1]  # chamfers: darker worn edges
            else:
                # big patches of the three tones: the light tone streaks down from the crown, mid on the body
                v = (li + (k // 2) * 1.7 + seed) % 3.0
                m = tones[2] if v < 1.2 else tones[1] if v < 2.5 else tones[0]
                if li == 4 and k == spot:
                    m = 'porost'
            f.material_index = MAT_IDX[m]
            f.smooth = False
    f = bm.faces.new(rings[-1])
    f.material_index = MAT_IDX['mech' if seed % 2 == 0 else 'porost']
    # a moss cushion on one side of the foot
    mp = (loc[1][mk] + loc[1][(mk + 1) % 8]) / 2
    rock(tuple(M @ Vector((mp.x * 1.08, mp.y * 1.08, 0.12))), 0.55, 'mech', sc=(1.4, 1.0, 0.45), seed=700 + seed,
         sub=0)

    # inward face plane depth at height z (taper of the template)
    def face_y(z):
        for (za, sa), (zb, sb) in zip(levels, levels[1:]):
            if za <= z <= zb:
                t = (z - za) / (zb - za)
                return -(d / 2) * (sa + (sb - sa) * t)
        return -(d / 2) * levels[-1][1]
    # rune column on the inner face: a carved dark band, inlaid strokes
    nglyph = max(3, min(5, int((h - 3.5) / 2.1)))
    z = 2.4
    order = list(range(len(GLYPHS)))
    r.shuffle(order)
    for gi in range(nglyph):
        g = GLYPHS[order[gi % len(order)]]
        yf = face_y(z + 0.8)
        box((0, yf + 0.03, z + 0.8), (1.25, 0.16, 2.05), 'rowek', M=M)
        for (x0, z0, x1, z1) in g:
            a, b = Vector((x0 - 0.4, z0)), Vector((x1 - 0.4, z1))
            dd = b - a
            L = dd.length + 0.14
            mm = M @ T((a.x + b.x) / 2, yf - 0.06, z + (a.y + b.y) / 2) @ R(-math.degrees(math.atan2(dd.y, dd.x)), 'Y') \
                @ S(L, 0.14, 0.15)
            _paint(bmesh.ops.create_cube(bm, size=1.0, matrix=mm)['verts'], 'runa')
        z += 2.1
    outer_runes(M, loc, levels, ang, OUTER_GLYPHS[si])
    LIGHTS  # runes are Neon only, no PointLight


def outer_runes(M, loc, levels, ang, glyphs):
    """v2: a short rune (two glyphs, dimmer Neon) on the outer face that looks most towards the road (-y):
    the outer face (local +y) of the front stones, the side face (local +x or -x) of the others. Flat inlays
    (front quads) 0.05 proud of the real surface, read from the stone's own rings, on a dark carved band."""
    road = Vector((0.0, -1.0))
    cands = {'+y': (2, 3), '+x': (0, 1), '-x': (4, 5)}
    dirs = {'+y': math.radians(ang), '+x': math.radians(ang - 90), '-x': math.radians(ang + 90)}
    side = max(dirs, key=lambda c: Vector((math.cos(dirs[c]), math.sin(dirs[c]))).dot(road))
    ka, kb = cands[side]
    zs = [lv[0] for lv in levels]

    def surf(z):  # (centre along the face, depth of the face plane) at height z, local coords
        li = max(0, min(len(zs) - 2, max(i for i in range(len(zs)) if zs[i] <= z)))
        t = (z - zs[li]) / (zs[li + 1] - zs[li])
        pa = loc[li][ka].lerp(loc[li + 1][ka], t)
        pb = loc[li][kb].lerp(loc[li + 1][kb], t)
        c = (pa + pb) / 2
        return (c.x, c.y) if side == '+y' else (c.y, c.x)

    def P(u, z, off):  # u along the face (left to right seen from outside), z up
        cu, cd = surf(z)
        if side == '+y':
            return M @ Vector((cu - u, cd + off, z))
        if side == '+x':
            return M @ Vector((cd + off, cu + u, z))
        return M @ Vector((cd - off, cu - u, z))

    def face(pts, off, mat):  # pts: (u, z) counter-clockwise seen from outside
        vs = [bm.verts.new(P(u, z, off)) for u, z in pts]
        f = bm.faces.new(vs)
        f.normal_update()
        zc = sum(z for _, z in pts) / len(pts)
        if f.normal.dot(P(0, zc, 1.0) - P(0, zc, 0.0)) < 0:
            f.normal_flip()
        f[FLAT] = 1
        _paint(vs, mat)

    def column(u0, u1, z0, z1, off, mat):  # split at the stone's levels so it follows the surface
        cuts = [z0] + [z for z in zs if z0 < z < z1] + [z1]
        for za, zb in zip(cuts, cuts[1:]):
            face([(u0, za), (u1, za), (u1, zb), (u0, zb)], off, mat)

    sc = 0.75
    z0 = 3.0
    hw = 0.5 if side == '+y' else 0.4
    column(-hw, hw, z0 - 0.25, z0 + 2 * 1.6 * sc + 0.45, 0.03, 'rowek')
    for gi, g in enumerate(glyphs):
        zb = z0 + (1 - gi) * 1.6 * sc + gi * 0.0 + (0.2 if gi == 0 else 0.0)
        for (x0, y0, x1, y1) in GLYPHS[g]:
            a = Vector(((x0 - 0.4) * sc, zb + y0 * sc))
            b = Vector(((x1 - 0.4) * sc, zb + y1 * sc))
            dv = (b - a)
            n = Vector((-dv.y, dv.x)).normalized() * 0.065
            e = dv.normalized() * 0.05
            a2, b2 = a - e, b + e
            pts = (a2 - n, b2 - n, b2 + n, a2 + n)
            face([(q.x, q.y) for q in pts], 0.055, 'runa_zew')


def altar():
    ax, ay = ALTAR
    z0 = ZT + DAIS_H - 0.03
    r = random.Random(81)
    for dx in (-1.35, 1.35):  # two squat support stones (a low dolmen)
        cbox((ax + dx, ay + r.uniform(-0.1, 0.1), z0 + 0.8), (1.1, 1.9, 1.6), 'glaz_ciemny', ch=0.15,
             rot=r.uniform(-6, 6))
        box((ax + dx, ay, z0 + 0.12), (1.3, 2.1, 0.25), 'mech')
    TOP = z0 + 1.6 + 0.6
    cbox((ax, ay, z0 + 1.9), (4.5, 2.6, 0.62), 'glaz', ch=0.18, rot=2.5)
    cbox((ax + 0.08, ay - 0.05, z0 + 1.58), (4.3, 2.4, 0.08), 'glaz_ciemny', ch=0.03, rot=2.5)
    zs = TOP + 0.01
    # the sign: two rings, three wedges between them pointing in, three short lines out
    M = T(ax, ay, zs) @ R(2.5, 'Z')
    for (r0, r1, n) in ((0.98, 1.12, 16), (0.36, 0.48, 10)):
        for j in range(n):
            a0, a1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
            pts = [(r0, a0), (r1, a0), (r1, a1), (r0, a1)]
            vb = [bm.verts.new(M @ Vector((rr * math.cos(a), rr * math.sin(a), 0.0))) for rr, a in pts]
            vt = [bm.verts.new(M @ Vector((rr * math.cos(a), rr * math.sin(a), 0.05))) for rr, a in pts]
            bm.faces.new(vt)
            bm.faces.new((vb[0], vb[1], vt[1], vt[0]))
            bm.faces.new((vb[2], vb[3], vt[3], vt[2]))
            bm.faces.new((vb[1], vb[2], vt[2], vt[1]))
            bm.faces.new((vb[3], vb[0], vt[0], vt[3]))
            _paint(vb + vt, 'znak')
    for k in range(3):
        a = math.radians(90 + 120 * k)
        ca, sa = math.cos(a), math.sin(a)
        pa = [(0.92, 0.22), (0.92, -0.22), (0.56, 0.0)]  # wedge (radius, tangential offset)
        pts = [(rr * ca - tt * sa, -(rr * sa + tt * ca)) for rr, tt in pa]  # prism's local XZ: y flips
        prism(pts, 0.05, 'znak', M @ T(0, 0, 0.025) @ R(90, 'X'))
        b = math.radians(150 + 120 * k)
        p0 = M @ Vector((1.25 * math.cos(b), 1.25 * math.sin(b), 0.025))
        p1 = M @ Vector((1.75 * math.cos(b), 1.75 * math.sin(b), 0.025))
        d = p1 - p0
        mm = T(*((p0 + p1) / 2)) @ R(math.degrees(math.atan2(d.y, d.x)), 'Z') @ S(d.length, 0.11, 0.05)
        _paint(bmesh.ops.create_cube(bm, size=1.0, matrix=mm)['verts'], 'znak')
    # weathering: moss on the slab's back edge, lichen spots
    box((ax + 0.3, ay + 1.22, TOP - 0.25), (3.2, 0.12, 0.35), 'mech', rot=(2.5, 'Z'))
    box((ax - 1.9, ay - 0.4, TOP - 0.2), (0.12, 1.3, 0.3), 'porost', rot=(2.5, 'Z'))
    LIGHTS.append((ax, ay, TOP + 2.2, 420, (127 / 255, 184 / 255, 1.0)))  # in game Brightness 1.0 / Range 18


def scatter():
    """Small life: a fallen chip of a stone, pebbles by the stones, tufts of moss in the paving joints."""
    rock((5.6, -4.6, ZT + 0.35), 0.7, 'glaz', sc=(1.6, 0.8, 0.5), seed=91, sub=1)
    rock((-9.0, 2.8, ZT + 0.25), 0.45, 'glaz_ciemny', sc=(1.3, 1.0, 0.6), seed=92, sub=1)
    r = random.Random(93)
    for k in range(14):
        a = r.uniform(0, 2 * math.pi)
        rr = r.uniform(4.2, RT - 1.0)
        x, y = rr * math.cos(a), rr * math.sin(a)
        if any((Vector((x, y, 0)) - stone_pos(s)).length < 1.8 for s in STONES):
            continue
        box((x, y, ZT + 0.12), (r.uniform(0.5, 1.2), 0.18, 0.06), 'mech', rot=(math.degrees(a) + 90, 'Z'))


def build():
    walls()
    floor()
    channel()
    steps()
    for s in STONES:
        stone(s)
    altar()
    scatter()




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
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if not f[FLAT]])
    sc = bpy.context.scene
    col = bpy.data.collections.new('krag_kamieni')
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
        me.materials.append(make_material('krag_' + name, hx, ro, mt, em))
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
        print('LIGHT', tuple(round(c, 2) for c in l[:4]), tuple(round(c, 2) for c in l[4]))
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
    zs = scarp_z(x, y)
    if zs is not None:
        return zs
    if inside(x, y, 0.4):
        z = min(z, ZT - 0.3) if math.hypot(x, y) < RT + 0.4 else min(z, 0.0)
    d = math.hypot(x, y - 5)
    z += 12.0 * _ss(55.0, 170.0, d) * (0.55 + 0.45 * math.sin(x * 0.021 + 0.6) * math.cos(y * 0.018))
    z += 0.8 * math.sin(x * 0.11) * math.cos(y * 0.09) * _ss(35.0, 70.0, d)
    return z


def road(x, y):
    return -27.0 < y < -RT - NST * DEP - 0.2 and abs(x) < 80


def scenery(sc):
    """Render-only surroundings: the cobbled road from the east gate (+x) into town, the grassy bank behind,
    rolling hills with pines, distant snowy peaks, town houses, a stand-in for Teodor behind the altar (for scale)."""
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
    N = 150
    xs = [-300 + 600 * i / N for i in range(N + 1)]
    ys = [-250 + 650 * j / N for j in range(N + 1)]
    vv = [[g.verts.new((x, y, far(x, y) - 0.08)) for x in xs] for y in ys]
    for j in range(N):
        for i in range(N):
            g.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    obj('terrain', g, haze_material('grass', '#3F5B36', 1.0, dist=900.0, haze='#3A4A6A'))
    r = random.Random(4)
    cb = [bmesh.new(), bmesh.new()]
    for i in range(-60, 61):
        for j in range(0, 9):
            x = i * 1.3 + (0.65 if j % 2 else 0) + r.uniform(-0.15, 0.15)
            y = -RT - NST * DEP - 0.9 - j * 1.25
            if not road(x, y):
                continue
            bmesh.ops.create_cube(cb[r.random() < 0.35], size=1.0,
                                  matrix=T(x, y, gfun(x, y) + 0.02) @ R(r.uniform(-6, 6), 'Z') @ S(1.15, 1.05, 0.22))
    obj('cobbles0', cb[0], haze_material('cob0', '#7E7B76', 0.9))
    obj('cobbles1', cb[1], haze_material('cob1', '#6A6762', 0.9))
    gb = bmesh.new()
    for j in range(9):
        for i in range(-62, 62):
            x0, x1 = i * 1.3, (i + 1) * 1.3
            y0, y1 = -RT - NST * DEP - 0.3 - (j + 1) * 1.25, -RT - NST * DEP - 0.3 - j * 1.25
            vs = [gb.verts.new((x, y, gfun(x, y) - 0.02)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            gb.faces.new(vs)
    obj('cobble_bed', gb, haze_material('cobbed', '#45433F', 0.95))
    tg = [bmesh.new(), bmesh.new()]
    for k in range(3600):
        a = r.uniform(0, 2 * math.pi)
        d = RT + 0.8 + r.expovariate(1 / 30.0)
        x, y = math.cos(a) * d, math.sin(a) * d
        if inside(x, y, 1.2) or road(x, y + 1.0) or d > 170 or scarp_z(x * (d - 0.8) / d, y * (d - 0.8) / d) is not None:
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
    # town hints: house blocks with lit windows across the road and behind the bank; the gate towers far right
    hm = haze_material('house', '#CFC7B6', 0.9, dist=500.0, haze='#3A4A6A')
    rm = haze_material('roof', '#343B47', 0.85, dist=500.0, haze='#3A4A6A')
    sm = haze_material('wallst', '#8E8C88', 0.9, dist=500.0, haze='#3A4A6A')
    wm = make_material('win', '#FFB35C', 0.6, 0, 6.0)
    hb, rb, wb, gw = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    for (x, y, w, d, hh, rot) in ((-30, 36, 12, 9, 9, 8), (-8, 42, 11, 9, 10, -4), (16, 40, 13, 9, 9, 3),
                                  (-40, -50, 12, 9, 9, 182), (-16, -54, 11, 9, 10, 176), (-62, -46, 12, 9, 9, 180),
                                  (-52, 10, 10, 12, 10, 95)):
        zg = far(x, y) - 1.0
        M = T(x, y, zg) @ R(rot, 'Z')
        bmesh.ops.create_cube(hb, size=1.0, matrix=M @ T(0, 0, hh / 2) @ S(w, d, hh))
        bmesh.ops.create_cone(rb, cap_ends=True, segments=4, radius1=max(w, d) * 0.78, radius2=0.0,
                              depth=hh * 0.8, matrix=M @ T(0, 0, hh + hh * 0.4) @ R(45, 'Z') @ S(w / max(w, d), d / max(w, d), 1))
        for wx in (-w / 3, w / 3):
            bmesh.ops.create_cube(wb, size=1.0, matrix=M @ T(wx, -d / 2 - 0.05, hh * 0.55) @ S(1.4, 0.2, 2.0))
    for gy in (-8.0, -34.0):  # east gate towers (the gate is ~20 studs to +x)
        zg = gfun(40, gy) - 1.0
        bmesh.ops.create_cone(gw, cap_ends=True, segments=10, radius1=6.5, radius2=6.0, depth=24,
                              matrix=T(46, gy, zg + 12))
        bmesh.ops.create_cone(rb, cap_ends=True, segments=10, radius1=7.4, radius2=0, depth=10, matrix=T(46, gy, zg + 29))
        bmesh.ops.create_cube(wb, size=1.0, matrix=T(39.6, gy, zg + 14) @ S(0.2, 1.2, 2.0))
    bmesh.ops.create_cube(gw, size=1.0, matrix=T(46, -21, gfun(40, -21) + 17) @ S(10, 14, 10))
    obj('houses', hb, hm)
    obj('roofs', rb, rm)
    obj('gate', gw, sm)
    obj('windows', wb, wm)
    pine_mats = [haze_material('pine%d' % k, c, 1.0, dist=900.0, haze='#3A4A6A') for k, c in
                 enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    rock_m = haze_material('peak', '#4E545B', 0.95, dist=1400.0, haze='#3A4A6A')
    snow_m = haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0')
    pines = [bmesh.new() for _ in range(3)]
    for k in range(90):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(45, 240)
        x, y = math.cos(a) * d, math.sin(a) * d + 30
        if (y < -10 and abs(x) < 80) or (x > 20 and abs(y) < 60):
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
                          (1100, 700, 380, 240), (-1150, 650, 360, 250), (40, 1500, 640, 360), (-1200, -300, 450, 280)):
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
    # Teodor stand-in (blocky R15-like figure, 5.6 studs, long slate-blue robe, hood): only for scale
    cp = bmesh.new()
    cx, cy = TEODOR
    zf = ZT + DAIS_H
    for (c, s) in (((cx, cy, zf + 1.3), (1.9, 1.0, 2.6)), ((cx, cy, zf + 3.3), (1.9, 1.0, 1.8)),
                   ((cx - 1.35, cy - 0.3, zf + 3.1), (0.75, 0.8, 1.95)), ((cx + 1.35, cy - 0.5, zf + 3.4), (0.75, 0.8, 1.7)),
                   ((cx, cy, zf + 4.85), (1.1, 1.1, 1.2))):
        bmesh.ops.create_cube(cp, size=1.0, matrix=T(*c) @ S(*s))
    obj('teodor_standin', cp, make_material('teo', '#2F4652', 0.85, 0.0, 0))
    hd = bmesh.new()
    bmesh.ops.create_cube(hd, size=1.0, matrix=T(cx, cy + 0.12, zf + 5.0) @ S(1.35, 1.25, 1.35))
    bmesh.ops.create_cube(hd, size=1.0, matrix=T(cx + 2.1, cy - 0.6, zf + 3.0) @ S(0.18, 0.18, 6.0))  # staff
    obj('teodor_hood', hd, make_material('teo_h', '#1E2A44', 0.9, 0, 0))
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
    sun_d.energy = 1.5
    sun_d.angle = math.radians(2.0)
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(8), math.radians(-30)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    for k, (x, y, z, e, c) in enumerate(LIGHTS):
        ld = bpy.data.lights.new('pl%d' % k, 'POINT')
        ld.energy = e
        ld.color = c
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
        1: ((22.0, -23.0, gfun(22.0, -23.0) + 5.2), (-1.5, 0.5, 6.5), 20),  # player's eyes, just in from the gate
        2: ((-14.0, -46.0, 38.0), (0.0, 0.0, 4.5), 30),  # game camera ~35 deg down
        3: ((1.8, -10.8, ZT + 4.6), (-0.3, 0.6, ZT + 3.2), 24),  # close: altar sign, Teodor, runes on the back stones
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
