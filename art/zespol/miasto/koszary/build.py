"""miasto.koszary v6: "Dziedziniec Zelaznej Przysiegi", the Warrior's place in Vaelthorn (next to the Donzon).

v6 (R25, statue): the knight reads as KNEELING from the stairs (turned to show the kneeling side, knee apart, shin in the
open), faceted plate in two steels, no nasal and no quillons, a plinth top of eight slabs, the left stair brazier moved out.

v5 (R25, seen in the game: only 29 studs high, the black statue melted into the keep behind it): the pavilion grows into
a KEEP of 56 studs (tall shaft, stone fighting gallery on corbels, four corner turrets, a set-back top storey under a
steep hipped roof, crimson banners, eight more warm windows). The knight is 20% smaller, pale steel with a stone cloak,
and rests his sword aslant over the right shoulder (short quillons bent to the blade: no cross from any side). Paving:
closed slabs with narrow joints, no gaps at the stairs, every open piece oriented by hand (Roblox draws one side only).
No crosses anywhere: window bars, arms, shields, practice swords, dummies.

v4 (owner: "a square at the back, e.g. a training yard"): v3 plus the TRAINING YARD behind the barracks, on a higher
terrace (z +3) cut into the hillside that keeps rising behind the plot. A vaulted gate passage through the west part
of the back wing (six steps inside) leads up from the courtyard. The yard is packed sand with a paved strip along the
wing; its sides stand proud of the slope at the front (palisade on a retaining wall) and turn into stepped retaining
walls holding the hill at the back; the back wall (z 8) is a cut into the hill with buttresses. In the yard: a quintain
(turning Saracen with a shield and a sandbag) in a ring of trampled earth, a row of five straw men, six pell posts,
a balance beam / hurdles / scaling wall course, two throwing butts with javelins, a lean-to with water barrels and
a trough, a weapon rack, and the instructor's tower with a drum, a horn, a banner and a brazier; two banner poles.

v3 (critic 3.8/5): the barracks stand on a real hillside, on two terraces: the open courtyard (z 0) and a paved
forecourt (z -4.5), each reached by a flight of nine steps from the street (z -9.5). Retaining walls of small coursed
blocks step down with the ground (footings follow the slope), rocks and tall grass at their feet. The statue moved
to the back against the pavilion on a low 3-stud plinth, so most of the courtyard is open: a raised sand ring
(12 studs), three dummies and two weapon racks in clear view from the stairs. The kneeling knight is dark iron
(#4A4D52) with only a faint grey-green bloom: left knee on the plinth, right knee raised, both gauntlets on the
pommel of an upright sword driven into the stone, rounded armour in lames, a cloak pooling behind; turned 25 deg
so his kneeling side faces the approach. Fire baskets hold a low bed of embers and soft teardrop flames.
Light: style C "cold dusk" (docs/wyglad/STYL.md).

1 stud = 1 Blender unit, Z up in Blender (the GLB is Y up: Blender -Y, the stairs/street side, becomes glTF +Z).
Courtyard paving at z = 0, forecourt z = -4.5, street z = -9.5. One mesh per Roblox material: every object is named
`<part>__<RobloxMaterial>` (one MeshPart with one material and one colour after import).

python3 art/zespol/miasto/koszary/build.py [--no-render] [--shots 1,2,3] [--samples 32] [--res 1280x800]
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v06'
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
    'fuga': ('#45433F', 0.97, 0.0, 0, 'Slate'),  # mortar behind the blocks
    'kamien': ('#8E8C88', 0.92, 0.0, 0, 'Slate'),
    'kamien_ciemny': ('#5E5C59', 0.94, 0.0, 0, 'Slate'),
    'kamien_jasny': ('#A7A49D', 0.9, 0.0, 0, 'Slate'),
    'kamien_sadza': ('#3A3936', 0.97, 0.0, 0, 'Slate'),
    'plyty': ('#76736E', 0.92, 0.0, 0, 'Slate'),
    'plyty_jasne': ('#8C8982', 0.9, 0.0, 0, 'Slate'),
    'dach': ('#343B47', 0.78, 0.0, 0, 'Slate'),
    'dach_b': ('#2D333E', 0.8, 0.0, 0, 'Slate'),
    'dach_listwy': ('#252A33', 0.85, 0.0, 0, 'Slate'),
    'drewno': ('#3B2A1F', 0.88, 0.0, 0, 'Wood'),
    'deski': ('#2E2017', 0.9, 0.0, 0, 'WoodPlanks'),
    'okiennice': ('#2F4652', 0.88, 0.0, 0, 'WoodPlanks'),
    'metal': ('#1E1E22', 0.55, 0.6, 0, 'SmoothPlastic'),
    'sztandar': ('#1E2A44', 0.95, 0.0, 0, 'Fabric'),
    'sztandar_czerwony': ('#8E2428', 0.95, 0.0, 0, 'Fabric'),  # v5: the Warriors' crimson
    'sztandar_kraj': ('#55282A', 0.95, 0.0, 0, 'Fabric'),
    'zloto': ('#C9A050', 0.45, 0.8, 0, 'SmoothPlastic'),
    'braz': ('#A0A6AB', 0.55, 0.3, 0, 'Metal'),  # v5: pale steel of the statue
    'patyna': ('#4F5963', 0.7, 0.2, 0, 'CorrodedMetal'),  # v6: the second, darker steel of the statue; the plaque
    'szklo': ('#1A1C23', 0.4, 0.0, 0, 'SmoothPlastic'),
    'okna': ('#FFB35C', 0.6, 0.0, 7.0, 'Neon'),
    'zar': ('#FF7A30', 0.9, 0.0, 1.8, 'Neon'),
    'ogien': ('#FF9A45', 0.9, 0.0, 1.3, 'Neon'),
    'piasek': ('#A79E86', 1.0, 0.0, 0, 'Sand'),
    'sloma': ('#8C7650', 0.97, 0.0, 0, 'Fabric'),
    'plotno': ('#6E6556', 0.97, 0.0, 0, 'Fabric'),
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
    mid = sum(p, Vector()) / 8.0
    for f in fs:
        nf = bm.faces.new(f)
        nf.normal_update()
        if nf.normal.dot(nf.calc_center_median() - mid) < 0:
            nf.normal_flip()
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
    M3 = M.to_3x3()

    def add(vs, out):
        f = bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(M3 @ Vector(out)) < 0:
            f.normal_flip()

    if back:
        add(fa, (0, -1, 0))
    add(list(reversed(fb)), (0, 1, 0))
    n = len(pts)
    ccw = 1 if sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) > 0 else -1
    for i in range(n if sides else 0):
        j = (i + 1) % n
        add((fa[i], fb[i], fb[j], fa[j]), (ccw * (pts[j][1] - pts[i][1]), 0, -ccw * (pts[j][0] - pts[i][0])))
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


def orient_closed():
    """Outward normals of the closed pieces (mirrored frames turn them inside out); open pieces (blocks without a back,
    lone slabs, the ground) were oriented when they were made and are left alone. Call before remove_doubles."""
    seen, closed = set(), []
    for f0 in bm.faces:
        if f0 in seen:
            continue
        isl, st, ok = [], [f0], True
        seen.add(f0)
        while st:
            f = st.pop()
            isl.append(f)
            for e in f.edges:
                if len(e.link_faces) != 2:
                    ok = False
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        st.append(g)
        if ok:
            closed += isl
    bmesh.ops.recalc_face_normals(bm, faces=closed)


def frustum(a, b, z0, z1, mat, c=(0.0, 0.0)):
    """Closed four-sided slab between the rectangles of half sizes a (at z0) and b (at z1), centred on c."""
    lo = [bm.verts.new((c[0] + sx * a[0], c[1] + sy * a[1], z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hi = [bm.verts.new((c[0] + sx * b[0], c[1] + sy * b[1], z1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return _paint(lo + hi, mat)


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
           quoins=True, moss=0.05, keep=1.0, tops=True):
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


def voussoir_arch(M, w, spring, ring=0.9, n=9, depth=0.6, y0=0.0, mats=('kamien_jasny', 'kamien')):
    """Semicircular arch of wedge stones (klince) with a larger, protruding keystone."""
    ri = w / 2
    g = 0.035
    for k in range(n):
        a0 = math.pi * k / n + g
        a1 = math.pi * (k + 1) / n - g
        key = k == n // 2
        ro = ri + ring + (0.45 if key else 0.0)
        pts = [(ri * math.cos(a0), spring + ri * math.sin(a0)), (ro * math.cos(a0), spring + ro * math.sin(a0)),
               (ro * math.cos(a1), spring + ro * math.sin(a1)), (ri * math.cos(a1), spring + ri * math.sin(a1))]
        prism(list(reversed(pts)), depth + (0.25 if key else 0.0), 'kamien_jasny' if key else mats[k % 2], M,
              y0=y0, back=False)


def merlon(M, u, z, w=1.6, h=1.9, d=1.2, slit=False):
    slit = False  # budget: slits only read up close
    """Merlon with a gabled coping cap (daszek) and a drip slab."""
    box((u, 0, z + h / 2), (w, d, h), 'kamien', M)
    cap = M @ T(u, 0, 0) @ R(90, 'Z')
    prism([(-(d + 0.3) / 2, z + h), ((d + 0.3) / 2, z + h), (0, z + h + 0.65)], w + 0.3,
          'kamien_ciemny', cap)
    if slit:
        box((u, -d / 2 - 0.02, z + h * 0.45), (0.3, 0.1, h * 0.55), 'kamien_sadza', M)


def parapet(M, L, z, h=1.3, d=1.2, w=1.6, gap=1.1, merlon_h=1.9):
    """Low wall with a coping and capped merlons; M local x along the wall, y outwards, z = walk level."""
    box((L / 2, 0, z + h / 2), (L, d, h), 'kamien', M)
    box((L / 2, 0, z + h + 0.1), (L + 0.2, d + 0.35, 0.2), 'kamien_jasny', M)
    k = int((L + gap) // (w + gap))
    span = k * w + (k - 1) * gap
    u0 = (L - span) / 2 + w / 2
    for i in range(k):
        merlon(M, u0 + i * (w + gap), z + h + 0.2, w, merlon_h, d, slit=(i % 2 == 1))


# ------------------------------------------------------------------------------------------------------ cloth, signs

SHIELD = [(-1.0, 1.0), (1.0, 1.0), (1.0, 0.15), (0.75, -0.5), (0.0, -1.15), (-0.75, -0.5), (-1.0, 0.15)]


def emblem(M, size, depth=0.14, field='sztandar_kraj', charge='zloto'):
    """Warrior's arms: a heater shield with two chevrons, in local XZ, front towards local -Y."""
    prism([(x * size, z * size) for x, z in SHIELD], depth, field, M)
    S2 = M @ T(0, -depth * 0.7, 0)
    for z in (0.35, -0.2):  # two chevrons (v5: the upright sword read as a cross)
        prism([(x * size, (z + dz) * size) for x, dz in ((-0.72, -0.3), (0.0, 0.12), (0.72, -0.3), (0.72, -0.02),
                                                         (0.0, 0.4), (-0.72, -0.02))], depth * 0.4, charge, S2)


def banner(top, t, n, w, h, seed=0.0, arms=True, mats=('sztandar_czerwony', 'sztandar_kraj', 'zloto')):
    """Crimson (v5; was navy) banner with a dirty lower hem and an oxblood edge, iron rod, swallowtail, Warrior's arms."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    top = Vector(top)
    up = Vector((0, 0, 1))

    def P(u, v):
        x = (u - 0.5) * w
        z = -v * h
        if v > 0.86:
            k = (v - 0.86) / 0.14
            z += (1 - abs(u - 0.5) * 2) * k * 0.14 * h
        wave = math.sin(u * math.pi * 2 + seed) * 0.1 * w * (0.3 + v) + math.sin(v * 5 + seed) * 0.04 * w
        return top + t * x + n * (0.2 + wave * 0.5) + up * z

    sheet(lambda u, v: P(u, v * 0.8), 2, 4, 0.12, mats[0])
    sheet(lambda u, v: P(u, 0.8 + v * 0.2), 3, 1, 0.12, mats[1])
    sheet(lambda u, v: P(u, 0.06 + v * 0.05) + n * 0.04, 3, 1, 0.05, mats[2])  # gold band under the rod
    limb(top - t * (w / 2 + 0.5) + n * 0.2, top + t * (w / 2 + 0.5) + n * 0.2, 0.12, 0.12, 'metal', seg=6)
    c = P(0.5, 0.38)
    if arms:
        emblem(frame(c + n * 0.42, -t, -n), w * 0.26, 0.3)


def lantern(M, u, z):
    """Wall lantern on an iron bracket (front towards local +y)."""
    box((u, 0.5, z + 0.9), (0.18, 1.0, 0.18), 'metal', M)
    box((u, 1.0, z + 0.25), (0.1, 0.1, 1.2), 'metal', M)
    box((u, 1.0, z - 0.3), (0.6, 0.6, 0.15), 'metal', M)
    box((u, 1.0, z + 0.05), (0.42, 0.42, 0.55), 'okna', M)
    cyl((0, 0, 0), 0.5, 0.05, 0.45, 'metal', seg=4, M=M @ T(u, 1.0, z + 0.33) @ R(45, 'Z'))


# ------------------------------------------------------------------------------------------------------ facades

H1, H2 = 8.5, 16.0  # upper floor line, eaves (wall top)


def window(M, u, sill, w, h, lit, shutters=None):
    if shutters is None:
        shutters = sill < 5.0  # shutters on the ground floor only
    spring = h - w / 2
    m = M @ T(u, 0, sill)
    prism(opening_pts(w, spring, seg=3), 0.1, 'okna' if lit else 'szklo', m, y0=0.0, back=False, sides=False)
    for x in ((-w / 6, w / 6) if w > 2.1 else (0.0,)):  # uprights only (v5: no crossed bars)
        block(m, x - 0.08, x + 0.08, 0.0, h - (0.25 if x else 0.0), 0.1, 0.24, 'drewno', bottom=False)
    prism(arch_pts(w, spring, 0.42, seg=3), 0.5, 'kamien_jasny', m, y0=0.0, back=False)
    block(m, -w / 2 - 0.55, w / 2 + 0.55, -0.4, -0.04, 0.0, 0.7, 'kamien_jasny')
    if shutters:
        for s in (-1, 1):
            u0, u1 = sorted((s * (w / 2 + 0.55), s * (w / 2 + 0.55 + w * 0.5)))
            block(m, u0, u1, 0.1, spring + 0.2, 0.25, 0.42, 'okiennice')
    return (u - w / 2 - (1.6 + w * 0.5 if shutters else 0.5), u + w / 2 + (1.6 + w * 0.5 if shutters else 0.5),
            sill - 0.45, sill + h + 0.5)


def door(M, u, w=3.8, h=6.8, lamp=True, lit=False, leaf=True):
    spring = h - w / 2
    m = M @ T(u, 0, 0)
    if leaf:
        prism(opening_pts(w, spring), 0.2, 'okna' if lit else 'deski', m, y0=0.0, back=False, sides=False)
    if leaf and not lit:  # iron straps (the planks come from the WoodPlanks material)
        for zz in (spring * 0.25, spring * 0.75):
            block(m, -w * 0.46, w * 0.46, zz - 0.11, zz + 0.11, 0.2, 0.3, 'metal', bottom=False)
    for s in (-1, 1):  # jamb stones, alternately long and short
        zz = 0.0
        k = 0
        while zz < spring - 0.2:
            hh = min(1.3, spring - zz)
            wide = 1.15 if k % 2 == 0 else 0.75
            u0 = s * w / 2
            block(m, min(u0, u0 + s * wide), max(u0, u0 + s * wide), zz + 0.05, zz + hh - 0.05, 0.0, 0.62,
                  'kamien_jasny' if k % 2 == 0 else 'kamien')
            zz += hh
            k += 1
    voussoir_arch(m, w, spring, ring=1.0, n=9, depth=0.62)
    box((0, 0.9, 0.12), (w + 2.4, 1.8, 0.24), 'kamien_jasny', m)
    if lamp:
        lantern(M, u + w / 2 + 1.7, spring + 0.3)
    return (u - w / 2 - 1.3, u + w / 2 + (2.3 if lamp else 1.3), -1.0, spring + w / 2 + 1.6)


def facade(origin, t, n, L, items, seed, H=H2, size=(4.4, 2.1), courses=True, light=0.2, keep=1.0, tops=True,
           dark=0.25):
    """items: ('w', u, lit_ground, lit_upper) / ('d', u) / ('dw', u, lit_upper) / ('s', u) slits / ('W', u, sill, w, h, lit)."""
    M = frame(origin, t, n)
    holes = []
    gaps = []
    foot = []  # openings at the ground: the plinth course stops there (v5)
    for it in items:
        k = it[0]
        if k in ('g', 'd', 'dw'):
            foot.append((it[1] - (GW if k == 'g' else 3.8) / 2, it[1] + (GW if k == 'g' else 3.8) / 2))
        if k == 'g':  # open gate (passage), from the courtyard / from the yard: ('g', u, height)
            holes.append(door(M, it[1], w=GW, h=it[2], leaf=False))
            gaps.append((it[1] - GW / 2 - 1.3, it[1] + GW / 2 + 1.3))
        elif k == 'w':
            holes.append(window(M, it[1], 2.4, 2.3, 4.2, it[2]))
            holes.append(window(M, it[1], H1 + 1.6, 2.3, 4.0, it[3]))
        elif k == 'd':
            holes.append(door(M, it[1]))
        elif k == 'dw':
            holes.append(door(M, it[1]))
            holes.append(window(M, it[1], H1 + 1.6, 2.3, 4.0, it[2]))
        elif k == 's':
            for zz, lit in ((3.6, False), (H1 + 2.6, it[2] if len(it) > 2 else False)):
                u = it[1]
                block(M, u - 0.45, u + 0.45, zz, zz + 2.2, 0.0, 0.08, 'okna' if lit else 'szklo', bottom=False,
                      sides=False)
                block(M, u - 1.0, u + 1.0, zz + 2.2, zz + 2.75, 0.0, 0.4, 'kamien_jasny', bottom=False)
                block(M, u - 0.9, u + 0.9, zz - 0.4, zz, 0.0, 0.45, 'kamien_jasny')
                holes.append((u - 0.75, u + 0.75, zz - 0.4, zz + 2.75))
        elif k == 'W':
            holes.append(window(M, it[1], it[2], it[3], it[4], it[5], shutters=False))
    # plinth course, floor string course, eaves cornice
    cuts = [-0.15] + [c for g in sorted(foot) for c in g] + [L + 0.15]
    for a, b in zip(cuts[::2], cuts[1::2]):
        block(M, a, b, 0.0, 1.2, 0.0, 0.5, 'kamien_ciemny')
    if courses:
        cuts = [-0.1] + [c for g in sorted(gaps) for c in g] + [L + 0.1]
        for a, b in zip(cuts[::2], cuts[1::2]):  # string course broken over a tall gate
            block(M, a, b, H1 - 0.05, H1 + 0.4, 0.0, 0.42, 'kamien_jasny')
    block(M, -0.2, L + 0.2, H - 0.7, H, 0.0, 0.6, 'kamien_jasny')
    bands = [(-1, L + 1, H1 - 0.05, H1 + 0.4)] if courses else []
    if keep < 1.0:  # back faces: plain dressed stone with only some blocks standing out
        gate = next((it for it in items if it[0] == 'g'), None)
        cuts = [(0.0, L, 1.2)]
        if gate:  # v5: the sheet used to wall the gate up on the yard side
            ga, gb = gate[1] - GW / 2, gate[1] + GW / 2
            cuts = [(0.0, ga, 1.2), (ga, gb, gate[2]), (gb, L, 1.2)]
        for a, b, z in cuts:
            block(M, a, b, z, H - 0.7, 0.0, 0.05, 'kamien_ciemny', bottom=False, sides=False)
    ashlar(M, L, 1.2, H - 0.7, holes + bands, size=size, seed=seed, light=light, dark=dark, keep=keep,
           tops=tops)
    return M


def gable_end(p, t, n, eave, half_wall, rise_wall, seed, win=None):
    """Triangular stone gable above `eave` on the wall line through p (t along it, n outwards)."""
    M = frame(p - Vector(t).normalized() * half_wall, t, n)
    pts = [(0, eave), (2 * half_wall, eave), (half_wall, eave + rise_wall)]
    prism(pts, 0.6, 'fuga', M, y0=-0.6, back=False)
    ext = lambda z: (half_wall * (z - eave) / rise_wall + 0.15, 2 * half_wall - half_wall * (z - eave) / rise_wall - 0.15)
    holes = []
    if win:
        holes.append(window(M, half_wall, eave + 0.6, 1.6, 2.8, win, shutters=False))
    ashlar(M, 2 * half_wall, eave, eave + rise_wall - 0.6, holes, extent=ext, seed=seed, size=(2.8, 1.5))
    return M


def gable_roof(a, b, wall_half, rise, eave_wall, over=1.8, ext=(1.0, 1.0), rows=4):
    """Steep slate roof along a->b; the slope meets the wall top (eave_wall) at the wall line and overhangs `over`.
    Alternate slate courses in two tones with gont laths (dach x0.72) at each course foot, a ridge cap."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    t = (b - a).normalized()
    n = Vector((-t.y, t.x, 0))
    half = wall_half + over
    slope_k = rise / wall_half  # dz per stud
    ridge = eave_wall + rise
    eave = eave_wall - slope_k * over
    a2, b2 = a - t * ext[0], b + t * ext[1]
    L = (b2 - a2).length
    mid = (a2 + b2) / 2
    ang = math.degrees(math.atan2(t.y, t.x))
    slope = math.degrees(math.atan(slope_k))
    run = math.hypot(half, half * slope_k)
    for side in (-1, 1):
        for k in range(rows):
            f0, f1 = k / rows, min((k + 1.3) / rows, 1.0)
            fc = (f0 + f1) / 2
            dist = half * (1 - fc)
            z = eave + (ridge - eave) * fc + 0.32
            c = mid + n * side * dist + Vector((0, 0, z))
            mm = T(*c) @ R(ang, 'Z') @ R(-side * slope, 'X')
            box((0, 0, 0), (L, run * (f1 - f0) + 0.05, 0.42), ('dach', 'dach_b')[k % 2], mm)
            # lath at the course foot
            dist0 = half * (1 - f0) - 0.15
            z0 = eave + (ridge - eave) * f0 + 0.6
            box((0, 0, 0), (L + 0.1, 0.35, 0.22), 'dach_listwy',
                T(*(mid + n * side * dist0 + Vector((0, 0, z0)))) @ R(ang, 'Z') @ R(-side * slope, 'X'))
    box((0, 0, 0), (L + 0.3, 1.1, 0.9), 'dach_listwy', T(*(mid + Vector((0, 0, ridge + 0.55)))) @ R(ang, 'Z'))
    # verge boards along the open ends
    for e, p in enumerate((a2, b2)):
        for side in (-1, 1):
            q0 = p + n * side * half + Vector((0, 0, eave + 0.2))
            q1 = p + Vector((0, 0, ridge + 0.5))
            limb(q0, q1, 0.28, 0.28, 'drewno', seg=4, smooth=False)
    return ridge + 1.0


def chimney(x, y, z0, h):
    box((x, y, z0 + h * 0.35), (2.0, 2.0, h * 0.7), 'kamien_ciemny')
    box((x, y, z0 + h * 0.85), (2.0, 2.0, h * 0.3), 'kamien_sadza')  # soot near the top
    box((x, y, z0 + h + 0.25), (2.6, 2.6, 0.5), 'kamien')
    box((x, y, z0 + h + 0.62), (1.4, 1.4, 0.3), 'kamien_sadza')


# ------------------------------------------------------------------------------------------------------ statue

K = 13.6  # unit knight (kneeling, crest ~1.5) -> ~20 studs (v5: 20% lower); origin on the plinth top, -y towards the street


def V(x, y, z):
    return Vector((x, y, z))


def flame_drop(c, r, h, mat, M=I4, lean=(0.0, 0.0), u=7, v=5):
    """Soft teardrop: round belly, rounded tip leaning a little (flame tongue / cloth weight)."""
    vs = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0, matrix=I4)['verts']
    for q in vs:
        x, y, z = q.co
        t = (z + 1.0) / 2.0
        k = 1.0 - 0.72 * max(0.0, z) ** 1.3
        q.co = M @ Vector((c[0] + x * r * k + lean[0] * t * t, c[1] + y * r * k + lean[1] * t * t, c[2] + t * h))
    return _paint(vs, mat, smooth=True)


def loft(secs, mat, M=I4):
    """Closed faceted plate: rings of equally many points (local frame M), flat caps. Hard edges on purpose."""
    rows = [[bm.verts.new(M @ Vector(q)) for q in sec] for sec in secs]
    n = len(rows[0])
    for ra, rb in zip(rows, rows[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    return _paint([v for r_ in rows for v in r_], mat)


def plate_limb(a, b, front, secs, mat, M=I4):
    """Limb armour from a to b with a keel along `front`; secs = (t, half width, keel depth, back depth)."""
    d = (b - a).normalized()
    f = (front - d * front.dot(d)).normalized()
    w = d.cross(f)
    out = []
    for t, hw, kf, kb in secs:
        c = a + (b - a) * t
        out.append([c + w * (x * hw) + f * y for x, y in
                    ((0.0, kf), (0.8, kf * 0.45), (1.0, -kb * 0.2), (0.6, -kb), (-0.6, -kb), (-1.0, -kb * 0.2),
                     (-0.8, kf * 0.45))])
    return loft(out, mat, M)


def ring8(c, hw, df, db, keel=1.0):
    """Horizontal eight-sided section (z = c.z): half width, depth to the front (-y, a keel) and to the back."""
    return [(c[0] + x * hw, c[1] + y, c[2]) for x, y in
            ((0.0, -df * keel), (0.62, -df * 0.8), (1.0, -df * 0.15), (0.8, db * 0.75), (0.0, db), (-0.8, db * 0.75),
             (-1.0, -df * 0.15), (-0.62, -df * 0.8))]


def sabaton(heel, toe, up, w, h, mat, M=I4):
    """Flat broad boot: heel -> toe along the sole, wider at the ball of the foot, blunt toe, sloped instep."""
    d = (toe - heel).normalized()
    u = (up - d * up.dot(d)).normalized()
    s = d.cross(u)
    L = (toe - heel).length
    secs = []
    for t, hw, hh in ((0.0, 0.72, 0.85), (0.35, 0.8, 1.0), (0.68, 1.0, 0.62), (0.9, 0.86, 0.42), (1.0, 0.55, 0.28)):
        c = heel + d * (L * t)
        secs.append([c + s * (w * hw * x) + u * (h * hh * z) for x, z in
                     ((-1.0, 0.0), (1.0, 0.0), (1.0, 0.45), (0.45, 1.0), (-0.45, 1.0), (-1.0, 0.45))])
    return loft(secs, mat, M)


def statue(ox, oy, oz, rot=0.0):
    """Kneeling knight (v6): turned so that his kneeling side faces the stairs, that knee set apart and its shin laid out
    behind and to the side, toes tucked. Faceted plate in two steels (braz pale, patyna dark): keeled greaves, broad flat
    sabatons, mitten gauntlets with flared cuffs. The sword rests aslant on the other shoulder and has a collar no wider
    than the blade instead of quillons, the helm an eye slit without a nasal: no cross from any side."""
    W = T(ox, oy, oz) @ R(rot, 'Z') @ S(K, K, K)
    A, D = 'braz', 'patyna'
    # ---- kneeling leg (-x): thigh down, knee set apart on the plinth, shin back and outwards, heel up, toes tucked
    hip, knee, ank = V(-0.11, 0.05, 0.56), V(-0.2, -0.05, 0.085), V(-0.43, 0.31, 0.135)
    fwd = (knee - ank).normalized()
    plate_limb(hip, knee, V(-0.35, -1, 0), [(0.0, 0.115, 0.12, 0.11), (0.45, 0.108, 0.115, 0.1), (0.86, 0.085, 0.09, 0.08)], A, W)
    plate_limb(hip, knee, V(-0.35, -1, 0), [(0.68, 0.106, 0.114, 0.1), (0.8, 0.1, 0.108, 0.094)], D, W)
    plate_limb(knee + V(0, 0, 0.105), knee + V(0, 0, -0.08), V(-0.45, -1, 0),
               [(0.0, 0.082, 0.085, 0.07), (0.45, 0.1, 0.125, 0.08), (1.0, 0.075, 0.09, 0.06)], D, W)  # poleyn
    up = V(-0.25, 0, 1)  # the keel of the greave lies on the ground side; what one sees is the calf plate
    plate_limb(knee + V(0, 0, 0.012), ank, up, [(0.05, 0.074, 0.075, 0.075), (0.38, 0.088, 0.098, 0.078),
                                                (1.0, 0.052, 0.055, 0.05)], A, W)
    plate_limb(knee + V(0, 0, 0.012), ank, up, [(0.86, 0.066, 0.068, 0.062), (0.98, 0.064, 0.066, 0.06)], D, W)
    back = V(-fwd.x, -fwd.y, 0).normalized()
    sabaton(ank + V(0, 0, 0.075) + back * 0.055, ank + V(0, 0, -0.128) + back * 0.085, back * -1.0, 0.068, 0.09, A, W)
    sabaton(ank + V(0, 0, -0.128) + back * 0.02, ank + V(0, 0, -0.128) + back * 0.15, V(0, 0, 1), 0.074, 0.055, D, W)
    # ---- raised leg (+x): thigh forward, shin upright with a sharp keel, broad flat boot
    hip, knee, ank = V(0.13, 0.02, 0.56), V(0.19, -0.34, 0.53), V(0.19, -0.33, 0.09)
    plate_limb(hip, knee, V(0, 0, 1), [(0.0, 0.115, 0.1, 0.11), (0.5, 0.108, 0.1, 0.1), (0.95, 0.088, 0.085, 0.08)], A, W)
    plate_limb(hip, knee, V(0, 0, 1), [(0.66, 0.107, 0.103, 0.1), (0.79, 0.101, 0.098, 0.095)], D, W)
    plate_limb(knee + V(0, 0.0, 0.1), knee + V(0, 0.0, -0.11), V(0, -1, 0),
               [(0.0, 0.075, 0.07, 0.07), (0.42, 0.105, 0.145, 0.085), (1.0, 0.076, 0.1, 0.06)], D, W)  # poleyn
    plate_limb(knee, ank, V(0, -1, 0), [(0.1, 0.082, 0.095, 0.075), (0.4, 0.092, 0.118, 0.088), (1.0, 0.06, 0.07, 0.056)],
               A, W)
    plate_limb(knee, ank, V(0, -1, 0), [(0.84, 0.078, 0.09, 0.07), (0.97, 0.08, 0.092, 0.074)], D, W)
    sabaton(V(0.19, -0.255, 0.0), V(0.2, -0.56, 0.0), V(0, 0, 1), 0.088, 0.098, A, W)
    sabaton(V(0.197, -0.43, 0.0), V(0.201, -0.585, 0.0), V(0, 0, 1), 0.098, 0.058, D, W)
    # ---- hips: two fauld lames, belt, tassets
    loft([ring8((0, 0.02, 0.53), 0.225, 0.19, 0.18), ring8((0, 0.02, 0.66), 0.195, 0.165, 0.16)], A, W)
    loft([ring8((0, 0.02, 0.64), 0.212, 0.18, 0.17), ring8((0, 0.02, 0.73), 0.178, 0.152, 0.145)], D, W)
    loft([ring8((0, 0.01, 0.715), 0.182, 0.168, 0.15), ring8((0, 0.01, 0.755), 0.182, 0.168, 0.15)], 'zloto', W)
    for sx, th in ((-1, 12), (1, 48)):  # tassets: keeled plates over the thighs
        TM = W @ T(sx * 0.125, -0.15, 0.665) @ R(-th, 'X') @ R(sx * 6, 'Y')
        loft([[(-0.085, 0.02, 0.0), (0.0, -0.028, 0.0), (0.085, 0.02, 0.0), (0.0, 0.05, 0.0)],
              [(-0.095, 0.02, -0.15), (0.0, -0.036, -0.15), (0.095, 0.02, -0.15), (0.0, 0.05, -0.15)],
              [(-0.05, 0.02, -0.2), (0.0, -0.022, -0.225), (0.05, 0.02, -0.2), (0.0, 0.04, -0.2)]], A, TM)
    # ---- torso: keeled breastplate over a darker plackart, collar
    loft([ring8((0, 0.01, 0.74), 0.158, 0.145, 0.13), ring8((0, 0.0, 0.93), 0.215, 0.2, 0.15),
          ring8((0, 0.0, 1.02), 0.2, 0.165, 0.14), ring8((0, 0.0, 1.09), 0.13, 0.1, 0.1)], A, W)
    pl = [ring8((0, 0.01, 0.745), 0.17, 0.158, 0.14), ring8((0, 0.005, 0.85), 0.2, 0.188, 0.15)]
    pl[1][0] = (0.0, -0.215, 0.93)  # the plackart runs up to a point
    loft(pl, D, W)
    loft([ring8((0, -0.02, 1.05), 0.135, 0.115, 0.1), ring8((0, -0.04, 1.15), 0.1, 0.095, 0.08)], D, W)  # gorget
    # ---- the sword: pommel low by the kneeling hip, blade over the other pauldron
    G, d = V(0.015, -0.4, 0.79), V(0.65, 0.3, 0.69).normalized()
    view = (R(-rot, 'Z') @ V(-0.2, -1, -0.1))
    side = d.cross(view).normalized()  # the flat of the blade towards the stairs
    face = side.cross(d).normalized()
    SM = Matrix.Identity(4)
    for r_ in range(3):
        SM[r_][0], SM[r_][1], SM[r_][2], SM[r_][3] = side[r_], face[r_], d[r_], G[r_]
    SM = W @ SM
    rh = lambda w, t, z: [(-w, 0, z), (0, -t, z), (w, 0, z), (0, t, z)]
    loft([rh(0.074, 0.022, 0.02), rh(0.064, 0.018, 1.08), rh(0.004, 0.004, 1.27)], A, SM)
    loft([[(-0.078, -0.028, -0.02), (0.078, -0.028, -0.02), (0.078, 0.028, -0.02), (-0.078, 0.028, -0.02)],
          [(-0.082, -0.034, 0.05), (0.082, -0.034, 0.05), (0.082, 0.034, 0.05), (-0.082, 0.034, 0.05)],
          [(-0.03, -0.028, 0.12), (0.03, -0.028, 0.12), (0.03, 0.028, 0.12), (-0.03, 0.028, 0.12)]], D, SM)  # collar
    limb((0, 0, 0.0), (0, 0, -0.29), 0.026, 0.024, 'kamien_sadza', M=SM, seg=6, smooth=False)  # grip
    cyl((0, 0, -0.345), 0.026, 0.04, 0.03, 'zloto', seg=6, M=SM)
    cyl((0, 0, -0.315), 0.04, 0.026, 0.03, 'zloto', seg=6, M=SM)
    # ---- arms down to the grip
    for s, el, t in ((1, V(0.36, -0.23, 0.76), -0.085), (-1, V(-0.37, -0.2, 0.73), -0.215)):
        sh, ha = V(s * 0.255, -0.02, 1.0), G + d * t
        out = V(s * 1.0, 0.1, 0.2)
        plate_limb(sh, el, out, [(0.0, 0.078, 0.07, 0.07), (1.0, 0.064, 0.06, 0.06)], A, W)
        fa = (ha - el).normalized()
        wr = ha - fa * 0.075
        plate_limb(el, wr, V(0, 0, 1) + out * 0.3, [(0.0, 0.062, 0.062, 0.06), (0.35, 0.07, 0.074, 0.066), (0.9, 0.046, 0.046, 0.044)],
                   A, W)
        plate_limb(el, wr, V(0, 0, 1) + out * 0.3, [(0.52, 0.09, 0.092, 0.086), (0.62, 0.086, 0.088, 0.082),
                                                    (1.02, 0.05, 0.052, 0.048)], D, W)  # flared cuff
        co = (el - (sh + ha) / 2).normalized()  # couter: a keeled cop on the outside of the bend
        plate_limb(el - co.cross(fa).normalized() * 0.07, el + co.cross(fa).normalized() * 0.07, co,
                   [(0.0, 0.05, 0.06, 0.045), (0.5, 0.084, 0.115, 0.06), (1.0, 0.05, 0.06, 0.045)], D, W)
        # gauntlet: a mitten fist closed round the grip: back of the hand, knuckle plate, finger lames, thumb
        z_ = d
        x_ = (fa - z_ * fa.dot(z_)).normalized()
        y_ = z_.cross(x_)
        if y_.dot(view) < 0:
            y_ = -y_
        HM = Matrix.Identity(4)
        for r_ in range(3):
            HM[r_][0], HM[r_][1], HM[r_][2], HM[r_][3] = x_[r_], y_[r_], z_[r_], ha[r_]
        HM = W @ HM
        q = lambda x, y0, y1, h: [(x, y0, -h), (x, y1, -h), (x, y1, h), (x, y0, h)]
        loft([q(-0.09, -0.038, 0.036, 0.042), q(-0.035, -0.048, 0.056, 0.056), q(0.03, -0.044, 0.062, 0.058),
              q(0.05, -0.035, 0.04, 0.054)], A, HM)
        for k in range(4):
            box((0.05, -0.002, -0.0435 + 0.029 * k), (0.036, 0.088, 0.025), (D, A)[k % 2], HM)
        box((-0.012, 0.062, 0.0), (0.06, 0.02, 0.1), D, HM)  # knuckle plate
        # pauldron: a cap and two lames stepping down the arm
        ax = V(s * 0.42, -0.08, -0.9).normalized()
        c0 = V(s * 0.225, -0.015, 1.125)
        for j, (t0, t1, r0, r1) in enumerate(((0.15, 0.235, 0.112, 0.12), (0.09, 0.18, 0.126, 0.138), (-0.045, 0.115, 0.055, 0.152))):
            plate_limb(c0 + ax * t0, c0 + ax * t1, V(s * 1.0, 0, 0.3),
                       ([(0.0, r0, r0, r0), (0.3, r1 * 0.76, r1 * 0.8, r1 * 0.72), (0.65, r1 * 0.97, r1 * 1.03, r1 * 0.92), (1.0, r1, r1 * 1.08, r1 * 0.95)] if j == 2
                        else [(0.0, r0, r0, r0 * 0.95), (1.0, r1, r1 * 1.05, r1 * 0.95)]), (A, D, A)[j], W)
    # ---- great helm: eight-sided, the face plate drawn to a keel BELOW the eye slit only, a low swept-back crest
    Hm = W @ T(0, -0.055, 1.12) @ R(-0.55 * rot, 'Z') @ R(14, 'X')
    loft([ring8((0, 0, 0.0), 0.105, 0.125, 0.115), ring8((0, 0, 0.09), 0.128, 0.16, 0.13),
          ring8((0, 0, 0.142), 0.126, 0.146, 0.13)], A, Hm)  # face plate
    loft([ring8((0, 0, 0.135), 0.123, 0.143, 0.122, 0.9), ring8((0, 0, 0.195), 0.123, 0.143, 0.122, 0.9)], 'metal', Hm)
    loft([ring8((0, 0, 0.188), 0.13, 0.148, 0.134, 0.9), ring8((0, 0, 0.222), 0.13, 0.148, 0.136, 0.9)], A, Hm)  # brow band
    loft([ring8((0, 0, 0.215), 0.127, 0.14, 0.13, 0.86), ring8((0, 0.005, 0.295), 0.1, 0.105, 0.105, 0.86),
          ring8((0, 0.01, 0.335), 0.04, 0.045, 0.045, 0.86)], A, Hm)
    box((0, 0.04, 0.165), (0.262, 0.17, 0.05), A, Hm)  # the slit does not run round the back
    for s in (-1, 1):  # breaths: two short slots a side
        for y, z in ((-0.1265, 0.045), (-0.1385, 0.085)):
            box((s * 0.048, y, z), (0.045, 0.014, 0.014), 'metal', Hm, rot=(s * 22, 'Z'))
    prism([(-0.03, 0.31), (0.03, 0.375), (0.12, 0.37), (0.2, 0.27), (0.13, 0.2), (0.08, 0.28)], 0.032, D, Hm @ R(90, 'Z'))
    # ---- cloak: from the shoulders, swept to the raised-leg side so that the kneeling shin stays in the open
    def cloak(u, v):
        xl, xr = -0.21 + 0.2 * v ** 0.8, 0.22 + 0.26 * v
        x = xl + (xr - xl) * u
        z = 1.09 - 1.16 * v
        y = 0.13 + 0.1 * v + 0.035 * math.sin(u * math.pi * 7) * (0.25 + v)
        y += 0.05 * math.sin(v * math.pi) * (1 - abs(u - 0.5) * 2)
        if z < 0.02:
            y += (0.02 - z) * 1.3
            z = 0.02
        return W @ Vector((x, y, z))

    sheet(cloak, 6, 6, 0.4, 'kamien')  # the cloak is stone


# ------------------------------------------------------------------------------------------------------ props


def dummy(x, y, rot=0.0):
    M = T(x, y, 0) @ R(rot, 'Z')
    cyl((0, 0, 0), 0.9, 0.9, 0.4, 'kamien_ciemny', seg=6, M=M)
    limb((0, 0, 0.3), (0, 0, 7.2), 0.28, 0.24, 'drewno', seg=5, M=M)
    for s in (-1, 1):  # arms raised in a V
        limb((0, 0, 4.0), (s * 2.3, 0, 5.7), 0.22, 0.18, 'drewno', seg=5, M=M)
    limb((0, 0, 2.6), (0, 0, 5.4), 0.95, 1.05, 'sloma', seg=7, M=M)
    for z in (3.1, 4.8):
        cyl((0, 0, z), 1.08, 1.08, 0.25, 'plotno', seg=7, M=M)
    ball((0, 0, 6.3), 0.85, 'plotno', M=M, u=7, v=4)
    box((0, -0.05, 4.3), (1.8, 2.3, 1.6), 'plotno', M)
    m = M @ T(-1.9, -0.4, 4.9)
    cyl((0, 0, 0), 1.0, 1.0, 0.18, 'deski', seg=6, M=m @ R(90, 'X'))


def round_shield(M, r=1.3, navy=True):
    m = M @ R(90, 'X')
    cyl((0, 0, -0.1), r, r, 0.2, 'sztandar' if navy else 'deski', seg=8, M=m)
    block(M, -r * 0.95, r * 0.95, -0.12, 0.12, -0.2, -0.1, 'metal', bottom=False)  # single strap
    cyl((0, 0, -0.2), r * 0.28, r * 0.18, 0.2, 'metal', seg=6, M=m @ R(180, 'X'))  # boss


def weapon_rack(x, y, rot=0.0, n=5, z0=0.0):
    M = T(x, y, z0) @ R(rot, 'Z')
    L = 7.0
    for s in (-1, 1):
        limb((s * L / 2, -0.8, 0), (s * L / 2, 0, 4.6), 0.18, 0.16, 'drewno', seg=5, M=M)
        limb((s * L / 2, 0.8, 0), (s * L / 2, 0, 4.6), 0.18, 0.16, 'drewno', seg=5, M=M)
    box((0, 0, 4.3), (L + 0.6, 0.35, 0.35), 'drewno', M)
    box((0, -0.35, 1.0), (L + 0.6, 0.3, 0.3), 'drewno', M)
    for i in range(n):
        u = -L / 2 + 0.9 + i * (L - 1.8) / (n - 1)
        kind = i % 3
        if kind == 0:
            limb((u, -0.5, 0.1), (u + 0.1, 0.1, 6.4), 0.09, 0.09, 'drewno', seg=5, M=M)
            limb((u + 0.1, 0.1, 6.4), (u + 0.12, 0.15, 7.6), 0.18, 0.0, 'metal', seg=4, M=M, smooth=False)
        elif kind == 1:
            prism([(-0.13, 0.4), (0.13, 0.4), (0.13, 4.0), (0.0, 4.4), (-0.13, 4.0)], 0.06, 'metal',
                  M @ T(u, -0.45, 0) @ R(-8, 'X'))
            box((u, -0.45, 0.4), (0.42, 0.2, 0.2), 'metal', M)
            limb((u, -0.45, 0.4), (u, -0.6, -0.4), 0.08, 0.08, 'drewno', seg=5, M=M)
        else:
            limb((u, -0.5, 0.1), (u + 0.1, 0.1, 5.0), 0.1, 0.1, 'drewno', seg=5, M=M)
            prism([(0, 0), (1.1, 0.5), (1.2, -0.9), (0, -0.4)], 0.12, 'metal', M @ T(u + 0.1, 0.05, 4.7))
    round_shield(M @ T(L / 2 - 1.5, -1.0, 1.4) @ R(-15, 'X'), 1.3, navy=(n % 2 == 0))


FIRES = []


def fire_basket(x, y, h=4.4, z0=0.0):
    FIRES.append((x, y, z0 + h + 1.2))
    M = T(x, y, z0)
    cyl((0, 0, 0), 1.2, 1.0, 0.5, 'kamien_ciemny', seg=6, M=M)
    for k in range(3):
        a = 2 * math.pi * k / 3
        limb((math.cos(a) * 1.0, math.sin(a) * 1.0, 0.5), (math.cos(a) * 0.4, math.sin(a) * 0.4, h - 1.3), 0.12, 0.1,
             'metal', seg=3, M=M, smooth=False)
    cyl((0, 0, h - 1.4), 0.6, 1.6, 1.4, 'metal', seg=8, M=M)
    cyl((0, 0, h - 0.1), 1.65, 1.65, 0.18, 'metal', seg=8, M=M)
    ball((0, 0, h - 0.15), 1.35, 'zar', M=M, sc=(1, 1, 0.32), u=8, v=3)  # low bed of embers
    r = random.Random(int(x * 10 + y))
    flame_drop((0, 0, h - 0.1), 0.62, 1.9, 'ogien', M, lean=(r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2)), u=6, v=4)
    for k in range(2):  # small soft tongues beside the middle one
        a = 2 * math.pi * k / 2 + r.uniform(-0.4, 0.4)
        d = r.uniform(0.55, 0.8)
        flame_drop((math.cos(a) * d, math.sin(a) * d, h - 0.15), 0.38, r.uniform(0.9, 1.3), 'ogien', M,
                   lean=(math.cos(a) * 0.15, math.sin(a) * 0.15), u=5, v=3)


def counter_and_arcade(x_wall=22.0, y0=-14.0, y1=0.0):
    """Lean-to arcade on the inner face of the east wing with the Warrior vendor's counter."""
    xc = 16.6
    cols = [y0 + 0.8 + i * (y1 - y0 - 1.6) / 3 for i in range(4)]
    for yc in cols:
        box((xc, yc, 0.3), (1.9, 1.9, 0.6), 'kamien_ciemny')
        cyl((xc, yc, 0.6), 0.65, 0.58, 6.4, 'kamien_jasny', seg=6, smooth=True)
        box((xc, yc, 7.2), (1.7, 1.7, 0.7), 'kamien_jasny')
    M = frame(Vector((xc, 0, 0)), (0, 1, 0), (-1, 0, 0))
    for i in range(3):
        a, b = cols[i], cols[i + 1]
        w = b - a - 1.7
        voussoir_arch(M @ T((a + b) / 2, -0.75, 0), w, 7.55, ring=0.85, n=5, depth=1.5)
        for s in (-1, 1):
            block(M, (a + b) / 2 + s * (w / 2) - (0.0 if s > 0 else 0), (a + b) / 2 + s * (w / 2 + 0.85),
                  7.55 + w / 2 * 0.0, 7.55 + w / 2 + 1.25, -0.75, 0.75, 'kamien', back=True)
    box((xc, (y0 + y1) / 2, 7.55 + (cols[1] - cols[0] - 1.7) / 2 + 1.6), (1.7, y1 - y0, 0.7), 'kamien_jasny')
    z0 = 7.55 + (cols[1] - cols[0] - 1.7) / 2 + 1.95
    slope = math.degrees(math.atan2(3.0, x_wall - xc))
    run = math.hypot(x_wall - xc + 1.2, 3.0)
    for k in range(3):
        c = Vector((xc - 0.6 + (x_wall - xc + 1.2) * (k + 0.5) / 3, (y0 + y1) / 2, z0 + 3.0 * (k + 0.5) / 3 + 0.2))
        box((0, 0, 0), (run / 3 + 0.4, y1 - y0 + 1.6, 0.4), ('dach', 'dach_b')[k % 2], T(*c) @ R(-slope, 'Y'))
        box((0, 0, 0), (0.3, y1 - y0 + 1.7, 0.2), 'dach_listwy',
            T(*(c + Vector((-(run / 6) * math.cos(math.radians(slope)), 0, 0.2)))) @ R(-slope, 'Y'))
    yc = (y0 + y1) / 2
    box((19.0, yc, 1.8), (1.6, 9.0, 3.6), 'deski')
    box((18.85, yc, 3.7), (2.2, 9.6, 0.3), 'drewno')
    for k in range(4):
        box((18.15, yc - 3.6 + k * 2.4, 1.8), (0.25, 0.25, 3.4), 'metal')
    box((18.05, yc, 2.8), (0.08, 4.0, 1.8), 'sztandar')
    emblem(frame(Vector((17.98, yc, 2.8)), (0, 1, 0), (-1, 0, 0)), 0.6, 0.1)
    ball((18.8, yc + 2.5, 4.3), 0.6, 'metal', sc=(1, 1, 0.85), u=8, v=5)
    prism([(-0.15, 0), (0.15, 0), (0.15, 3.0), (0, 3.4), (-0.15, 3.0)], 0.06, 'metal',
          T(18.7, yc - 3.0, 3.9) @ R(90, 'X') @ R(90, 'Z'))
    for k, (u, z) in enumerate(((y0 + 3, 5.0), (y0 + 7, 6.0), (y0 + 11, 5.0))):
        round_shield(frame(Vector((x_wall - 0.3, u, z)), (0, -1, 0), (-1, 0, 0)) @ R(180, 'Z'), 1.1, navy=(k != 1))
    for k in range(2):
        cyl((20.5, y1 - 1.0 - k * 1.9, 0), 0.8, 0.8, 2.2, 'drewno', seg=8)
        cyl((20.5, y1 - 1.0 - k * 1.9, 1.5), 0.85, 0.85, 0.2, 'metal', seg=8)
    box((20.6, y0 + 1.6, 0.9), (1.8, 1.8, 1.8), 'deski')
    yc0 = cols[0]
    limb((xc, yc0, 6.6), (xc - 2.8, yc0, 6.6), 0.1, 0.1, 'metal', seg=5)
    box((xc - 2.0, yc0, 4.9), (2.4, 0.2, 2.2), 'deski')
    emblem(frame(Vector((xc - 2.0, yc0 - 0.12, 4.9)), (1, 0, 0), (0, -1, 0)), 0.7, 0.1)
    FIRES.append((18.0, yc, 6.5))


# ------------------------------------------------------------------------------------------------------ layout

ZS = -9.5  # street level at the foot of the lower flight
ZL = -4.5  # lower terrace (forecourt)
TX, TY0, TY1 = 31.5, -26.0, 25.0  # upper terrace (courtyard, z = 0): half width, front and back edge
LX, LY0 = 24.0, -44.0  # lower terrace: half width, front edge (back edge = TY0)
SW = 7.5  # half width of both flights
NST, DEP = 9, 1.1  # steps per flight, tread depth
PAV = (-9.0, 9.0, 17.0, 27.0)  # pavilion behind the statue
PAV_H = 36.0  # v5: top of the shaft (was 25); above it the fighting gallery, the top storey and its roof (56)
PLX, PLY0, PLY1, PLH = 9.0, -4.0, 16.6, 3.0  # statue plinth against the pavilion: half width, front, back, height
ST = (0.0, 6.7, PLH)  # statue origin on the plinth top
ST_ROT = 24.0  # v6: the kneeling side (-x) turned to the approach
RING = (-13.0, -15.0, 6.0)  # sand ring centre and radius (12 studs across)
# v4 training yard behind the back wing
PX, PY0, PY1 = TX, 25.0, 64.0  # yard: half width, front edge (back face of the wing), back edge
ZP, ZM, ZB = 3.0, 5.5, 8.0  # yard level, top of the middle side walls, top of the back walls (cut into the hill)
YS1, YS2 = 46.0, 55.0  # side walls step up here (proud of the slope in front, retaining the hill behind)
GX = -18.0  # gate passage axis through the back wing
GW, GH = 4.6, 8.2  # gate width and crown height (from the courtyard)
RISE = 13.0  # the hillside keeps rising behind the plot


def wall_top(y):
    return ZP if y < YS1 else (ZM if y < YS2 else ZB)


def _sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def gfun(x, y):
    """Hillside: the ground falls ~7 studs from behind the barracks to the street, with gentle swells; it rises again
    into low hummocks beside the terraces. Flat at street level in front of the lower flight."""
    z = ZS + 7.0 * _sstep(-54.0, 34.0, y)
    amp = _sstep(-56.0, -40.0, y)
    z += amp * (0.7 * math.sin(x * 0.21 + 1.3) * math.cos(y * 0.17) + 0.4 * math.sin(x * 0.5 + y * 0.33))
    z += 2.6 * _sstep(33.0, 48.0, abs(x)) * amp
    z += RISE * _sstep(30.0, 84.0, y)
    if y >= PY0 - 0.01:  # the yard is cut into the slope: the ground meets the top of its walls
        dx, dy = max(0.0, abs(x) - PX), max(0.0, y - PY1)
        pd = math.hypot(dx, dy)
        top = ZB if dy > 0 else wall_top(y)
        cap = ZP - 0.4 + (top - 0.3 - (ZP - 0.4)) * min(pd, 1.0) + 0.6 * max(0.0, pd - 1.0)
        z = min(z, cap)
    return z


def in_yard(x, y, m=0.0):
    return abs(x) <= PX + m and PY0 - m <= y <= PY1 + m


def _inside(x, y, m=0.0):
    return ((abs(x) < TX - m and TY0 + m < y < TY1 - m) or (abs(x) < LX - m and LY0 + m < y < TY0 + 1)
            or (abs(x) < SW + 1.6 - m and LY0 - NST * DEP - 0.2 + m < y < LY0 + 1)
            or (abs(x) < PX - m and PY0 - 1 < y < PY1 - m))


def ground():
    """Terrain skirt of the plot (x +-46, y -60..90): grass on the flats, bare earth on the steeper faces. The grid
    lines follow the yard walls so that no face crosses the yard."""
    xs = [-46.0, -40.0, -35.0, -PX - 1.0, -PX, -24.0, -16.0, -8.0, 0.0, 8.0, 16.0, 24.0, PX, PX + 1.0, 35.0, 40.0, 46.0]
    ys = [-60.0 + 6.25 * j for j in range(14)] + [PY0, 30.0, 35.5, 40.5, YS1, 50.5, YS2, 59.5, PY1, PY1 + 2.0, 72.0,
                                                  80.0]
    vv = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            vv[i, j] = bm.verts.new((x, y, gfun(x, y)))
    g, e = MAT_IDX['mech'], MAT_IDX['ziemia']
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cs = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
            if all(_inside(x, y, 1.0) for x, y in cs) or all(in_yard(x, y, 0.01) for x, y in cs):
                continue
            f = bm.faces.new((vv[i, j], vv[i + 1, j], vv[i + 1, j + 1], vv[i, j + 1]))
            f.normal_update()
            f.material_index = g if f.normal.z > 0.985 else e


def retain(o, t, n, L, ztop, seed, seg=6.5, size=(2.5, 1.25), quo=(True, True), keep=1.0, coping=True):
    """Retaining wall that steps down with the hillside: per segment a dark footing whose top follows the ground,
    then small coursed blocks (many joints) up to the coping."""
    o, t, n = Vector((o[0], o[1], 0.0)), Vector(t).normalized(), Vector(n).normalized()  # z is absolute
    M = frame(o, t, n)
    nseg = max(1, round(L / seg))
    for i in range(nseg):
        u0, u1 = L * i / nseg, L * (i + 1) / nseg
        gs = [gfun(*(o + t * (u0 + (u1 - u0) * k / 4) + n * 1.0).xy) for k in range(5)]
        ghi, glo = max(gs), min(gs)
        zb = min(ghi + 0.7, ztop - 1.4)
        block(M, u0 - (0.35 if i == 0 else 0.0), u1 + (0.35 if i == nseg - 1 else 0.0), glo - 1.2, zb, 0.0, 0.75,
              'kamien_ciemny', bottom=False)
        if keep < 1.0:
            block(M, u0, u1, zb, ztop - 0.35, 0.0, 0.04, 'kamien_ciemny', bottom=False, sides=False)
        ashlar(frame(o + t * u0, t, n), u1 - u0, zb, ztop - 0.35, size=size, seed=seed * 31 + i, light=0.15,
               dark=0.3, quoins=(i == 0 and quo[0], i == nseg - 1 and quo[1]), moss=0.08, keep=keep)
    if coping:
        block(M, -0.25, L + 0.25, ztop - 0.35, ztop, -0.1, 0.5, 'kamien_jasny')


def low_wall(x0, x1, y, z, h=0.95, d=1.1):
    """Low parapet with a coping slab (no merlons: the courtyard stays open to the street)."""
    box(((x0 + x1) / 2, y, z + h / 2), (x1 - x0, d, h), 'kamien')
    box(((x0 + x1) / 2, y, z + h + 0.11), (x1 - x0 + 0.2, d + 0.35, 0.22), 'kamien_jasny')


def flight(ytop, ztop, zbot, baskets=True):
    """NST steps down towards -y from (ytop, ztop) to zbot between sloped cheek walls with newels."""
    rise = (ztop - zbot) / NST
    for k in range(NST):
        zt = ztop - rise * (k + 1)
        y = ytop - DEP * (k + 0.5)
        block(frame(Vector((0, y - DEP / 2, 0)), (1, 0, 0), (0, -1, 0)), -SW, SW, zbot - 1.5, zt, -DEP, 0.0, 'fuga',
              bottom=False, sides=False, top=False)  # riser
        block(frame(Vector((0, y - DEP / 2 + 0.05, 0)), (1, 0, 0), (0, -1, 0)), -SW + 0.1, SW - 0.1, zt - 0.12, zt + 0.14,
              -DEP + 0.1, 0.0, 'kamien_jasny' if k % 3 == 1 else 'kamien', bottom=False, sides=False)
        r = random.Random(int(ytop) * 7 + k)
        u = r.uniform(-SW + 1.5, SW - 4.0)
        block(frame(Vector((0, y - DEP / 2, 0)), (1, 0, 0), (0, -1, 0)), u, u + r.uniform(1.6, 3.2), zt, zt + 0.22,
              -0.25, 0.02, 'kamien_ciemny', bottom=False)  # worn, darker tread nosing
    yb = ytop - DEP * NST
    for s in (-1, 1):
        x = s * (SW + 0.7)
        pts = [(ytop + 0.6, ztop - 1.5), (ytop + 0.6, ztop + 1.2), (ytop - 1.2, ztop + 1.2), (yb + 1.8, zbot + 1.2),
               (yb, zbot + 1.2), (yb, zbot - 1.5)]
        prism([(yy, zz) for yy, zz in pts], 1.4, 'kamien', T(x, 0, 0) @ R(90, 'Z'), back=True)
        nc = 4
        for c in range(nc):  # stepped coping along the slope
            ya = ytop - 1.2 + (yb + 1.8 - ytop + 1.2) * (c + 0.5) / nc
            za = ztop + 1.2 + (zbot - ztop) * (c + 0.5) / nc
            box((x, ya, za + 0.12), (1.7, abs(yb + 3.0 - ytop) / nc + 0.15, 0.3), 'kamien_jasny')
        box((x, ytop - 0.3, ztop + 1.35), (1.9, 2.0, 0.3), 'kamien_jasny')
        box((x, yb + 0.9, zbot + 0.75), (2.2, 2.2, 1.5), 'kamien_ciemny')  # newel
        box((x, yb + 0.9, zbot + 1.65), (2.5, 2.5, 0.3), 'kamien_jasny')
        if baskets:
            if s < 0:  # v6: 3 studs further out, on its own pier in the parapet: it hid the statue from the street
                box((x - 3.0, ytop + 0.55, ztop + 0.68), (2.4, 2.0, 1.36), 'kamien')
                box((x - 3.0, ytop + 0.55, ztop + 1.38), (2.7, 2.3, 0.24), 'kamien_jasny')
                fire_basket(x - 3.0, ytop + 0.55, 3.4, ztop + 1.5)
            else:
                fire_basket(x, ytop - 0.3, 3.4, ztop + 1.5)
    return yb


def rocks_at(pts, seed):
    r = random.Random(seed)
    for (x, y, k) in pts:
        z = gfun(x, y)
        for _ in range(k):
            rock((x + r.uniform(-2.0, 2.0), y + r.uniform(-1.2, 1.2), z + r.uniform(-0.2, 0.6)), r.uniform(1.0, 2.2),
                 r.choice(('skala', 'skala_ciemna')), sc=(1.3, 1.0, 0.7), seed=r.randint(0, 999))


def tufts(pts, seed):
    """A few clumps of tall grass at the wall feet (model); the render adds many more around."""
    r = random.Random(seed)
    for (x, y) in pts:
        z = gfun(x, y)
        for _ in range(3):
            a = r.uniform(0, 2 * math.pi)
            p = Vector((x + r.uniform(-0.6, 0.6), y + r.uniform(-0.6, 0.6), z - 0.1))
            tip = p + Vector((math.cos(a) * 0.6, math.sin(a) * 0.6, r.uniform(1.4, 2.4)))
            limb(p, tip, 0.16, 0.0, 'mech', seg=3, smooth=False)


def terraces():
    """Two terraces on the hillside: the courtyard (z 0) and the forecourt (z -4.5), each with its own flight of
    nine steps; the retaining walls step down with the ground on every side."""
    zc = ZS - 1.2  # cores end just under the lowest ground
    box((0, (TY0 + TY1) / 2, zc / 2), (2 * TX - 0.2, TY1 - TY0 - 0.2, -zc - 0.1), 'fuga')
    box((0, (LY0 + TY0) / 2, (ZL + zc) / 2), (2 * LX - 0.2, TY0 - LY0 - 0.2, ZL - zc - 0.1), 'fuga')
    # upper terrace: front wall behind the forecourt (split by flight A), outer front corners, sides, back
    for s in (-1, 1):
        a, b = SW + 1.4, TX
        o = (-b, TY0, 0) if s < 0 else (a, TY0, 0)
        retain(o, (1, 0, 0), (0, -1, 0), b - a, 0.0, 3 + s, seg=4.0, quo=(s < 0, s > 0))
        retain((s * TX, TY0 if s > 0 else PY0, 0), (0, 1, 0) if s > 0 else (0, -1, 0), (s, 0, 0), PY0 - TY0, 0.0,
               7 + s, seg=6.4, keep=0.55)
        low_wall(min(s * a, s * b) + 0.0, max(s * a, s * b), TY0 + 0.55, 0.0)
    # lower terrace (forecourt): front wall split by flight B, sides
    for s in (-1, 1):
        a, b = SW + 1.4, LX
        o = (-b, LY0, ZL) if s < 0 else (a, LY0, ZL)
        retain(o, (1, 0, 0), (0, -1, 0), b - a, ZL, 12 + s, seg=5.0, quo=(s < 0, s > 0))
        retain((s * LX, LY0 if s > 0 else TY0, ZL), (0, 1, 0) if s > 0 else (0, -1, 0), (s, 0, 0), TY0 - LY0, ZL,
               15 + s, seg=6.0)
        low_wall(min(s * a, s * b), max(s * a, s * b), LY0 + 0.55, ZL)
    for s in (-1, 1):  # side parapets of the forecourt (along y)
        box((s * (LX - 0.55), (LY0 + TY0) / 2, ZL + 0.47), (1.1, TY0 - LY0 - 1.1, 0.95), 'kamien')
        box((s * (LX - 0.55), (LY0 + TY0) / 2, ZL + 1.06), (1.45, TY0 - LY0 - 0.9, 0.22), 'kamien_jasny')
    # forecourt paving
    r = random.Random(21)
    y = LY0 + 1.1
    row = 0
    paved_threshold(LY0, ZL)
    while y < TY0 - 0.3:
        x = -LX + 1.1
        h = min(3.4, TY0 - y)
        first = row % 2
        while x < LX - 1.2:
            w = min(3.6 * r.uniform(0.8, 1.2) * (0.5 if first else 1.0), LX - 1.1 - x)
            first = 0
            if LX - 1.1 - x - w < 1.3:
                w = LX - 1.1 - x
            if w > 0.3:
                zt = ZL + 0.1 + r.uniform(-0.03, 0.03)
                landing = abs(x + w / 2) < SW + 1.4  # between the flights: pale slabs, whole boxes set in the bed
                mat = (r.choice(('plyty_jasne', 'plyty_jasne', 'kamien')) if landing
                       else r.choice(('plyty', 'plyty', 'kamien', 'kamien_ciemny')))
                block(I4, x + 0.05, x + w - 0.05, zt - 0.2, zt, y + 0.05, y + h - 0.05, mat, bottom=False, sides=landing,
                      back=landing)
            x += w
        y += h
        row += 1
    box((0, (LY0 + TY0) / 2, ZL - 0.03), (2 * LX - 0.4, TY0 - LY0 - 0.1, 0.12), 'fuga')
    # the two flights; braziers on the cheek-wall heads of the upper flight, lit Neon only on the lower one
    flight(TY0, 0.0, ZL)
    yb = flight(LY0, ZL, ZS, baskets=False)
    for s in (-1, 1):
        box((s * (SW + 0.7), yb + 0.9, ZS + 2.2), (1.0, 1.0, 0.8), 'kamien_ciemny')
        ball((s * (SW + 0.7), yb + 0.9, ZS + 2.75), 0.45, 'zar', sc=(1, 1, 0.5), u=8, v=4)
    # rocks, earth and grass at the wall feet
    rocks_at([(-TX - 2.0, TY0 + 3.0, 2), (TX + 2.0, TY0 + 1.0, 2), (-TX - 2.5, 8.0, 1), (TX + 2.2, 12.0, 2),
              (-LX - 2.0, LY0 + 2.0, 2), (LX + 2.0, LY0 + 5.0, 2), (-SW - 4.0, LY0 - 2.5, 1), (SW + 4.5, LY0 - 2.0, 1),
              (-28.0, TY0 - 2.5, 1), (29.0, TY0 - 3.0, 1)], 11)
    tufts([(-TX - 1.6, TY0 + 6.0), (-TX - 1.4, -4.0), (TX + 1.5, TY0 + 6.0), (TX + 1.5, 20.0), (-LX - 1.3, -30.0),
           (LX + 1.4, -38.0), (-SW - 2.6, LY0 - 1.5), (SW + 2.7, LY0 - 4.0), (-14.0, LY0 - 1.4), (15.0, LY0 - 1.3),
           (-26.5, TY0 - 1.6), (27.0, TY0 - 1.4)], 5)


def paved_threshold(y, z):
    """Row of pale slabs at the head of a flight (the strip between the parapets was bare bedding before v5)."""
    x, r = -SW - 0.1, random.Random(int(-y))
    while x < SW - 0.1:
        w = min(r.uniform(2.6, 3.8), SW + 0.1 - x)
        if SW + 0.1 - x - w < 1.4:
            w = SW + 0.1 - x
        box((x + w / 2, y + 0.55, z + 0.02), (w - 0.08, 1.1, 0.24), 'kamien_jasny')
        x += w


def paving():
    r = random.Random(3)
    st = 4.2
    y = TY0 + 1.2
    row = 0
    paved_threshold(TY0, 0.0)
    box((0, (TY0 + TY1) / 2, -0.04), (2 * TX - 0.3, TY1 - TY0 - 0.1, 0.12), 'fuga')
    while y < 17.0 - 0.1:
        x = -TX + 0.3
        h = min(st, 17.0 - y)
        first = row % 2
        while x < TX - 0.4:
            w = min(st * r.uniform(0.8, 1.2) * (0.5 if first else 1.0), TX - 0.3 - x)
            first = 0
            if TX - 0.3 - x - w < 1.3:
                w = TX - 0.3 - x
            mx, my = x + w / 2, y + h / 2
            # v5: only slabs that lie wholly under a building, the ring or the plinth are left out
            in_wing = (x > 22.0 or x + w < -22.0) and y > -16.0
            in_ring = all(math.hypot(px - RING[0], py - RING[1]) < RING[2] for px in (x, x + w) for py in (y, y + h))
            in_plinth = x > -PLX and x + w < PLX and y > PLY0
            on_path = abs(mx) < 5.0
            if not (in_wing or in_ring or in_plinth) and w > 0.3:
                mat = 'plyty_jasne' if on_path else r.choice(('plyty', 'plyty', 'kamien', 'kamien_ciemny', 'plyty_jasne'))
                zt = 0.12 + r.uniform(-0.03, 0.03)
                block(I4, x + 0.05, x + w - 0.05, zt - 0.12, zt, y + 0.05, y + h - 0.05, mat, bottom=False, sides=False)
            x += w
        y += st
        row += 1


def plinth():
    """Low ashlar plinth against the pavilion, a bronze plaque, two steps; the statue kneels on it."""
    x0, x1, y0, y1 = -PLX, PLX, PLY0, PLY1
    box((0, (y0 + y1) / 2, 0.4), (x1 - x0 + 1.6, y1 - y0 + 1.0, 0.8), 'kamien_ciemny')
    box((0, (y0 + y1) / 2, PLH / 2 - 0.04), (x1 - x0 - 0.1, y1 - y0 - 0.1, PLH - 0.08), 'fuga')
    for (o, t, n, L) in [(Vector((x0, y0, 0.8)), (1, 0, 0), (0, -1, 0), x1 - x0),
                         (Vector((x1, y0, 0.8)), (0, 1, 0), (1, 0, 0), y1 - y0),
                         (Vector((x0, y1, 0.8)), (0, -1, 0), (-1, 0, 0), y1 - y0)]:
        ashlar(frame(o, t, n), L, 0.0, PLH - 1.3, holes=[(L / 2 - 3.2, L / 2 + 3.2, 0.2, 1.4)] if n == (0, -1, 0) else [],
               size=(2.9, 1.15), seed=int(L * 3), light=0.5, dark=0.15)
    box((0, (y0 + y1) / 2, PLH - 0.4), (x1 - x0 + 0.8, y1 - y0 + 0.6, 0.45), 'kamien_jasny')
    wx, ya, k = x1 + 0.15, y0 - 0.1, 0  # v6: the top is eight slabs in two tones with open joints
    for hy, cuts in ((6.4, (-wx, -2.9, 3.4, wx)), (7.6, (-wx, 0.9, wx)), (6.8, (-wx, -3.6, 2.5, wx))):
        for xa, xb in zip(cuts, cuts[1:]):
            box(((xa + xb) / 2, ya + hy / 2, PLH - 0.08), (xb - xa - 0.12, hy - 0.12, 0.2), ('kamien_jasny', 'plyty')[k % 2])
            k += 1
        ya += hy
    PL = frame(Vector((0, y0, 1.4)), (1, 0, 0), (0, -1, 0))
    box((0, 0.06, 0), (6.0, 0.12, 1.1), 'patyna', PL)
    box((0, 0.13, 0), (5.4, 0.04, 0.7), 'kamien_sadza', PL)
    for k in range(2):
        box((0, y0 - 0.9 - 0.9 * k, 0.25 * (2 - k)), (8.0, 0.9, 0.5 * (2 - k) + 0.02), 'kamien_jasny')


# ------------------------------------------------------------------------------------------------------ training yard (v4)


def inner_wall(o, t, n, L, z0, z1, seed, th=1.2):
    """Retaining wall seen from the yard (n points into the yard), the hill behind it: dark footing, coursed
    blocks on the mortar core, a coping that spans the wall."""
    M = frame(Vector(o), t, n)
    block(M, 0.0, L, z0, z0 + 0.8, 0.0, 0.45, 'kamien_ciemny', bottom=False, sides=False)
    if z1 - z0 > 2.0:
        ashlar(M, L, z0 + 0.8, z1 - 0.4, size=(4.2, 1.75), seed=seed, light=0.2, dark=0.3, quoins=False, moss=0.1)
    block(M, -0.15, L + 0.15, z1 - 0.4, z1, -th, 0.4, 'kamien_jasny', bottom=False)


def pier(x, y, top):
    zg = min(gfun(x + math.copysign(2.0, x), y), ZP) - 1.0
    box((x, y, (zg + top + 0.4) / 2), (2.4, 1.8, top + 0.4 - zg), 'kamien')
    box((x, y, top + 0.55), (2.8, 2.2, 0.3), 'kamien_jasny')
    cyl((x, y, top + 0.7), 0.7, 0.0, 0.6, 'kamien_ciemny', seg=4, rot=(45, 'Z'))


def palisade(x, y0, y1, z, h=3.6, step=1.55, seed=0):
    """Sharpened stakes on the wall top with two rails on the yard side."""
    r = random.Random(seed)
    n = int((y1 - y0) / step)
    s = 1 if x > 0 else -1
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        hh = h * r.uniform(0.85, 1.12)
        mat = 'drewno' if i % 5 else 'deski'
        cyl((x, y, z - 0.2), 0.6, 0.55, hh, mat, seg=4, rot=(45, 'Z'))
        cyl((x, y, z - 0.2 + hh), 0.55, 0.0, 0.9, mat, seg=4, rot=(45, 'Z'))
    for zz in (z + h - 0.9,):
        limb((x - s * 0.5, y0, zz), (x - s * 0.5, y1, zz), 0.14, 0.14, 'drewno', seg=4, smooth=False)


def straw_man(x, y, rot, seed=0):
    r = random.Random(seed)
    M = T(x, y, ZP) @ R(rot, 'Z') @ R(r.uniform(-6, 6), 'Y')
    limb((0, 0, -0.3), (0, 0, 6.4), 0.2, 0.18, 'drewno', seg=4, M=M, smooth=False)
    limb((0, 0, 1.9), (0, 0, 3.4), 0.55, 0.8, 'sloma', seg=6, M=M)  # straw hips and legs bundle
    limb((0, 0, 3.2), (0, 0, 4.9), 0.95, 1.15, 'plotno', seg=6, M=M)  # sacking tunic, broad shoulders
    for s in (-1, 1):  # hanging arms
        limb((0, 0, 4.7), (s * 2.0, -0.3, 2.9 + r.uniform(-0.3, 0.3)), 0.2, 0.17, 'drewno', seg=4, M=M, smooth=False)
    limb((0, 0, 4.9), (0, 0.15, 6.3), 0.6, 0.3, 'sloma', seg=6, M=M)  # sack head tied at the top


def pell(x, y, h, wrap=True):
    limb((x, y, ZP - 0.2), (x, y, ZP + h), 0.34, 0.3, 'drewno', seg=5)
    if wrap:
        cyl((x, y, ZP + h * 0.45), 0.42, 0.4, 1.2, 'plotno', seg=5)


def quintain(x, y, rot):
    """Turning Saracen: post on a stone drum, a straw torso with an iron helm, a cross arm with a shield on one end
    and a sandbag on a chain on the other; a ring of trampled earth round it."""
    M = T(x, y, ZP) @ R(rot, 'Z')
    cyl((x, y, ZP - 0.05), 6.2, 6.2, 0.15, 'ziemia', seg=11)
    cyl((0, 0, 0), 1.7, 1.45, 0.7, 'kamien_ciemny', seg=8, M=M)
    cyl((0, 0, 0.7), 1.5, 1.5, 0.15, 'kamien_jasny', seg=8, M=M)
    limb((0, 0, 0.6), (0, 0, 7.9), 0.34, 0.3, 'drewno', seg=6, M=M)
    cyl((0, 0, 7.6), 0.55, 0.55, 0.5, 'metal', seg=6, M=M)
    limb((0, 0, 8.0), (0, 0, 10.2), 0.8, 0.95, 'sloma', seg=7, M=M)
    box((0, 0, 9.4), (2.2, 1.6, 1.2), 'sztandar_kraj', M)  # red tabard
    ball((0, 0, 10.85), 0.62, 'plotno', M=M, u=7, v=4)
    cyl((0, 0, 10.75), 0.72, 0.32, 0.95, 'metal', seg=7, M=M)
    limb((-4.8, 0, 9.3), (4.8, 0, 9.3), 0.2, 0.2, 'drewno', seg=5, M=M)
    round_shield(M @ T(4.4, -0.45, 8.7), 1.5, navy=False)
    ball((-4.6, 0, 8.7), 0.9, 'plotno', M=M, sc=(1, 1, 1.3), u=7, v=4)


def tower(x, y):
    """Instructor's tower against the back wall: four posts, a plank deck level with the wall top, braces, a ladder,
    a pyramid roof, the drum and the horn on the deck, a banner hanging from the front rail."""
    zd = ZB + 1.0
    hx, hy = 2.6, 2.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            limb((x + sx * hx, y + sy * hy, ZP - 0.2), (x + sx * hx, y + sy * hy, zd + 4.4), 0.3, 0.26, 'drewno', seg=4,
                 smooth=False)
    box((x, y, zd), (2 * hx + 1.0, 2 * hy + 1.0, 0.45), 'deski')
    for sx in (-1, 1):  # braces under the deck
        limb((x + sx * hx, y - hy, ZP + 0.8), (x - sx * hx, y - hy, zd - 0.4), 0.13, 0.13, 'drewno', seg=4, smooth=False)
        limb((x + sx * hx, y + hy, ZP + 0.8), (x + sx * hx, y - hy, zd - 0.4), 0.13, 0.13, 'drewno', seg=4, smooth=False)
    for (a, b) in (((-hx, -hy), (hx, -hy)), ((-hx, -hy), (-hx, hy)), ((hx, -hy), (hx, hy))):  # railing
        box((x + (a[0] + b[0]) / 2, y + (a[1] + b[1]) / 2, zd + 1.3),
            (abs(b[0] - a[0]) + 0.4, abs(b[1] - a[1]) + 0.4, 0.25), 'drewno')
    cyl((x, y, zd + 4.3), 4.4, 0.0, 3.4, 'dach', seg=4, rot=(45, 'Z'))
    cyl((x, y, zd + 4.1), 4.5, 4.5, 0.25, 'dach_listwy', seg=4, rot=(45, 'Z'))
    limb((x, y, zd + 7.3), (x, y, zd + 10.5), 0.08, 0.08, 'metal', seg=4)
    sheet(lambda u, v: Vector((x + 0.1 + 2.4 * u, y + 0.25 * math.sin(u * 4), zd + 10.4 - 1.3 * v + 0.5 * u * v)),
          3, 1, 0.06, 'sztandar_kraj')
    lb, lt = Vector((0, y - hy - 2.4, ZP)), Vector((0, y - hy - 0.3, zd + 1.5))  # ladder at the front left
    for xx in (x - hx + 0.5, x - hx + 1.6):
        limb(lb + Vector((xx, 0, 0)), lt + Vector((xx, 0, 0)), 0.09, 0.09, 'drewno', seg=3, smooth=False)
    for k in range(5):
        p = lb + (lt - lb) * (k + 0.6) / 6
        limb(p + Vector((x - hx + 0.5, 0, 0)), p + Vector((x - hx + 1.6, 0, 0)), 0.07, 0.07, 'drewno', seg=3,
             smooth=False)
    # drum and horn
    cyl((x + 1.0, y + 0.3, zd + 0.2), 0.95, 0.95, 1.1, 'sztandar_kraj', seg=8)
    cyl((x + 1.0, y + 0.3, zd + 1.3), 1.0, 1.0, 0.12, 'plotno', seg=8)
    for s in (-1, 1):
        limb((x + 1.0 + s * 0.4, y - 0.3, zd + 1.45), (x + 1.0 + s * 0.9, y - 0.9, zd + 2.1), 0.06, 0.04, 'drewno', seg=3)
    limb((x - 1.4, y - hy + 0.1, zd + 2.6), (x - 0.2, y - hy + 0.1, zd + 2.0), 0.08, 0.32, 'zloto', seg=6)
    banner((x, y - hy - 0.3, zd + 1.0), (1, 0, 0), (0, -1, 0), 3.4, 5.2, seed=0.9)


def target(x, y, rot):
    """Throwing butt on an easel: straw drum, oxblood ring and a gold eye, two javelins stuck in it."""
    M = T(x, y, ZP) @ R(rot, 'Z')
    for (a, b) in (((-1.1, -0.5, 0), (-0.6, 0.0, 4.2)), ((1.1, -0.5, 0), (0.6, 0.0, 4.2)), ((0, 1.8, 0), (0, 0.2, 4.0))):
        limb(a, b, 0.13, 0.11, 'drewno', seg=3, M=M, smooth=False)
    F = M @ T(0, 0.3, 3.0) @ R(90, 'X')
    cyl((0, 0, 0), 1.6, 1.6, 0.9, 'sloma', seg=8, M=F)
    cyl((0, 0, 0.9), 1.1, 1.1, 0.06, 'sztandar_kraj', seg=8, M=F)
    cyl((0, 0, 0.93), 0.45, 0.45, 0.06, 'zloto', seg=6, M=F)
    r = random.Random(int(x * 7))
    for k in range(1):
        p = Vector((r.uniform(-0.8, 0.8), -0.5, 3.0 + r.uniform(-0.8, 0.8)))
        q = p + Vector((r.uniform(-0.6, 0.6), -3.6, r.uniform(-0.9, -0.3)))
        limb(p, q, 0.06, 0.06, 'drewno', seg=3, M=M, smooth=False)


def lean_to(x, y0, y1):
    """Lean-to against the west palisade: roof of planks on three posts, three water barrels and a trough."""
    xf = x + 5.4
    zt, zf = ZP + 4.4, ZP + 3.4
    for k in range(3):
        y = y0 + (y1 - y0) * k / 2
        limb((xf, y, ZP - 0.2), (xf, y, zf + 0.2), 0.22, 0.2, 'drewno', seg=4, smooth=False)
        limb((x + 0.6, y, zt - 0.3), (xf, y, zf), 0.14, 0.14, 'drewno', seg=4, smooth=False)
    ang = math.degrees(math.atan2(zt - zf, xf - x))
    run = math.hypot(xf - x + 1.2, zt - zf)
    for k in range(2):
        c = Vector((x + (xf - x + 1.2) * (k + 0.5) / 2, (y0 + y1) / 2, zt - (zt - zf + 0.25) * (k + 0.5) / 2 + 0.35))
        box((0, 0, 0), (run / 2 + 0.3, y1 - y0 + 1.6, 0.3), ('deski', 'drewno')[k], T(*c) @ R(ang, 'Y'))
    for k, yy in enumerate((y0 + 1.2, y0 + 3.2, y0 + 5.0)):
        cyl((x + 2.4 + (k % 2) * 0.6, yy, ZP), 0.95, 0.85, 2.1, 'drewno', seg=8)
        if k == 1:
            cyl((x + 2.4 + (k % 2) * 0.6, yy, ZP + 1.3), 1.0, 1.0, 0.18, 'metal', seg=8)
    box((x + 2.6, y1 - 2.4, ZP + 0.55), (2.0, 4.2, 1.1), 'deski')
    box((x + 2.6, y1 - 2.4, ZP + 1.08), (1.6, 3.8, 0.06), 'szklo')  # water in the trough


def course(x0, y0):
    """Obstacle course along the east side: three hurdles, a balance beam on trestles, a plank scaling wall."""
    for k in range(2):
        y = y0 + 1.6 + k * 3.6
        for s in (-1, 1):
            box((x0 + s * 1.8, y, ZP + 0.7), (0.3, 0.3, 1.4), 'drewno')
        box((x0, y, ZP + 1.3), (3.9, 0.22, 0.22), 'drewno')
    yb0, yb1 = y0 + 9.0, y0 + 20.0
    for k in range(3):
        y = yb0 + (yb1 - yb0) * k / 2
        for s in (-1, 1):
            limb((x0 + s * 0.9, y, ZP - 0.1), (x0 - s * 0.2, y, ZP + 2.0), 0.12, 0.12, 'drewno', seg=4, smooth=False)
    limb((x0, yb0 - 0.6, ZP + 2.0), (x0, yb1 + 0.6, ZP + 2.15), 0.33, 0.3, 'drewno', seg=6)
    box((x0 - 6.5, yb1 - 2.0, ZP + 2.4), (5.0, 0.6, 4.8), 'deski')  # scaling wall
    box((x0 - 6.5, yb1 - 2.0, ZP + 4.9), (5.4, 0.9, 0.25), 'drewno')
    for s in (-1, 1):
        limb((x0 - 6.5 + s * 2.2, yb1 - 1.7, ZP + 4.6), (x0 - 6.5 + s * 2.2, yb1 + 1.3, ZP - 0.1), 0.13, 0.13, 'drewno',
             seg=4, smooth=False)
    limb((x0 - 6.0, yb1 - 2.4, ZP + 4.8), (x0 - 5.8, yb1 - 2.6, ZP + 0.6), 0.07, 0.07, 'plotno', seg=3)
    box((x0, (y0 + yb1) / 2 + 1.0, ZP + 0.07), (4.6, yb1 - y0 + 3.0, 0.1), 'ziemia')  # trampled lane


def yard_floor():
    """Paved strip along the wing (yard level), packed sand beyond."""
    r = random.Random(41)
    box((0, (PY0 + PY1) / 2, (ZP + ZS - 1.2) / 2), (2 * PX - 0.2, PY1 - PY0, ZP - ZS + 1.2 - 0.12), 'fuga')
    y, row = PY0 + 0.1, 0
    while y < PY0 + 4.5:
        x = -PX + 0.3
        first = row % 2
        while x < PX - 0.4:
            w = min(3.6 * r.uniform(0.8, 1.2) * (0.5 if first else 1.0), PX - 0.3 - x)
            first = 0
            if w > 0.3:
                zt = ZP + 0.1 + r.uniform(-0.03, 0.03)
                block(I4, x + 0.05, x + w - 0.05, zt - 0.14, zt, y + 0.05, y + 2.2, r.choice(('plyty', 'plyty_jasne',
                      'kamien')), bottom=False, sides=False)
            x += w
        y += 2.25
        row += 1
    box((0, (PY0 + 4.6 + PY1) / 2, ZP - 0.02), (2 * PX - 0.1, PY1 - PY0 - 4.6, 0.1), 'piasek')
    block(I4, -PX + 0.2, PX - 0.2, ZP - 0.05, ZP + 0.18, PY0 + 4.5, PY0 + 4.9, 'kamien_jasny', bottom=False)  # kerb


def yard_walls():
    """Front half: the yard stands proud of the slope (retaining wall + palisade). Back half: stepped retaining
    walls hold the hill, the back wall is a cut into the hillside with buttresses."""
    th = 1.2
    for s in (-1, 1):
        o = (s * PX, PY0 if s > 0 else YS1, 0)
        retain(o, (0, s, 0), (s, 0, 0), YS1 - PY0, ZP, 31 + s, seg=5.25, quo=(False, False), size=(3.2, 1.5))
        box((s * (PX - 0.75), (PY0 + YS1) / 2, ZP + 0.1), (1.5, YS1 - PY0, 0.3), 'kamien_jasny')
        for (ya, yb, top) in ((YS1, YS2, ZM), (YS2, PY1 + th, ZB)):
            xo = s * (PX + th)
            box((s * (PX + th / 2), (ya + yb) / 2, (ZS - 1.0 + top) / 2), (th, yb - ya, top - ZS + 1.0), 'fuga')
            retain((xo, ya if s > 0 else yb, 0), (0, s, 0), (s, 0, 0), yb - ya, top, 35 + s + int(ya), seg=4.5,
                   quo=(False, False), keep=0.35, size=(3.2, 1.5))
            if s > 0:
                inner_wall((PX, min(yb, PY1), 0), (0, -1, 0), (-1, 0, 0), min(yb, PY1) - ya, ZP, top, 40 + int(ya))
            else:
                inner_wall((-PX, ya, 0), (0, 1, 0), (1, 0, 0), min(yb, PY1) - ya, ZP, top, 50 + int(ya))
        palisade(s * (PX - 0.6), PY0 + 0.6, YS1 - 0.8, ZP, seed=60 + s)
    box((0, PY1 + th / 2, (ZP - 1.0 + ZB) / 2), (2 * PX, th, ZB - ZP + 1.0), 'fuga')
    inner_wall((PX, PY1, 0), (-1, 0, 0), (0, -1, 0), 2 * PX, ZP, ZB, 70)
    for x in (-21.0, -8.0, 8.0, 21.0):  # buttresses
        prism([(0.0, ZP), (1.9, ZP), (1.9, ZP + 0.8), (0.35, ZB - 0.6), (0.0, ZB - 0.6)], 1.7, 'kamien',
              T(x, PY1, 0) @ R(-90, 'Z'))
    for s in (-1, 1):
        pier(s * (PX + 0.6), YS1, ZM)
        pier(s * (PX + 0.6), YS2, ZB)
        pier(s * (PX + 0.6), PY1 + 0.4, ZB)
        box((s * (PX - 0.75), PY0 - 0.05, ZP / 2), (1.5, 0.1, ZP), 'kamien')  # beside the wing ends


def gate_passage():
    """Vaulted passage through the back wing: lining (walls and barrel vault), six steps up to the yard."""
    sp = GH - GW / 2
    prism(arch_pts(GW, sp, 0.6, seg=6), 8.0, 'kamien_ciemny', T(GX, 21.0, 0))
    box((GX, 21.0, 0.05), (GW, 8.0, 0.1), 'plyty')
    tread = 0.9
    for k in range(6):
        y = PY0 - (6 - k) * tread
        top = 0.5 * (k + 1)
        box((GX, (y + PY0) / 2, top / 2), (GW - 0.05, PY0 - y, top), 'kamien' if k % 2 else 'kamien_jasny')


def training_yard():
    yard_floor()
    yard_walls()
    gate_passage()
    quintain(2.0, 41.0, 28)
    for k, x in enumerate((-27.0, -22.6, -18.2, -13.8)):
        straw_man(x, 51.5 + (k % 2) * 0.8, -6 + 5 * k, seed=k)
    for k, (x, y) in enumerate(((15.5, 31.5), (19.5, 31.5), (23.5, 31.5), (17.5, 35.0), (21.5, 35.0), (25.5, 35.0))):
        pell(x, y, 5.4 + 0.5 * (k % 3), wrap=(k % 2 == 0))
    course(24.0, 42.0)
    for k, x in enumerate((-23.0, -15.5)):
        target(x, PY1 - 2.6, 4 - 8 * k)
    lean_to(-PX + 0.3, 30.0, 41.0)
    tower(2.0, PY1 - 3.6)
    fire_basket(-4.2, PY1 - 6.0, 4.4, ZP)
    for s in (-1, 1):  # banner poles at the back corners
        x = s * 28.0
        limb((x, PY1 - 2.0, ZP - 0.2), (x, PY1 - 2.0, ZP + 15.0), 0.22, 0.18, 'drewno', seg=5)
        cyl((x, PY1 - 2.0, ZP + 14.9), 0.4, 0.0, 0.9, 'zloto', seg=4)
        limb((x - 1.8, PY1 - 2.0, ZP + 14.4), (x + 1.8, PY1 - 2.0, ZP + 14.4), 0.1, 0.1, 'metal', seg=4)
        sheet(lambda u, v, x=x, s=s: Vector((x + (u - 0.5) * 3.4, PY1 - 2.3 + 0.3 * math.sin(u * 5 + s + v * 2),
                                             ZP + 14.3 - 7.5 * v + (2.0 * v * v * (1 - abs(u - 0.5) * 2)))), 2, 3,
              0.2, 'sztandar')


def turret(x, y, z0, z1, lit=True):
    """Round corner turret on a corbelled foot with a steep slate cap, a slit window and a gilt finial."""
    r = 2.45
    m = T(x, y, 0) @ R(18, 'Z')
    cyl((0, 0, z0 - 4.6), 0.7, 1.75, 2.3, 'kamien_ciemny', seg=10, M=m)
    cyl((0, 0, z0 - 2.3), 1.95, r + 0.25, 2.3, 'kamien', seg=10, M=m)
    cyl((0, 0, z0), r, r, z1 - z0, 'kamien_ciemny', seg=10, M=m)
    cyl((0, 0, z0 + 0.0), r + 0.35, r + 0.35, 0.5, 'kamien_jasny', seg=10, M=m)
    cyl((0, 0, z1 - 0.5), r + 0.35, r + 0.55, 0.6, 'kamien_jasny', seg=10, M=m)
    zz, rr = z1 + 0.1, r + 1.0
    for k, (r1, h) in enumerate(((2.35, 1.9), (1.25, 2.2), (0.0, 2.9))):  # three slate skirts
        cyl((0, 0, zz), rr, r1, h, ('dach', 'dach_b')[k % 2], seg=10, M=m)
        rr, zz = r1 + 0.22, zz + h - 0.12
    ball((x, y, zz + 0.1), 0.32, 'zloto', u=6, v=4)
    f = frame(Vector((x, y + math.copysign(r * 0.97, y - 22.0), 0)), (1, 0, 0), (0, math.copysign(1, y - 22.0), 0))
    if lit:
        block(f, -0.42, 0.42, z1 - 4.3, z1 - 1.7, -0.1, 0.12, 'okna', bottom=False)
        block(f, -0.8, 0.8, z1 - 1.7, z1 - 1.2, -0.1, 0.35, 'kamien_jasny')
        block(f, -0.8, 0.8, z1 - 4.75, z1 - 4.3, -0.1, 0.4, 'kamien_jasny')


def keep_top():
    """v5: the fighting gallery on corbels, the corner turrets, the set-back top storey and its hipped roof (z 56)."""
    x0, x1, y0, y1 = PAV
    cy = (y0 + y1) / 2
    OV = 1.8  # overhang of the gallery
    zg = PAV_H + 0.9  # gallery floor
    walls = [(Vector((x0, y0, 0)), (1, 0, 0), (0, -1, 0), x1 - x0), (Vector((x1, y0, 0)), (0, 1, 0), (1, 0, 0), y1 - y0),
             (Vector((x1, y1, 0)), (-1, 0, 0), (0, 1, 0), x1 - x0), (Vector((x0, y1, 0)), (0, -1, 0), (-1, 0, 0), y1 - y0)]
    for wi, (o, t, n, L) in enumerate(walls):
        M = frame(o, t, n)
        nc = 6 if L > 12 else 3
        for k in range(nc):  # stepped corbels between the turrets
            u = 2.6 + (L - 5.2) * k / (nc - 1)
            block(M, u - 0.4, u + 0.4, PAV_H - 2.0, PAV_H - 0.8, 0.0, 0.85, 'kamien')
            block(M, u - 0.4, u + 0.4, PAV_H - 0.8, PAV_H + 0.1, 0.0, 1.6, 'kamien_jasny')
        if wi != 2:  # a string course two thirds up the shaft
            block(M, -0.15, L + 0.15, 24.6, 25.1, 0.0, 0.5, 'kamien_jasny')
        # parapet and merlons on the outer edge
        Mp = frame(o + Vector(n) * (OV - 0.55), t, n)
        a, b = 0.9, L - 0.9
        box(((a + b) / 2, 0, zg + 0.75), (b - a, 1.1, 1.5), 'kamien', Mp)
        box(((a + b) / 2, 0, zg + 1.6), (b - a, 1.4, 0.2), 'kamien_jasny', Mp)
        k = 5 if L > 12 else 2
        for i in range(k):
            merlon(Mp, 1.6 + (L - 3.2) * (i + 0.5) / k, zg + 1.7, 1.7, 1.9, 1.1)
    box((0, cy, PAV_H + 0.5), (x1 - x0 + 2 * OV, y1 - y0 + 2 * OV, 0.8), 'kamien_ciemny')
    for sx in (-1, 1):
        for y in (y0 - 0.9, y1 + 0.9):
            turret(sx * (x1 + 0.9), y, PAV_H - 0.6, 42.6, lit=y < cy)
    # the top storey
    hx, hy, z1 = 5.6, 3.6, 47.2
    box((0, cy, (zg + z1) / 2 - 0.1), (2 * hx, 2 * hy, z1 - zg + 0.2), 'fuga')
    F = frame(Vector((-hx, cy - hy, 0)), (1, 0, 0), (0, -1, 0))
    holes = [window(F, u, 41.4, 1.9, 4.2, True, shutters=False) for u in (hx - 2.4, hx + 2.4)]
    ashlar(F, 2 * hx, zg, z1 - 0.4, holes, size=(3.0, 1.7), seed=90, light=0.1, dark=0.4, tops=False)
    for s in (-1, 1):
        Ms = frame(Vector((s * hx, cy - s * hy, 0)), (0, s, 0), (s, 0, 0))
        hole = window(Ms, hy, 41.4, 1.7, 3.8, True, shutters=False)
        ashlar(Ms, 2 * hy, zg, z1 - 0.4, [hole], size=(3.0, 1.7), seed=91 + s, light=0.1, dark=0.4, keep=0.7, tops=False)
    ashlar(frame(Vector((hx, cy + hy, 0)), (-1, 0, 0), (0, 1, 0)), 2 * hx, zg, z1 - 0.4, size=(3.4, 1.8), seed=95, light=0.1,
           dark=0.4, keep=0.5, tops=False)
    box((0, cy, z1), (2 * hx + 1.2, 2 * hy + 1.2, 0.6), 'kamien_jasny')
    ax, ay, zz = hx + 1.5, hy + 1.5, z1 + 0.2
    for k, (bx, by, h) in enumerate(((5.6, 3.7, 1.5), (4.1, 2.35, 2.0), (3.1, 1.25, 2.2), (2.2, 0.25, 2.0))):
        frustum((ax, ay), (bx, by), zz, zz + h, ('dach', 'dach_b')[k % 2], (0, cy))
        ax, ay, zz = bx + 0.22, by + 0.22, zz + h - 0.15
    box((0, cy, zz + 0.1), (4.9, 0.7, 0.5), 'dach_listwy')
    for s in (-1, 1):
        cyl((s * 2.3, cy, zz + 0.2), 0.32, 0.0, 1.2, 'zloto', seg=6)
    # crimson banners down the front either side of the great window
    for s in (-1, 1):
        banner((s * 5.6, y0 - 0.75, 33.6), (1, 0, 0), (0, -1, 0), 3.4, 15.5, seed=0.7 + s)


def build():
    ground()
    terraces()
    paving()
    # ---- wings (mortar cores), 2 storeys
    gx0, gx1, gtop = GX - GW / 2 - 0.6, GX + GW / 2 + 0.6, GH + 0.6  # back wing, split by the gate passage
    box(((-30 + gx0) / 2, 21.0, H2 / 2), (gx0 + 30, 8, H2), 'fuga')
    box(((gx1 + 30) / 2, 21.0, H2 / 2), (30 - gx1, 8, H2), 'fuga')
    box((GX, 21.0, (gtop + H2) / 2), (gx1 - gx0, 8, H2 - gtop), 'fuga')
    for s in (-1, 1):
        box((s * 26, 0.5, H2 / 2), (8, 33, H2), 'fuga')  # side wings y[-16, 17]
    box(((PAV[0] + PAV[1]) / 2, (PAV[2] + PAV[3]) / 2, PAV_H / 2), (PAV[1] - PAV[0], PAV[3] - PAV[2], PAV_H), 'fuga')
    # ---- courtyard facades (smaller blocks than v2: more joints)
    CS = (4.0, 1.85)
    facade(Vector((-22, 17, 0)), (1, 0, 0), (0, -1, 0), 13, [('g', GX + 22, GH), ('W', GX + 22, 10.9, 2.0, 3.4, True),
                                                             ('w', 9.8, False, True)], 1, size=CS)
    facade(Vector((9, 17, 0)), (1, 0, 0), (0, -1, 0), 13, [('w', 3.2, False, True), ('dw', 9.2, True)], 2, size=CS)
    facade(Vector((-22, -16, 0)), (0, 1, 0), (1, 0, 0), 33,
           [('w', 4.0, True, False), ('w', 11.0, False, True), ('dw', 18.5, False), ('w', 26.0, True, True)], 3,
           size=CS)
    facade(Vector((22, 17, 0)), (0, -1, 0), (-1, 0, 0), 33,
           [('w', 4.5, False, True), ('d', 11.0), ('w', 30.0 - 0.0, False, False)], 4, size=CS)
    # ---- street ends of the side wings (gable ends towards the stairs)
    for s in (-1, 1):
        o = Vector((-30 if s < 0 else 22, -16, 0))
        facade(o, (1, 0, 0), (0, -1, 0), 8, [('w', 4.0, s < 0, True)], 5 + s, size=CS)
        gable_end(Vector((s * 26, -16, 0)), (1, 0, 0), (0, -1, 0), H2, 4.0, 5.6, 7 + s, win=True)
        banner((s * 26 + s * 3.0, -16.9, 14.6), (1, 0, 0), (0, -1, 0), 2.4, 8.0, seed=s, arms=False)
    # ---- outer facades (streets and lanes); simpler, sparse blocks on dressed stone
    facade(Vector((-30, 17, 0)), (0, -1, 0), (-1, 0, 0), 33, [('s', 5.0), ('w', 13.0, False, True), ('s', 21.0, True),
                                                            ('w', 28.0, True, False)], 10, size=(4.2, 2.0),
           keep=0.35, tops=False)
    facade(Vector((30, -16, 0)), (0, 1, 0), (1, 0, 0), 33, [('s', 5.0, True), ('s', 13.0, True), ('s', 21.0),
                                                          ('s', 28.0, False)], 11, size=(4.2, 2.0), keep=0.3, tops=False)
    facade(Vector((-30, 25, 0)), (0, -1, 0), (-1, 0, 0), 8, [('s', 4.0, True)], 12, size=(3.6, 1.7), keep=0.5, tops=False)
    facade(Vector((30, 17, 0)), (0, 1, 0), (1, 0, 0), 8, [('s', 4.0)], 13, size=(3.6, 1.7), keep=0.5, tops=False)
    for s in (-1, 1):
        gable_end(Vector((s * 30, 21, 0)), (0, -s, 0), (s, 0, 0), H2, 4.0, 5.6, 14 + s)
    # back faces of the wing now look onto the training yard (z ZP): a lit armoury window, the gate, upper windows
    HB = H2 - ZP
    M16 = facade(Vector((30, 25, ZP)), (-1, 0, 0), (0, 1, 0), 21, [('W', 11.0, 1.2, 2.2, 3.4, True), ('W', 4.0, 6.4, 1.8, 3.2, True),
                                                                   ('W', 17.0, 6.4, 1.8, 3.2, False)], 16, H=HB,
                 size=(4.0, 1.85), courses=False, keep=0.35, tops=False)
    facade(Vector((-9, 25, ZP)), (-1, 0, 0), (0, 1, 0), 21, [('g', -9 - GX, GH - ZP), ('W', 3.5, 6.4, 1.8, 3.2, True),
                                                             ('W', 15.5, 6.4, 1.8, 3.2, False)], 17, H=HB,
           size=(4.0, 1.85), courses=False, keep=0.35, tops=False)
    # ---- pavilion of the oath: the statue kneels against it; tall lit window above, lanterns, emblem
    x0, x1, y0, y1 = PAV
    PM = facade(Vector((x0, y0, 0)), (1, 0, 0), (0, -1, 0), x1 - x0,
                [('W', 9.0, 13.5, 3.2, 7.0, True), ('W', 9.0, 25.8, 3.4, 7.4, True), ('s', 2.4, True), ('s', 15.6)], 20,
                H=PAV_H, light=0.1, dark=0.45, size=(3.6, 1.75))
    for u in (1.6, 16.4):
        lantern(PM, u, 7.5)
    emblem(PM @ T(9.0, 0.3, 22.7) @ R(180, 'Z'), 1.2, 0.35)
    for s in (-1, 1):
        Ms = frame(Vector((x0 if s < 0 else x1, y1 if s < 0 else y0, 0)), (0, s, 0), (s, 0, 0))  # above the roofs only (v5: they stood behind and in front of the tower)
        block(Ms, 0.0, y1 - y0, H2, PAV_H - 0.7, 0.0, 0.05, 'kamien_ciemny', bottom=False, sides=False)
        block(Ms, -0.2, y1 - y0 + 0.2, PAV_H - 0.7, PAV_H, 0.0, 0.6, 'kamien_jasny')
        hole = window(Ms, 5.0, 25.8, 2.4, 5.0, True, shutters=False)
        ashlar(Ms, y1 - y0, H2 + 1.0, PAV_H - 0.7, [hole], size=(3.6, 1.8), seed=21 + s, light=0.1, dark=0.35, keep=0.5,
               tops=False)
    facade(Vector((x1, y1, ZP)), (-1, 0, 0), (0, 1, 0), x1 - x0, [('s', 9.0, True), ('W', 9.0, 20.5, 2.6, 5.4, True)], 23,
           H=PAV_H - ZP, size=(3.8, 1.9), courses=False, light=0.1, dark=0.35, keep=0.35, tops=False)
    for s in (-1, 1):  # the pavilion's short sides beside the wing, now seen from the yard
        box((s * (x1 + 0.05), 26.0, (ZP + H2) / 2), (0.1, 2.0, H2 - ZP), 'kamien_ciemny')
    keep_top()
    # ---- roofs
    ridges = []
    ridges.append(gable_roof((-30, 21), (x0, 21), 4.0, 5.6, H2, ext=(1.8, 0.0)))
    ridges.append(gable_roof((x1, 21), (30, 21), 4.0, 5.6, H2, ext=(0.0, 1.8)))
    for s in (-1, 1):
        ridges.append(gable_roof((s * 26, -16), (s * 26, 17), 4.0, 5.6, H2, ext=(1.8, 0.0)))
    counter_and_arcade()
    for (x, y) in ((-17.0, 23.0), (17.0, 23.0), (-28.0, 2.0), (28.0, -6.0)):
        chimney(x, y, H2 + 2.0, 8.0)
    banner((-12.0, 16.0, 13.9), (1, 0, 0), (0, -1, 0), 3.6, 9.8, seed=0.3)
    banner((12.0, 16.0, 13.9), (1, 0, 0), (0, -1, 0), 3.6, 9.8, seed=1.7)
    banner((-20.9, 3.0, 13.8), (0, 1, 0), (1, 0, 0), 3.0, 8.0, seed=2.5)
    # ---- the statue against the back: low plinth, kneeling knight
    training_yard()
    plinth()
    statue(*ST, rot=ST_ROT)
    # ---- open courtyard: sand ring at the front left, two racks and three dummies in clear view of the stairs
    RX, RY, RR = RING
    cyl((RX, RY, 0), RR, RR - 0.3, 0.6, 'piasek', seg=20)  # raised sand bed: reads from the forecourt
    for k in range(12):
        a = 2 * math.pi * k / 12
        box((RX + math.cos(a) * (RR + 0.4), RY + math.sin(a) * (RR + 0.4), 0.4), (3.2, 0.8, 0.8),
            'kamien_jasny' if k % 3 else 'kamien', rot=(math.degrees(a) + 90, 'Z'))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.25
        p = Vector((RX + math.cos(a) * (RR + 0.9), RY + math.sin(a) * (RR + 0.9), 0))
        limb(p, p + Vector((0, 0, 3.2)), 0.22, 0.2, 'drewno', seg=5)
        a2 = 2 * math.pi * (k + 1) / 6 + 0.25
        q = Vector((RX + math.cos(a2) * (RR + 0.9), RY + math.sin(a2) * (RR + 0.9), 0))
        if k != 4:  # gap towards the courtyard
            limb(p + Vector((0, 0, 2.7)), (p + q) / 2 + Vector((0, 0, 2.2)), 0.07, 0.07, 'plotno', seg=3)
            limb((p + q) / 2 + Vector((0, 0, 2.2)), q + Vector((0, 0, 2.7)), 0.07, 0.07, 'plotno', seg=3)
    for (x, y, a) in ((RX - 2.0, RY + 2.0, 32), (RX + 2.5, RY - 2.0, -36)):  # practice swords stuck in the sand
        prism([(-0.15, -0.6), (0.15, -0.6), (0.15, 2.4), (-0.15, 2.4)], 0.12, 'drewno', T(x, y, 0) @ R(a, 'Y'))
        ball((0, 0, 0), 0.24, 'drewno', T(x, y, 0) @ R(a, 'Y') @ T(0, 0, 2.6), u=6, v=4)
    dummy(7.5, -17.0, 20)
    dummy(12.5, -10.5, -25)
    dummy(-19.3, -8.3, 60)
    weapon_rack(11.0, -23.0, 0, n=4)
    weapon_rack(-13.5, -4.0, 0, n=4)
    fire_basket(-11.8, -0.5)
    fire_basket(11.8, -0.5)
    for k, y in enumerate((-9.0, 8.0)):  # shields hung on the west wing
        round_shield(frame(Vector((-21.75, y, 6.0)), (0, 1, 0), (1, 0, 0)) @ R(180, 'Z'), 1.1, navy=(k % 2 == 0))
    return max(ridges)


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
    ridge = build()
    orient_closed()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    sc = bpy.context.scene
    col = bpy.data.collections.new('koszary')
    sc.collection.children.link(col)
    tris = 0
    objs = []
    names = list(MATS)
    for i, name in enumerate(names):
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
        me.materials.append(make_material('koszary_' + name, hx, ro, mt, em))
        ob = bpy.data.objects.new(oname, me)
        col.objects.link(ob)
        objs.append(ob)
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += n
        print('  %-28s %6d' % (oname, n))
    allv = [ob.data.vertices for ob in objs]
    lo = Vector([min(min(v.co[a] for v in vs) for vs in allv) for a in range(3)])
    hi = Vector([max(max(v.co[a] for v in vs) for vs in allv) for a in range(3)])
    print('TRIS', tris, 'MESHES', len(objs), 'BOUNDS', tuple(round(c, 1) for c in lo), tuple(round(c, 1) for c in hi))
    sv = [v.co for ob in objs if ob.name.startswith(('braz_', 'patyna_')) for v in ob.data.vertices 
          if v.co.z > PLH - 0.1 and v.co.z < 30 and abs(v.co.x) < 12 and PLY0 < v.co.y < PLY1]
    print('STATUE BOX', [round(min(c[a] for c in sv), 1) for a in range(3)], [round(max(c[a] for c in sv), 1) for a in range(3)])
    top = max(c.z for c in sv)
    print('STATUE TOP', round(top, 1), 'HIGHEST RIDGE', round(ridge, 1), 'ABOVE', round(top - ridge, 1))
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb), 'bytes', round(time.time() - t0, 1), 's')
    if '--check' in argv:
        check(objs)
    if RENDER:
        cull_backfaces()
        render(sc)


def check(objs):
    """Roblox draws one side of a face: rays from all round and from above must meet front faces only, and rays
    straight down on the floors must find a floor facing up."""
    from mathutils.bvhtree import BVHTree
    vs, ps, own = [], [], []
    for ob in objs:
        b = len(vs)
        vs += [v.co.copy() for v in ob.data.vertices]
        ps += [[b + i for i in p.vertices] for p in ob.data.polygons]
        own += [ob.name] * len(ob.data.polygons)
    tree = BVHTree.FromPolygons(vs, ps)
    r = random.Random(1)
    bad, n = {}, 0
    for _ in range(120000):  # from a dome round the plot (and from inside the courts) towards random points
        t = Vector((r.uniform(-34, 34), r.uniform(-54, 66), r.uniform(-6, 50) if r.random() < 0.4 else r.uniform(-5, 14)))
        if r.random() < 0.5:
            a, e = r.uniform(0, 2 * math.pi), math.radians(r.uniform(12, 88))
            o = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * 150 + Vector((0, 5, 0))
        else:
            o = Vector((r.uniform(-20, 20), r.uniform(-24, -5), 6)) if r.random() < 0.5 else \
                Vector((r.uniform(-28, 28), r.uniform(29, 40), ZP + 6))
        d = (t - o).normalized()
        p, nn, i, _d = tree.ray_cast(o, d)
        if i is None:
            continue
        n += 1
        if nn.dot(d) > 1e-3:
            k = own[i]
            bad.setdefault(k, []).append(tuple(round(c, 1) for c in p))
    print('CHECK rays', n, 'back faces', sum(map(len, bad.values())))
    for k, v in sorted(bad.items(), key=lambda q: -len(q[1])):
        print('   ', k, len(v), v[:6])
    for name, (xa, xb, ya, yb, z) in {'courtyard': (-21.9, 16.0, TY0 + 0.05, 16.8, 0.0),
                                      'forecourt': (-LX + 1.2, LX - 1.2, LY0 + 0.05, TY0 - 0.1, ZL),
                                      'yard': (-PX + 1.6, PX - 1.6, PY0 + 0.6, PY1 - 0.6, ZP)}.items():
        tot = down = bed = miss = 0
        seen = {}
        for i in range(160):
            for j in range(160):
                q = Vector((xa + (xb - xa) * (i + 0.5) / 160, ya + (yb - ya) * (j + 0.5) / 160, z + 0.6))
                p, nn, k, _d = tree.ray_cast(q, Vector((0, 0, -1)))
                tot += 1
                if k is None or p.z < z - 0.5:
                    miss += 1
                elif nn.z < 0:
                    down += 1
                    seen[own[k]] = seen.get(own[k], 0) + 1
                elif own[k].startswith('fuga'):
                    bed += 1
        print('CHECK floor', name, 'rays', tot, 'facing down', down, seen, 'holes', miss, 'bedding seen %.1f%%' % (100 * bed / tot))


def cull_backfaces():
    """Render like Roblox: the back of a face is not drawn."""
    for m in bpy.data.materials:
        nt = m.node_tree
        out, p = nt.nodes['Material Output'], nt.nodes['Principled BSDF']
        g, t, x = (nt.nodes.new(k) for k in ('ShaderNodeNewGeometry', 'ShaderNodeBsdfTransparent', 'ShaderNodeMixShader'))
        nt.links.new(g.outputs['Backfacing'], x.inputs[0])
        nt.links.new(p.outputs[0], x.inputs[1])
        nt.links.new(t.outputs[0], x.inputs[2])
        nt.links.new(x.outputs[0], out.inputs['Surface'])


# ------------------------------------------------------------------------------------------------------ render

def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def haze_material(name, hexc, rough=0.95, dist=420.0, haze='#45577A', haze_strength=1.0):
    """Scenery material that fades into the horizon colour with distance (cheap aerial perspective)."""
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


def scenery(sc):
    """Render-only surroundings: street at the foot of the stairs, grass, a few pines, distant snowy peaks."""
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

    # hillside terrain continuing the model's ground (same gfun), rolling hills further out, the street in front
    def far(x, y):
        z = gfun(x, y)
        d = math.hypot(x, (y - 10) * 0.8)
        z += 11.0 * _sstep(70.0, 190.0, d) * (0.55 + 0.45 * math.sin(x * 0.021 + 0.6) * math.cos(y * 0.018))
        z += 0.9 * math.sin(x * 0.11) * math.cos(y * 0.09) * _sstep(50.0, 90.0, d)
        return z

    g = bmesh.new()
    N = 150
    xs = [-320 + 640 * i / N for i in range(N + 1)]
    ys = [-230 + 640 * j / N for j in range(N + 1)]
    vv = [[g.verts.new((x, y, far(x, y) - 0.06)) for x in xs] for y in ys]
    for j in range(N):
        for i in range(N):
            if any(in_yard(xs[a], ys[b], 0.5) for a in (i, i + 1) for b in (j, j + 1)):
                continue  # the model's own ground covers the yard and its walls
            g.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    obj('terrain', g, haze_material('grass', '#3F5B36', 1.0, dist=900.0, haze='#3A4A6A'))
    r = random.Random(4)
    g = bmesh.new()  # cobbled street along the foot of the lower flight
    for i in range(-40, 41):
        for j in range(0, 5):
            x = i * 2.6 + (1.3 if j % 2 else 0) + r.uniform(-0.3, 0.3)
            y = -56.0 - j * 2.2
            bmesh.ops.create_cube(g, size=1.0, matrix=T(x, y, ZS - 0.02) @ S(2.3, 1.9, 0.2))
    bmesh.ops.create_grid(g, x_segments=1, y_segments=1, size=1, matrix=T(0, -60.5, ZS - 0.1) @ S(110, 6.5, 1))
    obj('cobbles', g, haze_material('cobbles', '#6E6B66', 0.9))
    # tall grass: clumps of leaning blades all over the slopes and hummocks
    tg = [bmesh.new(), bmesh.new()]
    for k in range(2600):
        a = r.uniform(0, 2 * math.pi)
        d = 26 + r.expovariate(1 / 45.0)
        x, y = math.cos(a) * d, math.sin(a) * d * 0.9 + 4
        if _inside(x, y, -1.5) or in_yard(x, y, 2.0) or (-66 < y < -53) or d > 220:
            continue
        z = far(x, y)
        b = tg[k % 2]
        for _ in range(5):
            p = Vector((x + r.uniform(-0.7, 0.7), y + r.uniform(-0.7, 0.7), z - 0.2))
            h = r.uniform(1.4, 3.0)
            la = r.uniform(0, 2 * math.pi)
            tip = p + Vector((math.cos(la) * h * 0.3, math.sin(la) * h * 0.3, h))
            dv = tip - p
            q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
            bmesh.ops.create_cone(b, cap_ends=False, segments=3, radius1=0.17, radius2=0.0, depth=dv.length,
                                  matrix=T(*((p + tip) / 2)) @ q)
    obj('tallgrass0', tg[0], haze_material('tg0', '#4C6B3A', 1.0, dist=700.0, haze='#3A4A6A'))
    obj('tallgrass1', tg[1], haze_material('tg1', '#5E7A45', 1.0, dist=700.0, haze='#3A4A6A'))
    # pines and peaks
    pine_mats = [haze_material('pine%d' % k, c, 1.0, dist=900.0, haze='#3A4A6A') for k, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    rock_m = haze_material('peak', '#4E545B', 0.95, dist=1400.0, haze='#3A4A6A')
    snow_m = haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0')
    pines = [bmesh.new() for _ in range(3)]
    for k in range(70):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(70, 260)
        x, y = math.cos(a) * d, math.sin(a) * d + 30
        if y < -20 and abs(x) < 90:
            continue
        h = r.uniform(18, 34)
        b = pines[k % 3]
        zg = far(x, y)
        bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * 0.28, radius2=0, depth=h,
                              matrix=T(x, y, zg + h / 2 + 2))
        bmesh.ops.create_cone(b, cap_ends=True, segments=5, radius1=0.6, radius2=0.5, depth=3, matrix=T(x, y, zg + 1.5))
    for k in range(3):
        obj('pines%d' % k, pines[k], pine_mats[k])
    pk = bmesh.new()
    sn = bmesh.new()
    for (x, y, h, rr) in ((-700, 900, 420, 260), (-260, 1050, 560, 280), (250, 950, 470, 250), (720, 1000, 520, 280),
                          (1100, 700, 380, 240), (-1150, 650, 360, 250), (40, 1500, 640, 360)):
        rq = random.Random(int(x))
        m = T(x, y, ZS) @ R(rq.uniform(0, 60), 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h, matrix=m @ T(0, 0, h / 2))
        for v in res['verts']:
            if v.co.z > ZS + 5:
                v.co += Vector((rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-0.08, 0.04) * h))
        f = 0.42
        bmesh.ops.create_cone(sn, cap_ends=True, segments=9, radius1=rr * f * 1.03, radius2=0, depth=h * f,
                              matrix=m @ T(0, 0, h * (1 - f) + h * f / 2 + 0.5))
    obj('peaks', pk, rock_m)
    obj('snow', sn, snow_m)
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
    scen = scenery(sc)
    # low weak warm sun (style C), from the west-south-west
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.4
    sun_d.angle = math.radians(2.0)
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(9), math.radians(-155)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    # warm point lights: fire baskets, the vendor, lanterns at the pavilion door
    for k, (x, y, z) in enumerate(FIRES):
        ld = bpy.data.lights.new('fire%d' % k, 'POINT')
        ld.energy = 2600
        ld.color = (1.0, 0.62, 0.32)
        ld.shadow_soft_size = 0.8
        lo = bpy.data.objects.new('fire%d' % k, ld)
        lo.location = (x, y, z)
        sc.collection.objects.link(lo)
    for (x, y, z, e) in ((2.0, -6.0, 9.0, 3200), (-8.0, -3.0, 15.0, 1200), (-7.4, 15.4, 8.0, 400), (7.4, 15.4, 8.0, 400), (18.2, 14.5, 5.0, 500),
                         (-22.0, 26.4, 6.6, 1400)):  # last: lantern at the yard gate
        ld = bpy.data.lights.new('hall', 'POINT')
        ld.energy = e
        ld.color = (1.0, 186 / 255, 110 / 255)
        lo = bpy.data.objects.new('hall', ld)
        lo.location = (x, y, z)
        sc.collection.objects.link(lo)
    # sky: navy at the zenith -> #3A4A6A at the horizon, a faint warm glow low in the sun's direction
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
        1: ((-15.0, -66.0, ZS + 6.0), (0.5, 0.0, 14.5), 22),  # player's eye on the street, 6 studs above the ground
        2: ((-62.0, -92.0, 70.0), (0.0, 8.0, 15.0), 27),  # obliquely from above: the whole plot and the keep
        3: ((-9.0, -25.0, 6.0), (1.5, 8.0, 15.0), 21),  # from the head of the stairs: the statue and the keep
        4: ((-19.0, -8.0, 7.0), (0.0, 6.0, 11.0), 22),  # optional: the statue from inside the courtyard
        6: ((-13.0, -46.0, ZL + 9.0), (1.0, -33.0, ZL), 20),  # optional: the landing between the flights
        7: ((14.0, -20.0, 7.0), (0.0, 7.0, 13.0), 22),  # optional: the statue from the right
        9: ((0.0, -34.0, 2.5), (0.0, 7.0, 12.0), 35),  # optional: on the upper flight, straight ahead
        10: ((-9.0, -25.0, 6.0), (0.0, 6.0, 13.5), 42),  # optional: close view of the statue
        8: ((20.0, 60.0, ZP + 6.0), (-2.0, 26.0, 20.0), 18),  # optional: the keep from the training yard
        5: ((-82.0, -132.0, 2.0), (0.0, -4.0, 9.0), 40),  # optional: silhouette on a light background
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 3000
        look_at(cam, tgt)
        if k == 5:  # silhouette (v03 shot 3), kept as an option
            sc.view_layers[0].material_override = make_material('sil', '#1E1E22', 1.0, 0, 0)
            for o in scen:
                o.hide_render = True
            for o in sc.objects:
                if o.type == 'LIGHT':
                    o.hide_render = True
            rgb = nt.nodes.new('ShaderNodeRGB')
            rgb.outputs[0].default_value = (0.85, 0.86, 0.88, 1)
            nt.links.new(rgb.outputs[0], bg.inputs['Color'])
            bg.inputs['Strength'].default_value = 1.0
            sc.view_settings.view_transform = 'Standard'
            sc.view_settings.exposure = 0.0
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (OUT, k))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's')


main()
