"""miasto.plac-sciezek v1: "Plac Czterech Sciezek", the hub of the upper town at the top of the Great Stairs.

A round paved plaza (radius 30) on a terrace of the upper town. In the middle an octagonal fountain: a wide basin,
an upper bowl whose rim spills a thin curtain of water, and on a square plinth in the bowl four bronze statues of the
classes standing back to back on the corners of a diamond plinth: the knight (crested helm, heater shield), the
huntress (hood, long bow), the mage (pointed hood, staff with an orb) and the priestess (veil, bowl). Each faces "her"
exit and points the way with a long outstretched arm; a bronze jug at each statue's feet pours an arc of water into
the basin, where a flat stone compass rose points to the exits. Bronze in two tones with verdigris in the recesses.
v2 (critic v1): statues spread apart, no central pillar / lantern / gold ring, one light over the water. Four light stone paths
with dark borders run from the basin to the four exits; at the start of each path a dark disc with the class emblem
in gold (sword, bow, four-point star, water drop: no religious symbols). Exits: the Great Stairs down to the south
(two flights of ten steps with a landing), short flights down to the east and west, a flight up to the north terrace.
The ground is not flat: the north side is held by a stepped retaining wall (the hill rises behind it), the south half
ends in a parapet over a 4-5 stud drop, stairs and walls follow the slope, rocks at their feet. Eight stone benches,
four small trees in round planters, flower boxes on the north wall, nine street lanterns and four bollard lanterns
(same models as miasto.latarnia v01), and a wooden signpost with four arrow boards at the top of the stairs.

Local frame (Blender, Z up; the GLB is Y up, Blender -Y becomes glTF +Z): plaza centre at the origin, paving z = 0.
Exits: south (-Y) Great Stairs -> Hunter / rynek; east (+X) -> Priestess / Sanktuarium; north (+Y) -> Knight /
koszary; west (-X) -> Mage / Iglica. One mesh per Roblox material: object names `<part>__<RobloxMaterial>`.

python3 art/zespol/miasto/plac-sciezek/build.py [--no-render] [--shots 1,2,3] [--samples 32] [--res 1280x720]
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lantern_lib as LL  # noqa: E402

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

# ------------------------------------------------------------------------------------------------------- materials
# name: (hex sRGB, roughness, metallic, emission strength, Roblox material, alpha). Palette: docs/wyglad/STYL.md.
MATS = {
    'fuga': ('#45433F', 0.97, 0.0, 0, 'Slate', 1),
    'kamien': ('#8E8C88', 0.92, 0.0, 0, 'Slate', 1),
    'kamien_ciemny': ('#5E5C59', 0.94, 0.0, 0, 'Slate', 1),
    'kamien_jasny': ('#A7A49D', 0.9, 0.0, 0, 'Slate', 1),
    'plyty': ('#7E7B76', 0.92, 0.0, 0, 'Slate', 1),
    'plyty_jasne': ('#8C8982', 0.9, 0.0, 0, 'Slate', 1),
    'drewno': ('#3B2A1F', 0.88, 0.0, 0, 'Wood', 1),
    'deski': ('#2E2017', 0.9, 0.0, 0, 'WoodPlanks', 1),
    'metal': ('#1E1E22', 0.5, 0.6, 0, 'SmoothPlastic', 1),
    'zloto': ('#C9A050', 0.4, 0.85, 0, 'SmoothPlastic', 1),
    'braz': ('#8C7550', 0.5, 0.25, 0, 'Metal', 1),  # rubbed bronze: skin, plates, attributes
    'braz_ciemny': ('#5A4A35', 0.6, 0.2, 0, 'Metal', 1),  # old dark bronze: cloth, body
    'patyna': ('#4F6B5A', 0.85, 0.1, 0, 'CorrodedMetal', 1),  # verdigris in the recesses
    'woda': ('#17585F', 0.06, 0.0, 0, 'Glass', 1),
    'woda_spad': ('#A9D2D4', 0.25, 0.0, 0, 'Glass', 0.32),
    'okna': ('#FFB35C', 0.6, 0.0, 4.0, 'Neon', 1),
    'mech': ('#3F5B33', 1.0, 0.0, 0, 'Grass', 1),
    'trawa': ('#557A45', 1.0, 0.0, 0, 'Grass', 1),
    'ziemia': ('#5F5242', 1.0, 0.0, 0, 'Ground', 1),
    'skala': ('#5C6168', 0.95, 0.0, 0, 'Rock', 1),
    'liscie': ('#3F6136', 1.0, 0.0, 0, 'Grass', 1),
    'kwiaty_r': ('#B5524A', 0.9, 0.0, 0, 'SmoothPlastic', 1),
    'kwiaty_z': ('#D9B44A', 0.9, 0.0, 0, 'SmoothPlastic', 1),
}
MAT_IDX = {n: i for i, n in enumerate(MATS)}
bm = bmesh.new()
LIGHTS = []  # (position, energy, label): the six PointLights of the place


def _paint(verts, mat, smooth=False):
    i = MAT_IDX[mat]
    for f in {f for v in verts for f in v.link_faces}:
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


def V(x, y, z):
    return Vector((x, y, z))


def box(c, s, mat, M=I4, rotz=0.0):
    m = M @ T(*c) @ R(rotz, 'Z') @ S(*s)
    return _paint(bmesh.ops.create_cube(bm, size=1.0, matrix=m)['verts'], mat)


def block(M, u0, u1, z0, z1, y0, y1, mat, bottom=False, sides=True, top=True):
    """Box in frame M (x along, y outwards, z up) without the back (y0) face; front = y1."""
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
    for f in fs:
        bm.faces.new(f)
    return _paint(v, mat)


def cyl(c, r1, r2, h, mat, seg=12, M=I4, smooth=False, rotx=0.0):
    m = M @ T(*c) @ R(rotx, 'X') @ T(0, 0, h / 2)
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h,
                               matrix=m)['verts']
    return _paint(vs, mat, smooth)


def limb(a, b, r1, r2, mat, seg=8, M=I4, smooth=True, caps=True):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    m = M @ T(*((a + b) / 2)) @ q
    vs = bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                               depth=d.length, matrix=m)['verts']
    return _paint(vs, mat, smooth)


def ball(c, r, mat, M=I4, sc=(1, 1, 1), u=8, v=5, smooth=True):
    m = M @ T(*c) @ S(*sc)
    return _paint(bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=m)['verts'], mat, smooth)


def rock(c, r, mat, sc=(1, 1, 1), seed=0):
    rr = random.Random(seed)
    m = T(*c) @ R(rr.uniform(0, 360), 'Z') @ S(*sc)
    vs = bmesh.ops.create_icosphere(bm, subdivisions=1 if r > 1.1 else 0, radius=r, matrix=m)['verts']
    for v in vs:
        v.co += Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.6, 0.6))) * r * 0.2
    return _paint(vs, mat)


def prism(pts, depth, mat, M=I4, y0=None):
    """2D outline (x, z) extruded along local Y."""
    ya = -depth / 2 if y0 is None else y0
    yb = ya + depth
    fa = [bm.verts.new(M @ Vector((x, ya, z))) for x, z in pts]
    fb = [bm.verts.new(M @ Vector((x, yb, z))) for x, z in pts]
    bm.faces.new(fa)
    bm.faces.new(list(reversed(fb)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fa[i], fb[i], fb[j], fa[j]))
    return _paint(fa + fb, mat)


def sheet(P, nu, nv, th, mat, smooth=True):
    """Closed cloth slab: P(u, v) -> Vector on the front surface, thickness `th` along the surface normal."""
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
    """Local x along t, local y along n (horizontal), z up."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    m = Matrix.Identity(4)
    for r in range(3):
        m[r][0], m[r][1], m[r][2], m[r][3] = t[r], n[r], (0, 0, 1)[r], origin[r]
    return m


def polar(r, deg, z=0.0):
    a = math.radians(deg)
    return Vector((r * math.cos(a), r * math.sin(a), z))


# ------------------------------------------------------------------------------------------------- lantern kits
KITMAP = {'metal__SmoothPlastic': 'metal', 'szklo__Neon': 'okna', 'kamien__Slate': 'kamien',
          'kamien_ciemny__Slate': 'kamien_ciemny', 'kamien_jasny__Slate': 'kamien_jasny'}


class Kit:
    def __init__(self):
        self.bms = {}

    def bm(self, key):
        if key not in self.bms:
            self.bms[key] = bmesh.new()
        return self.bms[key]


def mk(fn, mat, *a, smooth=False, **kw):
    """Run a lantern_lib geometry function on the main bmesh and paint what it added."""
    n0 = len(bm.verts)
    fn(bm, *a, **kw)
    bm.verts.ensure_lookup_table()
    return _paint([bm.verts[i] for i in range(n0, len(bm.verts))], mat, smooth)


def merge_kit(kit, M):
    for key, b in kit.bms.items():
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0005)
        bmesh.ops.transform(b, matrix=M, verts=b.verts)
        for f in b.faces:
            f.material_index = MAT_IDX[KITMAP[key]]
            f.smooth = False
        me = bpy.data.meshes.new('tmp')
        b.to_mesh(me)
        b.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)


def street_lantern(x, y, z, arm_deg, light=None):
    """miasto.latarnia variant a; arm_deg = world direction of the arm. light = PointLight energy or None (Neon)."""
    kit = Kit()
    lp = LL.build_a(kit)
    M = T(x, y, z) @ R(arm_deg, 'Z')
    merge_kit(kit, M)
    if light:
        LIGHTS.append((M @ lp, light, 'latarnia'))


def bollard(x, y, z, rot=0.0, light=None):
    kit = Kit()
    lp = LL.build_b(kit)
    M = T(x, y, z) @ R(rot, 'Z')
    merge_kit(kit, M)
    if light:
        LIGHTS.append((M @ lp, light, 'slupek'))


# ------------------------------------------------------------------------------------------------------- ground
R0 = 30.0  # plaza edge
EXITS = {'S': (-90.0, 14.0), 'E': (0.0, 10.0), 'N': (90.0, 10.0), 'W': (180.0, 10.0)}  # direction, clear width


def _sstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def gout(x, y):
    """Terrain outside the plaza: the hill rises to the north (+4.5 at the wall), falls to the south (-4.5 at the
    parapet, about -10 at the foot of the Great Stairs), east and west sit about two studs below the paving."""
    r = max(math.hypot(x, y), 1e-6)
    s = y / r
    if s >= 0:
        base = -2.0 + 6.5 * s ** 0.8
        k = 0.03 + 0.1 * s
    else:
        base = -2.0 + 2.5 * s
        k = -0.03 + 0.16 * s
    z = base + k * (r - R0)
    z += 0.6 * math.sin(x * 0.13 + 0.4) * math.cos(y * 0.11) * _sstep(R0 + 2, R0 + 10, r)
    return z


def ang_dist(a, b):
    return abs((a - b + 180) % 360 - 180)


def in_exit(deg, r=R0, pad=0.0):
    for d, w in EXITS.values():
        half = math.degrees(math.asin(min(1.0, (w / 2 + 1.2 + pad) / r)))
        if ang_dist(deg, d) < half:
            return True
    return False


def wall_ring():
    """64 chords around the plaza: retaining wall (north, the hill is higher) or outer wall + parapet (south)."""
    N = 64
    rng = random.Random(11)
    for k in range(N):
        a0, a1 = 360.0 * k / N, 360.0 * (k + 1) / N
        am = (a0 + a1) / 2
        if in_exit(am):
            continue
        t = gout(*polar(R0 + 0.8, am)[:2])
        p0, p1 = polar(R0, a0), polar(R0, a1)
        L = (p1 - p0).length
        tan = (p1 - p0).normalized()
        inward = -polar(1, am)
        if t > 0.6:  # retaining wall faces the plaza; coping stepped in half studs
            top = math.ceil(t * 2) / 2 + 0.4
            M = frame(p0, tan, inward)
            block(M, -0.05, L + 0.05, -0.3, top, -1.2, -0.08, 'fuga', sides=False, top=False)
            z = 0.0
            row = 0
            while z < top - 0.3:
                h = min(1.25, top - z)
                cuts = [0.0, L] if row % 2 else [0.0, L * rng.uniform(0.4, 0.6), L]
                for u0, u1 in zip(cuts, cuts[1:]):
                    if u1 - u0 < 0.4:
                        continue
                    m = rng.choice(('kamien', 'kamien', 'kamien_ciemny', 'kamien_jasny'))
                    d = rng.uniform(0.0, 0.08)
                    block(M, u0 + 0.09, u1 - 0.09, z + 0.09, z + h - 0.09, -0.6, d, m, sides=False)
                z += h
                row += 1
            block(M, -0.12, L + 0.12, top, top + 0.4, -1.4, 0.3, 'mech' if rng.random() < 0.18 else 'kamien_jasny',
                  bottom=True)
            if t > 2.5 and k % 2 == 0:  # flower box on the coping
                fb = M @ Vector((L / 2, -0.5, top + 0.4))
                box((fb.x, fb.y, fb.z + 0.35), (2.2, 0.8, 0.7), 'deski', rotz=am + 90)
                for j in range(4):
                    q = fb + tan * (-0.8 + 0.55 * j)
                    box((q.x, q.y, q.z + 0.85), (0.5, 0.55, 0.42), 'kwiaty_r' if (j + k) % 3 else 'kwiaty_z',
                        rotz=am + 25 * j)
        else:  # outer face down to the slope, parapet on the plaza edge
            bot = t - 1.0
            M = frame(p0 + polar(0.35, am), tan, -inward)
            block(M, -0.05, L + 0.05, bot, 0.0, -1.0, -0.08, 'fuga', sides=False, top=False)
            z = bot
            row = 0
            while z < -0.2:
                h = min(1.2, -z)
                cuts = [0.0, L] if row % 2 else [0.0, L * rng.uniform(0.4, 0.6), L]
                for u0, u1 in zip(cuts, cuts[1:]):
                    if u1 - u0 < 0.4:
                        continue
                    m = rng.choice(('kamien', 'kamien_ciemny', 'kamien_ciemny', 'kamien'))
                    block(M, u0 + 0.09, u1 - 0.09, z + 0.09, z + h - 0.09, -0.6, rng.uniform(0, 0.08), m,
                          sides=False)
                z += h
                row += 1
            pm = 'kamien_ciemny' if k % 4 == 0 else 'kamien'
            c = polar(R0 + 0.05, am, 0.55)
            box(c, (L + 0.06, 0.9, 1.1), pm, rotz=am + 90)
            c = polar(R0 + 0.05, am, 1.22)
            box(c, (L + 0.2, 1.25, 0.25), 'mech' if rng.random() < 0.12 else 'kamien_jasny', rotz=am + 90)
            if k in (39, 56):  # piers with bollard lanterns on the south-west and south-east diagonals
                c = polar(R0 + 0.05, am, 0.8)
                box(c, (1.5, 1.5, 1.6), 'kamien_ciemny', rotz=am + 90)
                bollard(c.x, c.y, 1.6, am)
            if t < -3.0 and k % 5 == 0:  # rocks at the foot of the wall
                for j in range(2):
                    rp = polar(R0 + 1.8 + j * 1.4, am + (j - 0.5) * 3)
                    rock((rp.x, rp.y, gout(rp.x, rp.y) + 0.2), 1.0 + 0.4 * j, 'skala', sc=(1.3, 1.0, 0.7),
                         seed=k * 7 + j)


def paving():
    """Concentric slab rings (z 0..0.12) over a mortar disc; four light paths with dark borders to the exits."""
    rng = random.Random(5)
    n = 64
    ring = [bm.verts.new(polar(11.2, 360 * i / n, 0.0)) for i in range(n)]
    ring2 = [bm.verts.new(polar(R0 + 0.2, 360 * i / n, 0.0)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring[i], ring[j], ring2[j], ring2[i]))
    _paint(ring + ring2, 'fuga')
    r = 11.4
    w = 1.9
    while r < R0 - 0.2:
        r1 = min(r + w, R0 - 0.1)
        rm = (r + r1) / 2
        cnt = max(12, round(2 * math.pi * rm / 2.5))
        off = rng.uniform(0, 360)
        for i in range(cnt):
            a0 = off + 360 * i / cnt
            a1 = off + 360 * (i + 1) / cnt
            am = (a0 + a1) / 2
            perp = min(abs(rm * math.sin(math.radians(ang_dist(am, d)))) if ang_dist(am, d) < 90 else 99
                       for d, _ in EXITS.values())
            if perp < 2.3:
                m = 'kamien_jasny'
            elif perp < 3.2:
                m = 'kamien_ciemny'
            else:
                m = rng.choice(('plyty', 'plyty', 'plyty_jasne', 'kamien'))
            g = 0.09
            ga = math.degrees(g / rm)
            z = rng.uniform(0.07, 0.13)
            q = [polar(r + g, a0 + ga, z), polar(r + g, a1 - ga, z), polar(r1 - g, a1 - ga, z),
                 polar(r1 - g, a0 + ga, z)]
            vs = [bm.verts.new(p) for p in q]
            bm.faces.new(vs)
            _paint(vs, m)
        r = r1


def terrain():
    """Polar skirt from the wall (r 30) to r 52 following gout; holes for the flights."""
    rs = [R0, 31.2, 33.0, 35.5, 38.5, 42.0, 46.5, 52.0]
    N = 64
    rng = random.Random(9)
    grid = [[None] * N for _ in rs]
    for i, r in enumerate(rs):
        for k in range(N):
            a = 360.0 * k / N
            p = polar(r, a)
            z = gout(p.x, p.y)
            if i == 0:
                z = gout(*polar(R0 + 0.8, a + 180.0 / N)[:2]) + (0.35 if z > 0.6 else -0.6)
            grid[i][k] = bm.verts.new((p.x, p.y, z))
    for i in range(len(rs) - 1):
        for k in range(N):
            j = (k + 1) % N
            am = 360.0 * (k + 0.5) / N
            rm = (rs[i] + rs[i + 1]) / 2
            c = polar(rm, am)
            if abs(c.x) < 9.2 and c.y < -20:  # Great Stairs
                continue
            if rm < 37.0 and in_exit(am, rm, pad=-0.6) and not (ang_dist(am, -90) < 30):
                continue
            f = bm.faces.new((grid[i][k], grid[i][j], grid[i + 1][j], grid[i + 1][k]))
            f.normal_update()
            steep = f.normal.z < 0.8
            f.material_index = MAT_IDX['skala' if steep else ('ziemia' if rng.random() < 0.12 else 'trawa')]
    # a few boulders on the slopes
    for k in range(6):
        a = rng.uniform(0, 360)
        if in_exit(a, 40, pad=2):
            continue
        p = polar(rng.uniform(34, 49), a)
        if abs(p.x) < 11 and p.y < -20:
            continue
        rock((p.x, p.y, gout(p.x, p.y) + 0.1), rng.uniform(0.8, 1.6), 'skala', sc=(1.3, 1.0, 0.65), seed=k + 40)


def flight(deg, width, z0, z1, r0, r1, cheek_rail=True, landing_end=False):
    """Straight flight along direction deg from radius r0 (height z0) to r1 (z1). Cheek walls on both sides.
    Returns the frame (x along the flight, y across)."""
    ax = polar(1, deg)
    M = frame(Vector((0, 0, 0)), ax, polar(1, deg + 90))
    n = max(2, round(abs(z1 - z0) / 0.5))
    rise = (z1 - z0) / n
    run = (r1 - r0) / n
    up = z1 > z0
    rng = random.Random(int(deg * 7 + r0))
    for i in range(n):
        top = z0 + rise * (i + 1)
        xa, xb = r0 + run * i, r0 + run * (i + 1)
        if up:
            xb = r1 + 0.5 if i == n - 1 else xb + 0.02
        block(M, xa, xb, min(z0, z1) - 3.0, top, -width / 2, width / 2, 'kamien_jasny' if i % 2 else 'kamien')
    for j in range(0, n, 2):  # stepped cheek walls, one step per two treads
        xa, xb = r0 + run * j, r0 + run * min(j + 2, n)
        top = z0 + rise * (min(j + 2, n) if up else j + 1)
        for s in (-1, 1):
            yy = s * (width / 2 + 0.6)
            p = M @ Vector(((xa + xb) / 2, yy, 0))
            gz = gout(p.x, p.y)
            ch_top = max(top + (1.0 if cheek_rail else 0.3), gz + 0.4)
            block(M, xa - 0.02, xb + 0.02, min(z0, z1, gz) - 3.0, ch_top, yy - 0.6, yy + 0.6,
                  'kamien' if (j // 2 + (s > 0)) % 3 else 'kamien_ciemny', bottom=False)
            block(M, xa - 0.08, xb + 0.08, ch_top, ch_top + 0.25, yy - 0.75, yy + 0.75, 'kamien_jasny')
            if not up and rng.random() < 0.2:
                q = M @ Vector(((xa + xb) / 2, yy + s * 1.2, 0))
                rock((q.x, q.y, gout(q.x, q.y)), 0.8, 'skala', sc=(1.2, 1.0, 0.7), seed=j * 13 + int(deg))
    return M


def path_slabs(deg, width, r0, length, zfun=None):
    """Loose slabs over the terrain beyond a flight (they follow the slope)."""
    rng = random.Random(int(deg) + 3)
    ax, side = polar(1, deg), polar(1, deg + 90)
    cols = 3
    rows = int(length / 1.6)
    for i in range(rows):
        for j in range(cols):
            u0, u1 = r0 + i * 1.6 + 0.08, r0 + (i + 1) * 1.6 - 0.08
            w0 = -width / 2 + j * width / cols + 0.08
            w1 = -width / 2 + (j + 1) * width / cols - 0.08
            q = []
            for u, w in ((u0, w0), (u1, w0), (u1, w1), (u0, w1)):
                p = ax * u + side * w
                z = zfun(p.x, p.y) if zfun else gout(p.x, p.y)
                q.append(bm.verts.new((p.x, p.y, z + 0.18)))
            bm.faces.new(q)
            _paint(q, rng.choice(('plyty', 'plyty_jasne', 'kamien')))


def exits():
    # Great Stairs, south: 10 steps, landing, 10 steps (z 0 -> -5 -> -10)
    flight(-90, 14.0, 0.0, -5.0, R0 - 0.4, R0 + 11.6)
    M = frame(Vector((0, 0, 0)), polar(1, -90), polar(1, 0))
    block(M, R0 + 11.6, R0 + 16.6, -8.0, -5.12, -7.0, 7.0, 'kamien_ciemny')
    for i in range(3):
        for j in range(4):
            block(M, R0 + 11.65 + i * 1.65, R0 + 11.65 + (i + 1) * 1.65 - 0.1, -5.12, -5.0,
                  -7 + j * 3.5 + 0.05, -7 + (j + 1) * 3.5 - 0.05, ('plyty', 'plyty_jasne', 'kamien')[(i + j) % 3],
                  sides=False)
    for s in (-1, 1):
        yy = s * 7.6
        block(M, R0 + 11.6, R0 + 16.6, -12.0, -4.0, yy - 0.6, yy + 0.6, 'kamien', bottom=False)
        block(M, R0 + 11.5, R0 + 16.7, -4.0, -3.75, yy - 0.75, yy + 0.75, 'kamien_jasny')
        c = M @ Vector((R0 + 14.1, yy, 0))
        box((c.x, c.y, -3.0), (1.5, 1.5, 1.5), 'kamien_ciemny')
        bollard(c.x, c.y, -2.25)
    flight(-90, 14.0, -5.0, -10.0, R0 + 16.6, R0 + 28.6)
    path_slabs(-90, 14.0, R0 + 28.8, 6.4, zfun=lambda x, y: -10.18)
    # east and west: down to the terrain; north: up to the hill terrace
    for d in (0.0, 180.0):
        g = gout(*polar(R0 + 5.5, d)[:2])
        flight(d, 10.0, 0.0, g, R0 - 0.4, R0 + 5.0)
        path_slabs(d, 10.0, R0 + 5.2, 12.8)
    g = gout(*polar(R0 + 6.5, 90)[:2])
    flight(90, 10.0, 0.0, g, R0 - 2.6, R0 + 5.5, cheek_rail=False)
    path_slabs(90, 10.0, R0 + 6.0, 14.4)


# ------------------------------------------------------------------------------------------------------ emblems

def emblem_polys(kind):
    """Class emblems as 2D outlines in [-1, 1] (x, z). No religious symbols: the priestess has a water drop."""
    if kind == 'warrior':  # sword point down
        return [[(0, -1), (0.15, -0.72), (0.15, 0.35), (0.55, 0.35), (0.55, 0.5), (0.1, 0.5), (0.1, 0.78),
                 (0.22, 0.8), (0.22, 1.0), (-0.22, 1.0), (-0.22, 0.8), (-0.1, 0.78), (-0.1, 0.5), (-0.55, 0.5),
                 (-0.55, 0.35), (-0.15, 0.35), (-0.15, -0.72)]]
    if kind == 'hunter':  # bow and arrow
        bow = []
        for i in range(9):
            a = math.radians(-65 + 130 * i / 8)
            bow.append((-0.55 + math.cos(a) * 1.0, math.sin(a) * 1.0))
        for i in range(8, -1, -1):
            a = math.radians(-62 + 124 * i / 8)
            bow.append((-0.55 + math.cos(a) * 0.8, math.sin(a) * 0.86))
        arrow = [(-0.6, -0.06), (0.62, -0.06), (0.62, -0.2), (1.0, 0.0), (0.62, 0.2), (0.62, 0.06), (-0.6, 0.06)]
        return [bow, arrow]
    if kind == 'mage':  # four-point star
        pts = []
        for i in range(8):
            a = math.radians(90 + 45 * i)
            r = 1.0 if i % 2 == 0 else 0.26
            pts.append((math.cos(a) * r, math.sin(a) * r))
        return [pts]
    pts = []  # priestess: a water drop (no religious symbols)
    for i in range(13):
        a = math.radians(-90 + 360 * i / 13)
        pts.append((math.cos(a) * 0.62, -0.28 + math.sin(a) * 0.62))
    pts = [p for p in pts if p[1] < 0.15] + [(0.0, 1.0)]
    pts.sort(key=lambda q: math.atan2(q[1] + 0.28, q[0]))
    return [pts]


def emblem(kind, M, size, depth=0.08, mat='zloto'):
    for poly in emblem_polys(kind):
        prism([(x * size, z * size) for x, z in poly], depth, mat, M)


# ------------------------------------------------------------------------------------------------------- statues

H = 10.0  # statue height (studs), almost 2 x a player
PED_R = 4.3  # statue pedestal centre distance from the fountain axis (critic v1: >= 1.5 from the axis, spread out)
PED_TOP = 7.5
CLASSES = [  # facing (deg), pointing (deg), kind; facing = its exit; pointing only ~12 deg off the exit axis
    ('hunter', -90.0, -78.0),
    ('cleric', 0.0, -12.0),
    ('warrior', 90.0, 78.0),
    ('mage', 180.0, 168.0),
]


def cloak(W, z_top, z_end, w0, w1, y0=0.085, th=0.016, folds=7, nu=6, nv=5, mat='braz_ciemny'):
    def P(u, v):
        x = (u - 0.5) * (w0 + (w1 - w0) * v)
        z = z_top - (z_top - z_end) * v
        y = y0 + 0.07 * v + 0.022 * math.sin(u * math.pi * folds) * (0.25 + v)
        y += 0.04 * math.sin(v * math.pi) * (1 - abs(u - 0.5) * 2)
        return W @ Vector((x, y, z))
    sheet(P, nu, nv, th, mat)


def statue(kind, face_deg, point_deg):
    """Bronze in two tones: cloth / body dark (braz_ciemny), skin, armour plates and the class attribute light
    (braz, rubbed by hands). Attributes exaggerated 1.5x so each statue reads from the plaza edge."""
    rot = face_deg + 90.0  # local front is -Y
    base = polar(PED_R, face_deg, PED_TOP)
    W = T(*base) @ R(rot, 'Z') @ S(H, H, H)
    B, L = 'braz_ciemny', 'braz'
    pw = polar(1, point_deg)
    d_world = Vector((pw.x, pw.y, 0.0)).normalized() * math.cos(math.radians(18)) + Vector((0, 0, math.sin(math.radians(18))))
    d = (R(-rot, 'Z').to_3x3() @ d_world).normalized()
    sp = 1.0 if d.x >= 0 else -1.0  # pointing arm on the side of the target
    si = -sp
    robe = kind in ('mage', 'cleric')
    female = kind in ('hunter', 'cleric')
    sw = 0.92 if female else 1.0  # shoulder width factor
    if not robe:
        for s in (-1, 1):
            fwd = -0.07 if s == sp else 0.03
            hip, knee, ank = V(s * 0.06, 0, 0.5), V(s * 0.066, fwd * 0.6, 0.27), V(s * 0.07, fwd, 0.05)
            limb(hip, knee, 0.058, 0.044, B, M=W, seg=7)
            limb(knee, ank, 0.046 if kind == 'hunter' else 0.042, 0.036, L if kind == 'warrior' else B, M=W, seg=7)
            ball(ank + V(0, -0.03, -0.02), 0.035, B, M=W, sc=(0.9, 1.6, 0.7), u=6, v=4)
            if kind == 'warrior':
                ball(knee + V(0, -0.02, 0), 0.04, L, M=W, u=6, v=4)  # poleyn
        if kind == 'hunter':  # flared tunic to the knee
            limb((0, 0, 0.62), (0, 0, 0.36), 0.1, 0.15, B, M=W, seg=10)
        else:  # fauld and three tassets
            limb((0, 0, 0.62), (0, 0, 0.45), 0.1, 0.125, B, M=W, seg=10)
            for x in (-0.07, 0.0, 0.07):
                box((x, -0.1, 0.42), (0.07, 0.025, 0.1), L, M=W)
    else:  # long robe to the ground with a hem
        limb((0, 0, 0.62), (0, 0.01, 0.02), 0.1, 0.2 if kind == 'mage' else 0.185, B, M=W, seg=12)
        cyl((0, 0.01, 0.0), 0.205 if kind == 'mage' else 0.19, 0.2, 0.03, B, seg=12, M=W)
    # torso, chest, belt, neck, head
    limb((0, 0, 0.56), (0, 0.005, 0.77), 0.095 * sw, 0.1 * sw, B, M=W, seg=10)
    ball((0, -0.012, 0.725), 0.125 * sw, L if kind == 'warrior' else B, M=W, sc=(1.12, 0.84, 0.95), u=8, v=5)
    ball((0, 0.01, 0.79), 0.07, B, M=W, sc=(1.6, 0.9, 0.6), u=6, v=4)
    cyl((0, 0, 0.58), 0.105, 0.105, 0.035, L, seg=10, M=W)  # belt
    limb((0, 0, 0.79), (0, -0.005, 0.87), 0.04, 0.036, L, M=W, seg=7)
    ball((0, -0.008, 0.915), 0.056, L, M=W, sc=(0.88, 1.0, 1.12), u=8, v=6)
    box((0, -0.066, 0.912), (0.014, 0.018, 0.03), L, M=W)  # nose
    box((0, -0.058, 0.937), (0.07, 0.016, 0.012), L, M=W)  # brow
    if kind == 'warrior':
        for s in (-1, 1):
            ball((s * 0.15, 0, 0.805), 0.07, L, M=W, sc=(1.1, 1.1, 0.7), u=8, v=4)
            ball((s * 0.175, 0, 0.765), 0.06, L, M=W, sc=(1.1, 1.1, 0.55), u=8, v=4)
    else:
        for s in (-1, 1):
            ball((s * 0.135 * sw, 0, 0.785), 0.058, B, M=W, sc=(1, 1, 0.85), u=7, v=4)
    # pointing arm: 30% longer than v1, nearly along the exit axis
    sh = V(sp * 0.14 * sw, 0, 0.79)
    el = sh + d * 0.195
    ha = el + d * 0.18
    limb(sh, el, 0.042, 0.035, B, M=W, seg=7)
    if kind == 'mage':  # wide sleeve
        limb(el - d * 0.02, el + d * 0.14, 0.04, 0.072, B, M=W, seg=8)
    limb(el, ha, 0.034, 0.03, B if kind != 'warrior' else L, M=W, seg=7)
    ball(ha, 0.031, L, M=W, sc=(1.0, 1.0, 0.8), u=6, v=4)
    limb(ha, ha + d * 0.085, 0.012, 0.008, L, M=W, seg=5)  # index finger
    # holding arm
    hs = V(si * 0.14 * sw, 0, 0.79)
    if kind == 'mage':  # staff held upright
        he, hh = V(si * 0.18, 0.02, 0.63), V(si * 0.22, -0.07, 0.62)
    elif kind == 'cleric':  # bowl held out in front at the side
        he, hh = V(si * 0.17, -0.04, 0.64), V(si * 0.15, -0.17, 0.63)
    elif kind == 'warrior':  # hand on the pommel of a sword planted at the foot, shield on the forearm
        he, hh = V(si * 0.19, -0.03, 0.62), V(si * 0.15, -0.14, 0.52)
    else:  # bow held low
        he, hh = V(si * 0.18, 0.0, 0.62), V(si * 0.22, -0.06, 0.5)
    limb(hs, he, 0.04, 0.034, B, M=W, seg=7)
    limb(he, hh, 0.033, 0.029, B, M=W, seg=7)
    ball(hh, 0.031, L, M=W, u=6, v=4)
    if kind == 'warrior':
        # great helm with a tall crest (fin from brow to nape)
        cyl((0, -0.004, 0.86), 0.064, 0.066, 0.09, L, seg=10, M=W, smooth=True)
        ball((0, -0.004, 0.95), 0.066, L, M=W, sc=(1, 1, 0.6), u=10, v=4)
        box((0, -0.067, 0.915), (0.09, 0.012, 0.014), 'fuga', M=W)  # eye slit
        box((0, -0.067, 0.885), (0.012, 0.01, 0.04), 'fuga', M=W)  # breath slot
        crest = [(-0.06, 0.95), (-0.04, 1.04), (0.02, 1.1), (0.1, 1.105), (0.17, 1.06), (0.21, 0.97),
                 (0.22, 0.86), (0.16, 0.9), (0.1, 0.975), (0.04, 0.99), (-0.02, 0.98)]
        prism(crest, 0.028, B, W @ R(90, 'Z'))
        # sword planted at the foot
        px, py = si * 0.15, -0.14
        prism([(-0.022, 0.43), (0.022, 0.43), (0.018, 0.04), (0.0, 0.0), (-0.018, 0.04)], 0.012, L,
              W @ T(px, py, 0))
        limb((px - 0.07, py, 0.44), (px + 0.07, py, 0.44), 0.01, 0.01, L, M=W, seg=6)
        limb((px, py, 0.44), (px, py, 0.5), 0.01, 0.01, B, M=W, seg=6)
        ball((px, py, 0.515), 0.018, L, M=W, u=6, v=4)
        # big heater shield on the holding forearm, turned out to the side, with a raised rim and a sword boss
        Ms = W @ T(si * 0.285, -0.04, 0.6) @ R(si * 38.0, 'Z')
        heater = [(-0.14, 0.19), (0.14, 0.19), (0.14, 0.03), (0.1, -0.1), (0.0, -0.2), (-0.1, -0.1), (-0.14, 0.03)]
        prism(heater, 0.025, L, Ms, y0=0.0)
        prism([(x * 0.8, z * 0.8 + 0.005) for x, z in heater], 0.012, B, Ms, y0=-0.01)
        emblem('warrior', Ms @ T(0, -0.016, 0.0), 0.12, 0.012, mat=L)
        cloak(W, 0.8, 0.12, 0.27, 0.36, y0=0.11)
    elif kind == 'hunter':
        # deep hood with a long tail and a capelet on the shoulders
        ball((0, 0.03, 0.935), 0.078, B, M=W, sc=(1.0, 1.05, 1.1), u=8, v=5)
        limb((0, 0.06, 0.97), (0, 0.19, 0.83), 0.05, 0.006, B, M=W, seg=6)
        limb((0, 0.015, 0.875), (0, 0.025, 0.775), 0.075, 0.135, B, M=W, seg=9)
        ball((0, -0.03, 0.915), 0.05, L, M=W, sc=(0.88, 1.0, 1.1), u=8, v=5)  # face pushed out of the hood
        limb((0, -0.03, 0.935), (0, -0.075, 0.93), 0.074, 0.07, B, M=W, seg=10, caps=False)  # hood rim
        limb((0, 0.0, 0.975), (0, 0.02, 1.05), 0.05, 0.004, B, M=W, seg=6)  # hood peak
        # long bow (1.5x), deep curve, standing on the pedestal by her side
        hx, hy, hz = si * 0.22, -0.06, 0.5
        # curve bulges out to the side, so the bow reads from the front (the stairs)
        pts = [(hx + si * 0.12 * math.cos(math.pi * t), hy, hz + 0.52 * (t * 2)) for t in [i / 10 - 0.5 for i in range(11)]]
        for a, b in zip(pts, pts[1:]):
            limb(a, b, 0.018, 0.018, L, M=W, seg=5)
        ball(pts[0], 0.022, L, M=W, u=5, v=3)
        ball(pts[-1], 0.022, L, M=W, u=5, v=3)
        limb(pts[0], pts[-1], 0.0045, 0.0045, L, M=W, seg=3)  # string
        limb((si * 0.05, 0.11, 0.48), (-si * 0.05, 0.12, 0.78), 0.034, 0.04, L, M=W, seg=7)  # quiver
        for j in range(3):
            a = V(-si * 0.05 + j * 0.018 - 0.018, 0.12, 0.78)
            limb(a, a + V(-si * 0.02, 0.01, 0.08), 0.005, 0.005, B, M=W, seg=3)
            box(a + V(-si * 0.02, 0.01, 0.09), (0.01, 0.03, 0.04), L, M=W)
        cloak(W, 0.8, 0.42, 0.26, 0.34, y0=0.1)
    elif kind == 'mage':
        # tall pointed hood bent back, long beard
        ball((0, 0.032, 0.935), 0.076, B, M=W, sc=(0.98, 1.0, 1.1), u=8, v=5)
        limb((0, 0.04, 0.985), (0, 0.07, 1.1), 0.058, 0.03, B, M=W, seg=7)
        limb((0, 0.07, 1.1), (0, 0.15, 1.2), 0.03, 0.003, B, M=W, seg=6)
        ball((0, -0.032, 0.915), 0.05, L, M=W, sc=(0.88, 1.0, 1.1), u=8, v=5)
        limb((0, -0.03, 0.935), (0, -0.075, 0.93), 0.076, 0.072, B, M=W, seg=10, caps=False)  # hood rim
        limb((0, -0.06, 0.895), (0, -0.09, 0.72), 0.042, 0.008, L, M=W, seg=6)  # long beard
        sx, sy = si * 0.22, -0.07
        limb((sx, sy, 0.0), (sx, sy, 1.1), 0.014, 0.017, B, M=W, seg=6)
        ball((sx, sy, 1.18), 0.055, 'zloto', M=W, u=10, v=6)  # orb 1.5x
        for j in range(4):  # cage of prongs around the orb
            a = math.radians(90 * j + 45)
            o = V(sx + 0.07 * math.cos(a), sy + 0.07 * math.sin(a), 1.17)
            limb((sx, sy, 1.09), o, 0.009, 0.008, L, M=W, seg=4)
            limb(o, (sx, sy, 1.26), 0.008, 0.004, L, M=W, seg=4)
        cloak(W, 0.8, 0.03, 0.27, 0.42, y0=0.1)
        limb((0, -0.1, 0.57), (0, -0.16, 0.05), 0.022, 0.035, L, M=W, seg=6)  # embroidered front panel
    else:  # cleric: veil over the head and down the back, wide bowl in the hand
        ball((0, 0.012, 0.935), 0.07, B, M=W, sc=(1.02, 1.08, 1.06), u=8, v=5)  # veil cap
        ball((0, -0.03, 0.915), 0.05, L, M=W, sc=(0.88, 1.0, 1.1), u=8, v=5)  # face
        sheet(lambda u, v: W @ Vector(((u - 0.5) * (0.13 + 0.2 * v), 0.06 + 0.06 * v + 0.012 * math.sin(u * 9.4),
                                       0.96 - 0.4 * v)), 4, 4, 0.012, B)
        for s in (-1, 1):  # side drapes framing the face
            limb((s * 0.058, -0.02, 0.95), (s * 0.095, 0.0, 0.76), 0.018, 0.03, B, M=W, seg=6)
        bc = V(si * 0.13, -0.235, 0.64)
        cyl((bc.x, bc.y, bc.z - 0.03), 0.04, 0.1, 0.06, L, seg=12, M=W)  # bowl 1.5x
        cyl((bc.x, bc.y, bc.z - 0.045), 0.03, 0.03, 0.016, L, seg=8, M=W)  # foot
        cyl((bc.x, bc.y, bc.z + 0.026), 0.094, 0.094, 0.004, 'woda', seg=12, M=W)
        cloak(W, 0.81, 0.04, 0.25, 0.4, y0=0.095)
        limb((0, -0.11, 0.6), (0, -0.115, 0.06), 0.03, 0.04, L, M=W, seg=6)  # stole down the front


def patina():
    """Verdigris #4F6B5A in the recesses: faces turned down (folds, armpits, under chins, arms and hems)."""
    st = {MAT_IDX['braz'], MAT_IDX['braz_ciemny']}
    g = MAT_IDX['patyna']
    for f in bm.faces:
        if f.material_index in st and f.normal.z < -0.3:
            f.material_index = g


# ------------------------------------------------------------------------------------------------------ fountain

def wind_rose():
    """Flat compass rose inlaid in the lower basin around the column, just at the water level: four long points to the
    exits, four short to the diagonals, each point split into a light and a dark half; bronze tips."""
    z0, z1 = 0.88, 0.99
    for k in range(8):
        a = 90 * (k // 2) + (45 if k % 2 else 0)
        rl, w = (9.3, 0.95) if k % 2 == 0 else (6.4, 0.6)
        for side, mat in ((1, 'kamien_jasny'), (-1, 'kamien_ciemny')):
            M = T(0, 0, z1) @ R(a, 'Z')
            prism([(3.3, 0.0), (rl - 0.9, 0.0), (3.3 + 0.9, side * w)], z1 - z0, mat, M @ R(-90, 'X'), y0=0.0)
        tip = polar(rl - 0.45, a, z0)
        M = T(tip.x, tip.y, z1 + 0.02) @ R(a, 'Z') @ R(-90, 'X')
        prism([(-0.45, -0.22), (0.45, 0.0), (-0.45, 0.22)], z1 - z0 + 0.02, 'braz', M, y0=0.0)
    cyl((0, 0, z0), 3.75, 3.75, z1 - z0, 'kamien_ciemny', seg=16)


def jug_stream(face):
    """Bronze jug lying in the front of a statue's pedestal; its water arcs over the upper bowl into the basin."""
    a = face
    M = T(*polar(PED_R + 1.6, a, 6.95)) @ R(a + 90, 'Z')  # local -Y = outwards; jug lies on the plinth corner
    limb((0, 0.35, 0), (0, -0.2, 0), 0.32, 0.34, 'braz', M=M, seg=10)  # body
    ball((0, -0.05, 0), 0.42, 'braz', M=M, sc=(1, 0.9, 1), u=10, v=6)
    limb((0, -0.4, 0.0), (0, -0.75, 0.05), 0.22, 0.17, 'braz', M=M, seg=8)  # neck
    cyl((0, -0.75, 0.05), 0.24, 0.26, 0.1, 'braz_ciemny', seg=8, M=M, rotx=90)  # lip
    pts = []
    for i in range(9):
        t = i / 8
        r = PED_R + 2.4 + 2.5 * t
        z = 7.0 + 0.4 * t - 6.45 * t * t
        pts.append(polar(r, a, z))
    for i, (q0, q1) in enumerate(zip(pts, pts[1:])):
        limb(q0, q1, 0.2 + 0.015 * i, 0.215 + 0.015 * i, 'woda_spad', seg=6, smooth=True, caps=False)
    p = pts[-1]
    cyl((p.x, p.y, 0.93), 0.9, 0.5, 0.12, 'woda_spad', seg=10, smooth=True)  # splash


def fountain():
    # basin: octagonal wall in two tones with recessed panels, light coping in blocks, water
    for k in range(8):
        a0, a1 = 45 * k + 22.5, 45 * (k + 1) + 22.5
        p0, p1 = polar(11.0 / math.cos(math.radians(22.5)), a0), polar(11.0 / math.cos(math.radians(22.5)), a1)
        am = (a0 + a1) / 2
        M = frame(p0, p1 - p0, polar(1, am))
        L = (p1 - p0).length
        block(M, 0, L, -0.3, 1.25, -1.0, 0.0, 'kamien', sides=False)
        block(M, 0.5, L - 0.5, 0.25, 1.0, -0.1, 0.06, 'kamien_ciemny', sides=True)  # raised panel frame
        block(M, 0.75, L - 0.75, 0.42, 0.83, -0.1, 0.0, 'kamien', sides=False, top=False)
        block(M, -0.25, L / 2 - 0.05, 1.25, 1.6, -1.25, 0.25, 'kamien_jasny', bottom=True)
        block(M, L / 2 + 0.05, L + 0.25, 1.25, 1.6, -1.25, 0.25, 'kamien_jasny' if k % 3 else 'mech', bottom=True)
    n = 8
    rw = 9.9 / math.cos(math.radians(22.5))
    c = bm.verts.new((0, 0, 0.95))
    ring = [bm.verts.new(polar(rw, 45 * i + 22.5, 0.95)) for i in range(n)]
    for i in range(n):
        bm.faces.new((c, ring[i], ring[(i + 1) % n]))
    _paint([c] + ring, 'woda')
    wind_rose()
    # central column and upper bowl (no spill curtain: the water comes from the four jugs)
    mk(LL.lathe, 'kamien', [(3.2, 0.9), (3.2, 1.3), (2.8, 1.6), (2.7, 3.4), (3.2, 3.6), (5.0, 4.0), (6.3, 4.3),
                            (6.6, 4.6), (6.3, 4.7)], n=8, rot=math.radians(22.5), cap0=False, cap1=False)
    ring_w = [bm.verts.new(polar(6.3 / math.cos(math.radians(22.5)), 45 * i + 22.5, 4.55)) for i in range(8)]
    c = bm.verts.new((0, 0, 4.55))
    for i in range(8):
        bm.faces.new((c, ring_w[i], ring_w[(i + 1) % 8]))
    _paint([c] + ring_w, 'woda')
    # diamond plinth: corners point at the exits, one statue on each corner, back to back with open space between
    cyl((0, 0, 3.9), 6.3, 6.0, 2.9, 'kamien_jasny', seg=4)
    cyl((0, 0, 6.8), 6.45, 6.45, 0.22, 'kamien', seg=4)
    cyl((0, 0, 3.95), 6.4, 6.4, 0.7, 'kamien_ciemny', seg=4)  # wet dark foot in the bowl
    for kind, face, _ in CLASSES:
        p = polar(PED_R, face)
        cyl((p.x, p.y, 7.02), 1.75, 1.6, 0.48, 'kamien_ciemny', seg=8)
        cyl((p.x, p.y, 7.38), 1.85, 1.85, 0.12, 'kamien_jasny', seg=8)
        jug_stream(face)
    for k in range(4):  # small Neon lamps in stone cups on the plinth between the statues, glowing at their feet
        c = polar(3.5, 45 + 90 * k)
        cyl((c.x, c.y, 7.02), 0.42, 0.5, 0.3, 'kamien_ciemny', seg=6)
        cyl((c.x, c.y, 7.3), 0.3, 0.26, 0.42, 'okna', seg=6)
    LIGHTS.append((Vector((0, 0, 10.5)), 2000, 'nad woda fontanny'))
    # path discs with gold emblems at the foot of the basin, in front of each statue
    for kind, face, _ in CLASSES:
        p = polar(13.8, face, 0.0)
        cyl((p.x, p.y, 0.0), 1.55, 1.55, 0.16, 'kamien_ciemny', seg=10)
        cyl((p.x, p.y, 0.0), 1.25, 1.25, 0.18, 'kamien', seg=10)
        M = T(p.x, p.y, 0.18) @ R(face - 90, 'Z') @ R(90, 'X')
        emblem(kind, M, 0.9, 0.06)


# ------------------------------------------------------------------------------------------------------ furniture

def bench(c, deg):
    M = frame(Vector(c), polar(1, deg + 90), polar(1, deg))
    for u in (-1.6, 1.6):
        block(M, u - 0.35, u + 0.35, 0.0, 1.5, -0.55, 0.55, 'kamien_ciemny', bottom=False)
    block(M, -2.3, 2.3, 1.5, 1.85, -0.75, 0.75, 'kamien_jasny', bottom=True)


def tree(c):
    cyl((c[0], c[1], 0.0), 2.1, 2.2, 1.55, 'kamien_jasny', seg=8)
    cyl((c[0], c[1], 1.5), 1.85, 1.85, 0.1, 'ziemia', seg=8)
    rng = random.Random(int(c[0] * 10 + c[1]))
    limb((c[0], c[1], 1.4), (c[0] + 0.3, c[1], 6.5), 0.35, 0.2, 'drewno', seg=6, smooth=False)
    for j, (dx, dy, dz, r) in enumerate(((0, 0, 7.6, 2.4), (1.2, 0.6, 6.6, 1.7), (-1.1, -0.5, 6.4, 1.8))):
        ball((c[0] + dx, c[1] + dy, dz), r * rng.uniform(0.9, 1.1), 'liscie', u=6, v=4, smooth=False)


def signpost(x, y):
    limb((x, y, 0), (x, y, 9.4), 0.32, 0.27, 'drewno', seg=6, smooth=False)
    box((x, y, 0.4), (1.1, 1.1, 0.8), 'kamien_ciemny')
    ball((x, y, 9.55), 0.36, 'metal', u=6, v=4, smooth=False)
    for k, (kind, face, _) in enumerate(CLASSES):
        z = 8.4 - 1.25 * k
        M = T(x, y, z) @ R(face, 'Z')
        prism([(0.3, -0.5), (3.5, -0.5), (4.3, 0.0), (3.5, 0.5), (0.3, 0.5)], 0.24, 'deski', M)
        s = -1 if math.cos(math.radians(face)) >= 0 else 1  # emblem on the face seen from the stairs
        emblem(kind, M @ T(2.1, s * 0.15, 0), 0.34, 0.06)


def furniture():
    for a in (45, 135, 225, 315):
        for off in (-13, 13):
            p = polar(19.0, a + off)
            bench(p, a + off + 180)
        tree(polar(24.5, a))
    signpost(10.5, -25.0)
    # lanterns: six PointLights (light over the water + five lanterns), the rest Neon only
    for s in (-1, 1):
        street_lantern(s * 8.8, -29.0, 0.0, 0.0 if s < 0 else 180.0, light=1600)
    # v2: east / west exits get cheaper bollard lanterns (triangles go to the statues)
    bollard(28.6, 7.0, 0.0, light=1100)
    bollard(-28.6, -7.0, 0.0, light=1100)
    street_lantern(-7.2, 28.2, 0.0, 0.0, light=1600)


def build():
    paving()
    fountain()
    for kind, face, point in CLASSES:
        statue(kind, face, point)
    wall_ring()
    exits()
    terrain()
    furniture()
    patina()


# ------------------------------------------------------------------------------------------------------ export

def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexlin(h):
    h = h.lstrip('#')
    return [lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1.0]


def make_material(name, hexc, rough, metal, emit, alpha=1.0):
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
    if alpha < 1.0:
        p.inputs['Alpha'].default_value = alpha
    m.diffuse_color = col
    return m


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sc = bpy.context.scene
    col = bpy.data.collections.new('plac_sciezek')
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
        hx, ro, mt, em, rbx, al = MATS[name]
        oname = '%s__%s' % (name, rbx)
        me = bpy.data.meshes.new(oname)
        b2.to_mesh(me)
        b2.free()
        me.materials.append(make_material('plac_' + name, hx, ro, mt, em, al))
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
    for p, e, lab in LIGHTS:
        print('LIGHT', lab, tuple(round(c, 2) for c in p))
    print('LIGHTS', len(LIGHTS))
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


def haze_material(name, hexc, rough=0.95, dist=420.0, haze='#3A4A6A', haze_strength=1.0, emit=0.0):
    m = make_material(name, hexc, rough, 0, emit)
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
    """Render only: the rest of the upper town (simple houses with lit windows on the slopes, lower town to the
    south), grass, pines, snowy peaks."""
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

    def far(x, y):
        z = gout(x, y)
        d = math.hypot(x, y)
        z += 6.0 * _sstep(120.0, 260.0, d) * math.sin(x * 0.017 + 0.6) * math.cos(y * 0.015)
        return z

    g = bmesh.new()
    rs = [51.5 + 6 * i * (1 + i * 0.08) for i in range(40)]
    N = 96
    vv = [[g.verts.new((*polar(r, 360 * k / N)[:2], far(*polar(r, 360 * k / N)[:2]) - 0.05)) for k in range(N)]
          for r in rs]
    for i in range(len(rs) - 1):
        for k in range(N):
            j = (k + 1) % N
            g.faces.new((vv[i][k], vv[i][j], vv[i + 1][j], vv[i + 1][k]))
    # under the Great Stairs and its apron
    bmesh.ops.create_grid(g, x_segments=1, y_segments=1, size=1, matrix=T(0, -48, -10.3) @ S(12, 18, 1))
    obj('terrain', g, haze_material('grass', '#3F5B36', 1.0, dist=900.0))
    r = random.Random(4)
    # houses of the town around the plaza
    walls, roofs, wins, stone = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    placed = []
    for k in range(150):
        a = r.uniform(0, 360)
        d = r.uniform(85, 260)
        if ang_dist(a, -90) < 9 and d < 100:
            continue
        x, y = polar(d, a)[:2]
        if any((x - px) ** 2 + (y - py) ** 2 < 15 ** 2 for px, py in placed):
            continue
        placed.append((x, y))
        z = far(x, y)
        w, dp, hh = r.uniform(9, 14), r.uniform(8, 11), r.uniform(7, 11)
        rot = math.degrees(math.atan2(-y, -x)) + r.choice((0, 90)) + r.uniform(-12, 12)
        M = T(x, y, z) @ R(rot, 'Z')
        bmesh.ops.create_cube(stone, size=1, matrix=M @ T(0, 0, 0.5) @ S(w + 0.4, dp + 0.4, 5))
        bmesh.ops.create_cube(walls, size=1, matrix=M @ T(0, 0, 3 + hh / 2) @ S(w, dp, hh))
        rh = dp * 0.75
        pts = [(-dp / 2 - 1.4, 0), (dp / 2 + 1.4, 0), (0, rh)]
        fa = [roofs.verts.new(M @ Vector((-w / 2 - 1, py_, 3 + hh + pz))) for py_, pz in pts]
        fb = [roofs.verts.new(M @ Vector((w / 2 + 1, py_, 3 + hh + pz))) for py_, pz in pts]
        roofs.faces.new(fa)
        roofs.faces.new(list(reversed(fb)))
        for i in range(3):
            j = (i + 1) % 3
            roofs.faces.new((fa[i], fb[i], fb[j], fa[j]))
        for side in (-1, 1):
            for fl in range(int(hh // 6) + 1):
                for c in (-w / 4, w / 4):
                    if r.random() < 0.6:
                        bmesh.ops.create_cube(wins, size=1, matrix=M @ T(c, side * (dp / 2 + 0.05), 5.5 + fl * 6)
                                              @ S(1.8, 0.2, 2.6))
    obj('houses', walls, haze_material('tynk', '#CFC7B6', 0.95, dist=500.0))
    obj('roofs', roofs, haze_material('dach', '#343B47', 0.8, dist=500.0))
    obj('plinths', stone, haze_material('stone', '#5E5C59', 0.95, dist=500.0))
    wm = make_material('win', '#FFB35C', 0.6, 0, 5.0)
    obj('windows', wins, wm)
    # tall grass on the slopes
    tg = [bmesh.new(), bmesh.new()]
    for k in range(2400):
        a = r.uniform(0, 360)
        d = 31.5 + r.expovariate(1 / 26.0)
        x, y = polar(d, a)[:2]
        if d > 160 or in_exit(a, d, pad=1.5) or (abs(x) < 10 and y < -20) or \
                any((x - px) ** 2 + (y - py) ** 2 < 8 ** 2 for px, py in placed):
            continue
        z = far(x, y)
        b = tg[k % 2]
        for _ in range(4):
            p = Vector((x + r.uniform(-0.7, 0.7), y + r.uniform(-0.7, 0.7), z - 0.2))
            h = r.uniform(1.2, 2.6)
            la = r.uniform(0, 2 * math.pi)
            tip = p + Vector((math.cos(la) * h * 0.3, math.sin(la) * h * 0.3, h))
            dv = tip - p
            q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
            bmesh.ops.create_cone(b, cap_ends=False, segments=3, radius1=0.16, radius2=0.0, depth=dv.length,
                                  matrix=T(*((p + tip) / 2)) @ q)
    obj('tallgrass0', tg[0], haze_material('tg0', '#4C6B3A', 1.0, dist=700.0))
    obj('tallgrass1', tg[1], haze_material('tg1', '#5E7A45', 1.0, dist=700.0))
    pine_mats = [haze_material('pine%d' % k, c, 1.0, dist=900.0) for k, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    pines = [bmesh.new() for _ in range(3)]
    for k in range(170):
        a = r.uniform(0, 360)
        d = r.uniform(80, 420)
        x, y = polar(d, a)[:2]
        if any((x - px) ** 2 + (y - py) ** 2 < 10 ** 2 for px, py in placed):
            continue
        h = r.uniform(12, 22) * (1 + (d - 80) / 300)
        zg = far(x, y)
        b = pines[k % 3]
        bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * 0.27, radius2=0, depth=h,
                              matrix=T(x, y, zg + h / 2 + 2))
    for k in range(3):
        obj('pines%d' % k, pines[k], pine_mats[k])
    rock_m = haze_material('peak', '#4E545B', 0.95, dist=1400.0)
    snow_m = haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0')
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, h, rr) in ((-700, 900, 420, 260), (-260, 1050, 560, 280), (250, 950, 470, 250), (720, 1000, 520, 280),
                          (1100, 500, 380, 240), (-1150, 450, 360, 250), (40, 1500, 640, 360), (-900, -900, 450, 300),
                          (800, -1000, 520, 300), (1300, -300, 420, 260), (-1300, -200, 480, 280), (0, -1500, 600, 340)):
        rq = random.Random(int(x) + int(y))
        m = T(x, y, -30) @ R(rq.uniform(0, 60), 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h, matrix=m @ T(0, 0, h / 2))
        for v in res['verts']:
            if v.co.z > -25:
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
    scenery(sc)
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.3
    sun_d.angle = math.radians(2.0)
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(9), math.radians(-150)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    fill = bpy.data.lights.new('fill', 'SUN')
    fill.energy = 0.25
    fill.color = (0.62, 0.7, 0.9)
    fo = bpy.data.objects.new('fill', fill)
    sc.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(40), 0, math.radians(20))
    for k, (p, e, lab) in enumerate(LIGHTS):
        ld = bpy.data.lights.new('pl%d' % k, 'POINT')
        ld.energy = e
        ld.color = (1.0, 186 / 255, 110 / 255)
        ld.shadow_soft_size = 0.4
        lo = bpy.data.objects.new('pl%d' % k, ld)
        lo.location = p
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
        1: ((-2.5, -33.5, 5.2), (0.5, 0.0, 12.0), 21),  # top of the Great Stairs, player's eyes
        2: ((36.0, -60.0, 46.0), (0.0, -4.0, 3.0), 24),  # game camera, ~35 deg down, from above the stairs
        3: ((-19.0, -9.5, 11.5), (-2.0, 0.0, 12.6), 30),  # close: the mage, from the basin rim
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 4000
        look_at(cam, tgt)
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, k))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's')


main()
